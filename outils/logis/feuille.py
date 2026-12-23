"""La feuille de papier des dessins des logis : la plume des drôleries, comptée en centimètres, avec de l'écriture dessus.

Tout se dessine à l'encre (skia), y vers le bas. `Feuille.mot` écrit dans une police du dossier donné, `papier` salit un fond.
"""
import math
import os
import random
import sys

import skia

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "interface"))
from droleries import ACIER, AZUR, BRUN, CHAIR, CREME, ENCRE, GRIS, NOIR, OCRE, OR, ROSE, ROUGE, VERT, Plume, cercle, couleur, polygone, spirale, trace  # noqa: E402,F401

CRAIE, PARCHEMIN, SANGUINE, VIOLET, SAPIN = 0xF4F1E4, 0xECDCB4, 0xB4452E, 0x6B4A8E, 0x4A7A52
polices = {}
DOSSIER = ["."]


def police(nom, taille):
    if nom not in polices:
        polices[nom] = skia.Typeface.MakeFromFile(os.path.join(DOSSIER[0], nom + ".ttf"))
    f = skia.Font(polices[nom], taille)
    f.setSubpixel(True)
    f.setHinting(skia.FontHinting.kNone)
    f.setLinearMetrics(True)
    f.setEdging(skia.Font.Edging.kAntiAlias)
    return f


class Feuille(Plume):
    def __init__(self, c, l, h, trait=0.32):
        super().__init__(c, trait)
        self.l, self.h = l, h

    def encre(self, p, t=1.0, c=ENCRE, a=255, tremble=0.0, pointille=None):
        """Comme à la plume, avec un tremblement compté en centimètres : la craie sur l'ardoise."""
        if not tremble:
            return super().encre(p, t, c, a, 0.0, pointille)
        if isinstance(p, str):
            p = trace(p)
        q = skia.Paint(AntiAlias=True, Color=couleur(c, a), Style=skia.Paint.kStroke_Style, StrokeWidth=self.trait * t,
                       StrokeCap=skia.Paint.kRound_Cap, StrokeJoin=skia.Paint.kRound_Join)
        q.setPathEffect(skia.DiscretePathEffect.Make(1.6, tremble * 0.34, 7))
        self.c.drawPath(p, q)
        return p

    def rect(self, x, y, l, h, c, a=255, rond=0.0):
        p = skia.Path()
        p.addRoundRect(skia.Rect.MakeXYWH(x, y, l, h), rond, rond)
        return self.lavis(p, c, a)

    def cadre(self, x, y, l, h, c=ENCRE, t=1.0, rond=0.0, tremble=0.0):
        p = skia.Path()
        p.addRoundRect(skia.Rect.MakeXYWH(x, y, l, h), rond, rond)
        return self.encre(p, t, c, tremble=tremble)

    def largeur(self, texte, nom, taille):
        return police(nom, taille).measureText(texte)

    def mot(self, texte, x, y, taille, nom="main", c=ENCRE, centre=0.5, angle=0.0, serre=None, a=255, barre=None, espace=0.0):
        """Une ligne d'écriture, posée sur `y`. `serre` : largeur à ne pas dépasser ; `barre` : la couleur de la rature ;
        `espace` : de l'air entre les lettres, en part de la taille."""
        f = police(nom, taille)
        l = f.measureText(texte) + espace * taille * max(len(texte) - 1, 0)
        k = min(1.0, serre / l) if serre else 1.0
        self.c.save()
        self.c.translate(x, y)
        self.c.rotate(angle)
        self.c.scale(k, 1.0)
        q = skia.Paint(AntiAlias=True, Color=couleur(c, a))
        d = -l * centre
        if espace:
            for lettre in texte:
                self.c.drawString(lettre, d, 0, f, q)
                d += f.measureText(lettre) + espace * taille
        else:
            self.c.drawString(texte, d, 0, f, q)
        if barre is not None:
            d = -l * centre
            r = random.Random(texte)
            p = skia.Path()
            p.moveTo(d - taille * 0.2, -taille * 0.18)
            for n in range(1, 5):
                p.lineTo(d + l * n / 4 + taille * 0.05, -taille * (0.26 + 0.14 * (r.random() - 0.5)))
            self.encre(p, taille * 0.09 / self.trait, barre)
        self.c.restore()
        return l * k

    def lignes(self, textes, x, y, taille, inter=1.35, **k):
        for n, t in enumerate(textes):
            if t:
                self.mot(t, x, y + n * taille * inter, taille, **k)
        return y + len(textes) * taille * inter

    def papier(self, c=PARCHEMIN, graine=1, taches=5, bord=0.10, plis=()):
        """Le fond : un aplat, des bords brunis, des auréoles, et les plis."""
        l, h = self.l, self.h
        self.rect(0, 0, l, h, c)
        m = max(l, h)
        for k in range(6):                       # les bords, de plus en plus bruns
            e = m * bord * (1 - k / 6.0)
            q = skia.Paint(AntiAlias=True, Color=couleur(0x8A5A2C, 14), Style=skia.Paint.kStroke_Style, StrokeWidth=e * 2)
            self.c.drawRect(skia.Rect.MakeWH(l, h), q)
        r = random.Random(graine)
        for _ in range(taches):
            x, y, t = r.random() * l, r.random() * h, m * (0.02 + 0.05 * r.random())
            self.lavis(cercle(x, y, t, t * (0.7 + 0.3 * r.random()), r.random() * 90), 0x9A6A34, 16)
            self.encre(cercle(x, y, t * 0.98, t * 0.78, r.random() * 90), 0.5, 0x9A6A34, 26)
        for sens, ou in plis:
            a, b = ((ou, 0), (ou, h)) if sens == "v" else ((0, ou), (l, ou))
            self.encre(polygone([a, b], False), 1.6, 0x6A4A2C, 30)
            self.encre(polygone([(a[0] + self.trait, a[1] + self.trait), (b[0] + self.trait, b[1] + self.trait)], False), 1.0, 0xFFFFFF, 60)

    def scotch(self, x, y, l, h, angle, c=0xF2E6B8, a=190):
        self.c.save()
        self.c.translate(x, y)
        self.c.rotate(angle)
        self.rect(-l / 2, -h / 2, l, h, c, a)
        self.c.restore()

    def punaise(self, x, y, r, c=ROUGE):
        self.lavis(cercle(x + r * 0.35, y + r * 0.45, r), NOIR, 60)
        self.forme(cercle(x, y, r), c, 0.5)
        self.lavis(cercle(x - r * 0.3, y - r * 0.3, r * 0.3), 0xFFFFFF, 170)

    def ici(self, x, y, k=1.0, angle=0.0, miroir=False):
        """`with f.ici(…):` : dessiner autour d'un point, à une autre échelle."""
        return _Ici(self, x, y, k, angle, miroir)


class _Ici:
    def __init__(self, f, x, y, k, angle, miroir):
        self.f, self.v = f, (x, y, k, angle, miroir)

    def __enter__(self):
        x, y, k, angle, miroir = self.v
        self.f.c.save()
        self.f.c.translate(x, y)
        self.f.c.rotate(angle)
        self.f.c.scale(-k if miroir else k, k)
        self.trait = self.f.trait
        self.f.trait = self.trait / k
        return self.f

    def __exit__(self, *_):
        self.f.trait = self.trait
        self.f.c.restore()
        return False


def pattes(f, x, y, angle, pas, n, c=ENCRE, a=130, k=1.0):
    """Une piste de pigeon : il est passé, il n'a pas essuyé ses pieds."""
    ux, uy = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    for i in range(n):
        s = 1 if i % 2 else -1
        with f.ici(x + ux * pas * i - uy * s * 0.35 * k, y + uy * pas * i + ux * s * 0.35 * k, k, angle):
            for d in (-34, 0, 34):
                e = math.radians(d)
                f.encre(polygone([(0, 0), (0.95 * math.cos(e), 0.95 * math.sin(e))], False), 0.55 * k, c, a)
            f.encre(polygone([(0, 0), (-0.4, 0)], False), 0.55 * k, c, a)


def pigeon(f, corps=0xA9B2BC, cou=0x5E8A7A, casquette=False):
    """Un pigeon de profil, tourné vers la droite, posé en (0, 0), haut de dix centimètres."""
    f.forme("M-9 -3.2 C-6 -7 -2 -7.6 1.2 -7.4 C1.6 -9.4 3.4 -10.6 5 -9.6 C6.4 -8.8 6.2 -7.2 5.6 -5.8 C5 -2.6 2 -1 -1.6 -1.1 C-4 -1.2 -5 -2 -9 -3.2 Z", corps, 0.9)
    f.lavis("M1.6 -7.2 C2.6 -5.6 4.4 -5.2 5.6 -5.9 C6 -7 6.2 -7.8 5.9 -8.6 C4.4 -7.6 2.6 -7.4 1.6 -7.2 Z", cou, 190)
    f.encre("M-6.6 -3.6 C-4 -5.8 -1.6 -5.6 0.8 -4.6 C-0.6 -2.8 -3.6 -2.6 -6.6 -3.6 Z", 0.7)
    f.encre("M-1.2 -1.1 L-1.2 0 M1 -1.4 L1 0 M-2 0 L-0.4 0 M0.2 0 L1.8 0", 0.8, 0xC8605A)
    f.forme("M6.1 -8.6 L7.8 -8.1 L6.2 -7.6 Z", 0xD9A25C, 0.6)
    f.forme(cercle(4.7, -8.6, 0.62), 0xF2A03C, 0.5)
    f.point(4.8, -8.6, 0.26, NOIR)
    if casquette:
        f.forme("M2.9 -9.5 C3.2 -11.6 6 -11.8 6.5 -9.8 L8 -9.4 L6.4 -9.2 Z", AZUR, 0.7)
