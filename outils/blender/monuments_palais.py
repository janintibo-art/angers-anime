"""Deux grandes maisons d'Angers que l'on visite sur deux étages (voir salles.py), bâties d'après leurs plans publiés : l'ancien
palais des évêques, et la grande maison des Halles, ancien hôtel de ville devenu Muséum.

Les plans viennent des dossiers de l'Inventaire du patrimoine publiés par la ville (voir outils/monuments/SOURCES.md) : ils
donnent la disposition et les cotes, rien n'en est copié. Ce qu'on y expose est inventé. Comme dans monuments.py, chaque
bâtiment est dessiné dans son propre repère, puis glissé pour que sa porte tombe sur le mur x = 0 de la salle.
Un étage est une dalle solide ; un escalier est une suite de volées et de paliers, que l'on monte à pied (atelier.rampe).
"""
import math

import numpy as np

import betes
from demeures import assiette, coupe
from logis import banc, tonneau
from monuments import *  # noqa: F401,F403
from monuments import _long
from monuments_sud import jours_hauts, niche_profonde, passage, porte_close

GRANIT, CHENE_SOMBRE, OCRE, ROUGE_PEINT = 0xA9A6A4, 0x5A3E28, 0xD8A24A, 0xA8402E


# --- Bâtir un étage -------------------------------------------------------------------------------------------------------------

def sol_plat(s, pts, y, coul, style=DALLES):
    """Un sol à la hauteur y (contour (x, z), en tournant de +x vers +z) ; le jeu y lira la lumière des personnages."""
    s.poly([(z, x) for x, z in pts], (0, y, 0), (0, 0, 1), (1, 0, 0), coul, style)
    s.lots[-1]["est_sol"] = True


def plafond_plat(s, pts, y, coul, style=UNI):
    s.poly(pts, (0, y, 0), (1, 0, 0), (0, 0, 1), coul, style)


def voute_aretes(s, coins, y0, haut, coul, style=PIERRE, brise=0.35, nu=10, nv=8, arcs=None, r=0.10):
    """Une voûte d'arêtes brisée sur une travée à quatre coins (x, z), donnés en tournant de +x vers +z : elle naît à y0 aux coins
    et monte de `haut`. `arcs` : la couleur des arcs de pierre qui la bordent, ou rien."""
    c = [np.array(k, float) for k in coins]

    def arc(u):
        u = min(1.0, abs(u))
        e = brise
        return math.sqrt(max(0.0, (1 + e) ** 2 - (u + e) ** 2)) / math.sqrt((1 + e) ** 2 - e * e)

    def p(u, v):
        a, b = (u + 1) / 2, (v + 1) / 2
        q = c[0] * (1 - a) * (1 - b) + c[1] * a * (1 - b) + c[2] * a * b + c[3] * (1 - a) * b
        return np.array([q[0], y0 + haut * max(arc(u), arc(v)), q[1]])
    la, lb = float(np.linalg.norm(c[1] - c[0])), float(np.linalg.norm(c[3] - c[0]))
    assises = lambda large, long: (lambda t, k: ((t - 0.5) * k * large, k * (long / 2 + haut * 0.6)))      # des rangs de pierre parallèles au mur
    for sens in (-1, 1):
        s.nappe(lambda t, k, c_=sens: p((2 * t - 1) * k, c_ * k), nu, nv, coul, style, carte=True, envers=sens < 0, uv=assises(la, lb))
        s.nappe(lambda t, k, c_=sens: p(c_ * k, (2 * t - 1) * k), nu, nv, coul, style, carte=True, envers=sens > 0, uv=assises(lb, la))
    if arcs is not None:
        for sens in (-1, 1):
            s.tube([p(t, sens * 0.99) - [0, r * 0.4, 0] for t in np.linspace(-1, 1, 19)], r, arcs, 6, UNI, bouts=False)
            s.tube([p(sens * 0.99, t) - [0, r * 0.4, 0] for t in np.linspace(-1, 1, 19)], r, arcs, 6, UNI, bouts=False)


def pied_de_voute(s, x, z, y0, haut, k=1.0):
    """Là où une voûte basse descend sur sa colonne : deux cylindres que la caméra ne traverse pas."""
    s.colonne_solide(x, y0 + haut * 0.35, z, 0.62 * k, haut * 0.65)
    s.colonne_solide(x, y0 + haut * 0.72, z, 1.25 * k, haut * 0.28)


def volee(s, pied, vers, long, monte, large, nb, coul=0xD6CCB8, style=PIERRE, nez=0.03):
    """Une volée d'escalier : `pied` = (x, y, z), le milieu de sa première arête ; `vers` = (dx, dz), le sens où elle monte.
    Des marches pleines, leur dessous en pente, et la rampe solide que l'on monte."""
    angle = math.atan2(vers[0], vers[1])
    h, g = monte / nb, long / nb
    with s.ici(pied, angle):
        for k in range(nb):
            dessous = 0.05 if k else 0.0                 # chaque marche s'enfonce un peu dans celle d'avant : aucun jour entre elles
            s.boite((0, h * (k + 0.5) - dessous / 2, g * (k + 0.5) - nez / 2), (large, h + dessous, g + nez), coul, style=style, sans="yxX", biseau=0.012, carte=False)
        s.rect((-large / 2, -0.24, 0), (large, 0, 0), (0, monte, long), fonce(coul, 0.1), style)
        s.rampe((0, 0, 0), (0, monte, long), large)


def palier(s, x0, x1, z0, z1, y, coul=0xD6CCB8, style=DALLES, epais=0.30, compte=False):
    """Un palier : sa dalle solide. `compte` : on y lit la lumière des personnages."""
    s.boite(((x0 + x1) / 2, y - epais / 2, (z0 + z1) / 2), (x1 - x0, epais, z1 - z0), coul, style=style, biseau=0.0, sans="Y")
    sol_plat(s, [(x0, z0), (x1, z0), (x1, z1), (x0, z1)], y, coul, style)
    if not compte:
        s.lots[-1]["est_sol"] = False
    s.solide(((x0 + x1) / 2, y - epais / 2, (z0 + z1) / 2), (x1 - x0, epais, z1 - z0))


def garde_corps(s, points, y, coul=0xD6CCB8, h=1.0, bois=False):
    """Une balustrade solide le long d'une suite de points (x, z)."""
    for (x0, z0), (x1, z1) in zip(points[:-1], points[1:]):
        long = math.hypot(x1 - x0, z1 - z0)
        with s.ici(((x0 + x1) / 2, y, (z0 + z1) / 2), math.atan2(-(z1 - z0), x1 - x0)):
            s.boite((0, h - 0.05, 0), (long, 0.10, 0.20 if not bois else 0.12), clair(coul, 0.05), style=BOIS if bois else UNI)
            s.boite((0, 0.06, 0), (long, 0.12, 0.18 if not bois else 0.10), coul, style=BOIS if bois else UNI)
            nb = max(2, int(long / 0.24))
            for k in range(nb):
                x = -long / 2 + long * (k + 0.5) / nb
                if bois:
                    s.tour((x, 0.1, 0), [(0.030, 0.0), (0.042, 0.12), (0.020, 0.30), (0.036, 0.55), (0.024, h - 0.2)], coul, 7, BOIS)
                else:
                    s.tour((x, 0.1, 0), [(0.05, 0.0), (0.075, 0.18), (0.035, 0.42), (0.035, 0.52), (0.055, h - 0.2)], coul, 8, UNI)
            s.solide((0, h / 2 + 0.1, 0), (long, h + 0.2, 0.16))


def torche(s, x, y, z, angle=0.0, force=16.0, perso=0.5):
    """Une torche dans son anneau de fer, contre un mur (elle regarde vers +z quand l'angle est nul)."""
    with s.ici((x, y, z), angle):
        s.boite((0, -0.10, 0.02), (0.09, 0.26, 0.04), FER, style=METAL)
        s.tube([(0, -0.16, 0.03), (0, -0.14, 0.16)], 0.014, FER, 5, METAL)
        s.tube([(0, -0.34, 0.12), (0, 0.10, 0.20)], [0.022, 0.034], 0x6A4630, 7, BOIS)
        s.tour((0, 0.08, 0.20), [(0.036, 0.0), (0.055, 0.03), (0.048, 0.10), (0.0, 0.12)], 0x2A2220, 8, UNI)
        s.flamme((0, 0.16, 0.20), 0.17)
        s.lampe((0, 0.32, 0.34), force, 0xFFA650, 0.09, perso=perso)


def banniere(s, x, y, z, angle=0.0, large=1.1, haut=3.4, fond=AZUR, bord=OR_ANCIEN, motif="lis"):
    """Une longue bannière pendue à sa hampe, à queue d'aronde ; `y` : le haut."""
    with s.ici((x, y, z), angle):
        s.tube([(-large / 2 - 0.12, 0, 0.09), (large / 2 + 0.12, 0, 0.09)], 0.022, OR_ANCIEN, 7, OR)
        for c in (-1, 1):
            s.boule((c * (large / 2 + 0.13), 0, 0.09), 0.045, OR_ANCIEN, 8, 6, OR)
        pli = lambda u, v: 0.075 + 0.018 * math.sin(u * 9.0) * (0.3 + v)
        fin = lambda u: haut - 0.42 * (1 - abs(2 * u - 1))
        s.nappe(lambda u, v: (large * (u - 0.5), -fin(u) * v, pli(u, v)), 14, 10, fond, TISSU, carte=True, envers=True)
        for c in (-1, 1):
            u0, u1 = (0.0, 0.07) if c < 0 else (0.93, 1.0)
            s.nappe(lambda t, v: (large * (u0 + (u1 - u0) * t - 0.5), -fin(u0 + (u1 - u0) * t) * v, pli(u0 + (u1 - u0) * t, v) + 0.006), 1, 10, bord, TISSU, carte=False, envers=True)
        if motif == "lis":
            for k in range(3):
                lis(s, (0, -0.65 - 0.85 * k, 0.11), (1, 0, 0), HAUT, 0.55)
        elif motif == "croix":
            s.boite((0, -haut * 0.42, 0.11), (0.14, haut * 0.52, 0.02), bord, style=OR)
            s.boite((0, -haut * 0.32, 0.11), (large * 0.6, 0.14, 0.02), bord, style=OR)
        elif motif == "clefs":
            for c in (-1, 1):
                with s.ici((0, -haut * 0.42, 0.11), base=rot((0, 0, 1), c * 0.62)):
                    s.tube([(0, -0.62, 0), (0, 0.42, 0)], 0.035, bord, 7, OR)
                    s.tube([(0.13 * math.cos(t), 0.54 + 0.13 * math.sin(t), 0) for t in np.linspace(0, math.tau, 13)[:-1]], 0.03, bord, 6, OR, True)
                    s.boite((0.11, -0.52, 0), (0.20, 0.16, 0.03), bord, style=OR)


# --- L'ancien palais des évêques ----------------------------------------------------------------------------------------------------

Y1 = 6.0                     # le sol de l'étage
Y2 = 13.4                    # le plafond de la salle synodale
PHI = math.radians(7.2)      # les deux ailes ne sont pas d'équerre
E_LONG = 12.5                # la salle basse : 25 m de long, 8,6 m de large
E_LARGE = 8.6


def du_travers(a, b):
    """Du repère de l'aile du nord (a le long de l'aile, b vers la salle basse) à celui de la salle basse."""
    c, d = math.cos(PHI), math.sin(PHI)
    return (E_LARGE / 2 + a * c - b * d, -E_LONG + a * d + b * c)


def aile_nord(s):
    return s.ici((E_LARGE / 2, 0, -E_LONG), -PHI)


def sur_l_aile(x, b):
    """Où la droite x = constante de la salle coupe la ligne b de l'aile du nord."""
    a = (x - E_LARGE / 2 + b * math.sin(PHI)) / math.cos(PHI)
    return du_travers(a, b)


def palais_eveques(s):
    """D'après les plans de 1952 et la coupe de 1693 : deux ailes en T. En bas, la salle basse (25 m sur 8,6, quatre colonnes au
    milieu, dix travées voûtées d'arêtes) et les écuries en travers (21,1 m sur 6,2) ; au-dessus, la grande salle (26,8 m sur 11,4)
    et son bras (23,4 m sur 9,4), ouverts l'un sur l'autre par trois arcades comme au Moyen Âge ; au coin, l'escalier."""
    oz = 27.5
    pierre, enduit, blanc = 0xE6DCC6, 0xEFE6D2, 0xF3ECDC
    B = du_travers
    nord, sud = -E_LONG, E_LONG
    x0, x1, zs = -1.4, 10.0, 13.1                         # les murs de la grande salle, plus minces que ceux du bas
    P1, P2 = sur_l_aile(x0, -2.0), sur_l_aile(x1, -2.0)
    tx0, tx1, tz0, tz1 = -8.7, -2.5, 9.0, 15.6            # la cage de l'escalier
    contour = [B(-12.3, -11.4), B(11.1, -11.4), B(11.1, -2.0), P2, (x1, zs), (x0, zs), (x0, 10.75), (tx1, 10.75), (tx1, tz1), (tx0, tz1), (tx0, tz0), (tx1, tz0), (tx1, 9.25), (x0, 9.25), P1, B(-12.3, -2.0)]
    with s.ici((0, 0, oz)):
        s.fiche["contour"] = [[round(float(x), 3), round(float(z + oz), 3)] for x, z in contour]
        s.fiche.update(milieu=oz, hauteur=Y2 + 0.1, soleil=[0.62, -0.62, -0.48])
        s.soleil((0.62, -0.62, -0.48), 3.8, 0xFFEFD2, angle=0.012)

        # --- La salle basse -------------------------------------------------------------------------------------------------
        n0, n1 = B(-E_LARGE / 2 / math.cos(PHI), 0), B(E_LARGE / 2 / math.cos(PHI), 0)      # le mur du nord, un peu de travers
        n0, n1 = (0.0, n0[1]), (E_LARGE, n1[1])
        haut_mur = 5.62
        sol_plat(s, [n0, n1, (E_LARGE, sud), (0, sud)], 0.0, 0xD9CDB4, DAMIER)
        jour = (2.0, 4.0, 0.62, 2)
        ouest = [sud - z for z in (-10.0, -5.0, 5.0)]
        face(s, (0, sud), n0, 0, haut_mur, pierre, trous=[(m, *jour) for m in ouest], arcs=[(sud - 10.0, 1.5, 2.55, 2)])
        jours_hauts(s, (0, sud), n0, ouest, jour, 1.1, 34.0, pierre)
        passage(s, (0, sud), n0, sud - 10.0, 1.5, 2.55, 2, 2.5, pierre)
        est = [z - n1[1] for z in (-10.0, -5.0, 0.0, 5.0, 10.0)]
        grand_jour = (1.5, 4.1, 0.95, 2)
        face(s, n1, (E_LARGE, sud), 0, haut_mur, pierre, trous=[(est[k], *grand_jour) for k in (0, 1, 3, 4)])
        jours_hauts(s, n1, (E_LARGE, sud), [est[k] for k in (0, 1, 3, 4)], grand_jour, 0.9, 30.0, pierre)
        face(s, (E_LARGE, sud), (0, sud), 0, haut_mur, pierre)
        k0 = E_LARGE / 2 / math.cos(PHI)
        passes = [(k0 - 1.3, 1.9, 2.7, 2), (k0 + 3.1, 1.9, 2.7, 2)]
        face(s, n0, n1, 0, haut_mur, pierre, arcs=passes)
        for m, l, h, c in passes:
            passage(s, n0, n1, m, l, h, c, 2.33, pierre)
        y0, haut = 2.55, 2.95
        xs = (0.0, E_LARGE / 2, E_LARGE)
        zs_ = [None, -7.5, -2.5, 2.5, 7.5, sud]
        for i in range(2):
            for k in range(5):
                if k == 0:
                    a, b = (n0, ((n0[0] + n1[0]) / 2, (n0[1] + n1[1]) / 2)) if i == 0 else (((n0[0] + n1[0]) / 2, (n0[1] + n1[1]) / 2), n1)
                else:
                    a, b = (xs[i], zs_[k]), (xs[i + 1], zs_[k])
                voute_aretes(s, [a, b, (xs[i + 1], zs_[k + 1]), (xs[i], zs_[k + 1])], y0, haut, enduit, PIERRE, 0.30)
        for z in (-7.5, -2.5, 2.5, 7.5):
            colonne(s, E_LARGE / 2, z, y0 + 0.05, 0.27, 0xE2D6BE, 0.42, 0.55, 14)
            pied_de_voute(s, E_LARGE / 2, z, y0, haut)
            for x in (0.0, E_LARGE):
                colonne(s, x, z, y0 + 0.05, 0.20, 0xE2D6BE, 0.42, 0.45, 12, solide=False)
                s.colonne_solide(x, 0, z, 0.26, y0)
                pied_de_voute(s, x, z, y0, haut)

        # --- Les écuries, en travers -------------------------------------------------------------------------------------------
        with aile_nord(s):
            bs, bn, ae, ao = -2.33, -8.53, 10.0, -11.1
            sol_plat(s, [(ao, bn), (ae, bn), (ae, bs), (ao, bs)], 0.0, 0xB9AE9C, DALLES)
            for m, l, h, c in passes:                       # le sol des deux passages
                a = m - k0
                sol_plat(s, [(a - l / 2, bs), (a + l / 2, bs), (a + l / 2, 0.0), (a - l / 2, 0.0)], 0.0, 0xC8BCA6, DALLES)
            face(s, (ae, bs), (ao, bs), 0, 5.3, pierre, arcs=[(ae - (m - k0), l, h, c) for m, l, h, c in passes])
            petits = (2.1, 3.7, 0.75, 2)
            places = [2.0, 6.15, 14.5, 18.7]
            face(s, (ao, bn), (ae, bn), 0, 5.3, pierre, trous=[(m, *petits) for m in places])
            jours_hauts(s, (ao, bn), (ae, bn), places, petits, 0.9, 26.0, pierre)
            face(s, (ae, bn), (ae, bs), 0, 5.3, pierre, trous=[(3.1, 1.8, 3.9, 1.1, 2)])
            jours_hauts(s, (ae, bn), (ae, bs), [3.1], (1.8, 3.9, 1.1, 2), 0.9, 30.0, pierre)
            face(s, (ao, bs), (ao, bn), 0, 5.3, pierre)
            bm = (bs + bn) / 2
            piles = [5.7, 1.6, -2.6, -6.6]
            bords = [ae] + piles + [ao]
            for g, d in zip(bords[1:], bords[:-1]):
                for q0, q1 in ((bn, bm), (bm, bs)):
                    voute_aretes(s, [(g, q0), (d, q0), (d, q1), (g, q1)], 2.45, 2.55, enduit, PIERRE, 0.10, 8, 6)
            for a in piles:
                colonne(s, a, bm, 2.5, 0.20, GRANIT, 0.62, 0.42, 12)
                pied_de_voute(s, a, bm, 2.45, 2.55, 0.8)
                for b in (bn, bs):
                    colonne(s, a, b, 2.5, 0.16, 0xD8CCB6, 0.42, 0.40, 10, solide=False)
                    pied_de_voute(s, a, b, 2.45, 2.55, 0.8)
            # Ce que l'on ne traverse pas, entre les deux salles et autour des écuries.
            jambe = lambda a0, a1, b0, b1, y_0=0.0, y_1=Y1 - 0.4: s.solide(((a0 + a1) / 2, (y_0 + y_1) / 2, (b0 + b1) / 2), (a1 - a0, y_1 - y_0, b1 - b0))
            bord = sorted((m - k0, l, h) for m, l, h, c in passes)
            g = -12.3
            for a, l, h in bord:
                jambe(g, a - l / 2, bs, 0.0)
                jambe(a - l / 2, a + l / 2, bs, 0.0, h, Y1 - 0.4)
                g = a + l / 2
            jambe(g, 11.1, bs, 0.0)
            jambe(-12.3, 11.1, -11.4, bn)
            jambe(-12.3, ao, bn, bs)
            jambe(ae, 11.1, bn, bs)

        # --- L'escalier : quatre volées autour d'un noyau ----------------------------------------------------------------------
        w = 2.0
        nx0, nx1, nz0, nz1 = tx0 + w, tx1 - w, tz0 + w, tz1 - w                     # le noyau
        p_esc, marche = 0xE3D8C2, 0xD9CEB8
        haut_cage, appui = Y1 + 5.6, Y1 + 1.02                                      # le noyau s'arrête à hauteur d'appui, sous la voûte
        sol_plat(s, [(tx1 - w, tz0), (tx1, tz0), (tx1, tz0 + w), (tx1 - w, tz0 + w)], 0.0, 0xCFC3AC, DALLES)
        sol_plat(s, [(tx1, 9.25), (0.0, 9.25), (0.0, 10.75), (tx1, 10.75)], 0.0, 0xCFC3AC, DALLES)
        h1, h2, h3 = Y1 * 2.6 / 9.6, Y1 * 4.8 / 9.6, Y1 * 7.4 / 9.6
        ex, oy = tx1 - w / 2, tx0 + w / 2                                           # le milieu des volées de l'est et de l'ouest
        volee(s, (ex, 0.0, nz0), (0, 1), nz1 - nz0, h1, w, 9, marche)
        palier(s, nx1, tx1, nz1, tz1, h1, marche)
        volee(s, (nx1, h1, tz1 - w / 2), (-1, 0), nx1 - nx0, h2 - h1, w, 8, marche)
        palier(s, tx0, nx0, nz1, tz1, h2, marche)
        volee(s, (oy, h2, nz1), (0, -1), nz1 - nz0, h3 - h2, w, 9, marche)
        palier(s, tx0, nx0, tz0, nz0, h3, marche)
        volee(s, (nx0, h3, tz0 + w / 2), (1, 0), nx1 - nx0, Y1 - h3, w, 8, marche)
        palier(s, nx1, tx1, tz0, nz0, Y1, marche, compte=True)
        # Les murs de la cage et ceux du noyau.
        face(s, (tx1, tz0), (tx1, tz1), 0, haut_cage, p_esc, trous=[(1.0, Y1 + 0.03, Y1 + 2.65, 1.5, 2)], arcs=[(1.0, 1.5, 2.55, 2)])
        fen_s, fen_o = (h1 + 2.2, h1 + 4.6, 1.1, 2), (h2 + 1.6, h2 + 4.2, 1.2, 2)
        face(s, (tx1, tz1), (tx0, tz1), 0, haut_cage, p_esc, trous=[(3.1, *fen_s)])
        jours_hauts(s, (tx1, tz1), (tx0, tz1), [3.1], fen_s, 0.7, 40.0, p_esc)
        face(s, (tx0, tz1), (tx0, tz0), 0, haut_cage, p_esc, trous=[(3.3, *fen_o)])
        jours_hauts(s, (tx0, tz1), (tx0, tz0), [3.3], fen_o, 0.7, 40.0, p_esc)
        fen_n = (Y1 + 0.9, Y1 + 3.3, 1.1, 2)
        face(s, (tx0, tz0), (tx1, tz0), 0, haut_cage, p_esc, trous=[(3.1, *fen_n)])
        jours_hauts(s, (tx0, tz0), (tx1, tz0), [3.1], fen_n, 0.7, 34.0, p_esc)
        for a, b in (((nx1, nz1), (nx1, nz0)), ((nx0, nz1), (nx1, nz1)), ((nx0, nz0), (nx0, nz1)), ((nx1, nz0), (nx0, nz0))):
            face(s, a, b, 0, appui, p_esc)
        for x in (nx0, nx1):
            for z in (nz0, nz1):
                s.tube([(x, 0, z), (x, appui, z)], 0.11, clair(p_esc, 0.08), 9, UNI, bouts=False)
        s.boite(((nx0 + nx1) / 2, appui + 0.06, (nz0 + nz1) / 2), (nx1 - nx0 + 0.30, 0.12, nz1 - nz0 + 0.30), clair(p_esc, 0.06), style=PIERRE, sans="y", biseau=0.03)
        s.solide(((nx0 + nx1) / 2, appui / 2, (nz0 + nz1) / 2), (nx1 - nx0, appui, nz1 - nz0))
        voute(s, tx0, tx1, tz0, tz1, Y1 + 2.9, 2.2, 0.35, 0xEFE6D2, 0xD8CBB0, 0.11)
        for x in (tx0 + 0.12, tx1 - 0.12):                                          # les nervures tombent sur quatre culots
            for z in (tz0 + 0.12, tz1 - 0.12):
                s.tour((x, Y1 + 2.28, z), [(0.0, 0.0), (0.05, 0.03), (0.09, 0.22), (0.20, 0.44), (0.22, 0.50), (0.22, 0.64), (0.0, 0.64)], clair(p_esc, 0.06), 9, UNI)
        s.solide(((tx0 + tx1) / 2, haut_cage + 0.4, (tz0 + tz1) / 2), (tx1 - tx0, 0.4, tz1 - tz0))
        # Sous la dernière volée, le mur du cachot ; dessous, tout est plein.
        niche_profonde(s, (nx1, nz0), (nx1, tz0), 1.0, 1.2, 2.0, 1.5, fonce(p_esc, 0.12), None, cintre=2)
        face(s, (nx1, nz0), (nx1, tz0), 0, Y1 - 0.28, fonce(p_esc, 0.05), arcs=[(1.0, 1.2, 2.0, 2)])
        s.solide(((nx0 + nx1) / 2, 2.1, tz0 + w / 2), (nx1 - nx0, 4.2, w))
        # La volée qui ne mène nulle part : quatre marches, et le vide.
        volee(s, (ex, Y1, nz0), (0, 1), 1.12, 0.70, w, 4, marche)
        garde_corps(s, [(nx1, nz0 + 1.14), (tx1, nz0 + 1.14)], Y1 + 0.70, 0x6A4630, 0.95, bois=True)
        # Le passage du haut, vers la grande salle.
        sol_plat(s, [(tx1, 9.25), (x0, 9.25), (x0, 10.75), (tx1, 10.75)], Y1, marche, DALLES)
        s.lots[-1]["est_sol"] = False
        with s.ici((0, Y1, 0)):
            passage(s, (x0, zs), P1, zs - 10.0, 1.5, 2.65, 2, 1.1, pierre)

        # --- Le gros des murs du bas, et le plancher de l'étage --------------------------------------------------------------------
        plein = lambda xa, xb, za, zb, ya=0.0, yb=Y1 - 0.4: s.solide(((xa + xb) / 2, (ya + yb) / 2, (za + zb) / 2), (xb - xa, yb - ya, zb - za))
        plein(x0, 0.0, P1[1] - 0.2, 9.25)
        plein(x0, 0.0, 10.75, zs)
        plein(tx1, 0.0, 9.25, 10.75, 2.55, Y1 - 0.35)
        plein(E_LARGE, x1, P2[1] - 1.4, zs)
        plein(x0, x1, sud, zs)
        plein(x0, x1, P1[1], zs, Y1 - 0.35, Y1)
        plein(tx1, x0, 9.25, 10.75, Y1 - 0.35, Y1)
        with aile_nord(s):
            s.solide((-0.6, Y1 - 0.175, -5.7), (23.4, 0.35, 11.4))

        # --- La grande salle, à l'étage ----------------------------------------------------------------------------------------------
        A1, A2 = sur_l_aile(x0, -0.83), sur_l_aile(x1, -0.83)
        sol_plat(s, [A1, A2, (x1, zs), (x0, zs)], Y1, 0xC98A5E, TOMETTES)
        baie = (Y1 + 0.55, Y1 + 3.30, 1.25, 2)
        a, b = (x0, zs), A1
        claire = [zs - z for z in (6.0, 4.0, 1.0, -1.0, -4.0, -6.0, -9.0, -11.0)]
        face(s, a, b, Y1, Y2, blanc, trous=[(m, *baie) for m in claire], arcs=[(zs - 10.0, 1.5, 2.65, 2)])
        jours_hauts(s, a, b, claire, baie, 1.0, 20.0, blanc)
        for m in claire:
            claveaux(s, a, b, m, 1.25, Y1 + 3.30, ROUGE_PEINT, OCRE, 0.34, 11)
        claveaux(s, a, b, zs - 10.0, 1.5, Y1 + 2.65, ROUGE_PEINT, OCRE, 0.34, 13)
        for z in (7.6, 5.0, 2.5, 0.0, -2.5, -5.0, -7.5, -10.0):
            colonne(s, x0 + 0.02, z, 2.85, 0.13, 0xE4C98E, 0.35, 0.42, 10, y=Y1, solide=False)
        a, b = A2, (x1, zs)
        haute = (Y1 + 2.4, Y1 + 5.2, 0.95, 2)
        jumelles = [z - A2[1] for z in (-8.6, -7.4, -0.6, 0.6, 7.0)]
        face(s, a, b, Y1, Y2, blanc, trous=[(m, *haute) for m in jumelles])
        jours_hauts(s, a, b, jumelles, haute, 0.9, 19.0, blanc)
        for m in jumelles:
            claveaux(s, a, b, m, 0.95, Y1 + 5.2, ROUGE_PEINT, OCRE, 0.24, 9)
        a, b = (x1, zs), (x0, zs)
        gauche_droite = [x1 - 7.9, x1 - 1.0]
        large_s = (Y1 + 2.7, Y1 + 5.4, 1.1, 2)
        face(s, a, b, Y1, Y2, blanc, trous=[(m, *large_s) for m in gauche_droite] + [(x1 - 7.9, Y1 + 1.05, Y1 + 1.75, 1.7, 0)])
        jours_hauts(s, a, b, gauche_droite, large_s, 0.8, 17.0, blanc)
        for m in gauche_droite:
            claveaux(s, a, b, m, 1.1, Y1 + 5.4, ROUGE_PEINT, OCRE, 0.28, 9)
        # Le mur aux trois arcades, et ses deux grosses colonnes.
        with aile_nord(s):
            ga, gb = (A1[0], A1[1]), (A2[0], A2[1])
            long = math.hypot(gb[0] - ga[0], gb[1] - ga[1])
        demi = long / 2
        ouv, pile = 3.1, 0.62
        centres = [demi - ouv - pile, demi, demi + ouv + pile]
        da, db = np.array(sur_l_aile(x0, -1.415)), np.array(sur_l_aile(x1, -1.415))
        dir_ = (db - da) / np.linalg.norm(db - da)
        bout = 0.12
        mur_epais(s, da - dir_ * bout, db + dir_ * bout, 1.17, Y2, blanc, arcs=[(m + bout, ouv, Y1 + 5.0, 2) for m in centres], y0=Y1, solide=False)
        for m in centres:
            claveaux(s, A1, A2, m, ouv, Y1 + 5.0, ROUGE_PEINT, OCRE, 0.42, 21)
            claveaux(s, P2, P1, long - m, ouv, Y1 + 5.0, ROUGE_PEINT, OCRE, 0.42, 21)
        travers = np.array([-dir_[1], dir_[0]])
        for c in (-1, 1):
            q = da + dir_ * (demi + c * (ouv + pile) / 2)
            for t in (-1, 1):
                e = q + travers * t * 0.60
                colonne(s, e[0], e[1], 3.48, 0.21, 0xE8D8B4, 0.5, 0.55, 14, y=Y1, solide=False)
            s.solide((q[0], (Y1 + Y2) / 2, q[1]), (pile, Y2 - Y1, 1.62), -PHI)
        for m0, m1 in ((0.0, demi - 1.5 * ouv - pile), (demi + 1.5 * ouv + pile, long)):
            q = da + dir_ * (m0 + m1) / 2
            s.solide((q[0], (Y1 + Y2) / 2, q[1]), (m1 - m0, Y2 - Y1, 1.17), -PHI)
        q = da + dir_ * demi
        s.solide((q[0], (Y1 + 5.0 + Y2) / 2, q[1]), (long, Y2 - Y1 - 5.0, 1.17), -PHI)
        plafond_plat(s, [P1, P2, (x1, zs), (x0, zs)], Y2, 0x7A5236, BOIS)
        poutres(s, x0, x1, -12.2, zs, Y2, 1.15, "x", 0x8A5A3A, 0.30, 0.24)
        for z in np.arange(-11.0, 13.0, 2.3):                       # un filet peint sous une poutre sur deux
            s.boite(((x0 + x1) / 2, Y2 - 0.305, z), (x1 - x0, 0.012, 0.10), OCRE, sans="xXY", biseau=0.0)
        for ga, gb in (((x0, zs), A1), (A2, (x1, zs)), ((x1, zs), (x0, zs))):           # la frise, sous le plafond
            lg = _long(ga, gb)[2]
            with repere_mur(s, ga, gb):
                s.boite((lg / 2, Y2 - 0.62, 0.05), (lg, 0.52, 0.10), 0x7E2B33, sans="xXz")
                s.boite((lg / 2, Y2 - 0.33, 0.07), (lg, 0.08, 0.16), OR_ANCIEN, style=OR, sans="xXz")
                s.boite((lg / 2, Y2 - 0.90, 0.06), (lg, 0.06, 0.12), OR_ANCIEN, style=OR, sans="xXz")
                for k in range(int(lg / 0.9)):
                    s.tour((0.45 + 0.9 * k, Y2 - 0.62, 0.10), [(0.13, 0.0), (0.10, 0.02), (0.0, 0.03)], OCRE, 10, UNI, base=rot((1, 0, 0), math.pi / 2))

        # --- Le bras du nord, à l'étage ------------------------------------------------------------------------------------------------
        with aile_nord(s):
            bo, be, bh, bb = -12.3, 11.1, -11.4, -2.0
            sol_plat(s, [(bo, bh), (be, bh), (be, bb), (bo, bb)], Y1, 0xC98A5E, TOMETTES)
            # Le seuil des arcades, dans l'épaisseur du mur.
            sa, sb = (P1, P2)
        sol_plat(s, [P1, P2, A2, A1], Y1, 0xD9CEB8, DALLES)
        s.lots[-1]["est_sol"] = False
        with aile_nord(s):
            claire_n = [1.3 + 2.6 * k for k in range(9)]
            face(s, (bo, bh), (be, bh), Y1, Y2, blanc, trous=[(m, *baie) for m in claire_n])
            jours_hauts(s, (bo, bh), (be, bh), claire_n, baie, 1.0, 18.0, blanc)
            for k, m in enumerate(claire_n):
                claveaux(s, (bo, bh), (be, bh), m, 1.25, Y1 + 3.30, ROUGE_PEINT, OCRE, 0.34, 11)
                if k:
                    colonne(s, bo + 2.6 * k, bh + 0.02, 2.85, 0.13, 0xE4C98E, 0.35, 0.42, 10, y=Y1, solide=False)
            for (ga, gb) in (((be, bh), (be, bb)), ((bo, bb), (bo, bh))):
                hautes = (Y1 + 2.6, Y1 + 5.4, 1.1, 2)
                face(s, ga, gb, Y1, Y2, blanc, trous=[(2.1, *hautes), (7.3, *hautes)])
                jours_hauts(s, ga, gb, [2.1, 7.3], hautes, 0.8, 18.0, blanc)
                for m in (2.1, 7.3):
                    claveaux(s, ga, gb, m, 1.1, Y1 + 5.4, ROUGE_PEINT, OCRE, 0.28, 9)
            # De chaque côté des arcades, le mur plein.
            pa = (-5.924 - 0.12, 5.567 + 0.12)
            face(s, (pa[0], bb), (bo, bb), Y1, Y2, blanc)
            face(s, (be, bb), (pa[1], bb), Y1, Y2, blanc)
            plafond_plat(s, [(bo, bh), (be, bh), (be, bb), (bo, bb)], Y2, 0x7A5236, BOIS)
            poutres(s, bo, be, bh, bb, Y2, 1.17, "z", 0x8A5A3A, 0.30, 0.24)
            for ga, gb in (((bo, bh), (be, bh)), ((be, bh), (be, bb)), ((bo, bb), (bo, bh))):
                lg = _long(ga, gb)[2]
                with repere_mur(s, ga, gb):
                    s.boite((lg / 2, Y2 - 0.62, 0.05), (lg, 0.52, 0.10), 0x7E2B33, sans="xXz")
                    s.boite((lg / 2, Y2 - 0.33, 0.07), (lg, 0.08, 0.16), OR_ANCIEN, style=OR, sans="xXz")
                    s.boite((lg / 2, Y2 - 0.90, 0.06), (lg, 0.06, 0.12), OR_ANCIEN, style=OR, sans="xXz")
    return contour


def mitre(s, x, y, z, angle=0.0, k=1.0, haut=0.42, fond=0xF4EEE0, bande=OR_ANCIEN):
    """Une mitre d'évêque, plus ou moins raisonnable selon `haut`."""
    with s.ici((x, y, z), angle):
        def bord(u):
            return haut * (0.40 + 0.60 * abs(math.sin(math.tau * u)) ** 1.6)

        def f(u, v, gros=0.0):
            t = math.tau * u
            ouvre = 1.0 + 0.10 * math.sin(math.pi * v)
            return ((0.125 * k * ouvre + gros) * math.cos(t), bord(u) * v, (0.105 * k * (1.0 - 0.55 * v ** 2) + gros) * math.sin(t))
        s.nappe(f, 24, 8, fond, TISSU, envers=True)
        s.nappe(lambda u, v: f(u, 0.16 * v, 0.004), 24, 1, bande, OR, envers=True)
        for c in (1, -1):
            u0 = 0.25 if c > 0 else 0.75
            s.nappe(lambda a, b, u0=u0: f(u0 + (a - 0.5) * 0.07, b * 0.94, 0.004), 2, 8, bande, OR, envers=True)
            for v in (0.34, 0.60):
                p = f(u0, v, 0.008)
                s.boule(p, 0.017 * k, (0xB0203A, 0x2E5AA8)[int(v * 10) % 2], 7, 5, METAL)
        for c in (-1, 1):                                    # les deux fanons, dans le dos
            s.rect((c * 0.05 * k - 0.022, 0.03, -0.112 * k), (0, -0.30 * k, -0.03), (0.044, 0, 0), bande, TISSU, carte=False)


def paon_roti(s, x, y, z, angle=0.0, k=1.0):
    """Le plat de fête : un oiseau rôti à qui l'on a remis ses plumes. Il n'a pas l'air convaincu."""
    with s.ici((x, y, z), angle):
        s.tour((0, 0, 0), [(0.0, 0.0), (0.26 * k, 0.0), (0.34 * k, 0.03), (0.33 * k, 0.04), (0.0, 0.02)], OR_ANCIEN, 20, OR)
        s.boule((0, 0.13 * k, 0), (0.15 * k, 0.12 * k, 0.21 * k), 0xB06A2C, 14, 9, UNI)
        for c in (-1, 1):
            s.boule((c * 0.13 * k, 0.12 * k, 0.03 * k), (0.05 * k, 0.07 * k, 0.12 * k), 0x9A5722, 8, 6, UNI)
            s.tube([(c * 0.08 * k, 0.10 * k, -0.12 * k), (c * 0.11 * k, 0.17 * k, -0.22 * k)], [0.035 * k, 0.012 * k], 0xA8622A, 6, UNI)
        s.tube([(0, 0.17 * k, 0.17 * k), (0, 0.30 * k, 0.24 * k), (0, 0.42 * k, 0.22 * k)], [0.05 * k, 0.032 * k, 0.030 * k], 0x1E5E9E, 8, UNI)
        s.boule((0, 0.46 * k, 0.235 * k), (0.040 * k, 0.042 * k, 0.052 * k), 0x2468AC, 9, 7, UNI)
        s.tube([(0, 0.455 * k, 0.28 * k), (0, 0.445 * k, 0.32 * k)], [0.012 * k, 0.003 * k], 0xE0B24A, 5, UNI)
        for c in (-1, 1):
            s.boule((c * 0.030 * k, 0.468 * k, 0.258 * k), 0.012 * k, 0xF6F2EA, 6, 5, UNI)
            s.boule((c * 0.034 * k, 0.464 * k, 0.268 * k), 0.006 * k, 0x1C1820, 5, 4, UNI)
        for q in range(3):
            s.tube([(0, 0.50 * k, 0.23 * k), ((q - 1) * 0.035 * k, 0.565 * k, 0.215 * k)], [0.003, 0.005], 0x2468AC, 4, UNI)
        for q in range(13):                                    # la roue
            t = math.pi * (0.06 + 0.88 * q / 12)
            r = (0.50 if q % 2 else 0.43) * k
            d = np.array([math.cos(t), math.sin(t), 0.0])
            base = rot((0, 0, 1), t - math.pi / 2)
            o = np.array([0, 0.14 * k, -0.17 * k])
            s.tube([o, o + d * r], [0.006, 0.004], 0x4E7A3A, 4, UNI)
            with s.ici(tuple(o + d * r + [0, 0, 0.002 * (q % 2)]), base=base):
                for r1, r2, c, e in ((0.058, 0.085, 0x3E8A4E, 0.0), (0.038, 0.050, 0xD8A23A, 0.004), (0.022, 0.028, 0x1E4E9E, 0.008)):
                    s.poly([(r1 * k * math.cos(a), r2 * k * math.sin(a)) for a in np.linspace(0, math.tau, 13)[:-1]], (0, 0, e), (1, 0, 0), HAUT, c, UNI, carte=False)


def table_servie(s, x, z, long, y=0.0, le_long_z=True, nappe=0xF6F0E4, riche=True, graine=0):
    """Une table dressée et ses deux bancs. Riche : nappe blanche, gobelets d'or ; sinon : bois nu, écuelles et pain."""
    with s.ici((x, y, z), math.pi / 2 if le_long_z else 0.0):
        table_bois(s, (0, 0, 0), (long, 0.76, 0.90), 0x7A5236, pieds="droits")
        s.solide((0, 0.38, 0), (long, 0.76, 0.90))
        if riche:
            nappe_table(s, 0, 0.768, 0, long, 0.90, 0.42, nappe)
        for c in (-1, 1):
            banc(s, 0, c * 0.80, long - 0.3, 0.45, 0.30, 0x6A452C)
        nb = max(2, int(long / 0.78))
        dessus = 0.772 if riche else 0.762
        for k in range(nb):
            u = -long / 2 + long * (k + 0.5) / nb
            for c in (-1, 1):
                q = graine + k * 2 + (c > 0)
                if riche:
                    assiette(s, u, dessus, c * 0.27, 0.12, 0xE2B85A if q % 3 else 0xC9CDD2, OR if q % 3 else METAL)
                    coupe(s, u + 0.20, dessus, c * 0.22, OR_ANCIEN, 0.9, pierres=False)
                    if q % 4 == 0:
                        s.boule((u, dessus + 0.035, c * 0.27), (0.045, 0.035, 0.040), 0xC98A45, 8, 6, PAIN)
                else:
                    s.tour((u, dessus, c * 0.26), [(0.0, 0.0), (0.05, 0.0), (0.095, 0.05), (0.088, 0.055), (0.0, 0.035)], (0x8A6242, 0x9C7450)[q % 2], 12, BOIS)
                    s.tour((u, dessus + 0.036, c * 0.26), [(0.086, 0.0), (0.0, 0.002)], (0xC7A24A, 0xA8B45A)[q % 2], 12, UNI)
                    if q % 3 == 0:
                        s.boule((u + 0.24, dessus + 0.05, c * 0.20), (0.11, 0.06, 0.09), 0xB9783A, 9, 6, PAIN)
            if riche and k % 3 == 1:
                bougeoir(s, u + 0.38, dessus, 0.0, 0.16, 0.18, force=2.4)


def dais(s, x, y, z, angle=0.0, large=2.0, haut=3.6, prof=1.5, coul=0x7E2B33):
    """Un dais de velours, sa dorure, son ciel et son dossier ; on s'assied dessous, vers +z."""
    with s.ici((x, y, z), angle):
        rideau(s, (-large / 2, 0, 0.06), (large / 2, 0, 0.06), 0.02, haut, coul, 9, 0.03, VELOURS, None, OR_ANCIEN, 8)
        s.boite((0, haut + 0.06, prof / 2), (large + 0.12, 0.12, prof), OR_ANCIEN, style=OR)
        for a, b in (((-large / 2 - 0.05, prof), (large / 2 + 0.05, prof)), ((large / 2 + 0.05, prof), (large / 2 + 0.05, 0.0)), ((-large / 2 - 0.05, 0.0), (-large / 2 - 0.05, prof))):
            pas = math.hypot(b[0] - a[0], b[1] - a[1])
            n = max(3, int(pas / 0.30))
            for k in range(n):                                  # les lambrequins
                p, q = [np.array([a[0] + (b[0] - a[0]) * t, 0.0, a[1] + (b[1] - a[1]) * t]) for t in (k / n, (k + 1) / n)]
                u, w = q - p, pas / n
                s.poly([(0, 0), (0, -0.30), (0.5 * w, -0.46), (w, -0.30), (w, 0)], tuple(p + [0, haut, 0]), tuple(u), HAUT, (coul, clair(coul, 0.12))[k % 2], VELOURS, carte=False)
                s.boule(p + u / 2 + [0, haut - 0.48, 0], 0.028, OR_ANCIEN, 7, 5, OR)
        for c in (-1, 1):
            s.boule((c * large / 2, haut + 0.20, prof - 0.04), 0.075, OR_ANCIEN, 9, 7, OR)
        for k in (-1, 0, 1):
            lis(s, (k * 0.55, haut * 0.66, 0.13), (1, 0, 0), HAUT, 0.40)


def trone(s, x, y, z, angle=0.0, bois=0x5E3A24, tissu=0x7E2B33):
    """Le siège de l'évêque : un haut dossier à gâbles, des accoudoirs, un coussin."""
    with s.ici((x, y, z), angle):
        s.boite((0, 0.24, 0), (0.86, 0.48, 0.70), bois, style=BOIS)
        s.boite((0, 1.10, -0.32), (0.86, 1.60, 0.08), bois, style=BOIS)
        s.extruder([(-0.47, 0.0), (0.47, 0.0), (0.0, 0.52)], (0, 1.88, -0.36), (1, 0, 0), HAUT, 0.09, clair(bois, 0.08), BOIS, dos=True, carte=False)
        s.boule((0, 2.46, -0.32), 0.06, OR_ANCIEN, 8, 6, OR)
        s.rect((-0.33, 0.62, -0.275), (0.66, 0, 0), (0, 1.12, 0), tissu, VELOURS, carte=False)
        for c in (-1, 1):
            s.boite((c * 0.40, 0.62, 0.02), (0.08, 0.30, 0.64), bois, style=BOIS)
            s.boite((c * 0.40, 0.79, 0.04), (0.12, 0.05, 0.72), clair(bois, 0.10), style=BOIS)
            s.boule((c * 0.40, 0.84, 0.36), 0.055, OR_ANCIEN, 8, 6, OR)
            s.tour((c * 0.43, 1.90, -0.32), [(0.05, 0.0), (0.03, 0.10), (0.05, 0.14), (0.0, 0.34)], OR_ANCIEN, 8, OR)
        s.coussin((0, 0.53, 0.02), (0.66, 0.13, 0.58), tissu)
        s.solide((0, 0.9, -0.05), (0.9, 1.8, 0.75))


def mule_a_bascule(s, x, z, angle=0.0, k=1.0):
    """La mule de monseigneur, en bois, sur ses patins : elle regarde vers +z."""
    poil, sombre = 0x9A8468, 0x4E3E32
    with s.ici((x, 0, z), angle):
        for c in (-1, 1):                                       # les patins et les jambes
            s.tube([(c * 0.26 * k, 0.05 + 0.30 * k * (t / 1.05) ** 2, t * k) for t in np.linspace(-1.05, 1.05, 11)], 0.045 * k, 0x8A3A2E, 7, BOIS)
            for t in (-0.52, 0.50):
                s.tube([(c * 0.26 * k, 0.12 * k, (t * 1.12) * k), (c * 0.20 * k, 0.55 * k, t * k), (c * 0.15 * k, 0.95 * k, t * 0.88 * k)], [0.050 * k, 0.055 * k, 0.095 * k], poil, 8, BOIS)
                s.tour((c * 0.26 * k, 0.08 * k, t * 1.12 * k), [(0.075 * k, 0.0), (0.060 * k, 0.09 * k), (0.0, 0.10 * k)], sombre, 8, UNI)
        for t in (-0.62, 0.62):
            s.tube([(-0.26 * k, 0.16 * k, t * k), (0.26 * k, 0.16 * k, t * k)], 0.03 * k, 0x8A3A2E, 6, BOIS)
        s.boule((0, 1.10 * k, 0), (0.27 * k, 0.29 * k, 0.66 * k), poil, 16, 10, BOIS)
        s.tube([(0, 1.22 * k, 0.48 * k), (0, 1.50 * k, 0.72 * k), (0, 1.72 * k, 0.84 * k)], [0.20 * k, 0.14 * k, 0.12 * k], poil, 10, BOIS)
        s.tube([(0, 1.76 * k, 0.80 * k), (0, 1.68 * k, 1.02 * k), (0, 1.56 * k, 1.24 * k)], [0.125 * k, 0.105 * k, 0.085 * k], poil, 10, BOIS)
        s.boule((0, 1.54 * k, 1.25 * k), (0.092 * k, 0.085 * k, 0.075 * k), 0xD8C8A8, 9, 7, UNI)
        for c in (-1, 1):
            s.tube([(c * 0.07 * k, 1.84 * k, 0.78 * k), (c * 0.13 * k, 2.06 * k, 0.74 * k), (c * 0.17 * k, 2.22 * k, 0.76 * k)], [0.045 * k, 0.050 * k, 0.008 * k], poil, 7, BOIS)
            s.boule((c * 0.105 * k, 1.74 * k, 0.98 * k), 0.030 * k, 0xF6F2EA, 8, 6, UNI)
            s.boule((c * 0.122 * k, 1.735 * k, 0.995 * k), 0.015 * k, 0x1C1820, 6, 5, UNI)
            s.boite((c * 0.105 * k, 1.785 * k, 0.985 * k), (0.03 * k, 0.018 * k, 0.09 * k), sombre, base=rot((1, 0, 0), 0.25))      # la paupière lourde
            s.boule((c * 0.035 * k, 1.56 * k, 1.325 * k), 0.012 * k, sombre, 5, 4, UNI)
        for q in range(7):                                      # la crinière en brosse
            t = q / 6
            s.boite((0, (1.42 + 0.46 * t) * k, (0.44 + 0.30 * t) * k), (0.035 * k, 0.13 * k, 0.09 * k), sombre, base=rot((1, 0, 0), -0.7))
        s.tube([(0, 1.18 * k, -0.62 * k), (0, 1.00 * k, -0.76 * k), (0, 0.62 * k, -0.80 * k)], [0.035 * k, 0.030 * k, 0.07 * k], sombre, 7, UNI)
        # La housse violette à franges d'or, et la selle.
        for r0, dz, c, st in ((0.300, 0.38, 0x6A3A7E, VELOURS), (0.308, 0.36, 0x7A468E, VELOURS)):
            s.nappe(lambda u, v, r0=r0, dz=dz: (r0 * k * math.cos(math.pi * (-0.06 + 1.12 * u)), 1.11 * k + r0 * 1.06 * k * math.sin(math.pi * (-0.06 + 1.12 * u)), (v - 0.5) * 2 * dz * k), 16, 4, c, st, envers=False)
        for t in np.linspace(-0.36, 0.36, 10):
            for c in (-1, 1):
                s.tube([(c * 0.302 * k, 1.06 * k, t * k), (c * 0.306 * k, 0.95 * k, t * k)], 0.012 * k, OR_ANCIEN, 4, OR)
        s.coussin((0, 1.43 * k, -0.02 * k), (0.36 * k, 0.12 * k, 0.52 * k), 0x7E2B33)
        s.solide((0, 0.8 * k, 0.1 * k), (0.7 * k, 1.6 * k, 1.9 * k))


def bottes_de_paille(s, x, z, angle=0.0, rangs=((0, 0), (1, 0), (0.5, 1)), k=1.0):
    with s.ici((x, 0, z), angle):
        for q, (c, h) in enumerate(rangs):
            s.boite((c * 0.98 * k, (h + 0.5) * 0.46 * k, 0.03 * ((q * 7) % 3 - 1)), (0.94 * k, 0.45 * k, 0.50 * k), (0xE0BE6A, 0xD6B05A, 0xE8C878)[q % 3], 0.05 * ((q * 5) % 3 - 1), TISSU, biseau=0.05)
            for t in (-0.22, 0.22):
                s.boite((c * 0.98 * k + t * k, (h + 0.5) * 0.46 * k, 0.03 * ((q * 7) % 3 - 1)), (0.02, 0.465 * k, 0.515 * k), 0x8A6A3A, 0.05 * ((q * 5) % 3 - 1), sans="xX", biseau=0.0)
        g = [c for c, _ in rangs]
        h = max(h for _, h in rangs) + 1
        s.solide(((min(g) + max(g)) / 2 * 0.98 * k, h * 0.23 * k, 0), ((max(g) - min(g) + 1) * 0.96 * k, h * 0.46 * k, 0.55 * k))


def litiere(s, x0, x1, z0, z1, graine=0, coul=0xD9B766):
    """De la paille par terre : un tapis d'or pâle, et des brins qui dépassent."""
    n = max(6, int((x1 - x0) * (z1 - z0) * 7))
    s.nappe(lambda u, v: (x0 + (x1 - x0) * u, 0.03 + 0.045 * alea(int(u * 97) + int(v * 89) * 31 + graine) * math.sin(math.pi * u) ** 0.4 * math.sin(math.pi * v) ** 0.4, z0 + (z1 - z0) * v), 10, 10, coul, TISSU, carte=True, envers=True)
    for q in range(n):
        x, z = x0 + (x1 - x0) * alea(q + graine), z0 + (z1 - z0) * alea(q * 3 + 7 + graine)
        a, l = math.tau * alea(q * 5 + 1 + graine), 0.14 + 0.16 * alea(q + 2)
        s.tube([(x, 0.05, z), (x + l * math.cos(a), 0.075 + 0.05 * alea(q + 5), z + l * math.sin(a))], 0.006, clair(coul, 0.25 * alea(q + 8)), 3, UNI, bouts=False)


def _meubler_eveche(s):
    with s.ici((0, 0, 27.5)):
        porte_chateau(s, 0.0, 3.2, 2.2)
        # La salle basse : la soupe, deux longues tables, les tonneaux.
        with s.ici((E_LARGE, 0, 0.0), -math.pi / 2):
            cheminee(s, 0, 0, 3.1, 4.3)
            s.tour((0, 0.52, 0.55), [(0.0, 0.0), (0.24, 0.02), (0.36, 0.16), (0.37, 0.34), (0.33, 0.44), (0.36, 0.48), (0.30, 0.48), (0.0, 0.42)], 0x2C2A30, 18, METAL)
            s.tour((0, 0.94, 0.55), [(0.31, 0.0), (0.0, 0.006)], 0xC7A24A, 18, UNI)
            for q in range(6):
                s.boule((0.18 * math.cos(q * 1.9), 0.95, 0.55 + 0.17 * math.sin(q * 2.3)), 0.045, (0xE08A3A, 0x6E9A4A, 0xF0E2C0)[q % 3], 7, 5, UNI)
            s.tube([(-0.36, 0.92, 0.55), (-0.30, 1.42, 0.55), (0, 1.62, 0.55), (0.30, 1.42, 0.55), (0.36, 0.92, 0.55)], 0.014, FER, 5, METAL)
            s.tube([(0, 1.62, 0.55), (0, 1.90, 0.55)], 0.012, FER, 5, METAL)
            s.tube([(0.14, 0.96, 0.62), (0.34, 1.34, 0.86)], [0.030, 0.018], 0x9C7450, 6, BOIS)
            enseigne(s, "SOUPE DU COMMUN", 0, 2.66, 0.67, 1.7)
        table_servie(s, 6.5, -6.2, 5.2, riche=False)
        table_servie(s, 6.5, 6.4, 5.2, riche=False, graine=3)
        table_servie(s, 1.9, -6.2, 4.4, riche=False, graine=5)
        for q, (x, z) in enumerate(((1.0, 11.75), (1.85, 11.8), (1.42, 11.05), (7.85, 11.8))):
            tonneau(s, x, z, 0.38, 0.92)
        with s.ici((1.42, 0.92, 11.45)):
            s.tube([(-0.34, 0.36, 0), (0.34, 0.36, 0)], [0.30, 0.30], 0x8A5A34, 14, BOIS)
            for c in (-0.24, 0.24):
                s.tube([(c - 0.025, 0.36, 0), (c + 0.025, 0.36, 0)], [0.315, 0.315], FER, 14, METAL)
        for q in range(5):                                      # les choux et les navets du jour
            s.boule((6.0 + 0.36 * q, 0.17, 11.75 + 0.1 * (q % 2)), 0.17, (0x8AAE5A, 0x9ABF6A, 0x7E9E50)[q % 3], 10, 7, FEUILLE)
        s.solide((6.7, 0.2, 11.8), (2.0, 0.4, 0.5))
        for x, z, a in ((0.02, -2.5, math.pi / 2), (0.02, 2.5, math.pi / 2), (0.02, 7.5, math.pi / 2), (E_LARGE - 0.02, -7.5, -math.pi / 2), (E_LARGE - 0.02, 7.5, -math.pi / 2), (0.02, -7.5, math.pi / 2)):
            torche(s, x + (0.24 if x < 4 else -0.24), 1.95, z, a, 14.0)
        s.lampe((2.2, 3.2, 0.0), 20.0, 0xFFC98A, 0.25, perso=0.5)
        s.lampe((6.4, 3.2, -10.0), 14.0, 0xFFC98A, 0.2, perso=0.3)
        s.lampe((3.0, 3.2, 10.0), 16.0, 0xFFC98A, 0.2, perso=0.4)
        # Au-dessus du passage de l'escalier, on annonce ce qu'il y a en haut.
        s.boite((0.05, 3.02, 10.0), (0.06, 0.44, 2.3), 0x5A3826, style=BOIS)
        s.ecriteau("SALLE SYNODALE, EN HAUT", (0.09, 3.02, 10.0), math.pi / 2, 21, 0xF4E4B8)
        # Les écuries.
        with aile_nord(s):
            for k, a in enumerate((8.0, 5.7, 3.6, 1.6)):                                     # les stalles de l'est
                if k:
                    s.boite((a, 0.72, -7.35), (0.08, 1.10, 2.1), 0x7A5236, style=BOIS)
                    s.tour((a, 0, -6.3), [(0.07, 0.0), (0.07, 1.42), (0.09, 1.46), (0.0, 1.58)], 0x6A452C, 9, BOIS)
                    s.solide((a, 0.75, -7.35), (0.1, 1.5, 2.2))
            for a in (-8.8, -4.6, -2.6):
                s.boite((a, 0.72, -7.35), (0.08, 1.10, 2.1), 0x7A5236, style=BOIS)
                s.tour((a, 0, -6.3), [(0.07, 0.0), (0.07, 1.42), (0.09, 1.46), (0.0, 1.58)], 0x6A452C, 9, BOIS)
                s.solide((a, 0.75, -7.35), (0.1, 1.5, 2.2))
            for g, d in ((1.6, 9.9), (-11.0, -2.6)):                                         # la mangeoire et le râtelier
                m, l = (g + d) / 2, d - g
                s.boite((m, 0.82, -8.22), (l, 0.06, 0.46), 0x6A452C, style=BOIS)
                s.boite((m, 0.96, -8.00), (l, 0.30, 0.05), 0x7A5236, style=BOIS)
                s.boite((m, 0.97, -8.22), (l - 0.06, 0.10, 0.36), 0xD9B766, style=TISSU)
                s.solide((m, 0.55, -8.25), (l, 1.1, 0.5))
                for y in (1.45, 2.0):
                    s.tube([(g, y, -8.42 + (y - 1.45) * 0.45), (d, y, -8.42 + (y - 1.45) * 0.45)], 0.03, 0x6A452C, 6, BOIS)
                for q in range(int(l / 0.22)):
                    u = g + 0.11 + 0.22 * q
                    s.tube([(u, 1.45, -8.42), (u, 2.0, -8.17)], 0.012, 0x8A6242, 5, BOIS)
            litiere(s, 1.7, 9.8, -7.9, -6.0, 3)
            litiere(s, -10.9, -2.7, -7.9, -6.0, 11)
            mule_a_bascule(s, -0.45, -6.7, 0.35, 1.0)
            bottes_de_paille(s, 7.6, -3.0, 0.0, ((0, 0), (1, 0), (2, 0), (0.5, 1), (1.5, 1), (1, 2)))
            bottes_de_paille(s, -9.9, -3.2, 0.0, ((0, 0), (1, 0), (0.5, 1)))
            for a in (6.8, -6.0):                                                            # des seaux
                s.tour((a, 0, -5.6 if a > 0 else -4.4), [(0.0, 0.0), (0.13, 0.0), (0.17, 0.30), (0.155, 0.30), (0.0, 0.05)], 0x8A6242, 14, BOIS)
                s.tube([(a - 0.16, 0.29, -5.6 if a > 0 else -4.4), (a, 0.50, -5.6 if a > 0 else -4.4), (a + 0.16, 0.29, -5.6 if a > 0 else -4.4)], 0.008, FER, 4, METAL)
            for q, a in enumerate((-5.4, -4.6, -3.8)):                                       # les colliers et les licols, au mur du sud
                with s.ici((a, 1.9, -2.36), math.pi):
                    s.tube([(0.20 * math.cos(t), 0.27 * math.sin(t), 0.06) for t in np.linspace(0, math.tau, 17)[:-1]], 0.055, (0x7E2B33, 0x5A3826, 0x6A3A7E)[q], 7, VELOURS, True)
                    s.boite((0, 0.30, 0.03), (0.05, 0.05, 0.10), FER, style=METAL)
            for a, b, ang in ((5.7, -8.53 + 0.02, 0.0), (-6.6, -8.53 + 0.02, 0.0), (0.9, -2.35, math.pi)):
                torche(s, a, 2.35, b + (0.20 if ang == 0.0 and abs(a) > 1 else 0.0), ang, 14.0)
            s.lampe((-1.0, 3.3, -4.6), 18.0, 0xFFC98A, 0.2, perso=0.5)
            s.lampe((-7.5, 3.1, -4.2), 12.0, 0xFFC98A, 0.2, perso=0.3)
            s.lampe((7.5, 3.1, -4.4), 12.0, 0xFFC98A, 0.2, perso=0.3)
        # Le cachot, et son détenu.
        with s.ici((-4.5, 0, 10.0), math.pi / 2):
            s.rect((-0.6, 0.002, 0.03), (1.2, 0, 0), (0, 0, -1.53), 0x9A9084, PIERRE)
            for q in range(7):
                s.tube([(-0.54 + 0.18 * q, 0.0, 0.03), (-0.54 + 0.18 * q, 1.42 + 0.56 * math.sqrt(max(0.0, 1 - ((q - 3) / 3.4) ** 2)), 0.03)], 0.018, FER, 6, METAL)
            for y in (0.35, 1.30):
                s.boite((0, y, 0.03), (1.18, 0.06, 0.03), FER, style=METAL)
            s.boite((0.28, 0.95, 0.055), (0.16, 0.22, 0.05), 0x5A5660, style=METAL)
            s.boite((-0.12, 0.10, -0.95), (0.85, 0.20, 0.6), 0xD9B766, style=TISSU, biseau=0.05)
            s.tour((-0.10, 0.20, -0.90), [(0.0, 0.0), (0.21, 0.0), (0.22, 0.05), (0.22, 0.13), (0.20, 0.17), (0.0, 0.17)], 0xF2E4B4, 20, UNI)
            s.tube([(0.10, 0.24, -0.72), (0.24, 0.06, -0.55), (0.36, 0.10, -0.42)], 0.014, FER, 5, METAL)
            s.boule((0.40, 0.10, -0.36), 0.095, 0x2C2A30, 10, 8, METAL)
            s.solide((0, 1.0, 0.0), (1.3, 2.0, 0.2))
            s.lampe((0.0, 1.55, -0.65), 5.0, 0xFFB968, 0.08)
        # L'escalier : des torches à chaque tournant, et l'évêque qui attend la suite.
        torche(s, -2.52, 2.1, 12.4, -math.pi / 2, 16.0)
        torche(s, -4.2, 3.7, 15.58, math.pi, 16.0)
        torche(s, -8.68, 5.0, 14.9, math.pi / 2, 16.0)
        torche(s, -7.7, Y1 + 0.9, 9.02, 0.0, 16.0)
        torche(s, -2.52, Y1 + 1.9, 11.4, -math.pi / 2, 14.0)
        statue(s, -5.6, 12.3, math.pi * 0.86, 1.05, Y1 + 1.14, 0xE9E0CC, "montre", None, "mitre", solide=False)
        s.lampe((-5.6, Y1 + 3.6, 10.6), 18.0, 0xFFD9A0, 0.15, perso=0.4)
        s.boite((-3.5, Y1 + 1.28, 12.02), (1.75, 0.34, 0.03), 0xF0E2BC, style=BOIS)
        s.ecriteau("SUITE DES TRAVAUX : DEMAIN", (-3.5, Y1 + 1.28, 11.995), math.pi, 19, 0x7E2B33)
        # La grande salle : deux rangs de tables, un tapis, les bannières.
        for x, g in ((1.0, 0), (7.6, 40)):
            for k, z in enumerate((-8.2, -2.9, 2.4)):
                table_servie(s, x, z, 4.6, Y1, graine=g + 7 * k)
        for q, (x, z) in enumerate(((1.0, -8.2), (7.6, -2.9), (1.0, 2.4), (7.6, 2.4), (7.6, -8.2), (1.0, -2.9))):
            u = Y1 + 0.775
            if q % 3 == 0:
                s.tour((x, u, z + 0.9), [(0.0, 0.0), (0.20, 0.0), (0.26, 0.04), (0.0, 0.03)], OR_ANCIEN, 16, OR)
                for i in range(9):
                    s.boule((x + 0.12 * math.cos(i * 2.4) * (i < 6), u + 0.07 + 0.09 * (i >= 6), z + 0.9 + 0.12 * math.sin(i * 2.4) * (i < 6)), 0.05, (0xC8303A, 0xE0A83A, 0x7E9E3A)[i % 3], 8, 6, UNI)
            elif q % 3 == 1:
                s.tour((x, u, z - 0.7), [(0.0, 0.0), (0.17, 0.0), (0.18, 0.05), (0.17, 0.11), (0.0, 0.12)], 0xE8C060, 18, UNI)
            else:
                s.boule((x, u + 0.09, z + 0.2), (0.12, 0.09, 0.20), 0xA85A26, 12, 8, UNI)
        for z in (7.0, -4.2):
            tapis(s, 4.3, z, 2.2, 10.6, 0x8C3036, 0xD9B878, Y1, franges=False)
        for z, f, m in ((-10.9, AZUR, "lis"), (-4.0, 0x7E2B33, "clefs"), (3.2, AZUR, "croix"), (10.6, 0x7E2B33, "lis")):
            banniere(s, 9.98, Y1 + 5.6, z, -math.pi / 2, 1.2, 3.4, f, motif=m)
        for z in (-8.0, 0.4, 8.4):
            lustre_couronne(s, 4.3, Y1 + 4.5, z, Y2 - 0.3, 1.0, 12, 5.0, FER, METAL, perso=0.6)
        porte_haute = s.ici((4.3, Y1, 13.08), math.pi)
        with porte_haute:
            porte_chateau_nue(s, 3.0, 2.0)
            s.ecriteau("CATHÉDRALE", (0, 3.42, 0.10), 0.0, 26, 0x5A2A20)
        lavabo(s, 7.9, Y1, 13.1)
        # Le bras du nord : la table de l'évêque, son trône, le feu, et la course aux mitres.
        with aile_nord(s):
            with s.ici((-0.25, Y1, 0)):
                s.boite((0, 0.09, -9.3), (8.6, 0.18, 3.9), 0x7A5236, style=PARQUET, biseau=0.02)
                s.solide((0, 0.09, -9.3), (8.6, 0.18, 3.9))
                s.rampe((0, 0.0, -6.95), (0, 0.18, -7.35), 8.6)
                s.boite((0, 0.045, -7.2), (8.6, 0.09, 0.32), 0x6A452C, style=BOIS)
                with s.ici((0, 0.18, -8.55)):
                    table_bois(s, (0, 0, 0), (6.2, 0.78, 0.95), 0x6A452C, pieds="droits")
                    s.solide((0, 0.39, 0), (6.2, 0.78, 0.95))
                    nappe_table(s, 0, 0.788, 0, 6.2, 0.95, 0.62, 0xF8F3E8)
                    paon_roti(s, 0.0, 0.79, 0.12, 0.0, 1.35)
                    for k, u in enumerate((-2.6, -1.75, -0.9, 0.9, 1.75, 2.6)):
                        assiette(s, u, 0.792, -0.26, 0.13, 0xE2B85A, OR)
                        coupe(s, u + 0.22, 0.792, -0.20, OR_ANCIEN, 1.1, pierres=False)
                    for u in (-2.2, -1.2, 1.2, 2.2):
                        bougeoir(s, u, 0.792, 0.18, 0.22, 0.20, force=3.0)
                    for i in range(10):
                        s.boule((-1.72 + 0.09 * math.cos(i * 2.4) * (i < 7), 0.84 + 0.08 * (i >= 7), 0.10 + 0.09 * math.sin(i * 2.4) * (i < 7)), 0.045, (0x6A3A7E, 0x7E9E3A, 0xC8303A)[i % 3], 7, 5, UNI)
                dais(s, 0, 0.18, -11.36, 0.0, 2.1, 3.7, 1.5)
                trone(s, 0, 0.18, -10.45)
                for c in (-1, 1):
                    tabouret(s, c * 1.7, -9.9, 0.66, 0x8C2B30, OR_ANCIEN)
            with s.ici((-12.28, Y1, -6.7), math.pi / 2):
                cheminee(s, 0, 0, 3.4, 5.6)
                enseigne(s, "ON GÈLE ICI DEPUIS 1150", 0, 2.66, 0.67, 2.1)
            for k in range(6):                                  # la course aux mitres
                h = (0.42, 0.62, 0.92, 1.40, 2.15, 3.30)[k]
                b = -10.3 + 1.42 * k
                with s.ici((10.1, Y1, b)):
                    s.boite((0, 0.45, 0), (0.60, 0.90, 0.60), 0xD8CCB4, style=PIERRE, solide=True)
                    s.boite((0, 0.93, 0), (0.70, 0.06, 0.70), 0xE8DEC8)
                    mitre(s, 0, 0.96, 0, -math.pi / 2, 1.35, h, (0xF4EEE0, 0xE9DDF0, 0xF6E6C8)[k % 3])
            for a in (-7.0, 6.6):
                lustre_couronne(s, a, Y1 + 4.5, -6.6, Y2 - 0.3, 0.9, 10, 5.0, FER, METAL, perso=0.6)
            for a, f, m in ((-8.7, 0x7E2B33, "clefs"), (8.4, AZUR, "lis")):
                banniere(s, a, Y1 + 5.4, -2.03, math.pi, 1.2, 3.2, f, motif=m)
            s.lampe((9.2, Y1 + 3.4, -6.6), 14.0, 0xFFD9A0, 0.2)
        for x, y, z, a, titre, texte in CARTELS_EVECHE:
            with s.ici((0, y, 0)):
                cartel(s, x, z, a, titre, texte)


def enseigne(s, texte, x, y, z, large, taille=22, bois=0x5A3826, encre=0xF4E4B8, haut=0.34):
    """Une planche peinte, accrochée à un mur qui regarde vers +z."""
    s.boite((x, y, z), (large, haut, 0.04), bois, style=BOIS)
    s.boite((x, y, z + 0.022), (large - 0.08, haut - 0.07, 0.006), fonce(bois, 0.18), style=BOIS, biseau=0.0)
    s.ecriteau(texte, (x, y, z + 0.032), 0.0, taille, encre)


def porte_chateau_nue(s, h=3.0, large=2.0):
    """La porte de chêne du château, posée contre un mur que l'on a déjà tourné vers soi (elle regarde vers +z)."""
    with s.ici((0, 0, 0), -math.pi / 2):
        porte_chateau(s, 0.0, h, large)


def lavabo(s, x, y, z):
    """Le lave-mains de granit, dans sa niche du mur du sud : une cuve, deux robinets de bronze, et son avis gravé."""
    with s.ici((x, y, z), math.pi):
        l, bas, haut, p = 1.7, 1.05, 1.75, 0.42
        s.rect((-l / 2, bas, -p), (l, 0, 0), (0, haut - bas, 0), 0xC8BCA8, PIERRE)
        s.rect((-l / 2, bas, 0), (l, 0, 0), (0, 0, -p), 0xB9AE9C, PIERRE)
        s.rect((-l / 2, haut, -p), (l, 0, 0), (0, 0, p), 0xC8BCA8, PIERRE)
        s.rect((-l / 2, bas, 0), (0, 0, -p), (0, haut - bas, 0), 0xC8BCA8, PIERRE)
        s.rect((l / 2, bas, -p), (0, 0, p), (0, haut - bas, 0), 0xC8BCA8, PIERRE)
        s.boite((0, 0.86, 0.16), (l + 0.24, 0.40, 0.40), GRANIT, style=PIERRE, biseau=0.04)
        s.boite((0, 1.065, 0.16), (l - 0.10, 0.012, 0.26), 0x8FB4C8, biseau=0.0)
        s.boite((0, 0.33, 0.10), (l - 0.5, 0.66, 0.24), fonce(GRANIT, 0.08), style=PIERRE)
        for c in (-0.38, 0.38):
            s.tube([(c, 1.45, -p + 0.02), (c, 1.47, -p + 0.20), (c, 1.38, -p + 0.26)], [0.030, 0.026, 0.020], 0xA8783A, 7, METAL)
            s.boule((c, 1.53, -p + 0.14), 0.035, 0xA8783A, 7, 5, METAL)
        s.ecriteau("LES AUTRES : EN BAS", (0, 0.86, 0.372), 0.0, 22, 0x4A4648)
        s.solide((0, 0.55, 0.15), (l + 0.24, 1.1, 0.42))


CARTELS_EVECHE = [
    (3.35, 0.0, 2.45, -math.pi / 2 - 0.25, "Palais des évêques", "Les évêques logent ici depuis\nle IXe siècle, sur le rempart romain.\nLe rempart n'a rien dit."),
    (3.0, 0.0, -9.2, -math.pi / 2 - 0.5, "La salle du commun", "Début du XIIe siècle. Quatre colonnes,\ndix voûtes d'arêtes, une soupe.\nLa soupe est plus récente."),
    (-3.15, 0.0, 9.32, 0.0, "Le cachot", "L'évêque avait sa prison.\nLe détenu actuel est un fromage.\nMotif : tapage olfactif."),
    (-3.5, Y1, 9.32, 0.0, "L'escalier de Rohan", "Commencé en 1506 par un évêque,\nachevé vers 1874 par d'autres.\nNe jamais presser un maçon."),
    (3.0, Y1, 10.3, math.pi, "La salle synodale", "Avant 1150 : vingt-sept mètres de long,\net une autre salle en travers.\nUn T géant. Reims a eu le même."),
    (6.4, Y1, 11.4, 0.0, "Le lavabo bavard", "On y a gravé au XIIIe siècle\nque clercs et chevaliers vont ici,\net tous les autres en bas."),
    (4.3, Y1, -11.6, 0.0, "Les trois arcades", "Un évêque frileux les a fait murer\nau XVIIe siècle. On les a retrouvées\nen 1894, dans l'épaisseur d'un mur."),
]
CARTELS_AILE = [
    (-0.45, 0.0, -4.75, 0.0, "Les écuries", "Vingt et un mètres de voûtes\npour les mules de monseigneur.\nIl en reste une. Elle bascule."),
    (8.2, Y1, -5.2, math.pi / 2, "La course aux mitres", "Chaque évêque voulait la sienne\nplus haute que celle d'avant.\nOn a dû refaire les portes."),
]


def eveche(s):
    palais_eveques(s)
    _meubler_eveche(s)
    with s.ici((0, 0, 27.5)), aile_nord(s):
        for a, y, b, ang, titre, texte in CARTELS_AILE:
            with s.ici((0, y, 0)):
                cartel(s, a, b, ang, titre, texte)


# --- La grande maison des Halles, devenue Muséum ------------------------------------------------------------------------------------

M_LARGE, M_DEMI = 8.6, 12.3                 # la grande salle : 24,6 m sur 8,6 m
M_NORD, M_SUD = -21.4, 22.1                 # la cage de l'escalier, la chambre du conseil
M1, M2 = 4.8, 10.4                          # le sol et le plafond de l'étage


def limon(s, bas, haut, epais=0.14, coul=0xD6CCB8, dessous=0.34, dessus=0.10):
    """La joue de pierre d'une volée, entre deux points (x, y, z) : elle cache le bout des marches."""
    a, b = np.array(bas, float), np.array(haut, float)
    plat = np.array([b[0] - a[0], 0.0, b[2] - a[2]])
    long = float(np.linalg.norm(plat))
    u = plat / long
    n = np.cross(u, HAUT)
    monte = b[1] - a[1]
    s.extruder([(0.0, -dessous), (long, monte - dessous), (long, monte + dessus), (0.0, dessus)], tuple(a - n * epais / 2), tuple(u), HAUT, epais, coul, PIERRE, dos=True, carte=True)


def rampe_de_fer(s, bas, haut, coul=0x26262C, main=0x5A3826, h=0.95):
    """Une rampe de fer forgé le long d'une volée ou d'un palier, sa main courante de bois, et ce que l'on ne traverse pas."""
    a, b = np.array(bas, float), np.array(haut, float)
    long = math.hypot(b[0] - a[0], b[2] - a[2])
    nb = max(2, int(round(long / 0.30)))
    s.tube([a + [0, h, 0], (a + b) / 2 + [0, h, 0], b + [0, h, 0]], 0.038, main, 9, BOIS)
    for y in (0.10, h - 0.12):
        s.tube([a + [0, y, 0], b + [0, y, 0]], 0.012, coul, 5, METAL)
    for k in range(nb + 1):
        p = a + (b - a) * k / nb
        gros = k in (0, nb)
        s.tube([p + [0, 0.02, 0], p + [0, h, 0]], 0.022 if gros else 0.010, coul, 6, METAL)
        if k < nb:                                          # une volute entre deux barreaux
            m, d = a + (b - a) * (k + 0.5) / nb, (b - a) / long * 0.085
            s.tube([m + d * math.cos(t) * (1 - 0.35 * t / 6.3) + [0, 0.46 + 0.24 * math.sin(t) * (1 - 0.35 * t / 6.3), 0] for t in np.linspace(0, 6.3, 13)], 0.008, coul, 4, METAL)
    n = max(1, int(math.ceil(long / 0.7)))
    for k in range(n):
        p, q = a + (b - a) * k / n, a + (b - a) * (k + 1) / n
        y0, y1 = min(p[1], q[1]) - 0.10, max(p[1], q[1]) + h + 0.10
        s.solide(((p[0] + q[0]) / 2, (y0 + y1) / 2, (p[2] + q[2]) / 2), (long / n, y1 - y0, 0.12), math.atan2(-(b[2] - a[2]), b[0] - a[0]))


def soutien(s, x0, x1, z0, z1, h0, h1, le_long="z", nb=4):
    """Le plein sous une volée, qui monte de h0 à h1 le long d'un axe : des boîtes en gradins, un peu plus basses que les marches."""
    for k in range(nb):
        y = h0 + (h1 - h0) * k / nb - 0.30
        if y < 0.2:
            continue
        if le_long == "z":
            a, b = z0 + (z1 - z0) * k / nb, z0 + (z1 - z0) * (k + 1) / nb
            s.solide(((x0 + x1) / 2, y / 2, (a + b) / 2), (x1 - x0, y, abs(b - a)))
        else:
            a, b = x0 + (x1 - x0) * k / nb, x0 + (x1 - x0) * (k + 1) / nb
            s.solide(((a + b) / 2, y / 2, (z0 + z1) / 2), (abs(b - a), y, z1 - z0))


def maison_des_halles(s):
    """D'après les plans de 1823 : la grande salle du rez-de-chaussée (24,6 m sur 8,6) où l'on entre par le milieu, le grand escalier
    au nord, trois volées autour d'un vide ; à l'étage la salle du Conseil, même taille, puis la chambre du conseil (9,2 m sur 8,6)."""
    oz = 25.0
    enduit, vert, creme, pierre, bois = 0xE9E2CE, 0x5E7A68, 0xF2EBDA, 0xE6DCC6, 0x6A4630
    L, D = M_LARGE, M_DEMI
    zn, zg = -12.9, -15.3                                   # le mur du nord de la salle, le bord de la galerie
    contour = [(0, M_NORD), (L, M_NORD), (L, M_SUD), (0, M_SUD)]
    with s.ici((0, 0, oz)):
        s.fiche["contour"] = [[x, round(z + oz, 3)] for x, z in contour]
        s.fiche.update(milieu=oz, hauteur=M2 + 0.1, soleil=[0.72, -0.60, 0.34])
        s.soleil((0.72, -0.60, 0.34), 5.5, 0xFFEFD2, angle=0.012)

        def croisees(a, b, liste, creux=0.55, ciel=60.0, petits=(2, 4)):
            with repere_mur(s, a, b):
                for m, y0, y1, l, c in liste:
                    fenetre(s, m, y0, y1, l, c, creux, bois=0xEFE6D2, pierre=pierre, petits=petits, ciel=ciel)

        # --- En bas : la grande salle ---------------------------------------------------------------------------------------
        h0 = M1 - 0.4
        sol_plat(s, [(0, -D), (L, -D), (L, D), (0, D)], 0.0, 0xB98A58, CHEVRON)
        ouest = [(D - z, 1.05, 3.55, 1.6, 0) for z in (8.8, 4.6, -4.6, -8.8)]
        face(s, (0, D), (0, -D), 0, h0, enduit, UNI, trous=ouest)
        croisees((0, D), (0, -D), ouest)
        face(s, (L, -D), (L, D), 0, h0, enduit, UNI)
        arche = (4.3, 2.4, 3.2, 2)
        face(s, (0, -D), (L, -D), 0, h0, enduit, UNI, arcs=[arche])
        passage(s, (0, -D), (L, -D), *arche, 0.6, pierre)
        face(s, (L, zn), (0, zn), 0, h0, pierre, arcs=[(L - 4.3, 2.4, 3.2, 2)])
        face(s, (L, D), (0, D), 0, h0, enduit, UNI)
        sol_plat(s, [(3.1, zn), (5.5, zn), (5.5, -D), (3.1, -D)], 0.0, 0xD9CDB6, DALLES)
        plafond_plat(s, [(0, -D), (L, -D), (L, D), (0, D)], h0, creme)
        poutres(s, 0, L, -D, D, h0, 2.05, "x", bois, 0.28, 0.24)
        for a, b, trous in (((0, D), (0, -1.35), [(3.5, 1.6), (7.7, 1.6)]), ((0, -1.35), None, None), ((L, -D), (L, D), []), ((L, D), (0, D), [])):
            if b is None:
                b, trous = (0, -D), [(3.25, 1.6), (7.45, 1.6)]
            if a == (0, D):
                b = (0, 1.35)
            with repere_mur(s, a, b):
                lambris(s, 0.0, _long(a, b)[2], 1.0, vert, 0.82)
        for a, b in (((0, -D), (3.0, -D)), ((5.6, -D), (L, -D))):
            with repere_mur(s, a, b):
                lambris(s, 0.0, _long(a, b)[2], 1.0, vert, 0.82)
        with s.ici((0, 0, 0)):
            corniche(s, [(0, -D), (L, -D), (L, D), (0, D)], h0 - 0.02, 0.20, creme)

        # --- La cage du grand escalier --------------------------------------------------------------------------------------------
        w, e = 2.2, 0.14
        vx0, vx1, vz = w, L - w, M_NORD + w                       # le vide : de vx0 à vx1, de vz à zg
        la, lb = zg - vz, vx1 - vx0
        ha, hb = M1 * 12 / 37, M1 * 25 / 37
        marche, limon_, dalle = 0xDED4C0, 0xE6DCC8, 0xD9CDB6
        sol_plat(s, [(0, vz), (vx1, vz), (vx1, zg), (L, zg), (L, zn), (0, zn)], 0.0, 0xD8CEBA, CABOCHON)
        volee(s, (w / 2, 0.0, zg), (0, -1), la, ha, w, 12, marche)
        palier(s, 0, w, M_NORD, vz, ha, dalle)
        volee(s, (vx0, ha, M_NORD + w / 2), (1, 0), lb, hb - ha, w, 13, marche)
        palier(s, vx1, L, M_NORD, vz, hb, dalle)
        volee(s, (L - w / 2, hb, vz), (0, 1), la, M1 - hb, w, 12, marche)
        palier(s, 0, L, zg, zn, M1, dalle, epais=0.40, compte=True)
        limon(s, (vx0 - e / 2, 0, zg), (vx0 - e / 2, ha, vz), e, limon_, 0.0)
        limon(s, (vx0 - e, ha, vz + e / 2), (vx1 + e, hb, vz + e / 2), e, limon_)
        limon(s, (vx1 + e / 2, hb, vz), (vx1 + e / 2, M1, zg), e, limon_)
        s.boite((vx1 / 2, M1 - 0.17, zg - 0.02), (vx1, 0.50, 0.10), limon_, style=PIERRE)
        # Les murs sous les volées, du côté du vide.
        s.poly([(0, 0), (la, 0), (la, ha)], (vx0, 0, zg), (0, 0, -1), HAUT, pierre, PIERRE)
        s.poly([(0, 0), (lb, 0), (lb, hb), (0, ha)], (vx0, 0, vz), (1, 0, 0), HAUT, pierre, PIERRE)
        s.poly([(0, 0), (la, 0), (la, M1 - 0.3), (0, hb)], (vx1, 0, vz), (0, 0, 1), HAUT, fonce(pierre, 0.02), PIERRE)
        s.rect((vx1, 0, zg), (w, 0, 0), (0, M1 - 0.4, 0), pierre, PIERRE)
        soutien(s, 0, vx0, zg, vz, 0.0, ha, "z")
        s.solide((w / 2, ha / 2 - 0.16, M_NORD + w / 2), (w, ha - 0.32, w))
        soutien(s, vx0, vx1, M_NORD, vz, ha, hb, "x")
        s.solide((L - w / 2, hb / 2 - 0.16, M_NORD + w / 2), (w, hb - 0.32, w))
        soutien(s, vx1, L, vz, zg, hb, M1, "z")
        rampe_de_fer(s, (vx0 - 0.07, 0.10, zg - 0.05), (vx0 - 0.07, ha + 0.10, vz + 0.07))
        rampe_de_fer(s, (vx0 - 0.07, ha + 0.10, vz + 0.07), (vx1 + 0.07, hb + 0.10, vz + 0.07))
        rampe_de_fer(s, (vx1 + 0.07, hb + 0.10, vz + 0.07), (vx1 + 0.07, M1 + 0.10, zg))
        rampe_de_fer(s, (0.0, M1 + 0.05, zg + 0.05), (vx1, M1 + 0.05, zg + 0.05))
        haute = (3.6, 8.4, 2.4, 2)
        face(s, (0, M_NORD), (L, M_NORD), 0, M2, pierre, trous=[(4.3, *haute)])
        croisees((0, M_NORD), (L, M_NORD), [(4.3, *haute)], 0.6, 34.0, (3, 5))
        cotes = (M1 + 0.9, M1 + 3.9, 1.5, 0)
        face(s, (L, M_NORD), (L, zn), 0, M2, pierre, trous=[(6.6, *cotes)])
        croisees((L, M_NORD), (L, zn), [(6.6, *cotes)], 0.5, 18.0)
        face(s, (0, zn), (0, M_NORD), 0, M2, pierre, trous=[(1.4, *cotes), (5.6, 3.2, 6.6, 1.5, 0)])
        croisees((0, zn), (0, M_NORD), [(1.4, *cotes), (5.6, 3.2, 6.6, 1.5, 0)], 0.5, 18.0)
        # Le plafond, et sa verrière.
        vx, vza, vzb = (2.4, 6.2), -19.6, -15.6
        s.poly([(0, M_NORD), (L, M_NORD), (L, zn), (0, zn)], (0, M2, 0), (1, 0, 0), (0, 0, 1), creme, UNI, trous=[[(vx[0], vza), (vx[0], vzb), (vx[1], vzb), (vx[1], vza)]])
        for a, b in (((vx[0], vza), (vx[1], vza)), ((vx[1], vza), (vx[1], vzb)), ((vx[1], vzb), (vx[0], vzb)), ((vx[0], vzb), (vx[0], vza))):
            s.rect((a[0], M2, a[1]), (b[0] - a[0], 0, b[1] - a[1]), (0, 0.6, 0), creme, UNI)
        s.rect((vx[0], M2 + 0.6, vza), (vx[1] - vx[0], 0, 0), (0, 0, vzb - vza), 0xFFFFFF, VITRE, ombre=False)
        for k in range(5):
            x = vx[0] + (vx[1] - vx[0]) * k / 4
            s.boite((x, M2 + 0.55, (vza + vzb) / 2), (0.06, 0.08, vzb - vza), FER, style=METAL)
            z = vza + (vzb - vza) * k / 4
            s.boite(((vx[0] + vx[1]) / 2, M2 + 0.55, z), (vx[1] - vx[0], 0.08, 0.06), FER, style=METAL)
        s.ciel((4.3, M2 + 0.45, (vza + vzb) / 2), (0, -1, 0), 3.7, 3.9, 26.0)

        # --- En haut : la salle du Conseil, puis la chambre du conseil ---------------------------------------------------------------
        porte_n, porte_s = (4.3, 1.7, 2.75, 0), (4.3, 1.7, 2.75, 0)
        sol_plat(s, [(0, -D), (L, -D), (L, D), (0, D)], M1, 0xA87848, PARQUET)
        hautes = (M1 + 0.95, M1 + 4.0, 1.7, 0)
        a, b = (0, D), (0, -D)
        liste = [(D - z, *hautes) for z in (9.8, 5.0, 0.0, -5.0, -9.8)]
        face(s, a, b, M1, M2, enduit, UNI, trous=liste)
        croisees(a, b, liste, 0.6, 70.0)
        a, b = (L, -D), (L, D)
        liste = [(z + D, *hautes) for z in (-8.0, 0.0, 8.0)]
        face(s, a, b, M1, M2, enduit, UNI, trous=liste)
        croisees(a, b, liste, 0.6, 40.0)
        face(s, (0, -D), (L, -D), M1, M2, enduit, UNI, arcs=[(4.3, 1.7, M1 + 2.75, 0)])
        face(s, (L, zn), (0, zn), M1, M2, pierre, arcs=[(L - 4.3, 1.7, M1 + 2.75, 0)])
        face(s, (L, D), (0, D), M1, M2, enduit, UNI, arcs=[(L - 4.3, 1.7, M1 + 2.75, 0)])
        face(s, (0, D + 0.6), (L, D + 0.6), M1, M2, enduit, UNI, arcs=[(4.3, 1.7, M1 + 2.75, 0)])
        with s.ici((0, M1, 0)):
            passage(s, (0, -D), (L, -D), *porte_n, 0.6, pierre)
            passage(s, (L, D), (0, D), L - 4.3, *porte_s[1:], 0.6, pierre)
            for z0, z1 in ((zn, -D), (D, D + 0.6)):
                sol_plat(s, [(3.45, z0), (5.15, z0), (5.15, z1), (3.45, z1)], 0.0, 0xD9CDB6, DALLES)
                s.lots[-1]["est_sol"] = False
            for a, b, vers in (((L, D), (0, D), 1), ((0, D + 0.6), (L, D + 0.6), 1), ((0, -D), (L, -D), 1)):      # les pilastres corinthiens des portes
                with repere_mur(s, a, b):
                    m = L - 4.3 if a[0] == L else 4.3
                    for c in (-1, 1):
                        pilastre(s, m + c * 1.18, 3.05, 0.36, creme)
                    s.boite((m, 3.19, 0.10), (3.0, 0.28, 0.22), creme)
                    s.boite((m, 3.37, 0.14), (3.2, 0.09, 0.32), clair(creme, 0.08))
        plafond_plat(s, [(0, -D), (L, -D), (L, D), (0, D)], M2, 0x8A6242, BOIS)
        poutres(s, 0, L, -D, D, M2, 1.76, "x", 0x7A5236, 0.36, 0.28)
        for k in range(15):                                         # les poutres peintes d'écus, comme les vieux bois retrouvés là-haut
            z = min(max(-D + 24.6 * k / 14, -D + 0.14), D - 0.14)
            for sens in (-1, 1):
                if abs(z + sens * 0.15) > D - 0.05:
                    continue
                for q in range(9):
                    fond, bord = ((0xA8402E, OR_ANCIEN), (0x2F4E8E, 0xF2EBDA), (0xD8A24A, 0x7E2B33), (0x3E6B4E, OR_ANCIEN))[(q * 3 + k) % 4]
                    ecusson(s, (0.55 + 0.94 * q, M2 - 0.18, z + sens * 0.146), (sens, 0, 0), 0.24, fond, bord, (q + 2 * k) % 5)
        for (a, b), trous in ((((0, D), (0, -D)), 5), (((L, -D), (L, D)), 3)):
            with s.ici((0, M1, 0)), repere_mur(s, a, b):
                lambris(s, 0.0, 24.6, 0.90, 0x6E4A34, 0.82)
        # La chambre du conseil.
        z0, z1 = D + 0.6, M_SUD
        sol_plat(s, [(0, z0), (L, z0), (L, z1), (0, z1)], M1, 0xB98A58, CHEVRON)
        rouge = 0x7A3A3E
        a, b = (0, z1), (0, z0)
        liste = [(2.4, *hautes), (6.8, *hautes)]
        face(s, a, b, M1, M2, rouge, PAPIER, trous=liste)
        croisees(a, b, liste, 0.6, 70.0)
        a, b = (L, z0), (L, z1)
        face(s, a, b, M1, M2, rouge, PAPIER, trous=[(4.6, *hautes)])
        croisees(a, b, [(4.6, *hautes)], 0.6, 50.0)
        face(s, (L, z1), (0, z1), M1, M2, rouge, PAPIER)
        plafond_plat(s, [(0, z0), (L, z0), (L, z1), (0, z1)], M2, creme)
        for k in range(5):                                          # le plafond à caissons
            s.boite((L * k / 4 if 0 < k < 4 else (0.13 if k == 0 else L - 0.13), M2 - 0.13, (z0 + z1) / 2), (0.26, 0.26, z1 - z0), creme, sans="Y")
        for k in range(5):
            z = z0 + (z1 - z0) * k / 4
            s.boite((L / 2, M2 - 0.13, min(max(z, z0 + 0.13), z1 - 0.13)), (L, 0.25, 0.26), clair(creme, 0.04), sans="Y")
        for i in range(4):
            for k in range(4):
                s.tour((L * (i + 0.5) / 4, M2 - 0.01, z0 + (z1 - z0) * (k + 0.5) / 4), [(0.24, 0.0), (0.18, -0.03), (0.08, -0.05), (0.0, -0.11)], OR_ANCIEN, 12, OR)
        for a, b in (((0, z1), (0, z0)), ((L, z0), (L, z1)), ((L, z1), (0, z1))):
            with s.ici((0, M1, 0)), repere_mur(s, a, b):
                lambris(s, 0.0, _long(a, b)[2], 0.90, 0x5E3E2C, 0.82)
                for m in ((0.25, 4.6, 8.95) if a[0] == b[0] and a[0] == 0 else (0.25, 2.4, 6.8, 8.95) if a[0] == b[0] else (0.25, L - 0.25)):
                    pilastre(s, m, M2 - M1 - 0.62, 0.34, creme)
                s.boite((_long(a, b)[2] / 2, M2 - M1 - 0.46, 0.09), (_long(a, b)[2], 0.32, 0.18), creme, sans="xXz")

        # --- Ce que l'on ne traverse pas -------------------------------------------------------------------------------------------------
        bloc = lambda xa, xb, za, zb, ya, yb: s.solide(((xa + xb) / 2, (ya + yb) / 2, (za + zb) / 2), (xb - xa, yb - ya, zb - za))
        bloc(0, 3.1, zn, -D, 0, h0)
        bloc(5.5, L, zn, -D, 0, h0)
        bloc(3.1, 5.5, zn, -D, 3.2, h0)
        bloc(0, L, D, M_SUD, 0, h0)
        bloc(0, L, zn, M_SUD, h0, M1)
        for za, zb in ((zn, -D), (D, D + 0.6)):
            bloc(0, 3.45, za, zb, M1, M2)
            bloc(5.15, L, za, zb, M1, M2)
            bloc(3.45, 5.15, za, zb, M1 + 2.75, M2)
    return contour


def pilastre(s, m, h, l=0.34, coul=0xF2EBDA, y0=0.0):
    """Un pilastre cannelé à chapiteau corinthien, dans le repère d'un mur."""
    s.boite((m, y0 + 0.11, 0.06), (l + 0.12, 0.22, 0.14), clair(coul, 0.05))
    s.boite((m, y0 + 0.22 + (h - 0.72) / 2, 0.045), (l, h - 0.72, 0.09), coul)
    for k in (-1, 0, 1):
        s.boite((m + k * l * 0.27, y0 + 0.22 + (h - 0.72) / 2, 0.092), (l * 0.12, h - 0.95, 0.012), fonce(coul, 0.16), biseau=0.0)
    y = y0 + h - 0.50
    s.boite((m, y + 0.02, 0.05), (l + 0.05, 0.05, 0.12), OR_ANCIEN, style=OR)
    for r, n in ((0.0, 5), (0.15, 4)):                         # deux rangs de feuilles d'acanthe
        for k in range(n):
            x = m + (k - (n - 1) / 2) * (l + 0.04) / n
            s.tube([(x, y + 0.05 + r, 0.06), (x, y + 0.17 + r, 0.10), (x, y + 0.20 + r, 0.155), (x, y + 0.165 + r, 0.175)], [0.040, 0.036, 0.024, 0.010], OR_ANCIEN if r else clair(coul, 0.1), 6, OR if r else UNI)
    for c in (-1, 1):
        s.tube([(m + c * (l / 2 - 0.02 + 0.055 * math.cos(t)), y + 0.36 + 0.045 * math.sin(t), 0.13) for t in np.linspace(0, math.tau, 9)[:-1]], 0.018, OR_ANCIEN, 5, OR, True)
    s.boite((m, y + 0.46, 0.08), (l + 0.16, 0.08, 0.20), clair(coul, 0.08))


def ecusson(s, o, u, k, fond, bord, motif):
    """Un petit écu peint à plat sur une poutre ; motifs inventés : bande, pal, croix, losange, besant."""
    o, u = np.array(o, float), np.array(u, float)
    n = np.cross(u, HAUT)
    forme = lambda r: [(-0.5 * r, 0.5 * r), (-0.5 * r, -0.05 * r), (-0.28 * r, -0.38 * r), (0.0, -0.55 * r), (0.28 * r, -0.38 * r), (0.5 * r, -0.05 * r), (0.5 * r, 0.5 * r)]
    s.poly(forme(k), tuple(o + n * 0.002), tuple(u), HAUT, bord, UNI, carte=False)
    s.poly(forme(k * 0.84), tuple(o + n * 0.004), tuple(u), HAUT, fond, UNI, carte=False)
    p = tuple(o + n * 0.006)
    if motif == 0:
        s.poly([(-0.40 * k, 0.20 * k), (-0.40 * k, 0.40 * k), (0.30 * k, -0.20 * k), (0.16 * k, -0.32 * k)], p, tuple(u), HAUT, bord, UNI, carte=False)
    elif motif == 1:
        s.poly([(-0.09 * k, 0.42 * k), (-0.09 * k, -0.42 * k), (0.09 * k, -0.42 * k), (0.09 * k, 0.42 * k)], p, tuple(u), HAUT, bord, UNI, carte=False)
    elif motif == 2:
        s.poly([(-0.07 * k, 0.42 * k), (-0.07 * k, -0.42 * k), (0.07 * k, -0.42 * k), (0.07 * k, 0.42 * k)], p, tuple(u), HAUT, bord, UNI, carte=False)
        s.poly([(-0.42 * k, 0.16 * k), (-0.42 * k, 0.02 * k), (0.42 * k, 0.02 * k), (0.42 * k, 0.16 * k)], p, tuple(u), HAUT, bord, UNI, carte=False)
    elif motif == 3:
        s.poly([(-0.24 * k, 0.02 * k), (0.0, -0.30 * k), (0.24 * k, 0.02 * k), (0.0, 0.34 * k)], p, tuple(u), HAUT, bord, UNI, carte=False)
    else:
        for x, y in ((-0.18, 0.20), (0.18, 0.20), (0.0, -0.14)):
            s.poly([(x * k + 0.10 * k * math.cos(t), y * k + 0.10 * k * math.sin(t)) for t in np.linspace(0, math.tau, 9)[:-1]], p, tuple(u), HAUT, bord, UNI, carte=False)


def cage_de_verre(s, x, z, l, p, h, verre, angle=0.0, bois=0x4A3326, feutre=0x2E4A3A):
    """Une vitrine que l'on regarde aussi d'en haut : le meuble, quatre montants, un dessus de verre. Rend le niveau du feutre."""
    with s.ici((x, 0, z), angle):
        s.boite((0, h / 2, 0), (l, h, p), bois, style=BOIS)
        s.boite((0, h + 0.01, 0), (l - 0.06, 0.02, p - 0.06), feutre, style=VELOURS)
        for cx, cz in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            s.boite((cx * (l / 2 - 0.012), h + verre / 2, cz * (p / 2 - 0.012)), (0.024, verre, 0.024), LAITON, style=OR)
        for c in (-1, 1):
            s.boite((0, h + verre, c * (p / 2 - 0.012)), (l, 0.024, 0.024), LAITON, style=OR)
            s.boite((c * (l / 2 - 0.012), h + verre, 0), (0.024, 0.024, p - 0.048), LAITON, style=OR)
        q, o = s.repere
        c = q @ np.array([0, h + verre / 2, 0]) + o
        s.fiche.setdefault("verres", []).append([round(float(k), 3) for k in c] + [l - 0.03, verre, p - 0.03, round(math.atan2(q[0, 2], q[0, 0]), 4)])
        s.solide((0, (h + verre) / 2, 0), (l, h + verre, p))
    return h + 0.02


def _meubler_museum(s):
    with s.ici((0, 0, 25.0)):
        porte_chateau(s, 0.0, 3.0, 2.0)
        # En bas : le dahu devant la porte, la licorne au sud, l'escargot au nord, les vitrines contre les murs.
        with s.ici((M_LARGE - 0.05, 0, 0), -math.pi / 2):
            enseigne(s, "MUSÉUM DES BÊTES APPROXIMATIVES", 0, 3.52, 0.0, 4.4, 50, 0x3E5A4C, 0xF4E4B8, 0.62)
        betes.dahu(s, 6.55, 0.0, -math.pi / 2)
        with s.ici((5.3, 0, 6.6)):
            s.boite((0, 0.15, 0), (1.5, 0.30, 2.9), 0x6A4630, style=BOIS, solide=True)
        betes.licorne(s, 5.3, 6.5, math.pi * 0.96, 0.30)
        with s.ici((5.7, 0, -6.6), -0.55):
            s.boite((0, 0.14, 0), (1.6, 0.28, 2.7), 0x5A5C64, solide=True)
            for q in range(9):                                      # le vibreur rouge et blanc
                for c in (-1, 1):
                    s.boite((c * 0.86, 0.16, -1.2 + 0.30 * q), (0.12, 0.32, 0.30), (0xC8303A, 0xF4F0E8)[q % 2])
            for q in range(6):
                s.boite((-0.66 + 0.264 * q, 0.283, 1.18), (0.264, 0.006, 0.12), (0xF4F0E8, 0x2A2630)[q % 2], biseau=0.0)
                s.boite((-0.66 + 0.264 * q, 0.283, 1.06), (0.264, 0.006, 0.12), (0x2A2630, 0xF4F0E8)[q % 2], biseau=0.0)
        betes.escargot(s, 5.7, -6.6, -0.55, 0.28)
        y = cage_de_verre(s, 7.75, -3.3, 1.5, 0.80, 0.80, 0.62, -math.pi / 2)
        betes.poisson_chat(s, 7.72, y, -3.3, -math.pi / 2 + 0.45, 0.92)
        for q in range(3):
            s.boule((7.62, y + 0.012, -3.75 + 0.42 * q), (0.05, 0.014, 0.035), (0xB8A078, 0x8A8070, 0xC9B890)[q], 8, 5, UNI)
        y = cage_de_verre(s, 7.75, 3.3, 1.5, 0.80, 0.80, 0.40, -math.pi / 2)
        for q, (x, z, k) in enumerate(((7.80, 2.92, 1.1), (7.70, 3.32, 1.35), (7.84, 3.70, 1.0))):
            s.boite((x, y + 0.03, z), (0.40 * k, 0.06, 0.36 * k), 0xA89C88, 0.3 * q, PIERRE, biseau=0.03)
            betes.oeuf_au_plat(s, x, y + 0.062, z, 0.95 * k, q)
        y = cage_de_verre(s, 0.62, 2.55, 0.70, 0.70, 0.92, 0.45, math.pi / 2)            # la mouche : il n'y a rien à voir
        s.boite((0.62, y + 0.02, 2.55), (0.20, 0.04, 0.20), 0xF4EEDC)
        y = cage_de_verre(s, 0.62, -2.55, 1.1, 0.70, 0.80, 0.55, math.pi / 2)
        betes.serpent_a_sonnette(s, 0.62, y, -2.55, math.pi / 2, 0.95)
        with s.ici((M_LARGE, 0, 0), -math.pi / 2):                            # les ardoises aux trilobites, les ammonites
            for q, z in enumerate((-9.6, -7.4)):
                s.boite((z, 2.25, 0.05), (1.7, 1.75, 0.10), (0x5A6070, 0x525866)[q], style=PIERRE)
            betes.trilobite(s, (-9.95, 2.45, 0.11), 0.18, 1.15)
            betes.trilobite(s, (-9.25, 2.05, 0.11), 0.0, 0.70, 0x545A66)
            betes.ammonite(s, (-7.40, 2.25, 0.11), 0.0, 1.55)
            for q, z in enumerate((7.4, 9.6)):
                s.boite((z, 2.25, 0.05), (1.7, 1.75, 0.10), (0x9A8E7A, 0x8E8472)[q], style=PIERRE)
            betes.ammonite(s, (7.15, 2.45, 0.11), 0.0, 1.05, 0xC9A878)
            betes.ammonite(s, (7.80, 1.95, 0.11), 0.0, 0.70, 0xA88E6A)
            semelle = [(0.115 * math.cos(a) * (1.0 if math.sin(a) > -0.1 else 0.80), 0.30 * math.sin(a)) for a in np.linspace(0, math.tau, 25)[:-1]]      # une très vieille sandale
            for c, y0 in ((-0.28, 2.02), (0.22, 2.50)):
                s.poly([(9.6 + c + a, y0 + b) for a, b in semelle], (0, 0, 0.102), (1, 0, 0), HAUT, 0x5E5648, UNI, carte=False)
                for q in range(9):
                    s.boule((9.6 + c + 0.05 * math.cos(q * 2.2), y0 + 0.21 - 0.052 * q, 0.103), (0.014, 0.014, 0.006), 0x9A8E7A, 6, 4, UNI)
        for x, z, v in ((2.4, M_DEMI - 0.24, -1), (6.2, M_DEMI - 0.24, -1)):         # les bocaux, sous le mur du sud
            ici, ys, l = rayonnage(s, x, z, 3.3, True, v, 2.6, 0.42, 4, 0x5A3E2A)
            with ici():
                for j, yy in enumerate(ys[:4]):
                    for q in range(11):
                        k = 1.9 + 0.8 * alea(q * 7 + j * 3 + x)
                        bocal(s, -l / 2 + 0.17 + 0.292 * q, yy, 0.02 + 0.05 * (q % 2), (0x9AC0A0, 0xC9B070, 0x8AA8C0, 0xB89AB8, 0xA8BE7A)[(q + 2 * j) % 5], k, (0x3A3C46, 0x8A5A34, 0xC9A24A)[(q + j) % 3], 10)
                s.ecriteau("NE PAS OUVRIR (SURTOUT LE TROISIÈME)", (0, 2.44, 0.232), 0.0, 17, 0xF4E4B8)
        # Le grand escalier : le silure couronné nage dans le vide, sous la verrière.
        betes.silure(s, (4.3, 7.15, -17.4), math.pi / 2 + 0.12, 5.4, M2 + 0.5)
        with s.ici((4.3, 0, -18.55)):                                         # la balance de la pesée officielle
            s.boite((0, 0.10, 0), (2.2, 0.20, 0.9), 0x5A3826, style=BOIS, solide=True)
            s.boite((0, 0.24, 0), (1.9, 0.08, 0.7), 0xC9A24A, style=METAL)
            s.tube([(-0.95, 0.20, -0.30), (-0.95, 1.55, -0.30)], 0.045, 0x3A3C46, 8, METAL)
            s.tour((-0.95, 1.68, -0.30), [(0.0, -0.05), (0.24, -0.05), (0.26, 0.0), (0.24, 0.05), (0.0, 0.05)], 0xF4EEDC, 22, UNI, base=rot((1, 0, 0), math.pi / 2))
            s.tube([(-0.95, 1.68, -0.24), (-0.80, 1.80, -0.24)], 0.010, 0xC8303A, 5, UNI)
            for q in range(9):
                a = math.pi * (1.25 - 1.5 * q / 8)
                s.boite((-0.95 + 0.20 * math.cos(a), 1.68 + 0.20 * math.sin(a), -0.247), (0.012, 0.012, 0.004), 0x2A2630, biseau=0.0)
        # En haut : le mammouth, les papillons de pare-brise, le nid-de-poule.
        with s.ici((0, M1, 0)):
            with s.ici((4.3, 0, -4.4)):
                s.tour((0, 0, 0.3), [(0.0, 0.0), (2.55, 0.0), (2.55, 0.05), (2.45, 0.08), (0.0, 0.08)], 0x5A3E2A, 40, BOIS)
                for q in range(18):                                 # le cordon rouge et ses poteaux
                    a = math.tau * q / 18
                    if q % 2 == 0:
                        s.tour((2.78 * math.cos(a), 0, 0.3 + 2.78 * math.sin(a)), [(0.10, 0.0), (0.09, 0.03), (0.018, 0.05), (0.018, 0.82), (0.045, 0.86), (0.0, 0.92)], OR_ANCIEN, 9, OR)
                    b0, b1 = math.tau * (q // 2) / 9, math.tau * (q // 2 + 1) / 9
                    if q % 2 == 0:
                        s.tube([(2.78 * math.cos(b0 + (b1 - b0) * t), 0.80 - 0.22 * math.sin(math.pi * t), 0.3 + 2.78 * math.sin(b0 + (b1 - b0) * t)) for t in np.linspace(0, 1, 9)], 0.022, 0xA82A34, 6, VELOURS)
                s.colonne_solide(0, 0, 0.3, 2.78, 1.2)
            betes.mammouth(s, 4.3, -4.6, math.pi, 0.98)
            betes.nid_de_poule(s, 4.3, 7.4, 0.25)
            for (x, z, a, g) in ((0.02, 2.5, math.pi / 2, 0), (0.02, -2.5, math.pi / 2, 7), (0.02, 7.4, math.pi / 2, 3), (M_LARGE - 0.02, 4.0, -math.pi / 2, 5), (M_LARGE - 0.02, -4.0, -math.pi / 2, 9), (M_LARGE - 0.02, 10.4, -math.pi / 2, 2)):
                betes.papillons(s, (x, 2.0, z), a, 4, 3, g)
            for x, z, a in ((1.1, 10.8, 0.6), (7.4, 1.9, -math.pi / 2), (1.2, -10.9, 0.3)):
                banc_musee(s, x, z, False) if a == -math.pi / 2 else banc_musee(s, x, z, True)
            # La chambre du conseil : le bureau, les livres, le conservateur qui dort.
            tapis(s, 4.3, 17.6, 5.4, 5.6, 0x2F4E5E, 0xD9B878, 0.0)
            with s.ici((4.3, 0, 18.9), math.pi):
                s.boite((0, 0.76, 0), (2.3, 0.06, 1.05), 0x5A3420, style=BOIS)
                s.boite((0, 0.795, 0), (1.9, 0.008, 0.75), 0x3E5A4C, style=VELOURS, biseau=0.0)
                for c in (-1, 1):
                    s.boite((c * 0.82, 0.37, 0), (0.56, 0.72, 0.92), 0x6A4030, style=BOIS)
                    for j in range(3):
                        s.boite((c * 0.82, 0.15 + 0.22 * j, 0.468), (0.46, 0.18, 0.02), 0x7A4E3A, style=BOIS)
                        s.boule((c * 0.82, 0.15 + 0.22 * j, 0.490), 0.018, OR_ANCIEN, 6, 5, OR)
                s.boite((0, 0.50, 0.40), (1.1, 0.46, 0.03), 0x6A4030, style=BOIS)
                s.solide((0, 0.4, 0), (2.3, 0.8, 1.05))
                yy = 0.80
                for q in range(5):
                    yy = livre(s, -0.86, yy if q else 0.80, -0.10, 0.25 * math.sin(q * 2.3), (0x7E2B33, 0x2F4E8E, 0x5E7A4A, 0xC9A24A, 0x5A3826)[q], (0.24, 0.045, 0.32)) or yy + 0.045
                s.tour((0.86, 0.80, -0.12), [(0.0, 0.0), (0.085, 0.0), (0.085, 0.02), (0.015, 0.035), (0.013, 0.28), (0.0, 0.30)], OR_ANCIEN, 12, OR)
                s.tube([(0.70, 1.10, -0.12), (1.02, 1.10, -0.12)], 0.062, 0x2E7A56, 12, FAIENCE)
                s.lampe((0.86, 1.02, -0.05), 9.0, 0xFFD890, 0.08, perso=0.4)
                enseigne(s, "NE PAS RÉVEILLER", 0, 0.52, 0.425, 0.98, 17, 0x3E2A1E, 0xF4E4B8, 0.24)
            fauteuil(s, 4.3, 20.02, math.pi, 0x5E3A2A, k=1.02)
            betes.conservateur(s, 4.3, 0.0, 19.62, math.pi)
            for x, z, long_x, v in ((0.24, 17.5, False, 1), (2.0, M_SUD - 0.24, True, -1), (6.6, M_SUD - 0.24, True, -1)):
                l0 = 1.5 if not long_x else 2.9
                ici, ys, l = rayonnage(s, x, z, l0, long_x, v, 2.7, 0.40, 6, 0x4E3222)
                with ici():
                    for j, yy in enumerate(ys[:6]):
                        rang_livres(s, -l / 2 + 0.03, l / 2 - 0.03, yy, ys[1] - ys[0] - 0.06, 0.26, 0.02, 3 * j + int(x * 7))
            with s.ici((7.35, 0, 20.5)):                              # un globe, à peu près
                s.tour((0, 0, 0), [(0.0, 0.0), (0.30, 0.0), (0.27, 0.05), (0.05, 0.09), (0.04, 0.52), (0.0, 0.54)], 0x5A3826, 14, BOIS)
                s.boule((0, 0.92, 0), 0.36, 0x6EA6C0, 22, 14, UNI)
                for a, b, r in ((0.4, 0.3, 0.17), (1.3, -0.2, 0.13), (2.4, 0.4, 0.19), (3.7, 0.1, 0.15), (4.8, -0.5, 0.12), (5.5, 0.5, 0.14)):
                    d = np.array([math.cos(a) * math.cos(b), math.sin(b), math.sin(a) * math.cos(b)])
                    s.boule(np.array([0, 0.92, 0]) + d * 0.285, r * 0.62, 0xC9B070, 9, 7, UNI)
                s.tube([(0.41 * math.cos(a), 0.92 + 0.41 * math.sin(a), 0) for a in np.linspace(-1.35, 1.75, 15)], 0.014, OR_ANCIEN, 6, OR)
                s.colonne_solide(0, 0, 0, 0.42, 1.3)
        # La lumière des soirs.
        for z in (-8.2, 0.0, 8.2):
            suspension(s, 3.1, 3.05, z, M1 - 0.4, 0x3E5A4C, 0.30, 34.0, "email", 0.6)
        for z in (-10.4, -1.0, 4.6, 10.4):
            lustre_couronne(s, 4.3, M1 + 4.15, z, M2 - 0.02, 0.75, 8, 5.0, OR_ANCIEN, OR, perso=0.6)
        lustre_couronne(s, 4.3, M1 + 3.6, 17.5, M2 - 0.26, 0.85, 10, 5.0, OR_ANCIEN, OR, perso=0.6)
        for x, z, y in ((1.0, -13.4, 3.0), (7.6, -13.4, 3.0), (1.0, -13.4, M1 + 3.0), (7.6, -13.4, M1 + 3.0)):
            s.lampe((x, y, z), 14.0, 0xFFD9A0, 0.15, perso=0.4)
            s.boule((x, y, -12.97), (0.10, 0.14, 0.09), 0xFFEFC8, 10, 8, LUMIERE)
            s.boite((x, y - 0.17, -12.94), (0.10, 0.06, 0.08), OR_ANCIEN, style=OR)
        s.lampe((4.3, 2.2, -15.0), 12.0, 0xFFD9A0, 0.2, perso=0.3)
        for x, y, z, a, titre, texte in CARTELS_MUSEUM:
            with s.ici((0, y, 0)):
                cartel(s, x, z, a, titre, texte)


CARTELS_MUSEUM = [
    (2.6, 0.0, -1.75, -math.pi / 2, "L'ancien hôtel de ville", "Bâti de 1527 à 1531, sur la grande\nmaison des Halles. La mairie est partie\nen 1823. Les bêtes sont restées."),
    (4.55, 0.0, 1.15, -math.pi / 2, "Le dahu", "Deux pattes courtes du même côté :\nidéal en montagne, à condition\nde ne jamais faire demi-tour."),
    (3.75, 0.0, 6.0, -math.pi / 2, "La licorne de Loire", "Pêchée un soir de grosse pluie.\nLa corne est d'origine.\nElle s'ouvre par temps humide."),
    (4.35, 0.0, -4.85, -0.55, "L'escargot de course", "Record du tour de la ville : onze jours,\nboulevards compris.\nContrôle antidopage : laitue."),
    (6.75, 0.0, -2.35, -math.pi / 2, "Le poisson-chat", "Il adore le poisson et déteste l'eau.\nIl a donc du mal\nà se regarder en face."),
    (6.75, 0.0, 2.45, -math.pi / 2, "Œufs au plat fossiles", "Cuits il y a cent millions d'années.\nLe jaune est resté coulant\njusqu'au crétacé."),
    (1.45, 0.0, 3.25, math.pi / 2, "Mouche commune", "Elle était là il y a une minute."),
    (1.45, 0.0, -3.45, math.pi / 2, "Serpent à sonnette", "Espèce des pistes cyclables.\nIl prévient toujours.\nOn ne l'écoute jamais."),
    (4.3, 0.0, -16.2, 0.0, "Le silure couronné", "Regardez en l'air. Cinq mètres vingt,\ncouronne non comprise.\nLe pêcheur, lui, dit six."),
    (1.05, M1, -7.6, -0.35, "Le mammouth frileux", "Le climat s'est réchauffé. Pas lui.\nÉcharpe tricotée par les amis\ndu Muséum, en neuf hivers."),
    (1.0, M1, 3.75, math.pi / 2, "Papillons de pare-brise", "Espèce urbaine, très commune.\nSe pose le matin, sans bruit.\nPiqûre : trente-cinq euros."),
    (4.3, M1, 5.55, math.pi, "Le nid-de-poule", "Pondu en pleine chaussée.\nLa mairie couve le dossier.\nÉclosion prévue avant les élections."),
    (6.9, M1, 11.3, math.pi, "Les poutres aux écus", "Des bois peints d'écus, du XIIIe siècle,\ndormaient dans la charpente.\nOn les a retrouvés en 2007."),
    (2.3, M1, 17.2, math.pi, "Le conservateur", "Il a demandé à rester.\nCire, laine et vraie moustache.\nIl ronfle un peu, le mardi."),
]


def museum(s):
    maison_des_halles(s)
    _meubler_museum(s)
