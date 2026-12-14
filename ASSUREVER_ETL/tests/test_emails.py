"""Tests unitaires sur la normalisation et validation des e-mails."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from quality.validation import validate_email


def test_valid_emails_including_plus_alias():
    em, st, ok = validate_email("Camille.Dubois@Example.COM ")
    assert em == "camille.dubois@example.com"
    assert st == "Valide"
    assert ok is True

    em_plus, st_plus, ok_plus = validate_email("zoe.legall+voyage@example.com")
    assert em_plus == "zoe.legall+voyage@example.com"
    assert st_plus == "Valide (alias +)"
    assert ok_plus is True


def test_invalid_and_missing_emails_never_autofixed():
    em_err, st_err, ok_err = validate_email("emma.fabre@@example .com")
    assert em_err == "emma.fabre@@example .com"
    assert st_err == "Format invalide"
    assert ok_err is False

    em_miss, st_miss, ok_miss = validate_email("(non renseigné)", role="Souscripteur principal")
    assert em_miss is None
    assert st_miss == "Manquant"
    assert ok_miss is False

    em_min, st_min, ok_min = validate_email("Non communiqué (mineure)", role="Enfant")
    assert em_min is None
    assert st_min == "Manquant (mineur)"
    assert ok_min is False
