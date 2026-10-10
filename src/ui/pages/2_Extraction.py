import json
import streamlit as st

from src.ui.components.styles import inject_css, legal_banner
from src.ui.components import api_client as api


st.set_page_config(page_title='Extraction · MyBakup', page_icon='🔍', layout='wide')
inject_css()


SECTIONS = [
    {
        'key': 'assure',
        'title': '👤 Assuré',
        'path': ['assure'],
        'fields': [
            ('nom', 'Nom de famille', 'Ex : DUPONT', True),
            ('prenom', 'Prénom', 'Ex : Jean', True),
            ('numero_assure', 'Numéro d\'assuré', 'Ex : AXA-2026-0042', True),
            ('date_naissance', 'Date de naissance', 'Ex : 15/03/1985', False),
            ('email', 'Email', 'Ex : jean.dupont@email.com', False),
            ('telephone', 'Téléphone', 'Ex : +33 6 12 34 56 78', False),
            ('adresse', 'Adresse', 'Ex : 12 rue de la Paix, 75002 Paris', False),
        ],
    },
    {
        'key': 'contrat',
        'title': '📋 Contrat',
        'path': [],
        'fields': [
            ('assureur', 'Assureur / Assisteur', 'Ex : AXA Assurances Voyage', True),
            ('type_contrat', 'Type de contrat', 'Ex : Voyage international', True),
            ('date_debut', 'Date de début', 'Ex : 01/01/2026', True),
            ('date_fin', 'Date de fin', 'Ex : 31/12/2026', True),
            ('numero_contrat', 'Numéro de contrat', 'Ex : MBK-2026-0042', False),
            ('zone', 'Zone géographique', 'Ex : Monde entier', False),
        ],
    },
]


def _get_field(data, path, key):
    node = data
    for p in path:
        node = node.setdefault(p, {})
    if key not in node or not isinstance(node.get(key), dict):
        node[key] = {'valeur': None, 'confiance': 0.0, 'statut': 'absent'}
    return node[key]


def _badge(conf):
    if conf >= 0.85:
        return '#10B981', 'FIABLE'
    if conf >= 0.75:
        return '#2563EB', 'OK'
    if conf >= 0.5:
        return '#F59E0B', 'À VALIDER'
    if conf > 0:
        return '#EF4444', 'FAIBLE'
    return '#94A3B8', 'ABSENT'


def render_field_label(label, conf, required):
    color, badge_text = _badge(conf)
    star = ' <span style="color:#EF4444; font-weight:700;">*</span>' if required else ''
    st.markdown(
        f'''
        <div style="margin-bottom:4px; font-size:13px; color:#1E3A8A; font-weight:600;">
            {label}{star}
            <span style="background:{color}15; color:{color}; padding:2px 8px;
                         border-radius:6px; font-size:10px; font-weight:700;
                         margin-left:6px; letter-spacing:0.03em;">
                {conf:.2f} · {badge_text}
            </span>
        </div>
        ''',
        unsafe_allow_html=True,
    )


# ============================================================
# Header
# ============================================================
st.markdown('# 🔍 Extraction & Validation')
st.markdown(
    '<p style="color:#64748B; margin-top:-8px; font-size:14px;">'
    'Vérifiez, corrigez ou complétez les informations extraites. '
    'Les champs marqués <span style="color:#EF4444; font-weight:700;">*</span> sont obligatoires.'
    '</p>',
    unsafe_allow_html=True,
)

if not st.session_state.get('doc_id'):
    st.warning('Aucun document importé. Va sur la page **Import** pour commencer.')
    if st.button('→ Aller à l\'Import', type='primary'):
        st.switch_page('pages/1_Import.py')
    st.stop()

doc_id = st.session_state['doc_id']
doc_name = st.session_state.get('doc_name', 'document.pdf')
use_llm = st.session_state.get('use_llm', False)

st.markdown('---')

c1, c2, c3, c4 = st.columns([3, 1, 1, 1])
with c1:
    st.markdown(
        f'**{doc_name}**  \n'
        f'<span style="color:#64748B; font-size:12px;">ID : `{doc_id}`</span>',
        unsafe_allow_html=True,
    )
with c2:
    st.metric('Mode', 'LLM' if use_llm else 'Règles')
with c3:
    st.metric('État', 'Extrait' if st.session_state.get('data') else 'En attente')
with c4:
    st.metric('Source', st.session_state.get('source', '—').upper())

if not st.session_state.get('data'):
    st.markdown('---')
    st.markdown('### Lancer l\'extraction')
    st.caption('Cette étape peut prendre 10 à 30 secondes selon le mode.')

    if st.button('▶ Démarrer l\'extraction', type='primary', use_container_width=False):
        with st.spinner('Extraction en cours...'):
            try:
                r = api.extract(doc_id, use_llm)
                st.session_state['data'] = r['data']
                st.session_state['source'] = r['source']
                st.rerun()
            except Exception as e:
                st.error(f'Erreur extraction : {e}')
    st.stop()

data = st.session_state['data']
source = st.session_state.get('source', 'native')

st.markdown('---')
st.markdown(f'### Résultat · source = `{source}`')

# ============================================================
# Légende
# ============================================================
st.markdown(
    '''
    <div style="display:flex; flex-wrap:wrap; gap:20px; padding:12px 16px;
                background:#F8FAFC; border:1px solid #E5E7EB; border-radius:10px;
                font-size:12px; margin-bottom:20px;">
        <span><b style="color:#EF4444;">*</b> Obligatoire</span>
        <span><span style="color:#10B981;">●</span> Fiable ≥ 0.85</span>
        <span><span style="color:#2563EB;">●</span> OK ≥ 0.75</span>
        <span><span style="color:#F59E0B;">●</span> À valider ≥ 0.5</span>
        <span><span style="color:#EF4444;">●</span> Faible</span>
        <span><span style="color:#94A3B8;">●</span> Absent</span>
    </div>
    ''',
    unsafe_allow_html=True,
)

# ============================================================
# FORMULAIRE ÉDITABLE — version corrigée
# ============================================================
edited = {}
total_fields = 0
low_conf_fields = 0
required_total = 0
required_missing = 0

for section in SECTIONS:
    st.markdown(f'### {section["title"]}')

    cols = st.columns(2)
    for i, (key, label, placeholder, required) in enumerate(section['fields']):
        fv = _get_field(data, section['path'], key)
        conf = fv.get('confiance', 0)
        current = fv.get('valeur')
        current_str = str(current) if current not in (None, '') else ''

        total_fields += 1
        if conf < 0.75:
            low_conf_fields += 1
        if required:
            required_total += 1
            if not current_str.strip():
                required_missing += 1

        with cols[i % 2]:
            # Label custom au-dessus (accepte HTML)
            render_field_label(label, conf, required)
            # Input SANS label (label_visibility collapsed)
            new_val = st.text_input(
                label=label,
                value=current_str,
                placeholder=placeholder,
                key=f'input_{section["key"]}_{key}',
                label_visibility='collapsed',
            )
            st.markdown('<div style="height:10px;"></div>', unsafe_allow_html=True)

        edited[(section['key'], key)] = new_val

    st.markdown('')

# ============================================================
# KPI
# ============================================================
st.markdown('---')
st.markdown('### 📊 État du formulaire')

c1, c2, c3, c4 = st.columns(4)
with c1:
    st.metric('Champs totaux', total_fields)
with c2:
    st.metric('Obligatoires', required_total)
with c3:
    st.metric('Fiables', f'{total_fields - low_conf_fields} / {total_fields}')
with c4:
    st.metric(
        'Obligatoires manquants',
        required_missing,
        delta='à corriger' if required_missing > 0 else 'tout est bon',
        delta_color='inverse' if required_missing > 0 else 'normal',
    )

if required_missing > 0:
    st.warning(f'⚠ {required_missing} champ(s) obligatoire(s) encore vide(s).')
else:
    st.success('✅ Tous les champs obligatoires sont renseignés.')

# ============================================================
# Actions
# ============================================================
st.markdown('---')

c1, c2, c3 = st.columns([1, 1, 2])
with c1:
    save = st.button('💾 Enregistrer', type='primary', use_container_width=True)
with c2:
    reset = st.button('↺ Réinitialiser', use_container_width=True)
with c3:
    st.caption('Les modifications sont enregistrées dans la session.')

if reset:
    st.session_state.pop('data', None)
    st.rerun()

if save:
    updated = 0
    missing_required = []

    for (section_key, field_key), new_value in edited.items():
        section = next(s for s in SECTIONS if s['key'] == section_key)
        field_def = next(f for f in section['fields'] if f[0] == field_key)
        is_required = field_def[3]

        node = data
        for p in section['path']:
            node = node.setdefault(p, {})

        fv = node.setdefault(field_key, {'valeur': None, 'confiance': 0.0, 'statut': 'absent'})
        old = fv.get('valeur')
        old_str = str(old) if old not in (None, '') else ''
        new_clean = new_value.strip()

        if is_required and not new_clean:
            missing_required.append(field_def[1])

        if new_clean != old_str:
            fv['valeur'] = new_clean or None
            fv['confiance'] = 1.0 if new_clean else 0.0
            fv['statut'] = 'extrait' if new_clean else 'absent'
            updated += 1

    if missing_required:
        st.error(
            '❌ Champs obligatoires vides : ' + ', '.join(missing_required)
        )
    else:
        st.session_state['data'] = data
        st.success(f'✅ {updated} champ(s) mis à jour.')
        st.rerun()

# ============================================================
# Garanties
# ============================================================
garanties = data.get('garanties', [])
if garanties:
    st.markdown('---')
    st.markdown(f'### 🛡 Garanties détectées ({len(garanties)})')

    for i, g in enumerate(garanties):
        with st.expander(f'**{g.get("nom", f"Garantie {i+1}")}**', expanded=False):
            c1, c2 = st.columns(2)
            with c1:
                pl = g.get('plafond') or {}
                st.metric('Plafond', f'{pl.get("valeur", "—")} {pl.get("devise", "")}')
            with c2:
                fr = g.get('franchise') or {}
                st.metric('Franchise', f'{fr.get("valeur", "—")} {fr.get("devise", "")}')

            exclusions = g.get('exclusions', [])
            if exclusions:
                st.markdown('**Exclusions :**')
                for ex in exclusions:
                    st.markdown(f'- {ex}')

# ============================================================
# JSON
# ============================================================
st.markdown('---')
with st.expander('📋 Voir le JSON complet'):
    st.json(data)
    st.download_button(
        '⬇ Télécharger le JSON',
        data=json.dumps(data, ensure_ascii=False, indent=2, default=str),
        file_name=f'{doc_id}.json',
        mime='application/json',
    )

# ============================================================
# Navigation
# ============================================================
st.markdown('---')
c1, c2 = st.columns([1, 1])
with c1:
    if st.button('← Nouveau document', use_container_width=True):
        for k in ['doc_id', 'doc_name', 'data', 'source', 'use_llm', 'pricing']:
            st.session_state.pop(k, None)
        st.switch_page('pages/1_Import.py')
with c2:
    if st.button('Calculer le tarif →', type='primary', use_container_width=True):
        st.switch_page('pages/3_Tarification.py')