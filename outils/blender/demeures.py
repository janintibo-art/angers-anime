"""Le château vu du dedans : le Logis royal, la chapelle et la galerie des tentures (voir salles.py).
Ce sont des évocations : ni relevé des lieux, ni copie des œuvres."""
import math

from meubles import *  # noqa: F401,F403
from meubles import _unit

TUFFEAU, SCHISTE = 0xE9DDC4, 0x565064
ROUGE, AZUR, OR_ANCIEN = 0x7D2533, 0x2E4478, 0xC4A45E


def tenture_murale(s, a, b, bas, haut, graine, scenes, plis=0.018, tringle=True, style=TENTURE):
    """Une tenture pendue devant un mur, de a à b (x, z), qui gondole un peu. Elle regarde vers la droite du chemin… la salle."""
    a, b = np.array([a[0], 0, a[1]], float), np.array([b[0], 0, b[1]], float)
    d = _unit(b - a)
    n = np.cross(d, [0, 1, 0])
    long = float(np.linalg.norm(b - a))

    def f(x, y):
        creux = plis * (1.15 - 0.75 * y)
        o = 0.045 + creux * (math.sin(x * long * 2.1 + graine) + 0.5 * math.sin(x * long * 5.3 + 2.0 * graine))
        return a + d * x * long + n * o + np.array([0, bas + (haut - bas) * y - 0.012 * math.sin(x * long * 2.6) * (1 - y), 0])
    s.nappe(f, max(4, int(long / 0.22)), 4, (graine / 255.0, 0.0, 0.0), style, carte=True, taille=(long, haut - bas), uv=lambda x, y: (x * scenes, y))
    if tringle:
        s.tube([a + n * 0.05 + [0, haut + 0.02, 0], b + n * 0.05 + [0, haut + 0.02, 0]], 0.020, OR_ANCIEN, 6, OR)
        nb = max(2, int(long / 0.9))
        for k in range(nb + 1):
            p = a + d * (long * k / nb) + n * 0.05 + np.array([0, haut + 0.02, 0])
            if k in (0, nb):
                s.boule(p, 0.040, OR_ANCIEN, 8, 6, OR)
        for k in range(int(long / 0.045)):                           # la frange du bas
            p = a + d * (0.02 + 0.045 * k) + np.array([0, bas, 0])
            p = p + n * (0.045 + plis * 1.15 * (math.sin((0.02 + 0.045 * k) * 2.1 + graine) + 0.5 * math.sin((0.02 + 0.045 * k) * 5.3 + 2.0 * graine)))
            s.rect(p, d * 0.030, (0, -0.07, 0), 0xC9A860, UNI, carte=False)
            s.lots[-1]["t"] = s.lots[-1]["t"][:, ::-1]
            s.lots[-1]["n"] = -s.lots[-1]["n"]


def lis(s, o, u, v, k, coul=0xE0B955, epais=0.02):
    """Une fleur de lis en relief, haute de `k`."""
    pts = [(0.0, 1.0), (0.10, 0.80), (0.13, 0.62), (0.07, 0.42), (0.17, 0.50), (0.30, 0.60), (0.37, 0.48), (0.33, 0.35), (0.27, 0.42), (0.18, 0.36), (0.09, 0.30), (0.09, 0.24),
           (0.12, 0.24), (0.06, 0.12), (0.0, 0.0)]
    c = [(x * k, (y - 0.5) * k) for x, y in pts] + [(-x * k, (y - 0.5) * k) for x, y in reversed(pts[1:-1])]
    s.extruder(c, o, u, v, epais, coul, OR, carte=False)


def ecu(s, o, u, v, k, fond=AZUR, bord=ROUGE):
    """Les armes d'Anjou simplifiées : trois lis d'or sur azur, bordure rouge."""
    o, u, v = np.asarray(o, float), np.asarray(u, float), np.asarray(v, float)
    w = np.cross(u, v)
    forme = [(-0.42, 0.5), (0.42, 0.5), (0.42, 0.0), (0.36, -0.22), (0.22, -0.40), (0.0, -0.54), (-0.22, -0.40), (-0.36, -0.22), (-0.42, 0.0)]
    s.extruder([(a * k, b * k) for a, b in forme], o, u, v, 0.045, OR_ANCIEN, OR, carte=False)
    s.extruder([(a * k * 0.93, b * k * 0.93) for a, b in forme], o + w * 0.045, u, v, 0.008, bord, UNI, carte=False)
    s.extruder([(a * k * 0.78, b * k * 0.78) for a, b in forme], o + w * 0.053, u, v, 0.008, fond, UNI, carte=False)
    for a, b in ((-0.17, 0.20), (0.17, 0.20), (0.0, -0.16)):
        lis(s, o + w * 0.061 + u * a * k + v * b * k, u, v, 0.27 * k, epais=0.012)


def plafond_a_solives(s, x0, x1, z0, z1, h, pas=2.8, bois=0x5E3E28, depart=0.0):
    s.boite(((x0 + x1) / 2, h - 0.03, (z0 + z1) / 2), (x1 - x0, 0.06, z1 - z0), fonce(bois, 0.10), style=BOIS, sans="YxXzZ", carte=True)
    nb = int((z1 - z0) / 0.52)
    for k in range(nb):
        z = z0 + (z1 - z0) * (k + 0.5) / nb
        s.boite(((x0 + x1) / 2, h - 0.13, z), (x1 - x0, 0.15, 0.12), clair(bois, 0.10), style=BOIS, sans="YxX", biseau=0.0)
    x = x0 + pas / 2 + depart
    while x < x1:
        s.boite((x, h - 0.36, (z0 + z1) / 2), (0.32, 0.34, z1 - z0), bois, style=BOIS, sans="YzZ", biseau=0.03)
        for c in (-1, 1):                                             # un filet peint, rouge et or
            s.rect((x + c * 0.1615, h - 0.33, z0 if c < 0 else z1), (0, 0, (z1 - z0) * (1 if c < 0 else -1)), (0, 0.10, 0), 0x8C3A34, UNI)
            s.lots[-1]["ombre"] = False
        for z, v in ((z0, 1), (z1, -1)):                              # les corbeaux de pierre
            s.extruder([(0, 0), (0.42, 0), (0.42, -0.12), (0.26, -0.24), (0.10, -0.40), (0, -0.46)], (x - 0.16 if v > 0 else x + 0.16, h - 0.53, z), (0, 0, v), (0, 1, 0), 0.32 * (-1 if v > 0 else -1), TUFFEAU, UNI, dos=True, carte=False)
        x += pas


def coffre(s, x, z, l=1.5, h=0.74, p=0.70, angle=0.0, bois=0x5E3A24):
    """Un coffre sculpté : panneaux d'arcatures, ferrures, moraillon."""
    with s.ici((x, 0, z), angle):
        s.boite((0, 0.06, 0), (l + 0.04, 0.12, p + 0.04), fonce(bois, 0.25), style=BOIS)
        s.boite((0, (h - 0.06) / 2 + 0.05, 0), (l, h - 0.16, p), bois, style=BOIS)
        s.boite((0, h - 0.045, 0), (l + 0.07, 0.09, p + 0.07), clair(bois, 0.06), style=BOIS, biseau=0.025)
        nb = 4
        la = l / nb
        for k in range(nb):
            c = -l / 2 + (k + 0.5) * la
            r = la * 0.34
            arc = [(c - r, 0.17), (c + r, 0.17)] + baie_contour(c, 0.17, h - 0.17, 2 * r, 1)[2:]
            s.poly(arc, (0, 0, p / 2 + 0.004), (1, 0, 0), (0, 1, 0), fonce(bois, 0.42), BOIS, carte=False)
            s.tube([(a, b, p / 2 + 0.010) for a, b in arc[2:]] + [(c - r, 0.17, p / 2 + 0.010)], 0.012, clair(bois, 0.16), 5, BOIS)
            s.tour((c, h - 0.30, p / 2 + 0.004), [(0.045, 0.0), (0.030, 0.010), (0.0, 0.014)], clair(bois, 0.2), 8, BOIS, base=rot((1, 0, 0), math.pi / 2))
        for c in (-0.36, 0.36):
            s.boite((c * l, h * 0.55, p / 2 + 0.006), (0.05, h * 0.95, 0.012), FER, style=METAL, biseau=0.004)
            s.boite((c * l, h + 0.004, 0), (0.05, 0.012, p + 0.08), FER, style=METAL, biseau=0.004)
        s.boite((0, h - 0.13, p / 2 + 0.022), (0.13, 0.17, 0.03), OR_ANCIEN, style=OR, biseau=0.008)
        s.boite((0, h - 0.15, p / 2 + 0.039), (0.018, 0.04, 0.006), 0x1E1A20, biseau=0.0)
    s.solide((x, h / 2, z), (l, h, p), angle)


def coupe(s, x, y, z, coul=OR_ANCIEN, k=1.0, vin=0x5E1224, pierres=True):
    """Le gobelet du roi : pied à lobes, nœud, coupe évasée, cabochons ; du vin dedans."""
    s.tour((x, y, z), [(0.0, 0.0), (0.040 * k, 0.0), (0.042 * k, 0.006 * k), (0.034 * k, 0.012 * k), (0.015 * k, 0.022 * k), (0.009 * k, 0.040 * k), (0.016 * k, 0.050 * k), (0.018 * k, 0.056 * k), (0.009 * k, 0.066 * k),
                       (0.012 * k, 0.076 * k), (0.032 * k, 0.090 * k), (0.043 * k, 0.115 * k), (0.047 * k, 0.150 * k), (0.050 * k, 0.176 * k), (0.047 * k, 0.176 * k), (0.043 * k, 0.150 * k)], coul, 18, OR)
    s.tour((x, y, z), [(0.0445 * k, 0.158 * k), (0.0, 0.158 * k)], vin, 18, UNI)
    s.tube([(x + 0.0478 * k * math.cos(a), y + 0.155 * k, z + 0.0478 * k * math.sin(a)) for a in np.linspace(0, math.tau, 19)[:-1]], 0.0024 * k, clair(coul, 0.3), 4, OR, True)
    if pierres:
        for i in range(6):
            a = math.tau * i / 6
            s.boule((x + 0.0455 * k * math.cos(a), y + 0.128 * k, z + 0.0455 * k * math.sin(a)), 0.0065 * k, (0xB0203A, 0x2E5AA8, 0x2E8A5E)[i % 3], 7, 5, FAIENCE_BRILLANT)


FAIENCE_BRILLANT = METAL


def assiette(s, x, y, z, r=0.13, coul=0xC9CDD2, style=METAL):
    s.tour((x, y, z), [(0.0, 0.0), (r * 0.6, 0.0), (r, 0.016), (r * 0.99, 0.021), (r * 0.62, 0.007), (0.0, 0.006)], coul, 18, style)


def feu(s, x, z, vers=1.0, k=1.0):
    """Des bûches sur leurs chenets, les braises et les flammes."""
    for c in (-0.52, 0.52):
        s.tube([(x + c * k, 0.02, z + vers * 0.30 * k), (x + c * k, 0.16 * k, z + vers * 0.30 * k), (x + c * k, 0.46 * k, z + vers * 0.30 * k)], [0.030, 0.018, 0.016], FER, 6, METAL)
        s.boule((x + c * k, 0.50 * k, z + vers * 0.30 * k), 0.042 * k, OR_ANCIEN, 10, 7, OR)
        s.tube([(x + c * k, 0.15 * k, z + vers * 0.30 * k), (x + c * k, 0.15 * k, z - vers * 0.22 * k)], 0.016, FER, 5, METAL)
    for i, (dy, dz, a, r, l) in enumerate(((0.22, 0.10, 0.04, 0.085, 1.30), (0.21, -0.10, -0.05, 0.075, 1.20), (0.35, 0.0, 0.10, 0.070, 1.05), (0.10, 0.02, 0.0, 0.060, 0.9))):
        d = np.array([math.cos(a), 0.05 * (-1) ** i, math.sin(a)]) * l * k / 2
        c = np.array([x, dy * k, z + dz * k])
        s.tube([c - d, c - d * 0.3 + [0, 0.01, 0], c + d * 0.4, c + d], [r * k, r * 1.06 * k, r * 0.97 * k, r * 0.92 * k], 0x4A3024 if i != 3 else 0xE8602A, 9, BOIS if i != 3 else LUMIERE)
    for i in range(16):
        s.boule((x + (alea(i) - 0.5) * 0.9 * k, 0.045 * k, z + (alea(i + 9) - 0.5) * 0.42 * k), (0.045 * k, 0.03 * k, 0.045 * k), (0xF07A2C, 0xC9401E, 0x3A2620, 0xF6A83C)[i % 4], 6, 4, LUMIERE if i % 4 != 2 else UNI)
    for (dx, t) in ((-0.28, 0.30), (0.05, 0.42), (0.32, 0.27), (-0.08, 0.24), (0.20, 0.33)):
        s.flamme((x + dx * k, 0.24 * k, z + 0.03 * vers), t * k)


def logis(s):
    h = 5.6
    contour = [(0, 0), (31, 0), (31, 9), (0, 9)]
    fen = [(0, 3.5 + 4.2 * k, 1.35, 4.35, 1.5, 0) for k in range(5)] + [(0, 24.5 + 3.6 * k, 1.35, 4.15, 1.3, 0) for k in range(2)]
    coque(s, contour, h, TUFFEAU, 0xA27860, None, PIERRE, TOMETTES, baies=fen)
    s.fiche.update(milieu=4.5, soleil=[0.30, -0.74, 0.60], toujours_allume=True)
    bois, sombre = 0x6A4128, 0x4A2C1E
    plafond_a_solives(s, 0, 21.8, 0, 9, h)
    plafond_a_solives(s, 22.2, 31, 0, 9, h, 2.9)
    with sur_mur(s, contour, 0):
        for k, (_, m, bas, haut, l, _c) in enumerate(fen):
            fenetre(s, m, bas, haut, l, creux=0.42, bois=0xE4D6BC, pierre=0xF0E6D0, petits=(2, 3), appui=False, ciel=170.0, coul_ciel=0xD8E2F4, decale=0.8 * k, plomb=True)
            s.cadre((m - l / 2 - 0.18, bas - 0.10, 0.0), (l + 0.36, 0, 0), (0, haut - bas + 0.30, 0), 0.16, 0xF0E6D0, 0.07, UNI)
            for c in (-1, 1):                                        # le banc de pierre dans l'embrasure, et son coussin
                s.boite((m + c * (l / 2 - 0.02), 0.24, 0.22), (0.44, 0.48, 0.44), TUFFEAU)
                s.coussin((m + c * (l / 2 - 0.02), 0.52, 0.22), (0.42, 0.10, 0.42), (ROUGE, AZUR)[k % 2], n=5.0)
                s.solide((m + c * (l / 2 - 0.02), 0.27, 0.22), (0.44, 0.54, 0.44))
            for c in (0, 1):                                         # les rideaux, ouverts
                x0 = m - l / 2 - 0.42 if c == 0 else m + l / 2 + 0.02
                rideau(s, (x0, 0.13), (x0 + 0.40, 0.13), 0.05, haut + 0.30, ROUGE, 3, 0.045, ourlet=OR_ANCIEN)
            s.tube([(m - l / 2 - 0.55, haut + 0.33, 0.17), (m + l / 2 + 0.55, haut + 0.33, 0.17)], 0.022, OR_ANCIEN, 6, OR)
    s.soleil((0.30, -0.62, 0.72), 4.4, 0xFFDDA6)
    # Un soubassement de chêne sur le grand mur et les cloisons.
    with sur_mur(s, contour, 2):
        for x0, x1 in ((0.0, 8.6), (9.2, 11.4), (15.6, 31.0)):
            lambris(s, x0, x1, 1.15, bois)
    with sur_mur(s, contour, 1):
        lambris(s, 0, 9, 1.15, bois)
    with sur_mur(s, contour, 3):
        lambris(s, 0, 3.3, 1.15, bois)
        lambris(s, 5.7, 9, 1.15, bois)
    s.moulure([(0, 4.86, 0), (21.8, 4.86, 0)], [(0.0, -0.05), (0.05, -0.02), (0.06, 0.03), (0.0, 0.06)], 0xF0E6D0, UNI, -1.0)
    porte_chateau(s, 4.5)
    # La tenture du grand mur, et celle de la chambre.
    tenture_murale(s, (15.0, 9), (4.4, 9), 1.32, 4.05, 3, 4)
    tenture_murale(s, (30.6, 9), (24.8, 9), 1.30, 3.95, 8, 2)
    # La cheminée monumentale.
    cx, pierre = 17.5, 0xF0E4CC
    with s.ici((cx, 0, 9.0), math.pi):                               # x vers la gauche du mur, z vers la salle
        for c in (-1, 1):
            s.tour((c * 1.42, 0, 0.62), [(0.0, 0.0), (0.24, 0.0), (0.24, 0.10), (0.19, 0.16), (0.21, 0.20), (0.155, 0.26), (0.150, 1.62), (0.17, 1.66), (0.165, 1.70), (0.20, 1.80), (0.27, 1.95), (0.28, 2.02), (0.0, 2.02)], pierre, 14, UNI)
            for i in range(8):                                       # les feuilles du chapiteau
                a = math.tau * i / 8
                feuille(s, (c * 1.42 + 0.17 * math.cos(a), 1.70, 0.62 + 0.17 * math.sin(a)), (math.cos(a) * 0.5, 1.0, math.sin(a) * 0.5), 0.26, 0.12, 0xF6ECD8, -0.5)
            s.boite((c * 1.46, 1.0, 0.20), (0.42, 2.0, 0.44), pierre)
        s.boite((0, 0.05, 0.62), (3.6, 0.10, 1.25), 0xB9AE9C, style=DALLES)
        s.boite((0, 1.0, 0.03), (2.6, 2.0, 0.06), 0x3A2E2C, style=BRIQUE)
        s.boite((0, 2.20, 0.46), (3.85, 0.38, 0.94), pierre, biseau=0.03)
        s.moulure([(-1.95, 2.40, 0.0), (-1.95, 2.40, 0.95), (1.95, 2.40, 0.95), (1.95, 2.40, 0.0)], [(0.0, -0.10), (0.05, -0.05), (0.10, 0.0), (0.12, 0.07), (-0.10, 0.07)], clair(pierre, 0.2), UNI, 1.0, carte=False)
        hotte = [(-1.72, 2.46), (1.72, 2.46), (1.18, 5.0), (-1.18, 5.0)]
        s.nappe(lambda a, b: np.array([(-1.72 + 0.54 * b) + a * (3.44 - 1.08 * b), 2.46 + 2.60 * b, 0.86 - 0.40 * b]), 4, 4, pierre, PIERRE, carte=True)
        for c in (-1, 1):
            s.nappe(lambda a, b, c=c: np.array([c * (1.72 - 0.54 * b), 2.46 + 2.60 * b, (0.86 - 0.40 * b) * a]), 2, 4, fonce(pierre, 0.05), PIERRE, carte=True, envers=c < 0)
        u, v = np.array([1.0, 0, 0]), _unit(np.array([0, 2.60, -0.40]))
        ecu(s, np.array([0, 3.55, 0.70]), u, v, 1.15)
        for c in (-1, 1):
            lis(s, np.array([c * 0.95, 3.40, 0.725]), u, v, 0.55, 0xF6ECD8, 0.03)
        feu(s, 0, 0.42, 1.0, 1.05)
        for c, objet in ((-1.55, 0), (-0.75, 1), (0.8, 2), (1.5, 0)):          # sur le manteau
            if objet == 0:
                bougeoir(s, c, 2.475, 0.78, 0.13, 0.17, force=2.4)
            elif objet == 1:
                s.tour((c, 2.475, 0.72), [(0.0, 0.0), (0.06, 0.0), (0.05, 0.02), (0.09, 0.09), (0.08, 0.18), (0.035, 0.25), (0.045, 0.31), (0.0, 0.29)], 0x35567C, 14, POTERIE)
            else:
                coupe(s, c, 2.475, 0.74, k=1.3)
    s.solide((cx - 1.46, 1.0, 8.55), (0.62, 2.0, 0.92))
    s.solide((cx + 1.46, 1.0, 8.55), (0.62, 2.0, 0.92))
    s.solide((cx, 3.3, 8.5), (3.9, 2.4, 1.0))
    s.solide((cx, 0.35, 8.65), (2.4, 0.7, 0.55))
    s.lampe((cx, 0.62, 8.15), 170.0, 0xFF9440, 0.30, perso=1.5, portee=8.0)
    # La grande table du roi.
    x, z = 10.5, 4.5
    s.boite((x, 0.86, z), (6.6, 0.08, 1.36), bois, style=BOIS, biseau=0.015)
    for px in (7.95, 13.05):
        s.extruder([(-0.42, 0.0), (0.42, 0.0), (0.36, 0.10), (0.16, 0.16), (0.11, 0.42), (0.22, 0.62), (0.48, 0.74), (0.48, 0.82), (-0.48, 0.82), (-0.48, 0.74), (-0.22, 0.62), (-0.11, 0.42), (-0.16, 0.16), (-0.36, 0.10)],
                   (px - 0.09, 0, z), (0, 0, -1), (0, 1, 0), 0.18, sombre, BOIS, dos=True, carte=False)
    s.boite((x, 0.30, z), (5.0, 0.12, 0.10), sombre, style=BOIS)
    s.solide((x, 0.44, z), (6.6, 0.90, 1.36))
    s.nappe(lambda a, b: np.array([7.05 + 6.9 * a, min(0.905, 0.905 - max(0.0, abs(a - 0.5) * 6.9 - 3.33) * 2.2) + 0.002, z + 0.34 - 0.68 * b]), 40, 2, 0x8C2C3A, TISSU, carte=True)      # le chemin de table
    for c in (0.31, -0.31):
        s.nappe(lambda a, b, c=c: np.array([7.05 + 6.9 * a, min(0.907, 0.907 - max(0.0, abs(a - 0.5) * 6.9 - 3.33) * 2.2) + 0.003, z + c + 0.02 - 0.04 * b]), 40, 1, 0xD8B45C, UNI, carte=False)
    for k in range(5):
        for c in (-1, 1):
            px, pz = 8.0 + 1.22 * k, z + c * 0.47
            assiette(s, px, 0.90, pz, 0.125)
            coupe(s, px + 0.22, 0.90, pz - c * 0.10, (OR_ANCIEN, 0xC9CDD2)[(k + (c > 0)) % 2], 0.95, pierres=(k + (c > 0)) % 2 == 0)
            s.boite((px - 0.19, 0.905, pz), (0.018, 0.006, 0.20), 0xC9CDD2, style=METAL, biseau=0.0)
            if (k + c) % 3 == 0:
                s.boule((px, 0.935, pz), (0.07, 0.045, 0.06), 0xB97A3C, 9, 6, PAIN)
    for px in (9.2, 11.9):                                           # deux candélabres à trois branches
        s.tour((px, 0.91, z), [(0.0, 0.0), (0.10, 0.0), (0.09, 0.02), (0.03, 0.04), (0.018, 0.14), (0.032, 0.18), (0.016, 0.22), (0.014, 0.36), (0.030, 0.38), (0.0, 0.39)], OR_ANCIEN, 14, OR)
        for c in (-1, 0, 1):
            if c:
                s.tube([(px, 1.17, z), (px + 0.07 * c, 1.13, z), (px + 0.15 * c, 1.16, z), (px + 0.17 * c, 1.24, z)], 0.009, OR_ANCIEN, 6, OR)
                s.tour((px + 0.17 * c, 1.235, z), [(0.008, 0.0), (0.030, 0.012), (0.030, 0.02), (0.0, 0.02)], OR_ANCIEN, 10, OR)
            bougie(s, px + 0.17 * c, 1.30 if c == 0 else 1.25, z, 0.17, 0.015, lumiere=False)
        s.lampe((px, 1.56, z), 13.0, 0xFFB45E, 0.12, perso=0.35, portee=4.5)
    s.tour((10.5, 0.91, z), [(0.0, 0.0), (0.09, 0.0), (0.07, 0.03), (0.05, 0.05), (0.17, 0.11), (0.24, 0.17), (0.235, 0.175), (0.0, 0.10)], OR_ANCIEN, 18, OR)          # la coupe de fruits
    for i in range(12):
        a, r = 2.4 * i, 0.055 * math.sqrt(i)
        s.boule((10.5 + r * math.cos(a), 1.12 - 0.12 * r + 0.02 * (i < 3), z + r * math.sin(a)), 0.044, (0xB52B30, 0xD9A83A, 0x7A9A3E, 0x7B2F4E)[i % 4], 9, 6)
    s.tour((11.35, 0.90, z + 0.12), [(0.0, 0.0), (0.06, 0.0), (0.10, 0.08), (0.10, 0.16), (0.05, 0.24), (0.045, 0.31), (0.06, 0.34), (0.05, 0.34), (0.0, 0.26)], 0xC9CDD2, 14, METAL)       # le pichet
    s.tube([(11.44, 1.05, z + 0.12), (11.52, 1.08, z + 0.12), (11.52, 1.17, z + 0.12), (11.41, 1.21, z + 0.12)], 0.011, 0xC9CDD2, 6, METAL)
    for c in (-1, 1):                                                # les bancs et leurs coussins
        zb = z + c * 1.18
        s.boite((x, 0.46, zb), (6.0, 0.07, 0.42), bois, style=BOIS)
        for px in (8.0, 10.5, 13.0):
            s.extruder([(-0.18, 0), (-0.10, 0), (0.0, 0.10), (0.10, 0), (0.18, 0), (0.15, 0.42), (-0.15, 0.42)], (px - 0.05, 0, zb), (0, 0, -1), (0, 1, 0), 0.10, sombre, BOIS, dos=True, carte=False)
        for k in range(4):
            s.coussin((8.3 + 1.47 * k, 0.525, zb), (1.05, 0.08, 0.38), (ROUGE, 0x2E4A6E)[k % 2], n=6.0)
        s.solide((x, 0.27, zb), (6.0, 0.55, 0.42))
    # Le siège d'honneur, haut dossier sculpté, velours rouge.
    with s.ici((14.75, 0, z), -math.pi / 2):                         # il regarde vers -x : la table
        for a in (-0.33, 0.33):
            pied_tourne(s, a, 0, 0.30, 0.46, 0.040, sombre)
            s.boite((a, 0.95, -0.30), (0.085, 1.90, 0.085), bois, style=BOIS)
            s.tour((a, 1.90, -0.30), [(0.045, 0.0), (0.055, 0.02), (0.030, 0.05), (0.045, 0.10), (0.020, 0.16), (0.0, 0.18)], OR_ANCIEN, 10, OR)
            s.tube([(a, 0.78, -0.28), (a, 0.80, 0.10), (a, 0.77, 0.30), (a, 0.70, 0.36)], [0.036, 0.040, 0.044, 0.030], bois, 8, BOIS)
            s.tube([(a, 0.46, 0.28), (a, 0.76, 0.28)], 0.030, bois, 7, BOIS)
        s.boite((0, 0.45, 0.0), (0.76, 0.10, 0.70), bois, style=BOIS)
        s.coussin((0, 0.545, 0.02), (0.68, 0.14, 0.64), 0x9A2636, n=4.5)
        s.boite((0, 1.16, -0.30), (0.60, 1.26, 0.05), sombre, style=BOIS)
        s.coussin((0, 1.12, -0.262), (0.54, 0.98, 0.09), 0x9A2636, n=6.0)
        s.extruder([(-0.36, 0.0), (0.36, 0.0), (0.36, 0.08), (0.20, 0.13), (0.10, 0.27), (0.0, 0.33), (-0.10, 0.27), (-0.20, 0.13), (-0.36, 0.08)], (0, 1.78, -0.335), (1, 0, 0), (0, 1, 0), 0.07, bois, BOIS, dos=True, carte=False)
        lis(s, (0, 1.93, -0.265), (1, 0, 0), (0, 1, 0), 0.18, epais=0.012)
    s.solide((14.8, 0.95, z), (0.75, 1.9, 0.80))
    # Coffres, tapis, couronnes de lumière.
    coffre(s, 3.6, 8.42, 1.5, angle=math.pi)
    coffre(s, 6.1, 8.42, 1.5, angle=math.pi)
    s.tour((6.1, 0.74, 8.46), [(0.0, 0.0), (0.07, 0.0), (0.06, 0.02), (0.11, 0.12), (0.10, 0.22), (0.045, 0.30), (0.06, 0.38), (0.0, 0.35)], 0x3E6E86, 14, POTERIE)
    bougeoir(s, 3.25, 0.74, 8.42, 0.14, 0.20)
    for k in range(3):
        livre(s, 3.85, 0.74 + 0.05 * k, 8.40, 0.3 * k - 0.2, (0x7E2B33, 0x35567C, 0x5A6B3E)[k], (0.24, 0.05, 0.32))
    tapis(s, 17.5, 6.15, 4.4, 2.4, 0x7E2B33, 0xD8B45C)
    lustre_couronne(s, 5.4, 3.55, 4.5, h - 0.5, 0.72, 10, 4.2, perso=0.6)
    lustre_couronne(s, 18.4, 3.75, 3.1, h - 0.5, 0.60, 8, 4.0, perso=0.6)
    for px in (2.0, 20.6):                                            # torchères
        zt = 8.55 if px < 5 else 0.62
        s.tour((px, 0, zt), [(0.0, 0.0), (0.17, 0.0), (0.15, 0.03), (0.03, 0.07), (0.020, 0.20), (0.035, 0.75), (0.020, 0.80), (0.018, 1.45), (0.075, 1.52), (0.08, 1.54), (0.0, 1.54)], FER, 10, METAL)
        bougie(s, px, 1.54, zt, 0.24, 0.028, force=6.0, perso=0.3)
        s.colonne_solide(px, 0, zt, 0.16, 1.6)
    # La cloison et son passage en arc.
    c = [(0, 0), (3.15, 0)] + [(3.15, 2.5)] + [(4.3 + 1.15 * math.cos(a), 2.5 + 0.95 * math.sin(a)) for a in np.linspace(math.pi, 0, 13)][1:-1] + [(5.45, 2.5), (5.45, 0), (9, 0), (9, h), (0, h)]
    s.extruder(c, (22.175, 0, 0), (0, 0, 1), (0, 1, 0), 0.35, TUFFEAU, PIERRE, tranche=0xF0E6D0, dos=True)
    for xx, sens in ((21.82, -1), (22.18, 1)):
        arc = [(xx, 0.0, 3.15), (xx, 2.5, 3.15)] + [(xx, 2.5 + 0.95 * math.sin(a), 4.3 - 1.15 * math.cos(a)) for a in np.linspace(0, math.pi, 13)[1:-1]] + [(xx, 2.5, 5.45), (xx, 0.0, 5.45)]
        s.tube(arc, 0.07, 0xF6ECD8, 7, UNI)
    s.solide((22.0, h / 2, 1.575), (0.35, h, 3.15))
    s.solide((22.0, h / 2, 7.225), (0.35, h, 3.55))
    s.solide((22.0, 4.5, 4.3), (0.35, 2.1, 2.3))
    for c in (0, 1):                                                  # portière de velours, relevée
        a, b = ((22.42, 3.05), (22.42, 4.05)) if c == 0 else ((22.42, 4.55), (22.42, 5.55))
        rideau(s, b, a, 0.05, 3.5, 0x35466E, 5, 0.05, embrasse=(1.25, 1 - c, 0.36), ourlet=OR_ANCIEN)
        rideau(s, a, b, 0.05, 3.5, 0x35466E, 5, 0.05, embrasse=(1.25, c, 0.36))
    s.tube([(22.45, 3.52, 2.95), (22.45, 3.52, 5.65)], 0.022, OR_ANCIEN, 6, OR)
    chambre(s, bois, sombre)


def chambre(s, bois, sombre):
    # Le lit à baldaquin : tête contre le mur du fond.
    x, z = 28.6, 5.5
    s.boite((x, 0.32, z), (2.5, 0.34, 2.0), sombre, style=BOIS)
    s.coussin((x, 0.62, z), (2.44, 0.36, 1.94), 0xF1E8D6, 0.0, TISSU, 8.0, 14, 6)
    s.nappe(lambda a, b: np.array([27.30 + 1.62 * a, 0.80 + 0.028 * math.sin(a * 9 + b * 4) * 0.4 - max(0.0, abs(b - 0.5) * 2.44 - 0.99) * 1.9 - 0.34 * max(0.0, 0.05 - a) * 14, z + 1.18 - 2.36 * b]), 14, 16, 0x9A2C3A, VELOURS, carte=False)
    s.nappe(lambda a, b: np.array([28.72 + 0.30 * a, 0.835 + 0.02 * math.sin(a * 3), z + 1.02 - 2.04 * b]), 3, 10, 0xE8C77C, TISSU, carte=False)
    for c in (-0.45, 0.45):
        s.coussin((29.42, 0.90, z + c), (0.44, 0.20, 0.74), 0xFBF6EA, 0.0, TISSU, 3.6)
    s.boite((29.92, 1.30, z), (0.10, 1.90, 2.06), bois, style=BOIS)
    s.cadre((29.86, 0.95, z - 0.80), (0, 0, 1.60), (0, 1.05, 0), 0.09, clair(bois, 0.1), 0.04, BOIS)
    ecu(s, (29.86, 1.50, z), (0, 0, 1), (0, 1, 0), 0.62)
    for a in (27.40, 29.80):
        for b in (-1, 1):
            s.tour((a, 0, z + b * 1.0), [(0.0, 0.0), (0.07, 0.0), (0.075, 0.12), (0.045, 0.20), (0.055, 0.50), (0.035, 0.62), (0.050, 0.90), (0.034, 1.10), (0.036, 2.55), (0.060, 2.62), (0.0, 2.64)], sombre, 10, BOIS)
    s.boite((x, 2.72, z), (2.62, 0.14, 2.18), bois, style=BOIS)
    s.rect((27.35, 2.645, z - 1.03), (2.50, 0, 0), (0, 0, 2.06), 0x35466E, TISSU)
    coins = [(27.30, z - 1.08), (29.90, z - 1.08), (29.90, z + 1.08), (27.30, z + 1.08)]
    for k in range(4):                                                # la pente du ciel de lit
        a, b = coins[k], coins[(k + 1) % 4]
        rideau(s, b, a, 2.34, 2.68, 0x9A2C3A, 12 if k % 2 == 0 else 10, 0.022, ourlet=OR_ANCIEN, nv=2)
    for (a, b, cote) in (((27.34, z - 1.06), (27.98, z - 1.06), 1), ((29.16, z - 1.06), (29.80, z - 1.06), 0), ((27.34, z + 1.06), (27.98, z + 1.06), 1), ((29.16, z + 1.06), (29.80, z + 1.06), 0)):
        dehors = z - 1.06 == a[1]
        rideau(s, *((b, a) if dehors else (a, b)), 0.08, 2.60, 0x9A2C3A, 4, 0.045, embrasse=(1.15, (cote if not dehors else 1 - cote) ^ 1, 0.5))
    s.solide((x, 0.5, z), (2.5, 1.0, 2.0))
    s.solide((29.92, 1.3, z), (0.16, 2.6, 2.1))
    for a in (27.40,):
        for b in (-1, 1):
            s.colonne_solide(a, 0, z + b, 0.08, 2.6)
    tapis(s, 25.9, 5.3, 1.9, 2.8, 0x35466E, 0xD8B45C)
    coffre(s, 24.0, 8.40, 1.4, angle=math.pi)
    bougeoir(s, 23.6, 0.74, 8.42, 0.14, 0.20, force=5.0, perso=0.35)
    # Le prie-Dieu devant sa petite niche, et le lutrin du roi peintre.
    with s.ici((30.3, 0, 1.5), -math.pi / 2):
        s.boite((0, 0.09, 0.22), (0.66, 0.18, 0.44), bois, style=BOIS)
        s.coussin((0, 0.21, 0.24), (0.58, 0.09, 0.36), ROUGE, n=5.0)
        s.boite((0, 0.48, -0.06), (0.62, 0.88, 0.22), bois, style=BOIS)
        s.cadre((-0.22, 0.24, 0.05), (0.44, 0, 0), (0, 0.52, 0), 0.05, clair(bois, 0.1), 0.02, BOIS)
        s.boite((0, 0.97, 0.02), (0.72, 0.04, 0.40), clair(bois, 0.06), base=rot((1, 0, 0), 0.30), style=BOIS)
        for c in (-1, 1):
            s.nappe(lambda a, b, c=c: np.array([c * 0.17 * a, 1.012 - 0.31 * (0.13 - 0.24 * b) + 0.018 * math.sin(a * 2.6), 0.13 - 0.24 * b]), 5, 1, 0xF6EEDC, UNI, carte=False, envers=c < 0)
    s.solide((30.3, 0.5, 1.5), (0.7, 1.0, 0.75))
    with s.ici((23.9, 0, 1.55), 0.75):                                # le chevalet : un portrait inachevé de Pixel, évidemment
        for a in (-1, 1):
            s.tube([(a * 0.36, 0, 0.16), (a * 0.06, 1.95, -0.06)], 0.022, 0x9A6A3E, 6, BOIS)
        s.tube([(0, 0, -0.55), (0, 1.85, -0.05)], 0.020, 0x9A6A3E, 6, BOIS)
        b = rot((1, 0, 0), -0.11)
        s.boite((0, 0.80, 0.11), (0.80, 0.045, 0.09), 0x9A6A3E, style=BOIS)
        s.boite((0, 1.24, 0.075), (0.74, 0.88, 0.03), 0xF4ECDA, base=b, style=TISSU)
        cn = lambda u, v, w=0.018: np.array([0, 1.24, 0.075]) + b @ np.array([u, v, w])
        fond = [(-0.33, -0.40), (0.33, -0.40), (0.33, 0.40), (-0.33, 0.40)]
        s.poly([(a, c) for a, c in fond], cn(0, 0, 0.0165), b @ [1, 0, 0], b @ [0, 1, 0], 0xE6D3A6, UNI, carte=False)
        s.boule(cn(0.0, -0.10), (0.17, 0.20, 0.006), 0x8E94A8, 16, 8, base=b)
        s.boule(cn(-0.02, 0.14, 0.021), (0.095, 0.095, 0.006), 0x7A8198, 14, 8, base=b)
        s.boule(cn(-0.05, 0.16, 0.027), (0.030, 0.030, 0.004), 0xF2A03A, 10, 6, base=b)
        s.boule(cn(-0.05, 0.16, 0.031), (0.013, 0.013, 0.003), 0x1E1A20, 8, 5, base=b)
        s.extruder([(-0.09, 0.02), (-0.09, -0.03), (-0.19, -0.02)], cn(0.0, 0.14, 0.018), b @ [1, 0, 0], b @ [0, 1, 0], 0.006, 0xE0A040, carte=False)
        s.extruder([(-0.07, 0.0), (0.07, 0.0), (0.09, 0.09), (0.035, 0.05), (0.0, 0.10), (-0.035, 0.05), (-0.09, 0.09)], cn(-0.02, 0.225, 0.018), b @ [1, 0, 0], b @ [0, 1, 0], 0.006, 0xD8B45C, OR, carte=False)
    s.solide((23.9, 0.9, 1.55), (0.7, 1.8, 0.5), 0.75)
    # Une petite table, une aiguière, une veilleuse.
    gueridon(s, 26.3, 7.9, 0.34, 0.74, bois, sombre, BOIS)
    bougeoir(s, 26.2, 0.74, 7.95, 0.12, 0.20, force=6.0, perso=0.4)
    livre(s, 26.45, 0.74, 7.8, 0.5, 0x7E2B33, (0.18, 0.04, 0.25))
    lustre_couronne(s, 25.4, 3.6, 3.6, 5.1, 0.52, 7, 4.0, perso=0.5)


def gueridon_prologue(s):
    """Le guéridon de Gaspard, vu de tout près : le guignolet, ses cerises et l'étiquette à la belladone (un dessin, rien de plus)."""
    s.fiche.update(milieu=0.0, contour=[], hauteur=1.0)
    s.tour((0, 0, 0), [(0.0, 0.905), (0.350, 0.905), (0.362, 0.915), (0.362, 0.930), (0.350, 0.940), (0.0, 0.940)][::1], 0x6A4128, 28, BOIS)
    s.tour((0, 0, 0), [(0.0, 0.0), (0.17, 0.0), (0.16, 0.03), (0.05, 0.07), (0.032, 0.14), (0.055, 0.30), (0.030, 0.42), (0.045, 0.52), (0.030, 0.62), (0.036, 0.80), (0.10, 0.90)], 0x4A2C1E, 14, BOIS)
    for k in range(3):
        a = math.tau * k / 3 + 0.5
        c, si = math.cos(a), math.sin(a)
        s.tube([(0.03 * c, 0.20, 0.03 * si), (0.16 * c, 0.17, 0.16 * si), (0.27 * c, 0.05, 0.27 * si), (0.33 * c, 0.02, 0.33 * si)], [0.030, 0.027, 0.022, 0.028], 0x4A2C1E, 8, BOIS)
    # Un napperon de lin, brodé d'or.
    s.tour((0, 0.9405, 0), [(0.300, 0.0), (0.298, 0.002), (0.0, 0.0025)], 0xEFE4CC, 32, TISSU)
    s.tube([(0.292 * math.cos(a), 0.9430, 0.292 * math.sin(a)) for a in np.linspace(0, math.tau, 41)[:-1]], 0.0022, OR_ANCIEN, 4, OR, True)
    b = np.array([0.10, 0.943, 0.08])
    verre = 0x5A0F22
    s.tour(b, [(0.0, 0.0), (0.050, 0.0), (0.056, 0.006), (0.057, 0.030), (0.056, 0.170), (0.050, 0.205), (0.034, 0.232), (0.0195, 0.250), (0.0180, 0.310), (0.0225, 0.313), (0.0225, 0.326), (0.0180, 0.329)], verre, 24, FAIENCE_BRILLANT)
    s.tour(b, [(0.0185, 0.328), (0.0195, 0.352), (0.0170, 0.358), (0.0, 0.358)], 0xC79A62, 12, UNI)
    s.tour(b, [(0.0575, 0.050), (0.0575, 0.158)], 0xF1E6C8, 24, UNI)
    for y in (0.056, 0.152):
        s.tour(b, [(0.0580, y - 0.003), (0.0580, y + 0.003)], 0x9A2636, 24, UNI)
    # L'étiquette regarde la salle (-z) : une tige, deux feuilles, une clochette violette, une baie noire.
    e = lambda x, y: b + np.array([0.0592 * math.sin(x / 0.0575), y, -0.0592 * math.cos(x / 0.0575)])
    s.tube([e(-0.004, 0.066), e(0.002, 0.090), e(-0.002, 0.118), e(0.010, 0.138)], 0.0016, 0x3F7A3C, 5, bouts=False)
    for (x, y, dx, dy, c) in ((0.0, 0.086, -0.022, 0.012, 0x4F8A4C), (0.0, 0.098, 0.022, 0.008, 0x3F7A3C), (-0.002, 0.112, -0.020, 0.014, 0x5E9A4F)):
        feuille(s, e(x, y), e(x + dx, y + dy) - e(x, y), 0.026, 0.013, c, 0.15, (0, 0, -1))
    s.tour(e(0.013, 0.123), [(0.0115, 0.0), (0.0085, 0.006), (0.0065, 0.014), (0.0, 0.017)], 0x8A4AA8, 10, UNI)
    s.boule(e(-0.013, 0.076) + [0, 0, -0.003], 0.0062, 0x241428, 10, 7, FAIENCE_BRILLANT)
    # Les cerises, deux par deux.
    for k in range(4):
        c = np.array([-0.17 + 0.055 * (k % 2), 0.966, 0.06 + 0.075 * (k // 2)])
        s.boule(c, 0.0225, 0xB5162C, 14, 9, FAIENCE_BRILLANT)
        som = np.array([-0.142, 1.036, 0.075 + 0.075 * (k // 2)])
        s.tube([c + [0, 0.020, 0], (c + som) / 2 + [0.006, 0.012, 0], som], 0.0017, 0x5E7A34, 4, bouts=False)
        if k % 2 == 0:
            feuille(s, som, (0.8, 0.3, 0.5), 0.045, 0.022, 0x4F8A4C)
    coupe(s, -0.02, 0.943, -0.16, 0xC9CDD2, 1.0, pierres=False)
    bougeoir(s, 0.23, 0.943, -0.10, 0.09, 0.15, force=1.2)
    s.lampe((-0.9, 0.75, 2.6), 60.0, 0xFF9440, 0.35)
    s.ciel((0.0, 2.4, -1.6), (0, -0.7, 0.7), 1.6, 1.6, 20.0, 0xFFE9CC)


def coupe_du_roi(s):
    """La coupe que René tient en main au prologue."""
    s.fiche.update(milieu=0.0, contour=[], hauteur=1.0)
    coupe(s, 0, 0, 0, OR_ANCIEN, 1.0)
    s.ciel((0.0, 1.2, 1.0), (0, -0.7, -0.7), 2.5, 2.5, 60.0)
    s.ciel((0.0, 1.2, -1.0), (0, -0.7, 0.7), 2.5, 2.5, 60.0)
    s.ciel((0.0, 1.2, 1.0), (0, -0.7, -0.7), 2.5, 2.5, 60.0, 0xFFD9A8, LAMPES)
    s.ciel((0.0, 1.2, -1.0), (0, -0.7, 0.7), 2.5, 2.5, 60.0, 0xFFD9A8, LAMPES)


# --- La chapelle ---------------------------------------------------------------------------------------------------------

def voute(s, x0, x1, z0, z1, y0, haut, bombe, enduit, nervure, r=0.12, cle=OR_ANCIEN, style=UNI, nu=8, nv=7, carte=True, formerets=True):
    """Une voûte d'arêtes bombée, à l'angevine : quatre voûtains, deux ogives, les arcs du tour et la clé."""
    cx, cz, a, b = (x0 + x1) / 2, (z0 + z1) / 2, (x1 - x0) / 2, (z1 - z0) / 2
    arc = lambda u: math.sqrt(max(0.0, 1.0 - min(1.0, abs(u)) ** 2.15))

    def p(u, v):
        return np.array([cx + u * a, y0 + haut * max(arc(u), arc(v)) + bombe * (1 - u * u) * (1 - v * v), cz + v * b])
    # Vers z, vers x : chaque voûtain va de la clé au mur.
    for sens in (-1, 1):
        s.nappe(lambda t, k, c=sens: p((2 * t - 1) * k, c * k), nu, nv, enduit, style, carte=carte, envers=sens < 0)
        s.nappe(lambda t, k, c=sens: p(c * k, (2 * t - 1) * k), nu, nv, enduit, style, carte=carte, envers=sens > 0)
    for sens in (-1, 1):
        s.tube([p(t, t * sens) - [0, r * 0.35, 0] for t in np.linspace(-1, 1, 25)], r, nervure, 7, UNI, bouts=False)
        s.tube([p(t, t * sens) - [0, r * 1.15, 0] for t in np.linspace(-1, 1, 25)], r * 0.45, clair(nervure, 0.15), 6, UNI, bouts=False)
    if formerets:
        for sens in (-1, 1):
            s.tube([p(t, sens * 0.985) for t in np.linspace(-1, 1, 17)], r * 0.75, nervure, 6, UNI, bouts=False)
            s.tube([p(sens * 0.985, t) for t in np.linspace(-1, 1, 17)], r * 0.75, nervure, 6, UNI, bouts=False)
    y = y0 + haut + bombe
    s.tour((cx, y - 0.34, cz), [(0.0, 0.0), (0.10, 0.0), (0.26, 0.05), (0.30, 0.12), (0.30, 0.30)], cle, 14, OR)
    return y


def chapiteau(s, x, y, z, r, coul=0xF2E8D2, h=0.55, feuilles=8, dore=False):
    """Un chapiteau à crochets : corbeille, deux rangs de feuilles, tailloir."""
    s.tour((x, y, z), [(r, 0.0), (r * 1.22, 0.02 * h / 0.55), (r * 1.22, 0.06), (r * 0.98, 0.08), (r * 1.08, h * 0.45), (r * 1.50, h * 0.86), (r * 1.62, h * 0.88), (r * 1.62, h), (0.0, h)], coul, 14, UNI)
    for rang in range(2):
        for k in range(feuilles):
            a = math.tau * (k + 0.5 * rang) / feuilles
            q = np.array([x + r * 1.02 * math.cos(a), y + 0.10 + 0.17 * rang * h / 0.55, z + r * 1.02 * math.sin(a)])
            feuille(s, q, (math.cos(a) * (0.42 + 0.2 * rang), 1.0, math.sin(a) * (0.42 + 0.2 * rang)), h * 0.52, r * 0.72, OR_ANCIEN if dore else clair(coul, 0.2), -0.55)


def colonne(s, x, z, h, r, coul=0xEFE4CC, base=0.45, chap=0.55, segs=14, dore=False, y=0.0, solide=True):
    s.tour((x, y, z), [(0.0, 0.0), (r * 1.75, 0.0), (r * 1.75, base * 0.42), (r * 1.55, base * 0.50), (r * 1.60, base * 0.62), (r * 1.18, base * 0.80), (r * 1.22, base * 0.92), (r, base)], coul, segs, UNI)
    s.tour((x, y, z), [(r, base), (r, h - chap)], coul, segs, UNI, carte=True)
    chapiteau(s, x, y + h - chap, z, r, coul, chap, dore=dore)
    if solide:
        s.colonne_solide(x, y, z, r * 1.3, h)


def vitrail(s, milieu, bas, haut, large, domine, creux=0.30, cintre=1, pierre=0xF0E6D0, ciel=40.0, meneau=True, coul_ciel=None):
    """Une baie de vitrail dans le repère d'un mur ; le soleil qui la traverse prend sa couleur (voir atelier.vitraux)."""
    c = np.array(baie_contour(milieu, bas, haut, large, cintre, 7))
    for k in range(len(c)):
        a, b = c[k], c[(k + 1) % len(c)]
        s.rect((a[0], a[1], 0), (b[0] - a[0], b[1] - a[1], 0), (0, 0, -creux), pierre, UNI)
    s.poly(c, (0, 0, -creux + 0.02), (1, 0, 0), (0, 1, 0), domine, VITRAIL, carte=False, ombre=False)
    s.lots[-1]["uv"] = np.stack([c[:, 0] - milieu, c[:, 1] - bas], 1)
    s.lots[-1]["vitrail"] = (milieu, bas, haut, large)
    if meneau:
        base = haut - 0.866 * large
        s.boite((milieu, (bas + base) / 2 + 0.1, -creux + 0.07), (0.09, base - bas + 0.2, 0.12), pierre)
        for c0 in (-1, 1):
            arc = [(milieu + c0 * large / 4 + large / 4 * math.cos(a), base + large * 0.36 * math.sin(a), -creux + 0.07) for a in np.linspace(math.pi, 0, 9)]
            s.tube(arc, 0.045, pierre, 5, UNI)
        s.tube([(milieu + 0.20 * large * math.cos(a), base + large * 0.52 + 0.20 * large * math.sin(a), -creux + 0.07) for a in np.linspace(0, math.tau, 17)[:-1]], 0.045, pierre, 5, UNI, True)
    s.moulure([(a, b, 0.0) for a, b in [c[1]] + list(c[2:]) + [c[0]]], [(0.0, 0.05), (-0.06, 0.07), (-0.14, 0.05), (-0.16, 0.0)], clair(pierre, 0.2), UNI, 1.0, (0, 0, 1), carte=False)
    s.boite((milieu, bas - 0.05, 0.03), (large + 0.36, 0.12, 0.20), pierre)
    if ciel:
        s.ciel((milieu, (bas + haut) / 2, 0.06), (0, -0.25, 1), large * 0.8, (haut - bas) * 0.8, ciel, mele(domine, 0xFFFFFF, 0.45) if coul_ciel is None else coul_ciel)


def banc_eglise(s, x, z, l, bois=0x7A4E30, vers=1.0):
    """Un banc d'église, long de `l` selon z ; on y regarde vers +x."""
    s.boite((x, 0.44, z), (0.42, 0.045, l), bois, style=BOIS)
    s.boite((x - 0.235, 0.74, z), (0.040, 0.60, l), bois, style=BOIS, base=rot((0, 0, 1), 0.10))
    s.boite((x - 0.27, 1.045, z), (0.085, 0.045, l), clair(bois, 0.08), style=BOIS)
    s.boite((x + 0.16, 0.22, z), (0.03, 0.36, l - 0.1), fonce(bois, 0.18), style=BOIS)
    for c in (-1, 1):
        s.extruder([(-0.30, 0.0), (0.24, 0.0), (0.24, 0.44), (0.12, 0.50), (-0.06, 0.62), (-0.14, 0.88), (-0.16, 1.06), (-0.24, 1.14), (-0.33, 1.08), (-0.31, 0.6)], (x, 0, z + c * l / 2 - (0.03 if c > 0 else 0.03)), (1, 0, 0), (0, 1, 0), 0.06, fonce(bois, 0.05), BOIS, dos=True, carte=False)
    s.solide((x, 0.24, z), (0.5, 0.48, l + 0.06))
    s.solide((x - 0.26, 0.55, z), (0.10, 1.1, l + 0.06))


def autel(s, x, z, l=2.6, h=1.05, p=1.0, y=0.0, frontal=0x9A2636):
    s.boite((x, y + h / 2 - 0.04, z), (p, h - 0.10, l), 0xF4EBD8, style=PIERRE)
    s.boite((x, y + h + 0.0, z), (p + 0.18, 0.10, l + 0.26), 0xFBF5E8, style=MARBRE, biseau=0.02)
    s.boite((x, y + 0.06, z), (p + 0.12, 0.12, l + 0.16), 0xE4D9C2)
    xf = x - p / 2 - 0.006
    nb = 5
    for k in range(nb):
        c = z - l / 2 + l * (k + 0.5) / nb
        r = l / nb * 0.38
        arc = baie_contour(0, 0.16, h - 0.16, 2 * r, 1)
        s.poly([(a, b) for a, b in arc], (xf, y, c), (0, 0, 1), (0, 1, 0), 0x35466E if k % 2 else frontal, UNI, carte=False)
        s.tube([(xf - 0.004, y + b, c + a) for a, b in arc[1:] + arc[:1]], 0.016, OR_ANCIEN, 5, OR)
        lis(s, (xf - 0.002, y + 0.48, c), (0, 0, 1), (0, 1, 0), 0.30, epais=0.010)
    # La nappe de lin et sa dentelle.
    s.rect((x + p / 2 + 0.02, y + h + 0.052, z + l / 2 + 0.10), (0, 0, -(l + 0.20)), (-(p + 0.02), 0, 0), 0xFFFCF4, TISSU)
    s.solide((x, y + h / 2, z), (p + 0.1, h + 0.1, l + 0.2))


def croix(s, x, y, z, k=1.0):
    s.tour((x, y, z), [(0.0, 0.0), (0.12 * k, 0.0), (0.11 * k, 0.03 * k), (0.03 * k, 0.09 * k), (0.045 * k, 0.15 * k), (0.02 * k, 0.21 * k)], OR_ANCIEN, 12, OR)
    s.boite((x, y + 0.62 * k, z), (0.035 * k, 0.86 * k, 0.055 * k), OR_ANCIEN, style=OR)
    s.boite((x, y + 0.76 * k, z), (0.035 * k, 0.055 * k, 0.52 * k), OR_ANCIEN, style=OR)
    s.boule((x - 0.02 * k, y + 0.76 * k, z), 0.045 * k, 0xB0203A, 10, 7, METAL)
    for a, b in ((0.0, 1.06), (-0.27, 0.76), (0.27, 0.76)):
        s.boule((x, y + b * k, z + a * k), 0.038 * k, OR_ANCIEN, 8, 6, OR)


def cierge(s, x, z, y=0.0, h=0.9, force=5.0, perso=0.0):
    s.tour((x, y, z), [(0.0, 0.0), (0.13, 0.0), (0.12, 0.03), (0.03, 0.08), (0.022, h * 0.30), (0.045, h * 0.36), (0.020, h * 0.42), (0.020, h * 0.92), (0.07, h * 0.98), (0.075, h), (0.0, h)], OR_ANCIEN, 12, OR)
    bougie(s, x, y + h, z, 0.34, 0.026, force=force, perso=perso)


def chapelle(s):
    contour = [(0, 0), (24, 0), (24, 11), (0, 11)]
    baies = [(0, 4.0 + 8.0 * k, 3.1, 8.6, 2.1, 1) for k in range(3)] + [(1, 5.5, 3.9, 9.6, 3.0, 1)]
    h = 12.9
    coque(s, contour, h, 0xEDE2CB, 0xCFC3AC, None, PIERRE, DALLES, baies=baies)
    s.fiche.update(milieu=5.5, soleil=[0.25, -0.80, 0.55])
    couleurs = (0xB02838, 0x2A4CA8, 0x2E8A56)
    with sur_mur(s, contour, 0):
        for k in range(3):
            vitrail(s, 4.0 + 8.0 * k, 3.1, 8.6, 2.1, couleurs[k], ciel=70.0)
    with sur_mur(s, contour, 1):
        vitrail(s, 5.5, 3.9, 9.6, 3.0, 0x7A3A9A, ciel=60.0, meneau=True)
    s.soleil((0.22, -0.66, 0.72), 6.0, 0xFFEBC8, angle=0.012)
    nervure, enduit = 0xE2D4B8, 0xF4ECDA
    for k in range(3):
        voute(s, 8.0 * k, 8.0 * (k + 1), 0, 11, 6.6, 5.1, 0.9, enduit, nervure, 0.13)
    for k in range(4):
        for z in (0.0, 11.0):
            x = 8.0 * k + (0.16 if k == 0 else (-0.16 if k == 3 else 0.0))
            zz = z + (0.16 if z == 0 else -0.16)
            for dx in ((-0.17, 0.0, 0.17) if 0 < k < 3 else (0.0, 0.17 if k == 0 else -0.17)):
                colonne(s, x + dx, zz + (0.10 if dx == 0 and z == 0 else (-0.10 if dx == 0 else 0.0)), 6.7, 0.105, nervure, 0.5, 0.5, 10, solide=False)
            s.solide((x, 3.3, zz), (0.6, 6.6, 0.45))
    # Le bandeau et l'arcature basse.
    for i in range(4):
        with sur_mur(s, contour, i):
            l = 24.0 if i % 2 == 0 else 11.0
            s.moulure([(0, 2.72, 0), (l, 2.72, 0)], [(0.0, -0.10), (0.05, -0.05), (0.09, 0.0), (0.09, 0.06), (0.0, 0.10)], nervure, UNI, -1.0)
            if i == 3:
                continue
            nb = int(l / 1.25)
            for k in range(nb):
                c = l * (k + 0.5) / nb
                arc = baie_contour(0, 0.42, 2.35, 0.92, 1)
                s.poly(arc, (c, 0, 0.006), (1, 0, 0), (0, 1, 0), (0x9A3A40, 0x35508A)[k % 2], PAPIER, carte=True)
                s.tube([(c + a, b, 0.03) for a, b in arc[1:] + arc[:1]], 0.040, 0xF6ECD8, 6, UNI)
    # L'emmarchement et l'autel.
    s.boite((20.8, 0.12, 5.5), (6.4, 0.24, 8.0), 0xE4D9C4, style=DALLES, biseau=0.03, solide=True)
    s.boite((21.6, 0.36, 5.5), (4.8, 0.24, 5.8), 0xEEE4D0, style=DALLES, biseau=0.03, solide=True)
    autel(s, 22.4, 5.5, 2.7, 1.05, 1.0, 0.48)
    croix(s, 22.65, 1.58, 5.5, 1.0)
    for c in (-1, 1):
        for k in range(3):
            bougeoir(s, 22.62, 1.58, 5.5 + c * (0.42 + 0.34 * k), 0.16 + 0.04 * k, 0.30, force=4.0)
        cierge(s, 20.4, 5.5 + c * 2.35, 0.48, 1.15, 10.0, perso=0.5)
        s.tour((22.7, 1.58, 5.5 + c * 1.52), [(0.0, 0.0), (0.05, 0.0), (0.075, 0.09), (0.045, 0.17), (0.055, 0.20), (0.0, 0.19)], 0x35567C, 12, POTERIE)
        bouquet(s, 22.7, 1.76, 5.5 + c * 1.52, "marguerite", 0xFBF6EC, 0.95, 3 + c)
        # Deux anges de pierre au fond, mains jointes.
        s.tour((23.55, 0.0, 5.5 + c * 3.6), [(0.0, 0.0), (0.36, 0.0), (0.36, 0.14), (0.28, 0.20), (0.26, 1.10), (0.34, 1.18), (0.34, 1.28), (0.0, 1.28)], 0xE4D9C4, 14, UNI)
        s.tour((23.55, 1.28, 5.5 + c * 3.6), [(0.0, 0.0), (0.26, 0.0), (0.23, 0.30), (0.17, 0.70), (0.19, 0.95), (0.12, 1.08), (0.055, 1.12), (0.05, 1.16), (0.0, 1.16)], 0xF4ECDA, 14, UNI)
        s.boule((23.53, 2.56, 5.5 + c * 3.6), (0.105, 0.125, 0.11), 0xF4ECDA, 12, 8)
        s.boule((23.58, 2.60, 5.5 + c * 3.6), (0.12, 0.12, 0.125), 0xE4D2A8, 12, 8)
        s.tube([(23.42, 2.02, 5.5 + c * 3.6 - 0.16), (23.24, 1.98, 5.5 + c * 3.6), (23.42, 2.02, 5.5 + c * 3.6 + 0.16)], [0.055, 0.042, 0.055], 0xF4ECDA, 8)
        for a in (-1, 1):
            s.extruder([(0.0, 0.0), (0.20, 0.10), (0.42, 0.55), (0.40, 0.85), (0.30, 0.70), (0.24, 0.78), (0.20, 0.58), (0.12, 0.60), (0.06, 0.35)], (23.72, 1.98, 5.5 + c * 3.6 + 0.04 * a), (0, 0, a), (0, 1, 0), 0.03 * a, 0xF4ECDA, UNI, dos=True, carte=False)
        s.colonne_solide(23.55, 0, 5.5 + c * 3.6, 0.36, 2.6)
    for rang in range(6):
        for zc in (2.85, 8.15):
            banc_eglise(s, 6.0 + rang * 1.9, zc, 3.6)
    tapis(s, 11.8, 5.5, 14.0, 1.25, 0x7E2B33, 0xD8B45C, franges=False)
    # Le lutrin et le bénitier.
    s.tour((18.7, 0.0, 3.2), [(0.0, 0.0), (0.22, 0.0), (0.20, 0.05), (0.05, 0.10), (0.04, 0.95), (0.08, 1.02), (0.0, 1.04)], OR_ANCIEN, 12, OR)
    s.boite((18.7, 1.16, 3.2), (0.42, 0.03, 0.56), 0x6A4128, base=rot((0, 0, 1), 0.45), style=BOIS)
    s.colonne_solide(18.7, 0, 3.2, 0.2, 1.2)
    s.tour((1.5, 0.0, 2.3), [(0.0, 0.0), (0.24, 0.0), (0.22, 0.08), (0.10, 0.16), (0.09, 0.70), (0.16, 0.78), (0.34, 0.92), (0.36, 1.02), (0.31, 1.02), (0.0, 0.92)], 0xE4D9C4, 16, UNI)
    s.tour((1.5, 0.0, 2.3), [(0.315, 0.985), (0.0, 0.986)], 0x8FB6C4, 16, METAL)
    s.colonne_solide(1.5, 0, 2.3, 0.34, 1.0)
    porte_chateau(s, 5.5)
    lustre_couronne(s, 8.0, 5.2, 5.5, 11.4, 0.95, 12, 5.0, OR_ANCIEN, OR, perso=0.6)
    lustre_couronne(s, 16.0, 5.2, 5.5, 11.4, 0.95, 12, 5.0, OR_ANCIEN, OR, perso=0.6)


# --- La galerie des tentures -----------------------------------------------------------------------------------------------

CARTELS = [
    ("Première Trame", "Un roi dort. Sous son lit,\nla ville pousse déjà."),
    ("Deuxième Trame", "Sept oiseaux discutent.\nAucun n'est d'accord."),
    ("Troisième Trame", "La reine range la mer\ndans un coffre trop petit."),
    ("Quatrième Trame", "Le dragon attend le tram.\nIl attend encore."),
    ("Cinquième Trame", "On fête quelque chose.\nPersonne ne sait quoi."),
]


def cartel(s, x, z, angle, titre, texte):
    """Un pupitre de musée : pied de fer, plaque inclinée ; le texte est écrit par le jeu."""
    with s.ici((x, 0, z), angle):
        s.tour((0, 0, 0), [(0.0, 0.0), (0.15, 0.0), (0.14, 0.02), (0.022, 0.035), (0.020, 0.86), (0.0, 0.86)], FER, 12, METAL)
        s.boite((0, 0.93, 0.0), (0.66, 0.44, 0.03), EBENE, base=rot((1, 0, 0), -0.85), style=BOIS)
        s.boite((0, 0.945, 0.013), (0.60, 0.38, 0.012), 0xF4ECD8, base=rot((1, 0, 0), -0.85), biseau=0.0)
        q, o = s.repere
        p = q @ np.array([0, 0.953, 0.021]) + o
        s.fiche.setdefault("cartels", []).append([round(float(k), 3) for k in p] + [round(math.atan2(q[0, 2], q[0, 0]), 4), titre, texte])
    s.solide((x, 0.5, z), (0.5, 1.0, 0.35), angle)


def galerie(s):
    contour = [(0, 0), (70, 0), (70, 48), (62, 48), (62, 8), (0, 8)]
    h = 6.5
    mur, bois = 0x3A3C52, 0x4A3428
    coque(s, contour, h, mur, 0x6A5040, 0x24263A, UNI, PARQUET, UNI, tourne=True)
    s.fiche.update(milieu=4.0, soleil=[0.1, -0.95, -0.28], toujours_allume=True, ambiance_basse=True)
    plinthe(s, contour, 0.22, 0x24263A, (5, 2.9, 5.1), 0.04)
    for k in range(13):                                              # les poutres du plafond
        s.boite((2.8 + 5.2 * k, h - 0.18, 4.0), (0.28, 0.36, 8.0), 0x2E2A38, style=BOIS, sans="YzZ")
    for k in range(8):
        s.boite((66.0, h - 0.18, 10.5 + 5.0 * k), (8.0, 0.36, 0.28), 0x2E2A38, style=BOIS, sans="YxX")
    # Les deux registres, tendus tout le long des murs extérieurs.
    for rang in range(2):
        bas = 0.95 + rang * 2.42
        for k in range(5):
            x0 = 4.0 + k * 13.0
            tenture_murale(s, (x0, 0), (x0 + 12.5, 0), bas, bas + 2.15, rang * 5 + k, 5, 0.022)
        for k in range(3):
            z0 = 1.2 + k * 14.8
            tenture_murale(s, (70, z0), (70, z0 + 14.2), bas, bas + 2.15, 11 + rang * 3 + k, 5, 0.022)
    # Le rail et ses petits projecteurs : une lumière qui rase l'étoffe.
    s.boite((36.5, h - 0.62, 3.05), (66.0, 0.05, 0.06), 0x1E1E26, style=METAL)
    s.boite((66.95, h - 0.62, 25.5), (0.06, 0.05, 42.0), 0x1E1E26, style=METAL)
    for k in range(25):
        x = 5.2 + k * 2.6
        s.tour((x, h - 0.80, 3.00), [(0.0, 0.0), (0.050, 0.01), (0.055, 0.13), (0.03, 0.16), (0.0, 0.16)], 0x1E1E26, 9, METAL, base=rot((1, 0, 0), 0.65))
        s.boule((x, h - 0.80, 2.96), (0.034, 0.012, 0.034), 0xFFE9BC, 8, 4, LUMIERE)
        s.projecteur((x, h - 0.86, 2.96), (x, 1.9, 0.0), 95.0, 0xFFD9A4, 0.98, 0.6, 0.05)
    for k in range(17):
        z = 4.6 + k * 2.6
        s.tour((67.0, h - 0.80, z), [(0.0, 0.0), (0.050, 0.01), (0.055, 0.13), (0.03, 0.16), (0.0, 0.16)], 0x1E1E26, 9, METAL, base=rot((0, 0, 1), 0.65))
        s.boule((67.04, h - 0.80, z), (0.034, 0.012, 0.034), 0xFFE9BC, 8, 4, LUMIERE)
        s.projecteur((67.04, h - 0.86, z), (70.0, 1.9, z), 95.0, 0xFFD9A4, 0.98, 0.6, 0.05)
    # La lisse et ses potelets de laiton.
    for k in range(13):
        x = 4.5 + k * 5.2
        s.tour((x, 0, 1.6), [(0.0, 0.0), (0.12, 0.0), (0.11, 0.02), (0.022, 0.04), (0.020, 0.86), (0.036, 0.88), (0.036, 0.93), (0.0, 0.95)], LAITON, 10, OR)
        if k < 12:
            s.tube([(x + 5.2 * t, 0.86 - 0.16 * math.sin(math.pi * t), 1.6) for t in np.linspace(0, 1, 11)], 0.020, ROUGE, 6, VELOURS)
    s.solide((35.7, 0.45, 1.6), (63.0, 0.9, 0.12))
    for k in range(9):
        z = 3.2 + k * 5.1
        s.tour((68.4, 0, z), [(0.0, 0.0), (0.12, 0.0), (0.11, 0.02), (0.022, 0.04), (0.020, 0.86), (0.036, 0.88), (0.036, 0.93), (0.0, 0.95)], LAITON, 10, OR)
        if k < 8:
            s.tube([(68.4, 0.86 - 0.16 * math.sin(math.pi * t), z + 5.1 * t) for t in np.linspace(0, 1, 11)], 0.020, ROUGE, 6, VELOURS)
    s.solide((68.4, 0.45, 23.6), (0.12, 0.9, 41.0))
    for i, (x, z, a) in enumerate(((10.2, 2.35, 0.0), (23.2, 2.35, 0.0), (36.2, 2.35, 0.0), (49.2, 2.35, 0.0), (67.6, 20.0, -math.pi / 2))):
        cartel(s, x, z, a, *CARTELS[i])
        s.projecteur((x, 4.6, z + 0.9) if a == 0 else (x - 0.9, 4.6, z), (x, 0.9, z), 26.0, 0xFFE4BC, 0.32, 0.5, 0.05)
    for k in range(5):
        banc_musee(s, 12.0 + k * 11.0, 5.75, True)
    for k in range(3):
        banc_musee(s, 64.1, 14.0 + k * 11.0, False)
    # Au bout de la galerie, la Sixième Trame, sur son estrade.
    s.boite((66.0, 0.10, 46.6), (7.2, 0.20, 2.6), 0x3A2C34, style=PARQUET, biseau=0.02, solide=True)
    s.boite((66.0, 2.55, 47.93), (5.7, 3.7, 0.08), 0x1E1A2A)
    s.nappe(lambda a, b: np.array([68.6 - 5.2 * a, 0.95 + 3.2 * b, 47.84 - 0.02 * math.sin(a * 19) * (1.2 - b)]), 26, 5, 0xFFFFFF, TRAME6, carte=True, taille=(5.2, 3.2), uv=lambda a, b: (a, b))
    s.cadre((68.75, 0.80, 47.90), (-5.5, 0, 0), (0, 3.5, 0), 0.14, OR_ANCIEN, 0.08, OR)
    cartel(s, 63.9, 45.9, math.pi, "Sixième Trame", "Tissée demain.\nLes fils sont encore tièdes.")
    for x, c in ((64.4, 0xFF9AD8), (66.0, 0xFFE2A8), (67.6, 0x8AF0E6)):
        s.projecteur((x, 6.0, 45.4), (x, 2.2, 47.9), 80.0, c, 0.75, 0.8, 0.06)
    s.lampe((66.0, 2.4, 46.4), 30.0, 0xE8C8FF, 0.8, perso=0.6, portee=6.0)
    # Une vitrine : fuseaux, pelotes et navettes d'atelier.
    s.boite((64.0, 0.45, 3.6), (0.9, 0.90, 1.9), 0x2E2A38, style=BOIS, solide=True)
    s.boite((64.0, 0.915, 3.6), (0.84, 0.03, 1.84), 0xD8CDB8, style=TISSU)
    for k in range(6):
        z = 2.95 + 0.26 * k
        c = (0xB02838, 0x2A4CA8, 0xE2B14A, 0x4F8A4C, 0xE8DCC0, 0x7A3A9A)[k]
        s.boule((63.85, 0.995, z), 0.065, c, 12, 8, TISSU)
        s.tube([(64.05, 0.95, z), (64.32, 0.95, z + 0.04)], [0.006, 0.006], PIN, 5, BOIS)
        s.tube([(64.10, 0.95, z), (64.17, 0.95, z + 0.01), (64.24, 0.95, z + 0.02)], [0.010, 0.026, 0.010], c, 8, TISSU)
    s.fiche.setdefault("verres", []).append([64.0, 1.16, 3.6, 0.88, 0.48, 1.88])
    s.lampe((64.0, 1.9, 3.6), 10.0, 0xFFE4BC, 0.10)
    porte_chateau(s, 4.0, pierre=0x6E6A80)
    # Une veilleuse au plafond de loin en loin, pour marcher sans se cogner.
    for x, z in ((8, 5.2), (21, 5.2), (34, 5.2), (47, 5.2), (60, 5.2), (64.8, 16), (64.8, 28), (64.8, 40)):
        s.tour((x, h - 0.42, z), [(0.0, 0.0), (0.12, 0.02), (0.14, 0.06), (0.05, 0.10), (0.0, 0.42)], 0xFFDCA0, 12, LUMIERE)
        s.lots[-1]["vitre"] = True
        s.lampe((x, h - 0.60, z), 34.0, 0xFFC98A, 0.12, perso=0.45, portee=9.0)


def banc_musee(s, x, z, le_long_x):
    with s.ici((x, 0, z), 0.0 if le_long_x else math.pi / 2):
        s.coussin((0, 0.44, 0), (2.4, 0.16, 0.62), 0x6E3A40, 0.0, VELOURS, 9.0, 16, 6)
        s.boite((0, 0.34, 0), (2.3, 0.06, 0.54), EBENE, style=BOIS)
        for a in (-1, 1):
            for b in (-1, 1):
                s.tube([(a * 1.02, 0.33, b * 0.20), (a * 1.08, 0.0, b * 0.24)], [0.026, 0.018], EBENE, 6, BOIS)
        s.solide((0, 0.25, 0), (2.4, 0.5, 0.6))
