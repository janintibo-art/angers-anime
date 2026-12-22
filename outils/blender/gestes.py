"""Gestes partagés par tous les personnages anime : combat pour de rire, peur, rire, coup de sifflet.

Utilisation :  python3 outils/blender/gestes.py modeles
Sortie : anime_gestes.glb, le squelette de personnages.py avec un seul triangle et une animation par
geste. Le jeu les ajoute à chaque personnage anime (scripts/personnage.gd) : on peut donc les refaire
sans refaire les modèles.

Le personnage regarde vers +Y ; le côté « G » du squelette (+X) est sa main droite, celle qui tient
l'arme. Autour de X, un angle positif lève un membre vers l'avant et penche le buste vers l'arrière.
"""
import math
import os
import sys

import bpy
from mathutils import Quaternion, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from personnages import SQUELETTE, X, Z, rot_monde  # noqa: E402

Y = Vector((0, 1, 0))


def corps(**membres):
    """Pose : os -> rotations, plus « haut » et « arriere », le déplacement du bassin en mètres."""
    return membres


def debout(flexion=0.0, fente=0.0):
    """Jambes pliées de `flexion`, la gauche devant et la droite derrière de `fente` (radians)."""
    r = {}
    for cote, s in (("D", 1.0), ("G", -1.0)):
        cuisse = flexion + s * fente
        genou = -2.0 * flexion - (0.25 * fente if s < 0 else 0.0)
        r["cuisse_" + cote] = [(X, cuisse)]
        r["tibia_" + cote] = [(X, genou)]
        r["pied_" + cote] = [(X, -(cuisse + genou))]
    r["haut"] = -(0.80 * (1.0 - math.cos(flexion)) + 0.41 * (1.0 - math.cos(fente)))
    return r


def melange(a, b, t):
    res = {}
    for cle in set(a) | set(b):
        va, vb = a.get(cle, 0.0 if cle in ("haut", "arriere") else []), b.get(cle, 0.0 if cle in ("haut", "arriere") else [])
        if cle in ("haut", "arriere"):
            res[cle] = va + (vb - va) * t
            continue
        axes = [axe for axe, _ in (va if len(va) >= len(vb) else vb)]
        res[cle] = [(axe, (va[i][1] if i < len(va) else 0.0) * (1 - t) + (vb[i][1] if i < len(vb) else 0.0) * t) for i, axe in enumerate(axes)]
    return res


def lisse(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def suite(cles):
    """[(image, pose, vif)] : passage doux d'une pose à l'autre, accéléré si `vif`."""
    def a(image):
        for (i0, p0, _), (i1, p1, vif) in zip(cles, cles[1:]):
            if image <= i1:
                t = (image - i0) / float(i1 - i0)
                return melange(p0, p1, t * t if vif else lisse(t))
        return cles[-1][1]
    return a


GARDE = {**debout(0.30, 0.32), "torse": [(X, -0.14), (Z, 0.30)], "tete": [(X, 0.06), (Z, -0.28)],
         "bras_G": [(X, 0.30), (Y, -0.18)], "avant_bras_G": [(X, 1.60)],
         "bras_D": [(X, 0.80), (Z, -0.15)], "avant_bras_D": [(X, 1.45), (Z, -0.45)]}


def garde(i):
    t = math.sin(2 * math.pi * (i - 1) / 24.0)
    p = melange(GARDE, GARDE, 0.0)
    p["haut"] += 0.018 * t
    p["torse"] = [(X, -0.14 - 0.03 * t), (Z, 0.30)]
    p["avant_bras_G"] = [(X, 1.60 + 0.08 * t)]
    p["avant_bras_D"] = [(X, 1.45 - 0.08 * t), (Z, -0.45)]
    return p


LEVE = {**debout(0.18, 0.10), "torse": [(X, 0.20), (Z, -0.42)], "tete": [(X, -0.10), (Z, 0.36)],
        "bras_G": [(X, 2.55), (Y, -0.25)], "avant_bras_G": [(X, 0.95)],
        "bras_D": [(X, 0.95), (Z, -0.10)], "avant_bras_D": [(X, 0.70), (Z, -0.30)]}
ABAT = {**debout(0.42, 0.46), "torse": [(X, -0.42), (Z, 0.42)], "tete": [(X, 0.26), (Z, -0.34)],
        "bras_G": [(X, 1.55), (Z, 0.30)], "avant_bras_G": [(X, 0.10)],
        "bras_D": [(X, -0.45), (Y, 0.25)], "avant_bras_D": [(X, 0.85)]}
FINIT = {**ABAT, "torse": [(X, -0.52), (Z, 0.55)], "bras_G": [(X, 0.85), (Z, 0.45)]}
frapper = suite([(1, GARDE, False), (8, LEVE, False), (12, LEVE, False), (14, ABAT, True), (17, FINIT, False), (24, GARDE, False)])

RECULE = {**debout(0.22, -0.12), "torse": [(X, 0.42), (Z, -0.20)], "tete": [(X, 0.34), (Z, 0.25)],
          "bras_G": [(X, 0.75), (Y, -0.95)], "avant_bras_G": [(X, 0.65)],
          "bras_D": [(X, 0.85), (Y, 0.95)], "avant_bras_D": [(X, 0.65)]}
touche = suite([(1, {**debout(0.05)}, False), (3, RECULE, False), (6, RECULE, False), (11, {**debout(0.10)}, False)])


def assomme(i):
    """Assis par terre, jambes devant, la tête tourne."""
    a = 2 * math.pi * (i - 1) / 48.0
    r = {"haut": -0.775, "arriere": 0.0,
         "torse": [(X, 0.10 + 0.05 * math.sin(a)), (Y, 0.10 * math.cos(a))],
         "tete": [(X, -0.06 + 0.20 * math.sin(a + 0.6)), (Y, 0.24 * math.cos(a + 0.6))]}
    for cote, s in (("G", 1.0), ("D", -1.0)):
        r["cuisse_" + cote] = [(X, 1.62), (Z, -s * 0.24)]
        r["tibia_" + cote] = [(X, -0.24)]
        r["pied_" + cote] = [(X, -0.15)]
        r["bras_" + cote] = [(X, -0.30), (Y, -s * 0.28)]
        r["avant_bras_" + cote] = [(X, 0.10)]
    return r


def mains(i):
    """Les mains en l'air, qui tremblent."""
    t = math.sin(2 * math.pi * (i - 1) / 8.0)
    r = {**debout(0.12, 0.0), "torse": [(X, 0.10)], "tete": [(X, -0.02), (Z, 0.05 * t)]}
    for cote, s in (("G", 1.0), ("D", -1.0)):
        r["bras_" + cote] = [(X, 2.62 + 0.03 * t * s), (Y, -s * 0.30)]
        r["avant_bras_" + cote] = [(X, 0.42 - 0.05 * t * s)]
    return r


def rire(i):
    """Plié en deux, les mains sur le ventre."""
    t = math.sin(2 * math.pi * (i - 1) / 10.0)
    r = {**debout(0.16, 0.05), "torse": [(X, -0.10 + 0.16 * t)], "tete": [(X, 0.30 + 0.12 * t)]}
    for cote, s in (("G", 1.0), ("D", -1.0)):
        r["bras_" + cote] = [(X, 0.35), (Y, -s * 0.20)]
        r["avant_bras_" + cote] = [(X, 1.45), (Z, s * 0.85)]
    return r


BOUCHE = {**debout(0.04), "torse": [(X, 0.12)], "tete": [(X, 0.06)],
          "bras_G": [(X, 1.32), (Z, 0.66)], "avant_bras_G": [(X, 1.62), (Z, 0.28)],
          "bras_D": [(X, -0.10), (Y, 0.55)], "avant_bras_D": [(X, 1.10), (Z, -0.9)]}
SOUFFLE = {**BOUCHE, "torse": [(X, -0.16)], "tete": [(X, -0.04)]}
siffler = suite([(1, {**debout(0.0)}, False), (6, BOUCHE, False), (9, SOUFFLE, False), (18, SOUFFLE, False), (24, {**debout(0.0)}, False)])


def telephone(i):
    t = math.sin(2 * math.pi * (i - 1) / 24.0)
    return {**debout(0.05, 0.05), "torse": [(X, -0.05), (Z, 0.06 * t)], "tete": [(X, -0.02 + 0.05 * t), (Y, 0.12)],
            "bras_G": [(X, 1.28), (Z, -0.22)], "avant_bras_G": [(X, 2.30)],
            "bras_D": [(X, 0.60 + 0.22 * t)], "avant_bras_D": [(X, 0.95 + 0.30 * t)]}


DONNE = {**debout(0.10, 0.12), "torse": [(X, -0.14), (Z, 0.16)], "tete": [(X, 0.05), (Z, -0.12)],
         "bras_G": [(X, 1.22), (Z, 0.12)], "avant_bras_G": [(X, 0.22)]}
tendre = suite([(1, {**debout(0.0)}, False), (8, DONNE, False), (20, DONNE, False), (28, {**debout(0.0)}, False)])

# nom -> (durée en images, fonction, pas entre deux clés)
GESTES = {"garde": (24, garde, 2), "frapper": (23, frapper, 1), "touche": (10, touche, 1), "assomme": (48, assomme, 3),
          "mains": (8, mains, 1), "rire": (10, rire, 1), "siffler": (23, siffler, 1), "telephone": (24, telephone, 2),
          "tendre": (27, tendre, 1)}


def fabriquer(dossier):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.fps = 24
    maillage = bpy.data.meshes.new("Personnage")
    maillage.from_pydata([(0, 0, 1.0), (0.001, 0, 1.0), (0, 0.001, 1.0)], [], [(0, 1, 2)])
    objet = bpy.data.objects.new("Personnage", maillage)
    scene.collection.objects.link(objet)
    objet.vertex_groups.new(name="bassin").add([0, 1, 2], 1.0, "REPLACE")
    arm = bpy.data.armatures.new("Squelette")
    squelette = bpy.data.objects.new("Squelette", arm)
    scene.collection.objects.link(squelette)
    bpy.context.view_layer.objects.active = squelette
    bpy.ops.object.mode_set(mode="EDIT")
    for nom, (tete, queue, parent) in SQUELETTE.items():
        os_ = arm.edit_bones.new(nom)
        os_.head, os_.tail = tete, queue
        if parent:
            os_.parent = arm.edit_bones[parent]
    bpy.ops.object.mode_set(mode="OBJECT")
    objet.parent = squelette
    objet.modifiers.new("Armature", "ARMATURE").object = squelette
    squelette.animation_data_create()
    for pb in squelette.pose.bones:
        pb.rotation_mode = "QUATERNION"
    for nom, (duree, fonction, pas) in GESTES.items():
        action = bpy.data.actions.new(nom)
        squelette.animation_data.action = action
        for image in list(range(1, duree + 1, pas)) + [duree + 1]:
            p = fonction(image)
            for pb in squelette.pose.bones:
                q = Quaternion()
                for axe, angle in p.get(pb.name, []):
                    q = rot_monde(pb, axe, angle) @ q
                pb.rotation_quaternion = q
                pb.keyframe_insert("rotation_quaternion", frame=image)
            bassin = squelette.pose.bones["bassin"]
            bassin.location = (0, p.get("haut", 0.0), p.get("arriere", 0.0))
            bassin.keyframe_insert("location", frame=image)
        piste = squelette.animation_data.nla_tracks.new()
        piste.name = nom
        piste.strips.new(nom, 1, action)
        squelette.animation_data.action = None
        for pb in squelette.pose.bones:
            pb.rotation_quaternion = Quaternion()
            pb.location = (0, 0, 0)
    sortie = os.path.join(dossier, "anime_gestes.glb")
    bpy.ops.export_scene.gltf(filepath=sortie, export_format="GLB", export_yup=True, export_skins=True, export_materials="NONE",
                              export_animations=True, export_animation_mode="NLA_TRACKS", export_force_sampling=True)
    return os.path.getsize(sortie)


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    print("anime_gestes.glb : %d Ko, %s" % (fabriquer(args[0] if args else "modeles") // 1024, ", ".join(GESTES)))
