"""
Configuration centralisée du pipeline ETL ASSUREVER.
Charge les variables d'environnement depuis le fichier .env et définit les chemins,
les tables sources et les paramètres d'exécution.
"""

import os
import logging
from pathlib import Path
from dotenv import load_dotenv

# Chemins racine du projet ETL
BASE_DIR = Path(__file__).resolve().parent.parent
ENV_PATH = BASE_DIR / ".env"
LOGS_DIR = BASE_DIR / "logs"
OUTPUT_DIR = BASE_DIR / "output"
WAREHOUSE_DIR = BASE_DIR / "warehouse"

# Création automatique des répertoires de sortie et de logs
LOGS_DIR.mkdir(parents=True, exist_ok=True)
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# Chargement des variables d'environnement depuis .env
if ENV_PATH.exists():
    load_dotenv(dotenv_path=ENV_PATH, override=True)
else:
    load_dotenv(override=True)

# Paramètres SQL Server
SQL_SERVER = os.getenv("SQL_SERVER", r"MOH\MSSQLSERVER01")
SQL_DRIVER = os.getenv("SQL_DRIVER", "ODBC Driver 18 for SQL Server")
SQL_AUTH_MODE = os.getenv("SQL_AUTH_MODE", "sql").lower()  # 'sql' ou 'windows'
SQL_USER = os.getenv("SQL_USER", "sa")
SQL_PASSWORD = os.getenv("SQL_PASSWORD", "")
SQL_TRUST_CERT = os.getenv("SQL_TRUST_CERT", "yes")

SOURCE_DB = os.getenv("SOURCE_DB", "Assurever_OCR_DB")
TARGET_DWH_DB = os.getenv("TARGET_DWH_DB", "ASSUREVER_DWH")

LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO").upper()
BATCH_SIZE = int(os.getenv("BATCH_SIZE", "1000"))

# Tables et vue de la base opérationnelle source
SOURCE_SCHEMA = "dbo"
SOURCE_TABLES = [
    "Documents_Fichiers",
    "Contrats_Assurance",
    "Voyageurs_Beneficiaires",
    "Voyages",
    "Services_MyBakup",
]
SOURCE_VIEWS = [
    "vw_Extraction_Complete",
]

# Schémas cibles du Data Warehouse ASSUREVER_DWH
TARGET_SCHEMAS = ["bronze", "silver", "gold", "mart", "ml", "audit"]


def setup_logger(name: str, log_filename: str = "etl_pipeline.log") -> logging.Logger:
    """
    Configure et retourne un logger horodaté écrivant à la fois dans la console
    et dans un fichier de log dédié dans logs/.
    """
    logger = logging.getLogger(name)
    if logger.handlers:
        return logger

    level = getattr(logging, LOG_LEVEL, logging.INFO)
    logger.setLevel(level)

    formatter = logging.Formatter(
        fmt="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    # Handler fichier (UTF-8)
    file_handler = logging.FileHandler(LOGS_DIR / log_filename, encoding="utf-8")
    file_handler.setLevel(level)
    file_handler.setFormatter(formatter)

    # Handler console
    console_handler = logging.StreamHandler()
    console_handler.setLevel(level)
    console_handler.setFormatter(formatter)

    logger.addHandler(file_handler)
    logger.addHandler(console_handler)
    logger.propagate = False
    return logger
