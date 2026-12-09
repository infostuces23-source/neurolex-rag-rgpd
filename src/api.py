#le script pour labase vectorielle (chroma) et pour l'API REST (FastAPI) :

#le lancement est depuis le dossier projet-rgpd avec la commande : uvicorn api:app --app-dir src --reload
#puis ouvrir dans le navigateur : http://127.0.0.1:8000/docs

import json
from pathlib import Path
import chromadb
import numpy as np
import httpx
from pydantic import BaseModel
from fastapi import FastAPI
from chunk_embed import vectoriser  #pour réutiliser la fonction de l'etape 3

FICHIER_CHUNKS = Path("data/chunks.json")
FICHIER_VECTEURS = Path("data/embeddings.npy")
DOSSIER_BASE = "data/chroma"  #la base est enregistrée ici sur mon disque
NOM_COLLECTION = "rgpd"

#les reglages de ollama :
OLLAMA = "http://localhost:11434/api/chat" #l'adresse de ollama sur mon ordinateur
LLM = "qwen2.5:3b"
MIN_SCORE = 0.78 #en dessous aucun passage n'est assez proche, on répond direct par (je ne sais pas) sans appeler Qwen 

#1) la base vectorielle :
client = chromadb.PersistentClient(path=DOSSIER_BASE)


def ouvrir_collection():
    """Ouvre la collection (une « table » de la base). On mesure la proximité avec le cosinus."""
    return client.get_or_create_collection(NOM_COLLECTION, metadata={"hnsw:space": "cosine"})


#2) l'API :
app = FastAPI(title="Assistant RGPD", description="Commencez votre recherche !")


@app.post("/index")
def indexer():
    """Pour ranger les passages et leurs vecteurs dans la base Chroma"""
    chunks = json.loads(FICHIER_CHUNKS.read_text(encoding="utf-8"))
    vecteurs = np.load(FICHIER_VECTEURS)

    #on vide la base avant de la remplir pour ne pas avoir les passages en double :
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


 #3) RAG (recherche dans les fiches + réponse unique rédigée par Qwen) pour l'etape 5 :

CONSIGNE = ("Tu es un assistant spécialisé dans le RGPD. "
            "Réponds en français, en 2 à 4 phrases, en utilisant UNIQUEMENT le contexte fourni. "
            "Le contexte peut utiliser d'autres mots que la question "
            "(par exemple « effacement » pour « suppression ») : si un passage répond à la question, "
            "même avec d'autres mots, utilise-le. "
            "Si vraiment aucun passage ne répond, réponds exactement : "
            "« Je ne sais pas d'après les documents. » "
            "Cite les passages utilisés entre crochets, par exemple [2].")
 
 
class Question(BaseModel):
    """Ce que l'interface envoie à /chat : la question et le nombre de passages voulus."""
    question: str
    k: int = 6   #étape 8 : 6 passages au lieu de 4, bon compromis entre qualité de la réponse et rapidité
 
 
def construire_prompt(question, passages):
    """Assemble le message pour Qwen : les passages numérotés, puis la question."""
    contexte = "\n\n".join(
        f"[{i}] ({p['source']}{', page ' + str(p['page']) if p['page'] else ''})\n{p['texte']}"
        for i, p in enumerate(passages, 1))
    return f"Contexte :\n{contexte}\n\nQuestion : {question}"
 
 
@app.post("/chat")
def chat(q: Question):
    """Le chatbot : cherche les passages proches, puis demande à Qwen de rédiger la réponse."""
    passages = [p for p in rechercher(q.question, q.k) if p["score"] >= MIN_SCORE]
    if not passages:
        return {"question": q.question, "reponse": "Je ne sais pas d'après les documents.",
                "sources": []}
 
    r = httpx.post(OLLAMA, timeout=300, json={
        "model": LLM,
        "stream": False, #on attend la réponse complète
        "options": {"temperature": 0}, #0 = réponses stables sans inventer
        "messages": [{"role": "system", "content": CONSIGNE},
                     {"role": "user", "content": construire_prompt(q.question, passages)}],
    })
    r.raise_for_status()
    reponse = r.json()["message"]["content"]
    if "Je ne sais pas" in reponse:  #pas de réponse dans les documents et donc on n'affiche pas de sources
        passages = [] #on n'affiche pas de sources
        reponse = "Je ne sais pas d'après les documents."  #on enlève les numéros de fiches inutiles 
    return {"question": q.question, "reponse": reponse, "sources": passages}