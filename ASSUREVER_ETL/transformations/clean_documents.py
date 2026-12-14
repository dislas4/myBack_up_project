"""
Module de nettoyage et validation Silver pour `bronze.Documents_Raw` -> `silver.Documents_Nettoyes`.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Tuple

import pandas as pd

from quality.anomaly_detection import AnomalyCollector
from quality.duplicates import mark_document_duplicates
from quality.validation import clean_text


def transform_documents(df_raw: pd.DataFrame, batch_id: str) -> Tuple[pd.DataFrame, List[Dict[str, Any]]]:
    """
    Nettoie et valide les documents extraits sans supprimer les documents
    à faible score OCR ni les documents hors périmètre.
    """
    collector = AnomalyCollector("Documents_Fichiers")
    if df_raw.empty:
        return pd.DataFrame(), []

    df = mark_document_duplicates(df_raw)
    now_dt = datetime.now()
    records: List[Dict[str, Any]] = []

    for _, row in df.iterrows():
        id_doc = int(row["id_document"])
        nom_fichier, mod_nom = clean_text(row.get("nom_fichier"))
        numero_doc, _ = clean_text(row.get("numero_doc"))

        raw_type, _ = clean_text(row.get("type_fichier"))
        type_fichier = raw_type.upper() if raw_type else None

        raw_qual, _ = clean_text(row.get("qualite_ocr"))
        qualite_ocr = raw_qual.upper() if raw_qual else None

        titre_document, mod_titre = clean_text(row.get("titre_document"), fix_mojibake_sep=True)
        cas_teste, _ = clean_text(row.get("cas_teste"))
        resultat_attendu, _ = clean_text(row.get("resultat_attendu"))
        objet_email, mod_obj = clean_text(row.get("objet_email"))

        # Score OCR numérique et bornes [0, 100]
        score_num = pd.to_numeric(row.get("score_confiance"), errors="coerce")
        score_val = round(float(score_num), 2) if pd.notna(score_num) else None

        # Date d'import
        date_import = pd.to_datetime(row.get("date_import"), errors="coerce")
        date_import_val = date_import.to_pydatetime() if pd.notna(date_import) else None

        est_doublon = bool(row.get("est_doublon_document", False))
        est_hors_perimetre = False
        necessite_verif = False
        statut_qualite = "ACCEPTED"

        if not nom_fichier:
            statut_qualite = "QUARANTINE"
            necessite_verif = True
            collector.add(
                id_doc, "nom_fichier", "CRITICAL", "DOC_MISSING_FILENAME",
                "Nom de fichier manquant", row.get("nom_fichier"), None, "QUARANTINE"
            )

        if score_val is None or score_val < 0 or score_val > 100:
            statut_qualite = "QUARANTINE"
            necessite_verif = True
            collector.add(
                id_doc, "score_confiance", "CRITICAL", "DOC_SCORE_OUT_OF_RANGE",
                "Score OCR absent ou hors bornes [0-100]", row.get("score_confiance"), score_val, "QUARANTINE"
            )
        elif score_val < 50:
            est_hors_perimetre = True
            statut_qualite = "QUARANTINE"
            necessite_verif = True
            collector.add(
                id_doc, "score_confiance", "CRITICAL", "DOC_OUT_OF_SCOPE_LOW_OCR",
                "Score OCR très faible (<50%) : document potentiellement hors périmètre assurance",
                score_val, score_val, "QUARANTINE"
            )
        elif score_val < 85 or qualite_ocr == "ATTENTION":
            necessite_verif = True
            collector.add(
                id_doc, "score_confiance", "WARNING", "DOC_LOW_OCR_REVIEW",
                "Score OCR < 85% ou qualité ATTENTION : vérification manuelle requise",
                score_val, score_val, "ACCEPTED"
            )

        if est_doublon:
            collector.add(
                id_doc, "nom_fichier", "WARNING", "DOC_DUPLICATE_FILENAME",
                "Nom de fichier dupliqué détecté", row.get("nom_fichier"), nom_fichier, "ACCEPTED"
            )

        if date_import_val and date_import_val > now_dt:
            collector.add(
                id_doc, "date_import", "WARNING", "DOC_FUTURE_IMPORT_DATE",
                "Date d'importation dans le futur", row.get("date_import"), date_import_val, "ACCEPTED"
            )

        if mod_titre:
            collector.add(
                id_doc, "titre_document", "INFO", "DOC_TITLE_NORMALIZED",
                "Normalisation espaces/séparateur du titre document",
                row.get("titre_document"), titre_document, "ACCEPTED"
            )
        if mod_obj or mod_nom:
            collector.add(
                id_doc, "objet_email", "INFO", "DOC_TEXT_TRIMMED",
                "Suppression d'espaces superflus",
                row.get("objet_email"), objet_email, "ACCEPTED"
            )

        records.append({
            "id_document": id_doc,
            "nom_fichier": nom_fichier or f"SANS_NOM_{id_doc}",
            "numero_doc": numero_doc,
            "type_fichier": type_fichier,
            "score_confiance": score_val,
            "qualite_ocr": qualite_ocr,
            "titre_document": titre_document,
            "cas_teste": cas_teste,
            "resultat_attendu": resultat_attendu,
            "objet_email": objet_email,
            "taille_fichier_octets": int(row["taille_fichier_octets"]) if pd.notna(row.get("taille_fichier_octets")) else None,
            "taille_binaire_detectee": int(row["taille_binaire_detectee"]) if pd.notna(row.get("taille_binaire_detectee")) else None,
            "date_import": date_import_val,
            "est_doublon_document": est_doublon,
            "est_hors_perimetre_assurance": est_hors_perimetre,
            "necessite_verification_manuelle": necessite_verif,
            "statut_qualite": statut_qualite,
            "batch_id": batch_id,
        })

    return pd.DataFrame(records), collector.errors
