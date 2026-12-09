#Le script pour lire les documents du corpus et pour en extraire un texte propre :

#les entrées sont  : les fichiers de data/raw donc (PDF, HTML, DOCX et TXT)
#les sorties sont  : un fichier JSON par document dans data/processed
#le lancement est depuis le dossier projet-rgpd avec la commande : python src/parse.py
 
import json
import re
from datetime import date
from pathlib import Path
 
import pdfplumber                 #bib pour la lecture des PDF
from bs4 import BeautifulSoup     #bib pour la lecture des pages HTML
import docx                       #bib pour la lecture des fichiers Word 
 
DOSSIER_RAW = Path("data/raw")
DOSSIER_SORTIE = Path("data/processed")
 
 
#1) on nettoie le texte dans les fichiers 
 
def clean(texte):
    """Nettoie un texte extrait : césures, espaces en trop, lignes vides."""
    texte = texte.replace("\xa0", " ")                       #les espaces insécables seront des espaces normaux
    texte = re.sub(r"(\w)-\n(\w)", r"\1\2", texte)           #pour recoller les mots coupés en fin de ligne par exemple (pho-\ntovoltaique) seront : photovoltaique
    texte = re.sub(r"[ \t]+", " ", texte)                    #plusieurs espaces seront un seul espace
    texte = re.sub(r" *\n *", "\n", texte)                   #on enlève les espaces en début et fin de ligne
    texte = re.sub(r"\n{3,}", "\n\n", texte)                 #on enlève les lignes vides
    return texte.strip()
 
 
#2) On rajoute une fonction de lecture par format (soit pour pdf, txt, word ou html) : 

#chaque fonction renvoie une liste de pages : [{"page": numéro, "texte": "..."}]
#et seuls les PDF qui ont de vraies pages mais pour les autres formats on met "page": None

def lire_pdf(chemin):
    pages = []
    with pdfplumber.open(chemin) as pdf:
        for numero, page in enumerate(pdf.pages, start=1):
            lignes = (page.extract_text() or "").split("\n")
            #Numéro de page : une ligne qui ne contient qu'un nombre en haut ou en bas de la page
            if lignes and lignes[-1].strip().isdigit():
                lignes = lignes[:-1]
            if lignes and lignes[0].strip().isdigit():
                lignes = lignes[1:]
            pages.append({"page": numero, "texte": "\n".join(lignes)})
    return pages
 
 
#quelques phrases de l'interface des sites web qui ne servent à rien pour le chatbot :
LIGNES_PARASITES = {"Imprimer l’article", "Partager cette page par courriel",
                    "Diminuer la taille de la police", "Augmenter la taille de la police",
                    "Ajouter à mes favoris", "Partager la page", "Copier le lien", "Lien copié",
                    "Fermer", "Facebook", "X", "Linkedin", "Courriel", "Focus"}
 
 
def lire_html(chemin):
    html = chemin.read_text(encoding="utf-8", errors="replace")
    soup = BeautifulSoup(html, "html.parser")
    #on enlève tout ce qui n'est pas du contenu commes les scripts, styles, menus, boutons, fenêtres, etc : 
    for balise in soup(["script", "style", "nav", "header", "footer", "aside",
                        "form", "noscript", "button", "dialog"]):
        balise.decompose()
    contenu = soup.find("main") or soup.body or soup   #lire le contenu principal de la page
    texte = contenu.get_text("\n")
    #étape 8 (nettoyage) : sur Service-public, le vrai contenu commence à « Vérifié le … »
    #avant cette phrase il y a seulement le bloc « ajouter aux favoris / abonnement » :
    debut = texte.find("Vérifié le")
    if 0 <= debut < 2000:
        texte = texte[debut:]
    #tout ce qui suit ces phrases n'est plus l'article (liste d'autres articles sur la CNIL,
    #formulaire d'avis sur Service-public, listes de liens « Document reference / Texte reference ») :
    for fin in ["Ceci peut également vous intéresser", "Cette page vous a-t-elle été utile",
                "Document reference", "Texte reference"]:
        texte = texte.split(fin)[0]
    lignes = [l for l in texte.split("\n") if l.strip() not in LIGNES_PARASITES]
    return [{"page": None, "texte": "\n".join(lignes)}]
 
 
def lire_docx(chemin):
    document = docx.Document(chemin)
    lignes = [p.text for p in document.paragraphs]
    for tableau in document.tables:  #le texte des tableaux aussi
        for ligne in tableau.rows:
            lignes.append(" | ".join(cellule.text for cellule in ligne.cells))
    return [{"page": None, "texte": "\n".join(lignes)}]
 
 
def lire_txt(chemin):
    return [{"page": None, "texte": chemin.read_text(encoding="utf-8", errors="replace")}]
 
 
LECTEURS = {".pdf": lire_pdf, ".htm": lire_html, ".html": lire_html,
            ".docx": lire_docx, ".txt": lire_txt}
 
 
#3) Le programme principal :
 
def main():
    DOSSIER_SORTIE.mkdir(parents=True, exist_ok=True)
    fichiers = sorted(f for f in DOSSIER_RAW.iterdir() if f.suffix.lower() in LECTEURS)
 
    for fichier in fichiers:
        lecteur = LECTEURS[fichier.suffix.lower()]
        pages = lecteur(fichier)
        pages = [{"page": p["page"], "texte": clean(p["texte"])} for p in pages]
        pages = [p for p in pages if p["texte"]]   #on retire les pages vides
 
        resultat = {
            "source": fichier.name,
            "format": "html" if fichier.suffix.lower() == ".htm" else fichier.suffix.lower().lstrip("."),
            "date_extraction": date.today().isoformat(),
            "nb_caracteres": sum(len(p["texte"]) for p in pages),
            "pages": pages,
        }
        sortie = DOSSIER_SORTIE / (fichier.stem + ".json")
        sortie.write_text(json.dumps(resultat, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"OK  {fichier.name:50} {len(pages):3} page(s)  {resultat['nb_caracteres']:7} caractères")
 
    print(f"\n{len(fichiers)} documents traités -> {DOSSIER_SORTIE}/")
 
 
if __name__ == "__main__":
    main()