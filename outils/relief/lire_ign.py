"""Lit le relief de l'IGN (RGE ALTI 1 m, Licence Ouverte 2.0) dans les tuiles libres de Mapterhorn.

Utilisation :  python3 lire_ign.py sortie.npz [finesse] [x0,z0,x1,z1]
  finesse : 16 (0,8 m par point) pour la région qu'on visite, 13 (6,5 m) pour l'horizon.
Sortie : les altitudes au-dessus de la mer, en mètres, dans la projection des tuiles ; fabriquer_terrain.py
les ramène dans le repère du jeu. Il faut `pip install pmtiles pillow numpy` et une connexion.
"""
import concurrent.futures as cf
import io
import math
import sys
import urllib.request

import numpy as np
from PIL import Image
from pmtiles.reader import Reader

ARCHIVE = "https://s3.us-west-2.amazonaws.com/us-west-2.opendata.source.coop/mapterhorn/mapterhorn/6-31-22.pmtiles"
LON0, LAT0 = -0.5560, 47.4705
MX, MZ = 111320 * math.cos(math.radians(LAT0)), 110950
COTE = 512


def octets(debut, n):
    demande = urllib.request.Request(ARCHIVE, headers={"Range": "bytes=%d-%d" % (debut, debut + n - 1)})
    for essai in range(4):
        try:
            return urllib.request.urlopen(demande, timeout=60).read()
        except OSError:
            if essai == 3:
                raise


def tuile(x, z, finesse):
    n = 2 ** finesse
    lon, lat = LON0 + x / MX, LAT0 - z / MZ
    return int((lon + 180) / 360 * n), int((1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * n)


def main():
    sortie = sys.argv[1]
    finesse = int(sys.argv[2]) if len(sys.argv) > 2 else 16
    x0, z0, x1, z1 = (float(v) for v in sys.argv[3].split(",")) if len(sys.argv) > 3 else (-1700, -900, 3300, 8900)
    archive = Reader(octets)
    archive.header()
    (tx0, ty0), (tx1, ty1) = tuile(x0, z0, finesse), tuile(x1, z1, finesse)
    g = np.full(((ty1 - ty0 + 1) * COTE, (tx1 - tx0 + 1) * COTE), np.nan, np.float32)

    def lire(k):
        image = archive.get(finesse, *k)
        if image is None:
            return k, None
        rvb = np.asarray(Image.open(io.BytesIO(image)).convert("RGB")).astype(np.float32)
        return k, rvb[..., 0] * 256 + rvb[..., 1] + rvb[..., 2] / 256 - 32768

    cases = [(x, y) for x in range(tx0, tx1 + 1) for y in range(ty0, ty1 + 1)]
    with cf.ThreadPoolExecutor(16) as fils:
        for (x, y), m in fils.map(lire, cases):
            if m is None:
                print("tuile absente", x, y)
                continue
            g[(y - ty0) * COTE:(y - ty0 + 1) * COTE, (x - tx0) * COTE:(x - tx0 + 1) * COTE] = m
    print(len(cases), "tuiles,", g.shape, "de", np.nanmin(g), "à", np.nanmax(g), "m,", int(np.isnan(g).sum()), "trous")
    np.savez_compressed(sortie, g=g, tx0=tx0, ty0=ty0, z=finesse)


if __name__ == "__main__":
    main()
