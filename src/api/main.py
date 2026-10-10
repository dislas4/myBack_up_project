from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.api.routes import upload, extraction, pricing


app = FastAPI(title='Insurance Guarantee Parser', version='0.1.0')

app.add_middleware(
    CORSMiddleware,
    allow_origins=['*'],
    allow_methods=['*'],
    allow_headers=['*'],
)

app.include_router(upload.router,     prefix='/upload',  tags=['upload'])
app.include_router(extraction.router, prefix='/extract', tags=['extract'])
app.include_router(pricing.router,    prefix='/pricing', tags=['pricing'])


@app.get('/health')
def health():
    return {'status': 'ok'}