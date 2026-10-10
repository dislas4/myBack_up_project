from __future__ import annotations
import re


# ============================================================
# Regex generales
# ============================================================
DATE_RE = re.compile(r'(\d{2,4}[/\-\.]\d{2}[/\-\.]\d{2,4})')
MONEY_RE = re.compile(r'(\d[\d\s.,]*)\s?(EUR|€|USD|\$|MAD|XAF|XOF|GBP)')

# ============================================================
# Champs contrat
# ============================================================
ASSUREUR_RE = re.compile(
    r'(?:Assureur|Assureur\s*/?\s*Assisteur|Compagnie)\s*[:\-]\s*([^\n\r]+)',
    re.IGNORECASE,
)
TYPE_RE = re.compile(
    r'(?:Type\s+de\s+contrat|Contrat)\s*[:\-]\s*([^\n\r]+)',
    re.IGNORECASE,
)
ZONE_RE = re.compile(
    r'(?:Zone\s+g[eé]ographique|Zone|Couverture)\s*[:\-]\s*([^\n\r]+)',
    re.IGNORECASE,
)
NUM_CONTRAT_RE = re.compile(
    r'(?:Police\s*n[°o]|N[°o]\s+de\s+police|Num[eé]ro\s+de\s+contrat)\s*[:\-]?\s*([A-Z0-9\-]+)',
    re.IGNORECASE,
)

# ============================================================
# Dates
# ============================================================
DATE_DEBUT_RE = re.compile(
    r'(?:Date\s+de\s+d[eé]but|D[eé]but\s+de\s+couverture|Date\s+d.effet)\s*[:\-]\s*(\d{2,4}[/\-\.]\d{2}[/\-\.]\d{2,4})',
    re.IGNORECASE,
)
DATE_FIN_RE = re.compile(
    r'(?:Date\s+de\s+fin|Fin\s+de\s+couverture|Date\s+d.[eé]ch[eé]ance)\s*[:\-]\s*(\d{2,4}[/\-\.]\d{2}[/\-\.]\d{2,4})',
    re.IGNORECASE,
)
DATE_NAISSANCE_RE = re.compile(
    r'(?:N[eé]\s*\(?e?\)?\s*le|Date\s+de\s+naissance)\s*[:\-]\s*(\d{2,4}[/\-\.]\d{2}[/\-\.]\d{2,4})',
    re.IGNORECASE,
)

# ============================================================
# Assure
# ============================================================
NOM_RE = re.compile(
    r'(?:Nom\s+de\s+famille|Nom\s+assur[eé])\s*[:\-]\s*([^\n\r]+)',
    re.IGNORECASE,
)
PRENOM_RE = re.compile(
    r'(?:Pr[eé]nom\s+assur[eé]|Pr[eé]nom)\s*[:\-]\s*([^\n\r]+)',
    re.IGNORECASE,
)
NUM_ASSURE_RE = re.compile(
    r'(?:N[°o]\s*assur[eé]|Num[eé]ro\s+assur[eé])\s*[:\-]?\s*([A-Z0-9\-]+)',
    re.IGNORECASE,
)
EMAIL_RE = re.compile(r'([a-zA-Z0-9_.+\-]+@[a-zA-Z0-9\-]+\.[a-zA-Z0-9\-.]+)')
TEL_RE = re.compile(
    r'(?:T[eé]l[eé]phone|T[eé]l)\s*[:\-]?\s*(\+?\d[\d\s.\-]{8,}\d)',
    re.IGNORECASE,
)
TEL_INTL_RE = re.compile(r'(\+\d{1,3}[\s\-]?\d(?:[\s\-]?\d){7,})')


# ============================================================
# GARANTIES — patterns pour detecter les blocs de garantie
# ============================================================
# 1) Pattern principal : "Nom : X EUR" ou "Nom - X EUR"
GARANTIE_INLINE_RE = re.compile(
    r'^(?:\d+[\.\)]\s*)?'                     # numero optionnel : "1. " ou "1) "
    r'([A-ZÀ-Ý][A-Za-zÀ-ÿ\s\-\'/]{2,60})'      # nom en majuscule/Title
    r'\s*[:\-]\s*'                             # separateur : ou -
    r'(?:plafond\s*[:\-]?\s*)?'                # "plafond" optionnel
    r'([\d][\d\s.,]*)\s*(EUR|€|USD|\$|MAD|XAF|XOF|GBP)',
    re.MULTILINE,
)

# 2) Pattern : nom sur une ligne, puis "Plafond : X EUR" en dessous
GARANTIE_MULTILINE_RE = re.compile(
    r'^(?:\d+[\.\)]\s*)?([A-ZÀ-Ý][A-Za-zÀ-ÿ\s\-\'/]{2,60})\s*$'    # nom seul
    r'\s*\n\s*'                                                    # saut de ligne
    r'(?:[-•]\s*)?Plafond\s*[:\-]?\s*'                             # "- Plafond :"
    r'([\d][\d\s.,]*)\s*(EUR|€|USD|\$|MAD|XAF|XOF|GBP)'           # montant
    r'(?:\s*\n\s*(?:[-•]\s*)?Franchise\s*[:\-]?\s*([\d][\d\s.,]*)\s*(EUR|€))?',
    re.MULTILINE | re.IGNORECASE,
)

# Mots a EXCLURE (faux positifs : titres de section, dates, etc.)
EXCLUDE_KEYWORDS = [
    'contrat', 'assureur', 'assure', 'assuré', 'date', 'zone',
    'couverture', 'police', 'type', 'procedure', 'procédure',
    'exclusion', 'reseau', 'réseau', 'tiers', 'autorisation',
    'contact', 'urgence', 'email', 'telephone', 'téléphone',
    'adresse', 'nom', 'prenom', 'prénom', 'naissance',
    'debut', 'début', 'fin', 'numero', 'numéro', 'montant',
    'total', 'somme', 'prime', 'cotisation', 'tarif',
]

# Garanties typiques reconnues (pour boost)
KNOWN_GARANTIES = [
    'frais médicaux', 'frais medicaux', 'hospitalisation',
    'rapatriement', 'rapatriement sanitaire',
    'bagages', 'effets personnels',
    'annulation', 'annulation voyage',
    'responsabilité civile', 'responsabilite civile',
    'décès', 'deces', 'invalidité', 'invalidite',
    'assistance', 'assistance juridique',
    'frais de recherche', 'prise en charge',
    'soins dentaires', 'optique', 'maternité',
]


def _is_valid_garantie_nom(nom: str) -> bool:
    nom_low = nom.lower().strip()
    # Exclure les mots-cles connus
    for kw in EXCLUDE_KEYWORDS:
        if nom_low.startswith(kw):
            return False
    # Nom trop court ou trop long
    if len(nom_low) < 3 or len(nom_low) > 80:
        return False
    # Doit contenir au moins une lettre
    if not any(c.isalpha() for c in nom_low):
        return False
    return True


def _clean_amount(amount: str) -> float:
    """Convertit '100 000' ou '1.500,50' en float."""
    s = amount.strip().replace(' ', '')
    # Si format francais '1.234,56'
    if ',' in s and '.' in s:
        s = s.replace('.', '').replace(',', '.')
    elif ',' in s:
        s = s.replace(',', '.')
    try:
        return float(s)
    except ValueError:
        return 0.0


def extract_garanties(text: str) -> list:
    """Detecte les garanties et leurs plafonds/franchises."""
    garanties = []
    seen = set()

    # --- Pattern 1 : inline "Nom : X EUR" ---
    for m in GARANTIE_INLINE_RE.finditer(text):
        nom = m.group(1).strip().rstrip(':-').strip()
        amount = m.group(2).strip()
        devise = m.group(3)

        if not _is_valid_garantie_nom(nom):
            continue

        key = nom.lower()
        if key in seen:
            continue
        seen.add(key)

        garanties.append({
            'nom': nom,
            'plafond': {
                'valeur': _clean_amount(amount),
                'devise': devise,
                'confiance': 0.65,
                'statut': 'extrait',
            },
            'franchise': None,
            'exclusions': [],
            'statut': 'extrait',
        })

    # --- Pattern 2 : nom seul + "Plafond :" en dessous ---
    for m in GARANTIE_MULTILINE_RE.finditer(text):
        nom = m.group(1).strip()
        amount = m.group(2).strip()
        devise = m.group(3)
        franchise_amount = m.group(4)
        franchise_devise = m.group(5)

        if not _is_valid_garantie_nom(nom):
            continue

        key = nom.lower()
        if key in seen:
            continue
        seen.add(key)

        garanties.append({
            'nom': nom,
            'plafond': {
                'valeur': _clean_amount(amount),
                'devise': devise,
                'confiance': 0.75,
                'statut': 'extrait',
            },
            'franchise': {
                'valeur': _clean_amount(franchise_amount),
                'devise': franchise_devise,
                'confiance': 0.7,
                'statut': 'extrait',
            } if franchise_amount else None,
            'exclusions': [],
            'statut': 'extrait',
        })

    # --- Bonus : boost confiance pour garanties connues ---
    for g in garanties:
        nom_low = g['nom'].lower()
        for known in KNOWN_GARANTIES:
            if known in nom_low:
                if g['plafond']:
                    g['plafond']['confiance'] = min(1.0, g['plafond']['confiance'] + 0.15)
                g['statut'] = 'extrait'
                break

    return garanties


# ============================================================
# Fonctions utilitaires
# ============================================================
def _first(pattern, text):
    m = pattern.search(text)
    return m.group(1).strip() if m else None


def extract_dates(text: str) -> list:
    return [m.group(1) for m in DATE_RE.finditer(text)]


def extract_money(text: str) -> list:
    out = []
    for m in MONEY_RE.finditer(text):
        amount = m.group(1).replace(' ', '').replace(',', '.')
        out.append((amount, m.group(2)))
    return out


def _extract_telephone(text: str):
    val = _first(TEL_RE, text)
    if val:
        return val
    return _first(TEL_INTL_RE, text)


def extract_simple_fields(text: str) -> dict:
    result = {}

    result['assureur'] = _first(ASSUREUR_RE, text)
    result['type_contrat'] = _first(TYPE_RE, text)
    result['zone'] = _first(ZONE_RE, text)
    result['numero_contrat'] = _first(NUM_CONTRAT_RE, text)
    result['date_debut'] = _first(DATE_DEBUT_RE, text)
    result['date_fin'] = _first(DATE_FIN_RE, text)

    result['assure_nom'] = _first(NOM_RE, text)
    result['assure_prenom'] = _first(PRENOM_RE, text)
    result['assure_numero_assure'] = _first(NUM_ASSURE_RE, text)
    result['assure_date_naissance'] = _first(DATE_NAISSANCE_RE, text)
    result['assure_email'] = _first(EMAIL_RE, text)
    result['assure_telephone'] = _extract_telephone(text)

    return {k: v for k, v in result.items() if v}