"""
ORCHESTRATEUR PRINCIPAL DU PIPELINE ETL ASSUREVER (`ASSUREVER_DWH`)
==================================================================
Exécute de bout en bout :
  1. (Optionnel) Profiling avant nettoyage (`--with-profiling`)
  2. Initialisation `ASSUREVER_DWH` & schémas (`bronze`, `silver`, `gold`, `mart`, `ml`, `audit`)
  3. Extraction incrémentale vers `bronze`
  4. Nettoyage, validation & audit DQ vers `silver`
  5. Modélisation dimensionnelle en étoile vers `gold`
  6. Déploiement `mart` & `ml` + rapport qualité après nettoyage

Usage :
  python main.py
  python main.py --with-profiling
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from audit.etl_logger import ETLAuditManager, generate_batch_id, initialize_dwh_schemas
from config.settings import setup_logger
from loading.load_bronze import run_bronze_pipeline
from loading.load_gold import run_gold_pipeline
from loading.load_silver import run_silver_pipeline
from profiling.data_profiling import profile_database
from reports.quality_report import generate_after_cleaning_report

logger = setup_logger("main", "etl_pipeline.log")


def run_full_pipeline(with_profiling: bool = False) -> None:
    """Exécute le pipeline ETL ASSUREVER complet avec traçabilité maître."""
    master_batch = generate_batch_id("FULL")
    initialize_dwh_schemas()

    master_audit = ETLAuditManager("PIPELINE_COMPLET_ASSUREVER", batch_id=master_batch)
    master_audit.start_execution()

    logger.info("=" * 75)
    logger.info("DÉMARRAGE PIPELINE COMPLET ASSUREVER | batch_id=%s", master_batch)
    logger.info("=" * 75)

    try:
        if with_profiling:
            logger.info("[1/5] Exécution du profiling source...")
            profile_database()

        logger.info("[2/5] Alimentation Bronze (incrémentale)...")
        res_bronze = run_bronze_pipeline(incremental=True, batch_id=master_batch)

        logger.info("[3/5] Nettoyage et alimentation Silver...")
        res_silver = run_silver_pipeline(batch_id=master_batch)

        logger.info("[4/5] Alimentation Gold (Dimensions, Faits, Bridge)...")
        res_gold = run_gold_pipeline(batch_id=master_batch)

        logger.info("[5/5] Déploiement Data Marts, ML et rapport qualité...")
        res_rep = generate_after_cleaning_report()

        master_audit.end_execution(
            statut="SUCCESS",
            lignes_lues=res_silver["total_read"],
            lignes_inserees=res_gold["total_inserted"],
            lignes_rejetees=res_silver["total_rejected"],
        )

        print("\n" + "=" * 75)
        print(f"  PIPELINE COMPLET TERMINÉ AVEC SUCCÈS | batch_id = {master_batch}")
        print("=" * 75)
        print(f"  • Bronze : {res_bronze['total_inserted']} nouvelle(s) ligne(s) insérée(s)")
        print(f"  • Silver : {res_silver['total_inserted']} ligne(s) | DQ={res_silver['dq_logged']} {res_silver['dq_by_severity']}")
        print(f"  • Gold   : {res_gold['total_inserted']} ligne(s) (Dimensions + Faits + Bridge)")
        print(f"  • Rapport qualité : {res_rep['xlsx_path']}")
        print("=" * 75)

    except Exception as exc:
        master_audit.log_technical_error("MAIN_PIPELINE", "EXECUTION", str(exc), exc=exc)
        master_audit.end_execution(statut="FAILED", message_erreur=str(exc))
        raise


def main() -> None:
    parser = argparse.ArgumentParser(description="Pipeline ETL ASSUREVER -> ASSUREVER_DWH")
    parser.add_argument(
        "--with-profiling",
        action="store_true",
        help="Exécute également le profiling source complet avant l'extraction Bronze.",
    )
    args = parser.parse_args()
    run_full_pipeline(with_profiling=args.with_profiling)


if __name__ == "__main__":
    main()
