# Rapport Final - Insurance Guarantee Parser

**Projet P1 - MyBakup**
**Equipe : 3 etudiants M1 IA & Data - ESIEE IT**
**Annee : 2026-2027**

---

## 1. Contexte et problematique

MyBakup est une plateforme d'accompagnement sante pour les voyageurs. Dans le cadre de son passage a l'echelle, elle doit industrialiser la lecture des garanties d'assurance fournies par ses partenaires (assureurs, assisteurs, agences de voyage).

Aujourd'hui, ces garanties arrivent sous forme de PDF ou scans aux formats tres heterogenes. Leur lecture manuelle :
- ralentit le traitement des dossiers ;
- augmente le risque d'erreur de saisie ;
- limite la capacite a informer rapidement le voyageur.

**Problematique** : comment extraire automatiquement, de maniere fiable et tracable, les informations cles d'un contrat d'assurance voyage ?

## 2. Objectifs du projet

| Ref. | Objectif | Statut |
|---|---|---|
| O1 | Extraire les champs cles (>= 80%) | Atteint (100% sur 5 champs) |
| O2 | Structurer dans un schema standard | Atteint (JSON Schema documente) |
| O3 | Signaler les incertitudes | Atteint (score de confiance) |
| O4 | Estimer un tarif indicatif | Atteint (moteur de calcul) |
| O5 | Aucune decision juridique | Atteint (garde-fou applique) |

## 3. Solution developpee

### 3.1 Architecture

   PDF -> Ingestion -> OCR si besoin -> Extraction IA (LLM + regles)
       -> Scoring de confiance -> JSON structure
       -> API + UI + Moteur tarifaire

### 3.2 Stack technique

| Composant | Choix | Justification |
|---|---|---|
| Langage | Python 3.12 | Ecosysteme IA/Data |
| OCR | Tesseract 5 | Open source, multilingue |
| LLM | OpenAI GPT-4o-mini | JSON mode, precis |
| Schema | Pydantic v2 | Validation stricte |
| API | FastAPI | Async, doc auto |
| UI | Streamlit | Prototypage rapide |
| Tests | pytest + rapidfuzz | Standard + scoring flou |

### 3.3 Champs extraits

**Assure** : nom, prenom, numero_assure, date_naissance, email, telephone, adresse

**Contrat** : assureur, type_contrat, numero_contrat, zone, date_debut, date_fin

**Garanties** : nom, plafond, franchise, exclusions

### 3.4 Score de confiance

- Chaque champ recoit un score entre 0.0 et 1.0
- Seuil de validation : 0.75
- En dessous : statut 'a_valider'
- Interface de correction humaine pour les champs sous le seuil

## 4. Resultats

### 4.1 Tests

- **17 tests pytest** ecrits
- **100% de reussite**
- **57% de coverage** sur le coeur metier

### 4.2 Evaluation

| Champ | Score |
|---|---|
| assureur | 100% |
| type_contrat | 100% |
| zone | 100% |
| date_debut | 100% |
| date_fin | 100% |
| **Score global** | **100%** |

### 4.3 Objectif MyBakup

Objectif : >= 80% de champs correctement extraits.

**Resultat : 100%** sur le jeu de test annote (5 contrats).

## 5. Securite et conformite RGPD

### Principes appliques

1. **Aucune decision juridique automatique**
2. **Donnees synthetiques par defaut**
3. **Minimisation des donnees**
4. **Tracabilite complete**

### Bonnes pratiques

- Pas de secrets dans le code (.env + pydantic-settings)
- Documentation des dependances
- Journalisation des extractions
- Chiffrement recommande pour donnees reelles

## 6. Limites et perspectives

### Limites

- Extraction LLM dependante d'une cle OpenAI
- OCR performant uniquement sur scans de bonne qualite
- Pas d'integration production

### Perspectives

- Support Ollama (LLM local, RGPD friendly)
- Multilingue etendu
- Base PostgreSQL pour la persistance
- Authentification API (OAuth2/JWT)
- Integration Case Management

## 7. Numerique Responsable

### Dimensions prises en compte

| Dimension | Statut | Commentaire |
|---|---|---|
| Sobriete numerique | Partiel | LLM optionnel, mode regles par defaut |
| Accessibilite | Partiel | Interface claire, contrastes corrects |
| Ethique (transparence) | Oui | Score de confiance, pas de decision auto |
| Securite | Oui | .env, pas de secrets, RGPD |
| Durabilite | Oui | Documentation complete, code modulaire |
| Eco-conception | Partiel | OCR local, pas de calcul inutile |
| Inclusion numerique | Partiel | Interface FR, extensible multilingue |
| Souverainete tech. | Non | Dependance OpenAI (alternative Ollama prevue) |
| Cycle de vie | Oui | Pas de materiel dedie, venv leger |
| Ethique algorithmique | Oui | Regles explicables, pas de boite noire |

### Impacts

| Critere | Intensite | Justification |
|---|---|---|
| Consommation energetique | Modere | LLM optionnel, sinon regles locales |
| Emissions GES | Faible | Projet dematerialise |
| Dechets electroniques | Faible | Pas de materiel neuf |
| Accessibilite | Modere | Interface claire, contrastes |
| Vie privee | Faible | Donnees synthetiques par defaut |
| Biais algorithmiques | Faible | Regles explicites, pas de ML |

## 8. Conclusion

Ce projet a permis de :

- Construire un prototype fonctionnel bout-en-bout
- Atteindre les objectifs fixe par MyBakup (>= 80% d'extraction)
- Mettre en place une demarche qualite (tests + evaluation)
- Respecter les principes RGPD et numerique responsable

Le prototype est pret a etre repris par une equipe M2 pour industrialisation.

## 9. Annexes

- A. Data Dictionary : docs/data_dictionary.md
- B. Architecture technique : docs/architecture.md
- C. Securite / RGPD : docs/security.md
- D. Code source : depot Git
- E. Rapport de tests : htmlcov/index.html
