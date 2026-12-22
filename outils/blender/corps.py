"""La matière première des modèles : boules, tubes, volumes continus, mains, tête sculptée, grandes mèches.

Modele sert à tous les modèles du jeu (voitures, mobilier, armes…). Corps y ajoute ce qu'il faut pour un personnage
anime : des volumes sans couture aux articulations (chaque sommet peut suivre deux os), une tête dont le visage est
laissé lisse, et des cheveux en grandes mèches.

Le visage, les plis et les motifs des vêtements ne sont pas modelés : le shader toon_perso.gdshader les dessine. Pour
cela, chaque sommet lui dit ce qu'il est, dans ses UV : x = zone + place en travers, y = place en long.
"""
import math

import bpy
import bmesh
from mathutils import Matrix, Vector

# Les zones, à garder identiques à celles de shaders/perso.gdshaderinc.
UNI, PEAU, VISAGE, CHEVEUX, HAUT, MANCHES, BAS, JUPE, CHAUSSURES, ACCENT = range(10)

X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))


def lin(hexa):
    """Couleur 0xRRGGBB pour la couche de couleurs de sommet (Blender la convertit lui-même en linéaire à l'export)."""
    return (((hexa >> 16) & 255) / 255.0, ((hexa >> 8) & 255) / 255.0, (hexa & 255) / 255.0, 1.0)


def foncer(hexa, k):
    r, v, b, _ = lin(hexa)
    return (int(max(0.0, min(1.0, r * k)) * 255) << 16) | (int(max(0.0, min(1.0, v * k)) * 255) << 8) | int(max(0.0, min(1.0, b * k)) * 255)


def lisse(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def entre(a, b, t):
    return a + (b - a) * t


def courbe(points, t):
    """Point à t (0 à 1) sur une courbe douce qui passe par tous les points (Catmull-Rom)."""
    n = len(points) - 1
    x = max(0.0, min(0.99999, t)) * n
    i = int(x)
    f = x - i
    p = [Vector(points[max(0, min(n, k))]) for k in (i - 1, i, i + 1, i + 2)]
    return 0.5 * ((2 * p[1]) + (p[2] - p[0]) * f + (2 * p[0] - 5 * p[1] + 4 * p[2] - p[3]) * f * f + (3 * p[1] - p[0] - 3 * p[2] + p[3]) * f ** 3)


class Modele:
    """Boules et tubes en couleurs de sommet, chacun attaché à un os."""

    def __init__(self):
        self.bm = bmesh.new()
        self.couleur = self.bm.loops.layers.color.new("Col")
        self.os = self.bm.verts.layers.int.new("os")
        self.noms_os = []

    def _indice(self, nom):
        if nom not in self.noms_os:
            self.noms_os.append(nom)
        return self.noms_os.index(nom)

    def _finir(self, sommets, couleur, nom_os, matrice, _zone=None, _demi=1.0):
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

    def boule(self, centre, rayons, couleur, nom_os, segs=12, anneaux=8, garder=None, rot=None, zone=None):
        r = bmesh.ops.create_uvsphere(self.bm, u_segments=segs, v_segments=anneaux, radius=1.0)
        m = Matrix.Translation(Vector(centre)) @ (rot or Matrix.Identity(4)) @ Matrix.Diagonal((rayons[0], rayons[1], rayons[2], 1.0))
        sommets = self._finir(r["verts"], couleur, nom_os, m, zone)
        if garder:
            bmesh.ops.delete(self.bm, geom=[v for v in sommets if not garder(v.co)], context="VERTS")

    def tube(self, a, b, r1, r2, couleur, nom_os, segs=10, aplati=1.0, zone=None):
        a, b = Vector(a), Vector(b)
        axe = b - a
        r = bmesh.ops.create_cone(self.bm, cap_ends=True, cap_tris=True, segments=segs, radius1=r1, radius2=max(r2, 0.0005), depth=axe.length)
        rot = Vector((0, 0, 1)).rotation_difference(axe.normalized()).to_matrix().to_4x4()
        m = Matrix.Translation((a + b) / 2) @ rot @ Matrix.Diagonal((1.0, aplati, 1.0, 1.0))
        self._finir(r["verts"], couleur, nom_os, m, zone, axe.length * 0.5)

    def membre(self, a, b, r1, r2, couleur, nom_os):
        """Segment de bras ou de jambe, avec une boule à l'articulation du haut."""
        self.tube(a, b, r1, r2, couleur, nom_os)
        self.boule(a, (r1, r1, r1), couleur, nom_os, 10, 6)


class Anneau:
    """Une tranche d'un volume : centre, demi-largeur, demi-profondeur, os qu'elle suit."""

    def __init__(self, c, rx, ry, poids, n=2.0, v=None, couleur=None, ax=None, ay=None, zone=None):
        self.c, self.rx, self.ry, self.poids, self.n, self.v = Vector(c), rx, ry, poids, n, v
        self.couleur, self.zone = couleur, zone
        self.ax, self.ay = ax, ay


def puissance(s, n):
    return math.copysign(abs(s) ** (2.0 / n), s)


class Corps(Modele):
    """Un personnage. La tête est modelée à taille normale puis agrandie (voir grossir_la_tete)."""

    def __init__(self):
        super().__init__()
        self.uv = self.bm.loops.layers.uv.new("UVMap")
        self.normales = self.bm.loops.layers.float_vector.new("normales")
        self.poids = self.bm.verts.layers.deform.new()
        self.zones = {}        # couleur -> zone, pour les accessoires faits de boules et de tubes

    def _peser(self, sommet, poids):
        """poids : un nom d'os, ou {os: part}."""
        if isinstance(poids, str):
            poids = {poids: 1.0}
        total = sum(poids.values())
        for nom, part in poids.items():
            if part > 0.001:
                sommet[self.poids][self._indice(nom)] = part / total
        sommet[self.os] = self._indice(max(poids, key=poids.get))

    def _finir(self, sommets, couleur, nom_os, matrice, zone=None, demi=1.0):
        c = lin(couleur)
        zone = self.zones.get(couleur, UNI) if zone is None else zone
        avant = {v: v.co.copy() for v in sommets}
        faces = set()
        for v in sommets:
            v.co = matrice @ v.co
            self._peser(v, nom_os)
            for f in v.link_faces:
                faces.add(f)
        for f in faces:
            f.smooth = True
            milieu = sum((avant[v] for v in f.verts), Vector()) / len(f.verts)
            axe = math.atan2(milieu.x, milieu.y)
            for l in f.loops:
                l[self.couleur] = c
                p = avant[l.vert]
                a = axe if abs(p.x) + abs(p.y) < 1e-5 else math.atan2(p.x, p.y)
                a += math.tau * round((axe - a) / math.tau)
                self._placer(l, zone, 0.5 + a / math.tau, 0.5 + 0.5 * p.z / demi)
        return sommets

    def _placer(self, coin, zone, u, v):
        # Le format glTF retourne la seconde coordonnée : on l'écrit à l'envers.
        coin[self.uv].uv = (zone + 0.02 + 0.96 * max(0.0, min(1.0, u)), 1.0 - v)

    def volume(self, anneaux, couleur, zone=UNI, segs=12, bouts=(False, False), relief=None, poids=None, angles=None, bombe=0.0):
        """Peau tendue sur des anneaux. `relief(angle, rang, t)` : gonfle ou creuse ; `poids(point, rang)` : os au cas par cas ;
        `bombe` : de combien les bouts fermés ressortent. L'angle 0 regarde devant (+Y), la couture est dans le dos."""
        n = len(anneaux)
        angles = angles or [-math.pi + math.tau * k / segs for k in range(segs)]
        segs = len(angles)
        rangs = []
        for i, a in enumerate(anneaux):
            t = i / max(1, n - 1)
            if a.v is None:
                a.v = t
            if a.ax is None:
                # Un anneau sans repère est perpendiculaire au chemin.
                axe = (anneaux[min(n - 1, i + 1)].c - anneaux[max(0, i - 1)].c)
                axe = axe.normalized() if axe.length > 1e-6 else Z.copy()
                cote = Y.cross(axe)
                ax = (cote if cote.length > 0.2 else X.copy()).normalized()
                if ax.x < 0:
                    ax = -ax
                a.ax, a.ay = ax, axe.cross(ax).normalized() if axe.z >= 0 else -axe.cross(ax).normalized()
            rang = []
            for ang in angles:
                k = relief(ang, i, t) if relief else 1.0
                p = a.c + a.ax * (a.rx * k * puissance(math.sin(ang), a.n)) + a.ay * (a.ry * k * puissance(math.cos(ang), a.n))
                s = self.bm.verts.new(p)
                self._peser(s, poids(p, i) if poids else a.poids)
                rang.append(s)
            rangs.append(rang)
        dehors = 0.0
        faces = []
        for i in range(n - 1):
            for k in range(segs):
                k2 = (k + 1) % segs
                f = self.bm.faces.new((rangs[i][k], rangs[i][k2], rangs[i + 1][k2], rangs[i + 1][k]))
                f.smooth = True
                f.normal_update()
                milieu = (anneaux[i].c + anneaux[i + 1].c) * 0.5
                dehors += f.normal.dot(f.calc_center_median() - milieu)
                u0, u1 = k / segs, (k + 1) / segs
                for l, (u, a) in zip(f.loops, ((u0, anneaux[i]), (u1, anneaux[i]), (u1, anneaux[i + 1]), (u0, anneaux[i + 1]))):
                    l[self.couleur] = lin(a.couleur if a.couleur is not None else couleur)
                    self._placer(l, zone if a.zone is None else a.zone, 0.5 + (angles[k] if u == u0 else (angles[k2] if k2 else math.pi)) / math.tau, a.v)
                faces.append(f)
        for bout, i in ((bouts[0], 0), (bouts[1], n - 1)):
            if not bout:
                continue
            a = anneaux[i]
            voisin = anneaux[1 if i == 0 else n - 2]
            vers = (a.c - voisin.c)
            centre = self.bm.verts.new(a.c + (vers.normalized() * bombe if vers.length > 1e-6 else Vector()))
            self._peser(centre, poids(a.c, i) if poids else a.poids)
            for k in range(segs):
                k2 = (k + 1) % segs
                f = self.bm.faces.new((rangs[i][k2], rangs[i][k], centre) if i == 0 else (rangs[i][k], rangs[i][k2], centre))
                f.smooth = True
                for l in f.loops:
                    l[self.couleur] = lin(a.couleur if a.couleur is not None else couleur)
                    self._placer(l, zone if a.zone is None else a.zone, (k + 0.5) / segs, a.v)
                faces.append(f)
        if dehors < 0.0:
            for f in faces:
                f.normal_flip()
        return rangs, faces

    # --- Habits ---------------------------------------------------------------

    def torse(self, p):
        """Du bas du vêtement jusqu'au col. `carrure` : 0 silhouette fine, 1 large d'épaules ; `ventre` : embonpoint."""
        k, gros = p.get("carrure", 0.5), p.get("ventre", 0.0)
        buste = p.get("buste", 0.0)
        long = p.get("longueur_haut", 0.0)      # de combien le vêtement descend sous la taille
        rentre = 1.0 if p.get("jupe") and long <= 0.02 else 0.0
        haut = p["haut"]
        bas_z = 0.945 - long
        tranches = []
        if long > 0.02:
            large = 0.008 if p.get("short") else 0.0
            tranches += [(bas_z, 0.163 + 0.012 * k + long * 0.16 + large, 0.119 + 0.030 * gros + long * 0.12 + large, {"bassin": 1.0}),
                         (0.945 - long * 0.45, 0.158 + 0.012 * k + long * 0.06 + large, 0.115 + 0.030 * gros + long * 0.05 + large, {"bassin": 1.0})]
        tranches += [
            (0.945, 0.152 + 0.012 * k - rentre * 0.03 + 0.008 * (long > 0.02), 0.110 + 0.03 * gros - rentre * 0.03 + 0.010 * (long > 0.02), {"bassin": 0.8, "torse": 0.2}),
            (1.000, 0.135 + 0.016 * k - rentre * 0.012, 0.099 + 0.05 * gros - rentre * 0.012, {"bassin": 0.45, "torse": 0.55}),
            (1.075, 0.119 + 0.022 * k + 0.02 * gros, 0.088 + 0.055 * gros, {"torse": 1.0}),
            (1.160, 0.136 + 0.024 * k, 0.098 + 0.030 * gros + 0.012 * buste, {"torse": 1.0}),
            (1.235, 0.150 + 0.026 * k, 0.102 + 0.026 * buste, {"torse": 1.0}),
            (1.300, 0.160 + 0.026 * k, 0.092 + 0.006 * buste, {"torse": 1.0}),
            (1.336, 0.138 + 0.022 * k, 0.078, {"torse": 1.0}),
            (1.360, 0.096 + 0.010 * k, 0.066, {"torse": 1.0}),
            (1.378, 0.062, 0.055, {"torse": 1.0}),
        ]
        z0, z1 = tranches[0][0], tranches[-1][0]
        self.volume([Anneau((0, 0.010 * gros if 0.98 < z < 1.2 else 0, z), rx, ry, w, 2.25, (z - z0) / (z1 - z0), ax=X, ay=Y)
                     for z, rx, ry, w in tranches], haut, HAUT, 16)

    def manches(self, p):
        courtes = p.get("manches_courtes", False)
        k = p.get("carrure", 0.5)
        ample = 1.0 + 0.16 * p.get("ample", 0.0)
        for cote, sx in (("G", 1.0), ("D", -1.0)):
            b, a = "bras_" + cote, "avant_bras_" + cote
            tranches = [
                ((0.080 + 0.02 * k, 0, 1.312), 0.034, {"torse": 0.92, b: 0.08}),
                ((0.142 + 0.018 * k, 0, 1.289), 0.054, {"torse": 0.55, b: 0.45}),
                ((0.192 + 0.008 * k, 0, 1.266), 0.0585, {"torse": 0.14, b: 0.86}),
                ((0.219, 0, 1.218), 0.053, {b: 1.0}),
                ((0.228, 0, 1.155), 0.049, {b: 1.0}),
                ((0.234, 0, 1.080), 0.046, {b: 0.85, a: 0.15}),
                ((0.235, 0.001, 1.030), 0.046, {b: 0.5, a: 0.5}),
                ((0.237, 0.004, 0.985), 0.045, {b: 0.15, a: 0.85}),
                ((0.241, 0.011, 0.900), 0.041, {a: 1.0}),
                ((0.244, 0.018, 0.825), 0.040, {a: 1.0}),
                ((0.245, 0.020, 0.796), 0.043, {a: 1.0}),
            ]
            if courtes:
                manche = tranches[:5] + [((0.232, 0, 1.115), 0.054, {b: 1.0})]
                peau = [((x, y, z), r * 0.80, w) for (x, y, z), r, w in tranches[3:-1]] + [((0.245, 0.021, 0.790), 0.027, {a: 1.0})]
                self.volume([Anneau((sx * c[0], c[1], c[2]), r, r * 0.95, w) for c, r, w in peau], p["peau"], PEAU, 9)
            else:
                manche = tranches
            n = len(manche)
            self.volume([Anneau((sx * c[0], c[1], c[2]), r * (ample if i > 2 else 1.0), r * 0.98 * (ample if i > 2 else 1.0), w, 2.0, i / (n - 1.0))
                         for i, (c, r, w) in enumerate(manche)], p["haut"], MANCHES, 11, (True, True))

    def main(self, cote, p, poing=False):
        """Une main lisible : paume, quatre doigts, pouce. Fermée si elle tient quelque chose."""
        sx = 1.0 if cote == "G" else -1.0
        a = "avant_bras_" + cote
        teinte = p.get("gants", p["peau"])
        zone = UNI if "gants" in p else PEAU

        def pt(x, y, z):
            return Vector((sx * x, y, z))

        self.volume([Anneau(pt(0.245, 0.021, 0.806), 0.022, 0.025, a), Anneau(pt(0.246, 0.024, 0.784), 0.018, 0.026, a),
                     Anneau(pt(0.247, 0.028, 0.755), 0.019, 0.036, a, 2.6), Anneau(pt(0.246, 0.029, 0.722), 0.016, 0.037, a, 2.8)],
                    teinte, zone, 9, (False, True), bombe=0.008)
        for k in range(4):
            y = 0.058 - 0.0195 * k
            long = (0.052, 0.060, 0.056, 0.043)[k]
            r = 0.0098 - 0.0006 * (k == 3)
            if poing:
                chemin = [pt(0.247, y, 0.724), pt(0.244, y, 0.703), pt(0.226, y, 0.700), pt(0.219, y, 0.716)]
            else:
                chemin = [pt(0.247, y, 0.726), pt(0.246, y + 0.002, 0.724 - long * 0.55), pt(0.240, y + 0.002, 0.724 - long)]
            n = len(chemin)
            self.volume([Anneau(c, r * (1.0 - 0.18 * i / (n - 1)), r * (1.0 - 0.18 * i / (n - 1)), a) for i, c in enumerate(chemin)],
                        teinte, zone, 6, (False, True), bombe=0.006)
        chemin = [pt(0.243, 0.050, 0.778), pt(0.238, 0.073, 0.752), pt(0.232, 0.078 if not poing else 0.070, 0.722)]
        self.volume([Anneau(c, (0.012, 0.0115, 0.0095)[i], (0.012, 0.0115, 0.0095)[i], a) for i, c in enumerate(chemin)],
                    teinte, zone, 6, (False, True), bombe=0.007)

    def jambes(self, p):
        """Pantalon, short ou jambes nues, avec chaussettes ; les cuisses et les genoux plient sans couture."""
        jupe, short = p.get("jupe", False), p.get("short", False)
        large = 1.0 + 0.18 * p.get("jambes_larges", 0.0)
        for cote, sx in (("G", 1.0), ("D", -1.0)):
            c, t = "cuisse_" + cote, "tibia_" + cote
            tissu = [((0.076, 0, 0.945), 0.074, 0.094, {"bassin": 0.85, c: 0.15}), ((0.083, 0, 0.880), 0.080, 0.094, {"bassin": 0.5, c: 0.5}),
                     ((0.088, 0, 0.800), 0.079, 0.086, {"bassin": 0.12, c: 0.88}), ((0.090, 0, 0.690), 0.070, 0.074, {c: 1.0}),
                     ((0.090, 0.002, 0.560), 0.062, 0.064, {c: 0.92, t: 0.08}), ((0.090, 0.004, 0.505), 0.059, 0.061, {c: 0.72, t: 0.28}),
                     ((0.090, 0.004, 0.465), 0.058, 0.060, {c: 0.42, t: 0.58}), ((0.090, 0.001, 0.415), 0.057, 0.060, {c: 0.10, t: 0.90}),
                     ((0.090, -0.004, 0.300), 0.053, 0.058, {t: 1.0}), ((0.090, -0.002, 0.170), 0.050, 0.055, {t: 1.0}),
                     ((0.090, 0.002, 0.078), 0.056, 0.064, {t: 1.0})]
            peau = [((0.082, 0, 0.930), 0.062, 0.068, {"bassin": 0.6, c: 0.4}), ((0.087, 0, 0.800), 0.065, 0.070, {c: 1.0}),
                    ((0.090, 0, 0.680), 0.059, 0.062, {c: 1.0}), ((0.090, 0.002, 0.545), 0.047, 0.049, {c: 0.92, t: 0.08}),
                    ((0.090, 0.004, 0.475), 0.045, 0.048, {c: 0.5, t: 0.5}), ((0.090, 0.001, 0.405), 0.043, 0.047, {c: 0.08, t: 0.92}),
                    ((0.090, -0.008, 0.310), 0.046, 0.052, {t: 1.0}), ((0.090, -0.004, 0.180), 0.036, 0.040, {t: 1.0}),
                    ((0.090, 0.0, 0.085), 0.031, 0.036, {t: 1.0})]

            def monter(tranches, couleur, zone, segs, bout=(False, False), k=1.0, v0=None):
                n = len(tranches)
                zs = [q[0][2] for q in tranches]
                # L'ampleur vient en descendant : la taille reste ajustée.
                ks = [entre(1.0, k, lisse((0.950 - z) / 0.22)) for z in zs]
                self.volume([Anneau((sx * q[0][0], q[0][1], q[0][2]), q[1] * a, q[2] * a, q[3], 2.1, 1.0 - (zs[0] - q[0][2]) / (zs[0] - zs[-1]))
                             for q, a in zip(tranches, ks)], couleur, zone, segs, bout)
                return n

            if jupe or short:
                teinte = p.get("collants", p["peau"])
                if jupe:
                    # Le haut des cuisses reste caché dans la jupe, même assis.
                    peau = [((0.086, 0, 0.830), 0.050, 0.054, {"bassin": 0.1, c: 0.9})] + peau[2:]
                monter(peau, teinte, UNI if "collants" in p else PEAU, 10)
                if not p.get("collants"):
                    haut_ch = p.get("hauteur_chaussette", 0.30 if jupe else 0.17)
                    ch = p.get("chaussette", 0xF2F2F2)
                    tr = [q for q in peau if q[0][2] < haut_ch - 0.02]
                    au_dessus = [q for q in peau if q[0][2] >= haut_ch - 0.02][-1]
                    f = (haut_ch - tr[0][0][2]) / (au_dessus[0][2] - tr[0][0][2])
                    r = entre(tr[0][1], au_dessus[1], f)
                    bord = ((0.090, entre(tr[0][0][1], au_dessus[0][1], f), haut_ch), r + 0.004, r + 0.007, tr[0][3])
                    monter([bord] + [(q[0], q[1] + 0.0045, q[2] + 0.0045, q[3]) for q in tr], ch, UNI, 10, (True, False))
            if short:
                monter([(q[0], q[1] * 1.06, q[2] * 1.06, q[3]) for q in tissu[:4]] + [((0.092, 0, 0.625), 0.080, 0.084, {c: 1.0})],
                       p["bas"], BAS, 11, (False, True), large)
            elif not jupe:
                bottes = p.get("bottes", 0.0)
                if bottes:
                    # Le bas du pantalon rentre dans les bottes.
                    tissu = [q for q in tissu if q[0][2] > bottes + 0.03] + [((0.090, -0.004, bottes - 0.02), 0.050, 0.055, {t: 1.0})]
                monter(tissu, p["bas"], BAS, 11, (False, True), large)
        if not jupe:
            self.volume([Anneau((0, 0, 0.815), 0.040, 0.070, "bassin", ax=X, ay=Y), Anneau((0, 0, 0.850), 0.125, 0.092, "bassin", 2.4, ax=X, ay=Y),
                         Anneau((0, 0, 0.905), 0.150, 0.100, "bassin", 2.3, ax=X, ay=Y), Anneau((0, 0, 0.975), 0.136, 0.094, "bassin", 2.2, ax=X, ay=Y),
                         Anneau((0, 0, 1.010), 0.126, 0.088, {"bassin": 0.6, "torse": 0.4}, 2.2, ax=X, ay=Y)], p["bas"], BAS, 14, (True, False))

    def jupe(self, p):
        """Une jupe à plis qui suit les cuisses : chaque pan pèse d'autant plus sur la jambe de son côté qu'il est bas."""
        bas_z = p.get("ourlet", 0.60)
        plis = p.get("plis", 14)
        evase = p.get("evase", 1.0)
        n = 6
        k, gros = p.get("carrure", 0.5), p.get("ventre", 0.0)
        anneaux = [Anneau((0, 0, 1.018), 0.132 + 0.018 * k + 0.012 * gros, 0.100 + 0.050 * gros, {"bassin": 0.4, "torse": 0.6}, 2.25, 1.0, ax=X, ay=Y),
                   Anneau((0, 0, 0.965), 0.143 + 0.012 * k, 0.106 + 0.040 * gros, "bassin", 2.2, 0.93, ax=X, ay=Y)]
        for i in range(1, n):
            t = i / (n - 1.0)
            z = entre(0.930, bas_z, t)
            tombe = min(1.0, (0.930 - z) / 0.33)
            anneaux.append(Anneau((0, 0, z), 0.155 + 0.010 * k + 0.085 * tombe ** 0.8 * evase, 0.118 + 0.030 * gros + 0.088 * tombe ** 0.8 * evase, "bassin", 2.1, 0.90 * (1.0 - t), ax=X, ay=Y))

        def relief(a, i, t):
            if plis == 0 or i < 2:
                return 1.0
            dent = abs(((a * plis / math.tau) % 1.0) * 2.0 - 1.0)
            return 1.0 + (0.075 * (dent - 0.5)) * min(1.0, (i - 1) / 3.0)

        def poids(q, i):
            if i < 2:
                return anneaux[i].poids if isinstance(anneaux[i].poids, dict) else {"bassin": 1.0}
            k = 0.90 * lisse((0.95 - q.z) / 0.26)
            g = lisse(0.5 + q.x / 0.22)
            return {"bassin": 1.0 - k, "cuisse_G": k * g, "cuisse_D": k * (1.0 - g)}

        self.volume(anneaux, p["bas"], JUPE, 2 * plis if plis else 20, relief=relief, poids=poids)
        # Le dessous, sombre, pour qu'on ne voie pas au travers.
        dessous = [Anneau(anneaux[-1].c + Vector((0, 0, 0.012)), anneaux[-1].rx * 0.97, anneaux[-1].ry * 0.97, "bassin", 2.1, 0.0, ax=X, ay=Y),
                   Anneau((0, 0, 0.86), 0.10, 0.08, "bassin", 2.1, 0.0, ax=X, ay=Y)]
        _, faces = self.volume(dessous, foncer(p["bas"], 0.45), UNI, 14, poids=lambda q, i: poids(q, 5) if i == 0 else {"bassin": 1.0})
        for f in faces:
            f.normal_flip()

    def chaussures(self, p):
        cuir, semelle = p.get("chaussure", 0x2A2A30), p.get("semelle", 0xEDE7DA)
        talon = p.get("talon", 0.0)
        bottes = p.get("bottes", 0.0)
        for cote, sx in (("G", 1.0), ("D", -1.0)):
            pied, x = "pied_" + cote, sx * 0.090

            def tranche(y, w, h, bas_=0.016, n=2.5):
                c = Vector((x + sx * 0.004 * lisse((y + 0.05) / 0.2), y, bas_ + (h - bas_) * 0.5))
                return Anneau(c, w, (h - bas_) * 0.5, pied, n, (y + 0.07) / 0.24, ax=X, ay=Z)

            self.volume([tranche(-0.062, 0.022, 0.062), tranche(-0.050, 0.037, 0.086), tranche(-0.015, 0.041, 0.098), tranche(0.025, 0.041, 0.092),
                         tranche(0.065, 0.045, 0.071), tranche(0.105, 0.047, 0.058), tranche(0.140, 0.040, 0.049), tranche(0.163, 0.022, 0.038)],
                        cuir, CHAUSSURES, 10, (True, True), bombe=0.004)

            def bande(z):
                return [Anneau((x + sx * 0.003, 0.050, z), 0.047, 0.119, pied, 2.4, 0.0, ax=X, ay=Y)]

            self.volume(bande(0.0) + bande(0.020), semelle, UNI, 16, (True, True),
                        relief=lambda a, i, t: 1.0 - 0.10 * lisse(-math.cos(a)))
            if talon:
                self.tube((x, -0.045, 0.0), (x, -0.045, talon), 0.022, 0.028, cuir, pied, 8)
            if bottes:
                t = "tibia_" + cote
                self.volume([Anneau((x, 0.0, 0.070), 0.045, 0.055, {pied: 0.5, t: 0.5}, v=0.02), Anneau((x, -0.003, 0.150), 0.044, 0.051, t, v=0.05),
                             Anneau((x, -0.006, bottes * 0.8), 0.056, 0.062, t, v=0.10), Anneau((x, -0.004, bottes), 0.063, 0.069, t, v=0.12),
                             Anneau((x, -0.004, bottes + 0.002), 0.055, 0.061, t, v=0.12), Anneau((x, -0.004, bottes - 0.03), 0.050, 0.055, t, v=0.12)], cuir, CHAUSSURES, 12)

    def cou(self, p):
        self.volume([Anneau((0, 0.000, 1.345), 0.050, 0.046, "torse", v=0.0, ax=X, ay=Y), Anneau((0, -0.004, 1.392), 0.043, 0.042, {"torse": 0.75, "tete": 0.25}, v=0.45, ax=X, ay=Y),
                     Anneau((0, -0.008, 1.440), 0.043, 0.043, {"torse": 0.3, "tete": 0.7}, v=1.0, ax=X, ay=Y)], p["peau"], PEAU, 11)

    def col(self, p):
        """Ce qui ferme le vêtement en haut : rond, roulé, chemise, revers de veste, capuche."""
        sorte = p.get("sorte_col", "rond")
        teinte = p.get("col", p["haut"])
        if sorte == "rond":
            self.volume([Anneau((0, 0.002, 1.368), 0.080, 0.064, "torse", ax=X, ay=Y), Anneau((0, 0.001, 1.386), 0.064, 0.058, "torse", ax=X, ay=Y),
                         Anneau((0, 0, 1.392), 0.053, 0.050, "torse", ax=X, ay=Y)], teinte, None if teinte != p["haut"] else UNI, 14)
        elif sorte == "roule":
            self.volume([Anneau((0, 0, 1.362), 0.072, 0.064, "torse", ax=X, ay=Y), Anneau((0, -0.002, 1.385), 0.063, 0.060, "torse", ax=X, ay=Y),
                         Anneau((0, -0.004, 1.415), 0.060, 0.058, {"torse": 0.7, "tete": 0.3}, ax=X, ay=Y),
                         Anneau((0, -0.004, 1.422), 0.050, 0.048, {"torse": 0.7, "tete": 0.3}, ax=X, ay=Y)], teinte, UNI, 14)
        elif sorte == "chemise":
            # Deux pointes rabattues de part et d'autre du cou.
            self.volume([Anneau((0, -0.004, 1.366), 0.070, 0.062, "torse", ax=X, ay=Y), Anneau((0, -0.006, 1.402), 0.056, 0.053, "torse", ax=X, ay=Y),
                         Anneau((0, -0.006, 1.404), 0.047, 0.045, "torse", ax=X, ay=Y)], teinte, UNI, 14)
            for sx in (1, -1):
                self.lame([(sx * 0.052, -0.010, 1.405), (sx * 0.054, 0.045, 1.392), (sx * 0.030, 0.076, 1.358)], (0.020, 0.024, 0.004), 0.007, teinte, "torse",
                          vers=Vector((sx * 0.5, 0.8, 0.5)), zone=UNI)
        elif sorte == "capuche":
            zone_c = UNI if teinte != p["haut"] else ACCENT if p["haut"] == p.get("accent") else MANCHES
            rouleau = []
            for k in range(15):
                a = math.pi * (0.20 + 1.60 * k / 14.0)
                d = Vector((math.sin(a), math.cos(a), 0.0))
                e = 0.036 * (0.62 + 0.38 * math.sin(math.pi * k / 14.0) ** 0.5)
                rouleau.append(Anneau(Vector((0.090 * d.x, 0.074 * d.y - 0.014, 1.374 - 0.014 * d.y)), e, e * 0.95, "torse", 2.0, 0.5, ax=d, ay=Z))
            self.volume(rouleau, teinte, zone_c, 9, (True, True), bombe=0.010)
            self.volume([Anneau((0, -0.080, 1.395), 0.075, 0.030, "torse", ax=X, ay=Y), Anneau((0, -0.105, 1.340), 0.085, 0.044, "torse", ax=X, ay=Y),
                         Anneau((0, -0.110, 1.270), 0.066, 0.036, "torse", ax=X, ay=Y), Anneau((0, -0.100, 1.225), 0.030, 0.018, "torse", ax=X, ay=Y)],
                        teinte, MANCHES, 12, (True, True))
            for sx in (1, -1):
                self.tube((sx * 0.034, 0.068, 1.358), (sx * 0.040, 0.112, 1.225), 0.0045, 0.0045, p.get("cordon", 0xF6F4EE), "torse", 5)
                self.tube((sx * 0.040, 0.112, 1.228), (sx * 0.040, 0.113, 1.206), 0.007, 0.007, p.get("cordon", 0xF6F4EE), "torse", 5)
        elif sorte == "marin":
            # Grand col carré dans le dos, noué devant.
            self.volume([Anneau((0, -0.004, 1.392), 0.060, 0.056, "torse", 2.0, ax=X, ay=Y), Anneau((0, -0.010, 1.386), 0.088, 0.070, "torse", 2.4, ax=X, ay=Y),
                         Anneau((0, -0.026, 1.366), 0.128, 0.080, "torse", 3.0, ax=X, ay=Y), Anneau((0, -0.034, 1.346), 0.140, 0.084, "torse", 3.2, ax=X, ay=Y),
                         Anneau((0, -0.070, 1.290), 0.134, 0.056, "torse", 4.0, ax=X, ay=Y), Anneau((0, -0.094, 1.215), 0.126, 0.024, "torse", 5.0, ax=X, ay=Y)],
                        teinte, UNI, 16, (False, True))
            for sx in (1, -1):
                self.lame([(sx * 0.066, 0.010, 1.392), (sx * 0.092, 0.062, 1.350), (sx * 0.066, 0.106, 1.300), (sx * 0.016, 0.126, 1.232)], (0.030, 0.034, 0.012), 0.014, teinte, "torse",
                          vers=Vector((sx * 0.4, 0.9, 0.5)), zone=UNI, etapes=7)
                self.lame([(sx * 0.008, 0.130, 1.238), (sx * 0.045, 0.140, 1.205), (sx * 0.055, 0.132, 1.150)], (0.012, 0.024, 0.004), 0.010, p.get("accent", 0xC8322E), "torse",
                          vers=Y, zone=ACCENT)
            self.boule((0, 0.132, 1.236), (0.016, 0.012, 0.016), p.get("accent", 0xC8322E), "torse", 8, 6, zone=ACCENT)

    # --- Tête -----------------------------------------------------------------

    CENTRE = Vector((0.0, -0.003, 1.558))
    RAYONS = (0.150, 0.156, 0.165)
    # hauteur, demi-largeur, avant, arrière
    PROFIL = [(1.400, 0.020, 0.112, 0.055), (1.411, 0.045, 0.125, 0.025), (1.430, 0.070, 0.1325, -0.020), (1.456, 0.096, 0.1365, -0.075),
              (1.480, 0.113, 0.1390, -0.108), (1.495, 0.121, 0.1400, -0.120), (1.512, 0.129, 0.1405, -0.132), (1.540, 0.139, 0.1405, -0.146),
              (1.575, 0.148, 0.1440, -0.156), (1.615, 0.149, 0.1480, -0.158), (1.652, 0.139, 0.1420, -0.149), (1.685, 0.118, 0.1220, -0.127),
              (1.708, 0.084, 0.0880, -0.090), (1.720, 0.042, 0.0440, -0.047)]
    ANGLES = [math.radians(a) for a in (-180, -156, -132, -110, -90, -72, -55, -40, -27, -16, -7, 0, 7, 16, 27, 40, 55, 72, 90, 110, 132, 156)]

    def tete(self, p):
        """Un crâne et un petit menton, le visage lisse. Ses normales sont celles d'un œuf : l'ombre y passe d'un trait net."""
        joues = 1.0 + 0.10 * p.get("machoire", 0.0)
        anneaux = []
        for z, w, avant, arriere in self.PROFIL:
            if z < 1.50:
                w *= joues
            anneaux.append(Anneau((0, (avant + arriere) * 0.5, z), w, (avant - arriere) * 0.5, "tete", 2.15, z, ax=X, ay=Y))
        rangs, faces = self.volume(anneaux, p["peau"], VISAGE, angles=self.ANGLES, bouts=(True, True), bombe=0.004)
        nez = p.get("nez", 1.0)
        milieu = self.ANGLES.index(0.0)
        for rang, avance in ((4, 0.0035), (5, 0.0125), (6, 0.0045)):
            rangs[rang][milieu].co.y += avance * nez
        for f in faces:
            # Une face est tout entière du visage ou du crâne : à cheval, le dessin baverait.
            devant = all(v.co.y > 0.012 for v in f.verts)
            for l in f.loops:
                q = l.vert.co
                # Le visage est projeté de face : 1 = 15 cm, le zéro entre les yeux.
                if devant:
                    self._placer(l, VISAGE, 0.5 + q.x / 0.15 / 2.4, 0.5 + (q.z - 1.55) / 0.15 / 2.4)
                else:
                    self._placer(l, PEAU, 0.5, 0.0)
                d = q - self.CENTRE
                nz = d.z / 0.0272 * (0.50 if d.z < 0 else 0.85)
                l[self.normales] = Vector((d.x / 0.0225, d.y / 0.0243, nz)).normalized()
        if p.get("oreilles", True):
            for sx in (1, -1):
                self.volume([Anneau((sx * 0.142, -0.004, 1.500), 0.010, 0.012, "tete", ax=X, ay=Y), Anneau((sx * 0.151, -0.008, 1.520), 0.013, 0.021, "tete", ax=X, ay=Y),
                             Anneau((sx * 0.158, -0.012, 1.548), 0.014, 0.027, "tete", ax=X, ay=Y), Anneau((sx * 0.156, -0.014, 1.572), 0.011, 0.020, "tete", ax=X, ay=Y)],
                            p["peau"], PEAU, 8, (True, True), bombe=0.004)
                # Le creux de l'oreille : v = 2, la peau y est peinte à l'ombre.
                _, creux = self.volume([Anneau((sx * 0.1645, -0.006, 1.522), 0.005, 0.010, "tete", ax=X, ay=Y), Anneau((sx * 0.1705, -0.009, 1.545), 0.004, 0.0155, "tete", ax=X, ay=Y),
                                        Anneau((sx * 0.1655, -0.011, 1.568), 0.004, 0.010, "tete", ax=X, ay=Y)], p["peau"], PEAU, 7, (True, True))
                for f in creux:
                    for l in f.loops:
                        self._placer(l, PEAU, 0.5, 2.0)

    _peau_du_crane = {}

    def crane(self, az, el, r=1.06):
        """Point au-dessus du crâne : azimut (0 devant, 90 à droite de l'image du modèle), élévation, rayon (1 = la peau)."""
        cle = (round(az % 360.0, 2), round(el, 2))
        if cle not in self._peau_du_crane:
            a, e = math.radians(az), math.radians(el)
            vers = Vector((self.RAYONS[0] * math.cos(e) * math.sin(a), self.RAYONS[1] * math.cos(e) * math.cos(a), self.RAYONS[2] * math.sin(e)))
            # La peau n'est pas un œuf parfait : on cherche où le rayon sort vraiment de la tête.
            dedans, dehors = 0.3, 1.6
            for _ in range(24):
                k = (dedans + dehors) * 0.5
                if self._dans_la_tete(self.CENTRE + vers * k):
                    dedans = k
                else:
                    dehors = k
            self._peau_du_crane[cle] = vers * max(dedans, 0.97)
        return self.CENTRE + self._peau_du_crane[cle] * r

    def _dans_la_tete(self, q):
        if not self.PROFIL[0][0] < q.z < self.PROFIL[-1][0] + 0.004:
            return False
        z = min(q.z, self.PROFIL[-1][0] - 1e-5)
        for (z0, w0, a0, d0), (z1, w1, a1, d1) in zip(self.PROFIL, self.PROFIL[1:]):
            if z < z1:
                t = (z - z0) / (z1 - z0)
                w, avant, arriere = entre(w0, w1, t), entre(a0, a1, t), entre(d0, d1, t)
                return (abs(q.x) / w) ** 2.15 + (abs(q.y - (avant + arriere) * 0.5) / ((avant - arriere) * 0.5)) ** 2.15 < 1.0
        return False

    def rasee(self, couleur, front=40.0, tempes=8.0, nuque=-40.0, volume=1.075, zone=CHEVEUX):
        """La base des cheveux : une calotte dont la lisière remonte sur le front et descend sur la nuque."""
        colonnes, etages = 20, 5
        reperes = [(0, front), (35, front * 0.95), (62, entre(front, tempes, 0.62)), (80, tempes), (96, tempes - 6), (118, entre(tempes, nuque, 0.75)), (150, nuque), (180, nuque)]

        def lisiere(az):
            az = abs((az + 180.0) % 360.0 - 180.0)
            for (a0, e0), (a1, e1) in zip(reperes, reperes[1:]):
                if az <= a1:
                    return entre(e0, e1, lisse((az - a0) / (a1 - a0)))
            return reperes[-1][1]

        self.lisiere = lisiere      # les mèches tirées en arrière naissent là

        grille = []
        for k in range(colonnes):
            az = -180.0 + 360.0 * k / colonnes
            bas_ = lisiere(az)
            col = []
            for i in range(etages + 1):
                t = i / etages
                el = entre(bas_, 84.0, t ** 0.9)
                v = self.bm.verts.new(self.crane(az, el, entre(1.025, volume, lisse(min(1.0, t * 3.0)))))
                self._peser(v, "tete")
                col.append(v)
            grille.append(col)
        sommet = self.bm.verts.new(self.crane(0, 90, volume))
        self._peser(sommet, "tete")
        for k in range(colonnes):
            a, b = grille[k], grille[(k + 1) % colonnes]
            morceaux = [((a[i], b[i], b[i + 1], a[i + 1]), i) for i in range(etages)] + [((a[etages], b[etages], sommet), etages)]
            for sommets, i in morceaux:
                f = self.bm.faces.new(sommets)
                f.smooth = True
                f.normal_update()
                if f.normal.dot(f.calc_center_median() - self.CENTRE) < 0:
                    f.normal_flip()
                for l in f.loops:
                    l[self.couleur] = lin(couleur)
                    bas_ = 1.0 if l.vert in (a[0], b[0]) else 0.0
                    self._placer(l, zone, 0.5, 0.25 + 0.5 * bas_)
                    l[self.normales] = (l.vert.co - self.CENTRE).normalized()

    def lame(self, points, largeurs, epaisseur, couleur, poids, vers=None, zone=CHEVEUX, etapes=5, os_bas=None, bout_carre=False):
        """Une mèche, un ruban, une pointe de col : une lame à arête le long d'une courbe. `largeurs` : à la racine, au
        milieu, au bout ; `vers` : où regarde son arête (depuis le centre du crâne si rien n'est dit)."""
        rangs = []
        n = etapes
        pointu = largeurs[2] <= 0.0015
        for i in range(n + 1):
            t = i / n
            p = courbe(points, t)
            tangente = (courbe(points, min(1.0, t + 0.04)) - courbe(points, max(0.0, t - 0.04))).normalized()
            dehors = Vector(vers).normalized() if vers is not None else (p - Vector((0, -0.01, min(p.z, 1.56)))).normalized()
            cote = tangente.cross(dehors)
            cote = cote.normalized() if cote.length > 1e-4 else X.copy()
            haut = cote.cross(tangente).normalized()
            if haut.dot(dehors) < 0:
                haut = -haut
            l0, l1, l2 = largeurs
            w = entre(l0, l1, lisse(t / 0.45)) if t < 0.45 else entre(l1, l2, ((t - 0.45) / 0.55) ** 1.5)
            e = epaisseur * (0.75 + 0.25 * math.sin(math.pi * min(1.0, t + 0.25))) * (1.0 if not pointu else (1.0 - t ** 3))
            if i == n and pointu:
                v = self.bm.verts.new(p)
                rangs.append(([v], t, haut, cote))
            else:
                rangs.append(([self.bm.verts.new(q) for q in (p - cote * w, p + haut * e, p + cote * w, p - haut * e * 0.45)], t, haut, cote))
            for v in rangs[-1][0]:
                if os_bas and v.co.z < 1.40:
                    k = lisse((1.40 - v.co.z) / 0.16) * 0.8
                    self._peser(v, {poids: 1.0 - k, os_bas: k} if isinstance(poids, str) else poids)
                else:
                    self._peser(v, poids)
        faces = []
        c = lin(couleur)

        def poser(sommets, places):
            f = self.bm.faces.new(sommets)
            f.smooth = True
            for l, (u, v, nor) in zip(f.loops, places):
                l[self.couleur] = c
                self._placer(l, zone, u, v)
                l[self.normales] = nor
            faces.append(f)

        for (a, ta, ha, ca), (b, tb, hb, cb) in zip(rangs, rangs[1:]):
            na = [(ha * 0.55 - ca * 0.85).normalized(), ha, (ha * 0.55 + ca * 0.85).normalized(), -ha]
            nb = [(hb * 0.55 - cb * 0.85).normalized(), hb, (hb * 0.55 + cb * 0.85).normalized(), -hb]
            us = (0.0, 0.5, 1.0, 0.5)
            for k in range(4):
                k2 = (k + 1) % 4
                if len(b) == 1:
                    poser((a[k], a[k2], b[0]), ((us[k], ta, na[k]), (us[k2], ta, na[k2]), (0.5, tb, hb)))
                else:
                    poser((a[k], a[k2], b[k2], b[k]), ((us[k], ta, na[k]), (us[k2], ta, na[k2]), (us[k2], tb, nb[k2]), (us[k], tb, nb[k])))
        if len(rangs[-1][0]) == 4:
            a, t, h, co = rangs[-1]
            poser(tuple(a), tuple((0.5, t, h) for _ in range(4)))
        # Les faces regardent dehors : on le vérifie sur la première arête.
        sens = 0.0
        for f in faces:
            f.normal_update()
            sens += f.normal.dot(sum((l[self.normales] for l in f.loops), Vector()))
        if sens < 0:
            for f in faces:
                f.normal_flip()

    def brin(self, az0, el0, az1, el1, large, couleur, epais=0.016, r=(1.05, 1.17, 1.12), courbure=0.0, bout=0.0, etapes=5, ventre=1.0, zone=CHEVEUX, racine=0.72):
        """Une mèche plaquée sur le crâne, d'un point à l'autre. `r` : son écart au crâne à la racine, au milieu, à la pointe."""
        pts = []
        for i in range(6):
            t = i / 5.0
            rr = (1 - t) ** 2 * r[0] + 2 * t * (1 - t) * r[1] + t * t * r[2]
            pts.append(self.crane(entre(az0, az1, t) + courbure * math.sin(math.pi * t), entre(el0, el1, t), rr))
        self.lame(pts, (large * racine, large * ventre, bout), epais, couleur, "tete", zone=zone, etapes=etapes)

    def grossir_la_tete(self, grosseur, hausse=0.024, pivot=(0, 0, 1.43)):
        """Style anime : ce qui suit la tête est agrandi autour de la base du cou, en proportion de son poids, et un
        peu haussé pour dégager le cou."""
        i = self._indice("tete")
        c = Vector(pivot)
        for v in self.bm.verts:
            k = v[self.poids].get(i, 0.0)
            if k > 0.0:
                v.co = c + (v.co - c) * (1.0 + (grosseur - 1.0) * k) + Vector((0, 0, hausse * k))

    def vers_maillage(self, nom):
        """Le maillage Blender, avec ses couleurs, ses UV et ses normales choisies."""
        maillage = bpy.data.meshes.new(nom)
        self.bm.normal_update()
        self.bm.to_mesh(maillage)
        voulues = maillage.attributes["normales"].data
        lues = [0.0] * (len(maillage.loops) * 3)
        voulues.foreach_get("vector", lues)
        auto = [0.0] * (len(maillage.loops) * 3)
        maillage.corner_normals.foreach_get("vector", auto)
        finales = []
        for i in range(len(maillage.loops)):
            n = lues[3 * i:3 * i + 3]
            finales.append(n if abs(n[0]) + abs(n[1]) + abs(n[2]) > 0.01 else auto[3 * i:3 * i + 3])
        maillage.normals_split_custom_set(finales)
        maillage.attributes.remove(maillage.attributes["normales"])
        maillage.attributes.remove(maillage.attributes["os"])
        return maillage
