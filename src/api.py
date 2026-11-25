#le script pour labase vectorielle (Chroma) et pour l'API REST (FastAPI) :

#le lancement est depuis le dossier projet-rgpd avec la commande : uvicorn api:app --app-dir src --reload
#puis ouvrir dans le navigateur : http://127.0.0.1:8000/docs

import json
from pathlib import Path
import chromadb
import numpy as np
from fastapi import FastAPI
from chunk_embed import vectoriser  #pour réutiliser la fonction de l'etape 3

FICHIER_CHUNKS = Path("data/chunks.json")
FICHIER_VECTEURS = Path("data/embeddings.npy")
DOSSIER_BASE = "data/chroma"  #la base est enregistrée ici sur mon disque
NOM_COLLECTION = "rgpd"

#1) la base vectorielle :
client = chromadb.PersistentClient(path=DOSSIER_BASE)


def ouvrir_collection():
    """Ouvre la collection (une « table » de la base). On mesure la proximité avec le cosinus."""
    return client.get_or_create_collection(NOM_COLLECTION, metadata={"hnsw:space": "cosine"})


#2) l'API :
app = FastAPI(title="NeuroLex RAG", description="Assistant RGPD — recherche dans le corpus")


@app.post("/index")
def indexer():
    """Range les passages et leurs vecteurs (créés à l'étape 3) dans la base Chroma."""
    chunks = json.loads(FICHIER_CHUNKS.read_text(encoding="utf-8"))
    vecteurs = np.load(FICHIER_VECTEURS)

    #on vide la base avant de la remplir pour ne pas avoir les passages en double
    try:
        client.delete_collection(NOM_COLLECTION)
    except Exception:
        pass   #c'est pass car la base n'existait pas encore du coup y'a rien à vider
    collection = ouvrir_collection()

    #on ajoute les passages par paquets de 500
    for i in range(0, len(chunks), 500):
        paquet = chunks[i:i + 500]
        collection.add(
            ids=[c["id"] for c in paquet],
            embeddings=vecteurs[i:i + 500].tolist(),
            documents=[c["texte"] for c in paquet],
            #chroma n'accepte pas "None" du coup on met 0 quand il n'y a pas de page. c le cas de (HTML, Word, TXT)
            metadatas=[{"source": c["source"], "page": c["page"] or 0, "format": c["format"]}
                       for c in paquet],
        )
    return {"passages_indexes": collection.count()}


def rechercher(question, k=5):
    """Renvoie les k passages de la base les plus proches (par le sens) de la question."""
    vecteur = vectoriser([question], "query: ")[0]
    resultat = ouvrir_collection().query(query_embeddings=[vecteur.tolist()], n_results=k)
    passages = []
    for texte, meta, distance in zip(resultat["documents"][0], resultat["metadatas"][0],
                                     resultat["distances"][0]):
        passages.append({
            "texte": texte,
            "source": meta["source"],
            "page": meta["page"] or None,
            "score": round(1 - distance, 3), #distance cosinus -> score de similarité
        })
    return passages


@app.get("/search")
def search(question: str, k: int = 5):
    """Recherche sémantique : les passages les plus proches de la question."""
    return {"question": question, "passages": rechercher(question, k)}