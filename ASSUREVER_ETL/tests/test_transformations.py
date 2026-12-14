"""Tests unitaires sur les transformations Silver par table."""

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from transformations.clean_documents import transform_documents
from transformations.clean_services import transform_services
from transformations.clean_trips import transform_trips


def test_transform_documents_keeps_low_ocr_and_flags_quarantine():
    df_raw = pd.DataFrame([
        {
            "id_document": 2090,
            "nom_fichier": "lettre-motivation-benkhebbab.pdf",
            "numero_doc": "Doc",
            "type_fichier": "pdf",
            "score_confiance": 23.0,
            "qualite_ocr": "attention",
            "titre_document": "Confirmation de souscription ? Assurance voyage",
            "cas_teste": "Test",
            "resultat_attendu": "Test",
            "objet_email": "  Objet test  ",
            "taille_fichier_octets": 3000,
            "taille_binaire_detectee": 3000,
            "date_import": "2026-12-02 15:00:00",
        }
    ])
    df_clean, errors = transform_documents(df_raw, "BATCH_TEST")
    assert len(df_clean) == 1
    assert df_clean.iloc[0]["type_fichier"] == "PDF"
    assert df_clean.iloc[0]["titre_document"] == "Confirmation de souscription – Assurance voyage"
    assert bool(df_clean.iloc[0]["est_hors_perimetre_assurance"]) is True
    assert df_clean.iloc[0]["statut_qualite"] == "QUARANTINE"
    assert any(e["severite"] == "CRITICAL" for e in errors)


def test_transform_trips_annual_and_duration():
    df_raw = pd.DataFrame([
        {
            "id_voyage": 1,
            "id_contrat": 10,
            "destination": "Italie",
            "ville_arrivee": None,
            "date_depart": "01/05/2026",
            "date_retour": "10/05/2026",
            "nombre_voyageurs": 2,
            "agence_distributrice": "Agence Démo",
            "reference_reservation": "VOY-1",
        },
        {
            "id_voyage": 2,
            "id_contrat": 11,
            "destination": "Monde entier",
            "ville_arrivee": None,
            "date_depart": "Non applicable (contrat annuel)",
            "date_retour": "Non applicable (contrat annuel)",
            "nombre_voyageurs": 1,
            "agence_distributrice": "Agence Démo",
            "reference_reservation": "VOY-2",
        },
    ])
    df_clean, errors = transform_trips(df_raw, {10, 11}, {10: 1, 11: 1}, "BATCH_TEST")
    assert int(df_clean.iloc[0]["duree_sejour_jours"]) == 10
    assert bool(df_clean.iloc[1]["est_voyage_annuel"]) is True
    assert pd.isna(df_clean.iloc[1]["date_depart"])
    assert any(e["code_regle"] == "TRP_MISMATCH_CONTRACT_BENEF" for e in errors)


def test_transform_services_fee_and_hypothesis():
    df_raw = pd.DataFrame([
        {
            "id_service": 1,
            "id_contrat": 10,
            "acces_inclus": "Oui",
            "frais_acces": "0 €",
            "paiement_consultations": "Selon les conditions contractuelles",
            "activation_automatique": "Oui (hypothèse de test)",
            "invitation_voyageur": "Oui (hypothèse de test)",
        }
    ])
    df_clean, _ = transform_services(df_raw, {10}, {10: "Actif"}, "BATCH_TEST")
    assert float(df_clean.iloc[0]["frais_acces_montant"]) == 0.0
    assert df_clean.iloc[0]["frais_acces_devise"] == "EUR"
    assert df_clean.iloc[0]["invitation_voyageur_configuree"] == "Autorisée (hypothèse de test)"
