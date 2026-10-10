from PIL import Image, ImageDraw
from pathlib import Path


OUT = Path('data/synthetic')
img = Image.new('RGB', (1200, 800), color='white')
d = ImageDraw.Draw(img)

lines = [
    'CONTRAT ASSURANCE - SCAN TEST',
    '',
    'Assureur : TEST ASSUR',
    'Type de contrat : Voyage international',
    'Zone geographique : Europe',
    'Date de debut : 2026-05-01',
    'Date de fin : 2027-05-01',
    '',
    'Garantie : Frais medicaux 50000 EUR franchise 100',
    'Garantie : Rapatriement 20000 EUR franchise 0',
]

y = 60
for line in lines:
    d.text((60, y), line, fill='black')
    y += 45

img.save(OUT / 'scan_test.png')
print('Image :', OUT / 'scan_test.png')

img.save(OUT / 'scan_test.pdf', 'PDF', resolution=150)
print('PDF scan :', OUT / 'scan_test.pdf')