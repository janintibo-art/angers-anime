"""Le cheval du manège, et ses allures.

Utilisation :  python3 outils/blender/chevaux.py modeles
Sortie : modeles/cheval.glb, un seul cheval pour toute l'écurie. Ce qui change d'un cheval à l'autre ne se modèle
pas : la robe se peint au chargement (scripts/cheval.gd remplace les six couleurs-clés ci-dessous), la taille est
celle du nœud.

Le cheval regarde vers +Y (donc -Z dans le jeu), ses sabots sont posés à z = 0, le garrot est à 1,52 m.
Squelette : « corps » (l'arrière-main, la racine), « avant » (le poitrail), l'encolure en deux os, la tête, les
oreilles, la queue en trois os, la selle (le roi s'y assoit), et quatre os par patte.

Animations (24 images par seconde) :
  repos    debout, un postérieur au repos, les oreilles qui tournent (en boucle) ;
  broute   la tête dans l'herbe (en boucle) ;
  pas, trot, galop   les sabots posés ne glissent pas : on décide où ils touchent, la patte suit (en boucle) ;
  en_l_air les antérieurs repliés, les postérieurs tendus (en boucle, pendant un saut) ;
  cabre    il se dresse et bat l'air (une fois) ;
  hennit   la tête haute, puis il s'ébroue (une fois).
La vitesse où chaque allure colle au sol est écrite à la fin, et rangée dans donnees/chevaux.json par celui qui
lance ce script : « allures ».
"""
import math
import os
import sys

import bpy
from mathutils import Quaternion, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from corps import UNI, X, Y, Z, Anneau, Corps, entre, lisse  # noqa: E402

# Les couleurs-clés : le jeu les remplace par celles de chaque robe. Rien d'autre ne doit leur ressembler.
ROBE, CRINS, BALZANE, LISTE, SABOT, MUSEAU = 0xFF0000, 0x00FF00, 0x0000FF, 0xFFFF00, 0x00FFFF, 0xFF00FF
CUIR, CUIR_CLAIR, TAPIS, GALON, FER, OEIL, ECLAT, NASEAU = 0x6B3A1E, 0x9A5A2E, 0x2F4E8A, 0xE9C46A, 0x8E939C, 0x1A1418, 0xFDFDFD, 0x2A1E1E

IMAGES = 24.0

# --- Le squelette ---------------------------------------------------------------------------------
# Les pattes, de profil (avant, haut) : pivot, coude ou grasset, genou ou jarret, boulet, pince.
ANT = [(0.70, 1.30), (0.58, 0.93), (0.60, 0.50), (0.60, 0.16), (0.70, 0.0)]
POST = [(-0.50, 1.28), (-0.36, 0.96), (-0.72, 0.58), (-0.66, 0.17), (-0.55, 0.0)]
ECART_ANT, ECART_POST = 0.17, 0.18
OS_ANT = ("epaule", "bras", "canon_ant", "pied_ant")
OS_POST = ("cuisse", "jambe", "canon_post", "pied_post")
TETE_CORPS, TETE_AVANT = (-0.10, 1.20), (0.15, 1.25)
ENCOLURE = [(0.66, 1.30), (0.88, 1.62), (1.10, 1.98), (1.50, 1.54)]      # base, milieu, nuque, bout du nez
QUEUE = [(-0.86, 1.36), (-0.98, 1.10), (-1.04, 0.80), (-1.02, 0.52)]
SELLE = (0.12, 1.50)

SQUELETTE = {
    "corps": ((0, TETE_CORPS[0], TETE_CORPS[1]), (0, 0.15, TETE_CORPS[1]), None),
    "avant": ((0, TETE_AVANT[0], TETE_AVANT[1]), (0, 0.55, TETE_AVANT[1]), "corps"),
    "encolure1": ((0, *ENCOLURE[0]), (0, *ENCOLURE[1]), "avant"),
    "encolure2": ((0, *ENCOLURE[1]), (0, *ENCOLURE[2]), "encolure1"),
    "tete": ((0, *ENCOLURE[2]), (0, *ENCOLURE[3]), "encolure2"),
    "queue1": ((0, *QUEUE[0]), (0, *QUEUE[1]), "corps"),
    "queue2": ((0, *QUEUE[1]), (0, *QUEUE[2]), "queue1"),
    "queue3": ((0, *QUEUE[2]), (0, *QUEUE[3]), "queue2"),
    "selle": ((0, SELLE[0], SELLE[1]), (0, SELLE[0], SELLE[1] + 0.2), "corps"),
}
for _c, _sx in (("G", 1.0), ("D", -1.0)):
    SQUELETTE["oreille_" + _c] = ((_sx * 0.065, 1.075, 2.03), (_sx * 0.085, 1.07, 2.20), "tete")
    for _noms, _pts, _ecart, _parent in ((OS_ANT, ANT, ECART_ANT, "avant"), (OS_POST, POST, ECART_POST, "corps")):
        for _k, _nom in enumerate(_noms):
            SQUELETTE["%s_%s" % (_nom, _c)] = ((_sx * _ecart, *_pts[_k]), (_sx * _ecart, *_pts[_k + 1]),
                                               _parent if _k == 0 else "%s_%s" % (_noms[_k - 1], _c))


def part_avant(y):
    """De l'arrière-main au poitrail : ce qui suit l'os « avant »."""
    return lisse((y + 0.25) / 0.60)


def du_tronc(y):
    k = part_avant(y)
    return {"corps": 1.0 - k, "avant": k}


# --- Le maillage ------------------------------------------------------------------------------------

def tronc(m):
    # y, hauteur du milieu, demi-largeur, demi-hauteur
    tranches = [(-0.865, 1.30, 0.09, 0.12), (-0.80, 1.27, 0.20, 0.235), (-0.68, 1.24, 0.262, 0.295), (-0.50, 1.22, 0.285, 0.315),
                (-0.30, 1.20, 0.287, 0.300), (-0.05, 1.172, 0.297, 0.303), (0.20, 1.167, 0.290, 0.313), (0.42, 1.19, 0.262, 0.335),
                (0.60, 1.20, 0.236, 0.318), (0.76, 1.20, 0.196, 0.268), (0.865, 1.20, 0.11, 0.16)]

    def relief(angle, rang, t):
        # Le dos est plus étroit que le ventre : un œuf, la pointe en haut.
        return 1.0 - 0.10 * max(0.0, math.cos(angle)) ** 2 * (1.0 if 1 < rang < 9 else 0.4)

    m.volume([Anneau((0, y, z), rx, ry, du_tronc(y), 2.15, ax=X, ay=Z) for y, z, rx, ry in tranches], ROBE, UNI, 16, (True, True),
             relief=relief, bombe=0.03)
    return tranches


def dos(tranches, y):
    """La hauteur du dos à cet endroit, et la demi-largeur du tronc."""
    for (y0, z0, rx0, ry0), (y1, z1, rx1, ry1) in zip(tranches, tranches[1:]):
        if y0 <= y <= y1:
            t = (y - y0) / (y1 - y0)
            return entre(z0 + ry0 * 0.90, z1 + ry1 * 0.90, t), entre(rx0, rx1, t), entre(z0, z1, t), entre(ry0, ry1, t)
    return 1.5, 0.28, 1.2, 0.3


def encolure(m):
    tranches = [((0.56, 1.20), 0.20, 0.31, {"avant": 1.0}), ((0.70, 1.385), 0.165, 0.275, {"avant": 0.6, "encolure1": 0.4}),
                ((0.83, 1.575), 0.125, 0.215, {"encolure1": 1.0}), ((0.945, 1.76), 0.100, 0.172, {"encolure1": 0.5, "encolure2": 0.5}),
                ((1.035, 1.905), 0.088, 0.148, {"encolure2": 1.0}), ((1.10, 2.00), 0.080, 0.125, {"encolure2": 0.45, "tete": 0.55})]
    # Une encolure de dessin animé : plus forte que nature, sauf à sa base, qui se fond dans le poitrail.
    tranches = [(c, rx * (1.0 if i == 0 else 1.10), ry * (1.0 if i == 0 else 1.06), w) for i, (c, rx, ry, w) in enumerate(tranches)]
    m.volume([Anneau((0, y, z), rx, ry, w, 2.0) for (y, z), rx, ry, w in tranches], ROBE, UNI, 12, (False, True), bombe=0.03)
    return tranches


def tete(m):
    tranches = [((1.082, 1.998), 0.082, 0.098, ROBE), ((1.130, 1.930), 0.104, 0.146, ROBE), ((1.200, 1.850), 0.108, 0.158, ROBE),
                ((1.290, 1.745), 0.092, 0.134, ROBE), ((1.372, 1.648), 0.073, 0.106, ROBE), ((1.392, 1.624), 0.071, 0.102, MUSEAU),
                ((1.455, 1.555), 0.070, 0.096, MUSEAU), ((1.500, 1.502), 0.058, 0.074, MUSEAU)]
    m.volume([Anneau((0, y, z), rx, ry, "tete", 2.3, couleur=c) for (y, z), rx, ry, c in tranches], ROBE, UNI, 12, (True, True), bombe=0.028)
    face = Vector((0, 0.773, 0.634))            # où regarde le chanfrein
    # La liste : une bande claire du front aux naseaux, posée sur le chanfrein.
    m.lame([(0, 1.150, 2.050), (0, 1.262, 1.940), (0, 1.352, 1.822), (0, 1.424, 1.722)], (0.030, 0.034, 0.016), 0.012, LISTE, "tete",
           vers=face, zone=UNI, etapes=6, bout_carre=True)
    for sx in (1.0, -1.0):
        # De grands yeux sombres, un éclat blanc en haut : c'est un cheval de dessin animé.
        m.boule((sx * 0.097, 1.218, 1.880), (0.017, 0.052, 0.058), OEIL, "tete", 10, 8)
        m.boule((sx * 0.110, 1.236, 1.904), (0.007, 0.016, 0.017), ECLAT, "tete", 6, 4)
        m.boule((sx * 0.046, 1.506, 1.548), (0.014, 0.011, 0.019), NASEAU, "tete", 6, 4)
        os_ = "oreille_" + ("G" if sx > 0 else "D")
        m.volume([Anneau((sx * 0.062, 1.078, 2.020), 0.036, 0.026, {"tete": 0.6, os_: 0.4}), Anneau((sx * 0.070, 1.074, 2.085), 0.034, 0.022, os_),
                  Anneau((sx * 0.080, 1.070, 2.160), 0.020, 0.014, os_), Anneau((sx * 0.086, 1.068, 2.205), 0.004, 0.004, os_)],
                 ROBE, UNI, 8, (False, True), bombe=0.004)
    # Le toupet, entre les oreilles.
    for dx, long in ((-0.028, 0.86), (0.0, 1.0), (0.030, 0.78)):
        m.lame([(dx, 1.075, 2.065), (dx * 1.3, 1.150, 2.070), (dx * 1.8, 1.215, 1.995 + 0.03 * (1 - long)), (dx * 2.2, 1.262, 1.985 - 0.10 * long)],
               (0.026, 0.030, 0.0), 0.016, CRINS, "tete", vers=face, zone=UNI, etapes=5)


def criniere(m, cou):
    """Une rangée de grandes mèches qui tombent du même côté, et la crête rase par-dessous."""
    n = 10
    for i in range(n):
        t = (i + 0.35) / n
        # Le haut de l'encolure, de la nuque (t = 0) au garrot (t = 1).
        k = (1.0 - t) * (len(cou) - 1)
        a, b = cou[min(len(cou) - 2, int(k))], cou[min(len(cou) - 1, int(k) + 1)]
        f = k - min(len(cou) - 2, int(k))
        (y, z), ry = (entre(a[0][0], b[0][0], f), entre(a[0][1], b[0][1], f)), entre(a[2], b[2], f)
        crete = Vector((0, y - 0.82 * ry, z + 0.57 * ry))           # l'anneau est penché : sa crête est en arrière et en haut
        poids = {}
        for os_, part in list(a[3].items()) + list(b[3].items()):
            poids[os_] = poids.get(os_, 0.0) + part * (1.0 - f if (os_, part) in a[3].items() else f)
        long = 0.30 + 0.07 * math.sin(i * 2.4) + 0.05 * t
        tombe = Vector((0.115, -0.03 - 0.02 * math.sin(i * 1.7), -long))
        m.lame([crete + Vector((0.0, 0, 0.012)), crete + Vector((0.055, -0.005, 0.0)), crete + tombe * 0.55 + Vector((0.035, 0, 0)), crete + tombe],
               (0.050, 0.060, 0.0), 0.020, CRINS, poids, vers=(1.0, 0.0, 0.25), zone=UNI, etapes=5)
    m.volume([Anneau((0, y - 0.80 * ry, z + 0.555 * ry), 0.030, 0.034, w) for (y, z), _rx, ry, w in cou[1:]], CRINS, UNI, 6, (True, True), bombe=0.01)


def queue(m):
    chemin = [((-0.845, 1.385), 0.045, "queue1"), ((-0.955, 1.300), 0.068, "queue1"), ((-1.045, 1.060), 0.092, {"queue1": 0.5, "queue2": 0.5}),
              ((-1.065, 0.800), 0.098, {"queue2": 0.6, "queue3": 0.4}), ((-1.040, 0.560), 0.074, "queue3"), ((-1.005, 0.400), 0.030, "queue3")]
    m.volume([Anneau((0, y, z), r * 0.92, r, w) for (y, z), r, w in chemin], CRINS, UNI, 9, (True, True), bombe=0.05)
    for dx, bas in ((-0.045, 0.30), (0.0, 0.24), (0.05, 0.33)):
        m.lame([(dx * 0.4, -1.062, 0.74), (dx, -1.055, 0.56), (dx * 1.3, -1.02, 0.42), (dx * 1.5, -0.985, bas)], (0.050, 0.052, 0.0), 0.030, CRINS,
               "queue3", vers=(0.0, -1.0, 0.1), zone=UNI, etapes=5)


def pattes(m):
    for cote, sx in (("G", 1.0), ("D", -1.0)):
        e, b, c, p = ("%s_%s" % (n, cote) for n in OS_ANT)
        ant = [((0.600, 1.10), 0.086, 0.150, {"avant": 0.6, e: 0.4}, ROBE), ((0.600, 0.97), 0.080, 0.130, {e: 0.7, b: 0.3}, ROBE),
               ((0.605, 0.86), 0.068, 0.100, {b: 0.9, e: 0.1}, ROBE), ((0.612, 0.70), 0.054, 0.072, {b: 1.0}, ROBE),
               ((0.618, 0.57), 0.047, 0.058, {b: 0.8, c: 0.2}, ROBE), ((0.622, 0.50), 0.050, 0.060, {b: 0.5, c: 0.5}, ROBE),
               ((0.620, 0.43), 0.040, 0.047, {c: 0.85, b: 0.15}, ROBE), ((0.620, 0.405), 0.039, 0.046, {c: 0.9, b: 0.1}, BALZANE),
               ((0.620, 0.30), 0.034, 0.040, {c: 1.0}, BALZANE), ((0.622, 0.20), 0.036, 0.044, {c: 0.8, p: 0.2}, BALZANE),
               ((0.626, 0.155), 0.044, 0.052, {c: 0.5, p: 0.5}, BALZANE), ((0.640, 0.105), 0.038, 0.044, {p: 1.0}, BALZANE),
               ((0.652, 0.075), 0.042, 0.050, {p: 1.0}, BALZANE)]
        m.volume([Anneau((sx * ECART_ANT * (1.09 if z > 0.9 else 1.0), y, z), rx, ry, w, 2.0, couleur=teinte) for (y, z), rx, ry, w, teinte in ant],
                 ROBE, UNI, 10)
        m.volume([Anneau((sx * ECART_ANT, 0.652, 0.076), 0.045, 0.053, p), Anneau((sx * ECART_ANT, 0.660, 0.040), 0.052, 0.061, p),
                  Anneau((sx * ECART_ANT, 0.666, 0.0), 0.058, 0.067, p)], SABOT, UNI, 10, (False, True))
        e, b, c, p = ("%s_%s" % (n, cote) for n in OS_POST)
        post = [((-0.520, 1.20), 0.100, 0.220, {"corps": 0.65, e: 0.35}, ROBE), ((-0.460, 1.06), 0.098, 0.200, {e: 0.8, "corps": 0.2}, ROBE),
                ((-0.420, 0.95), 0.085, 0.165, {e: 0.7, b: 0.3}, ROBE), ((-0.500, 0.82), 0.066, 0.115, {b: 0.9, e: 0.1}, ROBE),
                ((-0.600, 0.70), 0.052, 0.080, {b: 1.0}, ROBE), ((-0.680, 0.61), 0.046, 0.064, {b: 0.6, c: 0.4}, ROBE),
                ((-0.705, 0.555), 0.046, 0.060, {b: 0.35, c: 0.65}, ROBE), ((-0.697, 0.475), 0.038, 0.046, {c: 1.0}, ROBE),
                ((-0.695, 0.450), 0.037, 0.045, {c: 1.0}, BALZANE), ((-0.680, 0.32), 0.035, 0.041, {c: 1.0}, BALZANE),
                ((-0.668, 0.21), 0.037, 0.045, {c: 0.8, p: 0.2}, BALZANE), ((-0.660, 0.165), 0.045, 0.053, {c: 0.5, p: 0.5}, BALZANE),
                ((-0.640, 0.110), 0.039, 0.045, {p: 1.0}, BALZANE), ((-0.625, 0.078), 0.043, 0.051, {p: 1.0}, BALZANE)]
        m.volume([Anneau((sx * ECART_POST * (1.06 if z > 0.9 else 1.0), y, z), rx, ry, w, 2.0, couleur=teinte) for (y, z), rx, ry, w, teinte in post],
                 ROBE, UNI, 10)
        m.volume([Anneau((sx * ECART_POST, -0.625, 0.079), 0.046, 0.054, p), Anneau((sx * ECART_POST, -0.616, 0.040), 0.053, 0.062, p),
                  Anneau((sx * ECART_POST, -0.608, 0.0), 0.058, 0.067, p)], SABOT, UNI, 10, (False, True))


def bande(m, tranches, y0, y1, gonfle, couleur, jusqu_a=None, pas=3):
    """Une bande qui épouse le tronc de y0 à y1 ; `jusqu_a` : ne garde que ce qui est plus haut (un tapis, pas une sangle)."""
    anneaux = []
    for k in range(pas + 1):
        y = entre(y0, y1, k / pas)
        _haut, rx, z, ry = dos(tranches, y)
        anneaux.append(Anneau((0, y, z), rx + gonfle, ry + gonfle, du_tronc(y), 2.15, ax=X, ay=Z))
    _rangs, faces = m.volume(anneaux, couleur, UNI, 16, relief=lambda a, r, t: 1.0 - 0.10 * max(0.0, math.cos(a)) ** 2)
    if jusqu_a is not None:
        import bmesh
        bmesh.ops.delete(m.bm, geom=[f for f in faces if f.calc_center_median().z < jusqu_a], context="FACES")


def harnais(m, tranches):
    bande(m, tranches, -0.16, 0.44, 0.010, TAPIS, 1.13, 4)
    bande(m, tranches, -0.185, -0.155, 0.013, GALON, 1.12, 1)
    bande(m, tranches, 0.435, 0.465, 0.013, GALON, 1.12, 1)
    bande(m, tranches, 0.17, 0.235, 0.014, CUIR_CLAIR)
    selle = [(-0.125, 1.525, 0.10, 0.030), (-0.085, 1.535, 0.170, 0.050), (0.02, 1.512, 0.200, 0.040), (0.14, 1.512, 0.200, 0.038),
             (0.26, 1.530, 0.180, 0.045), (0.33, 1.560, 0.110, 0.050), (0.36, 1.565, 0.05, 0.030)]
    m.volume([Anneau((0, y, z), rx, ry, du_tronc(y), 2.6, ax=X, ay=Z) for y, z, rx, ry in selle], CUIR, UNI, 12, (True, True), bombe=0.015)
    for sx in (1.0, -1.0):
        m.boule((sx * 0.262, 0.13, 1.30), (0.040, 0.175, 0.225), CUIR, du_tronc(0.13), 10, 8)
        m.tube((sx * 0.300, 0.16, 1.30), (sx * 0.325, 0.17, 0.93), 0.012, 0.012, CUIR_CLAIR, du_tronc(0.16), 6)
        m.boule((sx * 0.328, 0.17, 0.895), (0.014, 0.046, 0.040), FER, du_tronc(0.16), 8, 6)
        # Le bridon : montants, frontal, et les rênes posées sur l'encolure.
        m.tube((sx * 0.100, 1.150, 1.975), (sx * 0.078, 1.392, 1.665), 0.009, 0.009, CUIR, "tete", 5)
        m.boule((sx * 0.076, 1.405, 1.645), (0.012, 0.022, 0.022), FER, "tete", 6, 4)
        renes = [((sx * 0.078, 1.405, 1.640), "tete"), ((sx * 0.125, 1.180, 1.700), {"encolure2": 0.7, "tete": 0.3}),
                 ((sx * 0.150, 0.930, 1.690), {"encolure1": 0.8, "encolure2": 0.2}), ((sx * 0.130, 0.700, 1.640), {"encolure1": 0.4, "avant": 0.6}),
                 ((sx * 0.045, 0.520, 1.600), "avant"), ((0.0, 0.470, 1.590), "avant")]
        m.volume([Anneau(c, 0.009, 0.009, w) for c, w in renes], CUIR, UNI, 5)
    m.volume([Anneau((0, 1.372, 1.648), 0.079, 0.112, "tete", 2.3), Anneau((0, 1.392, 1.624), 0.077, 0.108, "tete", 2.3)], CUIR, UNI, 12)
    m.volume([Anneau((0, 1.140, 1.990), 0.106, 0.060, "tete", 2.3, ax=X, ay=Vector((0, 0.773, 0.634))),
              Anneau((0, 1.160, 1.966), 0.108, 0.062, "tete", 2.3, ax=X, ay=Vector((0, 0.773, 0.634)))], CUIR, UNI, 12)


def construire():
    m = Corps()
    for nom in SQUELETTE:
        m._indice(nom)
    tranches = tronc(m)
    cou = encolure(m)
    tete(m)
    criniere(m, cou)
    queue(m)
    pattes(m)
    harnais(m, tranches)
    # Style anime : la tête est un peu plus grosse que nature, autour de la nuque.
    m.grossir_la_tete(1.14, 0.0, (0, ENCOLURE[2][0], ENCOLURE[2][1]))
    return m


# --- Les poses --------------------------------------------------------------------------------------

def ang(v):
    return math.atan2(v[1], v[0])


def tourner(v, a):
    return (v[0] * math.cos(a) - v[1] * math.sin(a), v[0] * math.sin(a) + v[1] * math.cos(a))


def plus(a, b):
    return (a[0] + b[0], a[1] + b[1])


def moins(a, b):
    return (a[0] - b[0], a[1] - b[1])


def long(v):
    return math.hypot(v[0], v[1])


def ecart(x):
    return (x + math.pi) % math.tau - math.pi


class Tronc:
    """Où sont les attaches des pattes quand le corps bouge : déplacement (avant, haut), tangage du corps, pli de l'avant."""

    def __init__(self, dy=0.0, dz=0.0, tangage=0.0, pli=0.0):
        self.d, self.tangage, self.pli = (dy, dz), tangage, pli

    def point(self, p, devant):
        if devant:
            p = plus(TETE_AVANT, tourner(moins(p, TETE_AVANT), self.pli))
        return plus(plus(TETE_CORPS, self.d), tourner(moins(p, TETE_CORPS), self.tangage))

    def tour(self, devant):
        return self.tangage + (self.pli if devant else 0.0)


def patte(devant, tronc, boulet, pente, plie=0.0):
    """Angles des quatre os d'une patte (autour de l'axe X du monde, relatifs au parent) pour amener le boulet au point
    voulu, le sabot penché de `pente`. `plie` : de combien le genou (ou le jarret) est fermé ; le reste se calcule : l'épaule
    et le coude devant, la hanche et le grasset derrière. À l'appui, le bas de la patte reste donc droit, comme chez un vrai
    cheval. Rend aussi ce qui manque de longueur."""
    pts = ANT if devant else POST
    p0 = tronc.point(pts[0], devant)
    haut, b1, b2 = moins(pts[1], pts[0]), moins(pts[2], pts[1]), moins(pts[3], pts[2])
    pli = -plie if devant else plie            # le canon part en arrière sous le genou, en avant sous le jarret
    bas = plus(b1, tourner(b2, pli))
    l0, l1 = long(haut), long(bas)
    vers = moins(boulet, p0)
    d = long(vers)
    trop = max(0.0, d - (l0 + l1 - 0.001))
    d = max(abs(l0 - l1) + 0.01, min(l0 + l1 - 0.001, d))
    a = math.acos(max(-1.0, min(1.0, (l0 * l0 + d * d - l1 * l1) / (2 * l0 * d))))
    dir0 = ang(vers) + (-a if devant else a)       # le coude est derrière la ligne, le grasset devant
    p1 = plus(p0, (l0 * math.cos(dir0), l0 * math.sin(dir0)))
    cible = plus(p0, (vers[0] * d / max(long(vers), 1e-6), vers[1] * d / max(long(vers), 1e-6)))
    d0, d1 = ecart(dir0 - ang(haut)), ecart(ang(moins(cible, p1)) - ang(bas))
    return [d0 - tronc.tour(devant), d1 - d0, pli, pente - (d1 + pli)], trop


def sabot_au_sol(devant, a, p):
    """Boulet (avant, haut) et pente du sabot à l'instant p (0 = le poser) d'un pied à l'appui."""
    pts = ANT if devant else POST
    pince = moins(pts[4], pts[3])
    talon = (pince[0] - 0.115, pince[1])
    sol = pts[3][0] + a["avant"][0 if devant else 1] - a["tour"] * p
    if p < 0.16 * a["pose"]:
        pente = a["talon"] * (1.0 - p / (0.16 * a["pose"]))
        t = tourner(talon, pente)
        return (sol + talon[0] - t[0], -t[1]), pente
    debut = 0.55 * a["pose"]
    if p < debut:
        return (sol, pts[3][1]), 0.0
    pente = -a["pince"] * ((p - debut) / (a["pose"] - debut)) ** 1.5
    t = tourner(pince, pente)
    return (sol + pince[0] - t[0], -t[1]), pente


def sabot(devant, a, p):
    """Boulet, pente du sabot et pli du genou (ou du jarret) à l'instant p de la foulée de ce pied."""
    p %= 1.0
    if p <= a["pose"]:
        return (*sabot_au_sol(devant, a, p), 0.0)
    # En l'air : du lever au poser suivant ; la patte se replie, puis se tend vers l'avant.
    q = (p - a["pose"]) / (1.0 - a["pose"])
    (y0, z0), f0 = sabot_au_sol(devant, a, a["pose"])
    (y1, z1), f1 = sabot_au_sol(devant, a, 0.0)
    v = -a["tour"] * (1.0 - a["pose"]) * a["suite"]
    h00, h10, h01, h11 = 2 * q ** 3 - 3 * q ** 2 + 1, q ** 3 - 2 * q ** 2 + q, -2 * q ** 3 + 3 * q ** 2, q ** 3 - q ** 2
    y = h00 * y0 + h10 * v + h01 * y1 + h11 * v
    k = 0 if devant else 1
    z = entre(z0, z1, lisse(q)) + a["levee"][k] * math.sin(math.pi * q ** 0.8) * (1.0 - 0.3 * q)
    pente = entre(f0, f1, lisse(q)) - a["replie"] * math.sin(math.pi * min(1.0, q * 1.2)) ** 0.8
    return (y, z), pente, a["plie"][k] * math.sin(math.pi * min(1.0, q * 1.08)) ** 0.9


# durée en images, sol parcouru par foulée, part de la foulée à l'appui, où se pose le boulet (antérieurs, postérieurs, devant sa
# place de repos), le poser de chaque pied (PG, AG, PD, AD), les angles du sabot, la levée et le pli (antérieurs, postérieurs),
# de combien le pied levé continue en arrière avant de revenir, et le corps.
ALLURES = {
    "pas": dict(duree=26, tour=1.44, pose=0.60, avant=(0.41, 0.44), temps=(0.0, 0.25, 0.5, 0.75), talon=0.10, pince=0.70, replie=0.35,
                levee=(0.07, 0.05), plie=(0.75, 0.45), suite=0.5, bas=-0.028, rebond=0.008),
    "trot": dict(duree=15, tour=2.70, pose=0.34, avant=(0.44, 0.47), temps=(0.0, 0.5, 0.5, 0.0), talon=0.04, pince=0.90, replie=0.55,
                 levee=(0.13, 0.09), plie=(1.35, 0.85), suite=0.4, bas=-0.040, rebond=0.028),
    "galop": dict(duree=11, tour=5.60, pose=0.22, avant=(0.64, 0.72), temps=(0.0, 0.34, 0.10, 0.46), talon=0.0, pince=1.05, replie=0.75,
                  levee=(0.20, 0.14), plie=(1.75, 1.20), suite=0.14, bas=-0.070, rebond=0.045),
}


def vitesse(nom):
    a = ALLURES[nom]
    return a["tour"] / (a["duree"] / IMAGES)


def os_de_patte(r, devant, cote, angles):
    for nom, a in zip(OS_ANT if devant else OS_POST, angles):
        r["%s_%s" % (nom, cote)] = [(X, a)]


def pose(nom, t):
    """Angles (os -> [(axe, angle)]) et déplacement du corps (côté, avant, haut) à l'instant t (0 à 1)."""
    r = {}
    phi = math.tau * t
    s = math.sin(phi)
    if nom in ALLURES:
        a = ALLURES[nom]
        roulis = 0.0
        if nom == "pas":
            tronc = Tronc(0.0, a["bas"] + a["rebond"] * math.cos(2 * phi + 0.6), 0.010 * math.sin(2 * phi), 0.0)
            r["encolure1"] = [(X, -0.16 + 0.055 * math.sin(2 * phi + 1.2))]
            r["encolure2"] = [(X, -0.05)]
            r["tete"] = [(X, 0.12 - 0.045 * math.sin(2 * phi + 1.2))]
            r["queue1"] = [(Z, 0.10 * s)]
            r["queue2"] = [(Z, 0.14 * math.sin(phi - 0.7))]
            r["queue3"] = [(Z, 0.16 * math.sin(phi - 1.4))]
            roulis = 0.020 * s
        elif nom == "trot":
            tronc = Tronc(0.0, a["bas"] + a["rebond"] * math.cos(2 * phi - 1.9), 0.008 * math.sin(2 * phi), 0.0)
            r["encolure1"] = [(X, -0.06 + 0.02 * math.sin(2 * phi))]
            r["tete"] = [(X, 0.10 - 0.02 * math.sin(2 * phi))]
            r["queue1"] = [(X, 0.30 + 0.06 * math.sin(2 * phi)), (Z, 0.06 * s)]
            r["queue2"] = [(X, 0.12 + 0.10 * math.sin(2 * phi - 0.8))]
            r["queue3"] = [(X, 0.10 + 0.14 * math.sin(2 * phi - 1.6))]
        else:
            # Le galop bascule : le nez monte quand les postérieurs poussent, l'avant plonge quand il se reçoit, et tout le
            # cheval est au plus haut quand plus rien ne touche terre.
            tronc = Tronc(0.0, a["bas"] + a["rebond"] * math.sin(phi - 3.77), 0.080 * math.sin(phi + 0.8), -0.05 * math.sin(phi + 0.4))
            r["encolure1"] = [(X, -0.34 - 0.10 * math.sin(phi + 0.6))]
            r["encolure2"] = [(X, -0.10)]
            r["tete"] = [(X, 0.30 + 0.06 * math.sin(phi + 0.6))]
            r["queue1"] = [(X, 0.95 + 0.10 * math.sin(phi - 0.5))]
            r["queue2"] = [(X, 0.30 + 0.16 * math.sin(phi - 1.3))]
            r["queue3"] = [(X, 0.22 + 0.22 * math.sin(phi - 2.1))]
            for cote in "GD":
                r["oreille_" + cote] = [(X, -0.55)]
        r["corps"] = [(X, tronc.tangage), (Y, roulis)]
        r["avant"] = [(X, tronc.pli)]
        for k, (devant, cote) in enumerate(((False, "G"), (True, "G"), (False, "D"), (True, "D"))):
            boulet, pente, plie = sabot(devant, a, t - a["temps"][k])
            angles, manque = patte(devant, tronc, boulet, pente, plie)
            if (t - a["temps"][k]) % 1.0 <= a["pose"]:
                pose.trop = max(pose.trop, manque)
            os_de_patte(r, devant, cote, angles)
        return r, (0.0, tronc.d[0], tronc.d[1])
    if nom == "repos":
        # Le poids sur trois pieds, le postérieur droit sur la pince ; il respire, ses oreilles tournent, la queue chasse une mouche.
        tronc = Tronc(0.0, -0.012 + 0.004 * s, 0.0, 0.0)
        r["corps"] = [(Y, 0.018)]
        r["encolure1"] = [(X, -0.10 + 0.015 * s), (Z, 0.05 * math.sin(phi * 0.5))]
        r["tete"] = [(X, 0.08 - 0.02 * s), (Z, 0.08 * math.sin(phi * 0.5))]
        r["oreille_G"] = [(Z, 0.5 * max(0.0, math.sin(2 * phi + 0.4)) ** 4), (X, -0.15 * max(0.0, math.sin(2 * phi + 0.4)) ** 4)]
        r["oreille_D"] = [(Z, -0.5 * max(0.0, math.sin(3 * phi + 2.0)) ** 6)]
        coup = max(0.0, math.sin(phi * 2 - 0.8)) ** 5
        r["queue1"] = [(Z, 0.42 * coup), (X, 0.10 * coup)]
        r["queue2"] = [(Z, 0.5 * max(0.0, math.sin(phi * 2 - 1.2)) ** 5)]
        r["queue3"] = [(Z, 0.5 * max(0.0, math.sin(phi * 2 - 1.6)) ** 5)]
        for devant, cote, boulet, pente, plie in ((True, "G", (ANT[3][0] + 0.02, ANT[3][1]), 0.0, 0.0), (True, "D", (ANT[3][0] - 0.03, ANT[3][1]), 0.0, 0.0),
                                                  (False, "G", (POST[3][0] - 0.02, POST[3][1]), 0.0, 0.0),
                                                  (False, "D", (POST[3][0] + 0.10, POST[3][1] + 0.060), -0.72, 0.30)):
            os_de_patte(r, devant, cote, patte(devant, tronc, boulet, pente, plie)[0])
        return r, (0.0, 0.0, tronc.d[1])
    if nom == "broute":
        # Un antérieur en avant, le garrot qui descend un peu, et le nez dans l'herbe ; il mâche, avance le nez, chasse les mouches.
        tronc = Tronc(0.0, -0.035, -0.030, -0.070)
        mache = math.sin(phi * 6)
        cherche = math.sin(phi)
        r["corps"] = [(X, tronc.tangage)]
        r["avant"] = [(X, tronc.pli)]
        r["encolure1"] = [(X, -1.30 + 0.03 * cherche)]
        r["encolure2"] = [(X, -0.50 + 0.04 * cherche), (Z, 0.10 * cherche)]
        r["tete"] = [(X, 0.44 + 0.035 * mache - 0.05 * cherche), (Z, 0.10 * cherche)]
        r["oreille_G"] = [(X, -0.35 * max(0.0, math.sin(2 * phi)) ** 3)]
        r["oreille_D"] = [(X, -0.35 * max(0.0, math.sin(2 * phi + 2.2)) ** 3)]
        r["queue1"] = [(Z, 0.45 * math.sin(2 * phi) ** 3)]
        r["queue2"] = [(Z, 0.5 * math.sin(2 * phi - 0.5) ** 3)]
        r["queue3"] = [(Z, 0.5 * math.sin(2 * phi - 1.0) ** 3)]
        for devant, cote, dy in ((True, "G", 0.24), (True, "D", -0.10), (False, "G", 0.05), (False, "D", -0.06)):
            pts = ANT if devant else POST
            os_de_patte(r, devant, cote, patte(devant, tronc, (pts[3][0] + dy, pts[3][1]), 0.0)[0])
        return r, (0.0, 0.0, tronc.d[1])
    if nom == "en_l_air":
        # Par-dessus la barre : les genoux au poitrail, les postérieurs qui traînent, l'encolure tendue.
        tronc = Tronc(0.0, 0.0, 0.10 + 0.02 * s, 0.03)
        r["corps"] = [(X, tronc.tangage)]
        r["avant"] = [(X, tronc.pli)]
        r["encolure1"] = [(X, -0.42)]
        r["encolure2"] = [(X, -0.12)]
        r["tete"] = [(X, 0.34)]
        r["queue1"] = [(X, 0.85 + 0.08 * s)]
        r["queue2"] = [(X, 0.25 + 0.10 * math.sin(phi - 0.8))]
        r["queue3"] = [(X, 0.20 + 0.12 * math.sin(phi - 1.6))]
        for cote, de in (("G", 0.0), ("D", 0.05)):
            r["oreille_" + cote] = [(X, -0.5)]
            os_de_patte(r, True, cote, patte(True, tronc, (ANT[3][0] + 0.26 + de, 0.80 + 0.02 * s), -1.2, 2.0)[0])
            os_de_patte(r, False, cote, patte(False, tronc, (POST[3][0] - 0.46 + de, 0.56 - 0.02 * s), -0.9, 0.55)[0])
        return r, (0.0, 0.0, 0.0)
    if nom == "cabre":
        # Il se dresse sur les postérieurs, bat l'air deux fois, et retombe. t : 0 à 1 sur toute la durée.
        monte = lisse(t / 0.28) * (1.0 - lisse((t - 0.72) / 0.28))
        tangage = 0.80 * monte
        # Le corps tourne autour des hanches : on déplace l'os du corps d'autant.
        bras = moins(TETE_CORPS, POST[0])
        d = moins(tourner(bras, tangage), bras)
        tronc = Tronc(d[0] - 0.14 * monte, d[1] - 0.06 * monte, tangage, 0.06 * monte)
        r["corps"] = [(X, tangage)]
        r["avant"] = [(X, tronc.pli)]
        r["encolure1"] = [(X, -0.10 - 0.30 * monte)]
        r["tete"] = [(X, 0.10 + 0.25 * monte)]
        r["queue1"] = [(X, -0.62 * monte)]
        r["queue2"] = [(X, -0.20 * monte)]
        bat = math.sin(math.tau * 2.0 * t)
        for cote, signe in (("G", 1.0), ("D", -1.0)):
            r["oreille_" + cote] = [(X, -0.5 * monte)]
            libre = plus(tronc.point(ANT[0], True), tourner((0.36, -0.50 + 0.10 * signe * bat), tangage))
            cible = (entre(ANT[3][0], libre[0], monte), entre(ANT[3][1], libre[1], monte))
            os_de_patte(r, True, cote, patte(True, tronc, cible, -0.9 * monte, (1.5 + 0.4 * signe * bat) * monte)[0])
            os_de_patte(r, False, cote, patte(False, tronc, (POST[3][0] + 0.05 * monte, POST[3][1]), 0.0)[0])
        return r, (0.0, tronc.d[0], tronc.d[1])
    if nom == "hennit":
        # La tête monte, tremble le temps du cri, puis il s'ébroue : l'encolure se secoue d'un côté à l'autre.
        haut = lisse(t / 0.2) * (1.0 - lisse((t - 0.55) / 0.15))
        cri = haut * math.sin(math.tau * 9 * t) * 0.03
        secoue = lisse((t - 0.62) / 0.08) * (1.0 - lisse((t - 0.9) / 0.1)) * math.sin(math.tau * 5 * t)
        tronc = Tronc(0.0, -0.012, 0.0, 0.0)
        r["encolure1"] = [(X, -0.10 + 0.22 * haut + cri), (Y, 0.16 * secoue)]
        r["encolure2"] = [(X, 0.12 * haut), (Y, 0.20 * secoue)]
        r["tete"] = [(X, 0.08 + 0.42 * haut + cri), (Y, 0.25 * secoue)]
        r["queue1"] = [(X, 0.35 * haut), (Z, 0.3 * secoue)]
        for cote in "GD":
            r["oreille_" + cote] = [(X, -0.45 * haut)]
            os_de_patte(r, True, cote, patte(True, tronc, ANT[3], 0.0)[0])
            os_de_patte(r, False, cote, patte(False, tronc, POST[3], 0.0)[0])
        return r, (0.0, 0.0, tronc.d[1])
    raise ValueError(nom)


pose.trop = 0.0


# --- Blender ----------------------------------------------------------------------------------------

def rot_monde(os_pose, axe, angle):
    repos = os_pose.bone.matrix_local.to_quaternion()
    return repos.inverted() @ Quaternion(axe, angle) @ repos


def poser(squelette, angles, corps, image=None):
    for pb in squelette.pose.bones:
        q = Quaternion()
        for axe, angle in angles.get(pb.name, []):
            q = rot_monde(pb, axe, angle) @ q
        pb.rotation_quaternion = q
        if image is not None:
            pb.keyframe_insert("rotation_quaternion", frame=image)
    pb = squelette.pose.bones["corps"]
    pb.location = pb.bone.matrix_local.to_3x3().inverted() @ Vector(corps)
    if image is not None:
        pb.keyframe_insert("location", frame=image)


def squelette_de(scene, objet):
    arm = bpy.data.armatures.new("Squelette")
    squelette = bpy.data.objects.new("Squelette", arm)
    scene.collection.objects.link(squelette)
    bpy.context.view_layer.objects.active = squelette
    bpy.ops.object.mode_set(mode="EDIT")
    for nom, (tete_, queue_, parent) in SQUELETTE.items():
        os_ = arm.edit_bones.new(nom)
        os_.head, os_.tail = tete_, queue_
    for nom, (_t, _q, parent) in SQUELETTE.items():
        if parent:
            arm.edit_bones[nom].parent = arm.edit_bones[parent]
    bpy.ops.object.mode_set(mode="OBJECT")
    objet.parent = squelette
    objet.modifiers.new("Armature", "ARMATURE").object = squelette
    squelette.animation_data_create()
    for pb in squelette.pose.bones:
        pb.rotation_mode = "QUATERNION"
    return squelette


# nom, durée en images, images posées
ANIMATIONS = [("repos", 120, 40), ("broute", 144, 72), ("pas", 26, 26), ("trot", 15, 15), ("galop", 11, 11), ("en_l_air", 24, 8),
              ("cabre", 34, 34), ("hennit", 40, 40)]


def fabriquer(dossier):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.fps = int(IMAGES)
    m = construire()
    maillage = m.vers_maillage("Cheval")
    m.bm.free()
    objet = bpy.data.objects.new("Cheval", maillage)
    scene.collection.objects.link(objet)
    for nom in m.noms_os:
        objet.vertex_groups.new(name=nom)
    maillage.color_attributes.active_color = maillage.color_attributes["Col"]
    maillage.color_attributes.render_color_index = 0
    squelette = squelette_de(scene, objet)
    for nom, duree, pas in ANIMATIONS:
        action = bpy.data.actions.new(nom)
        squelette.animation_data.action = action
        pose.trop = 0.0
        for k in range(pas + 1):
            angles, corps = pose(nom, k / pas)
            poser(squelette, angles, corps, 1 + duree * k / pas)
        if nom in ALLURES:
            print("%s : %.2f m/s, il manque au plus %.1f cm de patte" % (nom, vitesse(nom), 100 * pose.trop))
        piste = squelette.animation_data.nla_tracks.new()
        piste.name = nom
        piste.strips.new(nom, 1, action)
        squelette.animation_data.action = None
    poser(squelette, {}, (0, 0, 0))
    bpy.ops.export_scene.gltf(filepath=os.path.join(dossier, "cheval.glb"), export_format="GLB", export_yup=True, export_skins=True,
                              export_animations=True, export_animation_mode="NLA_TRACKS", export_materials="NONE", export_normals=True,
                              export_texcoords=False, export_force_sampling=True, export_vertex_color="ACTIVE",
                              export_active_vertex_color_when_no_material=True)
    return sum(len(f.vertices) - 2 for f in maillage.polygons)


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    triangles = fabriquer(args[0] if args else "modeles")
    print("cheval.glb : %d triangles ; allures (m/s) : %s" % (triangles, {n: round(vitesse(n), 2) for n in ALLURES}))
