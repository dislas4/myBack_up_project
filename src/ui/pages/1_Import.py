import streamlit as st
from pathlib import Path

from src.ui.components.styles import inject_css, info_card, kpi
from src.ui.components import api_client as api


st.set_page_config(page_title='Import · MyBakup', page_icon='📤', layout='wide')
inject_css()

st.markdown('# 📤 Importer un document')
st.markdown(
    '<p style="color:#64748B; margin-top:-8px; font-size:14px;">'
    'PDF natif ou scanné · 20 Mo maximum · Données synthétiques recommandées'
    '</p>',
    unsafe_allow_html=True,
)

# --- API health ---
try:
    h = api.health()
    st.success(f'API connectée · status = {h["status"]}', icon='✅')
except Exception as e:
    st.error(f'API non joignable sur http://localhost:8000 · {e}')
    st.stop()

st.markdown('---')

# ============================================================
# UPLOAD
# ============================================================
col_main, col_side = st.columns([2, 1])

with col_main:
    st.markdown('### 1. Sélectionner un fichier')
    up = st.file_uploader(
        'Glissez-déposez votre PDF ici',
        type=['pdf'],
        label_visibility='collapsed',
        key='uploader_widget',
    )

    if up:
        st.markdown(
            f'''
            <div class="info-card" style="margin-top:16px; border-left:4px solid #FF7A00;">
                <h4>📄 {up.name}</h4>
                <p>{len(up.getvalue()) / 1024:.1f} Ko · prêt à être envoyé</p>
            </div>
            ''',
            unsafe_allow_html=True,
        )

with col_side:
    st.markdown('### Options')
    use_llm = st.checkbox(
        'Utiliser le LLM',
        value=False,
        help='Nécessite une clé OpenAI configurée dans .env',
    )
    st.caption('Sans LLM, l\'extraction se fait par règles (regex).')

    st.markdown('')
    info_card('Astuce', 'Les PDFs dans data/synthetic sont parfaits pour tester.', '💡')

# ============================================================
# ACTION — avec reset complet
# ============================================================
st.markdown('---')

if up:
    c1, c2 = st.columns([1, 3])
    with c1:
        go = st.button('Envoyer le document', type='primary', use_container_width=True)

    if go:
        with st.spinner('Upload en cours...'):
            try:
                # RESET COMPLET de la session precedente
                for k in ['doc_id', 'doc_name', 'data', 'source', 'use_llm', 'pricing']:
                    st.session_state.pop(k, None)

                result = api.upload(up.getvalue(), up.name)

                # Nouveau document
                st.session_state['doc_id'] = result['document_id']
                st.session_state['doc_name'] = up.name
                st.session_state['use_llm'] = use_llm

                st.success(f'Document envoyé · ID : `{result["document_id"]}`')
                st.balloons()
            except Exception as e:
                st.error(f'Erreur upload : {e}')
else:
    st.info('Aucun fichier sélectionné. Choisis un PDF pour continuer.')

# ============================================================
# DOCUMENT PRÊT
# ============================================================
if st.session_state.get('doc_id'):
    st.markdown('---')
    st.markdown('### Document prêt')

    c1, c2, c3 = st.columns([3, 1, 1])
    with c1:
        st.markdown(
            f'''
            <div class="info-card" style="border-left:4px solid #10B981;">
                <h4>📄 {st.session_state.get("doc_name", "document.pdf")}</h4>
                <p>ID : <code>{st.session_state["doc_id"]}</code></p>
            </div>
            ''',
            unsafe_allow_html=True,
        )
    with c2:
        st.write('')
        if st.button('Passer à l\'extraction →', type='primary', use_container_width=True):
            st.switch_page('pages/2_Extraction.py')
    with c3:
        st.write('')
        if st.button('🗑 Réinitialiser', use_container_width=True):
            for k in ['doc_id', 'doc_name', 'data', 'source', 'use_llm', 'pricing']:
                st.session_state.pop(k, None)
            st.rerun()

# ============================================================
# PDFs DISPONIBLES
# ============================================================
st.markdown('---')
st.markdown('### 📁 PDFs de test disponibles')
st.caption('Données synthétiques conformes RGPD.')

samples = sorted(Path('data/synthetic').glob('*.pdf'))
if samples:
    cols = st.columns(min(len(samples), 4))
    for i, p in enumerate(samples[:8]):
        with cols[i % 4]:
            st.markdown(
                f'''
                <div class="info-card" style="text-align:center;">
                    <div style="font-size:32px;">📄</div>
                    <p style="font-weight:600; color:#1E3A8A; margin-top:8px; font-size:12px;">
                        {p.name}
                    </p>
                    <p style="font-size:11px; color:#94A3B8;">
                        {p.stat().st_size / 1024:.0f} Ko
                    </p>
                </div>
                ''',
                unsafe_allow_html=True,
            )
else:
    st.warning('Aucun PDF trouvé. Lance `python scripts\\generate_synthetic_pdfs.py`')