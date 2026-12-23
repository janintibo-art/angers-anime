"""Plante les vrais arbres (relever_arbres.py) dans la ville du jeu : lesquels, et où poser leur pied.

Le relevé montre la cime ; le tronc, lui, doit tomber hors des murs, des chaussées et des rails du jeu. Un arbre qui
gêne est écarté jusqu'au bord le plus proche, s'il n'est pas loin ; sinon on y renonce. Dans les bois, où les cimes se
touchent, on ne garde que les plus grands.

Un arbre du jeu : [x, z, taille, code, largeur]. La taille est une échelle verticale ; la largeur, en centièmes, la
corrige (100 : aussi large que son modèle) ; code = nuance (0 à 3) + 4 * (1 + espèce), espèce : 0 tilleul, 1 platane,
2 conifère, 3 chêne, 4 peuplier.
"""
import math

import numpy as np
import shapely
from scipy.spatial import cKDTree
from shapely.ops import unary_union
from shapely.strtree import STRtree

# Hauteur et rayon des modèles à l'échelle 1 (outils/arbres/fabriquer_arbres.py).
MODELES = ((5.9, 2.2), (9.8, 3.4), (7.4, 1.95), (11.9, 4.6), (16.0, 2.0))
TILLEUL, PLATANE, CONIFERE, CHENE, PEUPLIER = range(5)


class Obstacles:
    """Des formes où rien ne peut se poser. On ne les fond jamais toutes ensemble : seules comptent celles d'à côté."""

    def __init__(self, formes):
        self.formes = [f for f in formes if not f.is_empty]
        self.index = STRtree(self.formes or [shapely.Point(1e9, 1e9).buffer(0.1)])

    def autour(self, g, loin=0.0):
        qui = self.index.query(g, predicate="dwithin", distance=loin) if loin else self.index.query(g, predicate="intersects")
        return unary_union([self.formes[k] for k in qui]) if self.formes and len(qui) else None

    def degager(self, ligne):
        """La ligne, sans ce qui les traverse."""
        u = self.autour(ligne)
        return ligne if u is None else ligne.difference(u)

    def dedans(self, pts):
        """Pour chaque point, vrai s'il est dans une forme."""
        res = np.zeros(len(pts), bool)
        if self.formes and len(pts):
            res[self.index.query(shapely.points(pts), predicate="intersects")[0]] = True
        return res


class Planteur:
    def __init__(self, fichier, coniferes=None, peupliers=None):
        """`coniferes`, `peupliers` : les bois où l'IGN les a reconnus."""
        a = np.load(fichier)
        self.x, self.z, self.h, self.r, self.sombre = (np.asarray(a[k], np.float64) for k in ("x", "z", "h", "r", "sombre"))
        self.bas = np.column_stack([np.asarray(a[k], np.float64) for k in ("bx", "bz", "bh")])
        self.pts = np.column_stack([self.x, self.z])
        self.index = cKDTree(self.pts)
        self.serre = np.array([len(v) for v in self.index.query_ball_point(self.pts, 14.0)])     # combien d'arbres autour
        self.garde = self._eclaircir()
        self.resineux, self.peupliers = (shapely.contains_xy(g, self.x, self.z) if g is not None else np.zeros(len(self.x), bool) for g in (coniferes, peupliers))

    def _eclaircir(self):
        """Dans un bois, un arbre du jeu en vaut plusieurs : les plus grands d'abord, à bonne distance les uns des autres."""
        garde = np.ones(len(self.x), bool)
        ordre = np.argsort(-self.h)
        for k in ordre:
            if not garde[k]:
                continue
            n = self.serre[k]
            if n < 9:
                loin = 0.9 + 0.12 * self.h[k]                    # un arbre isolé ou d'alignement : tous sont gardés, ou presque
            else:
                loin = min(1.2 + 0.40 * self.h[k], 9.5) * min(1.0, 0.72 + 0.02 * n)
            for q in self.index.query_ball_point(self.pts[k], loin):
                if q != k and self.h[q] <= self.h[k]:
                    garde[q] = False
        return garde

    def dans(self, x0, z0, x1, z1):
        return np.nonzero(self.garde & (self.x >= x0) & (self.x < x1) & (self.z >= z0) & (self.z < z1))[0]

    def buissons(self, x0, z0, x1, z1):
        """Les buissons relevés d'un morceau de ville : (x, z, hauteur), les plus hauts d'abord."""
        b = self.bas
        b = b[(b[:, 0] >= x0) & (b[:, 0] < x1) & (b[:, 1] >= z0) & (b[:, 1] < z1)]
        return b[np.argsort(-b[:, 2])].tolist()

    def poser(self, qui, durs, passages=None):
        """Les arbres `qui`, leurs pieds hors de `durs` : [[x, z, taille, code, largeur]…].

        `passages` : là où marchent les passants, dont un tronc s'écarte. L'un et l'autre sont des Obstacles."""
        p = self.pts[qui].copy()
        reste = np.ones(len(qui), bool)
        for obstacles, marge in ((durs, 0.12), (passages, 0.05), (durs, 0.12)):
            if obstacles is None:
                continue
            for k in np.nonzero(obstacles.dedans(p) & reste)[0]:
                ici = shapely.Point(p[k])
                bord = obstacles.autour(ici, 4.0).boundary
                l = shapely.shortest_line(ici, bord)
                (ax, az), (bx, bz) = l.coords[0], l.coords[-1]
                d = math.dist((ax, az), (bx, bz))
                if math.dist((bx, bz), self.pts[qui[k]]) > min(1.4 + 0.45 * self.r[qui[k]], 3.6):
                    reste[k] = False                                 # la cime dépasse d'un mur : son pied est ailleurs
                    continue
                q = 1.0 + marge / max(d, 0.02)
                p[k] = (ax + (bx - ax) * q, az + (bz - az) * q)
        return [[round(float(p[k][0]), 2), round(float(p[k][1]), 2)] + self.modele(qui[k]) for k in np.nonzero(reste)[0]]

    def modele(self, n):
        """Le modèle qui ressemble le plus à l'arbre n : taille, code, largeur."""
        h, r = self.h[n] + 0.4, self.r[n]
        g = int(abs(self.x[n] * 4.0) * 7919 + abs(self.z[n] * 4.0) * 104729)
        tirage = (g >> 3) % 100
        bois = self.serre[n] >= 10
        # Une avenue ou un square est planté d'une même essence ; un arbre sur cinq fait à sa guise.
        coin = (int(self.x[n] // 90) * 73856093 ^ int(self.z[n] // 90) * 19349663) % 100
        gout = tirage if tirage % 5 == 0 else coin
        if self.resineux[n] and tirage < 85:
            espece = CONIFERE
        elif self.peupliers[n] and h > 5:
            espece = PEUPLIER
        elif not bois and 4.5 < h < 27 and (self.sombre[n] > 0.66 or (self.sombre[n] > 0.55 and tirage < 45)):
            espece = CONIFERE                                        # du ciel, un résineux est plus sombre que les autres
        elif h < 8.2:
            espece = TILLEUL
        elif bois:
            espece = CHENE if tirage < 88 else TILLEUL
        elif h < 11.5:
            espece = (PLATANE, TILLEUL, CHENE)[0 if gout < 40 else 1 if gout < 70 else 2]
        else:
            espece = PLATANE if gout < 55 else CHENE
        haut, large = MODELES[espece]
        taille = h / haut
        largeur = min(max(r / (large * taille), 0.62), 1.75 if espece == PEUPLIER else 1.45)
        return [round(taille, 2), (g >> 5) % 4 + 4 * (1 + espece), int(round(largeur * 20)) * 5]
