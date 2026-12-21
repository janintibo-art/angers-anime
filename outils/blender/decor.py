"""Fabrique le décor modelé avec Blender : arbres, voitures, tram. Export glTF.

Utilisation :  python3 outils/blender/decor.py modeles
(ou, avec Blender installé :  blender -b -P outils/blender/decor.py -- modeles)

Conventions lues par le jeu (scripts/modeles.gd) :
- couleurs de sommet ; le blanc pur (feuillage, carrosserie) est teinté par le jeu ;
- le magenta pur marque la bande de couleur de la ligne de tram ;
- l'avant des véhicules regarde +Y dans Blender, donc -Z dans Godot ;
- sur les arbres, tout ce qui dépasse 2,2 m bouge avec le vent.
"""
import math
import os
import sys

import bpy
import bmesh
from mathutils import Matrix, Vector, noise

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from personnages import Modele, lin  # noqa: E402

BLANC, MAGENTA = 0xFFFFFF, 0xFF00FF
VITRE, NOIR, GRIS = 0x2B3A52, 0x1E1F26, 0xB8BCC6


def peindre(m, sommets, couleur, lisse=True, ombre=None):
    """Colore les faces des sommets donnés ; `ombre` (zmin, zmax, bas) assombrit le dessous."""
    c = lin(couleur)
    faces = set()
    for v in sommets:
        faces.update(v.link_faces)
    for f in faces:
        f.smooth = lisse
        for l in f.loops:
            if ombre:
                k = max(0.0, min(1.0, (l.vert.co.z - ombre[0]) / max(ombre[1] - ombre[0], 0.01)))
                t = ombre[2] + (1.0 - ombre[2]) * k
                l[m.couleur] = (c[0] * t, c[1] * t, c[2] * t, 1.0)
            else:
                l[m.couleur] = c


def touffe(m, centre, rayons, graine, finesse=2, relief=0.16):
    """Masse de feuillage : icosphère bosselée, plus sombre en dessous."""
    r = bmesh.ops.create_icosphere(m.bm, subdivisions=finesse, radius=1.0)
    c = Vector(centre)
    for v in r["verts"]:
        d = v.co.normalized()
        bosse = 1.0 + relief * noise.noise(d * 2.3 + Vector((graine * 3.1, graine * 1.7, graine * 0.9)))
        v.co = c + Vector((d.x * rayons[0], d.y * rayons[1], d.z * rayons[2])) * bosse
    peindre(m, r["verts"], BLANC, True, (centre[2] - rayons[2], centre[2] + rayons[2] * 0.4, 0.80))


def tronc(m, points, rayons, couleur, segs=7):
    for k in range(len(points) - 1):
        m.tube(points[k], points[k + 1], rayons[k], rayons[k + 1], couleur, "racine", segs)


def arbre(espece, detail):
    m = Modele()
    f = 3 if detail else 2
    g = 2
    if espece == "tilleul":
        ecorce = 0x8A6A4E
        tronc(m, [(0, 0, 0), (0, 0, 0.35), (0.03, 0, 1.5), (0, 0.02, 2.7)], [0.34, 0.22, 0.18, 0.15], ecorce)
        if detail:
            m.tube((0, 0.02, 2.2), (0.9, 0.4, 3.3), 0.09, 0.05, ecorce, "racine", 5)
            m.tube((0, 0.02, 2.3), (-0.8, -0.5, 3.3), 0.09, 0.05, ecorce, "racine", 5)
        touffe(m, (0, 0, 3.7), (1.95, 1.95, 1.6), 1, f)
        touffe(m, (0.95, 0.5, 3.05), (1.3, 1.3, 1.05), 2, g)
        touffe(m, (-0.85, -0.6, 3.1), (1.3, 1.3, 1.1), 3, g)
        touffe(m, (0.1, 0.1, 4.8), (1.2, 1.2, 0.95), 4, g)
        if detail:
            touffe(m, (-0.7, 0.9, 3.5), (1.05, 1.05, 0.9), 5, g)
            touffe(m, (0.6, -0.95, 3.6), (1.0, 1.0, 0.85), 6, g)
    elif espece == "platane":
        ecorce = 0xC9BFA0
        tronc(m, [(0, 0, 0), (0, 0, 0.4), (0.05, 0, 2.6), (0, 0.05, 5.4)], [0.44, 0.30, 0.25, 0.17], ecorce, 8)
        for k, (dx, dy, dz) in enumerate([(1.7, 0.8, 6.5), (-1.6, -1.0, 6.7), (-0.4, 1.3, 7.0), (0.5, -1.4, 6.3)][: 4 if detail else 2]):
            m.tube((0, 0.03, 4.3 + 0.25 * k), (dx, dy, dz), 0.12, 0.05, ecorce, "racine", 5)
        if detail:
            # Plaques d'écorce claire, typiques du platane.
            for k in range(5):
                a = k * 2.4
                m.boule((0.25 * math.cos(a), 0.25 * math.sin(a), 0.9 + k * 0.75), (0.09, 0.09, 0.22), 0xE6E0C8, "racine", 6, 4)
        touffe(m, (0, 0, 7.3), (2.9, 2.9, 1.85), 11, f)
        touffe(m, (1.7, 0.8, 6.5), (1.85, 1.85, 1.3), 12, g)
        touffe(m, (-1.6, -1.0, 6.7), (1.95, 1.95, 1.4), 13, g)
        touffe(m, (-0.3, 0.6, 8.6), (1.7, 1.7, 1.15), 14, g)
        if detail:
            touffe(m, (-0.4, 1.9, 6.6), (1.5, 1.5, 1.1), 15, g)
            touffe(m, (0.5, -1.9, 6.4), (1.5, 1.5, 1.1), 16, g)
    else:
        ecorce = 0x7A5A40
        tronc(m, [(0, 0, 0), (0, 0, 0.3), (0, 0, 1.6)], [0.26, 0.17, 0.13], ecorce, 6)
        etages = 6 if detail else 4
        for k in range(etages):
            t = k / (etages - 1)
            z0 = 1.25 + t * 4.3
            rayon = 1.85 - t * 1.35
            hauteur = 1.75 - t * 0.5
            segs = 10 if detail else 8
            r = bmesh.ops.create_cone(m.bm, cap_ends=True, cap_tris=True, segments=segs, radius1=rayon, radius2=0.03, depth=hauteur)
            for v in r["verts"]:
                v.co.z += z0 + hauteur / 2
                if v.co.z < z0 + 0.01 and v.co.xy.length > 0.1:
                    i = round(math.atan2(v.co.y, v.co.x) / (2 * math.pi / segs))
                    if (i + k) % 2 == 0:
                        v.co.xy *= 1.14
                        v.co.z -= 0.28
            peindre(m, r["verts"], BLANC, True, (z0 - 0.3, z0 + hauteur * 0.6, 0.74))
    return m


def bloc(m, centre, taille, couleur, arrondi=0.0, deformer=None, lisse=False, segments=1):
    """Boîte, déformée par `deformer(co)` puis arrondie par un chanfrein."""
    r = bmesh.ops.create_cube(m.bm, size=1.0)
    sommets = r["verts"]
    for v in sommets:
        v.co = Vector((v.co.x * taille[0], v.co.y * taille[1], v.co.z * taille[2]))
        if deformer:
            deformer(v.co)
        v.co += Vector(centre)
    if arrondi > 0.0:
        aretes = set()
        for v in sommets:
            aretes.update(v.link_edges)
        res = bmesh.ops.bevel(m.bm, geom=list(aretes), offset=arrondi, segments=segments, profile=0.5, affect="EDGES")
        sommets = list({v for f in res["faces"] for v in f.verts} | {v for v in sommets if v.is_valid})
        faces = set()
        for v in sommets:
            faces.update(v.link_faces)
        sommets = list({v for f in faces for v in f.verts})
    peindre(m, sommets, couleur, lisse or arrondi > 0.0)
    return sommets


def roue(m, x, y, rayon=0.33, largeur=0.22):
    sx = 1.0 if x > 0 else -1.0
    rot = Matrix.Rotation(math.pi / 2, 4, "Y")
    r = bmesh.ops.create_cone(m.bm, cap_ends=True, cap_tris=True, segments=14, radius1=rayon, radius2=rayon, depth=largeur)
    for v in r["verts"]:
        v.co = rot @ v.co + Vector((x, y, rayon))
    peindre(m, r["verts"], NOIR, False)
    r = bmesh.ops.create_cone(m.bm, cap_ends=True, cap_tris=True, segments=10, radius1=rayon * 0.58, radius2=rayon * 0.5, depth=0.05)
    for v in r["verts"]:
        v.co = rot @ v.co + Vector((x + sx * (largeur / 2 + 0.01), y, rayon))
    peindre(m, r["verts"], GRIS, False)


def voiture(genre):
    m = Modele()
    p = {
        "citadine": dict(L=3.75, caisse=0.56, cab_y=-0.30, cab_l=2.25, cab_h=0.56, av=0.55, ar=0.22, larg=1.70),
        "berline": dict(L=4.45, caisse=0.54, cab_y=-0.20, cab_l=2.30, cab_h=0.52, av=0.60, ar=0.55, larg=1.76),
        "utilitaire": dict(L=4.70, caisse=0.78, cab_y=-0.55, cab_l=3.45, cab_h=0.82, av=0.50, ar=0.04, larg=1.84),
    }[genre]
    L, larg, hc = p["L"], p["larg"], p["caisse"]
    z_caisse = 0.30 + hc / 2
    haut_caisse = 0.30 + hc

    def nez(co):
        # Capot plongeant et arrière légèrement rentré.
        if co.y > 0 and co.z > 0:
            co.z -= 0.07
        if co.z < 0:
            co.x *= 0.96

    bloc(m, (0, 0, z_caisse), (larg, L, hc), BLANC, 0.09, nez, segments=2)
    bloc(m, (0, 0, 0.27), (larg - 0.1, L - 0.25, 0.16), NOIR)
    cab_h, cy, cl = p["cab_h"], p["cab_y"], p["cab_l"]

    def serre(co):
        if co.z > 0:
            co.x *= 0.84
            co.y += -p["av"] if co.y > 0 else p["ar"]

    vitre_fourgon = genre == "utilitaire"
    bloc(m, (0, cy, haut_caisse + cab_h / 2 - 0.03), (larg - 0.14, cl, cab_h), VITRE, 0.05, serre, segments=2)
    # Toit et montants de la couleur de la carrosserie.
    l_toit = cl - p["av"] - p["ar"]
    y_toit = cy + (p["ar"] - p["av"]) / 2
    bloc(m, (0, y_toit, haut_caisse + cab_h - 0.02), ((larg - 0.14) * 0.86, l_toit + 0.04, 0.07), BLANC, 0.03)
    z0, z1 = haut_caisse - 0.02, haut_caisse + cab_h - 0.03
    x0, x1 = (larg - 0.14) / 2, (larg - 0.14) * 0.84 / 2
    montants = [(cy + cl / 2, cy + cl / 2 - p["av"]), (cy - cl / 2, cy - cl / 2 + p["ar"]), (y_toit + 0.05, y_toit + 0.05)]
    for ya, yb in montants:
        for sx in (1, -1):
            m.tube((sx * (x0 + 0.005), ya, z0), (sx * (x1 + 0.005), yb, z1), 0.05, 0.045, BLANC, "racine", 4)
    if vitre_fourgon:
        # Fourgon : l'arrière est tôlé, seules la cabine avant et la lunette restent vitrées.
        def tole(co):
            if co.z > 0:
                co.x *= 0.85
        bloc(m, (0, cy - 0.62, haut_caisse + cab_h / 2 - 0.02), (larg - 0.10, cl - 1.16, cab_h + 0.02), BLANC, 0.05, tole)
        for sx in (1, -1):
            bloc(m, (sx * 0.36, cy - cl / 2 - 0.035, haut_caisse + cab_h * 0.55), (0.62, 0.03, cab_h * 0.5), VITRE)
    # Pare-chocs, calandre, phares, feux, plaque, rétroviseurs.
    for sy in (1, -1):
        bloc(m, (0, sy * (L / 2 - 0.03), 0.43), (larg - 0.06, 0.16, 0.17), NOIR, 0.04)
        bloc(m, (0, sy * (L / 2 + 0.045), 0.47), (0.46, 0.03, 0.11), 0xF4F1E8)
    bloc(m, (0, L / 2 + 0.005, haut_caisse - 0.22), (larg * 0.5, 0.05, 0.12), NOIR)
    for sx in (1, -1):
        bloc(m, (sx * (larg / 2 - 0.27), L / 2 - 0.02, haut_caisse - 0.19), (0.36, 0.1, 0.13), 0xFFF8DC, 0.03)
        bloc(m, (sx * (larg / 2 - 0.24), -L / 2 + 0.02, haut_caisse - 0.16), (0.30, 0.1, 0.14), 0xC8302C, 0.03)
        bloc(m, (sx * (larg / 2 + 0.07), cy + cl / 2 - p["av"] + 0.12, haut_caisse + 0.08), (0.16, 0.08, 0.10), BLANC, 0.02)
        for y in (L / 2 - 0.78, -L / 2 + 0.80):
            roue(m, sx * (larg / 2 - 0.10), y)
            # Passage de roue sombre au-dessus du pneu.
            m.boule((sx * (larg / 2 - 0.015), y, 0.36), (0.04, 0.40, 0.40), NOIR, "racine", 8, 4, garder=lambda co: co.z > 0.33)
        # Ligne de portière et poignée.
        bloc(m, (sx * (larg / 2 + 0.002), y_toit + 0.05, z_caisse + 0.02), (0.012, 0.02, hc - 0.12), 0xA8ADB8)
        bloc(m, (sx * (larg / 2 + 0.01), y_toit - 0.12, haut_caisse - 0.12), (0.02, 0.14, 0.03), 0x50545C)
    return m


def tram(genre):
    """Rame de 10 m : `tete` a un nez arrondi vers l'avant, `milieu` porte le pantographe."""
    m = Modele()
    tete = genre == "tete"
    L, larg = 10.0, 2.4

    def nez(co):
        if tete and co.y > 0:
            co.x *= 0.70
            if co.z > 0:
                co.y -= 1.25
                co.x *= 0.92
            else:
                co.y -= 0.15

    bloc(m, (0, 0, 1.80), (larg, L, 2.75), 0xF4F4F2, 0.16, nez, segments=2)
    bloc(m, (0, -0.05 if tete else 0, 0.36), (larg - 0.12, L - (0.5 if tete else 0.1), 0.34), 0x3A3D48)
    # Bande de couleur de la ligne (magenta = remplacée par le jeu) et bandeau vitré.
    y_av = 3.55 if tete else 4.75
    for sx in (1, -1):
        bloc(m, (sx * (larg / 2 + 0.005), (y_av - 4.75) / 2, 0.80), (0.03, y_av + 4.75, 0.34), MAGENTA)
        bloc(m, (sx * (larg / 2 + 0.008), (y_av - 4.75) / 2, 2.15), (0.03, y_av + 4.75 - 0.3, 1.0), VITRE)
        bloc(m, (sx * (larg / 2 + 0.006), (y_av - 4.75) / 2, 2.78), (0.03, y_av + 4.75, 0.10), MAGENTA)
        # Montants entre les vitres et doubles portes.
        for k in range(7):
            y = -4.2 + k * 1.25
            if y < y_av - 0.4:
                bloc(m, (sx * (larg / 2 + 0.012), y, 2.15), (0.03, 0.09, 1.0), 0xF4F4F2)
        for y in ((-2.35, 1.4) if tete else (-2.5, 2.5)):
            bloc(m, (sx * (larg / 2 + 0.016), y, 1.60), (0.03, 1.30, 2.10), 0xDDE3EA, 0.0)
            bloc(m, (sx * (larg / 2 + 0.022), y - 0.32, 1.95), (0.03, 0.52, 1.15), VITRE)
            bloc(m, (sx * (larg / 2 + 0.022), y + 0.32, 1.95), (0.03, 0.52, 1.15), VITRE)
            bloc(m, (sx * (larg / 2 + 0.026), y, 1.60), (0.03, 0.03, 2.10), 0x50545C)
    if tete:
        # Pare-brise incliné, phares, feux, bas de caisse coloré.
        def pare_brise(co):
            if co.z > 0:
                co.y -= 1.12
                co.x *= 0.90
        bloc(m, (0, 4.93, 2.20), (larg * 0.70 - 0.16, 0.12, 1.35), VITRE, 0.04, pare_brise)
        bloc(m, (0, 4.90, 1.05), (larg * 0.70 - 0.05, 0.10, 0.5), MAGENTA, 0.03)
        for sx in (1, -1):
            bloc(m, (sx * 0.55, 4.96, 1.10), (0.30, 0.08, 0.14), 0xFFF8DC, 0.03)
            bloc(m, (sx * 0.62, 4.96, 0.86), (0.16, 0.08, 0.09), 0xC8302C, 0.02)
        bloc(m, (0, 4.80, 0.52), (larg * 0.70, 0.3, 0.3), 0x3A3D48, 0.05)
    # Toiture technique et soufflet d'intercirculation à l'arrière.
    bloc(m, (0, -0.4 if tete else 0, 3.27), (1.6, 6.2, 0.22), 0xB9BEC8, 0.05)
    bloc(m, (0, -L / 2 - 0.10, 1.75), (larg - 0.3, 0.42, 2.5), 0x3A3D48)
    if not tete:
        bloc(m, (0, L / 2 + 0.10, 1.75), (larg - 0.3, 0.42, 2.5), 0x3A3D48)
        # Pantographe.
        m.tube((0, -0.6, 3.38), (0, 0.2, 3.95), 0.035, 0.03, 0x50545C, "racine", 5)
        m.tube((0, 0.2, 3.95), (0, -0.5, 4.5), 0.03, 0.025, 0x50545C, "racine", 5)
        bloc(m, (0, -0.5, 4.52), (1.5, 0.08, 0.05), 0x3A3D48)
    return m


def exporter(m, nom, dossier, souder=True):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    maillage = bpy.data.meshes.new(nom)
    if souder:
        bmesh.ops.remove_doubles(m.bm, verts=m.bm.verts, dist=0.00001)
    bmesh.ops.triangulate(m.bm, faces=m.bm.faces)
    m.bm.to_mesh(maillage)
    m.bm.free()
    objet = bpy.data.objects.new(nom, maillage)
    bpy.context.scene.collection.objects.link(objet)
    maillage.color_attributes.active_color = maillage.color_attributes["Col"]
    options = dict(filepath=f"{dossier}/{nom}.glb", export_format="GLB", export_yup=True, export_animations=False,
                   export_vertex_color="ACTIVE", export_materials="NONE", export_normals=True, export_texcoords=False)
    try:
        bpy.ops.export_scene.gltf(export_active_vertex_color_when_no_material=True, **options)
    except TypeError:
        bpy.ops.export_scene.gltf(**options)
    return len(maillage.polygons)


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    dossier = args[0] if args else "modeles"
    for espece in ("tilleul", "platane", "conifere"):
        print("arbre", espece, exporter(arbre(espece, True), f"arbre_{espece}", dossier), "triangles,",
              exporter(arbre(espece, False), f"arbre_{espece}_leger", dossier), "en version légère")
    for genre in ("citadine", "berline", "utilitaire"):
        print("voiture", genre, exporter(voiture(genre), f"voiture_{genre}", dossier), "triangles")
    for genre in ("tete", "milieu"):
        print("tram", genre, exporter(tram(genre), f"tram_{genre}", dossier), "triangles")
