"""Les hautes baies de la cathédrale : l'enfance du Christ (vers 1170), le roi René (les années 1950), et quatre saints (voir vitraux.py)."""
import math

import numpy as np
from shapely.geometry import box

from personnes import *  # noqa: F401,F403
from verre import Verriere, courbe, forme, lancette, ligne, poly, rond

LARGE, HAUT = 2.5, 9.0


def _baie(px, graine, pointu=False, marge=0.0):
    tour = lancette(LARGE, HAUT, pointu)
    v = Verriere((-LARGE / 2 - marge, -marge, LARGE / 2 + marge, HAUT + marge), px, tour, graine)
    v.barres = [0.9 * k for k in range(1, 10)]
    return v, tour


def _rinceaux(v, y, coul=JAUNE, k=1.0):
    """Le feuillage qui remplit les coins entre deux médaillons."""
    for c in (-1, 1):
        with v.ici(c * 0.72, y, k, 0.0, c < 0):
            v.trait(courbe([(-0.30, 0.0), (-0.05, 0.02), (0.14, 0.12), (0.20, 0.0), (0.10, -0.06)], 8), 0.020, (0.92, 0.88, 0.66), 0.9)
            for (x, h, a, t) in ((0.10, 0.20, 0.5, coul), (0.26, 0.06, -0.3, VERT_C), (0.12, -0.18, -1.1, coul), (-0.16, 0.12, 1.2, VERT_C), (-0.14, -0.12, -1.9, ROUGE)):
                with v.ici(x, h, 1.0, a):
                    v.piece(forme([(-0.10, 0.0), (0.0, 0.055), (0.11, 0.0), (0.0, -0.055)]), t, plomb=0.012)
                    v.trait([(-0.07, 0.0), (0.07, 0.0)], 0.008)


def _medaillon(v, y, r, fond, bord=ROUGE, perles=BLANC):
    """À poser après la scène : le fond vient dessous."""
    v.piece(rond(0, y, r), fond, 0.26, plomb=0.016, varie=0.16)
    nb = 28
    for k in range(nb):
        a = math.tau * k / nb
        v.piece(rond((r + 0.065) * math.cos(a), y + (r + 0.065) * math.sin(a), 0.034), perles, plomb=0.010)
    v.piece(rond(0, y, r + 0.13), bord, 0.30, plomb=0.020, varie=0.12)


def enfance(px):
    """Vers 1170 : trois médaillons et une étoile. Le verre bleu tient toute la baie."""
    v, tour = _baie(px, 1170)
    dedans = v.bordure(tour, 0.17, (ROUGE, BLANC, BLEU_C, ROUGE, OR, VERT), 0.20)
    v.formes, bord = [], v.formes
    # L'étoile qui guide les mages, tout en haut : le signe de cette baie.
    etoile(v, 0.0, 8.02, 0.46, OR, 8, 0.44)
    etoile(v, 0.0, 8.02, 0.62, BLANC, 8, 0.36, math.pi / 8, BLANC)
    for k in range(5):
        a = -math.pi / 2 + (k - 2) * 0.16
        v.piece(poly((0.05 * (k - 2), 7.6), (0.05 * (k - 2) + 0.06, 7.6), (1.05 * math.sin((k - 2) * 0.16) + 0.05, 7.05), (1.05 * math.sin((k - 2) * 0.16) - 0.05, 7.05)), JAUNE if k % 2 == 0 else BLEU_C, plomb=0.010)
    # 3. Les trois mages devant l'enfant.
    y = 5.92
    with v.ici(0.52, y - 0.86, 1.36):                     # Marie assise, l'enfant sur les genoux
        with v.ici(-0.13, 0.30, 0.52):
            visage(v, humeur="doux", regard=-1)
            aureole(v, r=0.17)
            robe(v, BLANC, 0.15, 0.11, 0.09, 0.42, 2)
            bras(v, [(-0.08, 0.70), (-0.20, 0.66), (-0.28, 0.76)], BLANC)
        visage(v, regard=-1)
        voile(v, BLANC)
        aureole(v)
        bras(v, [(-0.10, 0.70), (-0.20, 0.55), (-0.22, 0.50)], BLEU_C)
        v.piece(forme([(-0.13, 0.74), (-0.10, 0.52), (-0.30, 0.44), (-0.28, 0.0), (0.24, 0.0), (0.20, 0.48), (0.13, 0.74)], 6), 0x3A6CD8, plomb=0.014)
        v.piece(poly((-0.30, 0.0), (0.32, 0.0), (0.32, 0.62), (0.22, 0.62), (0.22, 0.30), (-0.30, 0.30)), OR, plomb=0.014)
    for (x, h, teinte, cap, cheveu, barbe_, don, reg) in ((-0.72, 1.28, VERT, ROUGE, BRUN, None, POURPRE, 1), (-0.34, 1.36, ROUGE, JAUNE, 0x2A1A14, 0x2A1A14, OR, 1)):
        with v.ici(x, y - 0.84, h):
            couronne(v)
            visage(v, regard=reg, peau=CHAIR if barbe_ is None else 0xB07A50)
            if barbe_:
                barbe(v, barbe_, long=0.5)
            cheveux(v, cheveu)
            v.piece(rond(0.25, 0.66, 0.055, 0.075), don, plomb=0.010)
            bras(v, [(0.09, 0.70), (0.16, 0.56), (0.24, 0.60)], cap)
            robe(v, teinte, 0.17)
            manteau(v, cap, -1, 0.22)
    with v.ici(0.05, y - 0.86, 1.22):                     # le plus vieux est à genoux et tend un coffret
        with v.ici(0.0, -0.20):
            couronne(v)
            visage(v, regard=1)
            barbe(v, BLANC)
            cheveux(v, BLANC)
        v.piece(poly((0.14, 0.42), (0.28, 0.42), (0.28, 0.52), (0.14, 0.52)), OR, plomb=0.010)
        bras(v, [(0.05, 0.54), (0.10, 0.42), (0.17, 0.41)], ORANGE)
        genoux(v, ORANGE)
    etoile(v, 0.10, y + 0.70, 0.13, OR, 8)
    v.piece(poly((-1.1, y - 0.82), (1.1, y - 0.82), (1.1, y - 1.2), (-1.1, y - 1.2)), VERT_C, 0.24)
    _medaillon(v, y, 0.96, BLEU_N)
    _rinceaux(v, y - 1.24)
    # 2. La crèche : l'âne et le bœuf se tiennent au chaud.
    y = 3.62
    with v.ici(-0.66, y - 0.82, 1.24):
        visage(v, regard=1)
        voile(v, BLANC)
        aureole(v)
        bras(v, [(0.08, 0.68), (0.18, 0.54), (0.30, 0.56)], BLEU_C)
        robe(v, 0x3A6CD8, 0.19)
    with v.ici(0.68, y - 0.82, 1.28):
        visage(v, regard=-1)
        barbe(v, 0x8A5A34, long=0.6)
        v.piece(forme([(-0.088, 0.915), (0.088, 0.915), (0.050, 1.02), (0.0, 1.06), (-0.050, 1.02)]), JAUNE, plomb=0.010)
        aureole(v)
        bras(v, [(-0.08, 0.68), (-0.17, 0.52), (-0.22, 0.60)], VERT)
        robe(v, 0xB06A2A, 0.18)
        manteau(v, VERT, 1, 0.22)
    with v.ici(0.0, y - 0.18):                            # l'enfant, bien emmailloté
        with v.ici(-0.27, -0.44, 0.52):
            visage(v, yeux="clos")
        aureole(v, -0.27, 0.02, 0.125)
        v.piece(forme([(-0.17, 0.09), (0.22, 0.07), (0.36, 0.0), (0.22, -0.09), (-0.17, -0.10)]), BLANC, plomb=0.012)
        for k in range(4):
            v.trait([(-0.10 + 0.11 * k, 0.09), (-0.06 + 0.11 * k, -0.09)], 0.010)
        v.piece(poly((-0.46, -0.10), (0.46, -0.10), (0.38, -0.32), (-0.38, -0.32)), OR, 0.13, plomb=0.012)
        for c in (-1, 1):
            v.piece(poly((c * 0.36, -0.32), (c * 0.28, -0.32), (c * 0.36, -0.66), (c * 0.44, -0.66)), BRUN, plomb=0.012)
        for (x, coul, corne) in ((-0.25, 0xB5603A, True), (0.25, 0x8C97A8, False)):
            for c in (-1, 1):
                if corne:
                    v.piece(forme([(x + c * 0.09, 0.44), (x + c * 0.19, 0.50), (x + c * 0.17, 0.60), (x + c * 0.13, 0.52), (x + c * 0.07, 0.49)]), BLANC, plomb=0.010)
                else:
                    v.piece(forme([(x + c * 0.05, 0.46), (x + c * 0.09, 0.66), (x + c * 0.14, 0.62), (x + c * 0.12, 0.44)]), coul, plomb=0.010)
                v.tache(rond(x + c * 0.055, 0.37, 0.022, 0.026), (0.98, 0.97, 0.93), 0.95)
                v.tache(rond(x + c * 0.055, 0.365, 0.013, 0.018))
                v.tache(rond(x + c * 0.030, 0.205, 0.011))
            v.piece(rond(x, 0.21, 0.075, 0.055), mele_(coul, 0.4), plomb=0.010)
            v.piece(forme([(x - 0.115, 0.46), (x - 0.105, 0.30), (x - 0.070, 0.18), (x, 0.155), (x + 0.070, 0.18), (x + 0.105, 0.30), (x + 0.115, 0.46), (x, 0.52)]), coul, plomb=0.012)
        v.piece(poly((-0.62, 0.60), (0.0, 0.92), (0.62, 0.60), (0.62, 0.52), (0.0, 0.83), (-0.62, 0.52)), ORANGE, 0.16, plomb=0.012)
    v.piece(poly((-1.1, y - 0.80), (1.1, y - 0.80), (1.1, y - 1.2), (-1.1, y - 1.2)), VERT, 0.24)
    _medaillon(v, y, 0.96, 0x9C1622, BLEU_C, JAUNE)
    _rinceaux(v, y - 1.24, OR)
    # 1. L'ange et la nouvelle.
    y = 1.32
    with v.ici(-0.42, y - 0.84, 1.42):
        visage(v, regard=1)
        frange(v, 0xD8943A)
        cheveux(v, 0xD8943A)
        aureole(v)
        bras(v, [(0.09, 0.70), (0.20, 0.62), (0.27, 0.80)], BLANC)
        bras(v, [(-0.10, 0.70), (-0.17, 0.52), (-0.04, 0.50)], BLANC)
        robe(v, BLANC, 0.18)
        manteau(v, ROUGE, -1, 0.22)
        ailes(v, VERT, JAUNE, 0.86)
    with v.ici(0.46, y - 0.84, 1.36):
        visage(v, regard=-1, humeur="etonne")
        voile(v, BLANC)
        aureole(v)
        bras(v, [(-0.09, 0.70), (-0.17, 0.60), (-0.12, 0.74)], BLEU_C)
        bras(v, [(0.09, 0.70), (0.16, 0.52), (0.05, 0.46)], BLEU_C)
        robe(v, 0x3A6CD8, 0.20)
        manteau(v, POURPRE, 1, 0.24)
    with v.ici(0.05, y - 0.82):                           # le lis, entre eux deux
        for (a, h) in ((-0.10, 0.62), (0.02, 0.76), (0.12, 0.58)):
            for t in (-0.7, 0.0, 0.7):
                with v.ici(a, h, 1.7, t):
                    v.piece(forme([(-0.026, 0.0), (0.0, 0.11), (0.026, 0.0), (0.0, -0.03)]), BLANC, plomb=0.006)
            v.piece(ligne([(0.0, 0.18), (a * 0.7, 0.42), (a, h)], 0.040), VERT_C, plomb=0.008)
        v.piece(forme([(-0.07, 0.0), (0.07, 0.0), (0.09, 0.12), (0.04, 0.22), (-0.04, 0.22), (-0.09, 0.12)]), OR, plomb=0.010)
    v.piece(poly((-1.1, y - 0.82), (1.1, y - 0.82), (1.1, y - 1.2), (-1.1, y - 1.2)), VERT_C, 0.24)
    _medaillon(v, y, 0.96, BLEU_N)
    v.piece(dedans, BLEU, 0.24, varie=0.20, plomb=0.016)
    v.formes += bord
    return v.rendre()


def mele_(c, k):
    r, g, b = c >> 16 & 255, c >> 8 & 255, c & 255
    return int(r + (255 - r) * k) << 16 | int(g + (255 - g) * k) << 8 | int(b + (255 - b) * k)


def _eclats(v, tour, centre, couleurs, rayons, anneaux, graine):
    """Le verre des années 1950 : de grands éclats qui partent d'un point, coupés droit."""
    a = np.random.RandomState(graine)
    an = np.sort(np.linspace(0, math.tau, rayons, endpoint=False) + a.uniform(-0.08, 0.08, rayons))
    rr = [0.0] + list(np.cumsum(a.uniform(0.7, 1.3, anneaux)) * 9.6 / anneaux)
    for i in range(rayons):
        a0, a1 = an[i], an[(i + 1) % rayons] + (math.tau if i == rayons - 1 else 0.0)
        for j in range(anneaux):
            r0, r1, r2, r3 = rr[j], rr[j + 1] * a.uniform(0.94, 1.06), rr[j + 1] * a.uniform(0.94, 1.06), rr[j]
            q = poly(*[(centre[0] + r * math.cos(t), centre[1] + r * math.sin(t)) for r, t in ((r0 + 0.001, a0), (r1, a0), (r2, a1), (r3 + 0.001, a1))])
            v.piece(q.intersection(tour), couleurs[int(a.randint(len(couleurs)))], 0.62, plomb=0.034, varie=0.16, etire=1.5)


def roi_rene(px):
    """Les années 1950 : du rouge partout, des éclats droits. Le roi René rend visite à des gens sans le sou ; sa mère prie dessous."""
    v, tour = _baie(px, 1957)
    v.barres = [0.60, 1.55, 2.60, 3.50, 4.55, 5.45, 6.90]     # aucune ne passe devant un visage
    # La couronne, tout en haut : le signe de cette baie.
    with v.ici(0.0, 7.62, 5.4):
        couronne(v, 0.0, -0.02)
    v.piece(rond(0, 7.72, 0.92), JAUNE, 0.42, plomb=0.030, varie=0.14)
    v.piece(rond(0, 7.72, 1.04), ORANGE, 0.40, plomb=0.030)
    with v.ici(0.30, 3.62, 1.55):                         # une petite, au premier rang, qui n'a d'yeux que pour le pain
        visage(v, regard=-1, humeur="etonne")
        frange(v, 0xC8762A)
        cheveux(v, 0xC8762A)
        bras(v, [(-0.09, 0.70), (-0.19, 0.76), (-0.20, 0.92)], 0xD8B070)
        bras(v, [(0.09, 0.70), (0.13, 0.82), (0.06, 0.98)], 0xD8B070)
        robe(v, 0xD8B070, 0.16, plis=3)
    # Le roi, debout, un manteau de lis et d'or, tend un pain.
    with v.ici(-0.46, 3.62, 3.05):
        couronne(v, k=1.05)
        visage(v, regard=1)
        cheveux(v, 0x4A2A1C, k=1.02)
        v.piece(forme([(0.21, 0.545), (0.32, 0.545), (0.34, 0.585), (0.265, 0.625), (0.19, 0.585)]), 0xD8923E, plomb=0.012)
        for k in range(3):
            v.trait([(0.235 + 0.028 * k, 0.61), (0.250 + 0.028 * k, 0.585)], 0.006)
        bras(v, [(0.09, 0.70), (0.13, 0.54), (0.23, 0.55)], 0x2A50B0)
        bras(v, [(-0.10, 0.70), (-0.17, 0.52), (-0.06, 0.48)], 0x2A50B0)
        v.piece(poly((-0.13, 0.765), (0.13, 0.765), (0.085, 0.69), (-0.085, 0.69)), BLANC, 0.05, plomb=0.012)      # le col d'hermine
        for c in (-1, 1):
            v.piece(poly((c * 0.02, 0.70), (c * 0.13, 0.76), (c * 0.215, 0.38), (c * 0.250, 0.02), (c * 0.10, 0.02), (c * 0.055, 0.40)), 0x2A50B0, plomb=0.022)
            for (x, h) in ((0.125, 0.58), (0.150, 0.40), (0.155, 0.22), (0.185, 0.09)):
                with v.ici(c * x, h, 0.50):
                    _lis(v)
        v.piece(poly((-0.07, 0.72), (0.07, 0.72), (0.11, 0.0), (-0.11, 0.0)), OR, 0.11, plomb=0.016, etire=2.4)
    with v.ici(0.76, 3.62, 2.62):                         # un vieux, sa besace et ses pièces cousues
        visage(v, regard=-1, humeur="etonne")
        barbe(v, GRIS, long=0.9)
        v.piece(forme([(-0.10, 0.90), (0.10, 0.90), (0.085, 1.0), (0.0, 1.03), (-0.085, 1.0)]), 0x5A6A4A, plomb=0.012)
        bras(v, [(-0.09, 0.70), (-0.16, 0.56), (-0.20, 0.66)], 0x7A8A6A)
        robe(v, 0x7A8A6A, 0.16, plis=2)
        v.piece(poly((0.10, 0.44), (0.20, 0.44), (0.21, 0.26), (0.09, 0.26)), 0xB07A3A, plomb=0.014)
        for (x, h) in ((-0.05, 0.36), (0.05, 0.22)):
            v.piece(poly((x - 0.04, h - 0.04), (x + 0.04, h - 0.03), (x + 0.035, h + 0.04), (x - 0.04, h + 0.035)), 0xC8B060, plomb=0.010)
    v.piece(poly((-1.3, 3.66), (1.3, 3.62), (1.3, 3.40), (-1.3, 3.44)), OR, 0.34, plomb=0.030)
    # Yolande, sa mère, à genoux ; devant elle une fille en armure tient sa bannière.
    with v.ici(-0.50, 0.55, 2.45):
        with v.ici(0.0, -0.20):
            couronne(v, k=0.92)
            visage(v, regard=1)
            voile(v, BLANC)
        bras(v, [(0.05, 0.54), (0.12, 0.42), (0.16, 0.56)], 0x3E6CC8)
        genoux(v, 0x3E6CC8)
    with v.ici(0.55, 0.55, 2.50):
        visage(v, regard=-1)
        frange(v, 0x3A2418)
        cheveux(v, 0x3A2418)
        bras(v, [(-0.10, 0.70), (-0.17, 0.58), (-0.19, 0.72)], GRIS)
        v.piece(poly((-0.13, 0.76), (0.13, 0.76), (0.09, 0.46), (0.13, 0.34), (-0.13, 0.34), (-0.09, 0.46)), GRIS, plomb=0.020)
        for c in (-1, 1):
            v.piece(poly((c * 0.02, 0.34), (c * 0.12, 0.34), (c * 0.105, 0.0), (c * 0.025, 0.0)), 0x8494A4, 0.16, plomb=0.016)
        v.piece(ligne([(-0.19, 0.30), (-0.19, 1.18)], 0.018), OR, plomb=0.012)
        v.piece(poly((-0.19, 1.16), (-0.52, 1.12), (-0.44, 1.04), (-0.54, 0.96), (-0.19, 0.92)), BLANC, 0.14, plomb=0.016)
        with v.ici(-0.32, 1.02, 0.55):
            _lis(v)
    v.piece(poly((-1.3, 0.58), (1.3, 0.62), (1.3, -0.1), (-1.3, -0.1)), 0x2A50B0, 0.36, plomb=0.030)
    _eclats(v, tour, (0.0, 7.7), (ROUGE, 0xB01420, 0xD8332C, 0x8E1020, 0xE2502C, ROUGE, 0xC42050, 0xF0902C), 22, 7, 57)
    return v.rendre(patine=0.30, halo=0.20)


def _lis(v, coul=OR):
    v.piece(forme([(0.0, 0.15), (0.040, 0.06), (0.018, -0.02), (0.012, -0.10), (-0.012, -0.10), (-0.018, -0.02), (-0.040, 0.06)]), coul, plomb=0.008)
    for c in (-1, 1):
        v.piece(forme([(c * 0.02, 0.0), (c * 0.06, 0.09), (c * 0.13, 0.06), (c * 0.12, -0.03), (c * 0.085, 0.02), (c * 0.03, -0.05)]), coul, plomb=0.008)


def _tete(v, k=0.80):
    """Une tête plus petite, posée sur les mêmes épaules."""
    return v.ici(0.0, 0.775 * (1.0 - k), k)


def _niche(v, tour, fond):
    """Une grande figure sous un dais d'architecture : ce que l'on pose après elle."""
    for c in (-1, 1):
        v.piece(poly((c * 0.82, 1.45), (c * 0.98, 1.45), (c * 0.98, 6.55), (c * 0.82, 6.55)), BLANC, 0.40, plomb=0.016, etire=2.2)
        v.piece(poly((c * 0.76, 6.55), (c * 1.04, 6.55), (c * 1.04, 6.80), (c * 0.76, 6.80)), OR, plomb=0.016)
        v.piece(poly((c * 0.76, 1.20), (c * 1.04, 1.20), (c * 1.04, 1.45), (c * 0.76, 1.45)), OR, plomb=0.016)
        v.piece(poly((c * 0.80, 6.80), (c * 1.00, 6.80), (c * 0.90, 7.55)), VERT, plomb=0.016)
    v.piece(poly((-0.80, 6.80), (-0.50, 7.30), (0.0, 7.62), (0.50, 7.30), (0.80, 6.80), (0.58, 6.80), (0.0, 7.32), (-0.58, 6.80)), OR, 0.24, plomb=0.016)
    for k in range(3):
        v.piece(poly((-0.24 + 0.24 * k - 0.09, 7.45), (-0.24 + 0.24 * k + 0.09, 7.45), (-0.24 + 0.24 * k + 0.07, 8.0 + (0.28 if k == 1 else 0.0)), (-0.24 + 0.24 * k - 0.07, 8.0 + (0.28 if k == 1 else 0.0))), (JAUNE, BLANC, JAUNE)[k], plomb=0.014)
    v.piece(poly((-1.0, 1.20), (1.0, 1.20), (1.0, 0.86), (-1.0, 0.86)), ROUGE, 0.25, plomb=0.016)
    v.piece(poly((-0.82, 1.45), (0.82, 1.45), (0.82, 6.8), (0.0, 7.4), (-0.82, 6.8)), fond, 0.30, plomb=0.014, varie=0.20)


def _socle(v, coul1, coul2):
    for k in range(5):
        with v.ici(-0.80 + 0.40 * k, 0.45, 1.0, math.pi / 4):
            v.piece(poly((-0.13, -0.13), (0.13, -0.13), (0.13, 0.13), (-0.13, 0.13)), coul1 if k % 2 else coul2, plomb=0.014)


def eveque(px):
    """Un évêque d'Anjou, sa crosse, et le poisson qui a rapporté les clés (saint Maurille, dit la légende)."""
    v, tour = _baie(px, 453)
    dedans = v.bordure(tour, 0.15, (BLEU, JAUNE, BLEU, ROUGE), 0.24)
    with v.ici(-0.40, 2.35, 1.0, 0.22):                   # le poisson et ses clés
        v.piece(forme([(-0.34, 0.0), (-0.10, 0.15), (0.16, 0.09), (0.28, 0.0), (0.16, -0.09), (-0.10, -0.15)]), BLEU_C, 0.17, plomb=0.012)
        v.tache(rond(-0.21, 0.035, 0.034), (0.98, 0.97, 0.93), 0.95)
        v.tache(rond(-0.215, 0.032, 0.020))
        v.piece(poly((0.24, 0.0), (0.46, 0.15), (0.38, 0.0), (0.46, -0.15)), BLEU_C, plomb=0.012)
        for (a, c) in ((-0.44, OR), (-0.53, GRIS)):
            v.piece(rond(a, -0.12, 0.062), c, plomb=0.010)
            v.piece(poly((a - 0.018, -0.17), (a + 0.018, -0.17), (a + 0.018, -0.42), (a - 0.018, -0.42)), c, plomb=0.008)
            v.piece(poly((a - 0.018, -0.33), (a - 0.018, -0.40), (a - 0.085, -0.40), (a - 0.085, -0.33)), c, plomb=0.008)
    with v.ici(-0.05, 1.45, 5.05):
        with _tete(v):
            visage(v)
            barbe(v, BLANC, long=0.8)
            v.piece(poly((-0.080, 0.925), (0.080, 0.925), (0.083, 0.955), (-0.083, 0.955)), OR, plomb=0.008)
            v.piece(poly((-0.016, 0.955), (0.016, 0.955), (0.016, 1.12), (-0.016, 1.12)), ROUGE, plomb=0.008)
            v.piece(poly((-0.080, 0.930), (0.080, 0.930), (0.088, 1.02), (0.0, 1.13), (-0.088, 1.02)), BLANC, plomb=0.012)
            aureole(v, r=0.17, rayons=18)
        bras(v, [(0.09, 0.70), (0.155, 0.56), (0.13, 0.72)], BLANC)
        bras(v, [(-0.09, 0.70), (-0.15, 0.54), (-0.08, 0.44)], BLANC)
        for (x, h, c) in ((0.0, 0.66, OR), (0.0, 0.52, OR), (0.0, 0.38, OR)):
            v.piece(poly((x - 0.022, h - 0.05), (x + 0.022, h - 0.05), (x + 0.022, h + 0.07), (x - 0.022, h + 0.07)), c, plomb=0.008)
        v.piece(forme([(-0.12, 0.755), (-0.165, 0.42), (-0.10, 0.24), (0.0, 0.19), (0.10, 0.24), (0.165, 0.42), (0.12, 0.755), (0.0, 0.79)]), VERT, 0.13, plomb=0.014)
        robe(v, BLANC, 0.155, plis=5, coupe=0.095)
        v.piece(ligne([(0.135, 0.04), (0.135, 0.98)], 0.014), OR, plomb=0.008)
        v.piece(ligne(courbe([(0.135, 0.97), (0.155, 1.06), (0.10, 1.11), (0.055, 1.05), (0.095, 1.01)], 8), 0.016), OR, plomb=0.008)
    _niche(v, tour, BLEU_N)
    _socle(v, OR, ROUGE)
    v.piece(dedans, 0x9C1622, 0.26, varie=0.18, plomb=0.014)
    return v.rendre()


def chevalier(px):
    """Saint Maurice, le patron de la maison : un chevalier, sa lance, son écu à la croix."""
    v, tour = _baie(px, 286)
    dedans = v.bordure(tour, 0.15, (ROUGE, JAUNE, ROUGE, BLEU_C), 0.24)
    with v.ici(0.05, 1.45, 5.05):
        with _tete(v):
            visage(v, peau=0x8A5636)
            cou(v, peau=0x7A4A2E)
            v.piece(forme([(-0.095, 0.80), (-0.100, 0.93), (-0.055, 0.995), (0.055, 0.995), (0.100, 0.93), (0.095, 0.80), (0.074, 0.83), (0.070, 0.93), (0.0, 0.950), (-0.070, 0.93), (-0.074, 0.83)]), GRIS, plomb=0.010)
            aureole(v, r=0.17, rayons=18)
        with v.ici(0.115, 0.42):
            v.piece(poly((-0.018, -0.13), (0.018, -0.13), (0.018, 0.16), (-0.018, 0.16)), BLANC, plomb=0.008)
            v.piece(poly((-0.085, 0.03), (0.085, 0.03), (0.085, 0.066), (-0.085, 0.066)), BLANC, plomb=0.008)
            v.piece(forme([(-0.095, 0.15), (0.095, 0.15), (0.090, 0.0), (0.0, -0.17), (-0.090, 0.0)]), ROUGE, plomb=0.014)
        bras(v, [(-0.09, 0.70), (-0.17, 0.60), (-0.175, 0.72)], GRIS)
        bras(v, [(0.09, 0.70), (0.165, 0.56), (0.12, 0.44)], GRIS)
        v.piece(poly((-0.12, 0.765), (0.12, 0.765), (0.095, 0.50), (0.135, 0.28), (-0.135, 0.28), (-0.095, 0.50)), OR, 0.10, plomb=0.012)
        v.piece(poly((-0.10, 0.52), (0.10, 0.52), (0.10, 0.49), (-0.10, 0.49)), BRUN, plomb=0.008)
        for c in (-1, 1):
            v.piece(poly((c * 0.015, 0.29), (c * 0.105, 0.29), (c * 0.085, 0.02), (c * 0.10, 0.0), (c * 0.020, 0.0)), GRIS, 0.10, plomb=0.010)
        manteau(v, ROUGE, 0, 0.19, 0.10, coupe=0.10)
        v.piece(ligne([(-0.175, 0.02), (-0.175, 1.10)], 0.013), BRUN, plomb=0.008)
        v.piece(poly((-0.175, 1.20), (-0.150, 1.12), (-0.175, 1.08), (-0.200, 1.12)), GRIS, plomb=0.008)
    _niche(v, tour, 0x1B5A3C)
    _socle(v, BLEU_C, OR)
    v.piece(dedans, BLEU, 0.26, varie=0.18, plomb=0.014)
    return v.rendre()


def catherine(px):
    """Sainte Catherine, sa roue et son livre."""
    v, tour = _baie(px, 307)
    dedans = v.bordure(tour, 0.15, (VERT, JAUNE, VERT, ROUGE), 0.24)
    with v.ici(-0.50, 2.30):                              # la roue, qui lui arrive à la taille
        v.piece(rond(0, 0, 0.09), OR, plomb=0.012)
        for k in range(8):
            a = math.tau * k / 8
            v.piece(ligne([(0.08 * math.cos(a), 0.08 * math.sin(a)), (0.36 * math.cos(a), 0.36 * math.sin(a))], 0.050), OR, plomb=0.010)
            v.piece(poly(*[(r * math.cos(a + d), r * math.sin(a + d)) for r, d in ((0.45, -0.12), (0.60, 0.0), (0.45, 0.12))]), GRIS, plomb=0.010)
        v.piece(rond(0, 0, 0.47).difference(rond(0, 0, 0.36)), BRUN, 0.28, plomb=0.012)
    with v.ici(-0.02, 1.45, 5.05):
        with _tete(v):
            couronne(v, k=0.92)
            visage(v)
            frange(v, 0xC88A3A)
            cheveux(v, 0xC88A3A, longs=True)
            aureole(v, r=0.17, rayons=18)
        v.piece(poly((0.045, 0.50), (0.155, 0.53), (0.145, 0.66), (0.035, 0.63)), ROUGE_N, plomb=0.012)
        v.trait([(0.060, 0.60), (0.130, 0.62)], 0.007, (0.95, 0.80, 0.35))
        bras(v, [(0.09, 0.70), (0.165, 0.56), (0.10, 0.52)], POURPRE)
        bras(v, [(-0.09, 0.70), (-0.16, 0.56), (-0.13, 0.44)], POURPRE)
        robe(v, POURPRE, 0.165, plis=5, coupe=0.095)
        manteau(v, BLANC, 0, 0.21, coupe=0.10)
    _niche(v, tour, 0x9C1622)
    _socle(v, ROUGE, BLEU_C)
    v.piece(dedans, 0x1B5A3C, 0.26, varie=0.18, plomb=0.014)
    return v.rendre()


def vierge(px):
    """La Vierge et l'enfant, sur un grand fond bleu."""
    v, tour = _baie(px, 1165)
    dedans = v.bordure(tour, 0.17, (ROUGE, BLEU_C, BLANC, ROUGE, JAUNE), 0.22)
    with v.ici(0.0, 1.45, 5.05):
        with v.ici(0.055, 0.215, 0.46):                   # l'enfant, sur son bras
            visage(v, regard=-1)
            frange(v, 0xD8943A)
            cheveux(v, 0xD8943A)
            aureole(v, r=0.17)
            bras(v, [(-0.09, 0.70), (-0.20, 0.72), (-0.24, 0.90)], BLANC)
            robe(v, OR, 0.17, plis=3, haut=0.765)
        with _tete(v):
            visage(v, regard=1)
            cou(v)
            voile(v, BLANC)
            aureole(v, r=0.17, rayons=18)
        bras(v, [(0.09, 0.70), (0.175, 0.50), (0.05, 0.36)], 0x3A6CD8)
        bras(v, [(-0.09, 0.70), (-0.165, 0.50), (-0.03, 0.42)], 0x3A6CD8)
        robe(v, ROUGE, 0.165, plis=5, coupe=0.095)
        manteau(v, 0x3A6CD8, 0, 0.21, coupe=0.10)
    _niche(v, tour, BLEU_N)
    _socle(v, ROUGE, BLANC)
    v.piece(dedans, 0x2E62D0, 0.24, varie=0.20, plomb=0.014)
    return v.rendre()


def _moderne(px, graine, couleurs, centre, figure_):
    v, tour = _baie(px, graine)
    v.barres = []
    figure_(v)
    _eclats(v, tour, centre, couleurs, 20, 7, graine)
    return v.rendre(patine=0.30, halo=0.20)


def moderne_bleu(px):
    """Les années 1950 encore : un batelier et son lac, tout en bleus."""
    def dessin(v):
        with v.ici(0.0, 3.30, 3.3):
            visage(v)
            barbe(v, 0x8A5A34, long=0.6)
            cheveux(v, 0x8A5A34)
            aureole(v, r=0.16)
            bras(v, [(0.10, 0.70), (0.18, 0.52), (0.13, 0.44)], BLANC)
            bras(v, [(-0.10, 0.70), (-0.20, 0.62), (-0.19, 0.80)], BLANC)
            robe(v, BLANC, 0.17, plis=4, coupe=0.12)
            v.piece(ligne([(0.13, 0.0), (0.13, 1.0)], 0.016), BRUN, plomb=0.010)
        v.piece(forme([(-1.0, 3.55), (-0.7, 2.95), (0.0, 2.75), (0.7, 2.95), (1.0, 3.55), (0.0, 3.40)]), 0xB0702A, 0.40, plomb=0.028)
        for k, (y, c) in enumerate(((2.75, BLEU_C), (2.15, 0x3AA0B8), (1.55, BLEU), (0.95, 0x3AA0B8), (0.35, BLEU_N))):
            pts = [(x, y + 0.13 * math.sin(x * 4.0 + k * 1.7)) for x in np.linspace(-1.3, 1.3, 14)]
            v.piece(poly(*(pts + [(1.3, y - 0.7), (-1.3, y - 0.7)])), c, 0.62, plomb=0.028)
    return _moderne(px, 1958, (BLEU, BLEU_C, 0x2E62D0, BLEU_N, 0x3AA0B8, 0x8FB8E8, 0x1A3AA0), (0.0, 6.2), dessin)


def moderne_vert(px):
    """Et la vigne d'Anjou, avec un vigneron dedans."""
    def dessin(v):
        with v.ici(0.0, 1.55, 3.4):
            visage(v, regard=1)
            v.piece(forme([(-0.15, 0.935), (0.15, 0.935), (0.08, 0.965), (0.07, 1.03), (-0.07, 1.03), (-0.08, 0.965)]), 0xD8B060, plomb=0.012)
            cheveux(v, BRUN)
            bras(v, [(0.10, 0.70), (0.20, 0.72), (0.23, 0.94)], 0xD8D0B0)
            bras(v, [(-0.10, 0.70), (-0.17, 0.52), (-0.05, 0.46)], 0xD8D0B0)
            robe(v, 0xB0502A, 0.16, plis=3, coupe=0.13)
        for (x, y) in ((0.80, 5.05), (-0.72, 5.55), (0.10, 6.40), (0.72, 7.05), (-0.62, 3.85), (-0.55, 7.35)):
            for (a, b) in ((-0.14, 0.12), (0.0, 0.14), (0.14, 0.12), (-0.07, 0.0), (0.07, 0.0), (0.0, -0.12)):
                v.piece(rond(x + a, y + b, 0.088), POURPRE, plomb=0.018)
            v.piece(forme([(x - 0.05, y + 0.20), (x - 0.30, y + 0.34), (x - 0.12, y + 0.42), (x, y + 0.58), (x + 0.12, y + 0.42), (x + 0.30, y + 0.34)]), VERT_C, plomb=0.022)
        v.piece(ligne(courbe([(-0.95, 0.4), (-0.80, 2.6), (-0.95, 4.4), (-0.30, 5.8), (0.35, 6.2), (0.55, 7.8)], 10), 0.13), BRUN, 0.6, plomb=0.026)
        v.piece(poly((-1.3, 1.62), (1.3, 1.52), (1.3, -0.1), (-1.3, -0.1)), 0x9A6A3A, 0.42, plomb=0.030)
    return _moderne(px, 1959, (VERT, VERT_C, 0x2E9A62, JAUNE, 0x1B5A3C, OR, 0x9AC84A), (0.0, 7.9), dessin)


def etroite(px, n):
    """Les baies serrées du chœur : une pile de médaillons (n change les couleurs et ce qu'on y voit)."""
    large, haut = 1.36, 9.0
    tour = lancette(large, haut)
    v = Verriere((-large / 2, 0.0, large / 2, haut), px, tour, 1230 + n)
    v.barres = [0.9 * k for k in range(1, 10)]
    fonds = ((BLEU, ROUGE, OR), (0x9C1622, BLEU, JAUNE), (BLEU, 0x1B6A44, BLANC), (0x1B5A3C, ROUGE, OR))[n % 4]
    dedans = v.bordure(tour, 0.12, (fonds[1], BLANC, fonds[2]), 0.16)
    for k in range(6):
        y = 0.95 + 1.36 * k
        with v.ici(0.0, y - 0.46, 0.92):
            quoi = (k * 2 + n) % 6
            if quoi == 5:
                etoile(v, 0.0, 0.50, 0.30, OR, 8)
            else:
                if quoi in (0, 3):
                    couronne(v)
                visage(v, regard=(-1, 0, 1)[k % 3], peau=(CHAIR, CHAIR, 0xB07A50)[(k + n) % 3])
                if quoi in (1, 3):
                    barbe(v, (BLANC, BRUN)[k % 2], long=0.5)
                (voile if quoi == 2 else cheveux)(v, (BRUN, BLANC, BLANC, 0xC8843A, 0x2A1A14)[quoi])
                aureole(v)
                c = 1 if k % 2 else -1
                bras(v, [(c * 0.10, 0.70), (c * 0.20, 0.58), (c * 0.20, 0.78)], (JAUNE, BLANC, BLEU_C)[k % 3])
                robe(v, (ROUGE, VERT, 0x3A6CD8, POURPRE, ORANGE)[(k + n) % 5], 0.19, plis=3)
                manteau(v, (JAUNE, BLANC, BLEU_C)[k % 3], 0, 0.25)
        v.piece(rond(0, y, 0.50), fonds[1], 0.20, plomb=0.012, varie=0.16)
        v.piece(rond(0, y, 0.55), fonds[2], 0.15, plomb=0.012)
        for c in (-1, 1):
            v.piece(forme([(c * 0.10, y + 0.68), (c * 0.34, y + 0.78), (c * 0.50, y + 0.68), (c * 0.34, y + 0.58)]), VERT_C, plomb=0.010)
        v.piece(rond(0, y + 0.68, 0.075), fonds[2], plomb=0.010)
    v.piece(dedans, fonds[0], 0.17, varie=0.20, plomb=0.012)
    return v.rendre()


def rosette(px, n):
    """La petite rose au-dessus de deux baies jumelles (0,66 m de rayon)."""
    v = Verriere((-0.66, -0.66, 0.66, 0.66), px, rond(0, 0, 0.65), 40 + n)
    a, b, c = ((ROUGE, BLEU, OR), (BLEU, ROUGE, JAUNE), (VERT, ROUGE, OR), (POURPRE, BLEU_C, OR))[n % 4]
    v.piece(rond(0, 0, 0.13), c, plomb=0.018)
    for k in range(8):
        t = math.tau * k / 8
        v.piece(rond(0.32 * math.cos(t), 0.32 * math.sin(t), 0.155, 0.085, math.degrees(t)), (a, BLANC)[k % 2], plomb=0.016)
    v.piece(rond(0, 0, 0.52), b, 0.20, plomb=0.016)
    v.bordure(rond(0, 0, 0.65), 0.13, (c, a), 0.22)
    return v.rendre()


def jesse(px):
    """L'arbre de Jessé : le vieux dort, un arbre lui pousse, et des rois s'y perchent."""
    v, tour = _baie(px, 1230)
    dedans = v.bordure(tour, 0.16, (BLANC, ROUGE, BLANC, BLEU_C), 0.21)
    with v.ici(0.0, 0.42):                                # Jessé, couché
        with v.ici(-0.62, -0.62, 1.05):
            visage(v, yeux="clos")
            barbe(v, BLANC)
            cheveux(v, BLANC)
        v.piece(forme([(-0.50, 0.26), (-0.10, 0.36), (0.50, 0.26), (0.92, 0.08), (0.92, -0.06), (-0.50, -0.06)]), VERT, plomb=0.016)
        v.piece(poly((-1.0, -0.06), (1.0, -0.06), (1.0, -0.28), (-1.0, -0.28)), OR, 0.24, plomb=0.014)
    for n, y in enumerate((1.35, 3.10, 4.85, 6.55)):
        haut_ = n == 3
        with v.ici(0.0, y, 1.62 if not haut_ else 1.55):
            if not haut_:
                couronne(v)
            visage(v)
            if n in (0, 1):
                barbe(v, (BRUN, BLANC)[n])
            cheveux(v, (BRUN, BLANC, 0xC8843A, BRUN)[n], longs=haut_)
            if haut_:
                aureole(v, r=0.17)
            for c in (-1, 1):                              # il se tient aux branches
                bras(v, [(c * 0.10, 0.70), (c * 0.22, 0.58), (c * 0.32, 0.72)], (ROUGE, JAUNE, POURPRE, ROUGE)[n])
            robe(v, (BLEU_C, VERT_C, BLANC, 0x3A6CD8)[n], 0.21)
            manteau(v, (ROUGE, JAUNE, POURPRE, ROUGE)[n], 0, 0.27)
        for c in (-1, 1):
            v.piece(ligne(courbe([(0.0, y - 0.10), (c * 0.42, y + 0.12), (c * 0.72, y + 0.62), (c * 0.56, y + 1.22), (c * 0.20, y + 1.52)], 8), 0.075), BLANC, 0.40, plomb=0.012)
            for (x, h, a, t) in ((0.86, 0.40, 0.4, VERT_C), (0.88, 0.95, 1.0, JAUNE), (0.62, 1.42, 1.8, VERT_C), (0.40, 0.42, 2.6, ROUGE)):
                with v.ici(c * x, y + h, 1.0, a if c > 0 else math.pi - a):
                    v.piece(forme([(-0.13, 0.0), (0.0, 0.075), (0.15, 0.0), (0.0, -0.075)]), t, plomb=0.012)
                    v.trait([(-0.09, 0.0), (0.10, 0.0)], 0.009)
    v.piece(ligne([(0.0, 0.70), (0.0, 7.0)], 0.10), BLANC, 0.40, plomb=0.012)
    v.piece(dedans, BLEU, 0.27, varie=0.20, plomb=0.015)
    return v.rendre()


def grisaille(px):
    """Du verre presque blanc, en losanges : c'est lui qui laisse entrer le jour."""
    v, tour = _baie(px, 13)
    dedans = v.bordure(tour, 0.15, (ROUGE, BLANC, BLEU, BLANC), 0.30)
    for k in range(6):
        y = 1.05 + 1.35 * k
        for a in range(8):
            t = math.tau * a / 8
            v.piece(forme([(0.10 * math.cos(t - 0.3), y + 0.10 * math.sin(t - 0.3)), (0.34 * math.cos(t), y + 0.34 * math.sin(t)), (0.10 * math.cos(t + 0.3), y + 0.10 * math.sin(t + 0.3))]), (ROUGE, BLEU)[a % 2], plomb=0.012)
        v.piece(rond(0, y, 0.42), JAUNE, plomb=0.014)
    pas = 0.42
    for j in range(-1, 24):
        for i in range(-4, 5):
            x, y = (i + 0.5 * (j % 2)) * pas, j * pas
            q = poly((x, y - pas), (x + pas / 2, y), (x, y + pas), (x - pas / 2, y)).intersection(dedans)
            if not q.is_empty:
                v.piece(q, (0xE4ECE0, 0xDCE8EC, 0xEEEBD2, 0xD6E6DC)[(i * 3 + j) % 4], plomb=0.014, varie=0.05)
                if q.area > pas * pas * 0.9:
                    v.trait(courbe([(x, y - 0.22), (x + 0.07, y - 0.05), (x, y + 0.10), (x - 0.07, y - 0.05), (x, y - 0.22)], 6), 0.009, (0.35, 0.30, 0.28), 0.7)
    return v.rendre(patine=0.30)
