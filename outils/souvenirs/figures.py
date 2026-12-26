"""Les patrons de broder.py : des gens, des bêtes, des maisons. Tout regarde à droite, les pieds en y = 0, la tête vers le haut.
Une personne debout fait 150 de haut."""
import math

from fil import *


# --- Des gens --------------------------------------------------------------------------------------------------

def tete(b, x, y, coiffe="cheveux", cheveux=BRUN, barbe=None, humeur="", teint=CHAIR, e=1.0, sens=1, angle=0.0):
    with b.place(x, y, e, sens, angle):
        if coiffe == "hennin":
            b.tige("M-27 -50 C-46 -30 -40 6 -34 34", CREME, 0.9)
            b.tige("M-27 -50 C-38 -26 -30 4 -24 30", CREME, 0.9)
            b.forme("M-11 -3 L-29 -52 L11 -11 C4 -12 -4 -8 -6 0 Z", b.teinte or ROUGE, 60, SATIN, t=0.8)
        elif coiffe == "voile":
            b.forme("M-13 -5 C-15 -22 13 -22 13 -8 C10 -12 -2 -12 -5 -4 C-7 8 -4 18 0 28 L-18 26 C-16 12 -13 6 -13 -5 Z", b.teinte or CREME, 80, SATIN, t=0.8)
        elif coiffe not in ("capuche", "os"):
            b.forme("M-12 -5 C-13 -19 11 -20 12 -8 C6 -11 0 -10 -4 -5 C-5 3 -5 9 -8 14 C-15 11 -14 2 -12 -5 Z", cheveux, 70, SATIN, TERRE, 0.7)
        if coiffe == "capuche":
            b.forme("M-15 16 C-20 -10 -10 -22 2 -20 C12 -18 14 -8 13 -2 L8 14 Z", b.teinte or BRUN, 80, SATIN, t=0.8)
        if coiffe == "os":
            b.forme("M-11 -4 C-12 -17 11 -18 12 -4 C12 2 9 4 9 8 L9 13 L-2 13 L-4 7 C-9 6 -11 2 -11 -4 Z", CREME, 70, SATIN, TERRE, 0.8)
            b.noeud(0, -3, 3.4, NOIR)
            b.noeud(8, -3, 3.0, NOIR)
            b.tige("M4 3 L6 5", NOIR, 0.6)
            for k in range(4):
                b.tige(f"M{0 + k * 2.7} 9 L{0 + k * 2.7} 13", TERRE, 0.4)
        else:
            b.forme("M-7 -7 C-4 -13 8 -13 10 -6 C11 -2 11 4 9 8 C7 13 2 14 -2 12 C-7 9 -9 -1 -7 -7 Z", teint, 80, SATIN, TERRE, 0.7)
            if humeur == "dort":
                b.tige("M-2 -2 Q0 0 2 -2", NOIR, 0.5)
                b.tige("M5 -2 Q7 0 9 -2", NOIR, 0.5)
            else:
                b.noeud(0.5, -2.2, 1.5, NOIR)
                b.noeud(7, -2.4, 1.4, NOIR)
                if humeur == "fache":
                    b.tige("M-3 -7 L2 -5", NOIR, 0.5)
                    b.tige("M5 -5 L10 -7", NOIR, 0.5)
                else:
                    b.tige("M-2 -6 Q0 -7.4 2 -6", TERRE, 0.4)
                    b.tige("M5 -6 Q7 -7.4 9 -6", TERRE, 0.4)
            b.tige("M4 -2 L6.4 3 L3.4 4", TERRE, 0.5)
            bouche = {"gai": "M0 7 Q4 11 8 6", "triste": "M1 9.4 Q4 6.4 7 9", "fache": "M1 9 L7 8", "ouvert": ""}.get(humeur, "M1 8 Q4 9 7 7.6")
            if bouche:
                b.tige(bouche, BRIQUE, 0.6)
            else:
                b.forme(rond(4, 8.4, 2.8, 3.4), BRIQUE, 0, SATIN, None)
        if barbe is not None:
            b.forme("M-6 4 C-6 16 0 22 5 22 C10 18 11 10 10 5 C7 9 2 8 -6 4 Z", barbe, 80, SATIN, TERRE, 0.6)
        if coiffe == "couronne" or coiffe == "os":
            b.forme("M-11 -9 L-14 -23 L-6 -16 L0 -27 L6 -16 L14 -23 L12 -9 Z", OR, 90, SATIN, BRUN, 0.7)
            for px, py in ((-14, -24), (0, -28), (14, -24)):
                b.noeud(px, py, 2.0, ROUGE)
        elif coiffe == "mitre":
            b.forme("M-10 -8 L-13 -21 L0 -38 L13 -21 L11 -8 Z", CREME, 90, SATIN, BRUN, 0.8)
            b.tige("M0 -36 L0 -9", ROUGE, 0.9)
            b.tige("M-10 -11 L11 -11", ROUGE, 0.9)
        elif coiffe == "casque":
            b.forme("M-12 -5 C-13 -16 -5 -27 0 -31 C5 -27 13 -16 13 -5 Z", ACIER, 80, SATIN, NUIT, 0.8)
            b.tige("M5 -6 L6.4 4", NUIT, 0.9)
        elif coiffe == "fou":
            b.forme("M-12 -4 C-16 -16 -26 -20 -31 -12 C-32 -28 -10 -34 0 -14 Z", b.teinte or ROUGE, 60, SATIN, t=0.7)
            b.forme("M12 -4 C16 -16 26 -20 31 -12 C32 -28 10 -34 0 -14 L-1 -8 Z", VERT, 120, SATIN, t=0.7)
            for px in (-31, 31):
                b.noeud(px, -9, 3.0, OR)
        elif coiffe == "bonnet":
            b.forme("M-12 -6 C-14 -18 -4 -23 3 -21 C12 -19 14 -12 12 -7 C4 -11 -4 -10 -12 -6 Z", b.teinte or OCRE, 40, SATIN, t=0.7)
        elif coiffe == "toque":
            b.forme("M-11 -8 L-13 -20 C-20 -30 -6 -38 0 -32 C8 -40 20 -30 14 -20 L12 -8 Z", CREME, 90, SATIN, BRUN, 0.7)
        elif coiffe == "chapeau":
            b.forme("M-16 -8 C-10 -13 12 -14 19 -9 L16 -5 C6 -8 -6 -7 -14 -3 Z", b.teinte or NUIT, 10, SATIN, t=0.7)
            b.forme("M-9 -11 C-10 -22 10 -23 11 -12 Z", b.teinte or NUIT, 90, SATIN, t=0.7)
        elif coiffe == "tonsure":
            b.forme("M-7 -9 C-4 -14 6 -14 9 -9 C4 -11 -2 -11 -7 -9 Z", CHAIR, 0, SATIN, None)


def bras(b, epaule, main, c, large=10.0, cerne=NUIT, teint=CHAIR, doigts=True):
    """Une manche et sa main ; le coude tombe toujours du côté du sol."""
    (ax, ay), (mx, my) = epaule, main
    dx, dy = mx - ax, my - ay
    d = math.hypot(dx, dy) or 1.0
    plie = math.sqrt(max(29.0 ** 2 - (d / 2) ** 2, 0.0)) * (1 if dx >= 0 else -1)
    cx, cy = (ax + mx) / 2 - dy / d * plie, (ay + my) / 2 + dx / d * plie
    ux, uy = mx - cx, my - cy
    n = math.hypot(ux, uy) or 1.0
    ux, uy = ux / n, uy / n
    b.forme(rond(mx + ux * 3, my + uy * 3, 4.6, 3.8, math.degrees(math.atan2(uy, ux))), teint, 0, SATIN, TERRE, 0.6)
    if doigts:
        for k in (-0.5, 0.0, 0.5):
            vx, vy = ux * math.cos(k) - uy * math.sin(k), ux * math.sin(k) + uy * math.cos(k)
            b.tige(ligne((mx + ux * 5, my + uy * 5), (mx + ux * 5 + vx * 6, my + uy * 5 + vy * 6)), TERRE, 0.55)
    b.forme(ruban(ligne((ax, ay), (cx, cy), (mx, my)), large), c, math.degrees(math.atan2(dy, dx)), SATIN, cerne, 0.8)


def lys(b, x, y, h=14.0, c=OR):
    with b.place(x, y, h / 100.0):
        for d in ("M0 -50 C16 -34 18 -14 8 10 L-8 10 C-18 -14 -16 -34 0 -50 Z", "M6 12 C10 -14 26 -32 42 -18 C52 -6 42 12 28 6 C22 6 14 10 12 18 Z",
                  "M-6 12 C-10 -14 -26 -32 -42 -18 C-52 -6 -42 12 -28 6 C-22 6 -14 10 -12 18 Z", "M-22 14 L22 14 L16 28 L10 48 L0 40 L-10 48 L-16 28 Z"):
            b.aplat(d, c, 90, SATIN)


def personne(b, x, y, h=150.0, sens=1, robe=ROUGE, longue=False, manteau=None, chausses=OCRE, coiffe="cheveux", cheveux=BRUN, barbe=None, humeur="",
             mains=((26, -92), (30, -70)), manches=None, semis=False, angle=0.0, teinte=None, jambes=True, teint=CHAIR, ceinture=OR, penche=0.0):
    """Quelqu'un debout. `mains` : où sont la main du fond et celle de devant."""
    b.teinte = teinte
    with b.place(x, y, h / 150.0, sens, angle):
        manches = robe if manches is None else manches
        if manteau is not None:
            b.forme("M-10 -119 C-28 -96 -36 -44 -38 -5 C-26 1 0 2 26 -3 C24 -44 22 -90 10 -119 Z", manteau, 84)
            if semis:
                for px, py in ((-24, -60), (-28, -28), (-15, -40), (-18, -84), (-14, -12)):
                    lys(b, px, py, 13)
        if mains[0]:
            bras(b, (9, -110), mains[0], manches, 9.0, teint=teint)
        if jambes and not longue:
            for px, qx in ((-7, -13), (7, 12)):
                b.forme(ruban(ligne((px, -46), ((px + qx) / 2 + 2, -24), (qx, -5)), 9.0), chausses, 90, SATIN, t=0.8)
                b.forme(f"M{qx - 6} -7 L{qx + 5} -7 C{qx + 9} -4 {qx + 15} -3 {qx + 16} 0 L{qx - 6} 0 Z", TERRE, 0, SATIN, NOIR, 0.6)
        if longue:
            b.forme("M-13 -118 C-6 -123 8 -123 14 -118 C18 -100 14 -86 13 -76 C20 -50 25 -24 27 -4 C12 2 -12 2 -25 -4 C-21 -26 -17 -50 -13 -76 C-15 -90 -17 -106 -13 -118 Z", robe, 88)
            for d in ("M-6 -72 C-9 -48 -11 -28 -12 -6", "M3 -72 C4 -48 5 -28 6 -5", "M9 -72 C13 -50 16 -30 17 -8"):
                b.tige(d, NUIT, 0.55)
        else:
            b.forme("M-13 -118 C-6 -123 8 -123 14 -118 C17 -104 14 -88 13 -78 C17 -64 21 -52 23 -41 C10 -36 -10 -36 -22 -41 C-19 -54 -15 -66 -13 -78 C-15 -90 -17 -106 -13 -118 Z", robe, 88)
            for d in ("M-5 -74 L-9 -42", "M3 -74 L4 -40", "M9 -74 L14 -42"):
                b.tige(d, NUIT, 0.55)
        if ceinture is not None:
            b.tige("M-14 -77 Q0 -72 14 -77", ceinture, 1.1)
        if manteau is not None:
            b.forme("M-13 -119 C-4 -112 6 -112 13 -119 C10 -108 -8 -106 -13 -119 Z", OR, 0, SATIN, BRUN, 0.7)
        b.tige("M-3 -122 L-2 -118", TERRE, 0.6)
        tete(b, penche * 0.5, -135, coiffe, cheveux, barbe, humeur, teint, angle=penche)
        if mains[1]:
            bras(b, (-8, -110), mains[1], manches, 10.0, teint=teint)
    b.teinte = None


def rene(b, x, y, h=150.0, sens=1, **o):
    """Le roi : une couronne, un manteau bleu semé de lys, et l'air de n'y être pour rien."""
    o = {"robe": ROUGE, "longue": True, "manteau": BLEU, "coiffe": "couronne", "cheveux": 0x8A6A4C, "semis": True, "manches": BRIQUE} | o
    personne(b, x, y, h, sens, **o)


def assis(b, x, y, h=110.0, sens=1, robe=BLEU, coiffe="cheveux", cheveux=BRUN, humeur="", mains=((30, -62), (26, -54)), semis=False, manches=None, siege=None, teinte=None, barbe=None):
    b.teinte = teinte
    with b.place(x, y, h / 110.0, sens):
        if siege is not None:
            b.forme("M-26 0 L-26 -96 L-17 -96 L-17 -36 L16 -36 L16 0 L8 0 L8 -26 L-17 -26 L-17 0 Z", siege, 90)
            b.noeud(-21.5, -101, 4.0, OR)
        if mains[0]:
            bras(b, (8, -80), mains[0], manches or robe, 9.0)
        b.forme("M-12 -88 C-6 -93 8 -93 13 -88 C16 -74 14 -60 14 -53 C24 -51 34 -48 36 -40 C39 -24 38 -12 39 -2 L14 -2 C15 -14 13 -22 9 -26 L-16 -27 C-16 -48 -16 -70 -12 -88 Z", robe, 80)
        if semis:
            for px, py in ((-4, -66), (4, -44), (26, -28), (26, -12)):
                lys(b, px, py, 12)
        b.forme("M16 -4 L36 -4 C42 -3 46 -2 47 0 L16 0 Z", TERRE, 0, SATIN, NOIR, 0.6)
        tete(b, 2, -105, coiffe, cheveux, barbe, humeur)
        if mains[1]:
            bras(b, (-6, -80), mains[1], manches or robe, 10.0)
    b.teinte = None


# --- Des bêtes ----------------------------------------------------------------------------------------------------

def cheval(b, x, y, e=1.0, sens=1, c=BRIQUE, selle=OR, crin=OCRE, galop=False, housse=None):
    with b.place(x, y, e, sens, -7 if galop else 0):
        b.tige("M-68 -80 C-92 -80 -98 -52 -92 -22", crin, 2.6)
        b.tige("M-68 -80 C-84 -74 -88 -52 -84 -26", crin, 2.2)
        if galop:
            b.forme("M-66 -60 C-74 -44 -92 -34 -112 -30 L-110 -20 C-88 -22 -66 -30 -52 -44 C-52 -30 -66 -18 -78 -12 L-72 -3 C-54 -10 -40 -24 -34 -40 C-10 -34 18 -36 36 -44 C48 -32 62 -26 82 -26 L84 -36 "
                    "C70 -38 60 -44 56 -52 C70 -48 84 -50 98 -56 L94 -66 C82 -60 70 -62 62 -72 C66 -86 74 -98 84 -106 L98 -98 C104 -98 108 -104 106 -110 L88 -130 C86 -136 84 -140 80 -144 L76 -134 "
                    "C60 -130 50 -114 42 -98 C16 -92 -18 -98 -44 -94 C-60 -92 -68 -78 -66 -60 Z", c, 8)
        else:
            b.forme("M-70 -74 C-78 -58 -74 -36 -80 -2 L-66 0 C-64 -22 -58 -38 -48 -46 L-38 -41 C-42 -24 -46 -12 -44 0 L-31 0 C-30 -16 -24 -30 -16 -40 C2 -34 22 -36 36 -43 C36 -28 36 -14 34 0 L47 0 "
                    "C50 -14 52 -28 54 -44 C62 -40 70 -30 72 -16 L84 -18 C82 -36 74 -52 62 -66 C66 -84 74 -98 84 -106 L98 -98 C104 -98 108 -104 106 -110 L88 -130 C86 -136 84 -140 80 -144 L76 -134 "
                    "C60 -130 50 -114 42 -98 C16 -92 -18 -98 -44 -94 C-60 -92 -68 -86 -70 -74 Z", c, 8)
        for k in range(6):
            px, py = 74 - k * 6.4, -133 + k * 6.6
            b.tige(f"M{px} {py} L{px - 9} {py + 5}", crin, 1.8)
        b.noeud(87, -117, 2.0, NOIR)
        b.tige("M96 -102 L103 -107", NOIR, 0.6)
        b.tige("M84 -106 L92 -124 L84 -136", NUIT, 0.9)
        b.tige("M92 -112 C70 -98 40 -96 18 -100", NUIT, 0.8)
        if housse is not None:
            b.forme("M-46 -96 C-16 -90 16 -90 38 -96 L42 -46 C12 -38 -22 -38 -52 -46 Z", housse, 80)
        if selle is not None:
            b.forme("M-22 -99 C-10 -90 12 -90 22 -98 L19 -110 C10 -100 -10 -100 -20 -112 Z", selle, 10, SATIN, t=0.8)


def cavalier(b, x, y, e=1.0, sens=1, robe=BLEU, coiffe="cheveux", mains=((44, -128), (30, -122)), chausses=OCRE, humeur="", teinte=None, cheveux=BRUN, angle=0.0, **o):
    """Un cheval et quelqu'un dessus."""
    cheval(b, x, y, e, sens, **o)
    b.teinte = teinte
    with b.place(x, y, e, sens, -7 if o.get("galop") else 0):
        if mains[0]:
            bras(b, (8, -154), mains[0], robe, 9.0)
        b.forme("M-13 -162 C-6 -167 8 -167 13 -162 C16 -146 14 -130 13 -122 L20 -96 C8 -90 -8 -90 -18 -96 L-12 -122 C-15 -136 -16 -150 -13 -162 Z", robe, 86)
        b.forme(ruban("M4 -98 L16 -70 L10 -46", 11), chausses, 80, SATIN, t=0.8)
        b.forme("M4 -48 L15 -48 C19 -44 25 -42 26 -39 L4 -39 Z", TERRE, 0, SATIN, NOIR, 0.6)
        b.tige("M-13 -122 Q0 -117 14 -122", OR, 1.1)
        tete(b, 0, -179, coiffe, cheveux, None, humeur)
        if mains[1]:
            bras(b, (-7, -154), mains[1], robe, 10.0)
    b.teinte = None


def lion(b, x, y, e=1.0, sens=1, c=OCRE, criniere=BRIQUE, humeur="", couche=False, taches=False, angle=0.0):
    with b.place(x, y, e, sens, angle):
        b.tige("M-58 -60 C-92 -62 -88 -104 -66 -104 C-52 -104 -52 -120 -62 -126", c, 2.6)
        b.forme("M-62 -124 C-72 -128 -74 -142 -64 -148 C-62 -140 -52 -138 -52 -130 C-54 -124 -58 -122 -62 -124 Z", criniere or c, 60, SATIN, t=0.7)
        if couche:
            b.forme("M-62 -34 C-70 -14 -66 0 -52 0 L60 0 C72 0 74 -12 62 -14 L34 -16 L46 -50 C20 -58 -20 -58 -42 -52 C-54 -48 -60 -42 -62 -34 Z", c, 8)
        else:
            b.forme("M-60 -62 C-68 -40 -62 -20 -66 -2 L-50 0 C-46 -14 -42 -26 -34 -32 C-14 -28 8 -28 22 -32 C26 -20 26 -10 26 0 L42 0 C42 -14 44 -28 46 -40 C56 -48 58 -62 50 -74 C30 -84 -20 -82 -44 -78 "
                    "C-54 -76 -58 -70 -60 -62 Z", c, 8)
            b.forme("M-40 -44 C-34 -28 -36 -12 -36 0 L-22 0 C-20 -16 -18 -28 -14 -36 Z", c, 80, SATIN, t=0.7)
        if taches:
            for px, py in ((-44, -62), (-26, -70), (-8, -62), (10, -70), (26, -58), (-30, -50), (-2, -48), (18, -46), (-52, -48)):
                b.noeud(px, py, 3.4, TERRE)
        ty = -56 if couche else -82
        with b.place(54, ty):
            if criniere is not None and not taches:
                pts = []
                for k in range(26):
                    a = k * math.tau / 26
                    r = 34 if k % 2 else 25
                    pts.append((r * math.cos(a) - 3, r * math.sin(a)))
                b.forme(poly(*pts), criniere, 50, SATIN, t=0.8)
            else:
                b.forme(rond(-10, -17, 6), c, 0, SATIN, t=0.7)
                b.forme(rond(10, -17, 6), c, 0, SATIN, t=0.7)
            b.forme(rond(0, 0, 18, 17), c, 80, SATIN, t=0.8)
            if humeur == "dort":
                b.tige("M-9 -3 Q-6 0 -3 -3", NOIR, 0.7)
                b.tige("M5 -3 Q8 0 11 -3", NOIR, 0.7)
            else:
                b.noeud(-5, -3, 2.3, NOIR)
                b.noeud(8, -3, 2.3, NOIR)
            b.forme("M-2 3 L7 3 L2.5 8 Z", TERRE, 0, SATIN, None)
            b.tige("M2.5 8 L2.5 11 M2.5 11 Q-2 15 -6 11 M2.5 11 Q7 15 11 11", TERRE, 0.6)
            if humeur == "malade":
                b.tige("M-9 -9 L-2 -7", NOIR, 0.5)
                b.tige("M12 -9 L5 -7", NOIR, 0.5)


def mouton(b, x, y, e=1.0, sens=1, c=CREME):
    with b.place(x, y, e, sens):
        for px in (-20, -8, 10, 20):
            b.tige(f"M{px} -16 L{px} 0", TERRE, 1.8)
        d = skia.Path()
        for k in range(11):
            a = k * math.tau / 11
            d.addCircle(26 * math.cos(a), -34 + 14 * math.sin(a), 10)
        d.addOval(skia.Rect.MakeLTRB(-28, -50, 28, -18))
        b.forme(skia.Simplify(d) or d, c, 0, COUCHE, BRUN, 0.8)
        b.tige("M-14 -36 C-14 -44 -4 -44 -4 -37 C-4 -32 -10 -32 -10 -36", GRIS, 0.7)
        b.tige("M6 -30 C6 -38 16 -38 16 -31 C16 -26 10 -26 10 -30", GRIS, 0.7)
        b.forme("M26 -52 C34 -58 44 -52 48 -42 C50 -36 44 -32 38 -36 C32 -36 26 -42 26 -52 Z", BRUN, 40, SATIN, t=0.7)
        b.forme("M28 -52 C20 -56 16 -50 20 -46 Z", BRUN, 20, SATIN, t=0.6)
        b.noeud(38, -46, 1.8, CREME)


def poisson(b, x, y, e=1.0, sens=1, c=CIEL, couronne=False, angle=0.0, bouche=False):
    with b.place(x, y, e, sens, angle):
        b.forme("M-22 0 L-42 -14 C-38 -4 -38 4 -42 14 Z", c, 0, SATIN, t=0.8)
        b.forme("M-4 -12 C2 -22 12 -22 16 -11 Z", c, 60, SATIN, t=0.7)
        b.forme("M-26 0 C-12 -18 18 -20 36 0 C18 18 -12 16 -26 0 Z" if not bouche else "M-26 0 C-12 -18 18 -20 36 -5 L26 0 L36 6 C18 18 -12 16 -26 0 Z", c, 0, COUCHE, t=0.9)
        b.tige("M18 -12 C12 -4 12 5 18 12", NUIT, 0.7)
        for px in (-12, -2, 7):
            b.tige(f"M{px} -7 Q{px + 5} 0 {px} 7", NUIT, 0.5)
        b.noeud(26, -4, 2.2, NOIR)
        if couronne:
            b.forme("M14 -13 L10 -26 L17 -20 L22 -29 L26 -19 L34 -23 L28 -9 Z", OR, 90, SATIN, BRUN, 0.6)


def oiseau(b, x, y, e=1.0, sens=1, c=BLEU, aile=OR, vol=False):
    with b.place(x, y, e, sens):
        if not vol:
            b.tige("M-2 -10 L-4 0 M6 -10 L6 0", OCRE, 1.0)
        b.forme("M-34 -14 L-18 -24 C-10 -34 10 -38 20 -34 C28 -44 42 -40 42 -30 L52 -26 L42 -22 C38 -8 14 -2 -4 -8 C-12 -12 -22 -12 -34 -14 Z", c, 20, SATIN, t=0.8)
        b.forme("M-16 -20 C-6 -32 12 -30 16 -22 C8 -12 -8 -12 -16 -20 Z" if not vol else "M-12 -24 C-26 -46 -22 -62 -14 -70 C-6 -56 12 -44 14 -28 Z", aile, 40, SATIN, t=0.7)
        b.noeud(34, -32, 2.0, NOIR)


# --- Des murs, des arbres, de l'eau -----------------------------------------------------------------------------------

def assises(b, x, y, l, h, pas=20.0, c=None):
    """Les joints d'un mur de pierre."""
    c = c or TERRE
    k, rang = y - pas, 0
    while k > y - h + 4:
        b.tige(ligne((x, k), (x + l, k)), c, 0.45)
        k -= pas
    k = y
    while k > y - h + 4:
        px = x + (pas * 0.9 if rang % 2 else pas * 1.8)
        while px < x + l - 3:
            b.tige(ligne((px, k - 1), (px, max(k - pas, y - h) + 1)), c, 0.45)
            px += pas * 1.8
        k -= pas
        rang += 1


def tour(b, x, y, l, h, c=GRIS, toit=BLEU, creneaux=False, pas=20.0, fenetres=((0.5, 0.7),), porte=False, haut_toit=None):
    """Une tour, son coin gauche en bas à (x, y)."""
    if creneaux:
        n = max(3, int(l // 13) | 1)
        d = l / n
        pts = [(x, y), (x, y - h)]
        for k in range(n):
            if k % 2 == 0:
                pts += [(x + k * d, y - h - 12), (x + (k + 1) * d, y - h - 12)]
            else:
                pts += [(x + k * d, y - h), (x + (k + 1) * d, y - h)]
        b.forme(poly(*pts, (x + l, y)), c, 0)
    else:
        b.forme(poly((x, y), (x, y - h), (x + l, y - h), (x + l, y)), c, 0)
    assises(b, x, y, l, h, pas)
    if toit is not None and not creneaux:
        t = haut_toit or l * 0.9
        b.forme(poly((x - 7, y - h), (x + l / 2, y - h - t), (x + l + 7, y - h)), toit, 60)
        b.noeud(x + l / 2, y - h - t - 4, 3.4, OR)
    for fx, fy in fenetres:
        fenetre(b, x + l * fx, y - h * fy)
    if porte:
        with b.place(x + l / 2, y):
            b.forme("M-13 0 L-13 -26 C-13 -42 13 -42 13 -26 L13 0 Z", BRUN, 90, t=0.9)
            b.noeud(7, -18, 2.0, OR)


def fenetre(b, x, y, e=1.0, c=NUIT):
    with b.place(x, y, e):
        b.forme("M-6 9 L-6 -5 C-6 -14 6 -14 6 -5 L6 9 Z", c, 90, SATIN, TERRE, 0.8)


def eglise(b, x, y, e=1.0, c=CREME, toit=BLEU, fleches=2):
    """Un chevet, une nef, et des flèches."""
    with b.place(x, y, e):
        b.forme("M-10 0 L-10 -58 L70 -58 L70 0 Z", c, 0)
        b.forme("M-16 -58 L-2 -88 L62 -88 L76 -58 Z", toit, 70)
        for k in range(3):
            fenetre(b, 10 + k * 22, -26, 1.25, ROUGE if k % 2 else BLEU)
        for k in range(fleches):
            px = -46 + k * 32
            b.forme(poly((px - 14, 0), (px - 14, -104), (px + 14, -104), (px + 14, 0)), c, 0)
            assises(b, px - 14, 0, 28, 104, 17)
            b.forme(poly((px - 17, -104), (px, -160), (px + 17, -104)), toit, 80)
            croix(b, px, -160, 14)
            fenetre(b, px, -76)
        b.forme("M-42 0 L-42 -20 C-42 -34 -18 -34 -18 -20 L-18 0 Z" if fleches == 2 else "M-10 0 L-10 -20 C-10 -34 10 -34 10 -20 L10 0 Z", BRUN, 90, t=0.8)


def croix(b, x, y, h=16.0, c=OR, double=False, t=1.6):
    b.tige(ligne((x, y), (x, y - h)), c, t)
    b.tige(ligne((x - h * 0.30, y - h * 0.62), (x + h * 0.30, y - h * 0.62)), c, t)
    if double:
        b.tige(ligne((x - h * 0.20, y - h * 0.82), (x + h * 0.20, y - h * 0.82)), c, t)


def arbre(b, x, y, h=170.0, c=VERT, tronc=BRUN, fruits=None, sens=1):
    """Un arbre comme on les brodait : des branches qui se nouent, et de grosses feuilles au bout."""
    with b.place(x, y, h / 170.0, sens):
        for d in ("M-3 -40 C-34 -62 -44 -92 -34 -120", "M3 -50 C34 -66 40 -98 28 -128", "M0 -60 C-6 -96 10 -120 -4 -152"):
            b.forme(ruban(d, 6.0), tronc, 90, SATIN, t=0.7)
        b.forme("M-12 0 C-6 -10 -6 -30 -7 -66 L7 -66 C6 -30 6 -10 13 0 Z", tronc, 90, t=0.9)
        for px, py, a, k in ((-36, -128, -20, 1.0), (-52, -100, -70, 0.8), (30, -136, 20, 1.0), (48, -104, 70, 0.85), (-6, -160, -4, 1.1), (-18, -92, -40, 0.62), (20, -96, 44, 0.62)):
            with b.place(px, py, k, 1, a):
                b.forme("M0 16 C-20 10 -24 -10 -10 -14 C-8 -26 8 -26 10 -14 C24 -10 20 10 0 16 Z", c, 90, SATIN, SAPIN, 0.8)
                b.tige("M0 13 L0 -12", SAPIN, 0.6)
        if fruits is not None:
            for px, py in ((-30, -112), (22, -116), (-2, -138), (40, -92), (-44, -86)):
                b.noeud(px, py, 5.0, fruits)


def vagues(b, x0, x1, y, rangs=3, c=(BLEU, CIEL, SAPIN), pas=30.0, haut=6.0, ecart=9.0):
    for r in range(rangs):
        d = [f"M{x0} {y + r * ecart}"]
        px, s = x0 - (r % 2) * pas / 2, 1
        d = [f"M{max(px, x0)} {y + r * ecart}"]
        while px < x1:
            qx = min(px + pas, x1)
            d.append(f"Q{(max(px, x0) + qx) / 2} {y + r * ecart - haut * s} {qx} {y + r * ecart}")
            px += pas
            s = -s
        b.tige(" ".join(d), c[r % len(c)], 1.5)


def eau(b, x0, x1, y, y1, c=BLEU):
    """Une pièce d'eau, du bord y jusqu'en bas."""
    d = [f"M{x0} {y1} L{x0} {y}"]
    px, s = x0, 1
    while px < x1 - 1:
        qx = min(px + 34, x1)
        d.append(f"Q{(px + qx) / 2} {y - 7 * s} {qx} {y}")
        px, s = qx, -s
    b.forme(" ".join(d) + f" L{x1} {y1} Z", c, 0, t=0.9)
    vagues(b, x0 + 10, x1 - 10, y + 13, max(1, int((y1 - y - 8) // 11)), (CIEL,), 34, 6, 11)


def sol(b, x0=30, x1=994, y=330, c=OLIVE, bosse=6.0, fil=0):
    """La terre : une longue bande bosselée."""
    d = [f"M{x0} 338 L{x0} {y}"]
    n = max(2, int((x1 - x0) // 120))
    for k in range(n):
        a, z = x0 + (x1 - x0) * k / n, x0 + (x1 - x0) * (k + 1) / n
        d.append(f"Q{(a + z) / 2} {y - bosse * (1 if k % 2 == 0 else -0.6)} {z} {y}")
    b.forme(" ".join(d) + f" L{x1} 338 Z", c, fil, SATIN, SAPIN, 1.0)


def colline(b, x0, x1, y, h, c=VERT, pointe=False):
    m = (x0 + x1) / 2
    if pointe:
        b.forme(f"M{x0} {y} L{m - 8} {y - h} Q{m} {y - h - 8} {m + 8} {y - h} L{x1} {y} Z", c, 60, t=0.9)
    else:
        b.forme(f"M{x0} {y} C{x0 + (m - x0) * 0.5} {y - h * 1.3} {x1 - (x1 - m) * 0.5} {y - h * 1.3} {x1} {y} Z", c, 20, t=0.9)


def bateau(b, x, y, e=1.0, sens=1, c=(ROUGE, OR, SAPIN), voile=None, mat=True):
    """Une barque à clins ; (x, y) : la ligne de flottaison, au milieu."""
    with b.place(x, y, e, sens):
        if mat:
            b.forme(ruban("M0 -20 L0 -172", 6), BRUN, 90, SATIN, t=0.8)
        if voile is not None:
            b.forme("M-6 -166 C-50 -158 -92 -92 -96 -44 C-56 -36 -20 -40 8 -46 C22 -92 14 -138 6 -166 Z", voile[0], 88)
            b.tige("M-34 -146 C-66 -110 -66 -70 -66 -41", voile[1], 2.4)
            b.tige("M-14 -160 C-34 -120 -32 -74 -28 -41", voile[1], 2.4)
        b.forme("M-150 -44 C-138 -40 -128 -28 -116 -18 L112 -18 C126 -26 136 -40 146 -62 C152 -30 132 8 104 16 L-104 16 C-134 8 -152 -18 -150 -44 Z", c[0], 0)
        b.tige("M-140 -24 C-124 -4 -112 -2 -100 -2 L100 -2 C118 -4 132 -18 142 -36", c[1], 2.2)
        b.tige("M-128 -2 C-116 6 -108 8 -100 8 L100 8 C110 8 118 2 126 -4", c[2], 2.0)
        b.noeud(146, -66, 5.0, OR)
        b.noeud(-151, -48, 5.0, OR)


def tonneau(b, x, y, e=1.0, couche=False, c=OCRE):
    with b.place(x, y, e, 1, 90 if couche else 0):
        b.forme("M-24 0 C-34 -20 -34 -48 -24 -68 L24 -68 C34 -48 34 -20 24 0 Z", c, 90)
        for d in ("M-9 0 C-13 -20 -13 -48 -9 -68", "M9 0 C13 -20 13 -48 9 -68"):
            b.tige(d, BRUN, 0.7)
        for py in (-10, -24, -46, -59):
            b.tige(f"M{-27 - (4 if -50 < py < -20 else 0)} {py} L{27 + (4 if -50 < py < -20 else 0)} {py}", TERRE, 1.6)


def soleil(b, x, y, r=17.0, c=OR, rayons=12):
    for k in range(rayons):
        a = k * math.tau / rayons
        b.tige(ligne((x + math.cos(a) * r * 1.3, y + math.sin(a) * r * 1.3), (x + math.cos(a) * r * 1.85, y + math.sin(a) * r * 1.85)), OCRE if k % 2 else c, 1.3)
    b.forme(rond(x, y, r), c, 45, SATIN, BRUN, 0.8)


def lune(b, x, y, r=18.0, c=OR, sens=1, fil=60):
    with b.place(x, y, r / 18.0, sens):
        b.forme("M6 -18 C-16 -16 -22 10 -4 18 C6 22 16 16 19 8 C8 12 -2 4 -1 -6 C0 -12 3 -16 6 -18 Z", c, fil, SATIN, BRUN, 0.8)


def etoile(b, x, y, r=6.0, c=OR):
    for k in range(4):
        a = k * math.pi / 4
        b.tige(ligne((x - math.cos(a) * r, y - math.sin(a) * r), (x + math.cos(a) * r, y + math.sin(a) * r)), c, 0.9)


def coeur(b, x, y, e=1.0, c=ROUGE, couronne=False, ailes=False, cerne=NUIT, angle=0.0):
    with b.place(x, y, e, 1, angle):
        if ailes:
            for s in (1, -1):
                with b.place(0, 0, 1, s):
                    b.forme("M12 -12 C24 -36 48 -40 60 -34 C54 -28 56 -24 50 -20 C46 -14 44 -12 38 -8 C32 0 22 2 14 2 Z", CREME, 30, SATIN, BRUN, 0.8)
                    b.tige("M18 -8 C30 -22 42 -28 54 -30 M20 -3 C30 -12 40 -16 48 -18", GRIS, 0.6)
        b.forme("M0 24 C-20 8 -28 -4 -22 -16 C-16 -26 -4 -24 0 -12 C4 -24 16 -26 22 -16 C28 -4 20 8 0 24 Z", c, 90, COUCHE if e > 1.2 else SATIN, cerne)
        if couronne:
            b.forme("M-14 -20 L-18 -38 L-8 -30 L0 -42 L8 -30 L18 -38 L14 -20 Q0 -26 -14 -20 Z", OR, 90, SATIN, BRUN, 0.8)
            for px, py in ((-18, -39), (0, -43), (18, -39)):
                b.noeud(px, py, 2.2, ROUGE)


def bougie(b, x, y, h=30.0):
    b.forme(poly((x - 3, y), (x - 3, y - h), (x + 3, y - h), (x + 3, y)), CREME, 90, SATIN, BRUN, 0.6)
    b.aplat(f"M{x} {y - h - 14} C{x + 6} {y - h - 6} {x + 4} {y - h - 1} {x} {y - h - 1} C{x - 4} {y - h - 1} {x - 6} {y - h - 6} {x} {y - h - 14} Z", OR, 90, SATIN)


def table(b, x, y, l=90, h=46, c=OCRE):
    for px in (x + 8, x + l - 8):
        b.forme(poly((px - 4, y), (px - 4, y - h), (px + 4, y - h), (px + 4, y)), BRUN, 90, SATIN, t=0.8)
    b.forme(poly((x - 4, y - h), (x - 4, y - h - 9), (x + l + 4, y - h - 9), (x + l + 4, y - h)), c, 0, SATIN, t=0.9)


def croissant(b, x, y, e=1.0, angle=0.0):
    """Celui du boulanger."""
    with b.place(x, y, e, 1, angle):
        b.forme("M-26 10 C-26 -14 26 -14 26 10 C22 14 18 10 16 6 C8 0 -8 0 -16 6 C-18 10 -22 14 -26 10 Z", OCRE, 90, SATIN, BRUN, 0.8)
        for d in ("M-14 5 L-19 -4", "M-5 1 L-7 -8", "M5 1 L7 -8", "M14 5 L19 -4"):
            b.tige(d, BRUN, 0.7)


def lance(b, x0, y0, x1, y1, c=BRUN, fer=ACIER, t=1.5):
    b.tige(ligne((x0, y0), (x1, y1)), c, t)
    a = math.atan2(y1 - y0, x1 - x0)
    if fer is not None:
        with b.place(x1, y1, 1, 1, math.degrees(a)):
            b.forme("M-2 -5 L14 0 L-2 5 Z", fer, 0, SATIN, NUIT, 0.6)


def banniere(b, x, y, l=44, h=34, c=ROUGE, sens=1, motif=None):
    with b.place(x, y, 1, sens):
        b.forme(f"M0 0 L{l} 3 L{l - 10} {h / 2} L{l} {h - 3} L0 {h} Z", c, 0, SATIN, t=0.8)
    if motif == "lys":
        lys(b, x + sens * l * 0.42, y + h * 0.5, h * 0.72)
    elif motif == "croix":
        croix(b, x + sens * l * 0.40, y + h * 0.90, h * 0.80, OR, True, 1.3)
