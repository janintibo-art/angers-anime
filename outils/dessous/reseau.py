"""Le réseau du dessous : où passent les galeries, où sont les regards et les salles, à quelle profondeur.

Les galeries suivent les vraies rues d'Angers (donnees/rues.bin, tiré d'OpenStreetMap) ; les lieux sont à leur vraie place
quand elle est connue, sinon au plus près (SOURCES.md dit ce qui est relevé et ce qui est inventé). Tout est en mètres,
dans le repère de la ville : x vers l'est, z vers le sud, y au-dessus de la Maine.

python3 outils/dessous/reseau.py [plan.png]   vérifie que rien ne se croise, et dessine le plan
"""
import heapq
import json
import math
import os
import struct
import sys

import numpy as np

ICI = os.path.dirname(os.path.abspath(__file__))
DONNEES = os.path.join(ICI, "..", "..", "donnees")

# Les sortes de galeries : demi-largeur, hauteur des pieds-droits, hauteur sous clef, demi-largeur de la cunette (0 : pas
# d'eau au milieu) et sa profondeur. Le reste (pierres, lampes, ce qu'on y croise) est dans outils/blender/galeries.py.
SORTES = {
    "collecteur": (1.75, 1.35, 3.20, 0.52, 0.55),      # l'égout de 1900 : brique, tuffeau, deux trottoirs
    "ovoide": (1.30, 1.20, 2.75, 0.0, 0.0),            # une petite conduite toute en brique
    "tuffeau": (1.30, 1.50, 2.75, 0.0, 0.0),           # les couloirs des églises
    "schiste": (1.40, 1.45, 2.85, 0.0, 0.0),           # les souterrains du château
    "cuvelage": (1.70, 1.30, 3.20, 0.0, 0.0),          # sous la Maine : des anneaux de fonte
    "mousse": (1.65, 1.30, 3.05, 0.45, 0.45),          # la Doutre, toujours humide
    "vigneron": (1.55, 1.40, 2.95, 0.0, 0.0),          # la galerie des caves
    "technique": (1.60, 2.45, 2.85, 0.0, 0.0),         # du béton, des tuyaux, des néons
    "romaine": (1.35, 1.55, 2.85, 0.0, 0.0),           # briques et petits moellons
    "tunnel": (2.35, 1.90, 4.60, 0.0, 0.0),            # le Petit Anjou
    "mine": (1.70, 1.80, 3.10, 0.0, 0.0),              # les ardoisières : l'ardoise à vif, des cadres de pin, une voie étroite
}

# Les nœuds : x, z, y du sol, rayon du regard (0 : c'est une salle, dont les portes sont dans PORTES).
NOEUDS = {
    "roi": (-154.0, 164.0, 17.6, 3.7, "Regard du Roi-René"),
    "toussaint": (30.0, 101.0, 21.6, 3.5, "Regard de la rue Toussaint"),
    "freppel": (112.0, 47.0, 19.6, 3.7, "Regard de la place Freppel"),
    "oisellerie": (160.0, -56.0, 14.6, 3.7, "Regard de l'Oisellerie"),
    "ralliement": (268.0, -66.0, 14.9, 3.9, "Regard du Ralliement"),
    "baudriere": (72.0, -131.0, 7.6, 5.6, "La cour des rats"),
    "poissonnerie": (-14.0, -149.0, 2.7, 3.6, "Regard de la Poissonnerie"),
    "port": (-108.0, -214.0, 0.4, 4.6, "Le Port-Ligny d'en dessous"),
    "carmes": (-236.0, -354.0, -0.8, 3.8, "Regard des Carmes"),
    "beaurepaire": (-333.0, -444.0, -0.6, 3.6, "Regard de Beaurepaire"),
    "laiterie": (-430.0, -512.0, 1.2, 3.9, "Regard de la Laiterie"),
    "academie": (-236.0, 262.0, 16.6, 3.7, "Regard de l'Académie"),
    "marceau": (-249.0, 470.0, 17.4, 3.8, "Regard de la rue Marceau"),
    "gare": (-76.0, 574.0, 17.0, 3.7, "Regard de la Gare"),
}

# Les salles : l'origine de leur repère (x, z, y du sol), la direction de leur axe x dans la ville, et leurs portes dans ce
# repère : place (x, z, y), direction vers le dehors, sorte de la galerie qui y arrive. Elles sont bâties par
# outils/blender/souterrains.py.
SALLES = {
    "caveau": ((103.5, 25.0, 20.6), (-0.36, -0.93), {"a": ((0.0, 0.0, 0.0), (-1.0, 0.0), "tuffeau")}),
    "crypte": ((280.5, -78.5, 13.6), (0.71, -0.70), {"a": ((0.0, 0.0, 0.0), (-1.0, 0.0), "tuffeau")}),
    "abri": ((65.0, -112.0, 7.0), (-0.35, 0.94), {"a": ((0.0, 0.0, 0.0), (-1.0, 0.0), "tuffeau")}),
    "casemate": ((-258.0, 119.0, 22.6), (-0.98, -0.20), {"a": ((0.0, 0.0, 0.0), (-1.0, 0.0), "schiste"), "b": ((8.4, 1.6, 0.0), (1.0, 0.0), "schiste")}),
    "cairn": ((-313.0, 57.0, 25.2), (-0.17, -0.985), {"a": ((0.0, 0.0, 0.0), (-1.0, 0.0), "schiste"), "b": ((13.6, 0.0, 0.0), (1.0, 0.0), "schiste")}),
    "puits": ((-296.0, -20.0, 1.0), (1.0, 0.0), {"a": ((-0.8, 5.4, 23.4), (-0.147, 0.989), "schiste"), "b": ((3.86, -3.78, 0.0), (0.714, -0.700), "schiste")}),
    "hublot": ((-157.0, -262.0, -8.4), (-0.69, -0.724), {"a": ((0.0, 0.0, 0.0), (-1.0, 0.0), "cuvelage"), "b": ((11.0, 0.0, 0.0), (1.0, 0.0), "cuvelage")}),
    "ronceray": ((-411.0, -527.0, 1.0), (0.80, -0.60), {"a": ((0.0, 0.0, 0.0), (-1.0, 0.0), "tuffeau")}),
    "caves": ((-218.0, -806.0, -2.2), (0.74, -0.67), {"a": ((0.0, 0.0, 0.0), (-1.0, 0.0), "vigneron")}),
    "thermes": ((-287.0, 478.0, 16.6), (-0.86, 0.51), {"a": ((0.0, 0.0, 0.0), (-1.0, 0.0), "romaine"), "b": ((11.0, 1.4, 0.0), (1.0, 0.0), "romaine")}),
    "mithra": ((-333.0, 512.0, 15.6), (-0.80, 0.60), {"a": ((0.0, 0.0, 0.0), (-1.0, 0.0), "romaine")}),
    "tunnel": ((4.0, 636.0, 17.4), (1.0, -0.153), {"a": ((0.0, 0.0, 0.0), (-1.0, 0.0), "romaine")}),
    "necropole": ((-54.0, 600.0, 17.0), (0.80, 0.60), {"a": ((0.0, 0.0, 0.0), (-1.0, 0.0), "romaine"), "b": ((15.0, 0.0, 0.0), (1.0, 0.0), "romaine")}),
    # Les Fonds : à six kilomètres de là, au pied des puits de l'Hermitage. La draisine fait la route (outils/blender/ardoisieres.py).
    "halte": ((-158.0, 131.0, 14.9), (-0.06, -1.0), {"a": ((0.0, 0.0, 0.0), (-1.0, 0.0), "mine")}),
    "recette": ((5556.0, 2722.0, -54.4), (-0.90, -0.43), {"a": ((0.0, 0.0, 0.0), (-1.0, 0.0), "mine")}),
    "chambre": ((5612.0, 2748.0, -58.0), (0.94, 0.34), {"a": ((0.0, 0.0, 0.0), (-1.0, 0.0), "mine"), "b": ((66.0, -4.0, -41.2), (1.0, 0.0), "mine")}),
    "asaphe": ((5700.0, 2783.0, -99.6), (0.62, 0.78), {"a": ((0.0, 0.0, 0.0), (-1.0, 0.0), "mine")}),
}

# Les galeries : d'où, vers où, sorte, points de passage (x, z), ou les rues à suivre ; le nom qui se lit sur la plaque.
ARETES = [
    ("g_toussaint", "roi", "toussaint", "collecteur", ["Rue Toussaint"], "Rue Toussaint"),
    ("g_freppel", "toussaint", "freppel", "collecteur", ["Rue Toussaint"], "Rue Toussaint"),
    ("g_choeur", "freppel", "caveau.a", "tuffeau", [], "Sous la cathédrale"),
    ("g_montault", "freppel", "oisellerie", "ovoide", ["Rue Montault"], "Rue Montault"),
    ("g_chaussee", "oisellerie", "ralliement", "collecteur", [(212, -29), (226, -36)], "Rue Chaussée-Saint-Pierre"),
    ("g_maurille", "ralliement", "crypte.a", "tuffeau", [], "Sous la place du Ralliement"),
    ("g_baudriere", "oisellerie", "baudriere", "collecteur", ["Rue Baudrière"], "Rue Baudrière"),
    ("g_abri", "baudriere", "abri.a", "tuffeau", [], "Abri n° 7"),
    ("g_baudriere_bas", "baudriere", "poissonnerie", "collecteur", [(36, -147), (6, -152)], "Rue Baudrière"),
    ("g_ligny", "poissonnerie", "port", "collecteur", [(-52, -181), (-90, -212)], "Rue de la Poissonnerie"),
    ("g_maine", "port", "hublot.a", "cuvelage", [], "Sous la Maine"),
    ("g_carmes", "hublot.b", "carmes", "cuvelage", [], "Sous la Maine"),
    ("g_beaurepaire", "carmes", "beaurepaire", "mousse", [(-250, -371), (-292, -409)], "Rue Beaurepaire"),
    ("g_laiterie", "beaurepaire", "laiterie", "mousse", [(-365, -471), (-398, -492)], "Rue Beaurepaire"),
    ("g_ronceray", "laiterie", "ronceray.a", "tuffeau", [], "Abbaye du Ronceray"),
    ("g_vignerons", "laiterie", "caves.a", "vigneron", [(-446, -556), (-424, -592), (-372, -640), (-338, -700), (-262, -748), (-236, -790)], "Galerie des Vignerons"),
    ("g_champs", "roi", "casemate.a", "schiste", [(-186, 156), (-226, 124)], "Porte des Champs"),
    ("g_logis", "casemate.b", "cairn.a", "schiste", [(-284, 111), (-303, 94)], "Sous la cour du château"),
    ("g_promontoire", "cairn.b", "puits.a", "schiste", [(-318, 22), (-303, 2)], "Le promontoire"),
    ("g_bout", "puits.b", "port", "schiste", [(-262, -52), (-222, -92), (-186, -122), (-150, -162), (-132, -196)], "Promenade du Bout-du-Monde"),
    ("g_kennedy", "roi", "academie", "technique", [(-186, 196), (-206, 216)], "Place Kennedy"),
    ("g_marceau", "academie", "marceau", "technique", [(-238, 292), (-232, 316), (-243, 410)], "Rue Marceau"),
    ("g_temple", "marceau", "thermes.a", "romaine", [(-268, 468)], "Rue du Temple"),
    ("g_mithra", "thermes.b", "mithra.a", "romaine", [(-310, 494)], "Allée du Mithraeum"),
    ("g_terrasse", "marceau", "gare", "collecteur", [(-226, 482), (-156, 506), (-138, 556), (-112, 574)], "Rue Sarret-Terrasse"),
    ("g_quais", "gare", "necropole.a", "romaine", [], "Sous la gare"),
    ("g_petit_anjou", "necropole.b", "tunnel.a", "romaine", [(-22, 624)], "Le Petit Anjou"),
    ("g_halte", "roi", "halte.a", "mine", [], "Ligne du Fond"),
    ("g_fond", "recette.a", "chambre.a", "mine", [(5574, 2737), (5594, 2737)], "Sous l'Hermitage"),
    ("g_vieux", "chambre.b", "asaphe.a", "mine", [], "Sous le vieux fond"),
]


# --- Les rues ----------------------------------------------------------------------------------------------------------------

def _paquet(nom):
    import zstandard
    o = open(os.path.join(DONNEES, nom), "rb").read()
    n = struct.unpack("<I", o[:4])[0]
    table = json.loads(o[4:4 + n].decode())

    def octets(rubrique, cle=""):
        d, long, plein = table[rubrique][cle][:3]
        return zstandard.ZstdDecompressor().decompress(o[4 + n + d:4 + n + d + long], max_output_size=plein)
    return table, octets


class Rues:
    def __init__(self):
        table, octets = _paquet("rues.bin")
        self.noms = table["noms_"]
        self.n = np.frombuffer(octets("noeuds"), "<f4").reshape(-1, 3)
        self.a = np.frombuffer(octets("aretes"), "<i4").reshape(-1, 5)
        self.q = np.frombuffer(octets("points"), "<i2").reshape(-1, 3)
        self.voisins = {}
        for k in range(len(self.a)):
            i, j = int(self.a[k][0]), int(self.a[k][1])
            long = self.long(self.trace(k))
            self.voisins.setdefault(i, []).append((j, k, long))
            self.voisins.setdefault(j, []).append((i, k, long))
        self.utiles = np.array([i in self.voisins for i in range(len(self.n))])

    @staticmethod
    def long(p):
        return float(np.linalg.norm(np.diff(p[:, [0, 2]], axis=0), axis=1).sum())

    def trace(self, k):
        i, _, _, p, c = self.a[k]
        return self.n[i] + self.q[p:p + c] * [1 / 20, 1 / 50, 1 / 20]

    def pres(self, x, z):
        return int(np.where(self.utiles, np.hypot(self.n[:, 0] - x, self.n[:, 2] - z), 1e9).argmin())

    def route(self, a, b, prefere=()):
        """Le chemin par les rues (x, z), en préférant celles qu'on nomme."""
        s, e = self.pres(*a), self.pres(*b)
        d, avant, file = {s: 0.0}, {}, [(0.0, s)]
        while file:
            c, u = heapq.heappop(file)
            if u == e:
                break
            if c > d[u]:
                continue
            for v, k, long in self.voisins[u]:
                nom = self.noms[self.a[k][2]]
                cv = c + long * (0.35 if nom in prefere else (1.0 if nom else 1.7))
                if cv < d.get(v, 1e18):
                    d[v], avant[v] = cv, (u, k)
                    heapq.heappush(file, (cv, v))
        morceaux, u = [], e
        while u != s:
            p, k = avant[u]
            t = self.trace(k)
            morceaux.append(t if self.a[k][0] == p else t[::-1])
            u = p
        pts = [morceaux[-1][0]]
        for t in morceaux[::-1]:
            pts += list(t[1:])
        return np.array(pts)[:, [0, 2]]


# --- Les lignes ----------------------------------------------------------------------------------------------------------------

def simplifier(p, ecart):
    """Douglas et Peucker : les mêmes virages, moins de points."""
    if len(p) < 3:
        return p
    a, b = p[0], p[-1]
    d = b - a
    n = np.linalg.norm(d)
    e = np.abs(d[0] * (p[:, 1] - a[1]) - d[1] * (p[:, 0] - a[0])) / n if n > 1e-6 else np.linalg.norm(p - a, axis=1)
    k = int(e.argmax())
    if e[k] < ecart:
        return np.array([a, b])
    return np.concatenate([simplifier(p[:k + 1], ecart)[:-1], simplifier(p[k:], ecart)])


def arrondir(p, rayon, pas=0.55):
    """Des virages en arc de cercle, et des points réguliers : tous les mètres et demi tout droit, serrés dans les virages."""
    res = [p[0]]
    for i in range(1, len(p) - 1):
        a, b, c = p[i - 1], p[i], p[i + 1]
        u, v = (a - b) / np.linalg.norm(a - b), (c - b) / np.linalg.norm(c - b)
        angle = math.acos(np.clip(u @ v, -1, 1))
        if math.pi - angle < 0.03:
            res.append(b)
            continue
        t = rayon / math.tan(angle / 2)
        t = min(t, 0.48 * np.linalg.norm(a - b), 0.48 * np.linalg.norm(c - b))
        r = t * math.tan(angle / 2)
        centre = b + (u + v) / np.linalg.norm(u + v) * (r / math.sin(angle / 2))
        d0, d1 = b + u * t - centre, b + v * t - centre
        ouvre = math.pi - angle
        nb = max(2, int(math.ceil(ouvre * r / pas)))
        sens = np.sign(d0[0] * d1[1] - d0[1] * d1[0])
        for k in range(nb + 1):
            w = sens * ouvre * k / nb
            res.append(centre + np.array([d0[0] * math.cos(w) - d0[1] * math.sin(w), d0[0] * math.sin(w) + d0[1] * math.cos(w)]))
    res.append(p[-1])
    res = np.array(res)
    garde = [0]
    for i in range(1, len(res)):
        if np.linalg.norm(res[i] - res[garde[-1]]) > 0.05 or i == len(res) - 1:
            garde.append(i)
    res = res[garde]
    fin = [res[0]]
    for a, b in zip(res[:-1], res[1:]):
        nb = max(1, int(round(np.linalg.norm(b - a) / 1.5)))
        fin += [a + (b - a) * k / nb for k in range(1, nb + 1)]
    return np.array(fin)


# --- Les portes et les tracés ---------------------------------------------------------------------------------------------------

def porte(ou):
    """(x, z, y), direction vers le dehors (x, z) et rayon : 0 pour une salle, celui du regard sinon."""
    if "." in ou:
        salle, p = ou.split(".")
        (ox, oz, oy), axe, portes = SALLES[salle]
        axe = np.array(axe) / np.hypot(*axe)
        travers = np.array([-axe[1], axe[0]])             # z du repère de la salle
        (x, z, y), d, _ = portes[p]
        return np.array([ox, oz]) + axe * x + travers * z, oy + y, axe * d[0] + travers * d[1], 0.0
    x, z, y, r, _ = NOEUDS[ou]
    return np.array([x, z]), y, None, r


def tracer(a, rues=None):
    """Les points d'une galerie (x, y, z), d'un bout à l'autre : du centre d'un regard, ou du seuil d'une salle."""
    nom, de, vers, sorte, via, _ = a
    p0, y0, d0, r0 = porte(de)
    p1, y1, d1, r1 = porte(vers)
    if via and isinstance(via[0], str):
        q = simplifier((rues or Rues()).route(p0, p1, via), 1.6)
        q = [k for k in q if np.linalg.norm(k - p0) > r0 + 9.0 and np.linalg.norm(k - p1) > r1 + 9.0]
    else:
        q = [np.array(k, float) for k in via]
    pts = [p0] + ([p0 + d0 * 4.0] if d0 is not None else []) + q + ([p1 + d1 * 4.0] if d1 is not None else []) + [p1]
    demi = SORTES[sorte][0]
    ligne = arrondir(np.array(pts), max(4.5, demi * 3.2))
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(ligne, axis=0), axis=1))])
    plat0, plat1 = (r0 + 1.2 if r0 else 1.5), (r1 + 1.2 if r1 else 1.5)
    t = np.clip((s - plat0) / max(s[-1] - plat0 - plat1, 0.1), 0, 1)
    # Une pente régulière, qui s'adoucit sur deux mètres à chaque bout.
    k = min(2.5 / max(s[-1] - plat0 - plat1, 5.0), 0.3)
    f = np.where(t < k, t * t / (2 * k), np.where(t > 1 - k, 1 - k - (1 - t) ** 2 / (2 * k), t - k / 2)) / (1 - k)
    return np.column_stack([ligne[:, 0], y0 + (y1 - y0) * f, ligne[:, 1]]), s


def pente(p, s):
    return float(np.abs(np.gradient(p[:, 1], s)).max())


def verifier(traces):
    """Deux galeries, ou une galerie et une salle qui n'est pas la sienne, ne se touchent jamais : un mètre de terre au moins."""
    maux = []
    gros = {}
    for a in ARETES:
        p, s = traces[a[0]]
        gros[a[0]] = p[::2]
    boites = {n: [np.array([x, y, z]), r + 0.5] for n, (x, z, y, r, _) in NOEUDS.items()}
    for i, a in enumerate(ARETES):
        for b in ARETES[i + 1:]:
            da, db = SORTES[a[3]], SORTES[b[3]]
            communs = {k.split(".")[0] for k in a[1:3]} & {k.split(".")[0] for k in b[1:3]}
            p, q = gros[a[0]], gros[b[0]]
            for c in communs:                             # près du nœud partagé, elles se rejoignent
                o = porte([k for k in a[1:3] if k.split(".")[0] == c][0])
                o2 = porte([k for k in b[1:3] if k.split(".")[0] == c][0])
                p = p[np.hypot(p[:, 0] - o[0][0], p[:, 2] - o[0][1]) > (o[3] + 2.5 if o[3] else 2.0)]
                q = q[np.hypot(q[:, 0] - o2[0][0], q[:, 2] - o2[0][1]) > (o2[3] + 2.5 if o2[3] else 2.0)]
            if not len(p) or not len(q):
                continue
            plat = np.hypot(p[:, None, 0] - q[None, :, 0], p[:, None, 2] - q[None, :, 2])
            haut = np.abs(p[:, None, 1] - q[None, :, 1])
            touche = (plat < da[0] + db[0] + 1.0) & (haut < 4.6)
            if touche.any():
                k = np.unravel_index(np.where(touche, plat, 1e9).argmin(), plat.shape)
                maux.append("%s et %s se touchent vers %s (%.1f m)" % (a[0], b[0], np.round(p[k[0]]).astype(int).tolist(), plat[k]))
        for n, (c, r) in boites.items():
            if n in a[1:3]:
                continue
            p = gros[a[0]]
            d = np.hypot(p[:, 0] - c[0], p[:, 2] - c[2])
            if ((d < r + SORTES[a[3]][0] + 1.0) & (np.abs(p[:, 1] - c[1]) < 6.5)).any():
                maux.append("%s passe dans le regard %s" % (a[0], n))
    return maux


def tout():
    rues = Rues()
    return {a[0]: tracer(a, rues) for a in ARETES}


if __name__ == "__main__":
    traces = tout()
    total = 0.0
    for a in ARETES:
        p, s = traces[a[0]]
        total += s[-1]
        print("%-16s %-11s %5.0f m, de %5.1f a %5.1f, pente %4.1f %%" % (a[0], a[3], s[-1], p[0, 1], p[-1, 1], 100 * pente(p, s)))
    print("%.0f m en tout" % total)
    for m in verifier(traces):
        print("!!", m)
    # Les angles entre les galeries d'un même regard.
    for n, (x, z, y, r, _) in NOEUDS.items():
        an = []
        for a in ARETES:
            for bout, k in ((a[1], 0), (a[2], -1)):
                if bout == n:
                    p, s = traces[a[0]]
                    q = p[np.argmin(np.abs(s - (r + 1.5)))] if k == 0 else p[np.argmin(np.abs(s[-1] - s - (r + 1.5)))]
                    an.append((math.degrees(math.atan2(q[2] - z, q[0] - x)) % 360, a[0], math.degrees(math.asin(SORTES[a[3]][0] / r))))
        an.sort()
        for i in range(len(an)):
            e = (an[(i + 1) % len(an)][0] - an[i][0]) % 360 if len(an) > 1 else 360
            besoin = an[i][2] + an[(i + 1) % len(an)][2] + 8
            if len(an) > 1 and e < besoin:
                print("!! regard %s : %s et %s trop serrées, %.0f° pour %.0f°" % (n, an[i][1], an[(i + 1) % len(an)][1], e, besoin))
        print("%-13s %s" % (n, "  ".join("%s %.0f°" % (k[1], k[0]) for k in an)))
