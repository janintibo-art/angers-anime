"""Les objets des vitrines, dessinés par programme : posés sur (0, 0), en mètres, à l'aplat et au trait (crayon.py).

Chaque fonction reçoit le crayon `c` et des couleurs ; elle s'appelle dans `with c.a(x, y, échelle, angle):`.
"""
import math

from crayon import FIN, TRAIT, clair, sombre
from shapely.geometry import Point, Polygon, box
from shapely.ops import unary_union

BOIS, BOIS2, OSIER, ZINC, FER, VERRE = 0xB07A48, 0x8A5A34, 0xC99A5C, 0xA9B4BC, 0x4A4E5C, 0xBFE0E6
BLANC, CREME, NOIR, OR, ROUGE, BLEU, VERT, JAUNE, ROSE, ORANGE, VIOLET, PEAU, GRIS = (
    0xFBF8F0, 0xF3E6C8, 0x2B2933, 0xE4B23C, 0xD0392F, 0x3A6FB5, 0x4C9A58, 0xF3CB45, 0xF09CB0, 0xEE8B34, 0x8456A8, 0xF2C7A5, 0x8D929C)
VIVES = [ROUGE, BLEU, JAUNE, VERT, ORANGE, VIOLET, 0x3FA7A6, ROSE]
SAGES = [0x9C3B3B, 0x2F4F7A, 0x3E6B52, 0xC79A46, 0x6A4A72, 0xD8CDB4, 0x7A4B32]


def cercle(n, rx, ry=None, a0=0.0, a1=360.0):
    ry = rx if ry is None else ry
    return [(rx * math.cos(math.radians(a0 + (a1 - a0) * k / n)), ry * math.sin(math.radians(a0 + (a1 - a0) * k / n))) for k in range(n + 1)]


def lisse(pts, fois=2):
    """Une ligne brisée, arrondie (coins coupés de Chaikin)."""
    for _ in range(fois):
        pts = [pts[0]] + [q for a, b in zip(pts, pts[1:]) for q in ((a[0] * 0.75 + b[0] * 0.25, a[1] * 0.75 + b[1] * 0.25), (a[0] * 0.25 + b[0] * 0.75, a[1] * 0.25 + b[1] * 0.75))] + [pts[-1]]
    return pts


# ---------------------------------------------------------------- Présentoirs ----

def tablette(c, x0, x1, y, col=BOIS, e=0.045):
    c.rect((x0 + x1) / 2, y - e, x1 - x0, e, col)


def gradin(c, x, l, h, col=CREME, marches=1, haut=None):
    """Des marches couvertes de tissu."""
    haut = haut or h
    for k in range(marches):
        c.rect(x, 0, l, h + haut * (marches - 1 - k), col if k % 2 == 0 else sombre(col, 0.08))


def prix(c, x, y, l=0.13, col=BLANC):
    c.rect(x, y, l, l * 0.62, col, t=FIN)
    c.trait([(x - l * 0.3, y + l * 0.34), (x + l * 0.3, y + l * 0.34)])


def affiche(c, x, y, l, h, col, bord=BLANC):
    c.rect(x, y, l, h, bord)
    c.rect(x, y + l * 0.05, l * 0.90, h - l * 0.10, col, t=FIN)


def cadre(c, x, y, l, h, dedans, col=OR, e=0.05):
    c.rect(x, y, l, h, col)
    c.rect(x, y + e, l - 2 * e, h - 2 * e, dedans)


def corde(c, x, y, haut=1.72):
    c.trait([(x, y), (x, haut)])


def panier(c, l=0.4, h=0.24, col=OSIER):
    c.poly([(-l * 0.42, 0), (l * 0.42, 0), (l * 0.5, h), (-l * 0.5, h)], col)
    for k in range(1, 3):
        c.trait([(-l * (0.42 + 0.08 * k / 3), h * k / 3), (l * (0.42 + 0.08 * k / 3), h * k / 3)])
    for k in range(-3, 4):
        c.trait([(k * l * 0.12, 0.01), (k * l * 0.14, h - 0.01)], 0.009)


def cageot(c, l=0.46, h=0.17, col=0xD6A868):
    c.rect(0, 0, l, h, col)
    c.trait([(-l / 2, h * 0.5), (l / 2, h * 0.5)])
    for s in (-1, 1):
        c.rect(s * l * 0.44, 0, 0.035, h, sombre(col, 0.15), t=FIN)


def carton(c, l=0.36, h=0.28, col=0xC79A63):
    c.rect(0, 0, l, h, col)
    c.rect(0, 0, 0.05, h, clair(col, 0.4), t=0)
    c.trait([(-l / 2, h * 0.82), (l / 2, h * 0.82)])


def caisse_bois(c, l=0.5, h=0.32, col=BOIS):
    c.rect(0, 0, l, h, col)
    for k in (1, 2):
        c.trait([(-l / 2, h * k / 3), (l / 2, h * k / 3)])
    for s in (-1, 1):
        c.rect(s * (l / 2 - 0.03), 0, 0.05, h, clair(col, 0.15), t=FIN)


def plante(c, h=0.5, col=0x4C8F50, pot=0xC0603C):
    for k, (a, l) in enumerate(((-62, 0.75), (58, 0.8), (-32, 0.95), (30, 1.0), (0, 1.05), (-85, 0.5), (82, 0.55))):
        with c.a(0, h * 0.34, 1.0, a):
            c.poly([(0, 0), (-0.07 * h * 2, h * l * 0.38), (0, h * l * 0.70), (0.07 * h * 2, h * l * 0.38)], col if k % 2 else clair(col, 0.18), rond=0.02)
    c.poly([(-h * 0.17, 0), (h * 0.17, 0), (h * 0.23, h * 0.36), (-h * 0.23, h * 0.36)], pot)


def guirlande(c, x0, x1, y, cols=VIVES, fanion=0.13, pas=0.24, creux=0.10):
    n = max(int((x1 - x0) / pas), 1)
    pts = [(x0 + (x1 - x0) * k / n, y - creux * math.sin(math.pi * k / n)) for k in range(n + 1)]
    c.trait(pts)
    for k in range(n):
        x, z = (pts[k][0] + pts[k + 1][0]) / 2, (pts[k][1] + pts[k + 1][1]) / 2
        c.poly([(x - fanion * 0.45, z), (x + fanion * 0.45, z), (x, z - fanion)], cols[k % len(cols)])


def nappe(c, x, l, h, col=ROUGE, carreaux=True):
    c.rect(x, 0, l, h, BLANC if carreaux else col)
    if carreaux:
        n = int(l / 0.12)
        for i in range(n):
            for j in range(int(h / 0.12)):
                if (i + j) % 2:
                    c.rect(x - l / 2 + (i + 0.5) * l / n, h - (j + 1) * 0.12, l / n, 0.12, col, t=0)
    c.rect(x, h - 0.012, l + 0.06, 0.03, BLANC if carreaux else clair(col, 0.2))


# ------------------------------------------------------------------- À manger ----

PAIN, CROUTE = 0xE0A254, 0xB96F2C


def baguette(c, l=0.66, e=0.075):
    c.fil([(0, 0), (0, l)], e, PAIN)
    for k in range(4):
        y = l * (k + 0.7) / 4.4
        c.trait([(-e * 0.3, y - 0.03), (e * 0.3, y + 0.03)], 0.016)


def miche(c, r=0.18):
    c.poly([(x, max(y, 0)) for x, y in cercle(28, r, r * 0.78, -8, 188)], PAIN, rond=0.03)
    for k in (-1, 0, 1):
        c.trait([(k * r * 0.45 - r * 0.12, r * 0.30), (k * r * 0.45 + r * 0.12, r * 0.62)], 0.017)


def croissant(c, r=0.11):
    haut = cercle(12, r, r * 0.8, 0, 180)
    bas = cercle(12, r * 0.52, r * 0.30, 180, 0)
    c.poly([(x, y + 0.01) for x, y in haut + bas], PAIN, rond=0.01)
    for a in (55, 90, 125):
        x, y = math.cos(math.radians(a)), math.sin(math.radians(a))
        c.trait([(x * r * 0.55, y * r * 0.35 + 0.01), (x * r * 0.95, y * r * 0.76 + 0.01)])


def brioche(c, r=0.09):
    c.poly([(-r * 0.62, 0), (r * 0.62, 0), (r, r * 0.8), (-r, r * 0.8)], CROUTE)
    c.ell(0, r * 0.95, r * 1.02, r * 0.48, PAIN)
    c.ell(0, r * 1.45, r * 0.45, r * 0.38, PAIN)


def macaron(c, col, r=0.055):
    c.rect(0, 0, r * 2, r * 0.7, col, r=r * 0.3)
    c.rect(0, r * 0.62, r * 1.8, r * 0.3, BLANC, t=FIN)
    c.rect(0, r * 0.85, r * 2, r * 0.8, col, r=r * 0.38)


def gateau(c, etages=3, l=0.44, h=0.13, cols=(0xF7D9DF, 0xF3C2CC), dessus=ROUGE):
    c.rect(0, 0, l * 1.18, 0.03, BLANC)
    y = 0.03
    for k in range(etages):
        w = l * (1 - 0.27 * k)
        c.rect(0, y, w, h, cols[k % len(cols)], r=0.02)
        n = max(int(w / 0.07), 2)
        for i in range(n):
            c.ell(-w / 2 + (i + 0.5) * w / n, y + h, w / n * 0.5, 0.028, BLANC, t=FIN)
        y += h
    c.ell(0, y + 0.045, 0.04, 0.04, dessus)


def tarte(c, r=0.17, col=0xD9483B):
    c.ell(0, 0.07, r, r * 0.34, PAIN)
    c.ell(0, 0.08, r * 0.84, r * 0.25, col, t=FIN)
    for k in range(5):
        c.ell(-r * 0.55 + k * r * 0.275, 0.08 + (0.018 if k % 2 else -0.012), 0.022, 0.016, clair(col, 0.45), t=0)


def eclair(c, col=0x5C3322, l=0.19):
    c.fil([(-l / 2, 0.035), (l / 2, 0.035)], 0.07, PAIN)
    c.fil([(-l / 2 + 0.02, 0.055), (l / 2 - 0.02, 0.055)], 0.03, col, t=FIN)


def cupcake(c, col=ROSE, r=0.065):
    c.poly([(-r * 0.6, 0), (r * 0.6, 0), (r * 0.85, r), (-r * 0.85, r)], 0xD9BE8C)
    c.ell(0, r * 1.25, r, r * 0.55, col)
    c.ell(0, r * 1.75, r * 0.6, r * 0.42, clair(col, 0.25))
    c.ell(0, r * 2.2, r * 0.22, r * 0.22, ROUGE, t=FIN)


def meule(c, r=0.22, h=0.13, col=0xE9BE55, entame=False):
    c.rect(0, 0, 2 * r, h, col, r=0.03)
    c.ell(0, h, r, r * 0.26, clair(col, 0.35))
    if entame:
        c.poly([(0, h), (r * 0.72, h + 0.035), (r * 0.30, h - r * 0.22)], 0xFFF0B8)


def part_fromage(c, l=0.26, col=0xF6D568):
    c.poly([(-l / 2, 0), (l / 2, 0), (l / 2, l * 0.34), (-l / 2, l * 0.42)], col)
    c.poly([(-l / 2, l * 0.42), (l / 2, l * 0.34), (l * 0.30, l * 0.72)], clair(col, 0.35))
    for x, y, r in ((-0.28, 0.20, 0.07), (0.05, 0.13, 0.05), (0.28, 0.21, 0.06)):
        c.ell(x * l, y * l, r * l, r * l * 0.8, sombre(col, 0.18), t=FIN)


def fruits(c, col, l=0.42, r=0.05, rangs=2, tige=False):
    n = int(l / (r * 1.9))
    for j in range(rangs - 1, -1, -1):
        m = n - (j % 2)
        for i in range(m):
            x, y = (i - (m - 1) / 2) * r * 1.95, r * 0.6 + j * r * 1.35
            k = col[(i * 3 + j) % len(col)] if isinstance(col, (list, tuple)) else col
            c.ell(x, y, r, r, k)
            c.ell(x - r * 0.3, y + r * 0.35, r * 0.26, r * 0.2, clair(k, 0.55), t=0)
            if tige:
                c.trait([(x, y + r * 0.8), (x + r * 0.25, y + r * 1.35)])


def poireaux(c, n=5):
    for k in range(n):
        x = (k - (n - 1) / 2) * 0.075
        with c.a(x, 0, 1.0, (k - (n - 1) / 2) * -4):
            c.fil([(0, 0.0), (0, 0.20)], 0.05, 0xF4F3DC)
            for a in (-16, 0, 16):
                with c.a(0, 0.20, 1.0, a):
                    c.poly([(-0.022, 0), (0.022, 0), (0.030, 0.16), (0, 0.26), (-0.030, 0.16)], 0x4F9A55)


def courge(c, r=0.14, col=ORANGE):
    for x in (-0.55, 0.55, -0.25, 0.25, 0.0):
        c.ell(x * r, r * 0.72, r * 0.52, r * 0.72, col if abs(x) > 0.3 else clair(col, 0.12))
    c.fil([(0, r * 1.38), (r * 0.12, r * 1.75)], 0.035, 0x5C7A3A)


def chou(c, r=0.11, col=0x7DB35C):
    c.ell(0, r * 0.9, r, r * 0.92, sombre(col, 0.15))
    c.ell(-r * 0.12, r * 0.95, r * 0.76, r * 0.72, col)
    c.ell(-r * 0.05, r * 1.0, r * 0.46, r * 0.46, clair(col, 0.35))
    c.trait([(-r * 0.05, r * 0.6), (-r * 0.05, r * 1.4)])


def bouteille(c, col=0x35573C, h=0.32, e=0.075, etiquette=CREME, bouchon=0x8A2A2A):
    c.poly([(-e / 2, 0), (e / 2, 0), (e / 2, h * 0.58), (e * 0.19, h * 0.76), (e * 0.19, h), (-e * 0.19, h), (-e * 0.19, h * 0.76), (-e / 2, h * 0.58)], col)
    if etiquette is not None:
        c.rect(0, h * 0.16, e, h * 0.28, etiquette, t=FIN)
    if bouchon is not None:
        c.rect(0, h * 0.90, e * 0.44, h * 0.12, bouchon, t=FIN)


def verre_a_pied(c, col=0x9C2F45, h=0.18):
    c.ell(0, 0.008, h * 0.22, 0.012, VERRE, t=FIN)
    c.trait([(0, 0.01), (0, h * 0.45)], 0.014)
    c.poly([(-h * 0.07, h * 0.42), (h * 0.07, h * 0.42), (h * 0.24, h * 0.70), (h * 0.20, h), (-h * 0.20, h), (-h * 0.24, h * 0.70)], VERRE)
    c.poly([(-h * 0.07, h * 0.44), (h * 0.07, h * 0.44), (h * 0.23, h * 0.72), (-h * 0.23, h * 0.72)], col, t=0)


def chope(c, h=0.2):
    c.fil([(h * 0.34, h * 0.25), (h * 0.60, h * 0.30), (h * 0.60, h * 0.66), (h * 0.34, h * 0.72)], 0.03, VERRE)
    c.rect(0, 0, h * 0.70, h * 0.92, 0xF2AF2E)
    c.ell(0, h * 0.94, h * 0.40, h * 0.15, BLANC)
    for s in (-1, 1):
        c.trait([(s * h * 0.12, h * 0.14), (s * h * 0.12, h * 0.68)])


def tasse(c, col=BLANC, r=0.065):
    c.ell(0, 0.012, r * 1.45, 0.014, col, t=FIN)
    c.fil([(r * 0.9, r * 1.05), (r * 1.55, r * 0.95), (r * 0.9, r * 0.45)], 0.018, col, t=FIN)
    c.poly([(-r * 0.6, 0.015), (r * 0.6, 0.015), (r, r * 1.35), (-r, r * 1.35)], col)


def vapeur(c, h=0.2):
    for k in (-1, 0, 1):
        x = k * 0.05
        c.trait([(x + 0.018 * math.sin(t * 1.3 + k), t * h / 6) for t in range(7)])


def theiere(c, col=0x5B8FA8, r=0.13):
    c.fil([(r * 0.8, r * 0.8), (r * 1.55, r * 1.5)], 0.05, col)
    c.fil([(-r * 0.8, r * 1.35), (-r * 1.6, r * 1.2), (-r * 1.35, r * 0.5), (-r * 0.75, r * 0.45)], 0.03, col)
    c.ell(0, r * 0.9, r, r * 0.88, col)
    c.ell(0, r * 1.62, r * 0.52, r * 0.17, clair(col, 0.25))
    c.ell(0, r * 1.88, r * 0.14, r * 0.14, clair(col, 0.25))


def jambon(c, h=0.5):
    c.fil([(0, h * 0.86), (0, h)], 0.035, BLANC)
    c.poly([(-0.035, h * 0.88), (0.035, h * 0.88), (h * 0.20, h * 0.50), (h * 0.22, h * 0.20), (h * 0.08, 0), (-h * 0.10, 0), (-h * 0.22, h * 0.22), (-h * 0.18, h * 0.52)], 0xC4574A, rond=0.05)
    c.poly([(h * 0.02, h * 0.10), (h * 0.14, h * 0.24), (h * 0.12, h * 0.46), (h * 0.04, h * 0.50)], 0xF0B8A8, t=0, rond=0.03)


def saucisses(c, n=6, col=0xB5483A):
    for k in range(n):
        s = 1 if k % 2 else -1
        with c.a(0.02 * s, -0.115 * (k + 1), 1.0, 22 * s):
            c.fil([(0, 0.0), (0, 0.095)], 0.055, col)
    c.trait([(0, 0), (0, 0.12)])


def steak(c, l=0.2, col=0xC9372F):
    c.ell(0, 0.03, l / 2, 0.045, 0xF6D5C2)
    c.ell(-0.008, 0.032, l * 0.40, 0.032, col, t=0)
    c.ell(l * 0.12, 0.036, 0.018, 0.012, BLANC, t=FIN)


def tete_de_cochon(c, r=0.15, col=0xF2A8A8):
    for s in (-1, 1):
        c.poly([(s * r * 0.35, r * 1.65), (s * r * 1.05, r * 2.0), (s * r * 0.9, r * 1.2)], sombre(col, 0.08))
    c.ell(0, r, r, r * 0.95, col)
    c.ell(0, r * 0.72, r * 0.42, r * 0.30, clair(col, 0.25))
    for s in (-1, 1):
        c.ell(s * r * 0.15, r * 0.72, 0.012, 0.018, NOIR, t=0)
        c.ell(s * r * 0.42, r * 1.25, 0.018, 0.022, NOIR, t=0)


def poisson(c, l=0.34, col=0x8FB2C4, ventre=BLANC):
    c.poly([(l * 0.32, 0), (l * 0.52, l * 0.15), (l * 0.47, 0), (l * 0.52, -l * 0.15)], sombre(col, 0.12))
    c.poly([(x * l * 0.42, y * l * 0.17) for x, y in cercle(28, 1.0)], col)
    c.poly([(-l * 0.36, -l * 0.055), (l * 0.26, -l * 0.055), (l * 0.12, -l * 0.135), (-l * 0.18, -l * 0.140)], ventre, t=0)
    c.poly([(-l * 0.05, l * 0.155), (l * 0.16, l * 0.125), (l * 0.12, l * 0.23)], sombre(col, 0.12))
    c.trait([(-l * 0.20, l * 0.115), (-l * 0.165, 0), (-l * 0.20, -l * 0.115)])
    c.ell(-l * 0.30, l * 0.035, 0.020, 0.020, BLANC, t=FIN)
    c.ell(-l * 0.30, l * 0.035, 0.008, 0.008, NOIR, t=0)


def homard(c, col=0xD9412E):
    for s in (-1, 1):
        c.fil([(-0.12, 0.02 * s), (-0.23, 0.08 * s)], 0.028, col)
        c.ell(-0.29, 0.10 * s, 0.075, 0.045, col, angle=-25 * s)
        for k in range(3):
            c.trait([(-0.04 + 0.05 * k, 0.03 * s), (-0.02 + 0.06 * k, 0.11 * s)], 0.014)
    for k in range(4):
        c.ell(0.02 + 0.065 * k, 0, 0.055 - 0.006 * k, 0.052 - 0.007 * k, col)
    c.poly([(0.25, 0), (0.34, 0.075), (0.36, 0), (0.34, -0.075)], col)
    c.ell(-0.08, 0, 0.10, 0.055, col)


def burger(c, l=0.5):
    c.rect(0, 0, l, l * 0.17, PAIN, r=0.04)
    c.rect(0, l * 0.15, l * 1.04, l * 0.11, 0x6B3A22, r=0.03)
    c.poly([(-l * 0.52, l * 0.31), (l * 0.52, l * 0.31), (l * 0.30, l * 0.24), (l * 0.16, l * 0.14), (0, l * 0.25), (-l * 0.25, l * 0.17)], JAUNE)
    c.poly([(-l * 0.56 + k * l * 0.14, l * (0.30 if k % 2 else 0.36)) for k in range(9)] + [(l * 0.52, l * 0.42), (-l * 0.52, l * 0.42)], 0x72B34C)
    c.rect(0, l * 0.39, l * 0.96, l * 0.07, ROUGE, r=0.015)
    c.poly([(x * l * 0.52, l * 0.45 + max(y, 0) * l * 0.33) for x, y in cercle(26, 1.0, 1.0, 0, 180)], PAIN, rond=0.02)
    for x, y in ((-0.25, 0.63), (-0.08, 0.70), (0.10, 0.68), (0.27, 0.61), (0.0, 0.58)):
        c.ell(x * l, y * l, 0.016, 0.010, CREME, t=0)


def frites(c, h=0.32, col=ROUGE):
    for k in range(7):
        with c.a((k - 3) * h * 0.09, h * 0.42, 1.0, (3 - k) * 4):
            c.rect(0, 0, h * 0.10, h * (0.50 + 0.10 * (k * 5 % 3)), JAUNE, t=FIN)
    c.poly([(-h * 0.26, 0), (h * 0.26, 0), (h * 0.38, h * 0.58), (h * 0.16, h * 0.50), (-h * 0.16, h * 0.50), (-h * 0.38, h * 0.58)], col)


def gobelet(c, h=0.3, col=ROUGE):
    c.fil([(0.03, h * 0.9), (0.05, h * 1.25), (0.10, h * 1.30)], 0.018, BLANC, t=FIN)
    c.poly([(-h * 0.20, 0), (h * 0.20, 0), (h * 0.28, h * 0.86), (-h * 0.28, h * 0.86)], col)
    c.rect(0, h * 0.35, h * 0.46, h * 0.18, BLANC, t=0)
    c.rect(0, h * 0.86, h * 0.62, h * 0.08, BLANC)


def pizza(c, r=0.24):
    c.ell(0, 0, r, r, 0xDFA050)
    c.ell(0, 0, r * 0.86, r * 0.86, 0xD9482F, t=0)
    c.ell(0.02, 0.01, r * 0.72, r * 0.70, 0xF7DC7E, t=0)
    for a, d in ((10, 0.5), (75, 0.55), (140, 0.5), (205, 0.55), (275, 0.5), (0, 0.0)):
        c.ell(r * d * math.cos(math.radians(a)), r * d * math.sin(math.radians(a)), r * 0.14, r * 0.14, 0xC23A2C, t=FIN)
    for a in (40, 110, 175, 240, 320):
        c.ell(r * 0.42 * math.cos(math.radians(a)), r * 0.42 * math.sin(math.radians(a)), r * 0.07, r * 0.04, 0x4F8A3C, t=0, angle=a)
    for a in (0, 60, 120):
        x, y = r * math.cos(math.radians(a)), r * math.sin(math.radians(a))
        c.trait([(-x, -y), (x, y)])


def sushi(c, sorte=0):
    if sorte % 2 == 0:
        c.rect(0, 0, 0.13, 0.05, BLANC, r=0.02)
        c.rect(0, 0.04, 0.15, 0.04, [0xF08A5A, 0xE8574A, 0xF3C24A][sorte // 2 % 3], r=0.018)
    else:
        c.rect(0, 0, 0.09, 0.075, 0x25382E, r=0.012)
        c.ell(0, 0.075, 0.045, 0.016, BLANC, t=FIN)
        c.ell(0, 0.076, 0.016, 0.007, 0xF08A5A, t=0)


def bol(c, r=0.15, col=0xC8362E, nouilles=True):
    if nouilles:
        c.ell(0, r * 0.95, r * 0.92, r * 0.30, 0xF3D27A)
        for k in range(4):
            c.trait([(-r * 0.7 + k * r * 0.4, r * 0.92), (-r * 0.5 + k * r * 0.4, r * 1.12), (-r * 0.3 + k * r * 0.4, r * 0.92)])
        for s in (0.0, 0.05):
            c.fil([(r * 0.2 + s, r * 0.9), (r * 1.3 + s, r * 2.0)], 0.016, 0x7A4A2C, t=FIN)
    c.poly([(-r * 0.42, 0), (r * 0.42, 0), (r * 0.50, r * 0.12), (r, r * 0.95), (-r, r * 0.95), (-r * 0.50, r * 0.12)], col)
    c.trait([(-r * 0.92, r * 0.78), (r * 0.92, r * 0.78)])


def cornet(c, boules=(0xF6E3B0, 0xF29DB2, 0x8A5A3A), e=1.0):
    c.poly([(0, 0), (0.115 * e, 0.36 * e), (-0.115 * e, 0.36 * e)], 0xDFA050)
    for k in (-1, 0, 1):
        c.trait([(k * 0.05 * e, 0.36 * e), (0.02 * e + k * 0.012 * e, 0.10 * e)], 0.010)
    y = 0.42 * e
    for k, col in enumerate(boules):
        r = (0.135 - 0.012 * k) * e
        c.ell(0, y, r, r * 0.92, col)
        c.ell(-r * 0.35, y + r * 0.35, r * 0.22, r * 0.16, clair(col, 0.6), t=0)
        y += r * 1.35


def boite_conserve(c, col, h=0.13, l=0.10):
    c.rect(0, 0, l, h, 0xC9CED4)
    c.rect(0, h * 0.16, l, h * 0.66, col, t=FIN)
    c.ell(0, h * 0.50, l * 0.24, h * 0.18, BLANC, t=0)
    c.ell(0, h, l / 2, 0.014, 0xE4E7EA, t=FIN)


def bocal(c, col, h=0.2, l=0.13, couvercle=OR):
    c.rect(0, 0, l, h, VERRE, r=0.02)
    c.rect(0, 0.01, l * 0.84, h * 0.72, col, r=0.015, t=0)
    c.rect(0, h * 0.94, l * 0.86, h * 0.16, couvercle)


def tonneau(c, h=0.42, col=BOIS):
    c.poly([(-h * 0.30, 0), (h * 0.30, 0), (h * 0.38, h * 0.5), (h * 0.30, h), (-h * 0.30, h), (-h * 0.38, h * 0.5)], col, rond=0.04)
    for x in (-0.16, 0.0, 0.16):
        c.trait([(x * h, 0.01), (x * h * 1.25, h * 0.5), (x * h, h - 0.01)], 0.010)
    for y in (0.16, 0.80):
        c.rect(0, h * y, h * (0.68 if y < 0.5 else 0.68), h * 0.07, FER, t=FIN)


def panneau_craie(c, l=0.44, h=0.66, lignes=4):
    c.rect(0, 0, l, h, BOIS2)
    c.rect(0, 0.035, l - 0.07, h - 0.07, 0x2F3B36, t=FIN)
    for k in range(lignes):
        y = h - 0.12 - k * (h - 0.18) / lignes
        c.rect(-0.01 * (k % 2), y, (l - 0.16) * (1.0 - 0.22 * (k % 3)), 0.022, BLANC, t=0)


# --------------------------------------------------------------- Les vêtements ----

def mannequin(c, col, sorte="robe", tete=True, peau=0xEAD9C4):
    """Un mannequin de 1,45 m, sur son pied."""
    c.ell(0, 0.012, 0.13, 0.02, FER, t=FIN)
    if sorte != "costume":
        c.fil([(0, 0.02), (0, 0.58)], 0.02, FER, t=FIN)
    if sorte == "costume":
        for s in (-1, 1):
            c.poly([(s * 0.012, 0.03), (s * 0.115, 0.03), (s * 0.125, 0.62), (0, 0.62)], sombre(col, 0.12))
    if sorte == "robe":
        c.poly([(-0.27, 0.36), (0.27, 0.36), (0.10, 0.84), (0.135, 1.16), (0.05, 1.21), (-0.05, 1.21), (-0.135, 1.16), (-0.10, 0.84)], col, rond=0.02)
        for x in (-0.13, 0.0, 0.13):
            c.trait([(x, 0.38), (x * 0.4, 0.80)])
        c.rect(0, 0.82, 0.21, 0.04, sombre(col, 0.35), t=FIN)
    elif sorte == "mariee":
        c.poly([(-0.46, 0.0), (0.46, 0.0), (0.30, 0.42), (0.10, 0.86), (0.13, 1.14), (-0.13, 1.14), (-0.10, 0.86), (-0.30, 0.42)], col, rond=0.03)
        for x in (-0.30, -0.12, 0.10, 0.28):
            c.trait([(x, 0.04), (x * 0.32, 0.80)])
        c.rect(0, 0.84, 0.205, 0.04, 0xE8C9A0, t=FIN)
    elif sorte == "jupe":
        c.poly([(-0.22, 0.42), (0.22, 0.42), (0.10, 0.82), (-0.10, 0.82)], sombre(col, 0.30), rond=0.02)
        c.poly([(-0.115, 0.80), (0.115, 0.80), (0.14, 1.16), (0.05, 1.21), (-0.05, 1.21), (-0.14, 1.16)], col)
    else:
        c.poly([(-0.165, 0.56), (0.165, 0.56), (0.155, 0.80), (0.185, 1.13), (0.06, 1.21), (-0.06, 1.21), (-0.185, 1.13), (-0.155, 0.80)], col, rond=0.02)
        c.poly([(-0.05, 1.205), (0.05, 1.205), (0, 0.96)], BLANC, t=FIN)
        c.poly([(-0.018, 1.17), (0.018, 1.17), (0.026, 1.02), (0, 0.98), (-0.026, 1.02)], ROUGE if sorte == "costume" else sombre(col, 0.3), t=FIN)
        c.trait([(0, 0.96), (0, 0.57)])
    if sorte != "mariee":
        for s in (-1, 1):
            c.fil([(s * 0.155, 1.12), (s * 0.215, 0.88), (s * 0.20, 0.70)], 0.072, col if sorte != "robe" else peau)
    c.fil([(0, 1.20), (0, 1.27)], 0.05, peau, t=FIN)
    if tete:
        c.ell(0, 1.365, 0.082, 0.105, peau)


def cintre(c, col, sorte=0, h=0.5):
    """Un vêtement pendu : 0 chemise, 1 robe, 2 pantalon, 3 veste."""
    c.trait([(0, 0.10), (0, 0.02)])
    c.trait([(-0.17, -0.06), (0, 0.02), (0.17, -0.06)], 0.018)
    if sorte == 2:
        for s in (-1, 1):
            c.poly([(0, -0.05), (s * 0.13, -0.05), (s * 0.14, -h * 1.25), (s * 0.03, -h * 1.25), (0, -h * 0.45)], col)
        return
    bas = h * (1.45 if sorte == 1 else 1.0)
    c.poly([(-0.17, -0.05), (-0.05, 0.0), (0.05, 0.0), (0.17, -0.05), (0.22 if sorte == 1 else 0.15, -bas), (-0.22 if sorte == 1 else -0.15, -bas)], col, rond=0.012)
    if sorte != 1:
        for s in (-1, 1):
            c.poly([(s * 0.16, -0.05), (s * 0.24, -h * 0.62), (s * 0.17, -h * 0.66), (s * 0.13, -0.20)], sombre(col, 0.08))
        c.trait([(0, 0), (0, -bas)])
    else:
        c.trait([(-0.08, -h * 0.55), (0.08, -h * 0.55)], 0.018)


def chapeau(c, col=NOIR, sorte=0):
    if sorte == 0:       # haut-de-forme
        c.rect(0, 0.02, 0.17, 0.19, col, r=0.015)
        c.rect(0, 0.04, 0.17, 0.035, ROUGE, t=0)
        c.ell(0, 0.022, 0.15, 0.022, col)
    elif sorte == 1:     # capeline
        c.ell(0, 0.03, 0.20, 0.035, col)
        c.poly([(x, max(y, 0) + 0.035) for x, y in cercle(18, 0.10, 0.12, 0, 180)], col)
        c.rect(0, 0.04, 0.20, 0.03, sombre(col, 0.4), t=FIN)
    else:                # bonnet
        c.poly([(x, max(y, 0) + 0.03) for x, y in cercle(18, 0.10, 0.14, 0, 180)], col)
        c.rect(0, 0, 0.22, 0.05, BLANC, r=0.015)
        c.ell(0, 0.19, 0.03, 0.03, BLANC)


def soulier(c, col=0x8A3A2E, sorte=0):
    if sorte == 0:       # escarpin
        c.poly([(-0.12, 0.10), (-0.085, 0.13), (0.02, 0.055), (0.13, 0.035), (0.135, 0.0), (0.03, 0.0), (-0.075, 0.055), (-0.085, 0.0), (-0.105, 0.0)], col, rond=0.008)
    elif sorte == 1:     # botte
        c.poly([(-0.10, 0.36), (0.02, 0.36), (0.01, 0.12), (0.13, 0.06), (0.135, 0.02), (-0.09, 0.02)], col, rond=0.012)
        c.rect(0.02, 0, 0.24, 0.025, NOIR, t=FIN)
        c.trait([(-0.10, 0.31), (0.02, 0.31)])
    else:                # chaussure de sport
        c.poly([(-0.13, 0.13), (-0.04, 0.12), (0.05, 0.075), (0.135, 0.055), (0.145, 0.02), (-0.135, 0.02)], col, rond=0.015)
        c.rect(0.005, 0, 0.285, 0.032, BLANC, r=0.012)
        c.trait([(-0.02, 0.105), (0.01, 0.055)])
        c.trait([(0.02, 0.085), (0.05, 0.045)])


def sac(c, col=0x9A4A34, l=0.26):
    c.fil([(-l * 0.28, l * 0.62), (-l * 0.20, l * 1.02), (l * 0.20, l * 1.02), (l * 0.28, l * 0.62)], 0.022, sombre(col, 0.25), t=FIN)
    c.poly([(-l * 0.5, 0), (l * 0.5, 0), (l * 0.40, l * 0.66), (-l * 0.40, l * 0.66)], col, rond=0.03)
    c.poly([(-l * 0.42, l * 0.64), (l * 0.42, l * 0.64), (l * 0.28, l * 0.34), (-l * 0.28, l * 0.34)], clair(col, 0.15))
    c.rect(0, l * 0.30, 0.04, 0.035, OR, t=FIN)


def valise(c, col=0xB4713C, l=0.46, h=0.32):
    c.fil([(-0.07, h), (-0.06, h + 0.055), (0.06, h + 0.055), (0.07, h)], 0.022, BOIS2, t=FIN)
    c.rect(0, 0, l, h, col, r=0.03)
    for s in (-1, 1):
        c.rect(s * l * 0.30, 0, 0.035, h, sombre(col, 0.3), t=FIN)
    c.rect(0, h * 0.72, 0.05, 0.04, OR, t=FIN)


def parapluie(c, col=ROUGE, r=0.42, ouvert=True):
    c.fil([(0, 0), (0, r * 1.35)], 0.022, BOIS2, t=FIN)
    c.fil([(0, 0), (0.03, -0.05), (0.08, -0.03)], 0.022, BOIS2, t=FIN)
    haut = [(x, y * 0.72 + r * 0.72) for x, y in cercle(20, r, r, 0, 180)]
    bas = []
    for k in range(4):
        x0 = -r + 2 * r * k / 4
        bas += [(x0 + r / 4 * (1 - math.cos(math.radians(a))), r * 0.72 + 0.055 * math.sin(math.radians(a))) for a in range(0, 181, 30)]
    c.poly(haut + bas, col)
    for x in (-0.5, 0.0, 0.5):
        c.trait([(x * r, r * 0.74), (x * r * 0.5, r * 1.25), (0, r * 1.44)])


# ---------------------------------------------------------- Livres, sons, jeux ----

def livre(c, col, l=0.2, h=0.29, motif=0):
    c.rect(0, 0, l, h, col)
    c.trait([(-l * 0.40, 0.0), (-l * 0.40, h)])
    c.rect(l * 0.06, h * 0.62, l * 0.60, h * 0.20, CREME, t=FIN)
    if motif == 1:
        c.ell(l * 0.06, h * 0.32, l * 0.22, l * 0.22, clair(col, 0.5), t=FIN)
    elif motif == 2:
        c.poly([(l * -0.16, h * 0.18), (l * 0.28, h * 0.18), (l * 0.06, h * 0.50)], clair(col, 0.5), t=FIN)
    else:
        c.rect(l * 0.06, h * 0.14, l * 0.42, h * 0.05, clair(col, 0.5), t=0)


def dos_de_livres(c, x0, x1, y, cols=SAGES, h=0.24, grain=3):
    x, k = x0, grain
    while x < x1 - 0.03:
        e = 0.035 + 0.012 * (k * 7 % 3)
        g = h * (0.80 + 0.07 * (k * 5 % 4))
        c.rect(x + e / 2, y, e, g, cols[k * 3 % len(cols)], t=FIN)
        c.rect(x + e / 2, y + g * 0.62, e * 0.6, 0.02, CREME, t=0)
        x += e + 0.003
        k += 1


def pile_de_livres(c, n=4, cols=SAGES, l=0.28):
    y = 0
    for k in range(n):
        c.rect(0.012 * (k % 3 - 1), y, l * (1 - 0.05 * (k % 2)), 0.05, cols[k % len(cols)])
        c.rect(0.012 * (k % 3 - 1) + l * 0.42, y + 0.010, 0.03, 0.028, CREME, t=0)
        y += 0.05


def pochette(c, col, motif=0, l=0.31, dehors=True):
    """Un trente-trois tours, à moitié sorti de sa pochette."""
    if dehors:
        disque(c, l * 0.46, l * 0.46, l * 0.5)
    c.rect(0, 0, l, l, col)
    k = clair(col, 0.55)
    if motif == 0:
        c.ell(0, l * 0.5, l * 0.27, l * 0.27, k, t=FIN)
        c.ell(0, l * 0.5, l * 0.12, l * 0.12, sombre(col, 0.4), t=0)
    elif motif == 1:
        for i in range(4):
            c.rect(0, l * (0.12 + 0.2 * i), l * 0.8, l * 0.09, k if i % 2 else BLANC, t=0)
    elif motif == 2:
        c.poly([(-l * 0.36, l * 0.12), (l * 0.36, l * 0.12), (0, l * 0.82)], k, t=FIN)
    elif motif == 3:
        c.ell(0, l * 0.56, l * 0.17, l * 0.20, PEAU, t=FIN)
        c.poly([(-l * 0.34, 0.012), (l * 0.34, 0.012), (l * 0.20, l * 0.34), (-l * 0.20, l * 0.34)], sombre(col, 0.35), t=FIN)
        c.poly([(-l * 0.18, l * 0.62), (l * 0.18, l * 0.62), (l * 0.10, l * 0.80), (-l * 0.12, l * 0.80)], NOIR, t=0)
    else:
        for i in range(5):
            c.rect(-l * 0.34 + i * l * 0.17, l * 0.12, l * 0.10, l * (0.20 + 0.13 * (i * 3 % 5)), k, t=0)


def disque(c, x, y, r, col=ROUGE):
    c.ell(x, y, r, r, 0x26242C)
    for k in (0.84, 0.68, 0.52):
        c.ell(x, y, r * k, r * k, 0x3A3743, t=0)
        c.ell(x, y, r * (k - 0.05), r * (k - 0.05), 0x26242C, t=0)
    c.poly([(x + r * 0.92 * math.cos(math.radians(a)), y + r * 0.92 * math.sin(math.radians(a))) for a in (52, 58, 64, 70)] + [(x, y)], 0x5C5868, t=0)
    c.ell(x, y, r * 0.34, r * 0.34, col, t=FIN)
    c.ell(x, y, r * 0.05, r * 0.05, NOIR, t=0)


def platine(c, l=0.46):
    c.rect(0, 0, l, 0.09, BOIS2)
    c.rect(0, 0.085, l, 0.025, 0xD8D3C6)
    c.ell(-l * 0.12, 0.125, l * 0.32, 0.026, 0x26242C)
    c.ell(-l * 0.12, 0.128, l * 0.10, 0.010, ROUGE, t=0)
    c.fil([(l * 0.38, 0.12), (l * 0.38, 0.19), (l * 0.02, 0.15)], 0.018, ZINC, t=FIN)


def enceinte(c, h=0.5, col=0x3A3540):
    c.rect(0, 0, h * 0.55, h, col)
    c.ell(0, h * 0.34, h * 0.20, h * 0.20, 0x57525F)
    c.ell(0, h * 0.34, h * 0.08, h * 0.08, NOIR, t=0)
    c.ell(0, h * 0.76, h * 0.10, h * 0.10, 0x57525F)


def casque(c, r=0.11, col=ROUGE):
    c.fil([(x, y + r) for x, y in cercle(16, r, r * 1.15, 0, 180)], 0.028, NOIR, t=FIN)
    for s in (-1, 1):
        c.rect(s * r, r * 0.35, r * 0.55, r * 0.95, col, r=0.02)


def guitare(c, col=0xD07A32, electrique=False):
    c.rect(0, 0.46, 0.045, 0.42, 0x5A3522)
    c.poly([(-0.035, 0.87), (0.035, 0.87), (0.05, 1.0), (-0.05, 1.0)], 0x5A3522)
    if electrique:
        c.poly([(-0.14, 0.05), (0.13, 0.03), (0.15, 0.22), (0.10, 0.34), (0.15, 0.50), (0.04, 0.44), (-0.05, 0.45), (-0.15, 0.54), (-0.12, 0.30), (-0.16, 0.18)], col, rond=0.03)
        for y in (0.18, 0.27):
            c.rect(0, y, 0.10, 0.03, BLANC, t=FIN)
    else:
        c.ell(0, 0.37, 0.115, 0.12, col)
        c.ell(0, 0.16, 0.155, 0.16, col)
        c.ell(0, 0.27, 0.105, 0.10, col, t=0)
        c.ell(0, 0.30, 0.045, 0.045, 0x3A2218, t=FIN)
        c.rect(0, 0.10, 0.10, 0.02, 0x3A2218, t=0)
    for x in (-0.009, 0.009):
        c.trait([(x, 0.12), (x, 0.92)], 0.006)


def violon(c, col=0xA9502A):
    c.rect(0, 0.30, 0.03, 0.24, NOIR, t=FIN)
    c.ell(0, 0.23, 0.075, 0.075, col)
    c.ell(0, 0.09, 0.095, 0.095, col)
    c.rect(0, 0.10, 0.10, 0.13, col, t=0)
    for s in (-1, 1):
        c.trait([(s * 0.035, 0.12), (s * 0.045, 0.20)])
    c.ell(0, 0.56, 0.02, 0.02, col)


def tambour(c, r=0.2, h=0.22, col=ROUGE):
    c.rect(0, 0, 2 * r, h, col)
    c.trait([(-r + 2 * r * k / 6, h * (0.08 if k % 2 else 0.92)) for k in range(7)], 0.014)
    for y in (0, h * 0.90):
        c.rect(0, y, 2 * r + 0.02, h * 0.12, CREME)
    c.ell(0, h * 1.02, r, 0.035, BLANC)


def trompette(c, col=OR):
    c.fil([(-0.28, 0.10), (0.14, 0.10)], 0.030, col)
    c.fil([(-0.10, 0.10), (-0.10, 0.03), (0.08, 0.03), (0.08, 0.10)], 0.022, col, t=FIN)
    c.poly([(0.12, 0.085), (0.20, 0.06), (0.28, 0.0), (0.28, 0.20), (0.20, 0.14), (0.12, 0.115)], col)
    for k in range(3):
        c.rect(-0.05 + 0.05 * k, 0.11, 0.022, 0.07, ZINC, t=FIN)


def ours(c, h=0.55, col=0xB5793F):
    for s in (-1, 1):
        c.ell(s * h * 0.17, h * 0.92, h * 0.09, h * 0.09, col)
        c.ell(s * h * 0.24, h * 0.42, h * 0.09, h * 0.17, col, angle=s * 25)
        c.ell(s * h * 0.17, h * 0.09, h * 0.13, h * 0.10, col)
    c.ell(0, h * 0.33, h * 0.22, h * 0.26, col)
    c.ell(0, h * 0.30, h * 0.13, h * 0.16, clair(col, 0.45), t=0)
    c.ell(0, h * 0.74, h * 0.22, h * 0.20, col)
    c.ell(0, h * 0.67, h * 0.10, h * 0.075, clair(col, 0.45), t=FIN)
    c.ell(0, h * 0.70, h * 0.035, h * 0.025, NOIR, t=0)
    for s in (-1, 1):
        c.ell(s * h * 0.09, h * 0.79, h * 0.022, h * 0.028, NOIR, t=0)
    c.poly([(-h * 0.11, h * 0.58), (h * 0.11, h * 0.50), (h * 0.11, h * 0.58), (-h * 0.11, h * 0.50)], ROUGE)


def toupie(c, h=0.26):
    c.rect(0, h * 0.62, 0.03, h * 0.36, OR, t=FIN)
    g = c.poly([(0, 0), (h * 0.48, h * 0.42), (h * 0.30, h * 0.66), (-h * 0.30, h * 0.66), (-h * 0.48, h * 0.42)], ROUGE, rond=0.02)
    c.rayures(g, JAUNE, h * 0.24, 0.45)
    c.trait([(-h * 0.46, h * 0.42), (h * 0.46, h * 0.42)])


def ballon(c, r=0.12, col=ROUGE, sorte=0):
    c.ell(0, r, r, r, col)
    if sorte == 0:       # de plage
        c.poly([(0, r * 1.95), (-r * 0.35, r * 1.5), (-r * 0.35, r * 0.5), (0, r * 0.05), (r * 0.35, r * 0.5), (r * 0.35, r * 1.5)], BLANC, t=FIN)
    elif sorte == 1:     # de football
        c.poly([(x * 0.38, y * 0.38 + r) for x, y in cercle(5, r, r, 90, 450)], NOIR, t=0)
        for a in (90, 162, 234, 306, 18):
            u, v = math.cos(math.radians(a)), math.sin(math.radians(a))
            c.trait([(u * r * 0.38, r + v * r * 0.38), (u * r * 0.95, r + v * r * 0.95)])
    elif sorte == 2:     # de basket
        c.trait([(0, 0), (0, 2 * r)])
        c.trait([(-r, r), (r, r)])
        for s in (-1, 1):
            c.trait([(s * r * (0.95 - 0.55 * math.cos(math.radians(a))), r + r * 0.75 * math.sin(math.radians(a))) for a in range(-60, 61, 20)])


def train(c):
    c.rect(-0.02, 0.07, 0.30, 0.12, ROUGE, r=0.02)
    c.rect(-0.14, 0.07, 0.15, 0.24, BLEU)
    c.rect(-0.14, 0.17, 0.08, 0.08, VERRE, t=FIN)
    c.rect(-0.14, 0.31, 0.20, 0.03, JAUNE)
    c.poly([(0.05, 0.19), (0.10, 0.19), (0.12, 0.29), (0.03, 0.29)], NOIR)
    c.ell(0.10, 0.38, 0.05, 0.04, BLANC)
    c.ell(0.17, 0.44, 0.065, 0.05, BLANC)
    c.rect(-0.42, 0.07, 0.28, 0.13, VERT)
    for x in (-0.50, -0.34, -0.16, 0.0, 0.10):
        c.ell(x, 0.05, 0.05, 0.05, JAUNE)
        c.ell(x, 0.05, 0.015, 0.015, NOIR, t=0)


def cubes(c, h=0.12):
    for x, y, col, m in ((-h * 0.55, 0, ROUGE, "A"), (h * 0.55, 0, BLEU, "B"), (0, h, JAUNE, "C")):
        c.rect(x, y, h, h, col)
        c.texte(x, y + h * 0.5, m, h * 0.55, BLANC)


def robot(c, h=0.42):
    for s in (-1, 1):
        c.rect(s * h * 0.12, 0, h * 0.14, h * 0.22, FER)
        c.fil([(s * h * 0.26, h * 0.58), (s * h * 0.36, h * 0.36)], h * 0.08, ZINC, t=FIN)
    c.rect(0, h * 0.20, h * 0.46, h * 0.42, 0x6FB0C0, r=0.015)
    for k, col in enumerate((ROUGE, JAUNE, VERT)):
        c.ell(-h * 0.12 + h * 0.12 * k, h * 0.42, h * 0.035, h * 0.035, col, t=FIN)
    c.rect(0, h * 0.66, h * 0.36, h * 0.24, ZINC, r=0.012)
    for s in (-1, 1):
        c.ell(s * h * 0.09, h * 0.79, h * 0.045, h * 0.045, JAUNE, t=FIN)
    c.trait([(0, h * 0.90), (0, h)])
    c.ell(0, h, 0.018, 0.018, ROUGE, t=FIN)


def manette(c, l=0.3, col=0x4A4A58):
    c.poly([(-l * 0.5, 0), (-l * 0.36, 0), (-l * 0.20, l * 0.16), (l * 0.20, l * 0.16), (l * 0.36, 0), (l * 0.5, 0), (l * 0.44, l * 0.42), (l * 0.20, l * 0.50), (-l * 0.20, l * 0.50), (-l * 0.44, l * 0.42)], col, rond=0.04)
    c.rect(-l * 0.25, l * 0.24, l * 0.17, l * 0.055, BLANC, t=0)
    c.rect(-l * 0.25, l * 0.182, l * 0.055, l * 0.17, BLANC, t=0)
    for x, y, k in ((0.20, 0.27, ROUGE), (0.30, 0.27, JAUNE), (0.25, 0.35, VERT), (0.25, 0.20, BLEU)):
        c.ell(x * l, y * l, l * 0.035, l * 0.035, k, t=0)


def ecran(c, l=0.5, h=0.34, dedans=0x23303E, pied=True, col=NOIR):
    if pied:
        c.rect(0, 0, l * 0.36, 0.022, FER)
        c.rect(0, 0.02, 0.05, 0.07, FER, t=FIN)
    y = 0.08 if pied else 0.0
    c.rect(0, y, l, h, col, r=0.02)
    c.rect(0, y + 0.03, l - 0.06, h - 0.06, dedans, t=FIN)


def envahisseur(c, p=0.022, col=0x7AF0A0):
    dessin = ("00100000100", "00010001000", "00111111100", "01101110110", "11111111111", "10111111101", "10100000101", "00011011000")
    for j, ligne in enumerate(dessin):
        for i, v in enumerate(ligne):
            if v == "1":
                c.rect((i - 5) * p, (7 - j) * p, p * 1.06, p * 1.06, col, t=0)


# --------------------------------------------------------- Maison et outillage ----

def marteau(c, l=0.42):
    c.fil([(0, 0), (0, l * 0.86)], 0.035, BOIS)
    c.poly([(-l * 0.22, l * 0.80), (-l * 0.10, l * 0.95), (l * 0.12, l * 0.95), (l * 0.12, l * 0.98), (l * 0.20, l * 0.98), (l * 0.20, l * 0.78), (l * 0.12, l * 0.78), (l * 0.12, l * 0.81), (-l * 0.08, l * 0.81)], ZINC)


def scie(c, l=0.5):
    dents = [(l * 0.5 - k * l * 0.85 / 12, (0.02 if k % 2 else 0.0)) for k in range(13)]
    c.poly([(-l * 0.35, 0.15), (l * 0.5, 0.075)] + dents, 0xD5DADF)
    c.poly([(-l * 0.56, -0.02), (-l * 0.32, -0.01), (-l * 0.32, 0.16), (-l * 0.52, 0.17)], BOIS2, rond=0.03)
    c.ell(-l * 0.44, 0.075, 0.03, 0.04, 0xD9CBB4, t=FIN)


def cle_plate(c, l=0.4, col=ZINC):
    c.fil([(0, 0.05), (0, l - 0.06)], 0.045, col)
    c.poly([(-0.06, l - 0.10), (-0.075, l), (-0.03, l + 0.02), (-0.025, l - 0.03), (0.025, l - 0.03), (0.03, l + 0.02), (0.075, l), (0.06, l - 0.10)], col)
    c.ell(0, 0.04, 0.05, 0.05, col)
    c.ell(0, 0.04, 0.022, 0.022, NOIR, t=0)


def tournevis(c, l=0.34, col=ROUGE):
    c.rect(0, l * 0.0, 0.020, l * 0.6, ZINC, t=FIN)
    c.rect(0, l * 0.58, 0.055, l * 0.42, col, r=0.02)


def pot_de_peinture(c, col, h=0.2):
    c.rect(0, 0, h * 0.95, h, 0xC9CED4)
    c.rect(0, h * 0.18, h * 0.95, h * 0.50, BLANC, t=FIN)
    c.rect(0, h * 0.26, h * 0.6, h * 0.34, col, t=0)
    c.ell(0, h, h * 0.48, h * 0.10, col)
    c.poly([(h * 0.18, h * 1.0), (h * 0.36, h * 0.98), (h * 0.33, h * 0.62), (h * 0.25, h * 0.60)], col, t=FIN, rond=0.01)


def cle(c, l=0.4, col=OR, t=TRAIT, e=0.10):
    """Une vieille clé ; `e` : l'épaisseur de sa tige, plus forte sur les petites pour rester lisible."""
    c.anneau(0, l * 0.82, l * 0.17, l * 0.17, l * max(e * 0.8, 0.08), col, t)
    c.rect(0, 0, l * e, l * 0.67, col, t=t)
    for y in (0.02, 0.17):
        c.rect(l * (e * 0.5 + 0.08), l * y, l * 0.17, l * max(e * 0.65, 0.075), col, t=t)


def balai(c, h=1.1):
    c.fil([(0, 0.20), (0, h)], 0.028, BOIS)
    c.poly([(-0.05, 0.24), (0.05, 0.24), (0.13, 0), (-0.13, 0)], OSIER)
    for x in (-0.06, 0.0, 0.06):
        c.trait([(x * 0.6, 0.20), (x * 1.5, 0.02)])


def echelle(c, h=1.5, l=0.36):
    for s in (-1, 1):
        c.rect(s * l / 2, 0, 0.04, h, BOIS, t=FIN)
    for k in range(int(h / 0.24)):
        c.rect(0, 0.14 + 0.24 * k, l, 0.035, clair(BOIS, 0.15), t=FIN)


def seau(c, h=0.28, col=ZINC):
    c.fil([(x, y + h * 0.95) for x, y in cercle(12, h * 0.46, h * 0.40, 0, 180)], 0.014, FER, t=FIN)
    c.poly([(-h * 0.34, 0), (h * 0.34, 0), (h * 0.48, h), (-h * 0.48, h)], col)
    c.trait([(-h * 0.45, h * 0.80), (h * 0.45, h * 0.80)])


def fauteuil(c, col=0xA5485A, l=0.72):
    for s in (-1, 1):
        c.rect(s * l * 0.36, 0, 0.05, 0.12, BOIS2, t=FIN)
    c.rect(0, 0.36, l * 0.80, 0.46, col, r=0.12)
    c.rect(0, 0.10, l * 0.84, 0.24, clair(col, 0.10), r=0.04)
    c.rect(0, 0.28, l * 0.62, 0.13, clair(col, 0.25), r=0.05)
    for s in (-1, 1):
        c.rect(s * l * 0.42, 0.10, l * 0.18, 0.38, col, r=0.07)
    for x, y in ((-0.12, 0.66), (0.12, 0.66), (0.0, 0.56)):
        c.ell(x * l / 0.72, y, 0.014, 0.014, sombre(col, 0.4), t=0)


def lampe(c, h=0.6, col=0xF0C96A, pied=OR):
    c.ell(0, 0.015, h * 0.16, 0.022, pied)
    c.fil([(0, 0.02), (0, h * 0.64)], 0.024, pied, t=FIN)
    c.poly([(-h * 0.24, h * 0.60), (h * 0.24, h * 0.60), (h * 0.14, h), (-h * 0.14, h)], col)


def suspension(c, y, col=0xE2A33A, r=0.16, haut=1.72):
    corde(c, 0, y + r * 0.8, haut)
    c.poly([(x, max(v, 0) + y) for x, v in cercle(18, r, r * 0.85, 0, 180)], col, rond=0.012)
    c.ell(0, y, r * 0.35, r * 0.24, 0xFFF3B8, t=FIN)


def coussin(c, col, l=0.34):
    c.poly([(-l / 2, 0.0), (0, 0.03), (l / 2, 0.0), (l / 2 - 0.03, l * 0.36), (l / 2, l * 0.72), (0, l * 0.68), (-l / 2, l * 0.72), (-l / 2 + 0.03, l * 0.36)], col, rond=0.03)
    c.ell(0, l * 0.36, 0.02, 0.02, sombre(col, 0.4), t=FIN)


def vase(c, col=0x3F78A6, h=0.32):
    c.poly([(-h * 0.16, 0), (h * 0.16, 0), (h * 0.27, h * 0.42), (h * 0.11, h * 0.78), (h * 0.17, h), (-h * 0.17, h), (-h * 0.11, h * 0.78), (-h * 0.27, h * 0.42)], col, rond=0.02)
    c.trait([(-h * 0.24, h * 0.52), (h * 0.24, h * 0.52)])
    c.trait([(-h * 0.24, h * 0.32), (h * 0.24, h * 0.32)])


def pendule(c, h=1.45):
    c.rect(0, 0, 0.36, 0.22, BOIS2)
    c.rect(0, 0.20, 0.27, 0.78, BOIS)
    c.rect(0, 0.28, 0.17, 0.62, 0x5C3A24, t=FIN)
    c.trait([(0, 0.88), (0, 0.48)])
    c.ell(0, 0.44, 0.055, 0.055, OR)
    c.rect(0, 0.97, 0.36, 0.38, BOIS2)
    cadran(c, 0, 1.16, 0.13)
    c.poly([(-0.20, 1.35), (0.20, 1.35), (0, 1.48)], BOIS2)


def cadran(c, x, y, r, col=CREME):
    c.ell(x, y, r, r, OR)
    c.ell(x, y, r * 0.84, r * 0.84, col, t=FIN)
    for a in range(0, 360, 90):
        u, v = math.cos(math.radians(a)), math.sin(math.radians(a))
        c.trait([(x + u * r * 0.62, y + v * r * 0.62), (x + u * r * 0.76, y + v * r * 0.76)])
    c.trait([(x, y), (x, y + r * 0.56)], 0.018)
    c.trait([(x, y), (x + r * 0.40, y - r * 0.14)], 0.018)


def gramophone(c):
    c.rect(0, 0, 0.32, 0.15, BOIS2)
    c.ell(0, 0.165, 0.14, 0.022, NOIR)
    c.fil([(0.10, 0.17), (0.12, 0.30), (0.04, 0.36)], 0.03, OR, t=FIN)
    c.poly([(0.05, 0.33), (-0.02, 0.42), (-0.26, 0.44), (-0.18, 0.62), (-0.02, 0.74), (0.02, 0.50)], OR, rond=0.03)
    c.ell(-0.16, 0.59, 0.075, 0.17, 0xB98526, angle=-38)


def machine_a_laver(c, h=0.72, col=BLANC, eau=0x7FC4D8):
    c.rect(0, 0, h * 0.86, h, col, r=0.015)
    c.trait([(-h * 0.43, h * 0.82), (h * 0.43, h * 0.82)])
    c.ell(0, h * 0.42, h * 0.29, h * 0.29, ZINC)
    c.ell(0, h * 0.42, h * 0.22, h * 0.22, eau, t=FIN)
    c.poly([(x * h * 0.21, h * 0.42 + min(y, 0.1 * math.sin(x * 6)) * h * 0.21) for x, y in cercle(24, 1.0)], ROSE, t=0)
    c.ell(-h * 0.07, h * 0.50, h * 0.04, h * 0.03, BLANC, t=0)
    c.ell(h * 0.30, h * 0.91, 0.028, 0.028, FER, t=FIN)
    c.rect(-h * 0.22, h * 0.875, h * 0.24, h * 0.07, 0xB9C6CE, t=FIN)


def fer_a_repasser(c):
    c.fil([(-0.09, 0.10), (-0.08, 0.16), (0.06, 0.16), (0.09, 0.09)], 0.028, NOIR, t=FIN)
    c.poly([(-0.14, 0), (0.17, 0), (0.08, 0.085), (-0.12, 0.10)], 0x3FA0C0, rond=0.015)
    c.rect(0.01, -0.005, 0.32, 0.025, ZINC, t=FIN)


def aspirateur(c, col=ROUGE):
    c.fil([(0.06, 0.18), (0.22, 0.34), (0.36, 0.50), (0.44, 0.06)], 0.035, FER, t=FIN)
    c.rect(0.46, 0, 0.18, 0.05, FER)
    c.rect(0, 0.04, 0.34, 0.20, col, r=0.08)
    c.ell(-0.08, 0.06, 0.055, 0.055, NOIR)
    c.ell(0.10, 0.05, 0.035, 0.035, NOIR)


def grille_pain(c, col=0xE0A02E):
    for x in (-0.05, 0.05):
        c.rect(x, 0.12, 0.08, 0.12, PAIN, r=0.02)
    c.rect(0, 0, 0.28, 0.17, col, r=0.05)
    c.rect(0.15, 0.06, 0.03, 0.03, NOIR, t=FIN)


def telephone(c, h=0.17, col=NOIR, dedans=0x58B4D8):
    c.rect(0, 0, h * 0.52, h, col, r=h * 0.07)
    c.rect(0, h * 0.08, h * 0.44, h * 0.82, dedans, t=0)
    for i in range(3):
        for j in range(3):
            c.rect((i - 1) * h * 0.13, h * (0.24 + 0.18 * j), h * 0.08, h * 0.08, VIVES[(i * 3 + j) % 8], t=0)


# ------------------------------------------------------------- Fleurs et bêtes ----

def bouquet(c, col, r=0.17, sorte=0):
    """Un seau de zinc plein de fleurs."""
    for a, d in ((-40, 1.0), (40, 1.0), (0, 1.12), (-20, 0.7), (20, 0.7)):
        u, v = math.sin(math.radians(a)), math.cos(math.radians(a))
        c.trait([(u * 0.02, 0.18), (u * r * d * 1.2, 0.22 + v * r * d)], 0.016)
    c.ell(0, 0.28, r * 0.85, r * 0.52, 0x4F8F4C)
    for k, (x, y) in enumerate(((-0.8, 0.30), (0.8, 0.30), (-0.42, 0.62), (0.42, 0.62), (0.0, 0.42), (-0.05, 0.95), (0.55, 0.05), (-0.55, 0.0))):
        fleur(c, x * r, 0.26 + y * r, r * 0.30, col if k % 3 else clair(col, 0.35), sorte)
    c.poly([(-r * 0.50, 0), (r * 0.50, 0), (r * 0.66, 0.22), (-r * 0.66, 0.22)], ZINC)
    c.trait([(-r * 0.62, 0.17), (r * 0.62, 0.17)])


def fleur(c, x, y, r, col, sorte=0):
    if sorte == 1:       # tulipe
        c.poly([(x - r * 0.7, y - r * 0.6), (x + r * 0.7, y - r * 0.6), (x + r * 0.8, y + r * 0.8), (x + r * 0.3, y + r * 0.3), (x, y + r), (x - r * 0.3, y + r * 0.3), (x - r * 0.8, y + r * 0.8)], col, rond=0.008)
        return
    for k in range(6):
        a = math.radians(60 * k + 15)
        c.ell(x + r * 0.62 * math.cos(a), y + r * 0.62 * math.sin(a), r * 0.42, r * 0.42, col, t=FIN)
    c.ell(x, y, r * 0.38, r * 0.38, JAUNE if col != JAUNE else BOIS2, t=FIN)


def suspendue(c, y=1.10):
    """Une plante qui retombe de son panier."""
    corde(c, 0, y + 0.24)
    for s in (-1, 1):
        c.trait([(s * 0.13, y), (0, y + 0.24)])
        for k in range(3):
            x = s * (0.05 + 0.07 * k)
            c.fil([(x, y), (x * 1.5, y - 0.16 - 0.05 * k), (x * 1.4, y - 0.30 - 0.04 * k)], 0.032, 0x5BA05A, t=FIN)
    c.poly([(x, y - 0.0 + min(v, 0)) for x, v in cercle(16, 0.14, 0.13, 180, 360)], OSIER)
    c.ell(0, y + 0.02, 0.15, 0.06, 0x4C8F50)


def chat(c, h=0.36, col=0x5A5560):
    c.fil([(h * 0.24, h * 0.08), (h * 0.50, h * 0.12), (h * 0.52, h * 0.40)], h * 0.10, col)
    c.ell(0, h * 0.30, h * 0.27, h * 0.32, col)
    for s in (-1, 1):
        c.poly([(s * h * 0.20, h * 0.78), (s * h * 0.21, h * 1.04), (s * h * 0.04, h * 0.90)], col)
    c.ell(0, h * 0.74, h * 0.22, h * 0.19, col)
    for s in (-1, 1):
        c.ell(s * h * 0.09, h * 0.77, h * 0.040, h * 0.050, 0xF2E27A, t=FIN)
        c.rect(s * h * 0.09, h * 0.735, h * 0.018, h * 0.07, NOIR, t=0)
        c.trait([(s * h * 0.12, h * 0.68), (s * h * 0.32, h * 0.70)])
    c.ell(0, h * 0.68, h * 0.028, h * 0.020, ROSE, t=0)


def chien(c, h=0.42, col=0xD9A05A):
    c.fil([(-h * 0.36, h * 0.40), (-h * 0.50, h * 0.62)], h * 0.09, col)
    for x in (-0.28, -0.12, 0.18, 0.30):
        c.rect(x * h, 0, h * 0.11, h * 0.30, col)
    c.rect(0, h * 0.24, h * 0.76, h * 0.32, col, r=h * 0.12)
    c.ell(h * 0.38, h * 0.72, h * 0.21, h * 0.19, col)
    c.ell(h * 0.54, h * 0.66, h * 0.12, h * 0.09, clair(col, 0.4))
    c.ell(h * 0.63, h * 0.70, h * 0.040, h * 0.032, NOIR, t=0)
    c.ell(h * 0.22, h * 0.70, h * 0.08, h * 0.17, sombre(col, 0.35), angle=-12)
    c.ell(h * 0.42, h * 0.78, h * 0.026, h * 0.032, NOIR, t=0)
    c.rect(h * 0.27, h * 0.48, h * 0.24, h * 0.06, ROUGE, t=FIN)


def perroquet(c, col=0x3FA35A):
    c.poly([(-0.05, 0.02), (0.03, 0.02), (0.0, -0.17), (-0.05, -0.17)], BLEU)
    c.ell(0, 0.10, 0.065, 0.11, col)
    c.ell(-0.02, 0.09, 0.035, 0.085, ROUGE, t=FIN)
    c.ell(0.015, 0.235, 0.058, 0.058, col)
    c.poly([(0.06, 0.26), (0.115, 0.23), (0.07, 0.195)], JAUNE, t=FIN)
    c.ell(0.03, 0.25, 0.013, 0.013, NOIR, t=0)


def cage(c, h=0.55):
    corde(c, 0, h)
    with c.a(0, 0.18):
        perroquet(c)
    c.trait([(-0.12, 0.17), (0.12, 0.17)], 0.018)
    for k in range(-2, 3):
        x = k * 0.085
        c.trait([(x, 0.03), (x, h * 0.72), (x * 0.4, h * 0.94)], 0.010)
    c.rect(0, 0, 0.40, 0.045, OR)
    c.trait([(-0.17, h * 0.72), (0.17, h * 0.72)])


def aquarium(c, l=0.62, h=0.40):
    c.rect(0, 0, l, h, 0x7CCBE0)
    c.rect(0, 0, l, 0.06, 0xE3CD94, t=FIN)
    for x in (-0.22, 0.2, 0.25):
        c.fil([(x, 0.05), (x + 0.03, 0.15), (x - 0.01, 0.25)], 0.022, 0x3F9A5A, t=FIN)
    for x, y, col, s in ((-0.10, 0.22, ORANGE, 1), (0.10, 0.14, ROUGE, -1), (0.06, 0.30, JAUNE, 1)):
        with c.a(x, y, 1.0, 0, s < 0):
            poisson(c, 0.15, col, clair(col, 0.4))
    c.rect(0, h - 0.02, l + 0.02, 0.05, NOIR)


# ------------------------------------------------------------- Corps et figures ----

def tete(c, cheveux=0x7A4528, coupe=0, h=0.34, peau=PEAU, moustache=False, couronne=False):
    """Une tête à coiffer sur son pied, avec une coupe discutable."""
    c.rect(0, 0, h * 0.34, 0.03, FER)
    c.fil([(0, 0.02), (0, h * 0.42)], h * 0.15, peau)
    if coupe == 1:       # longs
        c.rect(0, h * 0.18, h * 0.76, h * 0.84, cheveux, r=0.06)
    if coupe == 2:       # choucroute
        c.ell(0, h * 1.20, h * 0.36, h * 0.46, cheveux)
        c.trait([(-h * 0.28, h * 1.10), (0, h * 1.26), (h * 0.28, h * 1.10)])
        c.trait([(-h * 0.22, h * 1.35), (0, h * 1.48), (h * 0.22, h * 1.35)])
    c.ell(0, h * 0.68, h * 0.27, h * 0.32, peau)
    if coupe == 0:       # crête
        c.poly([(-h * 0.10, h * 0.92), (-h * 0.26, h * 1.18), (-h * 0.10, h * 1.10), (-h * 0.08, h * 1.40), (h * 0.04, h * 1.14), (h * 0.14, h * 1.34), (h * 0.14, h * 1.06), (h * 0.28, h * 1.12), (h * 0.12, h * 0.92)], cheveux)
    elif coupe == 1:
        c.poly([(-h * 0.32, h * 0.72), (-h * 0.26, h * 1.02), (0, h * 1.10), (h * 0.26, h * 1.02), (h * 0.32, h * 0.72), (h * 0.10, h * 0.90), (-h * 0.16, h * 0.86)], cheveux, rond=0.02)
    elif coupe == 2:
        c.poly([(-h * 0.28, h * 0.76), (-h * 0.24, h * 1.0), (h * 0.24, h * 1.0), (h * 0.28, h * 0.76), (0, h * 0.90)], cheveux)
    elif coupe == 3:     # bol
        c.poly([(-h * 0.32, h * 0.66), (-h * 0.30, h * 0.96), (0, h * 1.10), (h * 0.30, h * 0.96), (h * 0.32, h * 0.66), (h * 0.24, h * 0.78), (-h * 0.24, h * 0.78)], cheveux, rond=0.02)
    for s in (-1, 1):
        c.trait([(s * h * 0.17, h * 0.68), (s * h * 0.07, h * 0.68)], 0.015)
    c.trait([(-h * 0.05, h * 0.49), (h * 0.05, h * 0.49)])
    if moustache:
        for s in (-1, 1):
            c.poly([(0, h * 0.56), (s * h * 0.10, h * 0.60), (s * h * 0.24, h * 0.54), (s * h * 0.10, h * 0.50)], cheveux, t=FIN, rond=0.008)
    if couronne:
        couronne_or(c, 0, h * 0.98, h * 0.5)


def couronne_or(c, x, y, l):
    c.poly([(x - l / 2, y), (x + l / 2, y), (x + l * 0.58, y + l * 0.52), (x + l * 0.26, y + l * 0.24), (x, y + l * 0.60), (x - l * 0.26, y + l * 0.24), (x - l * 0.58, y + l * 0.52)], OR)
    for u in (-0.58, 0.0, 0.58):
        c.ell(x + u * l, y + l * (0.60 if u == 0 else 0.54), 0.018, 0.018, ROUGE, t=FIN)


def buste_bijoux(c, h=0.36, col=0x2E2A3A, perle=OR):
    c.poly([(-h * 0.30, 0), (h * 0.30, 0), (h * 0.40, h * 0.42), (h * 0.12, h * 0.62), (h * 0.10, h), (-h * 0.10, h), (-h * 0.12, h * 0.62), (-h * 0.40, h * 0.42)], col, rond=0.025)
    for k in range(9):
        a = math.radians(200 + 140 * k / 8)
        c.ell(h * 0.21 * math.cos(a), h * 0.66 + h * 0.34 * math.sin(a), 0.014, 0.014, perle, t=FIN)
    c.poly([(0, h * 0.18), (0.028, h * 0.25), (0, h * 0.31), (-0.028, h * 0.25)], 0x78D0E8, t=FIN)


def lunettes(c, l=0.24, monture=NOIR, verre=0xCFE8F0):
    for s in (-1, 1):
        c.ell(s * l * 0.27, 0, l * 0.21, l * 0.17, verre, t=FIN)
        c.anneau(s * l * 0.27, 0, l * 0.225, l * 0.185, max(l * 0.045, 0.014), monture, FIN if l < 0.5 else TRAIT)
        c.trait([(s * l * 0.49, l * 0.04), (s * l * 0.60, l * 0.08)], 0.022)
    c.fil([(-l * 0.07, l * 0.03), (0, l * 0.07), (l * 0.07, l * 0.03)], 0.018, monture, t=FIN)


def moustache(c, l=0.6, col=0x4A2F22):
    for s in (-1, 1):
        c.poly([(0, l * 0.02), (s * l * 0.14, l * 0.10), (s * l * 0.32, l * 0.06), (s * l * 0.48, l * 0.16), (s * l * 0.52, l * 0.06), (s * l * 0.40, -l * 0.05), (s * l * 0.18, -l * 0.08), (0, -l * 0.03)], col, rond=0.02)


def oreille(c, h=0.8):
    """Une grande oreille de plâtre, lobe en bas."""
    c.poly([(x * h, y * h) for x, y in ((0.02, 0.02), (0.15, 0.06), (0.19, 0.20), (0.27, 0.40), (0.34, 0.62), (0.30, 0.86), (0.12, 0.99), (-0.10, 0.99), (-0.26, 0.84), (-0.30, 0.60), (-0.24, 0.42), (-0.20, 0.24), (-0.12, 0.08))], PEAU, rond=0.10)
    c.trait([(x * h, y * h) for x, y in lisse([(0.10, 0.20), (0.18, 0.42), (0.24, 0.62), (0.20, 0.82), (0.06, 0.89), (-0.10, 0.86), (-0.18, 0.72), (-0.17, 0.60)])], 0.026)
    c.poly([(x * h, y * h) for x, y in lisse([(-0.08, 0.30), (0.02, 0.26), (0.08, 0.36), (0.07, 0.48), (0.13, 0.62), (0.06, 0.74), (-0.06, 0.70), (-0.10, 0.56), (-0.02, 0.44)])], sombre(PEAU, 0.35), t=FIN)


def ciseaux(c, l=0.5, col=ZINC):
    """Ouverts, la pointe en haut."""
    for s in (-1, 1):
        with c.a(0, l * 0.40, 1.0, s * 15):
            c.fil([(0, 0), (0, -l * 0.14)], 0.04, ROUGE, t=FIN)
            c.anneau(0, -l * 0.25, l * 0.105, l * 0.145, l * 0.042, ROUGE)
            c.poly([(-0.030, -0.02), (0.030, -0.02), (0.026, l * 0.40), (0.0, l * 0.60), (-0.016, l * 0.36)], col)
    c.ell(0, l * 0.40, 0.020, 0.020, NOIR, t=0)


def peigne(c, l=0.5, col=0x3FA7A6):
    n = 11
    pas = l / n
    dents = [box(-l / 2 + pas * (k + 0.18), 0, -l / 2 + pas * (k + 0.82), 0.12) for k in range(n)]
    c.forme(unary_union(dents + [box(-l / 2, 0.10, l / 2, 0.17)]), col, FIN)


def flacon(c, col, h=0.2, sorte=0):
    if sorte == 0:
        c.rect(0, 0, h * 0.42, h * 0.76, col, r=0.012)
        c.rect(0, h * 0.76, h * 0.20, h * 0.24, clair(col, 0.5), t=FIN)
        c.rect(0, h * 0.24, h * 0.30, h * 0.24, BLANC, t=0)
    elif sorte == 1:     # rond, à bouchon de cristal
        c.ell(0, h * 0.36, h * 0.36, h * 0.36, col)
        c.ell(-h * 0.12, h * 0.48, h * 0.08, h * 0.06, clair(col, 0.7), t=0)
        c.rect(0, h * 0.68, h * 0.18, h * 0.10, OR, t=FIN)
        c.poly([(0, h * 1.06), (h * 0.12, h * 0.92), (0, h * 0.77), (-h * 0.12, h * 0.92)], VERRE)
    else:                # carré, à poire
        c.poly([(-h * 0.30, 0), (h * 0.30, 0), (h * 0.24, h * 0.62), (-h * 0.24, h * 0.62)], col)
        c.rect(0, h * 0.62, h * 0.16, h * 0.16, OR, t=FIN)
        c.trait([(h * 0.06, h * 0.74), (h * 0.36, h * 0.86)], 0.018)
        c.ell(h * 0.44, h * 0.86, h * 0.11, h * 0.09, ROSE)


def vernis(c, col, h=0.12):
    c.rect(0, 0, h * 0.46, h * 0.52, col, r=0.01)
    c.rect(0, h * 0.52, h * 0.20, h * 0.48, NOIR, t=FIN)


def main_(c, h=0.6, ongles=ROUGE):
    c.rect(0, 0, h * 0.30, h * 0.26, BLANC)
    c.rect(0, h * 0.18, h * 0.36, h * 0.34, PEAU, r=0.04)
    for k, (x, l, a) in enumerate(((-0.14, 0.36, 9), (-0.045, 0.43, 3), (0.05, 0.40, -3), (0.14, 0.30, -10))):
        with c.a(x * h, h * 0.46, 1.0, a):
            c.fil([(0, 0), (0, h * l)], h * 0.085, PEAU)
            c.ell(0, h * l + 0.008, h * 0.034, h * 0.05, VIVES[k] if ongles is None else ongles, t=FIN)
    with c.a(-h * 0.16, h * 0.26, 1.0, 48):
        c.fil([(0, 0), (0, h * 0.24)], h * 0.095, PEAU)
        c.ell(0, h * 0.25, h * 0.036, h * 0.05, ongles or ORANGE, t=FIN)


# ---------------------------------------------------------- Roues, voyages, murs ----

def velo(c, l=1.25, col=0xD0532F):
    r = l * 0.215
    for x in (-0.31, 0.31):
        c.anneau(x * l, r, r, r, 0.036, NOIR, FIN)
        for a in range(0, 180, 30):
            u, v = math.cos(math.radians(a)) * (r - 0.03), math.sin(math.radians(a)) * (r - 0.03)
            c.trait([(x * l - u, r - v), (x * l + u, r + v)], 0.007)
    ar, pe, se, gu, av = (-0.31 * l, r), (-0.05 * l, r * 0.95), (-0.13 * l, r * 2.35), (0.21 * l, r * 2.40), (0.31 * l, r)
    for p, q in ((ar, pe), (pe, se), (se, ar), (se, gu), (gu, pe), (gu, av)):
        c.fil([p, q], 0.034, col, t=FIN)
    c.fil([se, (se[0] - 0.02, se[1] + 0.10)], 0.024, ZINC, t=FIN)
    c.rect(se[0] - 0.02, se[1] + 0.09, 0.19, 0.045, BOIS2, r=0.02)
    c.fil([gu, (gu[0] - 0.015, gu[1] + 0.13), (gu[0] + 0.10, gu[1] + 0.14)], 0.026, NOIR, t=FIN)
    c.ell(pe[0], pe[1], 0.055, 0.055, ZINC)
    c.fil([pe, (pe[0] + 0.05, pe[1] - 0.12)], 0.02, FER, t=FIN)


def pneu(c, r=0.27):
    c.ell(0, r, r, r, 0x34323A)
    for a in range(0, 360, 20):
        u, v = math.cos(math.radians(a)), math.sin(math.radians(a))
        c.trait([(u * r * 0.86, r + v * r * 0.86), (u * r, r + v * r)], 0.014)
    c.ell(0, r, r * 0.58, r * 0.58, ZINC)
    c.ell(0, r, r * 0.16, r * 0.16, NOIR, t=0)
    for a in range(0, 360, 72):
        c.ell(r * 0.36 * math.cos(math.radians(a)), r + r * 0.36 * math.sin(math.radians(a)), r * 0.08, r * 0.08, FER, t=0)


def auto(c, l=0.9, col=ROUGE):
    c.poly([(-l * 0.30, l * 0.20), (-l * 0.18, l * 0.38), (l * 0.14, l * 0.38), (l * 0.28, l * 0.20)], col, rond=0.03)
    for s, w in ((-0.105, 0.14), (0.07, 0.15)):
        c.poly([(s * l - w * l * 0.5, l * 0.215), (s * l - w * l * 0.32, l * 0.335), (s * l + w * l * 0.32, l * 0.335), (s * l + w * l * 0.5, l * 0.215)], VERRE, t=FIN)
    c.rect(0, l * 0.07, l, l * 0.17, col, r=0.05)
    c.ell(l * 0.46, l * 0.17, 0.028, 0.028, JAUNE, t=FIN)
    for x in (-0.28, 0.28):
        c.ell(x * l, l * 0.075, l * 0.085, l * 0.085, NOIR)
        c.ell(x * l, l * 0.075, l * 0.04, l * 0.04, ZINC, t=FIN)


def panneau_routier(c, sorte=0, h=0.95):
    c.rect(0, 0, 0.035, h * 0.72, ZINC, t=FIN)
    y = h * 0.82
    if sorte == 0:
        c.poly([(x, v + y) for x, v in cercle(8, 0.17, 0.17, 22.5, 382.5)], ROUGE)
        c.texte(0, y, "STOP", 0.085, BLANC)
    elif sorte == 1:
        c.poly([(-0.19, y - 0.13), (0.19, y - 0.13), (0, y + 0.18)], ROUGE, rond=0.03)
        c.poly([(-0.12, y - 0.085), (0.12, y - 0.085), (0, y + 0.105)], BLANC, t=0)
        c.rect(0, y - 0.02, 0.022, 0.07, NOIR, t=0)
        c.ell(0, y - 0.05, 0.014, 0.014, NOIR, t=0)
    else:
        c.ell(0, y, 0.16, 0.16, ROUGE)
        c.ell(0, y, 0.115, 0.115, BLANC, t=0)
        c.texte(0, y, "50", 0.12, NOIR)


def cone(c, h=0.32):
    c.rect(0, 0, h * 0.72, h * 0.10, sombre(ORANGE))
    g = c.poly([(-h * 0.26, h * 0.10), (h * 0.26, h * 0.10), (h * 0.05, h), (-h * 0.05, h)], ORANGE)
    c.rayures(g, BLANC, h * 0.42, 0.42, decale=-h * 0.06)


def avion(c, l=0.9, col=BLANC):
    c.poly([(-l * 0.44, 0.0), (-l * 0.55, l * 0.19), (-l * 0.44, l * 0.19), (-l * 0.32, l * 0.04)], ROUGE)
    c.poly([(-l * 0.48, 0), (l * 0.36, -l * 0.02), (l * 0.50, l * 0.03), (l * 0.40, l * 0.10), (-l * 0.40, l * 0.10)], col, rond=0.04)
    c.poly([(-l * 0.02, l * 0.04), (l * 0.12, l * 0.04), (-l * 0.14, -l * 0.18), (-l * 0.24, -l * 0.18)], ZINC)
    for k in range(6):
        c.ell(-l * 0.26 + k * l * 0.10, l * 0.066, 0.017, 0.017, BLEU, t=0)


def globe(c, r=0.2):
    c.rect(0, 0, r * 1.1, 0.03, BOIS2)
    c.fil([(0, 0.02), (0, r * 0.4)], 0.03, OR, t=FIN)
    c.fil([(x * 1.0, y + r * 1.45) for x, y in cercle(18, r * 1.12, r * 1.12, -110, 70)], 0.022, OR, t=FIN)
    c.ell(0, r * 1.45, r, r, 0x5FB0D6)
    for pts in (((-0.6, 0.3), (-0.1, 0.65), (0.05, 0.2), (-0.35, -0.1)), ((0.15, 0.1), (0.7, 0.3), (0.6, -0.35), (0.25, -0.55)), ((-0.55, -0.35), (-0.2, -0.3), (-0.3, -0.75))):
        c.poly([(x * r, y * r + r * 1.45) for x, y in pts], 0x6BB05A, t=0, rond=0.02)


def palmier(c, h=0.8):
    c.fil([(0, 0), (0.05, h * 0.4), (0.02, h * 0.78)], 0.05, BOIS2)
    for a in (-80, -45, -12, 25, 58, 85):
        with c.a(0.02, h * 0.78, 1.0, a):
            c.poly([(0, 0), (-0.045, h * 0.17), (0.0, h * 0.36), (0.045, h * 0.17)], 0x4C9A58)


def maison(c, l=0.4, mur=CREME, toit=0xC0563A):
    c.rect(0, 0, l, l * 0.62, mur)
    c.poly([(-l * 0.60, l * 0.60), (l * 0.60, l * 0.60), (0, l * 1.05)], toit)
    c.rect(0, 0, l * 0.20, l * 0.36, BOIS2, t=FIN)
    for s in (-1, 1):
        c.rect(s * l * 0.30, l * 0.26, l * 0.17, l * 0.17, VERRE, t=FIN)


def chateau(c, l=0.6, col=0x8E8894):
    """Le château d'Angers en miniature, avec ses bandes claires."""
    c.rect(0, 0, l * 0.9, l * 0.34, col)
    for x in (-0.42, -0.14, 0.14, 0.42):
        g = c.rect(x * l, 0, l * 0.20, l * 0.52, col, r=0.01)
        c.rayures(g, 0xF1E7D2, l * 0.16, 0.32)
        c.rect(x * l, l * 0.50, l * 0.24, l * 0.05, sombre(col, 0.15))


def boite_cadeau(c, col, l=0.28, ruban=JAUNE):
    c.rect(0, 0, l, l * 0.72, col)
    c.rect(0, 0, l * 0.16, l * 0.72, ruban, t=FIN)
    c.rect(0, l * 0.60, l * 1.08, l * 0.18, clair(col, 0.15))
    for s in (-1, 1):
        c.ell(s * l * 0.15, l * 0.88, l * 0.16, l * 0.10, ruban, angle=s * 25)
    c.ell(0, l * 0.83, l * 0.06, l * 0.06, ruban, t=FIN)


def lettre(c, l=0.3, col=BLANC, timbre=ROUGE):
    c.rect(0, 0, l, l * 0.64, col)
    c.trait([(-l / 2, l * 0.64), (0, l * 0.28), (l / 2, l * 0.64)])
    c.rect(l * 0.36, l * 0.40, l * 0.15, l * 0.16, timbre, t=FIN)


def ventouse_prix(c, x, y, mots, r=0.17, col=ROUGE):
    """Une étoile de réclame."""
    pts = [(x + (r if k % 2 else r * 0.80) * math.cos(math.radians(k * 11.25)), y + (r if k % 2 else r * 0.80) * math.sin(math.radians(k * 11.25))) for k in range(32)]
    c.poly(pts, col)
    c.texte(x, y, mots, r * 0.52, BLANC)


def bulle(c, x, y, mots, l=0.7, h=0.34, col=BLANC):
    pts = [(x + (l / 2 if k % 2 else l * 0.40) * math.cos(math.radians(k * 12)), y + (h * 0.62 if k % 2 else h * 0.46) * math.sin(math.radians(k * 12))) for k in range(30)]
    c.poly(pts, col)
    c.texte(x, y, mots, h * 0.42, ROUGE, "Bangers-Regular")


def bougie(c, h=0.16, col=CREME):
    c.rect(0, 0, 0.07, h, col, r=0.01)
    c.trait([(0, h), (0, h + 0.025)])
    c.poly([(0, h + 0.10), (0.024, h + 0.045), (0, h + 0.02), (-0.024, h + 0.045)], 0xFFC23E, t=FIN, rond=0.006)


def croix_verte(c, x, y, l, col=0x35A35F):
    e = l * 0.34
    c.poly([(x - e / 2, y - l / 2), (x + e / 2, y - l / 2), (x + e / 2, y - e / 2), (x + l / 2, y - e / 2), (x + l / 2, y + e / 2), (x + e / 2, y + e / 2), (x + e / 2, y + l / 2), (x - e / 2, y + l / 2),
            (x - e / 2, y + e / 2), (x - l / 2, y + e / 2), (x - l / 2, y - e / 2), (x - e / 2, y - e / 2)], col)


def crane(c, h=0.3):
    c.rect(0, 0, h * 0.42, h * 0.32, CREME, r=0.02)
    c.ell(0, h * 0.60, h * 0.40, h * 0.38, CREME)
    c.rect(0, h * 0.06, h * 0.36, h * 0.26, CREME, t=0)
    for s in (-1, 1):
        c.ell(s * h * 0.16, h * 0.56, h * 0.11, h * 0.12, NOIR, t=0)
    c.poly([(0, h * 0.42), (h * 0.05, h * 0.30), (-h * 0.05, h * 0.30)], NOIR, t=0)
    for k in (-1, 0, 1):
        c.trait([(k * h * 0.09, 0.01), (k * h * 0.09, h * 0.18)])


def coeur(c, x, y, r, col=ROUGE):
    pts = []
    for k in range(40):
        t = math.tau * k / 40
        pts.append((x + r * 0.062 * 16 * math.sin(t) ** 3, y + r * 0.062 * (13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t))))
    c.poly(pts, col)


def bobine(c, col, h=0.16):
    c.rect(0, 0, h * 0.62, h * 0.14, BOIS)
    c.rect(0, h * 0.12, h * 0.50, h * 0.72, col)
    for k in range(1, 4):
        c.trait([(-h * 0.25, h * (0.12 + 0.18 * k)), (h * 0.25, h * (0.16 + 0.18 * k))], 0.008)
    c.rect(0, h * 0.84, h * 0.62, h * 0.14, BOIS)


def pelote(c, col, r=0.09, aiguilles=False):
    if aiguilles:
        for a in (-35, 30):
            with c.a(0, r, 1.0, a):
                c.fil([(0, 0), (0, r * 2.5)], 0.016, BOIS, t=FIN)
                c.ell(0, r * 2.55, 0.018, 0.018, ROUGE, t=FIN)
    c.ell(0, r, r, r, col)
    for k in (-0.45, 0.0, 0.45):
        c.trait([(r * (k + 0.30 * math.cos(math.radians(a))), r + r * 0.86 * math.sin(math.radians(a)) * math.sqrt(max(1 - k * k * 1.4, 0.1))) for a in range(-70, 71, 20)])


def machine_a_coudre(c):
    c.rect(0, 0, 0.46, 0.05, BOIS2)
    c.rect(0.15, 0.05, 0.11, 0.25, NOIR, r=0.02)
    c.rect(0, 0.22, 0.40, 0.10, NOIR, r=0.03)
    c.rect(-0.17, 0.10, 0.07, 0.16, NOIR, r=0.015)
    c.trait([(-0.17, 0.10), (-0.17, 0.05)])
    c.ell(0.23, 0.24, 0.06, 0.06, ZINC)
    c.trait([(-0.06, 0.27), (0.08, 0.27)], 0.018)
    c.rect(0.0, 0.32, 0.05, 0.07, ROUGE, t=FIN)


def appareil_photo(c, l=0.34):
    for a in (-16, 0, 16):
        with c.a(0, 0.80, 1.0, 180 + a):
            c.fil([(0, 0), (0, 0.80 / math.cos(math.radians(a)))], 0.028, BOIS2, t=FIN)
    c.rect(0, 0.80, l, l * 0.72, 0x3A3540)
    c.rect(-l * 0.22, 0.80 + l * 0.70, l * 0.30, l * 0.14, 0x3A3540)
    c.ell(0, 0.80 + l * 0.35, l * 0.27, l * 0.27, ZINC)
    c.ell(0, 0.80 + l * 0.35, l * 0.18, l * 0.18, 0x3E6A8A, t=FIN)
    c.ell(-l * 0.06, 0.80 + l * 0.42, l * 0.05, l * 0.04, BLANC, t=0)


def haltere(c, l=0.4, col=0x3A3A46):
    c.rect(0, 0.075, l * 0.6, 0.03, ZINC, t=FIN)
    for s in (-1, 1):
        c.rect(s * l * 0.33, 0, l * 0.13, 0.18, col, r=0.015)
        c.rect(s * l * 0.45, 0.03, l * 0.10, 0.12, col, r=0.012)


def urne(c, h=0.34, col=0x6A5B7A):
    c.rect(0, 0, h * 0.40, h * 0.08, OR)
    c.poly([(-h * 0.14, h * 0.08), (h * 0.14, h * 0.08), (h * 0.32, h * 0.54), (h * 0.22, h * 0.76), (-h * 0.22, h * 0.76), (-h * 0.32, h * 0.54)], col, rond=0.02)
    c.poly([(-h * 0.24, h * 0.76), (h * 0.24, h * 0.76), (0.0, h * 0.94)], col)
    c.ell(0, h * 0.97, 0.02, 0.02, OR, t=FIN)


def tirelire(c, l=0.56, col=0xF0A0B0):
    c.fil([(-l * 0.48, l * 0.36), (-l * 0.58, l * 0.44), (-l * 0.52, l * 0.50)], 0.022, col, t=FIN)
    for x in (-0.28, -0.12, 0.14, 0.28):
        c.rect(x * l, 0, l * 0.11, l * 0.18, sombre(col, 0.06))
    c.ell(0, l * 0.36, l * 0.46, l * 0.29, col)
    c.poly([(l * 0.20, l * 0.58), (l * 0.32, l * 0.76), (l * 0.36, l * 0.52)], sombre(col, 0.08))
    c.ell(l * 0.44, l * 0.34, l * 0.10, l * 0.11, clair(col, 0.25))
    for k in (-1, 1):
        c.ell(l * 0.44 + k * l * 0.03, l * 0.34, 0.012, 0.017, NOIR, t=0)
    c.ell(l * 0.28, l * 0.45, 0.016, 0.019, NOIR, t=0)
    c.rect(-l * 0.05, l * 0.60, l * 0.18, 0.018, NOIR, t=0)
    c.ell(-l * 0.05, l * 0.74, l * 0.09, l * 0.09, OR)


def pieces(c, n=5, r=0.055):
    for k in range(n):
        c.rect(0.006 * (k % 3 - 1), k * 0.03, 2 * r, 0.03, OR, r=0.008, t=FIN)


def lanterne(c, y=1.05, col=0xD8362B, r=0.17):
    corde(c, 0, y + r * 1.5)
    c.ell(0, y + r * 0.62, r, r * 0.80, col)
    for x in (-0.5, 0.0, 0.5):
        c.trait([(x * r, y + r * 0.62 - r * 0.72 * math.sqrt(1 - x * x)), (x * r * 1.2, y + r * 0.62), (x * r, y + r * 0.62 + r * 0.72 * math.sqrt(1 - x * x))])
    c.rect(0, y + r * 1.34, r * 0.8, 0.035, OR, t=FIN)
    c.rect(0, y - r * 0.24, r * 0.8, 0.035, OR, t=FIN)
    for k in (-1, 0, 1):
        c.trait([(k * 0.022, y - r * 0.24), (k * 0.026, y - r * 0.24 - 0.10)])


def chat_porte_bonheur(c, h=0.42):
    c.ell(0, h * 0.30, h * 0.30, h * 0.31, BLANC)
    for s in (-1, 1):
        c.poly([(s * h * 0.26, h * 0.82), (s * h * 0.26, h * 1.06), (s * h * 0.05, h * 0.95)], ROUGE)
    c.ell(0, h * 0.74, h * 0.28, h * 0.24, BLANC)
    for s in (-1, 1):
        c.trait([(s * h * 0.06, h * 0.76), (s * h * 0.12, h * 0.80), (s * h * 0.18, h * 0.76)], 0.016)
    c.ell(0, h * 0.69, h * 0.03, h * 0.02, ROUGE, t=0)
    c.rect(0, h * 0.49, h * 0.42, h * 0.06, ROUGE, t=FIN)
    c.ell(0, h * 0.47, 0.022, 0.022, OR, t=FIN)
    c.ell(-h * 0.02, h * 0.24, h * 0.13, h * 0.16, OR)
    c.fil([(h * 0.24, h * 0.50), (h * 0.34, h * 0.92)], h * 0.13, BLANC)


def sapin_de_noel(c, h=0.9):
    c.rect(0, 0, 0.09, h * 0.16, BOIS2)
    for k in range(3):
        l = h * (0.34 - 0.07 * k)
        y = h * (0.12 + 0.24 * k)
        c.poly([(-l, y), (l, y), (0, y + h * 0.40)], 0x3F7F4E)
    for x, y, col in ((-0.16, 0.20, ROUGE), (0.12, 0.26, JAUNE), (-0.05, 0.42, BLEU), (0.10, 0.52, ROUGE), (-0.04, 0.68, JAUNE)):
        c.ell(x * h, y * h, 0.028, 0.028, col, t=FIN)
