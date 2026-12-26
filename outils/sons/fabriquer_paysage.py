"""La carte de ce qu'on entend : pour chaque carré de vingt mètres, combien de circulation, de feuillage, d'eau, de monde
aux terrasses, de murs et de campagne. Le jeu y lit quels bruits monter autour du roi (scripts/paysage.gd).

    python3 outils/sons/fabriquer_paysage.py donnees

Tout vient des données déjà là : les rues, les arbres, les pelouses, les rives, les terrasses, les commerces, les bâtiments.
"""
import json
import os
import struct
import sys

import numpy as np
import zstandard
from scipy.ndimage import distance_transform_edt, gaussian_filter
from scipy.signal import fftconvolve

ICI = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(ICI, "..", "relief"), os.path.join(ICI, "..")]
import etendue  # noqa: E402
import plat  # noqa: E402

PAS = 20.0
X0, Z0 = etendue.TERRAIN_ENTIER[:2]                  # la même étendue que le relief et les rives
NX, NZ = (int(n * 5.0 / PAS) + 1 for n in etendue.TERRAIN_ENTIER[2:])
PISTES = ["route", "feuilles", "eau", "monde", "murs", "champs"]


def paquet(chemin):
    b = open(chemin, "rb").read()
    n = struct.unpack("<I", b[:4])[0]
    table = json.loads(b[4:4 + n])

    def octets(rubrique, cle=""):
        o = table[rubrique][cle]
        return zstandard.ZstdDecompressor().decompress(b[4 + n + o[0]:4 + n + o[0] + o[1]], max_output_size=o[2])
    return table, octets


def semer(points, poids=1.0):
    """Des points (x, z) versés dans la grille ; `poids` : un nombre, ou un par point."""
    g = np.zeros((NZ, NX))
    p = np.asarray(points, float).reshape(-1, 2)
    if not len(p):
        return g
    i = np.round((p[:, 0] - X0) / PAS).astype(int)
    j = np.round((p[:, 1] - Z0) / PAS).astype(int)
    ok = (i >= 0) & (i < NX) & (j >= 0) & (j < NZ)
    np.add.at(g, (j[ok], i[ok]), np.broadcast_to(poids, len(p))[ok])
    return g


def aire(anneau):
    x, z = np.array(anneau[0::2]), np.array(anneau[1::2])
    return 0.5 * abs(np.sum(x * np.roll(z, -1) - np.roll(x, -1) * z)), x.mean(), z.mean()


def main(dossier):
    centre = json.load(open(os.path.join(dossier, "angers_centre.json")))
    carres = plat.Sud(os.path.join(dossier, "sud.bin") + "," + os.path.join(dossier, "ouest.bin"))
    quartiers = [carres.lire("carres", c) for c in carres.table["carres"]]
    tout = [centre] + quartiers

    # La circulation : chaque bout de rue compte selon sa taille ; le bruit s'en va comme le carré de la distance.
    rues = json.load(open(os.path.join(dossier, "reseau.json")))["rues"]
    pts, poids = [], []
    for r in rues:
        axe = {True: 1.0, False: 0.0}[r[5] <= 1.02] or (0.55 if r[5] <= 1.12 else 0.10 if r[5] <= 1.6 else 0.02)
        t = np.array(r[9:], float).reshape(-1, 2)
        for a, b in zip(t, t[1:]):
            n = max(int(np.hypot(*(b - a)) / 5.0), 1)
            for k in range(n):
                pts.append(a + (b - a) * (k + 0.5) / n)
                poids.append(axe * r[3] / 10.0 * np.hypot(*(b - a)) / n)
    g = semer(pts, np.array(poids))
    k = np.arange(-20, 21) * PAS
    noyau = 1.0 / (k[None, :] ** 2 + k[:, None] ** 2 + 18.0 ** 2)
    route = fftconvolve(g, noyau, "same")
    route = np.clip((np.log10(np.maximum(route, 1e-6)) + 1.75) / 1.55, 0, 1)

    # Les feuilles : les arbres, plus un peu de pelouse.
    arbres = [(a[0], a[1]) for d in tout for a in d.get("arbres", [])]
    haies = [(a[0], a[1]) for d in tout for a in d.get("vegetation", [])]
    feuilles = gaussian_filter(semer(arbres) + 0.35 * semer(haies), 0.9)
    pt, po = paquet(os.path.join(dossier, "pelouses.bin"))
    vert = np.zeros((NZ, NX))
    for cle in pt["carres"]:
        i, j = map(int, cle.split("_"))
        o = np.unpackbits(np.frombuffer(po("carres", cle), np.uint8), bitorder="little").reshape(320, 320)
        petit = o.reshape(16, 20, 16, 20).mean(axis=(1, 3))
        a = int(round((pt["x0"] + i * 320 - X0) / PAS))
        b = int(round((pt["z0"] + j * 320 - Z0) / PAS))
        for v in range(16):
            for u in range(16):
                if 0 <= b + v < NZ and 0 <= a + u < NX:
                    vert[b + v, a + u] = petit[v, u]
    vert = gaussian_filter(vert, 0.7)
    feuilles = np.clip(feuilles / 2.2, 0, 1) * 0.75 + np.clip(vert, 0, 1) * 0.35
    feuilles = np.clip(feuilles, 0, 1)

    # L'eau : tout près, on l'entend ; à cent mètres, plus.
    rt, ro = paquet(os.path.join(dossier, "rives.bin"))
    f = np.frombuffer(ro("formes"), np.uint8).reshape(rt["rangs"], rt["colonnes"], 4)
    dedans = f[..., 2] / 255.0 * (rt["rive"][1] - rt["rive"][0]) + rt["rive"][0] > 0.0
    loin = distance_transform_edt(~dedans) * rt["pas"]
    eau = np.clip(1.0 - loin / 110.0, 0, 1)[::2, ::2][:NZ, :NX]

    # Le monde : terrasses, commerces, arrêts, rues où l'on marche.
    terrasses = [(o[0], o[1]) for d in tout for o in d.get("objets", {}).get("terrasse", [])]
    arrets = [(o[0], o[1]) for d in tout for o in d.get("objets", {}).get("abribus", [])]
    pied = [p for p, r_ in zip(pts, poids) if r_ < 0.02 * 5]
    monde = semer(terrasses) + 0.5 * semer(arrets) + 0.02 * semer(pied)
    monde = np.clip(gaussian_filter(monde, 1.1) * 1.9, 0, 1)

    # Les murs : quelle part du sol est bâtie, dans les quatre-vingts mètres alentour.
    p, s = [], []
    for d in tout:
        for q in d.get("prismes", []):
            if q[0] != "b" or q[3] - q[2] < 2.8:
                continue            # l'eau, les ponts, les quais et les trottoirs ne sont pas des murs
            a, x, z = aire(q[4][0])
            n = max(1, int(a / 400.0))
            p += [(x, z)] * n       # un très grand bâtiment ne tient pas dans un seul carré : on l'étale plus bas
            s += [min(a, 6000.0) / n] * n
    bati = semer(p, np.array(s)) / (PAS * PAS)
    murs = np.clip(gaussian_filter(bati, 1.6) * 1.9, 0, 1)
    champs = np.clip(1.0 - gaussian_filter(bati, 6.0) * 9.0, 0, 1) * (1.0 - 0.8 * route)

    pistes = dict(route=route, feuilles=feuilles, eau=eau, monde=monde, murs=murs, champs=champs)
    brut = np.stack([np.clip(np.round(pistes[n] * 255), 0, 255).astype(np.uint8) for n in PISTES]).tobytes()
    z = zstandard.ZstdCompressor(level=19).compress(brut)
    tete = json.dumps({"x0": X0, "z0": Z0, "pas": PAS, "colonnes": NX, "rangs": NZ, "pistes": PISTES, "carte": {"": [0, len(z), len(brut)]}}).encode()
    with open(os.path.join(dossier, "paysage.bin"), "wb") as f_:
        f_.write(struct.pack("<I", len(tete)) + tete + z)
    print("paysage.bin : %d Ko" % (len(z) // 1024))
    for nom, (x, z_) in {"Ralliement": (315, -75), "Chateau": (-280, 68), "Maine": (-400, -163), "Jardin du Mail": (560, -120), "Doutre": (-420, -540),
                         "La Roseraie": (150, 2905), "Loire": (2438, 5474), "Erigne": (1633, 7808), "Roche de Murs": (781, 7413), "Boulevard Foch": (450, 218),
                         "Baumette": (-2371, 2185), "Lac de Maine": (-2690, 1060), "Parc Balzac": (-1290, 215), "Belligan": (-2468, 3511)}.items():
        i, j = int(round((x - X0) / PAS)), int(round((z_ - Z0) / PAS))
        print("  %-15s" % nom, " ".join("%s %.2f" % (n, pistes[n][j, i]) for n in PISTES))
    return pistes


if __name__ == "__main__":
    main(sys.argv[1])
