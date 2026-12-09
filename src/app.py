#Le script pour l'interface de chat créee avec Streamlit

#cette interface envoie la question à l'API (porte /chat) et affiche la réponse avec ses sources.
#le lancement se fait depuis le dossier projet-rgpd dans un 2e terminal avec la commande : streamlit run src/app.py
#(l'API doit être déjà lancée dans le 1er terminal)


import html
import json
from datetime import datetime
from pathlib import Path

import requests
import streamlit as st

from style import CSS, bandeau

API = "http://127.0.0.1:8000"   
DOSSIER_CONVERSATIONS = Path("data/conversations") #j'enregistre les conversations ici

QUESTIONS_EXEMPLES = [
    "Que veut dire DPO ?",
    "En combien de temps faut-il signaler une fuite de données ?",
    "Quelles sont les conditions d'un consentement valable ?",
    "Qu'est-ce que le droit à l'effacement ?",
]

#1) réglages de la page et habillage :
st.set_page_config(page_title="Assistant RGPD", page_icon="🛡️", layout="centered")
st.markdown(CSS, unsafe_allow_html=True)


def api_en_ligne():
    """Vérifie rapidement si le guichet (l'API) est ouvert."""
    try:
        return requests.get(f"{API}/docs", timeout=1).ok
    except requests.exceptions.RequestException:
        return False


#j'utilise un fichier JSON pour chaque conversation enregistrée :

def nouvelle_conversation():
    """Démarre une conversation vide, avec un identifiant basé sur la date et l'heure."""
    st.session_state.conv_id = datetime.now().strftime("%Y%m%d-%H%M%S")
    st.session_state.messages = []


def sauvegarder_conversation():
    """Enregistre la conversation en cours dans data/conversations/<identifiant>.json."""
    DOSSIER_CONVERSATIONS.mkdir(parents=True, exist_ok=True)
    titre = next(m["content"] for m in st.session_state.messages if m["role"] == "user")
    fichier = DOSSIER_CONVERSATIONS / f"{st.session_state.conv_id}.json"
    fichier.write_text(json.dumps({"titre": titre, "messages": st.session_state.messages},
                                  ensure_ascii=False, indent=1), encoding="utf-8")


def lister_conversations():
    """Les conversations enregistrées, de la plus récente à la plus ancienne."""
    if not DOSSIER_CONVERSATIONS.exists():
        return []
    fichiers = sorted(DOSSIER_CONVERSATIONS.glob("*.json"), reverse=True)
    return [(f.stem, json.loads(f.read_text(encoding="utf-8"))) for f in fichiers]


#Streamlit relance tout le fichier à chaque action du coup je garde la discussion dans session_state :
if "conv_id" not in st.session_state:
    nouvelle_conversation()


#2) la barre à gauche de la page :
with st.sidebar:
    st.markdown("## 🛡️ Assistant RGPD")
    st.caption("Vos données, vos droits, en clair.")
    st.divider()

    mode = st.radio("Navigation", ["💬 Poser une question", "📊 Explorer le corpus"],
                    label_visibility="collapsed")
    st.divider()

    #ici je regarde si le moteur (API + IA) est allumé ou pas :
    if api_en_ligne():
        st.markdown("🟢 **Moteur connecté**")
    else:
        st.markdown("🔴 **Moteur arrêté**")
        st.caption("Lancez : `uvicorn api:app --app-dir src`")

    with st.expander("⚙️ Réglages"):
        k = st.slider("Nombre de passages consultés", min_value=1, max_value=8, value=6,
                      help="Combien de passages des documents sont donnés à l'IA pour répondre.")
    if st.button("➕ Nouvelle conversation"):
        nouvelle_conversation()
        st.rerun()

    #je met ici les questions exemples pour qu'elles restent disponibles à tout moment :
    with st.expander("💡 Idées de questions"):
        for exemple in QUESTIONS_EXEMPLES:
            if st.button(exemple, key=f"idee_{exemple}"):
                st.session_state.question_exemple = exemple
                st.rerun()

    #je mets ici les anciennes conversations : 
    st.markdown("### 🕘 Historique")
    conversations = lister_conversations()
    if not conversations:
        st.caption("Aucune conversation enregistrée pour l'instant.")
    for conv_id, conv in conversations[:8]:
        actuelle = "▸ " if conv_id == st.session_state.conv_id else ""
        if st.button(f"{actuelle}{conv['titre'][:38]}", key=f"conv_{conv_id}"):
            st.session_state.conv_id = conv_id
            st.session_state.messages = conv["messages"]
            st.rerun()

    st.divider()
    st.markdown("### À propos")
    st.caption("Projet NeuroLex RAG réalisé par **Lila Miloudi**, M1 IID, Université Paris 8. "
               "Alternante chez BNP Paribas : la conformité RGPD est un enjeu quotidien en banque.")
    st.caption("🔒 100 % local : aucune donnée ne quitte l'ordinateur. "
               "Modèles : multilingual-e5-small (recherche) et Qwen 2.5 (rédaction).")


#3) Mode Analyse (étape 7) :
if mode == "📊 Explorer le corpus":
    from analyse import (charger_documents, charger_passages,
                         graphique_formats, graphique_mots, graphique_tailles)

    st.markdown(bandeau("📊 Explorer le corpus",
                        "Une vue d'ensemble des 20 documents officiels utilisés par l'assistant."),
                unsafe_allow_html=True)
    documents = charger_documents()
    passages = charger_passages()

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Documents", len(documents))
    col2.metric("Formats", documents["format"].nunique())
    col3.metric("Passages", f"{len(passages):,}".replace(",", " "))
    col4.metric("Taille moyenne", f"{int(passages['taille'].mean())} car.")

    st.subheader("Le corpus est-il varié ?")
    st.plotly_chart(graphique_formats(documents), use_container_width=True)
    st.caption("Quatre formats différents : l'outil sait lire des PDF, des pages web, "
               "des fichiers Word et du texte brut.")

    st.subheader("De quoi parlent les documents ?")
    st.plotly_chart(graphique_mots(documents), use_container_width=True)
    st.caption("Les mots dominants (données, traitement, responsable, protection, consentement…) "
               "confirment que le corpus est bien centré sur le RGPD.")

    st.subheader("Le découpage est-il régulier ?")
    st.plotly_chart(graphique_tailles(passages), use_container_width=True)
    st.caption("Presque tous les passages font près de 500 caractères : seul le dernier passage "
               "de chaque page est plus court. Le découpage fonctionne bien.")
    st.stop()   # on s'arrête ici : le chat ne s'affiche pas en mode Analyse


#4) Mode Chat (étape 6) :
st.markdown(bandeau("🛡️ Assistant RGPD",
                    "Posez vos questions sur la protection des données personnelles. "
                    "Je réponds à partir de 20 documents officiels (CNIL, Union européenne…) "
                    "et je cite toujours mes sources."),
            unsafe_allow_html=True)

def afficher_sources(sources):
    """Affiche, sous une réponse, un bloc dépliable avec une carte par source."""
    if not sources:
        return
    with st.expander(f"📄 Voir les {len(sources)} sources utilisées"):
        for i, s in enumerate(sources, start=1):
            extension = Path(s["source"]).suffix.lstrip(".").upper()
            fmt = "HTML" if extension == "HTM" else extension
            page = f" · page {s['page']}" if s["page"] else ""
            extrait = html.escape(s["texte"][:280])
            st.markdown(
                f'<div class="source"><span class="badge">{fmt}</span>'
                f'<span class="titre">[{i}] {html.escape(s["source"])}</span>{page}'
                f' · pertinence {round(s["score"] * 100)} %'
                f'<div class="extrait">« {extrait}… »</div></div>',
                unsafe_allow_html=True)


#Je pose une nouvelle question soit tapée dans la case ou je la choisie parmi les exemples sachant que la case de saisie reste toujours en bas de la page, même si on la crée ici
question = st.chat_input("Posez votre question sur le RGPD…")
if "question_exemple" in st.session_state:
    question = st.session_state.pop("question_exemple")

#pour que l'écran d'accueil doit etre affiché tant que la conversation est vide et qu'aucune question n'est en cours :
if not st.session_state.messages and not question:
    st.markdown('<div class="accueil">👋 <b>Bonjour !</b> Je suis un assistant spécialisé dans le RGPD. '
                'Je cherche la réponse dans mes documents, je vous l\'explique simplement, '
                'et je vous indique le document et la page. Si l\'information n\'y est pas, '
                'je vous le dis honnêtement.<br><br><b>Essayez une de ces questions :</b></div>',
                unsafe_allow_html=True)
    colonnes = st.columns(2)
    for i, exemple in enumerate(QUESTIONS_EXEMPLES):
        if colonnes[i % 2].button(exemple, use_container_width=True):
            st.session_state.question_exemple = exemple
            st.rerun()

#je réaffiche toute la discussion déjà passée :
AVATARS = {"user": "🧑‍💼", "assistant": "🛡️"}
for message in st.session_state.messages:
    with st.chat_message(message["role"], avatar=AVATARS[message["role"]]):
        st.markdown(message["content"])
        afficher_sources(message.get("sources", []))

if question:
    st.session_state.messages.append({"role": "user", "content": question})
    with st.chat_message("user", avatar=AVATARS["user"]):
        st.markdown(question)

    with st.chat_message("assistant", avatar=AVATARS["assistant"]):
        with st.spinner("Je cherche dans les documents…"):
            try:
                r = requests.post(f"{API}/chat", json={"question": question, "k": k}, timeout=300)
                r.raise_for_status()
                donnees = r.json()
                reponse, sources = donnees["reponse"], donnees["sources"]
            except requests.exceptions.ConnectionError:
                reponse = ("⚠️ Le moteur ne répond pas. Lancez-le d'abord dans un autre terminal : "
                           "`uvicorn api:app --app-dir src`")
                sources = []
            except Exception as erreur:
                reponse, sources = f"⚠️ Une erreur est survenue : {erreur}", []
        st.markdown(reponse)
        afficher_sources(sources)

    st.session_state.messages.append({"role": "assistant", "content": reponse, "sources": sources})
    sauvegarder_conversation() #j'enregistre apres chaque réponse