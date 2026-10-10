from __future__ import annotations
import logging
from pathlib import Path
from pdf2image import convert_from_path
import pytesseract
from PIL import Image
from src.config import settings

logger = logging.getLogger(__name__)
pytesseract.pytesseract.tesseract_cmd = settings.TESSERACT_CMD


def pdf_to_images(pdf_path, dpi: int = 300):
    return convert_from_path(str(pdf_path), dpi=dpi)


def ocr_image(img: Image.Image) -> str:
    return pytesseract.image_to_string(img, lang=settings.OCR_LANG)


def ocr_pdf(pdf_path) -> str:
    pages = pdf_to_images(pdf_path)
    out = []
    for i, img in enumerate(pages, start=1):
        txt = ocr_image(img)
        out.append(f'--- PAGE {i} ---\n{txt}')
    return '\n'.join(out)