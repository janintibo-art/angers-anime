"""Le mobilier de la cathédrale Saint-Maurice (voir cathedrale.py). À sa vraie place, dans ses vraies dates : le grand orgue porté
par quatre atlantes (1742), l'autel de la Vierge sous la rose nord (1736), le baldaquin à six colonnes de marbre rouge (1758), la
chaire de bois (1855), la sainte Cécile de marbre (1838), l'escalier gothique de la bibliothèque (1846). Les formes sont
simplifiées et inventées dans le détail : rien n'est copié. Le petit orgue à roulettes de Sœur Octave, lui, n'existe pas.
Sources : outils/monuments/SOURCES.md, section v58."""
from meubles import *  # noqa: F401,F403
from meubles import _unit
from demeures import AZUR, OR_ANCIEN, ROUGE, autel, cartel, chapiteau, cierge, ecu, lis, tenture_murale
from monuments import HAUT, repere_mur, statue

SOMBRE, MOYEN, CLAIR = 0x55331F, 0x6E4630, 0x8A5A38            # les bois
PIERRE_BL, BLANC, ROUGE_M = 0xE6DAC2, 0xF1EBDF, 0x94393A       # la pierre, le marbre blanc, le marbre rouge
ETAIN = 0xCBCFD3
NORD, SUD, AXE = 11.8, 28.2, 20.0


# --- Petites pièces --------------------------------------------------------------------------------------------------------

def tuyau(s, x, y, z, h, r, vers=0.0, coul=ETAIN, segs=8):
    """Un tuyau d'orgue : son pied pointu, sa bouche noire, tournée vers `vers` (0 : +x)."""
    s.tour((x, y, z), [(r * 0.30, 0.0), (r, h * 0.15), (r, h), (r * 0.80, h)], coul, segs, METAL)
    c, n = math.cos(vers), math.sin(vers)
    b = np.array([[c, 0, -n], [0, 1, 0], [n, 0, c]])
    s.rect(np.array([x, y + h * 0.17, z]) + b @ np.array([r * 1.01, 0, r * 0.52]), b @ np.array([0, 0, -r * 1.04]), (0, r * 0.75, 0), 0x24242C, UNI, carte=False)


def panneau(s, x, y, l, h, bois, dore=None, e=0.03):
    """Un panneau en relief sur une face qui regarde vers +z, et son filet d'or."""
    s.boite((x, y, 0.0), (l, h, 2 * e), bois, style=BOIS, biseau=e * 0.7, sans="z")
    if dore:
        a, b = l / 2 - 0.09, h / 2 - 0.09
        s.moulure([(x - a, y - b, e), (x + a, y - b, e), (x + a, y + b, e), (x - a, y + b, e)], [(0.035, 0.0), (0.018, 0.022), (0.0, 0.0)], dore, OR, 1.0, (0, 0, 1), True, carte=False)


def pinacle(s, x, y, z, h, r, coul, style=BOIS):
    s.tour((x, y, z), [(r, 0.0), (r, h * 0.22), (r * 1.35, h * 0.26), (r * 0.72, h * 0.32), (r * 0.16, h * 0.86), (r * 0.42, h * 0.90), (0.0, h)], coul, 6, style, angle_vif=0.9)


def rinceau(s, p, u, v, k, coul=OR_ANCIEN, style=OR, r=0.05):
    """Une volute feuillue, dans le plan (u, v), haute de k."""
    p, u, v = np.asarray(p, float), _unit(u), _unit(v)
    q = [(0.0, 0.0), (0.30, 0.10), (0.46, 0.34), (0.36, 0.58), (0.14, 0.60), (0.06, 0.44), (0.18, 0.36)]
    s.tube([p + u * a * k + v * b * k for a, b in q], [r * k * f for f in (0.6, 1.0, 1.2, 1.1, 0.9, 0.8, 1.3)], coul, 5, style)
    w = np.cross(u, v)
    for (a, b), (c, d), l in (((0.40, 0.22), (0.9, 0.5), 0.34), ((0.44, 0.46), (0.5, 1.0), 0.36), ((0.24, 0.60), (-0.3, 1.0), 0.30)):
        feuille(s, p + u * a * k + v * b * k, u * c + v * d + w * 0.25, l * k, l * k * 0.55, clair(coul, 0.12), 0.4, haut=tuple(w))


def figure(s, x, y, z, angle, k, coul, style, geste="prie", voile=False):
    """Un personnage en robe qui se voit de loin : la même allure que `statue`, trois fois moins de triangles."""
    with s.ici((x, y, z), angle):
        s.tour((0, 0, 0), [(0.33 * k, 0.0), (0.25 * k, 0.30 * k), (0.20 * k, 0.92 * k), (0.24 * k, 1.20 * k), (0.17 * k, 1.42 * k), (0.07 * k, 1.50 * k)], coul, 9, style)
        s.boule((0, 1.635 * k, 0), (0.105 * k, 0.13 * k, 0.11 * k), coul, 8, 5, style)
        if voile:
            s.tour((0, 1.50 * k, 0), [(0.24 * k, -0.10 * k), (0.15 * k, 0.12 * k), (0.12 * k, 0.24 * k), (0.0, 0.31 * k)], clair(coul, 0.1), 8, style, de=math.pi * 0.95, a=math.pi * 2.05)
        poses = {"prie": ((0.25, 1.10, 0.14), (0.03, 1.27, 0.24)), "leve": ((0.36, 1.50, 0.06), (0.30, 1.84, 0.08)), "porte": ((0.27, 1.08, 0.16), (0.15, 1.05, 0.36)), "montre": ((0.32, 1.22, 0.20), (0.36, 1.45, 0.50))}[geste]
        for c in (-1, 1):
            s.tube([(c * 0.205 * k, 1.36 * k, 0.0)] + [(c * a * k, b * k, d * k) for a, b, d in poses], [0.065 * k, 0.055 * k, 0.042 * k], clair(coul, 0.05), 5, style)


def chandelier(s, x, y, z, h=0.25, force=5.0, perso=0.0, coul=OR_ANCIEN):
    s.tour((x, y, z), [(0.085, 0.0), (0.070, 0.02), (0.020, 0.05), (0.032, h * 0.45), (0.016, h * 0.60), (0.050, h * 0.94), (0.050, h), (0.0, h)], coul, 7, OR)
    bougie(s, x, y + h, z, 0.26, 0.018, force=force, perso=perso)


def croix_fine(s, x, y, z, k=1.0):
    """Une croix d'or toute simple, bras selon z."""
    s.tour((x, y, z), [(0.12 * k, 0.0), (0.04 * k, 0.08 * k), (0.02 * k, 0.21 * k)], OR_ANCIEN, 8, OR)
    s.boite((x, y + 0.62 * k, z), (0.035 * k, 0.86 * k, 0.055 * k), OR_ANCIEN, style=OR, biseau=0.0)
    s.boite((x, y + 0.76 * k, z), (0.035 * k, 0.055 * k, 0.52 * k), OR_ANCIEN, style=OR, biseau=0.0)
    for a, b in ((0.0, 1.06), (-0.27, 0.76), (0.27, 0.76)):
        s.boule((x, y + b * k, z + a * k), 0.040 * k, OR_ANCIEN, 6, 4, OR)


def banc(s, x, z, l, bois=MOYEN):
    """Un banc d'église, long de `l` selon z ; on y regarde vers +x."""
    s.boite((x, 0.44, z), (0.42, 0.045, l), bois, style=BOIS, biseau=0.0, sans="zZ")
    s.boite((x - 0.235, 0.74, z), (0.040, 0.60, l), bois, style=BOIS, base=rot((0, 0, 1), 0.10), biseau=0.0, sans="zZyY")
    s.boite((x - 0.27, 1.045, z), (0.085, 0.045, l + 0.08), clair(bois, 0.08), style=BOIS, biseau=0.012)
    s.boite((x + 0.16, 0.22, z), (0.03, 0.36, l - 0.1), fonce(bois, 0.18), style=BOIS, biseau=0.0, sans="zZyY")
    for c in (-1, 1):
        s.extruder([(-0.30, 0.0), (0.24, 0.0), (0.24, 0.44), (0.12, 0.50), (-0.08, 0.66), (-0.16, 1.06), (-0.24, 1.14), (-0.33, 1.06)], (x, 0, z + c * l / 2 - 0.03), (1, 0, 0), HAUT, 0.06, fonce(bois, 0.05), BOIS, dos=True, carte=False)
    s.solide((x, 0.24, z), (0.5, 0.48, l + 0.06))
    s.solide((x - 0.26, 0.55, z), (0.10, 1.1, l + 0.06))


def couronne_de_lumiere(s, x, y, z, plafond, r, nb, force):
    """Un lustre : une couronne dorée, ses cierges, trois chaînes."""
    rond = lambda q, h, n=20: [(x + q * math.cos(a), h, z + q * math.sin(a)) for a in np.linspace(0, math.tau, n + 1)[:-1]]
    s.nappe(lambda t, k: np.array([x + (r + 0.02 * k) * math.cos(-t * math.tau), y - 0.16 + 0.18 * k, z + (r + 0.02 * k) * math.sin(-t * math.tau)]), 24, 1, OR_ANCIEN, OR, carte=False)
    s.nappe(lambda t, k: np.array([x + (r - 0.03) * math.cos(t * math.tau), y - 0.16 + 0.18 * k, z + (r - 0.03) * math.sin(t * math.tau)]), 24, 1, fonce(OR_ANCIEN, 0.2), OR, carte=False)
    s.tube(rond(r, y + 0.03), 0.035, clair(OR_ANCIEN, 0.15), 4, OR, True)
    s.tube(rond(r, y - 0.17), 0.030, OR_ANCIEN, 4, OR, True)
    for k in range(4):
        a = math.tau * k / 4 + 0.4
        s.tube([(x + r * math.cos(a), y, z + r * math.sin(a)), (x, y + 1.5, z)], 0.012, OR_ANCIEN, 3, OR, bouts=False)
        lis(s, (x + (r + 0.03) * math.cos(a), y + 0.26, z + (r + 0.03) * math.sin(a)), (-math.sin(a), 0, math.cos(a)), HAUT, 0.42)
    s.boule((x, y + 1.5, z), 0.10, OR_ANCIEN, 7, 5, OR)
    s.tube([(x, y + 1.5, z), (x, plafond, z)], 0.016, OR_ANCIEN, 4, OR, bouts=False)
    for k in range(nb):
        a = math.tau * (k + 0.5) / nb
        px, pz = x + r * math.cos(a), z + r * math.sin(a)
        s.tour((px, y + 0.03, pz), [(0.02, 0.0), (0.06, 0.04), (0.0, 0.045)], OR_ANCIEN, 5, OR)
        s.tour((px, y + 0.07, pz), [(0.024, 0.0), (0.022, 0.22), (0.0, 0.225)], 0xFBF3DE, 5)
        s.flamme((px, y + 0.335, pz), 0.09)
    s.lampe((x, y + 0.45, z), force * nb, 0xFFB968, 0.5)


def aile(s, epaule, u, v, k, coul, style=OR):
    """Une aile, dans le plan (u : vers le dehors, v : vers le haut)."""
    q = [(0.0, 0.0), (0.20, 0.30), (0.52, 0.62), (0.92, 0.80), (0.86, 0.56), (0.76, 0.34), (0.66, 0.12), (0.52, -0.08), (0.38, -0.24), (0.22, -0.30), (0.06, -0.22)]
    s.extruder([(a * k, b * k) for a, b in q], epaule, u, v, 0.03 * k, coul, style, dos=True, carte=False)


def ange(s, x, y, z, angle, k, coul=OR_ANCIEN, trompette=0, style=OR, geste="leve"):
    """Un ange de bois doré, en robe ; `trompette` : -1 ou 1, la main qui la tient."""
    figure(s, x, y, z, angle, k, coul, style, geste)
    with s.ici((x, y, z), angle):
        for c in (-1, 1):
            aile(s, (c * 0.10 * k, 1.22 * k, -0.17 * k), (c, 0.0, -0.25), (0, 1, 0), 0.95 * k, clair(coul, 0.12), style)
        if trompette:
            m = np.array([trompette * 0.30, 1.84, 0.08]) * k
            b = np.array([trompette * 0.06, 1.60, 0.12]) * k
            d = _unit(m - b)
            s.tube([b, m, m + d * 0.55 * k, m + d * 0.72 * k], [0.016 * k, 0.022 * k, 0.035 * k, 0.115 * k], 0xF2D27A, 7, OR)


def nuee(s, x, y, z, k, graine, coul=OR_ANCIEN, nb=7):
    a = np.random.RandomState(graine)
    for i in range(nb):
        t = math.tau * i / nb
        s.boule((x + math.cos(t) * k * 0.62, y + a.uniform(-0.12, 0.16) * k, z + math.sin(t) * k * 0.62), (a.uniform(0.28, 0.44) * k, a.uniform(0.22, 0.32) * k, a.uniform(0.28, 0.44) * k), clair(coul, 0.10 * a.uniform()), 7, 5, OR)


# --- Le grand orgue, à l'ouest ---------------------------------------------------------------------------------------------

def atlante(s, x, z, genre, angle=math.pi / 2):
    """Un géant drapé qui sort de sa gaine et porte la tribune. genre : 0 il peine, 1 il dort, 2 il s'ennuie, 3 il sifflote."""
    p, q = PIERRE_BL, clair(PIERRE_BL, 0.14)
    trait_ = fonce(p, 0.52)
    with s.ici((x, 0, z), angle):
        s.boite((0, 0.62, 0), (1.42, 1.24, 1.20), p, style=PIERRE, biseau=0.03)
        s.boite((0, 0.12, 0), (1.62, 0.24, 1.40), fonce(p, 0.06), biseau=0.04)
        s.boite((0, 1.32, 0), (1.60, 0.16, 1.38), q, biseau=0.04)
        bas, haut_ = [(-0.40, -0.32), (0.40, -0.32), (0.40, 0.32), (-0.40, 0.32)], [(-0.60, -0.46), (0.60, -0.46), (0.60, 0.46), (-0.60, 0.46)]
        for k in range(4):                             # la gaine, plus étroite au pied
            a, b, c, d = bas[k], bas[(k + 1) % 4], haut_[(k + 1) % 4], haut_[k]
            pts = [np.array([a[0], 1.40, a[1]]), np.array([b[0], 1.40, b[1]]), np.array([c[0], 4.0, c[1]]), np.array([d[0], 4.0, d[1]])]
            n = _unit(np.cross(pts[1] - pts[0], pts[3] - pts[0]))
            l = float(np.linalg.norm(pts[2] - pts[3]))
            s.lot(pts, np.tile(-n, (4, 1)), [[0, 2, 1], [0, 3, 2]], p, [(0.1, 0), (l - 0.1, 0), (l, 2.6), (0, 2.6)], UNI)
        s.boite((0, 4.05, 0), (1.34, 0.18, 1.06), q, biseau=0.03)
        with s.ici((0, 1.6, 0.36), base=rot((1, 0, 0), 0.056)):          # une chute de fruits sur la face
            for k in range(5):
                s.boule((0.10 * math.sin(k * 2.2), 2.0 - 0.34 * k, 0.03), 0.14 - 0.014 * k, clair(p, 0.08 * (k % 3)), 6, 4)
            s.tube([(-0.34, 2.20, 0.04), (0.0, 2.05, 0.08), (0.34, 2.20, 0.04)], 0.045, q, 5)
        plat = np.diag([1.0, 1.0, 0.70])
        s.tour((0, 4.10, 0), [(0.62, 0.0), (0.58, 0.22), (0.50, 0.52), (0.56, 1.00), (0.70, 1.48), (0.74, 1.80), (0.60, 2.08), (0.27, 2.24), (0.23, 2.52)], p, 16, UNI, base=plat)
        for k in range(8):                             # les plis de la tunique
            t = math.pi * (k - 0.5) / 6
            c, n = math.cos(t), math.sin(t) * 0.70
            s.tube([(0.70 * c, 5.62, 0.70 * n), (0.565 * c, 5.0, 0.565 * n), (0.515 * c, 4.62, 0.515 * n), (0.60 * c, 4.30, 0.60 * n)], [0.035, 0.050, 0.035, 0.060], q, 4)
        s.tour((0, 4.55, 0), [(0.53, 0.0), (0.57, 0.05), (0.57, 0.13), (0.53, 0.18)], fonce(p, 0.12), 16, UNI, base=plat)
        for k in range(3):                             # le manteau noué sur l'épaule
            e = 0.10 * k
            s.tube([(-0.50, 6.16 - e, -0.18), (-0.52, 6.10 - e, 0.26), (-0.22, 5.62 - e, 0.50), (0.18, 5.10 - e, 0.46), (0.48, 4.72 - e, 0.24)], [0.08, 0.10, 0.10, 0.09, 0.06], clair(p, 0.05 * (k % 2) + 0.05), 6)
        s.boule((-0.50, 6.12, 0.24), 0.11, q, 8, 6)
        # Le coussin et la corbeille qui portent la tribune.
        s.tour((0, 7.42, 0), [(0.0, 0.02), (0.50, 0.0), (0.66, 0.10), (0.62, 0.24), (0.50, 0.30), (0.56, 0.62), (0.80, 0.86), (0.84, 0.90), (0.84, 1.06)], q, 14, UNI)
        for k in range(8):
            t = math.tau * k / 8
            feuille(s, (0.52 * math.cos(t), 7.72, 0.52 * math.sin(t)), (math.cos(t) * 0.5, 1.0, math.sin(t) * 0.5), 0.56, 0.36, clair(p, 0.2), -0.5)
        # Les bras.
        epaule = {c: np.array([c * 0.68, 5.94, 0.0]) for c in (-1, 1)}
        leve = lambda c: [(c * 1.18, 6.42, 0.10), (c * 1.02, 7.02, 0.16), (c * 0.62, 7.52, 0.16)]
        poses = {0: (leve(-1), leve(1)), 3: (leve(-1), [(1.24, 5.42, -0.02), (1.02, 4.92, 0.18), (0.62, 4.72, 0.34)]),
                 1: ([(-1.02, 5.36, 0.30), (-0.50, 5.10, 0.60), (0.18, 5.22, 0.64)], [(1.02, 5.30, 0.30), (0.50, 5.00, 0.62), (-0.18, 5.06, 0.70)]),
                 2: (leve(-1), [(1.00, 5.30, 0.36), (0.72, 5.72, 0.66), (0.24, 6.34, 0.50)])}[genre]
        for c, suite in zip((-1, 1), poses):
            pts = [epaule[c]] + [np.array(k) for k in suite]
            s.tube(pts, [0.22, 0.17, 0.13, 0.095], p, 8)
            s.boule(epaule[c], (0.25, 0.24, 0.24), p, 8, 5)
            s.boule(pts[-1], (0.13, 0.11, 0.12), q, 6, 4)
            s.tube([pts[0] + (pts[1] - pts[0]) * 0.30, pts[0] + (pts[1] - pts[0]) * 0.62], [0.27, 0.255], q, 9)      # la manche courte
        # La tête : penchée pour celui qui dort et celui qui s'ennuie, levée pour celui qui sifflote.
        bas_, cote = {0: (0.16, 0.0), 1: (0.24, -0.42), 2: (0.06, 0.22), 3: (-0.12, 0.10)}[genre]
        with s.ici((0.0, 6.66, 0.05), base=rot((0, 0, 1), cote) @ rot((1, 0, 0), bas_)):
            s.boule((0, 0.26, 0), (0.33, 0.40, 0.35), p, 12, 8)
            s.boule((0, 0.22, 0.36), (0.075, 0.11, 0.09), q, 7, 5)       # le nez
            for k in range(10):                        # les cheveux bouclés
                t = math.pi * (0.92 + 1.16 * k / 9)
                s.boule((0.33 * math.cos(t), 0.40 + 0.12 * math.sin(k * 1.7), 0.33 * math.sin(t)), 0.15, clair(p, 0.04 + 0.06 * (k % 3)), 5, 4)
            for k in range(6):
                t = math.pi * k / 5
                s.boule((0.28 * math.cos(t), 0.60 + 0.05 * math.sin(k * 2.1), 0.20 * math.sin(t) - 0.04), 0.13, clair(p, 0.10 * (k % 2)), 5, 4)
            for k in range(7):                         # la barbe
                t = math.pi * (0.10 + 0.80 * k / 6)
                s.boule((0.27 * math.cos(t), -0.04 - 0.10 * math.sin(t), 0.16 + 0.16 * math.sin(t)), (0.115, 0.16 + 0.06 * math.sin(t), 0.10), clair(p, 0.05 + 0.07 * (k % 2)), 5, 4)
            for c in (-1, 1):
                s.boule((c * 0.34, 0.24, 0.0), (0.05, 0.09, 0.07), p, 6, 5)
                s.tube([(c * 0.20, 0.15, 0.36), (c * 0.10, 0.12, 0.40), (0.0, 0.145, 0.42)], [0.022, 0.045, 0.035], q, 5)      # la moustache
                y = 0.31
                if genre in (1, 2) and not (genre == 2 and c > 0):       # paupières closes, ou mi-closes
                    s.tube([(c * 0.20, y + 0.02, 0.275), (c * 0.13, y - 0.02, 0.325), (c * 0.06, y + 0.015, 0.345)], 0.014, trait_, 5)
                else:
                    s.boule((c * 0.13, y, 0.295), (0.062, 0.052 if genre != 2 else 0.032, 0.04), 0xF8F3E6, 8, 6)
                    s.boule((c * 0.13 + (0.018 if genre == 2 else 0.0), y + (0.022 if genre == 3 else -0.012 if genre == 0 else 0.0), 0.330), (0.024, 0.026, 0.014), trait_, 6, 4)
                sourcil = {0: (0.10, 0.045), 1: (0.085, 0.09), 2: (0.075, 0.10), 3: (0.13, 0.135)}[genre]
                s.tube([(c * 0.22, y + sourcil[0], 0.265), (c * 0.13, y + sourcil[0] + 0.03, 0.325), (c * 0.045, y + sourcil[1], 0.360)], [0.018, 0.030, 0.020], fonce(p, 0.18), 5)
            if genre == 0:                             # il souffle, il sifflote, ou rien
                s.boule((0, 0.055, 0.375), (0.06, 0.022, 0.03), trait_, 7, 4)
            elif genre == 3:
                s.boule((0, 0.055, 0.385), (0.026, 0.028, 0.03), trait_, 7, 5)
    s.solide((x, 2.4, z), (1.35, 4.8, 1.6))


def garde_corps(s, a, b, y, h, nb, bois=MOYEN, dore=OR_ANCIEN):
    """Un parapet de bois à panneaux, de a vers b ; il regarde vers la droite."""
    long = float(np.hypot(b[0] - a[0], b[1] - a[1]))
    with repere_mur(s, a, b):
        s.boite((long / 2, y + h / 2, -0.06), (long, h, 0.10), bois, style=BOIS, biseau=0.0)
        s.boite((long / 2, y + h + 0.05, -0.06), (long + 0.04, 0.10, 0.26), CLAIR, style=BOIS, biseau=0.03)
        s.boite((long / 2, y + 0.06, -0.02), (long, 0.12, 0.10), CLAIR, style=BOIS, biseau=0.02)
        for k in range(nb):
            c = long * (k + 0.5) / nb
            with s.ici((c, y + h * 0.52, 0.0)):
                panneau(s, 0, 0, long / nb - 0.22, h - 0.34, SOMBRE, dore, 0.025)
                for v in (-1, 1):                      # une lyre
                    s.tube([(0.0, -0.22, 0.05), (v * 0.13, -0.16, 0.05), (v * 0.09, 0.04, 0.05), (v * 0.17, 0.20, 0.05), (v * 0.10, 0.23, 0.05)], 0.018, dore, 4, OR)
                s.boite((0, 0.13, 0.05), (0.28, 0.022, 0.022), dore, style=OR, biseau=0.0)
                for q in (-0.04, 0.0, 0.04):
                    s.boite((q, -0.02, 0.05), (0.008, 0.30, 0.008), dore, style=OR, biseau=0.0)


def grand_orgue(s):
    """La tribune de 1742 et son buffet : cinq tourelles, quatre plates-faces, deux anges qui sonnent."""
    y0, xf = 9.0, 2.55
    # La tribune, qui avance au milieu. Dessous : des poutres et une rosace.
    plan = [(NORD, 0.0), (SUD, 0.0), (SUD, 3.9), (23.9, 3.9), (22.9, 4.75), (17.1, 4.75), (16.1, 3.9), (NORD, 3.9)]
    s.extruder(plan, (0, 8.52, 0), (0, 0, 1), (1, 0, 0), y0 - 8.52, SOMBRE, BOIS, dos=True)
    rive = [(x, 8.40, z) for z, x in plan[2:]]
    s.moulure(rive, [(-0.10, -0.02), (0.02, 0.0), (0.05, 0.14), (0.18, 0.22), (0.16, 0.34), (0.26, 0.46), (0.26, 0.60), (-0.04, 0.60)], CLAIR, BOIS, -1.0)
    s.moulure([(x, 8.72, z) for z, x in plan[2:]], [(0.155, 0.0), (0.185, 0.03), (0.185, 0.07), (0.155, 0.10)], OR_ANCIEN, OR, -1.0, carte=False)
    for z in (13.2, 15.6, 18.4, 21.6, 24.4, 26.8):
        s.boite((2.0, 8.40, z), (3.7, 0.26, 0.24), MOYEN, style=BOIS, biseau=0.02, sans="xY")
    s.tour((2.6, 8.52, AXE), [(0.95, 0.0), (0.98, -0.05), (0.80, -0.09), (0.74, -0.05), (0.30, -0.06), (0.0, -0.12)][::-1], OR_ANCIEN, 20, OR)
    pts = [(x, z) for z, x in plan[2:]]
    for (a, b), nb in zip(zip(pts[:-1], pts[1:]), (4, 1, 5, 1, 4)):
        garde_corps(s, a, b, y0, 1.02, nb)
    # Le soubassement, puis le buffet.
    y1 = y0 + 2.5
    s.boite((1.70, y0 + 1.25, AXE), (1.70, 2.5, 13.2), SOMBRE, style=BOIS, biseau=0.0, sans="yY")
    s.boite((1.72, y1 - 0.08, AXE), (1.96, 0.18, 13.6), CLAIR, style=BOIS, biseau=0.04)
    with repere_mur(s, (xf, AXE + 6.6), (xf, AXE - 6.6)):
        for k in range(10):
            if k not in (4, 5):
                panneau(s, 0.72 + 1.306 * k, y0 + 1.25, 1.05, 1.9, MOYEN, OR_ANCIEN)
        s.boite((6.6, y0 + 1.15, 0.10), (1.9, 0.5, 0.5), CLAIR, style=BOIS)               # la console et ses claviers
        for k in range(3):
            s.boite((6.6, y0 + 1.42 + 0.10 * k, 0.22 - 0.13 * k), (1.30, 0.03, 0.16), 0xF6F0E0, biseau=0.0)
    tours_ = [(0.0, 1.10, 7, 7.4, 1.0), (-3.35, 0.72, 5, 4.9, 0.7), (3.35, 0.72, 5, 4.9, 0.7), (-5.95, 0.95, 7, 6.0, 0.9), (5.95, 0.95, 7, 6.0, 0.9)]
    for d, r, nb, h, k in tours_:
        z = AXE + d
        s.boite((1.55, y1 + h / 2 + 0.1, z), (1.40, h + 0.2, 2 * r + 0.34), SOMBRE, style=BOIS, biseau=0.0, sans="yY")
        s.tour((xf - 0.32, y1 - 1.15, z), [(0.0, 0.0), (r * 0.22, 0.02), (r * 0.36, 0.22), (r * 0.80, 0.62), (r * 1.10, 0.94), (r * 1.20, 1.00), (r * 1.20, 1.16)], CLAIR, 12, BOIS, de=-math.pi / 2, a=math.pi / 2)
        s.boule((xf - 0.32, y1 - 1.22, z), (0.15, 0.17, 0.15), OR_ANCIEN, 8, 6, OR)
        for i in range(nb):
            t = -math.pi / 2 + math.pi * (i + 0.5) / nb
            tuyau(s, xf - 0.32 + r * 0.86 * math.cos(t), y1 + 0.02, z + r * 0.86 * math.sin(t), h - 0.05, r * 1.30 / nb, t)
            t2 = -math.pi / 2 + math.pi * (i + 0.5) / nb   # la claire-voie dorée, en haut des tuyaux
            q = np.array([math.cos(t2), 0.0, math.sin(t2)])
            feuille(s, np.array([xf - 0.32, y1 + h - 0.12, z]) + q * r * 1.06, -HAUT + q * 0.12, 0.60 * k, 2.4 * r / nb, OR_ANCIEN, 0.35, haut=tuple(q))
        s.tour((xf - 0.32, y1 + h - 0.16, z), [(r * 0.90, 0.0), (r * 1.10, 0.04), (r * 1.12, 0.22), (r * 1.30, 0.40), (r * 1.34, 0.44), (r * 1.34, 0.60), (r * 0.95, 0.70), (r * 0.80, 0.95), (r * 0.34, 1.12), (0.0, 1.14)],
               CLAIR, 14, BOIS, de=-math.pi / 2, a=math.pi / 2)
        s.tour((xf - 0.32, y1 + h + 0.08, z), [(r * 1.155, 0.0), (r * 1.175, 0.03), (r * 1.175, 0.07), (r * 1.155, 0.10)], OR_ANCIEN, 14, OR, de=-math.pi / 2, a=math.pi / 2)
        s.boite((1.35, y1 + h + 0.10, z), (1.3, 0.62, 2.5 * r), CLAIR, style=BOIS, biseau=0.04)
    for a, b, h0, h1 in ((1.22, 2.55, 5.4, 4.3), (4.15, 4.92, 4.2, 4.9)):   # les plates-faces, entre deux tourelles
        for c in (-1, 1):
            nb = 5 if b - a > 1 else 3
            s.boite((1.55, y1 + max(h0, h1) / 2 + 0.2, AXE + c * (a + b) / 2), (1.10, max(h0, h1) + 0.4, b - a + 0.1), fonce(SOMBRE, 0.2), style=BOIS, biseau=0.0, sans="yYzZ")
            for i in range(nb):
                f = (i + 0.5) / nb
                h = h0 + (h1 - h0) * f
                tuyau(s, 2.24, y1 + 0.02, AXE + c * (a + (b - a) * f), h, (b - a) / nb * 0.46)
            q0, q1 = np.array([2.16, y1 + h0 + 0.06, AXE + c * a]), np.array([2.16, y1 + h1 + 0.06, AXE + c * b])
            s.tube([q0, (q0 + q1) / 2 + [0, 0.10, 0], q1], 0.15, CLAIR, 7, BOIS)
            s.tube([q0 + [0.13, 0.04, 0], (q0 + q1) / 2 + [0.13, 0.14, 0], q1 + [0.13, 0.04, 0]], 0.035, OR_ANCIEN, 5, OR)
            rinceau(s, (q0 + q1) / 2 + [0.05, 0.16, -c * 0.45], (0, 0, c), (0, 1, 0), 1.0)
            for i in range(3):
                f = (i + 0.5) / 3
                feuille(s, q0 + (q1 - q0) * f + [0.10, -0.06, 0], (0.1, -1, 0), 0.62, (b - a) / 2.8, OR_ANCIEN, 0.3, haut=(1, 0, 0))
    for c in (-1, 1):                                  # les anges, les jouées, les pots à feu
        ange(s, 1.75, y1 + 6.62, AXE + c * 5.95, math.pi / 2, 0.98, trompette=c)
        pinacle(s, 1.95, y1 + 5.75, AXE + c * 3.35, 1.5, 0.30, OR_ANCIEN, OR)
        for k in range(3):
            rinceau(s, (1.6, y1 + 0.3 + 1.9 * k, AXE + c * 7.05), (0, 0, c), (0, 1, 0), 1.55 - 0.25 * k, r=0.06)
        lis(s, (2.55, y1 + 8.55, AXE + c * 0.98), (0, 0, -1), (0, 1, 0), 0.75)
    ecu(s, (2.60, y1 + 8.95, AXE), (0, 0, -1), (0, 1, 0), 1.5)
    s.tour((2.42, y1 + 9.72, AXE), [(0.42, 0.0), (0.46, 0.05), (0.46, 0.14), (0.40, 0.18)], OR_ANCIEN, 14, OR)
    for k in range(7):
        t = math.tau * k / 7
        feuille(s, (2.42 + 0.42 * math.cos(t), y1 + 9.86, AXE + 0.42 * math.sin(t)), (math.cos(t) * 0.25, 1, math.sin(t) * 0.25), 0.42, 0.26, OR_ANCIEN, 0.2, haut=(math.cos(t), 0, math.sin(t)))
    for z, genre in ((14.55, 1), (17.30, 0), (22.70, 2), (25.45, 3)):
        atlante(s, 3.55, z, genre)


# --- La nef ----------------------------------------------------------------------------------------------------------------

def bancs(s):
    for rang in range(26):
        x = 9.6 + 1.30 * rang
        for zc in (16.15, 23.85):
            if zc < AXE and 29.6 < x < 35.4:           # la place de la chaire et de son escalier
                if x > 30.5 or x < 30.0:
                    banc(s, x, 17.05, 2.6)
                continue
            banc(s, x, zc, 4.4)


def benitiers(s):
    for z in (16.9, 23.1):
        s.tour((7.2, 0.0, z), [(0.0, 0.0), (0.34, 0.0), (0.32, 0.10), (0.15, 0.20), (0.13, 0.74), (0.22, 0.84), (0.50, 1.00), (0.54, 1.14), (0.47, 1.14), (0.0, 1.02)], BLANC, 18, MARBRE)
        s.tour((7.2, 0.0, z), [(0.46, 1.08), (0.0, 1.081)][::-1], 0x8FB6C4, 18, METAL)
        s.colonne_solide(7.2, 0, z, 0.46, 1.1)


def chaire(s, x=31.8, z=13.45):
    """La chaire de l'abbé Choyer (1855) : trois ancêtres la portent, une flèche de bois la couvre. Elle regarde vers la nef."""
    b, c_ = SOMBRE, 1.02
    octo = lambda r, dec=0.5: [(r * math.cos(math.tau * (k + dec) / 8), r * math.sin(math.tau * (k + dec) / 8)) for k in range(8)]
    with s.ici((x, 0, z)):
        s.extruder([(p, -q) for p, q in octo(1.25)], (0, 0.0, c_), (1, 0, 0), (0, 0, -1), 0.24, MOYEN, BOIS)
        s.tour((0, 0.24, c_), [(0.30, 0.0), (0.24, 0.10), (0.18, 0.30), (0.18, 1.30), (0.30, 1.50), (0.95, 1.86)], b, 8, BOIS, angle_vif=0.9)
        for t, geste, v in ((90, "porte", False), (90 - 82, "prie", True), (90 + 82, "montre", False)):
            t = math.radians(t)
            figure(s, 0.70 * math.cos(t), 0.24, c_ + 0.70 * math.sin(t), math.pi / 2 - t, 0.92, MOYEN, BOIS, geste, v)
        # La cuve : huit pans, une arcade dans chacun.
        s.tour((0, 1.95, c_), [(0.0, 0.0), (0.96, 0.0), (1.02, 0.08), (0.92, 0.16), (0.92, 1.00), (1.04, 1.08), (1.06, 1.18), (0.86, 1.18), (0.86, 0.16), (0.0, 0.16)], b, 8, BOIS, angle_vif=0.99)
        for k in range(8):
            t = math.tau * (k + 0.5) / 8
            n, u = np.array([math.cos(t), 0, math.sin(t)]), np.array([math.sin(t), 0, -math.cos(t)])
            if n[2] < -0.5:
                continue
            o = np.array([0, 2.18, c_]) + n * 0.862
            arc = baie_contour(0, 0.0, 0.72, 0.46, 2)
            s.poly(arc, o, u, HAUT, fonce(b, 0.35), BOIS, carte=False)
            s.tube([o + n * 0.01 + u * p + HAUT * q for p, q in arc[1:] + arc[:1]], 0.026, OR_ANCIEN, 5, OR)
            s.tour(o + n * 0.03 + HAUT * 0.02, [(0.0, 0.0), (0.10, 0.0), (0.075, 0.26), (0.05, 0.36), (0.055, 0.46), (0.0, 0.50)], CLAIR, 7, BOIS)      # un prophète, vu de loin
            t = math.tau * k / 8
            pinacle(s, 0.98 * math.cos(t), 2.0, c_ + 0.98 * math.sin(t), 1.0, 0.06, CLAIR)
        # Le dossier, contre la pile, et l'abat-voix.
        s.boite((0, 4.25, 0.10), (1.75, 2.6, 0.14), b, style=BOIS)
        for v in (-1, 1):
            pinacle(s, v * 0.92, 3.0, 0.16, 3.1, 0.09, CLAIR)
        with s.ici((0, 0, 0.18)):
            arc = baie_contour(0, 3.35, 5.25, 1.25, 2)
            s.poly(arc, (0, 0, 0.0), (1, 0, 0), HAUT, MOYEN, BOIS, carte=False)
            s.tube([(p, q, 0.02) for p, q in arc[1:] + arc[:1]], 0.035, OR_ANCIEN, 5, OR)
            lis(s, (0, 4.25, 0.01), (1, 0, 0), HAUT, 0.95)
        y = 5.55
        s.tour((0, y, c_ - 0.12), [(0.0, 0.02), (1.18, 0.0), (1.26, 0.10), (1.22, 0.30), (1.05, 0.36), (0.80, 0.44), (0.0, 0.46)], b, 8, BOIS, angle_vif=0.95)
        for k in range(8):                             # les gâbles, les pinacles, puis deux étages et la flèche
            t = math.tau * (k + 0.5) / 8
            n, u = np.array([math.cos(t), 0, math.sin(t)]), np.array([math.sin(t), 0, -math.cos(t)])
            if n[2] > -0.8:
                s.extruder([(-0.42, 0.0), (0.42, 0.0), (0.0, 0.85)], np.array([0, y + 0.26, c_ - 0.12]) + n * 1.08, u, HAUT, 0.05, MOYEN, BOIS, dos=True, carte=False)
                s.boule(np.array([0, y + 0.55, c_ - 0.12]) + n * 1.14, 0.10, OR_ANCIEN, 7, 5, OR)
            t = math.tau * k / 8
            pinacle(s, 1.16 * math.cos(t), y + 0.22, c_ - 0.12 + 1.16 * math.sin(t), 1.35, 0.075, CLAIR)
            pinacle(s, 0.58 * math.cos(t), y + 1.30, c_ - 0.12 + 0.58 * math.sin(t), 1.55, 0.060, CLAIR)
            s.tube([(1.10 * math.cos(t), y + 0.85, c_ - 0.12 + 1.10 * math.sin(t)), (0.86 * math.cos(t), y + 1.30, c_ - 0.12 + 0.86 * math.sin(t)), (0.55 * math.cos(t), y + 1.50, c_ - 0.12 + 0.55 * math.sin(t))], 0.030, CLAIR, 4, BOIS)
        s.tour((0, y + 0.40, c_ - 0.12), [(0.52, 0.0), (0.50, 1.35), (0.60, 1.42), (0.40, 1.55), (0.30, 1.60), (0.27, 2.55), (0.36, 2.62), (0.20, 2.76), (0.03, 4.55)], b, 8, BOIS, angle_vif=0.95)
        for k in range(7):
            f = 0.10 + 0.13 * k
            for q in range(4):
                t = math.tau * (q + 0.5 * (k % 2)) / 4
                r = 0.20 * (1 - f) + 0.03
                feuille(s, (r * math.cos(t), y + 3.16 + 1.79 * f, c_ - 0.12 + r * math.sin(t)), (math.cos(t), 0.6, math.sin(t)), 0.17, 0.12, CLAIR, 0.5)
        croix_fine(s, 0, y + 4.90, c_ - 0.12, 0.55)
        # L'escalier, le long du mur, vers le portail.
        nb = 9
        for k in range(nb):
            s.boite((-0.95 - 0.30 * (nb - 1 - k) - 0.15, 0.225 * (k + 1) / 2, 0.62), (0.31, 0.225 * (k + 1), 0.86), MOYEN, style=BOIS, biseau=0.0, sans="y")
        x0, x1 = -0.95 - 0.30 * nb, -0.88
        rampe_ = lambda q: 0.10 + (q - x0) / (x1 - x0) * 2.05
        s.extruder([(x0, 0.0), (x1, 0.0), (x1, rampe_(x1) + 0.98), (x0, rampe_(x0) + 0.98)], (0, 0, 1.06), (1, 0, 0), HAUT, 0.06, b, BOIS, [[(q + p, rampe_(q) + 0.22 + v) for p, v in baie_contour(0.0, 0.0, 0.56, 0.30, 2)] for q in np.linspace(x0 + 0.32, x1 - 0.30, 6)], dos=True, carte=False)
        s.tube([(x0, rampe_(x0) + 1.02, 1.09), (x1, rampe_(x1) + 1.02, 1.09)], 0.05, CLAIR, 6, BOIS)
        pinacle(s, x0, 0.0, 1.09, 1.75, 0.09, CLAIR)
        s.solide((0, 1.6, c_), (1.9, 3.2, 2.0))
        s.solide(((x0 + x1) / 2, 1.0, 0.62), (x1 - x0, 2.0, 1.0))


# --- La croisée ------------------------------------------------------------------------------------------------------------

def aigle(s, x, y, z):
    """Le lutrin : un aigle de laiton qui porte un livre sur ses ailes."""
    s.tour((x, y, z), [(0.0, 0.0), (0.26, 0.0), (0.24, 0.06), (0.07, 0.13), (0.055, 0.92), (0.11, 1.02), (0.0, 1.10)], OR_ANCIEN, 12, OR)
    for c in (-1, 1):
        s.extruder([(0.0, 0.0), (0.16, 0.16), (0.38, 0.44), (0.32, 0.22), (0.36, 0.11), (0.23, 0.0), (0.25, -0.10), (0.06, -0.14)], (x, y + 1.18, z), (0, 0, c), (0, 1, 0), 0.04 * c, OR_ANCIEN, OR, dos=True, carte=False)
    s.boule((x - 0.02, y + 1.16, z), (0.10, 0.18, 0.10), OR_ANCIEN, 9, 7, OR)
    s.boule((x - 0.09, y + 1.42, z), (0.085, 0.09, 0.07), OR_ANCIEN, 9, 6, OR)
    s.tube([(x - 0.15, y + 1.42, z), (x - 0.23, y + 1.40, z), (x - 0.24, y + 1.35, z)], [0.032, 0.022, 0.006], 0xE8B83C, 5, OR)
    s.boite((x + 0.02, y + 1.60, z), (0.03, 0.36, 0.50), 0x6A4128, base=rot((0, 0, 1), 0.60), style=BOIS)
    s.boite((x + 0.05, y + 1.63, z), (0.03, 0.30, 0.44), 0xF6EFDC, base=rot((0, 0, 1), 0.60))
    s.colonne_solide(x, y, z, 0.3, 1.5)


def cathedre(s, x, z, angle, y=0.0):
    """Le siège de l'évêque : c'est lui, la « cathèdre », qui donne son nom à la cathédrale."""
    with s.ici((x, y, z), angle):
        s.boite((0, 0.09, 0.10), (2.1, 0.18, 1.9), 0xD8CCB4, style=DALLES, biseau=0.02)
        s.boite((0, 0.26, -0.05), (1.6, 0.18, 1.4), ROUGE, style=VELOURS, biseau=0.02)
        s.boite((0, 0.68, -0.10), (0.86, 0.12, 0.70), MOYEN, style=BOIS)
        s.coussin((0, 0.80, -0.06), (0.78, 0.16, 0.62), ROUGE, n=5.0, nu=12, nv=6)
        s.boite((0, 1.85, -0.46), (1.00, 3.0, 0.10), SOMBRE, style=BOIS)
        s.coussin((0, 1.32, -0.38), (0.72, 0.92, 0.12), ROUGE, n=5.0, nu=12, nv=6)
        for c in (-1, 1):
            s.boite((c * 0.46, 0.66, -0.10), (0.09, 0.62, 0.74), SOMBRE, style=BOIS)
            s.tube([(c * 0.46, 1.02, -0.42), (c * 0.46, 1.04, 0.10), (c * 0.46, 0.96, 0.28)], 0.050, MOYEN, 6, BOIS)
            pinacle(s, c * 0.52, 0.35, -0.44, 3.7, 0.075, MOYEN)
        s.extruder([(-0.62, 0.0), (0.62, 0.0), (0.0, 0.95)], (0, 3.25, -0.42), (1, 0, 0), HAUT, 0.50, MOYEN, BOIS, dos=True, carte=False)
        s.moulure([(0.66, 3.24, 0.08), (0.0, 4.26, 0.08), (-0.66, 3.24, 0.08)], [(0.06, 0.0), (0.03, 0.05), (0.0, 0.0)], OR_ANCIEN, OR, 1.0, (0, 0, 1), carte=False)
        with s.ici((0, 2.55, -0.405)):
            s.tour((0, 0, 0), [(0.30, 0.0), (0.28, 0.03), (0.0, 0.035)], OR_ANCIEN, 14, OR, base=rot((1, 0, 0), math.pi / 2))
            for q in (((0, -0.17, 0.04), (0, 0.17, 0.04)), ((-0.12, 0.05, 0.04), (0.12, 0.05, 0.04))):
                s.tube(q, 0.03, ROUGE, 5)
        s.solide((0, 1.4, -0.15), (1.2, 2.8, 0.9))
        s.solide((0, 0.17, 0.1), (2.1, 0.34, 1.9))


def croisee(s):
    s.boite((58.4, 0.09, AXE), (8.4, 0.18, 12.0), 0xD8CCB4, style=DALLES, biseau=0.03, solide=True)
    s.boite((59.2, 0.27, AXE), (5.8, 0.18, 8.8), 0xE8DEC8, style=DALLES, biseau=0.03, solide=True)
    autel(s, 59.6, AXE, 3.0, 1.05, 1.25, 0.36, AZUR)
    croix_fine(s, 59.95, 1.46, AXE, 1.1)
    for c in (-1, 1):
        cierge(s, 61.0, AXE + c * 2.6, 0.36, 1.45, 15.0, perso=0.5)
        cierge(s, 57.6, AXE + c * 2.6, 0.36, 1.45, 15.0)
        chandelier(s, 59.8, 1.46, AXE + c * 0.9, 0.22, 5.0)
        s.tour((59.8, 1.46, AXE + c * 1.32), [(0.0, 0.0), (0.06, 0.0), (0.09, 0.11), (0.05, 0.21), (0.065, 0.24), (0.0, 0.23)], BLANC, 12, POTERIE)
        bouquet(s, 59.8, 1.68, AXE + c * 1.32, "marguerite", (0xFBF6EC, 0xE4566A)[c > 0], 1.1, 5 + c)
    aigle(s, 55.6, 0.18, 24.4)
    cathedre(s, 62.3, 14.9, -math.pi / 2 + 0.35, 0.0)


# --- Le chœur --------------------------------------------------------------------------------------------------------------

def baldaquin(s, bx=68.0):
    """Le grand autel de 1758 : six colonnes de marbre rouge, un anneau de pierre, des volutes et des nuées dorées."""
    s.boite((bx, 0.15, AXE), (7.2, 0.30, 8.2), 0xD8CCB4, style=DALLES, biseau=0.03, solide=True)
    s.boite((bx, 0.45, AXE), (5.8, 0.30, 6.8), 0xD9B8A8, style=MARBRE, biseau=0.03, solide=True)
    autel(s, bx + 0.4, AXE, 3.4, 1.15, 1.4, 0.60, ROUGE)
    croix_fine(s, bx + 0.85, 1.80, AXE, 1.35)
    for c in (-1, 1):
        for k in range(3):
            chandelier(s, bx + 0.7, 1.80, AXE + c * (0.5 + 0.42 * k), 0.30, 6.0)
    y2 = 7.55
    for k in range(6):
        a = math.tau * (k + 0.5) / 6.0
        ca, sa = math.cos(a), math.sin(a)
        px, pz = bx + ca * 2.35, AXE + sa * 2.75
        s.boite((px, 1.05, pz), (0.76, 0.90, 0.76), BLANC, -a, MARBRE)
        s.tour((px, 1.50, pz), [(0.0, 0.0), (0.36, 0.0), (0.36, 0.08), (0.28, 0.16), (0.31, 0.22), (0.25, 0.30)], BLANC, 14, UNI)
        s.tour((px, 1.80, pz), [(0.25, 0.0), (0.262, 1.7), (0.215, y2 - 2.55)], ROUGE_M, 14, MARBRE)
        chapiteau(s, px, y2 - 0.75, pz, 0.21, BLANC, 0.75)
        s.solide((px, 1.05, pz), (0.76, 0.9, 0.76), -a)
        s.colonne_solide(px, 1.0, pz, 0.28, 6.4)
        # Une volute monte de chaque colonne et porte la gloire.
        s.tube([(bx + ca * r, y, AXE + sa * r * 1.17) for r, y in ((2.42, y2 + 0.95), (2.30, y2 + 1.7), (1.72, y2 + 2.6), (1.10, y2 + 3.3), (0.85, y2 + 4.2), (0.62, y2 + 5.0), (0.20, y2 + 5.4))],
               [0.20, 0.17, 0.15, 0.14, 0.12, 0.11, 0.09], OR_ANCIEN, 8, OR)
        rinceau(s, (bx + ca * 2.20, y2 + 1.2, AXE + sa * 2.20 * 1.17), (ca, 0, sa), (0, 1, 0), 0.95)
        s.tour((px, y2 + 0.62, pz), [(0.0, 0.0), (0.18, 0.0), (0.14, 0.12), (0.27, 0.32), (0.16, 0.55), (0.0, 0.58)], OR_ANCIEN, 10, OR)
    n = 36
    rond = lambda r, y, t: np.array([bx + r * math.cos(t), y, AXE + 1.17 * r * math.sin(t)])
    for r0, r1, ya, yb, coul, st in ((2.66, 2.66, 0.0, 0.16, BLANC, UNI), (2.66, 2.74, 0.16, 0.38, ROUGE_M, MARBRE), (2.74, 2.98, 0.38, 0.52, BLANC, UNI), (2.98, 3.02, 0.52, 0.64, OR_ANCIEN, OR)):
        s.nappe(lambda t, k: rond(r0 + (r1 - r0) * k, y2 + ya + (yb - ya) * k, -t * math.tau), n, 1, coul, st, carte=False)
    s.nappe(lambda t, k: rond(2.02, y2 + 0.64 * k, t * math.tau), n, 1, BLANC, UNI, carte=False)
    for y in (y2, y2 + 0.64):
        s.nappe(lambda t, k: rond(2.02 + (0.64 if y == y2 else 1.0) * k, y, t * math.tau), n, 1, BLANC, UNI, carte=False, envers=y > y2 + 0.1)
    nuee(s, bx, y2 + 5.45, AXE, 0.80, 3, nb=9)
    nuee(s, bx, y2 + 4.2, AXE, 1.15, 5, nb=9)
    for k in range(20):                                # les rayons de la gloire
        t = math.tau * k / 20
        d = np.array([0.0, math.sin(t), math.cos(t)])
        l = 1.25 if k % 2 else 0.85
        s.tube([np.array([bx, y2 + 5.95, AXE]) + d * 0.2, np.array([bx, y2 + 5.95, AXE]) + d * l], [0.060, 0.012], 0xF4D06A, 4, OR, bouts=False)
    s.boule((bx, y2 + 5.95, AXE), (0.16, 0.38, 0.38), 0xF7DC86, 12, 8, OR)
    croix_fine(s, bx, y2 + 6.25, AXE, 1.15)
    for c, k in ((-1, 0.72), (1, 0.72)):
        ange(s, bx - 0.75, y2 + 3.15, AXE + c * 1.35, -math.pi / 2 - c * 0.5, k * 1.25, geste="porte")
    for k in range(24):                                # les glands du dais
        t = math.tau * k / 24
        s.tour(rond(2.60, y2 - 0.34, t), [(0.0, 0.0), (0.055, 0.02), (0.03, 0.20), (0.05, 0.25), (0.0, 0.33)], ROUGE, 6, VELOURS)


def stalles(s, xc=74.9, nb=5):
    """Les boiseries du chœur (années 1780), de part et d'autre : elles cachent des peintures bien plus vieilles qu'elles."""
    pas = 1.32
    long = nb * pas
    for z, v in ((12.72, 1), (27.28, -1)):
        with s.ici((xc, 0, z), 0.0 if v > 0 else math.pi):
            s.boite((0, 0.09, 0.35), (long + 0.3, 0.18, 1.7), fonce(SOMBRE, 0.15), style=BOIS)
            s.boite((0, 2.10, -0.52), (long + 0.1, 3.9, 0.12), SOMBRE, style=BOIS)
            for k in range(nb + 1):
                x = -long / 2 + pas * k
                s.extruder([(0.44, 0.18), (0.40, 0.55), (0.46, 0.92), (0.30, 1.10), (0.10, 1.12), (-0.30, 1.45), (-0.46, 1.45), (-0.46, 0.18)], (x + 0.04, 0, 0), (0, 0, 1), (0, 1, 0), -0.08, MOYEN, BOIS, dos=True, carte=False)
                s.boite((x, 2.75, -0.42), (0.20, 2.5, 0.10), MOYEN, style=BOIS, biseau=0.02)
                s.tour((x, 3.75, -0.36), [(0.05, 0.0), (0.13, 0.06), (0.15, 0.22), (0.0, 0.26)], OR_ANCIEN, 8, OR)
                if k < nb:
                    xc_ = x + pas / 2
                    s.boite((xc_, 0.62, -0.12), (pas - 0.10, 0.07, 0.58), CLAIR, style=BOIS)
                    s.coussin((xc_, 0.69, -0.10), (pas - 0.22, 0.09, 0.50), ROUGE, n=6.0, nu=10, nv=5)
                    with s.ici((xc_, 2.62, -0.45)):
                        panneau(s, 0, 0, pas - 0.34, 1.9, MOYEN, OR_ANCIEN, 0.025)
                        for c in (-1, 1):              # un trophée : deux rameaux et un livre
                            s.tube([(0.0, -0.55, 0.05), (c * 0.20, -0.20, 0.06), (c * 0.24, 0.25, 0.06), (c * 0.10, 0.60, 0.05)], 0.020, OR_ANCIEN, 4, OR)
                            for q in range(4):
                                feuille(s, (c * (0.12 + 0.04 * q), -0.32 + 0.24 * q, 0.06), (c, 0.6, 0.3), 0.20, 0.11, OR_ANCIEN, 0.3, haut=(0, 0, 1))
                        s.boite((0, 0.02, 0.06), (0.24, 0.32, 0.05), OR_ANCIEN, style=OR)
            s.extruder([(-0.55, 0.0), (0.06, 0.0), (0.26, 0.10), (0.30, 0.22), (0.30, 0.30), (-0.55, 0.30)], (-long / 2 - 0.05, 4.02, 0), (0, 0, 1), (0, 1, 0), -(long + 0.1), CLAIR, BOIS, dos=True, carte=False)
        s.solide((xc, 0.5, z + v * 0.15), (long + 0.2, 1.0, 1.3))
        s.solide((xc, 2.2, z - v * 0.5), (long + 0.2, 4.2, 0.3))


def cecile(s, x=91.0, z=AXE):
    """Sainte Cécile, patronne des musiciens, au fond du chœur : elle écoute, une petite harpe contre elle."""
    s.boite((x, 0.16, z), (1.9, 0.32, 1.9), 0xD8CCB4, style=DALLES, solide=True)
    s.tour((x, 0.32, z), [(0.62, 0.0), (0.60, 0.10), (0.46, 0.18), (0.44, 1.12), (0.56, 1.22), (0.58, 1.32), (0.0, 1.32)], ROUGE_M, 16, MARBRE)
    statue(s, x, z, -math.pi / 2, 1.05, 1.64, BLANC, "porte", None, "voile", MARBRE, solide=False)
    with s.ici((x, 1.64, z), -math.pi / 2):            # la harpe
        q = [(0.02, 0.92, 0.36), (0.30, 1.05, 0.40), (0.42, 1.48, 0.38), (0.30, 1.58, 0.36), (0.12, 1.50, 0.36), (0.02, 1.40, 0.36)]
        s.tube(q + q[:1], 0.028, BLANC, 6, MARBRE)
        for k in range(5):
            s.tube([(0.07 + 0.055 * k, 0.96 + 0.025 * k, 0.37), (0.09 + 0.060 * k, 1.47 + 0.012 * k, 0.37)], 0.005, BLANC, 3, MARBRE)
    s.colonne_solide(x, 0, z, 0.62, 3.4)


def dalle_du_roi(s, x=73.6, z=17.6):
    """Le roi René est là-dessous, dans le chœur : son tombeau a disparu, son caveau non. La dalle, elle, est inventée."""
    s.boite((x, 0.012, z), (2.3, 0.024, 1.05), 0x7C8494, style=MARBRE, biseau=0.006)
    s.moulure([(x - 1.05, 0.024, z + 0.42), (x + 1.05, 0.024, z + 0.42), (x + 1.05, 0.024, z - 0.42), (x - 1.05, 0.024, z - 0.42)], [(0.03, 0.0), (0.015, 0.008), (0.0, 0.0)], OR_ANCIEN, OR, 1.0, HAUT, True, carte=False)
    ecu(s, (x - 0.55, 0.026, z), (0, 0, 1), (1, 0, 0), 0.62)
    with s.ici((x + 0.35, 0.026, z), base=np.array([[0, 1, 0], [0, 0, 1], [1, 0, 0]], float)):       # une couronne gravée
        s.extruder([(-0.24, -0.12), (0.24, -0.12), (0.28, 0.16), (0.12, 0.02), (0.0, 0.22), (-0.12, 0.02), (-0.28, 0.16)], (0, 0, 0), (1, 0, 0), (0, 1, 0), 0.010, OR_ANCIEN, OR, carte=False)


# --- Le bras nord ----------------------------------------------------------------------------------------------------------

def autel_de_la_vierge(s, x=55.8, z=-3.6):
    """L'autel de marbre de 1736, contre le mur, sous la rose : colonnes, fronton, une Vierge dans sa niche."""
    with s.ici((x, 0, z)):
        s.boite((0, 0.10, 1.35), (6.6, 0.20, 2.9), 0xD8CCB4, style=DALLES, biseau=0.03, solide=True)
        s.boite((0, 0.28, 1.05), (5.4, 0.18, 2.1), 0xE4D8C4, style=DALLES, biseau=0.03, solide=True)
        # L'autel « tombeau », galbé, et son bas-relief.
        s.moulure([(1.5, 0.37, 1.05), (1.5, 0.37, 1.55), (-1.5, 0.37, 1.55), (-1.5, 0.37, 1.05)], [(-0.16, 0.0), (-0.14, 0.10), (0.04, 0.34), (0.08, 0.60), (-0.02, 0.84), (0.10, 0.94), (0.14, 1.02)], ROUGE_M, MARBRE, 1.0, carte=False)
        s.boite((0, 1.42, 1.05), (3.5, 0.10, 1.4), BLANC, style=MARBRE)
        s.tour((0, 0.86, 1.60), [(0.46, 0.0), (0.44, 0.05), (0.0, 0.06)], OR_ANCIEN, 18, OR, base=rot((1, 0, 0), math.pi / 2) @ np.diag([1.4, 1.0, 0.72]))
        for k in range(-2, 3):
            if k:
                chandelier(s, k * 0.62, 1.47, 0.72, 0.36, 5.0)
        s.boite((0, 1.86, 0.62), (0.80, 0.80, 0.60), OR_ANCIEN, style=OR)
        # Le retable : un fond de marbre, quatre colonnes, un fronton rompu.
        s.boite((0, 3.55, 0.12), (5.6, 5.2, 0.24), 0xD9CDBB, style=MARBRE, biseau=0.02)
        for c in (-1, 1):
            for a, p in ((1.35, 0.60), (2.30, 0.42)):
                s.boite((c * a, 1.45, p), (0.62, 1.9, 0.62), BLANC, style=MARBRE)
                s.tour((c * a, 2.40, p), [(0.29, 0.0), (0.29, 0.08), (0.22, 0.18), (0.20, 0.26), (0.205, 1.4), (0.17, 2.75)], ROUGE_M, 12, MARBRE)
                chapiteau(s, c * a, 5.10, p, 0.17, OR_ANCIEN, 0.50, 6, dore=True)
            s.tube([(c * 2.65, 6.32, 0.42), (c * 2.2, 6.95, 0.42), (c * 1.45, 7.30, 0.42), (c * 0.95, 7.12, 0.42), (c * 0.98, 6.84, 0.42)], [0.16, 0.17, 0.17, 0.15, 0.17], BLANC, 7, MARBRE)
            ange(s, c * 1.75, 7.18, 0.42, c * 0.25, 0.62, BLANC, style=MARBRE, geste="prie")
        s.boite((0, 5.72, 0.36), (5.7, 0.26, 1.00), BLANC, style=MARBRE)
        s.boite((0, 5.96, 0.36), (5.6, 0.22, 0.86), ROUGE_M, style=MARBRE)
        s.boite((0, 6.16, 0.38), (5.95, 0.18, 1.14), BLANC, style=MARBRE)
        s.tour((0, 6.95, 0.45), [(0.52, 0.0), (0.46, 0.08), (0.0, 0.10)], BLANC, 16, MARBRE, base=rot((1, 0, 0), math.pi / 2) @ np.diag([1.3, 1.0, 0.95]))
        nuee(s, 0, 7.75, 0.35, 0.60, 8, nb=6)
        arc = baie_contour(0, 2.55, 5.15, 1.25, 1)
        s.poly(arc, (0, 0, 0.25), (1, 0, 0), HAUT, 0x4C6A96, UNI, carte=False)
        s.tube([(a, b, 0.27) for a, b in arc[1:] + arc[:1]], 0.055, OR_ANCIEN, 6, OR)
        s.tour((0, 2.55, 0.55), [(0.42, 0.0), (0.40, 0.08), (0.30, 0.14), (0.30, 0.30), (0.0, 0.30)], BLANC, 12, MARBRE)
        statue(s, 0, 0.55, 0.0, 1.10, 2.85, BLANC, "porte", None, "voile", MARBRE, solide=False)
        with s.ici((0.17, 2.85 + 1.22, 0.55 + 0.30)):  # l'Enfant
            s.tour((0, 0, 0), [(0.0, 0.0), (0.13, 0.0), (0.10, 0.22), (0.05, 0.30)], BLANC, 8, MARBRE)
            s.boule((0, 0.38, 0), 0.085, BLANC, 8, 6, MARBRE)
        s.solide((0, 0.9, 1.0), (3.4, 1.8, 1.5))
        s.solide((0, 3.0, 0.35), (5.4, 6.0, 0.9))


def gisant(s, x=48.55, z=3.4):
    """Le tombeau d'un évêque (Raoul de Beaumont, mort en 1197, en a un dans ce bras) : il dort, les mains jointes, un chien aux pieds."""
    with s.ici((x, 0, z), math.pi / 2):
        s.boite((0, 0.12, 0), (2.9, 0.24, 1.25), PIERRE_BL, style=PIERRE, biseau=0.02)
        s.boite((0, 0.56, 0), (2.6, 0.66, 1.0), PIERRE_BL, style=PIERRE, biseau=0.0)
        s.boite((0, 0.95, 0), (2.85, 0.14, 1.2), clair(PIERRE_BL, 0.2), biseau=0.03)
        for k in range(5):
            arc = baie_contour(-1.04 + 0.52 * k, 0.28, 0.84, 0.40, 2)
            s.poly(arc, (0, 0, 0.505), (1, 0, 0), HAUT, fonce(PIERRE_BL, 0.25), UNI, carte=False)
            s.tube([(a, b, 0.515) for a, b in arc[1:] + arc[:1]], 0.022, clair(PIERRE_BL, 0.25), 5)
        # Couché sur le dos : la statue basculée.
        with s.ici((1.02, 1.04, 0), base=rot((0, 0, 1), math.pi / 2) @ rot((0, 1, 0), math.pi / 2) @ np.eye(3)):
            statue(s, 0, 0, 0.0, 1.02, 0.0, clair(PIERRE_BL, 0.12), "prie", None, "mitre", solide=False)
        s.coussin((-0.78, 1.10, 0), (0.42, 0.16, 0.56), clair(PIERRE_BL, 0.2), n=4.0, nu=10, nv=6, style=UNI)
        s.boule((1.22, 1.16, 0), (0.14, 0.13, 0.20), PIERRE_BL, 8, 6)
        s.boule((1.20, 1.24, 0.20), (0.085, 0.08, 0.09), PIERRE_BL, 8, 6)
        for c in (-1, 1):
            s.boule((1.20 + 0.06 * c, 1.31, 0.18), (0.022, 0.05, 0.03), fonce(PIERRE_BL, 0.1), 5, 4)
        s.solide((0, 0.55, 0), (2.9, 1.1, 1.25))


def regie(s, x=51.6, z=5.4, angle=-2.618):
    """La régie de Sœur Octave : une table à nappe d'autel, deux platines, une console, des disques, deux enceintes à dentelle."""
    with s.ici((x, 0, z), angle):
        s.boite((0, 0.86, 0), (2.2, 0.05, 0.80), MOYEN, style=BOIS)
        for c in (-1, 1):
            s.boite((c * 0.95, 0.42, 0), (0.06, 0.84, 0.66), SOMBRE, style=BOIS)
        s.nappe(lambda t, k: np.array([-1.12 + 2.24 * t, 0.885 - 0.62 * k, -0.415 - 0.02 * math.sin(t * 40) * k]), 30, 2, 0xFBF7EC, TISSU, carte=False)
        s.rect((-1.12, 0.888, 0.42), (2.24, 0, 0), (0, 0, -0.84), 0xFBF7EC, TISSU, carte=False)
        for k in range(24):                            # la dentelle
            s.poly([(-0.045, 0.0), (0.0, -0.09), (0.045, 0.0)], (1.07 - 0.093 * k, 0.268, -0.425), (-1, 0, 0), HAUT, 0xF3ECD8, UNI, carte=False)
        for c in (-1, 1):                              # les platines
            s.boite((c * 0.68, 0.93, 0.02), (0.56, 0.09, 0.46), 0x2C2E3A, style=METAL)
            s.tour((c * 0.68 - 0.05, 0.975, 0.02), [(0.195, 0.0), (0.195, 0.012), (0.0, 0.013)], 0x17171F, 20, METAL)
            s.tour((c * 0.68 - 0.05, 0.988, 0.02), [(0.070, 0.0), (0.0, 0.002)][::-1], (0xC8483E, 0xE0B040)[c > 0], 14)
            s.tube([(c * 0.68 + 0.20, 0.99, -0.14), (c * 0.68 + 0.19, 1.02, 0.04), (c * 0.68 + 0.06, 1.00, 0.10)], 0.010, 0xD8DCE4, 5, METAL)
        s.boite((0, 0.95, 0.02), (0.44, 0.12, 0.46), 0x3C4054, style=METAL)
        for k in range(12):
            s.tour((-0.15 + 0.10 * (k % 4), 1.01, -0.10 + 0.10 * (k // 4)), [(0.022, 0.0), (0.018, 0.035), (0.0, 0.036)], (0xE4566A, 0xF0C24C, 0x6FC3B2, 0xF4EEE2)[k % 4], 7)
        with s.ici((-1.55, 0, 0.35), 0.2):             # la caisse de disques
            s.boite((0, 0.20, 0), (0.44, 0.40, 0.40), CLAIR, style=BOIS, sans="Y")
            for k in range(11):
                s.boite((0, 0.31, -0.15 + 0.030 * k), (0.36, 0.36, 0.018), (0xC8483E, 0x3E6CA8, 0xF0C24C, 0x5C8A5A, 0xF4EEE2, 0x7A4A8C)[k % 6], base=rot((1, 0, 0), -0.10), biseau=0.0)
        for c in (-1, 1):                              # les enceintes, un napperon dessus
            with s.ici((c * 1.75, 0, -0.42 if c < 0 else -0.30), -c * 0.25):
                s.boite((0, 0.62, 0), (0.56, 1.24, 0.46), 0x2A2C38, style=BOIS, biseau=0.02)
                for y, r in ((0.40, 0.21), (0.88, 0.13)):
                    s.tour((0, y, -0.232), [(r, 0.0), (r * 0.94, 0.03), (r * 0.80, 0.012), (r * 0.30, -0.02), (0.0, 0.012)], 0x50546A, 14, METAL, base=rot((1, 0, 0), -math.pi / 2))
                s.tour((0, 1.245, 0), [(0.0, 0.004), (0.22, 0.004)][::-1], 0xFBF7EC, 12, TISSU)
                pot_fleuri(s, 0, 1.25, 0, "marguerite", 0xFBF6EC, 0.8, graine=3 + c) if c > 0 else s.boule((0, 1.37, 0), (0.12, 0.13, 0.12), 0xD8DCE4, 10, 7, METAL)
        s.solide((0, 0.6, 0), (2.3, 1.2, 0.9))
        for c in (-1, 1):
            s.solide((c * 1.75, 0.6, -0.36), (0.6, 1.3, 0.5), -c * 0.25)


def petit_orgue(s, x=55.8, z=2.6):
    """L'orgue de la quête : un positif à roulettes. À gauche des tuyaux de bois gothiques, au milieu une tourelle d'étain, à droite
    des tuyaux de chantier. Il regarde vers la croisée ; les trois touches de lumière sont posées par le jeu (scripts/orgue.gd)."""
    with s.ici((x, 0, z)):
        # Le bas : un coffre, quatre roulettes, une cale.
        s.boite((0, 0.62, 0), (3.0, 0.92, 1.10), SOMBRE, style=BOIS, biseau=0.02)
        s.boite((0, 0.14, 0), (3.12, 0.12, 1.22), MOYEN, style=BOIS, biseau=0.02)
        s.boite((0, 1.10, 0.04), (3.16, 0.10, 1.26), CLAIR, style=BOIS, biseau=0.02)
        for a in (-1.35, 1.35):
            for b in (-0.45, 0.45):
                s.tour((a - 0.03, 0.08, b), [(0.0, 0.0), (0.08, 0.0), (0.08, 0.06), (0.0, 0.06)], 0x2A2C38, 10, METAL, base=rot((0, 0, 1), -math.pi / 2))
        with s.ici((0, 0, 0.55)):
            for k, c in enumerate((-1.0, 0.0, 1.0)):
                panneau(s, c, 0.62, 0.86, 0.66, MOYEN, OR_ANCIEN, 0.02)
            q = (0, 0, 1)
            pts = []                                    # l'étoile, la fiole, la couronne : les trois époques
            for k in range(16):
                t, r = math.pi / 2 + math.tau * k / 16, 0.24 if k % 2 == 0 else 0.10
                pts.append((r * math.cos(t), r * math.sin(t)))
            s.extruder(pts, (-1.0, 0.62, 0.025), (1, 0, 0), HAUT, 0.025, 0xF2C24C, OR, carte=False)
            s.extruder([(-0.13, -0.24), (0.13, -0.24), (0.17, -0.10), (0.06, 0.08), (0.05, 0.22), (0.09, 0.26), (-0.09, 0.26), (-0.05, 0.22), (-0.06, 0.08), (-0.17, -0.10)], (0.0, 0.62, 0.025), (1, 0, 0), HAUT, 0.025, 0xF2C24C, OR, carte=False)
            s.extruder([(-0.24, -0.18), (0.24, -0.18), (0.28, 0.18), (0.13, 0.0), (0.0, 0.24), (-0.13, 0.0), (-0.28, 0.18)], (1.0, 0.62, 0.025), (1, 0, 0), HAUT, 0.025, 0xF2C24C, OR, carte=False)
        # Le clavier, et le pupitre où brillent les touches.
        s.boite((0, 1.06, 0.78), (2.5, 0.10, 0.46), CLAIR, style=BOIS, biseau=0.02)
        nb = 28
        for k in range(nb):
            s.boite((-1.13 + 2.26 * (k + 0.5) / nb, 1.125, 0.86), (2.26 / nb - 0.006, 0.030, 0.26), 0xFBF6EA, biseau=0.0, sans="yz")
            if k % 7 in (0, 1, 3, 4, 5):
                s.boite((-1.13 + 2.26 * (k + 1) / nb, 1.145, 0.80), (0.036, 0.030, 0.15), 0x2A2026, biseau=0.0, sans="yz")
        for c in (-1, 1):
            s.boite((c * 1.21, 1.14, 0.80), (0.12, 0.14, 0.46), SOMBRE, style=BOIS)
        with s.ici((0, 1.44, 0.50), base=rot((1, 0, 0), -0.45)):
            s.boite((0, 0, 0), (2.9, 0.62, 0.08), SOMBRE, style=BOIS, biseau=0.02)
            for c in (-1.0, 0.0, 1.0):                 # le logement de chaque touche
                s.tour((c, 0, 0.04), [(0.27, 0.0), (0.26, 0.035), (0.22, 0.040), (0.21, 0.005), (0.0, 0.004)], OR_ANCIEN, 20, OR, base=rot((1, 0, 0), math.pi / 2))
        s.boite((-0.5, 0.85, 1.018), (0.47, 0.27, 0.010), 0xFBF3DE, base=rot((0, 0, 1), 0.04), biseau=0.0)            # le mot d'Octave
        s.ecriteau("NE PAS TOUCHER\naux touches qui brillent.\nMerci. Sr O.", (-0.5, 0.85, 1.026), 0.0, 8, 0x3A2A40)
        # Trois familles de tuyaux.
        s.boite((0, 1.90, -0.18), (2.9, 1.5, 0.60), fonce(SOMBRE, 0.15), style=BOIS, biseau=0.0, sans="Y")
        for k in range(5):                             # le bois, carré, sous un gâble
            h = 1.45 + 0.24 * (2 - abs(k - 2))
            s.boite((-1.0 + 0.17 * (k - 2), 1.75 + h / 2, 0.20), (0.14, h, 0.14), (0x9A6A40, 0xA87848)[k % 2], style=BOIS, biseau=0.01)
            s.boite((-1.0 + 0.17 * (k - 2), 2.02, 0.274), (0.09, 0.07, 0.01), 0x24242C, biseau=0.0)
        s.extruder([(-0.56, 0.0), (0.56, 0.0), (0.0, 1.05)], (-1.0, 3.30, 0.06), (1, 0, 0), HAUT, 0.06, MOYEN, BOIS, dos=True, carte=False)
        for c in (-0.52, 0.52):
            pinacle(s, -1.0 + c, 1.75, 0.22, 2.3, 0.06, CLAIR)
        for k in range(5):
            t = math.pi * (k + 0.5) / 5
            tuyau(s, 0.42 * math.cos(t), 1.75, 0.10 + 0.36 * math.sin(t), 2.05, 0.115, t)
        s.tour((0, 3.74, 0.08), [(0.46, 0.0), (0.56, 0.05), (0.62, 0.18), (0.62, 0.26), (0.40, 0.34), (0.26, 0.60), (0.0, 0.66)], CLAIR, 14, BOIS)
        s.boule((0, 4.46, 0.08), 0.11, OR_ANCIEN, 10, 7, OR)
        for k, (h, coul) in enumerate(((1.55, 0xE8833A), (1.95, 0xB9BEC6), (1.75, 0xE8833A), (2.20, 0xB9BEC6), (1.35, 0xE8833A))):       # le plastique
            a = 0.66 + 0.17 * k
            s.tube([(a, 1.75, 0.20), (a, 1.75 + h - 0.10, 0.20), (a, 1.75 + h, 0.24), (a, 1.75 + h + 0.02, 0.36)], 0.070, coul, 9, UNI)
            s.tour((a, 1.75 + h * 0.55, 0.20), [(0.072, 0.0), (0.082, 0.01), (0.082, 0.07), (0.072, 0.08)], fonce(coul, 0.15), 9)
        s.boite((1.0, 2.62, 0.285), (0.92, 0.09, 0.012), 0xD8D2C0, base=rot((0, 0, 1), 0.05), biseau=0.0)      # du ruban adhésif
        s.boite((1.0, 2.55, 0.288), (0.92, 0.07, 0.012), 0xF0C24C, base=rot((0, 0, 1), -0.07), biseau=0.0)
        # Le tabouret.
        s.boite((0.0, 0.52, 1.62), (1.10, 0.07, 0.36), CLAIR, style=BOIS)
        for a in (-0.46, 0.46):
            s.boite((a, 0.25, 1.62), (0.07, 0.50, 0.30), SOMBRE, style=BOIS)
        s.solide((0, 1.0, 0.0), (3.1, 2.0, 1.2))
        s.solide((0, 0.6, 0.85), (2.6, 1.2, 0.5))
        s.solide((0.0, 0.28, 1.62), (1.1, 0.56, 0.36))


# --- Le bras sud -----------------------------------------------------------------------------------------------------------

def escalier_gothique(s, x=47.7, z0=32.2):
    """L'escalier de 1846, d'une seule volée contre le mur ouest : il monte à la bibliothèque du cloître."""
    nb, h, p, l = 17, 0.235, 0.33, 1.35
    pi = PIERRE_BL
    with s.ici((x, 0, z0), -math.pi / 2):              # x local : le long du mur, vers le sud ; z local : vers le bras
        pass
    m = np.stack([np.array([0, 0, 1.0]), HAUT, np.array([-1.0, 0, 0])], 1)
    with s.ici((x + l, 0, z0), base=m):                # x local vers le sud, z local vers l'ouest (le mur)
        for k in range(nb):
            s.rect((p * k, h * k, 0.0), (0, h, 0), (0, 0, l), pi, PIERRE, carte=False)
            s.rect((p * k, h * (k + 1), l), (p, 0, 0), (0, 0, -l), clair(pi, 0.15), DALLES, carte=False)
        long, haut_ = p * nb, h * nb
        s.rect((long, haut_, l), (1.9, 0, 0), (0, 0, -l), clair(pi, 0.15), DALLES)
        s.rect((long + 1.9, 0, 0), (0, 0, l), (0, haut_, 0), pi, PIERRE)
        # Le flanc, percé de trois arcs, et sa balustrade ajourée.
        flanc = [(0.0, 0.0)]
        for c, r, n, t in ((2.75, 0.55, 0.55, 1.35), (4.35, 0.70, 0.9, 2.15), (6.35, 0.85, 1.5, 3.05)):
            flanc += [(c - r, 0.0), (c - r, n)] + [(c - r * math.cos(q), n + (t - n) * math.sin(q)) for q in np.linspace(0, math.pi, 9)[1:-1]] + [(c + r, n), (c + r, 0.0)]
        flanc += [(long + 1.9, 0.0), (long + 1.9, haut_), (long, haut_), (0.0, 0.10)]
        s.poly([(-a, b) for a, b in flanc[::-1]], (0, 0, 0), (-1, 0, 0), HAUT, pi, PIERRE)
        for c, r, n, t in ((2.75, 0.55, 0.55, 1.35), (4.35, 0.70, 0.9, 2.15), (6.35, 0.85, 1.5, 3.05)):
            tour_ = [(c - r, 0.0), (c - r, n)] + [(c - r * math.cos(q), n + (t - n) * math.sin(q)) for q in np.linspace(0, math.pi, 9)[1:-1]] + [(c + r, n), (c + r, 0.0)]
            s.tube([(a, b, -0.03) for a, b in tour_], 0.07, clair(pi, 0.2), 6, bouts=False)
            s.poly([(-a, b) for a, b in tour_[::-1]], (0, 0, 0.30), (-1, 0, 0), HAUT, fonce(pi, 0.30), PIERRE)
        y = lambda a: haut_ * min(1.0, max(0.0, a / long))
        for a0, a1, nn in ((0.0, long, 13), (long, long + 1.9, 4)):
            for d, r in ((0.12, 0.05), (1.05, 0.07)):
                s.tube([(a0, y(a0) + d, 0.06), (a1, y(a1) + d, 0.06)], r, clair(pi, 0.15), 6, bouts=False)
            for k in range(nn + 1):
                a = a0 + (a1 - a0) * k / nn
                s.tube([(a, y(a) + 0.12, 0.06), (a, y(a) + 1.05, 0.06)], 0.035, clair(pi, 0.15), 5, bouts=False)
                if k < nn:                              # un trèfle entre deux barreaux
                    w = (a1 - a0) / nn
                    c = a + w / 2
                    s.tube([(a, y(a) + 0.62, 0.06), (c, y(c) + 0.88, 0.06), (a + w, y(a + w) + 0.62, 0.06)], 0.024, clair(pi, 0.2), 4, bouts=False)
                    s.tube([(c + 0.10 * math.cos(q), y(c) + 0.40 + 0.10 * math.sin(q), 0.06) for q in np.linspace(0, math.tau, 9)[:-1]], 0.020, clair(pi, 0.2), 4, ferme=True)
        for a in (0.0, long, long + 1.9):
            pinacle(s, a, y(a), 0.06, 1.9, 0.12, clair(pi, 0.18), UNI)
        # En haut, la porte de la bibliothèque, dans le mur.
        with s.ici((long + 0.95, haut_, l - 0.02), base=np.diag([-1.0, 1.0, -1.0])):
            arc = baie_contour(0, 0.0, 2.45, 1.10, 2)
            s.poly(arc, (0, 0, 0.0), (1, 0, 0), HAUT, 0x5E3A26, BOIS)
            s.tube([(a, b, 0.05) for a, b in arc[1:] + arc[:1]], 0.09, clair(pi, 0.2), 6)
            for v in (0.7, 1.7):
                s.boite((0, v, 0.02), (0.96, 0.05, 0.02), 0x33343E, style=METAL, biseau=0.0)
            s.boule((0.38, 1.05, 0.05), 0.045, OR_ANCIEN, 8, 6, OR)
            s.extruder([(-0.86, 0.0), (0.86, 0.0), (0.0, 1.5)], (0, 2.55, -0.02), (1, 0, 0), HAUT, 0.10, clair(pi, 0.1), UNI, carte=False)
            pinacle(s, 0, 3.95, 0.05, 1.1, 0.09, clair(pi, 0.2), UNI)
            s.ecriteau("BIBLIOTHÈQUE\nCHUT", (0, 1.38, 0.035), 0.0, 22, 0xF0D890)
        s.rampe((0.0, 0.0, l / 2), (long, haut_, l / 2), l - 0.1)
        s.solide((long + 0.95, haut_ / 2, l / 2), (1.9, haut_, l))
        s.solide((long / 2, haut_ * 0.75, 0.05), (0.1, 0.1, 0.05))
        for k in range(6):                              # le garde-corps : on ne tombe pas par mégarde
            a = long * (k + 0.5) / 6
            s.solide((a, y(a) + 0.4, 0.04), (long / 6 + 0.05, 1.7, 0.10))
        s.solide((long + 0.95, haut_ + 0.6, 0.04), (1.9, 1.2, 0.10))
        s.solide((long + 1.9, haut_ + 0.6, l / 2), (0.10, 1.2, l))


def brulier(s, x, z, angle=0.0):
    """Un porte-cierges à trois gradins, et ceux qui ont une faveur à demander."""
    with s.ici((x, 0, z), angle):
        for k in range(3):
            s.boite((0, 0.72 + 0.16 * k, 0.24 - 0.24 * k), (1.6, 0.035, 0.24), 0x33343E, style=METAL)
            for q in range(8):
                h = 0.10 + 0.16 * alea(q * 7 + k * 31 + 2)
                if alea(q * 13 + k * 17) > 0.16:
                    bougie(s, -0.70 + 0.20 * q, 0.74 + 0.16 * k, 0.24 - 0.24 * k, h, 0.016, 2.0, lumiere=False)
        for a in (-0.74, 0.74):
            s.tube([(a, 0.0, 0.30), (a, 0.72, 0.24), (a, 1.05, -0.24), (a, 0.0, -0.34)], 0.020, 0x33343E, 5, METAL)
        s.boite((0.0, 0.40, 0.10), (0.34, 0.30, 0.20), 0xC8483E, style=METAL)
        s.lampe((0, 1.45, 0.0), 26.0, 0xFFB45E, 0.30, perso=0.45, portee=6.0)
        s.solide((0, 0.6, 0), (1.7, 1.2, 0.8))


def bras_sud(s):
    """Quelques bancs tournés vers la croisée, et trois tapisseries inventées sous la rose."""
    with s.ici((0, 0, 0), base=np.array([[0, 0, -1.0], [0, 1.0, 0], [1.0, 0, 0]])):      # x local vers le sud, z local vers l'ouest
        for k in range(4):
            for c in (-54.0, -59.2):
                with s.ici((37.2 + 1.3 * k, 0, c), base=np.diag([-1.0, 1.0, -1.0])):
                    banc(s, 0.0, 0.0, 4.2)
    with repere_mur(s, (63.9, 44.2), (47.7, 44.2)):
        for m, g in ((4.35, 12), (11.85, 45)):
            tenture_murale(s, (m - 2.9, 0.36), (m + 2.9, 0.36), 2.3, 5.1, g, 2, 0.03)


def confessionnal(s, x=62.95, z=36.0):
    """Une armoire à secrets, trois places, contre le mur est."""
    with s.ici((x, 0, z), -math.pi / 2):
        s.boite((0, 0.08, 0), (3.5, 0.16, 1.4), SOMBRE, style=BOIS)
        s.boite((0, 1.55, -0.50), (3.3, 2.8, 0.10), SOMBRE, style=BOIS)
        for c in (-1.6, -0.55, 0.55, 1.6):
            s.boite((c, 1.55, 0.0), (0.12, 2.8, 1.1), MOYEN, style=BOIS)
        s.boite((0, 3.02, 0.0), (3.6, 0.20, 1.35), CLAIR, style=BOIS, biseau=0.04)
        s.extruder([(-1.1, 0.0), (1.1, 0.0), (0.0, 0.95)], (0, 3.12, 0.40), (1, 0, 0), HAUT, 0.10, MOYEN, BOIS, dos=True, carte=False)
        s.boule((0, 3.45, 0.52), 0.13, OR_ANCIEN, 9, 7, OR)
        for c in (-1.075, 1.075):
            rideau(s, (c - 0.46, 0.50), (c + 0.46, 0.50), 0.30, 2.70, 0x6E2A5A, 6, 0.045, nv=6)
        s.boite((0, 0.72, 0.42), (0.98, 1.1, 0.05), MOYEN, style=BOIS)
        s.boite((0, 2.35, 0.42), (0.98, 0.9, 0.05), MOYEN, style=BOIS)
        s.boite((0, 1.60, 0.30), (0.98, 0.66, 0.02), 0x1E1A24, biseau=0.0)
        s.boite((0.05, 1.12, 0.46), (0.52, 0.26, 0.012), 0xF6EFDC, base=rot((0, 0, 1), 0.06), biseau=0.0)
        s.ecriteau("PARTI PÉCHER\nretour vêpres", (0.05, 1.12, 0.470), 0.0, 13, 0x3A2A40)
        s.solide((0, 1.5, 0), (3.4, 3.0, 1.2))


# --- Tout ranger -----------------------------------------------------------------------------------------------------------

def lumieres(s):
    for x in (7.95, 23.85, 39.75):
        couronne_de_lumiere(s, x, 8.6, AXE, 26.4, 1.75, 14, 10.0)
    couronne_de_lumiere(s, 55.8, 9.2, AXE, 26.4, 1.95, 16, 11.0)
    for x in (7.95, 23.85, 39.75):                     # les lampes cachées sur la coursière, qui éclairent les voûtes
        for z in (NORD - 0.4, SUD + 0.4):
            s.lampe((x, 10.6, z), 90.0, 0xFFC27A, 0.4)
    for z in (4.0, 36.0):
        s.lampe((55.8, 11.2, z), 160.0, 0xFFC27A, 0.5)
    s.lampe((85.0, 10.8, AXE), 150.0, 0xFFC27A, 0.5)
    s.lampe((1.2, 9.6, AXE), 30.0, 0xFFC27A, 0.3)
    for z in (15.9, 24.1):                             # sous la tribune, pour les atlantes
        s.lampe((7.4, 3.2, z), 34.0, 0xFFC27A, 0.3)
    for x, z, f, p in ((5, 20, 0.22, 10), (16, 20, 0.25, 11), (28, 20, 0.25, 11), (40, 20, 0.25, 11), (51, 20, 0.25, 11), (57, 10, 0.25, 11), (55.8, 33, 0.25, 11), (66, 14, 0.22, 9), (66, 26, 0.22, 9), (76, 20, 0.25, 11), (87, 20, 0.22, 10)):
        s.fiche.setdefault("lampes", []).append([x, 4.0, z, f, float(p), "ffe2b4", LAMPES])


def cartels(s):
    """Tout ce qui est écrit ici est vérifié (SOURCES.md, section v58)."""
    ouest, est, nord, sud = -math.pi / 2, math.pi / 2, math.pi, 0.0        # d'où l'on lit
    for x, z, a, titre, texte in (
            (8.6, 18.6, ouest, "La nef", "Seize mètres de large, pas un pilier.\nSes voûtes bombées montent trois mètres\nplus haut que les arcs qui les portent."),
            (8.6, 21.2, est, "Le grand orgue", "Quatre atlantes le portent depuis 1742.\nAvant lui : la foudre en 1451, le feu en\n1533, le feu en 1617. Il insiste."),
            (9.6, 13.0, sud, "L'Enfance du Christ, vers 1170", "Le plus vieux vitrail de la maison.\nUn chantre l'a offert. Un chantre, c'est\nl'homme qui donne la note aux autres."),
            (23.0, 27.3, est, "Le roi René et sa mère, vers 1957", "Jacques Le Chevallier peint le roi chez\nles pauvres. Les bombes de 1944 avaient\ncassé les vitres d'avant."),
            (35.2, 13.0, est, "La chaire, 1855", "L'abbé Choyer l'a montrée au Salon de\nParis avant de l'installer ici. On y\nmonte pour parler de haut."),
            (52.4, 10.4, sud, "La rose nord, vers 1451", "André Robin y a mis les quinze signes de\nla fin du monde. Il a commencé juste\naprès un incendie. On le comprend."),
            (59.7, 1.2, sud, "L'autel de la Vierge, 1736", "Dessiné par Servandoni, sculpté par\nSurugue. La Vierge vient de l'église\nToussaint : elle a déménagé."),
            (61.2, 16.9, est, "La chaise de l'évêque", "En latin, elle se dit « cathedra ».\nPas de chaise, pas de cathédrale."),
            (54.2, 29.4, nord, "La rose sud, vers 1452", "Des rois musiciens autour du Christ,\nchacun avec son instrument et sa fiole.\nLe zodiaque tient la section rythmique."),
            (49.9, 31.2, sud, "L'escalier de la bibliothèque", "Il a l'air du Moyen Âge : il est de 1846.\nLa bibliothèque des chanoines, elle, est\nvraiment vieille : 1467."),
            (63.9, 24.9, ouest, "Le grand autel, 1758", "Denis Gervais a tout osé : six colonnes\nde marbre rouge, chacune d'un seul bloc,\net de l'or jusqu'aux nuages."),
            (72.3, 14.6, sud, "Les boiseries, vers 1780", "Derrière, on a retrouvé des peintures du\nXIIIe siècle : la vie de saint Maurille.\nLe bois les avait gardées au frais."),
            (73.6, 18.7, nord, "Le roi René", "Enterré dans ce chœur en 1481. Son\ntombeau a disparu à la Révolution.\nSon caveau, lui, n'a pas bougé."),
            (88.9, 21.7, ouest, "Sainte Cécile, 1837", "David d'Angers l'a donnée en 1838.\nElle est la patronne des musiciens :\nsoyez poli avec l'orgue.")):
        cartel(s, x, z, a, titre, texte)


def meubler(s):
    grand_orgue(s)
    benitiers(s)
    bancs(s)
    chaire(s)
    croisee(s)
    baldaquin(s)
    stalles(s)
    cecile(s)
    dalle_du_roi(s)
    autel_de_la_vierge(s)
    gisant(s)
    petit_orgue(s)
    regie(s)
    escalier_gothique(s)
    bras_sud(s)
    brulier(s, 62.6, 32.2, -math.pi / 2)
    confessionnal(s)
    cartels(s)
    lumieres(s)
