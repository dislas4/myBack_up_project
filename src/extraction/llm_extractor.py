from __future__ import annotations
import json
import logging
import re
from openai import OpenAI
from src.config import settings

logger = logging.getLogger(__name__)


def _client():
    if settings.LLM_PROVIDER == 'openai':
        if not settings.OPENAI_API_KEY or settings.OPENAI_API_KEY.startswith('sk-remplace'):
            raise ValueError('OPENAI_API_KEY non configuree dans .env')
        return OpenAI(api_key=settings.OPENAI_API_KEY)
    raise ValueError(f'Provider non supporte: {settings.LLM_PROVIDER}')


def _json_from_text(txt: str) -> dict:
    txt = re.sub(r'^`(json)?|`$', '', txt.strip(), flags=re.M).strip()
    return json.loads(txt)


def extract_with_llm(text: str, schema: dict, max_chars: int = 12000) -> dict:
    from src.extraction.prompts import SYSTEM_PROMPT, USER_TEMPLATE
    client = _client()
    prompt = USER_TEMPLATE.format(
        schema=json.dumps(schema, indent=2),
        text=text[:max_chars],
    )
    resp = client.chat.completions.create(
        model=settings.LLM_MODEL,
        messages=[
            {'role': 'system', 'content': SYSTEM_PROMPT},
            {'role': 'user', 'content': prompt},
        ],
        temperature=0.0,
        response_format={'type': 'json_object'},
    )
    raw = resp.choices[0].message.content
    return _json_from_text(raw)