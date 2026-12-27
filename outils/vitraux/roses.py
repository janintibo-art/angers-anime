"""Les deux roses du transept (voir vitraux.py). Leur dessin de pierre suit la vraie rose nord : un cœur à six lobes, seize pétales,
seize quatre-feuilles. La nord montre les quinze signes de la fin du monde et les mois, la sud les rois musiciens et le zodiaque,
comme les vraies d'André Robin (vers 1451) ; les images, elles, sont inventées."""
import math

import numpy as np

from personnes import *  # noqa: F401,F403
from verre import Verriere, courbe, forme, ligne, poly, rond
from shapely.ops import unary_union

RAYON, PETALES = 5.40, 16
ARC = math.tau / PETALES


def _tourne(pts, a):
    c, s = math.cos(a), math.sin(a)
    return [(x * c - y * s, x * s + y * c) for x, y in pts]


def coeur(marge=0.0):
    return unary_union([rond(0, 0, 0.66 + marge)] + [rond(0.62 * math.cos(math.pi / 2 + math.tau * k / 6), 0.62 * math.sin(math.pi / 2 + math.tau * k / 6), 0.44 + marge) for k in range(6)])


def petale(k, marge=0.0):
    """Le pétale k, le numéro 0 en haut, en tournant comme une montre. Contour en mètres, sommet vers le bord."""
    m = 0.080 - marge
    demi = lambda r: max(0.05, r * math.tan(ARC / 2) - m / math.cos(ARC / 2))
    w = demi(3.42)
    droite = [(1.56 - marge, demi(1.56) * 0.35), (1.70, demi(1.70)), (2.5, demi(2.5)), (3.42, w)]
    # l'arc brisé du bout
    fin = 4.46 + marge
    h = fin - 3.42
    r = (h * h + w * w) / (2 * w)
    haut = [(3.42 + r * math.sin(t), w - r + r * math.cos(t)) for t in np.linspace(0, math.asin(min(1.0, h / r)), 9)[1:]]
    pts = droite + haut
    pts += [(x, -y) for x, y in pts[::-1]]
    return poly(*_tourne(pts, math.pi / 2 - k * ARC))


def quatrefeuille(k, marge=0.0):
    a = math.pi / 2 - (k + 0.5) * ARC
    cx, cy = 4.80 * math.cos(a), 4.80 * math.sin(a)
    return unary_union([rond(cx, cy, 0.20 + marge)] + [rond(cx + 0.235 * math.cos(a + math.pi / 4 + j * math.pi / 2), cy + 0.235 * math.sin(a + math.pi / 4 + j * math.pi / 2), 0.255 + marge) for j in range(4)])


def ecoincon(k, marge=0.0):
    a = math.pi / 2 - k * ARC
    pts = [(4.66 - marge, 0.0), (5.22, 0.33 + marge)] + [(5.32 * math.cos(t), 5.32 * math.sin(t)) for t in np.linspace(0.062, -0.062, 7)] + [(5.22, -0.33 - marge)]
    return poly(*_tourne(pts, a))


def ajours():
    """Tout ce que la pierre laisse ouvert : le cœur, les pétales, les quatre-feuilles, les écoinçons."""
    return [coeur()] + [petale(k) for k in range(PETALES)] + [quatrefeuille(k) for k in range(PETALES)] + [ecoincon(k) for k in range(PETALES)]


# --- Les images, dans un rond de rayon 1 (la première chose posée est devant) --------------------------------------------------

def _ciel(v, coul, r=1.02, cellule=0.42):
    v.piece(rond(0, 0, r), coul, cellule, plomb=0.012, varie=0.16)


def _sol(v, coul, y=-0.45, creux=0.0):
    v.piece(poly((-1.1, y), (0.0, y + creux), (1.1, y), (1.1, -1.1), (-1.1, -1.1)), coul, 0.45, plomb=0.012)


def _vagues(v, y, coul=BLEU_C, coul2=BLEU, n=3, h=0.16, fond=-1.1):
    for j in range(n):
        yy = y - j * 0.24
        pts = [(x, yy + h * (abs(math.sin(x * 3.4 + j * 1.3)) - 0.4)) for x in np.linspace(-1.1, 1.1, 29)]
        v.piece(poly(*(pts + [(1.1, fond if j == n - 1 else yy - 0.40), (-1.1, fond if j == n - 1 else yy - 0.40)])), coul if j % 2 == 0 else coul2, 0.55, plomb=0.014)


def _flamme(v, x, y, k=1.0, coul=ORANGE, dedans=JAUNE):
    v.piece(forme([(x - 0.09 * k, y), (x - 0.10 * k, y + 0.16 * k), (x - 0.01 * k, y + 0.34 * k), (x + 0.07 * k, y + 0.16 * k), (x + 0.08 * k, y)]), dedans, plomb=0.008)
    v.piece(forme([(x - 0.17 * k, y), (x - 0.20 * k, y + 0.26 * k), (x - 0.08 * k, y + 0.42 * k), (x + 0.02 * k, y + 0.66 * k), (x + 0.10 * k, y + 0.38 * k), (x + 0.20 * k, y + 0.24 * k), (x + 0.17 * k, y)]), coul, plomb=0.012)


def _poisson(v, x, y, k=1.0, coul=VERT_C, crie=False, angle=0.0, miroir=False):
    with v.ici(x, y, k, angle, miroir):
        if crie:
            v.piece(forme([(0.30, 0.10), (0.52, 0.20), (0.52, -0.16), (0.30, -0.06)]), ROUGE_N, plomb=0.008)
        v.piece(forme([(-0.40, 0.0), (-0.20, 0.24), (0.20, 0.26), (0.54, 0.24 if crie else 0.04), (0.34, 0.02), (0.54, -0.20 if crie else -0.04), (0.20, -0.24), (-0.20, -0.20)]), coul, plomb=0.012)
        v.tache(rond(0.24, 0.12, 0.075), (0.98, 0.97, 0.93), 0.95)
        v.tache(rond(0.26, 0.12, 0.042))
        for i in range(3):
            v.trait(courbe([(0.02 - 0.14 * i, 0.14), (-0.05 - 0.14 * i, 0.0), (0.02 - 0.14 * i, -0.14)], 5), 0.020)
        v.piece(poly((-0.36, 0.0), (-0.70, 0.28), (-0.60, 0.0), (-0.70, -0.28)), coul, plomb=0.012)


def _bonhomme(v, x, y, k, teinte, humeur="etonne", bras_=((-0.24, 0.92), (0.24, 0.92)), regard=0, cheveu=BRUN, angle=0.0):
    with v.ici(x, y, k, angle):
        with v.ici(0, -0.10, 1.12):
            visage(v, humeur=humeur, regard=regard, k=1.25)
            frange(v, cheveu, k=1.25)
            cheveux(v, cheveu, k=1.25)
        for (hx, hy) in bras_:
            bras(v, [(math.copysign(0.10, hx), 0.68), (hx * 0.92, (0.68 + hy) / 2 - 0.06), (hx, hy)], teinte)
        robe(v, teinte, 0.19, plis=2)


def _croissant(v, x, y, r, coul=BLANC):
    v.piece(rond(x, y, r).difference(rond(x + r * 0.45, y + r * 0.15, r * 0.86)), coul, plomb=0.010)


# Les quinze signes, dans l'ordre de la Légende dorée ; le seizième pétale est à nous.

def signe(v, n):
    if n == 0:                                            # la mer monte plus haut que les montagnes
        for x in (-0.42, 0.34):
            v.piece(poly((x - 0.30, -0.10), (x, 0.42), (x + 0.30, -0.10)), VERT, 0.30, plomb=0.012)
        _vagues(v, 0.12, h=0.22)
        _ciel(v, 0x9CC8E8)
    elif n == 1:                                          # puis elle descend, et l'on n'en voit plus rien
        v.piece(rond(0.05, -0.62, 0.34, 0.10), BLEU_C, plomb=0.012)
        _poisson(v, -0.12, -0.34, 0.62, ROSE, angle=0.5)
        v.piece(poly((-1.1, 0.40), (-0.62, 0.36), (-0.36, -0.40), (0.0, -0.66), (0.40, -0.40), (0.62, 0.36), (1.1, 0.40), (1.1, -1.1), (-1.1, -1.1)), 0xC8A264, 0.36, plomb=0.012)
        _ciel(v, 0xF0C878)
    elif n == 2:                                          # les monstres de la mer sortent la tête et crient
        _poisson(v, -0.34, 0.06, 0.92, VERT_C, True, 0.95)
        _poisson(v, 0.52, -0.12, 0.60, ROSE, True, -0.75, True)
        _vagues(v, -0.32, h=0.18, n=2)
        for k in range(3):
            v.trait(courbe([(0.14 + 0.10 * k, 0.80 - 0.02 * k), (0.22 + 0.10 * k, 0.66), (0.22 + 0.10 * k, 0.50 + 0.02 * k)], 5), 0.034, (0.98, 0.93, 0.70))
        _ciel(v, BLEU_N)
    elif n == 3:                                          # la mer brûle
        for x, k in ((-0.55, 0.9), (0.0, 1.25), (0.52, 0.95)):
            _flamme(v, x, -0.16, k, ROUGE if k < 1 else ORANGE)
        _vagues(v, -0.20, h=0.16)
        _ciel(v, 0x5A1A2A)
    elif n == 4:                                          # une rosée de sang sur les arbres ; les oiseaux ne mangent plus
        for x, y in ((-0.42, 0.34), (-0.10, 0.60), (0.26, 0.40), (0.10, 0.10), (-0.32, 0.02), (0.44, 0.10)):
            v.piece(forme([(x, y + 0.12), (x + 0.065, y - 0.02), (x, y - 0.08), (x - 0.065, y - 0.02)]), ROUGE, plomb=0.008)
        for x, m in ((-0.68, 1), (0.68, -1)):
            v.piece(forme([(x - 0.17 * m, -0.52), (x + 0.02 * m, -0.38), (x + 0.10 * m, -0.24), (x + 0.20 * m, -0.30), (x + 0.12 * m, -0.52), (x - 0.02 * m, -0.60)]), GRIS, plomb=0.010)
            v.tache(rond(x + 0.12 * m, -0.31, 0.026))
        v.piece(forme([(-0.62, 0.20), (-0.38, 0.62), (0.0, 0.84), (0.42, 0.62), (0.62, 0.20), (0.30, -0.12), (-0.30, -0.12)]), VERT, 0.34, plomb=0.012)
        v.piece(poly((-0.09, -0.10), (0.09, -0.10), (0.14, -0.66), (-0.14, -0.66)), BRUN, plomb=0.012)
        _sol(v, VERT_C, -0.60)
        _ciel(v, 0xE8C8A0)
    elif n == 5:                                          # les bâtiments s'écroulent
        with v.ici(-0.18, -0.50, 1.0, -0.42):
            v.piece(poly((-0.24, 0.86), (0.24, 0.86), (0.0, 1.32)), ROUGE, plomb=0.012)
            for y in (0.28, 0.60):
                v.piece(poly((-0.07, y - 0.08), (0.07, y - 0.08), (0.07, y + 0.10), (-0.07, y + 0.10)), BLEU_N, plomb=0.010)
            v.piece(poly((-0.22, 0.0), (0.22, 0.10), (0.22, 0.88), (-0.22, 0.88)), BLANC, 0.24, plomb=0.012)
        for x, y, a in ((-0.46, -0.42, 0.4), (0.10, -0.56, 1.0), (0.62, -0.40, 0.2), (-0.62, -0.02, 0.9), (0.72, -0.02, 0.6)):
            with v.ici(x, y, 1.0, a):
                v.piece(poly((-0.10, -0.08), (0.10, -0.08), (0.10, 0.08), (-0.10, 0.08)), BLANC, plomb=0.010)
        _sol(v, 0xC8A264, -0.52)
        _ciel(v, BLEU)
    elif n == 6:                                          # les pierres se battent entre elles
        for x, m, c in ((-0.44, 1, GRIS), (0.44, -1, 0xD8B48C)):
            v.tache(rond(x + 0.02, 0.02, 0.0))
            v.piece(forme([(x - 0.36, -0.20), (x - 0.30, 0.22), (x + 0.02, 0.36), (x + 0.32, 0.18), (x + 0.34, -0.22), (x, -0.36)]), c, plomb=0.014)
            for e in (-0.10, 0.12):
                v.tache(rond(x + e + 0.05 * m, 0.06, 0.060, 0.070), (0.98, 0.97, 0.93), 0.95)
                v.tache(rond(x + e + 0.075 * m, 0.05, 0.034))
            v.trait([(x - 0.17, 0.22 - 0.05 * m), (x - 0.02, 0.17)], 0.034)
            v.trait([(x + 0.04, 0.17), (x + 0.20, 0.22 + 0.05 * m)], 0.034)
            v.trait([(x - 0.10 + 0.05 * m, -0.13), (x + 0.12 + 0.05 * m, -0.13)], 0.034)
        etoile(v, 0.0, 0.42, 0.30, JAUNE, 7, 0.45)
        _sol(v, BRUN, -0.42)
        _ciel(v, 0xB83A2A)
    elif n == 7:                                          # la terre tremble
        _bonhomme(v, -0.30, -0.36, 0.82, ORANGE, angle=0.35)
        v.piece(poly((0.10, 0.02), (0.30, -0.24), (0.16, -0.44), (0.38, -0.72), (0.26, -1.1), (0.62, -1.1), (0.58, -0.70), (0.42, -0.44), (0.52, -0.22), (0.40, 0.02)), NOIR, plomb=0.012)
        _sol(v, 0x9A6A3A, -0.22)
        for k in range(3):
            v.trait([(0.55 + 0.02 * k, 0.55 - 0.20 * k), (0.68, 0.62 - 0.20 * k), (0.78, 0.50 - 0.20 * k), (0.90, 0.58 - 0.20 * k)], 0.030)
        _ciel(v, JAUNE)
    elif n == 8:                                          # la terre devient toute plate
        _bonhomme(v, -0.36, -0.46, 0.92, POURPRE, regard=1, bras_=((-0.17, 0.42), (0.24, 0.94)))
        v.piece(rond(0.50, 0.30, 0.22), OR, plomb=0.012)
        v.piece(poly((-1.1, -0.40), (1.1, -0.40), (1.1, -0.62), (-1.1, -0.62)), VERT_C, 0.5, plomb=0.012)
        v.piece(poly((-1.1, -0.62), (1.1, -0.62), (1.1, -1.1), (-1.1, -1.1)), 0x9A6A3A, 0.5, plomb=0.012)
        _ciel(v, BLEU_C)
    elif n == 9:                                          # les gens sortent des cavernes et ne trouvent plus leurs mots
        for x, k, t in ((-0.26, 0.92, VERT), (0.28, 0.80, ROSE)):
            _bonhomme(v, x, -0.78, k, t, "etonne", ((-0.17, 0.96), (0.17, 0.96)), regard=1 if x < 0 else -1, cheveu=(BRUN if x < 0 else 0xD8943A))
        v.piece(forme([(-0.60, -0.86), (-0.62, 0.02), (-0.30, 0.40), (0.24, 0.42), (0.60, 0.06), (0.62, -0.86)]), NOIR, plomb=0.012)
        v.piece(forme([(-1.1, -1.0), (-0.98, 0.20), (-0.46, 0.76), (0.30, 0.78), (0.94, 0.30), (1.1, -1.0)]), GRIS, 0.34, plomb=0.012)
        _ciel(v, 0x4A5AA8)
    elif n == 10:                                         # les os des morts se relèvent
        v.piece(forme([(-0.30, 0.20), (-0.26, 0.50), (0.0, 0.64), (0.26, 0.50), (0.30, 0.20), (0.15, 0.04), (0.14, -0.10), (-0.14, -0.10), (-0.15, 0.04)]), BLANC, plomb=0.014)
        for c in (-1, 1):
            v.tache(rond(c * 0.125, 0.27, 0.080, 0.092))
            v.tache(rond(c * 0.125 + 0.01, 0.30, 0.022), (0.98, 0.93, 0.60))
            v.trait([(c * 0.06, -0.09), (c * 0.06, 0.0)], 0.018)
        v.tache(poly((-0.03, 0.10), (0.03, 0.10), (0.0, 0.17)))
        for a in (0.55, -0.55):
            with v.ici(0.0, -0.36, 1.0, a):
                for c in (-1, 1):
                    v.piece(unary_union([rond(c * 0.50, 0.055, 0.075), rond(c * 0.50, -0.055, 0.075), poly((0, -0.045), (c * 0.48, -0.045), (c * 0.48, 0.045), (0, 0.045))]), BLANC, plomb=0.010)
        _sol(v, 0x5A7A3A, -0.62)
        _ciel(v, POURPRE)
    elif n == 11:                                         # les étoiles tombent du ciel
        for x, y, r in ((-0.44, 0.20, 0.25), (0.26, 0.42, 0.20), (0.40, -0.18, 0.27), (-0.14, -0.36, 0.18)):
            etoile(v, x, y, r, OR, 5, 0.45, 0.3)
            v.piece(poly((x + 0.02, y + 0.08), (x + 0.12, y + 0.02), (x + 0.42, y + 0.60)), JAUNE, plomb=0.010)
        _sol(v, VERT, -0.62)
        _ciel(v, BLEU_N)
    elif n == 12:                                         # les vivants s'endorment pour de bon : une chandelle que l'on souffle
        v.piece(forme([(-0.02, 0.24), (-0.12, 0.42), (0.02, 0.58), (-0.06, 0.80), (0.12, 0.66), (0.08, 0.44)]), GRIS, plomb=0.010)
        v.trait([(0.0, 0.14), (0.01, 0.24)], 0.030)
        v.piece(poly((-0.12, 0.14), (0.12, 0.14), (0.12, -0.42), (-0.12, -0.42)), BLANC, plomb=0.012)
        v.piece(forme([(-0.36, -0.40), (0.36, -0.40), (0.26, -0.58), (-0.26, -0.58)]), OR, plomb=0.012)
        v.piece(ligne(courbe([(0.30, -0.46), (0.52, -0.40), (0.50, -0.58), (0.30, -0.56)], 6), 0.06), OR, plomb=0.010)
        _sol(v, BRUN, -0.58)
        _ciel(v, 0x2A2A5A)
    elif n == 13:                                         # le ciel et la terre brûlent
        for a in range(7):
            with v.ici(0.0, 0.0, 1.0, math.tau * a / 7):
                _flamme(v, 0.0, 0.36, 0.72, ORANGE if a % 2 else ROUGE)
        v.piece(forme([(-0.26, 0.10), (-0.10, 0.30), (0.04, 0.10), (-0.08, -0.08)]), VERT, plomb=0.010)
        v.piece(forme([(0.10, 0.02), (0.28, 0.12), (0.24, -0.20), (0.06, -0.26)]), VERT, plomb=0.010)
        v.piece(rond(0, 0, 0.42), BLEU, plomb=0.014)
        _ciel(v, 0x4A1018)
    elif n == 14:                                         # un ciel nouveau et une terre nouvelle
        for a, t in ((-0.32, ROSE), (0.0, BLANC), (0.34, JAUNE)):
            v.piece(rond(a, -0.28, 0.055), OR, plomb=0.006)
            for k in range(5):
                q = math.tau * k / 5
                v.piece(rond(a + 0.10 * math.cos(q), -0.28 + 0.10 * math.sin(q), 0.065), t, plomb=0.008)
            v.piece(poly((a - 0.02, -0.30), (a + 0.02, -0.30), (a + 0.02, -0.66), (a - 0.02, -0.66)), VERT, plomb=0.006)
        for r, c in ((0.62, ROUGE), (0.51, OR), (0.40, VERT_C), (0.29, BLEU_C)):
            v.piece(poly(*([(r * math.cos(t), 0.0 + r * math.sin(t)) for t in np.linspace(0, math.pi, 17)] + [((r - 0.11) * math.cos(t), (r - 0.11) * math.sin(t)) for t in np.linspace(math.pi, 0, 17)])), c, plomb=0.010)
        _sol(v, VERT_C, -0.10)
        _ciel(v, 0xBFE4F4)
    else:                                                 # le seizième : une aiguille et son fil d'or
        with v.ici(0.0, 0.0, 1.0, -0.62):
            v.tache(rond(0.0, 0.0, 0.0))
            v.piece(poly((-0.045, 0.60), (0.045, 0.60), (0.055, 0.30), (0.0, -0.74), (-0.055, 0.30)).difference(rond(0, 0.47, 0.024, 0.08)), BLANC, plomb=0.012)
        v.piece(ligne(courbe([(0.28, 0.40), (0.02, 0.62), (-0.46, 0.44), (-0.40, 0.02), (0.10, 0.06), (0.42, -0.14), (0.20, -0.52), (-0.36, -0.50)], 10), 0.075), OR, plomb=0.010)
        _ciel(v, 0x1A6A78)


def mois(v, n):
    """Les douze mois (n de 0 à 11) et leurs travaux, puis quatre trompettes."""
    if n == 0:
        v.piece(forme([(-0.50, 0.05), (0.0, 0.38), (0.50, 0.05), (0.42, -0.14), (-0.42, -0.14)]), 0xD8923E, plomb=0.02)
        for k in range(3):
            v.trait([(-0.22 + 0.2 * k, 0.22), (-0.14 + 0.2 * k, 0.04)], 0.04)
        v.piece(poly((-0.8, -0.14), (0.8, -0.14), (0.8, -0.34), (-0.8, -0.34)), BLANC, plomb=0.02)
    elif n == 1:
        _flamme(v, 0.0, -0.42, 1.35)
        v.piece(poly((-0.6, -0.36), (0.6, -0.36), (0.6, -0.56), (-0.6, -0.56)), BRUN, plomb=0.02)
    elif n == 2:
        v.piece(forme([(0.10, 0.62), (0.44, 0.30), (0.34, -0.02), (0.18, 0.02), (0.22, 0.26), (0.04, 0.40)]), GRIS, plomb=0.02)
        v.piece(poly((0.20, 0.04), (0.34, 0.0), (0.10, -0.62), (-0.04, -0.56)), BRUN, plomb=0.02)
        v.piece(ligne(courbe([(-0.6, -0.5), (-0.34, 0.0), (-0.42, 0.5)], 6), 0.10), VERT, plomb=0.02)
    elif n == 3:
        v.piece(rond(0, 0.14, 0.13), OR, plomb=0.012)
        for k in range(6):
            a = math.tau * k / 6
            v.piece(rond(0.25 * math.cos(a), 0.14 + 0.25 * math.sin(a), 0.15), ROSE, plomb=0.014)
        v.piece(poly((-0.05, 0.0), (0.05, 0.0), (0.05, -0.75), (-0.05, -0.75)), VERT, plomb=0.012)
    elif n == 4:
        v.piece(poly((-0.34, 0.62), (0.52, 0.46), (0.34, 0.30), (0.52, 0.12), (-0.34, 0.02)), ROSE, plomb=0.02)
        v.piece(poly((-0.44, 0.72), (-0.34, 0.72), (-0.34, -0.72), (-0.44, -0.72)), OR, plomb=0.016)
    elif n == 5:
        v.piece(forme([(-0.62, 0.20), (-0.10, 0.56), (0.42, 0.50), (0.10, 0.40), (-0.30, 0.20)]), GRIS, plomb=0.02)
        v.piece(poly((0.32, 0.54), (0.44, 0.50), (0.18, -0.72), (0.06, -0.70)), BRUN, plomb=0.02)
    elif n == 6:
        for a in (-0.42, 0.0, 0.42):
            with v.ici(0.0, -0.36, 1.0, a):
                for k in range(4):
                    for c in (-1, 1):
                        v.piece(rond(c * 0.075, 0.42 + 0.15 * k, 0.07, 0.10), OR, plomb=0.010)
                v.piece(poly((-0.025, -0.3), (0.025, -0.3), (0.025, 0.4), (-0.025, 0.4)), JAUNE, plomb=0.008)
        v.piece(poly((-0.16, -0.30), (0.16, -0.30), (0.16, -0.44), (-0.16, -0.44)), ROUGE, plomb=0.012)
    elif n == 7:
        v.piece(ligne([(-0.50, -0.52), (0.22, 0.44)], 0.10), BRUN, plomb=0.02)
        v.piece(ligne([(0.26, 0.42), (0.56, -0.22)], 0.13), 0xD8923E, plomb=0.02)
    elif n == 8:
        for (x, y) in ((-0.22, 0.20), (0.0, 0.24), (0.22, 0.20), (-0.12, 0.0), (0.12, 0.0), (0.0, -0.20)):
            v.piece(rond(x, y, 0.14), POURPRE, plomb=0.014)
        v.piece(forme([(-0.05, 0.36), (0.18, 0.62), (0.46, 0.50), (0.30, 0.34)]), VERT_C, plomb=0.016)
    elif n == 9:
        for k in range(7):
            v.piece(rond(-0.30 + 0.13 * k, -0.02 - 0.12 * ((k * 3) % 4) , 0.05), OR, plomb=0.010)
        v.piece(forme([(-0.40, 0.62), (0.18, 0.62), (0.34, 0.24), (0.10, 0.12), (-0.34, 0.20)]), 0xC8A264, plomb=0.02)
    elif n == 10:
        v.piece(forme([(-0.22, 0.16), (0.22, 0.16), (0.18, -0.24), (0.0, -0.46), (-0.18, -0.24)]), 0xD8A04A, plomb=0.02)
        v.piece(forme([(-0.30, 0.14), (0.30, 0.14), (0.22, 0.38), (0.0, 0.46), (-0.22, 0.38)]), BRUN, plomb=0.02)
        v.piece(poly((-0.04, 0.44), (0.04, 0.44), (0.06, 0.64), (-0.02, 0.64)), BRUN, plomb=0.012)
    elif n == 11:
        v.piece(poly((-0.34, 0.48), (0.34, 0.48), (0.22, 0.02), (-0.22, 0.02)), OR, plomb=0.02)
        v.piece(poly((-0.05, 0.02), (0.05, 0.02), (0.05, -0.36), (-0.05, -0.36)), OR, plomb=0.012)
        v.piece(poly((-0.28, -0.36), (0.28, -0.36), (0.28, -0.48), (-0.28, -0.48)), OR, plomb=0.016)
    else:
        with v.ici(0.0, 0.0, 1.0, (0.7, 2.4, 0.7, 2.4)[n - 12]):
            v.piece(poly((-0.62, -0.05), (0.22, -0.05), (0.62, -0.28), (0.62, 0.28), (0.22, 0.05), (-0.62, 0.05)), OR, plomb=0.02)
            v.piece(poly((-0.30, -0.06), (0.10, -0.06), (0.06, -0.46), (-0.26, -0.40)), ROUGE, plomb=0.016)


INSTRUMENTS = ["harpe", "viele", "luth", "flute", "cornemuse", "cloches", "orgue", "tambourin", "trompette", "psalterion", "roue", "rebec", "cymbales", "pan", "chalemie", "triangle"]


def musicien(v, n):
    """Un vieux roi, une couronne, une fiole d'or dans une main, un instrument dans l'autre."""
    teinte = (ROUGE, VERT, POURPRE, ORANGE, 0x3A6CD8, VERT_C, ROUGE, OR)[n % 8]
    quoi = INSTRUMENTS[n]
    with v.ici(0.30, -0.20):
        _instrument(v, quoi)
    # La fiole, bien visible : c'est le signe de cette rose.
    v.piece(poly((-0.66, 0.06), (-0.54, 0.06), (-0.54, 0.18), (-0.66, 0.18)), BLANC, plomb=0.010)
    v.piece(forme([(-0.64, 0.08), (-0.56, 0.08), (-0.43, -0.12), (-0.48, -0.28), (-0.72, -0.28), (-0.77, -0.12)]), OR, plomb=0.014)
    with v.ici(0.0, -1.24, 1.72):
        bras(v, [(-0.10, 0.68), (-0.24, 0.58), (-0.31, 0.62)], teinte)
        bras(v, [(0.10, 0.68), (0.24, 0.60), (0.20, 0.66)], teinte)
        couronne(v, k=1.05)
        visage(v, k=1.05, regard=(-1, 1, 0)[n % 3], humeur=("doux", "etonne")[n % 5 == 3])
        if n % 4 != 2:
            barbe(v, (BLANC, GRIS, BRUN, BLANC, 0xC8762A)[n % 5], long=0.6 + 0.3 * (n % 3), k=1.05)
        cheveux(v, (BLANC, GRIS, BRUN, BLANC, 0xC8762A)[n % 5], k=1.05)
        aureole(v, r=0.185, coul=(OR, ROUGE)[n % 2])
        robe(v, teinte, 0.24, 0.15, 0.13, plis=0)
    _ciel(v, (BLEU_N, 0x9C1622, BLEU, 0x1B5A3C)[n % 4])


def _instrument(v, quoi):
    if quoi == "harpe":
        for k in range(4):
            v.trait([(0.0 + 0.09 * k, -0.24), (0.0 + 0.09 * k, 0.26 - 0.02 * k)], 0.014, (0.96, 0.92, 0.70))
        cadre_ = forme([(-0.12, -0.34), (0.40, -0.10), (0.44, 0.20), (0.20, 0.36), (-0.10, 0.44)])
        v.piece(cadre_.difference(forme([(-0.03, -0.20), (0.30, -0.04), (0.32, 0.14), (0.16, 0.25), (-0.03, 0.30)])), OR, plomb=0.014)
    elif quoi in ("viele", "rebec", "luth"):
        with v.ici(0.10, 0.02, 1.0, 0.6):
            v.piece(poly((-0.035, 0.10), (0.035, 0.10), (0.035, 0.52), (-0.035, 0.52)), BRUN, plomb=0.012)
            v.piece(rond(0.0, -0.10, 0.055), NOIR, plomb=0.010)
            large = 0.24 if quoi == "luth" else 0.17
            v.piece(forme([(-large, -0.12), (-large * 0.6, 0.12), (0.0, 0.20), (large * 0.6, 0.12), (large, -0.12), (0.0, -0.36)]), 0xD8923E if quoi != "rebec" else 0xB0502A, plomb=0.014)
        if quoi != "luth":
            v.piece(ligne([(-0.16, -0.16), (0.42, 0.20)], 0.035), BLANC, plomb=0.008)
    elif quoi in ("flute", "chalemie", "trompette"):
        with v.ici(0.05, 0.22, 1.0, -0.75):
            bout = {"flute": 0.045, "chalemie": 0.13, "trompette": 0.19}[quoi]
            for k in range(4 if quoi != "trompette" else 0):
                v.tache(rond(0.20 + 0.09 * k, 0.0, 0.018))
            v.piece(poly((0.0, -0.035), (0.50, -0.045), (0.72, -bout), (0.72, bout), (0.50, 0.045), (0.0, 0.035)), OR if quoi == "trompette" else 0xB0702A, plomb=0.012)
    elif quoi == "cornemuse":
        for a in (0.3, 0.9):
            with v.ici(0.10, 0.10, 1.0, a - 1.2):
                v.piece(poly((-0.03, 0.0), (0.03, 0.0), (0.05, 0.48), (-0.05, 0.48)), BRUN, plomb=0.010)
        v.piece(forme([(-0.12, 0.0), (0.02, 0.20), (0.28, 0.14), (0.36, -0.08), (0.14, -0.24), (-0.08, -0.18)]), VERT_C, plomb=0.014)
    elif quoi == "cloches":
        for k in range(3):
            x = -0.06 + 0.20 * k
            v.piece(forme([(x - 0.085, -0.12), (x - 0.05, 0.10), (x, 0.15), (x + 0.05, 0.10), (x + 0.085, -0.12)]), OR, plomb=0.012)
        v.piece(poly((-0.18, 0.17), (0.48, 0.17), (0.48, 0.24), (-0.18, 0.24)), BRUN, plomb=0.010)
    elif quoi == "orgue":
        for k in range(5):
            x = -0.10 + 0.115 * k
            v.piece(poly((x - 0.045, -0.10), (x + 0.045, -0.10), (x + 0.045, 0.16 + 0.07 * k), (x - 0.045, 0.16 + 0.07 * k)), GRIS if k % 2 else BLANC, plomb=0.010)
        v.piece(poly((-0.20, -0.30), (0.46, -0.30), (0.46, -0.10), (-0.20, -0.10)), 0xB0702A, plomb=0.014)
    elif quoi == "tambourin":
        v.piece(rond(0.14, 0.04, 0.18), BLANC, plomb=0.012)
        v.piece(rond(0.14, 0.04, 0.26), ROUGE, plomb=0.014)
    elif quoi == "psalterion":
        for k in range(4):
            v.trait([(-0.08 + 0.03 * k, -0.12 + 0.10 * k), (0.40 - 0.03 * k, -0.12 + 0.10 * k)], 0.014)
        v.piece(poly((-0.16, -0.24), (0.48, -0.24), (0.34, 0.26), (-0.02, 0.26)), 0xE0B060, plomb=0.014)
    elif quoi == "roue":
        v.piece(ligne([(0.42, -0.14), (0.54, -0.08), (0.54, 0.06)], 0.035), GRIS, plomb=0.008)
        v.piece(poly((-0.10, 0.02), (0.28, 0.06), (0.26, 0.14), (-0.10, 0.12)), BLANC, plomb=0.010)
        v.piece(forme([(-0.20, 0.0), (0.0, 0.18), (0.34, 0.12), (0.42, -0.12), (0.18, -0.26), (-0.12, -0.20)]), 0xB0502A, plomb=0.014)
    elif quoi == "cymbales":
        for c in (-1, 1):
            v.piece(rond(0.14 + c * 0.09, 0.06, 0.055, 0.23, 10 * c), OR, plomb=0.012)
    elif quoi == "pan":
        for k in range(5):
            x = -0.10 + 0.10 * k
            v.piece(poly((x - 0.045, 0.16), (x + 0.045, 0.16), (x + 0.045, -0.26 + 0.07 * k), (x - 0.045, -0.26 + 0.07 * k)), 0xD8B060 if k % 2 else 0xB0702A, plomb=0.010)
    else:
        v.piece(ligne([(0.0, -0.18), (0.40, -0.18), (0.20, 0.20), (0.0, -0.18)], 0.050), GRIS, plomb=0.010)
        v.piece(ligne([(0.32, 0.10), (0.50, 0.30)], 0.040), OR, plomb=0.008)


def zodiaque(v, n):
    """Les douze signes du ciel (n de 0 à 11), puis quatre étoiles."""
    if n == 0:                                            # bélier
        for c in (-1, 1):
            v.piece(ligne(courbe([(c * 0.10, 0.20), (c * 0.34, 0.46), (c * 0.52, 0.18), (c * 0.34, 0.02)], 7), 0.13), OR, plomb=0.014)
        v.piece(forme([(-0.20, 0.24), (0.20, 0.24), (0.13, -0.36), (-0.13, -0.36)]), BLANC, plomb=0.016)
    elif n == 1:                                          # taureau
        for c in (-1, 1):
            v.piece(forme([(c * 0.16, 0.16), (c * 0.46, 0.24), (c * 0.48, 0.60), (c * 0.34, 0.34), (c * 0.14, 0.32)]), BLANC, plomb=0.014)
        v.piece(rond(0, -0.26, 0.20, 0.13), ROSE, plomb=0.014)
        v.piece(forme([(-0.28, 0.24), (0.28, 0.24), (0.17, -0.38), (-0.17, -0.38)]), 0xB0502A, plomb=0.016)
    elif n == 2:                                          # gémeaux
        for c in (-1, 1):
            with v.ici(c * 0.20, -0.62, 1.15):
                visage(v, regard=-c, k=1.2)
                cheveux(v, (BRUN, OR)[c > 0], k=1.2)
                robe(v, (ROUGE, VERT)[c > 0], 0.15, plis=0)
    elif n == 3:                                          # écrevisse
        for c in (-1, 1):
            v.piece(forme([(c * 0.22, 0.20), (c * 0.52, 0.36), (c * 0.40, 0.62), (c * 0.34, 0.40), (c * 0.20, 0.46)]), ROUGE, plomb=0.014)
            for k in range(3):
                v.piece(ligne([(c * 0.22, 0.02 - 0.14 * k), (c * 0.50, -0.06 - 0.16 * k)], 0.055), ROUGE, plomb=0.008)
        v.piece(forme([(-0.24, 0.12), (0.0, 0.26), (0.24, 0.12), (0.18, -0.30), (0.0, -0.44), (-0.18, -0.30)]), ORANGE, plomb=0.016)
    elif n == 4:                                          # lion
        for c in (-1, 1):
            v.tache(rond(c * 0.09, 0.05, 0.04))
        v.piece(rond(0, 0.0, 0.25), JAUNE, plomb=0.012)
        v.tache(rond(0, -0.08, 0.05, 0.035))
        for c in (-1, 1):
            v.tache(rond(c * 0.09, 0.05, 0.038))
        pts = [(math.cos(math.tau * k / 24) * (0.56 if k % 2 else 0.40), math.sin(math.tau * k / 24) * (0.56 if k % 2 else 0.40)) for k in range(24)]
        v.piece(poly(*pts), ORANGE, plomb=0.016)
    elif n == 5:                                          # vierge
        with v.ici(0.0, -0.80, 1.45):
            visage(v)
            cheveux(v, OR, longs=True)
            robe(v, BLANC, 0.18, plis=2)
    elif n == 6:                                          # balance
        for c in (-1, 1):
            v.piece(poly((c * 0.18, -0.12), (c * 0.62, -0.12), (c * 0.52, -0.28), (c * 0.28, -0.28)), OR, plomb=0.014)
            v.trait([(c * 0.40, 0.36), (c * 0.20, -0.12)], 0.02)
            v.trait([(c * 0.40, 0.36), (c * 0.60, -0.12)], 0.02)
        v.piece(poly((-0.54, 0.34), (0.54, 0.34), (0.54, 0.43), (-0.54, 0.43)), OR, plomb=0.012)
        v.piece(poly((-0.045, 0.56), (0.045, 0.56), (0.045, -0.56), (-0.045, -0.56)), OR, plomb=0.012)
    elif n == 7:                                          # scorpion
        v.piece(ligne(courbe([(0.0, -0.30), (0.38, -0.20), (0.48, 0.22), (0.18, 0.48), (0.02, 0.34)], 8), 0.14), ORANGE, plomb=0.012)
        v.piece(forme([(-0.22, -0.10), (0.0, 0.02), (0.14, -0.20), (0.0, -0.46), (-0.20, -0.36)]), ORANGE, plomb=0.016)
        for c in (-0.42, -0.20):
            v.piece(ligne([(-0.14, -0.10), (c, 0.16), (c - 0.02, 0.34)], 0.09), ORANGE, plomb=0.010)
    elif n == 8:                                          # sagittaire
        v.piece(poly((0.62, 0.62), (0.30, 0.52), (0.52, 0.30)), GRIS, plomb=0.012)
        v.piece(ligne([(-0.50, -0.50), (0.48, 0.48)], 0.06), BRUN, plomb=0.010)
        v.piece(ligne(courbe([(-0.18, 0.60), (0.36, 0.36), (0.60, -0.18)], 8), 0.09), OR, plomb=0.012)
        v.trait([(-0.18, 0.60), (-0.10, -0.10), (0.60, -0.18)], 0.02, (0.95, 0.93, 0.85))
    elif n == 9:                                          # chèvre à queue de poisson
        v.piece(ligne(courbe([(0.0, 0.40), (0.10, 0.62), (0.34, 0.60)], 6), 0.08), OR, plomb=0.010)
        v.piece(forme([(-0.44, 0.20), (-0.10, 0.44), (0.10, 0.20), (0.06, -0.10), (-0.18, -0.02), (-0.40, 0.06)]), BLANC, plomb=0.014)
        v.piece(ligne(courbe([(0.02, 0.0), (0.24, -0.30), (0.02, -0.46), (-0.24, -0.34), (-0.40, -0.54)], 8), 0.16), VERT_C, plomb=0.014)
    elif n == 10:                                         # verseau
        v.piece(forme([(0.02, 0.30), (-0.20, -0.06), (-0.44, -0.54), (0.10, -0.54), (0.10, 0.0)]), BLEU_C, plomb=0.014)
        with v.ici(0.18, 0.28, 1.0, 1.1):
            v.piece(forme([(-0.10, 0.24), (0.10, 0.24), (0.20, -0.06), (0.10, -0.26), (-0.10, -0.26), (-0.20, -0.06)]), OR, plomb=0.016)
    elif n == 11:                                         # poissons
        _poisson(v, 0.04, 0.22, 0.82, BLEU_C)
        _poisson(v, -0.04, -0.24, 0.82, ROSE, miroir=True)
    else:
        etoile(v, 0, 0, 0.52, OR, 8, 0.44)


def _christ(v, juge):
    """Au cœur de la rose, en majesté : la main levée, un livre."""
    with v.ici(0.0, -0.66, 1.08):
        visage(v)
        barbe(v, BRUN, long=0.4)
        cheveux(v, BRUN, longs=True)
        for a in (0.0, math.pi / 2, math.pi):
            with v.ici(0.0, 0.885, 1.0, a):
                v.piece(poly((0.06, -0.026), (0.165, -0.040), (0.165, 0.040), (0.06, 0.026)), ROUGE, plomb=0.008)
        aureole(v, r=0.175)
        v.piece(poly((0.06, 0.40), (0.21, 0.44), (0.19, 0.58), (0.04, 0.54)), BLANC if juge else ROUGE_N, plomb=0.010)
        bras(v, [(0.10, 0.70), (0.19, 0.52), (0.13, 0.46)], BLANC)
        bras(v, [(-0.10, 0.70), (-0.22, 0.62), (-0.21, 0.80)], BLANC)
        robe(v, BLANC, 0.24, plis=3)
        manteau(v, ROUGE if juge else 0x3A6CD8, 0, 0.28)


def rose(px, nord):
    tour = unary_union([a.buffer(0.03) for a in ajours()])
    v = Verriere((-RAYON, -RAYON, RAYON, RAYON), px, tour, 1451 if nord else 1452)
    _christ(v, nord)
    for k in range(6):
        a = math.pi / 2 + math.tau * k / 6
        etoile(v, 0.80 * math.cos(a), 0.80 * math.sin(a), 0.17, OR, 6, 0.5, a)
    v.piece(rond(0, 0, 1.2), BLEU if nord else ROUGE, 0.24, plomb=0.016, varie=0.18)
    for k in range(PETALES):
        a = math.pi / 2 - k * ARC
        ou = petale(k, 0.03)
        # L'image au plus large du pétale, dans un rond perlé ; le reste est du feuillage de verre.
        r = 3.36
        with v.ici(r * math.cos(a), r * math.sin(a), 0.535), v.dans(rond(0, 0, 1.03)):
            (signe if nord else musicien)(v, k)
        fond, fil = ((ROUGE, OR), (BLEU, BLANC))[k % 2] if nord else ((BLEU, OR), (0x1B6A44, BLANC))[k % 2]
        v.piece(rond(r * math.cos(a), r * math.sin(a), 0.60), fil, 0.20, plomb=0.014)
        for q, rr, t in ((4.08, 0.12, OR), (2.62, 0.13, OR), (2.30, 0.10, fil), (2.04, 0.08, OR)):
            v.piece(rond(q * math.cos(a), q * math.sin(a), rr), t, plomb=0.012)
        v.piece(ou, fond, 0.24, plomb=0.014, varie=0.18)
    for k in range(PETALES):
        a = math.pi / 2 - (k + 0.5) * ARC
        # Les douze mois (ou les douze signes du ciel), et quatre anges de cuivre aux quatre coins.
        coin = k % 4 == 1
        n = 12 + k // 4 if coin else k - (k + 2) // 4
        with v.ici(4.80 * math.cos(a), 4.80 * math.sin(a), 0.40):
            (mois if nord else zodiaque)(v, n)
        fond = ((BLEU_N, 0x1B6A44, 0x9C1622, BLEU) if nord else (0x9C1622, BLEU_N, POURPRE, BLEU))[k % 4]
        v.piece(quatrefeuille(k, 0.03), fond, 0.26, plomb=0.014, varie=0.16)
        v.piece(ecoincon(k, 0.03), (JAUNE, ROUGE, BLANC, BLEU_C)[k % 4], 0.22, plomb=0.012)
    return v.rendre(patine=0.36, halo=0.18)


def rose_nord(px):
    return rose(px, True)


def rose_sud(px):
    return rose(px, False)
