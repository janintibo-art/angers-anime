"""Écrit dans sons/CREDITS.txt qui a enregistré les vrais bruits du jeu, et pour quoi on s'en sert.

    python3 -I outils/sons/credits.py /chemin/de/FSD50K.metadata sons/CREDITS.txt

Le dossier est celui des fiches de FSD50K (dev_clips_info_FSD50K.json et eval_clips_info_FSD50K.json). Le programme refuse un
enregistrement qui ne serait pas dans le domaine public (CC0) : dans le jeu, tout doit pouvoir être repris par n'importe qui.
Rien n'oblige à citer les auteurs d'un son CC0. On le fait parce que c'est la moindre des choses.
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vrais_sons as V  # noqa: E402

DEBUT = "Les enregistrements, un par un (numéro sur freesound.org, auteur, titre, usage dans le jeu) :"
CC0 = "publicdomain/zero"


def fiches(dossier):
    res = {}
    for part in ("dev", "eval"):
        with open(os.path.join(dossier, "%s_clips_info_FSD50K.json" % part), encoding="utf-8") as f:
            res.update(json.load(f))
    return res


def propre(texte):
    """Un titre de fichier, sans son extension ni rien qui ne s'imprime pas."""
    t = "".join(c for c in texte if c.isprintable()).strip()
    return re.sub(r"\.(wav|mp3|aiff?|ogg|flac|m4a)$", "", t, flags=re.I)[:60]


def liste(dossier):
    infos, lignes = fiches(dossier), []
    for numero, usages in sorted(V.numeros().items()):
        fiche = infos[str(numero)]
        if CC0 not in fiche["license"]:
            sys.exit("Le son %d n'est pas dans le domaine public : %s" % (numero, fiche["license"]))
        lignes.append("- %d, %s, « %s » : %s" % (numero, propre(fiche["uploader"]), propre(fiche["title"]), ", ".join(sorted(usages))))
    return lignes


if __name__ == "__main__":
    dossier, fichier = sys.argv[1], sys.argv[2]
    with open(fichier, encoding="utf-8") as f:
        texte = f.read()
    if DEBUT not in texte:
        sys.exit("%s n'a pas la ligne « %s »" % (fichier, DEBUT))
    lignes = liste(dossier)
    with open(fichier, "w", encoding="utf-8") as f:
        f.write(texte[:texte.index(DEBUT)] + DEBUT + "\n" + "\n".join(lignes) + "\n")
    print("%d enregistrements de %d auteurs" % (len(lignes), len({x.split(", ")[1] for x in lignes})))
