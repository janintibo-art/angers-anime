"""Les drôleries : les petits dessins qui courent dans les marges des manuscrits. Escargots en armure, lapins à trompette,
silure coiffé d'un béret… Ils décorent la carte (outils/carte), le menu du roi et l'écran-titre.

    python3 droleries.py dossier_du_projet         # interface/droleries.png et interface/droleries.json
    python3 droleries.py --planche image.png       # toutes, l'une à côté de l'autre, pour les regarder

Chaque dessin tient dans une case de 256 sur 256, y vers le bas ; `DESSINS[nom](plume)` le trace où l'on veut.
Dépendances : pip install skia-python pillow
"""
import json
import math
import os
import re
import sys

import skia

ENCRE = 0x4A3426
CREME, CHAIR = 0xF6E9C8, 0xF1C9A0
ROUGE, AZUR, OR, VERT, OCRE, ACIER = 0xB8452F, 0x3F6FA8, 0xE3B23C, 0x7E9A4E, 0xD9A25C, 0xB9C0C8
BRUN, GRIS, ROSE, NOIR = 0x8A5B3A, 0xA9A39A, 0xE3A096, 0x2E2430


def couleur(c, a=255):
    return skia.Color(c >> 16 & 255, c >> 8 & 255, c & 255, a)


def trace(d):
    """Un tracé écrit comme en SVG, en coordonnées absolues : M, L, C, Q, Z."""
    p = skia.Path()
    lettre, k = "", 0
    mots = re.findall(r"[MLCQZ]|-?\d+(?:\.\d+)?", d)
    while k < len(mots):
        if mots[k].isalpha():
            lettre = mots[k]
            k += 1
            if lettre == "Z":
                p.close()
                continue
        n = {"M": 2, "L": 2, "C": 6, "Q": 4}[lettre]
        v = [float(x) for x in mots[k:k + n]]
        k += n
        {"M": p.moveTo, "L": p.lineTo, "C": p.cubicTo, "Q": p.quadTo}[lettre](*v)
        if lettre == "M":
            lettre = "L"
    return p


def cercle(x, y, rx, ry=None, angle=0.0):
    ry = rx if ry is None else ry
    p = skia.Path()
    p.addOval(skia.Rect.MakeLTRB(-rx, -ry, rx, ry))
    m = skia.Matrix.Translate(x, y)
    m.preRotate(angle)
    p.transform(m)
    return p


def polygone(pts, ferme=True):
    p = skia.Path()
    p.addPoly([skia.Point(*q) for q in pts], ferme)
    return p


class Plume:
    """La plume et les lavis. `trait` : épaisseur de l'encre."""

    def __init__(self, c, trait=3.2):
        self.c, self.trait = c, trait

    def encre(self, p, t=1.0, c=ENCRE, a=255, tremble=0.0, pointille=None):
        if isinstance(p, str):
            p = trace(p)
        q = skia.Paint(AntiAlias=True, Color=couleur(c, a), Style=skia.Paint.kStroke_Style, StrokeWidth=self.trait * t,
                       StrokeCap=skia.Paint.kRound_Cap, StrokeJoin=skia.Paint.kRound_Join)
        if pointille:
            q.setPathEffect(skia.DashPathEffect.Make(pointille, 0))
        elif tremble:
            q.setPathEffect(skia.DiscretePathEffect.Make(9.0, tremble, 7))
        self.c.drawPath(p, q)
        return p

    def lavis(self, p, c, a=255):
        if isinstance(p, str):
            p = trace(p)
        self.c.drawPath(p, skia.Paint(AntiAlias=True, Color=couleur(c, a)))
        return p

    def forme(self, p, c, t=1.0, ombre=0.0, angle=-55.0, pas=6.0):
        """Un aplat cerné ; `ombre` : la part de sa taille que des hachures assombrissent, en bas à droite."""
        if isinstance(p, str):
            p = trace(p)
        self.lavis(p, c)
        if ombre:
            b = p.getBounds()
            self.c.save()
            self.c.clipPath(p, True)
            r = math.hypot(b.width(), b.height())
            self.c.save()
            creux = skia.Path(p)
            creux.offset(-b.width() * ombre, -b.height() * ombre)
            self.c.clipPath(creux, skia.ClipOp.kDifference, True)
            self.c.drawPaint(skia.Paint(Color=couleur(ENCRE, 34)))
            ux, uy = math.cos(math.radians(angle)), math.sin(math.radians(angle))
            h = skia.Path()
            k = -r
            while k < r:
                x, y = b.centerX() - uy * k, b.centerY() + ux * k
                h.moveTo(x - ux * r, y - uy * r)
                h.lineTo(x + ux * r, y + uy * r)
                k += pas
            self.encre(h, 0.42, a=150)
            self.c.restore()
            self.c.restore()
        self.encre(p, t)
        return p

    def point(self, x, y, r=3.0, c=ENCRE):
        self.lavis(cercle(x, y, r), c)

    def oeil(self, x, y, r=8.0, vers=(0.3, 0.2), paupiere=0.0, c=0xFFFFFF):
        self.forme(cercle(x, y, r), c, 0.7)
        self.point(x + vers[0] * r * 0.6, y + vers[1] * r * 0.6, r * 0.42)
        if paupiere:
            self.c.save()
            self.c.clipRect(skia.Rect.MakeLTRB(x - r * 1.3, y - r * 1.3, x + r * 1.3, y - r + 2 * r * paupiere))
            self.forme(cercle(x, y, r), CHAIR, 0.7)
            self.c.restore()
            self.encre(polygone([(x - r, y - r + 2 * r * paupiere), (x + r, y - r + 2 * r * paupiere)], False), 0.8)

    def lys(self, x, y, h, c=OR, t=0.5):
        """Une fleur de lys haute de `h`."""
        m = skia.Matrix.Translate(x, y)
        m.preScale(h / 100.0, h / 100.0)
        for d in ("M0 -50 C14 -34 16 -14 7 8 L-7 8 C-16 -14 -14 -34 0 -50 Z",
                  "M6 10 C10 -14 26 -30 40 -18 C50 -8 42 8 30 4 C34 -4 28 -10 22 -6 C14 0 12 8 12 14 Z",
                  "M-6 10 C-10 -14 -26 -30 -40 -18 C-50 -8 -42 8 -30 4 C-34 -4 -28 -10 -22 -6 C-14 0 -12 8 -12 14 Z",
                  "M-20 14 L20 14 L20 22 L-20 22 Z",
                  "M-6 22 L6 22 C8 34 14 42 20 46 C10 48 4 44 0 52 C-4 44 -10 48 -20 46 C-14 42 -8 34 -6 22 Z"):
            p = trace(d)
            p.transform(m)
            self.lavis(p, c)
            if t:
                self.encre(p, t)


def spirale(x, y, r0, r1, tours, depart=0.0, sens=1):
    p = skia.Path()
    n = int(tours * 40)
    for k in range(n + 1):
        u = k / n
        a = depart + sens * u * tours * math.tau
        r = r0 + (r1 - r0) * u ** 0.85
        q = (x + r * math.cos(a), y + r * math.sin(a))
        p.lineTo(*q) if k else p.moveTo(*q)
    return p


# --- Les dessins ----------------------------------------------------------------------------------------------

def _pied_d_escargot(p, c=OCRE):
    p.forme("M12 214 C36 206 60 198 84 198 L150 198 C168 198 172 180 174 158 C176 132 190 122 206 128 C220 134 218 154 210 166 "
            "C202 182 214 200 200 210 C176 222 60 224 12 214 Z", c, ombre=0.10)
    for x in range(40, 190, 18):
        p.encre(f"M{x} 210 Q{x + 5} 204 {x + 11} 210", 0.5, a=170)


def escargot(p):
    """L'escargot chevalier, lance au poing : le grand classique des marges."""
    p.encre("M96 176 L246 72", 2.2, c=BRUN)
    p.forme("M246 72 L236 88 L228 77 Z", ACIER, 0.8)
    p.forme("M214 94 L170 92 L182 108 L166 122 L196 112 Z", ROUGE, 0.8, ombre=0.2)
    _pied_d_escargot(p)
    p.forme(cercle(88, 136, 66), 0xC98B52, ombre=0.16)
    p.encre(spirale(88, 136, 62, 4, 2.7, 0.9), 1.0)
    for k in range(13):
        a = 0.9 + k * 0.46
        p.encre(polygone([(88 + 54 * math.cos(a), 136 + 54 * math.sin(a)), (88 + 63 * math.cos(a), 136 + 63 * math.sin(a))], False), 0.5, a=170)
    # L'écu.
    p.forme("M104 118 L150 118 C150 150 142 170 127 180 C112 170 104 150 104 118 Z", AZUR, ombre=0.12)
    p.lys(127, 144, 34)
    # Le heaume, sa visière et son plumet.
    p.forme("M196 100 C190 70 160 66 150 82 C168 78 178 90 184 104 Z", ROUGE, 0.9, ombre=0.2)
    p.forme("M172 136 C170 108 186 94 204 96 C222 98 230 112 228 132 L224 148 L178 150 Z", ACIER, ombre=0.14)
    p.encre("M176 126 L228 122", 1.3)
    p.encre("M184 136 L224 133", 0.7)
    for x in (190, 200, 210, 219):
        p.encre(f"M{x} 128 L{x} 134", 0.7)
    # Les yeux sortent par le haut.
    p.encre("M208 98 Q212 78 222 66", 1.5, c=0xB98443)
    p.encre("M196 98 Q194 74 200 58", 1.5, c=0xB98443)
    p.oeil(224, 60, 9, (0.6, 0.3))
    p.oeil(200, 50, 9, (0.7, 0.4))


def lapin(p):
    """Le lapin qui sonne de la trompette."""
    p.forme("M120 82 C104 52 100 18 112 10 C124 6 132 40 132 78 Z", CREME, ombre=0.1)
    p.lavis("M118 70 C110 48 108 28 114 22 C122 28 124 50 126 72 Z", ROSE)
    p.forme("M142 82 C146 48 160 18 172 20 C182 28 170 62 154 86 Z", CREME, ombre=0.1)
    p.lavis("M148 74 C152 52 162 34 168 32 C170 44 160 64 152 78 Z", ROSE)
    p.forme(cercle(196, 212, 17), 0xFFFFFF, 0.9)
    p.forme("M104 150 C96 176 96 222 116 232 L186 232 C204 220 196 176 168 148 Z", CREME, ombre=0.12)
    # Le tabard, aux armes d'Anjou.
    p.forme("M108 146 L170 146 L182 206 L100 206 Z", AZUR, ombre=0.1)
    p.lys(124, 166, 24)
    p.lys(156, 166, 24)
    p.lys(141, 190, 24)
    p.forme(cercle(136, 108, 38, 34), CREME, ombre=0.12)
    p.oeil(122, 100, 8, (-0.5, 0.2))
    p.forme("M96 112 L108 108 L108 118 Z", ROSE, 0.8)
    for d in ("M112 120 L142 114", "M112 124 L142 126", "M112 128 L138 136"):
        p.encre(d, 0.45)
    p.forme(cercle(120, 126, 12, 9), 0xF3C0B4, 0.8)      # la joue gonflée
    # La trompette et sa bannière.
    p.forme("M102 122 L30 112 L10 96 L10 142 L30 126 L102 130 Z", OR, ombre=0.12)
    p.forme("M40 124 L92 128 L90 178 L78 166 L66 180 L54 166 L42 178 Z", ROUGE, ombre=0.12)
    p.lys(66, 146, 28)
    p.forme("M150 160 C130 158 108 146 92 134 C88 128 94 122 100 124 C116 134 136 142 156 144 Z", CREME, ombre=0.1)
    p.forme(cercle(116, 232, 22, 9), CREME)
    p.forme(cercle(166, 232, 22, 9), CREME)
    for x, y in ((8, 74), (2, 88), (22, 66)):
        p.encre(f"M{x + 4} {y + 4} L{x - 4} {y - 8}", 0.8, c=ROUGE)


def silure(p):
    """Le silure de la Loire : trois mètres de long, un béret, aucun remords."""
    p.forme("M30 150 C24 118 58 98 100 104 C150 112 180 146 216 138 C232 134 240 116 250 102 C254 126 250 150 238 162 C246 174 246 192 240 208 "
            "C228 190 214 178 196 176 C160 180 120 196 82 190 C50 186 34 172 30 150 Z", 0x7F8C78, ombre=0.10)
    p.forme("M96 106 C108 82 134 80 150 96 C146 112 134 120 126 120 Z", 0x6C7A68, 0.9, ombre=0.15)
    p.lavis("M36 158 C60 176 120 178 150 172 C120 190 60 192 40 170 Z", 0xD9D3B4)
    p.encre("M30 152 C52 164 76 164 92 154", 1.0)
    p.oeil(70, 130, 9, (-0.4, 0.3), 0.42)
    p.oeil(48, 132, 7, (-0.4, 0.3), 0.42)
    for d in ("M34 146 C14 138 4 150 6 170 C8 182 16 182 16 174", "M46 158 C36 178 30 196 38 208 C44 214 50 206 46 202", "M62 162 C62 184 70 204 82 208 C90 208 90 200 84 200"):
        p.encre(d, 1.0)
    p.forme("M40 118 C34 92 60 76 86 80 C106 84 104 104 92 110 C74 104 56 108 40 118 Z", NOIR)
    p.encre("M66 80 C66 74 70 70 74 70", 1.4)
    for x, y in ((128, 146), (146, 156), (164, 158), (112, 142), (182, 160)):
        p.encre(f"M{x} {y} q", 0.1) if False else p.encre(f"M{x} {y} Q{x + 6} {y - 6} {x + 12} {y}", 0.5, a=150)
    for k, y in enumerate((222, 236)):
        p.encre(f"M{30 + k * 30} {y} Q{50 + k * 30} {y - 10} {70 + k * 30} {y} Q{90 + k * 30} {y + 10} {110 + k * 30} {y} Q{130 + k * 30} {y - 10} {150 + k * 30} {y}", 0.9, c=0x4F8290)


def gabare(p):
    """La gabare, le bateau plat de la Loire, et sa grande voile carrée."""
    p.encre("M124 20 L124 190", 2.0, c=BRUN)
    p.encre("M58 42 L190 42", 1.8, c=BRUN)
    p.forme("M62 44 L186 44 C196 80 196 120 184 152 C150 162 98 162 66 152 C54 118 54 78 62 44 Z", CREME, ombre=0.10)
    for x in (88, 160):
        p.encre(f"M{x} 46 C{x + (5 if x > 124 else -5)} 84 {x + (5 if x > 124 else -5)} 118 {x} 156", 0.5, a=150)
    p.lys(124, 98, 74, AZUR, 0.7)
    p.forme("M124 18 L124 4 L162 12 Z", ROUGE, 0.8)
    p.forme("M18 176 C60 190 190 190 238 170 C234 200 220 216 200 218 L52 218 C32 214 22 198 18 176 Z", BRUN, ombre=0.12)
    p.encre("M26 192 C80 204 180 204 232 188", 0.6, a=170)
    p.encre("M30 204 C80 214 180 214 224 202", 0.5, a=140)
    # La cabane, sa cheminée, et le marinier.
    p.forme("M156 178 L156 154 L206 150 L206 174 Z", OCRE, 0.9, ombre=0.14)
    p.forme("M150 156 L158 142 L204 138 L214 152 Z", ROUGE, 0.9)
    p.forme(cercle(48, 160, 9), CHAIR, 0.8)
    p.forme("M38 156 C40 144 56 144 58 156 Z", NOIR, 0.7)
    p.forme("M38 184 C38 170 58 170 60 186 Z", AZUR, 0.8)
    for k in range(5):
        p.encre(f"M{8 + k * 48} 232 Q{20 + k * 48} 222 {32 + k * 48} 232 Q{44 + k * 48} 242 {56 + k * 48} 232", 0.9, c=0x4F8290)


def dragon(p):
    """Le dragon de Mûrs, qui dort depuis 1480. Ne pas nourrir."""
    p.forme("M150 118 C160 70 196 40 236 34 C224 54 228 66 240 80 C222 78 212 88 214 104 C200 98 188 106 186 122 Z", 0x9A5A46, ombre=0.12)
    for d in ("M156 116 C172 84 200 56 230 40", "M170 118 C186 98 204 86 234 80", "M178 120 C190 110 200 106 212 104"):
        p.encre(d, 0.6)
    p.forme("M28 206 C10 180 26 150 62 146 C90 142 104 112 146 112 C196 114 228 146 226 184 C224 206 204 220 176 220 L60 222 C44 222 34 216 28 206 Z", 0x7C9A5A, ombre=0.10)
    p.forme("M226 180 C250 186 252 216 228 226 C196 238 120 234 96 226 L104 214 C140 222 190 222 212 212 C226 204 224 194 214 192 Z", 0x7C9A5A, ombre=0.1)
    p.forme("M96 220 L80 238 L108 234 Z", ROUGE, 0.8)
    p.forme("M14 200 C10 176 30 162 56 164 C84 166 98 182 94 200 C88 218 60 224 38 220 C22 216 16 210 14 200 Z", 0x8CAA66, ombre=0.12)
    p.encre("M16 204 C36 212 56 212 74 204", 0.9)
    p.encre("M52 184 Q62 192 72 184", 1.1)
    p.point(24, 188, 2.6)
    p.point(34, 186, 2.6)
    for x, y in ((62, 166), (76, 170), (88, 180)):
        p.forme(f"M{x - 6} {y + 2} L{x + 4} {y - 16} L{x + 8} {y + 4} Z", OCRE, 0.7)
    for k in range(7):
        x, y = 112 + k * 17, 118 + abs(k - 2.4) * 5
        p.forme(f"M{x - 7} {y} L{x + 2} {y - 13} L{x + 8} {y + 2} Z", OCRE, 0.7)
    for k in range(3):
        p.encre(f"M{22 + k * 13} {146 - k * 24} l", 0.1) if False else p.encre(polygone([(18 + k * 14, 142 - k * 26), (32 + k * 16, 142 - k * 26), (18 + k * 14, 156 - k * 27), (33 + k * 16, 156 - k * 27)], False), 0.9 + 0.2 * k)


def tram(p):
    """Le tram-escargot : la ligne Z, vue par un moine."""
    _pied_d_escargot(p, 0xCDBB8A)
    p.forme("M22 96 C22 74 34 66 54 66 L132 66 C156 66 168 82 168 104 L168 184 L22 184 Z", 0x5B4B7A, ombre=0.08)
    p.forme("M22 142 L168 142 L168 156 L22 156 Z", OR, 0.7)
    for x in (34, 68, 102):
        p.forme(f"M{x} 84 L{x + 26} 84 L{x + 26} 126 L{x} 126 Z", 0xF6E2A2, 0.8)
    p.forme("M136 84 C152 84 158 94 158 108 L158 126 L136 126 Z", 0xF6E2A2, 0.8)
    # Trois voyageurs, qui n'iront nulle part.
    p.forme(cercle(47, 112, 8), CHAIR, 0.6)
    p.forme(cercle(81, 112, 8), 0xD9A37C, 0.6)
    p.forme("M71 108 C73 98 89 98 91 108 Z", ROUGE, 0.6)
    p.forme(cercle(115, 113, 8), CHAIR, 0.6)
    p.encre("M110 115 L120 115", 0.7)
    p.encre("M60 66 L88 40 L62 26 M88 40 L112 40", 1.2)
    p.encre("M20 26 L150 26", 0.9)
    for x, y in ((150, 26), (156, 18), (160, 30)):
        p.encre(f"M{x} {y} L{x + 10} {y - 5}", 0.7, c=ROUGE)
    p.encre("M86 160 L104 160 L86 178 L104 178", 1.5, c=OR)
    p.encre("M206 130 Q210 104 220 92", 1.6, c=0xB8A371)
    p.encre("M196 130 Q192 104 198 86", 1.6, c=0xB8A371)
    p.oeil(222, 86, 9, (0.6, 0.2), 0.35)
    p.oeil(198, 79, 9, (0.6, 0.2), 0.35)
    p.encre("M200 152 Q208 158 214 150", 0.9)


def mouton(p):
    """Le mouton à roulettes : mille ans d'avance sur la trottinette."""
    for x in (74, 164):
        p.encre(f"M{x} 170 L{x} 204", 2.2, c=NOIR)
        p.forme(cercle(x, 214, 17), BRUN, ombre=0.1)
        for k in range(4):
            a = k * math.pi / 4 + 0.2
            p.encre(polygone([(x - 15 * math.cos(a), 214 - 15 * math.sin(a)), (x + 15 * math.cos(a), 214 + 15 * math.sin(a))], False), 0.6)
        p.point(x, 214, 3.5, OR)
    p.encre("M50 206 L188 206", 1.6, c=BRUN)
    laine = skia.Path()
    for k in range(13):
        a = k * math.tau / 13
        laine = skia.Op(laine, cercle(122 + 58 * math.cos(a), 134 + 38 * math.sin(a), 21), skia.PathOp.kUnion_PathOp)
    laine = skia.Op(laine, cercle(122, 134, 60, 42), skia.PathOp.kUnion_PathOp)
    p.forme(laine, CREME, ombre=0.09)
    for x, y in ((90, 124), (122, 112), (150, 130), (110, 148), (140, 154), (168, 118), (84, 150)):
        p.encre(f"M{x} {y} C{x + 4} {y - 10} {x + 16} {y - 8} {x + 14} {y + 2} C{x + 10} {y + 8} {x + 4} {y + 4} {x + 7} {y}", 0.5, a=170)
    p.forme("M52 84 C66 76 82 82 84 98 C86 122 72 138 58 136 C42 132 38 96 52 84 Z", 0x3B2F33)
    p.forme("M50 92 C36 84 28 90 26 100 C36 106 46 104 52 100 Z", 0x3B2F33, 0.8)
    p.forme("M82 92 C94 84 102 88 106 96 C98 104 90 104 82 102 Z", 0x3B2F33, 0.8)
    p.oeil(57, 102, 7, (0, 0.3))
    p.oeil(75, 102, 7, (0, 0.3))
    p.encre("M60 124 Q66 129 72 124", 0.8, c=CREME)
    p.forme("M46 84 C46 62 92 60 90 84 C80 74 58 74 46 84 Z", 0xFFFFFF, 0.9)
    p.encre("M204 126 C216 122 222 132 214 140", 1.0)
    for y in (184, 196, 176):
        p.encre(f"M{206 + (y % 7) * 3} {y} L{236 + (y % 5) * 3} {y}", 0.7, a=160)


def rose(p):
    """La rose des vents : le nord porte la couronne."""
    p.encre(cercle(128, 136, 74), 1.0)
    p.encre(cercle(128, 136, 66), 0.5)
    for k in range(32):
        a = k * math.tau / 32
        p.encre(polygone([(128 + 66 * math.cos(a), 136 + 66 * math.sin(a)), (128 + 74 * math.cos(a), 136 + 74 * math.sin(a))], False), 0.5)
    for tour, (r, l, c1, c2) in enumerate(((66, 20, OCRE, CREME), (92, 20, ROUGE, CREME))):
        for k in range(4):
            a = k * math.pi / 2 + (math.pi / 4 if tour == 0 else 0) - math.pi / 2
            bout = (128 + r * math.cos(a), 136 + r * math.sin(a))
            g = (128 + l * math.cos(a - math.pi / 4), 136 + l * math.sin(a - math.pi / 4))
            d = (128 + l * math.cos(a + math.pi / 4), 136 + l * math.sin(a + math.pi / 4))
            p.forme(polygone([(128, 136), g, bout]), c1, 0.7)
            p.forme(polygone([(128, 136), d, bout]), c2, 0.7)
    p.forme(cercle(128, 136, 9), OR, 0.8)
    p.forme("M104 40 L100 14 L114 26 L128 8 L142 26 L156 14 L152 40 Z", OR, 0.9, ombre=0.14)
    for x in (100, 128, 156):
        p.forme(cercle(x, 12 if x != 128 else 7, 4), ROUGE, 0.6)


def pigeon(p):
    """Pixel, pigeon messager, avec sa sacoche et ses lunettes."""
    p.encre("M112 214 L108 236 M108 236 L94 240 M108 236 L118 242 M140 214 L142 236 M142 236 L128 241 M142 236 L154 241", 1.2, c=0xC96A4A)
    p.forme("M64 118 C40 150 20 190 14 214 C44 210 70 200 92 184 Z", 0x7D8698, ombre=0.1)
    p.forme("M88 84 C62 108 60 166 88 196 C112 220 160 222 182 188 C200 156 188 118 166 96 Z", 0xA7B0C0, ombre=0.10)
    p.forme("M94 124 C78 150 76 178 88 192 C112 192 138 170 144 138 Z", 0x8791A6, ombre=0.12)
    p.encre("M90 164 C106 164 122 156 134 144 M88 178 C104 178 120 170 134 156", 0.6)
    p.forme("M100 104 C112 120 146 122 164 104 C166 96 160 90 150 90 L112 90 Z", 0x5E9A82, 0.8)
    p.forme(cercle(136, 68, 34, 32), 0xA7B0C0, ombre=0.12)
    p.forme("M168 66 L196 76 L168 84 Z", 0xE0A85A, 0.9)
    p.forme(cercle(150, 62, 13), 0xFFF6DC, 1.1)
    p.forme(cercle(122, 62, 13), 0xFFF6DC, 1.1)
    p.encre("M134 60 Q136 56 138 60", 1.0)
    p.point(154, 63, 4.6)
    p.point(127, 63, 4.6)
    p.encre("M106 92 C98 130 120 170 160 186", 1.6, c=BRUN)
    p.forme("M144 162 L190 158 L194 194 L148 198 Z", BRUN, ombre=0.12)
    p.forme("M144 162 L190 158 L170 180 Z", 0xA06C48, 0.8)
    p.forme(cercle(169, 178, 4), OR, 0.6)


def vache(p):
    """La vache des prairies de l'île Saint-Aubin, qui a vu passer le tram."""
    for x in (72, 94, 158, 180):
        p.forme(f"M{x} 160 L{x + 14} 160 L{x + 12} 216 L{x + 2} 216 Z", CREME, 0.9)
        p.lavis(f"M{x + 1} 208 L{x + 13} 208 L{x + 12} 217 L{x + 2} 217 Z", NOIR)
    p.forme("M60 104 C92 92 160 92 194 102 C208 116 206 156 192 166 C150 176 100 176 72 168 C56 156 52 122 60 104 Z", CREME, ombre=0.1)
    for d in ("M96 98 C116 92 130 104 122 120 C108 130 90 118 96 98 Z", "M150 130 C168 122 188 132 182 150 C168 162 148 152 150 130 Z", "M70 140 C80 134 92 142 88 154 C78 160 68 152 70 140 Z"):
        p.lavis(d, BRUN)
        p.encre(d, 0.5)
    p.forme("M126 170 C128 184 148 184 150 170 Z", ROSE, 0.8)
    p.encre("M196 108 C214 116 212 146 220 166", 1.2)
    p.forme(cercle(221, 172, 6, 9), BRUN, 0.7)
    p.forme("M34 74 C48 66 72 70 78 84 C82 108 72 132 56 136 C38 136 28 104 34 74 Z", CREME, ombre=0.1)
    p.forme("M32 116 C40 108 66 108 72 118 C72 136 62 142 52 142 C40 142 32 132 32 116 Z", ROSE, 0.9)
    p.point(44, 126, 2.8)
    p.point(60, 126, 2.8)
    p.oeil(44, 92, 7, (0.2, 0.3), 0.3)
    p.oeil(64, 92, 7, (0.2, 0.3), 0.3)
    p.forme("M36 76 C22 72 18 58 24 48 C28 58 36 64 44 68 Z", OCRE, 0.8)
    p.forme("M74 78 C86 72 88 58 82 48 C78 58 72 64 64 68 Z", OCRE, 0.8)
    p.encre("M48 142 Q52 150 58 142", 0.8)
    p.encre("M58 140 C60 154 70 158 78 156", 0.7, c=VERT)
    for x in (30, 112, 134, 206, 228):
        p.encre(f"M{x} 224 L{x - 4} 212 M{x + 4} 224 L{x + 5} 210 M{x + 8} 224 L{x + 13} 213", 0.7, c=VERT)


def pedalo(p):
    """Le pédalo du lac de Maine : un cygne en plastique, une couronne, et une très haute idée de lui-même."""
    p.encre("M168 150 L168 72", 1.6, c=BRUN)
    p.forme("M112 82 C118 44 150 28 168 28 C188 28 218 44 224 82 C214 74 206 74 196 82 C188 74 178 74 168 82 C158 74 148 74 140 82 C130 74 120 74 112 82 Z", ROUGE, ombre=0.10)
    for d in ("M168 28 C152 44 142 62 140 82 C148 74 158 74 168 82 Z", "M168 28 C194 42 206 60 224 82 C214 74 206 74 196 82 C194 62 184 44 168 28 Z"):
        p.lavis(d, CREME)
        p.encre(d, 0.5)
    p.encre("M168 28 L168 18", 1.4)
    p.forme("M130 164 C130 128 148 126 150 164 Z", AZUR, 0.8)
    p.forme(cercle(141, 120, 11), CHAIR, 0.8)
    p.forme("M129 116 C130 102 152 102 153 116 Z", OCRE, 0.7)
    p.encre("M137 125 Q141 129 146 125", 0.6)
    p.forme("M60 150 C38 122 42 88 60 70 C74 56 98 62 99 82 C100 96 88 98 83 92 C77 86 70 94 71 106 C73 126 88 138 100 150 L206 148 C226 138 238 126 246 112 "
            "C250 146 238 182 208 198 L74 200 C44 196 32 182 32 168 C32 156 44 150 60 150 Z", 0xFBF7EC, ombre=0.08)
    p.forme("M104 170 C124 142 176 142 222 136 C212 164 178 184 140 186 C122 186 108 180 104 170 Z", CREME, 0.9, ombre=0.12)
    for x in (140, 166, 190):
        p.encre(f"M{x} 176 C{x + 10} 170 {x + 18} 160 {x + 22} 148", 0.5, a=150)
    p.forme("M96 74 C112 76 122 84 126 94 C114 95 102 94 95 90 Z", 0xE48A3C, 0.9)
    p.forme("M95 72 C101 74 102 86 95 92 C90 88 89 78 95 72 Z", NOIR, 0.6)
    p.oeil(80, 78, 7, (0.3, 0.2), 0.5)
    p.forme("M60 66 L54 40 L70 52 L78 34 L88 51 L102 42 L98 66 C86 58 72 58 60 66 Z", OR, 0.9)
    for k, y in enumerate((206, 222)):
        p.encre(f"M{8 + k * 22} {y} " + " ".join(f"Q{20 + k * 22 + 48 * n} {y - 10} {32 + k * 22 + 48 * n} {y} Q{44 + k * 22 + 48 * n} {y + 10} {56 + k * 22 + 48 * n} {y}" for n in range(4)), 0.9, c=0x4F8290)


def heron(p):
    """Le héron des prairies de la Baumette. Il pêche en bottes, et il a tout son temps."""
    p.encre("M136 146 L132 204", 1.8, c=OCRE)
    p.encre("M156 146 L172 172 L160 178", 1.8, c=OCRE)
    p.forme("M120 176 L146 176 L145 222 L108 222 C106 208 118 206 121 200 Z", VERT, ombre=0.12)
    p.encre("M120 184 L146 184", 0.6)
    p.forme("M100 116 C98 96 118 84 146 88 C186 94 214 116 240 148 C212 146 196 158 160 156 C126 156 102 140 100 116 Z", 0x8FA0B8, ombre=0.12)
    p.lavis("M130 112 C158 106 190 124 232 148 C200 144 168 152 146 142 C134 136 128 124 130 112 Z", 0x5F7089)
    p.encre("M130 112 C158 106 190 124 232 148 C200 144 168 152 146 142 C134 136 128 124 130 112 Z", 0.7)
    p.forme("M104 128 C76 118 70 96 84 78 C94 64 90 50 76 46 C64 44 56 52 56 62 L68 66 C70 62 74 62 74 66 C74 76 58 86 60 108 C62 132 84 146 112 144 Z", 0xE9E6DC, ombre=0.08)
    p.forme("M56 50 C40 54 22 62 8 74 C26 74 44 70 60 64 Z", OCRE, 0.9)
    p.forme("M52 52 C60 36 84 36 88 52 C78 50 66 50 58 56 Z", NOIR, 0.7)
    p.encre("M84 48 C98 46 108 52 118 62", 1.0)
    p.oeil(68, 54, 5, (-0.4, 0.2), 0.45)
    p.forme("M6 82 C2 96 4 112 12 122 C20 112 24 96 18 82 L24 74 L2 74 Z", ACIER, 0.8)
    p.point(11, 110, 1.6)
    for x in (92, 104, 156, 172, 200):
        p.encre(f"M{x} 230 L{x - 5} 206 M{x + 4} 230 L{x + 6} 202 M{x + 8} 230 L{x + 15} 210", 0.8, c=VERT)
    p.encre("M64 230 Q84 222 104 230 Q124 238 144 230 Q164 222 184 230", 0.9, c=0x4F8290)


def couronne(p):
    p.forme("M40 190 L26 84 L78 128 L128 60 L178 128 L230 84 L216 190 Z", OR, ombre=0.10)
    p.forme("M40 176 L216 176 L214 206 L42 206 Z", 0xD49A2C, ombre=0.1)
    for x, y, c in ((26, 80, ROUGE), (128, 54, AZUR), (230, 80, ROUGE)):
        p.forme(cercle(x, y, 11), c, 0.9)
    for x, c in ((66, ROUGE), (97, VERT), (128, AZUR), (159, VERT), (190, ROUGE)):
        p.forme(cercle(x, 191, 8, 7), c, 0.7)
    p.lys(128, 144, 54)


DESSINS = {f.__name__: f for f in (escargot, lapin, silure, gabare, dragon, tram, mouton, rose, pigeon, vache, couronne, pedalo, heron)}
CASE, COLONNES = 256, 4


def poser(c, nom, x, y, taille, miroir=False, angle=0.0, trait=3.2, voile=255):
    """Un dessin de `taille` de côté, centré en (x, y)."""
    c.save()
    c.translate(x, y)
    c.rotate(angle)
    c.scale((-1 if miroir else 1) * taille / 256.0, taille / 256.0)
    c.translate(-128, -128)
    if voile < 255:
        c.saveLayerAlpha(None, voile)
    DESSINS[nom](Plume(c, trait))
    if voile < 255:
        c.restore()
    c.restore()


def planche(e=1.0):
    n = len(DESSINS)
    rangs = math.ceil(n / COLONNES)
    s = skia.Surface(int(COLONNES * CASE * e), int(rangs * CASE * e))
    c = s.getCanvas()
    c.clear(0)
    c.scale(e, e)
    for k, nom in enumerate(DESSINS):
        poser(c, nom, (k % COLONNES + 0.5) * CASE, (k // COLONNES + 0.5) * CASE, CASE * 0.97)
    return s


def main():
    if sys.argv[1] == "--planche":
        s = planche(1.4)
        t = skia.Surface(s.width(), s.height())
        t.getCanvas().clear(couleur(0xF0E2C0))
        t.getCanvas().drawImage(s.makeImageSnapshot(), 0, 0)
        t.makeImageSnapshot().save(sys.argv[2], skia.kJPEG if sys.argv[2].endswith("jpg") else skia.kPNG)
        return
    d = os.path.join(sys.argv[1], "interface")
    planche().makeImageSnapshot().save(os.path.join(d, "droleries.png"), skia.kPNG)
    with open(os.path.join(d, "droleries.json"), "w", encoding="utf-8") as f:
        json.dump({"case": CASE, "colonnes": COLONNES, "noms": list(DESSINS)}, f, ensure_ascii=False)


if __name__ == "__main__":
    main()
