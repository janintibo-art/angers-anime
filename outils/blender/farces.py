"""Fabrique les accessoires de farce des délits : armes en mousse, baguette rassise, bouteille de
guignolet, journal percé de deux trous. Export glTF en couleurs de sommet, comme tout le décor.

Utilisation :  python3 outils/blender/farces.py modeles [noms]

Repère des armes : l'origine est au creux de la main et l'arme monte le long de +Z (+Y dans Godot),
comme dans armes.py. La bouteille est posée sur son fond, le journal est centré entre les mains et
se lit depuis -Y (vers +Z dans Godot, le côté du lecteur).
"""
import math
import os
import sys

import bpy  # noqa: F401  (rend mathutils disponible)
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from personnages import Modele, lin  # noqa: E402
from decor import bloc, exporter  # noqa: E402

O = "racine"
ROUGE, SOMBRE, VERT = 0xE0243A, 0x5A0E1E, 0x4F8F3E


def courbe(z, fleche):
    """Une mousse longue ne tient jamais tout à fait droite."""
    return fleche * max(0.0, z) ** 2


def frite(couleur=0xFF8A3C, bouts=0xFFB070, long=1.02, rayon=0.036, fleche=0.085):
    """Frite de piscine : l'arme de service du guet."""
    m = Modele()
    points = [-0.16 + (long + 0.16) * k / 12.0 for k in range(13)]
    for a, b in zip(points, points[1:]):
        m.tube((courbe(a, fleche), 0, a), (courbe(b, fleche), 0, b), rayon, rayon, couleur, O, 12)
    for z, sens in ((points[0], -1), (points[-1], 1)):
        x = courbe(z, fleche)
        m.tube((x, 0, z - 0.002), (x, 0, z + 0.004 * sens + 0.002), rayon * 0.98, rayon * 0.98, bouts, O, 12)
        m.tube((x, 0, z), (x, 0, z + 0.007 * sens), rayon * 0.42, rayon * 0.42, 0x4A2A1E, O, 10)
    # Deux bagues réglementaires.
    for z in (0.10, 0.145):
        m.tube((courbe(z, fleche), 0, z), (courbe(z, fleche), 0, z + 0.022), rayon * 1.06, rayon * 1.06, 0xF6F4EE, O, 12)
    return m


def frite_chef():
    """Celle de la brigadière : deux mousses torsadées, plus longue, donc plus grave."""
    m = Modele()
    for phase, teinte in ((0.0, 0x3CC8C8), (math.pi, 0xF26BD0)):
        avant = None
        for k in range(37):
            z = -0.16 + 1.34 * k / 36.0
            a = phase + z * 11.0
            p = (0.026 * math.cos(a) + courbe(z, 0.06), 0.026 * math.sin(a), z)
            if avant:
                m.tube(avant, p, 0.029, 0.029, teinte, O, 8)
            avant = p
        m.boule(avant, (0.029, 0.029, 0.024), teinte, O, 8, 6)
    for z in (0.10, 1.10):
        m.tube((courbe(z, 0.06), 0, z), (courbe(z, 0.06), 0, z + 0.030), 0.058, 0.058, 0xF2C94C, O, 14)
    return m


def baguette():
    """Baguette de l'avant-veille : dure comme du bois, l'arme des Écorcheurs."""
    m = Modele()
    dore, brun, mie = 0xD89A48, 0xA8642A, 0xF2D8A0
    n = 14
    for k in range(n):
        t0, t1 = k / n, (k + 1) / n
        z0, z1 = -0.12 + 0.74 * t0, -0.12 + 0.74 * t1
        r = lambda t: 0.040 * math.sin(math.pi * (0.10 + 0.80 * t)) ** 0.45
        m.tube((0, 0, z0), (0, 0, z1), r(t0), r(t1), dore if k % 2 else 0xCE8E3E, O, 12, 0.86)
    for z in (-0.12, 0.62):
        m.boule((0, 0, z), (0.026, 0.023, 0.020), brun, O, 10, 6)
    # Les grignes, en biais.
    for k in range(5):
        z = 0.02 + 0.118 * k
        for y in (0.0325, -0.0325):
            m.boule((0, y, z), (0.0105, 0.006, 0.044), mie, O, 8, 5, rot=Matrix.Rotation(0.62, 4, "Y"))
            m.boule((0.013, y * 0.97, z + 0.006), (0.0055, 0.006, 0.046), brun, O, 6, 4, rot=Matrix.Rotation(0.62, 4, "Y"))
    return m


def sac_a_main():
    """Le sac à main d'un passant en colère, au bout de sa bandoulière."""
    m = Modele()
    cuir, clair = 0x3A7A8A, 0xF2C94C
    for sx in (1, -1):
        m.tube((sx * 0.012, 0, -0.03), (sx * 0.100, 0, 0.34), 0.009, 0.009, 0x2A5562, O, 6)
    m.boule((0, 0, -0.03), (0.020, 0.014, 0.014), 0x2A5562, O, 8, 5)
    bloc(m, (0, 0, 0.435), (0.270, 0.105, 0.200), cuir, 0.022)
    bloc(m, (0, -0.012, 0.395), (0.276, 0.100, 0.085), 0x2A5562, 0.018)
    m.boule((0, -0.062, 0.425), (0.020, 0.010, 0.020), clair, O, 10, 6)
    return m


def bouteille():
    """Guignolet de contrebande : verre rouge sombre, étiquette aux deux cerises, bouchon ciré."""
    m = Modele()
    m.tube((0, 0, 0.0), (0, 0, 0.185), 0.043, 0.043, SOMBRE, O, 14)
    m.boule((0, 0, 0.185), (0.043, 0.043, 0.036), SOMBRE, O, 14, 8)
    m.tube((0, 0, 0.200), (0, 0, 0.292), 0.0185, 0.0150, SOMBRE, O, 12)
    m.tube((0, 0, 0.276), (0, 0, 0.312), 0.0205, 0.0180, ROUGE, O, 12)
    m.tube((0, 0, 0.055), (0, 0, 0.158), 0.0445, 0.0445, 0xF6EEDC, O, 16)
    for z in (0.057, 0.152):
        m.tube((0, 0, z), (0, 0, z + 0.004), 0.0452, 0.0452, 0xC8A040, O, 16)
    for y in (0.0445, -0.0445):
        for sx in (1, -1):
            m.boule((sx * 0.0125, y, 0.090), (0.0115, 0.0045, 0.0115), ROUGE, O, 8, 6)
            m.tube((sx * 0.0125, y, 0.100), (0.002, y, 0.128), 0.0020, 0.0016, VERT, O, 5)
        m.boule((0.012, y, 0.128), (0.0110, 0.0030, 0.0055), VERT, O, 8, 4)
    return m


def page(m, sx, papier):
    """Une page tournée de 12° vers le lecteur, percée d'un trou à hauteur d'œil."""
    large, haut, trou, rayon, ep = 0.335, 0.235, 0.040, 0.0225, 0.0016
    oeil = Vector((sx * 0.037, 0.118))
    tour = Matrix.Rotation(-sx * 0.21, 3, "Z")

    def pt(x, z, y):
        return m.bm.verts.new(tour @ Vector((x, y, z)))

    def face(liste, couleur):
        f = m.bm.faces.new(liste)
        for boucle in f.loops:
            boucle[m.couleur] = lin(couleur)

    x0, x1 = (0.0, large) if sx > 0 else (-large, 0.0)
    a0, a1, b0, b1 = max(oeil.x - trou, x0) if sx > 0 else oeil.x - trou, min(oeil.x + trou, x1) if sx < 0 else oeil.x + trou, oeil.y - trou, oeil.y + trou
    for y, sens in ((ep, 1), (-ep, -1)):
        def quad(xa, xb, za, zb):
            if xb - xa > 1e-4 and zb - za > 1e-4:
                p = [pt(xa, za, y), pt(xb, za, y), pt(xb, zb, y), pt(xa, zb, y)]
                face(p if sens < 0 else p[::-1], papier)
        quad(x0, x1, -haut, b0)
        quad(x0, x1, b1, haut)
        quad(x0, a0, b0, b1)
        quad(a1, x1, b0, b1)
        n = 16
        cercle, carre = [], []
        for k in range(n):
            a = 2 * math.pi * k / n
            c, s = math.cos(a), math.sin(a)
            f = 1.0 / max(abs(c), abs(s))
            cercle.append(pt(oeil.x + rayon * c, oeil.y + rayon * s, y))
            carre.append(pt(min(max(oeil.x + trou * c * f, a0), a1), oeil.y + trou * s * f, y))
        for k in range(n):
            j = (k + 1) % n
            p = [cercle[k], carre[k], carre[j], cercle[j]]
            face(p if sens < 0 else p[::-1], papier)
    # Titre, colonnes de texte et photo, des deux côtés.
    for y in (0.0022, -0.0022):
        def trait(xc, zc, lx, lz, couleur):
            bloc(m, (xc, y, zc), (lx, 0.0012, lz), couleur)

        debut = len(m.bm.verts)
        trait(sx * 0.185, 0.200, 0.250, 0.026, 0x26222E)
        trait(sx * 0.240, 0.110, 0.130, 0.100, 0x8E98AE)
        for k in range(9):
            for c in (0.085, 0.175, 0.262):
                if k < 4 and c > 0.16:
                    continue
                if k < 4 and c < 0.10:
                    continue
                trait(sx * c, 0.055 - 0.030 * (k - 3), 0.074, 0.007, 0x9A9AA2)
        m.bm.verts.ensure_lookup_table()
        for v in list(m.bm.verts)[debut:]:
            v.co = tour @ v.co


def journal():
    m = Modele()
    for sx in (1, -1):
        page(m, sx, 0xF4EFE2)
    return m


def cerise():
    """Les deux cerises qui flottent au-dessus d'un client de Tonton Griotte."""
    m = Modele()
    for sx, z in ((0.13, 0.0), (-0.12, 0.045)):
        m.boule((sx, 0, z), (0.115, 0.115, 0.108), ROUGE, O, 14, 10)
        m.boule((sx - 0.035, 0.085, z + 0.045), (0.026, 0.016, 0.030), 0xFFB8C0, O, 8, 6)
        m.boule((sx - 0.035, -0.085, z + 0.045), (0.026, 0.016, 0.030), 0xFFB8C0, O, 8, 6)
        m.tube((sx, 0, z + 0.095), (sx * 0.55, 0, z + 0.235), 0.011, 0.010, VERT, O, 6)
        m.tube((sx * 0.55, 0, z + 0.235), (0.015, 0, 0.375), 0.010, 0.012, VERT, O, 6)
    m.boule((0.105, 0, 0.385), (0.095, 0.020, 0.044), 0x6FB14F, O, 10, 6, rot=Matrix.Rotation(-0.35, 4, "Y"))
    return m


OBJETS = {"frite": frite, "frite_chef": frite_chef, "baguette": baguette, "sac_a_main": sac_a_main,
          "bouteille": bouteille, "journal_troue": journal, "cerise": cerise}

if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    dossier = args[0] if args else "modeles"
    for nom, fabrique in OBJETS.items():
        if len(args) > 1 and nom not in args[1:]:
            continue
        print(nom, exporter(fabrique(), nom, dossier), "triangles")
