"""
Calcule un RESTE A CHARGE ESTIME (indicatif, non contractuel).
Inputs : garanties extraites + scenario voyageur (frais estimes).
"""
from __future__ import annotations


DEFAULT_SCENARIO = {
    'frais_medicaux': 1500.0,
    'rapatriement': 0.0,
    'bagages': 0.0,
}


def _val(g, key):
    v = g.get(key) or {}
    return v.get('valeur') if isinstance(v, dict) else v


def _match(nom, mots):
    nom = (nom or '').lower()
    return any(m in nom for m in mots)


def compute_indicative_cost(garanties, scenario=None):
    scenario = scenario or DEFAULT_SCENARIO
    breakdown = []
    total_couvert = 0.0

    for g in garanties:
        nom = g.get('nom', '')
        plafond = _val(g, 'plafond') or 0.0
        franchise = _val(g, 'franchise') or 0.0

        montant = 0.0
        if _match(nom, ['medic', 'medical', 'sante', 'soin']):
            montant = min(scenario.get('frais_medicaux', 0.0), plafond)
        elif _match(nom, ['rapatri', 'assistance']):
            montant = min(scenario.get('rapatriement', 0.0), plafond)
        elif _match(nom, ['bagage', 'bagages']):
            montant = min(scenario.get('bagages', 0.0), plafond)

        rembourse = max(0.0, montant - franchise)
        total_couvert += rembourse

        breakdown.append({
            'garantie': nom,
            'plafond': plafond,
            'franchise': franchise,
            'montant_scenario': montant,
            'rembourse_estime': round(rembourse, 2),
        })

    frais_total = sum(scenario.values())
    reste = max(0.0, frais_total - total_couvert)

    return {
        'frais_estimes_total': round(frais_total, 2),
        'couvert_estime': round(total_couvert, 2),
        'reste_a_charge_estime': round(reste, 2),
        'devise': 'EUR',
        'detail': breakdown,
        'mention_legale': 'Estimation indicative, non contractuelle.',
    }