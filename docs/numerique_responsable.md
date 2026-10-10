# Numerique Responsable - Insurance Guarantee Parser

## Grille d'auto-evaluation (ESIEE IT)

### Partie 1 - Auto-positionnement NR

| Dimension | Statut | Commentaires / Preuves | Pistes d'amelioration |
|---|---|---|---|
| Sobriete numerique | Partiel | Mode regles par defaut, LLM optionnel | Mode offline complet |
| Accessibilite | Partiel | Interface claire, contrastes WCAG | Ajouter navigation clavier |
| Ethique (transparence) | **Pleinement** | Score de confiance, pas de decision auto | - |
| Securite | **Pleinement** | .env, RGPD, journalisation | Ajouter auth API |
| Durabilite | **Pleinement** | Documentation complete, code modulaire | - |
| Eco-conception | Partiel | OCR local, pas de calcul inutile | Cache des extractions |
| Inclusion numerique | Partiel | FR, extensible multilingue | Ajouter EN, ES |
| Souverainete tech. | Non pris en compte | Dependance OpenAI | Migrer vers Ollama |
| Cycle de vie equip. | **Pleinement** | Pas de materiel dedie | - |
| Ethique algorithmique | **Pleinement** | Regles explicables, pas de ML opaque | - |

### Partie 2 - Evaluation des impacts

| Critere | Faible | Modere | Fort | Commentaire |
|---|---|---|---|---|
| Consommation energetique | | X | | LLM optionnel, sinon calcul local |
| Emissions GES | X | | | Projet dematerialise |
| Dechets electroniques | X | | | Pas de materiel neuf |
| Accessibilite | | X | | Interface claire, contrastes |
| Inclusion numerique | | X | | FR seulement pour le MVP |
| Surcharge informationnelle | X | | | Interface structuree |
| Modification comportements | X | | | Usage ponctuel (extraction) |
| Vie privee / donnees | X | | | Donnees synthetiques par defaut |
| Biais algorithmiques | X | | | Regles explicites |
| Pouvoir des plateformes | | X | | Dependance OpenAI |
| Transformation des metiers | X | | | Assistance, pas remplacement |
| Modele economique | X | | | Usage interne MyBakup |
| Inegalites d'acces | X | | | Outil B2B, pas grand public |

## Actions concretes prises

### 1. Sobriete

- **Mode regles par defaut** : pas d'appel LLM si non necessaire
- **OCR local** : Tesseract installe localement, aucune emission reseau
- **Pas de calcul inutile** : extraction a la demande, pas de pipeline continue

### 2. Securite et vie privee

- **Donnees synthetiques par defaut** : RGPD respecte
- **Aucun secret dans le code** : .env + pydantic-settings
- **Aucune decision juridique automatique** : validation humaine obligatoire
- **Journalisation complete** : tracabilite des extractions

### 3. Ethique

- **Score de confiance** : l'utilisateur sait ce qui est fiable
- **Transparence algorithmique** : regles explicites, pas de boite noire
- **Garde-fou juridique** : tarif indicatif uniquement

### 4. Durabilite

- **Documentation complete** : README, architecture, securite
- **Tests automatises** : 17 tests, coverage 57%
- **Code modulaire** : pret pour reprise M2

## Limites et perspectives

### Points faibles identifies

1. **Dependance OpenAI** : alternative Ollama prevue
2. **Monolingue FR** : extension EN/ES planifiee
3. **Pas d'authentification API** : a ajouter avant prod

### Actions correctives proposees

1. Implementer Ollama pour LLM local (RGPD + souverainete)
2. Ajouter authentification OAuth2/JWT sur l'API
3. Cache des extractions pour eviter les appels repetes
4. Multilingue : ajouter EN, ES, DE
5. Accessibilite : respecter RGAA 4.1
