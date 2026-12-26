"""Ce que l'IGN sait de chaque bâtiment : hauteurs et forme du toit (relevé laser LiDAR HD), couleur du toit (photo
aérienne), étages, matériaux, usage et époque (BD TOPO). Tout est dans le repère du jeu, en mètres.

    from ign.releve import Releve
    r = Releve("dossier_ign")          # mnh.npy, ortho.npy (telecharger_images.py) et batiment.json (telecharger_plan.py)
    for corps in r.corps(polygone): …  # un Corps par volume : un bâtiment et son aile basse en font deux
"""
import json
import math
import os
import pickle
import sys

import numpy as np
import shapely
from scipy import ndimage
from shapely.affinity import rotate
from shapely.geometry import LineString, Polygon, box
from shapely.ops import split
from shapely.strtree import STRtree

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import construire_ville as cv  # noqa: E402
import etendue  # noqa: E402

(X0, Z0, X1, Z1), PAS = etendue.ICI["tableaux"], 0.5             # l'étendue des deux grands tableaux
MARCHE = 2.0             # deux volumes sont séparés par une marche d'au moins 2 m
PLAT, PANS, MANSARDE = "plat", "pans", "mansarde"


class Corps:
    """Un volume : son contour, la hauteur de ses murs, la forme et la teinte de son toit."""
    __slots__ = ("poly", "h", "faite", "toit", "pignons", "teinte", "sur", "edicules")

    def __init__(self, poly, h, faite=0.0, toit=PLAT, pignons=False, teinte=None, sur=True, edicules=()):
        self.poly, self.h, self.faite, self.toit, self.pignons, self.teinte, self.sur = poly, h, faite, toit, pignons, teinte, sur
        self.edicules = edicules                        # ce qui dépasse d'un toit plat : [(forme, hauteur)]

    def __repr__(self):
        return "%s h %.1f + %.1f%s, %.0f m²" % (self.toit, self.h, self.faite, " pignons" if self.pignons else "", self.poly.area)


def polygones(g):
    return [q for q in getattr(g, "geoms", [g]) if q.geom_type == "Polygon" and not q.is_empty]


class Releve:
    def __init__(self, dossier):
        self.mnh = np.load(os.path.join(dossier, "mnh.npy"), mmap_mode="r")
        self.photo = np.load(os.path.join(dossier, "ortho.npy"), mmap_mode="r")
        self.fiches = self._batiments(dossier)
        self.index = STRtree([f["g"] for f in self.fiches])

    @staticmethod
    def _batiments(dossier):
        source, cache = os.path.join(dossier, "batiment.json"), os.path.join(dossier, "batiment.pkl")
        if os.path.exists(cache) and os.path.getmtime(cache) > os.path.getmtime(source):
            with open(cache, "rb") as f:
                return pickle.load(f)
        with open(source, encoding="utf-8") as f:
            brut = json.load(f)
        liste = []
        for o in brut:
            g = cv.vers_local(shapely.force_2d(shapely.from_wkt(o.pop("wkt")))).buffer(0)
            if not g.is_empty and o.get("etat_de_l_objet") != "En projet":
                o["g"] = g
                liste.append(o)
        with open(cache, "wb") as f:
            pickle.dump(liste, f)
        return liste

    # -- La fiche du bâtiment
    def fiche(self, poly):
        """La fiche BD TOPO qui recouvre le mieux ce contour, ou None."""
        mieux, com = None, 0.0
        for k in self.index.query(poly, predicate="intersects"):
            a = self.fiches[k]["g"].intersection(poly).area
            if a > com:
                mieux, com = self.fiches[k], a
        return mieux if mieux is not None and com > 0.3 * min(poly.area, mieux["g"].area) else None

    # -- Le relevé laser
    def cellules(self, poly, bord=0.35, brut=False):
        """Les points du relevé dans le contour : x, z, hauteur, distance au bord. `brut` : sans gommer les pointes."""
        if bord < 0:
            poly = poly.buffer(-bord)
        x0, z0, x1, z1 = poly.bounds
        i0, i1 = max(int((x0 - X0) / PAS), 0), min(int((x1 - X0) / PAS) + 1, self.mnh.shape[1])
        j0, j1 = max(int((z0 - Z0) / PAS), 0), min(int((z1 - Z0) / PAS) + 1, self.mnh.shape[0])
        if i1 <= i0 or j1 <= j0:
            return None
        h = np.asarray(self.mnh[j0:j1, i0:i1], np.float32) / 100.0
        if not brut:
            h = ndimage.median_filter(h, 3)
        x, z = np.meshgrid(X0 + (np.arange(i0, i1) + 0.5) * PAS, Z0 + (np.arange(j0, j1) + 0.5) * PAS)
        x, z, h = x.ravel(), z.ravel(), h.ravel()
        dedans = shapely.contains_xy(poly, x, z)
        x, z, h = x[dedans], z[dedans], h[dedans]
        d = shapely.distance(poly.boundary, shapely.points(x, z)) if len(x) else np.zeros(0)
        g = d > bord
        return x[g], z[g], h[g], d[g]

    def teinte(self, poly):
        """La couleur moyenne du toit vu du ciel, côté soleil (rouge, vert, bleu), ou None."""
        x0, z0, x1, z1 = poly.bounds
        i0, i1 = max(int((x0 - X0) / PAS), 0), min(int((x1 - X0) / PAS) + 1, self.photo.shape[1])
        j0, j1 = max(int((z0 - Z0) / PAS), 0), min(int((z1 - Z0) / PAS) + 1, self.photo.shape[0])
        if i1 <= i0 or j1 <= j0:
            return None
        x, z = np.meshgrid(X0 + (np.arange(i0, i1) + 0.5) * PAS, Z0 + (np.arange(j0, j1) + 0.5) * PAS)
        dedans = shapely.contains_xy(poly.buffer(-0.7) if poly.area > 30 else poly, x.ravel(), z.ravel())
        c = np.asarray(self.photo[j0:j1, i0:i1], np.float32).reshape(-1, 3)[dedans]
        if len(c) < 6:
            return None
        clair = c.sum(1)
        return c[clair >= np.median(clair)].mean(0)

    # -- Les volumes
    def corps(self, poly, profondeur=0):
        """Découpe le contour là où le relevé montre une marche, puis lit chaque morceau."""
        cel = self.cellules(poly)
        if cel is None or len(cel[0]) < 24:
            return [self.lire(poly, cel)]
        coupe = self.marche(poly, cel) if profondeur < 4 and poly.area > 45 else None
        if coupe is None:
            return [self.lire(poly, cel)]
        return [c for m in coupe for c in self.corps(m, profondeur + 1)]

    @staticmethod
    def directions(poly):
        """Les directions principales des murs, en degrés de 0 à 180 : la plus longue, sa perpendiculaire, et une autre s'il y en a."""
        pts = np.asarray(poly.exterior.coords)
        v = np.diff(pts, axis=0)
        l = np.hypot(v[:, 0], v[:, 1])
        a = np.degrees(np.arctan2(v[:, 1], v[:, 0])) % 90.0
        h = np.zeros(90)
        for ang, long in zip(a, l):
            for e in range(-2, 3):
                h[int(ang + e) % 90] += long * (3 - abs(e))
        k = int(h.argmax())
        proche = np.abs((a - k + 45) % 90 - 45) < 4
        mieux = k if not proche.any() else (k + float(np.average((a[proche] - k + 45) % 90 - 45, weights=l[proche])))
        res = [mieux % 180.0, (mieux + 90.0) % 180.0]
        for e in range(-12, 13):
            h[(k + e) % 90] = 0
        if h.max() > 0.45 * l.sum() * 1.0:
            res += [float(h.argmax()), float(h.argmax()) + 90.0]
        return res

    def marche(self, poly, cel):
        """La meilleure coupe droite : (morceau, morceau), ou None si le bâtiment est d'un seul volume."""
        x, z, h, _ = cel
        mieux = (0.0, None)
        for angle in self.directions(poly):
            a = math.radians(angle)
            u, v = x * math.cos(a) + z * math.sin(a), -x * math.sin(a) + z * math.cos(a)     # u le long de la coupe, v en travers
            lo, hi = v.min(), v.max()
            if hi - lo < 4.4:
                continue
            for c in np.arange(lo + 2.2, hi - 2.2 + 0.01, 0.5):
                g, dr = (v > c - 1.6) & (v < c - 0.3), (v < c + 1.6) & (v > c + 0.3)
                if g.sum() < 5 or dr.sum() < 5:
                    continue
                # Tranche par tranche de 1 m le long de la coupe : la différence de hauteur des deux côtés.
                t0 = u.min()
                n = int((u.max() - t0) / 1.0) + 1
                kg, kd = ((u[g] - t0) / 1.0).astype(int), ((u[dr] - t0) / 1.0).astype(int)
                ng, nd = np.bincount(kg, minlength=n), np.bincount(kd, minlength=n)
                ok = (ng > 0) & (nd > 0)
                if ok.sum() < 2 or ok.sum() < 0.6 * max((ng > 0).sum(), (nd > 0).sum()):
                    continue
                e = np.bincount(kg, h[g], n)[ok] / ng[ok] - np.bincount(kd, h[dr], n)[ok] / nd[ok]
                m = float(np.median(e))
                nette = float((np.sign(m) * e > 0.6 * MARCHE).mean())
                if abs(m) < MARCHE or nette < 0.72:
                    continue
                note = min(abs(m), 9.0) * nette * math.sqrt(ok.sum())
                if note > mieux[0]:
                    mieux = (note, (a, c))
        if mieux[1] is None:
            return None
        a, c = mieux[1]
        # La coupe se cale sur un angle de mur tout proche : les deux morceaux restent des formes simples.
        pts = np.asarray(poly.exterior.coords)
        vs = -pts[:, 0] * math.sin(a) + pts[:, 1] * math.cos(a)
        k = int(np.abs(vs - c).argmin())
        if abs(vs[k] - c) < 0.9:
            c = float(vs[k])
        m = poly.centroid
        cu, sv = m.x * math.cos(a) + m.y * math.sin(a), c
        r = max(poly.bounds[2] - poly.bounds[0], poly.bounds[3] - poly.bounds[1]) * 1.5 + 5
        ligne = LineString([((cu + t) * math.cos(a) - sv * math.sin(a), (cu + t) * math.sin(a) + sv * math.cos(a)) for t in (-r, r)])
        morceaux = polygones(split(poly, ligne))
        gros = [p for p in morceaux if p.area > 14 and p.buffer(-0.9).area > 1]
        if len(gros) < 2 or sum(p.area for p in gros) < 0.97 * poly.area:
            return None
        return gros

    def lire(self, poly, cel=None):
        """Un seul volume : la hauteur des murs, celle du faîte, et la forme du toit."""
        cel = cel or self.cellules(poly, 0.2)
        if cel is None or len(cel[0]) < 8:
            return Corps(poly, 0.0, sur=False)
        x, z, h, d = cel
        teinte = self.teinte(poly)
        profond = float(d.max())
        bord = h[d < max(1.1, 0.25 * profond)]
        haut = float(np.percentile(h, 95))
        bas = float(np.percentile(bord, 22)) if len(bord) > 5 else float(np.percentile(h, 15))
        monte = haut - bas
        milieu = float(np.median(h))
        ecart = float(np.percentile(h, 80) - np.percentile(h, 20))
        if monte < 0.9 or profond < 1.2 or ecart < 0.35 or monte / profond < 0.14:
            return Corps(poly, milieu, 0.0, PLAT, False, teinte, edicules=self.edicules(poly, x, z, h, milieu) if poly.area > 150 else ())
        # Le brisis d'un comble à la Mansart : le plus gros de la montée se fait dans le premier mètre et demi.
        if profond > 3.2 and monte > 2.6:
            anneau = h[(d > 1.4) & (d < 2.2)]
            if len(anneau) > 6 and float(np.median(anneau)) - bas > 0.62 * monte:
                return Corps(poly, bas, monte, MANSARDE, False, teinte)
        return Corps(poly, bas, monte, PANS, self.pignons(poly, x, z, h, bas, monte), teinte)

    def edicules(self, poly, x, z, h, milieu):
        """Cages d'ascenseur, machines, verrières : les trois plus grosses bosses d'un toit plat."""
        haut = (h > milieu + 1.5) & (h < milieu + 7.0)
        if haut.sum() < 24:
            return ()
        i, j = np.round((x[haut] - x.min()) / PAS).astype(int), np.round((z[haut] - z.min()) / PAS).astype(int)
        grille = np.zeros((i.max() + 3, j.max() + 3), bool)
        grille[i, j] = True
        rangs, nb = ndimage.label(grille)
        qui = rangs[i, j]
        angle = self.directions(poly)[0]
        res = []
        for k in np.argsort(-np.bincount(qui, minlength=nb + 1)[1:])[:3] + 1:
            la = qui == k
            if not 24 <= la.sum() <= 900:
                continue
            nuage = rotate(shapely.multipoints(np.column_stack([x[haut][la], z[haut][la]])), -angle, origin=(0, 0))
            a, b, c, d = nuage.bounds
            plein = la.sum() * PAS * PAS / max((c - a + PAS) * (d - b + PAS), 0.1)
            if plein < 0.45 or min(c - a, d - b) < 1.2:
                continue
            forme = rotate(box(a, b, c, d), angle, origin=(0, 0)).intersection(poly.buffer(-0.5))
            if forme.geom_type == "Polygon" and forme.area > 4:
                res.append((forme, float(np.median(h[haut][la])) - milieu))
        return tuple(res)

    @staticmethod
    def pignons(poly, x, z, h, bas, monte):
        """Vrai si le faîte va jusqu'au mur des petits côtés : le bâtiment a des pignons, pas des croupes."""
        r = poly.minimum_rotated_rectangle
        c = list(r.exterior.coords)[:4] if r.geom_type == "Polygon" else None
        if c is None:
            return False
        if math.dist(c[0], c[1]) < math.dist(c[1], c[2]):
            c = c[1:] + c[:1]
        long, large = math.dist(c[0], c[1]), math.dist(c[1], c[2])
        ux, uz = (c[1][0] - c[0][0]) / max(long, 0.01), (c[1][1] - c[0][1]) / max(long, 0.01)
        m = r.centroid
        u, v = (x - m.x) * ux + (z - m.y) * uz, -(x - m.x) * uz + (z - m.y) * ux
        bout = h[(np.abs(v) < 0.16 * large) & (np.abs(u) > long / 2 - max(1.6, 0.12 * large)) & (np.abs(u) < long / 2 - 0.3)]
        if len(bout) < 3:
            return True
        return float(np.median(bout)) - bas > 0.62 * monte
