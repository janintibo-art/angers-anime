"""Les coiffures et les chapeaux des personnages anime, en grandes mèches (voir Corps.brin et Corps.lame, corps.py).

cheveux(m, p) pose la coupe `p["coupe"]` et la frange `p["frange"]` ; chapeau(m, p) pose `p["chapeau"]`.
Tout est placé sur un crâne de taille normale, que personnages.py agrandit ensuite.
"""
import math

import bpy  # noqa: F401  (à charger avant mathutils)
from mathutils import Matrix, Vector

from corps import ACCENT, CHEVEUX, UNI, entre, foncer


def _ecart(az):
    return (az + 180.0) % 360.0 - 180.0


# --- Franges ----------------------------------------------------------------------

def frange(m, p, c):
    sorte = p.get("frange", "meches")
    bas = p.get("frange_bas", 0.0)      # descend (+) ou remonte (-) la frange, en degrés
    if sorte == "meches":
        for az0, az1, el1, large in ((-34, -58, 2, 0.040), (-24, -40, 13, 0.044), (-12, -20, 17, 0.046), (2, -2, 11, 0.044),
                                     (14, 17, 18, 0.045), (24, 38, 12, 0.044), (34, 58, 0, 0.040)):
            m.brin(az0, 68, az1, el1 - bas, large, c, r=(1.07, 1.24, 1.13), courbure=4 if az1 > 0 else -4)
    elif sorte == "droite":
        # Coupée au ciseau, juste au-dessus des sourcils.
        for k in range(8):
            az = -52 + 104 * k / 7.0
            m.brin(az * 0.45, 70, az, 14 - bas, 0.034, c, r=(1.07, 1.23, 1.13), bout=0.024, ventre=1.05)
    elif sorte == "raie":
        # Une raie sur le côté : tout part vers l'autre tempe.
        for az0, az1, el1, large in ((24, -14, 20, 0.044), (22, -34, 14, 0.050), (18, -52, 8, 0.050), (12, -68, -4, 0.042), (28, 46, 14, 0.042), (30, 64, 0, 0.040)):
            m.brin(az0, 62, az1, el1 - bas, large, c, r=(1.06, 1.26, 1.12), courbure=-5 if az1 < 0 else 5)
    elif sorte == "rideau":
        # Deux pans qui s'ouvrent au milieu.
        for sx in (1, -1):
            for az1, el1, large in ((26, 22, 0.040), (44, 10, 0.046), (62, -8, 0.044)):
                m.brin(sx * 3, 66, sx * az1, el1 - bas, large, c, r=(1.06, 1.25, 1.12), courbure=sx * 7)
    elif sorte == "arriere":
        # Tout en arrière : les mèches partent du front et passent sur le crâne.
        for k in range(7):
            az = -54 + 18 * k
            m.brin(az, 38 - abs(az) * 0.22, az * 0.55, 92 - abs(az) * 0.2, 0.046, c, r=(1.015, 1.19, 1.12), bout=0.018, racine=0.18, etapes=6)
    elif sorte == "piques":
        for k, (az, h) in enumerate(((-46, 0.92), (-28, 1.06), (-10, 1.16), (9, 1.10), (27, 1.02), (46, 0.9))):
            q = m.crane(az * 0.7, 56, 1.05)
            m.lame([q, m.crane(az, 50, 1.22), m.crane(az * 1.1, 58 + 4 * (k % 2), 1.36 * h)], (0.040, 0.036, 0.0), 0.022, c, "tete", etapes=4)
    elif sorte == "houppe":
        # Clovis Click : une houppe fluo dressée vers l'avant, côtés rasés.
        fluo = p.get("accent", 0x3CF0C8)
        for k in range(9):
            x = -1.0 + 0.25 * k
            m.lame([m.crane(x * 34, 74 - 8 * (k % 2), 1.02), m.crane(x * 30, 62, 1.34), m.crane(x * 22, 50, 1.62 + 0.06 * (k % 2)), m.crane(x * 26, 34, 1.60)], (0.046, 0.044, 0.0), 0.030, fluo, "tete", zone=ACCENT, etapes=6)
        for k in range(6):
            x = -1.0 + 0.4 * k
            m.lame([m.crane(x * 60, 84, 1.02), m.crane(180 + x * 40, 70, 1.22), m.crane(180 + x * 34, 40, 1.24)], (0.044, 0.046, 0.0), 0.024, fluo, "tete", zone=ACCENT, etapes=5)
    elif sorte == "crete":
        # Crête de loubard, côtés rasés.
        for k in range(9):
            el = 38 + 17 * k
            az, e = (0, el) if el <= 90 else (180, 180 - el)
            d = (m.crane(az, e, 1.0) - m.CENTRE).normalized()
            q = m.crane(az, e, 1.0)
            m.lame([q, q + d * 0.085, q + d * (0.185 - 0.010 * abs(k - 3)) + Vector((0, -0.030, 0.012))], (0.040, 0.034, 0.0), 0.026, p.get("accent", 0xF23C8C), "tete", vers=(1, 0, 0), zone=ACCENT, etapes=4)
    elif sorte == "meche":
        # Une seule grande mèche qui barre le front.
        for az0, az1, el1, large in ((26, -40, 4, 0.058), (20, -58, -10, 0.044), (30, 50, 16, 0.040), (32, 66, 0, 0.036)):
            m.brin(az0, 64, az1, el1 - bas, large, c, r=(1.06, 1.28, 1.14), courbure=-6 if az1 < 0 else 5)


def pattes(m, c, el1=-34, large=0.026, az=72, bout=0.0):
    """Les mèches qui tombent devant les oreilles."""
    for sx in (1, -1):
        m.brin(sx * (az - 16), 48, sx * az, el1, large, c, r=(1.06, 1.17, 1.10), bout=bout, courbure=sx * 3)


def dessus(m, c, el1=20.0, n=9, large=0.052, volume=1.17, saut=48.0, tour=0.0, bout=0.0, retourne=0.0):
    """Les mèches qui rayonnent du sommet du crâne ; le devant reste à la frange."""
    for k in range(n):
        az = saut + (360.0 - 2 * saut) * (k + 0.5) / n + tour
        haut = 80 - 6 * (k % 2)
        m.brin(az * 0.92, haut, az, el1 + (7 if k % 2 else -5), large, c, r=(1.06, volume, volume + retourne), courbure=4 if k % 2 else -4, bout=bout)


def nuque(m, c, el1=-50, n=6, large=0.038, r=(1.06, 1.15, 1.12), bout=0.0):
    for k in range(n):
        az = 116 + 128 * k / (n - 1.0)
        m.brin(az, 38, az + (3 if k % 2 else -3), el1 + (6 if k % 2 else 0), large, c, r=(1.0, r[1], r[2]), bout=bout, etapes=6)


# --- Coupes -----------------------------------------------------------------------

def cheveux(m, p):
    c = p["cheveux"]
    coupe = p.get("coupe", "court")
    couvert = "chapeau" in p         # sous un chapeau, seul le bas dépasse
    if coupe == "chauve":
        # Une couronne de cheveux courts autour d'un crâne nu.
        for k in range(9):
            az = 84 + 192 * k / 8.0
            m.brin(az, 16, az, -38 + 6 * (k % 2), 0.037, c, r=(1.0, 1.09, 1.05), racine=0.5)
        return
    if coupe == "rase":
        m.rasee(foncer(c, 1.0), front=44, tempes=16, nuque=-34, volume=1.035)
        if not couvert:
            frange(m, p, c) if p.get("frange") else None
        return
    if coupe == "frise":
        # Une boule de boucles.
        m.rasee(c, front=42, volume=1.02 if couvert else 1.10)
        for k in range(26 if not couvert else 40):
            el = 78 - 122 * (k / (25.0 if not couvert else 39.0))
            az = (k * 137.5) % 360.0
            if (abs(_ecart(az)) < 62 and el < 26) or (couvert and el > 8):
                continue
            r = 0.062 + 0.010 * math.sin(k * 2.3)
            m.boule(m.crane(az, el, 1.16), (r, r, r), c, "tete", 8, 6, zone=CHEVEUX)
        for k in range(0 if couvert else 6):
            az = -50 + 20 * k
            m.boule(m.crane(az, 34 + 5 * (k % 2), 1.10), (0.042, 0.040, 0.042), c, "tete", 8, 6, zone=CHEVEUX)
        return
    m.rasee(c, front=40, tempes=4, volume=1.03 if couvert else 1.075)
    if not couvert:
        frange(m, p, c)
    elif p.get("frange", "meches") not in ("arriere", "sans"):
        for az0, az1, el1, large in ((-30, -56, -4, 0.034), (-18, -34, 10, 0.036), (-4, -12, 15, 0.036), (10, 10, 13, 0.036), (22, 34, 10, 0.036), (32, 57, -4, 0.034)):
            m.brin(az0, 44, az1, el1, large, c, 0.010, r=(1.02, 1.09, 1.10))
    if coupe == "court":
        if not couvert:
            dessus(m, c, 14, 9, 0.055, 1.18, tour=0)
        nuque(m, c)
        pattes(m, c, -22, 0.022, 76)
    elif coupe == "sage":
        # Court, peigné, sans épis.
        if not couvert:
            dessus(m, c, 4, 10, 0.050, 1.13, bout=0.012, saut=74.0 if p.get("frange") == "arriere" else 48.0)
        nuque(m, c, -42, 6, 0.036, (1.05, 1.10, 1.06), 0.010)
        pattes(m, c, -14, 0.020, 78, 0.010)
    elif coupe == "herisse":
        if not couvert:
            for k in range(11):
                az = 52 + 256 * k / 10.0
                h = 1.44 - 0.10 * (k % 2)
                m.lame([m.crane(az, 62, 1.05), m.crane(az, 46, 1.22), m.crane(az + (8 if k % 2 else -8), 40 + 10 * (k % 3), h)], (0.052, 0.044, 0.0), 0.026, c, "tete", etapes=4)
            for k in range(5):
                az = 100 + 40 * k
                m.lame([m.crane(az, 80, 1.05), m.crane(az, 74, 1.24), m.crane(az, 72, 1.46)], (0.050, 0.040, 0.0), 0.026, c, "tete", etapes=4)
        nuque(m, c, -44, 6, 0.040, (1.06, 1.18, 1.24))
        pattes(m, c, -26, 0.024, 74)
    elif coupe == "carre":
        # Au carré, net, qui rentre un peu sous le menton.
        for k in range(12):
            az = 66 + 228 * k / 11.0
            m.brin(az * 0.95 if az < 180 else 360 - (360 - az) * 0.95, 66 if not couvert else 20, az, -50, 0.047, c, r=(1.06, 1.24, 1.13), bout=0.036, ventre=1.05, etapes=6)
        for sx in (1, -1):
            m.brin(sx * 48, 46, sx * 66, -52, 0.034, c, r=(1.06, 1.19, 1.13), bout=0.018, etapes=6)
    elif coupe in ("long", "tresses_longues"):
        # Longs dans le dos, en pans qui suivent un peu le buste.
        for k in range(9):
            az = 92 + 176 * k / 8.0
            q = [m.crane(az, 60 if not couvert else 16, 1.07), m.crane(az, 14, 1.18), m.crane(az, -26, 1.20)]
            a = math.radians(az)
            dehors = Vector((math.sin(a), math.cos(a) * 0.9 - 0.12, 0.0))
            bas_ = p.get("pointe", 1.06) + 0.03 * (k % 2)
            q += [Vector((0.158 * dehors.x, 0.150 * dehors.y - 0.028, entre(1.42, bas_, 0.35))), Vector((0.130 * dehors.x, 0.138 * dehors.y - 0.040, bas_))]
            m.lame(q, (0.040, 0.056, 0.0), 0.018, c, "tete", vers=dehors, etapes=8, os_bas="torse")
        for sx in (1, -1):
            m.lame([m.crane(sx * 44, 48, 1.07), m.crane(sx * 66, 6, 1.18), m.crane(sx * 70, -32, 1.18), Vector((sx * 0.112, 0.092, 1.32)), Vector((sx * 0.098, 0.108, 1.19))],
                   (0.026, 0.032, 0.0), 0.014, c, "tete", etapes=7, os_bas="torse")
        if not couvert:
            dessus(m, c, 24, 7, 0.054, 1.15, saut=70, bout=0.02)
    elif coupe == "queue":
        # Tirés en arrière vers une queue haute qui rebondit.
        noeud = Vector((0, -0.178, 1.655))
        for k in range(10):
            az = 58 + 244 * k / 9.0
            depart = m.crane(az, m.lisiere(az) + 3, 1.01)
            m.lame([depart, m.crane(entre(az, 180, 0.45), 22, 1.12), noeud], (0.022, 0.042, 0.016), 0.014, c, "tete", etapes=5)
        m.boule(noeud + Vector((0, -0.014, 0)), (0.040, 0.030, 0.040), p.get("accent", 0xE45B5B), "tete", 10, 6, zone=ACCENT)
        for k, (dx, bas_, l) in enumerate(((0.0, 1.20, 0.046), (0.034, 1.27, 0.036), (-0.036, 1.25, 0.036), (0.016, 1.34, 0.034), (-0.018, 1.32, 0.034))):
            m.lame([noeud + Vector((0, -0.02, 0.006)), noeud + Vector((dx * 0.8, -0.115, 0.045)), Vector((dx * 1.6, -0.300, 1.52)), Vector((dx * 1.7, -0.270, entre(1.52, bas_, 0.6))), Vector((dx * 2.2, -0.225 + 0.02 * (k % 2), bas_))],
                   (0.020, l, 0.0), 0.022, c, "tete", vers=Vector((dx * 8, -1, 0.3)), etapes=7)
        pattes(m, c, -44, 0.020, 70)
    elif coupe == "couettes":
        for k in range(10):
            az = 52 + 256 * k / 9.0
            sx = 1 if az < 180 else -1
            noeud = Vector((sx * 0.158, -0.050, 1.640))
            m.lame([m.crane(az, 74, 1.05), m.crane(entre(az, sx * 100 % 360, 0.4), 44, 1.13), noeud], (0.040, 0.044, 0.018), 0.014, c, "tete", etapes=4)
        for k in range(6):
            az = 122 + 116 * k / 5.0
            sx = 1 if az < 180 else -1
            m.lame([m.crane(az, -34, 1.04), m.crane(entre(az, sx * 100 % 360, 0.35), 0, 1.10), Vector((sx * 0.158, -0.050, 1.640))], (0.030, 0.036, 0.016), 0.012, c, "tete", etapes=4)
        for sx in (1, -1):
            noeud = Vector((sx * 0.166, -0.052, 1.642))
            m.boule(noeud, (0.030, 0.034, 0.034), p.get("accent", 0xE45B5B), "tete", 8, 6, zone=ACCENT)
            for k, (dy, bas_, l) in enumerate(((0.0, 1.22, 0.044), (0.034, 1.30, 0.034), (-0.034, 1.28, 0.034))):
                m.lame([noeud, noeud + Vector((sx * 0.075, dy * 0.7, 0.020)), Vector((sx * 0.272, dy * 1.4 - 0.055, 1.50)), Vector((sx * 0.262, dy * 1.6 - 0.05, entre(1.50, bas_, 0.6))), Vector((sx * 0.215, dy * 2.0 - 0.04, bas_))],
                       (0.018, l, 0.0), 0.022, c, "tete", vers=Vector((sx, dy * 6, 0.2)), etapes=7)
        pattes(m, c, -44, 0.020, 66)
    elif coupe == "chignon":
        haut = p.get("chignon_haut", True)
        noeud = Vector((0, -0.095, 1.742)) if haut else Vector((0, -0.182, 1.560))
        for k in range(12):
            az = 40 + 280 * k / 11.0
            m.lame([m.crane(az, m.lisiere(az) + 3, 1.01), m.crane(entre(az, 180, 0.3), max(m.lisiere(az) * 0.5, 0) + (30 if haut else 8), 1.10), noeud], (0.018, 0.042, 0.020), 0.013, c, "tete", etapes=5)
        m.boule(noeud + Vector((0, -0.010, 0.030)) if haut else noeud + Vector((0, -0.022, 0)), (0.078, 0.074, 0.066), c, "tete", 12, 8, zone=CHEVEUX)
        for sx in (1, -1):
            if p.get("epingles"):
                m.tube(noeud + Vector((sx * 0.02, -0.03, 0.0)), noeud + Vector((sx * 0.105, -0.01, 0.090)), 0.007, 0.005, p["epingles"], "tete", 5)
                m.boule(noeud + Vector((sx * 0.107, -0.01, 0.092)), (0.012, 0.012, 0.012), p["epingles"], "tete", 6, 4)
        pattes(m, c, -30, 0.016, 74)
    elif coupe == "tire":
        # Plaqués en arrière : chaque mèche part de la tempe et file vers la nuque.
        for k in range(12):
            az = 58 + 244 * k / 11.0
            fuite = entre(az, 180, 0.72)
            m.brin(az, m.lisiere(az) + 3, fuite, -30 if 100 < az < 260 else -20, 0.042, c, 0.012, r=(1.005, 1.10, 1.06), bout=0.016, racine=0.30)
        for k in range(8):
            az = 100 + 160 * k / 7.0
            m.brin(az, 46 if not couvert else 14, entre(az, 180, 0.35), -40, 0.044, c, 0.013, r=(1.01, 1.13, 1.07), bout=0.016)
    elif coupe == "natte":
        for k in range(11):
            az = 56 + 248 * k / 10.0
            m.lame([m.crane(az, m.lisiere(az) + 5, 1.01), m.crane(entre(az, 180, 0.45), max(m.lisiere(az) - 14, -8), 1.11), Vector((0, -0.165, 1.44))], (0.018, 0.044, 0.018), 0.013, c, "tete", etapes=5)
        for k in range(7):
            z = 1.42 - 0.048 * k
            g = 0.034 - 0.0028 * k
            for sx in (1, -1):
                m.boule((sx * g * 0.55, -0.176 + 0.004 * k, z), (g, 0.022, 0.030), c, "torse" if k > 1 else "tete", 8, 6,
                        rot=Matrix.Rotation(sx * 0.7, 4, "Y"), zone=CHEVEUX)
        m.boule((0, -0.150, 1.082), (0.020, 0.020, 0.018), p.get("accent", 0xE45B5B), "torse", 8, 6, zone=ACCENT)
        m.lame([(0, -0.150, 1.080), (0, -0.146, 1.040), (0, -0.140, 0.990)], (0.018, 0.022, 0.0), 0.014, c, "torse", vers=(0, -1, 0), etapes=3)
        pattes(m, c, -38, 0.020, 70)


# --- Chapeaux ---------------------------------------------------------------------

def _etoile(m, ou, r, couleur, os_="tete"):
    m.boule(ou, (r, r * 0.55, r), couleur, os_, 6, 4)


def chapeau(m, p):
    sorte = p.get("chapeau")
    if not sorte:
        return
    c, accent, accent2 = p["cheveux"], p.get("accent", 0xE45B5B), p.get("accent2", 0xF2F2F2)

    def profil(points, couleur, zone=None, segs=18, bouts=(False, True), bombe=0.0):
        """Une forme de révolution, en profil (rayon en travers, hauteur, avancée), posée sur le crâne."""
        from corps import X, Y, Anneau
        m.volume([Anneau((0, -0.006 + (q[2] if len(q) > 2 else 0.0), q[1]), q[0], q[0] * 1.03, "tete", ax=X, ay=Y) for q in points],
                 couleur, (ACCENT if couleur == accent else UNI) if zone is None else zone, segs, bouts, bombe=bombe)

    if sorte == "bonnet":
        profil([(0.180, 1.628), (0.187, 1.640), (0.187, 1.668), (0.181, 1.676)], accent2)
        profil([(0.178, 1.672), (0.177, 1.705), (0.154, 1.750), (0.106, 1.788, -0.006), (0.048, 1.806, -0.012)], accent, bombe=0.004)
        m.boule((0, -0.018, 1.826), (0.042, 0.042, 0.040), accent2, "tete", 10, 8)
    elif sorte == "casquette":
        profil([(0.181, 1.630), (0.184, 1.655), (0.178, 1.700), (0.146, 1.742), (0.078, 1.768)], accent, bombe=0.004)
        profil([(0.184, 1.628), (0.1865, 1.650)], accent2, bouts=(False, False))
        visiere(m, accent, p.get("a_l_envers", False))
        m.boule((0, -0.006, 1.773), (0.014, 0.014, 0.008), accent2, "tete", 8, 4)
    elif sorte == "trombone":
        # Madame Tampon : un trombone géant dressé sur la tête.
        acier = accent2
        boucle = [(-0.070, 1.70), (-0.070, 1.96), (-0.045, 2.02), (0.015, 2.045), (0.075, 2.02), (0.100, 1.96), (0.100, 1.79), (0.080, 1.745),
                  (0.0375, 1.728), (-0.005, 1.745), (-0.020, 1.79), (-0.020, 1.92)]
        m.volume([_anneau_fil((x, -0.045, z), 0.0175) for x, z in _fil(boucle)], acier, UNI, 8, (True, True), bombe=0.012)
    elif sorte == "bouffon":
        # Bonnet de fou à deux cornes, un grelot au bout de chacune, et collerette à pointes.
        profil([(0.182, 1.622), (0.187, 1.634), (0.186, 1.656), (0.180, 1.664)], accent2)
        profil([(0.180, 1.655), (0.176, 1.700), (0.146, 1.745), (0.080, 1.770)], accent, bombe=0.004)
        for sx, teinte, z_ in ((1, accent, ACCENT), (-1, accent2, UNI)):
            pts = [Vector((sx * 0.050, -0.010, 1.690)), Vector((sx * 0.130, -0.012, 1.810)), Vector((sx * 0.245, -0.012, 1.830)), Vector((sx * 0.320, -0.010, 1.740)), Vector((sx * 0.335, -0.006, 1.655))]
            rayons = (0.128, 0.098, 0.066, 0.036, 0.012)
            m.volume([_anneau_fil(q, r, 1.25 if i == 0 else 1.0) for i, (q, r) in enumerate(zip(pts, rayons))], teinte, z_, 12, (False, True))
            m.boule((sx * 0.337, -0.005, 1.632), (0.029, 0.029, 0.029), 0xF2C94C, "tete", 10, 8)
        for k in range(8):
            a = math.tau * (k + 0.5) / 8
            d = Vector((math.sin(a), math.cos(a) * 0.9, 0))
            m.lame([d * 0.055 + Vector((0, 0, 1.386)), d * 0.130 + Vector((0, 0, 1.372)), d * 0.205 + Vector((0, 0, 1.312))], (0.030, 0.046, 0.0), 0.010,
                   accent2 if k % 2 else accent, "torse", vers=Z_, zone=UNI if k % 2 else ACCENT, etapes=4)
            m.boule(d * 0.208 + Vector((0, 0, 1.304)), (0.013, 0.013, 0.013), 0xF2C94C, "torse", 6, 5)
    elif sorte == "toque":
        blanc = accent2
        profil([(0.182, 1.634), (0.178, 1.700), (0.176, 1.756)], blanc, bouts=(False, False))
        from corps import X, Y, Anneau
        m.volume([Anneau((0, -0.006, z), r, r * 1.03, "tete", ax=X, ay=Y) for r, z in ((0.172, 1.748), (0.212, 1.774), (0.222, 1.808), (0.196, 1.844), (0.120, 1.862))],
                 blanc, UNI, 20, (False, True), relief=lambda a, i, t: 1.0 + 0.030 * math.cos(a * 10) * (1 if i in (1, 2, 3) else 0), bombe=0.004)
    elif sorte == "beret":
        from corps import X, Y, Anneau
        profil([(0.178, 1.650), (0.181, 1.672)], foncer(accent, 0.7), UNI, bouts=(False, False))
        m.volume([Anneau((0.012 * k, -0.012 - 0.016 * k, z), r, r * 1.02, "tete", ax=X, ay=Y) for k, (r, z) in enumerate(((0.178, 1.668), (0.218, 1.690), (0.222, 1.714), (0.182, 1.746), (0.094, 1.764)))],
                 accent, ACCENT, 20, (False, True), bombe=0.003)
        m.boule((0.046, -0.074, 1.772), (0.010, 0.010, 0.014), foncer(accent, 0.7), "tete", 6, 4)
    elif sorte == "canotier":
        paille = p.get("paille", 0xE8CF8E)
        profil([(0.176, 1.652), (0.270, 1.650), (0.272, 1.660), (0.170, 1.666), (0.166, 1.742), (0.160, 1.750)], paille, UNI)
        profil([(0.171, 1.668), (0.170, 1.704)], accent, bouts=(False, False))
    elif sorte == "magicien":
        # Dédé Vingtfaces : chapeau de magicien étoilé à la pointe pliée.
        profil([(0.170, 1.660), (0.292, 1.652), (0.296, 1.662), (0.172, 1.682), (0.150, 1.760), (0.118, 1.850, -0.008), (0.084, 1.930, -0.022)], accent, bouts=(False, False))
        m.volume([_anneau_fil(q, r) for q, r in ((Vector((0, -0.028, 1.930)), 0.085), (Vector((0.030, -0.050, 2.010)), 0.060), (Vector((0.090, -0.070, 2.062)), 0.036), (Vector((0.170, -0.082, 2.058)), 0.008))],
                 accent, ACCENT, 14, (False, True))
        profil([(0.176, 1.680), (0.168, 1.716)], accent2, bouts=(False, False))
        for a, z in ((0.25, 1.77), (-0.5, 1.83), (1.05, 1.80), (-1.25, 1.77), (2.3, 1.80), (3.6, 1.84)):
            r = entre(0.158, 0.092, (z - 1.75) / 0.16)
            _etoile(m, (r * math.sin(a), -0.012 + r * math.cos(a), z), 0.021, accent2)
    elif sorte == "chat":
        # Serre-tête à oreilles de chat.
        noir = 0x24202E
        m.volume([_anneau_fil((0.166 * math.cos(math.pi * k / 10.0), -0.012, 1.560 + 0.186 * math.sin(math.pi * k / 10.0)), 0.011) for k in range(11)], noir, UNI, 6, (True, True))
        for sx in (1, -1):
            m.lame([(sx * 0.104, -0.012, 1.700), (sx * 0.112, -0.014, 1.768), (sx * 0.136, -0.018, 1.856)], (0.056, 0.044, 0.0), 0.026, noir, "tete", vers=(0, 1, 0.1), zone=UNI, etapes=4)
            m.lame([(sx * 0.106, 0.010, 1.716), (sx * 0.113, 0.009, 1.768), (sx * 0.131, 0.000, 1.830)], (0.034, 0.027, 0.0), 0.010, accent, "tete", vers=(0, 1, 0.1), zone=ACCENT, etapes=4)
    elif sorte == "kepi":
        # Képi du guet (brigade fictive) : bandeau orange, plateau penché vers l'avant, étoile dorée.
        profil([(0.185, 1.630), (0.185, 1.688)], accent2, bouts=(False, False))
        profil([(0.185, 1.686), (0.180, 1.740, 0.008), (0.170, 1.800, 0.018), (0.156, 1.810, 0.020)], accent)
        visiere(m, 0x1E1F2A, False)
        for z in (1.630, 1.687):
            profil([(0.186, z - 0.004), (0.190, z), (0.186, z + 0.004)], 0xF2C94C, UNI, bouts=(False, False))
        _etoile(m, (0, 0.196, 1.742), 0.030, 0xF2C94C)
        if p.get("chignon_bas"):
            m.boule((0, -0.178, 1.545), (0.070, 0.062, 0.066), c, "tete", 10, 8, zone=CHEVEUX)
    elif sorte == "casserole":
        # L'autre loubard porte une casserole en guise de heaume, manche vers l'arrière.
        acier = accent
        profil([(0.190, 1.634), (0.198, 1.640), (0.190, 1.650), (0.186, 1.780), (0.172, 1.796)], acier)
        m.tube((0, -0.180, 1.725), (0, -0.400, 1.760), 0.021, 0.018, 0x2A2A30, "tete", 8)
        m.boule((0, -0.405, 1.761), (0.021, 0.024, 0.021), 0x2A2A30, "tete", 8, 6)
    elif sorte == "feutre":
        # Chapeau mou de conspirateur, bord baissé sur les yeux, ruban et deux cerises (`cerises=False` : sans).
        from corps import X, Y, Anneau
        profil([(0.176, 1.660), (0.286, 1.646, 0.010), (0.290, 1.656, 0.010), (0.178, 1.676), (0.170, 1.740), (0.150, 1.800)], accent, bouts=(False, False))
        m.volume([Anneau((0, -0.006, z), rx, ry, "tete", ax=X, ay=Y) for rx, ry, z in ((0.150, 0.154, 1.799), (0.128, 0.148, 1.822), (0.070, 0.112, 1.806), (0.020, 0.070, 1.790))], accent, ACCENT, 18, (False, True))
        profil([(0.182, 1.674), (0.176, 1.712)], accent2, bouts=(False, False))
        for sx in (0.115, 0.158) if p.get("cerises", True) else ():
            m.boule((sx, 0.115, 1.700 + 0.018 * (sx > 0.13)), (0.026, 0.026, 0.026), 0xE0243A, "tete", 10, 8)
            m.tube((sx, 0.115, 1.715), (0.140, 0.110, 1.775), 0.005, 0.004, 0x4F8F3E, "tete", 5)
    elif sorte == "damier":
        # Josiane Compteur : casquette de chauffeuse à damier, et ses créoles.
        profil([(0.184, 1.668), (0.208, 1.690, -0.006), (0.210, 1.712, -0.008), (0.176, 1.750, -0.010), (0.094, 1.771, -0.012)], accent, bombe=0.003)
        m.boule((0, -0.018, 1.774), (0.020, 0.020, 0.012), 0x1E1A22, "tete", 8, 4)
        from corps import X, Y, Anneau
        for etage in range(2):
            for k in range(20):
                a0, a1 = math.tau * k / 20 - math.pi, math.tau * (k + 1) / 20 - math.pi
                z0, z1 = 1.628 + 0.022 * etage, 1.650 + 0.022 * etage
                coins = [m.bm.verts.new((0.188 * math.sin(a), -0.006 + 0.193 * math.cos(a), z)) for a, z in ((a0, z0), (a1, z0), (a1, z1), (a0, z1))]
                for v in coins:
                    m._peser(v, "tete")
                f = m.bm.faces.new(coins)
                f.normal_update()
                if f.normal.dot(Vector((math.sin((a0 + a1) / 2), math.cos((a0 + a1) / 2), 0))) < 0:
                    f.normal_flip()
                for l in f.loops:
                    from corps import lin
                    l[m.couleur] = lin(0x1E1A22 if (k + etage) % 2 else 0xF7F5EE)
                    m._placer(l, UNI, 0.5, 0.5)
        visiere(m, 0x1E1A22, False)
        for sx in (1, -1):
            m.volume([_anneau_fil((sx * 0.164, 0.004 + 0.030 * math.cos(math.tau * k / 10.0), 1.462 + 0.030 * math.sin(math.tau * k / 10.0)), 0.0050) for k in range(11)], 0xF2C94C, UNI, 5)
    elif sorte == "calot":
        # Madame Poinçon : calot de contrôleuse posé de biais.
        from corps import X, Y, Anneau
        rot = Matrix.Rotation(math.radians(-9), 4, "Y")
        for z0, z1, large, long, teinte in ((1.690, 1.714, 0.118, 0.196, accent2), (1.712, 1.800, 0.108, 0.190, accent)):
            anneaux = []
            for i in range(5):
                t = i / 4.0
                anneaux.append(Anneau(rot @ Vector((0, 0, 0)) + Vector((0.026 + 0.012 * t, -0.012, entre(z0, z1, t))), large * (1.0 - 0.82 * t ** 1.6 if teinte == accent else 1.0), long * (1.0 - 0.16 * t if teinte == accent else 1.0), "tete", 2.0, ax=X, ay=Y))
            m.volume(anneaux, teinte, UNI, 18, (False, True))
        _etoile(m, (0.026, 0.186, 1.742), 0.022, accent2)
    elif sorte == "fleur":
        # Une fleur piquée au-dessus de l'oreille.
        ou = m.crane(-62, 34, 1.20)
        for k in range(5):
            a = math.tau * k / 5
            m.boule(ou + Vector((-0.004, 0.026 * math.cos(a), 0.026 * math.sin(a))), (0.012, 0.020, 0.020), accent, "tete", 8, 6, zone=ACCENT)
        m.boule(ou + Vector((-0.012, 0, 0)), (0.012, 0.013, 0.013), 0xF2C94C, "tete", 8, 6)


Z_ = Vector((0, 0, 1))


def visiere(m, couleur, derriere):
    """Une visière : une lame large et courbe, sur le front ou sur la nuque."""
    s = -1.0 if derriere else 1.0
    from corps import lin
    haut, bas = [], []
    n = 10
    for k in range(n + 1):
        a = math.radians(-62 + 124 * k / n)
        long = 0.105 * math.cos(a * 1.35) ** 0.8 + 0.008
        d = Vector((math.sin(a), s * math.cos(a), 0))
        for t, rang in ((0.0, 0), (1.0, 1)):
            r = 0.182 + long * t
            z = 1.636 - 0.030 * t - 0.020 * math.sin(a) ** 2 * (0.4 + t)
            for liste, dz in ((haut, 0.006), (bas, -0.004)):
                v = m.bm.verts.new((d.x * r, -0.006 + d.y * r, z + dz))
                m._peser(v, "tete")
                liste.append(v)
    faces = []
    for k in range(n):
        a0, a1, b0, b1 = 2 * k, 2 * k + 2, 2 * k + 1, 2 * k + 3
        faces += [m.bm.faces.new((haut[a0], haut[a1], haut[b1], haut[b0])), m.bm.faces.new((bas[a0], bas[b0], bas[b1], bas[a1])),
                  m.bm.faces.new((haut[b0], haut[b1], bas[b1], bas[b0]))]
    for i, f in enumerate(faces):
        f.normal_update()
        vers = Z_ if i % 3 == 0 else (-Z_ if i % 3 == 1 else (f.calc_center_median() - Vector((0, 0, 1.62))))
        if f.normal.dot(vers) < 0:
            f.normal_flip()
        for l in f.loops:
            l[m.couleur] = lin(couleur)
            m._placer(l, m.zones.get(couleur, UNI), 0.5, 0.5)


def _fil(points):
    """Points d'un fil plié (x, z), resserrés dans les virages."""
    from corps import courbe
    pts = [(x, 0.0, z) for x, z in points]
    n = 3 * (len(pts) - 1)
    return [(q.x, q.z) for q in (courbe(pts, k / n) for k in range(n + 1))]


def _anneau_fil(c, r, large=1.0):
    from corps import Anneau
    return Anneau(c, r * large, r, "tete")
