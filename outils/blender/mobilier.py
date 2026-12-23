"""Fabrique le mobilier urbain modelé avec Blender et l'exporte en glTF.

Utilisation :  python3 outils/blender/mobilier.py modeles [type…]
(ou, avec Blender installé :  blender -b -P outils/blender/mobilier.py -- modeles)

Les cotes sont écrites dans le repère du jeu (X le long de l'objet, Y vers le haut,
Z vers la rue) et converties ici vers celui de Blender. Chaque fichier s'appelle
mobilier_<type>.glb, avec les mêmes types que scripts/mobilier.gd.
"""
import math
import os
import sys

import bpy
import bmesh
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from personnages import Modele, lin  # noqa: E402
from decor import bloc, exporter, peindre  # noqa: E402

VERT, VERT_FONCE, FER, BOIS = 0x2F4A3F, 0x23443A, 0x2E2F38, 0xB07A4E
OR, GRIS, PIERRE, BRONZE = 0xD9B45A, 0x8B909C, 0xE3DACA, 0x6E8466


def g(p):
    """Point du repère du jeu (x, haut, z) vers Blender (x, -z, haut)."""
    return (p[0], -p[2], p[1])


def B(m, centre, taille, couleur, arrondi=0.0, angle=0.0):
    def tourner(co):
        if angle:
            x, y = co.x, co.y
            co.x = x * math.cos(angle) - y * math.sin(angle)
            co.y = x * math.sin(angle) + y * math.cos(angle)
    return bloc(m, g(centre), (taille[0], taille[2], taille[1]), couleur, arrondi, tourner)


def T(m, a, b, r1, r2, couleur, segs=8):
    m.tube(g(a), g(b), r1, r2, couleur, "racine", segs)


def S(m, centre, rayons, couleur, segs=8, anneaux=6, garder=None):
    m.boule(g(centre), (rayons[0], rayons[2], rayons[1]), couleur, "racine", segs, anneaux, garder)


def fil(m, points, rayon, couleur, segs=6):
    """Tube coudé passant par plusieurs points, avec une rotule à chaque coude."""
    for k in range(len(points) - 1):
        T(m, points[k], points[k + 1], rayon, rayon, couleur, segs)
        if k > 0:
            S(m, points[k], (rayon, rayon, rayon), couleur, segs, 4)


def lampadaire():
    m = Modele()
    # Socle en fonte, fût, bague dorée, crosse et lanterne (la lanterne reste à x = 0,7 pour les halos).
    T(m, (0, 0, 0), (0, 0.22, 0), 0.20, 0.17, VERT, 10)
    T(m, (0, 0.22, 0), (0, 0.75, 0), 0.13, 0.10, VERT, 10)
    S(m, (0, 0.78, 0), (0.13, 0.05, 0.13), OR, 10, 4)
    T(m, (0, 0.78, 0), (0, 3.55, 0), 0.085, 0.06, VERT, 8)
    S(m, (0, 3.55, 0), (0.09, 0.07, 0.09), OR, 8, 4)
    fil(m, [(0, 3.55, 0), (0.05, 3.95, 0), (0.30, 4.18, 0), (0.58, 4.14, 0), (0.70, 3.98, 0)], 0.035, VERT)
    fil(m, [(0, 3.2, 0), (0.22, 3.5, 0), (0.30, 3.9, 0)], 0.022, VERT)
    T(m, (0.70, 3.98, 0), (0.70, 3.88, 0), 0.05, 0.22, VERT_FONCE, 6)
    T(m, (0.70, 3.86, 0), (0.70, 3.46, 0), 0.19, 0.12, 0xFFF1BE, 6)
    T(m, (0.70, 3.46, 0), (0.70, 3.40, 0), 0.13, 0.05, VERT_FONCE, 6)
    S(m, (0.70, 4.02, 0), (0.04, 0.06, 0.04), OR, 6, 4)
    for k in range(6):
        a = k * math.pi / 3
        T(m, (0.70 + 0.195 * math.cos(a), 3.86, 0.195 * math.sin(a)), (0.70 + 0.125 * math.cos(a), 3.46, 0.125 * math.sin(a)), 0.012, 0.012, VERT_FONCE, 4)
    return m


def banc():
    m = Modele()
    # Lattes de bois, piétement et accoudoirs en fonte.
    for k in range(4):
        B(m, (0, 0.46, -0.06 + k * 0.13), (1.70, 0.035, 0.105), BOIS, 0.012)
    for k in range(3):
        B(m, (0, 0.62 + k * 0.13, -0.24 - k * 0.035), (1.70, 0.105, 0.035), BOIS, 0.012)
    for x in (-0.72, 0.72):
        fil(m, [(x, 0, 0.26), (x, 0.44, 0.24), (x, 0.44, -0.20), (x, 0.95, -0.34)], 0.03, FER)
        fil(m, [(x, 0, -0.30), (x, 0.44, -0.20)], 0.03, FER)
        fil(m, [(x, 0.44, 0.24), (x, 0.66, 0.22), (x, 0.68, -0.22)], 0.025, FER)
        B(m, (x, 0.02, 0.26), (0.10, 0.04, 0.10), FER)
        B(m, (x, 0.02, -0.30), (0.10, 0.04, 0.10), FER)
    return m


def poubelle():
    m = Modele()
    T(m, (0, 0, 0), (0, 0.08, 0), 0.20, 0.22, VERT_FONCE, 12)
    T(m, (0, 0.08, 0), (0, 0.80, 0), 0.22, 0.25, VERT, 12)
    for k in range(12):
        a = k * math.pi / 6
        T(m, (0.225 * math.cos(a), 0.12, 0.225 * math.sin(a)), (0.253 * math.cos(a), 0.78, 0.253 * math.sin(a)), 0.012, 0.012, VERT_FONCE, 4)
    T(m, (0, 0.80, 0), (0, 0.86, 0), 0.27, 0.27, VERT_FONCE, 12)
    T(m, (0, 0.86, 0), (0, 0.90, 0), 0.20, 0.20, 0x15201C, 12)
    for x in (-0.2, 0.2):
        T(m, (x, 0.86, 0), (x, 1.12, 0), 0.02, 0.02, VERT_FONCE, 5)
    S(m, (0, 1.12, 0), (0.30, 0.08, 0.30), VERT, 12, 5, garder=lambda co: co.z > 1.115)
    S(m, (0, 1.20, 0), (0.04, 0.03, 0.04), OR, 6, 4)
    return m


def arceau():
    m = Modele()
    fil(m, [(-0.35, 0, 0), (-0.35, 0.68, 0), (-0.25, 0.80, 0), (0.25, 0.80, 0), (0.35, 0.68, 0), (0.35, 0, 0)], 0.028, GRIS)
    T(m, (-0.35, 0.42, 0), (0.35, 0.42, 0), 0.016, 0.016, GRIS, 5)
    for x in (-0.35, 0.35):
        T(m, (x, 0, 0), (x, 0.02, 0), 0.06, 0.06, GRIS, 8)
    return m


def borne_incendie():
    m = Modele()
    rouge, rouge_fonce = 0xD8342E, 0xB52A25
    T(m, (0, 0, 0), (0, 0.08, 0), 0.19, 0.17, rouge_fonce, 10)
    T(m, (0, 0.08, 0), (0, 0.60, 0), 0.13, 0.13, rouge, 10)
    T(m, (0, 0.60, 0), (0, 0.66, 0), 0.165, 0.165, rouge_fonce, 10)
    S(m, (0, 0.66, 0), (0.14, 0.14, 0.14), rouge, 10, 6, garder=lambda co: co.z > 0.655)
    S(m, (0, 0.82, 0), (0.035, 0.03, 0.035), 0xC9CED6, 6, 4)
    for sx in (1, -1):
        T(m, (0, 0.44, 0), (sx * 0.21, 0.44, 0), 0.055, 0.055, rouge_fonce, 8)
        T(m, (sx * 0.21, 0.44, 0), (sx * 0.24, 0.44, 0), 0.04, 0.04, 0xC9CED6, 6)
    T(m, (0, 0.34, 0), (0, 0.34, 0.20), 0.07, 0.07, rouge_fonce, 8)
    return m


def potelet():
    m = Modele()
    brun = 0x4A3A35
    T(m, (0, 0, 0), (0, 0.06, 0), 0.085, 0.07, brun, 8)
    T(m, (0, 0.06, 0), (0, 0.84, 0), 0.055, 0.05, brun, 8)
    S(m, (0, 0.72, 0), (0.065, 0.025, 0.065), OR, 8, 4)
    S(m, (0, 0.86, 0), (0.06, 0.03, 0.06), brun, 8, 4)
    S(m, (0, 0.93, 0), (0.07, 0.07, 0.07), brun, 8, 6)
    return m


def feu():
    m = Modele()
    mat, noir = 0x3A3D46, 0x2A2C33
    T(m, (0, 0, 0), (0, 0.9, 0), 0.085, 0.075, mat, 8)
    T(m, (0, 0.9, 0), (0, 3.25, 0), 0.06, 0.055, mat, 8)
    B(m, (0, 0.5, 0), (0.2, 0.06, 0.2), 0xF4F1E8)
    B(m, (0, 2.82, 0.12), (0.34, 0.96, 0.22), noir, 0.04)
    B(m, (0, 2.82, 0.005), (0.44, 1.06, 0.03), noir)
    for y, couleur in ((3.12, 0xE2423C), (2.82, 0xF2B436), (2.52, 0x4CC46A)):
        T(m, (0, y, 0.22), (0, y, 0.245), 0.095, 0.095, couleur, 10)
        S(m, (0, y + 0.03, 0.25), (0.12, 0.11, 0.10), noir, 8, 4, garder=lambda co, yy=y: co.z > yy + 0.06 and co.y < -0.235)
    # Signal piéton plus bas.
    B(m, (0, 1.95, 0.10), (0.24, 0.46, 0.16), noir, 0.03)
    T(m, (0, 2.06, 0.18), (0, 2.06, 0.19), 0.07, 0.07, 0xE2423C, 8)
    T(m, (0, 1.84, 0.18), (0, 1.84, 0.19), 0.07, 0.07, 0x4CC46A, 8)
    return m


def abribus():
    m = Modele()
    cadre, verre = 0x3C4F6B, 0xBFDDF0
    # Toit bombé, poteaux, vitres arrière et latérale, banc, plan du réseau, panneau d'arrêt.
    B(m, (0, 2.52, 0.02), (3.5, 0.10, 1.7), cadre, 0.04)
    B(m, (0, 2.60, 0.02), (3.2, 0.07, 1.4), 0x556B8C, 0.03)
    for x in (-1.65, 0, 1.65):
        T(m, (x, 0, -0.72), (x, 2.5, -0.72), 0.045, 0.045, cadre, 6)
    for x in (-1.65, 1.65):
        T(m, (x, 0, 0.70), (x, 2.5, 0.70), 0.045, 0.045, cadre, 6)
    B(m, (-0.825, 1.35, -0.72), (1.55, 2.0, 0.03), verre)
    B(m, (0.825, 1.35, -0.72), (1.55, 2.0, 0.03), verre)
    B(m, (-1.65, 1.35, 0.0), (0.03, 2.0, 1.34), verre)
    for y in (0.32, 2.38):
        B(m, (0, y, -0.72), (3.3, 0.06, 0.05), cadre)
    B(m, (-0.2, 0.47, -0.48), (2.3, 0.05, 0.34), BOIS, 0.015)
    for x in (-1.1, 0.7):
        T(m, (x, 0, -0.48), (x, 0.45, -0.48), 0.03, 0.03, cadre, 5)
    B(m, (1.65, 1.35, 0.0), (0.08, 1.9, 1.2), cadre)
    B(m, (1.70, 1.40, 0.0), (0.02, 1.6, 1.0), 0xF2C14E)
    B(m, (1.705, 1.75, 0.0), (0.02, 0.5, 0.8), 0xF4F1E8)
    B(m, (0.9, 1.5, -0.69), (0.9, 0.7, 0.02), 0xF4F1E8)
    for k in range(4):
        B(m, (0.9, 1.72 - k * 0.14, -0.675), (0.7, 0.03, 0.01), [0x3FA7A0, 0xE0567A, 0xF2C14E, 0x5B8FE4][k])
    T(m, (-1.9, 0, 0.6), (-1.9, 2.9, 0.6), 0.04, 0.04, cadre, 6)
    B(m, (-1.9, 2.75, 0.6), (0.5, 0.5, 0.05), 0x3FA7A0, 0.02)
    B(m, (-1.9, 2.75, 0.63), (0.3, 0.3, 0.02), 0xF4F1E8)
    return m


def poteau_tram():
    m = Modele()
    acier = 0x9AA0AB
    T(m, (0, 0, 0), (0, 0.5, 0), 0.20, 0.16, 0x6E7480, 8)
    T(m, (0, 0.5, 0), (0, 7.2, 0), 0.13, 0.09, acier, 8)
    S(m, (0, 7.2, 0), (0.10, 0.08, 0.10), acier, 8, 4)
    T(m, (0, 6.6, 0), (2.8, 6.6, 0), 0.04, 0.035, acier, 6)
    T(m, (0, 7.1, 0), (2.0, 6.6, 0), 0.02, 0.02, acier, 4)
    for x in (1.5, 2.7):
        T(m, (x, 6.6, 0), (x, 6.3, 0), 0.03, 0.03, 0x6B4F3A, 6)
        S(m, (x, 6.45, 0), (0.06, 0.03, 0.06), 0x6B4F3A, 6, 4)
    return m


def statue():
    m = Modele()
    # Socle à gradins et personnage de bronze stylisé, un bras levé.
    B(m, (0, 0.12, 0), (1.9, 0.24, 1.9), PIERRE, 0.03)
    B(m, (0, 0.36, 0), (1.6, 0.24, 1.6), PIERRE, 0.03)
    B(m, (0, 1.05, 0), (1.25, 1.15, 1.25), PIERRE, 0.05)
    B(m, (0, 1.05, 0.63), (0.8, 0.5, 0.03), 0xC9BFA8)
    B(m, (0, 1.68, 0), (1.5, 0.14, 1.5), PIERRE, 0.04)
    for sx in (1, -1):
        T(m, (sx * 0.14, 1.75, 0), (sx * 0.13, 2.55, 0), 0.11, 0.10, BRONZE, 7)
        S(m, (sx * 0.14, 1.79, 0.06), (0.11, 0.06, 0.18), BRONZE, 7, 4)
    T(m, (0, 2.5, 0), (0, 3.15, 0), 0.25, 0.30, BRONZE, 8)
    T(m, (0, 2.3, 0), (0, 2.75, 0), 0.34, 0.24, BRONZE, 8)
    S(m, (0, 3.18, 0), (0.33, 0.14, 0.22), BRONZE, 8, 5)
    S(m, (0, 3.50, 0), (0.17, 0.20, 0.18), BRONZE, 8, 6)
    fil(m, [(0.30, 3.15, 0), (0.52, 3.30, 0.12), (0.62, 3.75, 0.20)], 0.075, BRONZE, 6)
    fil(m, [(-0.30, 3.15, 0), (-0.40, 2.75, 0.05), (-0.34, 2.40, 0.18)], 0.075, BRONZE, 6)
    T(m, (0.62, 3.75, 0.20), (0.62, 4.15, 0.20), 0.025, 0.025, BRONZE, 5)
    return m


def fontaine():
    m = Modele()
    # Borne-fontaine en fonte verte, vasque et dôme.
    T(m, (0, 0, 0), (0, 0.12, 0), 0.34, 0.30, VERT_FONCE, 10)
    T(m, (0, 0.12, 0), (0, 0.85, 0), 0.17, 0.15, VERT, 10)
    T(m, (0, 0.50, 0), (0, 0.58, 0), 0.38, 0.42, VERT, 12)
    T(m, (0, 0.58, 0), (0, 0.585, 0), 0.38, 0.38, 0x9FD4E8, 12)
    S(m, (0, 0.85, 0), (0.20, 0.06, 0.20), OR, 10, 4)
    T(m, (0, 0.88, 0), (0, 1.15, 0), 0.13, 0.10, VERT, 10)
    S(m, (0, 1.17, 0), (0.17, 0.14, 0.17), VERT, 10, 6)
    S(m, (0, 1.34, 0), (0.05, 0.07, 0.05), OR, 6, 4)
    fil(m, [(0, 0.98, 0.10), (0, 1.0, 0.26), (0, 0.90, 0.30)], 0.02, OR, 5)
    return m


def boite_lettres():
    m = Modele()
    jaune = 0xF2C930
    T(m, (0, 0, 0), (0, 0.85, 0), 0.055, 0.055, 0x5B5E66, 8)
    B(m, (0, 0.03, 0), (0.3, 0.06, 0.3), 0x5B5E66)
    B(m, (0, 1.15, 0), (0.52, 0.62, 0.36), jaune, 0.05)
    B(m, (0, 1.49, 0), (0.56, 0.06, 0.40), 0xD9A91C, 0.02)
    for x in (-0.12, 0.12):
        B(m, (x, 1.30, 0.185), (0.18, 0.035, 0.02), 0x2A2C33)
    B(m, (0, 1.08, 0.185), (0.36, 0.22, 0.01), 0xF4F1E8)
    B(m, (0, 0.92, 0.185), (0.12, 0.08, 0.015), 0x2F4A78)
    return m


NAPPE, CHAISE, TOILE = 0xF4F1EA, 0x3A6B8C, 0xD94F4F          # scripts/mobilier.gd change les deux dernières


def chaise(m, x, sens):
    """Une chaise de bistrot : `sens` dit de quel côté est son dossier."""
    B(m, (x, 0.45, 0), (0.38, 0.04, 0.38), CHAISE, 0.015)
    B(m, (x + sens * 0.19, 0.74, 0), (0.035, 0.34, 0.36), CHAISE, 0.015)
    for dx in (-0.16, 0.16):
        for dz in (-0.16, 0.16):
            haut = 0.90 if dx * sens > 0 else 0.45
            T(m, (x + dx, 0, dz), (x + dx, haut, dz), 0.016, 0.016, FER, 4)


def gueridon():
    """Une petite table ronde et deux chaises, à poser contre la façade d'un café quand le trottoir est étroit."""
    m = Modele()
    T(m, (0, 0, 0), (0, 0.03, 0), 0.20, 0.18, FER, 8)
    T(m, (0, 0.03, 0), (0, 0.70, 0), 0.03, 0.03, FER, 6)
    T(m, (0, 0.70, 0), (0, 0.735, 0), 0.31, 0.31, CHAISE, 12)
    T(m, (0, 0.735, 0), (0, 0.745, 0), 0.27, 0.27, NAPPE, 12)
    T(m, (0.13, 0.745, 0.10), (0.13, 0.80, 0.10), 0.04, 0.045, 0xFFFFFF, 6)
    T(m, (-0.12, 0.745, -0.10), (-0.12, 0.87, -0.10), 0.035, 0.025, 0x3E7C74, 6)
    S(m, (-0.12, 0.93, -0.10), (0.06, 0.055, 0.06), TOILE, 6, 4)
    for sens in (-1.0, 1.0):
        chaise(m, sens * 0.56, sens)
    return m


def terrasse():
    m = Modele()
    toile, toile2 = TOILE, NAPPE
    for k in range(2):
        cx = -0.9 + k * 1.8
        T(m, (cx, 0, 0), (cx, 0.03, 0), 0.22, 0.20, FER, 8)
        T(m, (cx, 0.03, 0), (cx, 0.70, 0), 0.035, 0.035, FER, 6)
        T(m, (cx, 0.70, 0), (cx, 0.74, 0), 0.42, 0.42, NAPPE, 12)
        T(m, (cx + 0.12, 0.74, 0.08), (cx + 0.12, 0.84, 0.08), 0.035, 0.04, 0xE8B04A, 6)
        T(m, (cx - 0.14, 0.74, -0.06), (cx - 0.14, 0.80, -0.06), 0.045, 0.045, 0xFFFFFF, 6)
        for s in (-1.0, 1.0):
            chaise(m, cx + s * 0.66, s)
    # Parasol : mât, baleines et toile à pans alternés, visible aussi par-dessous.
    T(m, (0, 0, 0), (0, 0.05, 0), 0.26, 0.22, 0x8B909C, 8)
    T(m, (0, 0.05, 0), (0, 2.68, 0), 0.03, 0.03, 0xEDE6D8, 6)
    S(m, (0, 2.70, 0), (0.05, 0.05, 0.05), 0xEDE6D8, 6, 4)
    sommet = m.bm.verts.new(g((0, 2.62, 0)))
    bord = []
    for k in range(8):
        a = k * math.pi / 4
        bord.append(m.bm.verts.new(g((1.65 * math.cos(a), 2.12, 1.65 * math.sin(a)))))
        T(m, (0, 2.45, 0), (1.6 * math.cos(a), 2.10, 1.6 * math.sin(a)), 0.012, 0.012, 0xEDE6D8, 4)
    for k in range(8):
        a, b = bord[k], bord[(k + 1) % 8]
        couleur = lin(toile if k % 2 == 0 else toile2)
        dessous = Vector((0, 0, -0.012))
        s2, a2, b2 = (m.bm.verts.new(v.co + dessous) for v in (sommet, a, b))
        for face, ombre in ((m.bm.faces.new((sommet, b, a)), 1.0), (m.bm.faces.new((s2, a2, b2)), 0.8)):
            for l in face.loops:
                l[m.couleur] = (couleur[0] * ombre, couleur[1] * ombre, couleur[2] * ombre, 1.0)
        # Lambrequin qui pend au bord de la toile (une face vers l'extérieur, une vers l'intérieur).
        for sens in (1, -1):
            c4 = [m.bm.verts.new(v.co + Vector((0, 0, dz)) * 1.0 + v.co.normalized() * (0.004 * sens)) for v, dz in ((a, 0), (b, 0), (b, -0.16), (a, -0.16))]
            face = m.bm.faces.new(c4 if sens == 1 else c4[::-1])
            for l in face.loops:
                l[m.couleur] = couleur
    return m


MOBILIER = {
    "lampadaire": lampadaire, "banc": banc, "poubelle": poubelle, "arceau": arceau, "borne_incendie": borne_incendie,
    "potelet": potelet, "feu": feu, "abribus": abribus, "poteau_tram": poteau_tram, "statue": statue,
    "fontaine": fontaine, "boite_lettres": boite_lettres, "terrasse": terrasse, "gueridon": gueridon,
}

if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    dossier = args[0] if args else "modeles"
    for nom, fabrique in MOBILIER.items():
        if len(args) < 2 or nom in args[1:]:
            print(nom, exporter(fabrique(), f"mobilier_{nom}", dossier, souder=nom != "terrasse"), "triangles")
