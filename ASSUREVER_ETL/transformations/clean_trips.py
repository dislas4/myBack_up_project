"""
Module de nettoyage et validation Silver pour `bronze.Voyages_Raw` -> `silver.Voyages_Nettoyes`.
"""

from __future__ import annotations

from typing import Any, Dict, List, Set, Tuple

import pandas as pd

from quality.anomaly_detection import AnomalyCollector
from quality.duplicates import mark_trip_duplicates
from quality.validation import clean_text, parse_date_safe


def transform_trips(
    df_raw: pd.DataFrame,
    valid_contract_ids: Set[int],
    contract_benef_counts: Dict[int, int],
    batch_id: str,
) -> Tuple[pd.DataFrame, List[Dict[str, Any]]]:
    """
    Nettoie les séjours, calcule `duree_sejour_jours` et vérifie la cohérence
    des dates et des effectifs sans jamais supprimer de destination inconnue.
    """
    collector = AnomalyCollector("Voyages")
    if df_raw.empty:
        return pd.DataFrame(), []

    df = mark_trip_duplicates(df_raw)
    records: List[Dict[str, Any]] = []

    for _, row in df.iterrows():
        id_voyage = int(row["id_voyage"])
        id_contrat = int(row["id_contrat"])

        destination, _ = clean_text(row.get("destination"))
        ville_arrivee, _ = clean_text(row.get("ville_arrivee"))
        agence, _ = clean_text(row.get("agence_distributrice"))
        ref_resa, _ = clean_text(row.get("reference_reservation"))

        d_dep, st_dep = parse_date_safe(row.get("date_depart"))
        d_ret, st_ret = parse_date_safe(row.get("date_retour"))

        est_annuel = (st_dep == "ANNUAL_NA") or (st_ret == "ANNUAL_NA")
        duree_jours: int | None = None
        if d_dep is not None and d_ret is not None:
            duree_jours = (d_ret - d_dep).days + 1

        nb_voy_num = pd.to_numeric(row.get("nombre_voyageurs"), errors="coerce")
        nb_voy = int(nb_voy_num) if pd.notna(nb_voy_num) else None

        est_doublon = bool(row.get("est_doublon_voyage", False))
        statut_qualite = "ACCEPTED"

        if id_contrat not in valid_contract_ids:
            statut_qualite = "REJECTED"
            collector.add(
                id_voyage, "id_contrat", "CRITICAL", "TRP_ORPHAN_CONTRACT_FK",
                "id_contrat absent de silver.Contrats_Nettoyes", id_contrat, None, "REJECTED"
            )

        if not destination:
            statut_qualite = "QUARANTINE" if statut_qualite == "ACCEPTED" else statut_qualite
            collector.add(
                id_voyage, "destination", "WARNING", "TRP_MISSING_DESTINATION",
                "Destination manquante (document potentiellement hors périmètre)",
                row.get("destination"), None, statut_qualite
            )

        if st_dep == "INVALID" or st_ret == "INVALID":
            statut_qualite = "QUARANTINE" if statut_qualite == "ACCEPTED" else statut_qualite
            collector.add(
                id_voyage, "date_depart/date_retour", "WARNING", "TRP_INVALID_DATES",
                "Date de départ ou retour illisible",
                f"{row.get('date_depart')} -> {row.get('date_retour')}", None, statut_qualite
            )
        elif est_annuel:
            collector.add(
                id_voyage, "date_depart", "INFO", "TRP_ANNUAL_CONTRACT_DATES",
                "Contrat annuel multi-voyages : dates de séjour non applicables converties en NULL",
                row.get("date_depart"), None, statut_qualite
            )

        if d_dep and d_ret and d_ret < d_dep:
            statut_qualite = "QUARANTINE" if statut_qualite == "ACCEPTED" else statut_qualite
            collector.add(
                id_voyage, "date_retour", "CRITICAL", "TRP_RETURN_BEFORE_DEPART",
                "date_retour antérieure à date_depart", f"{d_dep} -> {d_ret}", None, statut_qualite
            )

        if nb_voy is None or nb_voy < 1:
            collector.add(
                id_voyage, "nombre_voyageurs", "WARNING", "TRP_INVALID_TRAVELER_COUNT",
                "nombre_voyageurs manquant ou < 1", row.get("nombre_voyageurs"), nb_voy, statut_qualite
            )
        elif id_contrat in contract_benef_counts and contract_benef_counts[id_contrat] != nb_voy:
            collector.add(
                id_voyage, "nombre_voyageurs", "WARNING", "TRP_MISMATCH_CONTRACT_BENEF",
                "Écart entre Voyages.nombre_voyageurs et Contrats_Assurance.nombre_beneficiaires",
                f"voyages={nb_voy}, contrat={contract_benef_counts[id_contrat]}",
                None, statut_qualite
            )

        if est_doublon:
            collector.add(
                id_voyage, "destination", "WARNING", "TRP_DUPLICATE_TRIP",
                "Voyage dupliqué détecté", destination, None, statut_qualite
            )

        records.append({
            "id_voyage": id_voyage,
            "id_contrat": id_contrat,
            "destination": destination,
            "ville_arrivee": ville_arrivee,
            "date_depart": d_dep,
            "date_retour": d_ret,
            "duree_sejour_jours": duree_jours if (duree_jours is not None and duree_jours >= 1) else None,
            "est_voyage_annuel": est_annuel,
            "nombre_voyageurs": nb_voy,
            "agence_distributrice": agence,
            "reference_reservation": ref_resa,
            "est_doublon_voyage": est_doublon,
            "statut_qualite": statut_qualite,
            "batch_id": batch_id,
        })

    return pd.DataFrame(records), collector.errors
