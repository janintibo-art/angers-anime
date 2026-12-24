"""D'autres prises des bruits qui reviennent souvent : le papier qu'on froisse, les pièces, la fouille, les coups…

    python3 outils/sons/autres_prises.py sons

On rejoue la recette de fabriquer_sons.py avec un autre hasard, un rien plus vite ou plus lentement. Le bruit d'origine reste
la première prise (papier.ogg) ; les autres s'appellent papier_1, papier_2… et le jeu pioche tout seul (scripts/sons.gd).
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fabriquer_sons as F  # noqa: E402

PRISES = {"papier": 4, "pieces": 4, "fouille": 3, "manger": 3, "tampon": 3, "feuillage": 3, "verre": 2, "prise": 3, "portiere": 2, "poignee": 1, "coup_poing": 3, "coup_lame": 3,
          "coup_mousse": 3, "porte": 2, "fendre": 2, "boire": 1, "saut": 3, "atterrissage": 3, "planche_craque": 2, "planche_grince": 2, "planche_tombe": 1, "meuble_leve": 2,
          "meuble_pose": 3, "bouton": 2, "logis_choc": 3, "logis_craie": 2, "plouf": 1, "hisse": 2, "de": 2, "gras": 1, "glop": 1, "soupe": 1, "pic": 2, "ardoise_fendue": 1, "toc_vitre": 1}


def main(dossier, voulus):
    import sons_des_amis
    import sons_des_fonds
    import sons_des_squats
    import sons_du_dessous
    liste = {nom: (faire, stereo, filtres) for m in (sons_des_amis, sons_des_squats, sons_du_dessous, sons_des_fonds) for nom, faire, stereo, filtres in m.liste()}
    echo = "aecho=0.8:0.6:60|120:0.25|0.15"
    liste.update({
        "papier": (F.papier, False, None), "pieces": (F.pieces, False, None), "fouille": (F.fouille, False, None), "manger": (F.manger, False, None), "tampon": (F.tampon, False, None),
        "feuillage": (F.feuillage, False, None), "verre": (F.verre, False, None), "prise": (F.prise, False, None), "coup_poing": (F.coup_poing, False, None),
        "coup_lame": (F.coup_lame, False, None), "coup_mousse": (F.coup_mousse, False, None), "porte": (F.porte, False, echo), "fendre": (F.fendre, False, None),
        "boire": (F.boire, False, None), "bouton": (F.bouton, False, None), "hisse": (F.hisse, False, None),
        "portiere": (lambda: F.cliquetis([0.02, 0.06, 0.19], 74, 2000, 0.9), False, None), "poignee": (lambda: F.cliquetis([0.02, 0.07, 0.24, 0.29], 75), False, None),
        "de": (lambda: F.cliquetis([0.02, 0.15, 0.25, 0.33, 0.39, 0.43], 78, 3400), False, None),
        "saut": (lambda: F.pas(90) * 0.6, False, None), "atterrissage": (lambda: np.concatenate([F.pas(91) + F.pas(92), np.zeros(1000)]), False, None)})
    hasard = np.random.default_rng
    for nom, combien in PRISES.items():
        if voulus and nom not in voulus:
            continue
        if nom not in liste:
            print("inconnu :", nom)
            continue
        faire, stereo, filtres = liste[nom]
        for k in range(1, combien + 1):
            np.random.default_rng = lambda g=0, k=k: hasard((g if isinstance(g, int) else 0) + 104729 * k)
            s = np.asarray(faire(), float)
            np.random.default_rng = hasard
            vite = 1.0 + 0.045 * (-1) ** k * (0.6 + 0.4 * (k // 2))
            ou = np.arange(0, len(s) - 1, vite)
            s = np.interp(ou, np.arange(len(s)), s) if s.ndim == 1 else np.stack([np.interp(ou, np.arange(len(s)), s[:, c]) for c in range(s.shape[1])], axis=1)
            F.ecrire(os.path.join(dossier, "%s_%d.ogg" % (nom, k)), s, stereo, filtres)
    print("%d prises" % sum(v for n, v in PRISES.items() if not voulus or n in voulus))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "sons", sys.argv[2:])
