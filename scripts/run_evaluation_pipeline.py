"""
Pipeline complet : PDF de test -> extraction -> JSON -> evaluation.

Usage :
    python scripts/run_evaluation_pipeline.py
"""
from pathlib import Path
import json
import sys

# Ajouter la racine au path
sys.path.insert(0, str(Path.cwd()))

from src.ingestion.pipeline import extract_document_text
from src.extraction.hybrid import extract
from src.confidence.scorer import apply_confidence


SYNTH_DIR = Path('data/synthetic')
PROCESSED_DIR = Path('data/processed')
PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

USE_LLM = False  # True si tu as une cle OpenAI


def process_one(pdf_path: Path):
    """Extrait un PDF et retourne le dict JSON."""
    try:
        ing = extract_document_text(pdf_path)
        data = extract(ing['text'], use_llm=USE_LLM)
        data = apply_confidence(data, ing['text'])
        return data
    except Exception as e:
        print(f'  Erreur sur {pdf_path.name} : {e}')
        return None


def main():
    # Filtre : uniquement les fichiers test_XX
    pdfs = sorted(SYNTH_DIR.glob('test_*.pdf'))

    if not pdfs:
        print(f'Aucun PDF de test dans {SYNTH_DIR}')
        print('Lance d abord : python scripts/generate_test_set.py')
        return

    print(f'Traitement de {len(pdfs)} fichiers...')
    print()

    for pdf in pdfs:
        print(f'-> {pdf.name}')
        data = process_one(pdf)
        if data is None:
            continue

        # Sauvegarde avec le meme nom que la reference
        out = PROCESSED_DIR / f'{pdf.stem}.json'
        out.write_text(
            json.dumps(data, ensure_ascii=False, indent=2, default=str),
            encoding='utf-8',
        )
        print(f'   Sauvegarde : {out.name}')

    print()
    print('=' * 60)
    print('Lancement de l evaluation...')
    print('=' * 60)
    print()

    # Import et execution de l'evaluation
    from scripts.evaluate import evaluate
    evaluate()


if __name__ == '__main__':
    main()