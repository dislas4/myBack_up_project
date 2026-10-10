# Architecture - Insurance Guarantee Parser

## Vue d'ensemble

   [PDF natif ou scanne]
              |
              v
   [Ingestion - pypdf ou Tesseract]
              |
              v
   [Texte brut - source native ou ocr]
              |
              v
   [Extraction hybride - LLM OpenAI + regles]
              |
              v
   [JSON structure - Pydantic]
              |
              v
   [Score de confiance - seuil 0.75]
              |
              +------+------+
              |      |      |
              v      v      v
          [API]  [UI]   [Moteur tarif]

## Stack technique

| Couche | Composant | Justification |
|---|---|---|
| Langage | Python 3.12 | Ecosysteme IA/Data |
| OCR | Tesseract 5 | Open source, multilingue |
| LLM | OpenAI GPT-4o-mini | JSON mode, precis |
| Schema | Pydantic v2 | Validation stricte |
| API | FastAPI | Async, doc auto |
| UI | Streamlit | Prototypage rapide |
| Tests | pytest + rapidfuzz | Standard + scoring flou |
| Versionning | Git + GitHub | Standard industriel |

## Flux d'extraction

1. Upload : POST /upload/ recoit le PDF, genere un UUID, stocke dans data/raw/
2. Detection : has_native_text() verifie si le PDF contient du texte
3. OCR conditionnel : si pas de texte, PDF -> images -> Tesseract
4. Extraction LLM : prompt contraint, JSON strict, temperature 0
5. Fallback regles : si LLM indisponible, regex sur assureur/type/zone
6. Scoring : comparaison valeur/source, ajustement confiance, statut auto
7. Persistance : JSON ecrit dans data/processed/
8. Reponse : JSON complet retourne a l'UI

## Securite by design

- Pas de secrets dans le code : .env + pydantic-settings
- Minimisation des donnees : uniquement le necessaire
- Aucune decision juridique : le systeme propose, l'humain valide
- Journalisation : chaque extraction et validation est tracee
- Donnees synthetiques par defaut

## Extensions prevues

- Support Ollama (LLM local)
- PostgreSQL pour la persistance
- Auth API : OAuth2 + JWT
- Microservice OCR dedie
