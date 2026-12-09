#script pour styler mon interface en CSS :
#le script app.py l'utilise avec st.markdown(CSS, unsafe_allow_html=True)

VERT = "#00915A"  #page principale
VERT_FONCE = "#006A4E"  #barre de gauche et titres
VERT_CLAIR = "#E8F5EE"  #l'arriere plan 

CSS = f"""
<style>
/* ---------- Page ---------- */
.block-container {{ padding-top: 2rem; max-width: 900px; }}
header[data-testid="stHeader"] {{ background: transparent; }}

/* ---------- Bandeau du haut ---------- */
.bandeau {{
    background: linear-gradient(120deg, {VERT_FONCE} 0%, {VERT} 100%);
    color: white; padding: 1.6rem 2rem; border-radius: 18px; margin-bottom: 1.5rem;
    box-shadow: 0 6px 18px rgba(0, 106, 78, 0.25);
}}
.bandeau h1 {{ color: white; font-size: 2rem; margin: 0; padding: 0; }}
.bandeau p {{ color: #DFF3E8; margin: 0.4rem 0 0 0; font-size: 1rem; }}

/* ---------- Barre de gauche ---------- */
section[data-testid="stSidebar"] {{
    background: linear-gradient(180deg, {VERT_FONCE} 0%, #00543D 100%);
}}
section[data-testid="stSidebar"] p,
section[data-testid="stSidebar"] label,
section[data-testid="stSidebar"] span,
section[data-testid="stSidebar"] h1,
section[data-testid="stSidebar"] h2,
section[data-testid="stSidebar"] h3,
section[data-testid="stSidebar"] summary {{ color: white !important; }}
section[data-testid="stSidebar"] hr {{ border-color: rgba(255, 255, 255, 0.25); }}
section[data-testid="stSidebar"] .stButton > button {{
    background: transparent; color: white; border: 1px solid rgba(255, 255, 255, 0.6);
    border-radius: 20px; width: 100%;
}}
section[data-testid="stSidebar"] .stButton > button:hover {{ background: white; color: {VERT_FONCE}; }}
section[data-testid="stSidebar"] .stButton > button p {{ color: inherit !important; }}

/* ---------- Boutons (questions exemples) ---------- */
.stButton > button {{
    border-radius: 20px; border: 1.5px solid {VERT}; color: {VERT_FONCE};
    background: white; transition: all 0.2s;
}}
.stButton > button:hover {{ background: {VERT}; color: white; border-color: {VERT}; }}

/* ---------- Bulles de discussion ---------- */
[data-testid="stChatMessage"] {{
    border-radius: 16px; padding: 0.8rem 1rem; margin-bottom: 0.6rem;
    border: 1px solid #E3ECE7; background: white;
}}

/* ---------- Cartes de chiffres (mode Analyse) ---------- */
[data-testid="stMetric"] {{
    background: white; border-left: 6px solid {VERT}; border-radius: 12px;
    padding: 0.8rem 1rem; box-shadow: 0 2px 8px rgba(0, 0, 0, 0.06);
}}
[data-testid="stMetricValue"] {{ color: {VERT_FONCE}; }}

/* ---------- Cartes des sources ---------- */
.source {{
    background: {VERT_CLAIR}; border-radius: 10px; padding: 0.7rem 0.9rem; margin-bottom: 0.6rem;
}}
.source .titre {{ font-weight: 600; color: {VERT_FONCE}; }}
.source .extrait {{ font-size: 0.85rem; color: #4A5A55; margin-top: 0.3rem; }}
.badge {{
    display: inline-block; background: {VERT}; color: white; font-size: 0.7rem; font-weight: 600;
    padding: 0.1rem 0.5rem; border-radius: 8px; margin-right: 0.4rem;
}}

/* ---------- Carte d'accueil ---------- */
.accueil {{
    background: {VERT_CLAIR}; border-radius: 16px; padding: 1.2rem 1.4rem; margin-bottom: 1rem;
}}
.accueil b {{ color: {VERT_FONCE}; }}
</style>
"""


def bandeau(titre, sous_titre):
    """Le bandeau vert en haut de chaque page."""
    return f'<div class="bandeau"><h1>{titre}</h1><p>{sous_titre}</p></div>'