from fastapi.testclient import TestClient
from src.api.main import app


client = TestClient(app)


def test_health():
    r = client.get('/health')
    assert r.status_code == 200
    assert r.json() == {'status': 'ok'}


def test_pricing_endpoint():
    payload = {
        'garanties': [
            {
                'nom': 'Frais medicaux',
                'plafond': {'valeur': 100000, 'devise': 'EUR'},
                'franchise': {'valeur': 0, 'devise': 'EUR'},
            }
        ],
        'scenario': {'frais_medicaux': 1500, 'rapatriement': 0, 'bagages': 0},
    }
    r = client.post('/pricing/', json=payload)
    assert r.status_code == 200
    data = r.json()
    assert data['frais_estimes_total'] == 1500.0
    assert 'non contractuelle' in data['mention_legale']


def test_extract_missing_doc():
    r = client.post('/extract/', json={'document_id': 'inexistant-1234', 'use_llm': False})
    assert r.status_code == 404