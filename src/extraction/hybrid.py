from __future__ import annotations
import logging

from src.schema.contract import AssuranceContract
from src.extraction.rules_extractor import (
    extract_dates,
    extract_money,
    extract_simple_fields,
    extract_garanties,
)

logger = logging.getLogger(__name__)


ASSURE_MAP = {
    'assure_nom': 'nom',
    'assure_prenom': 'prenom',
    'assure_numero_assure': 'numero_assure',
    'assure_date_naissance': 'date_naissance',
    'assure_email': 'email',
    'assure_telephone': 'telephone',
    'assure_adresse': 'adresse',
}


def build_schema() -> dict:
    return AssuranceContract.model_json_schema()


def _empty_field(valeur=None, confiance=0.0, statut='absent'):
    return {'valeur': valeur, 'confiance': confiance, 'statut': statut}


def extract(text: str, use_llm: bool = True) -> dict:
    result: dict = {}

    # 1. LLM
    if use_llm:
        try:
            from src.extraction.llm_extractor import extract_with_llm
            result = extract_with_llm(text, build_schema())
            logger.info('Extraction LLM reussie')
        except Exception as e:
            logger.warning('LLM indisponible, fallback regles : %s', e)

    result.setdefault('assure', {})

    # 2. Regles sur champs simples
    rules = extract_simple_fields(text)
    for key, val in rules.items():
        if key.startswith('assure_'):
            subkey = ASSURE_MAP.get(key)
            if not subkey:
                continue
            current = result['assure'].get(subkey) or {}
            if not current.get('valeur'):
                result['assure'][subkey] = _empty_field(val, confiance=0.6, statut='extrait')
        else:
            current = result.get(key) or {}
            if not isinstance(current, dict) or not current.get('valeur'):
                result[key] = _empty_field(val, confiance=0.6, statut='extrait')

    # 3. Garanties par regles si LLM n'en a pas trouve
    if not result.get('garanties'):
        garanties_rules = extract_garanties(text)
        if garanties_rules:
            result['garanties'] = garanties_rules
            logger.info('Garanties detectees par regles : %d', len(garanties_rules))

    # 4. Hints
    result.setdefault('_rules_hints', {
        'dates': extract_dates(text),
        'montants': extract_money(text),
    })

    return result