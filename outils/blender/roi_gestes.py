"""Ajoute au roi René les gestes de l'équipement, dans un petit fichier à part.

Utilisation :  python3 outils/blender/roi_gestes.py modeles
(le dossier doit contenir roi_rene.glb, d'où vient le squelette)

Sortie : roi_rene_gestes.glb, le squelette du roi avec un seul triangle et ces animations :
  degainer   la main droite va chercher la poignée à la hanche gauche, puis tire la lame ;
  frapper    un coup en diagonale, de l'épaule droite à la hanche gauche ;
  fouiller   penché en avant, les deux mains remuent des affaires (en boucle) ;
  garde      les poings levés, ou la lame dressée si l'arme est sortie (en boucle) ;
  poing_d, poing_g   un direct de chaque main ;
  parer      l'arme ou les avant-bras en travers du visage (en boucle) ;
  encaisser  la tête part en arrière ;
  assomme    assis par terre, il voit des étoiles (en boucle) ;
  accroupi   caché dans un massif, la tête rentrée (en boucle) ;
  lire       sur un banc, un journal devant le visage (en boucle) ;
  arrete     les poignets en avant, l'air vexé (en boucle) ;
  tendre     il tend une bouteille, ou la main ;
  grimper    collé au mur, une main puis l'autre (en boucle ; à l'envers pour descendre) ;
  suspendu   agrippé au mur, il souffle (en boucle) ;
  hisser     il se tire par-dessus un rebord, et se relève ;
  franchir   les mains sur l'obstacle, les genoux au menton ;
  en_l_air   un saut (en boucle) ; moulinets : une chute qui dure (en boucle) ;
  atterrir   accroupi, une main par terre, puis debout ;
  attable    assis bien droit, les avant-bras au bord de la table (en boucle) ;
  manger     une cuillerée, puis une autre (en boucle) ; trinquer : la main levée, à la santé de quelqu'un ;
  petite_chaise   assis sur une chaise d'enfant, les genoux au menton (en boucle) ;
  gisant     raide, les mains jointes : il dort comme sur son tombeau (en boucle) ;
  barre      les deux mains sur la roue du bateau (en boucle) ;
  triangle   le triangle d'une main, la baguette de l'autre (en boucle) ; ding : un coup ;
  cavalier   en selle, les rênes en main, les jambes le long du cheval (en boucle) ;
  cavalier_galop   penché sur l'encolure, les fesses décollées (en boucle).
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
from mathutils import Quaternion, Vector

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


class Jambe:
    """De même pour une jambe : la cheville sur sa prise, le genou en dehors, sans entrer dans le mur."""

    def __init__(self, arm, cote):
        self.cote = cote
        self.sg = 1.0 if cote == "Left" else -1.0
        self.tete = {b.name[len(P):]: np.array(b.head_local) for b in arm.data.bones}
        orteil = self.tete[cote + "ToeBase"] - self.tete[cote + "Foot"]
        self.pied = orteil / np.linalg.norm(orteil)

    def calculer(self, v):
        c, t = self.cote, self.tete
        cuisse = tourne(Z, v[2]) @ tourne(Y, v[1]) @ tourne(X, v[0])
        genou = t[c + "UpLeg"] + cuisse @ (t[c + "Leg"] - t[c + "UpLeg"])
        tibia = cuisse @ tourne(X, v[3])
        cheville = genou + tibia @ (t[c + "Foot"] - t[c + "Leg"])
        return genou, cheville, tibia @ tourne(X, v[4]) @ self.pied

    def angles_de(self, v):
        c = self.cote
        return {c + "UpLeg": [(X, v[0]), (Y, v[1]), (Z, v[2])], c + "Leg": [(X, v[3])], c + "Foot": [(X, v[4])]}

    def chercher(self, cible, mur=-0.36, depuis=None, ecart=0.36, graine=3):
        alea = random.Random(graine)
        cible = np.array(cible)
        large = 1.0 if depuis is None else 0.3          # d'une pose à la suivante, peu de changement
        ref = np.array(depuis) if depuis is not None else np.array([-0.8, 0.0, 0.0, 1.2, -0.2])

        def cout(v):
            genou, cheville, pied = self.calculer(v)
            t = 9.0 * np.linalg.norm(cheville - cible)
            t += 9.0 * max(0.0, mur + 0.08 - genou[1]) + 1.6 * abs(self.sg * genou[0] - ecart)
            t += 6.0 * max(0.0, 0.05 - v[3]) + 3.0 * max(0.0, v[3] - 2.3)     # le genou ne plie que vers l'arrière
            t += 0.8 * (1.0 + pied[1]) + 0.8 * max(0.0, abs(v[4]) - 0.7)       # la pointe vers le mur
            return t + (0.05 if depuis is None else 0.12) * float(np.abs(v - ref).sum()) + 0.02 * float(np.abs(v).sum())

        meilleur = (cout(ref), ref)
        for _ in range(3000):
            v = ref + large * np.array([alea.gauss(0, s) for s in (0.6, 0.6, 0.6, 0.6, 0.4)])
            k = cout(v)
            if k < meilleur[0]:
                meilleur = (k, v)
        pas = 0.3
        while pas > 0.004:
            mieux = False
            for i in range(5):
                for sens in (-1, 1):
                    v = meilleur[1].copy()
                    v[i] += sens * pas
                    k = cout(v)
                    if k < meilleur[0]:
                        meilleur, mieux = (k, v), True
            if not mieux:
                pas *= 0.6
        genou, cheville, _ = self.calculer(meilleur[1])
        print("  %s cheville à %.1f cm, genou %s" % (self.cote, 100 * np.linalg.norm(cheville - cible), np.round(genou, 2)))
        return self.angles_de(meilleur[1]), meilleur[1]


def miroir(pose):
    """La même pose, droite et gauche échangées."""
    autre = {"Left": "Right", "Right": "Left"}
    res = {}
    for os_, liste in pose.items():
        for a, b in autre.items():
            if os_.startswith(a):
                os_ = b + os_[len(a):]
                break
        res[os_] = [(axe, -angle if (axe == "x" or axe is not X and not isinstance(axe, str)) else angle) for axe, angle in liste]
    return res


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


def bassin(dx=0.0, dy=0.0, dz=0.0):
    """Déplacement du bassin en mètres, sous la même forme que les rotations pour pouvoir le mélanger."""
    return {"bassin": [("x", dx), ("y", dy), ("z", dz)]}


def enregistrer_mobile(arm, nom, duree, pose_a, pas):
    """Comme enregistrer(), avec un bassin qui bouge."""
    action = bpy.data.actions.new(nom)
    arm.animation_data.action = action
    hanches = arm.pose.bones[P + "Hips"]
    vers_os = hanches.bone.matrix_local.to_quaternion().inverted()
    os_cles = [pb for pb in arm.pose.bones if "Hand" not in pb.name or pb.name.endswith("Hand")]
    for image in list(range(1, duree + 1, pas)) + [duree + 1]:
        p = pose_a(image)
        poser(arm, p)
        for pb in os_cles:
            pb.keyframe_insert("rotation_quaternion", frame=image)
        d = dict(p.get("bassin", [("x", 0.0), ("y", 0.0), ("z", 0.0)]))
        hanches.location = vers_os @ Vector((d["x"], d["y"], d["z"]))
        hanches.keyframe_insert("location", frame=image)
    arm.animation_data.action = None
    hanches.location = (0, 0, 0)
    return action


def accroupi_de(angle, talon=0.45):
    """Jambes pliées sous le corps, pieds à plat ou presque ; rend la pose et la descente du bassin."""
    p = {}
    for cote, ecart in (("Left", 0.16), ("Right", -0.16)):
        p[cote + "UpLeg"] = [(X, -angle), (Z, ecart)]
        p[cote + "Leg"] = [(X, 2.0 * angle)]
        p[cote + "Foot"] = [(X, -angle * (1.0 - talon))]
    return {**p, **bassin(0, 0, -0.84 * (1.0 - math.cos(angle)))}


def battre(pose, duree, *mouvements):
    """Pose tenue où quelques os respirent : (os, axe, amplitude, phase), une période par boucle."""
    def a(image):
        t = 2 * math.pi * (image - 1) / float(duree)
        p = {cle: list(v) for cle, v in pose.items()}
        for os_, axe, amplitude, phase in mouvements:
            p.setdefault(os_, []).append((axe, amplitude * math.sin(t + phase)))
        return p
    return a


def combat(droit, gauche, repos, depart):
    """Garde, directs, parade, coup reçu."""
    print("garde")
    c = corps_de(-0.30, 0.16)
    a, va = droit.chercher((-0.17, -0.36, 1.34), (0.05, -0.38, 0.92), (0.1, -0.92, -0.38), c)
    b, vb = gauche.chercher((0.13, -0.47, 1.36), (0.0, -0.20, 1.0), None, c)
    assise = {**jambes(0.42, 0.42), **bassin(0, 0.02, -0.055)}
    garde = {**repos, **c, **a, **b, **assise}
    print("poings")
    c1, c2 = corps_de(0.52, 0.20), corps_de(-0.55, 0.18)
    d1, _ = droit.chercher((0.00, -0.76, 1.42), (0.9, -0.1, 0.4), None, c1, va)
    g1, _ = gauche.chercher((0.16, -0.36, 1.40), (0.0, -0.20, 1.0), None, c1, vb)
    g2, _ = gauche.chercher((-0.02, -0.76, 1.42), (-0.9, -0.1, 0.4), None, c2, vb)
    d2, _ = droit.chercher((-0.18, -0.34, 1.40), (0.05, -0.38, 0.92), None, c2, va)
    arme_d, _ = droit.chercher((-0.26, -0.20, 1.36), None, None, corps_de(-0.48, 0.10), va)
    pousse = {**jambes(0.62, 0.35), **bassin(0, -0.08, -0.060)}
    direct_d = {**repos, **c1, **d1, **g1, **pousse}
    direct_g = {**repos, **c2, **g2, **d2, **pousse}
    recule_d = {**garde, **corps_de(-0.48, 0.10), **arme_d}
    poing_d = enchainer([(1, garde, False), (3, recule_d, False), (6, direct_d, True), (8, direct_d, False), (14, garde, False)])
    poing_g = enchainer([(1, garde, False), (5, direct_g, True), (7, direct_g, False), (13, garde, False)])
    print("parer")
    c3 = corps_de(0.0, -0.06, 0.16)
    p1, _ = droit.chercher((-0.20, -0.37, 1.58), (0.93, -0.12, 0.34), (0.0, -0.94, 0.33), c3, va)
    p2, _ = gauche.chercher((0.17, -0.34, 1.52), (-0.85, -0.10, 0.52), None, c3, vb)
    pare = {**repos, **c3, **p1, **p2, **jambes(0.30, 0.62), **bassin(0, 0.05, -0.085)}
    print("encaisser")
    sonne = {**repos, **corps_de(0.22, -0.55, -0.42), "LeftArm": [(Y, -0.10), (X, -0.75)], "RightArm": [(Y, 0.10), (X, -0.60)],
             "LeftForeArm": [(X, -0.70)], "RightForeArm": [(X, -0.80)], **jambes(-0.25, 0.25), **bassin(0, 0.07, -0.020)}
    encaisser = enchainer([(1, garde, False), (3, sonne, False), (6, sonne, False), (13, garde, False)])
    return [("garde", 28, battre(garde, 28, ("Spine1", X, 0.030, 0.0), ("LeftForeArm", X, 0.06, 0.8), ("RightForeArm", X, 0.05, 2.2),
                                 ("bassin", "z", 0.010, 1.0)), 2),
            ("poing_d", 13, poing_d, 1), ("poing_g", 12, poing_g, 1),
            ("parer", 24, battre(pare, 24, ("Spine1", X, 0.020, 0.0)), 3), ("encaisser", 12, encaisser, 1)]


def discretion(droit, gauche, repos, depart):
    """Se cacher, lire, se faire arrêter, donner, voir des étoiles."""
    print("lire")
    d, _ = droit.chercher((-0.315, -0.43, 1.42), (0.15, -0.15, 1.0), None, {})
    g, _ = gauche.chercher((0.315, -0.43, 1.42), (-0.15, -0.15, 1.0), None, {})
    assis = {c + "UpLeg": [(X, -1.42)] for c in ("Left", "Right")} | {c + "Leg": [(X, 1.42)] for c in ("Left", "Right")}
    lire = {**repos, **assis, **d, **g, "Head": [(X, 0.05)]}
    print("arrêté")
    c = corps_de(0.0, 0.12, 0.30)
    d, _ = droit.chercher((-0.06, -0.42, 1.06), (0.9, 0.0, 0.3), None, c)
    g, _ = gauche.chercher((0.06, -0.42, 1.06), (-0.9, 0.0, 0.3), None, c)
    arrete = {**repos, **c, **d, **g, **jambes(0.0)}
    print("tendre")
    c = corps_de(0.35, 0.16)
    d, _ = droit.chercher((-0.10, -0.66, 1.18), (0.35, -0.35, 0.87), None, c)
    donne = {**repos, **c, **d, **jambes(0.22)}
    tendre = enchainer([(1, depart, False), (9, donne, False), (19, donne, False), (28, depart, False)])
    # Accroupi dans le feuillage, les mains devant lui pour écarter les branches.
    cache = {**repos, **accroupi_de(1.16), **corps_de(0.0, 0.55, -0.42),
             "LeftArm": [(Y, 0.30), (X, -0.95)], "RightArm": [(Y, -0.30), (X, -0.95)],
             "LeftForeArm": [(X, -1.35)], "RightForeArm": [(X, -1.35)]}
    # Assis par terre, les jambes devant, appuyé sur les mains.
    par_terre = {**repos, **corps_de(0.0, -0.22, 0.10), **bassin(0, 0.05, -0.845),
                 "LeftArm": [(Y, 0.18), (X, 0.42)], "RightArm": [(Y, -0.18), (X, 0.42)],
                 "LeftForeArm": [(X, -0.10)], "RightForeArm": [(X, -0.10)]}
    for cote, sg in (("Left", 1.0), ("Right", -1.0)):
        par_terre[cote + "UpLeg"] = [(X, -1.62), (Z, sg * 0.24)]
        par_terre[cote + "Leg"] = [(X, 0.22)]
        par_terre[cote + "Foot"] = [(X, 0.10)]
    return [("lire", 72, battre(lire, 72, ("Spine1", X, 0.012, 0.0), ("Head", Z, 0.16, 0.0)), 6),
            ("arrete", 48, battre(arrete, 48, ("Spine1", X, 0.015, 0.0), ("Head", Z, 0.10, 0.0)), 6),
            ("tendre", 27, tendre, 1),
            ("accroupi", 96, battre(cache, 96, ("Head", Z, 0.55, 0.0), ("Spine1", X, 0.015, 1.0)), 6),
            ("assomme", 48, battre(par_terre, 48, ("Spine1", Y, 0.09, 0.0), ("Spine1", X, 0.05, 1.6), ("Head", Y, 0.24, 0.6),
                                   ("Head", X, 0.18, 2.2)), 3)]


def en_visite(droit, gauche, repos, depart):
    """Chez ses amis : à table, au lit, à la barre, au triangle. Assis, le jeu le descend de 40 cm : la table est donc à 1,16 m."""
    print("attablé")
    assis = {c + "UpLeg": [(X, -1.45), (Z, sg * 0.10)] for c, sg in (("Left", 1.0), ("Right", -1.0))} | {c + "Leg": [(X, 1.42)] for c in ("Left", "Right")}
    c = corps_de(0.0, 0.10, 0.0)
    d, vd = droit.chercher((-0.20, -0.40, 1.21), None, None, c)
    g, vg = gauche.chercher((0.20, -0.40, 1.21), None, None, c)
    table = {**repos, **assis, **c, **d, **g}
    c2 = corps_de(0.0, 0.20, 0.10)
    bas, v1 = droit.chercher((-0.10, -0.42, 1.24), None, None, c2, vd)
    haut, _ = droit.chercher((-0.04, -0.24, 1.60), None, None, c, v1)
    bouche = {**table, **haut, "Head": [(X, 0.12)]}
    assiette = {**table, **c2, **bas}
    manger = enchainer([(1, assiette, False), (13, bouche, False), (20, bouche, False), (34, assiette, False), (49, assiette, False)])
    leve, _ = droit.chercher((-0.24, -0.50, 1.62), None, None, c, vd)
    sante = {**table, **leve, "Head": [(X, -0.10)]}
    trinquer = enchainer([(1, table, False), (9, sante, False), (22, sante, False), (31, bouche, False), (42, bouche, False), (54, table, False)])
    # Sur une chaise d'enfant, le jeu le descend de 58 cm : les genoux remontent, les mains se posent dessus.
    c3 = corps_de(0.0, 0.34, -0.22)
    d, _ = droit.chercher((-0.15, -0.44, 1.16), None, None, c3)
    g, _ = gauche.chercher((0.15, -0.44, 1.16), None, None, c3)
    enfant = {**repos, **c3, **d, **g}
    for cote, sg in (("Left", 1.0), ("Right", -1.0)):
        enfant[cote + "UpLeg"] = [(X, -1.95), (Z, sg * 0.12)]
        enfant[cote + "Leg"] = [(X, 1.95)]
    print("gisant")
    jointes = corps_de(0.0, 0.0, 0.0)
    d, _ = droit.chercher((-0.025, -0.24, 1.42), None, None, jointes)
    g, _ = gauche.chercher((0.025, -0.24, 1.42), None, None, jointes)
    gisant = {**repos, **jointes, **d, **g, **jambes(0.0)}
    print("barre")
    c = corps_de(0.0, 0.14, -0.05)
    d, _ = droit.chercher((-0.34, -0.52, 1.16), None, None, c)
    g, _ = gauche.chercher((0.34, -0.52, 1.16), None, None, c)
    roue = {**repos, **c, **d, **g, **jambes(0.10, 0.25)}
    print("triangle")
    c = corps_de(0.12, 0.05, 0.05)
    g, _ = gauche.chercher((0.16, -0.46, 1.60), None, None, c)
    d, vt = droit.chercher((-0.14, -0.46, 1.40), None, None, c)
    f, _ = droit.chercher((0.04, -0.47, 1.44), None, None, c, vt)
    attend = {**repos, **c, **g, **d, **jambes(0.12)}
    frappe = {**attend, **f, "Head": [(X, 0.10)]}
    ding = enchainer([(1, attend, False), (4, frappe, True), (6, frappe, False), (13, attend, False)])
    return [("attable", 84, battre(table, 84, ("Spine1", X, 0.014, 0.0), ("Head", Z, 0.10, 0.0), ("Head", X, 0.03, 1.2)), 6),
            ("petite_chaise", 72, battre(enfant, 72, ("Spine1", X, 0.014, 0.0), ("Head", Z, 0.14, 0.0)), 6),
            ("manger", 48, manger, 2), ("trinquer", 53, trinquer, 2),
            ("gisant", 96, battre(gisant, 96, ("Spine1", X, 0.012, 0.0)), 8),
            ("barre", 60, battre(roue, 60, ("Spine1", Z, 0.05, 0.0), ("Head", Z, 0.08, 0.6)), 5),
            ("triangle", 48, battre(attend, 48, ("Spine1", X, 0.012, 0.0), ("Head", Y, 0.05, 0.0)), 6), ("ding", 12, ding, 1)]


def en_selle(droit, gauche, repos, depart):
    """À cheval (scripts/ecurie.gd) : le jeu pose son bassin sur la selle, et lui fait suivre le dos du cheval."""
    print("cavalier")

    def assiette(cuisse, ecart, genou, pied):
        p = {}
        for cote, sg in (("Left", 1.0), ("Right", -1.0)):
            p[cote + "UpLeg"] = [(X, -cuisse), (Z, sg * ecart)]
            p[cote + "Leg"] = [(X, genou)]
            p[cote + "Foot"] = [(X, pied)]
        return p

    c = corps_de(0.0, 0.05, 0.0)
    d, vd = droit.chercher((-0.10, -0.34, 1.12), None, None, c)
    g, vg = gauche.chercher((0.10, -0.34, 1.12), None, None, c)
    selle = {**repos, **c, **d, **g, **assiette(0.92, 0.44, 1.18, -0.22)}
    # Au galop, il se penche sur l'encolure et décolle les fesses : le bassin recule et monte un peu.
    c2 = corps_de(0.0, 0.62, -0.42)
    d2, _ = droit.chercher((-0.10, -0.52, 1.10), None, None, c2, vd)
    g2, _ = gauche.chercher((0.10, -0.52, 1.10), None, None, c2, vg)
    galop = {**repos, **c2, **d2, **g2, **assiette(0.78, 0.44, 1.30, -0.30), **bassin(0, 0.05, 0.05)}
    return [("cavalier", 72, battre(selle, 72, ("Spine1", X, 0.016, 0.0), ("Head", Z, 0.06, 0.0)), 6),
            ("cavalier_galop", 24, battre(galop, 24, ("Spine1", X, 0.03, 0.0), ("Head", X, 0.03, 0.8)), 3)]


def escalade(arm, droit, repos, depart):
    """Grimper, se hisser, sauter, tomber. Le mur est devant, à 38 cm ; le jeu fait monter le personnage."""
    MUR, N = -0.36, 8
    jambe = Jambe(arm, "Right")

    def prise(t, bas, haut, x, part=0.62):
        """Une main ou un pied au fil du cycle : collé au mur il descend (c'est le corps qui monte), puis il se décolle et remonte."""
        t %= 1.0
        if t < part:
            return x, MUR, haut + (bas - haut) * t / part
        k = (t - part) / (1.0 - part)
        return x, MUR + 0.10 * math.sin(math.pi * k), bas + (haut - bas) * lisse(k)

    print("grimper")
    dos = corps_de(0.0, -0.04, -0.30)
    bras, jambes_, v, w = [], [], None, None
    for k in range(-2, N):                               # deux poses d'élan, pour que la boucle se referme
        a, v = droit.chercher(prise(k / N, 1.36, 1.88, -0.22), (0.95, 0.0, 0.25), (0.0, -0.15, 1.0), dos, v)
        x, y, z = prise(k / N + 0.5, 0.16, 0.62, -0.23)
        b, w = jambe.chercher((x, y + 0.17, z), MUR, w)
        if k >= 0:
            bras.append(a)
            jambes_.append(b)

    def au_fil(liste, t):
        t = (t % 1.0) * N
        i = int(t) % N
        return melange(liste[i], liste[(i + 1) % N], t - int(t))

    def grimpe(image):
        t = (image - 1) / 24.0
        roule = math.sin(2 * math.pi * t)
        p = {**repos, **dos, **au_fil(bras, t), **au_fil(jambes_, t), **miroir(au_fil(bras, t + 0.5)), **miroir(au_fil(jambes_, t + 0.5))}
        p["Spine1"] = p["Spine1"] + [(Y, 0.07 * roule), (Z, 0.08 * roule)]
        return {**p, **bassin(-0.025 * roule, 0.02, 0.02 * math.sin(4 * math.pi * t))}

    print("suspendu")
    haut, v1 = droit.chercher((-0.22, MUR, 1.84), (0.95, 0.0, 0.25), (0.0, -0.15, 1.0), dos, v)
    moyen, _ = droit.chercher((-0.25, MUR, 1.62), (0.95, 0.0, 0.25), (0.0, -0.15, 1.0), dos, v1)
    pied_h, w1 = jambe.chercher((-0.24, MUR + 0.17, 0.50), MUR, w)
    pied_b, _ = jambe.chercher((-0.18, MUR + 0.17, 0.24), MUR, w1)
    tenu = {**repos, **dos, **haut, **miroir(moyen), **pied_b, **miroir(pied_h), **bassin(0, 0.02, 0)}

    print("se hisser")
    c1, c2 = corps_de(0.0, 0.40, -0.30), corps_de(0.10, 0.85, -0.55)
    pousse, u = droit.chercher((-0.25, -0.34, 1.08), (0.9, -0.3, 0.0), (0.1, -1.0, 0.0), c1)
    appui, _ = droit.chercher((-0.22, -0.44, 0.62), (0.9, -0.2, 0.0), (0.1, -1.0, -0.1), c2, u)
    deux_mains = {**repos, **dos, **haut, **miroir(haut), **pied_b, **miroir(pied_h)}
    tire = {**repos, **c1, **pousse, **miroir(pousse), "RightUpLeg": [(X, -0.75), (Z, -0.2)], "RightLeg": [(X, 1.3)],
            "LeftUpLeg": [(X, 0.12)], "LeftLeg": [(X, 0.5)], **bassin(0, 0.04, 0)}
    genou = {**repos, **c2, **appui, **miroir(appui), "RightUpLeg": [(X, -1.75), (Z, -0.25)], "RightLeg": [(X, 1.9)],
             "LeftUpLeg": [(X, 0.25)], "LeftLeg": [(X, 1.0)], **bassin(0, -0.02, -0.22)}
    leve = {**repos, **corps_de(0.0, 0.35, -0.15), **accroupi_de(0.62)}
    hisser = enchainer([(1, deux_mains, False), (8, tire, False), (14, genou, False), (19, leve, False), (25, depart, False)])

    print("franchir")
    c3 = corps_de(0.0, 0.42, -0.25)
    mains, _ = droit.chercher((-0.22, -0.46, 0.98), (0.9, -0.3, 0.0), (0.1, -1.0, -0.2), c3, u)
    ramasse = {**repos, **c3, **mains, **miroir(mains), **bassin(0, 0, 0.02)}
    for cote, sg in (("Left", 1.0), ("Right", -1.0)):
        ramasse[cote + "UpLeg"] = [(X, -1.55), (Z, sg * 0.18)]
        ramasse[cote + "Leg"] = [(X, 1.85)]
    pose_ = {**repos, **corps_de(0.0, 0.45, -0.25), **accroupi_de(0.85), "LeftArm": [(Y, 0.15), (X, -0.45)], "RightArm": [(Y, -0.15), (X, -0.45)]}
    franchir = enchainer([(1, depart, False), (5, ramasse, False), (8, ramasse, False), (12, pose_, False), (18, depart, False)])

    print("en l'air")
    vole = {**repos, **corps_de(0.0, 0.10, -0.05), "LeftArm": [(Y, -0.55), (X, -0.25)], "RightArm": [(Y, 0.55), (X, -0.25)],
            "LeftForeArm": [(X, -0.70)], "RightForeArm": [(X, -0.70)], "LeftUpLeg": [(X, -0.85), (Z, 0.10)], "LeftLeg": [(X, 1.15)],
            "RightUpLeg": [(X, 0.15), (Z, -0.08)], "RightLeg": [(X, 0.65)], "LeftFoot": [(X, 0.25)], "RightFoot": [(X, 0.45)]}

    def moulinets(image):
        t = 2 * math.pi * (image - 1) / 12.0
        p = {**repos, **corps_de(0.12 * math.sin(t), 0.28, -0.35)}
        for cote, sg, d in (("Left", 1.0, 0.0), ("Right", -1.0, math.pi)):
            p[cote + "Arm"] = [(Y, -sg * 0.95), (X, 0.75 * math.sin(t + d)), (Z, sg * 0.55 * math.cos(t + d))]
            p[cote + "ForeArm"] = [(X, -0.45)]
            p[cote + "UpLeg"] = [(X, -0.55 + 0.65 * math.sin(t + d)), (Z, sg * 0.16)]
            p[cote + "Leg"] = [(X, 0.9 + 0.45 * math.cos(t + d))]
        return p

    print("atterrir")
    c4 = corps_de(-0.25, 0.75, -0.55)
    sol_, _ = droit.chercher((-0.24, -0.34, 0.34 + 0.42), None, None, c4)
    ecrase = {**repos, **c4, **sol_, **accroupi_de(1.12), "LeftArm": [(Y, -0.70), (X, 0.55)], "LeftForeArm": [(X, -0.35)]}
    atterrir = enchainer([(1, ecrase, False), (7, ecrase, False), (18, depart, False)])

    return [("grimper", 24, grimpe, 1),
            ("suspendu", 48, battre(tenu, 48, ("Spine1", X, 0.025, 0.0), ("Head", Z, 0.30, 0.0), ("bassin", "z", 0.012, 0.5)), 4),
            ("hisser", 24, hisser, 1), ("franchir", 17, franchir, 1),
            ("en_l_air", 16, battre(vole, 16, ("LeftArm", X, 0.12, 0.0), ("RightArm", X, 0.12, 1.5), ("LeftUpLeg", X, 0.06, 0.0)), 2),
            ("moulinets", 12, moulinets, 1), ("atterrir", 17, atterrir, 1)]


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
    for nom, duree, fonction, pas in combat(droit, gauche, repos, depart) + discretion(droit, gauche, repos, depart) + escalade(arm, droit, repos, depart) + en_visite(droit, gauche, repos, depart) + en_selle(droit, gauche, repos, depart):
        actions.append(enregistrer_mobile(arm, nom, duree, fonction, pas))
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
