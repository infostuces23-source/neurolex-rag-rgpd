#le script pour découper les textes en passages et les transformer en vecteurs :

#les entrées sont  : les fichiers JSON de data/processed (créés par le script parse.py)
#les sorties sont  : un fichier json dans data donc data/chunks.json  -> les passages + leurs métadonnées (source, page et format)
#data/embeddings.npy -> un vecteur (une étiquette) par passage (meme ordre que chunks.json)
#le lancement est depuis le dossier projet-rgpd avec la commande : python src/chunk_embed.py
 
import json
from pathlib import Path
 
import numpy as np
 
DOSSIER_PROCESSED = Path("data/processed")
FICHIER_CHUNKS = Path("data/chunks.json")
FICHIER_VECTEURS = Path("data/embeddings.npy")
 
TAILLE = 500           #la taille d'un passage en caractères
CHEVAUCHEMENT = 100    #le nombre de caractères repris du passage précédent (fin de chaque passage est le début du passage suivant)
MODELE = "intfloat/multilingual-e5-small"   #le modele d'embedding multilingue 
 
 
#1) le découpage (chunking) :
 
def decouper(texte, taille=TAILLE, chevauchement=CHEVAUCHEMENT):
    """Découpe un texte en passages d'environ `taille` caractères qui se chevauchent.
    On coupe de préférence sur un espace pour ne pas couper un mot en deux."""
    passages = []
    debut = 0
    while debut < len(texte):
        fin = min(debut + taille, len(texte))
        if fin < len(texte):
            espace = texte.rfind(" ", debut, fin)   #le dernier espace avant la limite
            if espace > debut:
                fin = espace
        passage = texte[debut:fin].strip()
        if len(passage) >= 30:   #on ignore les miettes de quelques mots
            passages.append(passage)
        if fin >= len(texte):
            break
        #On recule un peu pour que le passage suivant reprenne la fin de celui-ci (chevauchement) en démarrant au début d'un mot
        nouveau_debut = fin - chevauchement
        espace = texte.find(" ", nouveau_debut, fin)
        if espace != -1:
            nouveau_debut = espace + 1
        debut = max(nouveau_debut, debut + 1)
    return passages
 
 
def creer_chunks():
    """Lit tous les JSON de data/processed et renvoie la liste des passages avec leurs métadonnées."""
    chunks = []
    for fichier in sorted(DOSSIER_PROCESSED.glob("*.json")):
        doc = json.loads(fichier.read_text(encoding="utf-8"))
        for page in doc["pages"]:
            for passage in decouper(page["texte"]):
                chunks.append({
                    "id": f"{doc['source']}#{len(chunks)}",
                    "texte": passage,
                    "source": doc["source"],
                    "page": page["page"],  #le numéro de page (None si ce n'est pas un PDF)
                    "format": doc["format"],
                })
    return chunks
 
 
#2) la vectorisation (embeddings) :
 
_modele = None  #le modele est chargé une seule fois au premier appel
 
 
def vectoriser(textes, prefixe):
    """Transforme une liste de textes en vecteurs avec le modèle d'embedding.
    Le modèle e5 demande un préfixe : "passage: " pour les documents, "query: " pour les questions."""
    global _modele
    if _modele is None:
        from sentence_transformers import SentenceTransformer
        _modele = SentenceTransformer(MODELE)   #il est téléchargé automatiquement la première fois
    return _modele.encode([prefixe + t for t in textes], batch_size=32,
                          normalize_embeddings=True, show_progress_bar=len(textes) > 1)
 
 
#3) le programme principal :

def main():
    chunks = creer_chunks()
    tailles = [len(c["texte"]) for c in chunks]
    print(f"{len(chunks)} passages créés (taille moyenne : {sum(tailles) // len(tailles)} caractères)")
 
    print("Vectorisation en cours (quelques minutes la première fois)...")
    vecteurs = vectoriser([c["texte"] for c in chunks], "passage: ")
    print(f"Chaque passage est devenu un vecteur de {vecteurs.shape[1]} nombres")
 
    FICHIER_CHUNKS.write_text(json.dumps(chunks, ensure_ascii=False, indent=1), encoding="utf-8")
    np.save(FICHIER_VECTEURS, vecteurs)
    print(f"Sauvegardé : {FICHIER_CHUNKS} et {FICHIER_VECTEURS}")
 
    #petit test de recherche par le sens : quels passages sont les plus proches d'une question ?
    question = "En combien de temps faut-il signaler une fuite de données à la CNIL ?"
    vecteur_question = vectoriser([question], "query: ")[0]
    scores = vecteurs @ vecteur_question  #similarité cosinus (les vecteurs sont normalisés)
    print(f"\nTest — question : {question}")
    for i in np.argsort(scores)[::-1][:3]: #les 3 meilleurs scores
        c = chunks[i]
        print(f"  score {scores[i]:.2f} | {c['source']} (page {c['page']}) : {c['texte'][:120]}...")
 
 
if __name__ == "__main__":
    main()
 