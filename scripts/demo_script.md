# Script de Demo - Soutenance

**Duree : 5 minutes**

## Preparation (avant la soutenance)

1. Lancer l'API : uvicorn src.api.main:app --reload --port 8000
2. Lancer l'UI : streamlit run src/ui/app.py
3. Ouvrir http://localhost:8501 dans le navigateur
4. Ouvrir http://localhost:8000/docs dans un autre onglet

## Scene 1 - Introduction (30s)

> "Bonjour. Nous sommes l'equipe P1 Insurance Guarantee Parser."
>
> "MyBakup recoit chaque jour des contrats d'assurance voyage aux formats heterogenes. Aujourd'hui, ses operateurs les lisent manuellement, ce qui prend du temps et genere des erreurs."
>
> "Notre solution automatise cette extraction avec un score de confiance et une validation humaine."

## Scene 2 - Page d'accueil (30s)

Montrer la page d'accueil

> "Voici notre interface. Les 4 KPIs affichent : le modele LLM, le seuil de validation, les langues OCR et la taille max."
>
> "Le workflow en 4 etapes : Import, Extraction, Validation, Tarification."
>
> "En bas, la mention legale : aucune decision juridique automatique."

## Scene 3 - Import (1 min)

Cliquer sur "Importer un PDF"

> "Jean, operateur MyBakup, recoit un contrat PDF. Il le glisse dans la zone d'upload."

Selectionner contrat_realiste.pdf

> "Il a le choix entre le mode Regles (regex, rapide) ou le mode LLM (plus intelligent)."

Cliquer "Envoyer le document"

> "Le document est envoye, un UUID est genere, et le PDF est stocke temporairement."

## Scene 4 - Extraction (1 min 30)

Cliquer "Passer a l extraction"

Cliquer "Demarrer l extraction"

> "L'extraction se lance. En quelques secondes, le systeme detecte :"
>
> "- L'assure : nom, prenom, numero"
> "- Le contrat : assureur, type, zone, dates"
> "- Les garanties avec plafonds et franchises"

Montrer les champs avec les badges colores

> "Chaque champ a un score de confiance : vert fiable, bleu OK, orange a valider."
>
> "Les champs obligatoires sont marques d'une etoile rouge."

Corriger un champ manuellement

> "Jean corrige une valeur, clique Enregistrer. La modification est journalisee."

## Scene 5 - Tarification (1 min)

Cliquer "Calculer le tarif"

> "A partir des garanties, on calcule un reste a charge estime."

Remplir le scenario : frais medicaux 1500 EUR

Cliquer "Calculer"

> "Resultat : 3 KPIs - frais estimes, couvert estime, reste a charge."
>
> "La mention legale : Estimation indicative, non contractuelle."

## Scene 6 - API (30s)

Basculer sur http://localhost:8000/docs

> "Le tout est expose via une API REST documentee automatiquement par FastAPI."
>
> "4 endpoints : /health, /upload, /extract, /pricing."
>
> "Pret pour integration avec Case Management MyBakup."

## Scene 7 - Chiffres et conclusion (30s)

> "Pour conclure :"
>
> "- 17 tests pytest, 100% de reussite"
> "- 100% de precision sur les 5 champs cles"
> "- RGPD respecte : donnees synthetiques par defaut"
> "- Aucune decision juridique automatique"
>
> "Le prototype est pret pour une reprise en M2."
>
> "Merci de votre attention."

## Questions probables et reponses

Q: Comment gerez-vous les PDF scannes ?
R: OCR Tesseract automatique si le PDF ne contient pas de texte.

Q: Que se passe-t-il si le LLM hallucine ?
R: Prompts contraints + scoring + validation humaine obligatoire sous 0.75.

Q: Quelle est la precision reelle ?
R: 100% sur 5 champs cles, 5 contrats annote. On vise 80% minimum (objectif MyBakup).

Q: Et si on n'a pas de cle OpenAI ?
R: Le mode Regles fonctionne sans LLM, avec une precision moindre. Une alternative Ollama est prevue.

Q: Comment assurez-vous la conformite RGPD ?
R: Donnees synthetiques par defaut, .env pour secrets, journalisation, aucune decision juridique.