"""
Module de nettoyage et validation Silver pour `bronze.Services_Raw` -> `silver.Services_Nettoyes`.
Distingue explicitement les paramètres configurés/autorisés des activations réelles.
"""

from __future__ import annotations

from typing import Any, Dict, List, Set, Tuple

import pandas as pd

from quality.anomaly_detection import AnomalyCollector
from quality.validation import clean_text, parse_amount_eur

ACCES_MAP = {
    "oui": "Oui",
    "non": "Non",
    "non (accès à révoquer)": "À révoquer",
    "non (acces a revoquer)": "À révoquer",
}

ACTIVATION_MAP = {
    "oui": "Oui (configuré)",
    "oui (hypothèse de test)": "Oui (hypothèse de test)",
    "oui (hypothese de test)": "Oui (hypothèse de test)",
    "non applicable": "Non applicable",
    "non": "Non",
}

INVITATION_MAP = {
    "oui": "Autorisée (configurée)",
    "oui (hypothèse de test)": "Autorisée (hypothèse de test)",
    "oui (hypothese de test)": "Autorisée (hypothèse de test)",
    "non": "Non autorisée",
}


def transform_services(
    df_raw: pd.DataFrame,
    valid_contract_ids: Set[int],
    contract_statuses: Dict[int, str],
    batch_id: str,
) -> Tuple[pd.DataFrame, List[Dict[str, Any]]]:
    """Nettoie et valide les services MyBakup associés aux contrats."""
    collector = AnomalyCollector("Services_MyBakup")
    if df_raw.empty:
        return pd.DataFrame(), []

    records: List[Dict[str, Any]] = []

    for _, row in df_raw.iterrows():
        id_service = int(row["id_service"])
        id_contrat = int(row["id_contrat"])

        raw_acces, _ = clean_text(row.get("acces_inclus"))
        acces_norm = ACCES_MAP.get(raw_acces.lower(), raw_acces) if raw_acces else None

        frais_montant, frais_devise, frais_ok = parse_amount_eur(row.get("frais_acces"))
        paiement, _ = clean_text(row.get("paiement_consultations"))

        raw_act, _ = clean_text(row.get("activation_automatique"))
        act_norm = ACTIVATION_MAP.get(raw_act.lower(), raw_act) if raw_act else None

        raw_inv, _ = clean_text(row.get("invitation_voyageur"))
        inv_norm = INVITATION_MAP.get(raw_inv.lower(), raw_inv) if raw_inv else None

        statut_qualite = "ACCEPTED"

        if id_contrat not in valid_contract_ids:
            statut_qualite = "REJECTED"
            collector.add(
                id_service, "id_contrat", "CRITICAL", "SRV_ORPHAN_CONTRACT_FK",
                "id_contrat absent de silver.Contrats_Nettoyes", id_contrat, None, "REJECTED"
            )

        if not acces_norm:
            statut_qualite = "QUARANTINE" if statut_qualite == "ACCEPTED" else statut_qualite
            collector.add(
                id_service, "acces_inclus", "WARNING", "SRV_MISSING_ACCESS_FLAG",
                "Droit d'accès MyBakup non renseigné", row.get("acces_inclus"), None, statut_qualite
            )

        if not frais_ok:
            collector.add(
                id_service, "frais_acces", "WARNING", "SRV_INVALID_FEE_AMOUNT",
                "Frais d'accès non convertibles en montant numérique",
                row.get("frais_acces"), None, statut_qualite
            )
        else:
            collector.add(
                id_service, "frais_acces", "INFO", "SRV_FEE_PARSED_NUMERIC",
                "Conversion du montant texte en DECIMAL(10,2)",
                row.get("frais_acces"), str(frais_montant), statut_qualite
            )

        # Vérification cohérence contrat annulé/résilié vs accès MyBakup
        ctr_statut = contract_statuses.get(id_contrat, "")
        if ctr_statut in ("Annulé", "Résilié (rétractation)") and acces_norm == "Oui":
            collector.add(
                id_service, "acces_inclus", "CRITICAL", "SRV_ACTIVE_ACCESS_ON_CANCELLED_CTR",
                f"Accès MyBakup actif sur un contrat {ctr_statut}",
                acces_norm, None, "QUARANTINE"
            )
            statut_qualite = "QUARANTINE"

        records.append({
            "id_service": id_service,
            "id_contrat": id_contrat,
            "acces_inclus": acces_norm,
            "acces_inclus_brut": raw_acces,
            "frais_acces_montant": float(frais_montant) if frais_montant is not None else None,
            "frais_acces_devise": frais_devise,
            "paiement_consultations": paiement,
            "activation_automatique": act_norm,
            "invitation_voyageur_configuree": inv_norm,
            "statut_qualite": statut_qualite,
            "batch_id": batch_id,
        })

    return pd.DataFrame(records), collector.errors
