"""Les lieux marquants du sud, bâtis à la main : le château des Ponts-de-Cé et la Roche de Mûrs.

Appelé par fabriquer_sud.py. Le reste de la carte est plat ; la Roche, elle, est une vraie butte :
une pente qu'on monte à pied depuis le sud, et une falaise de schiste au-dessus du Louet.
Ses triangles sont rangés dans « facettes » : [couleur, [x, y, z, x, y, z, x, y, z…], sorte] ; vus du
dehors, ils tournent toujours dans le même sens. Sortes : 0 la roche et ses arêtes, 1 la prairie, arrondie,
2 un chemin, arrondi lui aussi, qui se voit mais ne se heurte pas (c'est la prairie qui porte le roi).
"""
import math
import random

from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union

import construire_ville as cv

r2 = cv.r2

# --- La Roche de Mûrs -----------------------------------------------------------------------------

# Le bord de la falaise, d'ouest en est (relevé d'OpenStreetMap).
FALAISE = LineString([(640, 7462), (663, 7441), (699, 7425), (734, 7422), (754, 7418), (762, 7414), (774, 7409), (803, 7412), (832, 7420),
                      (854, 7422), (870, 7419), (883, 7411), (894, 7409), (908, 7416)])
SOMMET = 24.0
PENTE = 62.0                  # longueur de la montée, vers le sud
PIED = 6.0                    # épaisseur de l'éboulis, côté rivière
BELVEDERE = 137.0             # place du point de vue le long de la falaise
SCHISTES = [0x91868E, 0xA0959B, 0x82788A, 0xAA9E9F, 0x988A88]
HERBE = 0x98C763                                  # la seule teinte lissée
TOUFFES = [0x86B858, 0x7FB050]
TERRE_CLAIRE = 0xD6C29A
BOIS_CLAIR = 0x9A7650


def _lisse(a, b, v):
    t = min(max((v - a) / (b - a), 0.0), 1.0)
    return t * t * (3 - 2 * t)


def crete(s):
    """Hauteur du bord de la falaise à la distance s le long d'elle."""
    return SOMMET * _lisse(0, 85, s) * _lisse(0, 70, FALAISE.length - s) * (0.94 + 0.06 * math.sin(s * 0.09))


def normale(s):
    """Direction du sud (vers le plateau) à la distance s, lissée pour que les rangs ne se croisent pas."""
    a, b = FALAISE.interpolate(max(s - 26, 0)), FALAISE.interpolate(min(s + 26, FALAISE.length))
    n = math.dist((a.x, a.y), (b.x, b.y))
    return -(b.y - a.y) / n, (b.x - a.x) / n


def point(s, d):
    """Le point de la butte à s mètres le long de la falaise et d mètres vers le sud."""
    p = FALAISE.interpolate(min(max(s, 0), FALAISE.length))
    nx, nz = normale(s)
    return p.x + nx * d, p.y + nz * d


def hauteur_sd(s, d):
    return crete(s) * (1.0 - _lisse(5.0, PENTE, d)) if d >= 0 else 0.0


def hauteur(x, z):
    """Hauteur de la butte en un point quelconque (0 en dehors)."""
    if not ROCHE.contains(Point(x, z)):
        return 0.0
    s = FALAISE.project(Point(x, z))
    # Quelques pas pour retrouver (s, d) sur la grille lissée.
    d = 0.0
    for _ in range(12):
        p = FALAISE.interpolate(s)
        nx, nz = normale(s)
        d = (x - p.x) * nx + (z - p.y) * nz
        reste = (x - p.x) * nz - (z - p.y) * nx
        s = min(max(s + 0.6 * reste, 0.0), FALAISE.length)
    return hauteur_sd(s, d)


def _contour():
    pas = [FALAISE.length * k / 60 for k in range(61)]
    return Polygon([point(s, -PIED) for s in pas] + [point(s, PENTE) for s in reversed(pas)]).buffer(0)


ROCHE = _contour()


def tourner(tri, dehors):
    """Le triangle, retourné s'il montrait son dos à la direction `dehors`."""
    (ax, ay, az), (bx, by, bz), (cx, cy, cz) = tri
    ux, uy, uz, vx, vy, vz = bx - ax, by - ay, bz - az, cx - ax, cy - ay, cz - az
    n = (uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx)
    return tri if sum(p * q for p, q in zip(n, dehors)) >= 0 else (tri[0], tri[2], tri[1])


def plat(tri):
    """1 pour un triangle couché, 0 pour un triangle debout."""
    (ax, ay, az), (bx, by, bz), (cx, cy, cz) = tri
    ux, uy, uz, vx, vy, vz = bx - ax, by - ay, bz - az, cx - ax, cy - ay, cz - az
    n = (uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx)
    return abs(n[1]) / (math.sqrt(sum(c * c for c in n)) or 1.0)


def _grille():
    """Les points de la butte : combien de pas le long de la falaise, leurs places, et les rangs de la prairie."""
    nb = round(FALAISE.length / 3.6)
    ss = [FALAISE.length * k / nb for k in range(nb + 1)]
    prairie = [[(x, hauteur_sd(s, d), z) for s in ss for x, z in (point(s, d),)]
               for d in (0, 2.5, 5, 8, 12, 16, 20, 25, 30, 36, 42, 48, 55, PENTE)]
    return nb, ss, prairie


def _triangles(rangs, nb):
    for n, (a, b) in enumerate(zip(rangs, rangs[1:])):
        for k in range(nb):
            p, q, r, t = a[k], a[k + 1], b[k + 1], b[k]
            for tri in ((p, q, r), (p, r, t)) if (k + n) % 2 else ((p, q, t), (q, r, t)):
                yield k, tri


def facettes(chemins):
    """Tous les triangles de la butte : [(couleur, (ax, ay, az, bx, by, bz, cx, cy, cz))]."""
    alea = random.Random(1409)
    res = []
    nb, ss, dessus = _grille()

    def bande(rangs, teinte, dehors):
        for k, tri in _triangles(rangs, nb):
            if max(v[1] for v in tri) > 0.03:
                tri = tourner(tri, dehors(ss[k]))
                res.append((teinte(tri), tuple(c for v in tri for c in v)))

    # Le dessus : une prairie en pente douce jusqu'au bord du vide.
    bande(dessus, lambda tri: HERBE, lambda s: (0, 1, 0))
    # La falaise : quatre ressauts de roche cassée, sous le même bord.
    face = [dessus[0]]
    for recul, part in ((1.1, 0.80), (1.9, 0.52), (3.4, 0.25), (PIED, 0.0)):
        rang = []
        for s in ss:
            y = crete(s) * min(max(part + alea.uniform(-0.07, 0.07), 0.0), 0.95) if part else 0.0
            x, z = point(s + alea.uniform(-1.0, 1.0), -recul * (0.7 + 0.6 * alea.random() if part else 1.0))
            rang.append((x, y, z))
        face.append(rang)

    def vers_la_riviere(s):
        nx, nz = normale(s)
        return -nx, 0.25, -nz

    bande(face, lambda tri: TOUFFES[alea.randrange(2)] if plat(tri) > 0.62 else SCHISTES[alea.randrange(5)], vers_la_riviere)
    # Des blocs de schiste affleurent dans l'herbe.
    for _ in range(26):
        s, d = alea.uniform(20, FALAISE.length - 20), alea.uniform(9, PENTE - 6)
        x, z = point(s, d)
        if abs(s - BELVEDERE) < 24 and d < 20 or chemins.distance(Point(x, z)) < 3.0:
            continue
        res += bloc_de_roche(x, hauteur_sd(s, d), z, alea.uniform(0.5, 1.7), alea)
    return [(c, tuple(r2(v) for v in t)) for c, t in res]


def bloc_de_roche(x, y, z, r, alea):
    """Un caillou anguleux, à moitié enterré."""
    n = 6
    bas = [(x + math.cos(k * math.tau / n) * r * alea.uniform(0.85, 1.2), y - 0.5, z + math.sin(k * math.tau / n) * r * alea.uniform(0.85, 1.2)) for k in range(n)]
    haut = [(x + (p[0] - x) * alea.uniform(0.45, 0.75), y + r * alea.uniform(0.35, 0.75), z + (p[2] - z) * alea.uniform(0.45, 0.75)) for p in bas]
    cime = (x, y + r * 0.72, z)
    res = []
    for k in range(n):
        a, b, c, d = bas[k], bas[(k + 1) % n], haut[(k + 1) % n], haut[k]
        dehors = ((a[0] + b[0]) / 2 - x, 0.2, (a[2] + b[2]) / 2 - z)
        for tri, vers in (((a, b, c), dehors), ((a, c, d), dehors), ((d, c, cime), (0, 1, 0))):
            tri = tourner(tri, vers)
            res.append((SCHISTES[alea.randrange(5)], tuple(v for q in tri for v in q)))
    return res


def draper(forme, couleur, releve=0.05):
    """Un chemin posé sur la prairie : chaque morceau garde exactement la pente du triangle qui le porte."""
    res = []
    nb, _, prairie = _grille()
    for _, (a, b, c) in _triangles(prairie, nb):
        plan = Polygon([(p[0], p[2]) for p in (a, b, c)])
        if plan.area < 0.001 or not plan.intersects(forme):
            continue
        det = (b[2] - c[2]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[2] - c[2])

        def sommet(x, z):
            u = ((b[2] - c[2]) * (x - c[0]) + (c[0] - b[0]) * (z - c[2])) / det
            v = ((c[2] - a[2]) * (x - c[0]) + (a[0] - c[0]) * (z - c[2])) / det
            return x, r2(u * a[1] + v * b[1] + (1 - u - v) * c[1] + releve), z

        for p in cv.polygones(plan.intersection(forme)):
            coupe = cv.anneaux_et_triangles(p) if p.area > 0.01 else None
            if coupe is None:
                continue
            pts = [sommet(anneau[k], anneau[k + 1]) for anneau in coupe[0] for k in range(0, len(anneau), 2)]
            for k in range(0, len(coupe[1]), 3):
                tri = tourner([pts[i] for i in coupe[1][k:k + 3]], (0, 1, 0))
                res.append((couleur, tuple(v for q in tri for v in q)))
    return res


def poser_la_roche(bloc, segments):
    """La part de la butte qui tombe dans ce bloc : roche, chemins, arbres, garde-corps du belvédère."""
    if not bloc.zone.intersects(ROCHE):
        return []
    s, alea = bloc.s, random.Random(1480)
    chemins = []
    for r in segments:
        if r["subtype"] == "road" and r["g"].intersects(ROCHE) and r.get("class") in ("footway", "path", "track", "steps"):
            g = r["g"].intersection(ROCHE.buffer(1.0))
            chemins += [l for l in getattr(g, "geoms", [g]) if l.geom_type == "LineString" and l.length > 3]
    trace = unary_union([l.buffer(2.4) for l in chemins] or [Polygon()])
    # Le belvédère : une terrasse de terre battue, un garde-corps de bois au bord du vide.
    s0, s1 = BELVEDERE - 15, BELVEDERE + 15
    pas = [s0 + (s1 - s0) * k / 10 for k in range(11)]
    terrasse = Polygon([point(q, 0.8) for q in pas] + [point(q, 6.5) for q in reversed(pas)])
    terre = unary_union([l.buffer(1.3, cap_style="flat", quad_segs=3) for l in chemins] + [terrasse])
    tout = facettes(terre) + draper(terre, TERRE_CLAIRE)
    for k in range(13):
        a = s0 + (s1 - s0) * k / 13
        b = s0 + (s1 - s0) * (k + 1) / 13
        (ax, az), (bx, bz) = point(a, 1.0), point(b, 1.0)
        mx, mz = (ax + bx) / 2, (az + bz) / 2
        if not bloc.a_moi(mx, mz):
            continue
        y = min(hauteur(ax, az), hauteur(bx, bz))
        for q in [(ax, az)] + [(bx, bz)] * (k == 12):
            detail(s, BOIS_CLAIR, r2(y - 0.4), r2(y + 1.05), Point(q).buffer(0.08, quad_segs=1))
        for haut in (0.55, 0.98):
            detail(s, BOIS_CLAIR, r2(y + haut), r2(y + haut + 0.09), LineString([(ax, az), (bx, bz)]).buffer(0.05, cap_style="flat"))
    # Quelques arbres sur la pente, jamais sur les chemins ni devant la vue.
    pose = []
    for _ in range(900):
        q, d = alea.uniform(8, FALAISE.length - 8), alea.uniform(6, PENTE - 4)
        x, z = point(q, d)
        if abs(q - BELVEDERE) < 34 and d < 34 or trace.contains(Point(x, z)) or any(math.dist((x, z), p) < 9 for p in pose):
            continue
        pose.append((x, z))
        if bloc.a_moi(x, z):
            s.arbres.append([r2(x), r2(z), round(alea.uniform(0.6, 1.15), 2), alea.randrange(4), r2(hauteur(x, z) - 0.1)])
        if len(pose) >= 34:
            break
    return tout


def roche_au_loin():
    """La même butte vue de loin : deux marches."""
    n = 24
    ss = [30 + (FALAISE.length - 60) * k / n for k in range(n + 1)]
    marche = lambda a, b: Polygon([point(s, a) for s in ss] + [point(s, b) for s in reversed(ss)]).buffer(0)
    haut, bas = marche(-3, 24), marche(24, 42)
    return [(haut, 0x8D8A7C, 20), (bas.difference(haut), HERBE, 8), (ROCHE.difference(unary_union([haut, bas])), HERBE, 0)]


# --- Le château des Ponts-de-Cé --------------------------------------------------------------------

def detail(s, couleur, y0, y1, poly):
    """Une petite pièce de pierre ou de verre (cv.Sortie.prisme écarte tout ce qui fait moins de 0,5 m²)."""
    anneaux, triangles = cv.anneaux_et_triangles(poly)
    s.prismes.append(["b", couleur, r2(y0), r2(y1), anneaux, triangles, 0, 0])


def chateau_des_ponts_de_ce(bloc, no, poly, graine):
    """Le donjon du roi René : un éperon vers la rue, des mâchicoulis, un toit d'ardoise très pentu."""
    from fabriquer_sud import toiture
    s = bloc.s
    ox, oz = 2280.0, 5031.0
    ici = lambda pts: Polygon([(ox + x, oz + z) for x, z in pts])
    donjon = ici([(-4.2, -11.2), (4.2, -11.2), (13.9, -4.7), (10.6, -2.7), (8.5, 1.8), (3.7, 3.3), (-4.3, 5.0)])
    logis = max(cv.polygones(poly.difference(donjon.buffer(0.02))), key=lambda g: g.area)
    pierre, tuffeau, corniche, ardoise = 0xD9CDB6, 0xEFE6D0, 0xDDD2B8, 0x4E5872
    noir, bleu, or_ = 0x20202A, 0x2F4A9A, 0xE8C04C
    # Le logis, plus bas, adossé au donjon.
    bloc.murs(no, logis, pierre, 0, 7.6, cv.STYLE_FENETRES, cv.MOELLON, sans_dessus=True)
    fiche, _ = toiture(logis, 7.6, 1.15, graine, pignons=False, haut_max=6.0)
    bloc.toitures.append([ardoise, pierre] + fiche)
    # Le donjon : des murs de moellons presque aveugles, quelques fenêtres à meneaux, des archères.
    bloc.murs(no, donjon, pierre, 0, 15.6, cv.STYLE_FENETRES, cv.MOELLON, sans_dessus=True)
    s.prismes[-1][8] = [1] * len(s.prismes[-1][8])
    coins = list(donjon.exterior.coords)[:-1]
    centre = donjon.centroid
    bannieres = ((4.2, -11.2), (8.5, 1.8))
    for (ax, az), (bx, bz) in zip(coins, coins[1:] + coins[:1]):
        long = math.dist((ax, az), (bx, bz))
        ux, uz = (bx - ax) / long, (bz - az) / long
        nx, nz = uz, -ux
        if (centre.x - ax) * nx + (centre.y - az) * nz > 0:
            nx, nz = -nx, -nz

        def panneau(u, bas, large, haut, couleur, saillie):
            q = [(ax + ux * (u + a) + nx * b, az + uz * (u + a) + nz * b) for a, b in ((-large / 2, -0.1), (large / 2, -0.1), (large / 2, saillie), (-large / 2, saillie))]
            detail(s, couleur, bas, bas + haut, Polygon(q))

        def fenetre(u, bas):
            panneau(u, bas - 0.25, 2.1, 2.85, tuffeau, 0.10)
            panneau(u, bas - 0.45, 2.5, 0.22, corniche, 0.24)
            panneau(u, bas + 2.6, 2.5, 0.2, corniche, 0.2)
            for a in (-0.43, 0.43):
                panneau(u + a, bas, 0.66, 1.25, 0x3E5F8C, 0.14)
                panneau(u + a, bas + 1.45, 0.66, 0.75, 0x6F9CC8, 0.14)

        pavoise = any(math.dist((ax - ox, az - oz), b) < 0.1 for b in bannieres)
        if pavoise:
            # Deux longues bannières aux couleurs d'Anjou, sur l'éperon et vers la place.
            m = long / 2
            panneau(m, 13.6, 2.2, 0.14, 0x3A3D48, 0.3)
            panneau(m, 6.6, 1.8, 7.0, bleu, 0.2)
            panneau(m, 6.2, 1.8, 0.4, or_, 0.2)
            panneau(m, 9.2, 0.34, 2.6, or_, 0.26)
            panneau(m, 10.6, 1.2, 0.4, or_, 0.26)
        if long < 4:
            panneau(long / 2, 9.4, 0.18, 1.5, noir, 0.05)
            continue
        if long > 9:
            for u in (long * 0.22, long * 0.78):
                fenetre(u, 5.2)
                fenetre(u, 10.2)
        elif not pavoise:
            fenetre(long / 2, 5.2)
            fenetre(long / 2, 10.2)
        panneau(long * 0.5, 2.2, 0.18, 1.5, noir, 0.05)
    ronde = donjon.buffer(0.6, join_style="mitre")
    s.prisme("b", tuffeau, 16.4, 18.3, ronde, simplifier=0)
    s.prisme("b", tuffeau, 15.2, 15.45, donjon.buffer(0.12, join_style="mitre"), simplifier=0)
    # Les consoles des mâchicoulis, et des créneaux de tir au-dessus : un tous les mètres.
    bord, tour = donjon.buffer(0.3, join_style="mitre").exterior, ronde.exterior
    n = round(bord.length / 1.15)
    for k in range(n):
        p, q = bord.interpolate(bord.length * k / n), bord.interpolate(bord.length * k / n + 0.35)
        detail(s, corniche, 15.45, 16.4, LineString([(p.x, p.y), (q.x, q.y)]).buffer(0.31, cap_style="flat"))
        if k % 3 == 1:
            p, q = tour.interpolate(tour.length * k / n), tour.interpolate(tour.length * k / n + 0.45)
            detail(s, noir, 17.0, 17.75, LineString([(p.x, p.y), (q.x, q.y)]).buffer(0.04, cap_style="flat"))
    fiche, _ = toiture(donjon.buffer(0.15, join_style="mitre"), 18.3, 1.55, graine + 3, pignons=False, haut_max=10.5)
    bloc.toitures.append([ardoise, tuffeau] + fiche)
    # La tourelle d'escalier et son chapeau pointu.
    tx, tz = ox - 5.4, oz - 9.8
    tourelle = Point(tx, tz).buffer(2.4, quad_segs=2)
    s.prisme("b", tuffeau, 0, 20.4, tourelle, simplifier=0)
    s.prisme("b", corniche, 20.0, 20.5, Point(tx, tz).buffer(2.65, quad_segs=2), simplifier=0)
    for y in (6.8, 13.2):
        s.prisme("b", corniche, y, y + 0.28, Point(tx, tz).buffer(2.52, quad_segs=2), simplifier=0)
    s.fleches.append([ardoise, r2(tx), r2(tz), 20.5, 2.85, 27.5, 8, "girouette"])
    for y, a in ((3.4, 3.14), (4.9, 3.93), (9.0, 3.14), (10.5, 3.93), (15.0, 3.14), (16.6, 3.93)):
        # Les petites fenêtres de l'escalier montent en tournant.
        x, z, ux, uz = tx + math.cos(a) * 2.24, tz + math.sin(a) * 2.24, -math.sin(a), math.cos(a)
        for couleur, large, haut, saillie in ((corniche, 0.42, 1.5, 0.05), (0x3E5F8C, 0.26, 1.15, 0.1)):
            bas = LineString([(x - ux * large, z - uz * large), (x + ux * large, z + uz * large)]).buffer(saillie, cap_style="flat")
            detail(s, couleur, y - haut / 2, y + haut / 2, bas)
    bloc.silhouette(poly, 15.6, 9.0, pierre, ardoise)


MONUMENTS = {"Château des Ponts de Cé": chateau_des_ponts_de_ce}
