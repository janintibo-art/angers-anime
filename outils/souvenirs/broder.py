"""Brode les vrais souvenirs du roi : une bande de lin par souvenir, à la façon des brodeuses de Bayeux, mais pour des histoires d'Angers.

    python3 outils/souvenirs/broder.py <dossier du projet> [souvenir…]      # souvenirs/<id>.webp
    python3 outils/souvenirs/broder.py --vers <dossier> <projet> [souvenir…]

La légende de chaque bande vient de donnees/souvenirs.json (« broderie »). Rien n'est repris d'une image existante.
Dépendances : voir fil.py.
"""
import json
import os
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from figures import *                                                                                   # noqa: E402,F403

SOL = 326


# --- Les bordures ------------------------------------------------------------------------------------------------

def m_lys(b, c):
    lys(b, 0, 0, 25, c)


def m_lune(b, c):
    lune(b, 0, 0, 11, c)


def m_poisson(b, c):
    poisson(b, 2, 0, 0.62, 1, c)


def m_oiseau(b, c):
    oiseau(b, -4, 12, 0.6, 1, c, OCRE)


def m_coeur(b, c):
    coeur(b, 0, 0, 0.5, c)


def m_etoile(b, c):
    etoile(b, 0, 0, 10, c)


def m_fleur(b, c):
    for k in range(5):
        a = k * math.tau / 5 - math.pi / 2
        b.forme(rond(math.cos(a) * 7, math.sin(a) * 7, 5), c, math.degrees(a), SATIN, NUIT, 0.5)
    b.noeud(0, 0, 3.2, OR)


def m_goutte(b, c):
    b.forme("M0 -12 C8 0 10 4 7 9 C4 13 -4 13 -7 9 C-10 4 -8 0 0 -12 Z", c, 90, SATIN, NUIT, 0.7)


def m_mouton(b, c):
    mouton(b, -4, 13, 0.5, 1, CREME)


def m_raisin(b, c):
    for px, py in ((-6, -4), (0, -4), (6, -4), (-3, 2), (3, 2), (0, 8)):
        b.noeud(px, py, 3.6, c)
    b.tige("M0 -8 C2 -14 8 -14 12 -11", SAPIN, 1.0)


def m_cle(b, c):
    b.forme(rond(-12, 0, 6.5), c, 90, SATIN, NUIT, 0.6)
    b.noeud(-12, 0, 2.6, CREME)
    b.tige("M-5 0 L17 0 M12 0 L12 6 M17 0 L17 7", c, 1.5)


def m_note(b, c):
    b.tige("M-6 8 L-6 -11 L10 -13 L10 6", c, 1.0)
    b.forme(rond(-10, 9, 5, 3.6, -20), c, 0, SATIN, None)
    b.forme(rond(6, 7, 5, 3.6, -20), c, 0, SATIN, None)


def m_couronne(b, c):
    b.forme("M-13 9 L-16 -9 L-7 0 L0 -12 L7 0 L16 -9 L13 9 Z", OR, 90, SATIN, BRUN, 0.7)
    for px, py in ((-16, -10), (0, -13), (16, -10)):
        b.noeud(px, py, 2.4, c)


def m_ecu(b, c):
    b.forme(rond(0, 0, 11), OR, 45, SATIN, BRUN, 0.8)
    lys(b, 0, 0, 12, BRUN)


def m_feuille(b, c):
    b.forme("M-16 6 C-12 -10 4 -14 17 -8 C14 6 0 13 -16 6 Z", c, 20, SATIN, SAPIN, 0.7)
    b.tige("M-18 8 L12 -5", SAPIN, 0.7)


def m_croix(b, c):
    croix(b, 0, 14, 28, c, True, 1.4)


def m_epee(b, c):
    b.tige("M-17 0 L15 0", ACIER, 1.6)
    b.tige("M-9 -7 L-9 7", c, 1.4)


def m_goupil(b, c):
    """Un petit chien qui court, le nez au vent."""
    b.forme("M-18 -2 C-8 -8 4 -7 10 -5 L16 -10 L22 -5 L16 -1 C14 4 16 8 18 12 L13 12 L8 5 L-6 5 L-12 12 L-17 12 L-13 4 Z", c, 0, SATIN, NUIT, 0.6)
    b.tige("M-18 -2 C-24 -6 -24 -12 -20 -14", c, 1.4)


MOTIFS = {k[2:]: v for k, v in list(globals().items()) if k.startswith("m_")}


def bordures(b, motifs):
    """Deux frises : des cases penchées, et le même petit monde qui court d'un bout à l'autre."""
    teintes = (ROUGE, BLEU, OCRE, SAPIN)
    n = 13
    pas = (L - 24) / n
    for rang, (haut, bas) in enumerate(((9, 45), (341, 377))):
        for y in (haut, bas):
            b.tige(ligne((8, y), (L - 8, y)), BRIQUE if (y == haut) == (rang == 0) else NUIT, 1.2)
        for k in range(n + 1):
            x = 12 + k * pas
            s = 5 if (k + rang) % 2 else -5
            b.tige(ligne((x - s, haut + 3), (x + s, bas - 3)), teintes[k % 4], 1.4)
        for k in range(n):
            with b.place(12 + (k + 0.5) * pas, (haut + bas) / 2, 0.92, 1 if (k + rang) % 2 == 0 else -1):
                MOTIFS[motifs[(k + rang) % len(motifs)]](b, teintes[(k * 3 + rang) % 4])


# --- Les vingt-cinq scènes ------------------------------------------------------------------------------------------

def saint_rene(b):
    sol(b, 30, 720)
    eau(b, 720, 994, 304, 338)
    eglise(b, 110, SOL, 0.98)
    personne(b, 330, SOL, 158, robe=SAPIN, longue=True, manteau=ROUGE, coiffe="mitre", barbe=GRIS, mains=((40, -120), (34, -100)), humeur="ouvert")
    # La tombe, et l'enfant qui en sort.
    for k in range(9):
        a = math.pi + math.pi * (k + 0.5) / 9
        b.tige(ligne((480 + 62 * math.cos(a), 222 + 62 * math.sin(a)), (480 + 88 * math.cos(a), 222 + 88 * math.sin(a))), OR if k % 2 else OCRE, 1.5)
    personne(b, 480, 306, 104, robe=CREME, longue=True, coiffe="cheveux", cheveux=OCRE, humeur="gai", mains=((36, -128), (-34, -126)), ceinture=None)
    b.forme(poly((424, SOL), (430, 286), (534, 286), (540, SOL)), GRIS, 0)
    croix(b, 482, 318, 26, CREME, False, 2.0)
    b.forme(poly((548, SOL), (560, 288), (600, 306), (590, SOL)), ACIER, 0, SATIN)
    # Les salades de l'évêque, en Angleterre.
    for px in (640, 676, 708):
        with b.place(px, 318):
            b.forme("M-16 8 C-20 -6 -10 -16 0 -18 C10 -16 20 -6 16 8 Z", VERT, 90, SATIN, SAPIN)
            b.tige("M0 6 L0 -13 M-6 6 C-9 -2 -8 -7 -5 -11 M6 6 C9 -2 8 -7 5 -11", SAPIN, 0.6)
    poisson(b, 850, 218, 2.1, -1, CIEL, angle=-14, bouche=True)
    with b.place(764, 226, 1.25, 1, 78):
        m_cle(b, OR)
    with b.place(786, 246, 1.1, 1, 100):
        m_cle(b, OCRE)
    vagues(b, 760, 960, 288, 1, (BLEU,), 34, 8)


def dijon(b):
    sol(b)
    tour(b, 300, SOL, 120, 176, GRIS, ROUGE, fenetres=((0.5, 0.32),), porte=True, haut_toit=56)
    # Les deux fils, à la fenêtre du haut.
    b.forme("M322 212 L322 178 C322 158 398 158 398 178 L398 212 Z", NUIT, 90, SATIN)
    personne(b, 342, 254, 82, robe=VERT, mains=(None, (-32, -126)), humeur="gai", jambes=False)
    personne(b, 378, 254, 78, -1, robe=OCRE, mains=(None, (-32, -126)), humeur="triste", jambes=False)
    b.forme(poly((318, 212), (402, 212), (402, 222), (318, 222)), CREME, 0, SATIN, t=0.8)
    b.forme(poly((302, 222), (418, 222), (418, 262), (302, 262)), GRIS, 0, COUCHE, None)
    assises(b, 302, 262, 116, 40, 20)
    b.tige("M300 262 L300 222 M420 262 L420 222", NUIT)
    # Le duc et sa clé.
    personne(b, 180, SOL, 166, robe=NOIR, longue=True, manteau=NOIR, coiffe="chapeau", teinte=NOIR, humeur="fache", mains=((30, -96), (44, -112)), ceinture=ROUGE)
    with b.place(246, 190, 2.0, 1, -80):
        m_cle(b, OR)
    # René revient, la main levée.
    rene(b, 570, SOL, 160, -1, mains=((34, -138), (18, -88)))
    cheval(b, 780, SOL, 0.98, -1, OCRE, crin=TERRE, housse=ROUGE)
    arbre(b, 935, SOL, 176)


def naples(b):
    sol(b, 30, 994, SOL)
    # Le Vésuve fume dans son coin.
    colline(b, 40, 250, SOL, 128, OLIVE, True)
    b.tige("M142 190 C132 172 158 160 146 142 C138 128 156 118 150 106", GRIS, 3.0)
    b.tige("M150 188 C162 170 170 160 162 140", GRIS, 2.2)
    # L'aqueduc, et la file des casques.
    b.forme(poly((268, SOL), (268, 262), (536, 262), (536, SOL)), BRUN, 0)
    b.forme("M282 324 L282 300 C282 276 522 276 536 300 L536 324 Z", NUIT, 0, SATIN, TERRE)
    for k in range(5):
        tete(b, 306 + k * 46, 314, "casque", e=0.92)
        b.tige(ligne((290 + k * 46, 320), (298 + k * 46, 284)), OCRE, 1.0)
    # Le puits.
    personne(b, 588, 292, 128, robe=ACIER, coiffe="casque", mains=((42, -128), (30, -86)), jambes=False, humeur="gai")
    b.tige(ligne((625, 186), (652, 128)), ACIER, 2.2)
    b.tige(ligne((617, 176), (638, 186)), OR, 1.8)
    b.forme("M536 324 L536 268 L642 268 L642 324 Z", GRIS, 0)
    assises(b, 536, 324, 106, 56, 18)
    b.forme(poly((530, 270), (530, 258), (648, 258), (648, 270)), CREME, 0, SATIN)
    # La tour, le roi, qui regarde du mauvais côté.
    rene(b, 846, 232, 122, 1, mains=((22, -140), (24, -86)))
    tour(b, 730, SOL, 220, 108, CREME, creneaux=True, fenetres=((0.25, 0.4), (0.75, 0.4)), porte=True, pas=18)
    banniere(b, 758, 128, 50, 34, BLEU, 1, "lys")
    b.tige("M756 214 L756 122", BRUN, 1.6)
    tete(b, 690, 318, "casque", e=0.9, humeur="gai")


def croissant_(b):
    sol(b)
    b.tige("M512 112 L512 96", OR, 1.2)
    lune(b, 512, 150, 40, OR, 1)
    for k, x in enumerate((250, 330, 410, 614, 694, 774)):
        personne(b, x, SOL, 148, 1 if x < 512 else -1, robe=(ROUGE, SAPIN, BLEU)[k % 3], coiffe="casque", chausses=ACIER, mains=((20, -110), None), manches=ACIER)
        lance(b, x + (26 if x < 512 else -26), 322, x + (26 if x < 512 else -26), 132 + (k % 2) * 10)
        with b.place(x + (6 if x < 512 else -6), 262, 1.02):
            b.forme("M-26 -34 L26 -34 C27 4 14 26 0 36 C-14 26 -27 4 -26 -34 Z", (CREME, OCRE, CREME)[k % 3], 90, t=1.1)
            lune(b, 0, -4, 16, ROUGE if k % 3 != 1 else NUIT)
    rene(b, 126, SOL, 166, mains=((46, -112), (40, -92)))
    lune(b, 196, 204, 15, OR)
    # Le septième n'a pas tout compris.
    personne(b, 892, SOL, 150, -1, robe=OCRE, coiffe="casque", chausses=ACIER, humeur="gai", mains=((34, -122), (30, -84)), manches=ACIER)
    croissant(b, 844, 196, 0.95, -18)
    with b.place(846, 246):
        b.forme("M-12 -8 L12 -8 L9 14 L-9 14 Z", CREME, 90, SATIN, BRUN, 0.8)
        b.tige("M12 -4 C22 -4 20 8 10 8", BRUN, 1.0)
        b.tige("M-4 -14 C-8 -20 0 -24 -4 -30 M5 -14 C1 -20 9 -24 5 -30", GRIS, 0.8)


def lions(b):
    sol(b)
    personne(b, 86, SOL, 156, robe=CREME, coiffe="bonnet", teinte=ROUGE, humeur="gai", mains=((40, -86), (44, -72)), ceinture=ROUGE)
    b.tige("M132 250 L160 276", BRUN, 1.2)
    mouton(b, 182, SOL, 0.95, -1)
    lion(b, 342, SOL, 1.12, -1)
    lion(b, 560, SOL, 1.06, -1, OR, BRUN)
    # Dauphin, dans un lit, un linge sur le front.
    b.forme(poly((676, SOL), (676, 222), (690, 222), (690, 286), (868, 286), (868, 262), (880, 262), (880, SOL), (868, SOL), (868, 312), (690, 312), (690, SOL)), BRUN, 0)
    lion(b, 764, 288, 0.86, -1, OCRE, BRIQUE, "malade", True)
    b.forme("M756 288 C770 252 800 242 832 248 C856 252 866 268 866 290 L756 290 Z", BLEU, 20)
    b.forme(poly((702, 214), (736, 208), (738, 217), (704, 223)), CREME, 0, SATIN, BRUN, 0.7)
    personne(b, 928, SOL, 158, -1, robe=NUIT, longue=True, coiffe="chapeau", teinte=ROUGE, barbe=GRIS, mains=((40, -118), (30, -84)))
    with b.place(872, 188):
        b.forme("M-5 -20 L5 -20 L5 -8 C16 -2 14 16 0 16 C-14 16 -16 -2 -5 -8 Z", CIEL, 90, SATIN)
        b.aplat("M-10 3 C-6 14 6 14 10 3 Z", OR, 0, SATIN)


def baumette(b):
    sol(b, 30, 640)
    eau(b, 640, 994, 306, 338)
    # Là-bas, la Sainte-Baume ; ici, un rocher.
    colline(b, 60, 300, SOL, 200, GRIS, True)
    b.forme("M150 324 C148 270 212 262 214 324 Z", NUIT, 90, SATIN)
    bougie(b, 182, 322, 18)
    for px, h in ((74, 92), (290, 104)):
        arbre(b, px, SOL, h, SAPIN)
    b.forme("M620 336 L640 262 L690 236 L742 230 L800 214 L880 226 L922 262 L950 336 Z", GRIS, 20)
    for d in ("M668 326 L690 268 L742 254", "M770 330 L786 262 L850 246", "M880 326 L892 274"):
        b.tige(d, TERRE, 0.7)
    with b.place(806, 220, 0.62):
        eglise(b, 0, 0, 1.0, CREME, BLEU, 1)
    rene(b, 420, SOL, 162, mains=((44, -84), (48, -70)))
    b.forme(poly((474, 262), (518, 262), (518, 232), (474, 232)), CREME, 0)
    b.forme(poly((468, SOL), (468, 290), (536, 290), (536, SOL)), CREME, 0)
    b.tige("M502 290 L502 326", TERRE, 0.6)
    b.forme(poly((476, 290), (476, 264), (528, 264), (528, 290)), OCRE, 0)
    personne(b, 588, 324, 140, -1, robe=TERRE, longue=True, coiffe="tonsure", mains=((38, -96), (40, -80)), ceinture=CREME, humeur="gai")
    soleil(b, 510, 138, 18)


def fontaines(b):
    # La colline où la ville attend, et l'eau en bas, qui ne veut pas.
    b.forme("M30 338 L30 316 C260 320 420 300 560 236 C640 200 740 190 994 190 L994 338 Z", VERT, 6)
    eau(b, 40, 210, 300, 338)
    with b.place(126, 316):
        b.noeud(-14, -2, 2.6, NOIR)
        b.noeud(14, -2, 2.6, NOIR)
        b.tige("M-10 10 Q0 3 10 10", NOIR, 1.0)
    b.forme(ruban("M150 296 L236 296 L236 262 L330 262 L330 236 L420 236", 13), BRUN, 0, SATIN)
    for x, y in ((236, 296), (236, 262), (330, 262), (330, 236)):
        b.forme(rond(x, y, 9), OCRE, 45, SATIN, t=0.8)
    for k, x in enumerate((304, 386)):
        personne(b, x, 322 - k * 12, 118, 1 if k == 0 else -1, robe=(OCRE, OLIVE)[k], coiffe="bonnet", teinte=ROUGE, mains=((14, -146), (26, -84)), humeur="triste")
    # La fontaine : tout y est, sauf l'eau.
    with b.place(610, 214):
        b.forme("M-58 6 L-50 -28 L50 -28 L58 6 Z", CREME, 0)
        b.forme(poly((-9, -28), (-9, -84), (9, -84), (9, -28)), CREME, 90)
        b.forme("M-34 -84 C-26 -100 26 -100 34 -84 Z", CREME, 0, SATIN)
        b.tige("M-34 -84 C-42 -84 -42 -76 -42 -72 M34 -84 C42 -84 42 -76 42 -72", OCRE, 2.0)
    with b.place(652, 168, 0.55):
        m_goutte(b, BLEU)
    rene(b, 756, 194, 90, -1, mains=((42, -96), (30, -80)), humeur="triste")
    b.forme("M704 136 L722 136 L719 150 L707 150 Z", OR, 90, SATIN, BRUN, 0.8)
    for k, (x, h, l) in enumerate(((830, 62, 44), (882, 84, 40), (930, 58, 46))):
        tour(b, x, 192, l, h, (CREME, GRIS, CREME)[k], (ROUGE, BLEU, ROUGE)[k], pas=14, fenetres=((0.5, 0.55),), haut_toit=26)
    # Dix, vingt, cent écus.
    for k, (x, y) in enumerate(((480, 312), (506, 316), (493, 298), (532, 318), (519, 300), (506, 284))):
        b.forme(rond(x, y, 11, 8), OR, 0, SATIN, BRUN, 0.8)


def treilles(b):
    sol(b)
    # La tente, en Italie.
    b.forme("M40 324 L56 220 L130 132 L206 220 L222 324 Z", CREME, 88)
    for d in ("M130 132 L104 324", "M130 132 L158 324"):
        b.tige(d, ROUGE, 2.0)
    b.forme("M88 324 L112 222 L150 222 L176 324 Z", NUIT, 90, SATIN)
    banniere(b, 132, 100, 38, 26, BLEU, 1)
    b.tige("M130 134 L130 98", BRUN, 1.4)
    rene(b, 116, SOL, 118, mains=((44, -76), (40, -72)))
    table(b, 146, SOL, 60, 48)
    b.forme(poly((150, 268), (182, 262), (190, 269), (160, 274)), CREME, 0, SATIN, BRUN, 0.7)
    b.tige("M150 262 C152 246 160 238 168 236", CIEL, 1.8)
    # Les montagnes, l'hiver, et le messager.
    for x0, x1, h in ((270, 430, 176), (380, 560, 206), (510, 660, 160)):
        colline(b, x0, x1, SOL, h, GRIS, True)
        m = (x0 + x1) / 2
        b.forme(f"M{m - 34} {SOL - h + 58} L{m - 7} {SOL - h - 2} Q{m} {SOL - h - 7} {m + 7} {SOL - h - 2} L{m + 34} {SOL - h + 58} L{m + 16} {SOL - h + 46} L{m} {SOL - h + 60} L{m - 16} {SOL - h + 46} Z", CREME, 60, SATIN)
    cavalier(b, 470, SOL + 2, 0.80, 1, SAPIN, "bonnet", ((48, -146), (30, -122)), galop=True, c=BRIQUE, crin=OCRE, teinte=ROUGE)
    b.forme(poly((506, 190), (532, 180), (537, 192), (511, 202)), CREME, 0, SATIN, BRUN, 0.7)
    for x, y in ((300, 128), (342, 150), (420, 112), (560, 122), (620, 146), (590, 170), (276, 170)):
        etoile(b, x, y, 5, CREME)
    # La treille.
    for x in (716, 816, 916):
        b.forme(ruban(ligne((x, 324), (x, 176)), 8), BRUN, 90, SATIN)
    b.forme(ruban("M690 176 L944 176", 9), BRUN, 0, SATIN)
    b.tige("M716 320 C700 260 740 220 730 180 C760 160 800 190 830 172 C870 160 900 188 930 172", SAPIN, 2.4)
    for k, x in enumerate((742, 778, 850, 886)):
        with b.place(x, 204 + (k % 2) * 8, 1.35):
            m_raisin(b, BRIQUE if k % 2 else NUIT)
    for x in (706, 762, 800, 836, 872, 924):
        with b.place(x, 166 + (x % 3) * 4, 1.1, 1 if x % 2 else -1):
            m_feuille(b, VERT)
    personne(b, 856, SOL, 128, -1, robe=OLIVE, coiffe="chapeau", teinte=OCRE, mains=((40, -116), (30, -92)), humeur="gai")


def jeanne(b):
    sol(b)
    eglise(b, 120, SOL, 0.96)
    rene(b, 330, SOL, 164, mains=((40, -92), (34, -86)))
    personne(b, 452, SOL, 158, -1, robe=ROUGE, longue=True, manteau=OR, coiffe="hennin", teinte=ROUGE, cheveux=OCRE, mains=((40, -92), (24, -80)), ceinture=OR)
    coeur(b, 392, 128, 0.85, ROUGE)
    # Le cuisinier et son plateau.
    personne(b, 660, SOL, 160, -1, robe=CREME, coiffe="toque", humeur="gai", mains=((58, -104), (52, -90)), ceinture=ROUGE)
    b.forme("M534 232 L650 232 L638 244 L546 244 Z", ACIER, 0, SATIN)
    for px, py in ((556, 224), (580, 224), (604, 224), (628, 224), (568, 209), (592, 209), (616, 209), (580, 194), (604, 194), (592, 180)):
        b.forme(f"M{px - 13} {py} Q{px} {py - 11} {px + 13} {py} Q{px} {py + 11} {px - 13} {py} Z", CREME, 0, SATIN, OCRE, 0.9)
    table(b, 730, SOL, 190, 56, OCRE)
    b.forme("M758 262 C754 226 790 214 806 214 C824 214 858 226 854 262 Z", CREME, 80, SATIN, BRUN)
    for px in (780, 806, 832):
        b.noeud(px, 240, 4.0, ROUGE)
    with b.place(888, 262):
        b.forme("M-12 0 L-15 -34 L15 -34 L12 0 Z", VERT, 90, SATIN)
        for px in (-8, 0, 8):
            b.tige(f"M{px} -34 L{px * 1.6} -58", SAPIN, 1.0)
            b.noeud(px * 1.7, -61, 5, ROUGE if px else OR)
    for px, py in ((740, 130), (800, 116), (860, 132)):
        with b.place(px, py, 0.9):
            b.forme("M-13 12 C-10 4 -11 -10 0 -13 C11 -10 10 4 13 12 Z", OR, 90, SATIN, BRUN)
            b.noeud(0, 15, 3.4, BRUN)


def mystere(b):
    sol(b)
    # L'estrade : le paradis, l'enfer, et beaucoup de texte.
    b.forme(poly((50, 292), (50, 278), (560, 278), (560, 292)), OCRE, 0, SATIN)
    for x in (70, 190, 310, 430, 540):
        b.forme(poly((x - 6, SOL), (x - 6, 292), (x + 6, 292), (x + 6, SOL)), BRUN, 90, SATIN, t=0.8)
    b.forme("M52 278 L52 128 C70 142 96 138 112 128 C130 142 156 140 170 128 L170 142 C150 158 130 156 112 146 C100 170 84 220 82 278 Z", BLEU, 84)
    # Un ange.
    for s in (1, -1):
        with b.place(246, 214, 1, s):
            b.forme("M8 4 C22 -30 52 -44 66 -40 C62 -26 66 -18 56 -6 C48 8 28 18 10 18 Z", CREME, 40, SATIN, BRUN, 0.8)
    personne(b, 246, 278, 124, robe=OR, longue=True, cheveux=OCRE, mains=((30, -122), (26, -98)), ceinture=ROUGE, humeur="ouvert")
    b.tige(rond(247, 148, 15, 5), OR, 1.6)
    # Un diable.
    personne(b, 378, 278, 120, -1, robe=BRIQUE, chausses=BRIQUE, manches=BRIQUE, teint=ROUGE, coiffe="tonsure", mains=((38, -118), (30, -90)), humeur="fache", ceinture=NOIR)
    b.tige("M368 162 C362 152 362 146 368 140 M386 162 C394 152 394 146 388 140", NOIR, 1.6)
    b.tige("M392 226 C414 232 424 214 418 202", BRIQUE, 2.0)
    lance(b, 346, 270, 346, 158, NOIR, None)
    b.tige("M334 156 L334 142 M346 158 L346 136 M358 156 L358 142 M334 156 L358 156", NOIR, 1.5)
    # La gueule d'enfer.
    b.forme("M450 278 C440 210 474 176 520 180 C552 184 560 206 556 226 L520 216 L506 236 L494 218 L480 240 L488 262 L502 250 L512 268 L528 254 L556 262 L556 278 Z", SAPIN, 20)
    b.noeud(516, 196, 5, OR)
    for px in (470, 484):
        b.aplat(f"M{px} 276 C{px - 10} 262 {px} 254 {px + 2} 244 C{px + 8} 256 {px + 12} 266 {px + 6} 276 Z", ROUGE, 90, SATIN)
    # Le public : trois soleils que cela dure.
    for k in range(3):
        soleil(b, 640 + k * 118, 124 + (0 if k == 1 else 10), 15)
    assis(b, 700, SOL, 122, -1, ROUGE, "couronne", 0x8A6A4C, "dort", semis=True, siege=OR)
    assis(b, 800, SOL, 110, -1, SAPIN, "bonnet", humeur="dort", siege=BRUN, teinte=OCRE)
    assis(b, 884, SOL, 108, -1, OCRE, "voile", humeur="ouvert", siege=BRUN)
    assis(b, 960, SOL, 110, -1, BLEU, "chapeau", humeur="dort", siege=BRUN, teinte=ROUGE)


def coeur_epris(b):
    sol(b)
    # La forêt de Longue Attente.
    for x, h, c in ((80, 176, SAPIN), (176, 150, VERT), (262, 186, SAPIN)):
        arbre(b, x, SOL, h, c)
    personne(b, 134, SOL, 92, robe=OCRE, coiffe="tonsure", barbe=CREME, humeur="dort", mains=((14, -90), (12, -80)), longue=True)
    # Désir, puis Cœur, avec des ailes au casque.
    cavalier(b, 392, SOL, 0.86, 1, VERT, "chapeau", ((40, -130), (30, -120)), c=CREME, crin=OCRE, teinte=ROUGE, housse=SAPIN, humeur="gai")
    cavalier(b, 612, SOL, 1.0, 1, ACIER, "casque", ((40, -138), (28, -124)), c=BRIQUE, crin=OR, housse=ROUGE, chausses=ACIER)
    coeur(b, 612, 108, 0.62, ROUGE, ailes=True)
    lance(b, 600, 240, 740, 128)
    # Douce Merci, là-haut.
    personne(b, 890, 224, 106, -1, robe=ROUGE, longue=True, coiffe="hennin", teinte=BLEU, cheveux=OCRE, mains=((34, -124), (24, -86)))
    tour(b, 822, SOL, 130, 112, CREME, creneaux=True, fenetres=((0.24, 0.42), (0.76, 0.42)), porte=True, pas=18)


def armure(b):
    sol(b)
    b.forme(poly((40, SOL), (40, 120), (700, 120), (700, SOL)), CREME, 0)
    # Le vent, et trois fenêtres ouvertes.
    for k, x in enumerate((92, 196, 300)):
        b.forme(f"M{x - 34} 252 L{x - 34} 176 C{x - 34} 132 {x + 34} 132 {x + 34} 176 L{x + 34} 252 Z", CIEL, 0, SATIN, BRUN, 1.2)
        b.tige(f"M{x} 146 L{x} 252 M{x - 34} 200 L{x + 34} 200", BRUN, 1.2)
    for y, x1 in ((164, 390), (190, 420), (216, 400), (240, 376)):
        b.tige(f"M70 {y} C150 {y - 16} 200 {y + 14} 280 {y} C320 {y - 8} {x1 - 26} {y - 6} {x1} {y - 2} C{x1 + 16} {y} {x1 + 14} {y - 16} {x1} {y - 13}", BLEU, 1.7)
    # Celles qu'on bouche.
    for x in (560, 654):
        b.forme(f"M{x - 34} 252 L{x - 34} 176 C{x - 34} 132 {x + 34} 132 {x + 34} 176 L{x + 34} 252 Z", OCRE, 40, COUCHE, BRUN, 1.2)
        for px, py in ((x - 30, 246), (x + 30, 246), (x - 30, 196), (x + 30, 196), (x, 142)):
            b.noeud(px, py, 3.0, NOIR)
    # L'armure éternue.
    personne(b, 462, SOL, 172, robe=ACIER, chausses=ACIER, coiffe="casque", teint=CIEL, humeur="ouvert", mains=((26, -96), (20, -84)), ceinture=OCRE)
    for px, py, r in ((452, 226, 6), (470, 256, 5), (446, 270, 5), (474, 208, 5), (456, 300, 4), (430, 238, 4)):
        b.forme(rond(px, py, r, r * 0.8), BRUN, 0, SATIN, None)
    b.forme("M438 196 C452 206 474 206 486 196 L488 208 C474 216 452 216 436 208 Z", ROUGE, 0, SATIN)
    b.forme("M442 206 L432 246 L446 246 L452 210 Z", ROUGE, 90, SATIN)
    for px, py in ((500, 172), (512, 184), (516, 164), (528, 176)):
        with b.place(px, py, 0.42, 1, -70):
            m_goutte(b, BLEU)
    # Le valet et son marteau.
    personne(b, 760, SOL, 152, -1, robe=ROUGE, coiffe="bonnet", mains=((58, -126), (40, -108)), chausses=NUIT, humeur="gai")
    b.tige("M694 200 L716 192", BRUN, 1.8)
    b.forme(poly((684, 194), (690, 210), (700, 207), (694, 190)), ACIER, 0, SATIN)
    rene(b, 890, SOL, 164, -1, mains=((34, -86), (-22, -82)), humeur="triste")


def tournoi(b):
    sol(b)
    # La loge des dames, et le voile au bout de sa lance.
    b.forme(poly((44, SOL), (44, 236), (300, 236), (300, SOL)), ROUGE, 90)
    for k in range(4):
        lys(b, 78 + k * 64, 282, 30)
    for k, (x, c, t) in enumerate(((92, BLEU, ROUGE), (166, OR, BLEU), (238, SAPIN, ROUGE))):
        personne(b, x, 306, 150, robe=c, longue=True, coiffe="hennin", teinte=t, cheveux=(OCRE, BRUN, TERRE)[k], mains=((26, -112), (24, -96)), humeur=("gai", "", "gai")[k])
        b.forme(poly((x - 30, 306), (x - 30, 238), (x + 34, 238), (x + 34, 306)), ROUGE, 90, COUCHE, None)
    for k in range(4):
        lys(b, 78 + k * 64, 282, 30)
    b.forme(poly((38, 246), (38, 232), (306, 232), (306, 246)), OR, 0, SATIN)
    lance(b, 330, SOL, 330, 116)
    b.forme("M332 126 C356 120 372 138 392 128 C388 150 396 164 384 178 C366 170 352 182 332 172 Z", CREME, 20, SATIN, GRIS)
    # Le menteur, à cheval sur la barrière.
    for x in (424, 500, 576):
        b.forme(poly((x - 6, SOL), (x - 6, 244), (x + 6, 244), (x + 6, SOL)), BRUN, 90, SATIN)
    b.forme(poly((404, 262), (404, 248), (600, 248), (600, 262)), OCRE, 0, SATIN)
    b.forme(poly((404, 300), (404, 288), (600, 288), (600, 300)), OCRE, 0, SATIN)
    with b.place(500, 252):
        b.forme("M-34 -4 C-14 8 14 8 34 -4 L30 -22 C16 -8 -14 -8 -30 -24 Z", BRIQUE, 10, SATIN)
    personne(b, 500, 280, 130, -1, robe=ACIER, jambes=False, coiffe="cheveux", humeur="fache", mains=((12, -84), (14, -76)))
    b.forme(ruban("M494 242 L484 272 L490 300", 11), ACIER, 90, SATIN, t=0.8)
    # Deux qui s'expliquent.
    for s, x, c in ((1, 726, BLEU), (-1, 884, ROUGE)):
        personne(b, x, SOL, 160, s, robe=c, chausses=ACIER, manches=ACIER, coiffe="casque", mains=((30, -92), (44, -140)), humeur="fache")
        b.forme(poly((x + s * 44, 176), (x + s * 38, 166), (x + s * 78, 122), (x + s * 90, 134)), BRUN, 45, SATIN)
    for a in range(8):
        k = a * math.pi / 4
        b.tige(ligne((806 + 12 * math.cos(k), 118 + 12 * math.sin(k)), (806 + 24 * math.cos(k), 118 + 24 * math.sin(k))), OR, 1.6)


def sebille(b):
    sol(b)
    for x, y in ((70, 118), (190, 142), (330, 112), (470, 136), (640, 116), (560, 158), (260, 170)):
        etoile(b, x, y, 6, OR)
    lune(b, 410, 150, 22, CREME)
    lion(b, 176, SOL, 1.02, 1, OR, None, "dort", taches=True)
    # La tombe d'un gardien : son nom, sa lanterne, ses clés.
    b.forme("M330 326 L336 288 C360 270 470 270 494 288 L500 326 Z", VERT, 10)
    b.forme("M378 284 L378 206 C378 176 452 176 452 206 L452 284 Z", GRIS, 90)
    croix(b, 415, 262, 58, CREME, False, 2.6)
    for px in (346, 362, 470, 486):
        with b.place(px, 282, 0.62):
            b.tige("M0 6 L0 26", SAPIN, 1.4)
            m_fleur(b, ROUGE if px % 4 else CREME)
    with b.place(536, 312, 1.3, 1, 8):
        m_cle(b, OCRE)
    with b.place(580, 300):
        b.forme("M-12 24 L-12 -8 L12 -8 L12 24 Z", OR, 90, SATIN, BRUN)
        b.forme("M-15 -8 L0 -24 L15 -8 Z", BRUN, 90, SATIN)
        b.tige("M-6 -20 C-8 -36 8 -36 6 -20", BRUN, 1.2)
        b.aplat("M0 18 C-6 10 -3 4 0 -2 C3 4 6 10 0 18 Z", ROUGE, 90, SATIN)
    rene(b, 672, SOL, 160, -1, mains=((22, -88), (20, -80)), humeur="triste", penche=8)
    eglise(b, 850, SOL, 1.05)


def gardons(b):
    sol(b, 30, 250)
    eau(b, 250, 994, 290, 338)
    tour(b, 44, SOL, 54, 132, CREME, BLEU, fenetres=((0.5, 0.66),), pas=17)
    b.forme(poly((98, SOL), (98, 250), (186, 250), (186, SOL)), CREME, 0)
    assises(b, 98, SOL, 88, 76, 17)
    b.forme(poly((90, 250), (108, 214), (176, 214), (194, 250)), BLEU, 70)
    fenetre(b, 122, 284, 1.1)
    fenetre(b, 160, 284, 1.1)
    bateau(b, 430, 296, 0.98, 1, (SAPIN, OR, ROUGE), mat=False)
    rene(b, 420, 284, 148, 1, mains=((46, -112), (40, -98)), humeur="gai")
    b.tige("M452 184 C510 130 560 116 602 118", BRUN, 1.8)
    b.tige("M602 118 L604 236", GRIS, 0.7)
    poisson(b, 604, 254, 1.0, 1, CIEL, True, -80)
    for x, y, a, c, s in ((690, 262, -28, ROUGE, 1), (770, 240, -12, CIEL, -1), (850, 266, -30, OCRE, -1), (930, 246, -14, CIEL, -1)):
        poisson(b, x, y, 1.15, s, c, x != 850, a)
    vagues(b, 640, 980, 288, 1, (CIEL,), 34, 8)
    # L'horloge arrive.
    personne(b, 300, 292, 116, 1, robe=ROUGE, coiffe="bonnet", mains=((6, -150), (30, -140)), jambes=False)
    with b.place(304, 150):
        b.forme(poly((-24, 26), (-24, -20), (0, -40), (24, -20), (24, 26)), OCRE, 90)
        b.forme(rond(0, 0, 16), CREME, 0, SATIN, BRUN)
        b.tige("M0 0 L0 -11 M0 0 L8 4", NOIR, 1.2)


def louis_xi(b):
    sol(b)
    tour(b, 50, SOL, 84, 150, GRIS, BLEU, porte=True, fenetres=((0.5, 0.62),))
    arbre(b, 190, SOL, 160)
    # L'Anjou, brodé sur un drap, et chacun tire de son côté.
    b.forme("M396 214 C450 238 580 238 636 214 L652 268 C590 296 446 296 382 268 Z", VERT, 0)
    with b.place(516, 270, 0.52):
        tour(b, -90, 0, 44, 66, CREME, ROUGE, pas=16, fenetres=())
        tour(b, -30, 0, 60, 84, CREME, BLEU, pas=16, fenetres=((0.5, 0.6),))
        tour(b, 44, 0, 44, 66, CREME, ROUGE, pas=16, fenetres=())
    b.tige("M400 254 C450 276 590 276 636 252", CIEL, 2.2)
    rene(b, 330, SOL, 166, 1, mains=((48, -98), (44, -84)), humeur="triste", angle=-8)
    personne(b, 712, SOL, 166, -1, robe=NOIR, longue=True, manteau=TERRE, coiffe="chapeau", teinte=NOIR, humeur="fache", mains=((48, -98), (44, -84)), angle=8, ceinture=None)
    for k in range(3):
        b.noeud(698 + k * 9, 164 - (k % 2) * 2, 2.6, OR)
    # Et derrière lui, monsieur le maire.
    b.forme(poly((800, SOL), (800, 200), (980, 200), (980, SOL)), CREME, 0)
    assises(b, 800, SOL, 180, 126, 18)
    b.forme(poly((790, 200), (890, 138), (990, 200)), BLEU, 70)
    fenetre(b, 836, 236, 1.2)
    fenetre(b, 944, 236, 1.2)
    banniere(b, 890, 100, 40, 26, ROUGE)
    b.tige("M888 142 L888 98", BRUN, 1.4)
    personne(b, 890, SOL, 118, -1, robe=ROUGE, longue=True, coiffe="chapeau", teinte=ROUGE, humeur="gai", mains=((24, -90), (-20, -90)), ceinture=OR)


def duchesse(b):
    sol(b)
    # Deux autruches, un porc-épic.
    for x, s, e in ((100, 1, 1.0), (196, -1, 0.86)):
        with b.place(x, SOL, e, s):
            b.tige("M-6 -50 L-10 0 L2 0 M8 -50 L10 0 L22 0", ROSE, 2.0)
            b.forme("M-44 -62 C-46 -90 -10 -98 16 -88 C34 -80 34 -58 14 -50 C-10 -44 -38 -46 -44 -62 Z", NOIR, 20)
            b.forme("M-36 -70 C-60 -82 -58 -60 -48 -56 C-58 -50 -46 -42 -36 -52 Z", CREME, 20, SATIN, BRUN, 0.7)
            b.forme(ruban("M22 -78 C40 -100 26 -130 34 -156", 8), ROSE, 90, SATIN, t=0.8)
            b.forme("M24 -160 C26 -174 44 -174 46 -164 L62 -160 L46 -154 C38 -148 26 -150 24 -160 Z", ROSE, 0, SATIN, t=0.8)
            b.noeud(38, -163, 2.4, NOIR)
    # La cage, et la duchesse à table.
    b.forme(poly((330, SOL), (330, 306), (640, 306), (640, SOL)), OCRE, 0, SATIN)
    with b.place(470, 306):
        b.tige("M-14 -20 L-18 0 M10 -20 L14 0", OCRE, 2.4)
        b.forme("M-84 -36 C-70 -96 -20 -118 20 -112 C60 -106 66 -60 40 -34 C10 -8 -40 -8 -84 -36 Z", BLEU, 16)
        b.forme("M-60 -48 C-40 -88 6 -84 14 -58 C0 -34 -34 -30 -60 -48 Z", CIEL, 30, SATIN)
        b.forme("M-80 -40 L-120 -22 L-104 -44 L-126 -56 L-88 -58 Z", SAPIN, 0, SATIN)
        b.forme("M18 -110 C14 -146 64 -156 70 -124 C72 -106 58 -92 40 -92 Z", BLEU, 80, SATIN)
        b.forme("M68 -132 L98 -122 L68 -112 Z", OR, 0, SATIN, BRUN)
        b.noeud(54, -128, 3.4, NOIR)
        for k in range(6):
            b.noeud(22 + k * 8, -98 + (k * (5 - k)) * 1.3, 3.2, CREME)
        b.forme("M26 -148 L22 -168 L33 -158 L41 -172 L49 -158 L60 -168 L58 -148 Z", OR, 90, SATIN, BRUN)
    table(b, 560, 306, 60, 40, CREME)
    b.forme("M572 256 C566 236 596 226 608 238 C616 248 604 258 590 258 Z", BRIQUE, 30, SATIN)
    b.tige("M606 238 L622 224", CREME, 3.0)
    for k in range(9):
        x = 340 + k * 36.2
        b.tige(f"M{x} 304 L{x} 170 Q{x + (485 - x) * 0.25} 112 485 96", BRUN, 1.0)
    b.tige("M334 236 L636 236", BRUN, 1.2)
    b.noeud(485, 92, 6, OR)
    # Le boucher, encore lui.
    personne(b, 720, SOL, 158, -1, robe=CREME, coiffe="bonnet", teinte=ROUGE, ceinture=ROUGE, mains=((44, -104), (40, -92)))
    b.forme("M640 222 C632 204 662 192 676 204 C686 214 674 226 660 226 Z", BRIQUE, 30, SATIN)
    for x, s, y in ((830, 1, SOL), (906, -1, SOL)):          # le couple de singes
        with b.place(x, y, 1.05, s):
            b.tige("M-18 -8 C-46 -6 -44 -46 -30 -50", BRUN, 2.6)
            b.forme("M-18 0 C-26 -40 -8 -58 6 -56 C20 -52 22 -26 20 0 Z", BRUN, 80)
            b.forme(rond(8, -66, 15), BRUN, 80, SATIN)
            b.forme(rond(12, -64, 9.5), CHAIR, 80, SATIN, None)
            b.noeud(9, -67, 1.8, NOIR)
            b.noeud(16, -67, 1.8, NOIR)
            b.tige("M8 -60 Q12 -56 17 -60", TERRE, 0.8)
            b.forme(ruban("M8 -42 L28 -52 L26 -70", 7), BRUN, 0, SATIN, t=0.8)
    with b.place(966, SOL, 0.9, -1):
        for k in range(12):
            a = math.pi * (0.12 + 0.80 * k / 11)
            b.tige(ligne((-4 - 18 * math.cos(a), -14 - 14 * math.sin(a)), (-4 - 42 * math.cos(a), -14 - 40 * math.sin(a))), CREME if k % 2 else NOIR, 1.6)
        b.forme("M-26 0 C-28 -28 16 -34 34 -8 L30 0 Z", TERRE, 20, SATIN)
        b.noeud(24, -11, 1.9, CREME)


def tapisserie(b):
    sol(b)

    def morceau(x, y, l, h, angle=0.0, tetes=3):
        with b.place(x, y, 1, 1, angle):
            b.forme(poly((0, 0), (l, 0), (l, h), (0, h)), NUIT, 0)
            for k in range(tetes):
                px = l * (k + 0.7) / (tetes + 0.4)
                b.tige(f"M{l * 0.5} {h * 0.86} C{l * 0.5} {h * 0.5} {px} {h * 0.7} {px} {h * 0.42}", ROUGE, 2.0)
                b.noeud(px, h * 0.36, max(3.4, h * 0.10), ROUGE)
                b.noeud(px + 1.4, h * 0.33, 1.2, OR)
            for k in range(int(l // 9)):
                b.tige(f"M{k * 9 + 4} {h} L{k * 9 + 4} {h + 5}", OCRE, 0.8)

    # Les pieds du chanoine.
    b.forme(poly((40, SOL), (40, 140), (190, 140), (190, SOL)), CREME, 0)
    assises(b, 40, SOL, 150, 186, 22)
    b.forme("M76 324 L76 214 C76 168 156 168 156 214 L156 324 Z", BRUN, 90)
    b.noeud(144, 262, 4, OR)
    morceau(176, 312, 120, 15, 0, 4)
    personne(b, 236, 314, 156, -1, robe=NOIR, longue=True, coiffe="tonsure", humeur="gai", mains=((26, -90), (22, -84)), ceinture=ROUGE)
    # L'oranger frileux.
    arbre(b, 430, 296, 176, SAPIN, fruits=OCRE)
    b.forme("M396 324 L388 284 L472 284 L464 324 Z", BRIQUE, 0)
    morceau(398, 206, 66, 58, 0, 3)
    # Le cheval qui n'a plus froid.
    cheval(b, 640, SOL, 1.04, 1, OCRE, None, TERRE)
    morceau(590, 224, 92, 52, 0, 3)
    # L'évêque et ses trois cents francs.
    personne(b, 836, SOL, 160, -1, robe=ROUGE, longue=True, manteau=OR, coiffe="mitre", mains=((46, -94), (40, -84)), humeur="gai")
    with b.place(772, 232):
        b.forme("M-14 16 C-22 -2 -10 -10 -6 -16 L6 -16 C10 -10 22 -2 14 16 Z", BRUN, 90, SATIN)
        b.tige("M-7 -14 L7 -14", OR, 1.6)
    for x, y in ((748, 316), (764, 318), (756, 304)):
        b.forme(rond(x, y, 9, 7), OR, 0, SATIN, BRUN, 0.7)
    rene(b, 940, SOL, 160, -1, mains=((12, -128), (24, -86)), humeur="triste")


def triboulet(b):
    sol(b)
    assis(b, 156, SOL, 142, 1, BLEU, "couronne", 0x8A6A4C, "gai", mains=((40, -74), (30, -58)), semis=True, siege=OR, manches=BRIQUE)
    # Le fou, habillé comme un prince.
    personne(b, 350, SOL, 166, -1, robe=ROUGE, chausses=VERT, coiffe="fou", teinte=ROUGE, humeur="gai", mains=((46, -122), (-34, -118)), manteau=OR)
    with b.place(402, 176, 1.0, 1, 24):
        b.tige("M0 40 L0 0", BRUN, 2.0)
        tete(b, 0, -14, "fou", e=0.66, humeur="gai")
    for x, y in ((250, 128), (270, 112), (292, 130)):
        with b.place(x, y, 0.8):
            m_note(b, NUIT)
    mouton(b, 520, SOL, 1.15, -1)
    # Deux savants, un seul livre.
    for s, x, c in ((1, 690, SAPIN), (-1, 886, BRIQUE)):
        personne(b, x, SOL, 162, s, robe=c, longue=True, coiffe="chapeau", teinte=NOIR, barbe=GRIS if s > 0 else CREME, humeur="ouvert" if s > 0 else "fache", mains=((54, -100), (50, -88)), ceinture=None)
    b.forme(poly((742, 204), (788, 212), (834, 204), (834, 246), (788, 254), (742, 246)), CREME, 0, SATIN, BRUN, 1.2)
    b.tige("M788 212 L788 254", BRUN, 1.2)
    for k in range(3):
        b.tige(f"M750 {214 + k * 10} L780 {219 + k * 10} M796 {219 + k * 10} L826 {214 + k * 10}", NUIT, 0.7)
    with b.place(788, 142, 1.5):
        b.tige("M-9 -10 C-10 -26 12 -26 11 -10 C10 0 1 0 1 9", ROUGE, 2.4)
        b.noeud(1, 18, 3.0, ROUGE)


def roi_mort(b):
    sol(b)
    # Le modèle, sur son trône.
    assis(b, 170, SOL, 156, 1, BLEU, "couronne", 0x8A6A4C, "gai", mains=((34, -92), (30, -58)), semis=True, siege=OR, manches=BRIQUE)
    # Le peintre.
    personne(b, 420, SOL, 160, 1, robe=OLIVE, coiffe="bonnet", teinte=ROUGE, mains=((56, -106), (28, -80)))
    b.tige("M476 212 L506 198", BRUN, 1.6)
    b.forme("M430 236 C446 222 470 230 466 244 C460 254 436 254 430 236 Z", OCRE, 20, SATIN, BRUN)
    for k, c in enumerate((ROUGE, BLEU, CREME)):
        b.noeud(442 + k * 8, 238 - (k % 2) * 3, 2.6, c)
    # Le tableau : le même, en plus mince.
    for d in ("M560 200 L520 326", "M720 200 L760 326"):
        b.tige(d, BRUN, 3.0)
    b.forme(poly((512, 304), (512, 104), (768, 104), (768, 304)), OCRE, 0)
    b.forme(poly((526, 290), (526, 118), (754, 118), (754, 290)), NUIT, 0, SATIN, BRUN)
    with b.place(640, 290, 1.12):
        b.forme("M-46 0 L-46 -132 L-34 -132 L-34 -50 L28 -50 L28 0 L18 0 L18 -40 L-34 -40 L-34 0 Z", OR, 90, SATIN)
        b.forme("M-28 -104 C-34 -60 -30 -44 -26 -40 L40 -40 C46 -30 44 -12 44 0 L22 0 C24 -14 20 -26 12 -28 L-28 -28 Z", BRIQUE, 80)
        b.tige("M-4 -106 L-6 -44", CREME, 2.0)
        for k in range(5):
            b.tige(f"M{-20 + k * 0.6} {-96 + k * 10} Q-4 {-90 + k * 10} {12 - k * 0.6} {-96 + k * 10}", CREME, 1.5)
        b.tige("M12 -98 L30 -76 L48 -88 M-20 -98 L-30 -74 L-8 -62", CREME, 1.8)
        b.tige("M48 -88 L54 -94 M48 -88 L56 -87 M48 -88 L54 -82", CREME, 1.0)
        b.tige("M52 -52 L52 -124", OR, 2.0)
        tete(b, -4, -122, "os", e=1.05)
    # Un ami, qui n'ose rien dire.
    personne(b, 872, SOL, 154, -1, robe=ROUGE, longue=True, coiffe="chapeau", teinte=SAPIN, mains=((10, -128), (22, -84)), humeur="ouvert")
    bougie(b, 960, SOL, 44)
    bougie(b, 984, SOL, 32)


def tonneau_(b):
    eau(b, 30, 760, 288, 338)
    sol(b, 760, 994)
    lune(b, 118, 142, 24, OR)
    for x, y in ((190, 118), (250, 156), (330, 116), (620, 132), (690, 112), (74, 200), (560, 108)):
        etoile(b, x, y, 6, OR)
    bateau(b, 400, 292, 1.34, 1, (ROUGE, OR, SAPIN), mat=False)
    for x, c in ((258, OLIVE), (318, OCRE)):
        personne(b, x, 286, 118, 1, robe=c, jambes=False, coiffe="bonnet", teinte=ROUGE, mains=((34, -84), (30, -76)))
        b.tige(ligne((x + 30, 218), (x - 24, 326)), BRUN, 2.4)
    # Le roi voyage couché. Sa couronne, non.
    with b.place(400, 268):
        b.forme("M-46 0 C-62 -18 -62 -44 -46 -62 L46 -62 C62 -44 62 -18 46 0 Z", OCRE, 0)
        for d in ("M-54 -20 L54 -20", "M-56 -40 L56 -40"):
            b.tige(d, BRUN, 0.8)
        for px in (-40, -24, 24, 40):
            b.tige(f"M{px} 1 C{px * 1.28} -18 {px * 1.28} -44 {px} -63", TERRE, 2.0)
        b.forme("M-15 -62 L-20 -86 L-8 -74 L0 -92 L8 -74 L20 -86 L15 -62 Z", OR, 90, SATIN, BRUN)
        for px, py in ((-20, -87), (0, -93), (20, -87)):
            b.noeud(px, py, 2.8, ROUGE)
        b.noeud(-8, -31, 2.6, NOIR)
        b.noeud(8, -31, 2.6, NOIR)
    personne(b, 520, 284, 148, -1, robe=SAPIN, longue=True, manteau=NUIT, coiffe="voile", mains=((9, -128), (26, -84)))
    eglise(b, 876, SOL, 1.12)
    personne(b, 780, SOL, 104, -1, robe=TERRE, longue=True, coiffe="tonsure", humeur="ouvert", mains=((34, -132), (-30, -128)), ceinture=CREME)


def coeur_(b):
    sol(b)
    b.forme("M330 326 L330 196 C330 96 694 96 694 196 L694 326 Z", CREME, 0)
    b.forme("M356 326 L356 204 C356 122 668 122 668 204 L668 326 Z", NUIT, 90, SATIN, BRUN, 1.4)
    b.forme(poly((372, 326), (372, 284), (652, 284), (652, 326)), GRIS, 0)
    assises(b, 372, 326, 280, 42, 20)
    for k in range(10):
        a = math.pi + math.pi * (k + 0.5) / 10
        for cx in (446, 578):
            b.tige(ligne((cx + 54 * math.cos(a), 232 + 50 * math.sin(a)), (cx + 66 * math.cos(a), 232 + 62 * math.sin(a))), OR, 1.0)
    coeur(b, 446, 236, 1.75, ROUGE, couronne=True, cerne=OR)
    coeur(b, 578, 236, 1.6, BRIQUE, couronne=True, cerne=OR)
    b.tige("M484 244 C500 262 524 262 542 244", OR, 1.8)
    for x in (392, 512, 632):
        bougie(b, x, 284, 30 if x != 512 else 20)
    for s, x, c in ((1, 120, TERRE), (1, 226, BRUN), (-1, 800, BRUN), (-1, 906, TERRE)):
        personne(b, x, SOL, 152 if x in (226, 800) else 146, s, robe=c, longue=True, coiffe="tonsure" if x in (226, 906) else "capuche", teinte=c, mains=((24, -100), (22, -94)), ceinture=CREME, penche=8)
        b.tige(f"M{x + s * 10} 250 L{x + s * 12} 300", CREME, 1.3)


def iolanta(b):
    sol(b)
    # L'opéra : un rideau, une basse, et une princesse aux yeux bandés.
    b.forme(poly((44, 300), (44, 286), (540, 286), (540, 300)), OCRE, 0, SATIN)
    b.forme(poly((52, SOL), (52, 300), (532, 300), (532, SOL)), BRUN, 0)
    for s, x in ((1, 48), (-1, 536)):
        with b.place(x, 286, 1, s):
            b.forme("M0 0 L0 -174 L92 -174 C70 -120 34 -84 30 0 Z", ROUGE, 84)
            b.tige("M14 -6 C16 -80 34 -130 54 -168", BRIQUE, 1.2)
            b.tige("M4 -60 L38 -66", OR, 2.2)
    rene(b, 210, 288, 146, 1, humeur="ouvert", mains=((52, -124), (-26, -116)))
    for x, y in ((268, 142), (292, 124), (318, 144), (262, 116)):
        with b.place(x, y, 0.95):
            m_note(b, NUIT)
    personne(b, 398, 288, 138, -1, robe=CREME, longue=True, cheveux=OCRE, mains=((44, -96), (36, -110)), ceinture=BLEU)
    b.forme(poly((383, 158), (408, 158), (408, 166), (383, 166)), BLEU, 0, SATIN, NUIT, 0.7)
    b.tige("M408 161 L422 158 M408 163 L420 170", BLEU, 1.6)
    # La vraie Yolande, qui lit une affiche de très loin.
    personne(b, 700, SOL, 160, 1, robe=BLEU, longue=True, manteau=OR, coiffe="hennin", teinte=ROUGE, cheveux=OCRE, humeur="gai", mains=((60, -128), (24, -82)))
    b.tige("M730 184 L812 148 M730 190 L812 200", OR, 0.7)
    b.forme(poly((820, 290), (820, 116), (960, 116), (960, 290)), CREME, 0, SATIN, BRUN, 1.4)
    f = 40
    for k, mot in enumerate(("Y", "VO", "ITB", "IENC", "LAIRE")):
        b.lettres(mot, 150 + k * 28 - (0 if k else 0), f, 890, (NUIT,))
        f = max(12, f - 7)
    for x in (836, 944):
        b.tige(ligne((x, 290), (x, SOL)), BRUN, 3.0)


def croix_(b):
    sol(b, 30, 600)
    eau(b, 600, 994, 300, 338)
    rene(b, 92, SOL, 158, 1, mains=((34, -140), (22, -84)), humeur="gai")
    b.forme("M120 176 C132 158 146 172 160 160 C158 176 160 186 146 188 C134 180 128 186 120 176 Z", CREME, 20, SATIN, GRIS)
    croix(b, 208, 318, 150, OR, True, 4.4)
    # 1477.
    cavalier(b, 372, SOL, 0.98, 1, ACIER, "casque", ((36, -140), (28, -124)), c=BRIQUE, crin=OR, housse=OCRE, chausses=ACIER)
    lance(b, 408, 262, 408, 100)
    banniere(b, 410, 108, 78, 56, BLEU, 1, "croix")
    # 1940.
    with b.place(620, 160, 1.0, 1, -8):
        b.forme("M-86 -4 L-104 -36 L-84 -34 L-60 -10 L54 -14 C76 -12 84 -4 84 2 C80 12 40 16 -60 10 Z", SAPIN, 0)
        b.forme("M-16 2 L-46 40 L-20 40 L34 4 Z", OLIVE, 60, SATIN)
        b.forme("M12 -13 C16 -28 38 -28 44 -13 Z", CIEL, 0, SATIN)
        b.forme(rond(-34, 0, 10), CREME, 0, SATIN, None)
        croix(b, -34, 8, 16, ROUGE, True, 1.0)
        b.tige("M88 -24 L88 28", GRIS, 1.8)
    with b.place(812, 300):
        b.forme("M-140 -30 L-120 12 L128 12 L152 -34 L60 -30 L60 -34 L-60 -34 L-60 -30 Z", GRIS, 0)
        b.forme(poly((-44, -34), (-44, -62), (36, -62), (36, -34)), GRIS, 90)
        b.forme(poly((-18, -62), (-22, -98), (12, -98), (12, -62)), OCRE, 90)
        b.tige("M-6 -100 C-16 -118 10 -124 -4 -142 M4 -100 C10 -112 24 -118 18 -134", NOIR, 2.0)
        for px in (-30, -6, 18):
            b.noeud(px, -48, 4.4, NUIT)
        b.tige("M-70 -36 L-104 -52 M-70 -34 L-70 -46", NOIR, 2.4)
        b.tige("M96 -34 L96 -92", BRUN, 1.6)
        banniere(b, 98, -92, 44, 30, CREME, 1)
        croix(b, 116, -66, 23, ROUGE, True, 1.4)
    vagues(b, 610, 984, 314, 1, (CIEL,), 34, 7)


def bon_roi(b):
    sol(b)
    # La statue, plus grande que lui.
    b.forme(poly((446, SOL), (454, 284), (570, 284), (578, SOL)), CREME, 0)
    assises(b, 450, SOL, 124, 42, 20)
    rene(b, 512, 284, 172, 1, robe=OLIVE, manteau=SAPIN, manches=SAPIN, teint=OLIVE, cheveux=SAPIN, semis=False, mains=((30, -96), (24, -78)))
    rene(b, 380, SOL, 138, 1, mains=((34, -92), (20, -80)), humeur="gai", penche=-10)
    # Tout ce qu'il a retrouvé en route.
    lion(b, 92, SOL, 0.72, 1)
    tonneau(b, 196, SOL, 0.86)
    oiseau(b, 196, 268, 1.05, 1, BLEU)
    mouton(b, 276, SOL, 0.8, 1)
    croix(b, 298, 226, 62, OR, True, 2.8)
    poisson(b, 640, 210, 1.15, -1, CIEL, True, 10)
    croissant(b, 726, 180, 1.0, -10)
    coeur(b, 640, 290, 1.1, ROUGE, couronne=True)
    with b.place(720, 300, 1.1):
        personne(b, 0, 24, 88, -1, robe=ROUGE, chausses=VERT, coiffe="fou", teinte=ROUGE, humeur="gai", mains=((34, -124), (-28, -118)))
    lion(b, 846, SOL, 0.66, -1, OR, None, "", taches=True)
    tour(b, 916, SOL, 58, 108, GRIS, BLEU, pas=17, fenetres=((0.5, 0.6),))
    soleil(b, 130, 144, 18)
    lune(b, 880, 140, 20, OR)
    for x, y in ((230, 126), (800, 122), (940, 118)):
        etoile(b, x, y, 6, OR)


SCENES = {
    "saint_rene": (saint_rene, ("poisson", "cle", "feuille")), "dijon": (dijon, ("cle", "lys", "epee")), "naples": (naples, ("goutte", "epee", "couronne")),
    "croissant": (croissant_, ("lune", "epee", "etoile")), "lions": (lions, ("mouton", "couronne", "goupil")), "baumette": (baumette, ("croix", "feuille", "oiseau")),
    "fontaines": (fontaines, ("goutte", "ecu", "poisson")), "treilles": (treilles, ("raisin", "feuille", "oiseau")), "jeanne": (jeanne, ("coeur", "fleur", "lys")),
    "mystere": (mystere, ("note", "etoile", "fleur")), "coeur_epris": (coeur_epris, ("coeur", "feuille", "oiseau")), "armure": (armure, ("epee", "goutte", "feuille")),
    "tournoi": (tournoi, ("epee", "fleur", "lys")), "sebille": (sebille, ("etoile", "fleur", "cle")), "gardons": (gardons, ("poisson", "couronne", "goutte")),
    "louis_xi": (louis_xi, ("lys", "ecu", "cle")), "duchesse": (duchesse, ("oiseau", "couronne", "mouton")), "tapisserie": (tapisserie, ("ecu", "feuille", "etoile")),
    "triboulet": (triboulet, ("note", "mouton", "fleur")), "roi_mort": (roi_mort, ("couronne", "fleur", "lys")), "tonneau": (tonneau_, ("etoile", "poisson", "lune")),
    "coeur": (coeur_, ("coeur", "croix", "fleur")), "iolanta": (iolanta, ("note", "fleur", "coeur")), "croix": (croix_, ("croix", "oiseau", "etoile")),
    "bon_roi": (bon_roi, ("lys", "couronne", "coeur")),
}


def broder(projet, dossier, voulus):
    fiches = json.load(open(os.path.join(projet, "donnees", "souvenirs.json"), encoding="utf-8"))["souvenirs"]
    lettres = police(projet)
    os.makedirs(dossier, exist_ok=True)
    poids = 0
    for k, cle in enumerate(fiches):
        if voulus and cle not in voulus:
            continue
        b = Brodeuse(lettres, 11 + k)
        b.teinte = None
        scene, motifs = SCENES[cle]
        bordures(b, motifs)
        scene(b)
        b.lettres(fiches[cle]["broderie"], 78, 27)
        chemin = os.path.join(dossier, cle + ".webp")
        b.tisser().save(chemin, quality=84, method=6)
        poids += os.path.getsize(chemin)
    # La même toile, sans rien dessus : ce qu'il reste à broder.
    if not voulus or "lin" in voulus:
        Brodeuse(lettres, 3).tisser().save(os.path.join(dossier, "lin.webp"), quality=84, method=6)
    print("%d broderies, %d Ko" % (len(voulus) or len(fiches), poids // 1024))


if __name__ == "__main__":
    a = sys.argv[1:]
    vers = None
    if a and a[0] == "--vers":
        vers, a = a[1], a[2:]
    broder(a[0], vers or os.path.join(a[0], "souvenirs"), a[1:])
