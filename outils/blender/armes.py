"""Fabrique les armes (répliques de collection) que le roi peut porter, avec Blender. Export glTF.

Utilisation :  python3 outils/blender/armes.py modeles
(le dossier doit déjà contenir roi_rene.glb : la ceinture est taillée sur son armure)

Repère de chaque arme : l'origine est au creux de la main, la lame monte le long de +Z
(donc +Y dans Godot) et le tranchant regarde +X. Le fourreau a le même repère que son arme :
posés au même endroit, l'une est rangée dans l'autre. Ce sont des objets de 2026, donc en
couleurs de sommet pour le shader toon, comme tout le décor ; seul le roi est réaliste.
"""
import math
import os
import sys

import bpy
import bmesh
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from personnages import Modele, lin  # noqa: E402
from decor import bloc, exporter, peindre  # noqa: E402

O = "racine"
OR, OR_SOMBRE, ACIER, ACIER_CLAIR = 0xE8B848, 0xB07C28, 0xB9C4D8, 0xF4F8FF
CUIR, CUIR_SOMBRE = 0x7A4630, 0x4A2A20


def lame(m, sections, teintes):
    """Solide tendu entre des sections de même nombre de points ; `teintes` : une couleur par face du tour."""
    rangs = [[m.bm.verts.new(p) for p in s] for s in sections]
    n = len(teintes)
    for a, b in zip(rangs, rangs[1:]):
        for k in range(n):
            f = m.bm.faces.new((a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]))
            f.smooth = False
            for boucle in f.loops:
                boucle[m.couleur] = lin(teintes[k])
    for rang, sens in ((rangs[0], -1), (rangs[-1], 1)):
        f = m.bm.faces.new(rang if sens > 0 else rang[::-1])
        for boucle in f.loops:
            boucle[m.couleur] = lin(teintes[0])


def epee():
    """« Épée longue +1 » : la réplique du magasin de jeux, avec un dé à vingt faces pour pommeau."""
    m = Modele()
    # Lame à gouttière : six points par section, plats clairs et creux bleuté.
    sections = []
    for t in (0.0, 0.04, 0.5, 0.86, 0.94, 0.985, 1.0):
        z = 0.085 + 0.80 * t
        largeur = 0.058 - 0.018 * t if t <= 0.86 else (0.058 - 0.018 * 0.86) * (1.0 - t) / 0.14
        demi, creux, ep = max(largeur / 2, 0.0008), max(largeur / 2 * 0.38, 0.0004), 0.0058 * (1.0 - 0.5 * t) + 0.0003
        sections.append([(-demi, 0, z), (-creux, -ep, z), (creux, -ep, z), (demi, 0, z), (creux, ep, z), (-creux, ep, z)])
    lame(m, sections, [ACIER_CLAIR, ACIER, ACIER_CLAIR, ACIER_CLAIR, ACIER, ACIER_CLAIR])
    # Trois runes bleues dans la gouttière : du plastique lumineux, garanti magique par le magasin.
    for k in range(3):
        z = 0.20 + k * 0.085
        for y in (0.0062, -0.0062):
            m.boule((0, y, z), (0.0045, 0.0016, 0.017), 0x3CC8F8, O, 6, 4)
            m.boule((0.003 * (-1) ** k, y, z + 0.011), (0.007, 0.0016, 0.004), 0x3CC8F8, O, 6, 4)
    # Garde dorée aux bouts relevés, avec une pierre bleue.
    bloc(m, (0, 0, 0.078), (0.056, 0.030, 0.026), OR, 0.005)
    for sx in (1, -1):
        m.tube((sx * 0.02, 0, 0.078), (sx * 0.095, 0, 0.084), 0.0115, 0.0095, OR, O, 8)
        m.tube((sx * 0.095, 0, 0.084), (sx * 0.122, 0, 0.108), 0.0095, 0.0085, OR, O, 8)
        m.boule((sx * 0.124, 0, 0.111), (0.0145, 0.0145, 0.0145), OR, O, 10, 8)
    for y in (0.015, -0.015):
        m.boule((0, y, 0.078), (0.0095, 0.006, 0.0095), 0x3A7CF0, O, 8, 6)
    # Poignée de cuir torsadée de fil d'or.
    m.tube((0, 0, -0.092), (0, 0, 0.068), 0.0145, 0.0165, CUIR_SOMBRE, O, 10)
    for k in range(7):
        z = -0.080 + k * 0.0215
        m.tube((0, 0, z), (0, 0, z + 0.0055), 0.0172, 0.0172, OR_SOMBRE, O, 10)
    # Pommeau : un dé à vingt faces rouge serti d'or. Une face sur deux un peu plus claire.
    m.tube((0, 0, -0.104), (0, 0, -0.090), 0.0205, 0.0185, OR, O, 10)
    r = bmesh.ops.create_icosphere(m.bm, subdivisions=1, radius=0.037)
    for v in r["verts"]:
        v.co += Vector((0, 0, -0.133))
    faces = sorted({f for v in r["verts"] for f in v.link_faces}, key=lambda f: tuple(f.calc_center_median()))
    for k, f in enumerate(faces):
        f.smooth = False
        for boucle in f.loops:
            boucle[m.couleur] = lin((0xD8362E, 0xB42420, 0xEE5A44)[k % 3])
    return m


def fourreau_epee():
    m = Modele()
    m.tube((0, 0, 0.098), (0, 0, 0.885), 0.0375, 0.0215, CUIR, O, 12, 0.46)
    for z0, z1, r0, r1 in ((0.092, 0.150, 0.0405, 0.0390), (0.300, 0.322, 0.0360, 0.0355), (0.835, 0.900, 0.0258, 0.0215)):
        m.tube((0, 0, z0), (0, 0, z1), r0, r1, OR, O, 12, 0.50)
    m.boule((0, 0, 0.905), (0.0155, 0.0110, 0.0155), OR, O, 10, 8)
    # Couture du cuir et anneaux où passe la bélière.
    for k in range(9):
        m.boule((0, 0.0155 - 0.0006 * k, 0.37 + k * 0.05), (0.0030, 0.0030, 0.0110), 0xE0C08A, O, 5, 4)
        m.boule((0, -0.0155 + 0.0006 * k, 0.37 + k * 0.05), (0.0030, 0.0030, 0.0110), 0xE0C08A, O, 5, 4)
    return m


def courbe(z):
    """Décalage de la lame du katana à la hauteur z : elle fuit vers l'arrière (-X) en montant."""
    t = max(0.0, (z - 0.06) / 0.72)
    return -0.062 * t * t


def katana():
    """« Lune d'Encre » : le katana de présentation du magasin de mangas, breloque de chat comprise."""
    m = Modele()
    sections, n = [], 18
    for k in range(n + 1):
        t = k / n
        z = 0.085 + 0.70 * t
        largeur = 0.034 - 0.006 * t
        dos = courbe(z) - largeur / 2
        # La pointe : le tranchant rejoint le dos sur les derniers centimètres.
        fil = courbe(z) + largeur / 2 if t < 0.93 else dos + largeur * max(0.02, (1.0 - t) / 0.07)
        trempe = dos + (fil - dos) * (0.60 + 0.09 * math.sin(k * 2.2))
        arete = dos + (fil - dos) * 0.30
        ep = 0.0046 * (1.0 - 0.35 * t) * (1.0 if t < 0.93 else max(0.08, (1.0 - t) / 0.07))
        sections.append([(dos, -ep * 0.7, z), (arete, -ep, z), (trempe, -ep * 0.72, z), (fil, 0, z),
                         (trempe, ep * 0.72, z), (arete, ep, z), (dos, ep * 0.7, z)])
    # Le fil trempé, plus clair, ondule le long de la lame.
    lame(m, sections, [ACIER, 0x93A0BA, ACIER_CLAIR, ACIER_CLAIR, 0x93A0BA, ACIER, ACIER])
    # Collier, garde ronde ajourée, virole.
    m.tube((0, 0, 0.066), (0, 0, 0.100), 0.0205, 0.0185, OR, O, 10, 0.52)
    m.tube((0, 0, 0.0555), (0, 0, 0.0635), 0.0430, 0.0430, 0x2E2A38, O, 20, 0.92)
    m.tube((0, 0, 0.0570), (0, 0, 0.0620), 0.0465, 0.0465, OR, O, 20, 0.92)
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2
        for z in (0.0550, 0.0640):
            m.boule((0.027 * math.cos(a), 0.025 * math.sin(a), z), (0.0065, 0.0065, 0.0012), OR, O, 8, 4)
    m.tube((0, 0, 0.040), (0, 0, 0.0555), 0.0190, 0.0200, OR_SOMBRE, O, 10, 0.74)
    # Poignée tressée : tresse noire, losanges roses de chaque côté.
    m.tube((0.004, 0, -0.185), (0, 0, 0.041), 0.0170, 0.0178, 0x24202E, O, 10, 0.74)
    for k in range(9):
        z = -0.170 + k * 0.0245
        for y in (0.0126, -0.0126):
            losange = Matrix.Rotation(math.pi / 4, 4, "Y")
            m.boule((0.003 * (1 - k / 8), y, z), (0.0068, 0.0022, 0.0068), 0xF07CA8, O, 4, 4, rot=losange)
    m.tube((0.0045, 0, -0.200), (0.004, 0, -0.183), 0.0165, 0.0190, OR, O, 10, 0.78)
    m.boule((0.0045, 0, -0.200), (0.0165, 0.0128, 0.0070), OR, O, 10, 6)
    # La breloque : une tête de chat blanche au bout de son cordon.
    m.tube((0.006, 0, -0.204), (0.030, 0, -0.232), 0.0022, 0.0022, 0xE0403C, O, 5)
    m.boule((0.036, 0, -0.246), (0.0175, 0.0125, 0.0150), 0xFFFFFF, O, 10, 8)
    for sx in (1, -1):
        m.tube((0.036 + sx * 0.0100, 0, -0.237), (0.036 + sx * 0.0135, 0, -0.222), 0.0068, 0.0, 0xF07CA8, O, 5)
        for y in (0.0115, -0.0115):
            m.boule((0.036 + sx * 0.0062, y, -0.245), (0.0020, 0.0014, 0.0030), 0x1E1A22, O, 5, 4)
    return m


def fourreau_katana():
    m = Modele()
    laque, n = 0x221C30, 12
    for k in range(n):
        z0, z1 = 0.098 + 0.70 * k / n, 0.098 + 0.70 * (k + 1) / n
        a, b = Vector((courbe(z0), 0, z0)), Vector((courbe(z1), 0, z1))
        m.tube(a, b + (b - a) * 0.04, 0.0262 - 0.0042 * k / n, 0.0262 - 0.0042 * (k + 1) / n, laque, O, 12, 0.62)
    m.tube((courbe(0.098), 0, 0.094), (courbe(0.120), 0, 0.120), 0.0285, 0.0280, OR, O, 12, 0.64)
    z = 0.800
    m.tube((courbe(z - 0.045), 0, z - 0.045), (courbe(z), 0, z), 0.0245, 0.0238, OR, O, 12, 0.64)
    m.boule((courbe(z), 0, z), (0.0238, 0.0150, 0.0110), OR, O, 12, 6)
    # Cordon rouge noué, et pétales de cerisier semés sur la laque.
    for k in range(3):
        m.tube((courbe(0.17), 0, 0.165 + k * 0.011), (courbe(0.17), 0, 0.174 + k * 0.011), 0.0285, 0.0285, 0xD83A3A, O, 12, 0.66)
    for sy in (1, -1):
        m.tube((courbe(0.18), sy * 0.018, 0.180), (courbe(0.18) + 0.020, sy * 0.030, 0.090), 0.0042, 0.0034, 0xD83A3A, O, 6)
        m.boule((courbe(0.18) + 0.021, sy * 0.030, 0.084), (0.0062, 0.0062, 0.0110), 0xF2C94C, O, 8, 6)
        for k, (dx, h) in enumerate(((0.004, 0.27), (-0.006, 0.36), (0.007, 0.43), (-0.004, 0.55), (0.005, 0.66))):
            for j in range(5):
                a = 2 * math.pi * j / 5 + k
                m.boule((courbe(h) + dx + 0.0058 * math.cos(a), sy * (0.0157 - 0.0016 * k * 0.6), h + 0.0058 * math.sin(a)),
                        (0.0042, 0.0014, 0.0042), 0xF6A8C4, O, 6, 4)
    return m


# Le bassin du roi : les objets portés à la hanche sont donnés dans le repère de cet os.
HANCHES = 1.024


def ceinture(modele_du_roi):
    """Ceinturon taillé sur l'armure du roi : le tour de taille est mesuré sur son maillage."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=modele_du_roi)
    corps = max((o for o in bpy.data.objects if o.type == "MESH"), key=lambda o: len(o.data.vertices))
    points = [corps.matrix_world @ v.co for v in corps.data.vertices]
    haut, demi, n = 1.075, 0.026, 40
    tour = [0.0] * n
    for p in points:
        if abs(p.z - haut) < demi + 0.012 and abs(p.x) < 0.30:
            a = math.atan2(p.y, p.x) % (2 * math.pi)
            for dk in (-1, 0, 1):
                k = (round(a / (2 * math.pi) * n) + dk) % n
                tour[k] = max(tour[k], p.xy.length)
    # Un tour lissé, un peu plus grand que l'armure.
    for _ in range(2):
        tour = [max(tour[k], (tour[k - 1] + tour[(k + 1) % n]) / 2) for k in range(n)]
    m = Modele()

    def anneau(rayon_en_plus, z0, z1, couleur):
        rangs = []
        for z, dr in ((z0, 0.0), (z0, rayon_en_plus), (z1, rayon_en_plus), (z1, 0.0)):
            rangs.append([m.bm.verts.new(((tour[k] + 0.004 + dr) * math.cos(2 * math.pi * k / n),
                                          (tour[k] + 0.004 + dr) * math.sin(2 * math.pi * k / n), z - HANCHES)) for k in range(n)])
        for a, b in zip(rangs, rangs[1:]):
            for k in range(n):
                f = m.bm.faces.new((a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]))
                f.smooth = True
                for boucle in f.loops:
                    boucle[m.couleur] = lin(couleur)

    anneau(0.009, haut - 0.024, haut + 0.024, CUIR)
    anneau(0.011, haut - 0.026, haut - 0.020, 0xD0A060)
    anneau(0.011, haut + 0.020, haut + 0.026, 0xD0A060)
    # Boucle dorée devant (le roi regarde -Y dans Blender).
    y = -(tour[int(n * 0.75)] + 0.014)
    for dx, dz, lx, lz in ((0, 0.030, 0.076, 0.010), (0, -0.030, 0.076, 0.010), (0.034, 0, 0.010, 0.068), (-0.034, 0, 0.010, 0.068), (0.004, 0, 0.060, 0.008)):
        bloc(m, (dx, y, haut + dz - HANCHES), (lx, 0.012, lz), OR, 0.003)
    # Bélière : la patte de cuir qui tient le fourreau, à gauche du roi (+X).
    x = tour[0] + 0.012
    bloc(m, (x + 0.004, -0.030, haut - 0.045 - HANCHES), (0.012, 0.046, 0.075), CUIR_SOMBRE, 0.004)
    m.boule((x + 0.012, -0.030, haut - 0.030 - HANCHES), (0.006, 0.010, 0.010), OR, O, 8, 6)
    print("tour de taille : gauche %.3f m, devant %.3f m" % (tour[0], -y))
    return m


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    dossier = args[0] if args else "modeles"
    for nom, fabrique in (("arme_epee", epee), ("arme_epee_fourreau", fourreau_epee), ("arme_katana", katana),
                          ("arme_katana_fourreau", fourreau_katana),
                          ("arme_ceinture", lambda: ceinture(os.path.join(dossier, "roi_rene.glb")))):
        print(nom, exporter(fabrique(), nom, dossier), "triangles")
