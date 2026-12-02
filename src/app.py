#Le script pour l'interface de chat créee avec Streamlit

#cette interface envoie la question à l'API (porte /chat) et affiche la réponse avec ses sources.
#le lancement se fait depuis le dossier projet-rgpd dans un 2e terminal
#l'API étant déjà lancée avec la commande : streamlit run src/app.py

import requests
import streamlit as st

API_CHAT = "http://127.0.0.1:8000/chat"   

#1) l'en-tete de ma page :
st.set_page_config(page_title="Assistant RGPD", page_icon="📚")
st.title("📚 Assistant RGPD")
st.caption("Assistant RGPD : je réponds uniquement à partir de 20 documents officiels, "
           "et je cite mes sources.")

#le réglage dans la barre de gauche pour dire à l'ia combien de fiches il faut utiliser :
k = st.sidebar.slider("Nombre de passages utilisés (K)", min_value=1, max_value=8, value=4)

#2) la mémoire de la conversation :

#j'utilise session_state pour garder la discussion effacée par streamlit à chaque nvlle dsc :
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
    #j'affiche la question que je pose et je la garde en mémoire :
    st.session_state.messages.append({"role": "user", "content": question})
    with st.chat_message("user"):
        st.markdown(question)

    #je demande la réponse à l'api :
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