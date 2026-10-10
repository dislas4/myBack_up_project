from src.ingestion.pipeline import extract_document_text
from src.extraction.hybrid import extract
from src.confidence.scorer import apply_confidence
import json

# 1. Extraction du texte
ing = extract_document_text('data/synthetic/contrat_synth_1.pdf')
print('Source :', ing['source'])
print('Texte (extrait) :', ing['text'][:200])
print('---')

# 2. Extraction avec fallback regles (use_llm=False pour ce test)
data = extract(ing['text'], use_llm=False)
print('Donnees extraites (regles) :')
print(json.dumps(data, ensure_ascii=False, indent=2))
print('---')

# 3. Scoring + statut auto
data = apply_confidence(data, ing['text'])
print('Avec confiance :')
print(json.dumps(data, ensure_ascii=False, indent=2))