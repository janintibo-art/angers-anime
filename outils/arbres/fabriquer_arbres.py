"""Fabrique les arbres, les buissons, les massifs de fleurs et l'herbe, et peint la planche des feuillages.

Utilisation :  python3 outils/arbres/fabriquer_arbres.py donnees/arbres.bin textures/feuillages.png

Un arbre : un tronc et ses branches, des masses de feuillage pleines et bosselées, et par-dessus des bouquets de
feuilles, de petits carrés que shaders/toon_arbre.gdshader tourne vers l'œil et découpe d'après la planche. Trois
finesses : 0 un peu plus loin, 1 sur téléphone et Quest, 2 sur PC ; une à trois variantes par espèce (une seule à la finesse 0).
Puis deux silhouettes pour les milliers d'arbres du lointain : « loin » (86 triangles) et « horizon » (26). Et « ombre »,
ce qui porte l'ombre des arbres sur téléphone, sans être dessiné.

Ce que lit le shader :
  UV.x    0 le bois, 1 une masse de feuillage, 2 à 5 le coin d'un bouquet, 6 un brin d'herbe, 8 à 11 le coin d'une
          feuille qui tombe
  UV.y    pour un bouquet : la case de la planche, plus une nuance de 0 à 0,9 ; pour le bois : 0 écorce brune, 1 écorce claire, 2 sapin
  UV2     pour un bouquet : le décalage du coin, en mètres, à droite et en haut de l'œil ; pour le bois : tour et hauteur
  COLOR.a 1 : teinté arbre par arbre (le feuillage, les corolles) ; 0,9 : garde sa couleur (les feuilles d'un massif)
"""
import json
import math
import os
import struct
import sys

import numpy as np
import zstandard
from PIL import Image, ImageDraw, ImageFilter

TILLEUL, PLATANE, SAPIN, MENU, FLEUR, PETALES, HERBE, SEULE = range(8)      # les cases de la planche
V = np.array


def lin(hexa):
    c = V([(hexa >> 16) & 255, (hexa >> 8) & 255, hexa & 255]) / 255.0
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def unite(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


# ------------------------------------------------------------------ une boule faite de triangles
def icosphere(n):
    t = (1 + 5 ** 0.5) / 2
    s = unite(V([(-1, t, 0), (1, t, 0), (-1, -t, 0), (1, -t, 0), (0, -1, t), (0, 1, t), (0, -1, -t), (0, 1, -t), (t, 0, -1), (t, 0, 1), (-t, 0, -1), (-t, 0, 1)], float))
    f = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8),
         (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)]
    s = list(map(tuple, s))
    for _ in range(n):
        milieu, neuves = {}, []

        def entre(a, b):
            cle = (min(a, b), max(a, b))
            if cle not in milieu:
                m = unite(V(s[a]) + V(s[b]))
                milieu[cle] = len(s)
                s.append(tuple(m))
            return milieu[cle]
        for a, b, c in f:
            x, y, z = entre(a, b), entre(b, c), entre(c, a)
            neuves += [(a, x, z), (b, y, x), (c, z, y), (x, y, z)]
        f = neuves
    return V(s), V(f)


BOULES = [icosphere(n) for n in range(5)]


class Masse:
    """Une masse de feuillage : une boule écrasée, bosselée comme un chou-fleur, au dessous presque plat."""

    def __init__(self, centre, rayons, graine, bosses=10, force=0.26, plat=0.62):
        self.c, self.r, self.plat = V(centre, float), V(rayons, float), plat
        a = np.random.default_rng(graine)
        k = np.arange(bosses) + 0.5
        phi = np.arccos(1 - 1.72 * k / bosses)                # surtout sur le dessus
        tour = np.pi * (1 + 5 ** 0.5) * k + a.uniform(0, 6)
        d = np.stack([np.cos(tour) * np.sin(phi), np.cos(phi), np.sin(tour) * np.sin(phi)], 1)
        self.bosses = unite(d + a.normal(0, 0.16, d.shape))
        self.forces = force * a.uniform(0.6, 1.25, bosses)
        self.larges = a.uniform(0.34, 0.52, bosses)

    def rayon(self, d):
        ecart = np.arccos(np.clip(d @ self.bosses.T, -1, 1))
        r = 0.84 + (self.forces * np.exp(-(ecart / self.larges) ** 2)).max(1) * 1.15
        return r * np.where(d[:, 1] < 0, 1 - (1 - self.plat) * np.minimum(-d[:, 1] * 1.6, 1), 1)

    def points(self, d):
        return self.c + d * self.rayon(d)[:, None] * self.r

    def profondeur(self, p):
        """Plus de 1 dehors, moins de 1 dedans."""
        q = (p - self.c) / self.r
        n = np.linalg.norm(q, axis=1)
        return n / np.maximum(self.rayon(q / np.maximum(n, 1e-6)[:, None]), 1e-6)

    def surface(self, finesse):
        """Points, normales et triangles ; les normales viennent d'une boule très fine, pour un modelé doux."""
        d, f = BOULES[finesse]
        df, ff = BOULES[4]
        p = self.points(df)
        n = np.zeros_like(p)
        g = np.cross(p[ff[:, 1]] - p[ff[:, 0]], p[ff[:, 2]] - p[ff[:, 0]])
        for k in range(3):
            np.add.at(n, ff[:, k], g)
        n = unite(n)
        n *= np.sign((n * (p - self.c)).sum(1, keepdims=True))
        return p[:len(d)], n[:len(d)], f


class Maillage:
    def __init__(self):
        self.p, self.n, self.c, self.u2, self.u, self.i, self.nb = [], [], [], [], [], [], 0
        self.teintable = 1.0

    def ajouter(self, p, n, c, u, u2, f):
        """Les triangles tournent dans le sens des aiguilles d'une montre vus de face, comme Godot les veut."""
        p, n = np.asarray(p, float), np.asarray(n, float)
        f = np.asarray(f, int)
        if len(f) == 0:
            return
        g = np.cross(p[f[:, 1]] - p[f[:, 0]], p[f[:, 2]] - p[f[:, 0]])
        inverse = (g * (n[f[:, 0]] + n[f[:, 1]] + n[f[:, 2]])).sum(1) > 0
        f = np.where(inverse[:, None], f[:, [0, 2, 1]], f)
        self.brut(p, n, c, u, u2, f)

    def brut(self, p, n, c, u, u2, f):
        p = np.asarray(p, float)
        utiles, f = np.unique(f, return_inverse=True)
        f = f.reshape(-1, 3)
        k = len(p)
        large = lambda v, m: np.broadcast_to(np.asarray(v, float), (k, m))[utiles]
        self.p.append(p[utiles]); self.n.append(np.asarray(n, float)[utiles]); self.u.append(large(u, 2)); self.u2.append(large(u2, 2))
        self.c.append(np.concatenate([large(c, 3), np.full((len(utiles), 1), self.teintable)], 1))
        self.i.append(f + self.nb)
        self.nb += len(utiles)

    def triangles(self):
        return sum(len(i) for i in self.i)

    def octets(self):
        """La nappe que lit scripts/paquet.gd."""
        p, n, c, u2, u, i = (np.concatenate(v) for v in (self.p, self.n, self.c, self.u2, self.u, self.i))
        return struct.pack("<II", len(p), i.size) + b"".join(v.astype(np.float32).tobytes() for v in (p, n, c, u2, u)) + i.astype(np.int32).tobytes()

    # ---------------------------------------------------------------- le bois
    def bois(self, points, rayons, cotes, couleur, espece, evase=0.0):
        """Un tronc ou une branche : des anneaux qui suivent les points."""
        points, rayons = V(points, float), V(rayons, float)
        axes = unite(np.gradient(points, axis=0))
        a = np.arange(cotes + 1) / cotes * 2 * np.pi
        p, n, u2 = [], [], []
        x = unite(np.cross(axes[0], (0.13, 0.05, 1.0)))
        haut = 0.0
        for k in range(len(points)):
            x = unite(x - axes[k] * (x @ axes[k]))
            z = np.cross(axes[k], x)
            if k:
                haut += np.linalg.norm(points[k] - points[k - 1])
            rond = np.cos(a)[:, None] * x + np.sin(a)[:, None] * z
            r = rayons[k] * (1 + (evase * np.cos(3 * a + 0.7) if k == 0 else 0 * a))
            p.append(points[k] + rond * r[:, None]); n.append(rond)
            u2.append(np.stack([a / (2 * np.pi) * max(round(rayons.max() * 6.28 / 0.25), 1) * 0.25, np.full(cotes + 1, haut + points[0][1])], 1))
        f = []
        for k in range(len(points) - 1):
            for j in range(cotes):
                b = k * (cotes + 1) + j
                f += [(b, b + 1, b + cotes + 2), (b, b + cotes + 2, b + cotes + 1)]
        p = np.concatenate(p)
        ombre = 0.70 + 0.30 * np.clip(1.15 - np.concatenate(u2)[:, 1] / 5.5, 0, 1)      # plus sombre sous le feuillage
        self.ajouter(p, np.concatenate(n), lin(couleur) * ombre[:, None], (0.0, espece), np.concatenate(u2), f)

    # ---------------------------------------------------------------- le feuillage
    def houppier(self, masses, finesse, bouquets, taille, case, graine, penche=6.3, teinte=(1, 1, 1), avance=0.10, vers_haut=0.0):
        """Les masses pleines, sans ce qui est caché dans une voisine, puis les bouquets bien répartis dessus."""
        a = np.random.default_rng(graine)
        poids = V([np.prod(m.r) for m in masses])
        centre = (V([m.c for m in masses]) * poids[:, None]).sum(0) / poids.sum()
        demi = np.max([np.abs(m.c - centre) + m.r for m in masses], 0)
        teinte = V(teinte, float)

        def dehors(k, p, seuil):
            res = np.ones(len(p), bool)
            pres = np.full(len(p), 9.0)
            for j, m in enumerate(masses):
                if j != k:
                    q = m.profondeur(p)
                    res &= q > seuil
                    pres = np.minimum(pres, (q - 1) * m.r.mean())
            return res, pres

        def nuance(k, p, n):
            """Plus sombre dans les creux entre deux masses, et dessous."""
            _, pres = dehors(k, p, 0)
            creux = np.clip(pres / 0.40, 0, 1)
            dessous = np.clip((n[:, 1] + 0.75) / 0.9, 0, 1)
            return (0.66 + 0.34 * creux) * (0.76 + 0.24 * dessous)

        def modele(p, n):
            """L'arbre entier est une grosse boule, chaque masse une petite : la lumière suit les deux."""
            return unite(0.62 * n + 0.48 * unite((p - centre) / demi) + V([0, vers_haut, 0]))
        lieux = []
        for k, m in enumerate(masses):
            p, n, f = m.surface(finesse)
            visible, _ = dehors(k, p, 0.93)
            garde = visible[f].any(1)
            self.ajouter(p, modele(p, n), teinte * nuance(k, p, n)[:, None], (1.0, case), (0, 0), f[garde])
            p, n, _ = m.surface(3)
            visible, _ = dehors(k, p, 1.0)
            visible &= n[:, 1] > -0.80
            lieux += [(p[i], n[i], k) for i in np.flatnonzero(visible)]
        if not bouquets:
            return
        # Des places bien espacées : à chaque fois, le point le plus loin de ceux déjà pris.
        tous = V([q[0] for q in lieux])
        pris = [int(a.integers(len(tous)))]
        loin = np.linalg.norm(tous - tous[pris[0]], axis=1)
        while len(pris) < bouquets:
            pris.append(int(loin.argmax()))
            loin = np.minimum(loin, np.linalg.norm(tous - tous[pris[-1]], axis=1))
        for i in pris:
            p, n, k = lieux[i]
            self.bouquet(p + n * taille * avance, modele(p[None], n[None])[0], taille * a.uniform(0.82, 1.22), a.uniform(-penche / 2, penche / 2), case,
                         teinte * nuance(k, p[None], n[None])[0] * a.uniform(0.93, 1.07), a.uniform(0, 0.9))

    def bouquet(self, p, n, taille, angle, case, couleur, nuance, etire=1.0):
        h = taille / 2
        coins = V([(-h, -h * etire), (h, -h * etire), (h, h * etire), (-h, h * etire)])
        c, s = math.cos(angle), math.sin(angle)
        coins = coins @ V([(c, s), (-s, c)])
        k = len(coins)
        self.brut(np.repeat(V(p, float)[None], k, 0), np.repeat(V(n, float)[None], k, 0), couleur, np.stack([2.0 + np.arange(4), np.full(4, case + nuance)], 1), coins,
                  V([(0, 2, 1), (0, 3, 2)]))


# ------------------------------------------------------------------ les espèces
TILLEULS = [
    # Le bien rond, le penché qui pousse d'un côté, le haut à deux étages.
    ([(0, 0, 0), (0.02, 0.9, 0.01), (0.06, 1.9, -0.03), (0.02, 3.2, 0.02)], [0.27, 0.185, 0.155, 0.10],
     [((0.05, 4.05, 0), (1.55, 1.25, 1.5)), ((0.98, 3.15, 0.6), (1.15, 0.85, 1.1)), ((-1.05, 3.25, -0.45), (1.2, 0.9, 1.15)),
      ((-0.3, 2.95, 1.05), (0.95, 0.70, 0.95)), ((0.4, 3.3, -1.1), (1.0, 0.8, 0.95)), ((0.15, 4.95, 0.1), (1.0, 0.8, 1.0))]),
    ([(0, 0, 0), (0.08, 0.9, 0), (0.24, 1.9, 0.05), (0.55, 3.2, 0.1)], [0.27, 0.185, 0.155, 0.10],
     [((0.75, 4.05, 0.1), (1.55, 1.1, 1.4)), ((-0.8, 3.3, 0.35), (1.15, 0.8, 1.1)), ((1.75, 3.05, -0.45), (1.0, 0.72, 1.0)),
      ((0.35, 2.95, 1.25), (0.95, 0.70, 0.9)), ((0.15, 4.95, -0.3), (1.0, 0.75, 0.95)), ((-0.25, 3.25, -1.1), (1.0, 0.75, 0.9))]),
    ([(0, 0, 0), (-0.03, 0.9, 0), (0.0, 1.9, 0.05), (0.08, 3.6, 0.0)], [0.26, 0.18, 0.15, 0.10],
     [((0.1, 4.35, 0), (1.35, 1.05, 1.3)), ((1.1, 3.0, 0.2), (1.1, 0.68, 1.05)), ((-0.85, 3.1, 0.8), (1.1, 0.72, 1.0)),
      ((-0.35, 2.95, -1.1), (1.05, 0.68, 1.0)), ((0.5, 5.25, -0.2), (0.85, 0.75, 0.85)), ((-0.6, 4.75, 0.35), (0.85, 0.7, 0.8))]),
]
PLATANES = [
    ([(0, 0, 0), (0.03, 1.4, 0), (0.05, 3.2, 0.02), (0, 5.8, 0.05)], [0.40, 0.27, 0.23, 0.13],
     [((0, 7.45, 0), (2.25, 1.45, 2.2)), ((1.9, 6.5, 0.9), (1.6, 1.0, 1.55)), ((-1.8, 6.7, -1.0), (1.7, 1.1, 1.6)),
      ((-0.7, 6.2, 1.95), (1.45, 0.92, 1.4)), ((0.7, 6.35, -1.95), (1.45, 0.92, 1.4)), ((-0.3, 8.7, 0.5), (1.5, 0.95, 1.45))]),
    ([(0, 0, 0), (-0.06, 1.4, 0.03), (-0.02, 3.2, 0.10), (0.25, 5.8, 0.05)], [0.40, 0.27, 0.23, 0.13],
     [((0.6, 7.6, 0.1), (2.0, 1.35, 1.9)), ((2.35, 6.7, -0.5), (1.45, 0.9, 1.4)), ((-1.7, 6.3, 0.9), (1.75, 1.0, 1.65)),
      ((0.5, 6.1, 1.95), (1.4, 0.85, 1.3)), ((-0.7, 6.9, -1.75), (1.5, 0.95, 1.4)), ((0.0, 8.75, -0.3), (1.35, 0.9, 1.3))]),
    ([(0, 0, 0), (0.05, 1.4, -0.03), (0.0, 3.4, 0.0), (-0.1, 6.2, 0.0)], [0.38, 0.26, 0.22, 0.12],
     [((-0.1, 8.0, 0), (1.9, 1.45, 1.85)), ((1.5, 6.6, 0.6), (1.5, 0.95, 1.45)), ((-1.55, 6.35, -0.5), (1.55, 0.95, 1.5)),
      ((-0.35, 5.95, 1.6), (1.3, 0.85, 1.25)), ((0.45, 6.75, -1.6), (1.35, 0.9, 1.3)), ((0.35, 9.25, 0.2), (1.2, 0.85, 1.2))]),
]
CEDRE = ([(0, 0, 0), (0.05, 1.5, 0), (0.12, 3.6, 0.05), (0.05, 6.4, 0)], [0.34, 0.24, 0.17, 0.06],
         [((1.35, 2.75, 0.35), (1.55, 0.50, 1.15)), ((-1.25, 3.35, -0.45), (1.5, 0.50, 1.2)), ((0.1, 3.9, 1.35), (1.25, 0.46, 1.2)),
          ((0.75, 4.55, -0.8), (1.25, 0.46, 1.1)), ((-0.55, 5.35, 0.35), (1.15, 0.46, 1.05)), ((0.12, 6.35, 0), (0.9, 0.55, 0.9))])
CHENES = [
    # Le grand arbre des parcs et des bois : un tronc court, un houppier large qui descend bas.
    ([(0, 0, 0), (0.06, 1.7, 0.02), (0.0, 4.2, 0.06), (0.10, 8.4, 0.0)], [0.46, 0.33, 0.27, 0.13],
     [((0.1, 8.0, 0), (3.1, 2.3, 3.0)), ((2.6, 5.7, 0.8), (2.1, 1.55, 2.0)), ((-2.5, 6.0, -1.1), (2.2, 1.6, 2.1)),
      ((-0.9, 5.2, 2.6), (2.0, 1.45, 1.9)), ((0.9, 5.4, -2.6), (2.0, 1.45, 1.9)), ((0.2, 10.3, 0.1), (2.2, 1.6, 2.1)), ((0.4, 4.3, 0.5), (2.5, 1.5, 2.4))]),
    ([(0, 0, 0), (-0.10, 1.7, 0.05), (0.15, 4.2, 0.0), (0.45, 8.4, 0.1)], [0.46, 0.33, 0.27, 0.13],
     [((0.6, 8.3, 0.2), (2.8, 2.1, 2.7)), ((3.0, 6.5, -0.6), (1.9, 1.4, 1.8)), ((-2.2, 5.4, 0.9), (2.3, 1.5, 2.1)),
      ((1.0, 5.3, 2.5), (1.9, 1.4, 1.8)), ((-0.7, 6.4, -2.5), (2.1, 1.5, 1.9)), ((-0.4, 10.2, -0.4), (2.1, 1.7, 2.0)), ((0.0, 4.1, -0.4), (2.4, 1.4, 2.3))]),
]
# Le peuplier des bords de Loire : un fuseau de seize mètres.
PEUPLIER = ([(0, 0, 0), (0.02, 3.0, 0), (0.05, 8.0, 0.02), (0, 13.6, 0)], [0.30, 0.23, 0.16, 0.06],
            [((0, 8.6, 0), (1.75, 2.9, 1.7)), ((0.12, 5.4, 0.1), (1.55, 2.3, 1.5)), ((-0.1, 11.7, -0.1), (1.45, 2.5, 1.4)),
             ((0.85, 6.9, 0.5), (0.95, 1.7, 0.95)), ((-0.8, 9.9, -0.5), (0.9, 1.6, 0.9)), ((0.05, 14.1, 0.0), (0.9, 1.9, 0.9))])
# Par essence : son écorce (couleur, puis dessin dans le shader), la case de ses feuilles, puis le nombre et la taille
# des bouquets aux finesses 0, 1 et 2.
ALLURES = [
    (0x8A6A4E, 0, TILLEUL, ((9, 1.2), (62, 1.12), (230, 0.68))),
    (0xCFC6A8, 1, PLATANE, ((9, 1.55), (72, 1.50), (260, 0.92))),
    (0x7F5C42, 2, SAPIN, ((9, 1.2), (54, 0.95), (170, 0.62))),
    (0x7A5F49, 0, TILLEUL, ((11, 2.3), (84, 1.75), (290, 1.08))),
    (0xA99D8C, 1, TILLEUL, ((9, 1.7), (66, 1.30), (230, 0.82))),
]


def jusqu_au_coeur(tige, coeur):
    """Le tronc simplifié d'un arbre lointain : d'un seul jet, jusqu'au milieu de sa boule de feuilles. Le vrai s'arrête plus bas, où
    partent les branches ; sans elles, on verrait le ciel entre le bois et le feuillage."""
    return [tige[0], V([tige[-1][0], max(tige[-1][1], coeur), tige[-1][2]])]


def feuillu(modele, espece, finesse, graine):
    tige, rayons, masses = modele
    ecorce, bois, case_, bouquets = ALLURES[espece]
    nombre, taille = bouquets[finesse]
    m = Maillage()
    grandes = [Masse(c, r, graine * 17 + k, bosses=6 if espece == 2 else 9) for k, (c, r) in enumerate(masses)]
    tige = [V(p, float) for p in tige]
    if finesse == 0:
        m.bois(jusqu_au_coeur(tige, grandes[0].c[1]), [rayons[0] * 0.85, rayons[-1]], 3, ecorce, bois)
        m.houppier(grandes[:3], 1, nombre, taille, case_, graine)
        return m
    m.bois(tige, rayons, 7 if finesse == 1 else 11, ecorce, bois, 0.16)
    # Les branches partent du tronc et rejoignent le bas de chaque masse : on les voit sous le houppier.
    for k, g in enumerate(grandes[1:] if finesse == 2 else grandes[1:5]):
        t = 0.46 + 0.10 * k
        depart = V([0.08, g.c[1] - 0.35, 0.02]) if espece == 2 else tige[1] * (1 - t) + tige[-1] * t
        arrivee = g.c - V([0, g.r[1] * 0.25, 0])
        coude = depart * 0.45 + arrivee * 0.55 + V([0, -0.16 * np.linalg.norm(arrivee - depart), 0])
        pts = [depart, coude, arrivee] if finesse == 1 else [depart, depart * 0.6 + coude * 0.4 + V([0, -0.03, 0]), coude, coude * 0.45 + arrivee * 0.55 + V([0, -0.04, 0]), arrivee]
        r = rayons[-1] * (0.9 if espece == 2 else 0.80)
        m.bois(pts, np.linspace(r, r * 0.45, len(pts)), 4 if finesse == 1 else 6, ecorce, bois)
    allure = {"penche": 0.7, "vers_haut": 0.25} if espece == 2 else {}
    m.houppier(grandes, finesse, nombre, taille, case_, graine, **allure)
    return m


def silhouette(modele, espece, graine, finesse=1):
    """L'arbre vu de loin : une seule boule bosselée, qui remplit le houppier."""
    tige, rayons, masses = modele
    ecorce, bois, case_, _ = ALLURES[espece]
    m = Maillage()
    tige = [V(p, float) for p in tige]
    bas = np.min([V(c) - V(r) for c, r in masses], 0)
    haut = np.max([V(c) + V(r) for c, r in masses], 0)
    m.bois(jusqu_au_coeur(tige, (bas[1] + haut[1]) / 2), [rayons[0] * 0.85, rayons[-1]], 3, ecorce, bois)
    large = V([0.93, 0.98, 0.93]) * (1.0 if finesse else 1.10)          # vingt facettes rognent la boule : on l'élargit
    m.houppier([Masse((bas + haut) / 2 + V([0, 0.03 * (haut - bas)[1], 0]), (haut - bas) / 2 * large, graine, bosses=9, force=0.30, plat=0.72)], finesse, 0, 1.0,
               case_, graine)
    return m


def ombre(modele, espece, graine):
    """Ce qui fait l'ombre d'un arbre sur téléphone : son tronc et ses masses, à grosses facettes, jamais dessinés."""
    tige, rayons, masses = modele
    ecorce, bois, case_, _ = ALLURES[espece]
    m = Maillage()
    m.bois([V(p, float) for p in tige], rayons, 3, ecorce, bois)
    # Plus large d'un sixième : à la place des bouquets de feuilles, qui débordent des masses.
    m.houppier([Masse(c, V(r) * V([1.17, 1.0, 1.17]), graine * 17 + k, bosses=6 if espece == 2 else 9) for k, (c, r) in enumerate(masses)], 0, 0, 1.0, case_, graine)
    return m


def sapin(finesse, graine, haut=6.7, large=1.75, etages=7):
    """Des jupes de branches qui retombent, étage par étage ; aucune n'est tout à fait à sa place."""
    a = np.random.default_rng(graine)
    m = Maillage()
    m.bois([(0, 0, 0), (0.02, haut * 0.35, 0), (0, haut * 0.92, 0)], [0.21, 0.13, 0.03], [3, 6, 9][finesse], ALLURES[2][0], 2, 0.10)
    if finesse == 0:
        etages = min(etages, 4)
    cotes = [7, 9, 14][finesse]
    for k in range(etages):
        t = k / (etages - 1)
        y = 1.05 + t * (haut - 2.1)
        r = (large * (1 - t) ** 0.85 + 0.42) * a.uniform(0.90, 1.08)
        h = (haut - 1.05) / etages * (2.0 if finesse else 1.7)
        cx, cz = a.uniform(-0.06, 0.06, 2)
        angle = np.arange(cotes) / cotes * 2 * np.pi + a.uniform(0, 6)
        rr = r * (0.80 if finesse else 0.95) * a.uniform(0.86, 1.10, cotes)
        bas = np.stack([cx + np.cos(angle) * rr, np.full(cotes, y) - 0.10 * rr + a.uniform(-0.07, 0.07, cotes), cz + np.sin(angle) * rr], 1)
        pointe = V([[cx * 0.5, y + h, cz * 0.5]])
        fond = V([[cx, y + h * 0.10, cz]])
        p = np.concatenate([bas, pointe])
        cote = np.stack([np.cos(angle), np.full(cotes, 0.55), np.sin(angle)], 1)
        n = unite(np.concatenate([cote, [[0, 1, 0]]]))
        sombre = np.concatenate([np.full(cotes, 1.0), [0.66]])[:, None]
        m.ajouter(p, n, np.ones(3) * sombre, (1.0, SAPIN), (0, 0), [(i, (i + 1) % cotes, cotes) for i in range(cotes)])
        # Le dessous de la jupe, dans l'ombre.
        p = np.concatenate([bas, fond])
        m.ajouter(p, np.repeat(V([[0, -1.0, 0]]), cotes + 1, 0), np.full(3, 0.5), (1.0, SAPIN), (0, 0), [(i, (i + 1) % cotes, cotes) for i in range(cotes)] if finesse else [])
        nb = [0, max(4, round(9 * r / large)), max(7, round(20 * r / large))][finesse]
        taille = [0, 0.98, 0.66][finesse] * (0.55 + 0.45 * r / large)
        rangs = [(0.92, 0.0)] if finesse < 2 else [(0.95, 0.0), (0.62, 0.42)]
        for rayon, monte in rangs:
            for i in range(nb):
                b = i / nb * 2 * np.pi + a.uniform(-0.2, 0.2) + k
                q = V([cx + math.cos(b) * r * rayon, y + monte * h - 0.02 + a.uniform(-0.05, 0.05), cz + math.sin(b) * r * rayon])
                m.bouquet(q, unite(V([math.cos(b), 0.62, math.sin(b)])), taille * a.uniform(0.88, 1.15), a.uniform(-0.22, 0.22), SAPIN,
                          np.ones(3) * a.uniform(0.90, 1.05), a.uniform(0, 0.9))
    if finesse:
        m.bouquet((0, haut - 0.10, 0), (0, 1, 0), 0.62, 0.0, SAPIN, np.ones(3), 0.8, 1.25)
    return m


def buisson(finesse, variante):
    formes = [[((0, 0.42, 0), (0.68, 0.56, 0.66)), ((0.45, 0.32, 0.22), (0.46, 0.40, 0.46)), ((-0.40, 0.30, -0.22), (0.44, 0.38, 0.42))],
              [((0, 0.50, 0), (0.60, 0.64, 0.58)), ((0.38, 0.34, -0.28), (0.48, 0.42, 0.46)), ((-0.30, 0.36, 0.34), (0.44, 0.44, 0.44))],
              [((0.05, 0.34, 0), (0.86, 0.46, 0.62)), ((-0.42, 0.40, 0.15), (0.50, 0.46, 0.48)), ((0.50, 0.42, -0.08), (0.42, 0.40, 0.42))]][variante]
    m = Maillage()
    masses = [Masse(c, r, 300 + variante * 9 + k, bosses=7, plat=0.9) for k, (c, r) in enumerate(formes)]
    m.houppier(masses if finesse else masses[:2], 1 if finesse < 2 else 2, [0, 26, 90][finesse], [0, 0.50, 0.32][finesse], MENU, 40 + variante, avance=0.16)
    return m


def massif(finesse, variante):
    """Un massif de fleurs : une galette de feuilles, et des corolles que le jeu teinte (leur blanc est pur)."""
    a = np.random.default_rng(700 + variante)
    m = Maillage()
    m.teintable = 0.9
    vert = lin(0x5F9A4A)
    m.houppier([Masse((0, 0.10, 0), (0.58, 0.24, 0.58), 71 + variante, bosses=8, plat=0.9)], 1, [0, 14, 34][finesse], [0, 0.34, 0.24][finesse], MENU, 60 + variante, teinte=vert * 1.0)
    m.teintable = 1.0
    nb = [7, 13, 26][finesse]
    for k in range(nb):
        r = 0.50 * math.sqrt((k + 0.5) / nb)
        b = k * 2.39996 + variante
        q = V([math.cos(b) * r, 0.36 - 0.32 * r * r / 0.25 * 0.5 + a.uniform(0, 0.10), math.sin(b) * r])
        m.bouquet(q, unite(V([q[0], 0.7, q[2]])), a.uniform(0.17, 0.24) * (1.35 if finesse == 0 else 1.0), a.uniform(-0.5, 0.5), FLEUR, np.ones(3), a.uniform(0, 0.9))
    return m


def herbe(variante):
    """Une touffe d'herbe : des brins pliés, un triangle et un quadrilatère chacun, plus sombres au pied."""
    a = np.random.default_rng(900 + variante)
    m = Maillage()
    nb = [11, 9, 13][variante]
    haut = [0.30, 0.42, 0.22][variante]
    for k in range(nb):
        b = k / nb * 2 * np.pi + a.uniform(-0.4, 0.4)
        dehors = V([math.cos(b), 0, math.sin(b)])
        travers = V([-dehors[2], 0, dehors[0]])
        pied = dehors * a.uniform(0.02, 0.20)
        h = haut * a.uniform(0.65, 1.15)
        w = a.uniform(0.016, 0.027)
        coude = pied + dehors * h * 0.22 + V([0, h * 0.62, 0])
        bout = pied + dehors * h * a.uniform(0.45, 0.85) + V([0, h, 0])
        p = [pied - travers * w, pied + travers * w, coude + travers * w * 0.8, coude - travers * w * 0.8, bout]
        n = np.repeat(unite(dehors * 0.35 + V([0, 1, 0]))[None], 5, 0)
        c = V([0.62, 0.62, 0.92, 0.92, 1.18])[:, None] * np.ones(3)
        f = V([(0, 1, 2), (0, 2, 3), (3, 2, 4)])
        m.brut(p, n, c, (6.0, k % 3 * 0.3), np.stack([np.zeros(5), [p_[1] for p_ in p]], 1), f)
    return m


def paquerette(variante):
    """Trois ou quatre petites fleurs des champs sur leur tige."""
    a = np.random.default_rng(950 + variante)
    m = Maillage()
    vert = lin(0x6FA84E)
    for k in range(3 + variante):
        b = k * 2.2 + a.uniform(0, 1)
        q = V([math.cos(b) * a.uniform(0.05, 0.22), 0, math.sin(b) * a.uniform(0.05, 0.22)])
        h = a.uniform(0.13, 0.25)
        m.teintable = 0.9
        w = V([0.006, 0, 0.004])
        m.brut([q - w, q + w, q + V([0, h, 0])], np.repeat(V([[0, 1.0, 0]]), 3, 0), vert, (6.0, 0), [(0, 0), (0, 0), (0, h)], V([(0, 1, 2), (0, 2, 1)]))
        m.teintable = 1.0
        m.bouquet(q + V([0, h, 0]), (0, 1, 0), a.uniform(0.075, 0.10), a.uniform(-0.5, 0.5), FLEUR, np.ones(3), 0.4, 0.8)
    return m


def feuille_morte():
    """Une feuille couchée par terre."""
    m = Maillage()
    p = V([(-1, 0, 1), (1, 0, 1), (1, 0, -1), (-1, 0, -1)]) * 0.085
    m.brut(p, np.repeat(V([[0, 1.0, 0]]), 4, 0), np.ones(3), np.stack([2.0 + np.arange(4), np.full(4, SEULE + 0.4)], 1), (0, 0), V([(0, 2, 1), (0, 3, 2)]))
    return m


def feuille_volante():
    """Une feuille qui tombe d'un arbre en tournoyant : le shader calcule sa place."""
    m = Maillage()
    c = V([(-1, -1), (1, -1), (1, 1), (-1, 1)]) * 0.075
    m.brut(np.zeros((4, 3)), np.repeat(V([[0, 1.0, 0]]), 4, 0), np.ones(3), np.stack([8.0 + np.arange(4), np.full(4, SEULE + 0.4)], 1), c, V([(0, 2, 1), (0, 3, 2)]))
    return m


# ------------------------------------------------------------------ la planche des feuillages
CASE, FIN = 256, 1024


def feuille_ronde(l, w):
    t = np.linspace(0, 1, 15)
    demi = w * np.sin(np.pi * t ** 0.72) * (1 - 0.25 * t)
    return t * l, demi


def feuille_lobee(l, w):
    """Le platane : cinq pointes."""
    a = V([0, 14, 27, 46, 60, 84, 104, 132, 150, 180]) * np.pi / 180
    r = V([1.0, 0.62, 0.70, 0.98, 0.60, 0.62, 0.86, 0.46, 0.40, 0.30])
    x, y = np.cos(a) * r, np.sin(a) * r
    return (x + 0.30) / 1.30 * l, y * w


def poser(d_masque, d_ton, forme, pied, angle, ton):
    """Une feuille : la moitié d'en haut plus claire que l'autre, comme à la gouache."""
    t, demi = forme
    ca, sa = math.cos(angle), math.sin(angle)
    place = lambda x, y: (pied[0] + x * ca - y * sa, pied[1] + x * sa + y * ca)
    dessus = [place(x, -y) for x, y in zip(t, demi)]
    dessous = [place(x, y) for x, y in zip(t, demi)]
    if ca < 0:
        dessus, dessous = dessous, dessus
    nervure = [place(x, 0) for x in t]
    d_masque.polygon(dessus + dessous[::-1], fill=255)
    d_ton.polygon(dessus + dessous[::-1], fill=int(np.clip(ton - 26, 0, 255)))
    d_ton.polygon(dessus + nervure[::-1], fill=int(np.clip(ton + 26, 0, 255)))


def case(genre):
    a = np.random.default_rng(50 + genre)
    masque, ton = Image.new("L", (FIN, FIN), 0), Image.new("L", (FIN, FIN), 128)
    dm, dt = ImageDraw.Draw(masque), ImageDraw.Draw(ton)
    c = FIN / 2
    if genre in (TILLEUL, PLATANE, MENU, PETALES):
        nb, long_, large, forme = {TILLEUL: (46, 250, 92, feuille_ronde), PLATANE: (26, 330, 165, feuille_lobee), MENU: (74, 175, 58, feuille_ronde), PETALES: (90, 120, 62, feuille_ronde)}[genre]
        # Du bord vers le milieu : les feuilles du centre recouvrent les autres et sont plus claires.
        for k in range(nb):
            t = 1 - k / nb
            r = (FIN * 0.44 - long_ * 0.62) * math.sqrt(t) * a.uniform(0.86, 1.08)
            b = k * 2.39996 + a.uniform(-0.3, 0.3)
            l = long_ * a.uniform(0.82, 1.12)
            angle = b + a.uniform(-0.75, 0.75)
            pied = (c + math.cos(b) * r - math.cos(angle) * l * 0.36, c + math.sin(b) * r - math.sin(angle) * l * 0.36)
            poser(dm, dt, forme(l, large * a.uniform(0.85, 1.1)), pied, angle, 92 + 90 * (1 - t) + a.uniform(-24, 24))
    elif genre == SAPIN:
        # Un rameau qui retombe : des aiguilles serrées, plus longues vers le bas.
        for k in range(230):
            t = k / 230
            b = math.radians(90 + a.normal(0, 46))
            l = FIN * a.uniform(0.24, 0.40) * (1.12 - 0.35 * abs(math.degrees(b) - 90) / 90)
            pied = (c + a.normal(0, FIN * 0.115) + math.cos(b) * FIN * 0.05, FIN * 0.20 + a.uniform(0, FIN * 0.30))
            bout = (np.clip(pied[0] + math.cos(b) * l, 24, FIN - 24), min(pied[1] + math.sin(b) * l, FIN - 24))
            w = a.uniform(11, 19)
            n_ = (-math.sin(b) * w, math.cos(b) * w)
            poly = [(pied[0] - n_[0], pied[1] - n_[1]), (pied[0] + n_[0], pied[1] + n_[1]), bout]
            dm.polygon(poly, fill=255)
            dt.polygon(poly, fill=int(np.clip(176 - 92 * (pied[1] / FIN) / 0.5 + a.uniform(-34, 34) + 40 * t, 0, 255)))
        dm.ellipse((c - 150, 150, c + 150, 470), fill=255)
    elif genre == FLEUR:
        for k in range(5):
            b = math.radians(-90 + 72 * k)
            poser(dm, dt, (lambda t: (t * 400, 150 * np.sin(np.pi * t ** 1.35) ** 0.8))(np.linspace(0, 1, 17)), (c + math.cos(b) * 30, c + math.sin(b) * 30), b, 150)
        dt.ellipse((c - 105, c - 105, c + 105, c + 105), fill=255)          # le cœur : 255, le shader le fait jaune
        dm.ellipse((c - 105, c - 105, c + 105, c + 105), fill=255)
    elif genre == SEULE:
        poser(dm, dt, feuille_lobee(820, 400), (110, c), 0.0, 128)
    elif genre == HERBE:
        for k in range(40):
            x = FIN * (0.12 + 0.76 * k / 39) + a.uniform(-14, 14)
            h = FIN * a.uniform(0.45, 0.88)
            bout = (np.clip(x + a.normal(0, 95), 20, FIN - 20), FIN - 40 - h)
            dm.polygon([(x - 16, FIN - 30), (x + 16, FIN - 30), bout], fill=255)
            dt.polygon([(x - 16, FIN - 30), (x + 16, FIN - 30), bout], fill=int(a.uniform(70, 200)))
    net = np.asarray(masque) > 127
    # La distance au bord, en points de la case : 0,5 sur le trait, 0 ou 1 à six points de là.
    from scipy import ndimage
    d = ndimage.distance_transform_edt(net) - ndimage.distance_transform_edt(~net)
    d = np.clip(0.5 + d / (FIN / CASE) / 12.0, 0, 1)
    # Les nuances débordent des feuilles, sinon un liseré gris apparaîtrait au bord.
    _, (iy, ix) = ndimage.distance_transform_edt(~net, return_indices=True)
    t = np.asarray(ton)[iy, ix] / 255.0
    petit = lambda v: np.asarray(Image.fromarray((v * 255).astype(np.uint8)).resize((CASE, CASE), Image.BOX))
    return np.stack([petit(d), petit(t), petit(net.astype(float))], -1)


def planche(chemin):
    im = np.zeros((CASE * 2, CASE * 4, 3), np.uint8)
    for g in range(8):
        y, x = g // 4 * CASE, g % 4 * CASE
        im[y:y + CASE, x:x + CASE] = case(g)
    Image.fromarray(im).save(chemin)


def fabriquer():
    res = {}
    for f in range(3):
        for v in range(3 if f else 1):
            res[f"tilleul_{f}_{v}"] = feuillu(TILLEULS[v], 0, f, 11 + v)
            res[f"platane_{f}_{v}"] = feuillu(PLATANES[v], 1, f, 21 + v)
        for v in range(2 if f else 1):
            res[f"conifere_{f}_{v}"] = sapin(f, 41 + v, *[(6.7, 1.75, 7), (7.6, 1.35, 8)][v])
        res[f"conifere_{f}_2"] = feuillu(CEDRE, 2, f, 31)              # le cèdre, reconnaissable même au loin
        for v in range(2 if f else 1):
            res[f"chene_{f}_{v}"] = feuillu(CHENES[v], 3, f, 61 + v)
        res[f"peuplier_{f}_0"] = feuillu(PEUPLIER, 4, f, 71)
        for v in range(3 if f else 1):
            res[f"buisson_{f}_{v}"] = buisson(f, v)
            res[f"massif_{f}_{v}"] = massif(f, v)
    res["tilleul_loin_0"], res["platane_loin_0"] = silhouette(TILLEULS[0], 0, 11), silhouette(PLATANES[0], 1, 21)
    res["conifere_loin_0"], res["conifere_loin_2"] = sapin(0, 41), silhouette(CEDRE, 2, 31)
    res["chene_loin_0"], res["peuplier_loin_0"] = silhouette(CHENES[0], 3, 61), silhouette(PEUPLIER, 4, 71)
    for nom, modele, espece, graine in (("tilleul", TILLEULS[0], 0, 11), ("platane", PLATANES[0], 1, 21), ("chene", CHENES[0], 3, 61), ("peuplier", PEUPLIER, 4, 71)):
        res[nom + "_horizon_0"] = silhouette(modele, espece, graine, 0)
    res["conifere_horizon_0"], res["conifere_horizon_2"] = sapin(0, 41, etages=2), silhouette(CEDRE, 2, 31, 0)
    for v in range(3):
        res[f"tilleul_ombre_{v}"], res[f"platane_ombre_{v}"] = ombre(TILLEULS[v], 0, 11 + v), ombre(PLATANES[v], 1, 21 + v)
    for v in range(2):
        res[f"conifere_ombre_{v}"] = sapin(0, 41 + v, *[(6.7, 1.75, 7), (7.6, 1.35, 8)][v])
        res[f"chene_ombre_{v}"] = ombre(CHENES[v], 3, 61 + v)
    res["conifere_ombre_2"], res["peuplier_ombre_0"] = ombre(CEDRE, 2, 31), ombre(PEUPLIER, 4, 71)
    for v in range(3):
        res[f"herbe_{v}"] = herbe(v)
    res["paquerette_0"], res["paquerette_1"] = paquerette(0), paquerette(1)
    res["feuille_morte"], res["feuille_volante"] = feuille_morte(), feuille_volante()
    return res


if __name__ == "__main__":
    sortie, image = sys.argv[1:3]
    presse = zstandard.ZstdCompressor(level=19)
    corps, table = bytearray(), {"maillages": {}}
    for nom, m in fabriquer().items():
        brut = m.octets()
        petit = presse.compress(brut)
        table["maillages"][nom] = [len(corps), len(petit), len(brut)]
        corps += petit
        print(nom, m.triangles(), "triangles")
    t = json.dumps(table, separators=(",", ":")).encode()
    with open(sortie, "wb") as s:
        s.write(struct.pack("<I", len(t)) + t + corps)
    planche(image)
    print(os.path.getsize(sortie), "octets,", os.path.getsize(image), "octets")
