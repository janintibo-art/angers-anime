"""La section équestre de la v52 (scripts/ecurie.gd) : l'écurie et ses six boxes, la guérite du planton, la barrière en
panne, le grand panneau et son fanion, deux obstacles, l'abreuvoir, le foin, la « réserve stratégique » et les lettres
du manège. La caserne est inventée : rien ici ne copie un lieu réel.

Ces modèles s'ajoutent à ceux de coins.py :  python3 outils/blender/coins.py modeles ecurie guerite …

Mêmes cotes : X vers la droite, Y vers le haut, Z vers l'avant, là où l'on se tient pour regarder. Les places sont dans
donnees/chevaux.json, les collisions dans scripts/coins.gd (SOLIDES) et les écriteaux dans scripts/ecurie.gd : qui bouge
une planche ici la bouge là-bas.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from personnages import Modele  # noqa: E402
from decor import bloc  # noqa: E402
from mobilier import B, S, T, g  # noqa: E402
from coins import (BLANC, BLEU_CLAIR, BOIS, BOIS_CLAIR, BOIS_FONCE, CREME, FER, JAUNE, NOIR, ROUGE, ROUGE_FONCE, VERT,  # noqa: E402
                   VERT_FONCE, incline, prisme)
from placettes import groupe  # noqa: E402

ARDOISE, BETON, ZINC = 0x4A587F, 0x9A9EA8, 0x8B909C
# Le jaune de coins.py brille la nuit (LUEURS, dans coins.gd) : il ne sert ici qu'aux lanternes. Tout le reste est ocre.
OCRE = 0xE8BC42
FOIN, FOIN_CLAIR, PAILLE = 0xDDBB62, 0xEACD7E, 0xF0D98A
FUMIER, FUMIER_CLAIR = 0x6B4E32, 0x80603C
GENIE = 0x2F4E8A        # le bleu du tapis de selle : la couleur de la maison
BOXES = 6


def toit_en_long(m, centre, taille, couleur, serre=0.04):
    """Un toit à deux pentes dont le faîte court le long de X (celui de coins.prisme court le long de Z)."""
    def pince(co):
        if co.z > 0:
            co.y *= serre
    bloc(m, g(centre), (taille[0], taille[2], taille[1]), couleur, 0.0, pince)


def lanterne(m, x, y, z):
    """Une lanterne pendue : son chapeau de fer, sa boule qui brille la nuit."""
    T(m, (x, y + 0.13, z), (x, y + 0.30, z), 0.008, 0.008, FER, 4)
    T(m, (x, y + 0.08, z), (x, y + 0.14, z), 0.10, 0.03, FER, 8)
    S(m, (x, y, z), (0.08, 0.10, 0.08), JAUNE, 8, 5)


def croix(m, x, y, z, large, haut, couleur):
    """Les deux écharpes d'une porte d'écurie, en croix de Saint-André, devant le plan z."""
    a = math.atan2(haut, large)
    long = math.hypot(large, haut)
    for s in (-1, 1):
        incline(m, (x, y, z), (long, 0.07, 0.025), couleur, (0, 0, 1), s * a)


def ecurie():
    """Six boxes en rang sous un toit à une pente : 24 m de long, 5,2 m de profond. Les demi-portes du bas sont
    fermées, celles du haut ouvertes ; la façade (+Z) regarde le manège, et un nom s'écrit au-dessus de chaque porte."""
    m = Modele()
    long = BOXES * 4.0
    # La dalle descend sous le sol : sur une pente, on ne voit jamais le jour dessous.
    B(m, (0, -0.30, 0), (long + 0.5, 0.70, 5.5), BETON)
    B(m, (0, 1.40, -2.50), (long, 2.70, 0.16), BOIS)
    for k in range(BOXES + 1):
        B(m, (-long / 2 + 4.0 * k, 1.40, -0.05), (0.16, 2.70, 5.0), BOIS_FONCE if k in (0, BOXES) else BOIS)
    for k in range(BOXES):
        cx = -long / 2 + 2.0 + 4.0 * k
        # La façade : deux pans de planches, le linteau, la demi-porte, et le fond sombre du box.
        for s in (-1, 1):
            B(m, (cx + s * 1.35, 1.30, 2.50), (1.30, 2.50, 0.14), BOIS_CLAIR)
            for j in range(3):
                B(m, (cx + s * (0.92 + 0.43 * j), 1.30, 2.575), (0.03, 2.50, 0.02), BOIS)
        B(m, (cx, 2.32, 2.50), (1.42, 0.46, 0.14), BOIS_CLAIR)
        B(m, (cx, 0.62, 2.54), (1.38, 1.16, 0.08), GENIE)
        B(m, (cx, 1.22, 2.55), (1.42, 0.08, 0.12), BLANC)
        B(m, (cx, 0.05, 2.55), (1.42, 0.08, 0.12), BLANC)
        croix(m, cx, 0.63, 2.59, 1.30, 1.06, BLANC)
        B(m, (cx, 1.75, 0.60), (3.7, 1.0, 0.06), 0x3A2A22)
        # La plaque du nom, et l'anneau où l'on attache le licol.
        B(m, (cx, 2.52, 2.60), (1.56, 0.32, 0.05), GENIE)
        B(m, (cx, 2.52, 2.615), (1.48, 0.24, 0.03), CREME)
        T(m, (cx + 1.05, 1.20, 2.58), (cx + 1.05, 1.20, 2.64), 0.05, 0.05, FER, 8)
    # Le toit : une seule pente, plus haute devant, avec un auvent d'un mètre.
    incline(m, (0, 3.00, 0.45), (long + 0.9, 0.12, 6.9), ARDOISE, (1, 0, 0), -0.10)
    incline(m, (0, 3.34, 3.85), (long + 0.9, 0.16, 0.10), BLANC, (1, 0, 0), -0.10)
    for k in range(BOXES + 1):
        T(m, (-long / 2 + 4.0 * k, 0.0, 3.35), (-long / 2 + 4.0 * k, 3.22, 3.35), 0.055, 0.055, BLANC, 6)
        if k % 2 == 1:
            lanterne(m, -long / 2 + 4.0 * k, 2.82, 3.20)
    # Devant le premier box : un seau, une fourche contre le mur, un licol pendu.
    T(m, (-long / 2 + 0.75, 0.05, 2.95), (-long / 2 + 0.75, 0.36, 2.95), 0.13, 0.16, ROUGE, 8)
    T(m, (long / 2 - 0.5, 0.05, 2.72), (long / 2 - 0.62, 1.75, 2.62), 0.018, 0.018, BOIS_CLAIR, 5)
    for j in (-1, 0, 1):
        T(m, (long / 2 - 0.62 + 0.07 * j, 1.75, 2.62), (long / 2 - 0.64 + 0.08 * j, 2.02, 2.60), 0.008, 0.006, FER, 4)
    return m


def guerite():
    """La guérite du planton : trois murs de planches bleues et jaunes, un toit rouge, l'entrée vers +Z."""
    m = Modele()
    B(m, (0, 0.04, 0), (1.24, 0.08, 1.24), BETON)
    n = 10
    for k in range(n):
        c = GENIE if k % 2 == 0 else OCRE
        x = -0.575 + 1.15 * (k + 0.5) / n
        B(m, (x, 1.20, -0.55), (1.15 / n, 2.24, 0.05), c)
        B(m, (-0.55, 1.20, x), (0.05, 2.24, 1.15 / n), c)
        B(m, (0.55, 1.20, x), (0.05, 2.24, 1.15 / n), c)
    for s in (-1, 1):
        B(m, (s * 0.55, 1.20, 0.575), (0.09, 2.30, 0.07), BLANC)
    prisme(m, (0, 2.62, 0.0), (1.50, 0.62, 1.50), ROUGE_FONCE)
    T(m, (0, 2.90, 0), (0, 3.12, 0), 0.03, 0.01, OCRE, 6)
    # L'enseigne, la consigne pendue dessous, et la lanterne au coin du toit.
    B(m, (0, 2.18, 0.59), (1.16, 0.30, 0.04), GENIE)
    B(m, (0, 1.84, 0.59), (0.86, 0.30, 0.03), CREME)
    for s in (-1, 1):
        T(m, (s * 0.36, 2.03, 0.59), (s * 0.36, 1.99, 0.59), 0.006, 0.006, FER, 3)
    lanterne(m, 0.62, 2.02, 0.70)
    # Dedans : le porte-manteau, la gamelle, et le réveil qui n'a jamais sonné.
    T(m, (0.30, 1.62, -0.50), (0.30, 1.62, -0.40), 0.015, 0.015, FER, 5)
    S(m, (0.30, 1.46, -0.42), (0.11, 0.17, 0.05), 0x4A5A34, 6, 4)
    B(m, (-0.28, 0.25, -0.30), (0.34, 0.34, 0.34), BOIS_FONCE)
    T(m, (-0.28, 0.42, -0.30), (-0.28, 0.52, -0.30), 0.07, 0.07, ROUGE, 8)
    S(m, (-0.28, 0.555, -0.30), (0.035, 0.03, 0.035), OCRE, 6, 3)
    return m


def barriere_panne():
    """La barrière levante : son coffre jaune, son bras rouge et blanc resté en l'air depuis 1987, un nid dessus. Baissé,
    le bras barrerait le portail du côté des +X."""
    m = Modele()
    B(m, (0, 0.04, 0), (0.56, 0.08, 0.56), NOIR)
    B(m, (0, 0.60, 0), (0.42, 1.06, 0.42), OCRE, 0.02)
    B(m, (0, 1.16, 0), (0.48, 0.07, 0.48), NOIR)
    for k in range(4):
        incline(m, (-0.14 + 0.095 * k, 0.24, 0.212), (0.05, 0.26, 0.01), NOIR, (0, 0, 1), 0.6)
    # La plaque d'excuse.
    B(m, (0, 1.42, 0.19), (0.96, 0.50, 0.03), OCRE)
    B(m, (0, 1.42, 0.175), (1.02, 0.56, 0.02), NOIR)
    # Le bras : levé à 66 degrés, six tronçons, un contrepoids de l'autre côté de l'axe.
    a = math.radians(66)
    ux, uy = math.cos(a), math.sin(a)
    px, py = 0.0, 1.02
    T(m, (px, py, -0.26), (px, py, 0.26), 0.045, 0.045, FER, 8)
    for k in range(6):
        d0, d1 = 0.75 * k, 0.75 * (k + 1)
        T(m, (px + ux * d0, py + uy * d0, 0.27), (px + ux * d1, py + uy * d1, 0.27), 0.055, 0.050, ROUGE if k % 2 == 0 else BLANC, 8)
    T(m, (px - ux * 0.55, py - uy * 0.55, 0.27), (px, py, 0.27), 0.06, 0.055, FER, 8)
    incline(m, (px - ux * 0.50, py - uy * 0.50, 0.27), (0.30, 0.34, 0.16), FER, (0, 0, 1), a)
    # Le nid, tout en haut : trois œufs y attendent la réparation.
    hx, hy = px + ux * 4.5, py + uy * 4.5
    S(m, (hx, hy + 0.06, 0.27), (0.19, 0.08, 0.19), 0x8A6A3A, 9, 4)
    for dx, dz in ((-0.05, 0.0), (0.05, 0.03), (0.0, -0.05)):
        S(m, (hx + dx, hy + 0.13, 0.27 + dz), (0.035, 0.045, 0.035), 0xD8ECEE, 6, 4)
    return m


def chandelier(m, x):
    """Un montant d'obstacle : un poteau blanc sur son pied, coiffé de bleu."""
    B(m, (x, 0.04, 0), (0.16, 0.08, 0.95), BLANC)
    B(m, (x, 0.75, 0), (0.12, 1.50, 0.12), BLANC)
    B(m, (x, 1.53, 0), (0.16, 0.07, 0.16), GENIE)
    for s in (-1, 1):
        incline(m, (x, 0.30, s * 0.26), (0.07, 0.62, 0.07), BLANC, (1, 0, 0), -s * 0.75)


def obstacle_barres():
    """Un obstacle de concours : trois barres rouges et blanches entre deux chandeliers, la plus haute à 85 cm."""
    m = Modele()
    for s in (-1, 1):
        chandelier(m, s * 1.72)
    for y in (0.35, 0.60, 0.85):
        for k in range(7):
            x0, x1 = -1.66 + 3.32 * k / 7, -1.66 + 3.32 * (k + 1) / 7
            T(m, (x0, y, 0), (x1, y, 0), 0.048, 0.048, ROUGE if k % 2 == 0 else BLANC, 8)
    return m


def obstacle_haie():
    """Une haie de concours : une caisse de branchages entre deux ailes blanches."""
    m = Modele()
    B(m, (0, 0.22, 0), (3.0, 0.44, 0.52), BLANC)
    B(m, (0, 0.24, 0.265), (2.8, 0.10, 0.01), GENIE)
    for k in range(13):
        x = -1.38 + 0.23 * k
        S(m, (x, 0.58 + 0.05 * (k % 3), 0.04 * ((k * 7) % 3 - 1)), (0.21, 0.30 + 0.04 * (k % 2), 0.24), VERT if k % 2 == 0 else VERT_FONCE, 6, 4)
    for s in (-1, 1):
        B(m, (s * 1.70, 0.60, 0), (0.12, 1.20, 0.90), BLANC)
        B(m, (s * 1.70, 1.23, 0), (0.16, 0.07, 0.94), GENIE)
    return m


def abreuvoir():
    """Un abreuvoir de zinc sur ses quatre pieds, plein jusqu'au bord, avec son seau."""
    m = Modele()
    for sx in (-1, 1):
        for sz in (-1, 1):
            B(m, (sx * 0.88, 0.10, sz * 0.24), (0.10, 0.20, 0.10), FER)
    B(m, (0, 0.44, 0), (2.0, 0.48, 0.62), ZINC, 0.03)
    B(m, (0, 0.67, 0), (1.98, 0.04, 0.60), 0x6E7380)
    B(m, (0, 0.686, 0), (1.84, 0.02, 0.48), BLEU_CLAIR)
    B(m, (0, 0.36, 0.315), (0.92, 0.22, 0.02), CREME)
    T(m, (1.34, 0.0, 0.12), (1.34, 0.30, 0.12), 0.13, 0.16, ROUGE, 8)
    T(m, (1.34, 0.26, 0.12), (1.34, 0.27, 0.12), 0.145, 0.145, BLEU_CLAIR, 8)
    return m


def botte(m, x, y, z, angle, couleur):
    """Une botte de foin ficelée."""
    def faire():
        B(m, (0, 0.23, 0), (1.05, 0.46, 0.52), couleur, 0.05)
        for s in (-1, 1):
            B(m, (s * 0.26, 0.23, 0), (0.025, 0.475, 0.535), BOIS_FONCE)
    groupe(m, faire, (x, y, z), angle)


def foin():
    """Deux bottes de foin l'une sur l'autre, et ce qui en est tombé."""
    m = Modele()
    botte(m, 0.0, 0.0, 0.0, 0.0, FOIN)
    botte(m, 0.08, 0.46, 0.02, 0.5, FOIN_CLAIR)
    for k in range(7):
        a = k * 0.9 + 0.3
        S(m, (0.75 * math.cos(a), 0.03, 0.55 * math.sin(a) + 0.1), (0.22 + 0.04 * (k % 3), 0.06, 0.16), PAILLE if k % 2 else FOIN, 6, 3)
    return m


def fumier():
    """La « réserve stratégique » : un tas, une fourche plantée dedans, et sa pancarte."""
    m = Modele()
    S(m, (0, 0.0, 0), (1.05, 0.72, 0.90), FUMIER, 10, 5)
    S(m, (0.55, 0.0, 0.35), (0.62, 0.42, 0.55), FUMIER_CLAIR, 8, 4)
    S(m, (-0.50, 0.0, -0.30), (0.58, 0.36, 0.50), FUMIER_CLAIR, 8, 4)
    for k in range(9):
        a = k * 0.7
        incline(m, (0.55 * math.cos(a), 0.30 + 0.25 * abs(math.sin(a * 1.7)), 0.45 * math.sin(a)), (0.30, 0.02, 0.03), PAILLE, (0, 1, 0), a * 2.1)
    T(m, (0.20, 0.50, 0.10), (0.52, 1.74, -0.04), 0.02, 0.02, BOIS_CLAIR, 5)
    for j in (-1, 0, 1):
        T(m, (0.20 + 0.06 * j, 0.50, 0.10), (0.13 + 0.07 * j, 0.22, 0.13), 0.009, 0.006, FER, 4)
    T(m, (-0.95, 0.0, 0.50), (-0.95, 0.90, 0.50), 0.025, 0.025, BOIS, 5)
    B(m, (-0.95, 1.02, 0.50), (0.66, 0.38, 0.03), OCRE)
    B(m, (-0.95, 1.02, 0.485), (0.72, 0.44, 0.02), NOIR)
    return m


def panneau_caserne():
    """Le grand panneau de l'entrée, sous son petit toit, et le mât du fanion. On le lit du côté +Z."""
    m = Modele()
    for s in (-1, 1):
        B(m, (s * 2.60, 1.75, 0), (0.18, 3.50, 0.18), BLANC)
        B(m, (s * 2.60, 0.06, 0), (0.34, 0.12, 0.34), BETON)
    B(m, (0, 2.55, 0), (5.02, 1.36, 0.10), GENIE)
    B(m, (0, 2.55, -0.01), (5.20, 1.52, 0.06), OCRE)
    B(m, (0, 2.305, 0.055), (4.4, 0.012, 0.01), OCRE)
    toit_en_long(m, (0, 3.56, 0), (5.7, 0.34, 0.62), ROUGE_FONCE)
    # Le mât et son fanion : bleu, avec la bande jaune de la maison.
    T(m, (3.55, 0.0, 0), (3.55, 5.3, 0), 0.055, 0.035, BLANC, 8)
    S(m, (3.55, 5.34, 0), (0.06, 0.06, 0.06), OCRE, 6, 4)
    B(m, (4.06, 4.92, 0), (0.98, 0.58, 0.02), GENIE)
    B(m, (4.06, 4.92, 0), (0.99, 0.16, 0.03), OCRE)
    return m


def lettre_manege():
    """Une lettre de manège : un carré blanc sur son piquet. La lettre s'écrit dans le jeu."""
    m = Modele()
    T(m, (0, 0.0, 0), (0, 0.44, 0), 0.03, 0.03, BLANC, 6)
    B(m, (0, 0.68, 0), (0.56, 0.56, 0.04), GENIE)
    B(m, (0, 0.68, 0.006), (0.48, 0.48, 0.04), CREME)
    return m


MODELES = {
    "ecurie": ecurie, "guerite": guerite, "barriere_panne": barriere_panne, "obstacle_barres": obstacle_barres, "obstacle_haie": obstacle_haie,
    "abreuvoir": abreuvoir, "foin": foin, "fumier": fumier, "panneau_caserne": panneau_caserne, "lettre_manege": lettre_manege,
}
