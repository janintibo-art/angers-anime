"""Les bâtiments du sud que l'on visite (voir salles.py), des Ponts-de-Cé à Mûrs-Érigné : l'église Saint-Aubin, le château et
l'église Saint-Maurille des Ponts-de-Cé, l'église Saint-Pierre d'Érigné et l'église Saint-Venant de Mûrs.

Pour eux, pas de plan d'architecte publié : le tour des murs et les hauteurs viennent du relevé de l'IGN (le plan et le laser),
la disposition du dedans est supposée d'après ce relevé et d'après ce qui est publié (outils/monuments/SOURCES.md dit quoi).
Ce qu'on expose au château est inventé. Comme dans monuments.py, chaque bâtiment est dessiné dans son propre repère (X de la
porte vers le fond, Z en travers), puis glissé pour que sa porte tombe sur le mur x = 0 de la salle.
"""
import math

import numpy as np

from logis import tonneau
from monuments import *  # noqa: F401,F403
from monuments import _cintre, _long

SABLE, ARDOISE = 0xE4DAC4, 0x5E5C66


# --- Ce qui sert à plusieurs --------------------------------------------------------------------------------------------------

def pans(cx, z0, z1, prof, nb=3):
    """Le tour d'un chevet à pans dans le plan, de (cx, z0) à (cx, z1) : `nb` pans sur une demi-ellipse profonde de `prof`."""
    r, zm = (z1 - z0) / 2, (z0 + z1) / 2
    return [(cx + prof * math.sin(t), zm - r * math.cos(t)) for t in np.linspace(0, math.pi, nb + 1)]


def chevet(s, pts, h, pierre, baie, teintes, creux=0.5, ciel=60.0, sauf=()):
    """Les pans d'un chevet : un mur par pan, percé d'une baie (bas, haut, large, cintre) à vitrail."""
    for i, (a, b) in enumerate(zip(pts[:-1], pts[1:])):
        long = _long(a, b)[2]
        if i in sauf or baie is None:
            face(s, a, b, 0, h, pierre)
            continue
        bas, haut, large, cintre = baie
        face(s, a, b, 0, h, pierre, trous=[(long / 2, bas, haut, large, cintre)])
        with repere_mur(s, a, b):
            vitrail(s, long / 2, bas, haut, large, teintes[i % len(teintes)], creux, cintre=cintre, ciel=ciel, meneau=large > 1.3)


def demi_voute(s, cx, cz, prof, r, y0, haut, coul, nervure=None, nb=3, nu=12, nv=6, entree=True):
    """La voûte d'un chevet à pans : une demi-coupole aplatie (profonde de `prof`, large de 2 r), ses nervures vers la clé,
    et l'arc de son entrée (sauf si un mur la ferme déjà)."""
    def p(u, v):
        t, e = math.pi * u, v * math.pi / 2
        return (cx + prof * math.cos(e) * math.sin(t), y0 + haut * math.sin(e), cz - r * math.cos(e) * math.cos(t))
    s.nappe(p, nu, nv, coul, UNI, carte=True)
    if nervure is not None:
        for k in range(1, nb):
            s.tube([p(k / nb, v) - np.array([0, 0.05, 0]) for v in np.linspace(0, 1, 9)], 0.09, nervure, 6, UNI, bouts=False)
        if entree:
            s.tube([(cx, y0 + haut * math.sqrt(max(0.0, 1.0 - w * w)) - 0.08, cz + r * w) for w in np.linspace(-1, 1, 25)], 0.17, nervure, 7, UNI, bouts=False)


def mur_a_baies(s, a, b, h, pierre, centres, baie, teintes, creux=0.4, ciel=45.0, style=PIERRE, decale=0, arcs=()):
    """Un mur et ses vitraux : une baie (bas, haut, large, cintre) à chaque centre, compté depuis a."""
    bas, haut, large, cintre = baie
    face(s, a, b, 0, h, pierre, style, trous=[(m, bas, haut, large, cintre) for m in centres], arcs=arcs)
    with repere_mur(s, a, b):
        for k, m in enumerate(centres):
            vitrail(s, m, bas, haut, large, teintes[(k + decale) % len(teintes)], creux, cintre=cintre, ciel=ciel, meneau=large > 1.3)


def jours_hauts(s, a, b, centres, baie, prof=0.5, ciel=30.0, coul=SABLE):
    """Des fenêtres hautes à vitre claire dans un mur déjà percé (voir face) : la vitre, le ciel, l'épaisseur du mur."""
    bas, haut, large, cintre = baie
    for k, m in enumerate(centres):
        vitre_haute(s, a, b, m, bas, haut, large, cintre, prof, ciel=ciel, decale=0.37 * k)
        embrasure(s, a, b, m, bas, haut, large, cintre, prof, fonce(coul, 0.06))


def passage(s, a, b, m, large, haut, cintre, prof, coul, style=PIERRE):
    """Le dessous d'un arc percé dans un mur épais, derrière le pan a → b (voir face) : ses tableaux et sa voûte, sur `prof`."""
    a, b, _, d = _long(a, b)
    d3, o3 = np.array([d[0], 0.0, d[1]]), np.array([a[0], 0.0, a[1]])
    n3 = np.cross(d3, HAUT)
    chemin = _cintre(m, 0.0, haut, large, cintre)
    for p, q in zip(chemin[:-1], chemin[1:]):
        t = (q[0] - p[0]) * d3 + (q[1] - p[1]) * HAUT
        if np.linalg.norm(t) > 1e-5:
            s.rect(o3 + p[0] * d3 + p[1] * HAUT - n3 * prof, t, n3 * prof, coul, style)


def niche_profonde(s, a, b, m, large, haut, prof, coul, fente=None, ciel=18.0, cintre=2):
    """Une chapelle ou une archère creusée derrière le pan a → b, sous son arc (le même tracé que celui de `face`, pour que
    rien ne bâille) : les tableaux, la voûte, et au fond le mur percé d'une fente (large, bas, haut) par où vient le jour."""
    passage(s, a, b, m, large, haut, cintre, prof, coul)
    trous = []
    if fente is not None:
        l, bas, top = fente
        trous = [baie_contour(m, bas, top, l, 2, 6)]
    with repere_mur(s, a, b):
        s.poly(_cintre(m, 0.0, haut, large, cintre), (0, 0, -prof), (1, 0, 0), HAUT, coul, PIERRE, trous)
    if fente is not None:
        a2, b2, _, d = _long(a, b)
        n = np.array([-d[1], d[0]])
        vitre_haute(s, a2 - n * prof, b2 - n * prof, m, bas, top, l, 2, 0.5, ciel=ciel)
        embrasure(s, a2 - n * prof, b2 - n * prof, m, bas, top, l, 2, 0.5, fonce(coul, 0.06))


def pignon(large, y0, faite):
    """Le haut d'un mur pignon, pour `face` : de l'égout au faîte et retour."""
    return [(0.0, y0), (large / 2, faite), (large, y0)]


def cintre_de_bois(large, y0, fleche, nb=16):
    """Le haut d'un mur sous un berceau de bois (voir berceau) : il suit la courbe de la voûte."""
    return [(large * k / nb, y0 + fleche * math.sqrt(max(0.0, 1.0 - (2 * k / nb - 1) ** 2))) for k in range(nb + 1)]


def porte_close(s, x, z, angle, large=0.95, haut=2.1, bois=0x5A3826, pierre=0xD9CFB8):
    """Une petite porte de bois, fermée, plaquée contre un mur ; elle regarde vers +z quand l'angle est nul."""
    with s.ici((x, 0, z), angle):
        s.boite((0, haut / 2, 0.04), (large, haut, 0.08), bois, style=BOIS)
        for dy in (0.5, haut - 0.5):
            s.boite((0, dy, 0.09), (large, 0.07, 0.02), 0x2A2630, style=METAL)
        s.boule((large * 0.36, haut / 2, 0.11), 0.04, 0x2A2630, 7, 5, METAL)
        s.boite((0, haut + 0.09, 0.05), (large + 0.2, 0.18, 0.14), pierre, style=PIERRE)


def peinture_murale(s, a, b, m, bas, large, haut, graine=0, fond=0xE6D2A8):
    """Une peinture à même le mur, à droite de a → b : un fond d'ocre, deux bandeaux, et des saints en file, à plat, aux
    couleurs passées. Rien n'y est copié d'une vraie peinture."""
    tirage = np.random.RandomState(graine)
    terres = (0xA8563A, 0xC28A4A, 0x6E7E8E, 0x8A9A6A, 0xB07A6A)
    with repere_mur(s, a, b):
        depuis = len(s.lots)

        def a_plat(pts, coul, dz):
            s.poly(pts, (0, 0, 0.012 + dz), (1, 0, 0), HAUT, coul, UNI, carte=False)
        x0, x1 = m - large / 2, m + large / 2
        a_plat([(x0, bas), (x1, bas), (x1, bas + haut), (x0, bas + haut)], fond, 0.0)
        for y in (bas, bas + haut - 0.14):
            a_plat([(x0, y), (x1, y), (x1, y + 0.14), (x0, y + 0.14)], 0xA8563A, 0.002)
        nb = max(2, int(large / 1.15))
        for k in range(nb):
            x = x0 + large * (k + 0.5) / nb
            coul = terres[int(tirage.randint(len(terres)))]
            h = (haut - 0.5) * (0.80 + 0.12 * tirage.rand())
            y0, tete = bas + 0.20, bas + 0.20 + (haut - 0.5) * 0.86
            a_plat([(x - 0.30, y0), (x + 0.30, y0), (x + 0.19, y0 + h * 0.84), (x - 0.19, y0 + h * 0.84)], coul, 0.004)
            for r, teinte, dz in ((0.25, 0xD9B45A, 0.003), (0.14, 0xE8CFA8, 0.006)):
                a_plat([(x + r * math.cos(t), tete + r * math.sin(t)) for t in np.linspace(0, math.tau, 15)[:-1]], teinte, dz)
        s.colle(depuis)


def retable(s, x, z, large=3.0, haut=4.8, bois=0x6A4630, angle=-math.pi / 2, saint=("prie", None, "voile")):
    """Un retable de bois doré contre un mur (il regarde vers -x quand l'angle vaut -90°) : le soubassement, deux colonnes,
    la niche et son saint, le fronton."""
    with s.ici((x, 0, z), angle):
        s.boite((0, 0.7, 0.25), (large, 1.4, 0.5), bois, style=BOIS)
        s.boite((0, 1.45, 0.28), (large + 0.2, 0.10, 0.6), OR_ANCIEN, style=OR)
        s.boite((0, (1.5 + haut - 0.9) / 2, 0.10), (large - 0.5, haut - 2.4, 0.2), fonce(bois, 0.15), style=BOIS)
        for c in (-1, 1):
            colonne(s, c * (large / 2 - 0.25), 0.34, haut - 2.4, 0.12, OR_ANCIEN, 0.3, 0.35, 10, True, 1.5, False)
        s.boite((0, haut - 0.80, 0.28), (large + 0.2, 0.22, 0.6), OR_ANCIEN, style=OR)
        s.extruder([(-large / 2 - 0.1, 0.0), (large / 2 + 0.1, 0.0), (0.0, 0.85)], (0, haut - 0.69, 0.05), (1, 0, 0), HAUT, 0.45, bois, BOIS, dos=True, carte=False)
        statue(s, 0, 0.42, 0.0, 0.9, 1.5, 0xE8DCC2, saint[0], saint[1], saint[2], solide=False)
        s.solide((0, haut / 2, 0.3), (large + 0.2, haut, 0.7))


def petit_orgue(s, x, z, angle=math.pi / 2, large=2.6, haut=5.4, bois=0x6A4630):
    """Un orgue posé à terre (il regarde vers +x quand l'angle vaut 90°) : le soubassement, les claviers, le banc, trois
    plates-faces de tuyaux et leurs corniches."""
    with s.ici((x, 0, z), angle):
        s.boite((0, 1.1, 0), (large, 2.2, 1.1), bois, style=BOIS)
        s.boite((0, 2.25, 0.05), (large + 0.2, 0.12, 1.25), clair(bois, 0.1), style=BOIS)
        s.boite((0, 1.05, 0.64), (1.3, 0.10, 0.30), 0xF1E9D6)
        s.boite((0, 1.19, 0.60), (1.3, 0.08, 0.22), 0x2A2630)
        s.boite((0, 0.45, 1.20), (1.2, 0.08, 0.42), fonce(bois, 0.1), style=BOIS)
        for dx in (-0.5, 0.5):
            s.boite((dx, 0.22, 1.20), (0.08, 0.44, 0.36), fonce(bois, 0.1), style=BOIS)
        for c in (-1, 0, 1):
            h = haut - 2.3 - (0.0 if c == 0 else 0.7)
            xc = c * large * 0.33
            s.boite((xc, 2.3 + h / 2, -0.15), (large * 0.30, h, 0.7), fonce(bois, 0.08), style=BOIS)
            s.boite((xc, 2.3 + h + 0.08, -0.12), (large * 0.30 + 0.16, 0.16, 0.86), clair(bois, 0.1), style=BOIS)
            for k in range(5):
                r, ht = 0.055, (h - 0.5) * (1.0 - 0.10 * abs(k - 2))
                xt = xc + (k - 2) * large * 0.052
                s.tour((xt, 2.36, 0.26), [(0.0, 0.0), (r * 0.30, 0.0), (r, ht * 0.13), (r, ht), (r * 0.86, ht), (r * 0.86, ht - 0.05)], 0xC4C8CC, 9, METAL)
                s.boite((xt, 2.36 + ht * 0.15, 0.26 + r * 0.86), (r * 1.1, r * 0.9, 0.03), 0x2A2A32, biseau=0.0)
        s.solide((0, 1.2, 0.3), (large + 0.2, 2.4, 2.1))


def corde_de_cloche(s, x, z, haut, bas=1.15):
    """La corde qui descend du clocher, son nœud, et l'écriteau qu'on y a pendu."""
    s.tube([(x, haut, z), (x + 0.02, (haut + bas) / 2, z + 0.02), (x, bas, z)], 0.022, 0xC9B58A, 6)
    s.boule((x, bas, z), 0.06, 0xC9B58A, 7, 5)
    s.tube([(x, bas, z), (x, bas - 0.22, z)], 0.03, 0xB9A476, 6)


def fonts(s, x, z, pierre=0xD8CFBC):
    """Les fonts baptismaux : une cuve de pierre sur son pied, et son couvercle de bois."""
    s.tour((x, 0, z), [(0.0, 0.0), (0.50, 0.0), (0.46, 0.10), (0.20, 0.20), (0.18, 0.62), (0.52, 0.86), (0.56, 1.02), (0.50, 1.02), (0.44, 0.92), (0.0, 0.90)], pierre, 12, UNI)
    s.tour((x, 1.02, z), [(0.50, 0.0), (0.46, 0.05), (0.10, 0.16), (0.06, 0.26), (0.0, 0.28)], 0x6A4630, 12, BOIS)
    s.colonne_solide(x, 0, z, 0.6, 1.2)


def rang_de_bancs(s, x0, pas, nb, z, long):
    for k in range(nb):
        banc_eglise(s, x0 + pas * k, z, long)


# --- L'église Saint-Aubin des Ponts-de-Cé ---------------------------------------------------------------------------------------

def eglise_aubin_pdc(s):
    """D'après le relevé de l'IGN (41 m sur 23, murs de 12 m, clocher de 36 m) : une nef de 20 m sur 8,6, doublée au nord
    d'un collatéral à trois pignons ; le clocher au milieu de l'église, entre la nef et le chœur ; un chœur de 10 m et son
    chevet à pans ; deux chapelles basses au sud. La charpente a été refaite après l'incendie des années 1970. Le dedans
    est supposé : les arcades, les voûtes du collatéral et du chœur, la charpente apparente."""
    oz = 11.0
    d, e = 4.3, 1.0                                                    # la demi-largeur de la nef, le mur des arcades
    zn, T = -10.6, 8.8                                                  # le mur du nord, une travée du collatéral
    xt0, xt1, ct, pt, et = 19.6, 26.4, 2.1, 1.7, 1.3                    # le clocher : ses faces, sa salle, ses passages, ses murs
    xc, dc, prof = 36.4, 4.2, 2.6                                       # le chœur et son chevet
    sud = ((xt0, d), (0.0, d))
    tour_du_chevet = pans(xc, -dc, dc, prof, 3)
    contour = [(0, zn), (3 * T, zn), (3 * T, -d - e), (2 * T, -d - e), (2 * T, -d), (xt0, -d), (xt0, -pt), (xt0 + et, -pt), (xt0 + et, -ct), (xt1 - et, -ct),
               (xt1 - et, -pt), (xt1, -pt), (xt1, -dc)] + tour_du_chevet
    contour += [(xt1, dc), (xt1, pt), (xt1 - et, pt), (xt1 - et, ct), (xt0 + et, ct), (xt0 + et, pt), (xt0, pt), (xt0, d)]
    contour += renfoncement_au_sol(*sud, 6.8, 5.6, 2.6) + renfoncement_au_sol(*sud, 13.9, 4.6, 2.6) + [(0, d)]
    moellon, pierre, creux, enduit, nervure = 0xCFC6B4, SABLE, 0xD8CDB6, 0xF1E9D6, 0xD9C9A8
    with s.ici((0, 0, oz)):
        sol_et_tour(s, contour, 13.4, 0xC4B8A2, DALLES, (0.0, oz))
        s.fiche.update(milieu=oz, soleil=[0.25, -0.72, -0.64])
        s.soleil((0.25, -0.72, -0.64), 7.0, 0xFFF0D4, angle=0.010)
        # La nef : le pignon de l'ouest et sa baie, le mur du sud (deux chapelles, trois jours hauts), la charpente.
        face(s, (0, d), (0, -d), 0, 9.6, moellon, PIERRE, trous=[(d, 5.4, 8.4, 1.6, 2)], profil=pignon(2 * d, 9.6, 13.0))
        with repere_mur(s, (0, d), (0, -d)):
            vitrail(s, d, 5.4, 8.4, 1.6, 0xE0B040, 0.7, cintre=2, ciel=70.0, meneau=False)
        hauts = [3.0, 10.3, 17.4]
        face(s, *sud, 0, 9.6, moellon, PIERRE, trous=[(m, 6.5, 8.7, 1.1, 2) for m in hauts], arcs=[(6.8, 5.6, 5.0, 2), (13.9, 4.6, 4.6, 2)])
        jours_hauts(s, *sud, hauts, (6.5, 8.7, 1.1, 2), 0.6, 34.0, moellon)
        niche_profonde(s, *sud, 6.8, 5.6, 5.0, 2.6, creux, (0.9, 1.7, 3.9), ciel=30.0)
        niche_profonde(s, *sud, 13.9, 4.6, 4.6, 2.6, creux, (0.8, 1.7, 3.6), ciel=26.0)
        toit_a_fermes(s, 0, xt0, -d, d, 9.6, 13.0, pas=4.9)
        # Le mur des arcades, puis le collatéral : trois travées voûtées sous leurs pignons, chacune sa grande baie.
        mur_epais(s, (0, -d - e / 2), (2 * T, -d - e / 2), e, 9.6, pierre, PIERRE, [(T / 2, 7.0, 6.4, 2), (1.5 * T, 7.0, 6.4, 2)], y1b=8.5, dedans=creux)
        face(s, (2 * T, -d), (xt0, -d), 0, 9.6, pierre)
        face(s, (0, -d), (0, zn), 0, 8.5, moellon, PIERRE, trous=[(e + 2.65, 3.0, 6.4, 1.4, 1)])
        with repere_mur(s, (0, -d), (0, zn)):
            vitrail(s, e + 2.65, 3.0, 6.4, 1.4, 0x2A50B0, 0.6, cintre=1, ciel=50.0)
        mur_a_baies(s, (0, zn), (3 * T, zn), 8.5, moellon, [T * (k + 0.5) for k in range(3)], (2.6, 7.0, 2.2, 1), (0x2A50B0, 0xB8283A, 0x3A8A5A), 0.6, 34.0)
        face(s, (3 * T, zn), (3 * T, -d - e), 0, 8.5, moellon)
        face(s, (3 * T, -d - e), (2 * T, -d - e), 0, 8.5, enduit, UNI)
        face(s, (2 * T, -d - e), (2 * T, -d), 0, 8.5, pierre)
        for k in range(3):
            voute(s, T * k, T * (k + 1), zn, -d - e, 5.4, 2.7, 0.7, enduit, nervure, 0.12)
        # Le clocher, au milieu de l'église : on passe dessous, par deux arcs, sous sa voûte percée pour la corde.
        face(s, (xt0, -d), (xt0, d), 0, 9.6, pierre, PIERRE, arcs=[(d, 2 * pt, 6.5, 1)], profil=pignon(2 * d, 9.6, 13.0))
        passage(s, (xt0, -d), (xt0, d), d, 2 * pt, 6.5, 1, et, creux)
        face(s, (xt0 + et, ct), (xt0 + et, -ct), 0, 9.1, pierre, arcs=[(ct, 2 * pt, 6.5, 1)])
        face(s, (xt0 + et, -ct), (xt1 - et, -ct), 0, 9.1, pierre)
        face(s, (xt1 - et, ct), (xt0 + et, ct), 0, 9.1, pierre)
        face(s, (xt1 - et, -ct), (xt1 - et, ct), 0, 9.1, pierre, arcs=[(ct, 2 * pt, 6.5, 1)])
        passage(s, (xt1 - et, -ct), (xt1 - et, ct), ct, 2 * pt, 6.5, 1, et, creux)
        voute(s, xt0 + et, xt1 - et, -ct, ct, 7.2, 1.6, 0.4, enduit, nervure, 0.10, cle=nervure)
        # Le chœur : deux travées voûtées, le chevet à trois pans et ses vitraux.
        face(s, (xt1, dc), (xt1, -dc), 0, 11.2, pierre, arcs=[(dc, 2 * pt, 6.5, 1)])
        mur_a_baies(s, (xt1, -dc), (xc, -dc), 11.2, pierre, [2.5, 7.5], (5.2, 9.0, 1.2, 1), (0x3A8A5A, 0x2A50B0), 0.5, 40.0)
        mur_a_baies(s, (xc, dc), (xt1, dc), 11.2, pierre, [2.5, 7.5], (3.6, 9.0, 1.3, 1), (0xB8283A, 0xE09A2A), 0.5, 60.0)
        chevet(s, tour_du_chevet, 11.2, pierre, (3.0, 9.0, 1.4, 1), (0x2A50B0, 0xB8283A, 0xE09A2A))
        for k in range(2):
            voute(s, xt1 + 5.0 * k, xt1 + 5.0 * (k + 1), -dc, dc, 8.0, 2.8, 0.7, enduit, nervure, 0.12)
        demi_voute(s, xc, 0, prof, dc, 8.0, 2.8, enduit, nervure, 3)
    return contour


CARTELS_AUBIN_PDC = [
    (5.0, -2.6, -math.pi / 2, "Église Saint-Aubin", "Ses plus vieux murs sont\ndu XIe siècle. On l'a agrandie\nautour de 1500."),
    (18.6, 3.0, -math.pi / 2, "L'incendie", "Dans les années 1970, le feu\nn'a laissé que les murs.\nTout était refait en 1984."),
    (18.6, -3.0, -math.pi / 2, "La charpente", "Neuve, taillée à l'atelier\naprès l'incendie. Remontée\nici en trois jours."),
    (2.9, 3.2, math.pi / 2, "L'orgue", "Inauguré en 1993.\nIl attend toujours qu'on\nlui demande un slow."),
    (22.0, -6.4, math.pi, "Les peintures", "Peintes à même le mur.\nLes couleurs ont passé,\nles regards sont restés."),
    (23.0, -9.8, -math.pi / 2, "Le retable", "Du bois doré, des colonnes,\nune sainte qui pose.\nPersonne n'a bougé depuis."),
    (21.6, 1.2, -math.pi / 2, "La corde", "Elle monte aux cloches.\nDéfense d'y toucher.\nTout le monde y touche."),
]


def aubin_pdc(s):
    eglise_aubin_pdc(s)
    oz, d, T = 11.0, 4.3, 8.8
    with s.ici((0, 0, oz)):
        porte_chateau(s, 0.0, 3.2, 2.2)
        # La nef : les bancs de part et d'autre de l'allée, l'orgue près de la porte.
        for c in (-1, 1):
            rang_de_bancs(s, 6.0, 1.5, 8, c * 2.1, 2.4)
        petit_orgue(s, 0.75, 3.05, math.pi / 2, 2.2, 5.2)
        for x in (6.0, 13.6):
            lustre_couronne(s, x, 6.4, 0, 9.7, 0.9, 10, 5.0, FER, METAL, perso=0.6)
        # Les chapelles du sud : une sainte, un saint, leurs cierges.
        for x, geste, tient, coiffe, coul in ((12.8, "prie", None, "voile", 0xD8C8A8), (5.7, "porte", "livre", "mitre", 0xC9B89A)):
            socle(s, x, d + 1.9, 0.8, 1.2, 0.8, 0xD8CFBC)
            statue(s, x, d + 1.9, math.pi, 1.0, 1.2, coul, geste, tient, coiffe)
            for dx in (-0.9, 0.9):
                cierge(s, x + dx, d + 1.5, 0.0, 1.0, 5.0, perso=0.4)
        # Le collatéral : les fonts, deux saints contre le mur, la peinture, l'autel et son retable au bout.
        fonts(s, 3.2, -8.0)
        for x, geste, tient, coiffe in ((8.8, "montre", "clef", None), (17.6, "bras_croises", None, "couronne")):
            socle(s, x, -10.0, 0.8, 1.3, 0.8, 0xD8CFBC)
            statue(s, x, -10.0, 0.0, 1.05, 1.3, 0xBFAF96, geste, tient, coiffe)
        peinture_murale(s, (3 * T, -d - 1.0), (2 * T, -d - 1.0), 4.4, 1.5, 6.4, 3.2, 5)
        autel(s, 24.7, -7.95, 2.4, 1.05, 0.9, 0.0, 0x35466E)
        retable(s, 26.34, -7.95, 3.0, 4.8)
        for dz in (-1.7, 1.7):
            cierge(s, 24.6, -7.95 + dz, 0.0, 1.2, 7.0, perso=0.5)
        for k in range(3):
            s.lampe((T * (k + 0.5), 4.6, -7.9), 18.0, 0xFFC98A, 0.15, perso=0.35)
        # Sous le clocher : la corde.
        corde_de_cloche(s, 23.0, 0.0, 8.9)
        s.lampe((23.0, 5.2, 0.0), 10.0, 0xFFC98A, 0.12, perso=0.3)
        # Le chœur : l'autel sur son degré, la croix, la porte de la sacristie.
        s.boite((33.4, 0.09, 0), (9.6, 0.18, 7.6), 0xD2C7B0, style=DALLES, biseau=0.03, solide=True)
        autel(s, 33.6, 0, 2.6, 1.05, 1.0, 0.18, 0x9A2636)
        for c in (-1, 1):
            cierge(s, 33.2, c * 1.9, 0.18, 1.3, 9.0, perso=0.5)
        croix(s, 33.8, 1.30, 0, 0.8)
        porte_close(s, 29.0, -4.14, 0.0)
        lustre_couronne(s, 31.4, 6.6, 0, 11.4, 0.9, 10, 6.0, OR_ANCIEN, OR, perso=0.6)
        for x, z, a, titre, texte in CARTELS_AUBIN_PDC:
            cartel(s, x, z, a, titre, texte)


# --- Le château des Ponts-de-Cé ---------------------------------------------------------------------------------------------------

def coiffe_de_dentelle(s, x, y, z, k=1.0, angle=0.0, ailes=1.0):
    """Une tête de bois sur son pied (une « marotte ») et sa coiffe de dentelle aux ailes amidonnées. Inventée."""
    with s.ici((x, y, z), angle):
        s.tour((0, 0, 0), [(0.0, 0.0), (0.10 * k, 0.0), (0.09 * k, 0.02 * k), (0.035 * k, 0.05 * k), (0.035 * k, 0.13 * k), (0.06 * k, 0.17 * k)], 0x8A6A48, 10, BOIS)
        s.boule((0, 0.28 * k, 0), (0.095 * k, 0.12 * k, 0.10 * k), 0xC9A67A, 10, 7, BOIS)
        s.boule((0, 0.25 * k, 0.09 * k), (0.018 * k, 0.026 * k, 0.026 * k), 0xC9A67A, 6, 4, BOIS)
        s.boule((0, 0.34 * k, -0.03 * k), (0.105 * k, 0.09 * k, 0.11 * k), 0xFBF7EE, 10, 6)
        aile = [(0.04, 0.0), (0.26 * ailes, 0.02), (0.40 * ailes, 0.14), (0.36 * ailes, 0.26), (0.16 * ailes, 0.20), (0.03, 0.13)]
        for c in (-1, 1):
            s.extruder(aile, (0, 0.30 * k, -0.02 * k), (c * k, 0, 0), HAUT * k, 0.012 * k, 0xFBF7EE, UNI, dos=True, carte=False)
            s.tube([(c * 0.05 * k, 0.24 * k, 0.05 * k), (c * 0.07 * k, 0.10 * k, 0.07 * k)], 0.012 * k, 0xFBF7EE, 5)


def hennin(s, x, z, angle=0.0, haut=1.7):
    """Un mannequin d'osier et son hennin : un cône de deux mètres ou presque, et le voile qui pend au bout. Inventé."""
    with s.ici((x, 0, z), angle):
        s.tour((0, 0, 0), [(0.0, 0.0), (0.26, 0.0), (0.24, 0.04), (0.04, 0.08), (0.04, 0.95), (0.20, 1.05), (0.22, 1.38), (0.10, 1.48), (0.07, 1.56)], 0x8A6A48, 10, BOIS)
        s.boule((0, 1.68, 0), (0.10, 0.125, 0.105), 0xC9A67A, 10, 7, BOIS)
        penche = rot((1, 0, 0), -0.42)
        s.tour((0, 1.74, -0.03), [(0.105, 0.0), (0.02, haut), (0.0, haut)], 0x7E2B33, 12, VELOURS, base=penche)
        s.tour((0, 1.74, -0.03), [(0.112, 0.0), (0.108, 0.06), (0.10, 0.06)], OR_ANCIEN, 12, OR, base=penche)
        bout = np.array([0, 1.74, -0.03]) + penche @ np.array([0, haut, 0])
        s.tube([bout, bout + [0.03, -0.7, -0.22], bout + [0.0, -1.5, -0.30], bout + [-0.03, -2.1, -0.26]], [0.01, 0.07, 0.11, 0.13], 0xF4EEE0, 6)
    s.colonne_solide(x, 0, z, 0.32, 1.9)


def chateau_des_ponts(s):
    """D'après le relevé de l'IGN (350 m² : le donjon de 23 m, à éperon tourné vers l'amont, et le logis en retour) et la
    plaquette de la ville : on entre côté cour, par le logis ; un passage dans l'épaisseur du mur mène à la salle basse du
    donjon, à cinq côtés. Le rez-de-chaussée seulement. Le dedans est supposé, et le donjon redressé : en vrai il est tourné
    de 16° par rapport au logis."""
    oz, h, hd = 11.4, 4.2, 5.8
    nord, amont, aval = ((6.9, -9.5), (12.5, -9.5)), ((12.5, -9.5), (18.0, -4.5)), ((18.0, -4.5), (12.5, 0.5))
    contour = [(0, -10), (4.5, -10), (4.5, -5.3), (6.9, -5.3), (6.9, -9.5)]
    contour += renfoncement_au_sol(*nord, 2.8, 1.5, 1.7) + [(12.5, -9.5)]
    contour += renfoncement_au_sol(*amont, 3.7, 1.5, 1.7) + [(18.0, -4.5)]
    contour += renfoncement_au_sol(*aval, 3.7, 1.5, 1.7) + [(12.5, 0.5)]
    contour += [(6.9, 0.5), (6.9, -3.7), (4.5, -3.7), (4.5, 3.0), (8.6, 3.0), (8.6, 11.0), (0, 11.0)]
    pierre, sombre, enduit, bois = 0xD6CCB6, 0xBDB39E, 0xEFE7D6, 0x5E3E28
    with s.ici((0, 0, oz)):
        sol_et_tour(s, contour, hd + 0.1, 0xC9BDA6, DALLES, (0.0, oz))
        s.fiche.update(milieu=oz, soleil=[0.25, -0.70, -0.66], toujours_allume=True)
        s.soleil((0.25, -0.70, -0.66), 6.0, 0xFFF0D4, angle=0.010)
        # Le logis : la galerie où l'on entre, puis la salle à cheminée ; des croisées, un plafond à solives.
        pans_ = [(((0, 11.0), (0, -10)), [4.5, 17.5], 26.0), (((8.6, 3.0), (8.6, 11.0)), [5.6], 26.0), (((8.6, 11.0), (0, 11.0)), [2.4, 6.2], 38.0)]
        for (a, b), centres, ciel in pans_:
            face(s, a, b, 0, h, enduit, UNI, trous=[(m, 1.0, 3.3, 1.4, 0) for m in centres])
            with repere_mur(s, a, b):
                for k, m in enumerate(centres):
                    fenetre(s, m, 1.0, 3.3, 1.4, 0, 0.6, pierre=pierre, petits=(2, 4), plomb=True, ciel=ciel, decale=0.6 * k)
        face(s, (0, -10), (4.5, -10), 0, h, enduit, UNI, trous=[(2.25, 1.9, 3.3, 0.8, 0)])
        with repere_mur(s, (0, -10), (4.5, -10)):
            fenetre(s, 2.25, 1.9, 3.3, 0.8, 0, 0.6, pierre=pierre, petits=(2, 3), plomb=True, ciel=14.0)
        face(s, (4.5, -10), (4.5, 3.0), 0, h, pierre, PIERRE, arcs=[(5.5, 1.6, 2.7, 2)])
        passage(s, (4.5, -10), (4.5, 3.0), 5.5, 1.6, 2.7, 2, 2.4, sombre)
        face(s, (4.5, 3.0), (8.6, 3.0), 0, h, enduit, UNI)
        plafond_a_solives(s, 0, 4.5, -10, 3.0, h, 2.4, bois)
        plafond_a_solives(s, 0, 8.6, 3.0, 11.0, h, 2.4, bois)
        # Le donjon : la salle basse, sa pointe vers l'amont, trois archères dans l'épaisseur des murs, un plancher de chêne.
        face(s, (6.9, 0.5), (6.9, -9.5), 0, hd, pierre, PIERRE, arcs=[(5.0, 1.6, 2.7, 2)])
        for (a, b), m in ((nord, 2.8), (amont, 3.7), (aval, 3.7)):
            face(s, a, b, 0, hd, pierre, PIERRE, arcs=[(m, 1.5, 2.6, 2)])
            niche_profonde(s, a, b, m, 1.5, 2.6, 1.7, sombre, (0.30, 1.0, 2.2), ciel=24.0)
        face(s, (12.5, 0.5), (6.9, 0.5), 0, hd, pierre, PIERRE)
        s.poly([(6.9, -9.5), (12.5, -9.5), (18.0, -4.5), (12.5, 0.5), (6.9, 0.5)], (0, hd, 0), (1, 0, 0), (0, 0, 1), 0x6A4E36, BOIS)
        poutres(s, 6.9, 12.5, -9.5, 0.5, hd, 1.7, "x", bois, 0.34, 0.30)
        s.boite((15.0, hd - 0.20, -4.5), (5.6, 0.40, 0.34), bois, style=BOIS, sans="Y")
        s.boite((12.5, hd - 0.22, -4.5), (0.36, 0.44, 10.0), bois, style=BOIS, sans="Y")
    return contour


CARTELS_CHATEAU = [
    (4.1, -0.9, -math.pi / 2, "Château des Ponts-de-Cé", "Une forteresse vers l'an 850.\nLe donjon est du XVe siècle,\nle siècle du roi René."),
    (1.0, -5.7, 0.0, "Les gendarmes", "De 1851 à 1959, la brigade\nloge au château. Sous le toit :\nla chambre de sûreté."),
    (3.0, 4.6, math.pi, "Musée des Coiffes et des Bigoudis", "Le vrai musée, ouvert en 1973,\nmontre plus de 500 coiffes.\nCelui-ci a fait ce qu'il a pu."),
    (4.75, 4.0, 0.0, "Le roi René", "Vers 1440, il en fait sa maison\ndes champs préférée : jardins,\nvergers, et la paix."),
    (7.7, 5.3, -math.pi / 2, "La Baillée des Filles", "Une fête lancée ici par\nle roi René. On la donne\nencore, à l'Ascension."),
    (3.2, 7.6, -math.pi / 2, "Le bigoudi du roi", "Or massif. Retrouvé sous\nun fauteuil du logis.\nLe roi nie tout."),
    (6.4, 9.9, -math.pi / 2, "Hennin de deux mètres", "XVe siècle. On entrait\nde biais, ou à genoux.\nOu pas du tout."),
    (3.3, 1.3, -math.pi / 2, "Coiffe à grand vent", "Dentelle amidonnée.\nPar vent d'ouest, on a revu\nsa propriétaire à Saumur."),
    (8.3, -3.2, -math.pi / 2, "Le donjon", "Sa pointe regarde l'amont.\nQuand la Loire monte,\nle donjon fend les eaux."),
    (10.9, -0.5, math.pi, "Les graffitis", "Gravés au XVIIe siècle\npar des prisonniers.\nIls avaient le temps."),
    (12.6, -6.3, math.pi / 2, "1598", "Henri IV prépare ici l'édit\nqu'il signera à Nantes.\nOn cherche encore le brouillon."),
    (14.2, -3.2, -2.40, "La Drôlerie", "7 août 1620 : la reine mère\ncontre son fils Louis XIII.\nOn l'appelle la Drôlerie."),
]

GRAFFITIS = [
    (11.6, 2.5, "MATHURIN EST INNOCENT\n(signé : Mathurin)", 17),
    (9.0, 1.9, "IIII  IIII  IIII  II", 22),
    (8.6, 2.9, "LA SOUPE EST FROIDE", 15),
    (10.4, 1.4, "1643. TOUJOURS LÀ.", 16),
]


def chateau_pdc(s):
    chateau_des_ponts(s)
    oz, h, hd = 11.4, 4.2, 5.8
    with s.ici((0, 0, oz)):
        porte_chateau(s, 0.0, 2.8, 1.8)
        # La galerie : l'escalier fermé au bout, deux vitrines.
        escalier_vis(s, 2.25, -8.3, 1.25, 4.4, 18, 0xD9CFB8, depart=math.pi)
        cordon(s, [(0.5, -6.5), (4.0, -6.5)])
        y = vitrine(s, 3.95, 1.3, 1.0, 0.9, 0.95, math.pi / 2)
        coiffe_de_dentelle(s, 3.95, y, 1.3, 1.0, -math.pi / 2, 2.2)
        y = vitrine(s, 0.55, -3.4, 1.0, 0.9, 0.95, math.pi / 2)
        buste(s, 0.55, y, -3.4, math.pi / 2, 0.62, 0xC9A67A, "bonnet", BOIS)
        s.ecriteau("Bonnet de nuit à pompon.\nLe pompon sert à retrouver\nle bonnet.", (0.06, 2.05, -3.4), math.pi / 2, 14, 0x291F33)
        for z in (-2.0, 1.6):
            lustre_couronne(s, 2.25, 3.2, z, h - 0.4, 0.5, 6, 4.0, FER, METAL, perso=0.5)
        s.lampe((2.25, 3.4, -8.3), 10.0, 0xFFD9A0, 0.12, perso=0.3)
        # La salle du logis : la cheminée, la tenture, le bigoudi sous verre, le hennin.
        cheminee(s, 6.55, 3.0, 2.6, h, 1.0)
        tenture_murale(s, (8.56, 4.2), (8.56, 6.6), 1.1, 3.7, 7, 2)
        tapis(s, 4.3, 7.4, 4.6, 2.8, 0x35466E, 0xD9B878)
        y = vitrine(s, 4.3, 7.4, 1.0, 0.7, 0.95)
        s.coussin((4.3, y + 0.05, 7.4), (0.34, 0.09, 0.26), 0x7E2B33, 0.0, VELOURS, 5.0, 10, 6)
        s.tube([(4.22, y + 0.13, 7.4), (4.38, y + 0.13, 7.4)], 0.028, 0xD9B04A, 10, OR)
        for dx in (-0.075, 0.075):
            s.tube([(4.3 + dx, y + 0.13, 7.4), (4.3 + dx * 1.02, y + 0.13, 7.4)], 0.034, 0xD9B04A, 10, OR)
        hennin(s, 7.5, 9.9, -math.pi / 2 - 0.5)
        banc_musee(s, 2.2, 9.9, True)
        lustre_couronne(s, 4.3, 3.2, 7.2, h - 0.4, 0.6, 8, 4.0, FER, METAL, perso=0.5)
        # Le donjon : les graffitis, le bat-flanc et sa chaîne, le bicorne oublié, la plume du roi Henri.
        for x, yg, texte, taille in GRAFFITIS:
            s.ecriteau(texte, (x, yg, 0.47), math.pi, taille, 0x5A5046)
        s.boite((8.7, 0.42, -0.25), (2.0, 0.08, 0.8), 0x6A4E36, style=BOIS)
        for dx in (-0.8, 0.8):
            s.boite((8.7 + dx, 0.2, -0.25), (0.10, 0.4, 0.7), 0x5E4630, style=BOIS)
        s.tube([(7.2, 1.1, 0.44), (7.25, 0.5, 0.30), (7.5, 0.06, 0.10), (7.9, 0.04, -0.05)], 0.022, 0x3A3C46, 5, METAL)
        s.tour((7.2, 1.1, 0.46), [(0.07, 0.0), (0.07, 0.03), (0.0, 0.03)], 0x3A3C46, 8, METAL, base=rot((1, 0, 0), -math.pi / 2))
        s.solide((8.7, 0.25, -0.25), (2.0, 0.5, 0.8))
        y = vitrine(s, 9.2, -8.7, 1.0, 0.8, 0.95)
        buste(s, 9.2, y, -8.7, 0.0, 0.62, 0xC9A67A, "bicorne", BOIS)
        s.ecriteau("Bicorne de gendarme, oublié en 1959.\nPersonne n'est venu le réclamer.", (9.2, 2.25, -9.46), 0.0, 14, 0x3A3228)
        y = vitrine(s, 11.9, -6.3, 0.9, 0.9, 0.95, math.pi / 2)
        s.tube([(11.75, y + 0.02, -6.5), (12.05, y + 0.05, -6.1)], [0.004, 0.03], 0xF4EEE0, 5)
        s.tour((12.1, y, -6.55), [(0.0, 0.0), (0.05, 0.0), (0.06, 0.05), (0.035, 0.07), (0.035, 0.09)], 0x2A2630, 8, UNI)
        coffre(s, 11.5, -9.05, 1.4, 0.74, 0.6)                          # la réserve : un coffre, deux tonneaux dans la pointe
        tonneau(s, 16.6, -4.9)
        tonneau(s, 16.5, -4.05, 0.33, 0.8)
        lustre_couronne(s, 10.0, 4.0, -4.5, hd - 0.4, 0.9, 10, 5.0, FER, METAL, perso=0.6)
        lustre_couronne(s, 15.2, 3.6, -4.5, hd - 0.4, 0.5, 6, 4.0, FER, METAL, perso=0.5)
        for x, z in ((7.1, -8.0), (7.1, -1.0)):                         # deux bougeoirs sur leur tablette de fer, au mur
            bougeoir(s, x, 2.3, z, 0.10, 0.20, 5.0, FER, perso=0.4)
            s.boite((x - 0.04, 2.26, z), (0.34, 0.04, 0.26), 0x2A2630, style=METAL)
        s.lampe((5.7, 2.2, -4.5), 6.0, 0xFFC98A, 0.10, perso=0.3)
        for x, z, a, titre, texte in CARTELS_CHATEAU:
            cartel(s, x, z, a, titre, texte)


# --- L'église Saint-Maurille des Ponts-de-Cé --------------------------------------------------------------------------------------

def rang_de_stalles(s, x, z, long, vers=1.0, nb=6, bois=0x5E3A26, releves=()):
    """Un rang de stalles le long de x, tourné vers +z (vers = 1) ou vers -z : l'estrade, le haut dossier, les jouées, le dais.
    `releves` : les sièges relevés, dont on voit la miséricorde, ce petit appui sculpté sous la tablette."""
    with s.ici((x, 0, z), 0.0 if vers > 0 else math.pi):
        s.boite((0, 0.09, 0.15), (long + 0.2, 0.18, 1.5), fonce(bois, 0.2), style=BOIS)
        s.boite((0, 1.75, -0.48), (long, 3.2, 0.12), bois, style=BOIS)
        large = long / nb
        for k in range(nb + 1):
            xs = -long / 2 + large * k
            s.extruder([(0.44, 0.18), (0.40, 0.55), (0.46, 0.92), (0.30, 1.10), (0.10, 1.12), (-0.30, 1.45), (-0.42, 1.45), (-0.42, 0.18)],
                       (min(xs + 0.04, long / 2), 0, 0), (0, 0, 1), (0, 1, 0), -0.08, clair(bois, 0.08), BOIS, dos=True, carte=False)
            if k == nb:
                break
            xc = xs + large / 2
            if k in releves:
                s.boite((xc, 0.92, -0.36), (large - 0.14, 0.56, 0.07), clair(bois, 0.05), style=BOIS)
                s.boule((xc, 1.08, -0.27), (0.17, 0.10, 0.09), clair(bois, 0.16), 8, 5, BOIS)
                s.boite((xc, 1.17, -0.25), (0.40, 0.04, 0.14), clair(bois, 0.10), style=BOIS)
            else:
                s.boite((xc, 0.62, -0.10), (large - 0.14, 0.07, 0.56), clair(bois, 0.05), style=BOIS)
            arc = baie_contour(xc, 1.55, 3.05, (large - 0.14) * 0.84, 1, 5)
            s.poly(arc, (0, 0, -0.415), (1, 0, 0), (0, 1, 0), fonce(bois, 0.35), BOIS, carte=False)
            s.tube([(p, q, -0.40) for p, q in arc[1:] + arc[:1]], 0.035, clair(bois, 0.2), 6, BOIS)
        s.extruder([(-0.5, 0.0), (0.10, 0.0), (0.34, 0.12), (0.34, 0.24), (-0.5, 0.24)], (-long / 2 - 0.1, 3.22, 0), (0, 0, 1), (0, 1, 0), -(long + 0.2),
                   clair(bois, 0.08), BOIS, dos=True, carte=False)
        s.solide((0, 0.5, 0.0), (long, 1.0, 1.1))
        s.solide((0, 1.9, -0.45), (long, 2.8, 0.2))


def lutrin(s, x, z, angle=0.0, bois=0x5E3A26):
    """Un lutrin à l'aigle : le pied tourné, la boule, l'oiseau aux ailes ouvertes et le livre sur son dos. Copié de rien."""
    with s.ici((x, 0, z), angle):
        s.tour((0, 0, 0), [(0.0, 0.0), (0.34, 0.0), (0.32, 0.06), (0.12, 0.14), (0.08, 0.50), (0.12, 0.58), (0.07, 0.66), (0.07, 1.15), (0.13, 1.22), (0.0, 1.30)], bois, 12, BOIS)
        s.boule((0, 1.36, 0), 0.13, clair(bois, 0.1), 10, 7, BOIS)
        s.boule((0, 1.62, 0.0), (0.12, 0.18, 0.14), clair(bois, 0.12), 10, 7, BOIS)
        s.boule((0, 1.86, 0.08), 0.075, clair(bois, 0.12), 8, 6, BOIS)
        s.tour((0, 1.85, 0.14), [(0.03, 0.0), (0.0, 0.09)], OR_ANCIEN, 6, OR, base=rot((1, 0, 0), math.pi / 2 + 0.3))
        for c in (-1, 1):
            s.extruder([(0.06, 0.0), (0.50, 0.16), (0.56, 0.34), (0.30, 0.30), (0.08, 0.22)], (0, 1.58, -0.06), (c, 0, 0), HAUT, 0.03, clair(bois, 0.08), BOIS, dos=True, carte=False)
        s.boite((0, 1.82, -0.18), (0.62, 0.03, 0.44), fonce(bois, 0.1), style=BOIS, base=rot((1, 0, 0), 0.6))
        s.boite((0, 1.845, -0.17), (0.44, 0.04, 0.32), 0xF1E9D6, base=rot((1, 0, 0), 0.6))
    s.colonne_solide(x, 0, z, 0.36, 1.9)


def chaire_a_precher(s, x, z, vers=1.0, bois=0x5E3A26):
    """Une chaire contre un mur (vers = 1 : elle regarde vers +z) : le pied, la cuve à pans, le dorsal, l'abat-voix."""
    with s.ici((x, 0, z), 0.0 if vers > 0 else math.pi):
        s.tour((0, 0, 1.0), [(0.0, 0.0), (0.42, 0.0), (0.40, 0.14), (0.20, 0.26), (0.17, 1.35), (0.26, 1.50), (0.70, 1.95), (0.0, 1.95)], bois, 12, BOIS)
        s.tour((0, 1.95, 1.0), [(0.0, 0.0), (0.92, 0.0), (0.96, 0.08), (0.88, 0.14), (0.88, 1.00), (0.98, 1.06), (0.98, 1.16), (0.80, 1.16), (0.80, 0.2), (0.0, 0.2)], bois, 8, BOIS, angle_vif=0.99)
        s.boite((0, 4.3, 0.07), (1.7, 3.0, 0.14), bois, style=BOIS)
        lis(s, (0, 4.3, 0.15), (1, 0, 0), HAUT, 1.0)
        s.tour((0, 5.55, 0.85), [(0.0, 0.0), (1.10, 0.0), (1.16, 0.10), (1.02, 0.22), (0.55, 0.45), (0.22, 0.95), (0.10, 1.20), (0.0, 1.5)], bois, 8, BOIS, angle_vif=0.6)
        for k in range(6):                                              # l'escalier qui monte le long du mur
            s.boite((1.25 + 0.34 * k, 1.85 - 0.31 * k, 0.5), (0.36, 0.06, 0.9), clair(bois, 0.06), style=BOIS)
        s.solide((0, 1.5, 1.0), (1.9, 3.2, 1.9))
        s.solide((2.1, 0.9, 0.5), (2.1, 1.8, 0.9))


def eglise_maurille(s):
    """D'après le relevé de l'IGN (54 m sur 32, en croix ; murs de 15 à 18 m, faîte à 22 m) et le parcours historique de la
    ville : une nef unique de quatre travées, un large transept, le chœur et son abside en demi-cercle, tournés vers
    l'ouest : on entre par l'est. Néogothique, commencée en 1841. Le dedans est supposé."""
    oz = 15.2
    d, T, xa, xb, bras, xr = 6.3, 6.5, 26.0, 41.0, 14.8, 47.5
    H, y0, fl = 14.6, 10.4, 4.0
    rond = [(xr + d * math.sin(t), -d * math.cos(t)) for t in np.linspace(0, math.pi, 9)]
    contour = [(0, -d), (xa, -d), (xa, -bras), (xb, -bras), (xb, -d)] + rond + [(xb, d), (xb, bras), (xa, bras), (xa, d), (0, d)]
    pierre, enduit, nervure = 0xEDE4D0, 0xF4EDDC, 0xD9C9A8
    teintes = (0x2A50B0, 0xB8283A, 0xE09A2A, 0x3A8A5A)
    lancette = (4.0, 10.4, 1.9, 1)
    with s.ici((0, 0, oz)):
        sol_et_tour(s, contour, 16.8, 0xCFC4AE, DALLES, (0.0, oz))
        s.fiche.update(milieu=oz, soleil=[0.25, -0.72, -0.64])
        s.soleil((0.25, -0.72, -0.64), 7.0, 0xFFF0D4, angle=0.010)
        centres = [T * (k + 0.5) for k in range(4)]
        # La nef : quatre travées, une haute lancette de chaque côté ; à l'est, la porte sous sa grande baie.
        mur_a_baies(s, (0, -d), (xa, -d), H, pierre, centres, lancette, teintes, 0.5, 40.0)
        mur_a_baies(s, (xa, d), (0, d), H, pierre, centres, lancette, teintes, 0.5, 60.0, decale=2)
        mur_a_baies(s, (0, d), (0, -d), H, pierre, [d], (6.2, 12.2, 2.8, 1), (0xE09A2A,), 0.6, 70.0)
        # Le transept : deux bras, une rose et deux lancettes à chaque bout.
        for c in (-1, 1):
            if c < 0:
                cote_est, bout, cote_ouest = ((xa, -d), (xa, -bras)), ((xa, -bras), (xb, -bras)), ((xb, -bras), (xb, -d))
            else:
                cote_est, bout, cote_ouest = ((xa, bras), (xa, d)), ((xb, bras), (xa, bras)), ((xb, d), (xb, bras))
            mur_a_baies(s, *cote_est, H, pierre, [4.25], (4.6, 10.2, 1.5, 1), teintes, 0.5, 40.0, decale=1 + c)
            mur_a_baies(s, *cote_ouest, H, pierre, [4.25], (6.4, 10.2, 1.5, 1), teintes, 0.5, 40.0, decale=2 + c)
            mur_a_baies(s, *bout, H, pierre, [3.6, 11.4], (3.0, 6.6, 1.5, 1), teintes, 0.5, 44.0 if c < 0 else 64.0, decale=c + 1)
            with repere_mur(s, *bout):
                rosace(s, 7.5, 10.2, 2.3, 0x2A50B0 if c < 0 else 0xB8283A)
        # Le chœur, à l'ouest : une travée droite, puis l'abside en demi-cercle et ses six lancettes.
        mur_a_baies(s, (xb, -d), (xr, -d), H, pierre, [3.25], (4.6, 10.2, 1.5, 1), teintes, 0.5, 40.0)
        mur_a_baies(s, (xr, d), (xb, d), H, pierre, [3.25], (4.6, 10.2, 1.5, 1), teintes, 0.5, 60.0, decale=2)
        chevet(s, rond, H, pierre, (4.6, 10.2, 1.25, 1), teintes, 0.5, 50.0, sauf=(0, 7))
        # Les voûtes d'ogives, toutes à la même hauteur ; les colonnes engagées qui les reçoivent.
        for k in range(4):
            voute(s, T * k, T * (k + 1), -d, d, y0, fl, 0.9, enduit, nervure, 0.14)
        voute(s, xa, xb, -d, d, y0, fl, 1.5, enduit, nervure, 0.17)
        voute(s, xa, xb, -bras, -d, y0, fl, 0.9, enduit, nervure, 0.14)
        voute(s, xa, xb, d, bras, y0, fl, 0.9, enduit, nervure, 0.14)
        voute(s, xb, xr, -d, d, y0, fl, 0.9, enduit, nervure, 0.14)
        cul_de_four(s, xr, 0, d, y0, fl, enduit, nu=16)
        for k in range(1, 8):
            t = math.pi * k / 8
            s.tube([(xr + d * math.cos(e) * math.sin(t), y0 + fl * math.sin(e) - 0.05, -d * math.cos(e) * math.cos(t)) for e in np.linspace(0, math.pi / 2, 9)], 0.09, nervure, 6, UNI, bouts=False)
        s.tube([(xr, y0 + fl * math.sqrt(max(0.0, 1.0 - w * w)) - 0.08, d * w) for w in np.linspace(-1, 1, 25)], 0.2, nervure, 7, UNI, bouts=False)
        for x in (T, 2 * T, 3 * T, xr):
            for c in (-1, 1):
                colonne(s, x, c * (d - 0.24), y0 + 0.05, 0.20, nervure, 0.6, 0.7, 12, solide=False)
        for x in (xa, xb):                                              # les quatre piles de la croisée
            for c in (-1, 1):
                colonne(s, x, c * d, y0 + 0.05, 0.32, nervure, 0.8, 0.8, 14, solide=False)
                s.colonne_solide(x, 0, c * d, 0.44, y0)
    return contour


CARTELS_MAURILLE = [
    (5.6, -2.6, -math.pi / 2, "Église Saint-Maurille", "Une église se tenait déjà là\navant 1030. Celle-ci a été\ncommencée en 1841."),
    (4.6, 3.6, -math.pi / 2, "Le clocher", "Achevé en 1861,\ndétruit en août 1944.\nLa guerre passait par là."),
    (25.2, 4.6, -math.pi / 2, "Le chœur à l'ouest", "D'habitude, le chœur regarde\nl'est. Ici, il regarde l'ouest.\nLe soleil s'y est fait."),
    (39.0, -2.9, -math.pi / 2, "Les stalles", "Sculptées vers 1500. Venues\nen 1802 du prieuré de la Haie\naux Bons Hommes, avec le lutrin."),
    (39.0, 2.9, -math.pi / 2, "Les miséricordes", "Douze, sous les sièges : des\nrats, un éléphant de guerre,\nune commère à la bouche cadenassée."),
    (31.0, -12.0, 0.0, "La Vierge", "Copie d'une Vierge à l'Enfant\nde l'atelier de Michel Colombe.\nPosée ici en 1962."),
]


def maurille(s):
    eglise_maurille(s)
    oz, d, T, xa, xb, bras, xr = 15.2, 6.3, 6.5, 26.0, 41.0, 14.8, 47.5
    with s.ici((0, 0, oz)):
        porte_chateau(s, 0.0, 3.4, 2.4)
        # La nef : les bancs, la chaire contre le mur.
        for c in (-1, 1):
            rang_de_bancs(s, 7.5, 1.6, 11, c * 3.0, 3.6)
        chaire_a_precher(s, 21.0, -d + 0.02, 1.0)
        for x in (T, 3 * T):
            lustre_couronne(s, x, 8.6, 0, 15.2, 1.2, 12, 7.0, OR_ANCIEN, OR, perso=0.6)
        lustre_couronne(s, (xa + xb) / 2, 9.0, 0, 15.6, 1.4, 14, 7.0, OR_ANCIEN, OR, perso=0.6)
        for k in range(4):
            for c in (-1, 1):
                s.lampe((T * (k + 0.5), 5.0, c * (d - 1.0)), 14.0, 0xFFC98A, 0.15, perso=0.3 if k % 2 else 0.0)
        # Le bras de droite : la copie de la Vierge sur son socle, ses cierges ; celui de gauche : un autel et son retable.
        socle(s, 33.5, -13.6, 1.0, 1.4, 1.0, 0xD8CFBC)
        statue(s, 33.5, -13.6, 0.0, 1.15, 1.4, 0xEFE6D2, "porte", None, "couronne")
        s.boule((33.62, 1.4 + 1.30, -13.28), 0.085, 0xEFE6D2, 8, 6)
        s.boule((33.62, 1.4 + 1.14, -13.30), (0.09, 0.11, 0.08), 0xEFE6D2, 8, 6)
        for dx in (-1.1, 1.1):
            cierge(s, 33.5 + dx, -13.2, 0.0, 1.1, 7.0, perso=0.5)
        with s.ici((33.5, 0, 12.9), -math.pi / 2):
            autel(s, 0, 0, 2.4, 1.05, 0.9, 0.0, 0x35466E)
        retable(s, 33.5, 14.74, 3.0, 5.2, angle=math.pi, saint=("porte", "livre", "mitre"))
        for c in (-1, 1):
            s.lampe((33.5, 5.4, c * 10.6), 24.0, 0xFFC98A, 0.2, perso=0.5)
            for k in range(2):                                          # quelques bancs tournés vers l'autel du bras
                for dx in (-2.3, 2.3):
                    with s.ici((33.5 + dx, 0, c * (7.6 + 1.5 * k)), -c * math.pi / 2):
                        banc_eglise(s, 0, 0, 3.4)
        # Le chœur : le degré, les stalles face à face, le lutrin au milieu, l'autel, la croix.
        s.boite((47.3, 0.09, 0), (12.6, 0.18, 12.4), 0xD9CFB8, style=DALLES, biseau=0.03, solide=True)
        with s.ici((0, 0.18, 0)):
            rang_de_stalles(s, 44.4, -4.9, 5.6, 1.0, 6, releves=(1, 4))
            rang_de_stalles(s, 44.4, 4.9, 5.6, -1.0, 6, releves=(2,))
            lutrin(s, 43.2, 0.0, -math.pi / 2)
        autel(s, 49.4, 0, 2.8, 1.05, 1.0, 0.18, 0x9A2636)
        for c in (-1, 1):
            cierge(s, 49.0, c * 2.1, 0.18, 1.3, 9.0, perso=0.5)
        croix(s, 49.6, 1.30, 0, 0.9)
        lustre_couronne(s, 46.0, 8.0, 0, 14.8, 1.0, 10, 6.0, OR_ANCIEN, OR, perso=0.6)
        for x, z, a, titre, texte in CARTELS_MAURILLE:
            cartel(s, x, z, a, titre, texte)


# --- L'église Saint-Pierre d'Érigné -------------------------------------------------------------------------------------------------

def bateau_pendu(s, x, y, z, angle=0.0, k=1.0, plafond=10.0):
    """Une barque de Loire en ex-voto, pendue à la voûte par deux fils : la coque plate, le mât, la voile carrée. Inventée."""
    with s.ici((x, y, z), angle):
        s.extruder([(-0.9, 0.0), (0.75, 0.0), (1.05, 0.22), (-1.0, 0.22)], (0, 0, -0.17 * k), (k, 0, 0), HAUT * k, 0.34 * k, 0x6A4630, BOIS, dos=True, carte=False)
        s.tube([(0.1 * k, 0.2 * k, 0), (0.1 * k, 1.35 * k, 0)], 0.02 * k, 0x8A6A48, 5, BOIS)
        s.boite((0.1 * k, 0.95 * k, 0.0), (0.02 * k, 0.62 * k, 0.78 * k), 0xF4EEE0)
        s.tube([(0.1 * k, 1.27 * k, -0.42 * k), (0.1 * k, 1.27 * k, 0.42 * k)], 0.014 * k, 0x8A6A48, 5, BOIS)
        for dx in (-0.7, 0.75):
            s.tube([(dx * k, 0.22 * k, 0), (dx * k * 0.6, plafond - y, 0)], 0.006, 0x3A3C46, 4)


def eglise_erigne(s):
    """D'après le relevé de l'IGN (27 m sur 21 hors tout, nef de 11 m de large, clocher de 36 m planté contre le flanc nord,
    chevet à trois pans) : une nef unique, un berceau de bois, le chœur dans le chevet, une chapelle sous le clocher. On
    entre par le mur du sud ; l'église est donc tournée d'un quart de tour dans sa salle. XVe et XVIe siècles. Le dedans
    est supposé."""
    dn, L, xp = 4.65, 21.0, 5.0                                         # la demi-largeur de la nef, sa longueur, la porte
    da, prof = 3.6, 3.4                                                 # le chevet
    xc0, xc1, ep, pc = 9.7, 14.1, 1.6, 4.0                              # la chapelle du clocher, le mur, sa profondeur
    zoff = 0.4
    tour_du_chevet = pans(L, -da, da, prof, 3)
    contour = [(0, -dn), (xc0 + 0.7, -dn), (xc0 + 0.7, -dn - ep), (xc0, -dn - ep), (xc0, -dn - ep - pc), (xc1, -dn - ep - pc), (xc1, -dn - ep), (xc1 - 0.7, -dn - ep),
               (xc1 - 0.7, -dn), (L, -dn)] + tour_du_chevet + [(L, dn), (0, dn)]
    pierre, enduit, creux, nervure, lambris = SABLE, 0xF1E9D6, 0xD8CDB6, 0xD9C9A8, 0xB98A52
    H, fl = 7.6, 3.0
    with s.ici((dn, 0, zoff), -math.pi / 2):
        sol_et_tour(s, contour, H + fl + 0.2, 0xC4B8A2, DALLES)
        s.fiche["contour"] = [[round(float(dn - z), 3), round(float(zoff + x), 3)] for x, z in contour]
        s.fiche.update(milieu=zoff + xp, soleil=[0.45, -0.72, -0.52])
        s.soleil((0.45, -0.72, -0.52), 7.0, 0xFFF0D4, angle=0.010)
        # La nef : les deux longs murs, le pignon de l'ouest, le berceau de bois et ses entraits.
        nord, sud = ((0, -dn), (L, -dn)), ((L, dn), (0, dn))
        mc = (xc0 + xc1) / 2
        mur_a_baies(s, *nord, H, enduit, [4.2, 18.0], (2.8, 6.2, 1.2, 1), (0x2A50B0, 0x3A8A5A), 0.6, 36.0, UNI, arcs=[(mc, xc1 - xc0 - 1.4, 4.4, 1)])
        mur_a_baies(s, *sud, H, enduit, [3.2, 9.6], (2.8, 6.2, 1.2, 1), (0xE09A2A, 0xB8283A), 0.6, 60.0, UNI)
        face(s, (0, dn), (0, -dn), 0, H, enduit, UNI, trous=[(dn, 4.0, 6.6, 1.5, 2)], profil=cintre_de_bois(2 * dn, H, fl))
        with repere_mur(s, (0, dn), (0, -dn)):
            vitrail(s, dn, 4.0, 6.6, 1.5, 0x2A50B0, 0.6, cintre=2, ciel=50.0, meneau=False)
        berceau(s, 0, L, -dn, dn, H, fl, lambris, BOIS, "x", nu=10, nv=14)
        for x in (4.2, 8.4, 12.6, 16.8):
            s.boite((x, H + 0.14, 0), (0.24, 0.28, 2 * dn), CHARPENTE, style=BOIS, sans="zZ")
            s.boite((x, H + fl / 2 + 0.1, 0), (0.20, fl - 0.3, 0.20), CHARPENTE, style=BOIS, sans="yY")
        # La chapelle sous le clocher : un arc dans le mur du nord, une petite voûte.
        passage(s, *nord, mc, xc1 - xc0 - 1.4, 4.4, 1, ep, creux)
        face(s, (xc1, -dn - ep), (xc0, -dn - ep), 0, 6.0, pierre, PIERRE, arcs=[(pc * 0 + (xc1 - xc0) / 2, xc1 - xc0 - 1.4, 4.4, 1)])
        face(s, (xc0, -dn - ep), (xc0, -dn - ep - pc), 0, 6.0, pierre)
        mur_a_baies(s, (xc0, -dn - ep - pc), (xc1, -dn - ep - pc), 6.0, pierre, [(xc1 - xc0) / 2], (2.0, 4.4, 0.8, 1), (0x3A8A5A,), 0.6, 24.0)
        face(s, (xc1, -dn - ep - pc), (xc1, -dn - ep), 0, 6.0, pierre)
        voute(s, xc0, xc1, -dn - ep - pc, -dn - ep, 3.9, 1.5, 0.4, enduit, nervure, 0.10, cle=nervure)
        # Le chœur : l'arc dans un mur d'un demi-mètre, le chevet à trois pans, sa demi-voûte.
        la, ha, ea = 2 * da - 0.7, 6.9, 0.5
        face(s, (L, -dn), (L, dn), 0, H, pierre, PIERRE, arcs=[(dn, la, ha, 2)], profil=cintre_de_bois(2 * dn, H, fl))
        passage(s, (L, -dn), (L, dn), dn, la, ha, 2, ea, creux)
        face(s, (L + ea, da), (L + ea, -da), 0, 8.2, pierre, PIERRE, arcs=[(da, la, ha, 2)])
        for c in (-1, 1):
            s.solide((L + ea / 2, 4.1, c * (da - 0.175)), (ea, 8.2, 0.35))
        chevet(s, tour_du_chevet, 8.2, pierre, (2.6, 6.4, 1.3, 1), (0x2A50B0, 0xB8283A, 0xE09A2A), 0.5, 60.0)
        demi_voute(s, L, 0, prof, da, 5.6, 2.4, enduit, nervure, 3, entree=False)
    return contour


CARTELS_ERIGNE = [
    (3.6, -0.35, 0.0, "Église Saint-Pierre", "Bâtie aux XVe et XVIe siècles.\nLe clocher n'est pas au bout :\nil est planté sur le côté."),
    (1.3, 2.7, math.pi / 2, "Érigné", "Une paroisse, puis une commune\nsupprimée dès 1793. Depuis 1953,\non dit Mûrs-Érigné."),
    (18.6, -3.4, -math.pi / 2, "Saint Pierre", "Il tient la clef du paradis.\nIl ne la prête pas.\nOn a demandé."),
    (13.5, -8.7, 0.0, "La cloche", "La corde descend du clocher.\nLe sonneur est parti déjeuner.\nIl y a longtemps."),
    (6.9, 0.0, -math.pi / 2, "La barque", "Un ex-voto de marinier.\nElle pend là depuis toujours.\nEnfin, depuis mardi."),
]


def erigne(s):
    eglise_erigne(s)
    dn, L, xp, zoff = 4.65, 21.0, 5.0, 0.4
    porte_chateau(s, zoff + xp, 3.0, 2.0)
    with s.ici((dn, 0, zoff), -math.pi / 2):
        # Les bancs regardent le chevet ; on a laissé libre le passage devant la porte.
        for c in (-1, 1):
            rang_de_bancs(s, 8.0, 1.5, 7, c * 2.3, 2.8)
        bateau_pendu(s, 12.0, 5.7, 0.0, 0.0, 1.5, 10.4)
        for x in (6.3, 14.7):
            lustre_couronne(s, x, 5.4, 0, 7.7, 0.8, 8, 5.0, FER, METAL, perso=0.6)
        # Saint Pierre et sa clef, contre l'épaule du chœur ; une sainte en face.
        socle(s, 20.2, -4.1, 0.8, 1.2, 0.8, 0xD8CFBC)
        statue(s, 20.2, -4.1, -math.pi / 2, 1.05, 1.2, 0xC9B89A, "montre", "clef", None)
        socle(s, 20.2, 4.1, 0.8, 1.2, 0.8, 0xD8CFBC)
        statue(s, 20.2, 4.1, -math.pi / 2, 1.0, 1.2, 0xD8C8A8, "prie", None, "voile")
        for c in (-1, 1):
            cierge(s, 19.5, c * 4.1, 0.0, 1.0, 5.0, perso=0.4)
        # Le chœur : un degré, l'autel, la croix.
        s.boite((22.6, 0.09, 0), (3.2, 0.18, 6.4), 0xD2C7B0, style=DALLES, biseau=0.03, solide=True)
        autel(s, 22.6, 0, 2.2, 1.05, 0.9, 0.18, 0x9A2636)
        for c in (-1, 1):
            cierge(s, 22.2, c * 1.7, 0.18, 1.2, 8.0, perso=0.5)
        croix(s, 22.8, 1.30, 0, 0.8)
        s.lampe((21.6, 4.6, 0), 14.0, 0xFFD9A0, 0.15, perso=0.3)
        # La chapelle du clocher : les fonts, la corde de la cloche ; la porte de la sacristie, fermée.
        fonts(s, 11.0, -dn - 1.6 - 2.6)
        corde_de_cloche(s, 12.9, -dn - 1.6 - 1.4, 5.3)
        s.lampe((11.9, 3.2, -dn - 1.6 - 2.0), 9.0, 0xFFC98A, 0.12, perso=0.3)
        porte_close(s, 14.6, dn - 0.06, math.pi)
        # Au fond de la nef : un confessionnal, un tronc.
        with s.ici((1.0, 0, -2.6), math.pi / 2):
            s.boite((0, 1.25, 0), (2.4, 2.5, 1.1), 0x5A3A26, style=BOIS)
            s.boite((0, 2.62, 0.05), (2.6, 0.24, 1.2), 0x4A2E1E, style=BOIS)
            for dx in (-0.8, 0.0, 0.8):
                s.boite((dx, 1.15, 0.56), (0.66, 1.9, 0.03), 0x6E2B33 if dx else 0x4A2E1E, style=VELOURS if dx else BOIS)
            s.solide((0, 1.3, 0), (2.6, 2.6, 1.2))
        for x, z, a, titre, texte in CARTELS_ERIGNE:
            cartel(s, x, z, a, titre, texte)


# --- L'église Saint-Venant de Mûrs ---------------------------------------------------------------------------------------------------

def chaise_curiale(s, x, z, angle=0.0, bois=0x5E3A26):
    """Un fauteuil de chœur : le siège, les accoudoirs, un haut dossier à fronton."""
    with s.ici((x, 0, z), angle):
        s.boite((0, 0.46, 0), (0.62, 0.07, 0.52), clair(bois, 0.05), style=BOIS)
        s.boite((0, 0.23, 0), (0.58, 0.44, 0.46), fonce(bois, 0.1), style=BOIS)
        s.boite((0, 1.0, -0.25), (0.62, 1.08, 0.06), bois, style=BOIS)
        s.extruder([(-0.33, 0.0), (0.33, 0.0), (0.0, 0.26)], (0, 1.54, -0.28), (1, 0, 0), HAUT, 0.06, clair(bois, 0.08), BOIS, dos=True, carte=False)
        for c in (-1, 1):
            s.boite((c * 0.31, 0.60, -0.02), (0.06, 0.30, 0.50), bois, style=BOIS)
            s.boite((c * 0.31, 0.77, 0.0), (0.09, 0.05, 0.56), clair(bois, 0.08), style=BOIS)
        s.coussin((0, 0.52, 0.0), (0.50, 0.07, 0.42), 0x7E2B33, 0.0, VELOURS, 5.0, 10, 5)
        s.solide((0, 0.8, -0.05), (0.7, 1.6, 0.6))


def cadre_vide(s, a, b, m, bas, large, haut):
    """Un cadre doré sans son tableau, à droite de a → b : il reste le mur, un peu plus clair, et le clou."""
    with repere_mur(s, a, b):
        depuis = len(s.lots)
        s.poly([(m - large / 2, bas), (m + large / 2, bas), (m + large / 2, bas + haut), (m - large / 2, bas + haut)], (0, 0, 0.010), (1, 0, 0), HAUT, 0xF7F1E2, UNI, carte=False)
        s.colle(depuis)
        s.cadre((m - large / 2, bas, 0.02), (large, 0, 0), (0, haut, 0), 0.09, OR_ANCIEN, 0.05, OR)
        s.boule((m, bas + haut + 0.16, 0.02), 0.022, 0x3A3C46, 6, 4, METAL)


def eglise_venant(s):
    """D'après le relevé de l'IGN (40 m sur 19 ; nef haute de 16 m au faîte entre deux bas-côtés de 8 m, des contreforts
    tous les 4,4 m, un clocher-porche de 37 m au milieu de la façade, un chevet à pans) : on entre sous le clocher ; une nef
    de six travées sur piles, deux bas-côtés, le chœur à cinq pans. Néogothique, 1863. Le dedans est supposé."""
    oz = 8.4
    T, x0, x1 = 4.4, 5.6, 32.0                                          # une travée, le début et la fin de la nef
    dn, e, db = 3.8, 0.7, 8.05                                          # l'axe des piles, leur épaisseur, le mur des bas-côtés
    dp, pp = 1.8, 1.5                                                   # le porche : sa demi-largeur, celle de son arc
    da, prof = 4.15, 6.2
    tour_du_chevet = pans(x1, -da, da, prof, 5)
    contour = [(0.7, -db), (x1, -db)] + tour_du_chevet + [(x1, db), (0.7, db), (0.7, da), (x0, da), (x0, pp), (x0 - 0.6, pp), (x0 - 0.6, dp), (0, dp), (0, -dp),
                                                         (x0 - 0.6, -dp), (x0 - 0.6, -pp), (x0, -pp), (x0, -da), (0.7, -da)]
    pierre, enduit, creux, nervure = 0xEDE4D0, 0xF4EDDC, 0xDDD2BA, 0xD9C9A8
    teintes = (0x2A50B0, 0xB8283A, 0xE09A2A, 0x3A8A5A)
    Hn, yn, fn = 11.8, 8.4, 3.2                                         # la nef : ses murs, la naissance et la flèche des voûtes
    Hb, yb, fb = 6.6, 4.3, 1.9                                          # les bas-côtés
    ya = 6.0                                                            # le haut des arcades, sous la voûte des bas-côtés
    with s.ici((0, 0, oz)):
        sol_et_tour(s, contour, 13.0, 0xCFC4AE, DALLES, (0.0, oz))
        s.fiche.update(milieu=oz, soleil=[0.25, -0.72, -0.64])
        s.soleil((0.25, -0.72, -0.64), 7.0, 0xFFF0D4, angle=0.010)
        # Le porche sous le clocher, et l'arc qui ouvre sur la nef.
        face(s, (0, dp), (0, -dp), 0, 5.2, pierre)
        face(s, (0, -dp), (x0 - 0.6, -dp), 0, 5.2, pierre)
        face(s, (x0 - 0.6, dp), (0, dp), 0, 5.2, pierre)
        face(s, (x0 - 0.6, -dp), (x0 - 0.6, dp), 0, 5.2, pierre, arcs=[(dp, 2 * pp, 4.4, 1)])
        passage(s, (x0 - 0.6, -dp), (x0 - 0.6, dp), dp, 2 * pp, 4.4, 1, 0.6, creux)
        voute(s, 0, x0 - 0.6, -dp, dp, 3.6, 1.2, 0.3, enduit, nervure, 0.09, cle=nervure)
        # La nef : son mur de l'ouest et sa rose, les deux files d'arcades, les fenêtres hautes, six voûtes.
        face(s, (x0, dn - e / 2), (x0, -dn + e / 2), 0, Hn, pierre, PIERRE, arcs=[(dn - e / 2, 2 * pp, 4.4, 1)])
        with repere_mur(s, (x0, dn - e / 2), (x0, -dn + e / 2)):
            rosace(s, dn - e / 2, 8.2, 1.5, 0xE09A2A)
        centres = [T * (k + 0.5) for k in range(6)]
        for c in (-1, 1):
            a, b = ((x0, c * dn), (x1, c * dn)) if c < 0 else ((x1, c * dn), (x0, c * dn))
            mur_epais(s, a, b, e, Hn, pierre, PIERRE, [(m, T - e, ya, 1) for m in centres], [(m, 8.6, 10.4, 1.0, 1) for m in centres], y1b=Hb, dedans=creux)
            a2, b2, _, dd = _long(a, b)
            n = np.array([-dd[1], dd[0]])
            for k, m in enumerate(centres):
                vitre_haute(s, a2 + n * e / 2, b2 + n * e / 2, m, 8.6, 10.4, 1.0, 1, e / 2, ciel=26.0 if c < 0 else 40.0, decale=0.31 * k)
            for k in range(7):
                x = x0 + T * k
                s.boite((min(max(x, x0 + e / 2), x1 - e / 2), ya - 0.866 * (T - e) + 0.02, c * dn), (e + 0.16, 0.22, e + 0.16), nervure, style=PIERRE)
        for k in range(6):
            voute(s, x0 + T * k, x0 + T * (k + 1), -dn + e / 2, dn - e / 2, yn, fn, 0.6, enduit, nervure, 0.12)
        # Les bas-côtés : sept travées, une lancette par travée, le bout fermé à l'est comme à l'ouest.
        for c in (-1, 1):
            if c < 0:
                long_, bout_o, cote_tour, bout_e = ((0.7, -db), (x1, -db)), ((0.7, -da), (0.7, -db)), ((x0, -da), (0.7, -da)), ((x1, -db), (x1, -da))
            else:
                long_, bout_o, cote_tour, bout_e = ((x1, db), (0.7, db)), ((0.7, db), (0.7, da)), ((0.7, da), (x0, da)), ((x1, da), (x1, db))
            ms = [x0 - 2.45 - 0.7] + [x0 - 0.7 + m for m in centres]
            ms = ms if c < 0 else [x1 - 0.7 - m for m in ms][::-1]
            mur_a_baies(s, *long_, Hb, pierre, ms, (2.0, 5.0, 1.1, 1), teintes, 0.5, 30.0 if c < 0 else 54.0, decale=c + 1)
            face(s, *bout_o, 0, Hb, pierre)
            face(s, *cote_tour, 0, Hb, pierre)
            face(s, *bout_e, 0, Hb, pierre)
            z0, z1 = (-db, -dn - e / 2) if c < 0 else (dn + e / 2, db)
            voute(s, 0.7, x0, z0, z1, yb, fb, 0.4, enduit, nervure, 0.10, cle=nervure)
            for k in range(6):
                voute(s, x0 + T * k, x0 + T * (k + 1), z0, z1, yb, fb, 0.4, enduit, nervure, 0.10, cle=nervure)
        # Le chœur : cinq pans, cinq lancettes, la demi-voûte.
        chevet(s, tour_du_chevet, Hn, pierre, (3.2, 9.2, 1.2, 1), teintes, 0.5, 60.0)
        demi_voute(s, x1, 0, prof, da, yn, fn, enduit, nervure, 5)
    return contour


CARTELS_VENANT = [
    (7.0, 2.4, -math.pi / 2, "Église Saint-Venant", "Néogothique, bâtie en 1863.\nDu gothique d'après le gothique :\npareil, mais avec des plans."),
    (2.2, -1.3, 0.0, "Le clocher-porche", "On entre par dessous.\nLa porte sonne creux :\nc'est le clocher qui écoute."),
    (10.0, 6.9, math.pi, "Les tableaux", "Deux toiles du XVIIIe siècle\nétaient accrochées ici. Elles\nsont parties vivre à la mairie."),
    (2.9, 5.95, math.pi / 2, "Les miséricordes", "Trois, du XIXe siècle, à fleurs,\nsous les sièges. On s'y appuie\ndebout en ayant l'air assis."),
    (28.7, -4.9, -math.pi / 2, "Saint Venant", "Le patron de la maison.\nIl veille sur Mûrs\ndu haut de son socle."),
]


def venant(s):
    eglise_venant(s)
    oz, T, x0, x1, dn, db, da = 8.4, 4.4, 5.6, 32.0, 3.8, 8.05, 4.15
    with s.ici((0, 0, oz)):
        porte_chateau(s, 0.0, 3.0, 2.0)
        s.lampe((2.5, 3.4, 0), 8.0, 0xFFC98A, 0.12, perso=0.3)
        # La nef : les bancs, trois lustres.
        for c in (-1, 1):
            rang_de_bancs(s, 9.6, 1.5, 13, c * 2.05, 2.3)
        for x in (x0 + 1.5 * T, x0 + 3.5 * T, x0 + 5.5 * T):
            lustre_couronne(s, x, 7.4, 0, 12.2, 0.9, 10, 6.0, OR_ANCIEN, OR, perso=0.6)
        # Au fond, à droite de l'entrée : deux chaises curiales et une stalle ; à gauche : les fonts.
        chaise_curiale(s, 1.05, 4.75, math.pi / 2)
        chaise_curiale(s, 1.05, 5.55, math.pi / 2)
        with s.ici((1.3, 0, 6.95), math.pi / 2):
            rang_de_stalles(s, 0, 0, 1.1, 1.0, 1, releves=(0,))
        fonts(s, 3.0, -6.1)
        # Dans le bas-côté de droite : les deux cadres vides ; dans celui de gauche : un confessionnal.
        cadre_vide(s, (x1, db), (0.7, db), x1 - 9.3, 2.0, 0.83, 1.0)
        cadre_vide(s, (x1, db), (0.7, db), x1 - 10.7, 2.1, 0.59, 0.74)
        with s.ici((x0 + 2.0 * T, 0, -db + 0.62)):
            s.boite((0, 1.25, 0), (2.4, 2.5, 1.1), 0x5A3A26, style=BOIS)
            s.boite((0, 2.62, 0.05), (2.6, 0.24, 1.2), 0x4A2E1E, style=BOIS)
            for dx in (-0.8, 0.0, 0.8):
                s.boite((dx, 1.15, 0.56), (0.66, 1.9, 0.03), 0x6E2B33 if dx else 0x4A2E1E, style=VELOURS if dx else BOIS)
            s.solide((0, 1.3, 0), (2.6, 2.6, 1.2))
        # Au bout des bas-côtés : deux autels, la Vierge d'un côté, saint Venant de l'autre.
        for c, geste, tient, coiffe, coul in ((-1, "porte", "livre", None, 0xC9B89A), (1, "porte", None, "couronne", 0xEFE6D2)):
            z = c * (dn + db) / 2
            autel(s, x1 - 1.9, z, 2.0, 1.0, 0.8, 0.0, 0x35466E if c < 0 else 0x9A2636)
            socle(s, x1 - 0.6, z, 0.7, 1.7, 0.7, 0xD8CFBC)
            statue(s, x1 - 0.6, z, -math.pi / 2, 1.0, 1.7, coul, geste, tient, coiffe, solide=False)
            for dz in (-0.75, 0.75):
                cierge(s, x1 - 1.9, z + dz, 1.05, 0.5, 5.0, perso=0.4)
            for k in range(6):
                s.lampe((x0 + T * (k + 0.5), 3.6, c * 6.0), 9.0, 0xFFC98A, 0.12, perso=0.3 if k in (1, 4) else 0.0)
        # Le chœur : le degré, l'autel, la croix.
        s.boite((x1 + 2.6, 0.09, 0), (6.4, 0.18, 8.0), 0xD9CFB8, style=DALLES, biseau=0.03, solide=True)
        autel(s, x1 + 2.6, 0, 2.6, 1.05, 1.0, 0.18, 0x9A2636)
        for c in (-1, 1):
            cierge(s, x1 + 2.2, c * 1.9, 0.18, 1.3, 9.0, perso=0.5)
        croix(s, x1 + 2.8, 1.30, 0, 0.9)
        lustre_couronne(s, x1 + 1.0, 7.0, 0, 11.4, 0.8, 8, 5.0, OR_ANCIEN, OR, perso=0.6)
        for x, z, a, titre, texte in CARTELS_VENANT:
            cartel(s, x, z, a, titre, texte)
