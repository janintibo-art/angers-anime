"""Fabrique le réseau de transports (donnees/reseau.json) : graphe des rues, bus, tram, taxis.

Utilisation : python3 outils/transports/fabriquer_reseau.py dossier_brut donnees/angers_centre.json donnees/reseau.json
Le dossier brut vient de telecharger_overture.py. Chaque rue garde son sens de circulation.

- Bus : pour chaque arrêt, la rue dont le trottoir de droite porte l'arrêt, puis le plus court
  chemin de l'un à l'autre en respectant les sens uniques.
- Tram : les tronçons de rails de la ville, mis bout à bout, et la place de chaque vrai arrêt.
- Taxis : les stations, le long du trottoir de droite ; le jeu calcule lui-même les trajets.

Les noms des lieux sont ceux de la ville ; les compagnies, elles, sont inventées par le jeu.
"""
import collections
import heapq
import json
import math
import os
import sys

from shapely import wkt as swkt
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import substring
from shapely.strtree import STRtree

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import construire_ville as cv  # noqa: E402

ZONE = box(cv.ZONE.bounds[0], cv.ZONE.bounds[1], cv.ZONE.bounds[2], 850.0)
MARGE = 6.0                     # aucun trajet ne s'approche davantage du mur invisible
# Coût d'un mètre selon la rue : les grands axes d'abord, les ruelles en dernier recours.
COUTS = {"trunk": 1.0, "primary": 1.0, "secondary": 1.0, "tertiary": 1.05, "residential": 1.5, "unclassified": 1.4, "living_street": 3.0, "parvis": 9.0}
GRANDS_AXES = ("trunk", "primary", "secondary", "tertiary")
VITESSES = {"trunk": 13.0, "primary": 12.5, "secondary": 12.5, "tertiary": 11.0, "residential": 8.5, "unclassified": 8.5, "living_street": 5.5, "parvis": 5.0}

# Les arrêts du bus, dans l'ordre de la tournée (vrais arrêts d'OpenStreetMap, à quelques mètres près).
ARRETS_BUS = [
    ("Gare Saint-Laud", -134, 621), ("Académie", -205, 238), ("Château", -347, 113),
    ("Cœur de Maine", -128, -257), ("Beaurepaire", -223.5, -352.3),
    ("La Doutre", -506, -262), ("Château, côté Maine", -236, 200), ("Roi René", -153, 247), ("Lices", 79, 376),
    ("Foch Haras", 302, 379), ("Foch Saint-Aubin", 450, 218), ("Foch Maison Bleue", 553, 105),
    ("Lorraine", 617, 36), ("Foch Maison Bleue, retour", 536, 84), ("Foch Saint-Aubin, retour", 373, 260),
    ("Foch Haras, retour", 283, 360), ("Les Gares", 21, 562),
]


# Lignes de tram : un point de départ, des points de passage, un point d'arrivée, et le nom des
# terminus qui tombent au bord de la carte (sinon la rame fait demi-tour au dernier arrêt).
LIGNES_TRAM = [
    {"id": "R1", "nom": "R", "terminus": ("Le Quai", "Létanduère"),
     "trace": [(-790, -202), (-220, -470), (52, -422), (126, -368), (302, -112), (514, 125), (508, 136), (139, 549), (56, 742), (70, 850)]},
    {"id": "R2", "nom": "R", "terminus": ("Le Quai", ""),
     "trace": [(-790, -196), (-210, -456), (54, -418), (126, -368), (302, -112), (505, 135), (138, 546), (47, 696)]},
    {"id": "E", "nom": "E", "terminus": ("Foch Maison Bleue", "Mendès France"), "trace": [(508, 136), (790, -316)]},
]
DEMI_RAME = 18.0                # une rame de 31 m s'arrête au plus près du bout des rails
ARRETS_TRAM = [
    ("La Doutre", -349, -406), ("Molière", 31, -394.5), ("Ralliement", 330.6, -73.4),
    ("Foch Maison Bleue", 477.5, 167), ("Foch Haras", 258.5, 407.5), ("Les Gares", 44, 662.5),
    ("Hôtel de Ville", 700, -135),
]

# Le dépose-minute du parvis, devant la façade de la gare : la station de taxis s'y trouve.
PARVIS = [(-85, 604), (-83.5, 612), (-84, 621), (-83, 628), (-80, 631.5), (-75, 632.3), (-66, 631), (-49, 629), (-39, 627.8),
          (7, 622), (17.5, 619.6), (21.5, 615.5), (22, 609), (22.3, 601), (24.5, 594), (30, 586)]
STATIONS = [
    ("gare", "la gare", -58, 632), ("chateau", "le château", -232, 176), ("cathedrale", "la cathédrale", 63, 24),
    ("saint_aubin", "la tour Saint-Aubin", 187, 181), ("ralliement", "la place du Ralliement", 396, -65),
    ("trinite", "l'église de la Trinité, dans la Doutre", -390, -489), ("mairie", "l'hôtel de ville", 708, -131),
]


def lire_rues(dossier):
    noeuds, positions, rues = {}, [], []
    noms = []

    def noeud(cle, xy):
        if cle not in noeuds:
            noeuds[cle] = len(positions)
            positions.append((cv.r2(xy[0]), cv.r2(xy[1])))
        return noeuds[cle]

    dedans = box(ZONE.bounds[0] + MARGE, ZONE.bounds[1] + MARGE, ZONE.bounds[2] - MARGE, ZONE.bounds[3] - MARGE)
    for r in cv.lire(dossier, "segments"):
        if r["subtype"] != "road" or r.get("class") not in COUTS:
            continue
        ligne = cv.vers_local(swkt.loads(r["wkt"]))
        if not ligne.intersects(ZONE):
            continue
        interdits = set()
        for a in r.get("access_restrictions") or []:
            quand = a.get("when") or {}
            if a.get("access_type") == "denied" and quand.get("heading") and not any(quand.get(k) for k in ("mode", "using", "during")):
                interdits.add(quand["heading"])
        tunnel = any("is_tunnel" in d.get("values", []) for d in r.get("road_flags") or [])
        if len(interdits) == 2 or tunnel:
            continue
        nom = cv.nom_de(r)
        if nom not in noms:
            noms.append(nom)
        points = sorted((c["at"], c["connector_id"]) for c in r["connectors"])
        for (a, ia), (b, ib) in zip(points, points[1:]):
            if b - a < 1e-9:
                continue
            bout = substring(ligne, a * ligne.length, b * ligne.length)
            if bout.geom_type != "LineString" or bout.length < 0.05 or not dedans.contains(bout):
                continue
            bout = bout.simplify(0.12)
            sens = 0 if not interdits else (1 if "backward" in interdits else -1)
            rues.append({"a": noeud(ia, bout.coords[0]), "b": noeud(ib, bout.coords[-1]), "classe": r["class"], "sens": sens,
                         "largeur": cv.LARGEURS[r["class"]], "nom": noms.index(nom), "ligne": bout})
    # Le parvis de la gare, relié à l'avenue par ses deux bouts.
    def plus_proche(p):
        return min((i for r in rues if r["classe"] in GRANDS_AXES for i in (r["a"], r["b"])), key=lambda i: math.dist(positions[i], p))
    a, b = plus_proche(PARVIS[0]), plus_proche(PARVIS[-1])
    noms.append("Parvis de la gare")
    rues.append({"a": a, "b": b, "classe": "parvis", "sens": 1, "largeur": 4.0, "nom": len(noms) - 1,
                 "ligne": LineString([positions[a]] + PARVIS[1:-1] + [positions[b]])})
    return positions, rues, noms


def voisins(rues):
    """Pour chaque nœud : (nœud suivant, coût, rue, sens de parcours)."""
    suite = collections.defaultdict(list)
    for k, r in enumerate(rues):
        cout = r["ligne"].length * COUTS[r["classe"]]
        if r["sens"] >= 0:
            suite[r["a"]].append((r["b"], cout, k, 1))
        if r["sens"] <= 0:
            suite[r["b"]].append((r["a"], cout, k, -1))
    return suite


def composante(suite, depart):
    """Les nœuds qu'on peut atteindre depuis `depart` et d'où l'on peut y revenir : jamais de cul-de-sac."""
    def visiter(adjacence):
        vus, pile = {depart}, [depart]
        while pile:
            for j in adjacence.get(pile.pop(), ()):
                if j not in vus:
                    vus.add(j)
                    pile.append(j)
        return vus
    aller = {i: [v[0] for v in l] for i, l in suite.items()}
    retour = collections.defaultdict(list)
    for i, l in aller.items():
        for j in l:
            retour[j].append(i)
    return visiter(aller) & visiter(retour)


def arete_de_l_arret(rues, x, z, classes=GRANDS_AXES):
    """La rue, et son sens, qui longe l'arrêt en l'ayant à sa droite ; et la place de l'arrêt sur le trottoir."""
    p, mieux = Point(x, z), None
    for k, r in enumerate(rues):
        if r["classe"] not in classes:
            continue
        l = r["ligne"]
        d = l.distance(p)
        if d > 16:
            continue
        for s in (1, -1):
            if r["sens"] == -s:
                continue
            t = l.project(p)
            u, v = l.interpolate(max(t - 1, 0)), l.interpolate(min(t + 1, l.length))
            q = l.interpolate(t)
            a_droite = ((v.x - u.x) * (z - q.y) - (v.y - u.y) * (x - q.x)) * s > 0
            if a_droite and (mieux is None or d < mieux[0]):
                # Le trottoir est au-delà du bord de la chaussée, même si l'arrêt a été relevé sur la rue.
                recul = max(d, r["largeur"] / 2 + 1.3)
                n = math.hypot(v.x - u.x, v.y - u.y)
                trottoir = (cv.r2(q.x - (v.y - u.y) / n * s * recul), cv.r2(q.y + (v.x - u.x) / n * s * recul))
                mieux = (d, k, s, trottoir, cv.r2(t if s > 0 else l.length - t))
    return mieux


def chemin(suite, depart, arrivee, venant_de):
    tas, vus, n = [(0.0, 0, depart, None, venant_de, None)], {}, 0
    while tas:
        cout, _, i, avant, ancien, rue = heapq.heappop(tas)
        if i in vus:
            continue
        vus[i] = (avant, rue)
        if i == arrivee:
            break
        for j, c, k, s in suite[i]:
            if j != ancien and j not in vus:          # pas de demi-tour sur place
                n += 1
                heapq.heappush(tas, (cout + c, n, j, i, i, (k, s)))
    trace = []
    while vus[arrivee][0] is not None:
        trace.append(vus[arrivee][1])
        arrivee = vus[arrivee][0]
    return trace[::-1]


def tournee(rues, suite):
    """La boucle du bus : liste de (rue, sens), et le numéro de la rue de chaque arrêt."""
    aretes, poses = [], []
    for nom, x, z in ARRETS_BUS:
        m = arete_de_l_arret(rues, x, z)
        if m is None:
            sys.exit("Aucune rue le long de l'arrêt %s" % nom)
        aretes.append((m[1], m[2]))
        poses.append(m[3] + (m[4],))
    boucle, places = [aretes[0]], [0]
    for avant, apres in zip(aretes, aretes[1:] + aretes[:1]):
        if avant != apres:
            fin = rues[avant[0]]["b" if avant[1] > 0 else "a"]
            venant = rues[avant[0]]["a" if avant[1] > 0 else "b"]
            debut = rues[apres[0]]["a" if apres[1] > 0 else "b"]
            if fin != debut:
                boucle += chemin(suite, fin, debut, venant)
            boucle.append(apres)
        places.append(len(boucle) - 1)
    boucle.pop()                                        # la boucle est fermée : le premier tronçon ne compte qu'une fois
    return boucle, places[:-1], poses


GABARITS = {"abribus": (3.4, 1.6), "terrasse": (3.2, 1.6), "voiture_garee": (4.2, 1.9), "banc": (1.8, 0.7), "arceau": (0.9, 0.3),
            "panneau_ville": (2.6, 0.3)}
RAYONS = {"lampadaire": 0.2, "borne_incendie": 0.25, "poubelle": 0.35, "potelet": 0.15, "statue": 1.0, "feu": 0.2,
          "boite_lettres": 0.35, "fontaine": 0.3, "poteau_tram": 0.25}
A_PART = ("poteau_bus", "distributeur", "borne_taxi")     # posés ensuite, hors des passages, par placer_stations.py
LIBRE_MAX = 9.0


def obstacles(ville):
    """Tout ce qu'un véhicule pourrait accrocher : murs, mobilier, troncs d'arbres."""
    res = []
    for p in ville["prismes"]:
        if p[0] in ("b", "x") and p[2] < 2.8 and p[3] > 0.3:
            res.append(Polygon(list(zip(p[4][0][0::2], p[4][0][1::2]))).buffer(0))
    for sorte, liste in ville["objets"].items():
        for o in liste if sorte not in A_PART else ():
            if sorte in RAYONS:
                res.append(Point(o[0], o[1]).buffer(RAYONS[sorte]))
            else:
                l, e = GABARITS[sorte]
                c, s = math.cos(o[2]), math.sin(o[2])
                res.append(Polygon([(o[0] + c * a - s * b, o[1] + s * a + c * b)
                                    for a, b in ((l / 2, e / 2), (-l / 2, e / 2), (-l / 2, -e / 2), (l / 2, -e / 2))]))
    return res + [Point(a[0], a[1]).buffer(0.4 * a[2]) for a in ville["arbres"]]


# Passages trop étroits pour une voiture une fois les façades dessinées : les taxis font le tour.
A_EVITER = [(-462, -502)]


def degager(rues, ville):
    """Pour chaque rue : la largeur libre à gauche et à droite de son axe (dans le sens des points)."""
    choses = obstacles(ville)
    index = STRtree(choses)
    for r in rues:
        libre = [LIBRE_MAX, LIBRE_MAX]
        l = r["ligne"]
        for n, cote in enumerate(("left", "right")):
            # Repère direct de shapely (y vers le haut) : sa gauche est la droite du jeu (z vers le bas).
            bande = l.buffer(LIBRE_MAX, cap_style="flat", single_sided=True) if cote == "left" else l.buffer(-LIBRE_MAX, cap_style="flat", single_sided=True)
            for i in index.query(bande, predicate="intersects"):
                bout = choses[i].intersection(bande)
                if bout.area > 0.002:
                    libre[1 - n] = min(libre[1 - n], l.distance(bout))
        r["libre"] = [cv.r2(v) for v in libre]          # [gauche, droite]
        etroit = sum(libre) < 2.6 or any(l.distance(Point(p)) < 4 for p in A_EVITER)
        r["cout"] = COUTS[r["classe"]] * (20.0 if etroit else 1.0)


def stations(rues):
    """Où attendent les taxis : (id, nom, rue, sens, distance le long de la rue)."""
    res = []
    for cle, nom, x, z in STATIONS:
        p = Point(x, z)
        k = min((i for i, r in enumerate(rues) if (r["classe"] == "parvis") == (cle == "gare")), key=lambda i: rues[i]["ligne"].distance(p))
        l = rues[k]["ligne"]
        d = l.project(p)
        u, v, q = l.interpolate(max(d - 1, 0)), l.interpolate(min(d + 1, l.length)), l.interpolate(d)
        a_droite = (v.x - u.x) * (z - q.y) - (v.y - u.y) * (x - q.x) > 0
        s = rues[k]["sens"] or (1 if a_droite else -1)
        res.append([cle, nom, (k + 1) * s, cv.r2(d if s > 0 else l.length - d)])
    return res


def lignes_de_tram(ville):
    """Met bout à bout les tronçons de rails de chaque ligne, puis y place les arrêts."""
    troncons = []
    for plat in ville["lignes"]["tram"]:
        l = list(zip(plat[0::2], plat[1::2]))
        troncons += [l, l[::-1]]
    lignes = []
    for fiche in LIGNES_TRAM:
        points = []
        for debut, fin in zip(fiche["trace"], fiche["trace"][1:]):
            if math.dist(debut, fin) < 20:
                continue                                # petit aiguillage entre deux tronçons
            l = min(troncons, key=lambda t: math.dist(t[0], debut) + math.dist(t[-1], fin))
            if math.dist(l[0], debut) + math.dist(l[-1], fin) > 45:
                sys.exit("Ligne %s : aucun rail de %s à %s" % (fiche["id"], debut, fin))
            points += [p for p in l if not points or math.dist(p, points[-1]) > 0.3]
        trace = LineString(points)
        arrets = []
        for nom, x, z in ARRETS_TRAM:
            if trace.distance(Point(x, z)) < 9:
                arrets.append([nom, cv.r2(trace.project(Point(x, z)))])
        arrets.sort(key=lambda a: a[1])
        if fiche["terminus"][0]:
            arrets.insert(0, [fiche["terminus"][0], DEMI_RAME])
        if fiche["terminus"][1]:
            arrets.append([fiche["terminus"][1], cv.r2(trace.length - DEMI_RAME)])
        lignes.append({"id": fiche["id"], "nom": fiche["nom"], "arrets": arrets, "voie_unique": [],
                       "trace": trace, "points": [cv.r2(c) for p in trace.coords for c in p]})
    # Voie unique : les deux trams de la ligne R ne doivent pas s'y croiser.
    for l, autre in ((lignes[0], lignes[1]), (lignes[1], lignes[0])):
        commun = [d for d in range(0, int(l["trace"].length)) if autre["trace"].distance(l["trace"].interpolate(d)) < 1.2]
        l["voie_unique"] = [commun[0], commun[-1]] if commun else []
    for l in lignes:
        l["longueur"] = cv.r2(l.pop("trace").length)
    return lignes


def main():
    dossier, fichier_ville, sortie = sys.argv[1:4]
    with open(fichier_ville) as f:
        ville = json.load(f)
    positions, rues, noms = lire_rues(dossier)
    suite = voisins(rues)
    gare = min((r for r in rues if r["classe"] in GRANDS_AXES), key=lambda r: r["ligne"].distance(Point(-134, 621)))["a"]
    utiles = composante(suite, gare)
    gardees = [r for r in rues if r["a"] in utiles and r["b"] in utiles]
    rang = {i: n for n, i in enumerate(sorted(utiles))}
    for r in gardees:
        r["a"], r["b"] = rang[r["a"]], rang[r["b"]]
    rues, suite = gardees, voisins(gardees)
    boucle, places, poses = tournee(rues, suite)
    degager(rues, ville)
    longueur = sum(rues[k]["ligne"].length for k, _ in boucle)
    resultat = {
        "source": "Overture Maps / OpenStreetMap (ODbL)",
        "noeuds": [c for i in sorted(utiles) for c in positions[i]],
        # [début, fin, sens (0 double, 1 ou -1 sens unique), largeur, vitesse, coût au mètre, nom,
        #  place libre à gauche, à droite, points…]
        "rues": [[r["a"], r["b"], r["sens"], r["largeur"], VITESSES[r["classe"]], r["cout"], r["nom"]] + r["libre"]
                 + [cv.r2(c) for p in r["ligne"].coords for c in p] for r in rues],
        "noms": noms,
        "bus": {"boucle": [(k + 1) * s for k, s in boucle],        # numéro de rue à partir de 1, négatif = à rebours
                # [nom, x, z sur le trottoir, rang de la rue dans la boucle, distance le long de cette rue]
                "arrets": [[arret[0], poses[n][0], poses[n][1], places[n], poses[n][2]] for n, arret in enumerate(ARRETS_BUS)]},
        "tram": lignes_de_tram(ville),
        "taxis": stations(rues),
    }
    with open(sortie, "w") as f:
        json.dump(resultat, f, ensure_ascii=False, separators=(",", ":"))
    print("rues", len(rues), "sur", len(gardees), "nœuds", len(utiles), "taille", round(os.path.getsize(sortie) / 1024), "Ko")
    print("bus : boucle de %d m, %d tronçons, %d arrêts" % (longueur, len(boucle), len(places)))
    for l in resultat["tram"]:
        print("tram", l["id"], l["longueur"], "m, voie unique", l["voie_unique"], "arrêts", l["arrets"])
    print("taxis", resultat["taxis"])
    for k, s in boucle:
        gauche, droite = rues[k]["libre"] if s > 0 else rues[k]["libre"][::-1]
        if droite < 1.5 or gauche + droite < 3.1:
            print("  bus à l'étroit", noms[rues[k]["nom"]], [cv.r2(c) for c in rues[k]["ligne"].interpolate(0.5, normalized=True).coords[0]], "gauche", gauche, "droite", droite)


if __name__ == "__main__":
    main()
