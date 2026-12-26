"""Télécharge les données Overture Maps (issues d'OpenStreetMap, licence ODbL)
dans un dossier de fichiers JSON bruts.

Utilisation : python3 outils/telecharger_overture.py dossier_sortie [centre|sud|ouest] [couches...]
« centre » : le centre-ville et la gare. « sud » : de la gare jusqu'à Mûrs-Érigné. « ouest » : la Baumette et le lac de Maine.
Une couche par processus va bien plus vite (voir COUCHES).
Dépendances : pip install pyarrow shapely
"""
import json
import os
import sys
import time

import pyarrow.compute as pc
import pyarrow.dataset as ds
import pyarrow.fs as pfs
from shapely import wkb

VERSION = "2026-12-16.0"
# Ouest, est, sud, nord, en degrés.
ZONES = {
    "centre": (-0.5700, -0.5420, 47.4600, 47.4780),
    "sud": (-0.5850, -0.5080, 47.3880, 47.4680),
    "ouest": (-0.6225, -0.5630, 47.4100, 47.4955),
}

COUCHES = {
    "buildings": ("buildings", "building"),
    "parts": ("buildings", "building_part"),
    "segments": ("transportation", "segment"),
    "water": ("base", "water"),
    "land_use": ("base", "land_use"),
    "land": ("base", "land"),
    "infra": ("base", "infrastructure"),
}


def nettoyer(v):
    if isinstance(v, bytes):
        return None
    if isinstance(v, dict):
        return {k: nettoyer(x) for k, x in v.items()}
    if isinstance(v, list):
        return [nettoyer(x) for x in v]
    return v


def main():
    sortie = sys.argv[1] if len(sys.argv) > 1 else "brut"
    demandes = sys.argv[2:]
    zone = next((d for d in demandes if d in ZONES), "centre")
    voulues = [d for d in demandes if d in COUCHES] or list(COUCHES)
    ouest, est, sud, nord = ZONES[zone]
    os.makedirs(sortie, exist_ok=True)
    s3 = pfs.S3FileSystem(anonymous=True, region="us-west-2")
    racine = f"overturemaps-us-west-2/release/{VERSION}"
    filtre = (
        (pc.field("bbox", "xmin") < est)
        & (pc.field("bbox", "xmax") > ouest)
        & (pc.field("bbox", "ymin") < nord)
        & (pc.field("bbox", "ymax") > sud)
    )
    for nom in voulues:
        theme, type_ = COUCHES[nom]
        debut = time.time()
        jeu = ds.dataset(f"{racine}/theme={theme}/type={type_}/", filesystem=s3, format="parquet")
        lignes = []
        for ligne in jeu.to_table(filter=filtre).to_pylist():
            geometrie = wkb.loads(ligne.pop("geometry"))
            ligne = nettoyer(ligne)
            ligne["wkt"] = geometrie.wkt
            lignes.append(ligne)
        with open(os.path.join(sortie, f"{nom}.json"), "w") as f:
            json.dump(lignes, f)
        print(nom, len(lignes), round(time.time() - debut), "s", flush=True)


if __name__ == "__main__":
    main()
