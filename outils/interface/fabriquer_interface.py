#!/usr/bin/env python3
"""Peint l'interface du jeu : parchemin, cartouche du roi, bulle, boutons, voiles, jauges et icônes.

Usage : python3 outils/interface/fabriquer_interface.py [dossier du projet]
Tout est dessiné ici, rien n'est repris d'ailleurs. Les cadres sont au double de leur taille à l'écran
(scripts/cadre_peint.gd les affiche à moitié) : ils restent nets sur un téléphone comme sur un grand écran.
Leur bord se répète tous les PAS pixels, pour s'étirer sans se déformer.
"""
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ICI = sys.argv[1] if len(sys.argv) > 1 else "."
SORTIE = os.path.join(ICI, "interface")
PAS, BORD = 320, 96
OR, OR_SOMBRE = (201, 168, 96), (122, 88, 40)
BORDEAUX, ENCRE, ARDOISE = (125, 37, 51), (38, 32, 58), (57, 70, 93)
ALEA = np.random.default_rng(1456)


def doux(a, b, x):
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def melange(a, b, k):
    k = np.asarray(k)[..., None]
    return a * (1.0 - k) + np.asarray(b, float) * k


def bruit(periode, echelle, graine, aplati=1.0):
    """Un bruit doux qui se répète exactement tous les `periode` pixels, entre -1 et 1."""
    hasard = np.random.default_rng(graine)
    f = np.fft.fftfreq(periode) * periode
    fx, fy = np.meshgrid(f, f)
    spectre = np.exp(-((fx * aplati) ** 2 + fy ** 2) / (2.0 * (periode / echelle) ** 2))
    b = np.fft.ifft2(np.fft.fft2(hasard.standard_normal((periode, periode))) * spectre).real
    return b / (np.abs(b).max() + 1e-9)


def repete(b, n):
    k = (np.arange(n) - BORD) % b.shape[0]
    return b[np.ix_(k, k)]


def dentelure(n, force, graine):
    """Le bord irrégulier d'une feuille : un petit décalage qui se répète tous les PAS pixels."""
    hasard = np.random.default_rng(graine)
    x = (np.arange(n) - BORD) / PAS * 2.0 * math.pi
    e = sum(hasard.normal() / (1.0 + 0.22 * k) * np.sin(k * x + hasard.uniform(0, 7)) for k in range(2, 26))
    return force * e / (np.abs(e).max() + 1e-9)


def distance_au_bord(n, marge, rayon, force=0.0, graine=0):
    """Distance au bord d'un rectangle arrondi (positive à l'intérieur), au bord dentelé."""
    x, y = np.meshgrid(np.arange(n) + 0.5, np.arange(n) + 0.5)
    g, d, h, b = ((dentelure(n, force, graine + i) if force else np.zeros(n)) for i in range(4))
    cotes = np.stack([x - marge - g[:, None], n - marge - x - d[:, None], y - marge - h[None, :], n - marge - y - b[None, :]])
    dx, dy = np.minimum(cotes[0], cotes[1]), np.minimum(cotes[2], cotes[3])
    coin = rayon - np.hypot(np.maximum(rayon - dx, 0.0), np.maximum(rayon - dy, 0.0))
    return np.where((dx < rayon) & (dy < rayon), coin, np.minimum(dx, dy))


def filet(n, marge, creux):
    """Distance signée à un filet dont les quatre coins sont creusés en quart de cercle."""
    x, y = np.meshgrid(np.arange(n) + 0.5, np.arange(n) + 0.5)
    dx, dy = np.minimum(x, n - x) - marge, np.minimum(y, n - y) - marge
    return np.minimum(np.minimum(dx, dy), np.hypot(dx, dy) - creux)


def trait(d, epaisseur):
    return 1.0 - doux(epaisseur / 2.0 - 0.7, epaisseur / 2.0 + 0.7, np.abs(d))


def ranger(rgb, alpha, nom):
    image = np.dstack([np.clip(rgb, 0, 255), np.clip(alpha, 0, 1) * 255.0]).round().astype(np.uint8)
    # Sous un pixel transparent, la couleur compte encore quand l'image est rapetissée : elle suit le bord.
    Image.fromarray(image, "RGBA").save(os.path.join(SORTIE, nom), optimize=True)


def ombre_portee(forme, force, flou, bas):
    """L'ombre d'une forme (son opacité) : floue, un peu plus bas."""
    marge = int(flou * 3) + bas + 2
    h, l = forme.shape
    grand = np.zeros((h + 2 * marge, l + 2 * marge))
    grand[marge + bas:marge + bas + h, marge:marge + l] = forme
    image = Image.fromarray((grand * 255).astype(np.uint8), "L").filter(ImageFilter.GaussianBlur(flou))
    return force * np.asarray(image, float)[marge:marge + h, marge:marge + l] / 255.0


# --- Tracés -------------------------------------------------------------------------------------

def courbe(*morceaux, pas=18):
    """Un tracé fermé : chaque morceau est un point, ou trois points de contrôle (courbe de Bézier)."""
    points = [morceaux[0]]
    for m in morceaux[1:]:
        if isinstance(m[0], (int, float)):
            points.append(m)
            continue
        (x0, y0), ((x1, y1), (x2, y2), (x3, y3)) = points[-1], m
        for i in range(1, pas + 1):
            t = i / pas
            u = 1.0 - t
            points.append((u ** 3 * x0 + 3 * u * u * t * x1 + 3 * u * t * t * x2 + t ** 3 * x3,
                           u ** 3 * y0 + 3 * u * u * t * y1 + 3 * u * t * t * y2 + t ** 3 * y3))
    return points


def miroir(points):
    return [(-x, y) for x, y in points]


def rond(cx, cy, rx, ry=None, de=0.0, a=360.0, pas=48):
    ry = rx if ry is None else ry
    return [(cx + rx * math.cos(math.radians(de + (a - de) * i / pas)), cy + ry * math.sin(math.radians(de + (a - de) * i / pas))) for i in range(pas + 1)]


def boite(x0, y0, x1, y1, r=0.0):
    if r <= 0:
        return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    return rond(x1 - r, y1 - r, r, de=0, a=90, pas=8) + rond(x0 + r, y1 - r, r, de=90, a=180, pas=8) + rond(x0 + r, y0 + r, r, de=180, a=270, pas=8) + rond(x1 - r, y0 + r, r, de=270, a=360, pas=8)


PETALE = courbe((0, 1.0), ((0.34, 0.62), (0.30, 0.20), (0.10, -0.16)), (-0.10, -0.16), ((-0.30, 0.20), (-0.34, 0.62), (0, 1.0)))
AILE = courbe((0.16, -0.16), ((0.20, 0.30), (0.42, 0.64), (0.70, 0.56)), ((0.98, 0.50), (1.02, 0.08), (0.78, -0.02)),
              ((0.84, 0.16), (0.74, 0.28), (0.62, 0.22)), ((0.46, 0.14), (0.42, -0.02), (0.40, -0.16)))
BARRE = boite(-0.50, -0.32, 0.50, -0.16, 0.07)
QUEUE = courbe((-0.12, -0.32), (0.12, -0.32), ((0.17, -0.62), (0.09, -0.82), (0, -1.0)), ((-0.09, -0.82), (-0.17, -0.62), (-0.12, -0.32)))
PIED = courbe((0.18, -0.32), ((0.24, -0.50), (0.42, -0.56), (0.58, -0.40)), ((0.54, -0.72), (0.26, -0.76), (0.16, -0.46)))
FLEUR = [PETALE, AILE, miroir(AILE), BARRE, QUEUE, PIED, miroir(PIED)]


def poser(points, cx, cy, taille, angle=0.0):
    c, s = math.cos(angle), math.sin(angle)
    return [(cx + taille * (x * c - y * s), cy - taille * (x * s + y * c)) for x, y in points]


def masque(n, traces, cx, cy, taille, angle=0.0, finesse=4):
    im = Image.new("L", (n * finesse, n * finesse), 0)
    d = ImageDraw.Draw(im)
    for t in traces:
        d.polygon(poser(t, cx * finesse, cy * finesse, taille * finesse, angle), fill=255)
    return np.asarray(im.resize((n, n), Image.LANCZOS), float) / 255.0


# --- Cadres -------------------------------------------------------------------------------------

def coins(n, traces, retrait, taille):
    total = np.zeros((n, n))
    for i, (cx, cy) in enumerate([(retrait, retrait), (n - retrait, retrait), (n - retrait, n - retrait), (retrait, n - retrait)]):
        total = np.maximum(total, masque(n, traces, cx, cy, taille, [math.pi / 4, -math.pi / 4, -3 * math.pi / 4, 3 * math.pi / 4][i]))
    return total


def parchemin():
    n = PAS + 2 * BORD
    d = distance_au_bord(n, 20, 16, 4.0, 11)
    taches = repete(bruit(PAS, 90, 1), n)
    grain = repete(bruit(PAS, 3, 2), n)
    fibres = repete(bruit(PAS, 6, 3, 0.16), n)
    rgb = np.ones((n, n, 3)) * np.array([244, 233, 207], float)
    rgb += (taches * 7.0 + grain * 3.2 + fibres * 4.5)[..., None] * np.array([1.0, 1.05, 1.3])
    mouchetures = doux(0.62, 0.80, repete(bruit(PAS, 5, 4), n)) * 0.10
    rgb = melange(rgb, (150, 112, 70), mouchetures)
    rgb = melange(rgb, (205, 172, 118), 0.58 * np.exp(-np.maximum(d, 0) / 20.0))
    rgb = melange(rgb, (112, 72, 42), 0.85 * np.exp(-np.maximum(d, 0) / 3.4))
    f = filet(n, 41, 25)
    rgb = melange(rgb, OR_SOMBRE, 0.55 * trait(f + 1.3, 3.4))
    rgb = melange(rgb, OR, 0.95 * trait(f, 2.8))
    rgb = melange(rgb, BORDEAUX, 0.60 * trait(f - 7.0, 1.5))
    fleurs = coins(n, FLEUR, 45, 13.5)
    rgb = melange(rgb, BORDEAUX, 0.90 * fleurs)
    feuille = doux(-0.8, 0.8, d)
    alpha = feuille + (1.0 - feuille) * ombre_portee(feuille, 0.55, 6.0, 5)
    rgb = np.array([20, 12, 26], float) * (1.0 - feuille)[..., None] + rgb * feuille[..., None]
    ranger(rgb, alpha, "parchemin.png")


def cartouche():
    n = PAS + 2 * BORD
    d = filet(n, 14, 27)
    voile = repete(bruit(PAS, 110, 21), n) * 4.0 + repete(bruit(PAS, 3, 22), n) * 1.6
    y = np.linspace(0, 1, n)[:, None] * np.ones((1, n))
    rgb = melange(np.ones((n, n, 3)) * np.array([44, 41, 66], float), (24, 21, 38), y) + voile[..., None]
    # Un semis de fleurs de lys, à peine plus clair que le fond.
    semis = np.zeros((PAS, PAS))
    for i in range(4):
        for j in range(4):
            semis = np.maximum(semis, masque(PAS, FLEUR, 40 + 80 * i, 20 + 80 * j + 40 * (i % 2), 11.0))
    rgb = melange(rgb, (92, 84, 122), 0.20 * repete(semis, n))
    rgb = melange(rgb, OR_SOMBRE, trait(d - 6.5, 6.4))
    rgb = melange(rgb, OR, trait(d - 6.0, 4.4))
    rgb = melange(rgb, (240, 216, 150), 0.55 * trait(d - 5.2, 1.4))
    rgb = melange(rgb, OR, 0.70 * trait(d - 15.0, 1.5))
    fleurs = coins(n, FLEUR, 21, 12.0)
    corps = doux(-0.8, 0.8, d)
    rgb = melange(rgb, OR, fleurs)
    alpha = np.maximum(corps * 0.95, fleurs)
    total = alpha + (1.0 - alpha) * ombre_portee(np.maximum(corps, fleurs), 0.50, 4.5, 4)
    rgb = np.array([12, 8, 20], float) * (1.0 - np.maximum(corps, fleurs))[..., None] + rgb * np.maximum(corps, fleurs)[..., None]
    ranger(rgb, total, "cartouche.png")


def bulle():
    """La bulle des gens de la ville : du papier clair, un trait d'encre au pinceau et une trame de points."""
    n = PAS + 2 * BORD
    d = distance_au_bord(n, 16, 62, 1.6, 31)
    x, y = np.meshgrid(np.arange(n) + 0.5, np.arange(n) + 0.5)
    rgb = np.ones((n, n, 3)) * np.array([255, 251, 240], float)
    # La trame : des points qui grossissent vers le bas de la bulle.
    u, v = ((x - BORD) % 16) - 8, ((y - BORD + 8 * (((x - BORD) // 16) % 2)) % 16) - 8
    grosseur = 4.6 * doux(BORD * 1.0, 8.0, n - y)
    rgb = melange(rgb, (226, 208, 214), 0.75 * doux(-0.7, 0.7, grosseur - np.hypot(u, v)) * (n - y < BORD))
    # Le pinceau appuie plus d'un côté que de l'autre.
    pente = 5.2 + 2.6 * (0.5 * (x + y) / n) + 0.9 * repete(bruit(PAS, 60, 33), n)
    rgb = melange(rgb, ENCRE, 1.0 - doux(-0.7, 0.7, d - pente))
    corps = doux(-0.8, 0.8, d)
    rgb = np.array([20, 12, 30], float) * (1.0 - corps)[..., None] + rgb * corps[..., None]
    ranger(rgb, corps * 0.985 + (1.0 - corps) * ombre_portee(corps, 0.40, 5.0, 5), "bulle.png")
    # Sa pointe, dirigée vers celui qui parle.
    n2 = 96
    pointe = masque(n2, [courbe((0.55, -1.0), ((0.40, -0.10), (0.10, 0.45), (-0.62, 0.92)), ((-0.30, 0.20), (-0.42, -0.40), (-0.52, -1.0)))], 48, 48, 46)
    dedans = masque(n2, [courbe((0.40, -1.06), ((0.28, -0.16), (0.02, 0.32), (-0.46, 0.68)), ((-0.22, 0.10), (-0.32, -0.42), (-0.40, -1.06)))], 48, 48, 46)
    rgb = melange(np.ones((n2, n2, 3)) * np.array(ENCRE, float), (255, 251, 240), dedans)
    ranger(rgb, pointe, "pointe.png")


def boutons():
    """Quatre états : au repos, sous la souris, enfoncé, impossible. Et la version claire des réponses."""
    n, marge = 192, 64
    def fond(haut, bas, lisere, eclat, nom, alpha=1.0, or_=OR):
        d = filet(n, 9, 12)
        y = np.linspace(0, 1, n)[:, None] * np.ones((1, n))
        rgb = melange(np.ones((n, n, 3)) * np.array(haut, float), bas, y)
        rgb = melange(rgb, (255, 255, 255), eclat * doux(0.36, 0.05, y) * doux(7, 14, d))
        rgb = melange(rgb, lisere, trait(d - 4.0, 8.0))
        rgb = melange(rgb, or_, trait(d - 5.0, 3.6))
        corps = doux(-0.8, 0.8, d)
        ombre = ombre_portee(corps, 0.50, 2.4, 2)
        rgb = np.array([16, 8, 20], float) * (1.0 - corps)[..., None] + rgb * corps[..., None]
        ranger(rgb, corps * alpha + (1.0 - corps * alpha) * ombre, nom)
    fond((150, 50, 64), (104, 28, 42), (60, 14, 26), 0.10, "bouton.png")
    fond((180, 68, 78), (130, 40, 54), (72, 18, 30), 0.16, "bouton_survol.png", or_=(238, 208, 134))
    fond((92, 24, 38), (112, 32, 46), (44, 8, 18), 0.0, "bouton_appuye.png")
    fond((136, 130, 134), (112, 106, 112), (74, 68, 76), 0.05, "bouton_gris.png", or_=(176, 168, 158))
    fond((255, 251, 238), (240, 226, 196), (112, 82, 52), 0.0, "reponse.png", or_=(190, 152, 84))
    fond((255, 240, 190), (248, 216, 140), (112, 60, 40), 0.0, "reponse_choisie.png", or_=(150, 50, 60))
    fond((58, 54, 84), (42, 38, 64), (18, 14, 30), 0.05, "reponse_roi.png")
    fond((96, 80, 60), (72, 56, 50), (18, 14, 30), 0.10, "reponse_roi_choisie.png", or_=(244, 214, 140))


def ronds():
    """Les boutons du pouce, sur téléphone : au repos (on voit la ville au travers), allumé, enfoncé ; et l'anneau du joystick."""
    n = 384
    y, x = np.mgrid[0:n, 0:n] + 0.5
    r = np.hypot(x - n / 2, y - n / 2)
    bord = n / 2 - 10
    d = bord - r                                   # distance vers l'intérieur
    v = (y / n)
    def fond(haut, bas, lisere, or_, nom, alpha):
        rgb = melange(np.ones((n, n, 3)) * np.array(haut, float), bas, v)
        rgb = melange(rgb, (255, 255, 255), 0.10 * doux(0.42, 0.08, v) * doux(16, 26, d))
        anneau = trait(d - 8.0, 9.0)
        fin = trait(d - 19.0, 2.6)
        rgb = melange(rgb, lisere, np.maximum(trait(d - 8.0, 16.0), 0.0))
        rgb = melange(rgb, or_, np.maximum(anneau, fin * 0.8))
        corps = doux(-1.2, 1.2, d)
        a = corps * np.maximum(alpha, np.maximum(trait(d - 8.0, 16.0), fin * 0.8))
        ombre = ombre_portee(corps, 0.42, 3.4, 4) * (1.0 - corps)
        ranger(rgb * corps[..., None] + np.array([16, 8, 20], float) * (1.0 - corps)[..., None], a + ombre, nom)
    fond((58, 54, 84), (36, 32, 56), (24, 18, 36), OR, "rond.png", 0.56)
    fond((255, 236, 172), (228, 176, 88), (112, 40, 48), (255, 250, 232), "rond_allume.png", 0.97)
    fond((104, 84, 70), (76, 58, 60), (24, 18, 36), (246, 216, 140), "rond_appuye.png", 0.86)
    fond((58, 54, 84), (36, 32, 56), (24, 18, 36), OR, "rond_creux.png", 0.20)


def voiles():
    """Le fond des textes posés sur l'image : sombre au milieu, il s'efface sur les bords, sans cadre."""
    n = 128
    x = (np.arange(n) + 0.5) / n
    vertical = doux(0.0, 0.30, x) * doux(1.0, 0.70, x)
    for nom, horizontal in [("voile_droit.png", doux(0.0, 0.75, x)), ("voile_gauche.png", doux(1.0, 0.25, x)), ("voile_centre.png", doux(0.0, 0.34, x) * doux(1.0, 0.66, x))]:
        ranger(np.ones((n, n, 3)) * np.array([22, 18, 36], float), np.outer(vertical, horizontal), nom)


def jauges():
    n, h = 96, 40
    def distance(marge, rayon, k=0):
        x, y = np.meshgrid(np.arange(n) + 0.5, np.arange(h) + 0.5)
        dx, dy = np.minimum(x, n - x) - marge, np.minimum(y, h - y) - marge
        return np.where((dx < rayon) & (dy < rayon), rayon - np.hypot(np.maximum(rayon - dx, 0), np.maximum(rayon - dy, 0)), np.minimum(dx, dy))
    d = distance(2, 18)
    rgb = np.ones((h, n, 3)) * np.array([24, 19, 38], float)
    rgb = melange(rgb, OR_SOMBRE, 1.0 - doux(5.0, 6.4, d))
    rgb = melange(rgb, OR, trait(d - 2.9, 2.9))
    ranger(rgb, doux(-0.8, 0.8, d) * np.where(d > 5.5, 0.78, 1.0), "jauge.png")
    d = distance(8, 12)
    y = np.linspace(0, 1, h)[:, None] * np.ones((1, n))
    clair = 255 - 62 * doux(0.45, 0.85, y) + 0 * d
    clair = np.where((y > 0.27) & (y < 0.40), 255, clair)
    ranger(np.dstack([clair] * 3), doux(-0.8, 0.8, d), "jauge_pleine.png")


def touche():
    n = 96
    d = distance_au_bord_simple(n, 7, 18)
    rgb = np.ones((n, n, 3)) * np.array([250, 243, 226], float)
    y = np.linspace(0, 1, n)[:, None] * np.ones((1, n))
    rgb = melange(rgb, (206, 188, 156), doux(0.72, 0.80, y))
    rgb = melange(rgb, ENCRE, 1.0 - doux(3.4, 4.8, d))
    corps = doux(-0.8, 0.8, d)
    ranger(rgb, corps, "touche.png")


def distance_au_bord_simple(n, marge, rayon):
    x, y = np.meshgrid(np.arange(n) + 0.5, np.arange(n) + 0.5)
    dx, dy = np.minimum(x, n - x) - marge, np.minimum(y, n - y) - marge
    return np.where((dx < rayon) & (dy < rayon), rayon - np.hypot(np.maximum(rayon - dx, 0), np.maximum(rayon - dy, 0)), np.minimum(dx, dy))


# --- Icônes -------------------------------------------------------------------------------------

CREME, ROUGE, ACIER, CUIR, VERT, NUIT = (252, 244, 224), (176, 48, 58), (196, 206, 222), (150, 96, 58), (104, 143, 88), (60, 56, 92)
JAUNE, PAIN_C, PAIN_F = (246, 200, 84), (226, 164, 92), (180, 112, 58)


def etoile(k, r1, r2, tour=0.0):
    return [((r1 if i % 2 == 0 else r2) * math.sin(math.pi * i / k + tour), (r1 if i % 2 == 0 else r2) * math.cos(math.pi * i / k + tour)) for i in range(2 * k)]


ICONES = {
    "lys": [(t, OR) for t in FLEUR],
    "pain": [(rond(0, -0.05, 0.86, 0.60), PAIN_C), (courbe((-0.80, 0.02), ((-0.50, 0.44), (0.50, 0.44), (0.80, 0.02)), ((0.4, 0.22), (-0.4, 0.22), (-0.80, 0.02))), (244, 200, 136))]
        + [([(x - 0.10, 0.36), (x + 0.02, 0.38), (x + 0.10, -0.06), (x - 0.02, -0.08)], PAIN_F) for x in (-0.42, 0.0, 0.42)],
    "energie": [(etoile(8, 0.98, 0.62), JAUNE), (rond(0, 0, 0.50), (255, 226, 130)), (rond(0, 0, 0.50, de=200, a=340), (244, 176, 70))],
    "bourse": [(courbe((-0.30, 0.42), ((-0.95, 0.05), (-0.95, -0.86), (0, -0.86)), ((0.95, -0.86), (0.95, 0.05), (0.30, 0.42))), CUIR),
               (courbe((-0.30, 0.50), ((-0.50, 0.80), (-0.42, 0.92), (-0.12, 0.76)), ((0.0, 0.96), (0.12, 0.96), (0.14, 0.76)), ((0.42, 0.92), (0.50, 0.80), (0.30, 0.50))), CUIR),
               (boite(-0.36, 0.38, 0.36, 0.52, 0.06), ROUGE), (rond(0.04, -0.28, 0.32), JAUNE), (rond(0.04, -0.28, 0.20), (222, 164, 58))],
    "sac": [(courbe((-0.30, 0.55), ((-0.34, 1.0), (0.34, 1.0), (0.30, 0.55)), (0.18, 0.55), ((0.20, 0.82), (-0.20, 0.82), (-0.18, 0.55))), PAIN_F),
            (boite(-0.74, -0.86, 0.74, 0.60, 0.22), CUIR), (courbe((-0.74, 0.40), ((-0.74, 0.62), (0.74, 0.62), (0.74, 0.40)), (0.74, 0.0), ((0.4, -0.22), (-0.4, -0.22), (-0.74, 0.0))), (180, 122, 76)),
            (boite(-0.14, -0.30, 0.14, 0.04, 0.05), JAUNE)],
    "journal": [(boite(-0.72, -0.90, 0.66, 0.90, 0.10), ROUGE), (boite(-0.56, -0.80, 0.72, 0.82, 0.05), CREME), (boite(-0.72, -0.90, -0.46, 0.90, 0.10), (128, 30, 44)),
                (boite(-0.28, 0.36, 0.52, 0.46), NUIT), (boite(-0.28, 0.08, 0.52, 0.18), NUIT), (boite(-0.28, -0.20, 0.30, -0.10), NUIT), (boite(0.24, -0.98, 0.42, -0.40), OR)],
    "reglages": [(etoile(9, 0.96, 0.70, math.pi / 18), ACIER), (rond(0, 0, 0.72), ACIER), (rond(0, 0, 0.50), (150, 162, 184)), (rond(0, 0, 0.28), NUIT)],
    "photo": [(boite(-0.34, 0.36, 0.34, 0.72, 0.10), NUIT), (boite(-0.94, -0.64, 0.94, 0.48, 0.16), NUIT), (boite(-0.94, -0.10, 0.94, 0.14), ROUGE), (rond(0, -0.08, 0.50), CREME), (rond(0, -0.08, 0.38), (92, 140, 176)), (rond(-0.12, 0.06, 0.12), CREME)],
    "oeil": [(courbe((-0.98, 0.0), ((-0.50, 0.74), (0.50, 0.74), (0.98, 0.0)), ((0.50, -0.74), (-0.50, -0.74), (-0.98, 0.0))), CREME), (rond(0, 0.02, 0.44), (92, 140, 176)), (rond(0, 0.02, 0.22), NUIT), (rond(-0.14, 0.18, 0.10), CREME)],
    "epee": [([(0.62, 0.96), (0.96, 0.62), (-0.18, -0.44), (-0.44, -0.18)], ACIER), ([(0.62, 0.96), (0.78, 0.78), (-0.31, -0.31), (-0.44, -0.18)], CREME),
             ([(-0.66, 0.02), (-0.54, 0.14), (0.14, -0.54), (0.02, -0.66)], JAUNE), ([(-0.30, -0.44), (-0.44, -0.30), (-0.80, -0.66), (-0.66, -0.80)], CUIR), (rond(-0.78, -0.78, 0.16), JAUNE)],
    "parler": [(courbe((-0.30, -0.44), (-0.62, -0.92), (0.02, -0.52), ((0.60, -0.52), (0.94, -0.22), (0.94, 0.14)), ((0.94, 0.56), (0.52, 0.84), (0.0, 0.84)), ((-0.52, 0.84), (-0.94, 0.56), (-0.94, 0.14)), ((-0.94, -0.12), (-0.70, -0.34), (-0.30, -0.44))), CREME)]
        + [(rond(x, 0.16, 0.12), NUIT) for x in (-0.42, 0.0, 0.42)],
    "main": [(courbe((-0.40, -0.92), ((-0.56, -0.40), (-0.96, -0.10), (-0.84, 0.10)), ((-0.72, 0.24), (-0.52, 0.04), (-0.40, -0.10)), (-0.40, 0.62), ((-0.40, 0.78), (-0.16, 0.78), (-0.16, 0.62)), (-0.14, 0.76), ((-0.12, 0.94), (0.12, 0.94), (0.12, 0.76)), (0.14, 0.62), ((0.16, 0.80), (0.40, 0.78), (0.40, 0.60)), (0.42, 0.40), ((0.46, 0.56), (0.68, 0.54), (0.68, 0.36)), ((0.70, -0.20), (0.62, -0.50), (0.46, -0.92))), (250, 214, 180)),
             (boite(-0.46, -0.98, 0.52, -0.70, 0.06), ROUGE)],
    "fleche": [([(0, 0.92), (0.72, -0.10), (0.26, -0.10), (0.26, -0.86), (-0.26, -0.86), (-0.26, -0.10), (-0.72, -0.10)], JAUNE)],
    "exclamation": [(courbe((-0.24, 0.94), (0.24, 0.94), (0.14, -0.34), (-0.14, -0.34)), ROUGE), (rond(0, -0.70, 0.20), ROUGE)],
    "tram": [(boite(-0.62, -0.70, 0.62, 0.86, 0.26), CREME), (boite(-0.62, -0.70, 0.62, -0.16, 0.10), (63, 167, 160)), (boite(-0.46, -0.02, 0.46, 0.58, 0.12), NUIT), (rond(-0.36, -0.42, 0.11), JAUNE), (rond(0.36, -0.42, 0.11), JAUNE), (boite(-0.76, -0.94, 0.76, -0.80), NUIT)],
    "couronne": [([(-0.84, -0.56), (-0.92, 0.50), (-0.44, 0.02), (0, 0.80), (0.44, 0.02), (0.92, 0.50), (0.84, -0.56)], JAUNE), (boite(-0.84, -0.74, 0.84, -0.42, 0.05), (222, 164, 58)), (rond(0, -0.58, 0.12), ROUGE), (rond(-0.50, -0.58, 0.09), (92, 140, 176)), (rond(0.50, -0.58, 0.09), (92, 140, 176))]
        + [(rond(x, y, 0.12), CREME) for x, y in ((-0.92, 0.56), (0, 0.86), (0.92, 0.56))],
    "maison": [(boite(-0.62, -0.86, 0.62, 0.14), CREME), ([(-0.94, 0.06), (0, 0.92), (0.94, 0.06)], ARDOISE), (boite(-0.20, -0.86, 0.20, -0.24, 0.0), CUIR), (boite(-0.50, -0.42, -0.28, -0.14), JAUNE), (boite(0.28, -0.42, 0.50, -0.14), JAUNE)],
    "pluie": [(courbe((-0.94, 0.02), ((-0.90, 1.02), (0.90, 1.02), (0.94, 0.02)), ((0.78, 0.20), (0.44, 0.20), (0.32, 0.02)), ((0.16, 0.20), (-0.16, 0.20), (-0.32, 0.02)), ((-0.44, 0.20), (-0.78, 0.20), (-0.94, 0.02))), ROUGE),
              (courbe((-0.06, 0.12), (0.06, 0.12), (0.06, -0.66), ((0.06, -1.0), (0.46, -1.0), (0.46, -0.62)), (0.34, -0.62), ((0.34, -0.84), (0.18, -0.84), (0.18, -0.66)), (0.18, -0.60), (-0.06, -0.60)), CUIR)],
    "coche": [([(-0.86, 0.0), (-0.60, 0.26), (-0.22, -0.16), (0.62, 0.72), (0.88, 0.46), (-0.22, -0.70)], VERT)],
    "squat": [(boite(-0.66, -0.94, 0.66, 0.02), (232, 210, 202)), ([(-0.96, -0.10), (0, 0.50), (0.96, -0.10)], ARDOISE), ([(-0.62, -0.36), (-0.52, -0.18), (0.62, -0.72), (0.52, -0.90)], PAIN_F),
              ([(0.62, -0.36), (0.52, -0.18), (-0.62, -0.72), (-0.52, -0.90)], PAIN_C), ([(-0.40, 0.36), (-0.50, 0.90), (-0.20, 0.64), (0, 0.99), (0.20, 0.64), (0.50, 0.90), (0.40, 0.36)], JAUNE)],
}


def icones():
    n, fin, col = 128, 4, 5
    rangs = -(-len(ICONES) // col)
    atlas = Image.new("RGBA", (n * col, n * rangs), (0, 0, 0, 0))
    for i, (nom, pieces) in enumerate(ICONES.items()):
        g = n * fin
        encre = Image.new("L", (g, g), 0)
        couleur = Image.new("RGB", (g, g), ENCRE)
        d1, d2 = ImageDraw.Draw(encre), ImageDraw.Draw(couleur)
        for trace, c in pieces:
            p = poser(trace, g / 2, g / 2, g * 0.40)
            d1.polygon(p, fill=255)
        # Le trait d'encre : la silhouette, épaissie tout autour.
        epais = np.asarray(encre.filter(ImageFilter.GaussianBlur(5.5 * fin / 4)), float)
        epais = (doux(20, 60, epais) * 255).astype(np.uint8)
        fond = Image.fromarray(epais, "L")
        for trace, c in pieces:
            p = poser(trace, g / 2, g / 2, g * 0.40)
            d2.polygon(p, fill=c)
            d2.line(p + [p[0], p[1]], fill=ENCRE if nom not in ("lys",) else OR_SOMBRE, width=int(2.2 * fin / 2), joint="curve")
        if nom == "lys":
            for trace, c in pieces:
                d2.polygon(poser(trace, g / 2, g / 2, g * 0.375), fill=c)
        image = Image.merge("RGBA", (*couleur.split(), fond)).resize((n, n), Image.LANCZOS)
        atlas.paste(image, (n * (i % col), n * (i // col)))
    atlas.save(os.path.join(SORTIE, "icones.png"), optimize=True)
    with open(os.path.join(SORTIE, "icones.txt"), "w", encoding="utf-8") as f:
        f.write("%d %d\n%s\n" % (n, col, "\n".join(ICONES)))


# --- Les signes de manga, au-dessus d'une tête (scripts/effets.gd) -------------------------------

BLEU_EAU, VIF = (120, 196, 240), (226, 52, 62)


def _arc(cx, cy, r1, r2, de, a, pas=20):
    """Un morceau d'anneau, d'un angle à l'autre."""
    return rond(cx, cy, r2, de=de, a=a, pas=pas) + rond(cx, cy, r1, de=a, a=de, pas=pas)


def _veine():
    traits = []
    for k in range(4):
        c, s = math.cos(math.pi / 2 * k), math.sin(math.pi / 2 * k)
        coude = _arc(0.86, 0.86, 0.46, 0.72, 180, 270)
        traits.append([(x * c - y * s, x * s + y * c) for x, y in coude])
    return traits


def _spirale():
    dehors, dedans = [], []
    for i in range(61):
        a, r = math.radians(20 + i * 14), 0.10 + 0.0135 * i
        dehors.append(((r + 0.085) * math.cos(a), (r + 0.085) * math.sin(a)))
        dedans.append(((r - 0.085) * math.cos(a), (r - 0.085) * math.sin(a)))
    return dehors + dedans[::-1]


def _eclat(cx, cy, r):
    return courbe((cx, cy + r), ((cx + 0.10 * r, cy + 0.25 * r), (cx + 0.25 * r, cy + 0.10 * r), (cx + 0.72 * r, cy)), ((cx + 0.25 * r, cy - 0.10 * r), (cx + 0.10 * r, cy - 0.25 * r), (cx, cy - r)),
                  ((cx - 0.10 * r, cy - 0.25 * r), (cx - 0.25 * r, cy - 0.10 * r), (cx - 0.72 * r, cy)), ((cx - 0.25 * r, cy + 0.10 * r), (cx - 0.10 * r, cy + 0.25 * r), (cx, cy + r)))


SIGNES = {
    "exclamation": [(courbe((-0.16, 0.92), (0.44, 0.84), (0.10, -0.22), (-0.18, -0.20)), VIF), (rond(-0.12, -0.60, 0.21), VIF)],
    "question": [(_arc(0.0, 0.36, 0.24, 0.56, 200, -30), (70, 120, 214)), (courbe((0.24, 0.10), (0.50, 0.10), ((0.42, -0.10), (0.20, -0.10), (0.18, -0.30)), (-0.14, -0.30), ((-0.14, -0.02), (0.10, 0.0), (0.24, 0.10))), (70, 120, 214)), (rond(0.02, -0.66, 0.20), (70, 120, 214))],
    "goutte": [(courbe((0.0, 0.96), ((0.20, 0.40), (0.56, 0.10), (0.56, -0.34)), ((0.56, -0.72), (0.30, -0.92), (0.0, -0.92)), ((-0.30, -0.92), (-0.56, -0.72), (-0.56, -0.34)), ((-0.56, 0.10), (-0.20, 0.40), (0.0, 0.96))), BLEU_EAU),
               (_arc(0.0, -0.36, 0.26, 0.38, 110, 200), (236, 250, 255))],
    "veine": [(t, VIF) for t in _veine()],
    "eclats": [(_eclat(-0.18, 0.10, 0.80), JAUNE), (_eclat(0.60, 0.56, 0.40), JAUNE), (_eclat(0.52, -0.58, 0.34), JAUNE)],
    "note": [(rond(-0.42, -0.56, 0.28, 0.22), (238, 124, 60)), (rond(0.42, -0.36, 0.28, 0.22), (238, 124, 60)), (boite(-0.26, -0.56, -0.12, 0.62), (238, 124, 60)), (boite(0.58, -0.36, 0.72, 0.80), (238, 124, 60)), ([(-0.26, 0.62), (0.72, 0.82), (0.72, 0.52), (-0.26, 0.32)], (238, 124, 60))],
    "points": [(rond(x, 0.0, 0.21), (104, 96, 140)) for x in (-0.62, 0.0, 0.62)],
    "spirale": [(_spirale(), (120, 92, 190))],
}


def signes():
    """Un bord blanc puis un trait d'encre : on les lit sur un mur clair comme dans la nuit."""
    n, fin, col = 128, 4, 4
    atlas = Image.new("RGBA", (n * col, n * -(-len(SIGNES) // col)), (0, 0, 0, 0))
    for i, pieces in enumerate(SIGNES.values()):
        g = n * fin
        forme, couleur = Image.new("L", (g, g), 0), Image.new("RGB", (g, g), ENCRE)
        d1 = ImageDraw.Draw(forme)
        for trace, c in pieces:
            d1.polygon(poser(trace, g / 2, g / 2, g * 0.35), fill=255)
        def elargir(flou, seuil):
            return doux(seuil, seuil + 30, np.asarray(forme.filter(ImageFilter.GaussianBlur(flou)), float))
        encre, blanc = elargir(22, 14), elargir(13, 22)
        rgb = np.ones((g, g, 3)) * np.array(ENCRE, float)
        rgb = melange(rgb, (255, 253, 246), blanc)
        d2 = ImageDraw.Draw(couleur)
        for trace, c in pieces:
            d2.polygon(poser(trace, g / 2, g / 2, g * 0.35), fill=c)
        rgb = melange(rgb, np.asarray(couleur, float), np.asarray(forme, float) / 255.0)
        image = Image.fromarray(np.dstack([rgb, encre * 255.0]).round().astype(np.uint8), "RGBA").resize((n, n), Image.LANCZOS)
        atlas.paste(image, (n * (i % col), n * (i // col)))
    atlas.save(os.path.join(SORTIE, "signes.png"), optimize=True)


def sceau():
    """Un sceau de cire rouge, son bourrelet irrégulier, son cercle et sa fleur de lys en relief, passés à l'or."""
    n, fin = 256, 3
    g = n * fin
    y, x = np.mgrid[0:g, 0:g]
    dx, dy = (x + 0.5) / g * 2.0 - 1.0, (y + 0.5) / g * 2.0 - 1.0
    r, a = np.hypot(dx, dy), np.arctan2(dy, dx)
    bord = 0.86 + 0.030 * np.sin(a * 7 + 0.6) + 0.017 * np.sin(a * 13 + 2.0) + 0.012 * np.sin(a * 4)
    lys = Image.new("L", (g, g), 0)
    d = ImageDraw.Draw(lys)
    for t in FLEUR:
        d.polygon(poser(t, g / 2, g / 2, g * 0.235), fill=255)
    lys = np.asarray(lys.filter(ImageFilter.GaussianBlur(1.2)), float) / 255.0
    cercle = doux(0.030, 0.018, np.abs(r - 0.645))
    dore = np.maximum(lys, cercle)
    # Le relief : le bourrelet de cire, puis tout ce qui est doré, bombé.
    bombe = np.asarray(Image.fromarray((dore * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(5)), float) / 255.0
    haut = 0.055 * np.exp(-((r - (bord - 0.10)) / 0.055) ** 2) + 0.030 * bombe
    gy, gx = np.gradient(haut, 2.0 / g)
    jour = (-gx * -0.62 - gy * -0.78) / np.sqrt(1.0 + gx ** 2 + gy ** 2)
    def tons(ombre, base, clair):
        c = melange(np.ones((g, g, 3)) * np.array(base, float), ombre, doux(-0.10, -0.22, jour))
        return melange(c, clair, doux(0.20, 0.32, jour))
    rgb = tons((112, 24, 42), (178, 44, 58), (236, 122, 116))
    rgb = melange(rgb, (146, 32, 50), doux(0.70, 0.62, r) * 0.55 * (1.0 - dore))
    rgb = melange(rgb, tons((150, 98, 36), (233, 189, 85), (255, 244, 190)), dore)
    rgb = melange(rgb, ENCRE, doux(bord - 0.035, bord - 0.022, r))
    rgb = melange(rgb, (255, 253, 246), doux(bord + 0.008, bord + 0.020, r))
    rgb = melange(rgb, ENCRE, doux(bord + 0.052, bord + 0.064, r))
    alpha = doux(bord + 0.098, bord + 0.084, r)
    image = Image.fromarray(np.dstack([rgb, alpha * 255.0]).clip(0, 255).round().astype(np.uint8), "RGBA")
    image.resize((n, n), Image.LANCZOS).save(os.path.join(SORTIE, "sceau.png"), optimize=True)


if __name__ == "__main__":
    os.makedirs(SORTIE, exist_ok=True)
    for f in (parchemin, cartouche, bulle, boutons, ronds, voiles, jauges, touche, icones, signes, sceau):
        f()
    for f in sorted(os.listdir(SORTIE)):
        if f.endswith(".png"):
            print("%-26s %4d Ko" % (f, os.path.getsize(os.path.join(SORTIE, f)) // 1024))
