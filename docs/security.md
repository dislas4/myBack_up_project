# Securite et conformite RGPD

## Principes

1. Aucune decision juridique automatique
   Le systeme extrait et structure les clauses. Il ne declare jamais qu'un voyageur est couvert ou non. Toute incertitude est signalee a un operateur humain.

2. Donnees synthetiques par defaut
   Les PDFs utilises pour les tests sont generes par scripts/generate_synthetic_pdfs.py. Aucune donnee personnelle reelle n'est utilisee sans cadre autorise.

3. Minimisation des donnees
   Seuls les champs strictement necessaires sont extraits et stockes.

4. Tracabilite
   Chaque import, extraction et validation humaine est journalise.

## Bonnes pratiques appliquees

| Regle | Implementation |
|---|---|
| Pas de secrets dans le code | .env + pydantic-settings |
| Acces individualises | A definir lors de l'industrialisation |
| Chiffrement des donnees reelles | Recommande : chiffrer data/raw/ |
| Duree de conservation limitee | A definir avec MyBakup |
| Production interdite par defaut | Pas de deploiement automatique |
| Documentation des dependances | requirements.txt + pyproject.toml |

## Flux des donnees

Utilisateur -> Upload -> Stockage temporaire -> Extraction -> JSON structure

Aucun envoi de donnees a des tiers en dehors de :
- L'API OpenAI SI use_llm=True et cle configuree
- L'OCR Tesseract (local, aucune emission reseau)

## Risques identifies

| Risque | Impact | Mitigation |
|---|---|---|
| Fuite de donnees | RGPD | Donnees synthetiques, chiffrement |
| Hallucination LLM | Faux positifs | Prompts contraints, scoring, validation |
| Confusion juridique | Risque legal | Tarif indicatif + mention explicite |
| OCR de mauvaise qualite | Champs errones | Preprocessing, seuil de confiance |

## Recommandations pour MyBakup

1. Signer un DPA avec OpenAI si utilisation en production
2. Deployer Ollama (LLM local) pour les donnees sensibles
3. Mettre en place une politique de retention (ex: 30 jours)
4. Ajouter une authentification sur l'API (OAuth2/JWT)
5. Loguer dans un SIEM pour audit
6. Chiffrer au repos avec cryptography.fernet
