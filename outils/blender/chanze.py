"""Le cellier du manoir de Chanzé, vu du dedans (voir salles.py et maisons_du_roi.py).

Le tour des murs et le toit viennent du relevé laser de l'IGN ; ce qu'on y rangeait, de l'inventaire de 1471 résumé par le dossier
IA49010840 : le pressoir commandé par la reine Isabelle, les barriques du vin que le roi René faisait envoyer jusqu'en Provence. Le
dedans est supposé ; les étiquettes, elles, sont inventées.
La porte est au milieu du long mur ; le pressoir à main gauche, les barriques à main droite.
"""
from maisons_du_roi import *  # noqa: F401,F403
from demeures import coupe
from monuments import _unit
from monuments_sud import pignon

OZ_C, P, DEMI_C = 9.0, 5.4, 7.8                  # le milieu de la salle, sa profondeur, sa demi-longueur
MUR, FAITE = 3.0, 6.0
VIN, MOUT = 0x5E1F3A, 0x7A2A4C


def cellier(s):
    pierre, enduit, bois = 0xA39684, 0xE9DEC6, 0x5E4028
    contour = [(0, -DEMI_C), (P, -DEMI_C), (P, DEMI_C), (0, DEMI_C)]
    s.fiche["contour"] = [[round(float(x), 3), round(float(z + OZ_C), 3)] for x, z in contour]
    s.fiche.update(milieu=OZ_C, hauteur=FAITE + 0.2, soleil=[-0.62, -0.62, 0.34])
    with s.ici((0, 0, OZ_C)):
        s.soleil((-0.62, -0.62, 0.34), 6.0, 0xFFE2B0, angle=0.012)
        sol_plat(s, contour, 0.0, 0x8F8574, DALLES)
        jour = (1.35, 2.45, 0.75, 0)
        fond = [DEMI_C - 5.3, DEMI_C - 0.9, DEMI_C + 5.9]
        teintes = (0xB8283A, 0xE09A2A, 0x3A8A5A)
        face(s, (P, -DEMI_C), (P, DEMI_C), 0, MUR, pierre, PIERRE, trous=[(m,) + jour for m in fond])
        with repere_mur(s, (P, -DEMI_C), (P, DEMI_C)):
            for k, m in enumerate(fond):
                vitrail(s, m, *jour[:3], teintes[k], 0.45, cintre=0, pierre=TUFFEAU, ciel=46.0, meneau=False)
        face(s, (0, DEMI_C), (0, -DEMI_C), 0, MUR, pierre, PIERRE)
        for a, b, coul, style in (((0, -DEMI_C), (P, -DEMI_C), enduit, UNI), ((P, DEMI_C), (0, DEMI_C), enduit, UNI)):
            face(s, a, b, 0, MUR, coul, style, trous=[(P / 2, 3.55, 4.75, 0.80, 2)], profil=pignon(P, MUR, FAITE))
            with repere_mur(s, a, b):
                vitrail(s, P / 2, 3.55, 4.75, 0.80, 0xE09A2A if a[0] else 0x2A50B0, 0.45, cintre=2, pierre=TUFFEAU, ciel=40.0, meneau=False)
        with s.ici((P, 0, 0), -math.pi / 2):
            toit_a_fermes(s, -DEMI_C, DEMI_C, 0.0, P, MUR, FAITE, bois, 0xB08A5C, 3.9)
        sous_rampant(s, (0.0, MUR, 0.0), (P / 2, FAITE, 0.0), 2 * DEMI_C, 0.25)
        sous_rampant(s, (P, MUR, 0.0), (P / 2, FAITE, 0.0), 2 * DEMI_C, 0.25)
    return contour


# --- Le pressoir --------------------------------------------------------------------------------------------------------------------------

def pressoir(s, x, coul=0x6E4C30):
    """Un pressoir à longue étreinte : un arbre de chêne de six mètres, tenu d'un bout entre deux jumelles, tiré de l'autre par une vis
    et sa pierre ; dessous, la maie, le marc et ses calles."""
    def poutre(centre, taille, c=coul, base=None):
        s.boite(centre, taille, c, style=BOIS, base=base, biseau=0.03)
    z0, z1 = -7.25, -0.95
    pente = math.atan2(0.62, z1 - z0)
    yb = lambda z: 1.72 + (z - z0) * math.tan(pente)
    # L'arbre, et une deuxième pièce chevillée dessus.
    milieu = (z0 + z1) / 2
    poutre((x, yb(milieu), milieu), (0.56, 0.58, (z1 - z0) / math.cos(pente)), base=rot((1, 0, 0), -pente))
    poutre((x, yb(milieu - 0.9) + 0.46, milieu - 0.9), (0.42, 0.34, 4.2), clair(coul, 0.06), base=rot((1, 0, 0), -pente))
    for z in (-6.4, -5.0, -3.4):
        s.boite((x, yb(z) + 0.30, z), (0.62, 0.86, 0.07), 0x3A3438, style=METAL)
    for z in (-6.95, -3.75):                                  # les jumelles, leur chapeau, leurs clefs
        for c in (-1, 1):
            poutre((x + c * 0.48, 1.55, z), (0.26, 3.1, 0.34), fonce(coul, 0.10))
            poutre((x + c * 0.48, 0.10, z), (0.44, 0.20, 0.90), fonce(coul, 0.16))
        poutre((x, 3.00, z), (1.50, 0.26, 0.40), fonce(coul, 0.06))
        poutre((x, yb(z) + (0.78 if z < -5 else -0.42), z), (1.36, 0.16, 0.20), clair(coul, 0.10))
    # La vis, l'écrou, la pierre, et les bras que l'on pousse en tournant.
    zv = z1 + 0.35
    s.tour((x, 0, zv), [(0.0, 0.58), (0.115, 0.58), (0.115, 2.98), (0.16, 3.02), (0.14, 3.16), (0.0, 3.20)], clair(coul, 0.12), 14, BOIS)
    tours, nb = 9, 9 * 12
    s.tube([(x + 0.135 * math.cos(math.tau * tours * k / nb), 0.95 + 1.95 * k / nb, zv + 0.135 * math.sin(math.tau * tours * k / nb)) for k in range(nb + 1)], 0.030, clair(coul, 0.20), 5, BOIS, bouts=False)
    poutre((x, yb(zv), zv), (0.62, 0.62, 0.52), fonce(coul, 0.08))
    s.tour((x, 0, zv), [(0.0, 0.0), (0.56, 0.0), (0.58, 0.05), (0.58, 0.46), (0.54, 0.52), (0.0, 0.52)], 0xA89C8A, 18, PIERRE)
    for w in (0.5, 0.5 + math.pi / 2):
        d = np.array([math.cos(w), 0, math.sin(w)])
        s.tube([np.array([x, 0.76, zv]) - d * 0.78, np.array([x, 0.76, zv]) + d * 0.78], 0.036, 0x9A7048, 7, BOIS)
    s.colonne_solide(x, 0, zv, 0.70, 1.0)
    # La maie : un grand plateau à rebords, sa goulotte, la cuve qui attend dessous.
    zm = -5.35
    for c in (-1, 1):
        poutre((x + c * 0.72, 0.17, zm), (0.26, 0.34, 2.3), fonce(coul, 0.20))
    poutre((x, 0.42, zm), (2.10, 0.16, 2.30), clair(coul, 0.06))
    for c in (-1, 1):
        poutre((x + c * 1.01, 0.56, zm), (0.09, 0.20, 2.30), clair(coul, 0.02))
        poutre((x, 0.56, zm + c * 1.11), (2.10, 0.20, 0.09), clair(coul, 0.02))
    s.tour((x, 0.505, zm), [(0.99, 0.0), (0.0, 0.006)], VIN, 4, GLACE, base=rot_y(math.pi / 4))
    s.tour((x, 0.50, zm), [(0.80, 0.0), (0.82, 0.05), (0.78, 0.52), (0.72, 0.56), (0.0, 0.58)], MOUT, 22, UNI)        # le marc
    for q in range(4):
        s.tour((x, 0.58 + 0.13 * q, zm), [(0.80, 0.0), (0.835, 0.012), (0.80, 0.024)], 0xD8B868, 22, UNI)                # ses lits de paille
    for q in range(5):
        poutre((x - 0.56 + 0.28 * q, 1.105, zm), (0.25, 0.055, 1.35), 0x9A7048)
    h = yb(zm) - 0.31 - 1.13
    for q in range(3):
        poutre((x, 1.13 + h * (q + 0.5) / 3, zm + (0.16 if q % 2 else 0.0)), (0.95 if q % 2 else 0.34, h / 3 - 0.01, 0.34 if q % 2 else 1.0), (0x8A6242, 0xA87C48, 0x8A6242)[q])
    xg = x - 1.05
    s.extruder([(-0.09, 0.0), (0.09, 0.0), (0.09, 0.09), (0.06, 0.09), (0.06, 0.03), (-0.06, 0.03), (-0.06, 0.09), (-0.09, 0.09)], (xg + 0.06, 0.44, zm), (0, 0, 1), HAUT, 0.36, clair(coul, 0.1), BOIS, dos=True, carte=False)
    s.tube([(xg - 0.22, 0.47, zm), (xg - 0.27, 0.40, zm), (xg - 0.28, 0.22, zm)], [0.020, 0.016, 0.014], VIN, 7)
    s.tour((xg - 0.30, 0, zm), [(0.0, 0.0), (0.27, 0.0), (0.32, 0.30), (0.335, 0.31), (0.30, 0.31), (0.27, 0.20), (0.0, 0.20)], 0x8A6242, 16, BOIS)
    s.tour((xg - 0.30, 0.21, zm), [(0.285, 0.0), (0.0, 0.004)], VIN, 16, GLACE)
    s.colonne_solide(xg - 0.30, 0, zm, 0.34, 0.5)
    s.solide((x, 1.4, (z0 + zm + 1.2) / 2), (2.1, 2.8, zm + 1.2 - z0))
    s.solide((x, 1.4, (zm + 1.2 + z1) / 2), (1.3, 2.8, z1 - zm - 1.2))


def futaille(s, x, y, z, r=0.42, long=0.98, bois=0x8A5A34, mot=None, solide=True):
    """Une barrique couchée ; son fond regarde vers la porte (vers -x)."""
    b = rot((1, 0, 0), math.pi / 2)
    with s.ici((x, y, z), -math.pi / 2):
        o = (0, 0, -long / 2)
        s.tour(o, [(0.0, 0.03), (r * 0.76, 0.03), (r * 0.80, 0.0), (r * 0.94, long * 0.22), (r, long * 0.5), (r * 0.94, long * 0.78), (r * 0.80, long), (r * 0.76, long - 0.035), (0.0, long - 0.035)], bois, 18, BOIS, base=b)
        for u, k in ((0.10, 0.88), (0.27, 0.965), (0.73, 0.965), (0.90, 0.88)):
            s.tour((0, 0, -long / 2 + long * u), [(r * k, -0.022), (r * k + 0.010, -0.02), (r * k + 0.010, 0.02), (r * k, 0.022)], FER, 18, METAL, base=b)
        s.tour((0, -r * 0.52, long / 2 - 0.04), [(0.020, 0.0), (0.018, 0.10), (0.0, 0.10)], 0x9A7048, 8, BOIS, base=b)
        s.tube([(0, -r * 0.52 - 0.02, long / 2 + 0.04), (0, -r * 0.52 + 0.07, long / 2 + 0.04)], 0.012, 0x9A7048, 6, BOIS)
        if mot:
            s.ecriteau(mot, (0, 0.05, long / 2 - 0.022), 0.0, 13, 0xF0E2BC)
    if solide:
        s.solide((x, y, z), (long, 2 * r, 1.7 * r))


def rang_de_barriques(s):
    x, r = P - 0.62, 0.42
    for dx in (-0.30, 0.30):                                  # le chantier : deux longues poutres
        s.boite((x + dx, 0.09, 5.05), (0.16, 0.18, 4.9), 0x4A3424, style=BOIS)
    bas = ("CHANZÉ\n1453", "CHANZÉ 1454\n(la bonne)", "POUR LA\nPROVENCE", "POUR LA\nROUTE", "VINAIGRE\n(on a essayé)")
    haut = ("POUR LES\nINVITÉS", "POUR LES\nBEAUX-PÈRES", "NE PAS\nGOÛTER", "GOÛTÉ")
    for k, mot in enumerate(bas):
        futaille(s, x, 0.18 + r, 3.05 + 1.0 * k, r, 0.98, (0x8A5A34, 0x7E5230, 0x94623A)[k % 3], mot)
    for k, mot in enumerate(haut):
        futaille(s, x, 0.18 + r + 0.70, 3.55 + 1.0 * k, r, 0.98, (0x7E5230, 0x94623A, 0x8A5A34)[k % 3], mot)


# --- Le reste de la visite --------------------------------------------------------------------------------------------------------------------

def cuve_a_fouler(s, x, z, r=0.78):
    s.tour((x, 0, z), [(0.0, 0.05), (r * 0.94, 0.0), (r, 0.62), (r * 0.94, 0.62), (r * 0.90, 0.40), (0.0, 0.40)], 0x8A5A34, 22, BOIS)
    for y, k in ((0.12, 0.965), (0.46, 0.995)):
        s.tour((x, y, z), [(r * k, -0.028), (r * k + 0.012, -0.026), (r * k + 0.012, 0.026), (r * k, 0.028)], FER, 22, METAL)
    tirage = np.random.RandomState(11)
    for q in range(70):
        w, rr = q * 2.39996, r * 0.86 * math.sqrt((q + 0.5) / 70)
        s.boule((x + rr * math.cos(w), 0.44 + 0.035 * tirage.rand(), z + rr * math.sin(w)), 0.058 + 0.014 * tirage.rand(), (0x4E1E44, 0x6A2A56, 0x3E1A3E, 0x7E3A5E)[q % 4], 7, 5)
    s.colonne_solide(x, 0, z, r, 0.62)


def pas_de_vigneron(s, chemin, coul=MOUT):
    """Des pieds nus et mouillés sortis de la cuve : on les suit, ils pâlissent."""
    pts = [np.array(p, float) for p in chemin]
    total = sum(float(np.linalg.norm(b - a)) for a, b in zip(pts[:-1], pts[1:]))
    depuis = len(s.lots)
    d, k = 0.15, 0
    while d < total:
        reste = d
        for a, b in zip(pts[:-1], pts[1:]):
            l = float(np.linalg.norm(b - a))
            if reste <= l:
                break
            reste -= l
        t = (b - a) / l                                        # le sens de la marche
        n = np.array([-t[1], t[0]])
        c = 1 if k % 2 else -1
        o = a + t * reste + n * c * 0.11
        teinte = mele(coul, 0x8F8574, min(0.85, 0.15 + 0.75 * d / total))

        def pose(pts2, dz=0.0):
            q = [o + t * v + n * u for u, v in pts2]
            s.poly([(float(z), float(x)) for x, z in (q if _direct(q) else q[::-1])], (0, 0.007 + dz, 0), (0, 0, 1), (1, 0, 0), teinte, UNI, carte=False)
        pose([(0.045 * math.cos(w) * (1.0 + 0.25 * math.sin(w)), 0.115 * math.sin(w)) for w in np.linspace(0, math.tau, 13)[:-1]])
        for q in range(5):
            u, v, rr = c * (-0.045 + 0.022 * q), 0.150 - 0.006 * q * q * 0.6, 0.0155 - 0.0018 * q
            pose([(u + rr * math.cos(w), v + rr * math.sin(w)) for w in np.linspace(0, math.tau, 7)[:-1]], 0.0004)
        d += 0.40
        k += 1
    s.colle(depuis)


def _direct(q):
    """Vrai si ce contour (x, z) tourne de +x vers +z : il regarde alors vers le haut."""
    return sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(q, q[1:] + q[:1])) > 0


def rameaux(s, a, b, u0, u1, y0, y1, sauf=(), coul=0xB0402E):
    """Des rameaux rouges peints sur un enduit : des tiges qui montent en ondulant, leurs feuilles et leurs grappes."""
    with repere_mur(s, a, b):
        depuis = len(s.lots)
        libre = lambda u, y: u0 < u < u1 and not any(c[0] < u < c[1] and c[2] < y < c[3] for c in sauf)
        nb = max(1, int((u1 - u0) / 0.62))
        for q in range(nb):
            m = u0 + (u1 - u0) * (q + 0.5) / nb
            tige = lambda y, m=m, q=q: m + 0.10 * math.sin(2.6 * y + 1.7 * q)
            y = y0
            k = 0
            while y < y1 - 0.12:
                if libre(tige(y), y) and libre(tige(y + 0.12), y + 0.12):
                    s.poly([(tige(y) - 0.011, y), (tige(y) + 0.011, y), (tige(y + 0.12) + 0.011, y + 0.12), (tige(y + 0.12) - 0.011, y + 0.12)], (0, 0, 0.008), (1, 0, 0), HAUT, coul, UNI, carte=False)
                if k % 2 == 0:
                    c = 1 if (k // 2) % 2 else -1
                    p = np.array([tige(y) + c * 0.13, y + 0.10])
                    if libre(p[0] + c * 0.10, p[1] + 0.08) and libre(p[0], p[1] - 0.08):
                        if (k // 2 + q) % 4 == 3:            # une grappe
                            for i, j in ((-1, 0), (0, 0), (1, 0), (-0.5, -1), (0.5, -1), (0, -2)):
                                s.poly([(p[0] + 0.036 * i + 0.020 * math.cos(w), p[1] + 0.034 * j + 0.020 * math.sin(w)) for w in np.linspace(0, math.tau, 8)[:-1]], (0, 0, 0.009), (1, 0, 0), HAUT, fonce(coul, 0.25), UNI, carte=False)
                        else:                                  # une feuille de vigne, à cinq pointes
                            f = [(p[0] + (0.095 if i % 2 == 0 else 0.052) * math.cos(0.9 * c + math.tau * i / 10), p[1] + (0.095 if i % 2 == 0 else 0.052) * math.sin(0.9 * c + math.tau * i / 10)) for i in range(10)]
                            s.poly(f, (0, 0, 0.009), (1, 0, 0), HAUT, coul if q % 2 else clair(coul, 0.14), UNI, carte=False)
                y += 0.12
                k += 1
        s.colle(depuis)


def route_du_vin(s, m, y, l=2.9, h=1.75):
    """D'Angers à la Provence : la barrique part pleine. Dans le repère d'un mur."""
    s.boite((m, y, 0.012), (l + 0.16, h + 0.16, 0.03), 0x5A3826, style=BOIS)
    s.boite((m, y, 0.030), (l, h, 0.012), 0xE6D5AE, biseau=0.0)

    def peint(pts, coul, dz):
        s.poly([(m + a, y + b) for a, b in pts], (0, 0, 0.039 + dz), (1, 0, 0), HAUT, coul, UNI, carte=False)
    peint([(-l / 2, -h / 2), (-0.95, -h / 2), (-1.02, -0.20), (-1.20, 0.10), (-1.36, 0.22), (-l / 2, 0.24)], 0x9CBCC4, 0.0)
    peint([(0.35, -h / 2), (l / 2, -h / 2), (l / 2, -0.58), (1.15, -0.62), (0.80, -0.70), (0.52, -0.62)], 0x9CBCC4, 0.0)
    trajet = [(-0.98, 0.50), (-0.55, 0.36), (-0.12, 0.42), (0.30, 0.20), (0.52, -0.12), (0.70, -0.40), (1.02, -0.48)]
    for (a0, b0), (a1, b1) in zip(trajet[:-1], trajet[1:]):
        nb = 5
        for q in range(nb):
            t0, t1 = (q + 0.1) / nb, (q + 0.65) / nb
            p, r = np.array([a0 + (a1 - a0) * t0, b0 + (b1 - b0) * t0]), np.array([a0 + (a1 - a0) * t1, b0 + (b1 - b0) * t1])
            n = _unit(np.array([-(r - p)[1], (r - p)[0]])) * 0.011
            peint([tuple(p - n), tuple(r - n), tuple(r + n), tuple(p + n)], 0xA8402E, 0.001)
    for (a, b), plein_, k in (((-0.98, 0.50), 1.0, 1.25), ((-0.12, 0.42), 0.72, 1.0), ((0.52, -0.12), 0.45, 1.0), ((1.02, -0.48), 0.12, 1.0)):
        w, t = 0.11 * k, 0.145 * k
        b += 0.20 * k
        tonne = [(-w * 0.8, -t), (w * 0.8, -t), (w, 0), (w * 0.8, t), (-w * 0.8, t), (-w, 0)]
        peint([(a + p, b + q) for p, q in tonne], 0x8A5A34, 0.0015)
        peint([(a - w * 0.72, b - t * 0.86), (a + w * 0.72, b - t * 0.86), (a + w * 0.80, b - t * 0.86 + 1.72 * t * plein_), (a - w * 0.80, b - t * 0.86 + 1.72 * t * plein_)], 0x7A1F34, 0.0025)
    for mot, a, b, taille in (("ANGERS", -0.95, 0.38, 19), ("PROVENCE", 0.98, -0.74, 19), ("pleine", -0.62, 0.72, 15), ("un arrêt", -0.15, 0.26, 15), ("deux arrêts", 0.94, 0.08, 15), ("« elle fuyait »", 0.40, -0.60, 15), ("LA ROUTE DU VIN", 0.72, 0.66, 23)):
        s.ecriteau(mot, (m + a, y + b, 0.048), 0.0, taille, 0x4A2A22)


def inventaire(s, x, z, angle):
    """L'inventaire : un pupitre, et un parchemin qui n'en finit pas."""
    with s.ici((x, 0, z), angle):
        s.tour((0, 0, 0), [(0.0, 0.0), (0.26, 0.0), (0.24, 0.05), (0.06, 0.10), (0.05, 0.95), (0.0, 0.97)], 0x5A3826, 12, BOIS)
        s.boite((0, 1.06, 0), (0.62, 0.04, 0.50), 0x6A4630, style=BOIS, base=rot((1, 0, 0), 0.65))
        chemin = [(-0.24, 1.275), (0.0, 1.10), (0.205, 0.945), (0.245, 0.86), (0.25, 0.45), (0.27, 0.06), (0.36, 0.014), (0.80, 0.012), (1.30, 0.012)]
        longs = [0.0]
        for (a, b), (c, d) in zip(chemin[:-1], chemin[1:]):
            longs.append(longs[-1] + math.hypot(c - a, d - b))

        def bande(u, v):
            q = v * longs[-1]
            for i in range(1, len(longs)):
                if q <= longs[i] + 1e-6:
                    t = (q - longs[i - 1]) / (longs[i] - longs[i - 1])
                    return (-0.22 + 0.44 * u, chemin[i - 1][1] + (chemin[i][1] - chemin[i - 1][1]) * t + 0.004, chemin[i - 1][0] + (chemin[i][0] - chemin[i - 1][0]) * t)
        s.nappe(bande, 2, 26, 0xEBDDB8, UNI, carte=False, envers=True)
        s.tour((-0.22, 0.045, 1.32), [(0.0, 0.0), (0.045, 0.0), (0.045, 0.44), (0.0, 0.44)], 0xE2D2A8, 10, UNI, base=rot((0, 0, 1), -math.pi / 2))
        for k, mot in enumerate(("1 chambre du roi", "1 petit retrait", "2 études", "1 pressoir")):
            s.ecriteau(mot, (0, 0.80 - 0.105 * k, 0.262), 0.0, 8, 0x4A2A22)
        s.ecriteau("barriques :\nbeaucoup", (0, 0.33, 0.272), 0.0, 9, 0x8C2B30)
        s.colonne_solide(0, 0, 0, 0.30, 1.2)


def degustation(s, x, z):
    """Cinq cuvées, cinq regrets."""
    table_bois(s, (x, 0, z), (0.82, 0.78, 2.5), 0x7A5236, pieds="droits")
    s.solide((x, 0.39, z), (0.82, 0.78, 2.5))
    nappe_table(s, x, 0.786, z, 0.82, 2.5, 0.16, 0xF2ECDE)
    for k, (mot, verre) in enumerate((("CHÂTEAU-\nMIGRAINE", 0x2E3E30), ("LE ROUGE\nQUI TACHE", 0x3A2A2E), ("LE BLANC\nQUI COLLE", 0x9AA86A), ("RÉSERVE DU\nBEAU-PÈRE", 0x3C5A40), ("ROSÉ DE\nLA HONTE", 0xE09AA0))):
        zz = z - 0.98 + 0.49 * k
        bouteille(s, x + 0.12, 0.790, zz, verre, 1.25)
        with s.ici((x - 0.27, 0.79, zz), -math.pi / 2):
            s.extruder([(-0.17, 0.0), (0.17, 0.0), (0.17, 0.14), (-0.17, 0.14)], (0, 0, 0.0), (1, 0, 0), _unit(np.array([0, 0.13, -0.05])), 0.006, 0xF4ECD8, dos=True, carte=False)
            s.ecriteau(mot, (0, 0.074, 0.006), 0.0, 7, 0x7E2B33)
        coupe(s, x - 0.02, 0.790, zz + 0.20, OR_ANCIEN if k % 2 else 0xC9CDD2, 0.95, vin=(0x5E1224, 0x7A1F34, 0xD8C87A, 0x4E0E1E, 0xE09AA0)[k], pierres=False)
    for q, (dx, dz, r) in enumerate(((-0.30, -0.70, 0.05), (-0.10, -0.32, 0.075), (0.05, 0.42, 0.045), (-0.22, 0.66, 0.035))):       # le rouge tache
        s.poly([(r * (1 + 0.2 * math.sin(3 * t + q)) * math.cos(t), r * (1 + 0.2 * math.sin(3 * t + q)) * math.sin(t)) for t in np.linspace(0, math.tau, 13)[:-1]], (x + dx, 0.794, z + dz), (0, 0, 1), (1, 0, 0), 0x9A3A50, UNI, carte=False)


def cuvee_du_lendemain(s, x, z, angle):
    """La pièce maîtresse : la bouteille, le grand verre d'eau, les lunettes noires."""
    y = cage_de_verre(s, x, z, 0.92, 0.62, 0.92, 0.72, angle, feutre=0x35456E)
    with s.ici((x, y, z), angle):
        bouteille(s, -0.24, 0, -0.02, 0x2A2E3E, 1.55, etiquette=0xF4ECD8)
        s.ecriteau("LENDEMAIN", (-0.24, 0.16, 0.066), 0.0, 5, 0x35456E)
        s.tour((0.06, 0, -0.03), [(0.0, 0.0), (0.060, 0.0), (0.070, 0.30), (0.064, 0.30), (0.056, 0.02), (0.0, 0.02)], 0xDCEAF0, 16, FAIENCE)
        s.tour((0.06, 0.24, -0.03), [(0.066, 0.0), (0.0, 0.002)], 0x9CC8DC, 16, GLACE)
        for q in range(9):                                       # il pétille
            s.boule((0.06 + 0.035 * math.cos(q * 2.4), 0.255 + 0.024 * q, -0.03 + 0.035 * math.sin(q * 2.4)), 0.007 + 0.002 * (q % 3), 0xF4FAFC, 6, 4)
        for c in (-1, 1):                                        # les lunettes
            s.tour((0.28 + c * 0.052, 0.036, 0.10), [(0.0, -0.004), (0.043, -0.004), (0.043, 0.004), (0.0, 0.004)], 0x16141A, 14, METAL, base=rot((1, 0, 0), math.pi / 2 - 0.25))
            s.tube([(0.28 + c * 0.095, 0.045, 0.10), (0.28 + c * 0.10, 0.03, -0.03)], 0.005, 0x16141A, 5)
        s.tube([(0.268, 0.044, 0.10), (0.292, 0.044, 0.10)], 0.006, 0x16141A, 5)


CARTELS_CHANZE = [
    (0.55, 1.85, math.pi / 2, "Closerie de Chanzé", "Au duc depuis 1451. Il y fait bâtir un\nlogis, une chapelle, une cuisine,\ndes jardins. Et garde l'essentiel."),
    (2.45, -2.55, -math.pi / 2, "Le pressoir de la reine", "Isabelle, la reine, l'avait commandé.\nCelui-ci est refait. Il presse encore,\nsurtout les visiteurs, vers la sortie."),
    (0.90, -4.60, 0.0, "Le foulage", "On écrasait le raisin pieds nus.\nSuivez les traces : quelqu'un\nest parti sans s'essuyer."),
    (0.75, -1.95, math.pi / 2, "L'inventaire de 1471", "Une chambre pour le roi, un petit\nretrait, deux études, des barriques.\nOn n'a pas compté les verres."),
    (4.05, 2.15, math.pi, "Les barriques", "René aimait beaucoup ce vin.\nIl s'en faisait envoyer jusqu'en\nProvence. Il en arrivait un peu."),
    (0.72, 5.25, math.pi - 0.25, "La Cuvée du Lendemain", "Servir avec un grand verre d'eau,\ndes lunettes noires et du silence.\nSurtout du silence."),
    (0.50, 4.10, math.pi / 2, "Le crachoir", "Pour goûter sans avaler.\nN'a jamais servi.\nIl est comme neuf."),
    (1.98, -4.60, 0.0, "Les rameaux rouges", "Au manoir, des rameaux rouges peints\ncouvraient les murs ; il en reste des\ntraces. Ceux-ci sont imaginés."),
]


def chanze(s):
    cellier(s)
    with s.ici((0, 0, OZ_C)):
        porte_chateau(s, 0.0, 2.6, 1.8)
        pressoir(s, P - 1.35)
        rang_de_barriques(s)
        cuve_a_fouler(s, 1.15, -5.85)
        pas_de_vigneron(s, [(1.45, -4.85), (1.45, -3.6), (1.75, -1.6), (1.70, 0.2), (1.30, 2.2), (1.25, 3.6), (1.45, 4.6)])
        degustation(s, 2.20, 3.85)
        cuvee_du_lendemain(s, 1.25, 6.75, math.pi)
        inventaire(s, 0.55, -2.95, math.pi / 2)
        with repere_mur(s, (P, DEMI_C), (0, DEMI_C)):
            route_du_vin(s, 2.05, 2.02)
        rameaux(s, (0, -DEMI_C), (P, -DEMI_C), 0.10, P - 0.10, 0.20, 3.0)
        # Le crachoir, sous sa cloche de poussière.
        s.tour((0.45, 0, 3.15), [(0.0, 0.0), (0.20, 0.0), (0.18, 0.04), (0.07, 0.12), (0.06, 0.42), (0.17, 0.54), (0.22, 0.66), (0.25, 0.68), (0.20, 0.66), (0.0, 0.52)], LAITON, 16, OR)
        s.colonne_solide(0.45, 0, 3.15, 0.24, 0.8)
        # La reine surveille.
        socle(s, 4.55, 0.55, 0.8, 0.55, 0.8, 0xC9BDA6)
        statue(s, 4.55, 0.55, -math.pi / 2, 1.0, 0.55, 0xE6DCCB, "bras_croises", None, "couronne")
        lanterne_pendue(s, 2.3, 2.45, -3.9, 4.6)
        lanterne_pendue(s, 2.3, 2.45, 3.9, 4.6)
        lanterne_pendue(s, 2.7, 2.55, 0.0, 4.6)
        s.lampe((2.4, 2.9, -5.4), 7.0, 0xFFC98A, 0.12, perso=0.35)
        s.lampe((2.4, 2.9, 5.6), 7.0, 0xFFC98A, 0.12, perso=0.35)
        for x, z, a, titre, texte in CARTELS_CHANZE:
            cartel(s, x, z, a, titre, texte)
