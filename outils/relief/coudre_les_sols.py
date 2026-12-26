"""Continue les sols d'un nouveau morceau de carte dans le centre, jusqu'à la première rue (v56 : l'ouest).

Utilisation :  ANGERS_ZONE=ouest python3 coudre_les_sols.py dossier_brut dossier_ign centre_a_plat.json centre_cousu.json

Le centre est pavé partout où la carte ne dit rien ; les autres quartiers y mettent de l'herbe et des parkings. Au bord, l'herbe
s'arrêtait net, en ligne droite. Ici, les morceaux de pavé nu qui touchent le bord reçoivent les sols que fabriquer_sud.py leur
donnerait : le changement tombe sur une rue ou une maison, là où l'œil l'attend. Le reste du centre ne change pas.
"""
import json
import os
import random
import sys

ICI = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [ICI, os.path.join(ICI, ".."), os.path.join(ICI, "..", "ign")]
import campagne  # noqa: E402
import construire_ville as cv  # noqa: E402
import fabriquer_sud as fs  # noqa: E402
import plat  # noqa: E402
import releve  # noqa: E402
import shapely  # noqa: E402
from shapely.geometry import LineString, box  # noqa: E402
from shapely.ops import unary_union  # noqa: E402

# Le bord ouvert, et la bande du centre où l'on cherche les pavés à remplacer.
BORDS = {"ouest": (LineString([(-790.12, -110), (-790.12, 850)]), box(-790.12, -110, -560, 850))}
FOND = -0.12                                         # l'herbe de dessous (fabriquer_sud.py) : le centre a la sienne


def main():
    dossier, ign, centre, sortie = sys.argv[1:5]
    bord, bande = BORDS[fs.etendue.ZONE]
    with open(centre, encoding="utf-8") as f:
        ville = json.load(f)
    # Les sols du centre s'arrêtaient un centimètre avant le bord : on y voyait un fil clair sur le goudron.
    x0 = bord.bounds[0]
    for p in ville["prismes"]:
        if p[0] == "s":
            for a in p[4]:
                a[0::2] = [x0 if abs(x - x0) < 0.02 else x for x in a[0::2]]
    # Le pavé nu : ce que ni un sol, ni une maison ne couvre.
    formes = [plat.polygone(p[4]) for p in ville["prismes"] if p[0] in "se" or (p[0] == "b" and p[3] > 1.8 and p[2] < 0.5)]
    pris = unary_union([g.buffer(0.02) for g in formes if g.intersects(bande)])
    nus = [g for g in plat.morceaux(bande.difference(pris).buffer(-0.3).buffer(0.3)) if g.distance(bord) < 0.7 and g.area > 4]
    print("morceaux de pavé au bord :", len(nus), "; en mètres carrés :", sorted(round(g.area) for g in nus)[::-1][:12])
    # Les sols de la bande, comme si elle était un carré de l'ouest.
    brut = fs.charger(dossier)
    campagne.completer(brut, ign, fs.MONDE, bande.buffer(90))
    for nom, liste in brut.items():
        fs.D[nom] = fs.Couche(liste)
    en_face = shapely.STRtree([o["g"] for o in fs.ilots(brut)])
    sortes = [o["sorte"] for o in fs.ilots(brut)]
    fs.REGION, fs.DEJA, fs.CARRES = bande, shapely.Polygon(), {(0, 0)}
    fs.forme_du_carre = lambda i, j: bande
    fs.D["ilots"] = fs.Couche(fs.ilots(brut))
    fs.D["champs"] = fs.Couche(campagne.champs(brut, ign, bande.buffer(fs.MARGE + 10), (releve.X0, releve.Z0)))
    b = fs.Bloc(0, 0)
    b.alea = random.Random(56)
    b.lire_les_eaux()
    b.lire_les_rues()
    b.poser_les_sols()
    s, combien = cv.Sortie(), {}
    for nu in nus:
        # L'herbe garde la teinte qu'elle a de l'autre côté du bord.
        pres = nu.buffer(1.5).intersection(bord)
        k = en_face.query(pres.centroid if pres.length else nu.centroid, predicate="within")
        herbe = fs.JARDIN if len(k) and sortes[k[0]] == "jardin" else fs.CAMPAGNE
        for p in b.s.prismes:
            if p[0] != "s" or p[3] == FOND or p[1] == fs.VILLE:
                continue
            g = plat.polygone(p[4]).intersection(nu)
            if g.area > 1:
                teinte = herbe if p[1] in (fs.JARDIN, fs.CAMPAGNE) else p[1]
                s.prisme("s", teinte, p[2], p[3], g, simplifier=0, style=p[6])
                combien["%06x" % teinte] = combien.get("%06x" % teinte, 0) + round(g.area)
    ville["prismes"] += s.prismes
    print("sols cousus :", len(s.prismes), "; mètres carrés par teinte :", combien)
    with open(sortie, "w", encoding="utf-8") as f:
        json.dump(ville, f, ensure_ascii=False, separators=(",", ":"))


if __name__ == "__main__":
    main()
