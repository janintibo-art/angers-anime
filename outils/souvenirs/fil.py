"""L'atelier de broderie : du lin, des fils de laine et deux points. Le point couché remplit les formes (de longs fils serrés, tenus
en travers par d'autres), le point de tige les cerne. broder.py s'en sert pour les vrais souvenirs du roi.

Tout se dessine deux fois : une image des couleurs, et une image qui dit dans quel sens courent les fils. À la fin, `tisser` compte
les fils un à un et leur donne leur relief.
Dépendances : pip install skia-python numpy scipy pillow
"""
import contextlib
import math
import os
import re

import numpy as np
import skia
from PIL import Image
from scipy import ndimage

L, H, E = 1024, 384, 2                 # la bande, et combien de fois plus grand on la brode
ROUGE, BRIQUE, OCRE, OR = 0xB4493A, 0x8E3B33, 0xCB9440, 0xE0B24A
BLEU, NUIT, CIEL = 0x3F6E95, 0x24364F, 0x8FB3C4
VERT, SAPIN, OLIVE = 0x71905A, 0x3D6150, 0xA0A257
CREME, CHAIR, ROSE = 0xF7EDD6, 0xF0CFA6, 0xD98F7D
BRUN, TERRE, GRIS, ACIER, NOIR = 0x7C5437, 0x553A2B, 0xA7A79F, 0xB9C3C9, 0x2B2730
COUCHE, SATIN, MAILLE = 1, 2, 3


def couleur(c, a=255):
    return skia.Color(c >> 16 & 255, c >> 8 & 255, c & 255, a)


def trace(d):
    """Un tracé écrit comme en SVG, en coordonnées absolues : M, L, C, Q, Z."""
    if not isinstance(d, str):
        return skia.Path(d)
    p = skia.Path()
    lettre, k = "", 0
    mots = re.findall(r"[MLCQZ]|-?\d+(?:\.\d+)?(?:e-?\d+)?", d)
    while k < len(mots):
        if mots[k].isalpha():
            lettre = mots[k]
            k += 1
            if lettre == "Z":
                p.close()
                continue
        n = {"M": 2, "L": 2, "C": 6, "Q": 4}[lettre]
        v = [float(x) for x in mots[k:k + n]]
        k += n
        {"M": p.moveTo, "L": p.lineTo, "C": p.cubicTo, "Q": p.quadTo}[lettre](*v)
        if lettre == "M":
            lettre = "L"
    return p


def rond(x, y, rx, ry=None, angle=0.0):
    ry = rx if ry is None else ry
    p = skia.Path()
    p.addOval(skia.Rect.MakeLTRB(-rx, -ry, rx, ry))
    m = skia.Matrix.Translate(x, y)
    m.preRotate(angle)
    p.transform(m)
    return p


def ligne(*pts):
    p = skia.Path()
    p.addPoly([skia.Point(*q) for q in pts], False)
    return p


def poly(*pts):
    p = skia.Path()
    p.addPoly([skia.Point(*q) for q in pts], True)
    return p


def ruban(p, large):
    """Le contour d'un trait épais : une manche, une jambe, une branche."""
    q = skia.Paint(Style=skia.Paint.kStroke_Style, StrokeWidth=large, StrokeCap=skia.Paint.kRound_Cap, StrokeJoin=skia.Paint.kRound_Join)
    r = skia.Path()
    q.getFillPath(trace(p), r)
    return skia.Simplify(r) or r


class Brodeuse:
    def __init__(self, police, graine=1):
        self.police = police
        self.hasard = np.random.default_rng(graine)
        self.s = [skia.Surface(L * E, H * E) for _ in range(2)]
        self.c = [s.getCanvas() for s in self.s]
        for c in self.c:
            c.clear(0)
            c.scale(E, E)
        self.m = skia.Matrix()
        self.a, self.sens = 0.0, 1
        self.n = 0

    @contextlib.contextmanager
    def place(self, x, y, e=1.0, sens=1, angle=0.0):
        """Ce qui se brode dedans est posé en (x, y), à l'échelle `e`, retourné si `sens` vaut -1."""
        avant = (self.m, self.a, self.sens)
        m = skia.Matrix.Translate(x, y)
        m.preRotate(angle)
        m.preScale(e * sens, e)
        self.m = skia.Matrix.Concat(self.m, m)
        self.a += angle * self.sens
        self.sens *= sens
        yield self
        self.m, self.a, self.sens = avant

    def _pose(self, p):
        p = trace(p)
        p.transform(self.m)
        return p

    def aplat(self, p, c, fil=90.0, point=COUCHE):
        """Une forme remplie, sans contour. `fil` : l'angle des fils (0 couché, 90 debout)."""
        p = self._pose(p)
        a = (self.a + (fil if self.sens > 0 else 180.0 - fil)) % 180.0
        self.n = (self.n * 73 + 41) % 251
        self.c[0].drawPath(p, skia.Paint(AntiAlias=True, Color=couleur(c)))
        self.c[1].drawPath(p, skia.Paint(AntiAlias=False, Color=skia.Color(int(round(a / 180.0 * 254)), point, self.n + 2, 255)))
        return p

    def tige(self, p, c=NUIT, t=1.0):
        """Un trait au point de tige : des petits points penchés, l'un contre l'autre, comme une corde."""
        p = self._pose(p)
        large = 3.0 * t
        rvb = (c >> 16 & 255, c >> 8 & 255, c & 255)
        q = skia.Paint(AntiAlias=True, Color=skia.Color(*[int(v * 0.80) for v in rvb]), Style=skia.Paint.kStroke_Style, StrokeWidth=large,
                       StrokeCap=skia.Paint.kRound_Cap, StrokeJoin=skia.Paint.kRound_Join)
        self.c[0].drawPath(p, q)
        q.setAntiAlias(False)
        q.setColor(skia.Color(0, 9, 1, 255))
        self.c[1].drawPath(p, q)
        # Les points, un à un : chacun commence d'un côté du trait et finit de l'autre.
        q = skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=large * 0.46, StrokeCap=skia.Paint.kRound_Cap)
        mesure = skia.PathMeasure(p, False)
        while True:
            s, bout = 1.6, mesure.getLength()
            while s < bout:
                o, d = mesure.getPosTan(s)
                k = float(self.hasard.uniform(0.98, 1.22))
                q.setColor(skia.Color(*[min(255, int(v * k + 20 * k)) for v in rvb], 235))
                e, f = 2.0, large * 0.24
                self.c[0].drawLine(o.x() - d.x() * e - d.y() * f, o.y() - d.y() * e + d.x() * f, o.x() + d.x() * e + d.y() * f, o.y() + d.y() * e - d.x() * f, q)
                s += 4.7
            if not mesure.nextContour():
                break

    def forme(self, p, c, fil=90.0, point=COUCHE, cerne=NUIT, t=1.0):
        self.aplat(p, c, fil, point)
        if cerne is not None:
            self.tige(p, cerne, t)

    def noeud(self, x, y, r=2.2, c=NUIT):
        """Un point de nœud : un œil, un clou, une perle."""
        p = self._pose(rond(x, y, r))
        self.c[0].drawPath(p, skia.Paint(AntiAlias=True, Color=couleur(c)))
        self.c[1].drawPath(p, skia.Paint(AntiAlias=False, Color=skia.Color(0, 9, 1, 255)))
        b = p.getBounds()
        clair = skia.Color(*[min(255, int(v * 1.3 + 40)) for v in (c >> 16 & 255, c >> 8 & 255, c & 255)], 190)
        self.c[0].drawPath(rond(b.centerX() - b.width() * 0.14, b.centerY() - b.height() * 0.16, b.width() * 0.2), skia.Paint(AntiAlias=True, Color=clair))

    def lettres(self, texte, y, corps=27.0, x=L / 2, couleurs=(NUIT, ROUGE, SAPIN)):
        """La légende, en capitales brodées ; deux points entre les mots, comme les brodeuses de Bayeux."""
        f = skia.Font(self.police, corps)
        mots = texte.split(" ")
        larges = [sum(f.getWidths(f.textToGlyphs(m))) + 1.6 * (len(m) - 1) for m in mots]
        entre = corps * 0.62
        k = x - (sum(larges) + entre * (len(mots) - 1)) / 2
        for i, m in enumerate(mots):
            c = couleurs[i % len(couleurs)]
            for g, l in zip(f.textToGlyphs(m), f.getWidths(f.textToGlyphs(m))):
                p = f.getPath(g)
                if p is not None:
                    p.offset(k, y)
                    self.aplat(p, c, 62.0, SATIN)
                k += l + 1.6
            k -= 1.6
            if i + 1 < len(mots):
                for dy in (0.18, 0.46):
                    self.noeud(k + entre / 2, y - corps * dy, 1.7, OCRE)
            k += entre

    # --- Le tissage ------------------------------------------------------------------------------------------

    def tisser(self):
        teinte = np.array(self.s[0].makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType), dtype=np.uint8)
        sens = np.array(self.s[1].makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType), dtype=np.uint8)
        h, l = teinte.shape[:2]
        yy, xx = np.mgrid[0:h, 0:l].astype(np.float32)
        r = self.hasard
        flou = lambda n, e: ndimage.zoom(r.random((h // n + 3, l // n + 3), dtype=np.float32), n, order=1)[:h, :l] * 2 * e - e
        # Le lin : un fil dessus, un fil dessous.
        pas = 5.0
        ix, iy = np.floor(xx / pas).astype(np.int32), np.floor(yy / pas).astype(np.int32)
        fx, fy = xx / pas - ix, yy / pas - iy
        dessus = (ix + iy) % 2 == 0
        bosse = np.where(dessus, np.sin(np.pi * fy) * (0.55 + 0.45 * np.sin(np.pi * fx)), np.sin(np.pi * fx) * (0.55 + 0.45 * np.sin(np.pi * fy)))
        rang_x, rang_y = r.normal(0, 1, l // 5 + 2).astype(np.float32), r.normal(0, 1, h // 5 + 2).astype(np.float32)
        lum = 0.85 + 0.15 * bosse + np.where(dessus, rang_y[iy], rang_x[ix]) * 0.022 + flou(96, 0.035) + flou(24, 0.012)
        image = np.array([0.958, 0.905, 0.785], np.float32) * lum[..., None]
        # Les fils de laine.
        point, brode = sens[..., 1], sens[..., 3] > 0
        a = sens[..., 0].astype(np.float32) / 254.0 * math.pi
        ca, sa = np.cos(a), np.sin(a)
        u, v = xx * ca + yy * sa, -xx * sa + yy * ca
        large = np.where(point == SATIN, 5.0, 6.6).astype(np.float32)
        t = v / large + flou(40, 0.35)
        rang = np.floor(t).astype(np.int32)
        f = t - rang
        alea = r.normal(0, 1, 4096).astype(np.float32)
        brin = alea[(rang * 17 + sens[..., 2].astype(np.int32) * 131) % 4096]
        relief = np.sin(np.pi * f)
        lum = 0.66 + 0.42 * relief + 0.045 * brin + 0.05 * np.sin(2 * np.pi * (u / 9.0 + f * 0.8 + brin))
        # Le point couché : tous les seize pixels de la bande, un fil passe en travers et tient les autres.
        w = (u + brin * 0.6) / 31.0
        ecart = np.abs(w - np.round(w)) * 31.0
        travers = (point == COUCHE) & (ecart < 2.7)
        lum = np.where(travers, 0.98 + 0.20 * np.cos(np.pi * ecart / 5.4) - 0.16 * (np.abs(f - 0.5) > 0.40), lum)
        lum = np.where((point == COUCHE) & (ecart >= 2.7) & (ecart < 5.0), lum * 0.84, lum)
        # La maille : des anneaux d'acier.
        mx, my = xx / 11.0, yy / 9.0
        mx = mx + (np.floor(my) % 2) * 0.5
        anneau = np.abs(np.hypot(mx - np.floor(mx) - 0.5, my - np.floor(my) - 0.5) - 0.33)
        lum = np.where(point == MAILLE, np.where(anneau < 0.13, 1.16, 0.62), lum)
        lum = np.where(point == 9, 1.0, lum)
        lum *= 1.0 + flou(64, 0.05)
        # Le bord d'une forme s'enfonce un peu dans le lin.
        n = sens[..., 2].astype(np.int16)
        bord = (np.abs(np.diff(n, axis=0, prepend=n[:1])) > 0) | (np.abs(np.diff(n, axis=1, prepend=n[:, :1])) > 0)
        creux = np.clip(ndimage.gaussian_filter(bord.astype(np.float32), 2.2) * 2.6, 0, 1)
        lum *= 1.0 - 0.22 * creux * (point != 9)
        ombre = ndimage.gaussian_filter(brode.astype(np.float32), 3.2)
        ombre = np.roll(ombre, (4, 3), (0, 1))
        image *= (1.0 - 0.42 * ombre)[..., None]
        k = teinte[..., 3:4].astype(np.float32) / 255.0
        laine = np.divide(teinte[..., :3].astype(np.float32) / 255.0, np.maximum(k, 1e-3)) * lum[..., None]
        image = image * (1 - k) + np.clip(laine, 0, 1) * k
        return Image.fromarray((np.clip(image, 0, 1) * 255 + 0.5).astype(np.uint8)).resize((L, H), Image.LANCZOS)


def police(projet):
    return skia.Typeface.MakeFromFile(os.path.join(projet, "interface", "Almendra-Bold.ttf"))
