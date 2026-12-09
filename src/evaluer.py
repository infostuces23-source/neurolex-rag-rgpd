#le script pour poser automatiquement les 10 questions de validation au chatbot :

#Pour chaque question on vérifie :
#la réponse : est ce que la rep contient le mot attendu ??
#la source : le bon document fait-il partie des sources renvoyées ??

#ensuite le résultat est affiché et enregistré dans evaluation.md

#le lancement est depuis le dossier projet-rgpd avec la commande : python src/evaluer.py

from datetime import datetime
from pathlib import Path
import requests

API_CHAT = "http://127.0.0.1:8000/chat"

#donc le plan est : la question | les mots acceptés dans la réponse | le document source attendu
QUESTIONS = [
    ("Que veut dire RGPD ?", ["règlement général"], "02_cnil_guide_tpe_pme.pdf"),
    ("Depuis quand le RGPD s'applique-t-il ?", ["25 mai 2018"], "06_cnil_guide_sous_traitant.pdf"),
    ("C'est quoi une donnée personnelle ?", ["identifi"], "02_cnil_guide_tpe_pme.pdf"),
    ("Est-ce que je peux demander à une entreprise de supprimer mes données ?",
     ["effacement"], "19_cnil_guide_dev_droits_personnes.txt"),
    ("Combien de temps une entreprise a-t-elle pour répondre à une demande d'exercice des droits ?",
     ["un mois", "1 mois"], "01_rgpd_texte_officiel.pdf"),
    ("Que veut dire DPO ?", ["délégué"], "03_cnil_guide_dpo.pdf"),
    ("En combien de temps faut-il signaler une fuite de données à la CNIL ?",
     ["72"], "11_cnil_notifier_violation.htm"),
    ("À quel âge un jeune peut-il accepter seul l'utilisation de ses données en France ?",
     ["15 ans", "quinze"], "17_men_consignes_rgpd_inscription_ecole.docx"),
    ("Combien de temps peut-on garder les coordonnées d'un prospect qui ne répond jamais ?",
     ["3 ans", "trois ans"], "20_cnil_guide_dev_durees_conservation.txt"),
    ("Combien de sanctions la CNIL a-t-elle prononcées en 2025 ?",
     ["83"], "12_cnil_bilan_sanctions_2025.htm"),
]
QUESTION_PIEGE = "Quelle est la recette de la tarte Tatin ?"


def demander(question):
    """Envoie la question à l'API et renvoie la réponse et la liste des fichiers sources."""
    r = requests.post(API_CHAT, json={"question": question, "k": 6}, timeout=300)
    r.raise_for_status()
    donnees = r.json()
    return donnees["reponse"], [s["source"] for s in donnees["sources"]]


def main():
    lignes = ["| N° | Question | Réponse du chatbot | Réponse juste | Bonne source |",
              "|---|---|---|---|---|"]
    bonnes_reponses = bonnes_sources = 0

    for numero, (question, mots, source_attendue) in enumerate(QUESTIONS, start=1):
        print(f"Question {numero}/10 : {question}")
        reponse, sources = demander(question)
        reponse_ok = any(mot in reponse.lower() for mot in mots)
        source_ok = source_attendue in sources
        bonnes_reponses += reponse_ok
        bonnes_sources += source_ok
        print(f"   -> {reponse[:120]}")
        print(f"   réponse {'OK' if reponse_ok else 'NON'} | source {'OK' if source_ok else 'NON'}\n")
        lignes.append(f"| {numero} | {question} | {reponse.replace(chr(10), ' ')} | "
                      f"{'✅' if reponse_ok else '❌'} | {'✅' if source_ok else '❌'} |")

    #je mets ici ma question piège, ici le chatbot doit dire qu'il ne sait pas sans citer une source :
    reponse, sources = demander(QUESTION_PIEGE)
    piege_ok = "je ne sais pas" in reponse.lower() and not sources
    print(f"Question piège : {reponse}  -> {'OK' if piege_ok else 'NON'}")

    resume = (f"**Réponses justes : {bonnes_reponses}/10 — Bonnes sources : {bonnes_sources}/10 — "
              f"Question piège (tarte Tatin) : {'réussie ✅' if piege_ok else 'ratée ❌'}**")
    print("\n" + resume.replace("**", ""))

    contenu = (f"# Évaluation du chatbot ({datetime.now():%d/%m/%Y %H:%M})\n\n{resume}\n\n"
               + "\n".join(lignes)
               + f"\n\nQuestion piège : « {QUESTION_PIEGE} » → « {reponse} »\n")
    Path("evaluation.md").write_text(contenu, encoding="utf-8")
    print("Résultats enregistrés dans evaluation.md")


if __name__ == "__main__":
    main()