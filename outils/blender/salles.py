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
import baumette  # noqa: E402
import boutiques  # noqa: E402
import cathedrale  # noqa: E402
import chanze  # noqa: E402
import demeures  # noqa: E402
import grandes_salles  # noqa: E402
import logis  # noqa: E402
import logis_ville  # noqa: E402
import maisons_du_roi  # noqa: E402
import monuments  # noqa: E402
import monuments_faubourgs  # noqa: E402
import monuments_palais  # noqa: E402
import monuments_sud  # noqa: E402
import salle_tram_z  # noqa: E402
import squats  # noqa: E402
import tresors  # noqa: E402
import trouvailles  # noqa: E402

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
    # Les logis des amis du roi, et ce qui y bouge pendant les soirées (logis.py).
    "chez_raymonde": (logis.raymonde, 9.0, dict(cible=0.46, cible_lampes=0.34)),
    "chez_hector": (logis.hector, 11.0, dict(cible=0.40, cible_lampes=0.36)),
    "hector_barre": (logis.hector_barre, 30.0, {}),
    "chez_lucien": (logis.lucien, 10.0, dict(cible=0.42, cible_lampes=0.34)),
    "lucien_pigeon": (logis.lucien_pigeon, 30.0, {}),
    "chez_doublure": (logis_ville.doublure, 9.0, dict(cible=0.48, cible_lampes=0.34)),
    "doublure_trait": (logis_ville.doublure_trait, 6.0, {}),
    "doublure_draps": (logis_ville.doublure_draps, 9.0, dict(cible=0.62, cible_lampes=0.46)),
    "chez_violette": (logis_ville.violette, 10.0, dict(cible=0.34, cible_lampes=0.34)),
    "violette_rideau": (logis_ville.violette_rideau, 12.0, {}),
    "chez_achille": (logis_ville.achille, 9.0, dict(cible=0.42, cible_lampes=0.34)),
    "chez_barnabe": (logis_ville.barnabe, 9.0, dict(cible=0.46, cible_lampes=0.36)),
    "barnabe_marcelle": (logis_ville.barnabe_marcelle, 20.0, {}),
    "barnabe_triangle": (logis_ville.barnabe_triangle, 30.0, {}),
    "gueridon": (demeures.gueridon_prologue, 30.0, {}),
    "coupe": (demeures.coupe_du_roi, 30.0, {}),
    "chapelle": (demeures.chapelle, 7.0, dict(cible=0.38, cible_lampes=0.32)),
    "apocalypse": (demeures.galerie, 7.0, dict(cible_lampes=0.34, fond=0.03)),
    "cathedrale": (cathedrale.cathedrale, 4.0, dict(cible=0.34, cible_lampes=0.34, teinte=0.6)),
    "theatre": (grandes_salles.theatre, 7.0, dict(cible_lampes=0.32)),
    "collegiale": (monuments.collegiale, 4.0, dict(cible=0.36, cible_lampes=0.32)),
    "toussaint": (monuments.toussaint, 4.0, dict(cible=0.44, cible_lampes=0.30)),
    "trinite": (monuments.trinite, 4.0, dict(cible=0.36, cible_lampes=0.32)),
    "ronceray": (monuments.ronceray, 4.0, dict(cible=0.40, cible_lampes=0.30)),
    "tour_aubin": (monuments.tour_aubin, 8.0, dict(cible=0.30, cible_lampes=0.36)),
    "pince": (monuments.pince_musee, 9.0, dict(cible=0.44, cible_lampes=0.34)),
    # Le sud, des Ponts-de-Cé à Mûrs-Érigné (monuments_sud.py) : le tour des murs vient du relevé de l'IGN.
    "aubin_pdc": (monuments_sud.aubin_pdc, 5.0, dict(cible=0.38, cible_lampes=0.32)),
    "chateau_pdc": (monuments_sud.chateau_pdc, 9.0, dict(cible=0.40, cible_lampes=0.36)),
    "maurille": (monuments_sud.maurille, 4.0, dict(cible=0.38, cible_lampes=0.32)),
    "erigne": (monuments_sud.erigne, 7.0, dict(cible=0.40, cible_lampes=0.32)),
    "venant": (monuments_sud.venant, 5.0, dict(cible=0.38, cible_lampes=0.32)),
    # Deux grandes maisons sur deux étages (monuments_palais.py), d'après leurs plans publiés.
    "eveche": (monuments_palais.eveche, 6.0, dict(cible=0.38, cible_lampes=0.34)),
    "museum": (monuments_palais.museum, 6.5, dict(cible=0.42, cible_lampes=0.36)),
    # Une chapelle du centre et trois églises de la route du sud (monuments_faubourgs.py), d'après le relevé de l'IGN.
    "esviere": (monuments_faubourgs.esviere, 8.0, dict(cible=0.38, cible_lampes=0.32)),
    "madeleine": (monuments_faubourgs.madeleine, 4.5, dict(cible=0.40, cible_lampes=0.34)),
    "leonard": (monuments_faubourgs.leonard, 4.5, dict(cible=0.40, cible_lampes=0.34)),
    "gemmes": (monuments_faubourgs.gemmes, 5.5, dict(cible=0.40, cible_lampes=0.34)),
    # Les trois maisons du roi René à l'ouest (maisons_du_roi.py) : un manoir de trois étages, une église, un cellier.
    "belligan": (maisons_du_roi.belligan, 6.5, dict(cible=0.42, cible_lampes=0.36)),
    "baumette": (baumette.baumette, 5.5, dict(cible=0.38, cible_lampes=0.34)),
    "chanze": (chanze.chanze, 8.0, dict(cible=0.34, cible_lampes=0.36)),
    # Quête 7 (v59) : l'intérieur du Tram Z, entièrement inventé.
    "tram_z": (salle_tram_z.tram_z, 11.0, dict(cible=0.40, cible_lampes=0.36)),
    "rideau_theatre": (grandes_salles.rideau_theatre, 14.0, {}),
    **squats.SALLES,                             # dix maisons abandonnées, vides : « squat_montee »…
    **trouvailles.SALLES,                        # ce que l'on ramasse dans la rue pour meubler un squat : « t_matelas », « t_canape »…
    **tresors.SALLES,                            # ce que rendent les huit coffres, et le coffre qui parle : « t_maillet »…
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
