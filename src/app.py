#Le script pour l'interface de chat créee avec Streamlit

#cette interface envoie la question à l'API (porte /chat) et affiche la réponse avec ses sources.
#le lancement se fait depuis le dossier projet-rgpd dans un 2e terminal
#l'API étant déjà lancée avec la commande : streamlit run src/app.py

import requests
import streamlit as st

API_CHAT = "http://127.0.0.1:8000/chat"   

#1) l'en-tete de la page :
st.set_page_config(page_title="Assistant RGPD", page_icon="📚")
st.title("📚 Assistant RGPD")
st.caption("Assistant RGPD : je réponds uniquement à partir de 20 documents officiels, "
           "et je cite mes sources.")

#ici je pourrais faire le choix entre le mode chat et le mode analyse :
mode = st.sidebar.radio("Mode", ["💬 Chat", "📊 Analyse du corpus"])

if mode == "📊 Analyse du corpus":
    from analyse import (charger_documents, charger_passages,
                         graphique_formats, graphique_mots, graphique_tailles)
    documents = charger_documents()
    passages = charger_passages()

    # 3 chiffres clés en haut de la page :
    col1, col2, col3 = st.columns(3)
    col1.metric("Documents", len(documents))
    col2.metric("Passages indexés", len(passages))
    col3.metric("Taille moyenne d'un passage", f"{int(passages['taille'].mean())} car.")

    # 3 graphiques interactifs :
    st.plotly_chart(graphique_formats(documents), use_container_width=True)
    st.plotly_chart(graphique_mots(documents), use_container_width=True)
    st.plotly_chart(graphique_tailles(passages), use_container_width=True)
    st.stop()   #je m'arrete ici et le chat ne s'affiche pas en mode analyse

#reglage dans la barre de gauche pour dire à l'ai combien de fiches on lui donne :
k = st.sidebar.slider("Nombre de passages utilisés (K)", min_value=1, max_value=8, value=4)

#2) la mémoire de la conversation :

#streamlit relance tout le fichier à chaque action du coup je doit garder la discussion dans un fichier sinon je perd tout à chaque question : 
if "messages" not in st.session_state:
    st.session_state.messages = []


def afficher_sources(sources):
    """Affiche, sous une réponse, un bloc dépliable avec les sources utilisées."""
    if not sources:
        return
    with st.expander(f"📄 Sources ({len(sources)})"):
        for i, s in enumerate(sources, start=1):
            page = f", page {s['page']}" if s["page"] else ""
            st.markdown(f"**[{i}] {s['source']}{page}** — proximité : {s['score']:.2f}")
            st.caption(s["texte"][:300] + "…")


#je réaffiche toute la discussion déjà passée :
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])
        afficher_sources(message.get("sources", []))

#3) une nouvelle question :
question = st.chat_input("Posez votre question sur le RGPD…")

if question:
    #j'affiche la question de l'utilisateur et on la garde en mémoire :
    st.session_state.messages.append({"role": "user", "content": question})
    with st.chat_message("user"):
        st.markdown(question)

    #je demande la réponse a l'API :
    with st.chat_message("assistant"):
        with st.spinner("Je cherche dans les documents…"):
            try:
                r = requests.post(API_CHAT, json={"question": question, "k": k}, timeout=300)
                r.raise_for_status()
                donnees = r.json()
                reponse, sources = donnees["reponse"], donnees["sources"]
            except requests.exceptions.ConnectionError:
                reponse = ("⚠️ L'API ne répond pas. Lancez-la d'abord dans un autre terminal : "
                           "`uvicorn api:app --app-dir src`")
                sources = []
            except Exception as erreur:
                reponse, sources = f"⚠️ Une erreur est survenue : {erreur}", []
        st.markdown(reponse)
        afficher_sources(sources)

    st.session_state.messages.append({"role": "assistant", "content": reponse, "sources": sources})