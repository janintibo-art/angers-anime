"""Télécharge les données de l'IGN (BD TOPO, registre des cultures, cadastre et Base Adresse, Licence Ouverte 2.0) de la zone du jeu.

Utilisation : python3 outils/ign/telecharger_plan.py [--large] dossier_sortie [couches...]
`--large` : jusqu'à l'horizon, pour les silhouettes de la ville au loin (dans un autre dossier).
Une couche par fichier, en GeoJSON réduit : une liste d'objets, avec leur géométrie en WKT (degrés).
Dépendances : pip install shapely
"""
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor

from shapely.geometry import shape

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import etendue  # noqa: E402

SERVICE = "https://data.geopf.fr/wfs/ows"
# Ouest, est, sud, nord, en degrés : le morceau de carte demandé (ANGERS_ZONE, voir etendue.py), avec de la marge.
ZONE = etendue.ICI["ign"]
HORIZON = etendue.ICI["horizon"]
PAGE = 2000
COUCHES = {n: "BDTOPO_V3:" + n for n in (
    "batiment", "troncon_de_route", "troncon_de_voie_ferree", "surface_hydrographique", "troncon_hydrographique", "plan_d_eau",
    "zone_de_vegetation", "haie", "construction_surfacique", "construction_lineaire", "construction_ponctuelle", "pylone", "ligne_electrique",
    "reservoir", "terrain_de_sport", "cimetiere", "zone_d_activite_ou_d_interet", "zone_d_habitation", "lieu_dit_non_habite", "toponymie",
    "equipement_de_transport", "erp", "detail_orographique", "ligne_orographique", "detail_hydrographique", "poste_de_transformation",
    "voie_nommee", "commune")}
COUCHES["cultures"] = "RPG.LATEST:parcelles_graphiques"
COUCHES["parcelles"] = "CADASTRALPARCELS.PARCELLAIRE_EXPRESS:parcelle"      # les limites des jardins
COUCHES["adresses"] = "BAN-PLUS:adresse"                    # chaque numéro de rue, à sa place
COUCHES["adresses_bati"] = "BAN-PLUS:lien_adresse_bati"     # et le bâtiment qui le porte


def demander(params, essais=5):
    url = SERVICE + "?" + urllib.parse.urlencode({"SERVICE": "WFS", "VERSION": "2.0.0", "REQUEST": "GetFeature", **params})
    for k in range(essais):
        try:
            with urllib.request.urlopen(url, timeout=90) as r:
                return r.read()
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            if k == essais - 1:
                raise
            print("  nouvel essai :", e, flush=True)
            time.sleep(2 * (k + 1))


def couche(sortie, nom, zone):
    debut = time.time()
    o, e, s, n = zone
    base = {"TYPENAMES": COUCHES[nom], "SRSNAME": "EPSG:4326", "BBOX": f"{o},{s},{e},{n},EPSG:4326"}
    total = int(demander({**base, "RESULTTYPE": "hits"}).split(b'numberMatched="')[1].split(b'"')[0])
    premier = json.loads(demander({**base, "OUTPUTFORMAT": "application/json", "COUNT": 1}))["features"]
    cle = next(iter(premier[0]["properties"])) if premier else ""     # sans ordre imposé, les pages se recouvrent
    if nom == "adresses_bati":
        cle += ",id_bat"
    pages = range(0, total, PAGE)

    def page(k):
        brut = demander({**base, "OUTPUTFORMAT": "application/json", "COUNT": PAGE, "STARTINDEX": k, "SORTBY": cle})
        return json.loads(brut)["features"]

    objets = {}
    with ThreadPoolExecutor(4) as pool:
        for lot in pool.map(page, pages):
            for f in lot:
                p = {k: v for k, v in f["properties"].items() if v not in (None, "")}
                p["wkt"] = shape(f["geometry"]).wkt
                objets[f["id"]] = p
    with open(os.path.join(sortie, nom + ".json"), "w", encoding="utf-8") as f:
        json.dump(list(objets.values()), f, ensure_ascii=False)
    print(f"{nom:28s} {len(objets):6d} sur {total}, {time.time() - debut:.0f} s", flush=True)


def main():
    zone = HORIZON if "--large" in sys.argv else ZONE
    sortie, *noms = [a for a in sys.argv[1:] if a != "--large"]
    os.makedirs(sortie, exist_ok=True)
    for nom in noms or COUCHES:
        couche(sortie, nom, zone)


if __name__ == "__main__":
    main()
