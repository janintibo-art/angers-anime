"""Donne à chaque vrai commerce sa devanture : le bon métier, sur la bonne façade, à la bonne adresse, sous un nom inventé.

Utilisation : python3 outils/commerces/poser_commerces.py centre_a_plat.json sud_a_plat.bin commerces.json dossier_ign
              dossier_brut_gare dossier_brut_sud centre_sortie.json sud_sortie.bin [bilan.json]
  commerces.json : relever_commerces.py ; dossier_ign : les couches adresses, adresses_bati et batiment de telecharger_plan.py ;
  dossiers bruts : les rues d'Overture Maps (segments.json).

Les murs ne bougent pas. Un immeuble qui a des boutiques garde le style « commerce » (ses étages laissent la place au
rez-de-chaussée), ses murs commerçants passent du côté 3, et ses panneaux de rez-de-chaussée se rangent en dixième champ :
  [xa, za, xb, zb, genre, métier, teinte, lettres, porte, graine, bande du nom, bande d'après, bande du sous-titre]
  genre : 0 bois, 1 verre, 2 caisson, 3 pierre (metiers.py), 4 porte d'immeuble, 5 porte cochère, 6 fenêtre.
  porte : la place de l'entrée dans la devanture, de 0 (à gauche, vu de la rue) à 4 (à droite).
Le relief vient après (outils/relief/poser_ville.py), les bandes sont celles de la planche (outils/enseignes/fabriquer_enseignes.py).
"""
import collections
import json
import math
import os
import random
import re
import sys

import numpy as np
import shapely
from shapely import wkt as swkt
from shapely.geometry import LineString, Point, Polygon
from shapely.strtree import STRtree

ICI = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [ICI, os.path.join(ICI, ".."), os.path.join(ICI, "..", "transports")]
import construire_ville as cv  # noqa: E402
import equiper_sud as es  # noqa: E402
import etendue  # noqa: E402
import metiers as mt  # noqa: E402
from relever_commerces import norme  # noqa: E402

PORTE, COCHERE, FENETRE = 4, 5, 6
RUE_COMMERCANTE = 3
# Une vraie boutique de quartier peut occuper le bas d'un pavillon ; un bureau ou un salon chez soi n'y a qu'une plaque.
DE_QUARTIER = {"boulangerie", "boucherie", "tabac", "bar", "pharmacie", "superette", "bistrot", "pizzeria", "fleuriste", "coiffeur", "cafe", "primeur", "garage",
               "hotel", "creperie", "caviste", "kebab", "poissonnerie", "patissier", "pressing"}
# Celles qui prennent toute la place quand le bâtiment est grand.
GRANDES = {"superette": 14.0, "deco": 13.0, "sport": 13.0, "quincaillerie": 13.0, "garage": 13.0, "electromenager": 12.0, "animalerie": 11.0, "jouets": 11.0,
           "chaussures": 10.0, "mode": 10.0, "burger": 9.5, "bistrot": 9.5, "salle_sport": 11.0, "fleuriste": 10.0, "hotel": 10.0, "boulangerie": 8.5, "velo": 9.0}
# À quelle distance un relevé peu sûr doit se tenir d'une vitrine du même métier (9 m sinon).
ECARTS = {"bureau": 60.0, "salle_sport": 80.0, "assurance": 30.0, "institut": 20.0, "deco": 20.0, "galerie": 25.0, "imprimerie": 25.0, "audition": 25.0,
          "immobilier": 14.0, "coiffeur": 14.0, "bistrot": 12.0}
# Les portes des boutiques où l'on entre (scripts/principal.gd) : elles ont leur propre devanture.
PORTES_DU_JEU = [(256.99, -83.26, 0.72, 0.69), (365.84, -58.78, -0.73, -0.69), (282.83, -110.38, 0.72, 0.69)]
BOIS_DE_PORTE = [0x2A5243, 0x73292E, 0x2E4369, 0x73502E, 0x738C9E, 0x24242C, 0x8A8F7A, 0x5A3A2A]

ABREGES = {"r": "rue", "pl": "place", "av": "avenue", "ave": "avenue", "bd": "boulevard", "bld": "boulevard", "blvd": "boulevard", "boul": "boulevard", "ch": "chemin",
           "che": "chemin", "rte": "route", "sq": "square", "all": "allee", "imp": "impasse", "fg": "faubourg", "fbg": "faubourg", "st": "saint", "ste": "sainte",
           "gal": "general", "gral": "general", "mal": "marechal", "dr": "docteur", "pr": "professeur", "cdt": "commandant", "mgr": "monseigneur", "prom": "promenade"}
VIDES = {"de", "du", "des", "la", "le", "les", "l", "d", "et", "a", "au", "aux", "en", "sur", "sous"}


def mots_de_rue(nom):
    mots = [ABREGES.get(m, m) for m in norme(nom).split()]
    while mots and re.fullmatch(r"\d+", mots[0]):
        mots.pop(0)
    return frozenset(m for m in mots if m not in VIDES)


def meme_rue(a, b):
    """Deux façons d'écrire la même rue, aux mots de liaison et aux prénoms près."""
    if not a or not b:
        return False
    commun = a & b
    genres = {"rue", "place", "avenue", "boulevard", "chemin", "route", "square", "allee", "impasse", "quai", "promenade", "faubourg", "rond", "point"}
    propres_a, propres_b = a - genres, b - genres
    if not propres_a or not propres_b:
        return a == b
    pareil = propres_a & propres_b
    return bool(pareil) and len(pareil) >= min(len(propres_a), len(propres_b)) and (len(commun) > len(pareil) or not (a & genres) or not (b & genres))


# ---------------------------------------------------------------- Les façades ----

class Mur:
    """Un pan de rue d'un seul tenant : un ou plusieurs côtés d'un immeuble, dans le même alignement."""

    __slots__ = ("lieu", "no", "cotes", "a", "d", "n", "long", "haut", "famille", "epoque", "sorte", "aire", "rues", "pris", "graine", "etait", "forme", "usage")

    def milieu(self, t=None, devant=0.0):
        t = self.long * 0.5 if t is None else t
        return self.a[0] + self.d[0] * t + self.n[0] * devant, self.a[1] + self.d[1] * t + self.n[1] * devant

    def ou(self, x, z):
        """Le long du mur, et devant lui (négatif : derrière)."""
        x, z = x - self.a[0], z - self.a[1]
        return x * self.d[0] + z * self.d[1], x * self.n[0] + z * self.n[1]

    def loin(self, x, z):
        t, e = self.ou(x, z)
        dt = max(0.0, -t, t - self.long)
        return math.hypot(dt, e), e, min(max(t, 0.0), self.long)


def pans(anneau):
    """Regroupe les côtés alignés : [(premier point, dernier point, [numéros des côtés])]."""
    n = len(anneau) // 2
    pts = [(anneau[2 * i], anneau[2 * i + 1]) for i in range(n)]
    angles = [math.atan2(pts[(i + 1) % n][1] - pts[i][1], pts[(i + 1) % n][0] - pts[i][0]) for i in range(n)]
    coupe = [abs(math.remainder(angles[i] - angles[i - 1], math.tau)) > 0.06 for i in range(n)]
    if not any(coupe):
        return
    debut = coupe.index(True)
    lot = [debut]
    for k in range(1, n + 1):
        i = (debut + k) % n
        a = pts[lot[0]]
        b = pts[(i + 1) % n]
        droit = True
        if not coupe[i] and k < n:
            long = math.dist(a, b) or 1.0
            droit = all(abs((pts[j][0] - a[0]) * (b[1] - a[1]) - (pts[j][1] - a[1]) * (b[0] - a[0])) / long < 0.05 for j in lot[1:] + [i])
        if k == n or coupe[i] or not droit:
            yield pts[lot[0]], pts[(lot[-1] + 1) % n], lot
            lot = []
        lot.append(i)


def lire_murs(lieu, prismes, murs):
    for no, p in enumerate(prismes):
        if p[0] != "b" or not p[6] & cv.STYLE_FENETRES or p[2] >= 0.5 or p[3] < 2.6 or p[6] & cv.STYLE_EGLISE or p[1] == cv.SCHISTE:
            continue
        a0 = p[4][0]
        forme = Polygon(list(zip(a0[0::2], a0[1::2])))
        for a, b, cotes in pans(a0):
            long = math.dist(a, b)
            if long < 2.6:
                continue
            m = Mur()
            m.lieu, m.no, m.cotes, m.a, m.long, m.haut = lieu, no, cotes, a, long, p[3]
            m.d = ((b[0] - a[0]) / long, (b[1] - a[1]) / long)
            m.n = (m.d[1], -m.d[0])
            m.famille, m.epoque = p[7] % 8, p[7] // 8
            m.sorte = min(p[8][c] if c < len(p[8]) else 0 for c in cotes)
            m.aire, m.forme = forme.area, forme
            m.etait = bool(p[6] & 2)
            m.graine = abs(int(a[0] * 7.0 + a[1] * 13.0)) % 50000
            m.rues, m.pris, m.usage = [], [], ""
            murs.append(m)


def degager(murs, obstacles):
    """Ne garde que les murs devant lesquels on peut passer."""
    index = STRtree(obstacles)
    qui, pts = [], []
    for k, m in enumerate(murs):
        for t in (0.2, 0.5, 0.8):
            for devant in (0.9, 2.0):
                qui.append(k)
                pts.append(m.milieu(m.long * t, devant))
    bouche = np.zeros(len(murs), int)
    np.add.at(bouche, np.array(qui)[np.unique(index.query(shapely.points(pts), predicate="intersects")[0])], 1)
    return [m for k, m in enumerate(murs) if bouche[k] <= 1]


def lire_rues(dossiers):
    axes = []
    for dossier in dossiers:
        for o in cv.lire(dossier, "segments"):
            if o["subtype"] != "road" or o.get("class") in ("motorway", "track", "cycleway", "steps", "bridleway"):
                continue
            g = cv.vers_local(swkt.loads(o["wkt"]))
            if g.geom_type == "LineString":
                axes.append((g, mots_de_rue(cv.nom_de(o)), o.get("class") or "", cv.nom_de(o)))
    return axes


def border(murs, axes, hauts):
    """Les rues que chaque mur regarde, sans rien entre les deux."""
    index, voiles = STRtree([a[0] for a in axes]), STRtree(hauts)
    milieux = shapely.points([m.milieu(None, 0.6) for m in murs])
    qui, quoi = index.query(milieux, predicate="dwithin", distance=30.0)
    lignes, paires = [], []
    for k, i in zip(qui, quoi):
        m, axe = murs[k], axes[i][0]
        p = milieux[k]
        q = axe.interpolate(axe.project(p))
        e = (q.x - p.x) * m.n[0] + (q.y - p.y) * m.n[1]
        d = math.hypot(q.x - p.x, q.y - p.y)
        if e < 0.35 * d:
            continue
        lignes.append(LineString([(p.x, p.y), (q.x, q.y)]))
        paires.append((k, i, d))
    caches = set(np.unique(voiles.query(np.array(lignes), predicate="intersects")[0]).tolist())
    for n, (k, i, d) in enumerate(paires):
        if n not in caches:
            murs[k].rues.append((d, axes[i][1], axes[i][2], axes[i][3]))
    for m in murs:
        m.rues.sort(key=lambda r: r[0])


# -------------------------------------------------------------- Les adresses ----

class Adresses:
    def __init__(self, dossier):
        self.voies = collections.defaultdict(list)
        lien = collections.defaultdict(list)
        for o in cv.lire(dossier, "adresses_bati"):
            g = cv.vers_local(swkt.loads(o["wkt"]))
            lien[o["id_adr"]].append((o["nb_bat"], g.coords[-1]))
        for o in cv.lire(dossier, "adresses"):
            g = cv.vers_local(swkt.loads(o["wkt"]))
            bati = [c for _, c in sorted(lien.get(o["id_adr"], []))][:3]
            self.voies[mots_de_rue(o["nom_voie"])].append((o["numero"] or 0, g.x, g.y, bati))
        self.vues = {}

    def chercher(self, rue, numero, x, z):
        """La place de ce numéro et ses bâtiments ; à défaut du numéro, son voisin du même côté."""
        if not rue or not numero:
            return None
        if rue not in self.vues:
            self.vues[rue] = [v for v in self.voies if meme_rue(rue, v)]
        proches = []
        for v in self.vues[rue]:
            for n, ax, az, bati in self.voies[v]:
                loin = math.dist((x, z), (ax, az))
                if loin < 500 and abs(n - numero) <= 6 and (n - numero) % 2 == 0:
                    proches.append((abs(n - numero), v != rue, loin, ax, az, bati, n == numero))
        return min(proches)[3:] if proches else None


# ------------------------------------------------------------------ Le choix ----

def largeur(m, metier, alea):
    """La largeur voulue et la plus petite acceptable de ce commerce sur ce mur."""
    f = mt.METIERS[mt.NUMERO[metier]]
    voulue = f["large"] * alea.uniform(0.86, 1.14)
    grand = GRANDES.get(metier)
    if grand and m.aire > 380 and m.long > 11 and (m.famille == 3 or m.epoque >= 2 or m.aire > 900):
        voulue = grand * alea.uniform(0.85, 1.1)
    return min(voulue, 15.5), max(2.7, min(0.62 * f["large"], 5.0))


class Pose:
    """Un panneau posé sur un mur : son centre voulu, sa largeur, ce qu'il montre."""

    __slots__ = ("t", "large", "mini", "quoi", "rang", "x")

    def __init__(self, t, large, mini, quoi, rang):
        self.t, self.large, self.mini, self.quoi, self.rang, self.x = t, large, mini, quoi, rang, 0.0


def libre(m):
    return m.long - 0.5 - sum(p.mini for p in m.pris)


def ranger(m):
    """Cale les panneaux d'un mur côte à côte, chacun au plus près de son adresse."""
    lot = sorted(m.pris, key=lambda p: p.t)
    place = m.long - 0.5
    total = sum(p.large for p in lot)
    if total > place:
        # Chacun cède en proportion de ce qu'il peut.
        jeu = sum(p.large - p.mini for p in lot)
        part = min(1.0, (total - place) / max(jeu, 1e-6))
        for p in lot:
            p.large -= part * (p.large - p.mini)
    reste = max(place - sum(p.large for p in lot), 0.0)
    # Moindres carrés sous contrainte d'ordre : on regroupe tant que deux voisins se chevauchent.
    avant, buts = 0.0, []
    for p in lot:
        buts.append([p.t - p.large * 0.5 - 0.25 - avant, 1])
        avant += p.large
    tas = []
    for b in buts:
        tas.append(b)
        while len(tas) > 1 and tas[-2][0] > tas[-1][0]:
            v, n = tas.pop()
            tas[-1] = [(tas[-1][0] * tas[-1][1] + v * n) / (tas[-1][1] + n), tas[-1][1] + n]
    places = [v for v, n in tas for _ in range(n)]
    avant = 0.25
    for p, v in zip(lot, places):
        p.x = avant + min(max(v, 0.0), reste)
        avant += p.large
    m.pris = lot


def trous(m):
    """Ce qui reste de mur nu entre les panneaux : [début, fin]."""
    res, x = [], 0.25
    for p in m.pris:
        if p.x - x > 0.05:
            res.append([x, p.x])
        x = p.x + p.large
    if m.long - 0.25 - x > 0.05:
        res.append([x, m.long - 0.25])
    return res


# ------------------------------------------------------------------ Les noms ----

class Enseignes:
    """Distribue les noms : deux enseignes pareilles se tiennent le plus loin possible l'une de l'autre."""

    def __init__(self):
        self.no = {b: k for k, b in enumerate(mt.bandes())}
        self.vus = collections.defaultdict(list)

    def possibles(self, metier):
        f = mt.METIERS[metier]
        for nom in f["noms"]:
            yield (nom,), (self.no[("nom", nom)], -1)
        for avant in f["chez"]:
            for suite in (mt.PRENOMS if avant == "Chez" else mt.NOMS):
                for ecriture in (0, 1):
                    yield (suite,), (self.no[("avant", avant, ecriture)], self.no[("suite", suite, ecriture)])
            if avant in ("Maison", "Salon", "Atelier", "Auberge"):
                for suite in mt.PRENOMS:
                    yield (suite,), (self.no[("avant", avant, 0)], self.no[("suite", suite, 0)])

    def choisir(self, metier, x, z, alea):
        meilleur, note = None, -1.0
        fixes = len(mt.METIERS[metier]["noms"])
        for k, (cles, bandes) in enumerate(self.possibles(metier)):
            loin = min((math.dist((x, z), q) for c in cles for q in self.vus[c]), default=4000.0)
            # Un nom drôle vaut mieux qu'un nom de famille, tant qu'on ne vient pas de le lire.
            n = min(loin, 900.0) * (1.0 if k < fixes else 0.72) * alea.uniform(0.75, 1.0)
            if n > note:
                meilleur, note = (cles, bandes), n
        for c in meilleur[0]:
            self.vus[c].append((x, z))
        sous = alea.choice(mt.METIERS[metier]["sous"])
        return meilleur[1] + (self.no[("sous", sous)],)


# ---------------------------------------------------------------- Le chantier ----

def sur_la_carte(x, z):
    """Dans le centre, ou dans les quartiers du sud ; pour un morceau ajouté plus tard, dans ses seuls carrés."""
    if etendue.ZONE != "sud":
        return ((x - etendue.X0) // etendue.COTE, (z - etendue.Z0) // etendue.COTE) in etendue.ICI["carres"]
    return -800 < x < 800 and -620 < z < 860 or -1445 < x < 3045 and 850 <= z < 8535


def poser_vrais(murs, commerces, adresses, alea, bilan):
    index = STRtree([LineString([m.milieu(0.0), m.milieu(m.long)]) for m in murs])
    par_forme = collections.defaultdict(list)
    for k, m in enumerate(murs):
        par_forme[(m.lieu, m.no)].append(k)
    attente = []
    for c in commerces:
        x, z, metier, surete, rue, numero, vrai = c
        voie = mots_de_rue(rue)
        a = adresses.chercher(voie, numero, x, z)
        bati, sur = [], False
        if a and math.dist((x, z), a[:2]) < 400:
            x, z, bati, sur = a
        if not sur_la_carte(x, z):
            bilan["hors de la carte"] += 1
            continue
        bilan["adresse exacte" if sur else ("adresse voisine" if a else "position seule")] += 1
        choix = []
        for k in index.query(Point(x, z), predicate="dwithin", distance=38.0 if a else 45.0):
            m = murs[k]
            loin, devant, t = m.loin(x, z)
            cout = loin - 3.0 * (devant / max(loin, 0.5))
            if not any(meme_rue(voie, r[1]) for r in m.rues):
                cout += 9.0 if voie else 3.0
            if bati:
                cout += min(min(m.forme.distance(Point(q)) for q in bati), 9.0)
            if not m.rues:
                cout += 14.0
            cout += {0: 0.0, 1: 5.0, 2: 12.0, 3: 0.0}[m.sorte]
            if m.usage == "commerce" or m.etait:
                cout -= 3.0
            elif m.usage == "annexe":
                cout += 8.0
            choix.append((cout, k, t))
        choix.sort()
        attente.append((3 - surete, choix[0][0] if choix else 99.0, c + [round(x, 1), round(z, 1), sur], choix[:9]))
    attente.sort(key=lambda e: e[:2])
    ouverts = collections.defaultdict(list)
    for rang, cout, c, choix in attente:
        metier, surete = c[2], c[3]
        fait = False
        # Le même commerce relevé deux fois sous deux noms, ou dix cabinets dans le même immeuble : une vitrine suffit.
        if any(math.dist(c[7:9], q) < (ECARTS.get(metier, 9.0) if surete < 2 else 3.0) for q in ouverts[metier]):
            bilan["déjà un pareil à côté"] += 1
            continue
        for cout, k, t in choix:
            if cout > 40.0:
                break
            m = murs[k]
            maison = m.aire < 230 and m.usage == "logement" and m.epoque >= 2 and not m.etait
            if maison and (surete < 2 or metier not in DE_QUARTIER):
                bilan["chez soi, sans vitrine"] += 1
                fait = True
                break
            if surete < 2 and not (m.pris or m.usage == "commerce" or m.etait or (m.lieu == "centre" and m.sorte == 0)):
                bilan["plaque seulement"] += 1
                fait = True
                break
            large, mini = largeur(m, metier, alea)
            mini = min(mini, m.long - 0.5)
            if mini < 2.1 or libre(m) < mini:
                continue
            m.pris.append(Pose(t, max(min(large, m.long - 0.5), mini), mini, c, rang))
            bilan["posés"] += 1
            ouverts[metier].append(tuple(c[7:9]))
            fait = True
            break
        if not fait:
            bilan["sans place"] += 1
            bilan.setdefault("perdus", []).append(c)


def reserver_portes(murs, portes):
    """Les boutiques où l'on entre bâtissent leur devanture elles-mêmes : on leur garde la place."""
    for x, z, nx, nz in portes:
        m = min(murs, key=lambda m: m.loin(x, z)[0] + (0 if m.n[0] * nx + m.n[1] * nz > 0.9 else 50))
        loin, _, t = m.loin(x, z)
        if loin > 1.5:
            print("  porte sans mur :", x, z, round(loin, 1))
            continue
        m.pris.append(Pose(t, 4.3, 4.3, None, -1))


def inventer(murs, alea, bilan):
    """Dans les rues piétonnes et entre deux vraies boutiques, une façade nue reçoit un commerce inventé, ou un local à louer."""
    index = STRtree([Point(m.milieu()) for m in murs])
    tirage = [(m["cle"], p) for m in mt.METIERS for p in [dict(mode=9, bistrot=9, bar=5, coiffeur=5, cafe=5, bijouterie=3, chaussures=3, cadeaux=4, salon_the=3, deco=4,
              librairie=2, brocante=3, galerie=3, institut=3, sandwicherie=3, boulangerie=3, creperie=3, fromager=2, caviste=3, fleuriste=3, mercerie=2, jouets=2,
              disquaire=2, instruments=2, bd=1, friperie=3, maroquinerie=2, patissier=2, glacier=2, vacant=9, barbier=2, opticien=2, immobilier=2).get(m["cle"], 0)] if p]
    metiers, poids = zip(*tirage)
    for k, m in enumerate(murs):
        if m.sorte == 2 or not m.rues or m.haut < 3.0 or m.famille in (3, 7) and not m.pris:
            continue
        pieton = any(d < 14 and c in ("pedestrian", "living_street") for d, _, c, _ in m.rues)
        voisins = [murs[i] for i in index.query(Point(m.milieu()), predicate="dwithin", distance=24.0) if i != k]
        serres = sum(1 for v in voisins if v.pris) / max(len([v for v in voisins if v.rues and v.sorte == 0]), 1)
        chance = 0.62 * min(serres * 1.5, 1.0) if pieton else (0.45 if m.etait and serres > 0.5 else 0.0)
        if m.pris:
            ranger(m)
        for a, b in (trous(m) if m.pris else [[0.25, m.long - 0.25]]):
            while b - a > 4.0 and alea.random() < chance:
                autour = {p.quoi[2] for v in voisins + [m] for p in v.pris if p.quoi}
                metier = next((c for c in alea.choices(metiers, poids, k=8) if c not in autour), "vacant")
                large, mini = largeur(m, metier, alea)
                large = min(large, b - a)
                x, z = m.milieu(a + large * 0.5)
                m.pris.append(Pose(a + large * 0.5, large, min(mini, large), [x, z, metier, 2, "", 0, ""], 9))
                a += large
                bilan["inventés"] += 1
                if metier == "vacant":
                    bilan["dont à louer"] += 1


def finir(m, alea, noms, prismes, bilan):
    """Portes et fenêtres dans ce qui reste, puis l'écriture des panneaux de ce mur."""
    vraies = [p for p in m.pris if p.quoi]
    a_etages = m.haut > 5.6
    if a_etages and m.long > 5.4 and libre(m) > 1.3 and m.sorte != 1:
        # L'entrée des habitants, au bout qui gêne le moins.
        m.pris.append(Pose(alea.choice((0.0, m.long)), 1.3, 1.3, (PORTE,), 20))
    ranger(m)
    for a, b in trous(m):
        l = b - a
        if m.epoque < 2 and a_etages and 3.0 < l and alea.random() < 0.22:
            m.pris.append(Pose((a + b) * 0.5, 2.8, 2.8, (COCHERE,), 30))
            m.pris[-1].x = a + (l - 2.8) * 0.5
        elif l > 1.7:
            n = max(int(l / 2.5), 1)
            for i in range(n):
                p = Pose(0, 1.35, 1.35, (FENETRE,), 30)
                p.x = a + l * (i + 0.5) / n - 0.675
                m.pris.append(p)
    m.pris.sort(key=lambda p: p.x)
    res = []
    for k, p in enumerate(m.pris):
        if p.quoi is None:
            continue
        xa, za = m.milieu(p.x)
        xb, zb = m.milieu(p.x + p.large)
        lieu = [round(v, 2) for v in (xa, za, xb, zb)]
        graine = alea.randrange(256)
        if len(p.quoi) == 1:
            teinte = BOIS_DE_PORTE[(m.graine // 3) % len(BOIS_DE_PORTE)]
            res.append(lieu + [p.quoi[0], 0, teinte, 0, 2, graine, -1, -1, -1])
            continue
        no = mt.NUMERO[p.quoi[2]]
        f = mt.METIERS[no]
        styles = [s for s in f["styles"] if s != mt.PIERRE or m.famille in (0, 4)] or [mt.VERRE]
        if m.famille == 3 or m.epoque == 3:
            styles = [s for s in styles if s != mt.BOIS] or [mt.CAISSON]
        style = alea.choice(styles)
        teinte, lettres = alea.choice(f["teintes"])
        porte = alea.choice((0, 0, 1, 2, 2, 3, 4, 4)) if p.large < 8 else alea.choice((1, 2, 3))
        res.append(lieu + [style, no, teinte, lettres, porte, graine] + list(noms.choisir(no, (xa + xb) * 0.5, (za + zb) * 0.5, alea)))
        bilan["vitrines"] += 1
    if not res and len(vraies) == len(m.pris):
        return
    p = prismes[m.no]
    while len(p) < 9:
        p.append([])
    if len(p) < 10:
        p.append([])
    p[9] += res
    p[6] |= 2
    for c in m.cotes:
        while len(p[8]) <= c:
            p[8].append(0)
        p[8][c] = RUE_COMMERCANTE


def main():
    centre, sud, liste, ign, brut_gare, brut_sud, centre_sortie, sud_sortie = sys.argv[1:9]
    alea = random.Random(49610)
    bilan = collections.Counter()
    ville = json.load(open(centre, encoding="utf-8"))
    paquet = es.Paquet(sud)
    lieux = {"centre": ville["prismes"]}
    for cle in paquet.table["carres"]:
        lieux[cle] = paquet.carre(*(int(v) for v in cle.split("_")))["prismes"]
    murs, obstacles, hauts = [], [], []
    for lieu, prismes in lieux.items():
        for p in prismes:
            if len(p) > 9:
                p[9:] = []
            if p[0] == "b" and p[2] < 2.3 and p[3] > 1.1:
                a = p[4]
                g = Polygon(list(zip(a[0][0::2], a[0][1::2])), [list(zip(b[0::2], b[1::2])) for b in a[1:]])
                obstacles.append(g)
                if p[3] > 2.2:
                    hauts.append(g.buffer(-0.3))
        lire_murs(lieu, prismes, murs)
    print(len(murs), "pans de mur,", len(obstacles), "obstacles", flush=True)
    murs = degager(murs, obstacles)
    hauts = [g for g in hauts if not g.is_empty]
    axes = lire_rues(sorted({brut_gare, brut_sud}))
    border(murs, axes, hauts)
    print(len(murs), "dégagés, dont", sum(1 for m in murs if m.rues), "sur une rue", flush=True)
    # Ce que l'IGN sait de chaque bâtiment : commerce, logement ou annexe.
    usages, formes = [], []
    for o in cv.lire(ign, "batiment"):
        u = o.get("usage_1") or ""
        sorte = "commerce" if u.startswith("Commercial") else ("logement" if u.startswith("Résid") else ("annexe" if u == "Annexe" else ""))
        if sorte and not (sorte == "logement" and "ommercial" in (o.get("usage_2") or "")):
            formes.append(cv.vers_local(shapely.force_2d(swkt.loads(o["wkt"]))))
            usages.append(sorte)
        elif sorte:
            formes.append(cv.vers_local(shapely.force_2d(swkt.loads(o["wkt"]))))
            usages.append("commerce")
    index = STRtree(formes)
    qui, quoi = index.query(shapely.points([m.milieu(None, -0.8) for m in murs]), predicate="intersects")
    for k, i in zip(qui, quoi):
        murs[k].usage = usages[i]
    connus = json.load(open(liste, encoding="utf-8"))
    if etendue.ZONE == "sud":
        portes = [(e["x"], e["z"], e["nx"], e["nz"]) for e in ville["interieurs"] if e.get("type")] + PORTES_DU_JEU
        reserver_portes(murs, portes)
    else:
        # Un morceau ajouté plus tard (le centre donné est alors vide) : ses seuls commerces, les autres sont déjà posés.
        ici = etendue.region(etendue.ICI["carres"])
        connus = [c for c in connus if ici.contains(Point(c[0], c[1]))]
    adresses = Adresses(ign)
    poser_vrais(murs, connus, adresses, alea, bilan)
    print({k: v for k, v in bilan.items() if k != "perdus"}, flush=True)
    inventer(murs, alea, bilan)
    # Les immeubles sans boutique redeviennent de simples maisons.
    for prismes in lieux.values():
        for p in prismes:
            if p[0] == "b" and p[6] & 3 == 3:
                p[6] &= ~2
                if len(p) > 8:
                    p[8] = [0 if c == RUE_COMMERCANTE else c for c in p[8]]
    noms = Enseignes()
    touches = set()
    for m in murs:
        if m.pris:
            finir(m, alea, noms, lieux[m.lieu], bilan)
            touches.add(m.lieu)
    perdus = bilan.pop("perdus", [])
    print(dict(bilan))
    print("sans place, par métier :", collections.Counter(c[2] for c in perdus).most_common(20))
    for cle in paquet.table["carres"]:
        paquet.change(*(int(v) for v in cle.split("_")))
    paquet.ecrire(sud_sortie)
    with open(centre_sortie, "w", encoding="utf-8") as f:
        json.dump(ville, f, ensure_ascii=False, separators=(",", ":"))
    if len(sys.argv) > 9:
        with open(sys.argv[9], "w", encoding="utf-8") as f:
            json.dump({"perdus": perdus, "murs": [[m.lieu, m.no, m.a, m.milieu(m.long), m.sorte, m.famille, m.epoque, [[p.x, p.large, p.quoi] for p in m.pris],
                                                  [r[3] for r in m.rues[:3]]] for m in murs if m.pris]}, f, ensure_ascii=False)


if __name__ == "__main__":
    main()
