from fastapi import APIRouter, UploadFile, File, HTTPException
from pathlib import Path
from uuid import uuid4

from src.config import settings


router = APIRouter()
UPLOAD_DIR = Path(settings.STORAGE_DIR) / 'raw'
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


@router.post('/')
async def upload(file: UploadFile = File(...)):
    if file.content_type not in ('application/pdf', 'application/octet-stream'):
        raise HTTPException(400, 'Seuls les PDF sont acceptes.')

    content = await file.read()
    if len(content) > settings.MAX_FILE_SIZE_MB * 1024 * 1024:
        raise HTTPException(413, 'Fichier trop volumineux.')

    doc_id = str(uuid4())
    dest = UPLOAD_DIR / f'{doc_id}.pdf'
    dest.write_bytes(content)

    return {'document_id': doc_id, 'filename': file.filename, 'path': str(dest)}