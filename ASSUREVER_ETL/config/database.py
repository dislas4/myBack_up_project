"""
Gestion des connexions SQL Server via PyODBC et SQLAlchemy.
Fournit des connexions en lecture seule vers Assurever_OCR_DB et des connexions
cibles vers ASSUREVER_DWH en s'appuyant exclusivement sur la configuration .env.
"""

from contextlib import contextmanager
from typing import Generator, Optional
from urllib.parse import quote_plus

import pyodbc
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine

from config.settings import (
    SOURCE_DB,
    SQL_AUTH_MODE,
    SQL_DRIVER,
    SQL_PASSWORD,
    SQL_SERVER,
    SQL_TRUST_CERT,
    SQL_USER,
    TARGET_DWH_DB,
    setup_logger,
)

logger = setup_logger("config.database")


def build_odbc_connection_string(database: Optional[str] = None, auth_mode: Optional[str] = None) -> str:
    """Construit la chaîne de connexion ODBC sécurisée pour SQL Server."""
    db_name = database or SOURCE_DB
    mode = (auth_mode or SQL_AUTH_MODE).lower()

    parts = [
        f"DRIVER={{{SQL_DRIVER}}}",
        f"SERVER={SQL_SERVER}",
        f"DATABASE={db_name}",
    ]

    if mode == "windows":
        parts.append("Trusted_Connection=yes")
    else:
        parts.append(f"UID={SQL_USER}")
        parts.append(f"PWD={SQL_PASSWORD}")

    if "18" in SQL_DRIVER or SQL_TRUST_CERT.lower() in ("yes", "true", "1"):
        parts.append(f"TrustServerCertificate={SQL_TRUST_CERT}")

    return ";".join(parts) + ";"


def get_pyodbc_connection(database: Optional[str] = None, timeout: int = 10) -> pyodbc.Connection:
    """
    Ouvre une connexion PyODBC vers SQL Server.
    Essaie le mode configuré dans .env puis bascule sur Windows Auth en secours si nécessaire.
    """
    db_name = database or SOURCE_DB
    primary_mode = SQL_AUTH_MODE
    fallback_mode = "windows" if primary_mode == "sql" else "sql"

    last_error: Optional[Exception] = None
    for mode in (primary_mode, fallback_mode):
        if mode == "sql" and not SQL_USER:
            continue
        conn_str = build_odbc_connection_string(database=db_name, auth_mode=mode)
        try:
            conn = pyodbc.connect(conn_str, timeout=timeout)
            logger.debug("Connexion PyODBC réussie vers [%s] (mode=%s).", db_name, mode)
            return conn
        except Exception as exc:
            last_error = exc
            logger.warning("Échec connexion PyODBC vers [%s] (mode=%s) : %s", db_name, mode, exc)

    raise ConnectionError(f"Impossible de se connecter à SQL Server ({SQL_SERVER} / {db_name}) : {last_error}")


def get_sqlalchemy_engine(database: Optional[str] = None, fast_executemany: bool = True) -> Engine:
    """
    Crée un moteur SQLAlchemy pour SQL Server à partir des paramètres .env.
    """
    db_name = database or SOURCE_DB
    # Vérifie d'abord quel mode répond réellement afin que SQLAlchemy utilise le bon
    conn_mode = SQL_AUTH_MODE
    try:
        test_conn = pyodbc.connect(build_odbc_connection_string(db_name, SQL_AUTH_MODE), timeout=5)
        test_conn.close()
    except Exception:
        alt_mode = "windows" if SQL_AUTH_MODE == "sql" else "sql"
        test_conn = pyodbc.connect(build_odbc_connection_string(db_name, alt_mode), timeout=5)
        test_conn.close()
        conn_mode = alt_mode

    odbc_str = build_odbc_connection_string(database=db_name, auth_mode=conn_mode)
    url = f"mssql+pyodbc:///?odbc_connect={quote_plus(odbc_str)}"
    engine = create_engine(url, fast_executemany=fast_executemany, pool_pre_ping=True)

    with engine.connect() as conn:
        conn.execute(text("SELECT 1"))

    logger.info("Moteur SQLAlchemy initialisé pour [%s] sur %s.", db_name, SQL_SERVER)
    return engine


@contextmanager
def get_source_connection() -> Generator[pyodbc.Connection, None, None]:
    """Gestionnaire de contexte pour une connexion PyODBC vers la base source Assurever_OCR_DB."""
    conn = get_pyodbc_connection(database=SOURCE_DB)
    try:
        yield conn
    finally:
        conn.close()


@contextmanager
def get_target_connection() -> Generator[pyodbc.Connection, None, None]:
    """Gestionnaire de contexte pour une connexion PyODBC vers la base cible ASSUREVER_DWH."""
    conn = get_pyodbc_connection(database=TARGET_DWH_DB)
    try:
        yield conn
    finally:
        conn.close()


def ensure_database_exists(database_name: Optional[str] = None) -> None:
    """Crée la base SQL Server cible si elle n'existe pas encore (via master)."""
    db_target = database_name or TARGET_DWH_DB
    if not db_target.replace("_", "").isalnum():
        raise ValueError(f"Nom de base invalide : {db_target}")

    conn = get_pyodbc_connection(database="master")
    try:
        conn.autocommit = True
        cursor = conn.cursor()
        cursor.execute(
            f"IF DB_ID(?) IS NULL BEGIN CREATE DATABASE [{db_target}]; END",
            (db_target,),
        )
        logger.info("Base cible [%s] vérifiée / prête.", db_target)
    finally:
        conn.close()


def execute_sql_script(sql_path: str, database: Optional[str] = None) -> None:
    """
    Exécute un script SQL (.sql) découpé par lots `GO` sur la base cible
    dans des transactions sécurisées.
    """
    import re
    from pathlib import Path

    db_target = database or TARGET_DWH_DB
    content = Path(sql_path).read_text(encoding="utf-8")
    batches = [b.strip() for b in re.split(r"^\s*GO\s*$", content, flags=re.IGNORECASE | re.MULTILINE) if b.strip()]

    conn = get_pyodbc_connection(database=db_target)
    try:
        cursor = conn.cursor()
        for batch in batches:
            cursor.execute(batch)
        conn.commit()
        logger.info("Script SQL exécuté avec succès sur [%s] : %s", db_target, Path(sql_path).name)
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
