from src.pricing.indicative_pricing import compute_indicative_cost


def test_reste_a_charge_simple(sample_garanties):
    r = compute_indicative_cost(
        sample_garanties,
        {'frais_medicaux': 1500, 'rapatriement': 0, 'bagages': 0},
    )
    assert r['frais_estimes_total'] == 1500.0
    assert r['couvert_estime'] == 1500.0
    assert r['reste_a_charge_estime'] == 0.0
    assert 'non contractuelle' in r['mention_legale']


def test_plafond_depasse():
    garanties = [
        {
            'nom': 'Frais medicaux',
            'plafond': {'valeur': 1000, 'devise': 'EUR'},
            'franchise': {'valeur': 0, 'devise': 'EUR'},
        },
    ]
    r = compute_indicative_cost(
        garanties,
        {'frais_medicaux': 5000, 'rapatriement': 0, 'bagages': 0},
    )
    assert r['couvert_estime'] == 1000.0
    assert r['reste_a_charge_estime'] == 4000.0


def test_franchise_deduite():
    garanties = [
        {
            'nom': 'Bagages',
            'plafond': {'valeur': 1500, 'devise': 'EUR'},
            'franchise': {'valeur': 50, 'devise': 'EUR'},
        },
    ]
    r = compute_indicative_cost(
        garanties,
        {'frais_medicaux': 0, 'rapatriement': 0, 'bagages': 500},
    )
    assert r['couvert_estime'] == 450.0
    assert r['reste_a_charge_estime'] == 50.0


def test_aucune_garantie():
    r = compute_indicative_cost([], {'frais_medicaux': 1000, 'rapatriement': 0, 'bagages': 0})
    assert r['couvert_estime'] == 0.0
    assert r['reste_a_charge_estime'] == 1000.0