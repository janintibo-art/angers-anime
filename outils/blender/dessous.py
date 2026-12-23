"""Fabrique le dessous d'Angers : python3 outils/blender/dessous.py <dossier de sortie> [noms…] [--ech=64] [--reprendre] [--liste]
Puis : godot --headless --path . -s outils/dessous/ranger_dessous.gd -- <dossier de sortie> [noms…]

Un morceau par tronçon de galerie (g_…), par regard (r_…) et par salle (s_…). Tous partagent la même exposition
(galeries.EXPOSITIONS) : c'est ce qui rend les coutures invisibles."""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import atelier  # noqa: E402
import galeries  # noqa: E402

REGLAGES = dict(fond=0.030, ao=0.62, ao_portee=0.9, teinte=0.62, rebonds=3)


def fabriquer(nom, u, dossier, echantillons, reprendre):
    t = time.time()
    s = atelier.Atelier(nom, 8.0 if u[0] == "galerie" else 9.0)
    s.reprendre = reprendre
    s.expositions = galeries.EXPOSITIONS
    galeries.monter(s, u)
    durs = galeries.ecrire_sol(s, dossier)
    t1 = time.time()
    s.cuire(dossier, echantillons=echantillons, **REGLAGES)
    print("%s : modelé en %.0f s, cuit en %.0f s, %d triangles solides" % (nom, t1 - t, time.time() - t1, durs), flush=True)


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    ech = next((int(a.split("=")[1]) for a in sys.argv if a.startswith("--ech=")), 64)
    tout = galeries.unites()
    if "--liste" in sys.argv:
        print("\n".join(tout))
        sys.exit()
    for nom in args[1:] or tout:
        fabriquer(nom, tout[nom], args[0], ech, "--reprendre" in sys.argv)
