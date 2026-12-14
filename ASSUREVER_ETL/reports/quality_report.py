"""
PHASE 7 — GÉNÉRATION DES DATA MARTS, DATASETS ML & RAPPORT QUALITÉ APRÈS NETTOYAGE
===================================================================================
1. Déploie `warehouse/create_marts.sql` et `warehouse/create_ml_datasets.sql`.
2. Mesure l'amélioration de la qualité entre Bronze et Silver.
3. Exporte le rapport complet CSV & Excel dans `output/`.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any, Dict

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from audit.etl_logger import ETLAuditManager
from config.database import execute_sql_script, get_sqlalchemy_engine
from config.settings import OUTPUT_DIR, TARGET_DWH_DB, WAREHOUSE_DIR, setup_logger

logger = setup_logger("reports.quality_report", "reports.log")


def deploy_marts_and_ml() -> None:
    """Crée / met à jour les vues analytiques `mart.*` et `ml.*` dans ASSUREVER_DWH."""
    execute_sql_script(str(WAREHOUSE_DIR / "create_marts.sql"), database=TARGET_DWH_DB)
    execute_sql_script(str(WAREHOUSE_DIR / "create_ml_datasets.sql"), database=TARGET_DWH_DB)


def generate_after_cleaning_report() -> Dict[str, Any]:
    """Compare Bronze vs Silver, extrait les synthèses Audit, Mart et ML, et exporte Excel/CSV."""
    audit = ETLAuditManager("PIPELINE_MARTS_ML_REPORT")
    audit.start_execution()

    try:
        deploy_marts_and_ml()
        engine = get_sqlalchemy_engine(TARGET_DWH_DB)

        with engine.connect() as conn:
            # 1. Comparatif Bronze vs Silver
            df_compare = pd.read_sql("""
                SELECT 'Documents' AS Entite,
                       (SELECT COUNT(*) FROM bronze.Documents_Raw) AS Lignes_Bronze,
                       (SELECT COUNT(*) FROM silver.Documents_Nettoyes) AS Lignes_Silver,
                       (SELECT COUNT(*) FROM silver.Documents_Nettoyes WHERE statut_qualite = 'ACCEPTED') AS Silver_Accepted,
                       (SELECT COUNT(*) FROM silver.Documents_Nettoyes WHERE statut_qualite = 'QUARANTINE') AS Silver_Quarantine,
                       (SELECT COUNT(*) FROM silver.Documents_Nettoyes WHERE est_hors_perimetre_assurance = 1) AS Hors_Perimetre
                UNION ALL
                SELECT 'Contrats',
                       (SELECT COUNT(*) FROM bronze.Contrats_Raw),
                       (SELECT COUNT(*) FROM silver.Contrats_Nettoyes),
                       (SELECT COUNT(*) FROM silver.Contrats_Nettoyes WHERE statut_qualite = 'ACCEPTED'),
                       (SELECT COUNT(*) FROM silver.Contrats_Nettoyes WHERE statut_qualite = 'QUARANTINE'),
                       (SELECT COUNT(*) FROM silver.Contrats_Nettoyes WHERE est_doublon_contrat = 1)
                UNION ALL
                SELECT 'Voyageurs',
                       (SELECT COUNT(*) FROM bronze.Voyageurs_Raw),
                       (SELECT COUNT(*) FROM silver.Voyageurs_Nettoyes),
                       (SELECT COUNT(*) FROM silver.Voyageurs_Nettoyes WHERE statut_qualite = 'ACCEPTED'),
                       (SELECT COUNT(*) FROM silver.Voyageurs_Nettoyes WHERE statut_qualite = 'QUARANTINE'),
                       (SELECT COUNT(*) FROM silver.Voyageurs_Nettoyes WHERE email_valide = 0)
                UNION ALL
                SELECT 'Voyages',
                       (SELECT COUNT(*) FROM bronze.Voyages_Raw),
                       (SELECT COUNT(*) FROM silver.Voyages_Nettoyes),
                       (SELECT COUNT(*) FROM silver.Voyages_Nettoyes WHERE statut_qualite = 'ACCEPTED'),
                       (SELECT COUNT(*) FROM silver.Voyages_Nettoyes WHERE statut_qualite = 'QUARANTINE'),
                       (SELECT COUNT(*) FROM silver.Voyages_Nettoyes WHERE est_voyage_annuel = 1)
                UNION ALL
                SELECT 'Services_MyBakup',
                       (SELECT COUNT(*) FROM bronze.Services_Raw),
                       (SELECT COUNT(*) FROM silver.Services_Nettoyes),
                       (SELECT COUNT(*) FROM silver.Services_Nettoyes WHERE statut_qualite = 'ACCEPTED'),
                       (SELECT COUNT(*) FROM silver.Services_Nettoyes WHERE statut_qualite = 'QUARANTINE'),
                       (SELECT COUNT(*) FROM silver.Services_Nettoyes WHERE acces_inclus = N'À révoquer')
            """, conn)

            # 2. Synthèse des anomalies Audit DQ (dernier batch Silver)
            df_dq_summary = pd.read_sql("""
                WITH LastBatch AS (
                    SELECT TOP 1 batch_id FROM audit.ETL_Execution
                    WHERE nom_pipeline = 'PIPELINE_SILVER' AND statut = 'SUCCESS'
                    ORDER BY id_execution DESC
                )
                SELECT d.table_source, d.severite, d.code_regle, d.decision_ligne, COUNT(*) AS occurrences
                FROM audit.Data_Quality_Errors d
                INNER JOIN LastBatch lb ON d.batch_id = lb.batch_id
                GROUP BY d.table_source, d.severite, d.code_regle, d.decision_ligne
                ORDER BY
                    CASE d.severite WHEN 'CRITICAL' THEN 1 WHEN 'WARNING' THEN 2 ELSE 3 END,
                    occurrences DESC
            """, conn)

            # 3. Aperçus des Data Marts et volumes ML
            df_dm_ocr = pd.read_sql("SELECT * FROM mart.DM_Qualite_OCR", conn)
            df_dm_ctr = pd.read_sql("SELECT * FROM mart.DM_Performance_Contrats", conn)
            df_dm_trp = pd.read_sql("SELECT TOP 30 * FROM mart.DM_Analyse_Voyages ORDER BY nb_voyages DESC", conn)
            df_dm_mbk = pd.read_sql("SELECT * FROM mart.DM_MyBakup", conn)

            df_ml_counts = pd.read_sql("""
                SELECT 'ml.Features_Annulation' AS Dataset_ML, COUNT(*) AS Nb_Lignes FROM ml.Features_Annulation
                UNION ALL SELECT 'ml.Features_Documents', COUNT(*) FROM ml.Features_Documents
                UNION ALL SELECT 'ml.Features_Voyageurs', COUNT(*) FROM ml.Features_Voyageurs
                UNION ALL SELECT 'ml.Features_MyBakup', COUNT(*) FROM ml.Features_MyBakup
            """, conn)

        csv_path = OUTPUT_DIR / "rapport_qualite_apres_nettoyage.csv"
        xlsx_path = OUTPUT_DIR / "rapport_qualite_apres_nettoyage.xlsx"

        df_dq_summary.to_csv(csv_path, index=False, encoding="utf-8-sig")
        with pd.ExcelWriter(xlsx_path, engine="openpyxl") as writer:
            df_compare.to_excel(writer, sheet_name="Bronze_vs_Silver", index=False)
            df_dq_summary.to_excel(writer, sheet_name="Anomalies_DQ", index=False)
            df_dm_ocr.to_excel(writer, sheet_name="DM_Qualite_OCR", index=False)
            df_dm_ctr.to_excel(writer, sheet_name="DM_Performance_Contrats", index=False)
            df_dm_trp.to_excel(writer, sheet_name="DM_Analyse_Voyages", index=False)
            df_dm_mbk.to_excel(writer, sheet_name="DM_MyBakup", index=False)
            df_ml_counts.to_excel(writer, sheet_name="Datasets_ML", index=False)

        audit.end_execution(statut="SUCCESS", lignes_lues=len(df_dq_summary), lignes_inserees=0, lignes_rejetees=0)
        logger.info("Rapports après nettoyage générés : %s | %s", csv_path, xlsx_path)

        return {
            "df_compare": df_compare,
            "df_dq_summary": df_dq_summary,
            "df_ml_counts": df_ml_counts,
            "df_dm_ocr": df_dm_ocr,
            "df_dm_mbk": df_dm_mbk,
            "csv_path": str(csv_path),
            "xlsx_path": str(xlsx_path),
        }

    except Exception as exc:
        audit.log_technical_error("MARTS_ML_REPORT", "EXECUTION", str(exc), exc=exc)
        audit.end_execution(statut="FAILED", message_erreur=str(exc))
        raise


if __name__ == "__main__":
    res = generate_after_cleaning_report()
    print("\n=== COMPARATIF BRONZE vs SILVER ===")
    print(res["df_compare"].to_string(index=False))
    print("\n=== SYNTHÈSE ANOMALIES DQ (SILVER) ===")
    print(res["df_dq_summary"].to_string(index=False))
    print("\n=== VOLUMÉTRIE DATASETS ML ===")
    print(res["df_ml_counts"].to_string(index=False))
    print(f"\nRapports : {res['csv_path']} | {res['xlsx_path']}")
