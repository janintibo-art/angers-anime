"""Le manoir de Belligan, à l'ouest d'Angers, vu du dedans (voir salles.py), et ce qui sert aussi aux deux autres maisons du roi
René : l'église de la Baumette (baumette.py) et le cellier de Chanzé (chanze.py). Dehors, leurs murs sont bâtis par
outils/monuments_ouest.py et sculptés par demeures.gd.

Belligan suit le plan et les coupes de l'Inventaire : deux salles par étage, une cheminée à chaque pignon, des croisées à
coussièges, la cage ronde de l'escalier à vis. Ce qu'on y expose est inventé (outils/monuments/SOURCES.md).
Repère d'une salle : la porte est sur le mur x = 0, on entre vers +x ; +z est à main droite.
"""
import math

import numpy as np

from demeures import assiette
from logis import jambon, tonneau, tresse
from monuments import *  # noqa: F401,F403
from monuments import _long, _unit
from monuments_palais import cage_de_verre, enseigne, garde_corps, plafond_plat, sol_plat, table_servie, torche, trone
from monuments_sud import corde_de_cloche, lutrin, passage, porte_close, rang_de_stalles, retable

SCHISTE, CHAUX, CHENE_VIEUX = 0x8E8478, 0xEFE6D4, 0x5A3E28


# --- Ce qui sert aux trois ------------------------------------------------------------------------------------------------------

def coussiege(s, a, b, m, bas, haut, large, y=0.0, prof=0.62, coul=TUFFEAU, ciel=60.0, decale=0.0):
    """Une croisée à coussièges dans l'épaisseur du mur a → b, à l'étage `y` : deux bancs de pierre face à face, l'allège, la croix de
    pierre, de petits carreaux en losange. Le pan de mur doit y laisser un vide : voir `vide_de_coussiege`."""
    large_, haut_ = large + 0.40, haut + 0.14
    with repere_mur(s, a, b), s.ici((m, y, 0)):
        g, d = -large_ / 2, large_ / 2
        s.rect((g, 0, 0), (0, 0, -prof), (0, haut_, 0), coul, PIERRE)
        s.rect((d, 0, -prof), (0, 0, prof), (0, haut_, 0), coul, PIERRE)
        s.rect((g, haut_, -prof), (large_, 0, 0), (0, 0, prof), fonce(coul, 0.06), PIERRE)
        s.rect((g, 0.004, -prof), (0, 0, prof + 0.02), (large_, 0, 0), fonce(coul, 0.12), DALLES)  # deux centimètres sur le sol : pas de fente
        s.poly([(g, 0), (d, 0), (d, haut_), (g, haut_)], (0, 0, -prof), (1, 0, 0), HAUT, coul, PIERRE, [baie_contour(0, bas, haut, large, 0)])
        with s.ici((0, 0, -prof)):
            fenetre(s, 0, bas, haut, large, 0, 0.16, 0x4A4650, coul, (4, 6), appui=False, ciel=ciel, decale=decale)
            traverse = bas + (haut - bas) * 0.62
            s.boite((0, (bas + haut) / 2, -0.06), (0.13, haut - bas, 0.14), clair(coul, 0.05), style=PIERRE)
            s.boite((0, traverse, -0.06), (large, 0.13, 0.14), clair(coul, 0.05), style=PIERRE)
        for c in (-1, 1):
            s.boite((c * (large_ / 2 - 0.17), 0.23, -prof / 2), (0.34, 0.46, prof), clair(coul, 0.04), style=PIERRE, biseau=0.02)


def vide_de_coussiege(m, haut, large, y=0.0):
    """L'ouverture à laisser dans le pan de mur (la liste `arcs` de face)."""
    return (m, large + 0.40, y + haut + 0.14, 0)


def dalle_solide(s, x0, x1, z0, z1, y, epais=0.40):
    s.solide(((x0 + x1) / 2, y - epais / 2, (z0 + z1) / 2), (x1 - x0, epais, z1 - z0))


def plein(s, x0, x1, z0, z1, y0, y1):
    """Une boîte solide que l'on ne voit pas."""
    if y1 - y0 > 0.02:
        s.solide(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (x1 - x0, y1 - y0, z1 - z0))


def sous_rampant(s, bas, haut, large, recul=0.42):
    """Ce qui arrête la tête et la caméra sous un toit en pente : une planche posée sur le rampant, de `bas` à `haut`."""
    a, b = np.array(bas, float), np.array(haut, float)
    d = (b - a) / np.linalg.norm(b - a)
    n = np.cross(d, np.cross(HAUT, d))
    n = n / np.linalg.norm(n)
    n = n if n[1] > 0 else -n
    s.rampe(a + n * recul, b + n * recul, large)


def chevron(s, a, b, n, large, epais, coul):
    """Un chevron plaqué sous un rampant, de a à b ; `n` : vers la pièce. Il a des sommets loin de ses bouts, qui sont cachés et donc noirs."""
    d = _unit(b - a)
    c = np.cross(d, n)
    pas = [0.0, 0.12, 0.5, 0.88, 1.0]
    for u0, u1, v0, v1 in ((-1, 1, 1, 1), (1, 1, 1, 0), (-1, -1, 0, 1)):
        s.nappe(lambda i, j: a + (b - a) * pas[int(round(i * 4))] + c * (u0 + (u1 - u0) * j) * large / 2 + n * (v0 + (v1 - v0) * j) * epais, 4, 1, coul, BOIS, carte=False, envers=True)


# --- L'escalier à vis -------------------------------------------------------------------------------------------------------------

def tour_de_vis(cx, cz, r, demi, nb=16):
    """Le tour d'une cage ronde dans le plan, de part et d'autre de sa porte (tournée vers -x, large de 2 x `demi`)."""
    a = math.asin(demi / r)
    return [(cx + r * math.cos(t), cz + r * math.sin(t)) for t in np.linspace(math.pi + a, 3 * math.pi - a, nb + 1)]


def marches_a_vis(s, cx, cz, r0, r1, a0, a1, y0, y1, nb, coul=0xCFC4AE):
    """Une révolution de marches de pierre portant sur un noyau : le dessus, la contremarche, le dessous qui tourne, et la rampe solide."""
    h, da = (y1 - y0) / nb, (a1 - a0) / nb

    def p(r, t, y):
        return np.array([cx + r * math.cos(t), y, cz + r * math.sin(t)])
    for k in range(nb):
        t0, t1, y = a0 + k * da, a0 + (k + 1) * da, y0 + (k + 1) * h
        tc = (t0 + t1) / 2
        t_ = t0 - 0.045                                      # le nez de la marche avance un peu
        dessus = [p(r0, t_, y), p(r0, t1, y), p(r1, t1, y), p(r1, tc, y), p(r1, t_, y)]
        plan(s, dessus, clair(coul, 0.03 * (k % 3)), PIERRE, vers=p((r0 + r1) / 2, tc, y + 1.0))
        plan(s, [p(r0, t_, y - h - 0.02), p(r1, t_, y - h - 0.02), p(r1, t_, y), p(r0, t_, y)], fonce(coul, 0.10), PIERRE, vers=p((r0 + r1) / 2, t_ - 0.3, y - h / 2))
    s.nappe(lambda u, v: p(r0 + (r1 - r0) * v, a0 + (a1 - a0) * u, y0 + (y1 - y0) * u - 0.20 + 0.0 * v), nb * 2, 3, fonce(coul, 0.05), PIERRE, carte=True, envers=True)
    s.vis(cx, cz, 0.42, r1 + 0.1, a0, a1, y0, y1)


def palier_a_vis(s, cx, cz, r0, r1, a0, a1, y, epais=0.26, coul=0xC9BDA6, solide=True):
    """Le repos plat devant une porte, entre deux révolutions."""
    arc = [(cx + r1 * math.cos(t), cz + r1 * math.sin(t)) for t in np.linspace(a0, a1, 7)]
    pied = [(cx + r0 * math.cos(t), cz + r0 * math.sin(t)) for t in np.linspace(a1, a0, 4)]
    sol_plat(s, arc + pied, y, coul, DALLES)
    plafond_plat(s, arc + pied, y - epais, fonce(coul, 0.08), PIERRE)
    for t, sens in ((a0, -1), (a1, 1)):
        q0, q1 = (cx + r0 * math.cos(t), cz + r0 * math.sin(t)), (cx + r1 * math.cos(t), cz + r1 * math.sin(t))
        loin = (cx + math.cos(t + sens * 0.4), y - epais / 2, cz + math.sin(t + sens * 0.4))
        plan(s, [(q0[0], y - epais, q0[1]), (q1[0], y - epais, q1[1]), (q1[0], y, q1[1]), (q0[0], y, q0[1])], coul, PIERRE, vers=loin)
    if solide:
        s.vis(cx, cz, 0.42, r1 + 0.1, a0, a1, y, y)


# --- Le manoir de Belligan ----------------------------------------------------------------------------------------------------------

OZ = 10.0
B1, B2 = 4.1, 8.2                       # le premier étage, les galetas
BL, BS, BN = 7.6, -8.85, 7.6            # la profondeur ; le pignon du sud, celui du nord
CLOISON = (-2.95, -2.70)
VIS, RVIS, DEMI = (9.95, -0.45), 1.95, 0.525       # la cage de l'escalier et sa porte
JAMBETTE, PENTE_B, PLAT = 0.75, 1.47, 3.45         # le bas des galetas, la pente du toit, leur plafond
EST = (4.65, -4.40)
OUEST = (4.65, -5.64)


def manoir_belligan(s):
    """D'après le plan et les coupes de l'Inventaire (17,3 points au mètre) : 7,6 m sur 16,45 dans œuvre ; une cloison au tiers ; la vis
    de 1,95 m de rayon ; des étages de 4,1 m."""
    enduit, bois = CHAUX, CHENE_VIEUX
    porte = 2.10
    cage = tour_de_vis(*VIS, RVIS, DEMI)
    contour = [(0, BS), (BL, BS), (BL, VIS[1] - DEMI)] + cage + [(BL, VIS[1] + DEMI), (BL, BN), (0, BN)]
    xc = cage[0][0]                                            # là où la porte de la vis perce la cage
    faite = B2 + JAMBETTE + PENTE_B * BL / 2
    xp = (PLAT - JAMBETTE) / PENTE_B                           # le plafond plat des galetas commence à cette distance du mur
    a_l_est, a_l_ouest = lambda z: BN - z, lambda z: z - BS    # le milieu d'une fenêtre, compté depuis le début de son pan
    s.fiche["contour"] = [[round(float(x), 3), round(float(z) + OZ, 3)] for x, z in contour]
    s.fiche.update(milieu=OZ, hauteur=round(faite + 0.2, 2), soleil=[-0.66, -0.52, 0.30])
    with s.ici((0, 0, OZ)):
        s.soleil((-0.66, -0.52, 0.30), 6.5, 0xFFDDA8, angle=0.012)

        # --- Les deux étages de salles, pareils : quatre murs, une cloison, quatre croisées ---------------------------------------
        for y0, y1, bas, haut in ((0.0, B1, 0.95, 3.05), (B1, B2, 0.90, 2.85)):
            h = y1 - 0.14
            est = [(z, 1.36 if y0 == 0 else 1.25) for z in EST] + ([(0.5, 1.15)] if y0 > 0 else [])
            arcs = [vide_de_coussiege(a_l_est(z), haut, l, y0) for z, l in est]
            face(s, (0, BN), (0, BS), y0, h, enduit, UNI, arcs=arcs)
            for k, (z, l) in enumerate(est):
                coussiege(s, (0, BN), (0, BS), a_l_est(z), bas, haut, l, y0, ciel=26.0, decale=0.3 * k)
            arcs = [vide_de_coussiege(a_l_ouest(z), haut, 1.50, y0) for z in OUEST] + [(a_l_ouest(VIS[1]), 2 * DEMI, y0 + porte, 0)]
            face(s, (BL, BS), (BL, BN), y0, h, enduit, UNI, arcs=arcs)
            for k, z in enumerate(OUEST):
                coussiege(s, (BL, BS), (BL, BN), a_l_ouest(z), bas, haut, 1.50, y0, ciel=70.0, decale=0.5 + 0.3 * k)
            face(s, (BL, BN), (0, BN), y0, h, enduit, UNI, trous=[(BL - 1.35, y0 + 1.5, y0 + 2.5, 0.62, 0)])
            with repere_mur(s, (BL, BN), (0, BN)):
                fenetre(s, BL - 1.35, y0 + 1.5, y0 + 2.5, 0.62, 0, 0.55, pierre=TUFFEAU, petits=(2, 3), plomb=True, ciel=14.0)
            face(s, (0, BS), (BL, BS), y0, h, enduit, UNI)
            mur_epais(s, (0, sum(CLOISON) / 2), (BL, sum(CLOISON) / 2), 0.25, h, enduit, UNI, arcs=[(6.4, 1.15, y0 + porte, 0)], y0=y0, dedans=bois)
            plein(s, 5.825, 6.975, *CLOISON, y0 + porte, y1)
            for c in (-1, 1):                                  # l'huisserie de chêne de la cloison
                for z in CLOISON:
                    s.boite((6.4 + c * 0.63, y0 + porte / 2, z), (0.14, porte, 0.10), bois, style=BOIS)
                    if c > 0:
                        s.boite((6.4, y0 + porte + 0.08, z), (1.42, 0.17, 0.11), bois, style=BOIS)
            with s.ici((0, 0, BN), math.pi / 2):               # les poutres vont d'une façade à l'autre, les solives d'un pignon à l'autre
                plafond_a_solives(s, 0, BN - CLOISON[1], 0, BL, h, 3.4, bois)
            with s.ici((0, 0, CLOISON[0]), math.pi / 2):
                plafond_a_solives(s, 0, CLOISON[0] - BS, 0, BL, h, 3.9, bois, -1.5)
        for y, (c1, c2), (st1, st2) in ((0.0, (0xA8684E, 0xB0A392), (TOMETTES, DALLES)), (B1, (0xB07E60, 0x9A6A42), (TOMETTES, PARQUET))):
            sol_plat(s, [(0, CLOISON[1]), (BL, CLOISON[1]), (BL, BN), (0, BN)], y, c1, st1)
            sol_plat(s, [(0, BS), (BL, BS), (BL, CLOISON[0]), (0, CLOISON[0])], y, c2, st2)
            sol_plat(s, [(5.825, CLOISON[0]), (6.975, CLOISON[0]), (6.975, CLOISON[1]), (5.825, CLOISON[1])], y, fonce(c2, 0.08), st2)
            s.lots[-1]["est_sol"] = False
        for y in (B1, B2):
            dalle_solide(s, 0, BL, BS, BN, y)

        # --- La cage de la vis, du sol à son toit ---------------------------------------------------------------------------------
        a0, tour, repos = math.radians(210), math.tau, math.radians(60)
        toit, pierre = B2 + 2.7, 0xC6BAA2
        fentes = {3: ((1.9, 3.0), (6.0, 7.1), (10.0, 10.0)), 8: ((3.4, 4.5), (7.5, 8.6), None), 12: ((4.5, 5.6), (8.7, 9.8), None)}
        for k in range(16):
            baies = [(bas, haut) for bas, haut in [q for q in fentes.get(k, ()) if q] if haut - bas > 0.5]
            a, b = cage[k], cage[k + 1]
            m = _long(a, b)[2] / 2
            face(s, a, b, 0.0, toit, pierre, PIERRE, trous=[(m, bas, haut, 0.36, 0) for bas, haut in baies])
            with repere_mur(s, a, b):
                for bas, haut in baies:
                    fenetre(s, m, bas, haut, 0.36, 0, 0.42, pierre=pierre, petits=(1, 3), plomb=True, ciel=20.0, coul_ciel=0xFFEBCB if k == 8 else 0xCFE0FF)
        for y0, y1 in ((0.0, B1), (B1, B2), (B2, toit)):       # le linteau de chaque porte, des deux côtés du mur, et son épaisseur
            face(s, cage[-1], cage[0], y0, y1, pierre, PIERRE, arcs=[(DEMI, 2 * DEMI - 0.002, y0 + porte, 0)])
            if y0 < B2:
                with s.ici((0, y0, 0)):
                    passage(s, (xc, VIS[1] + DEMI), (xc, VIS[1] - DEMI), DEMI, 2 * DEMI, porte, 0, xc - BL, pierre)
                plein(s, BL, xc, VIS[1] - DEMI, VIS[1] + DEMI, y0 + porte, y1)
                if y0 > 0:
                    dalle_solide(s, BL - 0.1, xc + 0.15, VIS[1] - DEMI, VIS[1] + DEMI, y0)
                sol_plat(s, [(BL, VIS[1] - DEMI), (xc, VIS[1] - DEMI), (xc, VIS[1] + DEMI), (BL, VIS[1] + DEMI)], y0, 0xC9BDA6, DALLES)
                s.lots[-1]["est_sol"] = False
                for c in (-1, 1):                              # l'encadrement de tuffeau, côté salle
                    s.boite((BL - 0.03, y0 + porte / 2, VIS[1] + c * (DEMI + 0.13)), (0.08, porte, 0.26), TUFFEAU, style=PIERRE)
                s.boite((BL - 0.03, y0 + porte + 0.16, VIS[1]), (0.08, 0.32, 2 * DEMI + 0.52), TUFFEAU, style=PIERRE)
                s.boite((BL - 0.07, y0 + porte + 0.36, VIS[1]), (0.16, 0.09, 2 * DEMI + 0.70), clair(TUFFEAU, 0.06))
        sol_plat(s, [(xc, VIS[1] - DEMI)] + cage[1:-1] + [(xc, VIS[1] + DEMI)], 0.0, 0xC9BDA6, DALLES)
        for y0 in (0.0, B1):
            marches_a_vis(s, *VIS, 0.14, RVIS + 0.03, a0, a0 + tour - repos, y0, y0 + B1, 24, pierre)
        for y in (B1, B2):
            palier_a_vis(s, *VIS, 0.14, RVIS + 0.03, a0 - repos, a0, y)
        s.tour((VIS[0], 0, VIS[1]), [(0.24, 0.0), (0.24, 0.30), (0.17, 0.42), (0.155, 0.50), (0.155, toit - 1.25), (0.21, toit - 1.18), (0.18, toit - 1.05), (0.26, toit - 0.80), (0.0, toit - 0.78)], 0xD2C7B0, 14, PIERRE)
        for k in range(32):                                    # la moulure du noyau, qui tourne avec les marches
            t = a0 + (k / 31.0) * 2.0 * tour
            y = 0.42 + (k / 31.0) * (toit - 1.70)
            if k:
                s.tube([avant, (VIS[0] + 0.17 * math.cos(t), y, VIS[1] + 0.17 * math.sin(t))], 0.030, 0xDCD2BC, 5, UNI, bouts=False)
            avant = (VIS[0] + 0.17 * math.cos(t), y, VIS[1] + 0.17 * math.sin(t))
        s.colonne_solide(VIS[0], 0.0, VIS[1], 0.50, toit)
        # Le palmier de pierre : huit nervures partent du noyau et portent la voûte.
        clef = lambda r: toit - 0.90 + 1.05 * math.sin(math.pi / 2 * min(1.0, (r - 0.14) / (RVIS - 0.55)))
        s.nappe(lambda u, v: (VIS[0] + (0.14 + (RVIS - 0.10) * v) * math.cos(u * math.tau), clef(0.14 + (RVIS - 0.10) * v), VIS[1] + (0.14 + (RVIS - 0.10) * v) * math.sin(u * math.tau)), 24, 7, 0xE2D9C6, UNI, carte=True, envers=True)
        for k in range(8):
            t = math.tau * (k + 0.5) / 8
            s.tube([(VIS[0] + r * math.cos(t), clef(r) - 0.05, VIS[1] + r * math.sin(t)) for r in np.linspace(0.16, RVIS, 9)], [0.075] + [0.06] * 8, 0xD2C7B0, 6, UNI, bouts=False)
        plein(s, VIS[0] - RVIS, VIS[0] + RVIS, VIS[1] - RVIS, VIS[1] + RVIS, toit + 0.05, toit + 0.5)
        # En haut, la rampe qui ferme le trou de la vis.
        c, d = math.cos(a0), math.sin(a0)
        garde_corps(s, [(VIS[0] + 0.20 * c, VIS[1] + 0.20 * d), (VIS[0] + RVIS * c, VIS[1] + RVIS * d)], B2, 0x6A4630, 0.95, bois=True)

        # --- Les galetas : un seul grenier sous le toit, entre ses chevrons ------------------------------------------------------------
        plancher, platre = 0x9A7650, 0xEDE3CF
        sol_plat(s, [(0, BS), (BL, BS), (BL, BN), (0, BN)], B2, plancher, PARQUET)
        lucarnes = {0: (3.0, -3.0), 1: OUEST}
        ha, large = 2.45, 1.50                                 # le plafond des lucarnes, leur largeur
        xa = (ha - JAMBETTE) / PENTE_B
        long = math.hypot(xp, PLAT - JAMBETTE)
        for cote in (0, 1):
            sens = 1 if cote == 0 else -1
            mur = 0.0 if cote == 0 else BL
            zs = lucarnes[cote]
            a, b = ((0, BN), (0, BS)) if cote == 0 else ((BL, BS), (BL, BN))
            place = a_l_est if cote == 0 else a_l_ouest
            vides = [(place(z), large, ha) for z in zs] + ([(place(VIS[1]), 2 * DEMI, porte)] if cote else [])
            # La jambette ne s'ouvre que pour la porte de la vis.
            face(s, a, b, B2, B2 + JAMBETTE, platre, UNI, arcs=[(place(VIS[1]), 2 * DEMI, B2 + JAMBETTE - 0.001, 0)] if cote else [])
            # Le rampant, percé de ses lucarnes : dans son plan, u court le long du mur, v monte vers le faîte.
            u = np.array([0, 0, -1.0 if cote == 0 else 1.0])
            v = np.array([sens * xp, PLAT - JAMBETTE, 0.0]) / long
            bord, trous = [(0.0, 0.0)], []
            for m, l, h in sorted(vides):
                t = (h - JAMBETTE) / (PLAT - JAMBETTE) * long
                bord += [(m - l / 2, 0.0), (m - l / 2, t), (m + l / 2, t), (m + l / 2, 0.0)]
            bord += [(BN - BS, 0.0), (BN - BS, long), (0.0, long)]
            s.poly(bord, (mur, B2 + JAMBETTE, BN if cote == 0 else BS), u, v, platre, UNI)
            nb = 26
            for k in range(nb + 1):                            # les chevrons, sauf devant les lucarnes
                m = (BN - BS) * k / nb
                bas = max([(h - JAMBETTE) / (PLAT - JAMBETTE) * long + 0.05 for q, l, h in vides if abs(m - q) < l / 2 + 0.02] + [0.0])
                z = BN - m if cote == 0 else BS + m
                z = min(max(z, BS + 0.06), BN - 0.06)
                p0, p1 = np.array([mur, B2 + JAMBETTE, z]) + v * bas, np.array([mur, B2 + JAMBETTE, z]) + v * long
                n = np.array([sens * (PLAT - JAMBETTE), -xp, 0.0]) / long
                chevron(s, p0, p1, n, 0.11, 0.10, bois)
            for z0, z1 in ((BS, VIS[1] - DEMI), (VIS[1] + DEMI, BN)) if cote else ((BS, BN),):              # la sablière
                s.boite((mur + sens * 0.06, B2 + JAMBETTE, (z0 + z1) / 2), (0.14, 0.16, z1 - z0), bois, style=BOIS, biseau=0.01)
            with s.ici((0, B2, 0)):
                for m, l, h in vides:
                    fond = 0.55 if l > 1.2 else xc - BL        # une lucarne et sa vitre, ou le passage vers la vis
                    pied = JAMBETTE if l > 1.2 else 0.0
                    with repere_mur(s, a, b), s.ici((m, 0, 0)):
                        xh = (h - JAMBETTE) / PENTE_B          # où le plafond de la lucarne rejoint le rampant
                        for c in (-1, 1):
                            joue = [(-fond, pied), (0.0, pied), (0.0, JAMBETTE), (xh, h), (-fond, h)] if pied == 0.0 else [(-fond, pied), (0.0, pied), (xh, h), (-fond, h)]
                            pts = [(c * l / 2, y, z) for z, y in joue]
                            plan(s, pts, platre, UNI, vers=(0, h * 0.6, -fond * 0.3))
                        plan(s, [(-l / 2, h, -fond), (l / 2, h, -fond), (l / 2, h, xh), (-l / 2, h, xh)], platre, UNI, vers=(0, 0, 0))
                        s.boite((0, h, xh + 0.02), (l + 0.2, 0.16, 0.12), bois, style=BOIS)
                        for c in (-1, 1):
                            q0, q1 = np.array([c * (l / 2 + 0.05), JAMBETTE, 0.03]), np.array([c * (l / 2 + 0.05), h, xh + 0.03])
                            s.tube([q0, q1], 0.055, bois, 4, BOIS, bouts=False)
                        if l > 1.2:
                            plan(s, [(-l / 2, pied, -fond), (l / 2, pied, -fond), (l / 2, pied, 0.0), (-l / 2, pied, 0.0)], TUFFEAU, PIERRE, vers=(0, 9, 0))
                            s.poly([(-l / 2, pied), (l / 2, pied), (l / 2, h), (-l / 2, h)], (0, 0, -fond), (1, 0, 0), HAUT, TUFFEAU, PIERRE, [baie_contour(0, pied + 0.12, h - 0.12, l - 0.24, 0)])
                            with s.ici((0, 0, -fond)):
                                fenetre(s, 0, pied + 0.12, h - 0.12, l - 0.24, 0, 0.14, 0x4A4650, TUFFEAU, (4, 6), appui=False, ciel=44.0 if cote else 22.0, decale=0.37 * m)
                                s.boite((0, (pied + h) / 2, -0.05), (0.11, h - pied - 0.24, 0.12), TUFFEAU, style=PIERRE)
                                s.boite((0, pied + (h - pied) * 0.60, -0.05), (l - 0.24, 0.11, 0.12), TUFFEAU, style=PIERRE)
            m0 = np.array([mur, B2 + JAMBETTE, 0.0])
            bords = sorted([(z - large / 2, z + large / 2) for z in zs] + ([(VIS[1] - DEMI, VIS[1] + DEMI)] if cote else []))
            z = BS
            for z0, z1 in bords + [(BN, BN)]:                  # le rampant solide, entre ses lucarnes
                if z0 - z > 0.05:
                    sous_rampant(s, m0 - v * 0.5 + [0, 0, (z + z0) / 2], m0 + v * (long + 0.4) + [0, 0, (z + z0) / 2], z0 - z)
                z = z1
            for z0, z1 in bords:
                t = (ha if z1 - z0 > 1.2 else porte) - JAMBETTE
                q = m0 + v * (t / (PLAT - JAMBETTE) * long) + [0, 0, (z0 + z1) / 2]
                sous_rampant(s, q, m0 + v * (long + 0.4) + [0, 0, (z0 + z1) / 2], z1 - z0)
                if z1 - z0 > 1.2:
                    plein(s, *sorted((mur - sens * 0.2, mur + sens * 0.03)), z0, z1, B2, B2 + ha)
        sol_plat(s, [(BL, VIS[1] - DEMI), (xc, VIS[1] - DEMI), (xc, VIS[1] + DEMI), (BL, VIS[1] + DEMI)], B2, 0xC9BDA6, DALLES)
        s.lots[-1]["est_sol"] = False
        dalle_solide(s, BL - 0.1, xc + 0.15, VIS[1] - DEMI, VIS[1] + DEMI, B2)
        plein(s, BL - 0.9, xc, VIS[1] - DEMI, VIS[1] + DEMI, B2 + porte, B2 + porte + 0.6)
        plafond_plat(s, [(xp, BS), (BL - xp, BS), (BL - xp, BN), (xp, BN)], B2 + PLAT, platre)
        for k in range(27):                                    # les petits entraits, d'un chevron à l'autre
            z = min(max(BS + (BN - BS) * k / 26, BS + 0.06), BN - 0.06)
            s.boite((BL / 2, B2 + PLAT - 0.06, z), (BL - 2 * xp + 0.1, 0.14, 0.11), bois, style=BOIS, biseau=0.0, sans="xXY")
        plein(s, xp - 0.3, BL - xp + 0.3, BS, BN, B2 + PLAT + 0.02, B2 + PLAT + 0.5)
        haut = [(0.0, B2 + JAMBETTE), (xp, B2 + PLAT), (BL - xp, B2 + PLAT), (BL, B2 + JAMBETTE)]
        for z, a, b, jour in ((BS, (0, BS), (BL, BS), 6.2), (BN, (BL, BN), (0, BN), BL - 1.7)):       # les deux pignons
            face(s, a, b, B2, B2 + PLAT, platre, UNI, trous=[(jour, B2 + 1.0, B2 + 1.95, 0.56, 0)], profil=haut)
            with repere_mur(s, a, b):
                fenetre(s, jour, B2 + 1.0, B2 + 1.95, 0.56, 0, 0.5, pierre=TUFFEAU, petits=(2, 3), plomb=True, ciel=18.0)
    return contour


# --- Le Musée du Gendre Idéal : tout ce qui suit est inventé ---------------------------------------------------------------------

def cravate(s, x, y, z, k=1.0, coul=0x7E2B33, raie=0xE8C77C, tache=True):
    """Une cravate à plat, qui regarde vers +z ; (x, y) est le bas du nœud. Et sa tache."""
    s.extruder([(-0.030, 0.0), (0.030, 0.0), (0.078, -0.60), (0.0, -0.70), (-0.078, -0.60)], (x, y, z), (k, 0, 0), HAUT * k, 0.012, coul, TISSU, carte=False)
    s.extruder([(-0.028, 0.0), (0.028, 0.0), (0.048, 0.075), (-0.048, 0.075)], (x, y, z), (k, 0, 0), HAUT * k, 0.028, clair(coul, 0.06), TISSU, carte=False)
    for q in range(5):
        h, l = -0.10 - 0.11 * q, 0.036 + 0.0082 * q
        s.poly([(-l, h - 0.03), (l, h + 0.03), (l, h + 0.055), (-l, h - 0.005)], (x, y, z + 0.0135), (k, 0, 0), HAUT * k, raie, UNI, carte=False)
    if tache:
        s.poly([(0.028 * (1 + 0.35 * math.sin(3.1 * a)) * math.cos(a) + 0.018, 0.036 * (1 + 0.3 * math.cos(2.3 * a)) * math.sin(a) - 0.36) for a in np.linspace(0, math.tau, 13)[:-1]], (x, y, z + 0.0150), (k, 0, 0), HAUT * k, 0xE9D9A6, UNI, carte=False)
        s.boule((x + 0.030 * k, y - 0.425 * k, z + 0.014), (0.010 * k, 0.020 * k, 0.004), 0xE9D9A6, 7, 4)


def pile_d_assiettes(s, x, y, z, nb, r=0.13, graine=0):
    """Une pile d'assiettes qui n'est plus très droite ; `nb` à la douzaine. Rend sa hauteur."""
    pas = 0.021
    for q in range(nb):
        c = (0xF2EEE4, 0xE6E0D2, 0xDCE4E8, 0xF0E2C4)[(q * 7 + graine) % 4]
        dx, dz = 0.012 * math.sin(q * 1.3 + graine), 0.012 * math.cos(q * 0.9 + graine * 2)
        s.tour((x + dx, y + q * pas, z + dz), [(r * 0.55, 0.0), (r, 0.017), (r * 0.98, 0.021), (r * 0.5, 0.010), (0.0, 0.010)], c, 11, FAIENCE)
    return nb * pas


def beau_pere(s, m, y, graine=0, k=1.0):
    """Le portrait d'un beau-père, dans le repère d'un mur : (m, y) en est le milieu. Il fronce les sourcils ; il a toujours froncé les sourcils."""
    fonds = (0x4A5A4E, 0x5A4238, 0x3E4A62, 0x6A5A3A, 0x57424E, 0x3E5652)
    peaux = (0xE8B896, 0xD9A07C, 0xF0C8A8, 0xC98E68, 0xE4B08C, 0xDDA888)
    poils = (0x8A8078, 0x3A2A22, 0xD8D2C6, 0x7A4A2A, 0x55504C, 0xB8ACA0)
    habits = (0x2A2E3A, 0x4A2A2E, 0x2E3E32, 0x3A3040, 0x54402A, 0x26343E)
    g = graine % 6
    l, h = 0.60 * k, 0.76 * k
    s.cadre((m - l / 2 - 0.03, y - h / 2 - 0.03, 0.0), (l + 0.06, 0, 0), (0, h + 0.06, 0), 0.075, OR_ANCIEN, 0.045, OR)

    def a_plat(pts, coul, z):
        s.poly([(m + a * k, y + b * k) for a, b in pts], (0, 0, 0.012 + z), (1, 0, 0), HAUT, coul, UNI, carte=False)
    rond = lambda cx, cy, rx, ry, nb=14: [(cx + rx * math.cos(a), cy + ry * math.sin(a)) for a in np.linspace(0, math.tau, nb + 1)[:-1]]
    a_plat([(-0.30, -0.38), (0.30, -0.38), (0.30, 0.38), (-0.30, 0.38)], fonds[g], 0.0)
    a_plat([(-0.27, -0.38), (0.27, -0.38), (0.23, -0.20), (0.09, -0.12), (-0.09, -0.12), (-0.23, -0.20)], habits[g], 0.002)
    a_plat([(-0.07, -0.13), (0.07, -0.13), (0.0, -0.26)], 0xF2EEE4, 0.004)
    a_plat([(-0.055, -0.15), (0.055, -0.15), (0.055, -0.02), (-0.055, -0.02)], fonce(peaux[g], 0.10), 0.004)
    a_plat(rond(0.0, 0.06, 0.125, 0.160), peaux[g], 0.006)
    for c in (-1, 1):
        a_plat(rond(c * 0.125, 0.05, 0.020, 0.036, 8), fonce(peaux[g], 0.08), 0.005)
        a_plat(rond(c * 0.048, 0.072, 0.022, 0.013, 8), 0xF8F4EC, 0.008)
        a_plat(rond(c * 0.048 - 0.004, 0.072, 0.0085, 0.0110, 7), 0x2A2028, 0.009)
        a_plat([(c * 0.014, 0.090), (c * 0.092, 0.112), (c * 0.096, 0.132), (c * 0.012, 0.106)], poils[g], 0.010)         # les sourcils
    a_plat([(-0.012, 0.060), (0.012, 0.060), (0.022, 0.012), (-0.022, 0.012)], fonce(peaux[g], 0.14), 0.009)
    a_plat([(-0.040, -0.052), (0.0, -0.040), (0.040, -0.052), (0.036, -0.058), (0.0, -0.048), (-0.036, -0.058)], 0x7A3A34, 0.009)       # la bouche, à l'envers
    if g % 3 != 2:
        a_plat([(-0.082, -0.034), (-0.050, -0.002), (0.0, 0.006), (0.050, -0.002), (0.082, -0.034), (0.040, -0.024), (0.0, -0.016), (-0.040, -0.024)], poils[g], 0.011)
    if g in (0, 4):
        a_plat([(-0.15, 0.165), (0.15, 0.165), (0.12, 0.185), (0.105, 0.27), (-0.105, 0.27), (-0.12, 0.185)], fonce(habits[g], 0.2), 0.011)           # un chapeau
    elif g in (1, 3):
        a_plat([(-0.128, 0.08), (-0.105, 0.195), (0.0, 0.235), (0.105, 0.195), (0.128, 0.08), (0.10, 0.150), (0.0, 0.180), (-0.10, 0.150)], poils[g], 0.008)
    else:
        for c in (-1, 1):
            a_plat(rond(c * 0.118, 0.10, 0.028, 0.055, 9), poils[g], 0.0085)        # il lui en reste sur les côtés


PANTOUFLE = [(-0.110, -0.030), (0.085, -0.034), (0.118, -0.014), (0.112, 0.030), (0.070, 0.056), (0.022, 0.050), (-0.004, 0.012), (-0.060, 0.004), (-0.112, 0.018)]
PAPILLON = [(-0.110, -0.052), (0.0, -0.014), (0.110, -0.052), (0.118, 0.0), (0.110, 0.052), (0.0, 0.014), (-0.110, 0.052), (-0.118, 0.0)]


def semis(s, a, b, u0, u1, y0, y1, sauf=(), pas=0.56, couleurs=(0xA8503C, 0x4E6A86), forme=PANTOUFLE, bouton=(0.088, 0.066)):
    """Le décor peint de l'étage : de loin, un semis de fleurs ; de près, des pantoufles, ou des nœuds papillon.
    `sauf` : les rectangles (u0, u1, y0, y1) à éviter."""
    k = 1.15
    with repere_mur(s, a, b):
        depuis = len(s.lots)
        rangs, large = int((y1 - y0) / (pas * 0.62)), u1 - u0
        for r in range(rangs + 1):
            y = y0 + (y1 - y0) * (r + 0.5) / (rangs + 1)
            nb = int(large / pas)
            for q in range(nb + (r % 2 == 0)):
                u = u0 + large * (q + (0.5 if r % 2 else 0.0) + 0.0) / nb
                if u - 0.17 < u0 or u + 0.17 > u1 or any(u + 0.19 > c[0] and u - 0.19 < c[1] and y + 0.12 > c[2] and y - 0.10 < c[3] for c in sauf):
                    continue
                sens = 1 if (q + r) % 2 else -1
                c = couleurs[0] if (q + 2 * r) % 3 else couleurs[1]
                s.poly([(u + sens * k * p_, y + k * h) for p_, h in (forme if sens > 0 else forme[::-1])], (0, 0, 0.010), (1, 0, 0), HAUT, c, UNI, carte=False)
                s.poly([(u + sens * k * bouton[0] + 0.023 * math.cos(w), y + k * bouton[1] + 0.023 * math.sin(w)) for w in np.linspace(0, math.tau, 8)[:-1]], (0, 0, 0.011), (1, 0, 0), HAUT, 0xD9A24A, UNI, carte=False)
        s.colle(depuis)


def frise_d_alliances(s, a, b, u0, u1, y, haut=0.36, fond=0x8C3A34, sauf=()):
    """Une bande peinte sous le plafond : des alliances, deux par deux."""
    with repere_mur(s, a, b):
        depuis = len(s.lots)
        for v0, v1 in sauf or ((u0, u1),):
            s.poly([(v0, y), (v1, y), (v1, y + haut), (v0, y + haut)], (0, 0, 0.008), (1, 0, 0), HAUT, fond, UNI, carte=False)
            for h in (y + 0.03, y + haut - 0.05):
                s.poly([(v0, h), (v1, h), (v1, h + 0.022), (v0, h + 0.022)], (0, 0, 0.010), (1, 0, 0), HAUT, 0xE8C77C, UNI, carte=False)
            nb = max(1, int((v1 - v0) / 0.46))
            for q in range(nb):
                m = v0 + (v1 - v0) * (q + 0.5) / nb
                for c in (-1, 1):
                    rond = [[(m + c * 0.042 + r * math.cos(w), y + haut / 2 + r * math.sin(w)) for w in np.linspace(0, math.tau, 13)[:-1]] for r in (0.078, 0.056)]
                    s.poly(rond[0], (0, 0, 0.011 + 0.001 * (c > 0)), (1, 0, 0), HAUT, 0xE8C77C, UNI, [rond[1]], carte=False)
        s.colle(depuis)


def faux_drap(s, a, b, bouts, couleurs=(0xC9A24E, 0xBE9544)):
    """Le bas d'un mur peint : un drap qui n'existe pas, pendu à des clous qui n'existent pas non plus. `bouts` : (de, à) le long du mur."""
    with repere_mur(s, a, b):
        depuis = len(s.lots)
        for u0, u1 in bouts:
            n = max(1, int((u1 - u0) / 0.42))
            for q in range(n):
                v0, v1 = u0 + (u1 - u0) * q / n, u0 + (u1 - u0) * (q + 1) / n
                s.poly([(v0, 0.10), (v1, 0.10), (v1, 0.92)] + [(v1 + (v0 - v1) * k / 6, 0.92 - 0.07 * math.sin(math.pi * k / 6)) for k in range(1, 6)] + [(v0, 0.92)], (0, 0, 0.008), (1, 0, 0), HAUT, couleurs[q % 2], UNI, carte=False)
        s.colle(depuis)


def carton(s, x, z, angle, texte, l=0.60, h=0.42, p=0.44, y=0.0, coul=0xB98F5E):
    """Un carton de déménagement : son ruban, et ce qu'on a écrit dessus au feutre."""
    with s.ici((x, y, z), angle):
        s.boite((0, h / 2, 0), (l, h, p), coul, style=UNI, biseau=0.006)
        s.boite((0, h + 0.002, 0), (l * 0.99, 0.004, 0.06), 0xD9C08A, biseau=0.0)
        s.boite((0, h - 0.05, p / 2 + 0.002), (0.06, 0.11, 0.004), 0xD9C08A, biseau=0.0)
        s.ecriteau(texte, (0, h * 0.46, p / 2 + 0.008), 0.0, 13, 0x3A2A28)
        s.solide((0, h / 2, 0), (l, h, p))


def lit_du_manoir(s, x, z, coul=0x35568E, bois=0x5A3A26):
    """Un lit à baldaquin, la tête contre le mur x = 0, long de 2,3 m, large de 1,9."""
    with s.ici((x, 0, z)):
        s.boite((1.15, 0.30, 0), (2.3, 0.34, 1.9), bois, style=BOIS)
        s.coussin((1.15, 0.58, 0), (2.24, 0.34, 1.84), 0xF1E8D6, 0.0, TISSU, 8.0, 12, 6)
        s.nappe(lambda a, b: np.array([0.72 + 1.62 * a, 0.77 + 0.02 * math.sin(a * 9 + b * 4) - max(0.0, abs(b - 0.5) * 2.30 - 0.94) * 1.9 - 0.34 * max(0.0, a - 0.95) * 14, 1.12 - 2.24 * b]), 12, 14, coul, VELOURS, carte=False)
        for c in (-0.42, 0.42):
            s.coussin((0.36, 0.84, c), (0.40, 0.18, 0.70), 0xFBF6EA, 0.0, TISSU, 3.6)
        s.boite((0.04, 1.20, 0), (0.08, 1.80, 1.96), bois, style=BOIS)
        ecu(s, (0.085, 1.45, 0), (0, 0, -1), HAUT, 0.55)
        for a in (0.07, 2.25):
            for b in (-1, 1):
                s.tour((a, 0, b * 0.95), [(0.0, 0.0), (0.065, 0.0), (0.07, 0.12), (0.042, 0.20), (0.05, 0.50), (0.034, 0.62), (0.047, 0.90), (0.032, 1.10), (0.034, 2.40), (0.055, 2.46), (0.0, 2.48)], bois, 9, BOIS)
        s.boite((1.16, 2.55, 0), (2.42, 0.13, 2.08), bois, style=BOIS)
        s.rect((0.02, 2.482, -0.98), (2.28, 0, 0), (0, 0, 1.96), fonce(coul, 0.15), TISSU)
        coins = [(0.0, -1.02), (2.34, -1.02), (2.34, 1.02), (0.0, 1.02)]
        for k in range(4):
            a, b = coins[k], coins[(k + 1) % 4]
            rideau(s, b, a, 2.18, 2.51, coul, 11, 0.020, ourlet=OR_ANCIEN, nv=2)
        for c in (-1, 1):
            for a, b in ((0.06, 0.52), (1.82, 2.28)):
                rideau(s, *(((b, c * 1.0), (a, c * 1.0)) if c < 0 else ((a, c * 1.0), (b, c * 1.0))), 0.08, 2.44, coul, 4, 0.040)
        s.solide((1.16, 0.45, 0), (2.36, 0.9, 1.96))
        for b in (-1, 1):
            s.colonne_solide(2.25, 0, b * 0.95, 0.08, 2.4)


def berceau_du_petit(s, x, z, angle=0.0, bois=0x7A5236):
    """Le berceau : une caisse sculptée sur deux patins courbes, et là-dedans quelqu'un qui dort."""
    with s.ici((x, 0, z), angle):
        for c in (-1, 1):
            s.tube([(0.44 * math.sin(a), 0.62 - 0.60 * math.cos(a), c * 0.36) for a in np.linspace(-0.75, 0.75, 9)], 0.030, bois, 6, BOIS)
            s.extruder([(-0.24, 0.0), (0.24, 0.0), (0.33, 0.42), (0.20, 0.56), (0.0, 0.62), (-0.20, 0.56), (-0.33, 0.42)], (0, 0.14, c * 0.48 - 0.02), (1, 0, 0), HAUT, 0.04, bois, BOIS, dos=True, carte=False)
            s.boite((c * 0.285, 0.36, 0), (0.035, 0.44, 0.94), bois, base=rot((0, 0, 1), -c * 0.21), style=BOIS)
            lis(s, (0, 0.40, c * 0.50 + (0.022 if c > 0 else -0.022)), (c, 0, 0), HAUT, 0.20)
        s.boite((0, 0.15, 0), (0.46, 0.03, 0.94), fonce(bois, 0.1), style=BOIS)
        s.coussin((0, 0.42, 0.10), (0.52, 0.18, 0.72), 0x35568E, 0.0, TISSU, 4.0)
        s.coussin((0, 0.44, -0.32), (0.40, 0.14, 0.24), 0xFBF6EA, 0.0, TISSU, 3.2)
        s.boule((0, 0.54, -0.28), (0.075, 0.070, 0.080), 0xF0C8A8, 11, 8)
        s.tour((0, 0.575, -0.29), [(0.074, 0.0), (0.066, 0.045), (0.0, 0.075)], 0xF4F0E8, 10, TISSU)
        for q in range(5):
            w = math.tau * q / 5
            s.boule((0.060 * math.cos(w), 0.635, -0.29 + 0.060 * math.sin(w)), 0.012, OR_ANCIEN, 6, 4, OR)
        for c in (-1, 1):
            s.tube([(c * 0.044, 0.552, -0.212), (c * 0.026, 0.546, -0.204), (c * 0.012, 0.552, -0.202)], 0.0035, 0x7A4A38, 4)
    s.solide((x, 0.4, z), (0.75, 0.8, 1.05), angle)


def armoire_en_kit(s, x, z, angle=0.0, bois=0xD9B88A):
    """L'armoire montée sans la notice : rien n'est d'équerre, une porte est à l'envers, un tiroir a fini dehors."""
    with s.ici((x, 0, z), angle):
        penche = rot((0, 0, 1), 0.06)
        for c in (-1, 1):
            s.boite((c * 0.62 - 0.06, 1.02, 0), (0.04, 2.0, 0.55), (bois, clair(bois, 0.08))[c > 0], base=rot((0, 0, 1), 0.06 + 0.015 * c), style=BOIS)
        s.boite((-0.12, 2.03, 0.02), (1.36, 0.04, 0.58), bois, base=rot((0, 0, 1), -0.03), style=BOIS)
        s.boite((0.0, 0.10, 0), (1.24, 0.04, 0.55), bois, style=BOIS)
        s.boite((-0.06, 1.05, -0.26), (1.24, 1.9, 0.015), 0xC8A070, base=penche, style=BOIS)
        s.boite((-0.03, 0.78, 0.0), (1.20, 0.03, 0.50), bois, base=rot((0, 0, 1), 0.11), style=BOIS)
        s.boite((-0.36, 1.10, 0.29), (0.56, 1.72, 0.025), clair(bois, 0.12), base=penche, style=BOIS)
        s.boule((-0.58, 1.62, 0.32), 0.028, 0x4A4650, 8, 6, METAL)                    # la poignée du mauvais côté, trop haut
        s.boite((0.46, 0.98, 0.55), (0.56, 1.72, 0.025), clair(bois, 0.05), 0.85, base=rot_y(-0.95) @ rot((0, 0, 1), -0.14), style=BOIS)
        s.boite((0.05, 0.10, 0.62), (0.60, 0.16, 0.42), bois, 0.35, style=BOIS)            # le tiroir
        s.boite((0.05, 0.185, 0.62), (0.54, 0.004, 0.36), 0x8A6A44, 0.35, biseau=0.0)
        s.boite((-0.45, 0.012, 0.75), (0.30, 0.005, 0.42), 0xF6F2E8, 0.5, biseau=0.0)      # la notice, encore dans son plastique
        s.tour((0.72, 0, 0.62), [(0.0, 0.0), (0.075, 0.0), (0.080, 0.02), (0.078, 0.15), (0.060, 0.17)], 0xC4D8DC, 12, FAIENCE)      # le bocal des vis qui restent
        for q in range(16):
            w, r = q * 2.4, 0.015 + 0.0032 * q
            s.boite((0.72 + r * math.cos(w), 0.165 + 0.004 * (q % 3), 0.62 + r * math.sin(w)), (0.035, 0.007, 0.007), 0x9AA0A8, w * 1.7, style=METAL, biseau=0.0)
        s.tube([(0.10, 0.03, 0.98), (0.30, 0.03, 1.10)], 0.012, 0xC8303A, 6)
        s.tube([(0.30, 0.03, 1.10), (0.42, 0.025, 1.17)], 0.005, 0x9AA0A8, 5, METAL)
    s.solide((x, 1.05, z), (1.45, 2.1, 0.7), angle)


def fondue(s, x, y, z, coul, k=1.0):
    """Un service à fondue : le trépied, le caquelon, son manche, deux piques."""
    s.tour((x, y, z), [(0.10 * k, 0.0), (0.105 * k, 0.010 * k), (0.030 * k, 0.014 * k), (0.026 * k, 0.05 * k), (0.0, 0.05 * k)], 0x3A3C46, 10, METAL)
    for q in range(3):
        w = math.tau * q / 3 + 0.4
        s.tube([(x + 0.09 * k * math.cos(w), y + 0.01, z + 0.09 * k * math.sin(w)), (x + 0.075 * k * math.cos(w), y + 0.085 * k, z + 0.075 * k * math.sin(w))], 0.005 * k, 0x3A3C46, 4, METAL)
    s.tour((x, y + 0.085 * k, z), [(0.0, 0.0), (0.075 * k, 0.0), (0.105 * k, 0.03 * k), (0.108 * k, 0.085 * k), (0.098 * k, 0.085 * k), (0.095 * k, 0.045 * k), (0.0, 0.045 * k)], coul, 14, FAIENCE)
    s.tube([(x + 0.10 * k, y + 0.145 * k, z), (x + 0.22 * k, y + 0.165 * k, z)], [0.017 * k, 0.013 * k], fonce(coul, 0.2), 7)
    for q in (-1, 1):
        s.tube([(x, y + 0.13 * k, z), (x - 0.10 * k, y + 0.25 * k, z + q * 0.06 * k)], 0.004 * k, 0x9AA0A8, 4, METAL)
        s.tube([(x - 0.10 * k, y + 0.25 * k, z + q * 0.06 * k), (x - 0.14 * k, y + 0.30 * k, z + q * 0.085 * k)], 0.008 * k, (0xC8303A, 0x3E6B4E)[q > 0], 5)


def _salle_basse(s):
    with s.ici((BL - 0.04, 0, 1.06), -math.pi / 2):
        enseigne(s, "MUSÉE DU GENDRE IDÉAL", 0, 3.12, 0.0, 2.45, 38, 0x35456E, 0xF4E4B8, 0.46)
    cheminee(s, 4.2, BN, 2.6, B1 - 0.14, -1.0)
    # Le dîner du dimanche : le trône du beau-père dos au feu, le tabouret du gendre à l'autre bout.
    table_servie(s, 3.9, 3.25, 3.3, graine=2)
    with s.ici((3.9, 0, 5.72), math.pi):
        trone(s, 0, 0, 0, 0.0, 0x5E3A24, 0x35456E)
    s.tour((3.9, 0, 1.12), [(0.0, 0.26), (0.13, 0.26), (0.14, 0.28), (0.13, 0.30), (0.0, 0.30)], 0x9A7048, 12, BOIS)
    for q in range(3):
        w = math.tau * q / 3 + 0.5
        s.tube([(3.9 + 0.07 * math.cos(w), 0.27, 1.12 + 0.07 * math.sin(w)), (3.9 + 0.15 * math.cos(w), 0.0, 1.12 + 0.15 * math.sin(w))], 0.013, 0x8A6240, 5, BOIS)
    s.colonne_solide(3.9, 0.0, 1.12, 0.16, 0.32)
    # Bulgnéville, 2 juillet 1431, refaite en mie de pain.
    table_bois(s, (1.45, 0, 6.45), (1.7, 0.76, 1.0), 0x7A5236, pieds="droits")
    s.solide((1.45, 0.38, 6.45), (1.7, 0.76, 1.0))
    nappe_table(s, 1.45, 0.768, 6.45, 1.7, 1.0, 0.24, 0xE9E2CC)
    tirage = np.random.RandomState(5)
    y = 0.790
    for camp, (cx, coul, drap) in enumerate(((0.95, 0xE6C48E, 0x35568E), (1.98, 0xA86A3E, 0xC8303A))):
        for q in range(26):
            x, z = cx + (q % 4 - 1.5) * 0.085 + tirage.uniform(-0.018, 0.018), 6.10 + (q // 4) * 0.105 + tirage.uniform(-0.02, 0.02)
            s.boule((x, y, z), (0.021, 0.020, 0.019), mele(coul, 0xF4E4C4, tirage.rand() * 0.5), 6, 4, PAIN)
        for q in range(3):                                       # les capitaines ont un étendard sur une pique d'apéritif
            z = 6.14 + 0.28 * q
            s.tube([(cx, y, z), (cx, y + 0.16, z)], 0.0022, 0xD8C090, 4)
            s.extruder([(0.0, 0.0), (0.075, 0.018), (0.0, 0.05)], (cx, y + 0.105, z), (1 if camp == 0 else -1, 0, 0), HAUT, 0.002, drap, dos=True, carte=False)
    for q in range(7):                                           # la cavalerie : des cornichons
        s.boule((2.28, y + 0.004, 6.12 + 0.10 * q), (0.042, 0.016, 0.017), (0x5E7A34, 0x6E8A3E)[q % 2], 8, 5)
    s.tour((0.72, 0.785, 6.45), [(0.0, 0.0), (0.045, 0.0), (0.050, 0.02), (0.030, 0.05), (0.036, 0.11), (0.026, 0.13), (0.0, 0.145)], 0xE4E8EC, 12, METAL)      # la salière : c'est René
    s.tour((2.20, 0.785, 6.88), [(0.0, 0.0), (0.040, 0.0), (0.030, 0.05), (0.036, 0.13), (0.022, 0.17), (0.030, 0.20), (0.0, 0.225)], 0x4A2E22, 12, BOIS)            # le moulin à poivre : Vaudémont
    s.boite((1.46, y + 0.012, 6.62), (0.07, 0.05, 0.40), 0xC98A45, 0.3, style=PAIN, biseau=0.02)
    # Trois vitrines : le bouquet, la bouteille, la cravate.
    y = cage_de_verre(s, 1.5, -2.22, 0.80, 0.70, 0.85, 0.72)
    s.tour((1.5, y, -2.22), [(0.0, 0.0), (0.055, 0.0), (0.060, 0.02), (0.050, 0.16), (0.058, 0.19), (0.0, 0.185)], 0xC4D8DC, 12, FAIENCE)
    bouquet(s, 1.5, y + 0.16, -2.22, "marguerite", 0xE8788A, 1.35, 3)
    s.tour((1.5, y + 0.12, -2.22), [(0.055, 0.0), (0.13, 0.20), (0.15, 0.26), (0.14, 0.26), (0.05, 0.0)], 0xDDEAF0, 14, FAIENCE)
    s.boite((1.5, y + 0.22, -2.075), (0.16, 0.075, 0.006), 0xF2C230, base=rot((1, 0, 0), 0.45))
    s.ecriteau("PROMO", (1.5, y + 0.222, -2.066), 0.0, 8, 0x7E2B33)
    y = cage_de_verre(s, 3.6, -2.22, 0.80, 0.70, 0.85, 0.72, 0.0, feutre=0x5A2E34)
    bouteille(s, 3.6, y, -2.22, 0x3C5A40, 1.65)
    s.tour((3.6, y + 0.36, -2.22), [(0.024, 0.0), (0.030, 0.012), (0.024, 0.024)], 0xC8303A, 8, VELOURS)
    s.boite((3.6, y + 0.145, -2.150), (0.105, 0.062, 0.004), 0xF27A2A)
    s.ecriteau("4,90", (3.6, y + 0.146, -2.143), 0.0, 9, 0x1E1A20)
    y = cage_de_verre(s, BL - 0.42, 2.15, 0.80, 0.62, 0.85, 0.95, -math.pi / 2, feutre=0x3E4658)
    with s.ici((BL - 0.42, y, 2.15), -math.pi / 2):
        s.tour((0, 0, 0), [(0.0, 0.0), (0.12, 0.0), (0.11, 0.02), (0.018, 0.04), (0.016, 0.76), (0.0, 0.76)], LAITON, 12, OR)
        s.tube([(-0.12, 0.76, 0), (0.12, 0.76, 0)], 0.012, LAITON, 6, OR)
        cravate(s, 0, 0.74, 0.03, 0.95)
    lustre_couronne(s, 3.9, 2.55, 3.2, B1 - 0.5, 0.62, 8, 4.4, FER, METAL, perso=0.45)
    s.lampe((3.2, 2.6, -0.9), 9.0, 0xFFC98A, 0.15, perso=0.4)


def _cuisine(s):
    cheminee(s, 4.2, BS, 2.9, B1 - 0.14, 1.0)
    s.tour((4.2, 0.30, BS + 0.60), [(0.0, 0.0), (0.16, 0.02), (0.25, 0.14), (0.25, 0.27), (0.21, 0.34), (0.235, 0.37), (0.20, 0.37), (0.19, 0.30), (0.0, 0.29)], 0x2E2C32, 16, METAL)
    # La vaisselle proposée : la pierre à eau, et l'œuvre.
    s.boite((0.42, 0.42, -7.35), (0.84, 0.84, 2.5), 0xB8AE9C, style=PIERRE)
    s.boite((0.42, 0.86, -7.35), (0.90, 0.08, 2.6), 0xCFC6B4, style=PIERRE)
    s.boite((0.46, 0.905, -6.65), (0.56, 0.02, 0.80), 0x8E8674, style=PIERRE)
    s.solide((0.42, 0.9, -7.35), (0.90, 1.8, 2.6))
    for q, (x, z, nb, r) in enumerate(((0.30, -8.35, 44, 0.145), (0.60, -8.22, 30, 0.13), (0.28, -7.98, 52, 0.14), (0.62, -7.85, 24, 0.15), (0.32, -7.60, 38, 0.13), (0.60, -7.48, 16, 0.12))):
        h = pile_d_assiettes(s, x, 0.90, z, nb, r, q)
        if q in (1, 3, 5):                                       # tout en haut, un bol, ou la casserole de la veille
            s.tour((x, 0.90 + h, z), [(0.03, 0.0), (0.05, 0.01), (0.095, 0.075), (0.085, 0.075), (0.0, 0.02)], (0xB65B42, 0x7E9AA8, 0xE0C070)[q // 2], 11, FAIENCE)
    s.tour((0.45, 0.905, -6.70), [(0.0, 0.0), (0.20, 0.0), (0.27, 0.16), (0.28, 0.17), (0.25, 0.17), (0.19, 0.03), (0.0, 0.03)], 0x9AA0A8, 16, METAL)
    for q in range(16):
        w, r = q * 2.4, 0.055 * math.sqrt(q)
        s.boule((0.45 + r * math.cos(w), 1.07 + 0.02 * math.sin(q), -6.70 + r * math.sin(w)), 0.035 + 0.012 * (q % 3), 0xF4F8FA, 7, 5)
    with s.ici((0.03, 0, -6.72), math.pi / 2):
        enseigne(s, "LAISSEZ, JE M'EN OCCUPE", 0.62, 2.55, 0.0, 1.75, 22, 0x6A4630, 0xF4E4B8, 0.30)
    # Le gratin de belle-maman, et ce qu'il en reste.
    table_bois(s, (3.75, 0, -5.55), (2.3, 0.78, 1.05), 0x8A6242, pieds="droits")
    s.solide((3.75, 0.39, -5.55), (2.3, 0.78, 1.05))
    plat = [(1.0, 0.0), (1.12, 0.10), (1.16, 0.15), (1.08, 0.15), (1.0, 0.05)]
    s.tour((3.75, 0.785, -5.55), [(r * 0.40, h) for r, h in [(0.0, 0.0)] + plat], 0xB8543A, 24, FAIENCE, base=np.diag([1.75, 1.0, 1.0]))
    s.nappe(lambda a, b: np.array([3.75 + 0.725 * b * math.cos(-a * math.tau), 0.785 + 0.128 + 0.014 * math.sin(a * 31) * b + 0.010 * math.sin(b * 17 + a * 9), -5.55 + 0.415 * b * math.sin(-a * math.tau)]), 26, 5,
            lambda a, b: mele(0xF0C868, 0xB87834, 0.5 + 0.5 * math.sin(a * 40 + b * 23)), PAIN, carte=False, envers=True)
    s.boite((4.02, 0.905, -5.40), (0.34, 0.03, 0.30), 0xB8543A, 0.2, biseau=0.0)
    s.tube([(4.10, 0.93, -5.38), (4.42, 1.02, -5.18), (4.66, 1.04, -5.04)], [0.05, 0.014, 0.012], 0x9AA0A8, 7, METAL)
    for q, x in enumerate((2.9, 4.62)):
        assiette(s, x, 0.785, -5.22, 0.14, 0xF2EEE4, FAIENCE)
        s.boule((x, 0.83, -5.22), (0.085, 0.05 + 0.03 * q, 0.075), 0xE0AA4E, 10, 7, PAIN)
    for q in range(5):                                           # la batterie de cuivre, au mur du sud
        x = 6.05 + 0.26 * (q % 5)
        r = 0.115 - 0.012 * q
        s.tour((x, 1.98, BS + 0.05), [(0.0, 0.0), (r, 0.0), (r * 1.08, 0.055), (r * 0.98, 0.055), (0.0, 0.01)], 0xC87A46, 14, METAL, base=rot((1, 0, 0), math.pi / 2))
        s.tube([(x, 1.98 + r, BS + 0.05), (x, 1.98 + r + 0.20, BS + 0.03)], 0.010, 0x3A3438, 5, METAL)
    for q, (x, z) in enumerate(((1.6, -3.45), (2.0, -3.45), (2.9, -3.45))):
        (jambon if q < 2 else tresse)(s, x, 2.55 if q < 2 else 3.05, z)
    tonneau(s, 7.0, -8.25, 0.38, 0.92)
    tonneau(s, 6.25, -8.35, 0.30, 0.74, 0x7A5030)
    s.lampe((3.75, 2.5, -5.6), 12.0, 0xFFC98A, 0.15, perso=0.4)
    lanterne_pendue(s, 3.75, 2.35, -5.6, B1 - 0.2)


def lanterne_pendue(s, x, y, z, plafond, force=7.0):
    """Une lanterne de fer à quatre vitres, pendue à sa chaîne."""
    s.tube([(x, y + 0.34, z), (x, plafond, z)], 0.008, FER, 5, METAL)
    for c in (-1, 1):
        for d in (-1, 1):
            s.boite((x + c * 0.085, y + 0.12, z + d * 0.085), (0.014, 0.26, 0.014), FER, style=METAL)
    s.boite((x, y - 0.015, z), (0.20, 0.02, 0.20), FER, style=METAL)
    s.tour((x, y + 0.25, z), [(0.145, 0.0), (0.03, 0.08), (0.012, 0.10), (0.0, 0.10)], FER, 4, METAL)
    s.tour((x, y, z), [(0.020, 0.0), (0.018, 0.11), (0.0, 0.11)], 0xF4ECD8, 8)
    s.flamme((x, y + 0.14, z), 0.07)
    s.lampe((x, y + 0.10, z), force, 0xFFB868, 0.05, perso=0.35)


def _etage_noble(s):
    nord, ouest, est, clois = ((BL, BN), (0, BN)), ((BL, BS), (BL, BN)), ((0, BN), (0, BS)), ((0, CLOISON[1]), (BL, CLOISON[1]))
    bas, haut = 1.05, 3.02
    d = CLOISON[1] - BS                                          # sur le mur de l'ouest, la salle commence à cette distance
    semis(s, *nord, 0.1, 7.5, bas, haut, [(1.75, 5.05, 0, 9), (5.80, 6.70, 1.3, 2.7)])
    semis(s, *ouest, d + 0.1, BS * -1 + BN - 0.1, bas, haut, [(7.45, 9.35, 0, 9), (12.4, 14.6, 0, 9), (9.95, 11.95, 1.05, 2.45)])
    semis(s, *est, 0.1, BN - CLOISON[1] - 0.1, bas, haut, [(1.95, 3.95, 0, 9), (6.15, 8.05, 0, 9)])
    semis(s, *clois, 0.1, BL - 0.1, bas, haut, [(0.45, 5.15, 1.05, 2.45), (5.45, 7.35, 0, 9)])
    y = 3.10
    frise_d_alliances(s, *nord, 0, 0, y, sauf=((0.0, 2.05), (4.75, BL)))
    frise_d_alliances(s, *ouest, 0, 0, y, sauf=((d, BN - BS),))
    frise_d_alliances(s, *est, 0, 0, y, sauf=((0.0, BN - CLOISON[1]),))
    frise_d_alliances(s, *clois, 0, 0, y, sauf=((0.0, BL),))
    for (a, b), bouts in ((nord, ((0.0, 2.0), (4.8, BL))), (ouest, ((9.2, 12.5), (14.5, BN - BS))), (est, ((0.0, 2.1), (3.8, 6.3), (7.9, BN - CLOISON[1]))), (clois, ((0.0, 5.7),))):
        faux_drap(s, a, b, bouts)
    # La galerie des beaux-pères : six portraits, et ce que chacun a dit le premier soir.
    mots = ("« Et sinon, vous\ntravaillez ? »", "« C'est à vous,\ncette voiture ? »", "« Ma fille dîne\nà huit heures. »", "« Vous tenez mal\nle tire-bouchon. »", "« Je ne dis rien. »", "« On en reparlera. »")
    with repere_mur(s, *clois):
        for q in range(4):
            beau_pere(s, 0.95 + 1.22 * q, 1.86, q, 1.15)
            s.ecriteau(mots[q], (0.95 + 1.22 * q, 1.22, 0.03), 0.0, 13, 0x4A2A22)
    with repere_mur(s, *ouest):
        for q in range(2):
            beau_pere(s, 10.40 + 1.12 * q, 1.86, 4 + q, 1.15)
            s.ecriteau(mots[4 + q], (10.40 + 1.12 * q, 1.24, 0.03), 0.0, 13, 0x4A2A22)
    cheminee(s, 4.2, BN, 2.6, B1 - 0.14, -1.0, 0xE4D8BE)
    # La demande : le gendre à genoux, le beau-père debout. Plâtre.
    s.boite((3.55, 0.09, 3.1), (3.3, 0.18, 1.7), 0xC9BDA6, style=PIERRE, solide=True)
    statue(s, 4.55, 3.1, -math.pi / 2, 1.0, 0.18, 0xF2EEE4, "bras_croises", None, "couronne", ventre=1.25)
    with s.ici((2.55, 0.18, 3.1), math.pi / 2):
        pl = 0xF2EEE4
        s.tube([(0.10, 0.06, -0.42), (0.11, 0.09, 0.02), (0.10, 0.50, 0.06)], [0.055, 0.085, 0.075], pl, 9)              # le genou à terre
        s.tube([(-0.10, 0.04, 0.42), (-0.11, 0.48, 0.40), (-0.09, 0.52, 0.02)], [0.060, 0.080, 0.085], pl, 9)
        s.boule((-0.10, 0.04, 0.48), (0.055, 0.045, 0.12), pl, 8, 5)
        s.boule((0.10, 0.07, -0.48), (0.055, 0.07, 0.09), pl, 8, 5)
        s.tour((0, 0.42, 0), [(0.0, 0.0), (0.19, 0.02), (0.20, 0.14), (0.165, 0.32), (0.205, 0.56), (0.17, 0.66), (0.065, 0.72), (0.06, 0.78)], pl, 13)
        s.boule((0, 1.305, 0.02), (0.100, 0.120, 0.105), pl, 12, 8)
        s.boule((0, 1.285, 0.115), (0.020, 0.026, 0.026), pl, 6, 4)
        s.boule((0, 1.385, -0.02), (0.110, 0.070, 0.110), clair(pl, 0.05), 10, 6)
        for c in (-1, 1):
            s.tube([(c * 0.19, 1.02, 0.0), (c * 0.24, 0.84, 0.18), (c * 0.05, 1.00, 0.42)], [0.058, 0.050, 0.038], pl, 8)
        s.boite((0, 1.03, 0.46), (0.11, 0.07, 0.10), 0x7E2B33, style=VELOURS)                                          # la bague, seule en couleur
        s.boite((0, 1.10, 0.41), (0.11, 0.09, 0.03), 0x7E2B33, base=rot((1, 0, 0), -0.5), style=VELOURS)
        s.tube([(0.022 * math.cos(w), 1.085 + 0.022 * math.sin(w), 0.46) for w in np.linspace(0, math.tau, 11)[:-1]], 0.005, OR_ANCIEN, 5, OR, True)
        s.boule((0, 1.115, 0.46), 0.010, 0xF4F8FF, 6, 4, METAL)
    # La télécommande, et la partition.
    y = cage_de_verre(s, 6.75, 6.55, 0.90, 0.70, 0.85, 0.50, math.pi, feutre=0x7E2B33)
    s.coussin((6.75, y + 0.05, 6.55), (0.58, 0.12, 0.42), 0x35456E, 0.0, VELOURS)
    s.boite((6.75, y + 0.125, 6.55), (0.29, 0.030, 0.075), 0x26262C, 0.35)
    for q in range(12):
        dx, dz = (q % 6 - 2.5) * 0.036, (q // 6 - 0.5) * 0.030
        c_, s_ = math.cos(0.35), math.sin(0.35)
        s.boite((6.75 + dx * c_ + dz * s_, y + 0.143, 6.55 - dx * s_ + dz * c_), (0.018, 0.006, 0.014), (0xC8303A if q == 0 else 0xE8E4DA), 0.35, biseau=0.0)
    with s.ici((1.15, 0, 6.35), 0.75 + math.pi):
        s.tour((0, 0, 0), [(0.0, 0.0), (0.24, 0.0), (0.22, 0.03), (0.03, 0.06), (0.024, 1.05), (0.0, 1.05)], 0x5A3826, 12, BOIS)
        s.boite((0, 1.20, 0.02), (0.62, 0.44, 0.03), 0x5A3826, base=rot((1, 0, 0), -0.42), style=BOIS)
        s.boite((0, 1.215, 0.042), (0.52, 0.36, 0.008), 0xF6F0DE, base=rot((1, 0, 0), -0.42), biseau=0.0)
        b = rot((1, 0, 0), -0.42)
        for q in range(4):
            for l in range(4):
                s.boite(np.array([0, 1.215, 0.047]) + b @ np.array([0, 0.13 - 0.082 * q - 0.012 * l, 0.0]), (0.45, 0.0022, 0.002), 0x4A4650, base=b, biseau=0.0)
            for l in range(7):
                s.boule(np.array([0, 1.215, 0.048]) + b @ np.array([-0.19 + 0.062 * l, 0.125 - 0.082 * q - 0.009 * ((l * 5 + q * 3) % 5), 0.0]), (0.010, 0.0075, 0.003), 0x1E1A20, 6, 4, base=b)
        s.ecriteau("IOLANTA", (0, 1.44, 0.0), 0.0, 13, 0x7E2B33)
    s.colonne_solide(1.15, 0, 6.35, 0.26, 1.4)
    banc_musee(s, 3.6, 0.95, True)
    tapis(s, 3.7, 3.1, 4.6, 3.0, 0x35466E, 0xD8B45C)
    lustre_couronne(s, 3.9, 2.6, 3.1, B1 - 0.5, 0.62, 8, 4.4, FER, METAL, perso=0.45)
    s.lampe((3.2, 2.6, -1.1), 9.0, 0xFFC98A, 0.15, perso=0.4)


def _chambre(s):
    cheminee(s, 4.2, BS, 2.5, B1 - 0.14, 1.0, 0xE4D8BE)
    # Les mêmes peintures qu'à côté, en plus habillé : des nœuds papillon.
    e, bleus = BN - CLOISON[0], (0x35568E, 0xB87A3C)
    sud, ouest, est, clois = ((0, BS), (BL, BS)), ((BL, BS), (BL, BN)), ((0, BN), (0, BS)), ((BL, CLOISON[0]), (0, CLOISON[0]))
    for (a, b), u0, u1, sauf, bouts in (
            (sud, 0.0, BL, [(2.7, 5.7, 0, 9)], ((0.0, 2.75), (5.65, BL))), (ouest, 0.0, CLOISON[0] - BS, [(2.2, 4.25, 0, 9), (0.0, 2.2, 0, 2.6)], ((0.0, 2.25), (4.2, CLOISON[0] - BS))),
            (est, e, BN - BS, [(11.1, 12.9, 0, 9), (13.9, 16.3, 0, 2.7)], ((e, 11.15), (12.85, BN - BS))), (clois, 0.0, BL, [(0.4, 2.0, 0, 9)], ((1.95, BL),))):
        semis(s, a, b, u0, u1, 1.05, 3.02, sauf, couleurs=bleus, forme=PAPILLON, bouton=(0.0, 0.0))
        frise_d_alliances(s, a, b, 0, 0, 3.10, fond=0x35568E, sauf=((0.0, 2.9), (5.5, BL)) if (a, b) == sud else ((u0, u1),))
        faux_drap(s, a, b, bouts, (0xA85A4A, 0x9C5042))
    lit_du_manoir(s, 0.05, -7.45)
    berceau_du_petit(s, 3.55, -6.05, 0.5)
    tapis(s, 3.7, -6.0, 2.6, 2.0, 0x7E2B33, 0xD8B45C)
    coffre(s, 1.6, -3.42, 1.4, angle=math.pi)
    bougeoir(s, 1.25, 0.74, -3.42, 0.14, 0.20, force=4.0, perso=0.35)
    # Le miroir des répétitions, et les débuts de phrase collés tout autour.
    with s.ici((BL, 0, -7.75), -math.pi / 2):
        s.rect((-0.42, 0.45, 0.03), (0.84, 0, 0), (0, 1.55, 0), 0xC8D4DC, GLACE)
        s.cadre((-0.46, 0.41, 0.0), (0.92, 0, 0), (0, 1.63, 0), 0.09, OR_ANCIEN, 0.05, OR)
        lis(s, (0, 2.24, 0.05), (1, 0, 0), HAUT, 0.26)
        for q, (dx, y, a, mot, raye) in enumerate(((-0.74, 1.75, 0.08, "Bonsoir,\nbeau-papa !", 1), (-0.76, 1.32, -0.06, "Sire,\nle bonsoir.", 1), (0.76, 1.80, -0.07, "Belle bête,\nce rôti.", 1), (0.74, 1.35, 0.06, "Vous avez\nrajeuni ?", 1), (-0.72, 0.90, 0.05, "Euh.", 0))):
            b = rot((0, 0, 1), a)
            s.boite((dx, y, 0.012), (0.34, 0.30, 0.006), (0xF6E27A, 0xF4B8C0, 0xB8E0C0, 0xF6E27A, 0xF4ECD8)[q], base=b, biseau=0.0)
            s.ecriteau(mot, (dx, y, 0.022), 0.0, 9, 0x291F33)
            if raye:
                s.boite((dx, y, 0.019), (0.29, 0.010, 0.002), 0xC8303A, base=b @ rot((0, 0, 1), 0.35), biseau=0.0)
        pantoufle(s, -0.14, 0.55, math.pi / 2, 0.085, 0x7E2B33)
        pantoufle(s, 0.14, 0.57, math.pi / 2, 0.085, 0x7E2B33)
    lustre_couronne(s, 4.0, 2.6, -5.9, B1 - 0.5, 0.52, 7, 4.0, perso=0.45)


def _galetas(s):
    # Au sud, le grenier des cadeaux refusés.
    ici, ys, l = rayonnage(s, 3.8, BS + 0.02, 3.6, True, 1, 2.1, 0.46, 3, 0x8A6242, fond=0xE2D3B4, montants=3, style_fond=UNI)
    teintes = (0xC8303A, 0xE08A2A, 0x3E6B8E, 0x6E8A3E, 0xB65B8A, 0x7A5A9A, 0xD9B23A, 0x4A8A86, 0xA84A2E, 0x5A6E9A, 0xE0785A, 0x3E5A4C)
    with ici():
        for q in range(12):
            fondue(s, -1.52 + 0.61 * (q % 6), ys[(q // 6)], 0.22, teintes[q], 1.12)
        vase(s, -1.35, ys[2], 0.22, 1.25, 0x7A9A4A, 0xE8A23A)
        vase(s, 1.30, ys[2], 0.22, 1.0, 0xB65B8A, 0xF4E4B8)
        for q in range(5):
            s.boite((-0.62 + 0.30 * q, ys[2] + 0.09, 0.22), (0.24, 0.18, 0.24), (0xE8C77C, 0xC8303A, 0x8AB0C8, 0xF0E0D0, 0x6E8A3E)[q], 0.12 * (q - 2))
            s.boite((-0.62 + 0.30 * q, ys[2] + 0.09, 0.22), (0.245, 0.185, 0.035), 0xF4ECD8, 0.12 * (q - 2), style=VELOURS, biseau=0.0)
            s.boule((-0.62 + 0.30 * q, ys[2] + 0.20, 0.22), (0.05, 0.03, 0.05), 0xF4ECD8, 8, 5, VELOURS)
    with s.ici((3.8, 0, BS + 0.06)):
        enseigne(s, "CADEAUX REFUSÉS (POLIMENT)", 0, 2.62, 0.0, 3.0, 30, 0x5A3826, 0xF4E4B8, 0.40)
    s.tube([(1.55, 0, -6.3), (1.55, 1.55, -6.3)], 0.018, FER, 6, METAL)                    # le portant des pulls de Noël
    s.tube([(1.55, 0, -4.7), (1.55, 1.55, -4.7)], 0.018, FER, 6, METAL)
    s.tube([(1.55, 1.55, -6.36), (1.55, 1.55, -4.64)], 0.016, FER, 6, METAL)
    for q in range(7):
        c = (0xC8303A, 0x3E6B4E, 0xE8E2D4, 0x3E5A8E, 0xC8303A, 0xD9B23A, 0x3E6B4E)[q]
        z = -6.15 + 0.215 * q
        s.boite((1.55, 1.22, z), (0.46, 0.56, 0.055), c, style=TISSU, biseau=0.03)
        for w in (-1, 1):
            s.tube([(1.55 + w * 0.22, 1.44, z), (1.55 + w * 0.31, 1.18, z), (1.55 + w * 0.33, 0.96, z)], [0.055, 0.048, 0.045], c, 7, TISSU)
        s.tube([(1.55, 1.50, z), (1.55, 1.56, z)], 0.006, ACIER, 4, METAL)
    with s.ici((1.55, 0, -4.835)):                                 # le renne du dernier, de face
        s.boule((0, 1.25, 0.03), (0.085, 0.11, 0.012), 0x8A5A34, 10, 7, TISSU)
        s.boule((0, 1.18, 0.045), 0.028, 0xE83A3A, 8, 6)
        for w in (-1, 1):
            s.tube([(w * 0.04, 1.34, 0.035), (w * 0.10, 1.41, 0.035), (w * 0.15, 1.40, 0.035)], 0.010, 0x5A3826, 5)
            s.boule((w * 0.035, 1.28, 0.043), 0.010, 0x1E1A20, 6, 4)
    s.solide((1.55, 0.8, -5.5), (0.6, 1.6, 1.9))
    mule = 0x9A6A3E                                                # un cheval à bascule, trop petit pour tout le monde
    with s.ici((5.75, 0, -5.4), -2.2):
        for c in (-1, 1):
            s.tube([(c * 0.17, 0.92 - 0.90 * math.cos(a), 0.95 * math.sin(a)) for a in np.linspace(-0.62, 0.62, 9)], 0.022, 0xC8303A, 6, BOIS)
            for d in (-1, 1):
                s.tube([(c * 0.10, 0.52, d * 0.24), (c * 0.16, 0.12, d * 0.34)], [0.050, 0.032], mule, 7, BOIS)
        s.boule((0, 0.60, 0), (0.15, 0.16, 0.36), mule, 12, 8, BOIS)
        s.tube([(0, 0.66, 0.26), (0, 0.92, 0.42), (0, 0.98, 0.46)], [0.10, 0.075, 0.07], mule, 8, BOIS)
        s.boule((0, 0.97, 0.56), (0.065, 0.075, 0.15), mule, 9, 6, BOIS)
        for q in range(6):
            s.boule((0, 1.05 - 0.07 * q, 0.38 - 0.035 * q), (0.028, 0.055, 0.045), 0xF0E6CC, 6, 4, TISSU)
        s.boite((0, 0.77, 0), (0.24, 0.04, 0.26), 0x35568E, style=VELOURS)
    s.solide((5.75, 0.45, -5.4), (0.5, 0.9, 1.2), -2.2)
    # Au milieu, la table aux brouillons, sous la lucarne de l'est.
    table_bois(s, (1.62, 0, 3.0), (0.85, 0.74, 1.35), 0x7A5236, pieds="droits")
    s.solide((1.62, 0.37, 3.0), (0.85, 0.74, 1.35))
    tirage = np.random.RandomState(3)
    for q in range(6):
        s.boite((1.55 + tirage.uniform(-0.22, 0.25), 0.746 + 0.0016 * q, 3.0 + tirage.uniform(-0.45, 0.45)), (0.21, 0.002, 0.29), 0xF8F2E2, tirage.uniform(-0.5, 0.5), biseau=0.0)
    for q in range(47):                                            # quarante-sept, tout le compte y est
        if q < 6:
            x, y, z = 1.62 + tirage.uniform(-0.36, 0.36), 0.79, 3.0 + tirage.uniform(-0.60, 0.60)
        else:
            r, w = 0.55 + 0.85 * math.sqrt(tirage.rand()), tirage.uniform(-1.9, 1.9)
            x, y, z = 1.75 + r * math.cos(w), 0.045, 3.0 + r * math.sin(w) * 1.25
        s.boule((x, y, z), (0.045 + 0.012 * tirage.rand(), 0.040, 0.045 + 0.010 * tirage.rand()), (0xF8F2E2, 0xEFE7D2, 0xFBF8EE)[q % 3], 6, 4, base=rot_y(q * 1.1))
    s.tour((1.85, 0.744, 2.55), [(0.0, 0.0), (0.045, 0.0), (0.040, 0.05), (0.018, 0.06), (0.0, 0.06)], 0x26262C, 9, FAIENCE)
    s.tube([(1.85, 0.79, 2.55), (1.93, 0.98, 2.47)], [0.004, 0.022], 0xF4F0E8, 5)
    bougeoir(s, 1.80, 0.744, 3.52, 0.12, 0.18, force=4.0, perso=0.35)
    tabouret(s, 2.35, 3.0, 0.46, 0x8C2B30, 0x5A3826)
    # Au nord, l'armoire en kit et le lit d'appoint.
    armoire_en_kit(s, 5.0, BN - 0.55, math.pi)
    with s.ici((1.75, 0, 6.3)):
        for a in (-0.38, 0.38):
            s.tube([(a, 0.34, -0.95), (a, 0.34, 0.95)], 0.016, 0x8A9098, 6, METAL)
        for d in (-0.92, 0.0, 0.92):
            s.tube([(-0.38, 0.0, d), (-0.38, 0.34, d), (0.38, 0.34, d), (0.38, 0.0, d)], 0.014, 0x8A9098, 6, METAL)
        s.nappe(lambda a, b: np.array([0.40 - 0.80 * a, 0.40 + 0.09 * math.exp(-((b - 0.5) / 0.035) ** 2) - 0.05 * math.sin(math.pi * min(1.0, abs(b - 0.5) * 2.2)), -0.95 + 1.90 * b]), 4, 28, 0xE8E2D4, TISSU, carte=False, envers=False)
        s.boite((0, 0.375, 0), (0.80, 0.05, 1.90), 0xDCD4C2, style=TISSU, biseau=0.02)
        s.coussin((0, 0.46, 0.74), (0.52, 0.10, 0.30), 0xF6F2E8, 0.0, TISSU, 3.2)
        s.nappe(lambda a, b: np.array([0.43 - 0.86 * a, 0.435 - max(0.0, abs(a - 0.5) * 0.86 - 0.40) * 5.0 + 0.012 * math.sin(a * 11 + b * 7), -0.96 + 0.62 * b]), 10, 6, 0x6E4A52, TISSU, carte=False)
    s.solide((1.75, 0.25, 6.3), (0.86, 0.5, 1.95))
    coffre(s, 6.35, 1.6, 1.2, angle=-math.pi / 2)
    # Ce que tout le monde a dans son grenier.
    for x, z, a, texte, l, h, y in ((0.95, -0.35, 1.52, "NOËL", 0.70, 0.46, 0.0), (0.92, 0.42, 1.64, "NOËL (SUITE)", 0.66, 0.44, 0.0), (0.98, -0.10, 1.40, "CÂBLES\n(on ne sait jamais)", 0.60, 0.36, 0.46),
                                    (0.94, -1.12, 1.60, "PHOTOS FLOUES", 0.62, 0.40, 0.0), (6.62, 2.75, -1.62, "À TRIER\n1452", 0.62, 0.46, 0.0), (6.60, 3.48, -1.50, "À TRIER\n1453", 0.62, 0.44, 0.0),
                                    (6.56, 3.10, -1.66, "NE PAS OUVRIR\n(belle-maman)", 0.60, 0.34, 0.46), (6.55, -2.35, -1.45, "CHARGEURS\nSANS TÉLÉPHONE", 0.64, 0.42, 0.0)):
        carton(s, x, z, a, texte, l, h, y=y)
    for q in range(4):                                             # des cadres retournés contre le mur, et un tapis roulé
        s.boite((6.95 - 0.05 * q, 0.40 - 0.03 * q, -7.2 + 0.05 * q), (0.03, 0.80 - 0.06 * q, 1.0 - 0.1 * q), (OR_ANCIEN, 0x5A3826, 0x7A5236, OR_ANCIEN)[q], base=rot((0, 0, 1), 0.22), style=BOIS)
    s.solide((6.85, 0.4, -7.15), (0.5, 0.8, 1.1))
    s.tube([(6.45, 0.13, 4.4), (6.60, 0.13, 6.6)], 0.13, 0x7E2B33, 12, TISSU)
    s.solide((6.52, 0.13, 5.5), (0.3, 0.26, 2.2), 0.07)
    for x, z in ((3.8, -4.6), (3.8, 3.6)):
        lanterne_pendue(s, x, 2.45, z, PLAT - 0.1, 11.0)
    s.lampe((3.8, 2.6, -0.4), 10.0, 0xFFC98A, 0.15, perso=0.4)


def _dans_la_vis(s):
    """Sous la première volée, la cachette ; sur les murs, quelques encouragements."""
    cage = tour_de_vis(*VIS, RVIS, DEMI)
    x, z = VIS[0] + 0.55, VIS[1] + 1.15
    tabouret(s, x, z, 0.42, 0x8C2B30, 0x5A3826)
    livre(s, x + 0.02, 0.43, z, 0.4, 0x3E6B4E, (0.18, 0.04, 0.25))
    s.tour((x - 0.62, 0, z + 0.30), [(0.0, 0.0), (0.09, 0.0), (0.08, 0.02), (0.05, 0.16), (0.055, 0.17), (0.0, 0.17)], 0xB8683F, 10, POTERIE)       # une réserve de biscuits
    with repere_mur(s, cage[11], cage[12]):
        s.boite((0.35, 1.55, 0.02), (0.56, 0.26, 0.025), 0x7E2B33, style=BOIS)
        s.ecriteau("OCCUPÉ", (0.35, 1.55, 0.04), 0.0, 20, 0xF4E4B8)
    for k, y, mot in ((5, 2.75, "Marche 9 :\ntout va bien."), (10, 4.75, "Marche 17 :\nle beau-père\nsouffle ici."), (5, 6.90, "Marche 33 :\nil demande\nsi c'est loin."), (11, 9.10, "Marche 43 :\nil dit qu'il aime\nbien marcher.")):
        with repere_mur(s, cage[k], cage[k + 1]):
            s.boite((0.35, y, 0.012), (0.52, 0.36, 0.012), 0xF4ECD8, biseau=0.0)
            s.ecriteau(mot, (0.35, y, 0.022), 0.0, 11, 0x4A2A22)
    for k, y in ((3, 2.1), (13, 6.55), (6, 9.6)):
        with repere_mur(s, cage[k if k != 3 else 1], cage[(k if k != 3 else 1) + 1]):
            torche(s, 0.35, y + 0.35, 0.0, 0.0, 7.0, 0.4)


CARTELS_BELLIGAN = [
    (2.35, 0.0, 1.25, math.pi, "Manoir de Belligan", "Sa charpente date de 1440 à 1450.\nBâti pour Ferry de Vaudémont, gendre\ndu roi René ? On le suppose."),
    (5.55, 0.0, 0.95, math.pi, "Le dîner du dimanche", "Au bout, le trône du beau-père.\nEn face, le tabouret du gendre.\nLa distance est réglementaire."),
    (2.65, 0.0, 5.75, -2.6, "Bulgnéville, 2 juillet 1431", "René y perd la bataille et la liberté.\nLe vainqueur : le père du gendre.\nOn en reparle à chaque repas."),
    (2.45, 0.0, -1.95, 0.0, "Bouquet de station-service", "Œillets, feuillage, code-barres.\nAcheté à 19 h 58 pour un dîner\nà 20 heures."),
    (4.55, 0.0, -1.95, 0.0, "La bouteille à 4,90", "L'étiquette du prix est restée.\nLe beau-père l'a lue à voix haute.\nDeux fois."),
    (7.05, 0.0, 1.25, -math.pi / 2 - 0.3, "La cravate du premier dîner", "Soie, beurre blanc.\nNe pas frotter : c'est comme ça\nqu'elle s'est étalée."),
    (1.55, 0.0, -6.55, math.pi / 2, "La vaisselle", "« Laissez, je m'en occupe. »\nPhrase dite 212 fois.\nAssiettes lavées à ce jour : zéro."),
    (2.15, 0.0, -4.65, 0.35, "Le gratin de belle-maman", "« Vous en reprendrez bien ? »\nOn ne dit pas non. On dit\n« un tout petit peu ». Erreur."),
    (6.95, 0.0, -1.75, -math.pi / 2 + 0.5, "Laurent Davy", "Il achète Belligan en 1597, devient\nmaire d'Angers en 1606, et fait poser\nses armes au-dessus de l'escalier."),
    (6.55, B1, 0.75, -math.pi / 2, "Les peintures de l'étage", "Les vraies, découvertes pendant des\ntravaux, sont classées depuis 1948.\nCelles-ci sont des pantoufles."),
    (3.4, B1, -1.55, 0.0, "La galerie des beaux-pères", "Six portraits, un seul regard.\nPlacez-vous où vous voulez :\nils ne sont pas convaincus."),
    (1.70, B1, 1.80, math.pi, "La demande", "Le gendre parle depuis quarante\nminutes. Le beau-père est en plâtre.\nÇa ne change pas grand-chose."),
    (2.05, B1, 5.75, -2.4, "Iolanta, 1892", "Tchaïkovski met la famille en opéra :\nYolande soprano, Vaudémont ténor,\net le roi René, voix de basse."),
    (6.0, B1, 5.75, math.pi, "La télécommande", "Velours, sept boutons, piles neuves.\nChacun sait où elle est.\nPersonne n'y touche."),
    (4.75, B1, -5.35, 0.6, "Le berceau de René II", "Né à Angers en 1451, fils de Ferry.\nLe gendre lui donne le prénom\ndu beau-père. Coup de maître."),
    (6.35, B1, -6.75, -math.pi / 2 - 0.7, "Le miroir des répétitions", "Il a répété trois heures.\nPuis la porte s'est ouverte,\net il a dit « pardon »."),
    (5.75, B2, -1.65, -math.pi / 2, "La charpente", "On a compté les cernes de ses bois :\nabattus entre 1440 et 1450.\nElle a vu passer bien des gendres."),
    (3.8, B2, -7.55, 0.0, "Les cadeaux refusés", "« Il ne fallait pas. »\nIci, c'était vrai.\nDouze services à fondue."),
    (2.75, B2, 1.75, -2.5, "Les brouillons", "Quarante-sept lettres au beau-père,\njamais envoyées. La meilleure :\n« Cher René, ça va ? »"),
    (5.15, B2, 5.85, math.pi, "L'armoire en kit", "Montée en neuf heures, sans la notice,\npour faire plaisir. Il reste\nquarante-trois vis."),
    (2.75, B2, 5.95, math.pi / 2, "Le lit d'appoint", "« Tu verras, on y dort très bien. »\nLa barre passe au milieu du dos.\nElle est d'époque."),
]


def belligan(s):
    manoir_belligan(s)
    with s.ici((0, 0, OZ)):
        porte_chateau(s, 0.0, 2.5, 1.5)
        _salle_basse(s)
        _cuisine(s)
        _dans_la_vis(s)
        with s.ici((0, B1, 0)):
            _etage_noble(s)
            _chambre(s)
        with s.ici((0, B2, 0)):
            _galetas(s)
        with repere_mur(s, (BL, BS), (BL, BN)):                    # les armes de Laurent Davy, au-dessus de l'escalier
            ecu(s, (VIS[1] - BS, 2.72, 0.05), (1, 0, 0), HAUT, 0.55, 0x3E6B4E, OR_ANCIEN)
        for x, y, z, a, titre, texte in CARTELS_BELLIGAN:
            with s.ici((0, y, 0)):
                cartel(s, x, z, a, titre, texte)
