"""Fabrique les salles visitables : python3 outils/blender/salles.py <dossier de sortie> [noms…]
(--reprendre : garder la dernière cuisson et ne refaire que les réglages)
Puis : godot --headless --path . -s outils/salles/ranger_salles.gd -- <dossier de sortie> [noms…]

Chaque salle est posée comme dans le jeu : la porte sur le mur x = 0, x vers le fond, z sur le côté.
Réglages de la cuisson : `cible` est la lumière moyenne voulue sur les murs et le sol le jour, `cible_lampes` celle que
donnent les lampes seules ; l'atelier règle l'exposition tout seul."""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import atelier  # noqa: E402
import boutiques  # noqa: E402
import demeures  # noqa: E402
import grandes_salles  # noqa: E402

SALLES = {
    # nom : (fonction, points d'image par mètre, réglages de la cuisson)
    "boulangerie": (boutiques.boulangerie, 11.0, {}),
    "librairie": (boutiques.librairie, 11.0, dict(cible=0.52)),
    "cafe": (boutiques.cafe, 11.0, {}),
    "fleuriste": (boutiques.fleuriste, 11.0, {}),
    "epicerie": (boutiques.epicerie, 11.0, {}),
    "boutique": (boutiques.boutique_habits, 11.0, {}),
    "jeux": (boutiques.jeux, 11.0, {}),
    "mangas": (boutiques.mangas, 11.0, {}),
    "guet": (boutiques.guet, 11.0, {}),
    "logis": (demeures.logis, 9.0, dict(cible=0.42, cible_lampes=0.32, teinte=0.40)),
    "gueridon": (demeures.gueridon_prologue, 30.0, {}),
    "coupe": (demeures.coupe_du_roi, 30.0, {}),
    "chapelle": (demeures.chapelle, 7.0, dict(cible=0.38, cible_lampes=0.32)),
    "apocalypse": (demeures.galerie, 7.0, dict(cible_lampes=0.34, fond=0.03)),
    "cathedrale": (grandes_salles.cathedrale, 4.0, dict(cible=0.34, cible_lampes=0.34, teinte=0.6)),
    "theatre": (grandes_salles.theatre, 7.0, dict(cible_lampes=0.32)),
    "rideau_theatre": (grandes_salles.rideau_theatre, 14.0, {}),
    **{"public_%d" % g: (lambda s, g=g: grandes_salles.spectateur(s, g), 10.0, dict(cible=0.42, cible_lampes=0.42)) for g in range(len(grandes_salles.PUBLIC))},
}


def fabriquer(nom, dossier, echantillons, reprendre=False):
    fonction, densite, reglages = SALLES[nom]
    t = time.time()
    s = atelier.Atelier(nom, densite)
    s.reprendre = reprendre
    fonction(s)
    t1 = time.time()
    s.cuire(dossier, echantillons=echantillons, **reglages)
    print("%s : modelée en %.0f s, cuite en %.0f s" % (nom, t1 - t, time.time() - t1), flush=True)


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    ech = next((int(a.split("=")[1]) for a in sys.argv if a.startswith("--ech=")), 96)
    for nom in args[1:] or SALLES:
        fabriquer(nom, args[0], ech, "--reprendre" in sys.argv)
