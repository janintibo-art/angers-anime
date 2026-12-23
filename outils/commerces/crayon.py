"""Un crayon qui dessine des aplats cernés d'encre, en mètres, et les range dans une image lisible de près comme de loin.

L'image finale a quatre canaux : la couleur, et dans l'alpha la distance au trait (0 dehors, de 0,25 à 0,75 le trait d'encre,
1 dedans). Le shader y retrouve un trait net à n'importe quelle distance, comme celui des lettres de la planche des enseignes.
Dépendances : pip install numpy scipy pillow shapely
"""
import math
from contextlib import contextmanager

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import distance_transform_edt
from shapely import affinity
from shapely.geometry import LineString, Point, Polygon, box

TRAIT = 0.019
FIN = 0.013


def rvb(c):
    return (c >> 16 & 255, c >> 8 & 255, c & 255)


def clair(c, k=0.35):
    return sum(int(v + (255 - v) * k) << s for v, s in zip(rvb(c), (16, 8, 0)))


def sombre(c, k=0.28):
    return sum(int(v * (1 - k)) << s for v, s in zip(rvb(c), (16, 8, 0)))


class Crayon:
    """Une feuille de `large` sur `haut` mètres, y vers le haut."""

    def __init__(self, large, haut, points, polices=None, fois=3):
        self.large, self.haut, self.points, self.fois, self.polices = large, haut, points, fois, polices
        self.decoupe = False           # vrai pour une enseigne découpée : les détails sans trait comptent aussi
        self.e = points * fois
        taille = (round(large * self.e), round(haut * self.e))
        self.coul, self.encre, self.plein = Image.new("RGB", taille, 0), Image.new("L", taille, 0), Image.new("L", taille, 0)
        self.d = [ImageDraw.Draw(i) for i in (self.coul, self.encre, self.plein)]
        self.m = (1.0, 0.0, 0.0, 1.0, 0.0, 0.0)

    # Le repère : tout ce qui se dessine dans `with c.a(x, y, échelle, angle, miroir)` y est posé.
    @contextmanager
    def a(self, x, y, e=1.0, angle=0.0, miroir=False):
        avant = self.m
        r = math.radians(angle)
        cs, sn = math.cos(r) * e, math.sin(r) * e
        f = -1.0 if miroir else 1.0
        a, b, c, d, u, v = avant
        a2, b2, c2, d2 = cs * f, -sn, sn * f, cs
        self.m = (a * a2 + b * c2, a * b2 + b * d2, c * a2 + d * c2, c * b2 + d * d2, a * x + b * y + u, c * x + d * y + v)
        yield self
        self.m = avant

    def _ici(self, g):
        a, b, c, d, u, v = self.m
        return affinity.affine_transform(g, [a, b, c, d, u, v])

    def _px(self, pts):
        return [(x * self.e, (self.haut - y) * self.e) for x, y in pts]

    def forme(self, g, c, t=TRAIT):
        """Un aplat de couleur, avec son cerne d'épaisseur `t` (0 : sans)."""
        g = self._ici(g)
        for p in (g.geoms if hasattr(g, "geoms") else [g]):
            if p.is_empty or p.geom_type != "Polygon" or p.area < 1e-7:
                continue
            tours = [self._px(a.coords) for a in (p.exterior, *p.interiors)]
            if len(tours) == 1:
                self.d[0].polygon(tours[0], fill=rvb(c))
                if t or self.decoupe:
                    self.d[1].polygon(tours[0], fill=0)
                    self.d[2].polygon(tours[0], fill=255)
            else:                      # une forme percée : on voit au travers
                masque = Image.new("L", self.coul.size, 0)
                d = ImageDraw.Draw(masque)
                for k, pts in enumerate(tours):
                    d.polygon(pts, fill=0 if k else 255)
                self.coul.paste(rvb(c), (0, 0), masque)
                if t:
                    self.encre.paste(0, (0, 0), masque)
                    self.plein.paste(255, (0, 0), masque)
            if t:
                for pts in tours:
                    self._trait(pts, t)

    def _trait(self, pts, t):
        l = max(round(t * self.e), 1)
        for d in self.d[1:]:
            d.line(pts, fill=255, width=l, joint="curve")
            if l > 3:
                for x, y in (pts[0], pts[-1]):
                    d.ellipse([x - l / 2, y - l / 2, x + l / 2, y + l / 2], fill=255)

    def trait(self, pts, t=FIN):
        """Un trait d'encre seul."""
        self._trait(self._px(self._ici(LineString(pts)).coords), t)

    def rect(self, x, y, l, h, c, r=0.0, t=TRAIT, angle=0.0):
        """Un rectangle posé sur y, centré sur x."""
        g = box(x - l / 2, y, x + l / 2, y + h)
        if r:
            r = min(r, l / 2 - 1e-4, h / 2 - 1e-4)
            g = g.buffer(-r).buffer(r, quad_segs=6)
        if angle:
            g = affinity.rotate(g, angle, origin=(x, y))
        self.forme(g, c, t)
        return g

    def ell(self, x, y, rx, ry, c, t=TRAIT, angle=0.0):
        g = affinity.scale(Point(0, 0).buffer(1.0, quad_segs=12), rx, ry)
        if angle:
            g = affinity.rotate(g, angle, origin=(0, 0))
        g = affinity.translate(g, x, y)
        self.forme(g, c, t)
        return g

    def poly(self, pts, c, t=TRAIT, rond=0.0):
        g = Polygon(pts).buffer(0)
        if rond:
            g = g.buffer(-rond * 0.5).buffer(rond, quad_segs=5).buffer(-rond * 0.5)
        self.forme(g, c, t)
        return g

    def fil(self, pts, l, c, t=TRAIT, plat=False):
        """Une forme allongée, arrondie aux bouts : un manche, une tige, une baguette."""
        g = LineString(pts).buffer(l / 2, quad_segs=6, cap_style="flat" if plat else "round")
        self.forme(g, c, t)
        return g

    def anneau(self, x, y, rx, ry, l, c, t=TRAIT):
        """Un anneau large de `l`, percé en son milieu."""
        g = affinity.translate(affinity.scale(Point(0, 0).buffer(1.0, quad_segs=14), rx, ry), x, y)
        self.forme(g.difference(affinity.translate(affinity.scale(Point(0, 0).buffer(1.0, quad_segs=14), rx - l, ry - l), x, y)), c, t)

    def rayures(self, g, c, pas, part=0.5, angle=0.0, decale=0.0):
        """Des rayures sans trait, à l'intérieur d'une forme."""
        cx, cy = g.centroid.coords[0]
        n = int(3.0 / pas)
        for k in range(-n, n + 1):
            b = box(cx - 3, cy + k * pas + decale, cx + 3, cy + k * pas + pas * part + decale)
            self.forme(affinity.rotate(b, angle, origin=(cx, cy)).intersection(g.buffer(-0.004)), c, 0)

    def texte(self, x, y, mots, h, c, police="BebasNeue-Regular", encre=False, angle=0.0):
        """Des lettres hautes de `h`, centrées sur (x, y). `encre` : de l'encre du trait, sinon d'une couleur."""
        a, b, u, v = self.m[0], self.m[1], self.m[4], self.m[5]
        e = math.hypot(a, b)
        x, y = a * x + b * y + u, self.m[2] * x + self.m[3] * y + v
        f = ImageFont.truetype("%s/%s.ttf" % (self.polices, police), max(round(h * e * self.e / 0.70), 6))
        g = f.getbbox(mots)
        im = Image.new("L", (g[2] - g[0] + 8, g[3] - g[1] + 8), 0)
        ImageDraw.Draw(im).text((4 - g[0], 4 - g[1]), mots, font=f, fill=255)
        im = im.point(lambda v: 255 if v > 127 else 0)
        if angle:
            im = im.rotate(angle, expand=True)
        ou = (round(x * self.e - im.width / 2), round((self.haut - y) * self.e - im.height / 2))
        if encre:
            self.encre.paste(255, ou, im)
        else:
            self.coul.paste(rvb(c), ou, im)
            self.encre.paste(0, ou, im)

    def rendre(self):
        """L'image en quatre canaux, réduite à sa taille."""
        encre, plein = np.asarray(self.encre) > 127, np.asarray(self.plein) > 127
        dedans = plein & ~encre
        if not dedans.any():
            return Image.new("RGBA", (round(self.large * self.points), round(self.haut * self.points)), 0)
        loin, (i, j) = distance_transform_edt(~dedans, return_indices=True)
        portee = 0.024 * self.e
        bord = distance_transform_edt(plein)
        a = 0.25 + 0.5 * bord / np.maximum(bord + loin, 1e-6)
        # Un trait qui ne borde aucun aplat (une corde, une vapeur) : de l'encre jusqu'en son milieu.
        a = np.where(loin > 0.03 * self.e, 0.25 + 0.27 * np.clip(bord / (0.0045 * self.e), 0, 1), a)
        a = np.where(dedans, 0.75 + 0.25 * np.clip(distance_transform_edt(dedans) / portee, 0, 1), a)
        dehors = ~plein
        a = np.where(dehors, 0.25 - 0.25 * np.clip(distance_transform_edt(dehors) / portee, 0, 1), a)
        rgb = np.asarray(self.coul)[i, j]
        h, l = round(self.haut * self.points), round(self.large * self.points)
        f = self.fois
        rgb = rgb[:h * f, :l * f].reshape(h, f, l, f, 3).mean((1, 3))
        a = a[:h * f, :l * f].reshape(h, f, l, f).mean((1, 3))
        return Image.fromarray(np.dstack([rgb, a * 255]).round().astype(np.uint8), "RGBA")

    def silhouette(self):
        """Le dessin en blanc, ses traits et ses détails sombres en creux : pour une enseigne découpée."""
        encre, plein = np.asarray(self.encre) > 127, np.asarray(self.plein) > 127
        return plein & ~encre & (np.asarray(self.coul.convert("L")) > 90)


def voir(im, fond=(196, 184, 170), fois=2):
    """Ce que le shader en montrera : pour juger un dessin sans lancer le jeu."""
    im = im.resize((im.width * fois, im.height * fois), Image.BILINEAR)
    p = np.asarray(im).astype(float) / 255
    a = p[..., 3:]
    w = 0.10 / fois
    montre = np.clip((a - 0.25) / w + 0.5, 0, 1)
    encre = montre * (1 - np.clip((a - 0.75) / w + 0.5, 0, 1))
    res = np.array(fond) / 255 * (1 - montre) + montre * (p[..., :3] * (1 - encre) + encre * np.array([0.13, 0.11, 0.17]))
    return Image.fromarray((res * 255).astype(np.uint8))
