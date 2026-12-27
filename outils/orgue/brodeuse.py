"""La Brodeuse (quête 6), en skia : une dame de fils dans un vitrail imaginaire. Chaque aplat est un point de satin, chaque contour un
cordonnet, ses cheveux sont des écheveaux, son auréole un tambour à broder, et le bas de l'ouvrage n'est pas fini.

    python3 outils/orgue/brodeuse.py textures/brodeuse.webp textures/brodeuse_mines.webp textures/brodeuse_sceaux.webp

La première image est l'ouvrage, sans yeux ni bouche (1024 × 1536). La seconde porte ses mines : sept regards, ouverts puis fermés, et
quatre bouches, de plus en plus ouvertes (scripts/brodeuse.gd dit laquelle, shaders/brodeuse.gdshader la pose). La troisième : un tambour
de toile, puis les cinq sceaux du jeu (interface/objets.png), brodés, en cases de 256.
"""
import math
import random
import sys

import numpy as np
import skia
from PIL import Image

L, H, S = 1024, 1536, 2
FEUTRE = (0x2E, 0x20, 0x3C)
LIN = (0xF6, 0xE4, 0xCB)
ORF, ORC, ORP = (0xD9, 0x9C, 0x32), (0xF2, 0xC6, 0x55), (0xFF, 0xE9, 0xA8)
ROUGE, ROUGEF = (0xC2, 0x34, 0x44), (0x86, 0x1F, 0x36)
BLEU, BLEUF = (0x35, 0x5F, 0xAE), (0x22, 0x36, 0x78)
VERT, ROSE, CYAN = (0x5E, 0x9A, 0x5C), (0xE8, 0x7C, 0x9C), (0x6F, 0xD0, 0xD6)
NUIT = (0x23, 0x1E, 0x4E)
alea = random.Random(1456)


def coul(c, a=255):
    return skia.Color(int(max(0, min(255, c[0]))), int(max(0, min(255, c[1]))), int(max(0, min(255, c[2]))), int(a))


def plus(c, k):
    """k > 0 : vers la lumière ; k < 0 : vers l'ombre, un peu violette."""
    return tuple(c[i] + ((255 - c[i]) * k if k > 0 else (c[i] - (38, 22, 58)[i]) * k) for i in range(3))


def chemin(*morceaux):
    """[("M", x, y), ("C", x1, y1, x2, y2, x, y), ("L", x, y), ("Q", …), ("Z",)]"""
    p = skia.Path()
    for m in morceaux:
        {"M": p.moveTo, "L": p.lineTo, "C": p.cubicTo, "Q": p.quadTo, "Z": p.close}[m[0]](*m[1:])
    return p


def lisse(points, ferme=False):
    """Une courbe qui passe par tous les points."""
    p = skia.Path()
    n = len(points)
    q = lambda i: points[i % n] if ferme else points[max(0, min(n - 1, i))]
    p.moveTo(*points[0])
    for i in range(n if ferme else n - 1):
        a, b, c, d = q(i - 1), q(i), q(i + 1), q(i + 2)
        p.cubicTo(b[0] + (c[0] - a[0]) / 6, b[1] + (c[1] - a[1]) / 6, c[0] - (d[0] - b[0]) / 6, c[1] - (d[1] - b[1]) / 6, c[0], c[1])
    if ferme:
        p.close()
    return p


def suivre(points, pas=6.0):
    """Les points d'une courbe lisse, serrés, et la direction en chacun."""
    m = skia.PathMeasure(lisse(points), False)
    n = max(int(m.getLength() / pas), 2)
    out = []
    for i in range(n + 1):
        pos, tan = m.getPosTan(m.getLength() * i / n)
        out.append((pos.x(), pos.y(), tan.x(), tan.y()))
    return out


def pinceau(c, large=0.0, a=255, rond=True):
    e = skia.Paint(AntiAlias=True, Color=coul(c, a))
    if large > 0:
        e.setStyle(skia.Paint.kStroke_Style)
        e.setStrokeWidth(large)
        if rond:
            e.setStrokeCap(skia.Paint.kRound_Cap)
            e.setStrokeJoin(skia.Paint.kRound_Join)
    return e


def satin(c, p, couleur, angle=90.0, pas=4.4, ecart=0.10, lumiere=None, vague=0.0, a=255):
    """Un aplat brodé : des fils côte à côte, chacun d'un ton un rien différent. `lumiere` : (x, y, rayon, force)."""
    b = p.getBounds()
    c.save()
    c.clipPath(p, skia.ClipOp.kIntersect, True)
    c.drawPath(p, pinceau(plus(couleur, -0.34), a=a))
    r = math.radians(angle)
    u, v = (math.cos(r), math.sin(r)), (-math.sin(r), math.cos(r))
    cx, cy = b.centerX(), b.centerY()
    long = math.hypot(b.width(), b.height()) / 2 + 10
    n = int(long / pas) + 1
    for i in range(-n, n + 1):
        t = alea.uniform(-ecart, ecart)
        ox, oy = cx + v[0] * i * pas, cy + v[1] * i * pas
        q = skia.Path()
        k = 14 if vague or lumiere else 1
        pts = []
        decale = alea.uniform(0.0, 1.0) if lumiere else 0.0       # d'un fil à l'autre, les points ne tombent pas en face
        for j in range(k + 1):
            s = -long + 2 * long * max(0.0, min(1.0, (j - decale) / (k - 1 if lumiere else k)))
            w = vague * math.sin(s * 0.011 + i * 0.05)
            pts.append((ox + u[0] * s + v[0] * w, oy + u[1] * s + v[1] * w))
        if lumiere:
            for j in range(k):
                mx, my = (pts[j][0] + pts[j + 1][0]) / 2, (pts[j][1] + pts[j + 1][1]) / 2
                f = max(0.0, 1.0 - math.hypot(mx - lumiere[0], my - lumiere[1]) / lumiere[2])
                c.drawLine(*pts[j], *pts[j + 1], pinceau(plus(couleur, t + lumiere[3] * f * f - 0.10 * (1 - f)), pas * 0.90, a))
        else:
            q.moveTo(*pts[0])
            for z in pts[1:]:
                q.lineTo(*z)
            c.drawPath(q, pinceau(plus(couleur, t), pas * 0.90, a))
    c.restore()


def cordon(c, p, couleur=FEUTRE, large=6.0, clair=0.32, torsade=True):
    """Un contour au point de tige : un fil sombre, et des petits éclats en biais dessus."""
    c.drawPath(p, pinceau(couleur, large))
    if not torsade:
        return
    m = skia.PathMeasure(p, False)
    d = 0.0
    while d < m.getLength():
        r = m.getPosTan(d)
        if r:
            pos, tan = r
            nx, ny = -tan.y(), tan.x()
            q = large * 0.30
            c.drawLine(pos.x() - tan.x() * q * 1.6 - nx * q, pos.y() - tan.y() * q * 1.6 - ny * q, pos.x() + tan.x() * q * 1.6 + nx * q, pos.y() + tan.y() * q * 1.6 + ny * q,
                       pinceau(plus(couleur, clair), large * 0.26))
        d += large * 1.15


def meche(c, points, large, teintes, fils=None, bout=0.12, racine=0.75, ombre=0.0, lustre=0.45):
    """Un écheveau : des fils qui courent ensemble, plus clairs au milieu, et qui se resserrent aux deux bouts."""
    s = suivre(points)
    n = len(s) - 1
    fils = fils or max(int(large / 3.1), 5)
    prof = [racine + (1 - racine) * math.sin(min(i / n / 0.30, 1.0) * math.pi / 2) if i / n < 0.30 else bout + (1 - bout) * math.cos((i / n - 0.30) / 0.70 * math.pi / 2) ** 0.8 for i in range(n + 1)]
    bord = [(x - ty * large * 0.56 * w, y + tx * large * 0.56 * w) for (x, y, tx, ty), w in zip(s, prof)] + \
           [(x + ty * large * 0.56 * w, y - tx * large * 0.56 * w) for (x, y, tx, ty), w in list(zip(s, prof))[::-1]]
    contour = chemin(("M", *bord[0]), *[("L", *q) for q in bord[1:]], ("Z",))
    c.drawPath(contour, pinceau(FEUTRE, 5.0))
    c.drawPath(contour, pinceau(plus(teintes[0], -0.46)))
    for k in range(fils):
        o = (k + 0.5) / fils * 2 - 1
        base = teintes[k * len(teintes) // fils] if len(teintes) > 1 else teintes[0]
        ton = alea.uniform(-0.10, 0.10) - ombre - 0.30 * abs(o) ** 1.6
        dephase = alea.uniform(-0.5, 0.5)
        for i in range(n):
            w0, w1 = prof[i], prof[i + 1]
            x0, y0, tx0, ty0 = s[i]
            x1, y1, tx1, ty1 = s[i + 1]
            j0, j1 = o + 0.07 * math.sin(i * 0.21 + dephase * 9), o + 0.07 * math.sin((i + 1) * 0.21 + dephase * 9)
            z = lustre * max(0.0, math.cos((i / n - 0.34) * 9.0)) ** 6
            c.drawLine(x0 - ty0 * large * 0.5 * w0 * j0, y0 + tx0 * large * 0.5 * w0 * j0, x1 - ty1 * large * 0.5 * w1 * j1, y1 + tx1 * large * 0.5 * w1 * j1,
                       pinceau(plus(base, ton + z), max(large / fils * 0.98 * max(w0, 0.35), 1.2)))


def fil(c, points, couleur=ORC, large=5.0, ombre=True):
    p = lisse(points)
    if ombre:
        c.drawPath(p, pinceau(FEUTRE, large + 4.0, 170))
    c.drawPath(p, pinceau(couleur, large))
    m = skia.PathMeasure(p, False)
    d = 0.0
    while d < m.getLength():
        pos, tan = m.getPosTan(d)
        c.drawLine(pos.x() - tan.x() * 2 + tan.y() * large * 0.3, pos.y() - tan.y() * 2 - tan.x() * large * 0.3, pos.x() + tan.x() * 2 - tan.y() * large * 0.3, pos.y() + tan.y() * 2 + tan.x() * large * 0.3,
                   pinceau(plus(couleur, 0.55), large * 0.30))
        d += large * 1.3


def fleurette(c, x, y, r, couleur, coeur=ORC):
    for k in range(5):
        a = math.tau * k / 5 + x * 0.1
        c.drawOval(skia.Rect.MakeXYWH(x + math.cos(a) * r * 0.62 - r * 0.42, y + math.sin(a) * r * 0.62 - r * 0.42, r * 0.84, r * 0.84), pinceau(couleur))
        c.drawLine(x + math.cos(a) * r * 0.30, y + math.sin(a) * r * 0.30, x + math.cos(a) * r * 0.90, y + math.sin(a) * r * 0.90, pinceau(plus(couleur, 0.4), r * 0.16))
    c.drawCircle(x, y, r * 0.34, pinceau(coeur))


def etoile(c, x, y, r, couleur, branches=4):
    for k in range(branches):
        a = math.pi * k / branches + 0.2 * math.sin(x)
        c.drawLine(x - math.cos(a) * r, y - math.sin(a) * r, x + math.cos(a) * r, y + math.sin(a) * r, pinceau(couleur, max(r * 0.20, 1.4)))


def lys(c, x, y, r, couleur):
    p = chemin(("M", 0, -1), ("C", 0.34, -0.55, 0.30, -0.15, 0.10, 0.18), ("C", 0.40, -0.20, 0.95, -0.35, 0.90, 0.10), ("C", 0.86, 0.38, 0.52, 0.34, 0.50, 0.14), ("C", 0.36, 0.30, 0.22, 0.34, 0.16, 0.40),
               ("L", 0.20, 0.85), ("L", 0, 0.68), ("L", -0.20, 0.85), ("L", -0.16, 0.40), ("C", -0.22, 0.34, -0.36, 0.30, -0.50, 0.14), ("C", -0.52, 0.34, -0.86, 0.38, -0.90, 0.10), ("C", -0.95, -0.35, -0.40, -0.20, -0.10, 0.18),
               ("C", -0.30, -0.15, -0.34, -0.55, 0, -1), ("Z",))
    c.save()
    c.translate(x, y)
    c.scale(r, r)
    c.drawPath(p, pinceau(couleur))
    c.restore()


# --- La fenêtre -------------------------------------------------------------------------------------------------------------------

G, D, NAISSANCE, POINTE, BAS = 96.0, 928.0, 780.0, 60.0, 1405.0


def ogive(retrait=0.0, bas=BAS):
    g, d, l = G + retrait, D - retrait, D - G
    p = skia.Path()
    p.moveTo(g, bas)
    p.lineTo(g, NAISSANCE)
    r = l - retrait                                    # chaque arc est tracé depuis la naissance d'en face
    haut = NAISSANCE - math.sqrt(max(r * r - (l / 2) ** 2, 0.0))
    p.arcTo(r, r, 0, skia.Path.kSmall_ArcSize, skia.PathDirection.kCW, 512.0, haut)
    p.arcTo(r, r, 0, skia.Path.kSmall_ArcSize, skia.PathDirection.kCW, d, NAISSANCE)
    p.lineTo(d, bas)
    p.close()
    return p


def fond(c):
    dedans = ogive(18)
    satin(c, dedans, NUIT, 0.0, 5.0, 0.07, (512, 520, 760, 0.34), a=236)
    c.save()
    c.clipPath(dedans, skia.ClipOp.kIntersect, True)
    for k in range(150):                               # des millefleurs et des étoiles
        x, y = alea.uniform(G, D), alea.uniform(POINTE, BAS)
        if math.hypot(x - 512, (y - 560) * 0.8) < 200:
            continue
        if k % 3 == 0:
            etoile(c, x, y, alea.uniform(6, 13), plus(ORP, alea.uniform(-0.3, 0.1)))
        else:
            t = alea.uniform(6, 11)
            c.drawLine(x, y, x + alea.uniform(-9, 9), y + t * 2.6, pinceau(plus(VERT, -0.2), 2.6))
            fleurette(c, x, y, t, [ROUGE, ROSE, CYAN, ORP, BLEU][k % 5])
    c.restore()


def cadre(c):
    """La bordure : trois cordes, l'une rouge, l'une bleue, l'une d'or."""
    for retrait, large, teinte in ((14, 26, ROUGEF), (12, 16, ORC), (30, 8, BLEU), (-3, 9, ORF)):
        q = ogive(retrait)
        m = skia.PathMeasure(q, False)
        ouvert = skia.Path()                           # sans le trait du bas : l'ouvrage n'est pas fini
        r = NAISSANCE
        total = m.getLength() - (D - G - 2 * retrait)
        m.getSegment(0, total, ouvert, True)
        cordon(c, ouvert, teinte, large, 0.42)


def chaine(c):
    """En bas, les fils de chaîne attendent la navette."""
    for k in range(76):
        x = G + 12 + (D - G - 24) * k / 75
        bas = BAS + 40 + 74 * abs(math.sin(k * 2.399)) + (12 if k % 2 else 0)
        teinte = [LIN, ORP, LIN, ROSE, LIN, CYAN, LIN, ORC][k % 8]
        c.drawPath(lisse([(x, BAS - 90 + 60 * abs(math.sin(k * 1.7))), (x + 2 * math.sin(k), BAS), (x + 5 * math.sin(k * 1.3), bas)]), pinceau(plus(teinte, -0.12), 4.2))
        if k % 6 == 2:
            c.drawCircle(x + 5 * math.sin(k * 1.3), bas, 5.0, pinceau(teinte))


# --- Elle --------------------------------------------------------------------------------------------------------------------------------

def aureole(c):
    """Son auréole : un tambour à broder, avec sa vis, et des épingles piquées tout autour."""
    x, y, r = 512, 520, 262
    for k in range(24):
        a = -math.pi / 2 + math.tau * (k + 0.5) / 24
        r1 = r + (74 if k % 2 == 0 else 52)
        if math.sin(a) > 0.45:
            continue
        p0, p1 = (x + math.cos(a) * (r - 6), y + math.sin(a) * (r - 6)), (x + math.cos(a) * r1, y + math.sin(a) * r1)
        c.drawLine(*p0, *p1, pinceau(FEUTRE, 8))
        c.drawLine(*p0, *p1, pinceau((0xD8, 0xDE, 0xEA), 4))
        t = [ROUGE, CYAN, ORC, ROSE, BLEU, VERT][k % 6]
        c.drawCircle(*p1, 13, pinceau(FEUTRE))
        c.drawCircle(*p1, 10, pinceau(t))
        c.drawCircle(p1[0] - 3, p1[1] - 3, 3.4, pinceau(plus(t, 0.7)))
    disque = skia.Path().addCircle(x, y, r)
    satin(c, disque, (0xE9, 0xD3, 0xA6), 0.0, 5.0, 0.06, (x, y - 40, r * 1.3, 0.5))
    c.save()
    c.clipPath(disque, skia.ClipOp.kIntersect, True)
    for k in range(32):                                # des rayons au point lancé
        a = math.tau * k / 32
        c.drawLine(x + math.cos(a) * 150, y + math.sin(a) * 150, x + math.cos(a) * (246 if k % 2 else 226), y + math.sin(a) * (246 if k % 2 else 226), pinceau([ORF, ROUGE][k % 2], 7 if k % 2 == 0 else 4))
    c.restore()
    for rr, large, t in ((r, 24, (0x8A, 0x56, 0x30)), (r + 2, 13, (0xC0, 0x86, 0x4C)), (r - 3, 3, (0xEC, 0xC4, 0x8A))):
        c.drawCircle(x, y, rr, pinceau(t, large))
    c.drawCircle(x, y, r + 13, pinceau(FEUTRE, 4))
    c.drawCircle(x, y, r - 12, pinceau(FEUTRE, 3))
    for dx, l, t in ((0, 52, FEUTRE), (0, 40, ORC)):   # la vis
        c.drawRoundRect(skia.Rect.MakeXYWH(x - l / 2, y - r - 34, l, 26 if t == FEUTRE else 18), 6, 6, pinceau(t))
    for k in range(5):
        c.drawLine(x - 14 + 7 * k, y - r - 32, x - 14 + 7 * k, y - r - 20, pinceau(FEUTRE, 2))


def derriere(c):
    """Les cheveux de derrière : de grands écheveaux qui tombent jusqu'au bas de l'ouvrage."""
    for cote in (-1, 1):
        x = lambda v: 512 + cote * v
        meche(c, [(x(60), 400), (x(190), 520), (x(235), 760), (x(262), 1000), (x(330), 1230)], 96, [ORF, ROUGE, ORF], ombre=0.30)
        meche(c, [(x(40), 390), (x(170), 540), (x(196), 800), (x(170), 1040), (x(235), 1290)], 92, [ORF, ORC, BLEU], ombre=0.24)
        meche(c, [(x(80), 420), (x(214), 600), (x(300), 800), (x(352), 960), (x(350), 1100), (x(388), 1190)], 62, [ORC, CYAN], ombre=0.14)


def robe(c):
    """Le manteau rouge, la robe bleue à millefleurs, et le mètre de couturière gradué en années."""
    cou = chemin(("M", 462, 730), ("L", 462, 830), ("C", 470, 880, 554, 880, 562, 830), ("L", 562, 730), ("Z",))
    satin(c, cou, plus(LIN, -0.16), 90, 4.2, 0.04)
    # Le manteau.
    manteau = lisse([(512, 836), (420, 856), (330, 890), (286, 980), (262, 1160), (232, 1330), (206, 1452), (512, 1470), (818, 1452), (792, 1330), (762, 1160), (738, 980), (694, 890), (604, 856)], True)
    satin(c, manteau, ROUGE, 84, 4.8, 0.10, (512, 960, 520, 0.12), 5.0)
    c.save()
    c.clipPath(manteau, skia.ClipOp.kIntersect, True)
    for k, (a, b) in enumerate(((300, 1010), (276, 1180), (330, 1290), (264, 1370), (724, 1010), (748, 1180), (694, 1290), (760, 1370), (352, 1160), (672, 1160))):
        lys(c, a, b, 22, plus(ORC, -0.05))
    c.restore()
    cordon(c, manteau, FEUTRE, 7)
    # La robe, dans l'ouverture du manteau.
    devant = chemin(("M", 440, 852), ("C", 470, 900, 554, 900, 584, 852), ("C", 600, 1000, 640, 1200, 690, 1470), ("L", 334, 1470), ("C", 384, 1200, 424, 1000, 440, 852), ("Z",))
    satin(c, devant, BLEU, 90, 4.6, 0.10, (512, 1010, 330, 0.24))
    c.save()
    c.clipPath(devant, skia.ClipOp.kIntersect, True)
    for k in range(64):
        x, y = alea.uniform(330, 694), alea.uniform(900, 1460)
        c.drawLine(x, y, x + alea.uniform(-8, 8), y + 18, pinceau(plus(VERT, 0.05), 3))
        fleurette(c, x, y, alea.uniform(7, 12), [ROSE, ORP, CYAN, LIN, ROUGE][k % 5])
    c.restore()
    for p, t, l in ((chemin(("M", 440, 852), ("C", 424, 1000, 384, 1200, 334, 1470)), ORC, 13), (chemin(("M", 584, 852), ("C", 600, 1000, 640, 1200, 690, 1470)), ORC, 13)):
        cordon(c, p, FEUTRE, l + 6, torsade=False)
        cordon(c, p, t, l, 0.5)
    # La ceinture, et ce qui y pend : la pelote à épingles, les ciseaux.
    ceinture = chemin(("M", 384, 1172), ("C", 460, 1200, 564, 1200, 640, 1172), ("L", 648, 1214), ("C", 566, 1244, 458, 1244, 376, 1214), ("Z",))
    satin(c, ceinture, ORF, 0, 4.4, 0.10, (512, 1190, 160, 0.4))
    cordon(c, ceinture, FEUTRE, 5)
    for x in (430, 512, 594):
        c.drawCircle(x, 1206 + (6 if x == 512 else 0), 11, pinceau(FEUTRE))
        c.drawCircle(x, 1206 + (6 if x == 512 else 0), 8, pinceau(ROUGE if x != 512 else CYAN))
    fil(c, [(452, 1226), (446, 1262), (452, 1290)], ORC, 4)
    coeur = chemin(("M", 452, 1356), ("C", 396, 1316, 402, 1272, 432, 1276), ("C", 446, 1278, 452, 1292, 452, 1298), ("C", 452, 1292, 458, 1278, 472, 1276), ("C", 502, 1272, 508, 1316, 452, 1356), ("Z",))
    satin(c, coeur, ROUGE, 60, 4.0, 0.10, (440, 1296, 60, 0.45))
    cordon(c, coeur, FEUTRE, 5)
    for a, t in ((-2.2, CYAN), (-1.55, ORP), (-0.95, ROSE), (-0.4, LIN)):
        p0, p1 = (452 + 16 * math.cos(a), 1306 + 16 * math.sin(a)), (452 + 56 * math.cos(a), 1306 + 56 * math.sin(a))
        c.drawLine(*p0, *p1, pinceau((0xD8, 0xDE, 0xEA), 3))
        c.drawCircle(*p1, 7, pinceau(FEUTRE))
        c.drawCircle(*p1, 5, pinceau(t))
    fil(c, [(574, 1226), (582, 1262), (576, 1286)], ORC, 4)
    for s in (-1, 1):
        c.drawPath(chemin(("M", 576, 1330), ("L", 576 + s * 7, 1326), ("L", 576 - s * 16, 1408), ("L", 576 - s * 22, 1404), ("Z",)), pinceau(FEUTRE, 5))
        c.drawPath(chemin(("M", 576, 1330), ("L", 576 + s * 7, 1326), ("L", 576 - s * 16, 1408), ("L", 576 - s * 22, 1404), ("Z",)), pinceau((0xD8, 0xDE, 0xEA)))
        c.drawCircle(576 + s * 17, 1306, 13, pinceau(FEUTRE, 11))
        c.drawCircle(576 + s * 17, 1306, 13, pinceau(ORC, 6))
    c.drawCircle(576, 1330, 5, pinceau(FEUTRE))


def metre(c):
    """Le mètre de couturière, autour du cou : ses graduations sont des années."""
    police = skia.Font(skia.Typeface.MakeFromFile("polices/titres.ttf"), 25)
    jaune = (0xFF, 0xDC, 0x5E)
    for cote, pts, ans in ((-1, [(470, 806), (430, 842), (408, 930), (404, 1040), (398, 1138)], ("1456", "1533")), (1, [(554, 806), (594, 842), (618, 930), (622, 1050), (630, 1176)], ("1944", "2026"))):
        p = lisse(pts)
        c.drawPath(p, pinceau(FEUTRE, 45, rond=False))
        c.drawPath(p, pinceau(jaune, 36, rond=False))
        m = skia.PathMeasure(p, False)
        k, d = 0, 14.0
        while d < m.getLength() - 4:
            pos, tan = m.getPosTan(d)
            nx, ny = -tan.y(), tan.x()
            long = 14 if k % 5 == 0 else 8
            for q in (-1, 1):
                c.drawLine(pos.x() + nx * 18 * q, pos.y() + ny * 18 * q, pos.x() + nx * (18 - long) * q, pos.y() + ny * (18 - long) * q, pinceau(FEUTRE, 2.4))
            k += 1
            d += 11
        for j, an in enumerate(ans):
            pos, tan = m.getPosTan(m.getLength() * (0.50 + 0.33 * j))
            c.save()
            c.translate(pos.x(), pos.y())
            c.rotate(math.degrees(math.atan2(tan.y(), tan.x())))
            w = police.measureText(an)
            c.drawRect(skia.Rect.MakeXYWH(-w / 2 - 3, -11, w + 6, 22), pinceau(jaune))
            c.drawString(an, -w / 2, 9, police, pinceau(ROUGEF))
            c.restore()
        fin = m.getPosTan(m.getLength())[0]
        c.drawRoundRect(skia.Rect.MakeXYWH(fin.x() - 22, fin.y() - 4, 44, 13), 3, 3, pinceau(FEUTRE))
        c.drawRoundRect(skia.Rect.MakeXYWH(fin.x() - 19, fin.y() - 2, 38, 8), 3, 3, pinceau((0xD8, 0xDE, 0xEA)))
    c.drawPath(lisse([(462, 806), (486, 838), (512, 846), (538, 838), (562, 806)]), pinceau(FEUTRE, 45, rond=False))
    c.drawPath(lisse([(462, 806), (486, 838), (512, 846), (538, 838), (562, 806)]), pinceau(jaune, 36, rond=False))
    for k in range(9):
        a = math.pi * (0.16 + 0.68 * k / 8)
        x, y = 512 + 54 * math.cos(a), 798 + 42 * math.sin(a)
        c.drawLine(x, y + 2, x + 10 * math.cos(a), y + 2 + 12 * math.sin(a), pinceau(FEUTRE, 2.4))


def main_(c, x, y, tourne, miroir, doigts):
    """Une main de lin : la paume, puis les doigts [angle, longueur, pli]."""
    c.save()
    c.translate(x, y)
    c.scale(miroir, 1)
    c.rotate(tourne)
    peau = plus(LIN, -0.02)
    formes = []
    for a, l, pli in doigts:
        r = math.radians(a)
        bx, by = 25 * math.cos(r) * 0.9, 25 * math.sin(r) * 0.9
        mx, my = bx + math.cos(r) * l * 0.55, by + math.sin(r) * l * 0.55
        r2 = r + math.radians(pli)
        formes.append(lisse([(bx, by), (mx, my), (mx + math.cos(r2) * l * 0.45, my + math.sin(r2) * l * 0.45)]))
    paume = skia.Path().addOval(skia.Rect.MakeXYWH(-32, -34, 64, 68))
    for f in formes:
        c.drawPath(f, pinceau(FEUTRE, 26))
    c.drawPath(paume, pinceau(FEUTRE, 9))
    for f in formes:
        c.drawPath(f, pinceau(plus(peau, -0.10), 18))
        c.drawPath(f, pinceau(plus(peau, 0.10), 9))
    satin(c, paume, peau, 20, 4.0, 0.04)
    c.restore()


def manche(c, cote):
    """Une grande manche en cloche, doublée d'or."""
    x = lambda v: 512 + cote * v
    dedans = lisse([(x(262), 1052), (x(316), 1060), (x(356), 1112), (x(338), 1176), (x(286), 1190), (x(246), 1130)], True)
    satin(c, dedans, plus(ORF, -0.35), 90 + cote * 20, 4.4, 0.08)
    p = lisse([(x(150), 880), (x(196), 900), (x(252), 968), (x(306), 1050), (x(352), 1108), (x(360), 1190), (x(334), 1296), (x(276), 1330), (x(232), 1262), (x(196), 1160), (x(150), 1060)], True)
    c.save()
    c.clipPath(dedans, skia.ClipOp.kDifference, True)
    satin(c, p, ROUGE, 90 - cote * 30, 4.8, 0.10, (x(230), 1010, 210, 0.26), 4.0)
    for a, b, r in ((x(206), 1040, 22), (x(262), 1218, 24), (x(306), 1272, 18)):
        lys(c, a, b, r, ORC)
    cordon(c, p, FEUTRE, 7)
    c.restore()
    cordon(c, dedans, FEUTRE, 17, torsade=False)
    cordon(c, dedans, ORC, 11, 0.5)


def aiguille(c):
    """L'aiguille, grande comme un sceptre."""
    haut, bas = (196, 566), (262, 1396)
    dx, dy = bas[0] - haut[0], bas[1] - haut[1]
    n = math.hypot(dx, dy)
    ux, uy = dx / n, dy / n
    vx, vy = -uy, ux
    pt = lambda t, l: (haut[0] + ux * n * t + vx * l, haut[1] + uy * n * t + vy * l)
    corps = chemin(("M", *pt(0.0, 0)), ("C", *pt(0.0, 17), *pt(0.03, 18), *pt(0.12, 13)), ("L", *pt(0.75, 9)), ("L", *pt(1.0, 0)), ("L", *pt(0.75, -9)), ("L", *pt(0.12, -13)), ("C", *pt(0.03, -18), *pt(0.0, -17), *pt(0.0, 0)), ("Z",))
    chas = chemin(("M", *pt(0.018, 0)), ("C", *pt(0.02, 8), *pt(0.09, 8), *pt(0.095, 0)), ("C", *pt(0.09, -8), *pt(0.02, -8), *pt(0.018, 0)), ("Z",))
    c.save()
    c.clipPath(chas, skia.ClipOp.kDifference, True)
    c.drawPath(corps, pinceau(FEUTRE, 9))
    c.drawPath(corps, pinceau((0xBF, 0xC9, 0xDC)))
    c.drawPath(chemin(("M", *pt(0.02, 9)), ("L", *pt(0.75, 5)), ("L", *pt(0.98, 0)), ("L", *pt(0.75, 0)), ("L", *pt(0.12, 2)), ("Z",)), pinceau((0xF4, 0xF8, 0xFF)))
    c.restore()
    c.drawPath(chas, pinceau(FEUTRE, 3))
    return pt(0.055, 0)


def visage(c):
    """Le visage, sans yeux ni bouche : du lin, un nez d'un point, les joues au point de croix."""
    oreilles = [skia.Path().addOval(skia.Rect.MakeXYWH(512 + s * 146 - 20, 590, 40, 66)) for s in (-1, 1)]
    for o in oreilles:
        satin(c, o, plus(LIN, -0.12), 90, 4.0, 0.03)
        cordon(c, o, FEUTRE, 5, torsade=False)
    p = chemin(("M", 366, 520), ("C", 360, 610, 380, 668, 420, 712), ("C", 456, 752, 490, 776, 512, 778), ("C", 534, 776, 568, 752, 604, 712), ("C", 644, 668, 664, 610, 658, 520), ("C", 650, 420, 580, 372, 512, 372), ("C", 444, 372, 374, 420, 366, 520), ("Z",))
    satin(c, p, LIN, 0, 4.4, 0.022, (500, 600, 260, 0.30))
    c.save()
    c.clipPath(p, skia.ClipOp.kIntersect, True)
    c.drawPath(lisse([(366, 560), (392, 660), (440, 730), (512, 782)]), pinceau(plus(LIN, -0.26), 15, 150))        # l'ombre d'une joue
    c.drawPath(lisse([(340, 470), (420, 452), (512, 474), (604, 452), (690, 470)]), pinceau(plus(LIN, -0.30), 34, 120))        # celle de la frange
    c.restore()
    cordon(c, chemin(("M", 366, 520), ("C", 360, 610, 380, 668, 420, 712), ("C", 456, 752, 490, 776, 512, 778), ("C", 534, 776, 568, 752, 604, 712), ("C", 644, 668, 664, 610, 658, 520)), FEUTRE, 6.5)
    for s in (-1, 1):                                  # les joues : quelques points de croix
        for i in range(4):
            for j in range(2):
                x, y = 512 + s * (84 + 14 * i), 672 + 14 * j + (3 if i % 2 else 0)
                for q in (-1, 1):
                    c.drawLine(x - 4.6, y - 4.6 * q, x + 4.6, y + 4.6 * q, pinceau(ROSE, 2.8, 215))
    c.drawPath(lisse([(515, 652), (506, 668), (515, 673)]), pinceau(plus((0xB0, 0x6A, 0x58), -0.1), 4.4))


def frange(c):
    """Les cheveux de devant : la raie un peu de côté, une frange qui balaie le front, deux grandes mèches et leurs bobines."""
    calotte = lisse([(352, 560), (350, 470), (392, 388), (460, 350), (512, 342), (566, 350), (634, 388), (676, 470), (672, 560), (640, 500), (590, 440), (512, 420), (434, 440), (384, 500)], True)
    c.drawPath(calotte, pinceau(FEUTRE, 5))
    c.drawPath(calotte, pinceau(plus(ORF, -0.18)))
    for s in (-1, 1):
        x = lambda v: 512 + s * v
        meche(c, [(x(120), 420), (x(172), 520), (x(184), 640), (x(162), 760), (x(182), 880), (x(154), 1000)], 58, [ORC, ORF, ROUGE] if s < 0 else [ORC, ORF, BLEU], racine=0.85)
    raie = 486
    # De l'autre côté de la raie d'abord, puis le grand balayage ; chaque mèche passe sur la précédente.
    for pts, l, t in (([(raie, 352), (440, 366), (386, 424), (362, 520), (376, 640)], 60, [ORC, ORP, ORF]), ([(raie, 352), (452, 380), (412, 440), (398, 532)], 44, [ORP, ORC]), ([(raie + 4, 352), (474, 394), (446, 456), (446, 540)], 38, [ORC, ORF]),
                      ([(raie, 350), (560, 356), (636, 412), (664, 520), (650, 640)], 62, [ORC, ORP, ORF]), ([(raie, 350), (556, 368), (616, 432), (632, 536)], 52, [ORP, ORC, ORF]), ([(raie, 350), (540, 380), (584, 446), (590, 546)], 50, [ORC, ORP]),
                      ([(raie, 352), (520, 392), (546, 456), (540, 552)], 46, [ORF, ORC, ORP]), ([(raie, 354), (500, 400), (508, 456), (492, 530)], 32, [ORP, ORC])):
        meche(c, pts, l, t, racine=0.55, bout=0.06)
    for s in (-1, 1):
        x = lambda v: 512 + s * v
        # La bobine qui retient la mèche.
        for l, h, t in ((66, 62, FEUTRE), (54, 50, (0xB9, 0x7A, 0x42))):
            c.drawRoundRect(skia.Rect.MakeXYWH(x(176) - l / 2, 806 - h / 2, l, h), 7, 7, pinceau(t))
        corps = skia.Path().addRect(skia.Rect.MakeXYWH(x(176) - 23, 790, 46, 32))
        satin(c, corps, (ROUGE, BLEU)[s > 0], 4, 4.0, 0.12, (x(176), 806, 40, 0.4))


def ouvrage():
    s = skia.Surface(L * S, H * S)
    with s as c:
        c.clear(0)
        c.scale(S, S)
        chaine(c)
        fond(c)
        aureole(c)
        derriere(c)
        robe(c)
        cadre(c)
        manche(c, 1)
        manche(c, -1)
        chas = aiguille(c)
        main_(c, 226, 1064, 0, 1, [(-38, 26, 60), (-6, 28, 60), (24, 28, 60), (52, 24, 50)])
        main_(c, 806, 1046, -62, 1, [(-46, 44, 26), (-16, 54, 14), (12, 56, -6), (38, 48, -22), (118, 40, -30)])
        metre(c)
        visage(c)
        frange(c)
        # Le fil d'or : du chas, par-dessus la robe, jusqu'à ses doigts, et hors du cadre.
        fil(c, [chas, (164, 700), (150, 820), (236, 900), (372, 884), (470, 960), (560, 1092), (690, 1092), (772, 1010), (812, 960), (868, 930), (930, 980), (962, 1090), (930, 1200), (966, 1300), (1000, 1360)], ORC, 6.5)
        for pts, t in (([(110, 640), (58, 600), (40, 660), (74, 690), (30, 740)], ROSE), ([(914, 660), (968, 610), (988, 670), (948, 696), (1000, 752)], CYAN), ([(250, 268), (190, 210), (160, 262), (206, 280), (150, 330)], ORC), ([(780, 276), (842, 216), (870, 268), (820, 288), (884, 340)], ROUGE)):
            fil(c, pts, t, 4.6)
    return s.makeImageSnapshot()


# --- Ses mines ----------------------------------------------------------------------------------------------------------------------------

YEUX = (344, 500, 336, 176)            # où se posent les yeux et la bouche sur l'ouvrage : x, y, largeur, hauteur
BOUCHE = (448, 682, 128, 80)
MINES = ["neutre", "gaie", "malice", "severe", "inquiet", "tristesse", "tendresse"]


def iris(c, x, y, r, teinte):
    """Un iris en rose de vitrail : seize pétales."""
    c.drawCircle(x, y, r, pinceau(plus(teinte, -0.45)))
    for k in range(16):
        a = math.tau * k / 16
        c.drawPath(chemin(("M", x + math.cos(a) * r * 0.36, y + math.sin(a) * r * 0.36), ("L", x + math.cos(a - 0.13) * r * 0.90, y + math.sin(a - 0.13) * r * 0.90), ("L", x + math.cos(a + 0.13) * r * 0.90, y + math.sin(a + 0.13) * r * 0.90), ("Z",)),
                   pinceau(plus(teinte, 0.55 if k % 2 else 0.18) if math.sin(a) > -0.2 else plus(teinte, 0.05)))
    c.drawCircle(x, y, r * 0.40, pinceau((0x1C, 0x14, 0x30)))
    c.drawCircle(x, y, r * 0.97, pinceau(FEUTRE, 3.6))


def regard(c, mine, ferme):
    """Les deux yeux et les sourcils, sur l'ouvrage tout entier."""
    # Ce que fait la paupière du haut (part cachée, pente vers le nez), celle du bas, et le sourcil (hauteur, pente, courbe).
    haut, pente, bas, sh, sp, sc = {"neutre": (0.17, 0.02, 0.0, 0, 0.02, 9), "gaie": (1.0, 0.0, 0.0, -8, -0.02, 13), "malice": (0.36, 0.10, 0.12, 3, 0.14, 8), "severe": (0.22, 0.22, 0.0, 12, 0.26, 3),
                                    "inquiet": (0.09, -0.12, 0.0, -10, -0.24, 5), "tristesse": (0.34, -0.20, 0.0, -4, -0.30, 5), "tendresse": (0.38, -0.05, 0.10, -6, -0.08, 11)}[mine]
    for s in (-1, 1):
        x, y, l, h = 512 + s * 74, 602, 45.0, 52.0
        if ferme or mine == "gaie":
            rond = 24 if mine == "gaie" else -15
            arc = lisse([(x - l, y + (13 if rond > 0 else 5)), (x - l * 0.5, y + 13 - rond * 1.05), (x, y + 13 - rond * 1.38), (x + l * 0.5, y + 13 - rond * 1.05), (x + l, y + (13 if rond > 0 else 5))])
            c.drawPath(arc, pinceau(FEUTRE, 11))
            for k in range(3):
                bx = x + s * (l - 3 - 13 * k)
                by = y + (13 if rond > 0 else 7) - (4 + 11 * k if rond > 0 else -6 * k)
                c.drawLine(bx, by, bx + s * (13 - 2 * k), by + (4 if rond > 0 else 14), pinceau(FEUTRE, 5.5))
        else:
            blanc = lisse([(x - l, y + 2), (x - l * 0.72, y - h * 0.72), (x, y - h), (x + l * 0.72, y - h * 0.72), (x + l, y + 2), (x + l * 0.70, y + h * 0.74), (x, y + h * 0.92), (x - l * 0.70, y + h * 0.74)], True)
            c.save()
            c.clipPath(blanc, skia.ClipOp.kIntersect, True)
            satin(c, blanc, (0xFF, 0xFB, 0xF2), 0, 4.0, 0.015)
            iris(c, x - s * 3, y + 5, 40, (0xE8, 0xA8, 0x30) if s < 0 else (0x3E, 0x86, 0xD6))
            c.drawOval(skia.Rect.MakeXYWH(x - 25, y - 30, 21, 26), pinceau((255, 255, 255)))
            c.drawCircle(x + 15, y + 24, 7, pinceau((255, 255, 255), a=225))
            # La paupière du haut, avec son ombre ; puis celle du bas.
            yp = y - h - 6 + 2 * h * haut
            coin = lambda v: yp + s * -pente * (v - x) * 1.0
            pau = chemin(("M", x - l - 8, y - h - 30), ("L", x + l + 8, y - h - 30), ("L", x + l + 8, coin(x + l + 8)), ("Q", x, yp - 11, x - l - 8, coin(x - l - 8)), ("Z",))
            c.save()
            c.translate(0, 9)
            c.drawPath(pau, pinceau((0x5C, 0x4A, 0x86), a=96))
            c.restore()
            satin(c, pau, plus(LIN, -0.10), 0, 4.0, 0.02)
            c.drawPath(chemin(("M", x + l + 8, coin(x + l + 8)), ("Q", x, yp - 11, x - l - 8, coin(x - l - 8))), pinceau(FEUTRE, 10))
            if bas:
                yb = y + h - 2 * h * bas
                satin(c, chemin(("M", x - l - 8, y + h + 20), ("L", x - l - 8, yb), ("Q", x, yb + 12, x + l + 8, yb), ("L", x + l + 8, y + h + 20), ("Z",)), LIN, 0, 4.0, 0.02)
                c.drawPath(chemin(("M", x - l - 8, yb), ("Q", x, yb + 12, x + l + 8, yb)), pinceau(FEUTRE, 4))
            c.restore()
            # Le trait des cils, plus gras en haut ; trois cils vers la tempe.
            c.save()
            c.clipRect(skia.Rect.MakeLTRB(x - l - 20, y - h - 20, x + l + 20, y + 4))
            cache = chemin(("M", x - l - 20, coin(x - l - 20)), ("Q", x, yp - 11, x + l + 20, coin(x + l + 20)), ("L", x + l + 20, y + 10), ("L", x - l - 20, y + 10), ("Z",))
            c.clipPath(cache, skia.ClipOp.kIntersect, True)
            c.drawPath(blanc, pinceau(FEUTRE, 10))
            c.restore()
            c.save()
            c.clipRect(skia.Rect.MakeLTRB(x - l - 20, y + 4, x + l + 20, y + h + 20))
            c.drawPath(blanc, pinceau(FEUTRE, 4.6))
            c.restore()
            for k in range(3):
                a0 = (x + s * (l - 1 - 5 * k), max(y - 8 - 17 * k, coin(x + s * (l - 1 - 5 * k)) - 1))
                c.drawLine(*a0, a0[0] + s * (17 - 2 * k), a0[1] - 6 - 4 * k, pinceau(FEUTRE, 5.5))
        # Le sourcil : un brin de laine rousse.
        ys = 534 + sh
        g = lisse([(x - s * 40, ys + s * 0 + 40 * sp), (x, ys - sc), (x + s * 42, ys + 6 - 42 * sp)])
        c.drawPath(g, pinceau(FEUTRE, 10))
        c.drawPath(g, pinceau((0xB8, 0x6A, 0x2E), 5.5))


def bouche(c, forme, ouvre):
    """`forme` : 0 droite, 1 un sourire, 2 triste, 3 un coin plus haut que l'autre ; `ouvre` : 0 fermée, 1, 2 grande ouverte."""
    x, y = 512, 716
    coin = [0, -7, 7, -4][forme]
    l = [26, 32, 25, 30][forme]
    biais = 5 if forme == 3 else 0
    if ouvre == 0:
        c.drawPath(lisse([(x - l, y + coin + biais), (x - l * 0.4, y - coin * 0.35 + 2 + biais * 0.4), (x + l * 0.4, y - coin * 0.35 + 2 - biais * 0.4), (x + l, y + coin - biais)]), pinceau(FEUTRE, 9))
        c.drawPath(lisse([(x - l, y + coin + biais), (x - l * 0.4, y - coin * 0.35 + 2 + biais * 0.4), (x + l * 0.4, y - coin * 0.35 + 2 - biais * 0.4), (x + l, y + coin - biais)]), pinceau(ROUGE, 5))
        return
    h = 15 if ouvre == 1 else 30
    l2 = l * (0.80 if ouvre == 1 else 0.84)
    p = lisse([(x - l2, y - 3 + coin * 0.6 + biais * 0.6), (x, y - 6 - (2 if forme == 2 else 0)), (x + l2, y - 3 + coin * 0.6 - biais * 0.6), (x + l2 * 0.62, y + h * 0.74), (x, y + h), (x - l2 * 0.62, y + h * 0.74)], True)
    c.drawPath(p, pinceau((0x7C, 0x1C, 0x32)))
    c.save()
    c.clipPath(p, skia.ClipOp.kIntersect, True)
    c.drawOval(skia.Rect.MakeXYWH(x - l2 * 0.7, y + h * 0.42, l2 * 1.4, h * 1.1), pinceau(ROSE))
    if ouvre == 2:
        c.drawRect(skia.Rect.MakeXYWH(x - l2, y - 9, l2 * 2, 10), pinceau((255, 251, 242)))
    c.restore()
    c.drawPath(p, pinceau(ROUGE, 6.5))
    c.drawPath(p, pinceau(FEUTRE, 2.4))


def case(dessin, cadre_):
    """Un morceau de l'ouvrage, à l'échelle."""
    x, y, l, h = cadre_
    s = skia.Surface(l * S, h * S)
    with s as c:
        c.clear(0)
        c.scale(S, S)
        c.translate(-x, -y)
        dessin(c)
    return reduire(s.makeImageSnapshot(), l, h)


def reduire(image, l, h):
    a = image.toarray(colorType=skia.kRGBA_8888_ColorType).astype(np.float32)
    a[..., :3] *= a[..., 3:] / 255.0
    a = a.reshape(h, S, l, S, 4).mean((1, 3))
    a[..., :3] = np.where(a[..., 3:] > 0, a[..., :3] * 255.0 / np.maximum(a[..., 3:], 1.0), 0)
    return np.clip(a + 0.5, 0, 255).astype(np.uint8)


def etendre(a, tours=6):
    """Les bords transparents prennent la couleur de leurs voisins : pas de liseré noir quand l'image rapetisse."""
    a = a.copy()
    for _ in range(tours):
        vide = a[..., 3] == 0
        plein = a[..., :3].astype(np.float32) * (~vide)[..., None]
        n = (~vide).astype(np.float32)
        somme, poids = np.zeros_like(plein), np.zeros_like(n)
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            somme += np.roll(plein, (dy, dx), (0, 1))
            poids += np.roll(n, (dy, dx), (0, 1))
        ici = vide & (poids > 0)
        a[ici, :3] = (somme[ici] / poids[ici][:, None]).astype(np.uint8)
        a[ici, 3] = 1
    a[a[..., 3] == 1, 3] = 0
    return a


def ecrire(a, f):
    Image.fromarray(a, "RGBA").save(f, quality=93, method=6, exact=True)


def tambour():
    s = skia.Surface(256 * S, 256 * S)
    with s as c:
        c.clear(0)
        c.scale(S, S)
        disque = skia.Path().addCircle(128, 136, 98)
        satin(c, disque, (0xF1, 0xE2, 0xC0), 0, 4.6, 0.05, (110, 110, 150, 0.45))
        for r, large, t in ((104, 20, (0x8A, 0x56, 0x30)), (106, 11, (0xC0, 0x86, 0x4C)), (102, 3, (0xEC, 0xC4, 0x8A))):
            c.drawCircle(128, 136, r, pinceau(t, large))
        c.drawCircle(128, 136, 115, pinceau(FEUTRE, 4))
        c.drawCircle(128, 136, 94, pinceau(FEUTRE, 3))
        c.drawRoundRect(skia.Rect.MakeXYWH(108, 6, 40, 20), 5, 5, pinceau(FEUTRE))
        c.drawRoundRect(skia.Rect.MakeXYWH(112, 9, 32, 14), 4, 4, pinceau(ORC))
    return reduire(s.makeImageSnapshot(), 256, 256)


def sceau(nom):
    """Le dessin du sac, repris au point de satin : des fils serrés, un peu de travers."""
    import json
    d = json.load(open("interface/objets.json", encoding="utf-8"))
    i, c, k = d["noms"].index(nom), d["case"], d["colonnes"]
    im = Image.open("interface/objets.png").convert("RGBA").crop((i % k * c, i // k * c, i % k * c + c, i // k * c + c)).resize((172, 172), Image.LANCZOS)
    a = np.zeros((256, 256, 4), np.float32)
    a[52:224, 42:214] = np.asarray(im, np.float32)
    y, x = np.mgrid[0:256, 0:256]
    t = (x * 0.55 + y) / 4.2
    creux = 0.5 - 0.5 * np.cos(math.tau * t)
    ton = np.random.default_rng(3).uniform(-0.09, 0.09, 256)[np.floor(t).astype(int) % 256]
    a[..., :3] *= (0.80 + 0.24 * creux + ton)[..., None]
    return np.clip(a, 0, 255).astype(np.uint8)


if __name__ == "__main__":
    base = etendre(reduire(ouvrage(), L, H))
    ecrire(base, sys.argv[1])
    # Les mines : deux colonnes de regards (ouverts, fermés), puis les bouches (quatre formes, trois ouvertures).
    planche = np.zeros((1024, 1024, 4), np.uint8)
    alea.seed(7)
    for i, m in enumerate(MINES):
        for k in (0, 1):
            alea.seed(7)
            r = etendre(case(lambda c: regard(c, m, k == 1), YEUX))
            planche[i * 144:i * 144 + 144, k * 280:k * 280 + 280] = np.asarray(Image.fromarray(r).resize((280, 144), Image.LANCZOS))
    for f in range(4):
        for o in range(3):
            r = etendre(case(lambda c: bouche(c, f, o), BOUCHE))
            planche[f * 88:f * 88 + 80, 576 + o * 136:576 + o * 136 + 128] = r
    ecrire(planche, sys.argv[2])
    cases = [tambour()] + [sceau(n) for n in ("sceau_identite", "sceau_parole", "sceau_memoire", "sceau_rythme", "sceau_libre_arbitre")]
    toile = np.zeros((512, 768, 4), np.uint8)
    for i, a in enumerate(cases):
        toile[i // 3 * 256:i // 3 * 256 + 256, i % 3 * 256:i % 3 * 256 + 256] = etendre(a)
    ecrire(toile, sys.argv[3])
