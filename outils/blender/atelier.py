"""L'atelier des salles : de quoi bâtir une pièce, la meubler, et y cuire la lumière (voir salles.py).

Tout est en mètres et dans le repère du jeu : x et z au sol, y vers le haut. Une salle est une suite de lots de
triangles : couleur peinte, style (la matière que dessine shaders/salle.gdshader) et lumière. Les grandes surfaces
reçoivent leur lumière dans une petite image, les petits objets à chacun de leurs sommets. Il y a deux lumières,
qui s'ajoutent dans le jeu : celle du jour (les fenêtres) et celle des lampes, des bougies et du feu.
"""
import json
import math
import os

import numpy as np

import bpy  # avant mathutils
from mathutils import Matrix, Vector
from mathutils.geometry import tessellate_polygon

# Les matières de shaders/salle.gdshader, dans l'ordre.
(UNI, BOIS, PARQUET, CHEVRON, TOMETTES, DAMIER, CABOCHON, CIMENT, DALLES, PIERRE, BRIQUE, FAIENCE, PAPIER, RAYURES,
 VELOURS, TISSU, OR, METAL, MARBRE, FEUILLE, VITRE, VITRAIL, TENTURE, LUMIERE, POTERIE, PAIN, TRAME6, LIVRES, GLACE) = range(29)

JOUR, LAMPES = "jour", "lampes"
PLAFOND_LUMIERE = 2.6     # la lumière la plus forte que l'on range


def rvb(c):
    """Une couleur : 0xRRVVBB, ou trois nombres de 0 à 1."""
    if isinstance(c, (int, np.integer)):
        return np.array([(c >> 16) & 255, (c >> 8) & 255, c & 255], float) / 255.0
    return np.array(c[:3], float)


def fonce(c, k=0.2):
    return rvb(c) * (1.0 - k)


def clair(c, k=0.2):
    c = rvb(c)
    return c + (1.0 - c) * k


def mele(a, b, k):
    return rvb(a) * (1.0 - k) + rvb(b) * k


def alea(k):
    """Toujours le même nombre de 0 à 1 pour un même k."""
    return (math.sin(k * 12.9898 + 4.1414) * 43758.5453) % 1.0


def _unit(v):
    v = np.asarray(v, float)
    n = np.linalg.norm(v, axis=-1, keepdims=True)
    return v / np.where(n < 1e-9, 1.0, n)


def rot_y(angle):
    c, s = math.cos(angle), math.sin(angle)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]], float)


def rot(axe, angle):
    return np.array(Matrix.Rotation(angle, 3, Vector(axe)), float)


class Atelier:
    """Une salle en construction. `densite` : points d'image par mètre pour la lumière des grandes surfaces."""

    def __init__(self, nom, densite=10.0, seuil=0.55):
        self.nom, self.densite, self.seuil = nom, densite, seuil
        self.lots = []
        self.filtres = []           # les vitraux dessinés : (image, cadre dans l'image, coin et côtés), voir verriere
        self.lumieres = []          # (groupe, genre, réglages)
        self.solides = []           # boîtes [x, y, z, large, haut, profond, angle]
        self.colonnes = []          # cylindres [x, y, z, rayon, hauteur]
        self.rampes = []            # planches en pente [x, y, z du bas, x, y, z du haut, large] : les escaliers que l'on monte
        self.sol = []               # triangles solides quelconques (contour de la salle, escaliers)
        self.fiche = {}             # ce que le jeu doit savoir d'autre
        self.repere = (np.eye(3), np.zeros(3))
        self.reprendre = False      # vrai : garder la dernière cuisson, ne refaire que les réglages
        self.coins = False          # vrai : les boîtes ont leurs huit coins (les objets que l'on porte)
        self.fantome = False        # vrai : ce qu'on pose est chez le voisin ; il renvoie la lumière, mais on ne l'emporte pas
        self.expositions = None     # (jour, lampes) : l'exposition imposée, quand plusieurs morceaux se touchent (galeries.py)

    # --- Se placer ---------------------------------------------------------------------------------------------

    def ici(self, ou=(0, 0, 0), angle=0.0, base=None):
        """Les pièces suivantes sont posées dans ce repère (jusqu'à la sortie du `with`)."""
        atelier = self

        class _Ici:
            def __enter__(self_):
                self_.avant = atelier.repere
                b, o = atelier.repere
                n = rot_y(angle) if base is None else np.asarray(base, float)
                atelier.repere = (b @ n, b @ np.asarray(ou, float) + o)

            def __exit__(self_, *_):
                atelier.repere = self_.avant
        return _Ici()

    # --- Le lot de triangles -----------------------------------------------------------------------------------

    def lot(self, p, n, tri, coul, uv=None, style=UNI, carte=None, vitre=False, ombre=True):
        """`tri` tourne dans le sens direct autour de `n`. `carte` : (large, haut, places) en mètres sur le lot."""
        b, o = self.repere
        p = np.asarray(p, float).reshape(-1, 3) @ b.T + o
        n = _unit(np.asarray(n, float).reshape(-1, 3) @ b.T)
        c = np.asarray(coul if isinstance(coul, np.ndarray) and coul.ndim == 2 else np.tile(rvb(coul), (len(p), 1)), float)
        uv = np.zeros((len(p), 2)) if uv is None else np.asarray(uv, float).reshape(-1, 2)
        self.lots.append(dict(p=p, n=n, c=np.clip(c, 0, 1), uv=uv, t=np.asarray(tri, int).reshape(-1, 3), s=style, carte=carte, vitre=vitre, ombre=ombre, fantome=self.fantome))

    def colle(self, depuis=-1):
        """Ce qui vient d'être posé (depuis ce numéro de lot) est peint sur un mur ou un sol : il prend la lumière de ce qui est
        dessous, et ne lui fait pas d'ombre."""
        for l in self.lots[depuis:]:
            l["colle"] = True

    def _dessous(self, l, coins):
        """La grande surface sur laquelle ce morceau est collé, et où il tombe dans l'image de lumière."""
        n, c = l["n"][0], l["p"].mean(0)
        choix = []
        for i in coins:
            m = self.lots[i]
            if m["n"][0] @ n > 0.999 and abs((c - m["p"][0]) @ n) < 0.04 and np.ptp(m["n"], 0).max() < 1e-6:
                bas, haut = m["p"].min(0) - 0.05, m["p"].max(0) + 0.05
                if (c > bas).all() and (c < haut).all():
                    choix.append((m["carte"][0] * m["carte"][1], i))
        if not choix:
            return None
        i = max(choix)[1]
        m, (x, y, w, h) = self.lots[i], coins[i]
        tw, th, place = m["carte"]
        un = lambda p: np.concatenate([p, np.ones((len(p), 1))], 1)
        vers = np.linalg.lstsq(un(m["p"]), place / [max(tw, 1e-6), max(th, 1e-6)], rcond=None)[0]
        q = np.clip(un(l["p"]) @ vers, 0, 1)
        return np.stack([x + 0.5 + q[:, 0] * (w - 1), y + 0.5 + q[:, 1] * (h - 1)], 1)

    def _auto(self, large, haut, carte):
        if carte is not None:
            return carte
        return large * haut > self.seuil and min(large, haut) > 0.12 or max(large, haut) > 2.4 and min(large, haut) > 0.12

    # --- Surfaces ------------------------------------------------------------------------------------------------

    def rect(self, o, u, v, coul, style=UNI, carte=None, uv0=(0.0, 0.0), uv_taille=None, vitre=False, ombre=True, coupe=None):
        """Rectangle : un coin et deux côtés ; il regarde vers u × v."""
        o, u, v = (np.asarray(k, float) for k in (o, u, v))
        lu, lv = np.linalg.norm(u), np.linalg.norm(v)
        n = _unit(np.cross(u, v))
        gros = self._auto(lu, lv, carte)
        nu = nv = 1
        if not gros:
            nu, nv = max(1, int(lu / (coupe or 0.7))), max(1, int(lv / (coupe or 0.7)))
        s, t = np.meshgrid(np.linspace(0, 1, nu + 1), np.linspace(0, 1, nv + 1))
        s, t = s.ravel(), t.ravel()
        p = o + s[:, None] * u + t[:, None] * v
        tu, tv = uv_taille or (lu, lv)
        uv = np.stack([uv0[0] + s * tu, uv0[1] + t * tv], 1)
        self.lot(p, np.tile(n, (len(p), 1)), _grille(nu, nv), coul, uv, style, (lu, lv, np.stack([s * lu, t * lv], 1)) if gros else None, vitre, ombre)

    def poly(self, contour, o, u, v, coul, style=UNI, trous=(), carte=True, uv0=(0.0, 0.0), ombre=True):
        """Polygone plat (contour et trous en mètres dans le repère o, u, v), qui regarde vers u × v."""
        o, u, v = np.asarray(o, float), _unit(u), _unit(v)
        boucles = [np.asarray(contour, float)] + [np.asarray(k, float) for k in trous]
        plats = np.concatenate(boucles)
        if not trous and _bombe(plats):              # un contour bombé partout : un éventail, sans surprise
            tri = np.array([[0, k, k + 1] for k in range(1, len(plats) - 1)], int)
        else:
            tri = np.array(tessellate_polygon([[Vector((a[0], a[1], 0)) for a in k] for k in boucles]), int)
        a, b, c = plats[tri[:, 0]], plats[tri[:, 1]], plats[tri[:, 2]]
        aire = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0])
        tri[aire < 0] = tri[aire < 0][:, ::-1]
        tri = tri[np.abs(aire) > 1e-9]
        p = o + plats[:, :1] * u + plats[:, 1:] * v
        bas, haut = plats.min(0), plats.max(0)
        taille = haut - bas
        gros = self._auto(taille[0], taille[1], carte)
        self.lot(p, np.tile(np.cross(u, v), (len(p), 1)), tri, coul, plats + np.asarray(uv0), style,
                 (taille[0], taille[1], plats - bas) if gros else None, False, ombre)

    def nappe(self, f, nu, nv, coul, style=UNI, carte=None, taille=None, envers=False, vitre=False, ombre=True, uv=None):
        """Surface courbe f(s, t) → point, s et t de 0 à 1 ; elle regarde vers df/ds × df/dt (ou l'inverse)."""
        s, t = np.meshgrid(np.linspace(0, 1, nu + 1), np.linspace(0, 1, nv + 1))
        p = np.array([[f(a, b) for a, b in zip(ls, lt)] for ls, lt in zip(s, t)], float)
        ds = np.gradient(p, axis=1)
        dt = np.gradient(p, axis=0)
        n = np.cross(ds, dt)
        mauvais = np.linalg.norm(n, axis=2) < 1e-10
        if mauvais.any():               # un pôle : la normale du rang voisin
            for j, i in zip(*np.where(mauvais)):
                jj = j + 1 if j == 0 else j - 1
                n[j, i] = n[jj, i]
        n = _unit(n)
        large = np.linalg.norm(np.diff(p, axis=1), axis=2).sum(1).max() if taille is None else taille[0]
        haut = np.linalg.norm(np.diff(p, axis=0), axis=2).sum(0).max() if taille is None else taille[1]
        tri = _grille(nu, nv)
        if envers:
            n, tri = -n, tri[:, ::-1]
        c = coul
        if callable(coul):
            c = np.array([rvb(coul(a, b)) for a, b in zip(s.ravel(), t.ravel())])
        s, t = s.ravel(), t.ravel()
        coord = np.stack([s * large, t * haut], 1) if uv is None else np.array([uv(a, b) for a, b in zip(s, t)])
        gros = self._auto(large, haut, carte)
        self.lot(p.reshape(-1, 3), n.reshape(-1, 3), tri, c, coord, style, (large, haut, np.stack([s * large, t * haut], 1)) if gros else None, vitre, ombre)

    # --- Volumes -------------------------------------------------------------------------------------------------

    def boite(self, centre, taille, coul, angle=0.0, style=UNI, biseau=None, base=None, solide=False, sans=(), carte=None, fil=None):
        """Boîte aux arêtes cassées. `sans` : faces à oublier parmi x X y Y z Z (majuscule : le côté positif).
        `fil` : l'axe du fil du bois (0, 1 ou 2), le plus long sinon."""
        centre, h = np.asarray(centre, float), np.abs(np.asarray(taille, float)) * 0.5
        b = (rot_y(angle) if base is None else np.asarray(base, float))
        petit = h.min()
        if biseau is None:
            biseau = min(0.012, petit * 0.3) if h.max() > 0.09 and petit > 0.006 else 0.0
        fil = int(np.argmax(h)) if fil is None else fil
        noms = "xyz"
        pts = {}
        for axe in range(3):
            a1, a2 = (axe + 1) % 3, (axe + 2) % 3
            for sens in (-1.0, 1.0):
                nom = noms[axe].upper() if sens > 0 else noms[axe]
                q = np.zeros((4, 3))
                for k, (e1, e2) in enumerate([(-1, -1), (1, -1), (1, 1), (-1, 1)]):
                    q[k, axe], q[k, a1], q[k, a2] = sens * h[axe], e1 * (h[a1] - biseau), e2 * (h[a2] - biseau)
                    pts[(axe, sens, e1, e2)] = q[k]
                if nom in sans:
                    continue
                n = np.zeros(3)
                n[axe] = sens
                if sens < 0:
                    q = q[::-1]
                # Le fil du bois court le long de la boîte.
                g, d = (a1, a2) if fil == a1 or fil == axe and h[a1] >= h[a2] else (a2, a1)
                graine = alea(centre.sum() * 7.3 + axe + sens * 3.0) * 9.0
                l1, l2 = 2 * h[a1], 2 * h[a2]
                gros = self._auto(l1, l2, carte)
                if gros:
                    uv = np.stack([q[:, g] + graine, q[:, d] + graine], 1)
                    place = np.stack([q[:, a1] + h[a1], q[:, a2] + h[a2]], 1)
                    self.lot(centre + q @ b.T, np.tile(b @ n, (4, 1)), [[0, 1, 2], [0, 2, 3]], coul, uv, style, (l1, l2, place))
                else:
                    self.lot(centre + q @ b.T, np.tile(b @ n, (4, 1)), [[0, 1, 2], [0, 2, 3]], coul, np.stack([q[:, g] + graine, q[:, d] + graine], 1), style)
        if biseau > 0.0:
            p, n, t, uv = [], [], [], []
            for axe in range(3):
                a1, a2 = (axe + 1) % 3, (axe + 2) % 3
                # Les quatre arêtes parallèles à a2, entre les faces axe et a1.
                for s0 in (-1.0, 1.0):
                    for s1 in (-1.0, 1.0):
                        if (noms[axe].upper() if s0 > 0 else noms[axe]) in sans or (noms[a1].upper() if s1 > 0 else noms[a1]) in sans:
                            continue
                        q = []
                        for e in (-1.0, 1.0):
                            for (ax, sx, autre, so) in ((axe, s0, a1, s1), (a1, s1, axe, s0)):
                                v = np.zeros(3)
                                v[ax], v[autre], v[a2] = sx * h[ax], so * (h[autre] - biseau), e * (h[a2] - biseau)
                                q.append(v)
                        nn = np.zeros(3)
                        nn[axe], nn[a1] = s0, s1
                        nn /= math.sqrt(2)
                        k = len(p)
                        ordre = [0, 1, 3, 2]
                        if np.dot(np.cross(q[1] - q[0], q[3] - q[0]), nn) < 0:
                            ordre = [2, 3, 1, 0]
                        n0, n1 = np.zeros(3), np.zeros(3)
                        n0[axe], n1[a1] = s0, s1
                        cote = [n0, n1, n0, n1]
                        for i in ordre:
                            p.append(q[i])
                            n.append(_unit(cote[i] * 0.45 + nn))
                            uv.append((q[i][a2], q[i][axe]))
                        t += [[k, k + 1, k + 2], [k, k + 2, k + 3]]
            if self.coins and biseau >= 0.008:           # un objet que l'on regarde de près : les huit coins aussi
                for s0, s1, s2 in [(i, j, k) for i in (-1.0, 1.0) for j in (-1.0, 1.0) for k in (-1.0, 1.0)]:
                    if any((noms[axe].upper() if v > 0 else noms[axe]) in sans for axe, v in enumerate((s0, s1, s2))):
                        continue
                    sg = np.array([s0, s1, s2])
                    k = len(p)
                    q = [sg * (h - biseau * (1.0 - np.eye(3)[axe])) for axe in range(3)]
                    if np.dot(np.cross(q[1] - q[0], q[2] - q[0]), sg) < 0:
                        q = q[::-1]
                    for v in q:
                        p.append(v)
                        n.append(_unit(sg))
                        uv.append((v[0], v[1]))
                    t.append([k, k + 1, k + 2])
            if p:
                self.lot(centre + np.array(p) @ b.T, np.array(n) @ b.T, t, clair(coul, 0.10), uv, style)
        if solide:
            self.solide(centre, np.asarray(taille), angle)

    def tour(self, centre, profil, coul, segs=12, style=UNI, base=None, de=0.0, a=math.tau, vitre=False, carte=None, angle_vif=0.75):
        """Pièce tournée autour de la verticale : `profil` = [(rayon, hauteur), …] de bas en haut."""
        centre = np.asarray(centre, float)
        b = np.eye(3) if base is None else np.asarray(base, float)
        prof = np.asarray(profil, float)
        seg = np.diff(prof, axis=0)
        nseg = _unit(np.stack([seg[:, 1], -seg[:, 0]], 1))
        # Rangs : dédoublés aux angles vifs.
        rangs, normales = [prof[0]], [nseg[0]]
        coupures = []
        for i in range(1, len(prof) - 1):
            if np.dot(nseg[i - 1], nseg[i]) < angle_vif:
                rangs += [prof[i], prof[i]]
                normales += [nseg[i - 1], nseg[i]]
                coupures.append(len(rangs) - 2)
            else:
                rangs.append(prof[i])
                normales.append(_unit(nseg[i - 1] + nseg[i]))
        rangs.append(prof[-1])
        normales.append(nseg[-1])
        rangs, normales = np.array(rangs), np.array(normales)
        an = np.linspace(de, a, segs + 1)
        co, si = np.cos(an), np.sin(an)
        p = np.zeros((len(rangs), segs + 1, 3))
        n = np.zeros_like(p)
        p[..., 0], p[..., 1], p[..., 2] = rangs[:, :1] * co, rangs[:, 1:], rangs[:, :1] * si
        n[..., 0], n[..., 1], n[..., 2] = normales[:, :1] * co, normales[:, 1:], normales[:, :1] * si
        tri = _grille(segs, len(rangs) - 1).reshape(len(rangs) - 1, -1, 3)
        tri = np.concatenate([tri[j] for j in range(len(rangs) - 1) if j not in coupures])
        tri = tri[:, ::-1]
        pp = p.reshape(-1, 3)
        aire = np.linalg.norm(np.cross(pp[tri[:, 1]] - pp[tri[:, 0]], pp[tri[:, 2]] - pp[tri[:, 0]]), axis=1)
        tri = tri[aire > 1e-9]
        rmoy = max(rangs[:, 0].max(), 0.001)
        long = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(rangs, axis=0), axis=1))])
        uv = np.stack(np.broadcast_arrays(an[None, :] * rmoy, long[:, None]), -1).reshape(-1, 2)
        c = coul
        if callable(coul):
            c = np.array([rvb(coul(r[1])) for r in rangs for _ in range(segs + 1)])
        gros = self._auto((a - de) * rmoy, long[-1], carte)
        place = np.stack(np.broadcast_arrays((an[None, :] - de) * rmoy, long[:, None]), -1).reshape(-1, 2)
        self.lot(centre + pp @ b.T, n.reshape(-1, 3) @ b.T, tri, c, uv, style, ((a - de) * rmoy, long[-1], place) if gros else None, vitre)

    def tube(self, points, rayon, coul, segs=6, style=UNI, ferme=False, bouts=True, carte=None):
        """Tige ronde le long d'une ligne brisée ; `rayon` : un nombre, ou un par point."""
        pts = np.asarray(points, float)
        ray = np.full(len(pts), rayon, float) if np.isscalar(rayon) else np.asarray(rayon, float)
        d = _unit(np.gradient(pts, axis=0) if not ferme else np.roll(pts, -1, 0) - np.roll(pts, 1, 0))
        u = np.cross(d[0], [0, 1, 0] if abs(d[0][1]) < 0.9 else [1, 0, 0])
        u = _unit(u)
        us, ws = [], []
        for k in range(len(pts)):
            u = _unit(u - np.dot(u, d[k]) * d[k])
            us.append(u)
            ws.append(np.cross(d[k], u))
        us, ws = np.array(us), np.array(ws)
        an = np.linspace(0, math.tau, segs + 1)
        n = np.cos(an)[None, :, None] * us[:, None] + np.sin(an)[None, :, None] * ws[:, None]
        p = pts[:, None] + n * ray[:, None, None]
        if ferme:
            p, n = np.concatenate([p, p[:1]]), np.concatenate([n, n[:1]])
        nb = len(p)
        long = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p[:, 0], axis=0), axis=1))])
        uv = np.stack(np.broadcast_arrays(long[:, None], an[None, :] * ray.max()), -1).reshape(-1, 2)
        self.lot(p.reshape(-1, 3), n.reshape(-1, 3), _grille(segs, nb - 1), coul, uv, style, (long[-1], math.tau * ray.max(), np.stack(np.broadcast_arrays(long[:, None], an[None, :] * ray.max()), -1).reshape(-1, 2)) if carte else None)
        if bouts and not ferme:
            for k, sens in ((0, -1.0), (nb - 1, 1.0)):
                if ray[k] < 0.004:
                    continue
                q = np.concatenate([[pts[k]], p[k][:-1]])
                t = [[0, 1 + i, 1 + (i + 1) % segs] for i in range(segs)]
                if sens < 0:
                    t = [x[::-1] for x in t]
                self.lot(q, np.tile(d[k] * sens, (len(q), 1)), t, coul, None, style)

    def extruder(self, contour, o, u, v, epais, coul, style=UNI, trous=(), tranche=None, dos=False, lisse=0.75, carte=None):
        """Plaque découpée : le contour (repère o, u, v) épaissi de `epais` vers u × v ; la face avant est à +epais."""
        o, u, v = np.asarray(o, float), _unit(u), _unit(v)
        w = np.cross(u, v)
        if epais < 0:                                # vers l'arrière : la même plaque, posée plus loin
            o, epais = o + w * epais, -epais
        contour = np.asarray(contour, float)
        aire = 0.5 * np.sum(contour[:, 0] * np.roll(contour[:, 1], -1) - np.roll(contour[:, 0], -1) * contour[:, 1])
        if aire < 0:
            contour = contour[::-1]
        self.poly(contour, o + w * epais, u, v, coul, style, trous, carte)
        if dos:
            self.poly(contour * [-1, 1], o, -u, v, coul, style, [np.asarray(t) * [-1, 1] for t in trous], carte)
        for boucle, sens in [(contour, 1.0)] + [(np.asarray(t, float), -1.0) for t in trous]:
            a = 0.5 * np.sum(boucle[:, 0] * np.roll(boucle[:, 1], -1) - np.roll(boucle[:, 0], -1) * boucle[:, 1])
            if (a < 0) == (sens > 0):
                boucle = boucle[::-1]
            suiv = np.roll(boucle, -1, 0)
            nn = _unit(np.stack([suiv[:, 1] - boucle[:, 1], boucle[:, 0] - suiv[:, 0]], 1))
            nav = np.roll(nn, 1, 0)
            p, n, t, uv = [], [], [], []
            long = 0.0
            for i in range(len(boucle)):
                j = (i + 1) % len(boucle)
                n0 = _unit(nn[i] + nav[i]) if np.dot(nn[i], nav[i]) > lisse else nn[i]
                n1 = _unit(nn[i] + nn[j]) if np.dot(nn[i], nn[j]) > lisse else nn[i]
                a3, b3 = o + boucle[i][0] * u + boucle[i][1] * v, o + boucle[j][0] * u + boucle[j][1] * v
                n03, n13 = n0[0] * u + n0[1] * v, n1[0] * u + n1[1] * v
                k = len(p)
                pas = np.linalg.norm(b3 - a3)
                p += [a3, b3, b3 + w * epais, a3 + w * epais]
                n += [n03, n13, n13, n03]
                uv += [(long, 0), (long + pas, 0), (long + pas, abs(epais)), (long, abs(epais))]
                long += pas
                t += [[k, k + 1, k + 2], [k, k + 2, k + 3]]
            self.lot(p, n, t, coul if tranche is None else tranche, uv, style)

    def moulure(self, chemin, profil, coul, style=UNI, dedans=None, haut=(0, 1, 0), ferme=False, carte=None, bouts=False):
        """Fait courir un profil [(vers l'intérieur, vers le haut), …] le long d'une ligne ; les angles sont d'onglet.
        `dedans` : de quel côté est la salle (+1 : à gauche du chemin, -1 : à droite). Le profil monte du mur : une
        partie qui monte regarde vers la salle."""
        pts = np.asarray(chemin, float)
        haut = _unit(haut)
        nb = len(pts)
        d = _unit((np.roll(pts, -1, 0) - pts)[: nb if ferme else nb - 1])
        cote = 1.0 if dedans is None else dedans
        lat = _unit(np.cross(haut, d)) * cote
        prof = np.asarray(profil, float)
        for k in range(len(d)):
            a, b = pts[k], pts[(k + 1) % nb]
            l0 = lat[k - 1] if (k > 0 or ferme) else lat[k]
            l1 = lat[(k + 1) % len(d)] if (k + 1 < len(d) or ferme) else lat[k]
            o0 = (lat[k] + l0) / max(1.0 + np.dot(lat[k], l0), 0.2)
            o1 = (lat[k] + l1) / max(1.0 + np.dot(lat[k], l1), 0.2)
            long = np.linalg.norm(b - a)
            for i in range(len(prof) - 1):
                (d0, h0), (d1, h1) = prof[i], prof[i + 1]
                u = b - a
                q = [a + o0 * d0 + haut * h0, b + o1 * d0 + haut * h0, b + o1 * d1 + haut * h1, a + o0 * d1 + haut * h1]
                n = np.cross(u, (lat[k] * (d1 - d0) + haut * (h1 - h0)))
                if np.linalg.norm(n) < 1e-9:
                    continue
                n = _unit(n) * -cote
                t = [[0, 1, 2], [0, 2, 3]] if cote < 0 else [[2, 1, 0], [3, 2, 0]]
                large = math.hypot(d1 - d0, h1 - h0)
                gros = (long > 1.2) if carte is None else carte
                if gros:
                    self.lot(q, np.tile(n, (4, 1)), t, coul, [(0, 0), (long, 0), (long, large), (0, large)], style, (long, large, np.array([(0, 0), (long, 0), (long, large), (0, large)], float)))
                else:
                    self.lot(q, np.tile(n, (4, 1)), t, coul, [(0, 0), (long, 0), (long, large), (0, large)], style)

    def cadre(self, o, u, v, large, coul, epais=0.04, style=OR, profil=None):
        """Cadre mouluré autour d'un rectangle (coin o, côtés u et v), posé contre le mur, vers u × v."""
        o, u, v = np.asarray(o, float), np.asarray(u, float), np.asarray(v, float)
        w = _unit(np.cross(u, v))
        prof = profil or [(large, 0.0), (large, epais * 0.35), (large * 0.8, epais * 0.9), (large * 0.6, epais * 0.75), (large * 0.25, epais), (0.0, epais * 0.6), (0.0, 0.0)]
        self.moulure([o, o + u, o + u + v, o + v], prof, coul, style, 1.0, w, True, carte=False)

    def coussin(self, centre, taille, coul, angle=0.0, style=VELOURS, n=2.6, nu=12, nv=8, base=None):
        """Coussin rebondi (une boîte très arrondie)."""
        h = np.asarray(taille, float) * 0.5
        b = rot_y(angle) if base is None else np.asarray(base, float)
        e = 2.0 / n

        def f(s, t):
            a, b2 = s * math.tau, (t - 0.5) * math.pi
            cb, sb = math.cos(b2), math.sin(b2)
            ca, sa = math.cos(a), math.sin(a)
            sg = lambda x, k: math.copysign(abs(x) ** k, x)
            return np.asarray(centre, float) + b @ np.array([sg(cb, e) * sg(ca, e) * h[0], sg(sb, e) * h[1], sg(cb, e) * sg(sa, e) * h[2]])
        self.nappe(f, nu, nv, coul, style, carte=False, envers=True)

    def boule(self, centre, rayon, coul, segs=10, anneaux=6, style=UNI, base=None):
        r = np.ones(3) * np.asarray(rayon, float)
        b = np.eye(3) if base is None else np.asarray(base, float)

        def f(s, t):
            a, k = s * math.tau, t * math.pi
            return np.asarray(centre, float) + b @ np.array([math.sin(k) * math.cos(a) * r[0], -math.cos(k) * r[1], math.sin(k) * math.sin(a) * r[2]])
        self.nappe(f, segs, anneaux, coul, style, carte=False, envers=True)

    # --- Lumières et murs solides ------------------------------------------------------------------------------------

    def lampe(self, ou, force, coul=0xFFC98A, rayon=0.08, groupe=LAMPES, perso=0.0, portee=7.0):
        """Une lampe. `perso` > 0 : elle éclaire aussi les personnages dans le jeu, de cette force."""
        b, o = self.repere
        p = b @ np.asarray(ou, float) + o
        self.lumieres.append((groupe, "POINT", dict(ou=p, force=force, coul=rvb(coul), rayon=rayon)))
        if perso > 0.0 and not self.fantome:
            self.fiche.setdefault("lampes", []).append([round(float(k), 2) for k in p] + [perso, portee, _hexa(coul), groupe])

    def ciel(self, centre, normale, large, haut, force, coul=0xBFD8FF, groupe=JOUR):
        """Le jour qui entre par une fenêtre : un panneau de lumière douce."""
        b, o = self.repere
        self.lumieres.append((groupe, "AREA", dict(ou=b @ np.asarray(centre, float) + o, vers=b @ _unit(normale), taille=(large, haut), force=force, coul=rvb(coul))))

    def soleil(self, direction, force, coul=0xFFE2B0, angle=0.03, groupe=JOUR):
        self.lumieres.append((groupe, "SUN", dict(vers=_unit(direction), force=force, coul=rvb(coul), angle=angle)))

    def projecteur(self, ou, vers, force, coul, ouverture=0.6, doux=0.4, rayon=0.1, groupe=LAMPES):
        self.lumieres.append((groupe, "SPOT", dict(ou=np.asarray(ou, float), vers=_unit(np.asarray(vers, float) - np.asarray(ou, float)), force=force, coul=rvb(coul), ouverture=ouverture, doux=doux, rayon=rayon)))

    def solide(self, centre, taille, angle=0.0):
        if self.fantome:
            return
        b, o = self.repere
        c = b @ np.asarray(centre, float) + o
        a = angle + math.atan2(b[0, 2], b[0, 0])
        self.solides.append([round(float(k), 3) for k in (*c, *np.abs(np.asarray(taille, float)), a)])

    def colonne_solide(self, x, y, z, rayon, haut):
        if self.fantome:
            return
        b, o = self.repere
        c = b @ np.array([x, y, z], float) + o
        self.colonnes.append([round(float(k), 3) for k in (*c, rayon, haut)])

    def rampe(self, bas, haut, large):
        """Un escalier que l'on monte à pied : dans le jeu, une planche en pente dont le dessus va de `bas` à `haut` (le milieu
        de la première et de la dernière arête)."""
        if self.fantome:
            return
        b, o = self.repere
        self.rampes.append([round(float(k), 3) for k in (*(b @ np.asarray(bas, float) + o), *(b @ np.asarray(haut, float) + o), large)])

    def vis(self, x, z, r0, r1, a0, a1, y0, y1):
        """Un escalier à vis que l'on monte à pied : dans le jeu, une rampe qui tourne autour de (x, z), entre les rayons `r0` et `r1`,
        de l'angle `a0` à la hauteur `y0` jusqu'à l'angle `a1` à la hauteur `y1`. L'angle nul regarde vers +x, un quart de tour plus
        loin on regarde vers +z. `r0` se tient assez loin du noyau pour que la pente reste douce (moins de 46°)."""
        if self.fantome:
            return
        b, o = self.repere
        c, tourne = b @ np.array([x, 0.0, z], float) + o, math.atan2(b[2, 0], b[0, 0])
        self.fiche.setdefault("vis", []).append([round(float(k), 4) for k in (c[0], c[2], r0, r1, a0 + tourne, a1 + tourne, y0 + o[1], y1 + o[1])])

    def flamme(self, ou, taille=0.06):
        """Une flamme dessinée par le jeu (shaders/flamme.gdshader), stable, à peine vivante."""
        if self.fantome:
            return
        b, o = self.repere
        self.fiche.setdefault("flammes", []).append([round(float(k), 3) for k in (b @ np.asarray(ou, float) + o)] + [taille])

    def ecriteau(self, texte, ou, angle, taille=30, coul=0x291F33, bord=0):
        """Un texte que le jeu écrit dans la salle (il se lit depuis +z quand l'angle est nul)."""
        if self.fantome:
            return
        b, o = self.repere
        p = b @ np.asarray(ou, float) + o
        a = angle + math.atan2(b[0, 2], b[0, 0])
        self.fiche.setdefault("ecriteaux", []).append([round(float(k), 3) for k in (*p, a)] + [taille, _hexa(coul), bord, texte])

    def dessin(self, nom, o, u, v):
        """Un dessin à l'encre (outils/logis/dessins.py) : un coin et deux côtés, il regarde vers u × v. Le jeu le pose."""
        if self.fantome:
            return
        b, d = self.repere
        self.fiche.setdefault("dessins", []).append([nom] + [round(float(k), 4) for k in (*(b @ np.asarray(o, float) + d), *(b @ np.asarray(u, float)), *(b @ np.asarray(v, float)))])

    def verriere(self, case, o, u, v, cle=""):
        """Un vitrail dessiné (outils/vitraux/vitraux.py, CASES) : son coin bas gauche, son bas, sa hauteur ; il regarde vers u × v.
        Le jeu le pose (scripts/interieurs.gd) ; pendant la cuisson, il teinte le soleil qui le traverse. `cle` : le jeu le retrouvera."""
        import vitraux
        image, r = vitraux.CASES[case]
        b, d = self.repere
        q = [b @ np.asarray(o, float) + d, b @ np.asarray(u, float), b @ np.asarray(v, float)]
        self.filtres.append((os.path.join(vitraux.DOSSIER, image + ".webp"), r, q))
        self.fiche.setdefault("verrieres", []).append([image, cle] + [round(float(k), 4) for k in np.concatenate(q)] + [round(float(k), 5) for k in r])

    def modele(self, nom, ou, angle=0.0):
        """Un objet du jeu (scripts/modeles.gd), posé tel quel."""
        self.fiche.setdefault("modeles", []).append([nom] + [round(float(k), 3) for k in (*ou, angle)])

    # --- Cuire la lumière, et ranger ----------------------------------------------------------------------------------

    def _ranger_cartes(self):
        """Place les morceaux d'image côte à côte ; renvoie la taille de l'image et le coin de chacun."""
        cartes = []
        for i, l in enumerate(self.lots):
            if l["carte"] and not l["vitre"] and not l.get("colle") and not l["fantome"]:
                w, h = (max(2, int(math.ceil(k * self.densite)) + 1) for k in l["carte"][:2])
                cartes.append((h, w, i))
        cartes.sort(reverse=True)
        aire = sum((w + 2) * (h + 2) for h, w, _ in cartes)
        large = max(int(math.sqrt(aire) * 1.06), max([w + 2 for _, w, _ in cartes] + [8]))
        x = y = haut = 0
        coins = {}
        for h, w, i in cartes:
            if x + w + 2 > large:
                x, y, haut = 0, y + haut, 0
            coins[i] = (x + 1, y + 1, w, h)
            x += w + 2
            haut = max(haut, h + 2)
        return large, max(y + haut, 4), coins

    def cuire(self, dossier, echantillons=96, cible=0.46, cible_lampes=0.36, fond=0.05, ao=0.55, ao_portee=1.0, teinte_fond=0xC4BEDC, rebonds=4, teinte=0.42):
        """Calcule les deux lumières avec Cycles et écrit <nom>.brut (triangles), <nom>.png (lumière) et la fiche."""
        voisins = [l for l in self.lots if l["fantome"] and l["ombre"] and not l["vitre"]]
        self.lots = [l for l in self.lots if not l["fantome"]]
        large, haut, coins = self._ranger_cartes()
        P, N, C, UV, S, T, K = [], [], [], [], [], [], []
        base = 0
        vitres = []
        for i, l in enumerate(self.lots):
            nb = len(l["p"])
            P.append(l["p"]); N.append(l["n"]); C.append(l["c"]); UV.append(l["uv"])
            S.append(np.full(nb, l["s"]))
            k = np.full((nb, 2), -1.0)
            k[:, 1] = l.get("bouge", -1.0)            # ce que le shader du public fait bouger (public.gdshader)
            if i in coins:
                x, y, w, h = coins[i]
                tw, th, place = l["carte"]
                k[:, 0] = (x + 0.5 + place[:, 0] / max(tw, 1e-6) * (w - 1)) / large
                k[:, 1] = (y + 0.5 + place[:, 1] / max(th, 1e-6) * (h - 1)) / haut
            elif l.get("colle"):
                ou = self._dessous(l, coins)
                assert ou is not None, "rien sous ce qui est collé en %s" % l["p"].mean(0)
                k[:] = ou / [large, haut]
            K.append(k)
            T.append(l["t"] + base)
            vitres.append(np.full(len(l["t"]), bool(l["vitre"] or not l["ombre"] or l.get("colle"))))
            base += nb
        P, N, C, UV, S, T, K = (np.concatenate(k) for k in (P, N, C, UV, S, T, K))
        vitres = np.concatenate(vitres)
        en_carte = K[T[:, 0], 0] >= 0.0
        lum_img, lum_som, grain = {}, {}, {}
        garde = os.path.join(dossier, self.nom + ".npz")
        if self.reprendre and os.path.exists(garde):         # seuls les réglages ont changé : la cuisson resservira
            d = np.load(garde)
            for g in (JOUR, LAMPES, "ao"):
                lum_img[g], lum_som[g] = d["img_" + g].astype(float), d["som_" + g].astype(float)
                if "grain_" + g in d:
                    grain[g] = d["grain_" + g].astype(float)
            assert lum_img["ao"].shape[:2] == (haut, large) and len(lum_som["ao"]) == len(P), "la salle a changé : il faut la recuire"
        else:
            _scene_vide(echantillons, rebonds)
            # Ce que les choses renvoient de lumière : jamais noir, et une teinte moyenne pour ce que le shader dessine seul.
            renvoi = np.where(np.isin(S, (TENTURE, TRAME6))[:, None], rvb(0x8C6A5C), np.maximum(C, 0.10))
            A = _objet("grandes", P, N, renvoi, T[en_carte & ~vitres], K)
            B = _objet("petites", P, N, renvoi, T[~en_carte & ~vitres], None)
            if voisins:
                debut = np.cumsum([0] + [len(l["p"]) for l in voisins])
                _objet("voisins", *(np.concatenate([l[k] for l in voisins]) for k in ("p", "n")), np.maximum(np.concatenate([l["c"] for l in voisins]), 0.10),
                       np.concatenate([l["t"] + k for l, k in zip(voisins, debut)]), None)
            _poser_vitraux([l for l in self.lots if "vitrail" in l], self.filtres)
            lampes = {g: _poser_lumieres([l for l in self.lumieres if l[0] == g]) for g in (JOUR, LAMPES)}
            im = bpy.data.images.new("lumiere", large, haut, float_buffer=True, alpha=False)
            if A is not None:
                _brancher(A, im)
            for g in (JOUR, LAMPES, "ao"):
                for gg, objs in lampes.items():
                    for ob in objs:
                        ob.hide_render = gg != g
                if g != "ao" and not lampes[g]:
                    lum_img[g], lum_som[g] = np.zeros((haut, large, 3)), np.zeros((len(P), 3))
                    continue
                genre = "AO" if g == "ao" else "DIFFUSE"
                bpy.context.scene.world.light_settings.distance = ao_portee
                nb = max(32, echantillons // 2) if g == "ao" else echantillons
                if A is not None:
                    lum_img[g], grain[g] = _cuire_en_deux(A, im, genre, large, haut, nb)
                else:
                    lum_img[g] = np.zeros((haut, large, 3))
                bpy.context.scene.cycles.samples = nb
                lum_som[g] = _cuire_sommets(B, genre, len(P))
            os.makedirs(dossier, exist_ok=True)
            np.savez_compressed(garde, **{"img_" + g: v.astype("f2") for g, v in lum_img.items()}, **{"som_" + g: v.astype("f2") for g, v in lum_som.items()},
                                **{"grain_" + g: v.astype("f2") for g, v in grain.items()})
        for g in grain:
            lum_img[g] = _debruiter(lum_img[g], grain[g], coins)
        # L'ombre des coins, et une lumière de fond un peu bleue pour que rien ne soit noir.
        voile_i = 1.0 - ao * (1.0 - np.clip(lum_img["ao"], 0, 1))
        voile_s = 1.0 - ao * (1.0 - np.clip(lum_som["ao"], 0, 1))
        # L'exposition : la lumière moyenne (hors des recoins noirs) est amenée à la valeur voulue.
        expo = {}
        for g, but in ((JOUR, cible), (LAMPES, cible_lampes)):
            v, a = (lum_som[g], lum_som["ao"]) if large * haut < 3000 else (lum_img[g], lum_img["ao"])      # un petit objet n'a que ses sommets
            v = v @ [0.3, 0.6, 0.1]
            v = v[(a[..., 0] > 0.45) & (v > 1e-7)]
            expo[g] = but / float(np.percentile(v, 60)) if len(v) else 0.0
        if self.expositions:
            print("%s : expositions propres %.4f %.4f" % (self.nom, expo[JOUR], expo[LAMPES]))
            expo = dict(zip((JOUR, LAMPES), self.expositions))
        fond_c = rvb(teinte_fond) * fond
        sorties = []
        for g, e, f in ((JOUR, expo[JOUR], 1.0), (LAMPES, expo[LAMPES], 1.0)):
            for tab, voile in ((lum_img[g], voile_i), (lum_som[g], voile_s)):
                x = tab * e
                clair_ = x @ np.array([0.3, 0.6, 0.1])
                x = clair_[..., None] + (x - clair_[..., None]) * teinte                  # la lampe dore, elle ne peint pas
                doux = np.where(clair_ < 0.50, clair_, 0.50 + 0.70 * (1.0 - np.exp(-(clair_ - 0.50) / 0.70)))
                x = x * (doux / np.maximum(clair_, 1e-6))[..., None]                      # les blancs s'arrondissent
                x = (x + fond_c * f) * voile
                sorties.append(np.sqrt(np.clip(x / PLAFOND_LUMIERE, 0, 1)))
        img = np.concatenate([_adoucir(sorties[0], coins), _adoucir(sorties[2], coins)], 1)
        os.makedirs(dossier, exist_ok=True)
        image = os.path.join(dossier, self.nom + ".png")
        if coins:
            _ecrire_png(image, img)
        elif os.path.exists(image):                      # tout est aux sommets : pas d'image à emporter
            os.remove(image)
        # Les sommets : place (au millimètre), normale, couleur et style, UV, place dans l'image, les deux lumières.
        ordre = T[:, ::-1].astype("<i4")                 # Godot affiche les faces qui tournent dans le sens horaire
        K2 = K.copy()
        K2[:, 0] = np.where(K[:, 0] >= 0, K[:, 0] * 0.5, -1.0)
        coul = np.concatenate([np.round(C * 255), S[:, None]], 1).astype("u1")
        s1 = np.concatenate([np.round(sorties[1] * 255), np.full((len(P), 1), 255)], 1).astype("u1")
        s2 = np.concatenate([np.round(sorties[3] * 255), np.full((len(P), 1), 255)], 1).astype("u1")
        with open(os.path.join(dossier, self.nom + ".brut"), "wb") as f:
            np.array([len(P), len(ordre)], "<i4").tofile(f)
            (np.round(P * 1024) / 1024).astype("<f4").tofile(f)
            N.astype("<f4").tofile(f)
            coul.tofile(f)
            (np.round(UV * 512) / 512).astype("<f4").tofile(f)
            K2.astype("<f4").tofile(f)
            s1.tofile(f)
            s2.tofile(f)
            ordre.tofile(f)
        self.fiche.update(solides=self.solides, colonnes=self.colonnes, sol=[round(float(k), 3) for t in self.sol for k in t])
        if self.rampes:
            self.fiche["rampes"] = self.rampes
        # La lumière au sol, au rez-de-chaussée puis à chaque étage : tout ce qui est marqué `est_sol`, rangé par hauteur.
        sols = [i for i in coins if self.lots[i].get("est_sol") and self.lots[i]["n"][0][1] > 0.9]
        niveaux = sorted({round(float(self.lots[i]["p"][:, 1].mean()), 1) for i in sols})
        for n, y in enumerate(niveaux):
            if n > 0 and y - niveaux[n - 1] < 1.0:
                niveaux[n] = niveaux[n - 1]                  # une marche, une estrade : le même étage
        par_etage = {}
        for i in sols:
            y = max(k for k in niveaux if k <= float(self.lots[i]["p"][:, 1].mean()) + 0.06)
            par_etage.setdefault(y, []).append(i)
        etages = [(y, self._clarte(par_etage[y], coins, sorties[0], sorties[2])) for y in sorted(par_etage)]
        self.fiche["clarte"] = etages[0][1] if etages else {}
        if len(etages) > 1:
            self.fiche["etages"] = [{"y": y, "clarte": c} for y, c in etages[1:]]
        with open(os.path.join(dossier, self.nom + ".json"), "w") as f:
            json.dump(self.fiche, f)
        moy = [float(np.median(s[s > 0.02])) if (s > 0.02).any() else 0.0 for s in sorties]
        print("%-12s %6d triangles, %6d sommets, image %d x %d, médianes %s" % (self.nom, len(T), len(P), large * 2, haut, " ".join("%.2f" % m for m in moy)))

    def _clarte(self, sols, coins, jour, lampes):
        """La lumière au sol d'un étage, mètre par mètre : elle éclaire les personnages là où ils sont. Quand l'étage a plusieurs
        sols (deux salles, un palier), chaque case prend celui qui passe sous elle."""
        tous = np.concatenate([self.lots[i]["p"] for i in sols])
        p0, p1 = tous.min(0), tous.max(0)
        nx, nz = (max(1, int(round(k))) for k in (p1[0] - p0[0], p1[2] - p0[2]))
        res = {"x": round(float(p0[0]), 2), "z": round(float(p0[2]), 2), "nx": nx, "nz": nz, "jour": [], "lampes": []}
        # Où tombe un point du sol dans son image (le sens du dallage change d'une salle à l'autre).
        places = []
        for i in sols:
            l = self.lots[i]
            tu, tv, place = l["carte"]
            places.append((coins[i], np.linalg.lstsq(np.stack([l["p"][:, 0], l["p"][:, 2], np.ones(len(l["p"]))], 1), place / [tu, tv], rcond=None)[0]))
        grain = (np.arange(7) + 0.5) / 7
        for nom, src in (("jour", jour), ("lampes", lampes)):
            for a in range(nz):
                for b in range(nx):
                    gx, gz = np.meshgrid(p0[0] + (p1[0] - p0[0]) * (b + grain) / nx, p0[2] + (p1[2] - p0[2]) * (a + grain) / nz)
                    ici = np.stack([gx.ravel(), gz.ravel(), np.ones(gx.size)], 1)
                    mieux = None
                    for (x, y, w, h), vers in places:
                        q = ici @ vers
                        dedans = ((q > -0.01) & (q < 1.01)).all(1)
                        if len(places) > 1 and dedans.sum() < 5:
                            continue
                        q = q[dedans] if len(places) > 1 else q
                        bloc = src[y + np.clip((q[:, 1] * (h - 1)).round().astype(int), 0, h - 1), x + np.clip((q[:, 0] * (w - 1)).round().astype(int), 0, w - 1)] ** 2 * PLAFOND_LUMIERE
                        # Sous un meuble il fait noir, mais personne ne s'y tient : on garde la partie claire.
                        v = np.percentile(bloc, 70, 0)
                        if mieux is None or v.sum() > mieux.sum():
                            mieux = v
                    res[nom] += [round(float(k), 2) for k in (np.zeros(3) if mieux is None else mieux)]
        return res


def _hexa(c):
    r = np.round(rvb(c) * 255).astype(int)
    return "%02x%02x%02x" % tuple(r)


def _bombe(p):
    """Vrai si le contour tourne toujours du même côté."""
    d = np.roll(p, -1, 0) - p
    e = np.roll(d, -1, 0)
    c = d[:, 0] * e[:, 1] - d[:, 1] * e[:, 0]
    return bool((c >= -1e-9).all() or (c <= 1e-9).all())


def _grille(nu, nv):
    i, j = np.meshgrid(np.arange(nu), np.arange(nv))
    a = (j * (nu + 1) + i).ravel()
    return np.stack([np.stack([a, a + 1, a + nu + 2], 1), np.stack([a, a + nu + 2, a + nu + 1], 1)], 1).reshape(-1, 3)


# --- Blender ---------------------------------------------------------------------------------------------------------

def _b(p):
    """Du repère du jeu à celui de Blender."""
    p = np.asarray(p, float)
    return np.stack([p[..., 0], -p[..., 2], p[..., 1]], -1)


def _scene_vide(echantillons, rebonds):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    s.cycles.device = "CPU"
    s.cycles.samples = echantillons
    s.cycles.use_denoising = False
    s.cycles.max_bounces = s.cycles.diffuse_bounces = rebonds
    s.cycles.sample_clamp_indirect = 3.0
    s.cycles.transparent_max_bounces = 8
    s.cycles.caustics_reflective = s.cycles.caustics_refractive = False
    s.world = bpy.data.worlds.new("noir")
    s.world.use_nodes = True
    s.world.node_tree.nodes["Background"].inputs[1].default_value = 0.0


def _objet(nom, P, N, C, tri, uv):
    if len(tri) == 0:
        return None
    utiles, inv = np.unique(tri, return_inverse=True)
    m = bpy.data.meshes.new(nom)
    m.from_pydata(_b(P[utiles]).tolist(), [], inv.reshape(-1, 3).tolist())
    m.normals_split_custom_set_from_vertices(_b(N[utiles]).tolist())
    att = m.color_attributes.new("couleur", "FLOAT_COLOR", "POINT")
    lin = np.power(np.clip(C[utiles], 0, 1), 2.2) * 0.85
    att.data.foreach_set("color", np.concatenate([lin, np.ones((len(utiles), 1))], 1).astype("f4").ravel())
    if uv is not None:
        couche = m.uv_layers.new(name="lumiere")
        couche.data.foreach_set("uv", uv[tri.ravel()].astype("f4").ravel())
    mat = bpy.data.materials.new(nom)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    sortie = nt.nodes.new("ShaderNodeOutputMaterial")
    diffus = nt.nodes.new("ShaderNodeBsdfDiffuse")
    couleur = nt.nodes.new("ShaderNodeVertexColor")
    couleur.layer_name = "couleur"
    nt.links.new(couleur.outputs[0], diffus.inputs[0])
    nt.links.new(diffus.outputs[0], sortie.inputs[0])
    m.materials.append(mat)
    o = bpy.data.objects.new(nom, m)
    o["utiles"] = 0
    bpy.context.scene.collection.objects.link(o)
    o_utiles[nom] = utiles
    return o


o_utiles = {}


def _brancher(o, im):
    nt = o.data.materials[0].node_tree
    n = nt.nodes.new("ShaderNodeTexImage")
    n.image = im
    nt.nodes.active = n


def _poser_lumieres(liste):
    objs = []
    for _, genre, r in liste:
        l = bpy.data.lights.new("l", genre)
        o = bpy.data.objects.new("l", l)
        l.color = np.power(r["coul"], 2.2)
        l.energy = r["force"]
        if genre == "AREA":
            l.shape = "RECTANGLE"
            l.size, l.size_y = r["taille"]
        elif genre == "SUN":
            l.angle = r["angle"]
        else:
            l.shadow_soft_size = r["rayon"]
            if genre == "SPOT":
                l.spot_size, l.spot_blend = r["ouverture"], r["doux"]
        if "ou" in r:
            o.location = _b(r["ou"])
        if "vers" in r:
            v = Vector(_b(r["vers"]))
            o.rotation_euler = v.to_track_quat("-Z", "Y").to_euler()
        bpy.context.scene.collection.objects.link(o)
        objs.append(o)
    return objs


def _poser_vitraux(lots, filtres=(), maille=0.16):
    """Les vitraux teintent le soleil qui les traverse : un filtre de petits carreaux de couleur dans chaque baie.
    Leur dessin suit celui de shaders/salle.gdshaderinc (losanges et médaillons), ou l'image du vitrail quand il en a une."""
    if not lots and not filtres:
        return
    pts, faces, teintes = [], [], []
    images = {}
    for chemin, (u0, v0, u1, v1), (o, u, v) in filtres:
        from PIL import Image
        if chemin not in images:
            images[chemin] = Image.open(chemin).convert("RGB")
        im = images[chemin]
        w, h = im.size
        nx, ny = max(1, int(np.linalg.norm(u) / maille * 1.4)), max(1, int(np.linalg.norm(v) / maille * 1.4))
        carreaux = np.asarray(im.crop((int(u0 * w), int(v0 * h), int(u1 * w), int(v1 * h))).resize((nx, ny), Image.BOX), float)[::-1] / 255.0
        for j in range(ny):
            for i in range(nx):
                k = len(pts)
                pts += [o + u * a / nx + v * b / ny for a, b in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))]
                faces.append((k, k + 1, k + 2, k + 3))
                teintes += [np.clip(carreaux[j, i] * 1.25, 0, 1)] * 4          # le plomb a déjà mangé un quart de l'image
    frac = lambda x: x - math.floor(x)
    h2 = lambda a, b: frac(math.sin(a * 127.1 + b * 311.7) * 43758.5453)
    for l in lots:
        uv, p = l["uv"], l["p"]
        base = np.linalg.lstsq(np.concatenate([uv, np.ones((len(uv), 1))], 1), p, rcond=None)[0]
        dom = l["c"][0]
        (x0, y0), (x1, y1) = uv.min(0), uv.max(0)
        nx, ny = max(1, int((x1 - x0) / maille)), max(1, int((y1 - y0) / maille))
        for i in range(nx):
            for j in range(ny):
                a, b = x0 + (x1 - x0) * i / nx, y0 + (y1 - y0) * j / ny
                c, d = x0 + (x1 - x0) * (i + 1) / nx, y0 + (y1 - y0) * (j + 1) / ny
                mx, my = (a + c) / 2, (b + d) / 2
                qx, qy = math.floor((mx + my * 0.62) * 2.6), math.floor((my * 0.62 - mx) * 2.6)
                h = h2(qx + 7.0, qy + 7.0)
                v = dom if h < 0.52 else (dom[[2, 0, 1]] if h < 0.68 else (rvb(0xF2C24C) if h < 0.82 else (rvb(0xDBE6F5) if h < 0.92 else dom * 0.55)))
                r = math.hypot(mx, (my % 2.2) - 1.1)
                if r < 0.46:
                    v = rvb(0xFAD66B) if r < 0.17 else mele(dom, 0xF5EBD6, 0.4)
                k = len(pts)
                pts += [np.array([u, w, 1.0]) @ base for u, w in ((a, b), (c, b), (c, d), (a, d))]
                faces.append((k, k + 1, k + 2, k + 3))
                teintes += [v] * 4
    m = bpy.data.meshes.new("vitraux")
    m.from_pydata(_b(np.array(pts)).tolist(), [], faces)
    att = m.color_attributes.new("couleur", "FLOAT_COLOR", "POINT")
    lin = np.clip(np.power(np.array(teintes), 1.9) * 1.25 + 0.02, 0, 1)
    att.data.foreach_set("color", np.concatenate([lin, np.ones((len(lin), 1))], 1).astype("f4").ravel())
    mat = bpy.data.materials.new("vitraux")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    sortie, verre, couleur = (nt.nodes.new(k) for k in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfTransparent", "ShaderNodeVertexColor"))
    couleur.layer_name = "couleur"
    nt.links.new(couleur.outputs[0], verre.inputs[0])
    nt.links.new(verre.outputs[0], sortie.inputs[0])
    m.materials.append(mat)
    bpy.context.scene.collection.objects.link(bpy.data.objects.new("vitraux", m))


def _choisir(o):
    for x in bpy.context.view_layer.objects:
        x.select_set(False)
    bpy.context.view_layer.objects.active = o
    o.select_set(True)


def _cuire_image(o, im, genre, large, haut):
    _choisir(o)
    b = bpy.context.scene.render.bake
    b.use_pass_color = False
    b.margin = 2
    b.margin_type = "EXTEND"
    if genre == "AO":
        bpy.ops.object.bake(type="AO", target="IMAGE_TEXTURES", margin=2)
    else:
        bpy.ops.object.bake(type="DIFFUSE", pass_filter={"DIRECT", "INDIRECT"}, target="IMAGE_TEXTURES", margin=2)
    tab = np.empty(large * haut * 4, "f4")
    im.pixels.foreach_get(tab)
    return tab.reshape(haut, large, 4)[..., :3].astype(float)


def _cuire_en_deux(o, im, genre, large, haut, nb):
    """La même cuisson en deux moitiés qui ne tirent pas les mêmes rayons : leur moyenne, et ce qui les sépare, qui dit
    combien chaque point a de grain (l'écart type de la moyenne)."""
    c = bpy.context.scene.cycles
    c.samples = max(4, nb // 2)
    moities = []
    for c.seed in (0, 1):
        moities.append(_cuire_image(o, im, genre, large, haut))
    c.seed = 0
    return (moities[0] + moities[1]) / 2, np.abs((moities[0] - moities[1]) @ [0.3, 0.6, 0.1]) / 2


def _debruiter(img, grain, coins, tolere=2.0):
    """Efface le grain du calcul, morceau par morceau. Chaque point prend la moyenne de ses voisins, de plus en plus loin, tant
    qu'ils ne s'écartent pas de lui de plus que le grain mesuré : les murs nus deviennent lisses, et un bord d'ombre, qui
    dépasse le grain, reste net."""
    noyau = np.array([1.0, 4.0, 6.0, 4.0, 1.0]) / 16.0
    img = img.copy()

    def autour(t, dx, dy):
        """Les vingt-cinq voisins de chaque point, à dx et dy d'écart, et leur poids."""
        h, w = t.shape[:2]
        q = np.pad(t, ((2 * dy, 2 * dy), (2 * dx, 2 * dx), (0, 0)), "edge")
        for j in (range(5) if dy else (2,)):
            for i in (range(5) if dx else (2,)):
                yield (noyau[j] if dy else 1.0) * (noyau[i] if dx else 1.0), q[j * dy:j * dy + h, i * dx:i * dx + w]

    for x, y, w, h in coins.values():
        if max(w, h) < 4:
            continue
        m, v = img[y:y + h, x:x + w], (grain[y:y + h, x:x + w] ** 2)[..., None]
        for pas in (1, 2):                                       # une seule mesure par point : on la lisse d'abord
            dx, dy = (pas if w > 2 * pas else 0), (pas if h > 2 * pas else 0)
            if dx or dy:
                v = sum(k * q for k, q in autour(v, dx, dy))
        for pas in (1, 2, 4, 8):
            dx, dy = (pas if w > 3 * pas else 0), (pas if h > 3 * pas else 0)
            if not dx and not dy:
                break
            t = np.concatenate([m, v], 2)
            clarte = m @ [0.3, 0.6, 0.1]
            somme, poids, reste = np.zeros_like(m), np.zeros((h, w)), np.zeros((h, w))
            for k, q in autour(t, dx, dy):
                g = k * np.exp(-((q[..., :3] @ [0.3, 0.6, 0.1] - clarte) ** 2) / (2 * tolere * tolere * (v[..., 0] + q[..., 3]) + 1e-12))
                somme += q[..., :3] * g[..., None]
                poids += g
                reste += q[..., 3] * g * g
            m, v = somme / poids[..., None], (reste / poids ** 2)[..., None]
        img[y - 1:y + h + 1, x - 1:x + w + 1] = np.pad(m, ((1, 1), (1, 1), (0, 0)), "edge")
    return img


def _cuire_sommets(o, genre, nb):
    res = np.zeros((nb, 3))
    if o is None:
        return res
    _choisir(o)
    m = o.data
    if "cuit" not in m.color_attributes:
        m.color_attributes.new("cuit", "FLOAT_COLOR", "POINT")
    m.color_attributes.active_color = m.color_attributes["cuit"]
    if genre == "AO":
        bpy.ops.object.bake(type="AO", target="VERTEX_COLORS")
    else:
        bpy.ops.object.bake(type="DIFFUSE", pass_filter={"DIRECT", "INDIRECT"}, target="VERTEX_COLORS")
    u = o_utiles[o.name]
    tab = np.empty(len(u) * 4, "f4")
    m.color_attributes["cuit"].data.foreach_get("color", tab)
    res[u] = tab.reshape(-1, 4)[:, :3]
    return res


def _adoucir(img, coins, ecart=0.055):
    """Efface le grain du calcul, morceau par morceau. Chaque point prend la moyenne de ses voisins qui lui ressemblent, de
    plus en plus loin : les aplats deviennent lisses, les bords des ombres restent nets."""
    img = img.copy()
    for x, y, w, h in coins.values():
        m = img[y:y + h, x:x + w]
        if max(w, h) >= 5:
            q = np.pad(m, ((1, 1), (1, 1), (0, 0)), "edge")
            autour = np.median(np.stack([q[1 + j:1 + j + h, 1 + i:1 + i + w] for j in (-1, 0, 1) for i in (-1, 0, 1)]), 0)
            m = np.where(np.abs(m - autour).max(2, keepdims=True) > 1.5 * ecart, autour, m)       # les points égarés
            for pas in (1, 2, 4):
                dx, dy = (pas if w > 2 * pas else 0), (pas if h > 2 * pas else 0)                 # une moulure se lisse en long
                if not dx and not dy:
                    break
                q = np.pad(m, ((dy, dy), (dx, dx), (0, 0)), "edge")
                somme, poids = np.zeros_like(m), np.zeros((h, w, 1))
                for j, i, k in [(j, i, (2.0 - abs(j)) * (2.0 - abs(i))) for j in (-1, 0, 1) for i in (-1, 0, 1)]:
                    v = q[dy + j * dy:dy + j * dy + h, dx + i * dx:dx + i * dx + w]
                    g = k * np.exp(-(((v - m) ** 2).sum(2, keepdims=True)) / (2 * ecart * ecart))
                    somme += v * g
                    poids += g
                m = somme / poids
        img[y - 1:y + h + 1, x - 1:x + w + 1] = np.pad(m, ((1, 1), (1, 1), (0, 0)), "edge")
    return img


def _ecrire_png(chemin, img):
    import zlib
    import struct
    t = np.round(np.clip(img, 0, 1) * 255).astype("u1")
    h, w = t.shape[:2]
    # Filtre « Sub » : bien plus petit sur des dégradés.
    d = t.copy()
    d[:, 1:] = t[:, 1:] - t[:, :-1]
    brut = np.concatenate([np.ones((h, 1), "u1"), d.reshape(h, -1)], 1).tobytes()
    bloc = lambda n, x: struct.pack(">I", len(x)) + n + x + struct.pack(">I", zlib.crc32(n + x))
    with open(chemin, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + bloc(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) + bloc(b"IDAT", zlib.compress(brut, 9)) + bloc(b"IEND", b""))
