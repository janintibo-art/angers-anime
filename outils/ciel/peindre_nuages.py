"""Peint le tour d'horizon des cumulus, lu par shaders/ciel.gdshader.

Utilisation :  python3 outils/ciel/peindre_nuages.py textures/nuages.png

Une image de 360 degrés de large, qui se raccorde à elle-même ; en hauteur, la tangente de l'élévation, de -0,02 (en
bas) à HAUT. Quatre valeurs par point :
  rouge : à l'intérieur du nuage au-dessus de 0,5 (une distance au bord, pour un trait net à toutes les tailles) ;
  vert, bleu : vers où regarde la boule la plus proche, en hauteur et de côté (0,5 = de face), pour l'éclairer ;
  alpha : la distance du nuage (0 proche, 1 noyé dans la brume de l'horizon).
"""
import sys

import numpy as np
from PIL import Image

LARGE, HAUTE = 2560, 360
HAUT, BAS = 0.86, -0.02
PAR_RADIAN = LARGE / (2 * np.pi)
alea = np.random.default_rng(49)


def bruit(cases_x, cases_y):
    """Un bruit doux qui se raccorde en largeur."""
    g = alea.random((cases_y + 2, cases_x))
    x = np.arange(LARGE) * cases_x / LARGE
    y = np.arange(HAUTE) * cases_y / HAUTE
    i, j = x.astype(int), y.astype(int)
    fx, fy = x - i, (y - j)[:, None]
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    a = g[j][:, i] * (1 - fx) + g[j][:, (i + 1) % cases_x] * fx
    b = g[j + 1][:, i] * (1 - fx) + g[j + 1][:, (i + 1) % cases_x] * fx
    return a * (1 - fy) + b * fy - 0.5


GRAIN = 0.70 * bruit(130, 18) + 0.30 * bruit(360, 50)
FIN = bruit(640, 90)
FRISE = bruit(90, 12)
image = np.zeros((HAUTE, LARGE, 4), np.float32)
image[..., 1:3] = 0.5


def ligne(tangente):
    return (HAUT - tangente) / (HAUT - BAS) * HAUTE


def massif(azimut, large, haut, base, taille, loin):
    """Un cumulus : des boules serrées sous une bosse, assises sur une base plate. Angles en degrés."""
    demi = np.radians(large) / 2 * PAR_RADIAN
    monte = haut * PAR_RADIAN
    pied = ligne(base)
    r0 = np.radians(taille) * PAR_RADIAN
    bosses = [(alea.uniform(-0.75, 0.75), alea.uniform(0.18, 0.42), alea.uniform(0.45, 1.0)) for _ in range(alea.integers(2, 5))]
    bosses.append((alea.uniform(-0.25, 0.25), 0.5, 1.0))
    boules = []
    for _ in range(int(3.4 * demi * monte / (r0 * r0)) + 14):
        x = alea.uniform(-1, 1)
        cime = max(h * np.exp(-((x - c) / l) ** 2) for c, l, h in bosses) * (1 - abs(x) ** 5)
        y = alea.uniform(0, 1) ** 0.75 * cime
        r = r0 * alea.uniform(0.55, 1.25) * (1.12 - 0.62 * y) * (1 - 0.45 * abs(x) ** 3)
        boules.append((y, x * demi, y * monte + r * 0.25, r))
    boules.sort(key=lambda b: -b[0])                    # celles du bas passent devant
    centre = azimut / 360 * LARGE
    colonnes = np.arange(int(centre - demi * 1.25 - 2 * r0), int(centre + demi * 1.25 + 2 * r0))
    dx, dy = np.meshgrid(colonnes - centre, pied - np.arange(HAUTE))
    ici = colonnes % LARGE
    grain, fin = GRAIN[:, ici], FIN[:, ici]
    dedans = np.full(dx.shape, -30.0, np.float32)
    ny, nx = np.full(dx.shape, 0.0, np.float32), np.zeros(dx.shape, np.float32)
    for _, bx, by, r in boules:
        ux, uy = (dx - bx) / r, (dy - by) / r
        d = (1 - np.hypot(ux, uy) + 0.50 * grain + 0.07 * fin) * r
        dedans = np.maximum(dedans, d)
        m = d > 0
        ny[m], nx[m] = (uy + 0.9 * grain)[m], (ux + 0.35 * fin)[m]
    # Le dessous est plat, à peine ondulé, et à l'ombre.
    dessous = dy + 5 * r0 / 20 * FRISE[:, ici] * 2 + 2.0 * fin
    dedans = np.minimum(dedans, dessous)
    ny -= 0.75 * np.clip(1 - dy / (0.42 * monte + r0), 0, 1)
    ny += 0.30 * np.clip(dy / (monte + 1) - 0.45, 0, 1)
    m = dedans > -8
    lieu = np.ix_(np.arange(HAUTE), ici)
    avant = image[lieu]
    neuf = np.stack([0.5 + dedans / 16, 0.5 + 0.5 * ny / 1.3, 0.5 + 0.5 * nx / 1.3, np.full(dx.shape, loin)], -1)
    couvre = dedans > 0
    avant[couvre] = neuf[couvre]
    bord = m & ~couvre
    avant[bord, 0] = np.maximum(avant[bord, 0], neuf[bord, 0])
    vide = bord & (avant[..., 0] <= 0.5)
    avant[vide, 1:] = neuf[vide, 1:]
    image[lieu] = avant


# Au ras de l'horizon, de petits bancs pâles ; devant, quelques grands massifs, et de l'air entre eux.
for k in range(26):
    massif(k * 360 / 26 + alea.uniform(-6, 6), alea.uniform(9, 26), alea.uniform(0.03, 0.10), alea.uniform(0.015, 0.05), alea.uniform(1.0, 1.7), alea.uniform(0.6, 0.9))
for k in range(12):
    massif(k * 30 + alea.uniform(-9, 9), alea.uniform(16, 34), alea.uniform(0.10, 0.20), alea.uniform(0.04, 0.09), alea.uniform(2.0, 3.0), alea.uniform(0.25, 0.45))
for azimut, large, haut in [(20, 46, 0.42), (88, 30, 0.24), (140, 52, 0.50), (205, 34, 0.30), (258, 50, 0.44), (322, 32, 0.27)]:
    massif(azimut + alea.uniform(-5, 5), large, haut, alea.uniform(0.07, 0.11), alea.uniform(3.4, 4.4), 0.04)
Image.fromarray((np.clip(image, 0, 1) * 255 + 0.5).astype(np.uint8), "RGBA").save(sys.argv[1])
