"""Dit où pousse l'herbe : un bit par mètre carré, pour les touffes que scripts/herbe.gd plante autour du roi.

Utilisation :  python3 outils/arbres/fabriquer_pelouses.py <centre à plat> <sud à plat>,<ouest à plat> donnees/pelouses.bin

Les premiers fichiers sont la ville à plat (angers_centre.json, sud.bin et ouest.bin, voir outils/relief/plat.py). On y
peint les sols dans leur ordre, du plus bas au plus haut, puis les bâtiments : reste l'herbe qu'on voit vraiment.
Rangé par carrés de 320 m, « i_j » depuis (-1440, 850), négatifs à l'ouest et au nord : 320 lignes de 40 octets.
"""
import json
import os
import struct
import sys

import numpy as np
import zstandard
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "relief"))
import plat  # noqa: E402

X0, Z0, COTE = -1440.0, 850.0, 320
OUEST, EST, NORD, SUD = 6, 14, 5, 24           # carrés de part et d'autre de ce point
COLONNES = OUEST + EST
FIN = 2                                        # points par mètre, avant de réduire


def verte(c):
    r, g, b = (c >> 16) & 255, (c >> 8) & 255, c & 255
    return g > r * 1.04 and g > b * 1.18


def main(centre, sud, sortie):
    image = Image.new("L", (COLONNES * COTE * FIN, (NORD + SUD) * COTE * FIN), 0)
    d = ImageDraw.Draw(image)
    gauche, haut = X0 - OUEST * COTE, Z0 - NORD * COTE
    prismes = list(plat.lire_centre(centre)["prismes"])
    s = plat.Sud(sud)
    for cle in s.table["carres"]:
        prismes += s.lire("carres", cle)["prismes"]
    sols = sorted((p for p in prismes if p[0] in "se"), key=lambda p: p[3])
    murs = [p for p in prismes if p[0] not in "se" and p[2] < 2.0]
    for p in sols + murs:
        points = [((q - gauche) * FIN, (r - haut) * FIN) for a in p[4] for q, r in zip(a[0::2], a[1::2])]
        teinte = 255 if p[0] == "s" and verte(p[1]) else 0
        t = p[5]
        for k in range(0, len(t), 3):
            d.polygon((points[t[k]], points[t[k + 1]], points[t[k + 2]]), fill=teinte)
    g = np.asarray(image)
    g = np.minimum(np.minimum(g[0::2, 0::2], g[1::2, 0::2]), np.minimum(g[0::2, 1::2], g[1::2, 1::2])) > 0
    presse = zstandard.ZstdCompressor(level=19)
    corps, table = bytearray(), {"x0": X0, "z0": Z0, "cote": COTE, "carres": {}}
    for j in range(NORD + SUD):
        for i in range(COLONNES):
            m = g[j * COTE:(j + 1) * COTE, i * COTE:(i + 1) * COTE]
            if m.sum() < 30:
                continue
            brut = np.packbits(m, axis=1, bitorder="little").tobytes()
            petit = presse.compress(brut)
            table["carres"][f"{i - OUEST}_{j - NORD}"] = [len(corps), len(petit), len(brut)]
            corps += petit
    t = json.dumps(table, separators=(",", ":")).encode()
    with open(sortie, "wb") as f:
        f.write(struct.pack("<I", len(t)) + t + corps)
    print(f"{g.sum() / 1e6:.2f} km² d'herbe, {len(table['carres'])} carrés, {os.path.getsize(sortie)} octets")
    return g


if __name__ == "__main__":
    masque = main(*sys.argv[1:4])
    if len(sys.argv) > 4:
        Image.fromarray(masque.astype(np.uint8) * 255).save(sys.argv[4])
