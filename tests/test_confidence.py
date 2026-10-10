from src.confidence.scorer import score_field, apply_confidence, _auto_statut


def test_score_field_empty():
    assert score_field(None, 'text') == 0.0
    assert score_field('', 'text') == 0.0
    assert score_field([], 'text') == 0.0


def test_score_field_present_in_source():
    s = score_field('AXA', 'Assureur : AXA', base=0.7)
    assert s > 0.7


def test_score_field_short_value():
    s = score_field('a', 'text', base=0.7)
    assert s < 0.7


def test_auto_statut():
    assert _auto_statut(None, 0.0) == 'absent'
    assert _auto_statut('AXA', 0.9) == 'extrait'
    assert _auto_statut('AXA', 0.5) == 'a_valider'


def test_apply_confidence_updates_statut():
    data = {
        'assureur': {'valeur': 'AXA', 'confiance': 0.4},
        'zone': {'valeur': None, 'confiance': 0.0},
    }
    result = apply_confidence(data, 'Assureur : AXA')
    assert result['assureur']['statut'] == 'extrait'
    assert result['zone']['statut'] == 'absent'