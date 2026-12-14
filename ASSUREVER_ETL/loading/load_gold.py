"""
PHASE 4 — ALIMENTATION DE LA COUCHE GOLD (`ASSUREVER_DWH.gold`)
==================================================================
Construit le modèle dimensionnel en étoile à partir des tables Silver :
- Dimensions : `Dim_Temps`, `Dim_Document`, `Dim_Contrat`, `Dim_Voyageur` (pseudonymisée),
  `Dim_Voyage`, `Dim_Service` (avec clé inconnue `-1`).
- Faits : `Fact_Document`, `Fact_Contrat`, `Fact_Voyage`, `Fact_Service_MyBakup`.
- Bridge : `Bridge_Contrat_Voyageur`.
"""

from __future__ import annotations

import hashlib
import sys
from datetime import date, datetime
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Set, Tuple

import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from audit.etl_logger import ETLAuditManager, initialize_dwh_schemas
from config.database import execute_sql_script, get_sqlalchemy_engine, get_target_connection
from config.settings import BATCH_SIZE, TARGET_DWH_DB, WAREHOUSE_DIR, setup_logger

logger = setup_logger("loading.load_gold", "gold.log")

MOIS_FR = {
    1: "Janvier", 2: "Février", 3: "Mars", 4: "Avril",
    5: "Mai", 6: "Juin", 7: "Juillet", 8: "Août",
    9: "Septembre", 10: "Octobre", 11: "Novembre", 12: "Décembre",
}
JOURS_FR = {
    0: "Lundi", 1: "Mardi", 2: "Mercredi", 3: "Jeudi",
    4: "Vendredi", 5: "Samedi", 6: "Dimanche",
}


def _hash_pii(nom: Any, prenom: Any, date_naissance: Any, email: Any) -> str:
    """Pseudonymise l'identité d'un voyageur en SHA-256 pour la couche Gold."""
    raw = f"{nom or ''}|{prenom or ''}|{date_naissance or ''}|{email or ''}".strip().lower()
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _age_band(d_naiss: Any, est_mineur: bool) -> str:
    """Calcule la tranche d'âge analytique sans exposer la date de naissance."""
    if pd.isna(d_naiss) or d_naiss is None:
        return "Mineur (<18)" if est_mineur else "Inconnue"
    dt = pd.to_datetime(d_naiss, errors="coerce")
    if pd.isna(dt):
        return "Inconnue"
    age = (date.today() - dt.date()).days // 365
    if age < 18:
        return "0-17 ans (Mineur)"
    if age <= 25:
        return "18-25 ans"
    if age <= 40:
        return "26-40 ans"
    if age <= 60:
        return "41-60 ans"
    return "61+ ans"


def _to_sk_temps(val: Any) -> int:
    """Convertit une date en clé `YYYYMMDD` ou `-1` si absente."""
    if val is None or (isinstance(val, float) and pd.isna(val)) or pd.isna(val):
        return -1
    dt = pd.to_datetime(val, errors="coerce")
    if pd.isna(dt):
        return -1
    return int(dt.strftime("%Y%m%d"))


def _df_to_rows(df: pd.DataFrame) -> List[Tuple[Any, ...]]:
    clean = df.astype(object).where(pd.notna(df), None)
    rows: List[Tuple[Any, ...]] = []
    for rec in clean.itertuples(index=False, name=None):
        rows.append(tuple(
            v.to_pydatetime() if hasattr(v, "to_pydatetime")
            else (None if v is np.nan else (bool(v) if isinstance(v, np.bool_) else v))
            for v in rec
        ))
    return rows


def _insert_batched(cursor: Any, full_table: str, df: pd.DataFrame) -> int:
    if df.empty:
        return 0
    cols = list(df.columns)
    cols_sql = ", ".join(f"[{c}]" for c in cols)
    placeholders = ", ".join("?" for _ in cols)
    sql = f"INSERT INTO {full_table} ({cols_sql}) VALUES ({placeholders})"
    rows = _df_to_rows(df)
    for start in range(0, len(rows), BATCH_SIZE):
        cursor.executemany(sql, rows[start : start + BATCH_SIZE])
    return len(rows)


def _seed_unknown_dimension_rows(cursor: Any) -> None:
    """Insère les clés inconnues (`-1`) dans toutes les dimensions Gold."""
    cursor.execute("""
        IF NOT EXISTS (SELECT 1 FROM gold.Dim_Temps WHERE sk_temps = -1)
        INSERT INTO gold.Dim_Temps (sk_temps, date_complete, annee, trimestre, mois, nom_mois, jour, jour_semaine, nom_jour, est_weekend, annee_mois)
        VALUES (-1, NULL, NULL, NULL, NULL, 'Inconnu', NULL, NULL, 'Inconnu', 0, 'INCONNU');
    """)

    cursor.execute("""
        IF NOT EXISTS (SELECT 1 FROM gold.Dim_Document WHERE sk_document = -1)
        BEGIN
            SET IDENTITY_INSERT gold.Dim_Document ON;
            INSERT INTO gold.Dim_Document (sk_document, id_document_source, nom_fichier, numero_doc, type_fichier, qualite_ocr, est_hors_perimetre_assurance, necessite_verification_manuelle, statut_qualite, est_courant)
            VALUES (-1, -1, 'INCONNU', 'INCONNU', 'INCONNU', 'INCONNU', 0, 0, 'UNKNOWN', 1);
            SET IDENTITY_INSERT gold.Dim_Document OFF;
        END
    """)

    cursor.execute("""
        IF NOT EXISTS (SELECT 1 FROM gold.Dim_Contrat WHERE sk_contrat = -1)
        BEGIN
            SET IDENTITY_INSERT gold.Dim_Contrat ON;
            INSERT INTO gold.Dim_Contrat (sk_contrat, id_contrat_source, reference_contrat, reference_dossier, partenaire, produit_assurance, statut_contrat, formule, type_demande, duree_maximale_par_voyage, est_doublon_contrat, id_contrat_maitre, statut_qualite, est_courant)
            VALUES (-1, -1, 'INCONNU', 'INCONNU', 'INCONNU', 'Non renseigné', 'Inconnu', 'Inconnue', 'Non renseigné', 'Non renseignée', 0, NULL, 'UNKNOWN', 1);
            SET IDENTITY_INSERT gold.Dim_Contrat OFF;
        END
    """)

    cursor.execute("""
        IF NOT EXISTS (SELECT 1 FROM gold.Dim_Voyageur WHERE sk_voyageur = -1)
        BEGIN
            SET IDENTITY_INSERT gold.Dim_Voyageur ON;
            INSERT INTO gold.Dim_Voyageur (sk_voyageur, id_voyageur_source, identifiant_beneficiaire, voyageur_hash_id, role_voyageur, civilite, tranche_age, est_mineur, statut_email, email_valide, pays_residence, langue_preferee, est_doublon_voyageur, statut_qualite, est_courant)
            VALUES (-1, -1, 'INCONNU', 'UNKNOWN', 'Inconnu', 'Inconnue', 'Inconnue', 0, 'Inconnu', 0, 'Inconnu', 'Inconnue', 0, 'UNKNOWN', 1);
            SET IDENTITY_INSERT gold.Dim_Voyageur OFF;
        END
    """)

    cursor.execute("""
        IF NOT EXISTS (SELECT 1 FROM gold.Dim_Voyage WHERE sk_voyage = -1)
        BEGIN
            SET IDENTITY_INSERT gold.Dim_Voyage ON;
            INSERT INTO gold.Dim_Voyage (sk_voyage, id_voyage_source, destination, ville_arrivee, agence_distributrice, reference_reservation, est_voyage_annuel, est_doublon_voyage, statut_qualite, est_courant)
            VALUES (-1, -1, 'Inconnue', 'Non renseignée', 'Inconnue', 'INCONNU', 0, 0, 'UNKNOWN', 1);
            SET IDENTITY_INSERT gold.Dim_Voyage OFF;
        END
    """)

    cursor.execute("""
        IF NOT EXISTS (SELECT 1 FROM gold.Dim_Service WHERE sk_service = -1)
        BEGIN
            SET IDENTITY_INSERT gold.Dim_Service ON;
            INSERT INTO gold.Dim_Service (sk_service, id_service_source, acces_inclus, frais_acces_devise, paiement_consultations, activation_automatique, invitation_voyageur_configuree, statut_qualite, est_courant)
            VALUES (-1, -1, 'Inconnu', 'EUR', 'Non renseigné', 'Inconnue', 'Inconnue', 'UNKNOWN', 1);
            SET IDENTITY_INSERT gold.Dim_Service OFF;
        END
    """)


def _build_dim_temps_rows(dates: Iterable[Any], existing_sks: Set[int]) -> pd.DataFrame:
    """Construit les nouvelles lignes pour `gold.Dim_Temps` à partir de toutes les dates Silver."""
    unique_dates: Dict[int, date] = {}
    for val in dates:
        if val is None or pd.isna(val):
            continue
        dt = pd.to_datetime(val, errors="coerce")
        if pd.isna(dt):
            continue
        d = dt.date()
        sk = int(d.strftime("%Y%m%d"))
        if sk not in existing_sks and sk not in unique_dates:
            unique_dates[sk] = d

    rows = []
    for sk, d in sorted(unique_dates.items()):
        wd = d.weekday()
        rows.append({
            "sk_temps": sk,
            "date_complete": d,
            "annee": d.year,
            "trimestre": ((d.month - 1) // 3) + 1,
            "mois": d.month,
            "nom_mois": MOIS_FR[d.month],
            "jour": d.day,
            "jour_semaine": wd + 1,
            "nom_jour": JOURS_FR[wd],
            "est_weekend": wd >= 5,
            "annee_mois": d.strftime("%Y-%m"),
        })
    return pd.DataFrame(rows)


def run_gold_pipeline(batch_id: Optional[str] = None) -> Dict[str, Any]:
    """
    Exécute la modélisation et le chargement complet de la couche Gold :
    Dimensions (`Dim_*`), Faits (`Fact_*`) et Table Pont (`Bridge_Contrat_Voyageur`).
    """
    initialize_dwh_schemas()
    execute_sql_script(str(WAREHOUSE_DIR / "create_dimensions.sql"), database=TARGET_DWH_DB)
    execute_sql_script(str(WAREHOUSE_DIR / "create_facts.sql"), database=TARGET_DWH_DB)

    audit = ETLAuditManager("PIPELINE_GOLD", batch_id=batch_id)
    audit.start_execution()

    total_read = 0
    total_inserted = 0

    try:
        engine = get_sqlalchemy_engine(TARGET_DWH_DB)
        with engine.connect() as conn:
            df_docs = pd.read_sql("SELECT * FROM silver.Documents_Nettoyes", conn)
            df_ctr = pd.read_sql("SELECT * FROM silver.Contrats_Nettoyes", conn)
            df_voy = pd.read_sql("SELECT * FROM silver.Voyageurs_Nettoyes", conn)
            df_trp = pd.read_sql("SELECT * FROM silver.Voyages_Nettoyes", conn)
            df_srv = pd.read_sql("SELECT * FROM silver.Services_Nettoyes", conn)

        total_read = len(df_docs) + len(df_ctr) + len(df_voy) + len(df_trp) + len(df_srv)

        with get_target_connection() as conn:
            cursor = conn.cursor()
            cursor.fast_executemany = True

            # Nettoyage transactionnel pour rechargement idempotent (faits/bridge puis dimensions hors -1)
            for tbl_del in (
                "gold.Bridge_Contrat_Voyageur",
                "gold.Fact_Service_MyBakup",
                "gold.Fact_Voyage",
                "gold.Fact_Contrat",
                "gold.Fact_Document",
            ):
                cursor.execute(f"DELETE FROM {tbl_del}")

            for dim_del, pk_col in (
                ("gold.Dim_Service", "sk_service"),
                ("gold.Dim_Voyage", "sk_voyage"),
                ("gold.Dim_Voyageur", "sk_voyageur"),
                ("gold.Dim_Contrat", "sk_contrat"),
                ("gold.Dim_Document", "sk_document"),
            ):
                cursor.execute(f"DELETE FROM {dim_del} WHERE {pk_col} <> -1")

            _seed_unknown_dimension_rows(cursor)

            # 1. Dim_Temps
            cursor.execute("SELECT sk_temps FROM gold.Dim_Temps")
            existing_temps = {int(r[0]) for r in cursor.fetchall()}
            all_dates = pd.concat([
                df_docs["date_import"],
                df_ctr["date_souscription"],
                df_ctr["debut_couverture"],
                df_ctr["fin_couverture"],
                df_ctr["date_annulation"],
                df_ctr["date_retractation"],
                df_trp["date_depart"],
                df_trp["date_retour"],
            ], ignore_index=True)
            df_dim_temps = _build_dim_temps_rows(all_dates, existing_temps)
            cnt_temps = _insert_batched(cursor, "gold.Dim_Temps", df_dim_temps)

            # 2. Dim_Document
            df_dim_doc = pd.DataFrame({
                "id_document_source": df_docs["id_document"],
                "nom_fichier": df_docs["nom_fichier"].fillna("INCONNU"),
                "numero_doc": df_docs["numero_doc"].fillna("Non renseigné"),
                "type_fichier": df_docs["type_fichier"].fillna("INCONNU"),
                "qualite_ocr": df_docs["qualite_ocr"].fillna("INCONNU"),
                "est_hors_perimetre_assurance": df_docs["est_hors_perimetre_assurance"].astype(bool),
                "necessite_verification_manuelle": df_docs["necessite_verification_manuelle"].astype(bool),
                "statut_qualite": df_docs["statut_qualite"],
                "est_courant": True,
            })
            cnt_dim_doc = _insert_batched(cursor, "gold.Dim_Document", df_dim_doc)

            # 3. Dim_Contrat
            df_dim_ctr = pd.DataFrame({
                "id_contrat_source": df_ctr["id_contrat"],
                "reference_contrat": df_ctr["reference_contrat"].fillna("Non renseignée"),
                "reference_dossier": df_ctr["reference_dossier"].fillna("Non renseignée"),
                "partenaire": df_ctr["partenaire"].fillna("ASSUREVER"),
                "produit_assurance": df_ctr["produit_assurance"].fillna("Non renseigné"),
                "statut_contrat": df_ctr["statut_contrat"].fillna("Inconnu"),
                "formule": df_ctr["formule"].fillna("Non renseignée"),
                "type_demande": df_ctr["type_demande"].fillna("Non renseigné"),
                "duree_maximale_par_voyage": df_ctr["duree_maximale_par_voyage"].fillna("Non renseignée"),
                "est_doublon_contrat": df_ctr["est_doublon_contrat"].astype(bool),
                "id_contrat_maitre": df_ctr["id_contrat_maitre"],
                "statut_qualite": df_ctr["statut_qualite"],
                "est_courant": True,
            })
            cnt_dim_ctr = _insert_batched(cursor, "gold.Dim_Contrat", df_dim_ctr)

            # 4. Dim_Voyageur (pseudonymisée SHA-256)
            df_dim_voy = pd.DataFrame({
                "id_voyageur_source": df_voy["id_voyageur"],
                "identifiant_beneficiaire": df_voy["identifiant_beneficiaire"].fillna("Non renseigné"),
                "voyageur_hash_id": [
                    _hash_pii(r["nom"], r["prenom"], r["date_naissance"], r["email"])
                    for _, r in df_voy.iterrows()
                ],
                "role_voyageur": df_voy["role_voyageur"].fillna("Non renseigné"),
                "civilite": df_voy["civilite"].fillna("Non renseignée"),
                "tranche_age": [
                    _age_band(r["date_naissance"], bool(r["est_mineur"]))
                    for _, r in df_voy.iterrows()
                ],
                "est_mineur": df_voy["est_mineur"].astype(bool),
                "statut_email": df_voy["statut_email"].fillna("Inconnu"),
                "email_valide": df_voy["email_valide"].astype(bool),
                "pays_residence": df_voy["pays_residence"].fillna("Non renseigné"),
                "langue_preferee": df_voy["langue_preferee"].fillna("Non renseignée"),
                "est_doublon_voyageur": df_voy["est_doublon_voyageur"].astype(bool),
                "statut_qualite": df_voy["statut_qualite"],
                "est_courant": True,
            })
            cnt_dim_voy = _insert_batched(cursor, "gold.Dim_Voyageur", df_dim_voy)

            # 5. Dim_Voyage
            df_dim_trp = pd.DataFrame({
                "id_voyage_source": df_trp["id_voyage"],
                "destination": df_trp["destination"].fillna("Destination inconnue"),
                "ville_arrivee": df_trp["ville_arrivee"].fillna("Non renseignée"),
                "agence_distributrice": df_trp["agence_distributrice"].fillna("Non renseignée"),
                "reference_reservation": df_trp["reference_reservation"].fillna("Non renseignée"),
                "est_voyage_annuel": df_trp["est_voyage_annuel"].astype(bool),
                "est_doublon_voyage": df_trp["est_doublon_voyage"].astype(bool),
                "statut_qualite": df_trp["statut_qualite"],
                "est_courant": True,
            })
            cnt_dim_trp = _insert_batched(cursor, "gold.Dim_Voyage", df_dim_trp)

            # 6. Dim_Service
            df_dim_srv = pd.DataFrame({
                "id_service_source": df_srv["id_service"],
                "acces_inclus": df_srv["acces_inclus"].fillna("Non renseigné"),
                "frais_acces_devise": df_srv["frais_acces_devise"].fillna("EUR"),
                "paiement_consultations": df_srv["paiement_consultations"].fillna("Non renseigné"),
                "activation_automatique": df_srv["activation_automatique"].fillna("Non renseignée"),
                "invitation_voyageur_configuree": df_srv["invitation_voyageur_configuree"].fillna("Non renseignée"),
                "statut_qualite": df_srv["statut_qualite"],
                "est_courant": True,
            })
            cnt_dim_srv = _insert_batched(cursor, "gold.Dim_Service", df_dim_srv)

            # Récupération des Surrogate Keys générées
            cursor.execute("SELECT id_document_source, sk_document FROM gold.Dim_Document WHERE est_courant = 1")
            sk_doc_map = {int(r[0]): int(r[1]) for r in cursor.fetchall()}

            cursor.execute("SELECT id_contrat_source, sk_contrat FROM gold.Dim_Contrat WHERE est_courant = 1")
            sk_ctr_map = {int(r[0]): int(r[1]) for r in cursor.fetchall()}

            cursor.execute("SELECT id_voyageur_source, sk_voyageur FROM gold.Dim_Voyageur WHERE est_courant = 1")
            sk_voy_map = {int(r[0]): int(r[1]) for r in cursor.fetchall()}

            cursor.execute("SELECT id_voyage_source, sk_voyage FROM gold.Dim_Voyage WHERE est_courant = 1")
            sk_trp_map = {int(r[0]): int(r[1]) for r in cursor.fetchall()}

            cursor.execute("SELECT id_service_source, sk_service FROM gold.Dim_Service WHERE est_courant = 1")
            sk_srv_map = {int(r[0]): int(r[1]) for r in cursor.fetchall()}

            # 7. Fact_Document (1 ligne / document)
            df_fact_doc = pd.DataFrame({
                "sk_document": [sk_doc_map.get(int(x), -1) for x in df_docs["id_document"]],
                "sk_temps_import": [_to_sk_temps(x) for x in df_docs["date_import"]],
                "score_confiance": df_docs["score_confiance"],
                "taille_fichier_octets": df_docs["taille_fichier_octets"],
                "taille_binaire_detectee": df_docs["taille_binaire_detectee"],
                "nb_documents": 1,
                "flag_verification_manuelle": df_docs["necessite_verification_manuelle"].astype(bool),
                "flag_hors_perimetre": df_docs["est_hors_perimetre_assurance"].astype(bool),
                "batch_id": audit.batch_id,
            })
            cnt_fact_doc = _insert_batched(cursor, "gold.Fact_Document", df_fact_doc)

            # Comptage des voyageurs rattachés par contrat (sans jointure multiplicatrice)
            voy_counts_by_ctr = df_voy.groupby("id_contrat")["id_voyageur"].count().to_dict()

            # 8. Fact_Contrat (1 ligne / contrat)
            duree_couv = []
            for _, r in df_ctr.iterrows():
                d1 = pd.to_datetime(r["debut_couverture"], errors="coerce")
                d2 = pd.to_datetime(r["fin_couverture"], errors="coerce")
                if pd.notna(d1) and pd.notna(d2) and d2 >= d1:
                    duree_couv.append(int((d2 - d1).days + 1))
                else:
                    duree_couv.append(None)

            df_fact_ctr = pd.DataFrame({
                "sk_contrat": [sk_ctr_map.get(int(x), -1) for x in df_ctr["id_contrat"]],
                "sk_document": [sk_doc_map.get(int(x), -1) for x in df_ctr["id_document"]],
                "sk_temps_souscription": [_to_sk_temps(x) for x in df_ctr["date_souscription"]],
                "sk_temps_debut_couverture": [_to_sk_temps(x) for x in df_ctr["debut_couverture"]],
                "sk_temps_fin_couverture": [_to_sk_temps(x) for x in df_ctr["fin_couverture"]],
                "sk_temps_annulation": [_to_sk_temps(x) for x in df_ctr["date_annulation"]],
                "sk_temps_retractation": [_to_sk_temps(x) for x in df_ctr["date_retractation"]],
                "duree_couverture_jours": duree_couv,
                "nombre_beneficiaires_contrat": df_ctr["nombre_beneficiaires"],
                "nb_voyageurs_rattaches": [int(voy_counts_by_ctr.get(int(x), 0)) for x in df_ctr["id_contrat"]],
                "nb_contrats": 1,
                "flag_annule": df_ctr["statut_contrat"].eq("Annulé"),
                "flag_modifie": df_ctr["statut_contrat"].eq("Modifié"),
                "flag_retracte": df_ctr["statut_contrat"].str.contains("Résilié", na=False),
                "flag_doublon": df_ctr["est_doublon_contrat"].astype(bool),
                "batch_id": audit.batch_id,
            })
            cnt_fact_ctr = _insert_batched(cursor, "gold.Fact_Contrat", df_fact_ctr)

            # 9. Fact_Voyage (1 ligne / voyage)
            df_fact_trp = pd.DataFrame({
                "sk_voyage": [sk_trp_map.get(int(x), -1) for x in df_trp["id_voyage"]],
                "sk_contrat": [sk_ctr_map.get(int(x), -1) for x in df_trp["id_contrat"]],
                "sk_temps_depart": [_to_sk_temps(x) for x in df_trp["date_depart"]],
                "sk_temps_retour": [_to_sk_temps(x) for x in df_trp["date_retour"]],
                "duree_sejour_jours": df_trp["duree_sejour_jours"],
                "nombre_voyageurs": df_trp["nombre_voyageurs"],
                "nb_voyages": 1,
                "flag_voyage_annuel": df_trp["est_voyage_annuel"].astype(bool),
                "batch_id": audit.batch_id,
            })
            cnt_fact_trp = _insert_batched(cursor, "gold.Fact_Voyage", df_fact_trp)

            # 10. Fact_Service_MyBakup (1 ligne / service)
            df_fact_srv = pd.DataFrame({
                "sk_service": [sk_srv_map.get(int(x), -1) for x in df_srv["id_service"]],
                "sk_contrat": [sk_ctr_map.get(int(x), -1) for x in df_srv["id_contrat"]],
                "frais_acces_montant": df_srv["frais_acces_montant"],
                "nb_services": 1,
                "flag_acces_inclus": df_srv["acces_inclus"].eq("Oui"),
                "flag_acces_a_revoquer": df_srv["acces_inclus"].eq("À révoquer"),
                "flag_invitation_configuree": df_srv["invitation_voyageur_configuree"].fillna("").str.startswith("Autorisée"),
                "batch_id": audit.batch_id,
            })
            cnt_fact_srv = _insert_batched(cursor, "gold.Fact_Service_MyBakup", df_fact_srv)

            # 11. Bridge_Contrat_Voyageur
            bridge_rows = []
            for _, r in df_voy.iterrows():
                cid = int(r["id_contrat"])
                n_v = max(1, int(voy_counts_by_ctr.get(cid, 1)))
                bridge_rows.append({
                    "sk_contrat": sk_ctr_map.get(cid, -1),
                    "sk_voyageur": sk_voy_map.get(int(r["id_voyageur"]), -1),
                    "role_voyageur": r["role_voyageur"] or "Non renseigné",
                    "poids_allocation": round(1.0 / n_v, 4),
                })
            df_bridge = pd.DataFrame(bridge_rows)
            cnt_bridge = _insert_batched(cursor, "gold.Bridge_Contrat_Voyageur", df_bridge)

            conn.commit()

        summary = {
            "gold.Dim_Temps": cnt_temps,
            "gold.Dim_Document": cnt_dim_doc,
            "gold.Dim_Contrat": cnt_dim_ctr,
            "gold.Dim_Voyageur": cnt_dim_voy,
            "gold.Dim_Voyage": cnt_dim_trp,
            "gold.Dim_Service": cnt_dim_srv,
            "gold.Fact_Document": cnt_fact_doc,
            "gold.Fact_Contrat": cnt_fact_ctr,
            "gold.Fact_Voyage": cnt_fact_trp,
            "gold.Fact_Service_MyBakup": cnt_fact_srv,
            "gold.Bridge_Contrat_Voyageur": cnt_bridge,
        }
        total_inserted = sum(summary.values())

        audit.end_execution(
            statut="SUCCESS",
            lignes_lues=total_read,
            lignes_inserees=total_inserted,
            lignes_rejetees=0,
        )
        return {"batch_id": audit.batch_id, "tables": summary, "total_inserted": total_inserted}

    except Exception as exc:
        audit.log_technical_error("GOLD_LOAD", "LOAD", str(exc), exc=exc)
        audit.end_execution(
            statut="FAILED",
            lignes_lues=total_read,
            lignes_inserees=total_inserted,
            message_erreur=str(exc),
        )
        raise


if __name__ == "__main__":
    res = run_gold_pipeline()
    print("\n=== RÉSULTAT CHARGEMENT GOLD ===")
    print(f"Batch ID : {res['batch_id']}")
    for tbl, cnt in res["tables"].items():
        print(f"  • {tbl:<32} : {cnt} ligne(s) insérée(s)")
    print(f"TOTAL GOLD INSÉRÉ : {res['total_inserted']} ligne(s)")
