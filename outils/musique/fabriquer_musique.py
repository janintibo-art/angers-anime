"""Joue et enregistre les airs du jeu (airs.py) en .ogg.

    python3 outils/musique/fabriquer_musique.py sons/airs
    python3 outils/musique/fabriquer_musique.py sons/airs --banques /chemin/des/banques promenade nuit

Sans --banques, les instruments sont calculés ; avec, ce sont de vrais enregistrements CC0 (voir LISEZ_MOI.txt).
"""
import argparse
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lutherie as L  # noqa: E402
import studio as S  # noqa: E402
from airs import AIRS  # noqa: E402


def faire(quoi):
    nom, dossier, racine, cache, qualite = quoi
    t = time.time()
    atelier = L.Atelier(racine, cache)
    y = AIRS[nom](atelier)
    chemin = os.path.join(dossier, nom + ".ogg")
    S.ecrire(chemin, y, qualite)
    return "%-12s %6.1f s  %6.1f LUFS  %5d Ko  en %.0f s   vrais : %d" % (nom, len(y) / S.SR, S.force_sonore(y), os.path.getsize(chemin) // 1024, time.time() - t, len(atelier.vrais()))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("dossier")
    p.add_argument("noms", nargs="*")
    p.add_argument("--banques", default="")
    p.add_argument("--cache", default="/tmp/lutherie")
    p.add_argument("--qualite", type=float, default=3.5)
    p.add_argument("--mains", type=int, default=3)
    o = p.parse_args()
    os.makedirs(o.dossier, exist_ok=True)
    noms = o.noms or list(AIRS)
    with ProcessPoolExecutor(o.mains) as equipe:
        for ligne in equipe.map(faire, [(n, o.dossier, o.banques, o.cache, o.qualite) for n in noms]):
            print(ligne, flush=True)
