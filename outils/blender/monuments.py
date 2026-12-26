"""Les monuments d'Angers que l'on visite (voir salles.py), bâtis d'après leurs plans publiés : la collégiale Saint-Martin,
l'abbatiale Toussaint, l'église de la Trinité, l'abbatiale du Ronceray, la tour Saint-Aubin et le logis Pincé.

Les plans viennent des dossiers de l'Inventaire du patrimoine (voir outils/monuments/SOURCES.md) : ils donnent la disposition
et les cotes, rien n'en est copié. Ce qu'on y expose est inventé. Chaque monument est d'abord dessiné dans son propre repère
(X du portail vers le chevet, Z en travers, l'axe à Z = 0), puis glissé pour que sa porte tombe sur le mur x = 0 de la salle.
Les bâtiments du sud, des Ponts-de-Cé à Mûrs-Érigné, sont dans monuments_sud.py.
"""
import math

from meubles import *  # noqa: F401,F403
from meubles import _unit
from demeures import (AZUR, OR_ANCIEN, ROUGE, autel, banc_eglise, banc_musee, bougeoir, cartel, chapiteau, cierge, coffre, colonne,
                      croix, ecu, feu, lis, plafond_a_solives, tapis, tenture_murale, vitrail, voute)
from grandes_salles import rosace

TUFFEAU, TUFFEAU_CLAIR, SCHISTE, BRIQUE_ROUGE, PLATRE, CHARPENTE = 0xE9DFC8, 0xF3EBD8, 0x77737C, 0xB65B42, 0xF2EEE4, 0x6A4630
HAUT = np.array([0.0, 1.0, 0.0])


# --- Les murs --------------------------------------------------------------------------------------------------------------

def _long(a, b):
    a, b = np.asarray(a, float), np.asarray(b, float)
    long = float(np.hypot(*(b - a)))
    return a, b, long, (b - a) / long


def _cintre(m, bas, haut, large, cintre):
    """Le tour d'une ouverture, en partant du pied gauche : la montée, le cintre, la descente."""
    pts = baie_contour(m, bas, haut, large, cintre, 8)
    return [pts[0]] + pts[:1:-1] + [pts[1]]


def repere_mur(s, a, b):
    """Le repère d'un pan de mur de a vers b : x le long, y en haut, z vers celui qui le regarde (à droite de a → b)."""
    a, b, _, d = _long(a, b)
    d3 = np.array([d[0], 0.0, d[1]])
    return s.ici((a[0], 0, a[1]), base=np.stack([d3, HAUT, np.cross(d3, HAUT)], 1))


def profil_ruine(long, h0, h1, graine, pas=0.8, saut=0.38, creux=0.0):
    """Le haut d'un mur en ruine, de gauche à droite : des assises cassées, en escalier, de la hauteur h0 à h1."""
    alea = np.random.RandomState(graine)
    nb = max(2, int(long / pas))
    pts = []
    for k in range(nb):
        t = (k + 0.5) / nb
        h = h0 + (h1 - h0) * t - creux * math.sin(math.pi * t) + alea.uniform(-1.0, 1.0) * saut * 1.6
        h = round(h / saut) * saut
        pts += [(long * k / nb, h), (long * (k + 1) / nb, h)]
    return pts


def face(s, a, b, y0, y1, coul, style=PIERRE, trous=(), arcs=(), carte=True, profil=None):
    """Un pan de mur de a à b (points (x, z) du plan), vu d'un seul côté : il regarde à droite de a → b.
    `trous` : des baies (milieu, bas, haut, large, cintre) ; `arcs` : des ouvertures qui partent du pied (milieu, large, haut, cintre).
    `profil` : le haut du mur, s'il n'est pas droit (voir profil_ruine)."""
    a, b, long, d = _long(a, b)
    haut_du_mur = [(long, y1), (0.0, y1)] if profil is None else [(float(u), float(h)) for u, h in profil[::-1]]
    sommet = (lambda u: y1) if profil is None else (lambda u: float(np.interp(u, [p[0] for p in profil], [p[1] for p in profil])))
    bord = [(0.0, y0)]
    for (m, l, h, c) in sorted(arcs):
        for p in _cintre(m, y0, h, l, c):
            if abs(p[0] - bord[-1][0]) + abs(p[1] - bord[-1][1]) > 1e-4:
                bord.append((float(p[0]), float(p[1])))
    for p in [(long, y0)] + haut_du_mur:
        if abs(p[0] - bord[-1][0]) + abs(p[1] - bord[-1][1]) > 1e-4:
            bord.append(p)
    # Un arc qui prend tout le pan : son pied est le bord du mur, on ne repasse pas dessus.
    encore = True
    while encore:
        encore = False
        for k in range(len(bord)):
            p, q, r = np.array(bord[k - 1]), np.array(bord[k]), np.array(bord[(k + 1) % len(bord)])
            u, v = q - p, r - q
            if abs(u[0] * v[1] - u[1] * v[0]) < 1e-7 and u @ v < 0:
                del bord[k]
                encore = True
                break
    perces = [baie_contour(m, bas, haut, l, c, 8) for (m, bas, haut, l, c) in trous
              if bas > y0 + 0.02 and haut < sommet(m) - 0.02 and haut - (l / 2 if c else 0) < min(sommet(m - l / 2), sommet(m + l / 2)) - 0.02]
    s.poly(bord, (a[0], 0, a[1]), (d[0], 0, d[1]), HAUT, coul, style, perces, carte)


def mur_epais(s, a, b, e, y1, coul, style=PIERRE, arcs=(), trous=(), y0=0.0, y1b=None, solide=True, dedans=None, bouts=False):
    """Un mur que l'on voit des deux côtés, épais de `e`, de a à b : ses deux faces, le dessous de ses arcs, l'embrasure de ses
    baies, et ses piles solides. `y1b` : la hauteur de la face de gauche, si elle diffère."""
    a, b, long, d = _long(a, b)
    n = np.array([-d[1], d[0]])
    face(s, a + n * e / 2, b + n * e / 2, y0, y1, coul, style, trous, arcs)
    face(s, b - n * e / 2, a - n * e / 2, y0, y1 if y1b is None else y1b, coul, style,
         [(long - m, bas, haut, l, c) for (m, bas, haut, l, c) in trous], [(long - m, l, h, c) for (m, l, h, c) in arcs])
    d3, n3, o3 = np.array([d[0], 0.0, d[1]]), np.array([n[0], 0.0, n[1]]), np.array([a[0], 0.0, a[1]])
    dessous = coul if dedans is None else dedans
    tours = [_cintre(m, y0, h, l, c) for (m, l, h, c) in arcs]
    for (m, bas, haut, l, c) in trous:
        t = _cintre(m, bas, haut, l, c)
        tours.append(t + [t[0]])
    for chemin in tours:
        for p, q in zip(chemin[:-1], chemin[1:]):
            t = (q[0] - p[0]) * d3 + (q[1] - p[1]) * HAUT
            au_bout = max(abs(p[0]), abs(q[0])) < 1e-4 or max(abs(p[0] - long), abs(q[0] - long)) < 1e-4      # là, c'est la face d'un pilier
            if np.linalg.norm(t) > 1e-5 and not au_bout:
                s.rect(o3 + p[0] * d3 + p[1] * HAUT - n3 * e / 2, t, n3 * e, dessous, style)
    if bouts:
        s.rect(o3 - n3 * e / 2 + HAUT * y0, n3 * e, HAUT * (y1 - y0), coul, style)
        s.rect(o3 + d3 * long + n3 * e / 2 + HAUT * y0, -n3 * e, HAUT * (y1 - y0), coul, style)
    if solide:
        u0 = 0.0
        for (m, l, h, c) in sorted(arcs) + [(long + 1.0, 2.0, 0, 0)]:
            u1 = min(long, m - l / 2)
            if u1 - u0 > 0.05:
                c2 = a + d * (u0 + u1) / 2
                s.solide((c2[0], (y0 + y1) / 2, c2[1]), (u1 - u0, y1 - y0, e), math.atan2(-d[1], d[0]))
            u0 = m + l / 2


def claveaux(s, a, b, m, large, haut, coul1, coul2, epais=0.55, nb=None, y0=0.0, recul=0.012):
    """Les claveaux d'un arc en plein cintre, peints sur le mur, une couleur sur deux (la brique et la pierre)."""
    r = large / 2
    nb = nb or max(9, int(math.pi * r / 0.32) | 1)
    with repere_mur(s, a, b):
        depuis = len(s.lots)
        for k in range(nb):
            a0, a1 = math.pi * k / nb, math.pi * (k + 1) / nb
            q = [(m + rr * math.cos(t), haut - r + rr * math.sin(t)) for rr, t in ((r, a0), (r + epais, a0), (r + epais, a1), (r, a1))]
            s.poly(q, (0, 0, recul), (1, 0, 0), HAUT, coul1 if k % 2 == 0 else coul2, UNI, carte=False)
        s.colle(depuis)


def vitre_haute(s, a, b, m, bas, haut, large, cintre, recul, ciel=0.0, coul_ciel=0xDCE8FF, decale=0.0):
    """La vitre d'une baie percée dans un mur épais, tournée vers la droite de a → b ; on n'y voit que le ciel."""
    with repere_mur(s, a, b):
        c = np.array(baie_contour(m, bas, haut, large, cintre, 8))
        s.poly(c, (0, 0, -recul), (1, 0, 0), HAUT, 0xFFFFFF, VITRE, carte=False, ombre=False)
        s.lots[-1]["uv"] = np.stack([(c[:, 0] - m) / 2.2 + decale, 1.05 + (c[:, 1] - bas) / max(haut - bas, 0.1)], 1)
        s.boite((m, (bas + haut) / 2 - (large / 4 if cintre else 0), -recul + 0.03), (0.05, haut - bas - (large / 2 if cintre else 0), 0.05), 0x4A4A52)
        if ciel > 0:
            s.ciel((m, (bas + haut) / 2, -recul + 0.08), (0, -0.25, 1), large * 0.9, (haut - bas) * 0.9, ciel, coul_ciel)


def murs(s, contour, pans, coul, style=PIERRE):
    """Les murs du tour de la salle : `pans` donne pour chaque côté (hauteur, baies, arcs), ou None pour ne rien bâtir."""
    nb = len(contour)
    for i, pan in enumerate(pans):
        if pan is None:
            continue
        h, trous, arcs = pan
        face(s, contour[i], contour[(i + 1) % nb], 0.0, h, coul[i] if isinstance(coul, (list, tuple)) else coul,
             style[i] if isinstance(style, (list, tuple)) else style, trous, arcs)


def sol_et_tour(s, contour, h, sol, style_sol=DALLES, glisse=(0.0, 0.0)):
    """Le sol, et ce que le jeu doit savoir du tour de la salle (le contour est écrit dans le repère de la salle)."""
    coque(s, contour, h, 0, sol, None, UNI, style_sol, murs_a_part=range(len(contour)))
    s.fiche["contour"] = [[round(float(x + glisse[0]), 3), round(float(z + glisse[1]), 3)] for x, z in contour]


# --- Les voûtes et les toits ---------------------------------------------------------------------------------------------------

def berceau(s, x0, x1, z0, z1, y0, fleche, coul, style=UNI, le_long="x", brise=0.0, nu=10, nv=14, doubleaux=(), nervure=None, r=0.16):
    """Une voûte en berceau entre deux murs : elle court le long de x (ou de z), naît à y0 et monte de `fleche`.
    `brise` > 0 : berceau brisé. `doubleaux` : où passent les arcs, le long de l'axe."""
    def profil(t):
        u = 2 * t - 1
        rond = math.sqrt(max(0.0, 1.0 - u * u))
        return y0 + fleche * ((1 - brise) * rond + brise * (1 - abs(u)) ** 0.75)
    if le_long == "x":
        s.nappe(lambda a, t: (x0 + (x1 - x0) * a, profil(t), z0 + (z1 - z0) * t), nu, nv, coul, style, carte=True)
        for x in doubleaux:
            s.tube([(x, profil(t) - r * 0.6, z0 + (z1 - z0) * t) for t in np.linspace(0, 1, 21)], r, coul if nervure is None else nervure, 7, UNI, bouts=False)
    else:
        s.nappe(lambda t, a: (x0 + (x1 - x0) * t, profil(t), z0 + (z1 - z0) * a), nv, nu, coul, style, carte=True)
        for z in doubleaux:
            s.tube([(x0 + (x1 - x0) * t, profil(t) - r * 0.6, z) for t in np.linspace(0, 1, 21)], r, coul if nervure is None else nervure, 7, UNI, bouts=False)
    return y0 + fleche


def coupole(s, x0, x1, z0, z1, y0, haut, coul, style=UNI, n=14, oculus=0.0):
    """Une coupole sur pendentifs : une calotte coupée par les quatre murs. Elle naît à y0 aux angles et monte de `haut`."""
    cx, cz, rx, rz = (x0 + x1) / 2, (z0 + z1) / 2, (x1 - x0) / 2, (z1 - z0) / 2

    def p(a, b):
        u, v = 2 * a - 1, 2 * b - 1
        return (cx + u * rx, y0 + haut * math.sqrt(max(0.0, 1.0 - (u * u + v * v) / 2)), cz + v * rz)
    s.nappe(p, n, n, coul, style, carte=True)
    return y0 + haut


def cul_de_four(s, cx, cz, r, y0, haut, coul, style=UNI, de=-math.pi / 2, a=math.pi / 2, nu=14, nv=7):
    """La demi-coupole d'une abside : elle s'ouvre vers -x quand `de` et `a` valent ∓90°."""
    def p(u, v):
        t, e = de + (a - de) * u, v * math.pi / 2
        return (cx + r * math.cos(e) * math.cos(t), y0 + haut * math.sin(e), cz + r * math.cos(e) * math.sin(t))
    s.nappe(p, nu, nv, coul, style, carte=True)


def toit_a_fermes(s, x0, x1, z0, z1, y0, faite, bois=CHARPENTE, voliges=0xC9A777, pas=4.0, entrait=True, style=BOIS):
    """Une charpente apparente le long de x : les deux versants, les fermes, la panne faîtière."""
    zm = (z0 + z1) / 2
    s.rect((x0, y0, z0), (x1 - x0, 0, 0), (0, faite - y0, zm - z0), voliges, style, carte=True)
    s.rect((x0, y0, z1), (0, faite - y0, zm - z1), (x1 - x0, 0, 0), voliges, style, carte=True)
    s.boite(((x0 + x1) / 2, faite - 0.16, zm), (x1 - x0, 0.22, 0.18), bois, style=style, sans="xX")
    pente = math.atan2(faite - y0, zm - z0)
    rampant = math.hypot(faite - y0, zm - z0)
    nb = max(1, int(round((x1 - x0) / pas)))
    for k in range(1, nb):
        x = x0 + (x1 - x0) * k / nb
        if entrait:
            s.boite((x, y0 + 0.14, zm), (0.24, 0.28, z1 - z0), bois, style=style, sans="zZ")
            s.boite((x, (y0 + faite) / 2, zm), (0.20, faite - y0 - 0.3, 0.20), bois, style=style, sans="yY")
        for c in (-1, 1):
            s.boite((x, (y0 + faite) / 2 - 0.12, zm + c * (zm - z0) / 2), (0.20, 0.24, rampant), bois, style=style,
                    base=rot((1, 0, 0), c * pente), sans="zZ")
    for c in (-1, 1):
        for k in (1, 2):
            f = k / 3.0
            s.boite(((x0 + x1) / 2, y0 + (faite - y0) * f - 0.10, zm + c * (zm - z0) * (1 - f)), (x1 - x0, 0.16, 0.14), fonce(bois, 0.1), style=style, sans="xX")


def plafond(s, x0, x1, z0, z1, y, coul, style=UNI):
    s.poly([(x0, z0), (x1, z0), (x1, z1), (x0, z1)], (0, y, 0), (1, 0, 0), (0, 0, 1), coul, style)


def poutres(s, x0, x1, z0, z1, y, pas=1.6, le_long="z", bois=CHARPENTE, h=0.26, l=0.22):
    """Des poutres sous un plafond plat."""
    if le_long == "z":
        nb = max(1, int(round((x1 - x0) / pas)))
        for k in range(nb + 1):
            x = min(max(x0 + (x1 - x0) * k / nb, x0 + l / 2), x1 - l / 2)
            s.boite((x, y - h / 2, (z0 + z1) / 2), (l, h, z1 - z0), bois, style=BOIS, sans="zZY")
    else:
        nb = max(1, int(round((z1 - z0) / pas)))
        for k in range(nb + 1):
            z = min(max(z0 + (z1 - z0) * k / nb, z0 + l / 2), z1 - l / 2)
            s.boite(((x0 + x1) / 2, y - h / 2, z), (x1 - x0, h, l), bois, style=BOIS, sans="xXY")


# --- Les verrières, le ciel ouvert ------------------------------------------------------------------------------------------------

def _vers(pts, vers):
    """Les sommets, dans l'ordre qui fait regarder leur polygone vers le point `vers`."""
    p = [np.asarray(q, float) for q in pts]
    n = np.cross(p[1] - p[0], p[2] - p[0])
    return p if n @ (np.asarray(vers, float) - p[0]) > 0 else p[::-1]


def plan(s, pts, coul, style=UNI, vers=None, **k):
    """Un polygone plan donné par ses sommets dans l'espace. Il regarde vers (p1 - p0) × (p2 - p0), ou vers le point `vers`."""
    p = [np.asarray(q, float) for q in pts] if vers is None else _vers(pts, vers)
    u = _unit(p[1] - p[0])
    v = np.cross(_unit(np.cross(u, p[2] - p[0])), u)
    s.poly([(float((q - p[0]) @ u), float((q - p[0]) @ v)) for q in p], p[0], u, v, coul, style, **k)


def ciel_ouvert(s, pts, vers):
    """Un pan de verrière, ou le ciel au-dessus d'une ruine : on n'y voit que le ciel et ses nuages. Il regarde vers `vers`."""
    plan(s, pts, 0xFFFFFF, VITRE, vers, carte=False, ombre=False)
    l = s.lots[-1]
    p = l["p"]
    if abs(l["n"][0][1]) > 0.4:
        l["uv"] = np.stack([p[:, 0] / 6.0, 1.15 + (p[:, 2] + 40.0) / 9.0], 1)
    else:
        l["uv"] = np.stack([(p[:, 0] + p[:, 2]) / 6.0, 1.15 + p[:, 1] / 9.0], 1)


def fers(s, barres, coul=0x3A3C46, r=0.05):
    """Les fers d'une verrière, d'un garde-corps : des barres (départ, arrivée), ou (départ, arrivée, rayon)."""
    for b in barres:
        s.tube([b[0], b[1]], b[2] if len(b) > 2 else r, coul, 5, METAL)


# --- Ce qu'on expose ----------------------------------------------------------------------------------------------------------

def socle(s, x, z, l=0.9, h=0.9, p=0.9, coul=0xD8D0C0, angle=0.0, style=PIERRE):
    with s.ici((x, 0, z), angle):
        s.boite((0, 0.06, 0), (l + 0.12, 0.12, p + 0.12), fonce(coul, 0.08), style=style)
        s.boite((0, h / 2 + 0.06, 0), (l, h - 0.12, p), coul, style=style)
        s.boite((0, h - 0.03, 0), (l + 0.08, 0.06, p + 0.08), clair(coul, 0.12), style=style)
    s.solide((x, h / 2, z), (l + 0.12, h, p + 0.12), angle)


def statue(s, x, z, angle=0.0, k=1.0, y=0.0, coul=PLATRE, geste="droit", tient=None, coiffe=None, style=UNI, ventre=1.0, solide=True):
    """Un personnage de plâtre ou de pierre, debout, en longue robe ; `k` : sa taille (1 : un homme).
    geste : droit, salue, montre, bras_croises, prie, leve ; tient : livre, plume, parapluie, lunette, baguette, fromage, clef."""
    with s.ici((x, y, z), angle):
        v = ventre
        robe = [(0.0, 0.0), (0.34, 0.0), (0.33, 0.04), (0.27, 0.10), (0.23, 0.55), (0.21 * v, 0.92), (0.25 * v, 1.12), (0.23, 1.30), (0.20, 1.40), (0.085, 1.47), (0.075, 1.53)]
        s.tour((0, 0, 0), [(a * k, b * k) for a, b in robe], coul, 12, style)
        for q in range(7):                                             # les plis de la robe
            t = math.tau * (q + 0.5) / 7
            s.tube([(0.30 * k * math.cos(t), 0.10 * k, 0.30 * k * math.sin(t)), (0.235 * k * math.cos(t), 0.52 * k, 0.235 * k * math.sin(t)),
                    (0.215 * k * v * math.cos(t), 0.90 * k, 0.215 * k * v * math.sin(t))], [0.030 * k, 0.026 * k, 0.012 * k], clair(coul, 0.06), 5, style)
        s.boule((0, 1.635 * k, 0), (0.105 * k, 0.125 * k, 0.11 * k), coul, 12, 8, style)
        s.boule((0, 1.60 * k, 0.085 * k), (0.022 * k, 0.03 * k, 0.03 * k), coul, 6, 4, style)      # le nez
        epaule = {c: np.array([c * 0.215 * k, 1.36 * k, 0.0]) for c in (-1, 1)}
        mains = {}
        poses = {
            "droit": {-1: [(-0.27, 1.05, 0.04), (-0.25, 0.78, 0.10)], 1: [(0.27, 1.05, 0.04), (0.25, 0.78, 0.10)]},
            "salue": {-1: [(-0.27, 1.05, 0.04), (-0.25, 0.78, 0.10)], 1: [(0.36, 1.50, 0.06), (0.30, 1.82, 0.10)]},
            "montre": {-1: [(-0.27, 1.05, 0.04), (-0.25, 0.78, 0.10)], 1: [(0.34, 1.30, 0.22), (0.40, 1.42, 0.52)]},
            "bras_croises": {-1: [(-0.26, 1.10, 0.14), (0.02, 1.14, 0.22)], 1: [(0.26, 1.12, 0.14), (-0.02, 1.18, 0.23)]},
            "prie": {-1: [(-0.24, 1.10, 0.14), (-0.02, 1.26, 0.24)], 1: [(0.24, 1.10, 0.14), (0.02, 1.26, 0.24)]},
            "leve": {-1: [(-0.36, 1.50, 0.06), (-0.30, 1.84, 0.08)], 1: [(0.36, 1.50, 0.06), (0.30, 1.84, 0.08)]},
            "porte": {-1: [(-0.26, 1.08, 0.16), (-0.14, 1.05, 0.36)], 1: [(0.26, 1.08, 0.16), (0.14, 1.05, 0.36)]},
        }[geste]
        for c in (-1, 1):
            pts = [epaule[c]] + [np.array(q) * k for q in poses[c]]
            s.tube(pts, [0.062 * k, 0.052 * k, 0.040 * k], coul, 7, style)
            s.boule(pts[-1], 0.048 * k, coul, 7, 5, style)
            mains[c] = pts[-1]
        m = mains[1]
        if tient == "livre":
            s.boite(m + [0, 0.02 * k, 0.05 * k], (0.20 * k, 0.045 * k, 0.26 * k), coul, base=rot((1, 0, 0), -0.5), style=style)
        elif tient == "plume":
            s.tube([m, m + np.array([0.04, 0.34, 0.02]) * k], [0.008 * k, 0.03 * k], coul, 5, style)
        elif tient == "parapluie":
            s.tube([m + np.array([0, -0.55, 0]) * k, m + np.array([0, 0.55, 0]) * k], 0.012 * k, coul, 5, style)
            s.tour(m + np.array([0, 0.36, 0]) * k, [(0.42 * k, 0.0), (0.30 * k, 0.11 * k), (0.0, 0.19 * k)], coul, 10, style)
        elif tient == "lunette":
            s.tube([m, m + np.array([0.10, 0.20, 0.34]) * k], [0.030 * k, 0.050 * k], coul, 8, style)
        elif tient == "baguette":
            s.tube([m + np.array([0, -0.30, -0.06]) * k, m + np.array([0, 0.34, 0.08]) * k], [0.045 * k, 0.05 * k], coul, 7, style)
        elif tient == "fromage":
            s.tour(m + np.array([0, 0.03, 0.02]) * k, [(0.0, 0.0), (0.16 * k, 0.0), (0.17 * k, 0.05 * k), (0.16 * k, 0.10 * k), (0.0, 0.10 * k)], coul, 14, style)
        elif tient == "clef":
            s.tube([m + np.array([0, -0.26, 0]) * k, m + np.array([0, 0.10, 0]) * k], 0.016 * k, coul, 5, style)
            s.tube([m + np.array([0.06 * math.cos(t), 0.16 + 0.06 * math.sin(t), 0]) * k for t in np.linspace(0, math.tau, 9)[:-1]], 0.014 * k, coul, 5, style, True)
            s.boite(m + np.array([0.04, -0.22, 0]) * k, (0.08 * k, 0.05 * k, 0.02 * k), coul, style=style)
        if coiffe == "couronne":
            s.tour((0, 1.74 * k, 0), [(0.10 * k, 0.0), (0.115 * k, 0.07 * k), (0.10 * k, 0.07 * k), (0.09 * k, 0.0)], coul, 10, style)
            for q in range(5):
                t = math.tau * q / 5
                s.boule((0.105 * k * math.cos(t), 1.83 * k, 0.105 * k * math.sin(t)), 0.02 * k, coul, 5, 4, style)
        elif coiffe == "mitre":
            s.tour((0, 1.73 * k, 0), [(0.10 * k, 0.0), (0.11 * k, 0.10 * k), (0.0, 0.26 * k)], coul, 8, style)
        elif coiffe == "chapeau":
            s.tour((0, 1.72 * k, 0), [(0.20 * k, 0.0), (0.20 * k, 0.02 * k), (0.105 * k, 0.03 * k), (0.10 * k, 0.16 * k), (0.0, 0.17 * k)], coul, 12, style)
        elif coiffe == "voile":
            voile = [(0.24 * k, -0.10 * k), (0.165 * k, 0.10 * k), (0.138 * k, 0.22 * k), (0.090 * k, 0.285 * k), (0.0, 0.31 * k)]
            s.tour((0, 1.50 * k, 0), voile, coul, 12, style, de=math.pi * 0.93, a=math.pi * 2.07)
            s.tour((0, 1.50 * k, 0), [(r * 0.95, h - 0.004 * k) for r, h in voile[::-1]], fonce(coul, 0.08), 12, style, de=math.pi * 0.93, a=math.pi * 2.07)      # on le voit de face aussi
        elif coiffe == "bicorne":
            s.extruder([(-0.24, 0.0), (0.24, 0.0), (0.16, 0.10), (0.0, 0.16), (-0.16, 0.10)], (0, 1.72 * k, -0.07 * k), (k, 0, 0), HAUT * k, 0.14 * k, coul, style, dos=True, carte=False)
        elif coiffe == "bonnet":
            s.tour((0, 1.71 * k, 0), [(0.11 * k, 0.0), (0.10 * k, 0.08 * k), (0.03 * k, 0.20 * k), (0.0, 0.21 * k)], coul, 9, style)
            s.boule((0.0, 1.93 * k, 0.0), 0.03 * k, coul, 6, 4, style)
    if solide:
        s.colonne_solide(x, y, z, 0.30 * k, 1.8 * k)


def buste(s, x, y, z, angle=0.0, k=1.0, coul=PLATRE, coiffe=None, style=UNI):
    with s.ici((x, y, z), angle):
        s.tour((0, 0, 0), [(0.0, 0.0), (0.13 * k, 0.0), (0.12 * k, 0.03 * k), (0.07 * k, 0.07 * k), (0.07 * k, 0.12 * k), (0.21 * k, 0.20 * k), (0.23 * k, 0.33 * k), (0.18 * k, 0.40 * k), (0.07 * k, 0.44 * k), (0.065 * k, 0.50 * k)], coul, 12, style)
        s.boule((0, 0.60 * k, 0), (0.095 * k, 0.115 * k, 0.10 * k), coul, 10, 7, style)
        s.boule((0, 0.57 * k, 0.08 * k), (0.02 * k, 0.028 * k, 0.028 * k), coul, 6, 4, style)
        if coiffe == "bicorne":
            s.extruder([(-0.22, 0.0), (0.22, 0.0), (0.15, 0.09), (0.0, 0.15), (-0.15, 0.09)], (0, 0.68 * k, -0.06 * k), (k, 0, 0), HAUT * k, 0.12 * k, coul, style, dos=True, carte=False)
        elif coiffe == "bonnet":
            s.tour((0, 0.67 * k, 0), [(0.10 * k, 0.0), (0.09 * k, 0.07 * k), (0.03 * k, 0.18 * k), (0.0, 0.19 * k)], coul, 9, style)
        elif coiffe == "perruque":
            for c in (-1, 1):
                for q in range(3):
                    s.boule((c * 0.10 * k, (0.62 - 0.07 * q) * k, -0.01 * k), 0.045 * k, coul, 6, 4, style)


def cordon(s, points, h=0.95, coul=0x8C2B30):
    """Des potelets de laiton et un cordon de velours : on ne passe pas."""
    pts = [np.array([p[0], 0.0, p[1]]) for p in points]
    for p in pts:
        s.tour(p, [(0.0, 0.0), (0.15, 0.0), (0.14, 0.02), (0.022, 0.04), (0.020, h), (0.04, h + 0.02), (0.0, h + 0.06)], LAITON, 10, OR)
    for p, q in zip(pts[:-1], pts[1:]):
        s.tube([p + HAUT * (h - 0.04) + (q - p) * t - HAUT * 0.16 * math.sin(math.pi * t) for t in np.linspace(0, 1, 9)], 0.02, coul, 6, VELOURS)
        m, d = (p + q) / 2, q - p
        s.solide((m[0], 0.5, m[2]), (float(np.hypot(d[0], d[2])), 1.0, 0.12), math.atan2(-d[2], d[0]))


def vitrine(s, x, z, l=1.4, p=0.7, h=0.95, angle=0.0, bois=0x4A3326, feutre=0x2E4A3A):
    """Une vitrine de musée : le meuble, le feutre, la cloche de verre. Rend le niveau du feutre."""
    with s.ici((x, 0, z), angle):
        s.boite((0, h / 2, 0), (l, h, p), bois, style=BOIS)
        s.boite((0, h + 0.01, 0), (l - 0.06, 0.02, p - 0.06), feutre, style=VELOURS)
        for cx, cz in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            s.boite((cx * (l / 2 - 0.015), h + 0.21, cz * (p / 2 - 0.015)), (0.02, 0.40, 0.02), LAITON, style=OR)
        s.boite((0, h + 0.41, 0), (l, 0.02, p), LAITON, style=OR)
        q, o = s.repere
        c = q @ np.array([0, h + 0.21, 0]) + o
        s.fiche.setdefault("verres", []).append([round(float(k), 3) for k in c] + [l - 0.02, 0.40, p - 0.02, round(angle + math.atan2(q[0, 2], q[0, 0]), 4)])
    s.solide((x, (h + 0.42) / 2, z), (l, h + 0.42, p), angle)
    return h + 0.02


def panneau(s, x, z, angle, titre, lignes, haut=1.9, large=1.0, coul=0xF4ECD8):
    """Un panneau sur pied : un titre et quelques lignes, écrits par le jeu."""
    with s.ici((x, 0, z), angle):
        for c in (-1, 1):
            s.boite((c * (large / 2 - 0.03), haut / 2, 0), (0.05, haut, 0.05), 0x3A3C46, style=METAL)
            s.boite((c * (large / 2 - 0.03), 0.02, 0), (0.08, 0.04, 0.5), 0x3A3C46, style=METAL)
        s.boite((0, haut - 0.50, 0), (large - 0.06, 0.92, 0.03), coul)
        s.ecriteau(titre, (0, haut - 0.20, 0.02), 0.0, 30, 0x7E2B33)
        s.ecriteau(lignes, (0, haut - 0.58, 0.02), 0.0, 19, 0x291F33)
    s.solide((x, haut / 2, z), (large, haut, 0.3), angle)


# --- La collégiale Saint-Martin ---------------------------------------------------------------------------------------------------

def stmartin(s):
    """D'après les plans de Joly-Leterme (1845) et de G. H. Forsyth (1953) : nef de 21,8 m à bas-côtés et cinq arcades, croisée
    de 7,6 × 8,5 m sous sa coupole, transept de 27,6 m, chœur de 24 m à voûtes angevines et abside. 55,8 m dans œuvre."""
    oz = 14.0
    r, cx = 4.25, 51.65
    abside = [(cx + r * math.sin(a), -r * math.cos(a)) for a in np.linspace(0, math.pi, 7)]
    contour = [(0, -9.6), (22.5, -9.6), (22.5, -14.0), (31.1, -14.0), (31.1, -4.25)] + abside + [(31.1, 4.25), (31.1, 13.6), (22.5, 13.6), (22.5, 9.6), (0, 9.6)]
    nb = len(contour)
    moellon, enduit, nervure, lambris = 0xCFC6B4, 0xF1E9D6, 0xE0D2B6, 0x8A6A48
    with s.ici((0, 0, oz)):
        sol_et_tour(s, contour, 19.5, 0xC9BDA6, DALLES, (0.0, oz))
        s.fiche.update(milieu=oz, soleil=[0.30, -0.74, -0.60])
        # Le tour : les bas-côtés bas, le transept, le chœur et son abside.
        bas_cote = [(2.18 + 4.36 * k, 2.3, 4.5, 0.95, 2) for k in range(5)]
        lancettes = [(5.3, 5.4, 9.9, 1.5, 1), (14.1, 5.4, 9.9, 1.5, 1)]            # comptées depuis x = 31,1
        pans = [None] * nb
        pans[0] = (6.3, bas_cote, [])
        pans[1] = (12.6, [], [])
        pans[2] = (12.6, [(4.3, 4.6, 9.4, 1.7, 2)], [])
        # (les murs 3, 4, 11 et 12 s'arrêtent aux piliers de la croisée : ils sont bâtis plus bas, à leur vraie longueur)
        for i in range(5, 11):
            pans[i] = (12.4, [(1.1, 5.4, 9.6, 0.95, 1)] if 6 <= i <= 9 else [], [])
        pans[13] = (12.6, [(4.3, 4.6, 9.4, 1.7, 2)], [])
        pans[14] = (12.6, [], [])
        pans[15] = (6.3, [(22.5 - m, b, h, l, c) for m, b, h, l, c in bas_cote], [])
        murs(s, contour, pans, [moellon] * 4 + [TUFFEAU] * 8 + [moellon] * 4 + [moellon])
        face(s, (31.1, -14.0), (31.1, -5.45), 0, 12.6, moellon)
        face(s, (31.1, 5.45), (31.1, 13.6), 0, 12.6, moellon)
        face(s, (31.8, -4.25), (cx, -4.25), 0, 12.4, TUFFEAU, trous=[(m - 0.7, b, h, l, c) for m, b, h, l, c in lancettes])
        face(s, (cx, 4.25), (31.8, 4.25), 0, 12.4, TUFFEAU, trous=[(20.55 - m, b, h, l, c) for m, b, h, l, c in lancettes])
        # Le mur du portail : les deux bas-côtés, et le pignon de la nef.
        face(s, (0, 9.6), (0, 5.6), 0, 6.3, moellon)
        face(s, (0, 4.6), (0, -4.6), 0, 14.8, moellon, trous=[(4.6, 7.6, 10.6, 1.6, 2)])
        face(s, (0, -5.6), (0, -9.6), 0, 6.3, moellon)
        with repere_mur(s, (0, 4.6), (0, -4.6)):
            fenetre(s, 4.6, 7.6, 10.6, 1.6, 2, 0.7, pierre=TUFFEAU, petits=(2, 3), plomb=True, ciel=60.0)
        for i, liste in ((0, bas_cote), (15, [(22.5 - m, b, h, l, c) for m, b, h, l, c in bas_cote])):
            with sur_mur(s, contour, i):
                for m, b, h, l, c in liste:
                    fenetre(s, m, b, h, l, c, 0.7, pierre=TUFFEAU, petits=(1, 2), plomb=True, ciel=22.0)
        for i in (2, 13):
            with sur_mur(s, contour, i):
                fenetre(s, 4.3, 4.6, 9.4, 1.7, 2, 0.8, pierre=TUFFEAU, petits=(2, 4), plomb=True, ciel=70.0)
        for i, liste in ((4, lancettes), (11, [(20.55 - m, b, h, l, c) for m, b, h, l, c in lancettes])):
            with sur_mur(s, contour, i):
                for k, (m, b, h, l, c) in enumerate(liste):
                    vitrail(s, m, b, h, l, (0x2A50B0, 0xB8283A)[(k + i) % 2], 0.5, ciel=85.0)
        for i in range(6, 10):
            with sur_mur(s, contour, i):
                vitrail(s, 1.1, 5.4, 9.6, 0.95, (0xB8283A, 0x2A50B0, 0x2A50B0, 0xE09A2A)[i - 6], 0.45, ciel=70.0, meneau=False)
        s.soleil((0.30, -0.70, -0.64), 7.5, 0xFFF0D4, angle=0.010)
        # La nef : deux murs à cinq arcades, claveaux de brique et de tuffeau, petites fenêtres hautes, charpente.
        arcs = [(2.18 + 4.36 * k, 3.16, 3.9, 2) for k in range(5)]
        hautes = [(2.18 + 4.36 * k, 8.0, 9.9, 0.9, 2) for k in range(5)]
        for c in (-1, 1):
            a, b = ((21.8, c * 5.1), (0, c * 5.1)) if c > 0 else ((0, c * 5.1), (21.8, c * 5.1))      # la face de droite regarde la nef
            sens = [(21.8 - m if c > 0 else m, l, h, t) for m, l, h, t in arcs]
            fen = [(21.8 - m if c > 0 else m, y0, y1, l, t) for m, y0, y1, l, t in hautes]
            mur_epais(s, a, b, 1.0, 11.0, moellon, PIERRE, sens, fen, y1b=6.3, dedans=TUFFEAU)
            na, nb_ = (a[0], a[1] - c * 0.5), (b[0], b[1] - c * 0.5)
            for m, l, h, t in sens:
                claveaux(s, na, nb_, m, l, h, BRIQUE_ROUGE, TUFFEAU_CLAIR, 0.42)
            for m, y0, y1, l, t in fen:
                vitre_haute(s, na, nb_, m, y0, y1, l, t, 0.55, ciel=26.0)
            with repere_mur(s, na, nb_):
                s.moulure([(0, 6.9, 0), (21.8, 6.9, 0)], [(0.0, -0.10), (0.06, -0.05), (0.10, 0.0), (0.10, 0.07), (0.0, 0.12)], TUFFEAU, UNI, -1.0)
        toit_a_fermes(s, 0, 21.8, -4.6, 4.6, 11.0, 14.6, pas=4.36)
        for c in (-1, 1):
            z0, z1 = (5.6, 9.6) if c > 0 else (-9.6, -5.6)
            plafond(s, 0, 21.5, z0, z1, 6.2, 0xB08A5E, BOIS)
            poutres(s, 0, 21.5, z0, z1, 6.2, 2.18, "z")
            # Le bout du bas-côté : un arc vers le bras du transept.
            a, b = ((22.0, c * 9.6), (22.0, c * 5.45)) if c > 0 else ((22.0, c * 5.45), (22.0, c * 9.6))      # la face de droite regarde le transept
            mur_epais(s, a, b, 1.0, 12.6, moellon, PIERRE, [(2.0 if c > 0 else 2.15, 2.7, 4.6, 2)], y1b=6.3, dedans=TUFFEAU)
        # La croisée : quatre grands arcs à claveaux alternés, la tour, la coupole.
        croisee = [((22.4, 4.25), (22.4, -4.25), 4.25, 8.5, 14.8), ((31.2, -4.25), (31.2, 4.25), 4.25, 8.5, 12.4),
                   ((23.0, -4.85), (30.6, -4.85), 3.8, 7.6, 12.6), ((30.6, 4.85), (23.0, 4.85), 3.8, 7.6, 12.6)]
        for x in (22.4, 31.2):
            for z in (-4.85, 4.85):
                s.boite((x, 8.9, z), (1.2, 17.8, 1.2), TUFFEAU, style=PIERRE, biseau=0.0, sans="yY", solide=True)
        for a, b, m, l, dehors in croisee:                              # la face de droite de chaque mur regarde la croisée
            mur_epais(s, a, b, 1.2, 17.8, TUFFEAU, PIERRE, [(m, l, 7.2, 2)], y1b=dehors, dedans=TUFFEAU_CLAIR)
            a2, b2, long, d = _long(a, b)
            n = np.array([-d[1], d[0]])
            for cote in (1, -1):
                p, q = (a2 + n * 0.6, b2 + n * 0.6) if cote > 0 else (b2 - n * 0.6, a2 - n * 0.6)
                claveaux(s, p, q, m, l, 7.2, BRIQUE_ROUGE, TUFFEAU_CLAIR, 0.62)
        coupole(s, 23.0, 30.6, -4.25, 4.25, 14.2, 4.8, enduit)
        for x, z in ((23.0, -4.25), (30.6, -4.25), (30.6, 4.25), (23.0, 4.25)):
            s.tube([(26.8 + (x - 26.8) * t, 14.2 + 4.8 * math.sqrt(1.0 - t * t) - 0.05, z * t) for t in np.linspace(1, 0, 11)], 0.10, nervure, 6, UNI, bouts=False)
        with s.ici((26.8, 0, 0)):
            s.moulure([(-3.8, 13.9, -4.25), (3.8, 13.9, -4.25), (3.8, 13.9, 4.25), (-3.8, 13.9, 4.25)],
                      [(0.0, -0.16), (0.10, -0.08), (0.18, 0.0), (0.18, 0.10), (0.0, 0.16)], nervure, UNI, -1.0, ferme=True)
        # Les bras du transept : berceaux lambrissés, peints d'écus.
        for z0, z1 in ((-14.0, -5.45), (5.45, 13.6)):
            berceau(s, 22.5, 31.1, z0, z1, 8.6, 3.7, lambris, BOIS, "z", nu=8, nv=16, doubleaux=[z0 + (z1 - z0) * k / 4 for k in (1, 2, 3)], nervure=fonce(lambris, 0.25), r=0.07)
            for x in (22.5, 31.1):
                c = 1 if x < 25 else -1
                s.boite((x + c * 0.11, 8.55, (z0 + z1) / 2), (0.22, 0.26, z1 - z0), fonce(lambris, 0.2), style=BOIS, sans="zZ")
            for k in range(4):                                         # les écus peints à la clé de chaque travée
                z = z0 + (z1 - z0) * (k + 0.5) / 4
                ecu(s, (26.8, 12.26, z), (1, 0, 0), (0, 0, 1), 0.62, AZUR if k % 2 == 0 else ROUGE, OR_ANCIEN)
        # Le chœur : trois voûtes bombées, des colonnes engagées, l'abside et ses nervures.
        travees = [31.8, 41.0, 49.4]
        for x0, x1 in ((31.8, 41.0), (41.0, 49.4)):
            voute(s, x0, x1, -4.25, 4.25, 5.25, 4.9, 1.45, enduit, nervure, 0.13)
        voute(s, 49.4, cx, -4.25, 4.25, 5.25, 4.9, 0.6, enduit, nervure, 0.11, formerets=False)
        cle = np.array([cx, 5.25 + 4.9 + 0.2, 0.0])
        arc_ = lambda u: math.sqrt(max(0.0, 1.0 - min(1.0, abs(u)) ** 2.15))
        for (ax, az), (bx, bz) in zip(abside[:-1], abside[1:]):
            def web(u, k, ax=ax, az=az, bx=bx, bz=bz):
                w = np.array([ax + (bx - ax) * u, 0, az + (bz - az) * u])
                p = cle * [1, 0, 1] + (w - cle * [1, 0, 1]) * k
                p[1] = 5.25 + 4.9 * max(arc_(k), 0.80 * arc_(2 * u - 1) if k > 0.35 else 0) + 0.2 * (1 - k)
                return p
            s.nappe(web, 6, 8, enduit, UNI, carte=True, envers=True)
        for ax, az in abside[1:-1]:
            s.tube([cle * [1, 0, 1] + (np.array([ax, 0, az]) - cle * [1, 0, 1]) * k * 0.985 + [0, 5.25 + 4.9 * arc_(k) + 0.2 * (1 - k) - 0.07, 0] for k in np.linspace(0, 1, 13)], 0.10, nervure, 6, UNI, bouts=False)
        s.tour(cle - [0, 0.40, 0], [(0.0, 0.0), (0.12, 0.0), (0.30, 0.06), (0.33, 0.16), (0.33, 0.36)], OR_ANCIEN, 12, OR)
        for x in travees + [cx]:
            for c in (-1, 1):
                colonne(s, x + (0.22 if x < 32 else 0.0), c * 4.05, 5.3, 0.16, nervure, 0.5, 0.55, 10, solide=False)
                if x > 32:
                    # Les statues-colonnes peintes, adossées aux colonnes, sur leur console.
                    s.tour((x, 2.95, c * 3.74), [(0.0, 0.0), (0.06, 0.0), (0.20, 0.26), (0.22, 0.35), (0.0, 0.35)], nervure, 8, UNI)
                    statue(s, x, c * 3.74, 0.0 if c < 0 else math.pi, 0.74, 3.3, (0xB8A078, 0x7E8FA8, 0xA86A5A)[int(x) % 3], "prie" if c > 0 else "porte",
                           None, "couronne" if int(x) % 2 else "voile", solide=False)
        for ax, az in abside[1:-1]:
            d = _unit(np.array([cx - ax, 0, 0.0 - az]))
            colonne(s, ax + d[0] * 0.20, az + d[2] * 0.20, 5.3, 0.12, nervure, 0.45, 0.5, 8, solide=False)
        for i in (4, 11):
            with sur_mur(s, contour, i):
                s.moulure([(0.7, 4.7, 0), (20.55, 4.7, 0)], [(0.0, -0.10), (0.05, -0.05), (0.09, 0.0), (0.09, 0.06), (0.0, 0.10)], nervure, UNI, -1.0)
    return contour


def _meubler_stmartin(s, contour):
    oz = 14.0
    with s.ici((0, 0, oz)):
        # La porte, le tambour de bois, l'accueil.
        porte_chateau(s, 0.0, 3.1, 2.1)
        # Les statues de la collection, sur leurs socles, le long de la nef.
        gens = [(5.0, -3.6, "prie", None, "voile"), (5.0, 3.6, "montre", "clef", "mitre"), (9.4, -3.6, "porte", "livre", None), (9.4, 3.6, "bras_croises", None, "couronne"),
                (13.7, -3.6, "salue", None, "chapeau"), (13.7, 3.6, "droit", "baguette", "bonnet"), (18.1, -3.6, "leve", None, "voile"), (18.1, 3.6, "porte", "fromage", "mitre")]
        for k, (x, z, geste, tient, coiffe) in enumerate(gens):
            socle(s, x, z, 0.8, 0.85, 0.8, 0xD8D0C0)
            statue(s, x, z, 0.0 if z < 0 else math.pi, 1.02, 0.85, (0xE9E1D0, 0xD9CDB6, 0xE6D9C0)[k % 3], geste, tient, coiffe)
            s.lampe((x, 4.2, z * 0.55), 9.0, 0xFFD9A0, 0.12)
        # La fosse des fouilles, sous la croisée : une margelle, un garde-corps, et le noir des églises d'avant.
        with s.ici((26.8, 0, 0)):
            s.poly([(-1.5, -2.2), (1.5, -2.2), (1.5, 2.2), (-1.5, 2.2)], (0, 0.012, 0), (0, 0, 1), (1, 0, 0), 0x2A2630, CIMENT, carte=False)
            for q in range(7):
                s.boite((-1.9 + 0.62 * q, 0.035, -0.3 + 0.5 * math.sin(q * 2.1)), (0.5, 0.05, 0.34), (0x6E665C, 0x8A8070, 0x5E5850)[q % 3], 0.5 * q, PIERRE)
            for a, b in (((-2.3, -1.6), (2.3, -1.6)), ((2.3, -1.6), (2.3, 1.6)), ((2.3, 1.6), (-2.3, 1.6)), ((-2.3, 1.6), (-2.3, -1.6))):
                m = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
                l = math.hypot(b[0] - a[0], b[1] - a[1])
                long_x = abs(b[0] - a[0]) > 0.1
                s.boite((m[0], 0.11, m[1]), (l + 0.2, 0.22, 0.2) if long_x else (0.2, 0.22, l + 0.2), TUFFEAU, style=PIERRE)
                s.boite((m[0], 0.98, m[1]), (l, 0.05, 0.05) if long_x else (0.05, 0.05, l), 0x3A3C46, style=METAL)
                for q in range(int(l / 0.9) + 1):
                    t = q / max(1, int(l / 0.9))
                    s.tube([(a[0] + (b[0] - a[0]) * t, 0.22, a[1] + (b[1] - a[1]) * t), (a[0] + (b[0] - a[0]) * t, 0.98, a[1] + (b[1] - a[1]) * t)], 0.018, 0x3A3C46, 5, METAL)
        s.solide((26.8, 0.5, oz * 0), (4.7, 1.0, 3.3))
        # Dans le chœur : l'autel de pierre, deux cierges, la Vierge au sourire en coin.
        s.boite((48.6, 0.10, 0), (6.6, 0.20, 7.6), 0xDDD2BC, style=DALLES, biseau=0.03, solide=True)
        autel(s, 50.2, 0, 2.4, 1.0, 0.95, 0.20, 0x35466E)
        for c in (-1, 1):
            cierge(s, 49.4, c * 2.0, 0.20, 1.2, 9.0, perso=0.5)
        socle(s, 53.6, 0, 0.9, 1.3, 0.9, TUFFEAU)
        statue(s, 53.6, 0, -math.pi / 2, 1.15, 1.3, 0xEFE6D2, "porte", None, "couronne")
        s.lampe((52.4, 4.6, 0), 14.0, 0xFFD9A0, 0.15)
        # Les bancs, les cartels, la lumière du soir.
        for x in (36.0, 40.5, 45.0):
            for c in (-1, 1):
                banc_eglise(s, x, c * 2.2, 2.6)
        for x, z, a, titre, texte in CARTELS_STMARTIN:
            cartel(s, x, z, a, titre, texte)
        for x in (5.5, 16.3):
            lustre_couronne(s, x, 6.6, 0, 11.0, 0.9, 10, 5.0, FER, METAL, perso=0.6)
        lustre_couronne(s, 26.8, 8.2, 0, 19.0, 1.1, 12, 6.0, FER, METAL, perso=0.6)
        lustre_couronne(s, 40.8, 6.2, 0, 11.4, 0.9, 10, 5.0, OR_ANCIEN, OR, perso=0.6)
        for z in (-9.7, 9.5):
            s.lampe((26.8, 5.0, z), 26.0, 0xFFC98A, 0.2, perso=0.5)
        for c in (-1, 1):
            for x in (4.4, 13.1, 19.6):
                s.lampe((x, 3.6, c * 7.6), 9.0, 0xFFC98A, 0.12, perso=0.35 if x > 5 else 0.0)


CARTELS_STMARTIN = [
    (4.2, 2.6, -math.pi / 2, "Collégiale Saint-Martin", "Des églises l'une sur l'autre\ndepuis le Ve siècle.\nCelle-ci a gagné."),
    (20.4, -3.2, -math.pi / 2, "Les grands arcs", "Brique, tuffeau, brique, tuffeau.\nXe siècle. Personne n'a osé\nchanger l'ordre depuis."),
    (23.9, -2.7, -math.pi / 2, "La fosse", "Dessous : les églises d'avant.\nOn les fouille depuis 1988.\nElles ne sont pas pressées."),
    (26.8, -9.6, 0.0, "Le lambris", "Berceau de bois peint vers 1470,\naux armes de Yolande d'Aragon,\nla mère du roi René."),
    (33.2, 3.0, -math.pi / 2, "Le chœur", "XIIe siècle. Voûtes bombées :\non dit « angevines »,\net on a bien raison."),
    (52.1, -1.7, -math.pi / 2 + 0.4, "Vierge au sourire en coin", "Elle sait quelque chose.\nElle ne dira rien."),
]


def collegiale(s):
    contour = stmartin(s)
    _meubler_stmartin(s, contour)


# --- L'abbatiale Toussaint ---------------------------------------------------------------------------------------------------------

def depart_de_voute(s, x, z, y, vers, coul, r=0.10, long=1.25, eventail=0.8):
    """Ce qui reste d'une voûte tombée : au-dessus du chapiteau, trois bouts de nervures qui partent et s'arrêtent net."""
    d0 = _unit(np.array([vers[0], 0.0, vers[1]]))
    cote = np.cross(d0, HAUT)
    for a in (-eventail, 0.0, eventail):
        d = _unit(d0 * math.cos(a) + cote * math.sin(a))
        pts = [np.array([x, y, z]) + d * long * 0.9 * (1 - math.cos(t)) + HAUT * long * math.sin(t) for t in np.linspace(0, 1.05, 6)]
        s.tube(pts, r, coul, 6, UNI)


def fronton(s, x, z, angle, large, haut, coul, gens):
    """Un fronton posé à terre sur son socle : le triangle, sa corniche, et ceux qu'on y a couchés."""
    with s.ici((x, 0, z), angle):
        s.boite((0, 0.45, 0), (large + 0.5, 0.9, 1.3), fonce(coul, 0.10), style=PIERRE)
        s.poly([(-large / 2, 0), (large / 2, 0), (0, haut)], (0, 0.9, -0.42), (1, 0, 0), HAUT, fonce(coul, 0.05), UNI, carte=True)
        for c in (-1, 1):
            p, q = np.array([c * (large / 2 + 0.2), 0.9, 0.0]), np.array([0.0, 0.9 + haut + 0.2 * haut / (large / 2), 0.0])
            d = q - p
            s.boite((p + q) / 2 - [0, 0.0, 0.05], (float(np.linalg.norm(d)), 0.26, 0.95), coul, style=PIERRE, base=rot((0, 0, 1), math.atan2(d[1], d[0])))
        for (dx, k, geste, tient, coiffe) in gens:
            statue(s, dx, 0.0, 0.0, k, 0.9, clair(coul, 0.05), geste, tient, coiffe, solide=False)
    s.solide((x, (0.9 + haut) / 2, z), (large + 0.5, 0.9 + haut, 1.3), angle)


def abbatiale(s):
    """D'après le plan de l'abbatiale Toussaint dressé par l'architecte Chauliat : nef unique de 19,7 m sur 9,76 (quatre travées),
    transept de 19,3 m à deux fines colonnes, chœur de 15,1 m à chevet plat. 44,56 m dans œuvre. Les voûtes sont tombées en 1815 :
    il en reste les départs. Depuis 1984 une verrière couvre le tout."""
    oz, H, F = 10.0, 15.0, 19.4
    xt0, xt1, xe, d, dt = 19.7, 29.46, 44.56, 4.88, 9.65
    xc = (xt0 + xt1) / 2
    contour = [(0, -d), (xt0, -d), (xt0, -dt), (xt1, -dt), (xt1, -d), (xe, -d), (xe, d), (xt1, d), (xt1, dt), (xt0, dt), (xt0, d), (0, d)]
    pierre, nervure, ardoise = 0xEFE7D4, 0xE2D6BC, 0x5E5C66
    with s.ici((0, 0, oz)):
        sol_et_tour(s, contour, F + 0.1, ardoise, DALLES, (0.0, oz))
        s.fiche.update(milieu=oz, soleil=[0.25, -0.80, -0.55])
        t = xt0 / 4
        nef = [(t * (k + 0.5), 5.2, 12.2, 1.5, 1) for k in range(4)]
        tc = (xe - xt1) / 3
        choeur = [(tc * (k + 0.5), 5.2, 12.2, 1.5, 1) for k in range(3)]
        chevet = [(2.3, 5.0, 11.2, 1.3, 1), (4.88, 5.0, 12.9, 1.7, 1), (7.46, 5.0, 11.2, 1.3, 1)]
        bras = [(4.88, 5.0, 12.6, 2.4, 1)]
        pignon = [(4.88, 7.6, 12.6, 2.2, 1)]
        baies = {0: nef, 2: bras, 4: choeur, 5: chevet, 6: [(xe - xt1 - m, b, h, l, c) for m, b, h, l, c in choeur],
                 10: [(xt0 - m, b, h, l, c) for m, b, h, l, c in nef], 11: pignon}
        murs(s, contour, [(H, baies.get(i, []), []) for i in range(12)], pierre)
        for i, liste in baies.items():
            with sur_mur(s, contour, i):
                for m, b, h, l, c in liste:
                    fenetre(s, m, b, h, l, c, 0.75, pierre=TUFFEAU_CLAIR, petits=(2 if l < 2 else 3, 7), plomb=True, ciel=30.0 if i != 5 else 50.0, decale=0.3 * i)
        with sur_mur(s, contour, 8):                                    # la rose du bras sud
            rosace(s, 4.88, 9.6, 2.5, 0x2A50B0)
        # Les pignons, au-dessus des murs.
        for a, b in (((0, -d), (0, d)), ((xe, -d), (xe, d)), ((xt0, -dt), (xt1, -dt)), ((xt0, dt), (xt1, dt))):
            m = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
            plan(s, [(a[0], H, a[1]), (b[0], H, b[1]), (m[0], F, m[1])], pierre, PIERRE, (xc, 10.0, 0.0))
        # La verrière : deux versants sur la nef et le chœur, deux sur chaque bras, et leur rencontre au-dessus de la croisée.
        dedans = (xc, 2.0, 0.0)
        C = (xc, F, 0.0)
        for x0, x1 in ((0.0, xt0), (xt1, xe)):
            for c in (-1, 1):
                ciel_ouvert(s, [(x0, H, c * d), (x1, H, c * d), (x1, F, 0), (x0, F, 0)], dedans)
        for c in (-1, 1):
            for x in (xt0, xt1):
                ciel_ouvert(s, [(x, H, c * dt), (x, H, c * d), (xc, F, c * d), (xc, F, c * dt)], dedans)
                ciel_ouvert(s, [(x, H, c * d), (x, F, 0), C], dedans)
                ciel_ouvert(s, [(x, H, c * d), (xc, F, c * d), C], dedans)
        barres = [((0, F - 0.06, 0), (xe, F - 0.06, 0), 0.08), ((xc, F - 0.06, -dt), (xc, F - 0.06, dt), 0.08)]
        for x in (xt0, xt1):
            for c in (-1, 1):
                barres.append(((x, H, c * d), (xc, F - 0.05, 0), 0.07))
        for x0, x1, nb in ((0.0, xt0, 8), (xt1, xe, 6)):
            for k in range(nb + 1):
                x = x0 + (x1 - x0) * k / nb
                for c in (-1, 1):
                    barres.append(((x, H, c * d), (x, F - 0.05, 0), 0.05 if k % 2 else 0.07))
                if k % 2 == 0 and 0 < k < nb:
                    barres.append(((x, H + 0.05, -d), (x, H + 0.05, d), 0.035))
            for c in (-1, 1):
                for f in (1 / 3, 2 / 3):
                    barres.append(((x0, H + (F - H) * f, c * d * (1 - f)), (x1, H + (F - H) * f, c * d * (1 - f)), 0.04))
        for c in (-1, 1):
            for k in range(1, 4):
                z = c * (d + (dt - d) * k / 4)
                for x in (xt0, xt1):
                    barres.append(((x, H, z), (xc, F - 0.05, z), 0.05))
            for x in (xt0, xt1):
                for f in (1 / 3, 2 / 3):
                    barres.append(((x + (xc - x) * f, H + (F - H) * f, c * d), (x + (xc - x) * f, H + (F - H) * f, c * dt), 0.04))
        fers(s, barres)
        s.soleil((0.25, -0.80, -0.55), 6.5, 0xFFF2DC, angle=0.012)
        for x, z, c in ((5.0, 0, 7.5), (14.7, 0, 7.5), (xc, 0, 8.0), (xc, -7.3, 4.2), (xc, 7.3, 4.2), (33.2, 0, 7.0), (40.8, 0, 7.0)):
            s.ciel((x, F + 0.4, z), (0, -1, 0), c, c, 7.0 * c * c, 0xD8E6FF)
        # Les départs des voûtes tombées : une colonnette par travée, son chapiteau, trois bouts de nervures.
        for x in [t * k for k in range(1, 4)] + [xt1 + tc * k for k in range(1, 3)]:
            for c in (-1, 1):
                colonne(s, x, c * (d - 0.17), 7.0, 0.13, nervure, 0.5, 0.5, 10, solide=False)
                depart_de_voute(s, x, c * (d - 0.17), 7.0, (0, -c), nervure)
        for x, z, vx, vz in ((0.17, -d + 0.17, 1, 1), (0.17, d - 0.17, 1, -1), (xe - 0.17, -d + 0.17, -1, 1), (xe - 0.17, d - 0.17, -1, -1),
                             (xt0 + 0.17, -dt + 0.17, 1, 1), (xt1 - 0.17, -dt + 0.17, -1, 1), (xt0 + 0.17, dt - 0.17, 1, -1), (xt1 - 0.17, dt - 0.17, -1, -1)):
            colonne(s, x, z, 7.0, 0.13, nervure, 0.5, 0.5, 10, solide=False)
            depart_de_voute(s, x, z, 7.0, (vx, vz), nervure, eventail=0.55)
        # Les deux fines colonnes du transept, seules debout au milieu.
        for c in (-1, 1):
            colonne(s, xc, c * d, 7.2, 0.20, nervure, 0.6, 0.6, 14)
            for vx, vz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                depart_de_voute(s, xc, c * d, 7.2, (vx, vz), nervure, long=1.3, eventail=0.5)
        for x, z, vx, vz in ((xt0, -d, 1, -1), (xt0, d, 1, 1), (xt1, -d, -1, -1), (xt1, d, -1, 1)):      # les angles de la croisée
            colonne(s, x + vx * 0.2, z + vz * 0.2, 7.0, 0.16, nervure, 0.5, 0.55, 12, solide=False)
            depart_de_voute(s, x + vx * 0.2, z + vz * 0.2, 7.0, (vx, -vz), nervure, eventail=0.7)
        for i in range(12):
            with sur_mur(s, contour, i):
                long = float(np.hypot(*(np.subtract(contour[(i + 1) % 12], contour[i]))))
                s.moulure([(0, 4.4, 0), (long, 4.4, 0)], [(0.0, -0.09), (0.05, -0.04), (0.08, 0.0), (0.08, 0.05), (0.0, 0.09)], nervure, UNI, -1.0)
    return contour


GRANDS_PLATRES = [
    # x, z, taille, geste, ce qu'il tient, coiffe, ventre, titre, texte du cartel
    (4.9, -2.9, 2.3, "bras_croises", None, "bicorne", 1.25, "Le Général Ronflant", "Vainqueur de trois siestes\ndécisives. Plâtre, 1831."),
    (4.9, 2.9, 2.2, "leve", "parapluie", "chapeau", 1.0, "L'Inventeur du Parapluie à Trous", "« Il laisse passer l'air. »\nBrevet refusé. Deux fois."),
    (9.85, -2.9, 2.4, "montre", "clef", "couronne", 1.1, "Le Roi qui Cherchait ses Clefs", "Elles étaient dans sa main.\nRègne : onze minutes."),
    (9.85, 2.9, 2.2, "porte", "fromage", "voile", 1.3, "La Dame au Fromage", "Allégorie du plateau.\nNe pas approcher en août."),
    (14.8, -2.9, 2.3, "salue", None, "chapeau", 1.45, "Le Maire Perpétuel", "Inauguré quatorze fois.\nIl salue encore."),
    (14.8, 2.9, 2.2, "porte", "plume", "bonnet", 0.9, "Le Poète à la Plume Molle", "Auteur d'un vers célèbre.\nOn a perdu lequel."),
    (24.58, -7.4, 2.1, "montre", "lunette", "bonnet", 1.0, "L'Astronome Distrait", "Il a découvert la Lune\nun mardi. Elle y était déjà."),
    (24.58, 7.4, 2.1, "prie", None, "mitre", 1.2, "L'Évêque Gourmand", "Sa devise : « Encore. »\nPlâtre et un peu de sauce."),
]

CARTELS_TOUSSAINT = [
    (2.6, 3.4, -math.pi / 2, "Galerie des Grands Plâtres", "Les grands hommes d'Angers.\nCeux que personne\nn'a jamais commandés."),
    (17.6, 0.9, -math.pi / 2, "Abbatiale Toussaint", "XIIIe siècle. Les voûtes sont\ntombées en 1815. Depuis 1984,\nun toit de verre : il tient."),
    (22.9, -4.2, 0.6, "Les fines colonnes", "Elles portaient les voûtes.\nIl n'y a plus de voûtes.\nElles restent, par politesse."),
    (27.6, 8.2, math.pi, "La rose", "Elle regarde au sud.\nLe soleil passe à travers\net se déguise en confettis."),
    (39.3, -1.6, -math.pi / 2, "Le fronton", "« Aux grands ronfleurs,\nla patrie reconnaissante. »"),
    (31.4, 3.9, math.pi, "Quarante inconnus célèbres", "Chacun a son buste.\nAucun n'a son nom."),
]


def toussaint(s):
    contour = abbatiale(s)
    oz = 10.0
    socle_c = 0x8C8478
    with s.ici((0, 0, oz)):
        porte_chateau(s, 0.0, 3.2, 2.2)
        for k, (x, z, taille, geste, tient, coiffe, ventre, titre, texte) in enumerate(GRANDS_PLATRES):
            vers = (-0.45 if z < 0 else math.pi + 0.45) if abs(z) < 5 else (0.0 if z < 0 else math.pi)      # tournés vers qui entre
            socle(s, x, z, 1.7, 1.2, 1.7, socle_c)
            statue(s, x, z, vers, taille, 1.2, (0xF4F0E6, 0xEFE9DC, 0xF2EDE2)[k % 3], geste, tient, coiffe, ventre=ventre)
            c = 1 if z < 0 else -1
            cartel(s, x + 1.5, z + c * 1.25, 0.0 if z < 0 else math.pi, titre, texte)
            s.lampe((x, 6.4, z + c * 1.6), 34.0, 0xFFE2B8, 0.2, perso=0.3)
        # Sous la croisée : le Grand Homme Inconnu, le plus grand de tous.
        xc = 24.58
        socle(s, xc, 0, 2.6, 1.5, 2.6, socle_c)
        statue(s, xc, 0, -math.pi / 2, 3.3, 1.5, 0xF6F2E8, "salue", None, None, ventre=1.15)
        cartel(s, xc - 2.3, 1.2, -math.pi / 2, "Le Grand Homme Inconnu", "6 mètres. On ne sait pas\nqui c'est. Il a l'air content\nd'être là.")
        for dx, dz in ((-3.2, -3.2), (-3.2, 3.2), (3.2, -3.2), (3.2, 3.2)):
            s.lampe((xc + dx, 8.0, dz), 46.0, 0xFFE2B8, 0.25, perso=0.3)
        # Dans le chœur : le fronton, et les quarante bustes sur leurs tablettes.
        fronton(s, 42.6, 0, -math.pi / 2, 7.4, 2.5, 0xEDE6D6,
                [(0.0, 1.25, "leve", None, "couronne"), (-1.05, 0.95, "bras_croises", None, "bicorne"), (1.05, 0.95, "porte", "livre", "voile"),
                 (-2.0, 0.62, "prie", None, "bonnet"), (2.0, 0.62, "salue", None, "chapeau")])
        s.lampe((39.6, 5.0, 0), 40.0, 0xFFE2B8, 0.25, perso=0.3)
        coiffes = (None, "perruque", "bicorne", None, "bonnet", "perruque", None, "bonnet", "bicorne", None)
        for c in (-1, 1):
            for rang, y in enumerate((1.25, 2.15)):
                s.boite((35.5, y - 0.03, c * (4.88 - 0.22)), (9.6, 0.06, 0.44), 0x4A3A2E, style=BOIS)
                for k in range(10):
                    buste(s, 31.2 + 0.955 * k, y, c * (4.88 - 0.24), 0.0 if c < 0 else math.pi, (0.82, 0.9, 0.78)[(k + rang) % 3], (0xF2EEE4, 0xECE6D8)[(k + rang) % 2],
                          coiffes[(k * 3 + rang * 4 + (c > 0)) % 10])
            for x in (31.4, 35.5, 39.6):
                s.boite((x, 0.61, c * (4.88 - 0.20)), (0.08, 1.22, 0.36), 0x4A3A2E, style=BOIS)
            s.solide((35.5, 1.3, c * (4.88 - 0.25)), (9.7, 2.6, 0.5))
            s.lampe((35.5, 4.6, c * 3.0), 26.0, 0xFFE2B8, 0.2)
        for x in (33.0, 37.2):
            banc_musee(s, x, 0.0, True)
        for x, z in ((2.2, -3.6), (17.4, -3.4), (27.4, -7.8)):
            banc_musee(s, x, z, x < 20)
        for x, z, a, titre, texte in CARTELS_TOUSSAINT:
            cartel(s, x, z, a, titre, texte)


# --- L'église de la Trinité ---------------------------------------------------------------------------------------------------------

def niche(s, a, b, m, large, haut, droit, coul, fond=None, sol=None, nu=12):
    """Une niche creusée dans un mur, à droite de a → b : deux piédroits, le fond en demi-cercle, le cul-de-four.
    `sol` : la couleur de son dallage, quand la niche sort du tour de la salle."""
    r = large / 2
    y0 = haut - r
    fond = coul if fond is None else fond
    tour = lambda u: math.pi * (1 - u)
    with repere_mur(s, a, b):
        if droit > 0.01:
            s.rect((m - r, 0, -droit), (0, y0, 0), (0, 0, droit), coul, PIERRE)
            s.rect((m + r, 0, -droit), (0, 0, droit), (0, y0, 0), coul, PIERRE)
            s.nappe(lambda u, v: (m + r * math.cos(tour(u)), y0 + r * math.sin(tour(u)), -droit * (1 - v)), nu, 2, coul, PIERRE, carte=True)
        s.nappe(lambda u, v: (m + r * math.cos(tour(u)), y0 * v, -droit - r * math.sin(tour(u))), nu, 4, fond, PIERRE, carte=True)
        s.nappe(lambda u, v: (m + r * math.cos(v * math.pi / 2) * math.cos(tour(u)), y0 + r * math.sin(v * math.pi / 2),
                              -droit - r * math.cos(v * math.pi / 2) * math.sin(tour(u))), nu, 6, fond, UNI, carte=True)
        if sol is not None:
            bord = [(m - r, 0.0), (m + r, 0.0)] + [(m + r * math.cos(t), droit + r * math.sin(t)) for t in np.linspace(0, math.pi, nu + 1)]
            s.poly(bord, (0, 0.004, 0), (1, 0, 0), (0, 0, -1), sol, DALLES)


def niche_au_sol(a, b, m, large, droit, nu=6):
    """Le tour d'une niche dans le plan, pour le contour de la salle : du pied gauche au pied droit."""
    a, b, _, d = _long(a, b)
    n = np.array([-d[1], d[0]])                                        # vers la salle ; la niche s'enfonce à l'opposé
    r = large / 2
    pts = [(m - r, 0.0), (m - r, droit)] + [(m + r * math.cos(t), droit + r * math.sin(t)) for t in np.linspace(math.pi, 0, nu + 1)[1:-1]] + [(m + r, droit), (m + r, 0.0)]
    return [tuple(a + d * u - n * w) for u, w in pts]


def voute_double(s, x0, x1, z0, z1, y0, haut, bombe, h_cote, d_faible, enduit, nervure, r=0.14, cle=OR_ANCIEN, nu=16, nv=9):
    """Une grande voûte angevine sur une travée double, à huit nervures : sur chaque long côté deux formerets, et entre eux la
    pile faible, dont le chapiteau est plus haut de `d_faible` ; la lierne qui traverse la nef retombe dessus."""
    cx, cz, a, b = (x0 + x1) / 2, (z0 + z1) / 2, (x1 - x0) / 2, (z1 - z0) / 2
    arc = lambda u: math.sqrt(max(0.0, 1.0 - min(1.0, abs(u)) ** 2.15))
    cote = lambda u: d_faible * (1 - abs(u)) + h_cote * arc(2 * abs(u) - 1)

    def p(u, v):
        return np.array([cx + u * a, y0 + max(haut * arc(v), cote(u)) + bombe * (1 - u * u) * (1 - v * v), cz + v * b])
    for sens in (-1, 1):
        s.nappe(lambda t, k, c=sens: p((2 * t - 1) * k, c * k), nu, nv, enduit, UNI, carte=True, envers=sens < 0)
        s.nappe(lambda t, k, c=sens: p(c * k, (2 * t - 1) * k), nu // 2, nv, enduit, UNI, carte=True, envers=sens > 0)
    for sens in (-1, 1):
        s.tube([p(t, t * sens) - [0, r * 0.35, 0] for t in np.linspace(-1, 1, 33)], r, nervure, 7, UNI, bouts=False)
        s.tube([p(t, sens * 0.985) for t in np.linspace(-1, 1, 33)], r * 0.7, nervure, 6, UNI, bouts=False)
    s.tube([p(0, t) - [0, r * 0.3, 0] for t in np.linspace(-1, 1, 25)], r * 0.8, nervure, 7, UNI, bouts=False)
    s.tube([p(t, 0) - [0, r * 0.3, 0] for t in np.linspace(-1, 1, 25)], r * 0.8, nervure, 7, UNI, bouts=False)
    y = y0 + haut + bombe
    s.tour((cx, y - 0.42, cz), [(0.0, 0.0), (0.12, 0.0), (0.32, 0.06), (0.37, 0.15), (0.37, 0.38)], cle, 14, OR)
    return y


def escalier_vis(s, x, z, r=1.15, h=4.2, marches=18, bois=0x6E4A2C, tours=1.0, depart=0.0):
    """Un escalier à vis en bois : le noyau, les marches en éventail, la rampe et ses balustres."""
    s.tour((x, 0, z), [(0.0, 0.0), (0.17, 0.0), (0.13, 0.10), (0.11, h + 1.0), (0.16, h + 1.06), (0.0, h + 1.22)], bois, 10, BOIS)
    pas = h / marches
    rampe = []
    for k in range(marches):
        a = depart + math.tau * tours * k / marches
        with s.ici((x, pas * (k + 1), z), a):
            s.boite((r / 2 + 0.05, -0.03, 0), (r, 0.06, 0.36), bois, style=BOIS)
            s.boite((r / 2 + 0.05, -pas / 2 - 0.03, -0.16), (r, pas, 0.03), fonce(bois, 0.15), style=BOIS)
            s.tube([(r, 0, 0), (r, 0.9, 0)], 0.025, bois, 5, BOIS)
        rampe.append((x + r * math.cos(a), pas * (k + 1) + 0.92, z - r * math.sin(a)))
    s.tube(rampe, 0.04, fonce(bois, 0.1), 6, BOIS)
    s.colonne_solide(x, 0, z, r + 0.1, h)


def eglise_trinite(s):
    """D'après le plan de l'architecte Enguehard et les coupes de Joly-Leterme (1862) : une nef unique de 47,6 m, large de
    10,7 m entre les piles, sept niches en cul-de-four de chaque côté dans l'épaisseur des murs, trois grandes voûtes
    angevines à huit nervures (22 m à la clé) ; puis le chœur, plus bas : la croisée sous sa coupole et le clocher, deux
    bras courts, l'abside. 62 m dans œuvre. Le sol de la nef est en vrai 1,5 m sous le seuil : ici il est de plain-pied."""
    oz = 9.0
    L, d, T = 47.6, 5.35, 6.8                                           # la nef, sa demi-largeur, une travée
    y0, H = 12.3, 19.8
    xa, xb, c2 = 48.6, 55.8, 3.6                                         # la croisée
    bras = 8.6
    ra, xr = 3.6, 58.4
    nord, sud = ((0, -d), (L, -d)), ((L, d), (0, d))
    centres = [T * (k + 0.5) for k in range(7)]
    contour = [(0, -d)]
    for m in centres:
        contour += niche_au_sol(*nord, m, 4.5, 1.05)
    contour += [(L, -d), (L, -c2), (xa, -c2), (xa, -bras), (xb, -bras), (xb, -c2), (xr, -c2)]
    contour += [(xr + ra * math.sin(t), -ra * math.cos(t)) for t in np.linspace(0, math.pi, 9)[1:-1]]
    contour += [(xr, c2), (xb, c2), (xb, bras), (xa, bras), (xa, c2), (L, c2), (L, d)]
    for m in centres:
        contour += niche_au_sol(*sud, m, 4.5, 1.05)
    contour += [(0, d)]
    pierre, creux, enduit, nervure = 0xE9DFC8, 0xDDD2BA, 0xF1E9D6, 0xD9C9A8
    with s.ici((0, 0, oz)):
        sol_et_tour(s, contour, 22.6, 0xC4B8A2, DALLES, (0.0, oz))
        s.fiche.update(milieu=oz, soleil=[0.25, -0.72, -0.64])
        s.soleil((0.25, -0.72, -0.64), 7.0, 0xFFF0D4, angle=0.010)
        # La nef : deux murs à sept niches, les fenêtres hautes, le bandeau.
        teintes = (0x2A50B0, 0xB8283A, 0xE09A2A)
        for cote, (a, b) in enumerate((nord, sud)):
            ms = centres if cote == 0 else [L - m for m in centres]
            face(s, a, b, 0, H, pierre, PIERRE, trous=[(m, 10.0, 17.0, 1.6, 2) for m in ms], arcs=[(m, 4.5, 8.1, 2) for m in ms])
            for k, m in enumerate(ms):
                niche(s, a, b, m, 4.5, 8.1, 1.05, creux, pierre)
            with repere_mur(s, a, b):
                for k, m in enumerate(ms):
                    vitrail(s, m, 10.0, 17.0, 1.6, teintes[(k + cote) % 3], 0.8, cintre=2, ciel=55.0)
                    s.tube([(m + 2.5 * math.cos(t), 8.1 - 2.25 + 2.5 * math.sin(t), 0.02) for t in np.linspace(0, math.pi, 17)], 0.11, nervure, 6, UNI, bouts=False)
                s.moulure([(0, 8.8, 0), (L, 8.8, 0)], [(0.0, -0.12), (0.07, -0.06), (0.12, 0.0), (0.12, 0.08), (0.0, 0.14)], nervure, UNI, -1.0)
                # Les piles : fortes (trois colonnes, chapiteaux à 12,3 m) et faibles (une colonnette, plus haute).
                for k in range(8):
                    x = T * k if cote == 0 else L - T * k
                    x = min(max(x, 0.3), L - 0.3)
                    if k % 2 == 1 or k == 0:
                        for dx, rr in ((0.0, 0.24), (-0.42, 0.15), (0.42, 0.15)):
                            colonne(s, x + dx, 0.26 if dx == 0 else 0.17, y0 + 0.05, rr, nervure, 0.7, 0.75, 12, solide=False)
                    else:
                        colonne(s, x, 0.17, y0 + 2.55, 0.15, nervure, 0.6, 0.6, 10, solide=False)
        # Le mur du portail, sa grande baie.
        face(s, (0, d), (0, -d), 0, H, pierre, PIERRE, trous=[(d, 9.6, 16.4, 2.4, 2)])
        with repere_mur(s, (0, d), (0, -d)):
            vitrail(s, d, 9.6, 16.4, 2.4, 0x2A50B0, 0.8, cintre=2, ciel=80.0)
        # Les voûtes : une demi-travée à l'ouest, puis les trois grandes.
        voute(s, 0, T, -d, d, y0, 6.9, 1.5, enduit, nervure, 0.13)
        for k in range(3):
            voute_double(s, T * (1 + 2 * k), T * (3 + 2 * k), -d, d, y0, 6.9, 2.8, 4.75, 2.5, enduit, nervure)
        arc_ = lambda u: math.sqrt(max(0.0, 1.0 - min(1.0, abs(u)) ** 2.15))
        for x in (T, 3 * T, 5 * T):                                     # les doubleaux, d'une pile forte à l'autre
            s.tube([(x, y0 + 6.9 * arc_(v) - 0.12, v * d) for v in np.linspace(-1, 1, 33)], 0.28, nervure, 8, UNI, bouts=False)
        # Le fond de la nef : le grand arc du chœur.
        face(s, (L, -d), (L, -c2 - 1.0), 0, H, pierre)
        face(s, (L, c2 + 1.0), (L, d), 0, H, pierre)
        for x, h in ((xa - 0.5, 22.0), (xb + 0.5, 15.3)):
            for c in (-1, 1):
                s.boite((x, h / 2, c * (c2 + 0.5)), (1.0, h, 1.0), pierre, style=PIERRE, biseau=0.0, sans="yY", solide=True)
        croisee = [((xa - 0.5, c2), (xa - 0.5, -c2), c2, 2 * c2, 13.0, H), ((xb + 0.5, -c2), (xb + 0.5, c2), c2, 2 * c2, 12.3, 13.4),
                   ((xa, -c2 - 0.5), (xb, -c2 - 0.5), c2, 5.2, 9.8, 11.2), ((xb, c2 + 0.5), (xa, c2 + 0.5), c2, 5.2, 9.8, 11.2)]
        for a, b, m, l, h, dehors in croisee:                           # la face de droite de chaque mur regarde la croisée
            mur_epais(s, a, b, 1.0, 15.3, pierre, PIERRE, [(m, l, h, 2)], y1b=dehors, dedans=creux)
        coupole(s, xa, xb, -c2, c2, 11.6, 3.7, enduit)
        with s.ici(((xa + xb) / 2, 0, 0)):
            s.moulure([(-c2, 11.35, -c2), (c2, 11.35, -c2), (c2, 11.35, c2), (-c2, 11.35, c2)],
                      [(0.0, -0.14), (0.09, -0.07), (0.15, 0.0), (0.15, 0.09), (0.0, 0.14)], nervure, UNI, -1.0, ferme=True)
        # Les deux bras, courts, et leur absidiole à l'est.
        for c in (-1, 1):
            z0, z1 = (c2 + 1.0, bras) if c > 0 else (-bras, -c2 - 1.0)
            berceau(s, xa, xb, z0, z1, 7.4, 3.6, enduit, UNI, "z", nu=4, nv=14)
            if c < 0:
                face(s, (xa, -c2 - 1.0), (xa, -bras), 0, 11.2, pierre)
                face(s, (xa, -bras), (xb, -bras), 0, 11.2, pierre, trous=[(3.6, 4.4, 8.4, 1.3, 2)])
                est = ((xb, -bras), (xb, -c2 - 1.0))
                with repere_mur(s, (xa, -bras), (xb, -bras)):
                    vitrail(s, 3.6, 4.4, 8.4, 1.3, 0xE09A2A, 0.7, cintre=2, ciel=40.0)
            else:
                face(s, (xa, bras), (xa, c2 + 1.0), 0, 11.2, pierre)
                face(s, (xb, bras), (xa, bras), 0, 11.2, pierre, trous=[(3.6, 4.4, 8.4, 1.3, 2)])
                est = ((xb, c2 + 1.0), (xb, bras))
                with repere_mur(s, (xb, bras), (xa, bras)):
                    vitrail(s, 3.6, 4.4, 8.4, 1.3, 0xB8283A, 0.7, cintre=2, ciel=40.0)
            face(s, est[0], est[1], 0, 11.2, pierre, arcs=[(2.0, 2.8, 5.6, 2)])
            niche(s, est[0], est[1], 2.0, 2.8, 5.6, 0.25, creux, pierre, sol=0xC4B8A2)
        # L'abside : une travée droite sous berceau, le cul-de-four, trois vitraux.
        abside = [(xb + 1.0, -c2), (xr, -c2)] + [(xr + ra * math.sin(t), -ra * math.cos(t)) for t in np.linspace(0, math.pi, 9)[1:-1]] + [(xr, c2), (xb + 1.0, c2)]
        for i, (a, b) in enumerate(zip(abside[:-1], abside[1:])):
            vitre = i in (2, 4, 6)
            long = _long(a, b)[2]
            face(s, a, b, 0, 9.5, pierre, trous=[(long / 2, 3.6, 7.6, 1.0, 2)] if vitre else [])
            if vitre:
                with repere_mur(s, a, b):
                    vitrail(s, long / 2, 3.6, 7.6, 1.0, (0xB8283A, 0x2A50B0, 0xE09A2A)[i // 2 - 1], 0.55, cintre=2, ciel=60.0, meneau=False)
        berceau(s, xb + 1.0, xr, -c2, c2, 9.5, 3.6, enduit, UNI, "x", nu=3, nv=14)
        cul_de_four(s, xr, 0, ra, 9.5, 3.6, enduit, nu=8)
        s.tube([(xr, 9.5 + 3.6 * math.sin(t) - 0.1, -ra * math.cos(t)) for t in np.linspace(0, math.pi, 21)], 0.16, nervure, 7, UNI, bouts=False)
    return contour


CARTELS_TRINITE = [
    (2.6, 2.4, -math.pi / 2, "Église de la Trinité", "Bâtie au XIIe siècle par\nles dames du Ronceray, juste\nà côté, pour le quartier."),
    (11.6, -3.9, 0.0, "Les niches", "Sept de chaque côté, creusées\ndans l'épaisseur du mur.\nLes saints y sont à l'abri."),
    (22.0, 3.9, math.pi, "Les voûtes", "Trois grandes voûtes bombées,\nhuit nervures, près de 22 m.\nOn dit « angevines »."),
    (5.9, 4.4, math.pi, "L'escalier de bois", "XVIe siècle. Des vases, des fleurs,\ndes rinceaux sur chaque panneau.\nOn le regarde, on ne le monte pas."),
    (45.4, -3.9, -math.pi / 2, "Le clocher", "Son dernier étage est de\nJean Delespine, vers 1540.\nLe même que le logis Pincé."),
]


def trinite(s):
    eglise_trinite(s)
    oz, d, T = 9.0, 5.35, 6.8
    with s.ici((0, 0, oz)):
        porte_chateau(s, 0.0, 3.3, 2.3)
        # Les bancs, l'allée au milieu.
        for k in range(15):
            for c in (-1, 1):
                banc_eglise(s, 14.0 + 1.9 * k, c * 2.75, 3.3)
        # Dans les niches : les fonts, l'escalier de bois, un confessionnal, les saints et leurs cierges.
        zn = d + 1.9
        s.tour((T * 0.5, 0, -zn), [(0.0, 0.0), (0.50, 0.0), (0.46, 0.10), (0.20, 0.20), (0.18, 0.62), (0.52, 0.86), (0.56, 1.02), (0.50, 1.02), (0.44, 0.92), (0.0, 0.90)], 0xD8CFBC, 12, UNI)
        s.colonne_solide(T * 0.5, 0, -zn, 0.6, 1.1)
        escalier_vis(s, T * 0.5, zn + 0.1, 1.2, 4.4, 18, depart=math.pi / 2)
        cordon(s, [(T * 0.5 - 1.7, d + 0.2), (T * 0.5 + 1.7, d + 0.2)])
        with s.ici((T * 2.5, 0, -zn - 0.5)):                             # le confessionnal
            s.boite((0, 1.25, 0), (2.6, 2.5, 1.1), 0x5A3A26, style=BOIS)
            s.boite((0, 2.62, 0.05), (2.8, 0.24, 1.2), 0x4A2E1E, style=BOIS)
            for dx in (-0.87, 0.0, 0.87):
                s.boite((dx, 1.15, 0.56), (0.72, 1.9, 0.03), 0x6E2B33 if dx else 0x4A2E1E, style=VELOURS if dx else BOIS)
        s.solide((T * 2.5, 1.3, -zn - 0.5), (2.8, 2.6, 1.2))
        saints = [(1, -1, "prie", None, "voile", 0xC9B89A), (3, -1, "porte", "livre", "mitre", 0xB9A88E), (4, -1, "montre", "clef", None, 0xC9B89A), (5, -1, "porte", None, "couronne", 0xBFAF96),
                  (1, 1, "prie", None, None, 0xB9A88E), (2, 1, "porte", "livre", "voile", 0xC9B89A), (3, 1, "bras_croises", None, "mitre", 0xBFAF96), (4, 1, "prie", None, "voile", 0xC9B89A),
                  (5, 1, "salue", None, "couronne", 0xB9A88E), (6, 1, "porte", "plume", None, 0xBFAF96), (6, -1, "prie", None, "bonnet", 0xC9B89A)]
        for k, c, geste, tient, coiffe, coul in saints:
            x, z = T * (k + 0.5), c * (zn + 0.55)
            socle(s, x, z, 0.8, 1.3, 0.8, 0xD8CFBC)
            statue(s, x, z, 0.0 if c < 0 else math.pi, 1.05, 1.3, coul, geste, tient, coiffe)
            for dx in (-0.9, 0.9):
                cierge(s, x + dx, c * (zn - 0.2), 0.0, 1.1, 5.0, perso=0.4)
        for k in range(7):
            for c in (-1, 1):
                s.lampe((T * (k + 0.5), 5.4, c * (d + 0.9)), 16.0, 0xFFC98A, 0.15, perso=0.3 if k % 2 else 0.0)
        # Le chœur : l'autel sous la coupole, la croix, la Vierge dans son absidiole.
        xm = 52.2
        s.boite((xm + 3.0, 0.09, 0), (13.4, 0.18, 7.0), 0xD2C7B0, style=DALLES, biseau=0.03, solide=True)
        autel(s, xm, 0, 2.6, 1.05, 1.0, 0.18, 0x9A2636)
        for c in (-1, 1):
            cierge(s, xm - 0.2, c * 1.9, 0.18, 1.3, 9.0, perso=0.5)
        croix(s, 61.2, 4.4, 0, 1.5)
        for c, geste, coiffe, coul in ((-1, "porte", "couronne", 0xE8DCC2), (1, "prie", "voile", 0xD8C8A8)):
            x, z = 55.8 + 0.9, c * (3.6 + 1.0 + 2.0)
            socle(s, x, z, 0.7, 1.2, 0.7, 0xD8CFBC)
            statue(s, x, z, -math.pi / 2, 1.0, 1.2, coul, geste, None, coiffe, solide=False)
            for dz in (-0.8, 0.8):
                cierge(s, 55.0, z + dz, 0.0, 1.0, 5.0, perso=0.4)
            s.lampe((52.2, 4.6, c * 6.6), 16.0, 0xFFC98A, 0.15, perso=0.3)
        s.lampe((59.0, 5.0, 0), 22.0, 0xFFD9A0, 0.2, perso=0.3)
        for x in (T * 2, T * 4, T * 6):
            lustre_couronne(s, x, 8.4, 0, 21.9, 1.2, 12, 7.0, OR_ANCIEN, OR, perso=0.6)
        lustre_couronne(s, xm, 7.6, 0, 15.2, 0.9, 10, 6.0, OR_ANCIEN, OR, perso=0.6)
        for x, z, a, titre, texte in CARTELS_TRINITE:
            cartel(s, x, z, a, titre, texte)


# --- L'abbatiale du Ronceray ---------------------------------------------------------------------------------------------------------

def embrasure(s, a, b, m, bas, haut, large, cintre, prof, coul, style=PIERRE):
    """Le tableau d'une baie sans vitre, percée dans un mur que l'on voit d'un seul côté : son épaisseur, vers le dehors."""
    t = _cintre(m, bas, haut, large, cintre)
    with repere_mur(s, a, b):
        for p, q in zip(t, t[1:] + t[:1]):
            if abs(q[0] - p[0]) + abs(q[1] - p[1]) > 1e-5:
                s.rect((p[0], p[1], -prof), (q[0] - p[0], q[1] - p[1], 0), (0, 0, prof), coul, style)


def touffe(s, x, z, k=1.0, graine=0, coul=0x5E8A4A):
    """Une touffe de fougère entre deux dalles."""
    alea = np.random.RandomState(graine)
    for q in range(7):
        a = math.tau * q / 7 + alea.uniform(-0.3, 0.3)
        feuille(s, (x, 0.02, z), (math.cos(a) * 0.8, 0.9, math.sin(a) * 0.8), k * alea.uniform(0.35, 0.6), k * 0.12,
                (coul, clair(coul, 0.12), fonce(coul, 0.12))[q % 3], 0.5)


def herbe(s, taches, coul=0x7E9A5E):
    """Des plaques d'herbe et de mousse, peintes sur le dallage."""
    depuis = len(s.lots)
    for k, (x, z, r) in enumerate(taches):
        alea = np.random.RandomState(100 + k)
        bord = [(r * alea.uniform(0.6, 1.0) * math.cos(t), r * alea.uniform(0.6, 1.0) * math.sin(t)) for t in np.linspace(0, math.tau, 11)[:-1]]
        s.poly(bord, (x, 0.008, z), (0, 0, 1), (1, 0, 0), (coul, fonce(coul, 0.1), clair(coul, 0.1))[k % 3], UNI, carte=False)
    s.colle(depuis)


def tas_de_sable(s, x, z):
    s.tour((x, 0, z), [(1.5, 0.0), (1.1, 0.35), (0.6, 0.78), (0.2, 1.0), (0.0, 1.05)], 0xD9C08A, 18, UNI)
    s.tube([(x + 1.25, 0.05, z + 0.95), (x + 1.6, 0.78, z + 1.05)], 0.02, 0x8A5A30, 5, BOIS)
    s.boite((x + 1.22, 0.07, z + 0.94), (0.16, 0.02, 0.2), 0xC8483E, 0.3)
    s.colonne_solide(x, 0, z, 1.5, 1.0)


def chaise_haute(s, x, z, h=3.6, bois=0xC8483E):
    for dx in (-0.22, 0.22):
        for dz in (-0.22, 0.22):
            s.tube([(x + dx * 1.6, 0, z + dz * 1.6), (x + dx, h, z + dz)], 0.03, bois, 5, BOIS)
        s.tube([(x + dx, h, z - 0.22), (x + dx, h + 0.62, z - 0.27)], 0.025, bois, 5, BOIS)
    s.boite((x, h + 0.02, z), (0.5, 0.05, 0.5), bois, style=BOIS)
    s.boite((x, h + 0.50, z - 0.26), (0.48, 0.22, 0.03), bois, style=BOIS)
    for q in (0.3, 0.62):
        k = 0.22 * (1.6 - 0.6 * q)
        coins = [(-k, -k), (k, -k), (k, k), (-k, k)]
        for (ax, az), (bx, bz) in zip(coins, coins[1:] + coins[:1]):
            s.tube([(x + ax, h * q, z + az), (x + bx, h * q, z + bz)], 0.02, bois, 5, BOIS)
    s.solide((x, 1.0, z), (0.8, 2.0, 0.8))


def pantoufle(s, x, z, angle=0.0, k=1.0, coul=0x8C2B30):
    with s.ici((x, 0, z), angle):
        s.boule((0, 0.30 * k, 0), (1.9 * k, 0.32 * k, 0.75 * k), fonce(coul, 0.25), 16, 8)
        s.boule((0.75 * k, 0.60 * k, 0), (1.15 * k, 0.55 * k, 0.72 * k), coul, 14, 8, VELOURS)
        s.boule((1.15 * k, 1.10 * k, 0), 0.24 * k, 0xF4ECD8, 10, 7, VELOURS)
    s.solide((x, 0.6 * k, z), (3.6 * k, 1.2 * k, 1.5 * k), angle)


def colonne_de_seaux(s, x, z, nb=11):
    for k in range(nb):
        s.tour((x + 0.03 * math.sin(k * 1.7), 0.34 * k, z + 0.03 * math.cos(k * 2.3)), [(0.0, 0.0), (0.13, 0.0), (0.17, 0.32), (0.18, 0.32), (0.18, 0.34), (0.16, 0.34)],
               (0x3E6B9A, 0xC8483E, 0xE0B040, 0x5E8A4A)[k % 4], 12, UNI)
    s.colonne_solide(x, 0, z, 0.25, 3.8)


def ficelle(s, x, z0, z1, h=2.7):
    for z in (z0, z1):
        s.tour((x, 0, z), [(0.0, 0.0), (0.22, 0.0), (0.20, 0.04), (0.03, 0.06), (0.03, h), (0.0, h)], 0x3A3C46, 8, METAL)
        s.colonne_solide(x, 0, z, 0.2, h)
    s.tube([(x, h - 0.05 - 0.22 * math.sin(math.pi * t), z0 + (z1 - z0) * t) for t in np.linspace(0, 1, 13)], 0.014, 0xC8483E, 5)


def echelle(s, x, z, h=7.0, bois=0xB98A52):
    for dz in (-0.25, 0.25):
        s.tube([(x, 0, z + dz * 1.3), (x, h, z + dz)], 0.035, bois, 6, BOIS)
    for k in range(int(h / 0.32) - 1):
        y = 0.3 + 0.32 * k
        e = 0.25 * (1.3 - 0.3 * y / h)
        s.tube([(x, y, z - e), (x, y, z + e)], 0.02, bois, 5, BOIS)
    s.boite((x, 0.04, z), (0.9, 0.08, 1.0), 0x3A3C46, style=METAL)
    s.solide((x, 1.0, z), (0.3, 2.0, 0.8))


def abbatiale_ronceray(s):
    """D'après les plans de l'abbaye du Ronceray levés par René Baldet (1977) et les coupes du dossier : une nef
    de neuf travées (35,9 m), un vaisseau de 7,2 m sous un berceau à doubleaux (13,9 m), de grandes arcades hautes de près de
    10 m, des bas-côtés de 4,1 et 3,7 m ; puis le transept (28,8 m) et le chœur à abside, ruinés au début du XIXe siècle :
    ils sont à ciel ouvert. On entre par le bras sud du transept : la nef est donc aux x négatifs de la salle."""
    gx, gz = -36.5, 15.5
    T = 3.99
    L = T * 9
    v, pile = 3.6, 1.35
    zn, zs = -9.05, 8.65
    xt0, xt1, tn, ts = 36.5, 41.7, -15.5, 13.3
    c, xr = 2.9, 51.7
    abside = [(xr + c * math.sin(t), -c * math.cos(t)) for t in np.linspace(0, math.pi, 7)]
    contour = [(0, zn), (xt0, zn), (xt0, tn), (xt1, tn), (xt1, -c)] + abside + [(xt1, c), (xt1, ts), (xt0, ts), (xt0, zs), (0, zs)]
    moellon, pierre, enduit, nervure, ruine = 0xC9C0AE, 0xE6DCC4, 0xEEE6D2, 0xDCCFB2, 0xBDB4A2
    with s.ici((gx, 0, gz)):
        sol_et_tour(s, contour, 27.0, 0xB9B0A0, DALLES, (gx, gz))
        s.fiche.update(milieu=10.3 + gz, soleil=[0.25, -0.72, -0.64])
        s.soleil((0.25, -0.72, -0.64), 7.0, 0xFFF0D4, angle=0.010)
        # --- La nef, debout et couverte ---
        centres = [T * (k + 0.5) for k in range(9)]
        fen_n = [(m, 3.4, 8.6, 1.1, 2) for m in centres]
        fen_s = [(L - m, 3.4, 8.6, 1.1, 2) for m in centres[::2]]
        face(s, (0, zn), (L, zn), 0, 11.8, moellon, trous=fen_n)
        face(s, (L, zs), (0, zs), 0, 11.8, moellon, trous=fen_s)
        face(s, (0, zs), (0, zn), 0, 14.2, moellon, trous=[(zs, 6.4, 11.4, 1.8, 2)])
        for a, b, liste in (((0, zn), (L, zn), fen_n), ((L, zs), (0, zs), fen_s)):
            with repere_mur(s, a, b):
                for k, (m, y0, y1, l, t) in enumerate(liste):
                    fenetre(s, m, y0, y1, l, t, 0.8, pierre=pierre, petits=(2, 6), plomb=True, ciel=34.0, decale=0.37 * k)
        with repere_mur(s, (0, zs), (0, zn)):
            fenetre(s, zs, 6.4, 11.4, 1.8, 2, 0.8, pierre=pierre, petits=(2, 6), plomb=True, ciel=60.0)
        arcs = [(m, T - pile, 9.8, 2) for m in centres]
        for a, b in (((0, -v - pile / 2), (L, -v - pile / 2)), ((L, v + pile / 2), (0, v + pile / 2))):      # la face de droite regarde la nef
            mur_epais(s, a, b, pile, 10.35, moellon, PIERRE, arcs, y1b=11.8, dedans=pierre)
            with repere_mur(s, (a[0], a[1] + (pile / 2 if a[1] < 0 else -pile / 2)), (b[0], b[1] + (pile / 2 if a[1] < 0 else -pile / 2))):
                for m, l, h, t in arcs:
                    s.tube([(m + (l / 2 + 0.14) * math.cos(q), h - l / 2 + (l / 2 + 0.14) * math.sin(q), 0.03) for q in np.linspace(0, math.pi, 15)], 0.10, pierre, 6, UNI, bouts=False)
                for k in range(1, 9):
                    colonne(s, T * k, 0.14, 10.3, 0.20, pierre, 0.6, 0.7, 12, solide=False)
        berceau(s, 0, L, -v, v, 10.3, 3.6, enduit, UNI, "x", nu=18, nv=16, doubleaux=[T * k for k in range(1, 9)], nervure=nervure, r=0.20)
        berceau(s, 0, L, zn, -v - pile, 10.0, 1.7, enduit, UNI, "x", nu=9, nv=10)
        berceau(s, 0, L, v + pile, zs, 10.0, 1.7, enduit, UNI, "x", nu=9, nv=10)
        # Le mur du fond de la nef : le grand arc de la croisée et les deux arcs des bas-côtés. Sa face de droite regarde le transept.
        mur_epais(s, (L + 0.3, zs), (L + 0.3, zn), 0.6, 14.9, moellon, PIERRE, [(zs - 6.8, 2.6, 7.4, 2), (zs, 2 * v, 12.4, 2), (zs + 7.0, 2.6, 7.4, 2)], y1b=14.1, dedans=pierre)
        # --- Le transept et le chœur, en ruine, sous le ciel ---
        def mur(i, h0, h1, graine, trous=(), arcs_=(), creux=0.0):
            a, b = contour[i], contour[(i + 1) % len(contour)]
            long = _long(a, b)[2]
            prof = profil_ruine(long, h0, h1, graine, creux=creux)
            face(s, a, b, 0, 0, ruine, PIERRE, trous, arcs_, profil=prof)
            for (m, bas, haut, l, t) in trous:
                embrasure(s, a, b, m, bas, haut, l, t, 0.9, fonce(ruine, 0.08))
            return a, b, long, prof
        mur(1, 11.0, 9.4, 1)
        mur(2, 9.4, 10.6, 2, trous=[(2.6, 4.0, 7.4, 1.2, 2)])
        a, b, long, prof = mur(3, 10.6, 8.2, 3, arcs_=[(5.8, 3.2, 6.2, 2)])
        niche(s, a, b, 5.8, 3.2, 6.2, 0.3, fonce(ruine, 0.05), ruine, sol=0xB9B0A0)
        # (le dos de ce mur, qu'on voit du chœur par-dessus ses murs bas : derrière l'absidiole, pour ne pas lui faire d'ombre)
        face(s, (b[0] + 2.3, b[1]), (a[0] + 2.3, a[1]), 0, 0, ruine, PIERRE, profil=[(long - u, h) for u, h in prof[::-1]])
        mur(4, 7.2, 6.0, 4, trous=[(3.0, 2.2, 4.6, 1.0, 2), (7.0, 2.2, 4.6, 1.0, 2)])
        for i in range(5, 11):
            mur(i, 5.6, 5.6, 5 + i, trous=[(0.75, 2.2, 4.2, 0.7, 2)] if i in (6, 7, 8, 9) else [])
        mur(11, 6.0, 7.2, 12, trous=[(3.0, 2.2, 4.6, 1.0, 2), (7.0, 2.2, 4.6, 1.0, 2)])
        a, b, long, prof = mur(12, 8.2, 10.6, 13, arcs_=[(6.3, 3.2, 6.2, 2)])
        niche(s, a, b, 6.3, 3.2, 6.2, 0.3, fonce(ruine, 0.05), ruine, sol=0xB9B0A0)
        face(s, (b[0] + 2.3, b[1]), (a[0] + 2.3, a[1]), 0, 0, ruine, PIERRE, profil=[(long - u, h) for u, h in prof[::-1]])
        mur(13, 10.6, 11.6, 14, trous=[(2.6, 4.5, 8.0, 1.2, 2)])
        mur(14, 11.6, 11.0, 15)
        # Le ciel, tout autour et au-dessus.
        dedans = (xt0 + 2.6, 3.0, 0.0)
        x0, x1, z0, z1, yc = xt0 - 0.4, xr + c + 0.6, tn - 0.4, ts + 0.4, 26.0
        for pts in ([(x0, 0, z0), (x1, 0, z0), (x1, yc, z0), (x0, yc, z0)], [(x0, 0, z1), (x1, 0, z1), (x1, yc, z1), (x0, yc, z1)],
                    [(x1, 0, z0), (x1, 0, z1), (x1, yc, z1), (x1, yc, z0)], [(x0, 0, z0), (x0, 0, zn - 0.3), (x0, yc, zn - 0.3), (x0, yc, z0)],
                    [(x0, 0, zs + 0.3), (x0, 0, z1), (x0, yc, z1), (x0, yc, zs + 0.3)], [(x0, 14.5, zn - 0.3), (x0, 14.5, zs + 0.3), (x0, yc, zs + 0.3), (x0, yc, zn - 0.3)],
                    [(x0, yc, z0), (x1, yc, z0), (x1, yc, z1), (x0, yc, z1)]):
            ciel_ouvert(s, pts, dedans)
        for x, z, w in ((39.1, -11.5, 5.0), (39.1, -4.0, 5.0), (39.1, 3.5, 5.0), (39.1, 10.5, 5.0), (45.0, 0, 5.5), (50.5, 0, 5.5)):
            s.ciel((x, yc - 0.5, z), (0, -1, 0), w, w, 8.0 * w * w, 0xD8E6FF)
        # Ce qui reste debout : les piles de l'entrée du chœur, une colonne seule, une autre couchée.
        for cz in (-1, 1):
            colonne(s, xt1 + 0.25, cz * (c - 0.25), 6.4, 0.28, pierre, 0.7, 0.75, 14)
        s.tour((47.4, 0, -1.9), [(0.0, 0.0), (0.42, 0.0), (0.40, 0.25), (0.30, 0.32), (0.28, 2.1), (0.24, 2.25), (0.0, 2.2)], pierre, 14, UNI)
        s.colonne_solide(47.4, 0, -1.9, 0.4, 2.2)
        s.tube([(38.0, 0.3, -12.6), (40.4, 0.3, -13.6)], 0.3, pierre, 12, UNI)
        s.solide((39.2, 0.3, -13.1), (2.7, 0.6, 0.7), math.atan2(1.0, 2.4))
        for k, (x, z, t) in enumerate(((37.4, -6.9, 0.3), (40.9, -5.2, 1.1), (40.6, 5.6, 0.7), (37.3, 12.6, 0.2), (48.9, 1.9, 0.9), (43.2, -2.2, 0.5), (40.9, -14.6, 1.3))):
            s.boite((x, 0.16 + 0.04 * (k % 2), z), (0.7 - 0.1 * (k % 3), 0.34 + 0.08 * (k % 2), 0.5), (0xBDB4A2, 0xA9A090, 0xC9C0AE)[k % 3], t, PIERRE, solide=True)
        herbe(s, [(37.6, -13.8, 1.3), (40.6, -10.4, 1.0), (38.2, -4.6, 0.9), (40.4, 1.2, 1.1), (37.6, 6.2, 0.8), (40.9, 12.2, 1.0), (44.0, 1.6, 0.9), (47.8, -1.2, 1.2),
                  (51.6, 0.8, 1.3), (53.0, -0.9, 0.8), (38.9, 10.9, 0.7), (44.6, -1.9, 0.7)])
        for k, (x, z) in enumerate(((36.9, -15.0), (41.2, -6.0), (41.3, 4.2), (37.0, 9.2), (52.9, 1.4), (53.6, -0.6), (42.3, -2.4), (48.6, 2.4), (41.2, -14.9), (36.9, 12.9))):
            touffe(s, x, z, 1.0 + 0.3 * (k % 3), k)
    return contour


CARTELS_RONCERAY = [
    (40.5, 11.6, -math.pi / 2 - 0.5, "Abbaye du Ronceray", "Fondée en 1028 par le comte\nFoulque Nerra. Une abbaye\nde dames, et pas n'importe lesquelles."),
    (37.5, 3.0, math.pi / 2, "Le transept", "Ruiné au début du XIXe siècle.\nLe toit n'a pas été refait.\nLe ciel fait très bien l'affaire."),
    (33.4, 2.6, math.pi / 2, "La nef", "Bâtie de 1070 à 1119.\nUn berceau de pierre\nsur neuf travées. Il tient."),
    (45.2, 1.9, math.pi, "La crypte", "Elle est juste dessous.\nOn y descend rarement :\nelle aime être tranquille."),
    (37.4, -8.2, math.pi / 2, "Arts et Métiers", "Depuis 1815, l'abbaye loge\nune école d'ingénieurs.\nLes dames n'ont rien dit."),
    (39.1, -1.9, math.pi, "Échelle pour aller voir s'il pleut", "Bois, 7 mètres.\nRéponse : parfois."),
    (30.6, -2.2, math.pi / 2, "Tas de sable n° 4", "Sable, deux tonnes.\nLes n° 1 à 3 ont été\nbalayés par erreur."),
    (24.4, 2.2, math.pi / 2, "Chaise trop haute", "Pour voir le monde autrement.\nPersonne n'y est encore monté."),
    (18.6, -2.4, math.pi / 2, "La Pantoufle du Géant", "Feutre, 4 mètres.\nOn cherche toujours l'autre."),
    (12.4, 2.2, math.pi / 2, "Colonne de seaux", "Onze seaux.\nLe douzième fuyait."),
    (6.6, -2.4, math.pi / 2, "Ficelle tendue entre deux idées", "Ficelle, 5 mètres.\nLes idées ne sont pas fournies."),
    (1.6, 2.3, math.pi / 2, "Sans titre (avec titre)", "Huile invisible sur toile.\nL'artiste y a mis trois ans."),
]


def ronceray(s):
    abbatiale_ronceray(s)
    with s.ici((-36.5, 0, 15.5)):
        with s.ici((36.5, 0, 10.3)):
            porte_chateau(s, 0.0, 3.1, 2.1)
        # Dans la ruine : un petit autel dans l'absidiole, l'échelle sous le ciel, la grille de la crypte, un banc.
        s.boite((42.5, 0.45, 9.2), (0.8, 0.9, 1.5), 0xC9C0AE, style=PIERRE, solide=True)
        statue(s, 42.6, 9.2, -math.pi / 2, 0.85, 0.9, 0xB9B0A0, "prie", None, "voile", solide=False)
        touffe(s, 42.3, 8.7, 0.8, 40)
        touffe(s, 42.2, 10.4, 1.1, 41)
        s.lampe((40.6, 3.4, 9.2), 16.0, 0xFFD9A0, 0.15, perso=0.3)
        echelle(s, 39.1, 0.0)
        with s.ici((46.2, 0, 0)):
            s.poly([(-1.2, -0.7), (1.2, -0.7), (1.2, 0.7), (-1.2, 0.7)], (0, 0.012, 0), (0, 0, 1), (1, 0, 0), 0x1E1C24, CIMENT, carte=False)
            for q in range(9):
                s.tube([(-0.7, 0.03, -1.2 + 0.3 * q), (0.7, 0.03, -1.2 + 0.3 * q)], 0.02, 0x3A3C46, 5, METAL)
            for dx in (-0.7, 0.7):
                s.tube([(dx, 0.03, -1.2), (dx, 0.03, 1.2)], 0.03, 0x3A3C46, 5, METAL)
        banc_musee(s, 39.1, -9.6, False)
        for x, z in ((39.1, -11.0), (39.1, 5.0), (46.5, 0.0), (51.5, 0.0)):
            s.lampe((x, 5.5, z), 30.0, 0xFFD9A0, 0.2, perso=0.3)
        # Dans la nef : l'exposition.
        tas_de_sable(s, 30.6, 0.0)
        chaise_haute(s, 24.4, 0.0)
        pantoufle(s, 18.6, 0.0, 0.35, 1.0)
        colonne_de_seaux(s, 12.4, 0.0)
        ficelle(s, 6.6, -2.6, 2.6)
        s.boite((0.07, 3.3, 0), (0.06, 1.8, 2.4), 0xF6F4EE)
        for dz in (-1.23, 1.23):
            s.boite((0.08, 3.3, dz), (0.08, 1.9, 0.06), 0x2A2630)
        for dy in (-0.93, 0.93):
            s.boite((0.08, 3.3 + dy, 0), (0.08, 0.06, 2.52), 0x2A2630)
        for x in (30.6, 24.4, 18.6, 12.4, 6.6, 1.8):
            s.lampe((x, 5.2, 1.6), 22.0, 0xFFE2B8, 0.18, perso=0.3)
        for k in range(4):
            banc_musee(s, 6.0 + 8.0 * k, -7.0, True)
            banc_musee(s, 10.0 + 8.0 * k, 6.8, True)
            s.lampe((8.0 + 8.0 * k, 4.6, -7.0), 12.0, 0xFFC98A, 0.12)
            s.lampe((8.0 + 8.0 * k, 4.6, 6.8), 12.0, 0xFFC98A, 0.12)
        for x, z, a, titre, texte in CARTELS_RONCERAY:
            cartel(s, x, z, a, titre, texte)


# --- La tour Saint-Aubin ---------------------------------------------------------------------------------------------------------------

def renfoncement(s, a, b, m, large, haut, prof, coul, fente=None, ciel=18.0):
    """Une embrasure profonde dans un mur très épais, à droite de a → b : deux tableaux, la voûte, et au fond le mur percé d'une
    fente (large, bas, haut) par où vient le jour."""
    r = large / 2
    y0 = haut - r
    tour = lambda u: math.pi * (1 - u)
    with repere_mur(s, a, b):
        s.rect((m - r, 0, -prof), (0, y0, 0), (0, 0, prof), coul, PIERRE)
        s.rect((m + r, 0, -prof), (0, 0, prof), (0, y0, 0), coul, PIERRE)
        s.nappe(lambda u, v: (m + r * math.cos(tour(u)), y0 + r * math.sin(tour(u)), -prof * (1 - v)), 10, 2, coul, PIERRE, carte=True)
        bord = _cintre(m, 0.0, haut, large, 2)
        trous = []
        if fente is not None:
            l, bas, top = fente
            trous = [baie_contour(m, bas, top, l, 2, 6)]
        s.poly(bord, (0, 0, -prof), (1, 0, 0), HAUT, coul, PIERRE, trous)
    if fente is not None:
        a2, b2, _, d = _long(a, b)
        n = np.array([-d[1], d[0]])
        vitre_haute(s, a2 - n * prof, b2 - n * prof, m, bas, top, l, 2, 0.5, ciel=ciel)
        embrasure(s, a2 - n * prof, b2 - n * prof, m, bas, top, l, 2, 0.5, fonce(coul, 0.06))


def renfoncement_au_sol(a, b, m, large, prof):
    a, b, _, d = _long(a, b)
    n = np.array([-d[1], d[0]])
    return [tuple(a + d * u - n * w) for u, w in ((m - large / 2, 0.0), (m - large / 2, prof), (m + large / 2, prof), (m + large / 2, 0.0))]


def cloche(s, x, z, k=1.0, coul=0x6E8A6A):
    """Une cloche de bronze posée à terre, verdie."""
    s.tour((x, 0.06, z), [(0.52 * k, 0.0), (0.50 * k, 0.06 * k), (0.40 * k, 0.22 * k), (0.33 * k, 0.50 * k), (0.30 * k, 0.74 * k), (0.22 * k, 0.86 * k), (0.0, 0.90 * k)], coul, 16, METAL)
    s.tube([(x + 0.10 * k * math.cos(t), 0.06 + (0.90 + 0.10 * math.sin(t)) * k, z) for t in np.linspace(0, math.pi, 7)], 0.03 * k, coul, 6, METAL)
    for q in range(2):
        s.boite((x + (0.35 - 0.7 * q) * k, 0.03, z), (0.12, 0.06, 1.1 * k), 0x5A3A26, style=BOIS)
    s.colonne_solide(x, 0, z, 0.55 * k, 1.0 * k)


def maquette_tour(s, x, z, k=1.0):
    """La maquette de la tour sur sa table : le fût carré, l'étage octogone, les quatre clochetons, et l'échauguette du guet."""
    s.boite((x, 0.45, z), (1.0, 0.9, 1.0), 0x4A3326, style=BOIS, solide=True)
    y = 0.9
    s.boite((x, y + 0.60 * k, z), (0.42 * k, 1.2 * k, 0.42 * k), 0xD9CFB8, style=PIERRE)
    s.tour((x, y + 1.2 * k, z), [(0.21 * k, 0.0), (0.21 * k, 0.42 * k), (0.23 * k, 0.44 * k), (0.0, 0.52 * k)], 0xD9CFB8, 8, UNI)
    for cx in (-1, 1):
        for cz in (-1, 1):
            s.tour((x + cx * 0.17 * k, y + 1.2 * k, z + cz * 0.17 * k), [(0.05 * k, 0.0), (0.05 * k, 0.24 * k), (0.0, 0.40 * k)], 0xC9BDA2, 8, UNI)
    s.boite((x + 0.25 * k, y + 1.08 * k, z), (0.10 * k, 0.12 * k, 0.12 * k), 0x7A5238, style=BOIS)       # l'échauguette de charpente
    s.tour((x + 0.25 * k, y + 1.14 * k, z), [(0.085 * k, 0.0), (0.0, 0.08 * k)], 0x5E5C66, 4, UNI)


def tour_basse(s):
    """D'après les plans et les coupes de la tour Saint-Aubin (planche de 1905, dossier de l'Inventaire) : la salle basse,
    carrée, d'environ 9 m de côté dans des murs de 3 m, sous sa voûte d'arêtes (9,5 m à la clé). La salle haute à coupole
    et la chambre des cloches, au-dessus, ne sont pas bâties ici."""
    oz, c, prof = 7.0, 4.5, 2.4
    murs_ = [((0, -c), (9, -c)), ((9, -c), (9, c)), ((9, c), (0, c)), ((0, c), (0, -c))]
    contour = []
    for i, (a, b) in enumerate(murs_):
        contour.append(a)
        if i < 3:
            contour += renfoncement_au_sol(a, b, 4.5, 1.7, prof)
    pierre, sombre, enduit, nervure = 0xC6BCA8, 0xAEA592, 0xD9D0BC, 0xBFB49C
    with s.ici((0, 0, oz)):
        sol_et_tour(s, contour, 9.7, 0x8E8678, DALLES, (0.0, oz))
        s.fiche.update(milieu=oz, soleil=[0.25, -0.72, -0.64], toujours_allume=True)
        s.soleil((0.25, -0.72, -0.64), 5.0, 0xFFF0D4, angle=0.010)
        for i, (a, b) in enumerate(murs_):
            if i < 3:
                face(s, a, b, 0, 8.3, pierre, PIERRE, arcs=[(4.5, 1.7, 3.6, 2)])
                renfoncement(s, a, b, 4.5, 1.7, 3.6, prof, sombre, (0.34, 1.3, 2.9), ciel=22.0)
                with repere_mur(s, a, b):
                    s.tube([(4.5 + 0.98 * math.cos(t), 3.6 - 0.85 + 0.98 * math.sin(t), 0.02) for t in np.linspace(0, math.pi, 13)], 0.09, nervure, 6, UNI, bouts=False)
            else:
                face(s, a, b, 0, 8.3, pierre, PIERRE)
        voute(s, 0, 9, -c, c, 5.5, 2.6, 1.4, enduit, nervure, 0.01, cle=nervure, nu=10, nv=8, formerets=False)
        for x, z in ((0.25, -c + 0.25), (8.75, -c + 0.25), (8.75, c - 0.25), (0.25, c - 0.25)):      # les culots d'angle
            s.tour((x, 4.9, z), [(0.0, 0.0), (0.08, 0.0), (0.26, 0.45), (0.30, 0.60), (0.0, 0.60)], nervure, 8, UNI)
    return contour


CARTELS_TOUR = [
    (2.0, 2.3, -math.pi / 2, "Tour Saint-Aubin", "Commencée en 1130, finie\nvers 1170. 54 mètres. On n'a\njamais posé la flèche."),
    (5.6, -2.4, 0.0, "L'échauguette", "En 1426, Yolande d'Aragon\nfait poser là-haut une guérite\nde bois, pour le guet."),
    (6.9, 2.5, math.pi, "La tour à plomb", "Au XIXe siècle, on lâchait\ndu plomb fondu du sommet.\nEn bas : des plombs de chasse."),
    (3.5, -2.7, 0.0, "La cloche", "Descendue pour réparation\nen 1900 et quelques.\nElle attend toujours le devis."),
    (7.9, -1.2, -math.pi / 2, "L'escalier", "Il monte jusqu'aux cloches.\nFermé : le guetteur dort,\net il a pris la clef."),
]


def tour_aubin(s):
    tour_basse(s)
    oz = 7.0
    with s.ici((0, 0, oz)):
        porte_chateau(s, 0.0, 2.9, 1.9)
        cloche(s, 2.3, -3.2, 1.25)
        maquette_tour(s, 5.6, -3.3, 1.0)
        # Le seau de plombs, la louche, la trompe du guetteur sur son clou.
        s.tour((6.9, 0, 3.3), [(0.0, 0.0), (0.20, 0.0), (0.25, 0.42), (0.26, 0.42), (0.26, 0.44), (0.24, 0.44)], 0x5E5C66, 12, METAL)
        s.tour((6.9, 0.36, 3.3), [(0.0, 0.03), (0.12, 0.02), (0.235, 0.0)], 0x8E9098, 12, METAL)
        s.tube([(7.1, 0.40, 3.3), (7.45, 0.75, 3.45)], 0.018, 0x3A3C46, 5, METAL)
        s.colonne_solide(6.9, 0, 3.3, 0.3, 0.5)
        s.tube([(5.0 + 0.5 * t, 1.75 - 0.05 * math.sin(math.pi * t), 4.42) for t in np.linspace(0, 1, 7)], [0.02, 0.025, 0.03, 0.04, 0.055, 0.08, 0.12], 0xD9B04A, 8, OR)
        # La porte de l'escalier à vis, dans le mur de l'est : fermée.
        with s.ici((8.94, 0, -1.9), -math.pi / 2):
            s.boite((0, 1.05, 0), (0.95, 2.1, 0.08), 0x5A3826, style=BOIS)
            for dy in (0.5, 1.6):
                s.boite((0, dy, 0.05), (0.95, 0.07, 0.02), 0x2A2630, style=METAL)
            s.boule((0.34, 1.05, 0.07), 0.04, 0x2A2630, 7, 5, METAL)
            s.boite((0, 2.19, 0), (1.15, 0.18, 0.14), 0xD9CFB8, style=PIERRE)
        cordon(s, [(8.3, -2.5), (8.3, -1.3)])
        # La lumière : une couronne de fer sous la clé, des lanternes aux murs.
        lustre_couronne(s, 4.5, 4.6, 0, 9.4, 1.0, 10, 7.0, FER, METAL, perso=0.6)
        for x, z in ((0.5, -3.0), (0.5, 3.0), (8.5, 3.0), (6.6, -4.0), (2.6, 4.0)):
            bougeoir(s, x, 2.2, z, 0.10, 0.20, 5.0, FER, perso=0.4)
            s.boite((x, 2.16, z), (0.26, 0.04, 0.26), 0x2A2630, style=METAL)
        banc_musee(s, 4.5, 1.2, True)
        for x, z, a, titre, texte in CARTELS_TOUR:
            cartel(s, x, z, a, titre, texte)


# --- Le logis Pincé ---------------------------------------------------------------------------------------------------------------------

def cheminee(s, x, z, large=2.8, haut=4.6, vers=1.0, pierre=0xE9DFC8):
    """Une cheminée de la Renaissance contre un mur (vers = +1 : elle regarde vers +z) : piédroits, manteau, hotte droite, écu."""
    with s.ici((x, 0, z), 0.0 if vers > 0 else math.pi):
        for c in (-1, 1):
            s.boite((c * (large / 2 - 0.17), 0.95, 0.45), (0.34, 1.9, 0.9), pierre, style=PIERRE)
            colonne(s, c * (large / 2 - 0.17), 1.02, 1.9, 0.10, clair(pierre, 0.08), 0.3, 0.3, 10, solide=False)
        s.boite((0, 2.08, 0.52), (large + 0.3, 0.36, 1.14), pierre, style=PIERRE)
        s.boite((0, 2.31, 0.54), (large + 0.46, 0.10, 1.22), clair(pierre, 0.10))
        s.boite((0, (2.36 + haut) / 2, 0.32), (large - 0.3, haut - 2.36, 0.64), pierre, style=PIERRE, sans="Y")
        s.boite((0, 0.9, 0.03), (large - 0.68, 1.8, 0.06), 0x2A2420, style=BRIQUE)
        s.boite((0, 0.04, 0.5), (large - 0.68, 0.08, 1.0), 0x4A4440, style=PIERRE)
        for k in range(5):
            lis(s, (-0.9 + 0.45 * k, 2.08, 1.10), (1, 0, 0), HAUT, 0.20)
        ecu(s, (0, 3.35, 0.65), (1, 0, 0), HAUT, 0.72, AZUR, OR_ANCIEN)
        feu(s, 0, 0.42, 1.0, 0.95)
        s.lampe((0, 0.55, 0.7), 14.0, 0xFF9A50, 0.18, perso=0.5)
        s.flamme((0, 0.42, 0.45), 0.22)
    s.solide((x, haut / 2, z + vers * 0.47), (large + 0.3, haut, 0.94))


def vase(s, x, y, z, k=1.0, coul=0xB8683F, bande=0x2A2630):
    s.tour((x, y, z), [(0.0, 0.0), (0.07 * k, 0.0), (0.06 * k, 0.03 * k), (0.13 * k, 0.16 * k), (0.15 * k, 0.26 * k), (0.11 * k, 0.36 * k), (0.05 * k, 0.42 * k), (0.07 * k, 0.48 * k),
                        (0.06 * k, 0.48 * k)], coul, 12, POTERIE)
    s.tour((x, y + 0.20 * k, z), [(0.146 * k, 0.0), (0.156 * k, 0.035 * k), (0.153 * k, 0.07 * k)], bande, 12, UNI)
    for c in (-1, 1):
        s.tube([(x + c * 0.06 * k, y + 0.42 * k, z), (x + c * 0.15 * k, y + 0.40 * k, z), (x + c * 0.15 * k, y + 0.28 * k, z)], 0.012 * k, coul, 5, POTERIE)


def pince(s, x, y, z, k=1.0, coul=0xC8CCD2, angle=0.0, style=METAL):
    """Une pince à sucre : deux branches, un ressort."""
    with s.ici((x, y, z), angle):
        for c in (-1, 1):
            s.tube([(0, 0.014 * k, 0), (0.30 * k, 0.014 * k, c * 0.02 * k), (0.60 * k, 0.014 * k, c * 0.10 * k)], [0.013 * k, 0.011 * k, 0.009 * k], coul, 5, style)
            s.boule((0.62 * k, 0.014 * k, c * 0.10 * k), (0.035 * k, 0.012 * k, 0.03 * k), coul, 6, 4, style)
        s.boule((0, 0.014 * k, 0), 0.022 * k, coul, 6, 4, style)


def chat_momifie(s, x, y, z, k=1.0, coul=0xC9B58A, angle=0.0):
    """Un chat dans ses bandelettes. Il n'a pas l'air d'accord."""
    with s.ici((x, y, z), angle):
        s.boule((0, 0.20 * k, 0), (0.09 * k, 0.20 * k, 0.08 * k), coul, 10, 8)
        s.boule((0, 0.44 * k, 0), (0.075 * k, 0.07 * k, 0.07 * k), coul, 10, 7)
        for q in range(4):
            s.tour((0, (0.08 + 0.075 * q) * k, 0), [(0.094 * k * (0.72 + 0.28 * math.sin(math.pi * (q + 1) / 5)), 0.0), (0.094 * k * (0.72 + 0.28 * math.sin(math.pi * (q + 1) / 5)), 0.014 * k)],
                   fonce(coul, 0.18), 10, UNI)
        for c in (-1, 1):
            s.tour((c * 0.045 * k, 0.49 * k, 0), [(0.03 * k, 0.0), (0.0, 0.065 * k)], coul, 4, UNI)
            s.boule((c * 0.03 * k, 0.45 * k, 0.065 * k), 0.012 * k, 0x2A2630, 5, 4)
            s.tube([(c * 0.05 * k, 0.482 * k, 0.062 * k), (c * 0.012 * k, 0.466 * k, 0.07 * k)], 0.006 * k, 0x2A2630, 4)


def casque_de_parade(s, x, y, z, k=1.0, coul=0x2A2630, dore=0xD9B04A, angle=0.0):
    """Un casque à cornes dorées, sur son champignon de bois."""
    with s.ici((x, y, z), angle):
        s.tour((0, 0, 0), [(0.0, 0.0), (0.10 * k, 0.0), (0.03 * k, 0.03 * k), (0.03 * k, 0.16 * k), (0.12 * k, 0.20 * k)], 0x6E4A2C, 8, BOIS)
        s.tour((0, 0.20 * k, 0), [(0.30 * k, -0.07 * k), (0.21 * k, 0.0), (0.20 * k, 0.0), (0.17 * k, 0.10 * k), (0.10 * k, 0.19 * k), (0.0, 0.22 * k)], coul, 12, METAL)
        for c in (-1, 1):
            s.tube([(c * 0.06 * k, 0.36 * k, 0.16 * k), (c * 0.16 * k, 0.50 * k, 0.17 * k), (c * 0.20 * k, 0.66 * k, 0.16 * k)], [0.02 * k, 0.016 * k, 0.006 * k], dore, 5, OR)
        s.boule((0, 0.37 * k, 0.17 * k), (0.04 * k, 0.04 * k, 0.012 * k), dore, 8, 5, OR)


def armure_de_casseroles(s, x, z, angle=0.0):
    """Un mannequin en armure. Tout vient de la cuisine."""
    with s.ici((x, 0, z), angle):
        s.tour((0, 0, 0), [(0.0, 0.0), (0.30, 0.0), (0.28, 0.04), (0.04, 0.08), (0.04, 0.95)], 0x4A3326, 10, BOIS)
        s.tour((0, 0.95, 0), [(0.20, 0.0), (0.27, 0.10), (0.27, 0.55), (0.29, 0.57), (0.0, 0.57)], 0xB8BCC4, 14, METAL)
        s.tour((0, 1.60, 0), [(0.13, 0.0), (0.15, 0.20), (0.16, 0.20), (0.0, 0.26)], 0xC8CCD2, 12, METAL)
        s.tube([(0.15, 1.72, 0), (0.42, 1.76, 0)], 0.018, 0x2A2630, 5, METAL)
        for c in (-1, 1):
            s.tube([(c * 0.27, 1.42, 0), (c * 0.40, 1.15, 0.06), (c * 0.38, 0.90, 0.18)], 0.045, 0xB8BCC4, 7, METAL)
            s.boule((c * 0.38, 0.86, 0.20), (0.07, 0.04, 0.07), 0xC8CCD2, 8, 5, METAL)
        s.tour((0, 1.20, 0.27), [(0.0, 0.0), (0.16, 0.0), (0.17, 0.015), (0.0, 0.03)], 0xD9B04A, 14, OR, base=rot((1, 0, 0), math.pi / 2))
    s.colonne_solide(x, 0, z, 0.35, 1.9)


def logis_pince(s):
    """D'après les plans du logis Pincé (1961, dossier de l'Inventaire) : la tour d'escalier dans l'angle, où l'on entre, son
    vestibule à caissons et sa vis ; le corps principal, large de 7 m : la salle basse à grande cheminée (9,5 m) et le cabinet
    (4 m). Le rez-de-chaussée seulement ; les étages ne sont pas bâtis."""
    oz, h = 0.5, 4.6
    contour = [(0, 0), (4.8, 0), (4.8, -0.5), (18.9, -0.5), (18.9, 6.5), (4.8, 6.5), (4.8, 6.0), (0, 6.0)]
    pierre, enduit, bois = 0xE9DFC8, 0xF2EBDC, 0x5E3E28
    with s.ici((0, 0, oz)):
        sol_et_tour(s, contour, h + 0.1, 0xD8CDB8, CABOCHON, (0.0, oz))
        s.fiche.update(milieu=4.0 + oz, soleil=[0.25, -0.70, -0.66])
        s.soleil((0.25, -0.70, -0.66), 7.0, 0xFFF0D4, angle=0.010)
        croisee = lambda m: (m, 1.0, 3.5, 1.5, 0)
        sud = [croisee(18.9 - 7.6), croisee(18.9 - 11.6), croisee(18.9 - 16.9)]
        face(s, (0, 0), (4.2, 0), 0, h, pierre, trous=[(2.1, 2.2, 3.6, 0.9, 0)])
        face(s, (4.8, 0), (4.8, -0.5), 0, h, enduit, UNI)
        face(s, (4.8, -0.5), (18.9, -0.5), 0, h, enduit, UNI)
        face(s, (18.9, -0.5), (18.9, 6.5), 0, h, enduit, UNI, trous=[croisee(3.5)])
        face(s, (18.9, 6.5), (4.8, 6.5), 0, h, enduit, UNI, trous=sud)
        face(s, (4.8, 6.5), (4.8, 6.0), 0, h, enduit, UNI)
        face(s, (4.2, 6.0), (0, 6.0), 0, h, pierre, trous=[(2.1, 1.0, 3.5, 1.3, 0)])
        face(s, (0, 6.0), (0, 0), 0, h, pierre)
        with repere_mur(s, (0, 0), (4.2, 0)):
            fenetre(s, 2.1, 2.2, 3.6, 0.9, 0, 0.6, pierre=pierre, petits=(2, 3), plomb=True, ciel=14.0)
        with repere_mur(s, (4.2, 6.0), (0, 6.0)):
            fenetre(s, 2.1, 1.0, 3.5, 1.3, 0, 0.6, pierre=pierre, petits=(2, 4), plomb=True, ciel=30.0)
        with repere_mur(s, (18.9, -0.5), (18.9, 6.5)):
            fenetre(s, 3.5, 1.0, 3.5, 1.5, 0, 0.6, pierre=pierre, petits=(2, 4), plomb=True, ciel=30.0, decale=1.3)
        with repere_mur(s, (18.9, 6.5), (4.8, 6.5)):
            for k, (m, y0, y1, l, t) in enumerate(sud):
                fenetre(s, m, y0, y1, l, t, 0.6, pierre=pierre, petits=(2, 4), plomb=True, ciel=36.0, decale=0.4 * k)
        # Les deux murs de refend, et leurs portes.
        mur_epais(s, (4.5, 6.0), (4.5, 0), 0.6, h, pierre, PIERRE, [(2.1, 1.4, 2.6, 2)], dedans=clair(pierre, 0.05))
        mur_epais(s, (14.6, 6.5), (14.6, -0.5), 0.6, h, enduit, UNI, [(3.5, 1.3, 2.5, 2)], dedans=pierre)
        # Les plafonds : des caissons dans le vestibule, des poutres et des solives dans les salles.
        plafond(s, 0, 4.2, 0, 6.0, h, 0xE6DCC4)
        poutres(s, 0, 4.2, 0, 6.0, h, 1.05, "z", 0xD8CCB0, 0.16, 0.14)
        poutres(s, 0, 4.2, 0, 6.0, h, 1.0, "x", 0xD8CCB0, 0.15, 0.14)
        for i in range(4):
            for j in range(6):
                s.tour((0.525 + 1.05 * i, h - 0.05, 0.5 + 1.0 * j), [(0.0, 0.0), (0.10, 0.0), (0.13, 0.03), (0.0, 0.05)], OR_ANCIEN, 8, OR, base=rot((1, 0, 0), math.pi))
        plafond_a_solives(s, 4.8, 14.3, -0.5, 6.5, h, 2.4, bois)
        plafond_a_solives(s, 14.9, 18.9, -0.5, 6.5, h, 2.0, bois)
    return contour


CARTELS_PINCE = [
    (1.3, 5.2, -math.pi / 2 + 0.7, "Logis Pincé", "Bâti vers 1530 pour Jean\nde Pincé, maire d'Angers,\npar Jean Delespine."),
    (3.3, 3.25, 0.0, "L'escalier", "Une vis de pierre dans sa tour.\nLes étages sont en travaux\ndepuis un certain temps."),
    (6.0, 5.4, math.pi, "Musée Pince-sans-rire", "Musée depuis 1889.\nIci, rien n'est drôle.\nC'est écrit sur la porte."),
    (11.6, 1.6, 0.0, "La cheminée", "On y ferait rôtir un bœuf.\nLe règlement du musée\nl'interdit, article 12."),
    (7.0, 0.6, 0.0, "Vase à figures perplexes", "Grèce, très ancien.\nLes personnages se demandent\nce qu'ils font là."),
    (13.2, 5.3, math.pi, "Chat momifié", "Égypte. Vexé depuis\ntrois mille ans.\nNe pas le regarder dans les yeux."),
    (8.4, 5.3, math.pi, "Armure de casseroles", "Portée à la bataille\nde la Cuisine, 1512.\nVictoire aux points."),
    (16.9, 0.6, 0.0, "La collection de pinces", "À sucre, à linge, à épiler,\nde crabe. La pince-monseigneur\nest prêtée à la police."),
    (16.0, 5.3, math.pi, "Casque de parade", "Japon. Les cornes servent\nà ne pas passer les portes."),
]


def pince_musee(s):
    logis_pince(s)
    oz, h = 0.5, 4.6
    with s.ici((0, 0, oz)):
        porte_chateau(s, 4.0, 2.8, 1.8)
        # Le vestibule : la vis de pierre, fermée par un cordon.
        escalier_vis(s, 2.1, 1.40, 1.2, 4.5, 18, 0xD9CFB8, depart=math.pi)
        cordon(s, [(0.5, 2.9), (3.7, 2.9)])
        bougeoir(s, 0.4, 2.3, 5.6, 0.10, 0.20, 5.0, FER, perso=0.4)
        s.lampe((2.1, 3.6, 4.2), 12.0, 0xFFD9A0, 0.12, perso=0.4)
        # La grande salle : la cheminée, la tenture, les vitrines, l'armure.
        cheminee(s, 9.55, -0.5, 2.9, h, 1.0)
        tenture_murale(s, (14.28, -0.2), (14.28, 2.1), 1.1, 3.9, 5, 2)
        tapis(s, 9.55, 3.2, 4.4, 2.6, 0x7E2B33, 0xD9B878)
        y = vitrine(s, 7.0, -0.05, 1.3, 0.7, 0.95)
        vase(s, 6.75, y, -0.05, 0.72, 0xB8683F)
        vase(s, 7.25, y, -0.05, 0.55, 0x2A2630, 0xB8683F)
        y = vitrine(s, 13.2, 6.05, 1.1, 0.7, 0.95)
        chat_momifie(s, 13.2, y, 6.05, 0.75, angle=math.pi)
        armure_de_casseroles(s, 8.4, 6.0, math.pi)
        coffre(s, 5.5, 2.2, 1.5, 0.74, 0.7, math.pi / 2)
        banc_musee(s, 9.55, 4.4, True)
        for x in (7.0, 12.0):
            lustre_couronne(s, x, 3.3, 3.0, h - 0.4, 0.6, 8, 4.0, FER, METAL, perso=0.5)
        # Le cabinet : la collection de pinces, le casque, un masque au mur.
        y = vitrine(s, 16.9, -0.05, 1.7, 0.7, 0.95)
        for k, (dx, kk, coul, st) in enumerate(((-0.62, 0.50, 0xC8CCD2, METAL), (-0.20, 0.36, 0xD9B04A, OR), (0.16, 0.30, 0xC9A468, BOIS), (0.50, 0.42, 0xC8483E, UNI))):
            pince(s, 16.9 + dx, y, -0.05 + 0.1 * (k % 2) - 0.1, kk, coul, math.pi / 2 + 0.25 * (k - 1.5), st)
        y = vitrine(s, 16.0, 6.05, 1.1, 0.7, 0.95)
        casque_de_parade(s, 16.0, y, 6.05, 0.62, angle=math.pi)
        with s.ici((18.84, 0, 1.2), -math.pi / 2):                        # le masque qui a oublié son texte
            s.boule((0, 2.0, 0), (0.22, 0.30, 0.06), 0xF2EBDC, 12, 8)
            for c in (-1, 1):
                s.boule((c * 0.08, 2.07, 0.05), (0.04, 0.022, 0.02), 0x2A2630, 6, 4)
            s.boule((0, 1.86, 0.05), (0.07, 0.05, 0.02), 0x2A2630, 8, 5)
        s.ecriteau("Masque de théâtre\nqui a oublié son texte", (18.84, 1.48, 1.2 + oz * 0), -math.pi / 2, 15, 0x291F33)
        lustre_couronne(s, 16.9, 3.3, 3.0, h - 0.4, 0.5, 6, 4.0, FER, METAL, perso=0.5)
        banc_musee(s, 16.9, 3.2, True)
        for x, z, a, titre, texte in CARTELS_PINCE:
            cartel(s, x, z, a, titre, texte)
