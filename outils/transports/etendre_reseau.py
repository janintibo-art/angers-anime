"""Prolonge le réseau de transports vers le sud, jusqu'à Mûrs-Érigné : rues, tram, bus 1480, taxis.

Utilisation : python3 outils/transports/etendre_reseau.py dossier_brut reseau_du_centre.json donnees/reseau.json
Le dossier brut vient de `telecharger_overture.py dossier sud` ; le premier reseau.json, de fabriquer_reseau.py.
ANGERS_ZONE=ouest (v56) : part du réseau du sud et n'y ajoute que des rues et des stations de taxi. Le premier paramètre est
alors une liste, dossier_brut_ouest,dossier_brut_du_centre : la voie des berges, qui ne menait nulle part tant que la carte
s'arrêtait là, rejoint le réseau jusque sous le château.

Les rues du centre gardent leur numéro et leur place : celles du sud s'ajoutent derrière, et se
branchent sur les carrefours existants. Viennent ensuite outils/fabriquer_sud.py, exporter_trajets.gd,
puis equiper_sud.py, qui pose les poteaux et dégage la route du bus.
"""
import heapq
import json
import math
import os
import sys

from shapely import wkt as swkt
from shapely.geometry import LineString, Point, box
from shapely.ops import substring, unary_union

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import construire_ville as cv  # noqa: E402
import etendue  # noqa: E402
import fabriquer_sud as fs  # noqa: E402
import fabriquer_reseau as fr  # noqa: E402

r2 = cv.r2
MARGE = 6.0
ENTRE = 0.02                 # le centre et ses voisins se touchent à un cheveu près
TERRAIN = unary_union([box(*fr.ZONE.bounds).buffer(ENTRE, join_style="mitre"), fs.REGION.buffer(0.01), fs.FAITS.buffer(0.01)]).buffer(-MARGE, join_style="mitre")
# Ce que le réseau connaît déjà : le centre, et le sud quand on ajoute l'ouest.
CONNU = unary_union([box(*fr.ZONE.bounds), fs.FAITS.buffer(0.01)]).buffer(-MARGE, join_style="mitre")
FAUBOURG = dict(fr.VITESSES, trunk=16.0, primary=14.0, secondary=13.5, tertiary=12.0)

# La ligne 1480, de la gare à la Roche de Mûrs et retour : vrais arrêts, à quelques mètres près.
LIGNE, TERMINUS = "1480", "La Roche de Mûrs"
ARRETS_BUS = [
    ("Les Gares", 21, 562), ("André Leroy", 523, 644.8), ("Rabelais", 683.5, 992.4), ("Volney", 1301.5, 1096.2), ("Madeleine", 1536.8, 1268.6),
    ("Justices", 2235.8, 1906.7), ("Athlétis", 2074, 3219.3), ("Authion", 2058.2, 4324.9), ("Château des Ponts-de-Cé", 2275.8, 4989.3),
    ("Loire", 2452, 5846.5), ("Louet", 2422, 6451.3), ("Château d'Érigné", 2258.4, 7116.9), ("Érigné", 1949.1, 7686.2),
    ("Mairie de Mûrs-Érigné", 1424.1, 7619.5), ("La Roche de Mûrs", 964.1, 7765.5),
    ("Mairie de Mûrs-Érigné, retour", 1463.2, 7617.7), ("Érigné, retour", 1913.2, 7728.7), ("Château d'Érigné, retour", 2275.3, 7105.4),
    ("Louet, retour", 2429.4, 6467.4), ("Loire, retour", 2457.2, 5736.6), ("Château des Ponts-de-Cé, retour", 2307.7, 5018.4),
    ("Authion, retour", 2071.2, 4331.5), ("Athlétis, retour", 2102.6, 3201.5), ("Justices, retour", 2215.8, 1873.3), ("Madeleine, retour", 1533.2, 1250.2),
    ("Volney, retour", 1354.9, 1117.2), ("Rabelais, retour", 686, 972.8), ("André Leroy, retour", 564, 667.3), ("Paul Bert", 263, 463.9),
]
# Les deux rames de la ligne R continuent après la gare, chacune sur sa voie, jusqu'à leur terminus.
ARRETS_TRAM = [("La Fayette", 98, 1068), ("Strasbourg", 148, 1484), ("Bamako", -27, 2030), ("Jean XXIII", -514, 2425), ("Jean Vilar", -473, 2834),
               ("La Roseraie", 153, 2952)]
STATIONS = [
    ("roseraie", "La Roseraie", 130, 2935), ("madeleine", "la Madeleine", 1480, 1215), ("ponts_de_ce", "le château des Ponts-de-Cé", 2262, 4965),
    ("erigne", "Érigné", 1960, 7665), ("roche", "la Roche de Mûrs", 905, 7640),
]
STATIONS_DE_L_OUEST = [
    ("balzac", "le parc Balzac", -1010, 45), ("lac", "le lac de Maine", -2830, 1255), ("baumette", "la Baumette", -2330, 2215), ("belligan", "le manoir de Belligan", -2330, 3560),
]


def lire_rues(anciennes, positions):
    """Les rues que le réseau n'a pas encore : [a, b, classe, sens, nom, ligne], et les nouveaux carrefours."""
    connus = {(round(x, 1), round(z, 1)): i for i, (x, z) in enumerate(positions)}
    deja = {}
    for r in anciennes:
        deja.setdefault((min(r["a"], r["b"]), max(r["a"], r["b"])), []).append(r["ligne"].length)
    noeuds, rues = {}, []

    def noeud(cle, xy):
        if cle not in noeuds:
            for dx in (0.0, 0.1, -0.1):
                for dz in (0.0, 0.1, -0.1):
                    k = connus.get((round(xy[0] + dx, 1), round(xy[1] + dz, 1)))
                    if k is not None and math.dist(positions[k], xy) < 0.06:
                        noeuds[cle] = k
                        return k
            noeuds[cle] = len(positions)
            positions.append((r2(xy[0]), r2(xy[1])))
        return noeuds[cle]

    for r in fs.D["segments"].liste:
        if r["subtype"] != "road" or r.get("class") not in fr.COUTS:
            continue
        ligne = r["g"]
        if not ligne.intersects(TERRAIN):
            continue
        interdits = set()
        for a in r.get("access_restrictions") or []:
            quand = a.get("when") or {}
            if a.get("access_type") == "denied" and quand.get("heading") and not any(quand.get(k) for k in ("mode", "using", "during")):
                interdits.add(quand["heading"])
        tunnel = any("is_tunnel" in d.get("values", []) for d in r.get("road_flags") or [])
        if len(interdits) == 2 or tunnel:
            continue
        points = sorted((c["at"], c["connector_id"]) for c in r["connectors"])
        for (a, ia), (b, ib) in zip(points, points[1:]):
            if b - a < 1e-9:
                continue
            bout = substring(ligne, a * ligne.length, b * ligne.length)
            if bout.geom_type != "LineString" or bout.length < 0.05 or not TERRAIN.contains(bout):
                continue
            vieux = CONNU.contains(bout)
            if vieux and (etendue.ZONE == "sud" or r["class"] != "trunk"):
                continue
            bout = bout.simplify(0.15)
            sens = 0 if not interdits else (1 if "backward" in interdits else -1)
            na, nb = noeud(ia, bout.coords[0]), noeud(ib, bout.coords[-1])
            if vieux and any(abs(l - bout.length) < 1.0 for l in deja.get((min(na, nb), max(na, nb)), [])):
                continue
            rues.append({"a": na, "b": nb, "classe": r["class"], "sens": sens,
                         "largeur": cv.LARGEURS[r["class"]], "nom": r["nom"], "ligne": bout})
    return rues


def boucle_du_bus(rues, suite):
    """Comme fabriquer_reseau.tournee(), sur toute la carte : la boucle, la rue et le trottoir de chaque arrêt."""
    fr.ARRETS_BUS = ARRETS_BUS
    axes = fr.GRANDS_AXES
    fr.GRANDS_AXES = axes + ("residential", "unclassified")
    try:
        return fr.tournee(rues, suite)
    finally:
        fr.GRANDS_AXES = axes


def voie_du_tram(depuis):
    """Les vrais rails, du bout de la voie dans le centre jusqu'à La Roseraie, par le plus court."""
    voisins = {}

    def relier(a, b):
        d = math.dist(a, b)
        if d > 0:
            voisins.setdefault(a, {})[b] = d
            voisins.setdefault(b, {})[a] = d

    depart = Point(depuis)
    for o in fs.D["segments"].liste:
        if o["subtype"] != "rail" or o.get("class") != "tram":
            continue
        pts = [(round(x, 2), round(z, 2)) for x, z in o["g"].coords]
        if o["g"].distance(depart) < 0.5:                # le bout de la ligne tombe au milieu d'un rail
            d = o["g"].project(depart)
            n = next(k for k in range(1, len(pts)) if o["g"].project(Point(pts[k])) >= d - 0.01)
            pts.insert(n, (round(depuis[0], 2), round(depuis[1], 2)))
        for a, b in zip(pts, pts[1:]):
            relier(a, b)
    ici = (round(depuis[0], 2), round(depuis[1], 2))
    quai = Point(ARRETS_TRAM[-1][1:])
    buts = {p for p in voisins if math.dist(p, quai.coords[0]) < 6}
    tas, vus, but = [(0.0, ici, None)], {}, None
    while tas and but is None:
        d, p, avant = heapq.heappop(tas)
        if p in vus:
            continue
        vus[p] = avant
        if p in buts:
            but = p
        for q, l in voisins[p].items():
            # Au départ, on va vers le sud ; ensuite, jamais de demi-tour serré sur un aiguillage.
            if q in vus or (avant is None and q[1] < p[1]):
                continue
            if avant is not None and (p[0] - avant[0]) * (q[0] - p[0]) + (p[1] - avant[1]) * (q[1] - p[1]) < 0:
                continue
            heapq.heappush(tas, (d + l, q, p))
    if but is None:
        sys.exit("Aucun rail ne mène de %s à La Roseraie ; le plus loin atteint : %s" % (ici, min(vus, key=lambda p: quai.distance(Point(p)))))
    trace = [but]
    while vus[trace[-1]] is not None:
        trace.append(vus[trace[-1]])
    trace = trace[::-1]
    # Quelques mètres de plus au terminus, pour que la rame s'arrête au milieu du quai.
    (ax, az), (bx, bz) = trace[-2], trace[-1]
    n = math.dist(trace[-2], trace[-1])
    trace.append((r2(bx + (bx - ax) / n * 18), r2(bz + (bz - az) / n * 18)))
    return trace


def degager(rues):
    """La place libre de chaque côté : dans le sud, rien n'est posé sur les rues, sauf des maisons au bord."""
    murs = fs.D["buildings"]
    for r in rues:
        bord = r["largeur"] / 2 + 0.45
        libre = [bord, bord]
        for n, signe in enumerate((1, -1)):              # voir fabriquer_reseau.degager : gauche de shapely = droite du jeu
            bande = r["ligne"].buffer(signe * bord, cap_style="flat", single_sided=True)
            for o in murs.dans(bande):
                bout = o["g"].intersection(bande)
                if bout.area > 0.02:
                    libre[1 - n] = min(libre[1 - n], r["ligne"].distance(bout))
        r["libre"] = [r2(v) for v in libre]
        r["cout"] = fr.COUTS[r["classe"]] * (20.0 if sum(libre) < 2.6 else 1.0)


def main():
    dossiers, avant, sortie = sys.argv[1].split(","), sys.argv[2], sys.argv[3]
    brut = fs.charger(dossiers[0])
    lus = {o["id"] for o in brut["segments"]}
    for autre in dossiers[1:]:
        for o in cv.lire(autre, "segments"):
            if o["id"] not in lus:
                o["g"], o["nom"] = cv.vers_local(swkt.loads(o.pop("wkt"))), cv.nom_de(o)
                brut["segments"].append(o)
    fs.D = {k: fs.Couche(v) for k, v in brut.items()}
    with open(avant) as f:
        reseau = json.load(f)
    plat = reseau["noeuds"]
    positions = list(zip(plat[0::2], plat[1::2]))
    au_centre = len(positions)
    anciennes = [{"a": r[0], "b": r[1], "sens": r[2], "largeur": r[3], "ligne": LineString(list(zip(r[9::2], r[10::2]))), "fiche": r,
                  "classe": {13.0: "trunk", 12.5: "secondary", 11.0: "tertiary", 8.5: "residential"}.get(r[4], "living_street" if r[5] < 8 else "parvis")}
                 for r in reseau["rues"]]
    nouvelles = lire_rues(anciennes, positions)
    toutes = anciennes + nouvelles
    utiles = fr.composante(fr.voisins(toutes), anciennes[0]["a"])
    if any(r["a"] not in utiles or r["b"] not in utiles for r in anciennes):
        sys.exit("Une rue du centre s'est détachée du réseau")
    nouvelles = [r for r in nouvelles if r["a"] in utiles and r["b"] in utiles]
    # Les carrefours du centre gardent leur numéro ; les nouveaux se suivent derrière.
    rang = {i: i for i in range(au_centre)}
    for r in nouvelles:
        for bout in ("a", "b"):
            rang.setdefault(r[bout], len(rang))
            r[bout] = rang[r[bout]]
    places = [None] * len(rang)
    for i, n in rang.items():
        places[n] = positions[i]
    rues = anciennes + nouvelles
    degager(nouvelles)
    noms = reseau["noms"]
    connus = {n: i for i, n in enumerate(noms)}
    for r in nouvelles:
        if r["nom"] not in connus:
            connus[r["nom"]] = len(noms)
            noms.append(r["nom"])
        r["fiche"] = [r["a"], r["b"], r["sens"], r["largeur"], FAUBOURG[r["classe"]], r["cout"], connus[r["nom"]]] + r["libre"] \
            + [r2(c) for p in r["ligne"].coords for c in p]
    if etendue.ZONE != "sud":
        reseau["noeuds"], reseau["rues"] = [c for p in places for c in p], [r["fiche"] for r in rues]
        fr.STATIONS = STATIONS_DE_L_OUEST
        neuves = fr.stations(rues)
        reseau["taxis"] = [t for t in reseau["taxis"] if t[0] not in {s[0] for s in neuves}] + neuves
        with open(sortie, "w") as f:
            json.dump(reseau, f, ensure_ascii=False, separators=(",", ":"))
        print("rues", len(rues), "dont neuves", len(nouvelles), "; carrefours", len(places), "; taxis", neuves)
        return
    boucle, places_arrets, poses = boucle_du_bus(rues, fr.voisins(rues))
    reseau["bus_sud"] = {"ligne": LIGNE, "terminus": [a[0] for a in ARRETS_BUS].index(TERMINUS), "bouts": ["Mûrs-Érigné", "Les Gares"], "boucle": [(k + 1) * s for k, s in boucle],
                         "arrets": [[a[0], poses[n][0], poses[n][1], places_arrets[n], poses[n][2]] for n, a in enumerate(ARRETS_BUS)]}
    reseau["noeuds"] = [c for p in places for c in p]
    reseau["rues"] = [r["fiche"] for r in rues]
    # Le tram.
    for ligne in reseau["tram"][:2]:
        points = list(zip(ligne["points"][0::2], ligne["points"][1::2]))
        trace = points + voie_du_tram(points[-1])[1:]
        axe = LineString(trace)
        arrets = [a for a in ligne["arrets"] if a[0] != "Létanduère"]
        for nom, x, z in ARRETS_TRAM[:-1]:
            arrets.append([nom, r2(axe.project(Point(x, z)))])
            if axe.distance(Point(x, z)) > 9:
                print("  attention : le tram passe à", round(axe.distance(Point(x, z)), 1), "m de l'arrêt", nom)
        arrets.append([ARRETS_TRAM[-1][0], r2(axe.length - fr.DEMI_RAME)])
        ligne.update(points=[r2(c) for p in trace for c in p], longueur=r2(axe.length), arrets=arrets)
        print("tram", ligne["id"], ligne["longueur"], "m", arrets)
    # Les taxis.
    fr.STATIONS = STATIONS
    neuves = fr.stations(rues)
    reseau["taxis"] = [t for t in reseau["taxis"] if t[0] not in {s[0] for s in STATIONS}] + neuves
    with open(sortie, "w") as f:
        json.dump(reseau, f, ensure_ascii=False, separators=(",", ":"))
    print("rues", len(rues), "dont neuves", len(nouvelles), "; carrefours", len(places), "; taille", round(os.path.getsize(sortie) / 1024), "Ko")
    print("bus", LIGNE, ": boucle de %d m, %d tronçons, %d arrêts" % (sum(rues[k]["ligne"].length for k, _ in boucle), len(boucle), len(ARRETS_BUS)))
    for n, a in enumerate(ARRETS_BUS):
        print("   %-34s posé à %.1f m de l'arrêt relevé, rue %s" % (a[0], math.dist(poses[n][:2], a[1:]), noms[rues[boucle[places_arrets[n]][0]]["fiche"][6]]))
    print("taxis", neuves)


if __name__ == "__main__":
    main()
