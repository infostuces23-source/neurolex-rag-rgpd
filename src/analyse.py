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

#ici je mets tous les mots trop courants en fr qui ne disent rien du thème genre des mots vides :
MOTS_VIDES = set("""
alors aussi autre autres avant avec avoir cela celle celles celui cette ceux chaque comme comment
dans depuis donc dont elle elles encore entre être fait faire leur leurs lors mais même moins
notamment nous plus pour quand quel quelle quelles quels sans selon sera sont sous tous tout toute
toutes très vous votre vos ainsi afin article articles peut doit doivent cas lorsque ceci etc
était également page pages peuvent celles avez être nbsp https www point points dont mise
""".split())


#1) Mesurer : charger les données dans des tableaux pandas 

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


#2) Visualiser : un graphique par question posée au corpus 

def graphique_formats(documents):
    """Camembert : le corpus est-il varié, ou presque tout en PDF ?"""
    repartition = documents["format"].value_counts().reset_index()
    repartition.columns = ["format", "documents"]
    return px.pie(repartition, names="format", values="documents", hole=0.4,
                  title="Répartition des 20 documents par format")


def graphique_mots(documents):
    """Barres : les mots dominants collent-ils au thème du RGPD ?"""
    mots = mots_frequents(documents["texte"])
    fig = px.bar(mots, x="occurrences", y="mot", orientation="h",
                 title="Les 15 mots les plus fréquents du corpus")
    fig.update_layout(yaxis={"categoryorder": "total ascending"})  
    return fig


def graphique_tailles(passages):
    """Histogramme : les passages ont-ils une taille régulière, proche de 500 caractères ?"""
    return px.histogram(passages, x="taille", nbins=30,
                        title="Taille des passages (en caractères)",
                        labels={"taille": "Nombre de caractères du passage"})