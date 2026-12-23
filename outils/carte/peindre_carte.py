"""La carte du royaume, peinte sur parchemin : les vrais toits, les vraies rues, les champs, l'eau et les arbres,
lavés de couleurs et cernés d'encre comme sur une carte ancienne.

    python3 peindre_carte.py centre.json sud.bin relief.bin segments.json[,…] dossier [--essai i_j,…]

  centre.json, sud.bin : la ville à plat, la même que celle qu'on pose sur le relief (outils/relief/poser_ville.py)
  segments.json        : les rues d'Overture, pour que les grandes voies restent lisibles de loin

Écrit dans le dossier : un carreau peint par carré de 800 m (à un mètre par point) et la vue d'ensemble, avec son cadre.
Le grain du papier n'est pas peint : le jeu l'ajoute (shaders/carte_sol.gdshader).
Dépendances : pip install numpy pillow shapely zstandard skia-python
"""
import json
import math
import os
import struct
import sys
from multiprocessing import Pool

import numpy as np
import shapely
import skia
import zstandard
from PIL import Image
from shapely.ops import unary_union

ICI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(ICI, "..", "relief"))
sys.path.insert(0, os.path.join(ICI, "..", "interface"))
import droleries  # noqa: E402
import plat  # noqa: E402

# Ce que couvre la carte, en mètres, et le bord de papier autour de la vue d'ensemble.
X0, Z0, LARGE, HAUT = -1600.0, -800.0, 4800.0, 9600.0
CARREAU = 800.0
MARGE = 500.0
FINESSE = 1.0            # points par mètre, de près
LOIN = 0.25              # la même chose pour la vue d'ensemble
FOIS = 2                 # on peint deux fois plus grand, puis on réduit

ENCRE = (74, 52, 38)
PAPIER = (240, 226, 192)
EAU, EAU_BORD = (164, 199, 200), (88, 128, 138)
RUE, TROTTOIR, PLACE = (253, 246, 226), (244, 231, 201), (250, 236, 206)
COUR = (236, 219, 184)
CHAUSSEES, PLACES = {0x707688}, {0xE4D9C6, 0xF7F4EC}
TROTTOIRS, COURS = {0xD9CDB8}, {0xCBC6BC, 0xBEBAB0, 0x7C8292, 0xC8C3BA, 0xCFC8B6, 0xCDBB98}
CHEMINS = {0xCDB78C, 0xEEDDA8, 0xE6CF9C}
# Ce qui ne se dessine pas : bandes blanches, dalles, plaques des tombes, mobilier.
RIEN = {0xF4F1E8, 0xF0ECE2, 0xF1ECE0, 0xF7F5EE, 0xC9B79C, 0xD8CCB2, 0xCFC6B6, 0x7E7A80, 0x4E5464, 0x8A8F9C}
RAILS = {0xBDB1A2}
BOIS = {0x6FA850, 0xA9C06C, 0x86B858}
CHAMP = 56
# Les grandes voies de la vue d'ensemble : largeur en mètres, dorée ou non.
VOIES = {"motorway": (26, 2), "trunk": (24, 2), "primary": (22, 1), "secondary": (18, 1), "tertiary": (13, 0), "residential": (6, 0),
         "living_street": (6, 0), "unclassified": (6, 0), "pedestrian": (7, 0)}


def rvb(c):
    return np.array([c >> 16 & 255, c >> 8 & 255, c & 255], float)


def tuile(c, force):
    """La couleur d'un toit sur la carte : l'ardoise y tire sur le bleu clair, la tuile sur la brique."""
    r, v, b = rvb(c)
    if b > r + 6:
        return tuple(int(x) for x in np.array([158, 156, 168]) * (0.90 + 0.22 * (r / 255.0)))
    return lavis(c, force)


def lavis(c, force=0.62):
    """Une couleur du jeu passée à l'eau sur le parchemin."""
    v = rvb(c) if isinstance(c, int) else np.array(c, float)
    gris = v @ [0.3, 0.59, 0.11]
    v = gris + (v - gris) * 0.80
    v = v * np.array([1.02, 0.98, 0.86])
    v = np.array(PAPIER) * (1 - force) + np.minimum(v, 255) * force
    return tuple(int(round(min(max(x, 0), 255))) for x in v)


def peinture(c, a=255, trait=None, **plus):
    p = skia.Paint(AntiAlias=True, Color=skia.Color(*c, a), **plus)
    if trait is not None:
        p.setStyle(skia.Paint.kStroke_Style)
        p.setStrokeWidth(trait)
        p.setStrokeJoin(skia.Paint.kRound_Join)
        p.setStrokeCap(skia.Paint.kRound_Cap)
    return p


def chemin(anneaux):
    p = skia.Path()
    p.setFillType(skia.PathFillType.kEvenOdd)
    for a in anneaux:
        p.addPoly([skia.Point(x, z) for x, z in zip(a[0::2], a[1::2])], True)
    return p


def de_forme(g):
    p = skia.Path()
    p.setFillType(skia.PathFillType.kEvenOdd)
    for m in plat.morceaux(g):
        for a in (m.exterior, *m.interiors):
            p.addPoly([skia.Point(float(x), float(z)) for x, z in a.coords[:-1]], True)
    return p


def ligne(p, pts, ferme=False):
    p.addPoly([skia.Point(float(x), float(z)) for x, z in pts], ferme)


# --- Ce qu'il faut peindre ---------------------------------------------------------------------------------

class Ville:
    def __init__(self, centre, sud, relief, segments):
        c, s = plat.lire_centre(centre), plat.Sud(sud)
        pres = [c] + [s.lire("carres", k) for k in s.table["carres"]]
        self.sols, self.bati, self.toits, self.arbres = [], [], [], []
        eaux = []
        for d in pres:
            for p in d["prismes"]:
                if p[0] == "e":
                    eaux.append(plat.polygone(p[4]))
                elif p[0] == "s" and p[1] not in RIEN:
                    self.sols.append((p[4], p[1], p[3], p[6] if len(p) > 6 else 0, False))
                elif p[0] == "b" and p[3] - p[2] > 1.9 and p[2] < 4.0:
                    self.bati.append((p[4], p[1], p[3], False))
            for t in d.get("toitures", []):
                self.toits.append((t[0], np.array(t[4], float).reshape(-1, 3), np.array(t[5], int).reshape(-1, 3), t[2]))
            self.arbres += [(a[0], a[1], a[2], a[3] if len(a) > 3 else 0) for a in d.get("arbres", [])]
        # Le reste du monde, vu de loin : le même dessin, à demi effacé.
        zone = shapely.union_all([plat.CENTRE, shapely.box(s.table["x0"], s.table["z0"], s.table["x0"] + s.table["colonnes"] * plat.COTE,
                                                           s.table["z0"] + s.table["rangs"] * plat.COTE)])
        self.zone = zone
        for k in s.table["loin"]:
            d = s.lire("loin", k)
            for q in d["s"]:
                g = plat.polygone(q[2])
                if q[0] == 0x4FA6DC:
                    eaux.append(g.buffer(0.6))
                    continue
                g = g.difference(zone)
                for m in plat.morceaux(g):
                    if m.area > 20:
                        self.sols.append(([[v for xy in a.coords[:-1] for v in xy] for a in (m.exterior, *m.interiors)], q[0], q[1] * 0.001 - 1, 0, True))
            i, j = (int(v) for v in k.split("_"))
            ox, oz = s.table["x0"] + i * plat.COTE, s.table["z0"] + j * plat.COTE
            for b in d.get("b", []):
                x, z, u, v, angle = ox + b[0] * 0.1, oz + b[1] * 0.1, b[2] * 0.1, b[3] * 0.1, math.radians(b[4])
                if zone.contains(shapely.Point(x, z)):
                    continue
                e, f = np.array([math.cos(angle), math.sin(angle)]) * u, np.array([-math.sin(angle), math.cos(angle)]) * v
                coins = [np.array([x, z]) + w for w in (-e - f, e - f, e + f, -e + f)]
                self.bati.append(([[float(n) for q in coins for n in q]], b[8], b[5] * 0.1, True))
        self.sols.sort(key=lambda q: q[2])
        self.eau = unary_union([g.buffer(0.35) for g in eaux]).simplify(0.25)
        self.eau = unary_union([g for g in plat.morceaux(self.eau) if g.area > 25])
        shapely.prepare(self.eau)
        self.vagues = [(r, a, shapely.boundary(self.eau.buffer(-r).simplify(0.4))) for r, a in ((3.2, 150), (7.0, 110), (12.0, 80), (18.5, 58), (27.0, 40), (38.0, 28))]
        self.rails = [np.array(l, float).reshape(-1, 2) for d in pres for l in self._lignes(d, "rail")]
        self.voies = lire_voies(segments)
        self.boites()
        self.relief = Relief(relief)

    @staticmethod
    def _lignes(d, sorte):
        l = d.get("lignes") or {}
        return l.get(sorte, []) if isinstance(l, dict) else []

    def boites(self):
        def b(a):
            return np.array([[min(q[0][0::2]), min(q[0][1::2]), max(q[0][0::2]), max(q[0][1::2])] for q in a]) if a else np.zeros((0, 4))
        self.b_sols = b([q[0] for q in self.sols])
        self.b_bati = b([q[0] for q in self.bati])
        self.b_toits = np.array([[*q[1][:, :2].min(0), *q[1][:, :2].max(0)] for q in self.toits])
        self.p_arbres = np.array([q[:3] for q in self.arbres], float)


def lire_voies(fichiers):
    """Les rues d'Overture, en mètres : [classe, points, nom]."""
    mx, mz = 111320 * math.cos(math.radians(47.4705)), 110950.0
    res, vus = [], set()
    for f in fichiers:
        with open(f, encoding="utf-8") as g:
            for s in json.load(g):
                if s["id"] in vus:
                    continue
                vus.add(s["id"])
                g_ = s.get("geometry") or s.get("wkt")
                l = shapely.from_wkt(g_) if isinstance(g_, str) else shapely.geometry.shape(g_)
                p = shapely.get_coordinates(l)
                nom = (s.get("names") or {}).get("primary")
                res.append((s["class"], np.stack([(p[:, 0] + 0.556) * mx, -(p[:, 1] - 47.4705) * mz], -1), nom, s["subtype"]))
    return res


class Relief:
    """Les altitudes du jeu, l'ombre qu'elles font et la pente."""

    def __init__(self, chemin_):
        with open(chemin_, "rb") as f:
            o = f.read()
        n = struct.unpack("<I", o[:4])[0]
        t = json.loads(o[4:4 + n])
        a, l, brut = t["grille"][""]
        h = np.frombuffer(zstandard.ZstdDecompressor().decompress(o[4 + n + a:4 + n + a + l], max_output_size=brut), "<f4")
        self.h = h.reshape(t["rangs"], t["colonnes"])
        self.x0, self.z0, self.pas = t["x0"], t["z0"], t["pas"]
        gz, gx = np.gradient(np.maximum(self.h, 0.0), self.pas)          # le lit des rivières ne fait pas d'ombre
        self.gx, self.gz = gx, gz
        k = 2.6
        n = np.stack([-gx * k, np.ones_like(gx), -gz * k], -1)
        n /= np.linalg.norm(n, axis=-1, keepdims=True)
        soleil = np.array([-0.55, 0.72, -0.42]) / np.linalg.norm([-0.55, 0.72, -0.42])
        self.ombre = np.clip(1.0 + (n @ soleil - soleil[1]) * 0.95, 0.62, 1.12)
        # Au bord des relevés, l'ombre s'efface : la carte continue sans marche.
        lignes, colonnes = self.h.shape
        v, u = np.minimum(np.arange(lignes), np.arange(lignes)[::-1]), np.minimum(np.arange(colonnes), np.arange(colonnes)[::-1])
        bord = np.clip(np.minimum(v[:, None], u[None, :]) / 60.0, 0, 1)
        self.ombre = 1.0 + (self.ombre - 1.0) * bord

    def image(self):
        """L'ombre du relief à multiplier : 1 vaut 224."""
        return np.clip(self.ombre * 224, 0, 255).astype(np.uint8)


V = None


# --- Le pinceau -----------------------------------------------------------------------------------------------

def hasard(*v):
    n = 2166136261
    for x in v:
        n = ((n ^ (int(x) & 0xFFFFFFFF)) * 16777619) & 0xFFFFFFFF
    n ^= n >> 15
    n = (n * 0x2C1B3C6D) & 0xFFFFFFFF
    return ((n ^ (n >> 12)) & 0xFFFF) / 65535.0


def rangs(c, g, sens, pas, epaisseur, teinte, a, pointille=None):
    """Des traits parallèles dans une forme : les sillons, la vigne."""
    b = g.getBounds()
    cx, cz, r = b.centerX(), b.centerY(), math.hypot(b.width(), b.height()) / 2 + pas
    ux, uz = math.cos(sens), math.sin(sens)
    # Les rangs passent toujours aux mêmes endroits, d'un carreau de la carte à l'autre.
    d0 = -cx * uz + cz * ux
    p = skia.Path()
    k = math.floor((d0 - r) / pas)
    while k * pas < d0 + r:
        d = k * pas
        le_long = cx * ux + cz * uz
        x, z = ux * le_long - uz * d, uz * le_long + ux * d
        p.moveTo(x - ux * r, z - uz * r)
        p.lineTo(x + ux * r, z + uz * r)
        k += 1
    pinceau = peinture(teinte, a, epaisseur)
    if pointille:
        pinceau.setPathEffect(skia.DashPathEffect.Make(pointille, 0))
    c.save()
    c.clipPath(g, True)
    c.drawPath(p, pinceau)
    c.restore()


def bosquet(c, x, z, r, sorte, gros, voile):
    """Un arbre vu d'en haut, un peu de côté : son ombre, sa boule, son cerne."""
    vert = [(126, 152, 92), (112, 142, 88), (138, 158, 96), (104, 134, 92), (146, 160, 90)][int(hasard(x * 10, z * 10) * 4.99)]
    c.drawCircle(x + r * 0.32, z + r * 0.36, r, peinture(ENCRE, 60 // voile))
    c.drawCircle(x, z, r, peinture(vert, 255 // voile))
    c.drawCircle(x - r * 0.26, z - r * 0.30, r * 0.52, peinture((176, 188, 124), 130 // voile))
    if r > 0.9 * gros:
        c.drawCircle(x, z, r, peinture((66, 72, 42), 190 // voile, 0.42 * gros))


def peindre(x0, z0, x1, z1, e, gros=1.0):
    """La carte entre ces bornes, à `e` points par mètre. `gros` : de combien grossir les traits et les signes."""
    marge = 12.0 * gros
    l, h = round((x1 - x0) * e), round((z1 - z0) * e)
    s = skia.Surface(l, h)
    c = s.getCanvas()
    c.clear(skia.Color(*PAPIER))
    c.scale(e, e)
    c.translate(-x0, -z0)
    dans = lambda b: np.flatnonzero((b[:, 2] > x0 - marge) & (b[:, 0] < x1 + marge) & (b[:, 3] > z0 - marge) & (b[:, 1] < z1 + marge))
    loin = gros > 2

    # Les sols, du plus bas au plus haut.
    for i in dans(V.b_sols):
        anneaux, teinte, _, style, hors = V.sols[i]
        g = chemin(anneaux)
        a = 255
        if teinte in CHAUSSEES:
            if hors:
                c.drawPath(g, peinture(RUE, a))
            continue
        if teinte in TROTTOIRS:
            c.drawPath(g, peinture(TROTTOIR, a))
        elif teinte in PLACES:
            c.drawPath(g, peinture(PLACE, a))
            if not loin:
                rangs(c, g, 0.6, 4.0, 0.25, ENCRE, 26)
                rangs(c, g, 0.6 + math.pi / 2, 4.0, 0.25, ENCRE, 26)
        elif teinte in COURS:
            c.drawPath(g, peinture(COUR, a))
        elif teinte in CHEMINS:
            c.drawPath(g, peinture((233, 212, 164), a))
            if not loin:
                c.drawPath(g, peinture(ENCRE, 70, 0.3))
        elif teinte in RAILS:
            c.drawPath(g, peinture((214, 202, 180), a))
        elif teinte in BOIS:
            c.drawPath(g, peinture(lavis(teinte, 0.66), a))
        else:
            c.drawPath(g, peinture(lavis(teinte, 0.52), a))
            if style & 255 == CHAMP or (hors and hasard(anneaux[0][0], anneaux[0][1]) < 0.6):
                sorte = style // 32768 if not hors else int(hasard(anneaux[0][1], 3) * 7)
                sens = (style // 256 % 128) * math.pi / 128 if not hors else hasard(anneaux[0][0], 7) * math.pi
                if sorte == 5:
                    rangs(c, g, sens, 5.0 * max(1, gros * 0.7), 1.5 * max(1, gros * 0.6), (118, 132, 74), 170 if not hors else 80, [2.2 * gros, 1.6 * gros])
                elif sorte != 4 and sorte != 7:
                    rangs(c, g, sens, 5.0 * max(1, gros * 0.8), 0.5 * gros, (120, 98, 52), 88 if not hors else 44)
            if not loin:
                c.drawPath(g, peinture(ENCRE, 40, 0.35))

    # L'eau, plus foncée le long des rives, et ses vagues qui suivent le bord.
    fenetre = shapely.box(x0 - marge, z0 - marge, x1 + marge, z1 + marge)
    eau = V.eau.intersection(fenetre.buffer(60))
    if not eau.is_empty:
        g = de_forme(eau)
        c.drawPath(g, peinture(EAU))
        c.save()
        c.clipPath(g, True)
        for k in range(5):
            c.drawPath(g, peinture(EAU_BORD, 26, (3.0 + 5.0 * k) * max(1.0, gros * 0.55)))
        c.restore()
        for r, a, v in V.vagues:
            if loin and r < 6:
                continue
            p = skia.Path()
            for q in plat.traits(v.intersection(fenetre)):
                ligne(p, q.coords)
            pinceau = peinture((70, 112, 124), a, 0.55 * max(1.0, gros * 0.6))
            pinceau.setPathEffect(skia.PathEffect.MakeCompose(skia.CornerPathEffect.Make(6.0), skia.DashPathEffect.Make([26 * gros, 7 * gros, 9 * gros, 11 * gros], r * 7)))
            c.drawPath(p, pinceau)
        c.drawPath(g, peinture((58, 84, 92), 235, 0.9 * max(1.0, gros * 0.55)))

    # Les rues : leur bord, puis leur lit.
    if loin:
        for fond in (True, False):
            for classe, pts, _, sorte in V.voies:
                if sorte != "road" or classe not in VOIES:
                    continue
                w, rang = VOIES[classe]
                p = skia.Path()
                ligne(p, pts)
                if fond:
                    c.drawPath(p, peinture(ENCRE, 200 if w > 8 else 70, w + 7))
                else:
                    c.drawPath(p, peinture([RUE, (246, 214, 138), (236, 176, 108)][rang], 255, w))
    else:
        rues = [chemin(V.sols[i][0]) for i in dans(V.b_sols) if V.sols[i][1] in CHAUSSEES and not V.sols[i][4]]
        for g in rues:
            c.drawPath(g, peinture(ENCRE, 120, 1.0))
        for g in rues:
            c.drawPath(g, peinture(RUE))
    # Les rails : une ligne noire et ses traverses.
    for classe, pts, _, sorte in V.voies:
        if sorte != "rail" or classe != "standard_gauge":
            continue
        p = skia.Path()
        ligne(p, pts)
        c.drawPath(p, peinture((84, 70, 62), 215, 0.8 * max(1.0, gros * 0.8)))
        t = peinture((84, 70, 62), 190, 3.6 * max(1.0, gros * 0.8), StrokeCap=skia.Paint.kButt_Cap)
        t.setStrokeCap(skia.Paint.kButt_Cap)
        t.setPathEffect(skia.DashPathEffect.Make([0.8 * gros, 5.2 * gros], 0))
        c.drawPath(p, t)

    # Les maisons : l'ombre portée, l'emprise, puis les vrais pans des toits.
    ici = dans(V.b_bati)
    ombre = skia.Path()
    for i in ici:
        anneaux, _, haut, _ = V.bati[i]
        d = min(haut * 0.42, 9.0) * (1.0 if not loin else 1.3)
        g = chemin(anneaux)
        ombre.addPath(g, d * 0.75, d)
        ombre.addPath(g, d * 0.38, d * 0.5)
    ombre.setFillType(skia.PathFillType.kWinding)
    c.saveLayerAlpha(None, 74)
    c.drawPath(ombre, peinture((60, 44, 52)))
    c.restore()
    murs = {}
    for i in ici:
        anneaux, teinte, haut, hors = V.bati[i]
        g = chemin(anneaux)
        if not loin:
            c.drawPath(g, peinture(ENCRE, 235, 1.1))
        murs.setdefault((teinte, hors), []).append(g)
    for (teinte, hors), gs in murs.items():
        fond = (206, 176, 156) if hors else tuple(int(v * 0.97) for v in lavis(teinte, 0.40))
        p = peinture(fond if not loin else (200, 144, 122))
        for g in gs:
            c.drawPath(g, p)
    if loin:
        for i in dans(V.b_toits):
            teinte, pts, tri, _ = V.toits[i]
            g = skia.Path()
            for k in tri:
                g.addPoly([skia.Point(*[float(v) for v in pts[q, :2]]) for q in k], True)
            r, _, b = rvb(teinte)
            c.drawPath(g, peinture((190, 142, 132) if b > r + 6 else (212, 146, 108), 255, 0.8))
            c.drawPath(g, peinture((190, 142, 132) if b > r + 6 else (212, 146, 108)))
        return s, None
    # Les pans : clairs vers le nord-ouest, sombres vers le sud-est.
    c.save()
    jour = np.array([-0.52, -0.40, 0.76])
    for i in dans(V.b_toits):
        teinte, pts, tri, _ = V.toits[i]
        base = np.array(tuile(teinte, 0.72), float)
        a, b, d = pts[tri[:, 0]], pts[tri[:, 1]], pts[tri[:, 2]]
        n = np.cross(b - a, d - a)
        n *= np.where(n[:, 2:3] < 0, -1, 1)
        n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
        t = np.clip(0.50 + 0.62 * (n @ jour), 0.42, 1.2)
        pans = {}
        for k in range(len(tri)):
            pans.setdefault(tuple(np.round(n[k] * 12).astype(int)), []).append(k)
        for lot in pans.values():
            g = skia.Path()
            for k in lot:
                g.addPoly([skia.Point(*[float(v) for v in q[:2]]) for q in (a[k], b[k], d[k])], True)
            g.setFillType(skia.PathFillType.kWinding)
            teinte_pan = tuple(int(min(255, v)) for v in base * float(t[lot[0]]))
            c.drawPath(g, peinture(teinte_pan, 255, 0.25))
            c.drawPath(g, peinture(teinte_pan))
        # Le faîte et les arêtes.
        aretes = {}
        for k in range(len(tri)):
            for u, v in ((0, 1), (1, 2), (2, 0)):
                aretes.setdefault(tuple(sorted((int(tri[k, u]), int(tri[k, v])))), []).append(k)
        g = skia.Path()
        for (u, v), lot in aretes.items():
            if len(lot) == 1 or n[lot[0]] @ n[lot[1]] < 0.93:
                g.moveTo(float(pts[u, 0]), float(pts[u, 1]))
                g.lineTo(float(pts[v, 0]), float(pts[v, 1]))
        c.drawPath(g, peinture(ENCRE, 150, 0.42))
    c.restore()

    # Les arbres, du nord au sud : chacun est posé devant le précédent.
    p = V.p_arbres
    ici = np.flatnonzero((p[:, 0] > x0 - marge) & (p[:, 0] < x1 + marge) & (p[:, 1] > z0 - marge) & (p[:, 1] < z1 + marge))
    for i in ici[np.argsort(p[ici, 1])]:
        bosquet(c, p[i, 0], p[i, 1], float(np.clip(p[i, 2] * 1.25, 1.3, 5.5)), 0, gros, 1)
    return s, None


def ombrer(img, x0, z0, e):
    """Le relief : une ombre légère, posée d'un seul coup."""
    r = V.relief
    h, l = img.shape[:2]
    o = Image.fromarray(r.image())
    # La fenêtre dans la grille des altitudes.
    bas = lambda v, o_: (v - o_) / r.pas + 0.5
    boite = (bas(x0, r.x0), bas(z0, r.z0), bas(x0 + l / e, r.x0), bas(z0 + h / e, r.z0))
    o = o.transform((l, h), Image.EXTENT, boite, Image.BICUBIC, fillcolor=224)
    f = np.asarray(o, np.uint16)[..., None]
    return np.minimum(img.astype(np.uint16) * f // 224, 255).astype(np.uint8)


def voiler(img, x0, z0, e):
    """Hors des quartiers où l'on peut aller, le dessin s'efface peu à peu : le peintre n'y est jamais allé."""
    h, l = img.shape[:2]
    pas = 10.0
    gx, gz = np.meshgrid(np.arange(x0, x0 + l / e + pas, pas), np.arange(z0, z0 + h / e + pas, pas))
    d = shapely.distance(V.zone, shapely.points(gx, gz))
    v = np.clip(d / 650.0, 0, 1)
    v = np.where(d > 0, 0.16 + 0.74 * v * v * (3 - 2 * v), 0.0)
    if v.max() == 0:
        return img
    v = Image.fromarray((v * 255).astype(np.uint8)).transform((l, h), Image.EXTENT, (0.5, 0.5, 0.5 + l / e / pas, 0.5 + h / e / pas), Image.BILINEAR)
    v = np.asarray(v, np.uint16)[..., None]
    return ((img.astype(np.uint16) * (255 - v) + np.array(PAPIER, np.uint16) * v) // 255).astype(np.uint8)


# --- Ce que le peintre a ajouté ---------------------------------------------------------------------------------

# Les drôleries, là où il n'y a rien : nom, x, z, taille en mètres, retournée, penchée.
SUR_LA_CARTE = [("silure", 130, 6150, 440, False, -8), ("gabare", 1840, 5600, 420, False, 0), ("silure", 2960, 5440, 340, True, 8), ("gabare", -1010, 330, 340, False, 0),
                ("dragon", -1210, 7650, 700, False, 0), ("vache", -760, 5870, 400, True, 0), ("mouton", 1350, 6080, 400, False, 0), ("escargot", -1210, 3560, 640, False, 0),
                ("lapin", 2790, 6900, 560, False, 0), ("tram", 2420, 420, 720, False, 0), ("vache", -760, 6700, 360, False, 0), ("rose", -1290, -120, 760, False, 0)]
ECRITS = [("Ici dorment les dragons", -1210, 8060, 105, 0), ("vers Nantes", -1330, 5130, 88, -4), ("(déconseillé)", -1330, 5225, 66, -4),
          ("vers Paris, à ce qu'on dit", 2700, 70, 92, 0), ("vers Cholet", 1080, 8690, 92, 0), ("(prévoir un mouchoir)", 1080, 8775, 66, 0),
          ("Tram Z", 2420, 840, 100, 0), ("quand il y en a", 2420, 930, 66, 0)]


def police(nom, taille):
    return skia.Font(skia.Typeface.MakeFromFile(os.path.join(ICI, "..", "..", "interface", nom)), taille)


def ecrire(c, texte, x, z, taille, angle=0.0, nom="Almendra-Bold.ttf", teinte=ENCRE, a=255, halo=None):
    f = police(nom, taille)
    b = skia.TextBlob.MakeFromString(texte, f)
    l = f.measureText(texte)
    c.save()
    c.translate(x, z)
    c.rotate(angle)
    if halo:
        c.drawTextBlob(b, -l / 2, taille * 0.3, peinture(PAPIER, halo, taille * 0.24))
    c.drawTextBlob(b, -l / 2, taille * 0.3, peinture(teinte, a))
    c.restore()
    return l


def decorer(c, x0, z0, x1, z1, gros):
    for nom, x, z, taille, miroir, angle in SUR_LA_CARTE:
        if x + taille > x0 and x - taille < x1 and z + taille > z0 and z - taille < z1:
            droleries.poser(c, nom, x, z, taille, miroir, angle, trait=3.6 if gros > 2 else 2.8)
    for texte, x, z, taille, angle in ECRITS:
        if x + 1200 > x0 and x - 1200 < x1 and z + 100 > z0 and z - 100 < z1:
            ecrire(c, texte, x, z, taille, angle, halo=150)


def encadrer(c):
    """Le cadre : une règle en noir et blanc, un filet, des lys aux coins, et le titre dans son cartouche."""
    a, b, d, e = X0 - MARGE, Z0 - MARGE, X0 + LARGE + MARGE, Z0 + HAUT + MARGE
    r = skia.Rect.MakeLTRB
    for m, l in ((150, 10), (185, 26), (262, 10), (285, 5)):
        c.drawRect(r(a + m, b + m, d - m, e - m), peinture(ENCRE, 255, l))
    pas, haut = 200.0, 44.0
    for k in range(int((d - a - 440) / pas)):
        if k % 2 == 0:
            for z in (b + 201, e - 201 - haut):
                c.drawRect(skia.Rect.MakeXYWH(a + 220 + k * pas, z, pas, haut), peinture(ENCRE))
    for k in range(int((e - b - 440) / pas)):
        if k % 2 == 0:
            for x in (a + 201, d - 201 - haut):
                c.drawRect(skia.Rect.MakeXYWH(x, b + 220 + k * pas, haut, pas), peinture(ENCRE))
    plume = droleries.Plume(c, 9.0)
    for x, z in ((a + 223, b + 223), (d - 223, b + 223), (a + 223, e - 223), (d - 223, e - 223)):
        c.drawCircle(x, z, 105, peinture((184, 69, 47)))
        c.drawCircle(x, z, 105, peinture(ENCRE, 255, 12))
        c.drawCircle(x, z, 88, peinture((227, 179, 60), 255, 6))
        plume.lys(x, z, 138, droleries.OR, 0.9)
    # L'échelle.
    x, z = X0 + 130, Z0 + HAUT + 40
    for k in range(4):
        c.drawRect(skia.Rect.MakeXYWH(x + k * 500, z, 500, 34), peinture(ENCRE if k % 2 == 0 else (251, 241, 214)))
    c.drawRect(skia.Rect.MakeXYWH(x, z, 2000, 34), peinture(ENCRE, 255, 9))
    for k, mot in enumerate(("0", "1 km", "2 km")):
        ecrire(c, mot, x + k * 1000, z - 46, 78, nom="AlegreyaSans-Bold.ttf")
    ecrire(c, "ou 2 600 pas de roi", x + 2480, z + 14, 78, nom="AlegreyaSans-Medium.ttf")
    # Le cartouche, un rouleau déplié au nord-est, où il n'y a rien à voir.
    x, z, l, h = 2030, -420, 1980, 560
    corps = f"M{x - l / 2} {z - h / 2 + 30} C{x - l / 4} {z - h / 2 - 40} {x + l / 4} {z - h / 2 + 70} {x + l / 2} {z - h / 2} L{x + l / 2} {z + h / 2 - 30} C{x + l / 4} {z + h / 2 + 50} {x - l / 4} {z + h / 2 - 50} {x - l / 2} {z + h / 2} Z"
    p2 = droleries.Plume(c, 14.0)
    for s in (-1, 1):
        cx = x + s * l / 2
        p2.forme(f"M{cx} {z - h / 2 + 90} L{cx + s * 150} {z - h / 2 + 130} L{cx + s * 95} {z + 40} L{cx + s * 150} {z + h / 2 + 60} L{cx} {z + h / 2 + 20} Z", 0xE4CE9C, 0.8)
    p2.forme(corps, 0xFBF1D6, ombre=0.0)
    ecrire(c, "Carte du Royaume", x, z - 120, 236, teinte=(150, 52, 38))
    ecrire(c, "d'Anjou, selon René", x, z + 48, 170)
    ecrire(c, "relevée à pied, de nuit, sans lunettes", x, z + 180, 84, nom="AlegreyaSans-Medium.ttf")


def orner(img, x0, z0, e, gros, cadre=False):
    """Les drôleries et les mots se posent en dernier, par-dessus l'ombre et la brume."""
    h, l = img.shape[:2]
    s = skia.Surface(l, h)
    c = s.getCanvas()
    c.drawImage(skia.Image.fromarray(np.dstack([img, np.full((h, l, 1), 255, np.uint8)]), colorType=skia.kRGBA_8888_ColorType), 0, 0)
    c.scale(e, e)
    c.translate(-x0, -z0)
    decorer(c, x0, z0, x0 + l / e, z0 + h / e, gros)
    if cadre:
        encadrer(c)
    return s.toarray(colorType=skia.kRGBA_8888_ColorType)[..., :3]


def carreau(cle):
    i, j = cle
    m = 8
    x0, z0 = X0 + i * CARREAU, Z0 + j * CARREAU
    e = FINESSE * FOIS
    s, _ = peindre(x0 - m, z0 - m, x0 + CARREAU + m, z0 + CARREAU + m, e)
    img = s.toarray(colorType=skia.kRGBA_8888_ColorType)[..., :3]
    img = voiler(ombrer(img, x0 - m, z0 - m, e), x0 - m, z0 - m, e)
    img = Image.fromarray(img).reduce(FOIS)
    k = round(m * FINESSE)
    n = round(CARREAU * FINESSE)
    img = img.crop((k, k, k + n, k + n))
    img.save(os.path.join(SORTIE, f"carreau_{i}_{j}.png"), compress_level=1)
    return cle


def ensemble():
    e = LOIN * FOIS
    x0, z0 = X0 - MARGE, Z0 - MARGE
    s, _ = peindre(x0, z0, X0 + LARGE + MARGE, Z0 + HAUT + MARGE, e, gros=4.0)
    img = s.toarray(colorType=skia.kRGBA_8888_ColorType)[..., :3]
    img = Image.fromarray(orner(voiler(ombrer(img, x0, z0, e), x0, z0, e), x0, z0, e, 4.0, True)).reduce(FOIS)
    img.save(os.path.join(SORTIE, "ensemble.png"), compress_level=1)


def main():
    global V, SORTIE
    a = [v for v in sys.argv[1:] if not v.startswith("--")]
    centre, sud, relief, segments, SORTIE = a
    os.makedirs(SORTIE, exist_ok=True)
    V = Ville(centre, sud, relief, segments.split(","))
    print("sols", len(V.sols), "maisons", len(V.bati), "toits", len(V.toits), "arbres", len(V.arbres), flush=True)
    cles = [(i, j) for j in range(int(HAUT / CARREAU)) for i in range(int(LARGE / CARREAU))]
    for v in sys.argv[1:]:
        if v.startswith("--essai="):
            cles = [tuple(int(n) for n in k.split("_")) for k in v[8:].split(",") if k]
    with Pool(min(4, os.cpu_count())) as pool:
        for cle in pool.imap_unordered(carreau, cles):
            print("carreau", *cle, flush=True)
    ensemble()


if __name__ == "__main__":
    main()
