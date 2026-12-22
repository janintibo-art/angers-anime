"""Ajoute au roi René les gestes de l'équipement, dans un petit fichier à part.

Utilisation :  python3 outils/blender/roi_gestes.py modeles
(le dossier doit contenir roi_rene.glb, d'où vient le squelette)

Sortie : roi_rene_gestes.glb, le squelette du roi avec un seul triangle et trois animations :
  degainer   la main droite va chercher la poignée à la hanche gauche, puis tire la lame ;
  frapper    un coup en diagonale, de l'épaule droite à la hanche gauche ;
  fouiller   penché en avant, les deux mains remuent des affaires (en boucle).
Le jeu ajoute ces animations aux deux versions du roi (scripts/personnage.gd) : on peut donc
les refaire sans toucher aux gros fichiers. Le roi regarde vers -Y, sa droite est vers -X.

La position de la main et le sens de la lame sont cherchés par le calcul : on se donne où doit
être la main et vers où pointe la lame, et le programme trouve les angles du bras.
"""
import math
import os
import random
import sys

import bpy
import numpy as np
from mathutils import Quaternion

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from roi_rene import P, X, Y, Z, ajouter, base, enregistrer, lisse, melange, poser  # noqa: E402

AXES = {"X": X, "Y": Y, "Z": Z}


def tourne(axe, angle):
    return np.array(Quaternion(axe, angle).to_matrix())


class Bras:
    """Calcul direct du bras droit ou gauche, sans passer par Blender (mille fois plus rapide)."""

    def __init__(self, arm, cote):
        self.cote = cote
        self.sg = 1.0 if cote == "Left" else -1.0
        chaine = ["Spine", "Spine1", "Spine2", cote + "Shoulder", cote + "Arm", cote + "ForeArm", cote + "Hand"]
        tete = {b.name[len(P):]: np.array(b.head_local) for b in arm.data.bones}
        self.chaine, self.tete = chaine, tete
        # La prise : la lame sort du côté du pouce, le tranchant regarde le bout des doigts.
        travers = tete[cote + "HandIndex1"] - tete[cote + "HandPinky1"]
        doigts = tete[cote + "HandMiddle1"] - tete[cote + "Hand"]
        self.lame = travers / np.linalg.norm(travers)
        fil = doigts - self.lame * doigts.dot(self.lame)
        self.fil = fil / np.linalg.norm(fil)
        self.creux = (tete[cote + "HandIndex1"] + tete[cote + "HandPinky1"]) / 2
        self.avant_bras = tete[cote + "Hand"] - tete[cote + "ForeArm"]
        self.haut_bras = tete[cote + "ForeArm"] - tete[cote + "Arm"]

    def calculer(self, angles):
        """Position du creux de la main, sens de la lame et du tranchant, coude, plis."""
        d, p = np.eye(3), self.tete["Spine"].copy()
        avant, tours = self.tete["Spine"], {}
        for os_ in self.chaine:
            p = p + d @ (self.tete[os_] - avant)
            avant = self.tete[os_]
            r = np.eye(3)
            for axe, angle in angles.get(os_, []):
                r = tourne(axe, angle) @ r
            d = d @ r
            tours[os_] = r
            if os_ == "Spine2":
                buste = (d.copy(), p.copy())
            elif os_ == self.cote + "ForeArm":
                coude = p.copy()
        return p + d @ (self.creux - avant), d @ self.lame, d @ self.fil, coude, tours, buste

    def chercher(self, main, lame=None, fil=None, corps=None, depuis=None, graine=5):
        """Angles du bras pour amener la main en `main` ; `corps` : rotations du dos déjà choisies."""
        alea = random.Random(graine)
        c = self.cote
        cible = np.array(main)
        unite = lambda v: None if v is None else np.array(v) / np.linalg.norm(v)
        lame, fil = unite(lame), unite(fil)
        repos_ab = self.avant_bras / np.linalg.norm(self.avant_bras)
        repos_hb = self.haut_bras / np.linalg.norm(self.haut_bras)
        ref = depuis if depuis is not None else np.zeros(9)

        def angles_de(v):
            return {c + "Arm": [(Y, v[0]), (X, v[1]), (Z, v[2])], c + "ForeArm": [(X, v[3]), (Y, v[4]), (Z, v[5])],
                    c + "Hand": [(X, v[6]), (Y, v[7]), (Z, v[8])]}

        def cout(v):
            p, l, f, coude, tours, (db, pb) = self.calculer({**(corps or {}), **angles_de(v)})
            t = 9.0 * np.linalg.norm(p - cible)
            # L'avant-bras passe devant l'armure, pas à travers (le buste vaut une ellipse).
            for k in (0.0, 0.35, 0.7, 1.0):
                q = db.T @ (coude + (p - coude) * k - pb) + self.tete["Spine2"]
                if 0.95 < q[2] < 1.5:
                    t += 6.0 * max(0.0, 1.25 - math.hypot(q[0] / 0.20, q[1] / 0.17)) ** 2
            if lame is not None:
                t += 1.3 * (1.0 - l.dot(lame))
            if fil is not None:
                t += 0.5 * (1.0 - f.dot(fil))
            # Le coude plie vers l'avant du corps, jamais à l'envers, et reste hors du torse.
            ab = tours[c + "ForeArm"] @ repos_ab
            t += 4.0 * max(0.0, ab[1] - repos_ab[1] - 0.05) + 3.0 * max(0.0, 0.17 - self.sg * coude[0])
            t += 2.0 * max(0.0, -0.75 - ab.dot(repos_hb))
            # Le poignet casse peu.
            t += 1.5 * max(0.0, 0.70 - (tours[c + "Hand"] @ repos_ab).dot(repos_ab))
            return t + 0.05 * float(np.abs(v - ref).sum()) + 0.02 * float(np.abs(v).sum())

        meilleur = (cout(ref), ref)
        for _ in range(5000):
            v = ref + np.array([alea.gauss(0, s) for s in (0.8, 0.9, 0.7, 0.9, 0.7, 0.8, 0.4, 0.4, 0.4)])
            k = cout(v)
            if k < meilleur[0]:
                meilleur = (k, v)
        pas = 0.3
        while pas > 0.004:
            mieux = False
            for i in range(9):
                for sens in (-1, 1):
                    v = meilleur[1].copy()
                    v[i] += sens * pas
                    k = cout(v)
                    if k < meilleur[0]:
                        meilleur, mieux = (k, v), True
            if not mieux:
                pas *= 0.6
        v = meilleur[1]
        p, l, f = self.calculer({**(corps or {}), **angles_de(v)})[:3]
        print("  %s main à %.1f cm%s" % (c, 100 * np.linalg.norm(p - cible),
                                         "" if lame is None else ", lame à %.0f°" % math.degrees(math.acos(max(-1.0, min(1.0, l.dot(lame)))))))
        return angles_de(v), v


def enchainer(cles):
    """cles : [(image, pose, vif)] ; entre deux poses, passage doux, ou accéléré si `vif`."""
    def a(image):
        for (i0, p0, _), (i1, p1, vif) in zip(cles, cles[1:]):
            if image <= i1:
                t = (image - i0) / float(i1 - i0)
                return melange(p0, p1, t * t if vif else lisse(t))
        return cles[-1][1]
    return a


def corps_de(tourner, pencher=0.0, tete=0.0):
    """Buste tourné (positif : vers la gauche du roi) et penché en avant ; la tête garde sa cible."""
    return {"Spine": [(Z, 0.35 * tourner), (X, 0.4 * pencher)], "Spine1": [(Z, 0.35 * tourner), (X, 0.35 * pencher)],
            "Spine2": [(Z, 0.30 * tourner), (X, 0.25 * pencher)], "Head": [(Z, -0.75 * tourner), (X, tete)]}


def jambes(avance, plie=0.0):
    """Une fente légère : la jambe gauche devant quand `avance` est positif."""
    return {"LeftUpLeg": [(X, -0.55 * avance - 0.3 * plie)], "LeftLeg": [(X, 0.45 * max(avance, 0.0) + 0.6 * plie)],
            "RightUpLeg": [(X, 0.35 * avance - 0.3 * plie)], "RightLeg": [(X, 0.35 * abs(avance) + 0.6 * plie)]}


def fabriquer(dossier):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=os.path.join(dossier, "roi_rene.glb"))
    bpy.context.scene.render.fps = 24
    arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
    corps = max((o for o in bpy.data.objects if o.type == "MESH" and o.parent == arm), key=lambda o: len(o.data.polygons))
    for o in list(bpy.data.objects):
        if o not in (arm, corps):
            bpy.data.objects.remove(o, do_unlink=True)
    # Le corps ne garde qu'un triangle minuscule : il faut une peau pour que le squelette soit exporté.
    triangle = bpy.data.meshes.new("Triangle")
    triangle.from_pydata([(0, 0, 1.0), (0.001, 0, 1.0), (0, 0.001, 1.0)], [], [(0, 1, 2)])
    corps.data = triangle
    corps.vertex_groups.clear()
    corps.vertex_groups.new(name=P + "Hips").add([0, 1, 2], 1.0, "REPLACE")
    if arm.animation_data is None:
        arm.animation_data_create()
    arm.animation_data.action = None
    for piste in list(arm.animation_data.nla_tracks):
        arm.animation_data.nla_tracks.remove(piste)
    for a in list(bpy.data.actions):
        bpy.data.actions.remove(a)
    for pb in arm.pose.bones:
        pb.rotation_mode = "QUATERNION"

    droit, gauche = Bras(arm, "Right"), Bras(arm, "Left")
    repos = base()

    # --- Frapper ---
    print("frapper")
    c1, c2, c3 = corps_de(-0.50, -0.10), corps_de(0.15, 0.20), corps_de(0.60, 0.28)
    arme, v1 = droit.chercher((-0.30, 0.02, 1.74), (-0.10, 0.80, 0.60), (-0.2, 0.55, -0.80), c1)
    coup, v2 = droit.chercher((-0.10, -0.52, 1.30), (0.10, -0.95, 0.25), (0.55, 0.0, -0.80), c2, v1)
    fin, v3 = droit.chercher((0.24, -0.38, 0.98), (0.75, -0.45, -0.50), (0.45, 0.55, -0.65), c3, v2)
    contre = {"LeftArm": [(Y, 0.43), (X, 0.35)], "LeftForeArm": [(X, -0.75)]}
    depart = {**repos, **corps_de(0.0), **jambes(0.0)}
    p1 = {**repos, **contre, **c1, **arme, **jambes(-0.15)}
    p2 = {**repos, **contre, **c2, **coup, **jambes(0.55)}
    p3 = {**repos, **contre, **c3, **fin, **jambes(0.60)}
    frapper = enchainer([(1, depart, False), (6, p1, False), (10, p2, True), (12, p3, False), (15, p3, False), (23, depart, False)])

    # --- Dégainer (joué à l'envers pour rengainer) ---
    print("dégainer")
    # La poignée rangée : même endroit que FOURREAU dans scripts/equipement.gd (là-bas, l'avant est +Z).
    d1, d2 = corps_de(0.62, 0.14, 0.10), corps_de(-0.10, 0.0)
    prise, w1 = droit.chercher((0.240, -0.150, 1.122), (0.10, 0.55, -0.80), None, d1, v3)
    tire, w2 = droit.chercher((-0.06, -0.44, 1.33), (0.62, -0.30, 0.72), None, d2, w1)
    g1, _ = gauche.chercher((0.285, -0.02, 0.93), None, None, d1)
    q1 = {**repos, **d1, **prise, **g1, **jambes(0.0)}
    q2 = {**repos, **d2, **tire, **jambes(0.12)}
    degainer = enchainer([(1, depart, False), (9, q1, False), (11, q1, False), (17, q2, False), (20, q2, False), (28, depart, False)])

    # --- Fouiller ---
    print("fouiller")
    f = corps_de(0.0, 0.95, -0.25)
    mains = []
    for (dx, dy, dz), (gx, gy, gz) in ((((-0.16, -0.60, 0.98)), (0.10, -0.52, 1.02)), ((-0.06, -0.52, 1.04), (0.18, -0.62, 0.96))):
        a, _ = droit.chercher((dx, dy, dz), None, None, f, mains[0][2] if mains else None)
        b, _v = gauche.chercher((gx, gy, gz), None, None, f, mains[0][3] if mains else None)
        mains.append((a, b, _, _v))

    def fouiller(image):
        t = 0.5 - 0.5 * math.cos(2 * math.pi * (image - 1) / 28.0)
        p = {**repos, **f, **jambes(0.10, 0.35), **melange(mains[0][0], mains[1][0], t), **melange(mains[0][1], mains[1][1], t)}
        p["Head"] = f["Head"] + [(Z, 0.35 * math.sin(2 * math.pi * (image - 1) / 28.0))]
        return p

    actions = [enregistrer(arm, "degainer", 27, degainer, 1), enregistrer(arm, "frapper", 22, frapper, 1),
               enregistrer(arm, "fouiller", 28, fouiller, 2)]
    poser(arm, {})
    for action in actions:
        piste = arm.animation_data.nla_tracks.new()
        piste.name = action.name
        piste.strips.new(action.name, 1, action)
    sortie = os.path.join(dossier, "roi_rene_gestes.glb")
    bpy.ops.export_scene.gltf(filepath=sortie, export_format="GLB", export_yup=True, export_skins=True, export_materials="NONE",
                              export_animations=True, export_animation_mode="NLA_TRACKS", export_force_sampling=True)
    return os.path.getsize(sortie)


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    print("roi_rene_gestes.glb : %d Ko" % (fabriquer(args[0] if args else "modeles") // 1024))
