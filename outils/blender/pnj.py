"""Fabrique les personnages de l'histoire qui ne sont pas des humains : Pixel le pigeon.

Utilisation :  python3 outils/blender/pnj.py modeles
(les humains de l'histoire, Gaspard et l'agent d'accueil, sont dans personnages.py)

Le bec regarde +Y dans Blender, donc -Z dans Godot. Couleurs de sommet, style anime.
"""
import math
import os
import sys

import bpy  # noqa: F401
from mathutils import Matrix

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from personnages import Modele  # noqa: E402
from decor import exporter  # noqa: E402


def pixel():
    """Pixel (P-49) : pigeon borgne, grande gueule. Gros corps rond, grand œil, bandeau de pirate."""
    m = Modele()
    gris, gris_fonce, blanc = 0x9AA4B8, 0x6E7890, 0xF4F4F8
    o = "racine"
    # Corps, poitrail, croupion et queue.
    m.boule((0, 0, 0.21), (0.125, 0.165, 0.125), gris, o, 14, 10)
    m.boule((0, 0.07, 0.20), (0.105, 0.10, 0.105), 0xB8C0D0, o, 12, 8)
    m.tube((0, -0.12, 0.20), (0, -0.30, 0.15), 0.07, 0.035, gris_fonce, o, 8, 0.45)
    # Ailes repliées, avec les deux barres sombres du pigeon biset.
    for sx in (1, -1):
        m.boule((sx * 0.105, -0.03, 0.22), (0.035, 0.15, 0.085), gris_fonce, o, 10, 8)
        m.boule((sx * 0.125, -0.07, 0.20), (0.02, 0.035, 0.07), 0x3A4054, o, 8, 6)
        m.boule((sx * 0.122, -0.14, 0.19), (0.02, 0.03, 0.055), 0x3A4054, o, 8, 6)
    # Cou aux reflets verts et violets, grosse tête ronde.
    m.tube((0, 0.07, 0.27), (0, 0.10, 0.36), 0.075, 0.065, 0x3E9A7A, o, 10)
    m.tube((0, 0.085, 0.31), (0, 0.10, 0.345), 0.074, 0.068, 0x8A5AB8, o, 10)
    m.boule((0, 0.11, 0.40), (0.085, 0.09, 0.085), gris, o, 14, 10)
    # Bec orange avec sa cire blanche.
    m.tube((0, 0.18, 0.39), (0, 0.27, 0.375), 0.03, 0.006, 0xF0A030, o, 8, 0.8)
    m.boule((0, 0.19, 0.405), (0.028, 0.022, 0.016), blanc, o, 8, 6)
    # Un grand œil anime (côté gauche du pigeon), un bandeau noir sur l'autre.
    m.boule((0.062, 0.15, 0.415), (0.03, 0.03, 0.04), blanc, o, 10, 8)
    m.boule((0.075, 0.165, 0.415), (0.02, 0.02, 0.03), 0xE8742A, o, 8, 6)
    m.boule((0.084, 0.174, 0.415), (0.012, 0.012, 0.02), 0x1E1A22, o, 8, 6)
    m.boule((0.088, 0.172, 0.428), (0.006, 0.006, 0.008), blanc, o, 6, 4)
    m.boule((-0.066, 0.155, 0.415), (0.022, 0.028, 0.034), 0x1E1A22, o, 8, 6)
    incline = Matrix.Rotation(math.radians(24), 4, "Y")
    m.boule((0, 0.11, 0.41), (0.089, 0.094, 0.012), 0x1E1A22, o, 14, 4, rot=incline)
    # Petite crête ébouriffée.
    for k in range(3):
        m.tube((0.02 * (k - 1), 0.10, 0.47), (0.035 * (k - 1), 0.07, 0.535 - 0.012 * abs(k - 1)), 0.016, 0.0, gris_fonce, o, 5)
    # Pattes orange.
    for sx in (1, -1):
        m.tube((sx * 0.05, 0.0, 0.10), (sx * 0.05, 0.01, 0.012), 0.012, 0.01, 0xF08A4B, o, 6)
        for a in (-0.5, 0.0, 0.5):
            m.tube((sx * 0.05, 0.01, 0.012), (sx * 0.05 + 0.05 * math.sin(a), 0.01 + 0.06 * math.cos(a), 0.008), 0.009, 0.004, 0xF08A4B, o, 5)
    return m


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    dossier = args[0] if args else "modeles"
    print("pixel", exporter(pixel(), "pixel", dossier), "triangles")
