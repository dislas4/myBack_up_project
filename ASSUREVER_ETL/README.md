# ASSUREVER_ETL — Pipeline Data Warehouse & Data Quality

Pipeline ETL modulaire Python vers Microsoft SQL Server pour la plateforme **ASSUREVER × MYBAKUP**.

## Architecture Data Warehouse

`Assurever_OCR_DB (OLTP)` → `Extraction Python` → `bronze` → `Nettoyage & Validation` → `silver` → `Modélisation en étoile` → `gold` → `mart` (Power BI) / `ml` (Machine Learning), avec traçabilité complète dans `audit`.

## Structure complète du projet

```text
ASSUREVER_ETL/
├── config/
│   ├── database.py               # Connexions SQLAlchemy / PyODBC (.env)
│   └── settings.py               # Paramètres globaux, chemins et logging
├── profiling/
│   └── data_profiling.py         # Phase 1 : Inspection & rapport qualité avant nettoyage
├── extraction/
│   ├── base_extractor.py         # Extraction incrémentale par lots (chunks)
│   ├── extract_documents.py      # Documents_Fichiers (hors BLOB fichier_binaire)
│   ├── extract_contracts.py      # Contrats_Assurance
│   ├── extract_travelers.py      # Voyageurs_Beneficiaires
│   ├── extract_trips.py          # Voyages
│   └── extract_services.py       # Services_MyBakup
├── quality/
│   ├── validation.py             # Nettoyage texte, dates, e-mails, téléphones, montants
│   ├── duplicates.py             # Détection doublons métier
│   └── anomaly_detection.py      # Collecte CRITICAL / WARNING / INFO
├── transformations/
│   ├── clean_documents.py        # Transformation Silver Documents
│   ├── clean_contracts.py        # Transformation Silver Contrats
│   ├── clean_travelers.py        # Transformation Silver Voyageurs
│   ├── clean_trips.py            # Transformation Silver Voyages
│   └── clean_services.py         # Transformation Silver Services MyBakup
├── loading/
│   ├── load_bronze.py            # Chargement idempotent Bronze
│   ├── load_silver.py            # Chargement transactionnel Silver + Audit DQ
│   └── load_gold.py              # Chargement Dimensions, Faits & Bridge Gold
├── warehouse/
│   ├── create_schemas.sql        # Initialisation ASSUREVER_DWH, 6 schémas & audit
│   ├── create_dimensions.sql     # DDL Dimensions Gold
│   ├── create_facts.sql          # DDL Faits & Bridge Gold
│   ├── create_marts.sql          # Vues analytiques Power BI (mart.*)
│   └── create_ml_datasets.sql    # Vues Machine Learning sans data leakage (ml.*)
├── audit/
│   └── etl_logger.py             # Suivi ETL_Execution, ETL_Error_Log, Data_Quality_Errors
├── reports/
│   └── quality_report.py         # Rapport comparatif Bronze vs Silver & export Excel/CSV
├── tests/
│   ├── test_dates.py
│   ├── test_emails.py
│   ├── test_duplicates.py
│   └── test_transformations.py
├── logs/                         # Logs horodatés
├── output/                       # Rapports CSV & Excel générés
├── .env.example
├── .gitignore
├── requirements.txt
├── main.py                       # Orchestrateur complet bout-en-bout
└── README.md
```

## Installation & Configuration

```powershell
cd c:\Users\molo1\Downloads\files\ASSUREVER_ETL
copy .env.example .env
pip install -r requirements.txt
```

## Exécution

### Pipeline complet bout-en-bout
```powershell
python main.py
```
Avec profiling source inclus :
```powershell
python main.py --with-profiling
```

### Tests unitaires (`pytest`)
```powershell
python -m pytest tests -v
```

### Exécution étape par étape (optionnelle)
1. Profiling : `python profiling\data_profiling.py`
2. Bronze : `python loading\load_bronze.py`
3. Silver : `python loading\load_silver.py`
4. Gold : `python loading\load_gold.py`
5. Data Marts, ML & Rapport : `python reports\quality_report.py`
