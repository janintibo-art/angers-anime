"""Les coins de la v51 : le jeu de boule de fort de Mûrs, la guinguette du bord de Loire (buvette, piste, guéridons,
portique), le marché de la Roseraie (l'étal de Sélim, la rôtissoire de Lulu), la planche de Basile, le chantier de
Bébert, le chevalet de Camille, le brasero de Justin, la lunette de Céleste, la couverture d'Arsène.

Ces modèles s'ajoutent à ceux de coins.py :  python3 outils/blender/coins.py modeles jeu_boule buvette …

Mêmes cotes : X vers la droite, Y vers le haut, Z vers l'avant, là où se tient le client. Les places, les collisions et
les écriteaux sont dans scripts/coins.gd : qui bouge un meuble ici le bouge là-bas.
"""
import math
import os
import sys

from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from personnages import Modele  # noqa: E402
from decor import peindre  # noqa: E402
from mobilier import B, S, T, fil, g  # noqa: E402
from coins import (ALU, BLANC, BLEU, BLEU_CLAIR, BLEU_FONCE, BOIS, BOIS_CLAIR, BOIS_FONCE, CREME, DORE, FER, JAUNE, NOIR,  # noqa: E402
                   ROUGE, ROUGE_FONCE, VERT, VERT_CLAIR, VERT_FONCE, incline, penche, prisme)

ARDOISE, BETON, SABLE, SABLE_FONCE = 0x4A587F, 0x9A9EA8, 0xE6CB96, 0xD6B67E
TERRE, TERRE_FONCEE, TROU = 0x8A6A4A, 0x5A4636, 0x241C18
ORANGE, ROSE, VIN, AMBRE, PECHE, TABLEAU = 0xE98A3C, 0xEE92CC, 0x8C2A3A, 0xD9A441, 0xF2A07A, 0x2E3A36
# Deux de ces teintes brillent la nuit (LUEURS, dans coins.gd) : le jaune et le doré.
LAMPIONS = (JAUNE, ROUGE, DORE, BLEU_CLAIR, JAUNE, ROSE, DORE, VERT_CLAIR)
CHARENTAISES = (0x9C4A3A, 0x4F6A8A, 0x7A6A4A, 0x5A7A5A)


def groupe(m, faire, ou=(0, 0, 0), angle=0.0):
    """Dessine avec `faire()` autour de l'origine, puis tourne le tout autour de la verticale et le porte en `ou`."""
    avant = set(m.bm.verts)
    faire()
    if angle:
        penche(m, avant, (0, 0, 0), (0, 1, 0), angle)
    d = Vector(g(ou))
    for v in m.bm.verts:
        if v not in avant:
            v.co += d


def tonneau(m, x, y, z, haut=0.9, r=0.27):
    """Une barrique debout : ventrue, cerclée de fer."""
    T(m, (x, y, z), (x, y + haut * 0.5, z), r * 0.84, r, BOIS_FONCE, 12)
    T(m, (x, y + haut * 0.5, z), (x, y + haut, z), r, r * 0.84, BOIS_FONCE, 12)
    for h, k in ((0.12, 0.895), (0.36, 0.975), (0.64, 0.975), (0.88, 0.895)):
        T(m, (x, y + haut * h - 0.015, z), (x, y + haut * h + 0.015, z), r * k + 0.006, r * k + 0.006, FER, 12)


def bouteille(m, x, y, z, couleur, k=1.0):
    T(m, (x, y, z), (x, y + 0.19 * k, z), 0.036 * k, 0.036 * k, couleur, 8)
    T(m, (x, y + 0.19 * k, z), (x, y + 0.25 * k, z), 0.036 * k, 0.013 * k, couleur, 8)
    T(m, (x, y + 0.25 * k, z), (x, y + 0.31 * k, z), 0.013 * k, 0.013 * k, couleur, 6)
    T(m, (x, y + 0.085 * k, z), (x, y + 0.155 * k, z), 0.0375 * k, 0.0375 * k, CREME, 8)


def verre(m, x, y, z, vin=None):
    """Un verre à pied, plein si on donne la couleur de ce qu'il y a dedans."""
    T(m, (x, y, z), (x, y + 0.008, z), 0.028, 0.028, BLANC, 8)
    T(m, (x, y + 0.008, z), (x, y + 0.05, z), 0.006, 0.006, BLANC, 5)
    T(m, (x, y + 0.05, z), (x, y + 0.11, z), 0.018, 0.034, BLANC, 8)
    if vin is not None:
        T(m, (x, y + 0.106, z), (x, y + 0.112, z), 0.031, 0.032, vin, 8)


def lampion(m, x, y, z, couleur, k=1.0):
    """Un lampion de papier pendu par le haut en (x, y, z) : une boule, deux coiffes noires."""
    T(m, (x, y, z), (x, y - 0.05 * k, z), 0.004, 0.004, NOIR, 3)
    T(m, (x, y - 0.05 * k, z), (x, y - 0.075 * k, z), 0.035 * k, 0.048 * k, NOIR, 6)
    S(m, (x, y - 0.19 * k, z), (0.105 * k, 0.125 * k, 0.105 * k), couleur, 8, 6)
    T(m, (x, y - 0.305 * k, z), (x, y - 0.33 * k, z), 0.048 * k, 0.035 * k, NOIR, 6)


def guirlande(m, a, b, n, creux, decale=0, k=0.9):
    """Un fil qui pend de `a` à `b` (x, y, z), et n - 1 lampions dessous."""
    pts = [(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n - creux * 4 * (i / n) * (1 - i / n), a[2] + (b[2] - a[2]) * i / n)
           for i in range(n + 1)]
    fil(m, pts, 0.004, VERT_FONCE, 3)
    for i in range(1, n):
        lampion(m, pts[i][0], pts[i][1], pts[i][2], LAMPIONS[(i + decale) % len(LAMPIONS)], k)


def rayures(m, x0, y, z, large, n, prof, a, b, retombee=0.15, pente=0.28, charniere=None):
    """Un auvent rayé de `n` bandes, qui part de z vers l'avant et retombe : comme celui de la baraque à frites."""
    avant = set(m.bm.verts)
    pas = large / n
    for k in range(n):
        c = a if k % 2 == 0 else b
        B(m, (x0 + (k + 0.5) * pas, y, z + prof * 0.5), (pas, 0.03, prof), c)
        B(m, (x0 + (k + 0.5) * pas, y - retombee * 0.5, z + prof), (pas, retombee, 0.02), c)
    penche(m, avant, charniere or (0, y, z), (1, 0, 0), pente)


def chaise_bistrot(m, x, z, angle, couleur, assise=BOIS_CLAIR):
    """Une chaise de bistrot en fer : l'assise regarde vers +Z avant qu'on la tourne."""
    def faire():
        for sx in (-1, 1):
            for sz in (-1, 1):
                T(m, (sx * 0.17, 0, sz * 0.17), (sx * 0.15, 0.44, sz * 0.15), 0.014, 0.014, couleur, 5)
            T(m, (sx * 0.15, 0.44, -0.15), (sx * 0.16, 0.88, -0.21), 0.014, 0.014, couleur, 5)
        T(m, (0, 0.43, 0), (0, 0.455, 0), 0.20, 0.20, assise, 10)
        for k in range(3):
            B(m, (0, 0.62 + k * 0.12, -0.176 - k * 0.017), (0.34, 0.055, 0.018), couleur, 0.005)
    groupe(m, faire, (x, 0, z), angle)


def cagette(m, x, y, z, large, prof, haut, teintes, rangs, r, bois=BOIS_CLAIR, leve=0.0):
    """Une cagette pleine de fruits ronds, de rayon r, par rangs (nombre en travers, nombre en profondeur). `leve` : le
    fond se relève vers l'arrière, pour montrer la marchandise."""
    avant = set(m.bm.verts)
    B(m, (0, 0.012, 0), (large, 0.024, prof), bois)
    for s in (-1, 1):
        B(m, (0, haut * 0.5, s * prof * 0.5), (large, haut, 0.016), bois)
        B(m, (s * large * 0.5, haut * 0.5, 0), (0.016, haut, prof), bois)
    nx, nz = rangs
    for i in range(nx):
        for j in range(nz):
            c = teintes[(i * 3 + j * 5) % len(teintes)]
            dx = (i + 0.5) / nx - 0.5
            dz = (j + 0.5) / nz - 0.5
            S(m, (dx * (large - 0.03), haut * 0.55 + r * (0.55 + 0.25 * ((i * 7 + j * 3) % 3)), dz * (prof - 0.03)), (r, r * 0.92, r), c, 6, 4)
    if leve:
        penche(m, avant, (0, 0, 0), (1, 0, 0), leve)
        y += prof * 0.5 * math.sin(leve)
    d = Vector(g((x, y, z)))
    for v in m.bm.verts:
        if v not in avant:
            v.co += d


def ardoisette(m, x, y, z, large=0.16, haut=0.11, angle=0.0):
    """Une petite ardoise de prix sur sa pique."""
    def faire():
        T(m, (0, 0, 0), (0, 0.16, 0), 0.005, 0.005, BOIS, 4)
        B(m, (0, 0.16 + haut * 0.5, 0), (large, haut, 0.012), TABLEAU, 0.004)
        B(m, (0, 0.16 + haut * 0.62, 0.007), (large * 0.6, 0.012, 0.003), BLANC)
        B(m, (0, 0.16 + haut * 0.34, 0.007), (large * 0.4, 0.012, 0.003), BLANC)
    groupe(m, faire, (x, y, z), angle)


def boule_fort(m, x, y, z, couleur=0x5A3E2E, angle=0.0):
    """Une boule de fort posée en (x, y, z) : aplatie, cerclée de fer, plus lourde d'un côté. C'est pour ça qu'elle
    tourne, et que la partie dure."""
    def faire():
        S(m, (0, 0, 0), (0.066, 0.066, 0.046), couleur, 10, 6)
        T(m, (0, 0, -0.014), (0, 0, 0.014), 0.068, 0.068, FER, 12)
    groupe(m, faire, (x, y + 0.066, z), angle)


# --- Mûrs-Érigné : la société de boule de fort ---------------------------------------------------------------

def jeu_boule():
    """Le jeu de boule de fort : douze mètres de piste creuse sous un toit d'ardoise, ouvert vers +Z. Le pied du jeu
    (d'où l'on roule) est à gauche, le but à droite. À l'entrée, le casier aux chaussons."""
    m = Modele()
    # La dalle : épaisse, car la pelouse n'est pas un billard et rien ne doit flotter.
    B(m, (0, -0.05, 0), (13.4, 0.20, 5.6), BETON, 0.02)
    zc, long = -0.55, 11.4
    # La piste : un fond plat, deux flancs qui remontent. La boule y descend toute seule, de travers.
    B(m, (0, 0.058, zc), (long, 0.02, 1.02), SABLE)
    for s in (-1, 1):
        incline(m, (0, 0.105, zc + s * 0.96), (long, 0.02, 0.94), SABLE_FONCE, (1, 0, 0), -s * 0.085)
        B(m, (0, 0.17, zc + s * 1.47), (long + 0.2, 0.26, 0.07), BOIS)
        B(m, (s * (long * 0.5 + 0.05), 0.20, zc), (0.08, 0.34, 3.02), BOIS_FONCE)
        B(m, (s * 4.6, 0.070, zc), (0.03, 0.004, 1.0), BLANC)
    # La charpente : huit poteaux, quatre entraits, deux sablières, et le toit d'ardoise.
    for x in (-6.4, -2.15, 2.15, 6.4):
        for z in (2.55, -2.55):
            B(m, (x, 1.30, z), (0.15, 2.60, 0.15), BOIS_FONCE, 0.01)
        B(m, (x, 2.53, 0), (0.12, 0.14, 5.1), BOIS_FONCE)
    for z in (2.55, -2.55):
        B(m, (0, 2.66, z), (13.2, 0.14, 0.16), BOIS_FONCE)
    avant = set(m.bm.verts)
    prisme(m, (0, 3.17, 0), (6.3, 0.90, 13.9), ARDOISE, 0.03)
    penche(m, avant, (0, 0, 0), (0, 1, 0), math.pi / 2)
    # Le bandeau, où le jeu écrit le nom de la société.
    B(m, (0, 2.40, 2.665), (13.3, 0.36, 0.05), CREME, 0.01)
    B(m, (0, 2.40, 2.65), (13.4, 0.44, 0.05), ROUGE_FONCE, 0.01)
    # Le fond : un mur bas en planches, sa lisse, et le banc de ceux qui commentent.
    B(m, (0, 0.62, -2.60), (12.7, 1.15, 0.06), BOIS_CLAIR)
    B(m, (0, 1.22, -2.60), (12.8, 0.06, 0.10), BOIS)
    for k in range(18):
        B(m, (-5.95 + k * 0.70, 0.62, -2.565), (0.02, 1.13, 0.012), BOIS)
    B(m, (1.2, 0.44, -2.28), (6.0, 0.05, 0.36), BOIS, 0.01)
    for x in (-1.6, 1.2, 4.0):
        B(m, (x, 0.23, -2.28), (0.06, 0.40, 0.32), BOIS_FONCE)
    # Le casier aux chaussons, à gauche en entrant : ouvert vers la piste.
    x, z = -6.12, 1.70
    B(m, (x - 0.15, 0.56, z), (0.04, 1.06, 1.34), BOIS_CLAIR)
    for s in (-1, 1):
        B(m, (x, 0.56, z + s * 0.66), (0.34, 1.06, 0.03), BOIS_CLAIR)
    for r in range(4):
        B(m, (x, 0.05 + r * 0.33, z), (0.34, 0.03, 1.32), BOIS)
        if r < 3:
            for k in range(4):
                if (r, k) == (1, 2):
                    continue            # une paire est sortie : c'est Abel qui l'a aux pieds
                for d in (-0.055, 0.055):
                    S(m, (x + 0.04, 0.105 + r * 0.33, z - 0.48 + k * 0.32 + d), (0.12, 0.04, 0.045), CHARENTAISES[(k + r) % 4], 7, 4)
    B(m, (x - 0.12, 1.50, z), (0.03, 0.44, 1.20), CREME, 0.01)
    B(m, (x - 0.13, 1.50, z), (0.03, 0.52, 1.28), ROUGE_FONCE, 0.01)
    # Le casier aux boules, au fond à droite : chacune a son nom.
    x, z = 6.12, -1.85
    B(m, (x + 0.15, 0.78, z), (0.04, 1.50, 1.04), BOIS)
    for s in (-1, 0, 1):
        B(m, (x, 0.78, z + s * 0.50), (0.34, 1.50, 0.03), BOIS)
    for r in range(4):
        B(m, (x, 0.05 + r * 0.48, z), (0.34, 0.03, 1.02), BOIS)
    for r in range(3):
        for k in range(2):
            if (r, k) != (0, 1):
                boule_fort(m, x - 0.02, 0.07 + r * 0.48, z - 0.25 + k * 0.50, (0x5A3E2E, 0x7A4A32, 0x3E2E2A)[(r + k) % 3], math.pi / 2)
            B(m, (x - 0.172, 0.40 + r * 0.48, z - 0.25 + k * 0.50), (0.006, 0.05, 0.20), CREME)
    # L'ardoise des points, sur le dernier poteau.
    B(m, (5.86, 1.55, 2.655), (0.66, 0.86, 0.03), BOIS)
    B(m, (5.86, 1.55, 2.672), (0.58, 0.78, 0.012), TABLEAU)
    B(m, (5.86, 1.74, 2.680), (0.52, 0.008, 0.004), BLANC)
    for col, n in ((-0.17, 9), (0.0, 9), (0.17, 0)):
        for k in range(n):
            B(m, (5.86 + col - 0.045 + (k % 5) * 0.022, 1.60 - (k // 5) * 0.14, 2.680), (0.007, 0.09, 0.004), BLANC)
    # La table de la fillette : une bouteille d'Anjou, trois verres.
    x, z = -2.45, -2.20
    T(m, (x, 0, z), (x, 0.03, z), 0.20, 0.17, FER, 10)
    T(m, (x, 0.03, z), (x, 0.70, z), 0.025, 0.025, FER, 6)
    T(m, (x, 0.70, z), (x, 0.735, z), 0.33, 0.33, BOIS_CLAIR, 12)
    bouteille(m, x - 0.05, 0.735, z - 0.06, VERT)
    for dx, dz, vin in ((0.14, 0.05, VIN), (0.02, 0.17, VIN), (-0.17, 0.10, None)):
        verre(m, x + dx, 0.735, z + dz, vin)
    # Sur le jeu : le maître, trois boules qui l'entourent, et celle de Gustave, restée en route.
    S(m, (4.30, 0.068 + 0.036, zc + 0.10), (0.036, 0.036, 0.036), CREME, 8, 6)
    boule_fort(m, 3.92, 0.068, zc - 0.22, 0x5A3E2E, 0.5)
    boule_fort(m, 4.58, 0.072, zc + 0.40, 0x7A4A32, -0.9)
    boule_fort(m, 3.30, 0.068, zc + 0.16, 0x3E2E2A, 0.2)
    boule_fort(m, 0.35, 0.115, zc + 1.02, 0x8A5A3A, 1.2)
    return m


# --- Le bord de Loire : la guinguette de Suzon ----------------------------------------------------------------

def buvette():
    """La buvette de Suzon : le comptoir vers +Z, posé sur trois barriques, Suzon derrière. Une rame est clouée
    au-dessus du fronton ; personne ne sait plus à qui elle était."""
    m = Modele()
    B(m, (0, 0.01, -0.15), (3.5, 0.07, 2.5), BOIS, 0.01)
    # Le fond et les deux joues : des planches crème, un soubassement vert.
    B(m, (0, 1.25, -1.30), (3.3, 2.40, 0.07), CREME)
    B(m, (0, 0.50, -1.29), (3.32, 0.92, 0.08), VERT)
    for s in (-1, 1):
        B(m, (s * 1.62, 1.25, -0.75), (0.07, 2.40, 1.10), CREME)
        B(m, (s * 1.62, 0.50, -0.75), (0.08, 0.92, 1.12), VERT)
        B(m, (s * 1.62, 1.25, 1.00), (0.11, 2.40, 0.11), VERT_FONCE)
    for k in range(8):
        B(m, (-1.44 + k * 0.41, 1.25, -1.262), (0.015, 2.38, 0.012), 0xD9CFB6)
    # Le comptoir sur ses barriques.
    for x in (-1.15, 0.0, 1.15):
        tonneau(m, x, 0.04, 0.80, 0.94)
    B(m, (0, 1.01, 0.80), (3.36, 0.07, 0.62), BOIS_CLAIR, 0.015)
    bouteille(m, -1.30, 1.045, 0.72, VERT)
    bouteille(m, -1.14, 1.045, 0.88, VIN)
    for k, vin in enumerate((VIN, AMBRE, None, AMBRE)):
        verre(m, -0.78 + k * 0.17, 1.045, 0.95 - (k % 2) * 0.10, vin)
    # La friture, dans son cornet de papier, et l'ardoise du jour.
    T(m, (0.55, 1.045, 0.86), (0.55, 1.20, 0.86), 0.035, 0.085, BLANC, 8)
    for k in range(6):
        a = k * 1.1
        T(m, (0.55 + 0.04 * math.cos(a), 1.17, 0.86 + 0.04 * math.sin(a)), (0.55 + 0.07 * math.cos(a), 1.27, 0.86 + 0.07 * math.sin(a)), 0.011, 0.008, AMBRE, 4)
    incline(m, (1.22, 1.20, 0.86), (0.36, 0.30, 0.02), TABLEAU, (1, 0, 0), -0.25)
    incline(m, (1.22, 1.20, 0.855), (0.40, 0.34, 0.02), BOIS, (1, 0, 0), -0.25)
    # Deux étagères de bouteilles, au fond.
    for r, y in enumerate((1.42, 1.84)):
        B(m, (0, y, -1.17), (2.7, 0.035, 0.20), BOIS)
        for k in range(9):
            bouteille(m, -1.14 + k * 0.285, y + 0.018, -1.17, (VERT, VIN, AMBRE, BLEU_CLAIR, VERT_FONCE)[(k * 2 + r) % 5], 0.95 + 0.1 * ((k + r) % 2))
    # Le toit, l'auvent rayé, le fronton et la rame.
    B(m, (0, 2.50, -0.15), (3.7, 0.09, 2.7), VERT_FONCE, 0.02)
    rayures(m, -1.80, 2.42, 1.15, 3.6, 10, 0.80, VERT, CREME)
    B(m, (0, 2.88, 1.085), (2.9, 0.50, 0.07), CREME, 0.02)
    B(m, (0, 2.88, 1.07), (3.0, 0.60, 0.07), ROUGE_FONCE, 0.02)
    T(m, (-1.55, 3.27, 1.10), (0.78, 3.27, 1.10), 0.024, 0.028, BOIS_CLAIR, 6)
    T(m, (-1.60, 3.27, 1.10), (-1.36, 3.27, 1.10), 0.032, 0.032, BOIS, 6)
    B(m, (1.16, 3.27, 1.10), (0.82, 0.17, 0.026), BLEU, 0.03)
    B(m, (1.47, 3.27, 1.10), (0.14, 0.174, 0.030), BLANC, 0.01)
    for x in (-0.9, 0.5):
        B(m, (x, 3.20, 1.10), (0.04, 0.12, 0.05), FER)
    guirlande(m, (-1.72, 2.30, 2.02), (1.72, 2.30, 2.02), 7, 0.10, 0, 0.8)
    return m


def piste():
    """La piste de danse : un plancher posé sur l'herbe, quatre mâts, des lampions tout autour et en croix. C'est là
    que Léon danse, avec quelqu'un qui n'est pas venu."""
    m = Modele()
    for k in range(10):
        B(m, (-2.07 + k * 0.46, 0.015, 0), (0.455, 0.05, 4.6), BOIS if k % 2 == 0 else BOIS_CLAIR)
    for s in (-1, 1):
        B(m, (0, 0.02, s * 2.33), (4.72, 0.06, 0.08), BOIS_FONCE)
        B(m, (s * 2.33, 0.02, 0), (0.08, 0.06, 4.72), BOIS_FONCE)
    mats = [(-2.45, -2.45), (2.45, -2.45), (2.45, 2.45), (-2.45, 2.45)]
    for x, z in mats:
        T(m, (x, 0, z), (x, 0.10, z), 0.11, 0.09, VERT_FONCE, 8)
        T(m, (x, 0.10, z), (x, 3.25, z), 0.045, 0.035, CREME, 8)
        S(m, (x, 3.29, z), (0.06, 0.06, 0.06), DORE, 8, 5)
    for k in range(4):
        a, b = mats[k], mats[(k + 1) % 4]
        guirlande(m, (a[0], 3.20, a[1]), (b[0], 3.20, b[1]), 6, 0.36, k)
    guirlande(m, (mats[0][0], 3.20, mats[0][1]), (mats[2][0], 3.20, mats[2][1]), 8, 0.48, 1)
    guirlande(m, (mats[1][0], 3.20, mats[1][1]), (mats[3][0], 3.20, mats[3][1]), 8, 0.48, 3)
    return m


def gueridon():
    """Un guéridon de guinguette, sa nappe à carreaux, sa carafe, deux verres et deux chaises vertes."""
    m = Modele()
    T(m, (0, 0, 0), (0, 0.03, 0), 0.24, 0.20, FER, 10)
    T(m, (0, 0.03, 0), (0, 0.70, 0), 0.028, 0.028, FER, 6)
    T(m, (0, 0.70, 0), (0, 0.735, 0), 0.40, 0.40, BLANC, 14)
    for i in range(-2, 3):
        for j in range(-2, 3):
            if (i + j) % 2 == 0 and i * i + j * j <= 5:
                B(m, (i * 0.13, 0.7365, j * 0.13), (0.13, 0.004, 0.13), ROUGE)
    T(m, (0.02, 0.737, -0.04), (0.02, 0.86, -0.04), 0.05, 0.062, BLEU_CLAIR, 8)
    T(m, (0.02, 0.86, -0.04), (0.02, 0.93, -0.04), 0.062, 0.030, BLEU_CLAIR, 8)
    verre(m, -0.17, 0.737, 0.10, VIN)
    verre(m, 0.20, 0.737, 0.08)
    chaise_bistrot(m, -0.66, 0.10, math.pi / 2, VERT)
    chaise_bistrot(m, 0.60, -0.26, -1.17, VERT)
    return m


def chaise_verte():
    """La chaise verte de la guinguette : elle a un pied qui pense à autre chose. On a glissé un sous-bock dessous."""
    m = Modele()
    avant = set(m.bm.verts)
    chaise_bistrot(m, 0, 0, 0.0, VERT_CLAIR, VERT)
    penche(m, avant, (0.17, 0, 0.17), (0, 0, 1), 0.075)
    penche(m, avant, (0.17, 0, 0.17), (1, 0, 0), -0.05)
    T(m, (-0.17, 0.0, -0.17), (-0.17, 0.012, -0.17), 0.05, 0.05, CREME, 8)
    return m


def portique():
    """L'entrée de la guinguette, côté chemin : deux mâts, une banderole de bois (le jeu y écrit le nom), des lampions."""
    m = Modele()
    for s in (-1, 1):
        T(m, (s * 2.2, 0, 0), (s * 2.2, 0.12, 0), 0.12, 0.10, VERT_FONCE, 8)
        T(m, (s * 2.2, 0.12, 0), (s * 2.2, 3.55, 0), 0.05, 0.04, CREME, 8)
        S(m, (s * 2.2, 3.60, 0), (0.07, 0.07, 0.07), DORE, 8, 5)
        # Un fanion à chaque mât.
        B(m, (s * 2.2 + 0.16, 3.42, 0), (0.30, 0.18, 0.012), ROUGE if s < 0 else BLEU)
    B(m, (0, 2.98, 0), (4.0, 0.62, 0.06), CREME, 0.02)
    B(m, (0, 2.98, 0), (4.12, 0.74, 0.04), VERT, 0.02)
    guirlande(m, (-2.2, 2.58, 0), (2.2, 2.58, 0), 9, 0.22, 2, 0.85)
    return m


# --- La Roseraie : le marché -------------------------------------------------------------------------------

def etal():
    """L'étal de Sélim : la marchandise penchée vers le client (+Z), les oranges en pyramide, la balance qu'il accuse."""
    m = Modele()
    # Deux tréteaux, un plateau, une jupe de toile.
    B(m, (0, 0.80, 0), (2.7, 0.05, 1.0), BOIS_CLAIR, 0.01)
    for x in (-1.05, 1.05):
        for s in (-1, 1):
            T(m, (x, 0.78, 0), (x, 0.0, s * 0.42), 0.022, 0.022, BOIS, 5)
        B(m, (x, 0.40, 0), (0.04, 0.04, 0.46), BOIS)
    for k in range(9):
        B(m, (-1.20 + k * 0.30, 0.52, 0.505), (0.30, 0.52, 0.012), ORANGE if k % 2 == 0 else BLANC)
    # Les cagettes de devant, penchées ; celles de derrière, sur un rehaut.
    cagette(m, -0.98, 0.83, 0.20, 0.50, 0.42, 0.10, (0xD0423E, 0xD95A48), (4, 3), 0.055, BOIS_CLAIR, 0.24)       # les pommes
    cagette(m, -0.44, 0.83, 0.20, 0.50, 0.42, 0.10, (PECHE, 0xEE8E6A), (4, 3), 0.055, BOIS_CLAIR, 0.24)            # les pêches
    cagette(m, 0.10, 0.83, 0.20, 0.50, 0.42, 0.10, (0xE9D45A, 0xF0DC6A), (4, 3), 0.050, BOIS_CLAIR, 0.24)          # les citrons
    B(m, (-0.17, 0.93, -0.27), (2.20, 0.20, 0.42), BOIS)
    cagette(m, -0.98, 1.03, -0.27, 0.50, 0.40, 0.10, (0x7DB58A, 0x6AA878), (3, 2), 0.085, BOIS_CLAIR, 0.14)         # les salades
    cagette(m, -0.44, 1.03, -0.27, 0.50, 0.40, 0.10, (0xD0423E, 0xC23A3A), (5, 3), 0.045, BOIS_CLAIR, 0.14)         # les tomates
    cagette(m, 0.10, 1.03, -0.27, 0.50, 0.40, 0.10, (0x6A4A8A, 0x7A5A9A), (5, 4), 0.036, BOIS_CLAIR, 0.14)          # les prunes
    for k in range(5):                     # les bananes, en régime sur le rehaut
        a = -0.5 + k * 0.25
        fil(m, [(0.52 + 0.10 * math.sin(a), 1.035, -0.36 + k * 0.05), (0.52 + 0.19 * math.sin(a), 1.075, -0.26 + k * 0.05),
                (0.52 + 0.21 * math.sin(a), 1.065, -0.15 + k * 0.05)], 0.019, 0xE9D45A, 5)
    for x, z in ((-0.98, 0.42), (-0.44, 0.42), (0.10, 0.42), (-0.98, -0.06), (-0.44, -0.06), (0.10, -0.06)):
        ardoisette(m, x + 0.16, 0.86 if z > 0 else 1.06, z)
    # La pyramide d'oranges : une par une, et si une tombe il recommence tout.
    for etage, n in enumerate((4, 3, 2, 1)):
        for i in range(n):
            for j in range(n):
                S(m, (0.95 + (i - (n - 1) / 2) * 0.118, 0.885 + etage * 0.094, 0.18 + (j - (n - 1) / 2) * 0.118), (0.059, 0.057, 0.059), ORANGE, 6, 4)
    # La balance : un socle, un fléau, deux plateaux.
    x, z = 0.95, -0.30
    B(m, (x, 0.865, z), (0.34, 0.08, 0.16), 0x3E6FB8, 0.015)
    T(m, (x, 0.90, z), (x, 1.00, z), 0.016, 0.016, DORE, 6)
    B(m, (x, 1.00, z), (0.36, 0.018, 0.03), DORE)
    for s, bas in ((-1, 0.012), (1, -0.012)):
        T(m, (x + s * 0.16, 1.00 - s * 0.012, z), (x + s * 0.16, 1.05 + bas, z), 0.006, 0.006, DORE, 4)
        T(m, (x + s * 0.16, 1.05 + bas, z), (x + s * 0.16, 1.062 + bas, z), 0.085, 0.095, DORE, 10)
    S(m, (x - 0.16, 1.105, z), (0.05, 0.048, 0.05), PECHE, 6, 4)
    # Le toit de toile : quatre piquets, des bandes orange et blanches.
    for sx in (-1, 1):
        T(m, (sx * 1.38, 0, -0.52), (sx * 1.38, 2.42, -0.52), 0.022, 0.022, ALU, 6)
        T(m, (sx * 1.38, 0, 0.52), (sx * 1.38, 2.12, 0.52), 0.022, 0.022, ALU, 6)
    avant = set(m.bm.verts)
    for k in range(10):
        c = ORANGE if k % 2 == 0 else BLANC
        B(m, (-1.305 + k * 0.29, 2.44, 0.10), (0.29, 0.03, 1.50), c)
        B(m, (-1.305 + k * 0.29, 2.36, 0.85), (0.29, 0.16, 0.02), c)
    penche(m, avant, (0, 2.44, -0.52), (1, 0, 0), 0.27)
    return m


def rotissoire():
    """La rôtissoire de Lulu : cinq broches de poulets derrière la vitre (+Z), les pommes de terre dessous, dans le
    jus. Le fond du four brille : la nuit, on la voit de loin."""
    m = Modele()
    # La remorque : un châssis, deux roues, une béquille.
    B(m, (0, 0.50, 0), (2.3, 0.10, 0.90), 0x8B909C, 0.02)
    for s in (-1, 1):
        T(m, (s * 0.80, 0.26, -0.50), (s * 0.80, 0.26, -0.38), 0.26, 0.26, NOIR, 12)
        T(m, (s * 0.80, 0.26, 0.38), (s * 0.80, 0.26, 0.50), 0.26, 0.26, NOIR, 12)
        T(m, (s * 0.80, 0.26, -0.51), (s * 0.80, 0.26, 0.51), 0.10, 0.10, ALU, 8)
        T(m, (s * 1.10, 0.0, 0.36), (s * 1.10, 0.46, 0.36), 0.025, 0.025, FER, 5)
    # Le four : un caisson rouge, le fond qui rougeoie, la vitre en trois montants.
    B(m, (0, 1.22, -0.36), (2.2, 1.34, 0.10), ROUGE_FONCE)
    B(m, (0, 1.22, -0.30), (2.04, 1.20, 0.02), DORE)
    for s in (-1, 1):
        B(m, (s * 1.06, 1.22, 0), (0.10, 1.34, 0.82), ROUGE_FONCE)
    B(m, (0, 1.93, 0), (2.3, 0.10, 0.90), ROUGE_FONCE, 0.02)
    B(m, (0, 0.60, 0.20), (2.04, 0.08, 0.50), FER)
    for x in (-1.0, -0.34, 0.34, 1.0):
        B(m, (x, 1.24, 0.41), (0.035, 1.30, 0.035), ALU)
    B(m, (0, 1.87, 0.41), (2.06, 0.05, 0.035), ALU)
    B(m, (0, 0.62, 0.41), (2.06, 0.05, 0.035), ALU)
    # Cinq broches, six poulets chacune ; dessous, les pommes de terre.
    for r in range(5):
        y = 0.86 + r * 0.215
        z = -0.12 + (r % 2) * 0.16
        T(m, (-1.02, y, z), (1.02, y, z), 0.008, 0.008, FER, 4)
        for k in range(6):
            x = -0.82 + k * 0.328 + (r % 2) * 0.05
            c = (0xC98A3C, 0xB87A30, 0xD49A48)[(k + r) % 3]
            S(m, (x, y, z), (0.105, 0.078, 0.085), c, 8, 5)
            for s in (-1, 1):
                S(m, (x + s * 0.06, y - 0.045, z + 0.055), (0.032, 0.045, 0.03), c, 5, 3)
    for k in range(34):
        S(m, (-0.92 + (k % 17) * 0.115, 0.665 + 0.012 * (k % 3), 0.10 + (k // 17) * 0.16 + 0.03 * (k % 2)), (0.05, 0.036, 0.042), (0xE0B45A, 0xD0A04A)[k % 2], 5, 3)
    # Le comptoir : une tablette, les sacs de papier, la caisse.
    B(m, (0, 1.02, 0.62), (2.2, 0.04, 0.34), BOIS_CLAIR, 0.01)
    for s in (-1, 1):
        incline(m, (s * 0.95, 0.88, 0.58), (0.03, 0.34, 0.03), FER, (1, 0, 0), 0.75)
    for k in range(5):
        B(m, (-0.78 + k * 0.012, 1.045 + k * 0.012, 0.64), (0.22, 0.012, 0.26), 0xE6D8B8)
    B(m, (0.80, 1.10, 0.66), (0.26, 0.12, 0.20), 0x56668A, 0.015)
    # La cheminée, la bouteille de gaz, et l'auvent bleu.
    T(m, (0.82, 1.98, -0.22), (0.82, 2.72, -0.22), 0.06, 0.06, ALU, 8)
    T(m, (0.82, 2.72, -0.22), (0.82, 2.80, -0.22), 0.11, 0.06, ALU, 8)
    T(m, (-1.48, 0, -0.10), (-1.48, 0.52, -0.10), 0.15, 0.15, 0x3E6FB8, 10)
    S(m, (-1.48, 0.52, -0.10), (0.15, 0.09, 0.15), 0x3E6FB8, 10, 4)
    T(m, (-1.48, 0.58, -0.10), (-1.48, 0.68, -0.10), 0.05, 0.05, FER, 6)
    rayures(m, -1.20, 2.00, 0.40, 2.4, 8, 0.85, BLEU, BLANC, 0.15, 0.30)
    B(m, (0, 2.27, 0.42), (1.9, 0.40, 0.05), CREME, 0.02)
    B(m, (0, 2.27, 0.41), (2.0, 0.50, 0.05), BLEU_FONCE, 0.02)
    return m


# --- Les Ponts-de-Cé : la planche de Basile ---------------------------------------------------------------

def planche():
    """La planche de Basile : des légumes, une ardoise, et la boîte en fer où l'on paie. Personne ne surveille."""
    m = Modele()
    B(m, (0, 0.76, 0), (2.1, 0.045, 0.55), BOIS, 0.008)
    for x in (-0.80, 0.80):
        for s in (-1, 1):
            T(m, (x, 0.74, 0), (x + 0.04 * s, 0.0, s * 0.30), 0.02, 0.02, BOIS_FONCE, 5)
        B(m, (x, 0.36, 0), (0.035, 0.035, 0.32), BOIS_FONCE)
    cagette(m, -0.72, 0.785, 0.0, 0.46, 0.40, 0.11, (0x7DB58A, 0x8FC59A, 0x6AA878), (3, 2), 0.085)          # les salades
    # Les radis, en bottes : le rouge devant, les fanes derrière.
    for k in range(4):
        x = -0.30 + k * 0.105
        for j in range(3):
            S(m, (x + (j - 1) * 0.022, 0.80, 0.14 - j * 0.004), (0.017, 0.015, 0.024), (0xD0423E, 0xE0607A)[(k + j) % 2], 5, 3)
        S(m, (x, 0.805, 0.03), (0.04, 0.018, 0.085), 0x4F8A5A, 6, 3)
    # Les poireaux et les carottes, couchés.
    for k in range(4):
        T(m, (-0.42, 0.80, -0.20 + k * 0.045), (-0.22, 0.80, -0.19 + k * 0.045), 0.017, 0.015, BLANC, 5)
        T(m, (-0.22, 0.80, -0.19 + k * 0.045), (-0.02, 0.805, -0.21 + k * 0.06), 0.015, 0.024, 0x4F8A5A, 5)
    for k in range(6):
        T(m, (0.16 + k * 0.045, 0.80, 0.16), (0.17 + k * 0.045, 0.798, -0.02), 0.020, 0.006, ORANGE, 5)
        S(m, (0.16 + k * 0.045, 0.805, 0.20), (0.02, 0.012, 0.045), 0x4F8A5A, 5, 3)
    # Trois pots de miel : ses abeilles travaillent aussi.
    for k in range(3):
        T(m, (0.20 + k * 0.085, 0.783, -0.17), (0.20 + k * 0.085, 0.86, -0.17), 0.032, 0.032, AMBRE, 8)
        T(m, (0.20 + k * 0.085, 0.86, -0.17), (0.20 + k * 0.085, 0.875, -0.17), 0.034, 0.034, CREME, 8)
    # La boîte en fer, sa fente, son couvercle cabossé.
    B(m, (0.74, 0.845, 0.04), (0.24, 0.13, 0.17), 0x3E6FB8, 0.012)
    B(m, (0.74, 0.918, 0.04), (0.25, 0.022, 0.18), 0xC9A23C, 0.008)
    B(m, (0.74, 0.931, 0.04), (0.09, 0.003, 0.012), NOIR)
    B(m, (0.74, 0.845, 0.127), (0.15, 0.07, 0.004), CREME)
    # L'ardoise, appuyée contre un tréteau, côté route.
    incline(m, (0.0, 0.36, 0.33), (0.62, 0.46, 0.02), TABLEAU, (1, 0, 0), -0.22)
    incline(m, (0.0, 0.36, 0.325), (0.68, 0.52, 0.02), BOIS_CLAIR, (1, 0, 0), -0.22)
    return m


# --- La rue de Strasbourg : le chantier de Bébert ---------------------------------------------------------

def barriere(m, x, z, angle, large=1.30):
    """Une barrière de chantier : deux pieds, deux lisses rouges et blanches."""
    def faire():
        for s in (-1, 1):
            T(m, (s * large * 0.44, 0.0, 0), (s * large * 0.44, 1.02, 0), 0.018, 0.018, 0x8B909C, 5)
            B(m, (s * large * 0.44, 0.02, 0), (0.06, 0.04, 0.44), 0x8B909C)
        for y in (0.92, 0.56):
            for k in range(6):
                B(m, ((k - 2.5) * large / 6, y, 0), (large / 6, 0.14, 0.022), ROUGE if k % 2 == 0 else BLANC)
    groupe(m, faire, (x, 0, z), angle)


def cone(m, x, z, couche=0.0):
    """Un cône de chantier ; `couche` : il est tombé, dans cette direction."""
    def faire():
        B(m, (0, 0.012, 0), (0.30, 0.024, 0.30), ORANGE, 0.01)
        T(m, (0, 0.02, 0), (0, 0.20, 0), 0.115, 0.078, ORANGE, 8)
        T(m, (0, 0.20, 0), (0, 0.32, 0), 0.078, 0.053, BLANC, 8)
        T(m, (0, 0.32, 0), (0, 0.50, 0), 0.053, 0.018, ORANGE, 8)
    avant = set(m.bm.verts)
    faire()
    if couche:
        penche(m, avant, (0, 0.12, 0), (1, 0, 0), math.pi / 2 - 0.25)
        penche(m, avant, (0, 0, 0), (0, 1, 0), couche)
    d = Vector(g((x, 0, z)))
    for v in m.bm.verts:
        if v not in avant:
            v.co += d


def chantier():
    """Le chantier de Bébert : un trou, quatre tuyaux dont aucun n'est sur le plan, un tas de terre, onze cônes. Le
    côté +Z regarde le trottoir : c'est là que se tient le public."""
    m = Modele()
    # Le trou : trois rectangles de plus en plus sombres, et la terre retournée autour.
    B(m, (0.2, 0.012, 0.0), (2.9, 0.03, 1.9), TERRE)
    B(m, (0.2, 0.016, 0.0), (2.5, 0.03, 1.5), TERRE_FONCEE)
    B(m, (0.2, 0.020, 0.0), (2.2, 0.03, 1.2), 0x3E3026)
    B(m, (0.2, 0.024, 0.0), (1.9, 0.03, 0.9), TROU)
    for k in range(14):
        a = k * math.tau / 14
        S(m, (0.2 + 1.50 * math.cos(a), 0.03, 1.0 * math.sin(a)), (0.30 + 0.08 * (k % 3), 0.09 + 0.03 * (k % 2), 0.24), TERRE, 6, 3)
    # Les quatre tuyaux : la terre cuite, le jaune du gaz, le bleu de l'eau, et le gris que personne ne connaît.
    T(m, (-0.72, 0.045, -0.50), (1.12, 0.045, 0.50), 0.085, 0.085, 0xC96A3F, 8)
    T(m, (-0.60, 0.06, 0.52), (0.95, 0.06, -0.52), 0.035, 0.035, 0xE9D45A, 6)
    T(m, (-0.78, 0.05, 0.12), (1.18, 0.05, -0.08), 0.045, 0.045, 0x3E6FB8, 6)
    T(m, (0.30, 0.04, -0.55), (0.02, 0.04, 0.55), 0.06, 0.06, 0x8B909C, 6)
    # L'échelle qui sort du trou.
    for s in (-1, 1):
        T(m, (1.00 + s * 0.17, 0.02, 0.10), (1.00 + s * 0.17, 1.25, -0.22), 0.018, 0.018, ALU, 5)
    for k in range(4):
        t = 0.18 + k * 0.22
        T(m, (0.83, 0.02 + 1.23 * t, 0.10 - 0.32 * t), (1.17, 0.02 + 1.23 * t, 0.10 - 0.32 * t), 0.012, 0.012, ALU, 4)
    # Le tas de terre, la pelle plantée dedans, la brouette.
    S(m, (-1.35, 0.0, -0.95), (0.80, 0.55, 0.62), TERRE, 9, 5)
    S(m, (-0.80, 0.0, -1.20), (0.50, 0.33, 0.42), TERRE_FONCEE, 8, 4)
    T(m, (-1.30, 0.45, -0.90), (-1.08, 1.37, -0.76), 0.017, 0.017, BOIS_CLAIR, 5)
    incline(m, (-1.33, 0.41, -0.92), (0.20, 0.26, 0.02), 0x8B909C, (0, 0, 1), -0.23)
    B(m, (-1.06, 1.39, -0.75), (0.12, 0.03, 0.03), BOIS)

    def brouette():
        incline(m, (0, 0.46, 0), (0.62, 0.26, 0.52), 0x4F8A5A, (0, 0, 1), 0.10, 0.04)
        S(m, (0, 0.58, 0), (0.27, 0.12, 0.22), TERRE, 7, 3)
        T(m, (0.44, 0.17, -0.05), (0.44, 0.17, 0.05), 0.17, 0.17, NOIR, 10)
        for s in (-1, 1):
            T(m, (0.44, 0.17, s * 0.06), (-0.80, 0.56, s * 0.25), 0.015, 0.015, FER, 4)
            T(m, (-0.35, 0.0, s * 0.20), (-0.30, 0.40, s * 0.20), 0.013, 0.013, FER, 4)
    groupe(m, brouette, (1.55, 0, -1.25), -0.4)
    # Les barrières : un rectangle fermé, sauf du côté du public, où deux se chevauchent.
    for k in range(4):
        barriere(m, -1.95 + k * 1.32, -2.02, 0.0)
        barriere(m, -1.95 + k * 1.32, 1.52, 0.0 if k != 2 else 0.10)
    for k in range(3):
        barriere(m, -2.62, -1.42 + k * 1.24, math.pi / 2 + (0.08 if k == 1 else 0.0))
        barriere(m, 2.66, -1.42 + k * 1.24, math.pi / 2)
    # Onze cônes : il les a comptés.
    for x, z, couche in ((-2.9, 2.2, 0), (-1.7, 2.35, 0), (-0.4, 2.25, 0), (0.9, 2.4, 0), (2.2, 2.25, 0), (3.1, 2.3, 0.8), (3.2, 0.6, 0),
                         (3.15, -1.0, 0), (-3.1, 0.4, 0), (-3.05, -1.3, 2.4), (0.6, -2.5, 0)):
        cone(m, x, z, couche)
    # Le panneau, et la planche où le plan est punaisé.
    T(m, (-2.30, 0, 2.05), (-2.30, 1.55, 2.05), 0.022, 0.022, 0x8B909C, 5)
    pan(m, (-2.72, 1.50, 2.08), (-1.88, 1.50, 2.08), (-2.30, 2.22, 2.08), ROUGE)
    pan(m, (-2.60, 1.565, 2.086), (-2.00, 1.565, 2.086), (-2.30, 2.08, 2.086), 0xE9D45A)
    B(m, (-2.30, 1.80, 2.09), (0.05, 0.17, 0.004), NOIR)
    B(m, (-2.30, 1.655, 2.09), (0.05, 0.05, 0.004), NOIR)
    B(m, (-2.30, 1.26, 2.08), (0.86, 0.34, 0.02), 0xE9D45A, 0.01)
    for s in (-1, 1):
        T(m, (1.75 + s * 0.42, 0, 2.02), (1.75 + s * 0.42, 1.36, 1.92), 0.02, 0.02, BOIS, 5)
    incline(m, (1.75, 1.05, 1.99), (1.02, 0.72, 0.03), BOIS_CLAIR, (1, 0, 0), -0.08)
    incline(m, (1.75, 1.06, 2.01), (0.88, 0.60, 0.012), BLANC, (1, 0, 0), -0.08)
    for k, (c, dy) in enumerate(((0x3E6FB8, 0.16), (0xD0423E, 0.02), (0x3E6FB8, -0.12), (NOIR, -0.20))):
        incline(m, (1.75 + (k - 1.5) * 0.04, 1.06 + dy, 2.02), (0.70 - k * 0.10, 0.012, 0.004), c, (1, 0, 0), -0.08)
    return m


# --- La Roche de Mûrs : le chevalet de Camille ------------------------------------------------------------

def chevalet():
    """Le chevalet de Camille : la toile regarde le peintre (-Z), la vue est derrière. Le tiers de droite est encore
    blanc : la lumière a bougé. À ses pieds, la boîte de couleurs, et quelques-unes des mille quatre cents autres."""
    m = Modele()
    for s in (-1, 1):
        T(m, (s * 0.36, 0, -0.10), (s * 0.06, 1.72, 0.10), 0.020, 0.018, BOIS, 5)
    T(m, (0, 0, 0.55), (0, 1.70, 0.10), 0.020, 0.018, BOIS, 5)
    B(m, (0, 0.78, -0.045), (0.74, 0.05, 0.07), BOIS)
    # La toile, penchée en arrière : le ciel, les coteaux, le Louet, la rive, et le blanc.
    avant = set(m.bm.verts)
    B(m, (0, 1.115, 0.0), (0.80, 0.62, 0.025), CREME)
    for y, h, c in ((1.33, 0.19, 0xA8CBEE), (1.185, 0.10, 0x9BC38A), (1.085, 0.10, 0x6FA0CC), (0.925, 0.22, 0x7DB58A)):
        B(m, (-0.13, y, -0.014), (0.52, h, 0.004), c)
    S(m, (-0.27, 1.35, -0.018), (0.035, 0.035, 0.003), 0xF6E27A, 8, 3)
    S(m, (-0.05, 1.31, -0.018), (0.10, 0.03, 0.003), BLANC, 8, 3)
    for k in range(3):
        S(m, (-0.30 + k * 0.13, 1.19, -0.018), (0.05, 0.04, 0.003), 0x5E9A6E, 6, 3)
    penche(m, avant, (0, 0.80, 0.0), (1, 0, 0), 0.16)
    # Le tabouret, la boîte ouverte, le pot de pinceaux.
    x, z = -0.62, -0.42
    for k in range(3):
        a = k * math.tau / 3 + 0.4
        T(m, (x + 0.16 * math.cos(a), 0, z + 0.16 * math.sin(a)), (x + 0.07 * math.cos(a), 0.44, z + 0.07 * math.sin(a)), 0.016, 0.016, BOIS_FONCE, 5)
    T(m, (x, 0.44, z), (x, 0.475, z), 0.16, 0.16, BOIS, 10)
    B(m, (x, 0.505, z), (0.26, 0.05, 0.18), BOIS_CLAIR, 0.006)
    incline(m, (x, 0.60, z - 0.105), (0.26, 0.17, 0.015), BOIS_CLAIR, (1, 0, 0), 0.25)
    for k, c in enumerate((0xD0423E, 0xE9D45A, 0x3E6FB8, 0x4F8A5A, BLANC, 0x6A4A8A)):
        T(m, (x - 0.095 + k * 0.038, 0.532, z - 0.03), (x - 0.095 + k * 0.038, 0.536, z + 0.05), 0.012, 0.012, c, 5)
    T(m, (0.50, 0, -0.38), (0.50, 0.13, -0.38), 0.05, 0.055, BLEU_CLAIR, 8)
    for k in range(4):
        T(m, (0.50, 0.10, -0.38), (0.47 + k * 0.022, 0.30, -0.40 + k * 0.012), 0.005, 0.005, BOIS_CLAIR, 3)
    # Les autres : trois toiles appuyées contre le pied, la même vue, pas finies non plus.
    for k in range(3):
        avant = set(m.bm.verts)
        B(m, (0, 0.24, 0), (0.56, 0.44, 0.02), CREME)
        B(m, (-0.08, 0.37, -0.012), (0.36, 0.14, 0.004), (0xA8CBEE, 0xF2C0A0, 0xB8B8C8)[k])
        B(m, (-0.08, 0.20, -0.012), (0.36, 0.16, 0.004), (0x7DB58A, 0x8FA86A, 0x6A8A7A)[k])
        penche(m, avant, (0, 0, 0), (1, 0, 0), 0.30)
        penche(m, avant, (0, 0, 0), (0, 1, 0), 0.25 * (k - 1))
        d = Vector(g((0.62 + k * 0.05, 0, 0.18 + k * 0.07)))
        for v in m.bm.verts:
            if v not in avant:
                v.co += d
    return m


# --- Les Justices : le brasero de Justin ------------------------------------------------------------------

def brasero():
    """Le brasero de Justin : un vieux fût sur trois pieds, la poêle percée, les marrons, et le grand parapluie qui
    protège le feu. La braise se voit par la porte : elle brille la nuit."""
    m = Modele()
    for k in range(3):
        a = k * math.tau / 3 + 0.5
        T(m, (0.30 * math.cos(a), 0, 0.30 * math.sin(a)), (0.22 * math.cos(a), 0.30, 0.22 * math.sin(a)), 0.022, 0.022, FER, 5)
    T(m, (0, 0.28, 0), (0, 0.90, 0), 0.30, 0.30, 0x4A4E58, 12)
    for y in (0.34, 0.60, 0.86):
        T(m, (0, y - 0.015, 0), (0, y + 0.015, 0), 0.308, 0.308, FER, 12)
    # La porte ouverte et la braise : deux teintes, celles qui brillent.
    B(m, (0, 0.50, 0.295), (0.26, 0.20, 0.03), NOIR)
    B(m, (0, 0.47, 0.305), (0.22, 0.10, 0.02), DORE)
    for k in range(5):
        S(m, (-0.08 + k * 0.04, 0.50 + 0.02 * (k % 2), 0.315), (0.028, 0.032, 0.012), JAUNE if k % 2 else ROUGE, 5, 3)
    incline(m, (0.19, 0.50, 0.37), (0.20, 0.22, 0.015), 0x4A4E58, (0, 1, 0), 1.1)
    # La poêle percée et les marrons.
    T(m, (0, 0.90, 0), (0, 0.955, 0), 0.34, 0.37, FER, 12)
    T(m, (0, 0.95, 0), (0, 0.958, 0), 0.355, 0.355, 0x2A2420, 12)
    for k in range(26):
        a = k * 2.4
        r = 0.30 * math.sqrt((k + 0.5) / 26.0)
        S(m, (r * math.cos(a), 0.975 + 0.012 * (k % 2), r * math.sin(a)), (0.034, 0.026, 0.030), (0x6A3E2A, 0x7A4A32, 0x5A3222)[k % 3], 5, 3)
    T(m, (0.33, 0.93, 0.0), (0.66, 0.97, 0.05), 0.014, 0.014, BOIS, 5)
    # Les cornets, plantés dans leur planche.
    B(m, (-0.52, 0.86, 0.06), (0.30, 0.03, 0.20), BOIS_CLAIR)
    T(m, (-0.40, 0.0, 0.06), (-0.40, 0.86, 0.06), 0.014, 0.014, FER, 4)
    T(m, (-0.64, 0.0, 0.06), (-0.64, 0.86, 0.06), 0.014, 0.014, FER, 4)
    for k in range(3):
        x = -0.61 + k * 0.09
        T(m, (x, 0.80, 0.06), (x, 0.98, 0.06), 0.008, 0.042, 0xE6D8B8, 7)
        S(m, (x, 0.985, 0.06), (0.034, 0.022, 0.034), 0x6A3E2A, 5, 3)
    # Le parapluie : un mât, huit pans rouges et crème.
    T(m, (-0.02, 0.0, -0.44), (-0.02, 2.36, -0.44), 0.020, 0.018, BOIS_FONCE, 6)
    for k in range(8):
        a0, a1 = k * math.tau / 8, (k + 1) * math.tau / 8
        c = ROUGE_FONCE if k % 2 == 0 else CREME
        sommet = (-0.02, 2.42, -0.30)
        p0 = (-0.02 + 1.05 * math.cos(a0), 2.12, -0.30 + 1.05 * math.sin(a0))
        p1 = (-0.02 + 1.05 * math.cos(a1), 2.12, -0.30 + 1.05 * math.sin(a1))
        pan(m, sommet, p0, p1, c)
    S(m, (-0.02, 2.44, -0.30), (0.03, 0.04, 0.03), BOIS_FONCE, 6, 4)
    T(m, (-0.02, 2.36, -0.44), (-0.02, 2.40, -0.30), 0.018, 0.018, BOIS_FONCE, 5)
    # L'écriteau, pendu au mât.
    B(m, (-0.02, 1.62, -0.40), (0.72, 0.24, 0.02), CREME, 0.01)
    B(m, (-0.02, 1.62, -0.41), (0.78, 0.30, 0.02), ROUGE_FONCE, 0.01)
    return m


def pan(m, a, b, c, couleur, epais=0.012):
    """Un triangle plat, épais d'un centimètre : un pan de parapluie, un panneau. Sans épaisseur, le trait d'encre
    le noircirait d'un côté."""
    pa, pb, pc = (Vector(g(p)) for p in (a, b, c))
    n = (pb - pa).cross(pc - pa).normalized() * epais
    haut = [m.bm.verts.new(p) for p in (pa, pb, pc)]
    bas = [m.bm.verts.new(p - n) for p in (pa, pb, pc)]
    m.bm.faces.new(haut)
    m.bm.faces.new(bas[::-1])
    for i in range(3):
        j = (i + 1) % 3
        m.bm.faces.new((haut[i], bas[i], bas[j], haut[j]))
    peindre(m, haut + bas, couleur, False)


# --- La berge de la Maine : la lunette de Céleste ---------------------------------------------------------

def telescope():
    """La lunette de Céleste : un mètre vingt de tube sur un pied de bois, pointé au-dessus de la rivière (-Z).
    Devant, le tarif. La Lune : une pièce. Saturne : deux, à cause des anneaux."""
    m = Modele()
    tete = Vector((0, 1.30, 0))
    for k in range(3):
        a = k * math.tau / 3 + math.pi / 2
        T(m, (0.50 * math.cos(a), 0, 0.50 * math.sin(a)), (0.04 * math.cos(a), 1.26, 0.04 * math.sin(a)), 0.022, 0.018, BOIS, 5)
        T(m, (0.25 * math.cos(a), 0.62, 0.25 * math.sin(a)), (0, 0.62, 0), 0.008, 0.008, FER, 4)
    T(m, (0, 1.24, 0), (0, 1.34, 0), 0.05, 0.05, FER, 8)
    # Le tube : il monte vers l'arrière ; l'oculaire est en bas, côté client.
    d = Vector((0.0, 0.72, -0.69)).normalized()
    bas, haut = tete - d * 0.42, tete + d * 0.80
    T(m, tuple(bas), tuple(haut), 0.050, 0.058, CREME, 10)
    for t in (0.0, 0.45, 1.0):
        p = bas + (haut - bas) * t
        T(m, tuple(p - d * 0.02), tuple(p + d * 0.02), 0.064, 0.064, DORE, 10)
    T(m, tuple(haut), tuple(haut + d * 0.10), 0.066, 0.070, 0x3A3C48, 10)
    T(m, tuple(bas - d * 0.10), tuple(bas), 0.022, 0.030, 0x3A3C48, 8)
    T(m, tuple(bas - d * 0.16), tuple(bas - d * 0.10), 0.016, 0.022, NOIR, 8)
    p = bas + (haut - bas) * 0.30 + Vector((0.075, 0.03, 0))
    T(m, tuple(p - d * 0.12), tuple(p + d * 0.12), 0.012, 0.012, 0x3A3C48, 6)                    # le chercheur
    # Le tabouret pliant, le thermos, la soucoupe aux pièces.
    x, z = 0.72, -0.48
    for s in (-1, 1):
        T(m, (x - 0.17, 0, z + s * 0.14), (x + 0.15, 0.40, z + s * 0.14), 0.012, 0.012, ALU, 5)
        T(m, (x + 0.17, 0, z + s * 0.14), (x - 0.15, 0.40, z + s * 0.14), 0.012, 0.012, ALU, 5)
    B(m, (x, 0.40, z), (0.36, 0.02, 0.32), BLEU_FONCE)
    T(m, (x - 0.05, 0.41, z), (x - 0.05, 0.66, z), 0.040, 0.040, ROUGE_FONCE, 8)
    T(m, (x - 0.05, 0.66, z), (x - 0.05, 0.71, z), 0.042, 0.030, ALU, 8)
    T(m, (x + 0.09, 0.41, z + 0.05), (x + 0.09, 0.418, z + 0.05), 0.055, 0.060, BLANC, 8)
    for k in range(3):
        T(m, (x + 0.08 + k * 0.012, 0.42 + k * 0.004, z + 0.05), (x + 0.08 + k * 0.012, 0.424 + k * 0.004, z + 0.05), 0.014, 0.014, 0xC9A23C, 6)
    # Le tarif, sur son petit chevalet.
    for s in (-1, 1):
        T(m, (-0.72 + s * 0.20, 0, 0.42), (-0.72 + s * 0.04, 1.02, 0.32), 0.014, 0.014, BOIS, 4)
    T(m, (-0.72, 0, 0.10), (-0.72, 1.0, 0.30), 0.014, 0.014, BOIS, 4)
    incline(m, (-0.72, 0.70, 0.385), (0.50, 0.60, 0.02), 0x1E2440, (1, 0, 0), -0.10)
    incline(m, (-0.72, 0.70, 0.38), (0.56, 0.66, 0.02), BOIS_CLAIR, (1, 0, 0), -0.10)
    return m


# --- L'avenue : la couverture d'Arsène --------------------------------------------------------------------

def couverture():
    """Les Galeries Babiole : une couverture à carreaux, quatre rayons, un étage (c'est un pli). Le client est en +Z."""
    m = Modele()
    B(m, (0, 0.012, 0), (1.9, 0.024, 1.3), VIN, 0.01)
    for k in range(5):
        B(m, (-0.76 + k * 0.38, 0.0135, 0), (0.05, 0.024, 1.30), 0x5A1E2A)
    for k in range(4):
        B(m, (0, 0.0145, -0.48 + k * 0.32), (1.90, 0.024, 0.04), 0xD9A441)
    avant = set(m.bm.verts)
    prisme(m, (0, 0.035, 0), (0.12, 0.05, 1.30), 0x7A2434, 0.05)
    penche(m, avant, (0, 0, 0), (0, 1, 0), 0.12)
    for v in m.bm.verts:
        if v not in avant:
            v.co += Vector(g((0.22, 0, 0)))
    y = 0.026
    # Rayon ménage : trois fourchettes, une louche, un réveil, une théière.
    for k in range(3):
        B(m, (-0.80 + k * 0.06, y + 0.004, 0.42), (0.016, 0.006, 0.20), ALU, 0.0, 0.1 * (k - 1))
    T(m, (-0.56, y + 0.006, 0.34), (-0.52, y + 0.006, 0.52), 0.008, 0.008, ALU, 4)
    S(m, (-0.57, y + 0.02, 0.31), (0.035, 0.02, 0.035), ALU, 6, 3)
    T(m, (-0.30, y + 0.075, 0.40), (-0.30, y + 0.075, 0.46), 0.075, 0.075, 0xD0423E, 10)
    T(m, (-0.30, y + 0.075, 0.461), (-0.30, y + 0.075, 0.465), 0.062, 0.062, CREME, 10)
    for s in (-1, 1):
        S(m, (-0.30 + s * 0.05, y + 0.165, 0.43), (0.026, 0.02, 0.026), 0xD9A22C, 6, 3)
        T(m, (-0.30 + s * 0.05, y, 0.43), (-0.30 + s * 0.04, y + 0.02, 0.43), 0.008, 0.008, 0xD0423E, 4)
    S(m, (-0.02, y + 0.07, 0.40), (0.085, 0.07, 0.085), 0x8FB6E6, 8, 5)
    T(m, (0.05, y + 0.07, 0.40), (0.15, y + 0.12, 0.40), 0.016, 0.010, 0x8FB6E6, 5)
    T(m, (-0.02, y + 0.135, 0.40), (-0.02, y + 0.16, 0.40), 0.03, 0.012, 0x8FB6E6, 6)
    # Rayon lumière : une lampe sans fil, un chandelier.
    T(m, (0.50, y, 0.38), (0.50, y + 0.02, 0.38), 0.07, 0.06, 0xC9A23C, 8)
    T(m, (0.50, y + 0.02, 0.38), (0.50, y + 0.24, 0.38), 0.012, 0.012, 0xC9A23C, 5)
    T(m, (0.50, y + 0.22, 0.38), (0.50, y + 0.38, 0.38), 0.13, 0.07, 0xEEDFB8, 10)
    T(m, (0.78, y, 0.42), (0.78, y + 0.015, 0.42), 0.05, 0.04, ALU, 8)
    T(m, (0.78, y + 0.015, 0.42), (0.78, y + 0.17, 0.42), 0.010, 0.014, ALU, 5)
    T(m, (0.78, y + 0.17, 0.42), (0.78, y + 0.26, 0.42), 0.012, 0.010, CREME, 6)
    # Rayon librairie : une pile, et un livre ouvert à la page où ça devient bien.
    for k, c in enumerate((0x2F5A46, 0x8C2A3A, 0xD9A441, 0x56668A, 0x8C2A3A)):
        B(m, (-0.70 + 0.008 * (k % 2), y + 0.02 + k * 0.036, -0.02), (0.20 - 0.01 * (k % 3), 0.034, 0.27), c, 0.004, 0.08 * (k % 3 - 1))
    for s in (-1, 1):
        incline(m, (-0.36 + s * 0.085, y + 0.022, -0.02), (0.17, 0.012, 0.24), CREME, (0, 0, 1), s * 0.16)
    # Rayon chaussure : une paire dépareillée. Rayon divers : un globe de neige, un grille-pain, un canard.
    S(m, (0.02, y + 0.04, -0.05), (0.05, 0.04, 0.12), 0x3A2E2A, 7, 4)
    S(m, (0.15, y + 0.045, 0.0), (0.05, 0.045, 0.125), 0xC96A3F, 7, 4)
    T(m, (0.02, y + 0.03, 0.02), (0.02, y + 0.10, 0.02), 0.04, 0.035, 0x3A2E2A, 7)
    T(m, (0.52, y, -0.08), (0.52, y + 0.03, -0.08), 0.06, 0.055, NOIR, 8)
    S(m, (0.52, y + 0.085, -0.08), (0.06, 0.06, 0.06), 0xCFE6F6, 8, 5)
    B(m, (0.78, y + 0.07, -0.05), (0.22, 0.14, 0.13), ALU, 0.02)
    for s in (-1, 1):
        B(m, (0.78 + s * 0.045, y + 0.141, -0.05), (0.05, 0.004, 0.10), NOIR)
    B(m, (0.78 + 0.03, y + 0.155, -0.05), (0.07, 0.04, 0.085), 0xC98A3C, 0.004)
    S(m, (-0.58, y + 0.045, -0.42), (0.065, 0.045, 0.05), 0xF0C850, 7, 4)
    S(m, (-0.53, y + 0.095, -0.42), (0.036, 0.034, 0.034), 0xF0C850, 6, 4)
    B(m, (-0.485, y + 0.09, -0.42), (0.03, 0.012, 0.03), ORANGE)
    # La radio, l'antenne tordue : à gauche du carton, pour qu'on lise l'enseigne.
    B(m, (-0.14, y + 0.07, -0.42), (0.26, 0.14, 0.08), 0x6A4630, 0.015)
    T(m, (-0.20, y + 0.07, -0.378), (-0.20, y + 0.07, -0.374), 0.045, 0.045, 0xD9CFB6, 8)
    fil(m, [(-0.04, y + 0.14, -0.42), (-0.01, y + 0.32, -0.42), (0.06, y + 0.40, -0.40)], 0.004, ALU, 3)
    # Le carton d'enseigne, calé derrière par un parapluie fermé.
    incline(m, (0.55, 0.30, -0.58), (0.86, 0.52, 0.012), 0xC9A878, (1, 0, 0), 0.22)
    T(m, (-0.95, 0.03, -0.62), (-0.10, 0.03, -0.60), 0.022, 0.014, NOIR, 6)
    T(m, (-1.02, 0.03, -0.62), (-0.95, 0.03, -0.62), 0.012, 0.012, BOIS, 5)
    return m


MODELES = {
    "jeu_boule": jeu_boule, "buvette": buvette, "piste": piste, "gueridon": gueridon, "chaise_verte": chaise_verte, "portique": portique,
    "etal": etal, "rotissoire": rotissoire, "planche": planche, "chantier": chantier, "chevalet": chevalet, "brasero": brasero,
    "telescope": telescope, "couverture": couverture,
}
