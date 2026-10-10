# Insurance Guarantee Parser - MyBakup

Projet P1 - Extraction automatique de garanties d'assurance voyage.

## Contexte

MyBakup doit industrialiser la lecture de contrats d'assurance heterogenes (PDF natifs et scannes). Ce prototype extrait les champs cles, structure les donnees et signale les incertitudes pour validation humaine.

**Garde-fou** : aucune decision juridique automatique.

## Chiffres cles

- **17 tests** pytest, 100% de reussite
- **57% de coverage** sur le coeur metier
- **100% de precision** sur les 5 champs cles (assureur, type, zone, dates)
- **13 champs** extraits (7 assures + 6 contrat)
- **Detection multi-garanties** avec plafonds et franchises

## Fonctionnalites

- Import de PDF (natifs et scannes)
- OCR automatique (Tesseract) si necessaire
- Extraction structuree via LLM (OpenAI) + regles
- Score de confiance par champ (0 a 1)
- Interface de validation humaine (Streamlit)
- Calcul d'un tarif indicatif voyageur
- API REST (FastAPI)
- Journalisation des extractions

## Architecture

   PDF -> Ingestion -> OCR (si besoin) -> Extraction (LLM + regles)
       -> Scoring -> JSON structure -> API / UI
       -> Moteur tarifaire -> Reste a charge estime

Voir docs/architecture.md pour le detail.

## Installation

### Prerequis

- Python 3.11 ou 3.12
- Tesseract OCR : https://github.com/UB-Mannheim/tesseract/wiki
  (cocher French + English lors de l'installation)

### Etapes

1. Cloner le depot :
   git clone <URL>
   cd insurance-guarantee-parser

2. Creer le venv :
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1

3. Installer les dependances :
   pip install -r requirements.txt
   pip install -e .

4. Configurer l'environnement :
   copy .env.example .env
   (editer .env pour ajouter OPENAI_API_KEY si besoin)

5. Generer les PDFs de test :
   python scripts/generate_synthetic_pdfs.py

## Utilisation

### Lancer l'API

   uvicorn src.api.main:app --reload --port 8000

Ouvrir http://localhost:8000/docs pour la doc interactive.

### Lancer l'UI

   streamlit run src/ui/app.py

Ouvrir http://localhost:8501

### Tests

   pytest -v
   pytest --cov=src --cov-report=html
   python scripts/run_evaluation_pipeline.py

## Structure du projet

   insurance-guarantee-parser/
   |- data/
   |  |- raw/           PDFs importes
   |  |- processed/     JSON extraits
   |  |- synthetic/     PDFs synthetiques (RGPD)
   |  \\- test_set/      Jeu de tests annote
   |- src/
   |  |- config.py
   |  |- ingestion/     PDF + OCR
   |  |- extraction/    LLM + regles
   |  |- schema/        Pydantic
   |  |- confidence/    Scoring
   |  |- pricing/       Tarif indicatif
   |  |- api/           FastAPI
   |  \\- ui/            Streamlit
   |- tests/
   |- scripts/
   |- docs/
   |- requirements.txt
   |- pyproject.toml
   \\- .env.example

## Securite et RGPD

- Donnees synthetiques par defaut
- Aucun secret dans le code (.env)
- Aucune decision juridique automatique
- Journalisation des extractions et validations

Voir docs/security.md.

## Limites connues

- Extraction LLM dependante d'une cle API OpenAI
- OCR performant uniquement sur scans de bonne qualite
- Pas d'integration production
- Tarif indicatif, non contractuel

## Backlog restant

- Support Ollama (LLM local, RGPD friendly)
- Multilingue etendu (espagnol, allemand)
- Base de donnees PostgreSQL pour la persistance
- Authentification sur l'API
- Tests de charge
- Integration avec MyBakup Case Management

## Public cible

Cette application est un **outil interne B2B MyBakup**, destine aux **operateurs** qui traitent les contrats d'assurance des partenaires.

### Utilisateurs

- **Operateur MyBakup** (primaire) : importe les PDFs, verifie les extractions, valide ou corrige les champs incertains
- **Manager / QA** (secondaire) : consulte les KPIs, mesure la precision, ajuste les seuils
- **Voyageur** (indirect) : beneficie en aval des donnees structurees et du tarif indicatif via le parcours MyBakup

### Hors perimetre

- Interface client final voyageur
- Authentification utilisateur
- Integration production MyBakup

## Auteurs

Projet M1 IA + Data - ESIEE IT 2026-2027
Commanditaire : MyBakup (Julien & Valerie)

## Licence

Usage academique - ESIEE IT
