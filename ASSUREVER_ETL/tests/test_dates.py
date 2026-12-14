"""Tests unitaires sur le parsing et la validation des dates."""

import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from quality.validation import parse_date_range, parse_date_safe


def test_parse_french_and_iso_dates():
    d1, st1 = parse_date_safe("30/11/2026")
    assert d1 == date(2026, 11, 30)
    assert st1 == "VALID"

    d2, st2 = parse_date_safe("2026-12-07")
    assert d2 == date(2026, 12, 7)
    assert st2 == "VALID"


def test_parse_annual_and_invalid_dates_never_invented():
    d_na, st_na = parse_date_safe("Non applicable (contrat annuel)")
    assert d_na is None
    assert st_na == "ANNUAL_NA"

    d_inv, st_inv = parse_date_safe("31/02/2026")
    assert d_inv is None
    assert st_inv == "INVALID"

    d_empty, st_empty = parse_date_safe("")
    assert d_empty is None
    assert st_empty == "EMPTY"


def test_parse_date_range():
    d1, d2, st = parse_date_range("15/12/2026 au 29/12/2026")
    assert d1 == date(2026, 12, 15)
    assert d2 == date(2026, 12, 29)
    assert st == "VALID"
