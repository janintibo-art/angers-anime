"""Pose les poteaux d'arrêt, les distributeurs de tickets, les bornes et les taxis garés.

Utilisation : python3 outils/transports/placer_stations.py trajets.json donnees/angers_centre.json donnees/reseau.json
Le fichier trajets.json vient de exporter_trajets.gd. À lancer après degager_trajets.py : chaque chose
est posée au plus près de son arrêt, hors du passage du bus, des taxis et du tram, sans toucher un
mur, un arbre ou un autre objet.

- reseau.json reçoit « poteaux » ([sorte, nom de l'arrêt, x, z, angle]) et la place de chaque taxi garé.
- angers_centre.json reçoit les objets eux-mêmes, posés ensuite comme le reste du mobilier.
"""
import json
import math
import sys

from shapely.geometry import LineString, Point, Polygon
from shapely.strtree import STRtree

import fabriquer_reseau as fr
from degager_trajets import balayer

TAXIS_GARES = {"gare": 3}       # trois taxis en file devant la gare, un seul ailleurs


def rectangle(x, z, ux, uz, longueur, largeur):
    """Rectangle centré en (x, z), sa longueur dans la direction (ux, uz)."""
    return Polygon([(x + ux * p - uz * q, z + uz * p + ux * q) for p, q in
                    ((longueur / 2, largeur / 2), (-longueur / 2, largeur / 2), (-longueur / 2, -largeur / 2), (longueur / 2, -largeur / 2))])


class Terrain:
    """Ce qui empêche de poser quelque chose autour d'un point."""

    def __init__(self, ville, reseau, trajets):
        choses = fr.obstacles(ville)
        choses += [Point(x, z).buffer(0.25) for a in ville["auvents"] for x, z in zip(a["poteaux"][0::2], a["poteaux"][1::2])]
        choses += [Point(v[0], v[1]).buffer(0.6 * v[2]) for v in ville["vegetation"]]
        self.solides, self.index = choses, STRtree(choses)
        passages = list(balayer(trajets["bus"], True, 11.4, 3.1, 6))
        vus = set()
        for _, _, points in trajets["courses"]:
            for k, g in enumerate(balayer(points, False, 4.8, 2.3, 3)):
                cle = (round(points[k][0]), round(points[k][1]))
                if cle not in vus:
                    vus.add(cle)
                    passages.append(g)
        self.rails = [LineString(list(zip(l[0::2], l[1::2]))) for l in ville["lignes"]["tram"]]
        passages += [l.buffer(1.75) for l in self.rails]
        self.passages, self.index_passages = passages, STRtree(passages)
        # Les rues, à leur largeur : un poteau ne se plante pas sur la chaussée.
        self.chaussees = [LineString(list(zip(r[9::2], r[10::2]))).buffer(r[3] / 2 + 0.25, cap_style="flat") for r in reseau["rues"]]
        self.index_chaussees = STRtree(self.chaussees)
        self.pietons = [LineString([a, b]) for l in ville["lignes"]["pieton"] for a, b in zip(zip(l[0::2], l[1::2]), zip(l[2::2], l[3::2])) if a != b]
        self.index_pietons = STRtree(self.pietons)
        self.ajouts = []

    def barre_un_passage(self, forme, ux, uz):
        """Vrai si la forme coupe un chemin piéton qui traverse la rue (ceux qui la longent ne comptent pas)."""
        for i in self.index_pietons.query(forme.buffer(1.0), predicate="intersects"):
            (ax, az), (bx, bz) = self.pietons[i].coords
            if abs((bx - ax) * ux + (bz - az) * uz) < 0.7 * self.pietons[i].length:
                return True
        return False

    def libre(self, forme, marge, chaussee_permise=False):
        f = forme.buffer(marge)
        if len(self.index.query(f, predicate="intersects")) or len(self.index_passages.query(forme, predicate="intersects")):
            return False
        if any(f.intersects(a) for a in self.ajouts):
            return False
        return chaussee_permise or len(self.index_chaussees.query(forme, predicate="intersects")) == 0


def le_long(ligne, d):
    """Point et direction à la distance d (prolongée droit au-delà des bouts)."""
    d = max(0.0, min(d, ligne.length))
    u, v = ligne.interpolate(max(d - 0.8, 0)), ligne.interpolate(min(d + 0.8, ligne.length))
    n = math.hypot(v.x - u.x, v.y - u.y) or 1.0
    p = ligne.interpolate(d)
    return p.x, p.y, (v.x - u.x) / n, (v.y - u.y) / n


def angle_vers(dx, dz):
    """Angle d'un objet dont l'avant (-Z du modèle) regarde vers (dx, dz)."""
    return round(math.atan2(dx, -dz), 3)


def chercher(terrain, ligne, d0, ecarts, reculs, cotes, forme, marge, ideal, chaussee_permise=False, passages_libres=False):
    """Essaie les places le long de la ligne ; rend (note, x, z, ux, uz, côté) de la meilleure."""
    mieux = None
    for de in ecarts:
        x, z, ux, uz = le_long(ligne, d0 + de)
        for cote in cotes:
            for recul in reculs:
                note = abs(de) * 0.35 + abs(recul - ideal) * 1.2
                if mieux and note >= mieux[0]:
                    continue
                px, pz = x - uz * recul * cote, z + ux * recul * cote          # la droite de (ux, uz) est (-uz, ux)
                f = forme(px, pz, ux, uz)
                if terrain.libre(f, marge, chaussee_permise) and not (passages_libres and terrain.barre_un_passage(f, ux, uz)):
                    mieux = (note, px, pz, ux, uz, cote)
    return mieux


def pas(debut, fin, saut):
    n = int(round((fin - debut) / saut))
    return [debut + saut * k for k in range(n + 1)]


def rue(reseau, signee):
    """La fiche d'une rue et son axe, dans le sens où on la parcourt."""
    r = reseau["rues"][abs(signee) - 1]
    points = list(zip(r[9::2], r[10::2]))
    return r, LineString(points if signee > 0 else points[::-1])


def poser_un_poteau(terrain, ligne, large, d, nom):
    """[x, z, angle] d'un poteau de bus : le bus s'arrête le milieu devant l'arrêt, le poteau se dresse près de la porte avant."""
    rond = lambda px, pz, ux, uz: Point(px, pz).buffer(0.32)
    m = chercher(terrain, ligne, d + 4.2, pas(-7, 3, 0.5), pas(large + 0.7, large + 4.0, 0.3), [1], rond, 0.45, large + 0.9)
    # À défaut : plus loin de la porte, ou au bord d'une chaussée voisine.
    m = m or chercher(terrain, ligne, d + 4.2, pas(-14, 8, 0.5), pas(large + 0.4, large + 6.0, 0.3), [1], rond, 0.3, large + 0.9)
    # Rue étroite : plaqué contre la façade, juste hors du passage du bus.
    m = m or chercher(terrain, ligne, d + 4.2, pas(-16, 10, 0.5), pas(2.6, large + 6.0, 0.1), [1],
                      lambda px, pz, ux, uz: Point(px, pz).buffer(0.17), 0.06, large + 0.9, True)
    if m is None:
        sys.exit("Pas de place pour le poteau de " + nom)
    terrain.ajouts.append(Point(m[1], m[2]).buffer(0.32))
    print("poteau %-32s à %.1f du milieu du bus" % (nom, math.dist((m[1], m[2]), ligne.interpolate(d).coords[0])))
    return [fr.cv.r2(m[1]), fr.cv.r2(m[2]), angle_vers(m[3], m[4])]


def poser_un_distributeur(terrain, ligne, d, nom):
    """[x, z, angle] d'un distributeur de tickets, sur le quai, à portée des portes du tram."""
    m = None
    for ecarts, reculs, marge, chaussee in ((pas(-13, 13, 0.5), pas(2.5, 4.6, 0.3), 0.3, False), (pas(-15, 15, 0.5), pas(2.5, 7.0, 0.3), 0.15, True)):
        for sens in (1, -1):
            # La machine, et un bon mètre devant l'écran pour s'y tenir.
            c = chercher(terrain, ligne, d, ecarts, reculs, [1, -1],
                         lambda px, pz, ux, uz: rectangle(px + ux * sens * 0.6, pz + uz * sens * 0.6, ux, uz, 1.9, 0.9), marge, 3.0, chaussee)
            if c and (m is None or c[0] < m[0]):
                m, face = c, sens
        if m:
            break
    if m is None:
        sys.exit("Pas de place pour le distributeur de " + nom)
    terrain.ajouts.append(rectangle(m[1], m[2], m[3], m[4], 0.7, 0.9))
    print("distributeur %-20s à %.1f des rails" % (nom, ligne.distance(Point(m[1], m[2]))))
    return [fr.cv.r2(m[1]), fr.cv.r2(m[2]), angle_vers(m[3] * face, m[4] * face)]


def poser_une_station(terrain, ligne, large, d, nom, combien=1, deux_cotes=False):
    """Les taxis garés le long du trottoir de droite, et leur borne à côté du premier : (taxis, borne, distance)."""
    gares = []
    for k in range(combien):
        voiture = lambda px, pz, ux, uz: rectangle(px, pz, ux, uz, 4.5, 1.95)
        m = chercher(terrain, ligne, d + 1.5 - 6.2 * k, pas(-14, 14, 0.5), pas(1.9, large + 4.4, 0.2), [1, -1] if deux_cotes else [1],
                     voiture, 0.3, max(large - 0.4, 2.6), True, True)
        m = m or chercher(terrain, ligne, d, pas(-45, 45, 0.5), pas(1.9, large + 9.0, 0.2), [1, -1], voiture, 0.2, max(large - 0.4, 2.6), True)
        if m is None:
            print("  pas de place pour le taxi n°", k + 1, "à", nom)
            break
        gares.append([fr.cv.r2(m[1]), fr.cv.r2(m[2]), angle_vers(m[3], m[4])])
        terrain.ajouts.append(rectangle(m[1], m[2], m[3], m[4], 4.5, 1.95))
        if k == 0:
            premier = m
    if not gares:
        sys.exit("Aucune place de taxi à " + nom)
    # La borne : côté trottoir de la première voiture, vers l'avant.
    _, x, z, ux, uz, cote = premier
    axe = LineString([(x - ux * 9, z - uz * 9), (x + ux * 9, z + uz * 9)])
    b = chercher(terrain, axe, 9 + 1.2, pas(-5, 5, 0.4), pas(1.5, 4.0, 0.25), [cote, -cote],
                 lambda px, pz, vx, vz: Point(px, pz).buffer(0.3), 0.4, 1.7)
    if b is None:
        b = chercher(terrain, axe, 9 + 1.2, pas(-7, 7, 0.4), pas(1.5, 6.0, 0.25), [cote, -cote],
                     lambda px, pz, vx, vz: Point(px, pz).buffer(0.3), 0.3, 1.7, True)
    if b is None:
        sys.exit("Pas de place pour la borne de " + nom)
    terrain.ajouts.append(Point(b[1], b[2]).buffer(0.3))
    print("taxi %-38s à %.1f de l'axe, borne à %.1f de la voiture" % (nom, ligne.distance(Point(x, z)), math.dist((x, z), (b[1], b[2]))))
    # La course finit là où le premier taxi est garé.
    return gares, [fr.cv.r2(b[1]), fr.cv.r2(b[2]), angle_vers(ux, uz)], round(ligne.project(Point(x, z)), 2)


def main():
    trajets = json.load(open(sys.argv[1]))
    ville = json.load(open(sys.argv[2]))
    reseau = json.load(open(sys.argv[3]))
    for sorte in ("poteau_bus", "distributeur", "borne_taxi"):
        ville["objets"].pop(sorte, None)
    terrain = Terrain(ville, reseau, trajets)
    poteaux, objets = [], {"poteau_bus": [], "distributeur": [], "borne_taxi": []}
    for nom, x, z, rang, d in reseau["bus"]["arrets"]:
        r, ligne = rue(reseau, reseau["bus"]["boucle"][rang])
        objets["poteau_bus"].append(poser_un_poteau(terrain, ligne, r[3] / 2, d, nom))
        poteaux.append(["bus", nom] + objets["poteau_bus"][-1])
    faits = {}
    for l in reseau["tram"]:
        ligne = LineString(list(zip(l["points"][0::2], l["points"][1::2])))
        for nom, d in l["arrets"]:
            if nom in faits and faits[nom].distance(ligne.interpolate(d)) < 60:
                continue                             # un seul distributeur pour les deux voies
            objets["distributeur"].append(poser_un_distributeur(terrain, ligne, d, nom))
            faits[nom] = Point(objets["distributeur"][-1][:2])
            poteaux.append(["tram", nom] + objets["distributeur"][-1])
    for t in reseau["taxis"]:
        cle, nom, signee, d = t[:4]
        r, ligne = rue(reseau, signee)
        gares, borne, ou = poser_une_station(terrain, ligne, r[3] / 2, d, nom, TAXIS_GARES.get(cle, 1), cle == "gare")
        objets["borne_taxi"].append(borne)
        t[3:] = [ou, gares, borne]
    reseau["poteaux"] = poteaux
    ville["objets"].update(objets)
    for chemin, contenu in ((sys.argv[2], ville), (sys.argv[3], reseau)):
        with open(chemin, "w") as f:
            json.dump(contenu, f, ensure_ascii=False, separators=(",", ":"))


if __name__ == "__main__":
    main()
