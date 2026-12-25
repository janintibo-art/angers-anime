"""Gestes partagés par tous les personnages anime : combat pour de rire, peur, rire, coup de sifflet, et la vie
de tous les jours (parler avec les mains, saluer, croiser les bras, applaudir, s'asseoir…).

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
from mathutils import Matrix, Quaternion, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from personnages import CHEVILLE, HANCHE, X, Y, Z, jambe, poser, squelette_de  # noqa: E402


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
    r.update(main_vers("G", (0.375, 0.070, 1.600 + 0.010 * t), (1.0, -0.2, -0.3), 1.4))
    r.update(main_vers("D", (0.375, 0.070, 1.600 - 0.010 * t), (1.0, -0.2, -0.3), 1.4))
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


# --- La vie de tous les jours ----------------------------------------------------------------
# Ici on dit où va chaque main ; l'épaule et le coude suivent.

EPAULE, COUDE, POIGNET = Vector((0.215, 0, 1.30)), Vector((0.235, 0, 1.03)), Vector((0.245, 0.02, 0.80))


def _repere(direction, charniere):
    d = direction.normalized()
    c = (charniere - d * charniere.dot(d)).normalized()
    return Matrix((c, d, c.cross(d))).transposed()


def main_vers(cote, cible, coude, paume=0.0):
    """Les rotations du bras et de l'avant-bras qui amènent le poignet à `cible` (dans le repère du buste, +X vers la
    main droite), le coude poussé vers `coude`. `paume` : tour de la main autour de l'avant-bras."""
    s = 1.0 if cote == "G" else -1.0

    def miroir(v):
        return Vector((s * v[0], v[1], v[2]))

    e, c, w = miroir(EPAULE), miroir(COUDE), miroir(POIGNET)
    a, b = c - e, w - c
    la, lb = a.length, b.length
    d = miroir(cible) - e
    long = max(abs(la - lb) + 0.004, min(d.length, la + lb - 0.002))
    u = d.normalized()
    x = (la * la - lb * lb + long * long) / (2 * long)
    h = math.sqrt(max(0.0, la * la - x * x))
    vers = miroir(coude)
    vers = (vers - u * vers.dot(u)).normalized()
    haut = u * x + vers * h
    bas = u * (long - x) - vers * h
    axe = vers.cross(u)
    r1 = _repere(haut, axe) @ _repere(a, X).transposed()
    r12 = _repere(bas, axe) @ _repere(b, X).transposed()
    avant = (r1.transposed() @ r12).to_quaternion() @ Quaternion(b.normalized(), s * paume)
    return {"bras_" + cote: [r1.to_quaternion()], "avant_bras_" + cote: [avant]}


def pose_debout(t, cote=0.022, genou=0.045):
    """Debout, le poids sur une jambe ; `t` : le souffle, de -1 à 1."""
    r = {"bassin": [(Y, 0.035)], "torse": [(X, 0.018 * t), (Y, -0.052)], "tete": [(X, -0.020 * t), (Y, 0.03)], "cote": cote, "haut": -0.007}
    for nom, sg in (("G", 1), ("D", -1)):
        porteuse = nom == "G"
        cuisse, plie, _ = jambe((0.0, HANCHE - 0.007 - sg * 0.09 * math.sin(0.035)), (0.0 if porteuse else genou, CHEVILLE))
        ecart = cote / 0.80 + (0.0 if porteuse else 0.030)
        r["cuisse_" + nom], r["tibia_" + nom], r["pied_" + nom] = [(X, cuisse), (Y, -0.035 - ecart)], [(X, plie)], [(X, -cuisse - plie), (Y, ecart)]
    return r


def balle(i, duree, decalage=0.0):
    return math.sin(math.tau * ((i - 1) / float(duree) + decalage))


def entre(a, b, t):
    return tuple(x + (y - x) * t for x, y in zip(a, b))


def suivi(cles, i):
    """[(image, point)] : le point visé à l'image i, d'un mouvement doux."""
    for (i0, p0), (i1, p1) in zip(cles, cles[1:]):
        if i <= i1:
            return entre(p0, p1, lisse((i - i0) / float(i1 - i0)))
    return cles[-1][1]


PEND_G, PEND_D = (0.262, 0.045, 0.815), (0.258, 0.020, 0.810)       # les bras le long du corps
ARRIERE = (0.3, -1.0, -0.2)


def parler(i):
    """Il parle avec les mains : deux temps à droite, un temps à gauche."""
    a, b = balle(i, 72), balle(i, 24)
    r = pose_debout(a)
    r["torse"] = [(X, 0.015 * b), (Y, -0.052), (Z, 0.06 * a)]
    r["tete"] = [(X, 0.045 * balle(i, 24, 0.12)), (Y, 0.03 + 0.05 * a), (Z, -0.07 * a)]
    r.update(main_vers("G", (0.205 + 0.055 * max(0.0, a), 0.285 + 0.020 * b, 1.105 + 0.045 * b), (0.5, -0.6, -1.0), 0.9))
    r.update(main_vers("D", (0.200 + 0.050 * max(0.0, -a), 0.240 - 0.02 * b, 1.040 + 0.060 * max(0.0, -a) - 0.025 * b), (0.5, -0.6, -1.0), 0.9))
    return r


def expliquer(i):
    """Une main compte, l'autre sur la hanche."""
    a, b = balle(i, 64), balle(i, 16)
    r = pose_debout(a)
    r["tete"] = [(X, 0.05 * balle(i, 32)), (Y, 0.06), (Z, 0.05 * a)]
    r.update(main_vers("G", (0.150 + 0.02 * a, 0.270, 1.215 + 0.030 * abs(b)), (0.8, -0.3, -1.0), 0.3))
    r.update(main_vers("D", (0.185, 0.045, 1.030), (1.0, -0.7, 0.1), -0.6))
    return r


def bras_croises(i):
    a = balle(i, 96)
    r = pose_debout(a, 0.026)
    r["tete"] = [(X, 0.02 - 0.02 * a), (Y, 0.05), (Z, 0.10 * balle(i, 96, 0.2))]
    r.update(main_vers("G", (-0.075, 0.150, 1.150 + 0.004 * a), (1.0, 0.25, -0.75), 0.2))
    r.update(main_vers("D", (-0.085, 0.185, 1.120 + 0.004 * a), (1.0, 0.25, -0.75), 0.2))
    return r


def mains_hanches(i):
    a = balle(i, 96)
    r = pose_debout(a, 0.020, 0.06)
    r["tete"] = [(X, 0.03), (Y, 0.04 * balle(i, 96, 0.3)), (Z, 0.16 * balle(i, 96, 0.1))]
    r.update(main_vers("G", (0.180, 0.035, 1.030), (1.0, -0.75, 0.05), -0.7))
    r.update(main_vers("D", (0.180, 0.035, 1.030), (1.0, -0.75, 0.05), -0.7))
    return r


def regarder_autour(i):
    """Un regard à droite, un regard à gauche, sans se presser."""
    a = balle(i, 120)
    tour = suivi([(1, (0.0,)), (22, (-0.75,)), (44, (-0.75,)), (62, (0.10,)), (78, (0.80,)), (100, (0.80,)), (121, (0.0,))], i)[0]
    r = pose_debout(a)
    r["torse"] = [(X, 0.018 * a), (Y, -0.052), (Z, 0.28 * tour)]
    r["tete"] = [(X, 0.02), (Y, 0.03), (Z, 0.62 * tour)]
    r.update(main_vers("G", (0.262, 0.045 - 0.04 * tour, 0.815), ARRIERE))
    r.update(main_vers("D", (0.258, 0.020 + 0.04 * tour, 0.810), ARRIERE))
    return r


def col(i):
    """Il remet son col droit, puis secoue l'épaule."""
    a = balle(i, 48)
    leve = suivi([(1, (0.0,)), (12, (1.0,)), (36, (1.0,)), (49, (0.0,))], i)[0]
    tire = math.sin(math.tau * (i - 12) / 12.0) if 12 <= i <= 36 else 0.0
    r = pose_debout(0.3 * a)
    r["tete"] = [(X, 0.16 * leve), (Y, 0.03 + 0.07 * leve * tire), (Z, 0.0)]
    r["torse"] = [(X, 0.05 * leve), (Y, -0.052 + 0.02 * leve * tire)]
    r.update(main_vers("G", entre(PEND_G, (0.075, 0.130, 1.335 + 0.012 * tire), leve), (1.0, 0.1, -0.7) if leve > 0.02 else ARRIERE, 0.4 * leve))
    r.update(main_vers("D", entre(PEND_D, (0.075, 0.130, 1.335 - 0.012 * tire), leve), (1.0, 0.1, -0.7) if leve > 0.02 else ARRIERE, 0.4 * leve))
    return r


def saluer(i):
    """Un grand bonjour de la main droite, avec un petit signe de tête."""
    leve = suivi([(1, (0.0,)), (9, (1.0,)), (33, (1.0,)), (43, (0.0,))], i)[0]
    va = math.sin(math.tau * (i - 9) / 8.0) if 9 <= i <= 33 else 0.0
    r = pose_debout(0.0)
    r["tete"] = [(X, -0.10 * leve * max(0.0, math.sin(math.pi * (i - 9) / 12.0))), (Y, 0.03 - 0.10 * leve), (Z, 0.0)]
    r["torse"] = [(X, 0.03 * leve), (Y, -0.052 - 0.05 * leve)]
    r.update(main_vers("G", entre(PEND_G, (0.440 + 0.060 * va, 0.140, 1.520), leve), entre(ARRIERE, (1.0, 0.0, -0.6), leve), 1.2 * leve))
    r.update(main_vers("D", PEND_D, ARRIERE))
    return r


def reverence(i):
    """Une révérence un peu ratée : c'est qu'on ne croise pas un roi tous les jours."""
    t = suivi([(1, (0.0,)), (14, (1.0,)), (26, (1.0,)), (41, (0.0,))], i)[0]
    r = {**debout(0.30 * t, 0.34 * t), "torse": [(X, -0.72 * t)], "tete": [(X, -0.20 * t)]}
    r.update(main_vers("G", entre(PEND_G, (-0.060, 0.170, 1.120), t), entre(ARRIERE, (1.0, 0.2, -0.6), t), 0.2 * t))
    r.update(main_vers("D", entre(PEND_D, (0.430, -0.170, 1.130), t), entre(ARRIERE, (0.4, -0.4, 1.0), t), 0.8 * t))
    return r


def _claquer(i, z, y):
    ouvert = 0.5 + 0.5 * math.cos(math.tau * (i - 1) / 8.0)
    r = main_vers("G", (0.030 + 0.105 * ouvert, y, z), (0.8, -0.3, -1.0), 0.0)
    r.update(main_vers("D", (0.030 + 0.105 * ouvert, y + 0.012, z - 0.02), (0.8, -0.3, -1.0), 0.0))
    return r


def applaudir(i):
    a = balle(i, 16)
    r = pose_debout(a)
    r["tete"] = [(X, 0.05 + 0.03 * a), (Y, 0.05 * a), (Z, 0.0)]
    r.update(_claquer(i, 1.230, 0.225))
    return r


def _assis(t, penche=0.05):
    """Assis sur une chaise ou un banc, dos droit : la hanche à 53 cm du sol."""
    r = {"haut": -0.355, "bassin": [], "torse": [(X, penche + 0.015 * t)], "tete": [(X, -0.03 - 0.015 * t)]}
    for nom, s in (("G", 1.0), ("D", -1.0)):
        r["cuisse_" + nom], r["tibia_" + nom], r["pied_" + nom] = [(X, 1.500), (Z, -s * 0.06)], [(X, -1.560)], [(X, 0.060)]
    return r


def assis(i):
    a = balle(i, 96)
    r = _assis(a)
    r["tete"] = [(X, -0.02 - 0.02 * a), (Y, 0.04 * balle(i, 96, 0.25)), (Z, 0.14 * balle(i, 96, 0.1))]
    r.update(main_vers("G", (0.135, 0.300, 0.985), (0.8, -0.6, -0.4), 1.2))
    r.update(main_vers("D", (0.135, 0.280, 0.985), (0.8, -0.6, -0.4), 1.2))
    return r


def assis_applaudir(i):
    a = balle(i, 16)
    r = _assis(a, 0.0)
    r["tete"] = [(X, 0.05 + 0.03 * a), (Y, 0.04 * a)]
    r.update(_claquer(i, 1.240, 0.235))
    return r


def assis_au_volant(i):
    """Les deux mains sur le volant, un œil dans le rétroviseur de temps en temps."""
    a = balle(i, 96)
    regard = suivi([(1, (0.0,)), (56, (0.0,)), (62, (1.0,)), (74, (1.0,)), (80, (0.0,)), (97, (0.0,))], i)[0]
    r = _assis(a, 0.10)
    r["tete"] = [(X, 0.02 + 0.10 * regard), (Z, -0.45 * regard + 0.04 * a)]
    r.update(main_vers("G", (0.165, 0.400, 1.130 + 0.012 * a), (0.9, -0.2, -0.8), 0.3))
    r.update(main_vers("D", (0.165, 0.400, 1.130 - 0.012 * a), (0.9, -0.2, -0.8), 0.3))
    return r


def hausser(i):
    """Il hausse les épaules, paumes au ciel."""
    t = suivi([(1, (0.0,)), (8, (1.0,)), (20, (1.0,)), (29, (0.0,))], i)[0]
    r = pose_debout(0.0)
    r["torse"] = [(X, 0.05 * t), (Y, -0.052 * (1 - t))]
    r["tete"] = [(X, 0.02), (Y, 0.03 + 0.20 * t)]
    r.update(main_vers("G", entre(PEND_G, (0.385, 0.200, 1.165), t), entre(ARRIERE, (0.1, -0.5, -1.0), t), 2.4 * t))
    r.update(main_vers("D", entre(PEND_D, (0.385, 0.200, 1.165), t), entre(ARRIERE, (0.1, -0.5, -1.0), t), 2.4 * t))
    return r


def surpris(i):
    """Un petit bond en arrière, les mains devant soi."""
    t = suivi([(1, (0.0,)), (5, (1.0,)), (15, (1.0,)), (25, (0.0,))], i)[0]
    saut = 0.075 * math.sin(math.pi * max(0.0, min(1.0, (i - 1) / 7.0)))
    r = {**debout(0.16 * t, -0.12 * t), "torse": [(X, 0.20 * t)], "tete": [(X, 0.02 - 0.10 * t)]}
    r["haut"] += saut
    r["arriere"] = 0.06 * t
    r.update(main_vers("G", entre(PEND_G, (0.260, 0.250, 1.330), t), entre(ARRIERE, (0.9, -0.2, -0.7), t), 1.5 * t))
    r.update(main_vers("D", entre(PEND_D, (0.260, 0.250, 1.330), t), entre(ARRIERE, (0.9, -0.2, -0.7), t), 1.5 * t))
    return r


def content(i):
    """Un saut de joie, le poing en l'air."""
    t = suivi([(1, (0.0,)), (6, (1.0,)), (20, (1.0,)), (29, (0.0,))], i)[0]
    elan = 0.30 * math.sin(math.pi * max(0.0, min(1.0, (i - 1) / 6.0)))
    vol = 0.17 * math.sin(math.pi * max(0.0, min(1.0, (i - 6) / 10.0)))
    r = {**debout(elan + 0.10 * (vol > 0.0)), "torse": [(X, 0.10 * t)], "tete": [(X, 0.12 * t)]}
    r["haut"] += vol
    r.update(main_vers("G", entre(PEND_G, (0.285, 0.060, 1.780), t), entre(ARRIERE, (1.0, 0.2, 0.2), t)))
    r.update(main_vers("D", entre(PEND_D, (0.200, 0.180, 1.130), t), entre(ARRIERE, (1.0, -0.6, -0.4), t)))
    return r


def pointer(i):
    """Le bras tendu vers ce qu'il montre, un coup d'œil derrière lui."""
    t = suivi([(1, (0.0,)), (9, (1.0,)), (30, (1.0,)), (41, (0.0,))], i)[0]
    r = pose_debout(0.0)
    r["torse"] = [(X, -0.03 * t), (Y, -0.052), (Z, -0.22 * t)]
    r["tete"] = [(X, 0.02), (Y, 0.03), (Z, -0.18 * t)]
    r.update(main_vers("G", entre(PEND_G, (0.330, 0.470, 1.370), t), entre(ARRIERE, (0.6, -0.1, -1.0), t), 0.4 * t))
    r.update(main_vers("D", PEND_D, ARRIERE))
    return r


def tamponner(i):
    """Le coup de tampon de Madame Tampon : élan, choc, contrôle du résultat."""
    haut = suivi([(1, (0.0,)), (12, (1.0,)), (16, (1.0,)), (19, (0.15,)), (34, (0.15,)), (49, (0.0,))], i)[0]
    r = pose_debout(0.0)
    r["torse"] = [(X, -0.10 + 0.14 * haut), (Y, -0.03)]
    r["tete"] = [(X, -0.22 + 0.10 * haut), (Y, 0.03)]
    r.update(main_vers("G", (0.190, 0.300 - 0.05 * haut, 1.060 + 0.310 * haut), (1.0, -0.5, -0.4), 0.2))
    r.update(main_vers("D", (0.120, 0.300, 1.030), (0.8, -0.6, -0.8), 1.3))
    return r


def servir(i):
    """Derrière le comptoir : les mains à plat, puis un geste vers les étagères."""
    a = balle(i, 120)
    t = suivi([(1, (0.0,)), (50, (0.0,)), (62, (1.0,)), (86, (1.0,)), (98, (0.0,)), (121, (0.0,))], i)[0]
    r = pose_debout(a)
    r["torse"] = [(X, -0.08 + 0.015 * a), (Z, 0.18 * t)]
    r["tete"] = [(X, 0.04), (Z, 0.30 * t), (Y, 0.05 * a)]
    r.update(main_vers("G", (0.190, 0.300, 1.030), (1.0, -0.5, -0.3), 0.2))
    r.update(main_vers("D", entre((0.190, 0.290, 1.030), (0.440, 0.250, 1.290), t), (1.0, -0.4, -0.5), 1.4 * t))
    return r


def selfie(i):
    """Clovis Click : la perche tenue haut, l'autre main en signe de victoire."""
    a, b = balle(i, 72), balle(i, 36)
    r = pose_debout(a, 0.030)
    r["torse"] = [(X, 0.03), (Y, -0.09), (Z, 0.14 + 0.05 * a)]
    r["tete"] = [(X, 0.07), (Y, 0.14 + 0.04 * b), (Z, 0.06 * a)]
    r.update(main_vers("D", (0.275 + 0.01 * a, 0.100, 0.850 + 0.012 * b), (0.4, -1.0, -0.1)))
    r.update(main_vers("G", (0.215, 0.190, 1.430 + 0.012 * b), (0.9, -0.1, -0.8), 1.3))
    return r


def valse(i):
    """Léon : la valse, seul. Le dos droit, un bras arrondi autour de quelqu'un qui n'est pas venu, l'autre main qui
    tient la sienne. Un, deux, trois : on descend sur le premier temps, on se hausse sur les deux autres."""
    tour, pas, temps = balle(i, 96), balle(i, 48), abs(balle(i, 32))
    r = debout(0.13 - 0.09 * temps, 0.17 * pas)
    r["haut"] += 0.022 * temps
    r["cote"] = 0.13 * tour
    r["bassin"] = [(Z, 0.60 * balle(i, 96, 0.22))]
    r["torse"] = [(X, 0.035), (Y, 0.06 * tour), (Z, 0.08 * tour)]
    r["tete"] = [(X, 0.06), (Y, -0.07 * tour), (Z, 0.20)]
    r.update(main_vers("D", (0.43, 0.17, 1.37 + 0.012 * temps), (0.3, -0.5, -1.0), 0.4))
    r.update(main_vers("G", (0.03, 0.33, 1.21), (1.0, -0.15, -0.35), 0.1))
    return r


def peindre(i):
    """Camille : quelques touches sur la toile, puis il se recule pour juger. La lumière a encore bougé."""
    a = balle(i, 144)
    t = suivi([(1, (0.0,)), (72, (0.0,)), (86, (1.0,)), (124, (1.0,)), (138, (0.0,)), (145, (0.0,))], i)[0]
    touche = balle(i, 18) * (1.0 - t)
    r = pose_debout(a)
    r["torse"] = [(X, -0.05 + 0.13 * t), (Y, -0.04), (Z, -0.05 + 0.10 * t)]
    r["tete"] = [(X, 0.02 - 0.06 * t), (Y, 0.03 + 0.16 * t), (Z, 0.04 - 0.10 * t)]
    # Il est gaucher : le pinceau est du côté « D » du squelette, la palette de l'autre (voisins.py).
    r.update(main_vers("D", entre((0.165 + 0.035 * touche, 0.410, 1.275 + 0.055 * touche), (0.240, 0.200, 1.020), t), (1.0, -0.5, -0.5), 0.3))
    r.update(main_vers("G", (0.200, 0.225, 1.020), (0.9, -0.6, -0.4), 1.2))
    return r


def mains_dos(i):
    """Les mains dans le dos, le buste un peu en avant : celui qui regarde travailler les autres, et qui hoche la tête."""
    a = balle(i, 120)
    r = pose_debout(a, 0.018)
    r["torse"] = [(X, -0.10 + 0.015 * a), (Y, -0.03)]
    r["tete"] = [(X, -0.08 + 0.05 * balle(i, 40)), (Y, 0.03), (Z, 0.12 * balle(i, 120, 0.2))]
    r.update(main_vers("G", (0.060, -0.150, 0.930), (1.0, -0.8, 0.3)))
    r.update(main_vers("D", (0.050, -0.160, 0.915), (1.0, -0.8, 0.3)))
    return r


def crier(i):
    """Sélim : la main en porte-voix, le buste en arrière, et le prix part jusqu'au bout de la rue."""
    t = suivi([(1, (0.0,)), (10, (1.0,)), (46, (1.0,)), (58, (0.0,)), (73, (0.0,))], i)[0]
    b = balle(i, 12)
    r = pose_debout(0.3 * b)
    r["torse"] = [(X, 0.10 * t), (Y, -0.03), (Z, 0.10 * t)]
    r["tete"] = [(X, 0.15 * t + 0.02 * b * t), (Y, 0.03)]
    r.update(main_vers("G", entre(PEND_G, (0.130, 0.150, 1.395), t), (0.5, 0.25, -1.0), 0.5 * t))
    r.update(main_vers("D", entre(PEND_D, (0.200, 0.050, 1.030), t), (1.0, -0.7, 0.1), -0.6 * t))
    return r


# nom -> (durée en images, fonction, pas entre deux clés)
GESTES = {"garde": (24, garde, 2), "frapper": (23, frapper, 1), "touche": (10, touche, 1), "assomme": (48, assomme, 3),
          "mains": (8, mains, 1), "rire": (10, rire, 1), "siffler": (23, siffler, 1), "telephone": (24, telephone, 2),
          "tendre": (27, tendre, 1),
          "parler": (72, parler, 3), "expliquer": (64, expliquer, 4), "bras_croises": (96, bras_croises, 8), "mains_hanches": (96, mains_hanches, 8),
          "regarder_autour": (120, regarder_autour, 4), "col": (48, col, 2), "saluer": (42, saluer, 1), "reverence": (40, reverence, 2),
          "applaudir": (16, applaudir, 1), "assis": (96, assis, 8), "assis_applaudir": (16, assis_applaudir, 1), "volant": (96, assis_au_volant, 4),
          "hausser": (28, hausser, 2), "surpris": (24, surpris, 1), "content": (28, content, 1), "pointer": (40, pointer, 2),
          "tamponner": (48, tamponner, 1), "servir": (120, servir, 4), "selfie": (72, selfie, 4),
          "valse": (96, valse, 2), "peindre": (144, peindre, 2), "mains_dos": (120, mains_dos, 8), "crier": (72, crier, 2)}


def fabriquer(dossier):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.fps = 24
    maillage = bpy.data.meshes.new("Personnage")
    maillage.from_pydata([(0, 0, 1.0), (0.001, 0, 1.0), (0, 0.001, 1.0)], [], [(0, 1, 2)])
    objet = bpy.data.objects.new("Personnage", maillage)
    scene.collection.objects.link(objet)
    objet.vertex_groups.new(name="bassin").add([0, 1, 2], 1.0, "REPLACE")
    squelette = squelette_de(scene, objet)
    for nom, (duree, fonction, pas) in GESTES.items():
        action = bpy.data.actions.new(nom)
        squelette.animation_data.action = action
        for image in list(range(1, duree + 1, pas)) + [duree + 1]:
            p = fonction(image)
            poser(squelette, p, (p.get("cote", 0.0), p.get("haut", 0.0), -p.get("arriere", 0.0)), image)
        piste = squelette.animation_data.nla_tracks.new()
        piste.name = nom
        piste.strips.new(nom, 1, action)
        squelette.animation_data.action = None
        poser(squelette, {}, (0, 0))
    sortie = os.path.join(dossier, "anime_gestes.glb")
    bpy.ops.export_scene.gltf(filepath=sortie, export_format="GLB", export_yup=True, export_skins=True, export_materials="NONE",
                              export_animations=True, export_animation_mode="NLA_TRACKS", export_force_sampling=True)
    return os.path.getsize(sortie)


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    print("anime_gestes.glb : %d Ko, %s" % (fabriquer(args[0] if args else "modeles") // 1024, ", ".join(GESTES)))
