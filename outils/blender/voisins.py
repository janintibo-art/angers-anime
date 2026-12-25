"""L'attirail des voisins (gens.py, à partir de la v51) : ce que portent, tiennent et promènent les soixante suivants.

Même contrat que foule.py : coiffe(m, p), attirail(m, p, devant, bandouliere) et compagnon(m, p) complètent ceux
d'attirail.py, qui les appelle. Les places des compagnons sont dans foule.COMPAGNONS ; ce qui se tient à la main est
dans TENUS_D et TENUS_G, pour que la main se referme dessus (attirail.tient).
Le personnage regarde vers +Y : pour qui le regarde, les x positifs (les os notés G) sont à gauche. Ce qui pèse sur
la tête est dessiné à taille normale : la tête grossit ensuite, et l'emporte.
"""
import math

import bpy  # noqa: F401  (à charger avant mathutils)
from mathutils import Vector

from corps import UNI, X, Y, Z, Anneau, foncer
from foule import BETE, MAIN_D, MAIN_G, _boite, _fil, ou_compagnon

## Ce qui se tient à la main droite, à la main gauche.
TENUS_D = ("clochette", "balai", "battoir", "pinceau", "sourcier", "houlette", "rame", "plumeau", "ciseaux", "boite_gateau", "rozell",
           "pelle_kebab", "broche", "marteau", "metre", "laisse_vide")
TENUS_G = ("rouleau", "boule_fort", "palette", "batee", "affiche", "metier", "violon", "roue", "journal_troue", "cornet", "tomates")
ACIER, BOIS, NOIR, BLANC = 0xC8CCD8, 0x8A5A3A, 0x26262C, 0xF6F4EE


def _calotte(m, points, couleur, segs=18, bouts=(False, True), relief=None, bombe=0.0):
    """Un chapeau tourné autour du crâne : (rayon, hauteur[, recul]) de bas en haut."""
    m.volume([Anneau((0, -0.006 + (q[2] if len(q) > 2 else 0.0), q[1]), q[0], q[0] * 1.03, "tete", ax=X, ay=Y) for q in points],
             couleur, UNI, segs, bouts, relief=relief, bombe=bombe)


def _boyau(m, points, rayons, couleurs, os_, pas=3, segs=10):
    """Un tuyau mou le long d'un chemin, en tronçons de couleurs alternées : un bonnet rayé, une manche à air."""
    pts, rs = [], []
    for i in range(len(points) - 1):
        for k in range(pas):
            t = k / pas
            pts.append(Vector(points[i]).lerp(Vector(points[i + 1]), t))
            rs.append(rayons[i] + (rayons[i + 1] - rayons[i]) * t)
    pts.append(Vector(points[-1]))
    rs.append(rayons[-1])
    reperes = []
    for i in range(len(pts)):
        axe = (pts[min(len(pts) - 1, i + 1)] - pts[max(0, i - 1)]).normalized()
        cote = Y.cross(axe)
        ax = (cote if cote.length > 0.2 else X.copy()).normalized()
        reperes.append((ax, axe.cross(ax).normalized()))
    for i in range(len(pts) - 1):
        m.volume([Anneau(pts[j], rs[j], rs[j], os_, ax=reperes[j][0], ay=reperes[j][1]) for j in (i, i + 1)],
                 couleurs[i % len(couleurs)], UNI, segs, (i == 0, i == len(pts) - 2))


def _tour(p, devant, z):
    """Demi-largeur et demi-profondeur du vêtement à cette hauteur : on sonde devant(), qui s'annule sur le côté."""
    a, b = 0.04, 0.40
    for _ in range(18):
        c = (a + b) * 0.5
        if devant(p, c, z) > 0.0:
            a = c
        else:
            b = c
    return a, devant(p, 0.0, z)


def _dos(p, devant, marge=0.030):
    """Où passe le dos du vêtement (il est aussi profond derrière que devant)."""
    return -(devant(p, 0.0, 1.200) + marge)


def _bretelles(m, p, devant, dos, cuir, haut=1.300, bas=1.050):
    """Deux bretelles, du haut d'une charge portée dans le dos jusqu'à sa base, par-dessus les épaules."""
    for sx in (1, -1):
        m.lame([(sx * 0.108, dos - 0.010, haut), (sx * 0.124, -0.035, 1.356), (sx * 0.116, devant(p, 0.116, 1.300) + 0.008, 1.300),
                (sx * 0.128, devant(p, 0.128, 1.180) + 0.008, 1.180), (sx * 0.142, -0.040, bas)], (0.017, 0.017, 0.015), 0.007, cuir, "torse", zone=UNI, etapes=9)


# --- Sur la tête -------------------------------------------------------------------------

def coiffe(m, p):
    if p.get("tricorne"):
        # Le tricorne du crieur : la calotte, trois bords relevés, un galon d'or, et la cocarde sur le bord gauche.
        feutre = p["tricorne"]

        def trois(a, i, t):
            return 1.0 + 0.25 * math.cos(3.0 * a)

        _calotte(m, [(0.181, 1.640), (0.184, 1.700), (0.166, 1.750), (0.100, 1.776)], feutre, bombe=0.004)
        _calotte(m, [(0.175, 1.648), (0.225, 1.652), (0.240, 1.700), (0.250, 1.750), (0.236, 1.750), (0.224, 1.700), (0.200, 1.668)],
                 feutre, 24, (False, False), relief=trois)
        _calotte(m, [(0.253, 1.741), (0.256, 1.757), (0.236, 1.757)], 0xE8C860, 24, (False, False), relief=trois)
        ou, vers = Vector((0.166, 0.090, 1.706)), Vector((0.866, 0.5, 0.0))
        for k, (r, teinte) in enumerate(((0.030, 0x2F4C8C), (0.020, BLANC), (0.010, 0xC8322E))):
            m.tube(ou + vers * 0.003 * k, ou + vers * (0.004 + 0.003 * k), r, r, teinte, "tete", 12)
    if p.get("coiffe_haute"):
        # La coiffe de Soizic : un haut tuyau de dentelle, deux rubans, et tout de travers, comme le veut le vent d'ouest.
        blanc = p["coiffe_haute"]
        pied, bout = Vector((0.018, -0.030, 1.745)), Vector((0.088, -0.048, 2.040))
        axe = (bout - pied).normalized()
        m.boule(pied + Vector((-0.010, 0, -0.012)), (0.105, 0.105, 0.040), blanc, "tete", 14, 6)
        m.tube(pied, bout, 0.070, 0.058, blanc, "tete", 16)
        for t in (0.18, 0.42, 0.66, 0.90):
            c = pied.lerp(bout, t)
            m.tube(c - axe * 0.006, c + axe * 0.006, 0.0725 - 0.012 * t, 0.0725 - 0.012 * t, foncer(blanc, 0.86), "tete", 16)
        for sx in (1, -1):
            m.lame([(sx * 0.150, -0.050, 1.690), (sx * 0.178, -0.075, 1.560), (sx * 0.170, -0.060, 1.420)], (0.030, 0.028, 0.024), 0.004, blanc, "tete",
                   vers=(sx, -0.3, 0), zone=UNI, etapes=5, bout_carre=True)
    if p.get("peigne"):
        # Le peigne planté dans le chignon : elle le cherche partout.
        c = Vector((0.030, -0.100, 1.800))
        m.lame([c, c + Vector((0.040, -0.008, 0.062)), c + Vector((0.075, -0.014, 0.118))], (0.052, 0.052, 0.050), 0.007, p["peigne"], "tete",
               vers=(0, -1, 0), zone=UNI, etapes=4, bout_carre=True)
    if p.get("bonnet_nuit"):
        # Le bonnet de nuit : rayé, trop long, le pompon sur l'épaule.
        c, c2 = p["bonnet_nuit"], p.get("accent2", BLANC)
        _calotte(m, [(0.181, 1.630), (0.188, 1.642), (0.188, 1.668), (0.182, 1.676)], c2)
        _calotte(m, [(0.179, 1.672), (0.176, 1.712), (0.150, 1.752), (0.110, 1.776)], c, bouts=(False, False))
        chemin = [(0.000, -0.012, 1.770), (0.050, -0.016, 1.800), (0.115, -0.022, 1.812), (0.185, -0.028, 1.784), (0.240, -0.032, 1.716),
                  (0.268, -0.035, 1.630), (0.274, -0.036, 1.560)]
        _boyau(m, chemin, (0.112, 0.098, 0.082, 0.064, 0.048, 0.034, 0.022), (c, c2), "tete")
        m.boule((0.276, -0.036, 1.526), (0.040, 0.040, 0.040), c2, "tete", 10, 8)
    if p.get("casque_chantier"):
        # Le casque de chantier : la coque, sa nervure, le rebord et la petite visière.
        c = p["casque_chantier"]
        _calotte(m, [(0.192, 1.640), (0.196, 1.652), (0.190, 1.708), (0.160, 1.756), (0.092, 1.786)], c, bombe=0.006)
        _calotte(m, [(0.196, 1.640), (0.212, 1.636), (0.212, 1.644), (0.196, 1.650)], c, bouts=(False, False))
        m.lame([(0, 0.170, 1.646), (0, 0.232, 1.636), (0, 0.272, 1.624)], (0.120, 0.105, 0.060), 0.008, c, "tete", vers=(0, 0, 1), zone=UNI, etapes=5,
               bout_carre=True)
        m.volume([Anneau((0, y, z), 0.020, 0.012, "tete", ax=X, ay=Z) for y, z in ((-0.150, 1.730), (-0.080, 1.776), (-0.006, 1.792), (0.070, 1.776), (0.140, 1.732))],
                 foncer(c, 0.9), UNI, 8, (True, True))
    if p.get("marmite"):
        # Le heaume de Gauvain : un faitout retourné, la queue vers l'arrière, et une visière de tôle, relevée.
        acier = p["marmite"]
        _calotte(m, [(0.190, 1.640), (0.196, 1.646), (0.196, 1.800), (0.186, 1.812), (0.060, 1.816)], acier)
        _calotte(m, [(0.197, 1.640), (0.203, 1.640), (0.203, 1.656), (0.197, 1.656)], foncer(acier, 0.8), bouts=(False, False))
        m.tube((0, -0.190, 1.730), (0, -0.400, 1.742), 0.017, 0.015, NOIR, "tete", 8)
        m.lame([(0, 0.196, 1.700), (0, 0.262, 1.776), (0, 0.300, 1.870)], (0.115, 0.115, 0.105), 0.006, foncer(acier, 0.92), "tete", vers=(0, 1, 0.4),
               zone=UNI, etapes=4, bout_carre=True)
        for sx in (1, -1):
            m.boule((sx * 0.120, 0.160, 1.700), (0.014, 0.014, 0.014), foncer(acier, 0.7), "tete", 8, 6)
    if p.get("camera_front"):
        # La caméra sur le front : elle filme tout ce qu'il ne pêche pas.
        _calotte(m, [(0.184, 1.652), (0.187, 1.664), (0.184, 1.676)], NOIR, bouts=(False, False))
        _boite(m, (0, 0.196, 1.664), (0.032, 0.020, 0.024), p["camera_front"], "tete", 5.0)
        m.tube((0, 0.214, 1.664), (0, 0.232, 1.664), 0.017, 0.015, NOIR, "tete", 10)
        m.tube((0, 0.232, 1.664), (0, 0.234, 1.664), 0.011, 0.011, 0x4FA9D8, "tete", 8)
        m.boule((0.022, 0.216, 1.680), (0.005, 0.004, 0.005), 0xD8342E, "tete", 6, 4)
    if p.get("crayon_oreille"):
        # Le crayon sur l'oreille : taillé au couteau, jamais perdu.
        m.tube((-0.172, -0.050, 1.566), (-0.166, 0.090, 1.590), 0.007, 0.007, p["crayon_oreille"], "tete", 6)
        m.tube((-0.166, 0.090, 1.590), (-0.165, 0.108, 1.593), 0.007, 0.001, 0x2A2A30, "tete", 6)


# --- Ce que l'on porte, ce que l'on tient --------------------------------------------------------------

def attirail(m, p, devant, bandouliere):
    if p.get("bandes_fluo"):
        # Deux bandes grises qui renvoient la lumière : le gilet du chantier, celui de la sortie d'école.
        for z in (1.060, 1.215):
            (ax, ay), (bx, by) = _tour(p, devant, z - 0.016), _tour(p, devant, z + 0.016)
            y = 0.010 * p.get("ventre", 0.0) if z < 1.2 else 0.0
            m.volume([Anneau((0, y, z - 0.016), ax + 0.006, ay + 0.006, "torse", 2.25, ax=X, ay=Y),
                      Anneau((0, y, z + 0.016), bx + 0.006, by + 0.006, "torse", 2.25, ax=X, ay=Y)], p["bandes_fluo"], UNI, 20)
    if p.get("clochette"):
        # La cloche du crieur, tenue par le manche : on l'entend de la Doutre au château, avec trois jours de retard.
        laiton = p["clochette"]
        m.tube((-0.240, 0.045, 0.740), (-0.240, 0.050, 0.640), 0.012, 0.012, 0x6B4F3A, MAIN_D, 8)
        m.tube((-0.240, 0.050, 0.640), (-0.240, 0.052, 0.612), 0.022, 0.030, laiton, MAIN_D, 12)
        m.tube((-0.240, 0.052, 0.612), (-0.240, 0.056, 0.520), 0.030, 0.076, laiton, MAIN_D, 14)
        m.tube((-0.240, 0.056, 0.520), (-0.240, 0.056, 0.512), 0.080, 0.080, foncer(laiton, 0.85), MAIN_D, 14)
        m.boule((-0.240, 0.056, 0.498), (0.018, 0.018, 0.018), 0x4A3A2A, MAIN_D, 8, 6)
    if p.get("rouleau"):
        # Un rouleau : les nouvelles du jour pour le crieur, le plan du réseau pour le chef de chantier.
        m.tube((0.264, 0.050, 0.540), (0.264, 0.060, 0.900), 0.030, 0.030, p["rouleau"], MAIN_G, 12)
        for z, y in ((0.530, 0.0497), (0.910, 0.0603)):
            m.boule((0.264, y, z), (0.018, 0.018, 0.016), 0x6B4F3A, MAIN_G, 8, 6)
        m.tube((0.264, 0.0575, 0.810), (0.264, 0.0583, 0.838), 0.032, 0.032, 0xC8322E, MAIN_G, 12)
    if p.get("oreiller"):
        # L'oreiller, sous le bras : il ne sort jamais sans.
        _boite(m, (0.312, 0.020, 0.900), (0.052, 0.150, 0.200), p["oreiller"], MAIN_G, 2.6)
    if p.get("plastron"):
        # L'armure faite maison : un couvercle de lessiveuse sur le cœur, deux moules à gâteau aux épaules.
        acier = p["plastron"]
        y = devant(p, 0.0, 1.190)
        m.tube((0, y - 0.004, 1.190), (0, y + 0.010, 1.190), 0.138, 0.130, acier, "torse", 20)
        m.tube((0, y + 0.010, 1.190), (0, y + 0.016, 1.190), 0.090, 0.086, foncer(acier, 0.9), "torse", 18)
        m.boule((0, y + 0.024, 1.190), (0.020, 0.014, 0.020), NOIR, "torse", 8, 6)
        for sx in (1, -1):
            m.boule((sx * 0.205, 0.0, 1.306), (0.084, 0.082, 0.060), acier, "torse", 12, 8, garder=lambda q: q.z > 1.296)
            m.tube((sx * 0.205, 0.0, 1.294), (sx * 0.205, 0.0, 1.300), 0.090, 0.090, foncer(acier, 0.85), "torse", 14)
    if p.get("epee_bois"):
        # L'épée de bois, au côté : deux lattes et une ficelle. Elle a déjà vaincu un rosier.
        bois = p["epee_bois"]
        garde, bout = Vector((0.182, 0.030, 0.960)), Vector((0.240, -0.210, 0.400))
        d = (bout - garde).normalized()
        g = Vector((0.0, d.z, -d.y)).normalized()
        m.tube(garde - d * 0.130, garde, 0.013, 0.013, foncer(bois, 0.7), "bassin", 7)
        m.tube(garde, bout, 0.022, 0.010, bois, "bassin", 6, aplati=0.35)
        m.tube(garde - g * 0.075, garde + g * 0.075, 0.011, 0.011, foncer(bois, 0.85), "bassin", 6)
    if p.get("balai"):
        # Le balai, tenu droit comme une hallebarde : de la paille de sorgho, deux tours de ficelle rouge.
        paille = p["balai"]
        m.tube((-0.240, 0.050, 0.330), (-0.240, 0.070, 1.520), 0.012, 0.011, BOIS, MAIN_D, 8)
        m.tube((-0.240, 0.050, 0.335), (-0.240, 0.046, 0.045), 0.030, 0.105, paille, MAIN_D, 12, aplati=0.55)
        for z in (0.300, 0.262):
            r = 0.038 + (0.335 - z) * 0.26
            m.tube((-0.240, 0.0495, z), (-0.240, 0.0493, z - 0.014), r, r + 0.004, 0xC8322E, MAIN_D, 12, aplati=0.58)
    if p.get("hotte"):
        # La hotte d'osier, vide pour l'instant : trois rouleaux de plans et un mètre pliant en dépassent.
        osier = p["hotte"]
        dos = _dos(p, devant, 0.040)
        m.volume([Anneau((0, dos - 0.085, 0.960), 0.085, 0.070, "torse", 3.0, ax=X, ay=Y), Anneau((0, dos - 0.100, 1.100), 0.120, 0.090, "torse", 3.0, ax=X, ay=Y),
                  Anneau((0, dos - 0.118, 1.300), 0.158, 0.110, "torse", 3.0, ax=X, ay=Y), Anneau((0, dos - 0.128, 1.430), 0.176, 0.120, "torse", 3.0, ax=X, ay=Y)],
                 osier, UNI, 20, (True, False), relief=lambda a, i, t: 1.0 + 0.012 * math.cos(a * 18))
        m.volume([Anneau((0, dos - 0.128, 1.428), 0.182, 0.126, "torse", 3.0, ax=X, ay=Y), Anneau((0, dos - 0.129, 1.446), 0.182, 0.126, "torse", 3.0, ax=X, ay=Y),
                  Anneau((0, dos - 0.129, 1.446), 0.160, 0.104, "torse", 3.0, ax=X, ay=Y), Anneau((0, dos - 0.127, 1.400), 0.150, 0.096, "torse", 3.0, ax=X, ay=Y)],
                 foncer(osier, 0.75), UNI, 20, (False, True))
        _bretelles(m, p, devant, dos, 0x6B4F3A)
        for k, (x, teinte) in enumerate(((-0.090, 0xF6F1E4), (-0.020, 0xE6D8B4), (0.060, 0xF6F1E4))):
            m.tube((x, dos - 0.120, 1.300), (x * 1.25, dos - 0.150 - 0.02 * k, 1.560 + 0.04 * (k % 2)), 0.024, 0.024, teinte, "torse", 10)
        _fil(m, [(0.110, dos - 0.110, 1.380), (0.150, dos - 0.130, 1.560), (0.105, dos - 0.140, 1.640), (0.150, dos - 0.150, 1.720)], 0.008, 0xF2C94C, "torse", 4)
    if p.get("metre"):
        # Le mètre pliant, déplié de trois brins : tout se mesure, et d'abord les cheminées.
        _fil(m, [(-0.240, 0.045, 0.620), (-0.240, 0.060, 0.830), (-0.240, 0.200, 0.700), (-0.240, 0.215, 0.910)], 0.0075, p["metre"], MAIN_D, 4)
    if p.get("echelle"):
        # L'échelle de couvreur, sanglée dans le dos : elle dépasse d'une bonne tête. En bas, c'est elle qui le rassure.
        bois = p["echelle"]
        dos = _dos(p, devant, 0.045)

        def barreau(t):
            return dos - 0.005 - 0.210 * t, 0.520 + 1.660 * t

        for sx in (1, -1):
            m.tube((sx * 0.170, *barreau(0.0)), (sx * 0.170, *barreau(1.0)), 0.017, 0.017, bois, "torse", 7)
        for k in range(7):
            y, z = barreau((k + 0.5) / 7)
            m.tube((-0.170, y, z), (0.170, y, z), 0.012, 0.012, foncer(bois, 0.85), "torse", 6)
        bandouliere(m, p, 0x6B4F3A, 0.014, -0.125, 0.135)
    if p.get("boule_fort"):
        # La boule de fort : aplatie, cerclée de fer, et qui ne roule jamais droit. C'est le principe.
        c = Vector((0.270, 0.055, 0.640))
        m.boule(c, (0.044, 0.068, 0.068), p["boule_fort"], MAIN_G, 14, 10)
        m.tube(c - X * 0.014, c + X * 0.014, 0.0695, 0.0695, 0xA8ACB8, MAIN_G, 18)
    if p.get("cannes_dos"):
        # Quatorze cannes dans un fourreau, en éventail au-dessus de sa tête. On en voit sept : les autres sont dessous.
        dos = _dos(p, devant)
        m.tube((0.060, dos - 0.060, 0.900), (-0.050, dos - 0.110, 1.420), 0.062, 0.070, p["cannes_dos"], "torse", 12)
        for k in range(7):
            x = -0.050 + 0.030 * (k - 3)
            teinte = (NOIR, 0xC8322E, 0x2F6F8F, NOIR, 0xF2C94C, 0x3F8A4A, NOIR)[k]
            m.tube((x, dos - 0.110, 1.400), (x + 0.085 * (k - 3), dos - 0.250 - 0.02 * (k % 2), 2.150 + 0.06 * (k % 3)), 0.009, 0.003, teinte, "torse", 5)
        bandouliere(m, p, foncer(p["cannes_dos"], 0.7), 0.014, -0.125, 0.135)
    if p.get("battoir"):
        # Le battoir : une planche de hêtre, un manche, soixante ans de linge.
        bois = p["battoir"]
        m.tube((-0.240, 0.045, 0.740), (-0.240, 0.052, 0.600), 0.013, 0.015, bois, MAIN_D, 8)
        _boite(m, (-0.240, 0.058, 0.470), (0.012, 0.062, 0.135), bois, MAIN_D, 4.0)
    if p.get("linge"):
        # Le linge du jour, tordu et plié, calé contre la hanche.
        m.boule((0.305, 0.050, 0.830), (0.075, 0.130, 0.085), p["linge"], MAIN_G, 12, 8)
        m.boule((0.300, 0.110, 0.890), (0.060, 0.085, 0.060), 0xBFD8EE, MAIN_G, 10, 6)
        m.boule((0.300, -0.030, 0.885), (0.055, 0.080, 0.055), 0xF2B8C8, MAIN_G, 10, 6)
    if p.get("palette"):
        # La palette : six verts, et un jaune qu'il n'ose pas toucher.
        c = Vector((0.276, 0.095, 0.690))
        m.tube(c, c + X * 0.008, 0.118, 0.118, p["palette"], MAIN_G, 18, aplati=0.78)
        for k, teinte in enumerate((0x2F6A3A, 0x5A8A3A, 0x8FB84A, 0x3F7A5A, 0xC8D86A, 0xF2C94C)):
            a = math.radians(40 + 44 * k)
            m.boule(c + Vector((0.010, 0.062 * math.cos(a), 0.084 * math.sin(a))), (0.006, 0.016, 0.016), teinte, MAIN_G, 8, 5)
        m.tube(c + Vector((0.0082, -0.030, -0.060)), c + Vector((0.0094, -0.030, -0.060)), 0.016, 0.016, 0x3A2A22, MAIN_G, 8)
    if p.get("pinceau"):
        m.tube((-0.240, 0.030, 0.640), (-0.240, 0.150, 0.800), 0.006, 0.005, BOIS, MAIN_D, 6)
        m.tube((-0.240, 0.150, 0.800), (-0.240, 0.165, 0.820), 0.006, 0.007, ACIER, MAIN_D, 6)
        m.tube((-0.240, 0.165, 0.820), (-0.240, 0.186, 0.848), 0.008, 0.002, p["pinceau"], MAIN_D, 6)
    if p.get("nain"):
        # Le douzième évadé, dans le sac à dos : on ne voit que le bonnet, la barbe et un œil, par-dessus l'épaule.
        dos = _dos(p, devant)
        _boite(m, (0, dos - 0.085, 1.150), (0.150, 0.085, 0.170), p["nain"], "torse", 3.5)
        _boite(m, (0, dos - 0.176, 1.090), (0.090, 0.012, 0.070), foncer(p["nain"], 0.8), "torse", 3.5)
        _bretelles(m, p, devant, dos, foncer(p["nain"], 0.65))
        tete = Vector((0.165, dos - 0.100, 1.398))
        m.boule(tete, (0.058, 0.058, 0.056), 0xF2C4A4, "torse", 12, 8)
        m.boule(tete + Vector((0, 0.030, -0.040)), (0.050, 0.040, 0.050), BLANC, "torse", 10, 7)
        m.boule(tete + Vector((0, 0.058, -0.004)), (0.013, 0.012, 0.012), 0xE8909A, "torse", 6, 5)
        for sx in (1, -1):
            m.boule(tete + Vector((sx * 0.022, 0.050, 0.012)), (0.007, 0.005, 0.008), NOIR, "torse", 6, 5)
        m.tube(tete + Vector((0, -0.004, 0.030)), tete + Vector((0.030, -0.150, 0.250)), 0.060, 0.004, 0xC8322E, "torse", 12)
    if p.get("sourcier"):
        # La baguette de coudrier : une fourche, qui ne tremble que chez lui.
        bois = p["sourcier"]
        noeud = Vector((-0.215, 0.300, 0.600))
        m.tube((-0.240, 0.040, 0.690), noeud, 0.008, 0.009, bois, MAIN_D, 6)
        m.tube((-0.150, 0.070, 0.720), noeud, 0.008, 0.009, bois, MAIN_D, 6)
        m.tube(noeud, noeud + Vector((0.010, 0.240, -0.070)), 0.010, 0.006, bois, MAIN_D, 6)
    if p.get("batee"):
        # La batée : un chapeau chinois en tôle, dix-neuf ans de sable, trois dixièmes de gramme.
        tole = p["batee"]
        m.tube((0.276, 0.050, 0.720), (0.312, 0.050, 0.720), 0.165, 0.030, tole, MAIN_G, 20)
        m.tube((0.2745, 0.050, 0.720), (0.276, 0.050, 0.720), 0.168, 0.168, foncer(tole, 0.8), MAIN_G, 20)
    if p.get("fiole"):
        # La fiole, au cou : trois dixièmes de gramme. Le reste arrive.
        y = devant(p, 0.0, 1.235) + 0.012
        m.tube((0, y, 1.205), (0, y, 1.262), 0.012, 0.012, 0xCFE6EE, "torse", 8)
        m.tube((0, y, 1.262), (0, y, 1.274), 0.009, 0.009, BOIS, "torse", 8)
        m.boule((0, y, 1.212), (0.0105, 0.0105, 0.007), p["fiole"], "torse", 8, 5)
        for sx in (1, -1):
            _fil(m, [(0, y, 1.272), (sx * 0.045, devant(p, 0.045, 1.330) + 0.006, 1.330), (sx * 0.066, 0.030, 1.376)], 0.003, 0x6B4F3A, "torse", 4)
    if p.get("houlette"):
        # La houlette : un bâton de berger et sa crosse. Elle ne sert à rien : la brebis connaît le chemin.
        bois = p["houlette"]
        m.tube((-0.240, 0.050, 0.020), (-0.252, 0.070, 1.640), 0.013, 0.012, bois, MAIN_D, 8)
        _fil(m, [(-0.252, 0.070, 1.640), (-0.254, 0.082, 1.730), (-0.256, 0.140, 1.772), (-0.258, 0.192, 1.732), (-0.258, 0.186, 1.672)], 0.012, bois, MAIN_D, 6)
    if p.get("affiche"):
        # L'affiche : « Perdu », le portrait de Biscotte, et un numéro que personne n'appelle.
        poil = p["affiche"]
        _boite(m, (0.270, 0.062, 0.690), (0.006, 0.092, 0.128), 0xFDFBF2, MAIN_G, 5.0)
        _boite(m, (0.2775, 0.062, 0.782), (0.002, 0.074, 0.020), 0xC8322E, MAIN_G, 5.0)
        m.tube((0.2765, 0.062, 0.690), (0.2785, 0.062, 0.690), 0.046, 0.046, poil, MAIN_G, 12)
        for sy in (1, -1):
            m.tube((0.2765, 0.062 + sy * 0.038, 0.726), (0.2787, 0.062 + sy * 0.038, 0.726), 0.019, 0.019, foncer(poil, 0.75), MAIN_G, 8)
            m.boule((0.279, 0.062 + sy * 0.016, 0.700), (0.002, 0.006, 0.007), NOIR, MAIN_G, 6, 4)
        m.boule((0.279, 0.062, 0.678), (0.002, 0.009, 0.007), NOIR, MAIN_G, 6, 4)
        for k in range(2):
            _boite(m, (0.2775, 0.062, 0.612 - 0.022 * k), (0.002, 0.066, 0.005), 0x6A6A72, MAIN_G, 5.0)
    if p.get("laisse_vide"):
        # La laisse, sans personne au bout : il la tient par habitude.
        cuir = p["laisse_vide"]
        _fil(m, [(-0.240, 0.045, 0.705), (-0.236, 0.075, 0.560), (-0.232, 0.090, 0.380)], 0.0055, cuir, MAIN_D, 5)
        collier = Vector((-0.232, 0.092, 0.318))
        _fil(m, [collier + Vector((0.060 * math.cos(a), 0, 0.060 * math.sin(a))) for a in [math.tau * k / 10 for k in range(11)]], 0.008, cuir, MAIN_D, 5)
        m.boule(collier + Vector((0, 0.004, -0.066)), (0.013, 0.006, 0.013), 0xE8C860, MAIN_D, 8, 5)
    if p.get("ballon"):
        # Un des onze ballons. Les dix autres sont partis, chacun de son côté.
        c = Vector((0.325, 0.040, 0.860))
        m.boule(c, (0.108, 0.108, 0.108), p["ballon"], MAIN_G, 16, 12)
        phi = (1.0 + 5.0 ** 0.5) / 2.0
        for a, b in ((1, phi), (1, -phi), (-1, phi), (-1, -phi)):
            for d in (Vector((0, a, b)), Vector((a, b, 0)), Vector((b, 0, a))):
                m.boule(c + d.normalized() * 0.088, (0.028, 0.028, 0.028), NOIR, MAIN_G, 8, 6)
    if p.get("sifflet_cou"):
        # Le sifflet au bout de son cordon.
        y = devant(p, 0.0, 1.200) + 0.012
        for sx in (1, -1):
            _fil(m, [(0.0, y, 1.212), (sx * 0.048, devant(p, 0.048, 1.310) + 0.007, 1.310), (sx * 0.066, 0.030, 1.376)], 0.0032, 0xC8322E, "torse", 4)
        _boite(m, (0.008, y + 0.004, 1.196), (0.019, 0.009, 0.011), p["sifflet_cou"], "torse", 4.0)
        m.tube((-0.012, y - 0.006, 1.192), (-0.012, y + 0.014, 1.192), 0.013, 0.013, p["sifflet_cou"], "torse", 10)
    if p.get("metier"):
        # Le métier à tisser de voyage : un cadre, des fils, vingt centimètres de ville. Demain, il n'en restera rien.
        bois, x = p["metier"], 0.292
        for y in (-0.110, 0.170):
            _boite(m, (x, y, 0.800), (0.010, 0.012, 0.225), bois, MAIN_G, 4.0)
        for z in (0.587, 1.013):
            _boite(m, (x, 0.030, z), (0.011, 0.152, 0.013), bois, MAIN_G, 4.0)
        for k in range(8):
            y = -0.085 + 0.033 * k
            m.tube((x, y, 0.600), (x, y, 1.000), 0.0022, 0.0022, 0xF2EEE2, MAIN_G, 4)
        for z, h, teinte in ((0.640, 0.036, 0x3E6A94), (0.700, 0.024, 0xB8433A), (0.740, 0.016, 0xE8C860), (0.772, 0.016, 0x3F7A5A)):
            _boite(m, (x, 0.030, z), (0.005, 0.124, h), teinte, MAIN_G, 5.0)
    if p.get("rame"):
        # La rame. Il n'y en a qu'une : l'autre est au fond de la Maine depuis deux mille neuf.
        bas, haut = Vector((-0.226, 0.050, 0.040)), Vector((-0.340, 0.090, 2.140))
        col = bas.lerp(haut, 0.72)
        m.tube(bas, col, 0.015, 0.014, 0xC89A62, MAIN_D, 8)
        m.tube(col, haut, 0.050, 0.078, p["rame"], MAIN_D, 10, aplati=0.16)
        m.tube(haut, haut + (haut - bas).normalized() * 0.045, 0.078, 0.050, 0xC8322E, MAIN_D, 10, aplati=0.16)
        m.tube(bas, bas - Vector((0, 0, 0.028)), 0.019, 0.019, NOIR, MAIN_D, 8)
    if p.get("carton_dessin"):
        # Le carton à dessin : onze carnets dedans, et pas un qu'il montre.
        c = p["carton_dessin"]
        _boite(m, (0.296, 0.030, 0.820), (0.014, 0.265, 0.195), c, MAIN_G, 3.0)
        for sy in (1, -1):
            for sz in (1, -1):
                _boite(m, (0.296, 0.030 + sy * 0.232, 0.820 + sz * 0.164), (0.016, 0.036, 0.034), foncer(c, 0.6), MAIN_G, 3.0)
            _fil(m, [(0.311, 0.030 + sy * 0.120, 1.012), (0.320, 0.030 + sy * 0.135, 1.060), (0.316, 0.030 + sy * 0.160, 1.030)], 0.004, 0xF2EEE2, MAIN_G, 4)
    if p.get("ruban"):
        # Le mètre ruban autour du cou : elle a pris vos mesures pendant que vous disiez bonjour.
        for sx, bas in ((1, 1.000), (-1, 1.070)):
            pts = [(sx * 0.074, devant(p, 0.074, z) + 0.011, z) for z in (1.345, 1.280, 1.180, bas)]
            m.lame(pts, (0.012, 0.012, 0.012), 0.004, p["ruban"], "torse", vers=(0, 1, 0.1), zone=UNI, etapes=8, bout_carre=True)
    if p.get("pelote"):
        # La pelote à épingles, au poignet : trente épingles, comptées chaque soir.
        c = Vector((0.290, 0.022, 0.840))
        m.boule(c, (0.024, 0.030, 0.030), p["pelote"], MAIN_G, 10, 8)
        for k in range(5):
            a = math.tau * k / 5
            d = Vector((0.9, 0.44 * math.cos(a), 0.44 * math.sin(a)))
            m.tube(c + d * 0.018, c + d * 0.048, 0.0016, 0.0016, ACIER, MAIN_G, 4)
            m.boule(c + d * 0.050, (0.0045, 0.0045, 0.0045), (0xF2C94C, BLANC, 0x4FA9D8)[k % 3], MAIN_G, 6, 4)
    if p.get("violon"):
        # Le violon de sept ans, tenu par le manche. Il n'est pas à vendre. Pas encore. Pas à vous.
        vernis, x, y = p["violon"], 0.272, 0.058
        m.boule((x, y, 0.400), (0.024, 0.082, 0.092), vernis, MAIN_G, 14, 10)
        m.boule((x, y, 0.530), (0.023, 0.064, 0.070), vernis, MAIN_G, 14, 10)
        m.boule((x, y, 0.468), (0.021, 0.052, 0.050), vernis, MAIN_G, 12, 8)
        m.tube((x + 0.012, y, 0.560), (x + 0.012, y, 0.740), 0.011, 0.009, 0x2A1E1A, MAIN_G, 7)
        m.boule((x + 0.012, y, 0.756), (0.012, 0.016, 0.020), vernis, MAIN_G, 8, 6)
        for sy in (1, -1):
            m.tube((x + 0.012, y + sy * 0.008, 0.736), (x + 0.012, y + sy * 0.034, 0.742), 0.004, 0.004, 0x2A1E1A, MAIN_G, 5)
        _boite(m, (x + 0.026, y, 0.360), (0.004, 0.014, 0.040), 0x2A1E1A, MAIN_G, 4.0)
        _boite(m, (x + 0.030, y, 0.455), (0.006, 0.022, 0.003), 0xE8D8B0, MAIN_G, 4.0)
        for k in (-1, 1):
            m.tube((x + 0.031, y + k * 0.007, 0.400), (x + 0.024, y + k * 0.004, 0.735), 0.0013, 0.0013, ACIER, MAIN_G, 4)
    if p.get("roue"):
        # Une roue de vingt-huit pouces, tenue par la jante : elle déraille, comme tout.
        c = Vector((0.280, 0.055, 0.400))
        for a in range(14):
            a0, a1 = math.tau * a / 14, math.tau * (a + 1) / 14
            m.tube(c + Vector((0, 0.300 * math.cos(a0), 0.300 * math.sin(a0))), c + Vector((0, 0.300 * math.cos(a1), 0.300 * math.sin(a1))), 0.016, 0.016, 0x2A2A30, MAIN_G, 6)
        for a in range(5):
            d = Vector((0, 0.290 * math.cos(math.pi * a / 5), 0.290 * math.sin(math.pi * a / 5)))
            m.tube(c - d, c + d, 0.0035, 0.0035, ACIER, MAIN_G, 4)
        m.tube(c - X * 0.020, c + X * 0.020, 0.022, 0.022, ACIER, MAIN_G, 8)
    if p.get("journal_troue"):
        # Le journal aux deux trous : tout le monde les voit, personne ne le lui dit.
        _boite(m, (0.272, 0.062, 0.720), (0.005, 0.135, 0.165), 0xF4F0E4, MAIN_G, 5.0)
        _boite(m, (0.2785, 0.062, 0.848), (0.002, 0.118, 0.022), p["journal_troue"], MAIN_G, 5.0)
        for sy in (1, -1):
            m.tube((0.2765, 0.062 + sy * 0.046, 0.770), (0.2792, 0.062 + sy * 0.046, 0.770), 0.021, 0.021, NOIR, MAIN_G, 10)
        for k in range(5):
            _boite(m, (0.2785, 0.062, 0.712 - 0.030 * k), (0.002, 0.112, 0.005), 0x6A6A72, MAIN_G, 5.0)
    if p.get("cornet"):
        # Le cornet de marrons : du papier journal, et six marrons qui fument encore.
        m.tube((0.266, 0.052, 0.600), (0.266, 0.058, 0.790), 0.006, 0.052, 0xE8E0CC, MAIN_G, 10)
        for k in range(5):
            a = math.tau * k / 5
            m.boule((0.266 + 0.026 * math.cos(a), 0.058 + 0.026 * math.sin(a), 0.794), (0.021, 0.021, 0.018), p["cornet"], MAIN_G, 8, 6)
        m.boule((0.266, 0.058, 0.808), (0.022, 0.022, 0.019), 0x8A5232, MAIN_G, 8, 6)
    if p.get("plumeau"):
        # Le plumeau : pour les épaules des statues, qui prennent la poussière sans se plaindre.
        m.tube((-0.240, 0.040, 0.610), (-0.240, 0.085, 0.930), 0.009, 0.008, 0x3A2A22, MAIN_D, 7)
        for k in range(9):
            a = math.tau * k / 9
            m.lame([(-0.240, 0.085, 0.930), (-0.240 + 0.050 * math.cos(a), 0.092 + 0.050 * math.sin(a), 1.020),
                    (-0.240 + 0.036 * math.cos(a), 0.100 + 0.036 * math.sin(a), 1.110)], (0.012, 0.030, 0.0), 0.008,
                   p["plumeau"] if k % 2 else foncer(p["plumeau"], 0.82), MAIN_D, vers=(math.cos(a), math.sin(a), 0.3), zone=UNI, etapes=5)
    if p.get("croix"):
        # La croix verte, brodée sur la poche.
        y = devant(p, 0.085, 1.250) + 0.004
        _boite(m, (0.085, y, 1.250), (0.008, 0.003, 0.024), p["croix"], "torse", 5.0)
        _boite(m, (0.085, y, 1.250), (0.024, 0.003, 0.008), p["croix"], "torse", 5.0)
    if p.get("ciseaux"):
        # Les ciseaux, qui claquent dans le vide entre deux phrases.
        acier = p["ciseaux"]
        for s in (1, -1):
            m.tube((-0.240, 0.045, 0.690), (-0.240, 0.050 + s * 0.022, 0.520), 0.006, 0.002, acier, MAIN_D, 5, aplati=0.4)
            m.tube((-0.244, 0.045 + s * 0.018, 0.722), (-0.236, 0.045 + s * 0.018, 0.722), 0.017, 0.017, NOIR, MAIN_D, 10)
    if p.get("boite_gateau"):
        # La boîte à gâteaux, tenue par la ficelle : à plat, toujours à plat.
        c = p["boite_gateau"]
        _boite(m, (-0.252, 0.060, 0.500), (0.085, 0.085, 0.045), c, MAIN_D, 5.0)
        _boite(m, (-0.252, 0.060, 0.500), (0.087, 0.010, 0.047), BLANC, MAIN_D, 5.0)
        _boite(m, (-0.252, 0.060, 0.500), (0.010, 0.087, 0.047), BLANC, MAIN_D, 5.0)
        _fil(m, [(-0.252, 0.060, 0.547), (-0.246, 0.052, 0.640), (-0.240, 0.045, 0.705)], 0.003, BLANC, MAIN_D, 4)
        for s in (1, -1):
            m.boule((-0.252 + s * 0.018, 0.060, 0.556), (0.016, 0.006, 0.010), BLANC, MAIN_D, 8, 5)
    if p.get("rozell"):
        # Le rozell : le petit râteau de bois qui étale la pâte. Il ne quitte pas sa main, même pour dire au revoir.
        bois = p["rozell"]
        m.tube((-0.240, 0.045, 0.740), (-0.240, 0.060, 0.470), 0.0075, 0.0075, bois, MAIN_D, 6)
        m.tube((-0.240, -0.030, 0.468), (-0.240, 0.150, 0.468), 0.009, 0.009, bois, MAIN_D, 6)
    if p.get("pelle_kebab"):
        # La pelle qui recueille la viande : il la tient comme un sceptre.
        m.tube((-0.240, 0.045, 0.740), (-0.240, 0.055, 0.600), 0.013, 0.012, NOIR, MAIN_D, 8)
        m.tube((-0.240, 0.055, 0.600), (-0.240, 0.060, 0.560), 0.006, 0.006, ACIER, MAIN_D, 6)
        m.lame([(-0.240, 0.060, 0.562), (-0.240, 0.066, 0.480), (-0.240, 0.090, 0.400)], (0.048, 0.060, 0.058), 0.004, p["pelle_kebab"], MAIN_D,
               vers=(0, 1, 0.2), zone=UNI, etapes=5, bout_carre=True)
    if p.get("chaine_montre"):
        # La chaîne de montre, d'une poche à l'autre du gilet, et la montre qui en sort : elle a son opinion, elle aussi.
        chaine = p["chaine_montre"]
        _fil(m, [(x, devant(p, abs(x), z) + 0.010, z) for x, z in ((-0.085, 1.110), (-0.040, 1.072), (0.020, 1.084), (0.062, 1.128))], 0.004, chaine, "torse", 5)
        y = devant(p, 0.062, 1.128) + 0.008
        m.tube((0.062, y, 1.128), (0.062, y + 0.007, 1.128), 0.019, 0.019, chaine, "torse", 12)
        m.tube((0.062, y + 0.007, 1.128), (0.062, y + 0.008, 1.128), 0.014, 0.014, 0xFDFBF2, "torse", 10)
    if p.get("tomates"):
        # Une cagette de tomates : la récolte de ce matin, à distribuer de force avant midi.
        bois = 0xD8C49A
        _boite(m, (0.300, 0.070, 0.770), (0.090, 0.150, 0.008), bois, MAIN_G, 3.0)
        for sy in (1, -1):
            _boite(m, (0.300, 0.070 + sy * 0.146, 0.805), (0.090, 0.006, 0.035), bois, MAIN_G, 3.0)
        for sx in (1, -1):
            _boite(m, (0.300 + sx * 0.088, 0.070, 0.805), (0.005, 0.150, 0.035), foncer(bois, 0.85), MAIN_G, 3.0)
        for k in range(8):
            x, y, z = 0.262 + 0.076 * (k % 2), -0.045 + 0.076 * (k // 2), 0.822 + 0.010 * (k % 3)
            m.boule((x, y, z), (0.040, 0.040, 0.034), p["tomates"] if k != 5 else 0xE8A030, MAIN_G, 10, 7)
            m.boule((x, y, z + 0.032), (0.012, 0.012, 0.005), 0x3F7A3A, MAIN_G, 6, 4)
    if p.get("trousseau"):
        # Le trousseau : six cents boîtes aux lettres, une clé pour chacune, ou presque.
        c = Vector((0.172, 0.020, 0.950))
        _fil(m, [c + Vector((0, 0.026 * math.cos(a), 0.026 * math.sin(a))) for a in [math.tau * k / 8 for k in range(9)]], 0.003, ACIER, "bassin", 4)
        for k in range(5):
            m.tube(c + Vector((0.002, -0.012 + 0.006 * k, -0.024)), c + Vector((0.006, -0.036 + 0.018 * k, -0.105 - 0.008 * (k % 2))), 0.006, 0.004,
                   p["trousseau"], "bassin", 5, aplati=0.4)
    if p.get("broche"):
        # La grande fourchette à rôtir : elle désigne le poulet, le client, et le coupable.
        m.tube((-0.240, 0.040, 0.600), (-0.240, 0.052, 0.770), 0.013, 0.012, 0x6B4F3A, MAIN_D, 8)
        m.tube((-0.240, 0.052, 0.770), (-0.240, 0.085, 1.200), 0.006, 0.006, p["broche"], MAIN_D, 6)
        for s in (1, -1):
            _fil(m, [(-0.240, 0.085, 1.200), (-0.240 + s * 0.022, 0.088, 1.235), (-0.240 + s * 0.022, 0.096, 1.340)], 0.0045, p["broche"], MAIN_D, 4)
    if p.get("marteau"):
        # Le marteau de couvreur : une tête pour clouer, une pointe pour percer l'ardoise.
        m.tube((-0.240, 0.040, 0.740), (-0.240, 0.055, 0.500), 0.012, 0.013, BOIS, MAIN_D, 7)
        m.tube((-0.240, 0.010, 0.490), (-0.240, 0.090, 0.490), 0.020, 0.020, p["marteau"], MAIN_D, 8)
        m.tube((-0.240, 0.090, 0.490), (-0.240, 0.150, 0.478), 0.012, 0.002, p["marteau"], MAIN_D, 6)
    if p.get("tatouages"):
        # Les bras dessinés : trois bracelets d'encre et des points rouges, de l'épaule au poignet.
        encre = p["tatouages"]
        for sx, haut_, bas_ in ((1, "bras_G", MAIN_G), (-1, "bras_D", MAIN_D)):
            for (x, y, z, r), os_ in (((0.2335, 0.0, 1.085, 0.0395), haut_), ((0.241, 0.011, 0.900, 0.0350), bas_), ((0.243, 0.016, 0.850, 0.0345), bas_)):
                m.volume([Anneau((sx * x, y, z - 0.007), r, r * 0.95, os_, ax=X, ay=Y), Anneau((sx * x, y, z + 0.007), r, r * 0.95, os_, ax=X, ay=Y)], encre, UNI, 10)
            for k in range(3):
                m.boule((sx * (0.2415 + 0.0335), 0.012 + 0.010 * (k - 1), 0.875 - 0.004 * abs(k - 1)), (0.003, 0.006, 0.006), 0xC8322E, bas_, 6, 4)


# --- Ceux qui suivent -------------------------------------------------------------------------------

def compagnon(m, p):
    """La brebis, le petit chien, les sacoches du vélo : tout pèse sur l'os « compagnon », les mesures partent de son pied."""
    ou = ou_compagnon(p)
    if ou is None:
        return
    o = Vector((ou[0], ou[1], 0.0))

    def v(x, y, z):
        return o + Vector((x, y, z))

    if p.get("brebis"):
        # Débroussailleuse : agent municipal, laine d'origine, gilet réglementaire. Elle a un avis sur le gazon.
        laine, noir = p["brebis"], 0x2E2A30
        m.boule(v(0, -0.030, 0.440), (0.180, 0.300, 0.185), laine, BETE, 14, 10)
        for y in (-0.215, 0.185):
            for k in range(6):
                b = math.tau * (k + 0.5 * (y > 0)) / 6
                m.boule(v(0.128 * math.cos(b), y, 0.445 + 0.135 * math.sin(b)), (0.082, 0.095, 0.082), laine, BETE, 8, 6)
        m.boule(v(0, -0.335, 0.480), (0.055, 0.055, 0.055), laine, BETE, 8, 6)
        m.boule(v(0, 0.345, 0.565), (0.070, 0.105, 0.078), noir, BETE, 12, 8)
        m.boule(v(0, 0.285, 0.648), (0.075, 0.070, 0.055), laine, BETE, 10, 6)
        for sx in (1, -1):
            m.lame([v(sx * 0.060, 0.300, 0.595), v(sx * 0.120, 0.295, 0.585), v(sx * 0.165, 0.290, 0.548)], (0.028, 0.030, 0.0), 0.010, noir, BETE,
                   vers=(0, 0, 1), zone=UNI, etapes=4)
            m.boule(v(sx * 0.050, 0.410, 0.590), (0.015, 0.012, 0.017), BLANC, BETE, 8, 6)
            m.boule(v(sx * 0.054, 0.420, 0.590), (0.008, 0.007, 0.010), 0x1A1A1E, BETE, 6, 5)
            for y in (0.170, -0.210):
                m.tube(v(sx * 0.095, y, 0.310), v(sx * 0.098, y, 0.030), 0.030, 0.024, noir, BETE, 7)
                m.tube(v(sx * 0.098, y, 0.032), v(sx * 0.098, y, 0.000), 0.027, 0.027, 0x1A1A1E, BETE, 7)
        m.volume([Anneau(v(0, -0.085, 0.442), 0.196, 0.201, BETE, ax=X, ay=Z), Anneau(v(0, 0.065, 0.444), 0.196, 0.201, BETE, ax=X, ay=Z)], 0xD8E84A, UNI, 18)
        m.volume([Anneau(v(0, -0.028, 0.443), 0.199, 0.204, BETE, ax=X, ay=Z), Anneau(v(0, 0.008, 0.443), 0.199, 0.204, BETE, ax=X, ay=Z)], ACIER, UNI, 18)
        m.volume([Anneau(v(0, 0.262, 0.520), 0.074, 0.088, BETE, ax=X, ay=Z), Anneau(v(0, 0.280, 0.524), 0.072, 0.086, BETE, ax=X, ay=Z)], 0xC8322E, UNI, 12)
        m.tube(v(0, 0.288, 0.432), v(0, 0.288, 0.400), 0.014, 0.022, 0xE8C860, BETE, 8)
    if p.get("biscotte"):
        # Biscotte : il suit son maître à deux pas, depuis trois semaines, et trouve la promenade longue.
        poil, creme = p["biscotte"], 0xF6F1E4
        m.boule(v(0, -0.010, 0.235), (0.085, 0.180, 0.090), poil, BETE, 12, 8)
        m.boule(v(0, 0.110, 0.215), (0.070, 0.075, 0.070), creme, BETE, 10, 6)
        m.boule(v(0, 0.200, 0.345), (0.078, 0.082, 0.074), poil, BETE, 12, 8)
        m.tube(v(0, 0.255, 0.325), v(0, 0.335, 0.315), 0.042, 0.030, creme, BETE, 8)
        m.boule(v(0, 0.340, 0.322), (0.018, 0.015, 0.015), NOIR, BETE, 6, 5)
        for sx in (1, -1):
            m.boule(v(sx * 0.040, 0.262, 0.368), (0.011, 0.009, 0.013), NOIR, BETE, 6, 5)
            m.lame([v(sx * 0.060, 0.180, 0.400), v(sx * 0.105, 0.185, 0.370), v(sx * 0.115, 0.190, 0.300)], (0.030, 0.032, 0.0), 0.010, foncer(poil, 0.7), BETE,
                   vers=(sx, 0, 0.3), zone=UNI, etapes=4)
            for y in (0.110, -0.130):
                m.tube(v(sx * 0.055, y, 0.200), v(sx * 0.058, y + 0.008, 0.025), 0.028, 0.022, poil, BETE, 7)
                m.boule(v(sx * 0.058, y + 0.026, 0.018), (0.026, 0.038, 0.018), creme, BETE, 7, 5)
        _fil(m, [v(0, -0.180, 0.270), v(0, -0.240, 0.360), v(0.015, -0.235, 0.440)], 0.016, poil, BETE, 6)
        m.volume([Anneau(v(0, 0.130, 0.300), 0.066, 0.074, BETE, ax=X, ay=Z), Anneau(v(0, 0.150, 0.305), 0.064, 0.072, BETE, ax=X, ay=Z)], 0x3E6A94, UNI, 12)
        m.boule(v(0, 0.168, 0.232), (0.014, 0.006, 0.014), 0xE8C860, BETE, 8, 5)
    if p.get("sacoches_velo") and p.get("velo"):
        # Les sacoches d'Anneke : deux à l'arrière, la tente par-dessus, et un fanion pour que Joop la voie de loin.
        c = p["sacoches_velo"]
        _boite(m, (o.x, o.y - 0.470, 0.655), (0.060, 0.190, 0.008), 0x8A8A92, BETE, 3.0)
        for sx in (1, -1):
            _boite(m, (o.x + sx * 0.108, o.y - 0.470, 0.500), (0.058, 0.165, 0.150), c, BETE, 4.0)
            _boite(m, (o.x + sx * 0.110, o.y - 0.470, 0.622), (0.062, 0.170, 0.030), foncer(c, 0.8), BETE, 4.0)
            m.tube(v(sx * 0.166, -0.470, 0.500), v(sx * 0.170, -0.470, 0.500), 0.030, 0.030, ACIER, BETE, 10)
        m.tube(v(-0.150, -0.470, 0.735), v(0.150, -0.470, 0.735), 0.072, 0.072, 0x3F7A5A, BETE, 12)
        for x in (-0.080, 0.080):
            m.tube(v(x - 0.008, -0.470, 0.735), v(x + 0.008, -0.470, 0.735), 0.074, 0.074, NOIR, BETE, 12)
        m.tube(v(0.020, -0.670, 0.660), v(0.020, -0.720, 1.300), 0.005, 0.004, ACIER, BETE, 5)
        m.lame([v(0.020, -0.716, 1.270), v(0.020, -0.800, 1.262), v(0.020, -0.900, 1.250)], (0.045, 0.032, 0.0), 0.004, c, BETE, vers=(1, 0, 0), zone=UNI, etapes=4)
