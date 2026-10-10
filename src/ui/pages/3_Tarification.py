import streamlit as st
import pandas as pd

from src.ui.components.styles import inject_css, kpi, legal_banner, info_card, ORANGE
from src.ui.components import api_client as api


st.set_page_config(page_title='Tarification · MyBakup', page_icon='💰', layout='wide')
inject_css()

st.markdown('# 💰 Tarif indicatif voyageur')
st.markdown(
    '<p style="color:#64748B; margin-top:-8px; font-size:14px;">'
    'Estimation du reste à charge selon les garanties extraites'
    '</p>',
    unsafe_allow_html=True,
)

# ============================================================
# CHECK DATA
# ============================================================
data = st.session_state.get('data')
if not data:
    st.warning('Aucune extraction disponible. Commence par importer un document.')
    if st.button('→ Aller à l\'Import', type='primary'):
        st.switch_page('pages/1_Import.py')
    st.stop()

garanties = data.get('garanties', [])

if not garanties:
    st.warning('⚠ Aucune garantie détectée dans ce document.')
    st.markdown(
        '<p style="color:#64748B; font-size:13px;">'
        'Astuce : active le <b>mode LLM</b> à l\'import pour une meilleure extraction des garanties.'
        '</p>',
        unsafe_allow_html=True,
    )

    # On propose une garantie par défaut pour tester
    st.markdown('---')
    st.markdown('### 🧪 Mode test avec garanties simulées')
    st.caption('Utilise une garantie fictive pour tester le calculateur.')

    if st.button('Utiliser une garantie fictive', use_container_width=False):
        st.session_state['data']['garanties'] = [
            {
                'nom': 'Frais médicaux',
                'plafond': {'valeur': 100000, 'devise': 'EUR'},
                'franchise': {'valeur': 0, 'devise': 'EUR'},
            },
            {
                'nom': 'Rapatriement sanitaire',
                'plafond': {'valeur': 50000, 'devise': 'EUR'},
                'franchise': {'valeur': 0, 'devise': 'EUR'},
            },
        ]
        st.rerun()

    st.stop()

st.markdown('---')

# ============================================================
# GARANTIES
# ============================================================
st.markdown(f'### 🛡 Garanties disponibles ({len(garanties)})')

cols = st.columns(min(len(garanties), 3))
for i, g in enumerate(garanties):
    pl = g.get('plafond') or {}
    fr = g.get('franchise') or {}
    with cols[i % 3]:
        st.markdown(
            f'''
            <div class="info-card" style="margin-bottom:12px;">
                <h4>{g.get("nom")}</h4>
                <p style="margin-bottom:4px;">Plafond : <b>{pl.get("valeur", "—")} {pl.get("devise", "")}</b></p>
                <p>Franchise : <b>{fr.get("valeur", "—")} {fr.get("devise", "")}</b></p>
            </div>
            ''',
            unsafe_allow_html=True,
        )

st.markdown('---')

# ============================================================
# SCÉNARIO
# ============================================================
st.markdown('### 🧳 Scénario du voyageur')
st.caption('Estime les frais que le voyageur pourrait engager.')

c1, c2, c3 = st.columns(3)
with c1:
    frais_med = st.number_input(
        'Frais médicaux (€)',
        min_value=0.0, value=1500.0, step=100.0,
        key='input_frais_med',
    )
with c2:
    rapat = st.number_input(
        'Rapatriement (€)',
        min_value=0.0, value=0.0, step=500.0,
        key='input_rapat',
    )
with c3:
    bagages = st.number_input(
        'Bagages (€)',
        min_value=0.0, value=0.0, step=100.0,
        key='input_bagages',
    )

scenario = {'frais_medicaux': frais_med, 'rapatriement': rapat, 'bagages': bagages}

st.markdown('')

if st.button('Calculer le reste à charge', type='primary', use_container_width=False):
    with st.spinner('Calcul en cours...'):
        try:
            p = api.price(garanties, scenario)
            st.session_state['pricing'] = p
            st.rerun()
        except Exception as e:
            st.error(f'Erreur : {e}')

# ============================================================
# RÉSULTAT
# ============================================================
p = st.session_state.get('pricing')
if p:
    st.markdown('---')
    st.markdown('### 📊 Résultat')

    c1, c2, c3 = st.columns(3)
    with c1:
        kpi('Frais estimés', f'{p["frais_estimes_total"]:.0f} €', 'total voyageur', '💼')
    with c2:
        kpi('Couvert estimé', f'{p["couvert_estime"]:.0f} €', 'remboursement', '✅')
    with c3:
        kpi('Reste à charge', f'{p["reste_a_charge_estime"]:.0f} €', 'à charge voyageur', '💳')

    st.markdown('')
    legal_banner()

    # --- Détail ---
    st.markdown('---')
    st.markdown('### 🔍 Détail par garantie')

    detail = p.get('detail', [])
    if detail:
        df = pd.DataFrame(detail)
        df.columns = ['Garantie', 'Plafond', 'Franchise', 'Montant scénario', 'Remboursé estimé']
        st.dataframe(df, use_container_width=True, hide_index=True)

    # --- Graphique ---
    st.markdown('### 📈 Répartition')
    chart_data = pd.DataFrame(
        {
            'Poste': ['Couvert', 'Reste à charge'],
            'Montant': [p['couvert_estime'], p['reste_a_charge_estime']],
        }
    ).set_index('Poste')
    st.bar_chart(chart_data, use_container_width=True, color=ORANGE)

    # --- Reset ---
    st.markdown('---')
    if st.button('🗑 Effacer le calcul', use_container_width=False):
        st.session_state.pop('pricing', None)
        st.rerun()

# ============================================================
# NAVIGATION
# ============================================================
st.markdown('---')
c1, c2 = st.columns([1, 1])
with c1:
    if st.button('← Retour à l\'extraction', use_container_width=True):
        st.switch_page('pages/2_Extraction.py')
with c2:
    if st.button('🏠 Accueil', use_container_width=True):
        st.switch_page('app.py')