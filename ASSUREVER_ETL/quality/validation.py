"""
Fonctions réutilisables de nettoyage, normalisation et validation des données
pour le passage de la couche Bronze vers la couche Silver.
"""

from __future__ import annotations

import re
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from typing import Any, Optional, Tuple

import pandas as pd

MISSING_MARKERS = {
    "",
    "none",
    "null",
    "nan",
    "n/a",
    "na",
    "[non renseigné]",
    "[non renseigne]",
    "(non renseigné)",
    "(non renseigne)",
    "non renseigné",
    "non renseigne",
    "non communiqué",
    "non communique",
    "non communiqué (mineur)",
    "non communiqué (mineure)",
    "non applicable",
    "-",
}

EMAIL_PATTERN = re.compile(r"^[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}$")
DATE_RANGE_PATTERN = re.compile(
    r"(\d{2}/\d{2}/\d{4})\s*(?:au|[-–>]+)\s*(\d{2}/\d{2}/\d{4})",
    flags=re.IGNORECASE,
)


def clean_text(value: Any, fix_mojibake_sep: bool = False) -> Tuple[Optional[str], bool]:
    """
    Nettoie une chaîne : supprime les espaces début/fin, compresse les espaces
    multiples et convertit les marqueurs vides en `None`.
    Retourne `(valeur_nettoyee, a_ete_modifiee)`.
    """
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return None, False

    raw = str(value)
    cleaned = re.sub(r"\s+", " ", raw).strip()

    if fix_mojibake_sep and " ? " in cleaned:
        cleaned = cleaned.replace(" ? ", " – ")

    if cleaned.lower() in MISSING_MARKERS:
        return None, raw != ""

    return cleaned, cleaned != raw


def parse_date_safe(value: Any) -> Tuple[Optional[date], str]:
    """
    Convertit une chaîne de date en `datetime.date` sans jamais inventer de date.
    Retourne `(date_obj | None, statut)` où `statut` vaut :
      - 'VALID'
      - 'EMPTY'
      - 'ANNUAL_NA' (ex. 'Non applicable (contrat annuel)')
      - 'INVALID'
    """
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return None, "EMPTY"
    if isinstance(value, datetime):
        return value.date(), "VALID"
    if isinstance(value, date):
        return value, "VALID"

    s = re.sub(r"\s+", " ", str(value)).strip()
    if not s or s.lower() in MISSING_MARKERS:
        return None, "EMPTY"

    if "non applicable" in s.lower() or "contrat annuel" in s.lower():
        return None, "ANNUAL_NA"

    # Priorité au format français JJ/MM/AAAA puis ISO AAAA-MM-JJ
    for fmt in ("%d/%m/%Y", "%Y-%m-%d", "%d-%m-%Y", "%d.%m.%Y", "%d/%m/%y", "%Y/%m/%d"):
        try:
            dt = datetime.strptime(s, fmt).date()
            return dt, "VALID"
        except ValueError:
            continue

    parsed = pd.to_datetime(s, dayfirst=True, errors="coerce")
    if pd.notna(parsed):
        return parsed.date(), "VALID"

    return None, "INVALID"


def parse_date_range(value: Any) -> Tuple[Optional[date], Optional[date], str]:
    """
    Extrait une paire `(date_debut, date_fin)` depuis une plage texte
    (ex: '15/12/2026 au 29/12/2026').
    """
    cleaned, _ = clean_text(value)
    if not cleaned:
        return None, None, "EMPTY"

    match = DATE_RANGE_PATTERN.search(cleaned)
    if not match:
        return None, None, "INVALID"

    d1, st1 = parse_date_safe(match.group(1))
    d2, st2 = parse_date_safe(match.group(2))
    if st1 == "VALID" and st2 == "VALID":
        return d1, d2, "VALID"
    return None, None, "INVALID"


def validate_email(value: Any, role: Optional[str] = None) -> Tuple[Optional[str], str, bool]:
    """
    Normalise (minuscules + trim) et valide un e-mail sans jamais le corriger
    ni l'inventer.
    Retourne `(email_norm | None, statut_email, est_valide)`.
    """
    if value is None or (isinstance(value, float) and pd.isna(value)):
        is_minor = bool(role and "enfant" in role.lower())
        return None, ("Manquant (mineur)" if is_minor else "Manquant"), False

    raw = re.sub(r"\s+", " ", str(value)).strip()
    low = raw.lower()

    if "mineur" in low:
        return None, "Manquant (mineur)", False
    if not raw or low in MISSING_MARKERS:
        is_minor = bool(role and "enfant" in role.lower())
        return None, ("Manquant (mineur)" if is_minor else "Manquant"), False

    # Normalisation casse uniquement (on ne corrige pas '@@' ni les espaces internes)
    if EMAIL_PATTERN.match(low):
        status = "Valide (alias +)" if "+" in low else "Valide"
        return low, status, True

    return low, "Format invalide", False


def clean_phone(value: Any) -> Tuple[Optional[str], bool]:
    """
    Nettoie un numéro de téléphone en conservant l'indicatif international (+33...).
    Retourne `(telephone_nettoye | None, est_valide)`.
    """
    cleaned, _ = clean_text(value)
    if not cleaned:
        return None, False

    # Conserver le '+' initial et les chiffres, formater proprement les espaces
    cleaned = re.sub(r"[^\d+]", " ", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    digits_only = re.sub(r"\D", "", cleaned)

    if len(digits_only) < 8 or len(digits_only) > 15:
        return cleaned, False
    return cleaned, True


def parse_amount_eur(value: Any) -> Tuple[Optional[Decimal], str, bool]:
    """
    Extrait un montant numérique décimal depuis une chaîne (ex. '0 €' -> Decimal('0.00'), 'EUR').
    """
    cleaned, _ = clean_text(value)
    if not cleaned:
        return None, "EUR", False

    devise = "EUR" if ("€" in cleaned or "eur" in cleaned.lower()) else "INCONNUE"
    num_str = cleaned.replace("€", "").replace("EUR", "").replace("eur", "").replace(",", ".").strip()
    num_str = re.sub(r"\s+", "", num_str)

    try:
        amount = Decimal(num_str).quantize(Decimal("0.01"))
        return amount, devise, True
    except (InvalidOperation, ValueError):
        return None, devise, False
