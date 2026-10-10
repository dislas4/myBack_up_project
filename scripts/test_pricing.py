from src.pricing.indicative_pricing import compute_indicative_cost
import json

garanties = [
    {
        'nom': 'Frais medicaux',
        'plafond': {'valeur': 100000, 'devise': 'EUR'},
        'franchise': {'valeur': 50, 'devise': 'EUR'},
    },
    {
        'nom': 'Rapatriement sanitaire',
        'plafond': {'valeur': 50000, 'devise': 'EUR'},
        'franchise': {'valeur': 0, 'devise': 'EUR'},
    },
]

result = compute_indicative_cost(garanties, {'frais_medicaux': 1500, 'rapatriement': 0, 'bagages': 0})
print(json.dumps(result, ensure_ascii=False, indent=2))