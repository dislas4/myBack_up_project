"""
Constructeur standardisé d'anomalies Data Quality pour `audit.Data_Quality_Errors`.
Classifie chaque anomalie en CRITICAL, WARNING ou INFO sans jamais supprimer
de ligne métier.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional


class AnomalyCollector:
    """Collecte les anomalies Data Quality d'une table avant insertion en audit."""

    def __init__(self, table_source: str) -> None:
        self.table_source = table_source
        self.errors: List[Dict[str, Any]] = []

    def add(
        self,
        id_source: Any,
        colonne: str,
        severite: str,
        code_regle: str,
        regle_validation: str,
        valeur_originale: Any = None,
        valeur_transformee: Any = None,
        decision_ligne: str = "ACCEPTED",
    ) -> None:
        """Ajoute une anomalie structurée au collecteur."""
        sev = severite.upper()
        if sev not in ("CRITICAL", "WARNING", "INFO"):
            raise ValueError(f"Sévérité invalide : {severite}")
        if decision_ligne not in ("ACCEPTED", "QUARANTINE", "REJECTED"):
            raise ValueError(f"Décision invalide : {decision_ligne}")

        self.errors.append({
            "table_source": self.table_source,
            "id_source": None if id_source is None else str(id_source),
            "colonne_concernee": colonne,
            "severite": sev,
            "code_regle": code_regle,
            "regle_validation": regle_validation,
            "valeur_originale": None if valeur_originale is None else str(valeur_originale)[:500],
            "valeur_transformee": None if valeur_transformee is None else str(valeur_transformee)[:500],
            "decision_ligne": decision_ligne,
        })

    def count_by_severity(self) -> Dict[str, int]:
        """Retourne le décompte des anomalies par niveau de sévérité."""
        counts = {"CRITICAL": 0, "WARNING": 0, "INFO": 0}
        for err in self.errors:
            counts[err["severite"]] += 1
        return counts
