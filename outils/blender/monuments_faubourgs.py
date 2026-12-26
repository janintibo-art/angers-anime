"""Quatre églises que l'on visite, de la colline de l'Esvière au bord de la Loire (voir salles.py) : la chapelle de l'Esvière,
la Madeleine, Saint-Léonard et l'église de Sainte-Gemmes-sur-Loire.

Aucun plan d'architecte n'en est publié : les murs viennent du relevé de l'IGN (contour et hauteurs, à un mètre près), des
dossiers de l'Inventaire pour l'histoire, et le dedans est supposé. Ce qui est vrai, supposé ou inventé est noté dans
outils/monuments/SOURCES.md. Statues, autels et vitraux sont des figures simples, sans modèle.
"""
import math

import numpy as np

from demeures import assiette
from monuments import *  # noqa: F401,F403
from monuments import _cintre, _long, _unit
from monuments_palais import cage_de_verre, enseigne, garde_corps, plafond_plat, sol_plat, voute_aretes
from monuments_sud import (chaire_a_precher, chevet, cintre_de_bois, corde_de_cloche, demi_voute, fonts, jours_hauts, lutrin,
                           mur_a_baies, niche_profonde, pans, passage, petit_orgue, pignon, porte_close, rang_de_bancs,
                           rang_de_stalles, retable)

CARMIN, BLEU_NUIT, VERT_VITRAIL, OR_VITRAIL = 0xB8283A, 0x24407E, 0x2E7A56, 0xE09A2A


def lapin(s, x, y, z, angle=0.0, k=1.0, coul=0xC9A890, style=UNI, oeil=True, dresse=False, croque=False):
    """Un lapin assis (ou dressé sur ses pattes), qui regarde vers +z. `k` = 1 : trente centimètres sans les oreilles.
    `croque` : il est en chocolat, et quelqu'un a goûté une oreille."""
    with s.ici((x, y, z), angle):
        K = lambda *p: tuple(k * q for q in p)
        h = 0.10 if dresse else 0.0
        s.boule(K(0, 0.12 + h * 0.5, -0.03), K(0.095, 0.12 + h * 0.7, 0.115), coul, 12, 9, style)
        s.boule(K(0, 0.245 + h * 1.6, 0.055), K(0.066, 0.064, 0.075), coul, 11, 8, style)
        s.boule(K(0, 0.09, -0.145), 0.036 * k, clair(coul, 0.45), 8, 6, style)
        for c in (-1, 1):
            if croque and c > 0:
                s.tube([K(0.028, 0.295 + h * 1.6, 0.035), K(0.035, 0.335 + h * 1.6, 0.022)], [0.017 * k, 0.020 * k], coul, 7, style)
            else:
                s.tube([K(c * 0.028, 0.295 + h * 1.6, 0.035), K(c * 0.042, 0.385 + h * 1.6, 0.010), K(c * 0.050, 0.460 + h * 1.6, 0.005)], [0.017 * k, 0.024 * k, 0.006 * k], coul, 7, style)
            s.boule(K(c * 0.075, 0.040, 0.030), K(0.032, 0.040, 0.075), coul, 8, 6, style)
            s.boule(K(c * 0.040, 0.020 + h * 1.9, 0.105 + h * 0.2), K(0.020, 0.020, 0.034), clair(coul, 0.10), 7, 5, style)
            if oeil:
                s.boule(K(c * 0.045, 0.265 + h * 1.6, 0.100), 0.011 * k, 0x1C1820, 6, 5, UNI)
        s.boule(K(0, 0.238 + h * 1.6, 0.130), K(0.010, 0.008, 0.008), 0xD88A8A if oeil else coul, 5, 4, UNI)


def grille_de_choeur(s, a, b, m, large, haut, coul=0x2A2A32, porte=False):
    """Une clôture de fer dans un arc plein cintre du pan a → b : des barreaux jusqu'à la courbe, des volutes, des pointes d'or."""
    with repere_mur(s, a, b):
        r, base = large / 2, haut - large / 2
        n = int(round(large / 0.17))
        for k in range(n + 1):
            x = -r + 0.03 + (large - 0.06) * k / n
            top = base + math.sqrt(max(0.0, r * r - x * x)) - 0.02
            s.tube([(m + x, 0.0, 0), (m + x, top, 0)], 0.013, coul, 6, METAL)
            if 0 < k < n:
                s.boule((m + x, 1.36, 0), 0.030, OR_ANCIEN, 7, 5, OR)
        for y in (0.10, 1.10, 1.62, base):
            s.boite((m, y, 0), (large - 0.04, 0.045, 0.035), coul, style=METAL)
        for k in range(4):
            x = m - r + large * (k + 0.5) / 4
            for c in (-1, 1):
                s.tube([(x + c * (0.02 + 0.095 * (1 - t / 7.2)) * math.cos(t), 1.36 + 0.13 * (1 - t / 8.5) * math.sin(t) * c, 0.0) for t in np.linspace(0, 6.6, 13)], 0.010, coul, 5, METAL)


# --- La chapelle de l'Esvière -------------------------------------------------------------------------------------------------------

def chapelle_esviere(s):
    """D'après le relevé de l'IGN : une petite croix (nef et chœur de 17 m, bras de 11,8 m, 4,6 m de large dedans), et à droite le
    chœur des religieuses, 19,8 m sur 6,1, ouvert sur l'autel par deux arcades. Berceaux de bois peints : supposés."""
    oz = 10.0
    pierre, enduit, bois, ciel_peint = 0xEADFC8, 0xF2EAD8, 0x7A5236, 0x35568E
    r, y0, fl = 2.3, 5.1, 2.9                                   # demi-largeur des bras, naissance et montée des berceaux
    a0, a1, c1 = 5.8, 10.4, 17.0                                # la croisée, le mur de l'autel
    k0, n0, n1 = 10.9, 2.9, 22.7                                # le chœur des religieuses
    contour = [(0, -r), (a0, -r), (a0, -6.2), (a1, -6.2), (a1, -r), (c1, -r), (c1, n1), (k0, n1), (k0, 5.6), (a0, 5.6), (a0, r), (0, r)]
    with s.ici((0, 0, oz)):
        s.fiche["contour"] = [[x, round(z + oz, 3)] for x, z in contour]
        s.fiche.update(milieu=oz, hauteur=8.4, soleil=[0.42, -0.62, -0.66])
        s.soleil((0.42, -0.62, -0.66), 7.0, 0xFFF0D4, angle=0.010)
        sol_plat(s, [(0, -r), (a0, -r), (a0, -6.2), (a1, -6.2), (a1, -r), (c1, -r), (c1, r), (a1, r), (a1, 5.6), (a0, 5.6), (a0, r), (0, r)], 0.0, 0xE4D8C0, CABOCHON)
        sol_plat(s, [(k0, n0), (c1, n0), (c1, n1), (k0, n1)], 0.0, 0xA87848, PARQUET)
        sol_plat(s, [(a1, r), (c1, r), (c1, n0), (a1, n0)], 0.0, 0xD8CCB4, DALLES)
        s.lots[-1]["est_sol"] = False
        haut = [(0.0, y0), (2 * r, y0)]
        dome = cintre_de_bois(2 * r, y0, fl)
        # Les murs de la croix. Deux fenêtres dans la nef, une grande au bout de chaque bras, l'autel contre le mur du fond.
        lancette, grande = (2.0, 4.7, 0.85, 1), (1.9, 6.3, 1.7, 1)
        face(s, (0, r), (0, -r), 0, 8.4, pierre, trous=[(r, 5.1, 7.1, 2.0, 3)])
        with repere_mur(s, (0, r), (0, -r)):
            rosace(s, r, 6.1, 0.92, 0x7A3A8E)
        mur_a_baies(s, (0, -r), (a0, -r), y0 + 0.1, pierre, [3.2], lancette, (BLEU_NUIT,), 0.5, 40.0)
        mur_a_baies(s, (a0, r), (0, r), y0 + 0.1, pierre, [a0 - 3.2], lancette, (CARMIN,), 0.5, 26.0)
        face(s, (a0, -r), (a0, -6.2), 0, y0 + 0.1, pierre)
        mur_a_baies(s, (a0, -6.2), (a1, -6.2), 8.4, pierre, [r], grande, (VERT_VITRAIL,), 0.5, 55.0)
        face(s, (a1, -6.2), (a1, -r), 0, y0 + 0.1, pierre)
        mur_a_baies(s, (a1, -r), (c1, -r), y0 + 0.1, pierre, [3.3], lancette, (OR_VITRAIL,), 0.5, 40.0)
        face(s, (c1, -r), (c1, r), 0, 8.4, pierre)
        mur_a_baies(s, (a1, 5.6), (a0, 5.6), 8.4, pierre, [r], (2.75, 6.5, 1.7, 1), (CARMIN,), 0.5, 34.0)
        face(s, (a0, 5.6), (a0, r), 0, y0 + 0.1, pierre)
        # Le mur entre l'autel et le chœur des religieuses : deux arcades et leurs grilles ; une petite porte depuis le bras.
        arcades = [(1.95, 2.3, 3.9, 2), (4.75, 2.3, 3.9, 2)]
        mur_epais(s, (a1, 2.6), (c1, 2.6), 0.6, 8.2, pierre, arcs=arcades, y1b=y0 + 0.1)
        for m, l, h, c in arcades:
            grille_de_choeur(s, (a1, 2.6), (c1, 2.6), m, l, h)
            s.solide((a1 + m, h / 2, 2.6), (l, h, 0.10))
        s.solide((13.7, (3.9 + 8.4) / 2, 2.6), (6.6, 4.5, 0.6))
        porte = (1.35, 1.25, 2.45, 2)
        face(s, (a1, r), (a1, 5.6), 0, y0 + 0.1, pierre, arcs=[(porte[0] + 0.6, *porte[1:])])
        passage(s, (a1, r), (a1, 5.6), porte[0] + 0.6, *porte[1:], 0.5, pierre)
        face(s, (k0, 5.6), (k0, n0), 0, 8.2, enduit, arcs=[(5.6 - r - porte[0] - 0.6, *porte[1:])])
        zp = r + porte[0] + 0.6
        sol_plat(s, [(a1, zp - 0.63), (k0, zp - 0.63), (k0, zp + 0.63), (a1, zp + 0.63)], 0.0, 0xD8CCB4, DALLES)
        s.lots[-1]["est_sol"] = False
        s.solide(((a1 + k0) / 2, 4.2, (n0 - 0.6 + zp - 0.625) / 2), (0.5, 8.4, zp - 0.625 - n0 + 0.6))
        s.solide(((a1 + k0) / 2, 4.2, (zp + 0.625 + 5.6) / 2), (0.5, 8.4, 5.6 - zp - 0.625))
        s.solide(((a1 + k0) / 2, (2.45 + 8.4) / 2, zp), (0.5, 5.95, 1.25))
        # Le chœur des religieuses : cinq fenêtres à l'est, trois au jardin.
        claire = (2.1, 4.6, 0.95, 2)
        est = [2.0 + 3.95 * k for k in range(5)]
        face(s, (c1, n0), (c1, n1), 0, 5.0, enduit, UNI, trous=[(m, *claire) for m in est])
        jours_hauts(s, (c1, n0), (c1, n1), est, claire, 0.5, 34.0, pierre)
        face(s, (c1, n1), (k0, n1), 0, 8.2, enduit, UNI, trous=[(3.05, 5.2, 6.9, 1.7, 3)])
        with repere_mur(s, (c1, n1), (k0, n1)):
            rosace(s, 3.05, 6.05, 0.80, 0x2E5AA8)
        ouest = [3.0 + 5.0 * k for k in range(3)]
        face(s, (k0, n1), (k0, 5.6), 0, 5.0, enduit, UNI, trous=[(m, *claire) for m in ouest])
        jours_hauts(s, (k0, n1), (k0, 5.6), ouest, claire, 0.5, 26.0, pierre)
        # Les berceaux de bois peints d'étoiles, les sablières, les poutres.
        for x0, x1 in ((0.0, a0), (a1, c1)):
            berceau(s, x0, x1, -r, r, y0, fl, ciel_peint, BOIS, "x", nu=8, nv=16, doubleaux=[x0 + (x1 - x0) * k / 3 for k in ((0, 1, 2) if x0 == 0 else (1, 2, 3))], nervure=bois, r=0.075)
        for z0, z1 in ((-6.2, -r), (r, 5.6)):
            berceau(s, a0, a1, z0, z1, y0, fl, ciel_peint, BOIS, "z", nu=6, nv=16, doubleaux=[z0 + (z1 - z0) * k / 2 for k in ((0, 1) if z0 < 0 else (1, 2))], nervure=bois, r=0.075)
        voute_aretes(s, [(a0, -r), (a1, -r), (a1, r), (a0, r)], y0, fl, ciel_peint, BOIS, 0.0, 14, 10, arcs=bois, r=0.10)
        for c in (-1, 1):                                       # les arêtes de la croisée
            s.tube([(8.1 + r * t, y0 + fl * math.sqrt(max(0.0, 1 - t * t)) - 0.05, c * r * t) for t in np.linspace(-1, 1, 25)], 0.08, bois, 6, BOIS, bouts=False)
        s.tour((8.1, y0 + fl - 0.34, 0), [(0.0, 0.0), (0.10, 0.02), (0.26, 0.10), (0.30, 0.20), (0.30, 0.34)], OR_ANCIEN, 12, OR)
        berceau(s, k0, c1, n0, n1, 4.9, 3.1, 0xB98A58, BOIS, "z", nu=16, nv=18, doubleaux=[n0 + (n1 - n0) * k / 5 for k in range(6)], nervure=bois, r=0.085)
        for q in range(150):                                    # les étoiles
            t, a = alea(q * 3 + 1), 0.16 + 0.68 * alea(q * 7 + 2)
            u = 2 * a - 1
            y = y0 + fl * math.sqrt(1 - u * u) - 0.11
            if q % 5 < 2:
                p = (0.2 + 5.4 * t, y, r * u)
            elif q % 5 == 2:
                p = (10.7 + 6.0 * t, y, r * u)
            elif q % 5 == 3:
                p = (8.1 + r * u, y, -6.0 + 3.5 * t)
            else:
                p = (8.1 + r * u, y, 2.5 + 2.9 * t)
            s.boule(p, (0.050, 0.028, 0.050) if q % 3 else (0.075, 0.030, 0.075), 0xFFE27A, 6, 4, UNI)
        for (xa, za), (xb, zb) in (((0, -r), (a0, -r)), ((a0, r), (0, r)), ((a1, -r), (c1, -r)), ((c1, r), (a1, r)), ((a0, -r), (a0, -6.2)), ((a1, -6.2), (a1, -r)), ((a1, r), (a1, 5.6)), ((a0, 5.6), (a0, r))):
            long = _long((xa, za), (xb, zb))[2]
            with repere_mur(s, (xa, za), (xb, zb)):
                s.boite((long / 2, y0 + 0.02, 0.07), (long, 0.24, 0.14), bois, style=BOIS, sans="xXz")
                s.boite((long / 2, y0 - 0.13, 0.05), (long, 0.06, 0.10), OR_ANCIEN, style=OR, sans="xXz")
        for (xa, za), (xb, zb) in (((c1, n0), (c1, n1)), ((k0, n1), (k0, n0))):
            long = _long((xa, za), (xb, zb))[2]
            with repere_mur(s, (xa, za), (xb, zb)):
                s.boite((long / 2, 4.92, 0.08), (long, 0.26, 0.16), bois, style=BOIS, sans="xXz")
        for x in (2.9, 13.7):
            s.boite((x, y0 + 0.10, 0), (0.22, 0.26, 2 * r), bois, style=BOIS, sans="zZ")
            s.tube([(x, y0 + 0.2, 0), (x, y0 + fl - 0.1, 0)], 0.07, bois, 8, BOIS)
        for k in range(1, 5):
            z = n0 + (n1 - n0) * k / 5
            s.boite((13.95, 5.0, z), (c1 - k0, 0.26, 0.22), bois, style=BOIS, sans="xX")
            s.tube([(13.95, 5.1, z), (13.95, 7.9, z)], 0.07, bois, 8, BOIS)
        for x in (a0, a1):                                      # les piliers de la croisée, engagés dans les angles
            for c in (-1, 1):
                colonne(s, x, c * r, y0 + 0.02, 0.17, clair(pierre, 0.05), 0.42, 0.45, 10)
    return contour


def reine_au_lapin(s, x, z, angle=0.0, y=0.0):
    """La reine Yolande en pierre blonde ; un lapin s'est mis à l'abri dans les plis de sa robe. Figure inventée."""
    statue(s, x, z, angle, 1.12, y, 0xEFE4CC, "porte", None, "couronne")
    with s.ici((x, y, z), angle):
        lapin(s, 0.0, 1.13, 0.40, 0.0, 0.72, 0xE4D6BA, UNI, False)
        for c in (-1, 1):
            s.nappe(lambda u, v, c=c: (c * (0.24 + 0.22 * v + 0.03 * math.sin(9 * u)), 1.30 - 1.26 * v, -0.06 + 0.34 * (u - 0.5) * (1 + 0.5 * v)), 8, 8, 0xE6D9BE, UNI, envers=c > 0)
            s.nappe(lambda u, v, c=c: (c * (0.22 + 0.22 * v + 0.03 * math.sin(9 * u)), 1.30 - 1.26 * v, -0.06 + 0.34 * (u - 0.5) * (1 + 0.5 * v)), 8, 8, 0xE6D9BE, UNI, envers=c < 0)


def _meubler_esviere(s):
    with s.ici((0, 0, 10.0)):
        porte_chateau(s, 0.0, 2.9, 1.7)
        # La croix : l'autel et son grand retable de tuffeau, la petite statue dans sa niche.
        s.boite((15.35, 0.08, 0), (3.3, 0.16, 4.6), 0xD9CDB6, style=DALLES, biseau=0.02, solide=True)
        s.boite((13.62, 0.04, 0), (0.30, 0.08, 4.6), 0xC9BDA4, style=DALLES, biseau=0.01)
        with s.ici((16.98, 0.16, 0), -math.pi / 2):
            tuf, marbre = 0xF0E6D0, 0x7E3A40
            s.boite((0, 0.75, 0.28), (4.3, 1.5, 0.56), tuf, style=PIERRE)
            s.boite((0, 1.55, 0.30), (4.44, 0.12, 0.66), clair(tuf, 0.08))
            s.boite((0, 3.05, 0.10), (4.2, 2.9, 0.20), tuf, style=PIERRE)
            for c in (-1, 1):
                for m in (1.95, 1.12):
                    s.tour((c * m, 1.61, 0.40), [(0.0, 0.0), (0.19, 0.0), (0.19, 0.08), (0.14, 0.14), (0.125, 0.18), (0.115, 2.10), (0.14, 2.14)], marbre, 14, MARBRE)
                    chapiteau(s, c * m, 3.75, 0.40, 0.115, OR_ANCIEN, 0.34, 7)
                s.boite((c * 1.535, 2.75, 0.215), (0.46, 1.5, 0.05), 0x35568E)
                lis(s, (c * 1.535, 2.80, 0.245), (1, 0, 0), HAUT, 0.42)
                s.tour((c * 1.95, 4.62, 0.36), [(0.0, 0.0), (0.12, 0.0), (0.09, 0.10), (0.15, 0.24), (0.10, 0.36), (0.04, 0.44), (0.0, 0.62)], OR_ANCIEN, 10, OR)      # un pot à feu
            s.boite((0, 4.30, 0.34), (4.5, 0.34, 0.60), tuf)
            s.boite((0, 4.52, 0.38), (4.7, 0.12, 0.72), clair(tuf, 0.08))
            s.extruder([(-1.45, 0.0), (1.45, 0.0), (1.45, 0.16), (0.95, 0.30), (0.60, 0.80), (0.0, 1.06), (-0.60, 0.80), (-0.95, 0.30), (-1.45, 0.16)], (0, 4.58, 0.12), (1, 0, 0), HAUT, 0.36, tuf, UNI, carte=True)
            s.tour((0, 5.10, 0.50), [(0.0, 0.0), (0.26, 0.0), (0.24, 0.05), (0.0, 0.07)], OR_ANCIEN, 18, OR, base=rot((1, 0, 0), math.pi / 2))
            for q in range(12):
                a = math.tau * q / 12
                s.tube([(0.26 * math.cos(a), 5.10 + 0.26 * math.sin(a), 0.52), ((0.40 + 0.08 * (q % 2)) * math.cos(a), 5.10 + (0.40 + 0.08 * (q % 2)) * math.sin(a), 0.52)], [0.022, 0.004], OR_ANCIEN, 5, OR)
            s.boite((0, 1.98, 0.36), (0.86, 0.10, 0.44), clair(tuf, 0.08))        # la niche dorée
            for c in (-1, 1):
                s.boite((c * 0.46, 2.75, 0.26), (0.12, 1.5, 0.16), OR_ANCIEN, style=OR)
            s.tube([(0.46 * math.cos(a), 3.46 + 0.42 * math.sin(a), 0.28) for a in np.linspace(0, math.pi, 13)], 0.07, OR_ANCIEN, 8, OR)
            s.rect((-0.42, 2.02, 0.205), (0.84, 0, 0), (0, 1.46, 0), 0x24407E, VELOURS)
            statue(s, 0, 0.36, 0.0, 0.46, 2.03, 0xFBF6EC, "porte", None, "couronne", solide=False)
            for q in range(14):
                a = math.tau * q / 14
                s.tube([(0.26 * math.cos(a), 2.52 + 0.42 * math.sin(a), 0.225), (0.36 * math.cos(a), 2.52 + 0.56 * math.sin(a), 0.225)], [0.012, 0.003], OR_ANCIEN, 4, OR)
            s.lampe((0, 2.75, 1.05), 7.0, 0xFFE0A8, 0.08, perso=0.3)
            s.solide((0, 1.6, 0.28), (4.4, 3.2, 0.60))
        with s.ici((15.75, 0.16, 0), -math.pi / 2):
            s.boite((0, 0.48, 0), (2.3, 0.96, 0.80), 0xEFE6D2, style=PIERRE)
            s.boite((0, 1.00, 0), (2.5, 0.09, 0.94), 0xF6F0E2, style=MARBRE)
            nappe_table(s, 0, 1.052, 0, 2.5, 0.94, 0.16, 0xF8F4EA)
            for c in (-1, 1):
                bougeoir(s, c * 0.95, 1.056, -0.10, 0.26, 0.26, force=3.0)
            s.solide((0, 0.55, 0), (2.5, 1.1, 0.94))
        # La nef : quatre bancs, et la corde.
        for x in (2.6, 3.7):
            for c in (-1, 1):
                banc_eglise(s, x, c * 1.42, 1.5, 0x7A5236)
        # Le bras de gauche : la reine et son lapin. Celui de droite : merci le lapin.
        socle(s, 8.1, -4.75, 1.1, 0.75, 1.0, 0xDDD0B6)
        reine_au_lapin(s, 8.1, -4.75, 0.0, 0.75)
        for c in (-1, 1):
            cierge(s, 8.1 + c * 1.15, -4.9, 0.0, 1.15, 7.0, perso=0.4)
        ici, ys, l = rayonnage(s, 7.55, 5.32, 2.9, True, -1, 2.0, 0.42, 3, 0x6A4630, fond=0xE9DCC2, montants=3, style_fond=UNI)
        gens = ((0.62, 0xF6F2EA, FAIENCE), (0.80, 0x6A3E26, UNI), (0.55, 0xE0B24A, OR), (0.70, 0xB8683F, POTERIE), (0.60, 0x9AC0C8, FAIENCE), (0.85, 0xD8B0B8, VELOURS), (0.50, 0xC9CDD2, METAL),
                (0.72, 0x8E5E38, BOIS), (0.58, 0xF0E0A0, UNI), (0.78, 0xA88AC0, VELOURS), (0.52, 0x4A4A56, METAL), (0.66, 0xE8E2D4, MARBRE), (0.60, 0x8AAE5A, UNI), (0.82, 0xE8A23A, VELOURS), (0.48, 0xC8303A, UNI))
        with ici():
            for q, (k, c, st) in enumerate(gens):                            # deux par case ; il reste de la place pour le vôtre
                case = [(0, 1, 2, 3, 5), (1, 2, 3, 4, 5), (0, 1, 3, 4, 5)][q // 5][q % 5]
                lapin(s, (case // 2 - 1) * 0.955 + (case % 2 * 2 - 1) * 0.225, ys[2 - q // 5], 0.03, 0.35 * math.sin(q * 2.7), k, c, st, True, q % 4 == 1, q == 1)
        with s.ici((7.55, 0, 5.58), math.pi):
            enseigne(s, "MERCI LE LAPIN", 0, 2.36, 0.02, 1.7, 26, 0x5A3826, 0xF4E4B8)
        with s.ici((9.75, 0, 5.585), math.pi):       # le terrier, et sa sortie de secours
            s.poly([(0.30 * math.cos(t), max(0.0, 0.20 + 0.30 * math.sin(t))) for t in np.linspace(-0.73, math.pi + 0.73, 15)], (0, 0, 0.006), (1, 0, 0), HAUT, 0x1E1A20, UNI, carte=False)
            for q in range(11):
                t = -0.35 + (math.pi + 0.70) * q / 10
                s.boite((0.35 * math.cos(t), max(0.05, 0.20 + 0.35 * math.sin(t)), 0.03), (0.13, 0.10, 0.10), (0xC8BCA6, 0xB8AC96)[q % 2], base=rot((0, 0, 1), t), style=PIERRE)
            lapin(s, 0.0, 0.0, 0.10, 0.25, 0.85, 0xB89A78, TISSU)
            s.boite((0, 0.80, 0.015), (0.86, 0.20, 0.02), 0x2E7A56)
            s.ecriteau("SORTIE DE SECOURS (LAPINS)", (0, 0.80, 0.03), 0.0, 12, 0xF4F0E8)
        # Le chœur des religieuses : deux rangs de stalles face à face, l'aigle au milieu, un petit orgue au fond.
        with s.ici((13.95, 0, 13.4), math.pi / 2):
            rang_de_stalles(s, 0.0, -2.55, 8.4, 1.0, 11, 0x5E3A26, (2, 7))
            rang_de_stalles(s, 0.0, 2.55, 8.4, -1.0, 11, 0x5E3A26, (4,))
        lutrin(s, 13.95, 12.0, math.pi, 0x6A4630)
        petit_orgue(s, 13.95, 21.9, math.pi, 2.6, 4.6, 0x6A4630)
        tapis(s, 13.95, 13.4, 1.7, 8.0, 0x24407E, 0xD9B878)
        with s.ici((16.98, 0, 6.9), -math.pi / 2):
            s.boite((0, 1.9, 0.03), (0.95, 0.70, 0.05), 0x5A3826, style=BOIS)
            s.boite((0, 1.9, 0.06), (0.87, 0.62, 0.012), 0xF4ECD8)
            s.ecriteau("SILENCE", (0, 2.05, 0.07), 0.0, 26, 0x7E2B33)
            s.ecriteau("(les lapins entendent tout)", (0, 1.78, 0.07), 0.0, 13, 0x291F33)
        # La lumière du soir.
        lustre_couronne(s, 8.1, 4.5, 0, 7.9, 0.70, 8, 4.0, OR_ANCIEN, OR, perso=0.6)
        for x, y, z, f in ((2.9, 3.9, 0.0, 14.0), (13.2, 4.0, 0.0, 14.0), (8.1, 3.9, -4.4, 10.0), (8.1, 3.9, 4.2, 10.0)):
            s.lampe((x, y, z), f, 0xFFC98A, 0.15, perso=0.4)
        for z in (7.0, 13.4, 19.4):
            lustre_couronne(s, 13.95, 4.1, z, 7.9, 0.62, 8, 3.6, FER, METAL, perso=0.6)
        for x, z, a, titre, texte in CARTELS_ESVIERE:
            cartel(s, x, z, a, titre, texte)


CARTELS_ESVIERE = [
    (5.35, -1.75, -math.pi / 2 + 0.35, "Chapelle de l'Esvière", "Bâtie vers 1400 par Yolande d'Aragon,\nla mère du roi René, et rebâtie\nen 1450. On l'appelle Sous-Terre."),
    (6.75, -4.3, 0.35, "La légende du lapin", "Vers 1400, un lapin chassé saute\nsur les genoux de la reine. On creuse\nlà, et on trouve une petite Vierge."),
    (12.75, -1.75, -math.pi / 2 + 0.30, "La petite Vierge d'albâtre", "Volée en 1849, elle flottait la tête\nen bas, près du Port-Ligny. Des laveuses\nl'ont repêchée. Très propre, depuis."),
    (12.75, 1.75, -math.pi / 2 + 0.35, "Mai 1944", "Les bombes ont ruiné la chapelle.\nOn l'a relevée, pareille,\nen 1947 et 1948."),
    (6.3, 3.95, -math.pi - 0.30, "Merci le lapin", "Porcelaine, bois, peluche, chocolat.\nLe chocolat fond en août.\nOn le remplace sans rien dire."),
    (12.0, 7.1, -math.pi, "Le chœur des sœurs", "Elles chantaient derrière la grille.\nOn les entendait très bien.\nC'était l'idée."),
]


def esviere(s):
    chapelle_esviere(s)
    _meubler_esviere(s)


# --- Ce que les trois églises se partagent ------------------------------------------------------------------------------------------

def coeur(s, x, y, z, k=1.0, coul=OR_ANCIEN, style=OR, epais=0.06):
    """Un cœur en relief sur un mur (il regarde vers +z) ; `k` : sa largeur, en mètres."""
    pts = [(-0.5 * k * math.sin(t) ** 3, k * (13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)) / 32) for t in np.linspace(0, math.tau, 29)[:-1]]
    s.extruder(pts, (x, y, z), (1, 0, 0), HAUT, epais, coul, style, carte=False)


def oeil_de_verre(s, x, y, r, coul, creux=0.5, pierre=0xF0E6D0):
    """Un œil rond à vitrail, dans le repère d'un mur déjà percé (voir face, cintre 3) : l'ébrasement, le verre, un quatre-feuilles."""
    c = np.array(baie_contour(x, y - r, y + r, 2 * r, 3, 8))
    for k in range(len(c)):
        a, b = c[k], c[(k + 1) % len(c)]
        s.rect((a[0], a[1], 0), (b[0] - a[0], b[1] - a[1], 0), (0, 0, -creux), pierre, UNI)
    s.poly(c, (0, 0, -creux + 0.02), (1, 0, 0), (0, 1, 0), coul, VITRAIL, carte=False, ombre=False)
    s.lots[-1]["uv"] = np.stack([c[:, 0] - x, c[:, 1] - y + 1.1], 1)
    s.lots[-1]["vitrail"] = (x, y - r, y + r, 2 * r)
    s.tube([(x + (r + 0.06) * math.cos(a), y + (r + 0.06) * math.sin(a), 0.03) for a in np.linspace(0, math.tau, 25)[:-1]], 0.075, pierre, 6, UNI, True)
    for q in range(4):
        cx, cy = x + 0.46 * r * math.cos(math.pi * q / 2), y + 0.46 * r * math.sin(math.pi * q / 2)
        s.tube([(cx + 0.44 * r * math.cos(a), cy + 0.44 * r * math.sin(a), -creux + 0.07) for a in np.linspace(0, math.tau, 15)[:-1]], 0.035, pierre, 5, UNI, True)


def baies_jumelles(s, a, b, h, pierre, centres, bas, haut, teintes, large=1.0, ecart=0.74, oeil=0.52, creux=0.5, ciel=40.0, decale=0):
    """Un mur percé, à chaque centre, de deux lancettes jumelles sous un œil rond, toutes à vitrail."""
    trous = []
    for m in centres:
        trous += [(m - ecart, bas, haut, large, 1), (m + ecart, bas, haut, large, 1), (m, haut, haut + 2 * oeil, 2 * oeil, 3)]
    face(s, a, b, 0, h, pierre, PIERRE, trous=trous)
    with repere_mur(s, a, b):
        for k, m in enumerate(centres):
            for q, c in enumerate((-1, 1)):
                vitrail(s, m + c * ecart, bas, haut, large, teintes[(2 * k + q + decale) % len(teintes)], creux, cintre=1, ciel=ciel * 0.55, meneau=False)
            oeil_de_verre(s, m, haut + oeil, oeil, teintes[(2 * k + 2 + decale) % len(teintes)], creux)


def degre(s, x0, x1, large, haut=0.16, coul=0xD9CFB8, style=DALLES):
    """L'estrade d'un chœur, de x0 à x1, avec sa marche devant."""
    s.boite(((x0 + x1) / 2, haut / 2, 0), (x1 - x0, haut, large), coul, style=style, biseau=0.02, solide=True)
    s.boite((x0 - 0.17, haut / 4, 0), (0.36, haut / 2, large), fonce(coul, 0.06), style=style, biseau=0.01)


def etoiles_de_voute(s, f, nb, graine=0, k=1.0):
    """Des étoiles d'or semées sur une voûte : `f(a, b)` donne la place, a et b de 0 à 1."""
    for q in range(nb):
        p = np.asarray(f(alea(q * 3 + graine), alea(q * 7 + 2 + graine)), float)
        t = (0.045 if q % 3 else 0.07) * k
        s.boule(p, (t, t * 0.5, t), 0xFFE27A, 6, 4, UNI)


# --- L'église de la Madeleine -------------------------------------------------------------------------------------------------------

def eglise_madeleine(s):
    """D'après le relevé de l'IGN (63 m sur 28 ; murs de 15,6 m, faîte à 24 m, clocher-porche de 54 m) : on entre sous le clocher ;
    une nef unique de quatre travées de 5,5 m, un transept de deux travées, le chœur, et une chapelle d'axe à pans. Néogothique,
    1873-1878. Le dedans est supposé, sauf ceci, qui est publié : le transept et le chœur imitent l'abbatiale Saint-Serge. D'où
    les deux colonnes très fines du transept, à la mode angevine."""
    oz = 13.2
    dp, pp, xp, x0 = 2.7, 1.75, 5.0, 5.7                            # le porche, son arc, l'épaisseur du mur du clocher
    d, T, xa, U, xb, bras, V, xc = 5.7, 5.5, 27.7, 5.9, 39.5, 11.8, 5.75, 51.0
    ch, xd, rd, pd = 2.0, 51.6, 2.6, 3.0                            # l'arc de la chapelle d'axe, son début, sa largeur, ses pans
    H, y0, fl = 14.2, 9.8, 4.2
    fond = pans(xd + 3.6, -rd, rd, pd, 5)
    cote = [(0, -dp), (xp, -dp), (xp, -pp), (x0, -pp), (x0, -d), (xa, -d), (xa, -bras), (xb, -bras), (xb, -d), (xc, -d), (xc, -ch), (xd, -ch), (xd, -rd)]
    contour = cote + fond + [(x, -z) for x, z in cote[::-1]]
    pierre, enduit, nervure, azur = 0xEDE4D0, 0xF6F0E2, 0xD8B98A, 0x86A6D2
    teintes = (0xC8385A, 0xE09A2A, 0x7A3A8E, 0xD8607A, 0xE8B64A)
    with s.ici((0, 0, oz)):
        sol_et_tour(s, contour, 15.4, 0xD6CAB2, DALLES, (0.0, oz))
        s.fiche.update(milieu=oz, soleil=[-0.25, -0.72, 0.64])
        s.soleil((-0.25, -0.72, 0.64), 6.5, 0xFFF0D4, angle=0.010)
        sol_plat(s, [(x0 + 0.1, -1.15), (xb, -1.15), (xb, 1.15), (x0 + 0.1, 1.15)], 0.012, 0xC9A890, CIMENT)      # l'allée de carreaux
        s.lots[-1]["est_sol"] = False
        # Le porche sous le clocher, et l'arc qui ouvre sur la nef.
        face(s, (0, dp), (0, -dp), 0, 7.2, pierre)
        face(s, (0, -dp), (xp, -dp), 0, 7.2, pierre)
        face(s, (xp, dp), (0, dp), 0, 7.2, pierre)
        face(s, (xp, -dp), (xp, dp), 0, 7.2, pierre, arcs=[(dp, 2 * pp, 5.4, 1)])
        passage(s, (xp, -dp), (xp, dp), dp, 2 * pp, 5.4, 1, x0 - xp, fonce(pierre, 0.05))
        voute(s, 0, xp, -dp, dp, 4.6, 2.3, 0.4, enduit, nervure, 0.10)
        # La nef : quatre travées, deux lancettes jumelles et un œil rond de chaque côté.
        face(s, (x0, d), (x0, -d), 0, H, pierre, arcs=[(d, 2 * pp, 5.4, 1)])
        centres = [T * (k + 0.5) for k in range(4)]
        baies_jumelles(s, (x0, -d), (xa, -d), H, pierre, centres, 4.2, 10.6, teintes, 1.05, 0.80, 0.62, 0.5, 60.0)
        baies_jumelles(s, (xa, d), (x0, d), H, pierre, centres, 4.2, 10.6, teintes, 1.05, 0.80, 0.62, 0.5, 40.0, decale=2)
        # Le transept : deux travées ; au bout de chaque bras, deux roses sur leurs lancettes.
        for c in (-1, 1):
            if c < 0:
                entree, bout, retour = ((xa, -d), (xa, -bras)), ((xa, -bras), (xb, -bras)), ((xb, -bras), (xb, -d))
            else:
                entree, bout, retour = ((xa, bras), (xa, d)), ((xb, bras), (xa, bras)), ((xb, d), (xb, bras))
            lampe = 60.0 if c < 0 else 40.0
            mur_a_baies(s, *entree, H, pierre, [(bras - d) / 2], (4.2, 10.4, 1.25, 1), teintes, 0.5, lampe * 0.6, decale=1 + c)
            mur_a_baies(s, *retour, H, pierre, [(bras - d) / 2], (4.2, 10.4, 1.25, 1), teintes, 0.5, lampe * 0.6, decale=2 + c)
            baies = [(m + e, 3.9, 8.0, 1.0, 1) for m in (U / 2, 3 * U / 2) for e in (-0.72, 0.72)]
            face(s, *bout, 0, H, pierre, trous=baies)
            with repere_mur(s, *bout):
                for k, (m, bas, haut, l, _) in enumerate(baies):
                    vitrail(s, m, bas, haut, l, teintes[(k + c + 1) % 5], 0.5, cintre=1, ciel=lampe * 0.5, meneau=False)
                for m, t in ((U / 2, 0xC8385A), (3 * U / 2, 0x7A3A8E)):
                    rosace(s, m, 10.55, 1.35, t)
        # Le chœur, puis l'arc de la chapelle d'axe.
        mur_a_baies(s, (xb, -d), (xc, -d), H, pierre, [V / 2, 3 * V / 2], (6.4, 11.8, 1.45, 1), teintes, 0.5, 60.0, decale=1)
        mur_a_baies(s, (xc, d), (xb, d), H, pierre, [V / 2, 3 * V / 2], (6.4, 11.8, 1.45, 1), teintes, 0.5, 40.0, decale=3)
        face(s, (xc, -d), (xc, d), 0, H, pierre, arcs=[(d, 2 * ch, 8.4, 1)])
        passage(s, (xc, -d), (xc, d), d, 2 * ch, 8.4, 1, xd - xc, nervure)
        # La chapelle d'axe : une travée droite, cinq pans dont celui du milieu reste plein.
        face(s, (xd, rd), (xd, -rd), 0, 9.4, pierre, arcs=[(rd, 2 * ch, 8.4, 1)])
        mur_a_baies(s, (xd, -rd), fond[0], 9.4, pierre, [1.8], (2.8, 6.6, 1.0, 1), teintes, 0.45, 40.0, decale=4)
        mur_a_baies(s, fond[-1], (xd, rd), 9.4, pierre, [1.8], (2.8, 6.6, 1.0, 1), teintes, 0.45, 30.0, decale=1)
        for i, (a, b) in enumerate(zip(fond[:-1], fond[1:])):
            if i == 2:
                face(s, a, b, 0, 9.4, pierre)
            else:
                mur_a_baies(s, a, b, 9.4, pierre, [_long(a, b)[2] / 2], (2.8, 6.6, 0.72, 1), teintes, 0.45, 26.0, decale=i)
        # Les voûtes : blanches sur la nef, bleu d'azur et semées d'or sur le chœur et la chapelle.
        for k in range(4):
            voute(s, x0 + T * k, x0 + T * (k + 1), -d, d, y0, fl, 0.9, enduit, nervure, 0.14)
        for k in range(2):
            x = xa + U * k
            voute(s, x, x + U, -d, d, y0, fl, 0.9, enduit, nervure, 0.15)
            voute(s, x, x + U, -bras, -d, y0, fl, 0.6, enduit, nervure, 0.12)
            voute(s, x, x + U, d, bras, y0, fl, 0.6, enduit, nervure, 0.12)
            voute(s, xb + V * k, xb + V * (k + 1), -d, d, y0, fl, 0.9, azur, OR_ANCIEN, 0.14)
        voute(s, xd, xd + 3.6, -rd, rd, 5.8, 3.4, 0.2, azur, OR_ANCIEN, 0.09)
        demi_voute(s, xd + 3.6, 0, pd, rd, 5.8, 3.4, azur, OR_ANCIEN, 5)
        arc = lambda u: math.sqrt(max(0.0, 1.0 - min(1.0, abs(u)) ** 2.15))
        for k in range(2):
            def ciel_du_choeur(a, b, k=k):
                u, v = 1.84 * a - 0.92, 1.84 * b - 0.92
                return (xb + V * (k + (1 + u) / 2), y0 + fl * max(arc(u), arc(v)) + 0.9 * (1 - u * u) * (1 - v * v) - 0.16, d * v)
            etoiles_de_voute(s, ciel_du_choeur, 46, 100 * k, 1.7)
        etoiles_de_voute(s, lambda a, b: (xd + 0.2 + 3.2 * a, 5.8 + 3.4 * max(arc(1.8 * a - 0.9), arc(1.7 * b - 0.85)) + 0.2 * (1 - (1.8 * a - 0.9) ** 2) * (1 - (1.7 * b - 0.85) ** 2) - 0.11, rd * (1.7 * b - 0.85)), 18, 300, 0.8)
        # Les colonnes : engagées dans les murs, et deux toutes seules, très fines, au milieu du transept.
        for x in [x0 + T * k for k in (1, 2, 3)] + [xb + V]:
            for c in (-1, 1):
                colonne(s, x, c * (d - 0.22), y0 + 0.05, 0.18, nervure, 0.6, 0.7, 12, solide=False)
        for x in (xa, xb, xc):
            for c in (-1, 1):
                colonne(s, x if x != xc else xc - 0.2, c * (d if x != xc else d - 0.2), y0 + 0.05, 0.26, nervure, 0.7, 0.75, 13, solide=x != xc)
        for c in (-1, 1):
            colonne(s, xa + U, c * d, y0 + 0.05, 0.21, clair(nervure, 0.12), 0.9, 0.8, 14)
            colonne(s, xa + U, c * (bras - 0.22), y0 + 0.05, 0.18, nervure, 0.6, 0.7, 12, solide=False)
    return contour


def confessionnal(s, x, z, angle, bois=0x5E3A26, tissu=0x7E2B33, texte="CAISSE RAPIDE : 3 PÉCHÉS MAXIMUM"):
    """Un confessionnal de chêne contre un mur (il regarde vers +z) : trois loges, deux rideaux, une porte à claire-voie."""
    with s.ici((x, 0, z), angle):
        s.boite((0, 0.09, 0.62), (3.0, 0.18, 1.24), fonce(bois, 0.15), style=BOIS, solide=False)
        s.boite((0, 1.40, 0.08), (3.0, 2.44, 0.16), fonce(bois, 0.25), style=BOIS)
        for k in range(4):
            s.boite((-1.46 + 2.92 * k / 3, 1.40, 0.62), (0.10, 2.44, 1.16), bois, style=BOIS)
        s.boite((0, 2.72, 0.64), (3.16, 0.24, 1.34), bois, style=BOIS)
        s.extruder([(-1.5, 0.0), (1.5, 0.0), (0.0, 0.62)], (0, 2.84, 0.1), (1, 0, 0), HAUT, 1.0, bois, BOIS, dos=True, carte=False)
        coeur(s, 0, 3.02, 1.11, 0.30)
        for c in (-1, 1):
            rideau(s, (c * 0.973 - 0.42, 1.10), (c * 0.973 + 0.42, 1.10), 0.30, 2.58, tissu, 6, 0.045)
        s.boite((0, 0.72, 1.14), (0.84, 1.08, 0.06), clair(bois, 0.08), style=BOIS)
        for k in range(7):
            s.boite((-0.36 + 0.12 * k, 1.62, 1.14), (0.045, 0.72, 0.03), clair(bois, 0.08), style=BOIS)
        s.boite((0, 2.02, 1.14), (0.84, 0.08, 0.05), clair(bois, 0.08), style=BOIS)
        s.boite((0, 2.31, 1.18), (0.84, 0.34, 0.03), 0x2E7A56)
        s.ecriteau(texte.replace(" : ", "\n"), (0, 2.31, 1.20), 0.0, 22, 0xF6F2E6)
        s.solide((0, 1.4, 0.62), (3.1, 2.8, 1.26))


MERCIS = ["LE BUS EST VENU.\nMERCI.", "MERCI\nPOUR LE PERMIS\n(7e ESSAI)", "MERCI,\nIL A PLU.", "MERCI,\nIL NE PLEUT PLUS.", "J'AI RETROUVÉ\nMES CLÉS.", "MERCI POUR LA\nPLACE DE PARKING",
          "RECONNAISSANCE\nÉTERNELLE\n(JUSQU'À MARDI)", "LE VOISIN\nA VENDU SA TROMPETTE.\nMERCI.", "MERCI\nPOUR LE CHAT", "PLAQUE OFFERTE\nAU MAUVAIS SAINT.\nPARDON.", "MERCI\nQUAND MÊME", "IL FAIT BEAU\nLE LUNDI.\nPRESQUE MERCI."]


def mur_des_mercis(s, a, b, u0, u1, y0=0.95, rangs=3, par_rang=8):
    """Des plaques de marbre offertes en remerciement, sur le pan a → b, de u0 à u1 : une sur deux dit pourquoi."""
    with repere_mur(s, a, b):
        pas, n = (u1 - u0) / par_rang, 0
        for r in range(rangs):
            for k in range(par_rang):
                x, y = u0 + pas * (k + 0.5), y0 + 0.66 * r
                s.boite((x, y, 0.025), (pas * 0.88, 0.54, 0.05), (0xF4EEE2, 0xEAE0D4, 0xE8D6D0)[(k + 2 * r) % 3], style=MARBRE, biseau=0.008)
                if (k + r) % 2 == 0:
                    mots = MERCIS[n % len(MERCIS)]
                    s.ecriteau(mots, (x, y, 0.056), 0.0, min(21, int(0.95 / (0.0019 * max(len(l) for l in mots.split("\n"))))), 0x7E2B33)
                    n += 1
                else:
                    coeur(s, x, y - 0.02, 0.05, 0.26 if (k * r) % 3 else 0.34, OR_ANCIEN if (k + r) % 3 else 0xB8283A, OR if (k + r) % 3 else METAL, 0.03)


def des_madeleines(s, x, z, angle=0.0):
    """Une table, une nappe, une assiette de madeleines : le malentendu de la sacristie."""
    with s.ici((x, 0, z), angle):
        table_bois(s, (0, 0, 0), (1.5, 0.76, 0.75), 0x7A5236, pieds="tournes")
        nappe_table(s, 0, 0.765, 0, 1.6, 0.85, 0.26, 0xF8F4EA)
        for c, nb in ((-0.36, 9), (0.32, 7)):
            assiette(s, c, 0.772, 0.0, 0.24, 0xF4F0E6, FAIENCE)
            for q in range(nb):
                a, r = 2.4 * q, 0.045 + 0.018 * q
                with s.ici((c + r * math.cos(a), 0.80 + (0.030 if q < 3 else 0.0), r * math.sin(a)), a):
                    s.boule((0, 0, 0), (0.030, 0.017, 0.045), 0xE6B25A, 8, 5, PAIN)
                    s.boule((0, 0.010, -0.004), (0.014, 0.012, 0.020), 0xD89A40, 6, 4, PAIN)
        with s.ici((0, 0.78, -0.27), 0.0):
            s.boite((0, 0.20, 0), (0.86, 0.34, 0.03), 0x5A3826, style=BOIS)
            s.boite((0, 0.20, 0.018), (0.80, 0.28, 0.01), 0xF4ECD8)
            s.ecriteau("SERVEZ-VOUS.\nUNE SEULE, ON COMPTE.", (0, 0.20, 0.03), 0.0, 15, 0x7E2B33)
        s.solide((0, 0.45, 0), (1.6, 0.9, 0.85))


def madeleine(s):
    eglise_madeleine(s)
    d, T, x0, xa, U, xb, bras, V, xc, xd, rd, pd = 5.7, 5.5, 5.7, 27.7, 5.9, 39.5, 11.8, 5.75, 51.0, 51.6, 2.6, 3.0
    with s.ici((0, 0, 13.2)):
        porte_chateau(s, 0.0, 3.4, 2.2)
        # Le porche : sa couronne de lumière, et le panneau d'affichage.
        lustre_couronne(s, 2.5, 3.5, 0, 6.6, 0.48, 8, 5.0, FER, METAL, perso=0.6)
        with s.ici((2.6, 0, -2.69), 0.0):
            s.boite((0, 1.75, 0.03), (1.9, 1.2, 0.06), 0x5A3826, style=BOIS)
            s.boite((0, 1.75, 0.062), (1.78, 1.08, 0.01), 0x2E7A56)
            for q, (px, py, l, h, c, t, k) in enumerate(((-0.45, 1.88, 0.74, 0.62, 0xF6F2E6, "MESSE : 10 H 30\nGOÛTER : 16 H\nNE PAS CONFONDRE", 20), (0.42, 1.98, 0.78, 0.44, 0xF6E9A0, "PERDU PARAPLUIE.\nIL FAIT BEAU, GARDEZ-LE.", 15),
                                                         (0.42, 1.48, 0.78, 0.40, 0xF2C8C8, "CHORALE : ON CHERCHE\nQUELQU'UN QUI CHANTE.", 17), (-0.45, 1.40, 0.62, 0.26, 0xCFE2F0, "CECI EST UNE PUNAISE.", 13))):
                s.boite((px, py, 0.072), (l, h, 0.008), c)
                s.ecriteau(t, (px, py - 0.02, 0.080), 0.0, k, 0x291F33)
                s.boule((px, py + h / 2 - 0.035, 0.085), 0.018, (0xB8283A, 0x24407E, 0xE09A2A)[q % 3], 7, 5)
        # La tribune de bois et son orgue, au-dessus de la porte.
        bois = 0x6A4630
        s.boite((x0 + 1.7, 6.35, 0), (3.4, 0.45, 2 * d), bois, style=BOIS, sans="xzZ", solide=True)
        for c in (-1, 1):
            colonne(s, x0 + 3.1, c * 2.75, 6.14, 0.17, 0xD8B98A, 0.6, 0.6, 12)
            s.tube([(x0 + 3.2, 5.0 + 1.12 * math.sin(a), c * 4.22 + 1.36 * math.cos(a)) for a in np.linspace(0, math.pi, 13)], 0.09, bois, 6, BOIS)
        s.tube([(x0 + 3.2, 4.4 + 1.72 * math.sin(a), 2.62 * math.cos(a)) for a in np.linspace(0, math.pi, 17)], 0.09, bois, 6, BOIS)
        garde_corps(s, [(x0 + 3.28, -d), (x0 + 3.28, d)], 6.57, bois, 1.0, True)
        with s.ici((0, 6.57, 0)):
            petit_orgue(s, x0 + 0.75, 0, math.pi / 2, 5.4, 6.2, bois)
        # La nef : les bancs, la chaire, la table du malentendu.
        for c in (-1, 1):
            for k in range(9):
                if not (c < 0 and k in (6, 7)):
                    banc_eglise(s, 12.6 + 1.6 * k, c * 2.85, 3.1, 0x7A4E30)
        chaire_a_precher(s, 22.4, -d + 0.02, 1.0)
        des_madeleines(s, 10.4, 4.6, math.pi)
        for x in (x0 + 1.5 * T, x0 + 3.5 * T - 1.0):
            lustre_couronne(s, x, 8.2, 0, 14.6, 1.2, 12, 7.0, OR_ANCIEN, OR, perso=0.6)
        lustre_couronne(s, xa + U, 8.6, 0, 13.9, 1.5, 16, 7.0, OR_ANCIEN, OR, perso=0.6)
        for k in range(4):
            for c in (-1, 1):
                s.lampe((x0 + T * (k + 0.5), 4.6, c * (d - 1.0)), 13.0, 0xFFC98A, 0.15, perso=0.3 if k % 2 else 0.0)
        # Le bras de gauche : le mur des mercis. Celui de droite : l'autel de Marie Madeleine et son pot de parfum, un confessionnal.
        mur_des_mercis(s, (xa, -bras), (xb, -bras), 0.7, 11.1)
        for k in range(2):
            banc_musee(s, xa + 2.9 + 6.0 * k, -8.6, True)
        retable(s, xa + 0.02, 8.75, 3.0, 4.35, angle=math.pi / 2, saint=("porte", None, "voile"))
        with s.ici((xa + 0.44, 1.5, 8.75), math.pi / 2):
            s.tour((0, 0.93, 0.36), [(0.0, 0.0), (0.045, 0.0), (0.075, 0.06), (0.070, 0.14), (0.035, 0.18), (0.045, 0.21), (0.0, 0.25)], OR_ANCIEN, 10, OR)
        with s.ici((xa + 1.65, 0, 8.75), math.pi):
            autel(s, 0, 0, 2.4, 1.05, 0.9, 0.0, 0x7E2B33)
        confessionnal(s, xa + U, bras - 0.02, math.pi)
        for c in (-1, 1):
            s.lampe((xa + U, 5.2, c * 9.2), 26.0, 0xFFC98A, 0.2, perso=0.5)
        # Le chœur : la table de communion, les stalles, le grand autel blanc à trois pignons.
        for c in (-1, 1):
            garde_corps(s, [(xb + 0.35, c * 1.3), (xb + 0.35, c * (d - 0.45))], 0.0, 0xF2ECE0, 0.85)
        degre(s, xb + 1.5, xc + 0.02, 2 * d - 0.3)
        with s.ici((0, 0.16, 0)):
            for c in (-1, 1):
                rang_de_stalles(s, 43.6, c * 4.75, 4.4, -c, 5, 0x5E3A26, (1,) if c < 0 else (3,))
        autel(s, 46.9, 0, 3.0, 1.05, 1.0, 0.16, 0xC8385A)
        blanc = 0xF6F0E4
        with s.ici((47.75, 0.16, 0), -math.pi / 2):
            yr = 1.42
            s.boite((0, yr / 2, 0), (3.3, yr, 0.42), blanc, style=PIERRE, solide=True)
            for k, (px, h, l) in enumerate(((-1.12, 0.78, 0.84), (0.0, 1.02, 0.96), (1.12, 0.78, 0.84))):
                s.boite((px, yr + h / 2, 0), (l, h, 0.36), blanc)
                s.extruder([(-l / 2 - 0.05, 0.0), (l / 2 + 0.05, 0.0), (0.0, l * 0.72)], (px, yr + h, -0.18), (1, 0, 0), HAUT, 0.36, blanc, UNI, dos=True, carte=False)
                arcature = baie_contour(px, yr + 0.08, yr + h + 0.10, l * 0.70, 1, 6)
                s.poly(arcature, (0, 0, 0.186), (1, 0, 0), HAUT, (0x24407E, 0xC8385A, 0x24407E)[k], VELOURS, carte=True)
                s.tube([(p, q, 0.20) for p, q in arcature[1:] + arcature[:1]], 0.030, OR_ANCIEN, 6, OR)
                coeur(s, px, yr + 0.10 + h * 0.42, 0.19, 0.30 if k == 1 else 0.22)
                s.tour((px, yr + h + l * 0.70, 0), [(0.0, 0.0), (0.05, 0.0), (0.09, 0.08), (0.03, 0.16), (0.0, 0.22)], OR_ANCIEN, 8, OR)
            for px in (-1.62, -0.59, 0.59, 1.62):
                s.tour((px, yr, 0.10), [(0.0, 0.0), (0.075, 0.0), (0.075, 0.86), (0.10, 0.91), (0.09, 0.97), (0.0, 1.42)], blanc, 6, UNI, angle_vif=0.8)
        for c in (-1, 1):
            cierge(s, 46.6, c * 2.15, 0.16, 1.4, 9.0, perso=0.5)
        lustre_couronne(s, 45.2, 7.8, 0, 14.4, 1.0, 10, 6.0, OR_ANCIEN, OR, perso=0.6)
        # La chapelle d'axe : le grand cœur d'or et sa gloire, les veilleuses.
        fond = pans(xd + 3.6, -rd, rd, pd, 5)
        with repere_mur(s, fond[2], fond[3]):
            m = _long(fond[2], fond[3])[2] / 2
            coeur(s, m, 5.35, 0.03, 1.05, 0xE8B23A, OR, 0.16)
            for q in range(20):
                a = math.tau * (q + 0.5) / 20
                r1 = 0.98 if q % 2 else 0.80
                s.tube([(m + 0.60 * math.cos(a), 5.38 + 0.60 * math.sin(a), 0.05), (m + min(r1, 0.80 / max(1e-3, abs(math.cos(a)))) * math.cos(a), 5.38 + r1 * math.sin(a), 0.05)], [0.030, 0.006], OR_ANCIEN, 5, OR)
            s.lampe((m, 5.2, 1.1), 9.0, 0xFFD890, 0.1, perso=0.4)
        s.boite((56.9, 0.5, 0), (0.7, 1.0, 1.9), 0xEFE6D2, style=PIERRE, solide=True)
        s.boite((56.9, 1.04, 0), (0.86, 0.09, 2.1), 0xF6F0E2, style=MARBRE)
        for q in range(9):
            s.tour((56.75 + 0.12 * (q % 2), 1.085, -0.8 + 0.2 * q), [(0.0, 0.0), (0.045, 0.0), (0.05, 0.10), (0.0, 0.10)], (0xB8283A, 0xE09A2A, 0xC8385A)[q % 3], 9, UNI)
            s.flamme((56.75 + 0.12 * (q % 2), 1.20, -0.8 + 0.2 * q), 0.05)
        s.lampe((56.3, 1.7, 0), 7.0, 0xFFB870, 0.15, perso=0.4)
        for x, z, a, titre, texte in CARTELS_MADELEINE:
            cartel(s, x, z, a, titre, texte)


CARTELS_MADELEINE = [
    (4.25, 2.15, -math.pi / 2 - 0.35, "Église de la Madeleine", "Bâtie de 1873 à 1878\npar Charles Roques, pour\nun quartier qui venait de naître."),
    (8.7, -4.5, -math.pi / 2 + 0.25, "Le clocher", "54 mètres, mesurés au laser\ndepuis un avion. Il n'a pas bougé.\nOn l'en félicite."),
    (11.60, 4.42, -math.pi + 0.25, "Le malentendu", "On demande sans cesse des gâteaux\nà la sacristie. Elle a fini\npar en faire."),
    (29.2, -9.4, -math.pi + 0.35, "Les mercis", "Vœu exaucé, plaque posée.\nLe bus de 8 h 12\nen est à sa troisième."),
    (30.4, 6.55, math.pi / 2 + 0.25, "Marie Madeleine", "Reconnaissable à son pot de parfum.\nElle ne dit pas la marque."),
    (34.35, -5.3, 0.0, "Les colonnes fines", "Le transept et le chœur imitent\nSaint-Serge, chef-d'œuvre du XIIIe.\nNe pas s'appuyer sur les colonnes."),
    (39.0, 4.6, -math.pi / 2, "Le Sacré-Cœur", "C'est l'autre nom de l'église.\nTrop long : tout le monde\ns'arrête à la Madeleine."),
    (53.4, -1.85, -0.35, "Le grand cœur", "Un mètre de large, plaqué or.\nIl bat pour tout le quartier,\nsauf le dimanche matin : il dort."),
]


# --- L'église Saint-Léonard -----------------------------------------------------------------------------------------------------------

BRIQUE_LEO, CREME_LEO = 0xB2583C, 0xF2E6CC


def arc_raye(s, centre, u, ru, rv, epais, prof, nb, c1=BRIQUE_LEO, c2=CREME_LEO):
    """Un arc de claveaux de deux couleurs, en relief sous une voûte. Il est tracé dans le plan (u, haut) : rayons `ru` et `rv` au dehors,
    `epais` d'épaisseur ; il s'épaissit de `prof` de part et d'autre du plan, et part de `centre`, au niveau de sa naissance."""
    o, u = np.asarray(centre, float), _unit(np.asarray(u, float))
    n = np.cross(u, HAUT)

    def p(t, r, w):
        return o + u * (ru - r) * math.cos(t) + HAUT * (rv - r) * math.sin(t) + n * w
    for k in range(nb):
        a0, a1, c = math.pi * k / nb, math.pi * (k + 1) / nb, c1 if k % 2 == 0 else c2
        s.nappe(lambda i, j: p(a0 + (a1 - a0) * i, epais, prof * (1 - 2 * j)), 1, 1, c, UNI, carte=False)
        for w in (-1, 1):
            s.nappe(lambda i, j, w=w: p(a0 + (a1 - a0) * i, epais * j, w * prof), 1, 1, c, UNI, carte=False, envers=w > 0)


def baies_romanes(s, a, b, h, pierre, centres, bas, haut, large, ecarts, teintes, ciel=30.0, decale=0, y0=0.0, arcs=(), style=PIERRE, creux=0.5, rayures=True):
    """Un mur percé de fenêtres en plein cintre, groupées autour de chaque centre (`ecarts`), sous leurs claveaux de brique et de pierre."""
    ms = [m + e for m in centres for e in ecarts]
    face(s, a, b, y0, h, pierre, style, trous=[(m, bas, haut, large, 2) for m in ms], arcs=arcs)
    if rayures:
        for m in ms:
            claveaux(s, a, b, m, large, haut, BRIQUE_LEO, CREME_LEO, 0.30, 9)
    with repere_mur(s, a, b):
        for k, m in enumerate(ms):
            vitrail(s, m, bas, haut, large, teintes[(k + decale) % len(teintes)], creux, cintre=2, ciel=ciel, meneau=False)


def chaine(s, x, y, z, nb, k=1.0, coul=0x5A5C66, bout=True):
    """Une chaîne pendue à un clou : `nb` maillons, et au bout une menotte ouverte. `k` = 1 : des maillons de dix centimètres."""
    s.boule((x, y + 0.02, z), 0.022, 0x3A3A44, 7, 5, METAL)
    pas = 0.072 * k
    for q in range(nb):
        yc = y - pas * (q + 0.5)
        travers = (1, 0, 0) if q % 2 else (0, 0, 1)
        t = np.asarray(travers, float)
        s.tube([np.array([x, yc, z]) + t * 0.028 * k * math.cos(a) + HAUT * 0.050 * k * math.sin(a) for a in np.linspace(0, math.tau, 9)[:-1]], 0.010 * k, coul, 4, METAL, True)
    if bout:
        yb = y - pas * nb - 0.085 * k
        s.tube([(x + 0.085 * k * math.cos(a), yb + 0.085 * k * math.sin(a), z) for a in np.linspace(-1.1, math.pi + 0.75, 13)], 0.020 * k, fonce(coul, 0.15), 6, METAL)


def rond_point(cx, r, a):
    """Les huit coins du carré du dôme : quatre grands côtés longs de 2 a, à `r` du centre, et quatre pans coupés."""
    return [(cx + r, -a), (cx + r, a), (cx + a, r), (cx - a, r), (cx - r, a), (cx - r, -a), (cx - a, -r), (cx + a, -r)]


def eglise_leonard(s):
    """D'après le relevé de l'IGN (59 m sur 26 ; nef haute de 15,7 m au faîte, dôme à huit pans de 32 m, lanterne à 36,7 m) et
    l'Inventaire (« une coupole formée d'une voûte d'ogives sur plan octogonal ») : une nef de quatre travées en berceau, le
    rond-point du dôme et ses huit arcs, deux bras, le chœur et son abside ronde. Bâtie à partir de 1895. Le reste est supposé."""
    oz = 13.0
    d, T, x1, x2 = 7.0, 7.0, 28.0, 28.7                                       # la nef ; le mur qui la sépare du dôme
    cx, R, A, e = 36.0, 7.3, 3.7, 0.7
    b0, bz = 4.5, 11.6                                                        # les bras
    dc, xc, xr = 4.2, 44.0, 50.5                                              # le chœur, son abside
    ouv, fait = 3.2, 9.6                                                      # les quatre grands arcs
    pierre, enduit, brique = 0xE6DCC6, 0xF1E8D4, BRIQUE_LEO
    teintes = (0xE09A2A, 0x2E6AA8, 0xD9B84A, 0x2E7A76)
    coins = rond_point(cx, R, A)
    rond = [(xr + dc * math.sin(t), -dc * math.cos(t)) for t in np.linspace(0, math.pi, 11)]
    cote = [(0, -d), (x1, -d), (x1, -ouv), (x2, -ouv), coins[5], coins[6], (cx - ouv, -R), (cx - ouv, -R - e), (cx - b0, -R - e), (cx - b0, -bz), (cx + b0, -bz), (cx + b0, -R - e),
            (cx + ouv, -R - e), (cx + ouv, -R), coins[7], coins[0], (cx + R, -ouv), (xc, -ouv), (xc, -dc)]
    contour = cote + rond + [(x, -z) for x, z in cote[::-1]]
    with s.ici((0, 0, oz)):
        sol_et_tour(s, contour, 25.6, 0xD2C6AE, DALLES, (0.0, oz))
        s.fiche.update(milieu=oz, soleil=[0.38, -0.70, -0.60])
        s.soleil((0.38, -0.70, -0.60), 6.5, 0xFFF0D4, angle=0.010)
        # La nef : quatre travées de deux fenêtres, un berceau, des arcs rayés de brique et de pierre.
        centres = [T * (k + 0.5) for k in range(4)]
        baies_romanes(s, (0, -d), (x1, -d), 7.4, pierre, centres, 2.9, 6.3, 1.15, (-1.25, 1.25), teintes, 34.0)
        baies_romanes(s, (x1, d), (0, d), 7.4, pierre, centres, 2.9, 6.3, 1.15, (-1.25, 1.25), teintes, 48.0, 1)
        face(s, (0, d), (0, -d), 0, 14.0, pierre)
        with repere_mur(s, (0, d), (0, -d)):
            rosace(s, d, 9.4, 1.9, 0x2E6AA8)
        face(s, (x1, -d), (x1, d), 0, 14.0, pierre, arcs=[(d, 2 * ouv, fait, 2)])
        claveaux(s, (x1, -d), (x1, d), d, 2 * ouv, fait, brique, CREME_LEO, 0.62, 19)
        passage(s, (x1, -d), (x1, d), d, 2 * ouv, fait, 2, x2 - x1, clair(pierre, 0.05))
        berceau(s, 0, x1, -d, d, 7.2, 6.5, enduit, UNI, "x", nu=16, nv=20)
        for k in range(5):
            x = min(max(T * k, 0.34), x1 - 0.34)
            arc_raye(s, (x, 7.2, 0), (0, 0, 1), d, 6.5, 0.36, 0.33, 23)
            for c in (-1, 1):
                colonne(s, x, c * (d - 0.30), 7.22, 0.27, clair(pierre, 0.06), 0.6, 0.7, 12, solide=False)
        for (xa, za), (xb, zb) in (((0, -d), (x1, -d)), ((x1, d), (0, d))):
            with repere_mur(s, (xa, za), (xb, zb)):
                s.boite((x1 / 2, 7.22, 0.10), (x1, 0.26, 0.20), clair(pierre, 0.10), sans="xXz")
        # Le rond-point : huit pans ; quatre grands arcs vers la nef, les bras et le chœur, quatre niches dans les pans coupés.
        for k in range(8):
            a, b = coins[k], coins[(k + 1) % 8]
            long = _long(a, b)[2]
            if k % 2 == 0:
                face(s, a, b, 0, 11.6, pierre, arcs=[(long / 2, 2 * ouv, fait, 2)])
                claveaux(s, a, b, long / 2, 2 * ouv, fait, brique, CREME_LEO, 0.62, 19)
                if k != 4:
                    passage(s, a, b, long / 2, 2 * ouv, fait, 2, e, clair(pierre, 0.05))
            else:
                face(s, a, b, 0, 11.6, pierre, arcs=[(long / 2, 2.7, 6.2, 2)], trous=[(long / 2, 8.0, 9.8, 1.8, 3)])
                claveaux(s, a, b, long / 2, 2.7, 6.2, brique, CREME_LEO, 0.45, 13)
                niche_profonde(s, a, b, long / 2, 2.7, 6.2, 1.5, clair(pierre, 0.03))
                with repere_mur(s, a, b):
                    s.rect((long / 2 - 1.35, 0.0, -1.5), (0, 0, 1.5), (2.7, 0, 0), 0xD2C6AE, DALLES)
                    oeil_de_verre(s, long / 2, 8.9, 0.9, teintes[k // 2], 0.5)
            # Le tambour : trois fenêtres sur les grands côtés, deux sur les pans coupés.
            ecarts = (-2.05, 0.0, 2.05) if k % 2 == 0 else (-1.0, 1.0)
            baies_romanes(s, a, b, 17.4, enduit, [long / 2], 12.9, 15.9, 1.05, ecarts, teintes, 60.0 if k in (2, 3, 4) else 34.0, k, 11.4, (), UNI, 0.55)
        corniche(s, coins, 12.1, 0.62, clair(pierre, 0.12), UNI, 0.50)
        corniche(s, coins, 17.35, 0.40, clair(pierre, 0.12), UNI, 0.34)
        y0, haut = 17.2, 7.9
        for k in range(8):
            (ax, az), (bx, bz_) = coins[k], coins[(k + 1) % 8]

            def voutain(u, v, ax=ax, az=az, bx=bx, bz_=bz_):
                t = v * math.pi / 2
                r, x, z = math.cos(t), ax + (bx - ax) * u, az + (bz_ - az) * u
                creux = 0.35 * math.sin(math.pi * u) * math.sin(2 * t)                      # chaque voûtain se bombe un peu
                return (cx + (x - cx) * (r + 0.05 * creux), y0 + haut * math.sin(t) + creux, z * (r + 0.05 * creux))
            s.nappe(voutain, 6, 12, 0xE9D9B0, UNI, carte=True)
            if k < 4:                                                                      # les ogives : quatre arcs rayés d'un coin à l'autre
                arc_raye(s, (cx, y0, 0), (ax - cx, 0, az), math.hypot(ax - cx, az), haut, 0.36, 0.17, 37, clair(brique, 0.08))
            v = _unit(np.array([cx - ax, 0.0, -az]))
            s.tour((ax + 0.10 * v[0], 16.0, az + 0.10 * v[2]), [(0.0, 0.0), (0.06, 0.0), (0.16, 0.35), (0.20, 0.70), (0.34, 1.05), (0.36, 1.30), (0.0, 1.32)], clair(pierre, 0.10), 10, UNI)      # la console
            colonne(s, ax + 0.16 * v[0], az + 0.16 * v[2], 11.55, 0.24, clair(pierre, 0.06), 0.7, 0.8, 12, solide=False)
        s.tour((cx, y0 + haut - 0.95, 0), [(0.0, 0.0), (0.16, 0.06), (0.30, 0.24), (0.62, 0.42), (0.86, 0.62), (0.90, 0.92)], OR_ANCIEN, 20, OR)
        # Les bras : un berceau, trois fenêtres et un œil au bout.
        for c in (-1, 1):
            zi, zb = c * (R + e), c * bz
            if c < 0:
                bout, cotes, dos = ((cx - b0, zb), (cx + b0, zb)), (((cx - b0, zi), (cx - b0, zb)), ((cx + b0, zb), (cx + b0, zi))), ((cx + b0, zi), (cx - b0, zi))
            else:
                bout, cotes, dos = ((cx + b0, zb), (cx - b0, zb)), (((cx - b0, zb), (cx - b0, zi)), ((cx + b0, zi), (cx + b0, zb))), ((cx - b0, zi), (cx + b0, zi))
            face(s, *bout, 0, 11.2, pierre, trous=[(b0 + m, 3.2, 6.4 + (0.5 if m == 0 else 0.0), 1.05, 2) for m in (-1.75, 0.0, 1.75)] + [(b0, 7.9, 9.3, 1.4, 3)])
            for m in (-1.75, 0.0, 1.75):
                claveaux(s, *bout, b0 + m, 1.05, 6.4 + (0.5 if m == 0 else 0.0), brique, CREME_LEO, 0.28, 9)
            with repere_mur(s, *bout):
                for q, m in enumerate((-1.75, 0.0, 1.75)):
                    vitrail(s, b0 + m, 3.2, 6.4 + (0.5 if m == 0 else 0.0), 1.05, teintes[(q + c) % 4], 0.5, cintre=2, ciel=30.0 if c < 0 else 44.0, meneau=False)
                oeil_de_verre(s, b0, 8.6, 0.7, teintes[1 if c < 0 else 0], 0.5)
            for a, b in cotes:
                face(s, a, b, 0, 6.8, pierre)
            face(s, *dos, 0, 11.2, pierre, arcs=[(b0, 2 * ouv, fait, 2)])
            berceau(s, cx - b0, cx + b0, min(zi, zb), max(zi, zb), 6.6, 4.4, enduit, UNI, "z", nu=4, nv=18)
        # Le chœur : une travée droite, l'abside et sa demi-coupole bleue.
        face(s, (xc, dc), (xc, -dc), 0, 11.2, pierre, arcs=[(dc, 2 * ouv, fait, 2)])
        baies_romanes(s, (xc, -dc), (xr, -dc), 7.0, pierre, [3.25], 3.4, 6.3, 1.05, (-1.3, 1.3), teintes, 26.0)
        baies_romanes(s, (xr, dc), (xc, dc), 7.0, pierre, [3.25], 3.4, 6.3, 1.05, (-1.3, 1.3), teintes, 34.0, 1)
        for i, (a, b) in enumerate(zip(rond[:-1], rond[1:])):
            if i in (1, 3, 6, 8):
                baies_romanes(s, a, b, 7.0, pierre, [_long(a, b)[2] / 2], 3.4, 6.3, 0.72, (0.0,), teintes, 24.0, i, rayures=False)
            else:
                face(s, a, b, 0, 7.0, pierre)
        berceau(s, xc, xr, -dc, dc, 6.8, 4.2, enduit, UNI, "x", nu=4, nv=18)
        arc_raye(s, (xr, 6.8, 0), (0, 0, 1), dc, 4.2, 0.30, 0.28, 17)
        bleu = 0x3E70B0
        cul_de_four(s, xr, 0, dc, 6.8, 4.2, bleu, nu=18, nv=8)
        tour_abside = [(xc, -dc)] + rond + [(xc, dc)]
        for a, b in zip(tour_abside[:-1], tour_abside[1:]):
            with repere_mur(s, a, b):
                l = _long(a, b)[2]
                s.boite((l / 2, 6.82, 0.07), (l + 0.10, 0.24, 0.14), OR_ANCIEN, style=OR, sans="xXz")
        etoiles_de_voute(s, lambda a, b: (xr + (dc - 0.16) * math.cos(1.25 * b + 0.08) * math.cos(2.7 * a - 1.35), 6.8 + (dc - 0.16) * math.sin(1.25 * b + 0.08), (dc - 0.16) * math.cos(1.25 * b + 0.08) * math.sin(2.7 * a - 1.35)), 70, 40, 1.6)
    return contour


def maquette_inachevee(s, x, z, angle=0.0):
    """La maquette de l'église sur sa table : le dôme n'a que cinq de ses huit quartiers, la colle attend à côté."""
    with s.ici((x, 0, z), angle):
        table_bois(s, (0, 0, 0), (2.3, 0.78, 1.25), 0x7A5236, pieds="droits")
        carton, ardoise = 0xE6D8BE, 0x55596A
        with s.ici((0, 0.79, 0)):
            s.boite((0, 0.01, 0), (2.1, 0.02, 1.05), 0x5E8A5A)
            s.boite((-0.45, 0.17, 0), (0.95, 0.30, 0.46), carton, solide=False)
            s.extruder([(-0.26, 0.0), (0.26, 0.0), (0.0, 0.17)], (-0.93, 0.32, 0), (0, 0, 1), HAUT, -0.95, ardoise, UNI, dos=True, carte=False)
            s.boite((0.33, 0.18, 0), (0.60, 0.32, 0.86), carton)
            s.boite((0.76, 0.14, 0), (0.30, 0.24, 0.30), carton)
            s.tour((0.33, 0.34, 0), [(0.0, 0.0), (0.27, 0.0), (0.27, 0.20), (0.0, 0.20)], clair(carton, 0.10), 8, UNI, angle_vif=0.95)
            for k in range(8):
                if k in (1, 2, 6):
                    continue
                a0, a1 = math.tau * k / 8, math.tau * (k + 1) / 8
                quartier = lambda i, j, a0=a0, a1=a1: (0.33 + 0.26 * math.cos(j * math.pi / 2) * math.cos(a0 + (a1 - a0) * i), 0.54 + 0.27 * math.sin(j * math.pi / 2), 0.26 * math.cos(j * math.pi / 2) * math.sin(a0 + (a1 - a0) * i))
                s.nappe(quartier, 2, 7, ardoise, UNI, carte=False)
                s.nappe(quartier, 2, 7, 0xC9B58A, UNI, carte=False, envers=True)
            for k in range(8):
                a = math.tau * k / 8
                s.tube([(0.33 + 0.262 * math.cos(t) * math.cos(a), 0.54 + 0.272 * math.sin(t), 0.262 * math.cos(t) * math.sin(a)) for t in np.linspace(0, math.pi / 2, 8)], 0.007, 0xC9B58A, 4, BOIS)
            for q, (px, pz, a) in enumerate(((-0.72, 0.42, 0.3), (-0.52, 0.44, -0.5), (-0.62, 0.36, 1.2))):       # les quartiers qui restent
                s.nappe(lambda i, j, px=px, pz=pz, a=a: (px + 0.10 * (i - 0.5) * (1 - 0.8 * j) * math.cos(a) + 0.16 * (j - 0.5) * math.sin(a), 0.035 + 0.035 * math.sin(math.pi * j), pz - 0.10 * (i - 0.5) * (1 - 0.8 * j) * math.sin(a) + 0.16 * (j - 0.5) * math.cos(a)), 2, 6, ardoise, UNI, carte=False)
            s.tour((0.88, 0.02, 0.36), [(0.0, 0.0), (0.045, 0.0), (0.045, 0.11), (0.018, 0.14), (0.014, 0.20), (0.0, 0.21)], 0xF4ECD8, 10, UNI)
            s.tour((0.88, 0.16, 0.36), [(0.019, 0.0), (0.019, 0.05), (0.006, 0.08), (0.0, 0.09)], 0xB8283A, 9, UNI)
            s.boite((0.55, 0.03, 0.46), (0.42, 0.006, 0.035), 0xE0B24A, 0.3, BOIS)
            s.boite((-0.1, 0.17, 0.53), (0.86, 0.20, 0.02), 0xF6F2E6, base=rot((1, 0, 0), -0.25))
            s.ecriteau("NE PAS TOUCHER : LA COLLE SÈCHE DEPUIS 1895", (-0.1, 0.175, 0.545), 0.0, 9, 0x7E2B33)
        s.solide((0, 0.5, 0), (2.3, 1.0, 1.25))


def leonard(s):
    eglise_leonard(s)
    d, x1, x2, cx, R, A, dc, xc, xr = 7.0, 28.0, 28.7, 36.0, 7.3, 3.7, 4.2, 44.0, 50.5
    coins = rond_point(cx, R, A)
    fer = 0x5A5C66
    with s.ici((0, 0, 13.0)):
        porte_chateau(s, 0.0, 3.3, 2.2)
        # La nef : les bancs, les couronnes de lumière, le boulet qui sert de cale-porte.
        for c in (-1, 1):
            rang_de_bancs(s, 5.6, 1.65, 12, c * 3.4, 4.0)
        for x in (7.0, 19.5):
            lustre_couronne(s, x, 6.6, 0, 13.6, 1.3, 12, 7.0, FER, METAL, perso=0.6)
        for k in range(4):
            for c in (-1, 1):
                s.lampe((3.5 + 7.0 * k, 4.4, c * (d - 1.1)), 13.0, 0xFFC98A, 0.15, perso=0.3 if k % 2 else 0.0)
        s.boule((0.62, 0.23, -1.72), 0.23, 0x2C2E38, 18, 12, METAL)
        s.tube([(0.62, 0.45, -1.72), (0.60, 0.49, -1.74), (0.64, 0.53, -1.76), (0.70, 0.50, -1.76), (0.70, 0.45, -1.74)], 0.018, fer, 6, METAL)
        for q in range(9):                                                             # sa chaîne, qui traîne
            a = 0.35 * math.sin(q * 0.9)
            c0 = np.array([0.80 + 0.075 * q, 0.022, -1.90 - 0.05 * math.sin(q * 0.8)])
            dir_ = np.array([math.cos(a), 0.0, math.sin(a)])
            tr = np.array([-dir_[2], 0.0, dir_[0]]) if q % 2 else HAUT
            s.tube([c0 + dir_ * 0.052 * math.cos(t) + tr * 0.026 * math.sin(t) for t in np.linspace(0, math.tau, 9)[:-1]], 0.010, fer, 4, METAL, True)
        s.colonne_solide(0.62, 0, -1.72, 0.24, 0.5)
        # Au bout de la nef, de chaque côté du grand arc : les chaînes des évadés, le pain à la lime.
        with s.ici((x1 - 0.02, 0, -5.1), -math.pi / 2):
            s.boite((0, 2.92, 0.04), (3.0, 0.14, 0.08), 0x5A3826, style=BOIS)
            for q, (n, k) in enumerate(((13, 1.35), (18, 1.0), (9, 1.7), (15, 1.15), (22, 0.85), (11, 1.4))):
                chaine(s, -1.32 + 0.46 * q, 2.84, 0.10, n, k, (fer, 0x6E5A48, 0x4A4C58)[q % 3])
            px, py = 1.32, 2.84                                                        # la dernière est une chaîne de vélo
            for q in range(34):
                t = q / 33
                s.boite((px - 0.10 + 0.20 * (t < 0.5), py - 0.05 - 1.25 * (2 * t if t < 0.5 else 2 - 2 * t), 0.09), (0.030, 0.062, 0.014), (0x7A7C86, 0x4A4C58)[q % 2], style=METAL, biseau=0.0)
            s.tour((px, py - 1.32, 0.085), [(0.0, 0.0), (0.045, 0.0), (0.045, 0.012), (0.105, 0.012), (0.105, 0.020), (0.0, 0.020)], 0x8A8C96, 14, METAL, base=rot((1, 0, 0), math.pi / 2))
            s.boite((0, 0.96, 0.03), (1.9, 0.26, 0.05), 0x5A3826, style=BOIS)
            s.ecriteau("RENDUES PAR LEURS ANCIENS PROPRIÉTAIRES", (0, 0.96, 0.06), 0.0, 21, 0xF4E4B8)
        y = cage_de_verre(s, x1 - 0.75, 5.2, 1.5, 0.8, 0.92, 0.42, -math.pi / 2)
        with s.ici((x1 - 0.75, y, 5.2), -math.pi / 2):
            s.boite((0, 0.02, 0), (1.05, 0.03, 0.44), 0xA87848, style=BOIS)
            s.boule((-0.21, 0.115, 0), (0.26, 0.095, 0.115), 0xB8783A, 16, 9, PAIN)
            s.boule((0.33, 0.10, 0), (0.135, 0.085, 0.105), 0xB8783A, 14, 9, PAIN)
            for px in (0.005, 0.225):                                                  # la mie, de chaque côté de la coupure
                s.boule((px, 0.105, 0), (0.014, 0.062, 0.078), 0xF6E6BC, 14, 9, PAIN)
            s.boite((0.115, 0.115, 0), (0.30, 0.030, 0.040), 0x9A9EA8, style=METAL)    # la lime, au milieu du pain
            for q in range(9):
                s.boite((0.025 + 0.022 * q, 0.131, 0), (0.007, 0.005, 0.042), 0x3A3C48, 0.5, METAL, biseau=0.0)
        # Le rond-point : l'étoile au sol, la grande couronne de lumière, les statues des quatre niches.
        depuis = len(s.lots)
        sol = lambda pts, coul: s.poly([(z, x) for x, z in pts], (cx, 0.012, 0), (0, 0, 1), (1, 0, 0), coul, MARBRE, carte=False)
        rayon = lambda r, a: (r * math.cos(a), r * math.sin(a))
        for k in range(16):
            a0, a1 = math.tau * k / 16, math.tau * (k + 1) / 16
            r0, r1 = (4.6, 1.9) if k % 2 == 0 else (1.9, 4.6)
            sol([(0, 0), rayon(r0, a0), rayon(r1, a1)], (0x8E4248, 0xB86A5E, 0x3E5A92, 0x7A9AC8)[((k + 1) // 2 % 2) * 2 + k % 2])
        for q in range(32):
            a0, a1 = math.tau * q / 32, math.tau * (q + 1) / 32
            sol([rayon(4.85, a0), rayon(5.2, a0), rayon(5.2, a1), rayon(4.85, a1)], BRIQUE_LEO if q % 2 else 0x3E5A92)
        s.colle(depuis)
        s.tour((cx, 0.013, 0), [(0.62, 0.0), (0.62, 0.012), (0.0, 0.012)], OR_ANCIEN, 28, OR)
        lustre_couronne(s, cx, 8.6, 0, 24.2, 2.5, 24, 7.0, OR_ANCIEN, OR, perso=0.6)
        s.lampe((cx, 14.5, 0), 60.0, 0xFFD9A0, 0.4)
        for k, (geste, tient, coiffe) in ((5, ("leve", None, None)), (3, ("droit", "clef", "chapeau")), (7, ("prie", None, "voile")), (1, ("bras_croises", "livre", "mitre"))):
            a, b = np.array(coins[k]), np.array(coins[(k + 1) % 8])
            m, dehors = (a + b) / 2, _unit(np.array([(a + b)[0] / 2 - cx, (a + b)[1] / 2]))
            p = m + dehors * 0.72
            angle = math.atan2(-dehors[0], -dehors[1])
            socle(s, p[0], p[1], 0.95, 1.1, 0.95, 0xD8CFBC, angle)
            statue(s, p[0], p[1], angle, 1.45, 1.1, 0xEFE6D2, geste, tient, coiffe)
            q = m - dehors * 0.15
            s.lampe((q[0], 3.9, q[1]), 9.0, 0xFFD0A0, 0.1, perso=0.3)
            if k == 5:                                                               # saint Léonard tient une chaîne cassée en deux
                with s.ici((p[0], 1.1, p[1]), angle):
                    for c in (-1, 1):
                        with s.ici((c * 0.435, 2.62, 0.12)):
                            chaine(s, 0, 0, 0, 8, 1.1, OR_ANCIEN, False)
        # Le bras de gauche : les fonts. Celui de droite : la maquette, qui n'est pas finie non plus.
        s.boite((cx, 0.08, -10.0), (3.0, 0.16, 2.2), 0xD9CFB8, style=DALLES, biseau=0.02, solide=True)
        with s.ici((0, 0.16, 0)):
            fonts(s, cx, -10.0)
        maquette_inachevee(s, cx, 9.75, math.pi)
        pied, tete = np.array([cx - 3.5, 0.0, 10.45]), np.array([cx - 3.5, 4.7, 11.52])   # une échelle, contre le mur du fond
        for c in (-1, 1):
            s.tube([pied + [c * 0.27, 0, 0], tete + [c * 0.22, 0, 0]], 0.035, 0xB98A52, 6, BOIS)
        for q in range(13):
            m, l = pied + (tete - pied) * (q + 1) / 14.0, 0.27 - 0.05 * (q + 1) / 14.0
            s.tube([m - [l, 0, 0], m + [l, 0, 0]], 0.020, 0xB98A52, 5, BOIS)
        s.solide((cx - 3.5, 0.9, 10.75), (0.7, 1.8, 0.8))
        for q, (px, pz, c) in enumerate(((cx - 2.7, 11.0, 0x8A8C96), (cx - 2.35, 10.75, 0xB8683F))):       # les seaux du chantier
            s.tour((px, 0, pz), [(0.0, 0.0), (0.12, 0.0), (0.155, 0.27), (0.145, 0.27), (0.13, 0.20), (0.0, 0.20)], c, 12, METAL)
        with s.ici((cx + 3.7, 0, 11.0), math.pi):                                      # le tronc
            s.boite((0, 0.45, 0), (0.12, 0.90, 0.12), 0x5A3826, style=BOIS)
            s.boite((0, 1.08, 0), (0.40, 0.38, 0.30), 0x6A4630, style=BOIS)
            s.boite((0, 1.275, 0), (0.16, 0.012, 0.03), 0x1C1820)
            s.boite((0, 1.72, -0.10), (1.24, 0.50, 0.03), 0xF6F2E6)
            s.ecriteau("POUR FINIR L'ÉGLISE.\nIL MANQUE : UN PEU.\nEN FAIT, BEAUCOUP.", (0, 1.72, -0.08), 0.0, 20, 0x7E2B33)
            s.solide((0, 0.8, 0), (0.45, 1.6, 0.35))
        for c in (-1, 1):
            s.lampe((cx, 4.6, c * 9.8), 18.0, 0xFFC98A, 0.2, perso=0.5)
        # Le chœur : le degré, l'autel, la croix, les cierges.
        degre(s, xc + 1.2, xr + dc - 0.1, 2 * dc - 0.2)
        autel(s, 49.6, 0, 2.7, 1.05, 1.0, 0.16, 0x2F5C98)
        croix(s, 49.8, 1.28, 0, 0.9)
        for c in (-1, 1):
            cierge(s, 49.4, c * 2.0, 0.16, 1.3, 9.0, perso=0.5)
        s.lampe((50.4, 5.2, 0), 26.0, 0xFFD0A0, 0.3, perso=0.4)
        for x, z, a, titre, texte in CARTELS_LEONARD:
            cartel(s, x, z, a, titre, texte)


CARTELS_LEONARD = [
    (4.3, -2.35, -math.pi / 2, "Église Saint-Léonard", "Commencée en 1895 par\nl'architecte Auguste Beignet.\nJamais finie. On y pense."),
    (1.95, -2.75, -math.pi / 2 + 0.9, "Le boulet", "Vingt kilos, trente ans de service.\nBien réinséré : il cale la porte."),
    (26.7, -3.35, -math.pi / 2 - 0.25, "Les chaînes", "Offertes par des prisonniers libérés.\nLa dernière vient d'un vélo.\nLe vélo court toujours."),
    (26.4, 3.35, -math.pi / 2 + 0.25, "Le pain à la lime", "Farine, eau, sel, lime.\nCuire à cœur, livrer le dimanche.\nNe pas croquer au milieu."),
    (32.6, 3.9, -math.pi / 2, "Le dôme", "Une voûte d'ogives à huit pans.\nTout l'est d'Angers la voit.\nIci, il faut lever la tête."),
    (30.35, -3.95, math.pi / 4, "Saint Léonard", "Patron des prisonniers. On l'appelait,\net les chaînes tombaient.\nLes geôliers l'aimaient moins."),
    (32.85, 5.75, 3 * math.pi / 4 - 0.35, "Le geôlier", "Statue offerte par ses anciens\npensionnaires. Il cherche\nencore la bonne clef."),
    (37.75, 9.0, math.pi, "La maquette", "Elle devait montrer l'église\nune fois finie. Elle la montre\ntelle qu'elle est."),
]


# --- L'église de Sainte-Gemmes-sur-Loire --------------------------------------------------------------------------------------------

SCHISTE = 0x7C818E


def eglise_gemmes(s):
    """D'après le relevé de l'IGN (33 m sur 23 ; nef de 15,7 m au faîte entre deux bas-côtés presque aussi hauts, contreforts tous les
    3,9 m, clocher carré de 19,5 m, abside ronde) et l'histoire publiée : trois vaisseaux de 1860 devant un vieux chœur du XIIe siècle,
    voûté à la mode des Plantagenêts. On entre par le mur du nord : le chœur est à gauche. Le dedans est supposé."""
    oz, ze, zw = 29.5, 9.0, 31.8                                    # la porte, le bout de la nef vers le chœur, le mur de l'ouest
    xm, x1, x2, large, e = 8.1, 4.6, 11.6, 16.2, 0.6                 # l'axe de la nef, les deux files de colonnes, le mur du sud
    lim = [9.0, 12.0, 15.9, 19.8, 23.7, 27.6, 31.8]
    centres = [10.5, 13.95, 17.85, 21.75, 25.65, 29.55]
    pierre, enduit, nervure, ancien = 0xF0E8D6, 0xF6F0E4, 0xE0D0AE, 0xD8C8A6
    teintes = (0x2E7A56, 0x2E6AA8, 0xE09A2A, 0x7A3A8E, 0xB8283A)
    y0, Hn, Hb = 6.4, 10.5, 9.6
    zc0, zc1, xc0, xc1, rc, za = 3.9, 8.1, 5.4, 10.8, 2.3, 3.5       # le vieux chœur, l'abside
    rond = [(xm - rc * math.cos(t), za - rc * math.sin(t)) for t in np.linspace(0, math.pi, 9)]
    contour = [(0, ze), (xm - 2.3, ze), (xm - 2.3, zc1), (xc0, zc1), (xc0, zc0), (xm - 2.0, zc0), (xm - 2.0, za)] + rond + [(xm + 2.0, za), (xm + 2.0, zc0), (xc1, zc0), (xc1, zc1), (xm + 2.3, zc1),
                                                                                                                (xm + 2.3, ze), (large, ze), (large, zw), (0, zw)]
    sol_et_tour(s, contour, 11.4, 0x8E929E, DALLES, (0.0, 0.0))
    s.fiche.update(milieu=oz, soleil=[-0.62, -0.70, 0.35])
    s.soleil((-0.62, -0.70, 0.35), 6.5, 0xFFF0D4, angle=0.010)

    def mur(a, b, h, baies=(), arcs=(), ciel=30.0, decale=0):
        """Un mur de tuffeau sur son pied de schiste, et ses lancettes."""
        face(s, a, b, 0, 1.1, SCHISTE, PIERRE, arcs=[(m, l, 1.1, 0) for m, l, _, _ in arcs])
        face(s, a, b, 1.1, h, pierre, PIERRE, trous=baies, arcs=arcs)
        with repere_mur(s, a, b):
            for k, (m, bas, haut, l, c) in enumerate(baies):
                vitrail(s, m, bas, haut, l, teintes[(k + decale) % 5], 0.5, cintre=c, ciel=ciel, meneau=False)
    mur((0, zw), (0, ze), Hb, [(zw - z, 5.0 if z > 29 else 3.0, 7.6, 1.25, 1) for z in centres[:0:-1]], ciel=34.0)
    mur((large, ze), (large, zw), Hb, [(z - ze, 3.0, 7.6, 1.25, 1) for z in centres[1:]], ciel=50.0, decale=2)
    mur((large, zw), (0, zw), Hn, [(large - 14.05, 3.0, 7.2, 1.25, 1), (large - 2.15, 3.0, 7.2, 1.25, 1)], ciel=30.0, decale=3)
    with repere_mur(s, (large, zw), (0, zw)):
        rosace(s, large - xm, 7.75, 1.55, 0x2E6AA8)
    # Le mur du chœur : tout y est plus vieux de sept cents ans ; un gros arc brisé, percé dans un mur épais.
    a, b = (0, ze), (large, ze)
    face(s, a, b, 0, Hn, pierre, PIERRE, arcs=[(xm, 4.6, 6.4, 1)])
    passage(s, a, b, xm, 4.6, 6.4, 1, ze - zc1, ancien)
    # Les deux files de colonnes et leurs arcs, les voûtes : une grande nef et deux bas-côtés.
    for x, a, b in ((x1, (x1, ze), (x1, zw)), (x2, (x2, zw), (x2, ze))):
        ms = [abs(z - a[1]) for z in centres]
        ls = [2.4] + [3.3] * 5
        mur_epais(s, a, b, e, Hb, pierre, PIERRE, sorted([(m, l, y0 + 0.866 * l, 1) for m, l in zip(ms, ls)]), y0=y0, y1b=Hn, dedans=nervure)
        for z in lim[1:-1]:
            s.boite((x, y0 - 0.09, z), (0.86, 0.18, 0.86), clair(pierre, 0.05), style=PIERRE)
            colonne(s, x, z, y0 - 0.17, 0.30, pierre, 0.62, 0.75, 14)
            s.tour((x, 0, z), [(0.62, 0.0), (0.62, 0.10), (0.50, 0.14)], clair(SCHISTE, 0.15), 8, UNI, angle_vif=0.95, carte=True)
        for z in (ze + 0.28, zw - 0.28):
            s.boite((x, y0 - 0.09, z), (0.80, 0.18, 0.56), clair(pierre, 0.05), style=PIERRE)
            colonne(s, x, z, y0 - 0.17, 0.24, pierre, 0.62, 0.75, 12, solide=False)
    for za_, zb_ in zip(lim[:-1], lim[1:]):
        voute(s, x1 + e / 2, x2 - e / 2, za_, zb_, y0, 3.9, 0.6, enduit, nervure, 0.12)
        voute(s, 0, x1 - e / 2, za_, zb_, y0, 3.0, 0.3, enduit, nervure, 0.10, cle=nervure)
        voute(s, x2 + e / 2, large, za_, zb_, y0, 3.0, 0.3, enduit, nervure, 0.10, cle=nervure)
    # Le vieux chœur : une seule travée carrée, une voûte très bombée, l'abside et ses trois fentes.
    face(s, (xc1, zc1), (xc0, zc1), 0, 7.0, ancien, arcs=[(xc1 - xm, 4.6, 6.4, 1)])
    for a, b in (((xc0, zc1), (xc0, zc0)), ((xc1, zc0), (xc1, zc1))):
        face(s, a, b, 0, 7.0, ancien, trous=[(2.1, 3.0, 5.2, 0.62, 2)])
        with repere_mur(s, a, b):
            vitrail(s, 2.1, 3.0, 5.2, 0.62, 0xE09A2A if a[0] == xc0 else 0xB8283A, 0.7, cintre=2, ciel=20.0, meneau=False)
    a, b = (xc0, zc0), (xc1, zc0)
    face(s, a, b, 0, 7.0, ancien, arcs=[(xm - xc0, 4.0, 5.4, 2)])
    claveaux(s, a, b, xm - xc0, 4.0, 5.4, SCHISTE, ancien, 0.42, 15)
    passage(s, a, b, xm - xc0, 4.0, 5.4, 2, zc0 - za, fonce(ancien, 0.05))
    voute(s, xc0, xc1, zc0, zc1, 4.4, 2.5, 1.2, 0xF0E4C8, ancien, 0.14)
    for x in (xc0, xc1):
        for z in (zc0, zc1):
            colonne(s, x + (0.17 if x == xc0 else -0.17), z + (0.17 if z == zc0 else -0.17), 4.45, 0.14, ancien, 0.45, 0.5, 10, solide=False)
    face(s, (xm + rc, za), (xm - rc, za), 0, 6.0, ancien, arcs=[(rc, 4.0, 5.4, 2)])
    for i, (a, b) in enumerate(zip(rond[:-1], rond[1:])):
        long = _long(a, b)[2]
        fente = [(long / 2, 1.75, 3.15, 0.42, 2)] if i in (1, 6) else []
        face(s, a, b, 0, 3.6, ancien, trous=fente)
        if fente:
            with repere_mur(s, a, b):
                vitrail(s, long / 2, 1.75, 3.15, 0.42, (0x2E7A56, 0x2E6AA8)[i // 4], 0.7, cintre=2, ciel=16.0, meneau=False)
    cul_de_four(s, xm, za, rc, 3.6, 2.3, 0xE8D4A2, de=math.pi, a=math.tau, nu=16, nv=7)
    return contour


def gemme_de_bouteille(s, x, y, z, k, coul):
    """Un cul de bouteille, qui fait la pierre précieuse : un gros disque de verre bosselé, un bord cassé."""
    s.tour((x, y, z), [(0.0, 0.055 * k), (0.030 * k, 0.050 * k), (0.060 * k, 0.018 * k), (0.085 * k, 0.012 * k), (0.095 * k, 0.030 * k), (0.095 * k, 0.075 * k), (0.082 * k, 0.082 * k), (0.078 * k, 0.040 * k), (0.045 * k, 0.034 * k), (0.012 * k, 0.074 * k), (0.0, 0.076 * k)],
           coul, 9, FAIENCE, angle_vif=0.95)
    s.boule((x - 0.03 * k, y + 0.082 * k, z + 0.05 * k), (0.018 * k, 0.006 * k, 0.010 * k), clair(coul, 0.7), 6, 4, UNI)


def potiron(s, x, z, r=0.72):
    """Le potiron du presbytère sur sa palette, sa queue, son ruban de premier prix."""
    for c in (-1, 0, 1):
        s.boite((x, 0.05, z + c * 0.55), (1.7, 0.10, 0.12), 0x9A7448, style=BOIS)
    for q in range(6):
        s.boite((x - 0.72 + 0.288 * q, 0.125, z), (0.20, 0.05, 1.45), 0xB08A58, style=BOIS)
    cotes = 11
    s.nappe(lambda u, v: (x + r * (1 - 0.10 * abs(math.sin(cotes * math.pi * u))) * math.sin(math.pi * v) * math.cos(math.tau * u),
                          0.15 + 0.80 * (1 - math.cos(math.pi * v)) / 2 * 1.75 * r - 0.12 * math.exp(-((v - 1.0) / 0.10) ** 2),
                          z - r * (1 - 0.10 * abs(math.sin(cotes * math.pi * u))) * math.sin(math.pi * v) * math.sin(math.tau * u)), 88, 14, 0xE07A24, UNI, carte=False)
    s.tube([(x, 1.03, z), (x + 0.02, 1.20, z + 0.01), (x + 0.10, 1.31, z + 0.04)], [0.080, 0.050, 0.060], 0x6E7A3A, 7, BOIS)
    with s.ici((x - r * 0.95, 0.72, z), -math.pi / 2):                                    # le ruban regarde celui qui arrive
        s.tour((0, 0, 0), [(0.0, 0.03), (0.13, 0.03), (0.13, 0.0)][::-1], 0x2E6AA8, 14, VELOURS, base=rot((1, 0, 0), math.pi / 2))
        s.tour((0, 0, 0.03), [(0.0, 0.012), (0.085, 0.012), (0.085, 0.0)][::-1], 0xF2C24C, 14, OR, base=rot((1, 0, 0), math.pi / 2))
        for c in (-1, 1):
            s.poly([(c * 0.02 - 0.045, -0.36), (c * 0.02 + 0.045, -0.36), (c * 0.02 + 0.045 - 0.0 * c, -0.05), (c * 0.02 - 0.045, -0.05)], (c * 0.045, 0, 0.012), (1, 0, 0), HAUT, 0x2E6AA8, VELOURS, carte=False)
        s.ecriteau("1er", (0, 0.0, 0.05), 0.0, 26, 0x7E2B33)
    s.solide((x, 0.6, z), (1.7, 1.2, 1.5))


def gemmes(s):
    eglise_gemmes(s)
    oz, ze, zw, xm, large = 29.5, 9.0, 31.8, 8.1, 16.2
    with s.ici((0, 0, oz)):
        porte_chateau(s, 0.0, 3.1, 1.9)
    # La nef : les bancs regardent le chœur ; l'orgue est au fond, sous la rose.
    for k in range(9):
        for c in (-1, 1):
            with s.ici((xm + c * 1.78, 0, 13.4 + 1.5 * k), math.pi / 2):
                banc_eglise(s, 0, 0, 2.3, 0x7A5236)
    petit_orgue(s, xm, zw - 0.6, math.pi, 3.2, 5.3, 0x7A5236)
    for z in (13.95, 21.75, 28.6):
        lustre_couronne(s, xm, 6.6, z, 10.8, 0.95, 10, 6.0, FER, METAL, perso=0.6)
    for x in (2.15, 14.05):
        for z in (13.95, 21.75, 29.55):
            s.lampe((x, 4.6, z), 14.0, 0xFFC98A, 0.15, perso=0.3)
    # Au bout des bas-côtés : la Vierge au nord, sainte Gemme au sud, et la porte de la sacristie.
    retable(s, 2.15, ze + 0.02, 2.6, 4.7, 0x7A5236, 0.0, ("porte", None, "couronne"))
    retable(s, 14.05, ze + 0.02, 2.6, 4.7, 0x7A5236, 0.0, ("porte", None, "voile"))
    with s.ici((14.05, 1.5, ze + 0.44)):
        s.tour((0, 0.98, 0.36), [(0.0, -0.10), (0.085, 0.03), (0.060, 0.075), (0.0, 0.075)], 0x2FA86A, 8, METAL, angle_vif=0.95)      # sa gemme
    for x in (2.15, 14.05):
        with s.ici((x, 0, ze + 1.45), math.pi / 2):
            autel(s, 0, 0, 2.0, 1.05, 0.8, 0.0, 0x24407E if x < 8 else 0x2E7A56)
    porte_close(s, large - 0.02, 12.6, -math.pi / 2, 0.95, 2.1)
    # Le vieux chœur : l'autel de pierre, les cierges, la corde de la cloche.
    s.boite((xm, 0.08, 4.2), (4.0, 0.16, 4.4), 0xB8AC94, style=DALLES, biseau=0.02, solide=True)
    with s.ici((xm, 0, 3.7), math.pi / 2):
        autel(s, 0, 0, 2.1, 1.0, 0.85, 0.16, 0x2E7A56)
    with s.ici((xm, 0, 3.55), math.pi / 2):
        croix(s, 0, 1.22, 0, 0.8)
    for c in (-1, 1):
        cierge(s, xm + c * 1.5, 4.0, 0.16, 1.25, 8.0, perso=0.5)
    s.lampe((xm, 4.6, 5.9), 16.0, 0xFFBE78, 0.15, perso=0.5)
    s.lampe((xm, 3.0, 2.6), 9.0, 0xFFC98A, 0.12, perso=0.3)
    corde_de_cloche(s, 6.25, 7.3, 7.0)
    with s.ici((5.42, 0, 7.3), math.pi / 2):
        s.boite((0, 1.85, 0.02), (0.92, 0.62, 0.04), 0x5A3826, style=BOIS)
        s.boite((0, 1.85, 0.042), (0.84, 0.54, 0.01), 0xF4ECD8)
        s.ecriteau("1 COUP : LA MESSE\n2 COUPS : L'INCENDIE\n3 COUPS : À TABLE", (0, 1.85, 0.05), 0.0, 19, 0x7E2B33)
    lutrin(s, 11.0, 10.7, 0.0, 0x6A4630)
    # Le trésor : des culs de bouteille sous verre.
    y = cage_de_verre(s, large - 0.55, 21.75, 1.7, 0.85, 0.95, 0.42, -math.pi / 2)
    with s.ici((large - 0.55, y, 21.75), -math.pi / 2):
        s.boule((0, 0.0, 0), (0.72, 0.05, 0.30), 0x7E2B33, 18, 6, VELOURS)
        for q, (px, pz, k, c) in enumerate(((-0.52, 0.03, 1.25, 0x4FCB7A), (-0.24, -0.07, 1.45, 0xD9963C), (0.05, 0.05, 1.75, 0x36B568), (0.34, -0.06, 1.35, 0x5C9CEC), (0.58, 0.05, 1.15, 0xDDF0EA))):
            gemme_de_bouteille(s, px, 0.03, pz, k, c)
        s.boite((0, 0.05, 0.36), (0.80, 0.10, 0.02), 0xF6F2E6)
        s.ecriteau("ÉMERAUDES, TOPAZE, SAPHIR", (0, 0.05, 0.375), 0.0, 13, 0x7E2B33)
    # L'échelle des crues : elle n'a jamais servi, l'église est sur un éperon.
    with s.ici((large - 0.02, 0, 27.2), -math.pi / 2):
        s.boite((0, 2.5, 0.03), (0.34, 4.6, 0.06), 0xF6F2E6, style=BOIS)
        for q in range(45):
            y = 0.30 + 0.1 * q
            s.boite((-0.17 + (0.09 if q % 5 else 0.15) / 2, y, 0.064), (0.09 if q % 5 else 0.15, 0.022 if q % 5 else 0.034, 0.008), 0x24407E if q % 10 else 0xB8283A, biseau=0.0)
        for y, t in ((1.55, "1856 : PAS ICI"), (2.15, "1910 : NON PLUS"), (2.75, "1982 : TOUJOURS PAS"), (4.35, "UN JOUR, PEUT-ÊTRE")):
            s.boite((0.72, y, 0.03), (1.10, 0.26, 0.05), 0x2E6AA8, style=BOIS)
            s.boite((0.14, y, 0.075), (0.10, 0.05, 0.02), 0xB8283A)
            s.ecriteau(t, (0.72, y, 0.06), 0.0, 24, 0xF6F2E6)
    # Au fond du bas-côté sud, le potiron ; près de la porte, les fonts.
    potiron(s, 13.9, 30.2)
    fonts(s, 2.3, 26.4, 0xE6DCC8)
    for x, z, a, titre, texte in CARTELS_GEMMES:
        cartel(s, x, z, a, titre, texte)


CARTELS_GEMMES = [
    (4.0, 31.0, -math.pi / 2 - 0.5, "Église de Sainte-Gemmes", "Le chœur et le clocher ont plus\nde huit cents ans. Le reste\nen a cent soixante."),
    (12.6, 11.3, 0.35, "Sainte Gemme", "Une gemme est une pierre précieuse.\nGemme est une sainte.\nLes bijoutiers repartent déçus."),
    (10.0, 11.4, 0.0, "Un chapitre", "Foulques Nerra créa ici un chapitre\nde chanoines, au XIe siècle.\nLe reste du livre est perdu."),
    (6.55, 9.75, 0.25, "Le vieux chœur", "Voûté au XIIe siècle à la mode\nPlantagenêt : bombé comme\nun bon édredon."),
    (14.75, 20.2, -math.pi / 2, "Le trésor", "Des gemmes grosses comme le poing.\nUn expert les a examinées.\nIl a rendu les bouchons."),
    (14.9, 26.35, -math.pi / 2, "L'échelle des crues", "L'église est perchée sur son éperon\nde schiste. La Loire a essayé.\nElle a le vertige."),
    (12.3, 29.2, -math.pi / 2, "Le potiron", "Né dans le jardin en terrasses\ndu presbytère. Il a roulé deux fois\njusqu'à la Loire. Il est revenu."),
]
