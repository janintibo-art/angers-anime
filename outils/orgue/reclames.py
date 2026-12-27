"""Les réclames que Clovis Click a cachées dans l'orgue (quête 6) : dix fenêtres, criardes comme il faut. Tout y est inventé.

    python3 outils/orgue/reclames.py textures/reclames.webp

Une planche de quatre colonnes sur trois rangs, cases de 480 x 320 (scripts/reclames.gd).
"""
import math
import os
import sys

import skia

ICI = os.path.dirname(os.path.abspath(__file__))
PROJET = os.path.join(ICI, "..", "..")
L, H, COLS, RANGS = 480, 320, 4, 3
ROSE, MENTHE, JAUNE, NUIT, BLANC, ROUGE, BLEU, VIOLET = 0xFFF23CB4, 0xFF2FE6C4, 0xFFFFE23C, 0xFF231A3E, 0xFFFFFFFF, 0xFFE8283C, 0xFF3C7CF0, 0xFF7A3CE0
GROSSE = skia.Typeface.MakeFromFile(os.path.join(PROJET, "polices", "titres.ttf"))
FINE = skia.Typeface.MakeFromFile(os.path.join(PROJET, "interface", "AlegreyaSans-Bold.ttf"))


def plein(couleur, **o):
    return skia.Paint(AntiAlias=True, Color=couleur, **o)


def trait(couleur, gros):
    return skia.Paint(AntiAlias=True, Color=couleur, Style=skia.Paint.kStroke_Style, StrokeWidth=gros, StrokeJoin=skia.Paint.kRound_Join, StrokeCap=skia.Paint.kRound_Cap)


def boite(c, x, y, l, h, couleur, r=10, bord=None, gros=4):
    q = skia.Rect.MakeXYWH(x, y, l, h)
    c.drawRoundRect(q, r, r, plein(couleur))
    if bord:
        c.drawRoundRect(q, r, r, trait(bord, gros))


def degrade(c, x, y, l, h, c1, c2, r=0):
    e = plein(BLANC)
    e.setShader(skia.GradientShader.MakeLinear([(x, y), (x + l * 0.3, y + h)], [c1, c2]))
    c.drawRoundRect(skia.Rect.MakeXYWH(x, y, l, h), r, r, e)


def ecrire(c, texte, x, y, taille, couleur=BLANC, police=None, bord=None, gros=7, large=None, au="milieu", penche=0.0):
    """Un texte, serré pour tenir dans `large` ; `y` : sa ligne de base."""
    p = police or GROSSE
    f = skia.Font(p, taille)
    f.setEdging(skia.Font.Edging.kAntiAlias)
    w = f.measureText(texte)
    if large and w > large:
        f = skia.Font(p, taille * large / w)
        w = large
    c.save()
    c.translate(x, y)
    c.rotate(penche)
    x0 = -w / 2 if au == "milieu" else (0 if au == "gauche" else -w)
    b = skia.TextBlob.MakeFromString(texte, f)
    if bord:
        c.drawTextBlob(b, x0, 0, trait(bord, gros))
    c.drawTextBlob(b, x0, 0, plein(couleur))
    c.restore()


def eclat(c, x, y, r, couleur, texte, texte2="", n=14, penche=-10):
    """Une étoile de promotion."""
    p = skia.Path()
    for k in range(2 * n):
        a, q = math.pi * k / n, r if k % 2 == 0 else r * 0.80
        (p.moveTo if k == 0 else p.lineTo)(x + q * math.sin(a), y - q * math.cos(a))
    p.close()
    c.drawPath(p, trait(NUIT, 7))
    c.drawPath(p, plein(couleur))
    ecrire(c, texte, x, y + (0 if texte2 else 9), r * 0.46, BLANC, bord=NUIT, gros=6, large=r * 1.5, penche=penche)
    if texte2:
        ecrire(c, texte2, x + 4, y + r * 0.42, r * 0.36, JAUNE, bord=NUIT, gros=5, large=r * 1.45, penche=penche)


def bouton(c, x, y, l, texte, couleur=MENTHE, encre=NUIT, h=48):
    boite(c, x - l / 2, y + 5, l, h, 0xFF000000 | (couleur & 0xFEFEFE) >> 1, 14)
    boite(c, x - l / 2, y, l, h, couleur, 14, NUIT, 4)
    ecrire(c, texte, x, y + h * 0.68, h * 0.52, encre, large=l - 26)


def rayons(c, x, y, c1, c2, n=18):
    c.drawRect(skia.Rect.MakeXYWH(0, 34, L, H - 34), plein(c1))
    c.save()
    c.clipRect(skia.Rect.MakeXYWH(0, 34, L, H - 34))
    for k in range(n):
        a = math.tau * k / n
        p = skia.Path()
        p.moveTo(x, y)
        p.lineTo(x + 700 * math.cos(a), y + 700 * math.sin(a))
        p.lineTo(x + 700 * math.cos(a + math.pi / n), y + 700 * math.sin(a + math.pi / n))
        p.close()
        c.drawPath(p, plein(c2))
    c.restore()


def fenetre(c, titre, barre=ROSE):
    """Le bandeau du haut, et la croix qui ne ferme rien."""
    c.drawRect(skia.Rect.MakeXYWH(0, 0, L, 36), plein(barre))
    c.drawRect(skia.Rect.MakeXYWH(0, 0, L, 12), plein(0x40FFFFFF))
    ecrire(c, titre, 14, 26, 20, BLANC, FINE, au="gauche", large=L - 80)
    boite(c, L - 40, 5, 32, 26, ROUGE, 6, BLANC, 2.5)
    for s in (1, -1):
        c.drawLine(L - 24 - 6, 18 - 6 * s, L - 24 + 6, 18 + 6 * s, trait(BLANC, 4))
    c.drawRect(skia.Rect.MakeXYWH(2.5, 2.5, L - 5, H - 5), trait(NUIT, 5))


def coeur(c, x, y, r, couleur):
    p = skia.Path()
    p.moveTo(x, y + r * 0.9)
    p.cubicTo(x - r * 1.5, y - r * 0.1, x - r * 0.8, y - r * 1.1, x, y - r * 0.35)
    p.cubicTo(x + r * 0.8, y - r * 1.1, x + r * 1.5, y - r * 0.1, x, y + r * 0.9)
    c.drawPath(p, trait(NUIT, 6))
    c.drawPath(p, plein(couleur))


def etoile5(c, x, y, r, couleur):
    p = skia.Path()
    for k in range(10):
        a, q = math.pi * k / 5, r if k % 2 == 0 else r * 0.42
        (p.moveTo if k == 0 else p.lineTo)(x + q * math.sin(a), y - q * math.cos(a))
    p.close()
    c.drawPath(p, trait(NUIT, 4))
    c.drawPath(p, plein(couleur))


def diablotin(c, x, y, r, couleur, raye=False):
    """Un péché : une boule cornue, l'air content de lui."""
    for s in (1, -1):
        p = skia.Path()
        p.moveTo(x + s * r * 0.35, y - r * 0.80)
        p.lineTo(x + s * r * 0.95, y - r * 1.45)
        p.lineTo(x + s * r * 0.86, y - r * 0.45)
        p.close()
        c.drawPath(p, trait(NUIT, 5))
        c.drawPath(p, plein(couleur))
    c.drawCircle(x, y, r, trait(NUIT, 6))
    c.drawCircle(x, y, r, plein(couleur))
    for s in (1, -1):
        c.drawCircle(x + s * r * 0.36, y - r * 0.12, r * 0.22, plein(BLANC))
        c.drawCircle(x + s * r * 0.32, y - r * 0.08, r * 0.11, plein(NUIT))
        c.drawLine(x + s * r * 0.60, y - r * 0.55, x + s * r * 0.16, y - r * 0.36, trait(NUIT, 4))
    q = skia.Path()
    q.addArc(skia.Rect.MakeXYWH(x - r * 0.45, y - r * 0.15, r * 0.9, r * 0.75), 20, 140)
    c.drawPath(q, trait(NUIT, 4))
    if raye:
        c.drawCircle(x, y, r * 1.25, trait(ROUGE, 9))
        c.drawLine(x - r * 0.88, y + r * 0.88, x + r * 0.88, y - r * 0.88, trait(ROUGE, 9))


def indulgence(c):
    rayons(c, 150, 175, 0xFFFF7ACB, 0xFFFF9AD8)
    ecrire(c, "INDULGENCE", 240, 92, 58, JAUNE, bord=NUIT, gros=11, large=430)
    ecrire(c, "PREMIUM™", 240, 142, 50, BLANC, bord=NUIT, gros=11, large=330)
    ecrire(c, "Vos péchés effacés en un clic !", 240, 180, 27, NUIT, FINE, large=420)
    diablotin(c, 84, 244, 36, 0xFFB03CE0, True)
    bouton(c, 236, 216, 190, "9,99 € le péché", JAUNE)
    eclat(c, 398, 246, 60, ROUGE, "LE DIXIÈME", "OFFERT")
    fenetre(c, "clovis.click / salut éternel")


def famille(c):
    rayons(c, 240, 330, 0xFF2FC8E6, 0xFF52D8F0, 14)
    ecrire(c, "PACK FAMILLE", 240, 98, 60, BLANC, bord=NUIT, gros=11, large=430)
    for k, teinte in enumerate((ROUGE, VIOLET, MENTHE, 0xFFF08A2C, 0xFF5AC83C, BLEU, ROSE)):
        diablotin(c, 60 + 60 * k, 162 + (6 if k % 2 else -4), 22, teinte)
    ecrire(c, "Sept péchés capitaux", 240, 226, 32, NUIT, large=420)
    ecrire(c, "pour le prix de cinq", 164, 256, 25, NUIT, FINE, large=250)
    bouton(c, 360, 240, 190, "J'EN PROFITE", ROSE, BLANC, 52)
    fenetre(c, "Offre réservée aux familles nombreuses", BLEU)


def sonnerie(c):
    degrade(c, 0, 34, L, H - 34, 0xFF4A2AA8, 0xFF1E1240)
    for k in range(7):                                # des tuyaux, comme une façade d'orgue
        h = (150, 178, 200, 214, 200, 178, 150)[k]
        x = 34 + 25 * k
        degrade(c, x, 292 - h, 20, h, 0xFFFFF0B0, 0xFFC8862A, 6)
        c.drawRoundRect(skia.Rect.MakeXYWH(x, 292 - h, 20, h), 6, 6, trait(NUIT, 4))
        boite(c, x + 4, 292 - 58, 12, 14, NUIT, 3)
    ecrire(c, "ORGUE", 344, 92, 56, JAUNE, bord=NUIT, gros=10, large=230)
    ecrire(c, "PREMIUM", 344, 134, 42, MENTHE, bord=NUIT, gros=10, large=230)
    ecrire(c, "Sonnerie « Toccata »", 344, 174, 25, BLANC, FINE, large=230)
    ecrire(c, "Vos voisins vont vous adorer.", 344, 200, 19, 0xFFD8CCFF, FINE, large=230)
    bouton(c, 344, 222, 180, "2,99 €", ROSE, BLANC, 56)
    fenetre(c, "Votre téléphone mérite une nef", VIOLET)


def collection(c):
    c.drawRect(skia.Rect.MakeXYWH(0, 34, L, H - 34), plein(0xFFFFF6D8))
    for y in range(34, H, 26):
        for x in range(0, L, 26):
            c.drawCircle(x + (13 if (y // 26) % 2 else 0), y, 3.2, plein(0x30F23CB4))
    ecrire(c, "PRESQUE !", 240, 92, 56, ROSE, bord=NUIT, gros=10, large=380)
    ecrire(c, "Votre collection de péchés est complète à", 240, 126, 24, NUIT, FINE, large=430)
    boite(c, 40, 142, 400, 40, 0xFFE8DCC0, 18, NUIT, 5)
    degrade(c, 45, 147, 334, 30, ROSE, ROUGE, 14)
    ecrire(c, "86 %", 214, 172, 28, BLANC, bord=NUIT, gros=6)
    ecrire(c, "Il vous manque : la gourmandise.", 240, 216, 27, NUIT, FINE, large=430)
    bouton(c, 240, 236, 260, "La goûter", JAUNE)
    fenetre(c, "Attrapez-les tous", 0xFFF08A2C)


def cookies(c):
    degrade(c, 0, 34, L, H - 34, 0xFFFFE8B8, 0xFFF2B86A)
    c.drawCircle(100, 178, 66, trait(NUIT, 7))
    c.drawCircle(100, 178, 66, plein(0xFFD8954A))
    for x, y in ((76, 154), (120, 150), (98, 184), (66, 196), (134, 196), (104, 222), (142, 170)):
        c.drawCircle(x, y, 9, plein(0xFF5A2E1A))
    c.drawOval(skia.Rect.MakeXYWH(50, 82, 100, 28), trait(NUIT, 13))
    c.drawOval(skia.Rect.MakeXYWH(50, 82, 100, 28), trait(JAUNE, 7))
    ecrire(c, "COOKIES", 326, 100, 54, 0xFFC8502E, bord=NUIT, gros=10, large=270)
    ecrire(c, "Acceptez-les.", 326, 140, 28, NUIT, FINE, large=270)
    ecrire(c, "Ils ont été bénis.", 326, 172, 28, NUIT, FINE, large=270)
    bouton(c, 262, 206, 120, "AMEN", MENTHE)
    bouton(c, 396, 206, 130, "TOUT AMEN", ROSE, BLANC)
    ecrire(c, "Refuser (3 h de formulaire)", 326, 290, 18, 0xFF8A6A4A, FINE, large=270)
    fenetre(c, "Nous respectons votre âme privée", 0xFFC8502E)


def millionieme(c):
    rayons(c, 240, 180, 0xFFFFD42C, 0xFFFFEA7A, 16)
    for k in range(34):
        x, y, a = (k * 97 + 31) % L, 44 + (k * 61 + 17) % 262, (k * 47) % 180
        c.save()
        c.translate(x, y)
        c.rotate(a)
        c.drawRect(skia.Rect.MakeXYWH(-6, -3, 12, 6), plein((ROSE, MENTHE, BLEU, ROUGE, VIOLET)[k % 5]))
        c.restore()
    ecrire(c, "FÉLICITATIONS !", 240, 96, 52, ROUGE, bord=BLANC, gros=11, large=430)
    ecrire(c, "Vous êtes le", 240, 132, 27, NUIT, FINE)
    ecrire(c, "1 000 000", 226, 200, 72, ROSE, bord=NUIT, gros=13, large=330)
    ecrire(c, "e", 402, 166, 36, ROSE, bord=NUIT, gros=9)
    ecrire(c, "pécheur !", 240, 236, 34, NUIT, large=300)
    bouton(c, 240, 250, 260, "Réclamer mon lot", MENTHE)
    fenetre(c, "Ceci n'est pas une blague (c'est une réclame)", ROUGE)


def absolution(c):
    degrade(c, 0, 34, L, H - 34, 0xFF12C8A8, 0xFF0A7A8A)
    ecrire(c, "ABSOLUTION PRO", 240, 94, 52, BLANC, bord=NUIT, gros=10, large=430)
    for k, texte in enumerate(("Zéro pénitence", "Zéro remords", "Livrée en 24 h")):
        y = 134 + 34 * k
        c.drawCircle(56, y - 9, 13, plein(JAUNE))
        c.drawLine(49, y - 9, 54, y - 3, trait(NUIT, 4))
        c.drawLine(54, y - 3, 64, y - 16, trait(NUIT, 4))
        ecrire(c, texte, 80, y, 30, BLANC, FINE, au="gauche")
    for k in range(5):
        etoile5(c, 316 + 32 * k, 134, 15, JAUNE)
    ecrire(c, "« Je recommence", 380, 176, 23, BLANC, FINE)
    ecrire(c, "dès demain ! »", 380, 202, 23, BLANC, FINE)
    bouton(c, 240, 236, 300, "Essai gratuit : 3 péchés", JAUNE)
    fenetre(c, "Le salut, version professionnelle", 0xFF0A7A8A)


def mise_a_jour(c):
    c.drawRect(skia.Rect.MakeXYWH(0, 34, L, H - 34), plein(0xFF2A5AD8))
    c.save()
    c.translate(82, 176)
    for k in range(10):
        a = math.tau * k / 10
        c.drawCircle(40 * math.sin(a), -40 * math.cos(a), 5 + 0.6 * k, plein((0x40 + 18 * k) << 24 | 0xFFFFFF))
    c.restore()
    ecrire(c, "VOTRE ÂME", 306, 104, 46, BLANC, large=310)
    ecrire(c, "est en cours de mise à jour.", 306, 140, 26, BLANC, FINE, large=310)
    ecrire(c, "Ne pas éteindre.", 306, 172, 26, JAUNE, FINE, large=310)
    boite(c, 156, 196, 300, 26, 0xFF14347E, 12, BLANC, 3)
    boite(c, 160, 200, 97, 18, MENTHE, 9)
    ecrire(c, "Péché 33 sur 100", 306, 250, 21, 0xFFC8D8FF, FINE)
    ecrire(c, "Redémarrage prévu : au Jugement dernier.", 240, 294, 20, 0xFFC8D8FF, FINE, large=440)
    fenetre(c, "Mise à jour importante", 0xFF14347E)


def saint_pierre(c):
    degrade(c, 0, 34, L, H - 34, 0xFFFF8AB8, 0xFFB04AE0)
    coeur(c, 100, 176, 62, ROUGE)
    c.save()                                           # la clé du paradis, en travers du cœur
    c.translate(100, 176)
    c.rotate(-38)
    for gros, teinte in ((17, NUIT), (9, JAUNE)):
        c.drawCircle(-42, 0, 17, trait(teinte, gros))
        c.drawLine(-24, 0, 52, 0, trait(teinte, gros))
        c.drawLine(34, 0, 34, 20, trait(teinte, gros))
        c.drawLine(52, 0, 52, 24, trait(teinte, gros))
    c.restore()
    ecrire(c, "SAINT PIERRE", 326, 112, 42, BLANC, bord=NUIT, gros=9, large=280)
    ecrire(c, "a aimé votre profil", 326, 150, 29, BLANC, FINE, large=280)
    boite(c, 200, 170, 252, 44, BLANC, 20, NUIT, 4)
    ecrire(c, "« On se voit bientôt ? »", 326, 200, 23, NUIT, FINE, large=230)
    bouton(c, 326, 234, 230, "Pas trop vite", MENTHE)
    fenetre(c, "Une rencontre près de chez vous", 0xFFB04AE0)


def purgatoire(c):
    degrade(c, 0, 34, L, H - 34, 0xFFFFA83C, 0xFFE8483C)
    for k in range(9):                                 # la file, qui n'avance pas
        x = 36 + 33 * k
        c.drawCircle(x, 226, 11, plein(NUIT))
        boite(c, x - 11, 238, 22, 44, NUIT, 9)
    ecrire(c, "PURGATOIRE", 240, 96, 58, BLANC, bord=NUIT, gros=11, large=430)
    ecrire(c, "File prioritaire", 240, 142, 38, JAUNE, bord=NUIT, gros=8, large=400)
    ecrire(c, "Passez devant tout le monde !", 240, 180, 27, NUIT, FINE, large=420)
    eclat(c, 402, 244, 58, VIOLET, "19,99 €", "À VIE", 12)
    fenetre(c, "Il y a 4 512 000 000 d'âmes avant vous", ROUGE)


TOUTES = [indulgence, famille, sonnerie, collection, cookies, millionieme, absolution, mise_a_jour, saint_pierre, purgatoire]

if __name__ == "__main__":
    s = skia.Surface(L * COLS, H * RANGS)
    c = s.getCanvas()
    c.clear(0xFF231A3E)
    for k, faire in enumerate(TOUTES):
        c.save()
        c.translate(L * (k % COLS), H * (k // COLS))
        c.clipRect(skia.Rect.MakeWH(L, H))
        faire(c)
        c.restore()
    os.makedirs(os.path.dirname(os.path.abspath(sys.argv[1])), exist_ok=True)
    s.makeImageSnapshot().save(sys.argv[1], skia.kWEBP, 90)
    print(sys.argv[1], len(TOUTES), "réclames")
