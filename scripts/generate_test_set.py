"""
Genere un jeu de tests annote :
- 5 PDFs dans data/synthetic/
- 5 JSON de reference dans data/test_set/

Chaque paire (PDF, JSON) sert a evaluer la precision de l'extraction.
"""
from pathlib import Path
import json

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas


PDF_DIR = Path('data/synthetic')
REF_DIR = Path('data/test_set')
PDF_DIR.mkdir(parents=True, exist_ok=True)
REF_DIR.mkdir(parents=True, exist_ok=True)


# ============================================================
# 5 contrats de test avec leurs annotations
# ============================================================
CASES = [
    {
        'pdf_name': 'test_01_axa.pdf',
        'json_name': 'test_01_axa.json',
        'lines': [
            'CONTRAT ASSURANCE VOYAGE',
            '',
            'Assureur : AXA Assurances Voyage',
            'Type de contrat : Voyage international multirisque',
            'Zone geographique : Monde entier',
            'Date de debut : 01/01/2026',
            'Date de fin : 31/12/2026',
            '',
            'Nom de famille : DUPONT',
            'Prenom : Jean',
            'N° assure : AXA-2026-0042',
        ],
        'ref': {
            'assureur': {'valeur': 'AXA Assurances Voyage', 'confiance': 1.0},
            'type_contrat': {'valeur': 'Voyage international multirisque', 'confiance': 1.0},
            'zone': {'valeur': 'Monde entier', 'confiance': 1.0},
            'date_debut': {'valeur': '01/01/2026', 'confiance': 1.0},
            'date_fin': {'valeur': '31/12/2026', 'confiance': 1.0},
            'garanties': [],
        },
    },
    {
        'pdf_name': 'test_02_allianz.pdf',
        'json_name': 'test_02_allianz.json',
        'lines': [
            'CONTRAT D ASSURANCE',
            '',
            'Assureur : Allianz Travel',
            'Type de contrat : Assistance rapatriement',
            'Zone geographique : Europe',
            'Date de debut : 15/03/2026',
            'Date de fin : 15/03/2027',
            '',
            'Nom de famille : MARTIN',
            'Prenom : Sophie',
        ],
        'ref': {
            'assureur': {'valeur': 'Allianz Travel', 'confiance': 1.0},
            'type_contrat': {'valeur': 'Assistance rapatriement', 'confiance': 1.0},
            'zone': {'valeur': 'Europe', 'confiance': 1.0},
            'date_debut': {'valeur': '15/03/2026', 'confiance': 1.0},
            'date_fin': {'valeur': '15/03/2027', 'confiance': 1.0},
            'garanties': [],
        },
    },
    {
        'pdf_name': 'test_03_maif.pdf',
        'json_name': 'test_03_maif.json',
        'lines': [
            'CONTRAT VOYAGE',
            '',
            'Assureur : MAIF',
            'Type de contrat : Multirisque voyage',
            'Zone geographique : Afrique',
            'Date de debut : 01/06/2026',
            'Date de fin : 30/06/2026',
        ],
        'ref': {
            'assureur': {'valeur': 'MAIF', 'confiance': 1.0},
            'type_contrat': {'valeur': 'Multirisque voyage', 'confiance': 1.0},
            'zone': {'valeur': 'Afrique', 'confiance': 1.0},
            'date_debut': {'valeur': '01/06/2026', 'confiance': 1.0},
            'date_fin': {'valeur': '30/06/2026', 'confiance': 1.0},
            'garanties': [],
        },
    },
    {
        'pdf_name': 'test_04_generali.pdf',
        'json_name': 'test_04_generali.json',
        'lines': [
            'ASSURANCE VOYAGE INTERNATIONAL',
            '',
            'Assureur : Generali',
            'Type de contrat : Voyage international',
            'Zone geographique : Amerique du Nord',
            'Date de debut : 10/07/2026',
            'Date de fin : 10/08/2026',
        ],
        'ref': {
            'assureur': {'valeur': 'Generali', 'confiance': 1.0},
            'type_contrat': {'valeur': 'Voyage international', 'confiance': 1.0},
            'zone': {'valeur': 'Amerique du Nord', 'confiance': 1.0},
            'date_debut': {'valeur': '10/07/2026', 'confiance': 1.0},
            'date_fin': {'valeur': '10/08/2026', 'confiance': 1.0},
            'garanties': [],
        },
    },
    {
        'pdf_name': 'test_05_groupama.pdf',
        'json_name': 'test_05_groupama.json',
        'lines': [
            'CONTRAT ASSURANCE',
            '',
            'Assureur : Groupama',
            'Type de contrat : Voyage',
            'Zone geographique : Asie',
            'Date de debut : 01/09/2026',
            'Date de fin : 30/09/2026',
        ],
        'ref': {
            'assureur': {'valeur': 'Groupama', 'confiance': 1.0},
            'type_contrat': {'valeur': 'Voyage', 'confiance': 1.0},
            'zone': {'valeur': 'Asie', 'confiance': 1.0},
            'date_debut': {'valeur': '01/09/2026', 'confiance': 1.0},
            'date_fin': {'valeur': '30/09/2026', 'confiance': 1.0},
            'garanties': [],
        },
    },
]


def make_pdf(path: Path, lines: list):
    c = canvas.Canvas(str(path), pagesize=A4)
    w, h = A4
    y = h - 80
    c.setFont('Helvetica', 11)
    for line in lines:
        c.drawString(50, y, line)
        y -= 20
    c.save()


def main():
    for case in CASES:
        pdf_path = PDF_DIR / case['pdf_name']
        json_path = REF_DIR / case['json_name']

        make_pdf(pdf_path, case['lines'])
        json_path.write_text(
            json.dumps(case['ref'], ensure_ascii=False, indent=2),
            encoding='utf-8',
        )
        print(f'Genere : {pdf_path.name} + {json_path.name}')

    print()
    print(f'Jeu de tests : {len(CASES)} cas dans {REF_DIR}')


if __name__ == '__main__':
    main()