"""L'intérieur du Tram Z (quête 7, v59 ; voir salles.py).

Entièrement inventé. On y reconnaît une voiture de 1896 (deux longs bancs de bois face à face, des poignées de cuir, une manivelle),
tissée de fils comme la rame du dehors (shaders/tram_z.gdshader). Elle est plus large dedans que dehors, ce dont Mina ne s'étonne plus.
Les fenêtres sont vides : c'est le jeu qui fait passer les siècles derrière (scripts/voyage_z.gd).
La porte est à l'arrière (x = 0), le poste de conduite à l'avant.
"""
import math

import numpy as np

from meubles import *  # noqa: F401,F403
from meubles import _unit
from souterrains import couronne_de_roi

LONG, LARGE, AXE = 14.0, 3.6, 1.8
BAS, HAUT_V, MUR, FAITE = 0.98, 2.22, 2.46, 2.98          # l'appui des fenêtres, leur linteau, le haut des murs, celui de la voûte
BAIES = [(1.55 + 2.0 * k, 3.25 + 2.0 * k) for k in range(5)] + [(11.75, 13.35)]
NUIT, VERNIS, CLAIR_B, CREME = 0x2E2A5C, 0x8A4B2A, 0xC98A4A, 0xF2E4C4
FILS = (0xF2B84A, 0x46D2DE, 0xE8609C)
Y = np.array([0.0, 1.0, 0.0])


def flanc(s, z, dehors):
    """Un long côté : soubassement lambrissé, six baies, bandeau ; `dehors` = -1 au mur z = 0, 1 à l'autre."""
    u = np.array([1.0 if dehors < 0 else -1.0, 0, 0])

    def pan(x0, x1, y0, y1, coul, style=UNI, dz=0.0, carte=None):
        o = (x0 if dehors < 0 else x1, y0, z - dehors * dz)
        s.rect(o, u * (x1 - x0), Y * (y1 - y0), coul, style, carte)
    pan(0, LONG, 0, BAS, NUIT, carte=True)
    pan(0, LONG, HAUT_V, MUR, NUIT, carte=True)
    bords = [0.0] + [k for b in BAIES for k in b] + [LONG]
    for x0, x1 in zip(bords[::2], bords[1::2]):
        pan(x0, x1, BAS, HAUT_V, NUIT, carte=True)
        s.boite(((x0 + x1) / 2, (BAS + HAUT_V) / 2, z - dehors * 0.03), (max(min(x1 - x0, 0.24), 0.12), HAUT_V - BAS, 0.05), VERNIS, style=BOIS, biseau=0.012)
    for x0, x1 in BAIES:                                         # l'épaisseur du mur, puis le châssis
        o, e = z + dehors * 0.001, np.array([0, 0, dehors * 0.16])
        s.rect((x0, BAS, o), e if dehors > 0 else np.array([x1 - x0, 0, 0]), np.array([x1 - x0, 0, 0]) if dehors > 0 else e, VERNIS, BOIS, False)
        for x, vers in ((x0, 1), (x1, -1)):
            cote = e if (dehors < 0) == (vers > 0) else -e
            s.rect((x, BAS, o if (dehors < 0) == (vers > 0) else o + e[2]), -cote if dehors > 0 and False else cote, Y * (HAUT_V - BAS), fonce(VERNIS, 0.1), BOIS, False)
        for y in (BAS + 0.03, HAUT_V - 0.03):
            s.boite(((x0 + x1) / 2, y, z + dehors * 0.05), (x1 - x0, 0.06, 0.07), VERNIS, style=BOIS)
        s.boite(((x0 + x1) / 2, HAUT_V - 0.34, z + dehors * 0.05), (x1 - x0, 0.035, 0.05), VERNIS, style=BOIS)
        s.tube([(x0 + 0.04, BAS + 0.20, z - dehors * 0.035), (x1 - 0.04, BAS + 0.20, z - dehors * 0.035)], 0.011, LAITON, 6, OR)
    # La main courante, la plinthe, et la frise d'or du toit.
    s.boite((LONG / 2, BAS + 0.01, z - dehors * 0.04), (LONG - 0.04, 0.05, 0.08), CLAIR_B, style=BOIS)
    s.boite((LONG / 2, 0.06, z - dehors * 0.02), (LONG - 0.04, 0.12, 0.04), fonce(VERNIS, 0.25), style=BOIS)
    for y in (HAUT_V + 0.055, MUR - 0.035):
        s.boite((LONG / 2, y, z - dehors * 0.010), (LONG - 0.02, 0.014, 0.02), LAITON, style=OR)
    for k in range(int(LONG / 0.42)):
        s.poly([(0, -0.045), (0.045, 0), (0, 0.045), (-0.045, 0)], (0.32 + 0.42 * k, (HAUT_V + MUR) / 2 + 0.01, z - dehors * 0.006), u, Y, LAITON, OR, carte=False)


def coque(s):
    s.fiche["contour"] = [[0, 0], [LONG, 0], [LONG, LARGE], [0, LARGE]]
    s.fiche.update(milieu=AXE, hauteur=2.55)      # moins que sa vraie hauteur : la caméra reste sous les barres
    # Un plancher à lattes, comme pour ne pas glisser sous la pluie ; la plate-forme et le poste ont le leur.
    s.rect((0, 0, 0), (0, 0, LARGE), (LONG, 0, 0), 0x7A4E30, PARQUET, True)
    for k in range(9):
        z = AXE - 0.80 + 0.20 * k
        s.boite((6.6, 0.010, z), (10.1, 0.020, 0.075), 0x9A6A40 if k % 2 else 0x8C5E38, style=BOIS)
    for x in (1.45, 11.62):
        s.boite((x, 0.012, AXE), (0.07, 0.024, LARGE - 0.1), LAITON, style=OR)
    flanc(s, 0.0, -1)
    flanc(s, LARGE, 1)
    # La voûte, ses cerces, et le lanterneau d'où tombent les lampes.
    s.nappe(lambda a, b: np.array([LONG * a, MUR + (FAITE - MUR) * math.sin(math.pi * b) ** 0.8, LARGE * b]), 14, 14, 0x3B3476, taille=(LONG, 4.2), carte=True)
    for k in range(8):
        x = 0.06 + (LONG - 0.12) * k / 7
        s.tube([(x, MUR + (FAITE - 0.02 - MUR) * math.sin(math.pi * b) ** 0.8, LARGE * b) for b in np.linspace(0.01, 0.99, 17)], 0.030, VERNIS, 6, BOIS, bouts=False)
    # Les six fils de la rame passent aussi dedans : ils se croisent au plafond.
    for i in range(6):
        pts = []
        for x in np.linspace(0.1, LONG - 0.1, 90):
            b = 0.5 + (0.16 + 0.05 * (i % 2)) * math.sin(0.62 * x + 1.05 * i) * math.cos(0.17 * x + 0.7 * i)
            pts.append((x, MUR + (FAITE - MUR) * math.sin(math.pi * b) ** 0.8 - 0.035 - 0.006 * i, LARGE * b))
        s.tube(pts, 0.010, FILS[(0, 1, 2, 0, 1, 0)[i]], 5, LUMIERE if i % 3 else OR, bouts=False)


def arriere(s):
    """Le mur de la porte, et la porte elle-même : deux vantaux vitrés qui s'ouvrent en accordéon."""
    profil = [(LARGE * b, MUR + (FAITE - MUR) * math.sin(math.pi * b) ** 0.8) for b in np.linspace(0, 1, 15)]
    s.poly([(0, 0), (LARGE, 0)] + profil[::-1], (0, 0, LARGE), (0, 0, -1), Y, NUIT)
    for c in (-1, 1):
        zc = AXE + c * 0.40
        s.boite((0.04, 1.08, zc), (0.06, 2.10, 0.76), VERNIS, style=BOIS)
        s.boite((0.075, 1.42, zc), (0.012, 1.10, 0.52), 0x1B2A5A, style=GLACE)
        s.boite((0.075, 0.42, zc), (0.02, 0.50, 0.50), CLAIR_B, style=BOIS)
        s.tube([(0.12, 0.95, zc - c * 0.28), (0.12, 1.30, zc - c * 0.28)], 0.014, LAITON, 7, OR)
        s.boite((0.05, 1.10, AXE + c * 0.86), (0.10, 2.20, 0.10), CLAIR_B, style=BOIS)
    s.boite((0.05, 2.22, AXE), (0.12, 0.12, 1.86), CLAIR_B, style=BOIS)
    s.ecriteau("LIGNE Z", (0.012, 2.52, AXE), math.pi / 2, 40, 0xF2C94C)
    s.ecriteau("Montée par l'arrière.\nDescente par le passé.", (0.012, 1.62, 0.52), math.pi / 2, 15, 0xF2E4C4)
    s.ecriteau("Il est interdit\nde cracher\navant 1912.", (0.012, 1.62, LARGE - 0.52), math.pi / 2, 16, 0xF2E4C4)
    # Deux barres où se tenir, sur la plate-forme.
    for z in (0.62, LARGE - 0.62):
        s.tube([(1.38, 0.0, z), (1.38, 2.78, z)], 0.020, LAITON, 9, OR)
        s.colonne_solide(1.38, 0, z, 0.05, 2.4)


def banc(s, z, vers):
    """Un banc de lattes courbes, d'un bout à l'autre de la voiture ; on s'y assoit dos aux fenêtres."""
    x0, x1 = 1.75, 11.25
    m, l = (x0 + x1) / 2, x1 - x0
    galbe = [(0.44, 0.40), (0.34, 0.425), (0.24, 0.42), (0.14, 0.415), (0.075, 0.50), (0.055, 0.62), (0.050, 0.74), (0.060, 0.85)]
    for k, (d, y) in enumerate(galbe):
        penche = 0.0 if k < 4 else 1.35
        s.boite((m, y, z + vers * d), (l, 0.026, 0.085), (CLAIR_B, 0xB87838)[k % 2], style=BOIS, base=rot((1, 0, 0), -vers * penche), biseau=0.008)
    for k in range(6):
        x = x0 + 0.12 + (l - 0.24) * k / 5
        s.tube([(x, 0.0, z + vers * 0.36), (x, 0.20, z + vers * 0.30), (x, 0.39, z + vers * 0.40)], 0.022, FER, 6, METAL)
        s.tube([(x, 0.40, z + vers * 0.42), (x, 0.405, z + vers * 0.10), (x, 0.88, z + vers * 0.035)], 0.018, FER, 6, METAL)
    s.solide((m, 0.45, z + vers * 0.23), (l, 0.9, 0.46))


def poignees(s):
    for c in (-1, 1):
        z = AXE + c * 0.62
        s.tube([(1.6, 2.36, z), (11.4, 2.36, z)], 0.018, LAITON, 8, OR)
        for k in range(5):
            x = 2.4 + 2.0 * k
            s.tube([(x, 2.36, z), (x, 2.62, z)], 0.012, LAITON, 6, OR, bouts=False)
        for k in range(12):
            x, bal = 1.95 + 0.80 * k, 0.05 * math.sin(2.1 * k + c)
            s.boite((x + bal * 0.4, 2.27, z), (0.035, 0.18, 0.012), 0x7A3A2A, style=TISSU, base=rot((0, 0, 1), bal * 4))
            s.tour((x + bal, 2.105, z), [(0.062, -0.011), (0.080, 0.0), (0.062, 0.011), (0.054, 0.0), (0.062, -0.011)], CREME, 14, UNI, base=rot((1, 0, 0), math.pi / 2))


def tulipes(s):
    """Les lampes : des tulipes de verre au bout d'un col de laiton."""
    for k, x in enumerate((2.55, 5.55, 8.55, 11.35)):
        s.tube([(x, FAITE - 0.02, AXE), (x, FAITE - 0.20, AXE)], 0.020, LAITON, 8, OR)
        for c in (-1, 1):
            s.tube([(x, FAITE - 0.18, AXE), (x, FAITE - 0.16, AXE + c * 0.12), (x, FAITE - 0.24, AXE + c * 0.20)], 0.012, LAITON, 6, OR)
            s.tour((x, FAITE - 0.42, AXE + c * 0.20), [(0.115, 0.0), (0.085, 0.06), (0.070, 0.12), (0.030, 0.18), (0.0, 0.19)], 0xFFE2A4, 12, LUMIERE)
            s.lampe((x, FAITE - 0.50, AXE + c * 0.20), 3.0, 0xFFCB8C, 0.09)
        s.lampe((x, 1.95, AXE), 1.2, 0xFFD6A0, 0.2, perso=0.17)


# --- Ce que les voyageurs ont laissé ------------------------------------------------------------------------------------------------------

def oublis(s):
    """Un oubli par siècle, sur les bancs ; et le tableau des revendications."""
    dz = 0.24
    couronne_de_roi(s, 3.05, 0.45, dz, 0.115)
    # Un hennin et son voile.
    s.tour((5.0, 0.44, LARGE - dz), [(0.125, 0.0), (0.012, 0.52), (0.0, 0.525)], 0xC83A6A, 16, VELOURS, base=rot((0, 0, 1), 0.10))
    s.nappe(lambda a, b: np.array([4.95 - 0.05 * b - 0.30 * a, 0.955 - 0.50 * b ** 0.8 * (0.6 + 0.4 * a) - 0.02, LARGE - dz + 0.08 * math.sin(5 * b + 2 * a) * b]), 5, 9, 0xF6E6F0, TISSU, carte=False)
    # Un heaume, qui prend deux places.
    s.tour((7.1, 0.43, dz), [(0.13, 0.0), (0.145, 0.10), (0.15, 0.24), (0.10, 0.34), (0.0, 0.37)], ACIER, 18, METAL)
    s.boite((7.1, 0.64, dz + 0.146), (0.20, 0.022, 0.02), 0x14121C, base=None)
    s.boite((7.1, 0.56, dz + 0.150), (0.022, 0.20, 0.015), LAITON, style=OR)
    # Un canotier de 1896, posé sur son journal.
    s.boite((8.9, 0.440, LARGE - dz), (0.40, 0.016, 0.28), 0xEDE6D4, angle=0.3, style=UNI)
    s.tour((8.9, 0.45, LARGE - dz), [(0.0, 0.0), (0.185, 0.0), (0.185, 0.012), (0.105, 0.014), (0.103, 0.085), (0.0, 0.092)], 0xE8CF8E, 22, TISSU)
    s.tour((8.9, 0.468, LARGE - dz), [(0.1065, 0.0), (0.1065, 0.035)], 0xB8283A, 22, TISSU)
    # Une valise de carton et un parapluie, de 1949.
    s.boite((10.2, 0.60, dz), (0.52, 0.34, 0.17), 0x9A5A34, angle=0.06, style=TISSU, biseau=0.03)
    for x in (10.04, 10.36):
        s.boite((x, 0.60, dz + 0.004), (0.035, 0.345, 0.185), 0x5E3422, angle=0.06)
    s.tube([(10.12, 0.77, dz), (10.13, 0.82, dz), (10.27, 0.82, dz), (10.28, 0.77, dz)], 0.012, 0x5E3422, 6)
    s.tour((9.72, 0.05, 0.42), [(0.0, 0.0), (0.012, 0.05), (0.045, 0.62), (0.028, 0.66), (0.0, 0.67)], 0x23233A, 10, TISSU, base=rot((1, 0, 0), -0.24))
    s.tube([(9.72, 0.70, 0.27), (9.72, 0.86, 0.23), (9.75, 0.92, 0.21), (9.80, 0.90, 0.215), (9.80, 0.86, 0.22)], 0.012, CLAIR_B, 6, BOIS)
    # Un téléphone tout seul, de notre temps, qui a encore 2 % de batterie.
    s.boite((3.9, 0.447, LARGE - 0.26), (0.078, 0.010, 0.16), 0x16161E, angle=0.5, biseau=0.003)
    s.boite((3.9, 0.453, LARGE - 0.26), (0.068, 0.003, 0.146), 0x8AD8F0, angle=0.5, style=LUMIERE)


def pancartes(s):
    """Au-dessus des fenêtres, un cartouche sur deux ; et le calicot de la grève, tendu en travers."""
    mots = [("TRAM EN COLÈRE", 0xC8283A), ("Places réservées\naux rois de Naples", 0x2A50A0), ("Objets trouvés :\nl'an mil", 0x2F7A56), ("Correspondance :\nautrefois", 0x7A3A8A)]
    for k, (mot, fond) in enumerate(mots):
        x, cote = 2.4 + 2.0 * (k + (k > 1)), -1 if k % 2 else 1
        z = 0.030 if cote > 0 else LARGE - 0.030
        s.boite((x, 2.42, z + cote * 0.02), (1.30, 0.30, 0.03), fond, base=rot((1, 0, 0), cote * 0.12))
        s.ecriteau(mot, (x, 2.42, z + cote * 0.044), 0.0 if cote > 0 else math.pi, 17 if "\n" in mot else 24, 0xFFF4DC)
    x = 11.05
    f = lambda a, b: np.array([x + 0.02 * math.sin(9 * a), 2.70 - 0.30 * b - 0.10 * math.sin(math.pi * a), 0.52 + 2.56 * a])
    s.nappe(f, 20, 2, 0xF6EEDC, TISSU, carte=False)
    s.nappe(lambda a, b: f(a, b) + [0.006, 0, 0], 20, 2, 0xF6EEDC, TISSU, carte=False, envers=True)
    s.ecriteau("EN GRÈVE DEPUIS 1949", (x - 0.030, 2.462, AXE), -math.pi / 2, 30, 0xB0202E)
    s.lampe((x - 0.9, 2.30, AXE), 1.6, 0xFFE2B8, 0.12)
    s.lampe((x + 0.7, 2.30, AXE), 0.8, 0xFFE2B8, 0.12)
    for z in (0.52, 3.08):
        s.tube([(x, 2.70, z), (x, 2.80, z - 0.05 if z < 1 else z + 0.05)], 0.006, 0x5E4028, 4)
    # La couronne funéraire de la dernière voiture, et son ruban : la vraie datait du 30 avril 1949.
    o = np.array([11.66, 1.62, 0.035])
    for q in range(46):
        a = math.tau * q / 46
        s.boule(o + [0.24 * math.cos(a) + 0.02 * math.sin(7 * q), 0.24 * math.sin(a), 0.045 + 0.014 * math.cos(5 * q)], 0.040, (0x2F6A3E, 0x3F8250, 0x24563A)[q % 3], 6, 4, FEUILLE)
    for q in range(9):
        a = math.tau * q / 9 + 0.2
        s.boule(o + [0.24 * math.cos(a), 0.24 * math.sin(a), 0.090], 0.042, (0xF6F0E6, 0xE8A0B8, 0xB48AD8)[q % 3], 8, 5)


# --- Le poste de conduite -----------------------------------------------------------------------------------------------------------------

def avant(s):
    """Le grand pare-brise en trois glaces, et sous lui le tableau."""
    x = LONG
    profil = [(LARGE * b, MUR + (FAITE - MUR) * math.sin(math.pi * b) ** 0.8) for b in np.linspace(0, 1, 15)]
    trous = [[(z0, 1.12), (z1, 1.12), (z1, 2.34), (z0, 2.34)] for z0, z1 in ((0.20, 1.02), (1.14, 2.46), (2.58, 3.40))]
    s.poly([(0, 0), (LARGE, 0)] + profil[::-1], (x, 0, 0), (0, 0, 1), Y, NUIT, trous=trous)
    for (z0, y0), _, (z1, y1), _ in trous:
        for y in (y0, y1):
            s.boite((x + 0.02, y, (z0 + z1) / 2), (0.12, 0.07, z1 - z0 + 0.07), VERNIS, style=BOIS)
        for z in (z0, z1):
            s.boite((x + 0.02, (y0 + y1) / 2, z), (0.12, y1 - y0, 0.07), VERNIS, style=BOIS)
    s.ecriteau("NE PAS PARLER AU CONDUCTEUR.\nIL RÉPOND.", (x - 0.012, 2.62, AXE), -math.pi / 2, 20, 0xF2C94C)


def pupitre(s):
    """Le pupitre : quatre logements pour la ritournelle, trois rouleaux pour l'année, la grande manivelle, le timbre."""
    x, z = 13.05, AXE
    s.boite((x + 0.18, 0.46, z), (0.52, 0.92, 1.72), VERNIS, style=BOIS, biseau=0.03)
    for k in range(4):
        s.boite((x - 0.085, 0.44, z - 0.60 + 0.40 * k), (0.02, 0.60, 0.32), CLAIR_B, style=BOIS)
        s.boule((x - 0.10, 0.44, z - 0.60 + 0.40 * k), 0.026, LAITON, 8, 6, OR)
    penche = rot((0, 0, 1), 0.42)
    centre = np.array([x + 0.10, 1.03, z])
    s.boite(centre, (0.62, 0.06, 1.80), 0x3A2A5E, base=penche, biseau=0.02)
    p = lambda a, b, h=0.032: centre + penche @ np.array([a, h, b])
    for k in range(4):                          # les logements de la ritournelle
        s.boite(p(0.10, -0.54 + 0.36 * k), (0.26, 0.012, 0.32), LAITON, style=OR, base=penche)
        s.boite(p(0.10, -0.54 + 0.36 * k, 0.040), (0.22, 0.008, 0.28), 0x17132E, base=penche)
    for k in range(4):                          # les rouleaux de l'année
        s.tour(p(-0.16, -0.24 + 0.13 * k - 0.055, 0.010), [(0.0, 0.0), (0.060, 0.0), (0.060, 0.11), (0.0, 0.11)], CREME, 14, UNI, base=np.stack([[1, 0, 0], [0, 0, 1], [0, -1, 0]], 1).astype(float))
    s.boite(p(-0.16, -0.045, 0.012), (0.17, 0.05, 0.60), LAITON, style=OR, base=penche)
    for q, c in enumerate(FILS):
        s.tour(p(-0.18, 0.44 + 0.13 * q), [(0.045, 0.0), (0.045, 0.012), (0.030, 0.02), (0.028, 0.045), (0.0, 0.055)], c, 14, LUMIERE, base=penche)
    # La manivelle, sur son fût de laiton, à main gauche ; le frein, à main droite.
    s.tour((x - 0.02, 0, z - 1.16), [(0.16, 0.0), (0.15, 0.05), (0.13, 0.06), (0.13, 0.98), (0.16, 1.0), (0.16, 1.05), (0.05, 1.10), (0.0, 1.10)], LAITON, 20, OR)
    s.tube([(x - 0.02, 1.13, z - 1.16), (x - 0.20, 1.14, z - 1.04)], 0.024, ACIER, 8, METAL)
    s.tour((x - 0.20, 1.12, z - 1.04), [(0.0, 0.0), (0.030, 0.0), (0.036, 0.07), (0.026, 0.13), (0.0, 0.135)], 0x5E1F2A, 12, BOIS)
    s.colonne_solide(x - 0.02, 0, z - 1.16, 0.17, 1.1)
    s.tube([(x + 0.05, 0.0, z + 1.12), (x + 0.05, 0.90, z + 1.12)], 0.028, FER, 8, METAL)
    s.tour((x + 0.05, 0.92, z + 1.12), [(0.185, -0.018), (0.205, 0.0), (0.185, 0.018), (0.170, 0.0), (0.185, -0.018)], FER, 22, METAL)
    for a in range(4):
        d = np.array([math.cos(a * math.pi / 2), 0, math.sin(a * math.pi / 2)])
        s.tube([(x + 0.05, 0.92, z + 1.12), np.array([x + 0.05, 0.92, z + 1.12]) + d * 0.18], 0.013, FER, 6, METAL)
    s.colonne_solide(x + 0.05, 0, z + 1.12, 0.17, 1.0)
    s.solide((x + 0.20, 0.55, z), (0.62, 1.1, 1.80))
    s.lampe((x - 0.35, 1.75, z), 1.6, 0xBFA8FF, 0.15, perso=0.12)


def cornet(s):
    """La voix du tram : un cornet de cuivre au bout d'un tuyau, qui se tourne vers celui qui parle."""
    x, z = 11.62, LARGE - 0.10
    s.boite((x, 1.36, LARGE - 0.03), (0.30, 0.42, 0.06), VERNIS, style=BOIS, biseau=0.02)
    axe = _unit(np.array([-0.35, 0.10, -1.0]))
    s.tube([(x, 1.22, z), (x, 1.24, z - 0.10), (x, 1.40, z - 0.16), (x, 1.56, z - 0.13)], 0.026, LAITON, 9, OR)
    lat = _unit(np.cross(axe, Y))
    base = np.stack([lat, axe, np.cross(lat, axe)], 1)
    o = np.array([x, 1.55, z - 0.10])
    s.tour(o, [(0.026, 0.0), (0.040, 0.08), (0.075, 0.18), (0.140, 0.27), (0.215, 0.33), (0.235, 0.335)], LAITON, 20, OR, base=base)
    s.tour(o, [(0.232, 0.334), (0.138, 0.262), (0.070, 0.170), (0.0, 0.06)], fonce(LAITON, 0.45), 20, OR, base=base)
    for k, c in enumerate(FILS):
        pts = [(x + 0.05 * math.cos(q * 0.7 + 2.1 * k), 0.05 + 1.15 * q / 24, LARGE - 0.09 + 0.05 * math.sin(q * 0.7 + 2.1 * k)) for q in range(25)]
        s.tube(pts, 0.010, c, 5, LUMIERE)
    s.solide((x - 0.12, 1.58, z - 0.26), (0.50, 0.62, 0.60))      # la caméra des dialogues ne se loge pas dedans
    s.ecriteau("PARLEZ ICI.\nPOLIMENT.", (x, 1.02, LARGE - 0.055), math.pi, 14, 0xF2E4C4)


def outils_de_mina(s):
    """La boîte à outils ouverte, une burette, une clé, et un sandwich dans du papier."""
    x, z = 12.25, 0.30
    s.boite((x, 0.13, z), (0.52, 0.22, 0.26), 0xD8482E, style=METAL, angle=0.12, biseau=0.015)
    s.boite((x - 0.02, 0.32, z - 0.14), (0.52, 0.20, 0.03), 0xB83A24, style=METAL, angle=0.12)
    for k, c in enumerate((ACIER, 0xE8B020, ACIER, 0x3A78C8)):
        s.tube([(x - 0.18 + 0.11 * k, 0.22, z + 0.02), (x - 0.15 + 0.11 * k, 0.40, z + 0.05 - 0.03 * k)], 0.013, c, 6, METAL)
    s.tour((x + 0.44, 0, z + 0.06), [(0.0, 0.0), (0.075, 0.0), (0.075, 0.09), (0.020, 0.15), (0.0, 0.15)], ACIER, 14, METAL)
    s.tube([(x + 0.44, 0.14, z + 0.06), (x + 0.40, 0.24, z + 0.14), (x + 0.34, 0.27, z + 0.20)], [0.010, 0.007, 0.004], ACIER, 6, METAL)
    s.solide((x, 0.2, z), (0.6, 0.4, 0.4))


def tram_z(s):
    coque(s)
    arriere(s)
    for z, vers in ((0.0, 1), (LARGE, -1)):
        banc(s, z, vers)
    poignees(s)
    tulipes(s)
    oublis(s)
    pancartes(s)
    avant(s)
    pupitre(s)
    cornet(s)
    outils_de_mina(s)
