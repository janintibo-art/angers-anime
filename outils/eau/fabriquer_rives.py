#!/usr/bin/env python3
"""Ce que l'eau reflète : une carte de la région, une case tous les dix mètres, que lit shaders/eau.gdshader.

Utilisation :  python3 fabriquer_rives.py dossier_donnees sud_a_plat.bin,ouest_a_plat.bin   (lit angers_centre.json, sud.bin,
ouest.bin et relief.bin, et l'eau des lointains dans la ville à plat ; écrit rives.bin). À refaire après tout changement
de l'eau, des bâtiments ou du relief.

Deux images de quatre octets par case, et la trame des ondes, une image de 256 points qui se répète :
  formes   : courant (x, z), distance à la rive (négative sur la terre), hauteur de ce qui se dresse là ;
  couleurs : la teinte des façades, des arbres ou du sol, puis la part de fenêtres qui s'allument la nuit ;
  ondes    : pente de l'eau (x, z), rides, et grandes taches douces (nuages et risées).

Le courant est celui d'une eau qui descend de la Maine et de la Loire vers l'ouest de la carte : on résout
l'équation de Laplace entre l'amont et l'aval, et l'eau contourne d'elle-même les îles et les piles.
"""
import json
import os
import struct
import sys

import numpy as np
import scipy.sparse as sp
import zstandard
from affine import Affine
from rasterio.features import rasterize
from scipy.ndimage import distance_transform_edt, gaussian_filter
from scipy.sparse.linalg import spsolve
from shapely.geometry import Polygon

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "relief"))
import plat  # noqa: E402

PAS = 10.0
RIVE = (-16.0, 80.0)          # distances que porte un octet, en mètres
HAUT = 64.0                   # hauteurs que porte un octet, en mètres
ARBRE = 0x5F8F4E
EAU = 0x4FA6DC


def lire_paquet(chemin):
    o = open(chemin, "rb").read()
    n = struct.unpack("<I", o[:4])[0]
    table = json.loads(o[4:4 + n])

    def octets(rubrique, cle=""):
        d, taille, brut = table[rubrique][cle]
        return zstandard.ZstdDecompressor().decompress(o[4 + n + d:4 + n + d + taille], max_output_size=brut)
    return table, octets


def bruit(n, bas, haut, pente, graine):
    """Un bruit qui se répète : des ondes d'entre `bas` et `haut` périodes par image, plus faibles quand elles sont fines."""
    alea = np.random.default_rng(graine)
    f = np.hypot(*np.meshgrid(np.fft.fftfreq(n, 1 / n), np.fft.fftfreq(n, 1 / n)))
    force = np.where((f >= bas) & (f <= haut), np.maximum(f, 1e-6) ** -pente, 0.0)
    b = np.fft.ifft2(force * np.exp(2j * np.pi * alea.random((n, n)))).real
    return b / b.std()


def ondes(n=256):
    creux = bruit(n, 3, 22, 1.4, 3)
    dz, dx = np.gradient(np.pad(creux, 1, mode="wrap"))
    dx, dz = dx[1:-1, 1:-1], dz[1:-1, 1:-1]
    rides = 1.0 - np.abs(bruit(n, 3, 12, 1.2, 8)) / 1.6          # les crêtes d'un bruit replié : de fins traits qui se rejoignent
    taches = bruit(n, 1, 14, 1.7, 21)
    return np.stack([dx / dx.std() / 6 + 0.5, dz / dz.std() / 6 + 0.5, np.clip(rides, 0, 1), taches / 6 + 0.5], -1)


def rgb(h):
    return np.array([(h >> 16) & 255, (h >> 8) & 255, h & 255], float)


def main():
    dossier, a_plat = sys.argv[1:3]
    centre = json.load(open(dossier + "/angers_centre.json", encoding="utf-8"))
    carres = plat.Sud(dossier + "/sud.bin," + dossier + "/ouest.bin")
    relief, o_relief = lire_paquet(dossier + "/relief.bin")
    g = np.frombuffer(o_relief("grille"), "<f4").reshape(relief["rangs"], relief["colonnes"])
    x0, z0 = relief["x0"], relief["z0"]
    nx = int((relief["colonnes"] - 1) * relief["pas"] / PAS) + 1
    nz = int((relief["rangs"] - 1) * relief["pas"] / PAS) + 1
    k = int(PAS / relief["pas"])
    sol = g[::k, ::k][:nz, :nx].astype(float)
    # Le centre d'une case de l'image est un point de la grille.
    place = Affine(PAS, 0, x0 - PAS / 2, 0, PAS, z0 - PAS / 2)
    fin = Affine(PAS / 4, 0, x0 - PAS / 2, 0, PAS / 4, z0 - PAS / 2)

    eaux, dresses, arbres = [], [], []
    for d in [centre] + [carres.lire("carres", c) for c in carres.table["carres"]]:
        for p in d["prismes"]:
            if p[0] == "x":
                continue
            forme = Polygon(list(zip(p[4][0][0::2], p[4][0][1::2])), [list(zip(a[0::2], a[1::2])) for a in p[4][1:]]).buffer(0)
            pose = p[9] if len(p) > 9 else 0.0
            pose = float(np.mean(pose)) if isinstance(pose, list) and pose else (0.0 if isinstance(pose, list) else float(pose))
            if p[0] == "e":
                eaux.append(forme)
            elif p[3] - p[2] > 2.0 and forme.area > 12:
                dresses.append((pose + p[3], forme, p[1], p[6] & 3 if len(p) > 6 else 0))
        arbres += [(a[0], a[1], a[2]) for a in d.get("arbres", [])]
    lointains = plat.Sud(a_plat)
    for c in lointains.table["loin"]:
        for couleur, _, anneaux, _ in lointains.lire("loin", c)["s"]:
            if couleur == EAU:
                eaux.append(Polygon(list(zip(anneaux[0][0::2], anneaux[0][1::2])), [list(zip(a[0::2], a[1::2])) for a in anneaux[1:]]).buffer(0))
    print(len(eaux), "plans d'eau,", len(dresses), "murs et bâtiments,", len(arbres), "arbres")

    mouille = rasterize([(e.buffer(0.3), 1) for e in eaux], out_shape=(nz * 4, nx * 4), transform=fin, dtype="uint8") > 0
    # Une maison sur pilotis, un moulin : l'eau passe dessous, mais on n'y voit que le mur.
    mouille &= rasterize([(f, 1) for _, f, _, _ in dresses if f.area > 40], out_shape=mouille.shape, transform=fin, dtype="uint8") == 0
    dist = (distance_transform_edt(mouille) - distance_transform_edt(~mouille)) * PAS / 4
    dist = dist.reshape(nz, 4, nx, 4).mean((1, 3))
    eau = dist > 0

    haut = np.where(eau, 0.0, sol)
    teinte = np.empty((nz, nx, 3))
    teinte[:] = rgb(0xB9B48E)
    vitres = np.zeros((nz, nx))
    for x, z, e in arbres:
        i, j = int(round((x - x0) / PAS)), int(round((z - z0) / PAS))
        if 0 <= i < nx and 0 <= j < nz and not eau[j, i]:
            haut[j, i] = max(haut[j, i], sol[j, i] + 6.5 * e)
            teinte[j, i] = rgb(ARBRE)
    dresses.sort(key=lambda t: t[0])
    rang = rasterize([(f, n + 1) for n, (_, f, _, _) in enumerate(dresses)], out_shape=(nz, nx), transform=place, dtype="int32", all_touched=True)
    vus = (rang > 0) & ~eau
    h = np.array([0.0] + [t[0] + 2.0 for t in dresses])
    c = np.array([[0, 0, 0]] + [rgb(t[2]) for t in dresses])
    f = np.array([0.0] + [1.0 if t[3] else 0.0 for t in dresses])
    haut[vus] = np.maximum(haut, h[rang])[vus]
    teinte[vus] = c[rang][vus]
    vitres[vus] = f[rang][vus]

    # --- Le courant ---------------------------------------------------------------------------
    no = -np.ones((nz, nx), int)
    no[eau] = np.arange(eau.sum())
    j, i = np.nonzero(eau)
    x, z = x0 + i * PAS, z0 + j * PAS
    fixe = np.full(len(i), np.nan)
    fixe[(z < z0 + 25) | ((x > x0 + (nx - 1) * PAS - 25) & (z > 850))] = 1.0      # la Maine arrive par le nord, la Loire et le Louet par l'est
    fixe[x < x0 + 25] = 0.0                     # tout s'en va vers l'ouest
    l, m, v, b = [], [], [], np.zeros(len(i))
    diag = np.full(len(i), 1e-9)
    for dj, di in ((0, 1), (0, -1), (1, 0), (-1, 0)):
        a, e = j + dj, i + di
        ok = (a >= 0) & (a < nz) & (e >= 0) & (e < nx)
        voisin = np.where(ok, no[np.clip(a, 0, nz - 1), np.clip(e, 0, nx - 1)], -1)
        s = np.flatnonzero(voisin >= 0)
        l.append(s); m.append(voisin[s]); v.append(np.full(len(s), -1.0)); diag[s] += 1
    tenu = ~np.isnan(fixe)
    l, m, v = np.concatenate(l), np.concatenate(m), np.concatenate(v)
    garde = ~tenu[l]
    A = sp.csr_matrix((np.r_[v[garde], np.where(tenu, 1.0, diag)], (np.r_[l[garde], np.arange(len(i))], np.r_[m[garde], np.arange(len(i))])), shape=(len(i), len(i)))
    b[tenu] = fixe[tenu]
    phi = spsolve(A.tocsc(), b)
    P = np.zeros((nz, nx)); P[eau] = phi
    poids = gaussian_filter(eau.astype(float), 1.0)
    P = np.where(eau, P, gaussian_filter(P * eau, 1.0) / np.maximum(poids, 1e-6))
    vz, vx = np.gradient(-P)
    vx, vz = gaussian_filter(vx * eau, 1.5), gaussian_filter(vz * eau, 1.5)
    n = np.hypot(vx, vz)
    calme = n < 1e-7                             # un étang : personne n'y pousse l'eau
    vx, vz = np.where(calme, -0.8, vx / np.maximum(n, 1e-12)), np.where(calme, 0.6, vz / np.maximum(n, 1e-12))

    un = lambda t: np.clip(np.round(t * 255), 0, 255).astype(np.uint8)
    formes = np.stack([un(vx * 0.5 + 0.5), un(vz * 0.5 + 0.5), un((dist - RIVE[0]) / (RIVE[1] - RIVE[0])), un(np.where(eau, 0.0, haut) / HAUT)], -1)
    couleurs = np.dstack([teinte.astype(np.uint8), un(vitres)])
    trame = un(ondes())
    table, corps = {"x0": x0, "z0": z0, "pas": PAS, "colonnes": nx, "rangs": nz, "rive": RIVE, "haut": HAUT}, b""
    for nom, im in (("formes", formes), ("couleurs", couleurs), ("ondes", trame)):
        brut = im.tobytes()
        z_ = zstandard.ZstdCompressor(level=19).compress(brut)
        table[nom] = {"": [len(corps), len(z_), len(brut)]}
        corps += z_
    tete = json.dumps(table, ensure_ascii=False).encode()
    with open(dossier + "/rives.bin", "wb") as s:
        s.write(struct.pack("<I", len(tete)) + tete + corps)
    print("rives.bin : %d x %d cases, %d Ko" % (nx, nz, (len(corps) + len(tete)) // 1024))


if __name__ == "__main__":
    main()
