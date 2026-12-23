"""La planche des étalages : ce qu'on voit en vitrine chez chacun des 77 métiers, puis le fond et le milieu des salles.

Utilisation :  python3 outils/commerces/dessiner_etalages.py dossier_polices textures/etalages.png [apercu.jpg [métier…]]

Tout est dessiné par programme (objets.py). Une case montre 3 mètres de vitrine sur 1,69 m de haut ; la planche en range six
par rang : d'abord les métiers dans l'ordre de metiers.py, puis les huit fonds de salle et les huit milieux, dans l'ordre de
RAYONS… IMAGES. L'alpha porte la distance au trait (crayon.py) : toon.gdshaderinc y retrouve des contours nets.
Dépendances : pip install numpy scipy pillow shapely
"""
import math
import os
import sys
from multiprocessing import Pool

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import metiers as mt  # noqa: E402
from crayon import FIN, Crayon, clair, sombre, voir  # noqa: E402
from objets import *  # noqa: E402,F403

COL, LIG, PAR_RANG, LARGE, HAUT = 340, 192, 6, 2048, 3072
METRES = 3.0
POINTS = COL / METRES


# ------------------------------------------------------------- Une vitrine par métier ----

def boulangerie(c):
    with c.a(-1.12, 0):
        for k in range(6):
            with c.a(-0.15 + 0.06 * k, 0.10 + 0.02 * (k % 2), 1.0, 9 - 3.6 * k):
                baguette(c, 0.72)
        panier(c, 0.46, 0.34)
    c.rect(0.02, 0, 1.56, 0.20, CREME)
    c.rect(0.02, 0.20, 1.10, 0.34, 0xF9EED6)
    for k in range(6):
        with c.a(-0.62 + 0.255 * k, 0.20):
            croissant(c, 0.115)
    for k in range(5):
        with c.a(-0.40 + 0.21 * k, 0.54):
            brioche(c, 0.095)
    for x, y in ((0.98, 0.0), (1.29, 0.0), (1.13, 0.145)):
        with c.a(x, y):
            miche(c, 0.185)
    for x in (-0.45, 0.02, 0.50):
        prix(c, x, 0.04)
    tablette(c, 0.62, 1.46, 0.90)
    for k in range(3):
        with c.a(0.76 + 0.28 * k, 0.90):
            tarte(c, 0.125, (0xD9483B, 0xE8A93A, 0x7A4A8A)[k])


def librairie(c):
    gradin(c, 0, 2.86, 0.14, 0x6B4A38, 2, 0.16)
    for k in range(9):
        with c.a(-1.26 + 0.315 * k, 0.30 if k % 2 else 0.14):
            livre(c, SAGES[k * 2 % 7] if k % 3 else VIVES[k % 8], 0.21, 0.30 + 0.03 * (k * 5 % 3), k % 3)
    tablette(c, -1.42, 0.55, 0.92, BOIS2)
    dos_de_livres(c, -1.36, -0.42, 0.92)
    with c.a(-0.22, 0.92):
        pile_de_livres(c, 5)
    with c.a(0.20, 0.92):
        globe(c, 0.15)
    with c.a(0.98, 0.78):
        c.poly([(0, 0.02), (-0.36, 0.10), (-0.36, 0.42), (0, 0.34)], BLANC)
        c.poly([(0, 0.02), (0.36, 0.10), (0.36, 0.42), (0, 0.34)], CREME)
        for k in range(3):
            c.trait([(-0.30, 0.33 - 0.07 * k), (-0.06, 0.285 - 0.07 * k)])
            c.trait([(0.30, 0.33 - 0.07 * k), (0.06, 0.285 - 0.07 * k)])
        with c.a(0.25, 0.30, 1.0, -24):
            c.poly([(0, 0), (0.07, 0.24), (0.01, 0.46), (-0.05, 0.22)], BLEU)
            c.trait([(0, -0.10), (0.01, 0.40)])


def cafe(c):
    for k in range(4):
        with c.a(-1.28 + 0.215 * k, 0.0):
            tasse(c, (BLANC, ROUGE, BLANC, BLEU)[k], 0.072)
            with c.a(0, 0.14):
                vapeur(c, 0.17)
    with c.a(-0.18, 0):
        c.rect(0, 0, 0.44, 0.06, FER)
        c.rect(0, 0.06, 0.40, 0.14, ZINC)
        c.rect(0, 0.20, 0.46, 0.34, ROUGE, r=0.05)
        c.ell(0, 0.40, 0.07, 0.07, CREME, t=FIN)
        for s in (-1, 1):
            c.fil([(s * 0.12, 0.20), (s * 0.12, 0.13)], 0.03, NOIR, t=FIN)
        c.poly([(-0.12, 0.54), (0.12, 0.54), (0.09, 0.66), (0, 0.72), (-0.09, 0.66)], OR)
    with c.a(0.44, 0):
        c.poly([(-0.20, 0), (0.20, 0), (0.24, 0.34), (0.13, 0.42), (0.18, 0.52), (-0.18, 0.52), (-0.13, 0.42), (-0.24, 0.34)], OSIER, rond=0.05)
        c.texte(0, 0.20, "CAFE", 0.10, NOIR)
    with c.a(0.98, 0):
        c.ell(0, 0.03, 0.32, 0.04, BLANC)
        c.trait([(x, y + 0.04) for x, y in cercle(24, 0.30, 0.36, 0, 180)], 0.018)
        for k in range(3):
            with c.a(-0.17 + 0.17 * k, 0.05):
                croissant(c, 0.10)
        c.ell(0, 0.43, 0.04, 0.035, OR)
    # Le rideau de dentelle à mi-hauteur, sur sa tringle.
    c.rect(0, 1.30, 2.94, 0.025, OR, t=FIN)
    for k in range(14):
        c.rect(-1.37 + 0.21 * k, 1.05, 0.20, 0.26, BLANC, t=FIN)
        c.ell(-1.37 + 0.21 * k, 1.05, 0.10, 0.05, BLANC, t=FIN)
        c.ell(-1.37 + 0.21 * k, 1.13, 0.03, 0.03, 0xD9D2C4, t=0)


def fromager(c):
    gradin(c, 0, 2.86, 0.12, BOIS, 1)
    with c.a(-1.08, 0.12):
        meule(c, 0.30, 0.17, 0xD9A03E)
        with c.a(0.0, 0.17):
            meule(c, 0.25, 0.15, 0xE9C060)
            with c.a(0.0, 0.15):
                meule(c, 0.19, 0.12, 0xF3E3B0, True)
    with c.a(-0.45, 0.12):
        part_fromage(c, 0.42)
    with c.a(0.02, 0.12):
        meule(c, 0.15, 0.10, BLANC)
        with c.a(0, 0.10):
            meule(c, 0.13, 0.09, 0xE8894A)
    with c.a(0.46, 0.12):
        for k in range(3):
            c.fil([(-0.13, 0.05 + 0.085 * k), (0.13, 0.05 + 0.085 * k)], 0.085, (BLANC, 0x8F8F98, BLANC)[k])
    with c.a(1.02, 0.12):
        meule(c, 0.33, 0.14, 0xC4552E)
        with c.a(0.0, 0.14):
            part_fromage(c, 0.32, 0xF2E3B8)
    for x in (-1.08, -0.45, 0.02, 0.46, 1.02):
        prix(c, x, 0.015)
    tablette(c, -1.42, 1.42, 1.02, BOIS2)
    for k in range(6):
        with c.a(-1.22 + 0.27 * k, 1.02):
            meule(c, 0.11, 0.11, (0xF3E3B0, 0xE9BE55, BLANC)[k % 3])
    with c.a(0.86, 1.02, 0.95):       # la vache
        c.rect(0, 0.13, 0.52, 0.24, BLANC, r=0.06)
        for x in (-0.20, -0.10, 0.12, 0.21):
            c.rect(x, 0, 0.06, 0.15, BLANC)
        c.ell(-0.06, 0.28, 0.10, 0.07, NOIR, t=0)
        c.ell(0.16, 0.20, 0.06, 0.05, NOIR, t=0)
        c.ell(0.34, 0.38, 0.11, 0.09, BLANC)
        c.ell(0.42, 0.34, 0.06, 0.05, ROSE)
        c.poly([(0.27, 0.45), (0.22, 0.54), (0.32, 0.47)], CREME)
        c.ell(0.33, 0.41, 0.012, 0.016, NOIR, t=0)
        c.poly([(0.20, 0.26), (0.26, 0.26), (0.28, 0.17), (0.18, 0.17)], OR, t=FIN)


def primeur(c):
    haut = [(0xD0392F, 0.052), ((0xF08A2E, 0xF39A3A), 0.055), (0xF2D23C, 0.045), (0x7FB23F, 0.052), (0x6A3F7E, 0.036)]
    for k, (col, r) in enumerate(haut):
        with c.a(-1.18 + 0.59 * k, 0.44):
            with c.a(0, 0.12):
                fruits(c, col, 0.46, r, 3 if r < 0.05 else 2, k in (0, 3))
            cageot(c, 0.54, 0.17)
    for k in range(5):
        with c.a(-1.18 + 0.59 * k, 0.0):
            if k == 0:
                with c.a(0, 0.12):
                    poireaux(c, 6)
            elif k == 1:
                for x in (-0.15, 0.13):
                    with c.a(x, 0.12):
                        courge(c, 0.15, ORANGE if x < 0 else 0xC7772A)
            elif k == 2:
                for x in (-0.16, 0.02, 0.18):
                    with c.a(x, 0.13):
                        chou(c, 0.11, 0x7DB35C if x != 0.02 else 0x9A5A8A)
            elif k == 3:
                for j in range(6):
                    with c.a(-0.20 + 0.08 * j, 0.14, 1.0, 8 - 3 * j):
                        c.poly([(-0.03, 0.20), (0.03, 0.20), (0.004, -0.02)], ORANGE)
                        c.poly([(-0.02, 0.20), (0.02, 0.20), (0.05, 0.32), (0, 0.27), (-0.05, 0.32)], VERT, t=FIN)
            else:
                with c.a(0, 0.12):
                    fruits(c, 0xD8462F, 0.46, 0.058, 2, True)
            cageot(c, 0.54, 0.20, 0xC4925A)
            prix(c, 0, 0.05, 0.17)
    for k in range(3):                # bananes et ail pendus
        with c.a(-1.0 + 1.0 * k, 1.38):
            corde(c, 0, 0)
            if k == 1:
                for j in range(6):
                    c.ell(0.045 * (1 if j % 2 else -1), -0.05 - 0.05 * j, 0.042, 0.042, BLANC, t=FIN)
            else:
                for a in (-28, -8, 12, 32):
                    with c.a(0, 0, 1.0, a):
                        c.poly([(-0.03, 0.0), (0.03, 0.0), (0.065, -0.14), (0.045, -0.28), (0.012, -0.26), (0.008, -0.12)], JAUNE, rond=0.012)


def fleuriste(c):
    cols = [ROUGE, JAUNE, VIOLET, BLANC, ORANGE, ROSE]
    for k in range(5):
        with c.a(-1.18 + 0.59 * k, 0.30, 1.0):
            bouquet(c, cols[(k * 2 + 1) % 6], 0.20, k % 2)
    c.rect(0, 0, 2.92, 0.30, 0x8FB79A)
    for k in range(6):
        with c.a(-1.24 + 0.495 * k, 0.0, 1.05):
            bouquet(c, cols[k % 6], 0.19, (k + 1) % 2)
    for x in (-1.05, 0.05, 1.10):
        with c.a(x, 0):
            suspendue(c, 1.32)


def coiffeur(c):
    c.rect(0, 0, 2.86, 0.16, 0xE9DDE4)
    for x, coupe, col, m, k in ((-1.02, 0, 0xE0508A, False, False), (-0.28, 2, 0x8A4A2A, False, False), (0.44, 3, 0xD9A23A, True, True)):
        with c.a(x, 0.16, 1.35):
            tete(c, col, coupe, 0.40, PEAU if x < 0.4 else 0xE8B892, m, k)
    for k in range(5):
        with c.a(0.86 + 0.14 * k, 0.16):
            flacon(c, VIVES[(k * 3 + 1) % 8], 0.24 + 0.04 * (k % 2), 0)
    tablette(c, 0.76, 1.46, 0.62, ZINC)
    for k in range(4):
        with c.a(0.86 + 0.16 * k, 0.62):
            flacon(c, VIVES[(k * 3 + 2) % 8], 0.20, 0)
    corde(c, -0.66, 1.60)
    with c.a(-0.66, 1.62, 1.0, 180):
        ciseaux(c, 0.66)
    corde(c, 1.08, 1.30)
    with c.a(1.08, 1.10, 1.25, -8):
        peigne(c, 0.56)


def mode(c):
    c.rect(0, 0, 2.9, 0.10, 0xE6DACA)
    for x, col, sorte in ((-1.08, 0xC8394F, "robe"), (-0.36, 0x2F5F8A, "manteau"), (0.42, 0xE9B53C, "jupe")):
        with c.a(x, 0.10, 1.0):
            mannequin(c, col, sorte)
    with c.a(0.95, 0.10):
        c.rect(0, 0, 0.36, 0.34, 0xCDBFAE)
        with c.a(0, 0.34):
            sac(c, 0x3E7A6A, 0.30)
    with c.a(1.30, 0.10):
        soulier(c, ROUGE, 0)
    with c.a(-0.72, 0.10):
        chapeau(c, 0xD9A23A, 1)
    corde(c, 0.90, 1.42)
    corde(c, 1.36, 1.42)
    c.rect(1.13, 1.16, 0.66, 0.27, ROUGE)
    c.texte(1.13, 1.295, "SOLDES", 0.15, BLANC)


def jouets(c):
    c.rect(0, 0, 2.9, 0.12, 0x5FA9D8)
    with c.a(-1.06, 0.12, 1.45):
        ours(c, 0.52)
    with c.a(-0.02, 0.12):
        train(c)
    with c.a(0.36, 0.12):
        toupie(c, 0.30)
    with c.a(0.74, 0.12):
        ballon(c, 0.15, BLEU)
    with c.a(1.20, 0.12, 1.25):
        robot(c, 0.42)
    tablette(c, -0.58, 0.92, 0.80, ROUGE)
    with c.a(-0.30, 0.80):
        cubes(c, 0.17)
    with c.a(0.28, 0.80):              # le cheval à bascule
        c.fil([(-0.24, 0.05), (-0.10, 0.015), (0.10, 0.015), (0.24, 0.05)], 0.03, ROUGE)
        for x in (-0.12, 0.12):
            c.fil([(x, 0.03), (x * 0.8, 0.18)], 0.04, OSIER)
        c.rect(0, 0.16, 0.34, 0.13, OSIER, r=0.05)
        c.poly([(0.10, 0.24), (0.16, 0.46), (0.31, 0.40), (0.28, 0.33), (0.20, 0.32), (0.20, 0.22)], OSIER, rond=0.02)
        c.poly([(0.07, 0.28), (0.12, 0.48), (0.18, 0.46), (0.12, 0.28)], BOIS2, t=FIN)
    with c.a(0.72, 0.80):
        boite_cadeau(c, VIOLET, 0.28)
    guirlande(c, -1.46, 1.46, 1.62)


def pharmacie(c):
    c.rect(0, 0, 2.9, 0.14, BLANC)
    for k, col in enumerate((0x4FB3A2, 0xD9484A, 0xE9B53C)):
        with c.a(-1.18 + 0.40 * k, 0.14):
            c.poly([(-0.10, 0), (0.10, 0), (0.17, 0.20), (0.15, 0.42), (0.07, 0.50), (0.07, 0.56), (-0.07, 0.56), (-0.07, 0.50), (-0.15, 0.42), (-0.17, 0.20)], VERRE, rond=0.02)
            c.poly([(-0.10, 0.01), (0.10, 0.01), (0.165, 0.20), (0.15, 0.36), (-0.15, 0.36), (-0.165, 0.20)], col, t=0)
            c.poly([(-0.06, 0.56), (0.06, 0.56), (0.0, 0.74)], VERRE)
            c.rect(0, 0.12, 0.17, 0.12, BLANC, t=FIN)
    with c.a(0.18, 0.14):              # mortier et pilon
        with c.a(0.02, 0.18, 1.0, -28):
            c.fil([(0, 0), (0, 0.36)], 0.055, CREME)
        c.poly([(-0.11, 0), (0.11, 0), (0.08, 0.05), (0.21, 0.28), (-0.21, 0.28), (-0.08, 0.05)], 0xD8D2C2, rond=0.02)
    for j, n in enumerate((4, 3, 2)):
        for i in range(n):
            with c.a(0.96 + (i - (n - 1) / 2) * 0.25, 0.14 + 0.22 * j):
                c.rect(0, 0, 0.24, 0.21, BLANC if (i + j) % 2 else 0xD6EDE0)
                croix_verte(c, 0, 0.11, 0.12)
    corde(c, -0.02, 1.52)
    croix_verte(c, -0.02, 1.24, 0.54)
    croix_verte(c, -0.02, 1.24, 0.30, 0x7FD39A)
    with c.a(-1.20, 0.98, 1.0, -90):   # le thermomètre géant
        c.fil([(0, 0), (0, 0.62)], 0.10, BLANC)
        c.fil([(0, 0), (0, 0.42)], 0.035, ROUGE, t=0)
        c.ell(0, -0.02, 0.085, 0.085, ROUGE)


def quincaillerie(c):
    c.rect(0, 0.62, 2.9, 1.04, 0xD9BE8E)
    for i in range(14):
        for j in range(5):
            c.ell(-1.36 + 0.21 * i, 0.74 + 0.21 * j, 0.013, 0.013, 0x9A7A50, t=0)
    for x, f, a in ((-1.20, marteau, 0), (-0.88, cle_plate, 0), (-0.62, tournevis, 0), (-0.42, tournevis, 0), (0.92, cle_plate, 0), (1.20, marteau, 0)):
        with c.a(x, 0.88, 1.25, a):
            f(c)
    with c.a(0.28, 1.12, 1.35):
        scie(c)
    c.rect(0, 0, 2.9, 0.10, 0x8A8F98)
    for j, n in enumerate((4, 3)):
        for i in range(n):
            with c.a(-1.02 + (i - (n - 1) / 2) * 0.24, 0.10 + 0.22 * j):
                pot_de_peinture(c, VIVES[(i * 3 + j * 2) % 8], 0.21)
    with c.a(0.02, 0.10):              # la boîte à outils
        c.fil([(-0.18, 0.22), (-0.14, 0.36), (0.14, 0.36), (0.18, 0.22)], 0.03, FER, t=FIN)
        c.rect(0, 0, 0.52, 0.24, ROUGE)
        c.rect(0, 0.19, 0.54, 0.06, sombre(ROUGE))
        c.rect(0, 0.13, 0.08, 0.06, JAUNE, t=FIN)
    with c.a(0.62, 0.10):
        seau(c, 0.32)
    with c.a(1.10, 0.10):              # le rouleau de corde
        for r in (0.22, 0.17, 0.12):
            c.ell(0, 0.23, r, r, OSIER)
        c.ell(0, 0.23, 0.07, 0.07, 0x8A6A40, t=FIN)


def brocante(c):
    with c.a(-1.20, 0):
        pendule(c)
    with c.a(-0.52, 0):
        fauteuil(c, 0x5E7A5A, 0.80)
    with c.a(0.18, 0):
        c.rect(0, 0, 0.44, 0.42, BOIS2)
        c.rect(0, 0.40, 0.52, 0.05, BOIS)
        c.rect(0, 0.14, 0.34, 0.14, BOIS, t=FIN)
        c.ell(0, 0.21, 0.022, 0.022, OR, t=FIN)
        with c.a(0.02, 0.45):
            gramophone(c)
    with c.a(0.76, 0):
        valise(c, 0x9C6238, 0.50, 0.30)
        with c.a(0.02, 0.30):
            valise(c, 0x5C6E7A, 0.42, 0.24)
        with c.a(0.0, 0.60):
            vase(c, 0x3F78A6, 0.34)
    with c.a(1.24, 0):
        lampe(c, 0.92, 0xD98C5A)
    corde(c, 0.92, 1.60)
    cadre(c, 0.92, 1.06, 0.44, 0.54, 0x55483E)
    with c.a(0.92, 1.12, 0.92):
        tete(c, 0xCFCFD6, 3, 0.40, PEAU, True)


def disquaire(c):
    # Les bacs, les pochettes de face, la platine qui tourne, et le grand microsillon pendu.
    for k in range(5):
        with c.a(-1.18 + 0.57 * k, 0.0):
            for j in range(3):
                with c.a(0.035 * (j - 1), 0.12 + 0.035 * (2 - j), 1.0, (j - 1) * 3):
                    pochette(c, VIVES[(k * 3 + j * 2) % 8] if (k + j) % 3 else SAGES[(k + j) % 7], (k + j * 2) % 5, 0.40, j == 0)
            caisse_bois(c, 0.54, 0.27)
    tablette(c, -1.46, -0.02, 0.92, BOIS2)
    for k, (col, m) in enumerate(((0xE0508A, 3), (0x2F5F8A, 2), (0xE9B53C, 0))):
        with c.a(-1.26 + 0.44 * k, 0.92):
            pochette(c, col, m, 0.36, True)
    tablette(c, 0.74, 1.46, 0.86, BOIS2)
    with c.a(1.10, 0.86):
        platine(c, 0.52)
    corde(c, 0.36, 1.50)
    disque(c, 0.36, 1.18, 0.34, 0xF2C53C)
    corde(c, 1.10, 1.52)
    with c.a(1.10, 1.22):
        casque(c, 0.13, ROUGE)


def patissier(c):
    c.rect(0, 0, 2.9, 0.12, 0xF6D8DE)
    with c.a(-1.10, 0.12):
        gateau(c, 4, 0.58, 0.17, (0xF7D9DF, BLANC))
        for s in (-1, 1):              # les mariés, au sommet
            c.rect(s * 0.035, 0.76, 0.05, 0.12, NOIR if s < 0 else BLANC, t=FIN)
            c.ell(s * 0.035, 0.90, 0.028, 0.03, PEAU, t=FIN)
    with c.a(-0.36, 0.12):             # la pièce montée
        for j in range(6):
            n = 6 - j
            for i in range(n):
                c.ell((i - (n - 1) / 2) * 0.092, 0.05 + 0.088 * j, 0.052, 0.050, PAIN)
        coeur(c, 0, 0.62, 0.06)
    with c.a(0.28, 0.12):
        c.rect(0, 0, 0.60, 0.03, BLANC)
        for j in range(4):
            n = 5 - j
            for i in range(n):
                with c.a((i - (n - 1) / 2) * 0.118, 0.03 + 0.092 * j):
                    macaron(c, (0xF29DB2, 0xA8D08A, 0xF3DC7A, 0xC49AD8)[(i + j) % 4], 0.056)
    with c.a(1.04, 0.12):
        c.rect(0, 0, 0.78, 0.03, ZINC)
        for k in range(3):
            with c.a(-0.25 + 0.25 * k, 0.03):
                eclair(c, (0x5C3322, 0xD98C3A, 0xF29DB2)[k], 0.22)
        c.rect(0, 0.16, 0.05, 0.18, ZINC)
        c.rect(0, 0.34, 0.68, 0.03, ZINC)
        for k in range(3):
            with c.a(-0.21 + 0.21 * k, 0.37):
                cupcake(c, (ROSE, 0xA8D08A, 0xF3DC7A)[k], 0.08)
    tablette(c, -0.72, 1.46, 1.06, BOIS2)
    for k in range(4):
        with c.a(-0.46 + 0.54 * k, 1.06):
            if k % 2:
                boite_cadeau(c, 0x5C2F2A, 0.30, OR)
            else:
                tarte(c, 0.18, (0xD9483B, 0xE8A93A)[k // 2])


def opticien(c):
    c.rect(0, 0, 2.5, 0.16, BLANC)
    gradin(c, -0.42, 2.0, 0.12, 0xDDE8EC, 3, 0.22)
    monts = [NOIR, ROUGE, BLEU, OR, 0x7A4A2C, VERT, VIOLET, ORANGE]
    for j in range(3):
        for i in range(5):
            with c.a(-1.20 + 0.39 * i, 0.20 + 0.22 * j):
                lunettes(c, 0.27, monts[(i * 3 + j) % 8], (0xCFE8F0, 0x5A6A78, 0xF2D8A0)[(i + j) % 3])
    with c.a(1.04, 0.0, 1.5):
        tete(c, 0x4A3A5A, 1, 0.40)
        with c.a(0, 0.275):
            lunettes(c, 0.26, ROUGE, VERRE)
    corde(c, -0.86, 1.30)
    corde(c, -0.02, 1.30)
    with c.a(-0.44, 1.18, 1.0):
        lunettes(c, 0.98, NOIR, VERRE)
    affiche(c, 1.10, 0.92, 0.46, 0.66, BLANC, NOIR)
    for k, (t, h) in enumerate((("R", 0.15), ("ENE", 0.10), ("MYOPE", 0.07))):
        c.texte(1.10, 1.44 - 0.17 * k, t, h, NOIR)


def creperie(c):
    nappe(c, 0, 2.9, 0.16, 0x2E4A7A)
    with c.a(-0.96, 0.16):             # le billig et sa crêpe
        c.rect(0, 0, 0.56, 0.10, FER)
        c.ell(0, 0.13, 0.40, 0.07, NOIR)
        c.ell(0, 0.145, 0.34, 0.052, 0xF0C878)
        for x, y in ((-0.14, 0.15), (0.06, 0.13), (0.17, 0.155)):
            c.ell(x, y, 0.035, 0.010, 0xC98A3C, t=0)
        with c.a(0.0, 0.10):
            vapeur(c, 0.34)
    with c.a(-0.20, 0.16):
        c.ell(0, 0.015, 0.26, 0.022, BLANC)
        for k in range(8):
            c.ell(0.006 * (k % 3 - 1), 0.035 + 0.022 * k, 0.21, 0.026, (0xE7B45E, 0xF3CF86)[k % 2], t=FIN)
        c.rect(0.02, 0.20, 0.08, 0.045, 0xFFF0A8)
    with c.a(0.36, 0.16):
        bouteille(c, 0x5B7A3A, 0.52, 0.13, CREME, OR)
    for k in range(2):
        with c.a(0.66 + 0.26 * k, 0.16):
            c.poly([(-0.06, 0), (0.06, 0), (0.115, 0.11), (-0.115, 0.11)], 0xC98A5A, rond=0.02)
            c.ell(0, 0.11, 0.105, 0.02, 0xF0C050, t=FIN)
    with c.a(1.24, 0.16):              # la coiffe bigoudène
        tete(c, 0x7A4528, 3, 0.44)
        c.rect(0, 0.41, 0.20, 0.62, BLANC, r=0.04)
        for y in (0.55, 0.70, 0.85):
            c.trait([(-0.07, y), (0.07, y)])
    corde(c, -0.42, 1.52)
    with c.a(-0.42, 1.52, 1.0, 180):
        c.fil([(0, 0), (0, 0.24)], 0.035, BOIS)
        c.ell(0, 0.46, 0.22, 0.22, FER)
        c.ell(0, 0.46, 0.17, 0.17, 0xF0C878, t=FIN)
    guirlande(c, 0.10, 1.46, 1.58, [0x2E4A7A, BLANC])


def boucherie(c):
    c.rect(0, 1.50, 2.94, 0.045, ZINC)
    for x in (-1.25, -0.85, 0.95):
        with c.a(x, 0.90, 1.18):
            jambon(c, 0.52)
    for x, n in ((-0.48, 6), (0.52, 7), (1.34, 5)):
        with c.a(x, 1.48):
            saucisses(c, n, 0xB5483A if n != 7 else 0x8F3A30)
    with c.a(0.02, 0.62, 1.7):
        tete_de_cochon(c)
    c.rect(0, 0, 2.9, 0.16, BLANC)
    for k in range(4):
        x = -1.08 + 0.72 * k
        c.rect(x, 0.16, 0.64, 0.035, ZINC)
        with c.a(x, 0.195):
            if k % 2 == 0:
                for i in range(3):
                    with c.a(-0.20 + 0.20 * i, 0.0):
                        steak(c, 0.20)
                for i in range(2):
                    with c.a(-0.10 + 0.20 * i, 0.06):
                        steak(c, 0.20, 0xD9584A)
            elif k == 1:                # le rôti ficelé
                c.rect(0, 0, 0.46, 0.20, 0xB5483A, r=0.09)
                for i in range(5):
                    c.trait([(-0.16 + 0.08 * i, 0.005), (-0.16 + 0.08 * i, 0.195)], 0.016)
            else:
                for i in range(4):
                    c.fil([(-0.20, 0.03 + 0.055 * i), (0.20, 0.03 + 0.055 * i)], 0.055, (0xD98A7A, 0xC46A5A)[i % 2])
        prix(c, x, 0.03, 0.18)
    for k in range(12):
        c.poly([(-1.40 + 0.25 * k, 0.16), (-1.34 + 0.25 * k, 0.24), (-1.28 + 0.25 * k, 0.16)], VERT, t=FIN)


def poissonnerie(c):
    c.poly([(-1.46, 0), (1.46, 0), (1.46, 0.34), (1.0, 0.44), (0.4, 0.37), (-0.2, 0.47), (-0.8, 0.38), (-1.46, 0.45)], 0xE4F4FA, rond=0.03)
    for k in range(26):
        x, y = -1.40 + 0.11 * k, 0.05 + 0.10 * (k * 7 % 4)
        c.poly([(x, y), (x + 0.05, y + 0.015), (x + 0.035, y + 0.05)], 0xBCDDEA, t=0)
    for x, y, l, col, a, m in ((-1.06, 0.36, 0.62, 0x8FB2C4, 6, 0), (-0.40, 0.20, 0.50, 0xE8926A, -5, 0), (-0.98, 0.13, 0.44, 0x6A8AA8, 3, 1), (0.30, 0.38, 0.58, 0x7F9A6A, 4, 1),
                               (1.18, 0.14, 0.44, 0xD9676A, 8, 0)):
        with c.a(x, y, 1.0, a, bool(m)):
            poisson(c, l, col)
    with c.a(0.50, 0.19, 1.10):
        homard(c)
    with c.a(1.12, 0.40):
        panier(c, 0.46, 0.17)
        for k in range(5):
            c.ell(-0.17 + 0.085 * k, 0.18 + 0.015 * (k % 2), 0.055, 0.032, 0xA9A6A0)
    for x, y in ((-0.10, 0.40), (0.02, 0.06), (0.86, 0.34)):
        c.ell(x, y, 0.055, 0.045, JAUNE)
    for i in range(12):                # le filet et ses flotteurs
        c.trait([(-1.46 + 0.26 * i, 1.68), (-1.46 + 0.26 * i + 0.30, 1.22 + 0.10 * math.cos(i))], 0.010)
        c.trait([(-1.20 + 0.26 * i, 1.68), (-1.20 + 0.26 * i - 0.30, 1.22 + 0.10 * math.cos(i))], 0.010)
    for k in range(6):
        c.ell(-1.22 + 0.49 * k, 1.26 + 0.05 * (k % 2), 0.06, 0.05, ORANGE if k % 2 else ROUGE)
    with c.a(0.0, 0.86):               # la bouée
        c.ell(0, 0.10, 0.23, 0.23, ROUGE)
        for a in (0, 90, 180, 270):
            with c.a(0, 0.10, 1.0, a + 45):
                c.rect(0, 0.115, 0.10, 0.115, BLANC, t=0)
        c.ell(0, 0.10, 0.11, 0.11, 0xD6C8B2)
        c.trait([(x, y + 0.10) for x, y in cercle(30, 0.23)], 0.02)


def caviste(c):
    vins = [(0x4A1F2E, 0xF3E6C8), (0x35573C, 0xF3E6C8), (0xD9C46A, 0xFBF8F0), (0x5A2438, 0xE4B23C)]
    with c.a(-1.02, 0):
        tonneau(c, 0.62)
        for k in range(3):
            with c.a(-0.14 + 0.14 * k, 0.62):
                bouteille(c, vins[k][0], 0.42, 0.105, vins[k][1])
    with c.a(-0.12, 0):
        caisse_bois(c, 0.82, 0.24)
        for k in range(6):
            with c.a(-0.32 + 0.128 * k, 0.24):
                bouteille(c, vins[k % 4][0], 0.44, 0.11, vins[k % 4][1], ROUGE if k % 2 else OR)
    with c.a(0.98, 0):
        c.rect(0, 0, 0.86, 0.80, BOIS2)
        for j in range(3):
            for i in range(4):
                x, y = -0.30 + 0.20 * i, 0.14 + 0.25 * j
                c.ell(x, y, 0.088, 0.088, 0x3A261C, t=FIN)
                c.ell(x, y, 0.060, 0.060, vins[(i + j) % 4][0], t=FIN)
                c.ell(x, y, 0.026, 0.026, ROUGE if (i + j) % 2 else OR, t=0)
        for k in range(3):
            with c.a(-0.25 + 0.25 * k, 0.80, 1.35):
                verre_a_pied(c, (0x9C2F45, 0xF0D878, 0xE8909A)[k], 0.19)
    with c.a(0.12, 1.34):              # la grappe
        corde(c, 0, 0.10)
        c.poly([(-0.04, 0.10), (-0.20, 0.20), (-0.22, 0.04), (-0.08, 0.02)], 0x5C9A4A)
        for j, n in enumerate((5, 4, 3, 2, 1)):
            for i in range(n):
                c.ell((i - (n - 1) / 2) * 0.085, 0.02 - 0.072 * j, 0.047, 0.047, 0x6A3F7E)


def superette(c):
    c.rect(0, 0, 2.9, 0.08, 0xE9E2D4)
    for j in range(5):
        n = 6 - j
        for i in range(n):
            with c.a(-0.98 + (i - (n - 1) / 2) * 0.135, 0.08 + 0.165 * j):
                boite_conserve(c, (ROUGE, 0x2F8F4A, JAUNE)[(i + j) % 3], 0.16, 0.128)
    for k in range(5):
        x = -0.36 + 0.20 * k
        c.rect(x, 0.08, 0.18, 0.34, VIVES[(k * 3) % 8])
        c.ell(x, 0.28, 0.06, 0.05, BLANC, t=0)
        c.rect(x, 0.13, 0.12, 0.05, clair(VIVES[(k * 3) % 8], 0.6), t=0)
    for k in range(4):
        with c.a(0.78 + 0.18 * k, 0.08):
            bouteille(c, (0xF7F7F2, 0x7CC3E0, 0xF29A3A, 0x7CC3E0)[k], 0.42, 0.13, (BLEU, BLANC, JAUNE, BLANC)[k], (BLEU, BLEU, ROUGE, BLEU)[k])
    tablette(c, -0.42, 1.46, 0.72, ZINC)
    for k in range(4):                 # les rouleaux
        c.rect(-0.26 + 0.17 * (k % 2), 0.72 + 0.16 * (k // 2), 0.16, 0.155, BLANC)
        c.ell(-0.26 + 0.17 * (k % 2), 0.80 + 0.16 * (k // 2), 0.030, 0.030, 0xC9B48C, t=FIN)
    for k in range(5):
        with c.a(0.20 + 0.17 * k, 0.72):
            bocal(c, (0xC8562E, 0x7FA84A, 0xE8B83C, 0xA8324A, 0xD98C3A)[k], 0.20, 0.13)
    with c.a(1.24, 0.72):
        c.rect(0, 0, 0.26, 0.30, 0xE8B83C)
        c.texte(0, 0.15, "SEL", 0.09, BLANC)
    for x in (-0.60, 0.30):
        corde(c, x, 1.46)
    c.rect(-0.15, 1.20, 1.06, 0.30, JAUNE)
    c.texte(-0.15, 1.35, "PROMO", 0.19, ROUGE)


def traiteur(c):
    c.rect(0, 0, 2.9, 0.14, BLANC)
    with c.a(-1.06, 0.14):             # le pâté en croûte
        c.rect(0, 0, 0.62, 0.03, ZINC)
        c.rect(0, 0.03, 0.54, 0.24, PAIN, r=0.04)
        c.rect(0.15, 0.06, 0.20, 0.18, 0xC47A6A, r=0.02, t=FIN)
        for x, y in ((0.10, 0.12), (0.18, 0.18), (0.20, 0.10)):
            c.ell(x, y, 0.018, 0.018, 0x7FA84A, t=0)
        for k in range(3):
            c.trait([(-0.22 + 0.10 * k, 0.08), (-0.16 + 0.10 * k, 0.22)], 0.016)
    with c.a(-0.24, 0.14):             # le saumon
        c.ell(0, 0.03, 0.44, 0.04, ZINC)
        with c.a(0.02, 0.13):
            poisson(c, 0.72, 0xF08A6A)
        for x in (-0.28, 0.30):
            c.ell(x, 0.06, 0.045, 0.03, JAUNE)
    with c.a(0.52, 0.14):
        with c.a(0, 0, 0.95):
            c.rect(0, 0, 0.36, 0.05, BOIS2)
            with c.a(-0.20, 0.10, 1.0, -68):
                jambon(c, 0.52)
    for k in range(4):
        with c.a(0.93 + 0.155 * k, 0.14):
            bocal(c, (0x7FA84A, 0xC8562E, 0x5A3A2A, 0xE8B83C)[k], 0.25, 0.14)
    tablette(c, -1.42, 1.42, 0.84, BOIS2)
    for k in range(5):
        with c.a(-1.26 + 0.14 * k, 0.84):
            bouteille(c, (0x9AAE3A, 0x35573C)[k % 2], 0.36, 0.09, CREME, OR)
    for k in range(4):
        with c.a(-0.36 + 0.24 * k, 0.84):
            c.rect(0, 0, 0.22, 0.13, (0x8A3A2E, 0x31473D)[k % 2], r=0.015)
            c.rect(0, 0.13, 0.24, 0.035, OR)
    with c.a(1.00, 0.84):
        for j, n in enumerate((4, 3, 2, 1)):
            for i in range(n):
                with c.a((i - (n - 1) / 2) * 0.16, 0.085 * j):
                    c.rect(0, 0, 0.13, 0.05, PAIN, r=0.012)
                    c.ell(0, 0.058, 0.045, 0.026, (0xF08A6A, NOIR, VERT)[(i + j) % 3], t=FIN)


def glacier(c):
    with c.a(-1.10, 0.02, 1.62):
        cornet(c)
    c.rect(0.42, 0, 1.96, 0.36, 0xBFE8EA)
    for k in range(6):
        x = -0.38 + 0.32 * k
        c.ell(x, 0.40, 0.135, 0.075, (0xF6E3B0, 0xF29DB2, 0x8A5A3A, 0xA8D88A, 0x7FC4E8, 0xF2A23A)[k])
        c.rect(x, 0.30, 0.29, 0.10, ZINC)
        c.fil([(x + 0.05, 0.44), (x + 0.12, 0.58)], 0.022, ZINC, t=FIN)
    for k in range(3):                 # les coupes
        with c.a(-0.18 + 0.60 * k, 0.70, 1.0):
            c.ell(0, 0.01, 0.10, 0.015, VERRE, t=FIN)
            c.rect(0, 0.01, 0.03, 0.10, VERRE, t=FIN)
            c.poly([(-0.05, 0.10), (0.05, 0.10), (0.14, 0.30), (-0.14, 0.30)], VERRE)
            for i, col in enumerate((0xF29DB2, 0xF6E3B0, 0x8A5A3A)):
                c.ell(-0.075 + 0.075 * i, 0.32 + 0.05 * (i == 1), 0.062, 0.058, col)
            c.ell(0.0, 0.44, 0.03, 0.03, ROUGE)
            c.fil([(0.09, 0.36), (0.17, 0.52)], 0.035, PAIN, t=FIN)
    tablette(c, -0.56, 1.42, 0.70, BLANC)
    for k in range(5):                 # les bâtonnets
        with c.a(-0.36 + 0.40 * k, 1.28):
            corde(c, 0, 0.26)
            c.rect(0, -0.12, 0.028, 0.12, OSIER, t=FIN)
            c.rect(0, -0.02, 0.13, 0.28, (ROSE, 0x7FC4E8, 0x5C3322, JAUNE, 0xA8D88A)[k], r=0.06)


def salon_the(c):
    nappe(c, 0, 2.9, 0.12, 0x9CB59A)
    with c.a(-1.06, 0.12, 1.55):
        theiere(c, 0x5B8FA8)
        with c.a(0.21, 0.22):
            vapeur(c, 0.18)
    for k in range(2):
        with c.a(-0.52 + 0.24 * k, 0.12):
            tasse(c, (BLANC, ROSE)[k], 0.085)
    with c.a(0.36, 0.12):              # les gâteaux à étages
        for j, l in enumerate((0.66, 0.50, 0.34)):
            c.rect(0, 0.30 * j, 0.03, 0.30, OR, t=FIN)
            c.rect(0, 0.05 + 0.30 * j, l, 0.025, BLANC)
            n = 4 - j
            for i in range(n):
                with c.a((i - (n - 1) / 2) * 0.155, 0.075 + 0.30 * j):
                    (cupcake if (i + j) % 2 else macaron)(c, (ROSE, 0xA8D08A, 0xF3DC7A, 0xC49AD8)[(i + 2 * j) % 4], 0.062)
        c.ell(0, 1.00, 0.04, 0.05, OR, t=FIN)
    for k in range(4):
        with c.a(0.86 + 0.17 * k, 0.12):
            c.rect(0, 0, 0.15, 0.24, (0x3F6A60, 0x8A3A3A, 0xC79A46, 0x4A4F7A)[k])
            c.rect(0, 0.07, 0.15, 0.10, CREME, t=FIN)
            c.rect(0, 0.23, 0.13, 0.045, OR, t=FIN)
    tablette(c, 0.80, 1.46, 0.66, BOIS2)
    with c.a(1.12, 0.66, 1.05):
        theiere(c, ROSE)
    c.rect(0, 1.42, 2.94, 0.025, OR, t=FIN)
    for k in range(12):
        x = -1.34 + 0.243 * k
        c.poly([(x - 0.12, 1.44), (x + 0.12, 1.44), (x + 0.10, 1.24), (x, 1.17), (x - 0.10, 1.24)], BLANC, t=FIN)
        c.ell(x, 1.29, 0.03, 0.03, 0xD9D2C4, t=0)


def pizzeria(c):
    with c.a(-0.98, 0):                # le four
        c.poly([(x, max(y, 0)) for x, y in cercle(26, 0.50, 0.92, 0, 180)], 0xB5553A)
        for j in range(6):
            for i in range(5):
                x, y = -0.42 + 0.20 * i + 0.10 * (j % 2), 0.12 + 0.13 * j
                if max(abs(x - 0.02), abs(x + 0.10)) < 0.47 * math.sqrt(1 - (y / 0.94) ** 2):
                    c.trait([(x, y), (x + 0.08, y)], 0.010)
        c.poly([(x, max(y, 0) + 0.20) for x, y in cercle(22, 0.30, 0.38, 0, 180)], 0x2A1C1A)
        for x, h, col in ((-0.14, 0.20, ORANGE), (0.02, 0.28, ORANGE), (0.16, 0.18, ORANGE), (0.0, 0.17, JAUNE), (-0.12, 0.11, JAUNE), (0.13, 0.10, JAUNE)):
            c.poly([(x - 0.07, 0.22), (x + 0.07, 0.22), (x + 0.03, 0.22 + h * 0.6), (x, 0.22 + h)], col, t=0, rond=0.02)
        c.rect(0, 0.17, 0.72, 0.05, 0xD9CBB4)
    nappe(c, 0.52, 1.90, 0.22, ROUGE)
    with c.a(0.16, 0.50, 1.18):
        pizza(c, 0.25)
    with c.a(0.62, 0.22):              # la fiasque et sa bougie
        c.poly([(-0.045, 0.24), (0.045, 0.24), (0.025, 0.40), (0.025, 0.50), (-0.025, 0.50), (-0.025, 0.40)], 0x35573C)
        c.ell(0, 0.14, 0.13, 0.145, OSIER)
        c.trait([(-0.12, 0.17), (0.12, 0.17)])
        with c.a(0, 0.49):
            bougie(c, 0.12, ROUGE)
    with c.a(1.12, 0.52, 1.1, 14):
        pizza(c, 0.23)
    for x, j in ((-0.24, 0), (0.30, 1), (0.84, 0)):
        with c.a(x, 1.46):
            corde(c, 0, 0)
            for k in range(6):
                c.ell(0.05 * (1 if k % 2 else -1), -0.06 - 0.055 * k, 0.05, 0.048, (ROUGE, BLANC)[j], t=FIN)
    for k, col in enumerate((VERT, BLANC, ROUGE)):
        c.rect(1.14 + 0.12 * k, 1.16, 0.12, 0.30, col)


def bistrot(c):
    c.rect(-0.36, 0.0, 1.70, 0.10, BOIS2)
    c.poly([(-1.22, 0.42), (0.50, 0.42), (0.56, 0.10), (-1.28, 0.10)], BLANC)
    for x in (-0.95, -0.60, -0.15, 0.22):
        c.trait([(x, 0.40), (x * 1.04, 0.12)])
    c.rect(-0.36, 0.40, 1.78, 0.04, BLANC)
    for x in (-0.92, 0.20):
        c.ell(x, 0.46, 0.19, 0.03, BLANC)
        c.ell(x, 0.465, 0.12, 0.018, 0xE4ECEE, t=FIN)
        c.fil([(x - 0.25, 0.46), (x - 0.25, 0.60)], 0.016, ZINC, t=FIN)
        c.fil([(x + 0.25, 0.46), (x + 0.25, 0.60)], 0.016, ZINC, t=FIN)
        c.poly([(x - 0.07, 0.48), (x + 0.07, 0.48), (x, 0.66)], ROUGE)
    for x in (-0.60, -0.06):
        with c.a(x, 0.44, 1.35):
            verre_a_pied(c, 0x9C2F45, 0.19)
    with c.a(-0.34, 0.44):
        bouteille(c, 0x35573C, 0.46, 0.115)
    with c.a(0.98, 0.0, 1.0):
        panneau_craie(c, 0.66, 0.98, 4)
        c.rect(0, 0.72, 0.50, 0.19, 0x2F3B38, t=0)
        c.texte(0, 0.81, "MENU", 0.13, BLANC)
    c.rect(0, 1.30, 2.94, 0.025, OR, t=FIN)
    for k in range(10):
        x = -1.32 + 0.293 * k
        c.rect(x, 1.06, 0.28, 0.25, (ROUGE if k % 2 else BLANC), t=FIN)
        c.ell(x, 1.06, 0.14, 0.05, (ROUGE if k % 2 else BLANC), t=FIN)
    for x in (-0.92, 0.20):
        with c.a(x, 0):
            suspension(c, 1.42, 0x3F6A60, 0.15)


def japonais(c):
    c.rect(0, 0, 2.9, 0.12, 0x3A2A28)
    with c.a(-1.10, 0.12, 1.42):
        chat_porte_bonheur(c, 0.44)
    c.poly([(-0.72, 0.12), (0.44, 0.12), (0.56, 0.28), (-0.84, 0.28)], BOIS, rond=0.03)
    for k in range(8):
        with c.a(-0.68 + 0.155 * k, 0.28):
            sushi(c, k)
    for k in range(6):
        with c.a(-0.54 + 0.165 * k, 0.38):
            sushi(c, k + 3)
    with c.a(0.98, 0.12, 1.45):
        bol(c, 0.17, 0x2B2933)
    for x in (-0.36, 0.52):
        with c.a(x, 0):
            lanterne(c, 0.78, 0xF6EBD0, 0.15)
    for k in range(5):
        x = -1.17 + 0.585 * k
        c.rect(x, 1.18, 0.56, 0.42, 0x2A3F78)
        c.ell(x, 1.38, 0.13, 0.13, BLANC, t=0)
        c.ell(x, 1.38, 0.085, 0.085, 0x2A3F78 if k % 2 else ROUGE, t=0)
    c.rect(0, 1.60, 2.94, 0.04, BOIS)


def asiatique(c):
    c.rect(0, 0, 2.9, 0.12, 0x8E2B2B)
    with c.a(-0.92, 0.12, 1.75):
        bol(c, 0.19)
    with c.a(-0.88, 0.62):
        vapeur(c, 0.40)
    with c.a(0.04, 0.12):              # les paniers à vapeur
        for k in range(3):
            c.rect(0, 0.15 * k, 0.56, 0.15, OSIER, r=0.012)
            for i in range(-3, 4):
                c.trait([(i * 0.08, 0.15 * k + 0.02), (i * 0.08, 0.15 * k + 0.13)], 0.009)
        c.ell(0, 0.46, 0.27, 0.05, clair(OSIER, 0.2))
        for k in range(3):
            c.ell(-0.13 + 0.13 * k, 0.52, 0.065, 0.055, BLANC)
    with c.a(0.76, 0.12):
        for k in range(4):
            c.ell(-0.20 + 0.13 * k, 0.05, 0.07, 0.05, 0xE8B45A)
        c.ell(0, 0.01, 0.34, 0.02, BLANC, t=FIN)
    with c.a(1.18, 0.86):              # le canard laqué
        corde(c, 0, 0.42)
        c.fil([(0, 0.40), (-0.05, 0.30), (0.0, 0.20)], 0.055, 0xA8482A)
        c.ell(0, 0.02, 0.15, 0.22, 0xA8482A)
        c.ell(0.05, 0.08, 0.04, 0.09, 0xD0713E, t=0)
        c.fil([(-0.05, -0.18), (-0.07, -0.30)], 0.03, OSIER, t=FIN)
        c.fil([(0.05, -0.18), (0.07, -0.30)], 0.03, OSIER, t=FIN)
    with c.a(1.18, 0.12):
        vase(c, 0x3F78A6, 0.34)
    for x in (-1.24, -0.42, 0.40):
        with c.a(x, 0):
            lanterne(c, 1.02 if x != -0.42 else 1.12, 0xD8362B, 0.19)


def monde(c):
    c.rect(0, 0, 2.9, 0.10, 0xC46A24)
    for k, col in enumerate((0xE9A52E, 0xC8412E, 0x8A5A2A, 0xE8C83C, 0x7A9A3C)):
        with c.a(-1.18 + 0.36 * k, 0.10):
            c.poly([(-0.15, 0.20), (0.15, 0.20), (0, 0.42)], col, rond=0.02)
            c.poly([(-0.14, 0), (0.14, 0), (0.17, 0.20), (-0.17, 0.20)], 0xE4D3B0, rond=0.03)
            c.rect(0, 0.17, 0.36, 0.05, 0xD6C096)
    for x, col in ((0.78, 0xB5532E), (1.20, 0x2F6B8A)):
        with c.a(x, 0.10):             # les plats à tajine
            c.poly([(-0.20, 0.10), (0.20, 0.10), (0.05, 0.40), (0.05, 0.47), (-0.05, 0.47), (-0.05, 0.40)], col, rond=0.02)
            c.trait([(-0.13, 0.20), (0.13, 0.20)], 0.018)
            c.poly([(-0.16, 0), (0.16, 0), (0.23, 0.11), (-0.23, 0.11)], col)
    tablette(c, -1.42, 0.40, 0.82, BOIS2)
    with c.a(-1.12, 0.82, 1.15):
        theiere(c, 0xC9CED4)
    for k in range(4):
        x = -0.72 + 0.15 * k
        c.poly([(x - 0.04, 0.82), (x + 0.04, 0.82), (x + 0.055, 0.98), (x - 0.055, 0.98)], (ROUGE, VERT, BLEU, OR)[k])
    with c.a(0.14, 0.82):              # le cactus
        c.rect(0, 0, 0.20, 0.14, 0xC0603C)
        c.fil([(0, 0.14), (0, 0.42)], 0.11, VERT)
        c.fil([(-0.05, 0.22), (-0.14, 0.24), (-0.14, 0.34)], 0.065, VERT)
        c.fil([(0.05, 0.27), (0.14, 0.29), (0.14, 0.38)], 0.065, VERT)
    for x, col in ((0.62, 0x2A6F86), (0.96, 0xD9772B), (1.30, 0x8E3B6A)):
        corde(c, x, 1.40)
        c.poly([(x - 0.10, 1.20), (x, 1.02), (x + 0.10, 1.20), (x + 0.06, 1.36), (x - 0.06, 1.36)], col)
        c.ell(x, 1.21, 0.04, 0.05, 0xFFF0A8, t=FIN)


def burger_(c):
    with c.a(-0.86, 0.0, 1.0):
        c.rect(0, 0, 1.0, 0.06, ZINC)
    with c.a(-0.86, 0.06, 1.0):
        burger(c, 0.90)
    with c.a(0.14, 0, 1.55):
        frites(c, 0.36)
    with c.a(0.70, 0, 1.5):
        gobelet(c, 0.36, BLEU)
    with c.a(1.16, 0):                 # le hot-dog
        c.ell(0, 0.02, 0.30, 0.025, BLANC)
        c.rect(0, 0.03, 0.50, 0.13, PAIN, r=0.06)
        c.fil([(-0.24, 0.15), (0.24, 0.15)], 0.085, 0xB5483A)
        c.trait([(-0.20 + 0.05 * k, 0.17 + (0.02 if k % 2 else -0.012)) for k in range(9)], 0.022)
    c.rect(0.62, 1.12, 1.50, 0.46, ROUGE)
    c.rect(0.62, 1.16, 1.40, 0.38, 0x2B2933, t=FIN)
    c.texte(0.62, 1.42, "LE ROYAL", 0.15, JAUNE)
    c.texte(0.62, 1.245, "DEUX ÉTAGES, PAS D'ASCENSEUR", 0.082, BLANC)
    for x in (0.0, 1.24):
        corde(c, x, 1.58)


def kebab(c):
    with c.a(-0.94, 0):                # la broche
        c.rect(0, 0, 0.62, 0.10, ZINC)
        c.rect(0.30, 0.10, 0.07, 1.20, ZINC)
        for k in range(5):
            c.rect(0.265, 0.22 + 0.20 * k, 0.03, 0.12, ORANGE, t=0)
        c.fil([(0, 0.10), (0, 1.36)], 0.028, FER, t=FIN)
        c.poly([(-0.10, 0.20), (0.10, 0.20), (0.24, 1.0), (0.20, 1.18), (-0.20, 1.18), (-0.24, 1.0)], 0xB5673A, rond=0.03)
        for k in range(6):
            w = 0.10 + 0.022 * k
            c.trait([(-w, 0.32 + 0.13 * k), (-w * 0.2, 0.28 + 0.13 * k), (w, 0.33 + 0.13 * k)], 0.015)
        c.ell(0, 1.26, 0.09, 0.08, ROUGE)
    for k, col in enumerate((0x6FB04A, 0xD8462F, 0xC9A0D0, 0xF2D23C)):
        x = -0.26 + 0.33 * k
        c.rect(x, 0, 0.31, 0.16, ZINC)
        for i in range(4):
            c.ell(x - 0.10 + 0.067 * i, 0.17 + 0.02 * (i % 2), 0.045, 0.035, col, t=FIN)
    for k in range(3):                 # les sandwichs dressés
        with c.a(-0.10 + 0.46 * k, 0.44, 1.0):
            c.poly([(-0.17, 0), (0.17, 0), (0.24, 0.17), (-0.24, 0.17)], 0xF1D9A8, rond=0.04)
            for i in range(5):
                c.ell(-0.16 + 0.08 * i, 0.18 + 0.015 * (i % 2), 0.05, 0.04, (0x6FB04A, 0xB5673A, 0xD8462F)[i % 3], t=FIN)
    tablette(c, -0.44, 1.10, 0.44, ZINC)
    with c.a(1.24, 0, 1.2):
        frites(c, 0.36, JAUNE)
    c.rect(0.52, 0.98, 1.46, 0.50, ROUGE)
    c.texte(0.52, 1.23, "SAUCE BLANCHE", 0.15, JAUNE)


def tabac(c):
    c.rect(0, 0, 2.9, 0.10, BOIS2)
    for j in range(3):                 # les journaux en étages
        for i in range(4):
            x, y = -1.22 + 0.31 * i, 0.10 + 0.34 * j
            c.rect(x, y, 0.28, 0.36, BLANC if (i + j) % 3 else 0xF6E3B8)
            c.rect(x, y + 0.27, 0.22, 0.05, (ROUGE, NOIR, BLEU)[(i + j) % 3], t=0)
            c.rect(x - 0.045, y + 0.12, 0.13, 0.12, clair((BLEU, VERT, ORANGE)[(i * 2 + j) % 3], 0.3), t=0)
    with c.a(0.36, 0.10, 1.5):         # la grande pipe
        c.fil([(-0.17, 0.30), (0.02, 0.22), (0.10, 0.10)], 0.035, NOIR)
        c.poly([(0.02, 0.06), (0.20, 0.06), (0.23, 0.26), (0.03, 0.26)], 0x8A4A2A, rond=0.05)
        c.ell(0.13, 0.26, 0.10, 0.02, NOIR)
    for k in range(3):
        c.ell(0.62 - 0.05 * k, 0.66 + 0.11 * k, 0.055 + 0.015 * k, 0.04 + 0.01 * k, 0xE4E4EA, t=FIN)
    for k in range(4):                 # les bocaux de bonbons
        with c.a(0.86 + 0.18 * k, 0.10):
            bocal(c, (ROSE, 0xF2D23C, 0x7FC4E8, ORANGE)[k], 0.24, 0.16)
    tablette(c, 0.72, 1.46, 0.52, BOIS2)
    for k in range(5):
        c.rect(0.82 + 0.14 * k, 0.52, 0.12, 0.20, (0xC8342F, 0x27405E, 0x3F7D5C, 0xE0A92E, 0x7A4A8A)[k])
        c.rect(0.82 + 0.14 * k, 0.60, 0.08, 0.05, BLANC, t=0)
    for x in (0.80, 1.38):
        corde(c, x, 1.48)
    c.rect(1.09, 1.12, 0.74, 0.36, JAUNE)
    c.texte(1.09, 1.30, "LOTERIE", 0.15, ROUGE)


def banque(c):
    c.rect(0, 0, 2.9, 0.12, 0xDDE2E6)
    with c.a(-0.96, 0.12, 1.45):
        tirelire(c)
    for k, n in enumerate((3, 6, 9, 12)):
        with c.a(-0.14 + 0.17 * k, 0.12):
            pieces(c, n, 0.07)
    with c.a(1.10, 0.12):
        plante(c, 0.62, 0x4C8F50, BLANC)
    affiche(c, 0.02, 0.78, 0.56, 0.78, BLEU)
    c.texte(0.02, 1.26, "3 %", 0.24, JAUNE)
    c.texte(0.02, 0.98, "OU MOINS", 0.075, BLANC)
    affiche(c, 0.70, 0.78, 0.56, 0.78, VERT)
    with c.a(0.70, 0.90, 0.92):
        maison(c, 0.40)


def assurance(c):
    c.rect(0, 0, 2.9, 0.12, 0xDDE2E6)
    with c.a(-0.70, 0.12):
        maison(c, 0.56)
        with c.a(0.02, 0.60, 1.0):
            parapluie(c, ROUGE, 0.58)
    for x, y in ((-1.36, 1.40), (-1.24, 1.10), (-0.06, 1.42), (0.02, 1.12), (-1.40, 0.80), (0.06, 0.82)):
        c.poly([(x, y + 0.09), (x + 0.032, y), (x, y - 0.03), (x - 0.032, y)], 0x7CC3E0, rond=0.01)
    with c.a(0.66, 0.12):
        auto(c, 0.80, BLEU)
        ventouse_prix(c, 0.50, 0.34, "BING", 0.20, 0xE0602A)
    affiche(c, 0.52, 0.76, 0.52, 0.78, ORANGE)
    c.texte(0.52, 1.24, "TUILES", 0.13, BLANC)
    c.texte(0.52, 1.04, "ET CHUTES", 0.09, BLANC)
    with c.a(1.24, 0.76, 0.9):
        cadran(c, 0, 0.30, 0.20, BLANC)


def immobilier(c):
    murs = [(CREME, 0xC0563A), (0xDDE2E6, 0x4A5160), (0xF3D9B0, 0x8A5A3A), (BLANC, 0x4A5160)]
    for i in range(5):
        x = -1.16 + 0.58 * i
        for s in (-0.24, 0.24):
            c.trait([(x + s, 0.0), (x + s, 1.72)], 0.008)
        for j in range(3):
            y = 0.06 + 0.54 * j
            c.rect(x, y, 0.50, 0.48, BLANC)
            c.rect(x, y + 0.15, 0.44, 0.29, (0x9FD0E8, 0xBFE0C8, 0xF6D8B0)[(i + j) % 3], t=FIN)
            m = murs[(i * 2 + j) % 4]
            if (i + j) % 4 == 3:
                c.rect(x, y + 0.15, 0.20, 0.25, m[0], t=FIN)
                for a in range(2):
                    for b in range(3):
                        c.rect(x - 0.05 + 0.10 * a, y + 0.17 + 0.075 * b, 0.05, 0.045, 0x5A7A90, t=0)
            else:
                with c.a(x + 0.03 * ((i + j) % 3 - 1), y + 0.15):
                    maison(c, 0.24, *m)
            c.rect(x - 0.08, y + 0.085, 0.26, 0.03, NOIR, t=0)
            c.rect(x + 0.02, y + 0.035, 0.30, 0.025, GRIS, t=0)
            if (i * 3 + j) % 7 == 2:
                c.rect(x, y + 0.24, 0.52, 0.11, ROUGE, angle=14)
                c.texte(x - 0.01, y + 0.29, "VENDU", 0.075, BLANC, angle=14)


def voyages(c):
    c.poly([(-1.46, 0), (1.46, 0), (1.46, 0.15), (0.5, 0.22), (-0.5, 0.17), (-1.46, 0.23)], 0xF0D79A, rond=0.03)
    with c.a(-1.02, 0.12, 1.30):
        palmier(c, 0.86)
    with c.a(-0.46, 0.16):
        c.fil([(-0.20, 0.0), (-0.06, 0.18), (0.24, 0.34)], 0.04, BOIS)
        c.fil([(-0.24, 0.16), (0.20, 0.16), (0.30, 0.42)], 0.05, ROUGE)
        c.fil([(0.18, 0.0), (0.02, 0.18)], 0.04, BOIS)
    with c.a(0.26, 0.17):
        valise(c, 0x3A6FB5, 0.54, 0.36)
        with c.a(0.02, 0.36):
            valise(c, 0xD9772B, 0.44, 0.27)
    with c.a(1.00, 0.10, 1.35):
        globe(c, 0.24)
    corde(c, 0.30, 1.42)
    with c.a(0.25, 1.28, 1.0, 9):
        avion(c, 1.05)
    with c.a(0.62, 0.17):
        ballon(c, 0.11, ROUGE)


def auto_ecole(c):
    c.rect(0, 0, 2.9, 0.10, 0x55585F)
    for k in range(7):
        c.rect(-1.26 + 0.42 * k, 0.035, 0.24, 0.028, BLANC, t=0)
    for x, s in ((-1.18, 0), (-0.70, 1), (1.20, 2)):
        with c.a(x, 0.10, 1.18):
            panneau_routier(c, s)
    with c.a(0.24, 0.10):
        auto(c, 1.10, 0xF0C23C)
        c.rect(0.0, 0.42, 0.28, 0.13, BLEU)
        c.texte(0.0, 0.485, "ECOLE", 0.075, BLANC)
    with c.a(0.86, 0.10):
        cone(c, 0.34)
    with c.a(-0.36, 0.10):
        cone(c, 0.28)
    corde(c, 0.10, 1.56)
    c.ell(0.10, 1.26, 0.27, 0.27, NOIR)      # le grand volant
    c.ell(0.10, 1.26, 0.205, 0.205, 0xCDBFAE)
    for a in (90, 210, 330):
        c.fil([(0.10, 1.26), (0.10 + 0.21 * math.cos(math.radians(a)), 1.26 + 0.21 * math.sin(math.radians(a)))], 0.05, NOIR)
    c.ell(0.10, 1.26, 0.075, 0.075, FER)
    corde(c, 0.76, 1.58)                       # le feu
    c.rect(0.76, 0.94, 0.20, 0.60, 0x34323A, r=0.03)
    for k, col in enumerate((VERT, ORANGE, ROUGE)):
        c.ell(0.76, 1.05 + 0.19 * k, 0.07, 0.07, col)


def bijouterie(c):
    gradin(c, 0, 2.86, 0.14, 0x3A3568, 2, 0.24)
    for x, p in ((-1.16, OR), (-0.62, BLANC), (0.74, 0x7CC3E0), (1.24, OR)):
        with c.a(x, 0.38, 1.25):
            buste_bijoux(c, 0.42, 0x24222E, p)
    with c.a(0.06, 0.38, 1.0):
        cadran(c, 0, 0.36, 0.30)
        c.rect(0, 0, 0.40, 0.08, OR)
    for k in range(7):                 # les écrins et les bagues
        x = -1.20 + 0.40 * k
        c.rect(x, 0.14, 0.19, 0.11, (0x7A2438, 0x27405E)[k % 2], r=0.015)
        c.rect(x, 0.24, 0.18, 0.09, clair((0x7A2438, 0x27405E)[k % 2], 0.25), r=0.02, t=FIN)
        c.ell(x, 0.235, 0.040, 0.035, OR, t=FIN)
        c.poly([(x, 0.255), (x + 0.032, 0.29), (x, 0.315), (x - 0.032, 0.29)], 0xBFF0FA, t=FIN)
    for k in range(6):
        x = -1.02 + 0.41 * k
        c.fil([(x, 0.01), (x, 0.13)], 0.035, NOIR, t=FIN)
        c.ell(x, 0.07, 0.038, 0.038, OR, t=FIN)
    corde(c, 0.02, 1.52)
    c.poly([(0.02, 1.10), (0.24, 1.34), (0.13, 1.48), (-0.09, 1.48), (-0.20, 1.34)], 0x9FE4F2)
    c.trait([(-0.20, 1.34), (0.24, 1.34)])
    c.trait([(-0.05, 1.34), (0.02, 1.11), (0.09, 1.34), (0.02, 1.48), (-0.05, 1.34)])


def chaussures(c):
    cols = [ROUGE, NOIR, 0x8A5A3A, BLEU, 0xE0A92E, VERT, 0x7A3A5A]
    c.rect(0, 0, 2.9, 0.08, CREME)
    for j in range(3):
        y = 0.08 + 0.42 * j
        if j:
            tablette(c, -1.44, 0.62, y, BOIS)
        for i in range(5):
            with c.a(-1.22 + 0.42 * i, y, 1.28, 0, i % 2 == 1):
                soulier(c, cols[(i * 3 + j * 2) % 7], (0, 2, 0)[(i + j) % 3] if j != 1 else (i % 2) * 2)
    with c.a(1.02, 0.08, 2.75):
        soulier(c, 0x8A4A2A, 1)
    corde(c, 1.02, 1.54)
    ventouse_prix(c, 1.02, 1.34, "-20%", 0.20)


def maroquinerie(c):
    c.rect(0, 0, 2.9, 0.10, CREME)
    for x, col, l in ((-1.18, 0x9A4A34, 0.40), (-0.66, 0x31473D, 0.34), (-0.20, 0xD9A23A, 0.38)):
        with c.a(x, 0.10):
            sac(c, col, l)
    with c.a(0.46, 0.10):
        valise(c, 0x8A5A3A, 0.66, 0.38)
        with c.a(0.02, 0.38):
            valise(c, 0x4A6A72, 0.54, 0.28)
    with c.a(1.18, 0.10):
        with c.a(0, 0.86, 1.0, 180):
            c.fil([(0, 0), (0, 0.80)], 0.075, 0x5C2438)
            c.fil([(0, -0.02), (0, -0.10), (0.06, -0.14), (0.10, -0.08)], 0.028, BOIS, t=FIN)
    tablette(c, -1.42, 0.36, 0.80, BOIS2)
    with c.a(-1.12, 0.80, 1.15):
        chapeau(c, 0x3A3A44, 0)
    with c.a(-0.60, 0.80, 1.0):
        chapeau(c, 0xC98A4A, 1)
    for s in (0, 1):                   # les gants
        with c.a(-0.14 + 0.24 * s, 0.80, 0.62):
            c.rect(0, 0, 0.20, 0.10, 0x6B3F2A)
            c.rect(0, 0.08, 0.22, 0.24, 0x8A5A3A, r=0.03)
            for k in range(4):
                c.fil([(-0.08 + 0.053 * k, 0.28), (-0.08 + 0.053 * k, 0.44 + 0.03 * (k in (1, 2)))], 0.052, 0x8A5A3A)
    corde(c, 0.92, 1.50)
    with c.a(0.92, 1.14):
        sac(c, 0xB03A4A, 0.34)


def lingerie(c):
    c.trait([(-1.48, 1.44), (-0.5, 1.38), (0.5, 1.38), (1.48, 1.44)], 0.016)
    for x, col, s in ((-1.18, 0x9FC4E4, 0), (-0.62, 0x9FC4E4, 2), (0.62, 0xF2C2CE, 1), (1.18, 0xF6E6B0, 0)):
        with c.a(x, 1.34, 1.05):
            cintre(c, col, s, 0.52)
    for k in range(5):             # les rayures du pyjama
        c.trait([(-1.32 + 0.07 * k, 1.27), (-1.32 + 0.07 * k, 0.82)], 0.009)
        c.trait([(-0.72 + 0.05 * k, 1.25), (-0.72 + 0.05 * k, 0.92)], 0.009)
    with c.a(0.0, 0.10, 1.35):         # le roi en bonnet de nuit
        tete(c, 0x6A4A32, 3, 0.42, PEAU, True)
        c.poly([(-0.14, 0.36), (0.14, 0.36), (0.10, 0.52), (0.22, 0.62), (0.02, 0.60)], 0x9FC4E4, rond=0.02)
        c.ell(0.23, 0.62, 0.035, 0.035, BLANC)
        c.rect(0, 0.33, 0.30, 0.06, BLANC, r=0.02)
    c.rect(0, 0, 2.9, 0.10, 0xF1DCE0)
    for k, x in enumerate((-1.26, -0.98)):   # les chaussons
        with c.a(x, 0.10, 1.2):
            c.poly([(-0.11, 0), (0.12, 0), (0.12, 0.07), (0.02, 0.10), (-0.10, 0.05)], ROSE, rond=0.03)
            c.ell(0.07, 0.10, 0.03, 0.03, BLANC)
    for k in range(4):                 # les chaussettes
        with c.a(0.56 + 0.26 * k, 0.10):
            g = c.poly([(-0.05, 0.34), (0.05, 0.34), (0.05, 0.12), (0.14, 0.06), (0.13, 0), (0.0, 0.0), (-0.05, 0.07)], (ROUGE, BLEU, VERT, JAUNE)[k], rond=0.02)
            c.rayures(g, BLANC, 0.075, 0.4)
    for k in range(3):
        c.rect(-0.58, 0.10 + 0.07 * k, 0.40, 0.07, (0xF2C2CE, BLANC, 0x9FC4E4)[k], r=0.02)


def mariee(c):
    c.rect(0, 0, 2.9, 0.08, BLANC)
    with c.a(-0.80, 0.08, 1.02):
        c.poly([(-0.10, 1.42), (0.10, 1.42), (0.34, 0.60), (0.44, 0.10), (-0.44, 0.10), (-0.34, 0.60)], 0xF6F1F4, t=FIN)
        mannequin(c, BLANC, "mariee")
        couronne_or(c, 0, 1.44, 0.14)
    with c.a(0.14, 0.08, 1.02):
        mannequin(c, 0x3A3A48, "costume")
        with c.a(0, 1.415, 0.70):
            chapeau(c, NOIR, 0)
    with c.a(0.94, 0.08):
        c.rect(0, 0, 0.50, 0.34, 0xF1DCE0)
        with c.a(0, 0.34):
            gateau(c, 3, 0.42, 0.13, (BLANC, 0xF7D9DF))
    with c.a(1.32, 0.08, 1.0):
        for k in range(7):
            fleur(c, 0.07 * math.cos(k * 0.9), 0.20 + 0.07 * math.sin(k * 0.9), 0.06, (ROSE, BLANC, ROUGE)[k % 3])
        c.poly([(-0.05, 0.12), (0.05, 0.12), (0.02, 0), (-0.02, 0)], VERT)
    for k in range(5):
        y = 1.52 - 0.14 * math.sin(math.pi * k / 4)
        corde(c, 0.50 + 0.215 * k, y)
        coeur(c, 0.50 + 0.215 * k, y - 0.05, 0.080, (ROUGE, ROSE)[k % 2])


def mode_homme(c):
    c.rect(0, 0, 2.9, 0.10, 0x6B4A38)
    for x, col in ((-1.08, 0x2F3F5F), (-0.40, 0x6A6A72)):
        with c.a(x, 0.10, 1.0):
            mannequin(c, col, "costume")
    with c.a(0.42, 0.10):
        c.rect(0, 0, 0.62, 0.40, BOIS)
        for k in range(5):
            c.rect(0, 0.40 + 0.055 * k, 0.40, 0.055, (BLANC, 0x9FC4E4, 0xF6E6B0, 0xE8B0B0, BLANC)[k], r=0.015)
        c.poly([(-0.07, 0.675), (0.07, 0.675), (0, 0.62)], BLANC, t=FIN)
    c.rect(1.10, 1.26, 0.66, 0.035, BOIS2)
    for k in range(6):                 # les cravates
        x = 0.85 + 0.10 * k
        g = c.poly([(x - 0.022, 1.26), (x + 0.022, 1.26), (x + 0.042, 0.78), (x, 0.70), (x - 0.042, 0.78)], (ROUGE, BLEU, 0xE0A92E, VERT, VIOLET, 0x8A3A3A)[k])
        if k % 2:
            c.rayures(g, BLANC, 0.09, 0.3, 30)
    with c.a(0.92, 0.10, 1.25):
        chapeau(c, NOIR, 0)
    with c.a(1.28, 0.10, 1.2):
        soulier(c, 0x3A2A24, 2)


def mode_enfant(c):
    c.trait([(-1.48, 1.52), (-0.4, 1.42), (0.5, 1.42), (1.48, 1.52)], 0.016)
    for k, (x, col, s) in enumerate(((-1.16, 0x7FC4E8, 0), (-0.70, ROSE, 1), (-0.24, JAUNE, 0), (0.24, ROUGE, 1), (0.70, 0x8FC46A, 0))):
        with c.a(x, 1.38, 0.80):
            cintre(c, col, s, 0.44)
        if s == 0:
            c.poly([(x + 0.055 * (1 if i % 2 else 0.45) * math.cos(math.radians(90 + 36 * i)), 1.18 + 0.055 * (1 if i % 2 else 0.45) * math.sin(math.radians(90 + 36 * i))) for i in range(10)], BLANC, t=0)
    c.rect(0, 0, 2.9, 0.12, 0xBFE0F0)
    with c.a(-1.10, 0.12, 1.15):
        ours(c, 0.52, 0xD9A05A)
    with c.a(-0.50, 0.12):
        cubes(c, 0.17)
    with c.a(0.12, 0.12):              # le canard à roulettes
        c.rect(0, 0.03, 0.42, 0.05, ROUGE)
        for x in (-0.15, 0.15):
            c.ell(x, 0.04, 0.045, 0.045, BLEU)
        c.ell(-0.02, 0.19, 0.18, 0.12, JAUNE)
        c.ell(0.13, 0.36, 0.095, 0.095, JAUNE)
        c.poly([(0.21, 0.39), (0.31, 0.35), (0.21, 0.32)], ORANGE)
        c.ell(0.15, 0.39, 0.014, 0.018, NOIR, t=0)
    for k in range(3):
        with c.a(0.62 + 0.24 * k, 0.12, 0.85):
            soulier(c, (ROUGE, BLEU, VERT)[k], 2)
    with c.a(1.24, 0.42, 1.0):         # le cerf-volant
        c.poly([(0, 0.0), (0.20, 0.36), (0, 0.62), (-0.20, 0.36)], ORANGE)
        c.trait([(0, 0), (0, 0.62)])
        c.trait([(-0.20, 0.36), (0.20, 0.36)])
        c.trait([(0, 0), (0.06, -0.10), (-0.05, -0.18), (0.04, -0.28)])


def friperie(c):
    c.rect(0, 1.34, 2.7, 0.03, ZINC)
    for s in (-1, 1):
        c.rect(s * 1.36, 0, 0.035, 1.40, ZINC, t=FIN)
    cols = [ROUGE, 0x4C7F7A, 0xE0A92E, 0x7A5A8A, 0xD9772B, 0x3A6FB5, 0x8FC46A, 0xC8394F, 0xF0D27A, 0x5A3A2A]
    for k in range(10):
        with c.a(-1.18 + 0.26 * k, 1.30, 1.12):
            cintre(c, cols[k], (0, 3, 1, 0, 2, 0, 1, 3, 0, 1)[k], 0.52)
    with c.a(-0.98, 0):
        valise(c, 0x7A4A2E, 0.66, 0.34)
        c.poly([(-0.30, 0.34), (0.30, 0.34), (0.24, 0.42), (0.08, 0.38), (-0.06, 0.44), (-0.22, 0.38)], 0xE0A92E, rond=0.02)
    for k in range(4):
        with c.a(-0.36 + 0.30 * k, 0, 1.05, 0, k % 2 == 1):
            soulier(c, cols[(k * 3 + 1) % 10], (1, 0, 2, 1)[k])
    with c.a(1.02, 0):
        c.rect(0, 0, 0.44, 0.24, OSIER)
        with c.a(0, 0.24, 1.15):
            chapeau(c, 0x7A5A8A, 1)


def parfumerie(c):
    gradin(c, 0, 2.86, 0.16, 0xF3E0E4, 1)
    for x, col, h, s in ((-1.14, 0xF2A0B4, 0.80, 1), (-0.52, 0x8FC4DC, 0.64, 2), (0.10, 0xE9C46A, 0.72, 0), (0.66, 0xB59AD8, 0.62, 1)):
        with c.a(x, 0.16):
            flacon(c, col, h, s)
    with c.a(1.16, 0.16):              # le rouge à lèvres géant
        c.rect(0, 0, 0.24, 0.30, NOIR)
        c.rect(0, 0.28, 0.20, 0.18, OR)
        c.poly([(-0.075, 0.46), (0.075, 0.46), (0.075, 0.82), (0.0, 0.80), (-0.075, 0.68)], ROUGE)
    for k in range(6):
        with c.a(-1.26 + 0.42 * k + 0.10, 0.16, 0.9):
            flacon(c, (0xE9C46A, 0xF2A0B4, 0x9FD8B8, 0xB59AD8, 0x8FC4DC, 0xF2A0B4)[k], 0.19, k % 2)
    for x in (-0.80, 0.36):
        corde(c, x, 1.50)
        c.ell(x, 1.36, 0.13, 0.13, 0xF7D9DF)
        c.ell(x, 1.36, 0.06, 0.06, BLANC, t=0)


def institut(c):
    c.rect(0, 0, 2.9, 0.12, 0xE8D8CC)
    for k in range(6):                 # les serviettes roulées
        x, y = -1.20 + 0.19 * (k % 3) + 0.095 * (k // 3), 0.21 + 0.155 * (k // 3)
        if k == 5:
            x, y = -1.01, 0.52
        c.ell(x, y, 0.09, 0.085, (BLANC, 0xF2C2CE, 0xBFE0D0)[k % 3])
        c.ell(x, y, 0.045, 0.042, clair((BLANC, 0xF2C2CE, 0xBFE0D0)[k % 3], 0.4), t=FIN)
    for k in range(3):
        with c.a(-0.50 + 0.15 * k, 0.12):
            bougie(c, (0.12, 0.24, 0.17)[k], (0xF2C2CE, CREME, 0xBFE0D0)[k])
    for k, (r, y) in enumerate(((0.16, 0.0), (0.125, 0.10), (0.09, 0.185))):    # les galets
        c.ell(0.22, 0.12 + y + 0.055, r, 0.058, (0x5A5A66, 0x74747F, 0x8D8D97)[k])
    with c.a(0.70, 0.12):              # l'orchidée
        c.fil([(0, 0.20), (0.04, 0.60), (0.22, 0.92)], 0.022, VERT, t=FIN)
        for a in (-55, 50):
            with c.a(0, 0.18, 1.0, a):
                c.poly([(0, 0), (-0.05, 0.14), (0, 0.30), (0.05, 0.14)], VERT)
        for x, y in ((0.06, 0.62), (0.13, 0.76), (0.22, 0.92)):
            fleur(c, x, y, 0.075, 0xE98AC0)
        c.rect(0, 0, 0.24, 0.20, BLANC, r=0.02)
    for k in range(3):
        c.rect(1.02 + 0.17 * k, 0.12, 0.15, 0.12 + 0.05 * k, (0xF2C2CE, BLANC, 0xBFA6D8)[k], r=0.02)
        c.rect(1.02 + 0.17 * k, 0.23 + 0.05 * k, 0.16, 0.05, OR)
    corde(c, -0.36, 1.58)              # le grand miroir
    c.ell(-0.36, 1.18, 0.30, 0.36, OR)
    c.ell(-0.36, 1.18, 0.245, 0.305, VERRE, t=FIN)
    c.trait([(-0.46, 1.06), (-0.28, 1.34)])
    c.trait([(-0.40, 1.02), (-0.22, 1.28)])
    corde(c, -1.12, 1.52)
    with c.a(-1.12, 1.40, 1.0):
        cintre(c, BLANC, 0, 0.62)


def onglerie(c):
    gradin(c, -0.52, 1.80, 0.12, 0xF7DDE8, 3, 0.17)
    for j in range(3):
        for i in range(10):
            with c.a(-1.32 + 0.178 * i, 0.12 + 0.17 * j, 1.05):
                vernis(c, VIVES[(i + j * 3) % 8] if (i + j) % 3 else clair(VIVES[(i + j) % 8], 0.4), 0.14)
    with c.a(1.02, 0.0, 1.0):
        main_(c, 1.22, None)
    corde(c, -0.92, 1.52)
    corde(c, -0.18, 1.52)
    c.rect(-0.55, 1.06, 1.14, 0.46, 0xE0608A)
    c.texte(-0.55, 1.29, "GRIFFES", 0.20, BLANC, "Bangers-Regular")


def barbier(c):
    c.rect(0, 0, 2.9, 0.12, 0x4A3228)
    with c.a(-1.24, 0.12):             # l'enseigne tournante
        g = c.rect(0, 0.12, 0.20, 0.86, BLANC)
        c.rayures(g, ROUGE, 0.24, 0.34, 32)
        c.rayures(g, BLEU, 0.24, 0.34, 32, 0.12)
        c.rect(0, 0, 0.26, 0.13, OR)
        c.rect(0, 0.97, 0.26, 0.10, OR)
        c.ell(0, 1.13, 0.10, 0.09, BLANC)
    with c.a(-0.56, 0.12, 1.35):
        tete(c, 0x7A3A22, 0, 0.40, PEAU, True)
        c.poly([(-0.12, 0.23), (0.12, 0.23), (0.10, 0.08), (0, 0.0), (-0.10, 0.08)], 0x7A3A22, rond=0.03)
    with c.a(0.14, 0.12, 1.5):         # blaireau, bol
        c.poly([(-0.055, 0.12), (0.055, 0.12), (0.085, 0.27), (-0.085, 0.27)], CREME, rond=0.02)
        c.rect(0, 0, 0.10, 0.14, 0x5A2A22, r=0.03)
    with c.a(0.52, 0.12, 1.4):
        c.poly([(-0.07, 0), (0.07, 0), (0.12, 0.12), (-0.12, 0.12)], 0x3A6FB5, rond=0.02)
        for k in range(4):
            c.ell(-0.075 + 0.05 * k, 0.13 + 0.02 * (k % 2), 0.038, 0.035, BLANC, t=FIN)
    for k in range(4):
        with c.a(0.86 + 0.17 * k, 0.12):
            flacon(c, (0x5AA0C0, 0x7A9A4A, 0xC98A3A, 0x5AA0C0)[k], 0.36, 0)
    for x in (0.10, 0.92):
        corde(c, x, 1.34)
    with c.a(0.51, 1.20, 1.0):
        moustache(c, 1.24, 0x4A2F22)
    with c.a(0.62, 0.72, 1.0, -78):    # le coupe-chou
        c.rect(0, 0, 0.085, 0.40, 0xD5DADF)
        with c.a(0, 0.02, 1.0, 118):
            c.rect(0, -0.02, 0.055, 0.42, 0x7A2230, r=0.02)


def tatoueur(c):
    for i in range(5):
        for j in range(2):
            x, y = -1.16 + 0.58 * i, 0.20 + 0.76 * j
            c.rect(x, y, 0.52, 0.68, NOIR)
            c.rect(x, y + 0.04, 0.44, 0.60, 0xF4E8CC, t=FIN)
            n = i + 5 * j
            with c.a(x, y + 0.10):
                if n == 0:
                    coeur(c, 0, 0.26, 0.155)
                    c.poly([(-0.21, 0.16), (0.21, 0.24), (0.21, 0.32), (-0.21, 0.24)], CREME)
                elif n == 1:                      # l'ancre
                    c.fil([(0, 0.04), (0, 0.42)], 0.035, BLEU)
                    c.fil([(-0.17, 0.16), (-0.12, 0.06), (0, 0.03), (0.12, 0.06), (0.17, 0.16)], 0.035, BLEU)
                    c.fil([(-0.09, 0.34), (0.09, 0.34)], 0.030, BLEU)
                    c.ell(0, 0.45, 0.04, 0.04, BLEU)
                elif n == 2:
                    crane(c, 0.38)
                    couronne_or(c, 0, 0.34, 0.22)
                elif n == 3:                      # la rose
                    for a in (-60, 60):
                        with c.a(0, 0.12, 1.0, a):
                            c.poly([(0, 0), (-0.05, 0.10), (0, 0.22), (0.05, 0.10)], VERT)
                    for r in (0.15, 0.11, 0.07, 0.035):
                        c.ell(0.01 * (r * 100 % 3 - 1), 0.27, r, r * 0.92, clair(ROUGE, 0.9 - r * 6) if r < 0.1 else ROUGE)
                elif n == 4:                      # l'éclair
                    c.poly([(0.05, 0.46), (-0.14, 0.20), (-0.02, 0.20), (-0.07, 0.02), (0.14, 0.29), (0.02, 0.29)], JAUNE)
                elif n == 5:                      # l'hirondelle
                    c.poly([(0.20, 0.36), (0.04, 0.30), (-0.05, 0.44), (-0.20, 0.42), (-0.10, 0.28), (-0.20, 0.10), (-0.04, 0.16), (0.04, 0.02), (0.08, 0.20)], BLEU, rond=0.015)
                elif n == 6:                      # la dague
                    c.poly([(-0.035, 0.34), (0.035, 0.34), (0.0, 0.0)], ZINC)
                    c.rect(0, 0.33, 0.24, 0.04, OR)
                    c.rect(0, 0.36, 0.05, 0.10, 0x7A2230, t=FIN)
                elif n == 7:                      # le lis d'Anjou
                    for a, h in ((0, 0.34), (-34, 0.26), (34, 0.26)):
                        with c.a(0, 0.14, 1.0, a):
                            c.poly([(0, 0), (-0.055, h * 0.5), (0, h), (0.055, h * 0.5)], OR)
                    c.rect(0, 0.13, 0.22, 0.04, OR)
                    c.poly([(-0.06, 0.13), (0.06, 0.13), (0, 0.02)], OR)
                elif n == 8:                      # le dé pipé
                    c.rect(0, 0.08, 0.30, 0.30, BLANC, r=0.04, angle=12)
                    for u, v in ((-0.10, 0.15), (0.0, 0.24), (0.08, 0.33), (-0.12, 0.31), (0.09, 0.17)):
                        c.ell(u, v, 0.026, 0.026, NOIR, t=0)
                else:                             # le dragon
                    c.fil([(-0.14, 0.10), (0.10, 0.10), (0.12, 0.24), (-0.10, 0.24), (-0.08, 0.40), (0.10, 0.42)], 0.06, VERT)
                    c.ell(0.12, 0.42, 0.06, 0.045, VERT)
                    c.poly([(0.17, 0.43), (0.24, 0.47), (0.20, 0.41), (0.25, 0.38)], ORANGE, t=FIN)
    for k in range(9):                 # les encres
        c.rect(-1.10 + 0.13 * k, 0, 0.10, 0.12 + 0.03 * (k % 2), (NOIR, ROUGE, BLEU, VERT, JAUNE, VIOLET)[k % 6])
    c.texte(0.88, 0.08, "ÇA PIQUE", 0.13, BLANC, encre=True)


def cordonnier(c):
    c.rect(0, 0.70, 2.9, 0.92, 0xC9A06A)
    for i in range(8):                 # le mur de clés
        for j in range(2):
            with c.a(-1.30 + 0.27 * i + (0.71 if i > 3 else 0.0), 0.78 + 0.42 * j):
                cle(c, 0.36, (OR, ZINC, 0xD98A4A)[(i + j) % 3], FIN, 0.17)
    corde(c, 0.0, 1.60)
    with c.a(0.0, 0.74, 1.0):
        cle(c, 0.88, OR)
    c.rect(0, 0, 2.9, 0.12, BOIS2)
    with c.a(-1.12, 0.12, 1.45):
        soulier(c, 0x7A3A22, 1)
    with c.a(-0.60, 0.12, 1.3):
        soulier(c, ROUGE, 0)
    for k in range(3):                 # cirages et brosse
        c.rect(-0.16 + 0.20 * k, 0.12, 0.17, 0.08, (NOIR, 0x8A4A2A, ROUGE)[k], r=0.015)
        c.ell(-0.16 + 0.20 * k, 0.20, 0.085, 0.016, OR, t=FIN)
    with c.a(0.58, 0.12):
        c.rect(0, 0, 0.32, 0.08, CREME, t=FIN)
        for k in range(8):
            c.trait([(-0.14 + 0.04 * k, 0.01), (-0.14 + 0.04 * k, 0.07)], 0.009)
        c.rect(0, 0.07, 0.36, 0.08, BOIS, r=0.03)
    for k in range(3):                 # les semelles
        with c.a(0.94 + 0.17 * k, 0.12):
            c.poly([(-0.045, 0.0), (0.045, 0.0), (0.05, 0.14), (0.065, 0.32), (0.0, 0.42), (-0.06, 0.32), (-0.035, 0.14)], (0x5A3A2A, 0xC98A5A, NOIR)[k], rond=0.03)


def pressing(c):
    for k in range(3):
        with c.a(-1.10 + 0.70 * k, 0):
            machine_a_laver(c, 0.76, BLANC, (0x7FC4D8, 0x9FD8C4, 0xF2C2CE)[k])
    with c.a(1.06, 0):
        c.rect(0, 0.40, 0.62, 0.05, 0x9FC4E4)
        c.trait([(-0.22, 0.40), (0.18, 0.0)], 0.022)
        c.trait([(0.22, 0.40), (-0.18, 0.0)], 0.022)
        with c.a(0, 0.45, 1.2):
            fer_a_repasser(c)
            with c.a(0.0, 0.18):
                vapeur(c, 0.16)
    c.rect(0, 1.56, 2.94, 0.03, ZINC)
    for k in range(6):
        with c.a(-1.20 + 0.48 * k, 1.50, 0.98):
            cintre(c, (BLANC, 0x9FC4E4, 0x3A3A48, 0xF2C2CE, BLANC, 0xF6E6B0)[k], (0, 0, 3, 0, 0, 1)[k], 0.50)
    for x, y, r in ((-0.72, 0.86, 0.05), (-0.02, 0.92, 0.06), (0.60, 0.84, 0.04), (-1.30, 0.88, 0.04)):
        c.ell(x, y, r, r, 0xDDF3FA, t=FIN)


def telephonie(c):
    c.rect(0, 0, 2.9, 0.14, 0xE4E8EE)
    for k in range(6):
        with c.a(-1.26 + 0.29 * k, 0.14):
            c.poly([(-0.07, 0), (0.07, 0), (0.03, 0.09), (-0.03, 0.09)], ZINC, t=FIN)
            with c.a(0, 0.07):
                telephone(c, 0.28, (NOIR, BLANC, ROUGE, NOIR, BLEU, OR)[k], (0x58B4D8, 0x7FD0A0, 0xF0C050, 0xE090C0, 0x9FE0F0, 0x58B4D8)[k])
    with c.a(0.90, 0.14, 1.0):         # le téléphone géant qui sourit
        c.rect(0, 0, 0.66, 1.16, NOIR, r=0.08)
        c.rect(0, 0.10, 0.56, 0.92, 0x7FD0E8, r=0.03, t=FIN)
        for s in (-1, 1):
            c.ell(s * 0.11, 0.70, 0.035, 0.055, NOIR, t=0)
        c.trait([(0.17 * math.cos(math.radians(a)), 0.54 + 0.15 * math.sin(math.radians(a))) for a in range(200, 341, 14)], 0.03)
        c.fil([(-0.12, 0.20), (0.12, 0.20)], 0.05, BLANC, t=FIN)
    for k in range(2):
        with c.a(-0.96 + 0.62 * k, 0.86):
            corde(c, 0, 0.26)
            casque(c, 0.13, (ROUGE, BLEU)[k])
    corde(c, 0.18, 1.52)
    ventouse_prix(c, 0.18, 1.26, "ALLO", 0.24, 0xE0602A)


def electromenager(c):
    c.rect(0, 0, 2.9, 0.05, ZINC)
    with c.a(-1.14, 0.05):             # le réfrigérateur
        c.rect(0, 0, 0.56, 1.34, BLANC, r=0.05)
        c.trait([(-0.28, 0.92), (0.28, 0.92)], 0.018)
        c.rect(0.20, 1.00, 0.035, 0.20, ZINC, t=FIN)
        c.rect(0.20, 0.62, 0.035, 0.24, ZINC, t=FIN)
        for x, y, col in ((-0.12, 1.10, ROUGE), (-0.02, 1.20, JAUNE), (-0.14, 0.76, VERT)):
            c.ell(x, y, 0.028, 0.028, col, t=FIN)
    with c.a(-0.42, 0.05):
        machine_a_laver(c, 0.76)
        with c.a(-0.10, 0.76):
            grille_pain(c)
    with c.a(0.24, 0.05, 1.1):
        aspirateur(c)
    with c.a(1.12, 0.05):              # la cuisinière
        c.rect(0, 0, 0.62, 0.78, 0xF3F3F0)
        c.rect(0, 0.12, 0.48, 0.36, 0x3A3540)
        c.rect(0, 0.16, 0.38, 0.24, 0xF0A83C, t=FIN)
        for k in range(4):
            c.ell(-0.21 + 0.14 * k, 0.64, 0.030, 0.030, FER, t=FIN)
        with c.a(-0.10, 0.78):         # la casserole
            c.fil([(0.13, 0.10), (0.36, 0.14)], 0.032, NOIR, t=FIN)
            c.rect(0, 0, 0.28, 0.16, ROUGE, r=0.015)
            with c.a(0, 0.18):
                vapeur(c, 0.18)
    tablette(c, -0.10, 0.72, 1.06, ZINC)
    with c.a(0.08, 1.06):              # le robot
        c.rect(0, 0, 0.26, 0.10, 0x6FB0C0)
        c.poly([(-0.08, 0.10), (0.08, 0.10), (0.11, 0.34), (-0.11, 0.34)], VERRE)
        c.rect(0, 0.34, 0.20, 0.05, 0x6FB0C0)
    with c.a(0.46, 1.06, 1.1):
        fer_a_repasser(c)


def jeux_video(c):
    with c.a(-1.10, 0):                # la borne d'arcade
        c.poly([(-0.30, 0), (0.30, 0), (0.30, 0.62), (0.34, 0.72), (0.26, 0.80), (0.26, 1.18), (0.34, 1.26), (0.34, 1.48), (-0.34, 1.48), (-0.34, 1.26), (-0.26, 1.18), (-0.26, 0.80), (-0.34, 0.72), (-0.30, 0.62)], VIOLET)
        c.rect(0, 1.28, 0.58, 0.16, JAUNE, t=FIN)
        c.texte(0, 1.36, "RENE", 0.11, ROUGE)
        c.rect(0, 0.82, 0.44, 0.38, 0x1F2333, t=FIN)
        with c.a(0, 0.90, 1.0):
            envahisseur(c, 0.030)
        c.fil([(-0.14, 0.74), (-0.14, 0.82)], 0.022, FER, t=FIN)
        c.ell(-0.14, 0.84, 0.035, 0.035, ROUGE)
        for k in range(3):
            c.ell(0.04 + 0.09 * k, 0.74, 0.030, 0.022, (JAUNE, VERT, BLEU)[k], t=FIN)
        c.rect(0, 0.20, 0.20, 0.24, FER, t=FIN)
    with c.a(-0.24, 0):
        c.rect(0, 0, 0.70, 0.40, BOIS2)
        with c.a(0, 0.40):             # la vieille télé
            c.rect(0, 0, 0.62, 0.46, 0x5A4A42, r=0.05)
            c.rect(-0.07, 0.05, 0.42, 0.36, 0x23303E, r=0.05)
            with c.a(-0.07, 0.13, 1.0):
                envahisseur(c, 0.026, 0xF0A0E0)
            for y in (0.12, 0.24):
                c.ell(0.23, y, 0.032, 0.032, ZINC, t=FIN)
            c.trait([(-0.05, 0.46), (-0.20, 0.72)], 0.016)
            c.trait([(0.05, 0.46), (0.20, 0.72)], 0.016)
        c.rect(0, 0.10, 0.44, 0.10, 0xD8D8E0)
        c.rect(0, 0.15, 0.20, 0.03, NOIR, t=0)
    with c.a(0.94, 0.10, 1.0):
        manette(c, 0.90, 0xD8D8E0)
    tablette(c, 0.34, 1.46, 0.82, 0x3A2A6A)
    for k in range(6):
        c.rect(0.44 + 0.18 * k, 0.82, 0.16, 0.24, VIVES[(k * 3) % 8])
        c.rect(0.44 + 0.18 * k, 0.86, 0.11, 0.12, clair(VIVES[(k * 3 + 1) % 8], 0.3), t=FIN)
    bulle(c, 0.86, 1.36, "PERDU !", 0.92, 0.38, 0x7AF0C0)


def bd(c):
    gradin(c, -0.36, 2.08, 0.12, 0x2C6FB0, 2, 0.18)
    for k in range(6):
        with c.a(-1.18 + 0.34 * k, 0.30 if k % 2 else 0.12):
            c.rect(0, 0, 0.29, 0.39, VIVES[(k * 3 + 2) % 8])
            c.rect(0, 0.29, 0.23, 0.065, BLANC, t=FIN)
            c.ell(0, 0.17, 0.07, 0.08, PEAU, t=FIN)
            c.poly([(-0.085, 0.18), (-0.06, 0.28), (0.0, 0.24), (0.05, 0.29), (0.085, 0.18), (0.0, 0.21)], (NOIR, ORANGE, BLEU)[k % 3], t=FIN)
            c.poly([(-0.11, 0.012), (0.11, 0.012), (0.07, 0.10), (-0.07, 0.10)], (JAUNE, ROUGE, VERT)[k % 3], t=FIN)
    with c.a(1.10, 0, 1.0):            # le chevalier grandeur nature, ou presque
        c.rect(0, 0, 0.50, 0.14, BOIS2)
        for s in (-1, 1):
            c.rect(s * 0.08, 0.14, 0.12, 0.30, ZINC)
            c.fil([(s * 0.17, 0.74), (s * 0.25, 0.50)], 0.09, ZINC)
        c.rect(0, 0.40, 0.34, 0.40, 0x3A6FB5, r=0.03)
        c.poly([(0, 0.70), (0.05, 0.60), (0, 0.48), (-0.05, 0.60)], OR, t=FIN)
        c.rect(0, 0.80, 0.24, 0.27, ZINC, r=0.06)
        c.rect(0, 0.92, 0.19, 0.04, NOIR, t=0)
        c.poly([(0, 1.06), (0.10, 1.22), (-0.04, 1.26), (-0.12, 1.14)], ROUGE, rond=0.03)
        c.rect(0.28, 0.40, 0.045, 0.70, 0xD5DADF)
        c.rect(0.28, 0.52, 0.18, 0.04, OR, t=FIN)
    tablette(c, -1.42, 0.40, 0.90, BOIS2)
    dos_de_livres(c, -1.36, 0.34, 0.90, VIVES, 0.25)
    bulle(c, -0.40, 1.42, "BOUM !", 1.10, 0.40, JAUNE)


def instruments(c):
    for x, col, e in ((-1.16, 0xD07A32, False), (-0.70, ROUGE, True), (-0.26, 0x7A4528, False)):
        corde(c, x, 1.52)
        with c.a(x, 0.52, 1.02):
            guitare(c, col, e)
    with c.a(-0.98, 0, 1.15):
        tambour(c, 0.24, 0.26, BLEU)
    with c.a(0.02, 0.02, 1.32):
        violon(c)
    with c.a(0.66, 0):                 # le piano droit
        c.rect(0.24, 0, 0.98, 0.76, 0x34262A)
        c.rect(0.24, 0.40, 1.02, 0.07, 0x4A363A)
        c.rect(0.24, 0.47, 0.92, 0.075, BLANC)
        for k in range(1, 14):
            c.trait([(-0.22 + 0.0657 * k, 0.47), (-0.22 + 0.0657 * k, 0.545)], 0.008)
            if k % 7 not in (0, 3):
                c.rect(-0.22 + 0.0657 * k, 0.495, 0.028, 0.05, NOIR, t=0)
        c.rect(0.24, 0.62, 0.36, 0.24, CREME)
        for k in range(3):
            c.trait([(0.10, 0.68 + 0.06 * k), (0.38, 0.68 + 0.06 * k)], 0.008)
    corde(c, 0.72, 1.50)
    with c.a(0.86, 1.18, 1.35, 8):
        trompette(c)


def deco(c):
    c.rect(0, 0, 2.9, 0.06, 0xC9A06A)
    with c.a(-0.92, 0.06, 1.18):
        fauteuil(c, 0x3F7F8A, 0.86)
        with c.a(0.05, 0.36, 0.72, 10):
            coussin(c, ORANGE, 0.34)
    with c.a(-0.18, 0.06):
        lampe(c, 1.22, 0xF0C96A)
    with c.a(0.38, 0.06):
        c.ell(0, 0.42, 0.30, 0.04, BOIS)
        for x in (-0.17, 0.0, 0.17):
            c.fil([(x, 0.40), (x * 1.3, 0.0)], 0.035, BOIS2, t=FIN)
        c.ell(0, 0.44, 0.30, 0.04, clair(BOIS, 0.2))
        with c.a(0.06, 0.46):
            vase(c, 0xC0563A, 0.34)
        for a in (-20, 6, 26):
            with c.a(0.06, 0.78, 1.0, a):
                c.fil([(0, 0), (0, 0.24)], 0.014, VERT, t=FIN)
                c.ell(0, 0.26, 0.04, 0.06, JAUNE)
    with c.a(1.08, 0.06):
        for k, col in enumerate((0x8A2F4A, 0xE0A92E, 0x4C7F7A, 0xE8DCC6)):
            with c.a(0.02 * (k % 2), 0.13 * k, 1.0, 0):
                c.rect(0, 0, 0.56, 0.15, col, r=0.06)
        with c.a(0, 0.53):
            chat(c, 0.36, 0x8A7A72)
    with c.a(1.08, 0):
        suspension(c, 1.28, ROUGE, 0.20)
    with c.a(0.42, 0):
        suspension(c, 1.40, 0x3F7F8A, 0.15)
    corde(c, -0.92, 1.54)
    cadre(c, -0.92, 1.08, 0.60, 0.46, 0xBFE0E6, BOIS2)
    c.poly([(-1.16, 1.14), (-0.98, 1.36), (-0.86, 1.22), (-0.78, 1.32), (-0.68, 1.14)], VERT, t=FIN)


def mercerie(c):
    c.rect(0, 0, 2.9, 0.12, 0xE9DCEB)
    with c.a(-1.04, 0.12, 1.35):
        machine_a_coudre(c)
    for j, n in enumerate((3, 2, 1)):
        for i in range(n):
            with c.a(-0.18 + (i - (n - 1) / 2) * 0.21, 0.12 + 0.185 * j):
                pelote(c, VIVES[(i * 2 + j * 3) % 8], 0.105, j == 2)
    for k in range(6):
        with c.a(0.34 + 0.125 * k, 0.12, 1.15):
            bobine(c, VIVES[(k * 3 + 1) % 8], 0.17)
    with c.a(1.28, 0.12):              # le buste de couture
        c.fil([(0, 0), (0, 0.36)], 0.03, BOIS2)
        c.poly([(-0.13, 0.34), (0.13, 0.34), (0.095, 0.58), (0.15, 0.86), (0.05, 0.96), (-0.05, 0.96), (-0.15, 0.86), (-0.095, 0.58)], 0xD9B98A, rond=0.03)
        c.fil([(0, 0.96), (0, 1.03)], 0.055, BOIS2)
        c.trait([(0, 0.36), (0, 0.94)])
        c.fil([(-0.11, 0.82), (0.0, 0.70), (0.11, 0.84)], 0.03, JAUNE, t=FIN)
    tablette(c, -1.42, 0.98, 0.84, BOIS2)
    for k in range(6):                 # les tissus roulés
        x = -1.30 + 0.16 * k
        g = c.rect(x, 0.84, 0.14, 0.52, SAGES[k % 7] if k % 2 else VIVES[(k * 2) % 8])
        if k % 3 == 0:
            c.rayures(g, BLANC, 0.10, 0.3)
        c.ell(x, 1.36, 0.07, 0.022, clair(SAGES[k % 7], 0.4), t=FIN)
    for k in range(3):                 # les boutons
        with c.a(-0.18 + 0.36 * k, 0.84):
            c.rect(0, 0, 0.26, 0.30, VERRE, r=0.03)
            for i in range(8):
                c.ell(-0.075 + 0.05 * (i % 4), 0.06 + 0.075 * (i // 4) + 0.012 * (i % 2), 0.028, 0.028, VIVES[(i * 3 + k) % 8], t=FIN)
            c.rect(0, 0.28, 0.22, 0.05, OR)


def galerie(c):
    with c.a(-0.94, 0.52):             # le paysage de Loire
        cadre(c, 0, 0, 0.90, 0.74, 0x9FD0E8, OR, 0.07)
        c.poly([(-0.38, 0.07), (0.38, 0.07), (0.38, 0.30), (0.05, 0.26), (-0.38, 0.33)], 0x5F9A5A, t=FIN)
        c.poly([(-0.38, 0.20), (0.10, 0.17), (0.38, 0.22), (0.38, 0.14), (0.0, 0.10), (-0.38, 0.13)], 0x7FC0DC, t=FIN)
        c.ell(0.20, 0.52, 0.07, 0.07, 0xF6C84A, t=FIN)
        with c.a(-0.18, 0.28, 0.50):
            chateau(c, 0.62, 0xB4AFC0)
    corde(c, -1.24, 1.26)
    corde(c, -0.64, 1.26)
    with c.a(0.06, 0.0):               # l'abstrait sur son chevalet
        for x in (-0.26, 0.26):
            c.fil([(0, 1.44), (x, 0)], 0.035, BOIS)
        c.rect(0, 0.42, 0.62, 0.035, BOIS)
        c.rect(0, 0.45, 0.62, 0.74, BLANC)
        c.ell(-0.10, 0.92, 0.15, 0.15, ROUGE)
        c.rect(0.12, 0.54, 0.20, 0.34, BLEU)
        c.poly([(-0.26, 0.50), (0.0, 0.52), (-0.18, 0.78)], JAUNE)
        c.trait([(-0.24, 1.10), (0.24, 0.98), (0.0, 0.86), (0.26, 0.60)], 0.024)
    with c.a(0.86, 0.42):              # le roi, vu par lui-même
        cadre(c, 0, 0, 0.62, 0.86, 0x7A2E38, OR, 0.07)
        c.poly([(-0.22, 0.07), (0.22, 0.07), (0.14, 0.27), (-0.14, 0.27)], 0x27405E, t=FIN)
        with c.a(0, 0.17, 1.06):
            tete(c, 0x6A4A32, 3, 0.42, PEAU, True, True)
    corde(c, 0.86, 1.28)
    with c.a(1.34, 0):
        c.rect(0, 0, 0.24, 0.62, BLANC)
        c.poly([(-0.07, 0.62), (0.07, 0.62), (0.10, 0.78), (0.02, 0.92), (0.10, 1.06), (-0.06, 1.12), (-0.10, 0.94), (-0.02, 0.80)], 0xB5673E, rond=0.03)
    c.rect(-0.94, 0.18, 0.40, 0.14, BLANC)
    c.trait([(-1.08, 0.25), (-0.80, 0.25)])


def photographe(c):
    with c.a(-1.02, 0, 1.08):
        appareil_photo(c, 0.44)
    for k in range(6):                 # les portraits, tous un peu ratés
        x, y = -0.32 + 0.44 * (k % 3), 0.22 + 0.66 * (k // 3)
        c.rect(x, y, 0.38, 0.54, BLANC)
        c.rect(x, y + 0.11, 0.32, 0.39, (0x9FD0E8, 0xF6D8B0, 0xBFE0C8, 0xE8B0C0, 0xD0C0E8, 0xF3E6C8)[k], t=FIN)
        with c.a(x + (0.0, 0.04, 0.0, -0.04, 0.0, 0.03)[k], y + 0.115, (0.78, 0.74, 0.62, 0.80, 0.70, 0.74)[k], (0, 0, 9, 0, -9, 0)[k]):
            tete(c, (0x7A4528, 0xE0A92E, NOIR, 0xB5482A, 0xCFCFD6, 0x5A3A2A)[k], k % 4, 0.38, (PEAU, 0xC98A62, 0x8A5A3E)[k % 3], k in (2, 4))
    with c.a(1.26, 0):                 # le parapluie de lumière
        c.fil([(0, 0), (0, 1.12)], 0.028, FER, t=FIN)
        for s in (-1, 1):
            c.fil([(0, 0.18), (s * 0.20, 0)], 0.022, FER, t=FIN)
        c.poly([(-0.26, 1.22), (0.10, 1.50), (0.24, 1.18), (0.12, 0.96), (-0.12, 0.98)], BLANC, rond=0.03)
        c.trait([(-0.02, 1.16), (0.10, 1.50)])
        c.trait([(-0.02, 1.16), (0.22, 1.18)])
        c.ell(-0.04, 1.14, 0.055, 0.055, JAUNE)


def vapoteuse(c):
    c.poly([(-0.9 + 0.40 * math.cos(t / 3) * (1.6 + 0.3 * math.sin(t)), 1.22 + 0.24 * math.sin(t / 3) * (1.2 + 0.25 * math.cos(t * 1.7))) for t in range(19)], 0xEEF3F8, rond=0.08)
    c.poly([(0.62 + 0.40 * math.cos(t / 3) * (1.5 + 0.3 * math.sin(t + 1)), 1.28 + 0.22 * math.sin(t / 3) * (1.2 + 0.25 * math.cos(t * 1.3))) for t in range(19)], 0xE4EAF4, rond=0.08)
    gradin(c, 0, 2.86, 0.12, 0xD6DEEA, 2, 0.24)
    for k in range(11):
        with c.a(-1.30 + 0.26 * k, 0.36):
            flacon(c, VIVES[(k * 3) % 8], 0.26, 0)
    for k in range(5):
        with c.a(-1.10 + 0.55 * k, 0.12):
            c.rect(-0.07, 0, 0.10, 0.20, (NOIR, BLEU, ROUGE, ZINC, VERT)[k], r=0.015)
            c.rect(-0.07, 0.20, 0.05, 0.07, ZINC, t=FIN)
            c.rect(0.10, 0, 0.05, 0.22, (ZINC, ROUGE, OR, NOIR, BLANC)[k], r=0.015)
    with c.a(-0.16, 0.76, 1.0):
        c.rect(0, 0, 0.40, 0.52, 0x5A6FA0)
        c.texte(0, 0.33, "0 %", 0.17, BLANC)
        c.texte(0, 0.13, "DE FEU", 0.08, BLANC)


def velo_(c):
    c.rect(0, 0, 2.9, 0.06, 0x8A8F98)
    with c.a(-0.58, 0.06, 1.22):
        velo(c, 1.28, 0xD0532F)
    with c.a(0.98, 0.06, 0.92):
        velo(c, 0.92, 0x3A8FB5)
    for x in (-1.10, 0.42):
        corde(c, x, 1.60)
    for x in (1.10,):
        corde(c, x, 1.60)
        c.ell(x, 1.24, 0.30, 0.30, NOIR)
        c.ell(x, 1.24, 0.255, 0.255, 0xCDBFAE)
        for a in range(0, 180, 22):
            u, v = 0.25 * math.cos(math.radians(a)), 0.25 * math.sin(math.radians(a))
            c.trait([(x - u, 1.24 - v), (x + u, 1.24 + v)], 0.007)
        c.ell(x, 1.24, 0.035, 0.035, ZINC)
    for x, col in ((-1.10, BLEU), (0.42, JAUNE)):
        with c.a(x, 1.24):             # les casques
            c.poly([(a, max(b, 0)) for a, b in cercle(20, 0.20, 0.20, 0, 180)], col, rond=0.02)
            for k in (-1, 0, 1):
                c.fil([(k * 0.09, 0.05), (k * 0.06, 0.13)], 0.03, NOIR, t=0)


def animalerie(c):
    c.rect(-0.96, 0, 0.92, 0.28, BOIS2)
    with c.a(-0.96, 0.28):
        aquarium(c, 0.84, 0.50)
    with c.a(-0.14, 0):
        c.rect(0, 0, 0.62, 0.05, ROUGE)
        c.poly([(-0.31, 0.04), (0.31, 0.04), (0.24, 0.16), (-0.24, 0.16)], ROUGE, rond=0.04)
        with c.a(0, 0.12, 1.1):
            chat(c, 0.42)
    with c.a(0.58, 0, 1.25):
        chien(c, 0.46)
    with c.a(1.24, 0):
        c.poly([(-0.18, 0), (0.18, 0), (0.20, 0.52), (-0.20, 0.52)], 0xE0A92E, rond=0.03)
        c.texte(0, 0.34, "CROC", 0.10, ROUGE)
        c.fil([(-0.07, 0.16), (0.07, 0.16)], 0.05, BLANC)
        for s in (-1, 1):
            for k in (-1, 1):
                c.ell(s * 0.09, 0.16 + k * 0.022, 0.030, 0.026, BLANC, t=FIN)
    with c.a(0.20, 0.80):
        cage(c, 0.66)
    corde(c, 0.90, 1.25)
    corde(c, 1.14, 1.25)
    with c.a(1.02, 1.20):              # l'os géant
        c.fil([(-0.24, 0), (0.24, 0)], 0.12, CREME)
        for s in (-1, 1):
            for k in (-1, 1):
                c.ell(s * 0.27, k * 0.07, 0.085, 0.075, CREME)
        c.rect(0, -0.055, 0.46, 0.11, CREME, t=0)


def imprimerie(c):
    c.rect(0, 0, 2.9, 0.10, 0xE4E8EE)
    with c.a(-0.96, 0.10):             # l'imprimante qui déborde
        for k in range(5):
            with c.a(-0.16 + 0.08 * k, 0.60 + 0.06 * (k * 3 % 4), 1.0, 26 - 13 * k):
                c.rect(0, 0, 0.22, 0.30, BLANC)
                c.rect(0, 0.10, 0.14, 0.10, VIVES[k * 3 % 8], t=0)
        c.rect(0, 0, 0.84, 0.44, 0xD0D6DE, r=0.03)
        c.rect(0, 0.42, 0.66, 0.18, 0x5A6070, r=0.02)
        c.rect(0, 0.10, 0.56, 0.05, NOIR, t=FIN)
        c.poly([(-0.24, 0.12), (0.24, 0.12), (0.30, -0.02), (-0.30, -0.02)], BLANC)
        for k in range(3):
            c.ell(0.26 + 0.055 * k, 0.34, 0.018, 0.018, (VERT, JAUNE, ROUGE)[k], t=0)
    for k, col in enumerate((0x2FB0D8, 0xE0388A, 0xF2D23C, NOIR)):
        with c.a(-0.14 + 0.17 * k, 0.10):
            c.rect(0, 0, 0.14, 0.40 + 0.07 * (k % 2), BLANC)
            c.ell(0, 0.40 + 0.07 * (k % 2), 0.07, 0.022, col, t=FIN)
            c.rect(0, 0.10, 0.14, 0.12, col, t=0)
    corde(c, 0.02, 1.43)
    for k, (x, y, col) in enumerate(((0.02, 1.24, 0x2FB0D8), (-0.13, 1.02, 0xE0388A), (0.17, 1.02, 0xF2D23C))):
        c.ell(x, y, 0.19, 0.19, col)
    with c.a(0.92, 1.34, 1.2):
        cintre(c, BLANC, 0, 0.56)
    corde(c, 0.92, 1.44)
    coeur(c, 0.92, 1.08, 0.09)
    for k in range(3):                 # les tasses imprimées
        with c.a(0.72 + 0.28 * k, 0.10, 1.4):
            c.fil([(0.055, 0.12), (0.11, 0.11), (0.055, 0.04)], 0.02, BLANC, t=FIN)
            c.rect(0, 0, 0.12, 0.15, BLANC, r=0.01)
            c.ell(0, 0.075, 0.032, 0.032, VIVES[k * 3 % 8], t=0)


def sport(c):
    for k, (col, n) in enumerate(((ROUGE, "7"), (BLEU, "10"), (JAUNE, "49"))):
        x = -1.10 + 0.62 * k
        corde(c, x, 1.46)
        with c.a(x, 1.40, 1.22):
            cintre(c, col, 0, 0.50)
        c.texte(x, 1.02, n, 0.20, BLANC if k != 2 else ROUGE)
    c.rect(0, 0, 2.9, 0.12, VERT)
    with c.a(-1.18, 0.12):
        ballon(c, 0.17, BLANC, 1)
    with c.a(-0.76, 0.12):
        ballon(c, 0.17, ORANGE, 2)
    with c.a(-0.34, 0.12):
        c.ell(0, 0.13, 0.19, 0.13, 0x9A5A34)
        c.trait([(-0.08, 0.17), (0.08, 0.17)], 0.018)
    with c.a(0.20, 0.12):              # la coupe
        c.rect(0, 0, 0.22, 0.10, BOIS2)
        c.fil([(-0.13, 0.42), (-0.24, 0.38), (-0.10, 0.24)], 0.026, OR, t=FIN)
        c.fil([(0.13, 0.42), (0.24, 0.38), (0.10, 0.24)], 0.026, OR, t=FIN)
        c.poly([(-0.03, 0.10), (0.03, 0.10), (0.04, 0.18), (0.16, 0.30), (0.16, 0.48), (-0.16, 0.48), (-0.16, 0.30), (-0.04, 0.18)], OR)
    with c.a(0.74, 0.12, 1.0, -12):    # la raquette
        c.fil([(0, 0), (0, 0.38)], 0.045, NOIR)
        c.ell(0, 0.62, 0.19, 0.26, ROUGE)
        c.ell(0, 0.62, 0.15, 0.22, 0xE8E4D8, t=FIN)
        for k in range(-2, 3):
            c.trait([(k * 0.055, 0.44), (k * 0.055, 0.80)], 0.007)
            c.trait([(-0.14, 0.62 + k * 0.07), (0.14, 0.62 + k * 0.07)], 0.007)
    for s in (0, 1):                   # les skis
        c.fil([(1.10 + 0.13 * s, 0.12), (1.12 + 0.13 * s, 1.24), (1.08 + 0.13 * s, 1.36)], 0.075, (0x3FA7A6, ORANGE)[s])
        c.rect(1.11 + 0.13 * s, 0.62, 0.09, 0.12, NOIR, t=FIN)
    with c.a(1.34, 0.12, 1.0, 0, True):
        soulier(c, ROUGE, 2)


def audition(c):
    c.rect(0, 0, 2.9, 0.12, 0xE4E8EE)
    with c.a(-0.92, 0.12, 1.0):
        oreille(c, 1.24)
    with c.a(-0.04, 0.66, 1.0):        # le cornet acoustique
        c.poly([(-0.40, 0.02), (-0.30, -0.03), (0.10, 0.12), (0.36, 0.36), (0.30, 0.46), (0.06, 0.24)], OR, rond=0.02)
        c.ell(0.33, 0.41, 0.06, 0.15, 0xB98526, angle=40)
    for r in (0.20, 0.30, 0.40):
        c.trait([(0.36 + r * math.cos(math.radians(a)), 1.12 + r * math.sin(math.radians(a))) for a in range(-28, 62, 12)], 0.022)
    for k in range(4):                 # les petits appareils
        x = -0.12 + 0.27 * k
        c.rect(x, 0.12, 0.20, 0.13, BLANC, r=0.015)
        c.fil([(x - 0.03, 0.27), (x + 0.02, 0.33), (x + 0.05, 0.27)], 0.045, (PEAU, ZINC, 0xC98A62, NOIR)[k])
    affiche(c, 1.10, 0.42, 0.62, 0.92, 0x7FC0DC)
    with c.a(1.10, 0.56, 1.35):
        tete(c, 0xE4E4EA, 3, 0.36, PEAU, True)
    c.texte(1.10, 1.18, "HEIN ?", 0.12, BLANC)


def pompes_funebres(c):
    c.rect(0, 0, 2.9, 0.12, 0x5A4A6A)
    with c.a(-0.96, 0.12):             # la couronne de fleurs
        c.fil([(-0.24, 0), (0, 0.9)], 0.03, BOIS2)
        c.fil([(0.24, 0), (0, 0.9)], 0.03, BOIS2)
        for k in range(14):
            a = math.tau * k / 14
            c.ell(0.31 * math.cos(a), 0.62 + 0.31 * math.sin(a), 0.105, 0.105, 0x3F7F4E)
        for k in range(10):
            a = math.tau * k / 10 + 0.2
            fleur(c, 0.31 * math.cos(a), 0.62 + 0.31 * math.sin(a), 0.075, (BLANC, VIOLET, ROSE)[k % 3])
        c.poly([(-0.36, 0.30), (0.36, 0.44), (0.36, 0.56), (-0.36, 0.42)], CREME)
        c.texte(0, 0.43, "SANS RANCUNE", 0.07, NOIR, angle=11)
    with c.a(0.0, 0.12, 1.25):
        urne(c, 0.42)
    with c.a(0.66, 0.12):
        c.rect(0, 0, 0.56, 0.44, 0x4A4A56, r=0.02)
        c.rect(0, 0.04, 0.48, 0.36, 0x5C5C6A, t=FIN)
        c.texte(0, 0.27, "REGRETS", 0.09, OR)
        c.texte(0, 0.13, "OU PAS", 0.07, OR)
    with c.a(1.24, 0.12, 1.25):
        urne(c, 0.36, 0x3F6A6A)
    for x in (-0.36, 0.32):
        with c.a(x, 0.12, 1.3):
            bougie(c, 0.26)
    c.rect(0, 1.60, 2.94, 0.05, OR)
    for k in range(9):
        x = -1.30 + 0.325 * k
        c.poly([(x - 0.17, 1.60), (x + 0.17, 1.60), (x + 0.12, 1.42), (x, 1.36), (x - 0.12, 1.42)], 0x6A4A7A)


def garage(c):
    for x, n in ((-1.14, 3), (-0.56, 2)):
        for k in range(n):
            c.rect(x, 0.19 * k, 0.56, 0.19, 0x34323A, r=0.05)
            for i in range(-3, 4):
                c.trait([(x + i * 0.075, 0.19 * k + 0.03), (x + i * 0.075, 0.19 * k + 0.16)], 0.012)
    with c.a(-0.56, 0.40):
        pneu(c, 0.26)
    with c.a(0.44, 0.42):              # la voiture sur son pont
        c.rect(0, -0.42, 0.14, 0.42, ZINC)
        c.rect(0, -0.05, 1.06, 0.06, JAUNE)
        auto(c, 1.12, 0x3A8FB5)
    for k in range(3):
        with c.a(1.12 + 0.17 * k - 0.05, 0):
            c.rect(0, 0, 0.15, 0.24, (ROUGE, JAUNE, 0x3A8FB5)[k], r=0.012)
            c.poly([(-0.03, 0.24), (0.03, 0.24), (0.015, 0.31), (-0.015, 0.31)], NOIR)
            c.rect(0, 0.07, 0.10, 0.09, BLANC, t=0)
    c.rect(0.10, 1.16, 1.9, 0.42, 0xD9BE8E)
    for k in range(7):
        with c.a(-0.70 + 0.27 * k, 1.20, 0.94):
            (cle_plate if k % 2 else tournevis)(c)
    with c.a(1.28, 0.42, 1.25):
        cle_plate(c, 0.80, ROUGE)


def hotel(c):
    c.rect(0, 0, 2.9, 0.12, 0x7A2230)
    c.rect(-0.96, 0.56, 0.90, 0.92, BOIS2)            # le tableau des clés
    for j in range(3):
        for i in range(4):
            x, y = -1.29 + 0.22 * i, 0.62 + 0.28 * j
            c.rect(x, y, 0.18, 0.24, 0x5A3A28, t=FIN)
            if (i * 3 + j) % 5:
                with c.a(x - 0.02, y + 0.03):
                    cle(c, 0.19, OR, 0.010, 0.22)
    with c.a(-0.96, 0.12):             # la sonnette
        c.rect(0, 0, 0.44, 0.10, OR)
        c.poly([(x, max(y, 0) + 0.10) for x, y in cercle(20, 0.19, 0.20, 0, 180)], 0xF0CE7A)
        c.ell(0, 0.32, 0.035, 0.035, OR)
    with c.a(-0.08, 0.12):
        valise(c, 0x8A5A3A, 0.62, 0.40)
        with c.a(0.0, 0.40):
            valise(c, 0x27405E, 0.50, 0.28)
    with c.a(0.86, 0.12):              # le lit défait
        c.rect(-0.46, 0, 0.07, 0.72, BOIS2)
        c.rect(0.46, 0, 0.07, 0.44, BOIS2)
        c.rect(0, 0.10, 0.88, 0.20, BLANC)
        c.rect(0.10, 0.20, 0.68, 0.18, 0x3A6FB5, r=0.05)
        c.rect(-0.30, 0.30, 0.26, 0.14, BLANC, r=0.05)
    for x, y, h in ((0.62, 0.70, 0.12), (0.76, 0.88, 0.17), (0.86, 1.12, 0.22)):
        c.fil([(x - h * 0.4, y + h), (x + h * 0.4, y + h), (x - h * 0.4, y), (x + h * 0.4, y)], h * 0.20, BLANC, t=FIN)
    corde(c, 1.22, 1.50)
    c.ell(1.22, 1.24, 0.24, 0.24, 0x2A2F5A)
    c.poly([(1.22 + 0.17 * math.cos(math.radians(a)), 1.24 + 0.17 * math.sin(math.radians(a))) for a in range(60, 301, 20)]
           + [(1.30 + 0.135 * math.cos(math.radians(a)), 1.24 + 0.135 * math.sin(math.radians(a))) for a in range(280, 79, -20)], 0xF6DC7A, t=FIN)


def salle_sport(c):
    c.rect(0, 0, 2.9, 0.06, 0x4A4E5C)
    with c.a(-0.92, 0.06):             # le tapis roulant
        c.poly([(-0.52, 0.04), (0.46, 0.10), (0.46, 0.20), (-0.52, 0.12)], 0x34323A, rond=0.03)
        c.fil([(0.36, 0.14), (0.24, 0.98)], 0.055, ZINC)
        c.fil([(0.24, 0.80), (-0.10, 0.76)], 0.04, ZINC)
        c.rect(0.20, 0.94, 0.30, 0.18, NOIR, r=0.02)
        c.rect(0.20, 0.98, 0.22, 0.10, 0x7AF0A0, t=0)
    with c.a(0.18, 0.06):              # le râtelier
        for y in (0.12, 0.44):
            c.rect(0, y, 0.92, 0.04, FER)
            for k in range(3):
                with c.a(-0.29 + 0.29 * k, y + 0.04, 0.80):
                    haltere(c, 0.32, (ROUGE, NOIR, BLEU)[(k + (y > 0.3)) % 3])
        for s in (-1, 1):
            c.rect(s * 0.43, 0, 0.05, 0.62, FER)
    corde(c, 1.10, 1.50)
    c.rect(1.10, 0.62, 0.32, 0.82, ROUGE, r=0.05)
    c.rect(1.10, 1.16, 0.32, 0.08, BLANC, t=FIN)
    with c.a(0.92, 0.06):
        ballon(c, 0.22, 0x3FA7A6, 9)
    c.rect(0.10, 1.10, 0.86, 0.40, JAUNE)
    c.texte(0.10, 1.30, "SOUFFLE !", 0.15, NOIR)


def sandwicherie(c):
    with c.a(-0.72, 0.10):             # le sandwich géant
        c.rect(0, 0, 1.40, 0.18, PAIN, r=0.09)
        c.rect(0, 0.14, 1.36, 0.07, 0xF29A8A, r=0.02)
        c.rect(0, 0.20, 1.38, 0.05, JAUNE, r=0.015)
        c.poly([(-0.72 + 0.09 * k, 0.24 if k % 2 else 0.30) for k in range(17)] + [(0.70, 0.34), (-0.70, 0.34)], 0x72B34C)
        for k in range(6):
            c.ell(-0.55 + 0.22 * k, 0.335, 0.085, 0.030, ROUGE)
        c.rect(0, 0.35, 1.40, 0.20, PAIN, r=0.10)
        for k in range(6):
            c.trait([(-0.50 + 0.19 * k, 0.44), (-0.42 + 0.19 * k, 0.52)], 0.018)
        c.fil([(0, 0.52), (0, 0.72)], 0.018, OSIER, t=FIN)
        c.poly([(0, 0.70), (0.20, 0.65), (0, 0.60)], ROUGE)
    c.rect(-0.72, 0, 1.56, 0.10, BOIS)
    for k in range(3):                 # les salades
        with c.a(0.26 + 0.42 * k, 0.0, 1.12):
            for i in range(6):
                c.ell(-0.12 + 0.048 * i, 0.145 + 0.022 * (i % 2), 0.045, 0.040, (0x72B34C, ROUGE, 0xF2D23C, 0x9ACB6A)[(i + k) % 4], t=FIN)
            c.poly([(-0.10, 0), (0.10, 0), (0.17, 0.14), (-0.17, 0.14)], VERRE, rond=0.02)
    tablette(c, 0.10, 1.46, 0.66, BOIS2)
    for k in range(4):
        with c.a(0.24 + 0.16 * k, 0.66):
            bouteille(c, (0xF29A3A, 0xE0508A, 0x9ACB6A, 0x7CC3E0)[k], 0.36, 0.11, BLANC, (VERT, ROUGE, VERT, BLEU)[k])
    for k in range(3):
        with c.a(0.92 + 0.20 * k, 0.66):
            c.poly([(-0.085, 0), (0.085, 0), (0.095, 0.28), (-0.095, 0.28)], (JAUNE, ROUGE, BLEU)[k], rond=0.01)
            c.ell(0, 0.14, 0.05, 0.04, 0xF6E3B0, t=FIN)
    for k in range(3):
        with c.a(-1.16 + 0.44 * k, 1.02):
            c.poly([(-0.17, 0), (0.17, 0), (0.0, 0.30)], CREME)
            c.poly([(-0.17, 0.02), (0.17, 0.02), (0.15, 0.085), (-0.15, 0.085)], (0x72B34C, 0xF29A8A, ROUGE)[k], t=FIN)
    tablette(c, -1.42, -0.06, 1.02, BOIS2)


def bar(c):
    c.rect(0, 0, 2.9, 0.10, 0x4A2F1F)
    with c.a(-1.02, 0.10):
        tonneau(c, 0.66)
        c.fil([(0.0, 0.22), (0.0, 0.14)], 0.04, OR, t=FIN)
    for k in range(3):
        with c.a(-0.46 + 0.31 * k, 0.10, 1.55):
            chope(c, 0.22)
    with c.a(0.72, 0.10):              # la tireuse
        c.rect(0, 0, 0.50, 0.06, ZINC)
        c.rect(0, 0.06, 0.09, 0.46, OR)
        c.rect(0, 0.50, 0.54, 0.10, OR, r=0.03)
        for k in range(3):
            c.fil([(-0.17 + 0.17 * k, 0.50), (-0.17 + 0.17 * k, 0.42)], 0.03, ZINC, t=FIN)
            c.rect(-0.17 + 0.17 * k, 0.60, 0.05, 0.18, (ROUGE, NOIR, VERT)[k], r=0.015)
    with c.a(1.18, 0.10):              # le cocktail
        c.trait([(0, 0.01), (0, 0.22)], 0.018)
        c.ell(0, 0.012, 0.10, 0.015, VERRE, t=FIN)
        c.poly([(0, 0.20), (0.19, 0.46), (-0.19, 0.46)], VERRE)
        c.poly([(0, 0.21), (0.15, 0.42), (-0.15, 0.42)], 0xF0586A, t=0)
        c.fil([(-0.02, 0.32), (0.14, 0.56)], 0.014, OSIER, t=FIN)
        c.poly([(0.02, 0.56), (0.28, 0.56), (0.15, 0.68)], JAUNE)
    tablette(c, -1.42, 1.42, 1.00, BOIS2)
    for k in range(13):
        with c.a(-1.32 + 0.22 * k, 1.00):
            bouteille(c, (0x35573C, 0xB5672A, 0x5A2438, 0xE9C46A, 0x3A6FB5)[k * 3 % 5], 0.36 + 0.05 * (k % 3), 0.10, CREME if k % 3 else ROUGE, (OR, ROUGE, NOIR)[k % 3])


def cadeaux(c):
    c.rect(0, 0, 2.9, 0.12, 0xF3E0E4)
    for x, y, col, l, r in ((-1.14, 0.12, ROUGE, 0.50, JAUNE), (-1.12, 0.50, BLEU, 0.36, BLANC), (-0.62, 0.12, VERT, 0.38, ROUGE), (1.20, 0.12, VIOLET, 0.42, JAUNE)):
        with c.a(x, y):
            boite_cadeau(c, col, l, r)
    with c.a(-0.10, 0.12):             # la boule à neige et son château
        c.ell(0, 0.34, 0.25, 0.25, 0xCDEBF6)
        with c.a(0, 0.20, 0.56):
            chateau(c, 0.62, 0xB4AFC0)
        for k in range(9):
            c.ell(-0.16 + 0.04 * k, 0.30 + 0.05 * (k * 5 % 5), 0.011, 0.011, BLANC, t=0)
        c.rect(0, 0, 0.42, 0.15, ROUGE, r=0.03)
    for k in range(3):
        with c.a(0.36 + 0.20 * k, 0.12, 1.15):
            c.fil([(0.055, 0.12), (0.10, 0.11), (0.055, 0.04)], 0.02, (ROUGE, BLEU, JAUNE)[k], t=FIN)
            c.rect(0, 0, 0.12, 0.15, (ROUGE, BLEU, JAUNE)[k], r=0.01)
            coeur(c, 0, 0.075, 0.032, BLANC)
    tablette(c, -0.36, 1.46, 0.84, BOIS2)
    with c.a(0.06, 0.84):
        chateau(c, 0.62, 0xA6A0B2)
    for k in range(4):                 # les cartes postales
        with c.a(0.58 + 0.24 * k, 0.84):
            c.rect(0, 0, 0.21, 0.30, BLANC)
            c.rect(0, 0.03, 0.17, 0.24, (0x7FC0DC, 0xF6C84A, 0xF29DB2, 0x9ACB6A)[k], t=0)
            c.poly([(-0.08, 0.05), (0.08, 0.05), (0.02, 0.16), (-0.03, 0.10)], (VERT, ORANGE, VIOLET, BLEU)[k], t=0)
    guirlande(c, -1.46, 1.46, 1.62)


def poste(c):
    c.rect(0, 0, 2.9, 0.08, 0xE9E2D4)
    for x, y, l, h in ((-1.14, 0.08, 0.60, 0.38), (-1.20, 0.46, 0.44, 0.28), (-0.58, 0.08, 0.44, 0.30), (-0.62, 0.38, 0.32, 0.22), (-1.18, 0.74, 0.30, 0.20)):
        with c.a(x, y):
            carton(c, l, h)
            c.rect(l * 0.26, h * 0.30, l * 0.26, h * 0.26, BLANC, t=FIN)
    with c.a(0.12, 0.08):              # la boîte aux lettres
        c.rect(0, 0, 0.10, 0.34, FER)
        c.rect(0, 0.32, 0.56, 0.72, JAUNE, r=0.05)
        c.rect(0, 0.84, 0.40, 0.055, NOIR, t=FIN)
        c.rect(0, 0.46, 0.38, 0.26, clair(JAUNE, 0.4), t=FIN)
        c.trait([(-0.12, 0.62), (0.12, 0.62)])
        c.trait([(-0.12, 0.55), (0.08, 0.55)])
        with c.a(0.06, 0.86, 0.85, 14):
            lettre(c, 0.30)
    for k in range(3):
        with c.a(0.68 + 0.30 * k, 0.10 + 0.02 * (k % 2), 1.0, (-8, 5, -3)[k]):
            lettre(c, 0.30, (BLANC, 0xF6E3B8, 0xDDECF6)[k], (ROUGE, BLEU, VERT)[k])
    with c.a(0.86, 0.64, 1.25):         # le pigeon fatigué
        c.rect(0, -0.045, 0.62, 0.04, BOIS2)
        c.poly([(-0.14, 0.10), (-0.36, 0.06), (-0.32, 0.17), (-0.12, 0.20)], 0x6A7488)
        c.ell(0, 0.14, 0.20, 0.135, 0x8A94A8)
        c.ell(-0.04, 0.14, 0.12, 0.075, 0x6A7488, t=FIN)
        c.ell(0.17, 0.30, 0.080, 0.085, 0x7A84A0)
        c.poly([(0.24, 0.32), (0.32, 0.29), (0.24, 0.27)], ORANGE, t=FIN)
        c.trait([(0.17, 0.32), (0.21, 0.32)], 0.016)
        with c.a(0.36, 0.17, 0.8, -12):
            lettre(c, 0.22)


def bureau(c):
    c.rect(0, 0, 2.9, 0.12, 0xDDE2E6)
    with c.a(-1.18, 0.12):
        plante(c, 0.82, 0x4C8F50, BLANC)
    for x, n in ((-0.60, 9), (-0.22, 6)):
        for k in range(n):             # les dossiers en attente
            c.rect(x + 0.012 * (k * 5 % 3 - 1), 0.12 + 0.052 * k, 0.32, 0.052, (0xE0A92E, 0xF6E3B8, 0x7FA0C0, 0xD98C7A)[k % 4])
    with c.a(0.36, 0.12):              # le grand tampon
        c.ell(0, 0.50, 0.11, 0.09, BOIS)
        c.rect(0, 0.16, 0.09, 0.32, BOIS)
        c.rect(0, 0.06, 0.40, 0.12, BOIS2)
        c.rect(0, 0, 0.42, 0.065, ROUGE)
    with c.a(0.98, 0.12):
        ecran(c, 0.62, 0.42, 0x3F78A6)
        for k in range(4):
            c.rect(-0.18 + 0.12 * k, 0.15, 0.07, 0.08 + 0.055 * k, (ROUGE, JAUNE, VERT, BLANC)[k], t=0)
    affiche(c, 0.38, 0.80, 0.62, 0.74, BLANC)
    c.trait([(0.13, 0.92), (0.13, 1.42)], 0.018)
    c.trait([(0.13, 0.92), (0.62, 0.92)], 0.018)
    c.trait([(0.15, 1.36), (0.28, 1.24), (0.36, 1.28), (0.48, 1.06), (0.60, 0.98)], 0.026)
    with c.a(1.10, 1.24):
        corde(c, 0, 0.20)
        cadran(c, 0, 0, 0.22, BLANC)
    c.rect(-0.62, 0.92, 0.78, 0.50, 0x2F6B5A)
    c.texte(-0.62, 1.25, "RÉUNION", 0.12, BLANC)
    c.texte(-0.62, 1.07, "À VIE", 0.12, BLANC)


def boite(c):
    for k in range(10):                # le rideau
        x = -1.35 + 0.30 * k
        c.rect(x, 0.0, 0.30, 1.69, (0x4A1F5A, 0x5C2A70)[k % 2], t=FIN)
    corde(c, 0.0, 1.60)
    c.ell(0, 1.20, 0.38, 0.38, 0xC9D4E4)
    for j in range(-3, 4):
        y = 1.20 + 0.105 * j
        w = math.sqrt(max(0.38 ** 2 - (0.105 * j) ** 2, 0))
        for i in range(-3, 4):
            u = math.sin(i * 0.42) * w
            c.rect(u, y - 0.04, 0.10 * max(math.cos(i * 0.42), 0.35), 0.082, (0xFFFFFF, 0x9FB4D8, 0xF0A0E0, 0xA0E8F0, 0xF6E08A)[(i * 3 + j * 5) % 5], t=0)
    c.trait([(0.38 * math.cos(math.radians(a)), 1.20 + 0.38 * math.sin(math.radians(a))) for a in range(0, 361, 10)], 0.02)
    for a, col in ((200, 0xF6E08A), (235, 0xF0A0E0), (305, 0xA0E8F0), (340, 0xF6E08A)):
        u, v = math.cos(math.radians(a)), math.sin(math.radians(a))
        c.poly([(0.42 * u, 1.20 + 0.42 * v), (1.35 * u - 0.16 * v, 1.20 + 1.35 * v + 0.16 * u), (1.35 * u + 0.16 * v, 1.20 + 1.35 * v - 0.16 * u)], col, t=0)
    for x in (-1.22, 1.22):
        with c.a(x, 0):
            enceinte(c, 0.92)
    for x, col, m in ((-0.62, 0x1A1424, False), (0.02, 0x1A1424, True), (0.64, 0x1A1424, False)):
        with c.a(x, 0, 1.0, 0, m):     # les danseurs
            c.fil([(-0.04, 0.42), (-0.13, 0.20), (-0.08, 0.0)], 0.075, col, t=0)
            c.fil([(0.04, 0.42), (0.15, 0.24), (0.26, 0.10)], 0.075, col, t=0)
            c.fil([(0, 0.40), (0.02, 0.66)], 0.15, col, t=0)
            c.fil([(0.04, 0.66), (0.22, 0.80), (0.30, 0.98)], 0.055, col, t=0)
            c.fil([(0.0, 0.66), (-0.20, 0.58), (-0.24, 0.42)], 0.055, col, t=0)
            c.ell(0.03, 0.82, 0.075, 0.09, col, t=0)
    for x, y in ((-0.82, 1.42), (0.82, 1.38), (-1.20, 1.18), (1.22, 1.20)):
        c.ell(x, y, 0.05, 0.036, JAUNE, angle=20)
        c.fil([(x + 0.045, y), (x + 0.045, y + 0.17), (x + 0.12, y + 0.13)], 0.018, JAUNE, t=FIN)


def vacant(c):
    # Le blanc passé sur la vitre, à grands coups de brosse ; derrière, des cartons.
    for x, y, a in ((-1.10, 0.95, 0), (-0.52, 1.18, 1), (0.10, 0.90, 2), (0.70, 1.18, 3), (1.20, 0.92, 4)):
        c.fil(lisse([(x + (0.10 + 0.034 * t) * math.cos(t * 0.95 + a), y + (0.07 + 0.024 * t) * math.sin(t * 0.95 + a)) for t in range(16)]), 0.10, 0xF2EFE6, t=0.006)
    for x, l, h in ((-1.16, 0.52, 0.36), (-0.70, 0.36, 0.26), (1.12, 0.46, 0.32)):
        with c.a(x, 0):
            carton(c, l, h)
    with c.a(-1.10, 0.36):
        carton(c, 0.38, 0.24)
    with c.a(0.62, 0, 1.0, 5):
        balai(c, 1.24)
    with c.a(0.22, 0):
        seau(c, 0.32)
    c.rect(-0.16, 0.64, 0.86, 0.60, BLANC)
    c.rect(-0.16, 0.67, 0.80, 0.54, 0xD0532F, t=FIN)
    c.texte(-0.16, 1.04, "À LOUER", 0.17, BLANC)
    c.texte(-0.16, 0.80, "FANTÔME INCLUS", 0.075, BLANC)
    for k in range(5):                 # la toile d'araignée
        c.trait([(1.46, 1.68), (1.46 - 0.52 * math.cos(math.radians(22.5 * k)), 1.68 - 0.52 * math.sin(math.radians(22.5 * k)))], 0.008)
        if k:
            for r in (0.18, 0.32, 0.46):
                c.trait([(1.46 - r * math.cos(math.radians(22.5 * (k - 1))), 1.68 - r * math.sin(math.radians(22.5 * (k - 1)))), (1.46 - r * math.cos(math.radians(22.5 * k)), 1.68 - r * math.sin(math.radians(22.5 * k)))], 0.008)


# ------------------------------------------------- Le fond des salles (4,6 m sur 2,6 m) ----

def fond_rayons(c):
    for j in range(5):
        y = 0.10 + 0.31 * j
        for i in range(15):
            g = (i * 7 + j * 5) % 11
            h = 0.12 + 0.012 * g
            c.rect(-1.40 + 0.20 * i, y, 0.165 - 0.004 * (g % 4), h, clair((SAGES + VIVES)[(i * 5 + j * 3) % 15], 0.25), t=FIN)
        c.rect(0, y - 0.035, 2.98, 0.035, BOIS, t=FIN)
    for k in range(4):
        c.rect(-1.485 + 0.99 * k, 0, 0.045, 1.69, BOIS2, t=FIN)


def fond_tables(c):
    c.rect(0, 0, 3.0, 0.62, 0x8A5A3A, t=FIN)
    for k in range(10):
        c.rect(-1.35 + 0.30 * k, 0.08, 0.22, 0.46, 0x9C6A46, t=FIN)
    c.rect(0, 0.60, 3.0, 0.045, 0xB07A48, t=FIN)
    for x, l, h, col in ((-1.12, 0.44, 0.34, 0x9FD0E8), (-0.50, 0.32, 0.44, 0xE8C070), (0.16, 0.50, 0.36, 0xB5C98A), (1.10, 0.40, 0.46, 0xD98C7A)):
        cadre(c, x, 0.84, l, h, col, BOIS2, 0.035)
    c.ell(0.64, 1.10, 0.13, 0.13, OR)
    c.ell(0.64, 1.10, 0.10, 0.10, CREME, t=FIN)
    c.trait([(0.64, 1.10), (0.64, 1.17)])
    c.trait([(0.64, 1.10), (0.69, 1.08)])


def fond_fauteuils(c):
    for k in range(4):
        x = -1.125 + 0.75 * k
        c.rect(x, 0.52, 0.56, 0.90, OR, r=0.05)
        c.rect(x, 0.56, 0.48, 0.82, 0xCFE6EC, r=0.04, t=FIN)
        c.trait([(x - 0.12, 0.80), (x + 0.08, 1.16)])
        c.trait([(x - 0.02, 0.78), (x + 0.14, 1.06)])
        for y in (0.68, 0.94, 1.20):
            for s in (-1, 1):
                c.ell(x + s * 0.32, y, 0.030, 0.030, 0xFFF3C0, t=FIN)
        c.rect(x, 0.42, 0.62, 0.05, BLANC)
        for i in range(4):
            c.rect(x - 0.20 + 0.12 * i, 0.47, 0.06, 0.11, VIVES[(i * 3 + k) % 8], t=FIN)
    c.rect(0, 1.56, 3.0, 0.05, 0xD9B8C4, t=FIN)


def fond_bureaux(c):
    c.rect(-0.96, 0, 1.00, 1.30, 0xC9D0D6, t=FIN)
    for j in range(4):
        dos_de_livres(c, -1.40, -0.52, 0.06 + 0.31 * j, [0x3F78A6, 0xD9D3C2, 0xB5482E, 0x5C8F8A, 0xE0A92E], 0.24, j * 2 + 1)
    affiche(c, 0.02, 0.62, 0.62, 0.84, 0x7FC0DC)
    c.poly([(-0.24, 0.72), (0.28, 0.72), (0.12, 1.06), (0.0, 0.90), (-0.10, 1.00)], VERT, t=FIN)
    c.ell(0.16, 1.24, 0.06, 0.06, JAUNE, t=FIN)
    affiche(c, 0.78, 0.62, 0.62, 0.84, 0xF0C070)
    for k in range(4):
        c.rect(0.60 + 0.12 * k, 0.70, 0.075, 0.12 + 0.12 * k, (ROUGE, BLEU, VERT, VIOLET)[k], t=FIN)
    with c.a(1.30, 1.24):
        cadran(c, 0, 0, 0.13, BLANC)
    with c.a(1.28, 0):
        plante(c, 0.86)


def fond_portants(c):
    for y in (0.92, 0.08):
        c.rect(0, y + 0.66, 2.94, 0.030, ZINC, t=FIN)
    for j in range(2):
        for i in range(16):
            with c.a(-1.40 + 0.187 * i, 1.52 - 0.84 * j, 0.80):
                col = clair((SAGES + VIVES)[(i * 4 + j * 7 + i // 3) % 15], 0.18)
                c.poly([(-0.09, -0.02), (0.09, -0.02), (0.125, -0.70 - 0.05 * (i % 3)), (-0.125, -0.70 - 0.05 * (i % 3))], col, t=FIN, rond=0.015)
                c.trait([(0, -0.02), (0, 0.07)], 0.008)


def fond_machines(c):
    for i in range(15):
        for j in range(9):
            if (i + j) % 2 == 0:
                c.rect(-1.40 + 0.20 * i, 0.19 * j, 0.20, 0.19, 0xE4EEF0, t=0)
    for k in range(4):
        with c.a(-1.14 + 0.76 * k, 0):
            c.rect(0, 0, 0.64, 0.82, 0xD8DDE2, t=FIN)
            c.ell(0, 0.40, 0.20, 0.20, 0x8FA6B0, t=FIN)
            c.ell(0, 0.40, 0.14, 0.14, 0x5A7A8A, t=FIN)
            c.rect(0, 0.70, 0.50, 0.06, 0x5A6070, t=0)
    c.fil([(-1.5, 1.42), (1.5, 1.42)], 0.07, ZINC, t=FIN)
    for x in (-0.76, 0.76):
        c.fil([(x, 0.82), (x, 1.42)], 0.055, ZINC, t=FIN)
    c.rect(0, 1.00, 1.0, 0.24, 0xF0C23C, t=FIN)
    c.trait([(-0.40, 1.16), (0.40, 1.16)])
    c.trait([(-0.40, 1.08), (0.20, 1.08)])


def fond_comptoir(c):
    c.rect(0, 0.30, 2.6, 1.20, 0x5A3A28)
    c.rect(0, 0.36, 2.44, 1.06, 0x9FC4CC, t=FIN)
    for y in (0.40, 0.80, 1.16):
        c.rect(0, y - 0.035, 2.5, 0.035, BOIS, t=FIN)
        for k in range(17):
            with c.a(-1.16 + 0.145 * k, y):
                if (k + int(y * 10)) % 5 == 0:
                    verre_a_pied(c, 0xF0D878, 0.17)
                else:
                    bouteille(c, (0x35573C, 0xB5672A, 0x7A2438, 0xE9C46A, 0x3A6FB5, 0xC9553A)[(k * 5 + int(y * 7)) % 6], 0.24 + 0.02 * (k % 3), 0.072, CREME if k % 2 else None, None)
    c.rect(0, 1.48, 2.7, 0.09, BOIS2)
    c.rect(0, 0, 2.9, 0.26, BOIS2, t=FIN)


def fond_images(c):
    c.rect(0, 0, 3.0, 0.10, 0xB0A894, t=FIN)
    for x, y, l, h, col, d in ((-1.16, 0.56, 0.50, 0.66, 0x7FC0DC, 0), (-0.44, 0.70, 0.66, 0.50, 0xE8C070, 1), (0.36, 0.52, 0.52, 0.76, 0xC8506A, 2), (1.08, 0.66, 0.60, 0.56, 0x8FC46A, 3)):
        cadre(c, x, y, l, h, col, OR if d % 2 else NOIR, 0.045)
        if d == 0:
            c.poly([(x - 0.18, y + 0.06), (x + 0.18, y + 0.06), (x + 0.02, y + 0.42)], VERT, t=FIN)
        elif d == 1:
            c.ell(x, y + 0.25, 0.13, 0.13, ROUGE, t=FIN)
        elif d == 2:
            c.ell(x, y + 0.44, 0.10, 0.12, PEAU, t=FIN)
            c.poly([(x - 0.17, y + 0.06), (x + 0.17, y + 0.06), (x + 0.08, y + 0.30), (x - 0.08, y + 0.30)], 0x27405E, t=FIN)
        else:
            c.rect(x - 0.08, y + 0.08, 0.16, 0.30, BLEU, t=FIN)
            c.rect(x + 0.12, y + 0.08, 0.10, 0.20, JAUNE, t=FIN)
        c.poly([(x - 0.07, 1.60), (x + 0.07, 1.60), (x + 0.12, 1.48), (x - 0.12, 1.48)], FER, t=FIN)


# ------------------------------------- Le milieu des salles (3,9 m sur 2,2 m), à mi-chemin du fond ----

def milieu_rayons(c):
    for x in (-0.86, 0.72):
        with c.a(x, 0):
            c.rect(0, 0, 0.94, 0.42, BOIS)
            c.rect(0, 0.42, 1.00, 0.04, BOIS2)
            for i in range(5):
                for j in range(2 if i % 2 else 1):
                    c.rect(-0.38 + 0.19 * i, 0.46 + 0.13 * j, 0.17, 0.13, clair(VIVES[(i * 3 + j + (x > 0)) % 8], 0.15), t=FIN)
            for i in range(4):
                c.rect(-0.35 + 0.23 * i, 0.08, 0.19, 0.26, 0x9C6A46, t=FIN)


def milieu_tables(c):
    for x in (-0.94, 0.62):
        with c.a(x, 0):
            for s in (-1, 1):          # les chaises
                c.rect(s * 0.44, 0, 0.035, 0.30, BOIS2, t=FIN)
                c.rect(s * 0.30, 0, 0.035, 0.30, BOIS2, t=FIN)
                c.rect(s * 0.37, 0.29, 0.22, 0.045, BOIS)
                c.rect(s * 0.46, 0.33, 0.045, 0.34, BOIS)
            c.rect(0, 0, 0.05, 0.46, FER, t=FIN)
            c.rect(0, 0, 0.30, 0.03, FER, t=FIN)
            c.rect(0, 0.46, 0.56, 0.05, BLANC)
            with c.a(-0.10, 0.51):
                verre_a_pied(c, 0x9C2F45, 0.14)
            with c.a(0.10, 0.51, 0.6):
                bouteille(c, 0x35573C, 0.36, 0.09)


def milieu_fauteuils(c):
    for x in (-0.92, 0.64):
        with c.a(x, 0):
            c.ell(0, 0.02, 0.20, 0.025, ZINC)
            c.rect(0, 0.02, 0.07, 0.24, ZINC)
            c.rect(0, 0.42, 0.46, 0.46, 0x3A3A48, r=0.07)
            c.rect(0, 0.24, 0.52, 0.16, 0x4A4A5A, r=0.05)
            for s in (-1, 1):
                c.rect(s * 0.28, 0.36, 0.09, 0.14, ZINC, r=0.03)
            c.rect(0, 0.90, 0.22, 0.13, 0x3A3A48, r=0.04)


def milieu_bureaux(c):
    for x in (-0.80, 0.78):
        with c.a(x, 0):
            c.rect(0.04, 0.46, 0.34, 0.42, 0x4A5A72, r=0.08)
            c.rect(0, 0, 1.08, 0.44, 0xE4DCCB)
            c.rect(0, 0.42, 1.16, 0.05, BOIS)
            c.rect(-0.30, 0.10, 0.34, 0.24, 0xD0C6B0, t=FIN)
            with c.a(0.26, 0.47):
                ecran(c, 0.36, 0.25, 0x7FC0DC)
            for k in range(3):
                c.rect(-0.30, 0.47 + 0.03 * k, 0.24, 0.03, (BLANC, 0xF6E3B8)[k % 2], t=FIN)


def milieu_portants(c):
    with c.a(-0.80, 0):
        c.rect(0, 0, 0.05, 0.98, ZINC, t=FIN)
        c.ell(0, 0.02, 0.24, 0.025, ZINC)
        for k in range(7):
            x = -0.33 + 0.11 * k
            c.poly([(x - 0.05, 0.94), (x + 0.05, 0.94), (x + 0.085, 0.36), (x - 0.085, 0.36)], clair((SAGES + VIVES)[k * 4 % 15], 0.15), t=FIN, rond=0.012)
        c.ell(0, 0.96, 0.42, 0.035, ZINC)
    with c.a(0.72, 0):
        c.rect(0, 0, 0.98, 0.34, 0xE4DCCB)
        c.rect(0, 0.34, 1.06, 0.04, BLANC)
        for i in range(3):
            for j in range(3 - i % 2):
                c.rect(-0.32 + 0.32 * i, 0.38 + 0.055 * j, 0.26, 0.055, clair(VIVES[(i * 3 + j * 2) % 8], 0.2), r=0.015, t=FIN)


def milieu_machines(c):
    with c.a(-0.78, 0):
        c.rect(0, 0.44, 1.16, 0.07, BOIS)
        for s in (-1, 1):
            c.rect(s * 0.48, 0, 0.09, 0.45, BOIS2)
        c.rect(-0.30, 0.51, 0.28, 0.16, ROUGE, r=0.015)
        with c.a(0.10, 0.52, 0.55):
            marteau(c)
        c.rect(0.34, 0.51, 0.20, 0.26, ZINC, r=0.02)
        c.rect(0, 0.14, 0.88, 0.04, BOIS2)
    with c.a(0.80, 0):
        c.rect(0, 0, 0.62, 0.72, 0xC9D0D6, r=0.02)
        c.rect(0, 0.42, 0.46, 0.20, 0x5A7A8A, t=FIN)
        for k in range(3):
            c.ell(-0.14 + 0.14 * k, 0.26, 0.036, 0.036, (ROUGE, JAUNE, VERT)[k], t=FIN)


def milieu_comptoir(c):
    c.rect(-0.24, 0, 2.30, 0.68, 0x6A3A28)
    for k in range(6):
        c.rect(-1.18 + 0.38 * k, 0.08, 0.29, 0.50, 0x8A5236, t=FIN)
    c.rect(-0.24, 0.66, 2.42, 0.07, ZINC)
    with c.a(-0.92, 0.73, 0.9):
        chope(c, 0.18)
    with c.a(-0.44, 0.73):
        c.rect(0, 0, 0.34, 0.28, ROUGE, r=0.03)
        c.rect(0, 0.05, 0.22, 0.09, NOIR, t=FIN)
    with c.a(0.36, 0.73):
        c.rect(0, 0, 0.06, 0.24, OR, t=FIN)
        c.rect(0, 0.22, 0.26, 0.06, OR, t=FIN)
    for x in (-0.70, 0.02, 0.74):
        c.rect(x, 0, 0.045, 0.40, FER, t=FIN)
        c.ell(x, 0.015, 0.13, 0.02, FER, t=FIN)
        c.ell(x, 0.42, 0.15, 0.05, ROUGE)


def milieu_images(c):
    with c.a(-0.60, 0):
        c.rect(0, 0.20, 1.10, 0.09, 0x5A3A28)
        for s in (-1, 1):
            c.rect(s * 0.44, 0, 0.07, 0.20, FER)
    with c.a(0.86, 0):
        c.rect(0, 0, 0.36, 0.60, BLANC)
        with c.a(0, 0.60, 0.9):
            tete(c, 0xD9D2C4, 3, 0.36, 0xF1ECE0, True)


FONDS = [fond_rayons, fond_tables, fond_fauteuils, fond_bureaux, fond_portants, fond_machines, fond_comptoir, fond_images]
MILIEUX = [milieu_rayons, milieu_tables, milieu_fauteuils, milieu_bureaux, milieu_portants, milieu_machines, milieu_comptoir, milieu_images]
AUTREMENT = {"burger": burger_, "velo": velo_}


def dessin_de(no):
    if no < len(mt.METIERS):
        cle = mt.METIERS[no]["cle"]
        return cle, AUTREMENT.get(cle) or globals()[cle]
    no -= len(mt.METIERS)
    f = (FONDS + MILIEUX)[no]
    return f.__name__, f


def case(arg):
    no, polices = arg
    c = Crayon(METRES, LIG / POINTS, POINTS, polices)
    with c.a(METRES / 2, 0):
        dessin_de(no)[1](c)
    return no, c.rendre()


def main():
    polices, sortie = sys.argv[1:3]
    total = len(mt.METIERS) + 16
    qui = [no for no in range(total) if len(sys.argv) < 5 or dessin_de(no)[0] in sys.argv[4:]]
    with Pool(4) as pool:
        cases = dict(pool.imap_unordered(case, [(no, polices) for no in qui]))
    if len(sys.argv) < 5:
        planche = Image.new("RGBA", (LARGE, HAUT), 0)
        for no, im in cases.items():
            planche.paste(im, (no % PAR_RANG * COL, no // PAR_RANG * LIG))
        planche.save(sortie)
        print(sortie, planche.size, total, "cases,", round(os.path.getsize(sortie) / 1e6, 2), "Mo")
    if len(sys.argv) > 3:
        n = len(qui)
        cols = 3 if n > 4 else 2
        fois = 2
        res = Image.new("RGB", (cols * (COL * fois + 8), math.ceil(n / cols) * (LIG * fois + 8)), (90, 84, 80))
        for k, no in enumerate(qui):
            res.paste(voir(cases[no], fois=fois), (k % cols * (COL * fois + 8) + 4, k // cols * (LIG * fois + 8) + 4))
        res.save(sys.argv[3], quality=88)
        print(sys.argv[3], res.size)


if __name__ == "__main__":
    main()
