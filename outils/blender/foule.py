"""L'attirail des nouveaux venus (gens.py, à partir de la v50) : ce qu'ils portent, ce qu'ils tiennent, et qui les suit.

coiffe(m, p) et attirail(m, p) complètent ceux d'attirail.py, qui les appelle. compagnon(m, p) pose la bête, le légume ou
la voiture d'enfant qui va avec quelqu'un : tout ce qu'il dessine pèse sur un seul os, « compagnon », planté au sol à
côté du personnage (personnages.py l'ajoute alors au squelette), et qui se dandine quand on marche.
Le personnage regarde vers +Y : pour qui le regarde, les x positifs (les os notés G) sont à gauche.
"""
import math

import bpy  # noqa: F401  (à charger avant mathutils)
from mathutils import Vector

from corps import UNI, X, Y, Z, Anneau, foncer

MAIN_G, MAIN_D = "avant_bras_G", "avant_bras_D"
BETE = "compagnon"
## Ce qui se tient à la main droite, à la main gauche : elle se referme dessus (attirail.tient).
TENUS_D = ("torches", "tickets", "truelle", "pliant", "sceptre", "laisse")
TENUS_G = ("torches", "journal", "skate", "bocal", "tricot", "cageot", "plateau", "thermos", "ficelle")
## Où se tient le compagnon de chacun : (côté, avant, hauteur de son milieu). Son os est planté là.
COMPAGNONS = {"chien": (0.50, 0.16, 0.30), "cochon": (-0.56, 0.22, 0.28), "chou": (-0.46, 0.14, 0.12), "poussette": (0.0, 0.70, 0.45),
              "caddie": (-0.37, -0.30, 0.40), "velo": (-0.47, 0.10, 0.45), "remorque": (0.0, -0.84, 0.40),
              "brebis": (0.62, 0.15, 0.40), "biscotte": (0.12, -1.15, 0.22)}      # ces deux-là sont dessinés par voisins.py


def ou_compagnon(p):
    """Le milieu du compagnon de ce personnage, ou rien."""
    for nom, ou in COMPAGNONS.items():
        if p.get(nom):
            return ou
    return None


def _boite(m, c, demi, couleur, os_, coins=7.0):
    x, y, z = c
    a, b, h = demi
    m.volume([Anneau((x, y, z - h), a * 0.97, b * 0.97, os_, coins, ax=X, ay=Y), Anneau((x, y, z - h * 0.94), a, b, os_, coins, ax=X, ay=Y),
              Anneau((x, y, z + h * 0.94), a, b, os_, coins, ax=X, ay=Y), Anneau((x, y, z + h), a * 0.97, b * 0.97, os_, coins, ax=X, ay=Y)], couleur, UNI, 16, (True, True))


def _poche(p):
    """Où affleure la poche de poitrine (le torse de corps.py, à hauteur de poche)."""
    return 0.103 + 0.026 * p.get("buste", 0.0)


def _fil(m, points, r, couleur, os_, segs=5):
    m.volume([Anneau(q, r, r, os_) for q in points], couleur, UNI, segs, (True, True))


def _roue(m, c, r, large, os_, pneu=0x2A2A30, moyeu=0xC8CCD8, segs=16):
    """Une roue debout, qui roule vers l'avant : son axe est en travers."""
    c = Vector(c)
    m.tube(c - X * large, c + X * large, r, r, pneu, os_, segs)
    m.tube(c - X * (large + 0.004), c + X * (large + 0.004), r * 0.55, r * 0.55, moyeu, os_, 10)


# --- Sur la tête -------------------------------------------------------------------------

def coiffe(m, p):
    if p.get("couronne_carton"):
        # Du carton doré, découpé aux ciseaux à bouts ronds, et un peu trop grand.
        or_ = p["couronne_carton"]
        m.volume([Anneau((0, -0.006, 1.690), 0.190, 0.196, "tete", ax=X, ay=Y), Anneau((0, -0.006, 1.760), 0.196, 0.202, "tete", ax=X, ay=Y),
                  Anneau((0, -0.006, 1.760), 0.186, 0.192, "tete", ax=X, ay=Y), Anneau((0, -0.006, 1.690), 0.180, 0.186, "tete", ax=X, ay=Y)], or_, UNI, 20, (False, False))
        for k in range(8):
            a = math.tau * k / 8
            pied = Vector((0.191 * math.sin(a), -0.006 + 0.197 * math.cos(a), 1.755))
            m.tube(pied, pied + Vector((0.012 * math.sin(a), 0.012 * math.cos(a), 0.075)), 0.036, 0.004, or_, "tete", 4)
            m.boule(pied + Vector((0.006 * math.sin(a), 0.006 * math.cos(a), -0.030)), (0.013, 0.013, 0.013), (0xD8342E, 0x2F6F8F, 0x3F8A4A)[k % 3], "tete", 6, 5)
    if p.get("crete"):
        # La crête : sept pointes dressées, de la nuque au front.
        for k in range(7):
            a = math.radians(-58 + 116 * k / 6)
            pied = Vector((0, -0.006 + 0.150 * math.sin(a), 1.585 + 0.168 * math.cos(a)))
            m.tube(pied, pied + Vector((0, 0.085 * math.sin(a), 0.105 * math.cos(a) + 0.030)), 0.034, 0.003, p["crete"], "tete", 5, aplati=0.45)
    if p.get("masque_plongee"):
        # Un masque de plongée remonté sur le front, et son tuba qui dépasse.
        c = p["masque_plongee"]
        _boite(m, (0, 0.166, 1.668), (0.098, 0.024, 0.036), c, "tete", 4.0)
        _boite(m, (0, 0.186, 1.668), (0.084, 0.008, 0.026), 0xBFE6F4, "tete", 4.0)
        m.volume([Anneau((0, -0.006, 1.668), 0.186, 0.190, "tete", ax=X, ay=Y), Anneau((0, -0.006, 1.690), 0.184, 0.188, "tete", ax=X, ay=Y)], foncer(c, 0.7), UNI, 18, (False, False))
        _fil(m, [(-0.190, 0.060, 1.560), (-0.196, 0.030, 1.640), (-0.196, 0.000, 1.760), (-0.196, -0.010, 1.850)], 0.014, 0xF2742A, "tete", 7)
    if p.get("retroviseur"):
        # Un rétroviseur pour lunettes, vendu par l'opticienne. Il ne s'en sert pas : il préfère la surprise.
        _fil(m, [(0.172, 0.100, 1.560), (0.214, 0.128, 1.584), (0.250, 0.140, 1.600)], 0.0045, 0x4A4A52, "tete", 4)
        m.boule((0.266, 0.140, 1.604), (0.034, 0.005, 0.025), p["retroviseur"], "tete", 10, 6)
        m.boule((0.266, 0.146, 1.604), (0.037, 0.004, 0.028), 0x4A4A52, "tete", 10, 6)
    if p.get("passoire"):
        # Une passoire sur la tête, et deux antennes : la mode de l'an deux mille cent vingt-six.
        acier = p["passoire"]
        m.volume([Anneau((0, -0.006, 1.640), 0.196, 0.200, "tete", ax=X, ay=Y), Anneau((0, -0.006, 1.700), 0.186, 0.190, "tete", ax=X, ay=Y),
                  Anneau((0, -0.006, 1.762), 0.142, 0.146, "tete", ax=X, ay=Y), Anneau((0, -0.006, 1.796), 0.070, 0.072, "tete", ax=X, ay=Y)], acier, UNI, 18, (False, True))
        m.volume([Anneau((0, -0.006, 1.640), 0.214, 0.218, "tete", ax=X, ay=Y), Anneau((0, -0.006, 1.646), 0.196, 0.200, "tete", ax=X, ay=Y)], foncer(acier, 0.85), UNI, 18, (False, False))
        for sx in (1, -1):
            _fil(m, [(sx * 0.080, -0.006, 1.775), (sx * 0.120, -0.010, 1.860), (sx * 0.150, -0.010, 1.930)], 0.005, acier, "tete", 4)
            m.boule((sx * 0.152, -0.010, 1.940), (0.020, 0.020, 0.020), 0xE8425A if sx > 0 else 0x4FD08A, "tete", 8, 6)


# --- Ce que l'on porte, ce que l'on tient ---------------------------------------------------------

def attirail(m, p):
    if p.get("accordeon"):
        # L'accordéon sur le ventre : deux caisses, les touches, et le soufflet entre elles.
        c = p["accordeon"]
        for sx in (1, -1):
            _boite(m, (sx * 0.170, 0.215, 1.085), (0.036, 0.072, 0.150), c, "torse")
            for k in range(5):
                m.boule((sx * 0.210, 0.215, 1.190 - 0.050 * k), (0.008, 0.015, 0.015), 0xF6F4EE if (k + (sx > 0)) % 2 else 0x26262C, "torse", 6, 5)
        m.volume([Anneau((-0.134 + 0.268 * i / 12, 0.215, 1.085), 0.062 + 0.009 * (i % 2), 0.140 + 0.010 * (i % 2), "torse", 6.0, ax=Y, ay=Z) for i in range(13)], 0x2E2A32, UNI, 14, (True, True))
        for sx in (1, -1):
            m.lame([(sx * 0.150, 0.150, 1.230), (sx * 0.130, 0.060, 1.350), (sx * 0.120, -0.060, 1.330), (sx * 0.130, -0.110, 1.200)], (0.018, 0.018, 0.016), 0.006, foncer(c, 0.6), "torse", zone=UNI, etapes=7)
    if p.get("torches"):
        # Deux torches : la flamme est en soie, mais il ne faut pas le dire.
        for os_, x in ((MAIN_D, -0.240), (MAIN_G, 0.262)):
            m.tube((x, 0.040, 0.560), (x, 0.085, 0.900), 0.012, 0.014, p["torches"], os_, 7)
            m.tube((x, 0.085, 0.900), (x, 0.092, 0.955), 0.023, 0.020, 0x2A2A30, os_, 8)
            m.boule((x, 0.096, 1.000), (0.030, 0.030, 0.056), 0xF2742A, os_, 8, 6)
            m.boule((x, 0.098, 1.028), (0.017, 0.017, 0.038), 0xF8D24A, os_, 8, 6)
    if p.get("chat_epaule"):
        # Un des quarante, monté sur l'épaule : il surveille.
        poil = p["chat_epaule"]
        c = Vector((0.172, -0.010, 1.392))
        m.boule(c + Vector((0, -0.020, 0.050)), (0.052, 0.086, 0.050), poil, "torse", 10, 8)
        m.boule(c + Vector((0.004, 0.072, 0.086)), (0.045, 0.043, 0.041), poil, "torse", 10, 8)
        for sx in (1, -1):
            m.tube(c + Vector((0.004 + sx * 0.027, 0.066, 0.112)), c + Vector((0.004 + sx * 0.034, 0.066, 0.152)), 0.017, 0.002, poil, "torse", 5)
            m.boule(c + Vector((0.004 + sx * 0.018, 0.108, 0.094)), (0.007, 0.004, 0.009), 0x9AD85A, "torse", 6, 5)
        m.boule(c + Vector((0.004, 0.113, 0.078)), (0.007, 0.006, 0.005), 0xE8909A, "torse", 6, 5)
        _fil(m, [c + Vector((0, -0.095, 0.050)), c + Vector((0.020, -0.150, 0.030)), c + Vector((0.050, -0.170, -0.040)), c + Vector((0.060, -0.150, -0.110))], 0.012, poil, "torse", 6)
    if p.get("journal"):
        # Le journal plié, le titre en couleur.
        _boite(m, (0.268, 0.062, 0.700), (0.012, 0.072, 0.112), 0xF4F0E4, MAIN_G)
        _boite(m, (0.281, 0.062, 0.776), (0.002, 0.062, 0.024), p["journal"], MAIN_G)
        for k in range(4):
            _boite(m, (0.281, 0.062, 0.728 - 0.028 * k), (0.002, 0.058, 0.005), 0x6A6A72, MAIN_G)
    if p.get("skate"):
        # La planche sous le bras, les roues vers dehors.
        _boite(m, (0.288, 0.030, 0.780), (0.011, 0.098, 0.350), p["skate"], MAIN_G, 3.0)
        for z in (0.570, 0.990):
            m.tube((0.304, -0.045, z), (0.304, 0.105, z), 0.008, 0.008, 0xC8CCD8, MAIN_G, 6)
            for y in (-0.055, 0.115):
                m.tube((0.304, y - 0.013, z), (0.304, y + 0.013, z), 0.027, 0.027, 0xF2C94C, MAIN_G, 10)
    if p.get("tickets"):
        # Trois tickets en éventail, et la pièce porte-bonheur.
        for k, teinte in enumerate((0xF2C94C, 0xE8425A, 0x4FA982)):
            _boite(m, (-0.252 - 0.005 * k, 0.050 + 0.032 * k, 0.650 - 0.012 * k), (0.002, 0.028, 0.048), teinte, MAIN_D)
        m.tube((-0.262, 0.020, 0.700), (-0.266, 0.020, 0.700), 0.016, 0.016, p["tickets"], MAIN_D, 10)
    if p.get("truelle"):
        m.tube((-0.240, 0.030, 0.640), (-0.240, 0.095, 0.640), 0.014, 0.012, 0x8A5A3A, MAIN_D, 7)
        m.tube((-0.240, 0.095, 0.640), (-0.240, 0.125, 0.612), 0.005, 0.005, 0xC8CCD8, MAIN_D, 5)
        m.lame([(-0.240, 0.122, 0.612), (-0.240, 0.185, 0.610), (-0.240, 0.262, 0.608)], (0.042, 0.036, 0.0), 0.004, p["truelle"], MAIN_D, vers=(0, 0, 1), zone=UNI, etapes=4)
    if p.get("plateau"):
        # Le plateau d'argent, vide, tenu contre la jambe entre deux services.
        m.tube((0.278, 0.050, 0.740), (0.285, 0.050, 0.740), 0.152, 0.152, p["plateau"], MAIN_G, 22)
        m.tube((0.285, 0.050, 0.740), (0.288, 0.050, 0.740), 0.132, 0.132, foncer(p["plateau"], 0.88), MAIN_G, 22)
    if p.get("tricot"):
        # La pelote, les deux aiguilles, et ce qui est déjà tricoté.
        laine = p["tricot"]
        m.boule((0.266, 0.070, 0.700), (0.052, 0.052, 0.052), laine, MAIN_G, 10, 8)
        for a in (-1.0, 1.0):
            m.tube((0.266 + 0.012 * a, 0.060, 0.700), (0.266 + 0.040 * a, 0.170, 0.820 + 0.020 * a), 0.0045, 0.003, 0xE8E0C8, MAIN_G, 5)
        _boite(m, (0.272, 0.100, 0.560), (0.006, 0.052, 0.092), laine, MAIN_G)
        _boite(m, (0.272, 0.100, 0.512), (0.007, 0.053, 0.012), 0xF6F4EE, MAIN_G)
        _boite(m, (0.272, 0.100, 0.590), (0.007, 0.053, 0.012), 0xF6F4EE, MAIN_G)
    if p.get("grosse_caisse"):
        # La grosse caisse dans le dos, les cymbales par-dessus, l'harmonica devant la bouche.
        c = p["grosse_caisse"]
        m.tube((0, -0.170, 1.130), (0, -0.335, 1.130), 0.215, 0.215, c, "torse", 22)
        m.tube((0, -0.335, 1.130), (0, -0.341, 1.130), 0.200, 0.200, 0xF6F1E4, "torse", 22)
        m.tube((0, -0.341, 1.130), (0, -0.344, 1.130), 0.075, 0.075, 0xC8322E, "torse", 14)
        m.tube((0, -0.250, 1.340), (0, -0.250, 1.530), 0.006, 0.006, 0xC8CCD8, "torse", 5)
        for z in (1.530, 1.556):
            m.tube((0, -0.250, z), (0, -0.250, z + 0.007), 0.112, 0.112, 0xE8C860, "torse", 18)
        _boite(m, (0, 0.196, 1.498), (0.050, 0.012, 0.011), 0xC8CCD8, "tete")
        for sx in (1, -1):
            _fil(m, [(sx * 0.050, 0.196, 1.498), (sx * 0.120, 0.120, 1.470), (sx * 0.130, 0.010, 1.440)], 0.004, 0x8A8A92, "tete", 4)
            m.lame([(sx * 0.110, -0.170, 1.300), (sx * 0.125, -0.040, 1.352), (sx * 0.118, 0.085, 1.300), (sx * 0.130, 0.098, 1.180), (sx * 0.140, -0.050, 1.060)], (0.018, 0.018, 0.016), 0.007, 0x6B4F3A, "torse", zone=UNI, etapes=8)
    if p.get("bocal"):
        # Un bocal de silence : rien dedans, une étiquette dessus.
        m.tube((0.268, 0.050, 0.600), (0.268, 0.050, 0.745), 0.056, 0.056, 0xCFE6EE, MAIN_G, 14)
        m.tube((0.268, 0.050, 0.745), (0.268, 0.050, 0.768), 0.059, 0.059, p["bocal"], MAIN_G, 14)
        _boite(m, (0.268, 0.105, 0.672), (0.030, 0.003, 0.028), 0xFDFBF2, MAIN_G)
    if p.get("conserves"):
        # L'éventaire pendu au cou : six boîtes d'air, étiquettes de deux crus.
        _boite(m, (0, 0.275, 0.985), (0.205, 0.112, 0.012), 0x8A5A3A, "torse")
        for sx in (1, -1):
            _fil(m, [(sx * 0.195, 0.180, 0.990), (sx * 0.150, 0.130, 1.200), (sx * 0.105, 0.040, 1.352), (sx * 0.085, -0.080, 1.330)], 0.007, 0x6B4F3A, "torse", 5)
        for k in range(6):
            x, y = -0.132 + 0.132 * (k % 3), 0.228 + 0.090 * (k // 3)
            m.tube((x, y, 0.997), (x, y, 1.082), 0.039, 0.039, 0xC8CCD8, "torse", 12)
            m.tube((x, y, 1.016), (x, y, 1.064), 0.040, 0.040, p["conserves"] if k % 2 else 0x4FA9D8, "torse", 12)
    if p.get("pliant"):
        # Le pliant, plié, au bout du bras.
        for y in (-0.030, 0.092):
            m.tube((-0.262, y, 0.300), (-0.262, y, 0.720), 0.010, 0.010, 0xC8CCD8, MAIN_D, 6)
        m.tube((-0.262, -0.030, 0.720), (-0.262, 0.092, 0.720), 0.010, 0.010, 0xC8CCD8, MAIN_D, 6)
        _boite(m, (-0.262, 0.031, 0.540), (0.008, 0.060, 0.130), p["pliant"], MAIN_D)
    if p.get("thermos"):
        m.tube((0.266, 0.050, 0.560), (0.266, 0.050, 0.760), 0.036, 0.036, p["thermos"], MAIN_G, 12)
        m.tube((0.266, 0.050, 0.760), (0.266, 0.050, 0.810), 0.038, 0.030, 0xC8CCD8, MAIN_G, 12)
    if p.get("cageot"):
        # Un cageot de fin de marché, calé contre la hanche : trois poireaux, deux pommes.
        bois = p["cageot"]
        _boite(m, (0.300, 0.070, 0.770), (0.090, 0.150, 0.008), bois, MAIN_G, 3.0)
        for sy in (1, -1):
            _boite(m, (0.300, 0.070 + sy * 0.146, 0.815), (0.090, 0.006, 0.045), bois, MAIN_G, 3.0)
        for sx in (1, -1):
            for z in (0.795, 0.842):
                _boite(m, (0.300 + sx * 0.088, 0.070, z), (0.005, 0.150, 0.016), foncer(bois, 0.85), MAIN_G, 3.0)
        for k in range(3):
            m.tube((0.270 + 0.030 * k, -0.050, 0.812), (0.262 + 0.034 * k, 0.210, 0.900), 0.014, 0.011, 0xE8F0D8 if k != 1 else 0x8FB84A, MAIN_G, 6)
        for x, y, teinte in ((0.270, 0.000, 0xD8342E), (0.328, 0.090, 0xE8B830)):
            m.boule((x, y, 0.812), (0.030, 0.030, 0.028), teinte, MAIN_G, 8, 6)
    if p.get("sceptre"):
        # Une tringle à rideau, sa boule au bout : le sceptre.
        m.tube((-0.240, 0.040, 0.420), (-0.240, 0.090, 1.250), 0.011, 0.011, p["sceptre"], MAIN_D, 7)
        m.boule((-0.240, 0.092, 1.275), (0.034, 0.034, 0.034), p["sceptre"], MAIN_D, 10, 8)
        for z in (1.180, 1.215):
            m.tube((-0.240, 0.087, z), (-0.240, 0.088, z + 0.008), 0.020, 0.020, 0xC8CCD8, MAIN_D, 8)
    if p.get("cape"):
        # Une cape nouée au cou : un gilet fluo, un rideau, selon les moyens.
        c = p["cape"]
        m.lame([(0, -0.105, 1.368), (0, -0.168, 1.200), (0, -0.218, 0.900), (0, -0.240, 0.600)], (0.150, 0.235, 0.305), 0.010, c, "torse", vers=(0, -1, 0), zone=UNI, etapes=9, bout_carre=True)
        for sx in (1, -1):
            m.lame([(sx * 0.150, -0.090, 1.368), (sx * 0.128, 0.040, 1.372), (0, 0.120, 1.350)], (0.022, 0.020, 0.016), 0.008, c, "torse", vers=(0, 0, 1), zone=UNI, etapes=5)
        if p.get("bandes"):
            for z in (0.720, 0.900):
                m.lame([(-0.280, -0.228, z), (0, -0.238, z), (0.280, -0.228, z)], (0.026, 0.026, 0.026), 0.004, p["bandes"], "torse", vers=(0, -1, 0), zone=UNI, etapes=4, bout_carre=True)
    if p.get("foulards"):
        # Mille foulards : un au cou, un à chaque poignet, deux à la ceinture.
        teintes = p["foulards"]
        for k, (ou, os_) in enumerate((((0.245, 0.02, 0.820), MAIN_G), ((-0.245, 0.02, 0.820), MAIN_D), ((0.150, 0.060, 0.960), "bassin"), ((-0.150, 0.060, 0.960), "bassin"), ((0.060, 0.130, 1.300), "torse"))):
            c = teintes[k % len(teintes)]
            ou = Vector(ou)
            m.boule(ou, (0.040, 0.040, 0.022), c, os_, 8, 6)
            m.lame([ou, ou + Vector((0.020 if ou.x > 0 else -0.020, 0.030, -0.090)), ou + Vector((0.030 if ou.x > 0 else -0.030, 0.040, -0.190))], (0.026, 0.034, 0.0), 0.006, c, os_, vers=(0, 1, 0), zone=UNI, etapes=4)
    if p.get("tournevis"):
        # Les petits tournevis, rangés dans la poche de poitrine.
        y = _poche(p)
        _boite(m, (0.082, y - 0.004, 1.228), (0.040, 0.006, 0.030), foncer(p.get("haut", 0x2E2E38), 0.75), "torse", 3.0)
        for k, teinte in enumerate(p["tournevis"]):
            x = 0.060 + 0.022 * k
            m.tube((x, y + 0.004, 1.215), (x, y + 0.008, 1.268), 0.003, 0.003, 0xC8CCD8, "torse", 4)
            m.tube((x, y + 0.008, 1.268), (x, y + 0.012, 1.306), 0.008, 0.007, teinte, "torse", 6)
    if p.get("surligneurs"):
        y = _poche(p)
        for k, teinte in enumerate(p["surligneurs"]):
            x = -0.085 + 0.026 * k
            m.tube((x, y + 0.006, 1.215), (x, y + 0.012, 1.296), 0.010, 0.010, teinte, "torse", 6)
            m.tube((x, y + 0.012, 1.296), (x, y + 0.013, 1.306), 0.008, 0.006, foncer(teinte, 0.6), "torse", 6)
    if p.get("laisse") or p.get("ficelle"):
        pass                 # le compagnon tient l'autre bout


# --- Ceux qui suivent -------------------------------------------------------------------------------

def compagnon(m, p):
    """La bête, le légume ou les roues de quelqu'un. Tout pèse sur l'os « compagnon » ; les mesures partent de son pied."""
    ou = ou_compagnon(p)
    if ou is None:
        return
    o = Vector((ou[0], ou[1], 0.0))

    def v(x, y, z):
        return o + Vector((x, y, z))

    if p.get("chien"):
        # Patron : un bâtard couleur de paillasson, une oreille en l'air, et une ficelle pour la forme.
        poil = p["chien"]
        m.boule(v(0, -0.020, 0.340), (0.105, 0.235, 0.115), poil, BETE, 12, 8)
        m.boule(v(0, 0.260, 0.470), (0.092, 0.100, 0.090), poil, BETE, 12, 8)
        m.tube(v(0, 0.320, 0.450), v(0, 0.430, 0.430), 0.052, 0.036, foncer(poil, 0.85), BETE, 8)
        m.boule(v(0, 0.436, 0.440), (0.022, 0.018, 0.018), 0x26262C, BETE, 6, 5)
        for sx in (1, -1):
            m.boule(v(sx * 0.050, 0.330, 0.500), (0.012, 0.010, 0.014), 0x26262C, BETE, 6, 5)
            m.lame([v(sx * 0.070, 0.230, 0.540), v(sx * 0.100, 0.225, 0.590 if sx > 0 else 0.520), v(sx * 0.110, 0.220, 0.640 if sx > 0 else 0.450)], (0.036, 0.034, 0.0), 0.010, foncer(poil, 0.7), BETE, vers=(sx, 0, 0), zone=UNI, etapes=3)
            for y in (0.150, -0.180):
                m.tube(v(sx * 0.066, y, 0.300), v(sx * 0.070, y + 0.010, 0.030), 0.034, 0.026, poil, BETE, 7)
                m.boule(v(sx * 0.070, y + 0.030, 0.022), (0.032, 0.046, 0.022), foncer(poil, 0.9), BETE, 7, 5)
        _fil(m, [v(0, -0.240, 0.380), v(0, -0.320, 0.480), v(0.020, -0.340, 0.600)], 0.018, poil, BETE, 6)
        m.volume([Anneau(v(0, 0.190, 0.420), 0.086, 0.098, BETE, ax=X, ay=Z), Anneau(v(0, 0.214, 0.424), 0.084, 0.096, BETE, ax=X, ay=Z)], 0xC8322E, UNI, 12, (False, False))
        # La ficelle, molle, qui remonte vers la main gauche de Ziggy.
        _fil(m, [v(0, 0.200, 0.520), v(-0.090, 0.060, 0.500), v(-0.190, -0.090, 0.560), Vector((0.262, 0.030, 0.680))], 0.0045, 0xD2B27C, BETE, 4)
    if p.get("cochon"):
        # Rillaud : rose, propre, poli, la queue en tire-bouchon.
        rose = p["cochon"]
        m.boule(v(0, -0.020, 0.300), (0.150, 0.275, 0.150), rose, BETE, 14, 10)
        m.boule(v(0, 0.280, 0.320), (0.112, 0.115, 0.108), rose, BETE, 12, 8)
        m.tube(v(0, 0.370, 0.305), v(0, 0.432, 0.300), 0.052, 0.048, foncer(rose, 0.9), BETE, 10)
        for sx in (1, -1):
            m.boule(v(sx * 0.018, 0.434, 0.302), (0.009, 0.004, 0.012), 0x8A4A52, BETE, 6, 5)
            m.boule(v(sx * 0.052, 0.368, 0.362), (0.011, 0.008, 0.013), 0x26262C, BETE, 6, 5)
            m.lame([v(sx * 0.070, 0.260, 0.405), v(sx * 0.095, 0.310, 0.440), v(sx * 0.090, 0.365, 0.400)], (0.040, 0.036, 0.0), 0.010, foncer(rose, 0.85), BETE, vers=(sx * 0.6, 0, 1), zone=UNI, etapes=4)
            for y in (0.170, -0.200):
                m.tube(v(sx * 0.085, y, 0.220), v(sx * 0.088, y, 0.030), 0.040, 0.030, rose, BETE, 8)
                m.tube(v(sx * 0.088, y, 0.035), v(sx * 0.088, y, 0.000), 0.031, 0.031, 0x6A4A42, BETE, 8)
        _fil(m, [v(0.02 * math.sin(3.2 * t), -0.290 - 0.012 * t, 0.360 + 0.022 * math.cos(3.2 * t)) for t in range(6)], 0.008, rose, BETE, 5)
        m.volume([Anneau(v(0, 0.190, 0.310), 0.118, 0.122, BETE, ax=X, ay=Z), Anneau(v(0, 0.214, 0.312), 0.116, 0.120, BETE, ax=X, ay=Z)], 0xC8322E, UNI, 14, (False, False))
        _fil(m, [v(0, 0.200, 0.432), v(0.110, 0.060, 0.470), v(0.220, -0.110, 0.560), Vector((-0.245, 0.030, 0.690))], 0.005, 0xC8322E, BETE, 4)
    if p.get("chou"):
        # Brutus : un chou vert, pommé, tenu en laisse. Il ne mord pas.
        vert = p["chou"]
        m.boule(v(0, 0, 0.125), (0.130, 0.130, 0.120), vert, BETE, 14, 10)
        for k in range(7):
            a = math.tau * k / 7
            m.boule(v(0.105 * math.cos(a), 0.105 * math.sin(a), 0.095 + 0.012 * (k % 2)), (0.085, 0.085, 0.100), foncer(vert, 0.80 + 0.08 * (k % 3)), BETE, 8, 6,
                    garder=lambda q, a=a: (q.x - o.x) * math.cos(a) + (q.y - o.y) * math.sin(a) > 0.085)
        m.tube(v(0, 0, 0.000), v(0, 0, 0.040), 0.040, 0.050, 0xD8E8B0, BETE, 8)
        m.volume([Anneau(v(0, 0, 0.150), 0.134, 0.134, BETE, ax=X, ay=Y), Anneau(v(0, 0, 0.170), 0.128, 0.128, BETE, ax=X, ay=Y)], 0xC8322E, UNI, 14, (False, False))
        _fil(m, [v(0.120, 0, 0.165), v(0.170, -0.040, 0.330), v(0.200, -0.100, 0.540), Vector((-0.245, 0.030, 0.690))], 0.005, 0xC8322E, BETE, 4)
    if p.get("poussette"):
        # La poussette de Gabin : la nacelle, la capote, quatre roues, et un bonnet qui dépasse.
        c = p["poussette"]
        _boite(m, (o.x, o.y, 0.560), (0.170, 0.255, 0.110), c, BETE, 4.0)
        m.boule(v(0, -0.120, 0.660), (0.172, 0.150, 0.185), foncer(c, 0.8), BETE, 14, 8, garder=lambda q: q.z > 0.655)
        m.boule(v(0, 0.080, 0.690), (0.078, 0.078, 0.075), 0xFFE3D0, BETE, 10, 8)
        m.boule(v(0, 0.072, 0.722), (0.082, 0.082, 0.058), 0xF2C94C, BETE, 10, 6, garder=lambda q: q.z > 0.715)
        m.boule(v(0, 0.060, 0.790), (0.022, 0.022, 0.022), 0xF6F4EE, BETE, 6, 5)
        for sx in (1, -1):
            for y in (0.190, -0.190):
                _roue(m, v(sx * 0.190, y, 0.105), 0.105, 0.018, BETE)
                m.tube(v(sx * 0.170, y, 0.110), v(sx * 0.150, y * 0.6, 0.460), 0.010, 0.010, 0xC8CCD8, BETE, 5)
            _fil(m, [v(sx * 0.165, -0.240, 0.560), v(sx * 0.170, -0.360, 0.760), v(sx * 0.170, -0.420, 0.960)], 0.011, 0xC8CCD8, BETE, 6)
        m.tube(v(-0.170, -0.420, 0.960), v(0.170, -0.420, 0.960), 0.014, 0.014, 0x26262C, BETE, 8)
    if p.get("caddie"):
        # Le caddie écossais : deux roues, une poignée, et un moteur dont personne ne doit rien savoir.
        c = p["caddie"]
        _boite(m, (o.x, o.y, 0.440), (0.135, 0.115, 0.265), c, BETE, 5.0)
        for k in range(4):
            _boite(m, (o.x, o.y, 0.250 + 0.125 * k), (0.137, 0.117, 0.014), 0x1E3A2E, BETE, 5.0)
            _boite(m, (o.x, o.y, 0.292 + 0.125 * k), (0.1365, 0.1165, 0.004), 0xF2C94C, BETE, 5.0)
        for sy in (1, -1):
            for x in (-0.070, 0.040):
                _boite(m, (o.x + x, o.y + sy * 0.117, 0.440), (0.012, 0.002, 0.255), 0x1E3A2E, BETE, 3.0)
                _boite(m, (o.x + x + 0.034, o.y + sy * 0.1175, 0.440), (0.004, 0.002, 0.255), 0xF2C94C, BETE, 3.0)
        for sx in (1, -1):
            _boite(m, (o.x + sx * 0.137, o.y, 0.440), (0.002, 0.012, 0.255), 0x1E3A2E, BETE, 3.0)
        _boite(m, (o.x, o.y, 0.712), (0.138, 0.118, 0.016), foncer(c, 0.7), BETE, 5.0)
        for sx in (1, -1):
            _roue(m, v(sx * 0.150, -0.060, 0.085), 0.085, 0.016, BETE)
        m.tube(v(0.060, -0.118, 0.230), v(0.060, -0.190, 0.215), 0.014, 0.016, 0x8A8A92, BETE, 7)
        _fil(m, [v(0, -0.100, 0.700), v(0.030, -0.060, 0.900), v(0.100, 0.180, 0.760), Vector((-0.245, 0.020, 0.700))], 0.010, 0xC8CCD8, BETE, 6)
    if p.get("velo"):
        # Le vélo jaune de la tournée, poussé à la main : deux roues, le cadre, et la sacoche du courrier devant.
        c = p["velo"]
        for y in (0.520, -0.480):
            for a in range(12):
                a0, a1 = math.tau * a / 12, math.tau * (a + 1) / 12
                m.tube(v(0, y + 0.300 * math.cos(a0), 0.310 + 0.300 * math.sin(a0)), v(0, y + 0.300 * math.cos(a1), 0.310 + 0.300 * math.sin(a1)), 0.017, 0.017, 0x2A2A30, BETE, 6)
            for a in range(4):
                a0 = math.pi * a / 4
                m.tube(v(0, y - 0.290 * math.cos(a0), 0.310 - 0.290 * math.sin(a0)), v(0, y + 0.290 * math.cos(a0), 0.310 + 0.290 * math.sin(a0)), 0.004, 0.004, 0xC8CCD8, BETE, 4)
        selle, pedalier, direction = v(0, -0.200, 0.800), v(0, -0.040, 0.300), v(0, 0.360, 0.800)
        for a, b in ((v(0, -0.480, 0.310), selle), (selle, pedalier), (pedalier, v(0, -0.480, 0.310)), (selle + Vector((0, 0.03, -0.06)), direction), (pedalier, direction + Vector((0, -0.02, -0.10))), (direction, v(0, 0.520, 0.310))):
            m.tube(a, b, 0.017, 0.017, c, BETE, 7)
        m.tube(direction, direction + Vector((0, -0.030, 0.150)), 0.014, 0.014, 0xC8CCD8, BETE, 6)
        m.tube(direction + Vector((-0.230, -0.050, 0.160)), direction + Vector((0.230, -0.050, 0.160)), 0.012, 0.012, 0x26262C, BETE, 6)
        m.boule(selle + Vector((0, -0.020, 0.050)), (0.062, 0.120, 0.030), 0x3A2A22, BETE, 10, 6)
        if not (p.get("remorque") or p.get("sacoches_velo")):
            _boite(m, (o.x, o.y + 0.560, 0.760), (0.150, 0.110, 0.120), c, BETE, 4.0)
            _boite(m, (o.x, o.y + 0.672, 0.760), (0.110, 0.003, 0.040), 0x2F4C8C, BETE, 3.0)
            _boite(m, (o.x, o.y + 0.560, 0.884), (0.154, 0.114, 0.010), foncer(c, 0.8), BETE, 4.0)
    if p.get("remorque"):
        # La remorque du ferrailleur : une caisse sur deux roues et la récolte du jour. Tirée à la main, ou attelée derrière le vélo.
        c = p["remorque"]
        attelee = bool(p.get("velo"))
        if attelee:
            o = o + Vector((0.0, -1.270, 0.0))
        _boite(m, (o.x, o.y, 0.300), (0.300, 0.400, 0.014), c, BETE, 3.0)
        for sy in (1, -1):
            _boite(m, (o.x, o.y + sy * 0.395, 0.400), (0.300, 0.012, 0.110), c, BETE, 3.0)
        for sx in (1, -1):
            _boite(m, (o.x + sx * 0.295, o.y, 0.400), (0.012, 0.400, 0.110), c, BETE, 3.0)
            _roue(m, v(sx * 0.345, -0.040, 0.215), 0.215, 0.022, BETE)
            if not attelee:
                _fil(m, [v(sx * 0.120, 0.400, 0.330), v(sx * 0.190, 0.640, 0.560), v(sx * 0.235, 0.820, 0.690)], 0.012, 0x8A8A92, BETE, 6)
        if attelee:
            _fil(m, [v(0, 0.400, 0.300), v(0.050, 0.600, 0.300), v(0.050, 0.790, 0.310)], 0.014, 0x8A8A92, BETE, 6)
        # Ce qu'il a trouvé : un tuyau, une jante, un pot d'échappement, un radiateur.
        m.tube(v(-0.200, -0.300, 0.440), v(0.150, 0.300, 0.560), 0.028, 0.028, 0x9A5A3A, BETE, 8)
        m.tube(v(0.120, -0.200, 0.360), v(0.120, -0.200, 0.440), 0.170, 0.170, 0x8A8A92, BETE, 14)
        m.tube(v(-0.050, 0.050, 0.420), v(-0.240, 0.320, 0.470), 0.045, 0.060, 0x6A6A72, BETE, 8)
        for k in range(5):
            _boite(m, (o.x + 0.060 + 0.036 * k, o.y + 0.180, 0.470), (0.012, 0.130, 0.130), 0xD8D4CC, BETE, 3.0)
