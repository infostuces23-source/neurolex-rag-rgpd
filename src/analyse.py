#le script pour les indicateurs et les graphiques sur le corpus :

#ce fichier ne peut pas se lancer tout seul mais genre la page de chat (app.py) l'utilise pour son onglet Analyse
#du coup il lit les fichiers déjà créés aux étapes 2 et 3 dans data/processed/*.json et data/chunks.json


import json
import re
from collections import Counter
from pathlib import Path

import pandas as pd
import plotly.express as px

DOSSIER_PROCESSED = Path("data/processed")
FICHIER_CHUNKS = Path("data/chunks.json")

# Mots trop courants en français, qui ne disent rien du thème (« mots vides »)
MOTS_VIDES = set("""
alors aussi autre autres avant avec avoir cela celle celles celui cette ceux chaque comme comment
dans depuis donc dont elle elles encore entre être fait faire leur leurs lors mais même moins
notamment nous plus pour quand quel quelle quelles quels sans selon sera sont sous tous tout toute
toutes très vous votre vos ainsi afin article articles peut doit doivent cas lorsque ceci etc
était également page pages peuvent celles avez être nbsp https www point points dont mise
""".split())


# ---------- 1. Mesurer : charger les données dans des tableaux pandas ----------

def charger_documents():
    """Un tableau avec une ligne par document : nom, format, nombre de caractères."""
    lignes = []
    for fichier in sorted(DOSSIER_PROCESSED.glob("*.json")):
        doc = json.loads(fichier.read_text(encoding="utf-8"))
        lignes.append({"document": doc["source"], "format": doc["format"].upper(),
                       "caracteres": doc["nb_caracteres"],
                       "texte": " ".join(p["texte"] for p in doc["pages"])})
    return pd.DataFrame(lignes)


def charger_passages():
    """Un tableau avec une ligne par passage (fiche) : source, format, taille."""
    chunks = json.loads(FICHIER_CHUNKS.read_text(encoding="utf-8"))
    return pd.DataFrame([{"source": c["source"], "format": c["format"].upper(),
                          "taille": len(c["texte"])} for c in chunks])


def mots_frequents(textes, nombre=15):
    """Les mots les plus fréquents du corpus (sans les mots vides ni les mots de moins de 4 lettres)."""
    compteur = Counter()
    for texte in textes:
        mots = re.findall(r"[a-zàâçéèêëîïôûùüÿœ]+", texte.lower())
        compteur.update(m for m in mots if len(m) >= 4 and m not in MOTS_VIDES)
    return pd.DataFrame(compteur.most_common(nombre), columns=["mot", "occurrences"])


# ---------- 2. Visualiser : un graphique par question posée au corpus ----------

VERTS = ["#006A4E", "#00915A", "#4CB88A", "#A8DCC1"]   # même palette que l'interface


def mise_en_forme(fig):
    """Même style pour tous les graphiques : fond blanc, police lisible, marges réduites."""
    fig.update_layout(template="plotly_white", font={"size": 14},
                      margin={"l": 10, "r": 10, "t": 30, "b": 10}, title=None)
    return fig


def graphique_formats(documents):
    """Camembert : le corpus est-il varié, ou presque tout en PDF ?"""
    repartition = documents["format"].value_counts().reset_index()
    repartition.columns = ["format", "documents"]
    fig = px.pie(repartition, names="format", values="documents", hole=0.5,
                 color_discrete_sequence=VERTS)
    fig.update_traces(textinfo="label+value", textfont_size=15)
    return mise_en_forme(fig)


def graphique_mots(documents):
    """Barres : les mots dominants collent-ils au thème du RGPD ?"""
    mots = mots_frequents(documents["texte"])
    fig = px.bar(mots, x="occurrences", y="mot", orientation="h",
                 color="occurrences", color_continuous_scale=["#A8DCC1", "#006A4E"],
                 labels={"occurrences": "Nombre d'apparitions", "mot": ""})
    fig.update_layout(yaxis={"categoryorder": "total ascending"},   # le plus fréquent en haut
                      coloraxis_showscale=False, height=480)
    return mise_en_forme(fig)


def graphique_tailles(passages):
    """Histogramme : les passages ont-ils une taille régulière, proche de 500 caractères ?"""
    fig = px.histogram(passages, x="taille", nbins=25, color_discrete_sequence=["#00915A"],
                       labels={"taille": "Nombre de caractères du passage"})
    fig.update_layout(yaxis_title="Nombre de passages", bargap=0.1)
    return mise_en_forme(fig)