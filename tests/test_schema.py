from src.schema.contract import AssuranceContract, FieldValue, Garantie, Assure


def test_schema_creation():
    c = AssuranceContract(
        assureur=FieldValue(valeur='AXA', confiance=0.9, statut='extrait'),
        type_contrat=FieldValue(valeur='Voyage'),
        zone=FieldValue(valeur='Europe'),
    )
    assert c.assureur.valeur == 'AXA'
    assert c.assureur.confiance == 0.9


def test_confidence_bounds():
    f = FieldValue(valeur='test', confiance=0.5)
    assert 0.0 <= f.confiance <= 1.0


def test_assure_defaults():
    a = Assure()
    assert a.nom.valeur is None
    assert a.nom.statut == 'absent'
    assert a.nom.confiance == 0.0


def test_garantie_with_plafond():
    g = Garantie(
        nom='Frais medicaux',
        plafond=FieldValue(valeur=100000, devise='EUR', confiance=0.9),
        franchise=FieldValue(valeur=0, devise='EUR', confiance=0.85),
        exclusions=['Sports extremes'],
    )
    assert g.nom == 'Frais medicaux'
    assert g.plafond.valeur == 100000
    assert g.plafond.devise == 'EUR'
    assert len(g.exclusions) == 1


def test_contract_json_roundtrip():
    c = AssuranceContract(
        assureur=FieldValue(valeur='AXA', confiance=0.9),
        type_contrat=FieldValue(valeur='Voyage'),
        zone=FieldValue(valeur='Monde'),
    )
    json_str = c.model_dump_json()
    c2 = AssuranceContract.model_validate_json(json_str)
    assert c2.assureur.valeur == 'AXA'