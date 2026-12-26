"""Le terrain du jeu : une grille d'altitudes tous les cinq mètres, de la Doutre à Mûrs-Érigné.

Utilisation :  python3 fabriquer_terrain.py mnt.npz angers_centre.json sud.bin reseau.json dossier_brut_sud terrain.npz
  mnt.npz        : les altitudes relevées par l'IGN (lire_ign.py)
  dossier_brut   : les données d'origine du sud, pour les voies ferrées et les ponts
L'ouest (v56) :  ANGERS_ZONE=ouest python3 fabriquer_terrain.py mnt_ouest.npz,mnt.npz,horizon.npz centre.json ouest.bin,sud.bin
                 reseau.json dossier_brut_ouest terrain.npz ancien_terrain.npz
  refait une fenêtre et l'ajoute à l'ancienne grille, qui reste au millimètre près la même partout où la ville était bâtie.

Le relevé donne le vrai sol, au mètre près. Il faut encore :
  - boucher ce que cachent les bâtiments, la rivière et les ponts ;
  - combler les tranchées que le jeu ne montre pas (le train à l'est de la gare, les trémies) ;
  - donner aux rues une pente régulière et à peine de dévers, et une seule hauteur là où deux routes se
    croisaient l'une au-dessus de l'autre : dans le jeu, elles se croisent de plain-pied ;
  - mettre la gare et ses quais de niveau, et baisser les berges naturelles vers l'eau.
Le zéro du jeu est le niveau de l'eau, à ZERO mètres au-dessus de la mer.
"""
import json
import math
import os
import sys
import time

import numpy as np
import shapely
from rasterio.features import rasterize
from rasterio.transform import Affine
from scipy.ndimage import distance_transform_edt, gaussian_filter, label, map_coordinates, zoom
from scipy.sparse import coo_matrix, diags
from scipy.sparse.linalg import spsolve
from scipy.spatial import cKDTree
from shapely.geometry import LineString, Polygon, box
from shapely.ops import substring, unary_union
from skimage.morphology import reconstruction

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import etendue  # noqa: E402
import monuments_ouest as demeures  # noqa: E402
import plat  # noqa: E402
import rtin  # noqa: E402

# Repère du jeu (voir construire_ville.py).
LON0, LAT0 = -0.5560, 47.4705
MX, MZ = 111320 * math.cos(math.radians(LAT0)), 110950

ZERO = 15.5                   # niveau de l'eau, en mètres au-dessus de la mer
GARE = 40.2                   # la gare, ses quais et ses voies
FIN = 2.5                     # on travaille tous les 2,5 m…
PAS = 5.0                     # … et on rend une grille tous les 5 m
X0, Z0, NX, NZ = etendue.ICI["terrain"]
FONDU = 60.0                  # sur cette largeur, un nouveau terrain rejoint l'ancien
MAXI = {"rue": 0.09, "tram": 0.06, "rail": 0.012, "pieton": 0.45}      # pente permise
PLAGE = 0xEADFC4
TOLERANCE = (0.30, 0.40, 0.70)      # écart permis au relevé : dans les rues, près des maisons, ailleurs
RAIDEUR = {"rue": 8.0, "tram": 12.0, "rail": 60.0, "pieton": 2.0}      # goût pour les pentes régulières
# Une pente régulière de l'un à l'autre, sur cette demi-largeur. La porte de la Ville du château : le relevé ne voit
# pas le sol sous la muraille, et le passait d'un coup du niveau de la rue à celui de la cour, trop raide à pied.
# (d'ici, son niveau, à là, son niveau, demi-largeur) ; sans niveau, celui du relevé.
RAMPES = [((-229.3, 1.6), None, (-239.3, 10.9), None, 5.5)]


def releve(chemins):
    """Le relevé de l'IGN (tuiles Mercator) ramené sur la grille fine : le premier fichier qui connaît l'endroit."""
    res = None
    for chemin in chemins.split(","):
        h = un_releve(chemin)
        res = h if res is None else np.where(np.isnan(res), h, res)
        if not np.isnan(res).any():
            break
    return res


def un_releve(chemin):
    """Un fichier, moyenné sur chaque case ; NaN là où il ne sait rien."""
    d = np.load(chemin)
    g, tx0, ty0, n = d["g"], int(d["tx0"]), int(d["ty0"]), 2 ** int(d["z"])
    xs = X0 + (np.arange(NX * 2) + 0.5) * FIN
    zs = Z0 + (np.arange(NZ * 2) + 0.5) * FIN
    res = np.zeros((len(zs), len(xs)), np.float64)
    for a in (-0.8, 0.0, 0.8):
        for b in (-0.8, 0.0, 0.8):
            x = ((LON0 + (xs + a) / MX) + 180) / 360 * n
            z = (1 - np.arcsinh(np.tan(np.radians(LAT0 - (zs + b) / MZ))) / math.pi) / 2 * n
            u, v = np.meshgrid((x - tx0) * 512 - 0.5, (z - ty0) * 512 - 0.5)
            res += map_coordinates(g, [v, u], order=1, mode="nearest") / 9
            res[(u < -0.5) | (v < -0.5) | (u > g.shape[1] - 0.5) | (v > g.shape[0] - 0.5)] = np.nan
    return res


T = Affine(FIN, 0, X0, 0, FIN, Z0)


def masque(formes, touche=False):
    formes = [(g, 1) for g in formes if not g.is_empty]
    if not formes:
        return np.zeros((NZ * 2, NX * 2), bool)
    return rasterize(formes, out_shape=(NZ * 2, NX * 2), transform=T, all_touched=touche, dtype="uint8") > 0


def lire_a(h, x, z):
    return map_coordinates(h, [(np.asarray(z, float) - Z0) / FIN - 0.5, (np.asarray(x, float) - X0) / FIN - 0.5], order=1, mode="nearest")


def combler(v, ok):
    """Remplit les trous de proche en proche, par moyennes de plus en plus larges."""
    vs, ws = [np.where(ok, v, 0.0)], [ok.astype(float)]
    while min(vs[-1].shape) > 4:
        bord = ((0, vs[-1].shape[0] % 2), (0, vs[-1].shape[1] % 2))
        a, w = np.pad(vs[-1], bord, mode="edge"), np.pad(ws[-1], bord, mode="edge")
        s = a[::2, ::2] + a[1::2, ::2] + a[::2, 1::2] + a[1::2, 1::2]
        p = w[::2, ::2] + w[1::2, ::2] + w[::2, 1::2] + w[1::2, 1::2]
        k = np.minimum(p, 1.0) / np.maximum(p, 1e-9)
        vs.append(s * k)
        ws.append(np.minimum(p, 1.0))
    r = vs[-1] / np.maximum(ws[-1], 1e-9)
    for a, w in list(zip(vs, ws))[-2::-1]:
        r = a + (1 - w) * zoom(r, 2, order=1, grid_mode=True, mode="nearest")[:a.shape[0], :a.shape[1]]
    return r


class Reseau:
    """Tout ce qui se suit à pied, en voiture ou sur des rails, un point tous les cinq mètres."""

    def __init__(self):
        self.x, self.z, self.sorte, self.ligne = [], [], [], []
        self.aretes, self.noms = [], {}

    def point(self, x, z, sorte, ligne, nom=None):
        if nom is not None and nom in self.noms:
            return self.noms[nom]
        self.x.append(x)
        self.z.append(z)
        self.sorte.append(sorte)
        self.ligne.append(ligne)
        if nom is not None:
            self.noms[nom] = len(self.x) - 1
        return len(self.x) - 1

    def ajouter(self, coords, sorte, bouts=None):
        l = LineString(coords)
        if l.length < 0.5:
            return
        n = max(1, round(l.length / PAS))
        if bouts is None:
            bouts = [(sorte, round(p[0], 1), round(p[1], 1)) for p in (coords[0], coords[-1])]
        no = len(self.aretes)
        avant = None
        for k in range(n + 1):
            p = l.interpolate(k / n, normalized=True)
            i = self.point(p.x, p.y, sorte, no, bouts[0] if k == 0 else (bouts[1] if k == n else None))
            if avant is not None and i != avant:
                self.aretes.append((avant, i, l.length / n, sorte))
            avant = i

    def resoudre(self, sol, sur):
        """Les hauteurs qui suivent le sol au plus près, sans cassure ni pente trop raide."""
        x, z = np.array(self.x), np.array(self.z)
        n = len(x)
        d = lire_a(sol, x, z)
        poids = np.where(lire_a(sur.astype(float), x, z) > 0.7, 1.0, 0.004)
        a = np.array([e[:2] for e in self.aretes])
        l = np.array([e[2] for e in self.aretes])
        maxi = np.array([MAXI[e[3]] for e in self.aretes])
        # Courbure : aux points qui ont juste deux voisins.
        voisins = [[] for _ in range(n)]
        for i, j in a:
            voisins[i].append(j)
            voisins[j].append(i)
        c = np.array([(i, v[0], v[1], RAIDEUR[self.sorte[i]]) for i, v in enumerate(voisins) if len(v) == 2 and v[0] != v[1]])
        m, ci = len(c), c[:, :3].astype(int)
        rang = np.arange(m)
        B = coo_matrix((np.concatenate([np.full(m, -2.0), np.ones(2 * m)]), (np.tile(rang, 3), np.concatenate([ci[:, 0], ci[:, 1], ci[:, 2]]))), shape=(m, n)).tocsr()
        # Deux lignes qui se touchent sont à la même hauteur.
        arbre = cKDTree(np.column_stack([x, z]))
        paires = arbre.query_pairs(3.6, output_type="ndarray")
        ligne = np.array(self.ligne)
        paires = paires[ligne[paires[:, 0]] != ligne[paires[:, 1]]]
        k = len(paires)
        C = coo_matrix((np.concatenate([np.ones(k), -np.ones(k)]), (np.tile(np.arange(k), 2), np.concatenate([paires[:, 0], paires[:, 1]]))), shape=(k, n)).tocsr()
        A = diags(poids) + B.T @ diags(c[:, 3]) @ B + 1.5 * (C.T @ C)
        e = len(a)
        G = coo_matrix((np.concatenate([-np.ones(e), np.ones(e)]), (np.tile(np.arange(e), 2), np.concatenate([a[:, 0], a[:, 1]]))), shape=(e, n)).tocsr()
        h = spsolve((A + diags(np.full(n, 1e-6))).tocsc(), poids * d)
        serre, vers = np.zeros(e), np.zeros(e)
        for tour in range(40):
            pente = G @ h
            trop = np.abs(pente) > maxi * l * 1.02
            if not trop.any():
                break
            serre = np.where(trop, np.maximum(serre * 2.0, 4.0), serre)
            vers = np.where(serre > 0, np.clip(pente, -maxi * l, maxi * l), 0.0)
            h = spsolve((A + G.T @ diags(serre) @ G + diags(np.full(n, 1e-6))).tocsc(), poids * d + G.T @ (serre * vers))
        pente = np.abs(G @ h) / l
        for s in MAXI:
            q = np.array([v[3] == s for v in self.aretes])
            if q.any():
                print("  %-7s %6d m, pente médiane %.1f %%, 99e %.1f %%, maxi %.1f %% ; écart au relevé : 99e %.1f m" % (
                    s, l[q].sum(), 100 * np.median(pente[q]), 100 * np.percentile(pente[q], 99), 100 * pente[q].max(),
                    np.percentile(np.abs((h - d)[np.unique(a[q])][poids[np.unique(a[q])] > 0.5]), 99)))
        return x, z, h


def etaler(x, z, h, sigma):
    """La hauteur de la ligne la plus proche, sans dévers : chaque point porte sa hauteur autour de lui."""
    haut, large = NZ * 2, NX * 2
    u, v = (x - X0) / FIN - 0.5, (z - Z0) / FIN - 0.5
    i0, j0 = np.floor(u).astype(int), np.floor(v).astype(int)
    num, den = np.zeros(haut * large), np.zeros(haut * large)
    for dj in (0, 1):
        for di in (0, 1):
            i, j = i0 + di, j0 + dj
            w = np.where(di, u - i0, 1 - u + i0) * np.where(dj, v - j0, 1 - v + j0)
            q = (i >= 0) & (i < large) & (j >= 0) & (j < haut)
            c = (j * large + i)[q]
            num += np.bincount(c, (w * h)[q], haut * large)
            den += np.bincount(c, w[q], haut * large)
    num, den = (gaussian_filter(a.reshape(haut, large), sigma / FIN, truncate=6.0) for a in (num, den))
    return num / np.maximum(den, 1e-300), den > 1e-9


def doux(a, b, v):
    t = np.clip((v - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def aux_sommets(a, comment):
    """Une valeur par sommet de la grille de cinq mètres, tirée des quatre cases fines qui l'entourent."""
    p = np.pad(a, 1, mode="edge")
    return comment(np.stack([p[0:-1:2, 0:-1:2], p[1::2, 0:-1:2], p[0:-1:2, 1::2], p[1::2, 1::2]]), axis=0)


def ponts_du_brut(dossier):
    """Les voies ferrées, et les passages l'un au-dessus de l'autre : [ligne, sorte de voie]."""
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
    import fabriquer_sud
    rails, passages = [], []
    zone = box(X0, Z0, X0 + NX * PAS, Z0 + NZ * PAS)
    for o in fabriquer_sud.charger(dossier)["segments"]:
        g = o["g"]
        if not g.intersects(zone) or g.geom_type != "LineString":
            continue
        tunnel = False
        for d in (o.get("road_flags") or []) + (o.get("rail_flags") or []):
            v = d.get("values") or []
            if "is_bridge" in v or "is_tunnel" in v:
                a, b = d.get("between") or (0, 1)
                s = substring(g, (a or 0) * g.length, (1 if b is None else b) * g.length)
                if s.length > 1 and o.get("class") not in ("footway", "steps", "path", "pedestrian", "cycleway", "service"):
                    passages.append((s, o["subtype"], o.get("class"), "is_tunnel" in v))
                tunnel = tunnel or "is_tunnel" in v
        if o["subtype"] == "rail" and o.get("class") == "standard_gauge" and not tunnel:
            rails.append(g)
    return rails, passages


def raccorder(G, tol, ancien):
    """La fenêtre G posée dans la grille entière, autour de l'ancien terrain : (grille, tolérances).

    Là où la ville était bâtie, l'ancienne grille est déjà ramenée sur ses triangles : la garder telle quelle, sans tolérance,
    rend le même sol au millimètre près. Tout près, le nouveau terrain rattrape l'écart qui les sépare."""
    x0, z0, nx, nz = etendue.TERRAIN_ENTIER
    vieux = ancien["h"].astype(np.float64)
    a, b = int(round((float(ancien["x0"]) - x0) / PAS)), int(round((float(ancien["z0"]) - z0) / PAS))
    i, j = int(round((X0 - x0) / PAS)), int(round((Z0 - z0) / PAS))
    tout, seuils = np.full((nz + 1, nx + 1), np.nan), np.full((nz + 1, nx + 1), 1e9)
    x, z = np.meshgrid(x0 + np.arange(nx + 1) * PAS, z0 + np.arange(nz + 1) * PAS)
    # Le sud commence sur une ligne de la grille ; le bord du centre tombe entre deux, que l'on garde toutes les deux.
    bati = ((x >= etendue.X0) & (z >= etendue.Z0)) | ((x >= etendue.CENTRE.bounds[0] - PAS) & (z <= etendue.Z0))
    tout[b:b + vieux.shape[0], a:a + vieux.shape[1]] = vieux
    ici = (slice(j, j + G.shape[0]), slice(i, i + G.shape[1]))
    gele = bati[ici]
    dist, (v, u) = distance_transform_edt(~gele, return_indices=True)
    ecart = (tout[ici] - G)[v, u]
    print("  écart au raccord :", " ".join("%.2f" % q for q in np.percentile(np.abs(ecart[(dist == 1)]), (50, 90, 99, 100))), "m (médiane, 90e, 99e, maxi)")
    tout[ici] = np.where(gele, tout[ici], G + ecart * (1 - doux(0.0, FONDU, dist * PAS)))
    seuils[ici] = tol
    seuils[bati] = 1e-3
    # Hors de tout, personne ne va : le sol y prolonge le plus proche.
    trou = np.isnan(tout)
    v, u = distance_transform_edt(trou, return_distances=False, return_indices=True)
    return tout[v, u], seuils


def main():
    mnt, centre, sud, reseau, brut, sortie = sys.argv[1:7]
    t0 = time.time()
    dire = lambda *a: print("%5.1f s " % (time.time() - t0), *a, flush=True)
    ville = plat.lire_centre(centre)
    prismes = [(p[0], p[1], p[2], p[3], plat.polygone(p[4])) for p in ville["prismes"]]
    pietons = [l for l in ville["lignes"]["pieton"]]
    vu = box(X0, Z0, X0 + NX * PAS, Z0 + NZ * PAS)
    for quartiers in (plat.Sud(f) for f in sud.split(",")):
        for cle in quartiers.table["carres"]:
            if not etendue.boite_du_carre(*(int(v) for v in cle.split("_"))).intersects(vu):
                continue
            q = quartiers.lire("carres", cle)
            prismes += [(p[0], p[1], p[2], p[3], plat.polygone(p[4])) for p in q["prismes"]]
            pietons += q.get("lignes", {}).get("pieton", [])
    dire("formes", len(prismes))
    sols = [p for p in prismes if p[0] == "s"]
    bati = masque([p[4].buffer(0.8) for p in prismes if p[0] == "b" and p[2] <= 0.3 and p[3] > 2.4 and p[4].area > 14 and p[4].area / max(p[4].length, 1) > 0.8])
    eau_v = [p[4] for p in prismes if p[0] == "e"]
    eau = masque(eau_v, True)
    m_rue = masque([p[4] for p in sols if p[1] in (0x707688, 0x7C8292)])
    m_pied = masque([p[4] for p in sols if p[1] in plat.PIETON | plat.PAVE])
    m_tram = masque([p[4] for p in sols if p[1] == 0x8A8F9C])
    m_rail = masque([p[4] for p in sols if p[1] in plat.BALLAST])
    # Une plage descend doucement dans l'eau (à l'ouest ; les grèves de la Loire, au sud, gardent leur sol).
    m_sable = masque([p[4] for p in sols if p[1] == PLAGE] if etendue.ZONE != "sud" else [])
    d_sable = distance_transform_edt(~m_sable) * FIN if m_sable.any() else np.full(eau.shape, 1e9)
    tabliers = [p[4] for p in prismes if p[1] == plat.TABLIER]
    m_pont = masque([g.buffer(4) for g in tabliers], True)
    D = releve(mnt)
    dire("relevé", D.shape, round(D.min(), 1), round(D.max(), 1))
    rails, passages = ponts_du_brut(brut)
    # Là où le relevé ne dit pas ce que le jeu montre.
    etages = [s for s, sorte, classe, tunnel in passages if s.intersection(unary_union([g for g in eau_v if g.distance(s) < 1] or [Polygon()])).length < 0.05 * s.length]
    dire("passages l'un sur l'autre", len(etages))
    tranchee = Polygon([(142, 634), (792, 540), (792, 600), (142, 676)])
    trous = masque([s.buffer(14) for s in etages] + [tranchee.buffer(5)])
    sur = ~(bati | (gaussian_filter(eau.astype(float), 1) > 0.08)) & ~m_pont & ~trous
    F = combler(D, sur)
    F = np.where(sur, F, gaussian_filter(F, 3))
    # Petites cuvettes fermées : fosses de chantier, trémies, caves à ciel ouvert.
    g = gaussian_filter(F, 0.8)
    graine = g.copy()
    graine[1:-1, 1:-1] = g.max()
    creux = reconstruction(graine, g, method="erosion") - g
    lab, n = label(creux > 1.0)
    aires = np.bincount(lab.ravel()) * FIN * FIN
    petit = aires < 15000
    petit[0] = False
    F = np.where(petit[lab], F + creux, F)
    dire("cuvettes comblées", int(petit.sum()))
    if "--garder" in sys.argv:
        np.savez("etapes.npz", D=D, F=F, sur=sur, bati=bati, trous=trous)

    # --- Rues, rails et chemins -------------------------------------------------------------
    r = Reseau()
    donnees = json.load(open(reseau, encoding="utf-8"))
    for q in donnees["rues"]:
        r.ajouter(list(zip(q[9::2], q[10::2])), "rue", [("rue", q[0]), ("rue", q[1])])
    for q in donnees["tram"]:
        r.ajouter(list(zip(q["points"][0::2], q["points"][1::2])), "tram")
    montres = unary_union([p[4].buffer(1.5) for p in sols if p[1] in plat.BALLAST])
    for g_ in plat.traits(unary_union(rails).intersection(montres)):
        if g_.length > 12:
            r.ajouter(list(g_.coords), "rail")
    for l in pietons:
        r.ajouter(list(zip(l[0::2], l[1::2])), "pieton")
    dire("points", len(r.x), "arêtes", len(r.aretes))
    x, z, h = r.resoudre(F, sur)
    dire("rues réglées")
    sorte = np.array(r.sorte)
    H = gaussian_filter(F, 0.8)
    roulant = np.isin(sorte, ("rue", "tram", "rail"))
    for qui, mask, sigma, pres, loin in ((sorte == "pieton", m_pied, 3.0, 1.5, 7.0), (roulant, m_rue | m_tram | m_rail | m_pont, 3.5, 2.6, 11.0)):
        E, connu = etaler(x[qui], z[qui], h[qui], sigma)
        # Une ligne ne compte que près d'elle : une place garde sa propre forme.
        i, j = np.floor((x[qui] - X0) / FIN).astype(int), np.floor((z[qui] - Z0) / FIN).astype(int)
        axe = np.zeros(H.shape, bool)
        dedans = (i >= 0) & (i < NX * 2) & (j >= 0) & (j < NZ * 2)
        axe[j[dedans], i[dedans]] = True
        d_axe = distance_transform_edt(~axe) * FIN
        d_mask = distance_transform_edt(~mask) * FIN if mask.any() else np.full(H.shape, 1e9)
        alpha = (1 - doux(pres, loin, d_mask)) * (1 - doux(12.0, 20.0, d_axe)) * connu
        H = H + (np.where(connu, E, 0.0) - H) * alpha
    dire("rues posées")

    # --- La gare, de niveau -----------------------------------------------------------------
    q = ville["gare"]
    # Le jeu arrête les voies aux heurtoirs : la suite, vers l'est, est sous une pelouse.
    fin = max(h_[0] for h_ in q["heurtoirs"]) + 2.0
    voies = unary_union([LineString(list(zip(v[0::2], v[1::2]))).buffer(3.2) for v in q["voies"]]).intersection(box(-2000, 500, fin, 900))
    quais = unary_union([Polygon(list(zip(v[0::2], v[1::2]))).buffer(0) for v in q["quais"]]).intersection(box(-2000, 500, fin + 8, 900))
    f, fq = q["facade"], q["facade_quais"]
    batiment = Polygon([f[0], f[1], fq[1], fq[0]]).buffer(0)
    niveau = unary_union([voies, quais, batiment.buffer(3), Polygon([f[0], f[1], (f[1][0] - 3, f[1][1] - 24), (f[0][0] - 3, f[0][1] - 24)])]).buffer(6).buffer(-3)
    dist = distance_transform_edt(~masque([niveau])) * FIN
    H = H + (GARE - H) * (1 - doux(1.0, 9.0, dist))
    dire("gare de niveau")

    H = np.maximum(H - ZERO, 0.0)

    # --- L'eau et ses berges ----------------------------------------------------------------
    tenu = distance_transform_edt(~(masque([p[4] for p in prismes if p[0] == "b"], True) | m_rue | m_pied | m_tram | m_rail | m_pont)) * FIN
    eaux = []
    for g_ in sorted(plat.morceaux(unary_union([e.buffer(0.4) for e in eau_v])), key=lambda g: -g.area):
        x0, z0, x1, z1 = g_.bounds
        i0, i1 = max(int((x0 - X0 - 90) / FIN), 0), min(int((x1 - X0 + 90) / FIN) + 1, NX * 2)
        j0, j1 = max(int((z0 - Z0 - 90) / FIN), 0), min(int((z1 - Z0 + 90) / FIN) + 1, NZ * 2)
        if i1 - i0 < 2 or j1 - j0 < 2 or not g_.intersects(vu):
            continue                                     # hors de la fenêtre
        dedans = rasterize([(g_, 1)], out_shape=(j1 - j0, i1 - i0), transform=Affine(FIN, 0, X0 + i0 * FIN, 0, FIN, Z0 + j0 * FIN), all_touched=True, dtype="uint8") > 0
        d_eau = distance_transform_edt(~dedans) * FIN
        ici = H[j0:j1, i0:i1]
        anneau = (d_eau > 2) & (d_eau < 9)
        # Les rivières sont au niveau zéro ; un étang ou un bassin, juste sous le sol qui l'entoure.
        n_eau = 0.0 if g_.area > 100000 else max(float(np.percentile(ici[anneau], 8)) - (0.5 if g_.area > 400 else 0.25), 0.0)
        eaux.append([round(float(v), 2) for v in g_.representative_point().coords[0]] + [round(g_.area), round(n_eau, 2)])
        libre = doux(3.0, 11.0, tenu[j0:j1, i0:i1])
        H[j0:j1, i0:i1] = ici + np.minimum(n_eau + 0.35 + 0.22 * d_eau + 0.05 * np.maximum(d_eau - 12, 0) ** 2 - ici, 0.0) * libre
        loin = d_sable[j0:j1, i0:i1]
        plage = np.where(dedans, 1 - doux(18.0, 30.0, loin), 1 - doux(2.0, 12.0, loin))
        if n_eau == 0.0 and (loin[dedans] < 3).any():
            ici = H[j0:j1, i0:i1]
            fond = -0.09 * np.minimum(distance_transform_edt(dedans) * FIN, 7.0)
            H[j0:j1, i0:i1] = ici + (np.where(dedans, fond, np.minimum(ici, 0.02 + 0.075 * d_eau)) - ici) * plage
    if etendue.ZONE != "sud":
        # Les prairies de la Baumette sont plus basses que la rivière : l'hiver, elle y passe.
        H = np.where(eau, H, np.maximum(H, 0.3 * doux(2.0, 12.0, d_sable)))
    dire("eaux", len(eaux), [e for e in eaux if e[2] > 3000])
    # --- La grille de cinq mètres, puis ses triangles ---------------------------------------
    G = aux_sommets(H, np.mean)
    d_rue = aux_sommets(distance_transform_edt(~(m_rue | m_pied | m_tram | m_rail | m_pont)) * FIN, np.min)
    d_bati = aux_sommets(distance_transform_edt(~bati) * FIN, np.min)
    d_terre = aux_sommets(distance_transform_edt(eau) * FIN, np.min)
    # Loin des rues, les bosses de quelques décimètres ne valent pas leurs triangles ; un talus, si.
    for _ in range(2):
        doux_ = gaussian_filter(G, 1.0)
        G = G + (doux_ - G) * (1 - doux(0.4, 1.1, np.abs(G - doux_))) * doux(2, 9, d_rue)
    tol = np.where(d_rue < 8, TOLERANCE[0], np.where(d_bati < 10, TOLERANCE[1], TOLERANCE[2]))
    tol = np.where(d_terre > 8, 20.0, tol)
    tol = np.where(aux_sommets(d_sable, np.min) < 16, 0.05, tol)
    gx, gz = np.meshgrid(X0 + np.arange(G.shape[1]) * PAS, Z0 + np.arange(G.shape[0]) * PAS)
    # Les terrasses des trois maisons du roi, relevées au laser : trop étroites pour survivre aux lissages.
    fixe = np.zeros(G.shape, bool)
    for contour, niveau in demeures.TERRASSES if etendue.ZONE == "ouest" else []:
        dessus = shapely.contains_xy(Polygon(contour).buffer(0.6), gx, gz)
        G, fixe = np.where(dessus, niveau, G), fixe | dessus
    if fixe.any():
        tol = np.where(distance_transform_edt(~fixe) * PAS < 12, 0.05, tol)
    for a, ha, b, hb, large in RAMPES + (demeures.PENTES if etendue.ZONE == "ouest" else []):
        if ha is None:
            ha, hb = map_coordinates(G, [[(q[1] - Z0) / PAS for q in (a, b)], [(q[0] - X0) / PAS for q in (a, b)]], order=1)
        long = math.dist(a, b)
        vx, vz = (b[0] - a[0]) / long, (b[1] - a[1]) / long
        u, v = (gx - a[0]) * vx + (gz - a[1]) * vz, np.abs((gz - a[1]) * vx - (gx - a[0]) * vz)
        G = G + (ha + (hb - ha) * np.clip(u / long, 0, 1) - G) * np.where((u >= 0) & (u <= long), 1 - doux(large, large + 4.0, v), 0.0)
        tol = np.where((v < large + 4) & (u > -6) & (u < long + 6), 0.05, tol)
        dire("rampe", round(float(ha), 1), "à", round(float(hb), 1), "sur", round(long, 1), "m")
    x0, z0 = X0, Z0
    if etendue.ZONE == "sud":
        G, tri = rtin.simplifier(np.round(G * 64) / 64, tol)
    else:
        ancien = np.load(sys.argv[7])
        G, tri = rtin.simplifier(*raccorder(np.round(G * 64) / 64, tol, ancien))
        x0, z0 = etendue.TERRAIN_ENTIER[:2]
        eaux += ancien["eaux"].tolist()
    dire("grille", G.shape, round(float(G.min()), 2), round(float(G.max()), 2), "triangles", len(tri))
    np.savez(sortie, h=G.astype(np.float32), tri=tri.astype(np.int16), fin=H.astype(np.float32), eaux=np.array(eaux), x0=x0, z0=z0, pas=PAS, zero=ZERO)


if __name__ == "__main__":
    main()
