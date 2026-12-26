"""Fabrique Pixel (P-49), le pigeon : ancien stagiaire de la mairie, borgne, grande gueule.

Utilisation :  python3 outils/blender/pnj.py modeles
(les humains de l'histoire sont dans personnages.py)

Pas de squelette : ses morceaux sont des objets à part, chacun posé sur son articulation (tête, bec, paupière,
sourcil, ailes, queue). scripts/pigeon.gd les fait bouger.
Le bec regarde +Y dans Blender, donc -Z dans Godot. Couleurs de sommet, style anime.
"""
import math
import os
import sys

import bpy
import bmesh
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from corps import Modele, courbe, entre, lin  # noqa: E402

GRIS, CLAIR, ARDOISE, NUIT = 0x9AA6BE, 0xC6CEDD, 0x69748F, 0x39415A
VERT, VIOLET, BLANC, ENCRE = 0x3E9A7A, 0x8A5AB8, 0xF6F5F2, 0x1E1A26
ORANGE, PATTE, ROSE = 0xF2A233, 0xE8764A, 0x9C2C3C

# Où s'articule chaque morceau : (parent, point).
ARTICULATIONS = {
    "corps": (None, (0, 0, 0)),
    "tete": ("corps", (0, 0.112, 0.345)),
    "bec": ("tete", (0, 0.200, 0.398)),
    "paupiere": ("tete", None),          # posées sur l'œil, voir oeil()
    "sourcil": ("tete", None),
    "aile_G": ("corps", (0.108, 0.060, 0.262)),
    "aile_D": ("corps", (-0.108, 0.060, 0.262)),
    "queue": ("corps", (0, -0.135, 0.200)),
}


def coque(m, tranches, segs=18, couleur=None, bouts=True):
    """Un volume lisse le long d'un chemin dans le plan du bec. tranches : [(y, z, demi-largeur, demi-hauteur, couleur)] ;
    `couleur(i, angle, teinte)` peut changer la teinte d'une face (angle 0 : le dessus)."""
    centres = [Vector((0, t[0], t[1])) for t in tranches]
    anneaux = []
    for i, t in enumerate(tranches):
        d = (centres[min(i + 1, len(centres) - 1)] - centres[max(i - 1, 0)]).normalized()
        haut = Vector((0, -d.z, d.y))
        anneaux.append([m.bm.verts.new(centres[i] + Vector((1, 0, 0)) * t[2] * math.sin(math.tau * k / segs) + haut * t[3] * math.cos(math.tau * k / segs)) for k in range(segs)])
    faces = []
    for i in range(len(anneaux) - 1):
        for k in range(segs):
            f = m.bm.faces.new((anneaux[i][k], anneaux[i][(k + 1) % segs], anneaux[i + 1][(k + 1) % segs], anneaux[i + 1][k]))
            faces.append((f, i, math.tau * (k + 0.5) / segs))
    if bouts:
        faces.append((m.bm.faces.new(anneaux[0][::-1]), 0, math.pi))
        faces.append((m.bm.faces.new(anneaux[-1]), len(tranches) - 1, 0.0))
    for f, i, a in faces:
        f.smooth = True
        teinte = tranches[i][4]
        if couleur:
            teinte = couleur(i, math.pi - abs(a - math.pi), teinte)
        for l in f.loops:
            l[m.couleur] = lin(teinte)
    bmesh.ops.recalc_face_normals(m.bm, faces=[f for f, _, _ in faces])


def pave(m, centre, demi, couleur, rot=None):
    r = bmesh.ops.create_cube(m.bm, size=2.0)
    m._finir(r["verts"], couleur, "racine", Matrix.Translation(Vector(centre)) @ (rot or Matrix.Identity(4)) @ Matrix.Diagonal((demi[0], demi[1], demi[2], 1.0)))
    for f in {f for v in r["verts"] for f in v.link_faces}:
        f.smooth = False


def plume(m, a, b, large, epais, couleur, penche=0.0, segs=8):
    """Une plume plate, arrondie au bout, de a vers b."""
    a, b = Vector(a), Vector(b)
    axe = (b - a).normalized()
    cote = axe.cross(Vector((0, 0, 1))).normalized()
    cote = Matrix.Rotation(penche, 3, axe) @ cote
    dessus = cote.cross(axe).normalized()
    rot = Matrix((cote, axe, dessus)).transposed().to_4x4()
    m.boule((a + b) / 2, (large, (b - a).length * 0.5, epais), couleur, "racine", segs, 6, rot=rot)


def corps(badge=True):
    m = Modele()
    o = "racine"

    def robe(i, a, teinte):
        # Le ventre clair, le dos ardoise : le dessin d'un pigeon biset.
        return CLAIR if a > 1.95 and 2 <= i <= 6 else teinte

    points = [(-0.165, 0.197, 0.030, 0.020), (-0.125, 0.197, 0.066, 0.050), (-0.070, 0.193, 0.104, 0.092), (-0.010, 0.190, 0.126, 0.120),
              (0.045, 0.200, 0.133, 0.130), (0.090, 0.226, 0.122, 0.120), (0.117, 0.262, 0.098, 0.096), (0.120, 0.300, 0.078, 0.076), (0.114, 0.335, 0.068, 0.068), (0.112, 0.362, 0.062, 0.062)]
    teintes = [ARDOISE, ARDOISE, GRIS, GRIS, GRIS, GRIS, VIOLET, VERT, VERT, VERT]
    tranches = []
    fins = 2
    for i in range((len(points) - 1) * fins + 1):
        t = i / float((len(points) - 1) * fins)
        p = courbe([Vector((q[0], q[1], q[2])) for q in points], t)
        h = courbe([Vector((q[3], 0, 0)) for q in points], t)
        tranches.append((p[0], p[1], p[2], h[0], teintes[min(len(teintes) - 1, int(i / fins + 0.5))]))
    # Le collier irisé : des écailles vertes et violettes en dents de scie.
    coque(m, tranches, 20, lambda i, a, c: robe(i / fins, a, c) if i < 11 else (VIOLET if (int(a * 20 / math.tau + i) % 3 == 0) else c))
    # Les pattes : cuisses en culotte de plumes, écailles, trois doigts devant et un derrière.
    for sx in (1, -1):
        m.boule((sx * 0.052, -0.005, 0.105), (0.036, 0.042, 0.046), GRIS, o, 10, 7)
        m.tube((sx * 0.052, -0.002, 0.085), (sx * 0.054, 0.006, 0.016), 0.0125, 0.0115, PATTE, o, 8)
        for k in range(3):
            m.boule((sx * 0.053, 0.001 + 0.002 * k, 0.066 - 0.016 * k), (0.0145, 0.0145, 0.0035), 0xC85A36, o, 8, 4)
        for a, long in ((-0.55, 0.052), (0.0, 0.064), (0.55, 0.052)):
            bout = (sx * 0.054 + long * math.sin(a), 0.006 + long * math.cos(a), 0.009)
            m.tube((sx * 0.054, 0.006, 0.013), bout, 0.0105, 0.0075, PATTE, o, 6)
            m.tube(bout, (bout[0] + 0.014 * math.sin(a), bout[1] + 0.014 * math.cos(a), 0.003), 0.0062, 0.0008, ENCRE, o, 5)
        m.tube((sx * 0.054, 0.006, 0.013), (sx * 0.054, -0.032, 0.008), 0.0095, 0.005, PATTE, o, 6)
    if not badge:
        return m
    # Son badge de stagiaire, jamais rendu : le cordon bleu autour du cou, la carte sur le jabot.
    tour = []
    for k in range(21):
        a = math.tau * k / 20.0
        bas = max(0.0, math.cos(a)) ** 1.6
        tour.append(Vector((math.sin(a) * (0.088 + 0.012 * bas), 0.112 + math.cos(a) * 0.088 + 0.028 * bas, 0.318 - 0.075 * bas)))
    for a, b in zip(tour, tour[1:]):
        m.tube(a, b, 0.0062, 0.0062, 0x3E6FD0, o, 5)
    incline = Matrix.Rotation(math.radians(-14), 4, "X")
    pave(m, (0, 0.2215, 0.196), (0.033, 0.0035, 0.040), BLANC, incline)
    pave(m, (0, 0.2240, 0.223), (0.033, 0.0035, 0.011), 0x3E6FD0, incline)
    pave(m, (-0.0155, 0.2250, 0.194), (0.0115, 0.0028, 0.0135), 0x9AA6BE, incline)
    for k in range(3):
        pave(m, (0.0125, 0.2245 - 0.0025 * k, 0.203 - 0.010 * k), (0.0135, 0.0028, 0.0022), 0x55607A, incline)
    return m


CENTRE_TETE = Vector((0, 0.122, 0.418))
RAYONS_TETE = Vector((0.094, 0.098, 0.090))


def sur_la_tete(az, el, saut=1.0):
    """Point et direction sur la tête ; az : 0 devant, positif vers +X ; el : hauteur (degrés)."""
    a, e = math.radians(az), math.radians(el)
    n = Vector((math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)))
    p = Vector((n.x * RAYONS_TETE.x, n.y * RAYONS_TETE.y, n.z * RAYONS_TETE.z)) * saut
    normale = Vector((n.x / RAYONS_TETE.x, n.y / RAYONS_TETE.y, n.z / RAYONS_TETE.z)).normalized()
    return CENTRE_TETE + p, normale


def face_a(normale):
    """Repère collé à la tête : x en travers, y vers le dehors, z vers le haut."""
    x = normale.cross(Vector((0, 0, 1))).normalized()
    z = x.cross(normale).normalized()
    return Matrix((x, normale, z)).transposed().to_4x4()


OEIL_P, OEIL_N = sur_la_tete(44, 6, 0.985)
OEIL_R = face_a(OEIL_N)
OEIL = (0.043, 0.050)          # demi-largeur, demi-hauteur


def yeux(m, cote):
    """Un grand œil : blanc, iris orange cerné, pupille, deux reflets."""
    ici, n = sur_la_tete(44 * cote, 6, 0.985)
    r = face_a(n)
    for avance, l, h, dx, dz, teinte in ((0.0, 1.0, 1.0, 0, 0, BLANC), (0.0045, 0.74, 0.78, 0.06, -0.02, 0x9C3E12), (0.0062, 0.65, 0.69, 0.06, -0.02, 0xF08A2E),
                                          (0.0080, 0.36, 0.46, 0.06, 0.0, ENCRE), (0.0098, 0.17, 0.17, 0.26, 0.30, 0xFFFFFF), (0.0098, 0.09, 0.09, -0.12, -0.30, 0xFFFFFF)):
        p = ici + r.to_3x3() @ Vector((dx * OEIL[0] * cote, avance, dz * OEIL[1]))
        m.boule(p, (OEIL[0] * l, 0.0125, OEIL[1] * h), teinte, "racine", 20, 10, rot=r)
    m.boule(ici - n * 0.0035, (OEIL[0] * 1.13, 0.0125, OEIL[1] * 1.12), ENCRE, "racine", 20, 8, rot=r)


def tete(bandeau=True):
    m = Modele()
    o = "racine"
    m.boule(CENTRE_TETE, RAYONS_TETE, GRIS, o, 22, 15)
    # Les joues et la gorge, plus claires.
    m.boule(CENTRE_TETE + Vector((0, 0.030, -0.030)), (0.076, 0.070, 0.058), CLAIR, o, 16, 10)
    # Le bec du haut, un peu crochu, et sa cire blanche.
    coque(m, [(0.196, 0.412, 0.034, 0.018, ORANGE), (0.222, 0.413, 0.029, 0.017, ORANGE), (0.250, 0.408, 0.021, 0.014, ORANGE), (0.276, 0.397, 0.012, 0.010, ORANGE), (0.290, 0.385, 0.004, 0.005, 0xC87A1E)], 12)
    for sx in (1, -1):
        m.boule((sx * 0.012, 0.214, 0.428), (0.015, 0.018, 0.011), BLANC, o, 10, 7)
        m.boule((sx * 0.015, 0.228, 0.427), (0.0045, 0.005, 0.0035), ENCRE, o, 6, 4)
    m.boule((0, 0.205, 0.402), (0.025, 0.022, 0.012), ROSE, o, 10, 6)       # le fond du bec
    yeux(m, 1)
    if bandeau:
        # Le bandeau de pirate sur l'autre œil, et sa sangle en biais.
        p, n = sur_la_tete(-44, 6, 0.99)
        m.boule(p, (0.041, 0.014, 0.043), ENCRE, o, 16, 8, rot=face_a(n))
        m.boule(CENTRE_TETE, (0.0965, 0.1005, 0.011), ENCRE, o, 24, 6, rot=Matrix.Rotation(math.radians(20), 4, "Y") @ Matrix.Translation(Vector((0, 0, 0.0))))
    else:
        yeux(m, -1)
    # La crête ébouriffée.
    for k, (dx, long) in enumerate(((-0.030, 0.050), (0.0, 0.070), (0.028, 0.054))):
        racine = CENTRE_TETE + Vector((dx * 0.6, -0.018, 0.078))
        plume(m, racine, racine + Vector((dx * 1.3, -0.040 - 0.006 * k, long)), 0.013, 0.006, ARDOISE if k == 1 else GRIS)
    return m


def bec():
    m = Modele()
    coque(m, [(0.192, 0.394, 0.028, 0.008, ORANGE), (0.220, 0.393, 0.023, 0.009, 0xE08F28), (0.248, 0.390, 0.014, 0.007, 0xE08F28), (0.264, 0.387, 0.004, 0.003, 0xC87A1E)], 10)
    m.boule((0, 0.222, 0.4000), (0.013, 0.026, 0.0035), 0xD8566A, "racine", 8, 5)      # la langue
    return m


def paupiere(couleur=0x7F8BA8):
    """Une lame couleur de plumes, accrochée en haut de l'œil : le jeu la déroule vers le bas."""
    m = Modele()
    m.boule(OEIL_P + OEIL_N * 0.0070, (OEIL[0] * 1.06, 0.0170, OEIL[1] * 1.05), couleur, "racine", 20, 12, rot=OEIL_R)
    return m


def sourcil():
    m = Modele()
    for k in range(3):
        t = k - 1.0
        a = OEIL_P + OEIL_R.to_3x3() @ Vector((-0.040 + 0.010 * k, 0.001 - 0.002 * k, OEIL[1] * 1.10 + 0.006 * k))
        b = OEIL_P + OEIL_R.to_3x3() @ Vector((0.036 + 0.008 * t, 0.000 - 0.002 * k, OEIL[1] * 1.12 + 0.008 * k))
        plume(m, a, b, 0.0100, 0.0100, NUIT)
    return m


def aile(sx):
    """Repliée le long du corps : l'épaule ronde, deux barres sombres, les rémiges qui se croisent sur la queue."""
    m = Modele()
    o = "racine"
    dedans = Matrix.Rotation(sx * 0.16, 4, "Z") @ Matrix.Rotation(0.30, 4, "X")
    m.boule((sx * 0.120, 0.000, 0.222), (0.021, 0.098, 0.072), GRIS, o, 14, 10, rot=dedans)
    for k in range(4):
        z = 0.262 - 0.026 * k
        plume(m, (sx * (0.124 - 0.002 * k), -0.030, z - 0.004), (sx * (0.094 - 0.004 * k), -0.150 - 0.010 * k, z - 0.044 + 0.004 * k), 0.022, 0.0085, NUIT if k in (1, 2) else ARDOISE, math.pi / 2)
    for k in range(3):
        plume(m, (sx * 0.112, -0.090, 0.224 - 0.020 * k), (sx * (0.046 + 0.010 * k), -0.262 + 0.022 * k, 0.176 - 0.010 * k), 0.017, 0.0075, NUIT, math.pi / 2)
    return m


def queue():
    m = Modele()
    for k in range(5):
        a = math.radians(-24 + 12 * k)
        z = 0.186 - 0.004 * abs(k - 2)
        bout = Vector((0.150 * math.sin(a), -0.135 - 0.150 * math.cos(a), z - 0.030))
        plume(m, (0.012 * (k - 2), -0.120, z), bout, 0.022, 0.0065, ARDOISE)
        d = (bout - Vector((0, -0.135, z))).normalized()
        plume(m, bout - d * 0.040, bout + d * 0.004, 0.0215, 0.0072, NUIT)
    return m


def assembler(morceaux, articulations):
    """Pose chaque morceau sur son articulation, dans la scène. Rend le nombre de triangles."""
    articulations = dict(articulations)
    haut = OEIL_P + OEIL_R.to_3x3() @ Vector((0, 0.0045, OEIL[1] * 1.05))
    articulations["paupiere"] = ("tete", tuple(haut))
    articulations["sourcil"] = ("tete", tuple(OEIL_P + OEIL_R.to_3x3() @ Vector((0, 0.004, OEIL[1] * 1.14))))
    objets, total = {}, 0
    for nom, (parent, point) in articulations.items():
        m = morceaux[nom]
        # La paupière et le sourcil bougent dans le repère de l'œil, les autres dans celui du monde.
        repere = Matrix.Translation(Vector(point)) @ (OEIL_R if nom in ("paupiere", "sourcil") else Matrix.Identity(4))
        maillage = bpy.data.meshes.new(nom)
        bmesh.ops.triangulate(m.bm, faces=m.bm.faces)
        m.bm.transform(repere.inverted())
        m.bm.to_mesh(maillage)
        m.bm.free()
        maillage.color_attributes.active_color = maillage.color_attributes["Col"]
        objet = bpy.data.objects.new(nom, maillage)
        bpy.context.scene.collection.objects.link(objet)
        objets[nom] = (objet, repere)
        if parent:
            objet.parent = objets[parent][0]
            objet.matrix_local = objets[parent][1].inverted() @ repere
        total += len(maillage.polygons)
    return total


def exporter(dossier):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    morceaux = {"corps": corps(), "tete": tete(), "bec": bec(), "paupiere": paupiere(), "sourcil": sourcil(), "aile_G": aile(1), "aile_D": aile(-1), "queue": queue()}
    total = assembler(morceaux, ARTICULATIONS)
    bpy.context.view_layer.update()
    bpy.ops.export_scene.gltf(filepath=f"{dossier}/pixel.glb", export_format="GLB", export_yup=True, export_animations=False, export_vertex_color="ACTIVE",
                              export_active_vertex_color_when_no_material=True, export_materials="NONE", export_normals=True, export_texcoords=False)
    return total


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    print("pixel", exporter(args[0] if args else "modeles"), "triangles")
