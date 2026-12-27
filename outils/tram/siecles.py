"""Ce qu'on voit par les fenêtres du Tram Z (quête 7, v59) : deux frises par siècle, dessinées ici de A à Z.

    python3 outils/tram/siecles.py interface        → siecles_loin.webp (les façades) et siecles_pres.webp (la rue)

Six rangées, une par arrêt : 2026, 1949, 1896, 1789, 1472, 1456 (dans l'ordre d'EPOQUES, scripts/voyage_z.gd). Chaque frise se
referme sur elle-même : le bout droit continue le bout gauche. Tout est en mètres, y vers le haut, et shaders/siecles.gdshader les
pose à leur vraie distance. Ce sont des évocations : ni une rue ni une personne précises.
"""
import math
import random
import sys

import numpy as np
import skia
from PIL import Image

LARGE = 4096
LOIN = dict(haut=384, m=30.0, bas=-0.6)         # points de haut, points par mètre, hauteur du bord du bas
PRES = dict(haut=320, m=82.0, bas=-0.7)
ENCRE = 0x1E1730
PEAUX = (0xF6D3B6, 0xEBBE97, 0xC98F68, 0x8E5B40)


def teinte(c, k=0.0, alpha=1.0):
    """La couleur c, assombrie (k < 0) ou éclaircie (k > 0)."""
    r, v, b = (c >> 16) & 255, (c >> 8) & 255, c & 255
    f = (lambda x: x * (1 + k)) if k < 0 else (lambda x: x + (255 - x) * k)
    return skia.Color(*(int(max(0, min(255, f(x)))) for x in (r, v, b)), int(255 * alpha))


class Frise:
    def __init__(self, reglage, lumiere=1.0):
        self.m, self.bas, self.haut = reglage["m"], reglage["bas"], reglage["haut"]
        self.surface = skia.Surface(LARGE, self.haut)
        self.c = self.surface.getCanvas()
        self.c.clear(0)
        self.tour = LARGE / self.m
        self.trait = 0.030 if self.m > 50 else 0.075

    def placer(self, x, faire, y=0.0, k=1.0, miroir=False):
        """Dessine `faire()` au point x, et de l'autre côté du raccord."""
        x %= self.tour
        for d in (-self.tour, 0.0, self.tour):
            self.c.save()
            self.c.scale(self.m, -self.m)
            self.c.translate(x + d, y - self.bas - self.haut / self.m)
            self.c.scale(-k if miroir else k, k)
            faire()
            self.c.restore()

    # Les formes : remplies, puis cernées.
    def forme(self, p, c, k=0.0, trait=True, alpha=1.0, large=None):
        self.c.drawPath(p, skia.Paint(AntiAlias=True, Color=teinte(c, k, alpha)))
        if trait:
            self.c.drawPath(p, skia.Paint(AntiAlias=True, Color=teinte(ENCRE), Style=skia.Paint.kStroke_Style, StrokeWidth=large or self.trait, StrokeJoin=skia.Paint.kRound_Join, StrokeCap=skia.Paint.kRound_Cap))

    def poly(self, pts, c, k=0.0, trait=True, alpha=1.0):
        p = skia.Path()
        p.addPoly([skia.Point(*q) for q in pts], True)
        self.forme(p, c, k, trait, alpha)

    def rect(self, x, y, l, h, c, k=0.0, rond=0.0, trait=True, alpha=1.0):
        p = skia.Path()
        p.addRoundRect(skia.Rect.MakeXYWH(x, y, l, h), rond, rond)
        self.forme(p, c, k, trait, alpha)

    def ovale(self, x, y, rx, ry, c, k=0.0, trait=True, alpha=1.0):
        p = skia.Path()
        p.addOval(skia.Rect.MakeLTRB(x - rx, y - ry, x + rx, y + ry))
        self.forme(p, c, k, trait, alpha)

    def ligne(self, pts, c, large, k=0.0, cerne=True):
        """Un trait épais, arrondi ; `pts` se suivent en courbe."""
        p = skia.Path()
        p.moveTo(*pts[0])
        if len(pts) == 3:
            p.quadTo(*pts[1], *pts[2])
        else:
            for q in pts[1:]:
                p.lineTo(*q)
        for l, coul in ([(large + 2 * self.trait * 0.8, teinte(ENCRE))] if cerne else []) + [(large, teinte(c, k))]:
            self.c.drawPath(p, skia.Paint(AntiAlias=True, Color=coul, Style=skia.Paint.kStroke_Style, StrokeWidth=l, StrokeCap=skia.Paint.kRound_Cap, StrokeJoin=skia.Paint.kRound_Join))

    def lueur(self, x, y, r, c, force=0.6):
        s = skia.GradientShader.MakeRadial(skia.Point(x, y), r, [teinte(c, 0.2, force), teinte(c, 0, force * 0.3), teinte(c, 0, 0)], [0, 0.4, 1])
        self.c.drawCircle(x, y, r, skia.Paint(AntiAlias=True, Shader=s))

    def image(self):
        a = self.surface.toarray(colorType=skia.kRGBA_8888_ColorType)
        return Image.fromarray(a, "RGBA")


# --- Les façades ----------------------------------------------------------------------------------------------------------------------

def fenetre(f, x, y, l, h, allumee, volets=None, cintre=False):
    f.rect(x - l / 2 - 0.10, y - 0.10, l + 0.20, h + 0.20, 0xF4EAD2, trait=False)
    p = skia.Path()
    if cintre:
        p.moveTo(x - l / 2, y); p.lineTo(x - l / 2, y + h - l / 2); p.arcTo(skia.Rect.MakeLTRB(x - l / 2, y + h - l, x + l / 2, y + h), 180, -180, False); p.lineTo(x + l / 2, y); p.close()
    else:
        p.addRect(skia.Rect.MakeXYWH(x - l / 2, y, l, h))
    f.forme(p, 0xFFD27A if allumee else 0x39466E)
    f.ligne([(x, y), (x, y + h)], 0xF4EAD2, 0.05, cerne=False)
    f.ligne([(x - l / 2, y + h * 0.6), (x + l / 2, y + h * 0.6)], 0xF4EAD2, 0.05, cerne=False)
    if volets:
        for c in (-1, 1):
            f.rect(x + c * (l / 2 + 0.30) - 0.24, y, 0.48, h, volets)
            for q in range(1, 5):
                f.ligne([(x + c * (l / 2 + 0.30) - 0.17, y + h * q / 5), (x + c * (l / 2 + 0.30) + 0.17, y + h * q / 5)], volets, 0.04, -0.3, cerne=False)


def immeuble(f, r, l, etages, mur, toit, nuit, boutique=None, volets=None):
    """Tuffeau et ardoise : une boutique, des étages, des lucarnes."""
    h0, he = 3.3, 2.75
    h = h0 + etages * he
    f.rect(0, -0.6, l, h + 0.6, mur)
    for k in range(etages + 1):
        f.rect(-0.08, h0 + k * he - 0.12, l + 0.16, 0.22, mur, 0.35)
    n = max(2, int(l / 2.4))
    for e in range(etages):
        for i in range(n):
            fenetre(f, l * (i + 0.5) / n, h0 + e * he + 0.42, 0.95, 1.75, r.random() < nuit, volets if l / n > 2.1 else None)
    f.poly([(-0.15, h + 0.1), (0.7, h + 2.0), (l - 0.7, h + 2.0), (l + 0.15, h + 0.1)], toit)
    for k in range(1, 5):
        f.ligne([(0.17 * k * 0.9, h + 0.1 + 0.38 * k), (l - 0.17 * k * 0.9, h + 0.1 + 0.38 * k)], toit, 0.035, -0.25, cerne=False)
    for i in range(n):
        x = l * (i + 0.5) / n
        if (i + n) % 2:
            f.poly([(x - 0.55, h + 0.25), (x - 0.55, h + 1.35), (x, h + 1.95), (x + 0.55, h + 1.35), (x + 0.55, h + 0.25)], mur, 0.2)
            fenetre(f, x, h + 0.38, 0.55, 0.85, r.random() < nuit)
    f.rect(l - 1.6, h + 1.4, 0.8, 1.5, 0xB06A4A)
    if boutique:
        c, mot = boutique
        f.rect(0.35, -0.6, l - 0.7, 3.35, c)
        f.rect(0.55, 2.25, l - 1.1, 0.42, c, 0.28)
        for i in range(max(2, int(l / 2.6))):
            w = (l - 1.3) / max(2, int(l / 2.6))
            f.rect(0.65 + i * w + 0.08, 0.25, w - 0.16, 1.65, 0xFFDC92 if nuit > 0.3 else 0x5B7393)
        q = int(l / 0.6)
        for i in range(q):
            a = 0.35 + (l - 0.7) * i / q
            b = 0.35 + (l - 0.7) * (i + 1) / q
            f.poly([(a, 2.25), (b, 2.25), (b + 0.05, 1.75), (a - 0.05, 1.75)], c if i % 2 else 0xF6EEDC, 0.15, trait=False)
    else:
        f.rect(l / 2 - 0.65, -0.6, 1.3, 3.1, 0x5A3A2A)
        for i in (-1, 1):
            if l > 5:
                fenetre(f, l / 2 + i * l * 0.31, 0.55, 1.0, 1.7, r.random() < nuit, volets)


def colombage(f, r, l, etages, nuit, bois=0x6A3C26, terre=0xEEDCB4):
    """Une maison à pans de bois : chaque étage avance sur celui du dessous."""
    y, d = -0.6, 0.0
    for e in range(etages):
        h = 3.2 if e == 0 else 2.6
        x0, x1 = -d, l + d
        f.rect(x0, y, x1 - x0, h, 0xB9AD9C if e == 0 else terre)
        n = max(2, int(l / 1.9))
        if e:
            for i in range(n + 1):
                x = x0 + (x1 - x0) * i / n
                f.ligne([(x, y), (x, y + h)], bois, 0.17, cerne=False)
            for i in range(n):
                a, b = x0 + (x1 - x0) * i / n, x0 + (x1 - x0) * (i + 1) / n
                if (i + e) % 3 == 1:
                    fenetre(f, (a + b) / 2, y + 0.8, 0.75, 1.15, r.random() < nuit)
                else:
                    f.ligne([(a, y), (b, y + h)], bois, 0.13, cerne=False)
                    f.ligne([(b, y), (a, y + h)], bois, 0.13, cerne=False)
        else:
            f.rect(l * 0.16, y, 1.2, 2.6, 0x4A2A1C, rond=0.25)
            fenetre(f, l * 0.68, 0.45, 1.5, 1.25, r.random() < nuit)
        y += h
        f.rect(x0 - 0.1, y - 0.16, x1 - x0 + 0.2, 0.28, bois)
        d += 0.22
    x0, x1 = -d - 0.1, l + d + 0.1
    pointe = y + (x1 - x0) * 0.62
    f.poly([(x0, y), ((x0 + x1) / 2, pointe), (x1, y)], terre)
    for k in (0.33, 0.66):
        f.ligne([(x0 + (x1 - x0) * 0.5 * k, y + (pointe - y) * k), (x1 - (x1 - x0) * 0.5 * k, y + (pointe - y) * k)], bois, 0.15, cerne=False)
    f.ligne([((x0 + x1) / 2, y), ((x0 + x1) / 2, pointe)], bois, 0.15, cerne=False)
    f.ligne([(x0 - 0.25, y - 0.25), ((x0 + x1) / 2, pointe + 0.15), (x1 + 0.25, y - 0.25)][:2], 0x55607A, 0.34)
    f.ligne([((x0 + x1) / 2, pointe + 0.15), (x1 + 0.25, y - 0.25)], 0x55607A, 0.34)


def theatre(f, nuit):
    f.rect(0, -0.6, 17, 9.4, 0xEEDFBC)
    f.rect(-0.3, 8.6, 17.6, 0.5, 0xEEDFBC, 0.4)
    for i in range(3):
        x = 4.5 + 4 * i
        p = skia.Path()
        p.addRoundRect(skia.Rect.MakeXYWH(x - 1.0, -0.8, 2.0, 4.0), 1.0, 1.0)
        f.forme(p, 0xFFCF78 if nuit > 0.3 else 0x6A5A64)
        fenetre(f, x, 4.6, 1.5, 3.0, nuit > 0.3, cintre=True)
    for i in range(4):
        x = 2.5 + 4 * i
        for c in (-0.42, 0.42):
            f.rect(x + c - 0.22, 3.9, 0.44, 4.5, 0xF8EFD8)
            f.rect(x + c - 0.32, 8.2, 0.64, 0.34, 0xE8C878)
    f.rect(-0.2, 3.5, 17.4, 0.40, 0xEEDFBC, 0.35)
    f.poly([(1.2, 9.1), (2.4, 11.0), (14.6, 11.0), (15.8, 9.1)], 0x6E7F9A)
    for x in (1.4, 15.6):
        f.ovale(x, 9.7, 0.45, 0.6, 0xF6EEDC)
        f.ovale(x, 10.5, 0.26, 0.28, 0xF6EEDC)


def clocher(f, fleche, corps=0xE2D4B8):
    """Deux tours et le pignon d'une cathédrale ; `fleche` : la hauteur des flèches, ou zéro si elles ne sont pas bâties."""
    f.rect(0, -0.6, 9.5, 8.2, corps, -0.06)
    for x in (0, 6.5):
        f.rect(x, -0.6, 3.0, 10.4, corps)
        for y in (3.0, 6.6):
            fenetre(f, x + 1.5, y, 0.9, 2.4, False, cintre=True)
        if fleche:
            f.poly([(x - 0.1, 9.8), (x + 1.5, 9.8 + fleche), (x + 3.1, 9.8)], 0x8494AE)
        else:
            f.poly([(x - 0.15, 9.8), (x + 1.5, 10.9), (x + 3.15, 9.8)], 0x6F7F9A)
    f.rect(3.7, -0.6, 2.1, 4.2, 0x5A3A2A, rond=1.0)
    f.ovale(4.75, 5.8, 1.1, 1.1, 0x4A78C8)


def chateau(f, l, nuit):
    """La forteresse du temps du roi : schiste et tuffeau en bandes, et des toits en poivrière sur les tours."""
    f.rect(0, -0.6, l, 6.6, 0x4E4A5A)
    for y in (1.6, 3.6):
        f.rect(0, y, l, 0.5, 0xE6D8B8, trait=False)
    for i in range(int(l / 0.9)):
        f.rect(0.9 * i + 0.1, 6.0, 0.55, 0.6, 0x4E4A5A)
    for i in range(int(l / 8.5)):
        x = 4.2 + 8.5 * i
        f.rect(x - 2.1, -0.6, 4.2, 8.4, 0x57526A)
        for y in (1.0, 2.6, 4.2, 5.8):
            f.rect(x - 2.1, y, 4.2, 0.55, 0xF0E2C0, trait=False)
        f.rect(x - 2.1, -0.6, 4.2, 8.4, 0x57526A, alpha=0.0)
        f.rect(x - 2.3, 7.6, 4.6, 0.7, 0xF0E2C0)
        f.poly([(x - 2.5, 8.3), (x, 12.0), (x + 2.5, 8.3)], 0x6E86B8)
        for k in range(1, 5):
            f.ligne([(x - 2.5 + 0.5 * k, 8.3 + 0.74 * k), (x + 2.5 - 0.5 * k, 8.3 + 0.74 * k)], 0x6E86B8, 0.05, -0.25, cerne=False)
        fenetre(f, x, 6.2, 0.6, 1.1, r_(i) < nuit, cintre=True)
        f.poly([(x, 11.9), (x + 1.2, 11.6), (x, 11.3)], (0xD8303E, 0xF2C94C, 0x3A6AC8)[i % 3])


def r_(k):
    x = math.sin(k * 127.1 + 31.7) * 43758.5453
    return x - math.floor(x)


def facades(rang):
    f = Frise(LOIN)
    r = random.Random(700 + rang)
    x = 0.0
    fin = f.tour
    nuit = (0.62, 0.12, 0.10, 0.25, 0.20, 0.75)[rang]
    murs = ((0xF0E2C4, 0xE8D4B0, 0xE6DCCB), (0xD8CCB4, 0xC8BBA6, 0xD2C0A2), (0xF6E6C2, 0xEFD9AC, 0xF4E0C8), (0xE4D2AE, 0xD8C4A2, 0xEADBC0))
    boutiques = ((0x2F6F8F, 0xC8324E, 0x2F7A56, 0x7A3A8A), (0x7A5A3A, 0x3A5A6A, 0x8A3A3A), (0xB8322E, 0x2F6A4E, 0x2A4A8A, 0xC88A2A), (0x7A4A2E, 0x5A6A4A))
    repere = {0: [(theatre, 17.0)], 2: [(theatre, 17.0)], 3: [(lambda f, n: clocher(f, 2.2), 9.5)], 4: [(lambda f, n: clocher(f, 0), 9.5)], 1: [(lambda f, n: clocher(f, 2.2), 9.5)]}.get(rang, [])
    if rang == 5:                       # le château, puis deux maisons, et l'on recommence
        while x < fin - 1:
            if fin - x > 40:
                l = 34.0
                f.placer(x, lambda: chateau(f, l, nuit))
                x += l + 0.6
            else:
                l = min(5.0 + r.random() * 2.5, fin - x - 0.6)
                if fin - x - l < 5:
                    l = fin - x - 0.7
                f.placer(x + 0.35, lambda: colombage(f, r, l, 2, nuit))
                x += l + 0.7
        return f.image()
    milieu = fin * 0.36
    while x < fin - 1:
        if repere and x > milieu:
            faire, l = repere.pop()
            f.placer(x + 0.4, lambda: faire(f, nuit))
            x += l + 0.8
            continue
        vieux = rang == 4 or rang == 3 and r.random() < 0.45
        l = (4.2 + r.random() * 2.8) if vieux else (6.2 + r.random() * 5.5)
        if fin - x - l < 5.5:
            l = fin - x - (0.9 if vieux else 0.1)
        etages = r.choice((2, 3) if vieux else (2, 2, 3))
        graine = r.random()
        def un(l=l, etages=etages, graine=graine, vieux=vieux):
            t = random.Random(graine)                 # le même des deux côtés du raccord
            if vieux:
                colombage(f, t, l, etages, nuit, t.choice((0x6A3C26, 0x7A3A30, 0x4E5A48)), t.choice((0xEEDCB4, 0xE8C8A0, 0xDCD6C0)))
            else:
                b = (t.choice(boutiques[rang]), "") if t.random() < (0.75, 0.6, 0.7, 0.3)[rang] else None
                immeuble(f, t, l, etages, t.choice(murs[rang]), (0x5E6E8E, 0x56607A, 0x64789E, 0x5A6684)[rang], nuit, b, t.choice((0x6E8FA0, 0x7A9A7A, 0xB07A5A, None)))
        f.placer(x + (0.45 if vieux else 0.05), un)
        x += l + (0.9 if vieux else 0.1)
    return f.image()


# --- La rue --------------------------------------------------------------------------------------------------------------------------

def tete(f, y, peau, cheveux, coiffe, regard=1, humeur="gaie"):
    """Une tête d'anime, menton en y : 34 cm de haut, de grands yeux, tournée vers le tram."""
    f.ovale(0, y + 0.15, 0.155, 0.17, peau)
    for c in (-1, 1):
        f.ovale(c * 0.066 + 0.012 * regard, y + 0.135, 0.030, 0.046, 0xFFFFFF, trait=False)
        f.ovale(c * 0.066 + 0.020 * regard, y + 0.130, 0.021, 0.037, ENCRE, trait=False)
        f.ovale(c * 0.066 + 0.028 * regard, y + 0.147, 0.008, 0.010, 0xFFFFFF, trait=False)
        f.ovale(c * 0.105, y + 0.075, 0.026, 0.013, 0xE8785A, trait=False, alpha=0.5)
    if humeur == "surprise":
        f.ovale(0.01 * regard, y + 0.045, 0.022, 0.030, 0x8A2A32, trait=False)
    else:
        f.ligne([(-0.035, y + 0.055), (0.01, y + 0.030), (0.045, y + 0.055)], 0x8A2A32, 0.013, cerne=False)
    p = skia.Path()                                  # la frange
    p.moveTo(-0.165, y + 0.15); p.quadTo(-0.17, y + 0.36, 0, y + 0.345); p.quadTo(0.17, y + 0.36, 0.165, y + 0.15)
    p.lineTo(0.10, y + 0.215); p.lineTo(0.05, y + 0.185); p.lineTo(0.0, y + 0.225); p.lineTo(-0.06, y + 0.185); p.lineTo(-0.11, y + 0.22); p.close()
    f.forme(p, cheveux)


def chapeau(f, y, sorte, c):
    if sorte == "canotier":
        f.rect(-0.13, y + 0.27, 0.26, 0.13, 0xECD48E); f.rect(-0.13, y + 0.275, 0.26, 0.045, c, trait=False); f.rect(-0.25, y + 0.25, 0.50, 0.035, 0xECD48E, rond=0.015)
    elif sorte == "haut":
        f.rect(-0.13, y + 0.27, 0.26, 0.30, 0x2A2638); f.rect(-0.13, y + 0.28, 0.26, 0.05, c, trait=False); f.rect(-0.21, y + 0.25, 0.42, 0.035, 0x2A2638, rond=0.015)
    elif sorte == "fleurs":
        f.ovale(0, y + 0.29, 0.30, 0.07, c)
        for k in range(5):
            f.ovale(-0.16 + 0.08 * k, y + 0.34 + 0.02 * (k % 2), 0.055, 0.05, (0xF6A0B8, 0xF6E08A, 0xFFFFFF)[k % 3])
    elif sorte == "beret":
        f.ovale(0.04, y + 0.31, 0.20, 0.075, c)
    elif sorte == "casquette":
        f.ovale(0, y + 0.29, 0.17, 0.085, c); f.rect(0.05, y + 0.245, 0.19, 0.03, c, -0.2, rond=0.012)
    elif sorte == "tricorne":
        f.poly([(-0.27, y + 0.26), (-0.12, y + 0.42), (0.12, y + 0.42), (0.27, y + 0.26), (0, y + 0.31)], 0x2E2A3E); f.ovale(0.15, y + 0.33, 0.045, 0.045, 0xFFFFFF, trait=False); f.ovale(0.15, y + 0.33, 0.030, 0.030, 0x3A6AC8, trait=False); f.ovale(0.15, y + 0.33, 0.015, 0.015, 0xD8303E, trait=False)
    elif sorte == "bonnet":
        f.poly([(-0.17, y + 0.22), (-0.10, y + 0.40), (0.08, y + 0.43), (0.22, y + 0.31), (0.17, y + 0.24)], 0xD8303E); f.ovale(-0.09, y + 0.29, 0.030, 0.030, 0xFFFFFF, trait=False); f.ovale(-0.09, y + 0.29, 0.016, 0.016, 0x3A6AC8, trait=False)
    elif sorte == "hennin":
        f.poly([(-0.15, y + 0.25), (-0.30, y + 0.86), (0.08, y + 0.35)], c); f.poly([(-0.30, y + 0.86), (-0.52, y + 0.30), (-0.42, y + 0.02), (-0.28, y + 0.45)], 0xFBF4FA, alpha=0.75)
    elif sorte == "chaperon":
        f.ovale(0, y + 0.29, 0.22, 0.10, c); f.poly([(0.10, y + 0.30), (0.30, y + 0.20), (0.26, y - 0.05), (0.18, y + 0.10)], c, -0.12)
    elif sorte == "capuche":
        p = skia.Path(); p.addOval(skia.Rect.MakeLTRB(-0.21, y - 0.02, 0.21, y + 0.40)); p.addOval(skia.Rect.MakeLTRB(-0.135, y + 0.01, 0.135, y + 0.29)); p.setFillType(skia.PathFillType.kEvenOdd); f.forme(p, c)
    elif sorte == "grelots":
        for s, k in ((-1, c), (1, 0xF2C94C)):
            f.poly([(0, y + 0.40), (s * 0.18, y + 0.24), (s * 0.40, y + 0.30), (s * 0.24, y + 0.46)], k); f.ovale(s * 0.41, y + 0.28, 0.035, 0.035, 0xF6D66A)
        f.rect(-0.17, y + 0.215, 0.34, 0.05, 0xF2C94C, rond=0.02)
    elif sorte == "couronne":
        f.poly([(-0.14, y + 0.27), (-0.16, y + 0.42), (-0.07, y + 0.34), (0, y + 0.46), (0.07, y + 0.34), (0.16, y + 0.42), (0.14, y + 0.27)], 0xF2C94C)
    elif sorte == "casque":
        f.ovale(0, y + 0.28, 0.19, 0.12, c); f.rect(-0.19, y + 0.225, 0.38, 0.04, c, -0.2, rond=0.02)


def personne(f, h, haut, bas, cheveux, peau=0, robe=False, coiffe="", c=0xC8324E, bras="le_long", regard=1, objet=None, assis=False, humeur="gaie", cape=None):
    """Quelqu'un, debout de face, qui regarde passer le tram. h : sa taille."""
    p = PEAUX[peau]
    y = h - 0.35
    e = y - 0.06                                     # les épaules
    hanche = 0.0 if assis else h * 0.47
    if coiffe in ("long", "hennin"):                  # les cheveux longs tombent dans le dos
        f.ovale(0, y + 0.10, 0.21, 0.29, cheveux)
    if cape:
        f.poly([(-0.20, e), (0.20, e), (0.36, hanche * 0.35), (-0.36, hanche * 0.35)], cape)
    if not assis:
        if robe:
            q = skia.Path(); q.moveTo(-0.15, hanche + 0.10); q.quadTo(-0.20, hanche * 0.6, -0.34, 0.03); q.quadTo(0, -0.03, 0.34, 0.03); q.quadTo(0.20, hanche * 0.6, 0.15, hanche + 0.10); q.close()
            f.forme(q, bas)
            for s in (-0.12, 0.06, 0.18):
                f.ligne([(s * 0.5, hanche * 0.75), (s, 0.08)], bas, 0.018, -0.22, cerne=False)
        else:
            for s in (-1, 1):
                f.ligne([(s * 0.075, hanche), (s * 0.095, 0.09)], bas, 0.125)
                f.ovale(s * 0.115 + 0.02 * regard, 0.045, 0.09, 0.05, 0x3A2A2A)
    q = skia.Path(); q.moveTo(-0.19, e - 0.03); q.quadTo(0, e + 0.08, 0.19, e - 0.03); q.lineTo(0.155, hanche + 0.02); q.lineTo(-0.155, hanche + 0.02); q.close()
    f.forme(q, haut)
    f.ligne([(0, e + 0.0), (0, hanche + 0.05)], haut, 0.014, -0.25, cerne=False)
    mains = {"le_long": ((-0.25, hanche + 0.02), (0.25, hanche + 0.02)), "salue": ((-0.25, hanche + 0.02), (0.42, e + 0.42)), "bravo": ((-0.38, e + 0.40), (0.38, e + 0.40)),
             "devant": ((-0.10, e - 0.26), (0.13, e - 0.24)), "tient": ((-0.24, hanche + 0.05), (0.33, e - 0.20))}[bras]
    for s, m in zip((-1, 1), mains):
        coude = ((s * 0.30 + m[0]) / 2 + s * 0.05, (e - 0.10 + m[1]) / 2 - (0.06 if m[1] < e else -0.02))
        f.ligne([(s * 0.18, e - 0.06), coude, m], haut, 0.095)
        f.ovale(*m, 0.050, 0.050, p)
    f.rect(-0.045, y - 0.06, 0.09, 0.12, p, trait=False)
    if objet:
        objet(mains)
    tete(f, y, p, cheveux, coiffe, regard, humeur)
    if coiffe and coiffe != "long":
        chapeau(f, y, coiffe, c)


def roue(f, x, y, r, c=0x2A2638, rayons=10, moyeu=0xC88A4A):
    p = skia.Path(); p.addCircle(x, y, r); p.addCircle(x, y, r * 0.84); p.setFillType(skia.PathFillType.kEvenOdd)
    for k in range(rayons):
        a = math.pi * k / rayons * 2
        f.ligne([(x, y), (x + r * 0.9 * math.cos(a), y + r * 0.9 * math.sin(a))], moyeu, 0.022, cerne=False)
    f.forme(p, c)
    f.ovale(x, y, r * 0.16, r * 0.16, moyeu)


def velo(f, c=0xC8324E, panier=False):
    roue(f, -0.52, 0.34, 0.33, rayons=14, moyeu=0xC8CCD8); roue(f, 0.52, 0.34, 0.33, rayons=14, moyeu=0xC8CCD8)
    for a in ([(-0.52, 0.34), (-0.18, 0.80), (0.34, 0.80), (0.0, 0.34), (-0.52, 0.34)], [(-0.18, 0.80), (0.0, 0.34)], [(0.52, 0.34), (0.36, 0.98), (0.24, 1.02)], [(-0.18, 0.80), (-0.22, 0.92)]):
        f.ligne(a, c, 0.040) if len(a) != 3 else f.ligne([a[0], a[1]], c, 0.040)
    f.rect(-0.34, 0.90, 0.24, 0.06, 0x3A2A2A, rond=0.03)
    if panier:
        f.rect(0.40, 0.82, 0.30, 0.24, 0xD8A860)


def cycliste(f, haut, bas, cheveux, coiffe="", c=0x3A5A8A, cadre=0x2F7A56, baguette=False):
    velo(f, cadre)
    f.ligne([(-0.20, 0.96), (0.10, 0.72), (0.02, 0.36)], bas, 0.13)
    f.ligne([(-0.20, 0.98), (-0.05, 1.42)], haut, 0.26)
    f.ligne([(-0.02, 1.38), (0.18, 1.10), (0.30, 1.04)], haut, 0.09)
    f.c.save(); f.c.translate(0.02, 0.0)
    tete(f, 1.50, PEAUX[0], cheveux, "")
    if coiffe:
        chapeau(f, 1.50, coiffe, c)
    f.c.restore()
    if baguette:
        f.ligne([(-0.62, 0.72), (-0.42, 1.30)], 0xE0A050, 0.07)


def reverbere(f, moderne=False, allume=True):
    c = 0x2E3A4A
    f.ligne([(0, 0), (0, 2.75)], c, 0.07)
    f.rect(-0.12, 0, 0.24, 0.32, c, rond=0.04)
    if moderne:
        f.ligne([(0, 2.70), (0.30, 2.85), (0.62, 2.80)], c, 0.06)
        f.ovale(0.62, 2.74, 0.16, 0.06, 0xFFF0C0)
        if allume: f.lueur(0.62, 2.68, 0.9, 0xFFE2A0, 0.5)
    else:
        f.poly([(-0.13, 2.72), (-0.19, 3.02), (0.19, 3.02), (0.13, 2.72)], 0xFFE6A0 if allume else 0xD8E2E8)
        f.poly([(-0.22, 3.02), (0, 3.16), (0.22, 3.02)], c)
        if allume: f.lueur(0, 2.86, 0.9, 0xFFC860, 0.6)


def arbre(f, feuilles, tronc=0x6A4A3A, haut=1.0):
    f.ligne([(0, 0), (0.04, 1.4), (0, 2.4)], tronc, 0.22)
    for k in range(9):
        a = k * 2.4
        f.ovale(0.62 * math.cos(a) * (0.4 + 0.6 * r_(k)), 2.65 * haut + 0.34 * math.sin(a), 0.48, 0.38, feuilles, 0.12 * (k % 3) - 0.1, trait=k < 6)


def autobus(f):
    """Celui par qui le malheur arriva."""
    f.rect(-4.2, 0.42, 8.4, 2.45, 0x2F6A5A, rond=0.45)
    f.rect(-4.2, 0.42, 8.4, 0.95, 0xF2E6C8, rond=0.25)
    for k in range(6):
        f.rect(-3.75 + 1.12 * k, 1.55, 0.95, 0.80, 0xBFD8E6, rond=0.10)
        if k % 2 == 0:
            f.c.save(); f.c.translate(-3.28 + 1.12 * k, 1.42); f.c.scale(0.95, 0.95); tete(f, 0.12, PEAUX[k % 3], (0x3A2A22, 0x8A5A34, 0xC8C8CE)[k // 2 % 3], ""); f.c.restore()
    f.rect(3.05, 1.45, 0.90, 0.98, 0xBFD8E6, rond=0.12)
    f.rect(2.0, 2.50, 1.5, 0.28, 0x1E1A2A)
    for x in (-2.7, 2.6):
        f.ovale(x, 0.42, 0.52, 0.52, 0x2A2638); f.ovale(x, 0.42, 0.24, 0.24, 0xC8CCD8)
    f.ovale(4.12, 0.82, 0.12, 0.16, 0xFFF2C0)
    for k in range(3):
        f.ovale(-4.6 - 0.35 * k, 0.45 + 0.10 * k, 0.16 + 0.08 * k, 0.14 + 0.06 * k, 0x9A94A2, 0.2, trait=False, alpha=0.6 - 0.15 * k)


def auto(f, c):
    p = skia.Path(); p.moveTo(-2.0, 0.45); p.quadTo(-2.05, 1.0, -1.4, 1.05); p.quadTo(-1.0, 1.58, -0.1, 1.55); p.quadTo(0.5, 1.52, 0.75, 1.08); p.lineTo(1.75, 0.98); p.quadTo(2.05, 0.85, 2.0, 0.42); p.close()
    f.forme(p, c)
    f.poly([(-1.05, 1.08), (-0.75, 1.42), (-0.22, 1.44), (-0.22, 1.08)], 0xBFD8E6); f.poly([(-0.10, 1.08), (-0.10, 1.44), (0.28, 1.38), (0.52, 1.08)], 0xBFD8E6)
    for x in (-1.30, 1.25):
        f.ovale(x, 0.52, 0.50, 0.36, c, 0.18); f.ovale(x, 0.34, 0.33, 0.33, 0x2A2638); f.ovale(x, 0.34, 0.15, 0.15, 0xD8CDB0)
    f.ovale(1.86, 0.88, 0.11, 0.12, 0xFFF2C0)


def buffalo(f):
    """Une grande voiture de 1896, pleine, qui salue."""
    f.rect(-4.5, 0.62, 9.0, 0.95, 0xC83A34, rond=0.08)
    f.rect(-4.5, 0.62, 9.0, 0.26, 0xF2E0B0, rond=0.05)
    r = random.Random(9)
    for k in range(9):
        f.c.save(); f.c.translate(-4.0 + 1.0 * k, 0.72)
        personne(f, 1.62, r.choice((0x3A5A8A, 0xF2E6D0, 0x7A3A5A, 0x2F6A4E)), 0x3A3440, r.choice((0x3A2A22, 0x8A5A34, 0xB8803A)), peau=k % 2, coiffe=("canotier", "fleurs", "haut")[k % 3], c=r.choice((0xC8324E, 0x3A6AC8, 0x9A4AA0)), bras="bravo" if k % 4 == 1 else ("salue" if k % 2 else "devant"), assis=True)
        f.c.restore()
    f.rect(-4.5, 0.62, 9.0, 0.88, 0xC83A34, rond=0.08)
    f.rect(-4.3, 0.92, 8.6, 0.42, 0xF2E0B0, rond=0.06)
    for k in range(10):
        f.ligne([(-4.4 + 0.978 * k, 1.5), (-4.4 + 0.978 * k, 2.92)], 0xF2C94C, 0.045)
    f.rect(-4.75, 2.88, 9.5, 0.20, 0xF2E0B0, rond=0.10)
    for x in (-2.8, -1.8, 1.8, 2.8):
        f.ovale(x, 0.40, 0.38, 0.38, 0x2A2638); f.ovale(x, 0.40, 0.16, 0.16, 0xC8CCD8)
    f.ovale(4.52, 1.1, 0.12, 0.15, 0xFFF2C0)


def cheval(f, c, crin=0x3A2A22):
    f.ovale(0, 1.15, 0.72, 0.36, c)
    for x in (-0.52, -0.34, 0.36, 0.54):
        f.ligne([(x, 1.0), (x + 0.03, 0.06)], c, 0.14, -0.05)
    f.ligne([(0.55, 1.28), (0.85, 1.75)], c, 0.32)
    f.ovale(1.05, 1.80, 0.27, 0.15, c)
    f.poly([(0.80, 1.90), (0.84, 2.10), (0.92, 1.92)], c)
    f.ovale(1.04, 1.85, 0.035, 0.045, ENCRE, trait=False)
    f.ligne([(0.42, 1.52), (0.58, 1.80), (0.78, 1.96)], crin, 0.13)
    f.ligne([(-0.68, 1.28), (-1.0, 1.1), (-0.95, 0.6)], crin, 0.13)


def carrosse(f, c):
    p = skia.Path(); p.moveTo(-1.1, 0.85); p.quadTo(-1.35, 1.6, -1.05, 2.25); p.lineTo(1.05, 2.25); p.quadTo(1.35, 1.6, 1.1, 0.85); p.quadTo(0, 0.45, -1.1, 0.85)
    f.forme(p, c)
    f.rect(-0.75, 1.40, 0.62, 0.62, 0xBFD8E6, rond=0.10); f.rect(0.13, 1.40, 0.62, 0.62, 0xBFD8E6, rond=0.10)
    f.ligne([(-1.15, 2.28), (0, 2.42), (1.15, 2.28)], 0xF2C94C, 0.08)
    roue(f, -1.1, 0.55, 0.54); roue(f, 1.15, 0.44, 0.43)


def charrette(f):
    f.rect(-1.0, 0.75, 2.0, 0.42, 0x9A6A40)
    for k in range(7):
        f.ovale(-0.8 + 0.27 * k, 1.24 + 0.05 * (k % 2), 0.19, 0.16, (0xE09A3A, 0x7AA04A, 0xC8504A)[k % 3])
    roue(f, 0, 0.52, 0.51)
    f.ligne([(1.0, 0.85), (1.9, 0.95)], 0x9A6A40, 0.07)


def tonneau(f):
    p = skia.Path(); p.moveTo(-0.28, 0); p.quadTo(-0.40, 0.45, -0.28, 0.9); p.lineTo(0.28, 0.9); p.quadTo(0.40, 0.45, 0.28, 0); p.close()
    f.forme(p, 0x9A6236)
    for y in (0.2, 0.68):
        f.rect(-0.345, y, 0.69, 0.06, 0x4A4654, trait=False)


def etal(f, c, r):
    for x in (-1.0, 1.0):
        f.ligne([(x, 0), (x, 2.3)], 0x7A4E30, 0.08)
    f.rect(-1.1, 0.70, 2.2, 0.16, 0x9A6A40)
    for k in range(8):
        f.ovale(-0.88 + 0.25 * k, 0.97, 0.13, 0.12, r.choice((0xD8503A, 0xE8B03A, 0x7AA04A, 0xB8803A)))
    for k in range(6):
        a = -1.25 + 2.5 * k / 6
        f.poly([(a * 0.86, 2.45), ((a + 0.417) * 0.86, 2.45), (a + 0.417, 1.98), (a, 1.98)], c if k % 2 else 0xF6EEDC)


def drapeau(f, trois, haut=2.9):
    f.ligne([(0, 0), (0, haut)], 0x8A5A34, 0.05)
    for k, c in enumerate(trois):
        f.poly([(0.03 + 0.24 * k, haut), (0.27 + 0.24 * k, haut + 0.04 * (-1) ** k), (0.27 + 0.24 * k, haut - 0.55 + 0.04 * (-1) ** k), (0.03 + 0.24 * k, haut - 0.55)], c)


def pave(f, c, ligne=0.35):
    """La chaussée, d'un bout à l'autre."""
    f.c.save(); f.c.resetMatrix()
    y = f.haut - int((0.12 - f.bas) * f.m)
    f.c.drawRect(skia.Rect.MakeLTRB(0, y, LARGE, f.haut), skia.Paint(Color=teinte(c)))
    f.c.drawRect(skia.Rect.MakeLTRB(0, y, LARGE, y + 4), skia.Paint(Color=teinte(c, 0.3)))
    r = random.Random(3)
    for k in range(3):
        for q in range(LARGE // 32):
            if r.random() < 0.7:
                f.c.drawRoundRect(skia.Rect.MakeXYWH(q * 32 + 16 * (k % 2) + 2, y + 10 + 20 * k, 27, 15), 5, 5, skia.Paint(AntiAlias=True, Color=teinte(c, 0.05 + 0.10 * r.random())))
    f.c.restore()


def rue(rang):
    f = Frise(PRES)
    r = random.Random(40 + rang)
    w = f.tour                                    # 49,95 m
    pave(f, (0x5A5A78, 0x7E7A7E, 0xB8A488, 0x8E7A6E, 0x6E6A72, 0x6A5268)[rang])
    P = lambda x, **o: f.placer(x, lambda: personne(f, **o), 0.10)
    if rang == 0:
        for x in (4, 20.5, 37):
            f.placer(x, lambda: reverbere(f, True), 0.10)
        for x in (12, 28.5, 45):
            f.placer(x, lambda: arbre(f, 0x3F7A6A), 0.10)
        tel = lambda m: (f.rect(m[1][0] - 0.10, m[1][1], 0.09, 0.15, 0x16161E, rond=0.02), f.lueur(m[1][0] - 0.06, m[1][1] + 0.08, 0.3, 0x9AD8FF, 0.7))
        P(1.6, h=1.68, haut=0xE8663C, bas=0x2D3550, cheveux=0x2A1E1A, coiffe="long", bras="devant", objet=tel, peau=2)
        P(6.4, h=1.80, haut=0x3A6AC8, bas=0x3A3440, cheveux=0x8A5A34, bras="salue", humeur="surprise")
        P(7.2, h=1.62, haut=0xF2C94C, bas=0x2F6F8F, cheveux=0xC8506A, coiffe="long", robe=True)
        f.placer(9.8, lambda: velo(f, 0xF2742A, True), 0.10)
        f.placer(15.3, lambda: cycliste(f, 0x7A3A8A, 0x2D3550, 0x3A2A22, "casque", 0x3CB0C8, 0xF2C94C), 0.10)
        for x, c in ((23.4, 0xC8324E), (25.6, 0x2F7A56)):       # la terrasse
            f.placer(x, lambda c=c: (f.ligne([(0, 0), (0, 0.72)], 0x2E3A4A, 0.05), f.rect(-0.42, 0.70, 0.84, 0.06, c, rond=0.03), f.rect(-0.22, 0.76, 0.09, 0.15, 0xFFF4DC), f.rect(0.12, 0.76, 0.07, 0.20, 0xF2C94C)), 0.10)
        P(22.6, h=1.66, haut=0xF6F0E6, bas=0x4A3A5A, cheveux=0xD8D8DE, bras="devant")
        P(26.5, h=1.76, haut=0x2F6A4E, bas=0x2A2A30, cheveux=0x1E1A22, peau=3, bras="salue")
        P(32.0, h=1.72, haut=0x9A4AA0, bas=0x2D3550, cheveux=0xF0C860, coiffe="casquette", c=0x2A2638, bras="devant", objet=tel)
        P(34.2, h=1.12, haut=0x46D2DE, bas=0xC8324E, cheveux=0x3A2A22, bras="bravo", humeur="surprise")
        P(40.6, h=1.78, haut=0x5A6A8A, bas=0x3A3440, cheveux=0x6A4A3A, bras="tient")
        f.placer(47.4, lambda: cycliste(f, 0xE8F0F6, 0x3A3440, 0x8A3A2A, "casque", 0xC8324E, 0x3A6AC8), 0.10)
    elif rang == 1:
        for x in (2.5, 19, 35.5):
            f.placer(x, lambda: reverbere(f, False, False), 0.10)
        f.placer(9.6, lambda: autobus(f), 0.10)
        f.placer(26.5, lambda: auto(f, 0x2A2A38), 0.10)
        f.placer(43.8, lambda: auto(f, 0x6A7A6A), 0.10, miroir=True)
        f.placer(16.6, lambda: cycliste(f, 0x5A6A8A, 0x4A4440, 0x3A2A22, "beret", 0x2A2638, 0x2A2638, True), 0.10)
        f.placer(39.3, lambda: cycliste(f, 0xB85A4A, 0x4A5A6A, 0x8A5A34, "", 0, 0x7A2A2A), 0.10)
        P(20.7, h=1.74, haut=0x7A6A5A, bas=0x4A4440, cheveux=0x4A3A30, coiffe="beret", c=0x2A2638, bras="le_long")
        P(21.7, h=1.62, haut=0x8A3B5A, bas=0x8A3B5A, cheveux=0x6A3A22, robe=True, coiffe="long", bras="salue")
        P(30.6, h=1.70, haut=0x3A4A6A, bas=0x3A4A6A, cheveux=0x2A2026, coiffe="casquette", c=0x3A4A6A, bras="devant")
        P(32.4, h=1.10, haut=0xC8A03A, bas=0x6A5A4A, cheveux=0xB8803A, bras="bravo")
        def couronne(m):                          # une dame et ses fleurs, pour la dernière voiture
            for q in range(14):
                a = math.tau * q / 14
                f.ovale(0.02 + 0.20 * math.cos(a), 0.98 + 0.20 * math.sin(a), 0.065, 0.065, 0x3F8250 if q % 3 else 0xF6E0EA)
        P(34.0, h=1.64, haut=0x2A2A3A, bas=0x2A2A3A, cheveux=0xB8B8C0, robe=True, bras="devant", objet=couronne)
        P(48.0, h=1.78, haut=0x8A7A5A, bas=0x4A4A5A, cheveux=0x2A2026, bras="salue")
    elif rang == 2:
        for x in (1.5, 15.2, 34, 47):
            f.placer(x, lambda: reverbere(f, False, False), 0.10)
        f.placer(8.4, lambda: buffalo(f), 0.10)
        for k, x in enumerate((16.4, 17.5, 18.4, 19.6, 20.6, 31.0, 32.0, 33.0, 35.4, 36.4)):
            femme = k % 2 == 1
            P(x, h=1.62 + 0.14 * r.random(), haut=r.choice((0xF2E6D0, 0x3A5A8A, 0xC8506A, 0x7AA08A, 0xE8B84A)), bas=r.choice((0x3A3A4A, 0x7A5A4A) if not femme else (0xC8506A, 0x6A8AB8, 0xE8D8B8)),
              cheveux=r.choice((0x3A2A22, 0x8A5A34, 0xC88A3A)), robe=femme, coiffe="fleurs" if femme else r.choice(("canotier", "haut")), c=r.choice((0xC8324E, 0x3A6AC8, 0x7AA04A)), bras=r.choice(("bravo", "salue", "salue", "devant")))
        f.placer(26.0, lambda: (cheval(f, 0xA86A3E), f.c.translate(-3.0, 0), carrosse(f, 0x2F4A6A)), 0.10)
        for x in (38.6, 44.5):
            f.placer(x, lambda: drapeau(f, (0x2A50B0, 0xF6F2EA, 0xD8303E)), 0.10)
        P(40.2, h=1.08, haut=0x4A6AA0, bas=0xF2E6D0, cheveux=0xC88A3A, coiffe="canotier", bras="bravo", humeur="surprise")
        f.placer(42.4, lambda: cycliste(f, 0xE8D8B8, 0x5A4A3A, 0x3A2A22, "canotier", 0x3A6AC8, 0x2A2638), 0.10)
    elif rang == 3:
        f.placer(6.0, lambda: (cheval(f, 0xE6DCCB, 0x9A8A7A), f.c.translate(-3.0, 0), carrosse(f, 0x7A2A4A)), 0.10)
        for x in (12.6, 13.4, 29.0):
            f.placer(x, lambda: tonneau(f), 0.10)
        for x in (15.0, 24.5, 38.5):
            f.placer(x, lambda: drapeau(f, (0x2A50B0, 0xF6F2EA, 0xD8303E)), 0.10)
        pancarte = lambda m: (f.ligne([(m[1][0], m[1][1] - 0.5), (m[1][0], m[1][1] + 0.7)], 0x8A5A34, 0.05), f.rect(m[1][0] - 0.42, m[1][1] + 0.35, 0.84, 0.46, 0xF6EEDC), *[f.ligne([(m[1][0] - 0.30, m[1][1] + 0.68 - 0.12 * k), (m[1][0] + 0.30 - 0.12 * k, m[1][1] + 0.68 - 0.12 * k)], ENCRE, 0.03, cerne=False) for k in range(3)])
        for k, x in enumerate((10.4, 16.4, 17.3, 18.4, 19.5, 20.8, 22.0, 31.0, 32.2, 33.4, 41.2, 42.2, 43.5)):
            femme = k % 3 == 1
            P(x, h=1.58 + 0.16 * r.random(), haut=r.choice((0x3A5A8A, 0x8A4A3A, 0xE8DCC4, 0x5A6A4A)), bas=r.choice((0xE8D8B8, 0x7A5A6A, 0x5A5A6A)), cheveux=r.choice((0x3A2A22, 0x8A5A34, 0xD8D4CC)), robe=femme,
              coiffe=r.choice(("bonnet", "tricorne", "bonnet")), bras=r.choice(("bravo", "salue", "tient")), humeur=r.choice(("gaie", "surprise")), objet=pancarte if k in (3, 8) else None)
        f.placer(36.0, lambda: charrette(f), 0.10)
        f.placer(47.0, lambda: etal(f, 0x3A6AC8, random.Random(5)), 0.10)
    elif rang == 4:
        f.placer(5.2, lambda: (cheval(f, 0x7A5236), f.c.translate(-3.0, 0), charrette(f)), 0.10)
        for k, x in enumerate((10.0, 25.0, 40.0)):
            f.placer(x, lambda k=k: etal(f, (0x8A3A5A, 0x2F6A5A, 0xB87A2A)[k], random.Random(k)), 0.10)
        for k, x in enumerate((12.4, 13.6, 17.0, 18.2, 21.8, 27.6, 29.0, 33.0, 34.4, 42.6, 45.0, 46.2)):
            femme = k % 3 == 0
            moine = k % 5 == 2
            P(x, h=1.56 + 0.16 * r.random(), haut=0x6A4A34 if moine else r.choice((0x5A7A6A, 0x8A3A4A, 0x4A5A8A, 0xB08A4A)), bas=0x6A4A34 if moine else r.choice((0x8A3A4A, 0x4A5A8A, 0x7A6A8A)), cheveux=r.choice((0x3A2A22, 0x8A5A34)), robe=femme or moine,
              coiffe="capuche" if moine else ("hennin" if femme else "chaperon"), c=0x5A3E2C if moine else r.choice((0xC8506A, 0x3A6AC8, 0x7AA04A)), bras=r.choice(("le_long", "devant", "salue")), humeur=r.choice(("gaie", "surprise")))
        for x in (15.4, 37.2):
            f.placer(x, lambda: tonneau(f), 0.10)
        for k, x in enumerate((20.0, 31.0, 36.0)):          # trois oies que personne n'arrête
            f.placer(x, lambda: (f.ovale(0, 0.32, 0.24, 0.16, 0xF8F4EA), f.ligne([(0.18, 0.40), (0.28, 0.58), (0.26, 0.72)], 0xF8F4EA, 0.08), f.ovale(0.29, 0.75, 0.08, 0.065, 0xF8F4EA), f.poly([(0.35, 0.76), (0.47, 0.73), (0.35, 0.71)], 0xF2942A), f.ligne([(0, 0.18), (0, 0.02)], 0xF2942A, 0.03)), 0.10)
    else:
        banquet(f, r, w)
    return f.image()


def banquet(f, r, w):
    """1456 : la table du château, dehors, un soir d'été ; et Gaspard, sa cruche à la main, à côté d'un trône vide."""
    for k in range(10):                                   # les lanternes, sur leur fil
        x = w * (k + 0.5) / 10
        f.placer(x, lambda k=k: (f.ligne([(-2.5, 3.0), (0, 2.72), (2.5, 3.0)], 0x3A2A3A, 0.03, cerne=False), f.lueur(0, 2.55, 0.95, 0xFFB850, 0.75),
                                 f.ovale(0, 2.55, 0.17, 0.20, (0xFFD26A, 0xFF9A5A, 0xFFE8A0)[k % 3])))
    for x in (6.0, 31.0):
        f.placer(x, lambda: drapeau(f, (0x2A50B0, 0xF2C94C, 0x2A50B0), 2.7), 0.10)
    for debut in (8.0, 33.0):
        for k in range(8):
            x = debut + 1.15 * k
            femme = k % 2 == 0
            objet = (lambda m: f.poly([(m[1][0] - 0.05, m[1][1]), (m[1][0] - 0.08, m[1][1] + 0.14), (m[1][0] + 0.08, m[1][1] + 0.14), (m[1][0] + 0.05, m[1][1])], 0xF2C94C)) if k % 3 != 1 else None
            f.placer(x, lambda k=k, femme=femme, objet=objet: personne(f, 1.62, (0x8A2A4A, 0x2A4A9A, 0x2F6A4E, 0xC88A2A)[k % 4], 0x3A2A4A, (0x3A2A22, 0x9A5A2A, 0xC89A4A)[k % 3], peau=k % 2, coiffe="hennin" if femme else ("chaperon", "couronne")[k == 3],
                                                                      c=(0xE8608A, 0x3A78C8, 0xF2C94C)[k % 3], bras=("salue", "tient", "devant", "bravo")[k % 4], objet=objet if k % 4 != 3 else None), 0.10)
        def table():
            f.poly([(-0.7, 0.82), (8.9, 0.82), (9.05, 0.02), (-0.85, 0.02)], 0xF8F0E0)
            for q in range(12):
                x = -0.4 + 0.8 * q
                f.ligne([(x, 0.72), (x + 0.02, 0.10)], 0xF8F0E0, 0.03, -0.12, cerne=False)
                f.poly([(x + 0.40, 0.34), (x + 0.33, 0.46), (x + 0.40, 0.60), (x + 0.47, 0.46)], 0x3A6AC8, trait=False)
            for q in range(9):
                x = -0.2 + 1.08 * q
                if q % 3 == 0:                            # un chandelier
                    f.ligne([(x, 0.84), (x, 1.10)], 0xF2C94C, 0.04); f.rect(x - 0.025, 1.10, 0.05, 0.12, 0xFFF8E8); f.lueur(x, 1.28, 0.55, 0xFFC860, 0.8); f.ovale(x, 1.27, 0.025, 0.05, 0xFFF0B0, trait=False)
                elif q % 3 == 1:                          # un rôti
                    f.ovale(x, 0.88, 0.32, 0.05, 0xD8D8E2); f.ovale(x, 0.99, 0.21, 0.13, 0xB8683A)
                else:                                      # des fruits
                    for a in range(5):
                        f.ovale(x - 0.14 + 0.07 * a, 0.90 + 0.05 * (a % 2), 0.06, 0.06, (0xD8303E, 0x7AA04A, 0xE8A03A)[a % 3])
        f.placer(debut, table, 0.10)
    # Le trône, vide, sous son dais ; Gaspard à côté.
    def trone():
        f.rect(-0.62, 0, 1.24, 2.55, 0x7A1E34, rond=0.10); f.rect(-0.48, 0.55, 0.96, 1.55, 0xA82A44, rond=0.10)
        f.rect(-0.70, 0.40, 1.40, 0.24, 0xF2C94C, rond=0.05); f.rect(-0.70, 0, 0.16, 1.0, 0xF2C94C); f.rect(0.54, 0, 0.16, 1.0, 0xF2C94C)
        f.poly([(-0.72, 2.50), (-0.50, 2.86), (-0.25, 2.62), (0, 2.98), (0.25, 2.62), (0.50, 2.86), (0.72, 2.50)], 0xF2C94C)
        f.poly([(0, 1.20), (-0.16, 1.48), (0, 1.86), (0.16, 1.48)], 0xF2C94C)

    def cruche(m):
        x, y = m[1]
        f.ovale(x + 0.02, y + 0.02, 0.15, 0.17, 0x4A8A5A); f.rect(x - 0.05, y + 0.15, 0.14, 0.13, 0x4A8A5A); f.ligne([(x + 0.10, y + 0.22), (x + 0.26, y + 0.12), (x + 0.14, y - 0.04)], 0x4A8A5A, 0.04)
        f.rect(x - 0.07, y - 0.06, 0.16, 0.13, 0xF6EEDC); f.ovale(x + 0.01, y, 0.035, 0.035, 0x3A1E5A, trait=False)
    for x in (22.0, 47.0):
        f.placer(x, trone, 0.10)
        f.placer(x + 1.75, lambda: personne(f, 1.66, 0xC8324E, 0x2F6A4E, 0x9A5A2A, coiffe="grelots", c=0x3A9A6A, bras="tient", objet=cruche, humeur="surprise", cape=0xF2C94C), 0.10)
    # Deux musiciens entre les tables.
    luth = lambda m: (f.ovale(-0.02, 1.02, 0.20, 0.25, 0xC88A4A), f.ligne([(0.08, 1.15), (0.42, 1.48)], 0x7A4E30, 0.05), f.ovale(-0.02, 1.02, 0.06, 0.06, 0x3A2418))
    flute = lambda m: f.ligne([(0.0, 1.38), (0.40, 1.24)], 0xE8D8A8, 0.04)
    for x in (18.6, 43.6):
        f.placer(x, lambda: personne(f, 1.70, 0x4A3A8A, 0xC88A2A, 0x3A2A22, coiffe="chaperon", c=0xC8324E, bras="devant", objet=luth), 0.10)
        f.placer(x + 1.3, lambda: personne(f, 1.60, 0x2F7A6A, 0x8A2A4A, 0xB8803A, coiffe="hennin", c=0x3A6AC8, robe=True, bras="devant", objet=flute), 0.10)


if __name__ == "__main__":
    for nom, faire, reglage in (("siecles_loin", facades, LOIN), ("siecles_pres", rue, PRES)):
        tout = Image.new("RGBA", (LARGE, 6 * reglage["haut"]))
        for k in range(6):
            tout.paste(faire(k), (0, k * reglage["haut"]))
        a = np.asarray(tout).copy()
        vide = a[..., 3] == 0                      # sous le vide, une couleur de nuit : pas de liseré clair au bord des formes
        a[vide, :3] = (0x1E, 0x17, 0x30)
        Image.fromarray(a).save("%s/%s.webp" % (sys.argv[1], nom), quality=88, method=5, exact=True)
        print(nom, tout.size)
