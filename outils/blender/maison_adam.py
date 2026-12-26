"""Fabrique les personnages de bois de la Maison d'Adam, et le voleur de la quête 5.

Utilisation :  python3 outils/blender/maison_adam.py modeles [noms…]

Les vraies sculptures de la façade (la liste est dans le dossier de l'Inventaire, voir outils/monuments/SOURCES.md) ont donné les
sujets : un ange, un buveur, un moine, un pélican… Les figures, elles, sont dessinées ici, à la façon du jeu.

  adam_figures      tout ce qui ne bouge pas, d'un seul morceau, posé d'avance sur les poteaux ; l'arbre de vie
  adam_tricouillard, adam_flute, adam_cornemuse, adam_belle, adam_galant : ceux qui parlent, le soir (scripts/bois_vivant.gd)
  narcisse          le pigeon qui se prend pour un paon (scripts/pigeon.gd, comme Pixel)
  nid_narcisse, grelot

Une figure regarde +Y dans Blender, donc -Z dans Godot. Couleurs de sommet, un peu de vieille peinture sur le chêne.
"""
import math
import os
import random
import sys

import bpy
import bmesh
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pnj  # noqa: E402
from corps import Modele, courbe, foncer, lin  # noqa: E402

O = "racine"
BOIS, CLAIR, SOMBRE, CREUX = 0x9C6B3F, 0xBC8A57, 0x74492A, 0x35190E
# La vieille peinture, passée : le chêne se voit au travers.
ROUGE, BLEU, VERT, OCRE, OR, CREME, ENCRE = 0x98503A, 0x56707E, 0x737B4C, 0xA9803F, 0xE8AE34, 0xEBDDC0, 0x1D1412
AMBRE, LANGUE, ACIER = 0xC9771F, 0x8E2F33, 0xC9D3DE

DEVANT = Vector((0, 1, 0))


def melange(a, b, t):
    ca = [(a >> s) & 255 for s in (16, 8, 0)]
    cb = [(b >> s) & 255 for s in (16, 8, 0)]
    r = [int(round(x + (y - x) * t)) for x, y in zip(ca, cb)]
    return (r[0] << 16) | (r[1] << 8) | r[2]


def fil_du_bois(couleur, k, graine=0):
    """Les veines du chêne : chaque facette, un peu plus claire ou plus sombre que sa voisine."""
    v = math.sin(k * 2.399 + graine * 1.7) * 0.5 + math.sin(k * 5.1 + graine) * 0.5
    return melange(couleur, 0x3A1C0E if v < 0 else 0xE8C08A, abs(v) * 0.24)


def tour(m, tranches, couleur=BOIS, segs=14, bouts=(True, True), relief=None, graine=0):
    """Un volume tourné : [(x, y, z, demi-largeur, demi-profondeur[, couleur])], de bas en haut ou le long d'un chemin."""
    centres = [Vector(t[:3]) for t in tranches]
    n = len(centres)
    anneaux = []
    for i, t in enumerate(tranches):
        d = (centres[min(i + 1, n - 1)] - centres[max(i - 1, 0)])
        d = d.normalized() if d.length > 1e-6 else Vector((0, 0, 1))
        cote = DEVANT.cross(d)
        cote = cote.normalized() if cote.length > 0.15 else Vector((1, 0, 0))
        face = d.cross(cote).normalized()
        rang = []
        for k in range(segs):
            a = math.tau * k / segs
            g = relief(a, i / max(1, n - 1)) if relief else 1.0
            rang.append(m.bm.verts.new(centres[i] + cote * (t[3] * g * math.sin(a)) + face * (t[4] * g * math.cos(a))))
        anneaux.append(rang)
    faces = []
    for i in range(n - 1):
        teinte = tranches[i][5] if len(tranches[i]) > 5 else couleur
        for k in range(segs):
            f = m.bm.faces.new((anneaux[i][k], anneaux[i][(k + 1) % segs], anneaux[i + 1][(k + 1) % segs], anneaux[i + 1][k]))
            faces.append((f, fil_du_bois(teinte, k, graine)))
    for ok, rang, i in ((bouts[0], anneaux[0][::-1], 0), (bouts[1], anneaux[-1], n - 1)):
        if ok:
            faces.append((m.bm.faces.new(rang), tranches[i][5] if len(tranches[i]) > 5 else couleur))
    for f, teinte in faces:
        f.smooth = True
        for l in f.loops:
            l[m.couleur] = lin(teinte)
    bmesh.ops.recalc_face_normals(m.bm, faces=[f for f, _ in faces])


def b(m, centre, rayons, couleur=BOIS, segs=12, anneaux=8, rot=None):
    m.boule(centre, rayons if isinstance(rayons, (tuple, list)) else (rayons,) * 3, couleur, O, segs, anneaux, rot=rot)


def membre(m, points, rayons, couleur=BOIS, segs=9):
    """Un bras, une jambe, un tuyau : des tronçons ronds et une boule à chaque articulation."""
    for i, (p, r) in enumerate(zip(points, rayons)):
        b(m, p, r, couleur, segs, 6)
        if i:
            m.tube(points[i - 1], p, rayons[i - 1], r, fil_du_bois(couleur, i), O, segs)


def arc(m, points, r, couleur, segs=6, etapes=6, bouts=0.55):
    """Un trait courbe et rond, d'une seule venue : une bouche, un sourcil, une corde. `bouts` : la finesse des deux extrémités."""
    pts = [courbe([Vector(p) for p in points], k / etapes) for k in range(etapes + 1)]
    pts = [pts[0] - (pts[1] - pts[0]).normalized() * r * 0.5] + pts + [pts[-1] + (pts[-1] - pts[-2]).normalized() * r * 0.5]
    centres, n = pts, len(pts)
    cote = None
    anneaux = []
    for i, p in enumerate(centres):
        d = (centres[min(i + 1, n - 1)] - centres[max(i - 1, 0)]).normalized()
        if cote is None:
            cote = d.cross(Vector((0, 0, 1)) if abs(d.z) < 0.9 else DEVANT).normalized()
        cote = (cote - d * cote.dot(d)).normalized()
        haut = d.cross(cote)
        e = r * (0.12 if i in (0, n - 1) else bouts + (1 - bouts) * math.sin(math.pi * (i - 1) / etapes))
        anneaux.append([m.bm.verts.new(p + cote * (e * math.cos(math.tau * k / segs)) + haut * (e * math.sin(math.tau * k / segs))) for k in range(segs)])
    faces = [m.bm.faces.new((anneaux[i][k], anneaux[i][(k + 1) % segs], anneaux[i + 1][(k + 1) % segs], anneaux[i + 1][k])) for i in range(n - 1) for k in range(segs)]
    faces += [m.bm.faces.new(anneaux[0][::-1]), m.bm.faces.new(anneaux[-1])]
    c = lin(couleur)
    for f in faces:
        f.smooth = True
        for l in f.loops:
            l[m.couleur] = c
    bmesh.ops.recalc_face_normals(m.bm, faces=faces)


def pave(m, centre, demi, couleur=BOIS, rot=None):
    pnj.pave(m, centre, demi, couleur, rot)


# --- Les têtes ---------------------------------------------------------------------------------------------------

class Tete:
    """Une tête de bois qui parle, en morceaux : le crâne, la mâchoire, deux paupières, deux sourcils."""

    def __init__(self, centre, k=1.0, nez=1.0, teint=BOIS, sourcils=SOMBRE, large=1.0, iris=AMBRE, lacet=0.0, cils=False, levres=None, trait=1.0):
        self.c, self.k, self.teint, self.teinte_s, self.large = Vector(centre), k, teint, sourcils, large
        self.tour = Matrix.Rotation(lacet, 4, "Z")
        self.iris, self.nez, self.cils, self.levres = iris, nez, cils, levres or foncer(teint, 0.74)
        self.trait = trait        # l'épaisseur des lèvres et des sourcils

    def p(self, x, y, z):
        return self.c + self.tour.to_3x3() @ (Vector((x * self.large, y, z)) * self.k)

    def r(self, *r):
        return tuple(v * self.k for v in r)

    def oeil(self, sx):
        return self.p(sx * 0.044, 0.086, 0.016)

    def crane(self, oreilles=True):
        m = Modele()
        b(m, self.c, self.r(0.106 * self.large, 0.104, 0.122), self.teint, 20, 14, self.tour)
        for sx in (1, -1):
            b(m, self.p(sx * 0.052, 0.062, -0.034), self.r(0.040, 0.038, 0.034), melange(self.teint, ROUGE, 0.22), 12, 8, self.tour)
            if oreilles:
                b(m, self.p(sx * 0.108, -0.004, -0.004), self.r(0.014, 0.026, 0.034), foncer(self.teint, 0.9), 10, 7, self.tour)
            # L'orbite creusée, puis l'œil peint : blanc, iris, pupille, un éclat.
            o = self.oeil(sx)
            for avance, l, h, dx, dz, teinte in ((-0.004, 1.22, 1.20, 0, 0, CREUX), (0.0, 1.0, 1.0, 0, 0, CREME), (0.0068, 0.62, 0.66, -0.08, 0, foncer(self.iris, 0.55)),
                                                  (0.0084, 0.52, 0.56, -0.08, 0, self.iris), (0.0104, 0.27, 0.34, -0.08, 0, ENCRE), (0.0122, 0.13, 0.13, 0.20, 0.30, 0xFFFFFF)):
                q = o + self.tour.to_3x3() @ (Vector((sx * dx * 0.030, avance, dz * 0.036)) * self.k)
                b(m, q, self.r(0.031 * l, 0.013, 0.037 * h), teinte, 16, 9, self.tour)
        # Le nez, en gouge : une arête et une boule.
        n = self.nez
        m.tube(self.p(0, 0.094, 0.022), self.p(0, 0.112 + 0.030 * n, -0.020 - 0.012 * n), 0.013 * self.k, 0.021 * self.k * (0.7 + 0.3 * n), self.teint, O, 10)
        b(m, self.p(0, 0.112 + 0.030 * n, -0.022 - 0.012 * n), self.r(0.025 * n, 0.024 * n, 0.021 * n), melange(self.teint, ROUGE, 0.30), 12, 8, self.tour)
        # Le fond de la bouche et la lèvre du haut.
        b(m, self.p(0, 0.072, -0.066), self.r(0.044, 0.030, 0.021), CREUX, 14, 8, self.tour)
        arc(m, [self.p(-0.047, 0.082, -0.054), self.p(0, 0.106, -0.058), self.p(0.047, 0.082, -0.054)], 0.0085 * self.k * self.trait, self.levres)
        return m

    def machoire(self, barbe=None):
        m = Modele()
        b(m, self.p(0, 0.052, -0.094), self.r(0.058, 0.054, 0.032), self.teint, 16, 9, self.tour)
        b(m, self.p(0, 0.084, -0.100), self.r(0.026, 0.026, 0.020), melange(self.teint, CLAIR, 0.4), 12, 7, self.tour)
        arc(m, [self.p(-0.044, 0.082, -0.068), self.p(0, 0.106, -0.079), self.p(0.044, 0.082, -0.068)], 0.0090 * self.k * self.trait, self.levres)
        b(m, self.p(0, 0.082, -0.073), self.r(0.024, 0.020, 0.006), LANGUE, 10, 5, self.tour)
        if barbe:
            for i in range(5):
                x = (i - 2) * 0.022
                m.tube(self.p(x, 0.072, -0.104), self.p(x * 1.25, 0.088, -0.156 + 0.012 * abs(i - 2)), 0.015 * self.k, 0.003, fil_du_bois(barbe, i), O, 6)
        return m

    def paupiere(self, sx):
        """Un volet de bois, accroché en haut de l'œil : le jeu le déroule."""
        m = Modele()
        b(m, self.oeil(sx) + self.tour.to_3x3() @ Vector((0, 0.0042 * self.k, 0)), self.r(0.0335, 0.0175, 0.039), foncer(self.teint, 0.93), 16, 10, self.tour)
        if self.cils:
            q = [self.p(sx * 0.044 + dx, 0.101 - abs(dx) * 0.20, -0.012 + abs(dx) * 0.42) for dx in (-0.030, 0.0, 0.030)]
            arc(m, q, 0.0045 * self.k, ENCRE, 5)
        return m

    def sourcil(self, sx):
        m = Modele()
        arc(m, [self.p(sx * 0.014, 0.108, 0.058), self.p(sx * 0.044, 0.108, 0.071), self.p(sx * 0.078, 0.084, 0.060)], 0.0105 * self.k * self.trait, self.teinte_s)
        return m

    def morceaux(self, barbe=None, parent="corps", oreilles=True):
        """[nom, parent, point d'articulation, morceau]."""
        r = [["tete", parent, self.p(0, -0.010, -0.100), self.crane(oreilles)], ["machoire", "tete", self.p(0, 0.0, -0.050), self.machoire(barbe)]]
        for nom, sx in (("G", 1), ("D", -1)):
            r.append(["paupiere_" + nom, "tete", self.oeil(sx) + self.tour.to_3x3() @ (Vector((0, 0.004, 0.0385)) * self.k), self.paupiere(sx)])
            r.append(["sourcil_" + nom, "tete", self.p(sx * 0.044, 0.105, 0.066), self.sourcil(sx)])
        return r


def visage_dormant(m, c, k=1.0, teint=BOIS, nez=1.0, tour_=0.0):
    """La tête d'une figure qui ne parle pas : les yeux clos, la bouche sage."""
    t = Tete(c, k, nez, teint, lacet=tour_)
    b(m, t.c, t.r(0.104, 0.102, 0.120), teint, 16, 11, t.tour)
    for sx in (1, -1):
        b(m, t.p(sx * 0.042, 0.084, 0.012), t.r(0.027, 0.014, 0.022), foncer(teint, 0.86), 10, 6, t.tour)
        arc(m, [t.p(sx * 0.018, 0.096, 0.004), t.p(sx * 0.043, 0.101, -0.006), t.p(sx * 0.067, 0.086, 0.004)], 0.0042 * k, CREUX, 4, 4)
    b(m, t.p(0, 0.116, -0.020), t.r(0.018 * nez, 0.024 * nez, 0.020 * nez), foncer(teint, 0.94), 10, 6, t.tour)
    arc(m, [t.p(-0.030, 0.088, -0.060), t.p(0, 0.101, -0.066), t.p(0.030, 0.088, -0.060)], 0.0055 * k, CREUX, 4, 4)
    return t


def grelot(m, c, r=0.036, couleur=OR):
    c = Vector(c)
    b(m, c, r, couleur, 14, 10)
    b(m, c, (r * 1.05, r * 1.05, r * 0.11), foncer(couleur, 0.72), 14, 5)
    b(m, c + Vector((0, r * 0.55, -r * 0.62)), (r * 0.10, r * 0.55, r * 0.46), ENCRE, 8, 6)
    for sx in (1, -1):
        b(m, c + Vector((sx * r * 0.34, r * 0.66, -r * 0.50)), r * 0.17, ENCRE, 8, 5)
    m.tube(c + Vector((0, 0, r * 0.9)), c + Vector((0, 0, r * 1.35)), r * 0.22, r * 0.16, foncer(couleur, 0.8), O, 7)


# --- Le Tricouillard ---------------------------------------------------------------------------------------------

def tricouillard():
    """Il grimpe à son poteau, le dos à la rue et la tête par-dessus l'épaule. Culotte rapiécée, trois crochets à la ceinture :
    deux grelots, et un crochet vide."""
    m = Modele()
    # La culotte, bien ronde, et la pièce cousue dessus.
    b(m, (0, 0.150, 0.350), (0.168, 0.150, 0.142), VERT, 20, 14)
    for sx in (1, -1):
        b(m, (sx * 0.074, 0.198, 0.335), (0.098, 0.112, 0.118), melange(VERT, BOIS, 0.18), 18, 12)
    centre, r = Vector((0.074, 0.198, 0.335)), Vector((0.098, 0.112, 0.118))

    def sur_la_fesse(u, v, saut=1.0):
        a, e = 0.62 * u + 0.18, 0.56 * v - 0.20
        return centre + Vector((r.x * math.sin(a) * math.cos(e), r.y * math.cos(a) * math.cos(e), r.z * math.sin(e))) * saut
    grille = [[m.bm.verts.new(sur_la_fesse(-1 + i * 0.5, -1 + j * 0.5, 1.035)) for i in range(5)] for j in range(5)]
    faces = [m.bm.faces.new((grille[j][i], grille[j][i + 1], grille[j + 1][i + 1], grille[j + 1][i])) for j in range(4) for i in range(4)]
    for k, f in enumerate(faces):
        f.smooth = True
        for l in f.loops:
            l[m.couleur] = lin(ROUGE if (k + k // 4) % 2 else melange(ROUGE, CREME, 0.45))
        f.normal_update()
        if f.normal.y < 0:
            f.normal_flip()
    for k in range(12):
        u, v = ((-1 + 2 * (k % 3 + 0.5) / 3, -1) if k < 3 else (1, -1 + 2 * (k % 3 + 0.5) / 3) if k < 6 else (-1 + 2 * (k % 3 + 0.5) / 3, 1) if k < 9 else (-1, -1 + 2 * (k % 3 + 0.5) / 3))
        m.tube(sur_la_fesse(u * 0.86, v * 0.86, 1.05), sur_la_fesse(u * 1.18, v * 1.18, 1.02), 0.0040, 0.0040, CREME, O, 5)
    # Le dos cambré, la tunique festonnée.
    tour(m, [(0, 0.120, 0.420, 0.164, 0.142, foncer(ROUGE, 0.8)), (0, 0.112, 0.446, 0.140, 0.128, ROUGE), (0, 0.092, 0.540, 0.130, 0.112, ROUGE), (0, 0.066, 0.640, 0.142, 0.106, melange(ROUGE, BOIS, 0.15)),
             (0, 0.052, 0.712, 0.118, 0.088, melange(ROUGE, BOIS, 0.15)), (0, 0.050, 0.752, 0.060, 0.056, ROUGE)], segs=20)
    for k in range(11):
        a = math.tau * k / 11
        b(m, (0.156 * math.sin(a), 0.122 + 0.138 * math.cos(a), 0.408), (0.036, 0.036, 0.030), foncer(ROUGE, 0.82 if k % 2 else 0.95), 8, 6)
    # La ceinture et ses trois crochets.
    tour(m, [(0, 0.113, 0.437, 0.150, 0.138, 0x4A2A18), (0, 0.108, 0.470, 0.146, 0.132, 0x4A2A18)], segs=20, bouts=(False, False))
    b(m, (0, 0.245, 0.455), (0.030, 0.012, 0.024), OR, 12, 7)
    for x in (-0.098, 0.0, 0.098):
        y = 0.108 + 0.140 * math.sqrt(max(0.0, 1 - (x / 0.150) ** 2))
        arc(m, [(x, y, 0.456), (x, y + 0.055, 0.462), (x, y + 0.078 + (0.030 if x else 0.0), 0.436)], 0.0070, ACIER if x else OR, 6, 6, 0.9)
    for x in (-0.098, 0.098):
        grelot(m, (x, 0.332, 0.378), 0.042)
    # Les jambes serrent le poteau ; aux pieds, des poulaines qui rebiquent.
    for sx in (1, -1):
        membre(m, [(sx * 0.108, 0.120, 0.320), (sx * 0.262, 0.080, 0.220), (sx * 0.208, -0.060, 0.070)], [0.074, 0.056, 0.038], melange(VERT, BOIS, 0.12))
        b(m, (sx * 0.262, 0.092, 0.224), (0.040, 0.040, 0.036), melange(VERT, CLAIR, 0.3), 9, 7)
        arc(m, [(sx * 0.206, -0.075, 0.058), (sx * 0.226, 0.010, 0.030), (sx * 0.262, 0.084, 0.044), (sx * 0.276, 0.108, 0.094)], 0.034, ROUGE, 8, 8)
        b(m, (sx * 0.278, 0.110, 0.108), 0.015, OR, 8, 6)
    # Son bras droit tient le bois.
    membre(m, [(-0.122, 0.050, 0.672), (-0.258, 0.018, 0.592), (-0.196, -0.120, 0.660)], [0.046, 0.038, 0.030], ROUGE)
    b(m, (-0.186, -0.132, 0.680), (0.036, 0.034, 0.040), CLAIR, 9, 7)
    for k in range(4):
        m.tube((-0.190, -0.150, 0.700 - 0.020 * k), (-0.140, -0.150, 0.704 - 0.020 * k), 0.011, 0.009, CLAIR, O, 6)
    tour(m, [(0, 0.048, 0.735, 0.050, 0.048), (0, 0.055, 0.800, 0.046, 0.044)], CLAIR, 12)

    tete = Tete((0.012, 0.062, 0.868), 1.05, 1.55, CLAIR, SOMBRE, 1.06)
    l = tete.morceaux(barbe=None)
    # Le capuchon de fou, mi-rouge mi-bleu, ses deux cornes et leurs grelots.
    cap = l[0][3]
    for sx, teinte in ((1, BLEU), (-1, ROUGE)):
        r = bmesh.ops.create_uvsphere(cap.bm, u_segments=20, v_segments=14, radius=1.0)
        v = cap._finir(r["verts"], teinte, O, Matrix.Translation(tete.c) @ Matrix.Diagonal((0.126, 0.122, 0.138, 1.0)))
        bmesh.ops.delete(cap.bm, geom=[s for s in v if (s.co.x - tete.c.x) * sx < -0.002 or (s.co.y - tete.c.y > 0.030 and s.co.z < tete.c.z + 0.074)], context="VERTS")
        corne = [(0.012 + sx * 0.050, 0.040, 0.975), (0.012 + sx * 0.120, 0.022, 1.058), (0.012 + sx * 0.200, 0.030, 1.046), (0.012 + sx * 0.236, 0.050, 0.966)]
        pts = [courbe([Vector(q) for q in corne], k / 8) for k in range(9)]
        tour(cap, [(q.x, q.y, q.z, 0.066 - 0.0062 * k, 0.060 - 0.0056 * k, teinte) for k, q in enumerate(pts)], segs=12)
        grelot(cap, (corne[3][0], corne[3][1], corne[3][2] - 0.030), 0.026)
    arc(cap, [tete.p(-0.108, 0.030, -0.030), tete.p(-0.088, 0.066, 0.066), tete.p(0, 0.090, 0.098), tete.p(0.088, 0.066, 0.066), tete.p(0.108, 0.030, -0.030)], 0.0105, OR, 7, 12)
    # Le col dentelé, qui tourne avec la tête.
    for k in range(9):
        a = math.tau * k / 9 + 0.2
        c = Vector((0.010 + 0.080 * math.sin(a), 0.055 + 0.074 * math.cos(a), 0.754))
        cap.tube(c + Vector((0, 0, 0.020)), c + Vector((0.062 * math.sin(a), 0.058 * math.cos(a), -0.040)), 0.034, 0.005, ROUGE if k % 2 else BLEU, O, 6, 0.5)
    # Le bras gauche est libre : c'est avec lui qu'il se plaint.
    bras = Modele()
    membre(bras, [(0.122, 0.052, 0.672), (0.252, 0.096, 0.640), (0.292, 0.168, 0.752)], [0.046, 0.038, 0.029], BLEU)
    b(bras, (0.296, 0.178, 0.778), (0.030, 0.034, 0.036), CLAIR, 9, 7)
    bras.tube((0.296, 0.186, 0.800), (0.292, 0.202, 0.862), 0.0115, 0.0085, CLAIR, O, 7)
    for k in range(3):
        b(bras, (0.314 - 0.018 * k, 0.206, 0.782), (0.011, 0.016, 0.012), CLAIR, 7, 5)
    # Le troisième grelot, qui n'est là qu'une fois retrouvé.
    troisieme = Modele()
    grelot(troisieme, (0, 0.330, 0.372), 0.042)
    return [["corps", None, (0, 0, 0), m]] + l + [["bras", "corps", (0.122, 0.052, 0.672), bras], ["troisieme", "corps", (0, 0.328, 0.432), troisieme]]


# --- Les trois témoins de la place -------------------------------------------------------------------------------

def socle(m, r=0.20):
    """Le petit culot où se tient une figure : des feuilles d'acanthe, un tore."""
    tour(m, [(0, 0.0, -0.200, 0.030, 0.030), (0, 0.004, -0.150, 0.080, 0.070), (0, 0.010, -0.080, r * 0.86, r * 0.76), (0, 0.010, -0.040, r, r * 0.88), (0, 0.010, 0.0, r * 0.98, r * 0.86)], SOMBRE, 16)
    for k in range(9):
        a = math.tau * k / 9
        b(m, (math.sin(a) * r * 0.80, 0.010 + math.cos(a) * r * 0.70, -0.074), (0.034, 0.030, 0.046), BOIS, 8, 6)


def flute():
    m = Modele()
    socle(m)
    for sx in (1, -1):
        membre(m, [(sx * 0.055, 0.010, 0.330), (sx * 0.062, 0.030, 0.180), (sx * 0.060, 0.0, 0.045)], [0.048, 0.040, 0.030], BLEU)
        arc(m, [(sx * 0.060, -0.030, 0.028), (sx * 0.066, 0.050, 0.022), (sx * 0.074, 0.130, 0.030)], 0.034, SOMBRE, 8, 5)
    plis = lambda a, t: 1.0 + 0.055 * (1 - t) * math.cos(9 * a)
    tour(m, [(0, 0.006, 0.250, 0.158, 0.128, foncer(VERT, 0.85)), (0, 0.006, 0.300, 0.150, 0.122, VERT), (0, 0.0, 0.400, 0.112, 0.094, VERT), (0, 0.0, 0.440, 0.104, 0.090, VERT), (0, 0.0, 0.560, 0.122, 0.096, VERT),
             (0, 0.0, 0.640, 0.124, 0.090, VERT), (0, 0.0, 0.694, 0.070, 0.062, VERT)], segs=22, relief=plis)
    tour(m, [(0, 0.0, 0.415, 0.114, 0.098, 0x4A2A18), (0, 0.0, 0.445, 0.112, 0.096, 0x4A2A18)], segs=18, bouts=(False, False))
    tour(m, [(0, 0.0, 0.680, 0.046, 0.044), (0, 0.004, 0.740, 0.044, 0.042)], CLAIR, 12)
    # Sa pèlerine à capuchon.
    tour(m, [(0, 0.0, 0.600, 0.168, 0.136, ROUGE), (0, 0.0, 0.660, 0.126, 0.106, ROUGE), (0, 0.0, 0.710, 0.076, 0.070, ROUGE), (0, 0.0, 0.732, 0.070, 0.064, ROUGE)], segs=20, relief=lambda a, t: 1.0 + 0.10 * (1 - t) * abs(math.cos(4 * a)))
    tete = Tete((0, 0.012, 0.830), 1.0, 1.05, CLAIR, SOMBRE, iris=0x4E7F8E)
    l = tete.morceaux(oreilles=False)
    cap = l[0][3]
    r = bmesh.ops.create_uvsphere(cap.bm, u_segments=20, v_segments=14, radius=1.0)
    v = cap._finir(r["verts"], ROUGE, O, Matrix.Translation(tete.c + Vector((0, -0.006, 0.004))) @ Matrix.Diagonal((0.122, 0.120, 0.134, 1.0)))
    bmesh.ops.delete(cap.bm, geom=[s for s in v if s.co.y - tete.c.y > 0.040 and s.co.z < tete.c.z + 0.082], context="VERTS")
    arc(cap, [tete.p(-0.104, 0.040, -0.050), tete.p(-0.090, 0.070, 0.056), tete.p(0, 0.092, 0.100), tete.p(0.090, 0.070, 0.056), tete.p(0.104, 0.040, -0.050)], 0.0115, foncer(ROUGE, 0.8), 7, 12)
    queue = [courbe([Vector(q) for q in ((0, -0.060, 0.930), (-0.070, -0.110, 0.940), (-0.150, -0.070, 0.850), (-0.168, -0.020, 0.700))], k / 9) for k in range(10)]
    tour(cap, [(q.x, q.y, q.z, 0.046 - 0.0036 * k, 0.040 - 0.0030 * k, ROUGE) for k, q in enumerate(queue)], segs=10)
    # Les deux bras et la flûte ne font qu'un : ils respirent ensemble.
    bras = Modele()
    membre(bras, [(0.112, 0.0, 0.625), (0.206, 0.060, 0.560), (0.150, 0.150, 0.690)], [0.044, 0.036, 0.027], VERT)
    membre(bras, [(-0.112, 0.0, 0.625), (-0.250, 0.030, 0.590), (-0.318, 0.130, 0.700)], [0.044, 0.036, 0.027], VERT)
    bras.tube((0.200, 0.152, 0.712), (-0.420, 0.162, 0.728), 0.0165, 0.0195, 0x5A3218, O, 12)
    for x in (0.190, 0.060, -0.200, -0.410):
        bras.tube((x + 0.008, 0.154, 0.715 - 0.026 * (x - 0.2)), (x - 0.008, 0.154, 0.715 - 0.026 * (x - 0.2)), 0.0225, 0.0225, OR, O, 12)
    for x, z in ((0.148, 0.704), (-0.318, 0.716)):
        b(bras, (x, 0.150, z), (0.032, 0.030, 0.030), CLAIR, 9, 7)
        for k in range(4):
            m2 = x - 0.030 + 0.019 * k
            bras.tube((m2, 0.150, z + 0.018), (m2, 0.180, z + 0.016 + 0.006 * (k % 2)), 0.0095, 0.0080, CLAIR, O, 6)
    for k in range(5):
        b(bras, (-0.120 - 0.045 * k, 0.176, 0.722), (0.0055, 0.0040, 0.0055), ENCRE, 7, 4)
    # L'indice : une plume de pigeon, coincée au bout de la flûte.
    plume = Modele()
    pnj.plume(plume, (-0.416, 0.162, 0.726), (-0.520, 0.176, 0.842), 0.026, 0.006, pnj.GRIS, 0.9, 10)
    pnj.plume(plume, (-0.486, 0.172, 0.804), (-0.532, 0.178, 0.856), 0.022, 0.0072, pnj.NUIT, 0.9, 10)
    plume.tube((-0.405, 0.161, 0.714), (-0.515, 0.176, 0.836), 0.0035, 0.0015, CREME, O, 5)
    return [["corps", None, (0, 0, 0), m]] + l + [["bras", "corps", (0, 0.010, 0.620), bras], ["indice", "bras", (-0.416, 0.162, 0.726), plume]]


def cornemuse():
    m = Modele()
    socle(m, 0.21)
    for sx in (1, -1):
        membre(m, [(sx * 0.068, 0.0, 0.300), (sx * 0.076, 0.020, 0.170), (sx * 0.074, 0.0, 0.045)], [0.056, 0.046, 0.034], SOMBRE)
        arc(m, [(sx * 0.074, -0.030, 0.030), (sx * 0.082, 0.050, 0.024), (sx * 0.092, 0.120, 0.030)], 0.037, 0x4A2A18, 8, 5)
    tour(m, [(0, 0.010, 0.220, 0.172, 0.150, foncer(BLEU, 0.85)), (0, 0.012, 0.260, 0.166, 0.150, BLEU), (0, 0.020, 0.380, 0.158, 0.156, BLEU), (0, 0.022, 0.460, 0.156, 0.152, BLEU), (0, 0.010, 0.570, 0.148, 0.124, BLEU),
             (0, 0.0, 0.640, 0.130, 0.098, BLEU), (0, 0.0, 0.690, 0.072, 0.064, BLEU)], segs=22, relief=lambda a, t: 1.0 + 0.035 * (1 - t) * math.cos(11 * a))
    tour(m, [(0, 0.020, 0.300, 0.172, 0.164, 0x4A2A18), (0, 0.020, 0.334, 0.170, 0.162, 0x4A2A18)], segs=20, bouts=(False, False))
    # Ses boutons de cuivre. Il en manque un : il n'en reste que le fil.
    for k, z in enumerate((0.400, 0.460, 0.520, 0.580)):
        y = 0.020 + 0.156 - max(0.0, z - 0.460) * 0.26
        if k == 2:
            arc(m, [(0.0, y, z), (0.016, y + 0.016, z - 0.006), (0.010, y + 0.018, z - 0.026)], 0.0032, CREME, 5, 4)
        else:
            b(m, (0.0, y, z), (0.0165, 0.0095, 0.0165), OR, 10, 6)
    tour(m, [(0, 0.0, 0.675, 0.052, 0.048), (0, 0.004, 0.735, 0.048, 0.044)], CLAIR, 12)
    tete = Tete((0, 0.012, 0.830), 1.02, 1.45, CLAIR, SOMBRE, 1.10, iris=0x7A9A4A)
    l = tete.morceaux(barbe=SOMBRE)
    cap = l[0][3]
    # Un gros chapeau de feutre à bord relevé, une médaille.
    tour(cap, [(0, 0.008, 0.892, 0.150, 0.146, SOMBRE), (0, 0.008, 0.906, 0.166, 0.160, SOMBRE), (0, 0.006, 0.950, 0.158, 0.152, SOMBRE), (0, 0.004, 0.952, 0.128, 0.124, 0x4A2A18), (0, 0.0, 0.985, 0.118, 0.116, 0x4A2A18), (0, -0.006, 1.012, 0.070, 0.070, 0x4A2A18)], segs=20)
    b(cap, (0.050, 0.156, 0.930), (0.021, 0.010, 0.021), OR, 12, 7)
    for sx in (1, -1):
        for k in range(3):
            b(cap, tete.p(sx * (0.098 + 0.004 * k), -0.010 - 0.030 * k, -0.020), tete.r(0.030, 0.034, 0.050), fil_du_bois(SOMBRE, k), 9, 7)
    # Le sac sous le bras, ses bourdons par-dessus l'épaule, le chalumeau devant : tout souffle ensemble.
    sac = Modele()
    b(sac, (0.176, 0.080, 0.480), (0.108, 0.150, 0.122), ROUGE, 20, 13, Matrix.Rotation(0.35, 4, "X"))
    for k in range(5):
        a = -0.8 + 0.4 * k
        arc(sac, [(0.176 + 0.106 * math.sin(a), 0.080 - 0.080, 0.480 + 0.100 * math.cos(a)), (0.176 + 0.112 * math.sin(a), 0.090, 0.480 + 0.126 * math.cos(a)), (0.176 + 0.092 * math.sin(a), 0.205, 0.446 + 0.092 * math.cos(a))], 0.0048, CREME, 5, 6)
    for x, h in ((0.196, 0.40), (0.250, 0.32)):
        a, z = Vector((x, 0.000, 0.560)), Vector((x + 0.050, -0.090, 0.560 + h))
        sac.tube(a, z, 0.0165, 0.0145, 0x5A3218, O, 10)
        sac.tube(z, z + (z - a).normalized() * 0.060, 0.0225, 0.0300, 0x5A3218, O, 12)
        for t in (0.25, 0.62, 1.0):
            q = a.lerp(z, t)
            sac.tube(q - (z - a).normalized() * 0.008, q + (z - a).normalized() * 0.008, 0.0225, 0.0225, OR, O, 10)
    sac.tube((0.120, 0.200, 0.440), (0.020, 0.250, 0.250), 0.0135, 0.0190, 0x5A3218, O, 10)
    b(sac, (0.020, 0.250, 0.245), (0.028, 0.028, 0.015), OR, 10, 5)
    arc(sac, [(0.150, 0.180, 0.560), (0.110, 0.200, 0.640), (0.060, 0.176, 0.716)], 0.0115, 0x5A3218, 7, 6)
    membre(sac, [(0.128, 0.0, 0.612), (0.268, 0.040, 0.520), (0.086, 0.222, 0.392)], [0.048, 0.040, 0.028], BLEU)
    membre(sac, [(-0.128, 0.0, 0.612), (-0.206, 0.090, 0.450), (0.030, 0.240, 0.318)], [0.048, 0.040, 0.028], BLEU)
    for q in ((0.086, 0.226, 0.392), (0.050, 0.240, 0.322)):
        b(sac, q, (0.030, 0.027, 0.028), CLAIR, 9, 7)
        for k in range(3):
            b(sac, (q[0] - 0.012 * k - 0.006, q[1] + 0.024, q[2] - 0.010 * k + 0.012), (0.009, 0.014, 0.008), CLAIR, 7, 5)
    # L'indice : des grains de maïs, et la marque d'un bec dans la peau du sac.
    mais = Modele()
    for k, (x, y, z) in enumerate(((0.150, 0.150, 0.590), (0.176, 0.132, 0.604), (0.200, 0.156, 0.586), (0.160, 0.180, 0.570), (0.190, 0.110, 0.606))):
        b(mais, (x, y, z), (0.0125, 0.0100, 0.0145), 0xF6C93A if k % 2 else 0xF0B428, 8, 6, Matrix.Rotation(k * 1.1, 4, "Y"))
    for sx in (-1, 1):
        mais.tube((0.232 + 0.010 * sx, 0.200, 0.520), (0.232, 0.216, 0.496), 0.0060, 0.0035, CREUX, O, 6)
    return [["corps", None, (0, 0, 0), m]] + l + [["bras", "corps", (0.150, 0.040, 0.500), sac], ["indice", "bras", (0.176, 0.130, 0.590), mais]]


def belle():
    m = Modele()
    socle(m, 0.19)
    plis = lambda a, t: 1.0 + 0.075 * (1 - t) ** 1.5 * math.cos(10 * a)
    tour(m, [(0, 0.0, 0.0, 0.176, 0.150, foncer(BLEU, 0.8)), (0, 0.0, 0.050, 0.166, 0.142, BLEU), (0, 0.0, 0.240, 0.124, 0.108, BLEU), (0, 0.0, 0.420, 0.092, 0.080, BLEU), (0, 0.004, 0.500, 0.090, 0.076, BLEU), (0, 0.006, 0.580, 0.102, 0.084, BLEU),
             (0, 0.0, 0.640, 0.096, 0.070, BLEU), (0, 0.0, 0.676, 0.056, 0.048, CLAIR)], segs=24, relief=plis)
    tour(m, [(0, 0.0, 0.440, 0.100, 0.088, OR), (0, 0.0, 0.466, 0.098, 0.086, OR)], segs=20, bouts=(False, False))
    m.tube((0.010, 0.086, 0.452), (0.022, 0.134, 0.150), 0.0100, 0.0070, OR, O, 7)
    b(m, (0.022, 0.136, 0.140), 0.016, OR, 8, 6)
    # Le bord d'hermine de l'encolure.
    for k in range(13):
        a = math.tau * k / 13
        b(m, (0.082 * math.sin(a), 0.062 * math.cos(a), 0.654 - 0.012 * math.cos(a)), (0.021, 0.019, 0.017), CREME if k % 3 else 0xD9C9A8, 8, 6)
    tour(m, [(0, 0.0, 0.660, 0.038, 0.036), (0, 0.004, 0.730, 0.036, 0.034)], CLAIR, 12)
    # Une main sur le cœur.
    membre(m, [(-0.096, 0.0, 0.606), (-0.160, 0.050, 0.500), (-0.030, 0.108, 0.560)], [0.037, 0.030, 0.021], BLEU)
    b(m, (-0.018, 0.112, 0.566), (0.026, 0.020, 0.024), CLAIR, 9, 7)
    tete = Tete((0, 0.010, 0.816), 0.94, 0.70, CLAIR, SOMBRE, 0.96, iris=0x5E8C5A, lacet=-0.42, cils=True, levres=0xB04A40, trait=0.58)
    l = tete.morceaux(oreilles=False)
    cap = l[0][3]
    # Le hennin et son voile ; les tresses en macarons.
    t3 = tete.tour.to_3x3()
    base, pointe = tete.c + t3 @ Vector((0, -0.030, 0.062)), tete.c + t3 @ Vector((0, -0.180, 0.300))
    cap.tube(base, pointe, 0.104, 0.030, ROUGE, O, 18)
    b(cap, base, (0.107, 0.107, 0.060), ROUGE, 18, 8, tete.tour)
    for t in (0.10, 0.45, 0.80):
        q = base.lerp(pointe, t)
        r = 0.104 + (0.030 - 0.104) * t + 0.003
        cap.tube(q - (pointe - base).normalized() * 0.006, q + (pointe - base).normalized() * 0.006, r, r * 0.985, OR, O, 18)
    voile = [courbe([pointe, pointe + Vector((0.03, -0.06, -0.10)), Vector((0.050, -0.150, 0.800)), Vector((0.060, -0.110, 0.620))], k / 8) for k in range(9)]
    tour(cap, [(q.x, q.y, q.z, 0.018 + 0.010 * k, 0.010 + 0.004 * k, CREME) for k, q in enumerate(voile)], segs=12)
    for sx in (1, -1):
        b(cap, tete.p(sx * 0.100, 0.002, 0.000), tete.r(0.034, 0.046, 0.052), SOMBRE, 12, 8, tete.tour)
        b(cap, tete.p(sx * 0.122, 0.006, 0.000), tete.r(0.020, 0.026, 0.030), fil_du_bois(BOIS, 3), 10, 6, tete.tour)
    # Le bras tendu vers lui : le doigt attend toujours son anneau.
    bras = Modele()
    membre(bras, [(0.096, 0.0, 0.606), (0.170, 0.070, 0.520), (0.262, 0.130, 0.560)], [0.037, 0.030, 0.021], BLEU)
    b(bras, (0.280, 0.140, 0.568), (0.030, 0.022, 0.020), CLAIR, 9, 7)
    for k in range(4):
        bras.tube((0.296, 0.130 + 0.012 * k, 0.570), (0.336 - 0.006 * abs(k - 1), 0.134 + 0.016 * k, 0.566 - 0.004 * k), 0.0072, 0.0052, CLAIR, O, 6)
    # L'indice : une paillette bleue, grosse comme une soucoupe, prise dans l'ourlet.
    paillette = Modele()
    for r, y, teinte in ((0.052, 0.0, 0x1F6E8C), (0.039, 0.004, 0x39B0A2), (0.024, 0.008, 0x2B3FA0), (0.012, 0.012, 0xF2D25A)):
        paillette.tube((-0.052, 0.152 + y, 0.082), (-0.053, 0.160 + y, 0.083), r, r, teinte, O, 20)
    return [["corps", None, (0, 0, 0), m]] + l + [["bras", "corps", (0.096, 0.0, 0.606), bras], ["indice", "corps", (-0.052, 0.156, 0.082), paillette]]


def galant():
    m = Modele()
    socle(m, 0.19)
    for sx, y in ((1, 0.030), (-1, -0.020)):
        membre(m, [(sx * 0.056, y * 0.4, 0.360), (sx * 0.062, y + 0.020, 0.200), (sx * 0.062, y, 0.045)], [0.052, 0.042, 0.029], ROUGE if sx > 0 else CREME)
        arc(m, [(sx * 0.062, y - 0.030, 0.026), (sx * 0.068, y + 0.060, 0.020), (sx * 0.074, y + 0.150, 0.026)], 0.031, SOMBRE, 8, 5)
    tour(m, [(0, 0.0, 0.300, 0.150, 0.124, foncer(OCRE, 0.86)), (0, 0.0, 0.330, 0.146, 0.120, OCRE), (0, 0.0, 0.440, 0.104, 0.088, OCRE), (0, 0.0, 0.470, 0.100, 0.086, OCRE), (0, 0.0, 0.590, 0.126, 0.094, OCRE),
             (0, 0.0, 0.660, 0.120, 0.084, OCRE), (0, 0.0, 0.706, 0.062, 0.054, foncer(OCRE, 0.85))], segs=24, relief=lambda a, t: 1.0 + 0.07 * (1 - t) * math.cos(12 * a))
    tour(m, [(0, 0.0, 0.440, 0.110, 0.094, 0x4A2A18), (0, 0.0, 0.468, 0.106, 0.092, 0x4A2A18)], segs=20, bouts=(False, False))
    tour(m, [(0, 0.0, 0.690, 0.042, 0.040), (0, 0.004, 0.750, 0.040, 0.038)], CLAIR, 12)
    membre(m, [(0.116, 0.0, 0.630), (0.196, 0.010, 0.520), (0.120, 0.080, 0.450)], [0.050, 0.036, 0.026], OCRE)
    b(m, (0.112, 0.090, 0.446), (0.027, 0.024, 0.026), CLAIR, 9, 7)
    tete = Tete((0, 0.012, 0.842), 0.98, 0.95, CLAIR, SOMBRE, iris=0x6B4A2A, lacet=0.42)
    l = tete.morceaux(oreilles=False)
    cap = l[0][3]
    t3 = tete.tour.to_3x3()
    # Les cheveux au bol, le bonnet plat et sa plume.
    for k in range(11):
        a = math.radians(-125 + 25 * k) + math.pi
        c = tete.c + t3 @ Vector((0.098 * math.sin(a), 0.092 * math.cos(a) - 0.006, 0.010))
        b(cap, c, (0.036, 0.034, 0.070), fil_du_bois(SOMBRE, k), 9, 7)
    h = tete.c + t3 @ Vector((0, -0.006, 0.084))
    tour(cap, [(h.x, h.y, h.z - 0.020, 0.118, 0.114, BLEU), (h.x, h.y, h.z + 0.010, 0.142, 0.138, BLEU), (h.x, h.y, h.z + 0.040, 0.134, 0.130, BLEU), (h.x, h.y, h.z + 0.054, 0.070, 0.068, BLEU)], segs=18)
    pl = h + t3 @ Vector((0.120, 0.020, 0.020))
    pnj.plume(cap, pl, pl + t3 @ Vector((0.060, -0.130, 0.130)), 0.030, 0.009, CREME, 0.4, 10)
    # Il tend la main, deux doigts pincés sur un anneau qui n'y est plus.
    bras = Modele()
    membre(bras, [(-0.116, 0.0, 0.630), (-0.200, 0.080, 0.540), (-0.262, 0.170, 0.600)], [0.050, 0.036, 0.024], OCRE)
    b(bras, (-0.276, 0.186, 0.614), (0.027, 0.024, 0.025), CLAIR, 9, 7)
    bras.tube((-0.286, 0.196, 0.626), (-0.306, 0.216, 0.660), 0.0095, 0.0070, CLAIR, O, 6)
    bras.tube((-0.292, 0.190, 0.610), (-0.312, 0.216, 0.652), 0.0090, 0.0070, CLAIR, O, 6)
    for k in range(3):
        b(bras, (-0.270 + 0.010 * k, 0.206, 0.606 - 0.012 * k), (0.010, 0.013, 0.009), CLAIR, 7, 5)
    return [["corps", None, (0, 0, 0), m]] + l + [["bras", "corps", (-0.116, 0.0, 0.630), bras]]


# --- Ceux qui ne parlent pas ---------------------------------------------------------------------------------------

def petit_bonhomme(m, robe, coiffe=None, teint=BOIS, haut=1.0, longue=True, graine=0):
    """Un personnage debout, en robe ou en cotte. Rend la hauteur de son menton."""
    if longue:
        tour(m, [(0, 0.0, 0.0, 0.168, 0.140, foncer(robe, 0.8)), (0, 0.0, 0.060, 0.156, 0.130), (0, 0.0, 0.300, 0.120, 0.104), (0, 0.0, 0.450, 0.104, 0.090), (0, 0.004, 0.560, 0.122, 0.096), (0, 0.0, 0.640, 0.114, 0.084),
                 (0, 0.0, 0.690, 0.056, 0.050)], robe, 18, relief=lambda a, t: 1.0 + 0.075 * (1 - t) * math.cos(9 * a + graine), graine=graine)
    else:
        for sx in (1, -1):
            membre(m, [(sx * 0.058, 0, 0.320), (sx * 0.062, 0.015, 0.180), (sx * 0.062, 0, 0.040)], [0.052, 0.042, 0.032], SOMBRE)
            b(m, (sx * 0.068, 0.040, 0.026), (0.036, 0.068, 0.028), 0x4A2A18, 9, 6)
        tour(m, [(0, 0.0, 0.250, 0.148, 0.124, foncer(robe, 0.8)), (0, 0.0, 0.290, 0.140, 0.118), (0, 0.0, 0.430, 0.112, 0.096), (0, 0.004, 0.560, 0.124, 0.098), (0, 0.0, 0.640, 0.116, 0.086), (0, 0.0, 0.690, 0.058, 0.052)], robe, 18,
             relief=lambda a, t: 1.0 + 0.06 * (1 - t) * math.cos(10 * a + graine), graine=graine)
    m.tube((0, 0, 0.670), (0, 0.004, 0.740), 0.044, 0.042, teint, O, 10)
    return visage_dormant(m, (0, 0.010, 0.822), 1.0, teint)


def bras_de(m, robe, droite, gauche, r=1.0):
    """Deux bras : [coude, main] de chaque côté."""
    for sx, (coude, main) in ((-1, droite), (1, gauche)):
        membre(m, [(sx * 0.112, 0.0, 0.622), coude, main], [0.044 * r, 0.036 * r, 0.026 * r], robe)
        b(m, main, (0.029, 0.027, 0.029), CLAIR, 9, 7)


def aile_d_ange(m, sx, couleur=CREME):
    for k in range(6):
        a = math.radians(12 + 17 * k)
        long = 0.40 - 0.030 * k
        q = Vector((sx * 0.060, -0.060, 0.600 - 0.020 * k))
        pnj.plume(m, q, q + Vector((sx * math.sin(a) * long, -0.030, math.cos(a) * long)), 0.040, 0.012, melange(couleur, BOIS, 0.10 + 0.10 * (k % 2)), sx * 1.2, 8)


def cheveux_longs(m, t, couleur, coupe=0.10):
    for k in range(9):
        a = math.radians(-112 + 28 * k) + math.pi
        c = t.c + Vector((0.092 * math.sin(a), 0.086 * math.cos(a) - 0.004, -0.010))
        b(m, c, (0.040, 0.038, 0.080 + coupe * 0.5), fil_du_bois(couleur, k), 9, 7)
    r = bmesh.ops.create_uvsphere(m.bm, u_segments=16, v_segments=10, radius=1.0)
    v = m._finir(r["verts"], couleur, O, Matrix.Translation(t.c + Vector((0, -0.004, 0.010))) @ Matrix.Diagonal((0.113, 0.110, 0.124, 1.0)))
    bmesh.ops.delete(m.bm, geom=[s for s in v if s.co.y - t.c.y > 0.030 and s.co.z < t.c.z + 0.070], context="VERTS")


def f_ange(m, lys=True):
    """L'ange de l'Annonciation, son lys et sa bonne nouvelle."""
    t = petit_bonhomme(m, CREME, graine=1)
    cheveux_longs(m, t, OR)
    for sx in (1, -1):
        aile_d_ange(m, sx)
    bras_de(m, CREME, [(-0.190, 0.060, 0.500), (-0.130, 0.170, 0.590)], [(0.200, 0.050, 0.560), (0.240, 0.120, 0.720)])
    if lys:
        m.tube((-0.130, 0.176, 0.400), (-0.140, 0.180, 0.780), 0.0090, 0.0070, VERT, O, 6)
        for dx, dz in ((-0.040, 0.020), (0.030, 0.050), (-0.004, 0.090)):
            b(m, (-0.140 + dx, 0.186, 0.760 + dz), (0.024, 0.022, 0.034), 0xFFFFFF, 9, 6)


def f_marie(m):
    """Celle qui l'écoute, un livre ouvert à la main."""
    t = petit_bonhomme(m, BLEU, graine=2)
    r = bmesh.ops.create_uvsphere(m.bm, u_segments=18, v_segments=12, radius=1.0)
    v = m._finir(r["verts"], CREME, O, Matrix.Translation(t.c) @ Matrix.Diagonal((0.124, 0.122, 0.134, 1.0)))
    bmesh.ops.delete(m.bm, geom=[s for s in v if s.co.y - t.c.y > 0.036 and s.co.z < t.c.z + 0.080], context="VERTS")
    tour(m, [(0, -0.040, 0.560, 0.150, 0.080, CREME), (0, -0.030, 0.700, 0.128, 0.090, CREME), (0, -0.020, 0.800, 0.112, 0.090, CREME)], segs=14)
    bras_de(m, BLEU, [(-0.180, 0.060, 0.500), (-0.070, 0.170, 0.520)], [(0.180, 0.060, 0.500), (0.070, 0.170, 0.520)])
    for sx in (1, -1):
        pave(m, (sx * 0.050, 0.200, 0.545), (0.050, 0.008, 0.038), CREME, Matrix.Rotation(-0.7, 4, "X") @ Matrix.Rotation(sx * 0.25, 4, "Z"))


def f_moine(m):
    """Le moine : une bure, une corde, et un pâté qu'il croit bien caché."""
    robe = 0x6B4A30
    t = petit_bonhomme(m, robe, graine=3)
    for k in range(12):
        a = math.tau * k / 12
        if math.cos(a) < 0.86:
            b(m, t.c + Vector((0.100 * math.sin(a), 0.094 * math.cos(a), 0.030)), (0.030, 0.029, 0.036), SOMBRE, 8, 6)
    b(m, (0, 0.040, 0.400), (0.142, 0.130, 0.130), robe, 16, 10)
    m.tube((0, 0.0, 0.335), (0, 0.0, 0.355), 0.150, 0.150, CREME, O, 18)
    m.tube((0.050, 0.146, 0.345), (0.060, 0.150, 0.130), 0.0085, 0.0085, CREME, O, 6)
    bras_de(m, robe, [(-0.190, 0.060, 0.480), (-0.060, 0.190, 0.500)], [(0.190, 0.060, 0.480), (0.070, 0.190, 0.500)], 1.15)
    b(m, (0.005, 0.214, 0.520), (0.062, 0.050, 0.034), 0xC98A3E, 14, 8)
    b(m, (0.005, 0.214, 0.550), (0.014, 0.014, 0.014), 0xA86A28, 8, 5)


def f_buveur(m):
    """Le buveur de vin, son pichet, et le reste sur sa cotte."""
    t = petit_bonhomme(m, ROUGE, longue=False, graine=4)
    b(m, t.p(0, 0.122, -0.022), t.r(0.026, 0.028, 0.025), 0xB2402E, 10, 7)
    tour(m, [(0, 0.004, 0.905, 0.122, 0.118, VERT), (0, 0.0, 0.950, 0.104, 0.100, VERT), (0.030, -0.030, 1.000, 0.060, 0.056, VERT), (0.090, -0.060, 1.000, 0.026, 0.024, VERT)], segs=14)
    bras_de(m, ROUGE, [(-0.220, 0.060, 0.600), (-0.140, 0.180, 0.740)], [(0.200, 0.050, 0.500), (0.130, 0.150, 0.430)])
    tour(m, [(-0.120, 0.200, 0.690, 0.040, 0.040), (-0.112, 0.202, 0.730, 0.060, 0.060), (-0.092, 0.206, 0.800, 0.036, 0.036), (-0.082, 0.208, 0.830, 0.046, 0.046)], 0x8C9BA6, 14)
    arc(m, [(-0.164, 0.212, 0.715), (-0.206, 0.216, 0.770), (-0.126, 0.212, 0.812)], 0.0095, 0x8C9BA6, 7, 6)


def f_vigneron(m):
    """Le vigneron, sa serpette et sa hotte."""
    petit_bonhomme(m, VERT, longue=False, graine=5)
    tour(m, [(0, 0.010, 0.880, 0.178, 0.170, 0xCFA45A), (0, 0.010, 0.894, 0.180, 0.172, 0xCFA45A), (0, 0.006, 0.906, 0.112, 0.108, 0xCFA45A), (0, 0.0, 0.970, 0.096, 0.092, 0xCFA45A)], segs=18)
    tour(m, [(0, -0.150, 0.300, 0.080, 0.060), (0, -0.160, 0.520, 0.130, 0.090), (0, -0.165, 0.680, 0.160, 0.105)], 0xA47A44, 14)
    for k in range(12):
        a = k * 2.399
        b(m, (0.100 * math.sin(a) * (k / 12) ** 0.5, -0.165 + 0.066 * math.cos(a), 0.700 + 0.012 * (k % 3)), 0.030, 0x5E3A78 if k % 3 else 0x7C4F96, 8, 6)
    bras_de(m, VERT, [(-0.210, 0.050, 0.520), (-0.190, 0.170, 0.600)], [(0.200, 0.050, 0.500), (0.120, 0.180, 0.520)])
    m.tube((-0.190, 0.176, 0.560), (-0.192, 0.180, 0.660), 0.012, 0.012, SOMBRE, O, 7)
    arc(m, [(-0.192, 0.180, 0.660), (-0.180, 0.190, 0.740), (-0.120, 0.196, 0.760), (-0.090, 0.196, 0.720)], 0.0125, ACIER, 6, 7)
    for k in range(9):
        b(m, (0.120 + 0.024 * ((k % 3) - 1) * (1 - k / 12), 0.196 + 0.010 * (k % 2), 0.500 - 0.018 * k), 0.018, 0x6B4488, 8, 5)


def f_guerrier(m):
    """L'homme d'armes, la hallebarde et la moustache."""
    t = petit_bonhomme(m, 0x8A8F96, longue=False, graine=6)
    tour(m, [(0, 0.004, 0.880, 0.128, 0.124, ACIER), (0, 0.004, 0.910, 0.118, 0.114, ACIER), (0, 0.0, 0.970, 0.070, 0.068, ACIER), (0, 0.0, 0.990, 0.014, 0.014, ACIER)], segs=16)
    tour(m, [(0, 0.004, 0.872, 0.176, 0.168, ACIER), (0, 0.004, 0.884, 0.126, 0.120, ACIER)], segs=16)
    for sx in (1, -1):
        arc(m, [t.p(sx * 0.006, 0.112, -0.046), t.p(sx * 0.044, 0.104, -0.056), t.p(sx * 0.078, 0.090, -0.030)], 0.010, SOMBRE, 6, 5)
    bras_de(m, 0x8A8F96, [(-0.210, 0.050, 0.520), (-0.210, 0.150, 0.620)], [(0.190, 0.040, 0.500), (0.110, 0.110, 0.440)])
    m.tube((-0.212, 0.156, 0.010), (-0.214, 0.156, 1.060), 0.0115, 0.0105, SOMBRE, O, 7)
    pave(m, (-0.262, 0.156, 0.985), (0.050, 0.008, 0.054), ACIER, Matrix.Rotation(0.2, 4, "Y"))
    m.tube((-0.214, 0.156, 1.050), (-0.214, 0.156, 1.170), 0.0150, 0.0010, ACIER, O, 6)


def f_samson(m):
    """Samson et le lion : c'est le lion qui a l'air surpris."""
    t = petit_bonhomme(m, ROUGE, longue=False, graine=7)
    cheveux_longs(m, t, SOMBRE, 0.16)
    b(m, (0.0, 0.160, 0.170), (0.170, 0.110, 0.110), 0xC08A42, 16, 10)                      # le corps du lion, couché devant
    c = Vector((0.110, 0.235, 0.330))
    for k in range(12):
        a = math.tau * k / 12
        b(m, c + Vector((0.080 * math.sin(a), -0.030, 0.080 * math.cos(a))), (0.036, 0.034, 0.036), fil_du_bois(0x8A5524, k), 8, 6)
    b(m, c, (0.072, 0.066, 0.070), 0xC98F46, 14, 9)
    b(m, c + Vector((0, 0.052, -0.022)), (0.042, 0.032, 0.030), 0xDCA962, 12, 7)
    b(m, c + Vector((0, 0.076, -0.044)), (0.024, 0.014, 0.020), CREUX, 10, 6)
    b(m, c + Vector((0, 0.084, -0.006)), (0.015, 0.011, 0.011), ENCRE, 8, 5)
    for sx in (1, -1):
        b(m, c + Vector((sx * 0.028, 0.056, 0.026)), (0.016, 0.010, 0.019), CREME, 9, 6)
        b(m, c + Vector((sx * 0.027, 0.066, 0.026)), (0.006, 0.005, 0.008), ENCRE, 7, 5)
    bras_de(m, CLAIR, [(-0.200, 0.080, 0.500), (0.040, 0.250, 0.410)], [(0.230, 0.080, 0.500), (0.185, 0.250, 0.400)], 1.2)
    arc(m, [(-0.150, 0.180, 0.150), (-0.240, 0.200, 0.240), (-0.200, 0.200, 0.340)], 0.014, 0xC08A42, 7, 6)
    b(m, (-0.200, 0.200, 0.352), (0.028, 0.026, 0.034), 0x8A5524, 8, 6)


def f_pelican(m):
    """Le pélican, et trois petits qui réclament."""
    b(m, (0, 0.0, 0.300), (0.130, 0.170, 0.190), CREME, 18, 12)
    pts = [courbe([Vector(q) for q in ((0, 0.090, 0.420), (0, 0.190, 0.600), (0, 0.120, 0.760), (0, 0.190, 0.800))], k / 9) for k in range(10)]
    tour(m, [(q.x, q.y, q.z, 0.070 - 0.0030 * k, 0.066 - 0.0030 * k) for k, q in enumerate(pts)], CREME, 12)
    b(m, (0, 0.200, 0.806), (0.058, 0.066, 0.056), CREME, 14, 9)
    m.tube((0, 0.235, 0.800), (0, 0.250, 0.560), 0.030, 0.006, 0xD98A34, O, 9)
    b(m, (0, 0.256, 0.700), (0.028, 0.030, 0.080), 0xE8B060, 10, 8)
    for sx in (1, -1):
        b(m, (sx * 0.046, 0.236, 0.826), (0.011, 0.012, 0.013), ENCRE, 8, 6)
        for k in range(5):
            pnj.plume(m, (sx * 0.110, 0.020, 0.420 - 0.030 * k), (sx * (0.250 - 0.016 * k), -0.080, 0.520 - 0.100 * k), 0.042, 0.014, melange(CREME, BOIS, 0.12 * (k % 3)), sx * 0.9, 8)
    tour(m, [(0, 0.090, 0.020, 0.150, 0.110), (0, 0.100, 0.090, 0.190, 0.140), (0, 0.100, 0.130, 0.176, 0.126)], 0x7A5A34, 14, relief=lambda a, t: 1 + 0.05 * math.sin(13 * a))
    for x in (-0.090, 0.0, 0.090):
        b(m, (x, 0.150, 0.170), (0.038, 0.038, 0.046), 0xE9D9B0, 10, 7)
        m.tube((x, 0.175, 0.200), (x * 0.9, 0.200, 0.250), 0.018, 0.003, 0xD98A34, O, 7)
        b(m, (x + 0.018, 0.184, 0.182), 0.006, ENCRE, 6, 4)


def f_griffon(m):
    """Le griffon : un lion qui aurait mangé un aigle."""
    b(m, (0, -0.010, 0.300), (0.120, 0.160, 0.190), 0xB07B3C, 16, 11)
    for sx in (1, -1):
        membre(m, [(sx * 0.072, 0.100, 0.350), (sx * 0.084, 0.150, 0.180), (sx * 0.084, 0.150, 0.040)], [0.050, 0.036, 0.030], 0xB07B3C)
        for k in range(3):
            b(m, (sx * 0.084 + 0.022 * (k - 1), 0.186, 0.022), (0.013, 0.030, 0.014), OR, 7, 5)
        b(m, (sx * 0.110, -0.030, 0.140), (0.068, 0.100, 0.110), 0xA06E34, 12, 8)
        for k in range(6):
            a = math.radians(14 + 15 * k)
            q = Vector((sx * 0.080, -0.060, 0.460 - 0.014 * k))
            pnj.plume(m, q, q + Vector((sx * math.sin(a) * 0.34, -0.050, math.cos(a) * (0.42 - 0.04 * k))), 0.042, 0.014, melange(0x8A5524, CREME, 0.18 * (k % 3)), sx * 1.2, 8)
        m.tube((sx * 0.040, 0.050, 0.700), (sx * 0.062, 0.030, 0.770), 0.020, 0.003, 0x8A5524, O, 6)
        b(m, (sx * 0.044, 0.134, 0.650), (0.013, 0.014, 0.016), OR, 9, 6)
        b(m, (sx * 0.048, 0.146, 0.650), (0.006, 0.006, 0.008), ENCRE, 7, 4)
    tour(m, [(0, 0.050, 0.420, 0.100, 0.100, 0x8A5524), (0, 0.070, 0.520, 0.082, 0.082, 0x9A6430), (0, 0.080, 0.600, 0.070, 0.074, 0xA87038)], segs=14, relief=lambda a, t: 1 + 0.07 * math.cos(8 * a))
    b(m, (0, 0.082, 0.650), (0.070, 0.078, 0.066), 0xB07B3C, 14, 9)
    arc(m, [(0, 0.140, 0.655), (0, 0.200, 0.645), (0, 0.206, 0.590)], 0.026, OR, 9, 6)


def f_singe(m):
    """Le singe, qui imite les passants."""
    b(m, (0, 0.0, 0.220), (0.120, 0.112, 0.150), 0x8A5A34, 14, 10)
    b(m, (0, 0.046, 0.230), (0.082, 0.080, 0.110), CLAIR, 12, 9)
    c = Vector((0, 0.040, 0.480))
    b(m, c, (0.098, 0.092, 0.098), 0x8A5A34, 16, 11)
    b(m, c + Vector((0, 0.050, -0.014)), (0.070, 0.056, 0.066), CLAIR, 14, 9)
    b(m, c + Vector((0, 0.094, -0.036)), (0.044, 0.030, 0.030), melange(CLAIR, CREME, 0.3), 12, 8)
    arc(m, [c + Vector((-0.036, 0.112, -0.040)), c + Vector((0, 0.126, -0.052)), c + Vector((0.036, 0.112, -0.040))], 0.0050, CREUX, 5, 5)
    for sx in (1, -1):
        b(m, c + Vector((sx * 0.102, 0.004, 0.006)), (0.018, 0.036, 0.042), CLAIR, 10, 7)
        b(m, c + Vector((sx * 0.028, 0.098, 0.012)), (0.015, 0.010, 0.018), CREME, 9, 6)
        b(m, c + Vector((sx * 0.026, 0.107, 0.012)), (0.007, 0.005, 0.009), ENCRE, 7, 5)
        membre(m, [(sx * 0.080, 0.050, 0.140), (sx * 0.170, 0.120, 0.180), (sx * 0.110, 0.160, 0.040)], [0.050, 0.038, 0.028], 0x8A5A34)
        b(m, (sx * 0.112, 0.186, 0.026), (0.034, 0.052, 0.022), CLAIR, 9, 6)
    membre(m, [(0.092, 0.020, 0.330), (0.190, 0.080, 0.360), (0.100, 0.120, 0.560)], [0.040, 0.030, 0.024], 0x8A5A34)
    b(m, (0.092, 0.120, 0.576), (0.026, 0.024, 0.030), CLAIR, 9, 6)
    membre(m, [(-0.092, 0.020, 0.330), (-0.180, 0.090, 0.260), (-0.090, 0.160, 0.200)], [0.040, 0.030, 0.024], 0x8A5A34)
    b(m, (-0.080, 0.168, 0.196), (0.028, 0.024, 0.026), CLAIR, 9, 6)
    arc(m, [(0, -0.100, 0.120), (0.140, -0.120, 0.100), (0.220, -0.060, 0.220), (0.180, -0.020, 0.300)], 0.018, 0x8A5A34, 7, 8)


def f_sphinx(m):
    """Le sphinx, qui a oublié sa question."""
    b(m, (0, -0.040, 0.180), (0.130, 0.200, 0.130), 0xC29A5C, 16, 10)
    for sx in (1, -1):
        m.tube((sx * 0.074, 0.060, 0.060), (sx * 0.074, 0.230, 0.044), 0.044, 0.036, 0xC29A5C, O, 10)
        b(m, (sx * 0.074, 0.244, 0.040), (0.042, 0.040, 0.034), 0xD0AA70, 9, 6)
        b(m, (sx * 0.104, 0.030, 0.430), (0.040, 0.046, 0.120), BLEU, 10, 8)
    tour(m, [(0, 0.050, 0.200, 0.100, 0.090), (0, 0.060, 0.330, 0.072, 0.066)], 0xC29A5C, 12)
    t = visage_dormant(m, (0, 0.070, 0.440), 0.92, CLAIR)
    tour(m, [(0, 0.056, 0.500, 0.112, 0.108, BLEU), (0, 0.050, 0.545, 0.108, 0.104, OR), (0, 0.040, 0.580, 0.070, 0.066, BLEU)], segs=16)


def f_dragon(m):
    """Le dragon de saint Georges, enroulé au poteau, pas très rassuré."""
    pts = [courbe([Vector(q) for q in ((0.0, -0.060, 0.020), (0.170, 0.040, 0.100), (0.0, 0.170, 0.200), (-0.170, 0.040, 0.300), (0.0, 0.090, 0.420), (0.080, 0.130, 0.560), (0.020, 0.170, 0.660))], k / 26) for k in range(27)]
    tour(m, [(q.x, q.y, q.z, 0.026 + 0.060 * math.sin(math.pi * min(1.0, k / 22)), 0.026 + 0.056 * math.sin(math.pi * min(1.0, k / 22))) for k, q in enumerate(pts)], 0x4E7A4A, 12)
    for k in range(3, 24, 2):
        q = pts[k]
        d = Vector((q.x, q.y - 0.05, 0.0))
        d = d.normalized() if d.length > 0.02 else Vector((0, 1, 0))
        e = 0.050 * math.sin(math.pi * min(1.0, k / 22)) + 0.022
        m.tube(q + d * e + Vector((0, 0, 0.010)), q + d * (e + 0.034) + Vector((0, 0, 0.044)), 0.016, 0.001, OR, O, 5)
    c = Vector((0.020, 0.200, 0.690))
    b(m, c, (0.060, 0.076, 0.054), 0x5A8A54, 14, 9)
    b(m, c + Vector((0, 0.074, -0.018)), (0.040, 0.056, 0.030), 0x5A8A54, 12, 8)
    b(m, c + Vector((0, 0.080, -0.048)), (0.032, 0.046, 0.016), 0x3E6A3E, 10, 6)
    for sx in (1, -1):
        b(m, c + Vector((sx * 0.034, 0.040, 0.038)), (0.018, 0.018, 0.020), CREME, 9, 6)
        b(m, c + Vector((sx * 0.036, 0.055, 0.040)), (0.007, 0.007, 0.010), ENCRE, 7, 5)
        m.tube(c + Vector((sx * 0.030, -0.030, 0.040)), c + Vector((sx * 0.060, -0.080, 0.110)), 0.016, 0.002, OR, O, 6)
        for k in range(4):
            a = math.radians(20 + 24 * k)
            q = Vector((sx * 0.070, 0.020, 0.420))
            pnj.plume(m, q, q + Vector((sx * 0.24 * math.sin(a), -0.060, 0.26 * math.cos(a))), 0.040, 0.010, 0x3E6A3E if k % 2 else 0x5A8A54, sx * 1.1, 7)


def f_centaure(m):
    """Le centaure, arc bandé, qui vise une enseigne."""
    b(m, (0.030, -0.030, 0.270), (0.180, 0.120, 0.110), 0x94602F, 16, 10)
    for x, y in ((0.170, 0.030), (0.140, -0.080), (-0.110, 0.050), (-0.080, -0.080)):
        membre(m, [(x, y, 0.230), (x - 0.010, y + 0.020, 0.130), (x, y, 0.030)], [0.044, 0.030, 0.022], 0x94602F)
        b(m, (x, y + 0.010, 0.018), (0.026, 0.030, 0.018), ENCRE, 8, 5)
    arc(m, [(0.200, -0.030, 0.320), (0.280, -0.020, 0.280), (0.290, -0.010, 0.120)], 0.024, SOMBRE, 8, 7)
    tour(m, [(-0.110, 0.0, 0.270, 0.090, 0.086, 0x94602F), (-0.120, 0.004, 0.380, 0.086, 0.076, VERT), (-0.120, 0.006, 0.500, 0.104, 0.082, VERT), (-0.120, 0.0, 0.560, 0.056, 0.050, CLAIR)], segs=14)
    t = visage_dormant(m, (-0.120, 0.012, 0.690), 0.95, CLAIR)
    cheveux_longs(m, t, SOMBRE)
    membre(m, [(-0.220, 0.0, 0.500), (-0.290, 0.090, 0.500), (-0.330, 0.190, 0.500)], [0.040, 0.032, 0.024], CLAIR)
    membre(m, [(-0.020, 0.0, 0.500), (0.080, 0.070, 0.500), (-0.040, 0.150, 0.510)], [0.040, 0.032, 0.024], CLAIR)
    arc(m, [(-0.330, 0.200, 0.740), (-0.400, 0.240, 0.620), (-0.350, 0.210, 0.500), (-0.400, 0.240, 0.380), (-0.330, 0.200, 0.260)], 0.0115, 0x5A3218, 7, 12)
    m.tube((-0.330, 0.200, 0.740), (-0.044, 0.160, 0.506), 0.0025, 0.0025, CREME, O, 4)
    m.tube((-0.044, 0.160, 0.506), (-0.330, 0.200, 0.260), 0.0025, 0.0025, CREME, O, 4)
    m.tube((-0.040, 0.160, 0.506), (-0.440, 0.250, 0.500), 0.0055, 0.0055, CREME, O, 5)


def f_chauve_souris(m):
    """Pendue la tête en bas, comme il se doit."""
    b(m, (0, 0.040, 0.280), (0.070, 0.066, 0.110), 0x4A3440, 12, 9)
    c = Vector((0, 0.060, 0.140))
    b(m, c, (0.062, 0.060, 0.058), 0x5A4250, 14, 9)
    for sx in (1, -1):
        m.tube(c + Vector((sx * 0.036, 0.0, -0.030)), c + Vector((sx * 0.064, 0.0, -0.110)), 0.030, 0.004, 0x5A4250, O, 8)
        b(m, c + Vector((sx * 0.024, 0.052, 0.004)), (0.013, 0.010, 0.014), OR, 8, 6)
        b(m, c + Vector((sx * 0.024, 0.061, 0.004)), (0.006, 0.005, 0.008), ENCRE, 6, 4)
        for k in range(4):
            q = Vector((sx * 0.060, 0.020, 0.330))
            a = math.radians(70 + 26 * k)
            pnj.plume(m, q, q + Vector((sx * 0.25 * math.sin(a), 0.0, 0.25 * math.cos(a))), 0.050, 0.008, 0x3A2832 if k % 2 else 0x4A3440, sx * 1.4, 7)
        m.tube((sx * 0.024, 0.030, 0.370), (sx * 0.024, 0.016, 0.440), 0.009, 0.007, 0x3A2832, O, 5)


def engoulant(m, o, vers, haut, k=1.0):
    """Une gueule de monstre qui mord le bout d'une sablière : `vers` montre la rue, `haut` le ciel."""
    y, z = Vector(vers).normalized(), Vector(haut).normalized()
    rep = Matrix((y.cross(z).normalized(), y, z)).transposed().to_4x4()
    M = Matrix.Translation(Vector(o)) @ rep @ Matrix.Scale(k, 4)

    def bb(c, r, teinte, segs=12, anneaux=8):
        s = bmesh.ops.create_uvsphere(m.bm, u_segments=segs, v_segments=anneaux, radius=1.0)
        m._finir(s["verts"], teinte, O, M @ Matrix.Translation(Vector(c)) @ Matrix.Diagonal((r[0], r[1], r[2], 1.0)))
    bb((0, 0.060, 0.060), (0.150, 0.150, 0.120), SOMBRE, 16, 11)
    bb((0, 0.170, 0.060), (0.100, 0.100, 0.066), BOIS, 14, 9)
    bb((0, 0.110, -0.090), (0.110, 0.130, 0.046), SOMBRE, 14, 8)
    bb((0, 0.150, -0.020), (0.086, 0.100, 0.048), CREUX, 12, 8)
    for sx in (1, -1):
        bb((sx * 0.066, 0.140, 0.140), (0.040, 0.034, 0.044), CREME)
        bb((sx * 0.064, 0.168, 0.140), (0.017, 0.012, 0.021), ENCRE, 9, 6)
        bb((sx * 0.070, 0.150, 0.186), (0.054, 0.036, 0.018), CREUX, 10, 6)
        bb((sx * 0.036, 0.252, 0.076), (0.018, 0.016, 0.014), CREUX, 8, 5)
        bb((sx * 0.150, 0.030, 0.120), (0.044, 0.034, 0.086), SOMBRE, 10, 7)
        for x in (0.030, 0.066):
            for z0, sens in ((0.010, -1), (-0.062, 1)):
                bb((sx * x, 0.226 - x * 0.7, z0 + sens * 0.012), (0.011, 0.011, 0.022), CREME, 7, 5)


# --- L'arbre de vie -----------------------------------------------------------------------------------------------

def arbre_de_vie(m, alea):
    """Le pommier sculpté du coin : Adam et Ève n'y sont plus depuis la Révolution."""
    tour(m, [(0, 0, -0.55, 0.50, 0.50, 0x8B8076), (0, 0, 0.40, 0.48, 0.48, 0x8B8076), (0, 0, 0.50, 0.40, 0.40, 0x968A7E), (0, 0, 0.56, 0.36, 0.36, 0x968A7E)], segs=8)
    tronc = [(0.0, 0.0, 0.50, 0.30), (0.02, 0.01, 0.62, 0.235), (0.045, 0.02, 0.95, 0.190), (0.02, 0.0, 1.35, 0.180), (-0.03, 0.0, 1.75, 0.190), (-0.01, 0.0, 2.10, 0.235), (0, 0, 2.55, 0.330)]
    pts = [courbe([Vector(q[:3]) for q in tronc], k / 18) for k in range(19)]
    rayons = [courbe([Vector((q[3], 0, 0)) for q in tronc], k / 18).x for k in range(19)]
    tour(m, [(q.x, q.y, q.z, r, r) for q, r in zip(pts, rayons)], 0x7A5230, 18, relief=lambda a, t: 1.0 + 0.10 * math.sin(5 * a + 7 * t) + 0.05 * math.sin(11 * a - 9 * t))
    for k in range(7):                                  # les racines
        a = math.tau * k / 7 + 0.3
        d = Vector((math.cos(a), math.sin(a), 0))
        arc(m, [d * 0.16 + Vector((0, 0, 0.80)), d * 0.26 + Vector((0, 0, 0.62)), d * 0.40 + Vector((0, 0, 0.55))], 0.050, 0x6E4828, 7, 5)
    for k in range(9):                                  # les branches qui portent la tourelle
        a = math.tau * k / 9 + 0.15
        d = Vector((math.cos(a), math.sin(a), 0))
        arc(m, [d * 0.14 + Vector((0, 0, 1.82)), d * 0.32 + Vector((0, 0, 2.18)), d * 0.62 + Vector((0, 0, 2.42)), d * 0.86 + Vector((0, 0, 2.80))], 0.056, 0x7A5230, 7, 8)
    for k in range(150):                                # des feuilles taillées une à une
        f = (k + 0.5) / 150
        a = k * 2.399963
        z = 1.92 + 0.94 * f
        r = 0.30 + 0.62 * f ** 1.2 + alea.uniform(-0.03, 0.05)
        c = Vector((math.cos(a) * r, math.sin(a) * r, z + alea.uniform(-0.03, 0.03)))
        d = Vector((math.cos(a + 0.5), math.sin(a + 0.5), 0.55)).normalized()
        n = Vector((math.cos(a), math.sin(a), -0.35)).normalized()
        cote = d.cross(n).normalized()
        n = cote.cross(d).normalized()
        rot = Matrix((cote, d, n)).transposed().to_4x4()
        teinte = melange(0x7C8A3E, 0x8F6A38, alea.uniform(0.0, 0.75))
        b(m, c, (0.060, 0.098, 0.016), teinte, 8, 5, rot)
        m.tube(c - d * 0.088 + n * 0.012, c + d * 0.080 + n * 0.015, 0.0060, 0.0025, foncer(teinte, 0.72), O, 4)
    for k in range(13):
        a = k * 2.399963 + 0.7
        z = 2.00 + 0.055 * k
        r = 0.42 + 0.036 * k
        c = Vector((math.cos(a) * r, math.sin(a) * r, z))
        b(m, c, (0.066, 0.066, 0.062), 0xB43A28 if k % 4 else 0xD08A34, 12, 8)
        m.tube(c + Vector((0, 0, 0.050)), c + Vector((0.012, 0, 0.092)), 0.007, 0.005, SOMBRE, O, 5)


# --- La façade ------------------------------------------------------------------------------------------------------

# Les mêmes mesures que dans scripts/maison_adam.gd, comptées depuis le coin de la maison : x vers l'est, y vers le nord, z en haut.
COIN = Vector((138.39, 17.12))


def facade(a, b_, dehors):
    """Le repère d'une façade : (x le long du mur, hauteur, avancée) -> point, et l'angle des figures."""
    milieu = (Vector(a) + Vector(b_)) * 0.5 - COIN
    n = Vector(dehors).normalized()
    r = Vector((n.y, -n.x))

    def ou(x, y, z):
        q = milieu + r * x + n * z
        return Vector((q.x, -q.y, y))
    # Dans Blender, le sud (z du jeu) est -Y.
    return ou, math.atan2(-n.x, -n.y)


def joindre(m, s, place=Matrix.Identity(4)):
    """Verse le modèle `s` dans `m`."""
    s.bm.transform(place)
    maille = bpy.data.meshes.new("t")
    s.bm.to_mesh(maille)
    s.bm.free()
    m.bm.from_mesh(maille)
    bpy.data.meshes.remove(maille)


def poser(m, fabrique, place, angle, k):
    """Modèle une figure à part, l'allège (on la voit d'en bas, à quelques mètres), puis la pose sur la façade."""
    s = Modele()
    fabrique(s)
    alleger(s)
    joindre(m, s, Matrix.Translation(place) @ Matrix.Rotation(angle, 4, "Z") @ Matrix.Scale(k, 4))


def alleger(m, part=0.36):
    """Garde `part` des facettes, sans abîmer les silhouettes ni les couleurs."""
    maille = bpy.data.meshes.new("leger")
    bmesh.ops.triangulate(m.bm, faces=m.bm.faces)
    m.bm.to_mesh(maille)
    objet = bpy.data.objects.new("leger", maille)
    bpy.context.scene.collection.objects.link(objet)
    reduire = objet.modifiers.new("reduire", "DECIMATE")
    reduire.ratio = part
    faite = objet.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    m.bm.clear()
    m.bm.from_mesh(faite)
    m.couleur = m.bm.loops.layers.color.get("Col")
    m.os = m.bm.verts.layers.int.get("os")
    bpy.data.objects.remove(objet)
    bpy.data.meshes.remove(maille)


def figures():
    m = Modele()
    alea = random.Random(1491)
    arbre = Modele()
    arbre_de_vie(arbre, alea)
    alleger(arbre, 0.5)
    joindre(m, arbre)
    place, ap = facade((138.39, 17.12), (145.55, 21.50), (-0.5218, 0.8530))
    rue, ar = facade((141.65, 7.77), (138.39, 17.12), (-0.9442, -0.3294))

    def avec_socle(f):
        def g(s):
            socle(s, 0.17)
            f(s)
        return g
    # [façade, figure, x, hauteur des pieds, avancée, taille] ; les poteaux de scripts/maison_adam.gd.
    for ou, angle, f, x, y, z, k in (
            (place, ap, f_dragon, 0.20, 5.55, 0.52, 0.92), (place, ap, f_centaure, 4.02, 5.62, 0.52, 0.90), (place, ap, f_pelican, -1.62, 5.62, 0.42, 0.86),
            (place, ap, f_buveur, 0.20, 8.62, 0.64, 0.82), (place, ap, f_vigneron, 4.02, 8.62, 0.64, 0.82), (place, ap, f_sphinx, 0.20, 11.20, 0.76, 0.86),
            (rue, ar, lambda s: f_ange(s), -1.66, 5.55, 0.86, 0.90), (rue, ar, f_marie, 0.82, 5.55, 0.86, 0.90), (rue, ar, f_moine, -4.80, 5.60, 0.50, 0.88),
            (rue, ar, f_samson, -1.66, 8.55, 0.98, 0.84), (rue, ar, f_griffon, 0.82, 8.58, 0.98, 0.90), (rue, ar, f_guerrier, -4.80, 8.62, 0.62, 0.82),
            (rue, ar, f_singe, -3.17, 1.95, 0.46, 0.95)):
        poser(m, avec_socle(f), ou(x, y, z), angle, k)
    for ou, angle, x, y, z in ((place, ap, 1.65, 12.62, 0.98), (rue, ar, 3.30, 10.95, 0.70)):
        poser(m, f_chauve_souris, ou(x, y - 0.44, z), angle, 0.9)
    # Les engoulants, au bout des sablières et des pieds de pignon.
    for ou, x, y, z, vers in ((place, 4.24, 3.36, 0.44, 1), (place, 4.24, 6.86, 0.56, 1), (place, 4.24, 9.56, 0.68, 1), (rue, -4.98, 3.36, 0.44, -1), (rue, -4.98, 6.86, 0.56, -1), (rue, -4.98, 9.56, 0.68, -1),
                              (place, 4.60, 12.30, 0.86, 1), (rue, -4.62, 12.30, 0.86, -1)):
        o = ou(x, y, z)
        engoulant(m, o, ou(x, y, z + 1.0) - o, (0, 0, 1), 0.92)
    return m


# --- Le voleur ------------------------------------------------------------------------------------------------------

ARDOISE_N, NUIT_N, SARCELLE, PAON, LILAS = 0x2C5C74, 0x1C3650, 0x3C94A0, 0x2E4FA8, 0x7A4FA6


def narcisse():
    """Les morceaux de Pixel, repeints par un pigeon qui a vu un paon une fois : une huppe d'épingles, un monocle, et une roue
    faite de tout ce qui brille."""
    gardees = {k: getattr(pnj, k) for k in ("GRIS", "CLAIR", "ARDOISE", "NUIT", "VERT", "VIOLET", "PATTE")}
    pnj.GRIS, pnj.CLAIR, pnj.ARDOISE, pnj.NUIT, pnj.VERT, pnj.VIOLET, pnj.PATTE = SARCELLE, 0x9FD3D0, ARDOISE_N, NUIT_N, PAON, LILAS, 0xD98A4A
    try:
        morceaux = {"corps": pnj.corps(badge=False), "tete": pnj.tete(bandeau=False), "bec": pnj.bec(), "paupiere": pnj.paupiere(0x2F7E8C), "sourcil": pnj.sourcil(),
                    "aile_G": pnj.aile(1), "aile_D": pnj.aile(-1), "queue": roue()}
    finally:
        for k, v in gardees.items():
            setattr(pnj, k, v)
    t = morceaux["tete"]
    # La huppe : trois épingles à tête de verre.
    for dx, long, teinte in ((-0.034, 0.090, OR), (0.0, 0.118, 0xE0508A), (0.034, 0.090, OR)):
        a = pnj.CENTRE_TETE + Vector((dx * 0.5, -0.010, 0.080))
        z = a + Vector((dx * 1.1, -0.030, long))
        t.tube(a, z, 0.0034, 0.0026, ACIER, O, 5)
        b(t, z, 0.0125, teinte, 10, 7)
    # Le monocle, sur l'œil de gauche, et sa chaînette.
    p, n = pnj.sur_la_tete(-44, 6, 1.03)
    rep = pnj.face_a(n)
    for k in range(20):
        a0, a1 = math.tau * k / 20, math.tau * (k + 1) / 20
        t.tube(p + rep.to_3x3() @ Vector((0.050 * math.cos(a0), 0.008, 0.052 * math.sin(a0))), p + rep.to_3x3() @ Vector((0.050 * math.cos(a1), 0.008, 0.052 * math.sin(a1))), 0.0050, 0.0050, OR, O, 6)
    c = p + rep.to_3x3() @ Vector((-0.040, 0.008, -0.034))
    arc(t, [c, c + Vector((-0.030, -0.040, -0.060)), c + Vector((0.010, -0.080, -0.090))], 0.0032, OR, 5, 8)
    # Un collier de capsules, plus beau qu'un badge.
    m = morceaux["corps"]
    for k in range(9):
        a = math.radians(-100 + 25 * k)
        q = Vector((math.sin(a) * 0.110, 0.112 + math.cos(a) * 0.112, 0.262 - 0.036 * max(0.0, math.cos(a))))
        d = Vector((math.sin(a), math.cos(a), 0.25)).normalized()
        m.tube(q, q + d * 0.010, 0.021, 0.018, (0xD0402E, OR, 0x3E7FC0)[k % 3], O, 12)
    return morceaux


def roue():
    """La queue de paon : neuf plumes rapportées, un trésor au bout de chacune."""
    m = Modele()
    base = Vector((0, -0.135, 0.200))
    for k in range(5):
        a = math.radians(-24 + 12 * k)
        pnj.plume(m, (0.012 * (k - 2), -0.120, 0.186), (0.150 * math.sin(a), -0.135 - 0.110 * math.cos(a), 0.150), 0.022, 0.0065, NUIT_N)
    for k in range(9):
        a = math.radians(-76 + 19 * k)
        d = Vector((math.sin(a), -0.30, math.cos(a))).normalized()
        bout = base + d * (0.42 - 0.012 * abs(k - 4))
        n = Vector((0, 1, 0.12)).normalized()
        cote = d.cross(n).normalized()
        n2 = cote.cross(d).normalized()
        if n2.y < 0:
            n2 = -n2
        rot = Matrix((cote, d, n2)).transposed().to_4x4()
        m.tube(base, bout, 0.0060, 0.0040, 0x2E6A5A, O, 6)
        b(m, base.lerp(bout, 0.66), (0.036, 0.130, 0.006), (0x2F8F7A, 0x2A7F92)[k % 2], 12, 6, rot)
        b(m, base.lerp(bout, 0.76), (0.030, 0.080, 0.009), (0x58B88A, 0x4AA6B8)[k % 2], 12, 6, rot)
        M = Matrix.Translation(bout) @ rot
        brillant(m, M, k)
    return m


def brillant(m, M, k):
    """Le bout de chaque plume : une cuillère, une capsule, une clé… `M` : x en travers, y vers le bout, z vers celui qui regarde."""
    def q(x, y, z):
        return M @ Vector((x, y, z))

    def disque(r, z0, z1, teinte, segs=18, y=0.0):
        m.tube(q(0, y, z0), q(0, y, z1), r, r, teinte, O, segs)
    rot = M.to_3x3().to_4x4()
    if k in (0, 8):                 # une petite cuillère
        m.tube(q(0, -0.060, 0.012), q(0, 0.004, 0.012), 0.0055, 0.0045, ACIER, O, 7)
        b(m, q(0, 0.030, 0.014), (0.022, 0.032, 0.008), ACIER, 14, 8, rot)
        b(m, q(0, 0.032, 0.021), (0.014, 0.022, 0.004), 0xEEF4FA, 12, 6, rot)
    elif k in (1, 7):               # une capsule
        disque(0.034, 0.004, 0.014, 0xC8382C if k == 1 else 0x2F7FC4, 16)
        for i in range(14):
            a = math.tau * i / 14
            b(m, q(0.034 * math.cos(a), 0.034 * math.sin(a), 0.007), 0.0062, 0xDDE3EA, 6, 4)
        disque(0.018, 0.014, 0.017, CREME, 14)
    elif k in (2, 6):               # une pièce, un bouton
        disque(0.036, 0.004, 0.014, OR, 20)
        disque(0.027, 0.014, 0.017, foncer(OR, 0.78), 20)
        for x, y in ((-0.008, 0.008), (0.008, 0.008), (-0.008, -0.008), (0.008, -0.008)):
            b(m, q(x, y, 0.017), (0.0042,) * 3, ENCRE, 7, 4)
    elif k in (3, 5):               # un disque arc-en-ciel
        for r, z, teinte in ((0.044, 0.010, 0xDCE4EE), (0.038, 0.012, 0xF2A0C4), (0.032, 0.014, 0xF6DE7A), (0.026, 0.016, 0x8FDCA8), (0.020, 0.018, 0x8AB8F0), (0.012, 0.020, 0xF6F8FC), (0.006, 0.022, ENCRE)):
            disque(r, 0.004, z, teinte, 22)
    else:                           # au milieu, un éclat de miroir
        for r, z, teinte in ((0.052, 0.010, OR), (0.044, 0.014, 0xBFE6F6), (0.026, 0.016, 0xFFFFFF)):
            b(m, q(0, 0.008, z * 0.5), (r * 0.80, r * 1.15, z), teinte, 6 if teinte == OR else 7, 6, rot)


def nid():
    """Le nid : des brindilles, un dessous de plat, et la collection."""
    m = Modele()
    alea = random.Random(49)
    for k in range(120):
        a = alea.uniform(0, math.tau)
        r = 0.36 + alea.uniform(-0.07, 0.07)
        z = 0.02 + 0.15 * alea.random() * (1.0 - abs(r - 0.36) * 6.0)
        p = Vector((math.cos(a) * r, math.sin(a) * r, z))
        d = Vector((-math.sin(a), math.cos(a), alea.uniform(-0.25, 0.35))).normalized() + Vector((math.cos(a), math.sin(a), 0)) * alea.uniform(-0.35, 0.35)
        l = alea.uniform(0.09, 0.17)
        m.tube(p - d * l, p + d * l, 0.0085, 0.0055, (0x8A6236, 0x6E4A28, 0xA67C46, 0xC0985A)[k % 4], O, 5)
    tour(m, [(0, 0, 0.0, 0.40, 0.40, 0x5A3E22), (0, 0, 0.05, 0.36, 0.36, 0x6E4E2C), (0, 0, 0.040, 0.20, 0.20, 0x7E5C34)], segs=24, bouts=(True, True))
    rot = lambda ax, ay, az: Matrix.Rotation(az, 4, "Z") @ Matrix.Rotation(ay, 4, "Y") @ Matrix.Rotation(ax, 4, "X")
    for k in range(9):
        a = k * 2.399
        r = 0.10 + 0.022 * k
        M = Matrix.Translation(Vector((math.cos(a) * r, math.sin(a) * r, 0.085 + 0.012 * (k % 3)))) @ rot(alea.uniform(-0.5, 0.5), alea.uniform(-0.5, 0.5), a)
        brillant(m, M, k % 9)
    # Une couronne de galette, un cadenas, une boule à facettes.
    c = Vector((-0.02, -0.06, 0.110))
    m.tube(c, c + Vector((0, 0, 0.045)), 0.086, 0.092, OR, O, 18)
    for k in range(7):
        a = math.tau * k / 7
        q = c + Vector((0.088 * math.cos(a), 0.088 * math.sin(a), 0.040))
        m.tube(q, q + Vector((0.010 * math.cos(a), 0.010 * math.sin(a), 0.052)), 0.026, 0.002, OR, O, 6, 0.5)
        b(m, q + Vector((0.012 * math.cos(a), 0.012 * math.sin(a), 0.056)), 0.0085, 0xD0402E if k % 2 else 0x3E7FC0, 7, 5)
    q = Vector((0.170, 0.110, 0.130))
    b(m, q, 0.068, ACIER, 14, 10)
    for k in range(40):
        z = 1 - 2 * (k + 0.5) / 40
        a = k * 2.399963
        d = Vector((math.cos(a) * math.sqrt(1 - z * z), math.sin(a) * math.sqrt(1 - z * z), z))
        b(m, q + d * 0.064, 0.0125, (0xFFFFFF, 0xA8D8F0, 0xF2C0DC, 0xF8E6A0)[k % 4], 5, 3)
    pave(m, (-0.180, 0.090, 0.120), (0.040, 0.018, 0.034), 0xC79A3A, rot(0.3, 0.2, 0.7))
    arc(m, [(-0.210, 0.068, 0.150), (-0.204, 0.080, 0.205), (-0.166, 0.112, 0.205), (-0.156, 0.108, 0.150)], 0.0095, ACIER, 7, 8)
    # Un écriteau : « musée privé ».
    m.tube((0.330, -0.250, 0.0), (0.336, -0.255, 0.300), 0.013, 0.010, 0x6E4A28, O, 7)
    pave(m, (0.336, -0.244, 0.330), (0.140, 0.010, 0.062), 0xD8B47A, rot(0.0, 0.06, 0.0))
    return m


def grelot_seul():
    """Le grelot volé : de près, c'est du plastique, avec sa couture."""
    m = Modele()
    grelot(m, (0, 0, 0.050), 0.050)
    m.tube((0, -0.0515, 0.050), (0, -0.0535, 0.050), 0.018, 0.016, 0xF2ECFA, O, 14)
    return m


# --- L'export ---------------------------------------------------------------------------------------------------------

ANIMES = {"adam_tricouillard": tricouillard, "adam_flute": flute, "adam_cornemuse": cornemuse, "adam_belle": belle, "adam_galant": galant}
SEULS = {"adam_figures": figures, "nid_narcisse": nid, "grelot": grelot_seul}


def _objet(nom, m, repere):
    maillage = bpy.data.meshes.new(nom)
    bmesh.ops.triangulate(m.bm, faces=m.bm.faces)
    m.bm.transform(repere.inverted())
    m.bm.to_mesh(maillage)
    m.bm.free()
    maillage.validate()
    maillage.color_attributes.active_color = maillage.color_attributes["Col"]
    objet = bpy.data.objects.new(nom, maillage)
    bpy.context.scene.collection.objects.link(objet)
    return objet, len(maillage.polygons)


def exporter(nom, dossier):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    total = 0
    if nom in SEULS:
        _, total = _objet(nom, SEULS[nom](), Matrix.Identity(4))
    elif nom == "narcisse":
        articulations = dict(pnj.ARTICULATIONS)
        morceaux = narcisse()
        total = pnj.assembler(morceaux, articulations)
    else:
        faits = {}
        for cle, parent, point, m in ANIMES[nom]():
            repere = Matrix.Translation(Vector(point))
            objet, n = _objet(cle, m, repere)
            faits[cle] = (objet, repere)
            total += n
            if parent:
                objet.parent = faits[parent][0]
                objet.matrix_local = faits[parent][1].inverted() @ repere
    bpy.context.view_layer.update()
    bpy.ops.export_scene.gltf(filepath=f"{dossier}/{nom}.glb", export_format="GLB", export_yup=True, export_animations=False, export_vertex_color="ACTIVE",
                              export_active_vertex_color_when_no_material=True, export_materials="NONE", export_normals=True, export_texcoords=False)
    return total


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    dossier = args[0] if args else "modeles"
    for nom in args[1:] or list(ANIMES) + list(SEULS) + ["narcisse"]:
        print(nom, exporter(nom, dossier), "triangles")
