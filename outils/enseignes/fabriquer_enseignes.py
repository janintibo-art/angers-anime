"""La planche des enseignes : tout ce qui s'écrit sur les façades des boutiques, et un dessin découpé par métier.

Utilisation :  python3 outils/enseignes/fabriquer_enseignes.py dossier_polices textures/enseignes.png donnees/enseignes.json

Les textes viennent de outils/commerces/metiers.py (tous les noms sont inventés), dans l'ordre de `bandes()` ; les dessins
viennent de outils/commerces/objets.py. L'image ne remplit que son canal rouge, avec la distance au bord des lettres (0,5 au
bord, 1 dedans) : toon.gdshaderinc y retrouve un bord net de tout près. enseignes.json dit où se trouve chaque texte :
bandes = [x, y, largeur, hauteur] en points, dessins = [x, y] du coin de chaque dessin de `cote` points ; elle répète aussi ce que
scripts/vitrines.gd doit savoir de chaque métier (salle, store, étalage voisin, néon, rideau de fer).
Polices : Google Fonts, licence OFL (Lobster, Oleo Script, Pattaya, Bebas Neue, Righteous, Playfair Display SC, Bangers,
Baloo 2, MedievalSharp).
Dépendances : pip install numpy scipy pillow shapely
"""
import json
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import distance_transform_edt

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "commerces"))
import metiers as mt  # noqa: E402
from crayon import FIN, Crayon  # noqa: E402
from objets import *  # noqa: E402,F403

LARGE, MARGE, FOIS, PORTEE = 2048, 5, 4, 4.0
HAUT_NOM, HAUT_SOUS, COTE = 42, 25, 96
MAIN = ["Lobster-Regular", "OleoScript-Bold", "Pattaya-Regular"]
CAPITALES = ["BebasNeue-Regular", "Righteous-Regular", "PlayfairDisplaySC-Bold"]
# Les métiers qui ont leur écriture à eux.
ECRITURES = {
    "bd": ["Bangers-Regular"], "jeux_video": ["Bangers-Regular"], "jouets": ["Bangers-Regular", "Baloo2%5Bwght%5D"], "burger": ["Bangers-Regular"],
    "kebab": ["Bangers-Regular", "BebasNeue-Regular"], "salle_sport": ["Bangers-Regular"], "mode_enfant": ["Baloo2%5Bwght%5D"], "animalerie": ["Baloo2%5Bwght%5D", "Bangers-Regular"],
    "tatoueur": ["MedievalSharp"], "brocante": ["MedievalSharp", "PlayfairDisplaySC-Bold"], "bar": ["MedievalSharp", "Righteous-Regular", "BebasNeue-Regular"],
    "bijouterie": ["PlayfairDisplaySC-Bold"], "hotel": ["PlayfairDisplaySC-Bold", "Righteous-Regular"], "mariee": ["PlayfairDisplaySC-Bold"], "parfumerie": ["PlayfairDisplaySC-Bold"],
    "opticien": ["Righteous-Regular", "PlayfairDisplaySC-Bold"], "pompes_funebres": ["PlayfairDisplaySC-Bold"], "banque": ["PlayfairDisplaySC-Bold", "BebasNeue-Regular"],
    "disquaire": ["Righteous-Regular"], "boite": ["Righteous-Regular"], "telephonie": ["Righteous-Regular"], "barbier": ["Righteous-Regular"], "coiffeur": ["Righteous-Regular", "BebasNeue-Regular"],
}


def distance(plein, l, h):
    """La distance au bord d'un dessin en grand, réduite à l x h points."""
    d = distance_transform_edt(plein) - distance_transform_edt(~plein)
    d = d.reshape(h, FOIS, l, FOIS).mean((1, 3)) / FOIS
    return np.clip(0.5 + d / (2 * PORTEE), 0, 1)


def police(polices, nom, corps):
    f = ImageFont.truetype("%s/%s.ttf" % (polices, nom), round(corps))
    if "wght" in nom:
        f.set_variation_by_axes([700])
    return f


def ecrit(polices, texte, nom, haut):
    """Un texte à la largeur qu'il prend ; les capitales d'une même police ont toutes la même hauteur."""
    haut_m = (haut - 2 * MARGE) * FOIS * 0.86                            # la hauteur d'une capitale
    f = police(polices, nom, 200)
    b = f.getbbox("H")
    corps = 200 * haut_m / (b[3] - b[1])
    ligne = (haut - MARGE) * FOIS - haut_m * 0.07                        # le pied des capitales
    for _ in range(3):
        f = police(polices, nom, corps)
        pied, t = f.getbbox("H")[3], f.getbbox(texte)
        descend = t[3] - pied
        bas = min(ligne, haut * FOIS - 2 * FOIS - descend)               # une jambe trop longue remonte la ligne…
        e = (bas - 1.5 * FOIS) / max(pied - t[1], 1)                     # … et un accent trop haut rapetisse le texte
        if e >= 1.0:
            break
        corps *= e * 0.995
    l = -(-(t[2] - t[0]) // FOIS) + 2 * MARGE
    im = Image.new("L", (l * FOIS, haut * FOIS), 0)
    ImageDraw.Draw(im).text((MARGE * FOIS - t[0], bas - pied), texte, font=f, fill=255)
    return distance(np.asarray(im) > 127, l, haut)


# ------------------------------------------------------------ Un dessin par métier ----

def pose(c, x, y, e, objet, *args):
    with c.a(x, y, e):
        objet(c, *args)


def livre_ouvert(c):
    for s in (-1, 1):
        c.poly([(0, 0.14), (s * 0.46, 0.24), (s * 0.46, 0.84), (0, 0.72)], BLANC)
        for k in range(4):
            c.trait([(s * 0.38, 0.72 - 0.12 * k), (s * 0.08, 0.64 - 0.12 * k)], 0.03)


def pomme(c):
    c.poly(lisse([(0, 0.62), (0.14, 0.72), (0.33, 0.66), (0.40, 0.44), (0.31, 0.16), (0.15, 0.04), (0, 0.09), (-0.15, 0.04), (-0.31, 0.16), (-0.40, 0.44), (-0.33, 0.66), (-0.14, 0.72), (0, 0.62)]), BLANC)
    c.fil([(0, 0.64), (0.04, 0.88)], 0.05, BLANC)
    c.poly(lisse([(0.06, 0.74), (0.18, 0.92), (0.40, 0.92), (0.28, 0.78), (0.06, 0.74)]), BLANC)


def poele(c):
    with c.a(-0.10, 0.42):
        c.fil([(0.26, 0.20), (0.56, 0.46)], 0.085, BLANC)
        c.anneau(0, 0, 0.38, 0.38, 0.06, BLANC)
        c.ell(0, 0, 0.27, 0.27, BLANC)


def grappe(c):
    c.fil([(0, 0.80), (0.05, 0.98)], 0.05, BLANC)
    c.poly([(-0.04, 0.80), (-0.42, 0.98), (-0.44, 0.68), (-0.16, 0.66)], BLANC, rond=0.05)
    for j, n in enumerate((4, 3, 2, 1)):
        for i in range(n):
            c.ell((i - (n - 1) / 2) * 0.225, 0.66 - 0.175 * j, 0.118, 0.118, BLANC)


def chariot(c):
    c.fil([(-0.48, 0.84), (-0.34, 0.84), (-0.20, 0.30), (0.34, 0.30)], 0.05, BLANC)
    c.poly([(-0.31, 0.74), (0.46, 0.74), (0.36, 0.38), (-0.21, 0.38)], BLANC)
    for x in (-0.12, 0.04, 0.20):
        c.trait([(x, 0.72), (x + 0.02, 0.40)], 0.03)
    c.trait([(-0.24, 0.56), (0.40, 0.56)], 0.03)
    for x in (-0.12, 0.26):
        c.ell(x, 0.16, 0.08, 0.08, BLANC)


def couverts(c):
    c.anneau(0, 0.48, 0.27, 0.27, 0.05, BLANC)
    c.ell(0, 0.48, 0.16, 0.16, BLANC)
    c.fil([(-0.40, 0.06), (-0.40, 0.56)], 0.055, BLANC)
    for k in (-1, 0, 1):
        c.fil([(-0.40 + 0.055 * k, 0.60), (-0.40 + 0.055 * k, 0.88)], 0.036, BLANC, t=FIN)
    c.rect(-0.40, 0.54, 0.155, 0.10, BLANC, t=FIN)
    c.poly([(0.36, 0.06), (0.43, 0.06), (0.43, 0.46), (0.48, 0.52), (0.46, 0.82), (0.37, 0.92)], BLANC, rond=0.02)


def tajine(c):
    c.poly([(-0.36, 0.34), (0.36, 0.34), (0.09, 0.80), (0.09, 0.94), (-0.09, 0.94), (-0.09, 0.80)], BLANC, rond=0.05)
    c.trait([(-0.24, 0.50), (0.24, 0.50)], 0.035)
    c.poly([(-0.32, 0.10), (0.32, 0.10), (0.46, 0.32), (-0.46, 0.32)], BLANC, rond=0.04)


def broche(c):
    c.fil([(0, 0.02), (0, 0.98)], 0.045, BLANC)
    c.poly([(-0.14, 0.14), (0.14, 0.14), (0.34, 0.74), (0.28, 0.88), (-0.28, 0.88), (-0.34, 0.74)], BLANC, rond=0.05)
    for k in range(5):
        w = 0.17 + 0.035 * k
        c.trait([(-w, 0.28 + 0.12 * k), (-w * 0.2, 0.22 + 0.12 * k), (w, 0.29 + 0.12 * k)], 0.030)


def carotte(c):
    c.poly([(0, 0.02), (0.24, 0.24), (0.24, 0.76), (0, 0.98), (-0.24, 0.76), (-0.24, 0.24)], BLANC)
    for y in (0.36, 0.50, 0.64):
        c.trait([(-0.15, y), (0.15, y)], 0.045)


def diamant(c):
    c.poly([(0, 0.06), (0.47, 0.58), (0.27, 0.88), (-0.27, 0.88), (-0.47, 0.58)], BLANC)
    c.trait([(-0.47, 0.58), (0.47, 0.58)], 0.03)
    c.trait([(-0.17, 0.58), (0, 0.08), (0.17, 0.58), (0, 0.88), (-0.17, 0.58)], 0.03)


def alliances(c):
    for x in (-0.17, 0.17):
        c.anneau(x, 0.38, 0.28, 0.28, 0.07, BLANC)
    coeur(c, 0, 0.82, 0.13, BLANC)


def canard(c):
    c.poly(lisse([(-0.46, 0.44), (-0.34, 0.40), (-0.10, 0.42), (0.02, 0.52), (0.30, 0.44), (0.36, 0.24), (0.20, 0.08), (-0.20, 0.08), (-0.40, 0.22), (-0.46, 0.44)]), BLANC)
    c.ell(0.18, 0.68, 0.20, 0.20, BLANC)
    c.poly([(0.36, 0.76), (0.52, 0.68), (0.36, 0.60)], BLANC)
    c.trait([(0.22, 0.72), (0.22, 0.77)], 0.05)


def galets(c):
    for y, r in ((0.16, 0.42), (0.40, 0.32), (0.61, 0.22)):
        c.ell(0, y, r, 0.115, BLANC)
    c.fil(lisse([(0.02, 0.74), (0.06, 0.84), (0.18, 0.92)]), 0.035, BLANC)
    c.poly(lisse([(0.12, 0.86), (0.20, 0.98), (0.40, 0.98), (0.30, 0.86), (0.12, 0.86)]), BLANC)


def palette(c):
    g = Polygon(lisse([(-0.46, 0.50), (-0.34, 0.80), (0.0, 0.92), (0.34, 0.80), (0.48, 0.52), (0.36, 0.36), (0.18, 0.38), (0.12, 0.24), (0.0, 0.10), (-0.30, 0.18), (-0.46, 0.50)]))
    for x, y in ((-0.26, 0.54), (-0.10, 0.74), (0.14, 0.76), (0.32, 0.58), (-0.10, 0.32)):
        g = g.difference(Point(x, y).buffer(0.07))
    c.forme(g, BLANC)


def appareil(c):
    c.rect(-0.02, 0.70, 0.34, 0.14, BLANC)
    c.rect(0, 0.18, 0.94, 0.56, BLANC, r=0.05)
    c.trait([(0.21 * math.cos(math.radians(a)), 0.45 + 0.21 * math.sin(math.radians(a))) for a in range(0, 361, 12)], 0.05)
    c.trait([(0.09 * math.cos(math.radians(a)), 0.45 + 0.09 * math.sin(math.radians(a))) for a in range(0, 361, 20)], 0.035)


def nuage(c):
    c.forme(unary_union([Point(x, y).buffer(r) for x, y, r in ((-0.26, 0.40, 0.20), (0.0, 0.54, 0.27), (0.27, 0.42, 0.20), (0.05, 0.34, 0.18), (-0.10, 0.34, 0.16))]), BLANC)
    for k in range(3):
        c.ell(-0.34 + 0.11 * k, 0.12 - 0.02 * k, 0.05 - 0.01 * k, 0.05 - 0.01 * k, BLANC)


def feuilles(c):
    for x, y, a in ((0.10, 0.22, -10), (-0.10, 0.10, 6)):
        with c.a(x, y, 1.0, a):
            c.rect(0, 0, 0.54, 0.70, BLANC)
            for k in range(4):
                c.trait([(-0.18, 0.56 - 0.13 * k), (0.18, 0.56 - 0.13 * k)], 0.035)


def sandwich(c):
    c.rect(0, 0.16, 0.92, 0.18, BLANC, r=0.08)
    c.poly([(-0.48 + 0.12 * k, 0.36 if k % 2 else 0.43) for k in range(9)] + [(0.48, 0.50), (-0.48, 0.50)], BLANC)
    c.poly([(x, y * 0.32 + 0.53) for x, y in cercle(24, 0.46, 1.0, 0, 180)], BLANC)


def mallette(c):
    c.anneau(0, 0.72, 0.17, 0.14, 0.05, BLANC)
    c.rect(0, 0.12, 0.92, 0.60, BLANC, r=0.05)
    c.trait([(-0.46, 0.44), (0.46, 0.44)], 0.035)
    c.rect(0, 0.37, 0.13, 0.13, BLANC)


def facettes(c):
    c.trait([(0, 0.80), (0, 1.0)], 0.03)
    c.ell(0, 0.42, 0.40, 0.40, BLANC)
    for k in (-0.24, -0.08, 0.08, 0.24):
        w = math.sqrt(0.16 - k * k)
        c.trait([(-w, 0.42 + k), (w, 0.42 + k)], 0.026)
        c.trait([(k * 1.5 * math.cos(math.radians(a)), 0.42 + 0.40 * math.sin(math.radians(a))) for a in range(-90, 91, 15)], 0.026)


def a_louer(c):
    c.poly([(-0.40, 0.10), (0.40, 0.10), (0.40, 0.56), (0, 0.92), (-0.40, 0.56)], BLANC, rond=0.03)
    c.trait([(0, 0.52), (0, 0.51)], 0.17)
    c.trait([(0, 0.44), (0, 0.24)], 0.085)


def boule(c):
    ballon(c, 0.46, BLANC, 1)


def boum(c):
    c.poly([(r * math.cos(math.radians(a)), 0.5 + r * 0.86 * math.sin(math.radians(a))) for k, a in enumerate(range(0, 360, 15)) for r in ((0.50, 0.36)[k % 2],)], BLANC)
    c.trait([(0.02, 0.70), (0, 0.46)], 0.10)
    c.trait([(0, 0.32), (0, 0.31)], 0.10)


def croissant_dore(c):
    dehors = [(0.47 * math.cos(math.radians(a)), 0.20 + 0.58 * math.sin(math.radians(a))) for a in range(-14, 195, 8)]
    dedans = [(0.22 * math.cos(math.radians(a)), 0.12 + 0.22 * math.sin(math.radians(a))) for a in range(190, -11, -10)]
    c.poly(dehors + dedans, BLANC, rond=0.03)
    for a in (22, 56, 90, 124, 158):
        x, y = math.cos(math.radians(a)), math.sin(math.radians(a))
        c.trait([(0.20 * x, 0.12 + 0.24 * y), (0.47 * math.cos(math.radians(a + 9)), 0.20 + 0.58 * math.sin(math.radians(a + 9)))], 0.035)


def ciseaux_ouverts(c):
    for s in (-1, 1):
        c.poly([(s * 0.05, 0.40), (-s * 0.03, 0.34), (-s * 0.30, 0.98), (-s * 0.17, 0.92)], BLANC)
        c.fil([(-s * 0.01, 0.44), (s * 0.15, 0.26)], 0.075, BLANC)
        c.anneau(s * 0.23, 0.15, 0.145, 0.135, 0.065, BLANC)
    c.trait([(0, 0.44), (0, 0.435)], 0.055)


def vinyle(c):
    c.ell(0, 0.5, 0.48, 0.48, BLANC)
    for r in (0.40, 0.32, 0.24):
        for a0 in (20, 200):
            c.trait([(r * math.cos(math.radians(a)), 0.5 + r * math.sin(math.radians(a))) for a in range(a0, a0 + 141, 7)], 0.022)
    c.trait([(0.155 * math.cos(math.radians(a)), 0.5 + 0.155 * math.sin(math.radians(a))) for a in range(0, 361, 12)], 0.03)
    c.trait([(0, 0.5), (0, 0.499)], 0.075)


def mobile(c):
    c.rect(0, 0.02, 0.56, 0.96, BLANC, r=0.08)
    c.trait([(-0.20, 0.20), (0.20, 0.20), (0.20, 0.84), (-0.20, 0.84), (-0.20, 0.20)], 0.035)
    c.trait([(0, 0.11), (0, 0.109)], 0.07)
    c.trait([(-0.06, 0.91), (0.06, 0.91)], 0.03)
    c.trait([(-0.08, 0.62), (-0.08, 0.61)], 0.06)
    c.trait([(0.08, 0.62), (0.08, 0.61)], 0.06)
    c.trait(lisse([(-0.11, 0.46), (0, 0.38), (0.11, 0.46)]), 0.035)


def petite_guitare(c):
    with c.a(0.10, 0.10, 1.0, -28):
        c.fil([(0, 0.30), (0, 0.80)], 0.075, BLANC)
        c.poly([(-0.075, 0.78), (0.075, 0.78), (0.095, 0.97), (-0.095, 0.97)], BLANC, rond=0.015)
        c.forme(unary_union([Point(0, 0.14).buffer(0.235), Point(0, 0.40).buffer(0.165), box(-0.13, 0.20, 0.13, 0.36)]), BLANC)
        c.trait([(0, 0.35), (0, 0.349)], 0.12)
        c.trait([(-0.10, 0.10), (0.10, 0.10)], 0.04)


def bicyclette(c):
    for x in (-0.29, 0.29):
        c.anneau(x, 0.27, 0.205, 0.205, 0.05, BLANC)
    for pts in ([(-0.29, 0.27), (-0.11, 0.56), (0.17, 0.56), (-0.02, 0.27), (-0.29, 0.27)], [(-0.02, 0.27), (-0.13, 0.66)], [(0.29, 0.27), (0.14, 0.72), (0.27, 0.74)], [(-0.21, 0.67), (-0.05, 0.67)]):
        c.fil(pts, 0.045, BLANC, t=FIN)


def chat_assis(c):
    c.fil(lisse([(0.18, 0.08), (0.40, 0.10), (0.44, 0.34), (0.34, 0.46)]), 0.075, BLANC)
    c.poly(lisse([(-0.22, 0.03), (0.24, 0.03), (0.24, 0.26), (0.12, 0.52), (-0.12, 0.52), (-0.24, 0.26), (-0.22, 0.03)]), BLANC)
    c.poly([(-0.25, 0.98), (-0.12, 0.84), (0.12, 0.84), (0.25, 0.98), (0.26, 0.66), (0.14, 0.50), (-0.14, 0.50), (-0.26, 0.66)], BLANC, rond=0.03)
    for x in (-0.11, 0.11):
        c.trait([(x, 0.72), (x, 0.69)], 0.06)
    c.trait([(-0.05, 0.60), (0, 0.575), (0.05, 0.60)], 0.03)
    c.trait([(0, 0.03), (0, 0.22)], 0.03)


def fer(c):
    c.poly(lisse([(-0.47, 0.10), (0.44, 0.10), (0.44, 0.46), (0.10, 0.50), (-0.28, 0.36), (-0.47, 0.10)], 1), BLANC, rond=0.02)
    c.fil(lisse([(-0.10, 0.50), (0.0, 0.70), (0.34, 0.70), (0.40, 0.44)]), 0.085, BLANC)
    c.trait([(-0.42, 0.20), (0.44, 0.20)], 0.035)
    c.ell(-0.36, 0.72, 0.05, 0.05, BLANC)
    c.ell(-0.30, 0.86, 0.035, 0.035, BLANC)


def cle_de_mecano(c):
    with c.a(0.30, 0.12, 1.0, 38):
        tete = Point(0, 0.86).buffer(0.215).difference(box(-0.085, 0.84, 0.085, 1.2))
        pied = Point(0, 0.0).buffer(0.15).difference(Point(0, 0.0).buffer(0.068))
        c.forme(unary_union([tete, pied, box(-0.075, 0.10, 0.075, 0.72)]), BLANC)


def belle_moustache(c):
    for s in (-1, 1):
        c.poly(lisse([(0, 0.56), (s * 0.16, 0.63), (s * 0.30, 0.52), (s * 0.40, 0.50), (s * 0.49, 0.62), (s * 0.44, 0.40), (s * 0.24, 0.32), (s * 0.06, 0.40), (0, 0.47), (0, 0.56)]), BLANC, t=FIN)


# Ce que montre l'enseigne pendue de chaque métier, dans un carré d'un mètre posé sur (0, 0) :
# un dessin tout fait, ou un objet de vitrine avec sa place, son échelle et ses réglages.
B = BLANC
DESSINS = {
    "boulangerie": croissant_dore, "librairie": livre_ouvert, "cafe": (-0.06, 0.16, 4.6, tasse, B, 0.085),
    "fromager": (0, 0.22, 2.0, part_fromage, 0.42), "primeur": pomme, "fleuriste": (-0.02, 0.0, 1.0, lambda c: (c.fil([(0, 0.02), (0, 0.5)], 0.05, B), fleur(c, 0, 0.62, 0.34, B))),
    "coiffeur": ciseaux_ouverts, "mode": (0, 0.84, 1.75, cintre, B, 1, 0.50), "jouets": (0, 0.0, 2.0, ours, 0.48),
    "pharmacie": lambda c: croix_verte(c, 0, 0.5, 0.92, B), "quincaillerie": (0, 0.02, 2.4, marteau), "brocante": (-0.10, 0.0, 1.32, gramophone),
    "disquaire": vinyle, "patissier": (0, 0.04, 3.9, cupcake, B, 0.10), "opticien": (0, 0.48, 1.0, lunettes, 0.82, B, B),
    "creperie": poele, "boucherie": (0, 0.06, 2.1, tete_de_cochon), "poissonnerie": (0, 0.5, 1.5, poisson, 0.60, B), "caviste": grappe,
    "superette": chariot, "traiteur": (0, 0.02, 1.85, jambon, 0.52), "glacier": (0, 0.0, 1.25, cornet), "salon_the": (-0.05, 0.16, 2.1, theiere, B),
    "pizzeria": (0, 0.5, 1.0, pizza, 0.45), "bistrot": couverts, "japonais": (0, 0.0, 2.1, chat_porte_bonheur, 0.44), "asiatique": (-0.06, 0.08, 2.4, bol, 0.17),
    "monde": tajine, "burger": (0, 0.14, 1.8, burger, 0.5), "kebab": broche, "tabac": carotte, "banque": (0.02, 0.12, 1.75, tirelire),
    "assurance": (0, 0.02, 1.30, parapluie, B, 0.62), "immobilier": (0, 0.08, 1.7, maison, 0.5), "voyages": (0, 0.46, 0.95, avion, 0.98),
    "auto_ecole": (0, 0.24, 0.98, auto, 0.95), "bijouterie": diamant, "chaussures": (0, 0.20, 3.6, soulier, B, 0), "maroquinerie": (0, 0.08, 2.3, sac, B, 0.38),
    "lingerie": (0, 0.84, 1.75, cintre, B, 0, 0.5), "mariee": alliances, "mode_homme": (0, 0.20, 2.6, chapeau, B, 0), "mode_enfant": canard,
    "friperie": (0, 0.84, 1.75, cintre, B, 0, 0.5), "parfumerie": (0, 0.02, 1.0, flacon, B, 0.90, 1), "institut": galets, "onglerie": (0, 0.0, 0.92, main_, 1.0, None),
    "barbier": belle_moustache, "tatoueur": (0, 0.0, 1.0, lambda c: (pose(c, 0, 0.02, 1.9, crane, 0.38), couronne_or(c, 0, 0.68, 0.46))),
    "cordonnier": (0, 0.06, 2.6, soulier, B, 1), "pressing": fer, "telephonie": mobile,
    "electromenager": (0, 0.0, 1.22, machine_a_laver, 0.76, B, B), "jeux_video": (0, 0.12, 1.0, envahisseur, 0.078, B), "bd": boum,
    "instruments": petite_guitare, "deco": (0, 0.04, 1.05, fauteuil, B, 0.80), "mercerie": (0, 0.04, 4.6, bobine, B, 0.18), "galerie": palette,
    "photographe": appareil, "vapoteuse": nuage, "velo": bicyclette, "animalerie": chat_assis, "imprimerie": feuilles,
    "sport": boule, "audition": (0, 0.02, 1.0, oreille, 0.94), "pompes_funebres": (0, 0.02, 2.1, urne, 0.42), "garage": cle_de_mecano,
    "hotel": (-0.08, 0.0, 1.0, cle, 0.96, B), "salle_sport": (0, 0.36, 2.6, haltere, 0.34, B), "sandwicherie": sandwich, "bar": (-0.04, 0.06, 4.0, chope, 0.20),
    "cadeaux": (0, 0.02, 1.7, boite_cadeau, B, 0.48, B), "poste": (0, 0.24, 2.9, lettre, 0.32), "bureau": mallette, "boite": facettes, "vacant": a_louer,
}


def dessin(cle):
    # Une feuille d'un peu plus d'un mètre, au trait renforcé : il doit se lire à dix mètres.
    c = Crayon(1.12, 1.12, COTE / 1.12, None, FOIS)
    c.decoupe = True
    d = DESSINS[cle]
    with c.a(0.56, 0.06):
        if callable(d):
            d(c)
        else:
            pose(c, *d)
    plein = c.silhouette()[:COTE * FOIS, :COTE * FOIS]
    return distance(plein, COTE, COTE)


def main():
    polices, sortie, fiche = sys.argv[1:4]
    de = {n: (f["cle"], k) for f in mt.METIERS for k, n in enumerate(f["noms"])}
    images, textes = [], []
    for b in mt.bandes():
        genre, texte = b[0], b[1]
        if genre == "nom":
            cle, k = de[texte]
            liste = ECRITURES.get(cle) or (CAPITALES if texte.upper() == texte else MAIN)
            images.append(ecrit(polices, texte, liste[k % len(liste)], HAUT_NOM))
        elif genre == "sous":
            images.append(ecrit(polices, texte, "BebasNeue-Regular", HAUT_SOUS))
        else:
            texte = texte.upper() if b[2] else texte
            images.append(ecrit(polices, texte, "BebasNeue-Regular" if b[2] else "Lobster-Regular", HAUT_NOM))
        textes.append(texte)
    # Les bandes, rangées par hauteur puis par longueur : chaque rang se remplit au mieux.
    rangs, places, bas = [], [None] * len(images), 0
    for k in sorted(range(len(images)), key=lambda k: (-images[k].shape[0], -images[k].shape[1])):
        h, l = images[k].shape
        rang = next((r for r in rangs if r[1] == h and r[2] + l <= LARGE), None)
        if rang is None:
            rang = [bas, h, 0]
            rangs.append(rang)
            bas += h
        places[k] = [rang[2], rang[0], l, h]
        rang[2] += l
    bas = -(-bas // 4) * 4
    par_rang = LARGE // COTE
    coins = [[k % par_rang * COTE, bas + k // par_rang * COTE] for k in range(len(mt.METIERS))]
    haut = coins[-1][1] + COTE
    planche = np.zeros((haut, LARGE), np.float32)
    for im, (x, y, l, h) in zip(images, places):
        planche[y:y + h, x:x + l] = im
    for f, (x, y) in zip(mt.METIERS, coins):
        planche[y:y + COTE, x:x + COTE] = dessin(f["cle"])
    rouge = np.zeros((haut, LARGE, 3), np.uint8)
    rouge[..., 0] = np.round(planche * 51) * 5
    Image.fromarray(rouge).save(sortie)
    with open(fiche, "w", encoding="utf-8") as f:
        json.dump({"taille": [LARGE, haut], "cote": COTE, "metiers": [m["cle"] for m in mt.METIERS],
                   "salles": [m["salle"] for m in mt.METIERS], "stores": [mt.STORES.get(m["cle"], 0) for m in mt.METIERS],
                   "voisins": [mt.NUMERO[mt.VOISINS.get(m["cle"], m["cle"])] for m in mt.METIERS],
                   "neons": [int(m["cle"] in mt.NEONS) for m in mt.METIERS], "fermes": [int(m["cle"] in mt.FERMES) for m in mt.METIERS], "dessins": coins, "bandes": places, "textes": textes},
                  f, ensure_ascii=False, separators=(",", ":"))
        f.write("\n")
    print(sortie, planche.shape[::-1], len(images), "textes,", len(coins), "dessins,", round(os.path.getsize(sortie) / 1e6, 2), "Mo")


if __name__ == "__main__":
    main()
