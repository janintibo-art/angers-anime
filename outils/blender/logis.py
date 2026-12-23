"""Les logis où les amis du roi l'invitent (outils/gens/soirees). Un caractère par maison, et une place pour chacun.

Chaque salle dit au jeu où l'on se tient, dans « postes » : une place, c'est [x, y, z, angle, assis (1) ou debout (0)] ;
l'angle est celui du modèle (0 : il regarde vers -z, comme dans le jeu). « gestes » : ce que l'on peut y faire
(manger, dormir, coffre, service…), et où. scripts/logis.gd lit tout cela."""
import math

import numpy as np

from atelier import *  # noqa: F401,F403
from boutiques import baguette_, miche, tarte
from demeures import assiette, coffre, coupe, feu, plafond_a_solives
from meubles import *  # noqa: F401,F403


def vers(x, z, cx, cz):
    """L'angle du modèle posé en (x, z) pour qu'il regarde (cx, cz)."""
    return round(math.atan2(-(cx - x), -(cz - z)), 3)


def place(x, z, cx, cz, assis=1, y=0.0):
    return [round(x, 3), round(y, 3), round(z, 3), vers(x, z, cx, cz), assis]


def porte_maison(s, milieu, coul, h=2.15, l=0.95, cadre_=CREME, epais=0.06):
    """La porte d'entrée vue du dedans, fermée : deux panneaux, un bouton de cuivre."""
    with s.ici((0, 0, milieu), math.pi / 2):
        s.boite((0, h / 2, epais / 2), (l, h, epais), coul, style=BOIS)
        for b, ht in ((0.16, 0.72), (1.02, h - 1.18)):
            s.cadre((-l / 2 + 0.13, b, epais + 0.002), (l - 0.26, 0, 0), (0, ht, 0), 0.05, clair(coul, 0.12), 0.02, BOIS)
        s.boule((l / 2 - 0.09, 0.98, epais + 0.045), 0.030, LAITON, 9, 6, OR)
        s.boite((l / 2 - 0.09, 0.98, epais + 0.004), (0.06, 0.16, 0.010), LAITON, style=OR)
        s.moulure([(-l / 2, 0, 0.002), (-l / 2, h, 0.002), (l / 2, h, 0.002), (l / 2, 0, 0.002)], [(0.0, 0.05), (0.0, 0.075), (-0.05, 0.10), (-0.10, 0.075), (-0.12, 0.0)], cadre_, UNI, -1.0, (0, 0, 1), carte=False)


def banc(s, x, z, l, h=0.45, prof=0.32, bois=CHENE):
    """Un banc de ferme, le long de x."""
    s.boite((x, h - 0.025, z), (l, 0.05, prof), bois, style=BOIS)
    for c in (-1, 1):
        s.boite((x + c * (l / 2 - 0.28), (h - 0.05) / 2, z), (0.06, h - 0.05, prof - 0.05), fonce(bois, 0.12), style=BOIS)
    s.boite((x, h * 0.42, z), (l - 0.56, 0.07, 0.035), fonce(bois, 0.12), style=BOIS)
    s.solide((x, h / 2, z), (l, h, prof))


def jambon(s, x, y, z, k=1.0):
    s.tube([(x, y + 0.34 * k, z), (x, y + 0.55 * k, z)], 0.006, 0xD8C8A0, 4)
    s.boule((x, y + 0.10 * k, z), (0.115 * k, 0.17 * k, 0.095 * k), 0xA8563C, 12, 8, PAIN)
    s.tour((x, y + 0.22 * k, z), [(0.062 * k, 0.0), (0.030 * k, 0.09 * k), (0.034 * k, 0.12 * k), (0.0, 0.13 * k)], 0xE8D9BC, 9)


def tresse(s, x, y, z, coul=0xC98A45, nb=7, k=1.0):
    """Une tresse d'oignons ou d'ail."""
    s.tube([(x, y, z), (x, y - 0.075 * nb * k, z)], 0.012 * k, 0xCDB98A, 5)
    for i in range(nb):
        a = 2.4 * i
        s.boule((x + 0.035 * k * math.cos(a), y - (0.05 + 0.072 * i) * k, z + 0.035 * k * math.sin(a)), (0.042 * k, 0.038 * k, 0.042 * k), coul, 8, 5)


def chien_couche(s, x, z, angle, coul=0xB98A5A):
    """Un vieux chien roulé en boule, qui n'a pas l'intention de se lever."""
    with s.ici((x, 0, z), angle):
        s.tour((0, 0, 0), [(0.0, 0.0), (0.44, 0.0), (0.46, 0.06), (0.40, 0.10), (0.34, 0.07), (0.0, 0.07)], 0x8C5A5E, 18, TISSU)
        s.boule((0.02, 0.17, -0.02), (0.29, 0.13, 0.20), coul, 16, 9)
        s.boule((-0.15, 0.18, 0.05), (0.15, 0.13, 0.15), coul, 12, 8)
        s.boule((0.23, 0.17, 0.08), (0.115, 0.095, 0.10), clair(coul, 0.06), 12, 8)
        s.boule((0.31, 0.145, 0.13), (0.062, 0.045, 0.055), clair(coul, 0.35), 9, 6)
        s.boule((0.365, 0.155, 0.155), (0.020, 0.016, 0.020), 0x2A2028, 7, 5)
        for c in (-1, 1):
            s.boule((0.19 + 0.035 * c, 0.20, 0.06 + 0.10 * c), (0.045, 0.075, 0.030), fonce(coul, 0.35), 8, 6, base=rot((0, 0, 1), 0.7))
            s.boite((0.285, 0.192, 0.095 + 0.042 * c), (0.030, 0.006, 0.010), 0x3A2A28, biseau=0.0)
        s.tube([(-0.26, 0.12, 0.05), (-0.30, 0.09, 0.18), (-0.18, 0.08, 0.26), (-0.02, 0.08, 0.25)], [0.034, 0.030, 0.026, 0.014], coul, 7)
        for c in (0, 1):
            s.tube([(0.10, 0.09, 0.12 + 0.05 * c), (0.24, 0.05, 0.20 + 0.06 * c), (0.33, 0.045, 0.19 + 0.06 * c)], [0.045, 0.036, 0.034], clair(coul, 0.12 * c), 7)
    s.colonne_solide(x, 0, z, 0.36, 0.30)


def tonneau(s, x, z, r=0.36, h=0.88, bois=0x8A5A34):
    s.tour((x, 0, z), [(0.0, 0.02), (r * 0.80, 0.0), (r * 0.94, h * 0.22), (r, h * 0.5), (r * 0.94, h * 0.78), (r * 0.80, h), (r * 0.74, h), (r * 0.74, h - 0.03), (0.0, h - 0.03)], bois, 16, BOIS)
    for y, k in ((0.10, 0.88), (0.30, 0.975), (0.70, 0.975), (0.90, 0.88)):
        s.tour((x, h * y, z), [(r * k, -0.022), (r * k + 0.010, -0.02), (r * k + 0.010, 0.02), (r * k, 0.022)], FER, 16, METAL)
    s.colonne_solide(x, 0, z, r, h)


# --- Raymonde, à Mûrs-Érigné : une grande table, et une porte qui ne ferme pas --------------------------------------------

def raymonde(s):
    L, P, h = 11.0, 8.0, 3.15
    contour = [(0, 0), (L, 0), (L, P), (0, P)]
    chaux, bois, sombre = 0xF3E6CC, 0x7A4E30, 0x55341F
    porte_z = 2.1
    baies = [(0, 4.3, 0.95, 2.15, 1.15, 0), (0, 7.9, 0.95, 2.15, 1.15, 0), (3, P - porte_z, 0.0, 2.25, 1.25, 0)]
    coque(s, contour, h, chaux, 0xB4694A, None, UNI, TOMETTES, baies=baies)
    s.fiche.update(milieu=porte_z, soleil=[0.42, -0.62, 0.66], toujours_allume=True)
    plafond_a_solives(s, 0, L, 0, P, h, 2.75, bois=sombre)
    s.soleil((0.46, -0.58, 0.67), 4.2, 0xFFDFA8)
    plinthe(s, contour, 0.14, 0xC9A27C, (3, P - porte_z - 0.72, P - porte_z + 0.72))
    with sur_mur(s, contour, 0):
        for k, m in enumerate((4.3, 7.9)):
            fenetre(s, m, 0.95, 2.15, 1.15, creux=0.34, bois=0x4F7A7A, pierre=0xF6EBD4, petits=(2, 2), ciel=95.0, coul_ciel=0xE2ECF8, decale=100.0 + 0.9 * k)
            for c in (-1, 0, 1):
                pot_fleuri(s, m + 0.34 * c, 0.95, 0.06, "boule", (0xD8453C, 0xF0A0A8, 0xE86A4A)[c + 1], 0.95, graine=k * 5 + c)
            for c in (0, 1):
                x0 = m - 0.78 if c == 0 else m + 0.44
                rideau(s, (x0, 0.09), (x0 + 0.34, 0.09), 0.78, 2.34, 0xF2D9C0, 3, 0.035, TISSU, ourlet=None)
            s.tube([(m - 0.88, 2.37, 0.11), (m + 0.88, 2.37, 0.11)], 0.014, FER, 6, METAL)
    with sur_mur(s, contour, 3):          # la porte grande ouverte, et son battant contre le mur
        m = P - porte_z
        fenetre(s, m, 0.0, 2.25, 1.25, creux=0.36, bois=0x3F6E6A, pierre=0xF0E2C6, petits=(1, 1), appui=False, ciel=150.0, coul_ciel=0xFFF0D8, decale=101.7)
        s.boite((m - 1.32, 1.10, 0.05), (1.18, 2.16, 0.055), 0x3F6E6A, style=BOIS)
        for y in (0.45, 1.10, 1.75):
            s.boite((m - 1.32, y, 0.085), (1.10, 0.12, 0.02), clair(0x3F6E6A, 0.08), style=BOIS)
        s.boite((m, 0.012, 0.10), (1.35, 0.024, 0.55), 0xB9AE9C, style=PIERRE)
        for k in range(4):               # les chapeaux de paille, au-dessus des bottes
            x = m + 1.15 + 0.52 * k
            s.tube([(x, 1.78, 0.0), (x, 1.80, 0.09)], 0.012, sombre, 5, BOIS)
            b = rot((1, 0, 0), 1.25)
            s.tour((x, 1.66, 0.10), [(0.0, 0.10), (0.085, 0.095), (0.10, 0.02), (0.20, 0.0), (0.205, -0.008), (0.0, -0.008)], (0xE3C478, 0xD9B460, 0xEAD092, 0xCDA654)[k], 16, TISSU, base=b)
    for k in range(5):                   # une rangée de bottes, de toutes les tailles
        t = (1.0, 0.92, 1.05, 0.62, 0.80)[k]
        for c in (-1, 1):
            with s.ici((0.26, 0, 3.55 + 0.34 * k + 0.07 * c), 0.1 * (alea(k + c) - 0.5)):
                s.tour((0, 0, 0), [(0.050 * t, 0.0), (0.050 * t, 0.12 * t), (0.058 * t, 0.34 * t), (0.050 * t, 0.34 * t), (0.040 * t, 0.10 * t)], (0x3E5A3A, 0x2E4A6E, 0x5A4632, 0xC8483E, 0x3E5A3A)[k], 9)
                s.boule((0.075 * t, 0.045 * t, 0), (0.105 * t, 0.045 * t, 0.050 * t), (0x3E5A3A, 0x2E4A6E, 0x5A4632, 0xC8483E, 0x3E5A3A)[k], 9, 6)

    # La table du dimanche : douze assiettes, jamais moins.
    tx, tz, tl = 6.55, 4.15, 5.6
    table_bois(s, (tx, 0, tz), (tl, 0.76, 0.98), bois, "tournes", True, 0.06)
    s.solide((tx, 0.38, tz), (tl, 0.76, 0.98))
    s.nappe(lambda a, b: np.array([tx - tl / 2 - 0.02 + (tl + 0.04) * a, 0.766 - max(0.0, abs(a - 0.5) * (tl + 0.04) - tl / 2 + 0.01) * 3.0 - max(0.0, abs(b - 0.5) * 1.14 - 0.48) * 2.6, tz + 0.57 - 1.14 * b]), 34, 14, 0xF4EDE0, DAMIER, carte=True)
    for c in (-1, 1):
        banc(s, tx, tz + c * 0.80, tl - 0.3, bois=clair(bois, 0.08))
    for k in range(6):
        for c in (-1, 1):
            x, z = tx - 2.32 + 0.93 * k, tz + c * 0.30
            assiette(s, x, 0.768, z, 0.125, (0xF6F0E4, 0xE7EEF2, 0xF3E2D2, 0xDDE8DC)[(2 * k + (c > 0)) % 4], POTERIE)
            s.tour((x, 0.772, z), [(0.0, 0.010), (0.060, 0.008), (0.095, 0.014), (0.0, 0.016)], (0xD98A3E, 0xC97A34)[k % 2], 12) if (k, c) != (0, -1) else None
            s.boite((x - 0.17, 0.772, z), (0.014, 0.005, 0.18), ACIER, style=METAL, biseau=0.0)
            s.boite((x + 0.17, 0.772, z), (0.014, 0.005, 0.18), ACIER, style=METAL, biseau=0.0)
            s.tour((x + 0.15, 0.768, z - c * 0.17), [(0.026, 0.0), (0.006, 0.006), (0.005, 0.06), (0.030, 0.085), (0.034, 0.125), (0.029, 0.125), (0.0, 0.085)], 0x8E2A3A if (k + (c > 0)) % 3 else 0xE8C86A, 10, UNI)
    marcel = (tx - 2.32, tz - 0.30)
    miche(s, marcel[0] + 0.02, 0.785, marcel[1], 0.42, 0xA8672E)                 # le quignon de Marcel
    for k, (dx, kk) in enumerate(((-1.4, 1.0), (0.45, 1.15), (2.0, 0.9))):       # les plats, au milieu
        if k == 1:
            s.tour((tx + dx, 0.768, tz), [(0.0, 0.0), (0.17, 0.0), (0.235, 0.10), (0.24, 0.24), (0.225, 0.25), (0.215, 0.20), (0.0, 0.19)], 0xB5503A, 20, POTERIE)
            s.tour((tx + dx, 0.768, tz), [(0.0, 0.205), (0.214, 0.203)], 0xD9913E, 18)
            for a in (0.3, 1.9, 3.6, 5.2):
                s.boule((tx + dx + 0.12 * math.cos(a), 0.975, tz + 0.12 * math.sin(a)), (0.030, 0.014, 0.030), (0xE8702E, 0x6E9A3E)[int(a) % 2], 7, 4)
            for c in (-1, 1):
                s.tube([(tx + dx + c * 0.23, 0.93, tz - 0.05), (tx + dx + c * 0.29, 0.94, tz), (tx + dx + c * 0.23, 0.93, tz + 0.05)], 0.013, 0x8E3B2A, 6)
            s.tube([(tx + dx + 0.10, 0.96, tz), (tx + dx + 0.30, 1.16, tz + 0.08)], 0.010, ACIER, 5, METAL)
        elif k == 0:
            s.boite((tx + dx, 0.780, tz), (0.52, 0.022, 0.24), CHENE, style=BOIS)
            miche(s, tx + dx - 0.10, 0.79, tz, 1.05)
            for i in range(3):
                s.boite((tx + dx + 0.14 + 0.035 * i, 0.83, tz), (0.018, 0.09, 0.13), 0xE9C98C, style=PAIN, base=rot((0, 0, 1), 0.35 + 0.08 * i))
        else:
            s.tour((tx + dx, 0.768, tz), [(0.0, 0.0), (0.15, 0.0), (0.19, 0.03), (0.18, 0.035), (0.0, 0.015)], 0xEFE6D2, 18, POTERIE)
            tarte(s, tx + dx, 0.785, tz, 0xC2413A, 0.15)
    for dx, g in ((-0.55, "vin"), (-0.45, "ronde"), (1.25, "vin"), (1.36, "vin")):
        bouteille(s, tx + dx, 0.768, tz + 0.06 * (1 if g == "vin" else -1), (0x5A2230, 0x3C5A40)[g == "ronde"], 1.0, 0xF0E6CC, 10, g)
    s.tour((tx + 2.55, 0.768, tz - 0.02), [(0.0, 0.0), (0.055, 0.0), (0.075, 0.05), (0.055, 0.15), (0.062, 0.19), (0.050, 0.19), (0.0, 0.05)], 0x6E8FB0, 12, POTERIE)     # une fleur des champs
    bouquet(s, tx + 2.55, 0.94, tz - 0.02, "marguerite", 0xFBF6EA, 0.85, 4)
    for dx in (-1.35, 1.35):
        suspension(s, tx + dx, 1.86, tz, h - 0.25, 0xC8483E, 0.25, 34.0, "email", 0.55)
    # Au bout, le fauteuil du cousin, dos au radiateur.
    with s.ici((9.86, 0, tz), 0.0):
        for a in (-0.22, 0.22):
            for b in (-0.21, 0.21):
                s.boite((a, 0.22, b), (0.05, 0.44, 0.05), bois, style=BOIS)
            s.boite((0.22, 0.80, a * 0.955), (0.05, 0.78, 0.05), bois, style=BOIS)
        s.boite((0, 0.435, 0), (0.50, 0.04, 0.48), bois, style=BOIS)
        s.coussin((0, 0.475, 0), (0.46, 0.07, 0.44), 0xB23A44, n=5.0)
        for y in (0.68, 0.88, 1.08):
            s.boite((0.22, y, 0), (0.03, 0.09, 0.40), clair(bois, 0.08), style=BOIS)
    s.solide((9.98, 0.55, tz), (0.30, 1.1, 0.5))
    with sur_mur(s, contour, 1):         # le radiateur de fonte, un torchon dessus
        m = tz
        for k in range(12):
            s.boite((m - 0.55 + 0.10 * k, 0.44, 0.13), (0.072, 0.62, 0.15), 0xE9E4DA, biseau=0.02)
        for y in (0.17, 0.70):
            s.tube([(m - 0.60, y, 0.13), (m + 0.60, y, 0.13)], 0.028, 0xE9E4DA, 7)
        s.nappe(lambda a, b: np.array([m - 0.42 + 0.34 * a, 0.775 - 0.36 * max(0.0, abs(b - 0.5) * 2 - 0.35), 0.13 + 0.10 * (1 if b > 0.5 else -1) * min(1.0, abs(b - 0.5) * 5)]), 4, 14, 0xE86A5A, DAMIER, carte=False)
        # Le buffet qui accepte tout le monde.
        m = 1.45
        s.boite((m, 0.46, 0.24), (1.9, 0.92, 0.46), bois, style=BOIS)
        s.boite((m, 0.935, 0.25), (2.0, 0.04, 0.52), clair(bois, 0.12), style=BOIS)
        for k in range(3):
            s.cadre((m - 0.90 + 0.62 * k, 0.12, 0.475), (0.56, 0, 0), (0, 0.52, 0), 0.05, clair(bois, 0.14), 0.02, BOIS)
            s.boite((m - 0.62 + 0.62 * k, 0.78, 0.478), (0.52, 0.16, 0.02), clair(bois, 0.06), style=BOIS)
            s.boule((m - 0.62 + 0.62 * k, 0.78, 0.50), 0.020, LAITON, 7, 5, OR)
        s.boite((m, 1.62, 0.10), (1.8, 1.30, 0.03), sombre, style=BOIS)
        for y in (1.32, 1.68, 2.04):
            s.boite((m, y, 0.17), (1.8, 0.03, 0.18), bois, style=BOIS)
        for c in (-1, 1):
            s.boite((m + c * 0.90, 1.62, 0.17), (0.04, 1.36, 0.20), bois, style=BOIS)
        s.boite((m, 2.32, 0.18), (1.96, 0.08, 0.26), clair(bois, 0.10), style=BOIS)
        for i in range(3):
            for k in range(6):
                x, y = m - 0.74 + 0.295 * k, (1.335, 1.695, 2.055)[i]
                q = (i * 6 + k) % 7
                if q in (0, 3):
                    s.tour((x, y + 0.115, 0.125), [(0.0, 0.0), (0.075, 0.0), (0.115, 0.014), (0.0, 0.012)], (0xF2E6D0, 0xC9DCE6)[q == 3], 14, POTERIE, base=rot((1, 0, 0), 1.35))
                elif q == 1:
                    bocal(s, x, y, 0.17, (0xB8463A, 0xD9A23E, 0x7A9A3E)[k % 3], 1.0, (0xD9B878, 0x4F7A7A)[i % 2])
                elif q == 2:
                    s.tour((x, y, 0.17), [(0.0, 0.0), (0.04, 0.0), (0.05, 0.05), (0.042, 0.10), (0.0, 0.10)], (0x5A8FA8, 0xE0B455)[i % 2], 10, POTERIE)
                elif q == 4:                                 # un canard gonflable, reçu en cadeau, posé comme les autres
                    s.boule((x, y + 0.045, 0.17), (0.065, 0.045, 0.050), 0xF2C83A, 10, 6)
                    s.boule((x + 0.045, y + 0.105, 0.17), 0.032, 0xF2C83A, 9, 6)
                    s.boule((x + 0.080, y + 0.100, 0.17), (0.018, 0.008, 0.014), 0xE8702E, 7, 4)
                elif q == 5:
                    s.boite((x, y + 0.055, 0.17), (0.12, 0.11, 0.015), LAITON, style=OR, base=rot((1, 0, 0), -0.15))
                    s.boite((x, y + 0.057, 0.179), (0.095, 0.085, 0.004), (0x9FB4C8, 0xD8B0A0)[k % 2], base=rot((1, 0, 0), -0.15))
                else:
                    livre(s, x, y, 0.17, 0.3, (0x7E2B33, 0x35567C)[k % 2], (0.11, 0.03, 0.15))
        s.solide((m, 0.47, 0.25), (2.0, 0.94, 0.50))
    with sur_mur(s, contour, 0):         # un canevas, entre les deux fenêtres
        s.dessin("canevas", (5.75, 1.32, 0.022), (0.70, 0, 0), (0, 0.50, 0))
        s.cadre((5.75, 1.32, 0.004), (0.70, 0, 0), (0, 0.50, 0), 0.05, 0x7A4E30, 0.035, BOIS)
    # La cheminée, et le chien qui parie.
    with s.ici((4.9, 0, P), math.pi):
        for c in (-1, 1):
            s.boite((c * 0.88, 0.62, 0.30), (0.26, 1.24, 0.60), 0xE4D3B2, style=PIERRE)
        s.boite((0, 0.62, 0.03), (1.52, 1.24, 0.06), 0x33282A, style=BRIQUE)
        s.boite((0, 0.03, 0.42), (2.3, 0.06, 0.95), 0xB9AE9C, style=DALLES)
        s.boite((0, 1.36, 0.34), (2.25, 0.20, 0.72), sombre, style=BOIS)
        s.nappe(lambda a, b: np.array([(-0.98 + 0.30 * b) + a * (1.96 - 0.60 * b), 1.46 + (h - 1.46) * b, 0.60 - 0.28 * b]), 3, 3, 0xF3E6CC, UNI, carte=True)
        for c in (-1, 1):
            s.nappe(lambda a, b, c=c: np.array([c * (0.98 - 0.30 * b), 1.46 + (h - 1.46) * b, (0.60 - 0.28 * b) * a]), 2, 3, 0xEADBBE, UNI, carte=True, envers=c < 0)
        feu(s, 0, 0.34, 1.0, 0.72)
        s.tube([(0.0, 1.20, 0.30), (0.0, 0.86, 0.30)], 0.008, FER, 5, METAL)
        s.tour((0.0, 0.62, 0.30), [(0.0, 0.0), (0.11, 0.02), (0.155, 0.10), (0.145, 0.20), (0.155, 0.215), (0.130, 0.215), (0.0, 0.19)], 0x26262E, 14, METAL)      # Bertha
        s.tube([(0.15 * math.cos(a), 0.83 + 0.10 * math.sin(a), 0.30) for a in np.linspace(0, math.pi, 9)], 0.007, FER, 5, METAL)
        for k, x in enumerate((-0.92, -0.55, 0.30, 0.68, 0.98)):
            if k in (0, 4):
                bougeoir(s, x, 1.46, 0.50, 0.08, 0.15, 1.8)
            elif k == 1:
                s.boite((x, 1.60, 0.48), (0.20, 0.27, 0.02), LAITON, style=OR, base=rot((1, 0, 0), -0.12))
                s.boite((x, 1.602, 0.492), (0.16, 0.22, 0.006), 0xCBB490, base=rot((1, 0, 0), -0.12))
                s.boule((x, 1.63, 0.497), (0.036, 0.044, 0.005), 0xE9BE96, 9, 6)            # Marcel, en casquette
                s.boule((x, 1.665, 0.499), (0.044, 0.018, 0.006), 0x4A5A6E, 9, 4)
                s.boule((x, 1.555, 0.496), (0.062, 0.045, 0.005), 0x5A6E4A, 9, 5)
            else:
                bouteille(s, x, 1.46, 0.46, (0x3C5A40, 0x6E4A22)[k % 2], 0.9)
    s.solide((4.9, 0.7, P - 0.32), (2.1, 1.4, 0.66))
    s.lampe((4.9, 0.55, P - 0.75), 85.0, 0xFF9440, 0.22, perso=0.9, portee=6.0)
    chien_couche(s, 6.75, 6.75, 0.6)
    # Le lit clos : la seule porte de la maison qui ferme.
    lx, lz = L - 0.72, 6.72
    b2 = 0x8A5230
    s.boite((lx, 0.24, lz), (1.36, 0.48, 2.30), b2, style=BOIS)
    s.boite((L - 0.05, 1.12, lz), (0.06, 2.24, 2.30), sombre, style=BOIS)
    for c in (-1, 1):
        s.boite((lx, 1.12, lz + c * 1.15), (1.36, 2.24, 0.06), b2, style=BOIS)
        s.boite((L - 1.41, 1.36, lz + c * 0.86), (0.05, 1.76, 0.56), clair(b2, 0.08), style=BOIS)
        for y in (0.68, 1.42):
            s.tour((L - 1.437, y + 0.30, lz + c * 0.86), [(0.17, 0.0), (0.20, 0.014), (0.0, 0.018)] if y > 1 else [(0.12, 0.0), (0.15, 0.014), (0.0, 0.018)], clair(b2, 0.22), 14, BOIS, base=rot((0, 0, 1), math.pi / 2))
    s.boite((lx, 2.26, lz), (1.46, 0.08, 2.44), clair(b2, 0.06), style=BOIS)
    s.coussin((lx, 0.62, lz), (1.24, 0.30, 2.14), 0xF6EEDC, 0.0, TISSU, 7.0, 14, 6)
    s.coussin((lx - 0.02, 0.76, lz + 0.28), (1.24, 0.26, 1.50), 0xD8574A, 0.0, TISSU, 4.5, 16, 7)
    s.coussin((lx + 0.02, 0.84, lz - 0.80), (0.78, 0.20, 0.44), 0xFBF6EA, 0.0, TISSU, 3.4)
    s.boite((L - 1.62, 0.13, lz), (0.34, 0.26, 0.90), b2, style=BOIS)
    s.solide((lx, 1.12, lz), (1.40, 2.24, 2.36))
    # Une comtoise, des jambons, des tonneaux, et la trappe de Didier.
    with sur_mur(s, contour, 2):
        m = L - 2.95
        s.boite((m, 0.95, 0.15), (0.40, 1.90, 0.28), 0x9A5A34, style=BOIS, biseau=0.02)
        s.boite((m, 2.10, 0.16), (0.50, 0.46, 0.32), 0x9A5A34, style=BOIS, biseau=0.03)
        with s.ici((m, 2.10, 0.325)):
            horloge(s, 0.17, LAITON)
        s.boite((m, 1.02, 0.295), (0.18, 0.70, 0.01), 0x2A2028)
        s.tour((m, 0.86, 0.30), [(0.055, 0.0), (0.0, 0.010)], LAITON, 12, OR, base=rot((1, 0, 0), math.pi / 2))
    s.solide((2.95, 1.15, P - 0.17), (0.5, 2.3, 0.34))
    for x, z in ((0.55, 7.42), (1.35, 7.50), (0.62, 6.60)):
        tonneau(s, x, z)
    s.tube([(0.62, 0.30, 6.24), (0.62, 0.30, 6.16)], 0.018, LAITON, 6, OR)
    for k, (x, z) in enumerate(((2.75, 5.8), (5.5, 1.55), (8.25, 6.2))):
        jambon(s, x - 0.25, h - 0.86, z)
        tresse(s, x + 0.12, h - 0.42, z, (0xC98A45, 0xEDE4D2, 0xB8473A)[k])
    trx, trz = 3.1, 6.25
    s.boite((trx, 0.012, trz), (1.0, 0.024, 0.95), 0x8A6040, style=BOIS)
    for c in (-1, 0, 1):
        s.boite((trx + 0.32 * c, 0.030, trz), (0.29, 0.016, 0.90), clair(0x8A6040, 0.04 * (c + 1)), style=BOIS)
    s.tube([(trx - 0.07, 0.045, trz + 0.36), (trx, 0.075, trz + 0.36), (trx + 0.07, 0.045, trz + 0.36)], 0.011, FER, 6, METAL)
    tapis(s, 9.1, 6.5, 0.9, 1.6, 0x3F6E6A, 0xE3C478)
    cote = tz - 0.80
    s.fiche["postes"] = {
        "raymonde": place(3.42, tz, 9.8, tz, 0), "roi": place(9.80, tz, 6.5, tz), "hector": place(8.40, tz + 0.80, 8.4, tz), "domitille": place(7.45, tz + 0.80, 7.45, tz),
        "jeanloup": place(8.40, cote, 8.4, tz), "balthazar": place(7.45, cote, 7.45, tz)}
    s.fiche["gestes"] = {"manger": [9.80, 0.8, tz], "dormir": [L - 1.75, 0.6, lz], "coffre": [L - 1.0, 0.6, 1.45], "service": [trx, 0.1, trz]}
    s.fiche["ami"] = [4.7, 0.0, 6.35, vers(4.7, 6.35, 3.0, 2.1), 0]


# --- Hector, aux Ponts-de-Cé : une cabine, un hamac, une barre, et une poutre qui s'appelle Nathalie ----------------------

def hublot(s, m, y, r, ciel=24.0, creux=0.13):
    """Un hublot de cuivre, dans le repère d'un mur : la Loire derrière."""
    fenetre(s, m, y - r, y + r, 2 * r, 3, creux, LAITON, fonce(LAITON, 0.35), (1, 1), False, ciel, 0xDDEBF6, decale=200.0 + 0.31 * m)
    s.tube([(m + (r + 0.022) * math.cos(a), y + (r + 0.022) * math.sin(a), 0.014) for a in np.linspace(0, math.tau, 25)[:-1]], 0.034, LAITON, 7, OR, True)
    for k in range(8):
        a = math.tau * (k + 0.5) / 8
        s.boule((m + (r + 0.024) * math.cos(a), y + (r + 0.024) * math.sin(a), 0.046), 0.011, fonce(LAITON, 0.25), 6, 4, OR)


def lanterne(s, x, y, z, plafond, force=20.0, perso=0.45):
    """Une lanterne de marine, pendue à son crochet."""
    s.tube([(x, plafond, z), (x, y + 0.27, z)], 0.006, FER, 4, METAL)
    s.tour((x, y, z), [(0.0, 0.0), (0.085, 0.0), (0.092, 0.02), (0.070, 0.035)], LAITON, 12, OR)
    s.tour((x, y, z), [(0.062, 0.035), (0.072, 0.09), (0.058, 0.16)], 0xFFE9B8, 12, LUMIERE, vitre=True)
    s.tour((x, y, z), [(0.078, 0.155), (0.088, 0.17), (0.050, 0.215), (0.022, 0.235), (0.020, 0.26), (0.0, 0.265)], LAITON, 12, OR)
    for k in range(6):
        a = math.tau * k / 6
        s.tube([(x + r_ * math.cos(a), y + h_, z + r_ * math.sin(a)) for r_, h_ in ((0.080, 0.02), (0.092, 0.09), (0.080, 0.165))], 0.004, LAITON, 4, OR)
    s.lampe((x, y + 0.09, z), force, 0xFFC27A, 0.07, perso=perso, portee=6.0)


def cordage(s, x, z, r=0.24, tours=4, coul=0xCDB078, y=0.0):
    """Une glène de cordage lovée."""
    s.tube([(x + (r - 0.012 * (k // 14) * (k % 2)) * math.cos(math.tau * k / 14), y + 0.03 + 0.045 * k / 14, z + r * math.sin(math.tau * k / 14)) for k in range(14 * tours + 1)], 0.024, coul, 6, TISSU)


def hector(s):
    contour = [(0, 0), (6.6, 0), (9.6, 1.4), (9.6, 3.0), (6.6, 4.4), (0, 4.4)]
    h, porte_z = 2.42, 2.2
    blanc, marine, bois = 0xEFE6D0, 0x2E4A6E, 0x8A5A34
    pan = math.hypot(3.0, 1.4)
    trous = [(0, 2.35, 1.46, 0.23), (0, 5.85, 1.46, 0.23), (1, pan / 2, 1.48, 0.23), (3, pan / 2, 1.48, 0.23), (4, 0.95, 1.46, 0.23), (4, 2.55, 1.46, 0.23), (4, 5.25, 1.62, 0.20)]
    baies = [(m, c, y - r, y + r, 2 * r, 3) for m, c, y, r in trous] + [(2, 0.8, 1.12, 1.80, 1.24, 0)]
    coque(s, contour, h, blanc, 0x9C6B42, 0xE3D8BE, PARQUET, PARQUET, PARQUET, baies, tourne=True)
    s.fiche.update(milieu=porte_z, soleil=[-0.62, -0.66, 0.42], toujours_allume=True)
    s.soleil((-0.70, -0.55, 0.32), 3.4, 0xFFE2AE)
    for m, c, y, r in trous:
        with sur_mur(s, contour, m):
            hublot(s, c, y, r)
    with sur_mur(s, contour, 2):                 # la grande vitre de la timonerie
        fenetre(s, 0.8, 1.12, 1.80, 1.24, 0, 0.16, bois, 0xD9C8A4, (3, 1), True, 60.0, 0xDDEBF6, decale=200.0)
        s.boite((0.8, 0.98, 0.16), (1.5, 0.05, 0.34), bois, style=BOIS)
    for m, l in ((0, 6.6), (1, pan), (2, 1.6), (3, pan), (4, 6.6)):
        with sur_mur(s, contour, m):
            lambris(s, 0.0, l, 0.86, marine, 0.66)
    with sur_mur(s, contour, 5):
        lambris(s, 0.0, 4.4 - porte_z - 0.52, 0.86, marine, 0.6)
        lambris(s, 4.4 - porte_z + 0.52, 4.4, 0.86, marine, 0.6)
    # Les barrots, et Nathalie, qui salue tout le monde.
    for k, x in enumerate((0.95, 3.15, 4.3, 5.45, 6.6)):
        s.boite((x, h - 0.07, 2.2), (0.09, 0.14, 4.4), bois, style=BOIS, sans="YzZ", fil=2)
        for z in (0.035, 4.365):
            s.boite((x, (h + 0.86) / 2, z), (0.075, h - 0.86, 0.07), clair(bois, 0.06), style=BOIS)
    s.boite((8.1, h - 0.07, 2.2), (0.09, 0.14, 3.0), bois, style=BOIS, sans="YzZ", fil=2)
    s.boite((2.05, 2.06, 2.2), (0.24, 0.22, 4.38), 0x6A4026, style=BOIS, sans="zZ", biseau=0.03, fil=2)
    for z in (0.25, 4.15):
        s.boite((2.05, 2.26, z), (0.14, 0.34, 0.12), 0x6A4026, style=BOIS)
    s.boite((1.925, 2.06, 2.2), (0.012, 0.11, 0.62), LAITON, style=OR)
    s.dessin("nathalie", (1.917, 2.008, 1.905), (0, 0, 0.59), (0, 0.104, 0))
    s.coussin((2.05, 1.945, 2.2), (0.27, 0.07, 0.74), 0xD8574A, 0.0, RAYURES, 6.0, 14, 6)      # le petit coussin, pour les crânes
    # La porte et son œil rond, la bouée, les cirés.
    porte_maison(s, porte_z, marine, 2.0, 0.86, clair(bois, 0.2))
    with sur_mur(s, contour, 5):
        m = 4.4 - porte_z
        s.tour((m, 1.50, 0.064), [(0.17, 0.0), (0.17, 0.018), (0.125, 0.018)], LAITON, 18, OR, base=rot((1, 0, 0), math.pi / 2))
        s.poly([(0.128 * math.cos(a), 0.128 * math.sin(a)) for a in np.linspace(0, math.tau, 19)[:-1]], (m, 1.50, 0.070), (1, 0, 0), (0, 1, 0), 0xFFFFFF, VITRE, carte=False, ombre=False)
        s.lots[-1]["uv"] = s.lots[-1]["uv"] / [2.2, 0.26] + [200.4, 0.5]
        b = rot((1, 0, 0), math.pi / 2)
        for k in range(8):                       # la bouée, rouge et blanche
            s.tube([(0.92 + 0.25 * math.cos(a), 1.48 + 0.25 * math.sin(a), 0.085) for a in np.linspace(math.tau * k / 8, math.tau * (k + 1) / 8, 5)], 0.065, (0xD8473C, 0xF6EFE0)[k % 2], 8, bouts=False)
        s.dessin("belle", (0.92 - 0.17, 1.40, 0.05), (0.34, 0, 0), (0, 0.17, 0))
        for k in range(3):                       # trois cirés jaunes
            x = 3.18 + 0.36 * k
            s.tube([(x, 1.86, 0.0), (x, 1.88, 0.07)], 0.012, LAITON, 5, OR)
            s.extruder([(-0.06, 0.0), (0.06, 0.0), (0.17, -0.10), (0.20, -0.62), (0.21, -0.95), (-0.21, -0.95), (-0.20, -0.62), (-0.17, -0.10)], (x, 1.80, 0.05), (1, 0, 0), (0, 1, 0), 0.09, (0xE9BE3C, 0xE0A92E, 0xEFCB5A)[k], TISSU, carte=False)
            s.coussin((x, 1.80, 0.10), (0.22, 0.16, 0.12), (0xD9A92E, 0xCF9826, 0xE2BC46)[k], 0.0, TISSU, 3.0, 9, 6)
    # La carte : elle s'arrête à Chalonnes. Dessous, la table du capitaine et le journal de bord.
    s.boite((4.12, 0.74, 0.36), (2.1, 0.05, 0.68), clair(bois, 0.05), style=BOIS)
    for x in (3.16, 5.08):
        s.boite((x, 0.36, 0.36), (0.07, 0.72, 0.60), bois, style=BOIS)
    for k in range(3):
        s.boite((3.52 + 0.60 * k, 0.61, 0.66), (0.55, 0.16, 0.05), bois, style=BOIS)
        s.boule((3.52 + 0.60 * k, 0.61, 0.70), 0.018, LAITON, 7, 5, OR)
    s.solide((4.12, 0.38, 0.36), (2.1, 0.76, 0.70))
    with sur_mur(s, contour, 0):
        s.rect((3.20, 1.0, 0.016), (1.86, 0, 0), (0, 1.02, 0), 0xE9D5A6, UNI, carte=False)
        s.dessin("carte", (3.20, 1.0, 0.022), (1.86, 0, 0), (0, 1.02, 0))
        for x in (3.17, 5.09):
            s.tube([(x, 0.98, 0.03), (x, 2.04, 0.03)], 0.020, bois, 7, BOIS)
    with s.ici((3.72, 0.765, 0.36), 0.12):       # le journal, ouvert
        for c in (-1, 1):
            s.nappe(lambda a, b, c=c: np.array([c * 0.21 * a, 0.022 + 0.018 * math.sin(math.pi * min(1.0, a * 1.2)), 0.15 - 0.30 * b if c > 0 else -0.15 + 0.30 * b]), 6, 2, 0xF6EEDA, UNI, carte=False)
        s.boite((0, 0.008, 0), (0.45, 0.014, 0.32), 0x7E2B33, style=TISSU)
        s.dessin("journal", (-0.205, 0.044, 0.145), (0.41, 0, 0), (0, 0, -0.29))
    s.tour((4.42, 0.765, 0.28), [(0.0, 0.0), (0.045, 0.0), (0.047, 0.10), (0.040, 0.10), (0.0, 0.02)], 0x5A8FA8, 10, POTERIE)
    for k in range(5):
        s.tube([(4.42, 0.79, 0.28), (4.42 + 0.03 * math.cos(k * 1.3), 0.97 + 0.02 * (k % 2), 0.28 + 0.03 * math.sin(k * 1.3))], 0.005, (0xE9BE3C, 0xC8483E, 0x3F6A54)[k % 3], 5)
    s.tour((4.78, 0.765, 0.36), [(0.0, 0.0), (0.10, 0.0), (0.105, 0.03), (0.088, 0.05), (0.0, 0.046)], LAITON, 16, OR)     # le compas, dont le nord est au sud
    s.boite((4.78, 0.814, 0.36), (0.012, 0.004, 0.14), 0xC8483E, angle=2.6, biseau=0.0)
    for k in range(4):                           # les autres cartes, roulées, jamais ouvertes
        s.tube([(3.3, 0.16 + 0.09 * (k % 2), 0.26 + 0.12 * k), (4.95, 0.16 + 0.09 * (k % 2), 0.26 + 0.12 * k)], 0.040, 0xE6D8B4, 9)
    # Le coin du capitaine : banquette, table à rebords, saucisson.
    tx, tz = 4.35, 3.10
    s.boite((4.40, 0.21, 4.06), (3.3, 0.42, 0.62), marine, style=BOIS)
    s.coussin((4.40, 0.435, 4.04), (3.26, 0.14, 0.60), 0xB23A44, 0.0, VELOURS, 9.0, 30, 6)
    s.coussin((4.40, 0.80, 4.33), (3.26, 0.42, 0.12), 0xB23A44, 0.0, VELOURS, 7.0, 30, 6)
    s.solide((4.40, 0.24, 4.08), (3.3, 0.48, 0.62))
    s.boite((tx, 0.735, tz), (2.0, 0.045, 0.78), clair(bois, 0.12), style=BOIS)
    for c in (-1, 1):
        s.boite((tx, 0.768, tz + c * 0.385), (2.0, 0.035, 0.022), bois, style=BOIS)
        s.boite((tx + c * 0.99, 0.768, tz), (0.022, 0.035, 0.78), bois, style=BOIS)
        s.boite((tx + c * 0.62, 0.36, tz), (0.08, 0.72, 0.44), bois, style=BOIS)
    s.solide((tx, 0.38, tz), (2.0, 0.76, 0.76))
    s.boite((tx - 0.35, 0.772, tz + 0.02), (0.44, 0.022, 0.22), CHENE, style=BOIS)
    s.tube([(tx - 0.52, 0.806, tz + 0.02), (tx - 0.36, 0.812, tz), (tx - 0.20, 0.806, tz + 0.03)], [0.026, 0.030, 0.022], 0x9A4A44, 8, PAIN)
    for k in range(3):
        s.tour((tx - 0.45 + 0.05 * k, 0.785, tz + 0.085), [(0.0, 0.0), (0.028, 0.0), (0.028, 0.006), (0.0, 0.006)], 0xC0605A, 9)
    miche(s, tx + 0.10, 0.765, tz + 0.10, 0.62)
    for dx, dz, g, c in ((0.42, 0.06, "vin", 0x3C5A40), (0.55, -0.08, "ronde", 0x6E4A22)):
        bouteille(s, tx + dx, 0.758, tz + dz, c, 0.95, genre=g)
    for dx, dz in ((-0.72, 0.24), (0.30, 0.26), (-0.22, -0.26), (0.72, -0.02)):
        s.tour((tx + dx, 0.758, tz + dz), [(0.0, 0.0), (0.030, 0.0), (0.036, 0.085), (0.031, 0.085), (0.0, 0.012)], 0xB9D4D8, 9)
        s.tour((tx + dx, 0.758, tz + dz), [(0.0, 0.045), (0.0335, 0.045)], 0x8E2A3A, 9)
    s.boite((tx + 0.80, 0.774, tz + 0.22), (0.16, 0.030, 0.11), ACIER, style=METAL)                      # les sardines, qui jugent
    for k in range(4):
        s.boule((tx + 0.745 + 0.036 * k, 0.794, tz + 0.22), (0.014, 0.010, 0.046), 0x9FB4C0, 7, 4, METAL)
    lanterne(s, tx, 1.72, tz, h - 0.02, 24.0, 0.55)
    for k in range(2):                           # deux tabourets faits de caisses
        x = (tx - 0.20, tx + 0.72)[k]
        s.boite((x, 0.215, 2.38), (0.40, 0.43, 0.30), PIN, style=BOIS)
        s.coussin((x, 0.44, 2.38), (0.38, 0.06, 0.29), (0x3F6E6A, 0xE0B455)[k], 0.0, TISSU, 5.0)
    # Le hamac, le poêle, la marmite.
    for envers in (False, True):
        s.nappe(lambda a, b: np.array([0.42 + 2.35 * a, 1.50 - 0.62 * math.sin(math.pi * a) ** 0.8 + 0.40 * (2 * b - 1) ** 2 * math.sin(math.pi * a) ** 0.6, 3.92 + (0.86 * (b - 0.5)) * (0.10 + 0.90 * math.sin(math.pi * a) ** 0.5)]), 22, 9, 0xE8DCC0, RAYURES, carte=False, envers=envers)
    for x0, x1 in ((0.42, 0.04), (2.77, 3.12)):
        s.tube([(x0, 1.52, 3.92), (x1, 1.72, 3.98)], 0.014, 0xCDB078, 5, TISSU)
    s.coussin((0.98, 1.10, 3.92), (0.34, 0.13, 0.42), 0xF6EEDC, 0.0, TISSU, 3.2, base=rot((0, 0, 1), -0.35))
    s.nappe(lambda a, b: np.array([1.30 + 1.10 * a, 0.945 + 0.16 * (2 * a - 0.75) ** 2 * (1 if a > 0.375 else 0.4) + 0.33 * (2 * b - 1) ** 2, 3.92 + 0.72 * (b - 0.5)]), 12, 9, 0x3F6A8E, DAMIER, carte=False, envers=True)
    px, pz = 1.28, 0.44
    s.tour((px, 0, pz), [(0.0, 0.10), (0.20, 0.10), (0.235, 0.16), (0.235, 0.62), (0.20, 0.70), (0.25, 0.715), (0.25, 0.74), (0.0, 0.74)], 0x2C2E36, 16, METAL)
    for k in range(3):
        a = math.tau * k / 3 + 0.5
        s.tube([(px + 0.15 * math.cos(a), 0.12, pz + 0.15 * math.sin(a)), (px + 0.21 * math.cos(a), 0.0, pz + 0.21 * math.sin(a))], [0.022, 0.016], 0x2C2E36, 6, METAL)
    s.boite((px, 0.40, pz + 0.232), (0.22, 0.20, 0.03), 0x3A3C46, style=METAL)
    for k in range(3):
        s.boite((px - 0.06 + 0.06 * k, 0.40, pz + 0.249), (0.026, 0.11, 0.006), 0xF6913C, style=LUMIERE, biseau=0.0)
    s.tube([(px, 0.74, pz - 0.10), (px, h, pz - 0.10)], 0.055, 0x2C2E36, 10, METAL)
    s.tour((px + 0.04, 0.742, pz + 0.05), [(0.0, 0.0), (0.11, 0.0), (0.125, 0.03), (0.12, 0.14), (0.11, 0.14), (0.0, 0.11)], 0xC8483E, 14, POTERIE)
    s.lampe((px, 0.42, pz + 0.42), 14.0, 0xFF8E3A, 0.12, perso=0.35, portee=3.0)
    s.solide((px, 0.4, pz), (0.56, 0.8, 0.56))
    s.boite((px + 0.62, 0.20, 0.30), (0.42, 0.40, 0.40), PIN, style=BOIS)                                 # la caisse à bois
    for k in range(5):
        s.tube([(px + 0.48 + 0.07 * k, 0.43 + 0.03 * (k % 2), 0.14), (px + 0.48 + 0.07 * k, 0.45, 0.46)], 0.035, 0x8A6040, 7, BOIS)
    with sur_mur(s, contour, 0):                 # l'étagère aux conserves, et la bouteille où est le bateau
        for y in (1.30, 1.70):
            s.boite((0.86, y, 0.10), (1.0, 0.03, 0.20), bois, style=BOIS)
            s.tube([(0.36, y + 0.07, 0.19), (1.36, y + 0.07, 0.19)], 0.007, LAITON, 5, OR)
        for k in range(8):
            conserve(s, 0.44 + 0.115 * k, 1.315, 0.10, (0xC8483E, 0x35567C, 0xE0B455, 0x3F6A54)[k % 4], 0.95 if k % 3 else 0.7)
        for k in range(3):
            bouteille(s, 0.48 + 0.13 * k, 1.715, 0.10, (0x3C5A40, 0x6E4A22, 0x8FB0B8)[k], 0.72)
        s.tube([(0.92, 1.775, 0.10), (1.18, 1.775, 0.10), (1.24, 1.775, 0.10), (1.32, 1.775, 0.10)], [0.060, 0.060, 0.022, 0.020], 0xC4DDD8, 12)
        s.boite((1.03, 1.77, 0.163), (0.13, 0.025, 0.006), 0x6A4026, biseau=0.0)
        s.poly([(0, 0), (0.05, 0.012), (0.0, 0.055)], (1.03, 1.785, 0.167), (1, 0, 0), (0, 1, 0), 0xF6EFE0, carte=False)
    # La barre : le fût reste, la roue tourne (hector_barre). Le baromètre, l'ancre, le seau et son ruban.
    s.boite((8.36, 0.52, 2.2), (0.26, 1.04, 0.30), bois, style=BOIS, biseau=0.03)
    s.tour((8.36, 1.04, 2.2), [(0.15, 0.0), (0.16, 0.03), (0.12, 0.07), (0.125, 0.10), (0.0, 0.13)], LAITON, 16, OR)
    s.solide((8.36, 0.55, 2.2), (0.34, 1.1, 0.40))
    s.fiche["barre"] = [8.13, 1.00, 2.2]
    lanterne(s, 7.35, 1.90, 3.05, h - 0.02, 18.0, 0.5)
    with sur_mur(s, contour, 1):
        with s.ici((0.70, 1.52, 0.0)):
            horloge(s, 0.13, LAITON)
        s.dessin("oie", (2.42, 1.22, 0.02), (0.44, 0, 0), (0, 0.55, 0))
        s.cadre((2.42, 1.22, 0.004), (0.44, 0, 0), (0, 0.55, 0), 0.035, LAITON, 0.025, OR)
    with sur_mur(s, contour, 3):
        s.dessin("depart", (0.36, 1.20, 0.02), (0.50, 0, 0), (0, 0.64, 0))
        for x in (0.40, 0.82):
            s.boule((x, 1.80, 0.022), 0.012, 0xC8483E, 7, 5)
    with s.ici((6.55, 0, 0.55), 0.35):           # l'ancre, qui sert de portemanteau
        s.tube([(0, 0.10, 0), (0, 1.12, 0.10)], 0.028, 0x3A4456, 7, METAL)
        s.tube([(0.30 * math.cos(a), 0.36 + 0.30 * math.sin(a), 0.0) for a in np.linspace(math.pi * 1.06, math.pi * 1.94, 11)], [0.016] + [0.028] * 9 + [0.016], 0x3A4456, 7, METAL)
        for c in (-1, 1):
            s.tour((c * 0.30, 0.29, 0), [(0.0, 0.0), (0.055, 0.03), (0.0, 0.13)], 0x3A4456, 6, METAL, base=rot((0, 0, 1), -0.45 * c))
        s.tube([(-0.20, 0.98, 0.09), (0.20, 0.98, 0.09)], 0.022, 0x6A4026, 7, BOIS)
        s.tube([(0.05 * math.cos(a), 1.17 + 0.05 * math.sin(a), 0.10) for a in np.linspace(0, math.tau, 13)[:-1]], 0.012, 0x3A4456, 5, METAL, True)
        s.tour((0.17, 0.99, 0.09), [(0.085, 0.0), (0.085, 0.022), (0.075, 0.06), (0.0, 0.075)], 0x2E3A5E, 12, TISSU)
    cordage(s, 7.35, 1.02, 0.21, 4)
    with s.ici((7.02, 0, 3.72), 0.4):
        s.tour((0, 0, 0), [(0.0, 0.01), (0.115, 0.0), (0.155, 0.27), (0.145, 0.27), (0.11, 0.03), (0.0, 0.03)], ACIER, 14, METAL)
        s.tube([(0.150 * math.cos(a), 0.27 + 0.17 * math.sin(a), 0) for a in np.linspace(0, math.pi, 9)], 0.006, FER, 5, METAL)
        s.tour((0, 0.17, 0), [(0.143, -0.018), (0.148, 0.018)], 0xE86A8A, 14, TISSU)
        for c in (-1, 1):
            s.boule((0.045 * c, 0.175, 0.150), (0.048, 0.030, 0.016), 0xE86A8A, 8, 5, TISSU, base=rot((0, 0, 1), 0.35 * c))
    with s.ici((8.95, 0, 1.72), -0.3):           # un casier à anguilles, vide depuis deux mille quatre
        for k in range(6):
            s.tube([(0.13 * math.cos(a), 0.14 + 0.13 * math.sin(a), -0.22 + 0.09 * k) for a in np.linspace(0, math.tau, 13)[:-1]], 0.007, 0xB08A50, 4, BOIS, True)
        for k in range(8):
            a = math.tau * k / 8
            s.tube([(0.13 * math.cos(a), 0.14 + 0.13 * math.sin(a), -0.22), (0.13 * math.cos(a), 0.14 + 0.13 * math.sin(a), 0.23)], 0.005, 0xB08A50, 4, BOIS)
    tapis(s, 6.35, 2.2, 1.5, 0.95, 0x8C3036, 0xE3C98E)
    s.fiche["postes"] = {
        "hector": place(5.72, 2.72, 4.15, 2.42, 0), "roi": place(4.15, 2.50, 4.15, 3.6), "raymonde": place(3.62, 3.98, 3.62, 2.4), "emile": place(4.85, 3.98, 4.85, 2.4),
        "jeanloup": place(2.95, 3.02, 4.2, 2.8, 0), "roi@barre": place(7.42, 2.2, 9.6, 2.2, 0), "hector@barre": place(7.25, 3.0, 9.0, 2.2, 0), "raymonde@barre": place(6.35, 1.35, 8.0, 2.2, 0),
        "hector@seul": place(7.42, 2.2, 9.6, 2.2, 0), "roi@seul": place(6.55, 2.75, 8.6, 2.1, 0), "raymonde@seul": place(5.75, 1.45, 8.0, 2.2, 0)}
    s.fiche["gestes"] = {"manger": [4.15, 0.8, 2.75], "dormir": [1.6, 1.0, 3.6], "coffre": [px + 0.62, 0.45, 0.45], "service": [7.95, 1.0, 2.2]}
    s.fiche["ami"] = [6.6, 0.0, 2.75, vers(6.6, 2.75, 3.0, 2.2), 0]


def hector_barre(s):
    """La roue : son axe est sur l'origine, elle tourne autour de x."""
    bois = 0x8A5A34
    for r, c in ((0.36, bois), (0.325, LAITON)):
        s.tube([(0.0, r * math.cos(a), r * math.sin(a)) for a in np.linspace(0, math.tau, 33)[:-1]], 0.026 if r > 0.35 else 0.010, c, 7, BOIS if r > 0.35 else OR, True)
    for k in range(8):
        a = math.tau * k / 8
        d = np.array([0.0, math.cos(a), math.sin(a)])
        s.tube([d * 0.05, d * 0.16, d * 0.33, d * 0.38, d * 0.45, d * 0.515], [0.014, 0.018, 0.013, 0.013, 0.021, 0.012], clair(bois, 0.10) if k else 0xC8483E, 7, BOIS)
    s.tour((0, 0, 0), [(0.0, -0.05), (0.055, -0.045), (0.075, 0.0), (0.055, 0.045), (0.0, 0.05)], LAITON, 14, OR, base=rot((0, 0, 1), math.pi / 2))
    s.lampe((-0.8, 0.9, 0.5), 10.0, 0xFFD9A0, 0.2)
    s.ciel((1.2, 0.4, 0.0), (-1, 0, 0), 1.2, 0.8, 30.0)


# --- Lucien, sous les toits : quarante pigeons, quarante noms de rues -----------------------------------------------------

CASIERS = (10, 4, 0.34, 0.30, 0.66)          # colonnes, rangs, largeur, hauteur, hauteur du premier


def velo(s, x, z, angle, coul=0xE9BE3C):
    """Un vélo de facteur, contre le mur ; il roule vers +x quand angle = 0."""
    with s.ici((x, 0, z), angle):
        for c in (-0.53, 0.53):
            s.tube([(c + 0.33 * math.cos(a), 0.345 + 0.33 * math.sin(a), 0) for a in np.linspace(0, math.tau, 25)[:-1]], 0.018, 0x26262C, 6, UNI, True)
            s.tube([(c + 0.305 * math.cos(a), 0.345 + 0.305 * math.sin(a), 0) for a in np.linspace(0, math.tau, 25)[:-1]], 0.008, ACIER, 5, METAL, True)
            for k in range(8):
                a = math.tau * k / 8
                s.tube([(c, 0.345, 0), (c + 0.30 * math.cos(a), 0.345 + 0.30 * math.sin(a), 0)], 0.003, ACIER, 3, METAL, bouts=False)
        for a, b in (((-0.53, 0.345), (-0.08, 0.30)), ((-0.53, 0.345), (-0.19, 0.78)), ((-0.08, 0.30), (-0.20, 0.86)), ((-0.08, 0.30), (0.34, 0.74)), ((-0.18, 0.76), (0.32, 0.84)), ((0.53, 0.345), (0.40, 0.62)), ((0.40, 0.62), (0.30, 0.96))):
            s.tube([(*a, 0), (*b, 0)], 0.018, coul, 7)
        s.coussin((-0.21, 0.90, 0), (0.27, 0.08, 0.17), 0x3A2A24, 0.0, UNI, 2.6, 10, 5)
        s.tube([(0.22, 0.99, -0.26), (0.32, 0.98, -0.14), (0.31, 0.97, 0), (0.32, 0.98, 0.14), (0.22, 0.99, 0.26)], 0.012, ACIER, 6, METAL)
        s.tour((-0.08, 0.30, 0.03), [(0.0, 0.0), (0.09, 0.0), (0.09, 0.012), (0.0, 0.012)], ACIER, 14, METAL, base=rot((1, 0, 0), math.pi / 2))
        for c in (-1, 1):
            s.tube([(-0.08, 0.30, 0.05 * c), (-0.08 + 0.14 * c, 0.24, 0.07 * c)], 0.009, ACIER, 5, METAL)
            s.boite((-0.08 + 0.15 * c, 0.235, 0.11 * c), (0.09, 0.02, 0.08), 0x26262C)
        s.boite((-0.52, 0.72, 0), (0.34, 0.02, 0.16), ACIER, style=METAL)
        s.tour((0.44, 0.82, 0), [(0.0, -0.05), (0.05, -0.01), (0.055, 0.03), (0.0, 0.032)], ACIER, 10, METAL, base=rot((0, 0, 1), -math.pi / 2))


def sacoche(s, x, y, z, angle, coul=0x8A5A34):
    """La sacoche de cuir du facteur, pleine de lettres."""
    with s.ici((x, y, z), angle):
        s.coussin((0, 0.17, 0), (0.40, 0.32, 0.18), coul, 0.0, UNI, 6.0, 14, 6)
        s.nappe(lambda a, b: np.array([0.205 * (2 * a - 1), 0.335 - 0.19 * b * b, 0.015 + 0.092 * math.sin(math.pi / 2 * min(1.0, 1.6 * b))]), 6, 6, clair(coul, 0.08), UNI, carte=False, envers=True)
        for c in (-1, 1):
            s.boite((0.10 * c, 0.19, 0.108), (0.030, 0.13, 0.008), fonce(coul, 0.25), biseau=0.0)
            s.boite((0.10 * c, 0.135, 0.113), (0.042, 0.032, 0.008), LAITON, style=OR, biseau=0.0)
        for k in range(6):
            s.boite((-0.15 + 0.055 * k, 0.345 + 0.02 * (k % 2), -0.02), (0.10, 0.085, 0.006), (0xFBF4E4, 0xF3E2C0, 0xDDE8F0)[k % 3], angle=0.2 * (alea(k) - 0.5), biseau=0.0)


def lucien(s):
    L, P, bas, faite = 8.0, 5.5, 1.20, 3.45
    contour = [(0, 0), (L, 0), (L, P), (0, P)]
    platre, bois, porte_z = 0xEADFC8, 0x8A5E3A, 2.75
    pente = math.atan2(faite - bas, P / 2)
    rampant = math.hypot(P / 2, faite - bas)
    haut_en = lambda z: bas + (faite - bas) * (1 - abs(z - P / 2) / (P / 2))
    coque(s, contour, bas, platre, 0x9A6E46, None, UNI, PARQUET, murs_a_part=(1, 3), tourne=True)
    s.fiche.update(milieu=porte_z, hauteur=faite, soleil=[0.34, -0.72, 0.60], toujours_allume=True)
    pignon = [(0, 0), (P, 0), (P, bas), (P / 2, faite), (0, bas)]
    oeil_y, oeil_r = 2.62, 0.30
    with sur_mur(s, contour, 1):
        s.poly(pignon, (0, 0, 0), (1, 0, 0), (0, 1, 0), platre, UNI, [baie_contour(P / 2, oeil_y - oeil_r, oeil_y + oeil_r, 2 * oeil_r, 3)])
        fenetre(s, P / 2, oeil_y - oeil_r, oeil_y + oeil_r, 2 * oeil_r, 3, 0.20, bois, 0xE6D6B8, (1, 1), False, 46.0, 0xE4EEF8, decale=3.1)
        s.tube([(P / 2 + (oeil_r + 0.03) * math.cos(a), oeil_y + (oeil_r + 0.03) * math.sin(a), 0.012) for a in np.linspace(0, math.tau, 25)[:-1]], 0.035, bois, 6, BOIS, True)
        for a, b in (((-1, 0), (1, 0)), ((0, -1), (0, 1))):
            s.tube([(P / 2 + oeil_r * a[0], oeil_y + oeil_r * a[1], -0.14), (P / 2 + oeil_r * b[0], oeil_y + oeil_r * b[1], -0.14)], 0.016, bois, 5, BOIS)
    with sur_mur(s, contour, 3):
        s.poly(pignon, (0, 0, 0), (1, 0, 0), (0, 1, 0), platre, UNI)
    # Les deux pans du toit, une tabatière dans l'un, les chevrons et la faîtière.
    tab = (5.05, 6.05, 0.85, 1.75)               # x, et distance le long du rampant depuis le bas
    for cote in (0, 1):
        z0 = 0.0 if cote == 0 else P
        v = (0, math.sin(pente), math.cos(pente) * (1 if cote == 0 else -1))
        u = (1, 0, 0) if cote == 0 else (-1, 0, 0)
        o = (0, bas, z0) if cote == 0 else (L, bas, z0)
        n = np.cross(u, v)
        trou = [[(tab[0], tab[2]), (tab[1], tab[2]), (tab[1], tab[3]), (tab[0], tab[3])]] if cote == 0 else []
        s.poly([(0, 0), (L, 0), (L, rampant), (0, rampant)], o, u, v, 0xF0E6D2, PARQUET, trou)
        with s.ici(o, base=np.stack([u, v, n], 1)):
            for k in range(9):
                x = 0.05 + (L - 0.10) * k / 8
                if cote == 0 and tab[0] - 0.05 < x < tab[1] + 0.05:
                    continue
                s.boite((x, rampant / 2, 0.045), (0.09, rampant, 0.09), bois, style=BOIS, sans="zyY", biseau=0.008)
            if cote == 0:                        # la tabatière, entrouverte : c'est la porte de quarante locataires
                fenetre(s, (tab[0] + tab[1]) / 2, tab[2], tab[3], tab[1] - tab[0], 0, 0.16, 0x3F6E6A, 0xF0E6D2, (2, 1), False, 120.0, 0xE4EEF8, decale=1.3)
            else:
                s.boite((L / 2, rampant * 0.52, 0.10), (L, 0.13, 0.12), bois, style=BOIS, sans="xX", biseau=0.01)
    s.soleil((0.30, -0.80, 0.52), 4.4, 0xFFE0AC)
    s.boite((L / 2, faite - 0.10, P / 2), (L, 0.20, 0.16), bois, style=BOIS, sans="xXY")
    for x in (2.0, 6.0):                         # les entraits, où l'on fait sécher les cartes postales
        s.boite((x, 2.42, P / 2), (0.15, 0.17, 2.75), bois, style=BOIS, sans="zZ")
        s.boite((x, 2.95, P / 2), (0.12, 0.95, 0.12), bois, style=BOIS, sans="yY")
        s.solide((x, 2.42, P / 2), (0.15, 0.17, 2.75))
    s.fiche["rampants"] = [[L / 2, round((bas + faite) / 2 + 0.25 * math.cos(pente), 3), round(P * (0.25 if c < 0 else 0.75) + 0.25 * c * math.sin(pente), 3), L + 1.0, 0.5, round(rampant + 0.4, 3), round(c * pente, 4)] for c in (-1, 1)]
    for z in (0.37, P - 0.37):                   # sous les pans, on ne passe pas
        s.solide((L / 2, 1.0, z), (L, 2.0, 0.74))
    porte_maison(s, porte_z, 0x6A4630, 2.05, 0.90, clair(bois, 0.2))
    # Le meuble de tri du bureau de poste : quarante casiers, quarante noms.
    nc, nr, lc, hc, y0 = CASIERS
    larg = nc * lc
    zc = P / 2
    prof = 0.42
    with s.ici((L - 0.02, 0, zc), -math.pi / 2):          # x le long du meuble, z vers la salle
        s.boite((0, y0 / 2, prof / 2), (larg + 0.10, y0, prof + 0.06), 0x7A5232, style=BOIS)
        for k in range(5):
            s.cadre((-larg / 2 + 0.05 + 0.68 * k, 0.12, prof + 0.032), (0.58, 0, 0), (0, y0 - 0.24, 0), 0.045, 0x9A6E46, 0.022, BOIS)
            s.boule((-larg / 2 + 0.34 + 0.68 * k, y0 - 0.20, prof + 0.05), 0.018, LAITON, 7, 5, OR)
        s.boite((0, y0 + 0.012, prof / 2 + 0.05), (larg + 0.18, 0.035, prof + 0.16), 0x9A6E46, style=BOIS)
        s.rect((-larg / 2, y0, 0.03), (larg, 0, 0), (0, nr * hc, 0), 0x4A3222, BOIS)
        for k in range(nc + 1):                  # des faces découpées, pour que la lumière s'y pose
            x = -larg / 2 + lc * k
            s.rect((x - 0.013, y0, prof + 0.001), (0.026, 0, 0), (0, nr * hc, 0), 0xA87A4C, BOIS, carte=False, coupe=0.06)
            for c in (-1, 1):
                s.rect((x + 0.013 * c, y0, prof if c > 0 else 0.02), (0, 0, -(prof - 0.02) * c), (0, nr * hc, 0), 0x8A5E3A, BOIS, carte=False, coupe=0.10)
        for k in range(nr + 1):
            s.boite((0, y0 + hc * k + (0.012 if k == 0 else 0.0), prof / 2), (larg + 0.03, 0.026, prof), 0x8A5E3A, style=BOIS, sans="z", biseau=0.004)
        for r in range(nr):                      # sous chaque casier, une étiquette de cuivre et son nom
            s.boite((0, y0 + hc * r + 0.030, prof + 0.006), (larg, 0.050, 0.010), 0xC9A24A, style=OR, biseau=0.0)
        s.boite((0, y0 + nr * hc + 0.05, prof / 2 + 0.02), (larg + 0.16, 0.08, prof + 0.10), 0x9A6E46, style=BOIS, biseau=0.02)
        for k in range(2 * nr):
            s.dessin("rues_%d" % k, (-larg / 2 + larg / 2 * (k % 2), y0 + hc * (k // 2) + 0.005, prof + 0.0125), (larg / 2, 0, 0), (0, 0.05, 0))
        for k in range(26):                      # de la paille, quelques plumes
            a, b = int(alea(k) * nc), int(alea(k + 40) * nr)
            s.tube([(-larg / 2 + lc * (a + 0.2 + 0.6 * alea(k + 7)), y0 + hc * b + 0.028, 0.10 + 0.25 * alea(k + 3)), (-larg / 2 + lc * (a + 0.2 + 0.6 * alea(k + 17)), y0 + hc * b + 0.036, 0.12 + 0.28 * alea(k + 5))], 0.003, 0xE3C478, 3, bouts=False)
    s.solide((L - 0.25, 1.0, zc), (0.52, 2.0, larg + 0.16))
    s.fiche["casiers"] = [L - 0.02 - prof * 0.52, y0 + 0.016, zc, nc, nr, lc, hc]
    # La baignoire, sous la pente, et son canard qui n'en est pas un.
    bx, bz = 3.95, 0.66
    with s.ici((bx, 0, bz)):
        def cuve(r, h0, h1, k):
            return lambda a, b: np.array([(0.80 - 0.10 * (1 - b) ** 2) * r * math.copysign(abs(math.cos(a * math.tau)) ** 0.75, math.cos(a * math.tau)), h0 + (h1 - h0) * b, (0.37 - 0.08 * (1 - b) ** 2) * r * math.copysign(abs(math.sin(a * math.tau)) ** 0.75, math.sin(a * math.tau))])
        s.nappe(cuve(1.0, 0.14, 0.60, 0), 26, 6, 0xF2F2EE, POTERIE, carte=False, envers=True)
        s.nappe(cuve(0.94, 0.20, 0.60, 0), 26, 5, 0xFBFBF8, POTERIE, carte=False)
        s.poly([(0.31 * math.copysign(abs(math.sin(a)) ** 0.75, math.sin(a)), 0.73 * math.copysign(abs(math.cos(a)) ** 0.75, math.cos(a))) for a in np.linspace(0, math.tau, 27)[:-1]], (0, 0.45, 0), (0, 0, 1), (1, 0, 0), 0xBFE2EA, UNI, carte=False)
        s.tube([(0.80 * math.copysign(abs(math.cos(a)) ** 0.75, math.cos(a)), 0.605, 0.37 * math.copysign(abs(math.sin(a)) ** 0.75, math.sin(a))) for a in np.linspace(0, math.tau, 33)[:-1]], 0.024, 0xF6F6F2, 7, POTERIE, True)
        for a in (-1, 1):
            for b in (-1, 1):
                s.tube([(a * 0.50, 0.18, b * 0.20), (a * 0.56, 0.07, b * 0.25), (a * 0.60, 0.012, b * 0.28)], [0.035, 0.022, 0.030], LAITON, 7, OR)
        s.tube([(0.74, 0.60, 0), (0.74, 0.86, 0), (0.70, 0.92, 0), (0.60, 0.92, 0), (0.57, 0.86, 0)], 0.016, LAITON, 7, OR)
        for k in range(16):                      # la mousse
            s.boule((-0.55 + 0.08 * (k % 9) + 0.02 * alea(k), 0.45 + 0.03 * alea(k + 3), -0.18 + 0.34 * alea(k + 8)), 0.045 + 0.035 * alea(k + 1), 0xFFFFFF, 8, 5)
        s.boite((-0.10, 0.625, 0), (0.12, 0.02, 0.82), PIN, style=BOIS)
        s.coussin((-0.10, 0.655, 0.10), (0.10, 0.05, 0.07), 0xE8A0B0, 0.0, UNI, 3.0, 9, 5)
        s.tube([(-0.10, 0.65, -0.12), (-0.10, 0.68, -0.26)], 0.012, CHENE, 5, BOIS)
    s.solide((bx, 0.35, bz), (1.62, 0.70, 0.78))
    # Le vélo, la sacoche ouverte, les bottes de facteur.
    velo(s, 2.30, P - 0.62, math.pi)
    sacoche(s, 3.30, 0.0, P - 0.78, math.pi - 0.3)
    s.solide((2.30, 0.5, P - 0.62), (1.75, 1.0, 0.36))
    # La table, la soupière, le pain à la croûte presque noire.
    tx, tz = 5.05, 3.72
    table_bois(s, (tx, 0, tz), (1.35, 0.75, 0.82), bois, "tournes", True, 0.045)
    s.solide((tx, 0.38, tz), (1.35, 0.76, 0.82))
    s.tour((tx - 0.28, 0.755, tz - 0.05), [(0.0, 0.0), (0.09, 0.0), (0.085, 0.02), (0.15, 0.09), (0.165, 0.15), (0.160, 0.165)], 0xF2EDE0, 18, POTERIE)
    s.tour((tx - 0.28, 0.755, tz - 0.05), [(0.160, 0.150), (0.0, 0.150)], 0xD9A25A, 18)
    s.tour((tx - 0.28, 0.755, tz - 0.05), [(0.161, 0.110), (0.166, 0.130)], 0x4A6E9A, 18)
    for c in (-1, 1):
        s.tube([(tx - 0.28 + c * 0.155, 0.885, tz - 0.09), (tx - 0.28 + c * 0.205, 0.89, tz - 0.05), (tx - 0.28 + c * 0.155, 0.885, tz - 0.01)], 0.011, 0xF2EDE0, 6, POTERIE)
    s.tour((tx - 0.03, 0.757, tz + 0.24), [(0.135, 0.0), (0.15, 0.012), (0.10, 0.045), (0.03, 0.060), (0.022, 0.075), (0.028, 0.095), (0.0, 0.10)], 0xF2EDE0, 18, POTERIE)
    s.boite((tx + 0.34, 0.766, tz), (0.46, 0.022, 0.30), CHENE, style=BOIS)
    miche(s, tx + 0.34, 0.777, tz, 1.05, 0x5A3420)
    for k in range(18):
        s.boule((tx + 0.05 + 0.6 * (alea(k) - 0.3), 0.758, tz + 0.34 * (alea(k + 9) - 0.5)), 0.006 + 0.005 * alea(k + 2), 0xD9A860, 5, 3)
    for dx, dz in ((-0.55, 0.26), (0.52, -0.28), (-0.52, -0.30)):
        s.tour((tx + dx, 0.752, tz + dz), [(0.0, 0.0), (0.028, 0.0), (0.040, 0.075), (0.036, 0.075), (0.0, 0.01)], (0xE0B455, 0x5A8FA8, 0xC8483E)[int(alea(dx) * 3)], 9, POTERIE)
    for x, z, a in ((tx, tz - 0.72, math.pi / 2), (tx + 0.98, tz + 0.02, 0.0), (tx - 0.98, tz + 0.05, math.pi)):       # « Rue Toussaint » dort sur la dernière
        chaise_bistrot(s, x, z, a, bois)
    # Une ampoule sous une enveloppe pliée.
    s.tube([(tx, faite - 0.55, tz - 0.55), (tx, 2.02, tz - 0.30)], 0.006, 0x26262C, 4)
    s.tour((tx, 1.80, tz - 0.30), [(0.25, 0.0), (0.09, 0.20), (0.05, 0.22)], 0xF3E2C0, 4, TISSU, a=math.tau, angle_vif=2.0)
    s.tour((tx, 1.80, tz - 0.30), [(0.05, 0.21), (0.24, 0.004)], 0xFFF0C8, 4, LUMIERE, vitre=True, angle_vif=2.0)
    s.lampe((tx, 1.80, tz - 0.30), 30.0, 0xFFD29A, 0.09, perso=0.55, portee=6.0)
    # Le lit de fer, le lavabo où il dormira, la malle.
    lx, lz = 6.45, P - 0.62
    for x in (lx - 0.95, lx + 0.95):
        for z in (lz - 0.38, lz + 0.38):
            s.tube([(x, 0, z), (x, 0.80, z)], 0.018, 0x3A4456, 6, METAL)
            s.boule((x, 0.82, z), 0.028, LAITON, 8, 5, OR)
        for y in (0.34, 0.76):
            s.tube([(x, y, lz - 0.38), (x, y, lz + 0.38)], 0.012, 0x3A4456, 5, METAL)
    s.coussin((lx, 0.40, lz), (1.86, 0.22, 0.78), 0xF3EBDA, 0.0, TISSU, 8.0, 18, 6)
    s.coussin((lx - 0.18, 0.47, lz), (1.46, 0.17, 0.84), 0x4A6E8E, 0.0, RAYURES, 6.0, 18, 6)
    s.coussin((lx + 0.72, 0.56, lz), (0.34, 0.13, 0.60), 0xFBF6EA, 0.0, TISSU, 3.2)
    s.solide((lx, 0.3, lz), (1.95, 0.6, 0.82))
    with s.ici((6.95, 0, 0.62)):                 # le lavabo : « très bien »
        s.tour((0, 0, 0), [(0.10, 0.0), (0.055, 0.10), (0.050, 0.66), (0.10, 0.74)], 0xF2F2EE, 12, POTERIE)
        s.tour((0, 0.74, 0), [(0.0, 0.0), (0.16, 0.0), (0.26, 0.09), (0.265, 0.12), (0.235, 0.12), (0.15, 0.03), (0.0, 0.03)], 0xF6F6F2, 18, POTERIE)
        s.tube([(0, 0.86, -0.20), (0, 0.98, -0.19), (0, 0.99, -0.10), (0, 0.96, -0.08)], 0.012, LAITON, 6, OR)
    s.solide((6.95, 0.45, 0.62), (0.5, 0.9, 0.5))
    s.boite((1.55, 0.24, 0.62), (0.95, 0.44, 0.52), 0x3F5A46, style=BOIS)                                  # la malle
    for x in (1.22, 1.88):
        s.boite((x, 0.25, 0.62), (0.05, 0.47, 0.545), 0x8A5A34, style=BOIS)
    s.boite((1.55, 0.36, 0.886), (0.09, 0.07, 0.02), LAITON, style=OR)
    s.solide((1.55, 0.25, 0.62), (0.98, 0.5, 0.55))
    # L'horloge qui, à midi, fait « crou ».
    with s.ici((0, 0, 1.38), math.pi / 2):
        s.boite((0, 0.94, 0.15), (0.44, 1.88, 0.28), 0x8A4E30, style=BOIS, biseau=0.02)
        s.boite((0, 1.92, 0.155), (0.52, 0.06, 0.33), 0x9A5E3A, style=BOIS, biseau=0.02)
        with s.ici((0, 1.60, 0.292)):
            horloge(s, 0.165, LAITON)
        s.boite((0, 0.88, 0.293), (0.26, 0.80, 0.008), 0x3A2A24)
        s.cadre((-0.15, 0.46, 0.292), (0.30, 0, 0), (0, 0.84, 0), 0.03, 0xA86A44, 0.018, BOIS)
        s.tour((0, 0.74, 0.302), [(0.06, 0.0), (0.0, 0.012)], LAITON, 12, OR, base=rot((1, 0, 0), math.pi / 2))
    s.solide((0.16, 0.95, 1.38), (0.34, 1.9, 0.52))
    # Le tableau du complot : une photo de Madame Fouace, des fils, beaucoup de points d'interrogation.
    with sur_mur(s, contour, 3):                 # x = P - z
        x0 = P - 4.42
        s.rect((x0, 0.98, 0.018), (1.02, 0, 0), (0, 0.86, 0), 0xC79A62, TISSU, carte=False)
        s.cadre((x0, 0.98, 0.0), (1.02, 0, 0), (0, 0.86, 0), 0.045, bois, 0.03, BOIS)
        s.dessin("complot", (x0, 0.98, 0.024), (1.02, 0, 0), (0, 0.86, 0))
        s.dessin("silence", (P - porte_z - 0.27, 2.22, 0.02), (0.54, 0, 0), (0, 0.24, 0))
    # Les cartes postales, sur leur fil.
    s.tube([(2.0 + 4.0 * t, 2.36 - 0.16 * math.sin(math.pi * t), 1.72) for t in np.linspace(0, 1, 13)], 0.004, 0xE8DCC0, 3)
    for k in range(9):
        t = 0.10 + 0.10 * k
        x, y = 2.0 + 4.0 * t, 2.36 - 0.16 * math.sin(math.pi * t)
        c = (0x9FC4D8, 0xF0C8A0, 0xA8C89A, 0xE8A0A8, 0xF6E3A8)[k % 5]
        for e in (0, 1):
            s.rect((x - 0.085 if e == 0 else x + 0.085, y - 0.135, 1.72 + (0.002 if e == 0 else -0.002)), (0.17 if e == 0 else -0.17, 0, 0), (0, 0.12, 0), c if e == 0 else 0xF6EEDC, UNI, carte=False)
        s.boite((x, y - 0.012, 1.72), (0.014, 0.05, 0.014), PIN, biseau=0.0)
    tapis(s, 3.15, 2.70, 1.7, 1.05, 0x4A6E8E, 0xE3C98E)
    for k in range(9):                           # des plumes par terre
        x, z = 1.2 + 5.6 * alea(k + 3), 1.35 + 2.4 * alea(k + 13)
        feuille(s, (x, 0.012, z), (math.cos(k * 2.0), 0.03, math.sin(k * 2.0)), 0.13, 0.030, (0xC9CDD6, 0xF2F2F2, 0x8E96A8)[k % 3], 0.05)
    s.fiche["postes"] = {
        "lucien": place(tx + 0.98, tz - 0.02, tx, tz), "roi": place(tx, tz - 0.62, tx, tz + 1.0), "placide": place(0.78, 3.86, 4.0, 3.0, 0), "pixel": [tx - 0.60, 0.752, tz + 0.02, vers(tx - 0.60, tz + 0.02, tx, tz - 0.6), 0],
        "boulangere": place(3.35, 3.10, 5.0, 3.2, 0), "boulangere@assise": place(tx - 0.96, tz + 0.05, tx, tz), "lucien@appel": place(6.85, 2.55, 8.0, 2.75, 0), "lucien@debout": place(6.75, 2.45, 3.0, 2.75, 0), "roi@debout": place(3.0, 2.75, 6.0, 2.75, 0)}
    s.fiche["cachettes"] = {"baignoire": [bx + 0.30, 0.385, bz], "sacoche": [3.30, 0.23, P - 0.80], "horloge": [0.40, 1.50, 1.38], "soupiere": [tx - 0.28, 0.845, tz - 0.05]}
    s.fiche["gestes"] = {"manger": [tx, 0.8, tz - 0.45], "dormir": [lx, 0.6, lz - 0.45], "coffre": [1.55, 0.5, 0.85], "service": [L - 0.6, 1.1, zc]}
    s.fiche["ami"] = [6.55, 0.0, 2.35, vers(6.55, 2.35, 3.0, 2.75), 0]


def lucien_pigeon(s):
    """Un pensionnaire : il regarde vers -z, comme les personnages ; le jeu en pose quarante."""
    gris, clair_ = 0x9AA3B4, 0xC3CAD6
    s.boule((0, 0.105, 0.01), (0.062, 0.062, 0.098), clair_, 11, 7)
    for c in (-1, 1):
        s.boule((0.050 * c, 0.112, 0.028), (0.022, 0.042, 0.088), gris, 8, 5, base=rot((1, 0, 0), 0.12))
        s.boite((0.058 * c, 0.108, 0.066), (0.014, 0.046, 0.014), 0x4A5266, base=rot((1, 0, 0), 0.5), biseau=0.0)
        s.tube([(0.024 * c, 0.055, -0.005), (0.026 * c, 0.004, -0.012)], 0.005, 0xE07A6A, 4)
        s.boite((0.026 * c, 0.004, -0.024), (0.022, 0.006, 0.040), 0xE07A6A, biseau=0.0)
        s.boule((0.024 * c, 0.226, -0.076), (0.008, 0.012, 0.012), 0xF6A83C, 7, 5)
        s.boule((0.028 * c, 0.226, -0.079), (0.006, 0.007, 0.007), 0x1E1A24, 6, 4)
    s.tour((0, 0.140, -0.050), [(0.050, 0.0), (0.037, 0.035), (0.030, 0.062)], 0x5E8A86, 10, base=rot((1, 0, 0), -0.25))
    s.boule((0, 0.222, -0.066), (0.032, 0.033, 0.036), 0x7E889E, 10, 7)
    s.tour((0, 0.216, -0.096), [(0.010, 0.0), (0.0, 0.030)], 0x4A4450, 6, base=rot((1, 0, 0), -math.pi / 2 - 0.25))
    s.boule((0, 0.227, -0.102), (0.009, 0.006, 0.007), 0xF2EDE6, 6, 4)
    s.nappe(lambda a, b: np.array([(0.030 + 0.022 * b) * (2 * a - 1), 0.112 - 0.030 * b, 0.085 + 0.095 * b]), 3, 2, 0x5A6276, UNI, carte=False, envers=True)
    s.ciel((0, 0.6, -0.8), (0, -0.5, 1), 1.0, 1.0, 20.0)
    s.ciel((0, 0.7, 0.8), (0, -0.6, -1), 1.0, 1.0, 15.0)          # celui que le roi a sur la tête se voit surtout de dos
    s.lampe((0.3, 0.7, -0.6), 8.0, 0xFFD9A0, 0.2)
