"""Ajoute le quartier de la gare au sud de la ville déjà construite, sans rien changer au reste.

Utilisation : python3 outils/ajouter_secteur.py dossier_brut donnees/angers_centre.json
Le dossier brut vient de telecharger_overture.py (agrandir SUD vers 47.4600 avant de le lancer).

La ville actuelle est gardée telle quelle : on retire seulement son mur invisible du sud et les bouts
de trottoir qui dépassaient du bord, puis on prolonge ses rues, ses trottoirs et ses rails.
"""
import heapq
import json
import math
import sys

from shapely import wkt as swkt
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import linemerge, substring, unary_union
from shapely.strtree import STRtree

import construire_ville as cv

ANCIEN_BORD = 610.22      # limite sud de la ville avant l'ajout, en mètres au sud de l'origine
BORD_SUD = 850.0          # nouvelle limite
GRAVIER = 0xBDB1A2        # sol des voies ferrées
QUAI = 0xDAD5CC
BLANC_QUAI = 0xF7F4EC
MURET = 0xCFC6B8
HAUTEUR_QUAI = 0.38


def rogner(prismes, zone):
    """Recoupe les sols qui dépassent de la zone ; les autres prismes ne bougent pas."""
    res = []
    x0, z0, x1, z1 = zone.bounds
    for p in prismes:
        plat = [c for a in p[4] for c in a]
        dedans = min(plat[0::2]) >= x0 - 0.02 and max(plat[0::2]) <= x1 + 0.02 and min(plat[1::2]) >= z0 - 0.02 and max(plat[1::2]) <= z1 + 0.02
        if p[0] not in ("s", "e") or dedans:
            res.append(p)
            continue
        anneaux = [list(zip(a[0::2], a[1::2])) for a in p[4]]
        s = cv.Sortie()
        s.prisme(p[0], p[1], p[2], p[3], Polygon(anneaux[0], anneaux[1:]).buffer(0).intersection(zone), simplifier=0, style=p[6], famille=p[7])
        res += s.prismes
    return res


def abaisser_les_ponts(prismes):
    """Jusqu'à la v33, les tabliers étaient plus hauts que les rues : ils cachaient la chaussée, et
    leur bord faisait une marche où les piétons butaient. Ils passent maintenant sous la chaussée."""
    for p in prismes:
        if p[0] == "b" and p[3] == 0.22:
            p[3] = cv.Y_PONT
        elif p[0] == "b" and p[2] == 0.22:
            p[2] = 0.0


def aire(prismes, couleur):
    return sum(Polygon(list(zip(p[4][0][0::2], p[4][0][1::2]))).area - sum(Polygon(list(zip(a[0::2], a[1::2]))).area for a in p[4][1:])
               for p in prismes if p[1] == couleur and p[0] == "s")


def prolonger(anciennes, nouvelles, bord):
    """Raccorde bout à bout les lignes coupées par l'ancien bord ; les anciennes gardent leur rang."""
    anciennes = [list(l) for l in anciennes]
    reste = [list(l) for l in nouvelles]

    def bouts(l):
        return (l[0], l[1]), (l[-2], l[-1])

    def retournee(l):
        return [c for k in range(len(l) - 2, -1, -2) for c in (l[k], l[k + 1])]

    soudees = 0
    for i, l in enumerate(anciennes):
        encore = True
        while encore:
            encore = False
            for bout in (0, 1):
                p = bouts(l)[bout]
                if abs(p[1] - bord) > 0.6:
                    continue
                for n in reste:
                    k = next((k for k in (0, 1) if math.dist(bouts(n)[k], p) < 0.8), None)
                    if k is None:
                        continue
                    suite = n if k == 0 else retournee(n)          # part du raccord
                    l = l + suite[2:] if bout == 1 else retournee(suite)[:-2] + l
                    reste.remove(n)
                    soudees += 1
                    encore = True
                    break
                if encore:
                    break
        anciennes[i] = l
    return anciennes + reste, soudees


def orienter(b):
    return [cv.r2(c) for pt in b.coords for c in pt]


def abris(dossier, zone):
    """Les abris d'OpenStreetMap n'ont pas de murs : (petits, grands, identifiants).

    Les petits deviennent des abribus. Les grands (quais, verrières du Ralliement, gare
    routière) deviennent des toits sur poteaux, dessinés par le jeu : [hauteur, contour]."""
    petits, grands, ids = [], [], set()
    for b in cv.lire(dossier, "buildings"):
        routiere = b.get("class") == "shed"
        if b.get("class") != "shelter" and not routiere:
            continue
        g = cv.vers_local(swkt.loads(b["wkt"])).buffer(0)
        if not zone.contains(g.centroid) or (routiere and g.area < 400):
            continue
        ids.add(b["id"])
        if g.area > 60:
            grands.append((4.4 if routiere or g.area < 300 else 4.6, g))
        elif g.area >= 3:
            petits.append(g)
    return petits, grands, ids


def ouvrir_abris(ville, petits, grands, dossier, zone):
    """Retire de l'ancienne ville les abris bâtis en blocs pleins, et pose des abribus à la place."""
    tous = petits + [g for _, g in grands]
    gardes, retires = [], 0
    for p in ville["prismes"]:
        if p[0] == "b":
            q = Polygon(list(zip(p[4][0][0::2], p[4][0][1::2]))).buffer(0)
            # Le hangar de la gare routière était coupé en deux par l'ancien bord de la carte.
            coupe = abs(max(p[4][0][1::2]) - ANCIEN_BORD) < 0.1 or abs(min(p[4][0][1::2]) - ANCIEN_BORD) < 0.1
            if any((g.distance(q.centroid) < 0.5 and abs(g.area - q.area) < 0.06 * g.area + 0.3)
                   or (coupe and g.area > 60 and q.difference(g.buffer(0.3)).area < 0.04 * q.area) for g in tous):
                retires += 1
                continue
        gardes.append(p)
    ville["prismes"] = gardes
    lignes = [LineString(list(zip(l[0::2], l[1::2]))) for cle in ("tram", "route") for l in ville["lignes"][cle]]
    abribus = ville["objets"].setdefault("abribus", [])
    for g in petits:
        c = g.centroid
        if any(math.dist(a[:2], (c.x, c.y)) < 5 for a in abribus):
            continue
        coins = list(g.minimum_rotated_rectangle.exterior.coords)
        a, b = max(((coins[k], coins[k + 1]) for k in range(4)), key=lambda e: math.dist(*e))
        abribus.append([cv.r2(c.x), cv.r2(c.y), cv.r2(math.atan2(b[1] - a[1], b[0] - a[0]))])
    # Chaque abribus s'ouvre vers la rue ou les rails les plus proches.
    deplaces, perdus = ranger_la_rue(ville, dossier, zone)
    print("feux et abribus sortis de la chaussée", deplaces, "retirés", perdus)
    abribus = ville["objets"]["abribus"]
    tourner_vers_la_rue(abribus, lignes)
    return retires


def tourner_vers_la_rue(abribus, lignes):
    for a in abribus:
        p = Point(a[0], a[1])
        l = min(lignes, key=lambda l: l.distance(p))
        q = l.interpolate(l.project(p))
        if -math.sin(a[2]) * (q.x - p.x) + math.cos(a[2]) * (q.y - p.y) < 0:
            a[2] = cv.r2(a[2] - math.pi if a[2] > 0 else a[2] + math.pi)


def voies_ferrees(dossier, zone, bouchons):
    """Les rails à l'air libre : ni sous la dalle du parking, ni sous les ponts."""
    voies = []
    for r in cv.lire(dossier, "segments"):
        if r["subtype"] != "rail" or r["class"] != "standard_gauge":
            continue
        l = cv.vers_local(swkt.loads(r["wkt"]))
        morceaux = [l]
        for d in r.get("rail_flags") or []:
            if "is_tunnel" in d.get("values", []):
                a, b = d.get("between") or [0, 1]
                cache = substring(l, a * l.length, b * l.length).buffer(0.1)
                morceaux = [g for m in morceaux for g in getattr(m.difference(cache), "geoms", [m.difference(cache)])]
        voies += [m for m in morceaux if m.length > 3]
    fusion = linemerge(unary_union(voies)).intersection(zone).difference(bouchons)
    return [g.simplify(0.15) for g in getattr(fusion, "geoms", [fusion]) if g.geom_type == "LineString" and g.length > 8]


# --- La gare est un terminus --------------------------------------------------------------------
# En vrai, les rails passent sous la dalle du tram et du parking. Le sol du jeu est plat : ils
# s'arrêtent donc sur des heurtoirs, et un quai transversal relie les quais entre eux et au tram.
COUPE = (21.5, 680.0)
LE_LONG = (-0.9895, 0.1443)       # direction des voies à cet endroit, vers l'ouest
RAMPE = 2.6                       # longueur des rampes d'accès (0,38 m à monter)
GARDE_CORPS = 0x59606E


def a_l_est(de_plus=0.0):
    """Tout ce qui est à l'est de la ligne où s'arrêtent les rails."""
    ax, az = LE_LONG
    x, z = COUPE[0] - ax * de_plus, COUPE[1] - az * de_plus
    return Polygon([(x + az * 60, z - ax * 60), (x - az * 60, z + ax * 60), (x - az * 60 - ax * 30, z + ax * 60 - az * 30),
                    (x + az * 60 - ax * 30, z - ax * 60 - az * 30)])


def couper_les_voies(voies):
    """Arrête les rails de la gare sur des heurtoirs : rend les voies, et [x, z, angle] pour chacun."""
    est, res, heurtoirs = a_l_est(), [], []
    # La voie au sud du troisième quai s'arrête à sa pointe, pour laisser le passage vers le tram.
    pointe = box(-28.5, 699.0, 30, 702.7).union(box(-14, 688.6, 30, 702.7).difference(LineString([(33, 684.9), (-14, 692.6)]).buffer(1.2)))
    for v in voies:
        if v.bounds[0] > 60:
            res.append(v)
            continue
        v = v.difference(est)
        if v.intersection(pointe).length > 4:
            v = v.difference(box(-28.5, 640, 60, 702.7))
        for g in getattr(v, "geoms", [v]):
            if g.length < 8:
                continue
            res.append(g)
            for bout, avant in ((g.coords[0], g.coords[1]), (g.coords[-1], g.coords[-2])):
                if bout[0] > -29:
                    angle = math.atan2(bout[1] - avant[1], bout[0] - avant[0])
                    if not any(math.dist(h[:2], bout) < 1.6 for h in heurtoirs):
                        heurtoirs.append([cv.r2(bout[0]), cv.r2(bout[1]), cv.r2(angle)])
    return res, heurtoirs


def quais_du_terminus(batie):
    """Le quai transversal, et le passage qui mène au troisième quai."""
    travers = a_l_est(1.5).intersection(box(10, 658.4, 33.2, 711.5))
    passage = LineString([(-27.5, 699.8), (26, 696.4)]).buffer(2.9, cap_style="flat")
    return unary_union([travers, passage]).difference(batie.buffer(0.02))


def rampes_des_quais(quais_u):
    """Une rampe large vers le tram, et une au bout ouest de chaque quai : [bas x, z, haut x, z, largeur]."""
    res = [[33.2 + RAMPE, 668.6, 33.2, 668.6, 13.0]]
    for zone in (box(-245, 700, -205, 714.5), box(-232, 714.5, -205, 724), box(-230, 727, -200, 740)):
        q = max(cv.polygones(quais_u.intersection(zone)), key=lambda g: g.area)
        ouest = q.bounds[0]

        def milieu(d0, d1):
            return q.intersection(box(ouest + d0, 690, ouest + d1, 750)).centroid

        p0, p1 = milieu(6, 9), milieu(2, 5)
        n = p0.distance(p1)
        ux, uz = (p1.x - p0.x) / n, (p1.y - p0.y) / n
        sortie = LineString([(p0.x, p0.y), (p0.x + ux * 20, p0.y + uz * 20)]).intersection(q)
        sortie = min(getattr(sortie, "geoms", [sortie]), key=lambda g: g.distance(p0))
        x, z = max(sortie.coords, key=lambda c: math.dist(c, (p0.x, p0.y)))
        res.append([cv.r2(c) for c in (x + ux * RAMPE, z + uz * RAMPE, x, z, 2.6)])
    return res


def trajet_du_train(dossier, longueur=540.0):
    """Du heurtoir de la voie 1 jusqu'au bout du faisceau, d'aiguillage en aiguillage, sans rebrousser."""
    voisins, voie1 = {}, None
    for r in cv.lire(dossier, "segments"):
        if r["subtype"] != "rail" or r["class"] != "standard_gauge":
            continue
        g = cv.vers_local(swkt.loads(r["wkt"]))
        noeuds = sorted((c["at"], c["connector_id"]) for c in r["connectors"])
        for (a, ia), (b, ib) in zip(noeuds, noeuds[1:]):
            l = substring(g, a * g.length, b * g.length)
            if l.geom_type != "LineString" or l.length < 0.01:
                continue
            trace = list(l.coords)
            voisins.setdefault(ia, []).append((ib, l.length, trace))
            voisins.setdefault(ib, []).append((ia, l.length, trace[::-1]))
            ecart = l.distance(Point(-60, 677.4))
            if voie1 is None or ecart < voie1[0]:
                voie1 = (ecart, ib, trace) if trace[-1][0] < trace[0][0] else (ecart, ia, trace[::-1])
    reste = LineString(voie1[2]).difference(a_l_est())
    points = list(min(getattr(reste, "geoms", [reste]), key=lambda g: g.bounds[0]).coords)
    tas, vus, rang, mieux = [(LineString(points).length, 0, voie1[1], None, points)], set(), 0, None
    while tas:
        parcouru, _, ici, avant, points = heapq.heappop(tas)
        if (ici, avant) in vus:
            continue
        vus.add((ici, avant))
        if mieux is None or parcouru > mieux[0]:
            mieux = (parcouru, points)
        if parcouru > longueur + 60:
            break
        for suivant, l, trace in voisins.get(ici, []):
            if suivant == avant:
                continue
            if len(points) > 1:
                u = (points[-1][0] - points[-2][0], points[-1][1] - points[-2][1])
                w = (trace[1][0] - trace[0][0], trace[1][1] - trace[0][1])
                if u[0] * w[0] + u[1] * w[1] < 0.9 * math.hypot(*u) * math.hypot(*w):
                    continue                            # un train ne tourne pas sur place
            rang += 1
            heapq.heappush(tas, (parcouru + l, rang, suivant, ici, points + trace[1:]))
    ligne = LineString(mieux[1])
    return substring(ligne, 0, min(longueur, ligne.length)).simplify(0.1)


def poteaux(contour, interdits, pas=9.0):
    """Où poser les pieds d'un auvent : au milieu s'il est étroit, sur deux rangs sinon, jamais sur la chaussée."""
    coins = list(contour.minimum_rotated_rectangle.exterior.coords)
    a, b = max(((coins[k], coins[k + 1]) for k in range(4)), key=lambda e: math.dist(*e))
    n = math.dist(a, b)
    ux, uz = (b[0] - a[0]) / n, (b[1] - a[1]) / n
    c = contour.centroid
    rangs = max(2, round(n / pas))
    res = []
    for k in range(rangs):
        d = (k + 0.5) * n / rangs - n / 2
        for decale in (0.0, 1.0, -1.0, 2.0, -2.0, 3.0, -3.0):
            x, z = c.x + ux * (d + decale), c.y + uz * (d + decale)
            coupe = LineString([(x - uz * 40, z + ux * 40), (x + uz * 40, z - ux * 40)]).intersection(contour)
            coupe = max(getattr(coupe, "geoms", [coupe]), key=lambda g: g.length)
            if coupe.geom_type != "LineString" or coupe.length < 1.2:
                continue
            parts = (0.5,) if coupe.length < 9 else (0.14, 0.86)
            poses = [coupe.interpolate(t, normalized=True) for t in parts]
            poses = [q for q in poses if not interdits.intersects(q.buffer(0.45))]
            if len(poses) == len(parts):
                break
        res += [cv.r2(v) for q in poses for v in (q.x, q.y)]
    return res


def ranger_la_rue(ville, dossier, zone):
    """Sort de la chaussée ce qu'OpenStreetMap place au milieu : feux et abribus vont sur le trottoir."""
    axes = []
    for r in cv.lire(dossier, "segments"):
        if r["subtype"] == "road" and r.get("class") in ("trunk", "primary", "secondary", "tertiary", "residential", "unclassified", "living_street"):
            l = cv.vers_local(swkt.loads(r["wkt"]))
            if l.intersects(zone):
                axes.append((l, cv.LARGEURS[r["class"]]))
    arbre_axes = STRtree([a[0] for a in axes])
    murs = [Polygon(list(zip(p[4][0][0::2], p[4][0][1::2]))).buffer(0) for p in ville["prismes"] if p[0] in ("b", "x") and p[3] > 0.3]
    arbre_murs = STRtree(murs)

    def sur_une_chaussee(p, marge):
        return any(axes[i][0].distance(p) < axes[i][1] / 2 + marge for i in arbre_axes.query(p, predicate="dwithin", distance=9))

    def dans_un_mur(forme):
        return any(murs[i].intersects(forme) for i in arbre_murs.query(forme, predicate="intersects"))

    def trottoirs(p, recul):
        """Points au bord des chaussées voisines, du plus proche au plus éloigné."""
        res = []
        for i in arbre_axes.query(p, predicate="dwithin", distance=9):
            l, largeur = axes[i]
            for long in (0, 2, -2, 4, -4, 6, -6, 9, -9):
                d = min(max(l.project(p) + long, 0), l.length)
                q, u, v = l.interpolate(d), l.interpolate(max(d - 0.5, 0)), l.interpolate(min(d + 0.5, l.length))
                n = math.dist((u.x, u.y), (v.x, v.y)) or 1.0
                nx, nz = -(v.y - u.y) / n, (v.x - u.x) / n
                for cote in (1, -1):
                    k = cote * (largeur / 2 + recul)
                    res.append(Point(q.x + nx * k, q.y + nz * k))
        return sorted(res, key=lambda t: t.distance(p))

    deplaces, retires = 0, 0
    for sorte, marge, recul, rayon in (("feu", 0.15, 0.5, 0.25), ("abribus", 0.9, 1.15, 1.0)):
        gardes = []
        for o in ville["objets"].get(sorte, []):
            p = Point(o[0], o[1])
            if not sur_une_chaussee(p, marge):
                gardes.append(o)
                continue
            place = next((t for t in trottoirs(p, recul) if not sur_une_chaussee(t, marge) and not dans_un_mur(t.buffer(rayon))), None)
            if place is None or place.distance(p) > 13:
                retires += 1
                continue
            deplaces += 1
            gardes.append([cv.r2(place.x), cv.r2(place.y), o[2]])
        ville["objets"][sorte] = gardes
    return deplaces, retires


def main():
    dossier, fichier = sys.argv[1], sys.argv[2]
    with open(fichier) as f:
        ville = json.load(f)
    if "gare" in ville.get("secteurs", []):
        sys.exit("Le quartier de la gare est déjà dans ce fichier.")
    minx, minz, maxx, bord = ville["limites"]
    ancienne = box(minx, minz, maxx, bord)
    secteur = box(minx, bord, maxx, BORD_SUD)
    entiere = box(minx, minz, maxx, BORD_SUD)

    # Le bâtiment de la gare est refait à part (scripts/gare.gd), pas tiré au sort comme les autres.
    lire_tout = cv.lire
    gare_id = next(b["id"] for b in lire_tout(dossier, "buildings") if cv.nom_de(b).startswith("Gare Angers"))

    petits, grands, ouverts = abris(dossier, entiere)

    def lire_sans_gare(d, nom):
        liste = lire_tout(d, nom)
        if nom == "buildings":
            return [b for b in liste if b["id"] != gare_id and b["id"] not in ouverts]
        return [p for p in liste if p["building_id"] != gare_id and p["building_id"] not in ouverts] if nom == "parts" else liste

    cv.ZONE = secteur
    cv.lire = lire_sans_gare
    neuf = cv.construire(dossier)
    cv.lire = lire_tout

    # --- Sols, murs et bâtiments ---------------------------------------------------------
    densite = len(ville["vegetation"]) / max(aire(ville["prismes"], 0x86C95E), 1.0)
    anciens = [p for p in ville["prismes"] if not (p[0] == "x" and p[3] == 60 and min(p[4][0][1::2]) >= bord - 0.1)]
    abaisser_les_ponts(anciens)
    nouveaux = [p for p in neuf["prismes"] if not (p[0] == "x" and p[3] == 60 and max(p[4][0][1::2]) <= bord + 0.1)]
    s = cv.Sortie()

    # --- La gare : corps du bâtiment, quais, voies ----------------------------------------
    parties = [cv.vers_local(swkt.loads(p["wkt"])).buffer(0) for p in lire_tout(dossier, "parts") if p["building_id"] == gare_id]
    parties.sort(key=lambda g: g.centroid.x)
    aile = unary_union([g for g in parties if g.centroid.x < -90]).buffer(0.05).simplify(0.4)
    hall = next(g for g in parties if -60 < g.centroid.x < 0)
    guichet = next(g for g in parties if g.centroid.x > 20)
    s.prisme("b", 0xEFE7D8, 0, 16.4, aile, simplifier=0.3, style=cv.STYLE_FENETRES, famille=cv.MODERNE)
    s.prisme("b", cv.TERRASSE, 16.4, 16.9, aile.buffer(-0.5, join_style="mitre"), simplifier=0.3)
    s.prisme("b", 0xF4EEE2, 0, 9.0, hall, simplifier=0.3)
    s.prisme("b", 0x8C96A3, 9.0, 9.6, hall.buffer(0.5, join_style="mitre"), simplifier=0.3)
    s.prisme("b", 0xEFE7D8, 0, 5.2, guichet, simplifier=0.3)
    for p in s.prismes:
        p.append([])                                   # aucun « côté » : façades nues, habillées par gare.gd
    batie = unary_union([aile, hall, guichet])

    quais, dalle = [], []
    for i in lire_tout(dossier, "infra"):
        g = cv.vers_local(swkt.loads(i["wkt"]))
        if i["class"] == "platform" and g.geom_type == "Polygon" and g.area > 150 and g.intersects(secteur):
            quais.append(g)
        if i["class"] == "bridge" and g.geom_type == "Polygon" and 3500 < g.area < 5000 and g.intersects(secteur):
            dalle.append(g)                            # la dalle du parking au-dessus des voies
    dalle_u = unary_union(dalle)
    routes = []
    for r in lire_tout(dossier, "segments"):
        if r["subtype"] == "road" and r.get("class") in ("trunk", "primary", "secondary", "tertiary", "residential", "unclassified"):
            l = cv.vers_local(swkt.loads(r["wkt"]))
            if l.intersects(entiere):
                routes.append(l.buffer(cv.LARGEURS.get(r["class"], 6) / 2 + 2.4, cap_style="flat"))
    routes_u = unary_union(routes)
    bouchons = unary_union([dalle_u, routes_u.buffer(0.3)])
    voies, heurtoirs = couper_les_voies(voies_ferrees(dossier, entiere, bouchons))
    butoirs = [LineString([h[:2], (h[0] + math.cos(h[2]) * 1.7, h[1] + math.sin(h[2]) * 1.7)]) for h in heurtoirs]
    emprise = unary_union([v.buffer(3.4, cap_style="flat") for v in voies + butoirs]).buffer(1.5).buffer(-1.5)
    quais = [q.difference(unary_union([dalle_u, batie.buffer(0.02), routes_u])).buffer(0) for q in quais]
    quais = [Polygon(p.exterior) for q in quais for p in cv.polygones(q) if p.area > 60]
    quais_u = unary_union(quais + [quais_du_terminus(batie)])
    sol_voies = emprise.difference(unary_union([quais_u, batie, routes_u])).intersection(entiere)
    s2 = cv.Sortie()
    s2.prisme("s", GRAVIER, 0.05, 0.05, sol_voies, simplifier=0.25)
    # Le quai laisse passer les trains : on l'écarte des voies.
    quais_u = quais_u.difference(unary_union([v.buffer(1.72, cap_style="flat") for v in voies])).buffer(-0.05)
    for q in cv.polygones(quais_u):
        if q.area < 60:
            continue
        s2.prisme("b", QUAI, 0, HAUTEUR_QUAI, q, simplifier=0.2)
        lisere = q.difference(q.buffer(-0.45)).intersection(unary_union([v.buffer(3.2) for v in voies]))
        s2.prisme("s", BLANC_QUAI, HAUTEUR_QUAI + 0.012, HAUTEUR_QUAI + 0.012, lisere, simplifier=0.1)
    for p in s2.prismes:
        p.append([])
    # Les rambardes des vrais escaliers barreraient les quais, qui n'ont pas de souterrain ici.
    rampes = rampes_des_quais(quais_u)
    libre = unary_union([quais_u, batie] + [LineString([r[:2], r[2:4]]).buffer(r[4] / 2 + 0.4, cap_style="flat") for r in rampes])
    nouveaux = [p for p in nouveaux if not (p[1] == GARDE_CORPS and p[3] < 1.6 and libre.intersects(Polygon(list(zip(p[4][0][0::2], p[4][0][1::2])))))]

    prismes = rogner(anciens, ancienne) + rogner(nouveaux + s.prismes + s2.prismes, entiere)
    prismes = [p if len(p) > 8 else p + [[]] for p in prismes] if any(len(p) > 8 for p in prismes) else prismes
    ville["prismes"] = [p[:8] if len(p) > 8 and p[8] == [] else p for p in prismes]

    # --- Tout ce qui pousse, roule ou se pose ---------------------------------------------
    encombre = unary_union([emprise, quais_u.buffer(0.5), batie.buffer(1.0)])

    def garder(o):
        return not encombre.contains(Point(o[0], o[1]))

    for cle in ("toits", "fleches", "cheminees"):
        ville[cle] += neuf[cle]
    ville["arbres"] += [a for a in neuf["arbres"] if garder(a)]
    part = int(aire(neuf["prismes"], 0x86C95E) * densite)
    ville["vegetation"] += [v for v in neuf["vegetation"][:part] if garder(v)]
    for sorte, liste in neuf["objets"].items():
        ville["objets"].setdefault(sorte, []).extend(o for o in liste if garder(o))
    soudures = {}
    for cle in ("tram", "pieton", "route"):
        ville["lignes"][cle], soudures[cle] = prolonger(ville["lignes"][cle], neuf["lignes"][cle], bord)

    # --- La gare pour le jeu : façade, quais, voies ---------------------------------------
    ville["gare"] = {
        "facade": [[-82.4, 652.2], [15.6, 639.5]],
        "facade_quais": [[-79.69, 673.1], [27.2, 658.82]],
        "quais": [[cv.r2(c) for pt in q.exterior.simplify(0.4).coords for c in pt] for q in cv.polygones(quais_u) if q.area > 60],
        "voies": [orienter(v) for v in voies],
        "heurtoirs": heurtoirs,
        "rampes": rampes,
        "train": orienter(trajet_du_train(dossier)),
    }
    # Les auvents : un toit sur des poteaux posés hors des voies, des rues et des passages.
    genes = unary_union([routes_u.buffer(-1.6), batie.buffer(0.6)] + [LineString(list(zip(l[0::2], l[1::2]))).buffer(1.9) for l in ville["lignes"]["tram"]]
                        + [LineString(list(zip(l[0::2], l[1::2]))).buffer(0.7) for l in ville["lignes"]["pieton"]])
    ville["auvents"] = []
    for h, g in grands:
        for p in cv.polygones(g if g.area < 100 else g.difference(dalle_u)):
            p = p.simplify(0.3)
            sur_quai = quais_u.buffer(1.0).contains(p.centroid)
            if sur_quai:
                p = max(cv.polygones(p.difference(batie.buffer(0.05))), key=lambda q: q.area)
            interdits = unary_union([batie.buffer(0.6), box(-300, 600, 60, 800).difference(quais_u.buffer(-0.7))]) if sur_quai else genes
            ville["auvents"].append({"sorte": "quai" if sur_quai else ("bus" if g.area > 450 else "verriere"), "hauteur": h,
                                     "contour": [cv.r2(c) for pt in p.exterior.coords[:-1] for c in pt], "poteaux": poteaux(p, interdits)})
    retires = ouvrir_abris(ville, petits, grands, dossier, entiere)
    ville["reperes"].append(["Gare Saint-Laud", -45.0, 640.0, 27.0])
    ville["limites"] = [minx, minz, maxx, BORD_SUD]
    ville["secteurs"] = ville.get("secteurs", []) + ["gare"]
    with open(fichier, "w") as f:
        json.dump(ville, f, ensure_ascii=False, separators=(",", ":"))
    print("prismes", len(ville["prismes"]), "toits", len(ville["toits"]), "arbres", len(ville["arbres"]), "plantes", len(ville["vegetation"]))
    print({k: len(v) for k, v in ville["objets"].items()})
    print("abris ouverts", retires, "auvents", len(ville["auvents"]))
    print("lignes raccordées", soudures, "voies", len(voies), "quais", len(ville["gare"]["quais"]))


if __name__ == "__main__":
    main()
