"""
Socle commun d'extraction incrémentale par lots depuis `Assurever_OCR_DB`.
Conserve les données brutes sans aucune altération et ajoute uniquement les
métadonnées techniques (`batch_id`, `date_extraction`, `source_system`).
"""

from __future__ import annotations

from datetime import datetime
from typing import Iterator, List, Optional

import pandas as pd
from sqlalchemy import text

from config.database import get_sqlalchemy_engine
from config.settings import BATCH_SIZE, SOURCE_DB, SOURCE_SCHEMA, setup_logger

logger = setup_logger("extraction.base")


def extract_table_in_chunks(
    table_name: str,
    columns: List[str],
    pk_column: str,
    batch_id: str,
    last_pk_value: Optional[int] = None,
    last_date_import: Optional[datetime] = None,
    date_column: Optional[str] = None,
    chunk_size: int = BATCH_SIZE,
) -> Iterator[pd.DataFrame]:
    """
    Extrait une table source par lots (chunks) sans modifier les valeurs métier.
    Supporte l'extraction incrémentale via `last_pk_value` (et `last_date_import`
    si `date_column` est fourni).
    """
    engine = get_sqlalchemy_engine(SOURCE_DB)
    cols_sql = ", ".join(columns)
    where_clauses: List[str] = []
    params: dict = {}

    if last_pk_value is not None and last_date_import is not None and date_column:
        where_clauses.append(f"([{pk_column}] > :last_pk OR [{date_column}] > :last_dt)")
        params["last_pk"] = int(last_pk_value)
        params["last_dt"] = last_date_import
    elif last_pk_value is not None:
        where_clauses.append(f"[{pk_column}] > :last_pk")
        params["last_pk"] = int(last_pk_value)

    where_sql = f"WHERE {' AND '.join(where_clauses)}" if where_clauses else ""
    sql = text(
        f"SELECT {cols_sql} FROM [{SOURCE_SCHEMA}].[{table_name}] "
        f"{where_sql} ORDER BY [{pk_column}] ASC"
    )

    extraction_ts = datetime.now()
    total_read = 0

    with engine.connect() as conn:
        for chunk in pd.read_sql(sql, conn, params=params, chunksize=chunk_size):
            if chunk.empty:
                continue
            chunk = chunk.copy()
            chunk["batch_id"] = batch_id
            chunk["date_extraction"] = extraction_ts
            chunk["source_system"] = SOURCE_DB
            total_read += len(chunk)
            yield chunk

    logger.info(
        "Extraction [%s.%s] terminée : %d ligne(s) lue(s) (watermark %s > %s).",
        SOURCE_SCHEMA,
        table_name,
        total_read,
        pk_column,
        last_pk_value,
    )
