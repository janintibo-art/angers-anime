"""Un petit atelier de maître verrier (voir vitraux.py). On pose des formes de couleur, du premier plan vers le fond ; l'atelier les
coupe en morceaux de verre, les sertit de plomb, peint les traits et rend une image.

Unité : le mètre, y vers le haut. Tout est dessiné ici : aucun vitrail réel n'est copié."""
import colorsys
import math

import numpy as np
import shapely
import shapely.affinity
import skia
from scipy import ndimage
from shapely.geometry import LineString, MultiPoint, Point, Polygon, box
from shapely.ops import unary_union, voronoi_diagram

PLOMB, TRAIT, PIERRE_NOIRE = (0.045, 0.040, 0.060), (0.10, 0.06, 0.07), (0.05, 0.045, 0.06)


def rvb(c):
    return ((c >> 16 & 255) / 255.0, (c >> 8 & 255) / 255.0, (c & 255) / 255.0)


def mele(a, b, k):
    a, b = rvb(a) if isinstance(a, int) else a, rvb(b) if isinstance(b, int) else b
    return tuple(x + (y - x) * k for x, y in zip(a, b))


def morceaux(g):
    """Les polygones d'une forme, sans les miettes."""
    if g.is_empty:
        return []
    return [p for p in (g.geoms if hasattr(g, "geoms") else [g]) if p.geom_type == "Polygon" and p.area > 2e-5]


def ligne(points, large, bout="round"):
    return LineString(points).buffer(large / 2.0, cap_style=bout, join_style="round")


def rond(x, y, r, ry=None, angle=0.0):
    c = Point(0, 0).buffer(1.0, 32)
    c = shapely.affinity.scale(c, r, ry or r, origin=(0, 0))
    return shapely.affinity.translate(shapely.affinity.rotate(c, angle, origin=(0, 0)), x, y)


def poly(*pts):
    p = Polygon(pts)
    return p if p.is_valid else p.buffer(0)


def courbe(pts, pas=10):
    """Une ligne souple qui passe par tous les points (Catmull-Rom)."""
    p = np.asarray(pts, float)
    p = np.concatenate([[2 * p[0] - p[1]], p, [2 * p[-1] - p[-2]]])
    sortie = []
    for i in range(1, len(p) - 2):
        for t in np.linspace(0, 1, pas, endpoint=False):
            a, b, c, d = p[i - 1:i + 3]
            sortie.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    sortie.append(p[-2])
    return [tuple(q) for q in sortie]


def forme(pts, pas=8):
    """Un contour souple et fermé."""
    p = np.asarray(pts, float)
    n = len(p)
    s = []
    for i in range(n):
        a, b, c, d = p[i - 1], p[i], p[(i + 1) % n], p[(i + 2) % n]
        for t in np.linspace(0, 1, pas, endpoint=False):
            s.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    g = Polygon(s)
    return g if g.is_valid else g.buffer(0)


def lancette(large, haut, pointu=False, pas=24):
    """Le tour d'une baie : pied en y = 0, milieu en x = 0, plein cintre ou arc brisé."""
    r = large / 2.0
    if not pointu:
        a = np.linspace(0, math.pi, pas)
        return Polygon([(-r, 0), (r, 0)] + [(r * math.cos(t), haut - r + r * math.sin(t)) for t in a])
    a = np.linspace(0, math.radians(60), pas)
    base = haut - 0.866 * large
    droite = [(-r + large * math.cos(t), base + large * math.sin(t)) for t in a]
    return Polygon([(-r, 0), (r, 0)] + droite + [(-x, y) for x, y in droite[::-1]])


class Verriere:
    """`cadre` : (x0, y0, x1, y1) en mètres, ce que montre l'image ; `tour` : la forme du verre (dehors, tout est noir)."""

    def __init__(self, cadre, px, tour, graine=1):
        self.cadre, self.px, self.tour = cadre, px, tour
        self.large, self.haut = int(round((cadre[2] - cadre[0]) * px)), int(round((cadre[3] - cadre[1]) * px))
        self.alea = np.random.RandomState(graine)
        self.formes, self.traits = [], {}
        self.barres = []
        self.decoupe = None                             # ce qui dépasse de cette forme est coupé (voir dans)
        self.repere = []                                # où l'on dessine, du plus large au plus fin : x, y, échelle, angle, miroir

    # --- Se placer -----------------------------------------------------------------------------------------------------

    def ici(self, x=0.0, y=0.0, k=1.0, angle=0.0, miroir=False):
        v = self

        class _Ici:
            def __enter__(self_):
                v.repere.append((x, y, -k if miroir else k, angle, k))

            def __exit__(self_, *_):
                v.repere.pop()
        return _Ici()

    def dans(self, g):
        """Tout ce que l'on pose ensuite est coupé au bord de cette forme."""
        v = self
        ou = self._place(g)

        class _Dans:
            def __enter__(self_):
                self_.avant = v.decoupe
                v.decoupe = ou if v.decoupe is None else v.decoupe.intersection(ou)

            def __exit__(self_, *_):
                v.decoupe = self_.avant
        return _Dans()

    def _place(self, g):
        for (x, y, kx, angle, ky) in self.repere[::-1]:
            g = shapely.affinity.translate(shapely.affinity.rotate(shapely.affinity.scale(g, kx, ky, origin=(0, 0)), angle, origin=(0, 0), use_radians=True), x, y)
        return g

    def _echelle(self):
        return math.prod(r[4] for r in self.repere)

    # --- Poser du verre ------------------------------------------------------------------------------------------------

    def piece(self, g, coul, cellule=None, plomb=0.020, varie=0.10, etire=1.0, eclat=1.0):
        """Une forme de verre. `cellule` : la taille des morceaux où elle est coupée (rien : d'un seul morceau)."""
        g = self._place(g)
        if not g.is_valid:
            g = g.buffer(0)
        if self.decoupe is not None:
            g = g.intersection(self.decoupe)
        k = self._echelle()
        self.formes.append(dict(g=g, coul=coul, cellule=None if cellule is None else cellule * k, plomb=plomb * max(0.55, min(1.0, k ** 0.5)), varie=varie, etire=etire, eclat=eclat))

    def trait(self, pts, epais=0.012, coul=TRAIT, force=0.92):
        """Un trait peint sur la dernière forme posée (la grisaille) : ce qui est devant elle le cache."""
        g = self._place(LineString(pts))
        self.traits.setdefault(max(0, len(self.formes) - 1), []).append((list(g.coords), epais * self._echelle(), coul, force))

    def tache(self, g, coul=TRAIT, force=0.92):
        """Une petite surface peinte sur la dernière forme posée : une pupille, une bouche."""
        self.traits.setdefault(max(0, len(self.formes) - 1), []).append((self._place(g), 0.0, coul, force))

    def bordure(self, tour, epais, couleurs, pas=0.22, plomb=0.022):
        """Un ruban de petits verres le long d'un contour."""
        dehors, dedans = tour, tour.buffer(-epais)
        ruban = dehors.difference(dedans)
        milieu = tour.buffer(-epais / 2.0).exterior
        nb = max(4, int(round(milieu.length / pas)))
        for k in range(nb):
            a, b = milieu.interpolate(k / nb, True), milieu.interpolate((k + 1) / nb, True)
            m = milieu.interpolate((k + 0.5) / nb, True)
            dx, dy = b.x - a.x, b.y - a.y
            d = math.hypot(dx, dy) or 1.0
            nx, ny = -dy / d, dx / d
            e = epais * 1.2
            q = Polygon([(a.x + nx * e, a.y + ny * e), (m.x + nx * e, m.y + ny * e), (b.x + nx * e, b.y + ny * e), (b.x - nx * e, b.y - ny * e), (m.x - nx * e, m.y - ny * e), (a.x - nx * e, a.y - ny * e)])
            self.piece(ruban.intersection(q if q.is_valid else q.buffer(0)), couleurs[k % len(couleurs)], plomb=plomb * 0.7)
        return dedans

    # --- Couper, sertir, peindre ------------------------------------------------------------------------------------------

    def _couper(self, g, taille, etire):
        """Coupe une forme en morceaux de verre de tailles voisines, jamais pareils."""
        x0, y0, x1, y1 = g.bounds
        nx, ny = max(1, int(math.ceil((x1 - x0) / taille))), max(1, int(math.ceil((y1 - y0) / (taille * etire))))
        if nx * ny <= 1 or g.area < taille * taille * etire * 0.7:
            return [g]
        a = self.alea
        pts = [(x0 + (i + 0.5 + (0.5 if j % 2 else 0.0) + a.uniform(-0.34, 0.34)) * (x1 - x0) / nx, y0 + (j + 0.5 + a.uniform(-0.34, 0.34)) * (y1 - y0) / ny)
               for j in range(-1, ny + 1) for i in range(-1, nx + 1)]
        cellules = voronoi_diagram(MultiPoint(pts), envelope=box(x0 - 1, y0 - 1, x1 + 1, y1 + 1))
        return [m for c in cellules.geoms for m in morceaux(c.intersection(g))]

    def _chemin(self, g):
        c = skia.Path()
        x0, y1, px = self.cadre[0], self.cadre[3], self.px
        for anneau in [g.exterior] + list(g.interiors):
            for k, (x, y) in enumerate(anneau.coords):
                p = ((x - x0) * px, (y1 - y) * px)
                c.moveTo(*p) if k == 0 else c.lineTo(*p)
            c.close()
        c.setFillType(skia.PathFillType.kEvenOdd)
        return c

    def _peindre(self, toile, traits):
        for pts, e, coul, force in traits:
            p = skia.Paint(AntiAlias=True, Color4f=skia.Color4f(*coul, force))
            if e > 0.0:
                p.setStyle(skia.Paint.kStroke_Style)
                p.setStrokeWidth(max(0.8, e * self.px))
                p.setStrokeCap(skia.Paint.kRound_Cap)
                p.setStrokeJoin(skia.Paint.kRound_Join)
                c = skia.Path()
                for k, (x, y) in enumerate(pts):
                    q = ((x - self.cadre[0]) * self.px, (self.cadre[3] - y) * self.px)
                    c.moveTo(*q) if k == 0 else c.lineTo(*q)
                toile.drawPath(c, p)
            else:
                for m in morceaux(pts):
                    toile.drawPath(self._chemin(m), p)

    def rendre(self, patine=0.42, halo=0.16, grain=0.10):
        """L'image, en octets RVB. Le noir du plomb y est vraiment noir : dans le jeu, c'est ce qui ne laisse rien passer."""
        surface = skia.Surface(self.large, self.haut)
        toile = surface.getCanvas()
        toile.clear(skia.Color4f(*PIERRE_NOIRE, 1.0))
        plombs = skia.Surface(self.large, self.haut)
        encre = plombs.getCanvas()
        encre.clear(skia.ColorBLACK)
        couvert = None
        plats = []
        for i, f in enumerate(self.formes):              # la première posée est au-dessus : chaque forme garde ce que l'on voit d'elle
            g = f["g"].intersection(self.tour)
            if couvert is not None:
                g = g.difference(couvert)
            couvert = f["g"] if couvert is None else unary_union([couvert, f["g"]])
            for m in morceaux(g):
                plats += [(q, f, i) for q in (self._couper(m, f["cellule"], f["etire"]) if f["cellule"] else [m])]
        a = self.alea
        peints = len(self.formes)
        for q, f, i in plats[::-1]:                      # et l'on peint du fond vers le premier plan, chaque forme avec ses traits
            while peints > i + 1:
                peints -= 1
                self._peindre(toile, self.traits.get(peints, []))
            r, v, b = rvb(f["coul"]) if isinstance(f["coul"], int) else f["coul"]
            t, s, l = colorsys.rgb_to_hsv(r, v, b)
            k = f["varie"]
            t = (t + a.uniform(-0.018, 0.018) * (k / 0.10)) % 1.0
            s, l = min(1.0, max(0.0, s * a.uniform(1 - k, 1 + k * 0.6))), min(1.0, l * a.uniform(1 - k * 1.7, 1 + k) * f["eclat"])
            c = colorsys.hsv_to_rgb(t, s, l)
            chemin = self._chemin(q)
            bord = chemin.getBounds()
            an = a.uniform(0, math.tau)
            cx, cy, rr = bord.centerX(), bord.centerY(), max(bord.width(), bord.height(), 4.0) * 0.6
            haut_, bas_ = tuple(min(1.0, x * 1.13 + 0.015) for x in c), tuple(x * 0.84 for x in c)
            peint = skia.Paint(AntiAlias=True, Shader=skia.GradientShader.MakeLinear([(cx - rr * math.cos(an), cy - rr * math.sin(an)), (cx + rr * math.cos(an), cy + rr * math.sin(an))],
                                                                                    [skia.Color4f(*haut_, 1).toColor(), skia.Color4f(*bas_, 1).toColor()]))
            toile.drawPath(chemin, peint)
            encre.drawPath(chemin, skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=max(1.0, f["plomb"] * self.px), StrokeJoin=skia.Paint.kRound_Join, Color=skia.ColorWHITE))
        while peints > 0:
            peints -= 1
            self._peindre(toile, self.traits.get(peints, []))
        for y in self.barres:                            # les barres de fer qui tiennent les panneaux
            encre.drawRect(skia.Rect.MakeLTRB(0, (self.cadre[3] - y - 0.016) * self.px, self.large, (self.cadre[3] - y + 0.016) * self.px), skia.Paint(Color=skia.ColorWHITE))
        img = np.asarray(surface.makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType))[..., :3].astype(np.float32) / 255.0
        fer = np.asarray(plombs.makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType))[..., 0].astype(np.float32) / 255.0
        # Le verre n'est jamais uni : des nuages, des stries, et la crasse qui s'accroche le long des plombs.
        def nuage(taille):
            n = a.rand(max(2, int(self.haut / taille) + 2), max(2, int(self.large / taille) + 2)).astype(np.float32)
            return ndimage.zoom(n, (self.haut / n.shape[0], self.large / n.shape[1]), order=1)[: self.haut, : self.large]
        voile = 1.0 + grain * ((nuage(self.px * 0.55) - 0.5) * 1.3 + (nuage(self.px * 0.09) - 0.5) * 0.9)
        crasse = ndimage.gaussian_filter(fer, max(1.0, self.px * 0.022))
        img *= voile[..., None] * (1.0 - patine * np.clip(crasse * 1.4, 0, 1))[..., None]
        clair = img * (1.0 - fer[..., None])
        for c in range(3):                               # la lumière déborde un peu des verres clairs
            img[..., c] = clair[..., c] + halo * ndimage.gaussian_filter(np.maximum(clair[..., c] - 0.35, 0), max(1.0, self.px * 0.05))
        img = img * (1.0 - fer[..., None]) + np.array(PLOMB, np.float32) * fer[..., None]
        return (np.clip(img, 0, 1) * 255.0 + 0.5).astype(np.uint8)
