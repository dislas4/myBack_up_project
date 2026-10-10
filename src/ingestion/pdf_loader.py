from __future__ import annotations
import logging
from pathlib import Path
from pypdf import PdfReader

logger = logging.getLogger(__name__)


def has_native_text(pdf_path, min_chars: int = 100) -> bool:
    try:
        reader = PdfReader(str(pdf_path))
        parts = []
        for p in reader.pages[:3]:
            try:
                parts.append(p.extract_text() or '')
            except Exception:
                parts.append('')
        text = ''.join(parts)
        return len(text.strip()) >= min_chars
    except Exception as e:
        logger.warning('Erreur lecture PDF %s: %s', pdf_path, e)
        return False


def extract_native_text(pdf_path) -> str:
    reader = PdfReader(str(pdf_path))
    parts = []
    for p in reader.pages:
        try:
            parts.append(p.extract_text() or '')
        except Exception:
            parts.append('')
    return '\n'.join(parts)