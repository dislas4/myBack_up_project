# Data Dictionary - Insurance Guarantee Parser

## 1. Structure du contrat

`json
{
  "document_id": "uuid",
  "assure": {
    "nom": {"valeur": "DUPONT", "confiance": 0.9, "statut": "extrait"},
    "prenom": {"valeur": "Jean", "confiance": 0.9, "statut": "extrait"},
    "numero_assure": {"valeur": "AXA-2026-0042", "confiance": 0.85},
    "date_naissance": {"valeur": "15/03/1985", "confiance": 0.8},
    "email": {"valeur": "jean@email.com", "confiance": 0.9},
    "telephone": {"valeur": "+33 6 12 34 56 78", "confiance": 0.8},
    "adresse": {"valeur": "12 rue de la Paix, 75002 Paris", "confiance": 0.7}
  },
  "assureur": {"valeur": "AXA Assurances Voyage", "confiance": 0.94},
  "type_contrat": {"valeur": "Voyage international", "confiance": 0.88},
  "numero_contrat": {"valeur": "MBK-2026-0042", "confiance": 0.85},
  "date_debut": {"valeur": "01/01/2026", "confiance": 0.92},
  "date_fin": {"valeur": "31/12/2026", "confiance": 0.92},
  "zone": {"valeur": "Monde entier", "confiance": 0.80},
  "garanties": [
    {
      "nom": "Frais medicaux",
      "plafond": {"valeur": 100000, "devise": "EUR", "confiance": 0.90},
      "franchise": {"valeur": 0, "devise": "EUR", "confiance": 0.85},
      "exclusions": ["Sports extremes"],
      "statut": "extrait"
    }
  ],
  "procedures": {
    "autorisation_prealable": true,
    "reseau_soins": "AXA Assistance",
    "tiers_payant": true
  },
  "statut_global": "a_valider"
}
`",
    ",
    

### Assure

| Champ | Type | Obligatoire | Description | Exemple |
|---|---|---|---|---|
| nom | string | **Oui** | Nom de famille | DUPONT |
| prenom | string | **Oui** | Prenom | Jean |
| numero_assure | string | **Oui** | Numero de police | AXA-2026-0042 |
| date_naissance | date | Non | Format ISO ou FR | 15/03/1985 |
| email | string | Non | Adresse email | jean@email.com |
| telephone | string | Non | Format international | +33 6 12 34 56 78 |
| adresse | string | Non | Adresse postale | 12 rue de la Paix |

### Contrat

| Champ | Type | Obligatoire | Description | Exemple |
|---|---|---|---|---|
| assureur | string | **Oui** | Nom assureur/assisteur | AXA Assurances Voyage |
| type_contrat | string | **Oui** | Type de contrat | Voyage international |
| numero_contrat | string | Non | Numero de police | MBK-2026-0042 |
| zone | string | Non | Zone geographique | Monde entier |
| date_debut | date | **Oui** | Date d'effet | 01/01/2026 |
| date_fin | date | **Oui** | Date d'echeance | 31/12/2026 |

### Garanties

| Champ | Type | Description |
|---|---|---|
| nom | string | Nom de la garantie |
| plafond.valeur | float | Montant maximal |
| plafond.devise | string | EUR, USD... |
| franchise.valeur | float | Reste a charge |
| franchise.devise | string | EUR, USD... |
| exclusions | list[string] | Situations non couvertes |

## 3. Statuts

| Statut | Signification |
|---|---|
| extrait | Valeur trouvee et fiable (confiance >= 0.75) |
| a_valider | Valeur trouvee mais incertaine (confiance < 0.75) |
| ambigu | Plusieurs valeurs possibles |
| absent | Information non trouvee |

## 4. Scores de confiance

- Plage : 0.0 (absent) a 1.0 (fiable)
- Seuil de validation : **0.75**
- En dessous du seuil : statut = 'a_valider'
- Interface de correction humaine obligatoire

## 5. Regle de garde

**Le systeme ne prend AUCUNE decision juridique sur la couverture.** Il extrait et structure les clauses, puis signale les zones d'incertitude a un operateur humain.
