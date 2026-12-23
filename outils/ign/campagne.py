"""La campagne vue par l'IGN, que la carte libre connaît mal : ce qui pousse dans chaque champ, les vignes, les vergers,
les bois, les étangs et les chemins.

    campagne.completer(brut, dossier_ign, zone)       # ajoute à la carte les bois, les étangs et les chemins qui manquent
    campagne.champs(brut, dossier_ign, zone)          # [{"g", "sorte", "couleur", "style", "nom"}…]

Le registre parcellaire dit ce que l'on cultive ; la photo aérienne, dans quel sens vont les rangs. Le jeu se passe
l'été : les blés sont mûrs, le maïs est vert, la vigne en feuilles.
"""
import json
import math
import os
import sys

import numpy as np
import shapely
from shapely.affinity import rotate
from shapely.geometry import LineString, Point
from shapely.ops import substring, unary_union
from shapely.strtree import STRtree

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import construire_ville as cv  # noqa: E402

STYLE = 56                       # un champ en rangs : toon.gdshaderinc, « champ »
DIRECTIONS = 128                 # en un demi-tour
BLE, MAIS, TOURNESOL, LEGUMES, FOIN, VIGNE, LABOUR, VERGER = range(8)
ECARTS = {VIGNE: 2.0, VERGER: 4.0}          # d'un rang à l'autre, mesuré sur la photo ; les mêmes que dans le shader
PRES = (0xA2CE6C, 0x98C864, 0xAFD27A)
FRICHE = 0xA9C26E

# Le registre parcellaire, par groupe de cultures : la façon du champ (None : de l'herbe) et sa couleur.
GROUPES = {
    "1": (BLE, 0xE8CB72), "2": (MAIS, 0x74B048), "3": (BLE, 0xE6D28C), "4": (BLE, 0xDCC070), "5": (BLE, 0xBFC464), "6": (TOURNESOL, 0xE2C53C),
    "11": (None, FRICHE), "16": (FOIN, 0x93C05C), "18": (None, None), "19": (FOIN, 0xAFD27A), "20": (VERGER, 0x9CC866), "21": (VIGNE, 0xC3BE7E),
    "25": (LEGUMES, 0x86B552),
}
# Ce que le registre appelle « divers » : les bandes d'herbe au bord de l'eau, les cours et les serres.
DIVERS = {"BTA": FRICHE, "SNE": 0xC4BE9A}
# Un champ que le registre ne connaît pas.
AILLEURS = [(BLE, 0xE3D08A), (FOIN, 0xB9CF74), (MAIS, 0x7DB452), (LABOUR, 0xC9AE82), (BLE, 0xDCC777), (FOIN, 0xA8C868)]
BOIS = {"Bois": "wood", "Haie": "wood", "Peupleraie": "forest", "Lande ligneuse": "scrub"}


def lire(dossier, nom, zone=None):
    """Une couche de l'IGN, en mètres."""
    with open(os.path.join(dossier, nom + ".json"), encoding="utf-8") as f:
        brut = json.load(f)
    res = []
    for o in brut:
        g = cv.vers_local(shapely.force_2d(shapely.from_wkt(o.pop("wkt"))))
        if "Polygon" in g.geom_type:
            g = g.buffer(0)
        if not g.is_empty and (zone is None or g.intersects(zone)):
            o["g"] = g
            res.append(o)
    return res


# --- Dans quel sens vont les rangs ------------------------------------------------------------------------

COTE = 128                       # points de photo analysés d'un coup : 64 m
_FENETRE = np.hanning(COTE)[:, None] * np.hanning(COTE)[None]
_FZ, _FX = np.meshgrid(np.fft.fftfreq(COTE, 0.5), np.fft.fftfreq(COTE, 0.5), indexing="ij")
_F = np.hypot(_FX, _FZ)
_BANDE = (_F > 1 / 9.0) & (_F < 0.93)        # des rangs espacés de 1,1 à 9 m
_ANGLE = (np.degrees(np.arctan2(_FZ, _FX)) % 180).astype(int) % 180


def rangs_vus(photo, coin, g):
    """La direction des rangs sur la photo, en degrés, et leur netteté (1 : aucun rang)."""
    x0, z0, x1, z1 = g.bounds
    large = g.buffer(-14)
    pts = [(x, z) for x in np.arange(x0 + 20, x1 - 10, 48) for z in np.arange(z0 + 20, z1 - 10, 48) if large.contains(Point(x, z))]
    somme = np.zeros((COTE, COTE))
    for x, z in (pts or [g.representative_point().coords[0]])[:24]:
        i, j = int((x - coin[0]) / 0.5) - COTE // 2, int((z - coin[1]) / 0.5) - COTE // 2
        if i < 0 or j < 0 or j + COTE > photo.shape[0] or i + COTE > photo.shape[1]:
            continue
        a = np.asarray(photo[j:j + COTE, i:i + COTE], np.float32).mean(2)
        dedans = shapely.contains_xy(g, *np.meshgrid(coin[0] + (i + np.arange(COTE)) * 0.5, coin[1] + (j + np.arange(COTE)) * 0.5))
        if dedans.mean() < 0.35:
            continue
        a = np.where(dedans, a, a[dedans].mean())
        s = np.abs(np.fft.fft2((a - a.mean()) * _FENETRE)) ** 2
        somme += s / (s[_BANDE].sum() + 1e-9)
    if not somme.any():
        return 0.0, 0.0
    par_angle = np.bincount(_ANGLE[_BANDE], somme[_BANDE] * np.sqrt(_F[_BANDE]), 180)
    par_angle = np.convolve(np.r_[par_angle[-3:], par_angle, par_angle[:3]], [1, 2, 3, 4, 3, 2, 1], "same")[3:-3]
    k = int(par_angle.argmax())
    return float((k + 90) % 180), float(par_angle[k] / par_angle.mean())


def grand_cote(g):
    """La direction du grand côté d'une parcelle, en degrés."""
    c = list(g.minimum_rotated_rectangle.exterior.coords)[:4]
    a, b = max(((c[0], c[1]), (c[1], c[2])), key=lambda e: math.dist(*e))
    return math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])) % 180


# --- Les champs -------------------------------------------------------------------------------------------

def champs(brut, dossier, zone, coin):
    """Tous les champs de la zone, sans qu'aucun n'en recouvre un autre. `coin` : le coin de la photo, en mètres."""
    photo = np.load(os.path.join(dossier, "ortho.npy"), mmap_mode="r")
    vus = []                                                          # (forme, façon, couleur, nom, vrai si c'est sûr)
    for o in lire(dossier, "cultures", zone):
        groupe, code = str(o.get("code_group")), o.get("code_cultu")
        h = cv.h32("%s %s" % (o.get("num_ilot"), o.get("num_parcel")))
        if code == "CSS":                                             # des légumes sous serre
            sorte, couleur = None, DIVERS["SNE"]
        elif groupe in GROUPES:
            sorte, couleur = GROUPES[groupe]
        else:
            sorte, couleur = None, DIVERS.get(code, FRICHE)
        vus.append((o["g"], sorte, couleur or PRES[h % 3], {VERGER: "verger", VIGNE: "vigne"}.get(sorte, "champ"), True))
    for o in lire(dossier, "zone_de_vegetation", zone):
        if o["nature"] in ("Vigne", "Verger"):
            sorte = VIGNE if o["nature"] == "Vigne" else VERGER
            vus.append((o["g"], sorte, GROUPES["21" if sorte == VIGNE else "20"][1], o["nature"].lower(), False))
    for o in brut["land_use"]:
        if "Polygon" not in o["g"].geom_type or not o["g"].intersects(zone):
            continue
        h = cv.h32(o["id"])
        if o["class"] in ("vineyard", "orchard"):
            sorte = VIGNE if o["class"] == "vineyard" else VERGER
            vus.append((o["g"], sorte, GROUPES["21" if sorte == VIGNE else "20"][1], {VIGNE: "vigne", VERGER: "verger"}[sorte], False))
        elif o["class"] == "farmland":
            vus.append((o["g"],) + AILLEURS[h % len(AILLEURS)] + ("champ", True))
        elif o["class"] == "meadow":
            vus.append((o["g"], None, PRES[h % 3], "champ", True))
    index = STRtree([v[0] for v in vus])
    res = []
    for k, (g, sorte, couleur, nom, sur) in enumerate(vus):
        avant = [vus[q][0] for q in index.query(g, predicate="intersects") if q < k]
        reste = g.difference(unary_union(avant)) if avant else g
        for q in cv.polygones(reste.buffer(-0.4).buffer(0.4)):
            if q.area < 150:
                continue
            if sorte is None:
                res.append({"g": q, "sorte": None, "couleur": couleur, "style": 0, "nom": nom})
                continue
            sens, nettete = rangs_vus(photo, coin, q)
            if not sur and nettete < 13:
                # Une vigne ou un verger d'autrefois : sur la photo, plus aucun rang.
                res.append({"g": q, "sorte": None, "couleur": PRES[k % 3], "style": 0, "nom": "champ"})
                continue
            sens = sens if nettete > 4.0 else grand_cote(q)
            style = STYLE + 256 * (int(round(sens / 180 * DIRECTIONS)) % DIRECTIONS + DIRECTIONS * sorte)
            res.append({"g": q, "sorte": sorte, "couleur": couleur, "style": style, "nom": nom})
    return res


def au_loin(brut, dossier, zone):
    """Les champs jusqu'à l'horizon, par couleur : [(couleur, formes)…]."""
    res = {}
    for o in lire(dossier, "cultures", zone):
        h = cv.h32("%s %s" % (o.get("num_ilot"), o.get("num_parcel")))
        couleur = DIVERS.get(o.get("code_cultu"), FRICHE) if str(o.get("code_group")) not in GROUPES else GROUPES[str(o["code_group"])][1] or PRES[h % 3]
        res.setdefault(couleur, []).append(o["g"])
    for o in brut["land_use"]:
        if o["class"] in ("farmland", "meadow") and o["g"].area > 1500:
            h = cv.h32(o["id"])
            res.setdefault(AILLEURS[h % len(AILLEURS)][1] if o["class"] == "farmland" else PRES[h % 3], []).append(o["g"])
    return sorted(res.items())


def rangs(champ, zone):
    """Les rangs d'une vigne ou d'un verger, à la place exacte où le shader dessine la terre à leur pied."""
    sens = (champ["style"] // 256 % DIRECTIONS) * 180.0 / DIRECTIONS
    pas = ECARTS[champ["sorte"]]
    droit = rotate(champ["g"].intersection(zone).buffer(-1.0), -sens, origin=(0, 0))
    if droit.is_empty:
        return []
    x0, z0, x1, z1 = droit.bounds
    res = []
    for k in range(math.floor(z0 / pas), math.ceil(z1 / pas) + 1):
        ligne = LineString([(x0 - 1, (k + 0.5) * pas), (x1 + 1, (k + 0.5) * pas)]).intersection(droit)
        res += [rotate(l, sens, origin=(0, 0)) for l in getattr(ligne, "geoms", [ligne]) if l.geom_type == "LineString" and l.length > 4]
    return res


# --- Ce que la carte ne connaît pas -----------------------------------------------------------------------

def foret(dossier, natures):
    """La réunion des bois de ces natures, ou None."""
    g = unary_union([o["g"] for o in lire(dossier, "zone_de_vegetation") if o["nature"] in natures])
    shapely.prepare(g)
    return None if g.is_empty else g


def completer(brut, dossier, zone, pres):
    """Ajoute les bois et les étangs jusqu'à l'horizon (`zone`), les chemins et les ruelles de la région (`pres`)."""
    combien = {}
    for o in lire(dossier, "zone_de_vegetation", zone):
        classe = BOIS.get(o["nature"]) or ("forest" if o["nature"].startswith("Forêt") else None)
        if classe:
            brut["land"].append({"id": o["cleabs"], "subtype": "forest", "class": classe, "nom": "", "g": o["g"]})
            combien["bois et haies"] = combien.get("bois et haies", 0) + 1
    eaux = [w["g"] for w in brut["water"] if "Polygon" in w["g"].geom_type]
    index = STRtree(eaux)
    for o in lire(dossier, "surface_hydrographique", zone):
        if o.get("persistance") != "Permanent" or o["g"].area < 60:
            continue
        deja = unary_union([eaux[k] for k in index.query(o["g"], predicate="intersects")])
        if deja.intersection(o["g"]).area < 0.4 * o["g"].area:
            for q in cv.polygones(o["g"].difference(deja.buffer(0.5))):
                brut["water"].append({"id": o["cleabs"], "subtype": "pond", "class": "pond", "nom": "", "g": q})
                combien["étangs"] = combien.get("étangs", 0) + 1
    # Un chemin manque quand aucune voie de la carte ne passe à moins de huit mètres : on y regarde tous les trois mètres.
    index = STRtree([o["g"] for o in brut["segments"] if o["subtype"] == "road"])
    routes = [o for o in lire(dossier, "troncon_de_route", pres) if o["g"].geom_type == "LineString" and not o.get("fictif")
              and str(o.get("position_par_rapport_au_sol")) == "0" and o.get("etat_de_l_objet") == "En service"]
    pas = [np.append(np.arange(0.0, o["g"].length, 3.0), o["g"].length) for o in routes]
    points = shapely.line_interpolate_point(np.repeat([o["g"] for o in routes], [len(p) for p in pas]), np.concatenate(pas))
    connus = np.zeros(len(points), bool)
    connus[np.unique(index.query(points, predicate="dwithin", distance=8.0)[0])] = True
    longueur, debut = 0.0, 0
    for o, d in zip(routes, pas):
        libres = np.flatnonzero(~connus[debut:debut + len(d)])
        debut += len(d)
        for suite in np.split(libres, np.flatnonzero(np.diff(libres) > 1) + 1):
            if len(suite) < 5:
                continue
            # Les deux bouts rejoignent les voies connues.
            m = substring(o["g"], max(d[suite[0]] - 9.5, 0), min(d[suite[-1]] + 9.5, o["g"].length))
            nature = o["nature"]
            classe = {"Sentier": "path", "Escalier": "steps", "Chemin": "track", "Route empierrée": "track"}.get(nature, "service")
            large = {"path": 1.4, "steps": 2.0, "track": 2.6 if nature == "Chemin" else 3.2}.get(classe) or min(max(float(o.get("largeur_de_chaussee") or 4.0), 3.0), 7.0)
            brut["segments"].append({"id": o["cleabs"], "subtype": "road", "class": classe, "nom": "", "connectors": [], "width_rules": [{"value": large}], "g": m})
            longueur += m.length
    print("l'IGN ajoute", combien, "et %.1f km de chemins" % (longueur / 1000))
