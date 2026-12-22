"""Les deux décors de quête de la place du Ralliement : le guichet du Bureau des Anomalies Personnelles et le studio de
Clovis Click. Export glTF.

Utilisation :  python3 outils/blender/quetes.py modeles [guichet] [studio]

Cotes dans le repère du jeu (X le long du comptoir, Y vers le haut, Z vers la place), comme mobilier.py. Les textes, les
collisions et les places où l'on parle sont dans scripts/decors_quetes.gd : qui bouge un meuble ici le bouge là-bas.
"""
import math
import os
import random
import sys

import bpy  # noqa: F401
import bmesh
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from personnages import Modele  # noqa: E402
from decor import bloc, exporter  # noqa: E402
from mobilier import B, S, T, fil, g  # noqa: E402

BLEU, BLEU_FONCE, CREME, TUFFEAU = 0x8494B2, 0x56668A, 0xF1E8D4, 0xD9C6A7
OCRE, OCRE_FONCE, PAPIER = 0xDDA650, 0xBB8236, 0xF8F3E6
BORDEAUX, ROUGE, LAITON, BOIS, ARDOISE = 0x8C2A3A, 0xC9403E, 0xDDB75A, 0xB67F52, 0x46536E
NOIR, ALU, ROSE, MENTHE, NEON, LUEUR, AFFICHE = 0x24222E, 0xB9BFCC, 0xEE92CC, 0x74DCD0, 0x5FF2E4, 0xFFF1BE, 0xF6F2E2
VOYANT, ECRAN = 0xE8364A, 0x18264F


def penche(m, avant, centre, axe, angle):
    """Tourne tout ce qui a été ajouté depuis `avant` (un ensemble de sommets) autour d'un axe du jeu."""
    neufs = [v for v in m.bm.verts if v not in avant]
    bmesh.ops.rotate(m.bm, verts=neufs, cent=Vector(g(centre)), matrix=Matrix.Rotation(angle, 3, Vector(g(axe))))


def P(m, centre, taille, couleur, roulis, arrondi=0.0):
    """Une boîte inclinée dans le plan de la façade."""
    avant = set(m.bm.verts)
    B(m, centre, taille, couleur, arrondi)
    penche(m, avant, centre, (0, 0, 1), roulis)


def disque(m, centre, rayon, epais, couleur, segs=18):
    T(m, (centre[0], centre[1], centre[2] - epais / 2), (centre[0], centre[1], centre[2] + epais / 2), rayon, rayon, couleur, segs)


def tampon(m, pied, h, manche=BOIS, cire=ROUGE):
    """Un tampon de bureau, posé sur sa semelle."""
    x, y, z = pied
    B(m, (x, y + h * 0.05, z), (h * 0.62, h * 0.10, h * 0.40), 0x3B2230, h * 0.02)
    B(m, (x, y + h * 0.18, z), (h * 0.66, h * 0.18, h * 0.44), cire, h * 0.05)
    T(m, (x, y + h * 0.26, z), (x, y + h * 0.60, z), h * 0.10, h * 0.065, manche, 10)
    S(m, (x, y + h * 0.66, z), (h * 0.09, h * 0.03, h * 0.09), LAITON, 10, 4)
    S(m, (x, y + h * 0.80, z), (h * 0.17, h * 0.20, h * 0.17), manche, 12, 8)


def dossier(m, x, y, z, alea, large=0.62, epais=0.13):
    """Une chemise ocre bourrée de papiers, avec sa languette."""
    a = alea.uniform(-0.16, 0.16)
    teinte = alea.choice([OCRE, OCRE, OCRE_FONCE, 0xE6B96A])
    B(m, (x, y + epais * 0.5, z), (large * 0.95, epais * 0.70, 0.455), PAPIER, 0.0, a)
    B(m, (x, y + epais * 0.10, z), (large, epais * 0.16, 0.46), teinte, 0.0, a)
    B(m, (x, y + epais * 0.92, z), (large, epais * 0.14, 0.46), teinte, 0.0, a)
    B(m, (x + alea.uniform(-0.2, 0.2), y + epais * 0.90, z + 0.235), (0.14, 0.035, 0.04), alea.choice([ROUGE, CREME, BLEU_FONCE]), 0.0, a)


def guichet():
    m = Modele()
    alea = random.Random(1456)
    # La dalle et la guérite : lambris bleu-gris, montants crème.
    B(m, (0, -0.15, -0.9), (4.4, 0.5, 2.9), TUFFEAU, 0.03)
    B(m, (0, 1.45, -2.2), (4.2, 2.7, 0.14), BLEU)
    for s in (-1, 1):
        B(m, (s * 2.03, 1.45, -1.1), (0.14, 2.7, 2.2), BLEU)
        B(m, (s * 2.045, 0.24, -1.1), (0.17, 0.28, 2.24), BLEU_FONCE, 0.02)
        B(m, (s * 2.05, 1.17, -1.1), (0.18, 0.06, 2.24), CREME, 0.015)
        for z in (-1.62, -0.62):
            B(m, (s * 2.105, 0.76, z), (0.025, 0.58, 0.78), BLEU_FONCE, 0.012)
            # Une affiche encadrée, au papier jauni, avec ses lignes et son tampon.
            B(m, (s * 2.11, 1.86, z), (0.03, 0.92, 0.66), CREME, 0.012)
            B(m, (s * 2.122, 1.86, z), (0.02, 0.80, 0.54), PAPIER)
            for k in range(5):
                B(m, (s * 2.134, 2.10 - k * 0.09, z + 0.04 * (k % 2)), (0.006, 0.028, 0.40 - 0.08 * (k % 2)), BLEU_FONCE)
            T(m, (s * 2.130, 1.60, z + 0.10), (s * 2.140, 1.60, z + 0.10), 0.095, 0.095, ROUGE, 14)
            T(m, (s * 2.136, 1.60, z + 0.10), (s * 2.144, 1.60, z + 0.10), 0.070, 0.070, PAPIER, 14)
        T(m, (s * 2.03, 0.10, 0.02), (s * 2.03, 2.36, 0.02), 0.085, 0.075, CREME, 12)
        S(m, (s * 2.03, 1.17, 0.02), (0.11, 0.05, 0.11), LAITON, 12, 5)
    # Les casiers du fond : dix-huit cases bourrées de dossiers.
    B(m, (0, 1.63, -2.10), (3.34, 1.44, 0.05), 0x6D4A35)
    for k in range(7):
        B(m, (-1.62 + k * 0.54, 1.63, -1.98), (0.04, 1.44, 0.26), BOIS)
    for k in range(4):
        B(m, (0, 0.93 + k * 0.467, -1.98), (3.30, 0.04, 0.27), BOIS)
    for i in range(6):
        for j in range(3):
            x = -1.62 + i * 0.54 + 0.05
            while x < -1.62 + (i + 1) * 0.54 - 0.07:
                e, h = alea.uniform(0.035, 0.075), alea.uniform(0.27, 0.39)
                if alea.random() < 0.93:
                    P(m, (x + e / 2, 0.955 + j * 0.467 + h / 2, -1.96 + alea.uniform(-0.03, 0.05)), (e, h, 0.20),
                      alea.choice([OCRE, OCRE, OCRE_FONCE, 0xE6B96A, 0xE6B96A, CREME, BORDEAUX]), alea.uniform(-0.05, 0.05))
                x += e + 0.008
    # L'horloge arrêtée, au-dessus des casiers.
    disque(m, (0, 2.55, -2.08), 0.17, 0.06, LAITON, 20)
    disque(m, (0, 2.55, -2.05), 0.145, 0.04, PAPIER, 20)
    P(m, (0.0, 2.60, -2.02), (0.02, 0.11, 0.01), NOIR, 0.0)
    P(m, (0.035, 2.55, -2.02), (0.08, 0.02, 0.01), NOIR, 0.0)
    # Le comptoir : panneaux en relief, plateau de bois, sous-main, barre de laiton.
    B(m, (0, 0.56, -0.05), (4.0, 1.0, 0.5), BLEU)
    B(m, (0, 0.16, -0.04), (4.02, 0.18, 0.54), BLEU_FONCE, 0.02)
    for k in range(5):
        B(m, (-1.56 + k * 0.78, 0.62, 0.205), (0.64, 0.60, 0.03), BLEU_FONCE, 0.012)
        if k != 2:
            B(m, (-1.56 + k * 0.78, 0.62, 0.222), (0.50, 0.46, 0.02), BLEU, 0.01)
    disque(m, (0, 0.62, 0.225), 0.23, 0.03, LAITON, 22)
    disque(m, (0, 0.62, 0.242), 0.20, 0.02, BORDEAUX, 22)
    B(m, (0, 0.545, 0.258), (0.18, 0.05, 0.02), CREME)
    B(m, (0, 0.625, 0.258), (0.05, 0.12, 0.02), CREME)
    disque(m, (0, 0.71, 0.258), 0.045, 0.02, CREME, 12)
    B(m, (0, 1.07, 0.0), (4.16, 0.07, 0.70), BOIS, 0.022)
    B(m, (0.05, 1.111, 0.10), (1.0, 0.014, 0.40), BORDEAUX)
    B(m, (0.05, 1.122, 0.10), (0.42, 0.012, 0.30), PAPIER, 0.0, 0.12)
    T(m, (-1.9, 0.24, 0.40), (1.9, 0.24, 0.40), 0.024, 0.024, LAITON, 8)
    for x in (-1.7, 0.0, 1.7):
        T(m, (x, 0.24, 0.40), (x, 0.24, 0.20), 0.016, 0.016, LAITON, 6)
    # Dessus : le manège à tampons, la pile à traiter, la sonnette, le distributeur de tickets.
    T(m, (-1.55, 1.10, 0.08), (-1.55, 1.13, 0.08), 0.15, 0.13, LAITON, 14)
    T(m, (-1.55, 1.13, 0.08), (-1.55, 1.50, 0.08), 0.014, 0.014, LAITON, 6)
    T(m, (-1.55, 1.43, 0.08), (-1.55, 1.45, 0.08), 0.15, 0.15, LAITON, 14)
    S(m, (-1.55, 1.52, 0.08), (0.03, 0.03, 0.03), LAITON, 8, 5)
    for k in range(6):
        a = k * math.pi / 3 + 0.3
        x, z = -1.55 + 0.135 * math.cos(a), 0.08 + 0.135 * math.sin(a)
        S(m, (x, 1.41, z), (0.028, 0.03, 0.028), BOIS, 8, 5)
        T(m, (x, 1.39, z), (x, 1.31, z), 0.012, 0.016, BOIS, 6)
        B(m, (x, 1.275, z), (0.062, 0.06, 0.045), ROUGE if k % 2 else BORDEAUX, 0.008)
    for k in range(3):
        dossier(m, -0.95, 1.106 + k * 0.075, 0.02, alea, 0.40, 0.075)
    tampon(m, (0.46, 1.118, 0.12), 0.20)
    T(m, (0.95, 1.105, 0.14), (0.95, 1.125, 0.14), 0.085, 0.085, NOIR, 14)
    S(m, (0.95, 1.125, 0.14), (0.075, 0.062, 0.075), LAITON, 14, 8, garder=lambda co: co.z > 1.124)
    S(m, (0.95, 1.195, 0.14), (0.014, 0.014, 0.014), LAITON, 6, 4)
    B(m, (1.62, 1.13, 0.05), (0.16, 0.05, 0.16), ROUGE, 0.012)
    T(m, (1.62, 1.15, 0.05), (1.62, 1.26, 0.05), 0.03, 0.03, ROUGE, 8)
    T(m, (1.55, 1.40, 0.05), (1.69, 1.40, 0.05), 0.155, 0.155, ROUGE, 20)
    T(m, (1.545, 1.40, 0.05), (1.695, 1.40, 0.05), 0.095, 0.095, CREME, 16)
    B(m, (1.62, 1.27, 0.215), (0.085, 0.15, 0.008), 0xF7C9CF)
    # Le bandeau, ses filets, la marquise rayée.
    B(m, (0, 2.62, 0.02), (4.36, 0.62, 0.16), BORDEAUX, 0.02)
    for y in (2.345, 2.895):
        B(m, (0, y, 0.09), (4.40, 0.035, 0.05), LAITON, 0.008)
    pas = 4.30 / 15
    for k in range(15):
        x = -2.15 + (k + 0.5) * pas
        teinte = CREME if k % 2 else BORDEAUX
        def tombe(co, bas=0.13):
            co.z -= (-co.y + 0.325) / 0.65 * bas
        bloc(m, g((x, 2.33, 0.42)), (pas, 0.65, 0.022), teinte, 0.0, tombe)
        # Le lambrequin : une languette au bout rond.
        B(m, (x, 2.145, 0.745), (pas, 0.15, 0.022), teinte)
        T(m, (x, 2.072, 0.734), (x, 2.072, 0.756), pas * 0.5, pas * 0.5, teinte, 16)
    for s in (-1, 1):
        fil(m, [(s * 2.06, 1.95, 0.10), (s * 2.10, 2.19, 0.72)], 0.014, LAITON)
    # L'écriteau pendu à la marquise : où en est la file.
    B(m, (1.25, 1.80, 0.36), (1.02, 0.32, 0.03), 0x2D3350, 0.01)
    B(m, (1.25, 1.80, 0.372), (0.96, 0.26, 0.012), ARDOISE)
    for x in (0.85, 1.65):
        T(m, (x, 1.95, 0.36), (x, 2.33, 0.36), 0.008, 0.008, LAITON, 5)
    # Le toit d'ardoise, et dessus le tampon géant : on le voit depuis l'autre bout de la place.
    B(m, (0, 2.985, -0.80), (4.86, 0.12, 3.66), CREME, 0.03)
    def pans(co):
        if co.z > 0.0:
            co.x *= 0.62
            co.y *= 0.40
    bloc(m, g((0, 3.33, -0.80)), (4.70, 3.50, 0.58), ARDOISE, 0.02, pans)
    avant = set(m.bm.verts)
    tampon(m, (0, 3.60, -0.80), 1.75, BOIS, ROUGE)
    B(m, (0, 3.915, -0.41), (0.80, 0.17, 0.02), CREME, 0.01)
    penche(m, avant, (0, 3.6, -0.8), (0, 0, 1), 0.10)
    # Une ampoule sous abat-jour, au-dessus de Madame Tampon.
    T(m, (0, 2.80, -1.0), (0, 2.55, -1.0), 0.008, 0.008, NOIR, 5)
    T(m, (0, 2.58, -1.0), (0, 2.45, -1.0), 0.03, 0.16, ARDOISE, 12)
    S(m, (0, 2.44, -1.0), (0.05, 0.05, 0.05), LUEUR, 8, 6)
    # Deux lanternes de laiton de part et d'autre du comptoir.
    for s in (-1, 1):
        x = s * 2.36
        T(m, (s * 2.12, 2.26, 0.14), (x, 2.26, 0.14), 0.014, 0.014, LAITON, 6)
        T(m, (x, 2.26, 0.14), (x, 2.16, 0.14), 0.010, 0.010, LAITON, 6)
        T(m, (x, 2.16, 0.14), (x, 2.08, 0.14), 0.030, 0.105, LAITON, 8)
        T(m, (x, 2.08, 0.14), (x, 1.86, 0.14), 0.088, 0.070, LUEUR, 8)
        T(m, (x, 1.86, 0.14), (x, 1.82, 0.14), 0.085, 0.045, LAITON, 8)
    # La file d'attente, de part et d'autre : quatre poteaux, deux cordons de velours.
    for s in (-1, 1):
        for z in (1.25, 2.75):
            T(m, (s * 1.95, -0.02, z), (s * 1.95, 0.05, z), 0.17, 0.14, LAITON, 14)
            T(m, (s * 1.95, 0.05, z), (s * 1.95, 0.92, z), 0.026, 0.026, LAITON, 8)
            S(m, (s * 1.95, 0.96, z), (0.055, 0.055, 0.055), LAITON, 10, 6)
        fil(m, [(s * 1.95, 0.86, 1.25), (s * 1.95, 0.70, 1.55), (s * 1.95, 0.62, 2.0), (s * 1.95, 0.70, 2.45), (s * 1.95, 0.86, 2.75)], 0.028, BORDEAUX, 7)
    # L'imprimante en colère, sur son meuble à tiroirs.
    x, z = 3.3, 0.5
    B(m, (x, 0.34, z), (0.86, 0.68, 0.64), BLEU_FONCE, 0.03)
    for k in range(2):
        B(m, (x, 0.19 + k * 0.30, z + 0.325), (0.74, 0.25, 0.02), BLEU, 0.01)
        B(m, (x, 0.22 + k * 0.30, z + 0.342), (0.18, 0.03, 0.02), LAITON, 0.006)
    B(m, (x, 0.96, z), (1.06, 0.54, 0.80), 0xDAD3C2, 0.07)
    B(m, (x, 1.265, z - 0.04), (0.92, 0.10, 0.62), 0xB9B2A2, 0.03)
    avant = set(m.bm.verts)
    B(m, (x, 1.50, z - 0.26), (0.50, 0.46, 0.02), PAPIER)
    B(m, (x + 0.02, 1.47, z - 0.235), (0.48, 0.40, 0.012), PAPIER)
    penche(m, avant, (x, 1.3, z - 0.26), (1, 0, 0), -0.30)
    B(m, (x, 0.83, z + 0.395), (0.74, 0.13, 0.03), 0x2A2433, 0.012)
    for k in range(6):
        # Des dents de scie, en haut de la fente.
        P(m, (x - 0.30 + k * 0.12, 0.892, z + 0.412), (0.075, 0.075, 0.012), PAPIER, math.pi / 4)
    B(m, (x, 0.805, z + 0.53), (0.48, 0.014, 0.28), PAPIER)
    avant = set(m.bm.verts)
    B(m, (x, 0.70, z + 0.67), (0.48, 0.21, 0.014), PAPIER)
    penche(m, avant, (x, 0.80, z + 0.67), (1, 0, 0), -0.22)
    for s in (-1, 1):
        disque(m, (x + s * 0.21, 1.075, z + 0.405), 0.095, 0.02, PAPIER, 16)
        disque(m, (x + s * 0.20, 1.065, z + 0.42), 0.058, 0.02, VOYANT, 14)
        P(m, (x + s * 0.21, 1.165, z + 0.425), (0.26, 0.055, 0.03), 0x2A2433, s * 0.42, 0.01)
    for k, teinte in enumerate((ROUGE, OCRE, BLEU)):
        S(m, (x - 0.40 + k * 0.075, 0.735, z + 0.40), (0.024, 0.024, 0.012), teinte, 8, 5)
    # Les trois piles de formulaires, sanglées de rouge.
    for (px, pz), n in (((-3.3, 0.7), 7), ((-3.1, -1.5), 10), ((3.6, -1.6), 5)):
        for k in range(n):
            dossier(m, px + 0.02 * math.sin(k * 2.1), k * 0.13, pz + 0.02 * math.cos(k * 1.7), alea)
        h = n * 0.13
        B(m, (px, h * 0.5 + 0.005, pz), (0.045, h + 0.03, 0.53), ROUGE, 0.008)
        B(m, (px, h * 0.5 + 0.005, pz), (0.70, h + 0.02, 0.045), ROUGE, 0.008)
    tampon(m, (-3.22, 0.93, 0.70), 0.24)
    # Une tasse oubliée sur la plus haute pile.
    T(m, (-3.0, 1.315, -1.42), (-3.0, 1.42, -1.42), 0.045, 0.05, CREME, 12)
    fil(m, [(-2.955, 1.40, -1.42), (-2.92, 1.385, -1.42), (-2.92, 1.345, -1.42), (-2.955, 1.33, -1.42)], 0.008, CREME, 5)
    return m


def treillis(m, a, b, cote=0.22, pas=0.42, couleur=ALU):
    """Une poutre de scène : quatre tubes et leurs croisillons."""
    a, b = Vector(a), Vector(b)
    axe = (b - a).normalized()
    u = Vector((1, 0, 0)) if abs(axe.x) < 0.5 else Vector((0, 1, 0))
    v = axe.cross(u).normalized()
    coins = [(u * i + v * j) * cote * 0.5 for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    for c in coins:
        T(m, tuple(a + c), tuple(b + c), 0.017, 0.017, couleur, 5)
    n = max(1, round((b - a).length / pas))
    for k in range(n):
        p, q = a.lerp(b, k / n), a.lerp(b, (k + 1) / n)
        for i in range(4):
            c, d = coins[i], coins[(i + 1) % 4]
            T(m, tuple(p + (c if k % 2 else d)), tuple(q + (d if k % 2 else c)), 0.009, 0.009, couleur, 4)


def coeur(m, x, y, z, r, couleur):
    for s in (-1, 1):
        disque(m, (x + s * r * 0.48, y + r * 0.25, z), r * 0.56, 0.02, couleur, 12)
    P(m, (x, y - r * 0.06, z), (r * 1.08, r * 1.08, 0.02), couleur, math.pi / 4)


def studio():
    m = Modele()
    # L'estrade, son damier et son filet de néon.
    B(m, (0, -0.1, 0), (4.6, 0.6, 2.6), NOIR, 0.04)
    for i in range(6):
        for j in range(3):
            B(m, (-1.92 + i * 0.77, 0.205, -0.86 + j * 0.86), (0.74, 0.02, 0.83), ROSE if (i + j) % 2 == 0 else MENTHE)
    B(m, (0, 0.10, 1.302), (4.44, 0.035, 0.02), NEON)
    for s in (-1, 1):
        B(m, (s * 2.302, 0.10, 0), (0.02, 0.035, 2.44), NEON)
    # Le portique : deux poutres de scène, une traverse, quatre projecteurs.
    for s in (-1, 1):
        B(m, (s * 2.32, 0.03, -1.62), (0.52, 0.06, 0.52), NOIR, 0.015)
        treillis(m, (s * 2.32, 0.06, -1.62), (s * 2.32, 5.05, -1.62))
    treillis(m, (-2.43, 5.05, -1.62), (2.43, 5.05, -1.62))
    for x in (-2.02, -1.52, 1.52, 2.02):
        T(m, (x, 4.94, -1.62), (x, 4.80, -1.55), 0.012, 0.012, NOIR, 5)
        T(m, (x, 4.84, -1.62), (x, 4.66, -1.32), 0.075, 0.105, NOIR, 12)
        T(m, (x, 4.665, -1.33), (x, 4.655, -1.312), 0.092, 0.092, LUEUR, 12)
    # L'écran géant : son cadre, son bandeau rose, la pastille du direct, les cœurs qui montent.
    B(m, (0, 3.45, -1.60), (4.3, 2.1, 0.13), NOIR, 0.05)
    B(m, (0, 3.45, -1.53), (4.06, 1.86, 0.02), ECRAN)
    B(m, (0, 2.62, -1.518), (4.06, 0.20, 0.012), ROSE)
    B(m, (-1.62, 4.20, -1.516), (0.52, 0.17, 0.014), VOYANT, 0.004)
    disque(m, (-1.79, 4.20, -1.508), 0.036, 0.014, PAPIER, 12)
    for k in range(3):
        B(m, (-1.66 + k * 0.10, 4.20, -1.508), (0.06, 0.07, 0.012), PAPIER)
    for x, y, r, teinte in ((1.72, 2.92, 0.075, ROSE), (1.86, 3.18, 0.055, PAPIER), (1.66, 3.42, 0.085, ROSE), (1.84, 3.72, 0.060, MENTHE), (1.70, 4.02, 0.050, ROSE)):
        coeur(m, x, y, -1.512, r, teinte)
    # L'enseigne au néon, au-dessus.
    B(m, (0, 4.75, -1.62), (3.3, 0.40, 0.06), 0x2D1D3E, 0.03)
    fil(m, [(-1.62, 4.58, -1.58), (1.62, 4.58, -1.58), (1.62, 4.92, -1.58), (-1.62, 4.92, -1.58), (-1.62, 4.58, -1.58)], 0.017, ROSE, 6)
    # L'anneau de lumière, son trépied et le téléphone qui filme.
    x, y, z = -1.75, 1.75, 0.45
    n = 28
    for k in range(n):
        a, b = math.tau * k / n, math.tau * (k + 1) / n
        T(m, (x + 0.42 * math.cos(a), y + 0.42 * math.sin(a), z + 0.02), (x + 0.42 * math.cos(b), y + 0.42 * math.sin(b), z + 0.02), 0.052, 0.052, LUEUR, 8)
        T(m, (x + 0.44 * math.cos(a), y + 0.44 * math.sin(a), z - 0.03), (x + 0.44 * math.cos(b), y + 0.44 * math.sin(b), z - 0.03), 0.055, 0.055, NOIR, 6)
    T(m, (x, 0.55, z), (x, 1.32, z), 0.022, 0.018, NOIR, 8)
    for k in range(3):
        a = math.tau * k / 3 + 0.5
        T(m, (x, 0.62, z), (x + 0.30 * math.cos(a), 0.22, z + 0.30 * math.sin(a)), 0.014, 0.014, NOIR, 6)
    B(m, (x, y, z + 0.02), (0.10, 0.20, 0.02), NOIR, 0.008)
    B(m, (x, y, z + 0.034), (0.085, 0.17, 0.006), ECRAN)
    T(m, (x, 1.32, z), (x, 1.66, z), 0.010, 0.010, NOIR, 6)
    # La caméra : trépied, objectif, micro à poils, voyant rouge.
    x, z = 0.6, 3.2
    for k in range(3):
        a = math.tau * k / 3 + math.pi / 2
        T(m, (x, 1.30, z), (x + 0.36 * math.cos(a), 0.0, z + 0.36 * math.sin(a)), 0.022, 0.016, NOIR, 6)
    T(m, (x, 1.05, z), (x, 1.36, z), 0.03, 0.03, ALU, 8)
    B(m, (x, 1.50, z + 0.02), (0.26, 0.27, 0.50), 0x3A3946, 0.04)
    B(m, (x + 0.138, 1.52, z + 0.05), (0.02, 0.17, 0.26), 0x565566, 0.008)
    T(m, (x, 1.50, z - 0.22), (x, 1.50, z - 0.40), 0.095, 0.115, NOIR, 14)
    T(m, (x, 1.50, z - 0.395), (x, 1.50, z - 0.407), 0.092, 0.092, 0x7FC4E8, 14)
    fil(m, [(x, 1.62, z - 0.16), (x, 1.74, z - 0.12), (x, 1.74, z + 0.12), (x, 1.62, z + 0.16)], 0.016, NOIR)
    T(m, (x, 1.79, z - 0.20), (x, 1.79, z + 0.02), 0.045, 0.045, 0x8D8D99, 10)
    S(m, (x, 1.79, z - 0.20), (0.045, 0.045, 0.045), 0x8D8D99, 10, 6)
    S(m, (x - 0.08, 1.66, z - 0.18), (0.022, 0.022, 0.022), VOYANT, 8, 5)
    # Les trois kakémonos : un cadre, un bandeau, la marchandise dessinée en bas.
    for k, (px, pz) in enumerate(((-3.4, 1.4), (3.4, 1.4), (-2.3, 3.4))):
        teinte = (ROSE, MENTHE, 0xF6CF62)[k]
        B(m, (px, 0.05, pz), (0.98, 0.10, 0.36), ALU, 0.03)
        T(m, (px, 0.08, pz - 0.06), (px, 2.20, pz - 0.06), 0.014, 0.014, ALU, 6)
        B(m, (px, 1.17, pz), (0.90, 2.12, 0.03), teinte, 0.008)
        B(m, (px, 1.35, pz + 0.018), (0.80, 1.28, 0.010), AFFICHE)
        B(m, (px, 0.41, pz + 0.018), (0.80, 0.50, 0.010), AFFICHE)
        T(m, (px - 0.46, 2.24, pz), (px + 0.46, 2.24, pz), 0.022, 0.022, ALU, 8)
        f = pz + 0.030
        if k == 0:
            # Une bouteille d'eau rose.
            B(m, (px, 0.38, f), (0.15, 0.30, 0.02), 0xF6B4D8, 0.006)
            B(m, (px, 0.36, f + 0.012), (0.152, 0.10, 0.012), PAPIER)
            B(m, (px, 0.565, f), (0.06, 0.07, 0.02), 0xF6B4D8, 0.004)
            B(m, (px, 0.615, f), (0.075, 0.035, 0.022), VOYANT, 0.004)
            for s, h in ((-1, 0.50), (1, 0.44)):
                coeur(m, px + s * 0.22, h, f, 0.045, ROSE)
        elif k == 1:
            # Un téléphone et ses pièces qui s'envolent.
            B(m, (px, 0.42, f), (0.19, 0.36, 0.02), NOIR, 0.006)
            B(m, (px, 0.42, f + 0.012), (0.16, 0.30, 0.008), MENTHE)
            for s, h in ((-0.22, 0.34), (0.21, 0.42), (-0.19, 0.52)):
                disque(m, (px + s, h, f), 0.045, 0.02, LAITON, 14)
        else:
            # Un visage trop lisse, avec ses étoiles.
            disque(m, (px, 0.41, f), 0.16, 0.02, 0xFFE0CB, 22)
            for s in (-1, 1):
                disque(m, (px + s * 0.06, 0.43, f + 0.012), 0.022, 0.012, NOIR, 10)
                P(m, (px + s * 0.25, 0.52, f), (0.06, 0.06, 0.016), LAITON, math.pi / 4)
            B(m, (px, 0.345, f + 0.012), (0.09, 0.022, 0.012), VOYANT, 0.003)
    # Le fauteuil de la vedette et une caisse de matériel.
    x, z = -0.98, -0.78
    for s in (-1, 1):
        T(m, (x - 0.24, 0.215, z + s * 0.20), (x + 0.24, 0.72, z + s * 0.20), 0.016, 0.016, BOIS, 6)
        T(m, (x + 0.24, 0.215, z + s * 0.20), (x - 0.24, 0.72, z + s * 0.20), 0.016, 0.016, BOIS, 6)
    B(m, (x, 0.70, z), (0.50, 0.03, 0.42), ROSE, 0.008)
    for s in (-1, 1):
        T(m, (x + s * 0.25, 0.70, z - 0.20), (x + s * 0.25, 1.16, z - 0.22), 0.016, 0.016, BOIS, 6)
    B(m, (x, 1.05, z - 0.215), (0.50, 0.20, 0.03), ROSE, 0.008)
    B(m, (1.78, 0.42, -0.86), (0.62, 0.42, 0.44), 0x3A3946, 0.03)
    for y in (0.24, 0.60):
        B(m, (1.78, y, -0.86), (0.64, 0.035, 0.46), ALU, 0.008)
    B(m, (1.78, 0.44, -0.632), (0.12, 0.05, 0.02), ALU, 0.008)
    return m


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    dossier_ = args[0] if args else "modeles"
    for nom, faire in (("guichet", guichet), ("studio", studio)):
        if len(args) < 2 or nom in args[1:]:
            print("quete_" + nom, exporter(faire(), "quete_" + nom, dossier_), "triangles")
