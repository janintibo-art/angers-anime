"""La cathédrale et le Grand Théâtre (voir salles.py). Évocations, sans relevé : les places de l'histoire ne bougent pas."""
import math

from meubles import *  # noqa: F401,F403
from meubles import _unit
from demeures import (AZUR, OR_ANCIEN, ROUGE, autel, banc_eglise, bougeoir, chapiteau, cierge, colonne, croix, ecu, lis,
                      tapis, tenture_murale, vitrail, voute)

arc_ = lambda u: math.sqrt(max(0.0, 1.0 - min(1.0, abs(u)) ** 2.15))


# --- La cathédrale -------------------------------------------------------------------------------------------------------

def cathedrale(s):
    contour = [(0, 12), (48, 12), (48, 2), (62, 2), (62, 12), (78, 12), (83, 14.5), (86, 20), (83, 25.5), (78, 28), (62, 28), (62, 38), (48, 38), (48, 28), (0, 28)]
    h, y0, haut, bombe = 25.0, 11.0, 10.6, 2.0
    pierre, nervure, enduit = 0xE6DAC2, 0xDCCDB0, 0xF0E7D4
    couleurs = (0xB8283A, 0x2A50B0, 0xE09A2A)                         # trois travées, trois couleurs : rouge, bleu, or
    baies = []
    for i, sens in ((0, 1), (13, -1)):
        for k in range(3):
            for m in (5.2, 11.2):
                x = 16.0 * k + m
                baies.append((i, x if sens > 0 else 48 - x, 12.6, 20.6, 2.3, 1))
    for i in (4, 9):
        for m in (4.6, 11.4):
            baies.append((i, m, 12.2, 20.2, 2.2, 1))
    for i, l in ((5, 5.59), (6, 6.26), (7, 6.26), (8, 5.59)):
        baies.append((i, l / 2, 7.4, 19.0, 2.4, 1))
    coque(s, contour, h, pierre, 0xBFB39C, None, PIERRE, DALLES, baies=baies)
    # Les deux roses du transept : l'ouverture est percée à part.
    s.fiche.update(milieu=20.0, soleil=[0.22, -0.72, 0.66], toujours_allume=True)
    for i, sens in ((0, 1), (13, -1)):
        with sur_mur(s, contour, i):
            for k in range(3):
                for m in (5.2, 11.2):
                    x = 16.0 * k + m
                    vitrail(s, x if sens > 0 else 48 - x, 12.6, 20.6, 2.3, couleurs[k], 0.45, ciel=150.0)
    for i in (4, 9):
        with sur_mur(s, contour, i):
            for m in (4.6, 11.4):
                vitrail(s, m, 12.2, 20.2, 2.2, 0x2E8A56 if i == 4 else 0x7A3A9A, 0.45, ciel=140.0)
    for i, l, c in ((5, 5.59, 0xB8283A), (6, 6.26, 0x2A50B0), (7, 6.26, 0x2A50B0), (8, 5.59, 0xE09A2A)):
        with sur_mur(s, contour, i):
            vitrail(s, l / 2, 7.4, 19.0, 2.4, c, 0.45, ciel=170.0)
    for i, c in ((2, 0x7A3A9A), (11, 0x2E8A56)):
        with sur_mur(s, contour, i):
            rosace(s, 7.0, 15.6, 3.3, c)
    s.soleil((0.24, -0.66, 0.72), 9.0, 0xFFF0D4, angle=0.010)
    # Les voûtes bombées, et les grands arcs entre les travées.
    travees = [0.0, 16.0, 32.0, 48.0, 62.0, 78.0]
    for i in range(5):
        voute(s, travees[i], travees[i + 1], 12, 28, y0, haut, bombe, enduit, nervure, 0.20, OR_ANCIEN, formerets=False)
    for z0, z1 in ((2, 12), (28, 38)):
        voute(s, 48, 62, z0, z1, y0, haut, bombe * 0.6, enduit, nervure, 0.17, OR_ANCIEN, formerets=False)
    t = np.linspace(-1, 1, 25)
    for x in travees[1:]:
        for r, dy in ((0.42, 0.10), (0.24, 0.50)):
            s.tube([(x, y0 + haut * arc_(a) - dy, 20 + 8 * a) for a in t], r, nervure if r > 0.3 else clair(nervure, 0.2), 8, UNI, bouts=False, carte=r > 0.3)
    for z in (12.0, 28.0):
        for r, dy in ((0.42, 0.10), (0.24, 0.50)):
            s.tube([(55 + 7 * a, y0 + haut * arc_(a) - dy, z) for a in t], r, nervure if r > 0.3 else clair(nervure, 0.2), 8, UNI, bouts=False, carte=r > 0.3)
    for i in range(5):                                                # les arcs contre les murs
        if i == 3:
            continue
        cx, a0 = (travees[i] + travees[i + 1]) / 2, (travees[i + 1] - travees[i]) / 2
        for z in (12.12, 27.88):
            s.tube([(cx + a0 * a, y0 + haut * arc_(a) - 0.02, z) for a in t[::2]], 0.17, nervure, 7, UNI, bouts=False)
    # L'abside : huit nervures vers la clé.
    cle = np.array([78.0, y0 + haut, 20.0])
    ang = [(78, 12), (83, 14.5), (86, 20), (83, 25.5), (78, 28)]
    for (ax, az), (bx, bz) in zip(ang[:-1], ang[1:]):
        def web(u, k, ax=ax, az=az, bx=bx, bz=bz):
            w = np.array([ax + (bx - ax) * u, 0, az + (bz - az) * u])
            p = cle * [1, 0, 1] + (w - cle * [1, 0, 1]) * k
            p[1] = y0 + haut * max(arc_(k), 0.80 * arc_(2 * u - 1) if k > 0.35 else 0)
            return p
        s.nappe(web, 8, 8, enduit, UNI, carte=True, envers=True)
    for ax, az in ang[1:4]:
        s.tube([cle * [1, 0, 1] + (np.array([ax, 0, az]) - cle * [1, 0, 1]) * k * 0.985 + [0, y0 + haut * arc_(k) - 0.08, 0] for k in np.linspace(0, 1, 15)], 0.17, nervure, 7, UNI, bouts=False)
    s.tour(cle - [0, 0.45, 0], [(0.0, 0.0), (0.16, 0.0), (0.42, 0.08), (0.46, 0.20), (0.46, 0.45)], OR_ANCIEN, 14, OR)
    # Les piles : un gros fût et deux colonnettes, chapiteaux à crochets.
    for x in (0.55, 16.0, 32.0, 48.0, 62.0, 78.0):
        for z, v in ((12.55, 1), (27.45, -1)):
            colonne(s, x, z, y0, 0.44, nervure, 1.0, 1.15, 16)
            for dx in ((-0.52, 0.52) if x > 1 else (0.52,)):
                colonne(s, x + dx, z - v * 0.16, y0, 0.17, clair(nervure, 0.12), 0.9, 0.85, 9, solide=False)
    for z in (2.45, 37.55):
        for x in (48.45, 61.55):
            colonne(s, x, z, y0, 0.36, nervure, 0.9, 1.0, 14)
    for ax, az in ang[1:4]:
        d = _unit(np.array([78.0 - ax, 0, 20.0 - az]))
        colonne(s, ax + d[0] * 0.32, az + d[2] * 0.32, y0, 0.20, clair(nervure, 0.12), 0.9, 0.85, 10)
    # La coursière et son garde-corps, l'arcature du bas, les tentures.
    for i in (0, 4, 9, 13):
        with sur_mur(s, contour, i):
            l = 48.0 if i in (0, 13) else 16.0
            s.moulure([(0, y0, 0), (l, y0, 0)], [(0.0, -0.45), (0.14, -0.30), (0.20, -0.12), (0.46, -0.06), (0.46, 0.06), (0.0, 0.06)], nervure, UNI, -1.0)
            s.boite((l / 2, y0 + 0.92, 0.38), (l, 0.10, 0.12), nervure, sans="xX")
            for k in range(int(l / 0.8)):
                s.tube([(0.4 + 0.8 * k, y0 + 0.06, 0.38), (0.4 + 0.8 * k, y0 + 0.88, 0.38)], 0.045, clair(nervure, 0.1), 5, UNI, bouts=False)
    for i in range(15):
        with sur_mur(s, contour, i):
            l = float(np.hypot(*(np.array(contour[(i + 1) % 15]) - np.array(contour[i]))))
            s.moulure([(0, 6.9, 0), (l, 6.9, 0)], [(0.0, -0.18), (0.10, -0.08), (0.16, 0.0), (0.16, 0.10), (0.0, 0.18)], nervure, UNI, -1.0)
            s.moulure([(0, 0.0, 0), (l, 0.0, 0)], [(0.34, 0.0), (0.34, 0.42), (0.24, 0.52), (0.0, 0.60)], fonce(pierre, 0.06), UNI, -1.0) if i != 14 else None
            nb = max(1, int(l / 2.0))
            for k in range(nb):
                c = l * (k + 0.5) / nb
                if i == 14 and abs(c - 8.0) < 2.6 or i in (2, 11) and abs(c - 7.0) < 2.0:
                    continue
                arc = baie_contour(0, 0.62, 5.7, 1.46, 1, 5)
                s.poly(arc, (c, 0, 0.008), (1, 0, 0), (0, 1, 0), fonce(pierre, 0.14), PIERRE, carte=True)
                s.tube([(c + a, b, 0.05) for a, b in arc[1:] + arc[:1]], 0.075, clair(pierre, 0.25), 6, UNI)
    for k in range(3):                                               # une tenture par travée, et l'emblème de sa couleur
        x = 16.0 * k + 8.2
        for i, sens in ((0, 1), (13, -1)):
            z = 12.0 if i == 0 else 28.0
            a, b = ((x - 4.4, z), (x + 4.4, z)) if i == 0 else ((x + 4.4, z), (x - 4.4, z))
            tenture_murale(s, a, b, 2.2, 5.6, 20 + k * 2 + i % 2, 4, 0.03)
            with sur_mur(s, contour, i):
                m = x if i == 0 else 48 - x
                embleme(s, m, 9.0, k, couleurs[k])
    orgue(s, nervure)
    # Les bénitiers.
    for z in (16.2, 23.8):
        s.tour((7.5, 0.0, z), [(0.0, 0.0), (0.30, 0.0), (0.28, 0.10), (0.13, 0.20), (0.12, 0.76), (0.20, 0.84), (0.46, 1.00), (0.50, 1.14), (0.44, 1.14), (0.0, 1.02)], 0xEFE6D4, 18, MARBRE)
        s.tour((7.5, 0.0, z), [(0.43, 1.08), (0.0, 1.081)], 0x8FB6C4, 18, METAL)
        s.colonne_solide(7.5, 0, z, 0.42, 1.1)
    for rang in range(20):
        for zc in (16.0, 24.0):
            banc_eglise(s, 11.0 + rang * 1.7, zc, 4.6, 0x6E4630)
    chaire(s)
    # La croisée : estrade, autel, cierges, lutrin en aigle.
    s.boite((55.0, 0.12, 20), (9.0, 0.24, 10.0), 0xD8CCB4, style=DALLES, biseau=0.03, solide=True)
    s.boite((55.5, 0.36, 20), (6.5, 0.24, 7.6), 0xE6DCC6, style=DALLES, biseau=0.03, solide=True)
    autel(s, 56.0, 20, 3.0, 1.05, 1.25, 0.48, AZUR)
    croix(s, 56.35, 1.58, 20, 1.1)
    for c in (-1, 1):
        cierge(s, 57.4, 20 + c * 2.4, 0.48, 1.35, 14.0, perso=0.5)
        cierge(s, 54.2, 20 + c * 2.4, 0.48, 1.35, 14.0)
        bougeoir(s, 56.2, 1.58, 20 + c * 0.9, 0.20, 0.30, force=5.0)
        s.tour((56.2, 1.58, 20 + c * 1.32), [(0.0, 0.0), (0.06, 0.0), (0.09, 0.11), (0.05, 0.21), (0.065, 0.24), (0.0, 0.23)], 0xE9E2D2, 12, POTERIE)
        bouquet(s, 56.2, 1.80, 20 + c * 1.32, "marguerite", (0xFBF6EC, 0xE4566A)[c > 0], 1.1, 5 + c)
    s.tour((52.6, 0.24, 24.0), [(0.0, 0.0), (0.24, 0.0), (0.22, 0.06), (0.06, 0.12), (0.05, 0.92), (0.10, 1.0), (0.0, 1.05)], OR_ANCIEN, 14, OR)
    for c in (-1, 1):
        s.extruder([(0.0, 0.0), (0.16, 0.16), (0.36, 0.42), (0.30, 0.20), (0.34, 0.10), (0.22, 0.0), (0.24, -0.10), (0.06, -0.14)], (52.60, 1.36, 24.0), (0, 0, c), (0, 1, 0), 0.04 * c, OR_ANCIEN, OR, dos=True, carte=False)
    s.boule((52.52, 1.62, 24.0), (0.08, 0.09, 0.07), OR_ANCIEN, 10, 7, OR)
    s.boite((52.42, 1.50, 24.0), (0.03, 0.34, 0.46), 0x6A4128, base=rot((0, 0, 1), -0.45), style=BOIS)
    s.colonne_solide(52.6, 0.24, 24.0, 0.3, 1.5)
    stalles(s)
    baldaquin(s, 76.0)
    # Les autels du transept, leur retable peint et leurs cierges.
    for z, v, c in ((3.0, 1, 0x7A3A9A), (37.0, -1, 0x2E8A56)):
        s.boite((55.0, 0.15, z), (5.0, 0.30, 2.4), 0xD8CCB4, style=DALLES, solide=True)
        with s.ici((55.0, 0.0, z), 0.0 if v > 0 else math.pi):
            s.boite((0, 0.86, -0.30), (2.6, 1.12, 0.95), 0xF4EBD8, style=PIERRE)
            s.boite((0, 1.44, -0.30), (2.8, 0.08, 1.10), 0xFBF5E8, style=MARBRE)
            for k in range(3):
                l, hh = (0.78, 2.4) if k == 1 else (0.66, 2.0)
                x = (k - 1) * 0.82
                arc = baie_contour(x, 1.62, 1.62 + hh + 0.4, l, 1)
                s.poly(arc, (0, 0, -0.72), (1, 0, 0), (0, 1, 0), (0xD8B45C, mele(c, 0xFFFFFF, 0.15), 0xD8B45C)[k], PAPIER, carte=True)
                s.tube([(a, b, -0.70) for a, b in arc[1:] + arc[:1]], 0.05, OR_ANCIEN, 6, OR)
                s.tour((x, 1.86, -0.60), [(0.0, 0.0), (0.17, 0.0), (0.14, 0.50), (0.12, 0.85), (0.05, 0.98), (0.0, 1.0)], (0xE9DDC4, 0xC04A54, 0x35567C)[(k + (v > 0)) % 3], 12, UNI, base=np.diag([1, 1, 0.6]))
                s.boule((x, 2.98, -0.60), (0.09, 0.11, 0.08), 0xF2DEC8, 10, 7)
                s.tour((x, 2.98, -0.66), [(0.17, 0.0), (0.0, 0.01)], OR_ANCIEN, 16, OR, base=rot((1, 0, 0), math.pi / 2))
            for k in (-1, 1):
                bougeoir(s, k * 1.05, 1.48, -0.25, 0.16, 0.24, force=6.0, perso=0.35 if k > 0 else 0.0)
        s.solide((55.0, 0.85, z - v * 0.3), (2.8, 1.5, 1.1))
        s.solide((55.0, 2.6, z - v * 0.78), (2.6, 3.6, 0.2))
    for x in (12.0, 27.0, 42.0):
        lustre_couronne(s, x, 7.4, 20, 23.0, 1.7, 18, 7.0, OR_ANCIEN, OR, perso=0.0)
    lustre_couronne(s, 55.0, 8.2, 20, 23.2, 1.9, 20, 7.0, OR_ANCIEN, OR)
    for x, z in ((14, 20), (30, 20), (45, 20), (67, 20), (55, 9), (55, 31)):       # pour les personnages
        s.fiche.setdefault("lampes", []).append([x, 4.0, z, 0.25, 11.0, "ffe2b4", LAMPES])
    portail(s)


def portail(s):
    """Le grand portail vu du dedans : deux vantaux sous un tympan."""
    with s.ici((0, 0, 20.0), math.pi / 2):
        for k, (r, p) in enumerate(((2.55, 0.42), (2.20, 0.28), (1.88, 0.16))):
            arc = [(-r, 0, p), (-r, 4.0, p)] + [(-r + 2 * r * (1 - math.cos(math.radians(60) * i / 6)), 4.0 + 1.0 * 2 * r * math.sin(math.radians(60) * i / 6), p) for i in range(1, 7)] + \
                  [(r - 2 * r * (1 - math.cos(math.radians(60) * i / 6)), 4.0 + 2 * r * math.sin(math.radians(60) * i / 6), p) for i in range(5, 0, -1)] + [(r, 4.0, p), (r, 0, p)]
            s.tube(arc, 0.17, clair(0xDCCDB0, 0.08 * k), 8, UNI)
        for c in (-1, 1):
            for k in range(6):
                s.boite((c * (0.15 + 0.29 * k), 2.0, 0.05), (0.28, 4.0, 0.08), fonce(0x5A3826, 0.10 * alea(k + 5 * c + 9)), style=BOIS)
            for y in (0.6, 1.8, 3.2):
                s.tube([(c * 0.12, y, 0.11), (c * 0.9, y, 0.11), (c * 1.35, y + 0.16, 0.11), (c * 1.62, y + 0.04, 0.11)], 0.022, FER, 6, METAL)
                s.tube([(c * 0.9, y, 0.11), (c * 1.35, y - 0.16, 0.11), (c * 1.62, y - 0.04, 0.11)], 0.020, FER, 6, METAL)
        s.poly(baie_contour(0, 4.0, 4.0 + 0.866 * 3.6, 3.6, 1), (0, 0, 0.06), (1, 0, 0), (0, 1, 0), 0xE9DDC4, UNI, carte=True)
        s.boite((0, 4.05, 0.10), (3.7, 0.26, 0.22), 0xF0E4CC)
        for k in range(5):                                            # cinq petites figures au tympan
            x, hh = -1.0 + 0.5 * k, (0.75, 1.1, 1.5, 1.1, 0.75)[k]
            s.tour((x, 4.18, 0.10), [(0.0, 0.0), (0.14, 0.0), (0.10, hh * 0.6), (0.05, hh * 0.80), (0.0, hh * 0.82)], 0xF6ECD8, 9, UNI, base=np.diag([1, 1, 0.7]))
            s.boule((x, 4.18 + hh * 0.92, 0.12), 0.085, 0xF6ECD8, 8, 6)
            s.tour((x, 4.18 + hh * 0.92, 0.06), [(0.15, 0.0), (0.0, 0.01)], OR_ANCIEN, 12, OR, base=rot((1, 0, 0), math.pi / 2))
    s.solide((0.25, 3.0, 17.3), (0.5, 6.0, 0.7))
    s.solide((0.25, 3.0, 22.7), (0.5, 6.0, 0.7))


def rosace(s, x, y, r, coul):
    """Une rose, posée contre le mur : le verre brille de lui-même, les rayons de pierre se croisent devant."""
    n = 28
    disque = [(x + r * math.cos(math.tau * k / n), y + r * math.sin(math.tau * k / n)) for k in range(n)]
    s.poly(disque, (0, 0, 0.03), (1, 0, 0), (0, 1, 0), coul, VITRAIL, carte=False, ombre=False)
    s.lots[-1]["uv"] = np.array(disque) - [x, y - 1.1]
    rond = lambda rr, z: [(x + rr * math.cos(a), y + rr * math.sin(a), z) for a in np.linspace(0, math.tau, 33)[:-1]]
    for rr, e in ((r + 0.16, 0.20), (r * 0.62, 0.08), (r * 0.24, 0.08)):
        s.tube(rond(rr, 0.08), e, 0xF0E6D0, 7, UNI, True)
    for k in range(12):
        a = math.tau * k / 12
        s.tube([(x + r * 0.24 * math.cos(a), y + r * 0.24 * math.sin(a), 0.08), (x + r * math.cos(a), y + r * math.sin(a), 0.08)], 0.055, 0xF0E6D0, 5, UNI, bouts=False)
        b = a + math.pi / 12
        s.tube([(x + r * 0.81 * math.cos(b) + r * 0.145 * math.cos(t), y + r * 0.81 * math.sin(b) + r * 0.145 * math.sin(t), 0.08) for t in np.linspace(0, math.tau, 13)[:-1]], 0.045, 0xF0E6D0, 5, UNI, True)
    s.ciel((x, y, 0.4), (0, -0.3, 1), r * 1.5, r * 1.5, 220.0, mele(coul, 0xFFFFFF, 0.35))


def embleme(s, x, y, quoi, coul):
    """L'emblème d'une travée : couronne rouge, clé bleue, soleil d'or. Pour s'orienter d'un coup d'œil."""
    s.tour((x, y, 0.0), [(1.02, 0.0), (1.02, 0.08), (0.95, 0.13), (0.88, 0.08), (0.86, 0.05)], OR_ANCIEN, 30, OR, base=rot((1, 0, 0), math.pi / 2))
    s.tour((x, y, 0.0), [(0.87, 0.045), (0.0, 0.05)], coul if quoi < 2 else 0x9A2636, 30, UNI, base=rot((1, 0, 0), math.pi / 2))
    e = (1, 0, 0), (0, 1, 0)
    if quoi == 0:
        s.extruder([(-0.52, -0.30), (0.52, -0.30), (0.52, -0.12), (0.60, 0.40), (0.28, 0.06), (0.0, 0.52), (-0.28, 0.06), (-0.60, 0.40), (-0.52, -0.12)], (x, y, 0.05), *e, 0.07, 0xF2C24C, OR, carte=False)
        for k, c in ((-0.3, 0xF4ECDA), (0.0, 0x2A50B0), (0.3, 0xF4ECDA)):
            s.boule((x + k, y - 0.21, 0.13), 0.055, c, 8, 6)
    elif quoi == 1:
        s.tube([(x + 0.24 * math.cos(a), y + 0.38 + 0.24 * math.sin(a), 0.11) for a in np.linspace(0, math.tau, 17)[:-1]], 0.065, 0xF2C24C, 7, OR, True)
        s.tube([(x, y + 0.14, 0.11), (x, y - 0.62, 0.11)], 0.065, 0xF2C24C, 7, OR)
        for dy, l in ((-0.56, 0.30), (-0.34, 0.22)):
            s.boite((x + l / 2, y + dy, 0.11), (l, 0.11, 0.09), 0xF2C24C, style=OR)
    else:
        pts = []
        for k in range(24):
            a, r = math.tau * k / 24, 0.74 if k % 2 == 0 else 0.44
            pts.append((r * math.cos(a), r * math.sin(a)))
        s.extruder(pts, (x, y, 0.05), *e, 0.05, 0xF2C24C, OR, carte=False)
        s.boule((x, y, 0.09), (0.32, 0.32, 0.08), 0xF6D46A, 16, 8, OR)
        for c in (-1, 1):
            s.boule((x + c * 0.11, y + 0.06, 0.165), (0.03, 0.045, 0.015), 0x3A2A28, 7, 5)
        s.tube([(x + 0.13 * math.cos(a), y - 0.05 + 0.10 * math.sin(a), 0.160) for a in np.linspace(math.pi + 0.4, math.tau - 0.4, 7)], 0.014, 0x3A2A28, 5)


def tuyau(s, x, y, z, h, r, coul=0xC4C8CC):
    s.tour((x, y, z), [(0.0, 0.0), (r * 0.30, 0.0), (r, h * 0.13), (r, h), (r * 0.86, h), (r * 0.86, h - 0.05)], coul, 9, METAL)
    s.boite((x + r * 0.86, y + h * 0.15, z), (0.03, r * 0.9, r * 1.1), 0x2A2A32, biseau=0.0)


def orgue(s, pierre):
    bois, clair_ = 0x5E3A26, 0x7A4E30
    s.boite((2.6, 8.6, 20), (5.2, 0.5, 15.0), bois, style=BOIS)
    s.moulure([(5.2, 8.35, 12.5), (5.2, 8.35, 27.5)], [(0.0, 0.0), (0.12, 0.10), (0.16, 0.30), (0.10, 0.50), (0.0, 0.52)], clair_, BOIS, 1.0)
    for z in (14.5, 17.2, 22.8, 25.5):
        colonne(s, 4.6, z, 8.35, 0.27, pierre, 0.7, 0.8, 12)
    for k in range(3):                                                # un arc entre les colonnes
        z0, z1 = ((14.5, 17.2), (17.2, 22.8), (22.8, 25.5))[k]
        s.tube([(4.6, 7.2 + 0.95 * math.sin(a), (z0 + z1) / 2 - (z1 - z0) / 2 * math.cos(a)) for a in np.linspace(0, math.pi, 13)], 0.13, pierre, 6, UNI)
    s.boite((5.1, 9.92, 20), (0.22, 0.12, 15.0), clair_, style=BOIS)
    for k in range(30):
        s.tour((5.1, 8.85, 12.75 + 0.5 * k), [(0.05, 0.0), (0.05, 0.08), (0.03, 0.14), (0.065, 0.42), (0.03, 0.72), (0.05, 0.84), (0.05, 1.02)], clair_, 6, BOIS)
    # Le buffet : une tourelle au milieu, deux sur les côtés, les plates-faces entre elles.
    s.boite((1.4, 11.0, 20), (2.0, 4.4, 9.0), bois, style=BOIS)
    s.boite((1.4, 13.35, 20), (2.4, 0.35, 9.6), clair_, style=BOIS)
    for c in (-1, 1):
        s.boite((1.4, 12.5, 20 + c * 5.6), (2.0, 7.4, 2.0), bois, style=BOIS)
        s.boite((1.5, 16.35, 20 + c * 5.6), (2.6, 0.35, 2.5), clair_, style=BOIS)
        for k in range(5):
            a = -math.pi / 2 + math.pi * (k + 0.5) / 5
            tuyau(s, 2.25 + 0.62 * math.cos(a), 11.2, 20 + c * 5.6 + 0.80 * math.sin(a), 6.6 + 1.0 * math.cos(a), 0.16)
        s.tour((1.7, 16.52, 20 + c * 5.6), [(0.0, 0.0), (0.55, 0.0), (0.40, 0.30), (0.12, 0.60), (0.16, 0.75), (0.0, 1.0)], OR_ANCIEN, 12, OR)
        for k in range(8):
            z = 20 + c * (1.75 + 0.36 * k)
            tuyau(s, 2.32, 11.2, z, 4.6 - 0.26 * k, 0.135)
    s.boite((1.4, 15.0, 20), (2.0, 3.2, 2.6), bois, style=BOIS)
    for k in range(7):
        a = -math.pi / 2 + math.pi * (k + 0.5) / 7
        tuyau(s, 2.2 + 0.85 * math.cos(a), 11.2, 20 + 1.15 * math.sin(a), 7.0 + 1.4 * math.cos(a), 0.19)
    s.boite((1.5, 16.75, 20), (2.8, 0.35, 3.2), clair_, style=BOIS)
    ecu(s, (2.95, 17.9, 20), (0, 0, -1), (0, 1, 0), 1.5)
    for c in (-1, 1):
        lis(s, (2.95, 17.4, 20 + c * 1.2), (0, 0, -1), (0, 1, 0), 0.9)
    s.boite((3.4, 9.6, 20), (0.7, 1.1, 1.9), clair_, style=BOIS)      # la console


def chaire(s):
    bois, x, z = 0x5E3A26, 40.0, 13.35
    s.tour((x, 0, z), [(0.0, 0.0), (0.42, 0.0), (0.40, 0.14), (0.20, 0.26), (0.17, 1.35), (0.26, 1.50), (0.70, 1.95), (0.0, 1.95)], bois, 12, BOIS)
    s.tour((x, 1.95, z), [(0.0, 0.0), (0.92, 0.0), (0.96, 0.08), (0.88, 0.14), (0.88, 1.00), (0.98, 1.06), (0.98, 1.16), (0.80, 1.16), (0.80, 0.2), (0.0, 0.2)], bois, 8, BOIS, angle_vif=0.99)
    for k in range(8):
        a = math.tau * (k + 0.5) / 8
        c, si = math.cos(a), math.sin(a)
        o = np.array([x + 0.825 * c, 2.18, z + 0.825 * si])
        u = np.array([si, 0, -c])
        arc = baie_contour(0, 0.0, 0.70, 0.42, 2)
        s.tube([o + u * p + np.array([0, q, 0]) for p, q in arc[1:] + arc[:1]], 0.025, OR_ANCIEN, 5, OR)
    s.boite((x, 4.3, 12.25), (1.7, 3.0, 0.14), bois, style=BOIS)
    lis(s, (x, 4.3, 12.34), (1, 0, 0), (0, 1, 0), 1.0)
    s.tour((x, 5.55, z - 0.2), [(0.0, 0.0), (1.10, 0.0), (1.16, 0.10), (1.02, 0.22), (0.55, 0.45), (0.22, 0.95), (0.10, 1.20), (0.0, 1.5)], bois, 8, BOIS, angle_vif=0.6)
    for k in range(8):
        a = math.tau * k / 8
        s.tour((x + 1.0 * math.cos(a), 5.75, z - 0.2 + 1.0 * math.sin(a)), [(0.0, 0.0), (0.07, 0.0), (0.03, 0.12), (0.06, 0.20), (0.0, 0.34)], OR_ANCIEN, 7, OR)
    s.solide((x, 1.5, z), (1.7, 3.2, 1.7))


def stalles(s):
    bois = 0x5E3A26
    for z, v in ((13.5, 1), (26.5, -1)):
        with s.ici((69.5, 0, z), 0.0 if v > 0 else math.pi):
            s.boite((0, 0.09, 0.15), (11.2, 0.18, 1.5), fonce(bois, 0.2), style=BOIS)
            s.boite((0, 1.75, -0.48), (11.0, 3.2, 0.12), bois, style=BOIS)
            for k in range(9):
                x = -5.5 + 11.0 * k / 8
                s.extruder([(0.44, 0.18), (0.40, 0.55), (0.46, 0.92), (0.30, 1.10), (0.10, 1.12), (-0.30, 1.45), (-0.42, 1.45), (-0.42, 0.18)], (x + 0.04, 0, 0), (0, 0, 1), (0, 1, 0), -0.08, clair(bois, 0.08), BOIS, dos=True, carte=False)
                s.tour((x, 1.45, -0.36), [(0.045, 0.0), (0.03, 0.10), (0.03, 1.60), (0.06, 1.72)], clair(bois, 0.1), 7, BOIS)
                if k < 8:
                    xc = x + 0.6875
                    s.boite((xc, 0.62, -0.10), (1.24, 0.07, 0.56), clair(bois, 0.05), style=BOIS)
                    s.coussin((xc, 0.69, -0.08), (1.12, 0.09, 0.50), ROUGE, n=6.0, nu=10, nv=5)
                    arc = baie_contour(xc, 1.55, 3.05, 1.02, 1, 5)
                    s.poly(arc, (0, 0, -0.415), (1, 0, 0), (0, 1, 0), fonce(bois, 0.35), BOIS, carte=False)
                    s.tube([(a, b, -0.40) for a, b in arc[1:] + arc[:1]], 0.035, clair(bois, 0.2), 6, BOIS)
                    s.tour((xc, 2.05, -0.415), [(0.22, 0.0), (0.20, 0.03), (0.0, 0.035)], OR_ANCIEN, 12, OR, base=rot((1, 0, 0), math.pi / 2))
            s.extruder([(-0.5, 0.0), (0.10, 0.0), (0.34, 0.12), (0.34, 0.24), (-0.5, 0.24)], (-5.6, 3.22, 0), (0, 0, 1), (0, 1, 0), -11.2, clair(bois, 0.08), BOIS, dos=True, carte=False)
            for k in range(23):
                s.tour((-5.5 + 0.5 * k, 3.46, 0.26), [(0.0, 0.0), (0.05, 0.0), (0.02, 0.10), (0.05, 0.17), (0.0, 0.32)], OR_ANCIEN, 6, OR)
        s.solide((69.5, 0.5, z), (11.0, 1.0, 1.1))
        s.solide((69.5, 1.9, z - v * 0.45), (11.0, 2.8, 0.2))


def baldaquin(s, bx):
    marbre = 0x8E3434
    s.boite((bx, 0.15, 20), (7.0, 0.3, 8.0), 0xD8CCB4, style=DALLES, biseau=0.03, solide=True)
    s.boite((bx, 0.45, 20), (5.6, 0.3, 6.6), 0xD9B8A8, style=MARBRE, biseau=0.03, solide=True)
    autel(s, bx + 0.4, 20, 3.4, 1.15, 1.4, 0.60, ROUGE)
    croix(s, bx + 0.85, 1.80, 20, 1.35)
    for c in (-1, 1):
        for k in range(3):
            bougeoir(s, bx + 0.7, 1.80, 20 + c * (0.5 + 0.42 * k), 0.24, 0.34, force=6.0)
    pts = []
    for k in range(6):
        a = math.tau * (k + 0.5) / 6.0
        px, pz = bx + math.cos(a) * 2.3, 20.0 + math.sin(a) * 2.7
        pts.append((px, pz))
        s.boite((px, 1.0, pz), (0.72, 0.80, 0.72), 0xE9E2D2, -a, MARBRE)
        s.tour((px, 1.40, pz), [(0.0, 0.0), (0.34, 0.0), (0.34, 0.08), (0.27, 0.16), (0.30, 0.22), (0.235, 0.30)], 0xE9E2D2, 14, UNI)
        s.tour((px, 1.70, pz), [(0.235, 0.0), (0.245, 1.6), (0.205, 5.0)], marbre, 14, MARBRE)
        chapiteau(s, px, 6.70, pz, 0.20, OR_ANCIEN, 0.70, dore=True)
        s.solide((px, 1.0, pz), (0.7, 0.8, 0.7), -a)
        s.colonne_solide(px, 1.0, pz, 0.26, 6.4)
        # Une volute monte de chaque colonne à la couronne.
        s.tube([(bx + math.cos(a) * r, y, 20 + math.sin(a) * r * 1.17) for r, y in ((2.3, 8.05), (2.05, 8.8), (1.45, 9.5), (1.05, 10.2), (0.80, 10.9), (0.42, 11.3), (0.10, 11.4))], [0.16, 0.14, 0.12, 0.11, 0.10, 0.09, 0.08], OR_ANCIEN, 8, OR)
        s.tour((px, 8.0, pz), [(0.0, 0.0), (0.16, 0.0), (0.12, 0.12), (0.24, 0.30), (0.14, 0.50), (0.0, 0.52)], OR_ANCIEN, 10, OR)
    n = 36
    for (r0, r1, y0_, y1_, coul, st) in ((2.62, 2.62, 7.40, 7.55, OR_ANCIEN, OR), (2.62, 2.80, 7.55, 7.75, 0xE9E2D2, MARBRE), (2.80, 2.84, 7.75, 8.0, OR_ANCIEN, OR)):
        s.nappe(lambda t, k: np.array([bx + (r0 + (r1 - r0) * k) * math.cos(-t * math.tau), y0_ + (y1_ - y0_) * k, 20 + 1.17 * (r0 + (r1 - r0) * k) * math.sin(-t * math.tau)]), n, 1, coul, st, carte=False)
        s.nappe(lambda t, k: np.array([bx + (2.05) * math.cos(t * math.tau), 7.40 + 0.6 * k, 20 + 1.17 * 2.05 * math.sin(t * math.tau)]), n, 1, OR_ANCIEN, OR, carte=False) if y0_ == 7.40 else None
    for y in (7.40, 8.0):
        s.nappe(lambda t, k: np.array([bx + (2.05 + 0.79 * k) * math.cos(t * math.tau), y, 20 + 1.17 * (2.05 + 0.79 * k) * math.sin(t * math.tau)]), n, 1, 0xE9E2D2, UNI, carte=False, envers=y > 7.5)
    s.boule((bx, 11.75, 20), 0.36, OR_ANCIEN, 16, 10, OR)
    croix(s, bx, 12.05, 20, 1.0)
    for k in range(24):                                                # les glands du dais
        a = math.tau * k / 24
        s.tour((bx + 2.55 * math.cos(a), 7.08, 20 + 1.17 * 2.55 * math.sin(a)), [(0.0, 0.0), (0.055, 0.02), (0.03, 0.20), (0.05, 0.25), (0.0, 0.33)], ROUGE, 6, VELOURS)


# --- Le Grand Théâtre ------------------------------------------------------------------------------------------------------

BORDEAUX, ROUGE_TH, IVOIRE_TH, OR_TH = 0x6E1E2C, 0x8E2434, 0xF3E6CC, 0xD9B05A


def siege(s, x, z, releve=False):
    """Un fauteuil de parterre tourné vers la scène (+x) : dossier courbe, velours, accoudoir doré."""
    velours = mele(ROUGE_TH, BORDEAUX, 0.5 * alea(x * 3.1 + z * 1.7))
    larg = 0.52

    def dos(a, b, e):
        u = (a - 0.5)
        y = 0.40 + 0.70 * b - 0.09 * (2 * u) ** 4 * (b > 0.99)
        return np.array([x - 0.24 - 0.13 * b - 0.05 * (1 - (2 * u) ** 2) + e + (0.03 * math.sin(math.pi * b) * (1 - (2 * u) ** 2) if e > 0 else 0.0), y, z - u * larg])
    s.nappe(lambda a, b: dos(a, b, 0.055), 5, 3, velours, VELOURS, carte=False)
    s.nappe(lambda a, b: dos(1 - a, b, -0.035), 4, 2, 0x5A3426, BOIS, carte=False)
    s.nappe(lambda a, b: dos(a, 1.0, 0.055 - 0.09 * b) + [0, 0.012 * math.sin(math.pi * b), 0], 5, 1, OR_TH, OR, carte=False)
    if releve:
        s.boite((x - 0.13, 0.60, z), (0.09, 0.42, 0.48), velours, style=VELOURS, biseau=0.025)
    else:
        s.boite((x + 0.02, 0.435, z), (0.48, 0.11, 0.49), clair(velours, 0.05), style=VELOURS, biseau=0.03, sans="y")
    s.boite((x - 0.02, 0.20, z), (0.34, 0.36, 0.40), 0x3A2222, biseau=0.0, sans="yY")


# Les vrais personnages, au bord de l'allée : (rang, côté, place depuis l'allée, qui). Les autres sont simplifiés.
AU_BORD = ((1, 1, 0, "passant_1"), (2, -1, 0, "passant_3"), (3, 1, 1, "passant_6"), (3, 1, 0, "passant_4"),
           (5, -1, 1, "passant_8"), (6, 1, 0, "passant_2"), (7, -1, 0, "passant_5"), (8, 1, 0, "passant_7"))


def rang_sieges(s, x, z0, z1, n, rang, cote):
    """Un demi-rang ; la dernière place est au bord de l'allée. `cote` : -1 vers z = 0, 1 vers z = 22."""
    for k in range(n):
        z = z0 + (z1 - z0) * k / (n - 1)
        vrai = next((v for v in AU_BORD if v[0] == rang and v[1] == cote and v[2] == n - 1 - k), None)
        cache = rang == 4 and cote < 0 and k == n - 1                # celui du haut-parleur reste vide
        a = alea(x * 1.3 + z * 7.7)
        siege(s, x, z, releve=a < 0.10 and vrai is None and not cache)
        if vrai:
            s.fiche.setdefault("vrais", []).append([round(x, 3), round(z, 3), vrai[3]])
        elif a > 0.62 and not cache:
            s.fiche.setdefault("public", []).append([round(x, 3), round(z, 3), int(alea(x * 4.1 + z * 3.3) * len(PUBLIC))])
    pas = (z1 - z0) / (n - 1)
    for k in range(n + 1):                                            # les accoudoirs, communs à deux sièges
        z = z0 - pas / 2 + pas * k
        s.boite((x - 0.02, 0.655, z), (0.46, 0.035, 0.055), OR_TH, style=OR, biseau=0.0, sans="yx")
        s.boite((x - 0.02, 0.33, z), (0.40, 0.62, 0.030), 0x5A3426, style=BOIS, biseau=0.0, sans="yY") if k in (0, n) else s.boite((x + 0.14, 0.33, z), (0.05, 0.62, 0.030), 0x5A3426, style=BOIS, biseau=0.0, sans="yYx")
    zc, l = (z0 + z1) / 2, abs(z1 - z0) + 0.56
    s.solide((x, 0.24, zc), (0.5, 0.48, l))
    s.solide((x - 0.27, 0.58, zc), (0.12, 1.1, l))


def balcon(s, chemin, y, dehors, lampes=True):
    """Un rang de loges : la dalle, le garde-corps bombé ivoire et or, la main courante de velours, les globes.
    `chemin` : la ligne du garde-corps (x, z), la salle à sa gauche."""
    pts = [np.array([a, y, b], float) for a, b in chemin]
    prof = [(0.0, -0.34), (0.10, -0.32), (0.05, -0.20), (0.12, -0.05), (0.20, 0.18), (0.22, 0.40), (0.16, 0.62), (0.08, 0.74), (0.12, 0.80), (0.12, 0.86), (0.0, 0.88)]
    s.moulure(pts, prof[2:8], IVOIRE_TH, UNI, 1.0)
    s.moulure(pts, prof[:3], OR_TH, OR, 1.0)
    s.moulure(pts, prof[7:], OR_TH, OR, 1.0)
    s.moulure(pts, [(0.13, 0.86), (0.15, 0.92), (0.10, 0.97), (-0.06, 0.97), (-0.08, 0.86)], ROUGE_TH, VELOURS, 1.0)
    s.moulure(pts, [(-0.02, 0.88), (-0.02, -0.02)][::-1], BORDEAUX, PAPIER, -1.0)
    # Médaillons et guirlandes.
    for a, b in zip(pts[:-1], pts[1:]):
        l = np.linalg.norm(b - a)
        d = _unit(b - a)
        n = np.cross([0, 1, 0], d)
        nb = max(1, int(round(l / 1.65)))
        for k in range(nb):
            m = a + d * l * (k + 0.5) / nb
            base = np.stack([d, [0, 1, 0], np.cross(d, [0, 1, 0])], 1)
            w = np.cross(d, [0, 1, 0])
            face = m + n * 0.215 + np.array([0, 0.30, 0])
            bb = np.stack([-d, np.array([0, 1.0, 0]), n], 1)
            s.tour(face, [(0.165, 0.0), (0.16, 0.022), (0.135, 0.028), (0.12, 0.012)], OR_TH, 14, OR, base=bb @ rot((1, 0, 0), math.pi / 2))
            s.tour(face, [(0.122, 0.010), (0.0, 0.030)], ROUGE_TH, 12, UNI, base=bb @ rot((1, 0, 0), math.pi / 2))
            for c in (-1, 1):
                s.tube([face + d * c * (0.17 + 0.50 * t) + np.array([0, 0.09 - 0.17 * math.sin(math.pi * t), 0]) + n * 0.01 for t in np.linspace(0, 1, 7)], [0.016, 0.022, 0.028, 0.030, 0.028, 0.022, 0.016], OR_TH, 5, OR)
            if lampes:
                q = a + d * l * k / nb + n * 0.27 + np.array([0, 0.64, 0])
                s.tube([q - n * 0.10 - [0, 0.12, 0], q - [0, 0.10, 0], q - [0, 0.04, 0]], 0.012, OR_TH, 5, OR)
                s.boule(q + [0, 0.05, 0], 0.075, 0xFFE9B8, 10, 7, LUMIERE)
                s.lots[-1]["vitre"] = True


def theatre(s):
    contour = [(0, 0), (30, 0), (30, 22), (0, 22)]
    h = 12.0
    coque(s, contour, h, [0x7A2432, 0x5E8FBE, 0x7A2432, 0x7A2432], 0x7A4A34, 0xE9DAB8, [PAPIER, UNI, PAPIER, PAPIER], CHEVRON)
    s.fiche.update(milieu=11.0, soleil=[0.55, -0.80, 0.12], forces=[[0.62, 0.58, 0.55], [1.0, 1.0, 1.0]])
    porte_theatre(s, 11.0)
    # Le bas des murs : lambris ivoire à filets d'or, puis le damas rouge entre des pilastres.
    for i, l in ((0, 20.6), (2, 20.6), (3, 22.0)):
        with sur_mur(s, contour, i):
            d = 9.4 if i == 2 else 0.0
            for x0, x1 in (((d, d + l),) if i != 3 else ((0.0, 9.6), (12.4, 22.0))):
                s.rect((x0, 0, 0.012), (x1 - x0, 0, 0), (0, 1.25, 0), IVOIRE_TH, UNI)
                nb = max(1, int(round((x1 - x0) / 1.05)))
                pas = (x1 - x0) / nb
                for k in range(nb):
                    s.cadre((x0 + k * pas + 0.10, 0.28, 0.012), (pas - 0.20, 0, 0), (0, 0.78, 0), 0.035, OR_TH, 0.018, OR)
                s.moulure([(x0, 1.25, 0), (x1, 1.25, 0)], [(0.012, -0.05), (0.05, -0.02), (0.06, 0.03), (0.0, 0.06)], OR_TH, OR, -1.0)
                s.moulure([(x0, 0, 0), (x1, 0, 0)], [(0.05, 0.0), (0.05, 0.15), (0.03, 0.19), (0.0, 0.20)], 0x5A3426, BOIS, -1.0)
            for k in range(6 if i != 3 else 4):
                x = d + 1.5 + 3.45 * k if i != 3 else (2.4, 7.2, 14.8, 19.6)[k]
                if x > d + l - 0.6:
                    continue
                applique(s, x, 2.75)
    s.ciel((11, 11.0, 11), (0, -1, 0), 12.0, 12.0, 260.0, 0xFFD9A0, JOUR)               # la lueur du lustre au plafond
    # Les deux rangs de loges en fer à cheval.
    for y, r in ((4.55, 0.0), (8.05, 0.12)):
        a, b, c = 1.95 + r, 1.85 + r, 20.15 - r
        coins = [(19.6, b)] + [(a + 2.2 - 2.2 * math.sin(t), b + 2.2 - 2.2 * math.cos(t)) for t in np.linspace(0, math.pi / 2, 6)] + \
                [(a + 2.2 - 2.2 * math.cos(t), c - 2.2 + 2.2 * math.sin(t)) for t in np.linspace(0, math.pi / 2, 6)] + [(19.6, c)]
        # Le chemin va de la scène (côté jardin) vers le fond, puis revient : la salle est à gauche.
        balcon(s, coins, y, None, True)
        dessus = coins + [(19.6, 22.0), (0.0, 22.0), (0.0, 0.0), (19.6, 0.0)]
        s.poly([(z, x) for x, z in dessus], (0, y - 0.02, 0), (0, 0, 1), (1, 0, 0), BORDEAUX, TISSU, carte=True)
        s.poly(dessus, (0, y - 0.32, 0), (1, 0, 0), (0, 0, 1), IVOIRE_TH, UNI, carte=True)
        for k in range(9):                                            # des consoles sous la dalle, et une cloison par loge
            x = 2.8 + 2.0 * k
            for z, v in ((0.0, 1), (22.0, -1)):
                s.extruder([(0, 0), (1.5, 0), (1.35, -0.12), (0.5, -0.30), (0.12, -0.75), (0, -0.85)], (x - 0.06 if v > 0 else x + 0.06, y - 0.32, z), (0, 0, v), (0, 1, 0), -0.12, OR_TH, OR, dos=True, carte=False)
                s.extruder([(0, 0), (1.75, 0), (1.70, 0.80), (1.30, 1.20), (0.9, 2.3), (0.0, 2.6)], (x - 0.05 if v > 0 else x + 0.05, y, z), (0, 0, v), (0, 1, 0), -0.10, IVOIRE_TH, UNI, dos=True, carte=False)
                if k < 8 and alea(k * 3.1 + y + z) < 0.62:             # des ombres d'abonnés au fond des loges
                    abonne(s, x + 0.65 + 0.6 * alea(k + y), y, z + v * 1.15, 0.0, k + int(y) * 9 + int(z))
        s.solide(((19.6 + 0) / 2, y - 0.1, 0.95), (19.6, 0.4, 1.9))
        s.solide(((19.6 + 0) / 2, y - 0.1, 21.05), (19.6, 0.4, 1.9))
        s.solide((0.95, y - 0.1, 11), (1.9, 0.4, 18.4))
    scene(s)
    for rang in range(10):
        x = 5.2 + rang * 1.3
        rang_sieges(s, x, 2.4, 8.4, 11, rang, -1)
        rang_sieges(s, x, 19.6, 13.6, 11, rang, 1)
    # Le tapis de l'allée centrale, ses tringles et ses veilleuses.
    s.rect((2.2, 0.008, 12.2), (18.2, 0, 0), (0, 0, -2.4), ROUGE_TH, PAPIER, carte=True)
    for z in (9.86, 12.14):
        s.rect((2.2, 0.010, z + 0.05), (18.2, 0, 0), (0, 0, -0.10), OR_TH, UNI, carte=True)
    for rang in range(0, 10, 2):
        for z in (8.72, 13.28):
            s.boite((5.18 + rang * 1.3, 0.24, z), (0.10, 0.05, 0.02), 0xFFE2A0, style=LUMIERE, biseau=0.0)
    regie(s)
    plafond_theatre(s, h)
    # Un haut-parleur caché sous un fauteuil vide, au bord de l'allée.
    s.boite((10.42, 0.62, 8.40), (0.34, 0.25, 0.30), 0x24242C, biseau=0.02)
    for k, (dy, r) in enumerate(((-0.03, 0.075), (0.085, 0.030))):
        s.tour((10.592, 0.62 + dy, 8.40), [(r, 0.0), (r * 0.8, 0.010), (r * 0.3, 0.002), (0.0, 0.012)], (0xF26AD0, 0x3AE0C8)[k], 14, UNI, base=rot((0, 0, 1), -math.pi / 2))
    s.solide((10.42, 0.62, 8.40), (0.36, 0.26, 0.32))


def abonne(s, x, y, z, angle, g):
    """Une silhouette assise au fond d'une loge : à peine un buste et une tête dans la pénombre."""
    c = (0x4A3A5A, 0x6A3A3A, 0x3A4A5A, 0x5A4A3A, 0x3E5046)[g % 5]
    s.tour((x, y + 0.45, z), [(0.0, 0.0), (0.21, 0.0), (0.22, 0.25), (0.19, 0.50), (0.09, 0.60), (0.06, 0.66), (0.0, 0.68)], c, 10, UNI, base=np.diag([0.75, 1.0, 1.05]))
    s.boule((x + 0.01, y + 1.24, z), (0.115, 0.135, 0.11), 0xE9C6AC, 10, 7)
    s.boule((x - 0.025, y + 1.29, z), (0.128, 0.120, 0.128), (0x2E2430, 0x6E4A30, 0xC9A060, 0x8A8A94)[g % 4], 10, 7)


def applique(s, x, y):
    """Une applique à deux branches entre les panneaux de damas (dans le repère d'un mur)."""
    s.tour((x, y, 0.0), [(0.10, 0.0), (0.09, 0.03), (0.04, 0.05), (0.0, 0.055)], OR_TH, 12, OR, base=rot((1, 0, 0), math.pi / 2))
    s.extruder([(0.0, 0.42), (0.07, 0.26), (0.05, 0.10), (0.09, -0.05), (0.0, -0.30), (-0.09, -0.05), (-0.05, 0.10), (-0.07, 0.26)], (x, y, 0.0), (1, 0, 0), (0, 1, 0), 0.03, OR_TH, OR, carte=False)
    for c in (-1, 1):
        s.tube([(x, y, 0.04), (x + c * 0.10, y - 0.07, 0.14), (x + c * 0.20, y - 0.02, 0.18), (x + c * 0.21, y + 0.06, 0.18)], 0.012, OR_TH, 5, OR)
        s.tour((x + c * 0.21, y + 0.06, 0.18), [(0.0, 0.0), (0.035, 0.012), (0.035, 0.02), (0.014, 0.022), (0.014, 0.11), (0.0, 0.11)], IVOIRE_TH, 8, UNI)
        s.boule((x + c * 0.21, y + 0.205, 0.18), (0.028, 0.045, 0.028), 0xFFE9B8, 8, 6, LUMIERE)
    s.lampe((x, y + 0.16, 0.36), 26.0, 0xFFC078, 0.12, JOUR)


def porte_theatre(s, milieu):
    with s.ici((0, 0, milieu), math.pi / 2):
        for c in (-1, 1):
            s.boite((c * 0.48, 1.40, 0.03), (0.95, 2.80, 0.07), ROUGE_TH, style=VELOURS, biseau=0.02)
            for i in range(3):
                for j in range(8):
                    s.boule((c * 0.48 - 0.30 + 0.30 * i, 0.30 + 0.32 * j, 0.068), 0.016, OR_TH, 6, 4, OR)
            s.tour((c * 0.62, 1.95, 0.066), [(0.17, 0.0), (0.16, 0.02), (0.13, 0.02), (0.12, 0.004)], OR_TH, 18, OR, base=rot((1, 0, 0), math.pi / 2))      # les hublots
            s.tour((c * 0.62, 1.95, 0.066), [(0.125, 0.005), (0.0, 0.006)], 0xFFE2A8, 18, LUMIERE, base=rot((1, 0, 0), math.pi / 2))
            s.tube([(c * 0.10, 1.0, 0.12), (c * 0.10, 1.45, 0.12)], 0.018, OR_TH, 7, OR)
        s.moulure([(-1.0, 0, 0.0), (-1.0, 2.85, 0.0), (1.0, 2.85, 0.0), (1.0, 0, 0.0)], [(0.0, 0.07), (-0.05, 0.12), (-0.14, 0.10), (-0.20, 0.05), (-0.22, 0.0)], OR_TH, OR, -1.0, (0, 0, 1), carte=False)
        s.extruder([(-1.05, 0.0), (1.05, 0.0), (0.92, 0.22), (0.45, 0.30), (0.22, 0.55), (0.0, 0.62), (-0.22, 0.55), (-0.45, 0.30), (-0.92, 0.22)], (0, 3.05, 0.0), (1, 0, 0), (0, 1, 0), 0.10, IVOIRE_TH, UNI, carte=False)
        masque(s, 0.0, 3.32, 0.11, 0.20, True)


def masque(s, x, y, z, k, rit):
    """Un masque de théâtre, qui rit ou qui pleure (il regarde vers +z)."""
    c = [(a * k, b * k) for a, b in [(-0.8, 0.75), (0.0, 0.95), (0.8, 0.75), (0.85, 0.1), (0.62, -0.55), (0.0, -1.0), (-0.62, -0.55), (-0.85, 0.1)]]
    s.extruder(c, (x, y, z), (1, 0, 0), (0, 1, 0), 0.10 * k, 0xF2D48A, OR, carte=False)
    for sx in (-1, 1):
        s.boule((x + sx * 0.36 * k, y + 0.26 * k, z + 0.10 * k), (0.19 * k, 0.09 * k, 0.03 * k), 0x2A1820, 10, 6, base=rot((0, 0, 1), sx * (0.35 if rit else -0.45)))
    a0, a1 = (math.pi + 0.35, math.tau - 0.35) if rit else (0.35, math.pi - 0.35)
    yb = y - (0.18 if rit else 0.62) * k
    s.tube([(x + 0.42 * k * math.cos(a), yb + 0.36 * k * math.sin(a), z + 0.11 * k) for a in np.linspace(a0, a1, 9)], [q * k for q in (0.03, 0.08, 0.11, 0.13, 0.13, 0.13, 0.11, 0.08, 0.03)], 0x2A1820, 6)


def scene(s):
    # Le plateau, sa rampe, le trou du souffleur.
    s.boite((25.5, 0.55, 11), (9.0, 1.1, 22.0), 0x6A4430, style=PARQUET, sans="yXzZ", fil=0)
    s.solide((25.5, 0.55, 11), (9.0, 1.1, 22.0))
    s.moulure([(21.0, 0.0, 22.0), (21.0, 0.0, 0.0)], [(0.012, 0.0), (0.012, 0.10), (0.05, 0.12), (0.05, 0.18), (0.015, 0.20), (0.015, 0.92), (0.06, 0.96), (0.09, 1.02), (0.09, 1.09), (0.0, 1.115)], IVOIRE_TH, UNI, 1.0)
    for k in range(17):
        z = 0.65 + 1.294 * k
        if abs(z - 1.55) < 0.7:
            continue
        s.cadre((20.985, 0.28, z - 0.48), (0, 0, 0.96), (0, 0.56, 0), 0.04, OR_TH, 0.02, OR)
        s.boule((20.97, 0.56, z), (0.03, 0.11, 0.11), OR_TH, 12, 8, OR)
    for k in range(24):                                               # les coquilles de la rampe
        z = 1.5 + 0.826 * k
        if abs(z - 11) < 1.0:
            continue
        s.nappe(lambda a, b, z=z: np.array([21.22 - 0.09 * math.cos(math.pi * (b - 0.5)) , 1.105 + 0.15 * b, z + 0.13 * (2 * a - 1) * (1 - 0.35 * b * b)]), 6, 3, OR_TH, OR, carte=False)
        s.nappe(lambda a, b, z=z: np.array([21.235 - 0.09 * math.cos(math.pi * (b - 0.5)) , 1.105 + 0.15 * b, z + 0.13 * (1 - 2 * a) * (1 - 0.35 * b * b)]), 6, 3, 0xF6E2B4, UNI, carte=False)
        s.boule((21.28, 1.14, z), 0.035, 0xFFEFC4, 8, 6, LUMIERE)
    for z in (4.0, 8.0, 14.0, 18.0):
        s.ciel((21.42, 1.22, z), (0.9, 0.45, 0), 0.25, 3.4, 26.0, 0xFFC67A, LAMPES)
    s.nappe(lambda a, b: np.array([21.55 - 0.72 * math.cos(math.pi * (a - 0.5)) * math.sin(math.pi / 2 * (0.15 + 0.85 * b)) * 0.95, 1.10 + 0.60 * math.cos(math.pi / 2 * (0.02 + 0.98 * b) ) * (1 + 0.05 * math.cos(a * math.pi * 14)), 11 + 0.86 * math.sin(math.pi * (a - 0.5)) * math.sin(math.pi / 2 * (0.15 + 0.85 * b))]), 28, 7, OR_TH, OR, carte=False, envers=True)
    s.nappe(lambda a, b: np.array([21.56 - 0.66 * math.cos(math.pi * (a - 0.5)) * math.sin(math.pi / 2 * (0.15 + 0.85 * b)) * 0.95, 1.09 + 0.55 * math.cos(math.pi / 2 * (0.02 + 0.98 * b)), 11 + 0.80 * math.sin(math.pi * (a - 0.5)) * math.sin(math.pi / 2 * (0.15 + 0.85 * b))]), 16, 6, 0x3A2420, UNI, carte=False)
    s.solide((21.35, 1.36, 11), (0.85, 0.52, 1.5))
    # L'escalier de scène, côté jardin.
    for k in range(4):
        hh = 0.28 + k * 0.275
        s.boite((19.55 + k * 0.42, hh / 2, 1.55), (0.42, hh, 0.9), 0x7A4E36, style=BOIS, solide=True)
        s.boite((19.55 + k * 0.42, hh + 0.004, 1.55), (0.40, 0.010, 0.62), ROUGE_TH, style=TISSU, biseau=0.0)
    s.tube([(19.40, 0.95, 2.02), (20.95, 1.98, 2.02)], 0.026, OR_TH, 7, OR)
    for k in range(4):
        s.tube([(19.55 + 0.42 * k, 0.28 + 0.275 * k, 2.02), (19.55 + 0.42 * k, 1.05 + 0.277 * k, 2.02)], 0.016, OR_TH, 6, OR)
    # Le cadre de scène : deux pilastres cannelés, la grande arche, le lambrequin.
    for z, v in ((0.5, 1), (21.5, -1)):
        s.boite((21.3, 5.6, z), (0.62, 9.0, 1.0), IVOIRE_TH, sans="y")
        for k in range(4):
            s.boite((20.985, 5.7, z - 0.30 + 0.20 * k), (0.02, 6.8, 0.085), OR_TH, style=OR, biseau=0.006)
        s.boite((21.3, 1.45, z), (0.76, 0.70, 1.12), OR_TH, style=OR, biseau=0.04)
        s.boite((21.3, 9.35, z), (0.80, 0.42, 1.16), OR_TH, style=OR, biseau=0.05)
        s.solide((21.3, 6.0, z), (0.8, 12.0, 1.0))
    s.solide((21.3, 10.4, 11), (0.8, 3.4, 22.0))
    arche = [(0.0, 12.0), (0.0, 9.5)] + [(1.0, 9.5)] + [(11 - 10 * math.cos(a), 9.1 + 1.0 * math.sin(a)) for a in np.linspace(0, math.pi, 17)] + [(21.0, 9.5), (22.0, 9.5), (22.0, 12.0)]
    s.poly([(z, y) for z, y in arche], (21.0, 0, 0), (0, 0, 1), (0, 1, 0), IVOIRE_TH, UNI, carte=True)
    a = np.linspace(0, math.pi, 33)
    s.tube([(20.96, 9.1 + 1.0 * math.sin(t), 11 - 10 * math.cos(t)) for t in a], 0.12, OR_TH, 8, OR)
    s.tube([(20.98, 9.45 + 1.0 * math.sin(t), 11 - 10.0 * math.cos(t)) for t in a], 0.05, OR_TH, 6, OR)
    for k in range(15):                                                # des rosaces le long de l'arche
        t = math.pi * (k + 0.5) / 15
        if abs(t - math.pi / 2) < 0.18:
            continue
        q = np.array([20.985, 9.95 + 0.95 * math.sin(t), 11 - 9.6 * math.cos(t)])
        s.tour(q, [(0.16, 0.0), (0.13, 0.035), (0.05, 0.03), (0.0, 0.055)], OR_TH, 10, OR, base=rot((0, 0, 1), math.pi / 2))
    with s.ici((20.90, 10.75, 11), -math.pi / 2):                       # le cartouche : les armes et les deux masques
        ecu(s, (0, 0.1, 0.02), (1, 0, 0), (0, 1, 0), 1.5)
        for c in (-1, 1):
            masque(s, c * 1.55, 0.05, 0.05, 0.52, c > 0)
            s.tube([(c * (0.72 + 0.35 * t), -0.62 + 0.30 * math.sin(t * 2.2), 0.06) for t in np.linspace(0, 5.5, 12)], [0.05, 0.07, 0.07, 0.06, 0.06, 0.07, 0.07, 0.06, 0.05, 0.05, 0.04, 0.02], OR_TH, 6, OR)
        s.extruder([(-0.62, 0.0), (0.62, 0.0), (0.70, 0.42), (0.35, 0.16), (0.0, 0.55), (-0.35, 0.16), (-0.70, 0.42)], (0, 0.80, 0.03), (1, 0, 0), (0, 1, 0), 0.09, OR_TH, OR, carte=False)
    # Le lambrequin de velours et sa frange.
    for k in range(9):
        z0, z1 = 1.0 + 20.0 * k / 9, 1.0 + 20.0 * (k + 1) / 9
        bas = lambda t: 8.55 - 0.62 * math.sin(math.pi * t)
        s.nappe(lambda t, b, z0=z0, z1=z1: np.array([21.32 - 0.10 * math.sin(math.pi * b) - 0.05 * math.sin((1 - b) * 16 + 3 * math.sin(math.pi * t)) * math.sin(math.pi * t), bas(t) + (9.9 - bas(t)) * b, z0 + (z1 - z0) * t]), 12, 12, 0x9A2434, VELOURS, carte=False)
        s.nappe(lambda t, b, z0=z0, z1=z1: np.array([21.29, bas(t) - 0.17 * (1 - b), z0 + (z1 - z0) * t]), 12, 1, OR_TH, OR, carte=False)
        s.tour((21.27, 8.30, z0), [(0.0, 0.0), (0.05, 0.02), (0.03, 0.22), (0.06, 0.28), (0.0, 0.36)], OR_TH, 8, OR)
    decor(s)


def decor(s):
    """La toile et les châssis de la pièce : le château de carton, les arbres plats, les nuages à ficelle, le trône."""
    s.rect((29.75, 1.1, 1.5), (0, 0, 19.0), (0, 8.4, 0), 0x8FC2E4, UNI)
    for k, (z, y, l) in enumerate(((4.0, 7.0, 2.6), (10.0, 7.9, 3.0), (17.0, 7.2, 2.4))):
        c = []
        for i in range(12):
            a = math.pi * i / 11
            c.append((l / 2 * math.cos(a), l * 0.26 * math.sin(a) * (1 + 0.28 * abs(math.sin(a * 3.5)))))
        s.extruder([(-p, q) for p, q in c], (29.55 - 0.1 * k, y, z), (0, 0, 1), (0, 1, 0), 0.05, 0xFBF7EC, UNI, dos=False)
        for d in (-0.8, 0.8):
            s.tube([(29.5 - 0.1 * k, y + 0.4, z + d * 0.6), (29.5 - 0.1 * k, 11.5, z + d * 0.6)], 0.008, 0xE8DCC0, 3, bouts=False)
    def plat(pts, x, coul, ep=0.06, st=UNI):                         # une plaque découpée, face à la salle
        s.extruder(pts, (x, 1.1, 0), (0, 0, 1), (0, 1, 0), ep, coul, st, dos=False)
    plat([(1.5, 0.0), (20.5, 0.0), (20.5, 1.6), (17.5, 2.3), (14.0, 1.7), (11.0, 2.4), (7.5, 1.8), (4.0, 2.5), (1.5, 1.7)], 29.45, 0x8DB06A)
    mur, toit, trait = 0xE9DDC0, 0x5E7296, 0x6E6252
    plat([(6.6, 0.0), (15.4, 0.0), (15.4, 3.6), (15.0, 3.6), (15.0, 3.2)] + [q for k in range(9) for q in ((14.8 - 0.9 * k, 3.2), (14.8 - 0.9 * k, 3.65), (14.35 - 0.9 * k, 3.65), (14.35 - 0.9 * k, 3.2))] + [(6.6, 3.2)], 29.20, mur)
    for z in (6.2, 15.8):
        plat([(z - 1.1, 0.0), (z + 1.1, 0.0), (z + 1.1, 4.6), (z + 1.35, 4.8), (z + 1.35, 5.2), (z - 1.35, 5.2), (z - 1.35, 4.8), (z - 1.1, 4.6)], 29.0, clair(mur, 0.15))
        plat([(z - 1.5, 5.2), (z + 1.5, 5.2), (z, 7.3)], 28.95, toit)
        for y in (1.4, 3.2):
            plat(baie_contour(z, y, y + 0.95, 0.5, 2), 28.92, 0x3A4460, 0.04)
        s.tube([(28.95, 8.35, z), (28.95, 9.1, z)], 0.02, OR_TH, 5, OR)
        plat([(z, 7.55), (z + 0.75, 7.75), (z, 7.98)], 28.93, ROUGE_TH, 0.02)
    plat(baie_contour(11, 0.0, 2.5, 1.9, 2), 29.10, 0x6A4430, 0.05, BOIS)
    s.tube([(29.02, 1.1 + b, a) for a, b in baie_contour(11, 0.0, 2.5, 1.9, 2)[1:] + [(10.05, 0.0)]], 0.06, trait, 6)
    for z in (8.4, 13.6):
        plat(baie_contour(z, 1.2, 2.3, 0.6, 2), 29.12, 0x3A4460, 0.04)
    for z, k in ((3.0, 1.15), (19.0, 1.0)):                             # les arbres de carton et leur béquille
        plat([(z - 0.16 * k, 0.0), (z + 0.16 * k, 0.0), (z + 0.12 * k, 2.4 * k), (z - 0.12 * k, 2.4 * k)], 28.6, 0x7A5236)
        plat([(z + k * 1.35 * math.cos(a) * (1 + 0.10 * math.cos(7 * a)), (3.55 + 1.45 * math.sin(a) * (1 + 0.10 * math.cos(7 * a))) * k) for a in np.linspace(0, math.tau, 43)[:-1]], 28.55, 0x4F8A52)
        plat([(z - 0.25 * k + k * 0.80 * math.cos(a) * (1 + 0.10 * math.cos(5 * a)), (3.85 + 0.85 * math.sin(a) * (1 + 0.10 * math.cos(5 * a))) * k) for a in np.linspace(0, math.tau, 31)[:-1]], 28.52, 0x76AA5E)
        for i in range(6):
            s.boule((28.50, 1.1 + (2.9 + 1.3 * alea(i + z)) * k, z + (alea(i * 3 + z) - 0.5) * 1.8 * k), (0.03, 0.11, 0.11), 0xD8402E, 8, 6)
    # Les pendrillons des coulisses.
    for x in (23.4, 26.4):
        rideau(s, (x, 2.3), (x, 0.1), 1.1, 9.2, BORDEAUX, 6, 0.08, nv=4)
        rideau(s, (x, 21.9), (x, 19.7), 1.1, 9.2, BORDEAUX, 6, 0.08, nv=4)
    # Le trône de la pièce, trop doré pour être honnête.
    with s.ici((27.1, 1.1, 11), -math.pi / 2):
        s.boite((0, 0.10, 0), (1.5, 0.20, 1.3), 0x8E2434, style=TISSU, solide=True)
        for a in (-0.42, 0.42):
            for b in (-0.30, 0.34):
                s.tour((a, 0.20, b), [(0.05, 0.0), (0.065, 0.06), (0.03, 0.12), (0.05, 0.36)], OR_TH, 9, OR)
            s.tube([(a, 0.62, -0.34), (a, 1.02, -0.30), (a, 1.02, 0.18), (a, 0.94, 0.36), (a, 0.80, 0.40)], [0.05, 0.05, 0.055, 0.06, 0.05], OR_TH, 9, OR)
            s.boule((a, 0.84, 0.43), 0.085, OR_TH, 10, 7, OR)
            s.tour((a * 1.05, 0.55, -0.38), [(0.05, 0.0), (0.05, 1.75), (0.09, 1.80), (0.05, 1.88), (0.10, 2.0), (0.0, 2.14)], OR_TH, 10, OR)
        s.boite((0, 0.60, 0.02), (0.92, 0.12, 0.80), OR_TH, style=OR, biseau=0.03)
        s.coussin((0, 0.71, 0.03), (0.80, 0.18, 0.74), 0xB22A3E, n=4.0)
        dos = [(-0.44, 0.0), (0.44, 0.0), (0.44, 1.35), (0.30, 1.50), (0.20, 1.78), (0.0, 1.95), (-0.20, 1.78), (-0.30, 1.50), (-0.44, 1.35)]
        s.extruder(dos, (0, 0.62, -0.44), (1, 0, 0), (0, 1, 0), 0.08, OR_TH, OR, dos=True, carte=False)
        s.coussin((0, 1.28, -0.36), (0.68, 1.10, 0.12), 0xB22A3E, n=5.0)
        lis(s, (0, 2.12, -0.36), (1, 0, 0), (0, 1, 0), 0.42, 0xF2D48A)
        for i in range(9):
            a = math.pi * i / 8
            s.boule((0.40 * math.cos(a), 1.92 + 0.10 * math.sin(a) + 0.45 * math.sin(a), -0.37), 0.035, (0xB0203A, 0x2E5AA8, 0x2E8A5E)[i % 3], 7, 5, METAL)
        s.solide((0, 0.75, 0), (0.95, 1.3, 0.85))
        s.solide((0, 1.6, -0.40), (0.95, 2.4, 0.16))
    # Les herses : des projecteurs ambrés au-dessus du plateau.
    s.tube([(22.6, 9.6, 1.5), (22.6, 9.6, 20.5)], 0.04, 0x2A2A32, 6, METAL)
    for k in range(9):
        z = 2.6 + 2.1 * k
        s.tour((22.6, 9.22, z), [(0.12, 0.0), (0.13, 0.10), (0.09, 0.26), (0.0, 0.30)], 0x2A2A32, 10, METAL, base=rot((0, 0, 1), 0.35))
        s.boule((22.62, 9.23, z), (0.10, 0.03, 0.10), (0xFFE2A0, 0xFFC27A, 0xFFD2E0)[k % 3], 9, 5, LUMIERE)
        s.projecteur((22.65, 9.1, z), (26.5, 1.1, 11 + (z - 11) * 0.62), 900.0, (0xFFCE8A, 0xFFB868, 0xFFD8B0)[k % 3], 1.0, 0.8, 0.12)
    s.lampe((25.5, 5.6, 6.0), 120.0, 0xFFC98A, 0.5, perso=0.9, portee=9.0)
    s.lampe((25.5, 5.6, 16.0), 120.0, 0xFFC98A, 0.5, perso=0.9, portee=9.0)


def regie(s):
    """Le coin de Clovis, bien visible au fond : pupitre, écrans, console, câbles, projecteur de poursuite."""
    noir = 0x2A2C36
    s.boite((2.6, 0.80, 4.0), (1.0, 0.05, 2.1), noir, biseau=0.012)
    for z in (3.05, 4.95):
        s.boite((2.6, 0.39, z), (0.90, 0.78, 0.05), noir)
    s.boite((2.95, 0.45, 4.0), (0.03, 0.55, 1.9), 0x3AC8B4, biseau=0.006)
    s.solide((2.6, 0.45, 4.0), (1.05, 0.92, 2.1))
    # La console : des tranches, des curseurs, des boutons qui luisent.
    b = rot((0, 0, 1), -0.20)
    s.boite((2.66, 0.88, 4.35), (0.52, 0.07, 1.05), 0x3A3E4C, base=b)
    for i in range(12):
        z = 3.90 + 0.082 * i
        s.boite((2.70, 0.916, z), (0.30, 0.004, 0.012), 0x14141A, base=b, biseau=0.0)
        k = 0.24 * (alea(i * 2.7) - 0.5)
        s.boite((2.70 + k, 0.930 - 0.2 * k, z), (0.035, 0.022, 0.030), 0xF0F2F4, base=b, biseau=0.004)
        s.boite((2.47, 0.968, z), (0.02, 0.012, 0.024), (0xF26AD0, 0x3AE0C8, 0xF6D24A, 0x7AE06A)[int(alea(i) * 4)], base=b, style=LUMIERE, biseau=0.0)
    # L'ordinateur et un second écran, couverts d'autocollants.
    s.boite((2.62, 0.835, 3.45), (0.30, 0.018, 0.42), 0xC4C8D0, style=METAL)
    e = rot((0, 0, 1), 0.25)
    s.boite((2.45, 0.975, 3.45), (0.012, 0.28, 0.42), 0x3A3E4C, base=e)
    s.boite((2.4575, 0.977, 3.45), (0.006, 0.25, 0.38), 0x2A3A6A, base=e, style=LUMIERE, biseau=0.0)
    for i in range(6):
        l = 0.08 + 0.20 * alea(i * 3.3)
        s.boite((2.462 + 0.0 - 0.0092 * i * 1.0 + 0.026, 1.075 - 0.036 * i, 3.62 - l / 2), (0.004, 0.012, l), (0x3AE0C8, 0xF26AD0, 0xF6D24A)[i % 3], base=e, style=LUMIERE, biseau=0.0)
    s.boite((2.28, 1.30, 4.15), (0.03, 0.42, 0.72), 0x1E1E26)
    s.boite((2.297, 1.30, 4.15), (0.008, 0.38, 0.68), 0x241A44, style=LUMIERE, biseau=0.0)
    for i in range(16):                                                # la forme d'onde des faux bravos
        hh = 0.03 + 0.26 * abs(math.sin(i * 0.9)) * alea(i + 2)
        s.boite((2.304, 1.30, 3.86 + 0.039 * i), (0.004, hh, 0.024), 0xF26AD0 if i % 5 else 0x3AE0C8, style=LUMIERE, biseau=0.0)
    s.tube([(2.28, 1.10, 4.15), (2.24, 0.83, 4.15)], 0.02, noir, 6)
    s.boite((2.6, 0.50, 5.45), (0.62, 1.0, 0.62), 0x1E1E26, biseau=0.02, solide=True)          # l'enceinte
    for dy, r in ((-0.14, 0.23), (0.25, 0.11)):
        s.tour((2.915, 0.50 + dy, 5.45), [(r, 0.0), (r * 0.92, 0.02), (r * 0.78, 0.014), (r * 0.35, -0.03), (r * 0.25, 0.0), (0.0, 0.012)], (0xF26AD0, 0x3AE0C8)[dy > 0], 18, UNI, base=rot((0, 0, 1), -math.pi / 2))
    s.tube([(2.9, 0.02, 5.1), (3.4, 0.015, 4.7), (3.5, 0.015, 3.6), (3.1, 0.015, 2.4), (3.9, 0.015, 1.5), (4.0, 0.02, 1.1)], 0.012, 0x1E1E26, 5)
    s.tour((2.55, 0.825, 4.98), [(0.0, 0.0), (0.030, 0.0), (0.036, 0.12), (0.034, 0.12), (0.0, 0.11)], 0xF26AD0, 10, UNI)
    # La poursuite, sur son trépied.
    for k in range(3):
        a = math.tau * k / 3 + 0.5
        s.tube([(4.0, 0.85, 1.0), (4.0 + 0.36 * math.cos(a), 0.0, 1.0 + 0.36 * math.sin(a))], 0.018, 0x1E1E26, 6, METAL)
    s.tube([(4.0, 0.80, 1.0), (4.0, 1.50, 1.0)], 0.022, 0x1E1E26, 7, METAL)
    d = _unit(np.array([25.5, 2.2, 11.0]) - np.array([4.0, 1.65, 1.0]))
    lat = _unit(np.cross([0, 1, 0], d))
    base = np.stack([lat, d, np.cross(lat, d)], 1)
    s.tour(np.array([4.0, 1.65, 1.0]) - d * 0.42, [(0.0, 0.0), (0.15, 0.02), (0.17, 0.10), (0.17, 0.46), (0.13, 0.50), (0.13, 0.66), (0.19, 0.80), (0.17, 0.80), (0.12, 0.66), (0.0, 0.64)], 0x2A2C36, 16, METAL, base=base)
    s.tour(np.array([4.0, 1.65, 1.0]) + d * 0.24, [(0.125, 0.0), (0.0, 0.02)], 0xFFF4D4, 14, LUMIERE, base=base)
    s.solide((4.0, 0.9, 1.0), (0.4, 1.8, 0.4))
    s.lampe((2.75, 1.25, 4.1), 5.0, 0x9AD8FF, 0.12, perso=0.25, portee=3.0)


def plafond_theatre(s, h):
    """La coupole peinte et le grand lustre."""
    cx, cz = 11.0, 11.0
    rond = lambda r, y, n=48: [(cx + r * math.cos(a), y, cz + r * math.sin(a)) for a in np.linspace(0, math.tau, n + 1)[:-1]]
    vers_bas = np.diag([1.0, -1.0, 1.0])
    anneaux = ((0.6, 3.4, 0x7FB2D8, 0xA8D0EA), (3.4, 5.9, 0xA8D0EA, 0xF4E2C0))
    for r0, r1, c0, c1 in anneaux:
        s.nappe(lambda a, b, r0=r0, r1=r1: np.array([cx + (r0 + (r1 - r0) * b) * math.cos(a * math.tau), h - 0.03 - 0.012 * (r0 > 3), cz + (r0 + (r1 - r0) * b) * math.sin(a * math.tau)]), 48, 3, lambda a, b, c0=c0, c1=c1: mele(c0, c1, b), UNI, carte=True, envers=True)
        s.lots[-1]["t"] = s.lots[-1]["t"][:, ::-1] if s.lots[-1]["n"][0][1] > 0 else s.lots[-1]["t"]
        s.lots[-1]["n"] = np.tile([0.0, -1.0, 0.0], (len(s.lots[-1]["p"]), 1))
    for r, e in ((6.0, 0.16), (3.4, 0.07), (0.7, 0.10)):
        s.tube(rond(r, h - 0.05), e, OR_TH, 7, OR, True)
    for k in range(16):                                               # des nuages et des étoiles d'or
        a, r = math.tau * k / 16, 2.1 if k % 2 else 4.7
        q = np.array([cx + r * math.cos(a), h - 0.06, cz + r * math.sin(a)])
        if k % 2:
            etoile = []
            for i in range(10):
                b, rr = math.tau * i / 10, 0.22 if i % 2 == 0 else 0.09
                etoile.append((rr * math.cos(b), rr * math.sin(b)))
            s.extruder(etoile, q, (1, 0, 0), (0, 0, 1), 0.03, 0xF6D98A, OR, carte=False)
        else:
            for i in range(4):
                s.boule(q + [0.34 * (i - 1.5) * -math.sin(a), 0, 0.34 * (i - 1.5) * math.cos(a)], (0.30, 0.04, 0.30), 0xFDF8EE, 10, 6)
    corniche(s, [(0, 0), (30, 0), (30, 22), (0, 22)], h, 0.45, IVOIRE_TH)
    # Le lustre : une couronne, douze bras, les pampilles.
    y = 9.35
    s.tube([(cx, y + 0.8, cz), (cx, h - 0.05, cz)], 0.035, OR_TH, 7, OR)
    s.tour((cx, y - 0.85, cz), [(0.0, 0.0), (0.05, 0.02), (0.10, 0.10), (0.05, 0.20), (0.26, 0.42), (0.34, 0.56), (0.18, 0.74), (0.10, 0.95), (0.20, 1.10), (0.12, 1.30), (0.07, 1.60), (0.13, 1.75), (0.0, 1.85)], OR_TH, 16, OR)
    for etage, (nb, r, dy, hh) in enumerate(((12, 1.55, -0.18, 0.0), (8, 0.95, 0.42, 0.0))):
        for k in range(nb):
            a = math.tau * (k + 0.5 * etage) / nb
            c, si = math.cos(a), math.sin(a)
            s.tube([(cx + c * r * t, y + dy + 0.10 - 0.42 * math.sin(math.pi * min(t * 1.15, 1.0)) + 0.32 * max(0, t - 0.75) * 4 * 0.5, cz + si * r * t) for t in np.linspace(0.08, 1, 8)], [0.030, 0.028, 0.026, 0.024, 0.022, 0.020, 0.018, 0.018], OR_TH, 6, OR)
            yb = y + dy + 0.10 - 0.42 * math.sin(math.pi * 1.0) + 0.16
            s.tour((cx + c * r, yb, cz + si * r), [(0.012, 0.0), (0.075, 0.03), (0.080, 0.045), (0.018, 0.05), (0.018, 0.17), (0.0, 0.17)], OR_TH, 9, OR)
            s.boule((cx + c * r, yb + 0.235, cz + si * r), (0.034, 0.062, 0.034), 0xFFEDBE, 8, 6, LUMIERE)
            s.lots[-1]["vitre"] = True
            for i in range(3):                                        # trois pampilles sous chaque bobèche
                b = math.tau * i / 3
                s.tour((cx + c * r + 0.065 * math.cos(b), yb - 0.13, cz + si * r + 0.065 * math.sin(b)), [(0.0, 0.0), (0.017, 0.045), (0.006, 0.09), (0.0, 0.15)], 0xE6F2F8, 5, METAL)
            a2 = math.tau * (k + 1 + 0.5 * etage) / nb
            s.tube([(cx + r * (math.cos(a) * (1 - t) + math.cos(a2) * t), yb + 0.02 - 0.20 * math.sin(math.pi * t), cz + r * (math.sin(a) * (1 - t) + math.sin(a2) * t)) for t in np.linspace(0, 1, 7)], 0.012, 0xE6F2F8, 4, METAL, bouts=False)
    s.lampe((cx, y + 0.2, cz), 1300.0, 0xFFD090, 0.9, JOUR, perso=0.7, portee=16.0)
    for x, z in ((6, 4), (6, 18), (16, 4), (16, 18)):
        s.fiche.setdefault("lampes", []).append([x, 4.0, z, 0.35, 8.0, "ffd8a0", JOUR])


def rideau_theatre(s):
    """Un pan du grand rideau, centré sur l'origine : 10 m de large, 7,4 m de haut. Le jeu le plie en le serrant sur z."""
    s.fiche.update(milieu=0.0, contour=[], hauteur=1.0)

    def f(a, b):
        ampli = 0.17 * (0.62 + 0.38 * (1 - b))
        w = a * math.tau * 13
        return np.array([-0.02 - ampli * (0.8 * math.sin(w) + 0.25 * math.sin(2 * w + 0.7)), -3.7 + 7.4 * b, -5.0 + 10.0 * a])
    s.nappe(f, 104, 10, 0x9A2030, VELOURS, carte=True, taille=(14.0, 7.4))
    s.nappe(lambda a, b: f(1 - a, b) + [0.05, 0, 0], 104, 4, 0x4A1620, TISSU, carte=False)
    for y0, y1, c in ((0.030, 0.052, OR_TH), (0.075, 0.115, OR_TH)):
        s.nappe(lambda a, b: f(a, y0 + (y1 - y0) * b) - [0.012, 0, 0], 104, 1, c, OR, carte=False)
    s.nappe(lambda a, b: f(a, 0.022 * b) - [0.012, 0.0, 0], 104, 1, 0xC79A44, UNI, carte=False)
    s.ciel((-6.0, 1.5, 0.0), (1, -0.15, 0), 9.0, 9.0, 900.0, 0xFFD8A8, JOUR)
    s.ciel((-1.6, -4.4, 0.0), (0.55, 0.8, 0), 9.0, 0.5, 160.0, 0xFFC07A, LAMPES)
    s.ciel((-6.0, 3.0, 0.0), (1, -0.35, 0), 6.0, 6.0, 260.0, 0xFFC98A, LAMPES)


# Le public simplifié : (peau, cheveux, haut, bas, coiffure).
PUBLIC = ((0xFFE3D0, 0x3A2A22, 0xE45B5B, 0x2D3550, "court"), (0xF5D2B4, 0xD8B35A, 0x5B8FE4, 0x6B4F3A, "chignon"), (0xC99773, 0x2A1E2E, 0xF2C94C, 0x4A4E58, "boucles"),
          (0xF5D2B4, 0xA84A2E, 0x4FB389, 0x26303F, "long"), (0x9A6844, 0x2A1E2E, 0xF29BC0, 0x5A6E9A, "afro"), (0xFFE3D0, 0xB9BCC8, 0x9B7BD8, 0x7A4A4A, "court"))


def spectateur(s, g):
    """Un spectateur assis, tourné vers la scène (+x), le siège sous lui : peu de triangles, mais une vraie tête d'anime.
    Les avant-bras portent la marque `bouge` : le shader du public les fait applaudir."""
    peau, tif, haut, bas, coiffure = PUBLIC[g]
    s.fiche.update(milieu=0.0, contour=[], hauteur=1.0)
    s.tour((-0.05, 0.47, 0), [(0.165, 0.0), (0.175, 0.12), (0.15, 0.30), (0.165, 0.44), (0.10, 0.54), (0.045, 0.57)], haut, 9, UNI, base=np.diag([0.78, 1.0, 1.06]), carte=False)
    s.tube([(-0.05, 1.0, 0), (-0.035, 1.10, 0)], 0.042, peau, 5, UNI, bouts=False)
    for c in (-1, 1):
        s.tube([(-0.02, 0.555, c * 0.085), (0.38, 0.565, c * 0.10), (0.42, 0.50, c * 0.10), (0.41, 0.06, c * 0.10)], [0.078, 0.064, 0.056, 0.040], bas, 5, UNI, bouts=False)
        s.boule((0.455, 0.045, c * 0.10), (0.105, 0.045, 0.045), 0x3A2E34, 6, 3)
        s.tube([(-0.05, 0.955, c * 0.160), (-0.02, 0.80, c * 0.215), (0.03, 0.695, c * 0.225)], [0.050, 0.044, 0.040], haut, 5, UNI, bouts=False)
        s.tube([(0.02, 0.70, c * 0.225), (0.235, 0.765, c * 0.10)], [0.040, 0.030], haut, 5, UNI, bouts=False)
        s.lots[-1]["bouge"] = float(1 + (c > 0))
        s.boule((0.265, 0.785, c * 0.085), (0.045, 0.050, 0.026), peau, 5, 4, base=rot((0, 0, 1), 0.35))
        s.lots[-1]["bouge"] = float(1 + (c > 0))
    t = np.array([-0.02, 1.215, 0.0])
    s.boule(t, (0.118, 0.135, 0.118), peau, 10, 6)
    for c in (-1, 1):                                               # deux grands yeux, des sourcils, des oreilles
        s.boule(t + [0.104, 0.000, c * 0.046], (0.012, 0.031, 0.021), 0x2A2236, 6, 3, base=rot((0, 1, 0), -c * 0.38))
        s.tube([t + [0.110, 0.048, c * 0.028], t + [0.092, 0.050, c * 0.068]], 0.005, fonce(tif, 0.25), 3, bouts=False)
        s.boule(t + [-0.012, -0.012, c * 0.118], (0.018, 0.026, 0.012), peau, 5, 3)
    s.tube([t + [0.110, -0.052, -0.022], t + [0.113, -0.062, 0.0], t + [0.110, -0.052, 0.022]], 0.005, 0x9A3A40, 3, bouts=False)
    # Les cheveux : une calotte, une frange en mèches, et la coiffure.
    s.nappe(lambda a, b: t + [-0.018, 0.012, 0] + np.array([math.cos(a * math.tau) * 0.134, 0.0, math.sin(a * math.tau) * 0.134]) * math.cos(b * math.pi / 2) * (1.0 - 0.10 * (math.cos(a * math.tau) > 0.3))
            + [0, 0.146 * math.sin(b * math.pi / 2) - (0.075 * (1 - b) if math.cos(a * math.tau) < 0.35 else -0.045 * (1 - b)), 0], 12, 4, tif, UNI, carte=False, envers=True)
    for k in range(4):                                              # les mèches de devant : un seul pan chacune
        z = -0.063 + 0.042 * k
        x = t[0] + 0.112 - 3.2 * z * z
        s.lot([(x - 0.012, t[1] + 0.100, z - 0.030), (x - 0.012, t[1] + 0.100, z + 0.030), (x + 0.012, t[1] + 0.030 - 0.014 * (k % 2), z)], np.tile([0.94, 0.33, 0.0], (3, 1)), [[0, 1, 2]], clair(tif, 0.07 * (k % 2)), None, UNI)
    if coiffure == "chignon":
        s.boule(t + [-0.10, 0.125, 0], (0.060, 0.058, 0.062), clair(tif, 0.06), 7, 5)
    elif coiffure == "boucles":
        for k in range(7):
            a = 0.8 + (math.tau - 1.6) * k / 6
            s.boule(t + [0.116 * math.cos(a), -0.02 + 0.05 * (k % 2), 0.122 * math.sin(a)], 0.054, clair(tif, 0.06 * (k % 3)), 5, 4)
    elif coiffure == "long":
        s.tour(t + [-0.045, -0.24, 0], [(0.03, 0.0), (0.115, 0.12), (0.110, 0.30)], tif, 10, UNI, de=0.75, a=math.tau - 0.75)
    elif coiffure == "afro":
        s.boule(t + [-0.035, 0.055, 0], (0.165, 0.160, 0.175), tif, 10, 6)
    # La lumière : le lustre au-dessus, la scène en face.
    s.ciel((0.5, 4.5, 0.0), (-0.12, -1, 0), 3.0, 3.0, 420.0, 0xFFD9A0, JOUR)
    s.ciel((4.5, 2.6, 0.0), (-1, -0.28, 0), 5.0, 3.0, 420.0, 0xFFC98A, LAMPES)
