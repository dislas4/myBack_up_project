from pathlib import Path
from src.ingestion.pdf_loader import has_native_text, extract_native_text
from src.ingestion.ocr import ocr_pdf


def extract_document_text(pdf_path) -> dict:
    pdf_path = Path(pdf_path)
    if has_native_text(pdf_path):
        return {'source': 'native', 'text': extract_native_text(pdf_path)}
    return {'source': 'ocr', 'text': ocr_pdf(pdf_path)}