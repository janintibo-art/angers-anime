"""Télécharge le relevé laser et la photo aérienne de l'IGN (LiDAR HD et BD ORTHO, Licence Ouverte 2.0) de la zone du jeu.

Utilisation : python3 outils/ign/telecharger_images.py dossier_sortie [--zone=x0,z0,x1,z1]
Écrit mnh.npy (hauteur au-dessus du sol, en centimètres) et ortho.npy (couleurs), un point tous les 50 cm, dans le
repère du jeu : pour le sud, colonne = (x + 1500) / 0,5 et ligne = (z + 700) / 0,5. Compter 800 Mo et une dizaine de minutes.
`ANGERS_ZONE=ouest` : le même travail pour un autre morceau de la carte (voir etendue.py).
`--zone` : seulement ce rectangle, en mètres du jeu, dans des tableaux déjà faits (pour en rafraîchir un coin).
Dépendances : pip install numpy pillow shapely mapbox_earcut
"""
import io
import os
import sys
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import construire_ville as cv  # noqa: E402
import etendue  # noqa: E402

SERVICE = "https://data.geopf.fr/wms-r/wms"
HAUTEURS = "IGNF_LIDAR-HD_MNH_ELEVATION.ELEVATIONGRIDCOVERAGE.WGS84G"
PHOTO = "ORTHOIMAGERY.ORTHOPHOTOS"
# La zone et la maille des tableaux, celles que lit outils/ign/releve.py.
(X0, Z0, X1, Z1), PAS = etendue.ICI["tableaux"], 0.5
DALLE = 1000                                             # points de côté d'une image demandée


def demander(couche, x0, z0, large, haut, format_, essais=5):
    """Une image du serveur : `large` × `haut` points à partir du coin nord-ouest (x0, z0)."""
    ouest, est = x0 / cv.MX + cv.LON0, (x0 + large * PAS) / cv.MX + cv.LON0
    nord, sud = cv.LAT0 - z0 / cv.MZ, cv.LAT0 - (z0 + haut * PAS) / cv.MZ
    url = SERVICE + "?" + urllib.parse.urlencode({
        "SERVICE": "WMS", "VERSION": "1.3.0", "REQUEST": "GetMap", "LAYERS": couche, "STYLES": "", "CRS": "EPSG:4326",
        "BBOX": f"{sud:.8f},{ouest:.8f},{nord:.8f},{est:.8f}", "WIDTH": large, "HEIGHT": haut, "FORMAT": format_})
    for k in range(essais):
        try:
            with urllib.request.urlopen(url, timeout=90) as r:
                return r.read()
        except OSError:
            if k == essais - 1:
                raise
            time.sleep(2 + 2 * k)


def tableau(chemin, forme, sorte):
    """Le tableau sur disque : celui qui existe déjà s'il a la bonne taille, sinon un neuf."""
    if os.path.exists(chemin):
        vieux = np.load(chemin, mmap_mode="r+")
        if vieux.shape == forme:
            return vieux
    return np.lib.format.open_memmap(chemin, "w+", sorte, forme)


def telecharger(dossier, zone=None):
    large, haut = round((X1 - X0) / PAS), round((Z1 - Z0) / PAS)
    hauteurs = tableau(os.path.join(dossier, "mnh.npy"), (haut, large), np.int16)
    photo = tableau(os.path.join(dossier, "ortho.npy"), (haut, large, 3), np.uint8)

    def utile(i, j):
        x0, z0 = X0 + i * PAS, Z0 + j * PAS
        x1, z1 = x0 + DALLE * PAS, z0 + DALLE * PAS
        if zone:
            return x1 > zone[0] and x0 < zone[2] and z1 > zone[1] and z0 < zone[3]
        return etendue.ZONE != "sud" or z1 > 780 or (x1 > -860 and x0 < 860)      # au nord, la carte n'a que la largeur du centre

    dalles = [(i, j, s) for j in range(0, haut, DALLE) for i in range(0, large, DALLE) if utile(i, j) for s in (0, 1)]

    def une(dalle):
        i, j, en_couleurs = dalle
        l, h = min(DALLE, large - i), min(DALLE, haut - j)
        x, z = X0 + i * PAS, Z0 + j * PAS
        if en_couleurs:
            image = Image.open(io.BytesIO(demander(PHOTO, x, z, l, h, "image/jpeg")))
            photo[j:j + h, i:i + l] = np.asarray(image.convert("RGB"))
            return
        brut = demander(HAUTEURS, x, z, l, h, "image/x-bil;bits=32")
        if len(brut) != l * h * 4:
            raise ValueError("réponse inattendue du serveur : %r" % brut[:200])
        metres = np.nan_to_num(np.frombuffer(brut, "<f4").reshape(h, l), nan=0.0)
        hauteurs[j:j + h, i:i + l] = (np.clip(metres, -5, 300) * 100).astype(np.int16)

    debut = time.time()
    with ThreadPoolExecutor(6) as fils:
        for n, _ in enumerate(fils.map(une, dalles), 1):
            if n % 40 == 0 or n == len(dalles):
                print(n, "images sur", len(dalles), "en %.0f s" % (time.time() - debut), flush=True)
    hauteurs.flush()
    photo.flush()


if __name__ == "__main__":
    ou = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not ou:
        sys.exit(__doc__)
    os.makedirs(ou[0], exist_ok=True)
    zones = [a.split("=", 1)[1] for a in sys.argv[1:] if a.startswith("--zone=")]
    telecharger(ou[0], [float(v) for v in zones[0].split(",")] if zones else None)
