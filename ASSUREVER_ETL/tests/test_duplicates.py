"""Tests unitaires sur la détection de doublons métier."""

import sys
from datetime import date
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from quality.duplicates import mark_contract_duplicates, mark_traveler_duplicates


def test_contract_duplicates_keep_most_advanced_status():
    df = pd.DataFrame([
        {"id_contrat": 857, "reference_contrat": "ASV-2026-00150003", "statut_contrat": "Actif"},
        {"id_contrat": 2078, "reference_contrat": "ASV-2026-00150003", "statut_contrat": "Modifié"},
        {"id_contrat": 999, "reference_contrat": None, "statut_contrat": "Actif"},
    ])
    res = mark_contract_duplicates(df)
    assert bool(res.loc[res["id_contrat"] == 857, "est_doublon_contrat"].iloc[0]) is True
    assert bool(res.loc[res["id_contrat"] == 2078, "est_doublon_contrat"].iloc[0]) is False
    assert int(res.loc[res["id_contrat"] == 857, "id_contrat_maitre"].iloc[0]) == 2078
    assert bool(res.loc[res["id_contrat"] == 999, "est_doublon_contrat"].iloc[0]) is False


def test_traveler_duplicates():
    df = pd.DataFrame([
        {"identifiant_beneficiaire": "BEN-1", "nom": "DUPONT", "prenom": "Jean", "date_naissance": date(1980, 1, 1)},
        {"identifiant_beneficiaire": "BEN-1", "nom": "DUPONT", "prenom": "Jean", "date_naissance": date(1980, 1, 1)},
    ])
    res = mark_traveler_duplicates(df)
    assert res["est_doublon_voyageur"].all()
