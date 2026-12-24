"""Les trésors du roi René (scripts/tresors.gd) : ce que rendent les huit coffres, et le coffre lui-même, qui parle.

Mêmes règles que les trouvailles (trouvailles.py) : posé à l'origine, au sol, tourné vers +z ; ce qui s'accroche au mur a son
dos en z = 0. « coffret » et « couvercle » vont ensemble : la charnière du couvercle est à son origine, le jeu l'ouvre en
tournant autour de x. « coffre_serrure » est le même, refermé, pour qui l'emporte chez soi."""
import math

import numpy as np

from atelier import *  # noqa: F401,F403
from meubles import *  # noqa: F401,F403
from trouvailles import studio

BLEU_ROI, OR_ROI, CUIR, BUIS = 0x2E4A8C, 0xE8B84A, 0x7A4E2E, 0xD9B06A
FER_VIEUX, BRONZE = 0x4A4C58, 0xB07A3E


def lys(s, x, y, z, h, coul=OR_ROI, epais=0.006, base=None):
    """Une fleur de lys découpée, haute de `h`, qui regarde vers +z."""
    b = np.eye(3) if base is None else np.asarray(base, float)
    demi = [(0.0, 0.50), (0.075, 0.33), (0.115, 0.16), (0.085, 0.00), (0.060, -0.055), (0.16, 0.055), (0.255, 0.13), (0.335, 0.075), (0.330, -0.03), (0.265, -0.06),
            (0.215, -0.02), (0.165, -0.115), (0.185, -0.14), (0.185, -0.20), (0.075, -0.20), (0.135, -0.33), (0.070, -0.42), (0.0, -0.50)]
    contour = [(a * h, c * h) for a, c in demi] + [(-a * h, c * h) for a, c in demi[-2:0:-1]]
    s.extruder(contour, np.array([x, y, z]), b @ np.array([1.0, 0, 0]), b @ np.array([0, 1.0, 0]), epais, coul, OR, dos=True)


# --- Ce que rendent les coffres -------------------------------------------------------------------------------------------

def maillet(s):
    """L'arceau, la boule, et le maillet posé dessus, comme après la partie."""
    for a in (-1, 1):
        s.tour((0.17 * a - 0.16, 0, 0), [(0.0, 0.0), (0.040, 0.0), (0.034, 0.012), (0.0, 0.018)], FER_VIEUX, 12, METAL)
    s.tube([(-0.16 + 0.17 * math.cos(t), 0.24 + 0.17 * math.sin(t), 0) if 0.0 < t < math.pi else (-0.16 + 0.17 * (1 if t <= 0 else -1), 0.24 * u, 0)
            for t, u in [(0.0, 0.0), (0.0, 0.5)] + [(math.pi * k / 14, 1) for k in range(1, 14)] + [(math.pi, 0.5), (math.pi, 0.0)]], 0.010, FER_VIEUX, 8, METAL)
    bas, haut = np.array([0.36, 0.085, 0.05]), np.array([-0.60, 0.560, 0.0])
    d = (haut - bas) / np.linalg.norm(haut - bas)
    s.tube([bas, bas + d * 0.45, haut], [0.0155, 0.0135, 0.0125], 0xB98A52, 10, BOIS)
    s.tube([haut - d * 0.26, haut - d * 0.01], 0.0185, 0xA8323A, 10, VELOURS)
    for k in range(5):
        s.tube([haut - d * (0.045 + 0.05 * k) + [0, 0.0, 0.019], haut - d * (0.070 + 0.05 * k) - [0, 0.0, 0.019]], 0.0035, OR_ROI, 5, OR)
    s.boule(haut + d * 0.012, 0.026, OR_ROI, 12, 8, OR)
    # La tête, un tonnelet de buis cerclé de fer, couché dans l'axe du jeu.
    couche = rot((1, 0, 0), math.pi / 2)
    s.tour(bas - [0, 0, 0.115], [(0.0, 0.0), (0.050, 0.002), (0.058, 0.03), (0.064, 0.115), (0.058, 0.20), (0.050, 0.228), (0.0, 0.230)], BUIS, 20, BOIS, base=couche)
    for z in (0.030, 0.186):
        s.tour(bas - [0, 0, 0.115], [(0.0595, z), (0.0645, z + 0.002), (0.0645, z + 0.016), (0.0595, z + 0.018)], FER_VIEUX, 20, METAL, base=couche)
    lys(s, bas[0], bas[1], bas[2] + 0.1165, 0.060, OR_ROI, 0.003)
    s.boule((-0.10, 0.052, 0.17), 0.052, 0xC24A3E, 18, 12)
    s.tour((-0.10, 0.052, 0.17), [(0.0525, -0.006), (0.0533, 0.0), (0.0525, 0.006)], 0xF6EBD0, 20, base=rot((0, 0, 1), 0.5))


def couronne_pliante(s):
    """Une couronne à charnières : huit plaques, dont deux ont déjà commencé à se replier. Sous elle, son étui."""
    s.boite((0, 0.028, 0), (0.36, 0.055, 0.30), CUIR, style=VELOURS, biseau=0.010, carte=True)
    s.boite((0, 0.058, 0), (0.33, 0.010, 0.27), BLEU_ROI, style=VELOURS)
    for a in (-1, 1):
        for b in (-1, 1):
            s.boite((0.170 * a, 0.028, 0.140 * b), (0.034, 0.060, 0.034), OR_ROI, style=OR, biseau=0.006)
    s.coussin((0, 0.078, 0), (0.235, 0.050, 0.215), 0x8C2B3A, 0.0, VELOURS, 3.0, 18, 8)
    r, n = 0.094, 8
    for k in range(n):
        a = math.tau * (k + 0.5) / n
        pli = {1: 0.55, 5: -0.42}.get(k, 0.0)          # celles-là se croient déjà en voyage
        c = np.array([r * math.sin(a), 0.128, r * math.cos(a)])
        with s.ici(c, a + pli):
            s.boite((0, 0, 0), (0.066, 0.058, 0.006), OR_ROI, style=OR, biseau=0.002, carte=True)
            for y in (-0.024, 0.024):
                s.boite((0, y, 0.004), (0.068, 0.007, 0.005), clair(OR_ROI, 0.25), style=OR, biseau=0.0)
            s.boule((0, 0, 0.005), (0.011, 0.011, 0.006), (0xC8323E, 0x3E7AC8, 0x3E9A6A)[k % 3], 10, 6)
            if k % 2 == 0:
                lys(s, 0, 0.066, -0.002, 0.074, OR_ROI, 0.005)
            else:
                s.boule((0, 0.040, 0), 0.0105, 0xFBF4E4, 8, 6)
        b = math.tau * k / n
        s.tube([(r * 1.075 * math.sin(b), 0.096, r * 1.075 * math.cos(b)), (r * 1.075 * math.sin(b), 0.160, r * 1.075 * math.cos(b))], 0.0062, BRONZE, 8, METAL)


def gobelet(s):
    """Vermeil, un peu cabossé d'un côté : il a servi."""
    s.tour((0, 0, 0), [(0.0, 0.0), (0.066, 0.0), (0.068, 0.010), (0.052, 0.022), (0.030, 0.034), (0.016, 0.052), (0.015, 0.080), (0.026, 0.090), (0.026, 0.100),
                       (0.015, 0.110), (0.016, 0.128), (0.034, 0.142), (0.056, 0.168), (0.066, 0.205), (0.070, 0.262), (0.0745, 0.270), (0.0725, 0.276)], OR_ROI, 28, OR)
    s.tour((0, 0, 0), [(0.0725, 0.276), (0.0665, 0.262), (0.062, 0.205), (0.050, 0.172), (0.0, 0.156)], 0xB98A3A, 28, OR)
    s.tour((0, 0.236, 0), [(0.0655, 0.0), (0.0, 0.0)], 0x6E1E2E, 24)              # il en reste un fond, forcément
    for k in range(6):
        a = math.tau * k / 6
        with s.ici((0.0665 * math.sin(a), 0.222, 0.0665 * math.cos(a)), a):
            lys(s, 0, 0, 0.0005, 0.040, 0xFFF0C0, 0.003)
    for k in range(12):
        a = math.tau * k / 12
        s.boule((0.0285 * math.sin(a), 0.095, 0.0285 * math.cos(a)), 0.0046, (0xC8323E, 0xFBF4E4)[k % 2], 6, 4)
    s.tour((0, 0, 0), [(0.0705, 0.252), (0.0720, 0.254), (0.0725, 0.260), (0.0712, 0.263)], clair(OR_ROI, 0.3), 28, OR)


def tonnelet(s):
    couche = rot((1, 0, 0), math.pi / 2)
    y, l = 0.255, 0.48
    prof = [(0.0, 0.004), (0.132, 0.004), (0.138, 0.0), (0.146, 0.0), (0.165, 0.10), (0.176, l / 2), (0.165, l - 0.10), (0.146, l), (0.138, l), (0.132, l - 0.004), (0.0, l - 0.004)]
    s.tour((0, y, -l / 2), prof, 0xA8743E, 26, BOIS, base=couche)
    for k in range(13):                          # les douves
        a = math.tau * k / 13
        u = np.array([math.cos(a), math.sin(a), 0])
        s.tube([(0, y, 0) + u * (np.interp(z, [p[1] for p in prof[3:8]], [p[0] for p in prof[3:8]]) + 0.0005) + [0, 0, z - l / 2] for z in np.linspace(0.004, l - 0.004, 9)], 0.0022, 0x5E3A22, 4)
    for z, r in ((0.030, 0.1535), (0.120, 0.1695), (0.340, 0.1695), (0.428, 0.1535)):
        s.tour((0, y, -l / 2), [(r - 0.004, z), (r + 0.004, z + 0.001), (r + 0.006, z + 0.011), (r + 0.004, z + 0.021), (r - 0.004, z + 0.022)], FER_VIEUX, 26, METAL, base=couche)
    # Son berceau.
    for z in (-0.15, 0.15):
        s.extruder([(-0.20, 0.0), (0.20, 0.0), (0.20, 0.05), (0.165, 0.16)] + [(0.172 * math.sin(t), y - 0.172 * math.cos(t)) for t in np.linspace(1.05, -1.05, 9)] + [(-0.165, 0.16), (-0.20, 0.05)],
                   (0, 0, z - 0.018), (1, 0, 0), (0, 1, 0), 0.036, 0x6E452C, BOIS, dos=True)
    for x in (-0.165, 0.165):
        s.boite((x, 0.035, 0), (0.030, 0.045, 0.30), 0x6E452C, style=BOIS, carte=True)
    # Le robinet, sa goutte, la bonde, et les armes du propriétaire.
    s.tube([(0, y - 0.095, l / 2), (0, y - 0.095, l / 2 + 0.075)], [0.017, 0.013], BUIS, 10, BOIS)
    s.tube([(0, y - 0.095, l / 2 + 0.055), (0, y - 0.135, l / 2 + 0.062)], [0.010, 0.008], BUIS, 8, BOIS)
    s.tube([(0, y - 0.095, l / 2 + 0.050), (0, y - 0.050, l / 2 + 0.050)], 0.0065, 0x8C5A30, 8, BOIS)
    s.boite((0, y - 0.046, l / 2 + 0.050), (0.046, 0.013, 0.013), 0x8C5A30, style=BOIS, biseau=0.004)
    s.boule((0, y - 0.152, l / 2 + 0.063), (0.0055, 0.008, 0.0055), 0x8C1E36, 8, 6)
    s.tour((0, y + 0.168, 0), [(0.0, 0.0), (0.026, 0.0), (0.022, 0.030), (0.0, 0.032)], 0xC9A06A, 12, BOIS)
    lys(s, 0, y + 0.045, l / 2 - 0.003, 0.120, OR_ROI, 0.004)


def malle_royale(s):
    """La malle du roi : bombée, semée de lys, avec tout ce qu'un voyageur du XVe siècle juge indispensable."""
    l, p, h = 0.96, 0.52, 0.34
    s.boite((0, 0.045 + h / 2, 0), (l, h, p), BLEU_ROI, style=VELOURS, sans="Y")
    bombe = [(p / 2 * math.cos(t), 0.045 + h + 0.150 * math.sin(t)) for t in np.linspace(0, math.pi, 15)]
    s.nappe(lambda a, b: np.array([l * (a - 0.5), 0.045 + h + 0.150 * math.sin(math.pi * b), p / 2 * math.cos(math.pi * b)]), 2, 16, BLEU_ROI, VELOURS, carte=False)
    for c in (-1, 1):
        s.poly([(-z * c, y) for z, y in bombe[::c]], (l / 2 * c, 0, 0), (0, 0, -c), (0, 1, 0), BLEU_ROI, VELOURS, carte=False)
    for x in (-l / 2 + 0.03, -0.17, 0.17, l / 2 - 0.03):       # des lattes, et des clous
        s.nappe(lambda a, b, x=x: np.array([x + 0.052 * (a - 0.5), 0.045 + h + 0.160 * math.sin(math.pi * b), (p / 2 + 0.010) * math.cos(math.pi * b)]), 1, 16, CUIR, BOIS, carte=False)
        for c in (-1, 1):
            s.boite((x, 0.045 + h / 2, c * (p / 2 + 0.005)), (0.052, h, 0.012), CUIR, style=BOIS, carte=True)
            for y in (0.10, 0.20, 0.30):
                s.boule((x, 0.045 + y, c * (p / 2 + 0.012)), (0.008, 0.008, 0.004), OR_ROI, 8, 4, OR)
    for y in (0.055, 0.045 + h):
        s.boite((0, y, 0), (l + 0.022, 0.026, p + 0.024), CUIR, style=BOIS)
    for x in (-0.33, 0.0, 0.33):
        if x:
            lys(s, x, 0.045 + h * 0.52, p / 2 + 0.002, 0.125, OR_ROI, 0.004)
    s.boite((0, 0.045 + h - 0.028, p / 2 + 0.018), (0.12, 0.135, 0.020), OR_ROI, style=OR)
    s.tour((0, 0.045 + h - 0.045, p / 2 + 0.0285), [(0.0, 0.0), (0.011, 0.0)][::-1], 0x2A2024, 12, base=rot((1, 0, 0), math.pi / 2))
    s.boite((0, 0.045 + h - 0.064, p / 2 + 0.0290), (0.009, 0.030, 0.002), 0x2A2024, biseau=0.0)
    for a in (-1, 1):
        s.tube([(a * (l / 2 + 0.012), 0.27, -0.09), (a * (l / 2 + 0.050), 0.215, -0.055), (a * (l / 2 + 0.050), 0.215, 0.055), (a * (l / 2 + 0.012), 0.27, 0.09)], 0.012, CUIR, 7, VELOURS)
        for b in (-1, 1):
            s.boule((a * (l / 2 - 0.05), 0.022, b * (p / 2 - 0.05)), (0.036, 0.024, 0.036), OR_ROI, 10, 6, OR)
    # Ce qui dépasse : une manche, et le bout d'un luth qui a refusé de rentrer.
    s.nappe(lambda a, b: np.array([-0.40 + 0.13 * a + 0.02 * math.sin(5 * b), 0.045 + h + 0.012 - 0.17 * b, p / 2 + 0.014 + 0.022 * math.sin(math.pi * a) + 0.012 * b]), 6, 6, 0xF2E6C8, TISSU, carte=False, envers=True)


def filet_papillons(s):
    """Au mur : le filet de travers, et trois papillons de papier qui n'ont rien à craindre."""
    a0 = np.array([-0.34, -0.50, 0.035])
    a1 = np.array([0.16, 0.20, 0.035])
    s.tube([a0, a1], [0.013, 0.011], BUIS, 9, BOIS)
    for k in range(3):
        s.tube([a0 + (a1 - a0) * (0.02 + 0.05 * k), a0 + (a1 - a0) * (0.045 + 0.05 * k)], 0.0155, (0x3E7A5A, 0xE8D9A8)[k % 2], 9, TISSU)
    d = (a1 - a0) / np.linalg.norm(a1 - a0)
    n = np.array([-d[1], d[0], 0])
    c, r = a1 + d * 0.165, 0.165
    s.tube([c + r * (math.cos(t) * d + math.sin(t) * n) + [0, 0, 0.012] for t in np.linspace(0, math.tau, 33)[:-1]], 0.0065, ACIER, 7, METAL, True)
    # La poche de gaze pend un peu, tirée par son propre poids.
    bas = np.array([0.03, -0.30, 0.055])

    def poche(u, v):
        t = u * math.tau
        bord = c + r * (math.cos(t) * d + math.sin(t) * n)
        q = (c + bas * v) + (bord - c) * (1.0 - v ** 1.8)
        q[2] = 0.020 + 0.060 * math.sin(math.pi * min(1.0, v * 1.15)) * (0.55 + 0.45 * math.sin(t))
        return q
    for envers in (False, True):
        s.nappe(poche, 26, 12, 0xDCE8D2, TISSU, carte=False, envers=envers)
    for k in range(13):
        s.tube([poche(k / 13.0, v) + [0, 0, 0.0015] for v in np.linspace(0, 0.97, 10)], 0.0012, 0x9AB48C, 3)
    for v in (0.2, 0.4, 0.6, 0.8):
        s.tube([poche(u, v) + [0, 0, 0.0015] for u in np.linspace(0, 1, 25)[:-1]], 0.0012, 0x9AB48C, 3, UNI, True)
    for x, y, t, coul in ((-0.26, 0.10, 0.4, 0xF0A23E), (-0.10, 0.33, -0.3, 0x4E86C8), (0.40, -0.28, 0.2, 0xE0566A)):
        with s.ici((x, y, 0.012), 0.0, rot((0, 0, 1), t)):
            for cote in (-1, 1):
                for ry, rx, dy in ((0.046, 0.040, 0.022), (0.032, 0.030, -0.026)):
                    b = rot((0, 1, 0), -0.40 * cote)
                    s.boule(np.array([cote * rx * 0.86, dy, 0.020]), (rx, ry, 0.0022), coul, 12, 6, base=b)
                    s.boule(np.array([cote * rx * 0.95, dy, 0.0235]), (rx * 0.42, ry * 0.42, 0.0022), clair(coul, 0.55), 8, 4, base=b)
            s.boule((0, 0, 0.008), (0.006, 0.040, 0.006), 0x2A2430, 8, 6)
            for cote in (-1, 1):
                s.tube([(0, 0.036, 0.010), (0.010 * cote, 0.058, 0.014), (0.020 * cote, 0.066, 0.014)], 0.0014, 0x2A2430, 3)


def coiffe(s):
    """La coiffe d'Anjou sur sa tête de bois : du lin, de la dentelle, et deux ailes prêtes à partir."""
    s.tour((0, 0, 0), [(0.0, 0.0), (0.088, 0.0), (0.090, 0.012), (0.060, 0.026), (0.028, 0.040), (0.026, 0.085), (0.034, 0.110)], NOYER, 20, BOIS)
    s.boule((0, 0.205, 0.0), (0.076, 0.105, 0.088), 0xE2BE8E, 20, 12, BOIS)
    for c in (-1, 1):                            # un visage à peine peint : deux traits et une bouche
        s.tube([(0.018 * c, 0.208, 0.083), (0.032 * c, 0.203, 0.079), (0.046 * c, 0.209, 0.071)], 0.0018, 0x4A3428, 4)
        s.boule((0.044 * c, 0.180, 0.070), (0.011, 0.007, 0.004), 0xE89A86, 8, 4)
    s.boule((0, 0.158, 0.079), (0.010, 0.0045, 0.004), 0xC8463A, 8, 4)
    lin, dentelle, ruban = 0xFBF8F0, 0xF4F0F6, 0x7FAAD4
    tour, bord = 2.05, 0.42                      # jusqu'où descend le bonnet de chaque côté, et où il s'arrête sur le front

    def tete(a, z, k=1.075):                     # sur la tête, à cet angle depuis le sommet, à cette avancée
        return np.array([0.076 * k * math.sin(a) * math.cos(z), 0.205 + 0.105 * k * math.cos(a) * math.cos(z), 0.088 * k * math.sin(z)])
    for envers in (False, True):
        s.nappe(lambda u, v: tete((u - 0.5) * 2 * tour, bord - (bord + 1.45) * v), 30, 12, lin, TISSU, carte=False, envers=envers)

    def tuyaute(u, v, long=0.050, plis=17):      # la dentelle, tuyautée au fer, tout autour du visage
        a = (u - 0.5) * 2 * tour
        q = tete(a, bord, 1.085)
        dehors = np.array([math.sin(a), math.cos(a), 0.0])
        return q + dehors * long * v + np.array([0, 0, 0.012 * v + 0.0085 * math.sin(u * plis * math.tau) * v])
    for envers in (False, True):
        s.nappe(tuyaute, 136, 3, dentelle, TISSU, carte=False, envers=envers)
        s.nappe(lambda u, v: tuyaute(u, v, 0.028, 23) + [0, 0, 0.007], 138, 2, lin, TISSU, carte=False, envers=envers)
    s.tube([tete((u - 0.5) * 2 * tour, bord, 1.10) for u in np.linspace(0, 1, 33)], 0.0052, ruban, 7, TISSU)
    # Le noeud sous le menton, et les deux barbes qui tombent dans le dos.
    for c in (-1, 1):
        s.tube([tete(c * tour, bord, 1.09), (0.045 * c, 0.105, 0.052), (0.006 * c, 0.092, 0.066)], 0.0050, ruban, 7, TISSU)
        s.boule((0.024 * c, 0.093, 0.071), (0.022, 0.013, 0.007), ruban, 12, 7, TISSU, rot((0, 0, 1), 0.35 * c))
        for envers in (False, True):
            s.nappe(lambda u, v, c=c: np.array([c * (0.004 + 0.018 * u + 0.016 * v), 0.088 - 0.062 * v, 0.074 + 0.004 * math.sin(7 * v)]), 3, 6, ruban, TISSU, carte=False, envers=envers)
            s.nappe(lambda u, v, c=c: np.array([c * (0.012 + 0.036 * u + 0.010 * v), 0.185 - 0.150 * v, -0.094 - 0.012 * math.sin(2.6 * v) + 0.003 * math.sin(11 * v + 4 * u)]), 4, 10, dentelle, TISSU, carte=False, envers=envers)
    s.boule((0, 0.092, 0.074), (0.008, 0.008, 0.007), ruban, 9, 6, TISSU)
    s.boule((0, 0.190, -0.096), (0.022, 0.015, 0.008), ruban, 12, 7, TISSU)


def hippopotame(s):
    """Un hippopotame de jardin, à sa taille à lui. On monte dessus ; il n'a jamais dit non."""
    peau, ventre = 0x8C93AE, 0xC4B2BC
    s.boule((0, 0.300, -0.10), (0.235, 0.205, 0.360), peau, 26, 16)
    s.boule((0, 0.225, -0.08), (0.200, 0.150, 0.310), ventre, 20, 10)
    for x in (-1, 1):
        for z in (-0.32, 0.12):
            s.tour((0.135 * x, 0, z), [(0.0, 0.0), (0.078, 0.0), (0.082, 0.030), (0.070, 0.080), (0.080, 0.200), (0.050, 0.26)], peau, 16)
            for k in (-1, 0, 1):
                s.boule((0.135 * x + 0.034 * k, 0.018, z + 0.074 - 0.010 * abs(k)), (0.016, 0.017, 0.012), 0xF2E6D8, 8, 5)
    # La tête : deux gros coussins, une bouche ouverte, deux dents qui ne se touchent pas.
    s.boule((0, 0.430, 0.280), (0.150, 0.135, 0.165), peau, 22, 14)
    s.boule((0, 0.420, 0.440), (0.158, 0.082, 0.120), clair(peau, 0.08), 22, 12)
    s.boule((0, 0.290, 0.400), (0.138, 0.050, 0.135), clair(peau, 0.05), 20, 10, base=rot((1, 0, 0), 0.22))
    s.boule((0, 0.330, 0.405), (0.118, 0.046, 0.115), 0xC85A6A, 18, 8)
    for c in (-1, 1):
        s.tour((0.072 * c, 0.318, 0.500), [(0.017, 0.0), (0.016, 0.034), (0.010, 0.048), (0.0, 0.052)], 0xFBF6EA, 10)
        s.boule((0.055 * c, 0.482, 0.505), (0.020, 0.014, 0.018), fonce(peau, 0.28), 10, 6)
        s.boule((0.082 * c, 0.545, 0.300), (0.040, 0.046, 0.040), peau, 12, 8)
        s.boule((0.090 * c, 0.555, 0.326), (0.027, 0.031, 0.020), 0xFBF9F4, 12, 8)
        s.boule((0.092 * c, 0.556, 0.342), (0.013, 0.018, 0.009), 0x241C2C, 10, 6)
        s.boule((0.088 * c, 0.564, 0.350), (0.0045, 0.005, 0.003), 0xFFFFFF, 6, 4)
        s.boule((0.118 * c, 0.545, 0.215), (0.034, 0.040, 0.020), peau, 10, 7, base=rot((0, 0, 1), -0.5 * c))
        s.boule((0.121 * c, 0.545, 0.224), (0.020, 0.026, 0.012), 0xD8A0A8, 8, 6, base=rot((0, 0, 1), -0.5 * c))
    s.tube([(0, 0.360, -0.440), (0, 0.330, -0.500), (0.030, 0.290, -0.520)], [0.022, 0.017, 0.010], peau, 8)
    # Une selle : on ne monte pas un hippopotame à cru, dit le roi.
    def dos(u, v, e=1.045):
        a, z = (u - 0.5) * 2.3, -0.17 + 0.27 * v
        k = e * math.sqrt(1.0 - (z / 0.360) ** 2)
        return np.array([0.235 * k * math.sin(a), 0.300 + 0.205 * k * math.cos(a), z - 0.10])
    s.nappe(dos, 20, 8, 0xA8323A, VELOURS, carte=False, envers=True)
    for v in (0.0, 1.0):
        s.tube([dos(u, v) for u in np.linspace(0, 1, 21)], 0.0085, OR_ROI, 6, OR)
    for u in (0.0, 1.0):
        s.tube([dos(u, v) for v in np.linspace(0, 1, 9)], 0.0085, OR_ROI, 6, OR)
        for v in np.linspace(0.08, 0.92, 7):
            s.tube([dos(u, v), dos(u, v) + [0, -0.045, 0]], [0.0055, 0.0075], clair(OR_ROI, 0.15), 6, TISSU)


# --- Le coffre et sa Serrure -------------------------------------------------------------------------------------------------

LARGE, PROF, HAUT = 0.60, 0.40, 0.27             # le corps du coffre
CHARNIERE = (0.0, HAUT, -PROF / 2)


def _ferrure(s, x, y0, y1, z, large=0.050):
    s.boite((x, (y0 + y1) / 2, z), (large, y1 - y0, 0.012), FER_VIEUX, style=METAL, biseau=0.003)
    for y in np.arange(y0 + 0.028, y1 - 0.01, 0.075):
        s.boule((x, y, z + math.copysign(0.007, z)), (0.0085, 0.0085, 0.005), clair(FER_VIEUX, 0.35), 8, 4, METAL)


def _corps(s):
    bois = 0x8A5530
    for k in range(3):                           # trois planches devant, trois derrière
        y = 0.030 + HAUT / 3 * (k + 0.5) - 0.012
        for c in (-1, 1):
            s.boite((0, y, c * (PROF / 2 - 0.012)), (LARGE, HAUT / 3 - 0.006, 0.024), (bois, fonce(bois, 0.10), clair(bois, 0.06))[k], style=BOIS, biseau=0.004, carte=True)
            s.boite((c * (LARGE / 2 - 0.012), y, 0), (0.024, HAUT / 3 - 0.006, PROF - 0.03), (clair(bois, 0.04), bois, fonce(bois, 0.08))[k], style=BOIS, biseau=0.004, carte=True)
    s.boite((0, 0.022, 0), (LARGE - 0.04, 0.020, PROF - 0.04), fonce(bois, 0.3), style=BOIS)
    for c in (-1, 1):
        for d in (-1, 1):
            s.boite((c * (LARGE / 2 - 0.018), 0.018, d * (PROF / 2 - 0.018)), (0.058, 0.040, 0.058), FER_VIEUX, style=METAL, biseau=0.008)
        for d in (-1, 1):
            _ferrure(s, 0.185 * c, 0.010, HAUT, d * (PROF / 2 + 0.004))
        s.tube([(c * (LARGE / 2 + 0.008), 0.185, -0.055), (c * (LARGE / 2 + 0.034), 0.145, -0.035), (c * (LARGE / 2 + 0.034), 0.145, 0.035), (c * (LARGE / 2 + 0.008), 0.185, 0.055)], 0.0085, FER_VIEUX, 7, METAL)
    # Le menton de La Serrure : une plaque de laiton, et le trou de la clé, qui lui sert surtout à soupirer.
    menton = [(0.105 * math.cos(t) * (1.0 if math.sin(t) > -0.2 else 0.93), 0.078 * math.sin(t)) for t in np.linspace(0, math.tau, 29)[:-1]]
    s.extruder([(x, min(y, 0.062)) for x, y in menton], (0, HAUT - 0.085, PROF / 2), (1, 0, 0), (0, 1, 0), 0.012, OR_ROI, OR)
    s.tour((0, HAUT - 0.080, PROF / 2 + 0.0125), [(0.0, 0.0), (0.017, 0.0)][::-1], 0x241A20, 16, base=rot((1, 0, 0), math.pi / 2))
    s.extruder([(-0.007, 0.0), (0.007, 0.0), (0.013, -0.040), (-0.013, -0.040)], (0, HAUT - 0.088, PROF / 2 + 0.0118), (1, 0, 0), (0, 1, 0), 0.0012, 0x241A20)
    for x in (-0.076, 0.076):
        s.boule((x, HAUT - 0.055, PROF / 2 + 0.013), (0.0075, 0.0075, 0.004), clair(OR_ROI, 0.4), 8, 4, OR)


def _couvercle(s):
    """La charnière est à l'origine ; le bord de devant est en z = PROF."""
    bois, r, bombe = 0x8A5530, PROF / 2 + 0.004, 0.115
    for k in range(5):
        def planche(u, v, k=k):
            t = math.pi * (k + 0.03 + 0.94 * v) / 5.0
            return np.array([(LARGE + 0.012) * (u - 0.5), 0.030 + bombe * math.sin(t), PROF / 2 + r * math.cos(t)])
        s.nappe(planche, 1, 4, (bois, clair(bois, 0.07), fonce(bois, 0.06), clair(bois, 0.03), bois)[k], BOIS, carte=False)
    s.nappe(lambda u, v: np.array([LARGE * (u - 0.5), 0.012 + 0.108 * math.sin(math.pi * v), PROF / 2 + (r - 0.012) * math.cos(math.pi * v)]), 1, 12, 0x8C2B3A, VELOURS, carte=False, envers=True)      # doublé de velours
    s.boite((0, 0.016, PROF - 0.006), (LARGE + 0.012, 0.030, 0.022), clair(bois, 0.05), style=BOIS, biseau=0.004)
    s.boite((0, 0.016, 0.006), (LARGE + 0.012, 0.030, 0.022), bois, style=BOIS, biseau=0.004)
    demi = [(r * math.cos(t), 0.030 + bombe * math.sin(t)) for t in np.linspace(0, math.pi, 13)]
    for c in (-1, 1):
        s.boite((c * (LARGE / 2 - 0.004), 0.016, PROF / 2), (0.022, 0.030, PROF - 0.02), bois, style=BOIS, biseau=0.004)
        contour = [(-a * c, b) for a, b in demi]
        s.extruder(contour, (c * (LARGE / 2 - 0.010), 0, PROF / 2), (0, 0, -c), (0, 1, 0), 0.014, fonce(bois, 0.05), BOIS, dos=True)
        s.nappe(lambda u, v, c=c: np.array([0.185 * c + 0.050 * (u - 0.5), 0.030 + (bombe + 0.008) * math.sin(math.pi * v), PROF / 2 + (r + 0.008) * math.cos(math.pi * v)]), 1, 14, FER_VIEUX, METAL, carte=False)
        for v in (0.14, 0.32, 0.5, 0.68, 0.86):
            s.boule((0.185 * c, 0.030 + (bombe + 0.010) * math.sin(math.pi * v), PROF / 2 + (r + 0.010) * math.cos(math.pi * v)), 0.0085, clair(FER_VIEUX, 0.35), 8, 5, METAL)
    # Son visage : deux gros rivets d'émail, des paupières lourdes, une moustache de fer et le nez d'un moraillon.
    face = rot((1, 0, 0), -0.42)
    for c in (-1, 1):
        o = np.array([0.080 * c, 0.092, PROF - 0.024])
        s.tour(o, [(0.0, -0.012), (0.054, -0.012), (0.055, 0.0), (0.046, 0.007), (0.0, 0.007)], OR_ROI, 22, OR, base=face @ rot((1, 0, 0), math.pi / 2))
        s.boule(o + face @ np.array([0, 0, 0.006]), (0.041, 0.041, 0.020), 0xFBF8F0, 18, 10)
        s.boule(o + face @ np.array([-0.010 * c, -0.004, 0.0235]), (0.0165, 0.0195, 0.0065), 0x241A28, 14, 8)
        s.boule(o + face @ np.array([-0.004 * c, 0.005, 0.0290]), (0.0050, 0.0055, 0.0030), 0xFFFFFF, 8, 5)

        def paupiere(u, v, o=o):                 # à demi baissée : elle attendait la fermeture
            a, t = math.pi * u, 0.10 + 1.02 * v
            return o + face @ np.array([0.0435 * math.cos(a) * math.sin(t + 0.45), 0.0435 * (0.34 + 0.70 * math.sin(a) * (1 - 0.42 * v)), 0.006 + 0.0235 * math.sin(t * 1.1) * (0.35 + 0.65 * math.sin(a))])
        s.nappe(paupiere, 16, 6, BRONZE, OR, carte=False)
        s.tube([o + face @ np.array([0.052 * k, 0.052 - 0.010 * (k * c + 0.4) ** 2 + 0.010 * k * c, 0.012]) for k in np.linspace(-1, 1, 7)], [0.004, 0.0065, 0.0075, 0.0080, 0.0075, 0.0065, 0.004], FER_VIEUX, 7, METAL)
        s.tube([(0.006 * c, 0.030, PROF + 0.016), (0.036 * c, 0.024, PROF + 0.022), (0.072 * c, 0.029, PROF + 0.018), (0.098 * c, 0.046, PROF + 0.010), (0.092 * c, 0.058, PROF + 0.010)], [0.0095, 0.0090, 0.0070, 0.0050, 0.0030], FER_VIEUX, 8, METAL)
    s.boite((0, 0.040, PROF + 0.006), (0.040, 0.082, 0.016), OR_ROI, style=OR, biseau=0.006)
    s.boule((0, 0.034, PROF + 0.018), (0.017, 0.022, 0.017), clair(OR_ROI, 0.15), 12, 8, OR)


def _dedans(s):
    """Ce qui reste au fond, en attendant : de quoi briller quand elle s'ouvre."""
    s.nappe(lambda u, v: np.array([(LARGE - 0.06) * (u - 0.5), 0.20 + 0.055 * math.sin(math.pi * u) * math.sin(math.pi * v) + 0.010 * math.sin(17 * u) * math.sin(13 * v), (PROF - 0.06) * (0.5 - v)]), 10, 8, 0xD9A53A, OR, carte=False)
    for k in range(46):
        x, z = (alea(k) - 0.5) * (LARGE - 0.12), (alea(k + 60) - 0.5) * (PROF - 0.11)
        y = 0.208 + 0.055 * math.sin(math.pi * (x / (LARGE - 0.06) + 0.5)) * math.sin(math.pi * (0.5 - z / (PROF - 0.06)))
        b = rot((1, 0, 0), (alea(k + 9) - 0.5) * 1.5) @ rot((0, 0, 1), (alea(k + 31) - 0.5) * 1.5)
        s.tour((x, y, z), [(0.0, -0.002), (0.019, -0.002), (0.019, 0.002), (0.0, 0.002)], (0xF0C860, 0xE2AE40, 0xF6DC8C)[k % 3], 12, OR, base=b)


def coffret(s):
    _corps(s)
    _dedans(s)


def couvercle(s):
    _couvercle(s)


def coffre_serrure(s):
    _corps(s)
    with s.ici(CHARNIERE):
        _couvercle(s)


def butte(s):
    """La terre remuée : une motte, trois pavés qu'on a poussés, et une herbe vexée."""
    terre = 0x8A5E3E

    def f(u, v):
        a, r = u * math.tau, 0.52 * v ** 0.8
        g = 1.0 + 0.10 * math.sin(3 * a + 0.6) + 0.06 * math.sin(7 * a)
        h = 0.165 * (1 - v ** 1.5) * (1.0 + 0.30 * v * math.sin(5 * a + 4 * v)) + 0.010 * math.sin(11 * a) * v * (1 - v)
        return np.array([r * g * math.cos(a), max(h, 0.004 * (1 - v)) + 0.002, r * g * 0.86 * math.sin(a)])
    s.nappe(f, 40, 12, terre, UNI, carte=False)
    for k in range(34):
        a, r = alea(k) * math.tau, 0.10 + 0.46 * alea(k + 40)
        t = 0.018 + 0.030 * alea(k + 80)
        h = 0.150 * max(0.0, 1 - r / 0.56)
        s.boule((r * math.cos(a), h + t * 0.30, r * 0.86 * math.sin(a)), (t * 1.2, t * 0.8, t), (terre, fonce(terre, 0.16), clair(terre, 0.10))[k % 3], 7, 5)
    for x, z, a, p in ((0.44, 0.20, 0.5, 0.35), (-0.46, 0.10, -0.7, -0.30), (0.12, -0.45, 0.2, 0.20)):
        s.boite((x, 0.055, z), (0.15, 0.085, 0.13), (0xA8A2A6, 0xB4ACA8, 0x9C98A4)[int(p > 0) + int(p > 0.3)], base=rot_y(a) @ rot((0, 0, 1), p), biseau=0.014)
    for k in range(9):
        a = k * 0.7
        feuille(s, (-0.16, 0.10, 0.10), (0.35 * math.cos(a), 1.0, 0.35 * math.sin(a)), 0.13 + 0.05 * alea(k), 0.012, (0x7EA84E, 0x92B85A, 0x6A9A48)[k % 3], 0.35)


OBJETS = {
    # nom : (modèle, hauteur, rayon) pour régler les lumières du studio
    "maillet": (maillet, 0.6, 0.5), "couronne_pliante": (couronne_pliante, 0.25, 0.2), "gobelet": (gobelet, 0.3, 0.1), "tonnelet": (tonnelet, 0.45, 0.3),
    "malle_royale": (malle_royale, 0.6, 0.6), "filet_papillons": (filet_papillons, 0.4, 0.5), "coiffe": (coiffe, 0.4, 0.2), "hippopotame": (hippopotame, 0.6, 0.5),
    "coffre_serrure": (coffre_serrure, 0.45, 0.4), "coffret": (coffret, 0.45, 0.4), "couvercle": (couvercle, 0.2, 0.4), "butte": (butte, 0.2, 0.6),
}


def fabrique(nom):
    fonction, h, r = OBJETS[nom]

    def f(s):
        s.seuil, s.coins = 0.05, True
        fonction(s)
        studio(s, h, r)
    return f


FINESSE = {"couronne_pliante": 140.0, "coffret": 60.0, "coffre_serrure": 60.0, "tonnelet": 60.0, "malle_royale": 40.0}      # points d'image par mètre
SALLES = {"t_" + nom: (fabrique(nom), FINESSE.get(nom, 34.0), dict(cible=0.60, cible_lampes=0.52, ao=0.62, ao_portee=0.35, teinte=0.25)) for nom in OBJETS}
