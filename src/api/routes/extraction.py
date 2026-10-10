from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from pathlib import Path
import json

from src.config import settings
from src.ingestion.pipeline import extract_document_text
from src.extraction.hybrid import extract
from src.confidence.scorer import apply_confidence


router = APIRouter()


class ExtractRequest(BaseModel):
    document_id: str
    use_llm: bool = True


@router.post('/')
def run_extraction(req: ExtractRequest):
    pdf = Path(settings.STORAGE_DIR) / 'raw' / f'{req.document_id}.pdf'
    if not pdf.exists():
        raise HTTPException(404, 'Document introuvable.')

    ing = extract_document_text(pdf)
    data = extract(ing['text'], use_llm=req.use_llm)
    data = apply_confidence(data, ing['text'])

    out = Path(settings.STORAGE_DIR) / 'processed' / f'{req.document_id}.json'
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(data, ensure_ascii=False, indent=2, default=str), encoding='utf-8')

    return {'document_id': req.document_id, 'source': ing['source'], 'data': data}