"""L'église du couvent de la Baumette, vue du dedans (voir salles.py et maisons_du_roi.py).

Le tour des murs, les hauteurs et les cinq lancettes du nord viennent du relevé laser et des vues de l'Inventaire (dossier
IA49006166) ; aucun plan du dedans n'est publié : il est supposé. La grotte de carton-pierre, la cuillère, le nœud de trop et la
grenouille sont inventés.
L'église court d'ouest en est ; on y entre par la galerie du cloître, au milieu du mur du sud. Dans sa salle elle est donc tournée
d'un quart de tour : ici x va vers le chœur (l'est), z vers le cloître (le sud).
"""
from maisons_du_roi import *  # noqa: F401,F403
from monuments import _unit
from monuments_faubourgs import degre, etoiles_de_voute
from monuments_sud import cintre_de_bois, mur_a_baies

DN, L, XP, ZOFF = 3.8, 26.2, 3.5, 8.0            # la demi-largeur, la longueur, la porte, le décalage dans la salle
H, FL = 8.0, 3.8                                 # les murs, la flèche du berceau de bois
GW, GH, FOND = 2.2, 4.0, 6.4                     # l'arche de la grotte, sa profondeur
RACCORD = 13.4                                   # où l'on a rallongé l'église
LANCETTES = (2.1, 7.0, 12.0, 17.6, 23.5)
ROCHE, CORDE, BURE = 0x9A8C7C, 0xD6C296, 0x7A6048


# --- La grotte de carton-pierre ------------------------------------------------------------------------------------------------------

def roche(s, f, nu, nv, coul, vers, graine=0, ecart=0.10):
    """Du faux rocher : une surface f(u, v) cassée en facettes, chacune sa teinte ; elle regarde vers le point `vers`."""
    tirage = np.random.RandomState(graine)
    g = [[np.asarray(f(i / nu, j / nv), float) for i in range(nu + 1)] for j in range(nv + 1)]
    p, n, c = [], [], []
    for j in range(nv):
        for i in range(nu):
            q = (g[j][i], g[j][i + 1], g[j + 1][i + 1], g[j + 1][i])
            for tri in (((0, 1, 2), (0, 2, 3)) if (i + j) % 2 else ((0, 1, 3), (1, 2, 3))):
                a, b, d = (q[k] for k in tri)
                m = np.cross(b - a, d - a)
                if np.linalg.norm(m) < 1e-7:
                    continue
                m = _unit(m)
                if m @ (np.asarray(vers, float) - a) < 0:
                    b, d, m = d, b, -m
                p += [a, b, d]
                n += [m] * 3
                c += [rvb((fonce if tirage.rand() < 0.5 else clair)(coul, ecart * tirage.rand()))] * 3
    s.lot(np.array(p), np.array(n), np.arange(len(p)).reshape(-1, 3), np.array(c), None, UNI)


def bosse(p):
    """Le relief du rocher, au point p."""
    x, y, z = p
    return math.sin(2.3 * z + 1.7 * x) * math.sin(1.9 * y + 1.1 * x + 0.5) + 0.6 * math.sin(4.7 * z - 3.1 * y + 2.2 * x) + 0.4 * math.sin(7.3 * x + 5.1 * y)


def arche(u):
    """Le tour de l'arche de la grotte, du pied sud (u = 0) au pied nord : (z, y)."""
    pied, d = GH - GW, u * (2 * (GH - GW) + math.pi * GW)
    if d < pied:
        return GW, d
    if d > pied + math.pi * GW:
        return -GW, max(0.0, 2 * pied + math.pi * GW - d)
    a = (d - pied) / GW
    return GW * math.cos(a), pied + GW * math.sin(a)


def dans_la_grotte(u, v):
    """La paroi : u d'un pied à l'autre par la voûte, v de l'arche au fond."""
    b = min(1.0, v / 0.22)
    b = b * b * (3 - 2 * b)
    if v < 0.5:
        x, w, h = -FOND * v, 2.35 + 0.80 * math.sin(math.pi * v), 3.9
    else:
        a = (v - 0.5) * math.pi
        x, w, h = -FOND / 2 * (1 + math.sin(a)), 3.15 * math.cos(a), 3.9 * (0.55 + 0.45 * math.cos(a))
    t = math.pi * u
    c, k = math.cos(t), arche(u)
    z = (1 - b) * k[0] + b * math.copysign(abs(c) ** 0.8, c) * w
    y = (1 - b) * k[1] + b * h * max(0.0, math.sin(t)) ** 0.62
    p = np.array([x, y, z])
    if 0 < u < 1:
        q = p - [x * 0.9 - 0.3, 1.3, 0.0]
        p = p + _unit(q) * 0.17 * b * bosse(p)
        p[1] = max(p[1], 0.03)
    return p


def bord_de_grotte(u, v):
    """Les rochers collés autour de l'arche, côté nef."""
    z, y = arche(u)
    n = _unit(np.array([0.0, max(0.0, y - (GH - GW)), z]))
    e = 0.80 + 0.22 * math.sin(9.0 * u * math.pi) + 0.12 * math.sin(23.0 * u)
    p = np.array([-0.04, y, z]) + n * e * v
    p[0] += (0.30 + 0.16 * math.sin(17.0 * u + 1.0)) * math.sin(math.pi * v) ** 0.7
    return p


def grotte(s):
    centre = (-FOND * 0.42, 1.4, 0.0)
    roche(s, dans_la_grotte, 26, 18, ROCHE, centre, 3)
    roche(s, bord_de_grotte, 34, 5, clair(ROCHE, 0.05), (4.0, 1.8, 0.0), 7)
    for k, (x, z, y, long, r) in enumerate(((-2.9, 1.15, 3.55, 0.95, 0.17), (-2.2, -0.9, 3.75, 0.55, 0.12), (-3.6, -1.35, 3.35, 0.80, 0.15), (-4.3, 0.75, 3.05, 0.50, 0.11), (-1.5, 1.3, 3.5, 0.45, 0.10), (-3.3, 0.25, 3.8, 0.60, 0.13))):
        s.tour((x, y, z), [(0.0, -long), (r * 0.35, -long * 0.55), (r, 0.0), (r * 1.6, 0.25)], clair(ROCHE, 0.08), 6, UNI, angle_vif=0.99)
    for x, z, h, r in ((-4.7, 1.75, 0.55, 0.22), (-5.2, -1.35, 0.75, 0.26), (-1.7, -2.45, 0.42, 0.24), (-4.2, -2.1, 0.40, 0.20)):
        s.tour((x, 0, z), [(r * 1.5, 0.0), (r, h * 0.35), (r * 0.45, h * 0.8), (0.0, h)], clair(ROCHE, 0.04), 7, UNI, angle_vif=0.99)
        s.colonne_solide(x, 0, z, r * 1.2, h)
    # Madeleine, sur son rocher, et son pot de parfum.
    s.tour((-4.9, 0, 0), [(1.05, 0.0), (0.90, 0.34), (0.66, 0.40), (0.55, 0.72), (0.0, 0.74)], clair(ROCHE, 0.10), 8, UNI, angle_vif=0.99)
    s.colonne_solide(-4.9, 0, 0, 0.95, 0.8)
    statue(s, -4.9, 0.0, math.pi / 2, 1.0, 0.73, 0xE6DCCB, "prie", None, "voile")
    vase(s, -4.35, 0.42, 0.42, 0.62, 0xD9A24A, 0x8C2B30)
    for c in (-1, 1):
        cierge(s, -4.1, c * 1.0, 0.0, 0.8, 5.0, perso=0.35)
    s.lampe((-2.2, 3.0, 0.0), 9.0, 0xFFD2A0, 0.12, perso=0.35)
    s.lampe((-3.95, 2.75, 0.0), 6.0, 0xFFE2B8, 0.08)
    s.lampe((-5.6, 1.0, 0.0), 5.0, 0xFFB070, 0.10)
    # La fuite : un seau, une serpillière, un pistolet à joint, et le panneau de rigueur.
    x, z = -2.9, 1.15
    s.tour((x, 0, z), [(0.0, 0.01), (0.15, 0.0), (0.20, 0.34), (0.215, 0.35), (0.195, 0.35), (0.15, 0.24), (0.0, 0.24)], 0x3E6B9A, 14, UNI)
    s.tour((x, 0.245, z), [(0.17, 0.0), (0.0, 0.002)], 0xA8CCDA, 14, GLACE)
    s.tube([(x + 0.21 * math.cos(t), 0.34 + 0.16 * math.sin(t), z + 0.05) for t in np.linspace(0, math.pi, 9)], 0.007, 0xB8BCC4, 5, METAL)
    s.colonne_solide(x, 0, z, 0.22, 0.4)
    depuis = len(s.lots)
    for q, (dx, dz, r) in enumerate(((0.05, 0.06, 0.52), (0.62, -0.18, 0.22), (-0.55, 0.28, 0.17))):
        s.poly([(r * (1 + 0.18 * math.sin(3 * t + q)) * math.cos(t), 0.8 * r * (1 + 0.18 * math.sin(3 * t + q)) * math.sin(t)) for t in np.linspace(0, math.tau, 19)[:-1]], (x + dx, 0.008 + 0.001 * q, z + dz), (0, 0, 1), (1, 0, 0), 0x6E8E9C, UNI, carte=False)
    s.colle(depuis)
    s.fiche.setdefault("gouttes", []).append(_place(s, (x, 2.62, z)) + [0.25, 1.7])
    with s.ici((-1.55, 0, 1.45), 1.25):                      # le panneau jaune que l'on trouve toujours à côté d'un miracle
        for c in (-1, 1):
            s.extruder([(-0.24, 0.0), (0.24, 0.0), (0.18, 0.86), (-0.18, 0.86)], (0, 0, c * 0.16), (1, 0, 0), _unit(np.array([0, 0.86, -c * 0.15])), 0.012, 0xF2C230, dos=True, carte=False)
        s.ecriteau("SOL\nGLISSANT", (0, 0.58, 0.085), 0.0, 14, 0x2A2430)
        s.ecriteau("miracle\nen cours", (0, 0.28, 0.135), 0.0, 11, 0x7E2B33)
        s.solide((0, 0.4, 0), (0.48, 0.8, 0.36))
    s.tube([(-2.35, 0.05, 2.0), (-2.02, 0.05, 2.12)], 0.035, 0xF4F1EA, 9)
    s.tube([(-2.02, 0.05, 2.12), (-1.90, 0.05, 2.165)], [0.018, 0.006], 0xF4F1EA, 7)
    s.boite((-2.42, 0.06, 1.98), (0.10, 0.10, 0.05), 0xC8483E)


def _place(s, p):
    """Un point, dans le repère de la salle."""
    b, o = s.repere
    return [round(float(k), 3) for k in b @ np.asarray(p, float) + o]


# --- Les murs, la voûte, le chœur --------------------------------------------------------------------------------------------------------

def eglise_baumette(s):
    vieux, neuf, bois = 0xE6D7BA, 0xE9E1D0, 0x6A4A30
    cave = [(0, GW), (-1.2, 2.75), (-3.2, 3.05), (-4.9, 2.55), (-6.1, 1.2), (-6.4, 0), (-6.1, -1.2), (-4.9, -2.55), (-3.2, -3.05), (-1.2, -2.75), (0, -GW)]
    contour = [(0, -DN), (L, -DN), (L, DN), (0, DN)] + cave
    s.fiche["contour"] = [[round(float(DN - z), 3), round(float(ZOFF + x), 3)] for x, z in contour]
    s.fiche.update(milieu=ZOFF + XP, hauteur=H + FL + 0.2, soleil=[-0.30, -0.62, -0.72])
    with s.ici((DN, 0, ZOFF), -math.pi / 2):
        s.soleil((-0.30, -0.62, -0.72), 6.5, 0xFFE9C4, angle=0.010)
        sol_plat(s, [(0, -DN), (L, -DN), (L, DN), (0, DN)], 0.0, 0xB9A78E, DALLES)
        sol_plat(s, [(0, -3.6), (0, 3.6)] + [(x * 1.12 - 0.1, z * 1.25) for x, z in cave[1:-1]], 0.0, 0x9C8B76, UNI)
        teintes = (0x2A50B0, 0xE09A2A, 0x3A8A5A, 0xB8283A, 0x2A50B0)
        # Les deux longs murs, d'un enduit avant le raccord, d'un autre après.
        baie = (2.4, 6.5, 1.1, 1)
        mur_a_baies(s, (0, -DN), (RACCORD, -DN), H, vieux, LANCETTES[:3], baie, teintes, 0.6, 30.0, UNI)
        mur_a_baies(s, (RACCORD, -DN), (L, -DN), H, neuf, [x - RACCORD for x in LANCETTES[3:]], baie, teintes, 0.6, 30.0, UNI, decale=3)
        face(s, (L, DN), (RACCORD, DN), 0, H, neuf, UNI)
        face(s, (RACCORD, DN), (0, DN), 0, H, vieux, UNI)
        for c in (-1, 1):                                      # la harpe de pierre du raccord
            for k in range(20):
                s.boite((RACCORD + (0.10 if k % 2 else -0.10), 0.20 + 0.40 * k, c * (DN - 0.006)), (0.62 if k % 2 else 0.40, 0.385, 0.03), TUFFEAU, style=PIERRE, biseau=0.008)
        # À l'ouest, l'arche de la grotte ; à l'est, la grande baie.
        face(s, (0, DN), (0, -DN), 0, H, vieux, UNI, arcs=[(DN, 2 * GW, GH, 2)], profil=cintre_de_bois(2 * DN, H, FL))
        s.solide((-0.2, 5.5, 0), (0.4, 3.0, 2 * DN))
        face(s, (L, -DN), (L, DN), 0, H, neuf, UNI, trous=[(DN, 2.7, 7.6, 3.4, 1)], profil=cintre_de_bois(2 * DN, H, FL))
        with repere_mur(s, (L, -DN), (L, DN)):
            vitrail(s, DN, 2.7, 7.6, 3.4, 0x2A50B0, 0.6, cintre=1, ciel=150.0, coul_ciel=0xFFF0D8)
            for c in (-1, 1):                                  # deux meneaux de plus : la baie est large
                s.boite((DN + c * 0.85, 3.9, -0.53), (0.09, 2.4, 0.12), 0xF0E6D0)
        # La voûte de bois, en coque de bateau : nue sur la nef, peinte en ciel de nuit au-dessus du chœur.
        berceau(s, 0, RACCORD, -DN, DN, H, FL, 0xB98A52, BOIS, "x", nu=6, nv=14)
        berceau(s, RACCORD, L, -DN, DN, H, FL, 0x35466E, UNI, "x", nu=6, nv=14)
        ciel = lambda a, b: (RACCORD + 0.3 + (L - RACCORD - 0.6) * a, H + FL * math.sqrt(max(0.0, 1.0 - (1.86 * b - 0.93) ** 2)) - 0.05, DN * (1.86 * b - 0.93))
        etoiles_de_voute(s, ciel, 90, 4, 1.1)
        for k in range(1, 13):                                 # les couvre-joints, comme les côtes d'une coque
            x = L * k / 13
            s.tube([(x, H + FL * math.sin(t) - 0.02, -DN * math.cos(t)) for t in np.linspace(0, math.pi, 17)], 0.045, 0x8A6240 if x < RACCORD else 0xC9A24E, 5, UNI, bouts=False)
        for x in (4.6, 9.4, 14.6, 20.0):
            s.boite((x, H + 0.14, 0), (0.24, 0.28, 2 * DN), bois, style=BOIS, sans="zZ")
            s.boite((x, H + FL / 2 + 0.1, 0), (0.18, FL - 0.3, 0.18), bois, style=BOIS, sans="yY")
            for c in (-1, 1):
                s.boite((x, H - 0.16, c * (DN - 0.14)), (0.30, 0.34, 0.28), clair(TUFFEAU, 0.04), style=PIERRE)
        for c in (-1, 1):                                      # les sablières
            s.boite((L / 2, H + 0.05, c * (DN - 0.09)), (L, 0.24, 0.18), bois, style=BOIS, sans="xX")
        grotte(s)
        # Le chœur : deux degrés, l'autel sous la grande baie, une petite porte.
        degre(s, 20.8, L, 2 * DN, 0.16, 0xC9B89C)
        degre(s, 22.6, L, 2 * DN, 0.32, 0xD2C2A6)
        s.rampe((20.45, 0.0, 0.0), (20.95, 0.16, 0.0), 2 * DN)
        s.rampe((22.25, 0.16, 0.0), (22.75, 0.32, 0.0), 2 * DN)
        porte_close(s, 21.6, DN - 0.05, math.pi)
    return contour


# --- Ce qu'on y montre ------------------------------------------------------------------------------------------------------------------

def cuillere_geante(s, x, z, k=1.0, bois=0xB98A52):
    """La cuillère du novice, debout contre le mur du nord : le manche, le cuilleron creux tourné vers la nef."""
    with s.ici((x, 0, z), base=rot((1, 0, 0), -0.07)):
        s.tube([(0, 0.02, 0.10), (0.02, 0.8 * k, 0.10), (-0.01, 1.7 * k, 0.12), (0, 2.32 * k, 0.10)], [0.115 * k, 0.080 * k, 0.070 * k, 0.095 * k], bois, 10, BOIS)
        s.boule((0, 0.05, 0.10), 0.135 * k, clair(bois, 0.05), 10, 7, BOIS)
        y, a, b = 2.86 * k, 0.40 * k, 0.60 * k
        s.nappe(lambda u, v: (a * v * math.cos(u * math.tau), y + b * v * math.sin(u * math.tau), 0.20 - 0.17 * k * (1 - v * v)), 26, 6, clair(bois, 0.10), BOIS, carte=False, envers=True)
        s.nappe(lambda u, v: (a * 1.07 * v * math.cos(u * math.tau), y + b * 1.05 * v * math.sin(u * math.tau), 0.20 - 0.24 * k * math.sqrt(max(0.0, 1 - v * v))), 26, 6, bois, BOIS, carte=False)
        s.tube([(a * 1.03 * math.cos(t), y + b * 1.02 * math.sin(t), 0.20) for t in np.linspace(0, math.tau, 27)[:-1]], 0.028 * k, bois, 6, BOIS, True)
    s.solide((x, 1.7 * k, z + 0.12), (0.8 * k, 3.4 * k, 0.4))


def ecuelle_geante(s, x, z, r=0.82):
    """L'écuelle, sa soupe, un croûton qui dérive, et l'escabeau pour y aller."""
    s.tour((x, 0, z), [(0.0, 0.02), (r * 0.52, 0.0), (r * 0.55, 0.06), (r * 0.86, 0.34), (r, 0.62), (r * 0.94, 0.64), (r * 0.80, 0.40), (0.0, 0.38)], 0x9A7048, 24, BOIS)
    s.tour((x, 0.50, z), [(r * 0.88, 0.0), (0.0, 0.012)], 0xC98A3A, 24, UNI)
    s.solide((x, 0.33, z), (1.5 * r, 0.66, 1.5 * r))
    s.solide((x, 0.33, z), (1.5 * r, 0.66, 1.5 * r), math.pi / 4)
    s.boite((x + 0.22, 0.55, z - 0.16), (0.30, 0.13, 0.24), 0xD9A860, 0.6, style=PAIN, biseau=0.03)
    s.tube([(x + 0.22, 0.60, z - 0.16), (x + 0.24, 0.98, z - 0.16)], 0.008, 0x8A6240, 5, BOIS)
    s.extruder([(0.0, 0.0), (0.24, 0.10), (0.0, 0.22)], (x + 0.24, 0.72, z - 0.16), (1, 0, 0), HAUT, 0.006, 0xF4ECD8, dos=True, carte=False)
    for q in range(9):
        w = q * 2.4
        rr = 0.18 * math.sqrt(q)
        s.boule((x + rr * math.cos(w), 0.515, z + rr * math.sin(w)), (0.045, 0.018, 0.045), (0xE07A2A, 0x5E8A3A, 0xF0E0B0)[q % 3], 7, 4)
    with s.ici((x + r + 0.24, 0, z + 0.05), math.pi / 2):    # un petit escabeau
        for k in range(3):
            s.boite((0, 0.20 * (k + 1), -0.16 * k), (0.42, 0.035, 0.18), 0xC9A06A, style=BOIS)
        for c in (-1, 1):
            s.tube([(c * 0.20, 0.0, 0.10), (c * 0.20, 0.62, -0.38)], 0.022, 0xA87C48, 6, BOIS)
        s.solide((0, 0.3, -0.14), (0.46, 0.6, 0.5))


def corde_a_noeuds(s):
    """La ceinture des Cordeliers, en grand, contre le mur du sud : trois nœuds pour trois vœux, et un dernier."""
    x, z = 7.45, DN - 0.13
    s.boite((x, 5.12, z + 0.05), (0.9, 0.14, 0.16), CHENE_VIEUX, style=BOIS)
    s.tube([(x, 5.05, z), (x + 0.03, 3.6, z), (x - 0.02, 2.2, z), (x + 0.02, 0.85, z), (x, 0.62, z)], 0.052, CORDE, 9, TISSU)
    for q, y in enumerate((4.15, 3.20, 2.25, 1.30)):
        for t in (0.0, 0.75, 1.5):
            s.tube([(x + 0.125 * math.cos(w), y + (0.055 + 0.05 * math.sin(2 * w + t)) * math.sin(w + t), z + 0.105 * math.sin(w)) for w in np.linspace(0, math.tau, 15)[:-1]], 0.042, clair(CORDE, 0.03 * q), 7, TISSU, True)
        mot = ("PAUVRETÉ", "CHASTETÉ", "OBÉISSANCE", "ACHETER DU PAIN")[q]
        large = 1.02 if q < 3 else 1.48
        with s.ici((x - 0.26 - large / 2, y, DN - 0.03), math.pi):
            s.boite((0, 0, 0), (large, 0.30, 0.03), 0x5A3826 if q < 3 else 0x7E2B33, style=BOIS)
            s.ecriteau(mot, (0, 0, 0.022), 0.0, 26, 0xF4E4B8)
    s.tour((x, 0.62, z), [(0.0, -0.36), (0.085, -0.34), (0.055, -0.02), (0.0, 0.0)], CORDE, 9, TISSU)


def sandale(s, x, y, z, angle=0.0, k=1.0, cuir=0x8A5A34):
    with s.ici((x, y, z), angle):
        semelle = [(0.045 * math.cos(t) * (1.0 if math.sin(t) > 0 else 0.86), 0.14 * math.sin(t)) for t in np.linspace(0, math.tau, 15)[:-1]]
        s.extruder([(a * k, -b * k) for a, b in semelle][::-1], (0, 0, 0), (1, 0, 0), (0, 0, -1), 0.018 * k, fonce(cuir, 0.2), dos=True, carte=False)
        for d, h in ((0.055, 0.050), (0.0, 0.056), (-0.085, 0.060)):
            s.tube([(-0.046 * k, 0.012 * k, d * k), (-0.030 * k, h * k, d * k), (0.030 * k, h * k, d * k), (0.046 * k, 0.012 * k, d * k)], 0.010 * k, cuir, 5)


def penderie(s, x):
    """Les sandales de la communauté, rangées par saison."""
    with s.ici((x, 0, DN - 0.02), math.pi):
        s.boite((0, 1.26, 0.02), (2.1, 1.90, 0.04), 0x6A4630, style=BOIS)
        for q, (y, mot) in enumerate(((1.42, "ÉTÉ"), (0.62, "HIVER"))):
            s.boite((0, y, 0.18), (2.1, 0.04, 0.34), 0x8A6240, style=BOIS)
            s.boite((0, y + 0.55, 0.05), (0.86, 0.22, 0.02), 0xE6DAC0, biseau=0.0)
            s.ecriteau(mot, (0, y + 0.55, 0.066), 0.0, 24, 0x7E2B33)
            for k in range(5):
                for c in (-1, 1):
                    with s.ici((-0.80 + 0.40 * k + 0.082 * c, y + 0.215, 0.10), base=rot((1, 0, 0), math.pi / 2 - 0.22)):
                        sandale(s, 0, 0, 0, 0.05 * c, 1.32, (0xA06A3C, 0xB07A48, 0x8A5A34)[k % 3])
        s.solide((0, 1.0, 0.18), (2.1, 2.0, 0.36))


def chevalet(s, x, z, angle):
    """La toile que le roi n'a pas finie : du ciel, puis plus rien."""
    with s.ici((x, 0, z), angle):
        for a, b in (((-0.42, 0.0, 0.12), (-0.06, 2.15, -0.08)), ((0.42, 0.0, 0.12), (0.06, 2.15, -0.08)), ((0.0, 0.0, -0.62), (0.0, 2.05, -0.10))):
            s.tube([a, b], 0.026, 0xA87C48, 6, BOIS)
        s.boite((0, 0.78, 0.10), (1.10, 0.05, 0.10), 0xA87C48, style=BOIS)
        with s.ici((0, 1.32, 0.06), base=rot((1, 0, 0), -0.09)):
            s.boite((0, 0, 0), (1.36, 1.02, 0.035), 0xF4ECDA)
            depuis = len(s.lots)

            def peint(pts, coul, dz):
                s.poly(pts, (0, 0, 0.019 + dz), (1, 0, 0), HAUT, coul, UNI, carte=False)
            peint([(-0.62, 0.02), (-0.30, 0.07), (0.05, 0.01), (0.34, 0.06), (0.62, 0.0), (0.62, 0.45), (-0.62, 0.45)], 0x7EB2D8, 0.0)
            for cx, cy, r in ((-0.30, 0.27, 0.11), (-0.17, 0.30, 0.14), (-0.03, 0.26, 0.10), (0.33, 0.20, 0.08), (0.43, 0.22, 0.10)):
                peint([(cx + r * math.cos(t), cy + 0.62 * r * math.sin(t)) for t in np.linspace(0, math.tau, 15)[:-1]], 0xF8F6F0, 0.001 + 0.0004 * cx)
            for q in range(9):                                 # la pluie, qui n'était pas prévue
                u = -0.52 + 0.13 * q
                peint([(u, 0.02 - 0.05 * (q % 3)), (u + 0.012, 0.02 - 0.05 * (q % 3)), (u - 0.028, -0.16 - 0.07 * (q % 4)), (u - 0.040, -0.16 - 0.07 * (q % 4))], 0x8CB8D4, 0.002)
            croquis = [(-0.60, -0.36), (-0.40, -0.30), (-0.28, -0.12), (-0.05, -0.10), (0.10, -0.16), (0.30, -0.20), (0.60, -0.38)]
            for (a0, b0), (a1, b1) in zip(croquis[:-1], croquis[1:]):
                s.tube([(a0, b0, 0.022), (a1, b1, 0.022)], 0.003, 0x4A4650, 4, bouts=False)
            for a0, b0, l, h in ((-0.24, -0.10, 0.17, 0.09), (-0.05, -0.10, 0.10, 0.06)):
                s.tube([(a0, b0, 0.022), (a0, b0 + h, 0.022), (a0 + l / 2, b0 + h * 1.6, 0.022), (a0 + l, b0 + h, 0.022), (a0 + l, b0, 0.022)], 0.003, 0x4A4650, 4, bouts=False)
            s.colle(depuis)
            s.ecriteau("à finir", (0.44, -0.43, 0.024), 0.0, 8, 0x8C5A3A)
        s.solide((0, 1.0, -0.2), (1.2, 2.0, 0.8))
    d = np.array([math.sin(angle), 0, math.cos(angle)])
    t = np.array([x, 0, z]) + d * 0.95
    tabouret(s, float(t[0]), float(t[2]), 0.50, 0x7E2B33, 0x5A3826)
    s.boite((float(t[0]), 0.525, float(t[2])), (0.30, 0.012, 0.22), 0xB98A52, 0.5, style=BOIS)
    for q, coul in enumerate((0x7EB2D8, 0xF8F6F0, 0xC8483E, 0xE0B040, 0x5E8A4A)):
        s.boule((float(t[0]) - 0.09 + 0.045 * q, 0.536, float(t[2]) + 0.03 * math.sin(q * 2.0)), (0.018, 0.008, 0.016), coul, 7, 4)


def grenouille(s, x, y, z, k=1.0, vert=0x6E9A3E):
    s.boule((x, y + 0.045 * k, z), (0.060 * k, 0.045 * k, 0.070 * k), vert, 12, 8)
    s.boule((x, y + 0.080 * k, z + 0.045 * k), (0.052 * k, 0.034 * k, 0.045 * k), clair(vert, 0.08), 12, 8)
    for c in (-1, 1):
        s.boule((x + c * 0.030 * k, y + 0.112 * k, z + 0.050 * k), 0.019 * k, clair(vert, 0.12), 8, 6)
        s.boule((x + c * 0.032 * k, y + 0.114 * k, z + 0.066 * k), 0.009 * k, 0x1E1A20, 7, 5)
        s.tube([(x + c * 0.055 * k, y + 0.05 * k, z - 0.03 * k), (x + c * 0.095 * k, y + 0.055 * k, z + 0.01 * k), (x + c * 0.075 * k, y + 0.008 * k, z + 0.045 * k)], [0.020 * k, 0.016 * k, 0.012 * k], vert, 6)
        s.tube([(x + c * 0.040 * k, y + 0.050 * k, z + 0.060 * k), (x + c * 0.052 * k, y + 0.006 * k, z + 0.090 * k)], [0.012 * k, 0.010 * k], vert, 6)


def coin_du_temps(s):
    """René Cheux et la pluie : la grenouille dans son bocal, le baromètre, la girouette, et la tour en petit."""
    n = -DN
    y = cage_de_verre(s, 9.35, n + 0.42, 0.62, 0.50, 0.92, 0.62, 0.0, feutre=0x4E6A3A)
    grenouille(s, 9.27, y + 0.20, n + 0.44, 1.25)
    for c in (-1, 1):
        s.tube([(9.27 + c * 0.07, y, n + 0.50), (9.27 + c * 0.055, y + 0.50, n + 0.26)], 0.008, 0xC9A06A, 5, BOIS)
    for q in range(6):
        t = (q + 0.6) / 6.2
        s.tube([(9.27 - 0.07 + 0.015 * t, y + 0.50 * t, n + 0.50 - 0.24 * t), (9.27 + 0.07 - 0.015 * t, y + 0.50 * t, n + 0.50 - 0.24 * t)], 0.007, 0xC9A06A, 5, BOIS)
    for q in range(8):
        s.boule((9.12 + 0.065 * q, y + 0.012, n + 0.30 + 0.05 * (q % 3)), (0.04, 0.02, 0.035), (0x5E8A3A, 0x7A9A4E)[q % 2], 7, 4)
    # Le baromètre local : un seul temps, plusieurs mots pour le dire.
    with s.ici((9.35, 2.55, n + 0.02)):
        b = rot((1, 0, 0), math.pi / 2)
        s.tour((0, 0, 0), [(0.56, 0.0), (0.56, 0.05), (0.52, 0.08), (0.47, 0.06), (0.46, 0.035)], 0x7A5236, 30, BOIS, base=b)
        s.tour((0, 0, 0), [(0.465, 0.034), (0.0, 0.036)], 0xF6EFDC, 30, UNI, base=b)
        for a, mot in ((-1.12, "BRUINE"), (-0.38, "PLUIE"), (0.42, "AVERSE"), (1.12, "BEAU\n(rumeur)")):
            s.ecriteau(mot, (0.30 * math.sin(a), 0.33 * math.cos(a) - 0.02, 0.050), 0.0, 11, 0x3A2A28)
        s.boite((0.115 * math.sin(-0.42), 0.115 * math.cos(-0.42), 0.054), (0.018, 0.30, 0.008), 0xB0303A, base=rot((0, 0, 1), 0.42), biseau=0.0)
        s.boule((0, 0, 0.056), 0.028, LAITON, 9, 5, OR)
        s.ecriteau("TEMPS LOCAL", (0, -0.24, 0.050), 0.0, 12, 0x7E2B33)
    # La tour de 1870, au dixième.
    x, z = 10.75, n + 0.52
    s.boite((x, 0.30, z), (0.86, 0.60, 0.86), CHENE_VIEUX, style=BOIS)
    s.boite((x, 1.32, z), (0.36, 1.44, 0.36), 0xD9CDB4, style=PIERRE)
    for q in range(4):
        s.boite((x, 0.84 + 0.33 * q, z + 0.182), (0.07, 0.15, 0.006), 0x3E4A5E, biseau=0.0)
    s.boite((x, 2.06, z), (0.48, 0.06, 0.48), clair(TUFFEAU, 0.04), style=PIERRE)
    for c in (-1, 1):
        for d in (-1, 1):
            s.tube([(x + c * 0.21, 2.09, z + d * 0.21), (x + c * 0.21, 2.25, z + d * 0.21)], 0.008, FER, 5, METAL)
        s.tube([(x - 0.21, 2.25, z + c * 0.21), (x + 0.21, 2.25, z + c * 0.21)], 0.006, FER, 5, METAL)
        s.tube([(x + c * 0.21, 2.25, z - 0.21), (x + c * 0.21, 2.25, z + 0.21)], 0.006, FER, 5, METAL)
    s.tube([(x, 2.08, z), (x, 2.72, z)], 0.009, FER, 6, METAL)
    for q in range(4):                                         # l'anémomètre et ses quatre coupelles
        w = math.tau * q / 4 + 0.3
        s.tube([(x, 2.70, z), (x + 0.16 * math.cos(w), 2.70, z + 0.16 * math.sin(w))], 0.005, FER, 4, METAL)
        s.boule((x + 0.17 * math.cos(w), 2.70, z + 0.17 * math.sin(w)), 0.032, 0xC87A46, 8, 5, METAL)
    s.solide((x, 1.1, z), (0.86, 2.2, 0.86))


def longue_vue(s, x, z):
    """La vue est comprise, la fenêtre est un peu haute : une lunette à pièces et son escabeau."""
    s.tour((x, 0, z), [(0.0, 0.0), (0.24, 0.0), (0.22, 0.05), (0.055, 0.10), (0.05, 1.15), (0.08, 1.20), (0.0, 1.22)], 0x3E5A6E, 12, METAL)
    with s.ici((x, 1.36, z), base=rot_y(math.pi) @ rot((1, 0, 0), -0.75)):
        for c in (-1, 1):
            s.tube([(c * 0.085, 0, -0.24), (c * 0.085, 0, 0.20), (c * 0.085, 0, 0.34)], [0.055, 0.075, 0.090], 0x4E7288, 10, METAL)
        s.boite((0, -0.02, 0.0), (0.26, 0.16, 0.26), 0x3E5A6E, style=METAL, biseau=0.03)
    s.boite((x, 1.02, z + 0.075), (0.22, 0.26, 0.05), 0xE0B040, style=METAL)
    s.ecriteau("1 ÉCU\nles 3 minutes", (x, 1.03, z + 0.108), 0.0, 6, 0x2A2430)
    s.colonne_solide(x, 0, z, 0.24, 1.6)


def tronc(s, x, z):
    s.tour((x, 0, z), [(0.0, 0.0), (0.15, 0.0), (0.13, 0.05), (0.05, 0.10), (0.05, 0.86), (0.0, 0.88)], CHENE_VIEUX, 10, BOIS)
    s.boite((x, 1.02, z), (0.34, 0.30, 0.28), 0x6A4630, style=BOIS)
    s.boite((x, 1.175, z), (0.12, 0.012, 0.02), 0x1E1A20)
    for dx in (-0.12, 0.12):
        s.boite((x + dx, 1.02, z - 0.145), (0.035, 0.32, 0.012), FER, style=METAL)
    s.ecriteau("POUR LES\nPAUVRES\n(c'est nous)", (x, 1.03, z - 0.152), math.pi, 7, 0xF4E4B8)
    s.solide((x, 0.6, z), (0.34, 1.2, 0.28))


def boutique_de_la_grotte(s, x, z):
    """Ce qui goutte est mis en bouteille."""
    table_bois(s, (x, 0, z), (1.35, 0.80, 0.52), 0x8A6242, pieds="droits")
    s.solide((x, 0.4, z), (1.35, 0.8, 0.52))
    for q in range(6):
        bouteille(s, x - 0.52 + 0.18 * q, 0.825, z - 0.04 + 0.05 * (q % 2), (0x8CC0D0, 0x9CCBD8)[q % 2], 0.95, etiquette=0xF4F8FA, genre="vin")
    s.boite((x + 0.02, 0.89, z + 0.21), (0.62, 0.13, 0.012), 0xF4ECD8, base=rot((1, 0, 0), -0.25), biseau=0.0)
    s.ecriteau("EAU DE FUITE, 2 €", (x + 0.02, 0.892, z + 0.224), 0.0, 10, 0x35568E)


CARTELS_BAUMETTE = [
    (2.05, 0.95, 0.35, "Couvent de la Baumette", "Fondé par le roi René pour des\nCordeliers. Première pierre en 1452.\nUn bout de Provence, sans le soleil."),
    (-1.15, -1.55, 0.95, "La grotte", "La vraie Sainte-Baume est en Provence :\nMadeleine s'y serait retirée.\nCelle-ci est en carton. Elle fuit."),
    (3.05, -2.65, 0.0, "La cuillère du novice", "Rabelais, novice ici ? On le raconte,\npersonne ne l'a prouvé. La cuillère,\nelle, mesure trois mètres."),
    (7.75, -2.55, 0.0, "La vue", "Vœu de pauvreté, mais vue sur la Maine.\nLa fenêtre est un peu haute.\nOn a signalé le problème en 1452."),
    (9.95, -2.65, 0.0, "René Cheux, météorologue", "En 1870 il élève ici une tour pour\nobserver le ciel. Elle est détruite\nen 1944. La grenouille a tenu bon."),
    (7.95, 2.65, math.pi, "La corde des Cordeliers", "Trois nœuds pour trois vœux.\nLe quatrième, c'est pour ne pas\noublier le pain."),
    (9.15, 2.75, math.pi + 0.25, "La penderie", "Sandales d'été, sandales d'hiver.\nCe sont les mêmes.\nC'est ça, la règle."),
    (12.65, -2.75, 0.0, "1616", "L'église est rallongée, avec un clocher\nneuf et un grand autel.\nCherchez le raccord. Nous aussi."),
    (13.95, -1.75, -math.pi / 2, "Les stalles", "Sous le siège, un petit appui : on\ns'assied en ayant l'air debout.\nCela s'appelle une miséricorde."),
    (4.75, 2.55, math.pi, "Le cloître", "Ses galeries datent de 1757 environ,\nsous le père Didau des Mazières.\nOn y tourne en rond. C'est prévu."),
    (11.75, 0.35, -math.pi / 2 - 0.2, "Le tableau du roi", "René peignait, dit-on. Il a commencé\npar le ciel, puis il s'est mis\nà pleuvoir. Il attend une éclaircie."),
]


def baumette(s):
    eglise_baumette(s)
    porte_chateau(s, ZOFF + XP, 3.0, 2.0)
    with s.ici((DN, 0, ZOFF), -math.pi / 2):
        n = -DN
        boutique_de_la_grotte(s, 1.35, n + 0.36)
        cuillere_geante(s, 4.45, n + 0.30)
        ecuelle_geante(s, 4.75, n + 1.55)
        longue_vue(s, 6.85, n + 0.95)
        coin_du_temps(s)
        corde_a_noeuds(s)
        penderie(s, 10.55)
        tronc(s, 5.55, DN - 0.32)
        corde_de_cloche(s, 1.25, 3.25, H + 2.2)
        with s.ici((1.25, 0, DN - 0.03), math.pi):
            enseigne(s, "NE SONNER QUE\nPOUR LA SOUPE", 0, 2.35, 0.0, 1.30, 20, 0x6A4630, 0xF4E4B8, 0.50)
        chevalet(s, 12.75, 1.55, -math.pi / 2 - 0.45)
        for x in (8.5, 9.9):                                   # quelques bancs au milieu, tournés vers le chœur
            banc_eglise(s, x, 0.0, 2.3)
        # Le chœur des Récollets : les stalles face à face, le lutrin, l'autel sous la grande baie.
        rang_de_stalles(s, 17.3, n + 0.62, 5.6, 1.0, 7, 0x5E3A26, (1, 5))
        rang_de_stalles(s, 17.3, DN - 0.62, 5.6, -1.0, 7, 0x5E3A26, (3,))
        lutrin(s, 17.3, 0.0, math.pi / 2)
        with s.ici((0, 0.32, 0)):
            autel(s, 24.3, 0.0, 2.6, 1.05, 0.95, 0.0, 0x9A2636)
            for c in (-1, 1):
                cierge(s, 23.6, c * 1.95, 0.0, 1.25, 8.0, perso=0.5)
                bougeoir(s, 24.45, 1.10, c * 0.95, 0.16, 0.24, 3.0)
            croix(s, 24.5, 1.10, 0, 0.8)
        for x, f in ((4.0, 7.0), (11.2, 6.0), (17.3, 7.0)):
            lustre_couronne(s, x, 5.2, 0.0, H, 0.85, 8, f, FER, METAL, perso=0.6)
        s.lampe((22.4, 4.4, 0.0), 14.0, 0xFFD9A0, 0.15, perso=0.4)
        for x, z, a, titre, texte in CARTELS_BAUMETTE:
            cartel(s, x, z, a, titre, texte)
