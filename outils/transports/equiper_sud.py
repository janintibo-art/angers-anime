"""Équipe les quartiers du sud : route dégagée, poteaux du bus 1480, distributeurs du tram, taxis, panneaux de ville.

Utilisation : python3 outils/transports/equiper_sud.py trajets.json sud.bin centre.json reseau.json dossier_de_sortie
Les trois données sortent de fabriquer_sud.py et de etendre_reseau.py, trajets.json de exporter_trajets.gd.
Le dossier de sortie (donnees/) reçoit sud.bin, angers_centre.json et reseau.json. Rien n'est ajouté deux
fois : l'outil part toujours de données neuves.

L'ouest (v56) :  ANGERS_ZONE=ouest python3 outils/transports/equiper_sud.py trajets.json ouest.bin centre.json reseau.json sortie sud.bin
n'équipe que ses carrés : la route des taxis dégagée, leurs stations. Le centre et le sud ne changent pas ; ce qui y gênerait
un nouveau trajet est seulement signalé. La sortie reçoit ouest.bin et reseau.json.
"""
import json
import math
import os
import struct
import sys

import zstandard
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union
from shapely.strtree import STRtree

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import etendue  # noqa: E402
import fabriquer_reseau as fr  # noqa: E402
import fabriquer_sud as fs  # noqa: E402
import placer_stations as ps  # noqa: E402
from degager_trajets import forme  # noqa: E402

r2 = fr.cv.r2
PORTEE = 75.0                # ce qu'on regarde autour d'un arrêt
# Les panneaux d'entrée de ville, au bord de la route du bus : (texte, x, z, vrai si c'est une sortie).
PANNEAUX = [("LES PONTS-DE-CÉ", 2142, 2560, False), ("ANGERS", 2142, 2560, False), ("MÛRS-ÉRIGNÉ", 2420, 6790, False), ("LES PONTS-DE-CÉ", 2420, 6640, False)]

# Les lieux du sud : nom, x, z, hauteur de l'étiquette.
REPERES = [
    ["La Roseraie", 150, 2905, 9], ["Église de la Madeleine", 1434, 1238, 60], ["Pont Bourguignon", 2088.4, 4421, 6], ["Église Saint-Aubin", 2148, 4537, 39],
    ["Château des Ponts-de-Cé", 2280, 5031, 27], ["Pont Dumnacus", 2438, 5474, 6], ["Église Saint-Maurille", 2368, 6072, 46], ["Pont du Louet", 2398, 6587, 6],
    ["Église d'Érigné", 1633, 7808, 39], ["La Roche de Mûrs", 781, 7413, 30],
]


class Paquet:
    """sud.bin, dont on ne déplie que les carrés utiles."""

    def __init__(self, fichier):
        with open(fichier, "rb") as f:
            octets = f.read()
        n = struct.unpack("<I", octets[:4])[0]
        self.table, self.corps = json.loads(octets[4:4 + n]), octets[4 + n:]
        self.lus, self.changes = {}, set()

    def brut(self, rubrique, cle):
        debut, petit, _ = self.table[rubrique][cle]
        return self.corps[debut:debut + petit]

    def carre(self, i, j):
        cle = "%d_%d" % (i, j)
        if cle not in self.table["carres"]:
            return None
        if cle not in self.lus:
            self.lus[cle] = json.loads(zstandard.ZstdDecompressor().decompress(self.brut("carres", cle), max_output_size=self.table["carres"][cle][2]))
        return self.lus[cle]

    def change(self, i, j):
        self.changes.add("%d_%d" % (i, j))

    def ecrire(self, fichier):
        presse, corps, table = zstandard.ZstdCompressor(level=19), bytearray(), dict(self.table)
        for rubrique in ("carres", "loin"):
            places = {}
            for cle, (_, _, grand) in self.table[rubrique].items():
                petit = self.brut(rubrique, cle)
                if rubrique == "carres" and cle in self.changes:
                    texte = json.dumps(self.lus[cle], ensure_ascii=False, separators=(",", ":")).encode()
                    petit, grand = presse.compress(texte), len(texte)
                places[cle] = [len(corps), len(petit), grand]
                corps += petit
            table[rubrique] = places
        tete = json.dumps(table, ensure_ascii=False, separators=(",", ":")).encode()
        with open(fichier, "wb") as f:
            f.write(struct.pack("<I", len(tete)) + tete + corps)
        print(os.path.basename(fichier), ":", len(self.changes), "carrés équipés,", round(os.path.getsize(fichier) / 1e6, 2), "Mo")


def balayages(trajets, rails):
    """Tout ce qu'un bus, un taxi ou une rame occupe en passant : une forme par mètre, sans répétition."""
    res, vus = [], set()

    def le_long(points, ferme, longueur, largeur, empattement):
        nb = len(points)
        for i in range(nb):
            a, b = points[i], points[(i + empattement) % nb if ferme else min(i + empattement, nb - 1)]
            d = math.dist(a, b)
            if d < 0.5:
                continue
            ux, uz = (b[0] - a[0]) / d, (b[1] - a[1]) / d
            cle = (round(a[0]), round(a[1]), round(ux * 6), round(uz * 6), empattement)
            if cle in vus:
                continue                                 # les taxis empruntent souvent les mêmes rues
            vus.add(cle)
            res.append(ps.rectangle((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, ux, uz, longueur, largeur))

    for ligne in ("bus", "bus_sud"):
        le_long(trajets[ligne], True, 11.2, 2.95, 6)
    for _, _, points in trajets["courses"]:
        le_long(points, False, 4.6, 2.3, 3)
    for l in rails:
        for k in range(0, int(l.length), 20):
            res.append(fr.substring(l, k, min(k + 21, l.length)).buffer(1.35, cap_style="flat"))
    return res


def est_une_cloture(p):
    """Une haie, un muret ou un parapet : cela se coupe pour laisser passer. Une maison, jamais."""
    return p[3] < 2.6 or (p[1] in fr.cv.HAIES and p[3] < 3.7)


def degager(d, ou, passages, index_passages, retires, murs):
    """Retire d'un morceau de ville ce qui barre la route ; rend le nombre de sortes de choses touchées.

    retires et murs tiennent le compte de tout ce qui a été ôté, et des murs de maisons que la route frôle."""
    combien = 0
    for sorte in list(d["objets"]):
        if sorte in fr.A_PART:
            continue
        gardes = [o for o in d["objets"][sorte] if len(index_passages.query(forme(sorte, o), predicate="intersects")) == 0]
        if len(gardes) != len(d["objets"][sorte]):
            retires[sorte] = retires.get(sorte, 0) + len(d["objets"][sorte]) - len(gardes)
            combien += 1
            d["objets"][sorte] = gardes
    for sorte, rayon in (("arbres", 0.35), ("vegetation", 0.55)):
        gardes = [a for a in d[sorte] if len(index_passages.query(Point(a[0], a[1]).buffer(rayon * a[2]), predicate="intersects")) == 0]
        if len(gardes) != len(d[sorte]):
            retires[sorte] = retires.get(sorte, 0) + len(d[sorte]) - len(gardes)
            combien += 1
            d[sorte] = gardes
    gardes = []
    for p in d["prismes"]:
        accroche = 0.0
        if p[0] == "b" and p[2] < 2.8 and p[3] > 0.3:
            mur = Polygon(list(zip(p[4][0][0::2], p[4][0][1::2]))).buffer(0)
            accroche = max((passages[i].intersection(mur).area for i in index_passages.query(mur, predicate="intersects")), default=0)
        if accroche > 0.02 and est_une_cloture(p):
            # La route passe, le reste demeure.
            retires["muret"] = retires.get("muret", 0) + 1
            combien += 1
            for q in fr.cv.polygones(mur.difference(unary_union([passages[i] for i in index_passages.query(mur, predicate="intersects")]).buffer(0.25))):
                if q.area > 0.3:
                    gardes.append(p[:4] + list(fr.cv.anneaux_et_triangles(q)) + p[6:8])
            continue
        if accroche > 0.05:
            murs.append("%s %s haut %.1f sur %.2f m²" % (ou, [round(c) for c in mur.centroid.coords[0]], p[3], accroche))
        gardes.append(p)
    d["prismes"] = gardes
    return combien


class Terrain(ps.Terrain):
    """Ce qui empêche de poser quelque chose autour d'un arrêt : le carré, ses voisins et le bord du centre."""

    def __init__(self, x, z, voisins, chaussees, index_chaussees, passages, index_passages):
        zone = Point(x, z).buffer(PORTEE)
        choses, self.pietons = [], []
        for d in voisins:
            pres = {"prismes": [p for p in d["prismes"] if p[0] in "bx" and p[2] < 2.8 and p[3] > 0.3], "objets": d["objets"], "arbres": d["arbres"]}
            choses += [c for c in fr.obstacles(pres) if c.intersects(zone)]
            choses += [Point(v[0], v[1]).buffer(0.6 * v[2]) for v in d["vegetation"] if math.dist(v[:2], (x, z)) < PORTEE]
            choses += [Point(o[0], o[1]).buffer(0.5) for s in fr.A_PART for o in d["objets"].get(s, []) if math.dist(o[:2], (x, z)) < PORTEE]
            choses += [Point(a, b).buffer(0.25) for q in d.get("auvents", []) for a, b in zip(q["poteaux"][0::2], q["poteaux"][1::2]) if math.dist((a, b), (x, z)) < PORTEE]
            for l in d["lignes"].get("pieton", []):
                pts = list(zip(l[0::2], l[1::2]))
                self.pietons += [LineString([a, b]) for a, b in zip(pts, pts[1:]) if a != b and math.dist(a, (x, z)) < PORTEE]
        self.solides, self.index = choses, STRtree(choses or [Point(1e9, 1e9)])
        self.passages = [passages[i] for i in index_passages.query(zone)]
        self.index_passages = STRtree(self.passages or [Point(1e9, 1e9)])
        self.chaussees = [chaussees[i] for i in index_chaussees.query(zone)]
        self.index_chaussees = STRtree(self.chaussees or [Point(1e9, 1e9)])
        self.index_pietons = STRtree(self.pietons or [Point(1e9, 1e9)])
        self.ajouts = []


def au_bord(terrain, ligne, large, arret):
    """Où l'on attend le bus. Un arrêt relevé loin de la chaussée (allée plantée, parvis) est ramené à portée des portes."""
    nom, x, z, _, d = arret
    if ligne.distance(Point(x, z)) < large + 2.0:
        return [x, z]
    m = ps.chercher(terrain, ligne, d, ps.pas(-3, 3, 0.5), ps.pas(large + 0.9, large + 2.6, 0.2), [1], lambda px, pz, ux, uz: Point(px, pz).buffer(0.5), 0.1, large + 1.3)
    if m is None:
        print("arrêt %s : resté à %.1f m de l'axe" % (nom, ligne.distance(Point(x, z))))
        return [x, z]
    print("arrêt %-32s ramené de %.1f à %.1f m de l'axe" % (nom, ligne.distance(Point(x, z)), ligne.distance(Point(m[1], m[2]))))
    return [r2(m[1]), r2(m[2])]


def place_de_josiane(terrain, taxi, borne):
    """Où la chauffeuse attend debout, côté trottoir : les mêmes places que _place_de_josiane() dans transports.gd."""
    x, z, a = taxi
    ax, az = math.sin(a), -math.cos(a)                   # l'avant de la voiture ; sa droite est (-az, ax)
    cote = 1 if (borne[0] - x) * -az + (borne[1] - z) * ax > 0 else -1
    terrain.ajouts.append(ps.rectangle(x, z, ax, az, 4.5, 1.9))
    for lateral, arriere in ((1.55, 0.4), (1.55, 1.4), (1.7, 2.3), (1.55, -1.0), (2.4, 0.0), (2.6, 1.6), (3.2, 0.0), (-1.6, 0.0), (-1.6, 1.4)):
        p = Point(x - az * lateral * cote - ax * arriere, z + ax * lateral * cote - az * arriere)
        if p.distance(Point(borne[:2])) > 0.8 and not len(terrain.index.query(p.buffer(0.4), predicate="intersects")) and not any(g.distance(p) < 0.33 for g in terrain.ajouts):
            return [r2(p.x), r2(p.y)]
    sys.exit("Nulle part où poser Josiane près de " + str(taxi))


def poser_les_stations(reseau, terrain, ranger):
    """Les taxis garés, leur borne et leur chauffeuse, là où le réseau n'a encore que le nom d'une rue."""
    for t in reseau["taxis"]:
        if len(t) >= 6:
            continue
        r, ligne = ps.rue(reseau, t[2])
        ici = ligne.interpolate(t[3])
        gares, borne, ou = ps.poser_une_station(terrain(ici.x, ici.y), ligne, r[3] / 2, t[3], t[1])
        ranger("borne_taxi", borne)
        t[3:] = [ou, gares, borne, place_de_josiane(terrain(*borne[:2]), gares[0], borne)]


def equiper_ouest():
    fichier_trajets, fichier_ouest, fichier_centre, fichier_reseau, sortie, fichier_sud = sys.argv[1:7]
    trajets, ville, reseau = (json.load(open(f)) for f in (fichier_trajets, fichier_centre, fichier_reseau))
    paquet, sud = Paquet(fichier_ouest), Paquet(fichier_sud)
    connues = {t[0] for t in reseau["taxis"] if len(t) >= 6}
    trajets = {"bus": [], "bus_sud": [], "courses": [c for c in trajets["courses"] if not (c[0] in connues and c[1] in connues)]}
    passages = balayages(trajets, [])
    index = STRtree(passages)
    print("nouveaux trajets :", len(trajets["courses"]), "; passages :", len(passages))
    retires, murs = {}, []
    dedans = fs.REGION.buffer(3.0)
    for i, j in sorted({fs.carre_de(g.centroid.x, g.centroid.y) for g in passages if dedans.contains(g.centroid)}):
        if degager(paquet.carre(i, j), "%d_%d" % (i, j), passages, index, retires, murs):
            paquet.change(i, j)
    print("retirés de la route :", retires, "; murs accrochés :", len(murs))
    for m in murs:
        print("  ", m)
    # Le centre et le sud restent tels quels : on dit seulement ce qui y gênerait.
    gene, accroches = {}, []
    degager(ville, "centre", passages, index, gene, accroches)
    print("dans le centre :", gene, accroches)
    for cle in sud.table["carres"]:
        i, j = (int(v) for v in cle.split("_"))
        if len(index.query(etendue.boite_du_carre(i, j), predicate="intersects")):
            gene, accroches = {}, []
            degager(sud.carre(i, j), cle, passages, index, gene, accroches)
            if gene or accroches:
                print("dans le sud, carré", cle, ":", gene, accroches)
    chaussees = [LineString(list(zip(r[9::2], r[10::2]))).buffer(r[3] / 2 + 0.25, cap_style="flat") for r in reseau["rues"]]
    index_chaussees = STRtree(chaussees)

    def terrain(x, z):
        i, j = fs.carre_de(x, z)
        voisins = [paquet.carre(a, b) or sud.carre(a, b) for a in range(i - 1, i + 2) for b in range(j - 1, j + 2) if fs.boite_du_carre(a, b).distance(Point(x, z)) < PORTEE]
        return Terrain(x, z, [d for d in voisins if d] + ([ville] if fs.CENTRE.distance(Point(x, z)) < PORTEE else []), chaussees, index_chaussees, passages, index)

    def ranger(sorte, o):
        i, j = fs.carre_de(o[0], o[1])
        paquet.carre(i, j)["objets"].setdefault(sorte, []).append(o)
        paquet.change(i, j)

    poser_les_stations(reseau, terrain, ranger)
    paquet.ecrire(os.path.join(sortie, "ouest.bin"))
    with open(os.path.join(sortie, "reseau.json"), "w") as f:
        json.dump(reseau, f, ensure_ascii=False, separators=(",", ":"))


def main():
    fichier_trajets, fichier_sud, fichier_centre, fichier_reseau, sortie = sys.argv[1:6]
    trajets, ville, reseau = (json.load(open(f)) for f in (fichier_trajets, fichier_centre, fichier_reseau))
    paquet = Paquet(fichier_sud)
    rails = [LineString(list(zip(l["points"][0::2], l["points"][1::2]))) for l in reseau["tram"]]
    passages = balayages(trajets, rails)
    index_passages = STRtree(passages)
    print("passages :", len(passages))

    # 1. Dégager la route, dans chaque carré traversé et dans le centre.
    traverses = sorted({fs.carre_de(g.centroid.x, g.centroid.y) for g in passages})
    retires, murs = {}, []

    for i, j in traverses:
        d = paquet.carre(i, j)
        if d and degager(d, "%d_%d" % (i, j), passages, index_passages, retires, murs):
            paquet.change(i, j)
    degager(ville, "centre", passages, index_passages, retires, murs)
    print("retirés de la route :", retires)
    print("murs accrochés :", len(murs))
    for m in murs:
        print("  ", m)

    # 2. Les arrêts du bus 1480, les quais du tram, les stations de taxis.
    chaussees = [LineString(list(zip(r[9::2], r[10::2]))).buffer(r[3] / 2 + 0.25, cap_style="flat") for r in reseau["rues"]]
    index_chaussees = STRtree(chaussees)
    ville["objets"]["distributeur"] = [o for o in ville["objets"]["distributeur"] if not any(p[1] == "Létanduère" and p[2:4] == o[:2] for p in reseau["poteaux"])]
    reseau["poteaux"] = [p for p in reseau["poteaux"] if p[1] != "Létanduère"]

    def terrain(x, z):
        i, j = fs.carre_de(x, z)
        voisins = [paquet.carre(a, b) for a in range(i - 1, i + 2) for b in range(j - 1, j + 2)
                   if fs.boite_du_carre(a, b).distance(Point(x, z)) < PORTEE]
        voisins = [d for d in voisins if d]
        if fs.CENTRE.distance(Point(x, z)) < PORTEE:
            voisins.append(ville)
        return Terrain(x, z, voisins, chaussees, index_chaussees, passages, index_passages)

    def ranger(sorte, o):
        """L'objet rejoint les données de l'endroit où il est planté."""
        if fs.CENTRE.contains(Point(o[0], o[1])):
            ville["objets"].setdefault(sorte, []).append(o)
            return
        i, j = fs.carre_de(o[0], o[1])
        paquet.carre(i, j)["objets"].setdefault(sorte, []).append(o)
        paquet.change(i, j)

    connus = {(p[0], p[1]): (p[2], p[3]) for p in reseau["poteaux"]}
    for arret in reseau["bus_sud"]["arrets"]:
        nom, x, z, rang, d = arret
        if ("bus", nom) in connus and math.dist(connus[("bus", nom)], (x, z)) < 20:
            print("poteau %-32s partagé avec le bus du centre" % nom)
            continue
        r, ligne = ps.rue(reseau, reseau["bus_sud"]["boucle"][rang])
        o = ps.poser_un_poteau(terrain(x, z), ligne, r[3] / 2, d, nom)
        reseau["poteaux"].append(["bus", nom] + o)
        ranger("poteau_bus", o)
        arret[1:3] = au_bord(terrain(x, z), ligne, r[3] / 2, arret)
    for l, ligne in zip(reseau["tram"], rails):
        for nom, d in l["arrets"]:
            quai = ligne.interpolate(d)
            if any(p[0] == "tram" and p[1] == nom and quai.distance(Point(p[2], p[3])) < 60 for p in reseau["poteaux"]):
                continue
            o = ps.poser_un_distributeur(terrain(quai.x, quai.y), ligne, d, nom)
            reseau["poteaux"].append(["tram", nom] + o)
            ranger("distributeur", o)
    poser_les_stations(reseau, terrain, ranger)

    ville["reperes"] += REPERES

    # 3. Les panneaux d'entrée de ville, à droite de la route du bus.
    boucle = trajets["bus_sud"]
    reseau["panneaux"] = []
    for n, (texte, x, z, fin) in enumerate(PANNEAUX):
        # À l'aller, le bus descend vers le sud ; au retour il remonte : un panneau pour chaque sens.
        vers_le_sud = n % 2 == 0
        place = min((k for k in range(len(boucle)) if (boucle[(k + 5) % len(boucle)][1] > boucle[k][1]) == vers_le_sud), key=lambda k: math.dist(boucle[k], (x, z)))
        bout = LineString(boucle[max(place - 40, 0):place + 40])
        d = bout.project(Point(boucle[place]))
        m = ps.chercher(terrain(*boucle[place]), bout, d, ps.pas(-30, 30, 1.0), ps.pas(3.0, 9.0, 0.25), [1],
                        lambda px, pz, ux, uz: ps.rectangle(px, pz, -uz, ux, 2.6, 0.4), 0.3, 4.0)
        if m is None:
            sys.exit("Pas de place pour le panneau " + texte)
        # Le panneau regarde ceux qui arrivent.
        o = [r2(m[1]), r2(m[2]), ps.angle_vers(-m[3], -m[4])]
        reseau["panneaux"].append([texte] + o)
        ranger("panneau_ville", o)
        print("panneau %-18s en %s" % (texte, o))

    paquet.ecrire(os.path.join(sortie, "sud.bin"))
    for nom, contenu in (("angers_centre.json", ville), ("reseau.json", reseau)):
        with open(os.path.join(sortie, nom), "w") as f:
            json.dump(contenu, f, ensure_ascii=False, separators=(",", ":"))


if __name__ == "__main__":
    main() if etendue.ZONE == "sud" else equiper_ouest()
