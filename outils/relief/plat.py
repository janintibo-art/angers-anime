"""Lit et écrit les données de la ville telles que les autres outils les fabriquent, à plat (sol à 0).

Le centre est un JSON (angers_centre.json), le sud et l'ouest des fichiers de carrés compressés (sud.bin, ouest.bin). Les outils
de relief partent de ces deux fichiers et n'y changent jamais rien : ils en écrivent d'autres.
"""
import json
import struct

import zstandard
from shapely.geometry import Polygon, box
from shapely.ops import linemerge, unary_union

# Le centre et les quartiers du sud, dans le repère du jeu (x vers l'est, z vers le sud, en mètres).
CENTRE = box(-790.11, -610.22, 790.11, 850.0)
COTE = 320.0

# Teintes des sols, qui disent à quoi ils servent.
CHAUSSEE = {0x707688}
PIETON = {0xD9CDB8}
PAVE = {0xCBC6BC, 0xE4D9C6}
RAIL_TRAM = {0x8A8F9C, 0x4E5464}
BALLAST = {0xBDB1A2, 0x7E7A80}
TABLIER = 0xD8CCB4


def polygone(anneaux):
    p = Polygon(list(zip(anneaux[0][0::2], anneaux[0][1::2])), [list(zip(a[0::2], a[1::2])) for a in anneaux[1:]])
    return p if p.is_valid else p.buffer(0)


def morceaux(g):
    if g.is_empty:
        return []
    if g.geom_type == "Polygon":
        return [g]
    return [p for p in getattr(g, "geoms", []) for p in morceaux(p)]


def traits(g):
    """Les lignes d'une géométrie, bout à bout quand elles se suivent."""
    if g.is_empty:
        return []
    if g.geom_type == "MultiLineString":
        g = linemerge(g)
    if g.geom_type == "LineString":
        return [g]
    return [l for p in getattr(g, "geoms", []) for l in traits(p)] if g.geom_type != "LinearRing" else []


def lire_centre(chemin):
    with open(chemin, encoding="utf-8") as f:
        return json.load(f)


class Sud:
    """sud.bin ou ouest.bin : une table, puis un paquet compressé par carré.

    « sud.bin,ouest.bin » lit les deux comme un seul : pour un carré connu de l'un et de l'autre, le dernier l'emporte,
    comme dans le jeu (scripts/secteurs.gd).
    """

    def __init__(self, chemins):
        self.fichiers, self.table = [], None
        for chemin in chemins.split(","):
            with open(chemin, "rb") as f:
                octets = f.read()
            n = struct.unpack("<I", octets[:4])[0]
            table = json.loads(octets[4:4 + n])
            if self.table is None:
                self.table = {k: dict(v) if isinstance(v, dict) else v for k, v in table.items()}
            for rubrique, places in table.items():
                if isinstance(places, dict):
                    self.table.setdefault(rubrique, {}).update({cle: [*place[:3], len(self.fichiers)] for cle, place in places.items()})
            self.fichiers.append((octets, 4 + n))
        self.presse = zstandard.ZstdDecompressor()

    def lire(self, rubrique, cle):
        a, n, brut, k = self.table[rubrique][cle]
        octets, corps = self.fichiers[k]
        return json.loads(self.presse.decompress(octets[corps + a:corps + a + n], max_output_size=brut))

    def zone(self):
        """La région bâtie : tous les carrés, et le centre."""
        carres = [self.coin(cle) for cle in self.table["carres"]]
        return unary_union([CENTRE] + [box(x, z, x + COTE, z + COTE) for x, z in carres])

    def coin(self, cle):
        i, j = (int(v) for v in cle.split("_"))
        return self.table["x0"] + i * COTE, self.table["z0"] + j * COTE
