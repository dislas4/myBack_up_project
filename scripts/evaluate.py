"""
Script d'evaluation : compare les extractions aux annotations de reference.

Usage :
    python scripts/evaluate.py

Il faut :
- data/test_set/*.json     : annotations manuelles (verite terrain)
- data/processed/*.json    : resultats du systeme (memes noms de fichiers)
"""
from __future__ import annotations
import json
from pathlib import Path
from collections import defaultdict

from rapidfuzz import fuzz


REF_DIR = Path('data/test_set')
PRED_DIR = Path('data/processed')

FIELDS = [
    'assureur',
    'type_contrat',
    'zone',
    'date_debut',
    'date_fin',
    'numero_contrat',
]


def _val(x):
    """Extrait la valeur d'un FieldValue ou renvoie x."""
    if isinstance(x, dict):
        return x.get('valeur')
    return x


def _norm(s):
    """Normalise pour comparaison : trim, lowercase."""
    if s is None:
        return ''
    return str(s).strip().lower()


def _similarity(a, b, threshold=90):
    """Similarite fuzzy : 1.0 si match exact/near, 0.0 sinon."""
    a, b = _norm(a), _norm(b)
    if not a and not b:
        return None  # ignore
    if not a or not b:
        return 0.0
    score = fuzz.ratio(a, b)
    return 1.0 if score >= threshold else 0.0


def evaluate_file(ref: dict, pred: dict) -> dict:
    """Compare un fichier de reference et une prediction."""
    scores = {}
    for field in FIELDS:
        r = _val(ref.get(field))
        p = _val(pred.get(field))
        s = _similarity(r, p)
        if s is not None:
            scores[field] = s

    # --- Garanties ---
    ref_g = ref.get('garanties', [])
    pred_g = pred.get('garanties', [])
    ref_names = {_norm(g.get('nom')) for g in ref_g if g.get('nom')}
    pred_names = {_norm(g.get('nom')) for g in pred_g if g.get('nom')}

    if ref_names or pred_names:
        tp = len(ref_names & pred_names)
        precision = tp / len(pred_names) if pred_names else 0.0
        recall = tp / len(ref_names) if ref_names else 0.0
        f1 = 2 * precision * recall / (precision + recall) if (precision + recall) else 0.0
        scores['garanties_precision'] = precision
        scores['garanties_recall'] = recall
        scores['garanties_f1'] = f1

    return scores


def evaluate():
    if not REF_DIR.exists():
        print(f'Dossier de reference introuvable : {REF_DIR}')
        print('Cree des fichiers JSON dans data/test_set/')
        return

    ref_files = sorted(REF_DIR.glob('*.json'))
    if not ref_files:
        print(f'Aucun fichier de reference dans {REF_DIR}')
        return

    all_scores = defaultdict(list)
    matched = 0
    missing = []

    for ref_path in ref_files:
        pred_path = PRED_DIR / ref_path.name
        if not pred_path.exists():
            missing.append(ref_path.name)
            continue

        matched += 1
        ref = json.loads(ref_path.read_text(encoding='utf-8'))
        pred = json.loads(pred_path.read_text(encoding='utf-8'))

        scores = evaluate_file(ref, pred)
        for k, v in scores.items():
            all_scores[k].append(v)

    # --- Rapport ---
    print('=' * 60)
    print('EVALUATION - Insurance Guarantee Parser')
    print('=' * 60)
    print(f'Fichiers de reference : {len(ref_files)}')
    print(f'Fichiers compares     : {matched}')
    if missing:
        print(f'Manquants             : {len(missing)} ({", ".join(missing[:5])}...)')
    print()

    if not all_scores:
        print('Aucun score calcule. Verifie tes fichiers.')
        return

    # Tableau
    print(f'{"Champ":<25} {"Score":>10} {"N":>5}')
    print('-' * 45)

    f1_scores = []
    for field in FIELDS + ['garanties_precision', 'garanties_recall', 'garanties_f1']:
        if field not in all_scores:
            continue
        scores = all_scores[field]
        avg = sum(scores) / len(scores) if scores else 0.0
        n = len(scores)
        print(f'{field:<25} {avg:>9.2%} {n:>5}')
        if field in FIELDS:
            f1_scores.append(avg)

    # --- Score global ---
    print('-' * 45)
    if f1_scores:
        global_score = sum(f1_scores) / len(f1_scores)
        print(f'{"SCORE GLOBAL":<25} {global_score:>9.2%}')
        print()

        # Verdict
        if global_score >= 0.8:
            print('✅ Objectif MyBakup atteint (≥ 80%)')
        elif global_score >= 0.6:
            print('🟡 Objectif partiellement atteint (≥ 60%)')
        else:
            print('🔴 Objectif non atteint (< 60%)')

    print('=' * 60)


if __name__ == '__main__':
    evaluate()