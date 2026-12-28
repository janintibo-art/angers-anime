"""Le Syndicat des Pigeons Affamés (quête 8, v60) : son bureau, son tribunal, sa foule, et tout ce qui encombre le pont de Verdun.

Utilisation :  python3 outils/blender/syndicat.py modeles [nom…]

Les oiseaux qui parlent ont les morceaux de Pixel (pnj.py), repeints, engraissés ou affamés, et chacun son métier sur le dos ;
scripts/pigeon.gd les fait bouger. La foule et le décor sont d'une seule pièce. Tout est inventé.
"""
import math
import os
import sys

import bpy
import bmesh
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pnj  # noqa: E402
from corps import Modele, foncer, lin  # noqa: E402
from decor import exporter as exporter_decor  # noqa: E402
from maison_adam import _objet, arc, b  # noqa: E402
from mobilier import S, T, fil, g  # noqa: E402

O = "racine"
ROUGE, OR, ENCRE, BLANC, CARTON, BOIS, FER = 0xD8402E, 0xE0B040, 0x1E1A26, 0xF8F4EA, 0xC99A62, 0x9A6A3C, 0x4A4E5C
COULEURS = ("GRIS", "CLAIR", "ARDOISE", "NUIT", "VERT", "VIOLET", "PATTE", "ORANGE")


def rot(ax=0.0, ay=0.0, az=0.0):
    return Matrix.Rotation(az, 4, "Z") @ Matrix.Rotation(ay, 4, "Y") @ Matrix.Rotation(ax, 4, "X")


def oiseau(robe, gros=1.0, paupiere=None, tete=None):
    """Les morceaux de Pixel dans une autre robe. `robe` : les couleurs de COULEURS, dans l'ordre. `gros` : le tour de ventre."""
    gardees = {k: getattr(pnj, k) for k in COULEURS}
    for k, v in zip(COULEURS, robe):
        setattr(pnj, k, v)
    try:
        morceaux = {"corps": pnj.corps(badge=False), "tete": (tete or pnj.tete)(bandeau=False), "bec": pnj.bec(), "paupiere": pnj.paupiere(paupiere or foncer(robe[0], 0.82)),
                    "sourcil": pnj.sourcil(), "aile_G": pnj.aile(1), "aile_D": pnj.aile(-1), "queue": pnj.queue()}
    finally:
        for k, v in gardees.items():
            setattr(pnj, k, v)
    if gros != 1.0:
        for nom in ("corps", "aile_G", "aile_D"):
            for v in morceaux[nom].bm.verts:
                k = max(0.0, min(1.0, (v.co.z - 0.07) / 0.08)) * max(0.0, min(1.0, (0.345 - v.co.z) / 0.07))
                f = 1.0 + (gros - 1.0) * k
                v.co.x *= f
                v.co.y = 0.01 + (v.co.y - 0.01) * (1.0 + (f - 1.0) * 0.7)
    return morceaux


def echarpe(m, couleur, r=0.100, z=0.318, gros=0.020, pan=True, raye=None):
    """Un foulard autour du cou, noué devant ; `raye` : une couleur sur deux."""
    points = []
    for k in range(25):
        a = math.tau * k / 24.0
        devant = max(0.0, math.cos(a))
        points.append(Vector((math.sin(a) * r, 0.112 + math.cos(a) * r * 1.02 + 0.010 * devant, z - 0.045 * devant)))
    for k, (p, q) in enumerate(zip(points, points[1:])):
        m.tube(p, q, gros, gros, raye if raye and k % 4 < 2 else couleur, O, 8)
    if pan:
        n = Vector((0, 0.225, z - 0.050))
        b(m, n, (0.024, 0.020, 0.020), foncer(couleur, 0.85), 10, 6)
        for sx, l in ((-1, 0.085), (1, 0.068)):
            pnj.plume(m, n, n + Vector((sx * 0.040, 0.012, -l)), 0.020, 0.008, couleur)


def anneau(m, centre, r1, r2, axe1, axe2, gros, couleur, n=20):
    for k in range(n):
        a0, a1 = math.tau * k / n, math.tau * (k + 1) / n
        m.tube(Vector(centre) + axe1 * (r1 * math.cos(a0)) + axe2 * (r2 * math.sin(a0)), Vector(centre) + axe1 * (r1 * math.cos(a1)) + axe2 * (r2 * math.sin(a1)), gros, gros, couleur, O, 6)


def sur(az, el, saut=1.0):
    p, n = pnj.sur_la_tete(az, el, saut)
    return p, n, pnj.face_a(n)


def lunettes(m, couleur, taille=1.0, bas=0.0, pont=True, verre=None):
    """Deux verres ronds devant les deux yeux."""
    c = []
    for sx in (1, -1):
        p, n, r = sur(44 * sx, 6 - bas, 1.05)
        x, z = r.to_3x3() @ Vector((1, 0, 0)), r.to_3x3() @ Vector((0, 0, 1))
        p = p + n * 0.012
        if verre:
            b(m, p - n * 0.002, (0.052 * taille, 0.004, 0.052 * taille), verre, 16, 6, r)
        anneau(m, p, 0.054 * taille, 0.054 * taille, x, z, 0.0062, couleur)
        c.append((p, x, z))
    if pont:
        a, z = c[0][0] + (Vector((-1, 0, 0)) * 0.040 * taille), c[1][0] + (Vector((1, 0, 0)) * 0.040 * taille)
        arc(m, [a, Vector((0, max(a.y, z.y) + 0.030, a.z + 0.020)), z], 0.0060, couleur, 6, 8)


PROFIL = [(0.305, 0.112, 0.090, 0.090), (0.262, 0.092, 0.122, 0.116), (0.215, 0.050, 0.146, 0.142), (0.165, 0.030, 0.152, 0.152), (0.115, 0.022, 0.150, 0.152), (0.062, 0.020, 0.160, 0.164)]


def tour_de_taille(z):
    """À cette hauteur : le milieu du corps, sa demi-largeur et sa demi-profondeur, juste au-dessus des plumes."""
    for p, q in zip(PROFIL, PROFIL[1:]):
        if z >= q[0]:
            t = max(0.0, min(1.0, (p[0] - z) / (p[0] - q[0])))
            return [p[k] + (q[k] - p[k]) * t for k in (1, 2, 3)]
    return list(PROFIL[-1][1:])


# --- Le bureau du syndicat ------------------------------------------------------------------------------------------

def jabot():
    """Le président Jabot : le torse d'un ténor, l'écharpe rouge, un béret trop petit et le porte-voix en travers."""
    M = oiseau((0x8F8A9C, 0xE2DCE0, 0x5C5668, 0x322E42, 0x2F8A78, 0xA0508E, 0xD8683E, 0xF2A233), 1.34)
    m, t = M["corps"], M["tete"]
    echarpe(m, ROUGE, 0.106, 0.325, 0.023)
    # Le ruban de président, en travers du jabot, et sa cocarde en capsule.
    points = []
    for k in range(13):
        u = k / 12.0
        a, h = math.radians(-78 + 150 * u), 0.292 - 0.135 * u
        c, l, p = tour_de_taille(h)
        points.append(Vector((math.sin(a) * l * 1.30, c + math.cos(a) * p * 1.37, h)))
    for p, q in zip(points, points[1:]):
        m.tube(p, q, 0.017, 0.017, OR, O, 7)
    c = Vector((0.0, 0.250, 0.226))
    for r, d, teinte in ((0.036, 0.004, ROUGE), (0.026, 0.009, BLANC), (0.014, 0.014, ROUGE)):
        m.tube(c, c + Vector((0, d + 0.006, 0)), r, r * 0.94, teinte, O, 14)
    # Le béret.
    p = pnj.CENTRE_TETE + Vector((-0.012, -0.014, 0.088))
    b(t, p, (0.088, 0.086, 0.028), 0x9C2C3C, 18, 8, rot(0.10, -0.16, 0))
    b(t, p + Vector((0, 0, 0.026)), (0.010, 0.010, 0.016), 0x9C2C3C, 8, 5)
    # Deux gros sourcils de tribun, de l'autre côté aussi.
    q, n, r = sur(-44, 6)
    for k in range(3):
        u = r.to_3x3()
        pnj.plume(t, q + u @ Vector((-0.036, 0.012, 0.056 + 0.006 * k)), q + u @ Vector((0.040, 0.012, 0.052 + 0.007 * k)), 0.0100, 0.0100, 0x322E42)
    # Le porte-voix, sous l'aile droite.
    a, z = Vector((-0.235, 0.030, 0.185)), Vector((-0.215, 0.215, 0.245))
    m.tube(a, z, 0.020, 0.072, 0xE8E4DC, O, 16)
    m.tube(z, z + (z - a).normalized() * 0.012, 0.074, 0.076, ROUGE, O, 16)
    m.tube(z + (z - a).normalized() * 0.010, z + (z - a).normalized() * 0.014, 0.060, 0.060, 0x6A3038, O, 16)
    m.tube(a, a - (z - a).normalized() * 0.022, 0.022, 0.030, ROUGE, O, 12)
    return M


def ventre_creux():
    """Ventre-Creux : une casserole pour chapeau, une cuillère, et la place de trois dîners entre les côtes."""
    M = oiseau((0xB89878, 0xE8D6BE, 0x7E6048, 0x4A3628, 0x6A8A5A, 0xA0705A, 0xD87848, 0xE89A3A), 0.74)
    m, t = M["corps"], M["tete"]
    # On lui voit les côtes.
    for k in range(3):
        for sx in (1, -1):
            arc(m, [(sx * 0.020, 0.140, 0.232 - 0.026 * k), (sx * 0.062, 0.122, 0.228 - 0.027 * k), (sx * 0.086, 0.072, 0.226 - 0.028 * k)], 0.0055, 0xA88866, 5, 6)
    # La casserole.
    p = pnj.CENTRE_TETE + Vector((0, -0.006, 0.068))
    t.tube(p, p + Vector((0, -0.008, 0.070)), 0.092, 0.082, 0xAEB6C6, O, 20)
    t.tube(p + Vector((0, 0, -0.004)), p + Vector((0, 0, 0.006)), 0.099, 0.099, 0x8E96A8, O, 20)
    t.tube(p + Vector((-0.080, -0.020, 0.030)), p + Vector((-0.230, -0.050, 0.050)), 0.012, 0.015, 0x3A3440, O, 8)
    # La cuillère, passée dans la ficelle qui lui sert de ceinture.
    for k in range(20):
        a0, a1 = math.tau * k / 20, math.tau * (k + 1) / 20
        m.tube((math.sin(a0) * 0.098, 0.030 + math.cos(a0) * 0.112, 0.170), (math.sin(a1) * 0.098, 0.030 + math.cos(a1) * 0.112, 0.170), 0.007, 0.007, 0xE8DCB8, O, 6)
    m.tube((0.060, 0.142, 0.118), (0.084, 0.150, 0.232), 0.0065, 0.0055, BOIS, O, 7)
    b(m, (0.088, 0.152, 0.258), (0.021, 0.010, 0.031), BOIS, 12, 7, rot(0, 0.2, 0))
    return M


def plumeau():
    """Dame Plumeau : le fichu à pois, le tablier, et un balai de plumes qu'elle a perdues elle-même."""
    M = oiseau((0xF0EAE2, 0xFFFDF8, 0xC0A890, 0x8A6A50, 0xD8C0A8, 0xE8A898, 0xE87A5A, 0xF0A030), 1.10, 0xE0C8C0)
    m, t = M["corps"], M["tete"]
    # Le tablier bleu, posé sur le jabot.
    for k in range(7):
        z = 0.262 - 0.026 * k
        c, l, p = tour_de_taille(z)
        large = 0.36 + 0.055 * k
        pas = [Vector((math.sin(a) * l * 1.10, c + math.cos(a) * p * 1.10, z)) for a in (-large * 1.6, -large * 0.8, 0.0, large * 0.8, large * 1.6)]
        for q, r in zip(pas, pas[1:]):
            m.tube(q, r, 0.0145, 0.0145, 0x4E86C8 if k % 3 else 0x7EB0E0, O, 7)
    b(m, (0.030, 0.206, 0.166), (0.026, 0.012, 0.021), BLANC, 10, 6)
    # Le fichu rouge à pois blancs, noué sur la nuque.
    c = pnj.CENTRE_TETE
    b(t, c + Vector((0, -0.020, 0.030)), (0.101, 0.094, 0.078), 0xD0443C, 22, 12, rot(0.42))
    for az, el in ((-150, 52), (-100, 62), (-40, 74), (30, 76), (90, 62), (150, 50), (180, 30), (-120, 34), (120, 34), (0, 60)):
        a, e = math.radians(az), math.radians(el)
        n = Vector((math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)))
        q = Vector((n.x * 0.101, n.y * 0.094, n.z * 0.078))
        q.rotate(Matrix.Rotation(0.42, 3, "X"))
        b(t, c + Vector((0, -0.020, 0.030)) + q, 0.0115, BLANC, 8, 5)
    for sx in (1, -1):
        pnj.plume(t, (0.0, 0.020, 0.420), (sx * 0.055, -0.036, 0.386), 0.020, 0.009, 0xD0443C)
    # Le balai.
    a, z = Vector((0.205, 0.090, 0.020)), Vector((0.158, 0.010, 0.560))
    m.tube(a.lerp(z, 0.18), z, 0.0095, 0.0085, BOIS, O, 8)
    for k in range(9):
        q = math.tau * k / 9
        pnj.plume(m, a.lerp(z, 0.24), a + Vector((0.052 * math.cos(q), 0.052 * math.sin(q), 0.0)), 0.016, 0.008, (0xE8DCC8, 0xC9B090, 0xFFFFFF)[k % 3])
    m.tube(a.lerp(z, 0.19), a.lerp(z, 0.25), 0.020, 0.016, ROUGE, O, 10)
    return M


def goutte_d_or():
    """Le père Goutte-d'Or : les lunettes au bout du bec, le cache-nez tricoté, la canne, et une médaille qui vient de loin."""
    M = oiseau((0xC9CCD2, 0xF2F2EE, 0x9298A4, 0x626878, 0x7FA698, 0xA898BC, 0xC88A72, 0xE0B070), 1.02, 0xB2B6C0)
    m, t = M["corps"], M["tete"]
    echarpe(m, 0x3E6A8E, 0.102, 0.322, 0.026, True, 0xE8C050)
    # Des sourcils blancs comme des haies.
    for sx in (1, -1):
        q, n, r = sur(44 * sx, 6)
        u = r.to_3x3()
        for k in range(4):
            pnj.plume(t, q + u @ Vector((-0.030 + 0.020 * k, 0.012, 0.055)), q + u @ Vector((-0.044 + 0.030 * k, 0.026, 0.082 - 0.004 * k)), 0.0095, 0.0085, BLANC)
    # Les lunettes en demi-lune, posées sur le bec.
    for sx in (1, -1):
        c = Vector((sx * 0.032, 0.248, 0.424))
        anneau(t, c, 0.024, 0.017, Vector((1, -0.35 * sx, 0)).normalized(), Vector((0, 0.2, 1)).normalized(), 0.0036, OR, 16)
    t.tube((-0.010, 0.254, 0.428), (0.010, 0.254, 0.428), 0.0034, 0.0034, OR, O, 5)
    # La médaille.
    for sx, c in ((-1, 0x3A58B0), (0, BLANC), (1, 0xC8382C)):
        m.tube((-0.060 + 0.009 * sx, 0.164, 0.262), (-0.060 + 0.009 * sx, 0.180, 0.222), 0.0052, 0.0052, c, O, 5)
    m.tube((-0.060, 0.176, 0.206), (-0.060, 0.188, 0.206), 0.022, 0.021, OR, O, 14)
    # La canne : une brindille à deux nœuds.
    arc(m, [(0.176, 0.128, 0.0), (0.180, 0.112, 0.120), (0.172, 0.104, 0.250), (0.176, 0.086, 0.292), (0.166, 0.052, 0.284)], 0.0095, 0x7A5634, 7, 6)
    return M


def roucoulante():
    """La Roucoulante : la voix du syndicat. Le boa, les perles, et des cils qu'on voit de la Doutre."""
    M = oiseau((0xF0C0C8, 0xFFE8E6, 0xC87898, 0x8A4470, 0xE070A0, 0xB060C0, 0xE8846A, 0xF2B050), 1.16, 0xB060A8)
    m, t = M["corps"], M["tete"]
    for k in range(26):
        a = math.tau * k / 26.0
        d = max(0.0, math.cos(a))
        c = Vector((math.sin(a) * 0.112, 0.108 + math.cos(a) * 0.112, 0.316 - 0.050 * d))
        b(m, c, (0.030, 0.030, 0.027), (0x8E3FA8, 0xA858C0)[k % 2], 7, 5)
    for sx, n in ((-1, 5), (1, 7)):
        for k in range(n):
            b(m, (sx * (0.086 + 0.004 * k), 0.176 - 0.004 * k, 0.262 - 0.030 * k), (0.027, 0.025, 0.026), (0x8E3FA8, 0xA858C0)[k % 2], 7, 5)
    # Trois grands cils par œil, et l'aigrette.
    for sx in (1, -1):
        q, n, r = sur(44 * sx, 6)
        u = r.to_3x3()
        for k in range(3):
            x = (0.018 + 0.017 * k) * sx
            t.tube(q + u @ Vector((x, 0.014, 0.046 - 0.010 * k)), q + u @ Vector((x * 1.6 + 0.010 * sx, 0.026, 0.072 - 0.014 * k)), 0.0050, 0.0012, ENCRE, O, 5)
    p = pnj.CENTRE_TETE + Vector((0, 0.030, 0.082))
    b(t, p, (0.020, 0.012, 0.020), OR, 10, 6)
    b(t, p + Vector((0, 0.010, 0)), 0.010, 0x46C8DC, 8, 6)
    for k, (dx, l) in enumerate(((-0.05, 0.13), (0.0, 0.17), (0.05, 0.14))):
        pnj.plume(t, p, p + Vector((dx, -0.040, l)), 0.020, 0.006, (0x8E3FA8, 0xE070A0, 0x8E3FA8)[k])
    return M


def rafale():
    """Rafale, l'éclaireuse : le casque de cuir, les lunettes de vol, la sacoche du courrier."""
    M = oiseau((0x5E7AA8, 0xB8CCE4, 0x38507C, 0x202E50, 0x3AA8A0, 0x5A60C0, 0xE88A4A, 0xF2B233), 0.92, 0x46608C)
    m, t = M["corps"], M["tete"]
    c = pnj.CENTRE_TETE
    b(t, c + Vector((0, -0.016, 0.026)), (0.102, 0.098, 0.080), 0x8A5530, 22, 12, rot(0.34))
    for sx in (1, -1):
        b(t, c + Vector((sx * 0.092, -0.014, -0.020)), (0.016, 0.034, 0.050), 0x74452A, 10, 8)
        # Les lunettes, relevées sur le front.
        q = c + Vector((sx * 0.040, 0.070, 0.086))
        n = Vector((sx * 0.25, 0.80, 0.60)).normalized()
        t.tube(q - n * 0.006, q + n * 0.016, 0.036, 0.034, 0xC8A050, O, 16)
        t.tube(q + n * 0.014, q + n * 0.019, 0.027, 0.026, 0x9FE0F0, O, 14)
    echarpe(m, BLANC, 0.098, 0.322, 0.018, False)
    for k in range(4):
        pnj.plume(m, (0.02 * k - 0.03, -0.010, 0.330 - 0.004 * k), (0.05 * k - 0.075, -0.170 - 0.02 * (k % 2), 0.330 + 0.014 * k), 0.022, 0.007, BLANC)
    # La sacoche, en bandoulière.
    points = [(-0.070, 0.128, 0.292), (0.000, 0.182, 0.228), (0.090, 0.140, 0.172), (0.146, 0.030, 0.160)]
    arc(m, points, 0.0075, 0x6A3E22, 6, 8, 1.0)
    pnj.pave(m, (0.166, -0.010, 0.142), (0.018, 0.052, 0.040), 0xA8683A, rot(0, 0.10, 0))
    pnj.pave(m, (0.176, -0.010, 0.162), (0.015, 0.054, 0.022), 0x8A5230, rot(0, 0.10, 0))
    b(m, (0.193, -0.010, 0.146), 0.0085, OR, 8, 5)
    pnj.pave(m, (0.166, 0.010, 0.190), (0.004, 0.026, 0.020), BLANC, rot(0.2, 0.1, 0))
    return M


# --- Le tribunal ----------------------------------------------------------------------------------------------------

def tete_de_chouette(bandeau=False):
    """Une tête ronde, deux grands disques, un petit bec : la perruque cache le reste."""
    m = Modele()
    c = pnj.CENTRE_TETE
    b(m, c, (0.112, 0.102, 0.100), pnj.GRIS, 22, 14)
    for sx in (1, -1):
        p, n, r = sur(44 * sx, 6, 0.985)
        b(m, p - n * 0.006, (0.066, 0.016, 0.072), pnj.CLAIR, 20, 8, r)
        b(m, p - n * 0.009, (0.072, 0.016, 0.079), pnj.ARDOISE, 20, 8, r)
        pnj.yeux(m, sx)
    pnj.coque(m, [(0.186, 0.412, 0.024, 0.016, pnj.ORANGE), (0.212, 0.408, 0.018, 0.014, pnj.ORANGE), (0.232, 0.394, 0.010, 0.010, pnj.ORANGE), (0.238, 0.378, 0.003, 0.004, 0xA88A3A)], 12)
    # La perruque : une calotte et des rouleaux, bien rangés.
    b(m, c + Vector((0, -0.016, 0.034)), (0.121, 0.106, 0.088), BLANC, 20, 12, rot(0.40))
    for sx in (1, -1):
        for k in range(4):
            q = c + Vector((sx * (0.112 - 0.002 * k), -0.004 - 0.012 * k, 0.026 - 0.040 * k))
            m.tube(q + Vector((-0.004, -0.034, 0)), q + Vector((0.004, 0.034, 0)), 0.0215, 0.0215, BLANC, O, 12)
            m.tube(q + Vector((0.004, 0.034, 0)), q + Vector((0.004, 0.038, 0)), 0.012, 0.010, 0xD8D0C4, O, 10)
    for k in range(5):
        a = math.radians(-60 + 30 * k)
        q = c + Vector((0.080 * math.sin(a), 0.030, 0.072 + 0.034 * math.cos(a)))
        m.tube(q + Vector((-0.016, 0, 0)), q + Vector((0.016, 0, 0)), 0.017, 0.017, BLANC, O, 10)
    return m


def robe_de_loi(m, couleur, hermine=False, gros=1.0):
    """La robe noire, ouverte sur le rabat blanc."""
    rangs = []
    for k in range(13):
        z = 0.305 - 0.0202 * k
        c, l, p = tour_de_taille(z)
        rangs.append([m.bm.verts.new((math.sin(math.tau * j / 24) * l * gros * (1 + 0.025 * (j % 2) * (k / 12.0)), c + math.cos(math.tau * j / 24) * p * gros * (1 + 0.025 * (j % 2) * (k / 12.0)), z)) for j in range(24)])
    faces = []
    for r0, r1 in zip(rangs, rangs[1:]):
        for j in range(24):
            f = m.bm.faces.new((r0[j], r1[j], r1[(j + 1) % 24], r0[(j + 1) % 24]))
            f.smooth = True
            faces.append(f)
            for l in f.loops:
                l[m.couleur] = lin(couleur)
    bmesh.ops.recalc_face_normals(m.bm, faces=faces)
    for j in range(24):                                              # l'ourlet
        m.tube(rangs[-1][j].co, rangs[-1][(j + 1) % 24].co, 0.008, 0.008, foncer(couleur, 0.8), O, 6)
    for sx in (-1, 1):
        pnj.plume(m, (sx * 0.012, 0.212 * gros, 0.300), (sx * 0.026, 0.216 * gros, 0.196), 0.021, 0.010, BLANC)
    if hermine:
        for k in range(14):
            a = math.tau * k / 14
            b(m, (math.sin(a) * 0.122 * gros, 0.082 + math.cos(a) * 0.116 * gros, 0.288), (0.028, 0.026, 0.022), BLANC, 8, 5)
            if k % 2:
                b(m, (math.sin(a) * 0.144 * gros, 0.082 + math.cos(a) * 0.137 * gros, 0.284), (0.007, 0.007, 0.013), ENCRE, 6, 4)


def hulotte():
    """La juge Hulotte : le jour, elle dort. Ça ne l'empêche pas de juger, au contraire."""
    M = oiseau((0xA07850, 0xF0DEC0, 0x785434, 0x4C3422, 0x8A6440, 0xA07850, 0xC8A070, 0xD8B850), 1.24, 0xB89068, tete_de_chouette)
    robe_de_loi(M["corps"], 0x9C2430, True, 1.22)
    return M


def ricane():
    """Maître Ricane, l'avocate : une mouette, donc de mauvaise foi par nature."""
    M = oiseau((0xFBFBFA, 0xFFFFFF, 0xA9B4C4, 0x2C3040, 0xF4F4F4, 0xF4F4F4, 0xF0A83A, 0xF2B820), 0.96, 0xD6DCE6)
    robe_de_loi(M["corps"], 0x23222C)
    t = M["tete"]
    b(t, (0, 0.262, 0.390), (0.013, 0.014, 0.010), 0xD8382C, 10, 6)          # la tache rouge au bout du bec
    for nom in ("aile_G", "aile_D"):
        sx = 1 if nom == "aile_G" else -1
        for k in range(3):
            pnj.plume(M[nom], (sx * 0.106, -0.120, 0.216 - 0.018 * k), (sx * (0.040 + 0.010 * k), -0.320 + 0.026 * k, 0.180 - 0.010 * k), 0.016, 0.0075, 0x2C3040, math.pi / 2)
    # Le dossier sous l'aile.
    pnj.pave(M["corps"], (-0.190, 0.060, 0.190), (0.014, 0.075, 0.095), 0xE0C070, rot(0.12, 0.10, 0.1))
    pnj.pave(M["corps"], (-0.190, 0.066, 0.196), (0.008, 0.078, 0.096), BLANC, rot(0.18, 0.10, 0.1))
    return M


OISEAUX = {"syndicat_president": jabot, "syndicat_affame": ventre_creux, "syndicat_plumeau": plumeau, "syndicat_ancien": goutte_d_or, "syndicat_diva": roucoulante,
           "syndicat_eclaireur": rafale, "syndicat_juge": hulotte, "syndicat_avocat": ricane}


# --- La foule : d'une seule pièce, légère. Le blanc devient la robe de chacun (scripts/piquet.gd) --------------------------

def biset(ailes=0.0):
    """Un pigeon de la foule ; `ailes` : en vol, levées au-dessus de zéro, baissées au-dessous."""
    m = Modele()
    robe, sombre, clair = 0xFFFFFF, 0x4A5470, 0xD8DEE8
    pnj.coque(m, [(-0.200, 0.185, 0.030, 0.012, sombre), (-0.130, 0.195, 0.066, 0.046, robe), (-0.050, 0.190, 0.108, 0.094, robe), (0.030, 0.195, 0.124, 0.120, robe),
                  (0.095, 0.245, 0.104, 0.100, robe), (0.118, 0.310, 0.070, 0.070, 0x5A6AA8), (0.114, 0.365, 0.060, 0.060, 0x3E9A7A)], 12)
    m.boule(pnj.CENTRE_TETE, (0.088, 0.092, 0.084), robe, O, 12, 8)
    pnj.coque(m, [(0.196, 0.410, 0.030, 0.016, 0xF2A233), (0.244, 0.406, 0.018, 0.012, 0xF2A233), (0.276, 0.392, 0.003, 0.004, 0xC87A1E)], 7)
    m.boule((0, 0.212, 0.426), (0.020, 0.014, 0.010), clair, O, 7, 4)
    for sx in (1, -1):
        p, n, r = sur(50 * sx, 8, 0.98)
        m.boule(p, (0.034, 0.012, 0.038), BLANC, O, 10, 6, rot=r)
        m.boule(p + n * 0.006, (0.020, 0.012, 0.023), 0xF08A2E, O, 8, 5, rot=r)
        m.boule(p + n * 0.010, (0.011, 0.010, 0.014), ENCRE, O, 7, 4, rot=r)
        if ailes:
            for k in range(6):
                u = k / 5.0
                a = Vector((sx * (0.07 + 0.20 * u), 0.050 - 0.010 * u, 0.245 + ailes * (0.02 + 0.20 * u)))
                z = Vector((sx * (0.16 + 0.42 * u), -0.150 - 0.030 * math.sin(math.pi * u) + 0.120 * u * u, 0.245 + ailes * (0.04 + 0.40 * u)))
                pnj.plume(m, a, z, 0.050, 0.009, sombre if k > 3 else robe, 0.0, 7)
            m.tube((sx * 0.06, 0.055, 0.245), (sx * 0.40, 0.040, 0.245 + ailes * 0.30), 0.030, 0.012, robe, O, 7)
        else:
            m.boule((sx * 0.116, -0.012, 0.218), (0.020, 0.100, 0.070), robe, O, 10, 7, rot=rot(0.30, 0, sx * 0.16))
            for k in range(2):
                pnj.plume(m, (sx * 0.124, -0.040, 0.236 - 0.034 * k), (sx * 0.080, -0.190, 0.190 - 0.020 * k), 0.022, 0.009, sombre, math.pi / 2, 6)
            m.tube((sx * 0.050, 0.0, 0.100), (sx * 0.052, 0.008, 0.010), 0.013, 0.011, 0xE8764A, O, 6)
            m.boule((sx * 0.052, 0.030, 0.008), (0.026, 0.044, 0.008), 0xE8764A, O, 7, 4)
    for k in range(3):
        a = math.radians(-16 + 16 * k)
        pnj.plume(m, (0.012 * (k - 1), -0.130, 0.186), (0.130 * math.sin(a), -0.135 - 0.140 * math.cos(a), 0.170), 0.028, 0.007, sombre, 0.0, 6)
    return m


def moineau():
    """La brigade de nettoyage : quinze grammes, une casquette, aucune pitié pour les miettes."""
    m = Modele()
    brun, creme = 0xA8703E, 0xEAD8BC
    b(m, (0, 0.0, 0.105), (0.072, 0.086, 0.070), brun, 14, 10)
    b(m, (0, 0.024, 0.092), (0.060, 0.070, 0.058), creme, 12, 9)
    b(m, (0, 0.058, 0.188), (0.060, 0.060, 0.054), brun, 14, 10)
    b(m, (0, 0.086, 0.176), (0.046, 0.040, 0.036), creme, 10, 7)
    m.tube((0, 0.108, 0.184), (0, 0.146, 0.178), 0.015, 0.001, 0x4A3A34, O, 7)
    for sx in (1, -1):
        b(m, (sx * 0.044, 0.094, 0.202), (0.013, 0.010, 0.016), ENCRE, 8, 6)
        b(m, (sx * 0.047, 0.101, 0.207), (0.0045, 0.004, 0.0045), BLANC, 5, 4)
        b(m, (sx * 0.066, -0.012, 0.112), (0.014, 0.066, 0.040), 0x7A4A28, 9, 6, rot(0.30))
        m.tube((sx * 0.026, 0.006, 0.046), (sx * 0.028, 0.012, 0.004), 0.006, 0.005, 0xD88A5A, O, 5)
        b(m, (sx * 0.028, 0.026, 0.004), (0.012, 0.024, 0.004), 0xD88A5A, 6, 4)
    pnj.plume(m, (0, -0.066, 0.118), (0, -0.160, 0.146), 0.022, 0.007, 0x7A4A28)
    b(m, (0, 0.050, 0.226), (0.058, 0.056, 0.024), 0x3E8E5A, 14, 7)              # la casquette de la brigade
    b(m, (0, 0.104, 0.220), (0.040, 0.034, 0.006), 0x2F7048, 10, 5)
    return m


FOULE = {"syndicat_biset": biset, "syndicat_vol_haut": lambda: biset(0.9), "syndicat_vol_bas": lambda: biset(-0.7), "syndicat_moineau": moineau}


# --- Le décor (X en travers, Y vers le haut, Z vers celui qui arrive) ------------------------------------------------------

DU_JEU = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))


def B(m, centre, taille, couleur, _arrondi=0.0, tour=None):
    """Une planche ; `tour` : sa rotation, dans le repère du jeu."""
    r = bmesh.ops.create_cube(m.bm, size=1.0)
    M = Matrix.Translation(Vector(centre)) @ (tour or Matrix.Identity(4)) @ Matrix.Diagonal((*taille, 1.0))
    m._finir(r["verts"], couleur, O, DU_JEU @ M)
    for f in {f for v in r["verts"] for f in v.link_faces}:
        f.smooth = False

def cagette(m, c, taille=(0.56, 0.26, 0.36), couleur=0xD8B07A, tour=0.0):
    """Une cagette retournée, à claire-voie."""
    R = Matrix.Rotation(tour, 4, "Y")

    def bois(p, d, k=1.0):
        q = R @ Vector(p)
        B(m, (c[0] + q.x, c[1] + q.y, c[2] + q.z), d, foncer(couleur, k), 0.004, R)
    l, h, p = taille
    for sz in (-1, 1):
        for k in range(2):
            bois((0, h * (0.28 + 0.44 * k), sz * p / 2), (l, h * 0.30, 0.012), 0.94 + 0.06 * k)
    for sx in (-1, 1):
        for k in range(2):
            bois((sx * l / 2, h * (0.28 + 0.44 * k), 0), (0.012, h * 0.30, p), 0.90)
        for sz in (-1, 1):
            bois((sx * (l / 2 - 0.02), h / 2, sz * (p / 2 - 0.02)), (0.034, h, 0.034), 0.82)
    for k in range(4):
        bois((0, h + 0.006, p * (-0.375 + 0.25 * k)), (l, 0.012, p * 0.20), 1.0 - 0.04 * (k % 2))


def carton(m, c, taille, couleur=CARTON, tour=0.0, ouvert=False):
    R = Matrix.Rotation(tour, 4, "Y")
    x, y, z = taille

    def p(q, d, k=1.0, incline=None):
        v = R @ Vector(q)
        B(m, (c[0] + v.x, c[1] + v.y, c[2] + v.z), d, foncer(couleur, k), 0.006, R @ incline if incline else R)
    p((0, y / 2, 0), (x, y, z))
    if ouvert:
        for s in (-1, 1):
            p((s * (x / 2 + 0.05), y + 0.02, 0), (0.16, 0.010, z), 1.12, Matrix.Rotation(-0.7 * s, 4, "Z"))
        p((0, y + 0.002, 0), (x * 0.94, 0.006, z * 0.94), 0.55)
    else:
        p((0, y + 0.002, 0), (0.05, 0.006, z * 1.004), 1.18)
        p((0, y * 0.90, z / 2 + 0.002), (0.05, y * 0.20, 0.006), 1.18)


def baguette(m, a, z, r=0.034, couleur=0xD89848):
    a, z = Vector(g(a)), Vector(g(z))
    d = z - a
    q = d.to_track_quat("Z", "Y").to_matrix().to_4x4()
    m.boule((a + z) / 2, (r, r * 0.86, d.length / 2), couleur, O, 10, 10, rot=q)
    for k in range(5):
        c = a.lerp(z, 0.18 + 0.16 * k)
        m.boule(c + Vector((0, 0, r * 0.62)), (r * 0.52, r * 0.52, r * 0.95), foncer(couleur, 1.22), O, 7, 5, rot=q)


def cone(m, c, k=1.0):
    B(m, (c[0], c[1] + 0.015, c[2]), (0.30 * k, 0.03, 0.30 * k), 0xD85A28, 0.008)
    for a, z, teinte in ((0.0, 0.16, 0xF06A2A), (0.16, 0.26, BLANC), (0.26, 0.36, 0xF06A2A), (0.36, 0.42, BLANC), (0.42, 0.50, 0xF06A2A)):
        T(m, (c[0], c[1] + 0.03 + a * k, c[2]), (c[0], c[1] + 0.03 + z * k, c[2]), (0.115 - 0.17 * a) * k, (0.115 - 0.17 * z) * k, teinte, 14)


def tribune():
    """La tribune du président : trois cagettes, un tapis de bain et une guirlande de croûtons."""
    m = Modele()
    cagette(m, (-0.36, 0, 0), (0.68, 0.30, 0.62))
    cagette(m, (0.36, 0, 0.02), (0.68, 0.30, 0.62), 0xCCA06A)
    cagette(m, (0.0, 0.31, -0.04), (0.74, 0.28, 0.50), 0xE0BC88)
    B(m, (0, 0.602, -0.02), (0.52, 0.018, 0.40), 0xC8384A, 0.008)
    B(m, (0, 0.47, 0.216), (0.52, 0.26, 0.012), 0xC8384A, 0.004)
    for k in range(9):
        B(m, (-0.24 + 0.06 * k, 0.325, 0.220), (0.022, 0.05, 0.010), OR, 0.002)
    for sx in (-1, 1):
        T(m, (sx * 0.66, 0, -0.30), (sx * 0.66, 1.42, -0.30), 0.020, 0.018, BOIS, 8)
    points = [(-0.66 + 1.32 * k / 14.0, 1.40 - 0.24 * math.sin(math.pi * k / 14.0), -0.30) for k in range(15)]
    fil(m, points, 0.006, 0xE8DCB8, 5)
    for k in range(1, 14):
        x, y, z = points[k]
        if k % 2:
            S(m, (x, y - 0.045, z), (0.036, 0.030, 0.026), 0xD89848, 7, 5)
        else:
            B(m, (x, y - 0.05, z), (0.070, 0.085, 0.006), (ROUGE, 0xF2C23A, 0x3E8ED0)[k // 2 % 3], 0.002, rot(0, 0, 0.2 * (-1) ** (k // 2)))
    return m


def barrage(k):
    """Trois morceaux de barricade : ce qu'un pigeon peut porter, à quarante."""
    m = Modele()
    if k == 0:
        carton(m, (-0.55, 0, 0), (0.70, 0.50, 0.50), CARTON, 0.12)
        carton(m, (0.22, 0, 0.05), (0.62, 0.42, 0.55), 0xB88850, -0.20, True)
        carton(m, (-0.40, 0.50, -0.02), (0.50, 0.34, 0.42), 0xD8AC74, -0.25)
        cagette(m, (0.92, 0, -0.02), (0.56, 0.28, 0.40), 0xD8B07A, 0.3)
        for i in range(4):
            baguette(m, (0.10 + 0.07 * i, 0.30, 0.04), (0.02 + 0.10 * i, 0.94 - 0.05 * i, -0.06 + 0.05 * i))
        S(m, (0.92, 0.36, 0.0), (0.17, 0.10, 0.15), 0xC88038, 14, 9)
        cone(m, (-1.12, 0, 0.12))
    elif k == 1:
        cagette(m, (-0.70, 0, 0), (0.60, 0.28, 0.42), 0xCCA06A, 0.15)
        cagette(m, (-0.66, 0.29, 0.02), (0.56, 0.26, 0.38), 0xE0BC88, -0.12)
        carton(m, (0.10, 0, 0.02), (0.78, 0.36, 0.56), 0xC0905A, 0.10)
        for i in range(5):                                         # des boîtes à pizza
            B(m, (0.10 + 0.015 * (-1) ** i, 0.39 + 0.052 * i, 0.02), (0.46, 0.044, 0.46), (0xF0E6D4, 0xE4D4BC)[i % 2], 0.005, rot(0, 0.10 * ((i * 7) % 5 - 2), 0))
        carton(m, (0.90, 0, -0.02), (0.52, 0.62, 0.46), 0xD0A068, 0.35)
        baguette(m, (0.72, 0.70, 0.10), (1.24, 0.72, -0.16), 0.040)
        S(m, (-0.66, 0.62, 0.02), (0.13, 0.085, 0.12), 0xC07830, 12, 8)
        cone(m, (1.34, 0, 0.18), 0.9)
    else:
        carton(m, (0, 0, 0), (0.90, 0.32, 0.60), 0xB88850, -0.08, True)
        cagette(m, (0.84, 0, 0.04), (0.58, 0.28, 0.42), 0xD8B07A, 0.4)
        carton(m, (-0.84, 0, 0.0), (0.58, 0.46, 0.46), 0xD0A068, 0.22)
        for i in range(7):
            S(m, (-0.28 + 0.10 * i, 0.36 + 0.03 * (i % 2), 0.05 * (i % 3) - 0.05), (0.075, 0.055, 0.060), (0xD89848, 0xC88038, 0xE0AC60)[i % 3], 8, 6)
        B(m, (-0.84, 0.50, 0.0), (0.30, 0.07, 0.24), 0xE8E0D0, 0.01, rot(0, 0.5, 0))
        T(m, (-0.84, 0.53, 0.0), (-0.84, 0.62, 0.0), 0.05, 0.045, 0xE8E0D0, 12)
    return m


def pancarte(couleur, forme=0):
    """Un bout de carton sur un bâton ; le jeu écrit dessus."""
    m = Modele()
    T(m, (0, 0, 0), (0.01, 0.86, 0), 0.013, 0.011, BOIS, 7)
    B(m, (0.01, 0.96, 0.018), (0.78, 0.44, 0.014), couleur, 0.006, rot(0, 0, 0.05 if forme else -0.04))
    for x, y in ((-0.02, 1.02), (0.03, 0.90)):
        B(m, (x, y, 0.028), (0.16, 0.030, 0.004), 0xE8E4C8, 0.001, rot(0, 0, 0.5 if y > 1 else -0.4))
    return m


def table():
    """La table des négociations : une bobine de câble, une miche, trois cartons à trancher, un tampon."""
    m = Modele()
    T(m, (0, 0, 0), (0, 0.05, 0), 0.46, 0.46, 0xB07C48, 24)
    T(m, (0, 0.05, 0), (0, 0.68, 0), 0.20, 0.20, 0x8E6238, 18)
    T(m, (0, 0.68, 0), (0, 0.74, 0), 0.58, 0.58, 0xC08C56, 28)
    T(m, (0, 0.74, 0), (0, 0.745, 0), 0.53, 0.53, 0xCF9E68, 28)
    S(m, (0.18, 0.80, -0.24), (0.17, 0.10, 0.14), 0xC88038, 14, 9)
    for i in range(3):
        B(m, (0.09 + 0.09 * i, 0.89 - 0.01 * abs(i - 1), -0.24), (0.022, 0.014, 0.15), 0xE8B468, 0.004, rot(0, 0.5, 0))
    for i, c in enumerate((0xF2C23A, 0x6ABF78, 0x4E9AD8)):
        a = 0.62 * (i - 1)
        x, z = 0.36 * math.sin(a), 0.36 * math.cos(a)
        B(m, (x, 0.752, z), (0.20, 0.010, 0.14), BLANC, 0.003, rot(0, a, 0))
        B(m, (x, 0.758, z), (0.20, 0.006, 0.030), c, 0.001, rot(0, a, 0))
    T(m, (-0.28, 0.745, -0.18), (-0.28, 0.79, -0.18), 0.050, 0.050, 0x3A3440, 14)
    T(m, (-0.28, 0.79, -0.18), (-0.28, 0.87, -0.18), 0.018, 0.026, ROUGE, 10)
    S(m, (-0.28, 0.89, -0.18), (0.034, 0.030, 0.034), ROUGE, 10, 7)
    return m


def micro():
    """Le micro du concours : une pomme d'arrosoir sur un manche à balai, et l'estrade."""
    m = Modele()
    T(m, (0, 0, 0), (0, 0.16, 0), 0.80, 0.76, 0x6E4A8E, 28)
    T(m, (0, 0.16, 0), (0, 0.18, 0), 0.76, 0.76, 0x8E62B0, 28)
    for k in range(14):
        a = math.tau * k / 14
        S(m, (0.785 * math.cos(a), 0.095, 0.785 * math.sin(a)), (0.034, 0.034, 0.034), (0xFFE08A, 0xFFF6D8)[k % 2], 8, 6)
    T(m, (0, 0.18, 0.42), (0, 0.21, 0.42), 0.13, 0.12, FER, 16)
    T(m, (0, 0.21, 0.42), (0, 0.72, 0.42), 0.013, 0.013, BOIS, 8)
    T(m, (0, 0.72, 0.42), (0, 0.76, 0.34), 0.022, 0.060, 0xC8CCD8, 14)
    T(m, (0, 0.76, 0.34), (0, 0.765, 0.33), 0.062, 0.062, 0x8E96A8, 14)
    return m


def barre():
    """La barre du tribunal : un perchoir, deux potelets, et le code des oiseaux, relié en écorce."""
    m = Modele()
    for sx in (-1, 1):
        T(m, (sx * 0.62, 0, 0), (sx * 0.62, 0.05, 0), 0.13, 0.12, 0x5A3A26, 14)
        T(m, (sx * 0.62, 0.05, 0), (sx * 0.62, 0.70, 0), 0.034, 0.028, 0x7A4E30, 10)
        S(m, (sx * 0.62, 0.74, 0), (0.055, 0.055, 0.055), OR, 12, 8)
    T(m, (-0.62, 0.62, 0), (0.62, 0.62, 0), 0.026, 0.026, 0x9A6A3C, 10)
    for i, (c, h) in enumerate(((0x7A3A2C, 0.09), (0x3A5A48, 0.07), (0x8A6238, 0.10))):
        y = 0.05 * 0 + (0.0, 0.09, 0.16)[i]
        B(m, (-1.02, y + h / 2, 0.0), (0.40 - 0.04 * i, h, 0.30 - 0.02 * i), c, 0.008, rot(0, 0.2 * (i - 1), 0))
        B(m, (-1.02 + 0.02, y + h / 2, 0.012), (0.37 - 0.04 * i, h * 0.7, 0.30 - 0.02 * i), 0xF0E4CC, 0.002, rot(0, 0.2 * (i - 1), 0))
    return m


def pupitre():
    """Le siège de la juge : une caisse à vin drapée de rouge, son maillet et son oreiller."""
    m = Modele()
    B(m, (0, 0.30, 0), (0.82, 0.60, 0.52), 0x9A6A3C, 0.012)
    B(m, (0, 0.612, 0), (0.92, 0.030, 0.60), 0x9C2430, 0.010)
    B(m, (0, 0.44, 0.302), (0.92, 0.36, 0.014), 0x9C2430, 0.004)
    for k in range(12):
        B(m, (-0.42 + 0.0765 * k, 0.245, 0.306), (0.030, 0.060, 0.012), OR, 0.002)
    S(m, (0, 0.66, -0.06), (0.24, 0.055, 0.19), 0xE8E4F4, 14, 8)
    T(m, (0.26, 0.66, 0.19), (0.38, 0.66, 0.19), 0.036, 0.036, 0x5A3A26, 12)
    T(m, (0.32, 0.66, 0.19), (0.32, 0.64, 0.02), 0.011, 0.011, 0x7A4E30, 7)
    return m


def ecuelle():
    m = Modele()
    T(m, (0, 0, 0), (0, 0.045, 0), 0.070, 0.105, 0xFFFFFF, 16)
    T(m, (0, 0.040, 0), (0, 0.052, 0), 0.110, 0.110, 0xF4F0E6, 16)
    T(m, (0, 0.044, 0), (0, 0.054, 0), 0.092, 0.092, 0xD8A050, 14)
    for k in range(5):
        a = k * 2.4
        S(m, (0.045 * math.cos(a), 0.060, 0.045 * math.sin(a)), (0.026, 0.018, 0.022), (0xE8B468, 0xC88038)[k % 2], 6, 4)
    return m


def nappe():
    """La nappe à carreaux, un mètre soixante sur soixante, avec ses plis."""
    m = Modele()
    n, l = 16, 6
    for i in range(n):
        for j in range(l):
            x, z = -0.80 + 1.60 * (i + 0.5) / n, -0.30 + 0.60 * (j + 0.5) / l
            B(m, (x, 0.010 + 0.004 * math.sin(i * 1.3 + j), z), (1.60 / n, 0.012, 0.60 / l), BLANC if (i + j) % 2 else 0xD8463C, 0.0)
    return m


def miettes():
    """Du pain semé le long du parapet : un mètre et demi."""
    m = Modele()
    for k in range(34):
        a, r = k * 2.399, 0.09 * ((k * 7) % 10) / 10.0
        S(m, (-0.75 + 1.5 * k / 33.0, 0.012, 0.12 * math.sin(a) + r), (0.022 + 0.010 * (k % 3), 0.013, 0.020), (0xE8B468, 0xD89848, 0xF0CC90)[k % 3], 6, 4)
    return m


def banderole():
    """Un drap tendu en travers du pont, entre deux manches à balai très hauts ; le jeu écrit dessus."""
    m = Modele()
    demi, haut, n = 5.3, 4.55, 26
    for c in (-1, 1):
        x = c * (demi + 0.10)
        T(m, (x, 0, 0), (x + c * 0.05, haut + 0.45, 0), 0.050, 0.038, BOIS, 9)
        S(m, (x + c * 0.05, haut + 0.50, 0), (0.075, 0.075, 0.075), ROUGE, 10, 7)
        B(m, (x, 0.14, 0), (0.50, 0.28, 0.42), 0xB8B0A8, 0.02)
        for y in (haut + 0.32, haut - 0.52):
            T(m, (x + c * 0.03, y, 0), (c * demi, y - 0.03, 0), 0.014, 0.014, 0xE8E0C8, 6)
    creux = lambda x: 0.30 * (1 - (x / demi) ** 2)
    for k in range(n):
        a, b = -demi + 2 * demi * k / n, -demi + 2 * demi * (k + 1) / n
        x, z = (a + b) / 2, 0.05 * math.sin(k * 0.9)
        pente = math.atan2(creux(a) - creux(b), b - a)
        B(m, (x, haut - 0.10 - creux(x), z), (2 * demi / n * 1.06, 0.90, 0.018), 0xF6F0E0, 0.0, rot(0, 0, pente))
        for y in (0.40, -0.40):
            B(m, (x, haut - 0.10 - creux(x) + y, z + 0.004), (2 * demi / n * 1.06, 0.055, 0.020), ROUGE, 0.0, rot(0, 0, pente))
    return m


DECOR = {"greve_banderole": banderole, "greve_tribune": tribune, "greve_barrage_0": lambda: barrage(0), "greve_barrage_1": lambda: barrage(1), "greve_barrage_2": lambda: barrage(2),
         "greve_pancarte_0": lambda: pancarte(0xD2A66E), "greve_pancarte_1": lambda: pancarte(0xF4EEDC, 1), "greve_table": table, "greve_micro": micro, "greve_barre": barre,
         "greve_pupitre": pupitre, "greve_ecuelle": ecuelle, "greve_nappe": nappe, "greve_miettes": miettes}


def exporter(nom, dossier):
    if nom in DECOR:
        return exporter_decor(DECOR[nom](), nom, dossier)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if nom in OISEAUX:
        total = pnj.assembler(OISEAUX[nom](), pnj.ARTICULATIONS)
    else:
        _, total = _objet(nom, FOULE[nom](), Matrix.Identity(4))
    bpy.context.view_layer.update()
    bpy.ops.export_scene.gltf(filepath=f"{dossier}/{nom}.glb", export_format="GLB", export_yup=True, export_animations=False, export_vertex_color="ACTIVE",
                              export_active_vertex_color_when_no_material=True, export_materials="NONE", export_normals=True, export_texcoords=False)
    return total


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    dossier = args[0] if args else "modeles"
    for nom in args[1:] or list(OISEAUX) + list(FOULE) + list(DECOR):
        print(nom, exporter(nom, dossier), "triangles")
