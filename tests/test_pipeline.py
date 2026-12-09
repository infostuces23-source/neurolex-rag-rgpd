#le script pour les tests automatiques des briques (nettoyage et découpage) :

#le lancement se fait depuis le dossier projet-rgpd avec la commande : pytest -q

import sys
from pathlib import Path

#chemin pour trouver les scripts parse.py et chunk_embed.py :
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))   

from parse import clean
from chunk_embed import decouper


def test_clean_cesure():
    assert clean("pho-\ntovoltaïque") == "photovoltaïque"


def test_clean_espaces_multiples():
    assert clean("20   GW") == "20 GW"


def test_clean_lignes_vides():
    assert clean("fin.\n\n\n\nsuite") == "fin.\n\nsuite"


def test_decoupage_taille_et_chevauchement():
    texte = "Phrase numéro un. " * 60
    passages = decouper(texte, taille=200, chevauchement=50)
    assert len(passages) > 1  #cad le texte a bien été coupé
    assert all(len(p) <= 200 for p in passages) #cad aucun passage trop long
    assert passages[1].split()[0] in passages[0] #cad le passage 2 reprend la fin du passage 1


def test_decoupage_texte_vide():
    assert decouper("") == []