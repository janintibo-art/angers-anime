"""Fabrique les personnages du jeu avec Blender (module bpy) et les exporte en glTF.

Utilisation :  python3 outils/blender/personnages.py modeles
(ou, avec Blender installé :  blender -b -P outils/blender/personnages.py -- modeles)

Chaque personnage est un seul maillage en couleurs de sommet (le shader toon du jeu
les lit), attaché à un squelette, avec trois animations en boucle : repos, marche, course.
Le visage regarde vers +Y dans Blender, donc vers -Z dans Godot.
"""
import math
import sys

import bpy
import bmesh
from mathutils import Matrix, Quaternion, Vector


def lin(hexa):
    """Couleur 0xRRGGBB pour la couche de couleurs de sommet (Blender la convertit lui-même en linéaire à l'export)."""
    return (((hexa >> 16) & 255) / 255.0, ((hexa >> 8) & 255) / 255.0, (hexa & 255) / 255.0, 1.0)


class Modele:
    def __init__(self):
        self.bm = bmesh.new()
        self.couleur = self.bm.loops.layers.color.new("Col")
        self.os = self.bm.verts.layers.int.new("os")
        self.noms_os = []

    def _indice(self, nom):
        if nom not in self.noms_os:
            self.noms_os.append(nom)
        return self.noms_os.index(nom)

    def _finir(self, sommets, couleur, nom_os, matrice):
        i = self._indice(nom_os)
        c = lin(couleur)
        faces = set()
        for v in sommets:
            v.co = matrice @ v.co
            v[self.os] = i
            for f in v.link_faces:
                faces.add(f)
        for f in faces:
            f.smooth = True
            for l in f.loops:
                l[self.couleur] = c
        return sommets

    def boule(self, centre, rayons, couleur, nom_os, segs=12, anneaux=8, garder=None, rot=None):
        r = bmesh.ops.create_uvsphere(self.bm, u_segments=segs, v_segments=anneaux, radius=1.0)
        m = Matrix.Translation(Vector(centre)) @ (rot or Matrix.Identity(4)) @ Matrix.Diagonal((rayons[0], rayons[1], rayons[2], 1.0))
        sommets = self._finir(r["verts"], couleur, nom_os, m)
        if garder:
            bmesh.ops.delete(self.bm, geom=[v for v in sommets if not garder(v.co)], context="VERTS")

    def tube(self, a, b, r1, r2, couleur, nom_os, segs=10, aplati=1.0):
        a, b = Vector(a), Vector(b)
        axe = b - a
        r = bmesh.ops.create_cone(self.bm, cap_ends=True, cap_tris=True, segments=segs, radius1=r1, radius2=max(r2, 0.0005), depth=axe.length)
        rot = Vector((0, 0, 1)).rotation_difference(axe.normalized()).to_matrix().to_4x4()
        m = Matrix.Translation((a + b) / 2) @ rot @ Matrix.Diagonal((1.0, aplati, 1.0, 1.0))
        self._finir(r["verts"], couleur, nom_os, m)

    def membre(self, a, b, r1, r2, couleur, nom_os):
        """Segment de bras ou de jambe, avec une boule à l'articulation du haut."""
        self.tube(a, b, r1, r2, couleur, nom_os)
        self.boule(a, (r1, r1, r1), couleur, nom_os, 10, 6)


GROSSEUR_TETE = 1.22

SQUELETTE = {
    # nom : (tête, queue, parent)
    "bassin": ((0, 0, 0.90), (0, 0, 1.00), None),
    "torse": ((0, 0, 1.00), (0, 0, 1.36), "bassin"),
    "tete": ((0, 0, 1.40), (0, 0, 1.70), "torse"),
}
for cote, sx in (("G", 1.0), ("D", -1.0)):
    SQUELETTE["bras_" + cote] = ((sx * 0.215, 0, 1.30), (sx * 0.235, 0, 1.03), "torse")
    SQUELETTE["avant_bras_" + cote] = ((sx * 0.235, 0, 1.03), (sx * 0.245, 0.02, 0.80), "bras_" + cote)
    SQUELETTE["cuisse_" + cote] = ((sx * 0.09, 0, 0.88), (sx * 0.09, 0, 0.47), "bassin")
    SQUELETTE["tibia_" + cote] = ((sx * 0.09, 0, 0.47), (sx * 0.09, 0, 0.08), "cuisse_" + cote)
    SQUELETTE["pied_" + cote] = ((sx * 0.09, 0, 0.08), (sx * 0.09, 0.14, 0.03), "tibia_" + cote)


def construire_maillage(p):
    """p : dictionnaire de couleurs et d'options (voir PERSONNAGES)."""
    m = Modele()
    peau, haut, bas, cheveux = p["peau"], p["haut"], p["bas"], p["cheveux"]
    chaussure, accent, iris = p.get("chaussure", 0x2A2A30), p.get("accent", 0xF2C94C), p.get("iris", 0x3A2A22)
    jupe = p.get("jupe", False)
    manches_courtes = p.get("manches_courtes", False)
    # Bassin et torse.
    m.boule((0, 0, 0.92), (0.155, 0.11, 0.115), bas, "bassin")
    m.tube((0, 0, 0.95), (0, 0, 1.30), 0.14, 0.175, haut, "torse", 12, 0.66)
    m.boule((0, 0, 1.30), (0.185, 0.11, 0.085), haut, "torse")
    m.boule((0, 0, 0.99), (0.145, 0.10, 0.06), haut, "torse")
    m.tube((0, 0, 1.33), (0, 0, 1.45), 0.047, 0.045, peau, "torse", 8)
    if p.get("echarpe"):
        m.boule((0, 0.005, 1.385), (0.10, 0.10, 0.05), accent, "torse", 12, 6)
        m.tube((0.05, 0.09, 1.38), (0.07, 0.115, 1.16), 0.035, 0.03, accent, "torse", 6, 0.5)
    else:
        m.boule((0, 0, 1.365), (0.085, 0.075, 0.03), p.get("col", haut), "torse", 10, 6)
    if p.get("sac"):
        m.boule((0, -0.15, 1.14), (0.125, 0.075, 0.16), accent, "torse", 10, 8)
        m.boule((0, -0.20, 1.08), (0.08, 0.04, 0.07), p.get("sac2", 0x6B4F3A), "torse", 8, 6)
        for sx in (1, -1):
            m.tube((sx * 0.11, -0.08, 1.33), (sx * 0.12, 0.085, 1.22), 0.022, 0.022, p.get("sac2", 0x6B4F3A), "torse", 6)
    if jupe:
        m.tube((0, 0, 0.60), (0, 0, 0.99), 0.27, 0.135, bas, "bassin", 14, 0.85)
    # Jambes.
    jambe = p.get("collants", peau) if jupe or p.get("short") else bas
    for cote, sx in (("G", 1.0), ("D", -1.0)):
        x = sx * 0.09
        m.membre((x, 0, 0.88), (x, 0, 0.47), 0.086, 0.064, bas if not jupe else jambe, "cuisse_" + cote)
        m.membre((x, 0, 0.47), (x, 0, 0.08), 0.064, 0.046, jambe, "tibia_" + cote)
        if (jupe or p.get("short")) and not p.get("collants"):
            m.tube((x, 0, 0.09), (x, 0, 0.30 if jupe else 0.16), 0.05, 0.056, p.get("chaussette", 0xF2F2F2), "tibia_" + cote)
        m.boule((x, 0.045, 0.05), (0.066, 0.13, 0.05), chaussure, "pied_" + cote, 10, 6)
        m.boule((x, 0.0, 0.085), (0.056, 0.07, 0.05), chaussure, "pied_" + cote, 10, 6)
        # Bras.
        ep, coude, poignet = (sx * 0.205, 0, 1.30), (sx * 0.235, 0, 1.03), (sx * 0.245, 0.02, 0.80)
        m.membre(ep, coude, 0.058, 0.048, haut, "bras_" + cote)
        m.membre(coude, poignet, 0.048, 0.038, peau if manches_courtes else haut, "avant_bras_" + cote)
        m.boule((sx * 0.247, 0.03, 0.745), (0.036, 0.045, 0.056), peau, "avant_bras_" + cote, 8, 6)
    # Tête : grand crâne, petit menton, grands yeux.
    m.boule((0, 0, 1.56), (0.150, 0.155, 0.165), peau, "tete", 16, 12)
    m.boule((0, 0.022, 1.485), (0.108, 0.118, 0.09), peau, "tete", 14, 8)
    for sx in (1, -1):
        m.boule((sx * 0.062, 0.137, 1.552), (0.040, 0.012, 0.054), 0xFFFFFF, "tete", 10, 8)
        m.boule((sx * 0.060, 0.142, 1.548), (0.030, 0.012, 0.045), iris, "tete", 10, 8)
        m.boule((sx * 0.060, 0.147, 1.546), (0.017, 0.010, 0.028), 0x15121C, "tete", 8, 6)
        m.boule((sx * 0.060 + 0.013, 0.152, 1.568), (0.010, 0.006, 0.012), 0xFFFFFF, "tete", 6, 4)
        m.boule((sx * 0.062, 0.139, 1.612), (0.040, 0.010, 0.008), cheveux, "tete", 8, 4)
        m.boule((sx * 0.153, 0.0, 1.54), (0.02, 0.035, 0.045), peau, "tete", 8, 6)
    m.boule((0, 0.143, 1.478), (0.017, 0.006, 0.006), 0x8A4A48, "tete", 8, 4)
    # Cheveux : une calotte ouverte sur le visage, des mèches, puis la coiffure.
    m.boule((0, -0.012, 1.588), (0.168, 0.176, 0.162), cheveux, "tete", 16, 12,
            garder=lambda co: not (co.y > 0.055 and co.z < 1.655) and co.z > 1.47)
    for k, x in enumerate((-0.105, -0.055, 0.0, 0.055, 0.105)):
        bas_meche = 1.60 if k % 2 == 0 else 1.615
        m.tube((x * 0.92, 0.125, 1.68), (x * 1.12, 0.163, bas_meche), 0.05, 0.0, cheveux, "tete", 6, 0.55)
    for sx in (1, -1):
        m.tube((sx * 0.135, 0.07, 1.66), (sx * 0.158, 0.085, 1.47), 0.045, 0.0, cheveux, "tete", 6, 0.6)
    coiffure = p.get("coiffure", "court")
    if coiffure == "court":
        for k in range(7):
            a = -2.4 + k * 0.8
            m.tube((0.10 * math.cos(a), -0.06 + 0.06 * math.sin(a), 1.69), (0.19 * math.cos(a), -0.10 + 0.10 * math.sin(a), 1.76 - 0.03 * (k % 2)), 0.05, 0.0, cheveux, "tete", 6)
        for k in range(5):
            x = -0.11 + k * 0.055
            m.tube((x, -0.13, 1.52), (x * 1.2, -0.19, 1.43), 0.045, 0.0, cheveux, "tete", 6)
    elif coiffure == "carre":
        m.boule((0, -0.03, 1.50), (0.172, 0.165, 0.12), cheveux, "tete", 14, 8, garder=lambda co: co.y < 0.07)
    elif coiffure == "queue":
        m.boule((0, -0.19, 1.66), (0.05, 0.05, 0.05), p.get("accent", 0xE45B5B), "tete", 8, 6)
        m.tube((0, -0.20, 1.66), (0, -0.30, 1.50), 0.06, 0.055, cheveux, "tete", 8)
        m.tube((0, -0.30, 1.50), (0, -0.27, 1.28), 0.055, 0.0, cheveux, "tete", 8)
        m.boule((0, -0.30, 1.50), (0.056, 0.056, 0.056), cheveux, "tete", 8, 6)
    elif coiffure == "long":
        m.tube((0, -0.10, 1.56), (0, -0.115, 1.10), 0.15, 0.12, cheveux, "tete", 12, 0.5)
        for sx in (1, -1):
            m.tube((sx * 0.13, 0.03, 1.55), (sx * 0.135, 0.075, 1.22), 0.04, 0.0, cheveux, "tete", 6, 0.6)
    elif coiffure == "couettes":
        for sx in (1, -1):
            m.boule((sx * 0.17, -0.04, 1.66), (0.035, 0.035, 0.035), p.get("accent", 0xE45B5B), "tete", 8, 6)
            m.tube((sx * 0.18, -0.05, 1.66), (sx * 0.27, -0.08, 1.50), 0.055, 0.05, cheveux, "tete", 8)
            m.tube((sx * 0.27, -0.08, 1.50), (sx * 0.25, -0.06, 1.30), 0.05, 0.0, cheveux, "tete", 8)
    elif coiffure == "bonnet":
        m.boule((0, -0.012, 1.63), (0.175, 0.182, 0.13), p.get("accent", 0xE45B5B), "tete", 14, 8, garder=lambda co: co.z > 1.62)
        m.tube((0, -0.012, 1.615), (0, -0.012, 1.655), 0.182, 0.18, p.get("accent2", 0xF2F2F2), "tete", 14)
        m.boule((0, -0.012, 1.775), (0.04, 0.04, 0.04), p.get("accent2", 0xF2F2F2), "tete", 8, 6)
    elif coiffure == "casquette":
        # Casquette d'agent d'accueil : calotte, bandeau et visière vers l'avant.
        m.boule((0, -0.012, 1.635), (0.172, 0.178, 0.10), p.get("accent", 0x26303F), "tete", 14, 8, garder=lambda co: co.z > 1.625)
        m.tube((0, -0.012, 1.615), (0, -0.012, 1.65), 0.178, 0.176, p.get("accent2", 0xF2C94C), "tete", 14)
        m.boule((0, 0.15, 1.628), (0.12, 0.10, 0.012), p.get("accent", 0x26303F), "tete", 12, 4)
        for k in range(5):
            x = -0.11 + k * 0.055
            m.tube((x, -0.13, 1.52), (x * 1.2, -0.19, 1.43), 0.045, 0.0, cheveux, "tete", 6)
    elif coiffure == "trombone":
        # Madame Tampon : cheveux tirés, et un chignon en forme de trombone géant dressé sur la tête.
        m.boule((0, -0.03, 1.52), (0.170, 0.165, 0.13), cheveux, "tete", 14, 8, garder=lambda co: co.y < 0.06)
        acier = p.get("accent2", 0xC8CCD8)
        boucle = [(-0.07, 1.70), (-0.07, 1.98), (-0.02, 2.04), (0.05, 2.04), (0.10, 1.98), (0.10, 1.78),
                  (0.06, 1.73), (0.015, 1.78), (0.015, 1.93)]
        for k in range(len(boucle) - 1):
            (x0, z0), (x1, z1) = boucle[k], boucle[k + 1]
            m.tube((x0, -0.03, z0), (x1, -0.03, z1), 0.02, 0.02, acier, "tete", 6)
            m.boule((x1, -0.03, z1), (0.02, 0.02, 0.02), acier, "tete", 6, 4)
        # Lunettes rondes.
        for sx in (1, -1):
            m.tube((sx * 0.062, 0.148, 1.545), (sx * 0.062, 0.156, 1.545), 0.047, 0.047, p.get("accent", 0x7A2E8A), "tete", 12)
        m.tube((-0.02, 0.152, 1.545), (0.02, 0.152, 1.545), 0.008, 0.008, p.get("accent", 0x7A2E8A), "tete", 5)
    elif coiffure == "bouffon":
        # Bonnet de fou à deux cornes, un grelot au bout de chacune, et collerette à pointes.
        m.boule((0, -0.012, 1.63), (0.175, 0.182, 0.13), p.get("accent", 0xE45B5B), "tete", 14, 8, garder=lambda co: co.z > 1.62)
        m.tube((0, -0.012, 1.615), (0, -0.012, 1.655), 0.182, 0.18, p.get("accent2", 0xF2F2F2), "tete", 14)
        for sx, teinte in ((1, p.get("accent", 0xE45B5B)), (-1, p.get("accent2", 0xF2F2F2))):
            m.tube((sx * 0.08, -0.01, 1.72), (sx * 0.24, -0.01, 1.80), 0.075, 0.04, teinte, "tete", 8)
            m.tube((sx * 0.24, -0.01, 1.80), (sx * 0.32, -0.01, 1.66), 0.04, 0.012, teinte, "tete", 8)
            m.boule((sx * 0.325, -0.01, 1.645), (0.028, 0.028, 0.028), 0xF2C94C, "tete", 8, 6)
        for k in range(8):
            a = math.tau * k / 8
            m.tube((0.07 * math.cos(a), 0.07 * math.sin(a), 1.37), (0.19 * math.cos(a), 0.17 * math.sin(a), 1.31), 0.05, 0.0,
                   p.get("accent2", 0xF2F2F2) if k % 2 else p.get("accent", 0xE45B5B), "torse", 6, 0.5)
    elif coiffure == "toque":
        # Toque de boulangère : un bandeau droit et un dessus bouffant.
        blanc = p.get("accent2", 0xF6F4EE)
        m.tube((0, -0.012, 1.63), (0, -0.012, 1.76), 0.150, 0.158, blanc, "tete", 14)
        m.boule((0, -0.012, 1.775), (0.185, 0.185, 0.075), blanc, "tete", 14, 8)
        m.boule((0, -0.03, 1.50), (0.165, 0.160, 0.11), cheveux, "tete", 14, 8, garder=lambda co: co.y < 0.05)
    elif coiffure == "beret":
        m.boule((0.02, -0.03, 1.705), (0.205, 0.20, 0.055), p.get("accent", 0x2D3550), "tete", 14, 6)
        m.boule((0.02, -0.03, 1.755), (0.018, 0.018, 0.02), p.get("accent", 0x2D3550), "tete", 6, 4)
        for k in range(5):
            x = -0.11 + k * 0.055
            m.tube((x, -0.13, 1.52), (x * 1.2, -0.19, 1.43), 0.045, 0.0, cheveux, "tete", 6)
    elif coiffure == "houppe":
        # Clovis Click : une houppe fluo dressée vers l'avant, côtés rasés.
        fluo = p.get("accent", 0x3CF0C8)
        m.boule((0, -0.03, 1.52), (0.166, 0.160, 0.10), cheveux, "tete", 14, 8, garder=lambda co: co.y < 0.04)
        for k in range(6):
            x = -0.075 + k * 0.03
            m.tube((x, -0.06, 1.70), (x * 0.6, 0.20, 1.86 + 0.02 * (k % 2)), 0.06, 0.0, fluo, "tete", 7)
        m.boule((0, 0.02, 1.74), (0.11, 0.15, 0.07), fluo, "tete", 12, 6)
    elif coiffure == "chignon":
        # Chignon gris bien serré, deux épingles.
        m.boule((0, -0.03, 1.51), (0.170, 0.165, 0.125), cheveux, "tete", 14, 8, garder=lambda co: co.y < 0.06)
        m.boule((0, -0.12, 1.72), (0.085, 0.08, 0.075), cheveux, "tete", 10, 8)
        for sx in (1, -1):
            m.tube((sx * 0.02, -0.15, 1.70), (sx * 0.10, -0.13, 1.79), 0.008, 0.006, p.get("accent2", 0xC8A040), "tete", 5)
    elif coiffure == "magicien":
        # Dédé Vingtfaces : chapeau de magicien étoilé à la pointe pliée, mèches sur la nuque.
        feutre, etoile = p.get("accent", 0x2D3A7A), p.get("accent2", 0xF2C94C)
        m.tube((0, -0.02, 1.665), (0, -0.02, 1.690), 0.285, 0.275, feutre, "tete", 18)
        m.tube((0, -0.02, 1.685), (0, -0.03, 1.930), 0.172, 0.085, feutre, "tete", 14)
        m.boule((0, -0.03, 1.930), (0.085, 0.085, 0.070), feutre, "tete", 12, 8)
        m.tube((0, -0.03, 1.940), (0.075, -0.09, 2.080), 0.078, 0.038, feutre, "tete", 10)
        m.tube((0.075, -0.09, 2.080), (0.175, -0.11, 2.075), 0.040, 0.0, feutre, "tete", 8)
        m.tube((0, -0.02, 1.690), (0, -0.022, 1.725), 0.176, 0.166, etoile, "tete", 14)
        for a, z in ((1.2, 1.79), (1.95, 1.86), (2.7, 1.78), (0.35, 1.83), (4.2, 1.80), (5.1, 1.87)):
            r = 0.172 - (z - 1.685) * 0.355
            m.boule((r * math.cos(a), -0.024 + r * math.sin(a), z), (0.020, 0.020, 0.020), etoile, "tete", 6, 4)
        for k in range(6):
            x = -0.125 + k * 0.05
            m.tube((x, -0.12, 1.56), (x * 1.25, -0.18, 1.38 - 0.02 * (k % 2)), 0.05, 0.0, cheveux, "tete", 6)
    elif coiffure == "chat":
        # Maud Trame : carré court et serre-tête à oreilles de chat.
        m.boule((0, -0.03, 1.50), (0.176, 0.168, 0.125), cheveux, "tete", 14, 8, garder=lambda co: co.y < 0.075)
        for sx in (1, -1):
            m.tube((sx * 0.150, 0.045, 1.60), (sx * 0.158, 0.070, 1.40), 0.045, 0.012, cheveux, "tete", 6, 0.7)
        noir = 0x24202E
        for k in range(10):
            a0, a1 = math.pi * k / 10, math.pi * (k + 1) / 10
            m.tube((0.176 * math.cos(a0), -0.01, 1.575 + 0.185 * math.sin(a0)), (0.176 * math.cos(a1), -0.01, 1.575 + 0.185 * math.sin(a1)), 0.012, 0.012, noir, "tete", 5)
        for sx in (1, -1):
            m.tube((sx * 0.092, -0.01, 1.715), (sx * 0.128, -0.01, 1.850), 0.056, 0.0, noir, "tete", 8, 0.55)
            m.tube((sx * 0.092, 0.012, 1.720), (sx * 0.122, 0.010, 1.818), 0.036, 0.0, p.get("accent", 0xF07CA8), "tete", 8, 0.45)
    elif coiffure == "kepi":
        # Képi du guet (brigade fictive) : bandeau orange, plateau penché vers l'avant, étoile dorée.
        drap, bandeau = p.get("accent", 0x3A3F8A), p.get("accent2", 0xE8663C)
        m.tube((0, -0.012, 1.630), (0, -0.008, 1.690), 0.180, 0.178, bandeau, "tete", 16)
        m.tube((0, -0.008, 1.690), (0, 0.012, 1.800), 0.178, 0.158, drap, "tete", 16)
        m.boule((0, 0.012, 1.800), (0.158, 0.158, 0.022), drap, "tete", 16, 6)
        m.boule((0, 0.160, 1.632), (0.125, 0.105, 0.014), 0x1E1F2A, "tete", 14, 4)
        for z in (1.632, 1.690):
            m.tube((0, -0.010, z - 0.004), (0, -0.010, z + 0.004), 0.183, 0.183, 0xF2C94C, "tete", 16)
        m.boule((0, 0.172, 1.735), (0.030, 0.014, 0.030), 0xF2C94C, "tete", 8, 6)
        if p.get("chignon_bas"):
            m.boule((0, -0.165, 1.545), (0.075, 0.065, 0.070), cheveux, "tete", 10, 8)
        else:
            for k in range(5):
                x = -0.11 + k * 0.055
                m.tube((x, -0.13, 1.52), (x * 1.2, -0.19, 1.43), 0.045, 0.0, cheveux, "tete", 6)
    elif coiffure == "iroquois":
        # Crête de loubard, côtés rasés.
        crete = p.get("accent", 0xF23C8C)
        for k in range(8):
            a = 0.62 + k * 0.33
            y, z = 0.150 * math.cos(a), 0.165 * math.sin(a)
            m.tube((0, y * 0.88 - 0.012, 1.588 + z * 0.88), (0, y * 1.95 - 0.012, 1.588 + z * 1.95), 0.045, 0.004, crete, "tete", 6)
    elif coiffure == "casserole":
        # L'autre loubard porte une casserole en guise de heaume, manche vers l'arrière.
        acier = p.get("accent", 0xB9C4D8)
        m.tube((0, -0.012, 1.640), (0, -0.012, 1.790), 0.186, 0.180, acier, "tete", 18)
        m.tube((0, -0.012, 1.634), (0, -0.012, 1.650), 0.194, 0.194, 0x8E98AE, "tete", 18)
        m.tube((0, -0.180, 1.715), (0, -0.420, 1.760), 0.020, 0.017, 0x2A2A30, "tete", 8)
        m.boule((0, -0.430, 1.762), (0.022, 0.022, 0.022), 0x2A2A30, "tete", 8, 6)
        for k in range(5):
            x = -0.11 + k * 0.055
            m.tube((x, -0.13, 1.54), (x * 1.3, -0.20, 1.40), 0.048, 0.0, cheveux, "tete", 6)
    elif coiffure == "feutre":
        # Chapeau mou de conspirateur, bord baissé sur les yeux, ruban et deux cerises.
        feutre = p.get("accent", 0x5A1E2A)
        m.tube((0, 0.012, 1.655), (0, 0.004, 1.672), 0.285, 0.275, feutre, "tete", 20)
        m.tube((0, 0.0, 1.668), (0, 0.0, 1.810), 0.178, 0.140, feutre, "tete", 16)
        for sx in (1, -1):
            m.boule((sx * 0.055, 0.010, 1.810), (0.072, 0.125, 0.034), feutre, "tete", 10, 6)
        m.tube((0, 0.0, 1.674), (0, 0.0, 1.710), 0.181, 0.172, p.get("accent2", 0x1E1A22), "tete", 16)
        for sx in (0.115, 0.158):
            m.boule((sx, 0.105, 1.700 + 0.018 * (sx > 0.13)), (0.026, 0.026, 0.026), 0xE0243A, "tete", 8, 6)
            m.tube((sx, 0.105, 1.715), (0.140, 0.100, 1.775), 0.005, 0.004, 0x4F8F3E, "tete", 5)
        for k in range(5):
            x = -0.11 + k * 0.055
            m.tube((x, -0.13, 1.54), (x * 1.2, -0.19, 1.42), 0.045, 0.0, cheveux, "tete", 6)
    elif coiffure == "damier":
        # Josiane Compteur : casquette de chauffeuse à damier, boucles rousses qui débordent, créoles.
        toile = p.get("accent", 0xF2B632)
        m.boule((0, -0.020, 1.700), (0.196, 0.200, 0.072), toile, "tete", 18, 8)
        m.boule((0, -0.020, 1.760), (0.022, 0.022, 0.014), 0x1E1A22, "tete", 8, 4)
        for k in range(20):
            for r in range(2):
                a = math.tau * (k + 0.5) / 20
                m.boule((0.178 * math.cos(a), -0.014 + 0.180 * math.sin(a), 1.640 + 0.026 * r), (0.029, 0.029, 0.0135),
                        0x1E1A22 if (k + r) % 2 else 0xF7F5EE, "tete", 6, 4)
        m.boule((0, 0.158, 1.632), (0.128, 0.098, 0.013), 0x1E1A22, "tete", 14, 4)
        for k in range(11):
            x, y = 0.165 * math.cos(math.pi + math.pi * k / 10.0), -0.045 - 0.135 * math.sin(math.pi * k / 10.0)
            for z, r in ((1.585, 0.050), (1.515, 0.054), (1.445, 0.046)):
                m.boule((x * (1.0 + 0.05 * (k % 2)), y, z + 0.012 * (k % 3)), (r, r, r), cheveux, "tete", 8, 6)
        for sx in (1, -1):
            m.boule((sx * 0.150, 0.055, 1.580), (0.038, 0.040, 0.050), cheveux, "tete", 8, 6)
            for k in range(10):
                a0, a1 = math.tau * k / 10, math.tau * (k + 1) / 10
                m.tube((sx * 0.166, 0.030 + 0.030 * math.cos(a0), 1.470 + 0.030 * math.sin(a0)),
                       (sx * 0.166, 0.030 + 0.030 * math.cos(a1), 1.470 + 0.030 * math.sin(a1)), 0.0055, 0.0055, 0xF2C94C, "tete", 5)
    elif coiffure == "calot":
        # Madame Poinçon : calot de contrôleuse posé de biais, carré noir taillé à la règle.
        m.boule((0, -0.030, 1.500), (0.178, 0.170, 0.130), cheveux, "tete", 16, 8, garder=lambda co: co.y < 0.070)
        for sx in (1, -1):
            m.tube((sx * 0.150, 0.045, 1.600), (sx * 0.162, 0.072, 1.415), 0.046, 0.030, cheveux, "tete", 6, 0.6)
        drap, lisere = p.get("accent", 0x2F6F8F), p.get("accent2", 0xE9C46A)
        rot = Matrix.Rotation(math.radians(-9), 4, "Y")
        m.boule((0.030, -0.015, 1.735), (0.100, 0.190, 0.085), drap, "tete", 16, 8, rot=rot, garder=lambda co: co.z > 1.690)
        m.boule((0.030, -0.015, 1.700), (0.112, 0.200, 0.020), lisere, "tete", 16, 5, rot=rot)
        m.boule((0.016, 0.165, 1.745), (0.024, 0.014, 0.024), lisere, "tete", 8, 6)
    if p.get("sacoche"):
        # Sacoche de contrôleuse en bandoulière, et la pince à poinçonner dans la main droite.
        cuir = p["sacoche"]
        for k in range(6):
            t0, t1 = k / 6.0, (k + 1) / 6.0
            a = (0.150 - 0.330 * t0, 0.060 + 0.070 * math.sin(math.pi * t0), 1.340 - 0.400 * t0)
            b = (0.150 - 0.330 * t1, 0.060 + 0.070 * math.sin(math.pi * t1), 1.340 - 0.400 * t1)
            m.tube(a, b, 0.017, 0.017, cuir, "torse", 6, 0.5)
        m.boule((-0.225, 0.020, 0.865), (0.050, 0.100, 0.085), cuir, "bassin", 10, 8)
        m.boule((-0.262, 0.020, 0.890), (0.020, 0.085, 0.050), 0x4A3428, "bassin", 8, 6)
        m.boule((-0.280, 0.020, 0.870), (0.008, 0.014, 0.014), 0xF2C94C, "bassin", 6, 4)
        for s in (1, -1):
            m.tube((-0.247 + 0.012 * s, 0.045, 0.735), (-0.247 + 0.030 * s, 0.100, 0.640), 0.009, 0.010, 0xC8CCD8, "avant_bras_D", 6)
        m.tube((-0.247, 0.045, 0.745), (-0.247, 0.140, 0.790), 0.020, 0.012, 0xC8CCD8, "avant_bras_D", 8)
        # Un ticket rose dans l'autre main.
        m.boule((0.250, 0.075, 0.735), (0.004, 0.045, 0.030), 0xF6A8C0, "avant_bras_G", 6, 4)
    if p.get("guidon"):
        # Le guidon du départ : un disque rouge cerclé de blanc au bout d'un manche, et la montre à gousset.
        m.tube((-0.247, 0.040, 0.640), (-0.247, 0.095, 0.900), 0.011, 0.011, 0x6B4F3A, "avant_bras_D", 6)
        m.tube((-0.247, 0.093, 1.000), (-0.247, 0.107, 1.000), 0.115, 0.115, 0xF6F4EE, "avant_bras_D", 18)
        m.tube((-0.247, 0.088, 1.000), (-0.247, 0.112, 1.000), 0.088, 0.088, 0xD8342E, "avant_bras_D", 18)
        for k in range(5):
            t0, t1 = k / 5.0, (k + 1) / 5.0
            m.tube((0.010 + 0.070 * t0, 0.128 - 0.004 * k, 1.180 - 0.030 * math.sin(math.pi * t0)),
                   (0.010 + 0.070 * t1, 0.124 - 0.004 * k, 1.180 - 0.030 * math.sin(math.pi * t1)), 0.0045, 0.0045, 0xF2C94C, "torse", 5)
        m.tube((0.083, 0.106, 1.165), (0.083, 0.124, 1.165), 0.026, 0.026, 0xF2C94C, "torse", 12)
        m.tube((0.083, 0.120, 1.165), (0.083, 0.128, 1.165), 0.020, 0.020, 0xF6F4EE, "torse", 12)
    if p.get("bacchantes"):
        # Grande moustache blanche en guidon de vélo.
        for sx in (1, -1):
            m.tube((0, 0.150, 1.497), (sx * 0.062, 0.146, 1.480), 0.022, 0.017, cheveux, "tete", 8)
            m.tube((sx * 0.060, 0.146, 1.480), (sx * 0.105, 0.128, 1.512), 0.017, 0.003, cheveux, "tete", 7)
    if p.get("fourrure"):
        # Col en fausse fourrure du blouson, fermeture à glissière, mitaines.
        for k in range(12):
            a = math.tau * k / 12
            m.boule((0.095 * math.cos(a), 0.080 * math.sin(a), 1.365 + 0.006 * (k % 2)), (0.040, 0.040, 0.034), p["fourrure"], "torse", 8, 5)
        m.tube((0, 0.118, 1.02), (0, 0.120, 1.31), 0.007, 0.007, 0xE8E4D8, "torse", 5)
        for sx in (1, -1):
            m.boule((sx * 0.247, 0.028, 0.760), (0.041, 0.049, 0.046), 0x1E1A22, "avant_bras_" + ("G" if sx > 0 else "D"), 8, 6)
    if p.get("uniforme"):
        # Tunique du guet : col montant, baudrier croisé blanc, deux rangs de boutons, ceinturon.
        teinte = p["uniforme"]
        m.tube((0, 0, 1.352), (0, 0, 1.398), 0.062, 0.058, teinte, "torse", 12)
        m.tube((0, 0, 0.965), (0, 0, 1.000), 0.166, 0.164, 0xF6F4EE, "bassin", 14, 0.74)
        m.boule((0, 0.122, 0.983), (0.026, 0.010, 0.022), 0xF2C94C, "bassin", 8, 6)
        for z in (1.09, 1.16, 1.23):
            for sx in (1, -1):
                m.boule((sx * (0.050 + 0.10 * (z - 1.05)), 0.106 + 0.05 * (z - 1.09), z), (0.0125, 0.008, 0.0125), 0xF2C94C, "torse", 8, 5)
        for sx in (1, -1):
            m.boule((sx * 0.192, 0, 1.355), (0.062, 0.062, 0.018), 0xF2C94C, "torse", 10, 5)
            m.tube((sx * 0.243, 0.018, 0.815), (sx * 0.246, 0.022, 0.775), 0.047, 0.044, teinte, "avant_bras_" + ("G" if sx > 0 else "D"), 10)
            m.boule((sx * 0.247, 0.03, 0.742), (0.041, 0.050, 0.061), 0xF6F4EE, "avant_bras_" + ("G" if sx > 0 else "D"), 8, 6)
    if p.get("sifflet"):
        # Le sifflet au bout de son cordon, et une écharpe de cheffe en travers du buste.
        m.tube((0.035, 0.070, 1.385), (0.012, 0.128, 1.215), 0.005, 0.005, 0xF6F4EE, "torse", 5)
        m.boule((0.010, 0.140, 1.200), (0.024, 0.016, 0.020), 0xF2C94C, "torse", 8, 6)
        m.tube((0.010, 0.144, 1.206), (0.010, 0.176, 1.214), 0.008, 0.008, 0xF2C94C, "torse", 6)
        for k in range(7):
            t0, t1 = k / 7.0, (k + 1) / 7.0
            a = (0.155 - 0.30 * t0, 0.045 + 0.075 * math.sin(math.pi * t0), 1.335 - 0.32 * t0)
            b = (0.155 - 0.30 * t1, 0.045 + 0.075 * math.sin(math.pi * t1), 1.335 - 0.32 * t1)
            m.tube(a, b, 0.030, 0.030, 0xE8663C, "torse", 6, 0.45)
    if p.get("manteau"):
        # Long pardessus : le pan descend sous les genoux, col relevé, deux boutons.
        teinte = p["manteau"]
        m.tube((0, 0, 0.36), (0, 0, 1.00), 0.240, 0.176, teinte, "bassin", 16, 0.82)
        for sx in (1, -1):
            m.boule((sx * 0.075, 0.020, 1.395), (0.050, 0.085, 0.055), teinte, "torse", 10, 6)
        for z in (1.08, 1.20):
            m.boule((0.028, 0.112 + 0.05 * (z - 1.08), z), (0.014, 0.008, 0.014), 0x2A1E1A, "torse", 8, 5)
    if p.get("clous"):
        # Blouson clouté et collier à pointes.
        for k in range(9):
            a = 2 * math.pi * k / 9
            m.tube((0.058 * math.cos(a), 0.058 * math.sin(a), 1.392), (0.092 * math.cos(a), 0.092 * math.sin(a), 1.398), 0.012, 0.0, 0xD8DCE8, "torse", 5)
        m.tube((0, 0, 1.378), (0, 0, 1.408), 0.058, 0.056, 0x1E1A22, "torse", 12)
        for sx in (1, -1):
            for k in range(3):
                m.tube((sx * (0.150 + 0.034 * k), 0.02, 1.376 - 0.014 * k), (sx * (0.158 + 0.040 * k), 0.02, 1.420 - 0.016 * k), 0.012, 0.0, 0xD8DCE8, "torse", 5)
        m.tube((0.02, 0.112, 1.03), (0.05, 0.118, 1.27), 0.006, 0.006, 0xD8DCE8, "torse", 5)
    if p.get("barbe"):
        # Longue barbe en pointe, qui bouge avec la tête.
        m.boule((0, 0.085, 1.450), (0.105, 0.070, 0.062), cheveux, "tete", 12, 8)
        m.tube((0, 0.095, 1.455), (0, 0.150, 1.235), 0.088, 0.0, cheveux, "tete", 10, 0.62)
        for sx in (1, -1):
            m.tube((sx * 0.055, 0.090, 1.450), (sx * 0.060, 0.135, 1.300), 0.045, 0.0, cheveux, "tete", 7, 0.7)
    if p.get("perche"):
        # Perche à selfie tenue dans la main droite, téléphone au bout.
        m.tube((-0.247, 0.04, 0.745), (-0.30, 0.55, 1.55), 0.012, 0.010, 0x2A2A30, "avant_bras_D", 6)
        m.boule((-0.30, 0.56, 1.60), (0.045, 0.012, 0.085), 0x1E1F26, "avant_bras_D", 8, 4)
        m.boule((-0.30, 0.548, 1.60), (0.038, 0.004, 0.075), p.get("accent", 0x3CF0C8), "avant_bras_D", 8, 4)
    if p.get("casque"):
        # Casque audio autour du cou… non : sur les oreilles.
        teinte = p["casque"]
        for sx in (1, -1):
            m.boule((sx * 0.165, 0.0, 1.55), (0.035, 0.06, 0.06), teinte, "tete", 10, 6)
        for k in range(8):
            a0, a1 = math.pi * k / 8, math.pi * (k + 1) / 8
            m.tube((0.17 * math.cos(a0), -0.01, 1.55 + 0.20 * math.sin(a0)), (0.17 * math.cos(a1), -0.01, 1.55 + 0.20 * math.sin(a1)), 0.014, 0.014, teinte, "tete", 5)
    if p.get("noeud_pap"):
        for sx in (1, -1):
            m.boule((sx * 0.035, 0.085, 1.37), (0.035, 0.015, 0.025), p["noeud_pap"], "torse", 8, 4)
        m.boule((0, 0.09, 1.37), (0.013, 0.013, 0.013), p["noeud_pap"], "torse", 6, 4)
    if p.get("lunettes"):
        for sx in (1, -1):
            m.tube((sx * 0.062, 0.148, 1.545), (sx * 0.062, 0.156, 1.545), 0.047, 0.047, p["lunettes"], "tete", 12)
        m.tube((-0.02, 0.152, 1.545), (0.02, 0.152, 1.545), 0.008, 0.008, p["lunettes"], "tete", 5)
    if p.get("montures"):
        # Lunettes à verres clairs : un cercle fin autour de chaque œil, qui reste visible.
        for sx in (1, -1):
            for k in range(12):
                a0, a1 = 2 * math.pi * k / 12, 2 * math.pi * (k + 1) / 12
                m.tube((sx * 0.062 + 0.050 * math.cos(a0), 0.156, 1.550 + 0.052 * math.sin(a0)),
                       (sx * 0.062 + 0.050 * math.cos(a1), 0.156, 1.550 + 0.052 * math.sin(a1)), 0.0062, 0.0062, p["montures"], "tete", 5)
            m.tube((sx * 0.111, 0.152, 1.555), (sx * 0.150, 0.030, 1.560), 0.006, 0.006, p["montures"], "tete", 5)
        m.tube((-0.014, 0.158, 1.555), (0.014, 0.158, 1.555), 0.006, 0.006, p["montures"], "tete", 5)
    if p.get("moustache"):
        for sx in (1, -1):
            m.tube((0, 0.148, 1.497), (sx * 0.055, 0.14, 1.487), 0.014, 0.004, cheveux, "tete", 6)
    if p.get("tablier"):
        # Tablier de commerçant : une bavette sur la poitrine, un pan jusqu'aux genoux, un nœud dans le dos.
        teinte = p["tablier"]
        m.boule((0, 0.035, 1.16), (0.125, 0.105, 0.17), teinte, "torse", 12, 8, garder=lambda co: co.y > 0.03)
        m.boule((0, 0.03, 0.80), (0.20, 0.125, 0.27), teinte, "bassin", 12, 8, garder=lambda co: co.y > 0.02)
        m.tube((0, 0, 0.985), (0, 0, 1.015), 0.168, 0.168, teinte, "bassin", 12, 0.72)
        m.boule((0, -0.125, 1.0), (0.06, 0.02, 0.03), teinte, "bassin", 8, 4)
    if p.get("tampons"):
        # Deux tampons à la ceinture, portés comme des revolvers.
        for sx in (1, -1):
            m.tube((sx * 0.20, 0.02, 0.86), (sx * 0.20, 0.02, 0.97), 0.022, 0.022, 0x6B4F3A, "bassin", 8)
            m.boule((sx * 0.20, 0.02, 0.985), (0.03, 0.03, 0.025), 0x6B4F3A, "bassin", 8, 6)
            m.tube((sx * 0.20, 0.02, 0.80), (sx * 0.20, 0.02, 0.86), 0.04, 0.04, 0xC8322E, "bassin", 8)
        m.tube((0, 0, 0.955), (0, 0, 0.985), 0.165, 0.165, 0x2A2A30, "bassin", 12, 0.72)
    # Style anime : la tête est agrandie autour de la base du cou.
    i_tete = m.noms_os.index("tete")
    pivot = Vector((0, 0, 1.43))
    for v in m.bm.verts:
        if v[m.os] == i_tete:
            v.co = pivot + (v.co - pivot) * GROSSEUR_TETE
    return m


def rot_monde(os_pose, axe, angle):
    """Rotation autour d'un axe du monde, exprimée dans le repère de repos de l'os."""
    repos = os_pose.bone.matrix_local.to_quaternion()
    return repos.inverted() @ Quaternion(axe, angle) @ repos


X, Z = Vector((1, 0, 0)), Vector((0, 0, 1))


def pose(nom, phi):
    """Angles (os -> liste de (axe, angle)) et hauteur du bassin pour la phase phi."""
    s, c = math.sin(phi), math.cos(phi)
    r, hauteur = {}, 0.0
    if nom == "repos":
        r["torse"] = [(X, 0.015 * s)]
        r["tete"] = [(X, -0.02 * s), (Z, 0.03 * math.sin(phi * 0.5))]
        for cote, sg in (("G", 1), ("D", -1)):
            r["bras_" + cote] = [(X, 0.03 * s), (Vector((0, 1, 0)), sg * 0.02 * s)]
            r["avant_bras_" + cote] = [(X, 0.12)]
        hauteur = -0.004 * (1 - c)
    else:
        course = nom == "course"
        amp_j, amp_b = (0.95, 1.0) if course else (0.52, 0.45)
        r["bassin"] = [(Z, (0.10 if course else 0.06) * s)]
        r["torse"] = [(X, -0.20 if course else -0.04), (Z, -(0.20 if course else 0.12) * s)]
        r["tete"] = [(X, 0.12 if course else 0.03), (Z, (0.10 if course else 0.06) * s)]
        for cote, sg in (("G", 1.0), ("D", -1.0)):
            sj, cj = sg * s, sg * c
            cuisse = amp_j * sj + (0.15 if course else 0.0)
            genou = -(0.12 + (1.45 if course else 0.75) * max(0.0, cj) ** 1.2) - (0.35 if course else 0.1) * max(0.0, -sj)
            r["cuisse_" + cote] = [(X, cuisse)]
            r["tibia_" + cote] = [(X, genou)]
            r["pied_" + cote] = [(X, -0.5 * (cuisse + genou) * 0.6 + (0.25 * max(0.0, sj) if not course else 0.0))]
            r["bras_" + cote] = [(X, -amp_b * sj), (Vector((0, 1, 0)), sg * 0.06)]
            r["avant_bras_" + cote] = [(X, (1.35 if course else 0.25) + (0.25 if course else 0.3) * max(0.0, -sj))]
        hauteur = (0.045 if course else 0.02) * math.cos(2 * phi) - (0.03 if course else 0.01)
    return r, hauteur


def fabriquer(nom_fichier, p, dossier):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.fps = 24
    m = construire_maillage(p)
    maillage = bpy.data.meshes.new("Personnage")
    bmesh.ops.remove_doubles(m.bm, verts=m.bm.verts, dist=0.00001)
    m.bm.verts.ensure_lookup_table()
    indices_os = [v[m.os] for v in m.bm.verts]
    m.bm.to_mesh(maillage)
    m.bm.free()
    objet = bpy.data.objects.new("Personnage", maillage)
    scene.collection.objects.link(objet)
    for i, nom in enumerate(m.noms_os):
        groupe = objet.vertex_groups.new(name=nom)
        groupe.add([k for k, o in enumerate(indices_os) if o == i], 1.0, "REPLACE")
    maillage.color_attributes.active_color = maillage.color_attributes["Col"]
    maillage.color_attributes.render_color_index = 0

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
    mod = objet.modifiers.new("Armature", "ARMATURE")
    mod.object = squelette

    squelette.animation_data_create()
    for pb in squelette.pose.bones:
        pb.rotation_mode = "QUATERNION"
    for nom, duree in (("repos", 72), ("marche", 24), ("course", 16)):
        action = bpy.data.actions.new(nom)
        squelette.animation_data.action = action
        pas = 12 if nom == "repos" else 16
        for k in range(pas + 1):
            image = 1 + duree * k / pas
            angles, hauteur = pose(nom, 2 * math.pi * k / pas)
            for pb in squelette.pose.bones:
                q = Quaternion()
                for axe, angle in angles.get(pb.name, []):
                    q = rot_monde(pb, axe, angle) @ q
                pb.rotation_quaternion = q
                pb.keyframe_insert("rotation_quaternion", frame=image)
            bassin = squelette.pose.bones["bassin"]
            bassin.location = (0, hauteur, 0)
            bassin.keyframe_insert("location", frame=image)
        piste = squelette.animation_data.nla_tracks.new()
        piste.name = nom
        piste.strips.new(nom, 1, action)
        squelette.animation_data.action = None
        for pb in squelette.pose.bones:
            pb.rotation_quaternion = Quaternion()
            pb.location = (0, 0, 0)

    options = dict(filepath=f"{dossier}/{nom_fichier}.glb", export_format="GLB", export_yup=True, export_skins=True,
                   export_animations=True, export_animation_mode="NLA_TRACKS", export_vertex_color="ACTIVE",
                   export_materials="NONE", export_normals=True, export_texcoords=False, export_force_sampling=True)
    try:
        bpy.ops.export_scene.gltf(export_active_vertex_color_when_no_material=True, **options)
    except TypeError:
        bpy.ops.export_scene.gltf(**options)
    return len(maillage.polygons)


PERSONNAGES = {
    "personnage": dict(peau=0xFFE0C8, haut=0x3D5BA9, bas=0x2D3550, cheveux=0x5A3A6E, iris=0x6A4FB0, chaussure=0xE45B5B,
                       accent=0xF2C94C, coiffure="court", echarpe=True, sac=True, sac2=0x8A5A3A),
    "passant_0": dict(peau=0xFFE0C8, haut=0xE45B5B, bas=0x2D3550, cheveux=0x2A1E2E, coiffure="carre", jupe=True, iris=0x3A6A4A),
    "passant_1": dict(peau=0xF2C9A5, haut=0xF2F2F2, bas=0x4A4E58, cheveux=0x5A3A2A, coiffure="court", manches_courtes=True, col=0x5B8FE4),
    "passant_2": dict(peau=0xC99773, haut=0xF2C94C, bas=0x26303F, cheveux=0x2A1E2E, coiffure="queue", accent=0xE45B5B, short=True),
    "passant_3": dict(peau=0xFFE0C8, haut=0x4FB389, bas=0x6B4F3A, cheveux=0xD8B35A, coiffure="long", jupe=True, iris=0x3A5A9A, chaussette=0x2D3550),
    "passant_4": dict(peau=0x8E5E3E, haut=0x9B7BD8, bas=0xD9CDB5, cheveux=0x1E1A22, coiffure="bonnet", accent=0xF08A4B, echarpe=True),
    "passant_5": dict(peau=0xF2C9A5, haut=0xF29BC0, bas=0x2D3550, cheveux=0x8A3B2E, coiffure="couettes", accent=0xF2F2F2, jupe=True, iris=0x8A5A2A),
    "passant_6": dict(peau=0xFFE0C8, haut=0x5B8FE4, bas=0x4A4E58, cheveux=0x8E8E96, coiffure="court", sac=True, accent=0x6B4F3A, iris=0x4A4A52),
    # Gaspard le Pas-Net, bouffon du roi René (cinématique d'ouverture).
    "gaspard": dict(peau=0xF2C9A5, haut=0xC8322E, bas=0xE8B830, cheveux=0x6B4F3A, coiffure="bouffon", accent=0xC8322E, accent2=0xE8B830,
                    chaussure=0x2E7A4A, col=0xE8B830, iris=0x3A6A4A),
    # Madame Tampon, cheffe du Bureau des Anomalies Personnelles (fictif), quête Q02.
    "tampon": dict(peau=0xF2D2B8, haut=0x7A2E8A, bas=0x4A2058, cheveux=0x8A8E9E, coiffure="trombone", accent=0x7A2E8A, accent2=0xC8CCD8,
                   col=0xF2F2F2, chaussure=0x2A2A30, iris=0x5A7A9A, jupe=True, chaussette=0x4A2058, tampons=True),
    # Agent d'accueil (fictif) devant le château, quête Q01.
    "agent": dict(peau=0xE8B890, haut=0x2D4A7A, bas=0x26303F, cheveux=0x3A2A22, coiffure="casquette", accent=0x26303F, accent2=0xF2C94C,
                  col=0xF2F2F2, chaussure=0x1E1F26, iris=0x3A2A22),
    # Les six commerçants (fictifs) des boutiques visitables autour du Ralliement.
    "boulangere": dict(peau=0xF2C9A5, haut=0xF2E6D0, bas=0x6B4F3A, cheveux=0x8A4A2A, coiffure="toque", tablier=0xF6F4EE,
                       manches_courtes=True, iris=0x6A4A2A, chaussure=0x3A3A40),
    "libraire": dict(peau=0xFFE0C8, haut=0x6A7A4A, bas=0x4A4038, cheveux=0xB8B4AE, coiffure="court", lunettes=0x3A2A22,
                     col=0xF2F2F2, echarpe=True, accent=0x8A3B2E, iris=0x4A5A6A, moustache=True),
    "cafetier": dict(peau=0xC99773, haut=0xF2F2F2, bas=0x1E1F26, cheveux=0x1E1A22, coiffure="court", tablier=0x26262C,
                     moustache=True, col=0x1E1F26, iris=0x3A2A22),
    "fleuriste": dict(peau=0xFFE0C8, haut=0xF29BC0, bas=0x4A6A4A, cheveux=0xD8B35A, coiffure="long", tablier=0x4FB389,
                      iris=0x3A6A4A, jupe=True, chaussette=0xF2F2F2),
    "epicier": dict(peau=0x8E5E3E, haut=0xE8B830, bas=0x2D3550, cheveux=0x1E1A22, coiffure="beret", accent=0x8A2E2E,
                    tablier=0x3F7A4A, manches_courtes=True, iris=0x2A1E1A),
    "vendeuse": dict(peau=0xF2D2B8, haut=0x26262C, bas=0x26262C, cheveux=0x3A4E9A, coiffure="queue", accent=0xE8B830,
                     lunettes=0xE8B830, jupe=True, chaussette=0x26262C, col=0xF2F2F2, iris=0x5A7A9A),
    # Les deux vendeurs (fictifs) chez qui le roi trouve de quoi s'armer.
    "rolistre": dict(peau=0xF2C9A5, haut=0x6A2E6E, bas=0x3A3A48, cheveux=0x9A7048, coiffure="magicien", accent=0x2D3F8A, accent2=0xF2C94C,
                     barbe=True, moustache=True, montures=0xE0B040, col=0xF2E6D0, chaussure=0x4A2A20, iris=0x3A6A4A),
    "mangaka": dict(peau=0xFFE0C8, haut=0x2E2A3E, bas=0xF07CA8, cheveux=0x3C8CE0, coiffure="chat", accent=0xF07CA8, montures=0xD83A3A,
                    jupe=True, chaussette=0x2E2A3E, col=0xF6F4EE, chaussure=0xF2F2F2, iris=0x8A3BB0),
    # Quête Q03 (fictifs) : Clovis Click l'influenceur, et les trois passants interviewés.
    "clovis": dict(peau=0xF6D6BE, haut=0xF2F2F2, bas=0x26262C, cheveux=0x1E1A22, coiffure="houppe", accent=0x3CF0C8, accent2=0xF26BD0,
                   col=0xF26BD0, chaussure=0xF2F2F2, iris=0x3CC8F0, perche=True, lunettes=0xF26BD0),
    "snob": dict(peau=0xFFE0C8, haut=0x2D3550, bas=0xD9CDB5, cheveux=0xC8A060, coiffure="court", echarpe=True, accent=0xE8B830,
                 col=0xF2F2F2, chaussure=0x6B4F3A, iris=0x3A5A9A, noeud_pap=0xC8322E),
    "ado": dict(peau=0xC99773, haut=0x4FB389, bas=0x3A4E9A, cheveux=0x2A1E2E, coiffure="queue", accent=0xF2C94C, sac=True, sac2=0x8A3B2E,
                casque=0xF08A4B, chaussure=0xF2F2F2, iris=0x3A2A22),
    "retraitee": dict(peau=0xF2D2B8, haut=0x8A3B5A, bas=0x4A4E58, cheveux=0xD8D8DE, coiffure="chignon", lunettes=0x6B4F3A, jupe=True,
                      chaussette=0x6B5F58, col=0xF2E6D0, chaussure=0x3A2A22, iris=0x4A6A8A, accent2=0xC8A040),
    # Quête Q04 (fictifs) : le directeur du Grand Théâtre et son souffleur.
    "directeur": dict(peau=0xF2C9A5, haut=0x6A1E2E, bas=0x1E1F26, cheveux=0xB8B4AE, coiffure="court", moustache=True, echarpe=True,
                      accent=0xE8B830, col=0xF2F2F2, chaussure=0x1E1A22, iris=0x3A2A22),
    "souffleur": dict(peau=0xFFE0C8, haut=0x26262C, bas=0x26262C, cheveux=0x6B4F3A, coiffure="beret", accent=0x8A2E2E, lunettes=0x3A2A22,
                      col=0x26262C, chaussure=0x1E1A22, iris=0x4A5A6A, manches_courtes=False),
    # Le guet (brigade fictive et maladroite) : deux agents et la Brigadière Sifflet.
    "guet_a": dict(peau=0xFFE0C8, haut=0x3A3F8A, bas=0x26284E, cheveux=0x5A3A2A, coiffure="kepi", accent=0x3A3F8A, accent2=0xE8663C,
                   uniforme=0xE8663C, moustache=True, col=0xE8663C, chaussure=0x1E1A22, iris=0x3A6A4A),
    "guet_b": dict(peau=0x8E5E3E, haut=0x3A3F8A, bas=0x26284E, cheveux=0x1E1A22, coiffure="kepi", accent=0x3A3F8A, accent2=0xE8663C,
                   uniforme=0xE8663C, col=0xE8663C, chaussure=0x1E1A22, iris=0x2A1E1A, chignon_bas=True),
    "brigadiere": dict(peau=0xF2D2B8, haut=0x3A3F8A, bas=0xF6F4EE, cheveux=0xC8502E, coiffure="kepi", accent=0xE8663C, accent2=0x3A3F8A,
                       uniforme=0xF2C94C, col=0xF2C94C, chaussure=0x1E1A22, iris=0x3A7A6A, chignon_bas=True, sifflet=True),
    # Les Écorcheurs (fictifs) : deux loubards armés de baguettes rassises.
    "loubard_a": dict(peau=0xF2C9A5, haut=0x26222E, bas=0x5A6E9A, cheveux=0x4A3A3A, coiffure="iroquois", accent=0xF23C8C, clous=True,
                      chaussure=0x8A2E2E, iris=0x5A8A3A, col=0x26222E),
    "loubard_b": dict(peau=0xFFE0C8, haut=0x7A2E2E, bas=0x2A2A30, cheveux=0xD8A83A, coiffure="casserole", accent=0xB9C4D8, clous=True,
                      chaussure=0x1E1A22, iris=0x3A5A9A, col=0x26222E, barbe=True),
    # Tonton Griotte (fictif), marchand de guignolet de contrebande.
    "griotte": dict(peau=0xF2C9A5, haut=0x6B5238, bas=0x2A2A30, cheveux=0x3A2A22, coiffure="feutre", accent=0x5A1E2A, accent2=0x1E1A22,
                    manteau=0x6B5238, moustache=True, lunettes=0x1E1A22, col=0x6B5238, chaussure=0x1E1A22, iris=0x3A2A22),
    # Les transports (fictifs) : la chauffeuse de taxi, la contrôleuse du CAHOT et le chef de gare.
    "chauffeuse": dict(peau=0xF2C9A5, haut=0x7A4A2E, bas=0x2D3550, cheveux=0xD8602E, coiffure="damier", accent=0xF2B632, fourrure=0xF0DDB8,
                       chaussure=0xC8322E, iris=0x3A7A4A, col=0xF6F4EE),
    "controleuse": dict(peau=0xE8B890, haut=0x2F6F8F, bas=0x26303F, cheveux=0x1E1A22, coiffure="calot", accent=0x2F6F8F, accent2=0xE9C46A,
                        sacoche=0x8A4B32, montures=0xE0B040, jupe=True, collants=0x3A3450, col=0xF6F4EE, chaussure=0x1E1A22, iris=0x6A4A2A),
    "chef_gare": dict(peau=0xF2D2B8, haut=0x26324E, bas=0x26324E, cheveux=0xE6E6EA, coiffure="kepi", accent=0xB8282E, accent2=0x26324E,
                      manteau=0x26324E, bacchantes=True, guidon=True, col=0xF6F4EE, chaussure=0x1E1A22, iris=0x4A6A8A),
    "passant_7": dict(peau=0xC99773, haut=0xF08A4B, bas=0x26303F, cheveux=0x3A4E9A, coiffure="carre", manches_courtes=True, short=True),
}

if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    dossier = args[0] if args else "modeles"
    for nom, p in PERSONNAGES.items():
        if len(args) > 1 and nom not in args[1:]:
            continue
        print(nom, fabriquer(nom, p, dossier), "faces")
