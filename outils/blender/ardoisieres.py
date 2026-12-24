"""Les Fonds : une ardoisière à la mesure des vraies, au pied des puits de l'Hermitage, à Trélazé.

La grande chambre a la taille de celles que l'on a creusées là : quarante mètres sur quatre-vingts, cent mètres du fond à la
voûte. Les mineurs taillaient en descendant, par gradins ; quand les pompes se sont tues, l'eau est montée. Le reste (la ligne
de draisine, les gens, la vieille dame du fond) est inventé : outils/dessous/SOURCES.md.

Repère d'une salle : x vers le fond, y vers le haut, z vers la droite ; l'entrée est en (0, 0, 0)."""
import math

import numpy as np

from atelier import *  # noqa: F401,F403
from atelier import _grille, _unit
from meubles import *  # noqa: F401,F403
from galeries import *  # noqa: F401,F403
from galeries import C_SCHISTE
import galeries
import reseau
import souterrains
from souterrains import durs, bouche, chaine, lampe_tempete

ARDOISE, SOL_ARDOISE, FENDUE = range(45, 48)          # à la suite des matières de galeries.py (shaders/dessous.gdshaderinc)

C_ARDOISE = 0x5A6E94
TEINTES = [0x50658E, 0x5C739C, 0x687EA8, 0x4A5C84, 0x5E6E92, 0x567796, 0x6A76A2]
C_PIN, C_VIEUX_PIN, C_CORDE, C_CRAIE = 0x9C8468, 0x786552, 0xBFA67C, 0xF2F0E6

# --- La grande chambre : ses mesures. Le jeu les lit aussi (scripts/fonds.gd). ---------------------------------------------------
LONG, LAC, PLAGE = 80.0, -42.0, -41.2
NAISSANCE, CLEF = 24.0, 58.0
PUITS = (56.0, 0.0, 3.7)                              # l'ouverture de la voûte : x, z, rayon
PILIER = (48.0, -2.0, 3.35)                           # le pilier d'Edmond : x, z, rayon en haut
FOND = 66.0                                           # où commencent les gradins


def demi(x):
    """La demi-largeur de la chambre : aucune n'est droite."""
    return 19.0 + 1.5 * math.sin(0.09 * x + 0.8) + 0.7 * math.sin(0.23 * x + 2.0)


# --- Tailler la roche ----------------------------------------------------------------------------------------------------------------

def decouper(a, b, c, d, taille, rng):
    """Coupe un rectangle en deux, puis en deux, jusqu'à des pans de la taille voulue ici."""
    lu, lv = b - a, d - c
    mu, mv = taille((a + b) / 2, (c + d) / 2)
    if lu < mu * 2.6 and lv < mv * 2.6 and rng.random() < 0.20:            # ici, le carrier a eu de la chance : un grand pan d'un coup
        return [(a, b, c, d)]
    if lu > mu * 1.45 or (lu > mu * 0.8 and rng.random() < 0.30 and lu > lv * 0.30):
        k = a + lu * rng.uniform(0.36, 0.64)
        return decouper(a, k, c, d, taille, rng) + decouper(k, b, c, d, taille, rng)
    if lv > mv * 1.45 or (lv > mv * 0.8 and rng.random() < 0.30):
        k = c + lv * rng.uniform(0.36, 0.64)
        return decouper(a, b, c, k, taille, rng) + decouper(a, b, k, d, taille, rng)
    return [(a, b, c, d)]


def paroi(at, f, u, v, taille, saillie, graine=0, finesse=0.28, courbe=4.0, sauf=None, dur=True, teintes=TEINTES, style=ARDOISE, dos=0.35, calme=None):
    """Une paroi d'ardoise, taillée par pans : de grandes plaques, chacune à sa profondeur, un peu penchées comme le fil de la
    pierre. `f(u, v)` donne un point de la surface ; du × dv regarde vers le vide. `taille(u, v)` et `saillie(u, v)` : la plus
    grande plaque et la plus forte avancée à cet endroit. `sauf(a, b, c, d)` : vrai pour les pans que l'on ne taille pas ;
    `calme(a, b, c, d)` : de combien, au plus, un pan peut avancer là où l'on passe."""
    rng = np.random.RandomState(1000 + graine)
    pans = decouper(*u, *v, taille, rng)

    def place(uu, vv):
        uu, vv = np.atleast_1d(np.asarray(uu, float)), np.atleast_1d(np.asarray(vv, float))
        p = np.array([f(a, b) for a, b in zip(uu, vv)], float)
        e = 0.02
        du = np.array([f(a + e, b) for a, b in zip(uu, vv)], float) - np.array([f(a - e, b) for a, b in zip(uu, vv)], float)
        dv = np.array([f(a, b + e) for a, b in zip(uu, vv)], float) - np.array([f(a, b - e) for a, b in zip(uu, vv)], float)
        return p, _unit(np.cross(du, dv))

    F = dict(p=[], n=[], c=[], uv=[], t=[], l=[])
    C = dict(p=[], n=[], c=[], uv=[], t=[])
    nf = nc = 0
    for k, (a, b, c, d) in enumerate(pans):
        if sauf and sauf(a, b, c, d):
            continue
        force = saillie((a + b) / 2, (c + d) / 2)
        if calme:
            force = min(force, calme(a, b, c, d))
        avance = force * rng.choice([0.0, 0.12, 0.25, 0.42, 0.62, 0.85, 1.0], p=[0.14, 0.18, 0.2, 0.18, 0.14, 0.10, 0.06])
        pu, pv = rng.normal(0, 0.020), rng.normal(0.012, 0.018)
        teinte = mele(teintes[rng.randint(len(teintes))], teintes[rng.randint(len(teintes))], rng.random() * 0.5)
        teinte = teinte * rng.uniform(0.92, 1.06)
        nu, nv = max(1, int(math.ceil((b - a) / courbe))), max(1, int(math.ceil((d - c) / courbe)))
        s, t = np.meshgrid(np.linspace(a, b, nu + 1), np.linspace(c, d, nv + 1))
        haut = lambda x, y: np.maximum(avance + pu * (x - (a + b) / 2) * min(force, 1.0) + pv * (y - (c + d) / 2) * min(force, 1.0), -0.05)
        q, m = place(s.ravel(), t.ravel())
        p = q + m * haut(s.ravel(), t.ravel())[:, None]
        g = p.reshape(nv + 1, nu + 1, 3)
        dec = np.array([rng.uniform(0, 40.0), rng.uniform(0, 40.0)])
        # La face : des carreaux plats, chacun sa normale.
        for j in range(nv):
            for i in range(nu):
                c4 = np.array([g[j, i], g[j, i + 1], g[j + 1, i + 1], g[j + 1, i]])
                n = _unit(np.cross(c4[2] - c4[0], c4[3] - c4[1]))
                lu = np.array([s[j, i], s[j, i + 1], s[j + 1, i + 1], s[j + 1, i]])
                lv = np.array([t[j, i], t[j, i + 1], t[j + 1, i + 1], t[j + 1, i]])
                F["p"].append(c4)
                F["n"].append(np.tile(n, (4, 1)))
                F["c"].append(np.tile(teinte, (4, 1)))
                F["uv"].append(np.stack([lu + dec[0], lv + dec[1]], 1))
                F["l"].append(np.stack([lu - u[0], lv - v[0]], 1) * finesse)
                F["t"].append(np.array([[0, 1, 2], [0, 2, 3]]) + nf)
                nf += 4
        # Les tranches : jusque dans la roche, derrière.
        for (us, vs, sens) in ((np.linspace(a, b, nu + 1), np.full(nu + 1, c), -1), (np.linspace(a, b, nu + 1), np.full(nu + 1, d), 1),
                               (np.full(nv + 1, a), np.linspace(c, d, nv + 1), 1), (np.full(nv + 1, b), np.linspace(c, d, nv + 1), -1)):
            q, m = place(us, vs)
            av = q + m * haut(us, vs)[:, None]
            ar = q - m * dos
            for i in range(len(us) - 1):
                c4 = np.array([av[i], av[i + 1], ar[i + 1], ar[i]])
                if sens < 0:
                    c4 = c4[::-1]
                n = np.cross(c4[2] - c4[0], c4[3] - c4[1])
                if np.linalg.norm(n) < 1e-7:
                    continue
                n = _unit(n)
                long = np.linalg.norm(av[i + 1] - av[i])
                prof = np.linalg.norm(av[i] - ar[i])
                w = np.array([(0, 0), (long, 0), (long, prof), (0, prof)])
                if sens < 0:
                    w = w[::-1]
                C["p"].append(c4)
                C["n"].append(np.tile(n, (4, 1)))
                C["c"].append(np.tile(teinte * 0.94, (4, 1)))
                C["uv"].append(w + dec)
                C["t"].append(np.array([[0, 1, 2], [0, 2, 3]]) + nc)
                nc += 4
    un = lambda k: np.concatenate(k)
    carte = ((u[1] - u[0]) * finesse, (v[1] - v[0]) * finesse, un(F["l"]))
    at.lot(un(F["p"]), un(F["n"]), un(F["t"]), un(F["c"]), un(F["uv"]), style, carte)
    at.lots[-1]["dur"] = dur
    at.lot(un(C["p"]), un(C["n"]), un(C["t"]), un(C["c"]), un(C["uv"]), style)
    at.lots[-1]["dur"] = dur


def rampe(at, bas, haut, large):
    """Ce que foulent les pieds là où il y a une marche : une pente que l'on ne voit pas, d'un bout à l'autre."""
    if at.fantome:
        return
    b, o = at.repere
    bas, haut = np.array(bas, float), np.array(haut, float)
    cote = _unit(np.cross(haut - bas, (0.0, 1.0, 0.0))) * large / 2
    q = [b @ p + o for p in (bas - cote, bas + cote, haut + cote, haut - cote)]
    at.sol += [np.array([q[0], q[1], q[2]]), np.array([q[0], q[2], q[3]])]


def ligne_brisee(pts):
    """Une fonction de la distance le long d'une ligne brisée (x, z), et sa longueur."""
    p = np.array(pts, float)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])

    def f(d):
        k = int(np.clip(np.searchsorted(s, d) - 1, 0, len(p) - 2))
        t = (d - s[k]) / max(s[k + 1] - s[k], 1e-6)
        return p[k] + (p[k + 1] - p[k]) * t
    return f, float(s[-1])


def dessus(at, contour, y, coul=C_ARDOISE, style=SOL_ARDOISE, dur=True, trous=()):
    """Un sol plat, au contour quelconque : [(x, z), …]."""
    n = len(at.lots)
    at.poly([(z, x) for x, z in contour], (0, y, 0), (0, 0, 1), (1, 0, 0), coul, style, trous=[[(z, x) for x, z in t] for t in trous])
    at.lots[n]["dur"] = dur


def portail(at, x, sens, z0, z1, y0, h, milieu, sorte, coul=C_ARDOISE):
    """Le pan de mur plat où débouche une galerie, et son cadre de chêne."""
    pts = [(z0, 0.0), (z0, h), (z1, h), (z1, 0.0)] + bouche(sorte, milieu)[::-1]
    with durs(at):
        at.poly([(-sens * z, y) for z, y in pts], (x, y0, 0), (0, 0, -sens), (0, 1, 0), coul, ARDOISE)


# --- Le bois des mineurs -----------------------------------------------------------------------------------------------------------------

def rondin(at, a, b, r=0.09, coul=C_VIEUX_PIN, segs=7):
    at.tube([a, b], r, coul, segs, BOIS)


def cadre_de_mine(at, d, h, k, r=0.105):
    """Deux montants qui s'écartent du pied, un chapeau, et les planches coincées derrière."""
    teinte = mele(C_PIN, C_VIEUX_PIN, alea(k * 3.1))
    for m in (-1, 1):
        rondin(at, (0, -0.02, m * d), (0, h - 0.02, m * (d - 0.20)), r, teinte)
    rondin(at, (0, h, -(d - 0.02)), (0, h, d - 0.02), r * 1.08, mele(teinte, C_VIEUX_PIN, 0.4))
    for m in (-1, 1):                                                   # les jambes de force
        rondin(at, (0, h - 0.52, m * (d - 0.17)), (0, h - 0.04, m * (d - 0.66)), r * 0.62, teinte, 6)


def garde_corps(at, a, b, pas=2.2, h=0.95, corde=True, solide=True):
    """Des piquets et deux cordes. On passe par-dessus si l'on y tient vraiment."""
    a, b = np.array(a, float), np.array(b, float)
    d = b - a
    long = float(np.linalg.norm(d))
    n = max(1, int(round(long / pas)))
    q = [a + d * k / n for k in range(n + 1)]
    for p in q:
        at.boite(p + [0, h / 2 - 0.05, 0], (0.075, h + 0.1, 0.075), C_VIEUX_PIN, style=BOIS, biseau=0.0)
    if corde:
        for y in (0.46, h - 0.06):
            pts = []
            for p0, p1 in zip(q[:-1], q[1:]):
                pts += [p0 + (p1 - p0) * t + np.array([0, y - 0.09 * 4 * t * (1 - t), 0]) for t in (0.0, 0.25, 0.5, 0.75)]
            at.tube(pts + [q[-1] + np.array([0, y, 0])], 0.016, C_CORDE, 5, TISSU, bouts=False)
    if solide:
        m = (a + b) / 2
        at.solide((m[0], m[1] + h / 2, m[2]), (math.hypot(d[0], d[2]), h + abs(d[1]), 0.06), -math.atan2(d[2], d[0]))


def lanterne_de_mur(at, p, n, force=60.0, perso=0.0, portee=9.0, coul=0xFFBE70, grosse=1.0, bras=0.45):
    """Une lanterne au bout d'une potence. `n` : la direction du vide, à plat."""
    p, n = np.array(p, float), _unit(np.array([n[0], 0.0, n[1]], float))
    q = p + n * bras * grosse
    at.tube([p - n * 0.05, p + n * bras * grosse, q + np.array([0, -0.08 * grosse, 0])], 0.02 * grosse, FER, 5, METAL, bouts=False)
    verre(at, q + np.array([0, -0.30 * grosse, 0]), grosse)
    at.lampe(q + np.array([0, -0.24 * grosse, 0]) + n * 0.12, force, coul, 0.07 * grosse, perso=perso, portee=portee)


def verre(at, p, g=1.0):
    """Le verre chaud d'une lampe de mineur, entre son chapeau et son socle."""
    at.tour(p, [(0.0, 0.0), (0.075 * g, 0.0), (0.075 * g, 0.03 * g), (0.05 * g, 0.045 * g)], 0x3A3E48, 9, METAL)
    at.tour(p + np.array([0, 0.045 * g, 0]), [(0.050 * g, 0.0), (0.066 * g, 0.05 * g), (0.050 * g, 0.13 * g)], 0xFFE2A8, 9, LUMIERE)
    at.lots[-1]["ombre"] = False
    at.tour(p + np.array([0, 0.175 * g, 0]), [(0.052 * g, 0.0), (0.080 * g, 0.01 * g), (0.03 * g, 0.075 * g), (0.0, 0.08 * g)], 0x3A3E48, 9, METAL)


def halo(at, ou, taille):
    """Autour d'une lampe, l'air humide s'allume (shaders/lueur.gdshader) : de loin, on ne voit que cela."""
    if not at.fantome:
        b, o = at.repere
        at.fiche.setdefault("halos", []).append([round(float(k), 2) for k in b @ np.array(ou, float) + o] + [taille])


def echelle_de_bois(at, bas, haut, large=0.42):
    a, b = np.array(bas, float), np.array(haut, float)
    d = _unit(b - a)
    cote = _unit(np.cross(d, [0, 1, 0]) if abs(d[1]) < 0.999 else np.array([0, 0, 1.0])) * large / 2
    if np.linalg.norm(cote) < 0.01:
        cote = np.array([0, 0, large / 2])
    for m in (-1, 1):
        at.tube([a + cote * m, b + cote * m], 0.032, C_PIN, 5, BOIS)
    n = int(np.linalg.norm(b - a) / 0.32)
    for k in range(1, n):
        p = a + (b - a) * k / n
        at.tube([p - cote, p + cote], 0.018, C_PIN, 4, BOIS, bouts=False)


def pile_d_ardoises(at, x, y, z, n=26, l=0.34, p=0.24, angle=0.0, graine=0, debout=False):
    """Une pile comme on les compte : toutes pareilles, et pas une droite."""
    e = 0.011
    with at.ici((x, y, z), angle):
        for k in range(n):
            c = mele(TEINTES[int(alea(graine + k * 1.7) * 7) % 7], 0x8A97B0, 0.25 * alea(k * 2.9 + graine))
            dx, dz, da = (alea(graine + k * 3.3) - 0.5) * 0.03, (alea(graine + k * 5.1) - 0.5) * 0.03, (alea(graine + k * 7.7) - 0.5) * 0.10
            if debout:
                at.boite((k * (e + 0.004), l / 2, dz), (e, l, p), c, style=FENDUE, biseau=0.0)
            else:
                at.boite((dx, e * (k + 0.5), dz), (l, e, p), c, da, FENDUE, biseau=0.0, sans="" if k in (0, n - 1) else "y")


def eclats(at, x, z, rayon, n, y=0.0, graine=0, taille=0.16):
    """Les chutes des fendeurs : des éclats plats, en tas."""
    rng = np.random.RandomState(graine + 77)
    for k in range(n):
        a, r = rng.uniform(0, math.tau), rayon * math.sqrt(rng.random())
        h = max(0.0, 1.0 - r / rayon) * rayon * 0.30
        t = taille * rng.uniform(0.6, 1.5)
        b = rot((1, 0, 0), rng.normal(0, 0.35)) @ rot((0, 0, 1), rng.normal(0, 0.35)) @ rot_y(rng.uniform(0, math.tau))
        at.boite((x + r * math.cos(a), y + h * rng.uniform(0.3, 1.0) + 0.012, z + r * math.sin(a)), (t, 0.016, t * rng.uniform(0.5, 0.9)),
                 TEINTES[rng.randint(7)], style=FENDUE, biseau=0.0, base=b)


# --- La galerie de mine ---------------------------------------------------------------------------------------------------------------------

def mine(at, lig, t0, t1):
    """Trois mètres sur quatre, comme les vraies : de l'ardoise à vif, des cadres de pin tous les deux mètres et demi, une voie de
    soixante, et une lampe de loin en loin."""
    d, h1, h2 = lig.demi, lig.h1, lig.h2
    prof = [(-d, -0.12), (-d, 0.5), (-d, 1.1), (-d, h1)] + arc(d, h1, h2, 10)[1:-1] + [(d, h1), (d, 1.1), (d, 0.5), (d, -0.12)]
    balayer(at, lig, t0, t1, prof, C_ARDOISE, ARDOISE, pas=0.75, bosses=(0.20, 1.25))
    balayer(at, lig, t0, t1, [(d + 0.2, 0.0), (d * 0.5, 0.0), (0, 0), (-d * 0.5, 0.0), (-d - 0.2, 0.0)], 0x5C6578, SOL_ARDOISE, pas=1.2)
    if lig.nom != "g_vieux":                                            # là-bas, on n'a jamais roulé
        la_voie(at, lig, t0, t1)
    for k, t in le_long(lig, t0, t1, 2.6, 1.3, 0.5):
        with en(at, lig, t):
            cadre_de_mine(at, d - 0.10, h1 + 0.92, k)
    for k, t in le_long(lig, t0, t1, 2.6, 2.6, 1.6):                    # les planches du ciel, entre deux cadres
        with en(at, lig, t):
            for j in range(4):
                if alea(k * 5.3 + j) < 0.72:
                    z = -0.72 + 0.48 * j + 0.08 * (alea(k + j * 3.7) - 0.5)
                    at.boite((0, h1 + 1.02, z), (2.75, 0.035, 0.20), mele(C_PIN, C_VIEUX_PIN, alea(k * 2.1 + j)), (alea(k * 7.7 + j) - 0.5) * 0.05, PLANCHE, biseau=0.0)
    for k, t in le_long(lig, t0, t1, 10.4, 3.9, 1.0):
        m = 1 if k % 2 else -1
        with en(at, lig, t):
            lanterne_de_mur(at, (0, h1 + 0.40, m * (d - 0.30)), (0, -m), 34.0, 0.9, 8.0, bras=0.22)
    anneaux_de_cable(at, lig, t0, t1, -(d - 0.16), h1 + 0.12, 0x2C303A, pas=2.6)
    for k, t in le_long(lig, t0, t1, 7.8, 2.0, 1.0):
        m = 1 if (k * 5) % 3 else -1
        with en(at, lig, t):
            eclats(at, 0, m * (d - 0.30), 0.42, 9, graine=k)


def la_voie(at, lig, t0, t1, ecart=0.30):
    """Les rails, et leurs traverses à moitié avalées par la poussière."""
    for m in (-1, 1):
        balayer(at, lig, t0, t1, [(m * ecart + 0.030, 0.0), (m * ecart + 0.026, 0.065), (m * ecart - 0.026, 0.065), (m * ecart - 0.030, 0.0)], 0x8E7A6C, ROUILLE, lisse=False, carte=False)
    for k, t in le_long(lig, t0, t1, 0.65, 0.3, 0.1):
        with en(at, lig, t):
            at.boite((0, 0.012, 0), (0.16, 0.035, 0.98 + 0.1 * alea(k)), mele(C_VIEUX_PIN, 0x5A4A40, alea(k * 1.9)), (alea(k * 4.1) - 0.5) * 0.08, PLANCHE, biseau=0.0)


galeries.GALERIES["mine"] = mine


# --- La grande chambre ----------------------------------------------------------------------------------------------------------------------------

BORD = [(13.4, 22.0), (13.4, 16.6), (13.9, 14.2), (14.6, 10.4), (14.2, 6.0), (15.4, 2.4), (14.8, -2.6), (15.6, -6.2), (13.9, -10.2), (13.2, -14.6), (13.2, -22.0)]
CHEMIN = (36.0, 3.8)                                  # le sentier de gauche : jusqu'où il va, et sa largeur
VOLEES = (16.3, 14.2)                                 # l'escalier du fond : le milieu des volées qui descendent, puis des autres


def chambre(at):
    petit = lambda x, y: x < 21 and -6 < y < 9
    # Les deux longs murs et la voûte, d'un seul tenant : on suit la coupe, du lac de gauche au lac de droite.
    M = math.hypot(NAISSANCE - LAC, 1.6)
    n = 160
    an = np.linspace(0, math.pi, n + 1)
    arcs = np.concatenate([[0], np.cumsum(np.hypot(np.diff(-17.4 * np.cos(an)), np.diff((CLEF - NAISSANCE) * np.sin(an))))])
    A = float(arcs[-1])

    def f(u, v):
        w = demi(u)
        if v <= M:
            k = v / M
            return u, LAC + (NAISSANCE - LAC) * k, -(w - 1.6 * k)
        if v >= M + A:
            k = (2 * M + A - v) / M
            return u, LAC + (NAISSANCE - LAC) * k, w - 1.6 * k
        a = np.interp(v - M, arcs, an)
        return u, NAISSANCE + (CLEF - NAISSANCE) * math.sin(a), -(w - 1.6) * math.cos(a)

    def taille(u, v):
        x, y, z = f(u, v)
        return (1.9, 4.6) if petit(x, y) else ((4.2, 7.5) if y > NAISSANCE else (3.4, 15.0))

    def saillie(u, v):
        x, y, z = f(u, v)
        if petit(x, y):
            return 0.40
        return 1.9 if y < NAISSANCE else 1.5

    def calme(a, b, c, d):
        """Le long du sentier et derrière l'escalier, un grand pan qui avance couperait le chemin."""
        (_, y0, z), (_, y1, _) = f((a + b) / 2, c), f((a + b) / 2, d)
        bas, haut = min(y0, y1), max(y0, y1)
        if z < 0 and 11.0 < b and a < CHEMIN[0] + 1.5 and bas < 3.6 and haut > -0.6:
            return 0.26
        return 0.40 if z > 0 and a < 36.0 and bas < 3.6 else 9.0

    def sauf(a, b, c, d):
        (x, y, z), (x2, y2, z2) = f((a + b) / 2, (c + d) / 2), f(b, d)
        if x < 11.5 and max(y, y2) < -1.0:
            return True                                                 # derrière la terrasse
        if b > FOND + 3 and max(y, y2) < LAC + 6:
            return True                                                 # derrière les gradins
        return math.hypot(x - PUITS[0], z - PUITS[1]) < 4.2 and y > 50
    paroi(at, f, (0.0, LONG), (0.0, 2 * M + A), taille, saillie, 1, 0.26, sauf=sauf, calme=calme)

    # Le mur de l'entrée, au-dessus de la terrasse ; celui du bout, au-dessus des gradins.
    g = lambda u, v: (0.0, v, 21.0 - u)
    t2 = lambda u, v: (2.0, 4.0) if v < 9 else (3.8, 13.0)
    s2 = lambda u, v: (0.05 if 25.4 < u < 40.0 else 0.30) if v < 9 else 1.4         # rien ne dépasse derrière la grande ardoise
    paroi(at, g, (0.0, 16.6), (0.0, 58.0), t2, s2, 2, 0.30)
    paroi(at, g, (25.4, 42.0), (0.0, 58.0), t2, s2, 3, 0.30)
    paroi(at, g, (16.6, 25.4), (5.4, 58.0), t2, s2, 4, 0.30)
    portail(at, 0.0, 1, -4.4, 4.4, 0.0, 5.4, 0.0, "mine")
    paroi(at, lambda u, v: (LONG, v, -21.0 + u), (0.0, 42.0), (-26.0, 58.0), lambda u, v: (4.0, 13.0), lambda u, v: 1.8, 5, 0.26)

    la_terrasse(at)
    l_atelier(at)
    le_pilier(at)
    les_gradins(at)
    le_puits_du_jour(at)
    l_escalier_du_fond(at)
    les_lampes_au_loin(at)

    # Le lac renvoie sa couleur sur la pierre : il est là pour la lumière, le jeu le dessine lui-même (scripts/lac.gd).
    avant, at.fantome = at.fantome, True
    at.rect((0, LAC + 0.02, -22), (0, 0, 44), (LONG, 0, 0), 0x3FC0B4, UNI, carte=True)
    at.fantome = avant
    if not at.fantome:
        at.fiche["lac"] = round(LAC + at.repere[1][1], 3)
        # Son bord, vu d'en haut : ce que l'eau touche.
        gauche = [(x, -demi(x)) for x in np.linspace(13.6, FOND, 14)]
        droite = [(x, demi(x)) for x in np.linspace(FOND, 13.6, 14)]
        b, o = at.repere
        at.fiche["rive"] = [[round(float(k), 2) for k in (b @ np.array([x, 0, z]) + o)[[0, 2]]] for x, z in gauche + droite]


def la_terrasse(at):
    """La corniche où l'on travaille, quarante-deux mètres au-dessus de l'eau."""
    contour = BORD + [(-0.35, -22.0), (-0.35, 22.0)]
    dessus(at, contour, 0.0)
    fb, long = ligne_brisee(BORD)
    paroi(at, lambda u, v: (fb(u)[0], v, fb(u)[1]), (0.0, long), (LAC, 0.0), lambda u, v: (1.8, 3.0) if v > -6 else (3.6, 14.0), lambda u, v: 0.22 if v > -3 else 1.3, 6, 0.30)
    # Le sentier de gauche, taillé dans la paroi, jusqu'à la chaire de l'Écho.
    x1, large = CHEMIN
    bord = [(x, -demi(x) + large + 0.25 * math.sin(x * 1.3)) for x in np.linspace(12.6, x1, 13)]
    dessus(at, bord + [(x1, -demi(x1) - 1.0), (12.6, -demi(12.6) - 1.0)], 0.0)
    fc, lc = ligne_brisee(bord)
    paroi(at, lambda u, v: (fc(u)[0], v, fc(u)[1]), (0.0, lc), (-2.6, 0.0), lambda u, v: (3.2, 1.6), lambda u, v: 0.20, 7, 0.5)
    with durs(at):
        at.poly([(x, z) for x, z in bord] + [(x1, -demi(x1) - 1.0), (12.6, -demi(12.6) - 1.0)], (0, -2.6, 0), (1, 0, 0), (0, 0, 1), 0x4E586E, ARDOISE)
        z0, z1 = -demi(x1) - 1.0, bord[-1][1]
        at.rect((x1, -2.6, z1), (0, 0, z0 - z1), (0, 2.6, 0), C_ARDOISE, ARDOISE)
    # Les cordes au bord du vide. On les laisse ouvertes devant le fil, le treuil et l'escalier.
    q = [(p[0] - 0.30, 0.0, p[1]) for p in BORD[1:-1]]
    for a, b in (((q[1][0] - 0.05, 0.0, VOLEES[0] - 1.05), q[1]), (q[1], q[2])):
        garde_corps(at, a, b)
    garde_corps(at, (14.0, 0, 7.0), (15.0, 0, 2.4))
    garde_corps(at, (15.0, 0, 2.4), (14.6, 0, -1.6))
    garde_corps(at, (15.1, 0, -5.4), (13.6, 0, -10.0))
    garde_corps(at, (13.6, 0, -10.0), (13.2, 0, bord[0][1] - 0.3))
    for a, b in zip(bord[1:-1:2], bord[3::2]):
        garde_corps(at, (a[0], 0, a[1] - 0.25), (b[0], 0, b[1] - 0.25))


class Droite:
    """Un bout de galerie tout droit, pour les gens pressés : le même usage que galeries.Ligne."""

    def __init__(self, long, sorte="mine", x0=0.0, z=0.0, y=0.0, sens=1.0, boucle=False):
        self.nom, self.long, self.sorte = "droite", long, sorte
        self.demi, self.h1, self.h2, self.cunette, self.fond = reseau.SORTES[sorte]
        self.r0 = self.r1 = 0.0
        self.s = np.linspace(0, long, max(2, int(long / 1.5)))
        self.depart, self.d = np.array([x0, y, z], float), np.array([sens, 0.0, 0.0])
        self.boucle = self.depart if boucle else None

    def ou(self, t):
        t = np.atleast_1d(np.asarray(t, float))
        return self.depart + self.d * t[:, None]

    def vers(self, t):
        return np.tile(self.d, (len(np.atleast_1d(np.asarray(t, float))), 1))

    def droite(self, t):
        d = self.vers(t)
        return np.stack([-d[:, 2], np.zeros(len(d)), d[:, 0]], -1)

    repere = Ligne.repere
    rangs = Ligne.rangs


def berline(at, x, z, angle=0.0, graine=0, pleine=True):
    """Le wagonnet des mineurs, et ce qu'il transporte."""
    with at.ici((x, 0, z), angle):
        for sx in (-1, 1):
            for sz in (-1, 1):
                at.tour((sx * 0.42, 0.20, sz * 0.30), [(0.0, -0.035), (0.135, -0.035), (0.135, 0.02), (0.165, 0.02), (0.165, 0.035), (0.0, 0.035)], 0x4A4E58, 14, METAL, base=rot((1, 0, 0), math.pi / 2 * sz))
        at.boite((0, 0.30, 0), (1.30, 0.10, 0.50), 0x5E4A3E, style=ROUILLE)
        bas, haut = [(-0.52, -0.30), (0.52, -0.30), (0.52, 0.30), (-0.52, 0.30)], [(-0.72, -0.47), (0.72, -0.47), (0.72, 0.47), (-0.72, 0.47)]
        for k in range(4):
            j = (k + 1) % 4
            for a, b, sens in ((bas, haut, 1), (bas, haut, -1)):
                q = np.array([(a[k][0], 0.36, a[k][1]), (a[j][0], 0.36, a[j][1]), (b[j][0], 0.98, b[j][1]), (b[k][0], 0.98, b[k][1])])
                n = _unit(np.cross(q[1] - q[0], q[3] - q[0])) * sens
                at.lot(q - n * 0.012 * (sens < 0), np.tile(n, (4, 1)), [[0, 1, 2], [0, 2, 3]] if sens > 0 else [[0, 2, 1], [0, 3, 2]], 0x7A5A48, [(0, 0), (1.2, 0), (1.3, 0.62), (0, 0.62)], ROUILLE)
        for k in range(4):
            j = (k + 1) % 4
            at.tube([(haut[k][0], 0.98, haut[k][1]), (haut[j][0], 0.98, haut[j][1])], 0.022, 0x4A4E58, 5, METAL)
        if pleine:
            at.rect((-0.68, 0.90, -0.43), (0, 0, 0.86), (1.36, 0, 0), 0x4A5872, ARDOISE, carte=False)
            rng = np.random.RandomState(graine)
            for k in range(34):
                b = rot((1, 0, 0), rng.normal(0, 0.4)) @ rot((0, 0, 1), rng.normal(0, 0.4)) @ rot_y(rng.uniform(0, 6))
                u, w = rng.uniform(-0.58, 0.58), rng.uniform(-0.34, 0.34)
                at.boite((u, 0.95 + 0.16 * (1 - abs(u) / 0.6) * rng.random(), w), (0.30 * rng.uniform(0.5, 1.2), 0.03 + 0.05 * rng.random(), 0.24), TEINTES[rng.randint(7)], style=FENDUE, biseau=0.0, base=b)
        at.solide((0, 0.5, 0), (1.44, 1.0, 0.94))


def tue_vent(at, x, z, angle, graine=0):
    """Une claie de paille appuyée sur deux perches : au fond comme en haut, le fendeur s'abrite derrière."""
    with at.ici((x, 0, z), angle):
        l, h, e = 2.1, 1.9, 0.08
        b = rot((1, 0, 0), -0.34)
        with at.ici((0, 0, 0), base=b):
            at.boite((0, h / 2, 0), (l, h, e), 0xA8935E, style=UNI, biseau=0.0)
            for k in range(34):                                          # la paille, brin à brin sur les bords
                u = -l / 2 + l * (k + 0.5) / 34
                t = alea(k * 3.3 + graine)
                at.boite((u, h + 0.05 * t, 0.0), (0.05, 0.12 + 0.12 * t, 0.05), mele(0xC4B07A, 0x97814F, alea(k + graine)), style=UNI, biseau=0.0)
                for j in range(3):
                    t = alea(k * 5.9 + j * 2.3 + graine)
                    at.boite((u + 0.02 * j, h * (0.18 + 0.32 * j) + 0.06 * t, 0.045 + 0.006 * j), (0.030, 0.62, 0.012), mele(0xCDBA84, 0x8E784A, t), style=UNI, biseau=0.0, base=rot((0, 0, 1), (t - 0.5) * 0.14))
            for y in (0.35, 0.95, 1.55):
                rondin(at, (-l / 2 - 0.05, y, 0.05), (l / 2 + 0.05, y, 0.05), 0.025, C_CORDE, 5)
        for m in (-1, 1):
            rondin(at, (m * 0.8, 0.0, -1.35), (m * 0.8, h * 0.86, -0.56), 0.035, C_VIEUX_PIN, 5)
        at.solide((0, 0.9, -0.30), (l, 1.8, 0.75))


def treuil(at, x, z, angle):
    """Le treuil de Blondine : un tambour, deux manivelles, et tout le fil qui n'est pas dehors."""
    with at.ici((x, 0, z), angle):
        for m in (-1, 1):
            rondin(at, (-0.55, 0, m * 0.55), (0, 1.05, m * 0.55), 0.07, C_VIEUX_PIN)
            rondin(at, (0.55, 0, m * 0.55), (0, 1.05, m * 0.55), 0.07, C_VIEUX_PIN)
            at.tour((0, 0.98, m * 0.40), [(0.0, -0.02), (0.42, -0.02), (0.42, 0.02), (0.0, 0.02)], 0x9A4A3A, 18, METAL, base=rot((1, 0, 0), math.pi / 2))
            at.tube([(0, 0.98, m * 0.55), (0, 0.98, m * 0.80), (0.30, 0.80, m * 0.80), (0.30, 0.80, m * 1.02)], 0.022, 0x5A6070, 6, METAL)
            at.boite((0, 0.05, m * 0.55), (1.4, 0.10, 0.14), C_VIEUX_PIN, style=BOIS)
        at.tube([(0, 0.98, -0.6), (0, 0.98, 0.6)], 0.035, 0x5A6070, 7, METAL)
        for k in range(14):
            at.tour((0, 0.98, -0.34 + 0.052 * k), [(0.20, -0.026), (0.235 + 0.03 * alea(k), 0.0), (0.20, 0.026)], 0x9AA2B0, 14, METAL, base=rot((1, 0, 0), math.pi / 2))
        at.solide((0, 0.6, 0), (1.3, 1.2, 1.3))


def panneau(at, x, y, z, angle, l, h, lignes, coul=0x86664A, pied=True):
    """Un écriteau peint à la main sur deux planches."""
    with at.ici((x, 0, z), angle):
        for k in range(2):
            at.boite((0.02 * k, y + h * (k - 0.5) / 2, 0), (l + 0.06 * k, h / 2 - 0.015, 0.045), mele(coul, C_VIEUX_PIN, 0.4 * k), 0.0, PLANCHE, biseau=0.0)
        if pied:
            for m in (-1, 1):
                at.boite((m * l * 0.36, (y + h / 2) / 2, -0.05), (0.075, y + h / 2, 0.06), C_VIEUX_PIN, style=BOIS, biseau=0.0)
            at.solide((0, y / 2, 0), (l, y + h, 0.14))
        for texte, dy, taille, coul_t in lignes:
            at.ecriteau(texte, (0, y + dy, 0.030), 0.0, taille, coul_t)


def l_atelier(at):
    """Ce qu'il y a sur la corniche : la grande ardoise et sa compteuse, les fendeurs et leurs claies, le fil, le treuil."""
    # La grande ardoise : ce que chacun doit, depuis toujours. Le jeu écrit dessus (scripts/fonds.gd).
    y0, y1, z0, z1 = 0.85, 6.05, -14.2, -6.4
    with durs(at):
        at.boite((0.62, (y0 + y1) / 2, (z0 + z1) / 2), (0.16, y1 - y0, z1 - z0), 0x2B3446, style=UNI, biseau=0.0)
    for y in (y0 - 0.10, y1 + 0.10):
        at.boite((0.67, y, (z0 + z1) / 2), (0.24, 0.24, z1 - z0 + 0.5), C_PIN, style=BOIS)
    for z in (z0 - 0.10, z1 + 0.10):
        at.boite((0.67, (y0 + y1) / 2, z), (0.24, y1 - y0 + 0.4, 0.24), C_PIN, style=BOIS)
        at.boite((0.67, 0.40, z), (0.20, 0.80, 0.20), C_VIEUX_PIN, style=BOIS)
    at.boite((0.84, y0 - 0.02, (z0 + z1) / 2), (0.22, 0.05, z1 - z0), C_PIN, style=BOIS)
    for k in range(9):                                                    # les craies, et l'éponge que l'on ne prête pas
        at.boite((0.86, y0 + 0.02, z0 + 0.8 + 0.31 * k + 0.1 * alea(k)), (0.03, 0.03, 0.12), (0xF4F2EA, 0xF2D9A0, 0xE8B4B4, 0xF4F2EA)[k % 4], 0.6 * alea(k * 3), biseau=0.0)
    at.boite((0.86, y0 + 0.05, z1 - 1.0), (0.12, 0.09, 0.22), 0xD8B45A, style=TISSU)
    echelle_de_bois(at, (1.95, 0, z1 - 1.0), (0.80, y1 + 0.35, z1 - 1.0), 0.5)
    if not at.fantome:
        b, o = at.repere
        coin = b @ np.array([0.72, y1, z1]) + o
        at.fiche["ardoise"] = [round(float(k), 3) for k in coin] + [round(z1 - z0, 2), round(y1 - y0, 2)]
    # Le pupitre : trois mètres de haut, moins l'échelle. Un boulier, un registre, une lampe.
    with at.ici((3.5, 0, -10.2), math.pi / 2 + 0.25):
        for sx in (-1, 1):
            for sz in (-1, 1):
                at.boite((sx * 0.62, 0.52, sz * 0.28), (0.08, 1.04, 0.08), NOYER, style=BOIS)
        at.boite((0, 0.92, 0), (1.42, 0.24, 0.72), NOYER, style=BOIS)
        with at.ici((0, 1.07, 0), base=rot((1, 0, 0), 0.20)):
            at.boite((0, 0.0, 0), (1.50, 0.04, 0.80), 0x7A5A44, style=BOIS)
            at.boite((-0.16, 0.05, 0.02), (0.62, 0.05, 0.44), 0xF1EAD8, style=UNI)
            at.boite((-0.16, 0.045, 0.02), (0.68, 0.03, 0.48), 0x8E3A3A, style=TISSU)
            for k in range(7):
                at.boite((-0.32, 0.077, -0.14 + 0.05 * k), (0.22 - 0.06 * alea(k), 0.004, 0.012), 0x4A4258, biseau=0.0)
                at.boite((0.02, 0.077, -0.14 + 0.05 * k), (0.22 - 0.09 * alea(k * 3), 0.004, 0.012), 0x4A4258, biseau=0.0)
        with at.ici((0.56, 1.05, -0.05), 0.2):                             # le boulier
            for m in (-1, 1):
                at.boite((m * 0.15, 0.20, 0), (0.025, 0.40, 0.05), C_PIN, style=BOIS, biseau=0.0)
            for r in range(5):
                at.tube([(-0.15, 0.07 + 0.07 * r, 0), (0.15, 0.07 + 0.07 * r, 0)], 0.004, FER, 4, METAL, bouts=False)
                for c in range(6):
                    at.boule((-0.12 + 0.032 * c + (0.05 if c > int(alea(r) * 6) else 0.0), 0.07 + 0.07 * r, 0), 0.016, (0xC8483E, 0xE8B84A, 0x4A7CA8)[r % 3], 7, 5)
        at.solide((0, 0.6, 0), (1.5, 1.2, 0.8))
    tabouret_haut = [(0.0, 0.0), (0.19, 0.0), (0.19, 0.05), (0.0, 0.05)]
    at.tour((2.15, 0.62, -11.4), tabouret_haut, C_PIN, 14, BOIS)
    for k in range(3):
        a = math.tau * k / 3
        at.tube([(2.15 + 0.12 * math.cos(a), 0.62, -11.4 + 0.12 * math.sin(a)), (2.15 + 0.22 * math.cos(a), 0, -11.4 + 0.22 * math.sin(a))], 0.022, C_PIN, 5, BOIS)
    lanterne(at, 5.0, 0.0, -13.2, 40.0)
    point(at, "honorine", (2.45, 0, -9.9), (1, 0, 0.35))
    point(at, "ardoise", (5.4, 0, -8.8), (-1, 0, -0.12))

    # Les fendeurs : trois claies de paille, un billot, des ardoises par milliers.
    tue_vent(at, 3.4, 12.6, math.pi - 0.25, 1)
    tue_vent(at, 5.9, 13.3, math.pi + 0.05, 2)
    tue_vent(at, 8.4, 12.7, math.pi + 0.35, 3)
    tue_vent(at, 2.1, 6.8, math.pi / 2 + 0.2, 4)
    at.tour((5.6, 0, 10.0), [(0.30, 0.0), (0.27, 0.10), (0.26, 0.42), (0.29, 0.50), (0.0, 0.50)], C_VIEUX_PIN, 12, BOIS)
    at.solide((5.6, 0.25, 10.0), (0.5, 0.5, 0.5))
    at.boite((5.6, 0.72, 10.0), (0.12, 0.44, 0.34), 0x56698E, 0.3, FENDUE)
    for k in range(6):                                                    # les blocs qui attendent
        a = 0.35 * k
        at.boite((8.3 + 0.55 * (k % 3), 0.22 + 0.44 * (k // 3), 9.0 - 0.10 * (k % 3)), (0.42, 0.42, 0.62), TEINTES[k % 7], 0.15 * (alea(k) - 0.5), FENDUE)
    at.solide((8.85, 0.45, 8.9), (1.8, 0.9, 0.8))
    for r in range(3):                                                    # les comptes : des rangées droites, un peu
        for c in range(6):
            pile_d_ardoises(at, 2.6 + 0.44 * c, 0.0, 15.2 + 0.36 * r, 18 + int(14 * alea(r * 7 + c)), graine=r * 7 + c)
    at.solide((3.7, 0.18, 15.6), (2.8, 0.36, 1.1))
    for r in range(2):
        for c in range(9):
            pile_d_ardoises(at, 6.3 + 0.30 * c, 0.0, 15.3 + 0.5 * r, 3, 0.34, 0.24, math.pi / 2, r * 11 + c, True)
    eclats(at, 6.6, 9.4, 1.0, 60, graine=3)
    eclats(at, 10.8, 11.5, 1.5, 110, graine=4, taille=0.22)
    eclats(at, 1.6, 10.6, 1.0, 50, graine=5)
    for x, z, a in ((5.05, 9.35, 0.4), (6.25, 10.6, 1.2)):                  # le ciseau et le maillet, qui traînent
        at.tube([(x, 0.03, z), (x + 0.26 * math.cos(a), 0.03, z + 0.26 * math.sin(a))], 0.016, 0x8A93A4, 5, METAL)
    lanterne(at, 7.2, 0.0, 11.6, 46.0)
    lanterne(at, 1.0, 0.0, 3.6, 40.0)
    point(at, "seraphin", (4.75, 0, 10.6), (0.55, 0, -1))
    point(at, "billot", (6.45, 0, 9.55), (-0.9, 0, 0.45))

    # La voie vient jusqu'ici, et une berline pleine attend au bout.
    droite = Droite(11.4)
    la_voie(at, droite, 0.05, 11.4)
    for m in (-1, 1):
        rondin(at, (11.5, 0, m * 0.45), (11.5, 0.85, m * 0.30), 0.08, C_VIEUX_PIN)
    at.boite((11.5, 0.62, 0), (0.16, 0.22, 1.2), C_VIEUX_PIN, style=BOIS)
    at.solide((11.5, 0.45, 0), (0.25, 0.9, 1.2))
    berline(at, 9.9, 0.0, 0.0, 7)
    # Le fil : son treuil, sa borne, et le vide.
    treuil(at, 10.6, -3.9, 0.0)
    h = 0.62
    for m in (-1, 1):
        rondin(at, (14.25, 0, -3.9 + m * 0.62), (14.55, 1.9, -3.9 + m * 0.10), 0.075, C_VIEUX_PIN)
    rondin(at, (14.45, 1.25, -4.35), (14.45, 1.25, -3.45), 0.05, C_VIEUX_PIN)
    for k in range(3):
        at.boite((13.55 + 0.30 * k, 0.10 + 0.20 * k, -3.9), (0.34, 0.06, 0.90), C_PIN, style=PLANCHE, biseau=0.0)
        at.boite((13.55 + 0.30 * k, 0.05 + 0.10 * k, -3.9), (0.08, 0.10 + 0.20 * k, 0.80), C_VIEUX_PIN, style=BOIS, biseau=0.0)
        at.solide((13.55 + 0.30 * k, 0.065 + 0.10 * k, -3.9), (0.34, 0.13 + 0.20 * k, 0.90))
    fin = (PILIER[0] - PILIER[2] + 0.35, h, PILIER[1] - 0.25)
    at.tube([(10.6, 1.1, -3.9), (14.45, h, -3.9)], 0.022, 0xB9C0CC, 6, METAL)
    at.tube([(14.45, h, -3.9), fin, (fin[0] + 0.7, 0.05, fin[2])], 0.026, 0xB9C0CC, 6, METAL)
    rondin(at, (fin[0], 0, fin[2]), (fin[0], 0.85, fin[2]), 0.09, C_VIEUX_PIN)
    panneau(at, 12.2, 1.55, -6.6, math.pi * 0.5 + math.pi - 0.25, 1.5, 0.62, [("LE FIL", 0.13, 60, 0xF6E8C4), ("Une personne à la fois. Zéro par grand vent.", -0.14, 16, 0xE8D8B0)])
    lanterne(at, 12.4, 0.0, -2.3, 40.0)
    point(at, "blondine", (11.9, 0, -2.6), (-0.75, 0, -0.55))
    point(at, "fil", (13.0, 0, -3.9), (1, 0, 0))

    # Le bassicot : une potence au bord du vide. La caisse elle-même monte et descend (scripts/bassicot.gd).
    for m in (-1, 1):
        rondin(at, (12.4, 0, 8.4 + m * 0.9), (13.6, 3.3, 8.4 + m * 0.25), 0.11, C_VIEUX_PIN)
        rondin(at, (13.9, 0, 8.4 + m * 0.9), (13.6, 3.3, 8.4 + m * 0.25), 0.11, C_VIEUX_PIN)
    rondin(at, (11.6, 2.75, 8.4), (16.5, 3.65, 8.4), 0.12, C_VIEUX_PIN)
    rondin(at, (12.6, 1.4, 8.4), (15.2, 3.35, 8.4), 0.07, C_PIN)
    at.tour((16.3, 3.30, 8.4), [(0.0, -0.05), (0.20, -0.05), (0.17, 0.0), (0.20, 0.05), (0.0, 0.05)], 0x5A6070, 14, METAL, base=rot((1, 0, 0), math.pi / 2))
    at.boite((12.0, 0.45, 8.4), (0.9, 0.9, 1.0), 0x59647C, style=FENDUE)                      # le contrepoids
    at.solide((12.0, 0.45, 8.4), (0.9, 0.9, 1.0))
    panneau(at, 11.6, 1.45, 6.3, math.pi * 0.5 + math.pi + 0.3, 1.35, 0.55, [("BASSICOT", 0.11, 52, 0xF6E8C4), ("Quatre blocs, ou un roi", -0.13, 27, 0xE8D8B0)])
    lanterne(at, 12.2, 0.0, 10.4, 40.0)
    point(at, "bassicot", (14.0, 0, 8.4), (1, 0, 0))
    point(at, "bassicot_bas", (15.0, PLAGE, 8.4), (1, 0, 0))

    # La chaire de l'Écho, au bout du sentier : un porte-voix de cuivre pointé sur le vide, et un piquet de grève.
    x, z = CHEMIN[0] - 2.2, -demi(CHEMIN[0] - 2.2) + CHEMIN[1] - 0.5
    with at.ici((x, 0, z)):
        at.boite((0, 0.045, 0), (1.5, 0.09, 1.1), C_VIEUX_PIN, style=PLANCHE, biseau=0.0)
        at.solide((0, 0.045, 0), (1.5, 0.09, 1.1))
        for k in range(3):
            a = math.tau * k / 3 + 0.5
            rondin(at, (0.32 * math.cos(a), 0.09, 0.35 + 0.30 * math.sin(a)), (0, 1.19, 0.35), 0.025, FER, 5)
        at.tour((0, 1.27, 0.10), [(0.045, 0.0), (0.050, 0.10), (0.075, 0.45), (0.13, 0.80), (0.26, 1.08), (0.30, 1.13), (0.27, 1.12), (0.11, 0.80), (0.05, 0.45)], 0xD8A24A, 16, METAL, base=rot((1, 0, 0), math.pi / 2 - 0.12))
        point(at, "chaire", (0, 0.09, -0.35), (0.25, 0, 1))
    panneau(at, x - 2.4, 1.45, -demi(x - 2.4) + 1.02 + 0.62, 0.35, 1.7, 0.62, [("ÉCHO EN GRÈVE", 0.13, 50, 0xF6E8C4), ("Ne répète pas. Ne répète pas.", -0.14, 26, 0xE8D8B0)])
    lanterne(at, x + 1.2, 0.0, z - 1.6, 40.0)


def le_pilier(at):
    """On l'a laissé debout pour porter la voûte. Edmond est monté dessus en 1971, et l'on a retiré l'échelle."""
    x, z, r = PILIER
    n = 9
    ang = [-math.tau * k / n for k in range(n + 1)]
    ray = [1.0 + 0.16 * (alea(k * 3.7) - 0.5) for k in range(n)]
    ray.append(ray[0])
    coin, long = ligne_brisee([(math.cos(a) * r * q, math.sin(a) * r * q) for a, q in zip(ang, ray)])
    evase = lambda v: 1.0 + 0.42 * (min(v, 0.0) / LAC) ** 1.6
    paroi(at, lambda u, v: (x + coin(u % long)[0] * evase(v), v, z + coin(u % long)[1] * evase(v)), (0.0, long), (LAC, 0.0),
          lambda u, v: (1.9, 8.0), lambda u, v: 0.16 if v > -2 else 0.62, 8, 0.45, courbe=6.0)
    dessus(at, [(x + math.cos(a) * r * q, z + math.sin(a) * r * q) for a, q in zip(ang[:-1], ray[:-1])], 0.0)
    la_cabane(at, x, z)


def la_cabane(at, x, z):
    """La hutte d'Edmond : des planches de récupération, un toit d'ardoises dépareillées, un tuyau de poêle."""
    with at.ici((x + 0.55, 0, z - 0.10), 0.18):
        l, p, h = 3.0, 2.5, 1.95
        with durs(at):
            for m in (-1, 1):
                at.rect((-m * l / 2, 0, m * p / 2), (m * l, 0, 0), (0, h, 0), C_VIEUX_PIN, PLANCHE)
            # Le devant, avec le trou de la porte : une couverture y pend, et deux sabots en dépassent.
            at.poly([(-p / 2, 0), (-0.42, 0), (-0.42, 1.52), (0.42, 1.52), (0.42, 0), (p / 2, 0), (p / 2, h), (0, h + 0.85), (-p / 2, h)], (-l / 2, 0, 0), (0, 0, 1), (0, 1, 0), C_VIEUX_PIN, PLANCHE)
            at.poly([(-p / 2, 0), (p / 2, 0), (p / 2, h), (0, h + 0.85), (-p / 2, h)], (l / 2, 0, 0), (0, 0, -1), (0, 1, 0), C_VIEUX_PIN, PLANCHE)
        for m in (-1, 1):                                                # le toit
            a = np.array([-l / 2 - 0.25, h + 0.85, 0.0])
            b = np.array([-l / 2 - 0.25, h - 0.22, m * (p / 2 + 0.32)])
            u = np.array([l + 0.5, 0, 0])
            nn = _unit(np.cross(u, b - a)) * -m
            for r in range(5):
                for c in range(9):
                    q = a + (b - a) * ((r + 0.5) / 5) + u * ((c + 0.5 + 0.5 * (r % 2)) / 9.5)
                    if alea(r * 9.1 + c + m) < 0.06:
                        continue
                    base = np.stack([_unit(u), nn if nn[1] > 0 else -nn, np.cross(_unit(u), nn if nn[1] > 0 else -nn)], 1)
                    at.boite(q + (nn if nn[1] > 0 else -nn) * 0.03, (0.40, 0.022, 0.40), TEINTES[int(alea(r * 3.3 + c * 1.7 + m) * 7) % 7], style=FENDUE, biseau=0.0,
                             base=base @ rot_y((alea(r + c * 2.3) - 0.5) * 0.12))
            at.rect(a if m > 0 else a + u, u * (1 if m > 0 else -1), (b - a), C_VIEUX_PIN, PLANCHE)
            at.rect(a + u if m > 0 else a, u * (-1 if m > 0 else 1), (b - a), 0x5A4636, PLANCHE)
        at.tube([(0.7, h + 0.2, 0.55), (0.7, h + 1.25, 0.55), (0.95, h + 1.42, 0.55)], 0.075, 0x4A4E58, 9, METAL)
        # La fenêtre allumée, sur le côté que l'on voit de la terrasse.
        at.rect((-l / 2 - 0.012, 0.95, 0.62), (0, 0, 0.42), (0, 0.42, 0), 0xFFD48A, LUMIERE, ombre=False)
        for dz in (0.62, 0.83, 1.04):
            at.boite((-l / 2 - 0.02, 1.16, dz), (0.03, 0.46, 0.03), C_PIN, style=BOIS, biseau=0.0)
        at.boite((-l / 2 - 0.02, 1.16, 0.83), (0.03, 0.03, 0.42), C_PIN, style=BOIS, biseau=0.0)
        at.lampe((-l / 2 - 0.45, 1.20, 0.83), 34.0, 0xFFC070, 0.10, perso=0.9, portee=7.0)
        at.rect((-l / 2 + 0.02, 0.02, 0.42), (0, 0, -0.84), (0, 1.5, 0), 0x9A5A48, TISSU)
        at.ecriteau("RONFLER SANS DÉRANGER", (-l / 2 - 0.03, 1.74, 0.0), -math.pi / 2, 26, 0xF6E8C4)
        point(at, "cabane", (-l / 2 - 0.95, 0, 0), (1, 0, 0))
        point(at, "edmond", (-l / 2 - 0.16, 0, 0), (-1, 0, 0))               # ses sabots
    # Là où arrive le fil : une borne, un crochet.
    point(at, "fil_retour", (x - 2.05, 0, z - 0.95), (-1, 0, 0))


def les_gradins(at):
    """On descendait ainsi, marche après marche, chacune de trois mètres : neuf pieds, une « foncée »."""
    bord = [(FOND - 7.0, demi(FOND - 7) - 0.2), (FOND - 6.0, 12.0), (FOND - 5.0, 7.0), (FOND - 6.4, 2.0), (FOND - 5.6, -5.0), (FOND - 6.6, -11.0), (FOND - 5.8, -demi(FOND - 6) + 0.2)]
    dessus(at, bord + [(FOND + 0.4, -demi(FOND) - 0.4), (FOND + 0.4, demi(FOND) + 0.4)], PLAGE, 0x59647C)
    fb, long = ligne_brisee(bord)
    paroi(at, lambda u, v: (fb(u)[0], v, fb(u)[1]), (0.0, long), (LAC, PLAGE), lambda u, v: (2.4, 1.2), lambda u, v: 0.25, 9, 0.6)
    y, x = PLAGE, FOND
    marches = [7.0, 3.0, 3.0, 3.0, 3.0, 3.0]
    for k, h in enumerate(marches):
        prof = 2.5 if k else 2.9
        g = lambda u, v, x=x: (x + 0.5 * math.sin(u * 0.21 + k * 1.7) * (k > 0), v, -21.0 + u)
        if k == 0:
            zb = -4.0                                                      # l'arche du vieux fond
            paroi(at, g, (0.0, 12.8), (y, y + h), lambda u, v: (3.6, 3.0), lambda u, v: 0.5, 10, 0.34)
            paroi(at, g, (21.2, 42.0), (y, y + h), lambda u, v: (3.6, 3.0), lambda u, v: 0.5, 11, 0.34)
            paroi(at, g, (12.8, 21.2), (y + 4.6, y + h), lambda u, v: (3.2, 2.0), lambda u, v: 0.4, 12, 0.34)
            portail(at, x, -1, zb - 4.2, zb + 4.2, y, 4.6, zb, "mine")
        else:
            paroi(at, g, (0.0, 42.0), (y, y + h), lambda u, v: (4.6, 3.4), lambda u, v: 0.7, 13 + k, 0.30)
        y += h
        n = 12
        av = [(x + (0.5 * math.sin((42.0 * i / n) * 0.21 + k * 1.7) if k else 0.0), -21.0 + 42.0 * i / n) for i in range(n + 1)]
        dessus(at, [(p[0], p[1]) for p in av[::-1]] + [(x + prof + 1.4, -21.0), (x + prof + 1.4, 21.0)], y, 0x5C6780)
        if k < len(marches) - 1:
            z = (-9.0, 6.0, -2.0, 11.0, -6.0)[k]
            echelle_de_bois(at, (x + prof - 0.75, y - 0.05, z), (x + prof - 0.02, y + 3.35, z))
        x += prof


def le_puits_du_jour(at):
    """Là où l'on a commencé, tout en haut : une bouche ronde, maçonnée, et le ciel derrière."""
    x, z, r = PUITS
    y = 54.2
    with at.ici((x, 0, z)):
        with durs(at):
            couronne(at, r, [(0.0, y - 0.5), (0.0, y + 13.0)], 0xA79C88, PIERRE, nb=32)
        # La collerette : un anneau de grosses pierres, sous la voûte.
        for k in range(24):
            a0, a1 = math.tau * k / 24, math.tau * (k + 1) / 24
            for r0, r1, y0, y1 in ((r - 0.02, r + 1.1, y - 0.55 - 0.10 * alea(k), y + 1.2), (r + 1.0, r + 4.4, y - 0.15 - 0.15 * alea(k * 3.1), y + 1.6)):
                pt = lambda rr, a, yy: (rr * math.cos(a), yy, rr * math.sin(a))
                q = np.array([pt(r0, a0, y0), pt(r1, a0, y0), pt(r1, a1, y0), pt(r0, a1, y0)])
                teinte = mele(0x8E94A2, 0x6A748C, alea(k * 2.3 + r0))
                at.lot(q, np.tile((0, -1, 0), (4, 1)), [[0, 1, 2], [0, 2, 3]], teinte, [(0, 0), (r1 - r0, 0), (r1 - r0, 1.2), (0, 1.2)], ARDOISE)
                q = np.array([pt(r1, a0, y0), pt(r1, a0, y1), pt(r1, a1, y1), pt(r1, a1, y0)])
                n = np.array([math.cos((a0 + a1) / 2), 0, math.sin((a0 + a1) / 2)])
                at.lot(q, np.tile(n, (4, 1)), [[0, 1, 2], [0, 2, 3]], teinte, [(0, 0), (0, y1 - y0), (1.2, y1 - y0), (1.2, 0)], ARDOISE)
        at.poly([(r * math.cos(math.tau * k / 32), r * math.sin(math.tau * k / 32)) for k in range(32)], (0, y + 13.0, 0), (1, 0, 0), (0, 0, 1), 0xFFFFFF, VITRE, carte=False, ombre=False)
        at.ciel((0, y + 12.6, 0), (0, -1, 0), r * 1.7, r * 1.7, 24000.0, 0xCFE4FF)
    at.soleil((-11.0, -102.0, -3.0), 40.0, 0xFFF0CC, 0.012)


def l_escalier_du_fond(at):
    """Quatre volées de bois contre la paroi, jusqu'au quai : deux cent quarante marches, et l'on a compté."""
    haut, nb = -PLAGE - 0.2, 4
    zs = VOLEES
    x0, x1 = 15.6, 31.6
    y = 0.0
    planche = lambda c, t, k=0.0: at.boite(c, t, mele(C_PIN, C_VIEUX_PIN, alea(k)), style=PLANCHE, biseau=0.0)
    # Le palier du départ, qui prolonge la terrasse.
    planche((14.4, -0.06, zs[0]), (2.6, 0.12, 2.0), 1)
    at.solide((14.4, -0.10, zs[0]), (2.6, 0.20, 2.0))
    for k in range(nb):
        a, b = (x0, x1) if k % 2 == 0 else (x1, x0)
        z = zs[k % 2]
        ya, yb = y, y - haut / nb
        n = 24
        for i in range(n):
            t = (i + 0.5) / n
            planche((a + (b - a) * t, ya + (yb - ya) * (i + 1) / n - 0.025, z), (abs(b - a) / n + 0.05, 0.05, 1.7), k * 30 + i)
        d = np.array([b - a, yb - ya, 0.0])
        for m in (-1, 1):                                              # les limons, et la main courante
            p, q = np.array([a, ya - 0.18, z + m * 0.88]), np.array([b, yb - 0.18, z + m * 0.88])
            at.tube([p, q], 0.085, C_VIEUX_PIN, 6, BOIS)
            at.tube([p + [0, 1.15, 0], q + [0, 1.15, 0]], 0.035, C_PIN, 5, BOIS)
            for i in range(7):
                r = p + d * i / 6
                at.boite(r + [0, 0.55, 0], (0.07, 1.2, 0.07), C_VIEUX_PIN, style=BOIS, biseau=0.0)
        if not at.fantome:                                             # la pente que l'on foule, et deux barrières
            bb, o = at.repere
            pt = lambda x, yy, zz: bb @ np.array([x, yy, zz]) + o
            s = np.sign(b - a) * 0.3
            d0 = a + 0.4 * s                                       # au ras du palier du haut : sinon, son bord arrête celui qui remonte
            c = [pt(d0, ya + 0.02, z - 0.95), pt(d0, ya + 0.02, z + 0.95), pt(b + s, yb + 0.02, z + 0.95), pt(b + s, yb + 0.02, z - 0.95)]
            at.sol += [np.array([c[0], c[1], c[2]]), np.array([c[0], c[2], c[3]])]
            if k == nb - 1:                                        # la dernière marche, jusqu'aux planches du quai
                rampe(at, (b + 3.2 * s, PLAGE, z), (b + s, yb + 0.02, z), 1.9)
            for m in (-1, 1):
                c = [pt(a, ya - 0.2, z + m * 0.90), pt(b, yb - 0.2, z + m * 0.90), pt(b, yb + 1.05, z + m * 0.90), pt(a, ya + 1.05, z + m * 0.90)]
                at.sol += [np.array([c[0], c[1], c[2]]), np.array([c[0], c[2], c[3]])]
        y = yb
        # Le palier, et ses pieds qui descendent jusqu'à l'eau.
        s = np.sign(b - a)
        xm = b + s * 1.05
        if k < nb - 1:
            planche((xm, y - 0.05, sum(zs) / 2), (2.3, 0.10, 4.0), k + 50)
            at.solide((xm, y - 0.10, sum(zs) / 2), (2.3, 0.20, 4.0))
            garde_corps(at, (xm + s * 1.05, y, zs[1] - 1.0), (xm + s * 1.05, y, zs[0] + 0.9), 1.9)
            garde_corps(at, (xm - s * 1.0, y, zs[1] - 0.98), (xm + s * 1.0, y, zs[1] - 0.98), 1.9)
            lanterne(at, xm + s * 0.85, y, zs[1] - 0.80, 34.0)
    for x in (15.2, 20.4, 26.0, 31.2, 33.4):                            # la charpente
        for z in (zs[1] - 1.1, zs[0] + 1.0):
            rondin(at, (x, LAC - 0.1, z), (x, -0.3 if x < 32 else -10.2, z), 0.13, C_VIEUX_PIN, 7)
        for j in range(5):
            ya = LAC + 1.2 + j * 8.0
            if ya + 7.2 < -0.5:
                rondin(at, (x, ya, zs[1] - 1.1 if j % 2 else zs[0] + 1.0), (x, ya + 7.2, zs[0] + 1.0 if j % 2 else zs[1] - 1.1), 0.07, C_PIN, 6)
    # Le quai, au ras de l'eau.
    q0, q1, zq0, zq1 = 13.6, 19.0, -3.5, 18.2
    n = 46
    for k in range(n):
        z = zq0 + (zq1 - zq0) * (k + 0.5) / n
        planche(((q0 + q1) / 2 + 0.06 * (alea(k) - 0.5), PLAGE - 0.05, z), (q1 - q0 + 0.12 * alea(k * 3.3), 0.08, (zq1 - zq0) / n - 0.025), k * 1.3)
    at.solide(((q0 + q1) / 2, PLAGE - 0.10, (zq0 + zq1) / 2), (q1 - q0, 0.20, zq1 - zq0))
    for z in np.linspace(zq0 + 0.4, zq1 - 0.4, 6):
        rondin(at, (q1 - 0.15, LAC - 0.3, z), (q1 - 0.15, PLAGE + (0.75 if z < 13 else 0.0), z), 0.12, C_VIEUX_PIN, 7)
    lanterne(at, q1 - 0.5, PLAGE, 11.4, 44.0)
    lanterne(at, q1 - 0.5, PLAGE, -2.6, 44.0)
    point(at, "barque", (q1 - 0.9, PLAGE, 2.0), (1, 0, 0))
    point(at, "quai", (16.4, PLAGE, 6.0), (1, 0, 0))
    point(at, "barque_retour", (FOND - 5.3, PLAGE, 2.0), (-1, 0, 0))          # en face, au pied des gradins


def lanterne(at, x, y, z, force=60.0, h=2.05, perso=0.9):
    """Une lampe sur un piquet planté là."""
    at.boite((x, y + h / 2, z), (0.09, h, 0.09), C_VIEUX_PIN, style=BOIS, biseau=0.0)
    at.boite((x, y + h - 0.05, z), (0.09, 0.07, 0.50), C_VIEUX_PIN, style=BOIS, biseau=0.0)
    verre(at, np.array([x, y + h - 0.42, z + 0.20]), 1.3)
    halo(at, (x, y + h - 0.30, z + 0.20), 0.8)
    at.lampe((x - 0.05, y + h - 0.32, z + 0.36), force, 0xFFBE70, 0.08, perso=perso, portee=9.0)


def les_lampes_au_loin(at):
    """Tout autour, à toutes les hauteurs, des bouches de galeries, des balcons de planches et des lampes : on voit alors que
    c'est grand."""
    rng = np.random.RandomState(5)
    places = []
    for k in range(400):
        x, y, m = rng.uniform(20, 77), rng.uniform(LAC + 5, 30), rng.choice([-1, 1])
        if m < 0 and x < 40 and -5 < y < 6 or m > 0 and x < 37 and y < 4 or x > 62 and y < -16:
            continue
        if all(math.hypot(x - a, (y - b) * 0.8) > 7.6 or m != c for a, b, c in places):
            places.append((x, y, m))
        if len(places) >= 38:
            break
    for k, (x, y, m) in enumerate(places):
        w = demi(x) - 1.6 * min(max((y - LAC) / (NAISSANCE - LAC), 0), 1)
        if y > NAISSANCE:
            w = (demi(x) - 1.6) * math.sqrt(max(0.0, 1 - ((y - NAISSANCE) / (CLEF - NAISSANCE)) ** 2))
        z = m * (w - 1.55)
        with at.ici((x, y, z), base=np.stack([[-m, 0, 0], [0, 1, 0], [0, 0, -m]], 1)):      # x le long du mur, z vers le vide
            if k % 3 == 0:                                              # une bouche de galerie, noire, et son balcon
                at.poly([(a, b) for a, b in bouche("mine")][::-1], (0, 0, 0.0), (1, 0, 0), (0, 1, 0), 0x0C121C, UNI, carte=False)
                cadre = [(-1.7, 0), (-1.55, 2.5), (1.55, 2.5), (1.7, 0)]
                for a, b in zip(cadre[:-1], cadre[1:]):
                    rondin(at, (a[0], a[1], 0.10), (b[0], b[1], 0.10), 0.13, C_PIN, 6)
                at.boite((0, -0.06, 0.75), (4.4, 0.10, 1.7), C_VIEUX_PIN, style=PLANCHE, biseau=0.0)
                for a in (-1.9, 1.9):
                    rondin(at, (a, -1.7, -0.1), (a, -0.1, 1.4), 0.08, C_VIEUX_PIN, 5)
                    at.boite((a, 0.45, 1.5), (0.07, 1.0, 0.07), C_VIEUX_PIN, style=BOIS, biseau=0.0)
                at.tube([(-1.9, 0.85, 1.5), (0, 0.72, 1.5), (1.9, 0.85, 1.5)], 0.02, C_CORDE, 4, TISSU, bouts=False)
                verre(at, np.array([1.2, 1.55, 0.35]), 1.5)
                at.lampe((1.0, 1.9, 1.9), 34.0, 0xFFB45E, 0.1)
                halo(at, (1.2, 1.65, 0.40), 1.5)
                if not at.fantome:
                    b, o = at.repere
                    at.fiche.setdefault("balcons", []).append([round(float(v), 2) for v in b @ np.array([0, 0, 0.8]) + o] + [round(math.atan2(-m * 0 + b[0, 2], b[2, 2]), 2)])
            else:
                verre(at, np.array([0, 0, 0.35]), 1.5)
                rondin(at, (0, 0.32, -0.3), (0, 0.32, 0.36), 0.03, FER, 5)
                at.lampe((0, 0.05, 1.8), 26.0, 0xFFB45E, 0.1)
                halo(at, (0, 0.10, 0.40), 1.2)
                if k % 3 == 1:
                    echelle_de_bois(at, (0.9, -7.0, 0.35), (0.9, 1.0, 0.05), 0.5)


# --- La ligne du fond : une halte à chaque bout ---------------------------------------------------------------------------------------------------

def mur_de_mine(at, x, sens, demi_, h1, h2, portes):
    """Le bout d'une salle taillée dans l'ardoise, avec ses bouches de galeries et leurs cadres. `portes` : [milieu, …]."""
    m = 0.6
    pts = [(-demi_ - m, 0.0), (-demi_ - m, h1)] + [(a * (demi_ + m) / demi_, h1 + (b - h1) * (1 + m / (h2 - h1))) for a, b in arc(demi_, h1, h2, 12)[1:-1]] + [(demi_ + m, h1), (demi_ + m, 0.0)]
    for z in reversed(portes):
        pts += bouche("mine", z)[::-1]
    with durs(at):
        at.poly([(-sens * z, y) for z, y in pts], (x, 0, 0), (0, 0, -sens), (0, 1, 0), C_ARDOISE, ARDOISE)
    d, a1, _, _, _ = reseau.SORTES["mine"]
    for z in portes:
        with at.ici((x + sens * 0.14, 0, z)):
            cadre_de_mine(at, d + 0.05, a1 + 1.38, x + z, 0.13)


def salle_de_mine(at, long, demi_, h1, h2, avant=(), fond=(), bosses=(0.30, 1.7), pas_du_sol=1.4):
    lig = Droite(long)
    d = demi_
    prof = [(-d, -0.12), (-d, h1 * 0.33), (-d, h1 * 0.66), (-d, h1)] + arc(d, h1, h2, 14)[1:-1] + [(d, h1), (d, h1 * 0.66), (d, h1 * 0.33), (d, -0.12)]
    with durs(at):
        balayer(at, lig, 0.0, long, prof, C_ARDOISE, ARDOISE, pas=0.9, bosses=bosses)
        balayer(at, lig, 0.0, long, [(d + 0.4, 0.0), (d * 0.5, 0.0), (0, 0), (-d * 0.5, 0.0), (-d - 0.4, 0.0)], 0x55627C, SOL_ARDOISE, pas=pas_du_sol)
    mur_de_mine(at, 0.0, 1, d, h1, h2, avant)
    mur_de_mine(at, long, -1, d, h1, h2, fond)
    return lig


def quai_de_la_ligne(at, nom, dessous_du_nom, long=15.5):
    """Ce que les deux haltes ont en commun : un quai de planches, une voie, un heurtoir, un tunnel qui s'en va."""
    zv = 1.55
    salle_de_mine(at, long, 4.1, 2.5, 4.4, (0.0,), (zv,))
    bout = Droite(11.0, x0=long, z=zv)
    mine(at, bout, 0.0, 11.0)
    with durs(at):
        at.rect((long + 10.9, -0.1, zv + 2.2), (0, 0, -4.4), (0, 3.6, 0), 0x060A10, UNI)
    at.solide((long + 1.0, 1.2, zv), (0.2, 2.4, 3.4))                      # à pied, on ne va pas plus loin
    voie = Droite(long - 3.0, x0=3.0, z=zv)
    la_voie(at, voie, 0.0, voie.long)
    for m in (-1, 1):
        rondin(at, (3.0, 0, zv + m * 0.42), (3.0, 0.80, zv + m * 0.28), 0.09, C_VIEUX_PIN)
    at.boite((3.05, 0.58, zv), (0.18, 0.24, 1.15), 0x9A3A34, style=BOIS)
    at.solide((3.0, 0.45, zv), (0.3, 0.9, 1.15))
    # Le quai : à gauche de la voie, trois marches de planches.
    x0, x1, z0, z1, h = 3.6, long - 0.6, -3.5, 0.72, 0.34
    n = 30
    for k in range(n):
        x = x0 + (x1 - x0) * (k + 0.5) / n
        at.boite((x, h - 0.025, (z0 + z1) / 2), ((x1 - x0) / n - 0.018, 0.05, z1 - z0), mele(C_PIN, C_VIEUX_PIN, alea(k * 1.7)), style=PLANCHE, biseau=0.0, fil=2)
    at.boite(((x0 + x1) / 2, h + 0.003, z1 - 0.16), (x1 - x0, 0.004, 0.10), 0xEDE8D8, biseau=0.0)
    at.boite(((x0 + x1) / 2, h / 2, z1 - 0.04), (x1 - x0, h - 0.05, 0.06), C_VIEUX_PIN, style=PLANCHE, biseau=0.0)
    at.solide(((x0 + x1) / 2, h / 2, (z0 + z1) / 2), (x1 - x0, h, z1 - z0))
    at.boite((x0 - 0.18, h / 4, -1.4), (0.36, h / 2, 2.6), C_VIEUX_PIN, style=PLANCHE, biseau=0.0)
    at.solide((x0 - 0.18, h / 4, -1.4), (0.36, h / 2, 2.6))
    rampe(at, (x0 - 0.85, 0.0, -1.4), (x0 + 0.04, h, -1.4), 2.6)
    for x in (1.6, 6.2, 10.8, long - 0.5):                                  # les cadres de la salle
        with at.ici((x, 0, 0)):
            cadre_de_mine(at, 3.85, 3.35, x, 0.14)
            rondin(at, (0, 3.35, -1.9), (0, 4.15, -0.2), 0.08, C_VIEUX_PIN)
            rondin(at, (0, 3.35, 1.9), (0, 4.15, 0.2), 0.08, C_VIEUX_PIN)
    # Le nom, en émail, comme dans une vraie gare.
    x = 8.4
    l = 0.6 + 0.115 * len(nom)
    with at.ici((x, 2.05, -3.52)):
        at.boite((0, 0, 0), (l + 0.10, 0.66, 0.04), 0xF0ECDC, biseau=0.006, sans="z")
        at.boite((0, 0, 0.012), (l, 0.56, 0.04), 0x26418A, biseau=0.004, sans="z")
        at.ecriteau(nom, (0, 0.07, 0.036), 0.0, 78, 0xFFFFFF)
        at.ecriteau(dessous_du_nom, (0, -0.17, 0.036), 0.0, 30, 0xE8D9A8)
        for m in (-1, 1):
            rondin(at, (m * l * 0.42, 0.3, -0.02), (m * l * 0.42, 1.0, -0.10), 0.015, FER, 5)
    for x, f in ((5.0, 22.0), (12.0, 22.0)):
        lanterne_de_mur(at, (x, h + 2.10, -3.55), (0, 1), f, 0.9, 9.0, bras=0.42)
    lanterne_de_mur(at, (1.3, 2.4, 3.45), (0, -1), 15.0, 0.8, 8.0)
    # Un banc, face à la voie : le temps qu'il faut.
    with at.ici((11.3, h, -2.95)):
        at.boite((0, 0.44, 0), (1.9, 0.06, 0.40), C_PIN, style=BOIS)
        at.boite((0, 0.80, -0.20), (1.9, 0.26, 0.05), C_PIN, style=BOIS)
        for m in (-1, 1):
            at.boite((m * 0.75, 0.22, 0), (0.09, 0.44, 0.36), C_VIEUX_PIN, style=BOIS)
            at.boite((m * 0.75, 0.62, -0.20), (0.09, 0.40, 0.05), C_VIEUX_PIN, style=BOIS)
        at.solide((0, 0.23, 0), (1.9, 0.46, 0.40))
        point(at, "banc", (0, 0, 0.85), (0, 0, -1))
    # Le signal, et son levier : il est vert depuis 1887.
    with at.ici((13.9, h, 0.25)):
        at.tube([(0, 0, 0), (0, 2.1, 0)], 0.045, 0x3A4048, 7, METAL)
        at.boite((0, 2.15, 0), (0.24, 0.52, 0.22), 0x2A2E36, style=METAL)
        for y, c in ((2.28, 0x5A2422), (2.03, 0x7CE8A0)):
            at.tour((-0.12, y, 0), [(0.0, 0.0), (0.075, 0.0), (0.06, 0.03), (0.0, 0.035)], c, 12, LUMIERE if y < 2.1 else UNI, base=rot((0, 0, 1), math.pi / 2))
        at.lampe((-0.45, 2.03, 0), 5.0, 0x86F0A8, 0.05)
        at.solide((0, 1.0, 0), (0.2, 2.0, 0.2))
    point(at, "draisine", (7.6, h, 0.10), (0, 0, 1))
    point(at, "voie", (7.6, 0.0, zv), (1, 0, 0))


def affiche(at, x, y, z, l, h, fond, lignes, bord=0xF4EEDC):
    """Une affiche punaisée de travers. Elle se lit depuis +z."""
    at.boite((x, y, z), (l, h, 0.012), bord, biseau=0.0)
    at.boite((x, y, z + 0.006), (l - 0.06, h - 0.06, 0.010), fond, biseau=0.0)
    for texte, dy, taille, coul in lignes:
        at.ecriteau(texte, (x, y + dy, z + 0.018), 0.0, taille, coul)


def halte(at):
    quai_de_la_ligne(at, "HALTE DU ROI RENÉ", "Ligne du Fond : direction les Fonds")
    h, z = 0.34, -3.55
    affiche(at, 5.9, 1.75, z, 0.92, 1.24, 0x1F5F6E, [("VISITEZ", 0.44, 40, 0xFFF3D0), ("LES FONDS", 0.29, 39, 0xFFD98A), ("Son lac. Son écho.", -0.30, 22, 0xF4EEDC), ("Ses dettes.", -0.42, 22, 0xF4EEDC)])
    # L'affiche : une chambre noire, un rai de soleil, l'eau.
    at.boite((5.9, 1.72, z + 0.014), (0.80, 0.36, 0.006), 0x24304A, biseau=0.0)
    at.poly([(-0.05, 0.18), (0.02, 0.18), (0.10, -0.12), (-0.16, -0.12)], (5.95, 1.72, z + 0.019), (1, 0, 0), (0, 1, 0), 0xFFE9A8, UNI, carte=False)
    at.boite((5.9, 1.57, z + 0.018), (0.80, 0.07, 0.006), 0x3FC0B4, biseau=0.0)
    affiche(at, 13.4, 1.85, z, 1.00, 1.04, 0xEFE6CC, [("DÉPARTS", 0.38, 42, 0x26418A), ("Le matin : quand on pompe", 0.17, 15, 0x3A3444), ("L'après-midi : quand on pompe", 0.05, 15, 0x3A3444), ("Dimanche : on pompe aussi", -0.07, 15, 0x3A3444), ("Durée : ça dépend des bras", -0.33, 15, 0x9A3A34)])
    # Le guichet, fermé.
    with at.ici((1.75, 0, -3.35)):
        at.boite((0, 1.15, 0), (1.5, 2.3, 0.6), 0x4E6B5E, style=PLANCHE, solide=True)
        at.boite((0, 2.38, 0.05), (1.7, 0.12, 0.8), 0x3A5046, style=BOIS)
        at.boite((0, 1.42, 0.31), (0.84, 0.62, 0.03), 0x2A3230, biseau=0.0)
        for k in range(5):
            at.boite((-0.32 + 0.16 * k, 1.42, 0.33), (0.025, 0.62, 0.025), 0x9AA2A8, style=METAL, biseau=0.0)
        at.boite((0, 1.08, 0.40), (1.0, 0.05, 0.24), C_PIN, style=BOIS)
        at.ecriteau("GUICHET", (0, 2.05, 0.315), 0.0, 52, 0xF6E8C4)
        at.boite((0.05, 1.36, 0.345), (0.60, 0.26, 0.01), 0xF4EEDC, rot_y(0)[0][0] * 0.0, biseau=0.0)
        at.ecriteau("Je reviens", (0.05, 1.41, 0.356), 0.0, 28, 0x9A3A34)
        at.ecriteau("le 3 mars 1921", (0.05, 1.31, 0.356), 0.0, 19, 0x3A3444)
        point(at, "guichet", (0.0, 0, 1.15), (0, 0, -1))
    # La facture : clouée bien en vue, à hauteur de couronne.
    with at.ici((9.6, 1.62, z + 0.02), 0.0):
        pass
    affiche(at, 9.95 + 0.62, 1.55, z, 0.52, 0.74, 0xF6EFD8, [("FACTURE", 0.26, 25, 0x9A3A34), ("M. René, duc d'Anjou", 0.13, 11, 0x3A3444), ("Ardoises : 18 240", 0.05, 13, 0x3A3444), ("Payé : rien", -0.03, 13, 0x3A3444), ("DERNIER RAPPEL", -0.20, 13, 0x9A3A34)], 0xD8C48A)
    point(at, "facture", (10.57, h, -2.55), (0, 0, -1))
    pile_d_ardoises(at, 4.4, h, -3.1, 34, graine=2)
    pile_d_ardoises(at, 4.85, h, -3.05, 22, graine=3)


def recette(at):
    quai_de_la_ligne(at, "LES FONDS", "Terminus. Baissez la tête, payez vos dettes", 16.5)
    h, z = 0.34, -3.55
    # La cage du puits : elle ne remonte plus personne.
    with at.ici((1.2, 0, 2.95)):
        l, p, hc = 1.7, 1.5, 2.5
        for sx in (-1, 1):
            for sz in (-1, 1):
                at.boite((sx * l / 2, hc / 2, sz * p / 2 - 0.1), (0.09, hc, 0.09), 0x5E4A3E, style=ROUILLE, biseau=0.0)
        for y in (0.06, 0.95, 1.75, hc):
            for sz in (-1, 1):
                at.boite((0, y, sz * p / 2 - 0.1), (l, 0.07, 0.05), 0x5E4A3E, style=ROUILLE, biseau=0.0)
            for sx in (-1, 1):
                at.boite((sx * l / 2, y, -0.1), (0.05, 0.07, p), 0x5E4A3E, style=ROUILLE, biseau=0.0)
        for k in range(9):
            u = -l / 2 + l * (k + 0.5) / 9
            at.tube([(u, 0.05, -p / 2 - 0.1), (u, 1.75, -p / 2 - 0.1)], 0.011, 0x6A5548, 4, ROUILLE, bouts=False)
        at.boite((0, 0.05, -0.1), (l, 0.05, p), 0x4A4E58, style=METAL, biseau=0.0)
        at.tube([(0, hc, -0.1), (0, 4.2, -0.1)], 0.03, 0x4A4E58, 5, METAL, bouts=False)
        at.solide((0, 1.3, -0.1), (l + 0.1, 2.6, p + 0.1))
        at.boite((0, 1.40, -p / 2 - 0.15), (1.15, 0.52, 0.02), 0xF4EEDC, biseau=0.0)
        with at.ici((0, 1.40, -p / 2 - 0.165), math.pi):
            at.ecriteau("EN PANNE", (0, 0.10, 0.004), 0.0, 48, 0x9A3A34)
            at.ecriteau("Prenez l'escalier (4 100 marches)", (0, -0.12, 0.004), 0.0, 17, 0x3A3444)
        point(at, "cage", (0, 0, -1.75), (0, 0, 1))
    # La lampisterie : une lampe par mineur, un crochet par lampe.
    with at.ici((5.6, h, -3.42)):
        for y in (0.75, 1.30, 1.85):
            at.boite((0, y, 0.05), (2.3, 0.05, 0.30), C_PIN, style=BOIS)
        for m in (-1, 1):
            at.boite((m * 1.15, 1.05, 0.05), (0.06, 2.1, 0.30), C_VIEUX_PIN, style=BOIS)
        for r in range(3):
            for c in range(9):
                if alea(r * 9 + c * 1.3) < 0.18:
                    continue
                p = np.array([-1.0 + 0.25 * c, 0.78 + 0.55 * r, 0.08])
                verre(at, p, 1.0) if (r * 3 + c) % 7 == 0 else at.tour(p, [(0.0, 0.0), (0.07, 0.0), (0.07, 0.03), (0.055, 0.05), (0.06, 0.16), (0.075, 0.18), (0.03, 0.24), (0.0, 0.24)], (0x8A93A4, 0xB08A4A, 0x7A8494)[(r + c) % 3], 9, METAL)
        at.lampe((0.2, 1.75, 0.55), 12.0, 0xFFC277, 0.06)
        at.ecriteau("LAMPISTERIE", (0, 2.02, 0.21), 0.0, 40, 0xF6E8C4)
        at.boite((0, 2.02, 0.19), (1.3, 0.20, 0.02), C_VIEUX_PIN, style=BOIS, biseau=0.0)
        point(at, "lampes", (0, 0, 1.05), (0, 0, -1))
    # Le patron, dans sa niche : la légende veut qu'il ait montré l'ardoise du doigt.
    with at.ici((13.6, h, -3.30)):
        at.boite((0, 0.55, 0), (0.85, 1.10, 0.50), 0x6A7488, style=FENDUE, solide=True)
        at.boite((0, 1.12, 0), (0.95, 0.06, 0.56), 0x7C879C, style=FENDUE)
        at.tour((0, 1.15, 0), [(0.17, 0.0), (0.15, 0.06), (0.12, 0.10), (0.15, 0.34), (0.13, 0.52), (0.07, 0.60), (0.0, 0.60)], 0xD8CDB4, 12, UNI)
        at.boule((0, 1.83, 0), (0.075, 0.095, 0.08), 0xE8D2B4, 10, 7)
        at.tour((0, 1.89, 0), [(0.085, 0.0), (0.09, 0.05), (0.05, 0.14), (0.0, 0.20)], 0xD8CDB4, 10, UNI)
        at.tube([(0.12, 1.55, 0.03), (0.30, 1.42, 0.20), (0.36, 1.30, 0.34)], [0.045, 0.035, 0.016], 0xD8CDB4, 7)
        for k in range(3):
            bougie(at, -0.30 + 0.12 * k, 1.15, 0.18, 0.07 + 0.05 * k, 0.015, 2.0, k == 1)
        at.ecriteau("SAINT LÉZIN", (0, 0.86, 0.262), 0.0, 40, 0xF0E8D0)
        at.ecriteau("patron des ardoisiers", (0, 0.72, 0.262), 0.0, 24, 0xD8D0B8)
        point(at, "lezin", (0, 0, 1.05), (0, 0, -1))
    affiche(at, 15.2, 1.65, z, 0.92, 1.10, 0xEFE6CC, [("ICI", 0.40, 40, 0x9A3A34), ("8 760 jours", 0.20, 38, 0x26418A), ("sans accident", 0.04, 28, 0x3A3444), ("(on ne travaille plus", -0.18, 21, 0x3A3444), ("depuis 8 760 jours)", -0.29, 21, 0x3A3444)])
    berline(at, 3.0 + 1.15, 1.55, 0.0, 11, pleine=False)


# --- Le vieux fond : le salon de Mémé Asaphe -------------------------------------------------------------------------------------------------------

def trilobite_de_pierre(at, o, u, k=0.4, coul=0xE8B84A):
    """Un trilobite doré par la pyrite, comme on en trouve pour de vrai dans ces schistes. `o` : son milieu ; `u` : vers sa tête ;
    il regarde vers +z du repère courant."""
    a = math.atan2(u[1], u[0]) - math.pi / 2
    with at.ici(o, base=rot((0, 0, 1), a)):
        def dome(cx, cy, rx, ry, e, c, segs=12, demi_=False):
            at.nappe(lambda s, t: np.array([cx + rx * math.cos(s * (math.pi if demi_ else math.tau)) * math.cos(t * math.pi / 2), cy + ry * math.sin(s * (math.pi if demi_ else math.tau)) * math.cos(t * math.pi / 2),
                                            e * math.sin(t * math.pi / 2)]), segs, 3, c, OR, carte=False)
        dome(0, 0.42 * k, 0.40 * k, 0.40 * k, 0.09 * k, coul, 14, True)                          # la tête
        dome(0, 0.52 * k, 0.15 * k, 0.24 * k, 0.15 * k, clair(coul, 0.15), 10)
        for m in (-1, 1):
            dome(m * 0.23 * k, 0.56 * k, 0.055 * k, 0.075 * k, 0.15 * k, fonce(coul, 0.45), 8)
        for r in range(8):                                                                          # huit anneaux au thorax
            y = (0.36 - 0.095 * r) * k
            l = (0.37 - 0.010 * r) * k
            at.tube([(-l, y - 0.045 * k, 0.0), (-l * 0.62, y, 0.045 * k), (-l * 0.33, y + 0.012 * k, 0.050 * k)], [0.018 * k, 0.040 * k, 0.040 * k], mele(coul, fonce(coul, 0.25), 0.5 * (r % 2)), 5, OR)
            at.tube([(l, y - 0.045 * k, 0.0), (l * 0.62, y, 0.045 * k), (l * 0.33, y + 0.012 * k, 0.050 * k)], [0.018 * k, 0.040 * k, 0.040 * k], mele(coul, fonce(coul, 0.25), 0.5 * (r % 2)), 5, OR)
            at.tube([(-l * 0.33, y, 0.05 * k), (0, y + 0.010 * k, 0.105 * k), (l * 0.33, y, 0.05 * k)], 0.046 * k, clair(coul, 0.10 * (r % 2)), 6, OR)
        dome(0, -0.40 * k, 0.28 * k, -0.27 * k, 0.08 * k, coul, 14, False)


def asaphe(at):
    long, d = 13.5, 4.8
    salle_de_mine(at, long, d, 2.7, 5.6, (0.0,), (), bosses=(0.55, 2.3))
    # La grande dalle du fond : c'est là qu'elle habite.
    b = rot((0, 0, 1), 0.10)
    with at.ici((long - 1.15, 0, 0), base=b):
        with durs(at):
            at.boite((0.35, 1.95, 0.0), (0.42, 4.1, 5.4), 0x4E628C, style=ARDOISE, biseau=0.05)
    point(at, "asaphe", (long - 1.62, 0.0, 0.0), (-1, 0, 0))
    point(at, "devant", (long - 5.2, 0, 0.0), (1, 0, 0))
    # Les fossiles : dorés, partout, dans tous les sens, comme un papier peint.
    rng = np.random.RandomState(12)
    for m in (-1, 1):
        k = 0
        for x in np.arange(1.0, long - 1.2, 1.05):
            for y in (0.75, 1.65, 2.55):
                if rng.random() < 0.30:
                    continue
                k += 1
                xx, yy, t = x + rng.uniform(-0.3, 0.3), y + rng.uniform(-0.25, 0.25), rng.uniform(0.35, 0.85)
                with at.ici((xx, yy, m * (d - 0.30)), base=np.stack([[-m, 0, 0], [0, 1, 0], [0, 0, -m]], 1)):
                    a = rng.uniform(0, math.tau)
                    trilobite_de_pierre(at, (0, 0, 0), (math.cos(a), math.sin(a)), t, (0xE8B84A, 0xD8A03A, 0xF0CC70)[k % 3])
    # Son salon : un tapis, un fauteuil pour les visites (c'est rare), un guéridon, le thé.
    tapis(at, 8.6, 0.0, 4.4, 3.2, 0x7E3A4C, 0xE3C98E)
    fauteuil(at, 7.5, -1.5, 1.15, 0x5E8A84)
    with at.ici((8.4, 0, -2.6)):
        at.tour((0, 0, 0), [(0.20, 0.0), (0.05, 0.06), (0.04, 0.50), (0.10, 0.60), (0.0, 0.60)], NOYER, 12, BOIS)
        at.tour((0, 0.60, 0), [(0.0, 0.0), (0.42, 0.0), (0.42, 0.04), (0.0, 0.04)], NOYER, 20, BOIS)
        at.tour((0, 0.645, 0), [(0.0, 0.0), (0.33, 0.0), (0.33, 0.004), (0.0, 0.004)], 0xF4EFE2, 24, TISSU)
        at.tour((-0.05, 0.65, 0.0), [(0.06, 0.0), (0.10, 0.03), (0.105, 0.09), (0.05, 0.14), (0.02, 0.17), (0.0, 0.18)], 0xE8E2D8, 14, FAIENCE)
        at.tube([(0.05, 0.72, 0.0), (0.12, 0.76, 0.0), (0.15, 0.81, 0.0)], [0.018, 0.014, 0.010], 0xE8E2D8, 6)
        at.tour((0.18, 0.65, 0.14), [(0.03, 0.0), (0.045, 0.05), (0.04, 0.05), (0.0, 0.01)], 0xE8E2D8, 12, FAIENCE)
        at.solide((0, 0.35, 0), (0.7, 0.7, 0.7))
    # La lampe à abat-jour, et son halo rose.
    with at.ici((9.9, 0, 2.9)):
        at.tube([(0, 0, 0), (0, 1.55, 0)], 0.022, LAITON, 7, METAL)
        at.tour((0, 0, 0), [(0.18, 0.0), (0.16, 0.03), (0.03, 0.05), (0.0, 0.05)], LAITON, 14, METAL)
        at.tour((0, 1.38, 0), [(0.32, 0.0), (0.16, 0.34), (0.15, 0.34)], 0xF0A890, 18, LUMIERE, ombre=False) if False else at.tour((0, 1.38, 0), [(0.32, 0.0), (0.16, 0.34)], 0xF0A890, 18, LUMIERE)
        at.lots[-1]["ombre"] = False
        for k in range(20):
            a = math.tau * k / 20
            at.boite((0.32 * math.cos(a), 1.35, 0.32 * math.sin(a)), (0.012, 0.07, 0.012), 0xC8604E, biseau=0.0)
        at.lampe((0, 1.45, 0), 34.0, 0xFFB58A, 0.10, perso=0.9, portee=9.0)
        at.solide((0, 0.8, 0), (0.3, 1.6, 0.3))
    # Les archives : un mur de petits tiroirs de pierre, un par ère.
    ERES = [("CAMBRIEN", 0), ("ORDOVICIEN", 1), ("HIER", 2), ("AVANT-HIER", 3), ("FACTURES", 4), ("TRICOT", 5), ("DIVERS", 6), ("SECRETS", 7)]
    with at.ici((4.6, 0, d - 0.42), math.pi):
        at.boite((0, 1.0, 0), (3.1, 2.0, 0.55), 0x5E6E8C, style=FENDUE, solide=True)
        for nom, k in ERES:
            x, y = -1.12 + 0.75 * (k % 4), 1.42 - 0.72 * (k // 4)
            at.boite((x, y, 0.28), (0.68, 0.62, 0.05 + (0.16 if k == 4 else 0.0)), 0x74839F, style=FENDUE)
            at.boule((x, y - 0.14, 0.33 + (0.10 if k == 4 else 0.0)), 0.035, LAITON, 8, 6, METAL)
            at.boite((x, y + 0.12, 0.312 + (0.082 if k == 4 else 0.0)), (0.52, 0.15, 0.012), 0xF4EEDC, biseau=0.0)
            at.ecriteau(nom, (x, y + 0.12, 0.322 + (0.082 if k == 4 else 0.0)), 0.0, 26, 0x3A3444)
        for k in range(7):
            at.boite((-0.9 + 0.3 * k + 0.05 * alea(k), 2.03, 0.05 * alea(k * 3)), (0.24, 0.05 + 0.05 * alea(k * 2), 0.32), mele(0xF1EAD8, 0xD8C9A0, alea(k)), 0.4 * alea(k * 5), UNI, biseau=0.0)
        point(at, "archives", (0.2, 0, 1.25), (0, 0, -1))
    # Une petite mare, avec ce qu'il reste de la mer.
    torche = [(2.4, -3.1), (11.0, -3.4)]
    for x, z in torche:
        lanterne(at, x, 0.0, z, 22.0)
    at.poly([(0.95 * math.cos(math.tau * k / 18) * (1 + 0.18 * math.sin(k * 1.9)), 0.62 * math.sin(math.tau * k / 18) * (1 + 0.18 * math.sin(k * 2.7))) for k in range(18)][::-1], (11.4, 0.012, 2.0), (1, 0, 0), (0, 0, 1), 0x2E8A8A, LUEUR, carte=False)
    for k in range(18):
        a = math.tau * k / 18
        at.boite((11.4 + 1.04 * math.cos(a), 0.05, 2.0 + 0.70 * math.sin(a)), (0.26, 0.12 + 0.08 * alea(k), 0.20), TEINTES[k % 7], a, FENDUE, biseau=0.0)
    at.lampe((11.4, 0.35, 2.0), 5.0, 0x7CE8DC, 0.12)


# --- Un bout de la ligne, qui se répète : le décor de la draisine -------------------------------------------------------------------------------------

def tuile(at):
    """Cinquante-deux mètres de voie, qui se raccordent à eux-mêmes (scripts/draisine.gd en met quatre à la file)."""
    lig = Droite(TRONCON, x0=-TRONCON / 2, boucle=True)
    mine(at, lig, 0.0, TRONCON)
    avant, at.fantome = at.fantome, True
    for s in (-1, 1):
        mine(at, Droite(TRONCON, x0=-TRONCON / 2 + s * TRONCON, boucle=True), 0.0 if s > 0 else TRONCON - MARGE, MARGE if s > 0 else TRONCON)
    at.fantome = avant


souterrains.SALLES.update(chambre=chambre, halte=halte, recette=recette, asaphe=asaphe)
