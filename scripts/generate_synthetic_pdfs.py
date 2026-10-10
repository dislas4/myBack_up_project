from pathlib import Path
import random

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas


OUT = Path('data/synthetic')
OUT.mkdir(parents=True, exist_ok=True)

ASSUREURS = ['AXA', 'Allianz', 'MAIF', 'Groupama', 'Generali']
TYPES = ['Voyage international', 'Assistance rapatriement', 'Multirisque voyage']
ZONES = ['Monde entier', 'Europe', 'Afrique', 'Amerique du Nord']
GARANTIES = [
    ('Frais medicaux', 100000, 0),
    ('Rapatriement sanitaire', 50000, 0),
    ('Bagages', 1500, 50),
    ('Annulation voyage', 5000, 100),
    ('Responsabilite civile', 1000000, 0),
]


def make_pdf(path, data):
    c = canvas.Canvas(str(path), pagesize=A4)
    w, h = A4
    y = h - 80

    c.setFont('Helvetica-Bold', 16)
    c.drawString(50, y, 'CONTRAT D ASSURANCE VOYAGE')
    y -= 40

    c.setFont('Helvetica', 11)
    c.drawString(50, y, 'Assureur : ' + data['assureur']); y -= 20
    c.drawString(50, y, 'Type de contrat : ' + data['type_contrat']); y -= 20
    c.drawString(50, y, 'Zone geographique : ' + data['zone']); y -= 20
    c.drawString(50, y, 'Date de debut : ' + data['debut']); y -= 20
    c.drawString(50, y, 'Date de fin : ' + data['fin']); y -= 30

    c.setFont('Helvetica-Bold', 13)
    c.drawString(50, y, 'GARANTIES'); y -= 25
    c.setFont('Helvetica', 11)
    for nom, plafond, franchise in data['garanties']:
        c.drawString(50, y, '- ' + nom + ' : plafond ' + str(plafond) + ' EUR, franchise ' + str(franchise) + ' EUR')
        y -= 18

    y -= 15
    preal = 'OUI' if data['autorisation_prealable'] else 'NON'
    c.drawString(50, y, 'Autorisation prealable : ' + preal); y -= 20
    c.drawString(50, y, 'Reseau de soins : ' + data['reseau'])

    c.save()


def main(n=5):
    for i in range(n):
        data = {
            'assureur': random.choice(ASSUREURS),
            'type_contrat': random.choice(TYPES),
            'zone': random.choice(ZONES),
            'debut': '2026-0' + str(random.randint(1, 9)) + '-01',
            'fin': '2027-0' + str(random.randint(1, 9)) + '-31',
            'garanties': random.sample(GARANTIES, 3),
            'autorisation_prealable': random.choice([True, False]),
            'reseau': random.choice(['AXA Assistance', 'Europe Assistance', 'International SOS']),
        }
        p = OUT / ('contrat_synth_' + str(i + 1) + '.pdf')
        make_pdf(p, data)
        print('Genere :', p)


if __name__ == '__main__':
    main(5)