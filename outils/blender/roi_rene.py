"""Prépare le roi René (personnage principal) pour le jeu, avec Blender.

Utilisation :  pip install bpy meshoptimizer
               python3 outils/blender/roi_rene.py <Roi_rene_original.glb> modeles

Le modèle d'origine (120 000 triangles, trois textures 2048, 23 Mo) devient deux fichiers :
  roi_rene.glb      pour téléphone et Quest ;
  roi_rene_hd.glb   pour PC, sans différence visible avec l'original.
Les deux gardent le relief et le métal de l'armure. L'allègement se fait avant Blender avec
meshoptimizer, qui replie ensemble les deux bords d'une couture de texture : le modificateur
« Decimate » de Blender les séparait, et des fentes s'ouvraient sur le visage.

Ses animations Walking et Running deviennent « marche » et « course », et le script
ajoute celles du jeu et de la cinématique : repos, assis, boire, vertige, chute, regarder.
Dans Blender le roi regarde vers -Y ; le jeu le retourne au chargement.
"""
import ctypes
import json
import math
import os
import struct
import sys
import tempfile

import bpy
import numpy as np
from mathutils import Quaternion, Vector
from meshoptimizer.simplifier import lib as meshopt

X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
P = "mixamorig:"
# Fichier -> nombre de triangles, puis côté des textures (couleur, relief, métal, lumière propre).
VERSIONS = {
    "roi_rene": {"triangles": 24000, "couleur": 1024, "relief": 1024, "metal": 512, "lueur": 512, "qualite": 88},
    "roi_rene_hd": {"triangles": 60000, "couleur": 2048, "relief": 2048, "metal": 1024, "lueur": 1024, "qualite": 92},
}
# Part de la lumière propre retirée sur le métal : il doit surtout refléter le ciel.
METAL_SANS_LUEUR = 0.7


# --- Allègement du maillage ---------------------------------------------------------

FLOTTANTS, ENTIERS, OCTETS = (ctypes.POINTER(t) for t in (ctypes.c_float, ctypes.c_uint, ctypes.c_ubyte))
_T = ctypes.c_size_t
# Le paquet Python ne décrit pas les paramètres de cette fonction : on le fait ici.
meshopt.meshopt_simplifyWithAttributes.argtypes = [
    ENTIERS, ENTIERS, _T, FLOTTANTS, _T, _T, FLOTTANTS, _T, FLOTTANTS, _T, OCTETS, _T, ctypes.c_float, ctypes.c_uint, FLOTTANTS]
meshopt.meshopt_simplifyWithAttributes.restype = _T
TYPES = {5121: np.uint8, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
NOMBRES = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}


def lire_accesseur(j, corps, i):
    a = j["accessors"][i]
    vue = j["bufferViews"][a["bufferView"]]
    type_, n = np.dtype(TYPES[a["componentType"]]), NOMBRES[a["type"]]
    taille = n * type_.itemsize
    pas = vue.get("byteStride") or taille
    debut = vue.get("byteOffset", 0) + a.get("byteOffset", 0)
    brut = np.frombuffer(corps, np.uint8, count=pas * (a["count"] - 1) + taille, offset=debut)
    lignes = np.lib.stride_tricks.as_strided(brut, (a["count"], taille), (pas, 1))
    return np.frombuffer(lignes.tobytes(), type_).reshape(-1, n)


def alleger(source, sortie, triangles):
    """Écrit une copie du modèle ramenée à `triangles`, sans déplacer ni créer aucun sommet."""
    with open(source, "rb") as f:
        lu = f.read()
    n = struct.unpack("<I", lu[12:16])[0]
    j, corps = json.loads(lu[20:20 + n]), lu[28 + n:]
    piece = j["meshes"][0]["primitives"][0]
    points = {nom: lire_accesseur(j, corps, i) for nom, i in piece["attributes"].items()}
    indices = lire_accesseur(j, corps, piece["indices"]).reshape(-1).astype(np.uint32)
    position = np.ascontiguousarray(points["POSITION"], np.float32)
    normale = np.ascontiguousarray(points["NORMAL"], np.float32)
    poids = np.full(3, 0.5, np.float32)
    reste, erreur = np.zeros_like(indices), np.zeros(1, np.float32)

    def ptr(a, t):
        return a.ctypes.data_as(t)

    combien = meshopt.meshopt_simplifyWithAttributes(
        ptr(reste, ENTIERS), ptr(indices, ENTIERS), len(indices), ptr(position, FLOTTANTS), len(position), 12,
        ptr(normale, FLOTTANTS), 12, ptr(poids, FLOTTANTS), 3, None, triangles * 3, 1.0, 0, ptr(erreur, FLOTTANTS))
    utiles, reste = np.unique(reste[:combien], return_inverse=True)

    def ajouter_donnees(tableau, composante, genre, modele=None):
        nonlocal corps
        corps += b"\0" * (-len(corps) % 4)
        octets = np.ascontiguousarray(tableau).tobytes()
        j["bufferViews"].append({"buffer": 0, "byteOffset": len(corps), "byteLength": len(octets)})
        j["accessors"].append({**(modele or {}), "bufferView": len(j["bufferViews"]) - 1, "byteOffset": 0,
                               "componentType": composante, "count": len(tableau), "type": genre})
        corps += octets
        return len(j["accessors"]) - 1

    for nom, i in list(piece["attributes"].items()):
        a = j["accessors"][i]
        piece["attributes"][nom] = ajouter_donnees(points[nom][utiles], a["componentType"], a["type"], a)
    piece["indices"] = ajouter_donnees(reste.astype(np.uint32).reshape(-1), 5125, "SCALAR")
    corps += b"\0" * (-len(corps) % 4)
    j["buffers"][0]["byteLength"] = len(corps)
    entete = json.dumps(j, separators=(",", ":")).encode()
    entete += b" " * (-len(entete) % 4)
    with open(sortie, "wb") as f:
        f.write(b"glTF" + struct.pack("<II", 2, 28 + len(entete) + len(corps)))
        f.write(struct.pack("<I", len(entete)) + b"JSON" + entete)
        f.write(struct.pack("<I", len(corps)) + b"BIN\0" + corps)
    print("%d triangles -> %d, écart le plus grand : %.2f %% de la taille" % (len(indices) // 3, combien // 3, erreur[0] * 100))


# --- Matière ----------------------------------------------------------------------

def pixels(image):
    lu = np.empty(image.size[0] * image.size[1] * 4, np.float32)
    image.pixels.foreach_get(lu)
    return lu.reshape(-1, 4)


def preparer_matiere(mat, reglages):
    """Réduit les trois textures et ajoute la lumière propre : la couleur, assombrie sur le métal."""
    arbre = mat.node_tree
    bsdf = next(n for n in arbre.nodes if n.type == "BSDF_PRINCIPLED")
    images = {"couleur": None, "relief": None, "metal": None}
    for n in arbre.nodes:
        if n.type != "TEX_IMAGE":
            continue
        vers = {(l.to_node.type, l.to_socket.name) for l in arbre.links if l.from_node == n}
        if ("BSDF_PRINCIPLED", "Base Color") in vers:
            images["couleur"] = n.image
        elif any(t == "NORMAL_MAP" for t, _ in vers):
            images["relief"] = n.image
        elif vers:
            images["metal"] = n.image
    assert all(images.values()), "textures attendues : couleur, relief, métal"
    # Godot range les textures à côté du modèle, sous ces noms ; la couleur garde celui
    # d'origine (Image_0) pour remplacer le fichier des versions précédentes.
    images["relief"].name, images["metal"].name = "relief", "metal"
    cote = reglages["lueur"]
    petites = {}
    for role in ("couleur", "metal"):
        copie = images[role].copy()
        copie.scale(cote, cote)
        petites[role] = pixels(copie)
        bpy.data.images.remove(copie)
    lueur = petites["couleur"].copy()
    lueur[:, :3] *= 1.0 - METAL_SANS_LUEUR * petites["metal"][:, 2:3]
    lueur[:, 3] = 1.0
    image = bpy.data.images.new("lueur", cote, cote)
    image.pixels.foreach_set(lueur.reshape(-1))
    image.update()
    image.pack()
    noeud = arbre.nodes.new("ShaderNodeTexImage")
    noeud.image = image
    arbre.links.new(noeud.outputs["Color"], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = 1.0
    for role, image in images.items():
        if image.size[0] > reglages[role]:
            image.scale(reglages[role], reglages[role])


def rot_monde(pb, axe, angle):
    repos = pb.bone.matrix_local.to_quaternion()
    return repos.inverted() @ Quaternion(axe, angle) @ repos


def poser(arm, angles):
    """angles : os (sans préfixe) -> liste de (axe du monde, angle), appliqués dans l'ordre."""
    for pb in arm.pose.bones:
        q = Quaternion()
        for axe, angle in angles.get(pb.name[len(P):], []):
            q = rot_monde(pb, axe, angle) @ q
        pb.rotation_quaternion = q


def base():
    """Bras le long du corps (le modèle est livré bras écartés)."""
    return {
        "LeftArm": [(Y, 0.43)], "RightArm": [(Y, -0.43)],
        "LeftForeArm": [(X, -0.18)], "RightForeArm": [(X, -0.18)],
    }


def chercher_bras(arm, cote, cible):
    """Cherche les angles du bras qui amènent la main sur un point (coupe aux lèvres, main au front) :
    tirages au hasard puis affinage, en gardant le coude à l'extérieur du corps."""
    import random
    alea = random.Random(7)
    sg = 1.0 if cote == "Left" else -1.0
    main = arm.pose.bones[P + cote + "Hand"]
    avant_bras = arm.pose.bones[P + cote + "ForeArm"]

    def angles_de(v):
        return {cote + "Arm": [(Y, sg * v[0]), (X, v[1]), (Z, sg * v[2])], cote + "ForeArm": [(X, v[3]), (Y, sg * v[4]), (Z, sg * v[5])]}

    def cout(v):
        poser(arm, angles_de(v))
        bpy.context.view_layer.update()
        coude = arm.matrix_world @ avant_bras.head
        d = ((arm.matrix_world @ main.tail) - Vector(cible)).length
        d += max(0.0, 0.20 - sg * coude.x) * 2.0 + max(0.0, coude.y - 0.02) * 2.0
        return d + 0.01 * sum(abs(x) for x in v)

    bornes = [(-0.8, 0.6), (-1.6, 0.3), (-1.0, 1.0), (-2.4, 0.0), (-1.0, 1.0), (-1.5, 1.5)]
    meilleur = (1e9, None)
    for _ in range(2500):
        v = [alea.uniform(a, b) for a, b in bornes]
        c = cout(v)
        if c < meilleur[0]:
            meilleur = (c, v)
    pas = 0.25
    while pas > 0.01:
        mieux = False
        for k in range(6):
            for sens in (-1, 1):
                v = list(meilleur[1])
                v[k] = min(bornes[k][1], max(bornes[k][0], v[k] + sens * pas))
                c = cout(v)
                if c < meilleur[0]:
                    meilleur, mieux = (c, v), True
        if not mieux:
            pas *= 0.5
    poser(arm, angles_de(meilleur[1]))
    bpy.context.view_layer.update()
    ecart = ((arm.matrix_world @ main.tail) - Vector(cible)).length
    return ecart, angles_de(meilleur[1])


def lisse(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def melange(a, b, k):
    """Interpole deux poses (dictionnaires d'angles) : même structure attendue, sinon on complète par zéro."""
    res = {}
    for os_ in set(a) | set(b):
        la, lb = a.get(os_, []), b.get(os_, [])
        n = max(len(la), len(lb))
        liste = []
        for i in range(n):
            axe = (la[i][0] if i < len(la) else lb[i][0])
            va = la[i][1] if i < len(la) and la[i][0] == axe else 0.0
            vb = lb[i][1] if i < len(lb) and lb[i][0] == axe else 0.0
            liste.append((axe, va + (vb - va) * k))
        res[os_] = liste
    return res


def ajouter(d, os_, axe, angle):
    d.setdefault(os_, []).append((axe, angle))
    return d


def enregistrer(arm, nom, duree, pose_a, pas=2):
    """Crée l'action `nom` : pose_a(image) renvoie la pose à cette image (1..duree+1)."""
    action = bpy.data.actions.new(nom)
    arm.animation_data.action = action
    os_cles = [pb for pb in arm.pose.bones if "Hand" not in pb.name or pb.name.endswith("Hand")]
    for image in list(range(1, duree + 1, pas)) + [duree + 1]:
        poser(arm, pose_a(image))
        for pb in os_cles:
            pb.keyframe_insert("rotation_quaternion", frame=image)
        hanches = arm.pose.bones[P + "Hips"]
        hanches.location = (0, 0, 0)
        hanches.keyframe_insert("location", frame=image)
    arm.animation_data.action = None
    return action


_bras = {}  # les deux versions ont le même squelette : la recherche ne se fait qu'une fois


def preparer(source, dossier, nom_fichier, reglages):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    with tempfile.TemporaryDirectory() as tmp:
        allege = os.path.join(tmp, "roi.glb")
        alleger(source, allege, reglages["triangles"])
        bpy.ops.import_scene.gltf(filepath=allege)
    scene = bpy.context.scene
    scene.render.fps = 24
    arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
    corps = max((o for o in bpy.data.objects if o.type == "MESH" and o.parent == arm), key=lambda o: len(o.data.polygons))
    for o in list(bpy.data.objects):
        if o not in (arm, corps):
            bpy.data.objects.remove(o, do_unlink=True)

    for mat in corps.data.materials:
        preparer_matiere(mat, reglages)

    # Animations.
    if arm.animation_data is None:
        arm.animation_data_create()
    arm.animation_data.action = None
    for pb in arm.pose.bones:
        pb.rotation_mode = "QUATERNION"
    actions = {}
    for a in bpy.data.actions:
        if a.name.lower().startswith("walk"):
            actions["marche"] = a
        elif a.name.lower().startswith("run"):
            actions["course"] = a

    if not _bras:
        _bras["boire"] = chercher_bras(arm, "Right", (-0.03, -0.20, 1.60))
        _bras["front"] = chercher_bras(arm, "Left", (0.07, -0.13, 1.73))
    (d_boire, bras_boire), (d_front, bras_front) = _bras["boire"], _bras["front"]
    print("écart main-bouche %.3f m, main-front %.3f m" % (d_boire, d_front))

    def repos(i, souffle=1.0):
        s = math.sin(2 * math.pi * (i - 1) / 72.0)
        p = base()
        ajouter(p, "Spine1", X, 0.012 * s * souffle)
        ajouter(p, "Head", X, -0.02 * s * souffle)
        ajouter(p, "LeftArm", X, 0.03 * s)
        ajouter(p, "RightArm", X, 0.03 * s)
        return p

    actions["repos"] = enregistrer(arm, "repos", 72, repos, 6)

    def boire(i):
        k = lisse((i - 1) / 22.0) if i < 52 else 1.0 - lisse((i - 52) / 21.0)
        p = melange(base(), {**base(), **bras_boire}, k)
        gorgee = lisse((i - 20) / 10.0) * (1.0 - lisse((i - 44) / 8.0))
        ajouter(p, "Head", X, -0.32 * gorgee)
        ajouter(p, "Spine2", X, -0.08 * gorgee)
        return p

    actions["boire"] = enregistrer(arm, "boire", 72, boire)

    def vertige(i):
        a = 2 * math.pi * (i - 1) / 96.0
        p = {**base(), **bras_front}
        ajouter(p, "Hips", Y, 0.10 * math.sin(a))
        ajouter(p, "Hips", X, 0.06 * math.sin(2 * a))
        ajouter(p, "Spine", Y, 0.10 * math.sin(a + 0.6))
        ajouter(p, "Spine1", X, 0.14 + 0.08 * math.sin(2 * a + 1.0))
        ajouter(p, "Head", X, 0.22)
        ajouter(p, "Head", Y, 0.12 * math.sin(a + 1.2))
        ajouter(p, "RightArm", Y, 0.5 + 0.15 * math.sin(a))
        ajouter(p, "RightArm", X, -0.2 * math.sin(a))
        for cote, sg in (("Left", 1.0), ("Right", -1.0)):
            pas_ = max(0.0, sg * math.sin(a))
            ajouter(p, cote + "UpLeg", X, -0.22 * pas_ + 0.05)
            ajouter(p, cote + "UpLeg", Y, sg * 0.06)
            ajouter(p, cote + "Leg", X, 0.30 * pas_ + 0.12)
        return p

    actions["vertige"] = enregistrer(arm, "vertige", 96, vertige)

    def chute(i):
        k = lisse((i - 1) / 14.0)
        tombe = {
            "LeftArm": [(Y, -0.55), (X, -0.9)], "RightArm": [(Y, 0.55), (X, -0.9)],
            "LeftForeArm": [(X, -0.5)], "RightForeArm": [(X, -0.5)],
            "Spine": [(X, -0.12)], "Spine1": [(X, -0.16)], "Spine2": [(X, -0.14)], "Head": [(X, -0.38)],
            "LeftUpLeg": [(X, -0.55)], "RightUpLeg": [(X, -0.30)], "LeftLeg": [(X, 0.95)], "RightLeg": [(X, 0.60)],
        }
        return melange({**base(), **bras_front, "Head": [(X, 0.22)]}, tombe, k)

    actions["chute"] = enregistrer(arm, "chute", 36, chute)

    def regarder(i):
        t = (i - 1) / 120.0
        tour = math.sin(2 * math.pi * t) * lisse(t * 6.0) * lisse((1.0 - t) * 6.0)
        surprise = lisse((t - 0.15) * 5.0) * (1.0 - lisse((t - 0.75) * 5.0))
        p = base()
        ajouter(p, "Head", Z, 0.75 * tour)
        ajouter(p, "Head", X, -0.10 * surprise)
        ajouter(p, "Spine1", Z, 0.22 * tour)
        ajouter(p, "Spine", Z, 0.12 * tour)
        for cote, sg in (("Left", 1.0), ("Right", -1.0)):
            p[cote + "Arm"] = [(Y, sg * (0.43 - 0.28 * surprise)), (X, -0.35 * surprise)]
            p[cote + "ForeArm"] = [(X, -0.18 - 0.9 * surprise)]
        return p

    actions["regarder"] = enregistrer(arm, "regarder", 120, regarder)

    def assis(i):
        # Assis sur un banc : cuisses à l'horizontale, jambes pendantes, mains vers les genoux.
        s = math.sin(2 * math.pi * (i - 1) / 72.0)
        p = base()
        for cote in ("Left", "Right"):
            ajouter(p, cote + "UpLeg", X, -1.42)
            ajouter(p, cote + "Leg", X, 1.42)
            ajouter(p, cote + "Arm", X, -0.30 + 0.02 * s)
            ajouter(p, cote + "ForeArm", X, -0.28)
        ajouter(p, "Spine1", X, 0.03 + 0.012 * s)
        ajouter(p, "Head", X, -0.03 * s)
        return p

    actions["assis"] = enregistrer(arm, "assis", 72, assis, 6)

    poser(arm, {})
    for nom, action in actions.items():
        action.name = nom
        piste = arm.animation_data.nla_tracks.new()
        piste.name = nom
        debut = int(action.frame_range[0])
        piste.strips.new(nom, max(debut, 0), action)
    bpy.ops.export_scene.gltf(filepath=f"{dossier}/{nom_fichier}.glb", export_format="GLB", export_yup=True, export_skins=True,
                              export_animations=True, export_animation_mode="NLA_TRACKS", export_image_format="JPEG",
                              export_jpeg_quality=reglages["qualite"], export_image_quality=reglages["qualite"],
                              export_normals=True, export_force_sampling=True)
    return sum(len(p.vertices) - 2 for p in corps.data.polygons)


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    for nom_fichier, reglages in VERSIONS.items():
        print(nom_fichier, ":", preparer(args[0], args[1] if len(args) > 1 else "modeles", nom_fichier, reglages), "triangles")
