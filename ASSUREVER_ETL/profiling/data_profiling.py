"""
PHASE 1 — INSPECTION ET PROFILING DES DONNÉES (ASSUREVER)
=========================================================
Inspecte réellement le schéma et les données de la base opérationnelle
`Assurever_OCR_DB` en lecture seule, sans modifier aucune donnée source.

Produit un rapport CSV et Excel détaillé dans `output/` contenant :
- Nom de la table
- Nom de la colonne
- Type SQL
- Nombre de valeurs nulles (et valeurs vides)
- Nombre de valeurs distinctes
- Nombre de doublons
- Pourcentage de valeurs manquantes
- Anomalies détectées
"""

from __future__ import annotations

import re
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
from sqlalchemy import text
from sqlalchemy.engine import Engine

# Ajout de la racine du projet au PYTHONPATH pour exécution directe
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from config.database import get_sqlalchemy_engine
from config.settings import (
    OUTPUT_DIR,
    SOURCE_DB,
    SOURCE_SCHEMA,
    SOURCE_TABLES,
    SOURCE_VIEWS,
    setup_logger,
)

logger = setup_logger("profiling.data_profiling", "profiling.log")

# Marqueurs textuels assimilés à une valeur manquante métier
PLACEHOLDER_MISSING = {
    "",
    "none",
    "null",
    "nan",
    "n/a",
    "na",
    "[non renseigné]",
    "[non renseigne]",
    "non renseigné",
    "non renseigne",
    "-",
}

# Motifs de formats de dates à détecter
DATE_PATTERNS: List[Tuple[str, re.Pattern[str]]] = [
    ("ISO_DATETIME (YYYY-MM-DD HH:MM:SS)", re.compile(r"^\d{4}-\d{2}-\d{2}[ T]\d{2}:\d{2}(:\d{2}(\.\d+)?)?$")),
    ("ISO_DATE (YYYY-MM-DD)", re.compile(r"^\d{4}-\d{2}-\d{2}$")),
    ("FR_SLASH (JJ/MM/AAAA)", re.compile(r"^\d{2}/\d{2}/\d{4}$")),
    ("FR_SLASH_SHORT (JJ/MM/AA)", re.compile(r"^\d{2}/\d{2}/\d{2}$")),
    ("FR_DASH (JJ-MM-AAAA)", re.compile(r"^\d{2}-\d{2}-\d{4}$")),
    ("FR_DOT (JJ.MM.AAAA)", re.compile(r"^\d{2}\.\d{2}\.\d{4}$")),
    ("FR_DATETIME (JJ/MM/AAAA HH:MM)", re.compile(r"^\d{2}/\d{2}/\d{4}\s+\d{2}:\d{2}(:\d{2})?$")),
    ("PLAGE_DATES (du ... au ... / ->)", re.compile(r"(du\s+\d{2}/\d{2}/\d{4}|\d{2}/\d{2}/\d{4}\s*[-–>au]+\s*\d{2}/\d{2}/\d{4})", re.I)),
    ("TEXTE_MOIS_FR", re.compile(r"\b(janvier|février|fevrier|mars|avril|mai|juin|juillet|août|aout|septembre|octobre|novembre|décembre|decembre)\b", re.I)),
]

DATE_COLUMN_HINTS = ("date", "debut", "fin", "expiration", "naissance", "couverture")
EMAIL_REGEX = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")


def check_objects_availability(engine: Engine) -> Dict[str, Any]:
    """Vérifie la présence des 5 tables et de la vue dans Assurever_OCR_DB."""
    query = text("""
        SELECT TABLE_SCHEMA, TABLE_NAME, TABLE_TYPE
        FROM INFORMATION_SCHEMA.TABLES
        WHERE TABLE_SCHEMA = :schema
    """)
    with engine.connect() as conn:
        df_objs = pd.read_sql(query, conn, params={"schema": SOURCE_SCHEMA})

    available_tables = set(df_objs[df_objs["TABLE_TYPE"] == "BASE TABLE"]["TABLE_NAME"].tolist())
    available_views = set(df_objs[df_objs["TABLE_TYPE"] == "VIEW"]["TABLE_NAME"].tolist())

    missing_tables = [t for t in SOURCE_TABLES if t not in available_tables]
    missing_views = [v for v in SOURCE_VIEWS if v not in available_views]

    logger.info("Tables trouvées (%s) : %s", SOURCE_SCHEMA, sorted(available_tables))
    logger.info("Vues trouvées (%s)   : %s", SOURCE_SCHEMA, sorted(available_views))
    if missing_tables:
        logger.error("Tables manquantes : %s", missing_tables)
    if missing_views:
        logger.warning("Vues manquantes : %s", missing_views)

    return {
        "available_tables": sorted(available_tables),
        "available_views": sorted(available_views),
        "missing_tables": missing_tables,
        "missing_views": missing_views,
    }


def inspect_schema_metadata(engine: Engine) -> pd.DataFrame:
    """Inspecte les colonnes, types SQL exacts, nullabilité et propriétés IDENTITY."""
    query = text("""
        SELECT
            s.name AS table_schema,
            t.name AS table_name,
            c.column_id AS ordinal_position,
            c.name AS column_name,
            ty.name AS base_sql_type,
            CASE
                WHEN ty.name IN ('nvarchar', 'nchar') THEN
                    UPPER(ty.name) + '(' + CASE WHEN c.max_length = -1 THEN 'MAX' ELSE CAST(c.max_length / 2 AS VARCHAR(10)) END + ')'
                WHEN ty.name IN ('varchar', 'char', 'varbinary', 'binary') THEN
                    UPPER(ty.name) + '(' + CASE WHEN c.max_length = -1 THEN 'MAX' ELSE CAST(c.max_length AS VARCHAR(10)) END + ')'
                WHEN ty.name IN ('decimal', 'numeric') THEN
                    UPPER(ty.name) + '(' + CAST(c.precision AS VARCHAR(10)) + ',' + CAST(c.scale AS VARCHAR(10)) + ')'
                ELSE UPPER(ty.name)
            END AS sql_type_full,
            c.max_length,
            c.precision,
            c.scale,
            c.is_nullable,
            c.is_identity,
            dc.definition AS default_definition
        FROM sys.tables t
        INNER JOIN sys.schemas s ON t.schema_id = s.schema_id
        INNER JOIN sys.columns c ON t.object_id = c.object_id
        INNER JOIN sys.types ty ON c.user_type_id = ty.user_type_id
        LEFT JOIN sys.default_constraints dc ON c.default_object_id = dc.object_id
        WHERE s.name = :schema
        ORDER BY t.name, c.column_id
    """)
    with engine.connect() as conn:
        df = pd.read_sql(query, conn, params={"schema": SOURCE_SCHEMA})
    return df


def inspect_constraints(engine: Engine) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """Identifie toutes les clés primaires (PK), uniques (UQ) et clés étrangères (FK)."""
    pk_query = text("""
        SELECT
            s.name AS schema_name,
            t.name AS table_name,
            kc.name AS constraint_name,
            kc.type_desc AS constraint_type,
            COL_NAME(ic.object_id, ic.column_id) AS column_name,
            ic.key_ordinal
        FROM sys.key_constraints kc
        INNER JOIN sys.tables t ON kc.parent_object_id = t.object_id
        INNER JOIN sys.schemas s ON t.schema_id = s.schema_id
        INNER JOIN sys.index_columns ic ON kc.parent_object_id = ic.object_id AND kc.unique_index_id = ic.index_id
        WHERE s.name = :schema
        ORDER BY t.name, kc.type_desc, ic.key_ordinal
    """)

    fk_query = text("""
        SELECT
            fk.name AS fk_name,
            OBJECT_SCHEMA_NAME(fk.parent_object_id) AS child_schema,
            OBJECT_NAME(fk.parent_object_id) AS child_table,
            COL_NAME(fkc.parent_object_id, fkc.parent_column_id) AS child_column,
            OBJECT_SCHEMA_NAME(fk.referenced_object_id) AS parent_schema,
            OBJECT_NAME(fk.referenced_object_id) AS parent_table,
            COL_NAME(fkc.referenced_object_id, fkc.referenced_column_id) AS parent_column,
            fk.delete_referential_action_desc AS on_delete_action,
            fk.update_referential_action_desc AS on_update_action,
            fk.is_disabled
        FROM sys.foreign_keys fk
        INNER JOIN sys.foreign_key_columns fkc ON fk.object_id = fkc.constraint_object_id
        WHERE OBJECT_SCHEMA_NAME(fk.parent_object_id) = :schema
        ORDER BY child_table, fk.name
    """)

    with engine.connect() as conn:
        df_pk = pd.read_sql(pk_query, conn, params={"schema": SOURCE_SCHEMA})
        df_fk = pd.read_sql(fk_query, conn, params={"schema": SOURCE_SCHEMA})

    return df_pk, df_fk


def check_referential_integrity(engine: Engine, df_fk: pd.DataFrame) -> pd.DataFrame:
    """Vérifie la cohérence réelle des relations FK (orphelins, couverture)."""
    records: List[Dict[str, Any]] = []
    with engine.connect() as conn:
        for _, row in df_fk.iterrows():
            c_tbl = row["child_table"]
            c_col = row["child_column"]
            p_tbl = row["parent_table"]
            p_col = row["parent_column"]

            sql = text(f"""
                SELECT
                    (SELECT COUNT(*) FROM [{SOURCE_SCHEMA}].[{c_tbl}]) AS total_child_rows,
                    (SELECT COUNT(*) FROM [{SOURCE_SCHEMA}].[{c_tbl}] WHERE [{c_col}] IS NULL) AS null_fk_rows,
                    (SELECT COUNT(*) FROM [{SOURCE_SCHEMA}].[{c_tbl}] c
                     LEFT JOIN [{SOURCE_SCHEMA}].[{p_tbl}] p ON c.[{c_col}] = p.[{p_col}]
                     WHERE c.[{c_col}] IS NOT NULL AND p.[{p_col}] IS NULL) AS orphan_rows,
                    (SELECT COUNT(DISTINCT [{c_col}]) FROM [{SOURCE_SCHEMA}].[{c_tbl}] WHERE [{c_col}] IS NOT NULL) AS distinct_fk_used,
                    (SELECT COUNT(*) FROM [{SOURCE_SCHEMA}].[{p_tbl}]) AS total_parent_rows
            """)
            res = conn.execute(sql).mappings().one()
            records.append({
                "Relation_FK": row["fk_name"],
                "Table_Enfant": c_tbl,
                "Colonne_Enfant": c_col,
                "Table_Parent": p_tbl,
                "Colonne_Parent": p_col,
                "Action_ON_DELETE": row["on_delete_action"],
                "Lignes_Enfant": int(res["total_child_rows"]),
                "Lignes_Parent": int(res["total_parent_rows"]),
                "FK_Null": int(res["null_fk_rows"]),
                "Lignes_Orphelines": int(res["orphan_rows"]),
                "Parents_References_Distincts": int(res["distinct_fk_used"]),
                "Statut_Integrite": "OK" if res["orphan_rows"] == 0 and res["null_fk_rows"] == 0 else "ANOMALIE",
            })

    return pd.DataFrame(records)


def load_table_without_binary(engine: Engine, table_name: str, schema_df: pd.DataFrame) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    """
    Charge une table en excluant les colonnes VARBINARY brutes (ex. fichier_binaire)
    et récupère à la place les statistiques SQL des colonnes binaires (NULL / taille).
    """
    cols_meta = schema_df[schema_df["table_name"] == table_name]
    non_bin_cols: List[str] = []
    bin_cols: List[str] = []

    for _, col_row in cols_meta.iterrows():
        col_name = col_row["column_name"]
        base_type = str(col_row["base_sql_type"]).lower()
        if base_type in ("varbinary", "binary", "image"):
            bin_cols.append(col_name)
        else:
            non_bin_cols.append(col_name)

    select_expr = ", ".join(f"[{c}]" for c in non_bin_cols)
    with engine.connect() as conn:
        df = pd.read_sql(text(f"SELECT {select_expr} FROM [{SOURCE_SCHEMA}].[{table_name}]"), conn)

        bin_stats: Dict[str, Any] = {}
        for bcol in bin_cols:
            sql_b = text(f"""
                SELECT
                    COUNT(*) AS total_rows,
                    SUM(CASE WHEN [{bcol}] IS NULL THEN 1 ELSE 0 END) AS null_count,
                    SUM(CASE WHEN [{bcol}] IS NOT NULL AND DATALENGTH([{bcol}]) = 0 THEN 1 ELSE 0 END) AS empty_count,
                    MIN(DATALENGTH([{bcol}])) AS min_bytes,
                    MAX(DATALENGTH([{bcol}])) AS max_bytes,
                    AVG(CAST(DATALENGTH([{bcol}]) AS FLOAT)) AS avg_bytes
                FROM [{SOURCE_SCHEMA}].[{table_name}]
            """)
            res = conn.execute(sql_b).mappings().one()
            bin_stats[bcol] = dict(res)

    return df, bin_stats


def classify_date_value(val: Any) -> Tuple[str, bool]:
    """Identifie le format d'une valeur de date et indique si elle est valide/parsable."""
    if val is None or (isinstance(val, float) and np.isnan(val)):
        return "NULL", True
    if isinstance(val, (pd.Timestamp, datetime)):
        return "DATETIME_SQL_NATIF", True

    s = str(val).strip()
    if s.lower() in PLACEHOLDER_MISSING:
        return "VIDE_OU_PLACEHOLDER", True

    matched_format = "FORMAT_INCONNU"
    for fmt_name, regex in DATE_PATTERNS:
        if regex.search(s):
            matched_format = fmt_name
            break

    # Vérification de parsabilité réelle (pour dates simples, hors plages)
    if matched_format == "PLAGE_DATES (du ... au ... / ->)":
        return matched_format, True

    parsed = pd.to_datetime(s, dayfirst=True, errors="coerce")
    is_valid = pd.notna(parsed)
    return matched_format, bool(is_valid)


def detect_column_anomalies(
    table_name: str,
    col_name: str,
    sql_type: str,
    series: pd.Series,
    null_count: int,
    empty_count: int,
    total_rows: int,
) -> List[str]:
    """Détecte les anomalies métier et techniques sur une colonne."""
    anomalies: List[str] = []
    if total_rows == 0:
        anomalies.append("Table vide (0 ligne)")
        return anomalies

    if null_count > 0:
        anomalies.append(f"{null_count} valeur(s) NULL")
    if empty_count > 0:
        anomalies.append(f"{empty_count} valeur(s) vide(s) ou placeholder")

    non_null = series.dropna()
    if non_null.empty:
        anomalies.append("Colonne 100% vide/NULL")
        return anomalies

    str_vals = non_null.astype(str)
    non_empty_mask = ~str_vals.str.strip().str.lower().isin(PLACEHOLDER_MISSING)
    valid_strs = str_vals[non_empty_mask]

    # Contrôles textuels uniquement sur colonnes chaînes (non numériques / non dates natives)
    is_text_sql = any(t in sql_type.lower() for t in ("varchar", "char", "text"))
    if is_text_sql:
        # Espaces superflus début/fin ou doubles espaces
        leading_trailing = int((valid_strs != valid_strs.str.strip()).sum())
        if leading_trailing > 0:
            anomalies.append(f"{leading_trailing} valeur(s) avec espaces début/fin")

        multi_spaces = int(valid_strs.str.contains(r"\s{2,}", regex=True).sum())
        if multi_spaces > 0:
            anomalies.append(f"{multi_spaces} valeur(s) avec espaces multiples")

        # Caractères d'encodage corrompus (mojibake)
        mojibake = int(valid_strs.str.contains(r"(?:Ã©|Ã¨|Ã |Ãª|Ã´|Ã®|Ã»|Ã§|â€™|\ufffd)", regex=True).sum())
        if mojibake > 0:
            anomalies.append(f"{mojibake} suspicion(s) d'encodage corrompu")

    col_low = col_name.lower()

    # Contrôles spécifiques selon la sémantique observée
    if "score_confiance" in col_low:
        num = pd.to_numeric(valid_strs, errors="coerce")
        non_num = int(num.isna().sum())
        out_bounds = int(((num < 0) | (num > 100)).sum())
        low_ocr = int((num < 85).sum())
        if non_num > 0:
            anomalies.append(f"{non_num} score(s) non numérique(s)")
        if out_bounds > 0:
            anomalies.append(f"{out_bounds} score(s) hors bornes [0-100]")
        if low_ocr > 0:
            anomalies.append(f"{low_ocr} score(s) OCR < 85% (vérif. manuelle)")

    if "email" in col_low and "statut" not in col_low and "objet" not in col_low:
        invalid_emails = valid_strs[~valid_strs.str.strip().str.match(EMAIL_REGEX)]
        if not invalid_emails.empty:
            examples = ", ".join(invalid_emails.head(3).tolist())
            anomalies.append(f"{len(invalid_emails)} e-mail(s) invalide(s) (ex: {examples})")
        uppercase_emails = valid_strs[valid_strs != valid_strs.str.lower()]
        if not uppercase_emails.empty:
            anomalies.append(f"{len(uppercase_emails)} e-mail(s) avec majuscules")

    if "telephone" in col_low:
        weird_phones = valid_strs[~valid_strs.str.strip().str.match(r"^\+?[\d\s().-]{6,25}$")]
        if not weird_phones.empty:
            anomalies.append(f"{len(weird_phones)} téléphone(s) au format suspect")

    if any(h in col_low for h in DATE_COLUMN_HINTS) and "type_demande" not in col_low:
        if any(t in sql_type.lower() for t in ("varchar", "char", "text")):
            anomalies.append(f"Date stockée en {sql_type} (non typée DATE)")
        invalid_dates = 0
        formats_seen = set()
        for v in valid_strs:
            fmt, is_ok = classify_date_value(v)
            formats_seen.add(fmt)
            if not is_ok:
                invalid_dates += 1
        if len(formats_seen) > 1:
            anomalies.append(f"Formats de dates hétérogènes ({', '.join(sorted(formats_seen))})")
        if invalid_dates > 0:
            anomalies.append(f"{invalid_dates} date(s) invalide(s)/illisible(s)")
        if "naissance" in col_low:
            parsed_d = pd.to_datetime(valid_strs.str.strip(), dayfirst=True, errors="coerce")
            now_ts = pd.Timestamp.now()
            future_d = int((parsed_d > now_ts).sum())
            too_old = int((parsed_d < pd.Timestamp("1900-01-01")).sum())
            if future_d > 0:
                anomalies.append(f"{future_d} date(s) de naissance dans le futur")
            if too_old > 0:
                anomalies.append(f"{too_old} date(s) de naissance < 1900")

    if "frais_acces" in col_low:
        if any(t in sql_type.lower() for t in ("varchar", "char")):
            anomalies.append(f"Montant stocké en {sql_type} (contient devise/texte)")

    return anomalies


def detect_business_duplicates(table_name: str, df: pd.DataFrame) -> List[Dict[str, Any]]:
    """Détecte les doublons exacts et les doublons métier selon la table."""
    results: List[Dict[str, Any]] = []
    if df.empty:
        return results

    # Exclure la clé technique auto-incrémentée pour détecter les doublons métier exacts
    pk_cols = [c for c in df.columns if c.startswith("id_") and df.columns.get_loc(c) == 0]
    non_pk_cols = [c for c in df.columns if c not in pk_cols]

    exact_dup_count = int(df.duplicated(subset=non_pk_cols, keep=False).sum()) if non_pk_cols else 0
    results.append({
        "Table": table_name,
        "Type_Doublon": "Doublon ligne complète (hors PK)",
        "Cles_Analysees": ", ".join(non_pk_cols[:5]) + ("..." if len(non_pk_cols) > 5 else ""),
        "Lignes_En_Doublon": exact_dup_count,
        "Groupes_Dupliques": int(df[df.duplicated(subset=non_pk_cols, keep="first")].shape[0]) if non_pk_cols else 0,
    })

    # Règles métier spécifiques par table
    key_map: Dict[str, List[Tuple[str, List[str]]]] = {
        "Documents_Fichiers": [
            ("Nom de fichier identique", ["nom_fichier"]),
            ("Titre document identique", ["titre_document"]),
        ],
        "Contrats_Assurance": [
            ("Référence contrat dupliquée", ["reference_contrat"]),
            ("Référence dossier dupliquée", ["reference_dossier"]),
            ("Notification + N° envoi dupliqués", ["identifiant_notification", "numero_envoi"]),
        ],
        "Voyageurs_Beneficiaires": [
            ("Même personne (nom+prénom+naissance)", ["nom", "prenom", "date_naissance"]),
            ("Même e-mail sur même contrat", ["id_contrat", "email"]),
            ("Même identifiant bénéficiaire", ["identifiant_beneficiaire"]),
        ],
        "Voyages": [
            ("Plusieurs voyages par contrat", ["id_contrat"]),
            ("Même séjour sur même contrat", ["id_contrat", "destination", "date_depart", "date_retour"]),
        ],
        "Services_MyBakup": [
            ("Plusieurs services par contrat", ["id_contrat"]),
        ],
    }

    for label, cols in key_map.get(table_name, []):
        if not all(c in df.columns for c in cols):
            continue
        sub = df[cols].copy()
        for c in cols:
            sub[c] = sub[c].astype(str).str.strip().str.lower()
        # Ignorer les clés vides/null
        valid_mask = ~sub.apply(lambda r: any(v in PLACEHOLDER_MISSING for v in r), axis=1)
        sub_valid = sub[valid_mask]
        dup_rows = int(sub_valid.duplicated(keep=False).sum())
        dup_groups = int(sub_valid[sub_valid.duplicated(keep="first")].shape[0])
        results.append({
            "Table": table_name,
            "Type_Doublon": label,
            "Cles_Analysees": ", ".join(cols),
            "Lignes_En_Doublon": dup_rows,
            "Groupes_Dupliques": dup_groups,
        })

    return results


def profile_database() -> Dict[str, Any]:
    """Exécute le profiling complet de la base Assurever_OCR_DB et génère les rapports."""
    logger.info("=" * 75)
    logger.info("DÉMARRAGE PHASE 1 : INSPECTION ET PROFILING DE %s", SOURCE_DB)
    logger.info("=" * 75)

    engine = get_sqlalchemy_engine(SOURCE_DB)

    # 1 & 2. Vérifier disponibilité des tables et vues
    availability = check_objects_availability(engine)

    # 3 & 4. Schéma, types SQL, PK, FK
    df_schema = inspect_schema_metadata(engine)
    df_pk, df_fk = inspect_constraints(engine)

    # 5. Intégrité référentielle réelle
    df_integrity = check_referential_integrity(engine, df_fk)

    # Collecteurs pour les rapports
    table_summary_rows: List[Dict[str, Any]] = []
    column_profile_rows: List[Dict[str, Any]] = []
    numeric_stats_rows: List[Dict[str, Any]] = []
    categorical_rows: List[Dict[str, Any]] = []
    date_format_rows: List[Dict[str, Any]] = []
    duplicate_rows: List[Dict[str, Any]] = []
    cross_table_anomalies: List[Dict[str, Any]] = []

    loaded_tables: Dict[str, pd.DataFrame] = {}

    # 6 à 11. Inspection ligne par ligne de chaque table
    for table_name in SOURCE_TABLES:
        if table_name not in availability["available_tables"]:
            logger.error("Table absente, ignorée : %s", table_name)
            continue

        df, bin_stats = load_table_without_binary(engine, table_name, df_schema)
        loaded_tables[table_name] = df
        total_rows = len(df)
        cols_meta = df_schema[df_schema["table_name"] == table_name]

        table_summary_rows.append({
            "Nom_Table": table_name,
            "Nombre_Lignes": total_rows,
            "Nombre_Colonnes": len(cols_meta),
            "Colonnes_Binaires": ", ".join(bin_stats.keys()) if bin_stats else "Aucune",
        })

        # Doublons métier / complets
        duplicate_rows.extend(detect_business_duplicates(table_name, df))

        for _, col_meta in cols_meta.iterrows():
            col_name = col_meta["column_name"]
            sql_type = col_meta["sql_type_full"]
            base_type = str(col_meta["base_sql_type"]).lower()

            # Traitement spécifique des colonnes binaires (non chargées en RAM)
            if col_name in bin_stats:
                bstat = bin_stats[col_name]
                null_cnt = int(bstat["null_count"] or 0)
                empty_cnt = int(bstat["empty_count"] or 0)
                missing_pct = round(((null_cnt + empty_cnt) / total_rows) * 100, 2) if total_rows else 0.0
                anom_list = []
                if null_cnt > 0:
                    anom_list.append(f"{null_cnt} binaire(s) NULL")
                if empty_cnt > 0:
                    anom_list.append(f"{empty_cnt} binaire(s) de taille 0 octet")
                column_profile_rows.append({
                    "Nom de la table": table_name,
                    "Nom de la colonne": col_name,
                    "Type SQL": sql_type,
                    "Nombre de valeurs nulles": null_cnt,
                    "Nombre de valeurs vides": empty_cnt,
                    "Nombre de valeurs distinctes": "N/A (VARBINARY)",
                    "Nombre de doublons": 0,
                    "Pourcentage de valeurs manquantes": missing_pct,
                    "Anomalies détectées": "; ".join(anom_list) if anom_list else "Aucune (taille min={}o, max={}o)".format(
                        bstat["min_bytes"] or 0, bstat["max_bytes"] or 0
                    ),
                })
                continue

            series = df[col_name]
            null_cnt = int(series.isna().sum())

            non_null = series.dropna()
            if non_null.empty:
                empty_cnt = 0
                distinct_cnt = 0
                dup_val_cnt = 0
            else:
                str_series = non_null.astype(str).str.strip()
                empty_mask = str_series.str.lower().isin(PLACEHOLDER_MISSING)
                empty_cnt = int(empty_mask.sum())
                valid_vals = str_series[~empty_mask]
                distinct_cnt = int(valid_vals.nunique())
                dup_val_cnt = int(len(valid_vals) - distinct_cnt)

            missing_pct = round(((null_cnt + empty_cnt) / total_rows) * 100, 2) if total_rows > 0 else 0.0

            anomalies = detect_column_anomalies(
                table_name, col_name, sql_type, series, null_cnt, empty_cnt, total_rows
            )

            column_profile_rows.append({
                "Nom de la table": table_name,
                "Nom de la colonne": col_name,
                "Type SQL": sql_type,
                "Nombre de valeurs nulles": null_cnt,
                "Nombre de valeurs vides": empty_cnt,
                "Nombre de valeurs distinctes": distinct_cnt,
                "Nombre de doublons": dup_val_cnt,
                "Pourcentage de valeurs manquantes": missing_pct,
                "Anomalies détectées": "; ".join(anomalies) if anomalies else "Aucune",
            })

            # Statistiques numériques (colonnes numériques SQL natives)
            if base_type in ("int", "bigint", "smallint", "tinyint", "decimal", "numeric", "float", "real", "money"):
                num_s = pd.to_numeric(series, errors="coerce").dropna()
                if not num_s.empty:
                    numeric_stats_rows.append({
                        "Table": table_name,
                        "Colonne": col_name,
                        "Type_SQL": sql_type,
                        "Count": int(num_s.count()),
                        "Min": round(float(num_s.min()), 4),
                        "Q25": round(float(num_s.quantile(0.25)), 4),
                        "Mediane": round(float(num_s.median()), 4),
                        "Moyenne": round(float(num_s.mean()), 4),
                        "Q75": round(float(num_s.quantile(0.75)), 4),
                        "Max": round(float(num_s.max()), 4),
                        "Ecart_Type": round(float(num_s.std(ddof=1)) if len(num_s) > 1 else 0.0, 4),
                    })

            # Valeurs distinctes catégorielles (hors IDs primaires et textes longs)
            if (
                base_type in ("nvarchar", "varchar", "nchar", "char", "int", "smallint", "tinyint")
                and not col_name.startswith("id_")
                and not any(h in col_name.lower() for h in DATE_COLUMN_HINTS)
                and distinct_cnt > 0
                and distinct_cnt <= 50
            ):
                vc = non_null.astype(str).str.strip().value_counts().head(15)
                for val_cat, cnt_cat in vc.items():
                    categorical_rows.append({
                        "Table": table_name,
                        "Colonne": col_name,
                        "Valeur": val_cat if val_cat != "" else "[CHAINE_VIDE]",
                        "Occurrences": int(cnt_cat),
                        "Part_Pct": round((int(cnt_cat) / total_rows) * 100, 2) if total_rows else 0.0,
                    })

            # Formats de dates détectés
            if any(h in col_name.lower() for h in DATE_COLUMN_HINTS) and "type_demande" not in col_name.lower():
                fmt_counts: Dict[Tuple[str, bool], int] = {}
                fmt_examples: Dict[Tuple[str, bool], str] = {}
                for v in series:
                    fmt_name, is_ok = classify_date_value(v)
                    k = (fmt_name, is_ok)
                    fmt_counts[k] = fmt_counts.get(k, 0) + 1
                    if k not in fmt_examples and v is not None:
                        fmt_examples[k] = str(v)[:40]
                for (fmt_name, is_ok), cnt in sorted(fmt_counts.items(), key=lambda x: -x[1]):
                    date_format_rows.append({
                        "Table": table_name,
                        "Colonne": col_name,
                        "Type_SQL": sql_type,
                        "Format_Detecte": fmt_name,
                        "Date_Valide": "Oui" if is_ok else "Non",
                        "Occurrences": cnt,
                        "Exemple": fmt_examples.get((fmt_name, is_ok), ""),
                    })

    # Contrôles transversaux entre colonnes d'une même table
    if "Contrats_Assurance" in loaded_tables and not loaded_tables["Contrats_Assurance"].empty:
        dfc = loaded_tables["Contrats_Assurance"]
        d_deb = pd.to_datetime(dfc["debut_couverture"], dayfirst=True, errors="coerce")
        d_fin = pd.to_datetime(dfc["fin_couverture"], dayfirst=True, errors="coerce")
        inv_range = int(((d_deb.notna()) & (d_fin.notna()) & (d_fin < d_deb)).sum())
        if inv_range > 0:
            cross_table_anomalies.append({
                "Table": "Contrats_Assurance",
                "Regle": "fin_couverture < debut_couverture",
                "Nb_Lignes": inv_range,
            })

    if "Voyages" in loaded_tables and not loaded_tables["Voyages"].empty:
        dfv = loaded_tables["Voyages"]
        d_dep = pd.to_datetime(dfv["date_depart"], dayfirst=True, errors="coerce")
        d_ret = pd.to_datetime(dfv["date_retour"], dayfirst=True, errors="coerce")
        inv_trip = int(((d_dep.notna()) & (d_ret.notna()) & (d_ret < d_dep)).sum())
        if inv_trip > 0:
            cross_table_anomalies.append({
                "Table": "Voyages",
                "Regle": "date_retour < date_depart",
                "Nb_Lignes": inv_trip,
            })

    # Vérification du nombre de lignes de la vue
    view_counts: Dict[str, int] = {}
    with engine.connect() as conn:
        for vname in availability["available_views"]:
            cnt_v = conn.execute(text(f"SELECT COUNT(*) FROM [{SOURCE_SCHEMA}].[{vname}]")).scalar()
            view_counts[vname] = int(cnt_v or 0)

    # Création des DataFrames finaux
    df_profile = pd.DataFrame(column_profile_rows)
    df_tables = pd.DataFrame(table_summary_rows)
    df_num = pd.DataFrame(numeric_stats_rows)
    df_cat = pd.DataFrame(categorical_rows)
    df_dates = pd.DataFrame(date_format_rows)
    df_dups = pd.DataFrame(duplicate_rows)
    df_cross = pd.DataFrame(cross_table_anomalies)

    # 12. Export CSV et Excel
    csv_path = OUTPUT_DIR / "profiling_qualite_avant_nettoyage.csv"
    xlsx_path = OUTPUT_DIR / "profiling_qualite_avant_nettoyage.xlsx"

    df_profile.to_csv(csv_path, index=False, encoding="utf-8-sig")

    with pd.ExcelWriter(xlsx_path, engine="openpyxl") as writer:
        df_profile.to_excel(writer, sheet_name="Profiling_Colonnes", index=False)
        df_tables.to_excel(writer, sheet_name="Resume_Tables", index=False)
        df_schema.to_excel(writer, sheet_name="Schema_Colonnes", index=False)
        df_pk.to_excel(writer, sheet_name="Cles_Primaires", index=False)
        df_fk.to_excel(writer, sheet_name="Cles_Etrangeres", index=False)
        df_integrity.to_excel(writer, sheet_name="Integrite_Relations", index=False)
        df_num.to_excel(writer, sheet_name="Stats_Numeriques", index=False)
        df_cat.to_excel(writer, sheet_name="Valeurs_Categorielles", index=False)
        df_dates.to_excel(writer, sheet_name="Formats_Dates", index=False)
        df_dups.to_excel(writer, sheet_name="Doublons_Metier", index=False)
        if not df_cross.empty:
            df_cross.to_excel(writer, sheet_name="Anomalies_Transverses", index=False)

    logger.info("Rapport CSV généré  : %s", csv_path)
    logger.info("Rapport Excel généré : %s", xlsx_path)

    return {
        "availability": availability,
        "view_counts": view_counts,
        "df_tables": df_tables,
        "df_profile": df_profile,
        "df_pk": df_pk,
        "df_fk": df_fk,
        "df_integrity": df_integrity,
        "df_num": df_num,
        "df_cat": df_cat,
        "df_dates": df_dates,
        "df_dups": df_dups,
        "df_cross": df_cross,
        "csv_path": str(csv_path),
        "xlsx_path": str(xlsx_path),
    }


def print_console_summary(res: Dict[str, Any]) -> None:
    """Affiche un résumé structuré et complet des résultats du profiling dans le terminal."""
    pd.set_option("display.max_columns", None)
    pd.set_option("display.width", 160)
    pd.set_option("display.max_rows", 200)

    print("\n" + "=" * 90)
    print(f"  RAPPORT DE PROFILING SQL SERVER — BASE SOURCE : {SOURCE_DB}")
    print("=" * 90)

    print("\n--- 1. VOLUMÉTRIE DES TABLES ET VUES ---")
    print(res["df_tables"].to_string(index=False))
    print(f"Vue(s) : {res['view_counts']}")

    print("\n--- 2. CLÉS PRIMAIRES ET CONTRAINTES ---")
    print(res["df_pk"].to_string(index=False))

    print("\n--- 3. CLÉS ÉTRANGÈRES ET INTÉGRITÉ RÉFÉRENTIELLE ---")
    print(res["df_integrity"].to_string(index=False))

    print("\n--- 4. STATISTIQUES DESCRIPTIVES NUMÉRIQUES ---")
    print(res["df_num"].to_string(index=False) if not res["df_num"].empty else "Aucune colonne numérique.")

    print("\n--- 5. DOUBLONS DÉTECTÉS ---")
    print(res["df_dups"].to_string(index=False))

    print("\n--- 6. FORMATS DE DATES EXISTANTS ---")
    print(res["df_dates"].to_string(index=False) if not res["df_dates"].empty else "Aucune colonne de date.")

    print("\n--- 7. VALEURS DISTINCTES CATÉGORIELLES (EXTRAIT COMPLET) ---")
    print(res["df_cat"].to_string(index=False) if not res["df_cat"].empty else "Aucune colonne catégorielle.")

    print("\n--- 8. PROFILING QUALITÉ PAR COLONNE ---")
    print(res["df_profile"].to_string(index=False))

    if not res["df_cross"].empty:
        print("\n--- 9. ANOMALIES TRANSVERSES ---")
        print(res["df_cross"].to_string(index=False))

    print("\n" + "=" * 90)
    print(f"  CSV   : {res['csv_path']}")
    print(f"  Excel : {res['xlsx_path']}")
    print("=" * 90)


if __name__ == "__main__":
    results = profile_database()
    print_console_summary(results)
