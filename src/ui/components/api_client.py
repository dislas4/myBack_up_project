import requests
from pathlib import Path


API = 'http://localhost:8000'


def health():
    r = requests.get(f'{API}/health', timeout=5)
    r.raise_for_status()
    return r.json()


def upload(pdf_bytes, filename):
    r = requests.post(
        f'{API}/upload/',
        files={'file': (filename, pdf_bytes, 'application/pdf')},
        timeout=60,
    )
    r.raise_for_status()
    return r.json()


def extract(document_id, use_llm=False):
    r = requests.post(
        f'{API}/extract/',
        json={'document_id': document_id, 'use_llm': use_llm},
        timeout=180,
    )
    r.raise_for_status()
    return r.json()


def price(garanties, scenario):
    r = requests.post(
        f'{API}/pricing/',
        json={'garanties': garanties, 'scenario': scenario},
        timeout=30,
    )
    r.raise_for_status()
    return r.json()