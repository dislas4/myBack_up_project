from __future__ import annotations


def score_field(value, source_text: str, base: float = 0.7) -> float:
    '''Score de confiance d'une valeur.

    - Si la valeur est litteralement dans le texte source : 0.9 (signal fort)
    - Sinon : base + penalites
    '''
    if value in (None, '', []):
        return 0.0

    # Signal fort : la valeur est litteralement presente dans la source
    if isinstance(value, str) and value.strip():
        if value.strip().lower() in source_text.lower():
            return 0.9

    s = base
    if isinstance(value, str) and len(value) < 2:
        s -= 0.3
    return max(0.0, min(1.0, round(s, 2)))


def _auto_statut(valeur, confiance: float, seuil: float = 0.75) -> str:
    if valeur in (None, '', []):
        return 'absent'
    if confiance < seuil:
        return 'a_valider'
    return 'extrait'


def apply_confidence(data: dict, source_text: str, seuil: float = 0.75) -> dict:
    '''Parcourt tous les FieldValue et met a jour confiance + statut.'''
    for key, val in list(data.items()):
        if key.startswith('_'):
            continue
        if isinstance(val, dict) and 'valeur' in val:
            conf = score_field(val.get('valeur'), source_text, val.get('confiance', 0.7))
            val['confiance'] = conf
            val['statut'] = _auto_statut(val.get('valeur'), conf, seuil)
        elif isinstance(val, dict):
            apply_confidence(val, source_text, seuil)
        elif isinstance(val, list):
            for item in val:
                if isinstance(item, dict):
                    apply_confidence(item, source_text, seuil)
    return data