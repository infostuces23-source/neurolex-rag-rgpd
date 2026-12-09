# NeuroLex RAG : Assistant RGPD

Projet : NeuroLex RAG Assistant RGPD
Développeur : Lila Miloudi

## Présentation :

NeuroLex RAG est un assistant conversationnel qui répond aux questions sur le **RGPD** (« les droits des personnes et les obligations des entreprises ») **uniquement à partir d'un corpus de 20 documents officiels**, en **citant ses sources** (fichier et page). Si l'information n'est pas dans les documents, il répond par « Je ne sais pas d'après les documents » au lieu d'inventer.

Le thème a été choisi en lien avec mon alternance dans le secteur bancaire, où la conformité RGPD est un enjeu quotidien.

L'application fonctionne **100 % en local**, avec des outils libres et gratuits : aucun document ni aucune question ne quitte l'ordinateur.

**Corpus :** 20 documents (CNIL, EUR-Lex, CEPD, Service-public, ministère de l'Éducation nationale) dans 4 formats : 8 PDF, 7 pages HTML, 3 DOCX, 2 TXT. La liste complète (lien, date, thème) est dans [`sources.csv`](sources.csv).

## Architecture :

```
documents (data/raw)
   │  1. parse.py        lecture des 4 formats + nettoyage  ──> data/processed/*.json
   ▼
   │  2. chunk_embed.py  découpage en passages + vecteurs    ──> data/chunks.json, data/embeddings.npy
   ▼
   │  3. api.py  /index  rangement dans la base Chroma       ──> data/chroma/
   ▼
question ──> api.py /chat : vecteur de la question ──> 6 passages les plus proches (Chroma)
                          ──> consigne + passages + question ──> LLM local (Ollama) ──> réponse + sources
   ▲
   │  app.py  interface web Streamlit : mode Chat + mode Analyse (graphiques)
```

| Brique | Choix | Pourquoi |
|---|---|---|
| Lecture des documents | pdfplumber, BeautifulSoup, python-docx | Une bibliothèque simple par format ; pdfplumber garde le numéro de page pour citer la source |
| Découpage | Passages de ~500 caractères, chevauchement de 100 | Assez court pour être précis, assez long pour garder le contexte ; le chevauchement évite de couper une phrase importante |
| Embeddings | `intfloat/multilingual-e5-small` (sentence-transformers) | Comprend le français, léger (~470 Mo), tourne sur un ordinateur portable |
| Base vectorielle | Chroma | Simple, locale, sans serveur ; garde le texte, le fichier et la page avec chaque vecteur |
| API | FastAPI + Uvicorn | API REST simple, avec une page de test automatique (`/docs`) |
| LLM | Qwen 2.5 3B via Ollama (température 0) | Mistral 7B testé mais trop lourd pour l'ordinateur ; Qwen 2.5 3B est deux fois plus léger et parle bien français |
| Interface | Streamlit + Plotly | Interface web entièrement en Python ; graphiques interactifs |

## Installation (Windows) :

Prérequis : Python 3.10 ou plus récent, et [Ollama](https://ollama.com/download).

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
ollama pull qwen2.5:3b
```

Sous macOS ou Linux, la 2e ligne devient : `source .venv/bin/activate`.

## Utilisation :

**1. Préparer les données** (une seule fois, ou après un changement de documents) :

```bash
python src/parse.py
python src/chunk_embed.py
```

**2. Lancer l'API** (terminal n°1, à laisser ouvert) :

```bash
uvicorn api:app --app-dir src
```

La première fois, ouvrir http://127.0.0.1:8000/docs puis lancer **POST /index** pour remplir la base (réponse attendue : `"passages_indexes": 3560`).

**3. Lancer l'interface** (terminal n°2) :

```bash
streamlit run src/app.py
```

L'interface s'ouvre sur http://localhost:8501 :
- **💬 Poser une question** : le chat, avec les sources sous chaque réponse, des idées de questions et l'historique des conversations ;
- **📊 Explorer le corpus** : chiffres clés, répartition des formats, mots les plus fréquents, taille des passages.

## Tests et évaluation :

**Tests automatiques** des briques (nettoyage et découpage) :

```bash
pytest -q
```

Résultat : `5 passed`.

**Évaluation sur les 10 questions de validation** (l'API doit être lancée) :

```bash
python src/evaluer.py
```

Le script pose les 10 questions de [`questions_validation.md`](questions_validation.md) et la question piège (« Quelle est la recette de la tarte Tatin ? »), puis enregistre le détail dans `evaluation.md`.

Résultat : 9/10 réponses justes, 7/10 bonnes sources et la question piège réussie. Pour 2 questions (la 5e et la 9e) la réponse est juste mais l'assistant cite un autre document officiel que celui attendu. La seule erreur (la 2e) qui est : Depuis quand le RGPD s'applique-t-il ? vient d'une confusion entre "depuis quand" et "à qui".
Le détail est dans le fichier evaluation.md.

## Limites connues :

- **Synonymes :** le petit modèle d'embedding fait mal le lien entre certains mots différents de même sens (par exemple « suppression » et « effacement »). Augmenter le nombre de passages (6 au lieu de 4) et nettoyer le corpus a amélioré ce cas.
- **Bruit dans le corpus :** certaines pages web contenaient des blocs d'interface (« ajouter aux favoris », formulaire d'avis, listes de liens), retirés dans `parse.py` ; les PDF gardent quelques en-têtes répétés.
- **Seuil de score :** les questions hors sujet obtiennent des scores proches des bonnes questions (environ 0,82 contre 0,88), donc le seuil seul ne suffit pas : c'est la consigne donnée au LLM qui l'empêche d'inventer.
- **Pas de mémoire de conversation :** chaque question est traitée seule ; une question de suite (« et qui doit en nommer un ? ») n'est pas comprise.
- **Documents anciens :** 3 documents datent de 2017-2018 ; les grands principes du RGPD n'ont pas changé, mais certains détails peuvent être dépassés.

## Pistes d'amélioration :

- Combiner la recherche par le sens et une recherche par mots-clés (BM25) pour mieux gérer les synonymes.
- Ajouter un reranker (bge-reranker) pour reclasser les passages trouvés.
- Permettre les questions de suite en tenant compte de l'historique de la conversation.
- Tester des modèles plus puissants (bge-m3, LLM plus gros) sur un ordinateur plus puissant.

## Structure du projet :

```
projet-rgpd/
├── data/
│   ├── raw/                 les 20 documents d'origine
│   ├── processed/           le texte extrait (un JSON par document)
│   ├── chunks.json          les passages et leurs métadonnées
│   └── embeddings.npy       les vecteurs des passages
├── src/
│   ├── parse.py             étape 2 : lecture et nettoyage
│   ├── chunk_embed.py       étape 3 : découpage et vectorisation
│   ├── api.py               étapes 4-5 : base Chroma, API, RAG
│   ├── app.py               étapes 6-7 : interface chat et analyse
│   ├── analyse.py           étape 7 : indicateurs et graphiques
│   ├── style.py             habillage visuel de l'interface
│   └── evaluer.py           étape 8 : évaluation des 10 questions
├── tests/test_pipeline.py   étape 8 : tests automatiques
├── .streamlit/config.toml   couleurs de l'interface
├── questions_validation.md  les 10 questions de validation
├── sources.csv              la liste des 20 sources
├── requirements.txt         les bibliothèques à installer
└── README.md
```