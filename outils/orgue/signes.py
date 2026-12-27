"""Les trois signes de l'orgue (quête 6), en skia : l'étoile de l'Enfance du Christ, la fiole des rois musiciens, la couronne du roi.

    python3 outils/orgue/signes.py interface/orgue.webp

Deux rangs de trois cases de 256 : peints à la feuille d'or pour la console (scripts/console_orgue.gd), puis en lumière pour les
touches du petit orgue (scripts/orgue.gd).
"""
import math
import sys

import skia

C = 256
ENCRE = 0xFF2B2440
ORS = [0xFFFFF0B8, 0xFFF2C94C, 0xFFC98A2E]


def trace(points, ferme=True):
    p = skia.Path()
    p.moveTo(*points[0])
    for q in points[1:]:
        p.lineTo(*q)
    if ferme:
        p.close()
    return p


def etoile(r=1.0, creux=0.40, n=8, tourne=0.0):
    return trace([(r * (1.0 if k % 2 == 0 else creux) * math.sin(math.pi * k / n + tourne), -r * (1.0 if k % 2 == 0 else creux) * math.cos(math.pi * k / n + tourne)) for k in range(2 * n)])


def fiole():
    p = skia.Path()
    p.moveTo(-0.17, -0.70)
    p.lineTo(-0.17, -0.22)
    p.cubicTo(-0.62, -0.10, -0.74, 0.22, -0.70, 0.48)
    p.cubicTo(-0.64, 0.82, -0.32, 0.96, 0.0, 0.96)
    p.cubicTo(0.32, 0.96, 0.64, 0.82, 0.70, 0.48)
    p.cubicTo(0.74, 0.22, 0.62, -0.10, 0.17, -0.22)
    p.lineTo(0.17, -0.70)
    p.close()
    return p


def couronne():
    p = skia.Path()
    p.moveTo(-0.78, 0.66)
    for q in ((-0.96, -0.36), (-0.48, 0.10), (0.0, -0.74), (0.48, 0.10), (0.96, -0.36), (0.78, 0.66)):
        p.lineTo(*q)
    p.close()
    return p


def remplir(c, p, couleur=None, degrade=None):
    e = skia.Paint(AntiAlias=True, Style=skia.Paint.kFill_Style)
    if degrade:
        e.setShader(skia.GradientShader.MakeLinear([(-0.6, -1.0), (0.5, 1.0)], degrade))
    else:
        e.setColor(couleur)
    c.drawPath(p, e)


def cerner(c, p, gros, couleur=ENCRE):
    c.drawPath(p, skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=gros, StrokeJoin=skia.Paint.kRound_Join, StrokeCap=skia.Paint.kRound_Cap, Color=couleur))


def rond(x, y, r):
    p = skia.Path()
    p.addCircle(x, y, r)
    return p


def case(c, k, rang, dessin):
    c.save()
    c.clipRect(skia.Rect.MakeXYWH(k * C, rang * C, C, C))
    c.translate(k * C + C / 2, rang * C + C / 2)
    c.scale(C * 0.42, C * 0.42)
    dessin(c)
    c.restore()


def en_or(nom):
    def dessin(c):
        ombre = skia.Paint(AntiAlias=True, Color=0x552B2440, MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 0.05))
        if nom == "etoile":
            p = etoile()
            c.save(); c.translate(0.03, 0.06); c.drawPath(p, ombre); c.restore()
            cerner(c, p, 0.20)
            remplir(c, p, degrade=ORS)
            for k in range(8):                       # une arête sur deux dans l'ombre : l'étoile est taillée
                a = math.pi * k / 4
                b = a + math.pi / 8
                remplir(c, trace([(0, 0), (math.sin(a), -math.cos(a)), (0.40 * math.sin(b), -0.40 * math.cos(b))]), 0x55A05A14)
            remplir(c, rond(0, 0, 0.20), 0xFFFFF6D8)
            cerner(c, rond(0, 0, 0.20), 0.05, 0xFFA8701E)
        elif nom == "fiole":
            p = fiole()
            c.save(); c.translate(0.03, 0.06); c.drawPath(p, ombre); c.restore()
            cerner(c, p, 0.20)
            remplir(c, p, degrade=[0xFFF2FAFF, 0xFFBFDDF2, 0xFF8FB4DC])
            c.save()
            c.clipPath(p, True)
            vin = skia.Path()
            vin.moveTo(-1, 0.20)
            vin.quadTo(-0.45, 0.08, 0.0, 0.20)
            vin.quadTo(0.45, 0.32, 1.0, 0.20)
            vin.lineTo(1, 1.2)
            vin.lineTo(-1, 1.2)
            vin.close()
            remplir(c, vin, degrade=[0xFFF7D86A, 0xFFEFA93A, 0xFFC9702A])
            remplir(c, rond(-0.30, 0.52, 0.09), 0xAAFFF6D8)
            remplir(c, rond(-0.10, 0.70, 0.05), 0xAAFFF6D8)
            remplir(c, rond(0.22, 0.46, 0.06), 0xAAFFF6D8)
            c.restore()
            cerner(c, trace([(-0.50, 0.56), (-0.52, 0.30), (-0.38, 0.06)], False), 0.09, 0xCCFFFFFF)
            for y, w in ((-0.78, 0.30), (-0.46, 0.22)):
                q = skia.Path()
                q.addRoundRect(skia.Rect.MakeLTRB(-w, y - 0.09, w, y + 0.09), 0.08, 0.08)
                cerner(c, q, 0.16)
                remplir(c, q, degrade=ORS)
        else:
            p = couronne()
            c.save(); c.translate(0.03, 0.06); c.drawPath(p, ombre); c.restore()
            cerner(c, p, 0.20)
            for x, y in ((-0.96, -0.42), (0.0, -0.82), (0.96, -0.42)):
                cerner(c, rond(x, y, 0.12), 0.16)
            remplir(c, p, degrade=ORS)
            for x, y in ((-0.96, -0.42), (0.0, -0.82), (0.96, -0.42)):
                remplir(c, rond(x, y, 0.12), 0xFFF6DC96)
            c.save()
            c.clipPath(p, True)
            remplir(c, skia.Path().addRect(skia.Rect.MakeLTRB(-1, 0.40, 1, 0.70)), 0xFFB87A26)
            c.restore()
            cerner(c, trace([(-0.80, 0.40), (0.80, 0.40)], False), 0.05, 0xFF7A4A16)
            for x, teinte in ((-0.50, 0xFF3E6AC8), (0.0, 0xFFC8283A), (0.50, 0xFF3E8A5A)):
                remplir(c, rond(x, 0.53, 0.09), teinte)
                remplir(c, rond(x - 0.03, 0.50, 0.03), 0xCCFFFFFF)
    return dessin


def en_lumiere(nom):
    p = {"etoile": etoile(0.62), "fiole": fiole(), "couronne": couronne()}[nom]
    if nom != "etoile":
        p.transform(skia.Matrix().setScale(0.60, 0.60))

    def dessin(c):
        for flou, force in ((0.16, 0x70), (0.06, 0xA0)):
            c.drawPath(p, skia.Paint(AntiAlias=True, Color=(force << 24) | 0xFFFFFF, MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, flou)))
        remplir(c, p, 0xFFFFFFFF)
        if nom == "fiole":                            # le col, et ce qu'il y a dedans
            cerner(c, trace([(-0.19, -0.47), (0.19, -0.47)], False), 0.09, 0xFFFFFFFF)
            cerner(c, trace([(-0.36, 0.14), (0.36, 0.14)], False), 0.05, 0x90000000)
        if nom == "couronne":
            cerner(c, trace([(-0.46, 0.25), (0.46, 0.25)], False), 0.05, 0x90000000)
            for x, y in ((-0.576, -0.25), (0.0, -0.49), (0.576, -0.25)):
                remplir(c, rond(x, y, 0.07), 0xFFFFFFFF)
        for r, gros, force in ((0.94, 0.05, 0xFF), (0.94, 0.16, 0x50)):
            cerner(c, rond(0, 0, r), gros, (force << 24) | 0xFFFFFF)
    return dessin


if __name__ == "__main__":
    s = skia.Surface(3 * C, 2 * C)
    c = s.getCanvas()
    c.clear(0)
    for k, nom in enumerate(("etoile", "fiole", "couronne")):
        case(c, k, 0, en_or(nom))
        case(c, k, 1, en_lumiere(nom))
    s.makeImageSnapshot().save(sys.argv[1], skia.kWEBP, 95)
    print(sys.argv[1])
