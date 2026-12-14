"""
Gestionnaire d'audit ETL et de traçabilité SQL Server (`ASSUREVER_DWH.audit`).
Enregistre chaque exécution de pipeline (`audit.ETL_Execution`), les erreurs
techniques (`audit.ETL_Error_Log`) et les anomalies de qualité (`audit.Data_Quality_Errors`).
"""

from __future__ import annotations

import sys
import traceback
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from config.database import ensure_database_exists, execute_sql_script, get_target_connection
from config.settings import TARGET_DWH_DB, WAREHOUSE_DIR, setup_logger

logger = setup_logger("audit.etl_logger")


def generate_batch_id(prefix: str = "BATCH") -> str:
    """Génère un identifiant unique de lot horodaté (ex: BATCH_20261207_142500_a1b2c3)."""
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    short_uid = uuid.uuid4().hex[:6]
    return f"{prefix}_{ts}_{short_uid}"


def initialize_dwh_schemas() -> None:
    """
    Garantit l'existence de la base `ASSUREVER_DWH`, des 6 schémas
    (`bronze`, `silver`, `gold`, `mart`, `ml`, `audit`) et des tables d'audit.
    """
    ensure_database_exists(TARGET_DWH_DB)
    schema_sql = WAREHOUSE_DIR / "create_schemas.sql"
    execute_sql_script(str(schema_sql), database=TARGET_DWH_DB)
    logger.info("Schémas et tables d'audit initialisés dans [%s].", TARGET_DWH_DB)


class ETLAuditManager:
    """Gestionnaire transactionnel des logs d'audit en base SQL Server."""

    def __init__(self, nom_pipeline: str, batch_id: Optional[str] = None) -> None:
        self.nom_pipeline = nom_pipeline
        self.batch_id = batch_id or generate_batch_id()
        self.id_execution: Optional[int] = None
        self.start_time: Optional[datetime] = None

    def start_execution(self) -> int:
        """Démarre une exécution traçable dans `audit.ETL_Execution`."""
        self.start_time = datetime.now()
        with get_target_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO audit.ETL_Execution (batch_id, nom_pipeline, date_debut, statut)
                OUTPUT INSERTED.id_execution
                VALUES (?, ?, SYSDATETIME(), 'RUNNING')
                """,
                (self.batch_id, self.nom_pipeline),
            )
            self.id_execution = int(cursor.fetchone()[0])
            conn.commit()

        logger.info(
            "Exécution ETL démarrée | id_execution=%s | batch_id=%s | pipeline=%s",
            self.id_execution,
            self.batch_id,
            self.nom_pipeline,
        )
        return self.id_execution

    def end_execution(
        self,
        statut: str = "SUCCESS",
        lignes_lues: int = 0,
        lignes_inserees: int = 0,
        lignes_rejetees: int = 0,
        message_erreur: Optional[str] = None,
    ) -> None:
        """Clôture l'exécution courante avec ses compteurs et sa durée."""
        if self.id_execution is None:
            return
        duree = (datetime.now() - self.start_time).total_seconds() if self.start_time else 0.0
        with get_target_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                UPDATE audit.ETL_Execution
                SET date_fin = SYSDATETIME(),
                    duree_secondes = ?,
                    statut = ?,
                    lignes_lues = ?,
                    lignes_inserees = ?,
                    lignes_rejetees = ?,
                    message_erreur = ?
                WHERE id_execution = ?
                """,
                (
                    round(duree, 3),
                    statut,
                    int(lignes_lues),
                    int(lignes_inserees),
                    int(lignes_rejetees),
                    message_erreur,
                    self.id_execution,
                ),
            )
            conn.commit()

        logger.info(
            "Exécution ETL terminée | batch_id=%s | statut=%s | lues=%d | insérées=%d | rejetées=%d | durée=%.2fs",
            self.batch_id,
            statut,
            lignes_lues,
            lignes_inserees,
            lignes_rejetees,
            duree,
        )

    def log_technical_error(
        self,
        etape: str,
        type_erreur: str,
        message_erreur: str,
        table_cible: Optional[str] = None,
        exc: Optional[BaseException] = None,
    ) -> None:
        """Enregistre une erreur technique dans `audit.ETL_Error_Log`."""
        details = "".join(traceback.format_exception(type(exc), exc, exc.__traceback__)) if exc else None
        logger.error("[%s][%s] %s (%s)", etape, type_erreur, message_erreur, table_cible or "-")
        try:
            with get_target_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    """
                    INSERT INTO audit.ETL_Error_Log
                    (batch_id, etape, type_erreur, table_cible, message_erreur, details_technique)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (self.batch_id, etape, type_erreur, table_cible, str(message_erreur), details),
                )
                conn.commit()
        except Exception as db_exc:
            logger.critical("Impossible d'écrire dans audit.ETL_Error_Log : %s", db_exc)

    def log_dq_errors_batch(self, errors: List[Dict[str, Any]]) -> int:
        """Insère en lot une liste d'anomalies Data Quality dans `audit.Data_Quality_Errors`."""
        if not errors:
            return 0
        rows = [
            (
                self.batch_id,
                str(e.get("table_source", "")),
                None if e.get("id_source") is None else str(e.get("id_source")),
                str(e.get("colonne_concernee", "")),
                str(e.get("severite", "INFO")),
                str(e.get("code_regle", "")),
                str(e.get("regle_validation", "")),
                None if e.get("valeur_originale") is None else str(e.get("valeur_originale")),
                None if e.get("valeur_transformee") is None else str(e.get("valeur_transformee")),
                str(e.get("decision_ligne", "ACCEPTED")),
            )
            for e in errors
        ]
        with get_target_connection() as conn:
            cursor = conn.cursor()
            cursor.fast_executemany = True
            cursor.executemany(
                """
                INSERT INTO audit.Data_Quality_Errors
                (batch_id, table_source, id_source, colonne_concernee, severite,
                 code_regle, regle_validation, valeur_originale, valeur_transformee, decision_ligne)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                rows,
            )
            conn.commit()
        logger.info("Audit DQ : %d anomalie(s) enregistrée(s) pour batch_id=%s.", len(rows), self.batch_id)
        return len(rows)


def verify_dwh_initialization() -> Dict[str, Any]:
    """Initialise les schémas/tables d'audit et vérifie leur création dans ASSUREVER_DWH."""
    initialize_dwh_schemas()
    mgr = ETLAuditManager("INIT_DWH_SCHEMAS")
    mgr.start_execution()
    try:
        with get_target_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT name FROM sys.schemas
                WHERE name IN ('bronze', 'silver', 'gold', 'mart', 'ml', 'audit')
                ORDER BY name
                """
            )
            schemas = [r[0] for r in cursor.fetchall()]

            cursor.execute(
                """
                SELECT TABLE_SCHEMA + '.' + TABLE_NAME
                FROM INFORMATION_SCHEMA.TABLES
                WHERE TABLE_SCHEMA = 'audit'
                ORDER BY TABLE_NAME
                """
            )
            audit_tables = [r[0] for r in cursor.fetchall()]

        mgr.end_execution(statut="SUCCESS", lignes_lues=0, lignes_inserees=0, lignes_rejetees=0)
        return {"schemas": schemas, "audit_tables": audit_tables, "batch_id": mgr.batch_id}
    except Exception as exc:
        mgr.log_technical_error("INIT_SCHEMAS", "EXECUTION", str(exc), exc=exc)
        mgr.end_execution(statut="FAILED", message_erreur=str(exc))
        raise


if __name__ == "__main__":
    import sys
    from pathlib import Path

    root = Path(__file__).resolve().parent.parent
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))

    res = verify_dwh_initialization()
    print("Schémas DWH créés/vérifiés :", res["schemas"])
    print("Tables audit créées/vérifiées :", res["audit_tables"])
    print("Exécution audit enregistrée (batch_id) :", res["batch_id"])
