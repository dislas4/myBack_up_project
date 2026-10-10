import streamlit as st
from pathlib import Path

from src.config import settings
from src.ui.components.styles import (
    inject_css, hero, kpi, step, info_card, legal_banner,
)


st.set_page_config(
    page_title='MyBakup · Insurance Parser',
    page_icon='🛡️',
    layout='wide',
    initial_sidebar_state='expanded',
)

inject_css()

# ============================================================
# HERO
# ============================================================
hero(
    badge_text='MYBAKUP · PROJET P1',
    title='Insurance Guarantee Parser',
    subtitle=(
        'Extraction intelligente des garanties d\'assurance voyage. '
        'Importez un PDF, obtenez un JSON structuré, validez les zones d\'incertitude.'
    ),
)

# ============================================================
# KPIs
# ============================================================
st.markdown('## Configuration')

c1, c2, c3, c4 = st.columns(4)
with c1:
    kpi('Modèle LLM', settings.LLM_MODEL.split('-')[0].upper(), settings.LLM_PROVIDER, '🤖')
with c2:
    kpi('Seuil validation', f'{settings.CONFIDENCE_THRESHOLD:.2f}', 'confiance minimum', '🎯')
with c3:
    kpi('Langues OCR', settings.OCR_LANG.replace('+', ' · '), 'supportées', '🌐')
with c4:
    kpi('Taille max', f'{settings.MAX_FILE_SIZE_MB} Mo', 'par PDF', '📄')

# ============================================================
# WORKFLOW
# ============================================================
st.markdown('## Comment ça marche ?')

s1, s2, s3, s4 = st.columns(4)
with s1:
    step(1, 'Import du PDF', 'Déposez un contrat natif ou scanné. Détection auto du type.')
with s2:
    step(2, 'Extraction IA', 'OCR si nécessaire, puis LLM + règles. Sortie JSON stricte.')
with s3:
    step(3, 'Validation', 'Score de confiance par champ. Correction humaine si < seuil.')
with s4:
    step(4, 'Tarif indicatif', 'Reste à charge estimé selon les garanties détectées.')

# ============================================================
# ACTIVITÉ
# ============================================================
st.markdown('## Activité')

samples = list(Path('data/synthetic').glob('*.pdf'))
processed_dir = Path('data/processed')
processed = list(processed_dir.glob('*.json')) if processed_dir.exists() else []

a1, a2, a3 = st.columns(3)
with a1:
    kpi('PDFs disponibles', str(len(samples)), 'dans data/synthetic', '📁')
with a2:
    kpi('Extractions faites', str(len(processed)), 'dans data/processed', '✅')
with a3:
    rate = f'{(len(processed) / len(samples) * 100):.0f}%' if samples else '—'
    kpi('Taux de traitement', rate, 'sur les PDFs de test', '📈')

# ============================================================
# ACTIONS RAPIDES
# ============================================================
st.markdown('## Démarrer')

g1, g2, g3 = st.columns(3)

with g1:
    info_card('Importer un document', 'Upload d\'un PDF pour extraction automatique.', '📤')
    st.write('')
    if st.button('Importer un PDF', type='primary', use_container_width=True, key='go_import'):
        st.switch_page('pages/1_Import.py')

with g2:
    info_card('Traiter une extraction', 'Visualiser, valider ou corriger les champs.', '🔍')
    st.write('')
    if st.button('Ouvrir l\'extraction', use_container_width=True, key='go_extract'):
        st.switch_page('pages/2_Extraction.py')

with g3:
    info_card('Calculer un tarif', 'Aperçu du reste à charge voyageur.', '💰')
    st.write('')
    if st.button('Calculer le tarif', use_container_width=True, key='go_price'):
        st.switch_page('pages/3_Tarification.py')

# ============================================================
# GARDE-FOU
# ============================================================
st.markdown('---')
legal_banner()

st.markdown(
    '<p style="text-align:center; color:#94A3B8; font-size:12px; margin-top:24px;">'
    'MyBakup · ESIEE IT · Projet M1 IA & Data · 2026-2027'
    '</p>',
    unsafe_allow_html=True,
)