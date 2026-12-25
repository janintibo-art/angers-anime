"""Les coins de ceux qui ont une place à eux : le port de la Fontenelle (pliants, cannes, glacière, seau, mât), la
tente bleue de Léandre, la baraque à frites de Momo, le kiosque de Mado, le cageot de Bruno, et ce que l'on pêche
(botte, chaise de jardin, ballon, poisson, silure, le slip de Pierre). Export glTF.

Utilisation :  python3 outils/blender/coins.py modeles [pliant] [canne] [baraque] …

Cotes dans le repère du jeu (X vers la droite, Y vers le haut, Z vers l'avant), comme quetes.py. Les places, les
collisions et les écriteaux sont dans scripts/coins.gd : qui bouge un meuble ici le bouge là-bas.
"""
import math
import os
import sys

import bpy  # noqa: F401
import bmesh
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from personnages import Modele  # noqa: E402
from decor import bloc, exporter  # noqa: E402
from mobilier import B, S, T, fil, g  # noqa: E402

BOIS, BOIS_CLAIR, BOIS_FONCE, LIEGE = 0xB67F52, 0xD9B98A, 0x7A5236, 0xC89A64
FER, ALU, NOIR, BLANC, CREME = 0x3A3C48, 0xB9BFCC, 0x24222E, 0xF4F1E8, 0xF1E8D4
ROUGE, ROUGE_FONCE, JAUNE, DORE = 0xD0423E, 0x9C2C30, 0xF2C94C, 0xE9B23C
BLEU, BLEU_FONCE, BLEU_CLAIR = 0x3E6FB8, 0x2B4E86, 0x8FB6E6
VERT, VERT_FONCE, VERT_CLAIR = 0x2F5A46, 0x234436, 0x7DB58A
TOILE, CAOUTCHOUC, PLASTIQUE = 0xE8E2CF, 0x4A5A34, 0xF2F2EE


def penche(m, avant, centre, axe, angle):
    """Tourne tout ce qui a été ajouté depuis `avant` (un ensemble de sommets) autour d'un axe du jeu."""
    neufs = [v for v in m.bm.verts if v not in avant]
    bmesh.ops.rotate(m.bm, verts=neufs, cent=Vector(g(centre)), matrix=Matrix.Rotation(angle, 3, Vector(g(axe))))


def incline(m, centre, taille, couleur, axe, angle, arrondi=0.0):
    """Une boîte tournée autour d'un axe du jeu passant par son centre."""
    avant = set(m.bm.verts)
    B(m, centre, taille, couleur, arrondi)
    penche(m, avant, centre, axe, angle)


def prisme(m, centre, taille, couleur, serre=0.02):
    """Un toit à deux pentes : une boîte dont le haut est pincé sur son faîte, qui court le long de Z."""
    def pince(co):
        if co.z > 0:
            co.x *= serre
    bloc(m, g(centre), (taille[0], taille[2], taille[1]), couleur, 0.0, pince)


def pliant():
    """Le pliant du pêcheur : deux croix de tubes, une toile rayée. On s'y assoit à 42 cm."""
    m = Modele()
    for z in (-0.16, 0.16):
        T(m, (-0.19, 0.0, z), (0.17, 0.41, z), 0.013, 0.013, ALU, 6)
        T(m, (0.19, 0.0, z), (-0.17, 0.41, z), 0.013, 0.013, ALU, 6)
    for x in (-0.17, 0.17):
        T(m, (x, 0.41, -0.17), (x, 0.41, 0.17), 0.014, 0.014, ALU, 6)
    for k in range(5):
        B(m, (-0.136 + k * 0.068, 0.405, 0.0), (0.068, 0.018, 0.33), BLEU if k % 2 == 0 else BLANC)
    return m


def canne():
    """Une canne posée sur sa pique, le talon dans l'herbe, le scion au-dessus de l'eau (vers -Z). Le fil et le
    bouchon sont tendus par le jeu, depuis le bout : (0, 1.57, -3.0)."""
    m = Modele()
    talon, fourche, bout = Vector((0, 0.03, 0.55)), Vector((0, 0.42, -0.35)), Vector((0, 1.57, -3.0))
    # La pique et sa fourche.
    T(m, (0, -0.12, -0.35), (0, 0.36, -0.35), 0.011, 0.011, FER, 6)
    for s in (-1, 1):
        T(m, (0, 0.36, -0.35), (s * 0.045, 0.45, -0.35), 0.009, 0.009, FER, 5)
    # La poignée de liège, le moulinet, puis le brin qui s'affine.
    d = (bout - talon).normalized()
    p1, p2, p3 = talon + d * 0.42, talon + d * 1.7, talon + d * 3.0
    T(m, tuple(talon), tuple(p1), 0.019, 0.017, LIEGE, 8)
    T(m, tuple(p1), tuple(p2), 0.012, 0.008, NOIR, 6)
    T(m, tuple(p2), tuple(p3), 0.008, 0.005, ROUGE_FONCE, 5)
    T(m, tuple(p3), tuple(bout), 0.005, 0.003, NOIR, 5)
    c = talon + d * 0.30 + Vector((0, -0.05, -0.02))
    T(m, (c.x - 0.03, c.y, c.z), (c.x + 0.03, c.y, c.z), 0.038, 0.038, ALU, 10)
    T(m, (c.x + 0.03, c.y, c.z), (c.x + 0.07, c.y - 0.04, c.z), 0.006, 0.006, FER, 4)
    S(m, (c.x + 0.075, c.y - 0.045, c.z), (0.013, 0.013, 0.013), NOIR, 6, 4)
    for k in (0.55, 0.78, 0.93):
        a = talon + (bout - talon) * k
        T(m, (a.x, a.y - 0.004, a.z), (a.x, a.y - 0.03, a.z), 0.004, 0.006, ALU, 4)
    return m


def bernadette():
    """La canne des dimanches de Franky, telle qu'on la tient : l'origine dans la poignée, le scion vers -Z, levé de
    trente-cinq degrés. Son bout : (0, 1.78, -2.54)."""
    m = Modele()
    d = Vector((0.0, math.sin(math.radians(35)), -math.cos(math.radians(35))))
    p = [d * k for k in (-0.26, 0.24, 1.45, 2.5, 3.1)]
    T(m, tuple(p[0]), tuple(p[1]), 0.021, 0.018, LIEGE, 8)
    S(m, tuple(p[0]), (0.026, 0.026, 0.026), BOIS_FONCE, 8, 5)
    T(m, tuple(p[1]), tuple(p[2]), 0.013, 0.009, 0xB02A30, 6)
    T(m, tuple(p[2]), tuple(p[3]), 0.009, 0.006, 0xB02A30, 5)
    T(m, tuple(p[3]), tuple(p[4]), 0.006, 0.003, NOIR, 5)
    for k in (0.24, 0.30, 1.45, 2.5):
        a, b = d * k, d * (k + 0.03)
        T(m, tuple(a), tuple(b), 0.015 if k < 1 else 0.011, 0.015 if k < 1 else 0.011, DORE, 6)
    c = d * 0.10 + Vector((0, -0.055, -0.03))
    T(m, (c.x - 0.03, c.y, c.z), (c.x + 0.03, c.y, c.z), 0.040, 0.040, ALU, 10)
    T(m, (c.x + 0.03, c.y, c.z), (c.x + 0.075, c.y - 0.045, c.z), 0.006, 0.006, FER, 4)
    S(m, (c.x + 0.08, c.y - 0.05, c.z), (0.014, 0.014, 0.014), ROUGE, 6, 4)
    for k in (0.8, 1.9, 2.8):
        a = d * k
        T(m, (a.x, a.y - 0.004, a.z), (a.x, a.y - 0.032, a.z - 0.01), 0.004, 0.007, ALU, 4)
    return m


def glaciere():
    """La glacière de Franky, sa radio dessus, et la boîte qu'il ne faut pas confondre."""
    m = Modele()
    B(m, (0, 0.17, 0), (0.56, 0.30, 0.36), BLEU, 0.03)
    B(m, (0, 0.345, 0), (0.58, 0.07, 0.38), PLASTIQUE, 0.02)
    fil(m, [(-0.24, 0.36, 0.0), (-0.24, 0.47, 0.0), (0.24, 0.47, 0.0), (0.24, 0.36, 0.0)], 0.011, FER, 5)
    for s in (-1, 1):
        B(m, (s * 0.20, 0.25, 0.185), (0.05, 0.07, 0.014), PLASTIQUE, 0.004)
    # La radio de secours, antenne tirée.
    B(m, (-0.12, 0.445, 0.02), (0.24, 0.13, 0.08), ROUGE, 0.012)
    B(m, (-0.17, 0.445, 0.062), (0.10, 0.09, 0.008), FER)
    S(m, (-0.05, 0.47, 0.062), (0.022, 0.022, 0.010), ALU, 8, 4)
    S(m, (-0.05, 0.42, 0.062), (0.014, 0.014, 0.008), JAUNE, 8, 4)
    T(m, (-0.02, 0.51, 0.0), (0.10, 0.86, -0.04), 0.004, 0.003, ALU, 4)
    # La boîte des asticots, avec ses trous.
    B(m, (0.17, 0.41, 0.03), (0.14, 0.05, 0.10), JAUNE, 0.012)
    return m


def seau():
    """Le seau de Pierre, son épuisette contre le bord, et le thermos des jours graves."""
    m = Modele()
    T(m, (0, 0.0, 0), (0, 0.26, 0), 0.105, 0.135, PLASTIQUE, 14)
    T(m, (0, 0.235, 0), (0, 0.262, 0), 0.139, 0.141, BLEU_CLAIR, 14)
    T(m, (0, 0.20, 0), (0, 0.215, 0), 0.128, 0.130, 0x6FA8D8, 14)        # l'eau du seau
    fil(m, [(-0.135, 0.25, 0), (-0.10, 0.36, 0.04), (0.10, 0.36, 0.04), (0.135, 0.25, 0)], 0.006, FER, 4)
    # L'épuisette, le manche dans l'herbe.
    T(m, (0.62, 0.02, 0.50), (0.12, 0.30, 0.10), 0.011, 0.011, BOIS, 6)
    cercle = [(0.12 + 0.15 * math.cos(a) * 0.78 - 0.10, 0.30 + 0.15 * math.sin(a) + 0.11, 0.10 - 0.08 - 0.15 * math.cos(a) * 0.62) for a in
              [k * math.tau / 10 for k in range(11)]]
    fil(m, cercle, 0.006, FER, 4)
    # Le thermos.
    T(m, (-0.30, 0.0, 0.12), (-0.30, 0.24, 0.12), 0.043, 0.043, VERT, 10)
    T(m, (-0.30, 0.24, 0.12), (-0.30, 0.30, 0.12), 0.040, 0.034, ALU, 10)
    T(m, (-0.30, 0.05, 0.12), (-0.30, 0.07, 0.12), 0.0445, 0.0445, CREME, 10)
    return m


def mat():
    """Le mât du port : une grande perche de bambou, plantée entre trois cailloux. Le drapeau vient plus tard."""
    m = Modele()
    for k in range(6):
        T(m, (0, k * 0.56 - 0.1, 0), (0, k * 0.56 + 0.46, 0), 0.026 - k * 0.002, 0.024 - k * 0.002, DORE, 7)
        T(m, (0, k * 0.56 + 0.44, 0), (0, k * 0.56 + 0.48, 0), 0.030 - k * 0.002, 0.030 - k * 0.002, 0xB98A2C, 7)
    for a, r in ((0.3, 0.11), (2.3, 0.13), (4.4, 0.10)):
        S(m, (0.13 * math.cos(a), 0.03, 0.13 * math.sin(a)), (r, r * 0.6, r * 0.85), 0xA8A49C, 7, 4)
    # La drisse et son taquet.
    T(m, (0.03, 0.9, 0), (0.03, 3.20, 0), 0.003, 0.003, BLANC, 3)
    B(m, (0.035, 0.95, 0), (0.03, 0.05, 0.03), BOIS_FONCE, 0.005)
    return m


def slip():
    """Le slip de rechange de Pierre : rouge à pois blancs, brodé par sa mère. Vu de face, large de 40 cm, pendu par
    la ceinture (l'origine est en haut, au milieu)."""
    m = Modele()
    B(m, (0, -0.025, 0), (0.40, 0.05, 0.022), BLANC, 0.006)
    for k, (large, y) in enumerate(((0.39, -0.085), (0.35, -0.135), (0.27, -0.185), (0.18, -0.235), (0.12, -0.275))):
        B(m, (0, y, 0), (large, 0.052 if k < 4 else 0.04, 0.018), ROUGE, 0.004)
    for s in (-1, 1):
        incline(m, (s * 0.132, -0.205, 0), (0.018, 0.225, 0.022), BLANC, (0, 0, 1), -s * 0.62)
    for x, y in ((-0.12, -0.085), (0.0, -0.085), (0.12, -0.085), (-0.06, -0.135), (0.06, -0.135), (0.0, -0.185), (-0.105, -0.135), (0.105, -0.135),
                 (0.0, -0.245)):
        for z in (-0.0095, 0.0095):
            S(m, (x, y, z), (0.019, 0.019, 0.004), BLANC, 8, 4)
    return m


def tente():
    """La tente bleue de Léandre : l'entrée vers +Z, le côté précieux à gauche, le côté qui prend l'eau à droite.
    Devant, son réchaud, sa casserole, et Platon sur une caisse."""
    m = Modele()
    prisme(m, (0, 0.575, 0), (1.56, 1.15, 2.20), BLEU)
    prisme(m, (0, 0.47, 1.105), (0.86, 0.94, 0.02), BLEU_FONCE)          # l'entrée, dans l'ombre
    incline(m, (-0.36, 0.52, 1.13), (0.10, 0.92, 0.03), BLEU_CLAIR, (0, 0, 1), 0.60)      # le pan relevé
    # Une rustine de l'autre couleur, côté droit.
    incline(m, (0.42, 0.56, -0.3), (0.26, 0.012, 0.30), 0xD9793F, (0, 0, 1), -0.975)
    T(m, (0, 1.14, -1.14), (0, 1.14, 1.14), 0.014, 0.014, ALU, 6)
    for z in (-1.1, 1.1):
        for s in (-1, 1):
            T(m, (s * 0.76, 0.02, z), (s * 1.18, 0.0, z + (0.42 if z > 0 else -0.42)), 0.004, 0.004, BLANC, 3)
            T(m, (s * 1.18, -0.05, z + (0.42 if z > 0 else -0.42)), (s * 1.20, 0.09, z + (0.44 if z > 0 else -0.44)), 0.008, 0.008, JAUNE, 4)
        T(m, (0, 1.14, z), (0, 0.0, z + (1.05 if z > 0 else -1.05)), 0.004, 0.004, BLANC, 3)
    # La caisse aux livres, avec Platon dessus.
    x, z = -1.25, 1.55
    B(m, (x, 0.16, z), (0.46, 0.32, 0.34), BOIS_CLAIR, 0.01, 0.3)
    for k in range(3):
        B(m, (x, 0.08 + k * 0.11, z), (0.475, 0.012, 0.35), BOIS, 0.0, 0.3)
    for k, c in enumerate((0x8C2A3A, 0x2F5A46, 0xE9B23C, 0x56668A)):
        B(m, (x - 0.02 + k * 0.012, 0.345 + k * 0.038, z), (0.20 - k * 0.012, 0.036, 0.27), c, 0.004, 0.3 + k * 0.22)
    # Le réchaud et la casserole.
    x, z = 0.95, 1.65
    T(m, (x, 0.0, z), (x, 0.10, z), 0.085, 0.085, BLEU_CLAIR, 10)
    for a in (0.5, 2.6, 4.7):
        T(m, (x + 0.07 * math.cos(a), 0.10, z + 0.07 * math.sin(a)), (x + 0.10 * math.cos(a), 0.15, z + 0.10 * math.sin(a)), 0.006, 0.006, FER, 4)
    T(m, (x, 0.15, z), (x, 0.26, z), 0.10, 0.105, ALU, 12)
    T(m, (x, 0.255, z), (x, 0.262, z), 0.098, 0.098, 0x8C5A3A, 12)       # le café
    T(m, (x + 0.10, 0.24, z), (x + 0.27, 0.25, z + 0.02), 0.009, 0.009, NOIR, 5)
    # Une tasse, et le fil à linge avec une chaussette.
    T(m, (x - 0.24, 0.0, z + 0.14), (x - 0.24, 0.085, z + 0.14), 0.036, 0.040, CREME, 8)
    T(m, (0.78, 0.0, -0.4), (0.78, 1.30, -0.4), 0.014, 0.012, BOIS, 5)
    T(m, (0.78, 1.26, -0.4), (0.02, 1.15, -1.12), 0.003, 0.003, BLANC, 3)
    B(m, (0.52, 1.13, -0.65), (0.07, 0.19, 0.012), 0xD9793F, 0.004, -0.75)
    B(m, (0.36, 1.12, -0.80), (0.07, 0.17, 0.012), CREME, 0.004, -0.75)
    return m


def cornet(m, x, y, z, k=1.0):
    """Un grand cornet de frites, pour le toit."""
    T(m, (x, y, z), (x, y + 0.62 * k, z), 0.10 * k, 0.26 * k, ROUGE, 10)
    T(m, (x, y + 0.30 * k, z), (x, y + 0.36 * k, z), 0.182 * k, 0.203 * k, BLANC, 10)
    for i in range(9):
        a = i * 2.4
        r = 0.15 * k * (0.35 + 0.65 * ((i * 37) % 10) / 10.0)
        h = (0.30 + 0.16 * ((i * 53) % 10) / 10.0) * k
        px, pz = x + r * math.cos(a), z + r * math.sin(a)
        T(m, (px, y + 0.56 * k, pz), (px + 0.05 * k * math.cos(a), y + 0.62 * k + h, pz + 0.05 * k * math.sin(a)), 0.030 * k, 0.026 * k, JAUNE, 4)


def baraque():
    """La baraque à frites de Momo : le comptoir vers +Z, Momo dedans. Large de 2,8 m, profonde de 1,8 m."""
    m = Modele()
    B(m, (0, 0.015, 0), (2.9, 0.07, 1.9), 0x8B909C, 0.02)
    # Trois murs pleins, et l'allège du comptoir.
    B(m, (0, 1.22, -0.86), (2.8, 2.2, 0.08), CREME)
    for s in (-1, 1):
        B(m, (s * 1.36, 1.22, 0), (0.08, 2.2, 1.8), CREME)
        B(m, (s * 1.36, 0.62, 0), (0.09, 1.0, 1.81), ROUGE)
    B(m, (0, 0.62, 0.86), (2.8, 1.0, 0.08), ROUGE)
    B(m, (0, 0.62, -0.86), (2.81, 1.0, 0.09), ROUGE)
    for k in range(7):
        B(m, (-1.2 + k * 0.4, 0.62, 0.905), (0.07, 0.94, 0.012), CREME)
    B(m, (0, 1.15, 0.98), (2.86, 0.06, 0.42), BOIS_CLAIR, 0.015)                  # la tablette
    for s in (-1, 1):
        incline(m, (s * 1.2, 0.98, 1.02), (0.04, 0.36, 0.04), FER, (1, 0, 0), 0.75)
    # Le toit, son bandeau, et l'auvent rayé.
    B(m, (0, 2.38, 0.0), (3.0, 0.12, 2.0), ROUGE_FONCE, 0.03)
    B(m, (0, 2.62, 0.90), (2.6, 0.46, 0.08), JAUNE, 0.03)
    B(m, (0, 2.62, 0.885), (2.7, 0.56, 0.06), ROUGE_FONCE, 0.03)
    avant = set(m.bm.verts)
    for k in range(9):
        B(m, (-1.28 + k * 0.32, 2.28, 1.38), (0.32, 0.03, 0.86), ROUGE if k % 2 == 0 else BLANC)
        B(m, (-1.28 + k * 0.32, 2.20, 1.80), (0.32, 0.16, 0.02), ROUGE if k % 2 == 0 else BLANC)
    penche(m, avant, (0, 2.30, 0.95), (1, 0, 0), 0.30)
    cornet(m, -1.05, 2.44, -0.35, 1.25)
    # Dedans : la friteuse, les barquettes, le sel, et l'ardoise des prix.
    B(m, (0.86, 0.95, 0.28), (0.74, 0.34, 0.62), ALU, 0.02)
    B(m, (0.86, 1.125, 0.28), (0.60, 0.02, 0.48), 0xD9A441)                   # l'huile
    T(m, (0.70, 1.13, 0.20), (0.56, 1.42, 0.06), 0.008, 0.008, FER, 4)
    for k in range(4):
        B(m, (-0.95 + k * 0.012, 1.19 + k * 0.022, 0.98 + k * 0.01), (0.20, 0.02, 0.13), BLANC, 0.004)
    T(m, (-0.55, 1.18, 1.0), (-0.55, 1.30, 1.0), 0.032, 0.028, BLANC, 8)
    T(m, (-0.55, 1.30, 1.0), (-0.55, 1.33, 1.0), 0.030, 0.022, ALU, 8)
    T(m, (-0.40, 1.18, 1.02), (-0.40, 1.33, 1.02), 0.030, 0.026, ROUGE, 8)
    T(m, (-0.40, 1.33, 1.02), (-0.40, 1.39, 1.02), 0.010, 0.006, ROUGE, 6)
    T(m, (-0.28, 1.18, 1.04), (-0.28, 1.33, 1.04), 0.030, 0.026, JAUNE, 8)
    T(m, (-0.28, 1.33, 1.04), (-0.28, 1.39, 1.04), 0.010, 0.006, JAUNE, 6)
    B(m, (0, 1.75, -0.81), (1.3, 0.8, 0.03), 0x2E3A36, 0.01)
    B(m, (0, 1.75, -0.812), (1.38, 0.88, 0.03), BOIS)
    # Dehors : une table haute et la poubelle.
    T(m, (2.2, 0.0, 1.5), (2.2, 1.05, 1.5), 0.03, 0.03, FER, 6)
    T(m, (2.2, 0.0, 1.5), (2.2, 0.03, 1.5), 0.24, 0.22, FER, 12)
    T(m, (2.2, 1.05, 1.5), (2.2, 1.09, 1.5), 0.36, 0.36, BOIS_CLAIR, 14)
    T(m, (-1.95, 0.0, 1.2), (-1.95, 0.72, 1.2), 0.20, 0.24, VERT, 10)
    T(m, (-1.95, 0.72, 1.2), (-1.95, 0.76, 1.2), 0.25, 0.25, VERT_FONCE, 10)
    return m


def kiosque():
    """Le kiosque à journaux de Mado : le guichet vers +Z, Mado dedans. Huit pans, un dôme, des journaux partout."""
    m = Modele()
    R = 1.12
    huitieme = math.pi / 8          # un tube à huit pans a un angle vers +X : on le tourne pour qu'un pan regarde +Z
    avant = set(m.bm.verts)
    T(m, (0, -0.03, 0), (0, 0.05, 0), R + 0.08, R + 0.08, 0x8B909C, 8)
    penche(m, avant, (0, 0, 0), (0, 1, 0), huitieme)
    for k in range(8):
        a = k * math.tau / 8
        devant = k in (0, 1, 7)
        avant = set(m.bm.verts)
        B(m, (0, 0.62, R * 0.924), (R * 0.80, 1.04, 0.07), VERT)
        B(m, (0, 0.62, R * 0.924 + 0.04), (R * 0.62, 0.80, 0.02), VERT_FONCE, 0.01)
        if not devant:
            B(m, (0, 1.66, R * 0.924), (R * 0.80, 1.06, 0.07), VERT)
            if k in (2, 3, 5, 6):
                # Les présentoirs : trois rangs de journaux et de revues.
                for r in range(3):
                    B(m, (0, 1.30 + r * 0.32, R * 0.924 + 0.06), (R * 0.70, 0.02, 0.08), VERT_FONCE)
                    for j in range(4):
                        c = (0xF4F1E8, 0xE9B23C, 0xD0423E, 0x8FB6E6, 0xEE92CC, 0x7DB58A, 0xF4F1E8, 0x8494B2)[(j * 3 + r * 5 + k) % 8]
                        B(m, (-0.29 + j * 0.193, 1.43 + r * 0.32, R * 0.924 + 0.075), (0.17, 0.24, 0.02), c, 0.004)
                        B(m, (-0.29 + j * 0.193, 1.51 + r * 0.32, R * 0.924 + 0.087), (0.13, 0.035, 0.004), NOIR)
        penche(m, avant, (0, 0, 0), (0, 1, 0), a)
    # Le guichet : une tablette, des piles de journaux, le bocal à monnaie.
    B(m, (0, 1.16, R * 0.92 + 0.02), (1.30, 0.05, 0.36), BOIS_CLAIR, 0.012)
    for x, n in ((-0.42, 5), (-0.14, 3)):
        for k in range(n):
            B(m, (x, 1.20 + k * 0.022, R * 0.92 + 0.06), (0.24, 0.02, 0.30), BLANC if k % 2 == 0 else 0xE6E1D2, 0.003)
        B(m, (x, 1.202 + n * 0.022, R * 0.92 + 0.12), (0.20, 0.004, 0.06), NOIR)
    T(m, (0.44, 1.185, R * 0.92 + 0.06), (0.44, 1.30, R * 0.92 + 0.06), 0.05, 0.05, BLEU_CLAIR, 8)
    T(m, (0.44, 1.30, R * 0.92 + 0.06), (0.44, 1.32, R * 0.92 + 0.06), 0.052, 0.052, DORE, 8)
    # La frise, le dôme et sa pointe.
    avant = set(m.bm.verts)
    T(m, (0, 2.19, 0), (0, 2.42, 0), R + 0.14, R + 0.14, VERT_FONCE, 8)
    T(m, (0, 2.42, 0), (0, 2.50, 0), R + 0.22, R + 0.10, VERT, 8)
    for k in range(8):
        a = k * math.tau / 8
        S(m, ((R + 0.16) * math.sin(a), 2.21, (R + 0.16) * math.cos(a)), (0.05, 0.05, 0.05), DORE, 6, 4)
    T(m, (0, 2.50, 0), (0, 2.86, 0), R + 0.02, R * 0.62, VERT, 8)
    T(m, (0, 2.86, 0), (0, 3.12, 0), R * 0.62, R * 0.18, VERT, 8)
    T(m, (0, 3.12, 0), (0, 3.22, 0), R * 0.18, 0.05, VERT_FONCE, 8)
    S(m, (0, 3.28, 0), (0.07, 0.07, 0.07), DORE, 8, 6)
    T(m, (0, 3.33, 0), (0, 3.52, 0), 0.02, 0.004, DORE, 5)
    penche(m, avant, (0, 0, 0), (0, 1, 0), huitieme)
    # Les montants du guichet, qui portent la frise.
    for s in (-1, 1):
        a = s * 1.5 * math.tau / 8
        T(m, (R * 1.0 * math.sin(a), 1.12, R * 1.0 * math.cos(a)), (R * 1.0 * math.sin(a), 2.20, R * 1.0 * math.cos(a)), 0.045, 0.045, VERT_FONCE, 6)
    # Le tourniquet de cartes postales, dehors.
    x, z = 1.75, 0.95
    T(m, (x, 0.0, z), (x, 1.62, z), 0.018, 0.018, FER, 5)
    T(m, (x, 0.0, z), (x, 0.03, z), 0.20, 0.18, FER, 10)
    for r in range(3):
        for k in range(4):
            a = k * math.tau / 4 + r * 0.4
            c = (0x8FB6E6, 0xF2C94C, 0xEE92CC, 0x7DB58A, 0xF4F1E8, 0xD0423E)[(k + r * 2) % 6]
            B(m, (x + 0.10 * math.sin(a), 0.86 + r * 0.26, z + 0.10 * math.cos(a)), (0.13, 0.19, 0.012), c, 0.003, -a)
    return m


def cageot():
    """Le cageot retourné de Bruno (on s'y assoit à 42 cm), et un second pour la tasse."""
    m = Modele()

    def caisse(x, z, haut, angle, couleur):
        avant = set(m.bm.verts)
        for s in (-1, 1):
            for t in (-1, 1):
                B(m, (s * 0.23, haut / 2, t * 0.16), (0.03, haut, 0.03), couleur)
        for y in (0.07, haut / 2, haut - 0.07):
            for t in (-1, 1):
                B(m, (0, y, t * 0.17), (0.50, 0.075, 0.016), couleur)
            for s in (-1, 1):
                B(m, (s * 0.245, y, 0), (0.016, 0.075, 0.34), couleur)
        for k in range(4):
            B(m, (-0.18 + k * 0.12, haut - 0.008, 0), (0.095, 0.016, 0.36), couleur)
        penche(m, avant, (0, 0, 0), (0, 1, 0), angle)
        for v in m.bm.verts:
            if v not in avant:
                v.co += Vector(g((x, 0, z)))
    caisse(0, 0, 0.42, 0.0, 0xC8553A)
    caisse(0.62, 0.10, 0.30, 0.35, 0x4F8A5A)
    T(m, (0.60, 0.30, 0.08), (0.60, 0.375, 0.08), 0.034, 0.040, BLANC, 8)
    T(m, (0.60, 0.368, 0.08), (0.60, 0.372, 0.08), 0.036, 0.036, 0x6A4630, 8)
    T(m, (0.60, 0.30, 0.08), (0.60, 0.305, 0.08), 0.065, 0.065, BLANC, 10)
    return m


def botte():
    """Une botte de caoutchouc, pleine d'eau et de dignité."""
    m = Modele()
    T(m, (0, 0.07, 0), (0, 0.40, 0), 0.062, 0.075, CAOUTCHOUC, 9)
    T(m, (0, 0.385, 0), (0, 0.41, 0), 0.079, 0.079, 0x35421F, 9)
    S(m, (0, 0.055, -0.06), (0.066, 0.055, 0.13), CAOUTCHOUC, 9, 5)
    B(m, (0, 0.012, -0.05), (0.125, 0.024, 0.27), 0x35421F, 0.01)
    return m


def chaise_jardin():
    """Une chaise de jardin en plastique blanc, avec un peu de vase."""
    m = Modele()
    for sx in (-1, 1):
        for sz in (-1, 1):
            T(m, (sx * 0.21, 0, sz * 0.20), (sx * 0.19, 0.42, sz * 0.18), 0.020, 0.024, PLASTIQUE, 5)
        T(m, (sx * 0.19, 0.42, -0.18), (sx * 0.21, 0.84, -0.24), 0.022, 0.020, PLASTIQUE, 5)
        B(m, (sx * 0.22, 0.62, -0.02), (0.045, 0.03, 0.36), PLASTIQUE, 0.01)
        T(m, (sx * 0.22, 0.42, 0.15), (sx * 0.22, 0.61, 0.15), 0.018, 0.018, PLASTIQUE, 5)
    B(m, (0, 0.42, 0), (0.44, 0.035, 0.42), PLASTIQUE, 0.015)
    for k in range(4):
        B(m, (-0.135 + k * 0.09, 0.66, -0.215), (0.06, 0.36, 0.022), PLASTIQUE, 0.008)
    B(m, (0, 0.84, -0.24), (0.44, 0.06, 0.03), PLASTIQUE, 0.012)
    S(m, (0.12, 0.445, 0.08), (0.10, 0.012, 0.07), 0x5A6A3A, 7, 3)
    S(m, (-0.16, 0.30, 0.19), (0.05, 0.07, 0.012), 0x5A6A3A, 6, 3)
    return m


def ballon():
    """Un ballon de plage, repassé par le Louet."""
    m = Modele()
    for k, c in enumerate((ROUGE, BLANC, JAUNE, BLANC, BLEU, BLANC)):
        milieu = (k + 0.5) * math.tau / 6
        S(m, (0, 0.16, 0), (0.16, 0.16, 0.16), c, 12, 8,
          garder=lambda co, a=milieu: co.x ** 2 + co.y ** 2 < 1e-8 or abs((math.atan2(co.y, co.x) - a + math.pi) % math.tau - math.pi) <= math.tau / 12 + 0.002)
    return m


def poisson(corps, ventre, nageoire, long=0.30, moustaches=False, ventru=0.22):
    """Un poisson qui regarde vers +X, l'origine au milieu du corps."""
    m = Modele()
    h = long * ventru
    S(m, (0, 0, 0), (long * 0.5, h, long * 0.11), corps, 10, 6)
    S(m, (0.01 * long, -h * 0.45, 0), (long * 0.42, h * 0.58, long * 0.10), ventre, 10, 5)
    # La queue, les nageoires, l'œil.
    for s in (-1, 1):
        incline(m, (-long * 0.56, s * h * 0.42, 0), (long * 0.22, h * 0.55, long * 0.02), nageoire, (0, 0, 1), -s * 0.75)
    incline(m, (-long * 0.02, h * 0.95, 0), (long * 0.30, h * 0.45, long * 0.02), nageoire, (0, 0, 1), -0.22)
    incline(m, (long * 0.08, -h * 0.9, 0), (long * 0.15, h * 0.4, long * 0.02), nageoire, (0, 0, 1), 0.35)
    for s in (-1, 1):
        S(m, (long * 0.36, h * 0.18, s * long * 0.085), (long * 0.032, long * 0.032, long * 0.014), BLANC, 6, 4)
        S(m, (long * 0.368, h * 0.18, s * long * 0.094), (long * 0.016, long * 0.016, long * 0.008), NOIR, 6, 4)
        if moustaches:
            fil(m, [(long * 0.46, -h * 0.1, s * long * 0.06), (long * 0.60, h * 0.25, s * long * 0.16), (long * 0.70, -h * 0.2, s * long * 0.22)], long * 0.008, corps, 4)
            T(m, (long * 0.44, -h * 0.45, s * long * 0.04), (long * 0.50, -h * 1.0, s * long * 0.07), long * 0.006, long * 0.004, corps, 4)
    return m


MODELES = {
    "pliant": pliant, "canne": canne, "bernadette": bernadette, "glaciere": glaciere, "seau": seau, "mat": mat, "slip": slip, "tente": tente, "baraque": baraque,
    "kiosque": kiosque, "cageot": cageot, "botte": botte, "chaise": chaise_jardin, "ballon": ballon,
    "poisson": lambda: poisson(0x8FA6B4, 0xE8ECEE, 0xD9793F),
    "brochet": lambda: poisson(0x6A8A4E, 0xDCE4C2, 0x8A6A3A, 0.62, False, 0.13),
    "silure": lambda: poisson(0x4A4E58, 0xC9C6BC, 0x3A3C48, 1.25, True, 0.17),
}


if __name__ == "__main__":
    import placettes        # les coins de la v51 : ils se servent des couleurs et des outils d'ici
    import manege           # la section équestre de la v52
    MODELES.update(placettes.MODELES)
    MODELES.update(manege.MODELES)
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    dossier_ = args[0] if args else "modeles"
    for nom, faire in MODELES.items():
        if len(args) < 2 or nom in args[1:]:
            print("coin_" + nom, exporter(faire(), "coin_" + nom, dossier_), "triangles")
