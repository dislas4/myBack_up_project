"""
Module de nettoyage et validation Silver pour `bronze.Contrats_Raw` -> `silver.Contrats_Nettoyes`.
"""

from __future__ import annotations

from typing import Any, Dict, List, Set, Tuple

import pandas as pd

from quality.anomaly_detection import AnomalyCollector
from quality.duplicates import mark_contract_duplicates
from quality.validation import clean_text, parse_date_range, parse_date_safe

STATUT_MAP = {
    "actif": "Actif",
    "modifié": "Modifié",
    "modifie": "Modifié",
    "annulé": "Annulé",
    "annule": "Annulé",
    "résilié (rétractation)": "Résilié (rétractation)",
    "resilie (retractation)": "Résilié (rétractation)",
}

FORMULE_MAP = {
    "standard": "Standard",
    "premium": "Premium",
    "premium (accompagnement renforcé)": "Premium (accompagnement renforcé)",
    "annuel multi-voyages": "Annuel Multi-Voyages",
}


def transform_contracts(
    df_raw: pd.DataFrame,
    valid_document_ids: Set[int],
    batch_id: str,
) -> Tuple[pd.DataFrame, List[Dict[str, Any]]]:
    """
    Nettoie et valide les contrats d'assurance en conservant les anciennes et
    nouvelles dates de couverture pour l'historique analytique.
    """
    collector = AnomalyCollector("Contrats_Assurance")
    if df_raw.empty:
        return pd.DataFrame(), []

    df = mark_contract_duplicates(df_raw)
    records: List[Dict[str, Any]] = []

    for _, row in df.iterrows():
        id_contrat = int(row["id_contrat"])
        id_doc = int(row["id_document"])

        ref_contrat, _ = clean_text(row.get("reference_contrat"))
        ref_contrat = ref_contrat.upper() if ref_contrat else None
        ref_dossier, _ = clean_text(row.get("reference_dossier"))
        ref_dossier = ref_dossier.upper() if ref_dossier else None

        partenaire, _ = clean_text(row.get("partenaire"))
        partenaire = partenaire.upper() if partenaire else None

        produit, _ = clean_text(row.get("produit_assurance"))
        raw_statut, _ = clean_text(row.get("statut_contrat"))
        statut = STATUT_MAP.get(raw_statut.lower(), raw_statut) if raw_statut else None

        raw_formule, _ = clean_text(row.get("formule"))
        formule = FORMULE_MAP.get(raw_formule.lower(), raw_formule) if raw_formule else None

        # Conversions de dates strictes (jamais d'invention)
        d_sous, st_sous = parse_date_safe(row.get("date_souscription"))
        d_deb, st_deb = parse_date_safe(row.get("debut_couverture"))
        d_fin, st_fin = parse_date_safe(row.get("fin_couverture"))
        d_mod, st_mod = parse_date_safe(row.get("date_modification"))
        d_ann, st_ann = parse_date_safe(row.get("date_annulation"))
        d_ret, st_ret = parse_date_safe(row.get("date_retractation"))
        d_env_code, st_env_code = parse_date_safe(row.get("date_envoi_code"))
        d_exp_code, st_exp_code = parse_date_safe(row.get("expiration_code"))

        anc_brute, _ = clean_text(row.get("anciennes_dates_couverture"))
        nouv_brute, _ = clean_text(row.get("nouvelles_dates_couverture"))
        anc_deb, anc_fin, st_anc = parse_date_range(anc_brute)
        nouv_deb, nouv_fin, st_nouv = parse_date_range(nouv_brute)

        motif_ann, _ = clean_text(row.get("motif_annulation"))
        code_act, _ = clean_text(row.get("code_activation_concerne"))
        type_dem, _ = clean_text(row.get("type_demande"))
        duree_max, _ = clean_text(row.get("duree_maximale_par_voyage"))
        id_notif, _ = clean_text(row.get("identifiant_notification"))
        num_envoi, _ = clean_text(row.get("numero_envoi"))

        nb_benef_num = pd.to_numeric(row.get("nombre_beneficiaires"), errors="coerce")
        nb_benef = int(nb_benef_num) if pd.notna(nb_benef_num) else None

        est_doublon = bool(row.get("est_doublon_contrat", False))
        id_maitre = int(row["id_contrat_maitre"]) if pd.notna(row.get("id_contrat_maitre")) else id_contrat
        statut_qualite = "ACCEPTED"

        if id_doc not in valid_document_ids:
            statut_qualite = "REJECTED"
            collector.add(
                id_contrat, "id_document", "CRITICAL", "CTR_ORPHAN_DOCUMENT_FK",
                "id_document absent de silver.Documents_Nettoyes", id_doc, None, "REJECTED"
            )

        if not ref_contrat:
            statut_qualite = "QUARANTINE"
            collector.add(
                id_contrat, "reference_contrat", "CRITICAL", "CTR_MISSING_REF",
                "Référence contrat manquante (document potentiellement hors périmètre)",
                row.get("reference_contrat"), None, "QUARANTINE"
            )

        # Dates invalides
        for col_d, raw_val, st_val in [
            ("date_souscription", row.get("date_souscription"), st_sous),
            ("debut_couverture", row.get("debut_couverture"), st_deb),
            ("fin_couverture", row.get("fin_couverture"), st_fin),
            ("date_modification", row.get("date_modification"), st_mod),
            ("date_annulation", row.get("date_annulation"), st_ann),
            ("date_retractation", row.get("date_retractation"), st_ret),
            ("date_envoi_code", row.get("date_envoi_code"), st_env_code),
            ("expiration_code", row.get("expiration_code"), st_exp_code),
        ]:
            if st_val == "INVALID":
                statut_qualite = "QUARANTINE" if statut_qualite == "ACCEPTED" else statut_qualite
                collector.add(
                    id_contrat, col_d, "WARNING", "CTR_INVALID_DATE",
                    f"Date illisible sur {col_d} (convertie en NULL)", raw_val, None, statut_qualite
                )

        if st_anc == "INVALID" or st_nouv == "INVALID":
            collector.add(
                id_contrat, "anciennes_dates_couverture", "WARNING", "CTR_INVALID_DATE_RANGE",
                "Plage de dates de couverture non parsable", f"{anc_brute} | {nouv_brute}", None, "ACCEPTED"
            )

        # Cohérence des périodes
        if d_deb and d_fin and d_fin < d_deb:
            statut_qualite = "QUARANTINE" if statut_qualite == "ACCEPTED" else statut_qualite
            collector.add(
                id_contrat, "fin_couverture", "CRITICAL", "CTR_END_BEFORE_START",
                "fin_couverture antérieure à debut_couverture", f"{d_deb} -> {d_fin}", None, statut_qualite
            )

        if d_sous and d_deb and d_deb < d_sous:
            collector.add(
                id_contrat, "debut_couverture", "WARNING", "CTR_COV_BEFORE_SUBSCRIPTION",
                "debut_couverture antérieur à date_souscription", f"{d_sous} / {d_deb}", None, statut_qualite
            )

        if d_sous and d_mod and d_mod < d_sous:
            collector.add(
                id_contrat, "date_modification", "WARNING", "CTR_MOD_BEFORE_SUBSCRIPTION",
                "date_modification antérieure à date_souscription", f"{d_sous} / {d_mod}", None, statut_qualite
            )

        if statut == "Annulé" and d_ann is None:
            collector.add(
                id_contrat, "date_annulation", "WARNING", "CTR_CANCELLED_NO_DATE",
                "Contrat au statut Annulé sans date_annulation renseignée",
                row.get("date_annulation"), None, statut_qualite
            )

        if nb_benef is None or nb_benef < 1:
            collector.add(
                id_contrat, "nombre_beneficiaires", "WARNING", "CTR_INVALID_BENEF_COUNT",
                "Nombre de bénéficiaires manquant ou < 1", row.get("nombre_beneficiaires"), nb_benef, statut_qualite
            )

        if est_doublon:
            collector.add(
                id_contrat, "reference_contrat", "WARNING", "CTR_DUPLICATE_REF",
                f"Référence contrat dupliquée (contrat maître id={id_maitre})",
                ref_contrat, f"MAITRE={id_maitre}", statut_qualite
            )

        records.append({
            "id_contrat": id_contrat,
            "id_document": id_doc,
            "reference_contrat": ref_contrat,
            "reference_dossier": ref_dossier,
            "partenaire": partenaire,
            "date_souscription": d_sous,
            "produit_assurance": produit,
            "statut_contrat": statut,
            "formule": formule,
            "debut_couverture": d_deb,
            "fin_couverture": d_fin,
            "anciennes_dates_couverture": anc_brute,
            "ancienne_debut_couverture": anc_deb,
            "ancienne_fin_couverture": anc_fin,
            "nouvelles_dates_couverture": nouv_brute,
            "nouvelle_debut_couverture": nouv_deb,
            "nouvelle_fin_couverture": nouv_fin,
            "date_modification": d_mod,
            "date_annulation": d_ann,
            "motif_annulation": motif_ann,
            "date_retractation": d_ret,
            "code_activation_concerne": code_act,
            "date_envoi_code": d_env_code,
            "expiration_code": d_exp_code,
            "type_demande": type_dem,
            "duree_maximale_par_voyage": duree_max,
            "identifiant_notification": id_notif,
            "numero_envoi": num_envoi,
            "nombre_beneficiaires": nb_benef,
            "est_doublon_contrat": est_doublon,
            "id_contrat_maitre": id_maitre,
            "statut_qualite": statut_qualite,
            "batch_id": batch_id,
        })

    return pd.DataFrame(records), collector.errors
