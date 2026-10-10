import pytest
from pathlib import Path


@pytest.fixture
def sample_text():
    return '''
Assureur : AXA Assurances Voyage
Type de contrat : Voyage international multirisque
Zone geographique : Monde entier
Date de debut : 01/01/2026
Date de fin : 31/12/2026
Nom de famille : DUPONT
Prenom : Jean
N° assuré : AXA-2026-0042
Email : jean.dupont@email.com
Telephone : +33 6 12 34 56 78

GARANTIES

1. Frais medicaux et hospitalisation
- Plafond : 100 000 EUR
- Franchise : 0 EUR

2. Rapatriement sanitaire
- Plafond : 50 000 EUR
- Franchise : 0 EUR

Bagages : 1 500 EUR
'''


@pytest.fixture
def sample_garanties():
    return [
        {
            'nom': 'Frais medicaux',
            'plafond': {'valeur': 100000, 'devise': 'EUR'},
            'franchise': {'valeur': 0, 'devise': 'EUR'},
        },
        {
            'nom': 'Rapatriement sanitaire',
            'plafond': {'valeur': 50000, 'devise': 'EUR'},
            'franchise': {'valeur': 0, 'devise': 'EUR'},
        },
    ]