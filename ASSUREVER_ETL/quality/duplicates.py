"""
Détection et marquage des doublons métier dans la couche Silver.
Les doublons ne sont jamais supprimés silencieusement : ils sont marqués
(`est_doublon`, `id_maitre`) et journalisés dans `audit.Data_Quality_Errors`.
"""

from __future__ import annotations

from typing import Dict, List

import pandas as pd


# Ordre de priorité des statuts pour désigner le contrat maître en cas de doublon
CONTRACT_STATUS_PRIORITY: Dict[str, int] = {
    "Résilié (rétractation)": 4,
    "Annulé": 3,
    "Modifié": 2,
    "Actif": 1,
}


def mark_document_duplicates(df: pd.DataFrame) -> pd.DataFrame:
    """Marque les doublons potentiels sur `nom_fichier` normalisé (insensible à la casse)."""
    out = df.copy()
    key = out["nom_fichier"].fillna("").str.strip().str.lower()
    out["est_doublon_document"] = key.ne("") & key.duplicated(keep="first")
    return out


def mark_contract_duplicates(df: pd.DataFrame) -> pd.DataFrame:
    """
    Détecte les doublons sur `reference_contrat` non nulle.
    En cas de doublon (ex: PDF + DOCX), conserve le statut le plus avancé
    (`Résilié` > `Annulé` > `Modifié` > `Actif`) ou le dernier `id_contrat` comme maître.
    """
    out = df.copy()
    out["est_doublon_contrat"] = False
    out["id_contrat_maitre"] = out["id_contrat"]

    valid_mask = out["reference_contrat"].notna() & (out["reference_contrat"].astype(str).str.strip() != "")
    sub = out[valid_mask].copy()
    sub["_prio"] = sub["statut_contrat"].map(CONTRACT_STATUS_PRIORITY).fillna(0)

    # Trier du plus prioritaire au moins prioritaire
    sub = sub.sort_values(by=["reference_contrat", "_prio", "id_contrat"], ascending=[True, False, False])

    master_by_ref = sub.groupby("reference_contrat", sort=False)["id_contrat"].first().to_dict()

    for idx, row in out[valid_mask].iterrows():
        ref = row["reference_contrat"]
        master_id = master_by_ref.get(ref, row["id_contrat"])
        out.at[idx, "id_contrat_maitre"] = master_id
        if int(row["id_contrat"]) != int(master_id):
            out.at[idx, "est_doublon_contrat"] = True

    return out


def mark_traveler_duplicates(df: pd.DataFrame) -> pd.DataFrame:
    """
    Détecte les doublons de bénéficiaires sur `identifiant_beneficiaire` et sur
    l'identité `(nom, prenom, date_naissance)`.
    """
    out = df.copy()
    id_key = out["identifiant_beneficiaire"].fillna("").str.strip().str.upper()
    dup_benef_id = id_key.ne("") & id_key.duplicated(keep=False)

    person_key = (
        out["nom"].fillna("").str.strip().str.upper()
        + "|"
        + out["prenom"].fillna("").str.strip().str.upper()
        + "|"
        + out["date_naissance"].astype(str).fillna("")
    )
    valid_person = out["nom"].notna() & out["prenom"].notna() & out["date_naissance"].notna()
    dup_person = valid_person & person_key.duplicated(keep=False)

    out["est_doublon_voyageur"] = dup_benef_id | dup_person
    return out


def mark_trip_duplicates(df: pd.DataFrame) -> pd.DataFrame:
    """Détecte les voyages dupliqués sur `(id_contrat, destination, date_depart, date_retour)`."""
    out = df.copy()
    cols: List[str] = ["id_contrat", "destination", "date_depart", "date_retour"]
    valid_mask = out["destination"].notna()
    out["est_doublon_voyage"] = False
    if valid_mask.any():
        dups = out.loc[valid_mask].duplicated(subset=cols, keep="first")
        out.loc[dups.index, "est_doublon_voyage"] = dups
    return out
