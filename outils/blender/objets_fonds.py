"""Ce qui roule, flotte, monte et tricote au fond des ardoisières (scripts/fonds.gd, mineurs.gd et leurs petits jeux).
Même atelier, mêmes règles et même commande que objets_dessous.py, qui importe ce fichier : des aplats et un trait d'encre,
debout on regarde vers +z, en route on va vers -z, et l'origine est au sol ou là où ça tourne."""
import math

import numpy as np

from atelier import *  # noqa: F401,F403
from atelier import _unit
from objets_dessous import CRAIE, FER, FONTE, LAITON, NOIR, OR_VIF, ROUGE, lisse, loft, plume

PIN, VIEUX_PIN, CHANVRE = 0xC08A56, 0x7E5A3C, 0xD2B27C
BLEU_ARDOISE, ARDOISE_CLAIRE, ARDOISE_SOMBRE = 0x5C7096, 0x8296B8, 0x3A4866
BRONZE, BRONZE_CLAIR, BRONZE_SOMBRE = 0xB9753A, 0xE6A850, 0x7C4A2C


def _dehors(s, vers):
    """Tourne le dernier lot du bon côté : `vers(p)` dit, pour ses sommets, par où est le dehors."""
    l = s.lots[-1]
    n, t, p = l["n"].copy(), l["t"].copy(), l["p"]
    d = np.asarray(vers(p), float)
    n[(n * d).sum(1) < 0] *= -1.0
    nn = np.cross(p[t[:, 1]] - p[t[:, 0]], p[t[:, 2]] - p[t[:, 0]])
    dos = (nn * n[t].mean(1)).sum(1) < 0
    t[dos] = t[dos][:, ::-1]
    l["n"], l["t"] = n, t


# --- Ce qui roule ----------------------------------------------------------------------------------------------------------------

def draisine(s):
    """La plate-forme et son chevalet. Le roi se tient derrière, en (0, 0.46, 0.86) ; le contrepoids, devant."""
    for k in range(9):
        x = -0.60 + 0.15 * k
        s.boite((x, 0.44, 0.03), (0.138, 0.045, 2.24), mele(PIN, VIEUX_PIN, 0.6 * alea(k * 3.1)), style=BOIS, biseau=0.0)
    for m in (-1, 1):
        s.boite((m * 0.42, 0.355, 0.03), (0.09, 0.13, 2.20), VIEUX_PIN, style=BOIS)
        s.boite((0, 0.385, 0.03 + m * 1.08), (1.38, 0.17, 0.08), ROUGE, style=BOIS)
        s.boite((0, 0.385, 0.03 + m * 1.125), (0.30, 0.10, 0.03), CRAIE, biseau=0.0)
        # Le chevalet : deux A, et l'axe entre les deux.
        for z in (-0.30, 0.30):
            s.tube([(m * 0.20, 0.46, z), (m * 0.15, 1.10, z * 0.10)], 0.032, 0x3E6E66, 7, METAL)
        s.boite((m * 0.175, 0.78, 0), (0.030, 0.045, 0.40), 0x3E6E66, style=METAL, biseau=0.0)
        s.boule((m * 0.17, 1.12, 0), (0.05, 0.05, 0.05), LAITON, 10, 7, OR)
        for z in (-0.62, 0.68):
            s.boite((m * 0.42, 0.27, z), (0.11, 0.13, 0.16), 0x4A4E58, style=METAL)
    s.tube([(-0.18, 1.12, 0), (0.18, 1.12, 0)], 0.028, FER, 9, METAL)
    # La bielle, qui descend jusqu'à l'essieu, et la lanterne de proue.
    s.tube([(0.06, 1.02, 0.05), (0.06, 0.30, 0.60)], 0.018, FER, 6, METAL)
    with s.ici((0, 0.47, -1.02)):
        s.tour((0, 0, 0), [(0.075, 0.0), (0.075, 0.02), (0.060, 0.03), (0.060, 0.05)], LAITON, 12, METAL)
        s.tour((0, 0.05, 0), [(0.052, 0.0), (0.062, 0.05), (0.052, 0.13)], 0xFFE9B0, 12, LUMIERE)
        s.tour((0, 0.18, 0), [(0.066, 0.0), (0.050, 0.05), (0.020, 0.075), (0.0, 0.078)], LAITON, 12, METAL)
        for k in range(4):
            a = math.pi / 4 + k * math.pi / 2
            s.tube([(0.062 * math.cos(a), 0.04, 0.062 * math.sin(a)), (0.062 * math.cos(a), 0.19, 0.062 * math.sin(a))], 0.006, LAITON, 5, METAL)
    # Un klaxon, un panier pour la couronne de rechange, et la place du mécanicien.
    s.tube(lisse([(0.52, 0.47, -0.80), (0.52, 0.66, -0.80), (0.50, 0.72, -0.86)], 8), 0.014, FER, 6, METAL)
    s.tour((0.50, 0.72, -0.86), [(0.016, 0.0), (0.022, 0.06), (0.070, 0.13), (0.074, 0.135), (0.060, 0.13), (0.0, 0.10)], LAITON, 14, OR, base=rot((1, 0, 0), -math.pi / 2))
    s.boule((0.50, 0.72, -0.80), (0.040, 0.040, 0.046), NOIR, 10, 7)
    s.boite((-0.46, 0.56, 0.78), (0.24, 0.18, 0.30), CHANVRE, style=TRAME6)
    s.boite((-0.46, 0.655, 0.78), (0.26, 0.025, 0.32), fonce(CHANVRE, 0.2), style=TRAME6)


def draisine_roues(s):
    for m in (-1, 1):
        s.tour((m * 0.42, 0, 0), [(0.0, -0.035), (0.045, -0.035), (0.045, -0.020), (0.135, -0.012), (0.135, -0.030), (0.170, -0.030), (0.170, 0.022), (0.198, 0.022), (0.198, 0.036), (0.0, 0.036)] if m < 0 else
               [(0.0, -0.036), (0.198, -0.036), (0.198, -0.022), (0.170, -0.022), (0.170, 0.030), (0.135, 0.030), (0.135, 0.012), (0.045, 0.020), (0.045, 0.035), (0.0, 0.035)], 0x565C68, 20, METAL, base=rot((0, 0, 1), -math.pi / 2))
        for k in range(5):
            a = math.tau * k / 5
            s.boule((m * (0.42 + 0.016), 0.088 * math.cos(a), 0.088 * math.sin(a)), (0.012, 0.022, 0.022), 0x33373F, 7, 5)
    s.tube([(-0.44, 0, 0), (0.44, 0, 0)], 0.024, FER, 8, METAL)


def draisine_balancier(s):
    """Il bascule autour de son origine. Les poignées sont à z = 0,54 (le roi) et z = -0,54 (le contrepoids)."""
    s.tube(lisse([(0, 0.0, -0.54), (0, 0.045, -0.25), (0, 0.055, 0.0), (0, 0.045, 0.25), (0, 0.0, 0.54)], 11), [0.026, 0.034, 0.040, 0.044, 0.045, 0.046, 0.045, 0.044, 0.040, 0.034, 0.026], 0x3E6E66, 8, METAL)
    s.boite((0, 0.02, 0), (0.12, 0.10, 0.14), LAITON, style=OR)
    for z in (-0.54, 0.54):
        s.tube([(-0.32, 0, z), (0.32, 0, z)], 0.017, FER, 8, METAL)
        for m in (-1, 1):
            s.tube([(m * 0.15, 0, z), (m * 0.32, 0, z)], 0.024, VIEUX_PIN, 8, BOIS)


def bassicot(s):
    """La caisse qui monte et descend de quarante-deux mètres. Le roi s'y tient debout en (0, 0.10, 0)."""
    l = 0.66
    for k in range(8):
        x = -l + 2 * l * (k + 0.5) / 8
        s.boite((x, 0.05, 0), (2 * l / 8 - 0.012, 0.055, 2 * l), mele(PIN, VIEUX_PIN, 0.7 * alea(k * 1.9)), style=BOIS, biseau=0.0)
    for r in range(3):
        y = 0.19 + 0.17 * r
        for m in (-1, 1):
            s.boite((0, y, m * l), (2 * l + 0.05, 0.145, 0.045), mele(PIN, VIEUX_PIN, 0.7 * alea(r * 5 + m)), style=BOIS)
            s.boite((m * l, y, 0), (0.045, 0.145, 2 * l - 0.05), mele(PIN, VIEUX_PIN, 0.7 * alea(r * 7 + m * 3)), style=BOIS)
    for sx in (-1, 1):
        for sz in (-1, 1):
            s.boite((sx * (l + 0.012), 0.36, sz * (l + 0.012)), (0.10, 0.66, 0.10), 0x4A4E58, style=METAL)
            s.tube(lisse([(sx * l, 0.68, sz * l), (sx * 0.42, 1.65, sz * 0.42), (sx * 0.05, 2.62, sz * 0.05)], 7), 0.016, FER, 5, METAL)
            s.boule((sx * l, 0.70, sz * l), 0.040, LAITON, 8, 6, OR)
    s.tour((0, 2.58, 0), [(0.0, 0.0), (0.06, 0.0), (0.085, 0.05), (0.06, 0.12), (0.025, 0.15), (0.025, 0.26), (0.0, 0.26)], 0x4A4E58, 12, METAL)
    s.tube(lisse([(0, 2.82, 0), (0.07, 2.88, 0), (0.07, 2.97, 0), (0, 3.02, 0), (-0.06, 2.96, 0)], 12), 0.020, FER, 7, METAL)


def barque(s):
    """La barque de Blondine : un fond plat, deux nez relevés, une lanterne à la proue. La ligne d'eau est à y = 0."""
    n = 13
    zz = np.linspace(-2.15, 2.15, n)
    def larg(z):
        return 0.60 * (1 - abs(z / 2.15) ** 3.2) ** 0.6 + 0.10
    def fond(z):
        return -0.14 + 0.34 * abs(z / 2.15) ** 3.0
    def bord(z):
        return 0.30 + 0.30 * abs(z / 2.15) ** 2.4
    vert, creme = 0x2F6E72, 0xF2E6C8
    for m in (-1, 1):
        for q, (t0, t1, c) in enumerate(((0.0, 0.52, vert), (0.52, 1.0, creme))):
            def flanc(u, v, t0=t0, t1=t1, m=m, d=0.0):
                z = -2.15 + 4.3 * u
                t = t0 + (t1 - t0) * v
                return np.array([m * ((larg(z) - 0.13) + 0.15 * t - d), fond(z) + (bord(z) - fond(z)) * t, z])
            s.nappe(flanc, 26, 2, c, BOIS, carte=False)
            _dehors(s, lambda p: np.array([m, -0.2, 0.0]))
            s.nappe(lambda u, v, f=flanc: f(u, v) - np.array([m * 0.035, 0, 0]), 26, 2, fonce(PIN, 0.12), BOIS, carte=False)
            _dehors(s, lambda p: np.array([-m, 0.2, 0.0]))
        s.tube([(m * (larg(z) + 0.005), bord(z) + 0.012, z) for z in np.linspace(-2.15, 2.15, 25)], 0.030, VIEUX_PIN, 7, BOIS)
    s.nappe(lambda u, v: np.array([(larg(-2.15 + 4.3 * u) - 0.13) * (2 * v - 1), fond(-2.15 + 4.3 * u) + 0.03, -2.15 + 4.3 * u]), 26, 2, PIN, BOIS, carte=False)
    _dehors(s, lambda p: np.array([0.0, 1.0, 0.0]))
    s.nappe(lambda u, v: np.array([(larg(-2.15 + 4.3 * u) - 0.13) * (2 * v - 1), fond(-2.15 + 4.3 * u), -2.15 + 4.3 * u]), 26, 2, vert, BOIS, carte=False)
    _dehors(s, lambda p: np.array([0.0, -1.0, 0.0]))
    for z in (-2.15, 2.15):
        s.boite((0, (fond(z) + bord(z)) / 2 + 0.04, z), (0.24, bord(z) - fond(z) + 0.10, 0.06), VIEUX_PIN, style=BOIS)
    for z in (-0.95, 0.55):
        s.boite((0, 0.16, z), (2 * larg(z) - 0.22, 0.05, 0.30), PIN, style=BOIS)
    # Le bras de la lanterne, à la proue.
    s.tube(lisse([(0, 0.55, -2.10), (0, 1.35, -2.28), (0, 1.72, -2.42), (0, 1.76, -2.62)], 14), 0.022, VIEUX_PIN, 7, BOIS)
    s.tube([(0, 1.76, -2.60), (0, 1.62, -2.60)], 0.006, FER, 5, METAL)
    with s.ici((0, 1.34, -2.60)):
        s.tour((0, 0, 0), [(0.0, 0.0), (0.070, 0.0), (0.074, 0.03), (0.058, 0.045)], LAITON, 12, METAL)
        s.tour((0, 0.045, 0), [(0.050, 0.0), (0.066, 0.07), (0.050, 0.15)], 0xFFE9B0, 12, LUMIERE)
        s.tour((0, 0.195, 0), [(0.064, 0.0), (0.045, 0.05), (0.018, 0.085), (0.0, 0.088)], LAITON, 12, METAL)
    # Un seau, une corde lovée, un oreiller : on y dort aussi.
    s.tour((0.24, -0.06, 1.35), [(0.0, 0.0), (0.10, 0.0), (0.13, 0.24), (0.115, 0.24), (0.09, 0.03), (0.0, 0.03)], 0x9AA2B0, 14, METAL)
    for k in range(4):
        s.tube([(-0.22 + (0.15 - 0.012 * k) * math.cos(a), -0.05 + 0.032 * k, 1.30 + (0.15 - 0.012 * k) * math.sin(a)) for a in np.linspace(0, math.tau, 15)[:-1]], 0.018, CHANVRE, 6, UNI, True)
    s.coussin((0, 0.235, 0.58), (0.52, 0.13, 0.30), 0xD86A5A, style=TISSU)


def gaffe(s):
    """La perche : on la plante, on pousse, on oublie de la lâcher. Elle se tient par le milieu."""
    s.tube([(0, -2.1, 0), (0, 1.6, 0)], 0.019, PIN, 7, BOIS)
    s.tour((0, -2.22, 0), [(0.0, 0.0), (0.012, 0.0), (0.024, 0.12), (0.024, 0.20), (0.0, 0.20)], FER, 8, METAL)


# --- Fendre, porter la soupe, effacer ------------------------------------------------------------------------------------------------

def _tranche(s, l, h, e, z, coul, graine=0.0):
    """Une ardoise debout, de l * h, épaisse de e, dont les bords sont un peu ébréchés."""
    n = 7
    haut = [(-l / 2 + l * k / n, h + 0.010 * (alea(k * 3.3 + graine) - 0.5)) for k in range(n + 1)]
    cote = [(l / 2 + 0.008 * (alea(k * 2.1 + graine) - 0.5), h * (1 - k / 5)) for k in range(1, 5)]
    gauche = [(-l / 2 + 0.008 * (alea(k * 4.7 + graine) - 0.5), h * k / 5) for k in range(1, 5)]
    s.extruder(([(-l / 2, 0.0)] + gauche + haut + cote + [(l / 2, 0.0)])[::-1], (0, 0, z), (1, 0, 0), (0, 1, 0), e, coul, UNI, dos=True)


def reparton(s):
    """Le bloc tel que Séraphin le donne : douze centimètres d'ardoise, debout. Les lames s'y lisent déjà."""
    for k in range(16):
        c = mele(BLEU_ARDOISE, ARDOISE_CLAIRE if k % 3 else ARDOISE_SOMBRE, 0.10 + 0.25 * alea(k * 5.1))
        _tranche(s, 0.30 + 0.008 * alea(k), 0.44 + 0.012 * alea(k * 1.7), 0.0074, -0.06 + 0.0075 * k, c, k)


def ardoise(s):
    """Une ardoise de toit, comme il s'en est posé des millions : 30 sur 22, l'épaisseur d'un biscuit."""
    _tranche(s, 0.22, 0.32, 0.005, 0.0, mele(BLEU_ARDOISE, ARDOISE_CLAIRE, 0.25), 3)


def ciseau(s):
    """Le ciseau à fendre : large, mince, et sans manche. Sa pointe est en bas, à l'origine."""
    s.poly([(-0.035, 0.0), (0.035, 0.0), (0.030, 0.17), (0.016, 0.20), (-0.016, 0.20), (-0.030, 0.17)], (0, 0, 0.004), (1, 0, 0), (0, 1, 0), 0xB4BCC8, METAL, carte=False)
    s.extruder([(-0.030, 0.17), (-0.016, 0.20), (0.016, 0.20), (0.030, 0.17), (0.035, 0.0), (-0.035, 0.0)], (0, 0, -0.004), (1, 0, 0), (0, 1, 0), 0.008, 0xB4BCC8, METAL, dos=True)
    s.tour((0, 0.19, 0), [(0.0, 0.0), (0.017, 0.0), (0.017, 0.09), (0.024, 0.10), (0.024, 0.115), (0.0, 0.115)], 0x7E8898, 10, METAL)


def maillet(s):
    """L'origine est au bout du manche, dans la main ; la tête est en haut, et frappe vers -z."""
    s.tube([(0, 0, 0), (0, 0.27, 0)], 0.015, PIN, 8, BOIS)
    s.tour((0, 0.285, 0.0), [(0.0, -0.085), (0.045, -0.085), (0.052, -0.06), (0.052, 0.06), (0.045, 0.085), (0.0, 0.085)], VIEUX_PIN, 14, BOIS, base=rot((1, 0, 0), math.pi / 2))


def marmite(s):
    """La soupe d'Edmond. Elle se porte sur la couronne, parce qu'il faut bien se tenir les mains libres."""
    s.tour((0, 0, 0), [(0.0, 0.0), (0.095, 0.0), (0.140, 0.035), (0.152, 0.095), (0.140, 0.155), (0.146, 0.165), (0.146, 0.178), (0.132, 0.178), (0.128, 0.160), (0.0, 0.150)], 0xC8483A, 20, UNI)
    s.tour((0, 0.158, 0), [(0.0, 0.004), (0.128, 0.004), (0.128, 0.0)], 0xF0C25A, 20, UNI)
    for k, (x, z, c) in enumerate(((0.05, 0.03, 0xE8823A), (-0.04, 0.05, 0x6FA04A), (-0.05, -0.04, 0xE8823A), (0.03, -0.06, 0xF4EEDC), (0.0, 0.0, 0x6FA04A))):
        s.boule((x, 0.166, z), (0.018, 0.010, 0.016), c, 7, 5)
    for m in (-1, 1):
        s.tube(lisse([(m * 0.142, 0.135, -0.035), (m * 0.182, 0.145, -0.02), (m * 0.182, 0.145, 0.02), (m * 0.142, 0.135, 0.035)], 9), 0.011, 0x8A2C28, 6)
    s.tube(lisse([(0.03, 0.16, -0.02), (0.10, 0.23, -0.06), (0.15, 0.30, -0.09)], 7), 0.009, PIN, 6, BOIS)


def balancier(s):
    """La perche du fil : quatre mètres, tenue par le milieu, qui ploie."""
    pts = lisse([(-2.0, -0.16, 0), (-1.0, -0.03, 0), (0, 0.0, 0), (1.0, -0.03, 0), (2.0, -0.16, 0)], 17)
    s.tube(pts, 0.017, CREME_CLAIR, 7, UNI)
    for k in (1, 3, 5, 11, 13, 15):
        s.tube([pts[k], pts[k] + (pts[k + 1] - pts[k]) * 0.96], 0.0185, ROUGE, 7, UNI)
    for m, p in ((-1, pts[0]), (1, pts[-1])):
        s.boule(p, 0.036, OR_VIF, 9, 7, OR)
    s.tube([(-0.30, 0, 0), (0.30, 0, 0)], 0.023, VIEUX_PIN, 8, TISSU)


CREME_CLAIR = 0xF6EFDC


def seau_eponge(s):
    s.tour((0, 0, 0), [(0.0, 0.0), (0.125, 0.0), (0.155, 0.27), (0.162, 0.275), (0.162, 0.290), (0.140, 0.290), (0.120, 0.21), (0.0, 0.21)], lambda y: 0xB07A48 if int(y * 26) % 4 else 0x8A5C38, 18, BOIS)
    for y in (0.055, 0.215):
        s.tour((0, y, 0), [(0.128 + 0.11 * y, 0.0), (0.136 + 0.11 * y, 0.004), (0.138 + 0.11 * y, 0.026), (0.131 + 0.11 * y, 0.030)], 0x4A4E58, 18, METAL)
    s.tube(lisse([(-0.155, 0.27, 0), (-0.12, 0.43, 0), (0, 0.49, 0), (0.12, 0.43, 0), (0.155, 0.27, 0)], 15), 0.009, FER, 6, METAL)
    s.tour((0, 0.222, 0), [(0.0, 0.004), (0.127, 0.004), (0.127, 0.0)], 0x9FD4DC, 18, UNI)


def eponge(s):
    """Grosse comme un pain : la dette aussi était grosse. On la tient par derrière ; elle essuie vers -z."""
    s.coussin((0, 0, 0), (0.30, 0.18, 0.12), 0xF0C45A, style=UNI, n=3.4, nu=16, nv=10)
    for k in range(26):
        x, y = -0.13 + 0.26 * alea(k * 2.3), -0.075 + 0.15 * alea(k * 3.7)
        s.boule((x, y, 0.052 + 0.006 * alea(k)), (0.010 + 0.008 * alea(k * 1.3), 0.008 + 0.006 * alea(k * 2.9), 0.006), 0xC8923A, 6, 4)


def quittance(s):
    """« Payé. » Gravé dans l'ardoise en 1455, et bien rangé depuis."""
    _tranche(s, 0.34, 0.44, 0.022, -0.011, ARDOISE_CLAIRE, 9)
    s.tube([(-0.12, 0.44, 0.0), (-0.12, 0.47, 0.02), (-0.09, 0.50, 0.03)], 0.006, ROUGE, 6)
    s.tour((0.10, 0.08, 0.013), [(0.0, 0.0), (0.048, 0.0), (0.052, 0.010), (0.036, 0.016), (0.0, 0.016)], ROUGE, 16, base=rot((1, 0, 0), math.pi / 2))


def bouchon(s):
    """Ce qui bouche le puits depuis 1986 : des planches, deux poutres, et un écriteau que personne n'a jamais lu."""
    r = 3.75
    for k in range(15):
        x = -r + 2 * r * (k + 0.5) / 15
        d = 2 * math.sqrt(max(r * r - x * x, 0.05))
        s.boite((x, 0.0, 0), (2 * r / 15 - 0.03, 0.09, d), mele(VIEUX_PIN, 0x4E3A2C, 0.7 * alea(k * 2.7)), style=BOIS, biseau=0.0)
    for z in (-1.9, 1.9):
        s.boite((0, -0.14, z), (2 * math.sqrt(r * r - z * z) - 0.1, 0.20, 0.28), 0x5A4030, style=BOIS)


def planche(s):
    s.boite((0, 0, 0), (0.42, 0.07, 2.3), VIEUX_PIN, style=BOIS)
    s.boite((0.13, 0, 1.28), (0.14, 0.07, 0.35), VIEUX_PIN, style=BOIS)


# --- Ceux d'en bas ----------------------------------------------------------------------------------------------------------------------

def _sabot(s, m):
    """La jambe d'Edmond, couchée, le sabot au bout, vers +z. L'origine est à la cheville : c'est là qu'elle bouge."""
    loft(s, [(0, 0.0, -0.62), (0, 0.0, -0.34), (0, 0.0, -0.10), (0, 0.005, -0.03)], [0.098, 0.088, 0.075, 0.066], [0.090, 0.082, 0.072, 0.064], lambda t, u: 0x3E5A8C if u < 0.70 else (0xD8503E if int(u * 34) % 2 else 0xF4EEDC), 14, 18)
    if m > 0:                                                     # une pièce au genou, cousue à gros points
        s.boite((0.0, 0.082, -0.42), (0.10, 0.014, 0.11), 0x9A6A3C, 0.2, TISSU, biseau=0.0)
    with s.ici((0, 0, 0.0), base=rot((1, 0, 0), -math.pi / 2 + 0.10)):
        # Le sabot, debout sur son talon : sa semelle regarde le visiteur.
        loft(s, [(0, -0.055, 0.085), (0, -0.060, 0.02), (0, -0.050, -0.06), (0, -0.035, -0.15), (0, -0.005, -0.215), (0, 0.030, -0.240)], [0.030, 0.056, 0.055, 0.062, 0.040, 0.008], [0.020, 0.052, 0.048, 0.046, 0.030, 0.008], lambda t, u: fonce(PIN, 0.12) if 0.30 < t < 0.70 else PIN, 14, 18, style=BOIS)
        s.boite((0, -0.108, 0.055), (0.075, 0.030, 0.060), VIEUX_PIN, style=BOIS)
        s.boite((0, -0.098, -0.10), (0.085, 0.028, 0.060), VIEUX_PIN, style=BOIS)


def edmond_g(s):
    _sabot(s, -1)


def edmond_d(s):
    _sabot(s, 1)


def mineur_loin(s):
    """Un mineur vu de l'autre bout de la chambre : sa corde, son casque, sa lampe. Pendu, il fait face à +z, contre la paroi."""
    s.boule((0, 0.62, 0), (0.17, 0.24, 0.13), 0x4E6A9A, 8, 6)
    s.boule((0, 0.98, 0.02), (0.11, 0.13, 0.11), 0xF0C49A, 8, 6)
    s.tour((0, 1.02, 0.02), [(0.16, 0.0), (0.125, 0.02), (0.10, 0.09), (0.0, 0.13)], 0xE8A23A, 9)
    s.boule((0, 1.07, 0.14), (0.045, 0.045, 0.03), 0xFFF2C8, 7, 5, LUMIERE)
    for m in (-1, 1):
        s.tube([(m * 0.09, 0.46, 0.0), (m * 0.13, 0.26, 0.16), (m * 0.12, 0.02, 0.22)], 0.060, 0x33405E, 6)
        s.boule((m * 0.12, 0.0, 0.26), (0.06, 0.05, 0.10), 0x4A3428, 6, 4)
    s.tube([(-0.14, 0.76, 0), (-0.24, 0.72, 0.18), (-0.12, 0.78, 0.30)], 0.045, 0x4E6A9A, 6)
    s.tube([(0, 0.66, -0.13), (0, 1.3, -0.16), (0, 9.0, -0.05)], 0.016, CHANVRE, 5)


def mineur_bras(s):
    """Son bras et son pic, qui tournent autour de l'épaule."""
    s.tube([(0, 0, 0), (0.05, 0.02, 0.17), (0.02, 0.06, 0.30)], 0.045, 0x4E6A9A, 6)
    s.tube([(0.02, -0.10, 0.30), (0.02, 0.34, 0.36)], 0.018, PIN, 5)
    s.tube([(0.02, 0.33, 0.20), (0.02, 0.36, 0.36), (0.02, 0.31, 0.52)], [0.006, 0.026, 0.006], 0x9AA2B0, 5, METAL)


# --- Les chats : un « chat », pour un fendeur, c'est une ardoise trop dure qui ne se fend pas -------------------------------------------------------

def _contour(pts, n=5):
    """Une ligne fermée, arrondie partout sauf aux points marqués d'un 1 (les pointes d'oreilles). `n` points par morceau."""
    pts = [(p[0], p[1], p[2] if len(p) > 2 else 0) for p in pts]
    d = next((k for k, p in enumerate(pts) if p[2]), 0)
    pts = pts[d:] + pts[:d] + [pts[d]]
    res, bout = [], [pts[0]]
    for p in pts[1:]:
        bout.append(p)
        if p[2] or p is pts[-1]:
            q = np.array([(a, b) for a, b, _ in bout], float)
            res += [tuple(v) for v in (lisse(q, n * (len(q) - 1) + 1)[:-1] if len(q) > 2 else q[:-1])]
            bout = [p]
    return res


def _miroir(moitie):
    return moitie + [(-p[0],) + tuple(p[1:]) for p in moitie[::-1] if abs(p[0]) > 1e-6]


CHATS = {
    1: ("quarree", _miroir([(0.0, 0.845), (0.075, 0.855), (0.150, 1.0, 1), (0.205, 0.83), (0.215, 0.70), (0.165, 0.60), (0.150, 0.55), (0.235, 0.42), (0.275, 0.24), (0.275, 0.06), (0.235, 0.0, 1), (0.0, 0.0, 1)]),
        0.46, 0x6F84A8, [(0.082, 0.735), (-0.082, 0.735)], (0.0, 0.66)),
    2: ("gros_noir", [(-0.62, 0.0, 1), (-0.70, 0.12), (-0.66, 0.30), (-0.60, 0.42), (-0.615, 0.60, 1), (-0.50, 0.52), (-0.42, 0.52), (-0.31, 0.61, 1), (-0.29, 0.44), (-0.10, 0.56), (0.18, 0.62), (0.45, 0.55), (0.63, 0.36), (0.68, 0.16), (0.88, 0.10), (0.92, 0.03), (0.80, 0.0), (0.60, 0.0, 1)],
        0.50, 0x39425A, [(-0.525, 0.36), (-0.375, 0.36)], (-0.45, 0.29)),
    3: ("poil_noir", [(-0.40, 0.0, 1), (-0.42, 0.20), (-0.44, 0.40), (-0.56, 0.42), (-0.64, 0.50), (-0.62, 0.60), (-0.635, 0.74, 1), (-0.54, 0.67), (-0.48, 0.67), (-0.39, 0.74, 1), (-0.36, 0.60), (-0.20, 0.78), (0.02, 0.88), (0.22, 0.80), (0.34, 0.66), (0.44, 0.82), (0.46, 1.02), (0.40, 1.16), (0.46, 1.22, 1), (0.58, 1.12), (0.60, 0.88), (0.52, 0.60), (0.42, 0.40), (0.40, 0.18), (0.42, 0.0, 1), (0.30, 0.0, 1), (0.26, 0.26), (0.10, 0.44), (-0.12, 0.44), (-0.26, 0.28), (-0.28, 0.0, 1)],
        0.52, 0x2F3850, [(-0.545, 0.565), (-0.445, 0.565)], (-0.51, 0.505)),
    4: ("poil_tache", [(-0.50, 0.0, 1), (-0.49, 0.24), (-0.50, 0.42), (-0.62, 0.50), (-0.68, 0.60), (-0.645, 0.70), (-0.66, 0.84, 1), (-0.57, 0.765), (-0.50, 0.765), (-0.40, 0.84, 1), (-0.38, 0.68), (-0.30, 0.58), (0.0, 0.57), (0.28, 0.58), (0.38, 0.62), (0.42, 0.84), (0.40, 1.02), (0.46, 1.12), (0.55, 1.06), (0.54, 0.80), (0.48, 0.52), (0.44, 0.28), (0.50, 0.0, 1), (0.38, 0.0, 1), (0.32, 0.22), (0.22, 0.34), (0.16, 0.0, 1), (0.05, 0.0, 1), (0.06, 0.34), (-0.18, 0.33), (-0.18, 0.0, 1), (-0.29, 0.0, 1), (-0.32, 0.28), (-0.38, 0.0, 1)],
        0.50, 0x7C8FB2, [(-0.575, 0.655), (-0.465, 0.655)], (-0.53, 0.595)),
    5: ("poil_roux", [(-0.80, 0.0, 1), (-0.84, 0.05), (-0.62, 0.09), (-0.50, 0.14), (-0.60, 0.20), (-0.62, 0.30), (-0.61, 0.43, 1), (-0.52, 0.375), (-0.45, 0.385), (-0.35, 0.45, 1), (-0.32, 0.31), (-0.16, 0.33), (0.12, 0.47), (0.34, 0.60), (0.48, 0.62), (0.62, 0.78), (0.74, 1.00), (0.84, 1.00), (0.80, 0.80), (0.64, 0.52), (0.56, 0.28), (0.58, 0.0, 1), (0.44, 0.0, 1), (0.40, 0.26), (0.22, 0.30), (-0.04, 0.17), (-0.26, 0.09), (-0.40, 0.0, 1)],
        0.50, 0x9A6E5A, [(-0.535, 0.285), (-0.425, 0.285)], (-0.485, 0.225)),
    6: ("carte", [(-0.20, 0.0, 1), (-0.21, 0.22), (-0.24, 0.44), (-0.25, 0.58), (-0.31, 0.66), (-0.33, 0.78), (-0.30, 0.86), (-0.30, 1.0, 1), (-0.215, 0.925), (-0.15, 0.925), (-0.06, 1.0, 1), (-0.05, 0.82), (-0.02, 0.64), (0.10, 0.48), (0.19, 0.28), (0.20, 0.10), (0.34, 0.06), (0.46, 0.14), (0.50, 0.28), (0.56, 0.27), (0.56, 0.10), (0.44, 0.0), (0.16, 0.0, 1)],
        0.50, 0xA8B4CC, [(-0.235, 0.80), (-0.125, 0.80)], (-0.185, 0.735)),
    7: ("heridelle", [(-1.02, 0.0, 1), (-1.05, 0.06), (-0.86, 0.10), (-0.74, 0.15), (-0.76, 0.30), (-0.80, 0.40), (-0.79, 0.54, 1), (-0.70, 0.485), (-0.62, 0.485), (-0.52, 0.55, 1), (-0.50, 0.40), (-0.42, 0.27), (-0.10, 0.27), (0.35, 0.29), (0.72, 0.28), (0.88, 0.18), (1.10, 0.16), (1.42, 0.24), (1.46, 0.17), (1.12, 0.06), (0.92, 0.0, 1)],
        0.44, 0x5E7AA4, [(-0.715, 0.375), (-0.595, 0.375)], (-0.66, 0.31)),
}


def chat(k):
    """Un chat plat : de face, c'est un chat ; de profil, il n'y a plus personne."""
    def f(s):
        _, contour, h, coul, yeux, nez = CHATS[k]
        c = [(x * h, y * h) for x, y in _contour(contour)]
        e = 0.011
        s.extruder(c[::-1] if _aire(c) < 0 else c, (0, 0, -e / 2), (1, 0, 0), (0, 1, 0), e, coul, UNI, dos=True)
        for sens in (1, -1):
            for x, y in yeux:
                with s.ici((x * h, y * h, sens * (e / 2 + 0.0002)), base=np.diag([1.0, 1.0, 1.0]) if sens > 0 else rot((0, 1, 0), math.pi)):
                    s.boule((0, 0, 0), (0.020, 0.024, 0.004), 0xF2C244, 10, 6, LUMIERE)
                    s.boule((0, 0, 0.0035), (0.0055, 0.019, 0.002), NOIR, 8, 5)
            with s.ici((nez[0] * h, nez[1] * h, sens * (e / 2 + 0.0004)), base=np.eye(3) if sens > 0 else rot((0, 1, 0), math.pi)):
                s.boule((0, 0, 0), (0.008, 0.006, 0.003), 0xE8A0A0, 7, 5)
                for m in (-1, 1):
                    for j in (-1, 0, 1):
                        s.tube([(m * 0.016, -0.004 + 0.006 * j, 0.001), (m * 0.062, 0.000 + 0.016 * j, 0.001)], 0.0013, CRAIE, 4, bouts=False)
            # Un trait de craie ou deux : le dos, les rayures.
            for j in range(3):
                if k in (2, 4, 5):
                    x0 = (0.02 + 0.16 * j) * h
                    y0 = (0.40 if k != 5 else 0.36 + 0.06 * j) * h
                    s.tube([(x0, y0, sens * (e / 2 + 0.0008)), (x0 + 0.03 * h, y0 + 0.06 * h, sens * (e / 2 + 0.0008)), (x0 + 0.02 * h, y0 + 0.13 * h, sens * (e / 2 + 0.0008))], 0.0024, clair(coul, 0.35), 4, bouts=False)
    return f


def _aire(c):
    return sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(c, c[1:] + c[:1])) / 2


# --- Mémé Asaphe : quatre cent soixante-cinq millions d'années, et toute sa tête ---------------------------------------------------------------------

def _dome(s, cx, cy, rx, ry, e, coul, segs=24, de=0.0, a=math.tau, z=0.0, nv=6, style=UNI):
    s.nappe(lambda u, v: np.array([cx + rx * math.cos(de + a * u) * math.cos(v * math.pi / 2), cy + ry * math.sin(de + a * u) * math.cos(v * math.pi / 2), z + e * math.sin(v * math.pi / 2)]), segs, nv, coul, style, carte=False)
    _dehors(s, lambda p: np.array([0.0, 0.0, 1.0]))


def asaphe_corps(s):
    """Son dos, dressé contre la dalle, tourné vers +z : la queue par terre, huit anneaux, et un châle. Le cou est à y = 2,02."""
    # La queue, en éventail, et ses côtes.
    _dome(s, 0, 0.92, 0.80, -0.84, 0.22, lambda u, v: BRONZE if int(u * 22) % 2 else mele(BRONZE, BRONZE_SOMBRE, 0.35), 44, 0.0, math.pi, z=0.02)
    loft(s, [(0, 0.98, 0.18), (0, 0.70, 0.24), (0, 0.40, 0.20), (0, 0.22, 0.12)], [0.27, 0.22, 0.13, 0.03], [0.12, 0.11, 0.08, 0.02], BRONZE_CLAIR, 16, 12)
    for k in range(5):
        y = 0.86 - 0.12 * k
        l = 0.24 - 0.035 * k
        s.tube(lisse([(-l, y - 0.02, 0.23 - 0.018 * k), (0, y + 0.015, 0.34 - 0.03 * k), (l, y - 0.02, 0.23 - 0.018 * k)], 9), 0.018, BRONZE_SOMBRE, 6)
    # Huit anneaux : une bosse au milieu, deux flancs qui retombent.
    for k in range(8):
        y = 1.00 + 0.135 * k
        l = 0.84 + 0.13 * math.sin(math.pi * (k + 1.5) / 9.5)
        c = mele(BRONZE, BRONZE_CLAIR, 0.12 + 0.18 * (k % 2))
        for m in (-1, 1):
            loft(s, [(m * 0.24, y + 0.015, 0.20), (m * 0.46, y + 0.030, 0.23), (m * 0.70, y + 0.005, 0.17), (m * l, y - 0.075, 0.05), (m * (l + 0.06), y - 0.14, -0.01)], [0.075, 0.078, 0.074, 0.050, 0.006], [0.060, 0.060, 0.052, 0.034, 0.006], c, 12, 14, cote=(0, 1, 0))
        loft(s, [(-0.29, y - 0.01, 0.17), (-0.20, y + 0.01, 0.29), (0, y + 0.025, 0.36), (0.20, y + 0.01, 0.29), (0.29, y - 0.01, 0.17)], [0.050, 0.078, 0.084, 0.078, 0.050], [0.040, 0.066, 0.070, 0.066, 0.040], BRONZE_CLAIR if k % 2 else mele(BRONZE_CLAIR, BRONZE, 0.35), 12, 14, cote=(0, 1, 0))
    # Le châle : mauve, à pois, noué devant depuis l'Ordovicien.
    def chale(u, v):
        x = (2 * u - 1)
        b = 0.20 + 0.52 * v
        y = 1.96 - 0.06 * x * x - (0.10 + 0.56 * (1 - abs(x)) ** 1.3) * v + 0.02 * math.sin(u * 26) * v
        z = 0.42 * math.cos(x * 1.25) ** 1.4 + 0.035 + 0.02 * math.sin(u * 26 + 1.0) * v
        return np.array([x * (0.62 + 0.42 * v), y, z])
    mauve = 0x9C6BB8
    s.nappe(chale, 44, 10, lambda u, v: 0xF4E6F4 if v > 0.93 else (clair(mauve, 0.45) if (int(u * 22) + int(v * 6)) % 3 == 0 and int(u * 44) % 2 and int(v * 12) % 2 else mauve), TISSU, carte=False)
    _dehors(s, lambda p: p - np.array([0.0, 1.6, -1.0]))
    for k in range(33):
        u = k / 32
        p = chale(u, 1.0)
        s.tube([p, p + np.array([0.0, -0.085, 0.004])], 0.0075, 0xF4E6F4, 4)
    # Une broche : un trilobite, tout petit. Son premier.
    with s.ici((0, 1.80, 0.490)):
        s.boule((0, 0, 0), (0.052, 0.070, 0.026), OR_VIF, 14, 9, OR)
        for k in range(4):
            s.tube([(-0.044, -0.034 + 0.020 * k, 0.012), (0, -0.030 + 0.020 * k, 0.030), (0.044, -0.034 + 0.020 * k, 0.012)], 0.0050, 0xB8862A, 5)


def asaphe_tete(s):
    """Sa tête : un grand bouclier rond, deux yeux qui en ont vu, des lunettes, une coiffe de dentelle. L'origine est au cou."""
    _dome(s, 0, -0.02, 1.03, 0.92, 0.32, lambda u, v: BRONZE_SOMBRE if v < 0.10 else mele(BRONZE, BRONZE_CLAIR, 0.55 * v), 48, 0.0, math.pi, nv=9)
    s.tube(lisse([(-1.03, -0.04, 0.01), (-0.60, -0.10, 0.13), (0, -0.09, 0.19), (0.60, -0.10, 0.13), (1.03, -0.04, 0.01)], 21), 0.042, BRONZE_SOMBRE, 8)
    for m in (-1, 1):                                                 # les pointes des joues
        loft(s, [(m * 0.93, 0.05, 0.06), (m * 1.00, -0.18, 0.05), (m * 1.00, -0.48, 0.01), (m * 0.96, -0.70, -0.02)], [0.10, 0.085, 0.05, 0.006], [0.07, 0.06, 0.035, 0.006], BRONZE, 12, 12)
        s.boule((m * 0.60, 0.07, 0.235), (0.135, 0.085, 0.035), 0xE8806A, 14, 7)        # du rose aux joues
    # Le front bombé, qui descend jusqu'au nez.
    loft(s, [(0, 0.135, 0.33), (0, 0.22, 0.38), (0, 0.42, 0.40), (0, 0.63, 0.33), (0, 0.80, 0.17)], [0.09, 0.165, 0.25, 0.27, 0.10], [0.06, 0.12, 0.13, 0.11, 0.04], BRONZE_CLAIR, 20, 20)
    # Un menton rond, où la bouche vient se poser (0, 0,005, 0,335).
    s.boule((0, 0.0, 0.225), (0.25, 0.135, 0.105), mele(BRONZE, BRONZE_CLAIR, 0.5), 20, 10)
    for k in range(3):                                                # trois rides : une par ère
        s.tube(lisse([(-0.19, 0.52 + 0.060 * k, 0.455 - 0.028 * k), (0, 0.545 + 0.060 * k, 0.492 - 0.030 * k), (0.19, 0.52 + 0.060 * k, 0.455 - 0.028 * k)], 9), 0.010, BRONZE_SOMBRE, 5)
    for m in (-1, 1):
        c = np.array([m * 0.40, 0.36, 0.33])
        s.boule(c, (0.205, 0.215, 0.150), 0xFBF4E2, 22, 14)
        s.boule(c + np.array([-m * 0.020, -0.010, 0.128]), (0.098, 0.112, 0.036), 0x2F9A94, 18, 9)
        s.boule(c + np.array([-m * 0.022, -0.012, 0.150]), (0.052, 0.064, 0.024), NOIR, 14, 8)
        s.boule(c + np.array([-m * 0.022 + 0.034, 0.030, 0.166]), (0.018, 0.021, 0.012), 0xFFFFFF, 8, 6, LUMIERE)
        # Les lunettes : l'or a suivi, la vue un peu moins.
        s.tube([(c[0] + 0.252 * math.cos(a), c[1] - 0.01 + 0.247 * math.sin(a), 0.470 - 0.02 * abs(math.cos(a))) for a in np.linspace(0, math.tau, 29)[:-1]], 0.019, OR_VIF, 7, OR, True)
        s.tube(lisse([(m * 0.65, 0.36, 0.445), (m * 0.86, 0.33, 0.27), (m * 0.99, 0.22, 0.05)], 9), 0.014, OR_VIF, 6, OR)
        s.tube(lisse([(m * 0.66, 0.31, 0.43), (m * 0.83, -0.08, 0.40), (m * 0.70, -0.30, 0.42)], 12), 0.0085, OR_VIF, 5, OR)      # la chaînette
        # Des sourcils blancs, comme deux brosses.
        loft(s, [(m * 0.20, 0.625, 0.46), (m * 0.36, 0.695, 0.45), (m * 0.55, 0.650, 0.38), (m * 0.64, 0.590, 0.33)], [0.020, 0.044, 0.038, 0.008], [0.018, 0.034, 0.030, 0.008], 0xF4F0EA, 10, 14, cote=(0, 1, 0))
    s.tube(lisse([(-0.155, 0.38, 0.485), (0, 0.425, 0.545), (0.155, 0.38, 0.485)], 9), 0.018, OR_VIF, 7, OR)
    # La coiffe : trois rangs de dentelle, et un ruban.
    s.nappe(lambda u, v: np.array([0.60 * math.cos(math.pi * u) * math.cos(v * 1.35), 0.70 + 0.12 * math.sin(math.pi * u) + 0.44 * math.sin(v * 1.35) * (0.45 + 0.55 * math.sin(math.pi * u)), 0.12 + 0.17 * math.sin(math.pi * u) * math.cos(v * 1.2)]), 30, 8, 0xFDFBF4, TISSU, carte=False)
    _dehors(s, lambda p: p - np.array([0.0, 0.7, -0.6]))
    for r in range(2):
        for k in range(21):
            a = math.pi * k / 20
            x, y, z = 0.63 * math.cos(a), 0.69 + (0.135 + 0.055 * r) * math.sin(a), 0.13 + (0.20 - 0.03 * r) * math.sin(a)
            s.boule((x, y + 0.02 * r, z), (0.047, 0.040, 0.026), 0xFFFFFF if (k + r) % 2 else 0xEDE6F2, 8, 5)
    s.tube(lisse([(-0.55, 0.78, 0.17), (-0.30, 0.90, 0.29), (0, 0.95, 0.33), (0.30, 0.90, 0.29), (0.55, 0.78, 0.17)], 17), 0.022, 0x9C6BB8, 7, TISSU)
    for m in (-1, 1):
        s.boule((m * 0.07, 0.975, 0.345), (0.075, 0.048, 0.026), 0x9C6BB8, 10, 7, TISSU)
    s.boule((0, 0.972, 0.365), 0.028, 0x7E4E9C, 8, 6, TISSU)


def asaphe_bouche(s):
    """Sa bouche, ouverte sur une dent. Le jeu l'aplatit quand elle se tait. L'origine est au milieu des lèvres."""
    s.boule((0, 0, 0), (0.105, 0.070, 0.022), 0x5A1E2E, 18, 9)
    s.tube([(0.105 * math.cos(a), 0.070 * math.sin(a), 0.010) for a in np.linspace(0, math.tau, 25)[:-1]], 0.017, 0xC84A5A, 7, UNI, True)
    s.boite((0.030, 0.045, 0.020), (0.034, 0.036, 0.012), 0xFBF4E2, biseau=0.004)


def _patte(s, m):
    """Une patte articulée et son aiguille. L'origine est à l'épaule ; elle sort de sous la carapace et revient devant."""
    pts = [(0, 0, 0), (m * 0.20, 0.05, 0.10), (m * 0.24, -0.02, 0.30), (m * 0.06, -0.05, 0.44)]
    s.tube(lisse(pts, 13), [0.040] * 4 + [0.035] * 4 + [0.028] * 3 + [0.022] * 2, 0xD89A5A, 8)
    for k in (4, 8):
        s.boule(lisse(pts, 13)[k], 0.045, BRONZE, 9, 6)
    s.boule((m * 0.05, -0.05, 0.45), 0.034, 0xD89A5A, 9, 6)
    s.tube([(m * 0.17, 0.10, 0.44), (-m * 0.16, -0.16, 0.50)], 0.0085, 0xB9C4D8, 6, METAL)
    s.boule((m * 0.17, 0.10, 0.44), 0.020, ROUGE if m > 0 else 0x2F9A94, 8, 6)


def asaphe_patte_g(s):
    _patte(s, -1)


def asaphe_patte_d(s):
    _patte(s, 1)


def asaphe_tricot(s):
    """L'écharpe. Elle l'a commencée avant les poissons. Elle descend de ses aiguilles, fait un tas, et s'en va vers les archives."""
    bandes = [0xD8503E, 0xF4E6C8, 0x2F9A94, 0xE8A83A, 0x6E5AA0, 0xF4E6C8]
    pts = [(0.0, 1.30, 0.74), (0.02, 0.90, 0.86), (0.05, 0.36, 0.92), (0.08, 0.10, 1.02), (0.30, 0.045, 1.22), (0.48, 0.05, 1.05), (0.20, 0.10, 0.98), (-0.25, 0.12, 1.08), (-0.45, 0.09, 1.32), (-0.05, 0.13, 1.42), (0.45, 0.09, 1.45), (0.85, 0.035, 1.55), (1.35, 0.03, 1.85), (1.75, 0.03, 2.45), (2.35, 0.03, 2.75), (3.05, 0.03, 2.65), (3.55, 0.03, 3.05)]
    p = lisse(pts, 110)
    d = _unit(np.gradient(p, axis=0))
    c = np.cross(d, np.array([0.0, 1.0, 0.0]))
    c[:22] = np.array([1.0, 0.0, 0.0])
    c = _unit(c)
    for k in range(1, len(c)):
        if (c[k] * c[k - 1]).sum() < 0:
            c[k] = -c[k]
    for k in range(18, 40):
        c[k] = _unit((c[k - 1] + c[k]))
    h = _unit(np.cross(c, d))
    e = 0.17
    def f(sens):
        def g(u, v):
            i = min(int(round(u * 109)), 109)
            return p[i] + c[i] * e * (2 * v - 1) + h[i] * 0.012 * sens
        return g
    for sens in (1, -1):
        s.nappe(f(sens), 109, 4, lambda u, v: bandes[int(u * 36) % 6], TISSU, carte=False)
        _dehors(s, lambda q: h[((q[:, None] - p[None]) ** 2).sum(2).argmin(1)] * sens)
    for m in (0, 1):
        s.tube([p[i] + c[i] * e * (2 * m - 1) for i in range(0, 110, 2)], 0.016, 0xF4E6C8, 5)
    for j in range(8):
        q = p[-1] + c[-1] * e * (2 * j / 7 - 1)
        s.tube([q, q + d[-1] * 0.13], 0.009, bandes[j % 6], 4)


OBJETS_DES_FONDS = {
    "draisine": draisine, "draisine_roues": draisine_roues, "draisine_balancier": draisine_balancier, "bassicot": bassicot, "barque": barque, "gaffe": gaffe,
    "reparton": reparton, "ardoise": ardoise, "ciseau": ciseau, "maillet": maillet, "marmite": marmite, "balancier": balancier, "seau_eponge": seau_eponge, "eponge": eponge,
    "quittance": quittance, "bouchon": bouchon, "planche": planche, "edmond_g": edmond_g, "edmond_d": edmond_d, "mineur_loin": mineur_loin, "mineur_bras": mineur_bras,
    "asaphe_corps": asaphe_corps, "asaphe_tete": asaphe_tete, "asaphe_bouche": asaphe_bouche, "asaphe_patte_g": asaphe_patte_g, "asaphe_patte_d": asaphe_patte_d, "asaphe_tricot": asaphe_tricot,
}
for _k in CHATS:
    OBJETS_DES_FONDS["chat_%d" % _k] = chat(_k)
