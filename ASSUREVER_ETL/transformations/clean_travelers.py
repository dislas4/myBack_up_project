"""
Module de nettoyage et validation Silver pour `bronze.Voyageurs_Raw` -> `silver.Voyageurs_Nettoyes`.
Conserve les données opérationnelles en Silver (la pseudonymisation est appliquée en Gold).
"""

from __future__ import annotations

from datetime import date
from typing import Any, Dict, List, Set, Tuple

import pandas as pd

from quality.anomaly_detection import AnomalyCollector
from quality.duplicates import mark_traveler_duplicates
from quality.validation import clean_phone, clean_text, parse_date_safe, validate_email

CIVILITE_MAP = {
    "madame": "Madame",
    "mme": "Madame",
    "monsieur": "Monsieur",
    "m.": "Monsieur",
    "mr": "Monsieur",
    "mademoiselle": "Mademoiselle",
    "mlle": "Mademoiselle",
}


def transform_travelers(
    df_raw: pd.DataFrame,
    valid_contract_ids: Set[int],
    valid_document_ids: Set[int],
    batch_id: str,
) -> Tuple[pd.DataFrame, List[Dict[str, Any]]]:
    """Nettoie, normalise et valide les voyageurs et bénéficiaires."""
    collector = AnomalyCollector("Voyageurs_Beneficiaires")
    if df_raw.empty:
        return pd.DataFrame(), []

    # Pré-nettoyage avant détection de doublons
    work = df_raw.copy()
    work["nom"] = work["nom"].apply(lambda v: clean_text(v)[0])
    work["prenom"] = work["prenom"].apply(lambda v: clean_text(v)[0])
    work["date_naissance_parsed"] = work["date_naissance"].apply(lambda v: parse_date_safe(v)[0])
    work_for_dup = work.copy()
    work_for_dup["date_naissance"] = work_for_dup["date_naissance_parsed"]
    work = mark_traveler_duplicates(work_for_dup)

    today = date.today()
    min_birth = date(1900, 1, 1)
    records: List[Dict[str, Any]] = []

    for idx, row in work.iterrows():
        id_voyageur = int(row["id_voyageur"])
        id_contrat = int(row["id_contrat"])
        id_doc = int(row["id_document"])

        ident_benef, _ = clean_text(row.get("identifiant_beneficiaire"))
        role, _ = clean_text(row.get("role_voyageur"))
        raw_civ, _ = clean_text(row.get("civilite"))
        civilite = CIVILITE_MAP.get(raw_civ.lower(), raw_civ) if raw_civ else None

        nom = row["nom"]
        prenom = row["prenom"]
        nom_complet, mod_nc = clean_text(row.get("nom_complet"))
        pays, _ = clean_text(row.get("pays_residence"))
        langue, _ = clean_text(row.get("langue_preferee"))

        d_naiss, st_naiss = parse_date_safe(df_raw.loc[idx, "date_naissance"])
        email_norm, statut_email, email_ok = validate_email(row.get("email"), role=role)
        tel_norm, tel_ok = clean_phone(row.get("telephone"))

        est_mineur = bool(role and "enfant" in role.lower())
        if d_naiss is not None:
            age_years = (today - d_naiss).days // 365
            if age_years < 18:
                est_mineur = True

        est_doublon = bool(row.get("est_doublon_voyageur", False))
        statut_qualite = "ACCEPTED"

        if id_contrat not in valid_contract_ids or id_doc not in valid_document_ids:
            statut_qualite = "REJECTED"
            collector.add(
                id_voyageur, "id_contrat", "CRITICAL", "VOY_ORPHAN_FK",
                "Clé étrangère id_contrat ou id_document introuvable en Silver",
                f"contrat={id_contrat}, doc={id_doc}", None, "REJECTED"
            )

        if not nom or not prenom:
            statut_qualite = "QUARANTINE" if statut_qualite != "REJECTED" else statut_qualite
            collector.add(
                id_voyageur, "nom/prenom", "CRITICAL", "VOY_MISSING_IDENTITY",
                "Nom ou prénom manquant", f"{nom} / {prenom}", None, statut_qualite
            )

        if st_naiss == "INVALID" or (d_naiss is not None and (d_naiss > today or d_naiss < min_birth)):
            statut_qualite = "QUARANTINE" if statut_qualite != "REJECTED" else statut_qualite
            collector.add(
                id_voyageur, "date_naissance", "CRITICAL", "VOY_IMPOSSIBLE_BIRTHDATE",
                "Date de naissance invalide, future ou antérieure à 1900",
                df_raw.loc[idx, "date_naissance"], None, statut_qualite
            )
            d_naiss = None
        elif st_naiss == "EMPTY":
            statut_qualite = "QUARANTINE" if statut_qualite != "REJECTED" else statut_qualite
            collector.add(
                id_voyageur, "date_naissance", "WARNING", "VOY_MISSING_BIRTHDATE",
                "Date de naissance manquante", df_raw.loc[idx, "date_naissance"], None, statut_qualite
            )

        if not email_ok:
            if est_mineur and statut_email == "Manquant (mineur)":
                collector.add(
                    id_voyageur, "email", "WARNING", "VOY_MINOR_NO_EMAIL",
                    "E-mail non communiqué pour bénéficiaire mineur (accès via représentant légal)",
                    row.get("email"), None, statut_qualite
                )
            else:
                statut_qualite = "QUARANTINE" if statut_qualite != "REJECTED" else statut_qualite
                collector.add(
                    id_voyageur, "email", "CRITICAL", "VOY_INVALID_OR_MISSING_EMAIL",
                    f"E-mail inutilisable ({statut_email}) — activation MyBakup bloquée",
                    row.get("email"), email_norm, statut_qualite
                )
        elif statut_email == "Valide (alias +)":
            collector.add(
                id_voyageur, "email", "INFO", "VOY_EMAIL_PLUS_ALIAS",
                "Adresse e-mail valide contenant un alias '+'",
                row.get("email"), email_norm, statut_qualite
            )

        if not tel_ok and not est_mineur:
            collector.add(
                id_voyageur, "telephone", "WARNING", "VOY_INVALID_OR_MISSING_PHONE",
                "Téléphone manquant ou format suspect", row.get("telephone"), tel_norm, statut_qualite
            )

        if mod_nc:
            collector.add(
                id_voyageur, "nom_complet", "INFO", "VOY_NAME_SPACES_CLEANED",
                "Espaces multiples supprimés dans nom_complet",
                row.get("nom_complet"), nom_complet, statut_qualite
            )

        if est_doublon:
            collector.add(
                id_voyageur, "identifiant_beneficiaire", "WARNING", "VOY_POTENTIAL_DUPLICATE",
                "Bénéficiaire potentiellement dupliqué (ID ou identité)",
                ident_benef, ident_benef, statut_qualite
            )

        records.append({
            "id_voyageur": id_voyageur,
            "id_contrat": id_contrat,
            "id_document": id_doc,
            "identifiant_beneficiaire": ident_benef,
            "role_voyageur": role,
            "civilite": civilite,
            "nom": nom,
            "prenom": prenom,
            "nom_complet": nom_complet,
            "date_naissance": d_naiss,
            "est_mineur": est_mineur,
            "email": email_norm,
            "statut_email": statut_email,
            "email_valide": email_ok,
            "telephone": tel_norm,
            "pays_residence": pays,
            "langue_preferee": langue,
            "est_doublon_voyageur": est_doublon,
            "statut_qualite": statut_qualite,
            "batch_id": batch_id,
        })

    return pd.DataFrame(records), collector.errors
