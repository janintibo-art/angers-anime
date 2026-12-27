"""Les figures des vitraux (voir vitraux.py) : des gens de verre, à grands yeux, en quelques morceaux. Les pieds en (0, 0), haut de 1."""
import math

import numpy as np

from verre import courbe, forme, ligne, poly, rond

BLEU, BLEU_N, BLEU_C = 0x2450C0, 0x122A80, 0x6FA6EE
ROUGE, ROUGE_N, ROSE = 0xC81E28, 0x7E0F1C, 0xE88A92
VERT, VERT_C, JAUNE, OR, ORANGE = 0x1F8050, 0x7CBF5A, 0xF7DE80, 0xF2B22C, 0xE8782A
BLANC, GRIS, POURPRE, BRUN, CHAIR = 0xEAF0E6, 0xA9B8C4, 0x74308E, 0x6A3E22, 0xF1C9A0
NOIR = 0x17121C


def aureole(v, x=0.0, y=0.885, r=0.150, coul=OR, rayons=0):
    v.piece(rond(x, y, r * 0.80), JAUNE if coul == OR else BLANC, plomb=0.010)
    v.piece(rond(x, y, r), coul, plomb=0.016)
    for k in range(rayons):
        a = math.tau * k / rayons
        v.trait([(x + r * 0.82 * math.cos(a), y + r * 0.82 * math.sin(a)), (x + r * 0.97 * math.cos(a), y + r * 0.97 * math.sin(a))], 0.010)


def visage(v, x=0.0, y=0.880, k=1.0, peau=CHAIR, regard=0.0, humeur="doux", yeux="ouverts", nez=True):
    """La tête, et ce que le peintre y a mis : de grands yeux, un nez, une bouche."""
    v.piece(forme([(x - 0.072 * k, y + 0.03 * k), (x - 0.064 * k, y - 0.045 * k), (x, y - 0.100 * k), (x + 0.064 * k, y - 0.045 * k), (x + 0.072 * k, y + 0.03 * k), (x, y + 0.088 * k)]), peau, plomb=0.010, varie=0.03)
    for c in (-1, 1):
        ex, ey = x + (c * 0.031 + regard * 0.010) * k, y + 0.002 * k
        if yeux == "ouverts":
            v.tache(rond(ex, ey, 0.0190 * k, 0.0205 * k), (0.98, 0.97, 0.93), 0.95)
            v.tache(rond(ex + regard * 0.006 * k, ey - 0.001 * k, 0.0125 * k, 0.0165 * k))
            v.tache(rond(ex + regard * 0.006 * k + 0.004 * k, ey + 0.007 * k, 0.0042 * k), (1.0, 1.0, 1.0), 0.95)
            v.trait(courbe([(ex - 0.024 * k, ey + 0.006 * k), (ex - 0.013 * k, ey + 0.019 * k), (ex + 0.013 * k, ey + 0.019 * k), (ex + 0.024 * k, ey + 0.006 * k)], 5), 0.0062 * k)
        else:
            v.trait([(ex - 0.020 * k, ey + 0.002 * k), (ex, ey - 0.007 * k), (ex + 0.020 * k, ey + 0.002 * k)], 0.0070 * k)
        haut = {"doux": (0.036, 0.044), "triste": (0.034, 0.052), "fache": (0.050, 0.034), "etonne": (0.049, 0.055)}[humeur]
        v.trait([(ex + c * 0.022 * k, ey + haut[0] * k), (ex - c * 0.014 * k, ey + haut[1] * k)], 0.0055 * k)
    if nez:
        v.trait([(x + regard * 0.008 * k, y - 0.012 * k), (x + (0.006 + regard * 0.012) * k, y - 0.036 * k), (x + regard * 0.006 * k, y - 0.039 * k)], 0.0045 * k)
    bouche = {"doux": [(-0.018, -0.058), (0.0, -0.065), (0.018, -0.058)], "triste": [(-0.016, -0.064), (0.0, -0.057), (0.016, -0.064)],
              "fache": [(-0.018, -0.062), (0.018, -0.062)], "etonne": [(0.0, -0.056), (0.008, -0.062), (0.0, -0.069), (-0.008, -0.062), (0.0, -0.056)]}[humeur]
    v.trait([(x + a * k, y + b * k) for a, b in bouche], 0.0060 * k)


def cou(v, x=0.0, y=0.880, k=1.0, peau=0xE4B48A):
    v.piece(poly((x - 0.034 * k, y - 0.05 * k), (x + 0.034 * k, y - 0.05 * k), (x + 0.046 * k, y - 0.150 * k), (x - 0.046 * k, y - 0.150 * k)), peau, plomb=0.008, varie=0.03)


def cheveux(v, coul=BRUN, x=0.0, y=0.880, k=1.0, longs=False):
    if longs:                       # deux longues mèches, de chaque côté du cou
        cou(v, x, y, k)
        for c in (-1, 1):
            v.piece(forme([(x + c * 0.030 * k, y + 0.06 * k), (x + c * 0.100 * k, y + 0.035 * k), (x + c * 0.118 * k, y - 0.10 * k), (x + c * 0.128 * k, y - 0.26 * k), (x + c * 0.070 * k, y - 0.24 * k), (x + c * 0.052 * k, y - 0.10 * k)]), coul, plomb=0.010)
            v.trait(courbe([(x + c * 0.088 * k, y - 0.02 * k), (x + c * 0.092 * k, y - 0.12 * k), (x + c * 0.098 * k, y - 0.22 * k)], 6), 0.006 * k)
    v.piece(forme([(x - 0.090 * k, y - 0.045 * k), (x - 0.098 * k, y + 0.03 * k), (x - 0.055 * k, y + 0.108 * k), (x + 0.055 * k, y + 0.108 * k), (x + 0.098 * k, y + 0.03 * k), (x + 0.090 * k, y - 0.045 * k), (x, y - 0.015 * k)]), coul, plomb=0.010)


def frange(v, coul=BRUN, x=0.0, y=0.880, k=1.0):
    v.piece(forme([(x - 0.080 * k, y + 0.020 * k), (x - 0.050 * k, y + 0.048 * k), (x - 0.012 * k, y + 0.034 * k), (x + 0.030 * k, y + 0.050 * k), (x + 0.080 * k, y + 0.020 * k), (x + 0.062 * k, y + 0.092 * k), (x, y + 0.110 * k), (x - 0.062 * k, y + 0.092 * k)]), coul, plomb=0.008)


def barbe(v, coul=GRIS, x=0.0, y=0.880, k=1.0, long=1.0):
    v.piece(forme([(x - 0.066 * k, y - 0.020 * k), (x - 0.030 * k, y - 0.046 * k), (x, y - 0.040 * k), (x + 0.030 * k, y - 0.046 * k), (x + 0.066 * k, y - 0.020 * k), (x + 0.050 * k, y - 0.10 * k), (x, y - (0.10 + 0.075 * long) * k), (x - 0.050 * k, y - 0.10 * k)]), coul, plomb=0.008)
    v.trait([(x - 0.020 * k, y - 0.058 * k), (x, y - 0.054 * k), (x + 0.020 * k, y - 0.058 * k)], 0.006 * k)


def couronne(v, x=0.0, y=0.965, k=1.0, coul=OR):
    v.piece(poly((x - 0.085 * k, y - 0.012 * k), (x + 0.085 * k, y - 0.012 * k), (x + 0.105 * k, y + 0.095 * k), (x + 0.050 * k, y + 0.045 * k), (x, y + 0.115 * k), (x - 0.050 * k, y + 0.045 * k), (x - 0.105 * k, y + 0.095 * k)), coul, plomb=0.012)
    for c, t in ((-0.045, ROUGE), (0.0, BLEU), (0.045, ROUGE)):
        v.piece(rond(x + c * k, y + 0.014 * k, 0.014 * k), t, plomb=0.006)


def voile(v, coul=BLANC, x=0.0, y=0.880, k=1.0):
    v.piece(forme([(x - 0.130 * k, y - 0.170 * k), (x - 0.112 * k, y + 0.020 * k), (x - 0.062 * k, y + 0.116 * k), (x + 0.062 * k, y + 0.116 * k), (x + 0.112 * k, y + 0.020 * k), (x + 0.130 * k, y - 0.170 * k), (x, y - 0.140 * k)]), coul, plomb=0.012)


def robe(v, coul, large=0.20, epaules=0.125, taille=0.085, bas=0.0, plis=4, haut=0.765, coupe=None):
    v.piece(forme([(-epaules, haut - 0.03), (-taille, 0.50), (-large, bas + 0.03), (-large * 0.6, bas), (large * 0.6, bas), (large, bas + 0.03), (taille, 0.50), (epaules, haut - 0.03), (0.045, haut + 0.02), (-0.045, haut + 0.02)], 6), coul, coupe, plomb=0.014, etire=2.3)
    for k in range(plis):
        u = (k + 0.5) / plis * 2 - 1
        v.trait(courbe([(u * taille * 0.8, 0.52), (u * large * 0.62 + 0.012 * math.sin(k * 2.1), 0.28), (u * large * 0.86, bas + 0.04)], 6), 0.008)


def manteau(v, coul, cote=0, large=0.27, bas=0.05, coupe=None):
    """Un manteau ouvert : deux pans (cote = 0), ou un seul jeté sur l'épaule."""
    for c in ((-1, 1) if cote == 0 else (cote,)):
        v.piece(forme([(c * 0.045, 0.785), (c * 0.150, 0.735), (c * 0.205, 0.45), (c * large, bas + 0.03), (c * large * 0.62, bas), (c * 0.115, 0.42), (c * 0.070, 0.68)], 6), coul, coupe, plomb=0.014, etire=2.3)
        v.trait(courbe([(c * 0.130, 0.70), (c * 0.165, 0.42), (c * large * 0.80, bas + 0.06)], 6), 0.008)


def bras(v, pts, coul, main=CHAIR, gros=0.072):
    """Un bras : l'épaule, le coude, la main."""
    v.piece(rond(pts[-1][0], pts[-1][1], 0.031), main, plomb=0.008, varie=0.03)
    p = np.array(pts, float)
    p[-1] += (p[-2] - p[-1]) * 0.16
    v.piece(ligne([tuple(q) for q in p], gros), coul, plomb=0.012)


def genoux(v, coul, sens=1):
    """Une figure à genoux, tournée vers la droite (sens = 1)."""
    v.piece(forme([(-0.11 * sens, 0.58), (-0.15 * sens, 0.34), (-0.34 * sens, 0.06), (-0.33 * sens, 0.0), (0.16 * sens, 0.0), (0.20 * sens, 0.10), (0.13 * sens, 0.32), (0.11 * sens, 0.56), (0.03 * sens, 0.62), (-0.04 * sens, 0.62)], 6), coul, plomb=0.014)
    v.trait(courbe([(0.05 * sens, 0.42), (0.08 * sens, 0.22), (0.02 * sens, 0.04)], 6), 0.008)
    v.trait(courbe([(-0.06 * sens, 0.40), (-0.12 * sens, 0.20), (-0.24 * sens, 0.05)], 6), 0.008)


def ailes(v, coul=ROUGE, coul2=JAUNE, k=1.0):
    for c in (-1, 1):
        v.piece(forme([(c * 0.08, 0.74), (c * 0.24 * k, 0.98 * (0.9 + 0.1 * k)), (c * 0.36 * k, 0.86), (c * 0.33 * k, 0.60), (c * 0.24 * k, 0.32), (c * 0.13, 0.52)], 6), coul, plomb=0.014)
        v.piece(forme([(c * 0.10, 0.70), (c * 0.22 * k, 0.88), (c * 0.28 * k, 0.78), (c * 0.24 * k, 0.60), (c * 0.14, 0.58)], 6), coul2, plomb=0.010)
        for i in range(3):
            v.trait([(c * (0.17 + 0.05 * i) * k, 0.60 - 0.05 * i), (c * (0.21 + 0.045 * i) * k, 0.44 + 0.03 * i)], 0.008)


def etoile(v, x, y, r, coul=OR, branches=8, creux=0.42, tourne=0.0, coeur=JAUNE):
    pts = []
    for k in range(branches * 2):
        a, q = math.pi / 2 + tourne + math.pi * k / branches, r if k % 2 == 0 else r * creux
        pts.append((x + q * math.cos(a), y + q * math.sin(a)))
    v.piece(rond(x, y, r * creux * 0.62), coeur, plomb=0.008)
    v.piece(poly(*pts), coul, plomb=0.012)
