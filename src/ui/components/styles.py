import streamlit as st


# ============================================================
# PALETTE MYBAKUP
# ============================================================
ORANGE = '#FF7A00'
ORANGE_HOVER = '#E66D00'
ORANGE_LIGHT = '#FFF4EA'

BLUE_DARK = '#1E3A8A'
BLUE = '#2563EB'
BLUE_LIGHT = '#EFF6FF'

WHITE = '#FFFFFF'
BG = '#F8FAFC'
BORDER = '#E5E7EB'

TEXT = '#0F172A'
TEXT_MUTED = '#64748B'
TEXT_LIGHT = '#94A3B8'

SUCCESS = '#10B981'
WARNING = '#F59E0B'
DANGER = '#EF4444'


def inject_css():
    st.markdown(
        f"""
        <style>
        /* ============================================================
           GLOBAL
        ============================================================ */
        .stApp {{ background: {WHITE}; }}
        html, body, [class*="css"] {{
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
        }}
        .main .block-container {{
            padding-top: 2.5rem;
            padding-bottom: 4rem;
            max-width: 1200px;
        }}

        h1, h2, h3, h4, h5 {{
            color: {BLUE_DARK} !important;
            font-weight: 700 !important;
            letter-spacing: -0.01em;
        }}
        h1 {{ font-size: 2rem !important; }}
        h2 {{ font-size: 1.4rem !important; margin-top: 2rem !important; }}
        h3 {{ font-size: 1.1rem !important; }}

        p, span, label, div {{ color: {TEXT}; }}

        /* ============================================================
           INPUTS — fond blanc, texte fonce, bordure grise
        ============================================================ */
        .stTextInput input,
        .stNumberInput input,
        .stTextArea textarea,
        .stSelectbox div[data-baseweb="select"] > div {{
            background-color: {WHITE} !important;
            color: {TEXT} !important;
            border: 1px solid {BORDER} !important;
            border-radius: 10px !important;
        }}
        .stTextInput input:focus,
        .stNumberInput input:focus,
        .stTextArea textarea:focus {{
            border-color: {ORANGE} !important;
            box-shadow: 0 0 0 3px {ORANGE_LIGHT} !important;
        }}
        .stTextInput label,
        .stNumberInput label,
        .stTextArea label,
        .stSelectbox label,
        .stCheckbox label {{
            color: {TEXT} !important;
            font-weight: 500 !important;
        }}
        .stCheckbox label span {{ color: {TEXT} !important; }}

        /* ============================================================
           BUTTONS
        ============================================================ */
        .stButton > button {{
            background: {WHITE};
            color: {BLUE_DARK};
            border: 1px solid {BORDER};
            border-radius: 10px;
            font-weight: 600;
            padding: 10px 20px;
            transition: all 0.15s ease;
            box-shadow: none;
        }}
        .stButton > button:hover {{
            border-color: {ORANGE};
            color: {ORANGE};
            background: {ORANGE_LIGHT};
        }}
        .stButton > button:focus {{ box-shadow: none !important; }}

        /* Bouton PRIMAIRE orange */
        .stButton > button[kind="primary"],
        .stFormSubmitButton > button {{
            background: {ORANGE} !important;
            color: {WHITE} !important;
            border: 1px solid {ORANGE} !important;
        }}
        .stButton > button[kind="primary"]:hover,
        .stFormSubmitButton > button:hover {{
            background: {ORANGE_HOVER} !important;
            border-color: {ORANGE_HOVER} !important;
            color: {WHITE} !important;
        }}
        .stDownloadButton > button {{
            background: {WHITE} !important;
            color: {BLUE_DARK} !important;
            border: 1px solid {BORDER} !important;
            border-radius: 10px !important;
            font-weight: 600 !important;
        }}
        .stDownloadButton > button:hover {{
            border-color: {ORANGE} !important;
            color: {ORANGE} !important;
        }}

        /* ============================================================
           SIDEBAR
        ============================================================ */
        section[data-testid="stSidebar"] {{
            background: {WHITE};
            border-right: 1px solid {BORDER};
        }}
        section[data-testid="stSidebar"] a {{
            color: {TEXT} !important;
            border-radius: 8px;
            padding: 8px 12px !important;
        }}
        section[data-testid="stSidebar"] a:hover {{
            background: {ORANGE_LIGHT};
            color: {ORANGE} !important;
        }}
        section[data-testid="stSidebar"] a[aria-current="page"] {{
            background: {ORANGE_LIGHT};
            color: {ORANGE} !important;
            font-weight: 600;
        }}

        /* ============================================================
           FILE UPLOADER
        ============================================================ */
        section[data-testid="stFileUploaderDropzone"] {{
            background: {WHITE} !important;
            border: 2px dashed {BORDER} !important;
            border-radius: 14px !important;
            padding: 40px 20px !important;
        }}
        section[data-testid="stFileUploaderDropzone"]:hover {{
            border-color: {ORANGE} !important;
            background: {ORANGE_LIGHT} !important;
        }}
        section[data-testid="stFileUploaderDropzone"] span,
        section[data-testid="stFileUploaderDropzone"] small,
        section[data-testid="stFileUploaderDropzone"] div {{
            color: {TEXT_MUTED} !important;
        }}
        section[data-testid="stFileUploaderDropzone"] button {{
            background: {ORANGE} !important;
            color: {WHITE} !important;
            border: none !important;
            border-radius: 8px !important;
            font-weight: 600 !important;
        }}

        /* ============================================================
           EXPANDER
        ============================================================ */
        details {{
            background: {WHITE} !important;
            border: 1px solid {BORDER} !important;
            border-radius: 10px !important;
        }}
        details summary {{
            color: {BLUE_DARK} !important;
            font-weight: 600 !important;
        }}

        /* ============================================================
           METRICS
        ============================================================ */
        div[data-testid="stMetricValue"] {{
            color: {BLUE_DARK} !important;
            font-weight: 700 !important;
        }}
        div[data-testid="stMetricLabel"] {{
            color: {TEXT_MUTED} !important;
        }}

        /* ============================================================
           ALERTS
        ============================================================ */
        div[data-testid="stAlert"] {{
            border-radius: 10px;
        }}

        /* ============================================================
           HERO
        ============================================================ */
        .hero {{
            background: linear-gradient(135deg, {BLUE_DARK} 0%, {BLUE} 100%);
            padding: 40px 44px;
            border-radius: 20px;
            margin-bottom: 32px;
            position: relative;
            overflow: hidden;
        }}
        .hero::after {{
            content: '';
            position: absolute;
            top: -50px; right: -50px;
            width: 200px; height: 200px;
            background: {ORANGE};
            opacity: 0.2;
            border-radius: 50%;
        }}
        .hero-badge {{
            display: inline-block;
            background: rgba(255,255,255,0.18);
            border: 1px solid rgba(255,255,255,0.35);
            padding: 5px 14px;
            border-radius: 20px;
            font-size: 11px;
            font-weight: 700;
            letter-spacing: 0.08em;
            text-transform: uppercase;
            color: {WHITE};
            margin-bottom: 18px;
        }}
        .hero h1 {{
            color: {WHITE} !important;
            font-size: 2.2rem !important;
            margin: 0 0 12px 0 !important;
            line-height: 1.15;
            position: relative;
            z-index: 1;
        }}
        .hero p {{
            color: rgba(255,255,255,0.92) !important;
            font-size: 1rem;
            max-width: 640px;
            margin: 0;
            line-height: 1.6;
            position: relative;
            z-index: 1;
        }}

        /* ============================================================
           KPI CARDS
        ============================================================ */
        .kpi {{
            background: {WHITE};
            border: 1px solid {BORDER};
            border-radius: 14px;
            padding: 20px 22px;
            height: 100%;
            transition: all 0.2s;
        }}
        .kpi:hover {{
            border-color: {ORANGE};
            box-shadow: 0 4px 14px rgba(255,122,0,0.10);
        }}
        .kpi-icon {{
            width: 42px; height: 42px;
            background: {ORANGE_LIGHT};
            border-radius: 10px;
            display: flex; align-items: center; justify-content: center;
            font-size: 20px;
            margin-bottom: 14px;
        }}
        .kpi-label {{
            font-size: 11px;
            color: {TEXT_MUTED};
            font-weight: 700;
            text-transform: uppercase;
            letter-spacing: 0.06em;
            margin-bottom: 4px;
        }}
        .kpi-value {{
            font-size: 26px;
            font-weight: 700;
            color: {BLUE_DARK};
            line-height: 1.1;
        }}
        .kpi-sub {{
            font-size: 12px;
            color: {TEXT_LIGHT};
            margin-top: 6px;
        }}

        /* ============================================================
           STEP CARDS
        ============================================================ */
        .step {{
            background: {WHITE};
            border: 1px solid {BORDER};
            border-radius: 14px;
            padding: 22px;
            height: 100%;
        }}
        .step-num {{
            display: inline-flex;
            align-items: center; justify-content: center;
            width: 32px; height: 32px;
            background: {ORANGE};
            color: {WHITE};
            border-radius: 50%;
            font-weight: 700;
            font-size: 14px;
            margin-bottom: 14px;
        }}
        .step h4 {{
            margin: 0 0 6px 0 !important;
            color: {BLUE_DARK} !important;
            font-size: 0.95rem !important;
        }}
        .step p {{
            margin: 0;
            color: {TEXT_MUTED};
            font-size: 13px;
            line-height: 1.5;
        }}

        /* ============================================================
           BADGES
        ============================================================ */
        .badge {{
            display: inline-block;
            padding: 4px 10px;
            border-radius: 6px;
            font-size: 11px;
            font-weight: 700;
            letter-spacing: 0.03em;
        }}
        .badge-success {{ background: #D1FAE5; color: #047857; }}
        .badge-warning {{ background: #FEF3C7; color: #B45309; }}
        .badge-danger  {{ background: #FEE2E2; color: #B91C1C; }}
        .badge-info    {{ background: {BLUE_LIGHT}; color: {BLUE_DARK}; }}
        .badge-neutral {{ background: {BG}; color: {TEXT_MUTED}; }}

        /* ============================================================
           FIELD ROWS
        ============================================================ */
        .field-row {{
            display: flex;
            justify-content: space-between;
            align-items: center;
            padding: 14px 18px;
            background: {WHITE};
            border: 1px solid {BORDER};
            border-radius: 10px;
            margin-bottom: 8px;
        }}
        .field-name {{
            font-size: 11px;
            color: {TEXT_MUTED};
            font-weight: 700;
            text-transform: uppercase;
            letter-spacing: 0.05em;
            margin-bottom: 3px;
        }}
        .field-value {{
            color: {BLUE_DARK};
            font-size: 15px;
            font-weight: 600;
        }}

        /* ============================================================
           INFO CARD
        ============================================================ */
        .info-card {{
            background: {WHITE};
            border: 1px solid {BORDER};
            border-radius: 14px;
            padding: 20px 22px;
        }}
        .info-card h4 {{
            margin: 0 0 8px 0 !important;
            color: {BLUE_DARK} !important;
            font-size: 0.95rem !important;
        }}
        .info-card p {{
            margin: 0;
            color: {TEXT_MUTED};
            font-size: 13px;
            line-height: 1.5;
        }}

        /* ============================================================
           LEGAL BANNER
        ============================================================ */
        .legal-banner {{
            background: #FFF7ED;
            border-left: 4px solid {ORANGE};
            padding: 14px 18px;
            border-radius: 10px;
            color: #7C2D12;
            font-size: 13px;
            line-height: 1.5;
        }}
        .legal-banner b {{ color: #9A3412; }}

        /* ============================================================
           DIVIDERS
        ============================================================ */
        hr {{
            border: none;
            border-top: 1px solid {BORDER};
            margin: 2rem 0;
        }}

        /* ============================================================
           HIDE STREAMLIT CHROME
        ============================================================ */
        #MainMenu {{ visibility: hidden; }}
        footer {{ visibility: hidden; }}
        header[data-testid="stHeader"] {{
            background: transparent;
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )


# ============================================================
# COMPOSANTS
# ============================================================

def hero(badge_text: str, title: str, subtitle: str):
    st.markdown(
        f'''
        <div class="hero">
            <span class="hero-badge">{badge_text}</span>
            <h1>{title}</h1>
            <p>{subtitle}</p>
        </div>
        ''',
        unsafe_allow_html=True,
    )


def kpi(label: str, value: str, sub: str = "", icon: str = "📊"):
    st.markdown(
        f'''
        <div class="kpi">
            <div class="kpi-icon">{icon}</div>
            <div class="kpi-label">{label}</div>
            <div class="kpi-value">{value}</div>
            <div class="kpi-sub">{sub}</div>
        </div>
        ''',
        unsafe_allow_html=True,
    )


def step(num: int, title: str, text: str):
    st.markdown(
        f'''
        <div class="step">
            <div class="step-num">{num}</div>
            <h4>{title}</h4>
            <p>{text}</p>
        </div>
        ''',
        unsafe_allow_html=True,
    )


def info_card(title: str, text: str, icon: str = ""):
    prefix = f'{icon} ' if icon else ''
    st.markdown(
        f'''
        <div class="info-card">
            <h4>{prefix}{title}</h4>
            <p>{text}</p>
        </div>
        ''',
        unsafe_allow_html=True,
    )


def badge(text: str, kind: str = 'neutral'):
    return f'<span class="badge badge-{kind}">{text}</span>'


def confidence_badge(conf: float):
    if conf >= 0.85:
        return badge(f'{conf:.2f} FIABLE', 'success')
    if conf >= 0.75:
        return badge(f'{conf:.2f} OK', 'info')
    if conf >= 0.5:
        return badge(f'{conf:.2f} A VALIDER', 'warning')
    if conf > 0:
        return badge(f'{conf:.2f} FAIBLE', 'danger')
    return badge('ABSENT', 'neutral')


def field_row(name: str, value, conf: float):
    val_txt = value if value not in (None, '') else '—'
    st.markdown(
        f'''
        <div class="field-row">
            <div>
                <div class="field-name">{name}</div>
                <div class="field-value">{val_txt}</div>
            </div>
            <div>{confidence_badge(conf)}</div>
        </div>
        ''',
        unsafe_allow_html=True,
    )


def legal_banner():
    st.markdown(
        '<div class="legal-banner">'
        '<b>⚠ Estimation indicative</b> — Non contractuelle. '
        'Ne remplace pas la validation par l\'assureur.'
        '</div>',
        unsafe_allow_html=True,
    )