# ASSUREVER × MyBakup — Système de Traitement des Contrats d'Assurance Voyage

Plateforme complète d'extraction OCR, de gestion opérationnelle et d'analyse analytique des contrats d'assurance voyage ASSUREVER. Le système couvre l'intégralité de la chaîne de valeur : extraction automatique des données depuis des documents bruts (DOCX, PDF, images) jusqu'à un Data Warehouse analytique prêt pour Power BI et le Machine Learning.

---

## Table des matières

1. [Architecture globale](#architecture-globale)
2. [Prérequis](#prérequis)
3. [Installation](#installation)
4. [Lancement rapide](#lancement-rapide)
5. [Composants du projet](#composants-du-projet)
   - [Moteur OCR — `ocr_extractor_model.py`](#1-moteur-ocr--ocr_extractor_modelpy)
   - [Export SQL — `export_to_sqlserver.py`](#2-export-sql--export_to_sqlserverpy)
   - [Serveur Web + API — `server.py`](#3-serveur-web--api--serverpy)
   - [Interface Angular — `assurance-ocr-web/`](#4-interface-angular--assurance-ocr-web)
   - [Pipeline ETL — `ASSUREVER_ETL/`](#5-pipeline-etl--assurever_etl)
6. [Bases de données](#bases-de-données)
7. [Scripts de lancement](#scripts-de-lancement)
8. [Configuration](#configuration)
9. [Corpus de tests](#corpus-de-tests)
10. [Exemple de requêtes SQL](#exemple-de-requêtes-sql)

---

## Architecture globale

```
document/  (DOCX + PDF + Images)
     │
     ▼
[1] ocr_extractor_model.py ──────────────────► Extraction_Assurever_MyBakup.xlsx
     │
     ├──► export_to_sqlserver.py ──────────► Assurever_OCR_DB  (SQL Server OLTP)
     │                                              │
     └──► server.py  (API REST + SPA)              │
               │  ▲                                 │
               │  │  appels /api/*                  │
               ▼  │                                 │
     assurance-ocr-web  (Angular 21 SPA)            │
     http://localhost:4200                           │
                                                     ▼
     ASSUREVER_ETL/main.py ──────────────► ASSUREVER_DWH  (SQL Server DWH)
     Bronze → Silver → Gold → Mart / ML    (étoile + Power BI + ML views)
```

Le flux de données est linéaire et unidirectionnel :

1. **Extraction OCR** — analyse les fichiers du dossier `document/` et produit des JSON structurés + un classeur Excel.
2. **Base opérationnelle (`Assurever_OCR_DB`)** — les données extraites sont stockées dans 5 tables relationnelles normalisées.
3. **Interface web** — `server.py` expose ces données via une API REST consommée par l'application Angular, qui permet aux opérateurs de réviser, corriger et valider les contrats.
4. **Data Warehouse (`ASSUREVER_DWH`)** — `ASSUREVER_ETL` lit la base opérationnelle et alimente un entrepôt analytique en étoile (6 schémas) avec traçabilité complète.

---

## Prérequis

| Composant | Version minimale |
|---|---|
| Python | 3.11+ (testé jusqu'à 3.14) |
| Node.js | 20+ |
| Angular CLI | 21+ |
| SQL Server | 2019+ (instance locale ou distante) |
| ODBC Driver | 17 ou 18 for SQL Server |
| Tesseract OCR | 5+ *(uniquement pour PDF scannés et images)* |

**Dépendances Python (racine) :**

```
pymupdf        # extraction PDF haute fidélité
pdfplumber     # fallback PDF
pypdf          # fallback PDF niveau 3
pillow         # traitement d'images
pytesseract    # OCR (optionnel, pour scans)
openpyxl       # génération Excel
pyodbc         # connexion SQL Server
```

**Dépendances Python (ETL) :**

```
pandas>=2.2.0
numpy>=1.26.0
SQLAlchemy>=2.0.0
pyodbc>=5.1.0
python-dotenv>=1.0.0
openpyxl>=3.1.0
pytest>=8.0.0
```

---

## Installation

### 1. Cloner le dépôt

```bash
git clone <url-du-repo>
cd files
```

### 2. Installer les dépendances Python (racine)

```bash
pip install pymupdf pdfplumber pypdf pillow pytesseract openpyxl pyodbc
```

### 3. Installer les dépendances du pipeline ETL

```bash
pip install -r ASSUREVER_ETL/requirements.txt
```

### 4. Configurer la connexion SQL Server (ETL)

```bash
copy ASSUREVER_ETL\.env.example ASSUREVER_ETL\.env
```

Éditez `ASSUREVER_ETL/.env` avec vos paramètres :

```env
SQL_SERVER=MOH\MSSQLSERVER01
SQL_USER=sa
SQL_PASSWORD=votre_mot_de_passe
SOURCE_DB=Assurever_OCR_DB
TARGET_DWH_DB=ASSUREVER_DWH
BATCH_SIZE=1000
LOG_LEVEL=INFO
```

### 5. Installer les dépendances Angular

```bash
cd assurance-ocr-web
npm install
npm run build
cd ..
```

### 6. (Optionnel) Configurer Tesseract pour les PDF scannés

Téléchargez Tesseract depuis [tesseract-ocr.github.io](https://tesseract-ocr.github.io/) et ajoutez son chemin d'installation à la variable `PATH`.

---

## Lancement rapide

### Lancement complet en une commande (Windows)

Double-cliquez sur **`LANCER_TOUT_LE_PROJET.bat`** ou exécutez :

```bat
LANCER_TOUT_LE_PROJET.bat
```

Ce script enchaîne automatiquement :
1. Extraction OCR de tous les documents → `Extraction_Assurever_MyBakup.xlsx`
2. Export vers SQL Server (`Assurever_OCR_DB`)
3. Construction Angular si nécessaire + démarrage du serveur sur **http://localhost:4200**

### Lancement modulaire

```bat
:: Extraction OCR seule
lancer_extraction.bat

:: Export SQL Server seul
lancer_export_sqlserver.bat

:: Serveur web seul (si Angular déjà buildé)
LANCER_SERVEUR_WEB.bat

:: Interface Angular en mode développement
lancer_interface_web.bat

:: Tableau de bord OCR en temps réel (terminal)
suivre_scores.bat

:: Pipeline ETL complet (OLTP → DWH)
cd ASSUREVER_ETL
python main.py

:: Pipeline ETL avec profiling source
python main.py --with-profiling
```

---

## Composants du projet

### 1. Moteur OCR — `ocr_extractor_model.py`

Le cœur du système. La classe `DocumentOCRExtractor` extrait automatiquement les données structurées de tout document d'assurance voyage.

**Formats supportés :** `.docx`, `.pdf` (vectoriel et scanné), `.png`, `.jpg`, `.tiff`, `.bmp`

**Chaîne d'extraction PDF (avec fallback automatique) :**

```
PyMuPDF (fitz)
   └── OCR Tesseract si page < 40 caractères (PDF scanné)
       └── Fallback : pdfplumber
           └── Fallback : pypdf
```

**Parseur sémantique :** un dictionnaire de plus de 100 libellés (en français, avec et sans accents) mappe les champs extraits vers des clés canoniques, répartis en quatre sections :

| Section | Champs principaux |
|---|---|
| `contract` | référence, partenaire, statut, formule, dates de couverture, codes d'activation... |
| `travelers` | civilité, nom, prénom, date de naissance, e-mail, téléphone, rôle... |
| `trip` | destination, dates de départ/retour, agence, référence réservation... |
| `mybakup` | accès inclus, frais, paiement consultations, activation automatique... |

**Score de confiance (0–100 %) :** calculé par déduction de points sur les champs manquants ou malformés (ex. : −20 pts sans référence contrat, −22 pts sans e-mail, −25 pts sans voyageur détecté). Affiché en temps réel dans l'interface.

**Utilisation en ligne de commande :**

```bash
# Traiter tous les documents d'un dossier
python ocr_extractor_model.py --input-dir ./document --output Extraction_Assurever_MyBakup.xlsx

# Surveiller les scores en temps réel
python suivre_scores.py --watch
```

---

### 2. Export SQL — `export_to_sqlserver.py`

Charge les données extraites par l'OCR dans la base opérationnelle `Assurever_OCR_DB` sur SQL Server.

- Crée automatiquement la base et les 5 tables si elles n'existent pas.
- Crée la vue `vw_Extraction_Complete` (jointure des 5 tables).
- Stocke le fichier binaire original dans la colonne `fichier_binaire` (`VARBINARY(MAX)`).
- Essaie successivement l'authentification SQL (`sa`) et l'authentification Windows.
- Compatible ODBC Driver 18, 17 et SQL Server legacy.

---

### 3. Serveur Web + API — `server.py`

Serveur HTTP autonome (Python standard `http.server`, sans Flask ni FastAPI) qui sert simultanément l'application Angular et une API REST complète.

**URL :** `http://localhost:4200`

**Endpoints API :**

| Méthode | Route | Description |
|---|---|---|
| `GET` | `/api/documents` | Liste tous les contrats extraits (avec scores OCR) |
| `GET` | `/api/scores` | Tableau récapitulatif des scores de confiance |
| `POST` | `/api/upload` | Upload multipart : reçoit un fichier, lance l'OCR, insère en base |
| `POST` | `/api/documents/save` | Sauvegarde les modifications du formulaire Angular |
| `POST` | `/api/documents/sync-all` | Re-synchronise tous les documents vers SQL Server |
| `DELETE` / `POST` | `/api/documents` / `/api/documents/delete` | Suppression douce (fichier déplacé dans `.trash/`) |
| `GET` | `/*` | Sert les fichiers statiques de l'application Angular |

**Points notables :**
- Bootstrap automatique à l'ouverture : crée la base et les tables si elles sont absentes.
- Cache mémoire des documents pour éviter de relancer l'OCR à chaque requête.
- Parser multipart maison (compatible Python 3.14, sans le module `cgi` déprécié).
- Suppression douce : les fichiers supprimés sont déplacés dans `.trash/`, non effacés.

```bash
python server.py 4200
```

---

### 4. Interface Angular — `assurance-ocr-web/`

Application Angular 21 standalone basée entièrement sur l'API Signals, sans bibliothèque d'état externe.

**Fonctionnalités :**

- **Barre latérale** : liste de tous les contrats avec badge de score OCR coloré (vert ≥ 98 %, ambre ≥ 85 %, rouge < 85 %), tag de statut et alertes contextuelles.
- **Formulaire tabulé (5 onglets)** :
  1. *Contrat & Couverture* — partenaire, références, dates, formule, champs conditionnels (modification, annulation, rétractation, codes d'activation)
  2. *Voyageurs & Bénéficiaires* — liste dynamique avec badge statut e-mail, ajout/suppression
  3. *Détails du Voyage* — destination, dates, agence
  4. *Services MyBakup* — paramètres d'accès, frais, règles de consultation
  5. *Métadonnées & OCR brut* — lecture seule : nom fichier, cas testé, paragraphes bruts
- **Import OCR** : glisser-déposer ou sélecteur multi-fichiers → POST vers `/api/upload` → nouveau document en tête de liste immédiatement.
- **Polling automatique** toutes les 5 secondes : toast si un nouveau document est détecté.
- **Mode dégradé** : si le serveur est inaccessible, charge les 11 cas de test embarqués dans `documents.data.ts`.
- **Export JSON** côté navigateur (Blob download).
- **Statistiques en temps réel** : compteurs Actifs / Modifiés / Annulés / Alertes en en-tête.

**Stack technique :**

| Élément | Version |
|---|---|
| Angular | 21.2 |
| TypeScript | 5.9 |
| RxJS | 7.8 |
| Build | Angular CLI + Vite |
| Formatter | Prettier 3.8 |

```bash
# Développement
cd assurance-ocr-web
ng serve

# Production
ng build
```

---

### 5. Pipeline ETL — `ASSUREVER_ETL/`

Pipeline ETL modulaire en Python qui transforme la base opérationnelle `Assurever_OCR_DB` en un Data Warehouse analytique `ASSUREVER_DWH` avec schéma en étoile.

#### Stages du pipeline

```
python main.py [--with-profiling]
```

| Étape | Module | Description |
|---|---|---|
| 0 (optionnel) | `profiling/data_profiling.py` | Profiling source : schémas, comptages, taux de nullité, distributions |
| 1 — Bronze | `loading/load_bronze.py` | Extraction incrémentale depuis `Assurever_OCR_DB` par lots de 1 000 lignes |
| 2 — Silver | `loading/load_silver.py` | Nettoyage, validation, déduplication, audit DQ |
| 3 — Gold | `loading/load_gold.py` | Modélisation en étoile : dimensions + faits + bridge |
| 4 — Mart/ML | `reports/quality_report.py` | Vues Power BI (`mart.*`), datasets ML (`ml.*`), rapport Excel |

#### Transformations Silver

Les modules `transformations/clean_*.py` appliquent :
- Normalisation des textes et des noms (casse, accents, caractères spéciaux)
- Parsing des dates dans plusieurs formats français (`dd/mm/yyyy`, `dd-mm-yyyy`...)
- Validation des e-mails (regex RFC-compliant) et des numéros de téléphone
- Parsing des montants et des durées
- Déduplication par clé métier (référence contrat + partenaire)
- Classification des anomalies : `CRITICAL` / `WARNING` / `INFO`

#### Couche d'audit

Chaque exécution est tracée dans trois tables SQL Server :

| Table | Contenu |
|---|---|
| `audit.ETL_Execution` | Batch ID, pipeline, timestamps, durée, compteurs lignes, statut |
| `audit.ETL_Error_Log` | Erreurs techniques avec étape, type, stack trace |
| `audit.Data_Quality_Errors` | Anomalies par champ : sévérité, règle, valeur originale/transformée, décision |

#### Structure du Data Warehouse

```
ASSUREVER_DWH
├── bronze.*   — copies brutes des tables OLTP
├── silver.*   — données nettoyées, validées, dédupliquées
├── gold.*     — schéma en étoile : Dim_Contrats, Dim_Voyageurs, Dim_Destinations, Fact_Contrats, Fact_Incidents, Bridge_Voyageurs_Contrats
├── mart.*     — vues analytiques optimisées pour Power BI
├── ml.*       — features ML sans fuite de données
└── audit.*    — traces d'exécution + anomalies DQ
```

#### Tests

```bash
cd ASSUREVER_ETL
pytest tests -v
```

Couvre : parsing de dates (`test_dates.py`), validation d'e-mails (`test_emails.py`), déduplication (`test_duplicates.py`), transformations métier (`test_transformations.py`).

---

## Bases de données

### `Assurever_OCR_DB` — Base opérationnelle (OLTP)

5 tables relationnelles normalisées, créées automatiquement au premier lancement :

```
dbo.Documents_Fichiers          — métadonnées fichier, score OCR, binaire
    └── dbo.Contrats_Assurance  — données contrat complètes
            ├── dbo.Voyageurs_Beneficiaires  — voyageurs (un par ligne)
            ├── dbo.Voyages                 — détails du voyage
            └── dbo.Services_MyBakup        — paramètres MyBakup
```

Vue : `vw_Extraction_Complete` — jointure complète des 5 tables.

### `ASSUREVER_DWH` — Data Warehouse analytique

6 schémas (voir section ETL). Alimenté par `ASSUREVER_ETL`.

---

## Scripts de lancement

| Script | Action |
|---|---|
| `LANCER_TOUT_LE_PROJET.bat` | Lancement complet : OCR → SQL → Angular → Serveur |
| `LANCER_SERVEUR_WEB.bat` | Serveur web seul (Angular déjà buildé) |
| `lancer_extraction.bat` | OCR seul → Excel |
| `lancer_export_sqlserver.bat` | Export SQL seul |
| `lancer_interface_web.bat` | `ng serve` (mode développement Angular) |
| `lancer_interface_web_rapide.bat` | Serveur de prod Angular rapide |
| `suivre_scores.bat` | Tableau de bord OCR temps réel en terminal |
| `powershell.bat` | PowerShell dans le répertoire du projet |

---

## Configuration

### Connexion SQL Server (`server.py` et `export_to_sqlserver.py`)

Les paramètres de connexion sont définis en tête de chaque fichier :

```python
SERVER_NAME = r"MOH\MSSQLSERVER01"
SQL_USER    = "sa"
SQL_PWD     = "votre_mot_de_passe"
DB_NAME     = "Assurever_OCR_DB"
```

Le serveur essaie successivement l'authentification SQL puis Windows, et les pilotes ODBC 18, 17 et legacy.

### Pipeline ETL (`ASSUREVER_ETL/.env`)

```env
SQL_SERVER=MOH\MSSQLSERVER01
SQL_DRIVER=ODBC Driver 18 for SQL Server
SQL_AUTH_MODE=sql          # 'sql' ou 'windows'
SQL_USER=sa
SQL_PASSWORD=votre_mot_de_passe
SQL_TRUST_CERT=yes
SOURCE_DB=Assurever_OCR_DB
TARGET_DWH_DB=ASSUREVER_DWH
LOG_LEVEL=INFO
BATCH_SIZE=1000
```

---

## Corpus de tests

Le dossier `document/` contient 15 cas de test DOCX (`Assurever_Doc_01` à `Assurever_Doc_15`) couvrant les principaux scénarios métier :

| Numéro | Scénario |
|---|---|
| 01 | Nouvelle souscription individuelle |
| 02 | Doublon de notification (même contrat, 2ᵉ envoi) |
| 03 | Modification de dates de couverture |
| 04 | Annulation de contrat |
| 05 | Contrat famille (plusieurs bénéficiaires) |
| 06 | E-mail manquant (voyageur sans adresse) |
| 07 | E-mail invalide (format incorrect) |
| 08 | Contrat annuel multi-voyages |
| 09 | Code d'activation expiré |
| 10 | Formule Premium (accompagnement renforcé) |
| 11 | Rétractation dans le délai légal |
| 12 | Résiliation anticipée |
| 13 | Souscription couple (souscripteur + conjoint) |
| 14 | Contrat avec référence réservation |
| 15 | Souscription avec agence distributrice |

Des fichiers PDF (`ASV-2026-XXXXXXXX.pdf`) sont également présents pour tester les chemins d'extraction PDF vectoriel et OCR.

---

## Exemple de requêtes SQL

Le fichier `requetes_ssms_exemples.sql` contient des requêtes prêtes à l'emploi. Exemples :

```sql
-- Vue complète d'un contrat
SELECT * FROM dbo.vw_Extraction_Complete WHERE reference_contrat = 'ASV-2026-00150001';

-- Contrats actifs avec score OCR < 85 %
SELECT d.nom_fichier, d.score_confiance, c.reference_contrat, c.statut_contrat
FROM dbo.Documents_Fichiers d
JOIN dbo.Contrats_Assurance c ON c.id_document = d.id_document
WHERE d.score_confiance < 85 AND c.statut_contrat = 'Actif'
ORDER BY d.score_confiance ASC;

-- Voyageurs sans e-mail valide
SELECT v.nom_complet, v.email, c.reference_contrat
FROM dbo.Voyageurs_Beneficiaires v
JOIN dbo.Contrats_Assurance c ON c.id_contrat = v.id_contrat
WHERE v.email IS NULL OR v.email = '' OR v.email LIKE '%@@%';

-- Suivi des exécutions ETL (DWH)
SELECT batch_id, nom_pipeline, statut, lignes_lues, lignes_inserees, lignes_rejetees, duree_secondes
FROM ASSUREVER_DWH.audit.ETL_Execution
ORDER BY date_debut DESC;
```

---

## Structure du projet

```
files/
├── ocr_extractor_model.py          # Moteur OCR & parseur sémantique
├── export_to_sqlserver.py          # Export OLTP → SQL Server
├── server.py                       # Serveur HTTP + API REST
├── suivre_scores.py                # Monitoring OCR en terminal
├── Extraction_Assurever_MyBakup.xlsx  # Sortie Excel générée
├── requetes_ssms_exemples.sql      # Exemples de requêtes SSMS
│
├── document/                       # Corpus de documents (DOCX + PDF)
│
├── assurance-ocr-web/              # Application Angular 21
│   └── src/app/
│       ├── app.ts                  # Composant principal (Signals)
│       ├── app.html                # Template
│       ├── app.css                 # Styles
│       └── data/documents.data.ts  # Données embarquées (11 cas de test)
│
├── ASSUREVER_ETL/                  # Pipeline ETL Python
│   ├── main.py                     # Orchestrateur (5 stages)
│   ├── config/                     # Settings + connexions DB
│   ├── extraction/                 # Extracteurs par entité
│   ├── loading/                    # Bronze / Silver / Gold
│   ├── transformations/            # Nettoyage par entité
│   ├── quality/                    # Validation, doublons, anomalies
│   ├── profiling/                  # Profiling source
│   ├── reports/                    # Rapport qualité Excel
│   ├── audit/                      # ETLAuditManager
│   ├── warehouse/                  # Scripts SQL de création DWH
│   ├── tests/                      # pytest
│   └── .env.example                # Modèle de configuration
│
├── LANCER_TOUT_LE_PROJET.bat       # Lanceur principal
├── LANCER_SERVEUR_WEB.bat
├── lancer_extraction.bat
├── lancer_export_sqlserver.bat
├── lancer_interface_web.bat
└── suivre_scores.bat
```

---

*Projet ASSUREVER × MyBakup — Traitement intelligent des contrats d'assurance voyage*
