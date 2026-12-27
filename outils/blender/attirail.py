"""L'attirail des habitants d'Angers (gens.py) : ce qui les fait reconnaître de loin, du tuba à la canne à pêche.

coiffe(m, p) pose les chapeaux que coiffures.py n'a pas ; attirail(m, p), ce qu'ils portent, tiennent ou traînent.
Le personnage regarde vers +Y : pour qui le regarde, les x positifs (les os notés G) sont à gauche.
"""
import math

import bpy  # noqa: F401  (à charger avant mathutils)
from mathutils import Vector

from coiffures import _anneau_fil, visiere
from corps import ACCENT, UNI, X, Y, Z, Anneau, foncer

MAIN_G, MAIN_D = "avant_bras_G", "avant_bras_D"
## Ce qui se tient à la main droite, à la main gauche : elle se referme dessus.
TENUS_D = ("canne_peche", "perche_du_fil", "parapluie_tenu", "megaphone", "cle", "enfumoir", "manette", "canne", "bouteille")
TENUS_G = ("seau", "valise", "panier", "carnet", "planchette", "boule_cristal")


def tient(p):
    import foule
    import voisins
    return {"D": any(p.get(c) for c in TENUS_D + foule.TENUS_D + voisins.TENUS_D), "G": any(p.get(c) for c in TENUS_G + foule.TENUS_G + voisins.TENUS_G)}


def _boite(m, c, demi, couleur, os_, bombe=0.0, coins=7.0):
    """Une boîte aux angles à peine arrondis : `demi` largeur, profondeur et hauteur."""
    x, y, z = c
    a, b, h = demi
    m.volume([Anneau((x, y, z - h), a * 0.97, b * 0.97, os_, coins, ax=X, ay=Y), Anneau((x, y, z - h * 0.94), a, b, os_, coins, ax=X, ay=Y),
              Anneau((x, y, z + h * 0.94), a, b, os_, coins, ax=X, ay=Y), Anneau((x, y, z + h), a * 0.97, b * 0.97, os_, coins, ax=X, ay=Y)], couleur, UNI, 16, (True, True), bombe=bombe)


def _fil_courbe(m, points, r, couleur, os_, segs=5):
    m.volume([Anneau(q, r, r, os_) for q in points], couleur, UNI, segs, (True, True))


# --- Chapeaux ----------------------------------------------------------------------

def coiffe(m, p):
    import foule
    import voisins
    foule.coiffe(m, p)
    voisins.coiffe(m, p)
    sorte = p.get("chapeau")
    accent, accent2 = p.get("accent", 0xE45B5B), p.get("accent2", 0xF2F2F2)

    def profil(points, couleur, zone=None, segs=18, bouts=(False, True), bombe=0.0):
        m.volume([Anneau((0, -0.006 + (q[2] if len(q) > 2 else 0.0), q[1]), q[0], q[0] * 1.03, "tete", ax=X, ay=Y) for q in points],
                 couleur, (ACCENT if couleur == accent else UNI) if zone is None else zone, segs, bouts, bombe=bombe)

    if sorte == "bob":
        # Le bob du pêcheur, hameçons et mouches piqués dans le ruban (`mouches=False` : un chapeau de jardin, sans rien).
        profil([(0.178, 1.668), (0.236, 1.618), (0.240, 1.626), (0.182, 1.682), (0.174, 1.744), (0.120, 1.762)], accent)
        profil([(0.183, 1.684), (0.180, 1.704)], accent2, bouts=(False, False))
        for a, teinte in ((0.5, 0xE0243A), (-0.35, 0xF2C94C), (-1.0, 0x4FA9D8)) if p.get("mouches", True) else ():
            m.boule((0.184 * math.sin(a), 0.184 * math.cos(a), 1.700), (0.013, 0.013, 0.013), teinte, "tete", 8, 6)
            m.tube((0.186 * math.sin(a), 0.186 * math.cos(a), 1.698), (0.196 * math.sin(a + 0.1), 0.196 * math.cos(a + 0.1), 1.672), 0.004, 0.002, 0xC8CCD8, "tete", 5)
    elif sorte == "cloche":
        # Petit chapeau cloche des sœurs Doublure, une fleur de feutrine sur le côté.
        profil([(0.182, 1.640), (0.206, 1.630), (0.208, 1.640), (0.182, 1.662), (0.177, 1.718), (0.138, 1.762), (0.060, 1.780)], accent, bombe=0.004)
        profil([(0.186, 1.662), (0.184, 1.690)], accent2, bouts=(False, False))
        ou = Vector((-0.176, 0.062, 1.690))
        for k in range(6):
            a = math.tau * k / 6
            m.boule(ou + Vector((-0.004, 0.026 * math.cos(a), 0.026 * math.sin(a))), (0.013, 0.019, 0.019), accent2, "tete", 8, 6)
        m.boule(ou + Vector((-0.014, 0, 0)), (0.012, 0.013, 0.013), 0xF2C94C, "tete", 8, 6)
    elif sorte == "haut_de_forme":
        profil([(0.176, 1.664), (0.262, 1.660), (0.266, 1.668), (0.176, 1.680), (0.166, 1.760), (0.170, 1.905), (0.166, 1.914)], accent)
        profil([(0.178, 1.680), (0.174, 1.722)], accent2, bouts=(False, False))
    elif sorte == "foulard":
        # Le foulard de la voyante : noué derrière, des sequins au front, deux grands anneaux aux oreilles (`sequins=False` : un fichu tout simple).
        profil([(0.184, 1.622), (0.188, 1.650), (0.182, 1.704), (0.146, 1.752), (0.070, 1.776)], accent, bombe=0.004)
        profil([(0.188, 1.620), (0.192, 1.632), (0.188, 1.644)], accent2, bouts=(False, False))
        bijoux = p.get("sequins", True)
        for k in range(9 if bijoux else 0):
            a = math.radians(-64 + 16 * k)
            m.tube((0.190 * math.sin(a), 0.190 * math.cos(a), 1.610), (0.196 * math.sin(a), 0.196 * math.cos(a), 1.612), 0.013, 0.013, 0xF2C94C, "tete", 10)
        for sx in (1, -1):
            if bijoux:
                m.volume([_anneau_fil((sx * 0.166, 0.002 + 0.036 * math.cos(math.tau * k / 12.0), 1.446 + 0.036 * math.sin(math.tau * k / 12.0)), 0.0055) for k in range(13)], 0xF2C94C, UNI, 5)
            m.lame([(sx * 0.010, -0.186, 1.640), (sx * 0.040, -0.226, 1.560), (sx * 0.066, -0.222, 1.430)], (0.022, 0.040, 0.012), 0.012, accent, "tete", vers=(0, -1, 0), zone=ACCENT, etapes=5)
        m.boule((0, -0.192, 1.640), (0.028, 0.022, 0.024), accent, "tete", 8, 6, zone=ACCENT)
    elif sorte == "bigoudis":
        # Mireille sort toujours en bigoudis : les nouvelles n'attendent pas le coiffeur.
        for el, places in ((34, (-62, -21, 21, 62, 118, 160, -160, -118)), (62, (-52, 0, 52, 128, 180, -128)), (90, (0,))):
            for k, az in enumerate(places):
                c = m.crane(az, el, 1.17)
                d = Vector((math.cos(math.radians(az)), -math.sin(math.radians(az)), 0)) * 0.040
                teinte = accent if (k + el) % 3 else accent2
                m.tube(c - d, c + d, 0.031, 0.031, teinte, "tete", 10)
                for s in (1, -1):
                    m.tube(c + d * s * 0.98, c + d * s * 1.10, 0.021, 0.021, foncer(teinte, 0.6), "tete", 8)
    elif sorte == "casque_velo":
        # Casque de cycliste ou de grimpeuse : une coque à fentes, la sangle sous le menton.
        profil([(0.190, 1.640), (0.196, 1.654), (0.190, 1.706), (0.158, 1.756, -0.006), (0.084, 1.786, -0.010)], accent, bombe=0.005)
        for x in (-0.066, 0.0, 0.066):
            m.lame([(x, 0.172, 1.712), (x * 0.95, 0.120, 1.750), (x * 0.9, 0.050, 1.777), (x * 0.9, -0.040, 1.779), (x * 0.9, -0.120, 1.756)], (0.012, 0.014, 0.008), 0.006, 0x1E1F26, "tete", vers=(0, 0.2, 1), zone=UNI, etapes=6)
        for sx in (1, -1):
            _fil_courbe(m, [(sx * 0.176, 0.030, 1.640), (sx * 0.158, 0.046, 1.520), (sx * 0.070, 0.066, 1.424), (0, 0.072, 1.414)], 0.0055, 0x1E1F26, "tete")
    elif sorte == "marine":
        # Casquette d'officier de marine : dôme blanc, bandeau sombre, ancre dorée.
        profil([(0.184, 1.632), (0.186, 1.686)], accent, bouts=(False, False))
        profil([(0.186, 1.684), (0.222, 1.712, 0.006), (0.218, 1.738, 0.006), (0.140, 1.760), (0.050, 1.766)], accent2, bombe=0.003)
        visiere(m, 0x1E1F2A, False)
        profil([(0.187, 1.632), (0.191, 1.638), (0.187, 1.644)], 0xF2C94C, UNI, bouts=(False, False))
        m.tube((0, 0.192, 1.660), (0, 0.194, 1.708), 0.006, 0.006, 0xF2C94C, "tete", 6)
        m.tube((-0.014, 0.193, 1.698), (0.014, 0.193, 1.698), 0.005, 0.005, 0xF2C94C, "tete", 6)
        _fil_courbe(m, [(0.022 * math.sin(a), 0.193, 1.676 - 0.018 * math.cos(a)) for a in (-1.35, -0.8, 0.0, 0.8, 1.35)], 0.005, 0xF2C94C, "tete")
    elif sorte == "bandeau":
        # Le bandeau éponge du coureur.
        profil([(0.176, 1.596), (0.184, 1.602), (0.185, 1.630), (0.177, 1.638)], accent, bouts=(False, False))
        profil([(0.1865, 1.610), (0.1865, 1.622)], accent2, bouts=(False, False))
    elif sorte == "voile":
        # Chapeau d'apicultrice : large bord de paille, voile relevé derrière.
        paille = p.get("paille", 0xE8CF8E)
        profil([(0.176, 1.656), (0.300, 1.640), (0.302, 1.650), (0.172, 1.672), (0.166, 1.738), (0.120, 1.762)], paille, UNI)
        profil([(0.175, 1.672), (0.172, 1.700)], accent, bouts=(False, False))
        m.volume([Anneau((0, -0.070, z), rx, ry, {"tete": k, "torse": 1.0 - k}, ax=X, ay=Y) for rx, ry, z, k in ((0.262, 0.190, 1.638, 1.0), (0.236, 0.176, 1.560, 1.0), (0.214, 0.160, 1.470, 0.7), (0.206, 0.150, 1.400, 0.4))],
                 accent2, UNI, 20, relief=lambda a, i, t: (1.0 + 0.025 * math.cos(a * 11)) * (1.0 if math.cos(a) < 0.35 else 0.80))
    elif sorte == "guimpe":
        # Le voile de Sœur Octave : le bandeau blanc, l'étoffe bleu nuit par-dessus, qui retombe aux épaules. Une mèche dépasse.
        profil([(0.182, 1.606), (0.195, 1.626), (0.197, 1.668), (0.180, 1.690)], accent2, UNI, segs=28, bouts=(False, False))
        profil([(0.184, 1.668, -0.004), (0.208, 1.664, -0.006), (0.209, 1.674, -0.008), (0.199, 1.728, -0.012), (0.164, 1.776, -0.016), (0.092, 1.803, -0.018)], accent, segs=28, bombe=0.004)
        plis = lambda a, i, t: (1.0 + 0.030 * math.cos(a * 9) * min(1.0, i / 2.0)) * (1.0 if math.cos(a) < 0.10 else 1.0 - 0.34 * min(1.0, (math.cos(a) - 0.10) / 0.35))
        m.volume([Anneau((0, y, z), rx, ry, {"tete": k, "torse": 1.0 - k}, ax=X, ay=Y) for y, z, rx, ry, k in
                  ((-0.022, 1.700, 0.190, 0.186, 1.0), (-0.036, 1.640, 0.206, 0.186, 1.0), (-0.050, 1.540, 0.212, 0.178, 1.0), (-0.062, 1.440, 0.204, 0.160, 0.75), (-0.072, 1.340, 0.206, 0.146, 0.30),
                   (-0.080, 1.230, 0.216, 0.142, 0.0), (-0.080, 1.222, 0.206, 0.132, 0.0))], accent, ACCENT, 36, relief=plis)
    elif sorte == "casque_lampe":
        # Le casque de la Régie des Profondeurs : une coque, son arête, une visière, et la lampe au front.
        profil([(0.190, 1.632), (0.205, 1.628), (0.206, 1.640), (0.198, 1.662), (0.190, 1.712), (0.156, 1.764), (0.088, 1.794), (0.030, 1.800)], accent, bombe=0.004)
        profil([(0.201, 1.652), (0.199, 1.672)], accent2, UNI, bouts=(False, False))
        m.lame([(0, 0.176, 1.716), (0, 0.130, 1.764), (0, 0.060, 1.800), (0, -0.040, 1.806), (0, -0.130, 1.772), (0, -0.186, 1.700)], (0.016, 0.020, 0.012), 0.012, accent, "tete", vers=(0, 0.2, 1), zone=ACCENT, etapes=8)
        visiere(m, accent, False)
        m.tube((0, 0.186, 1.704), (0, 0.226, 1.708), 0.034, 0.041, 0x3A3A44, "tete", 14)
        m.tube((0, 0.226, 1.708), (0, 0.231, 1.708), 0.035, 0.033, 0xFFF2B8, "tete", 14)
        for sx in (1, -1):
            _fil_courbe(m, [(sx * 0.180, 0.030, 1.640), (sx * 0.160, 0.046, 1.520), (sx * 0.070, 0.066, 1.424), (0, 0.072, 1.414)], 0.0055, 0x1E1F26, "tete")
    elif sorte == "phrygien":
        # Le bonnet de Mithra, dont la pointe retombe toujours en avant.
        profil([(0.182, 1.606), (0.190, 1.618), (0.190, 1.650), (0.183, 1.706), (0.158, 1.752)], accent, bouts=(False, False), bombe=0.003)
        profil([(0.187, 1.604), (0.194, 1.616), (0.189, 1.632)], accent2, UNI, bouts=(False, False))
        m.volume([Anneau((0, y, z), r, r * 1.03, "tete", ax=X, ay=ay) for y, z, r, ay in ((-0.006, 1.740, 0.163, Y), (0.004, 1.776, 0.140, Vector((0, 0.94, -0.34))), (0.042, 1.806, 0.112, Vector((0, 0.74, -0.67))), (0.096, 1.814, 0.086, Vector((0, 0.25, -0.97))),
                  (0.150, 1.792, 0.064, Vector((0, -0.35, -0.94))), (0.182, 1.752, 0.044, Vector((0, -0.75, -0.66))), (0.192, 1.722, 0.014, Vector((0, -0.90, -0.44))))], accent, ACCENT, 16, (False, True))
        for sx in (1, -1):
            m.lame([(sx * 0.184, -0.020, 1.630), (sx * 0.190, -0.014, 1.530), (sx * 0.172, 0.006, 1.430)], (0.050, 0.040, 0.012), 0.010, accent, "tete", vers=(sx, 0, 0), zone=ACCENT, etapes=5)
    elif sorte == "laurier":
        # La couronne de laurier de la statue vivante.
        for k in range(18):
            a = math.tau * k / 18 + 0.17
            if abs(math.sin(a / 2.0)) < 0.2:
                continue
            q = Vector((0.186 * math.sin(a), 0.186 * math.cos(a) - 0.004, 1.640 + 0.030 * abs(math.sin(a / 2.0))))
            d = Vector((math.cos(a), -math.sin(a), 0)) * (-1 if math.sin(a) > 0 else 1)
            m.lame([q, q + d * 0.030 + Vector((0, 0, 0.030)), q + d * 0.066 + Vector((0, 0, 0.044))], (0.010, 0.019, 0.0), 0.008, accent, "tete", vers=(math.sin(a), math.cos(a), 0), zone=ACCENT, etapes=3)
    if p.get("pigeon_tete"):
        _pigeon(m, Vector((0.010, -0.010, p.get("pigeon_haut", 1.800))))
    if p.get("fleur_cheveux"):
        ou = m.crane(-62, 34, 1.20)
        for k in range(5):
            a = math.tau * k / 5
            m.boule(ou + Vector((-0.004, 0.024 * math.cos(a), 0.024 * math.sin(a))), (0.011, 0.019, 0.019), p["fleur_cheveux"], "tete", 8, 6)
        m.boule(ou + Vector((-0.012, 0, 0)), (0.011, 0.012, 0.012), 0xF2C94C, "tete", 8, 6)


def _pigeon(m, c):
    """Un pigeon endormi, bien calé sur le chapeau de Lucien."""
    gris, clair = 0x8A93A8, 0xB8BFD0
    m.boule(c + Vector((0, -0.010, 0.052)), (0.056, 0.086, 0.054), gris, "tete", 12, 8)
    m.boule(c + Vector((0, 0.052, 0.096)), (0.036, 0.042, 0.050), 0x4F8F7A, "tete", 10, 8)
    m.boule(c + Vector((0, 0.074, 0.140)), (0.034, 0.036, 0.033), gris, "tete", 10, 8)
    m.tube(c + Vector((0, 0.100, 0.136)), c + Vector((0, 0.134, 0.126)), 0.011, 0.002, 0xF0A050, "tete", 6)
    for sx in (1, -1):
        m.boule(c + Vector((sx * 0.029, 0.088, 0.146)), (0.007, 0.008, 0.008), 0xE8663C, "tete", 6, 5)
        m.lame([c + Vector((sx * 0.050, 0.030, 0.070)), c + Vector((sx * 0.062, -0.030, 0.064)), c + Vector((sx * 0.034, -0.118, 0.052))], (0.026, 0.036, 0.0), 0.012, clair, "tete", vers=(sx, 0, 0.3), zone=UNI, etapes=4)
    m.lame([c + Vector((0, -0.070, 0.052)), c + Vector((0, -0.116, 0.046)), c + Vector((0, -0.160, 0.042))], (0.026, 0.032, 0.030), 0.010, foncer(gris, 0.7), "tete", vers=(0, 0, 1), zone=UNI, etapes=3)


# --- Ce que l'on porte ----------------------------------------------------------------

def attirail(m, p, devant, bandouliere, cercle):
    """`devant`, `bandouliere` et `cercle` viennent de personnages.py, qui importe ce fichier."""
    import foule
    import voisins
    foule.attirail(m, p)
    foule.compagnon(m, p)
    voisins.attirail(m, p, devant, bandouliere)
    voisins.compagnon(m, p)
    if p.get("hublots"):
        # Des lunettes de soudeuse remontées sur le front : deux verres dans leur bague de laiton, et leur sangle.
        m.volume([Anneau((0, -0.004, z), r * 0.90, r * 0.99, "tete", ax=X, ay=Y) for z, r in ((1.632, 0.186), (1.640, 0.193), (1.660, 0.192), (1.668, 0.184))], 0x4A3328, UNI, 24)
        for sx in (1, -1):
            c = Vector((sx * 0.058, 0.176, 1.656))
            d = Vector((sx * 0.10, 0.95, 0.30)).normalized()
            m.tube(c, c + d * 0.030, 0.050, 0.047, 0xD9B45A, "tete", 14)
            m.tube(c + d * 0.027, c + d * 0.034, 0.038, 0.037, p["hublots"], "tete", 14)
            m.boule(c + d * 0.034 + Vector((-0.012, 0, 0.014)), (0.008, 0.004, 0.008), 0xFFF4DC, "tete", 6, 4)
        m.tube((-0.014, 0.196, 1.660), (0.014, 0.196, 1.660), 0.010, 0.010, 0xD9B45A, "tete", 8)
    if p.get("casque_dj"):
        # Un gros casque de DJ par-dessus le voile : deux coques, leur mousse, l'arceau.
        teinte, mousse = p["casque_dj"], 0x26262E
        for sx in (1, -1):
            m.volume([Anneau((sx * (0.196 + d), -0.010, 1.556), r, r * 1.14, "tete", ax=Y, ay=Z) for d, r in ((0.000, 0.052), (0.004, 0.060), (0.022, 0.060), (0.026, 0.052))], mousse, UNI, 18, (True, True))
            m.volume([Anneau((sx * (0.196 + d), -0.010, 1.556), r, r * 1.14, "tete", ax=Y, ay=Z) for d, r in ((0.022, 0.048), (0.024, 0.056), (0.044, 0.054), (0.054, 0.040), (0.056, 0.020))], teinte, UNI, 18, (True, True))
            m.tube((sx * 0.250, -0.010, 1.556), (sx * 0.256, -0.010, 1.556), 0.024, 0.022, 0xF6F4EE, "tete", 14)
        m.volume([Anneau((0.216 * math.cos(math.pi * k / 16.0), -0.014, 1.600 + 0.220 * math.sin(math.pi * k / 16.0)), 0.011, 0.024, "tete", 3.0,
                         ax=Vector((math.cos(math.pi * k / 16.0), 0, math.sin(math.pi * k / 16.0))), ay=Y) for k in range(17)], teinte, UNI, 10, (True, True))
        m.volume([Anneau((0.206 * math.cos(math.pi * k / 16.0), -0.014, 1.600 + 0.209 * math.sin(math.pi * k / 16.0)), 0.007, 0.020, "tete", 3.0,
                         ax=Vector((math.cos(math.pi * k / 16.0), 0, math.sin(math.pi * k / 16.0))), ay=Y) for k in range(4, 13)], mousse, UNI, 8, (True, True))
    if p.get("diapason"):
        # Un diapason d'argent en guise de croix, au bout de sa chaîne, sur la collerette blanche.
        acier, lin_ = p["diapason"], 0xF6F4EE
        m.volume([Anneau((0, 0.002, z), rx, ry, "torse", 2.2, ax=X, ay=Y) for z, rx, ry in ((1.262, 0.150, 0.116), (1.268, 0.158, 0.124), (1.320, 0.146, 0.106), (1.362, 0.098, 0.078), (1.396, 0.062, 0.058), (1.402, 0.052, 0.050))],
                 lin_, UNI, 26, relief=lambda a, i, t: 1.0 + 0.010 * math.cos(a * 13))
        y = 0.128
        for sx in (1, -1):
            _fil_courbe(m, [(sx * 0.060, 0.066, 1.376), (sx * 0.044, 0.108, 1.318), (sx * 0.018, y, 1.252), (0, y + 0.004, 1.236)], 0.0040, acier, "torse")
            m.tube((sx * 0.0135, y + 0.010, 1.176), (sx * 0.0135, y + 0.012, 1.104), 0.0062, 0.0062, acier, "torse", 7)
        m.volume([Anneau((0.0135 * math.cos(math.pi * k / 6.0), y + 0.010, 1.176 + 0.0135 * math.sin(math.pi * k / 6.0)), 0.0062, 0.0062, "torse") for k in range(7)], acier, UNI, 7)
        m.tube((0, y + 0.009, 1.190), (0, y + 0.004, 1.236), 0.0055, 0.0055, acier, "torse", 7)
    if p.get("cordeliere"):
        # Une cordelière nouée à la taille, ses deux bouts, et trois nœuds sur le plus long.
        c = p["cordeliere"]
        for z in (0.994, 1.008):
            m.volume([Anneau((0, 0, z - 0.006), 0.153, 0.114, "bassin", 2.2, ax=X, ay=Y), Anneau((0, 0, z), 0.158, 0.119, "bassin", 2.2, ax=X, ay=Y), Anneau((0, 0, z + 0.006), 0.153, 0.114, "bassin", 2.2, ax=X, ay=Y)], c, UNI, 22)
        m.boule((0.082, 0.112, 1.000), (0.018, 0.016, 0.018), c, "bassin", 9, 7)
        for x, bas_, noeuds in ((0.094, 0.640, 3), (0.074, 0.760, 1)):
            points = [(0.082 + (x - 0.082) * k / 5.0, 0.114 + 0.016 * k + 0.004 * math.sin(k), 0.994 + (bas_ - 0.994) * k / 5.0) for k in range(6)]
            _fil_courbe(m, points, 0.0060, c, "bassin", 6)
            for k in range(noeuds):
                m.boule(Vector(points[-1]).lerp(Vector(points[2]), k / 3.0), (0.0125, 0.0115, 0.0145), c, "bassin", 8, 6)
    if p.get("bracelets"):
        # Les bracelets de tous ses festivals, au poignet gauche.
        for k, teinte in enumerate(p["bracelets"]):
            q = Vector((0.244, 0.013 + 0.002 * k, 0.846 - 0.013 * k))
            m.volume([Anneau(q + Vector((0, 0, d)), r, r, MAIN_G, ax=X, ay=Y) for d, r in ((-0.0055, 0.046), (-0.0040, 0.0555), (0.0040, 0.0555), (0.0055, 0.046))], teinte, UNI, 12, (True, True))
    if p.get("lacets"):
        # Des baskets aux lacets vifs, sous l'habit.
        for sx, cote in ((1, "G"), (-1, "D")):
            for k in range(3):
                q = Vector((sx * 0.092, 0.050 + 0.026 * k, 0.084 - 0.011 * k))
                m.tube(q + Vector((-0.030, 0, 0)), q + Vector((0.030, 0, 0)), 0.0055, 0.0055, p["lacets"], "pied_" + cote, 6)
            for s in (1, -1):
                m.lame([(sx * 0.092, 0.036, 0.094), (sx * 0.092 + s * 0.022, 0.034, 0.106), (sx * 0.092 + s * 0.036, 0.040, 0.090)], (0.006, 0.010, 0.004), 0.005, p["lacets"], "pied_" + cote, vers=(0, 0.3, 1), zone=UNI, etapes=3)
    if p.get("canne_peche"):
        # La canne sur l'épaule, son moulinet, et le fil qui pend sans hameçon.
        bois = p["canne_peche"]
        haut_ = Vector((-0.440, -0.420, 2.260))
        m.tube((-0.232, 0.080, 0.600), (-0.310, -0.110, 1.320), 0.016, 0.012, bois, MAIN_D, 7)
        m.tube((-0.310, -0.110, 1.320), haut_, 0.011, 0.005, bois, MAIN_D, 6)
        m.tube((-0.252, 0.062, 0.700), (-0.212, 0.062, 0.700), 0.030, 0.030, 0xC8CCD8, MAIN_D, 12)
        _fil_courbe(m, [haut_, haut_ + Vector((0.0, -0.030, -0.20)), haut_ + Vector((0.01, -0.030, -0.42))], 0.0022, 0xE8E8F0, MAIN_D, 4)
        m.boule(haut_ + Vector((0.01, -0.030, -0.44)), (0.018, 0.018, 0.024), 0xE0243A, MAIN_D, 8, 6)
    if p.get("seau"):
        c = p["seau"]
        m.volume([Anneau((0.262, 0.030, 0.430), 0.072, 0.072, MAIN_G, ax=X, ay=Y), Anneau((0.262, 0.030, 0.600), 0.094, 0.094, MAIN_G, ax=X, ay=Y),
                  Anneau((0.262, 0.030, 0.610), 0.099, 0.099, MAIN_G, ax=X, ay=Y), Anneau((0.262, 0.030, 0.606), 0.088, 0.088, MAIN_G, ax=X, ay=Y), Anneau((0.262, 0.030, 0.560), 0.084, 0.084, MAIN_G, ax=X, ay=Y)], c, UNI, 18, (True, True))
        _fil_courbe(m, [(0.262, 0.030 + 0.095 * math.cos(math.pi * k / 8.0), 0.606 + 0.120 * math.sin(math.pi * k / 8.0)) for k in range(9)], 0.0055, 0xC8CCD8, MAIN_G)
    if p.get("valise"):
        # Une grosse valise couverte d'étiquettes de voyages qu'il n'a pas faits.
        c = p["valise"]
        _boite(m, (0.268, 0.030, 0.430), (0.062, 0.235, 0.190), c, MAIN_G)
        for y in (-0.110, 0.170):
            _boite(m, (0.268, y, 0.430), (0.066, 0.014, 0.194), foncer(c, 0.62), MAIN_G)
        _fil_courbe(m, [(0.262, 0.030 + 0.050 * math.cos(math.pi * k / 6.0), 0.622 + 0.085 * math.sin(math.pi * k / 6.0)) for k in range(7)], 0.010, foncer(c, 0.5), MAIN_G, 6)
        for y, z, teinte in ((0.060, 0.500, 0xF2C94C), (-0.030, 0.400, 0xE45B5B), (0.085, 0.350, 0x4FA9D8)):
            m.tube((0.330, y, z), (0.334, y, z), 0.036, 0.036, teinte, MAIN_G, 12)
    if p.get("panier"):
        # Le panier de la vigneronne : osier et grappes.
        osier = p["panier"]
        m.volume([Anneau((0.264, 0.030, 0.460), 0.070, 0.110, MAIN_G, ax=X, ay=Y), Anneau((0.264, 0.030, 0.560), 0.096, 0.146, MAIN_G, ax=X, ay=Y), Anneau((0.264, 0.030, 0.575), 0.100, 0.150, MAIN_G, ax=X, ay=Y),
                  Anneau((0.264, 0.030, 0.560), 0.084, 0.132, MAIN_G, ax=X, ay=Y)], osier, UNI, 18, (True, True))
        _fil_courbe(m, [(0.262, 0.030 + 0.140 * math.cos(math.pi * k / 8.0), 0.565 + 0.165 * math.sin(math.pi * k / 8.0)) for k in range(9)], 0.010, foncer(osier, 0.8), MAIN_G, 6)
        for k in range(15):
            a = 2.4 * k
            r = 0.085 * math.sqrt((k + 0.5) / 15.0)
            m.boule((0.264 + 0.7 * r * math.cos(a), 0.030 + 1.25 * r * math.sin(a), 0.600 + 0.022 * (1 - k / 15.0)), (0.024, 0.024, 0.024), 0x6A2E7A if k % 3 else 0x8FB84A, MAIN_G, 8, 6)
    if p.get("tuba"):
        # Le tuba de Barnabé lui mange le torse ; le pavillon dépasse de son épaule.
        cuivre = p["tuba"]
        c = Vector((0.020, 0.215, 1.130))
        for r, e, y in ((0.150, 0.034, 0.0), (0.098, 0.022, 0.030)):
            m.volume([Anneau(c + Vector((r * math.cos(a), y, r * 1.12 * math.sin(a))), e, e, "torse", ax=Vector((math.cos(a), 0, math.sin(a))), ay=Y) for a in [math.tau * k / 24 for k in range(25)]], cuivre, UNI, 10)
        monte = [(0.150, 0.205, 1.120, 0.042), (0.196, 0.190, 1.250, 0.050), (0.240, 0.175, 1.370, 0.062), (0.290, 0.165, 1.480, 0.090), (0.330, 0.165, 1.555, 0.146), (0.338, 0.166, 1.582, 0.190), (0.338, 0.166, 1.588, 0.188)]
        m.volume([Anneau((x, y, z), r, r, "torse", ax=X, ay=Y) for x, y, z, r in monte] + [Anneau((0.326, 0.166, 1.545), 0.114, 0.114, "torse", ax=X, ay=Y), Anneau((0.290, 0.166, 1.460), 0.058, 0.058, "torse", ax=X, ay=Y)],
                 cuivre, UNI, 20, (True, True))
        for k in range(3):
            x = -0.045 + 0.045 * k
            m.tube((x, 0.268, 1.080), (x, 0.268, 1.215), 0.015, 0.015, foncer(cuivre, 0.8), "torse", 9)
            m.boule((x, 0.268, 1.224), (0.017, 0.017, 0.008), 0xF6F4EE, "torse", 9, 5)
        _fil_courbe(m, [(-0.075, 0.250, 1.200), (-0.060, 0.240, 1.300), (-0.020, 0.225, 1.380), (0.000, 0.190, 1.415)], 0.011, cuivre, "torse", 8)
        m.tube((0.000, 0.190, 1.415), (0.002, 0.168, 1.430), 0.012, 0.021, 0xE8E8F0, "torse", 10)
    if p.get("livres"):
        # Une pile de livres calée sous le bras gauche.
        z = 0.800
        for k, teinte in enumerate(p["livres"]):
            h = 0.020 + 0.006 * ((k * 7) % 3)
            _boite(m, (0.252 + 0.006 * (k % 2), 0.075 - 0.008 * (k % 3), z + h), (0.062, 0.088, h), teinte, MAIN_G)
            _boite(m, (0.258 + 0.006 * (k % 2), 0.080 - 0.008 * (k % 3), z + h), (0.060, 0.086, h * 0.72), 0xF6F0DC, MAIN_G)
            z += 2 * h + 0.002
    if p.get("parapluie_tenu"):
        # Un grand parapluie fermé, la pointe en l'air ; `fanion` : celui des visites guidées.
        toile = p["parapluie_tenu"]
        m.tube((-0.234, 0.034, 0.640), (-0.234, 0.120, 1.720), 0.0085, 0.0085, 0x5A3A2A, MAIN_D, 7)
        m.volume([Anneau(Vector((-0.234, 0.034, 0.640)).lerp(Vector((-0.234, 0.120, 1.720)), t), r, r, MAIN_D, ax=X, ay=Y) for t, r in ((0.40, 0.012), (0.42, 0.050), (0.56, 0.044), (0.78, 0.028), (0.95, 0.010))],
                 toile, UNI, 12, (True, True), relief=lambda a, i, t: 1.0 + 0.10 * math.cos(a * 8))
        _fil_courbe(m, [(-0.234, 0.034 - 0.030 + 0.030 * math.cos(a), 0.640 - 0.030 * math.sin(a)) for a in (0.0, 0.7, 1.4, 2.1, 2.8)], 0.011, 0x5A3A2A, MAIN_D, 7)
        if p.get("fanion"):
            m.lame([(-0.234, 0.118, 1.690), (-0.300, 0.120, 1.670), (-0.420, 0.122, 1.660)], (0.052, 0.040, 0.0), 0.006, p["fanion"], MAIN_D, vers=(0, 1, 0), zone=UNI, etapes=4)
    if p.get("megaphone"):
        c = p["megaphone"]
        m.volume([Anneau((-0.236, y, z), r, r, MAIN_D, ax=X, ay=Z) for y, z, r in ((0.000, 0.735, 0.020), (0.030, 0.735, 0.030), (0.140, 0.735, 0.044), (0.215, 0.735, 0.086), (0.225, 0.735, 0.092), (0.215, 0.735, 0.076), (0.120, 0.735, 0.030))], c, UNI, 18, (True, True))
        m.tube((-0.236, 0.050, 0.720), (-0.236, 0.036, 0.640), 0.014, 0.012, 0x2A2A30, MAIN_D, 8)
    if p.get("planchette"):
        # La pétition du jour, et le stylo au bout de sa ficelle.
        _boite(m, (0.258, 0.105, 0.760), (0.008, 0.088, 0.115), p["planchette"], MAIN_G)
        _boite(m, (0.268, 0.105, 0.752), (0.004, 0.076, 0.098), 0xFDFBF2, MAIN_G)
        for k in range(5):
            _boite(m, (0.273, 0.105 - 0.010 * (k % 2), 0.812 - 0.030 * k), (0.002, 0.056 - 0.012 * (k % 2), 0.004), 0x4A5A7A, MAIN_G)
        m.tube((0.262, 0.080, 0.872), (0.262, 0.130, 0.872), 0.012, 0.012, 0xC8CCD8, MAIN_G, 8)
    if p.get("sac_cube"):
        # Le cube du livreur, plus large que lui.
        c = p["sac_cube"]
        _boite(m, (0, -0.292, 1.165), (0.190, 0.160, 0.195), c, "torse", bombe=0.004)
        _boite(m, (0, -0.292, 1.235), (0.193, 0.163, 0.018), 0xF6F4EE, "torse")
        m.tube((0, -0.450, 1.120), (0, -0.458, 1.120), 0.062, 0.062, p.get("sac2", 0xF2C94C), "torse", 18)
        for sx in (1, -1):
            m.lame([(sx * 0.085, -0.120, 1.330), (sx * 0.112, -0.020, 1.354), (sx * 0.114, 0.085, 1.300), (sx * 0.128, 0.100, 1.180), (sx * 0.140, 0.020, 1.060), (sx * 0.120, -0.120, 1.010)],
                   (0.019, 0.019, 0.016), 0.008, foncer(c, 0.55), "torse", zone=UNI, etapes=9)
    if p.get("dossard"):
        # Le dossard d'une course où il n'est pas inscrit.
        z0 = 1.180
        y = max(devant(p, x, z) for x in (0.0, 0.05) for z in (1.12, 1.24)) + 0.006
        _boite(m, (0, y, z0), (0.082, 0.004, 0.066), 0xFDFBF2, "torse")
        for a, b in (((-0.056, 0.036), (-0.056, -0.004)), ((-0.056, -0.004), (-0.012, -0.004)), ((-0.024, 0.036), (-0.024, -0.038)), ((0.014, 0.036), (0.054, 0.036)), ((0.054, 0.036), (0.054, 0.0)), ((0.054, 0.0), (0.014, -0.038)), ((0.014, -0.038), (0.054, -0.038))):
            m.tube((-a[0], y + 0.006, z0 + a[1]), (-b[0], y + 0.006, z0 + b[1]), 0.0065, 0.0065, p["dossard"], "torse", 5)
    if p.get("cle"):
        acier = p["cle"]
        m.tube((-0.236, 0.020, 0.560), (-0.236, 0.075, 0.930), 0.013, 0.015, acier, MAIN_D, 8)
        for s in (1, -1):
            m.lame([(-0.236, 0.075, 0.925), (-0.236 , 0.080 + s * 0.040, 0.965), (-0.236, 0.092 + s * 0.030, 1.015)], (0.016, 0.018, 0.012), 0.016, acier, MAIN_D, vers=(1, 0, 0), zone=UNI, etapes=4)
    if p.get("enfumoir"):
        # L'enfumoir de l'apicultrice : un pot de métal, son bec, son soufflet.
        m.volume([Anneau((-0.240, 0.070, z), r, r, MAIN_D, ax=X, ay=Y) for z, r in ((0.560, 0.046), (0.565, 0.050), (0.700, 0.050), (0.720, 0.042), (0.765, 0.016))], 0xC8CCD8, UNI, 16, (True, True))
        m.tube((-0.240, 0.070, 0.750), (-0.240, 0.140, 0.790), 0.020, 0.011, 0xC8CCD8, MAIN_D, 9)
        _boite(m, (-0.240, -0.010, 0.640), (0.036, 0.022, 0.062), p["enfumoir"], MAIN_D)
    if p.get("manette"):
        c = p["manette"]
        m.boule((-0.236, 0.075, 0.700), (0.052, 0.030, 0.022), c, MAIN_D, 12, 8)
        for s in (1, -1):
            m.boule((-0.236 + s * 0.046, 0.058, 0.688), (0.022, 0.038, 0.020), c, MAIN_D, 10, 7)
            m.boule((-0.236 + s * 0.026, 0.080, 0.722), (0.009, 0.009, 0.008), 0xE45B5B if s > 0 else 0x4FA9D8, MAIN_D, 7, 5)
    if p.get("craie"):
        # Une craie longue comme la main, plantée dans le chignon.
        m.tube((-0.105, -0.150, 1.705), (0.120, -0.175, 1.790), 0.0125, 0.0125, p["craie"], "tete", 9)
    if p.get("manchettes"):
        # Des manchettes de lustrine, de celles qui ne craignent plus rien.
        for sx, avant in ((1, MAIN_G), (-1, MAIN_D)):
            q0, q1 = Vector((sx * 0.235, 0, 1.03)), Vector((sx * 0.245, 0.02, 0.80))
            m.volume([Anneau(q0.lerp(q1, t), r, r, avant, ax=X, ay=Y) for t, r in ((0.30, 0.040), (0.33, 0.050), (0.62, 0.049), (0.90, 0.047), (0.93, 0.038))], p["manchettes"], UNI, 14, (True, True))
    if p.get("chiffons"):
        # Les fendeurs s'emmaillotaient les jambes de vieux chiffons : l'ardoise coupe.
        for sx, cote in ((1, "G"), (-1, "D")):
            q0, q1 = Vector((sx * 0.09, 0, 0.47)), Vector((sx * 0.09, 0, 0.08))
            for k in range(6):
                t = 0.20 + 0.115 * k
                m.volume([Anneau(q0.lerp(q1, t + d), r - 0.0045 * k, r - 0.0045 * k, "tibia_" + cote, ax=Vector((1, 0, 0.10 if k % 2 else -0.10)), ay=Y) for d, r in ((0.0, 0.070), (0.012, 0.086), (0.095, 0.087), (0.112, 0.072))],
                         p["chiffons"][k % len(p["chiffons"])], UNI, 14, (True, True))
    if p.get("perche_du_fil"):
        # La perche du fil, debout à côté d'elle, plus haute que tout le monde.
        bas_, haut_ = Vector((-0.250, 0.075, 0.020)), Vector((-0.215, 0.010, 2.340))
        for k in range(12):
            m.tube(bas_.lerp(haut_, k / 12.0), bas_.lerp(haut_, (k + 1) / 12.0), 0.0125, 0.0125, p["perche_du_fil"] if k % 2 else 0xD8432E, MAIN_D, 8)
        m.boule(haut_, (0.024, 0.024, 0.024), 0xE8C860, MAIN_D, 9, 6)
    if p.get("canne"):
        c = p["canne"]
        m.tube((-0.236, 0.060, 0.030), (-0.236, 0.036, 0.740), 0.011, 0.012, c, MAIN_D, 8)
        m.boule((-0.236, 0.036, 0.752), (0.021, 0.021, 0.019), 0xE8C860, MAIN_D, 10, 7)
    if p.get("bouteille"):
        # Une bouteille tenue par le col, étiquette vers le client.
        c = p["bouteille"]
        m.volume([Anneau((-0.240, 0.062, z), r, r, MAIN_D, ax=X, ay=Y) for z, r in ((0.440, 0.036), (0.446, 0.041), (0.590, 0.041), (0.632, 0.030), (0.668, 0.0155), (0.752, 0.0145), (0.756, 0.0175), (0.772, 0.0175))], c, UNI, 16, (True, True))
        m.volume([Anneau((-0.240, 0.062, z), 0.0425, 0.0425, MAIN_D, ax=X, ay=Y) for z in (0.486, 0.562)], 0xF4EAD0, UNI, 16)
        m.volume([Anneau((-0.240, 0.062, z), 0.0432, 0.0432, MAIN_D, ax=X, ay=Y) for z in (0.500, 0.510)], 0x9A2440, UNI, 16)
        m.tube((-0.240, 0.062, 0.770), (-0.240, 0.062, 0.786), 0.012, 0.013, 0xC89A66, MAIN_D, 9)
    if p.get("boule_cristal"):
        c = p["boule_cristal"]
        m.boule((0.254, 0.092, 0.795), (0.072, 0.072, 0.072), c, MAIN_G, 18, 12)
        m.boule((0.236, 0.140, 0.836), (0.016, 0.010, 0.014), 0xFFFFFF, MAIN_G, 8, 6)
        m.volume([Anneau((0.254, 0.088, 0.722), 0.040, 0.040, MAIN_G, ax=X, ay=Y), Anneau((0.254, 0.090, 0.738), 0.050, 0.050, MAIN_G, ax=X, ay=Y)], 0xE8C860, UNI, 14, (True, False))
    if p.get("carnet"):
        c = p["carnet"]
        _boite(m, (0.258, 0.100, 0.745), (0.013, 0.058, 0.080), c, MAIN_G)
        _boite(m, (0.262, 0.104, 0.745), (0.012, 0.055, 0.076), 0xFDFBF2, MAIN_G)
        m.lame([(0.276, 0.080, 0.720), (0.282, 0.130, 0.800), (0.286, 0.170, 0.900)], (0.005, 0.020, 0.0), 0.005, 0xF6F4EE, MAIN_G, vers=(1, 0, 0), zone=UNI, etapes=4)
    if p.get("corde"):
        # Une corde lovée en travers du buste, deux mousquetons à la hanche.
        for d in (0.0, 0.022, -0.022):
            bandouliere(m, p, p["corde"] if d else foncer(p["corde"], 0.8), 0.011, 0.138 + d, -0.150 + d)
        for k in range(2):
            m.volume([Anneau((-0.172, 0.040 + 0.036 * k + 0.015 * math.cos(math.tau * i / 10.0), 0.905 + 0.030 * math.sin(math.tau * i / 10.0)), 0.0055, 0.0055, "bassin") for i in range(11)], 0xC8CCD8 if k else 0x4FA9D8, UNI, 5)
    if p.get("jumelles") or p.get("appareil"):
        c = p.get("jumelles") or p.get("appareil")
        y = devant(p, 0.04, 1.165)
        for sx in (1, -1):
            m.lame([(sx * 0.050, 0.030, 1.392), (sx * 0.056, 0.096, 1.312), (sx * 0.040, y + 0.012, 1.195)], (0.005, 0.005, 0.005), 0.005, 0x2A2A30, "torse", vers=(0, 1, 0.1), zone=UNI, etapes=5)
        if p.get("jumelles"):
            for sx in (1, -1):
                m.tube((sx * 0.026, y + 0.012, 1.200), (sx * 0.030, y + 0.074, 1.165), 0.019, 0.026, c, "torse", 12)
                m.tube((sx * 0.030, y + 0.073, 1.166), (sx * 0.0302, y + 0.077, 1.164), 0.020, 0.020, 0x9AD0F0, "torse", 12)
            m.tube((-0.020, y + 0.040, 1.186), (0.020, y + 0.040, 1.186), 0.010, 0.010, c, "torse", 8)
        else:
            _boite(m, (0, y + 0.032, 1.175), (0.056, 0.024, 0.036), c, "torse")
            m.tube((0, y + 0.052, 1.172), (0, y + 0.092, 1.172), 0.029, 0.027, 0x2A2A30, "torse", 14)
            m.tube((0, y + 0.092, 1.172), (0, y + 0.094, 1.172), 0.020, 0.020, 0x9AD0F0, "torse", 14)
    if p.get("stethoscope"):
        c = p["stethoscope"]
        y = devant(p, 0.03, 1.18) + 0.010
        for sx in (1, -1):
            _fil_courbe(m, [(sx * 0.030, -0.056, 1.408), (sx * 0.066, 0.010, 1.398), (sx * 0.058, 0.080, 1.350), (sx * 0.050, devant(p, 0.05, 1.27) + 0.010, 1.270), (sx * 0.028, y, 1.205)], 0.0065, c, "torse", 6)
        _fil_courbe(m, [(-0.028, y, 1.205), (0.0, y + 0.004, 1.170), (0.028, y, 1.205)], 0.0065, c, "torse", 6)
        _fil_courbe(m, [(0.0, y + 0.004, 1.170), (0.012, y + 0.006, 1.110)], 0.0065, c, "torse", 6)
        m.tube((0.012, y - 0.004, 1.095), (0.012, y + 0.014, 1.095), 0.021, 0.021, 0xD8DCE8, "torse", 14)
    if p.get("etiquettes"):
        # Léontine étiquette tout ce qu'elle possède, elle comprise.
        for q, os_ in (((-0.150, 0.128, 1.640), "tete"), ((0.092, devant(p, 0.092, 1.24) + 0.012, 1.215), "torse"), ((-0.070, devant(p, 0.07, 1.10) + 0.012, 1.080), "torse")):
            q = Vector(q)
            _fil_courbe(m, [q, q + Vector((0, 0.010, -0.034))], 0.0022, 0xC8322E, os_, 4)
            _boite(m, q + Vector((0, 0.012, -0.060)), (0.022, 0.003, 0.029), 0xFDFBF2, os_)
            _boite(m, q + Vector((0, 0.0155, -0.062)), (0.013, 0.0015, 0.004), 0xC8322E, os_)
    if p.get("tricolore"):
        for d, teinte in ((0.032, 0x2F4C8C), (0.0, 0xF6F4EE), (-0.032, 0xD8342E)):
            bandouliere(m, p, teinte, 0.0165, 0.128 + d, -0.140 + d)
    if p.get("collier"):
        for k in range(15):
            a = math.radians(-98 + 14 * k)
            m.boule((0.098 * math.sin(a), 0.018 + 0.092 * math.cos(a), 1.364 - 0.046 * max(0.0, math.cos(a)) ** 2), (0.0125, 0.0125, 0.0125), p["collier"], "torse", 8, 6)
    if p.get("tastevin"):
        # La petite coupe d'argent des cavistes, au bout de sa chaîne.
        y = devant(p, 0.0, 1.17) + 0.012
        for sx in (1, -1):
            _fil_courbe(m, [(sx * 0.098, -0.010, 1.372), (sx * 0.082, devant(p, 0.082, 1.30) + 0.010, 1.300), (sx * 0.034, y + 0.002, 1.215), (0, y + 0.002, 1.190)], 0.0050, p["tastevin"], "torse", 5)
        m.tube((0, y, 1.160), (0, y + 0.010, 1.160), 0.024, 0.036, p["tastevin"], "torse", 16)
        m.tube((0, y + 0.010, 1.160), (0, y + 0.0105, 1.160), 0.030, 0.030, 0x8A1E3A, "torse", 14)
    if p.get("monocle"):
        c = Vector((-0.0635, 0.162, 1.5385))
        cercle(m, c, 0.050, 0.0050, p["monocle"], haut=0.96, bombe=0.010)
        _fil_courbe(m, [c + Vector((-0.050, -0.008, 0)), Vector((-0.120, 0.110, 1.470)), Vector((-0.110, 0.100, 1.380)), Vector((-0.080, devant(p, 0.08, 1.28) + 0.010, 1.280))], 0.0025, p["monocle"], {"tete": 0.6, "torse": 0.4}, 4)
    if p.get("pipe"):
        m.tube((0.022, 0.146, 1.452), (0.052, 0.232, 1.432), 0.0065, 0.0075, 0x2A2A30, "tete", 7)
        m.tube((0.052, 0.236, 1.420), (0.052, 0.240, 1.478), 0.019, 0.024, p["pipe"], "tete", 12)
        m.tube((0.052, 0.240, 1.476), (0.052, 0.240, 1.480), 0.016, 0.016, 0x3A2A22, "tete", 10)
    if p.get("badge"):
        y = devant(p, 0.09, 1.25)
        m.tube((0.090, y + 0.002, 1.250), (0.092, y + 0.012, 1.250), 0.026, 0.026, p["badge"], "torse", 16)
        m.tube((0.092, y + 0.012, 1.250), (0.0922, y + 0.014, 1.250), 0.018, 0.018, 0xF6F4EE, "torse", 14)
    if p.get("pochette"):
        y = devant(p, 0.085, 1.245)
        for k in range(3):
            m.lame([(0.070 + 0.014 * k, y + 0.004, 1.238), (0.068 + 0.016 * k, y + 0.010, 1.262), (0.064 + 0.020 * k, y + 0.010, 1.284)], (0.010, 0.011, 0.0), 0.005, p["pochette"], "torse", vers=(0, 1, 0), zone=UNI, etapes=3)
    if p.get("favoris"):
        # De larges favoris, qui descendent jusqu'à la mâchoire.
        for sx in (1, -1):
            m.lame([(sx * 0.144, 0.018, 1.590), (sx * 0.150, 0.040, 1.520), (sx * 0.128, 0.084, 1.458)], (0.020, 0.034, 0.010), 0.018, p["cheveux"], "tete", etapes=5)
