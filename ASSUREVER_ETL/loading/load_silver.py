"""
PHASE 3 — CHARGEMENT DE LA COUCHE SILVER (`ASSUREVER_DWH.silver`)
==================================================================
Lit les données brutes depuis `bronze.*_Raw`, applique les 5 modules de
nettoyage/validation indépendants, alimente les 5 tables `silver.*_Nettoyes`
dans une transaction idempotente et journalise toutes les anomalies dans
`audit.Data_Quality_Errors`.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any, Dict, List, Tuple

import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from audit.etl_logger import ETLAuditManager, initialize_dwh_schemas
from config.database import get_sqlalchemy_engine, get_target_connection
from config.settings import BATCH_SIZE, TARGET_DWH_DB, setup_logger
from transformations.clean_contracts import transform_contracts
from transformations.clean_documents import transform_documents
from transformations.clean_services import transform_services
from transformations.clean_travelers import transform_travelers
from transformations.clean_trips import transform_trips

logger = setup_logger("loading.load_silver", "silver.log")

SILVER_DDL = """
IF OBJECT_ID('silver.Documents_Nettoyes', 'U') IS NULL
BEGIN
    CREATE TABLE silver.Documents_Nettoyes (
        id_document                      INT            PRIMARY KEY,
        nom_fichier                      NVARCHAR(255)  NOT NULL,
        numero_doc                       NVARCHAR(50)   NULL,
        type_fichier                     NVARCHAR(20)   NULL,
        score_confiance                  DECIMAL(5,2)   NULL,
        qualite_ocr                      NVARCHAR(50)   NULL,
        titre_document                   NVARCHAR(500)  NULL,
        cas_teste                        NVARCHAR(MAX)  NULL,
        resultat_attendu                 NVARCHAR(MAX)  NULL,
        objet_email                      NVARCHAR(500)  NULL,
        taille_fichier_octets            BIGINT         NULL,
        taille_binaire_detectee          BIGINT         NULL,
        date_import                      DATETIME2      NULL,
        est_doublon_document             BIT            NOT NULL DEFAULT 0,
        est_hors_perimetre_assurance     BIT            NOT NULL DEFAULT 0,
        necessite_verification_manuelle  BIT            NOT NULL DEFAULT 0,
        statut_qualite                   NVARCHAR(30)   NOT NULL,
        batch_id                         NVARCHAR(64)   NOT NULL,
        date_chargement_silver           DATETIME2      NOT NULL DEFAULT SYSDATETIME()
    );
END;

IF OBJECT_ID('silver.Contrats_Nettoyes', 'U') IS NULL
BEGIN
    CREATE TABLE silver.Contrats_Nettoyes (
        id_contrat                  INT            PRIMARY KEY,
        id_document                 INT            NOT NULL FOREIGN KEY REFERENCES silver.Documents_Nettoyes(id_document),
        reference_contrat           NVARCHAR(100)  NULL,
        reference_dossier           NVARCHAR(100)  NULL,
        partenaire                  NVARCHAR(100)  NULL,
        date_souscription           DATE           NULL,
        produit_assurance           NVARCHAR(200)  NULL,
        statut_contrat              NVARCHAR(100)  NULL,
        formule                     NVARCHAR(100)  NULL,
        debut_couverture            DATE           NULL,
        fin_couverture              DATE           NULL,
        anciennes_dates_couverture  NVARCHAR(100)  NULL,
        ancienne_debut_couverture   DATE           NULL,
        ancienne_fin_couverture     DATE           NULL,
        nouvelles_dates_couverture  NVARCHAR(100)  NULL,
        nouvelle_debut_couverture   DATE           NULL,
        nouvelle_fin_couverture     DATE           NULL,
        date_modification           DATE           NULL,
        date_annulation             DATE           NULL,
        motif_annulation            NVARCHAR(500)  NULL,
        date_retractation           DATE           NULL,
        code_activation_concerne    NVARCHAR(100)  NULL,
        date_envoi_code             DATE           NULL,
        expiration_code             DATE           NULL,
        type_demande                NVARCHAR(200)  NULL,
        duree_maximale_par_voyage   NVARCHAR(100)  NULL,
        identifiant_notification    NVARCHAR(100)  NULL,
        numero_envoi                NVARCHAR(50)   NULL,
        nombre_beneficiaires        INT            NULL,
        est_doublon_contrat         BIT            NOT NULL DEFAULT 0,
        id_contrat_maitre           INT            NULL,
        statut_qualite              NVARCHAR(30)   NOT NULL,
        batch_id                    NVARCHAR(64)   NOT NULL,
        date_chargement_silver      DATETIME2      NOT NULL DEFAULT SYSDATETIME()
    );
END;

IF OBJECT_ID('silver.Voyageurs_Nettoyes', 'U') IS NULL
BEGIN
    CREATE TABLE silver.Voyageurs_Nettoyes (
        id_voyageur               INT            PRIMARY KEY,
        id_contrat                INT            NOT NULL FOREIGN KEY REFERENCES silver.Contrats_Nettoyes(id_contrat),
        id_document               INT            NOT NULL FOREIGN KEY REFERENCES silver.Documents_Nettoyes(id_document),
        identifiant_beneficiaire  NVARCHAR(100)  NULL,
        role_voyageur             NVARCHAR(100)  NULL,
        civilite                  NVARCHAR(20)   NULL,
        nom                       NVARCHAR(100)  NULL,
        prenom                    NVARCHAR(100)  NULL,
        nom_complet               NVARCHAR(200)  NULL,
        date_naissance            DATE           NULL,
        est_mineur                BIT            NOT NULL DEFAULT 0,
        email                     NVARCHAR(255)  NULL,
        statut_email              NVARCHAR(50)   NOT NULL,
        email_valide              BIT            NOT NULL DEFAULT 0,
        telephone                 NVARCHAR(50)   NULL,
        pays_residence            NVARCHAR(100)  NULL,
        langue_preferee           NVARCHAR(50)   NULL,
        est_doublon_voyageur      BIT            NOT NULL DEFAULT 0,
        statut_qualite            NVARCHAR(30)   NOT NULL,
        batch_id                  NVARCHAR(64)   NOT NULL,
        date_chargement_silver    DATETIME2      NOT NULL DEFAULT SYSDATETIME()
    );
END;

IF OBJECT_ID('silver.Voyages_Nettoyes', 'U') IS NULL
BEGIN
    CREATE TABLE silver.Voyages_Nettoyes (
        id_voyage              INT            PRIMARY KEY,
        id_contrat             INT            NOT NULL FOREIGN KEY REFERENCES silver.Contrats_Nettoyes(id_contrat),
        destination            NVARCHAR(255)  NULL,
        ville_arrivee          NVARCHAR(100)  NULL,
        date_depart            DATE           NULL,
        date_retour            DATE           NULL,
        duree_sejour_jours     INT            NULL,
        est_voyage_annuel      BIT            NOT NULL DEFAULT 0,
        nombre_voyageurs       INT            NULL,
        agence_distributrice   NVARCHAR(255)  NULL,
        reference_reservation  NVARCHAR(100)  NULL,
        est_doublon_voyage     BIT            NOT NULL DEFAULT 0,
        statut_qualite         NVARCHAR(30)   NOT NULL,
        batch_id               NVARCHAR(64)   NOT NULL,
        date_chargement_silver DATETIME2      NOT NULL DEFAULT SYSDATETIME()
    );
END;

IF OBJECT_ID('silver.Services_Nettoyes', 'U') IS NULL
BEGIN
    CREATE TABLE silver.Services_Nettoyes (
        id_service                      INT            PRIMARY KEY,
        id_contrat                      INT            NOT NULL FOREIGN KEY REFERENCES silver.Contrats_Nettoyes(id_contrat),
        acces_inclus                    NVARCHAR(100)  NULL,
        acces_inclus_brut               NVARCHAR(100)  NULL,
        frais_acces_montant             DECIMAL(10,2)  NULL,
        frais_acces_devise              NVARCHAR(20)   NULL,
        paiement_consultations          NVARCHAR(255)  NULL,
        activation_automatique          NVARCHAR(100)  NULL,
        invitation_voyageur_configuree  NVARCHAR(100)  NULL,
        statut_qualite                  NVARCHAR(30)   NOT NULL,
        batch_id                        NVARCHAR(64)   NOT NULL,
        date_chargement_silver          DATETIME2      NOT NULL DEFAULT SYSDATETIME()
    );
END;
"""


def create_silver_tables() -> None:
    """Crée les 5 tables Silver typées et reliées par clés étrangères."""
    with get_target_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(SILVER_DDL)
        conn.commit()
    logger.info("Tables Silver vérifiées / créées dans ASSUREVER_DWH.")


def _df_to_sql_rows(df: pd.DataFrame) -> List[Tuple[Any, ...]]:
    """Convertit un DataFrame Silver en tuples Python compatibles PyODBC."""
    clean_df = df.astype(object).where(pd.notna(df), None)
    rows: List[Tuple[Any, ...]] = []
    for rec in clean_df.itertuples(index=False, name=None):
        rows.append(tuple(
            v.to_pydatetime() if hasattr(v, "to_pydatetime")
            else (None if v is np.nan else (bool(v) if isinstance(v, np.bool_) else v))
            for v in rec
        ))
    return rows


def _insert_dataframe_batched(cursor: Any, table_name: str, df: pd.DataFrame) -> int:
    """Insère un DataFrame dans `silver.<table_name>` par lots via fast_executemany."""
    if df.empty:
        return 0
    cols = list(df.columns)
    cols_sql = ", ".join(f"[{c}]" for c in cols)
    placeholders = ", ".join("?" for _ in cols)
    sql = f"INSERT INTO silver.[{table_name}] ({cols_sql}) VALUES ({placeholders})"

    rows = _df_to_sql_rows(df)
    for start in range(0, len(rows), BATCH_SIZE):
        cursor.executemany(sql, rows[start : start + BATCH_SIZE])
    return len(rows)


def run_silver_pipeline(batch_id: str | None = None) -> Dict[str, Any]:
    """
    Exécute la transformation complète Bronze -> Silver :
    1. Lit les 5 tables Bronze.
    2. Applique les 5 modules `clean_*.py`.
    3. Recharge Silver dans une transaction unique (idempotente).
    4. Enregistre toutes les anomalies dans `audit.Data_Quality_Errors`.
    """
    initialize_dwh_schemas()
    create_silver_tables()

    audit = ETLAuditManager("PIPELINE_SILVER", batch_id=batch_id)
    audit.start_execution()

    total_read = 0
    total_inserted = 0
    total_rejected = 0

    try:
        engine = get_sqlalchemy_engine(TARGET_DWH_DB)
        with engine.connect() as src_conn:
            df_docs_raw = pd.read_sql("SELECT * FROM bronze.Documents_Raw", src_conn)
            df_ctr_raw = pd.read_sql("SELECT * FROM bronze.Contrats_Raw", src_conn)
            df_voy_raw = pd.read_sql("SELECT * FROM bronze.Voyageurs_Raw", src_conn)
            df_trp_raw = pd.read_sql("SELECT * FROM bronze.Voyages_Raw", src_conn)
            df_srv_raw = pd.read_sql("SELECT * FROM bronze.Services_Raw", src_conn)

        total_read = (
            len(df_docs_raw) + len(df_ctr_raw) + len(df_voy_raw) + len(df_trp_raw) + len(df_srv_raw)
        )

        # Transformations table par table
        df_docs_clean, err_docs = transform_documents(df_docs_raw, audit.batch_id)
        valid_doc_ids = set(df_docs_clean["id_document"].astype(int).tolist()) if not df_docs_clean.empty else set()

        df_ctr_clean, err_ctr = transform_contracts(df_ctr_raw, valid_doc_ids, audit.batch_id)
        valid_ctr_ids = set(df_ctr_clean["id_contrat"].astype(int).tolist()) if not df_ctr_clean.empty else set()
        ctr_benef_map = (
            dict(zip(df_ctr_clean["id_contrat"].astype(int), df_ctr_clean["nombre_beneficiaires"].fillna(0).astype(int)))
            if not df_ctr_clean.empty
            else {}
        )
        ctr_status_map = (
            dict(zip(df_ctr_clean["id_contrat"].astype(int), df_ctr_clean["statut_contrat"].fillna("")))
            if not df_ctr_clean.empty
            else {}
        )

        df_voy_clean, err_voy = transform_travelers(df_voy_raw, valid_ctr_ids, valid_doc_ids, audit.batch_id)
        df_trp_clean, err_trp = transform_trips(df_trp_raw, valid_ctr_ids, ctr_benef_map, audit.batch_id)
        df_srv_clean, err_srv = transform_services(df_srv_raw, valid_ctr_ids, ctr_status_map, audit.batch_id)

        # Filtrage des éventuels REJECTED (FK impossibles) tout en conservant tous les QUARANTINE
        datasets = [
            ("Documents_Nettoyes", df_docs_clean),
            ("Contrats_Nettoyes", df_ctr_clean),
            ("Voyageurs_Nettoyes", df_voy_clean),
            ("Voyages_Nettoyes", df_trp_clean),
            ("Services_Nettoyes", df_srv_clean),
        ]

        # Rechargement idempotent dans une transaction unique (ordre FK respecté)
        summary: Dict[str, Dict[str, int]] = {}
        with get_target_connection() as conn:
            cursor = conn.cursor()
            cursor.fast_executemany = True

            for tbl_del in ("Services_Nettoyes", "Voyages_Nettoyes", "Voyageurs_Nettoyes", "Contrats_Nettoyes", "Documents_Nettoyes"):
                cursor.execute(f"DELETE FROM silver.[{tbl_del}]")

            for tbl_ins, df_clean in datasets:
                if df_clean.empty:
                    summary[f"silver.{tbl_ins}"] = {"inserees": 0, "quarantaine": 0, "rejetees": 0}
                    continue
                rej_mask = df_clean["statut_qualite"] == "REJECTED"
                quar_cnt = int((df_clean["statut_qualite"] == "QUARANTINE").sum())
                rej_cnt = int(rej_mask.sum())
                to_load = df_clean[~rej_mask]

                ins_cnt = _insert_dataframe_batched(cursor, tbl_ins, to_load)
                total_inserted += ins_cnt
                total_rejected += rej_cnt
                summary[f"silver.{tbl_ins}"] = {
                    "inserees": ins_cnt,
                    "quarantaine": quar_cnt,
                    "rejetees": rej_cnt,
                }

            conn.commit()

        # Enregistrement des anomalies DQ en audit
        all_dq_errors = err_docs + err_ctr + err_voy + err_trp + err_srv
        dq_count = audit.log_dq_errors_batch(all_dq_errors)

        dq_by_sev = {"CRITICAL": 0, "WARNING": 0, "INFO": 0}
        for e in all_dq_errors:
            dq_by_sev[e["severite"]] = dq_by_sev.get(e["severite"], 0) + 1

        audit.end_execution(
            statut="SUCCESS",
            lignes_lues=total_read,
            lignes_inserees=total_inserted,
            lignes_rejetees=total_rejected,
        )

        return {
            "batch_id": audit.batch_id,
            "total_read": total_read,
            "total_inserted": total_inserted,
            "total_rejected": total_rejected,
            "dq_logged": dq_count,
            "dq_by_severity": dq_by_sev,
            "tables": summary,
        }

    except Exception as exc:
        audit.log_technical_error("SILVER_LOAD", "LOAD", str(exc), exc=exc)
        audit.end_execution(
            statut="FAILED",
            lignes_lues=total_read,
            lignes_inserees=total_inserted,
            lignes_rejetees=total_rejected,
            message_erreur=str(exc),
        )
        raise


if __name__ == "__main__":
    res = run_silver_pipeline()
    print("\n=== RÉSULTAT CHARGEMENT SILVER ===")
    print(f"Batch ID : {res['batch_id']}")
    for tbl, st in res["tables"].items():
        print(f"  • {tbl:<28} : {st['inserees']} insérée(s) | {st['quarantaine']} en quarantaine | {st['rejetees']} rejetée(s)")
    print(f"Anomalies DQ journalisées : {res['dq_logged']} -> {res['dq_by_severity']}")
