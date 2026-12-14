"""
PHASE 2 — CHARGEMENT DE LA COUCHE BRONZE (`ASSUREVER_DWH.bronze`)
==================================================================
Crée les 5 tables `bronze.*_Raw` si elles n'existent pas et charge les données
brutes extraites de `Assurever_OCR_DB` par lots (chunks), de façon incrémentale
et idempotente (sans aucune duplication en cas de réexécution).
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any, Callable, Dict, Iterator, List, Optional, Tuple

import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from audit.etl_logger import ETLAuditManager, initialize_dwh_schemas
from config.database import get_target_connection
from config.settings import BATCH_SIZE, setup_logger
from extraction.extract_contracts import extract_contracts
from extraction.extract_documents import extract_documents
from extraction.extract_services import extract_services
from extraction.extract_travelers import extract_travelers
from extraction.extract_trips import extract_trips

logger = setup_logger("loading.load_bronze", "bronze.log")

BRONZE_DDL = """
IF OBJECT_ID('bronze.Documents_Raw', 'U') IS NULL
BEGIN
    CREATE TABLE bronze.Documents_Raw (
        id_bronze                BIGINT IDENTITY(1,1) PRIMARY KEY,
        id_document              INT            NOT NULL,
        nom_fichier              NVARCHAR(255)  NOT NULL,
        numero_doc               NVARCHAR(50)   NULL,
        type_fichier             NVARCHAR(20)   NULL,
        score_confiance          DECIMAL(5,2)   NULL,
        qualite_ocr              NVARCHAR(50)   NULL,
        titre_document           NVARCHAR(500)  NULL,
        cas_teste                NVARCHAR(MAX)  NULL,
        resultat_attendu         NVARCHAR(MAX)  NULL,
        objet_email              NVARCHAR(500)  NULL,
        taille_fichier_octets    BIGINT         NULL,
        taille_binaire_detectee  BIGINT         NULL,
        date_import              DATETIME       NULL,
        batch_id                 NVARCHAR(64)   NOT NULL,
        date_extraction          DATETIME2      NOT NULL,
        source_system            NVARCHAR(100)  NOT NULL,
        CONSTRAINT UQ_Bronze_Documents_SourceId UNIQUE (id_document)
    );
END;

IF OBJECT_ID('bronze.Contrats_Raw', 'U') IS NULL
BEGIN
    CREATE TABLE bronze.Contrats_Raw (
        id_bronze                   BIGINT IDENTITY(1,1) PRIMARY KEY,
        id_contrat                  INT            NOT NULL,
        id_document                 INT            NOT NULL,
        reference_contrat           NVARCHAR(100)  NULL,
        reference_dossier           NVARCHAR(100)  NULL,
        partenaire                  NVARCHAR(100)  NULL,
        date_souscription           NVARCHAR(50)   NULL,
        produit_assurance           NVARCHAR(200)  NULL,
        statut_contrat              NVARCHAR(100)  NULL,
        formule                     NVARCHAR(100)  NULL,
        debut_couverture            NVARCHAR(50)   NULL,
        fin_couverture              NVARCHAR(50)   NULL,
        anciennes_dates_couverture  NVARCHAR(100)  NULL,
        nouvelles_dates_couverture  NVARCHAR(100)  NULL,
        date_modification           NVARCHAR(50)   NULL,
        date_annulation             NVARCHAR(50)   NULL,
        motif_annulation            NVARCHAR(500)  NULL,
        date_retractation           NVARCHAR(50)   NULL,
        code_activation_concerne    NVARCHAR(100)  NULL,
        date_envoi_code             NVARCHAR(50)   NULL,
        expiration_code             NVARCHAR(50)   NULL,
        type_demande                NVARCHAR(200)  NULL,
        duree_maximale_par_voyage   NVARCHAR(100)  NULL,
        identifiant_notification    NVARCHAR(100)  NULL,
        numero_envoi                NVARCHAR(50)   NULL,
        nombre_beneficiaires        INT            NULL,
        batch_id                    NVARCHAR(64)   NOT NULL,
        date_extraction             DATETIME2      NOT NULL,
        source_system               NVARCHAR(100)  NOT NULL,
        CONSTRAINT UQ_Bronze_Contrats_SourceId UNIQUE (id_contrat)
    );
END;

IF OBJECT_ID('bronze.Voyageurs_Raw', 'U') IS NULL
BEGIN
    CREATE TABLE bronze.Voyageurs_Raw (
        id_bronze                 BIGINT IDENTITY(1,1) PRIMARY KEY,
        id_voyageur               INT            NOT NULL,
        id_contrat                INT            NOT NULL,
        id_document               INT            NOT NULL,
        identifiant_beneficiaire  NVARCHAR(100)  NULL,
        role_voyageur             NVARCHAR(100)  NULL,
        civilite                  NVARCHAR(20)   NULL,
        nom                       NVARCHAR(100)  NULL,
        prenom                    NVARCHAR(100)  NULL,
        nom_complet               NVARCHAR(200)  NULL,
        date_naissance            NVARCHAR(50)   NULL,
        email                     NVARCHAR(255)  NULL,
        statut_email              NVARCHAR(50)   NULL,
        telephone                 NVARCHAR(50)   NULL,
        pays_residence            NVARCHAR(100)  NULL,
        langue_preferee           NVARCHAR(50)   NULL,
        batch_id                  NVARCHAR(64)   NOT NULL,
        date_extraction           DATETIME2      NOT NULL,
        source_system             NVARCHAR(100)  NOT NULL,
        CONSTRAINT UQ_Bronze_Voyageurs_SourceId UNIQUE (id_voyageur)
    );
END;

IF OBJECT_ID('bronze.Voyages_Raw', 'U') IS NULL
BEGIN
    CREATE TABLE bronze.Voyages_Raw (
        id_bronze              BIGINT IDENTITY(1,1) PRIMARY KEY,
        id_voyage              INT            NOT NULL,
        id_contrat             INT            NOT NULL,
        destination            NVARCHAR(255)  NULL,
        ville_arrivee          NVARCHAR(100)  NULL,
        date_depart            NVARCHAR(50)   NULL,
        date_retour            NVARCHAR(50)   NULL,
        nombre_voyageurs       INT            NULL,
        agence_distributrice   NVARCHAR(255)  NULL,
        reference_reservation  NVARCHAR(100)  NULL,
        batch_id               NVARCHAR(64)   NOT NULL,
        date_extraction        DATETIME2      NOT NULL,
        source_system          NVARCHAR(100)  NOT NULL,
        CONSTRAINT UQ_Bronze_Voyages_SourceId UNIQUE (id_voyage)
    );
END;

IF OBJECT_ID('bronze.Services_Raw', 'U') IS NULL
BEGIN
    CREATE TABLE bronze.Services_Raw (
        id_bronze               BIGINT IDENTITY(1,1) PRIMARY KEY,
        id_service              INT            NOT NULL,
        id_contrat              INT            NOT NULL,
        acces_inclus            NVARCHAR(100)  NULL,
        frais_acces             NVARCHAR(50)   NULL,
        paiement_consultations  NVARCHAR(255)  NULL,
        activation_automatique  NVARCHAR(100)  NULL,
        invitation_voyageur     NVARCHAR(100)  NULL,
        batch_id                NVARCHAR(64)   NOT NULL,
        date_extraction         DATETIME2      NOT NULL,
        source_system           NVARCHAR(100)  NOT NULL,
        CONSTRAINT UQ_Bronze_Services_SourceId UNIQUE (id_service)
    );
END;
"""


def create_bronze_tables() -> None:
    """Crée les 5 tables `bronze.*_Raw` dans `ASSUREVER_DWH` de manière idempotente."""
    with get_target_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(BRONZE_DDL)
        conn.commit()
    logger.info("Tables Bronze vérifiées / créées dans ASSUREVER_DWH.")


def _get_watermark(table_name: str, pk_col: str, date_col: Optional[str] = None) -> Tuple[Optional[int], Optional[Any]]:
    """Récupère le dernier ID source (et date_import éventuelle) déjà présents en Bronze."""
    with get_target_connection() as conn:
        cursor = conn.cursor()
        if date_col:
            cursor.execute(f"SELECT MAX([{pk_col}]), MAX([{date_col}]) FROM bronze.[{table_name}]")
        else:
            cursor.execute(f"SELECT MAX([{pk_col}]), NULL FROM bronze.[{table_name}]")
        row = cursor.fetchone()
        if row and row[0] is not None:
            return int(row[0]), row[1]
    return None, None


def _df_to_sql_rows(df: pd.DataFrame) -> List[Tuple[Any, ...]]:
    """Convertit un DataFrame Pandas en tuples Python compatibles PyODBC (NaN/NaT -> None)."""
    clean_df = df.astype(object).where(pd.notna(df), None)
    rows: List[Tuple[Any, ...]] = []
    for rec in clean_df.itertuples(index=False, name=None):
        converted = tuple(
            v.to_pydatetime() if hasattr(v, "to_pydatetime") else (None if v is np.nan else v)
            for v in rec
        )
        rows.append(converted)
    return rows


def _load_chunks_to_bronze(
    target_table: str,
    pk_col: str,
    chunk_iter: Iterator[pd.DataFrame],
) -> Tuple[int, int]:
    """
    Insère les chunks en base Bronze de façon transactionnelle et idempotente.
    Retourne `(lignes_lues, lignes_inserees)`.
    """
    total_read = 0
    total_inserted = 0

    with get_target_connection() as conn:
        cursor = conn.cursor()
        cursor.fast_executemany = True

        # Ensemble des IDs déjà présents pour garantir l'idempotence même en cas de relance
        cursor.execute(f"SELECT [{pk_col}] FROM bronze.[{target_table}]")
        existing_ids = {int(r[0]) for r in cursor.fetchall()}

        for chunk in chunk_iter:
            total_read += len(chunk)
            new_chunk = chunk[~chunk[pk_col].astype(int).isin(existing_ids)]
            if new_chunk.empty:
                continue

            cols = list(new_chunk.columns)
            cols_sql = ", ".join(f"[{c}]" for c in cols)
            placeholders = ", ".join("?" for _ in cols)
            insert_sql = f"INSERT INTO bronze.[{target_table}] ({cols_sql}) VALUES ({placeholders})"

            rows = _df_to_sql_rows(new_chunk)
            cursor.executemany(insert_sql, rows)
            conn.commit()

            existing_ids.update(int(x) for x in new_chunk[pk_col].tolist())
            total_inserted += len(rows)

    logger.info(
        "Chargement [bronze.%s] : %d lue(s), %d insérée(s).",
        target_table,
        total_read,
        total_inserted,
    )
    return total_read, total_inserted


def run_bronze_pipeline(incremental: bool = True, batch_id: Optional[str] = None) -> Dict[str, Any]:
    """
    Exécute l'extraction et le chargement complet de la couche Bronze.
    Si `incremental=True`, ne lit depuis `Assurever_OCR_DB` que les nouveaux enregistrements.
    """
    initialize_dwh_schemas()
    create_bronze_tables()

    audit = ETLAuditManager("PIPELINE_BRONZE", batch_id=batch_id)
    audit.start_execution()

    jobs: List[Tuple[str, str, Optional[str], Callable[..., Iterator[pd.DataFrame]]]] = [
        ("Documents_Raw", "id_document", "date_import", extract_documents),
        ("Contrats_Raw", "id_contrat", None, extract_contracts),
        ("Voyageurs_Raw", "id_voyageur", None, extract_travelers),
        ("Voyages_Raw", "id_voyage", None, extract_trips),
        ("Services_Raw", "id_service", None, extract_services),
    ]

    total_read = 0
    total_inserted = 0
    summary: Dict[str, Dict[str, int]] = {}

    try:
        for target_table, pk_col, date_col, extractor_fn in jobs:
            last_id, last_dt = (None, None)
            if incremental:
                last_id, last_dt = _get_watermark(target_table, pk_col, date_col=date_col)

            if date_col and incremental:
                chunks = extractor_fn(
                    batch_id=audit.batch_id,
                    last_id=last_id,
                    last_date_import=last_dt,
                    chunk_size=BATCH_SIZE,
                )
            else:
                chunks = extractor_fn(
                    batch_id=audit.batch_id,
                    last_id=last_id,
                    chunk_size=BATCH_SIZE,
                )

            read_cnt, ins_cnt = _load_chunks_to_bronze(target_table, pk_col, chunks)
            total_read += read_cnt
            total_inserted += ins_cnt
            summary[f"bronze.{target_table}"] = {"lues": read_cnt, "inserees": ins_cnt}

        audit.end_execution(
            statut="SUCCESS",
            lignes_lues=total_read,
            lignes_inserees=total_inserted,
            lignes_rejetees=0,
        )
        return {
            "batch_id": audit.batch_id,
            "total_read": total_read,
            "total_inserted": total_inserted,
            "tables": summary,
        }

    except Exception as exc:
        audit.log_technical_error("BRONZE_LOAD", "LOAD", str(exc), exc=exc)
        audit.end_execution(
            statut="FAILED",
            lignes_lues=total_read,
            lignes_inserees=total_inserted,
            message_erreur=str(exc),
        )
        raise


if __name__ == "__main__":
    res = run_bronze_pipeline(incremental=True)
    print("\n=== RÉSULTAT CHARGEMENT BRONZE ===")
    print(f"Batch ID : {res['batch_id']}")
    for tbl, stats in res["tables"].items():
        print(f"  • {tbl:<25} : {stats['lues']} lue(s), {stats['inserees']} insérée(s)")
    print(f"TOTAL : {res['total_read']} lue(s), {res['total_inserted']} insérée(s)")
