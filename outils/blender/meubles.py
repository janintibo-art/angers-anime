"""Les meubles et les objets des salles, posés dans un Atelier (atelier.py). Repère du jeu, en mètres."""
import math

import numpy as np

from atelier import *  # noqa: F401,F403
from atelier import _unit

CHENE, NOYER, EBENE, PIN = 0x9A6A3E, 0x6E452C, 0x3E2A22, 0xC79A62
LAITON, FER, ACIER = 0xE0B455, 0x3A3C46, 0xB4BAC2
CREME, IVOIRE = 0xF4EAD2, 0xFBF4E4


# --- La pièce elle-même --------------------------------------------------------------------------------------------

def coque(s, contour, h, mur, sol, plafond, style_mur=UNI, style_sol=PARQUET, style_plafond=UNI, baies=(), sol_uv=(0.0, 0.0), tourne=False, murs_a_part=()):
    """Sol, plafond et murs, tournés vers le dedans. `contour` : [(x, z), …] en tournant de +x vers +z.
    `baies` : (mur, milieu en mètres depuis son début, bas, haut, largeur, cintre) ; cintre 0 : droite, 1 : ogive, 2 : plein cintre, 3 : hublot."""
    c = np.asarray(contour, float)
    s.fiche["contour"] = [[round(float(a), 3), round(float(b), 3)] for a, b in contour]
    s.fiche["hauteur"] = h
    zx = c[:, ::-1]
    if tourne:          # les lames du parquet courent le long de x
        s.poly(c * [1, -1], (0, 0, 0), (1, 0, 0), (0, 0, -1), sol, style_sol, uv0=sol_uv)
    else:
        s.poly(zx, (0, 0, 0), (0, 0, 1), (1, 0, 0), sol, style_sol, uv0=sol_uv)
    s.lots[-1]["est_sol"] = True
    s.lots[-1]["tourne"] = tourne
    if plafond is not None:
        s.poly(c, (0, h, 0), (1, 0, 0), (0, 0, 1), plafond, style_plafond)
    for i in range(len(c)):
        if i in murs_a_part:
            continue
        a, b = c[i], c[(i + 1) % len(c)]
        d = _unit(np.array([b[0] - a[0], 0, b[1] - a[1]]))
        long = float(np.hypot(*(b - a)))
        trous = [baie_contour(m, bas, ht, l, cintre) for (mm, m, bas, ht, l, cintre) in baies if mm == i]
        s.poly([(0, 0), (long, 0), (long, h), (0, h)], (a[0], 0, a[1]), d, (0, 1, 0), mur[i] if isinstance(mur, (list, tuple)) else mur,
               style_mur[i] if isinstance(style_mur, (list, tuple)) else style_mur, trous)


def baie_contour(milieu, bas, haut, large, cintre=0, pas=6):
    r = large / 2
    if cintre == 0:
        return [(milieu - r, bas), (milieu + r, bas), (milieu + r, haut), (milieu - r, haut)]
    if cintre == 3:         # un hublot : tout rond
        return [(milieu + r * math.cos(a), bas + r + r * math.sin(a)) for a in np.linspace(0, math.tau, pas * 3 + 1)[:-1]]
    pts = [(milieu - r, bas), (milieu + r, bas)]
    if cintre == 2:
        for k in range(pas * 2 + 1):
            a = math.pi * k / (pas * 2)
            pts.append((milieu + r * math.cos(a), haut - r + r * math.sin(a)))
    else:               # ogive : deux arcs de rayon « large »
        base = haut - 0.866 * large
        for k in range(pas + 1):
            a = math.radians(60) * k / pas
            pts.append((milieu - r + large * math.cos(a), base + large * math.sin(a)))
        for k in range(pas - 1, -1, -1):
            a = math.radians(60) * k / pas
            pts.append((milieu + r - large * math.cos(a), base + large * math.sin(a)))
    return pts


def sur_mur(s, contour, i):
    """Le repère d'un mur : origine au pied de son début, x le long, y en haut, z vers le dehors… de la salle : -z est dehors."""
    a, b = np.asarray(contour[i], float), np.asarray(contour[(i + 1) % len(contour)], float)
    d = _unit(np.array([b[0] - a[0], 0, b[1] - a[1]]))
    dedans = np.cross(d, [0, 1, 0])
    return s.ici((a[0], 0, a[1]), base=np.stack([d, [0, 1, 0], dedans], 1))


def fenetre(s, milieu, bas, haut, large, cintre=0, creux=0.28, bois=CREME, pierre=0xE4DAC4, petits=(2, 3), appui=True, ciel=0.0, coul_ciel=0xCFE0FF, vitre_style=VITRE, vitre_coul=0xFFFFFF, decale=0.0, plomb=False):
    """À poser dans le repère d'un mur (sur_mur) : l'embrasure, la menuiserie, la vitre, l'appui, et le jour qui entre."""
    c = np.array(baie_contour(milieu, bas, haut, large, cintre))
    nb = len(c)
    # L'embrasure.
    for k in range(nb):
        a, b = c[k], c[(k + 1) % nb]
        s.rect((a[0], a[1], 0), (b[0] - a[0], b[1] - a[1], 0), (0, 0, -creux), pierre, UNI)
    # La vitre.
    haut_v = haut - bas
    s.poly(c, (0, 0, -creux + 0.02), (1, 0, 0), (0, 1, 0), vitre_coul, vitre_style, carte=False, uv0=(decale, 0.0), ombre=False)
    if vitre_style == VITRE:
        s.lots[-1]["uv"] = np.stack([(c[:, 0] - milieu) / 2.2 + decale, (c[:, 1] - bas) / max(haut_v, 0.1)], 1)
    elif vitre_style == VITRAIL:
        s.lots[-1]["uv"] = np.stack([c[:, 0] - milieu, c[:, 1] - bas], 1)
    # La menuiserie, ou les meneaux de pierre.
    e = 0.05 if not plomb else 0.09
    z = -creux + 0.05
    if cintre == 0:
        for x in (milieu - large / 2 + e / 2, milieu + large / 2 - e / 2):
            s.boite((x, (bas + haut) / 2, z), (e, haut_v, 0.07), bois)
        for y in (bas + e / 2, haut - e / 2):
            s.boite((milieu, y, z), (large - 2 * e, e, 0.07), bois)
    nx, ny = petits
    for k in range(1, nx):
        x = milieu - large / 2 + large * k / nx
        top = haut if cintre == 0 else haut - (0.866 * large if cintre == 1 else large / 2) + (0.80 * large if nx % 2 == 0 and k == nx // 2 else 0.30 * large)
        s.boite((x, (bas + top) / 2, z), (e * 0.8, top - bas, 0.06), bois if not plomb else pierre)
    base = haut if cintre == 0 else haut - (0.866 * large if cintre == 1 else large / 2)
    for k in range(1, ny):
        y = bas + (base - bas) * k / ny
        s.boite((milieu, y, z + 0.005), (large, e * 0.7, 0.05), bois if not plomb else pierre)
    if appui:
        s.boite((milieu, bas - 0.03, 0.05), (large + 0.24, 0.06, 0.20), clair(pierre, 0.15) if plomb or cintre else bois)
    if ciel > 0:
        s.ciel((milieu, (bas + haut) / 2, -creux + 0.10), (0, -0.12, 1), large * 0.96, haut_v * 0.96, ciel, coul_ciel)


def porte_boutique(s, milieu, h=2.75, large=1.9, bois=0x5E3B2A, ciel=0.0, decale=0.4):
    """La porte de sortie d'une boutique : deux vantaux vitrés, une imposte."""
    with s.ici((0, 0, milieu), math.pi / 2):        # x le long du mur, z vers la salle
        s.moulure([(-large / 2, 0, 0.002), (-large / 2, h, 0.002), (large / 2, h, 0.002), (large / 2, 0, 0.002)],
                  [(0.0, 0.05), (0.0, 0.09), (-0.05, 0.12), (-0.11, 0.09), (-0.13, 0.0)], CREME, UNI, -1.0, (0, 0, 1), carte=False)
        for c in (-1, 1):
            x = c * large / 4
            l = large / 2 - 0.02
            s.boite((x, 0.36, 0.02), (l, 0.72, 0.07), bois, style=BOIS)
            s.cadre((x - l / 2 + 0.10, 0.12, 0.055), (l - 0.20, 0, 0), (0, 0.48, 0), 0.045, clair(bois, 0.08), 0.02, BOIS)
            for xx in (x - l / 2 + 0.05, x + l / 2 - 0.05):
                s.boite((xx, 1.42, 0.02), (0.10, 1.40, 0.07), bois, style=BOIS)
            s.boite((x, 2.10, 0.02), (l, 0.10, 0.07), bois, style=BOIS)
            s.rect((x - l / 2, 0.72, 0.01), (l, 0, 0), (0, 1.36, 0), 0xFFFFFF, VITRE, carte=False, ombre=False)
            s.lots[-1]["uv"] = np.array([[0, 0.05], [l / 2.2, 0.05], [0, 0.62], [l / 2.2, 0.62]]) + [decale + 0.45 * c, 0] if len(s.lots[-1]["p"]) == 4 else s.lots[-1]["uv"] / [2.2, 2.2] + [decale + 0.45 * c, 0.05]
            s.tube([(x - c * (l / 2 - 0.07), 0.95, 0.10), (x - c * (l / 2 - 0.07), 1.25, 0.10)], 0.014, LAITON, 6, OR)
        s.boite((0, 2.45, 0.02), (large, 0.60, 0.06), bois, style=BOIS)
        s.rect((-large / 2 + 0.10, 2.22, 0.052), (large - 0.20, 0, 0), (0, 0.44, 0), 0xFFFFFF, VITRE, carte=False, ombre=False)
        s.lots[-1]["uv"] = s.lots[-1]["uv"] / [2.2, 2.75] + [decale, 0.70]
        if ciel > 0:
            s.ciel((0, 1.45, 0.12), (0, -0.1, 1), large * 0.8, 1.3, ciel)


def porte_chateau(s, milieu, h=2.9, large=1.9, pierre=0xE6DCC6, bois=0x5A3826):
    """Porte de chêne cloutée, dans un encadrement de pierre en arc surbaissé."""
    with s.ici((0, 0, milieu), math.pi / 2):
        r = large / 2
        arc = [(-r - 0.28, 0), (-r, 0)] + [(r * math.cos(a), h - 0.35 + 0.35 * math.sin(a)) for a in np.linspace(math.pi, 0, 9)] + [(r, 0), (r + 0.28, 0)] + \
              [((r + 0.28) * math.cos(a), h - 0.30 + 0.62 * math.sin(a)) for a in np.linspace(0, math.pi, 9)]
        s.extruder(arc, (0, 0, 0), (1, 0, 0), (0, 1, 0), 0.16, pierre, UNI, carte=False)
        for c in (-1, 1):
            for k in range(4):
                x = c * (0.13 + 0.235 * k)
                y1 = h - 0.35 + 0.35 * math.sqrt(max(0.0, 1.0 - (x / r) ** 2))
                s.boite((x, y1 / 2, 0.035), (0.222, y1, 0.07), fonce(bois, 0.10 * alea(k + c * 3 + 9)), style=BOIS)
            for y in (0.45, 1.35, 2.15):
                s.boite((c * 0.48, y, 0.078), (0.84, 0.075, 0.02), FER, style=METAL)
                for k in range(4):
                    s.boule((c * (0.16 + 0.22 * k), y, 0.092), (0.018, 0.018, 0.014), FER, 6, 3, METAL)
        s.tube([(0.16 + 0.07 * math.cos(a), 1.12 + 0.07 * math.sin(a), 0.10) for a in np.linspace(0, math.tau, 13)[:-1]], 0.011, FER, 5, METAL, True)


def plinthe(s, contour, h=0.16, coul=CREME, ouverture=None, epais=0.03, style=UNI):
    """La plinthe tout autour (contour tourné comme dans coque) ; `ouverture` : (mur, de, à) laissé libre pour la porte."""
    prof = [(epais, 0.0), (epais, h * 0.72), (epais * 0.5, h * 0.86), (epais * 0.35, h), (0.0, h)]
    _tour_de_salle(s, contour, prof, coul, 0.0, ouverture, style)


def corniche(s, contour, h, haut=0.18, coul=CREME, style=UNI, large=None):
    """La corniche sous le plafond."""
    l = large or haut * 0.8
    prof = [(0.0, -haut), (l * 0.18, -haut), (l * 0.25, -haut * 0.78), (l * 0.55, -haut * 0.55), (l * 0.75, -haut * 0.22), (l, -haut * 0.16), (l, 0.0)]
    _tour_de_salle(s, contour, prof, coul, h, None, style)


def _tour_de_salle(s, contour, prof, coul, y, ouverture, style):
    pts = [(a, y, b) for a, b in contour]
    if ouverture is None:
        s.moulure(pts, prof, coul, style, -1.0, ferme=True)
        return
    mur, de, a = ouverture
    n = len(pts)
    p, q = np.array(pts[mur]), np.array(pts[(mur + 1) % n])
    d = _unit(q - p)
    chemin = [p + d * a] + [np.array(pts[(mur + 1 + k) % n]) for k in range(n)] + [p + d * de]
    s.moulure(chemin, prof, coul, style, -1.0)


def lambris(s, x0, x1, h, coul, pas=0.75, bas=0.16):
    """Un soubassement de panneaux, dans le repère d'un mur."""
    s.rect((x0, 0, 0.012), (x1 - x0, 0, 0), (0, h, 0), coul, BOIS if rvb(coul).max() < 0.75 else UNI)
    nb = max(1, int(round((x1 - x0) / pas)))
    l = (x1 - x0) / nb
    for k in range(nb):
        s.cadre((x0 + k * l + 0.07, bas + 0.07, 0.012), (l - 0.14, 0, 0), (0, h - bas - 0.15, 0), 0.035, clair(coul, 0.06), 0.022, UNI)
    s.moulure([(x0, h, 0.0), (x1, h, 0.0)], [(0.012, -0.03), (0.035, -0.02), (0.045, 0.02), (0.0, 0.035)], clair(coul, 0.10), UNI, -1.0)


# --- Luminaires ----------------------------------------------------------------------------------------------------

def suspension(s, x, y, z, plafond, coul=0x3E6B63, rayon=0.24, force=26.0, genre="email", perso=0.5):
    """Une lampe pendue au plafond : le fil, l'abat-jour, l'ampoule."""
    s.tour((x, plafond - 0.035, z), [(0.0, 0.0), (0.05, 0.0), (0.05, 0.03), (0.0, 0.035)], LAITON, 8, OR)
    s.tube([(x, plafond - 0.03, z), (x, y + 0.16, z)], 0.007, 0x26262C, 4)
    if genre == "email":
        s.tour((x, y, z), [(rayon, 0.0), (rayon * 0.92, 0.05), (rayon * 0.55, 0.12), (rayon * 0.22, 0.17), (0.03, 0.22), (0.0, 0.22)], coul, 16, UNI)
        s.tour((x, y + 0.004, z), [(0.03, 0.17), (rayon * 0.52, 0.11), (rayon * 0.90, 0.04), (rayon * 0.98, 0.0)], IVOIRE, 16, LUMIERE, vitre=True)
        s.boule((x, y + 0.045, z), (0.045, 0.055, 0.045), 0xFFF3CF, 8, 6, LUMIERE)
        s.lots[-1]["vitre"] = True
    else:
        s.boule((x, y + 0.03, z), (rayon, rayon * (0.95 if genre == "globe" else 0.8), rayon), 0xFFEFC8, 14, 9, LUMIERE)
        s.lots[-1]["vitre"] = True
        s.tour((x, y + rayon * 0.86, z), [(rayon * 0.36, 0.0), (rayon * 0.30, 0.05), (0.02, 0.09), (0.0, 0.09)], LAITON, 10, OR)
    s.lampe((x, y - 0.02, z), force, 0xFFD9A0, 0.10, perso=perso)


def bougie(s, x, y, z, h=0.16, r=0.018, force=2.6, lumiere=True, perso=0.0):
    s.tour((x, y, z), [(r, 0.0), (r * 0.98, h * 0.93), (r * 0.72, h), (0.0, h * 0.985)], 0xF7EBCB, 8, UNI)
    s.tube([(x, y + h * 0.98, z), (x + 0.002, y + h + 0.014, z)], 0.0022, 0x2A2220, 3, bouts=False)
    s.flamme((x, y + h + 0.012, z), 0.055)
    if lumiere:
        s.lampe((x, y + h + 0.05, z), force, 0xFFB45E, 0.05, perso=perso)


def bougeoir(s, x, y, z, haut=0.10, h=0.18, force=2.6, coul=LAITON, perso=0.0):
    s.tour((x, y, z), [(0.062, 0.0), (0.066, 0.008), (0.050, 0.018), (0.018, 0.026), (0.012, haut * 0.5), (0.020, haut * 0.62), (0.011, haut * 0.74), (0.024, haut * 0.94), (0.026, haut), (0.0, haut)], coul, 12, OR)
    bougie(s, x, y + haut, z, h, force=force, perso=perso)


def lustre_couronne(s, x, y, z, plafond, rayon=0.62, nb=8, force=3.0, coul=FER, style=METAL, perso=0.0):
    """Une couronne de fer et ses chandelles, pendue à trois chaînes."""
    s.tube([(x + rayon * math.cos(a), y, z + rayon * math.sin(a)) for a in np.linspace(0, math.tau, 25)[:-1]], 0.020, coul, 5, style, True)
    s.tube([(x + rayon * math.cos(a), y - 0.07, z + rayon * math.sin(a)) for a in np.linspace(0, math.tau, 25)[:-1]], 0.012, coul, 4, style, True)
    for k in range(3):
        a = math.tau * k / 3
        s.tube([(x + rayon * math.cos(a), y, z + rayon * math.sin(a)), (x, y + 0.62, z)], 0.007, coul, 4, style)
    s.tube([(x, y + 0.60, z), (x, plafond, z)], 0.010, coul, 4, style)
    s.boule((x, y + 0.62, z), 0.035, coul, 8, 5, style)
    for k in range(nb):
        a = math.tau * k / nb + 0.2
        px, pz = x + rayon * math.cos(a), z + rayon * math.sin(a)
        s.tour((px, y + 0.015, pz), [(0.010, 0.0), (0.045, 0.018), (0.048, 0.026), (0.0, 0.026)], coul, 8, style)
        bougie(s, px, y + 0.04, pz, 0.13, 0.014, force, lumiere=False)
    s.lampe((x, y + 0.24, z), force * nb, 0xFFB968, 0.35, perso=perso)


# --- Tables et sièges ------------------------------------------------------------------------------------------------

def pied_tourne(s, x, y, z, h, r=0.035, coul=NOYER, style=BOIS):
    s.tour((x, y, z), [(r * 0.8, 0.0), (r * 1.15, h * 0.05), (r * 0.7, h * 0.10), (r * 0.95, h * 0.30), (r * 1.25, h * 0.46), (r * 0.65, h * 0.58), (r * 0.9, h * 0.66), (r * 1.1, h * 0.72), (r * 1.1, h)], coul, 8, style)


def table_bois(s, centre, taille, coul=NOYER, pieds="tournes", traverse=True, epais=0.05):
    x, y, z = centre
    l, h, p = taille
    s.boite((x, y + h - epais / 2, z), (l, epais, p), coul, style=BOIS)
    s.boite((x, y + h - epais - 0.05, z), (l - 0.14, 0.09, p - 0.12), fonce(coul, 0.12), style=BOIS)
    for a in (-1, 1):
        for b in (-1, 1):
            px, pz = x + a * (l / 2 - 0.10), z + b * (p / 2 - 0.09)
            if pieds == "tournes":
                pied_tourne(s, px, y, pz, h - epais, 0.045, fonce(coul, 0.08))
            else:
                s.boite((px, y + (h - epais) / 2, pz), (0.07, h - epais, 0.07), fonce(coul, 0.08), style=BOIS)
    if traverse:
        for b in (-1, 1):
            s.boite((x, y + 0.13, z + b * (p / 2 - 0.09)), (l - 0.2, 0.05, 0.045), fonce(coul, 0.12), style=BOIS)


def nappe_table(s, x, y, z, l, p, tombe, coul, style=TISSU, plis=0.012):
    """Une nappe sur une table rectangulaire (l le long de x, p le long de z), qui retombe de `tombe`."""
    def rang(d):
        n = max(3, int(round(d / 0.16)))
        return [-d / 2 - 0.035, -d / 2 - 0.018, -d / 2 - 0.004] + list(np.linspace(-d / 2 + 0.02, d / 2 - 0.02, n)) + [d / 2 + 0.004, d / 2 + 0.018, d / 2 + 0.035]
    xs, zs = rang(l), rang(p)
    chute = lambda i, n: {0: 1.0, 1: 0.12, 2: 0.0}.get(min(i, n - 1 - i), 0.0)

    def f(a, b):
        i, j = int(round(a * (len(xs) - 1))), int(round(b * (len(zs) - 1)))
        c = max(chute(i, len(xs)), chute(j, len(zs)))
        o = plis * math.sin(3.1 * i + 2.3 * j) if c > 0.5 else 0.0
        return np.array([x + xs[i] * (1.0 + o), y - tombe * c, z + zs[j] * (1.0 + o)])
    s.nappe(f, len(xs) - 1, len(zs) - 1, coul, style, carte=True, taille=(l + 2 * tombe, p + 2 * tombe), envers=True, uv=lambda a, b: (np.interp(a, np.linspace(0, 1, len(xs)), xs), np.interp(b, np.linspace(0, 1, len(zs)), zs)))


def chaise_bistrot(s, x, z, angle=0.0, coul=0x5A3A28, assise=0xC9A468):
    """Chaise de café en bois courbé ; elle regarde vers -x quand angle = 0 (le dossier est en +x)."""
    with s.ici((x, 0, z), angle):
        s.tour((0, 0.435, 0), [(0.0, 0.0), (0.195, 0.0), (0.205, 0.015), (0.195, 0.032), (0.0, 0.036)], assise, 14, TISSU)
        s.tube([(0.20 * math.cos(a), 0.445, 0.20 * math.sin(a)) for a in np.linspace(0, math.tau, 17)[:-1]], 0.017, coul, 5, BOIS, True)
        for a, b in ((-0.13, -0.13), (-0.13, 0.13), (0.14, -0.13), (0.14, 0.13)):
            s.tube([(a, 0.44, b), (a * 1.25, 0.22, b * 1.2), (a * 1.45, 0.0, b * 1.35)], [0.015, 0.014, 0.012], coul, 5, BOIS)
        s.tube([(0.115 * math.cos(a) * 1.35, 0.17, 0.115 * math.sin(a) * 1.35) for a in np.linspace(0, math.tau, 13)[:-1]], 0.008, coul, 4, BOIS, True)
        for r, haut in ((0.155, 0.92), (0.085, 0.80)):
            arc = [(0.16 + 0.05 * (y - 0.45), y, c * r) for c, y in ((-1, 0.45), (-1, haut - 0.18))]
            arc += [(0.16 + 0.05 * (haut - 0.45), haut - 0.18 + 0.16 * math.sin(a), -r * math.cos(a)) for a in np.linspace(0.3, math.pi - 0.3, 6)]
            arc += [(0.16 + 0.05 * (y - 0.45), y, r) for y in (haut - 0.18, 0.45)]
            s.tube(arc, 0.013, coul, 5, BOIS)
    s.solide((x, 0.46, z), (0.42, 0.92, 0.42), angle)


def gueridon(s, x, z, r=0.42, h=0.74, dessus=0xEDE8E2, pied=0x24262C, style=MARBRE):
    s.tour((x, h - 0.03, z), [(0.0, 0.0), (r - 0.015, 0.0), (r, 0.008), (r, 0.024), (r - 0.012, 0.03), (0.0, 0.03)], dessus, 20, style, carte=False)
    s.tube([(x + (r + 0.002) * math.cos(a), h - 0.016, z + (r + 0.002) * math.sin(a)) for a in np.linspace(0, math.tau, 21)[:-1]], 0.009, LAITON, 4, OR, True)
    s.tour((x, 0.0, z), [(0.030, 0.10), (0.022, 0.18), (0.030, 0.30), (0.018, 0.42), (0.020, h - 0.09), (0.09, h - 0.03)], pied, 8, METAL)
    for k in range(3):
        a = math.tau * k / 3 + 0.4
        c, si = math.cos(a), math.sin(a)
        s.tube([(x, 0.14, z), (x + 0.12 * c, 0.12, z + 0.12 * si), (x + 0.24 * c, 0.03, z + 0.24 * si), (x + 0.29 * c, 0.015, z + 0.29 * si)], [0.024, 0.02, 0.015, 0.018], pied, 5, METAL)
    s.solide((x, h / 2, z), (r * 1.6, h, r * 1.6))


def tabouret(s, x, z, h=0.76, assise=0x8C2B30, pied=ACIER):
    s.tour((x, 0, z), [(0.0, 0.0), (0.19, 0.0), (0.18, 0.02), (0.05, 0.045), (0.024, 0.07), (0.020, h - 0.05), (0.05, h - 0.03)], pied, 12, METAL)
    s.tube([(x + 0.15 * math.cos(a), h * 0.36, z + 0.15 * math.sin(a)) for a in np.linspace(0, math.tau, 15)[:-1]], 0.010, pied, 4, METAL, True)
    s.tour((x, h - 0.03, z), [(0.17, 0.0), (0.185, 0.02), (0.18, 0.055), (0.13, 0.075), (0.0, 0.08)], assise, 14, VELOURS)
    s.solide((x, h / 2, z), (0.34, h, 0.34))


def fauteuil(s, x, z, angle, coul=0x7E2B33, bois=NOYER, k=1.0):
    """Fauteuil capitonné ; il regarde vers +z quand angle = 0."""
    with s.ici((x, 0, z), angle):
        for a in (-1, 1):
            for b in (-1, 1):
                s.tour((a * 0.30 * k, 0, b * 0.27 * k), [(0.016, 0.0), (0.024, 0.06), (0.030, 0.17)], bois, 7, BOIS)
        s.coussin((0, 0.27 * k, 0), (0.78 * k, 0.24 * k, 0.72 * k), fonce(coul, 0.12), n=5.0)
        s.coussin((0, 0.42 * k, 0.05 * k), (0.56 * k, 0.18 * k, 0.58 * k), clair(coul, 0.05), n=3.4)
        s.coussin((0, 0.70 * k, -0.27 * k), (0.70 * k, 0.72 * k, 0.20 * k), coul, n=3.6, base=rot((1, 0, 0), -0.18))
        for a in (-1, 1):
            s.coussin((a * 0.35 * k, 0.50 * k, 0.02 * k), (0.15 * k, 0.28 * k, 0.66 * k), coul, n=3.0)
        for a in range(3):
            for b in range(2):
                s.boule((-0.18 * k + 0.18 * k * a, (0.66 + 0.18 * b) * k, (-0.165 - 0.04 * b) * k), 0.013, fonce(coul, 0.3), 6, 4)
    s.solide((x, 0.45 * k, z), (0.78 * k, 0.9 * k, 0.74 * k), angle)


# --- Boutiques -------------------------------------------------------------------------------------------------------

def comptoir(s, x, z, longueur, coul=0x7A5238, dessus=0xE9E1D6, style=BOIS, style_dessus=MARBRE, h=1.03, prof=0.70, panneaux=True, devant=-1):
    """Un comptoir parallèle à z, panneaux moulurés du côté des clients (`devant` : -1 vers les x plus petits)."""
    s.boite((x, 0.07, z), (prof - 0.06, 0.14, longueur - 0.06), fonce(coul, 0.45))
    s.boite((x, (h + 0.10) / 2, z), (prof, h - 0.12, longueur), coul, style=style, sans="yY")
    s.boite((x + devant * 0.02, h + 0.015, z), (prof + 0.10, 0.05, longueur + 0.08), dessus, style=style_dessus, biseau=0.014)
    if panneaux:
        nb = max(1, int(round(longueur / 0.75)))
        l = longueur / nb
        xf = x + devant * (prof / 2 + 0.001)
        for k in range(nb):
            z0 = z - longueur / 2 + k * l
            if devant < 0:
                s.cadre((xf, 0.22, z0 + 0.08), (0, 0, l - 0.16), (0, h - 0.40, 0), 0.05, clair(coul, 0.10), 0.030, style)
                s.boite((xf - 0.004, 0.22 + (h - 0.40) / 2, z0 + l / 2), (0.012, h - 0.56, l - 0.32), clair(coul, 0.05), style=style)
            else:
                s.cadre((xf, 0.22, z0 + l - 0.08), (0, 0, -(l - 0.16)), (0, h - 0.40, 0), 0.05, clair(coul, 0.10), 0.030, style)
        s.boite((xf + devant * 0.01, 0.09, z), (0.03, 0.18, longueur + 0.02), fonce(coul, 0.18), style=style)
        s.boite((xf + devant * 0.012, h - 0.05, z), (0.035, 0.05, longueur + 0.02), clair(coul, 0.08), style=style)
    s.solide((x, 0.5, z), (0.78, 1.06, longueur + 0.05))


def caisse(s, x, y, z, angle=0.0, coul=0x2C2E38):
    """Une caisse enregistreuse à l'ancienne ; ses touches regardent vers +x quand angle = 0."""
    with s.ici((x, y, z), angle):
        s.boite((0, 0.05, 0), (0.36, 0.10, 0.40), coul, style=UNI)
        s.extruder([(-0.17, 0.10), (0.17, 0.10), (0.16, 0.15), (-0.02, 0.27), (-0.15, 0.30), (-0.17, 0.28)], (0, 0, -0.18), (1, 0, 0), (0, 1, 0), 0.36, coul, dos=True)
        b = rot((0, 0, 1), -0.588)
        for i in range(3):
            for j in range(4):
                p = np.array([0.105 - 0.052 * i, 0.187 + 0.0347 * i, -0.105 + 0.070 * j])
                s.boite(p, (0.034, 0.016, 0.046), CREME if (i + j) % 4 else 0xC0453C, base=b, biseau=0.004)
        s.boite((-0.16, 0.40, 0), (0.03, 0.18, 0.26), coul)
        s.boite((-0.142, 0.41, 0), (0.008, 0.11, 0.21), 0x9FD8D0, style=LUMIERE)
        s.tube([(-0.16, 0.28, 0), (-0.16, 0.33, 0)], 0.018, ACIER, 6, METAL)


def rayonnage(s, x, z, longueur, le_long_x, vers, h=2.3, prof=0.40, niveaux=5, coul=CHENE, fond=None, corniche_=True, montants=None, solide=True, style=BOIS, style_fond=None):
    """Un meuble à rayons adossé au mur. `vers` : +1 ou -1, le côté ouvert. Renvoie (repère, hauteurs des planches, largeur
    utile) ; dans ce repère x court le long du meuble et z sort vers la salle."""
    angle = (0.0 if vers > 0 else math.pi) if le_long_x else (math.pi / 2 if vers > 0 else -math.pi / 2)
    ici = lambda: s.ici((x, 0, z), angle)
    ys = [0.10 + (h - 0.16) * k / niveaux for k in range(niveaux + 1)]
    with ici():
        l = longueur
        s.rect((-l / 2, 0.02, -prof / 2 + 0.025), (l, 0, 0), (0, h - 0.02, 0), fonce(coul, 0.28) if fond is None else fond, style_fond or style)
        nb = montants or max(1, int(round(l / 1.15)))
        for k in range(nb + 1):
            e = 0.045 if k in (0, nb) else 0.028
            s.boite((-l / 2 + e / 2 + (l - e) * k / nb, h / 2, 0), (e, h, prof if k in (0, nb) else prof - 0.03), coul, style=style, sans="yYz")
        for k, y in enumerate(ys):
            s.boite((0, y - 0.015, 0), (l - 0.06, 0.03, prof - 0.02), coul, style=style, sans="xXz")
        s.boite((0, 0.05, prof / 2 - 0.02), (l, 0.10, 0.03), fonce(coul, 0.15), style=style)
        if corniche_:
            s.moulure([(-l / 2, h, -prof / 2), (-l / 2, h, prof / 2), (l / 2, h, prof / 2), (l / 2, h, -prof / 2)],
                      [(0.0, -0.05), (0.02, -0.03), (0.05, 0.02), (0.06, 0.05), (-0.05, 0.05)], clair(coul, 0.08), style, -1.0)
            s.rect((-l / 2, h + 0.045, prof / 2), (l, 0, 0), (0, 0, -prof), clair(coul, 0.05), style)
        if solide:
            s.solide((0, h / 2, 0), (l, h, prof))
    return ici, ys, l - 0.10


def rang_livres(s, x0, x1, y, h, prof=0.20, z=0.05, graine=0):
    """Des livres côte à côte sur une planche, par paquets de hauteurs différentes, un paquet qui penche parfois."""
    x = x0
    k = graine * 57
    while x < x1 - 0.05:
        k += 1
        a = alea(k)
        if a < 0.12:
            x += 0.05 + 0.10 * alea(k + 0.5)
            continue
        nb = 3 + int(9 * alea(k + 0.3))
        l = min(nb * 0.036, x1 - x)
        ht = h * (0.70 + 0.27 * alea(k + 0.7))
        p = prof * (0.85 + 0.3 * alea(k + 0.9))
        if a > 0.88 and l > 0.10 and x + l + 0.09 < x1:          # quelques volumes à plat
            n = 2 + int(3 * alea(k + 0.2))
            yy = y
            for e in range(n):
                ep = 0.024 + 0.018 * alea(k + e * 1.7)
                c = (0x8C3A34, 0x35506E, 0x3F6A54, 0xB9924C, 0xE3D7BC, 0x5C4268)[int(alea(k * 1.3 + e) * 6)]
                s.boite((x + 0.12, yy + ep / 2, z), (0.22 - 0.02 * alea(k + e), ep, 0.16), c, angle=0.2 * (alea(k + e * 3.1) - 0.5), biseau=0.0)
                yy += ep
            x += 0.26
            continue
        s.boite((x + l / 2, y + ht / 2, z), (l, ht, p), 0xC8B48C, style=LIVRES, biseau=0.0, sans="yz", carte=False, fil=0)
        # Les pages, vues du dessus.
        x += l + (0.004 if a > 0.3 else 0.02)
        if 0.62 < a < 0.70 and x + 0.10 < x1:                      # un livre penché contre les autres
            c = (0x8C3A34, 0x35506E, 0x3F6A54, 0xB9924C)[int(alea(k * 2.3) * 4)]
            s.boite((x + 0.045, y + ht * 0.47, z), (0.030, ht * 0.96, p), c, base=rot((0, 0, 1), 0.22), biseau=0.0)
            x += 0.11


def livre(s, x, y, z, angle, coul, taille=(0.16, 0.032, 0.23)):
    """Un livre posé à plat : la couverture, les pages, un filet doré. Renvoie la hauteur du dessus."""
    l, e, p = taille
    with s.ici((x, y, z), angle):
        s.boite((0, 0.003, 0), (l, 0.006, p), coul, biseau=0.0)
        s.boite((0.004, e / 2, 0), (l - 0.012, e - 0.010, p - 0.014), 0xF1E8D2, biseau=0.0)
        s.boite((0, e - 0.003, 0), (l, 0.006, p), coul, biseau=0.0)
        s.boite((-l / 2 + 0.004, e / 2, 0), (0.008, e, p), fonce(coul, 0.1), biseau=0.0)
        s.boite((0.0, e + 0.0008, -p * 0.12), (l * 0.62, 0.0016, p * 0.16), clair(coul, 0.65), biseau=0.0, sans="y")
    return y + e


def bouteille(s, x, y, z, coul=0x3C5A40, k=1.0, etiquette=0xF0E6CC, segs=9, genre="vin"):
    if genre == "vin":
        prof = [(0.036, 0.0), (0.038, 0.012), (0.038, 0.17), (0.030, 0.205), (0.013, 0.235), (0.012, 0.29), (0.015, 0.292), (0.015, 0.305), (0.0, 0.305)]
    elif genre == "ronde":
        prof = [(0.045, 0.0), (0.055, 0.03), (0.055, 0.10), (0.035, 0.15), (0.014, 0.175), (0.013, 0.22), (0.018, 0.225), (0.018, 0.25), (0.0, 0.25)]
    else:
        prof = [(0.034, 0.0), (0.036, 0.01), (0.036, 0.20), (0.014, 0.225), (0.013, 0.26), (0.018, 0.265), (0.018, 0.29), (0.0, 0.29)]
    s.tour((x, y, z), [(r * k, h * k) for r, h in prof], coul, segs, UNI)
    if etiquette is not None:
        r = prof[2][0] * k + 0.0012
        s.tour((x, y, z), [(r, 0.05 * k), (r, 0.125 * k)], etiquette, segs, UNI)


def bocal(s, x, y, z, coul, k=1.0, couvercle=0xC8483E, segs=9):
    s.tour((x, y, z), [(0.042 * k, 0.0), (0.047 * k, 0.012 * k), (0.047 * k, 0.095 * k), (0.038 * k, 0.112 * k)], coul, segs, UNI)
    s.tour((x, y, z), [(0.041 * k, 0.110 * k), (0.042 * k, 0.130 * k), (0.036 * k, 0.137 * k), (0.0, 0.138 * k)], couvercle, segs, UNI)
    s.tour((x, y, z), [(0.0482 * k, 0.030 * k), (0.0482 * k, 0.080 * k)], IVOIRE, segs, UNI)


def conserve(s, x, y, z, coul, k=1.0, segs=9):
    """Une boîte de conserve ; le fond, contre l'étagère, n'existe pas."""
    s.tour((x, y, z), [(0.0400 * k, 0.0), (0.0408 * k, 0.012 * k), (0.0408 * k, 0.100 * k)], coul, segs, UNI)
    s.tour((x, y, z), [(0.0400 * k, 0.100 * k), (0.0400 * k, 0.110 * k), (0.036 * k, 0.106 * k), (0.0, 0.106 * k)], ACIER, segs, METAL, angle_vif=-1.0)
    s.tour((x, y, z), [(0.0414 * k, 0.040 * k), (0.0414 * k, 0.074 * k)], clair(coul, 0.65), segs, UNI)


def pot_fleuri(s, x, y, z, genre, fleur, k=1.0, pot=0xB8683F, graine=0):
    """Un pot de terre et sa plante. Genres : boule, tulipe, marguerite, lavande, fougere, orchidee, succulente."""
    s.tour((x, y, z), [(0.0, 0.0), (0.062 * k, 0.0), (0.085 * k, 0.115 * k), (0.098 * k, 0.118 * k), (0.098 * k, 0.145 * k), (0.084 * k, 0.145 * k), (0.080 * k, 0.128 * k), (0.0, 0.128 * k)],
           lambda h: 0x4A3428 if h < 0.13 * k and h > 0.127 * k else pot, 10, POTERIE)
    bouquet(s, x, y + 0.13 * k, z, genre, fleur, k, graine)


def feuille(s, p, d, long, large, coul, courbe=0.25, haut=(0, 1, 0)):
    """Une feuille : quatre pans pliés le long de la nervure, vue des deux côtés."""
    p, d = np.asarray(p, float), _unit(d)
    cote = np.cross(d, haut)
    if np.linalg.norm(cote) < 0.05:
        cote = np.cross(d, [1, 0, 0])
    cote = _unit(cote)
    n = _unit(np.cross(cote, d))
    m = p + d * long * 0.5 + n * courbe * long * 0.30
    b = p + d * long + n * -courbe * long * 0.25
    g, dr = m + cote * large / 2 - n * large * 0.15, m - cote * large / 2 - n * large * 0.15
    q = np.array([p, g, b, dr, m])
    nn = _unit(np.array([n, n + cote * 0.6, n - d * courbe, n - cote * 0.6, n]))
    t = np.array([[0, 4, 1], [1, 4, 2], [2, 4, 3], [3, 4, 0]])
    if np.dot(np.cross(q[4] - q[0], q[1] - q[0]), n) < 0:
        t = t[:, ::-1]
    uv = [(0.5, 0), (0, 0.5), (0.5, 1), (1, 0.5), (0.5, 0.5)]
    s.lot(q, nn, t, coul, uv, FEUILLE)
    s.lot(q, -nn, t[:, ::-1], fonce(coul, 0.10), uv, FEUILLE)


def bouquet(s, x, y, z, genre, fleur, k=1.0, graine=0):
    vert = (0x4F8A4C, 0x5E9A4F, 0x3F7A4C, 0x6FA552)[graine % 4]
    al = lambda i: alea(graine * 13.7 + i)
    if genre == "boule":                                          # un petit buisson fleuri
        s.boule((x, y + 0.10 * k, z), (0.085 * k, 0.085 * k, 0.085 * k), fonce(vert, 0.35), 7, 4)
        for i in range(24):
            a, e = 2.4 * i, 1.35 - 1.75 * i / 24
            d = np.array([math.cos(a) * math.cos(e), math.sin(e), math.sin(a) * math.cos(e)])
            feuille(s, np.array([x, y + 0.10 * k, z]) + d * 0.055 * k, d + [0, 0.25, 0], 0.095 * k, 0.060 * k, vert if i % 3 else clair(vert, 0.14), 0.5)
        for i in range(9):
            a, e = 2.4 * i + 1.1, 1.25 - 1.15 * i / 9
            d = np.array([math.cos(a) * math.cos(e), math.sin(e), math.sin(a) * math.cos(e)])
            q = np.array([x, y + 0.10 * k, z]) + d * 0.142 * k
            c = fleur if i % 3 else clair(fleur, 0.25)
            u = _unit(np.cross(d, [0.3, 0.2, 1.0]))
            w = np.cross(d, u)
            for j in range(5):
                b = math.tau * j / 5
                feuille(s, q, u * math.cos(b) + w * math.sin(b) + d * 0.25, 0.036 * k, 0.030 * k, c, 0.15, d)
            s.boule(q + d * 0.006 * k, 0.010 * k, 0xF6D860, 5, 3)
    elif genre in ("tulipe", "marguerite"):
        for i in range(7):
            a = math.tau * i / 7 + al(i)
            r = 0.06 * k * (0.4 + al(i + 9))
            h = (0.20 + 0.10 * al(i + 20)) * k
            p0 = np.array([x + 0.3 * r * math.cos(a), y, z + 0.3 * r * math.sin(a)])
            p1 = np.array([x + 1.6 * r * math.cos(a), y + h, z + 1.6 * r * math.sin(a)])
            s.tube([p0, (p0 + p1) / 2 + [0, 0.02, 0], p1], 0.004 * k, vert, 3, bouts=False)
            c = fleur if i % 3 else clair(fleur, 0.25)
            if genre == "tulipe":
                s.tour(p1 - [0, 0.005, 0], [(0.0, 0.0), (0.020 * k, 0.010 * k), (0.024 * k, 0.030 * k), (0.017 * k, 0.052 * k), (0.006 * k, 0.045 * k)], c, 6, UNI)
            else:
                d = _unit(p1 - [x, y - 0.1, z])
                for j in range(7):
                    b = math.tau * j / 7
                    u = _unit(np.cross(d, [0.3, 0.1, 1]))
                    w = np.cross(d, u)
                    feuille(s, p1, u * math.cos(b) + w * math.sin(b) + d * 0.2, 0.036 * k, 0.020 * k, c, 0.1, d)
                s.boule(p1 + d * 0.006 * k, 0.011 * k, 0xF2C230, 6, 4)
        for i in range(6):
            a = math.tau * i / 6 + 0.4
            feuille(s, (x, y, z), (math.cos(a) * 0.6, 0.9, math.sin(a) * 0.6), 0.20 * k, 0.045 * k, vert, 0.4)
    elif genre == "lavande":
        for i in range(12):
            a, r = math.tau * al(i), 0.07 * k * al(i + 30)
            h = (0.22 + 0.10 * al(i + 50)) * k
            p1 = np.array([x + 2.0 * r * math.cos(a), y + h, z + 2.0 * r * math.sin(a)])
            s.tube([(x + r * math.cos(a), y, z + r * math.sin(a)), p1], 0.0032 * k, vert, 3, bouts=False)
            s.tour(p1 - [0, 0.03 * k, 0], [(0.004 * k, 0.0), (0.013 * k, 0.015 * k), (0.011 * k, 0.05 * k), (0.0, 0.075 * k)], fleur, 5, UNI)
    elif genre in ("fougere", "palmier"):
        nb = 13 if genre == "fougere" else 8
        for i in range(nb):
            a = math.tau * i / nb + 0.5 * al(i)
            e = 0.35 + 0.8 * al(i + 7)
            d = np.array([math.cos(a) * math.cos(e), math.sin(e), math.sin(a) * math.cos(e)])
            feuille(s, (x, y, z), d, (0.26 + 0.12 * al(i + 3)) * k, (0.05 if genre == "fougere" else 0.085) * k, vert if i % 3 else clair(vert, 0.12), 0.75)
    elif genre == "orchidee":
        for i in range(2):
            a = 2.0 * i + al(i) * 2
            tige = [np.array([x, y, z]) + np.array([math.cos(a) * 0.13 * t * t, 0.42 * t - 0.10 * t ** 4, math.sin(a) * 0.13 * t * t]) * k for t in np.linspace(0, 1, 6)]
            s.tube(tige, 0.004 * k, vert, 4, bouts=False)
            for j in range(3, 6):
                for b in range(5):
                    an = math.tau * b / 5 + j
                    feuille(s, tige[j], (math.cos(an) * math.cos(a) , math.sin(an), math.cos(an) * math.sin(a) + 0.2), 0.045 * k, 0.034 * k, fleur if b else clair(fleur, 0.4), 0.1)
        for i in range(4):
            a = math.tau * i / 4 + 0.6
            feuille(s, (x, y, z), (math.cos(a), 0.45, math.sin(a)), 0.17 * k, 0.07 * k, vert, 0.7)
    else:                                                          # succulente
        for i in range(14):
            a, e = 2.4 * i, 0.15 + 0.085 * i
            d = np.array([math.cos(a) * math.cos(e), math.sin(e), math.sin(a) * math.cos(e)])
            feuille(s, (x, y + 0.01, z), d, (0.10 - 0.003 * i) * k, 0.042 * k, mele(vert, 0x8FB8A8, 0.5), 0.3)


def cagette(s, x, y, z, taille=(0.42, 0.16, 0.32), coul=PIN, angle=0.0, base=None):
    """Une cagette de lattes, ouverte."""
    l, h, p = taille
    with s.ici((x, y, z), angle, base):
        s.boite((0, 0.008, 0), (l, 0.012, p), fonce(coul, 0.15), style=BOIS)
        for k in range(2):
            yy = 0.045 + (h - 0.06) * k
            for c in (-1, 1):
                s.boite((0, yy, c * (p / 2 - 0.005)), (l, h * 0.36, 0.010), coul, style=BOIS, biseau=0.0)
                s.boite((c * (l / 2 - 0.005), yy, 0), (0.010, h * 0.36, p - 0.02), coul, style=BOIS, biseau=0.0)
        for a in (-1, 1):
            for b in (-1, 1):
                s.boite((a * (l / 2 - 0.018), h / 2, b * (p / 2 - 0.018)), (0.022, h, 0.022), fonce(coul, 0.1), style=BOIS, biseau=0.0)


def tableau_noir(s, l, h, traits=(), cadre=NOYER, fond=0x2A3A36):
    """Une ardoise de commerçant (coin bas gauche à l'origine, dans le repère du mur) ; `traits` : (x, y, large, haut, couleur)."""
    s.rect((0, 0, 0.020), (l, 0, 0), (0, h, 0), fond, UNI, carte=False)
    s.cadre((-0.05, -0.05, 0.0), (l + 0.10, 0, 0), (0, h + 0.10, 0), 0.06, cadre, 0.045, BOIS)
    for x, y, a, b, c in traits:
        s.rect((x, y, 0.0225), (a, 0, 0), (0, b, 0), c, UNI, carte=False, coupe=9)


def horloge(s, r=0.19, coul=NOYER):
    """Au mur, centrée sur l'origine du repère."""
    b = rot((1, 0, 0), math.pi / 2)
    s.tour((0, 0, 0), [(r, 0.0), (r, 0.03), (r * 0.94, 0.05), (r * 0.86, 0.045), (r * 0.84, 0.030)], coul, 20, OR, base=b)
    s.tour((0, 0, 0), [(r * 0.85, 0.028), (0.0, 0.029)], IVOIRE, 20, UNI, base=b)
    for k in range(12):
        a = math.tau * k / 12
        s.boite((math.sin(a) * r * 0.72, math.cos(a) * r * 0.72, 0.031), (0.008, 0.028 if k % 3 == 0 else 0.016, 0.004), 0x2A2430, base=rot((0, 0, 1), -a), biseau=0.0, sans="z")
    for a, l in ((1.05, 0.50), (5.2, 0.72)):
        s.boite((math.sin(a) * r * l / 2, math.cos(a) * r * l / 2, 0.034), (0.008, r * l, 0.004), 0x2A2430, base=rot((0, 0, 1), -a), biseau=0.0, sans="z")
    s.boule((0, 0, 0.036), 0.012, LAITON, 8, 4, OR)


def tapis(s, x, z, l, p, champ=0x8C3036, bord=0xD9B878, y=0.0, franges=True):
    """Un tapis : trois bordures et un champ, à peine au-dessus du sol."""
    couches = [(0.0, fonce(champ, 0.25), TISSU), (0.05, bord, TISSU), (0.13, 0x2C3A58, TISSU), (0.17, champ, PAPIER)]
    for k, (d, c, st) in enumerate(couches):
        s.rect((x - l / 2 + d, y + 0.006 + 0.002 * k, z + p / 2 - d), (l - 2 * d, 0, 0), (0, 0, -(p - 2 * d)), c, st, carte=True)
    if franges:
        for c in (-1, 1):
            for k in range(int(p / 0.045)):
                s.rect((x + c * (l / 2 + 0.02) - 0.02, y + 0.004, z - p / 2 + 0.03 + k * 0.045), (0.05, 0, 0.0), (0, 0, -0.018), 0xE8DCC0, UNI, carte=False)


def rideau(s, p0, p1, bas, haut, coul, plis=9, creux=0.055, style=VELOURS, embrasse=None, ourlet=None, nv=10):
    """Une étoffe à plis de p0 à p1 (x, z), qui regarde à gauche du chemin… vers la salle. `embrasse` : (hauteur, côté 0 ou 1, serrage)."""
    p0, p1 = np.array([p0[0], 0, p0[1]], float), np.array([p1[0], 0, p1[1]], float)
    d = _unit(p1 - p0)
    n = np.cross(d, [0, 1, 0])
    long = np.linalg.norm(p1 - p0)

    def f(a, b):
        y = haut + (bas - haut) * (1 - b)
        x = a * long
        amp = creux * (0.55 + 0.45 * (1 - b))
        if embrasse:
            he, cote, serre = embrasse
            t = abs(y - he) / max(haut - he if y > he else he - bas, 0.01)
            k = serre + (1.0 - serre) * (min(1.0, t) ** 1.6 if y > he else 0.35 * min(1.0, t) ** 0.8)
            x = x * k if cote == 0 else long - (long - x) * k
        return p0 + d * x + n * (creux + amp * math.sin(a * plis * math.tau)) + np.array([0, y, 0])
    s.nappe(f, plis * 6, nv, coul, style, carte=False, taille=(long, haut - bas))
    if ourlet is not None:
        s.nappe(lambda a, b: f(a, 0.02 + 0.05 * b) + n * 0.006, plis * 6, 1, ourlet, OR, carte=False)
