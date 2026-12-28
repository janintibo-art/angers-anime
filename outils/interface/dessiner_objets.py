"""Un dessin pour chaque chose que le roi peut mettre dans son sac, chaque sceau et chaque sorte de lieu de la carte,
à la même plume que les drôleries des marges.

    python3 dessiner_objets.py dossier_du_projet         # interface/objets.png et interface/objets.json
    python3 dessiner_objets.py --planche image.jpg       # tous, l'un à côté de l'autre, pour les regarder

Le nom d'un dessin est celui de l'article (donnees/survie.json) ou de l'objet d'histoire (donnees/histoire.json).
Dépendances : pip install skia-python
"""
import json
import math
import os
import sys

import skia

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from droleries import (ACIER, AZUR, BRUN, CHAIR, CREME, ENCRE, GRIS, NOIR, OCRE, OR, ROSE, ROUGE, VERT, Plume, cercle, couleur, polygone, spirale, trace)  # noqa: E402

CROUTE, MIE, BLEU, BORDEAUX, BLANC = 0xC98A45, 0xF3DDA8, 0x8FB8D8, 0x7D2533, 0xFFFFFF
DESSINS = {}


def dessin(f):
    DESSINS[f.__name__] = f
    return f


def tourne(p, angle, x=128, y=128):
    """Tourne ce qui sera tracé, jusqu'au prochain p.c.restore()."""
    p.c.save()
    p.c.rotate(angle, x, y)


def ecrit(p, texte, x, y, taille, c=ENCRE, angle=0.0, gras=True):
    police = skia.Font(skia.Typeface("DejaVu Serif", skia.FontStyle.Bold() if gras else skia.FontStyle.Normal()), taille)
    p.c.save()
    p.c.rotate(angle, x, y)
    p.c.drawString(texte, x - police.measureText(texte) / 2, y + taille * 0.36, police, skia.Paint(AntiAlias=True, Color=couleur(c)))
    p.c.restore()


def vapeur(p, x, y, n=3, pas=20):
    for k in range(n):
        q = x + (k - (n - 1) / 2) * pas
        p.encre(f"M{q} {y} C{q - 12} {y - 14} {q + 12} {y - 24} {q} {y - 40}", 0.8, a=150)


def eclat(p, x, y, r=12):
    """Un petit reflet en croix."""
    p.lavis(f"M{x} {y - r} Q{x} {y} {x + r} {y} Q{x} {y} {x} {y + r} Q{x} {y} {x - r} {y} Q{x} {y} {x} {y - r} Z", BLANC, 235)


# --- À manger -------------------------------------------------------------------------------------------------

@dessin
def pain(p):
    tourne(p, -38)
    p.forme("M14 128 C14 108 34 100 60 100 L196 100 C222 100 242 108 242 128 C242 148 222 156 196 156 L60 156 C34 156 14 148 14 128 Z", CROUTE, ombre=0.12)
    for x in (54, 90, 126, 162, 198):
        p.forme(f"M{x - 16} 144 C{x - 8} 126 {x + 4} 114 {x + 20} 108 C{x + 18} 124 {x + 4} 138 {x - 16} 144 Z", MIE, 0.7)
    p.c.restore()


@dessin
def croissant_beurre(p):
    p.forme("M20 164 C16 100 66 48 130 48 C196 48 242 100 236 168 C234 190 210 190 204 170 C196 134 166 112 128 112 C90 112 60 134 52 168 C46 190 22 188 20 164 Z", CROUTE, ombre=0.1)
    for d in ("M86 56 C74 76 70 98 76 126", "M118 48 C108 66 104 88 106 114", "M152 50 C158 70 158 92 152 116", "M186 66 C194 84 192 106 182 130", "M50 86 C46 106 48 128 56 148", "M214 96 C218 114 214 134 204 152"):
        p.encre(d, 0.8)
    p.encre("M62 92 Q72 74 88 66", 1.0, c=MIE, a=190)
    p.forme("M100 186 L150 178 L164 196 L112 206 Z", 0xF7E08C, 0.9, ombre=0.2)
    p.encre("M112 206 L112 218 L164 208 L164 196", 0.9)


@dessin
def sandwich(p):
    tourne(p, -14)
    p.forme("M22 156 L234 156 C240 184 220 194 196 194 L60 194 C36 194 16 184 22 156 Z", CROUTE, ombre=0.12)
    p.forme("M16 150 C30 138 40 164 56 150 C70 138 80 164 98 150 C112 138 124 164 140 150 C156 138 166 164 184 150 C200 138 214 162 240 148 L238 164 L18 166 Z", 0x9CBF5A, 0.8)
    for x in (56, 104, 152, 200):
        p.forme(f"M{x - 26} 128 L{x + 22} 124 L{x + 26} 148 L{x - 22} 152 Z", 0xB5613F, 0.9, ombre=0.18)
        p.encre(f"M{x - 20} 138 L{x + 20} 134", 1.4, c=0xF0CDB4)
    p.forme("M22 126 C18 88 60 74 128 74 C196 74 238 88 234 126 C170 134 86 134 22 126 Z", CROUTE, ombre=0.12)
    for x in (70, 120, 170):
        p.encre(f"M{x} 106 L{x + 22} 86", 1.5, c=MIE)
    p.c.restore()


@dessin
def quernon(p):
    for x, y, a in ((86, 176, 6), (166, 182, -8), (124, 128, 12)):
        tourne(p, a, x, y)
        p.forme(f"M{x - 40} {y - 28} L{x + 32} {y - 28} L{x + 32} {y + 30} L{x - 40} {y + 30} Z", 0x6F93B8, ombre=0.14)
        p.forme(f"M{x - 40} {y - 28} L{x - 28} {y - 42} L{x + 44} {y - 42} L{x + 32} {y - 28} Z", 0x93B4D3, 0.9)
        p.forme(f"M{x + 32} {y - 28} L{x + 44} {y - 42} L{x + 44} {y + 16} L{x + 32} {y + 30} Z", 0x56789C, 0.9)
        p.c.restore()
    p.forme("M108 62 L150 66 L146 104 L104 100 Z", 0x6B4427, 0.9, ombre=0.2)
    p.encre("M112 62 C116 52 126 54 124 64 C132 56 140 60 134 68", 0.8, c=OR)
    eclat(p, 96, 126, 11)


@dessin
def pomme(p):
    p.forme("M128 92 C100 66 40 76 36 136 C34 190 78 232 104 230 C118 230 120 222 130 222 C140 222 144 230 156 230 C188 230 226 184 220 132 C214 76 158 68 128 92 Z", 0xC23B2C, ombre=0.12)
    p.lavis("M62 116 C70 98 86 94 96 98 C84 108 74 122 70 144 C62 140 58 128 62 116 Z", 0xF0A08C, 190)
    p.encre("M128 94 C126 72 132 52 146 38", 1.6, c=BRUN)
    p.forme("M140 66 C156 38 190 36 206 48 C196 76 164 84 140 66 Z", VERT, 0.9, ombre=0.15)
    p.encre("M144 66 C164 60 184 54 200 50", 0.5)


@dessin
def eau(p):
    p.forme("M112 30 L146 30 L146 52 L112 52 Z", AZUR, 0.9, ombre=0.2)
    p.forme("M108 54 L150 54 C150 78 176 86 176 112 L176 218 C176 230 168 236 158 236 L100 236 C90 236 82 230 82 218 L82 112 C82 86 108 78 108 54 Z", 0xCFE6F2, ombre=0.1)
    p.lavis("M85 150 C104 142 116 158 134 150 C150 143 162 154 173 148 L173 216 C173 228 166 233 158 233 L100 233 C92 233 85 228 85 216 Z", BLEU, 190)
    p.forme("M82 118 L176 118 L176 174 L82 174 Z", CREME, 0.8)
    p.encre("M92 156 C102 146 110 164 120 156 C130 148 138 164 148 156 C156 150 162 160 168 156", 1.0, c=AZUR)
    p.lys(129, 136, 24, AZUR, 0)
    p.encre("M96 96 L96 108", 1.2, c=BLANC)


@dessin
def cafe(p):
    vapeur(p, 128, 58)
    p.forme("M70 66 L186 66 L192 90 L64 90 Z", 0x5A3A28, ombre=0.15)
    p.forme("M74 90 L182 90 L168 230 L88 230 Z", CREME, ombre=0.12)
    p.forme("M79 124 L177 124 L171 186 L85 186 Z", 0xB97F4C, 0.9, ombre=0.12)
    p.lys(128, 154, 42, CREME, 0.4)


@dessin
def tartine(p):
    p.forme("M36 96 C30 58 82 44 128 44 C174 44 226 58 220 96 C218 112 208 116 208 130 L204 206 C204 218 194 222 184 222 L72 222 C62 222 52 218 52 206 L48 130 C48 116 38 112 36 96 Z", CROUTE, ombre=0.08)
    p.lavis("M50 96 C46 70 90 58 128 58 C166 58 210 70 206 96 C204 108 195 112 195 128 L191 200 C191 206 186 209 180 209 L76 209 C70 209 65 206 65 200 L61 128 C61 112 52 108 50 96 Z", MIE)
    p.forme("M66 100 C68 78 100 70 128 72 C160 70 190 78 190 102 C188 116 178 116 180 134 C182 158 170 154 168 172 C166 186 154 186 152 172 C150 156 136 160 134 178 C132 196 116 194 116 178 C116 160 98 164 94 148 C90 132 72 124 66 100 Z", 0xB3262E, 0.9)
    p.encre("M88 98 C96 88 112 84 124 84", 1.4, c=0xF0A08C)
    for x, y in ((118, 112), (150, 104), (142, 136), (96, 116)):
        p.point(x, y, 3, 0x6E1019)


@dessin
def quignon(p):
    p.forme("M40 172 C34 120 74 78 128 78 C172 78 196 94 204 112 L190 128 L206 142 L188 156 L200 176 C160 200 60 200 40 172 Z", 0xA98B66, ombre=0.12)
    p.forme("M204 112 L190 128 L206 142 L188 156 L200 176 C216 172 224 152 222 136 C220 122 214 114 204 112 Z", 0xD9C9A4, 0.9)
    for d in ("M78 118 C88 104 100 96 112 94", "M112 134 C122 116 136 106 150 102", "M66 154 C70 144 76 136 84 130"):
        p.encre(d, 1.0)
    for x, y in ((92, 152), (138, 158), (158, 138)):
        p.lavis(cercle(x, y, 9, 7), VERT, 130)
    # La mouche, qui avait réservé.
    p.encre("M178 72 C190 58 196 48 186 40 C176 34 170 44 180 48", 0.6, pointille=[5, 7])
    p.forme(cercle(170, 78, 9, 7, 20), NOIR, 0.5)
    p.lavis(cercle(164, 70, 9, 5, -40), BLANC, 200)
    p.lavis(cercle(176, 69, 9, 5, 40), BLANC, 200)


@dessin
def chips(p):
    p.forme("M60 60 L196 52 C188 90 206 140 198 232 L62 236 C50 180 70 110 60 60 Z", 0xD9A62C, ombre=0.1)
    p.forme("M56 60 C70 44 88 66 104 52 C120 40 134 60 152 48 C168 38 182 58 200 50 L198 72 L60 78 Z", 0xF1CB62, 0.9)
    for x, y, a in ((86, 40, -20), (128, 30, 12), (166, 38, -8)):
        p.forme(cercle(x, y, 26, 16, a), 0xF4DC8A, 0.8, ombre=0.14)
    p.forme(cercle(130, 142, 44, 40), ROUGE, 0.9, ombre=0.12)
    p.oeil(114, 132, 10, (0.2, 0.3))
    p.oeil(146, 132, 10, (-0.2, 0.3))
    p.forme("M104 154 C116 176 146 176 156 154 Z", CREME, 0.8)
    p.encre("M80 212 L180 208", 0.7)


@dessin
def onigiri(p):
    p.forme("M128 40 C142 40 150 48 158 62 L222 176 C232 196 222 216 198 216 L58 216 C34 216 24 196 34 176 L98 62 C106 48 114 40 128 40 Z", BLANC, ombre=0.1)
    for x, y in ((110, 78), (146, 92), (88, 126), (170, 140), (62, 186), (196, 186), (124, 108)):
        p.encre(f"M{x} {y} L{x + 7} {y + 4}", 0.6, a=120)
    p.forme("M94 150 L162 150 L166 216 L90 216 Z", 0x2F4A3A, 0.9, ombre=0.16)
    p.oeil(108, 126, 7, (0.2, 0.2))
    p.oeil(148, 126, 7, (-0.2, 0.2))
    p.encre("M120 136 Q128 144 136 136", 0.9)
    p.lavis(cercle(94, 138, 8, 5), ROSE, 200)
    p.lavis(cercle(162, 138, 8, 5), ROSE, 200)


@dessin
def limonade(p):
    p.forme("M112 24 L146 24 L148 60 C148 72 138 74 138 86 C138 98 172 104 172 130 L170 218 C170 230 162 236 152 236 L106 236 C96 236 88 230 88 218 L86 130 C86 104 120 98 120 86 C120 74 110 72 110 60 Z", 0xBFE3DE, ombre=0.1)
    p.lavis("M89 142 C106 134 118 150 134 142 C148 136 158 148 169 140 L167 216 C167 228 160 233 152 233 L106 233 C98 233 91 228 91 216 Z", 0x7CC7C4, 200)
    p.forme(cercle(129, 66, 13), AZUR, 0.8)
    p.point(125, 62, 4, BLANC)
    p.forme("M86 160 L171 160 L170 206 L88 206 Z", ROUGE, 0.8, ombre=0.1)
    ecrit(p, "POP", 129, 183, 30, CREME)
    for x, y, r in ((106, 144, 4), (146, 130, 5), (128, 118, 3), (152, 150, 3)):
        p.encre(cercle(x, y, r), 0.5, c=BLANC)


@dessin
def pissenlit(p):
    p.encre("M130 92 C124 130 134 150 128 176", 2.4, c=VERT)
    p.forme("M128 176 C96 150 84 170 46 142 C52 170 84 176 74 188 C100 200 118 192 128 186 C140 194 160 200 184 186 C174 176 204 168 212 142 C172 168 158 150 128 176 Z", VERT, 0.9, ombre=0.14)
    p.forme("M122 184 L136 184 C136 204 130 224 126 244 C124 224 120 204 122 184 Z", 0xD9C08C, 0.9)
    p.encre("M124 204 C114 210 108 218 106 228 M132 206 C142 212 146 222 148 230", 0.7)
    for k in range(18):
        a = k * math.tau / 18
        p.forme(polygone([(130 + 20 * math.cos(a - 0.16), 72 + 20 * math.sin(a - 0.16)), (130 + 56 * math.cos(a - 0.09), 72 + 52 * math.sin(a - 0.09)),
                          (130 + 56 * math.cos(a + 0.09), 72 + 52 * math.sin(a + 0.09)), (130 + 20 * math.cos(a + 0.16), 72 + 20 * math.sin(a + 0.16))]), 0xF5CC3A, 0.6)
    p.forme(cercle(130, 72, 24), 0xE8A92C, 0.7, ombre=0.16)


# --- À revendre, à lire, à garder -----------------------------------------------------------------------------

@dessin
def ecu(p):
    p.forme(cercle(152, 150, 78), 0xC9962C, ombre=0.08)
    p.forme(cercle(112, 116, 84), OR, ombre=0.10)
    p.encre(cercle(112, 116, 70), 0.6, pointille=[2, 7])
    # Le profil du roi, qui a gardé son nez.
    p.forme("M88 160 C84 144 92 138 90 126 C78 118 80 88 98 80 C122 70 142 82 142 98 L142 106 L154 118 L144 122 L146 132 C146 142 136 144 126 142 L128 160 Z", 0xF2CC66, 0.9)
    p.forme("M88 86 L84 62 L98 72 L110 54 L122 70 L138 60 L138 84 Z", 0xD9A62C, 0.9)
    p.point(130, 104, 3)
    p.encre("M132 132 L142 131", 0.7)
    eclat(p, 58, 78, 14)


@dessin
def canette(p):
    p.forme("M82 52 C100 44 156 44 174 52 L182 74 C178 96 168 100 184 124 C196 146 176 160 182 206 L172 226 C150 234 106 234 84 226 L74 206 C80 172 66 158 78 132 C92 104 78 98 74 74 Z", 0xB9C0C8, ombre=0.1)
    p.lavis("M77 80 C80 100 90 106 79 132 C70 154 80 168 77 196 L179 196 C178 164 192 146 181 124 C170 104 176 98 179 80 Z", ROUGE)
    p.encre("M77 80 C80 100 90 106 79 132 C70 154 80 168 77 196 M179 80 C176 98 170 104 181 124 C192 146 178 164 179 196 M77 196 L179 196 M77 80 L179 80", 0.8)
    p.forme(cercle(128, 56, 46, 11), 0xDDE2E6, 0.9)
    p.forme(cercle(132, 55, 14, 5), ACIER, 0.6)
    p.encre("M92 134 L128 124 L118 150 L160 140", 1.0)
    ecrit(p, "vide", 128, 176, 26, CREME, -6)


@dessin
def livre(p):
    p.forme("M62 40 L190 34 L200 214 L70 222 Z", 0x4E7A6B, ombre=0.08)
    p.forme("M70 222 L200 214 L200 228 L74 236 C66 236 62 228 70 222 Z", CREME, 0.8)
    p.forme("M162 35 L190 34 L192 64 Z", 0x8DB3A5, 0.8)
    p.forme("M84 70 L160 66 L162 98 L86 102 Z", CREME, 0.7)
    for y in (78, 88):
        p.encre(f"M94 {y} L152 {y - 3}", 0.7, a=170)
    p.forme(cercle(130, 152, 30), OR, 0.8, ombre=0.14)
    p.encre("M116 152 C122 138 138 138 144 152 C138 166 122 166 116 152 Z", 0.8)
    p.point(130, 152, 5)
    p.encre("M70 50 L78 218", 0.6, a=150)


@dessin
def figurine(p):
    p.forme(cercle(128, 220, 70, 16), BRUN, ombre=0.2)
    p.forme("M106 150 L100 214 L122 214 L128 168 L134 214 L156 214 L150 150 Z", 0x5F6E8C, 0.9, ombre=0.12)
    p.forme("M92 92 C104 84 152 84 164 92 L156 156 L100 156 Z", ACIER, ombre=0.12)
    p.lys(128, 122, 40, AZUR, 0.4)
    p.forme("M94 94 C74 104 66 128 72 146 L86 144 C86 128 92 118 102 112 Z", ACIER, 0.9)
    p.forme("M162 94 C182 88 194 70 196 50 L182 46 C178 62 168 74 154 80 Z", ACIER, 0.9)
    p.encre("M188 78 L194 14", 1.8, c=BRUN)
    p.forme("M194 14 L186 30 L202 30 Z", ACIER, 0.7)
    # À la place de la tête, un ressort et des regrets.
    p.encre("M118 86 L138 80 L118 72 L138 66 L118 58 L136 52", 1.0)
    ecrit(p, "?", 128, 34, 34, ROUGE)


@dessin
def de20(p):
    a = [(128 + 104 * math.cos(math.radians(60 * k - 90)), 128 + 104 * math.sin(math.radians(60 * k - 90))) for k in range(6)]
    t = [(128, 66), (184, 160), (72, 160)]
    p.forme(polygone(a), 0x7A3FA0, 1.2)
    for tri, c in (([a[0], t[0], a[1]], 0x9A62BE), ([a[1], t[0], t[1]], 0x8A4FB0), ([a[1], t[1], a[2]], 0x6A3390), ([a[2], t[1], a[3]], 0x5A2880), ([t[1], a[3], t[2]], 0x6A3390),
                   ([a[3], t[2], a[4]], 0x5E2C86), ([a[4], t[2], a[5]], 0x7A3FA0), ([t[2], a[5], t[0]], 0x8F56B4), ([a[5], t[0], a[0]], 0xA672C8)):
        p.forme(polygone(tri), c, 0.8)
    p.forme(polygone(t), 0xB184D2, 1.0)
    ecrit(p, "20", 128, 132, 46, CREME)
    eclat(p, 86, 66, 13)


@dessin
def manga(p):
    p.forme("M58 36 L186 30 L198 216 L66 224 Z", CREME, ombre=0.06)
    p.forme("M66 224 L198 216 L200 228 L72 236 Z", BLANC, 0.8)
    p.c.save()
    p.c.clipPath(trace("M58 36 L186 30 L198 216 L66 224 Z"), True)
    for k in range(26):
        g = k * math.tau / 26
        p.lavis(polygone([(128 + 64 * math.cos(g), 134 + 64 * math.sin(g)), (128 + 190 * math.cos(g - 0.06), 134 + 190 * math.sin(g - 0.06)),
                          (128 + 190 * math.cos(g + 0.06), 134 + 190 * math.sin(g + 0.06))]), ROUGE)
    p.c.restore()
    p.encre("M58 36 L186 30 L198 216 L66 224 Z")
    p.forme("M84 120 C80 84 104 74 128 74 C154 72 176 86 172 122 C170 156 150 176 130 178 C108 178 88 156 84 120 Z", CHAIR, 0.9)
    p.forme("M80 122 L74 84 L92 90 L92 62 L112 78 L124 52 L138 76 L160 58 L162 86 L182 82 L176 122 L160 100 L144 108 L128 96 L112 108 L98 98 Z", NOIR, 0.8)
    for x in (108, 150):
        p.forme(cercle(x, 130, 12, 16), BLANC, 0.8)
        p.lavis(cercle(x, 132, 8, 12), AZUR)
        p.point(x - 3, 126, 4, BLANC)
    p.forme("M118 158 L142 157 L130 168 Z", ROUGE, 0.7)
    p.forme(cercle(176, 54, 20), OR, 0.8)
    ecrit(p, "3", 176, 54, 26)


@dessin
def gps(p):
    p.encre("M128 200 C128 226 160 222 186 236", 1.6, c=NOIR)
    p.forme("M34 62 C34 50 42 44 54 44 L202 44 C214 44 222 50 222 62 L222 182 C222 194 214 200 202 200 L54 200 C42 200 34 194 34 182 Z", 0x3C4457, ombre=0.08)
    p.forme("M50 60 L206 60 L206 176 L50 176 Z", 0xBFD9A8, 0.8)
    p.encre("M50 130 L112 118 L150 60 M112 118 L132 176 M150 60 L206 104", 2.6, c=BLANC)
    p.encre("M132 176 L112 118 L68 92", 2.4, c=AZUR)
    p.forme("M68 74 L88 104 L68 96 L52 108 Z", ROUGE, 0.8)
    p.forme("M130 72 L204 72 L204 106 L150 106 L138 120 L140 106 L130 106 Z", BLANC, 0.8)
    ecrit(p, "demi-tour", 167, 89, 11.5)


@dessin
def autoradio(p):
    for d, c in (("M80 178 C76 206 96 208 88 236", ROUGE), ("M104 178 C104 202 118 210 112 238", AZUR), ("M128 178 C132 200 124 214 134 234", OR)):
        p.encre(d, 1.5, c=c)
    p.forme("M24 84 L232 84 L232 180 L24 180 Z", 0x3C4457, ombre=0.08)
    p.forme(cercle(56, 132, 22), GRIS, 0.9, ombre=0.16)
    p.encre("M56 132 L66 118", 1.1)
    p.forme(cercle(202, 132, 22), GRIS, 0.9, ombre=0.16)
    p.encre("M202 132 L190 122", 1.1)
    p.forme("M88 100 L170 100 L170 134 L88 134 Z", 0xE8A050, 0.8)
    ecrit(p, "14:53", 129, 117, 24)
    for x in (92, 113, 134, 155):
        p.forme(f"M{x} 146 L{x + 14} 146 L{x + 14} 164 L{x} 164 Z", CREME, 0.7)


@dessin
def guignolet(p):
    p.forme("M110 40 L146 40 L144 74 C144 92 176 98 176 126 L174 222 C174 232 168 238 158 238 L98 238 C88 238 82 232 82 222 L80 126 C80 98 112 92 112 74 Z", 0x7B1E33, ombre=0.12)
    p.forme("M112 20 L144 20 L146 44 L110 44 Z", 0xC9A06A, 0.9, ombre=0.2)
    p.lavis("M92 122 C96 110 104 106 112 104 L108 220 L94 220 Z", 0xC05068, 130)
    p.forme("M84 138 L174 134 L174 200 L84 204 Z", CREME, 0.8)
    p.encre("M128 152 C124 164 116 170 112 178 M128 152 C136 162 144 166 146 174", 1.0, c=VERT)
    p.forme(cercle(110, 184, 11), ROUGE, 0.8)
    p.forme(cercle(148, 180, 11), ROUGE, 0.8)
    ecrit(p, "chut", 128, 214, 20, CREME)


@dessin
def bouquet(p):
    for d in ("M128 150 L84 70", "M128 150 L112 48", "M128 150 L150 46", "M128 150 L184 72", "M128 150 L128 80"):
        p.encre(d, 1.4, c=VERT)
    for x, y, r, c, m in ((82, 74, 26, ROSE, OR), (112, 46, 24, 0xF5CC3A, BRUN), (152, 44, 25, BLANC, OR), (186, 76, 26, AZUR, OR), (132, 86, 30, ROUGE, OR)):
        for k in range(6):
            g = k * math.tau / 6 + x
            p.forme(cercle(x + r * 0.6 * math.cos(g), y + r * 0.6 * math.sin(g), r * 0.5, r * 0.42, math.degrees(g)), c, 0.6)
        p.forme(cercle(x, y, r * 0.34), m, 0.6)
    p.forme("M70 118 C96 132 160 132 188 114 L148 226 C140 234 118 234 110 226 Z", 0xE9D6B4, ombre=0.14)
    p.encre("M96 126 L122 220 M162 122 L136 222", 0.6, a=150)
    p.forme("M108 184 C92 170 86 196 108 192 L148 190 C170 200 166 172 148 182 Z", ROUGE, 0.9)


@dessin
def ticket(p):
    tourne(p, -12)
    pts = [(38, 78), (218, 78)] + [(218 - (6 if k % 2 else 0), 78 + 100 * k / 8) for k in range(1, 8)] + [(218, 178), (38, 178)] + [(38 + (6 if k % 2 else 0), 178 - 100 * k / 8) for k in range(1, 8)]
    p.forme(polygone(pts), 0xF2D9A0, ombre=0.05)
    p.lavis("M46 90 L210 90 L210 116 L46 116 Z", 0x5A3F86)
    ecrit(p, "CAHOT", 128, 103, 24, CREME)
    p.encre("M56 134 L140 134 M56 148 L126 148 M56 162 L136 162", 0.8, a=170)
    p.forme(cercle(186, 146, 14), CREME, 0.9)
    p.encre(cercle(186, 146, 20), 0.5, pointille=[3, 5])
    p.c.restore()


# --- Les armes ------------------------------------------------------------------------------------------------

@dessin
def epee(p):
    tourne(p, 45)
    p.forme("M118 -18 L128 -38 L138 -18 L138 168 L118 168 Z", 0xDDE3EA, ombre=0.0)
    p.lavis("M128 -36 L138 -18 L138 168 L128 168 Z", 0xAEB8C4)
    p.encre("M118 -18 L128 -38 L138 -18 L138 168 L118 168 Z M128 -20 L128 160", 0.8)
    p.forme("M84 166 C100 160 156 160 172 166 L176 180 C156 176 100 176 80 180 Z", OR, 0.9, ombre=0.2)
    p.forme("M120 180 L136 180 L136 232 L120 232 Z", 0x6B2E2A, 0.9)
    for y in (190, 202, 214, 226):
        p.encre(f"M120 {y} L136 {y - 5}", 0.6)
    p.forme(polygone([(128 + 20 * math.cos(math.radians(60 * k - 90)), 250 + 20 * math.sin(math.radians(60 * k - 90))) for k in range(6)]), 0x7A3FA0, 0.9)
    p.encre("M128 238 L139 257 L117 257 Z", 0.5, c=CREME)
    p.c.restore()


@dessin
def katana(p):
    tourne(p, 42)
    p.forme("M112 -30 C126 30 130 90 124 170 L138 170 C146 90 140 26 112 -30 Z", 0xE3E8ED, 0.9)
    p.encre("M118 -8 C130 50 134 110 130 170", 0.5, a=150)
    p.forme(cercle(131, 176, 24, 8), OR, 0.9)
    p.forme("M122 182 L140 182 L136 256 L118 254 Z", 0x2E2430, 0.9)
    for k in range(5):
        y = 190 + k * 13
        p.forme(f"M{121 - k * 0.7} {y} L130 {y + 6} L{139 - k * 0.7} {y} L130 {y - 6} Z", CREME, 0.5)
    p.c.restore()
    # Le petit chat, pendu à la garde. Il n'est pas affûté non plus.
    p.encre("M96 172 C100 190 112 196 122 198", 0.8, c=ROUGE)
    p.forme("M112 200 L116 186 L126 194 L138 194 L148 186 L152 200 C158 222 146 234 132 234 C118 234 106 222 112 200 Z", BLANC, 0.9, ombre=0.08)
    p.point(124, 212, 3)
    p.point(140, 212, 3)
    p.encre("M128 220 Q132 224 136 220", 0.6)
    p.forme(cercle(132, 236, 7), OR, 0.6)


# --- À porter -------------------------------------------------------------------------------------------------

@dessin
def parapluie(p):
    tourne(p, 14)
    p.encre("M128 40 L128 206 C128 236 92 236 92 208", 3.4, c=BRUN)
    p.forme("M20 130 C28 66 76 40 128 40 C180 40 228 66 236 130 C224 114 206 112 194 126 C184 110 162 108 150 124 C142 112 114 112 106 124 C94 108 72 110 62 126 C50 112 32 114 20 130 Z", AZUR, ombre=0.12)
    p.encre("M62 126 C66 92 90 60 128 40 C166 60 190 92 194 126 M106 124 C106 96 114 66 128 40 C142 66 150 96 150 124", 0.8)
    for x, y in ((84, 88), (172, 88), (128, 96)):
        p.lys(x, y, 24, OR, 0)
    p.encre("M128 40 L128 26", 1.8)
    p.c.restore()


@dessin
def lunettes(p):
    p.encre("M34 104 C22 96 14 102 12 118 M222 104 C234 96 242 102 244 118", 2.0, c=NOIR)
    for x in (78, 178):
        p.forme(f"M{x - 48} 100 C{x - 20} 88 {x + 20} 88 {x + 48} 100 C{x + 50} 140 {x + 30} 168 {x} 168 C{x - 30} 168 {x - 50} 140 {x - 48} 100 Z", 0x2B2440, 1.3)
        p.lavis(f"M{x - 34} 106 L{x - 8} 104 L{x - 28} 142 C{x - 36} 130 {x - 38} 118 {x - 34} 106 Z", 0x8E7FB8, 190)
        p.lavis(f"M{x + 6} 103 L{x + 16} 103 L{x - 8} 156 L{x - 14} 152 Z", 0x8E7FB8, 150)
    p.encre("M124 104 Q128 94 132 104", 2.0, c=NOIR)


@dessin
def moustache(p):
    p.forme("M128 104 C112 84 80 86 66 110 C52 134 34 138 16 118 C14 162 46 186 82 174 C108 166 122 146 128 130 C134 146 148 166 174 174 C210 186 242 162 240 118 C222 138 204 134 190 110 C176 86 144 84 128 104 Z", 0x5A3420, 1.2, ombre=0.10)
    for d in ("M118 112 C100 122 84 146 58 158", "M106 104 C88 116 72 138 44 148", "M138 112 C156 122 172 146 198 158", "M150 104 C168 116 184 138 212 148"):
        p.encre(d, 0.6, c=0xA8744C)
    p.encre("M96 206 L160 206", 1.0, pointille=[6, 8])
    ecrit(p, "de secours", 128, 226, 20)


@dessin
def nez_rouge(p):
    p.encre("M52 128 C8 90 20 40 96 26 M204 128 C248 90 236 40 160 26", 1.2, c=0x6B5A52)
    p.forme(cercle(128, 142, 78), 0xD8342A, 1.2, ombre=0.12)
    p.lavis(cercle(98, 108, 20, 13, -38), 0xFFC2B4, 230)
    p.lavis(cercle(80, 136, 6, 9), 0xFFC2B4, 170)


@dessin
def casquette(p):
    p.forme("M44 156 C38 92 78 56 130 56 C182 56 214 92 212 150 C160 134 96 138 44 156 Z", 0x3F4F86, ombre=0.12)
    p.encre("M130 58 C120 86 116 112 116 142 M130 58 C150 82 160 110 162 140", 0.7, a=170)
    p.forme(cercle(130, 54, 9, 6), OR, 0.8)
    p.forme("M44 156 C96 138 160 134 212 150 C236 158 246 178 238 190 C180 166 104 168 60 188 C44 186 38 170 44 156 Z", OR, ombre=0.14)
    p.forme(cercle(134, 108, 25), CREME, 0.8)
    p.lys(134, 108, 36, BORDEAUX, 0)


@dessin
def couronne_galette(p):
    p.forme("M34 186 L28 88 L62 126 L80 66 L108 118 L128 48 L148 118 L176 66 L194 126 L228 88 L222 186 Z", 0xF0C445, ombre=0.08)
    p.forme("M34 172 L222 172 L222 204 L34 204 Z", 0xD8A02E, 0.9)
    p.forme("M196 168 L236 162 L236 210 L200 212 Z", 0xF7DE8C, 0.8)
    for x in (60, 94, 128, 162):
        p.lavis(polygone([(x, 178), (x + 10, 188), (x, 198), (x - 10, 188)]), ROUGE)
    p.encre("M76 146 L88 158 M120 136 L136 148 M166 146 L178 158", 0.8, c=BLANC)
    p.forme(cercle(74, 232, 14, 11), CREME, 0.8)
    p.point(70, 230, 2)
    p.point(78, 230, 2)
    p.encre("M71 236 Q74 238 77 236", 0.5)


@dessin
def couronne_fleurs(p):
    p.encre(cercle(128, 140, 92, 52), 3.0, c=VERT)
    for k in range(14):
        g = k * math.tau / 14
        x, y = 128 + 92 * math.cos(g), 140 + 52 * math.sin(g)
        p.forme(f"M{x:.0f} {y:.0f} Q{x + 16 * math.cos(g + 0.9):.0f} {y + 16 * math.sin(g + 0.9):.0f} {x + 26 * math.cos(g + 0.5):.0f} {y + 26 * math.sin(g + 0.5):.0f} Q{x + 10 * math.cos(g):.0f} {y + 10 * math.sin(g):.0f} {x:.0f} {y:.0f} Z", VERT, 0.6)
    for k in range(9):
        g = k * math.tau / 9 + 0.2
        x, y, c = 128 + 92 * math.cos(g), 140 + 52 * math.sin(g), (ROSE, 0xF5CC3A, BLANC, AZUR, ROUGE)[k % 5]
        for j in range(5):
            h = j * math.tau / 5 + g
            p.forme(cercle(x + 12 * math.cos(h), y + 12 * math.sin(h), 10, 8, math.degrees(h)), c, 0.6)
        p.forme(cercle(x, y, 7), OR, 0.6)


@dessin
def echarpe(p):
    p.forme("M56 92 C60 60 100 50 130 50 C166 50 200 62 202 94 C200 122 160 132 128 132 C92 132 56 122 56 92 Z", 0x2B2A30, ombre=0.1)
    p.forme("M88 92 C92 78 112 74 130 74 C150 74 168 80 170 94 C166 104 146 108 128 108 C108 108 90 104 88 92 Z", 0x6B5A52, 0.8)
    for d in ("M70 70 L82 66 L98 84 L90 92 Z", "M112 51 L128 50 L128 74 L116 76 Z", "M160 54 L176 60 L160 80 L148 76 Z", "M196 78 L202 94 L170 98 L166 88 Z", "M60 108 L74 118 L98 100 L90 96 Z", "M112 131 L130 132 L130 108 L116 108 Z", "M166 126 L182 118 L160 104 L150 106 Z"):
        p.lavis(d, CREME)
    p.forme("M140 114 L192 106 L212 226 L160 234 Z", 0x2B2A30, ombre=0.08)
    for k in range(4):
        y = 124 + 26 * k
        d = 4.35 * k
        p.lavis(polygone([(141.6 + d, y), (193.6 + d, y - 8), (195.8 + d, y + 5), (143.8 + d, y + 13)]), CREME)
    p.encre("M140 114 L192 106 L212 226 L160 234 Z")
    for k in range(6):
        x = 163 + k * 9
        p.encre(f"M{x} {233 - k * 1.4:.0f} L{x + 3} {250 - k * 1.4:.0f}", 1.1)


@dessin
def pancarte(p):
    p.encre("M70 96 C76 34 180 34 186 96", 1.6, c=BRUN)
    p.forme("M34 92 L222 86 L226 210 L38 216 Z", 0xD9B27C, ombre=0.08)
    for d in ("M50 112 C90 106 120 116 160 108", "M60 200 C100 194 150 204 200 196"):
        p.encre(d, 0.5, a=110)
    ecrit(p, "ROI", 130, 128, 50, BORDEAUX, -2)
    ecrit(p, "disponible", 131, 172, 25, ENCRE, -2)
    p.encre("M66 196 L196 190", 0.8, c=BORDEAUX)
    for x, y in ((70, 98), (186, 94)):
        p.point(x, y, 5, NOIR)


@dessin
def cabas(p):
    p.encre("M84 100 C82 30 172 30 170 98", 2.2, c=BRUN)
    # Les poireaux dépassent : c'est la loi.
    for x, a in ((96, -10), (120, 2), (146, 12)):
        tourne(p, a, x, 110)
        p.forme(f"M{x - 7} 112 L{x - 6} 62 L{x + 6} 62 L{x + 7} 112 Z", 0xE9F0D0, 0.8)
        p.forme(f"M{x - 6} 64 C{x - 22} 44 {x - 20} 26 {x - 12} 16 C{x - 6} 30 {x - 2} 26 {x} 10 C{x + 4} 26 {x + 8} 30 {x + 16} 18 C{x + 20} 34 {x + 16} 50 {x + 6} 64 Z", VERT, 0.8)
        p.c.restore()
    p.forme("M48 98 L208 98 L194 226 L62 226 Z", CREME, ombre=0.0)
    p.c.save()
    p.c.clipPath(trace("M48 98 L208 98 L194 226 L62 226 Z"), True)
    for k in range(6):
        p.lavis(polygone([(44 + k * 32, 90), (58 + k * 32, 90), (58 + k * 32, 230), (44 + k * 32, 230)]), ROUGE, 120)
        p.lavis(polygone([(40, 104 + k * 28), (216, 104 + k * 28), (216, 116 + k * 28), (40, 116 + k * 28)]), AZUR, 110)
    p.c.restore()
    p.forme("M44 92 L212 92 L210 110 L46 110 Z", BRUN, 0.9, ombre=0.2)
    p.encre("M48 98 L208 98 L194 226 L62 226 Z")


@dessin
def bouee(p):
    p.forme(cercle(122, 178, 104, 48), 0xF5CC3A, ombre=0.10)
    p.forme(cercle(122, 166, 58, 20), 0xB98A22, 0.9)
    p.lavis("M66 172 C80 186 164 186 178 172 C170 184 150 188 122 188 C94 188 74 184 66 172 Z", 0xE5B62E)
    p.forme("M160 150 C150 120 146 96 158 74 C170 54 204 52 216 76 C226 98 214 116 208 132 C204 148 200 160 196 168 Z", 0xF5CC3A, ombre=0.1)
    p.forme("M212 82 C230 78 246 84 250 94 C238 104 222 104 212 100 Z", 0xE8782C, 0.9)
    p.oeil(196, 80, 10, (0.5, 0.1), 0.35)
    p.forme("M20 150 C6 136 6 120 16 112 C28 124 40 132 44 146 Z", 0xF5CC3A, 0.9)
    p.encre("M40 198 C60 214 90 220 118 222", 1.0, c=0xFCE9A0)


# --- Les présents des amis du roi ---------------------------------------------------------------------------------

@dessin
def panier_dimanche(p):
    """Le panier de Raymonde : une bouteille, un pain, du raisin, et le torchon des grands jours."""
    p.encre("M52 128 C44 20 212 20 204 128", 3.4, c=BRUN)
    p.encre("M52 128 C44 20 212 20 204 128", 0.7, c=0xC98A45)
    p.forme("M88 138 L88 88 C88 80 96 78 96 68 L96 46 L112 46 L112 68 C112 78 120 80 120 88 L120 138 Z", 0x54653A, 0.9, ombre=0.14)
    p.forme("M94 44 L114 44 L114 54 L94 54 Z", BORDEAUX, 0.7)
    p.forme("M130 142 C126 110 150 70 172 62 C186 60 190 74 184 88 L166 142 Z", CROUTE, 0.9, ombre=0.1)
    for y in (84, 104, 124):
        p.encre(f"M{186 - (y - 74) * 0.44:.0f} {y - 4} L{160 - (y - 84) * 0.36:.0f} {y + 8}", 0.7, c=MIE)
    for x, y in ((62, 118), (76, 112), (70, 128), (84, 126), (58, 132), (78, 138)):
        p.forme(cercle(x, y, 9), 0x6B4A86, 0.6)
    p.forme("M30 134 L226 134 C222 190 206 222 188 230 L68 230 C50 222 34 190 30 134 Z", 0xC9964F, ombre=0.12)
    for k in range(4):
        y = 156 + k * 19
        r = 96 - k * k * 2.2 - k * 3
        p.encre(f"M{128 - r:.0f} {y} Q128 {y + 10} {128 + r:.0f} {y}", 0.8, c=BRUN)
    for k in range(9):
        x = 48 + k * 20
        p.encre(f"M{x} 138 L{128 + (x - 128) * 0.74:.0f} 228", 0.6, c=BRUN, a=170)
    p.forme("M26 130 C60 120 90 140 128 130 C166 120 196 140 230 130 C232 148 214 168 196 160 C180 152 160 176 140 162 C120 150 100 172 84 160 C66 150 40 168 26 130 Z", CREME, 0.9)
    for d in ("M44 138 L60 154", "M76 138 L96 156", "M112 138 L134 158", "M150 134 L172 160", "M184 138 L206 156", "M58 138 L46 150", "M100 140 L84 156", "M138 136 L118 154", "M176 136 L156 162", "M214 138 L194 156"):
        p.encre(d, 0.9, c=ROUGE, a=150)


@dessin
def casquette_second(p):
    """Celle du père d'Hector, qui ne l'avait jamais donnée."""
    p.forme("M34 116 C30 72 76 48 130 48 C186 48 228 74 222 118 C202 134 56 134 34 116 Z", 0xF4EDDC, ombre=0.12)
    p.encre("M52 100 C80 84 104 82 118 86 M206 104 C190 90 172 86 156 88", 0.6, a=120)
    p.forme("M54 118 C96 132 164 132 204 120 L208 160 C166 174 92 174 50 158 Z", 0x2E3E6E, ombre=0.1)
    p.encre("M52 146 C94 160 166 160 208 148", 1.4, c=OR)
    p.encre("M52 154 C94 168 166 168 208 156", 0.9, c=OR)
    p.forme("M50 160 C94 176 166 176 208 160 C222 172 222 190 210 198 C164 186 92 186 48 198 C36 188 38 170 50 160 Z", 0x26252B, 0.9, ombre=0.2)
    p.encre("M66 180 C102 172 156 172 192 180", 0.9, c=0x8C8A9C)
    # L'ancre, un peu de travers : elle a traîné.
    tourne(p, -7, 128, 110)
    p.encre(cercle(128, 86, 8), 1.4, c=OR)
    p.encre("M128 94 L128 142 M112 104 L144 104 M102 124 C106 146 150 146 154 124", 2.0, c=OR)
    p.c.restore()


@dessin
def sifflet_pigeons(p):
    p.encre("M176 100 C220 60 240 110 214 150 C196 180 226 206 240 190", 1.6, c=BORDEAUX)
    p.forme("M32 92 L148 92 C186 92 204 116 204 142 C204 176 178 200 146 200 C114 200 94 178 94 148 L94 132 L32 132 Z", 0xD9B27C, ombre=0.12)
    p.forme(cercle(148, 146, 26), 0xB98E58, 0.8)
    p.forme(cercle(150, 150, 14), 0x7A4A28, 0.7)
    p.forme("M100 92 L128 92 L118 112 L100 112 Z", BRUN, 0.7)
    p.encre("M42 112 L86 112", 0.7, c=BRUN, a=150)
    # Le son qui en sort : une plume.
    tourne(p, -34, 74, 50)
    p.forme("M20 52 C40 26 96 24 124 48 C96 70 44 74 20 52 Z", 0xA9A7BE, 0.8)
    p.encre("M12 53 L116 48 M44 50 L56 36 M60 50 L74 33 M76 50 L92 34 M52 51 L64 65 M70 50 L84 64", 0.6)
    p.c.restore()


@dessin
def manteau_paix(p):
    """La gauche est de Paulette, la droite de Ginette, et quatre minutes les séparent."""
    p.forme("M128 46 C110 52 98 50 88 40 C64 56 40 108 26 196 C58 214 96 220 128 216 Z", 0x7A5AA8, ombre=0.0)
    p.forme("M128 46 C146 52 158 50 168 40 C192 56 216 108 230 186 C198 204 160 210 128 206 Z", 0x5E9A5A, ombre=0.12)
    for d in ("M88 74 C74 116 66 160 62 206", "M108 80 C102 124 98 170 98 214"):
        p.encre(d, 0.8, c=0x4B3478)
    for d in ("M168 74 C182 112 190 152 194 196", "M148 80 C154 122 158 166 158 206"):
        p.encre(d, 0.8, c=0x36683A)
    p.encre("M128 50 L128 214", 1.6, c=OR, pointille=(9, 7))
    p.forme("M88 40 C104 54 152 54 168 40 C176 52 170 70 156 74 C138 80 118 80 100 74 C86 70 80 52 88 40 Z", 0xF4EDDC, 0.9)
    p.encre("M96 56 Q128 70 160 56", 0.6, a=130)
    p.forme(cercle(128, 78, 12), OR, 0.9)
    p.point(124, 76, 2)
    p.point(132, 76, 2)
    p.point(124, 82, 2)
    p.point(132, 82, 2)
    # L'aiguille y est encore.
    p.encre("M178 128 L212 96", 1.2, c=0x8C8A9C)
    p.encre("M212 96 C232 84 226 60 244 64", 0.7, c=ROUGE)


@dessin
def poeme(p):
    tourne(p, -5)
    p.forme("M56 22 L200 22 L200 236 L56 236 Z", 0xFBF1F4, ombre=0.06)
    for k, l in enumerate((104, 82, 116, 60, 0, 96, 112, 74)):
        if l:
            p.encre(f"M72 {56 + k * 19} L{72 + l} {56 + k * 19}", 0.9, c=0x5B4A72, a=210)
    p.forme("M150 212 C122 194 128 172 142 172 C148 172 150 178 150 180 C150 178 152 172 158 172 C172 172 178 194 150 212 Z", 0xD87A96, 0.8)
    p.encre("M84 214 C96 200 100 222 112 208 C118 202 122 212 126 210", 0.8, c=BORDEAUX)
    # Le coin plié : on l'a déjà relu.
    p.forme("M200 22 L200 52 L170 22 Z", 0xE3CBD6, 0.8)
    p.c.restore()


@dessin
def diplome(p):
    """Recalé à soi-même, avec félicitations."""
    p.forme("M30 62 L226 50 L232 190 L36 202 Z", 0xF3E4BE, ombre=0.06)
    p.encre("M44 76 L214 66 L218 176 L50 188 Z", 0.6, c=OR)
    ecrit(p, "RECALÉ", 130, 104, 34, ROUGE, -3.5)
    p.encre("M76 130 L188 123 M88 146 L178 140", 0.9, a=170)
    for s in (-1, 1):
        p.forme(f"M{128 + s * 10} 176 L{128 + s * 34} 246 L{128 + s * 18} 238 L{128 + s * 4} 246 Z", BORDEAUX, 0.8)
    for k in range(12):
        g = k * math.tau / 12
        p.forme(cercle(128 + 25 * math.cos(g), 178 + 25 * math.sin(g), 8), OR, 0.5)
    p.forme(cercle(128, 178, 25), 0xE8B83A, 0.9)
    p.encre("M116 178 L126 188 L142 168", 1.5, c=BORDEAUX)


@dessin
def triangle(p):
    p.encre("M128 10 C122 24 136 28 128 42", 1.0, c=ROUGE)
    p.encre("M104 206 L38 206 L128 48 L206 186", 4.2)
    p.encre("M104 206 L38 206 L128 48 L206 186", 2.6, c=0xC9CDDE)
    p.encre("M58 196 L126 78", 0.7, c=BLANC)
    tourne(p, 38, 190, 214)
    p.forme("M106 208 L236 208 L236 218 L106 218 Z", 0xC9CDDE, 0.9)
    p.forme("M208 202 L246 202 L246 224 L208 224 Z", BRUN, 0.8)
    p.c.restore()
    for d in ("M20 96 L44 108", "M34 56 L56 76", "M218 60 L200 80", "M236 102 L212 112"):
        p.encre(d, 1.4, c=OR)


@dessin
def de_bleu(p):
    a = [(128 + 104 * math.cos(math.radians(60 * k - 90)), 128 + 104 * math.sin(math.radians(60 * k - 90))) for k in range(6)]
    t = [(128, 66), (184, 160), (72, 160)]
    p.forme(polygone(a), 0x3A6FB0, 1.2)
    for tri, c in (([a[0], t[0], a[1]], 0x8FC0EA), ([a[1], t[0], t[1]], 0x5F9AD4), ([a[1], t[1], a[2]], 0x3F78BC), ([a[2], t[1], a[3]], 0x2C5C9A), ([t[1], a[3], t[2]], 0x3F78BC),
                   ([a[3], t[2], a[4]], 0x3468A8), ([a[4], t[2], a[5]], 0x5F9AD4), ([t[2], a[5], t[0]], 0x7DB2E2), ([a[5], t[0], a[0]], 0xA6D0F2)):
        p.forme(polygone(tri), c, 0.8)
    p.forme(polygone(t), 0xBFE0F8, 1.0)
    ecrit(p, "20", 128, 132, 46, 0x1F3F78)
    eclat(p, 86, 62, 15)
    eclat(p, 196, 116, 9)


@dessin
def invitation(p):
    """Un carton, une ficelle, et une porte qui s'ouvre."""
    tourne(p, -6)
    p.forme("M22 66 L234 66 L234 204 L22 204 Z", 0xFBF3DC, ombre=0.06)
    p.encre("M34 78 L222 78 L222 192 L34 192 Z", 0.6, c=OR)
    p.forme("M56 186 L56 118 C56 86 108 86 108 118 L108 186 Z", 0x7D2533, 0.9)
    p.forme("M62 186 L62 118 C62 94 94 96 96 122 L96 196 Z", 0xB0505C, 0.8)
    p.point(90, 150, 4, OR)
    p.encre("M126 106 L206 106 M126 126 L196 126 M126 146 L208 146", 1.1, a=190)
    p.forme("M166 186 C146 174 150 160 159 160 C163 160 166 164 166 166 C166 164 169 160 173 160 C182 160 186 174 166 186 Z", 0xD87A96, 0.7)
    p.c.restore()


@dessin
def maison_amie(p):
    """Une porte qui reste ouverte."""
    p.forme("M20 118 L128 28 L236 118 L214 118 L214 226 L42 226 L42 118 Z", CREME, ombre=0.08)
    p.forme("M14 122 L128 26 L242 122 L226 134 L128 52 L30 134 Z", 0x54596E, 1.0, ombre=0.1)
    p.forme("M88 226 L88 158 C88 128 168 128 168 158 L168 226 Z", 0xF7DE8C, 0.9)
    p.forme("M88 226 L88 158 C88 138 116 132 128 134 L118 240 Z", 0x7D2533, 0.9)
    p.point(112, 188, 4, OR)
    p.forme("M128 108 C108 94 112 78 121 78 C125 78 128 82 128 84 C128 82 131 78 135 78 C144 78 148 94 128 108 Z", 0xD87A96, 0.8)


# --- Les objets de l'histoire ---------------------------------------------------------------------------------

def _roi(p, x, y, e):
    """La tête du roi, de face, haute de cent fois `e`."""
    p.c.save()
    p.c.translate(x, y)
    p.c.scale(e, e)
    p.forme("M-36 -6 C-46 20 -42 44 -28 50 L28 50 C42 44 46 20 36 -6 Z", 0x6B4A32, 1.0)
    p.forme("M-25 -10 C-28 24 -14 46 0 46 C14 46 28 24 25 -10 Z", CHAIR, 0.9)
    p.forme("M-34 -4 L-40 -44 L-20 -24 L0 -52 L20 -24 L40 -44 L34 -4 Z", OR, 1.0, ombre=0.1)
    p.point(-10, 10, 3)
    p.point(10, 10, 3)
    p.encre("M-2 12 L-5 24 L2 25 M-9 34 Q0 38 9 34", 0.8)
    p.c.restore()


@dessin
def roi(p):
    _roi(p, 128, 132, 2.05)


@dessin
def depliant(p):
    p.forme("M30 60 L96 44 L96 208 L30 224 Z", CREME, ombre=0.06)
    p.forme("M96 44 L160 62 L160 226 L96 208 Z", 0xBFD9E8, 0.95, ombre=0.0)
    p.forme("M160 62 L226 46 L226 210 L160 226 Z", CREME, ombre=0.10)
    _roi(p, 128, 122, 0.52)
    ecrit(p, "RENÉ", 128, 172, 20, BORDEAUX, 14)
    for y in (88, 104, 120, 152, 168, 184):
        p.encre(f"M40 {y} L86 {y - 11} M172 {y - 4} L216 {y - 15}", 0.7, a=150)


@dessin
def tampon_exception(p):
    p.forme("M106 62 C102 30 154 30 150 62 L146 112 L110 112 Z", BRUN, ombre=0.14)
    p.forme("M84 112 L172 112 L182 152 L74 152 Z", 0x6B3F2A, ombre=0.12)
    p.forme("M70 152 L186 152 L186 166 L70 166 Z", BORDEAUX, 0.9)
    tourne(p, -7, 128, 210)
    p.encre("M34 186 L222 186 L222 236 L34 236 Z", 1.4, c=ROUGE)
    ecrit(p, "EXCEPTION", 128, 211, 25.5, ROUGE)
    p.c.restore()


@dessin
def carte_identite(p):
    p.forme("M20 66 C20 58 26 52 34 52 L222 52 C230 52 236 58 236 66 L236 192 C236 200 230 206 222 206 L34 206 C26 206 20 200 20 192 Z", 0xDCE8EE, ombre=0.05)
    p.lavis("M22 66 C22 58 28 54 34 54 L222 54 C228 54 234 58 234 66 L234 82 L22 82 Z", AZUR)
    ecrit(p, "IDENTITÉ TEMPORAIRE", 128, 68, 15, CREME)
    p.forme("M36 96 L106 96 L106 184 L36 184 Z", CREME, 0.8)
    _roi(p, 71, 142, 0.72)
    ecrit(p, "RENÉ Ier", 168, 106, 21, BORDEAUX)
    for y, l in ((128, 100), (144, 86), (160, 96)):
        p.encre(f"M120 {y} L{120 + l} {y}", 0.8, a=160)
    ecrit(p, "compliqué", 168, 184, 18, ROUGE, -5)


@dessin
def croissant(p):
    vapeur(p, 128, 62)
    p.c.save()
    p.c.translate(14, 40)
    p.c.scale(0.89, 0.89)
    croissant_beurre(p)
    p.c.restore()


@dessin
def plume_pixel(p):
    p.encre("M44 226 C84 170 130 110 206 34", 1.8, c=0x6B5A52)
    p.forme("M206 34 C150 34 82 86 66 178 C74 184 84 184 92 178 L102 162 L108 172 C160 160 210 100 206 34 Z", 0x9DABC4, ombre=0.10)
    for d in ("M88 150 C106 140 120 128 130 114", "M112 122 C132 114 148 98 158 82", "M140 92 C156 86 170 74 180 60", "M82 166 C90 158 96 150 100 140"):
        p.encre(d, 0.6, a=170)
    p.encre("M44 226 C84 170 130 110 206 34", 1.0)
    p.forme(cercle(62, 202, 13, 9, -48), OR, 0.9)
    ecrit(p, "px", 62, 202, 10, ENCRE, -48)


@dessin
def micro(p):
    p.encre("M130 170 C140 230 70 240 66 196 C64 170 34 178 30 214", 1.5, c=NOIR)
    p.forme("M108 118 L152 118 L146 176 L114 176 Z", 0x3C4457, ombre=0.14)
    p.forme(cercle(130, 88, 42, 44), 0x55607A, ombre=0.14)
    p.c.save()
    p.c.clipPath(cercle(130, 88, 42, 44), True)
    for k in range(-6, 7):
        p.encre(f"M{130 + k * 14 - 50} 38 L{130 + k * 14 + 50} 138 M{130 + k * 14 + 50} 38 L{130 + k * 14 - 50} 138", 0.45, a=170)
    p.c.restore()
    p.forme("M96 128 L164 124 L166 140 L98 144 Z", 0xE85AA8, 0.9)
    p.encre("M184 56 C200 70 200 104 186 120 M202 42 C226 64 226 112 204 134", 1.3, c=0xE85AA8)


@dessin
def brouillon_clovis(p):
    p.forme("M50 34 L190 26 L212 48 L216 222 L58 232 Z", CREME, ombre=0.05)
    p.forme("M190 26 L192 50 L212 48 Z", 0xE4D2A8, 0.8)
    ecrit(p, "CONTRAT", 122, 60, 22, 0xE85AA8, -3)
    for y, l in ((88, 126), (104, 112), (120, 130), (152, 90), (168, 124)):
        p.encre(f"M70 {y} L{70 + l} {y - 5}", 0.8, a=170)
    p.encre("M66 108 L196 114 M72 94 L190 126", 1.3, c=ROUGE)
    ecrit(p, "12", 82, 139, 18, ROUGE)
    p.encre(cercle(164, 184, 28, 26), 1.8, c=0x9A6A3C, a=130)
    p.encre("M76 200 C88 184 96 214 106 198 C114 186 118 210 134 194", 1.1, c=AZUR)


@dessin
def invitation_theatre(p):
    p.forme("M22 72 L234 72 L234 208 L22 208 Z", 0xF7ECD2, ombre=0.05)
    p.encre("M22 208 L102 140 M234 208 L154 140", 0.8)
    p.forme("M22 72 L128 156 L234 72 Z", 0xEBD9B0, 1.0)
    p.forme(cercle(128, 146, 30), BORDEAUX, 1.0, ombre=0.14)
    p.forme("M112 136 C122 132 134 132 144 136 C146 152 138 162 128 164 C118 162 110 152 112 136 Z", OR, 0.7)
    p.encre("M118 142 L124 142 M132 142 L138 142 M121 152 Q128 158 135 152", 0.7)


@dessin
def journal(p):
    p.forme("M48 34 L196 34 C204 34 208 38 208 46 L208 218 L58 218 C50 218 44 212 44 204 L44 40 Z", BORDEAUX, ombre=0.07)
    p.forme("M58 218 L208 218 L208 234 L58 234 C40 234 40 218 58 218 Z", CREME, 0.8)
    p.encre("M60 34 L60 216", 0.8, a=170)
    p.encre("M74 50 L194 50 L194 202 L74 202 Z", 0.8, c=OR)
    p.c.save()
    p.c.translate(134, 96)
    p.c.scale(0.36, 0.36)
    p.c.translate(-128, -128)
    p.forme("M40 190 L26 84 L78 128 L128 60 L178 128 L230 84 L216 190 Z", OR, 2.0)
    p.c.restore()
    ecrit(p, "Les", 134, 142, 17, OR)
    ecrit(p, "EMMERDES", 134, 162, 15, OR)
    ecrit(p, "Royales", 134, 183, 18, OR)
    p.forme("M168 34 L186 34 L186 92 L177 80 L168 92 Z", AZUR, 0.8)


# --- Les sceaux -----------------------------------------------------------------------------------------------

def _sceau(p, c, clair):
    p.forme("M92 160 L70 244 L96 230 L112 250 L126 176 Z", clair, 0.9, ombre=0.12)
    p.forme("M164 160 L186 244 L160 230 L144 250 L130 176 Z", clair, 0.9, ombre=0.12)
    bord = []
    for k in range(48):
        a = k * math.tau / 48
        r = 90 + 7 * math.sin(k * 1.9) + 4 * math.sin(k * 3.7)
        bord.append((128 + r * math.cos(a), 108 + r * math.sin(a)))
    p.forme(polygone(bord), c, 1.1, ombre=0.09)
    p.encre(cercle(128, 108, 66), 1.0, a=200)
    p.encre("M70 78 C80 52 104 36 128 32", 1.4, c=BLANC, a=130)


@dessin
def sceau_identite(p):
    _sceau(p, ROUGE, 0xD98A7A)
    for r in (10, 20, 30, 40, 50):
        p.encre(spirale(128, 112, r, r, 0.62, math.pi * 1.12 - r * 0.004), 1.0, c=CREME)
    p.encre("M128 112 L128 142 M108 118 C108 134 106 146 100 152 M148 118 C150 132 150 146 146 156", 1.0, c=CREME)


@dessin
def sceau_parole(p):
    _sceau(p, AZUR, 0x9FBBDD)
    p.forme("M88 82 C100 68 156 68 168 82 C180 98 176 124 164 132 C152 140 136 140 128 140 L106 158 L108 138 C96 136 88 132 84 124 C78 110 80 92 88 82 Z", CREME, 0.9)
    for x in (108, 128, 148):
        p.point(x, 108, 6)


@dessin
def sceau_memoire(p):
    _sceau(p, 0x6B4A93, 0xB6A0D0)
    # Un myosotis : en vieux français, « ne m'oubliez mie ».
    for k in range(5):
        g = k * math.tau / 5 - math.pi / 2
        p.forme(cercle(128 + 26 * math.cos(g), 110 + 26 * math.sin(g), 19, 16, math.degrees(g)), 0xBFD3F2, 0.9)
    p.forme(cercle(128, 110, 11), OR, 0.8)


@dessin
def sceau_rythme(p):
    _sceau(p, 0xD08A2C, 0xEDC88C)
    p.encre("M112 136 L112 74 L156 64 L156 126", 2.2, c=CREME)
    p.encre("M112 88 L156 78", 2.2, c=CREME)
    p.forme(cercle(102, 138, 14, 10, -20), CREME, 0.8)
    p.forme(cercle(146, 128, 14, 10, -20), CREME, 0.8)


@dessin
def sceau_libre_arbitre(p):
    _sceau(p, VERT, 0xBFD09C)
    p.encre("M128 150 L128 112 L96 76 M128 112 L160 76", 2.4, c=CREME)
    p.forme("M96 60 L80 84 L104 88 Z", CREME, 0.8)
    p.forme("M160 60 L152 88 L176 84 Z", CREME, 0.8)
    ecrit(p, "?", 128, 80, 34, CREME)


@dessin
def sceau_vide(p):
    bord = []
    for k in range(48):
        a = k * math.tau / 48
        r = 90 + 7 * math.sin(k * 1.9) + 4 * math.sin(k * 3.7)
        bord.append((128 + r * math.cos(a), 108 + r * math.sin(a)))
    p.lavis(polygone(bord), ENCRE, 26)
    p.encre(polygone(bord), 1.0, a=150, pointille=[9, 9])
    ecrit(p, "?", 128, 108, 80, 0x8A7A66)


# --- Les lieux de la carte ------------------------------------------------------------------------------------

@dessin
def tram(p):
    p.encre("M60 40 L196 40 M128 40 L104 62 L152 74", 1.3)
    p.forme("M66 74 C76 64 180 64 190 74 L202 176 C202 196 194 204 180 204 L76 204 C62 204 54 196 54 176 Z", CREME, ombre=0.08)
    p.forme("M78 88 L178 88 L184 140 L72 140 Z", 0x8FB8D8, 0.9)
    p.lavis("M84 94 L112 94 L98 134 L80 134 Z", BLANC, 120)
    for k, c in enumerate((ROUGE, 0xE8A02C, 0xF5CC3A, VERT, AZUR, 0x7A4FA0)):
        p.lavis(f"M{57 + k * 24} 150 L{81 + k * 24} 150 L{81 + k * 24} 164 L{57 + k * 24} 164 Z", c)
    p.encre("M56 150 L201 150 M55 164 L202 164", 0.7)
    for x in (80, 176):
        p.forme(cercle(x, 184, 10), 0xF7E08C, 0.8)
    p.encre("M36 224 L220 224 M50 212 L42 236 M206 212 L214 236", 1.3, a=190)


@dessin
def bus(p):
    p.forme("M42 60 C42 48 50 44 62 44 L194 44 C206 44 214 48 214 60 L218 196 L38 196 Z", 0x4F8F9A, ombre=0.08)
    p.forme("M60 84 L196 84 L200 140 L56 140 Z", 0xCFE6F2, 0.9)
    p.encre("M128 84 L128 140", 0.8)
    p.forme("M70 52 L186 52 L186 74 L70 74 Z", NOIR, 0.7)
    ecrit(p, "PEUT-ÊTRE", 128, 63, 15, 0xF7C85A)
    for x in (66, 190):
        p.forme(cercle(x, 164, 12), 0xF7E08C, 0.8)
        p.forme(f"M{x - 16} 196 L{x + 16} 196 L{x + 14} 222 L{x - 14} 222 Z", NOIR, 0.8)
    p.forme("M96 156 L160 156 L160 176 L96 176 Z", CREME, 0.7)


@dessin
def taxi(p):
    p.forme("M104 44 L152 44 L152 70 L104 70 Z", CREME, 0.9)
    ecrit(p, "TAXI", 128, 57, 16)
    p.forme("M64 122 L82 78 C86 70 92 68 100 68 L156 68 C164 68 170 70 174 78 L192 122 Z", 0xF0B62C, 1.0)
    p.forme("M78 118 L92 84 L164 84 L178 118 Z", 0xCFE6F2, 0.8)
    p.forme("M40 134 C42 122 56 120 70 120 L186 120 C200 120 214 122 216 134 L220 190 L36 190 Z", 0xF0B62C, ombre=0.1)
    for k in range(9):
        p.lavis(f"M{46 + k * 19} {158 if k % 2 else 148} L{65 + k * 19} {158 if k % 2 else 148} L{65 + k * 19} {168 if k % 2 else 158} L{46 + k * 19} {168 if k % 2 else 158} Z", NOIR)
    for x in (62, 194):
        p.forme(cercle(x, 138, 11), BLANC, 0.8)
        p.forme(f"M{x - 18} 190 L{x + 18} 190 L{x + 16} 216 L{x - 16} 216 Z", NOIR, 0.8)


@dessin
def gare(p):
    p.forme("M34 116 L222 116 L222 216 L34 216 Z", 0xEFE0BC, ombre=0.06)
    p.forme("M24 116 L128 84 L232 116 Z", 0x6D7C8E, 0.9)
    p.forme("M96 64 L160 64 L160 216 L96 216 Z", 0xF6EACB, 0.95)
    p.forme("M88 64 L128 30 L168 64 Z", 0x6D7C8E, 0.95)
    p.forme(cercle(128, 104, 27), CREME, 1.0)
    p.encre("M128 104 L128 86 M128 104 L142 112", 1.4)
    for x in (44, 70, 172, 198):
        p.forme(f"M{x} 216 L{x} 166 C{x} 152 {x + 16} 152 {x + 16} 166 L{x + 16} 216 Z", 0x7E95A8, 0.8)
    p.forme("M112 216 L112 172 C112 152 144 152 144 172 L144 216 Z", 0x5A4636, 0.9)


@dessin
def sommet(p):
    p.forme("M14 214 L92 84 L128 134 L160 96 L242 214 Z", 0x8E9A86, ombre=0.08)
    p.forme("M92 84 L66 128 L84 122 L96 136 L110 110 Z", BLANC, 0.8)
    p.forme("M160 96 L142 118 L156 124 L166 116 L176 120 Z", BLANC, 0.8)
    p.encre("M92 84 L92 22", 1.5, c=BRUN)
    p.forme("M92 24 L146 34 L92 56 Z", ROUGE, 0.9)
    p.encre("M40 214 L72 160 M200 214 L176 150 M120 214 L128 168", 0.7, a=140)


@dessin
def chateau(p):
    """Une tour du château : l'ardoise et le tuffeau, en bandes."""
    p.forme("M66 66 L190 66 L204 226 L52 226 Z", 0x5E5B66, ombre=0.0)
    p.c.save()
    p.c.clipPath(trace("M66 66 L190 66 L204 226 L52 226 Z"), True)
    for y in (92, 126, 160, 194):
        p.lavis(f"M40 {y} L216 {y} L216 {y + 14} L40 {y + 14} Z", 0xEFE0BC)
        p.encre(f"M40 {y} L216 {y} M40 {y + 14} L216 {y + 14}", 0.5)
    p.lavis("M160 60 L204 60 L214 230 L172 230 Z", ENCRE, 60)
    p.c.restore()
    p.encre("M66 66 L190 66 L204 226 L52 226 Z")
    p.forme("M56 66 L56 34 L78 34 L78 48 L100 48 L100 34 L122 34 L122 48 L134 48 L134 34 L156 34 L156 48 L178 48 L178 34 L200 34 L200 66 Z", 0xEFE0BC, 1.0, ombre=0.1)
    p.lavis("M122 110 L134 110 L134 146 L122 146 Z", NOIR)
    p.forme("M108 226 L108 196 C108 176 148 176 148 196 L148 226 Z", 0x3A2E2A, 0.9)


@dessin
def cathedrale(p):
    p.forme("M66 226 L66 96 L104 96 L104 226 Z", 0xEFE0BC, ombre=0.1)
    p.forme("M152 226 L152 96 L190 96 L190 226 Z", 0xEFE0BC, ombre=0.1)
    p.forme("M104 226 L104 116 L128 92 L152 116 L152 226 Z", 0xF6EACB, 0.95)
    p.forme("M62 96 L85 14 L108 96 Z", 0x6D7C8E, 1.0, ombre=0.14)
    p.forme("M148 96 L171 14 L194 96 Z", 0x6D7C8E, 1.0, ombre=0.14)
    p.forme(cercle(128, 136, 16), AZUR, 0.9)
    p.encre("M128 120 L128 152 M112 136 L144 136", 0.6, c=CREME)
    p.forme("M112 226 L112 186 L128 166 L144 186 L144 226 Z", 0x5A4636, 0.9)
    for x in (80, 166):
        p.lavis(f"M{x} 118 L{x + 10} 118 L{x + 10} 146 L{x} 146 Z", NOIR)


@dessin
def theatre(p):
    tourne(p, 10, 160, 140)
    p.forme("M112 92 C140 104 180 104 208 90 C216 140 204 194 166 206 C130 198 108 148 112 92 Z", 0x8FA7C4, ombre=0.1)
    p.encre("M130 130 C136 122 146 124 150 132 M174 130 C180 122 190 122 194 128 M140 180 C150 164 176 162 186 176", 1.4)
    p.c.restore()
    tourne(p, -10, 92, 110)
    p.forme("M40 62 C70 76 114 76 142 60 C150 112 136 168 96 182 C58 172 36 118 40 62 Z", 0xF5D88A, ombre=0.1)
    p.encre("M58 98 C64 90 76 90 82 100 M102 100 C108 90 120 90 126 98", 1.5)
    p.forme("M64 124 C78 134 108 134 122 122 C120 150 106 160 94 160 C80 160 68 148 64 124 Z", ROUGE, 1.0)
    p.c.restore()


@dessin
def guet(p):
    p.forme("M30 150 C60 132 196 132 226 150 C230 162 224 172 214 172 C170 160 86 160 42 172 C32 172 26 162 30 150 Z", ACIER, ombre=0.14)
    p.forme("M66 142 C64 86 92 54 128 54 C164 54 192 86 190 142 C150 132 106 132 66 142 Z", ACIER, ombre=0.1)
    p.encre("M128 54 L128 134", 0.8, a=170)
    p.lys(128, 102, 44, AZUR, 0.5)
    p.encre("M86 182 C96 200 116 206 132 208", 1.0, c=BRUN)
    p.forme("M124 196 L170 196 C188 196 194 210 186 222 C178 234 156 236 148 222 L148 212 L124 212 Z", OR, 0.9, ombre=0.12)
    p.point(168, 214, 6)
    p.encre("M204 196 L218 188 M206 208 L224 208 M204 220 L216 228", 1.1, c=ROUGE)


@dessin
def curiosite(p):
    p.encre("M166 166 L226 226", 4.6, c=BRUN)
    p.forme(cercle(108, 108, 78), 0xDCEBF0, 1.6)
    p.forme("M50 108 C74 70 142 70 166 108 C142 146 74 146 50 108 Z", BLANC, 1.0)
    p.forme(cercle(108, 108, 25), VERT, 0.9)
    p.point(108, 108, 12)
    p.point(101, 100, 5, BLANC)
    p.encre("M66 70 C76 58 88 52 100 50", 1.6, c=BLANC)


@dessin
def inconnu(p):
    p.forme("M58 46 C36 46 34 78 56 80 L56 200 C56 226 90 226 90 204 L202 204 L202 72 C202 54 190 46 176 46 Z", CREME, ombre=0.08)
    p.forme("M90 204 L202 204 C222 204 224 232 202 232 L74 232 C90 228 92 216 90 204 Z", 0xE4D2A8, 0.9)
    p.encre("M58 46 C76 50 78 72 56 80", 0.9)
    ecrit(p, "?", 130, 128, 104, BORDEAUX)


@dessin
def banniere(p):
    p.encre("M66 236 L66 20", 2.6, c=BRUN)
    p.forme(cercle(66, 18, 9), OR, 0.9)
    p.forme("M70 34 L214 34 L184 84 L214 134 L70 134 Z", AZUR, 1.1, ombre=0.08)
    for x, y in ((104, 66), (152, 66), (128, 102)):
        p.lys(x, y, 36)
    p.forme("M40 236 C50 222 84 222 94 236 Z", VERT, 0.9)


@dessin
def cerises(p):
    p.encre("M92 158 C96 116 116 84 152 62 M172 166 C174 126 168 92 152 62", 1.8, c=VERT)
    p.forme("M152 62 C166 36 202 34 220 52 C202 78 172 82 152 62 Z", VERT, 0.9, ombre=0.14)
    p.forme(cercle(88, 188, 40), 0xB3262E, 1.0, ombre=0.14)
    p.forme(cercle(172, 196, 40), 0xB3262E, 1.0, ombre=0.14)
    p.lavis(cercle(74, 174, 10, 7, -35), 0xF5B0A4, 220)
    p.lavis(cercle(158, 182, 10, 7, -35), 0xF5B0A4, 220)
    # Des lunettes noires : elles ne vous connaissent pas.
    p.forme("M56 184 L82 182 C82 198 60 200 56 184 Z", NOIR, 0.7)
    p.forme("M90 182 L118 182 C116 198 94 200 90 182 Z", NOIR, 0.7)


@dessin
def boutique(p):
    p.forme("M46 118 L210 118 L210 222 L46 222 Z", 0xEFE0BC, ombre=0.05)
    p.forme("M60 136 L132 136 L132 196 L60 196 Z", 0xCFE6F2, 0.9)
    p.forme("M150 136 L194 136 L194 222 L150 222 Z", BRUN, 0.9)
    p.point(158, 182, 4, OR)
    for k in range(6):
        x = 34 + k * 31.3
        p.forme(f"M{x + 6:.0f} 58 L{x + 31:.0f} 58 L{x + 31.3:.0f} 112 C{x + 31:.0f} 130 {x:.0f} 130 {x:.0f} 112 Z", ROUGE if k % 2 == 0 else CREME, 0.9)
    p.forme("M40 42 L216 42 L222 60 L34 60 Z", 0x8A3226, 0.9)


@dessin
def bain(p):
    """Une fontaine : boire, se laver, réfléchir."""
    p.forme("M40 162 L216 162 L196 214 L60 214 Z", 0xD9D2C4, ombre=0.1)
    p.forme(cercle(128, 162, 88, 18), 0x8FB8D8, 1.0)
    p.forme("M116 90 L140 90 L144 160 L112 160 Z", 0xD9D2C4, 0.9)
    p.forme(cercle(128, 90, 44, 12), 0x8FB8D8, 0.9)
    p.encre("M128 84 C128 44 96 44 88 84 M128 84 C128 44 160 44 168 84 M128 84 L128 40", 1.3, c=AZUR)
    p.encre("M88 98 C84 120 82 138 80 154 M168 98 C172 120 174 138 176 154", 1.1, c=AZUR)


# --- Les onglets et les boutons du menu -----------------------------------------------------------------------

@dessin
def besace(p):
    p.encre("M66 104 C50 24 206 24 190 104", 2.4, c=BRUN)
    p.forme("M46 108 C44 96 54 90 66 90 L190 90 C202 90 212 96 210 108 L220 206 C220 224 208 232 192 232 L64 232 C48 232 36 224 36 206 Z", 0xA9713F, ombre=0.09)
    p.forme("M44 98 C70 84 186 84 212 98 L206 156 C180 172 76 172 50 156 Z", 0xC08850, 1.0, ombre=0.1)
    p.encre("M58 150 C90 162 166 162 198 150", 0.6, a=170, pointille=[7, 7])
    p.forme("M112 146 L144 146 L144 186 L128 196 L112 186 Z", OR, 0.9, ombre=0.14)
    p.encre("M128 160 L128 178", 1.6)


@dessin
def carte(p):
    p.forme("M22 62 L88 40 L88 200 L22 222 Z", 0xF1DFB4, 1.0)
    p.forme("M88 40 L168 62 L168 222 L88 200 Z", 0xE4CC96, 1.0)
    p.forme("M168 62 L234 40 L234 200 L168 222 Z", 0xF1DFB4, 1.0, ombre=0.08)
    p.encre("M30 150 C60 130 70 170 100 150 C130 134 150 176 180 160 C200 150 216 158 232 146", 3.0, c=BLEU)
    p.encre("M46 188 L70 176 L84 128 L120 108 L150 122 L186 92", 1.4, c=ROUGE, pointille=[9, 9])
    p.encre("M176 78 L200 100 M200 78 L176 100", 2.2, c=ROUGE)
    p.lys(58, 92, 34, OR, 0.5)


@dessin
def quetes(p):
    p.forme("M66 40 C42 36 36 70 58 76 L58 196 C58 222 88 226 90 202 L208 202 L208 66 C208 50 200 40 184 40 Z", CREME, ombre=0.07)
    p.forme("M90 202 L208 202 C228 202 230 232 208 232 L78 232 C92 226 92 214 90 202 Z", 0xE4D2A8, 0.9)
    p.encre("M66 40 C84 44 84 70 58 76", 0.9)
    for y, c in ((86, True), (120, True), (154, False)):
        p.encre(f"M82 {y - 10} L102 {y - 10} L102 {y + 10} L82 {y + 10} Z", 0.9)
        p.encre(f"M116 {y} L188 {y}", 1.0, a=190)
        if c:
            p.encre(f"M84 {y - 2} L92 {y + 7} L108 {y - 16}", 1.7, c=VERT)
    p.lys(148, 184, 24, ROUGE, 0)


@dessin
def trone(p):
    p.forme("M72 38 L184 38 L178 154 L78 154 Z", ROUGE, ombre=0.08)
    p.encre("M88 54 L168 54 L164 140 L92 140 Z", 0.8, c=OR)
    p.lys(128, 98, 56)
    for x in (70, 186):
        p.forme(f"M{x - 9} 34 L{x + 9} 34 L{x + 9} 156 L{x - 9} 156 Z", OR, 0.9)
        p.forme(cercle(x, 26, 12), OR, 0.9)
    p.forme("M50 154 L206 154 L200 188 L56 188 Z", 0xD0604C, 1.0, ombre=0.14)
    for x in (56, 184):
        p.forme(f"M{x} 188 L{x + 16} 188 L{x + 13} 236 L{x + 3} 236 Z", OR, 0.9)
    p.forme("M38 118 L66 118 L66 158 L38 158 Z", OR, 0.9)
    p.forme("M190 118 L218 118 L218 158 L190 158 Z", OR, 0.9)


@dessin
def marque_page(p):
    p.forme("M30 76 C60 60 100 62 128 80 C156 62 196 60 226 76 L226 212 C196 198 156 200 128 216 C100 200 60 198 30 212 Z", CREME, ombre=0.06)
    p.encre("M128 80 L128 214", 0.9)
    for y in (104, 124, 144, 164, 184):
        p.encre(f"M46 {y - 6} C70 {y - 14} 96 {y - 12} 114 {y - 2} M142 {y - 2} C160 {y - 12} 186 {y - 14} 210 {y - 6}", 0.6, a=130)
    p.forme("M150 34 L190 34 L190 170 L170 148 L150 170 Z", ROUGE, 1.0, ombre=0.1)
    p.lys(170, 72, 32)


@dessin
def sablier(p):
    p.forme("M66 30 L190 30 L190 48 L66 48 Z", BRUN, 1.0, ombre=0.2)
    p.forme("M66 208 L190 208 L190 226 L66 226 Z", BRUN, 1.0, ombre=0.2)
    p.forme("M80 48 L176 48 C176 100 138 108 138 128 C138 148 176 156 176 208 L80 208 C80 156 118 148 118 128 C118 108 80 100 80 48 Z", 0xDCEBF0, 1.0)
    p.lavis("M90 74 L166 74 C160 100 134 108 128 124 C122 108 96 100 90 74 Z", OR)
    p.lavis("M84 206 C86 184 108 176 128 168 C148 176 170 184 172 206 Z", OR)
    p.encre("M128 122 L128 172", 1.0, c=OR)
    p.encre("M80 48 L176 48 C176 100 138 108 138 128 C138 148 176 156 176 208 L80 208 C80 156 118 148 118 128 C118 108 80 100 80 48 Z")


@dessin
def pelote(p):
    p.encre("M176 196 C200 226 222 208 240 232", 1.9, c=OR)
    p.forme(cercle(118, 126, 88), OR, 1.1, ombre=0.08)
    for d in ("M40 98 C78 66 150 62 196 96", "M32 130 C80 92 158 92 206 130", "M44 164 C88 126 154 128 198 162", "M74 58 C52 104 62 164 96 208", "M106 40 C86 96 98 168 134 212", "M146 44 C128 96 136 158 170 196"):
        p.encre(d, 0.9, c=0x9A6C18)
    eclat(p, 82, 78, 14)


@dessin
def peste(p):
    """La tête de mort des places à libérer : effacer un règne n'est jamais anodin."""
    p.forme("M50 112 C46 58 86 34 128 34 C170 34 210 58 206 112 C206 140 194 150 180 158 L180 200 L76 200 L76 158 C62 150 50 140 50 112 Z", CREME, ombre=0.08)
    p.forme(cercle(96, 118, 22, 24), NOIR, 0.9)
    p.forme(cercle(160, 118, 22, 24), NOIR, 0.9)
    p.forme("M128 138 L118 160 L138 160 Z", NOIR, 0.8)
    for x in (98, 118, 138, 158):
        p.encre(f"M{x} 176 L{x} 200", 1.0)
    p.forme("M66 52 L58 14 L92 34 L128 6 L164 34 L198 14 L190 52 C150 40 106 40 66 52 Z", OR, 1.0, ombre=0.12)


@dessin
def grimoire(p):
    """Un livre cadenassé : un règne entier, à emporter."""
    p.forme("M50 40 L190 40 C200 40 206 46 206 56 L206 208 L62 208 C52 208 46 202 46 192 L46 46 Z", 0x3E5B4C, ombre=0.08)
    p.forme("M62 208 L206 208 L206 226 L62 226 C40 226 40 208 62 208 Z", CREME, 0.8)
    for x, y in ((46, 40), (178, 40)):
        p.forme(f"M{x} {y} L{x + 28} {y} L{x + 28} {y + 8} L{x + 8} {y + 28} L{x} {y + 28} Z" if x < 100 else f"M{x} {y} L{x + 28} {y} L{x + 28} {y + 28} L{x + 20} {y + 28} L{x} {y + 8} Z", OR, 0.7)
    p.forme("M46 112 L206 112 L206 136 L46 136 Z", BRUN, 0.8)
    p.encre("M112 112 C112 82 144 82 144 112", 2.2, c=OR)
    p.forme("M104 110 L152 110 L152 150 L104 150 Z", OR, 0.9, ombre=0.14)
    p.point(128, 126, 6)
    p.encre("M128 126 L128 140", 1.4)


@dessin
def croix(p):
    p.encre("M66 66 C100 100 160 156 192 190 M190 64 C156 98 100 158 64 192", 5.4, c=BORDEAUX)


@dessin
def plus(p):
    p.encre("M128 54 L128 202 M54 128 L202 128", 5.4, c=BORDEAUX)


@dessin
def moins(p):
    p.encre("M54 128 L202 128", 5.4, c=BORDEAUX)


@dessin
def cible(p):
    p.encre(cercle(128, 128, 70), 2.6, c=BORDEAUX)
    p.encre("M128 28 L128 76 M128 180 L128 228 M28 128 L76 128 M180 128 L228 128", 3.0, c=BORDEAUX)
    p.point(128, 128, 16, BORDEAUX)


@dessin
def pantoufles(p):
    # Une paire de chaussons de velours, un lys sur chacun, et le bout qui rebique.
    for x, y, a in ((34, -34, -8), (-14, 22, 4)):
        tourne(p, a, 128 + x, 128 + y)
        p.c.save()
        p.c.translate(x, y)
        p.forme("M60 118 C58 84 90 78 116 92 C140 104 164 122 192 124 C214 126 226 108 216 92 C240 104 238 142 210 152 C168 164 96 164 66 158 C52 154 58 138 60 118 Z", BORDEAUX, 1.1, ombre=0.16)
        p.forme("M58 126 C54 88 82 76 108 88 C118 94 118 106 106 112 C92 106 80 112 78 128 C76 134 60 136 58 126 Z", 0x4A1620, 0.8)
        for k in range(7):
            u = k / 6
            p.forme(cercle(62 + 50 * u, 116 - 34 * math.sin(u * 2.5) + 6 * u, 10, 9), CREME, 0.7)
        p.lys(158, 134, 30, OR, 0)
        p.forme("M62 154 C96 166 170 166 212 150 L210 160 C170 176 96 176 62 164 Z", 0x3A2A22, 0.8)
        p.forme(cercle(214, 92, 8), OR, 0.8)
        p.c.restore()
        p.c.restore()


@dessin
def gantelet(p):
    # Le poing du roi, en acier.
    p.forme("M70 152 L186 152 L204 232 L52 232 Z", ACIER, ombre=0.16)
    p.encre("M66 172 L190 172 M60 200 L196 200", 0.9)
    p.forme("M60 78 C60 58 84 54 92 66 C98 50 122 50 128 64 C136 50 160 52 164 68 C174 58 196 64 194 86 L190 150 L68 150 C58 128 58 100 60 78 Z", ACIER, 1.1, ombre=0.14)
    p.encre("M92 66 L94 104 M128 64 L128 104 M164 68 L162 104", 1.0)
    p.forme("M54 112 C54 98 66 94 78 98 L142 104 C156 106 156 128 142 130 L82 132 C64 134 54 126 54 112 Z", 0xD5DAE2, 1.0, ombre=0.16)
    for x in (76, 110, 146, 178):
        p.forme(cercle(x, 84, 5), OR, 0.6)
    p.lys(128, 196, 44, OR, 0.5)
    p.encre("M30 60 L46 76 M128 18 L128 38 M226 60 L210 76 M18 112 L38 114 M238 112 L218 114", 2.0, c=BORDEAUX)


@dessin
def loupe(p):
    p.encre("M156 160 L214 222", 5.6)
    p.encre("M158 162 L212 220", 3.4, c=BRUN)
    p.forme(cercle(108, 106, 72), 0xDCEBF2, 1.4, ombre=0.08)
    p.encre(cercle(108, 106, 62), 0.8, c=OR)
    p.lavis("M66 96 C70 70 92 58 112 58 C96 70 84 84 82 106 C76 108 68 104 66 96 Z", BLANC, 220)


@dessin
def gens(p):
    """Deux portraits qu'un fil d'or relie : on se connaît tous, à Angers."""
    p.encre("M84 92 C120 40 170 60 176 116", 2.2, c=OR)
    for x, y, r, fond, cheveux, habit in ((84, 92, 62, 0x9CC4C0, 0x7D4A2E, BORDEAUX), (166, 162, 66, 0xEBC48A, 0x3E3A5C, 0x4F7F6A)):
        p.forme(cercle(x, y, r), fond, 1.2, ombre=0.0)
        p.c.save()
        p.c.clipPath(skia.Path.Circle(x, y, r - 3), skia.ClipOp.kIntersect, True)
        p.forme(f"M{x - 46} {y + 72} C{x - 46} {y + 30} {x - 24} {y + 26} {x} {y + 26} C{x + 24} {y + 26} {x + 46} {y + 30} {x + 46} {y + 72} Z", habit, 0.9)
        p.forme(cercle(x, y - 2, 29, 32), CHAIR, 0.9)
        p.forme(f"M{x - 34} {y + 6} C{x - 42} {y - 46} {x + 42} {y - 46} {x + 34} {y + 6} C{x + 26} {y - 12} {x + 12} {y - 18} {x - 4} {y - 18} C{x - 18} {y - 16} {x - 28} {y - 8} {x - 34} {y + 6} Z", cheveux, 0.9, ombre=0.14)
        p.encre(f"M{x - 12} {y + 2} L{x - 12} {y + 8} M{x + 12} {y + 2} L{x + 12} {y + 8}", 1.5)
        p.encre(f"M{x - 9} {y + 18} C{x - 3} {y + 23} {x + 3} {y + 23} {x + 9} {y + 18}", 0.9)
        p.c.restore()
        p.encre(cercle(x, y, r), 1.4)
    p.forme("M128 60 C116 44 96 58 110 76 L128 92 L146 76 C160 58 140 44 128 60 Z", ROUGE, 1.0, ombre=0.12)


@dessin
def coeur(p):
    p.forme("M128 82 C104 34 28 44 32 112 C34 160 88 196 128 230 C168 196 222 160 224 112 C228 44 152 34 128 82 Z", ROUGE, 1.2, ombre=0.1)
    p.lavis("M58 98 C62 76 78 66 96 70 C80 80 70 96 68 122 C60 118 56 110 58 98 Z", 0xF2B0A4, 210)


@dessin
def coeur_vide(p):
    p.forme("M128 82 C104 34 28 44 32 112 C34 160 88 196 128 230 C168 196 222 160 224 112 C228 44 152 34 128 82 Z", 0xE6D3A6, 1.2, ombre=0.0)


@dessin
def coeur_brise(p):
    p.forme("M122 78 C98 34 28 44 32 112 C34 160 84 194 122 226 L108 180 L136 148 L106 118 Z", 0x8A6F86, 1.2, ombre=0.08)
    p.forme("M138 78 C158 36 228 46 224 112 C222 160 176 194 138 226 L124 184 L152 150 L122 118 Z", 0x8A6F86, 1.2, ombre=0.12)


@dessin
def oreille(p):
    """La rumeur : ce qui se dit de quelqu'un, et combien l'ont entendu."""
    p.forme("M94 226 C70 212 82 180 72 156 C54 110 74 44 132 40 C190 38 214 92 194 134 C182 160 158 166 152 192 C146 222 120 240 94 226 Z", CHAIR, 1.2, ombre=0.12)
    p.encre("M98 140 C80 96 102 66 134 66 C168 66 180 98 166 122", 1.2)
    p.encre("M112 148 C130 142 140 124 130 108 C122 98 108 106 112 118", 1.0)
    for r in (0, 1):
        p.encre(f"M{214 + r * 18} {78 - r * 12} C{224 + r * 18} {98} {224 + r * 18} {118} {212 + r * 18} {140 + r * 12}", 1.8, c=BORDEAUX)


@dessin
def message(p):
    """Un mot confié au roi, cacheté."""
    p.forme("M28 74 L228 74 L228 200 L28 200 Z", CREME, 1.2, ombre=0.06)
    p.encre("M28 200 L108 132 M228 200 L148 132", 0.9)
    p.forme("M28 74 L228 74 L128 156 Z", 0xF3E3BC, 1.1, ombre=0.08)
    p.forme(cercle(128, 146, 25), BORDEAUX, 1.0, ombre=0.16)
    p.lys(128, 146, 26, OR, 0)


# --- Le dessous (scripts/dessous.gd) ----------------------------------------------------------------------------

@dessin
def tastevin(p):
    """La petite tasse d'argent de la Confrérie du Goulot sec, son anneau et son ruban."""
    p.encre("M44 40 C60 96 88 118 128 122 C168 118 196 96 212 40", 3.4, c=BORDEAUX)
    p.encre("M44 40 C60 96 88 118 128 122 C168 118 196 96 212 40", 0.7, c=OR)
    p.forme(cercle(204, 156, 26, 24), 0xD5DCE4, 1.1, ombre=0.14)
    p.forme(cercle(206, 156, 12, 11), CREME, 0.9)
    p.forme("M42 146 C44 196 78 220 118 220 C158 220 192 196 194 146 Z", 0xCBD4DE, 1.2, ombre=0.16)
    for k in range(6):
        p.encre(f"M{66 + 21 * k} {176 + 9 * math.sin(k * 0.63)} Q{71 + 21 * k} {190 + 9 * math.sin(k * 0.63)} {80 + 21 * k} {178 + 9 * math.sin((k + 0.6) * 0.63)}", 0.8)
    p.forme(cercle(118, 146, 76, 25), 0xE9EEF3, 1.2)
    p.forme(cercle(118, 149, 60, 17), 0x8E2438, 0.8)
    p.lavis(cercle(102, 146, 22, 5), 0xC25A68, 190)
    p.lys(128, 118, 26, OR, 0)
    eclat(p, 62, 142, 11)


def _jeton(p, fond, clair, creux):
    p.forme(cercle(128, 128, 96), fond, 1.3, ombre=0.0 if creux else 0.10)
    if creux:
        return
    p.encre(cercle(128, 128, 82), 0.7, c=clair, a=210)
    for k in range(24):
        a = k * math.tau / 24
        p.point(128 + 89 * math.cos(a), 128 + 89 * math.sin(a), 2.6, clair)


@dessin
def jeton(p):
    """Un jeton du temple de Mithra : un soleil levant au-dessus d'un taureau très fatigué."""
    _jeton(p, 0xB9853C, 0xF1CF86, False)
    for k in range(9):
        a = math.pi * (1.0 + (k + 0.5) / 9)
        p.encre(f"M{128 + 34 * math.cos(a):.1f} {116 + 34 * math.sin(a):.1f} L{128 + 58 * math.cos(a):.1f} {116 + 58 * math.sin(a):.1f}", 1.3, c=0xF1CF86)
    p.forme("M98 116 C98 76 158 76 158 116 Z", OR, 0.9)
    p.forme("M70 172 C70 146 96 138 128 138 C160 138 178 144 184 156 L200 150 C206 160 200 172 188 172 L182 172 L182 190 L168 190 L166 174 L92 174 L90 190 L76 190 Z", 0x8A5A26, 0.9)
    p.encre("M186 154 C194 144 194 136 186 130 M196 152 C206 146 210 138 206 130", 1.1)


@dessin
def jeton_vide(p):
    p.lavis(cercle(128, 128, 94), ENCRE, 26)
    p.encre(cercle(128, 128, 94), 1.0, a=150, pointille=[9, 9])
    ecrit(p, "?", 128, 124, 84, 0x8A7A66)


@dessin
def plaque(p):
    """Une plaque d'égout, et la couronne que quelqu'un y a tracée à la craie."""
    p.forme(cercle(128, 134, 104, 98), 0x4A5160, 1.4, ombre=0.08)
    p.encre(cercle(128, 134, 88, 82), 0.8, c=0x9AA3B2)
    for k in range(20):
        a = k * math.tau / 20
        p.lavis(cercle(128 + 96 * math.cos(a), 134 + 90 * math.sin(a), 4.2), 0x8A94A4)
    for k in range(-3, 4):
        w = math.sqrt(max(1 - (k * 21 / 82) ** 2, 0)) * 80
        p.encre(f"M{128 - w:.1f} {134 + 21 * k} L{128 + w:.1f} {134 + 21 * k}", 0.7, c=0x6C7688, pointille=[15, 11])
    p.encre("M74 168 L66 100 L98 130 L128 86 L158 130 L190 100 L182 168 Z", 2.3, c=BLANC)
    p.encre("M76 184 L180 184", 2.3, c=BLANC)


@dessin
def echelle(p):
    """Un trou, et une échelle qui en sort."""
    p.forme(cercle(128, 196, 104, 38), 0x5B6272, 1.2)
    p.forme(cercle(128, 192, 84, 28), NOIR, 0.9)
    p.encre("M96 206 L96 48 C96 26 122 26 122 44 M160 206 L160 48 C160 26 186 26 186 44", 2.6, c=OCRE)
    p.encre("M96 206 L96 48 C96 26 122 26 122 44 M160 206 L160 48 C160 26 186 26 186 44", 0.5)
    for y in (78, 112, 146, 180):
        p.encre(f"M96 {y} L160 {y}", 2.4, c=OCRE)
        p.encre(f"M98 {y + 5} L158 {y + 5}", 0.5)
    p.encre("M46 196 C48 214 90 230 128 230 C166 230 208 214 210 196", 1.2)


@dessin
def rat(p):
    """Grignote Ier, roi des rats, de profil : c'est son meilleur."""
    p.encre("M60 212 C20 214 16 176 40 170", 2.2, c=ROSE)
    p.forme(cercle(98, 112, 30, 32), 0x9A8F9C, 1.1, ombre=0.1)
    p.forme(cercle(98, 114, 17, 19), 0xE8A8A4, 0.7)
    p.forme("M64 214 C50 160 78 116 122 110 C164 104 214 136 230 158 C236 168 228 176 216 176 C196 178 190 190 178 214 Z", 0x9A8F9C, 1.2, ombre=0.10)
    p.forme("M112 214 C108 190 122 178 142 180 C162 182 168 198 164 214 Z", 0xE6D9CF, 0.9)
    p.forme(cercle(228, 160, 9, 8), 0xE07A86, 0.9)
    p.oeil(168, 142, 11, (0.35, 0.1))
    p.encre("M206 170 C214 184 230 188 244 186 M202 172 C206 190 220 200 236 204", 0.6)
    p.encre("M196 176 C184 186 170 184 164 176", 0.9)
    p.forme("M100 92 L92 40 L118 66 L136 30 L152 64 L178 42 L168 98 C146 86 122 84 100 92 Z", OR, 1.1, ombre=0.12)
    p.point(136, 78, 6, ROUGE)
    p.point(114, 82, 4, AZUR)
    p.point(156, 84, 4, VERT)


@dessin
def canard(p):
    """Un canard de baignoire qui a fait trois cents mètres d'égout."""
    p.forme("M36 156 C52 164 70 158 84 148 C92 132 98 124 98 110 C82 58 158 34 178 82 C186 104 178 122 166 136 C196 142 220 158 214 184 C206 214 160 222 118 220 C70 218 34 200 36 156 Z", 0xF8D232, 1.2, ombre=0.12)
    p.forme("M178 88 C196 84 214 92 226 102 C212 112 194 114 180 108 Z", 0xF08A2C, 1.0)
    p.encre("M184 100 Q202 100 218 102", 0.6)
    p.oeil(150, 88, 12, (0.4, 0.0))
    p.forme("M94 176 C110 158 150 156 170 172 C160 196 116 202 94 176 Z", 0xEDB91E, 0.9)
    p.encre("M14 226 Q32 214 50 226 Q68 238 86 226 M170 230 Q188 218 206 230 Q224 242 242 230", 1.2, c=AZUR)


@dessin
def vanne(p):
    """Le volant d'une vanne, et trois gouttes qui n'attendaient que cela."""
    p.forme("M112 128 L144 128 L148 236 L108 236 Z", 0x6C7380, 1.1, ombre=0.14)
    p.encre(cercle(128, 104, 76), 5.0, c=ROUGE)
    p.encre(cercle(128, 104, 84), 0.9)
    p.encre(cercle(128, 104, 67), 0.9)
    for k in range(5):
        a = k * math.tau / 5 - math.pi / 2
        p.encre(f"M{128 + 16 * math.cos(a):.1f} {104 + 16 * math.sin(a):.1f} L{128 + 66 * math.cos(a):.1f} {104 + 66 * math.sin(a):.1f}", 3.2, c=ROUGE)
    p.forme(cercle(128, 104, 19), 0xE2B24A, 1.1, ombre=0.14)
    for x, y in ((188, 206), (214, 176), (52, 212)):
        p.forme(f"M{x} {y - 20} C{x + 8} {y - 6} {x + 14} {y + 2} {x + 14} {y + 10} C{x + 14} {y + 28} {x - 14} {y + 28} {x - 14} {y + 10} C{x - 14} {y + 2} {x - 8} {y - 6} {x} {y - 20} Z", BLEU, 0.9)


# --- Les ardoisières (scripts/fonds.gd) -----------------------------------------------------------------------------

ARDOISE, ARDOISE_CLAIRE, CRAIE, CORDE = 0x46536A, 0x7C8CA6, 0xF2F0E6, 0xD9B679


@dessin
def semelles(p):
    """Des semelles de corde, tressées en riant. Elles sont un peu de travers."""
    for x, y, a, ruban in ((86, 132, -13, BORDEAUX), (174, 128, 9, AZUR)):
        tourne(p, a, x, y)
        p.forme(f"M{x} {y - 104} C{x + 40} {y - 104} {x + 46} {y - 52} {x + 38} {y - 6} C{x + 32} {y + 26} {x + 42} {y + 92} {x + 4} {y + 102} C{x - 36} {y + 104} {x - 36} {y + 44} {x - 34} {y + 4} C{x - 46} {y - 44} {x - 42} {y - 104} {x} {y - 104} Z", CORDE, 1.2, ombre=0.12)
        for r in (0.76, 0.52, 0.28):
            p.encre(f"M{x} {y - 104 * r - 4} C{x + 42 * r} {y - 104 * r} {x + 46 * r} {y - 40 * r} {x + 36 * r} {y} C{x + 32 * r} {y + 30 * r} {x + 40 * r} {y + 92 * r} {x + 2} {y + 100 * r} C{x - 36 * r} {y + 102 * r} {x - 36 * r} {y + 40 * r} {x - 34 * r} {y} C{x - 44 * r} {y - 40 * r} {x - 40 * r} {y - 104 * r} {x} {y - 104 * r - 4} Z", 0.6, c=BRUN)
        for k in range(-7, 8):
            p.encre(f"M{x - 37 + abs(k)} {y + 13 * k + 4} L{x - 28 + abs(k)} {y + 13 * k - 5} M{x + 37 - abs(k)} {y + 13 * k + 4} L{x + 28 - abs(k)} {y + 13 * k - 5}", 0.55, c=BRUN)
        p.encre(f"M{x - 40} {y - 40} C{x - 14} {y - 66} {x + 16} {y - 58} {x + 40} {y - 24} M{x + 40} {y - 52} C{x + 12} {y - 58} {x - 14} {y - 46} {x - 38} {y - 12}", 3.6, c=ruban)
        p.encre(f"M{x - 40} {y - 40} C{x - 14} {y - 66} {x + 16} {y - 58} {x + 40} {y - 24} M{x + 40} {y - 52} C{x + 12} {y - 58} {x - 14} {y - 46} {x - 38} {y - 12}", 0.5)
        p.c.restore()


@dessin
def ardoise(p):
    """L'ardoise du roi : cinq siècles de bâtons, par paquets de cinq."""
    p.forme("M40 34 L214 26 L226 214 L130 234 L30 220 Z", ARDOISE, 1.4, ombre=0.10)
    p.lavis("M44 40 L120 36 L86 226 L36 216 Z", ARDOISE_CLAIRE, 60)
    p.encre("M214 26 L222 34 L234 210 L226 214 M30 220 L36 228 L132 242 L234 210", 0.8)
    p.encre("M98 78 L92 48 L112 64 L128 40 L144 63 L164 46 L158 78 Z", 1.6, c=CRAIE)
    for y, n in ((110, 3), (152, 3), (194, 2)):
        for g in range(n):
            x = 58 + 56 * g
            for k in range(4):
                p.encre(f"M{x + 9 * k} {y - 14 + k % 2} L{x + 9 * k - 2} {y + 14 - k % 3}", 1.5, c=CRAIE)
            p.encre(f"M{x - 8} {y + 10} L{x + 36} {y - 11}", 1.5, c=CRAIE)
    p.encre("M176 186 L176 206 M186 185 L185 205", 1.5, c=CRAIE)


@dessin
def chat_ardoise(p):
    """Un chat, au sens des fendeurs : une ardoise trop dure. Et au sens des chats aussi."""
    p.forme("M66 226 L58 150 L70 122 L62 66 L92 92 L122 90 L148 60 L146 118 L160 146 L190 168 L196 224 Z", ARDOISE, 1.4, ombre=0.10)
    p.forme("M190 222 L214 188 L204 148 L220 132 L238 186 L216 228 Z", ARDOISE, 1.2, ombre=0.14)
    p.lavis("M70 124 L64 72 L90 96 L100 96 L82 160 L78 220 L68 222 L62 152 Z", ARDOISE_CLAIRE, 110)
    for d in ("M96 158 L110 176", "M124 168 L112 192", "M150 176 L138 206", "M92 196 L104 214", "M168 190 L158 214"):
        p.encre(d, 0.9, c=ARDOISE_CLAIRE)
    for x in (88, 122):
        p.forme(cercle(x, 118, 11, 13), 0xF0C95A, 0.8)
        p.encre(f"M{x} 109 L{x} 127", 1.6)
    p.encre("M100 134 L110 134 L105 141 Z M105 141 C102 150 92 150 88 144 M105 141 C108 150 118 150 122 144", 1.0, c=CRAIE)
    p.encre("M74 134 L44 128 M74 141 L46 146 M136 134 L168 126 M136 141 L168 142", 0.8, c=CRAIE)


@dessin
def draisine(p):
    """La Ligne du Fond : quatre roues, un balancier, et deux volontés contraires."""
    p.encre("M10 220 L246 220", 2.6, c=ACIER)
    p.encre("M10 226 L246 226", 0.8)
    for x in range(22, 240, 38):
        p.forme(f"M{x} 228 L{x + 22} 228 L{x + 20} 240 L{x + 2} 240 Z", BRUN, 0.7, ombre=0.1)
    for x in (76, 180):
        p.forme(cercle(x, 192, 28), 0x6C7380, 1.3, ombre=0.14)
        p.forme(cercle(x, 192, 9), OR, 0.9)
        for k in range(3):
            a = k * math.pi / 3 + 0.3
            p.encre(f"M{x - 24 * math.cos(a):.1f} {192 - 24 * math.sin(a):.1f} L{x + 24 * math.cos(a):.1f} {192 + 24 * math.sin(a):.1f}", 0.9)
    p.forme("M26 150 L230 150 L230 172 L26 172 Z", 0xA9713C, 1.2, ombre=0.12)
    p.encre("M84 152 L84 170 M142 152 L142 170 M196 152 L196 170", 0.6)
    p.forme("M112 150 L124 88 L136 88 L148 150 Z", 0x8A5A26, 1.1, ombre=0.14)
    p.encre("M34 58 L222 106", 4.4, c=ROUGE)
    p.encre("M34 58 L222 106", 0.6)
    p.encre("M30 42 L26 78 M226 92 L220 126", 3.6, c=OCRE)
    p.forme(cercle(129, 82, 11), OR, 1.0)
    p.encre("M16 34 C8 42 6 54 10 64 M240 128 C250 120 252 108 248 98", 0.9)


@dessin
def soupe(p):
    """La marmite de Blondine : un poireau tient tout seul dedans."""
    vapeur(p, 104, 74, 2, 34)
    p.forme("M150 104 C154 70 160 40 172 16 L186 20 C180 48 176 76 176 104 Z", 0xE9F0D2, 1.0, ombre=0.08)
    p.forme("M160 52 C150 34 140 26 126 24 C138 14 158 18 168 32 C172 16 188 6 206 8 C194 18 188 30 184 50 Z", VERT, 1.0, ombre=0.14)
    p.forme("M40 112 C34 176 58 226 128 226 C198 226 222 176 216 112 Z", 0x4A4E5C, 1.4, ombre=0.14)
    p.forme(cercle(128, 112, 90, 20), 0x6C7280, 1.2)
    p.forme(cercle(128, 113, 76, 13), 0xD8A24A, 0.8)
    p.lavis(cercle(100, 112, 14, 4), 0xF0D08A, 220)
    p.point(76, 114, 4, VERT)
    p.point(140, 118, 4, 0xE07A2C)
    p.encre("M40 128 C14 124 14 158 46 154 M216 128 C242 124 242 158 210 154", 3.0, c=0x4A4E5C)
    p.encre("M40 128 C14 124 14 158 46 154 M216 128 C242 124 242 158 210 154", 0.6)
    p.lavis("M58 138 C56 166 66 190 82 204 C70 196 50 176 50 140 Z", BLANC, 90)
    p.encre("M80 226 L74 242 M176 226 L182 242", 2.2)


@dessin
def plouf(p):
    """Quarante-deux mètres plus bas : deux poulaines, et des ronds dans l'eau."""
    p.forme(cercle(128, 192, 112, 38), 0x5E86AE, 1.2, ombre=0.06)
    p.encre(cercle(128, 192, 86, 27), 0.9, c=0xCFE6F2)
    p.forme("M84 194 C70 164 50 150 36 116 C62 124 74 138 86 154 C82 122 88 96 82 70 C102 96 106 124 110 150 C116 134 122 128 128 126 C134 128 140 134 146 150 C150 122 156 98 178 74 C170 98 172 124 168 154 C180 138 196 126 220 120 C204 150 186 166 172 194 C160 210 96 210 84 194 Z", BLEU, 1.1, ombre=0.05)
    for x, s in ((108, -1), (148, 1)):
        p.forme(f"M{x - 12} 178 L{x - 10} 96 L{x + 10} 96 L{x + 12} 178 Z", 0xF3E3BC if s < 0 else ROUGE, 1.0, ombre=0.12)
        p.forme(f"M{x - 11 * s} 102 L{x + 12 * s} 102 C{x + 16 * s} 82 {x + 36 * s} 78 {x + 46 * s} 54 C{x + 42 * s} 48 {x + 26 * s} 60 {x + 4 * s} 64 C{x - 14 * s} 68 {x - 14 * s} 88 {x - 11 * s} 102 Z", BRUN, 1.0, ombre=0.14)
    for x, y, r in ((40, 84, 7), (214, 88, 8), (62, 46, 5), (196, 42, 6), (128, 70, 5)):
        p.forme(cercle(x, y, r * 0.8, r), BLEU, 0.8)


# --- Le pigeonnier (v46) -----------------------------------------------------------------------------------------

def _petite_couronne(p, x, y, e, c=OR):
    """Une couronne haute de quarante fois `e`, centrée."""
    p.c.save()
    p.c.translate(x, y)
    p.c.scale(e, e)
    p.forme("M-30 18 L-36 -16 L-15 2 L0 -22 L15 2 L36 -16 L30 18 Z", c, 1.0)
    p.c.restore()


@dessin
def pigeonnier(p):
    """Une tour ronde, son chapeau d'ardoise, et quelqu'un sur le pas de sa porte."""
    p.forme("M60 232 L68 118 L188 118 L196 232 Z", 0xF0E2C4, 1.1, ombre=0.10)
    for y, d in ((146, 0), (172, 8), (200, 0)):
        for x in range(78, 184, 30):
            p.encre(f"M{x + d} {y} L{x + d + 14} {y}", 0.5, a=150)
    p.forme("M44 124 C80 108 112 62 128 22 C144 62 176 108 212 124 C160 136 96 136 44 124 Z", 0x54637E, 1.1, ombre=0.12)
    p.encre("M80 112 C98 92 112 72 120 54 M176 112 C160 92 146 72 137 56 M128 126 L128 62", 0.6, a=150)
    p.forme(cercle(128, 20, 6), OR, 0.8)
    for x, y in ((94, 150), (128, 150), (162, 150), (94, 188), (162, 188)):
        p.forme(f"M{x - 10} {y + 12} L{x - 10} {y} C{x - 10} {y - 14} {x + 10} {y - 14} {x + 10} {y} L{x + 10} {y + 12} Z", 0x4A3B3A, 0.8)
        p.encre(f"M{x - 14} {y + 13} L{x + 14} {y + 13}", 1.5, c=BRUN)
    p.forme("M112 232 L112 196 C112 176 144 176 144 196 L144 232 Z", BORDEAUX, 0.9, ombre=0.12)
    p.point(137, 210, 3, OR)
    # Le locataire du deuxième.
    p.forme("M152 158 C150 144 158 134 168 136 C178 138 180 150 176 160 Z", 0xA7B0C0, 0.8, ombre=0.14)
    p.forme("M178 142 L190 146 L178 150 Z", 0xE0A85A, 0.6)
    p.point(171, 143, 2.6)


@dessin
def voyageur(p):
    """Pixel en plein vol, le règne sous le bras."""
    p.forme("M74 140 C40 146 22 160 10 178 C40 184 66 178 92 160 Z", 0x7D8698, 1.0, ombre=0.1)
    p.forme("M112 104 C96 64 66 34 28 20 C30 62 48 104 92 132 Z", 0x8791A6, 1.1, ombre=0.10)
    p.encre("M36 34 C56 56 72 80 88 106 M50 30 C70 50 86 74 100 100", 0.6)
    p.forme("M70 144 C84 110 128 88 168 96 C190 102 196 124 184 144 C164 172 104 176 70 144 Z", 0xA7B0C0, 1.1, ombre=0.10)
    p.forme("M120 116 C126 72 156 34 200 18 C206 62 188 104 156 134 Z", 0x9AA5B8, 1.1, ombre=0.10)
    p.encre("M192 32 C174 54 158 82 148 112 M178 34 C162 54 146 80 138 108", 0.6)
    p.forme("M166 98 C178 116 200 118 210 108 C206 92 190 84 176 86 Z", 0x5E9A82, 0.8)
    p.forme(cercle(200, 88, 25, 24), 0xA7B0C0, 1.0, ombre=0.12)
    p.forme("M222 84 L246 92 L222 100 Z", 0xE0A85A, 0.9)
    p.forme(cercle(209, 82, 10), 0xFFF6DC, 0.9)
    p.forme(cercle(188, 82, 10), 0xFFF6DC, 0.9)
    p.point(212, 83, 3.6)
    p.point(191, 83, 3.6)
    p.encre("M104 158 L112 190 M150 156 L144 190", 1.1, c=0xC96A4A)
    # La lettre, et son cachet de cire.
    p.forme("M78 184 L180 184 L180 238 L78 238 Z", 0xF7E9C8, 1.1, ombre=0.08)
    p.encre("M78 184 L129 216 L180 184", 1.0)
    p.forme(cercle(129, 214, 13), BORDEAUX, 0.8)
    p.lys(129, 214, 16, OR, 0)
    for y, a in ((112, 46), (132, 28), (204, 58)):
        p.encre(f"M{a - 20} {y} L{a} {y}", 0.7, a=150)


@dessin
def appareil_pc(p):
    p.forme("M108 180 L148 180 L154 206 L102 206 Z", 0x4A4E5C, 1.0)
    p.forme("M78 204 L178 204 C186 204 186 216 178 216 L78 216 C70 216 70 204 78 204 Z", 0x5B6070, 1.0)
    p.forme("M18 44 C18 36 24 30 32 30 L224 30 C232 30 238 36 238 44 L238 172 C238 180 232 186 224 186 L32 186 C24 186 18 180 18 172 Z", 0x3C4457, 1.2, ombre=0.05)
    p.forme("M30 42 L226 42 L226 172 L30 172 Z", 0x8FC1E8, 0.8)
    p.lavis("M30 132 C70 112 96 128 128 120 C164 112 190 128 226 116 L226 172 L30 172 Z", 0x9DBB6B)
    p.lavis("M30 150 C80 140 120 160 226 142 L226 172 L30 172 Z", 0x7FA356)
    p.forme("M62 134 L62 88 L70 88 L70 96 L78 96 L78 88 L86 88 L86 96 L94 96 L94 88 L102 88 L102 134 Z", 0xCFC2B4, 0.7, ombre=0.14)
    _petite_couronne(p, 160, 88, 1.25)
    p.lavis("M36 48 L96 48 L60 100 L36 100 Z", BLANC, 46)
    p.forme("M40 226 L216 226 L228 246 L28 246 Z", 0xD9D3C6, 0.9)
    p.encre("M52 233 L204 233 M46 239 L210 239", 0.5, pointille=[6, 5])


@dessin
def appareil_telephone(p):
    tourne(p, 9)
    p.forme("M70 30 C70 18 78 12 90 12 L166 12 C178 12 186 18 186 30 L186 226 C186 238 178 244 166 244 L90 244 C78 244 70 238 70 226 Z", 0x3C4457, 1.2, ombre=0.06)
    p.forme("M79 32 L177 32 L177 222 L79 222 Z", 0x8FC1E8, 0.8)
    p.lavis("M79 158 C104 146 140 166 177 150 L177 222 L79 222 Z", 0x9DBB6B)
    p.lavis("M79 184 C110 174 150 194 177 180 L177 222 L79 222 Z", 0x7FA356)
    _petite_couronne(p, 128, 100, 0.98)
    p.forme(cercle(100, 196, 13), CREME, 0.7)
    p.forme(cercle(156, 196, 13), ROUGE, 0.7)
    p.lavis("M84 36 L126 36 L88 110 L84 110 Z", BLANC, 60)
    p.point(128, 22, 3.4, 0x8A93A8)
    p.encre("M112 233 L144 233", 1.0, c=0x8A93A8)
    p.c.restore()


@dessin
def appareil_casque(p):
    """Le casque de réalité virtuelle : on y voit très bien, sauf où l'on marche."""
    p.encre("M40 120 C30 40 226 40 216 120", 5.2)
    p.encre("M40 120 C30 40 226 40 216 120", 3.4, c=0x6C7280)
    p.encre("M128 62 L128 92", 4.4)
    p.encre("M128 62 L128 92", 2.7, c=0x6C7280)
    p.forme("M30 116 C30 98 44 90 62 90 L194 90 C212 90 226 98 226 116 L226 168 C226 194 206 204 184 204 L160 204 C146 204 142 184 128 184 C114 184 110 204 96 204 L72 204 C50 204 30 194 30 168 Z", 0xF2EEE6, 1.3, ombre=0.10)
    p.forme("M46 120 C46 110 54 106 66 106 L190 106 C202 106 210 110 210 120 L210 148 C210 158 202 164 190 164 L66 164 C54 164 46 158 46 148 Z", 0x3C4457, 0.9)
    p.lavis("M54 116 C60 110 84 110 104 111 C82 122 66 138 56 156 C50 148 48 126 54 116 Z", 0x8FC1E8, 130)
    _petite_couronne(p, 128, 134, 0.92)
    p.point(66, 184, 5, 0x6C7280)
    p.point(190, 184, 5, 0x6C7280)


# --- Marcher en vrai ---------------------------------------------------------------------------------------------

@dessin
def tresor(p):
    """La Serrure, sur son couvercle : elle vous a vu creuser."""
    for x, y, r in ((74, 128, 12), (98, 118, 13), (124, 126, 12), (150, 116, 13), (178, 126, 12), (112, 134, 11), (164, 134, 11), (90, 138, 11)):
        p.forme(cercle(x, y, r), OR, 0.8, ombre=0.12)
    p.forme("M34 138 L222 138 L214 230 L42 230 Z", 0xA9713F, 1.2, ombre=0.10)
    p.encre("M38 168 L218 168 M40 199 L216 199", 0.6, a=170)
    for x in (62, 194):
        p.forme(f"M{x - 9} 138 L{x + 9} 138 L{x + 8} 230 L{x - 8} 230 Z", 0x5B6070, 0.8, ombre=0.14)
        for y in (152, 184, 216):
            p.point(x, y, 2.4, ACIER)
    p.forme("M106 146 L150 146 C160 160 158 184 128 194 C98 184 96 160 106 146 Z", OR, 1.0, ombre=0.12)
    p.lavis(cercle(128, 163, 7), NOIR)
    p.lavis("M124 164 L132 164 L136 182 L120 182 Z", NOIR)
    # Le couvercle, levé d'un étonnement.
    p.forme("M30 112 C22 58 60 22 128 22 C196 22 234 58 226 112 C170 94 86 94 30 112 Z", 0xB87C46, 1.2, ombre=0.08)
    p.encre("M34 82 C90 64 166 64 222 82 M52 50 C100 38 156 38 204 50", 0.6, a=170)
    for x, h in ((62, 40), (194, 40)):
        p.forme(f"M{x - 10} {h + 3} L{x + 8} {h - 5} L{x + 12} {h + 60} L{x - 8} {h + 63} Z" if x < 100 else f"M{x - 8} {h - 5} L{x + 10} {h + 3} L{x + 8} {h + 63} L{x - 12} {h + 60} Z", 0x5B6070, 0.8, ombre=0.14)
    p.oeil(106, 58, 16, (0.4, 0.5))
    p.oeil(150, 58, 16, (-0.2, 0.5))
    p.encre("M88 38 C98 30 110 30 120 38 M136 34 C146 26 160 28 168 38", 1.5)
    p.encre("M128 82 C116 92 98 92 90 80 M128 82 C140 92 158 92 166 80", 1.7)
    p.forme(cercle(128, 78, 7, 8), OR, 0.8)


@dessin
def poche(p):
    """Le roi dans la poche : il ne voit rien, mais il entend tout."""
    tourne(p, -7, 128, 110)
    p.forme("M82 38 C82 28 88 22 98 22 L158 22 C168 22 174 28 174 38 L174 180 L82 180 Z", 0x3C4457, 1.1)
    p.forme("M90 40 L166 40 L166 176 L90 176 Z", 0x8FC1E8, 0.7)
    _petite_couronne(p, 128, 78, 1.0)
    p.encre("M112 31 L144 31", 0.8, c=0x8A93A8)
    p.c.restore()
    p.forme("M38 104 C92 118 164 118 218 104 L214 196 C212 208 168 226 128 238 C88 226 44 208 42 196 Z", 0x4F77A8, 1.3, ombre=0.10)
    p.encre("M48 118 C96 130 160 130 208 118 M52 130 L55 192 C70 206 98 216 128 226 C158 216 186 206 201 192 L204 130", 0.8, c=0xF0C77A, pointille=[9, 7])
    p.point(44, 108, 5, OR)
    p.point(212, 108, 5, OR)
    p.encre("M96 156 C108 170 122 170 128 158 C134 170 148 170 160 156", 1.2, c=0xF0C77A)
    p.encre("M18 60 C8 72 8 86 16 98 M34 66 C28 74 28 82 32 90 M238 60 C248 72 248 86 240 98 M222 66 C228 74 228 82 224 90", 1.1)


@dessin
def marche(p):
    """Une poulaine, la pointe en avant, et les pas qu'elle a déjà faits."""
    for x, y, a in ((30, 222, 16), (74, 238, 16), (118, 222, 16)):
        tourne(p, 74 + a, x, y)
        p.lavis(cercle(x, y - 5, 7, 11), BRUN, 150)
        p.lavis(cercle(x, y + 12, 5, 6), BRUN, 150)
        p.c.restore()
    p.forme("M58 28 C84 20 116 20 136 30 C134 66 136 92 148 112 C176 124 204 128 222 118 C238 108 240 90 226 84 C246 82 256 104 246 126 C232 160 184 170 142 168 L62 168 C46 168 42 154 46 138 C56 100 60 64 58 28 Z", BORDEAUX, 1.3, ombre=0.08)
    p.forme("M54 24 C84 12 116 12 140 26 L140 50 C114 40 82 40 56 50 Z", 0xF3E7CF, 1.1, ombre=0.12)
    for x in (72, 97, 122):
        p.point(x, 34, 3.2)
    p.forme("M44 158 C76 168 150 172 196 160 C190 178 170 184 140 184 L58 184 C44 184 40 170 44 158 Z", 0x6E4A32, 1.0)
    p.forme("M112 70 L160 78 L160 92 L112 84 Z", OR, 0.8, ombre=0.14)
    p.forme("M130 70 L148 73 L148 93 L130 90 Z", CREME, 0.7)
    p.forme(cercle(232, 82, 9), OR, 0.9)
    p.encre("M168 40 L200 34 M176 58 L214 54 M20 96 L4 100 M22 126 L2 132", 1.1)


@dessin
def medaille(p):
    """Trouvé sur place, avec de vraies jambes."""
    p.forme("M72 12 L116 12 L142 104 L104 112 Z", AZUR, 1.1, ombre=0.10)
    p.forme("M184 12 L140 12 L114 104 L152 112 Z", ROUGE, 1.1, ombre=0.10)
    p.forme(cercle(128, 164, 76), OR, 1.3, ombre=0.08)
    p.encre(cercle(128, 164, 62), 0.6, c=BRUN)
    tourne(p, 14, 128, 164)
    p.forme("M126 116 C148 114 156 134 150 156 C146 170 148 184 142 200 C136 214 116 212 114 196 C112 180 104 164 102 146 C100 128 108 117 126 116 Z", 0xC98A2A, 0.9)
    for x, y, r in ((106, 112, 8.5), (122, 104, 8), (137, 104, 7), (150, 109, 6), (160, 118, 5)):
        p.forme(cercle(x, y, r), 0xC98A2A, 0.8)
    p.c.restore()
    eclat(p, 84, 128, 15)


# --- La pêche et les boutiques des rues (v50) -------------------------------------------------------------------

def _poisson(p, corps, ventre, nageoires, long=1.0, haut=1.0, deux_dos=False):
    """Un poisson, la tête à gauche ; `long` et `haut` l'étirent autour du milieu de la case."""
    p.c.save()
    p.c.translate(128, 128)
    p.c.scale(long, haut)
    p.c.translate(-128, -128)
    p.forme("M206 128 L246 88 C238 114 238 142 246 168 Z", nageoires, 1.0, ombre=0.12)
    if deux_dos:
        p.forme("M84 92 C96 64 118 62 128 90 Z", nageoires, 0.9)
        p.forme("M140 90 C152 66 176 68 184 98 Z", nageoires, 0.9)
    else:
        p.forme("M100 88 C116 54 152 54 172 94 Z", nageoires, 0.9)
    p.forme("M112 170 C118 194 138 198 148 172 Z", nageoires, 0.9)
    p.forme("M26 128 C50 84 120 70 176 96 C196 106 210 118 218 128 C210 138 196 150 176 160 C120 186 50 172 26 128 Z", corps, 1.1, ombre=0.10)
    p.lavis("M36 136 C64 166 124 174 174 156 C130 160 76 156 36 136 Z", ventre, 210)
    p.encre("M84 102 C96 118 96 140 84 156", 0.8)
    p.forme("M96 132 C108 126 120 132 122 142 C112 146 102 142 96 132 Z", nageoires, 0.7)
    p.encre("M28 130 L44 134", 0.9)
    p.oeil(60, 118, 9, (-0.3, 0.1))
    p.c.restore()


@dessin
def ablette(p):
    """De la taille d'une virgule : on la dessine petite, et l'on met la virgule à côté."""
    _poisson(p, 0xD3DCE2, 0xF4F7F9, 0xA9B8C4, 0.62, 0.5)
    eclat(p, 150, 92, 12)
    eclat(p, 96, 170, 8)
    p.lavis("M196 186 C208 186 212 198 206 208 C202 216 194 220 188 222 C194 214 196 208 192 204 C186 198 188 186 196 186 Z", ENCRE, 255)


@dessin
def gardon(p):
    _poisson(p, 0xC9D4DC, 0xF1F4F6, 0xD8523A, 0.86, 0.9)
    p.point(60, 119, 3.4, 0xC23B2C)
    for x, y in ((112, 108), (132, 104), (152, 108), (122, 122), (144, 122), (166, 122)):
        p.encre(f"M{x - 5} {y + 2} Q{x} {y - 5} {x + 5} {y + 2}", 0.5, a=120)


@dessin
def perche(p):
    _poisson(p, 0xA9B866, 0xEEF0D2, 0xD8523A, 0.92, 1.05)
    for x in (98, 122, 146, 170, 190):
        p.lavis(f"M{x - 5} 92 L{x + 6} 92 L{x + 1} 150 L{x - 4} 150 Z", 0x3F4A2A, 190)
    # La première nageoire du dos a des piquants.
    p.forme("M96 90 L100 54 L112 78 L120 50 L132 76 L142 54 L152 82 L164 62 L170 96 Z", 0x6F7A4A, 0.9)


@dessin
def sandre(p):
    _poisson(p, 0xB3AE86, 0xF0EDDA, 0x8C8A62, 1.0, 0.72, True)
    for x in (104, 136, 168):
        p.lavis(f"M{x - 8} 108 L{x + 8} 108 L{x + 2} 136 L{x - 6} 136 Z", 0x5C5A3A, 120)
    p.oeil(52, 120, 8, (-0.3, 0.1), c=0xE9F2B0)


@dessin
def brochet(p):
    """Tout en long, le museau en bec de canard, la nageoire du dos tout au bout."""
    p.forme("M214 128 L250 92 C244 116 244 140 250 164 Z", 0x9A7A3A, 1.0, ombre=0.12)
    p.forme("M166 100 C178 74 200 76 206 110 Z", 0x9A7A3A, 0.9)
    p.forme("M166 156 C178 180 200 178 206 146 Z", 0x9A7A3A, 0.9)
    p.forme("M6 124 C20 114 44 108 70 104 C120 92 180 98 220 128 C180 158 120 164 70 152 C44 148 20 142 6 134 Z", 0x6F8F4E, 1.1, ombre=0.10)
    p.lavis("M30 140 C70 156 140 160 196 142 C140 150 80 150 30 140 Z", 0xE8EBC8, 220)
    for x, y in ((92, 116), (114, 110), (138, 112), (162, 116), (104, 132), (128, 128), (152, 132), (178, 128)):
        p.lavis(cercle(x, y, 6, 3.4), 0xDCE3A0, 210)
    p.encre("M8 130 C24 132 44 132 62 128", 1.0)
    for x in (16, 26, 36, 46):
        p.lavis(f"M{x} 130 L{x + 3} 138 L{x + 6} 130 Z", BLANC)
    p.encre("M78 108 C88 120 88 138 78 150", 0.8)
    p.oeil(60, 116, 7.5, (-0.3, 0.1), c=0xF2E27A)


@dessin
def botte(p):
    p.forme("M84 22 L160 22 C156 70 156 110 162 136 C196 146 232 166 236 200 L236 216 L80 216 C76 160 92 96 84 22 Z", 0x4F6F45, 1.2, ombre=0.12)
    p.forme("M82 20 L162 20 L162 42 L82 42 Z", 0x3C5636, 1.0)
    p.forme("M76 216 L240 216 L240 234 L76 234 Z", 0x2B2B2B, 1.0)
    for x in (96, 124, 152, 180, 208):
        p.encre(f"M{x} 220 L{x} 232", 0.7, c=0x777777)
    p.lavis("M98 54 C104 90 104 130 100 170 C94 130 92 90 98 54 Z", 0x8FB37E, 170)
    # Une algue, et l'eau qui s'en va.
    p.encre("M150 22 C166 4 190 10 186 30 C184 44 200 44 206 34", 1.6, c=0x6FA04A)
    for x, y in ((56, 150), (44, 188), (62, 214)):
        p.lavis(f"M{x} {y - 14} C{x + 10} {y} {x + 8} {y + 10} {x} {y + 10} C{x - 8} {y + 10} {x - 10} {y} {x} {y - 14} Z", BLEU, 235)


@dessin
def canne(p):
    """Bernadette, la canne des dimanches de Franky."""
    tourne(p, -42)
    p.forme("M-14 122 L64 122 L64 136 L-14 136 Z", 0xC99A5E, 1.0, ombre=0.15)
    p.forme("M64 124 L250 127 L250 131 L64 134 Z", 0xB5333B, 0.9)
    p.forme("M250 127 L288 128.2 L288 129.8 L250 131 Z", 0x2C2C34, 0.7)
    for x in (120, 176, 226, 270):
        p.encre(cercle(x, 137, 4.5), 0.8)
    p.forme(cercle(86, 148, 17), ACIER, 1.0, ombre=0.2)
    p.forme(cercle(86, 148, 7), 0x2C2C34, 0.7)
    p.encre("M98 160 L112 172", 1.4)
    p.forme(cercle(114, 174, 5), 0x2C2C34, 0.6)
    p.c.restore()
    # Le fil, le bouchon, et son nom sur une étiquette.
    p.encre("M246 22 C240 70 212 120 196 156", 0.6, a=190)
    p.forme(cercle(194, 172, 12, 16), BLANC, 0.9)
    p.lavis("M182 172 C182 160 206 160 206 172 C206 160 182 160 182 172 Z M183 170 C186 154 202 154 205 170 Z", 0xD8342A)
    p.encre("M194 156 L194 146", 1.2, c=0xD8342A)
    p.forme("M14 40 L150 40 L150 74 L14 74 Z", CREME, 0.9, ombre=0.1)
    ecrit(p, "Bernadette", 82, 57, 18)


@dessin
def gazette(p):
    """« Le Tuffeau Déchaîné », plié en quatre."""
    tourne(p, -8)
    p.forme("M40 60 L214 60 L214 214 L40 214 Z", 0xD9D2BE, 1.0)
    p.forme("M34 52 L208 52 L208 206 L34 206 Z", 0xF3EDDC, 1.2, ombre=0.10)
    ecrit(p, "Le Tuffeau", 121, 74, 24)
    ecrit(p, "DÉCHAÎNÉ", 121, 98, 17, BORDEAUX)
    p.encre("M46 112 L196 112", 1.0)
    p.forme("M46 122 L112 122 L112 176 L46 176 Z", 0xBFD3DE, 0.8)
    p.forme(cercle(79, 142, 11), CHAIR, 0.7)
    p.forme("M60 176 C62 158 96 158 98 176 Z", AZUR, 0.7)
    p.forme("M66 134 L72 122 L79 131 L86 122 L92 134 Z", OR, 0.6)
    for y in (126, 138, 150, 162, 174):
        p.encre(f"M122 {y} L196 {y}", 0.6, a=150)
    for y in (188, 198):
        p.encre(f"M46 {y} L196 {y}", 0.6, a=150)
    p.c.restore()


@dessin
def bob(p):
    p.forme("M26 170 C56 138 200 138 230 170 C240 192 204 208 128 208 C52 208 16 192 26 170 Z", 0xA9A56C, 1.2, ombre=0.14)
    p.forme("M64 160 C58 92 92 56 128 56 C164 56 198 92 192 160 C160 172 96 172 64 160 Z", 0xC2BE84, 1.2, ombre=0.10)
    p.forme("M64 146 C96 158 160 158 192 146 L192 160 C160 172 96 172 64 160 Z", 0x6E7A4A, 0.9)
    p.encre("M96 70 C88 96 86 120 88 146 M160 70 C168 96 170 120 168 146", 0.6, a=150)
    # La mouche du pêcheur, piquée dans le ruban.
    p.forme("M150 142 C160 126 176 124 182 132 C176 142 164 150 150 142 Z", 0xD8342A, 0.8)
    p.encre("M150 142 C144 150 146 158 154 158", 1.0)
    p.point(182, 132, 2.6, OR)


@dessin
def friture(p):
    """Des poissons si petits qu'on les mange par poignées."""
    for x, y, a in ((92, 96, -28), (128, 84, -8), (164, 94, 22), (110, 116, 12), (148, 114, -18)):
        tourne(p, a, x, y)
        p.forme(f"M{x - 30} {y} C{x - 18} {y - 13} {x + 10} {y - 13} {x + 22} {y} C{x + 10} {y + 13} {x - 18} {y + 13} {x - 30} {y} Z", 0xD9A441, 0.9, ombre=0.14)
        p.forme(f"M{x + 20} {y} L{x + 36} {y - 11} L{x + 36} {y + 11} Z", 0xC98A2A, 0.8)
        p.point(x - 19, y - 3, 2.2)
        p.c.restore()
    p.forme("M56 124 L200 124 L134 244 L122 244 Z", CREME, 1.2, ombre=0.14)
    for y in (144, 162, 180, 198):
        w = (244 - y) * 0.52
        p.encre(f"M{128 - w} {y} L{128 + w} {y}", 0.5, a=110)
    p.forme(cercle(206, 190, 30, 30), 0xF3DC5A, 1.0, ombre=0.1)
    p.encre("M206 160 L206 220 M176 190 L236 190 M185 169 L227 211 M227 169 L185 211", 0.6, c=BLANC)


@dessin
def frites(p):
    for x, y, a, h in ((92, 120, -18, 78), (112, 112, -8, 92), (132, 110, 2, 98), (152, 114, 10, 88), (170, 122, 20, 74), (102, 124, -2, 70), (144, 126, 6, 66), (122, 122, -12, 84)):
        tourne(p, a, x, y)
        p.forme(f"M{x - 8} {y - h} L{x + 8} {y - h} L{x + 8} {y + 20} L{x - 8} {y + 20} Z", 0xF2C649, 0.9, ombre=0.16)
        p.c.restore()
    p.forme("M62 128 L194 128 L140 244 L116 244 Z", BLANC, 1.2, ombre=0.10)
    for x0, x1 in ((62, 82), (106, 128), (150, 172)):
        k0, k1 = (x0 - 128) / 66.0, (x1 - 128) / 66.0
        p.lavis(f"M{x0} 128 L{x1} 128 L{128 + k1 * 12} 244 L{128 + k0 * 12} 244 Z", 0xD8342A, 235)
    p.encre("M62 128 L194 128 L140 244 L116 244 Z", 1.1)
    vapeur(p, 128, 30, 2, 34)


@dessin
def fromage(p):
    """Un crottin : petit, rond, ridé, et qui se fait sentir."""
    for x in (84, 128, 172):
        p.encre(f"M{x} 86 C{x - 14} 70 {x + 14} 56 {x} 38", 0.9, c=0x8FA05A, a=200)
    p.forme("M46 132 C46 108 210 108 210 132 L210 190 C210 216 46 216 46 190 Z", 0xE9DDB8, 1.2, ombre=0.12)
    p.forme(cercle(128, 132, 82, 26), 0xF6EED2, 1.1)
    for d in ("M70 126 C84 134 96 122 110 130", "M124 124 C138 132 150 122 166 130", "M92 142 C106 148 120 138 134 146", "M150 140 C162 146 174 138 186 142"):
        p.encre(d, 0.6, c=0xB9AD84)
    for d in ("M60 160 C64 176 62 188 66 200", "M96 166 C98 182 96 194 100 208", "M150 166 C152 182 150 196 154 208", "M190 160 C192 174 190 188 192 198"):
        p.encre(d, 0.6, c=0xB9AD84)
    # La part qu'on a déjà goûtée.
    p.forme("M128 132 L196 118 L206 138 L206 196 L128 190 Z", 0xFBF6E2, 1.0)
    p.encre("M128 132 L206 138", 0.8)
    p.forme("M52 222 L204 222 L196 238 L60 238 Z", 0xC9A86A, 0.9)


@dessin
def rillettes(p):
    p.forme("M56 96 L200 96 L190 226 C190 236 66 236 66 226 Z", 0xF4EFE4, 1.2, ombre=0.12)
    p.forme(cercle(128, 96, 72, 18), 0xC98F6A, 1.1)
    for d in ("M84 92 C98 100 108 86 122 94", "M132 98 C146 104 158 90 172 96", "M104 100 C116 106 126 98 138 104"):
        p.encre(d, 0.7, c=0x8A5A3C)
    p.forme("M70 132 L186 132 L182 190 L74 190 Z", CREME, 0.9)
    ecrit(p, "rillettes", 128, 152, 22, BORDEAUX)
    ecrit(p, "du pays", 128, 176, 15)
    # Le couteau à tartiner.
    tourne(p, -34, 196, 70)
    p.forme("M150 62 L214 62 C226 62 226 78 214 78 L150 78 Z", 0xDDE2E6, 0.9)
    p.forme("M214 60 L250 60 L250 80 L214 80 Z", BRUN, 0.9)
    p.c.restore()


@dessin
def glace(p):
    p.forme("M88 138 L168 138 L128 246 Z", 0xD9A35A, 1.2, ombre=0.14)
    for k in range(4):
        p.encre(f"M{98 + k * 18} 140 L{122 + k * 6} 214", 0.5, a=150)
        p.encre(f"M{158 - k * 18} 140 L{134 - k * 6} 214", 0.5, a=150)
    p.forme(cercle(128, 112, 46, 40), 0xF6E7C4, 1.2, ombre=0.10)
    p.forme(cercle(128, 62, 40, 36), 0xF0A0B4, 1.2, ombre=0.10)
    p.forme("M84 118 C92 132 104 122 112 134 C120 146 134 130 144 138 C154 146 166 128 172 118 C160 130 96 130 84 118 Z", 0xF6E7C4, 0.9)
    p.lavis(cercle(112, 48, 12, 7, -30), BLANC, 200)
    p.forme(cercle(140, 26, 9), 0xC23B2C, 0.9)
    p.encre("M140 18 C144 8 152 6 158 8", 1.0, c=0x4F6F45)


@dessin
def rose(p):
    """Du rosé d'Anjou : la bouteille, et un verre déjà servi."""
    p.forme("M96 14 L124 14 L124 70 C124 92 148 100 148 128 L148 226 C148 236 142 240 134 240 L86 240 C78 240 72 236 72 226 L72 128 C72 100 96 92 96 70 Z", 0xE6F0E4, 1.2, ombre=0.10)
    p.lavis("M76 126 C76 110 144 110 144 126 L144 224 C144 232 140 236 134 236 L86 236 C80 236 76 232 76 224 Z", 0xF2A2A8, 215)
    p.forme("M94 10 L126 10 L126 36 L94 36 Z", 0xD98A92, 0.9)
    p.forme("M76 146 L144 146 L144 200 L76 200 Z", CREME, 0.9)
    ecrit(p, "Anjou", 110, 166, 17, BORDEAUX)
    p.lys(110, 186, 16, BORDEAUX, 0)
    p.encre("M84 60 L84 100", 1.2, c=BLANC, a=200)
    p.forme("M168 130 L226 130 C228 164 216 184 197 184 C178 184 166 164 168 130 Z", 0xEAF2EE, 1.0)
    p.lavis("M171 148 L223 148 C222 168 212 180 197 180 C182 180 172 168 171 148 Z", 0xF2A2A8, 225)
    p.encre("M197 184 L197 226 M176 230 C186 224 208 224 218 230", 1.1)


@dessin
def barbe(p):
    """Postiche : avec ses deux élastiques."""
    p.encre("M52 70 C20 60 14 24 40 16 M204 70 C236 60 242 24 216 16", 1.1, c=0x6B5A52)
    p.forme("M48 62 C80 76 100 70 128 82 C156 70 176 76 208 62 C222 120 200 190 160 222 C144 236 138 244 128 246 C118 244 112 236 96 222 C56 190 34 120 48 62 Z", 0xD9D4C8, 1.2, ombre=0.12)
    p.forme("M100 96 C112 88 144 88 156 96 C152 110 104 110 100 96 Z", 0x8A3A3A, 0.8)
    for d in ("M70 92 C74 130 86 164 104 196", "M92 112 C96 150 106 184 120 216", "M128 116 C128 160 128 196 128 232", "M164 112 C160 150 150 184 136 216", "M186 92 C182 130 170 164 152 196"):
        p.encre(d, 0.6, c=0xA8A294)
    p.forme("M84 78 C100 66 118 72 128 84 C138 72 156 66 172 78 C160 92 140 92 128 88 C116 92 96 92 84 78 Z", 0xC9C4B6, 0.9)


@dessin
def conserve_air(p):
    """Une boîte pleine de rien, avec une étiquette."""
    p.forme("M60 62 L196 62 L196 206 C196 226 60 226 60 206 Z", 0xC4CBD2, 1.2, ombre=0.12)
    p.forme(cercle(128, 62, 68, 18), 0xDDE2E6, 1.1)
    p.encre(cercle(128, 62, 54, 12), 0.6, a=150)
    p.forme(cercle(150, 60, 10, 5), ACIER, 0.7)
    p.forme("M60 96 L196 96 L196 184 C196 200 60 200 60 184 Z", 0xBFE0F2, 0.9)
    p.forme("M92 150 C78 150 76 132 92 130 C92 114 118 110 126 124 C136 112 160 118 158 134 C174 134 176 152 160 152 Z", BLANC, 0.9)
    ecrit(p, "AIR", 128, 174, 26, AZUR)
    p.encre("M72 104 L72 180", 1.4, c=BLANC, a=190)
    for x, y in ((210, 40), (226, 76), (40, 44)):
        p.encre(f"M{x - 10} {y} C{x - 4} {y - 8} {x + 4} {y + 8} {x + 10} {y}", 0.8, c=AZUR, a=190)


@dessin
def slip(p):
    """Le slip de rechange de Pierre : rouge, à pois blancs, un petit poisson brodé."""
    p.forme("M30 70 L226 70 L226 108 C196 124 164 160 152 216 L104 216 C92 160 60 124 30 108 Z", 0xD8342A, 1.2, ombre=0.10)
    p.forme("M26 62 L230 62 L230 88 L26 88 Z", BLANC, 1.1)
    for x in range(40, 224, 14):
        p.encre(f"M{x} 66 L{x} 84", 0.4, a=110)
    for x, y in ((64, 110), (100, 104), (140, 108), (180, 104), (204, 112), (84, 138), (122, 134), (160, 140), (106, 170), (144, 172), (126, 200)):
        p.lavis(cercle(x, y, 8), BLANC, 245)
    p.encre("M30 108 C60 124 92 160 104 216 M226 108 C196 124 164 160 152 216", 1.0, c=BLANC)
    # Le petit poisson, brodé par sa mère.
    p.forme("M176 136 C184 128 198 128 204 136 C198 144 184 144 176 136 Z", OR, 0.7)
    p.forme("M204 136 L214 129 L214 143 Z", OR, 0.6)
    p.point(182, 134, 1.6)


# Les deux prises qui ne vont pas dans le sac : elles n'ont leur dessin que dans le carnet de pêche (page_quetes.gd).

@dessin
def silure(p):
    """Le gros du Louet : une tête large comme une pelle, deux moustaches, et le slip de Pierre au bout de l'une."""
    p.forme("M150 146 C190 148 226 138 250 108 C248 150 238 180 208 192 C188 200 166 196 150 188 Z", 0x4C5846, 1.0, ombre=0.12)
    p.forme("M150 172 C170 186 196 186 214 172 C200 198 168 204 150 190 Z", 0x3F4A3A, 0.8)
    p.forme("M22 134 C24 98 62 80 106 84 C152 88 188 112 208 152 C192 188 152 202 106 200 C62 198 24 172 22 134 Z", 0x66735A, 1.2, ombre=0.10)
    p.lavis("M32 156 C62 190 122 198 178 178 C132 186 72 180 32 156 Z", 0xE2DEBE, 225)
    for x, y, r in ((112, 110, 10), (144, 126, 8), (92, 134, 6), (164, 154, 8), (126, 154, 5), (78, 104, 5)):
        p.lavis(cercle(x, y, r, r * 0.7), 0x424C3C, 150)
    p.encre("M24 142 C44 156 68 158 90 148", 1.2)
    p.oeil(60, 114, 6.5, (-0.3, 0.1), c=0xE9D27A)
    # Les moustaches : celle du haut porte le slip.
    p.encre("M34 126 C14 100 18 70 44 52", 1.4)
    p.encre("M38 152 C20 178 24 208 46 226", 1.1)
    p.forme("M22 26 L74 26 L74 38 C64 42 56 52 54 66 L44 66 C42 52 32 42 22 38 Z", 0xD8342A, 0.9)
    p.forme("M20 20 L76 20 L76 30 L20 30 Z", BLANC, 0.8)
    for x, y in ((34, 38), (48, 36), (62, 38), (49, 50)):
        p.lavis(cercle(x, y, 2.8), BLANC, 245)


@dessin
def chaise(p):
    """La chaise de jardin du Louet : blanche, en plastique, avec de la vase, une algue et de l'eau qui s'égoutte."""
    blanc, gris, ciel = 0xF4F2EA, 0xCDCBC0, 0xA9C4D6
    p.forme("M82 146 L98 146 L92 226 L78 226 Z", gris, 1.0)
    p.forme("M160 146 L176 146 L182 226 L168 226 Z", gris, 1.0)
    p.forme("M66 34 C96 20 160 20 190 34 L184 146 L74 146 Z", blanc, 1.2, ombre=0.10)
    for x in (92, 114, 136, 158):
        p.forme(f"M{x} 52 L{x + 11} 52 L{x + 10} 122 L{x + 1} 122 Z", ciel, 0.6)
    p.forme("M52 144 L206 144 L230 180 L30 180 Z", blanc, 1.2, ombre=0.10)
    p.forme("M30 110 L70 100 L72 116 L34 128 Z", blanc, 1.0)
    p.forme("M186 100 L226 110 L222 128 L186 116 Z", blanc, 1.0)
    p.forme("M30 126 L44 124 L42 182 L30 180 Z", gris, 0.9)
    p.forme("M214 124 L228 126 L230 180 L216 182 Z", gris, 0.9)
    p.forme("M30 180 L50 180 L44 242 L26 242 Z", blanc, 1.0)
    p.forme("M210 180 L230 180 L234 242 L216 242 Z", blanc, 1.0)
    p.lavis("M58 152 C92 148 122 162 152 154 C172 150 192 158 204 154 L216 172 L44 172 Z", 0x7A6A4A, 110)
    p.encre("M188 34 C204 14 228 22 222 42 C220 54 234 56 240 46", 1.6, c=0x6FA04A)
    for x, y in ((70, 208), (128, 202), (190, 212)):
        p.lavis(f"M{x} {y - 12} C{x + 9} {y} {x + 7} {y + 9} {x} {y + 9} C{x - 7} {y + 9} {x - 9} {y} {x} {y - 12} Z", BLEU, 235)


# --- Les marchands des quartiers (v51) ---------------------------------------------------------------------------

@dessin
def pastilles(p):
    """La boîte ronde de la pharmacie : le profil du Bon Roi sur le couvercle, le nez un peu raccourci."""
    p.forme(cercle(116, 140, 94, 90), 0xB89A4A, 1.2, ombre=0.10)
    p.forme(cercle(116, 128, 94, 90), 0xF6EBC6, 1.2)
    p.encre(cercle(116, 128, 82, 78), 0.6, c=BORDEAUX)
    p.forme("M112 82 C96 82 86 92 86 106 L74 124 L86 128 L84 138 L90 142 L88 152 C92 162 104 164 114 160 L118 180 L156 180 "
            "C150 166 150 152 154 140 C162 120 152 84 112 82 Z", BORDEAUX, 0.8)
    p.forme("M88 92 L84 62 L100 76 L112 54 L124 76 L140 58 L146 90 C128 80 106 80 88 92 Z", OR, 0.9)
    ecrit(p, "DU BON ROI", 116, 192, 13, BORDEAUX)
    for x, y in ((206, 196), (228, 168), (190, 228)):
        p.forme(cercle(x, y, 15, 12), BLANC, 0.9, ombre=0.12)


@dessin
def cremet(p):
    """Le crémet d'Anjou : un dôme de crème, démoulé de sa mousseline, et son coulis rouge."""
    p.forme(cercle(128, 206, 110, 26), 0xE8EEF2, 1.1, ombre=0.10)
    p.lavis(cercle(128, 206, 86, 17), 0xC8324A, 230)
    p.forme("M62 202 C58 122 92 80 128 80 C164 80 198 122 194 202 C170 214 86 214 62 202 Z", 0xFFFDF4, 1.2, ombre=0.10)
    for d in ("M128 82 C124 122 122 162 124 208", "M104 88 C92 126 86 166 90 206", "M152 88 C164 126 170 166 166 206"):
        p.encre(d, 0.5, a=90)
    p.lavis("M100 94 C108 80 148 80 156 94 C162 110 158 130 152 134 C148 122 142 118 138 132 C136 148 128 152 126 134 "
            "C124 120 116 120 112 134 C106 138 96 114 100 94 Z", 0xC8324A, 235)
    p.forme(cercle(128, 70, 15, 14), 0xD8344E, 0.9)
    for x, y in ((122, 66), (132, 64), (127, 74), (136, 73), (119, 75)):
        p.encre(cercle(x, y, 3.2), 0.35, a=160)
    p.forme("M128 56 C120 46 112 48 108 52 C116 56 122 58 128 56 Z", VERT, 0.7)


@dessin
def pate_prunes(p):
    """Le pâté aux prunes : une tourte dorée, sa cheminée au milieu, et une part qui montre les reines-claudes."""
    p.forme("M28 118 C28 88 228 88 228 118 L228 144 C228 178 28 178 28 144 Z", 0xC98A45, 1.2, ombre=0.12)
    p.forme(cercle(128, 116, 100, 34), 0xE8B55A, 1.2)
    p.encre(cercle(128, 116, 86, 27), 0.5, c=0xB7782E)
    for k in range(8):
        a = math.radians(22.5 + k * 45)
        p.encre(f"M{128 + math.cos(a) * 26:.0f} {115 + math.sin(a) * 9:.0f} L{128 + math.cos(a) * 76:.0f} {116 + math.sin(a) * 24:.0f}", 0.5, c=0xB7782E)
    p.forme(cercle(128, 114, 12, 5), 0x6B5A2A, 0.8)
    vapeur(p, 128, 100, 2, 16)
    # La part, devant.
    p.forme("M70 204 L196 184 L200 226 L78 244 Z", 0xAEBB48, 1.0)
    for x, y in ((98, 222), (128, 217), (158, 212), (184, 208)):
        p.forme(cercle(x, y, 12, 9, -8), 0xD3DB72, 0.6)
    p.forme("M66 196 L196 176 L200 190 L72 210 Z", 0xE8B55A, 0.9)
    p.forme("M74 238 L200 220 L202 230 L78 248 Z", 0xC98A45, 0.9)


@dessin
def crepe(p):
    """Pliée en quatre, dorée par plaques, avec sa noisette de beurre qui fond."""
    p.forme("M36 96 C92 60 176 62 224 104 L128 240 Z", 0xE9BE6E, 1.2, ombre=0.12)
    p.lavis("M36 96 C84 116 172 122 224 104 C176 62 92 60 36 96 Z", 0xF5DCA0, 235)
    p.encre("M36 96 C84 116 172 122 224 104", 0.7, c=0xB7782E)
    for x, y, rx, ry in ((104, 142, 16, 10), (152, 150, 12, 9), (126, 182, 10, 8), (172, 128, 9, 6), (86, 122, 8, 5), (130, 212, 6, 5)):
        p.lavis(cercle(x, y, rx, ry, 20), 0xB7782E, 150)
    p.forme("M110 76 L146 72 L150 94 L114 98 Z", 0xFFF2A8, 0.9)
    p.lavis("M104 98 C118 106 148 106 160 94 C152 112 116 114 104 98 Z", 0xFFF2A8, 235)
    vapeur(p, 128, 56, 3, 26)


@dessin
def kebab(p):
    """Le pain, la viande rasée, la salade, la tomate, la sauce : complet."""
    p.forme("M48 116 C52 82 92 90 102 74 C120 58 152 62 162 78 C182 70 210 88 208 116 Z", 0x7FA64A, 1.0)
    for x, y, a in ((82, 98, -20), (116, 84, 8), (152, 88, -10), (182, 100, 18)):
        tourne(p, a, x, y)
        p.forme(f"M{x - 22} {y} C{x - 12} {y - 13} {x + 12} {y - 13} {x + 22} {y} C{x + 12} {y + 9} {x - 12} {y + 9} {x - 22} {y} Z", 0x8A4B2A, 0.8, ombre=0.2)
        p.c.restore()
    for x, y in ((100, 108), (140, 104), (172, 112)):
        p.forme(cercle(x, y, 13, 9), 0xD8342A, 0.8)
        p.encre(cercle(x, y, 6, 4), 0.4, c=0xF3B0A0)
    p.encre("M66 110 C80 98 94 116 108 104 C122 94 136 116 150 106 C164 98 178 116 194 106", 1.6, c=BLANC)
    p.forme("M38 116 L218 116 C216 184 178 220 128 220 C78 220 40 184 38 116 Z", 0xE6C48A, 1.2, ombre=0.12)
    for x, y in ((74, 138), (104, 152), (140, 144), (176, 150), (196, 132), (122, 170), (160, 168)):
        p.lavis(cercle(x, y, 5, 3, 20), 0xC49A5A, 200)
    p.forme("M66 184 L190 184 L172 250 L84 250 Z", BLANC, 1.1, ombre=0.08)
    for x in (80, 110, 140, 170):
        k0, k1 = (x - 128) / 62.0, (x + 12 - 128) / 62.0
        p.lavis(f"M{x} 184 L{x + 12} 184 L{128 + k1 * 44:.0f} 250 L{128 + k0 * 44:.0f} 250 Z", 0xD8342A, 225)
    p.encre("M66 184 L190 184 L172 250 L84 250 Z", 1.1)
    vapeur(p, 128, 54, 2, 44)


@dessin
def tomate(p):
    p.forme("M128 78 C84 62 34 94 36 146 C38 198 80 232 128 232 C176 232 218 198 220 146 C222 94 172 62 128 78 Z", 0xD8342A, 1.2, ombre=0.12)
    p.encre("M84 90 C62 124 62 178 88 218", 0.5, a=60)
    p.encre("M172 90 C194 124 194 178 168 218", 0.5, a=60)
    p.lavis(cercle(80, 128, 14, 26, 24), 0xF5A08C, 190)
    p.forme("M128 86 L102 70 L112 94 L80 102 L114 110 L106 136 L128 114 L150 136 L142 110 L176 102 L144 94 L154 70 Z", 0x5E8A3A, 0.9)
    p.encre("M128 90 C126 72 130 58 140 46", 1.8, c=0x4F6F35)


@dessin
def clementine(p):
    """Une orange de poche : on en a déjà détaché deux quartiers."""
    p.forme(cercle(106, 138, 80, 74), 0xF28C1E, 1.2, ombre=0.12)
    for x, y in ((84, 110), (104, 96), (126, 118), (92, 144), (140, 152), (112, 170), (66, 160), (130, 192), (152, 122), (62, 128)):
        p.point(x, y, 1.6, 0xD8741A)
    p.lavis(cercle(72, 108, 13, 22, 28), 0xFAC27A, 190)
    p.forme(cercle(108, 68, 6, 4), 0x5E8A3A, 0.7)
    p.forme("M110 66 C126 36 162 34 180 48 C168 76 134 82 110 66 Z", 0x5E8A3A, 0.9, ombre=0.15)
    p.encre("M114 66 C136 58 158 52 176 50", 0.5)
    for x, y, a in ((186, 204, -14), (214, 168, 30)):
        tourne(p, a, x, y)
        p.forme(f"M{x - 34} {y - 8} C{x - 22} {y + 28} {x + 22} {y + 28} {x + 34} {y - 8} C{x + 14} {y + 4} {x - 14} {y + 4} {x - 34} {y - 8} Z", 0xF7A640, 1.0)
        p.encre(f"M{x - 22} {y + 4} C{x - 10} {y + 15} {x + 10} {y + 15} {x + 22} {y + 4}", 0.5, c=BLANC, a=210)
        p.c.restore()


@dessin
def poulet_roti(p):
    """Doré, luisant, les pilons en l'air, sur son plat."""
    p.forme(cercle(128, 206, 114, 26), 0xE8EEF2, 1.1, ombre=0.10)
    p.forme("M48 172 C38 122 80 84 130 84 C186 84 224 120 212 170 C206 204 58 206 48 172 Z", 0xC97A2A, 1.2, ombre=0.14)
    p.lavis("M78 124 C94 100 128 94 152 100 C124 104 98 118 86 140 C80 136 76 130 78 124 Z", 0xF0B866, 200)
    for sx in (-1, 1):
        x = 128 + sx * 58
        p.forme(f"M{x - sx * 28} 156 C{x - sx * 30} 124 {x + sx * 4} 104 {x + sx * 22} 86 L{x + sx * 38} 100 "
                f"C{x + sx * 30} 126 {x + sx * 16} 156 {x - sx * 8} 174 Z", 0xB8661E, 1.1, ombre=0.14)
        p.forme(cercle(x + sx * 33, 88, 10, 8), CREME, 0.9)
        p.forme(cercle(x + sx * 41, 80, 6, 6), CREME, 0.8)
    p.encre("M98 180 C116 190 142 190 160 180", 0.8, c=CREME)
    vapeur(p, 128, 66, 3, 30)


@dessin
def marrons(p):
    """Un cornet de papier journal, et des marrons fendus qui fument."""
    for x, y, a in ((90, 102, -14), (132, 88, 6), (170, 104, 20), (110, 122, 10), (150, 124, -8)):
        tourne(p, a, x, y)
        p.forme(f"M{x} {y - 26} C{x + 26} {y - 20} {x + 30} {y + 14} {x} {y + 22} C{x - 30} {y + 14} {x - 26} {y - 20} {x} {y - 26} Z", 0x7A4526, 1.0, ombre=0.16)
        p.encre(f"M{x - 10} {y - 10} L{x + 10} {y + 2} M{x + 9} {y - 11} L{x - 9} {y + 3}", 0.9, c=0xF3DDA8)
        p.c.restore()
    p.forme("M56 130 L200 130 L134 248 L122 248 Z", 0xECE6D6, 1.2, ombre=0.12)
    p.lavis("M84 142 L132 142 L130 158 L92 158 Z", 0x4A3426, 190)
    for y in (170, 182, 194, 206):
        w = (248 - y) * 0.52
        p.encre(f"M{128 - w + 10} {y} L{128 + w - 10} {y}", 0.45, a=120, pointille=[10, 4])
    p.encre("M142 146 L176 146 M142 156 L170 156", 0.45, a=120, pointille=[10, 4])
    vapeur(p, 128, 54, 3, 30)


@dessin
def grattage(p):
    """« Trésor d'Anjou » : trois cases à gratter. Sous la première, un navet."""
    tourne(p, -8)
    p.forme("M36 52 L220 52 L220 204 L36 204 Z", 0xF3C84A, 1.2, ombre=0.06)
    p.lavis("M44 60 L212 60 L212 102 L44 102 Z", BORDEAUX)
    ecrit(p, "TRÉSOR", 128, 74, 19, CREME)
    ecrit(p, "D'ANJOU", 128, 92, 14, OR)
    for k, x in enumerate((74, 128, 182)):
        p.forme(f"M{x - 23} 114 L{x + 23} 114 L{x + 23} 162 L{x - 23} 162 Z", CREME if k == 0 else 0xB9C0C8, 0.9)
        if k:
            p.encre(f"M{x - 14} 126 L{x + 12} 126 M{x - 12} 138 L{x + 14} 138 M{x - 14} 150 L{x + 10} 150", 0.5, c=BLANC, a=210)
    p.forme("M74 126 C88 126 92 138 86 146 C82 152 76 154 74 158 C72 154 66 152 62 146 C56 138 60 126 74 126 Z", BLANC, 0.7)
    p.lavis("M60 134 C62 126 86 126 88 134 C82 129 66 129 60 134 Z", 0xB05A9A, 235)
    p.encre("M74 126 C72 120 76 116 80 118 M74 126 C70 120 66 120 64 122", 0.7, c=0x5E8A3A)
    p.encre("M50 178 L156 178 M50 190 L132 190", 0.6, a=150)
    p.c.restore()
    p.forme(cercle(204, 214, 27, 27), OR, 1.0, ombre=0.12)
    p.lys(204, 214, 28, BORDEAUX, 0)
    for x, y in ((146, 200), (158, 212), (138, 216), (166, 226)):
        p.point(x, y, 2.2, 0x9AA2AA)


@dessin
def mirliton(p):
    """Un tube de carton, du papier en spirale, des franges au bout : cela fait « pouet »."""
    tourne(p, -28)
    p.forme("M34 110 L200 110 L200 148 L34 148 Z", 0xF3E7C0, 1.2, ombre=0.12)
    for x in range(56, 190, 30):
        p.lavis(f"M{x} 110 L{x + 15} 110 L{x + 1} 148 L{x - 14} 148 Z", 0xD8342A, 235)
    p.lavis("M34 110 L46 110 L46 148 L34 148 Z", OR)
    p.lavis("M188 110 L200 110 L200 148 L188 148 Z", OR)
    p.encre("M34 110 L200 110 L200 148 L34 148 Z", 1.1)
    p.forme(cercle(117, 129, 9, 6), NOIR, 0.7)
    for k in range(5):
        y = 113 + k * 8
        p.encre(f"M200 {y} L{224 + (k % 2) * 10} {y + (k - 2) * 6}", 1.0, c=(AZUR, OR, 0xD8342A, VERT, AZUR)[k])
    p.c.restore()
    for x, y in ((190, 40), (226, 92)):
        p.forme(cercle(x, y, 9, 7, -20), ENCRE, 0.6)
        p.encre(f"M{x + 8} {y - 2} L{x + 8} {y - 30} L{x + 20} {y - 24}", 1.1)


@dessin
def niveau(p):
    """Une règle jaune et sa bulle d'air, qui décide de ce qui est droit."""
    tourne(p, -10)
    p.forme("M16 100 L240 100 L240 158 L16 158 Z", 0xF2C12E, 1.2, ombre=0.10)
    p.lavis("M16 100 L240 100 L240 109 L16 109 Z", 0xFAE08A, 235)
    p.encre("M16 100 L240 100 L240 158 L16 158 Z", 1.2)
    p.forme("M92 115 L164 115 C173 115 173 145 164 145 L92 145 C83 145 83 115 92 115 Z", 0xCDEB8A, 0.9)
    p.encre("M115 115 L115 145 M141 115 L141 145", 0.6)
    p.forme(cercle(132, 130, 11, 8), BLANC, 0.7)
    for x in (46, 210):
        p.forme(cercle(x, 130, 17, 17), 0xE9EEF0, 0.9)
        p.forme(f"M{x - 6} 117 L{x + 6} 117 L{x + 6} 143 L{x - 6} 143 Z", 0xCDEB8A, 0.7)
        p.forme(cercle(x, 123, 4.5, 4.5), BLANC, 0.5)
    p.c.restore()
    eclat(p, 58, 62, 11)


@dessin
def cheval(p):
    """Une tête de cheval bai, de profil, la bride bleue du Génie : la caserne sur la carte, et chaque cheval laissé en ville."""
    p.forme("M66 238 C54 180 68 112 112 64 L116 28 L134 52 L150 24 L160 60 C188 86 214 130 230 164 C238 180 230 198 214 200 C202 202 194 192 186 182 "
            "C176 180 166 174 158 166 C160 196 170 218 184 238 Z", 0xB0683A, 1.2, ombre=0.14)
    # La crinière et le toupet.
    p.forme("M66 238 C54 180 68 112 112 64 L128 72 C100 112 88 170 100 238 Z", NOIR, 0.9)
    p.forme("M134 52 C148 60 154 74 148 90 C142 76 134 68 124 62 Z", NOIR, 0.8)
    for d in ("M76 200 C72 170 78 140 92 116", "M84 222 C80 190 86 160 98 136"):
        p.encre(d, 0.5, c=GRIS, a=170)
    # Le bout du nez, plus clair, la bouche et le naseau.
    p.lavis("M206 146 C220 152 232 168 232 182 C230 196 218 201 208 199 C200 196 194 188 190 180 C198 170 204 160 206 146 Z", 0xD9A77A, 220)
    p.encre("M214 200 C206 192 200 188 192 186", 0.8)
    p.forme(cercle(219, 178, 5, 4, -30), NOIR, 0.5)
    # La bride : la têtière, la muserolle, la boucle dorée, et une rêne qui part vers la main du roi.
    p.encre("M142 62 C162 94 180 118 196 136", 1.5, c=0x2F4E8A)
    p.encre("M196 136 C204 152 206 170 200 192", 1.5, c=0x2F4E8A)
    p.encre("M196 136 C184 150 174 160 164 168", 1.5, c=0x2F4E8A)
    p.forme(cercle(196, 137, 7, 7), OR, 0.8)
    p.encre("M200 192 C176 212 150 220 122 214", 1.0, c=BRUN)
    # L'œil, qui en a vu d'autres.
    p.forme(cercle(166, 98, 8, 9), NOIR, 0.6)
    p.lavis(cercle(163, 95, 2.6, 2.6), BLANC, 240)
    p.encre("M154 86 C162 80 172 82 178 90", 0.7)


# --- Les monuments que l'on visite (scripts/visites.gd) : un dessin par monument, pour la carte du livre -------------------

ARDOISE, TUFFEAU, TUFFEAU_CLAIR, BRIQUE, CHENE = 0x6D7C8E, 0xEFE0BC, 0xF6EACB, 0xB5523A, 0x5A4636


def _arc(cx, cy, r, de=0.0, a=math.pi, n=24):
    """Les points d'un arc de cercle, de la gauche vers la droite en passant par le haut."""
    return [(cx - r * math.cos(de + (a - de) * k / n), cy - r * math.sin(de + (a - de) * k / n)) for k in range(n + 1)]


@dessin
def collegiale(p):
    """Saint-Martin : l'arc où la brique et le tuffeau alternent."""
    p.forme("M38 228 L38 60 L218 60 L218 228 Z", TUFFEAU, ombre=0.1)
    for y in (84, 196):
        p.lavis(f"M38 {y} L218 {y} L218 {y + 9} L38 {y + 9} Z", BRIQUE)
        p.encre(f"M38 {y} L218 {y} M38 {y + 9} L218 {y + 9}", 0.45)
    p.forme(polygone([(82, 228)] + _arc(128, 160, 46) + [(174, 228)]), 0x33282A, 0.9)
    n = 9
    for k in range(n):
        a0, a1 = math.pi * k / n, math.pi * (k + 1) / n
        coin = [(128 - r * math.cos(a), 160 - r * math.sin(a)) for r, a in ((46, a0), (76, a0), (76, a1), (46, a1))]
        p.forme(polygone(coin), BRIQUE if k % 2 == 0 else TUFFEAU_CLAIR, 0.7)
    for x in (70, 174):
        p.forme(f"M{x} 228 L{x} 160 L{x + 12} 160 L{x + 12} 228 Z", TUFFEAU_CLAIR, 0.8)
    p.lys(128, 200, 40, OR, 0.5)


@dessin
def toussaint(p):
    """L'abbatiale Toussaint : un pignon sans voûte, coiffé d'une verrière, et un grand homme de plâtre."""
    p.forme("M40 108 L128 30 L216 108 Z", 0xBFE0EE, 0.9)
    p.encre("M84 69 L84 108 M128 30 L128 108 M172 69 L172 108 M62 89 L194 89", 0.5, c=ACIER)
    p.forme("M40 228 L40 108 L216 108 L216 228 Z", TUFFEAU, ombre=0.1)
    p.forme(cercle(150, 156, 30), AZUR, 0.9)
    for k in range(6):
        a = math.pi * k / 6
        p.encre(f"M{150 - 30 * math.cos(a):.1f} {156 - 30 * math.sin(a):.1f} L{150 + 30 * math.cos(a):.1f} {156 + 30 * math.sin(a):.1f}", 0.5, c=CREME)
    p.forme(cercle(150, 156, 8), OR, 0.6)
    p.forme("M52 228 L52 204 L104 204 L104 228 Z", 0xD9CBAA, 0.8)
    p.forme("M56 204 C56 176 100 176 100 204 Z", BLANC, 0.8)
    p.forme(cercle(78, 162, 16), BLANC, 0.8)
    p.encre("M70 160 L74 160 M82 160 L86 160 M73 170 C76 173 80 173 83 170", 0.6)


@dessin
def trinite(p):
    """La Trinité : la longue nef et son clocher à lanternon."""
    p.forme("M30 228 L30 150 L170 150 L170 228 Z", TUFFEAU, ombre=0.1)
    p.forme("M22 150 L40 112 L160 112 L178 150 Z", ARDOISE, 1.0, ombre=0.14)
    for x in (48, 86, 124):
        p.forme(f"M{x} 214 L{x} 184 C{x} 166 {x + 22} 166 {x + 22} 184 L{x + 22} 214 Z", AZUR, 0.8)
    p.forme("M160 228 L160 78 L222 78 L222 228 Z", TUFFEAU_CLAIR, 0.95, ombre=0.1)
    p.lavis("M180 138 L180 108 C180 94 202 94 202 108 L202 138 Z", NOIR)
    p.forme("M154 78 C158 42 224 42 228 78 Z", ARDOISE, 1.0, ombre=0.14)
    p.forme("M182 52 L182 32 L200 32 L200 52 Z", TUFFEAU_CLAIR, 0.8)
    p.forme("M178 32 C180 14 202 14 204 32 Z", ARDOISE, 0.9)
    p.encre("M191 18 L191 4 M185 10 L197 10", 0.8)
    p.forme("M178 228 L178 196 C178 180 204 180 204 196 L204 228 Z", CHENE, 0.9)


@dessin
def ronceray(p):
    """Le Ronceray : des arcs sans toit, l'herbe au pied, une ronce qui grimpe."""
    p.forme("M34 228 L34 100 L50 86 L60 104 L78 72 L92 96 L92 228 Z", TUFFEAU, ombre=0.1)
    p.forme("M164 228 L164 86 L180 100 L196 64 L212 92 L222 112 L222 228 Z", TUFFEAU, ombre=0.1)
    p.forme(polygone(_arc(128, 156, 52) + _arc(128, 156, 36)[::-1]), TUFFEAU_CLAIR, 0.9)
    for k in range(1, 7):
        a = math.pi * k / 7
        p.encre(f"M{128 - 36 * math.cos(a):.1f} {156 - 36 * math.sin(a):.1f} L{128 - 52 * math.cos(a):.1f} {156 - 52 * math.sin(a):.1f}", 0.45)
    for x, h in ((100, 22), (118, 30), (136, 20), (152, 26)):
        p.forme(f"M{x - 8} 228 C{x - 6} {228 - h * 0.6:.0f} {x - 10} {228 - h * 0.8:.0f} {x - 12} {228 - h} C{x - 2} {228 - h * 0.7:.0f} {x} {228 - h * 0.5:.0f} {x} 228 "
                f"C{x + 2} {228 - h * 0.6:.0f} {x + 6} {228 - h * 0.9:.0f} {x + 12} {228 - h * 0.95:.0f} C{x + 8} {228 - h * 0.5:.0f} {x + 8} {228 - h * 0.3:.0f} {x + 8} 228 Z", VERT, 0.6)
    p.encre("M44 226 C66 190 34 160 58 128 C70 112 62 98 72 86", 1.3, c=VERT)
    for x, y in ((49, 190), (52, 150), (66, 112)):
        p.forme(f"M{x} {y} C{x + 10} {y - 10} {x + 18} {y - 4} {x + 20} {y + 4} C{x + 12} {y + 6} {x + 4} {y + 6} {x} {y} Z", VERT, 0.5)
    p.forme(cercle(74, 82, 10), ROSE, 0.7)
    p.point(74, 82, 3.5, OR)


@dessin
def tour_aubin(p):
    """La tour Saint-Aubin : haute, carrée, sans flèche, avec ses clochetons."""
    p.forme("M72 228 L72 124 L86 108 L86 228 Z", 0xE4D2A8, 0.8)
    p.forme("M184 228 L184 124 L170 108 L170 228 Z", 0xE4D2A8, 0.8)
    p.forme("M84 228 L84 88 L172 88 L172 228 Z", TUFFEAU, ombre=0.12)
    p.forme("M98 88 L98 52 L158 52 L158 88 Z", TUFFEAU_CLAIR, 0.9)
    for x in (108, 134):
        p.lavis(f"M{x} 86 L{x} 68 C{x} 58 {x + 14} 58 {x + 14} 68 L{x + 14} 86 Z", NOIR)
    p.forme("M92 52 L128 28 L164 52 Z", ARDOISE, 0.9, ombre=0.14)
    for x in (78, 166):
        p.forme(f"M{x} 88 L{x} 66 L{x + 12} 66 L{x + 12} 88 Z", TUFFEAU_CLAIR, 0.8)
        p.forme(f"M{x - 4} 66 L{x + 6} 36 L{x + 16} 66 Z", ARDOISE, 0.8)
    p.lavis("M118 160 L118 124 C118 110 138 110 138 124 L138 160 Z", NOIR)
    p.encre("M84 176 L172 176", 0.5)
    p.forme("M112 228 L112 204 C112 188 144 188 144 204 L144 228 Z", CHENE, 0.9)


@dessin
def pince(p):
    """Le logis Pincé : la tourelle d'escalier, le haut toit d'ardoise, les fenêtres à croisée."""
    p.forme("M40 228 L40 118 L150 118 L150 228 Z", TUFFEAU, ombre=0.1)
    p.forme("M32 118 L60 52 L130 52 L158 118 Z", ARDOISE, 1.0, ombre=0.14)
    p.forme("M80 106 L80 80 L94 64 L108 80 L108 106 Z", TUFFEAU_CLAIR, 0.8)
    p.lavis("M88 84 L100 84 L100 104 L88 104 Z", NOIR)
    for x, y in ((54, 136), (102, 136), (54, 184)):
        p.forme(f"M{x} {y} L{x + 30} {y} L{x + 30} {y + 34} L{x} {y + 34} Z", AZUR, 0.8)
        p.encre(f"M{x + 15} {y} L{x + 15} {y + 34} M{x} {y + 14} L{x + 30} {y + 14}", 0.6, c=CREME)
    p.forme("M102 228 L102 198 C102 184 132 184 132 198 L132 228 Z", CHENE, 0.9)
    p.forme("M150 228 L150 84 L206 84 L206 228 Z", TUFFEAU_CLAIR, 0.95, ombre=0.1)
    p.forme("M142 84 L178 16 L214 84 Z", ARDOISE, 1.0, ombre=0.14)
    for y in (106, 152, 198):
        p.lavis(f"M166 {y + 8} L190 {y - 4} L190 {y + 16} L166 {y + 28} Z", NOIR)
    p.encre("M178 16 L178 3", 0.8)


# --- Les bâtiments du sud que l'on visite (v54) -------------------------------------------------------------------------------

@dessin
def aubin_pdc(p):
    """Saint-Aubin des Ponts-de-Cé : le pignon, et la charpente neuve qu'on voit encore à nu."""
    p.forme("M48 228 L48 128 L208 128 L208 228 Z", TUFFEAU, ombre=0.1)
    p.forme("M30 130 L128 36 L226 130 L206 130 L128 58 L50 130 Z", CHENE, 0.9)
    p.encre("M128 58 L128 124 M128 100 L92 126 M128 100 L164 126", 2.4, c=CHENE)
    p.forme("M40 122 L216 122 L216 134 L40 134 Z", CHENE, 0.8)
    for x in (64, 170):
        p.forme(f"M{x} 208 L{x} 172 C{x} 156 {x + 22} 156 {x + 22} 172 L{x + 22} 208 Z", AZUR, 0.8)
    p.forme("M108 228 L108 192 C108 166 148 166 148 192 L148 228 Z", CHENE, 0.9)
    p.encre("M128 174 L128 228", 0.5, c=CREME)


@dessin
def chateau_pdc(p):
    """Le château des Ponts-de-Cé : le donjon à mâchicoulis, sa tourelle, et un fanion."""
    p.forme("M56 228 L56 98 L164 98 L164 228 Z", TUFFEAU, ombre=0.12)
    p.forme("M48 98 L48 74 L172 74 L172 98 Z", TUFFEAU_CLAIR, 0.9)
    for x in range(58, 160, 22):
        p.lavis(f"M{x} 98 L{x} 88 C{x} 80 {x + 12} 80 {x + 12} 88 L{x + 12} 98 Z", NOIR)
    p.forme("M52 74 L110 24 L168 74 Z", ARDOISE, 1.0, ombre=0.14)
    p.forme("M164 228 L164 66 L208 66 L208 228 Z", TUFFEAU_CLAIR, 0.95, ombre=0.1)
    p.forme("M156 66 L186 8 L216 66 Z", ARDOISE, 1.0, ombre=0.14)
    p.lavis("M180 112 L192 112 L192 144 L180 144 Z", NOIR)
    for y in (118, 160):
        p.lavis(f"M100 {y + 24} L100 {y + 9} C100 {y} 120 {y} 120 {y + 9} L120 {y + 24} Z", NOIR)
    p.forme("M90 228 L90 208 C90 194 130 194 130 208 L130 228 Z", CHENE, 0.9)
    p.encre("M110 24 L110 4", 0.8)
    p.forme("M110 4 L132 10 L110 16 Z", ROUGE, 0.5)


@dessin
def maurille(p):
    """Saint-Maurille : une façade néogothique, sa rose, ses contreforts, et plus de clocher."""
    p.forme("M48 228 L48 116 L128 40 L208 116 L208 228 Z", TUFFEAU, ombre=0.1)
    for x in (36, 208):
        p.forme(f"M{x} 228 L{x} 132 L{x + 12} 118 L{x + 12} 228 Z", TUFFEAU_CLAIR, 0.8)
    p.forme(cercle(128, 122, 30), ROSE, 0.9)
    for k in range(6):
        a = math.pi * k / 6
        p.encre(f"M{128 - 30 * math.cos(a):.1f} {122 - 30 * math.sin(a):.1f} L{128 + 30 * math.cos(a):.1f} {122 + 30 * math.sin(a):.1f}", 0.5, c=CREME)
    p.forme(cercle(128, 122, 8), OR, 0.6)
    for x in (62, 174):
        p.forme(f"M{x} 214 L{x} 180 L{x + 10} 164 L{x + 20} 180 L{x + 20} 214 Z", AZUR, 0.8)
    p.forme("M106 228 L106 198 L128 170 L150 198 L150 228 Z", CHENE, 0.9)
    p.encre("M128 40 L128 16 M119 26 L137 26", 1.0)


@dessin
def erigne(p):
    """Saint-Pierre d'Érigné : la nef, le clocher planté sur le côté, et la clef du patron."""
    p.forme("M26 228 L26 160 L150 160 L150 228 Z", TUFFEAU, ombre=0.1)
    p.forme("M18 160 L40 120 L138 120 L158 160 Z", ARDOISE, 1.0, ombre=0.14)
    p.forme("M150 228 L150 96 L208 96 L208 228 Z", TUFFEAU_CLAIR, 0.95, ombre=0.1)
    p.lavis("M168 150 L168 126 C168 112 190 112 190 126 L190 150 Z", NOIR)
    p.forme("M142 96 L179 10 L216 96 Z", ARDOISE, 1.0, ombre=0.14)
    p.encre("M179 10 L179 0", 0.8)
    p.forme(cercle(52, 196, 14), OR, 0.8)
    p.lavis(cercle(52, 196, 6), TUFFEAU)
    p.forme("M65 192 L132 192 L132 214 L122 214 L122 202 L112 202 L112 212 L102 212 L102 200 L65 200 Z", OR, 0.7)


@dessin
def venant(p):
    """Saint-Venant de Mûrs : le clocher-porche au milieu, sa flèche, un bas-côté de chaque main."""
    for x0, x1 in ((30, 100), (156, 226)):
        p.forme(f"M{x0} 228 L{x0} 172 L{x1} 172 L{x1} 228 Z", TUFFEAU, ombre=0.1)
        p.forme(f"M{x0 + 22} 216 L{x0 + 22} 196 L{x0 + 32} 182 L{x0 + 42} 196 L{x0 + 42} 216 Z", AZUR, 0.8)
    p.forme("M22 172 L100 138 L100 172 Z", ARDOISE, 0.9, ombre=0.14)
    p.forme("M234 172 L156 138 L156 172 Z", ARDOISE, 0.9, ombre=0.14)
    p.forme("M100 228 L100 92 L156 92 L156 228 Z", TUFFEAU_CLAIR, 0.95, ombre=0.1)
    p.forme("M92 92 L128 6 L164 92 Z", ARDOISE, 1.0, ombre=0.14)
    p.lavis("M118 142 L118 120 L128 106 L138 120 L138 142 Z", NOIR)
    p.forme(cercle(128, 166, 9), AZUR, 0.7)
    p.forme("M110 228 L110 206 L128 184 L146 206 L146 228 Z", CHENE, 0.9)


# --- Deux grandes maisons, une chapelle et trois églises (v55) -----------------------------------------------------------------

@dessin
def eveche(p):
    """Le palais des évêques : le haut pignon, ses trois arcades, et une mitre en guise de girouette."""
    p.forme("M44 228 L44 122 L128 62 L212 122 L212 228 Z", TUFFEAU, ombre=0.1)
    p.forme("M28 128 L128 52 L228 128 L216 136 L128 72 L40 136 Z", ARDOISE, 1.0, ombre=0.14)
    for x in (62, 110, 158):
        p.forme(f"M{x} 172 L{x} 142 C{x} 122 {x + 36} 122 {x + 36} 142 L{x + 36} 172 Z", AZUR, 0.8)
        p.encre(f"M{x + 18} 128 L{x + 18} 172", 0.6, c=CREME)
    p.forme("M40 180 L216 180 L216 190 L40 190 Z", TUFFEAU_CLAIR, 0.7)
    p.forme("M106 228 L106 212 C106 194 150 194 150 212 L150 228 Z", CHENE, 0.9)
    p.forme("M100 58 C90 34 108 14 128 2 C148 14 166 34 156 58 Z", BLANC, 0.9, ombre=0.08)
    p.forme("M122 8 L134 8 L134 58 L122 58 Z", OR, 0.5)
    p.forme("M98 50 L158 50 L156 62 L100 62 Z", OR, 0.6)


@dessin
def museum(p):
    """Le Muséum : le long toit de l'ancien hôtel de ville, et son mammouth, qui a mis une écharpe."""
    p.forme("M20 150 L20 96 L236 96 L236 150 Z", TUFFEAU, ombre=0.1)
    p.forme("M10 98 L44 30 L212 30 L246 98 Z", ARDOISE, 1.0, ombre=0.14)
    for x in (70, 160):
        p.forme(f"M{x} 86 L{x} 62 L{x + 13} 46 L{x + 26} 62 L{x + 26} 86 Z", TUFFEAU_CLAIR, 0.7)
        p.lavis(f"M{x + 7} 84 L{x + 7} 66 L{x + 19} 66 L{x + 19} 84 Z", NOIR)
    p.forme("M58 230 L54 168 C50 122 104 104 140 112 C172 92 218 106 222 146 C226 178 214 196 208 230 L186 230 L184 204 L172 200 L166 230 L142 230 L138 206 C122 212 108 212 96 206 L88 230 Z", 0x8A5A3A, 1.0, ombre=0.16)
    p.encre("M84 146 C80 160 82 172 88 182 M112 142 C108 158 110 172 116 184 M138 146 C136 158 138 168 142 178", 0.8)
    p.encre("M214 158 C224 184 232 200 224 226 C220 238 206 236 208 226", 5.0, c=0x7A4E32)
    p.encre("M200 172 C196 206 228 222 246 196", 3.4, c=CREME)
    p.lavis(cercle(204, 136, 5), NOIR)
    p.forme("M162 112 C156 138 160 164 172 186 L190 180 C178 160 174 138 180 108 Z", ROUGE, 0.8)
    p.forme("M168 184 L160 218 L178 220 L186 182 Z", ROUGE, 0.8)
    p.encre("M166 200 L182 202", 0.8, c=CREME)


@dessin
def esviere(p):
    """La chapelle de l'Esvière : un petit pignon, son clocheton, et le lapin qui l'a fait bâtir."""
    p.forme("M34 228 L34 128 L108 60 L182 128 L182 228 Z", TUFFEAU, ombre=0.1)
    p.forme("M20 132 L108 48 L196 132 L184 140 L108 68 L32 140 Z", ARDOISE, 1.0, ombre=0.14)
    p.forme("M96 54 L96 32 L120 32 L120 54 Z", TUFFEAU_CLAIR, 0.8)
    p.forme("M88 32 L108 2 L128 32 Z", ARDOISE, 0.9)
    p.forme("M88 156 L88 118 L108 94 L128 118 L128 156 Z", AZUR, 0.8)
    p.encre("M108 98 L108 156 M88 128 L128 128", 0.6, c=CREME)
    p.forme("M58 228 L58 196 L78 174 L98 196 L98 228 Z", CHENE, 0.9)
    lapin = 0xE9DCC6
    p.forme("M160 172 C146 144 146 112 158 106 C170 108 174 140 174 168 Z", lapin, 0.9)
    p.forme("M186 168 C186 138 196 108 208 110 C218 120 212 148 200 174 Z", lapin, 0.9)
    p.lavis("M162 164 C154 144 154 124 160 118 C166 126 168 146 168 162 Z", ROSE)
    p.forme("M142 230 C132 206 146 180 168 178 C146 168 160 150 182 152 C206 154 216 168 202 180 C226 186 234 210 222 230 Z", lapin, 1.0, ombre=0.1)
    p.lavis(cercle(174, 165, 4), NOIR)
    p.lavis(cercle(194, 165, 4), NOIR)
    p.forme("M180 172 L190 172 L185 178 Z", ROSE, 0.5)
    p.forme(cercle(228, 214, 11), BLANC, 0.7)


@dessin
def madeleine(p):
    """La Madeleine : le porche, le très haut clocher, et le grand cœur d'or."""
    p.forme("M40 228 L40 160 L92 130 L164 130 L216 160 L216 228 Z", TUFFEAU, ombre=0.1)
    p.forme("M30 166 L96 118 L96 136 L40 176 Z", ARDOISE, 0.9)
    p.forme("M226 166 L160 118 L160 136 L216 176 Z", ARDOISE, 0.9)
    p.forme("M94 228 L94 86 L162 86 L162 228 Z", TUFFEAU_CLAIR, 0.95, ombre=0.1)
    p.forme("M86 88 L128 0 L170 88 Z", ARDOISE, 1.0, ombre=0.14)
    for x in (90, 166):
        p.forme(f"M{x - 7} 88 L{x} 58 L{x + 7} 88 Z", TUFFEAU_CLAIR, 0.7)
    for x in (106, 132):
        p.lavis(f"M{x} 128 L{x} 108 L{x + 9} 96 L{x + 18} 108 L{x + 18} 128 Z", NOIR)
    p.forme("M128 194 C98 172 96 142 114 140 C122 139 127 146 128 152 C129 146 134 139 142 140 C160 142 158 172 128 194 Z", OR, 0.9, ombre=0.08)
    p.forme("M108 228 L108 212 L128 196 L148 212 L148 228 Z", CHENE, 0.9)
    for x in (54, 184):
        p.forme(f"M{x} 214 L{x} 190 L{x + 9} 178 L{x + 18} 190 L{x + 18} 214 Z", ROSE, 0.7)


@dessin
def leonard(p):
    """Saint-Léonard : la coupole sur ses huit pans, la lanterne, et une chaîne brisée."""
    p.forme("M28 228 L28 158 L228 158 L228 228 Z", TUFFEAU, ombre=0.1)
    p.forme("M18 160 L44 138 L212 138 L238 160 Z", ARDOISE, 0.9)
    p.forme("M64 138 L64 100 L192 100 L192 138 Z", TUFFEAU_CLAIR, 0.9)
    for x in (76, 105, 134, 163):
        p.lavis(f"M{x} 132 L{x} 116 C{x} 106 {x + 17} 106 {x + 17} 116 L{x + 17} 132 Z", NOIR)
    p.forme("M56 102 C58 56 92 34 128 32 C164 34 198 56 200 102 Z", ARDOISE, 1.0, ombre=0.14)
    p.encre("M104 36 C92 56 88 78 88 102 M152 36 C164 56 168 78 168 102", 0.8)
    p.forme("M114 34 L114 16 L142 16 L142 34 Z", TUFFEAU_CLAIR, 0.8)
    p.forme("M108 16 L128 0 L148 16 Z", ARDOISE, 0.8)
    p.forme("M104 228 L104 200 C104 176 152 176 152 200 L152 228 Z", CHENE, 0.9)
    for x, y, a in ((44, 178, 20), (68, 188, -14), (172, 190, 16), (198, 180, -22)):
        tourne(p, a, x + 12, y + 8)
        p.encre(f"M{x} {y + 8} C{x} {y - 2} {x + 28} {y - 2} {x + 28} {y + 8} C{x + 28} {y + 18} {x} {y + 18} {x} {y + 8} Z", 2.6, c=NOIR)
        p.encre(f"M{x} {y + 8} C{x} {y - 2} {x + 28} {y - 2} {x + 28} {y + 8} C{x + 28} {y + 18} {x} {y + 18} {x} {y + 8} Z", 1.3, c=ACIER)
        p.c.restore()


@dessin
def gemmes(p):
    """Sainte-Gemmes : le clocher carré sur son rocher de schiste, et une émeraude grosse comme le poing."""
    p.forme("M8 230 L30 196 L74 188 L120 194 L176 184 L226 196 L250 230 Z", 0x5E6674, 1.0, ombre=0.16)
    p.forme("M28 198 L28 132 L134 132 L134 194 L74 190 Z", TUFFEAU, ombre=0.1)
    p.forme("M18 134 L44 92 L122 92 L142 134 Z", ARDOISE, 1.0, ombre=0.14)
    for x in (46, 84):
        p.forme(f"M{x} 182 L{x} 158 C{x} 146 {x + 18} 146 {x + 18} 158 L{x + 18} 182 Z", AZUR, 0.7)
    p.forme("M134 192 L134 62 L194 62 L194 188 L176 184 Z", TUFFEAU_CLAIR, 0.95, ombre=0.1)
    p.forme("M126 64 L164 6 L202 64 Z", ARDOISE, 1.0, ombre=0.14)
    for x in (144, 168):
        p.lavis(f"M{x} 106 L{x} 88 C{x} 78 {x + 16} 78 {x + 16} 88 L{x + 16} 106 Z", NOIR)
    p.forme("M168 150 L186 130 L222 130 L240 150 L204 196 Z", VERT, 1.0, ombre=0.1)
    p.encre("M168 150 L240 150 M186 130 L194 150 L204 196 L214 150 L222 130", 0.7, c=CREME)
    eclat(p, 190, 140, 10)


@dessin
def belligan(p):
    """Belligan : le grand toit entre ses pignons, la tour de l'escalier, et la cravate du gendre."""
    p.forme("M70 228 L70 122 L236 122 L236 228 Z", TUFFEAU, ombre=0.1)
    p.forme("M62 126 L92 40 L214 40 L244 126 Z", ARDOISE, 1.0, ombre=0.14)
    p.forme("M202 44 L202 14 L224 14 L224 60 Z", TUFFEAU_CLAIR, 0.8)
    p.forme("M112 112 L112 78 L128 58 L144 78 L144 112 Z", TUFFEAU_CLAIR, 0.8)
    p.lavis("M120 108 L120 82 L136 82 L136 108 Z", NOIR)
    for x, y in ((112, 142), (112, 186), (184, 142), (184, 186)):
        p.forme(f"M{x} {y + 30} L{x} {y} L{x + 26} {y} L{x + 26} {y + 30} Z", AZUR, 0.7)
        p.encre(f"M{x + 13} {y} L{x + 13} {y + 30} M{x} {y + 11} L{x + 26} {y + 11}", 0.9, c=CREME)
    p.forme("M20 228 L20 104 L84 104 L84 228 Z", TUFFEAU_CLAIR, 0.95, ombre=0.1)
    p.forme("M12 106 L52 14 L92 106 Z", ARDOISE, 1.0, ombre=0.14)
    p.forme("M38 126 L66 126 L60 142 L72 196 L52 222 L32 196 L44 142 Z", ROUGE, 1.0, ombre=0.12)
    p.encre("M44 142 L60 142", 0.9)
    p.encre("M40 176 L64 160 M36 198 L68 178", 1.6, c=OR)


@dessin
def baumette(p):
    """La Baumette : le couvent sur son rocher, au bord de l'eau, et la cuillère du novice."""
    p.forme("M6 232 L22 176 L62 150 L120 158 L176 146 L230 170 L250 232 Z", 0x6E6A70, 1.0, ombre=0.16)
    p.encre("M40 176 L58 214 M92 164 L98 206 M150 158 L142 202 M196 166 L210 212", 0.8)
    p.lavis("M0 226 C40 214 70 238 110 226 C150 214 190 238 256 224 L256 256 L0 256 Z", AZUR)
    p.encre("M18 238 C40 230 56 246 78 238 M120 242 C142 234 158 248 184 240", 0.9, c=CREME)
    p.forme("M26 170 L26 112 L166 112 L166 152 L120 160 L62 152 Z", TUFFEAU, ombre=0.1)
    p.forme("M16 116 L42 68 L150 68 L178 116 Z", ARDOISE, 1.0, ombre=0.14)
    p.forme("M84 70 L84 44 L106 44 L106 70 Z", TUFFEAU_CLAIR, 0.8)
    p.forme("M76 46 L95 6 L114 46 Z", ARDOISE, 0.9)
    for x in (44, 76, 108, 140):
        p.lavis(f"M{x} 148 L{x} 132 L{x + 7} 122 L{x + 14} 132 L{x + 14} 148 Z", NOIR)
    tourne(p, 16, 212, 120)
    p.forme("M206 92 L218 92 L221 206 L203 206 Z", 0xB98A52, 0.9)
    p.forme(cercle(212, 60, 25, 38), 0xC99A60, 1.0, ombre=0.1)
    p.encre("M200 40 C194 58 196 74 204 84", 0.9)
    p.c.restore()


@dessin
def chanze(p):
    """Chanzé : le cellier et sa barrique, une grappe, et le verre du roi."""
    p.forme("M16 170 L16 104 L176 104 L176 170 Z", TUFFEAU, ombre=0.1)
    p.forme("M4 108 L40 42 L152 42 L190 108 Z", ARDOISE, 1.0, ombre=0.14)
    p.forme("M78 170 L78 138 C78 122 116 122 116 138 L116 170 Z", CHENE, 0.9)
    for x, c in ((34, ROUGE), (138, OR)):
        p.forme(f"M{x} 144 L{x} 122 L{x + 22} 122 L{x + 22} 144 Z", c, 0.7)
    p.forme("M26 176 C18 196 18 214 26 236 L126 236 C134 214 134 196 126 176 Z", 0x9A6A3E, 1.0, ombre=0.14)
    p.encre("M44 176 C38 196 38 216 44 236 M108 176 C114 196 114 216 108 236", 2.4, c=NOIR)
    p.forme(cercle(76, 206, 8), CHENE, 0.7)
    for x, y in ((180, 128), (200, 124), (220, 130), (190, 146), (211, 146), (200, 164)):
        p.forme(cercle(x, y, 13), 0x6A2A56, 0.8, ombre=0.08)
    p.encre("M200 112 C200 100 208 92 220 90", 1.6, c=VERT)
    p.forme("M200 104 C180 98 172 84 178 72 C194 76 204 88 200 104 Z", VERT, 0.8)
    p.forme("M168 178 L222 178 C222 204 210 214 200 216 L200 232 L214 240 L176 240 L190 232 L190 216 C178 212 168 202 168 178 Z", OR, 1.0, ombre=0.1)
    p.lavis("M175 184 L215 184 C214 192 212 196 208 200 L181 200 C177 196 175 190 175 184 Z", 0x7A1F34)


# --- La Maison d'Adam et les souvenirs du roi ----------------------------------------------------------------

@dessin
def maison_adam(p):
    """La Maison d'Adam : son pignon pointu, ses losanges, sa tourelle et l'arbre qui la porte."""
    p.forme("M66 232 L66 176 L222 176 L222 232 Z", 0xB9824A, 1.0, ombre=0.12)
    p.forme("M58 178 L58 100 L230 100 L230 178 Z", 0xF6E6BE, 1.0)
    p.forme("M50 104 L144 8 L238 104 Z", 0xF6E6BE, 1.0)
    tourne(p, 0)
    chemin = trace("M58 178 L58 100 L144 14 L230 100 L230 178 Z")
    p.c.clipPath(chemin, skia.ClipOp.kIntersect, True)
    for k in range(-6, 14):
        x = 20 + 26 * k
        p.encre(f"M{x} 190 L{x + 110} 0 M{x + 110} 190 L{x} 0", 1.0, c=CHENE)
    p.c.restore()
    p.encre("M50 104 L144 8 L238 104", 2.2, c=CHENE)
    p.encre("M50 102 L238 102 M50 178 L238 178", 2.6, c=CHENE)
    for x, y, l in ((132, 46, 24), (100, 118, 30), (172, 118, 30)):
        p.forme(f"M{x} {y + 34} L{x} {y} L{x + l} {y} L{x + l} {y + 34} Z", AZUR, 0.8)
        p.encre(f"M{x + l / 2} {y} L{x + l / 2} {y + 34} M{x} {y + 14} L{x + l} {y + 14}", 0.9, c=CREME)
    p.forme("M96 232 L96 196 L142 196 L142 232 Z M158 232 L158 196 L204 196 L204 232 Z", OR, 0.8)
    p.encre("M119 196 L119 232 M181 196 L181 232", 0.9)
    p.forme("M22 172 L22 92 L84 92 L84 172 L70 188 L36 188 Z", 0xF6E6BE, 1.0, ombre=0.08)
    p.encre("M22 132 L84 132 M42 92 L42 172 M64 92 L64 172 M22 172 L84 172", 1.5, c=CHENE)
    p.forme("M14 94 C28 78 44 58 53 34 C62 58 78 78 92 94 Z", ARDOISE, 1.0, ombre=0.14)
    p.forme("M46 244 C52 226 50 212 34 198 L74 198 C58 212 56 226 64 244 Z", 0x8A5A32, 0.9)
    for x, y in ((28, 196), (52, 188), (78, 196), (40, 206), (66, 206)):
        p.forme(cercle(x, y, 13, 10), VERT, 0.7)
    for x, y in ((36, 192), (62, 200), (76, 190)):
        p.forme(cercle(x, y, 4.5), ROUGE, 0.5)


@dessin
def grelot(p):
    """Un grelot de laiton sur son ruban rouge, fendu d'un grand sourire."""
    p.forme("M96 62 C60 20 22 36 34 62 C44 82 76 78 104 68 Z", ROUGE, 1.0, ombre=0.1)
    p.forme("M160 62 C196 20 234 36 222 62 C212 82 180 78 152 68 Z", ROUGE, 1.0, ombre=0.1)
    p.forme("M106 72 C74 104 60 118 50 138 L78 136 L82 158 C98 128 112 104 126 80 Z", 0x9C2A36, 0.9)
    p.forme(cercle(128, 60, 17, 15), 0x9C2A36, 0.9)
    p.encre(cercle(128, 84, 15, 13), 2.0, c=0x9A6A20)
    p.forme(cercle(132, 164, 76, 74), OR, 1.2, ombre=0.16)
    p.forme("M60 150 C96 164 168 164 206 150 L207 168 C168 182 96 182 57 168 Z", 0xD99A2C, 0.8)
    p.encre("M132 188 L132 232", 3.2, c=NOIR)
    for x, y in ((132, 184), (108, 224), (156, 224)):
        p.lavis(cercle(x, y, 9), NOIR)
    p.encre("M108 224 C118 234 146 234 156 224", 2.6, c=NOIR)
    eclat(p, 92, 122, 17)
    p.encre("M226 118 C234 128 238 140 238 152 M236 100 C250 114 254 134 254 150", 1.2)


@dessin
def plume_paon(p):
    """Une plume de paon, coincée longtemps dans une flûte : l'oeil est bleu, et très content de lui."""
    tourne(p, 32)
    p.encre("M128 250 C126 200 128 150 128 96", 2.2, c=0x8C7A3C)
    for k in range(13):
        y = 232 - 11 * k
        l = 26 + 3.4 * k
        for s in (-1, 1):
            p.encre(f"M128 {y} C{128 + s * l * 0.5} {y - 8} {128 + s * l * 0.9} {y - 22} {128 + s * l} {y - 40}", 1.5, c=(VERT, 0x3F8F86, 0x86A544)[k % 3])
    p.forme("M128 160 C74 150 66 84 92 46 C104 26 118 12 128 4 C138 12 152 26 164 46 C190 84 182 150 128 160 Z", 0x5FA06A, 1.0, ombre=0.1)
    p.forme(cercle(128, 90, 38, 46), 0xC79A3C, 0.8)
    p.forme(cercle(128, 96, 28, 34), 0x2F8FA8, 0.7)
    p.forme("M128 126 C104 118 104 90 118 80 L128 90 L138 80 C152 90 152 118 128 126 Z", 0x243A86, 0.7)
    eclat(p, 116, 92, 9)
    p.c.restore()


@dessin
def grains_mais(p):
    """Trois grains de maïs, dont un déjà goûté."""
    for x, y, r, t in ((84, 96, -18, 1.0), (170, 108, 22, 1.0), (124, 182, 4, 1.05)):
        p.c.save()
        p.c.translate(x, y)
        p.c.rotate(r)
        p.c.scale(t, t)
        p.forme("M0 52 C-20 46 -46 10 -44 -18 C-42 -46 -18 -52 0 -46 C18 -52 42 -46 44 -18 C46 10 20 46 0 52 Z", 0xF2B92E, 1.1, ombre=0.12)
        p.forme("M0 50 C-10 46 -18 26 -16 12 C-10 4 10 4 16 12 C18 26 10 46 0 50 Z", CREME, 0.8)
        p.encre("M-24 -30 C-14 -38 -6 -38 0 -32 C6 -38 14 -38 24 -30", 1.0, c=0xC98A1E)
        eclat(p, -24, -14, 9)
        p.c.restore()
    p.encre("M40 224 L52 214 M206 206 L218 216 M214 192 L228 192 M36 196 L22 198", 1.2)


@dessin
def paillette(p):
    """Une paillette bleue, grande comme un ongle, qui se prend pour un trésor."""
    p.encre("M128 128 L128 18 M128 128 L128 238 M128 128 L18 128 M128 128 L238 128 M128 128 L52 52 M128 128 L204 52 M128 128 L52 204 M128 128 L204 204", 1.4, c=0x8FC4E8)
    p.forme(cercle(128, 128, 66), 0x3D78C8, 1.2, ombre=0.1)
    p.forme(cercle(128, 128, 50), 0x7FB6EC, 0.8)
    p.forme(cercle(128, 98, 9), CREME, 0.9)
    p.encre("M96 144 C108 164 148 164 160 144", 1.4, c=0x24508E)
    eclat(p, 100, 116, 20)
    eclat(p, 166, 158, 13)
    for x, y, r in ((46, 86, 9), (214, 98, 7), (74, 218, 8), (196, 226, 10), (184, 28, 7)):
        eclat(p, x, y, r + 6)
        p.encre(f"M{x - r} {y} L{x + r} {y} M{x} {y - r} L{x} {y + r}", 0.8, c=0x3D78C8)


@dessin
def souvenir(p):
    """Un souvenir du roi : un tambour à broder, une couronne au point de croix, et l'aiguille qui n'a pas fini."""
    p.forme(cercle(116, 138, 98), 0xB9824A, 1.2, ombre=0.14)
    p.forme(cercle(116, 138, 82), 0xF7EBCB, 0.9)
    p.forme("M100 34 L104 20 L128 20 L132 34 Z", OR, 0.9)
    for y in range(74, 206, 12):
        l = math.sqrt(max(80 ** 2 - (y - 138) ** 2, 0)) - 5
        p.encre(f"M{116 - l} {y} L{116 + l} {y}", 0.35, c=0xCDB88A)
    p.forme("M66 164 L58 104 L88 132 L116 90 L144 132 L174 104 L166 164 Z", OR, 1.0, ombre=0.08)
    p.encre("M68 152 L164 152", 1.2, c=0xA8741E, pointille=(7, 5))
    for x, y in ((58, 102), (116, 88), (174, 102)):
        p.forme(cercle(x, y, 7), ROUGE, 0.7)
    for x in (92, 116, 140):
        p.encre(f"M{x - 5} 134 L{x + 5} 144 M{x + 5} 134 L{x - 5} 144", 1.1, c=ROUGE)
    p.encre("M70 180 C92 172 104 190 124 180 C140 172 152 184 162 178 C186 166 196 150 206 128", 1.6, c=0x33589E)
    p.c.save()
    p.c.rotate(24, 214, 100)
    p.forme("M210 176 L206 40 C206 28 222 28 222 40 L218 176 L214 196 Z", ACIER, 0.9)
    p.encre("M214 38 L214 58", 1.8, c=NOIR)
    p.c.restore()


@dessin
def diagramme_portail(p):
    """Le patron du portail : du papier de soie plié en quatre, une ogive en pointillé, cinq ronds à remplir, et les ciseaux de la dame."""
    tourne(p, -7)
    p.forme("M34 26 L214 26 L214 214 L196 232 L34 232 Z", 0xEAD9AE, 1.1, ombre=0.07)
    p.forme("M214 214 L196 214 L196 232 Z", 0xCDB47C, 0.8)
    p.encre("M34 129 L214 129 M124 26 L124 232", 0.5, c=0xB79A5E, a=190)
    p.encre("M66 220 L66 128 C66 84 92 56 124 38 C156 56 182 84 182 128 L182 220", 1.7, c=ROUGE, pointille=(12, 7))
    p.encre("M84 220 L84 132 C84 98 102 74 124 60 C146 74 164 98 164 132 L164 220", 1.2, c=0x33589E, pointille=(4, 5))
    p.encre("M66 220 L182 220", 1.7, c=ROUGE, pointille=(12, 7))
    for k, (x, y) in enumerate(((75, 172), (77, 112), (124, 48), (171, 112), (173, 172))):
        p.forme(cercle(x, y, 13), (0xC23B3B, 0x3A72B8, 0x7A55B0, CREME, CREME)[k], 0.9)
        if k > 2:
            p.encre(cercle(x, y, 7), 0.6, c=0x9A8150, pointille=(3, 3))
        else:
            p.lavis(cercle(x - 4, y - 4, 3.4), BLANC, 190)
    p.encre("M124 106 L124 196 M124 104 L117 116 M124 104 L131 116 M124 198 L117 186 M124 198 L131 186", 1.1, c=0x33589E)       # le droit-fil
    for x in range(44, 206, 16):
        p.encre(f"M{x} 32 L{x} {40 if (x - 44) % 48 else 45}", 0.7)
    p.c.restore()
    tourne(p, 38, 196, 188)
    p.forme("M188 190 L182 104 C182 96 190 96 193 104 L200 186 Z", ACIER, 0.9)
    p.forme("M204 190 L212 104 C212 96 204 96 200 104 L192 186 Z", 0xC4CCD6, 0.9)
    p.forme(cercle(196, 180, 6), OR, 0.8)
    for x in (178, 214):
        p.encre(cercle(x, 212, 16, 21), 2.9, c=ENCRE)
        p.encre(cercle(x, 212, 16, 21), 1.7, c=ROUGE)
    p.c.restore()


@dessin
def ticket_vierge(p):
    """Un billet du Tram Z : le Z y est, la destination non."""
    tourne(p, 10)
    pts = [(22, 72), (234, 72)] + [(234 - (7 if k % 2 else 0), 72 + 112 * k / 8) for k in range(1, 8)] + [(234, 184), (22, 184)] + [(22 + (7 if k % 2 else 0), 184 - 112 * k / 8) for k in range(1, 8)]
    p.forme(polygone(pts), 0xFFF1CE, 1.1, ombre=0.05)
    p.lavis("M32 82 L98 82 L98 174 L32 174 Z", 0x2E3B78)
    p.encre("M46 96 L84 96 L46 158 L84 158", 3.6, c=OR)
    for x, y, r in ((40, 88, 5), (92, 126, 6), (42, 128, 4), (90, 90, 4)):
        eclat(p, x, y, r)
    p.encre("M104 78 L104 178", 0.8, c=0x9A8150, pointille=(5, 5))
    ecrit(p, "UN TRAJET", 166, 98, 17, 0x2E3B78)
    p.encre("M116 128 L218 128", 1.2, c=ENCRE, pointille=(3, 5))
    ecrit(p, "?", 167, 119, 22, 0xC23B3B)
    p.encre("M116 146 L196 146 M116 158 L176 158", 0.6, a=150)
    p.encre(cercle(206, 160, 15), 1.3, c=0xC23B3B, a=190)
    p.encre("M206 160 L206 150 M206 160 L198 164", 1.1, c=0xC23B3B, a=190)
    p.c.restore()


@dessin
def ticket_composte(p):
    """Le même, passé sous la dent du vieux composteur : 1456, un tampon violet et une bouchée en moins."""
    tourne(p, -8)
    pts = [(22, 72), (150, 72), (156, 88), (166, 80), (174, 92), (184, 84), (190, 72), (234, 72)] + [(234 - (7 if k % 2 else 0), 72 + 112 * k / 8) for k in range(1, 8)]
    pts += [(234, 184), (22, 184)] + [(22 + (7 if k % 2 else 0), 184 - 112 * k / 8) for k in range(1, 8)]
    p.forme(polygone(pts), 0xFFF1CE, 1.1, ombre=0.05)
    p.lavis("M32 82 L98 82 L98 174 L32 174 Z", 0x2E3B78)
    p.encre("M46 96 L84 96 L46 158 L84 158", 3.6, c=OR)
    p.encre("M104 78 L104 178", 0.8, c=0x9A8150, pointille=(5, 5))
    ecrit(p, "1456", 162, 130, 34, 0xC23B3B)
    p.encre("M116 146 L212 146 M116 160 L176 160", 0.6, a=150)
    p.encre(cercle(200, 156, 20), 1.6, c=0x7A3FA0, a=210)
    p.encre(cercle(200, 156, 14), 0.8, c=0x7A3FA0, a=180)
    p.encre("M192 156 L198 163 L209 149", 1.6, c=0x7A3FA0, a=210)
    p.c.restore()


@dessin
def alliance_pigeons(p):
    """Une plume de pigeon en travers d'un accord plein de traces de pattes, avec la cocarde du syndicat."""
    tourne(p, -6)
    p.forme("M52 44 L196 44 L204 60 L196 212 L60 212 L52 196 Z", 0xFFF1CE, 1.1, ombre=0.06)
    p.encre("M72 68 L176 68 M72 84 L160 84 M72 100 L170 100", 0.8, a=120)
    for x, y, g in ((84, 134, 0.2), (118, 150, -0.3), (88, 178, 0.1), (152, 128, 0.4)):
        for d in (-0.55, 0.0, 0.55):
            p.encre("M%d %d L%d %d" % (x, y, x + 15 * math.sin(g + d), y - 15 * math.cos(g + d)), 1.5, c=0x7A3FA0, a=190)
        p.encre("M%d %d L%d %d" % (x, y, x - 8 * math.sin(g), y + 8 * math.cos(g)), 1.5, c=0x7A3FA0, a=190)
    p.c.restore()
    tourne(p, 24)
    p.forme("M128 18 C160 50 168 104 154 160 L134 186 L122 186 L104 160 C92 108 100 52 128 18 Z", 0x8FA3C4, 1.2)
    p.forme("M128 18 C146 36 156 62 160 92 L128 104 L99 92 C101 62 112 36 128 18 Z", 0x4A5A86, 0.7)
    p.encre("M128 30 L128 234", 2.2, c=CREME)
    for k in range(6):
        y = 74 + 18 * k
        p.encre("M128 %d L%d %d M128 %d L%d %d" % (y + 14, 150 - k, y, y + 14, 106 + k, y), 0.7, a=120)
    p.c.restore()
    p.forme("M170 186 L160 236 L176 226 L186 240 L190 188 Z", ROUGE, 0.9)
    p.forme(cercle(178, 172, 27), ROUGE, 1.1)
    p.forme(cercle(178, 172, 18), CREME, 0.7)
    p.forme(cercle(178, 172, 9), AZUR, 0.6)


CASE, COLONNES, FINE = 256, 9, 192


def planche(e, marge=0.94):
    rangs = math.ceil(len(DESSINS) / COLONNES)
    s = skia.Surface(int(COLONNES * CASE * e), int(rangs * CASE * e))
    c = s.getCanvas()
    c.clear(0)
    c.scale(e, e)
    for k, nom in enumerate(DESSINS):
        c.save()
        c.translate((k % COLONNES + 0.5) * CASE, (k // COLONNES + 0.5) * CASE)
        c.scale(marge, marge)
        c.translate(-128, -128)
        DESSINS[nom](Plume(c, 5.0))
        c.restore()
    return s


def main():
    if sys.argv[1] == "--planche":
        s = planche(0.72)
        t = skia.Surface(s.width(), s.height())
        t.getCanvas().clear(couleur(0xF0E2C0))
        t.getCanvas().drawImage(s.makeImageSnapshot(), 0, 0)
        t.makeImageSnapshot().save(sys.argv[2], skia.kJPEG if sys.argv[2].endswith("jpg") else skia.kPNG)
        return
    d = os.path.join(sys.argv[1], "interface")
    planche(FINE / CASE).makeImageSnapshot().save(os.path.join(d, "objets.png"), skia.kPNG)
    with open(os.path.join(d, "objets.json"), "w", encoding="utf-8") as f:
        json.dump({"case": FINE, "colonnes": COLONNES, "noms": list(DESSINS)}, f, ensure_ascii=False)


if __name__ == "__main__":
    main()
