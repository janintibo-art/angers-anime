"""Les airs du jeu : le thème du roi, celui de la cinématique, et tout ce qu'il devient selon l'heure et le lieu.

Presque tout est écrit sur les touches blanches (ré dorien, la, sol, fa) : les morceaux se succèdent et les petites phrases
s'y posent sans jamais grincer. Chaque air se joue une fois, commence et finit pour de bon ; le jeu laisse ensuite un silence
(scripts/maestro.gd). Tout est original.
"""
import numpy as np

import airs_orgue
import airs_pont
import airs_tram
from solfege import (Note, balancer, broder, controler, decaler, degre, duree_de, fauxbourdon, forcer, frapper, garder, gonfler, grille, lire,
                     longueur, plaquer, piquer, repeter, transposer)
from studio import SR, Morceau, finir

# Le thème du roi : la mélodie de la cinématique, avec sa chute de septième, devenue une vraie phrase.
ROI = "d'2 e4 f | b4. a8 a2 | a4 b c' a | f2 d'2 | a2 d'4. c'8 | b4 a g e | f4 g8 f e4 c | d1 |"
ROI_G = "Dm . | G Dm | F Am | F Dm | Dm F | G C | Dm Am | Dm . |"
REINE = "c'4 b8 a g4 a | c'2 a2 | d'4 c'8 b a4 b | g2 e2 | f4 g a4. g8 | f4 e d f | e4 d8 c e4 c | d1 |"
REINE_G = "C Am | F . | G . | C Em | Dm F | Dm . | C Am | Dm . |"
# Le luth de la cinématique : une note qui marche, sa quinte à contretemps.
LUTH = "d8 a f c' a e' f c' | g d' f c' e b d a | a e' b d' a e' f c' | e b f c' d a d a |"
SOUS_LE_ROI = "a2 g4 a | d'2 d'4 c' | c'2 e'4 c' | a2 a4 f | f2 a2 | g2 g4 c' | a2 g4 e | f2 d2 |"


def promenade(a):
    """Le thème du roi, en entier : celui qu'on fredonne en marchant."""
    m = Morceau(a, 88, 4, "cour", 11)
    g, h = grille(ROI_G), grille(REINE_G)
    controler("promenade", lire(ROI), g)
    controler("promenade, reine", lire(REINE), h)
    luth = lire(LUTH, 3, force=0.5)
    # 4 mesures de luth seul, le thème, le thème avec la viole, la reine, un répit, le thème à deux flûtes, la fin.
    A, B, C, D, E, F = 16, 48, 80, 112, 128, 160
    m.jouer("luth", luth, 0.62, -0.30, 0.22)
    m.jouer("luth", decaler(broder(g, "0 2 3 2 4 3 2 3", 45, 0.5, 0.5, 1.6), A), 0.62, -0.30, 0.22)
    m.jouer("luth", decaler(broder(g, "0 3 2 4 3 5 4 3", 45, 0.5, 0.52, 1.6), B), 0.62, -0.30, 0.22)
    m.jouer("harpe", decaler(broder(h, "0 2 3 4 5 4 3 2", 48, 0.5, 0.42, 3.0), C), 0.55, -0.35, 0.35)
    m.jouer("luth", decaler(luth, D), 0.62, -0.30, 0.22)
    m.jouer("luth", decaler(broder(g, "0 2 3 2 4 3 2 3", 45, 0.5, 0.55, 1.6), E), 0.62, -0.30, 0.22)
    m.jouer("luth", decaler(broder(grille("F Am | F Dm | Dm Am | D5 ."), "0 2 3 2 4 3 2 3", 45, 0.5, 0.42, 1.8), F), 0.58, -0.30, 0.22)
    m.jouer("flute_alto", decaler(lire(ROI, force=0.55), A), 0.86, 0.22, 0.40)
    m.jouer("flute_alto", decaler(lire(ROI.replace("d'2 e4 f", "d'2 {f}e4& f").replace("a4 b c' a", "a4 b8 c' d' c' a4"), force=0.62), B), 0.86, 0.22, 0.40)
    m.jouer("viole", decaler(lire(SOUS_LE_ROI, 4, force=0.45), B), 0.55, -0.12, 0.38)
    m.jouer("vielle", decaler(lire(REINE, 4, force=0.6), C), 0.80, -0.05, 0.38)
    m.jouer("flute_alto", decaler(lire("r1 | r4 e'8 d' c' b a4 | r1 | r4 c'8 b a g e4 | r1 | r4 a8 b c' d' c' a | r1 | r4 d'8 c' a2 |", force=0.42), C), 0.70, 0.35, 0.45)
    m.jouer("psalterion", decaler(lire("a'4 r e' r | d' r c' r | e' r c' r | d'1 |", force=0.4), D), 0.45, 0.40, 0.50)
    m.jouer("flute_soprano", decaler(lire(ROI, force=0.52), E), 0.72, 0.28, 0.42)
    m.jouer("flute_tenor", decaler(degre(lire(ROI, 5, force=0.5), -5), E), 0.52, -0.25, 0.42)
    m.jouer("viole", decaler(lire(SOUS_LE_ROI, 4, force=0.5), E), 0.50, -0.05, 0.38)
    m.jouer("flute_alto", decaler(lire("a4 b c' a | f2 d'2 | a2 e4 c | d1 |", force=0.45), F), 0.80, 0.22, 0.45)
    bourdon = [Note(t, 8.2, h_, 0.4) for t in range(B, F + 8, 8) if not D <= t < E for h_ in (38, 45)]
    m.jouer("violoncelle", bourdon, 0.30, 0.10, 0.35)
    m.jouer("violoncelle", [Note(F + 8, 8, x, 0.35) for x in (38, 45)], 0.30, 0.10, 0.35)
    m.jouer("tambour", decaler(frapper("D....t..D...t.t.", 16, 0.25, 0.55), B), 0.30, 0.0, 0.25)
    m.jouer("tambour", decaler(frapper("D....t..D..tt.t.", 8, 0.25, 0.6), E), 0.34, 0.0, 0.25)
    m.jouer("tambourin", decaler(frapper("..t...t.", 8, 0.5, 0.4), E), 0.14, 0.35, 0.30)
    m.allure(F + 6, 86)
    m.allure(F + 15, 62)
    return finir(m.rendre(3.5))


OUVERT = " g4 f8 e4 d8 | e4. r4. |"
CLOS = " g8 f e f e c | d4. r4. |"
PUNCTA = ["d8 e f g4 a8 | b4 a8 g4 a8 | f4 g8 e4 f8 | d4. a4. | d'4 c'8 b4 a8 | g8 a b a4 f8 |",
          "a4 a8 a8 b c' | d'4 c'8 b4 g8 | a8 b c' b a g | a4. e4. | f8 g a g f e | f4 d8 e4 c8 |",
          "d'8 e' d' c' d' c' | b8 c' b a b a | g4 a8 b4 c'8 | d'4. a4. | c'8 b a b a g | a8 g f g f e |",
          "d4 d8 f4 d8 | g4 d8 a4 d8 | b4 d8 c'4 b8 | a4. f4. | g8 a b c' b a | b8 a g a g f |"]


def estampie(a):
    """Une vraie estampie : chaque couplet se joue deux fois, la première laisse la porte ouverte, la seconde la ferme."""
    m = Morceau(a, 153, 3, "cour", 12)
    couplet = 48.0
    ou = 12.0
    joueurs = [("vielle", 0.80, -0.15), ("flute_alto", 0.86, 0.25), ("flute_soprano", 0.70, 0.25), ("chalemie", 0.62, -0.05), ("vielle", 0.80, -0.15)]
    for k, p in enumerate(PUNCTA + PUNCTA[:1]):
        chant = lire(p + OUVERT, 5, 3, 0.55) + decaler(lire(p + CLOS, 5, 3, 0.62), 24)
        nom, volume, pan = joueurs[k]
        grave = -12 if nom == "vielle" else 0
        m.jouer(nom, decaler(chant, ou + k * couplet), volume, pan, 0.32, 0.88, haut=grave)
        if k in (2, 3, 4):                                  # un compagnon à l'octave
            m.jouer("vielle" if k != 4 else "flute_soprano", decaler(forcer(chant, 0.75), ou + k * couplet), 0.45, -0.30 if k != 4 else 0.35, 0.32, 0.80, haut=-12 if k != 4 else 0)
        if k in (1, 3):
            m.jouer("luth", decaler(broder(grille(" | ".join(["D5 .", "G5 .", "D5 .", "D5 .", "G5 .", "D5 .", "C5 .", "A5 ." if n == 0 else "D5 ."][i] for n in (0, 1) for i in range(8)), 3), "0+1+2 r 2 1 r 2", 38, 0.5, 0.45, 1.2), ou + k * couplet), 0.50, -0.35, 0.22)
    fin = ou + 5 * couplet
    coda = lire("d'8 c' b a g f | g8 f e f e c | d2. |", 5, 3, 0.7)
    m.jouer("flute_soprano", decaler(coda, fin), 0.62, 0.30, 0.35)
    m.jouer("vielle", decaler(coda, fin), 0.70, -0.2, 0.32, haut=-12)
    m.jouer("chalemie", decaler(coda, fin), 0.42, 0.0, 0.32)
    # Le bourdon, qu'on relance à chaque mesure comme la roue d'une vielle.
    roue = [Note(t, 3.05, h, f) for t in np.arange(0, fin + 6, 3.0) for h, f in ((50, 0.5), (57, 0.4))]
    m.jouer("viole", roue + [Note(fin + 6, 3, 50, 0.5), Note(fin + 6, 3, 57, 0.4)], 0.40, 0.08, 0.25, 0.98)
    m.jouer("tambour", frapper("D..t..D.tt.t", 2, 0.5, 0.5), 0.36, 0.0, 0.25)
    m.jouer("tambour", decaler(frapper("D..t.tD.tt.t", int((fin - 12) / 6), 0.5, 0.58), 12), 0.38, 0.0, 0.25)
    m.jouer("tambourin", decaler(frapper("..t..td.t..t", int((fin - 108) / 6), 0.5, 0.45), 108), 0.17, 0.38, 0.28)
    m.jouer("mains", decaler(frapper("......d.....", 8, 0.5, 0.6), ou + 3 * couplet), 0.15, -0.45, 0.35)
    m.jouer("tambour", [Note(fin + 6, 1, 60, 0.8, "d")], 0.42, 0.0, 0.3)
    return finir(m.rendre(3.0))


def marche(a):
    """Le marché du roi : un basson qui fait l'important, un hautbois qui lui coupe la parole."""
    m = Morceau(a, 110, 4, "salle", 13)
    va = "g4 b8 a g4 d' | c'8 b a b g4 d | g4 b8 a g4 d' | e'8 d' c' b a2 | g4 b8 a g4 d' | c'8 b a b g4 e | f4 e8 d c4 d8 e | f8 g a f g2 |"
    vg = grille("G . | C G | G . | C Dm | G . | C . | F C | F G |")
    vb = "d'4 d'8 c' b4 g | c'4 c'8 b a4 f | b4 b8 a g4 e | a8 g f e d2 | d'4 d'8 c' b4 g | c'4 c'8 b a4 f | g8 a b g a8 b c' a | b8 a g f g2 |"
    vh = grille("G . | Am F | G Em | F Dm | G . | Am F | G F | G . |")
    controler("marche", lire(va), vg)
    controler("marche, second air", lire(vb), vh)
    L_ = 32.0
    ou = 8.0
    pompe = lambda g, f=0.5: broder(g, "0^ 2+3^ 1^ 2+3^", 43, 1.0, f)
    m.jouer("pizz_grave", broder(grille("G . | G . |"), "0^ r 1^ r", 43, 1.0, 0.6), 0.55, 0.05, 0.22)
    for k, g in enumerate([vg, vg, vh, vg, vh, vg]):
        m.jouer("pizz_grave", decaler(broder(g, "0 r 1 r", 40, 1.0, 0.6), ou + k * L_), 0.55, 0.05, 0.22)
        m.jouer("luth" if k % 2 == 0 else "clavecin", decaler(broder(g, "r 2+3+4^ r 2+3+4^", 45, 1.0, 0.45, 0.5), ou + k * L_), 0.40, -0.38, 0.22)
    m.jouer("basson", decaler(piquer(lire(va, 3, force=0.62), 0.62), ou), 0.80, -0.08, 0.22)
    m.jouer("hautbois", decaler(lire(va, 5, force=0.55), ou + L_), 0.66, 0.24, 0.28, 0.80)
    m.jouer("basson", decaler(lire("g2 b2 | c'2 b2 | g2 b2 | c'2 a4 f | g2 b2 | c'2 c'4 b | a2 g4 e | f2 g2 |", 3, force=0.5), ou + L_), 0.52, -0.12, 0.22, 0.75)
    m.jouer("clarinette", decaler(lire(vb, 4, force=0.55), ou + 2 * L_), 0.74, 0.18, 0.28, 0.86)
    m.jouer("flute_alto", decaler(lire("r1 | r2 r8 a c' a | r1 | r2 r8 d' a f | r1 | r2 r8 a c' a | r1 | r2 r8 g b d' |", force=0.45), ou + 2 * L_), 0.62, 0.42, 0.35, 0.7)
    m.jouer("hautbois", decaler(lire(va, 5, force=0.6), ou + 3 * L_), 0.55, 0.24, 0.28, 0.80)
    m.jouer("flute_soprano", decaler(lire(va.replace("g4 b8 a", "g8 d b a"), 5, force=0.55), ou + 3 * L_), 0.55, 0.40, 0.32, 0.78)
    m.jouer("basson", decaler(piquer(lire(va, 3, force=0.6), 0.62), ou + 3 * L_), 0.55, -0.10, 0.22)
    m.jouer("psalterion", decaler(lire(vb, 5, force=0.5), ou + 4 * L_), 0.62, 0.30, 0.38)
    m.jouer("flute_tenor", decaler(degre(lire(vb, 5, force=0.45), -5), ou + 4 * L_), 0.55, -0.20, 0.35)
    m.jouer("hautbois", decaler(lire(va, 5, force=0.65), ou + 5 * L_), 0.60, 0.20, 0.28, 0.80)
    m.jouer("clarinette", decaler(degre(lire(va, 5, force=0.5), -2), ou + 5 * L_), 0.50, 0.35, 0.28, 0.80)
    m.jouer("basson", decaler(piquer(lire(va, 3, force=0.65), 0.62), ou + 5 * L_), 0.62, -0.10, 0.22)
    fin = ou + 6 * L_
    m.jouer("basson", decaler(lire("g4^ r d^ r | g2 r2 |", 2, force=0.6), fin), 0.7, -0.08, 0.25)
    m.jouer("pizz_grave", decaler(lire("g4 r d r | <g d'>2 r2 |", 2, force=0.6), fin), 0.6, 0.05, 0.25)
    m.jouer("tabor", decaler(frapper("D.t.d.tt", 32, 0.5, 0.42), ou + L_), 0.16, 0.12, 0.22)
    m.jouer("petit_tambour", decaler(frapper("D...t...", 48, 0.5, 0.5), ou), 0.24, -0.05, 0.2)
    m.jouer("grelots", decaler(frapper("..t...t.", 24, 0.5, 0.4), ou + 3 * L_), 0.10, 0.45, 0.25)
    m.jouer("bois", decaler(frapper("....k..k|.......k", 8, 0.5, 0.45), ou + 2 * L_), 0.13, -0.45, 0.3)
    return finir(m.rendre(2.5))


def toits(a):
    """Ardoise et tuffeau : une valse lente, la harpe et la flûte ténor, en regardant les toits."""
    m = Morceau(a, 84, 3, "cour", 14)
    ga = grille("F . . | F . . | C . . | Dm . . | C . . | G . . | Dm . . | Am . . | Dm . . | G . . | F . . | F . . | C . . | Am . . | Dm . . | Dm . . |", 3)
    gb = grille("Dm . . | F . . | G . . | C . . | Am . . | G . . | F . . | Dm . . | Dm . . | Dm . . | Am . . | F . . | G . . | C . . | Am . . | Dm . . |", 3)
    va = "a2 b4 | c'2. | g2 a4 | f2. | e2 f4 | g4 a b | a2.~ | a2. | d'2 c'4 | b2 g4 | a4 b c' | a2 f4 | g2 f4 | e4 d c | d2.~ | d2. |"
    vb = "f2 g4 | a2 c'4 | b2 a4 | g2. | e2 f4 | g2 b4 | a2 g4 | f2. | f2 g4 | a2 d'4 | c'2 b4 | a2. | g4 a b | c'4 b g | a2.~ | a2. |"
    controler("toits", lire(va, mesure=3), ga)
    controler("toits, second air", lire(vb, mesure=3), gb)
    ou, P = 12.0, 48.0
    m.jouer("harpe", broder(grille("F . . | C . . | F . . | C . . |", 3), "0 2 3 4 3 2", 41, 0.5, 0.42, 4.0), 0.62, -0.25, 0.35)
    for k, g in enumerate((ga, gb, ga)):
        m.jouer("harpe", decaler(broder(g, "0 2 3 4 3 2" if k != 1 else "0 3 2 4 3 5", 41, 0.5, 0.42 + 0.04 * k, 4.0), ou + k * P), 0.62, -0.25, 0.35)
    m.jouer("flute_tenor", decaler(lire(va, 4, 3, 0.55), ou), 0.86, 0.18, 0.42)
    m.jouer("violoncelle", decaler(lire(vb, 4, 3, 0.55), ou + P), 0.78, -0.08, 0.38, 0.99)
    m.jouer("flute_alto", decaler(lire("r2. | r4 e' d' | r2. | r4 c' b | r2. | r4 d' c' | r2. | r4 a c' | r2. | r4 f' e' | r2. | r4 c' d' | r2. | r4 e' d' | c'2. | d'2. |", 5, 3, 0.36), ou + P), 0.56, 0.34, 0.48)
    m.jouer("flute_alto", decaler(lire(va, 5, 3, 0.58), ou + 2 * P), 0.80, 0.22, 0.42)
    m.jouer("violoncelle", decaler(lire("f2. | a2. | e2. | d2 f4 | g2. | b2 g4 | f2. | e2 c4 | f2. | g2 d'4 | c'2. | a2 c'4 | g2. | e2. | f2. | d2. |", 3, 3, 0.45), ou + 2 * P), 0.50, -0.15, 0.38, 0.99)
    m.jouer("violons", decaler(plaquer(ga, 60, 3, 0.34, 1.02), ou + 2 * P), 0.24, 0.0, 0.45)
    m.jouer("altos", decaler(plaquer(gb, 53, 3, 0.32, 1.02), ou + P), 0.20, 0.0, 0.45)
    m.jouer("glock", decaler([Note(t + d_, 1, h + 24, 0.3) for t, _, x in ga[::2] for d_, h in ((1.0, x.pile(60, 4)[2]), (2.0, x.pile(60, 4)[3]))], ou + 2 * P), 0.20, 0.45, 0.55)
    fin = ou + 3 * P
    m.jouer("harpe", decaler(broder(grille("Dm . . | F . . | C . . |", 3), "0 2 3 4 3 2", 41, 0.5, 0.36, 4.0), fin) + [Note(fin + 9 + 0.07 * k, 5, h, 0.4) for k, h in enumerate((38, 45, 50, 53, 57, 62, 69, 74))], 0.60, -0.25, 0.40)
    m.jouer("flute_tenor", decaler(lire("d'2 c'4 | a2 f4 | g4 f e | d2. |", 4, 3, 0.42), fin), 0.78, 0.18, 0.45)
    m.allure(fin, 84)
    m.allure(fin + 11, 58)
    return finir(m.rendre(4.0))


def tram(a):
    """Le tram de Sa Majesté : le même thème, mais il a pris la ligne A et il bat la mesure sur la rambarde."""
    m = Morceau(a, 100, 4, "salle", 15)
    va = "r8 d' r e f4. a8 | b8 a4. a2 | r8 a b c' r a4 f8 | d'2 r2 | r8 a r d' c'4. b8 | b8 a g4 e r8 f | g8 f e c e4 c8 d~ | d2. r4 |"
    ga = grille("Dm . | G Dm | F . | Dm . | Dm F | G C | C Am | Dm . |")
    vb = "c'8 b a g r a4. | c'4 r8 a r2 | d'8 c' b a r b4. | g4 r8 e r2 | r8 f g a r g4. | f8 e d4 r8 f e d | e4 r8 d c4 e8 c | d2 r2 |"
    gb = grille("C Am | F . | G . | C Em | Dm F | Dm . | C Am | Dm . |")
    solo = "d8 f a d' c' a f a | b8 g b d' a f a d' | c'8 a f a c' e' c' a | f8 a d' a f d f a | d'8 a f a c' a c' f' | d'8 b g b c' g e g | f8 a d' a e c e a | d4 a d'2 |"
    controler("tram", lire(va), ga)
    controler("tram, second air", lire(vb), gb)

    def basse(g):
        res = []
        for t, d, x in g:
            b = x.grave(36)
            q = 7
            motif = ((0, 1.4, 0), (1.5, 0.45, q), (2.5, 0.45, 12), (3.0, 0.9, q)) if d > 3 else ((0, 0.95, 0), (1.5, 0.45, q))
            res += [Note(t + a_, b_, b + c_, 0.66 if a_ == 0 else 0.5) for a_, b_, c_ in motif]
        return res

    ou, L_ = 16.0, 32.0
    intro = grille("Dm . | Dm . | C . | Dm . |")
    m.jouer("contrebasse_pizz", basse(intro), 0.78, 0.0, 0.12)
    for k, g in enumerate((ga, gb, ga, gb, ga)):
        m.jouer("contrebasse_pizz", decaler(basse(g), ou + k * L_), 0.78, 0.0, 0.12)
        if k != 2:
            m.jouer("luth", decaler(broder(g, "r 2+3+4^ r 2+3+4^ r 3+4+5^ r 2+3+4^", 50, 0.5, 0.42, 0.7), ou + k * L_), 0.42, -0.40, 0.20)
    m.jouer("clarinette", decaler(lire(va, 4, force=0.56), ou), 0.80, 0.14, 0.28, 0.90)
    m.jouer("flute_tenor", decaler(lire(vb, 4, force=0.55), ou + L_), 0.84, 0.22, 0.32, 0.88)
    m.jouer("luth", decaler(lire(solo, 4, force=0.6), ou + 2 * L_), 0.80, -0.05, 0.24)
    m.jouer("violons", decaler(plaquer(ga, 60, 3, 0.30, 1.0), ou + 2 * L_), 0.18, 0.2, 0.4)
    m.jouer("flute_alto", decaler(lire(vb, 5, force=0.58), ou + 3 * L_), 0.70, 0.28, 0.32, 0.88)
    m.jouer("clarinette", decaler(degre(lire(vb, 5, force=0.5), -5), ou + 3 * L_), 0.55, 0.05, 0.28, 0.88)
    m.jouer("clarinette", decaler(lire(va, 4, force=0.6), ou + 4 * L_), 0.66, 0.05, 0.28, 0.90)
    m.jouer("flute_alto", decaler(lire(va, 5, force=0.55), ou + 4 * L_), 0.55, 0.32, 0.32, 0.88)
    fin = ou + 5 * L_
    m.jouer("contrebasse_pizz", decaler(basse(grille("Dm . | C . | Dm . |")) + [Note(12, 3, 38, 0.6)], fin), 0.75, 0.0, 0.15)
    m.jouer("clarinette", decaler(lire("r8 d' r e f4. a8 | g8 e4. r2 | r8 f e c e4 c8 d~ | d2. r4 |", 4, force=0.45), fin), 0.7, 0.10, 0.32, 0.9)
    batterie = "D.....t...D.....|D.....t.D.D...t."
    m.jouer("tambour", decaler(frapper("D.......D.......", 2, 0.25, 0.5) + decaler(frapper(batterie, 1, 0.25, 0.55), 8), 0), 0.34, 0.0, 0.12)
    m.jouer("tambour", decaler(frapper(batterie, 21, 0.25, 0.6), ou), 0.38, 0.0, 0.12)
    m.jouer("mains", decaler(frapper("..d...d.", 38, 0.5, 0.5), 8), 0.16, 0.25, 0.25)
    m.jouer("grelots", decaler(frapper("t.t.t.t.", 40, 0.5, 0.35), ou), 0.055, 0.50, 0.15)
    m.jouer("bois", decaler(frapper("...k..k....k.kk.", 16, 0.25, 0.4), ou + L_), 0.09, -0.5, 0.25)
    # Le gong du tram, bien poli, qui signe le début et la fin.
    m.jouer("clochettes", [Note(14.0, 1, 86, 0.5), Note(14.5, 1.5, 81, 0.5), Note(fin + 12.5, 1, 86, 0.4), Note(fin + 13.0, 2, 81, 0.4)], 0.32, 0.35, 0.4)
    return finir(m.rendre(3.0))


def doree(a):
    """L'heure dorée : les cordes prennent leur temps, le violoncelle raconte, la harpe éclaire."""
    m = Morceau(a, 66, 4, "nef", 16)
    g = grille("Dm9 | Fmaj7 | C | G | Dm9 | Am7 | Fmaj7 | Gsus4 G | Dm9 | Fmaj7 | C/E | G | Fmaj7 | Am7 | Dm9 | Dm |")
    chant = "d'2. e4 | f2 a4 c' | g2. e4 | b2 a4 g | a2 f4 e | c'2 b4 a | a2. c'4 | d'2 b2 | d'2. e'4 | f'2 c'2 | e'2 d'4 c' | b2 g2 | a2 b4 c' | e'2. c'4 | d'1~ | d'1 |"
    controler("doree", lire(chant, 4), g)
    ou, L_ = 8.0, 64.0
    m.jouer("harpe", broder(grille("Dm9 | Fmaj7 |"), "0 2 3 4 5 4 3 2", 38, 0.5, 0.38, 5.0), 0.58, -0.30, 0.30)
    for k in (0, 1):
        m.jouer("harpe", decaler(broder(g, "0 2 3 4 5 6 5 4" if k else "0 2 3 4 5 4 3 2", 38, 0.5, 0.40, 5.0), ou + k * L_), 0.56, -0.30, 0.30)
        m.jouer("altos", decaler(plaquer(g, 53, 3, 0.34 + 0.06 * k, 1.03), ou + k * L_), 0.36, -0.10, 0.36)
        m.jouer("contrebasse", decaler([Note(t, d * 1.02, x.grave(33), 0.4) for t, d, x in g], ou + k * L_), 0.32, 0.05, 0.25)
    m.jouer("violoncelle", decaler(lire(chant, 4, force=0.58), ou), 0.86, 0.10, 0.34, 1.0)
    m.jouer("violons", decaler(lire(chant, 5, force=0.52), ou + L_), 0.52, -0.05, 0.38, 1.0)
    m.jouer("flute_alto", decaler(lire("r1 | r2 c'4 a | g2 c'2 | d'2. b4 | a1 | r4 e'2 d'8 c' | c'2 a2 | g2 d'2 | a1 | r4 a c' f' | g'2. e'4 | d'1 | c'2. a4 | b2 c'4 e' | a1~ | a1 |", 5, force=0.42), ou + L_), 0.55, 0.34, 0.42)
    m.jouer("violoncelle", decaler(lire("d2 a2 | f2 c'2 | e2 g2 | g2 d'2 | f2 a2 | e2 c'2 | a2 f2 | g2 b2 | d2 a2 | a2 f2 | g2 e2 | d'2 b2 | f2 a2 | c'2 e2 | f2 a2 | d1 |", 3, force=0.42), ou + L_), 0.46, 0.18, 0.34, 1.0)
    m.jouer("voix", decaler(plaquer(g, 60, 3, 0.36, 1.02)[24:], ou + L_), 0.26, 0.0, 0.5)
    fin = ou + 2 * L_
    m.jouer("harpe", decaler(broder(grille("Fmaj7 | C | Dm9 |"), "0 2 3 4 5 4 3 2", 38, 0.5, 0.34, 5.0), fin) + [Note(fin + 12 + 0.10 * k, 6, h, 0.38) for k, h in enumerate((38, 45, 50, 57, 62, 65, 69, 74, 81))], 0.56, -0.30, 0.36)
    m.jouer("altos", decaler(plaquer(grille("Fmaj7 | C | Dm9 | Dm |"), 53, 3, 0.32, 1.03), fin), 0.34, -0.10, 0.4)
    m.jouer("violoncelle", decaler(lire("a2. g4 | e2 g2 | f2 e2 | d1 |", 4, force=0.42), fin), 0.78, 0.10, 0.38, 1.0)
    m.allure(fin + 4, 64)
    m.allure(fin + 15, 48)
    return finir(m.rendre(5.0), -20.0)


def retour(a):
    """Le retour du pêcheur : deux luths et une flûte grave, au pas d'une barque."""
    m = Morceau(a, 86, 3, "cour", 17)
    va = "e4 a8 b4 c'8 | b4 a8 g4 e8 | f4 g8 a4 f8 | e4. e4. | a4 b8 c'4 d'8 | e'4 d'8 c'4 b8 | a4 g8 b4 g8 | a4. a4. |"
    ga = grille("Am . | Em . | F . | C . | Am . | C . | Em . | Am . |", 3)
    vb = "c'4 c'8 b4 a8 | g4 a8 b4. | a4 a8 g4 f8 | e4 f8 g4. | f4 g8 a4 b8 | c'4 b8 a4 g8 | b4 a8 g4 b8 | a4. a4. |"
    gb = grille("F . | G . | F . | C . | Dm . | Am . | Em . | Am . |", 3)
    controler("retour", lire(va, mesure=3), ga)
    controler("retour, second air", lire(vb, mesure=3), gb)
    ou, P = 12.0, 24.0
    m.jouer("luth", broder(grille("Am . | Am . | Em . | Am . |", 3), "0 2 3 4 3 2", 45, 0.5, 0.46, 1.8), 0.62, -0.35, 0.25)
    ordre = [(va, ga), (va, ga), (vb, gb), (va, ga), (vb, gb), (va, ga)]
    for k, (v, g) in enumerate(ordre):
        m.jouer("luth", decaler(broder(g, "0 2 3 4 3 2" if k % 2 == 0 else "0 3 2 4 2 3", 45, 0.5, 0.46, 1.8), ou + k * P), 0.60, -0.35, 0.25)
        chant = decaler(lire(v, 5, 3, 0.55), ou + k * P)
        if k in (0, 3):
            m.jouer("cistre", forcer(chant, 1.1), 0.78, 0.30, 0.28, haut=-12 if k == 0 else 0)
        if k in (1, 2, 5):
            m.jouer("flute_tenor", chant, 0.84, 0.12, 0.40, haut=-12)
        if k == 4:
            m.jouer("flute_alto", chant, 0.74, 0.18, 0.42)
            m.jouer("flute_tenor", degre(chant, -5), 0.52, -0.15, 0.42)
        if k == 5:
            m.jouer("flute_alto", forcer(degre(chant, 2), 0.75), 0.48, 0.34, 0.42)
    m.jouer("violoncelle", [Note(ou + 2 * P + t, 3.05, x.grave(38), 0.36) for k in range(4) for t, _, x in [(k * P + t, d, x) for t, d, x in ordre[2 + k][1]]], 0.34, 0.05, 0.35)
    m.jouer("petit_tambour", decaler(frapper("D..t.t", 32, 0.5, 0.36), ou + 2 * P), 0.17, 0.0, 0.25)
    fin = ou + 6 * P
    m.jouer("luth", decaler(broder(grille("Am . | Em . | Am . |", 3), "0 2 3 4 3 2", 45, 0.5, 0.38, 1.8), fin) + [Note(fin + 9 + 0.06 * k, 4, h, 0.42) for k, h in enumerate((45, 52, 57, 60, 64, 69))], 0.60, -0.35, 0.28)
    m.jouer("flute_tenor", decaler(lire("c'4 b8 a4. | g4 e8 g4. | a2.~ | a2. |", 4, 3, 0.4), fin), 0.78, 0.12, 0.45)
    m.allure(fin, 86)
    m.allure(fin + 11, 58)
    return finir(m.rendre(3.5))


def nuit(a):
    """Angers dort : une boîte à musique, des verres qu'on frotte, une flûte qui ne trouve pas le sommeil."""
    m = Morceau(a, 60, 4, "nuit", 18)
    g1 = grille("Am | Fmaj7 | C | Em | Dm | Am | F | Em |")
    g2 = grille("C | G | Am | F | Dm | Em | Am | Am |")
    v1 = "e'2. d'4 | c'2 a2 | g2. c'4 | b1 | d'2. e'4 | c'4 b a2 | a2 g4 f | e1 |"
    v2 = "e'2 g'2 | d'2. b4 | c'2 e'4 c' | a1 | f2 a2 | g2 b2 | a1~ | a1 |"
    controler("nuit", lire(v1) + decaler(lire(v2), 32), g1 + [(t + 32, d, x) for t, d, x in g2])
    ou, L_ = 8.0, 32.0
    boite = lambda g, f: broder(g, "3 5 4 6 5 4 3 4", 60, 0.5, f, 2.0)
    m.jouer("psalterion", boite(grille("Am | Fmaj7 |"), 0.34), 0.50, 0.25, 0.42)
    suite = [(v1, g1), (v2, g2), (v1, g1), (v2, g2)]
    for k, (v, g) in enumerate(suite):
        if k != 1:
            m.jouer("psalterion", decaler(boite(g, 0.32), ou + k * L_), 0.48, 0.25, 0.42)
        m.jouer("harpe", decaler(broder(g, "0 r r 1 r r 2 r" if k != 1 else "0 2 3 4 5 4 3 2", 40, 0.5, 0.40, 6.0), ou + k * L_), 0.56, -0.30, 0.36)
        m.jouer("verres", decaler(plaquer(g, 69, 2, 0.34, 1.02), ou + k * L_), 0.13 if k < 2 else 0.18, 0.0, 0.5)
        m.jouer("violoncelle", decaler([Note(t, d * 1.02, x.grave(36), 0.32) for t, d, x in g], ou + k * L_), 0.30, 0.0, 0.35, 1.0)
    m.jouer("flute_alto", decaler(lire(v1, 5, force=0.42), ou), 0.68, 0.10, 0.50)
    m.jouer("flute_tenor", decaler(lire(v2, 4, force=0.45), ou + L_), 0.76, -0.10, 0.48)
    m.jouer("violoncelle", decaler(lire(v1, 4, force=0.44), ou + 2 * L_), 0.62, -0.05, 0.42, 1.0)
    m.jouer("flute_alto", decaler(lire("r1 | r2 r4 e' | c'2 r2 | r4 b g2 | r1 | r2 e'2 | c'2 a2 | b1 |", 5, force=0.32), ou + 2 * L_), 0.45, 0.35, 0.55)
    m.jouer("flute_alto", decaler(lire(v2, 5, force=0.42), ou + 3 * L_), 0.62, 0.12, 0.50)
    m.jouer("glock", [Note(ou + t + 1.5, 2, h, 0.25) for t in range(0, 128, 16) for h in (88,)] + [Note(ou + t + 2.0, 2, 84, 0.2) for t in range(0, 128, 16)], 0.18, 0.5, 0.6)
    fin = ou + 4 * L_
    m.jouer("psalterion", decaler(lire("e'8 r c' r a r r4 | r1 | r1 |", 5, force=0.28), fin), 0.46, 0.25, 0.5)
    m.jouer("harpe", [Note(fin + 0.12 * k, 8, h, 0.32) for k, h in enumerate((45, 52, 57, 64, 69, 76))], 0.55, -0.3, 0.45)
    m.allure(fin - 6, 60)
    m.allure(fin + 6, 44)
    return finir(m.rendre(4.0), -21.0)


def guet(a):
    """La ronde du guet : sur la pointe des pieds, avec un basson qui se croit discret."""
    m = Morceau(a, 80, 4, "nuit", 19)
    g = grille("Dm . | C . | F . | Am . | Dm . | C . | F Am | Dm . |")
    pas_ = "d4 r8 d a,4 r | c4 r8 c g,4 r | f4 r8 f c4 r | a,4 r8 a, b,4 c | d4 r8 d a,4 r | c4 r8 c g,4 r | f4 c a, c | d4 r a, r |"
    malin = "r4 a8^ a^ f4^ d^ | r4 g8^ g^ e4^ c^ | r4 c'8^ b^ a4^ f^ | e4^ r8 e^ f^ e^ c4^ | r4 a8^ a^ f4^ d^ | r4 g8^ a^ g4^ e^ | f8^ g^ a^ f^ e4^ c^ | d4^ r d^ r |"
    chant = "d'2. c'4 | b4 c' g2 | a2. g8 f | e1 | d2 f4 a | g2. e4 | f4 a e c | d1 |"
    controler("guet", lire(chant), g)
    ou, L_ = 16.0, 32.0
    m.jouer("contrebasse_pizz", lire("d4 r a, r | d r a, r | d4 r8 d a,4 r | d4 r8 d a,4 c |", 2, force=0.55), 0.76, 0.0, 0.25)
    for k in range(5):
        m.jouer("contrebasse_pizz", decaler(lire(pas_, 2, force=0.58), ou + k * L_), 0.76, 0.0, 0.25)
        m.jouer("bois", decaler(frapper("k...k...k...k.t.", 4, 0.5, 0.3), ou + k * L_), 0.07, 0.45, 0.4)
    m.jouer("basson", decaler(lire(malin, 3, force=0.5), ou), 0.72, -0.15, 0.32)
    m.jouer("clarinette", decaler(lire(chant, 4, force=0.42), ou + L_), 0.74, 0.18, 0.42)
    m.jouer("basson", decaler(lire(malin, 3, force=0.46), ou + 2 * L_), 0.62, -0.15, 0.32)
    m.jouer("clarinette", decaler(lire(chant, 4, force=0.45), ou + 2 * L_), 0.62, 0.18, 0.42)
    m.jouer("flute_basse", decaler(lire(chant, 4, force=0.55), ou + 3 * L_), 0.76, -0.05, 0.42)
    m.jouer("pizz", decaler(broder(g, "r 3^ r 4^ r 5^ 4^ r", 57, 0.5, 0.36), ou + 3 * L_), 0.40, 0.35, 0.35)
    m.jouer("basson", decaler(lire(malin, 3, force=0.5), ou + 4 * L_), 0.62, -0.15, 0.32)
    m.jouer("flute_alto", decaler(lire(chant, 5, force=0.4), ou + 4 * L_), 0.50, 0.28, 0.48)
    m.jouer("pizz", decaler(broder(g, "r 3^ r 4^ r 5^ 4^ r", 57, 0.5, 0.34), ou + 4 * L_), 0.34, 0.35, 0.35)
    m.jouer("tambour", decaler(frapper("D.......D.....t.", 20, 0.5, 0.4), ou), 0.26, 0.0, 0.3)
    m.jouer("triangle", [Note(ou + t, 1, 60, 0.3, "d") for t in range(28, 160, 32)], 0.10, 0.5, 0.5)
    fin = ou + 5 * L_
    m.jouer("contrebasse_pizz", decaler(lire("d4 r a, r | d r a, r | d r r2 | d2 r2 |", 2, force=0.5), fin), 0.72, 0.0, 0.3)
    m.jouer("basson", decaler(lire("r1 | r4 a8^ a^ f4^ d^ | r2 a,4^ r | d2 r2 |", 3, force=0.42), fin), 0.66, -0.15, 0.36)
    return finir(m.rendre(3.0), -20.0)


def pluie(a):
    """Il pleut sur la Doutre : les gouttes sont des cordes qu'on pince, la clarinette attend que ça passe."""
    m = Morceau(a, 98, 3, "salle", 20)
    g = grille("Am . . | Em . . | F . . | C . . | Dm . . | Am . . | F . . | Em . . | Am . . | G . . | F . . | C . . | Dm . . | Em . . | Am . . | Am . . |", 3)
    v = "e2 a4 | b2. | a2 c'4 | g2. | f2 a4 | e2. | f4 g a | b2. | c'2 e'4 | d'2 b4 | c'2 a4 | g2. | a4 f d | e4 g b | a2.~ | a2. |"
    w = "a2. | g2. | f2. | e2 c4 | d2. | c2 e4 | f2. | g2 e4 | a2 c'4 | b2 g4 | a2 f4 | e2 g4 | f2 d4 | g2 e4 | a2.~ | a2. |"
    controler("pluie", lire(v, mesure=3), g)
    controler("pluie, dessous", lire(w, mesure=3), g)
    r = np.random.default_rng(49000)

    def gouttes(g_, chance, force):
        res, avant = [], 0
        for t, d, x in g_:
            pile = [h for h in x.pile(69, 9) if h < 94]
            for k in range(int(d * 2)):
                if r.random() < chance:
                    h = pile[int(r.integers(len(pile)))]
                    if h != avant:
                        res.append(Note(t + k * 0.5, 0.5, h, force * r.uniform(0.6, 1.1)))
                    avant = h
        return res

    ou, P = 12.0, 48.0
    m.jouer("pizz", gouttes(grille("Am . . | Am . . | Em . . | Am . . |", 3), 0.45, 0.4), 0.46, 0.2, 0.35, souple=0.02)
    for k in range(3):
        m.jouer("harpe", decaler(broder(g, "0 2 3 4 3 2", 45, 0.5, 0.38, 3.0), ou + k * P), 0.52, -0.32, 0.32)
        m.jouer("pizz", decaler(gouttes(g, 0.42, 0.36), ou + k * P), 0.40, 0.30, 0.38, souple=0.02)
        m.jouer("glock", decaler(gouttes(g, 0.10, 0.3), ou + k * P), 0.16, 0.55, 0.5, souple=0.02, haut=12)
    m.jouer("clarinette", decaler(lire(v, 4, 3, 0.5), ou), 0.78, 0.05, 0.36, 0.98)
    m.jouer("flute_tenor", decaler(lire(v, 4, 3, 0.55), ou + P), 0.78, 0.15, 0.40)
    m.jouer("violoncelle", decaler(lire(w, 3, 3, 0.45), ou + P), 0.52, -0.10, 0.34, 1.0)
    m.jouer("clarinette", decaler(lire(v, 5, 3, 0.45), ou + 2 * P), 0.56, 0.05, 0.38, 0.98)
    m.jouer("violoncelle", decaler(lire(w, 4, 3, 0.45), ou + 2 * P), 0.50, -0.12, 0.36, 1.0)
    m.jouer("altos", decaler(plaquer(g, 53, 3, 0.30, 1.02), ou + 2 * P), 0.22, 0.0, 0.42)
    fin = ou + 3 * P
    m.jouer("pizz", decaler(gouttes(grille("F . . | Em . . | Am . . |", 3), 0.30, 0.3), fin), 0.42, 0.25, 0.4, souple=0.02)
    m.jouer("clarinette", decaler(lire("c'2 a4 | b2 g4 | a2.~ | a2. |", 4, 3, 0.4), fin), 0.70, 0.05, 0.40, 0.98)
    m.jouer("harpe", [Note(fin + 9 + 0.08 * k, 5, h, 0.36) for k, h in enumerate((45, 52, 57, 60, 64, 69, 76))], 0.52, -0.3, 0.4)
    m.allure(fin, 98)
    m.allure(fin + 11, 72)
    return finir(m.rendre(3.5), -20.0)


def loire(a):
    """Vers la Loire : une cornemuse sans cornemuse, une flûte de berger, le grand ciel."""
    m = Morceau(a, 108, 3, "plein_air", 21)
    va = "d'4. b4 g8 | a4 b8 g4 e8 | d4 e8 g4 a8 | b4. a4. | d'4. e'4 d'8 | c'4 b8 a4 g8 | a4 b8 a4 f8 | g4. g4. |"
    ga = grille("G . | Em . | G . | G Dm | G C | C Am | F . | G . |", 3)
    vb = "g8 a b c'4 d'8 | e'4 c'8 d'4 b8 | c'4 a8 b4 g8 | a4. d4. | f4 g8 a4 c'8 | b4 g8 a4 e8 | f4 d8 a4 f8 | g4. g4. |"
    gb = grille("G C | C G | Am G | Dm . | F . | G Am | Dm . | G . |", 3)
    controler("loire", lire(va, mesure=3), ga)
    controler("loire, second air", lire(vb, mesure=3), gb)
    ou, P = 12.0, 24.0
    ordre = [(va, ga, 0), (va, ga, 1), (vb, gb, 2), (va, ga, 3), (vb, gb, 4), (vb, gb, 5), (va, ga, 6), (va, ga, 7)]
    orne = lambda v: v.replace("d'4. b4 g8", "d'4.& b4 g8").replace("b4. a4.", "b4.% a4.")
    for v, g, k in ordre:
        chant = decaler(lire(orne(v), 5, 3, 0.56), ou + k * P)
        if k in (0, 1, 3, 5, 7):
            m.jouer("flute_soprano", chant, 0.74 if k else 0.66, 0.20, 0.34, 0.90)
        if k in (2, 4):
            m.jouer("vielle", chant, 0.72, -0.12, 0.30, 0.92, haut=-12)
        if k == 6:
            m.jouer("chalemie", chant, 0.62, 0.05, 0.28, 0.90)
        if k == 7:
            m.jouer("vielle", forcer(chant, 0.85), 0.52, -0.25, 0.30, 0.92, haut=-12)
            m.jouer("flute_alto", forcer(degre(chant, -2), 0.8), 0.46, 0.38, 0.34, 0.90)
        if k == 5:
            m.jouer("flute_alto", forcer(degre(chant, -5), 0.9), 0.52, 0.38, 0.34, 0.90)
        if k >= 1:
            m.jouer("harpe" if k % 2 else "luth", decaler(broder(g, "0 2 3 4 3 2", 43, 0.5, 0.42, 2.2), ou + k * P), 0.52, -0.36, 0.26)
    fin = ou + 8 * P
    tenue = [Note(t, 6.1, h, 0.42) for t in np.arange(0, fin + 6, 6.0) for h in (43, 50)]
    m.jouer("viole", tenue, 0.34, 0.12, 0.25, 1.0)
    m.jouer("basson", [Note(t, 12.0, 43, 0.3) for t in np.arange(0, fin + 6, 12.0)], 0.20, -0.10, 0.2, 0.99)
    m.jouer("tambour", decaler(frapper("D..t.tD..ttt", 2, 0.5, 0.4), 0), 0.24, 0.0, 0.2)
    m.jouer("tambour", decaler(frapper("D..t.tD..tt.", 32, 0.5, 0.5), ou), 0.30, 0.0, 0.2)
    m.jouer("tambourin", decaler(frapper("d..t..d..t.t", 16, 0.5, 0.35), ou + 4 * P), 0.12, 0.42, 0.25)
    m.jouer("flute_soprano", decaler(lire("a4 b8 a4 f8 | g4. d4. | g2.~ | g2. |", 5, 3, 0.45), fin), 0.66, 0.20, 0.4)
    m.allure(fin, 108)
    m.allure(fin + 11, 80)
    return finir(m.rendre(3.0))


def levee(a):
    """Sur la levée : rien devant, rien derrière, une flûte et beaucoup d'air."""
    m = Morceau(a, 76, 4, "plein_air", 22)
    g = grille("C | Am | F | G | C | Am | Dm | G | Em | Am | F | C | Dm | G | C | C |")
    v = "e'4. d'8 c'2 | e'4. g'8 e'2 | c'4. a8 c'4 d' | d'1 | e'4. d'8 c'2 | c'4. b8 a2 | f4. g8 a4 f | g1 | b4. c'8 b4 g | a2. b4 | c'4. b8 a4 f | g2 e2 | f4. g8 a4 c' | b2 d'2 | c'1~ | c'1 |"
    controler("levee", lire(v), g)
    ou, L_ = 8.0, 64.0
    m.jouer("harpe", broder(grille("C | F |"), "0 2 3 4 5 4 3 2", 48, 0.5, 0.36, 4.0), 0.54, -0.28, 0.35)
    for k in (0, 1):
        m.jouer("harpe", decaler(broder(g, "0 2 3 4 5 4 3 2" if k == 0 else "0 3 2 4 3 5 4 6", 43, 0.5, 0.38, 4.0), ou + k * L_), 0.54, -0.28, 0.35)
        m.jouer("pizz_grave", decaler(broder(g, "0 r r 1 0 r r r", 36, 0.5, 0.45), ou + k * L_), 0.44, 0.08, 0.22)
    m.jouer("traversiere", decaler(lire(v, 5, force=0.5), ou), 0.80, 0.15, 0.42)
    m.jouer("violons", decaler(lire(v, 5, force=0.42), ou + L_), 0.44, -0.08, 0.42, 1.0)
    m.jouer("hautbois", decaler(lire("r1 | c'4. b8 a2 | a2. f4 | g2 b2 | r1 | e'4. d'8 c'2 | a2 f2 | b4 a g2 | g2. b4 | c'2 e'2 | a2 c'2 | e'2 c'2 | a2. f4 | d'2 b2 | g1~ | g1 |", 5, force=0.42), ou + L_), 0.52, 0.30, 0.40)
    m.jouer("altos", decaler(plaquer(g, 55, 3, 0.30, 1.02), ou + L_), 0.26, 0.0, 0.42)
    m.jouer("altos", decaler(plaquer(g, 55, 2, 0.24, 1.02), ou), 0.16, 0.0, 0.42)
    fin = ou + 2 * L_
    m.jouer("traversiere", decaler(lire("e'4. d'8 c'2 | g1 |", 5, force=0.38), fin), 0.74, 0.15, 0.48)
    m.jouer("harpe", decaler(broder(grille("C |"), "0 2 3 4 5 4 3 2", 48, 0.5, 0.32, 4.0), fin) + [Note(fin + 4 + 0.08 * k, 5, h, 0.36) for k, h in enumerate((48, 55, 60, 64, 67, 72, 76))], 0.54, -0.28, 0.4)
    m.allure(fin - 4, 76)
    m.allure(fin + 7, 56)
    return finir(m.rendre(4.0), -20.0)


def hauteurs(a):
    """Au-dessus des ardoises : pour quand on a grimpé et qu'on n'ose plus bouger."""
    m = Morceau(a, 58, 4, "nef", 23)
    g = grille("Fmaj7 | G | Am7 | Em | Fmaj7 | G | C | C |")
    v = "e'1 | d'2 b2 | c'2. e'4 | b1 | a2 c'4 e' | d'2. g4 | g1~ | g2 r2 |"
    controler("hauteurs", lire(v), g)
    ou, L_ = 8.0, 32.0
    glisse = lambda t, x, f=0.3: [Note(t + 0.09 * k, 5, h, f) for k, h in enumerate(x.pile(41, 11))]
    m.jouer("harpe", glisse(0, g[0][2]) + glisse(4, g[1][2]), 0.50, -0.25, 0.42)
    for k in range(3):
        m.jouer("tremolo", decaler(plaquer(g, 72, 2, 0.30, 1.02), ou + k * L_), 0.16 + 0.03 * k, 0.0, 0.5, 1.0)
        m.jouer("altos", decaler(plaquer(g, 53, 3, 0.32, 1.02), ou + k * L_), 0.30, -0.08, 0.42, 1.0)
        m.jouer("contrebasse", decaler([Note(t, d * 1.02, x.grave(33), 0.36) for t, d, x in g], ou + k * L_), 0.28, 0.05, 0.3, 1.0)
        for i, (t, _, x) in enumerate(g):
            if i % 2 == 0:
                m.jouer("harpe", decaler(glisse(t, x, 0.26 + 0.03 * k), ou + k * L_), 0.48, -0.25 + 0.5 * (i % 4) / 2, 0.42)
    m.jouer("traversiere", decaler(lire(v, 5, force=0.44), ou), 0.72, 0.12, 0.5)
    m.jouer("violoncelle", decaler(lire(v, 4, force=0.5), ou + L_), 0.70, -0.05, 0.42, 1.0)
    m.jouer("traversiere", decaler(lire(v, 5, force=0.48), ou + 2 * L_), 0.60, 0.15, 0.5)
    m.jouer("voix", decaler(plaquer(g, 60, 3, 0.38, 1.02), ou + 2 * L_), 0.30, 0.0, 0.5, 1.0)
    m.jouer("cloches", [Note(ou + t, 6, h, 0.25) for t, h in ((28, 72), (60, 67), (92, 72))], 0.12, 0.55, 0.7)
    fin = ou + 3 * L_
    m.jouer("altos", decaler(plaquer(grille("Fmaj7 | C |"), 53, 3, 0.28, 1.05), fin), 0.28, 0.0, 0.45, 1.0)
    m.jouer("harpe", glisse(fin, g[0][2], 0.28) + glisse(fin + 4, g[6][2], 0.26), 0.48, -0.1, 0.45)
    return finir(m.rendre(5.0), -21.0)


def cour(a):
    """La basse danse : quatre flûtes à bec en faux-bourdon, comme à la cour vers 1450."""
    m = Morceau(a, 128, 6, "salle", 24)
    va = "a2. b4 c'2 | b2 a g | a2. g4 f2 | e1. | f2. g4 a2 | b2 c' d'4 c' | d'2 c#'2. b4 | d'1. |"
    vb = "d'2. c'4 b2 | c'2 b a | b2. a4 g2 | a1. | g2. a4 b2 | a2 g f | e2 d4 c# c#4 b, | d1. |"
    ou, P = 12.0, 48.0
    ordre = [(va, 0), (va, 1), (vb, 2), (vb, 3), (va, 4)]
    for v, k in ordre:
        chant = decaler(lire(v, 5, 6, 0.52), ou + k * P)
        alto, tenor = fauxbourdon(chant, 5.9)
        # À la reprise, le dessus se permet des ornements.
        orne = decaler(lire(v.replace("a2. b4 c'2", "a2 b4 a8 b c'2").replace("b2 a g", "b2& a g").replace("d'2. c'4 b2", "d'2.% c'4 b2").replace("e1.", "e2 f4 e e2"), 5, 6, 0.55), ou + k * P)
        if k in (0, 2):
            m.jouer("flute_alto", chant, 0.72, 0.10, 0.34, 0.94)
            m.jouer("flute_tenor", alto, 0.50, -0.28, 0.34, 0.94)
            m.jouer("flute_tenor", tenor, 0.54, 0.34, 0.34, 0.94)
        elif k in (1, 3):
            m.jouer("flute_soprano", orne, 0.58, 0.15, 0.36, 0.92)
            m.jouer("flute_alto", alto, 0.46, -0.28, 0.34, 0.94)
            m.jouer("flute_tenor", tenor, 0.56, 0.34, 0.34, 0.94)
        else:
            m.jouer("flute_alto", orne, 0.66, 0.10, 0.34, 0.94)
            m.jouer("viole", alto, 0.46, -0.28, 0.34, 0.98)
            m.jouer("viole", tenor, 0.50, 0.30, 0.34, 0.98)
        if k > 0:
            graves = [Note(n.t, n.d, n.h - 12, 0.42) for n in tenor if n.d >= 1.9 or n.t % 2 == 0]
            m.jouer("flute_basse" if k < 4 else "violoncelle", graves, 0.48, 0.0, 0.32, 0.96)
            luth = [Note(n.t + d_, 1.5, n.h - 12 + e, 0.42) for n in tenor if n.t % 2 == 0 for d_, e in ((0, 0), (1.0, 7))]
            m.jouer("luth", luth, 0.42, -0.40, 0.24)
    m.jouer("petit_tambour", frapper("D...t.t.d.t.", 2, 0.5, 0.42), 0.28, 0.0, 0.26)
    m.jouer("petit_tambour", decaler(frapper("D...t.t.d.t.", 40, 0.5, 0.42), ou), 0.24, 0.0, 0.26)
    m.jouer("cymbalettes", [Note(ou + k * 12 + 0.0, 1, 60, 0.3, "d") for k in range(4, 20)], 0.07, 0.45, 0.4)
    fin = ou + 5 * P
    m.allure(fin - 14, 128)
    m.allure(fin - 1, 92)
    return finir(m.rendre(3.0))


def chapelle(a):
    """Un chant de chapelle : une voix, puis deux à la quinte, puis l'orgue."""
    m = Morceau(a, 58, 4, "nef", 25)
    v1 = "d4 f e d | c2 d2 | f4 g a g | a2. r4 | a4 c' b a | g2 a2 | f4 e d c | d2. r4 |"
    v2 = "a4 a b c' | d'2 c'2 | b4 a g a | a2. r4 | f4 g a f | g2 e2 | f4 e c e | d2. r4 |"
    ou, L_ = 4.0, 32.0
    un, deux = lire(v1, 3, force=0.5), lire(v2, 3, force=0.55)
    m.jouer("cloches", [Note(0, 4, 50, 0.4), Note(2 * L_ + 2, 4, 57, 0.28), Note(4 * L_ + 3, 6, 50, 0.4)], 0.22, 0.4, 0.6)
    m.jouer("voix", decaler(un, ou), 0.78, 0.0, 0.5, 1.0)
    m.jouer("voix", decaler(deux, ou + L_), 0.70, -0.15, 0.5, 1.0)
    m.jouer("voix", decaler(degre(deux, 4), ou + L_), 0.50, 0.25, 0.5, 1.0)
    m.jouer("voix", decaler(un, ou + 2 * L_), 0.60, -0.2, 0.5, 1.0)
    m.jouer("voix", decaler(degre(un, 4), ou + 2 * L_), 0.46, 0.2, 0.5, 1.0)
    m.jouer("orgue", decaler(transposer(un, 12), ou + 2 * L_), 0.44, 0.1, 0.42, 1.0)
    m.jouer("orgue", decaler([Note(t, 4.05, h, 0.4) for t in range(0, 32, 4) for h in (38, 50, 57)], ou + 2 * L_), 0.32, 0.0, 0.42, 1.0)
    g = grille("Dm . | G . | Em . | Am . | F . | C . | Am . | D5 . |")
    m.jouer("voix", decaler(transposer(deux, 12), ou + 3 * L_), 0.62, 0.0, 0.5, 1.0)
    m.jouer("orgue", decaler(plaquer(g, 50, 4, 0.42, 1.02), ou + 3 * L_), 0.40, 0.0, 0.42, 1.0)
    m.jouer("orgue", decaler([Note(t, d * 1.02, x.grave(36), 0.45) for t, d, x in g], ou + 3 * L_), 0.34, 0.0, 0.42, 1.0)
    fin = ou + 4 * L_
    m.jouer("orgue", [Note(fin, 6, h, 0.36) for h in (38, 45, 50, 57)], 0.40, 0.0, 0.5, 1.0)
    m.jouer("voix", [Note(fin, 5.5, h, 0.34) for h in (50, 57)], 0.44, 0.0, 0.55, 1.0)
    return finir(m.rendre(6.0), -21.0)


def tenture(a):
    """Devant la tenture : des cordes graves, un psaltérion qu'on frotte, quelque chose qui tourne une page."""
    m = Morceau(a, 56, 4, "nef", 26)
    v = "e1 | f2 g4 a | g2. f4 | e1 | b2 c'4 b | a2 g2 | f4 g f d | e1 |"
    g = grille("Em | F | C | Em | Em | Am Em | Dm | Em |")
    controler("tenture", lire(v), g)
    ou, L_ = 8.0, 32.0
    m.jouer("tremolo_grave", [Note(0, 8.2, 40, 0.34), Note(0, 8.2, 47, 0.28)], 0.34, 0.0, 0.42, 1.0)
    for k in range(3):
        m.jouer("contrebasse", decaler([Note(t, d * 1.02, x.grave(28 if k else 40), 0.40) for t, d, x in g], ou + k * L_), 0.40, 0.0, 0.34, 1.0)
        m.jouer("violoncelles", decaler(plaquer(g, 47, 3, 0.32 + 0.05 * k, 1.02), ou + k * L_), 0.36, 0.0, 0.4, 1.0)
        m.jouer("harpe", decaler(broder(g, "0 r 2 r 4 r 3 r", 40, 0.5, 0.36, 5.0), ou + k * L_), 0.46, -0.3, 0.4)
    m.jouer("psalterion_archet", decaler(lire(v, 5, force=0.48), ou), 0.66, 0.15, 0.5, 1.0)
    m.jouer("flute_basse", decaler(lire(v, 4, force=0.55), ou + L_), 0.70, -0.08, 0.48)
    m.jouer("psalterion_archet", decaler(lire(v, 5, force=0.48), ou + 2 * L_), 0.54, 0.15, 0.5, 1.0)
    m.jouer("voix", decaler(lire(v, 4, force=0.42), ou + 2 * L_), 0.46, -0.05, 0.52, 1.0)
    m.jouer("cloches", [Note(ou + t, 6, 52, 0.3) for t in (0, 32, 64, 96)], 0.20, 0.45, 0.6)
    m.jouer("tambour", [Note(ou + t + d, 1, 60, f, "d") for t in range(0, 96, 8) for d, f in ((0, 0.42), (0.5, 0.25))], 0.30, 0.0, 0.45)
    fin = ou + 3 * L_
    m.jouer("violoncelles", [Note(fin, 7, h, 0.3) for h in (40, 47, 52)], 0.34, 0.0, 0.45, 1.0)
    m.jouer("harpe", [Note(fin + 0.14 * k, 6, h, 0.32) for k, h in enumerate((40, 47, 52, 59, 64, 71))], 0.46, -0.3, 0.45)
    return finir(m.rendre(5.0), -21.0)


def comptoir(a):
    """Derrière le comptoir : une clarinette qui range les étagères en swinguant."""
    m = Morceau(a, 116, 4, "salle", 27)
    g = grille("C Am | Dm G | C Am | Dm G | F . | Em Am | Dm G | C . |")
    v = "g4 e'8 d' c'4 a | f4 a8 g d4 g | g4 e'8 d' c'4 a | a4 f8 a b4 d' | c'4. a8 f4 a | g4 b8 a e4 c' | f4 a8 f d8 e f g | e4 c c2 |"
    h = grille("Am . | Dm . | G . | C . | F . | Dm . | Am Em | G . |")
    w = "e'4 r8 c' a4 c' | d'4 r8 a f4 a | b4 r8 g d4 g | e'4. d'8 c'2 | c'8 a f a c'4 a | f8 d f a d'4 a | c'4 a8 c' b4 g | d'2 b4 g |"
    controler("comptoir", lire(v), g)
    controler("comptoir, second air", lire(w), h)
    ou, L_ = 8.0, 32.0
    s = lambda n: balancer(n, 0.64)
    marche_ = lambda x: [Note(t + k, 0.9, y.grave(36) + e, 0.55) for t, d, y in x for k, e in zip(range(int(d)), (0, 7, 12, 7) if d > 2 else (0, 7))]
    m.jouer("contrebasse_pizz", marche_(grille("C Am | Dm G |")), 0.66, 0.0, 0.15)
    for k, (x, vv) in enumerate([(g, v), (g, v), (h, w), (g, v)]):
        m.jouer("contrebasse_pizz", decaler(marche_(x), ou + k * L_), 0.66, 0.0, 0.15)
        m.jouer("clavecin" if k != 1 else "luth", decaler(s(broder(x, "r 2+3+4^ r 2+3^ r 3+4+5^ r 2+3^", 52, 0.5, 0.36, 0.5)), ou + k * L_), 0.34, -0.38, 0.22)
        qui = ["clarinette", "psalterion", "flute_tenor", "clarinette"][k]
        m.jouer(qui, decaler(s(lire(vv, 5 if qui == "psalterion" else 4, force=0.54)), ou + k * L_), 0.74 if qui != "psalterion" else 0.62, 0.15, 0.28, 0.88)
    m.jouer("pizz", decaler(s(broder(g, "4^ r 5^ r 4^ r 6^ r", 55, 0.5, 0.36)), ou + 3 * L_), 0.34, 0.40, 0.3)
    m.jouer("tambourin", decaler(s(frapper("..t...tk", 32, 0.5, 0.36)), ou), 0.10, 0.38, 0.2)
    m.jouer("petit_tambour", decaler(s(frapper("D..t....", 32, 0.5, 0.36)), ou), 0.17, 0.0, 0.2)
    fin = ou + 4 * L_
    m.jouer("clarinette", decaler(s(lire("e4 g8 e c4 g | c'2 r2 |", 4, force=0.46)), fin), 0.70, 0.12, 0.32, 0.88)
    m.jouer("contrebasse_pizz", decaler(lire("c4 g, c g, | c2 r2 |", 2, force=0.55), fin), 0.66, 0.0, 0.2)
    return finir(m.rendre(2.5), -20.0)


def cabinet(a):
    """Le cabinet de curiosités : une valse d'automate, pour les livres, les jouets et les vieilleries."""
    m = Morceau(a, 122, 3, "salle", 28)
    g = grille("Am . . | Em . . | F . . | C . . | Dm . . | Am . . | Em . . | Am . . |", 3)
    v = "a4 c' e' | b4 e' g' | a4 c' f' | e'4 c' g | f4 a d' | e4 a c' | b4 g e | a2. |"
    h = grille("F . . | C . . | Dm . . | G . . | Dm . . | Am . . | Em . . | Am . . |", 3)
    w = "c'4 b a | g2 e4 | f4 g a | b2 g4 | d'4 c' a | c'2 a4 | b4 g b | a2. |"
    controler("cabinet", lire(w, mesure=3), h)
    ou, P = 12.0, 24.0
    valse = lambda x, f=0.42: broder(x, "0 2+3^ 2+3^", 45, 1.0, f, 0.8)
    m.jouer("harpe", valse(grille("Am . . | Am . . | Em . . | Am . . |", 3)), 0.50, -0.3, 0.3)
    for k, (x, vv) in enumerate([(g, v), (g, v), (h, w), (g, v), (h, w), (g, v)]):
        m.jouer("harpe" if k % 2 == 0 else "pizz_grave", decaler(valse(x), ou + k * P), 0.48, -0.3, 0.3)
        chant = decaler(lire(vv, 5, 3, 0.48), ou + k * P)
        m.jouer(["glock", "psalterion", "basson", "glock", "flute_alto", "psalterion"][k], chant, [0.44, 0.60, 0.70, 0.36, 0.72, 0.52][k], 0.2, 0.38, 0.92, haut=[12, 0, -24, 12, 0, 0][k])
        if k == 3:
            m.jouer("clarinette", decaler([Note(t, 2.9, x_.pile(57, 3)[1], 0.4) for t, _, x_ in x], ou + k * P), 0.46, 0.0, 0.32)
        if k == 5:
            m.jouer("glock", forcer(chant, 0.7), 0.26, 0.45, 0.42, haut=12)
            m.jouer("basson", decaler([Note(t, 0.8, x_.grave(33), 0.45) for t, _, x_ in x], ou + k * P), 0.46, -0.1, 0.3)
    m.jouer("bois", decaler(frapper("k.t", 48, 1.0, 0.3), ou), 0.045, 0.5, 0.3)
    fin = ou + 6 * P
    m.jouer("glock", decaler(lire("a4 c' e' | a'2. |", 6, 3, 0.36), fin), 0.36, 0.2, 0.45)
    m.jouer("harpe", decaler(lire("<a e'>2. | <a, e>2. |", 3, 3, 0.4), fin), 0.48, -0.3, 0.4)
    m.allure(fin - 6, 122)
    m.allure(fin + 4, 78)
    return finir(m.rendre(3.0), -20.0)


def piste(a):
    """Sur la piste du trésor : une question, une réponse, et des pas sur du bois."""
    m = Morceau(a, 96, 4, "salle", 29)
    g = grille("Dm . | C . | Dm . | Am . | Dm . | F . | Em Am | Dm . |")
    q = "a4^ r8 a c'4. b8 | a8 g e4 r2 | f4^ r8 f a4. g8 | e8 d c4 r2 | d4^ r8 d f4 g | a4 b c'2 | b8 a g e c4 e | d2 r2 |"
    controler("piste", lire(q), g)
    reponse = "r1 | r2 r8 g^ c'^ e'^ | r1 | r2 r8 e^ a^ c'^ | r1 | r2 r8 a^ c'^ f'^ | r1 | r2 r8 d'^ a^ d'^ |"
    marche_ = "0^ r 2^ r 3^ 2^ r 1^"
    ou, L_ = 16.0, 32.0
    m.jouer("pizz_grave", broder(grille("Dm . | Dm . | C . | Dm . |"), marche_, 38, 0.5, 0.5), 0.62, 0.0, 0.25)
    for k in range(4):
        m.jouer("pizz_grave", decaler(broder(g, marche_, 38, 0.5, 0.52), ou + k * L_), 0.60, 0.0, 0.25)
    m.jouer("flute_tenor", decaler(lire(q, 4, force=0.52), ou), 0.80, 0.18, 0.32, 0.86)
    m.jouer("hautbois", decaler(lire(reponse, 5, force=0.45), ou), 0.50, -0.30, 0.36)
    m.jouer("clarinette", decaler(lire(q, 4, force=0.52), ou + L_), 0.70, 0.10, 0.32, 0.86)
    m.jouer("pizz", decaler(lire(reponse, 5, force=0.5), ou + L_), 0.50, -0.34, 0.36)
    # Un moment de doute : la mélodie s'éloigne, les cordes retiennent leur souffle.
    m.jouer("tremolo", decaler(plaquer(g, 64, 2, 0.28, 1.0), ou + 2 * L_), 0.18, 0.1, 0.45, 1.0)
    m.jouer("flute_basse", decaler(lire("d2. a4 | g2 e2 | f2. a4 | e1 | d2. f4 | a2 c'2 | b2 a2 | d1 |", 4, force=0.5), ou + 2 * L_), 0.66, -0.05, 0.42)
    m.jouer("flute_alto", decaler(lire(q, 5, force=0.52), ou + 3 * L_), 0.62, 0.20, 0.32, 0.86)
    m.jouer("basson", decaler(lire(q, 3, force=0.5), ou + 3 * L_), 0.52, -0.10, 0.28, 0.80)
    m.jouer("hautbois", decaler(lire(reponse, 5, force=0.45), ou + 3 * L_), 0.45, -0.34, 0.36)
    m.jouer("claves", decaler(frapper("d..t..d...t.d...", 8, 0.5, 0.36), ou), 0.09, 0.45, 0.35)
    m.jouer("bois", decaler(frapper("..k...k...k.t.k.", 16, 0.5, 0.36), ou), 0.09, -0.45, 0.35)
    m.jouer("tambour", decaler(frapper("D.....t.", 32, 0.5, 0.42), ou), 0.26, 0.0, 0.25)
    m.jouer("grelots", decaler(frapper("t.......", 24, 0.5, 0.3), ou + L_), 0.07, 0.3, 0.3)
    fin = ou + 4 * L_
    m.jouer("pizz_grave", decaler(lire("d4^ r a,^ r | d4^ r r2 |", 3, force=0.5), fin), 0.62, 0.0, 0.3)
    m.jouer("flute_tenor", decaler(lire("a4^ r8 a^ d'4^ r | r1 |", 4, force=0.45), fin), 0.76, 0.18, 0.36)
    return finir(m.rendre(2.5), -20.0)


# --- La cinématique : la musique suit l'image ------------------------------------------------------------

# Les rendez-vous avec scripts/cinematique.gd : (temps en noires, seconde). Le carton de 1456 ; Gaspard ; la bouteille ; René ;
# il lève sa coupe ; il boit, et tout se tait ; il a bu ; les murs se plissent ; le noir des six siècles ; la porte se tisse ;
# le roi en sort ; le joueur prend la main ; fin.
REPERES = [(0, 0.0), (4, 3.6), (12, 8.6), (18, 13.1), (22, 16.2), (24, 17.5), (25, 18.95), (26, 19.6), (34, 25.0), (38, 27.6), (42, 30.1),
           (58, 40.1), (66, 45.9)]


def sans_fin(duree, fond=73.42, tours=(0.25, 1.9), graine=7):
    """Des cordes qui montent sans jamais arriver : quand une voix sort par le haut, une autre entre par le bas."""
    n = int(duree * SR)
    t = np.arange(n) / SR
    monte = np.cumsum(tours[0] + (tours[1] - tours[0]) * (t / duree) ** 2) / SR
    r = np.random.default_rng(graine)
    y = np.zeros((n, 2))
    for cote in (0, 1):
        for voix in range(3):
            de = 1.0 + r.uniform(-0.006, 0.006)
            for k in range(6):
                x = (k + monte + voix * 0.017) % 6.0
                f = fond * de * 2.0 ** x
                force = np.exp(-0.5 * ((x - 2.9) / 1.05) ** 2)
                phase = 2 * np.pi * np.cumsum(f) / SR + r.uniform(0, 6.28)
                y[:, cote] += force * (np.sin(phase) + 0.42 * np.sin(2 * phase) + 0.24 * np.sin(3 * phase) + 0.12 * np.sin(4 * phase))
    return y * ((t / duree) ** 1.7 * np.minimum(1.0, (duree - t) / 0.05))[:, None] / 6.0


def cinematique(a):
    """Le prologue : la cour, le guignolet, la chute à travers les siècles, et le roi qui passe la porte sur son propre thème."""
    m = Morceau(a, 88, 4, "cour", 31).caler(*REPERES)
    luth = lire(LUTH, 3, force=0.55)
    # Le carton de 1456 : la cloche du château, la vielle qui s'éveille, une flûte qui demande la parole.
    m.jouer("cloches", [Note(0, 4, 50, 0.55)], 0.30, 0.25, 0.6)
    m.jouer("vielle", gonfler([Note(0, 12.2, 38, 0.40), Note(0, 12.2, 45, 0.34)], 1.0, 1.0), 0.34, -0.05, 0.35, 1.0)
    m.jouer("tambour", frapper("D....tD.D....t..D....tD.", 1, 0.5, 0.5), 0.34, 0.0, 0.3)
    m.jouer("flute_alto", lire("r2 a8 b c' e' |", 5, force=0.42), 0.80, 0.22, 0.45)
    # Gaspard s'incline : le thème, le luth, ses grelots, et un basson qui n'est pas dupe.
    m.jouer("luth", decaler(garder(luth, 0, 8), 4), 0.70, -0.30, 0.25)
    m.jouer("flute_alto", decaler(garder(lire(ROI, force=0.52), 0, 8), 4), 0.80, 0.22, 0.42)
    m.jouer("grelots", [Note(4.6, 1, 60, 0.6, "d"), Note(5.4, 1, 60, 0.4, "t"), Note(8.6, 1, 60, 0.45, "d")], 0.16, 0.45, 0.35)
    m.jouer("basson", decaler(lire("r1 | r4 r8 d^ f^ a^ d'4^ |", 3, force=0.5), 4), 0.62, 0.30, 0.3)
    # La bouteille : un parfum de poison, demi-ton contre demi-ton.
    m.jouer("harpe", decaler(lire("d8 a d' e-' a' b-' | c# g b- e' g' a' |", 3, 3, 0.42), 12), 0.60, -0.25, 0.45)
    m.jouer("psalterion", decaler(lire("a'4.& b-'8 a'4 | f'8 e'4. c#'4 |", 5, 3, 0.42), 12), 0.50, 0.25, 0.55)
    m.jouer("verres", [Note(12, 3, 74, 0.4), Note(12, 3, 81, 0.35), Note(15, 3, 73, 0.4), Note(15, 3, 82, 0.4)], 0.24, 0.0, 0.6)
    m.jouer("violoncelles", [Note(12, 3.05, 38, 0.36), Note(15, 3.05, 37, 0.42)], 0.40, 0.0, 0.4, 1.0)
    # René plaisante, puis il boit : trois notes qui descendent, et un silence où tout le monde se regarde.
    m.jouer("luth", decaler(garder(luth, 8, 10.5), 10), 0.70, -0.30, 0.25)
    m.jouer("basson", decaler(lire("d8^ r a,^ r d^ r r4 |", 3, force=0.5), 18), 0.60, 0.10, 0.28)
    m.jouer("pizz_grave", [Note(22.4, 0.4, 57, 0.6, "^"), Note(22.9, 0.4, 53, 0.6, "^"), Note(23.4, 0.5, 50, 0.7, "^")], 0.62, 0.0, 0.3)
    m.jouer("tambour", [Note(25.0, 1, 60, 0.45, "d"), Note(25.5, 1, 60, 0.25, "d")], 0.40, 0.0, 0.45)
    m.jouer("glock", [Note(25.5, 2, 93, 0.3)], 0.26, 0.4, 0.7)
    # Les murs se plissent : la gamme par tons, qui n'a ni haut ni bas, et le thème qui se déforme.
    tons = [50, 52, 54, 56, 58, 60, 62, 64, 66, 68, 70, 72, 74, 76, 78, 80]
    vagues, k = [], 0
    for i in range(48):
        k = i % 30
        k = k if k < 16 else 30 - k
        vagues.append(Note(26 + i / 6.0, 1.2, tons[k], 0.22 + 0.5 * i / 48.0))
    m.jouer("harpe", vagues, 0.62, -0.2, 0.45)
    m.jouer("tremolo", [Note(26 + 2 * i, 2.05, h, 0.22 + 0.13 * i) for i, p in enumerate(((74, 80), (76, 82), (78, 84), (80, 86))) for h in p], 0.34, 0.1, 0.45, 1.0)
    m.jouer("violoncelles", gonfler(decaler(lire("d2 c# | c4 b, b-, a, |", 3, force=0.42), 26), 0.8, 1.6), 0.42, 0.0, 0.4, 1.0)
    m.jouer("flute_alto", gonfler(decaler(lire("r4 d'4. e8 f#4 | b-4. g#8 a#8 c' d'4 |", 5, force=0.42), 26), 0.9, 1.4), 0.62, 0.35, 0.6)
    m.jouer("timbales", [Note(30 + i / 8.0, 0.2, 60, 0.10 + 0.62 * (i / 32.0) ** 1.6, "d") for i in range(32)], 0.36, 0.0, 0.3)
    m.ajouter(sans_fin(m.secondes(34) - m.secondes(26.4)), m.secondes(26.4), 0.17, 0.35)
    # Le noir : six siècles au galop d'une horloge, puis une cloche qui n'existait pas.
    tic, k, pas_ = 34.25, 0, 0.5
    while tic < 37.6:
        m.jouer("bois", [Note(tic, 0.2, 60, 0.30 + 0.05 * k, "kt"[k % 2])], 0.11, -0.3 + 0.6 * (k % 2), 0.5)
        tic, k, pas_ = tic + pas_, k + 1, max(pas_ * 0.86, 0.085)
    m.jouer("cloches", [Note(34, 6, 38, 0.6)], 0.40, 0.0, 0.8)
    m.jouer("verres", gonfler([Note(34.3, 3.9, 74, 0.34), Note(34.6, 3.6, 81, 0.34), Note(35.2, 3.0, 88, 0.28)], 0.8, 1.2), 0.24, 0.0, 0.6)
    blanches = [50, 52, 53, 55, 57, 59, 60, 62, 64, 65, 67, 69, 71, 72, 74, 76, 77, 79, 81, 83, 84, 86]
    m.jouer("harpe", [Note(36.4 + 0.075 * i, 2.5, h, 0.24 + 0.014 * i) for i, h in enumerate(blanches)], 0.60, 0.15, 0.5)
    m.jouer("clochettes", [Note(37.0, 1, 86, 0.5), Note(37.42, 1.6, 81, 0.5)], 0.30, 0.45, 0.5)
    # La porte se tisse : un métier à tisser, fil d'or après fil d'or.
    metier = grille("Dm F | G A |", 2, 38)
    m.jouer("psalterion", gonfler(broder(metier, "0 2 3 4", 57, 0.25, 0.42, 2.0), 0.7, 1.5), 0.56, 0.32, 0.4)
    m.jouer("clavecin", gonfler(broder(metier, "3 4 5 6", 57, 0.25, 0.40, 1.0), 0.6, 1.4), 0.40, -0.35, 0.35)
    m.jouer("violons", gonfler(plaquer(metier, 62, 3, 0.34, 1.0), 0.7, 1.7), 0.34, 0.0, 0.4, 1.0)
    m.jouer("bois", decaler(frapper("d.t.d.t.d.t.dtdt", 1, 0.25, 0.5), 38), 0.13, 0.0, 0.3)
    m.jouer("petit_tambour", [Note(40 + i / 8.0, 0.1, 60, 0.12 + 0.5 * (i / 16.0) ** 1.5, "t") for i in range(16)], 0.26, 0.0, 0.25)
    m.jouer("timbales", [Note(41.0, 0.5, 60, 0.5, "a"), Note(41.5, 0.5, 60, 0.6, "a"), Note(42.0, 1.5, 60, 0.85, "d")], 0.42, 0.0, 0.3)
    # Il en sort : son thème, en entier et en marchant, avec les gens d'aujourd'hui dessous.
    g = [(t + 42, d, x) for t, d, x in grille("Dm . | G Dm | F Am | F Dm |")]
    chant = decaler(garder(lire(ROI, force=0.64), 0, 16), 42)
    m.jouer("flute_alto", chant, 0.86, 0.18, 0.38)
    m.jouer("violons", forcer(chant, 0.8), 0.46, -0.05, 0.4, 1.0, haut=-12)
    m.jouer("flute_soprano", forcer(decaler(garder(lire(ROI, force=0.6), 8, 16), 42), 0.8), 0.46, 0.38, 0.4)
    m.jouer("luth", decaler(broder(grille("Dm . | G Dm | F Am | F Dm |"), "0 2 3 2 4 3 2 3", 45, 0.5, 0.58, 1.6), 42), 0.66, -0.35, 0.22)
    m.jouer("saqueboute", [Note(42, 1.4, h, 0.55) for h in (50, 57, 62)] + [Note(46, 1.2, h, 0.45) for h in (55, 59, 62)] + [Note(50, 1.2, h, 0.45) for h in (53, 57, 60)], 0.34, -0.2, 0.35)
    m.jouer("harpe", [Note(42 + 0.05 * i, 4, h, 0.5) for i, h in enumerate((38, 45, 50, 57, 62, 65, 69, 74, 77, 81, 86))], 0.56, 0.0, 0.4)
    for t, d, x in g:
        b = x.grave(36)
        motif = ((0, 1.4, 0), (1.5, 0.45, 7), (2.5, 0.45, 12), (3.0, 0.9, 7)) if d > 3 else ((0, 0.95, 0), (1.5, 0.45, 7))
        m.jouer("contrebasse_pizz", [Note(t + p, q, b + e, 0.62) for p, q, e in motif], 0.76, 0.0, 0.12)
    m.jouer("tambour", decaler(frapper("D.....t...D.....|D.....t.D.D...t.", 2, 0.25, 0.6), 42), 0.42, 0.0, 0.15)
    m.jouer("mains", decaler(frapper("..d...d.", 4, 0.5, 0.5), 42), 0.15, 0.25, 0.28)
    m.jouer("tambourin", decaler(frapper("t.t.t.t.", 4, 0.5, 0.34), 42), 0.09, 0.45, 0.2)
    m.jouer("vielle", [Note(42, 20, 38, 0.36), Note(42, 20, 45, 0.30)], 0.26, 0.0, 0.3, 1.0)
    # La main passe au joueur pendant que la phrase finit.
    m.jouer("flute_alto", decaler(lire("f4 g8 f e4 c | d1 |", 5, force=0.5), 58), 0.82, 0.18, 0.45)
    m.jouer("luth", decaler(broder(grille("Dm Am |"), "0 2 3 2 4 3 2 3", 45, 0.5, 0.48, 1.8), 58), 0.62, -0.35, 0.25)
    m.jouer("contrebasse_pizz", [Note(58, 1.4, 38, 0.55), Note(60, 1.4, 45, 0.5), Note(62, 3, 38, 0.55)], 0.72, 0.0, 0.15)
    m.jouer("violons", [Note(58, 2, h, 0.32) for h in (62, 65, 69)] + [Note(60, 2.05, h, 0.32) for h in (60, 64, 69)] + [Note(62, 4, h, 0.30) for h in (62, 65, 69)], 0.24, 0.0, 0.42, 1.0)
    m.jouer("harpe", [Note(62 + 0.09 * i, 4, h, 0.40) for i, h in enumerate((38, 45, 50, 57, 62, 65, 69, 74, 81))], 0.56, -0.2, 0.45)
    m.jouer("tambour", [Note(62, 1, 60, 0.5, "d")], 0.40, 0.0, 0.3)
    m.jouer("clochettes", [Note(63.5, 1, 86, 0.34), Note(63.92, 2, 81, 0.34)], 0.26, 0.45, 0.5)
    return finir(m.rendre(3.5, pile=True), -17.5)


# Les rendez-vous de la scène où la Maison d'Adam se souvient (scripts/souvenir_maison.gd) : le carton de 1491 ; la première
# poutre s'envole ; le faîte est posé ; Adam et Ève s'en vont ; le pignon tombe ; il revient ; elle parle au roi ; l'éclat ; fin.
REPERES_MAISON = [(0, 0.0), (8, 6.4), (32, 22.0), (40, 28.4), (46, 33.4), (50, 37.2), (56, 41.4), (62, 46.0), (66, 49.4)]
MAISON = "d4. e8 f4 a | c'2 a4 f | g4. a8 g4 e | d4 g b2 | a4 d' c' a | b4 c'8 d' e'2 |"
MAISON_G = "Dm | F | C | G | Dm F | G A |"


def souvenir(a):
    """La maison se souvient : un chantier qui prend un instrument de plus à chaque étage, une chanson à deux flûtes sous le
    pommier, un trou dans la mélodie là où il y avait un pignon, et le thème du roi, tout bas."""
    m = Morceau(a, 80, 4, "nef", 57).caler(*REPERES_MAISON)
    # Le carton : une cloche, une corde qui s'étire, le bois qui craque.
    m.jouer("cloches", [Note(0, 7, 50, 0.5), Note(5.5, 4, 57, 0.28)], 0.28, 0.2, 0.7)
    m.jouer("contrebasse", gonfler([Note(0, 8.1, 38, 0.36), Note(0, 8.1, 45, 0.26)], 0.7, 1.2), 0.42, 0.0, 0.4, 1.0)
    m.jouer("viole", gonfler(lire("r2 r4 a, | d2 e4 c |", 5, force=0.36), 0.8, 1.2), 0.50, -0.15, 0.5, 1.0)
    m.jouer("bois", [Note(6.0, 0.2, 60, 0.4, "d"), Note(7.0, 0.2, 60, 0.5, "d"), Note(7.5, 0.2, 60, 0.4, "t")], 0.13, 0.25, 0.5)
    # Le chantier : à chaque étage, un compagnon de plus.
    chant, g = lire(MAISON, 5, force=0.46), [(t + 8, d, x) for t, d, x in grille(MAISON_G)]
    controler("souvenir", chant, grille(MAISON_G))
    m.jouer("violoncelles", gonfler(decaler(lire(MAISON, 4, force=0.50), 8), 0.85, 1.35), 0.62, 0.0, 0.4, 1.0)
    m.jouer("psalterion", gonfler(broder(g, "0 2 3 4 3 2 4 3", 50, 0.5, 0.40, 2.0), 0.8, 1.3), 0.52, 0.32, 0.42)
    m.jouer("contrebasse_pizz", [Note(t + p, 0.9, x.grave(36), 0.5) for t, d, x in g for p in range(0, int(d), 2)], 0.62, 0.0, 0.16)
    m.jouer("viole", gonfler(decaler(garder(chant, 8, 24), 8), 0.8, 1.3), 0.50, -0.2, 0.42, 1.0)
    m.jouer("harpe", gonfler([n for n in broder(g, "0 3 2 4 3 5 4 2", 45, 0.5, 0.42, 3.0) if n.t >= 16], 0.8, 1.3), 0.56, -0.32, 0.42)
    m.jouer("clavecin", gonfler([n for n in broder(g, "3 4 5 6", 57, 0.25, 0.36, 1.0) if n.t >= 24], 0.7, 1.4), 0.34, -0.4, 0.35)
    m.jouer("flute_soprano", gonfler(decaler(garder(chant, 16, 24), 8), 0.8, 1.2), 0.58, 0.3, 0.45, haut=12)
    m.jouer("violons", gonfler(plaquer([x for x in g if x[0] >= 24], 62, 3, 0.36, 1.0), 0.7, 1.6), 0.40, 0.05, 0.42, 1.0)
    # Les charpentiers : maillets et ciseaux, de plus en plus nombreux.
    m.jouer("bois", decaler(frapper("d...t...|d...t.t.", 1, 0.5, 0.42), 8), 0.13, -0.3, 0.4)
    m.jouer("bois", decaler(frapper("d.t.d.t.|d.tkd.t.", 1, 0.5, 0.46), 16), 0.14, 0.3, 0.4)
    m.jouer("bois", decaler(frapper("d.t.dtk.d.t.dtkt|d.tkd.tkdtktdtkt", 1, 0.25, 0.50), 24), 0.14, 0.0, 0.4)
    m.jouer("tambour", decaler(frapper("D...d...|D...d.t.", 1, 0.5, 0.42), 16), 0.32, 0.0, 0.25)
    m.jouer("tambour", decaler(frapper("D.t.d.t.|D.t.D.D.", 1, 0.5, 0.52), 24), 0.36, 0.0, 0.25)
    blanches = [50, 52, 53, 55, 57, 59, 60, 62, 64, 65, 67, 69, 71, 72, 74, 76, 77, 79, 81, 83, 84, 86]
    m.jouer("harpe", [Note(30.3 + 0.075 * i, 2.5, h, 0.26 + 0.014 * i) for i, h in enumerate(blanches)], 0.56, 0.15, 0.5)
    # Le faîte est posé : un accord, et l'on respire.
    m.jouer("violons", [Note(32, 3.6, h, 0.40) for h in (62, 65, 69, 74)], 0.40, 0.0, 0.45, 1.0)
    m.jouer("violoncelles", [Note(32, 4.0, h, 0.42) for h in (38, 45, 50)], 0.50, 0.0, 0.45, 1.0)
    m.jouer("cloches", [Note(32, 6, 62, 0.42)], 0.26, 0.2, 0.7)
    m.jouer("tambour", [Note(32, 1, 60, 0.6, "d")], 0.42, 0.0, 0.35)
    # Sous le pommier : deux flûtes, elle en retard d'un temps sur lui. Elles s'arrêtent au milieu d'un mot.
    m.jouer("flute_tenor", decaler(lire("r2 d'4. e'8 | f'4 e'8 d' c'4 a |", 5, force=0.46), 32), 0.82, -0.25, 0.48)
    m.jouer("flute_soprano", decaler(lire("r2 r4 a' | g'8 f' e'4 f'8 e' d'4 |", 5, force=0.42), 32), 0.62, 0.28, 0.5)
    m.jouer("harpe", broder([(t + 32, d, x) for t, d, x in grille("Dm | C F |")], "0 r 2 3 r 4 3 2", 45, 0.5, 0.36, 3.0), 0.46, -0.3, 0.45)
    # Ils s'en vont : une pomme roule, une corde cherche sa chanson, la reprend au début…
    m.jouer("glock", [Note(40.0, 2, 93, 0.34), Note(40.5, 2, 88, 0.28), Note(41.5, 2, 81, 0.22)], 0.28, 0.35, 0.7)
    m.jouer("contrebasse", [Note(40, 6.0, 38, 0.32)], 0.40, 0.0, 0.4, 1.0)
    m.jouer("viole", decaler(garder(chant, 0, 4), 42), 0.56, -0.1, 0.5, 1.0)
    # … et voilà le trou : cent quarante ans, comptés par une horloge pressée.
    m.jouer("timbales", [Note(46, 1.5, 60, 0.7, "d")], 0.42, 0.0, 0.4)
    m.jouer("tremolo_grave", gonfler([Note(46, 4.0, 38, 0.30), Note(46, 4.0, 45, 0.24)], 1.2, 0.5), 0.34, 0.0, 0.45, 1.0)
    tic, k = 46.6, 0
    while tic < 49.8:
        m.jouer("bois", [Note(tic, 0.2, 60, 0.34, "kt"[k % 2])], 0.12, -0.3 + 0.6 * (k % 2), 0.5)
        tic, k = tic + max(0.42 * 0.88 ** k, 0.10), k + 1
    # Le pignon revient, et la mélodie reprend à la note même où on l'avait coupée.
    retour_ = [(t + 50, d, x) for t, d, x in grille("F | C |")]
    m.jouer("harpe", [Note(50 + 0.07 * i, 3, h, 0.44) for i, h in enumerate((41, 48, 53, 57, 60, 65, 69, 72, 77, 81))], 0.56, -0.2, 0.45)
    m.jouer("viole", decaler(garder(chant, 4, 10), 46), 0.58, -0.1, 0.45, 1.0)
    m.jouer("violoncelles", garder(plaquer(retour_, 45, 3, 0.36, 1.0), 50, 54), 0.42, 0.0, 0.42, 1.0)
    m.jouer("violons", garder(plaquer(retour_, 62, 3, 0.30, 1.0), 50, 54), 0.32, 0.1, 0.45, 1.0)
    m.jouer("violoncelles", [Note(54, 2.0, h, 0.32) for h in (43, 48, 52)], 0.40, 0.0, 0.42, 1.0)
    # Elle parle au roi : son thème à lui, sur un luth, sans personne autour.
    m.jouer("flute_alto", decaler(garder(lire(ROI, force=0.50), 0, 8), 56), 0.84, 0.15, 0.48)
    m.jouer("luth", decaler(garder(lire(LUTH, 3, force=0.48), 0, 8), 56), 0.66, -0.3, 0.32)
    m.jouer("violoncelles", [Note(56, 4.0, h, 0.30) for h in (38, 45, 53)] + [Note(60, 2.0, h, 0.32) for h in (43, 50, 59)], 0.38, 0.0, 0.42, 1.0)
    # L'éclat, puis la nuit d'aujourd'hui.
    m.jouer("violons", gonfler([Note(62, 4.4, h, 0.36) for h in (62, 69, 74, 77)], 1.2, 0.7), 0.38, 0.0, 0.5, 1.0)
    m.jouer("violoncelles", [Note(62, 4.4, h, 0.36) for h in (38, 45, 50)], 0.46, 0.0, 0.45, 1.0)
    m.jouer("harpe", [Note(62 + 0.07 * i, 4, h, 0.44) for i, h in enumerate((38, 45, 50, 57, 62, 65, 69, 74, 77, 81, 86))], 0.56, 0.1, 0.5)
    m.jouer("cloches", [Note(62, 6, 62, 0.42), Note(64, 5, 57, 0.34), Note(65.6, 5, 50, 0.34)], 0.28, 0.2, 0.75)
    m.jouer("glock", [Note(63.0, 2, 86, 0.30), Note(63.5, 2, 93, 0.26)], 0.24, 0.4, 0.7)
    return finir(m.rendre(4.0, pile=True), -18.5)


# --- L'action : ces deux-là tournent en rond tant que dure l'affaire ------------------------------------

def rixe(a):
    """La rixe : les chalemies crient, les saqueboutes poussent, tout le monde tape sur quelque chose."""
    m = Morceau(a, 222, 3, "cour", 30)
    va = "a8 b c' d'4 a8 | c'8 b a g4 e8 | f8 g a b4 g8 | a4. r4. | a8 b c' d'4 e'8 | f'8 e' d' c'4 a8 | b8 a g a4 e8 | d4. r4. |"
    vb = "d'4 d'8 d'4 a8 | c'4 c'8 c'4 g8 | b8 c' b a4 g8 | a4. a4. | f4 f8 a4 f8 | e4 e8 g4 e8 | f8 g f e4 c8 | d4. d4. |"
    ga = grille("Dm . | C . | F G | Am . | Dm . | F Am | G Am | Dm . |", 3)
    gb = grille("Dm . | C . | G . | Am . | F . | C . | F Am | Dm . |", 3)
    P = 24.0
    ordre = [(va, ga), (va, ga), (vb, gb), (va, ga), (vb, gb), (vb, gb)]
    for k, (v, g) in enumerate(ordre):
        chant = decaler(lire(v, 5, 3, 0.66), k * P)
        m.jouer("chalemie" if k not in (2,) else "vielle", chant, 0.70, 0.12, 0.26, 0.82, haut=0 if k != 2 else -12)
        if k in (1, 3, 5):
            m.jouer("chalemie", degre(chant, -2), 0.42, -0.20, 0.26, 0.82)
        if k in (3, 4):
            m.jouer("flute_soprano", chant, 0.40, 0.40, 0.28, 0.80)
        graves = [Note(t + x, 0.42, y.grave(38) + e, f, "^") for t, d, y in g for x, e, f in ([(0, 0, 0.75), (0.5, 0, 0.5), (1.0, 7, 0.6)] + ([(1.5, 0, 0.7), (2.0, 0, 0.5), (2.5, 7, 0.6)] if d > 2 else []))]
        m.jouer("basson", decaler(graves, k * P), 0.52, -0.10, 0.20)
        m.jouer("violoncelle", decaler(graves, k * P), 0.42, 0.15, 0.20)
        coups = [Note(t, 0.5, h, 0.8, "^") for t, d, y in g if t % 6 == 0 or d < 2 for h in y.pile(50, 3)]
        m.jouer("saqueboute", decaler(coups, k * P), 0.40, -0.25, 0.28)
    m.jouer("tambour", frapper("D.tD.tD.ttkt", 24, 0.5, 0.75), 0.42, 0.0, 0.2)
    m.jouer("tabor", frapper("D..d..D.dd.d", 24, 0.5, 0.6), 0.22, 0.10, 0.2)
    m.jouer("tambourin", frapper("d.td.td.td.t", 24, 0.5, 0.55), 0.13, 0.42, 0.22)
    m.jouer("timbales", [Note(k * 6.0, 1, 60, 0.7, "d") for k in range(24)] + [Note(k * 6.0 + 4.5, 1, 60, 0.6, "a") for k in range(24)], 0.34, 0.0, 0.26)
    boucle = m.secondes(6 * P)
    return finir(m.rendre(3.0), -18.0, boucle=boucle)


def poursuite(a):
    """Le guet aux trousses : une chasse à courre dont le gibier porte une couronne."""
    m = Morceau(a, 204, 3, "cour", 32)
    va = "d8 e f a f e | d e f g4 a8 | b a g a f d | e4. a,4. | d8 e f a f e | d e f g4 b8 | a g f e c e | d4. d4. |"
    vb = "d'4 d'8 c' b c' | a4 a8 f4 a8 | g a b c'4 e'8 | d'4. a4. | f'4 e'8 d'4 c'8 | b4 c'8 a4 f8 | g f e f e c | d4. d4. |"
    ga = grille("Dm . | Dm G | G Dm | Am . | Dm . | Dm G | F Am | Dm . |", 3)
    gb = grille("Dm . | Dm F | G C | Dm . | Dm . | G F | C Am | Dm . |", 3)
    trompes = "d4 d8 a4 a8 | d'4. a4. | d4 d8 a4 d'8 | e'4. d'4. | d4 d8 a4 a8 | d'4 d'8 a4 d'8 | e'4 d'8 a4 e'8 | d'4. d'4. |"
    controler("poursuite", lire(va, mesure=3), ga)
    P = 24.0
    ordre = [(va, ga, "vielle"), (va, ga, "flute_soprano"), (vb, gb, "chalemie"), (va, ga, "vielle"), (vb, gb, "flute_soprano"), (va, ga, "chalemie")]
    for k, (v, g, qui) in enumerate(ordre):
        chant = decaler(lire(v, 5, 3, 0.62), k * P)
        m.jouer(qui, chant, {"vielle": 0.86, "flute_soprano": 0.62, "chalemie": 0.60}[qui], 0.12, 0.24, 0.80, haut=-12 if qui == "vielle" else 0)
        if k in (1, 3, 5):
            m.jouer("vielle", forcer(chant, 0.85), 0.52, -0.22, 0.24, 0.78, haut=-12)
        if k in (2, 4):
            m.jouer("flute_alto", forcer(degre(chant, -2), 0.8), 0.40, 0.40, 0.26, 0.78)
        # Le galop : une basse qui trotte, un luth qui la pousse.
        trot = [Note(t + x, 0.42, y.grave(38) + e, f, "^") for t, d, y in g for x, e, f in ([(0, 0, 0.72), (1.0, 7, 0.5)] + ([(1.5, 0, 0.66), (2.5, 7, 0.5)] if d > 2 else []))]
        m.jouer("pizz_grave", decaler(trot, k * P), 0.62, 0.0, 0.18)
        m.jouer("luth", decaler(broder(g, "r 2+3^ 3+4^" if k % 2 == 0 else "0^ 2+3^ 3+4^", 50, 0.5, 0.48, 0.6), k * P), 0.46, -0.38, 0.20)
        if k in (1, 3, 5):
            m.jouer("cor", decaler(lire(trompes, 3, 3, 0.62), k * P), 0.54, -0.12, 0.42, 0.86)
            m.jouer("cor", decaler(degre(lire(trompes, 3, 3, 0.5), -4), k * P), 0.30, 0.25, 0.42, 0.86)
    m.jouer("tabor", frapper("D.dd.dD.dd.d", 24, 0.5, 0.52), 0.20, 0.08, 0.18)
    m.jouer("tambour", frapper("D..d..D..dt.", 24, 0.5, 0.62), 0.38, 0.0, 0.18)
    m.jouer("tambourin", frapper("t.tt.tt.tt.t", 24, 0.5, 0.42), 0.10, 0.42, 0.2)
    m.jouer("bois", frapper("k.tk.tk.tk.t", 24, 0.5, 0.42), 0.065, -0.48, 0.2)       # les sabots
    return finir(m.rendre(3.0), -18.0, boucle=m.secondes(6 * P))


def titre(a):
    """L'écran-titre : une danse de cour en ré, bien droite, avec héraut et vielle à roue. À la fin de la phrase, la musique
    déraille pour de bon (le disque ralentit, un tram sonne, un pigeon commente) et repart en valse musette ; puis les deux
    orchestres finissent par s'entendre. Ici, un temps dure une seconde : tout est posé à l'heure dite."""
    c, v = 60.0 / 276.0, 0.232                          # la croche de la danse, le temps de la valse
    LA = 69
    dm, do, sol, lam, fa = (-19, (-7, -4, 0)), (-21, (-9, -5, -2)), (-26, (-10, -7, -2)), (-24, (-9, -5, 0)), (-16, (-9, -4, 0))
    la7, solm, sib, do7 = (-24, (-8, -5, -2)), (-26, (-11, -7, -2)), (-23, (-11, -7, -4)), (-21, (-11, -5, -2))
    danse = [[(-7, 2), (-5, 1), (-4, 2), (-2, 1)], [(0, 3), (5, 2), (3, 1)], [(2, 2), (0, 1), (-2, 2), (2, 1)], [(0, 5), (0, 1)],
             [(0, 2), (-2, 1), (-4, 2), (0, 1)], [(-2, 2), (-4, 1), (-5, 2), (-9, 1)], [(-7, 2), (-4, 1), (-5, 2), (-8, 1)], [(-7, 6)],
             [(5, 2), (7, 1), (8, 2), (7, 1)], [(5, 1), (3, 1), (5, 1), (7, 3)], [(3, 2), (5, 1), (3, 2), (0, 1)], [(2, 3), (-2, 3)],
             [(0, 2), (5, 1), (5, 1), (3, 1), (5, 1)], [(7, 2), (5, 1), (3, 2), (-2, 1)], [(0, 2), (2, 1), (4, 2), (7, 1)], [(5, 6)]]
    sous = [(dm, dm), (dm, dm), (sol, sol), (lam, lam), (fa, fa), (do, do), (dm, la7), (dm, dm),
            (dm, dm), (do, do), (fa, fa), (sol, sol), (dm, dm), (do, do), (la7, la7), (dm, dm)]
    tierce = {5: 8, 7: 10, 8: 12, 3: 7, 0: 3, 2: 5, -2: 2, 4: 7}
    valse = [[(0, 1), (-1, 1), (0, 1), (5, 2), (0, 1)], [(8, 2), (7, 1), (5, 3)], [(1, 1), (0, 1), (1, 1), (10, 2), (8, 1)], [(7, 3), (4, 3)],
             [(5, 1), (4, 1), (5, 1), (8, 2), (5, 1)], [(1, 2), (5, 1), (10, 3)], [(12, 1), (10, 1), (7, 1), (4, 1), (7, 1), (0, 1)], [(5, 4), (None, 2)],
             [(3, 1), (5, 1), (3, 1), (12, 3)], [(10, 2), (8, 1), (7, 3)], [(3, 1), (5, 1), (3, 1), (13, 3)], [(12, 2), (10, 1), (8, 3)],
             [(5, 2), (8, 1), (13, 2), (12, 1)], [(12, 2), (10, 1), (8, 2), (3, 1)], [(7, 2), (8, 1), (10, 1), (7, 1), (4, 1)], [(5, 4), (None, 2)]]
    pompe = [dm, dm, solm, la7, dm, solm, la7, dm, fa, do7, do7, fa, sib, fa, la7, dm]
    m = Morceau(a, 60, 1, "cour", 1480)

    def ligne(ou, notes, t0, temps, qui, force, volume, pan, haut=0, lie=0.94, echo_=0.3):
        suite, t = [], t0
        for n, d in notes:
            if n is not None:
                suite.append(Note(t, d * temps, LA + n + haut, force))
            t += d * temps
        ou.jouer(qui, suite, volume, pan, echo_, lie, 0.005)

    def battre(ou, t0, k, fort):
        coups = "d.tt.t" if k % 4 != 3 else "d.tttt"
        ou.jouer("tambour", [Note(t0 + i * c, c, 60, (0.8 if i == 0 else 0.42) * fort, x) for i, x in enumerate(coups) if x != "."], 0.46, -0.05, 0.22, souple=0.004)
        ou.jouer("tambourin", [Note(t0 + i * c, c, 60, 0.45 * fort, "t") for i in (2, 5)], 0.14, 0.35, 0.22, souple=0.004)

    def orchestre(ou, t1, mesures, seconde_fois):
        for k in range(mesures):
            t0 = t1 + k * 6 * c
            for moitie in (0, 1):
                basse, accord = sous[k][moitie]
                ou.jouer("luth", [Note(t0 + moitie * 3 * c, c * 2.8, LA + basse, 0.62)], 0.74, -0.25, 0.22)
                ou.jouer("luth", [Note(t0 + (moitie * 3 + i) * c, c * 1.6, LA + accord[(i + moitie) % 3], 0.44) for i in (1, 2)], 0.62, -0.45, 0.22)
            battre(ou, t0, k, 1.0 if k >= 8 or seconde_fois else 0.72)
            if k < 8:
                ligne(ou, danse[k], t0, c, "flute_soprano" if seconde_fois else "flute_alto", 0.60, 0.80, 0.2, 12)
                ligne(ou, danse[k], t0, c, "trompette" if seconde_fois else "cistre", 0.5, 0.46 if seconde_fois else 0.6, -0.1)
            else:
                ligne(ou, danse[k], t0, c, "trompette", 0.62, 0.72, -0.05, echo_=0.38)
                ligne(ou, [(tierce.get(n, n), d) for n, d in danse[k]], t0, c, "flute_alto", 0.55, 0.52, 0.35, 0 if seconde_fois else 12)
                ligne(ou, [(n - 12, d) for n, d in danse[k]], t0, c, "saqueboute", 0.45, 0.34, -0.3)
            if seconde_fois:
                ou.jouer("harmonica", [Note(t0 + i * c, c * 0.45, LA + n + 12, 0.45) for i in (1, 2, 4, 5) for n in sous[k][i // 3][1]], 0.16, 0.3, 0.2)
                if k % 2:
                    ligne(ou, danse[k], t0, c, "glock", 0.4, 0.22, 0.5, 24)

    # 1. La vielle s'accorde, le héraut annonce.
    debut = 24 * c
    m.jouer("vielle", gonfler([Note(0, debut + 90 * c, LA + n, f) for n, f in ((-19, 0.5), (-12, 0.42))], 1.0, 1.0), 0.40, 0.0, 0.25, 1.0)
    for k in range(4):
        battre(m, k * 6 * c, k, 0.5 + 0.14 * k)
    for k, (haut, bas) in enumerate((([(-7, 1), (-7, 1), (-7, 1), (0, 3)], [(-14, 1), (-14, 1), (-14, 1), (-7, 3)]), ([(0, 1), (0, 1), (0, 1), (5, 3)], [(-7, 1), (-7, 1), (-7, 1), (0, 3)]))):
        ligne(m, haut, (2 + k) * 6 * c, c, "trompette", 0.66, 0.76, -0.15, echo_=0.42)
        ligne(m, bas, (2 + k) * 6 * c, c, "saqueboute", 0.55, 0.50, 0.15, echo_=0.42)
    # 2. La danse ; puis la dernière note, un demi-ton trop haut, et le disque qui ralentit.
    orchestre(m, debut, 15, False)
    ici = debut + 90 * c
    faux = Morceau(a, 60, 1, "cour", 7)
    faux.jouer("trompette", [Note(0, 1.7, LA + 6, 0.66)], 0.76, -0.05).jouer("flute_alto", [Note(0, 1.7, LA + 9, 0.6)], 0.52, 0.35)
    faux.jouer("vielle", [Note(0, 1.7, LA - 19, 0.5), Note(0, 1.7, LA - 12, 0.42)], 0.44).jouer("luth", [Note(0, 1.7, LA + n, 0.55) for n in (-19, -7, -4, 0)], 0.6, -0.3)
    faux.jouer("tambour", [Note(0, 1, 60, 0.9, "d")], 0.5)
    son = faux.rendre(0.6, pile=True)
    d = 2.1
    lu = np.arange(int(d * SR)) / SR
    lu = (lu - lu ** 2 / (2 * d)) * SR
    ralenti = np.stack([np.interp(lu, np.arange(len(son)), son[:, k]) for k in (0, 1)], axis=1) * np.linspace(1, 0.5, len(lu))[:, None]
    m.ajouter(ralenti, ici, 1.0, 0.15)
    ici += d
    m.jouer("clochettes", [Note(ici - 0.25, 0.3, 86, 0.6), Note(ici + 0.03, 1.4, 86, 0.6)], 0.42, 0.45, 0.4)
    m.ajouter(pigeon(301), ici + 0.75, 0.16, 0.25)
    ici += 1.95
    m.jouer("bois", [Note(ici + k * v, 0.1, 60, 0.5, "t") for k in range(3)], 0.16, 0.3, 0.2)
    ici += 3 * v
    # 3. La valse : l'accordéon prend la place, la flûte lui répond dans les tenues.
    for k in range(16):
        t0 = ici + k * 6 * v
        basse, accord = pompe[k]
        for moitie in (0, 1):
            b = basse if moitie == 0 else (basse + 7 if basse < -22 else basse - 5)
            m.jouer("contrebasse_pizz", [Note(t0 + moitie * 3 * v, v * 2.2, LA + b, 0.62)], 0.72, -0.1, 0.15)
            m.jouer("harmonica", [Note(t0 + (moitie * 3 + i) * v, v * 0.42, LA + n + 12, 0.42) for i in (1, 2) for n in accord], 0.17, -0.35, 0.2)
            m.jouer("petit_tambour", [Note(t0 + (moitie * 3 + i) * v, v, 60, 0.3, "k") for i in (1, 2)], 0.10, 0.4, 0.2)
        ligne(m, valse[k], t0, v, "harmonica", 0.62, 0.62, 0.12)
        if k >= 8:
            ligne(m, valse[k], t0, v, "glock", 0.4, 0.22, 0.5, 12)
        if k % 2 == 1 and k < 15:
            ligne(m, [(n + 12, 1) for n in pompe[k][1]], t0 + 3 * v, v, "flute_alto", 0.46, 0.44, -0.35, 12)
    ici += 96 * v
    # 4. On se regarde, on compte, on s'accorde : la vielle revient, le tambour roule.
    for k, (basse, accord) in enumerate((sib, la7, sib, la7)):
        t0 = ici + k * 6 * c
        m.jouer("contrebasse_pizz", [Note(t0, c * 5, LA + basse, 0.6)], 0.72, -0.1, 0.18)
        m.jouer("luth", [Note(t0 + i * c, c * 1.8, LA + accord[i % 3] + (12 if i > 2 else 0), 0.44) for i in range(6)], 0.62, -0.3, 0.25)
        if k == 3:
            m.jouer("tambour", [Note(t0 + i * c / 2, c / 2, 60, 0.18 + 0.05 * i, "t") for i in range(12)], 0.44, 0.0, 0.2)
        ligne(m, [(1, 3), (-2, 3)] if k % 2 == 0 else [(-2, 2), (0, 1), (4, 3)], t0, c, "flute_alto", 0.5, 0.52, 0.3, 12)
    ici += 24 * c
    # 5. Tout le monde ensemble, et le héraut a le dernier mot.
    orchestre(m, ici, 16, True)
    m.jouer("vielle", [Note(ici, 106 * c, LA + n, f) for n, f in ((-19, 0.5), (-12, 0.42))], 0.36, 0.0, 0.25, 1.0)
    ici += 96 * c
    ligne(m, [(0, 1), (0, 1), (0, 1), (5, 5)], ici, c, "trompette", 0.66, 0.76, -0.15, echo_=0.42)
    ligne(m, [(-7, 1), (-7, 1), (-7, 1), (0, 5)], ici, c, "saqueboute", 0.6, 0.52, 0.15, echo_=0.42)
    m.jouer("glock", [Note(ici + 3 * c, 1.6, LA + 17, 0.5)], 0.32, 0.5, 0.4)
    battre(m, ici, 3, 0.9)
    m.jouer("tambour", [Note(ici + 6 * c, 1, 60, 0.7, "d")], 0.46, 0.0, 0.3)
    return finir(m.rendre(3.0), -16.5, boucle=ici + 10 * c)


def pigeon(graine):
    """Un pigeon qui a un avis."""
    r = np.random.default_rng(graine)
    bouts = []
    for _ in range(int(r.integers(2, 4))):
        d = r.uniform(0.25, 0.45)
        t = np.arange(int(d * SR)) / SR
        phase = 2 * np.pi * np.cumsum(r.uniform(380, 460) * (1 - 0.15 * t / d)) / SR
        bouts += [(np.sin(phase) + 0.3 * np.sin(2 * phase)) * (0.6 + 0.4 * np.sin(2 * np.pi * 28 * t)) * np.sin(np.pi * t / d), np.zeros(int(0.08 * SR))]
    y = np.concatenate(bouts)
    return np.stack([y * 1.1, y * 0.7], axis=1)


# --- Pour danser et pour veiller chez les amis ------------------------------------------------------------

def branle(a):
    """Un branle pour les soirées : on se tient par le petit doigt et on se trompe de pied."""
    m = Morceau(a, 126, 4, "salle", 33)
    va = "g8 a b g a4 d | g8 a b c' d'2 | c'8 b a c' b4 g | a8 g f a g2 | g8 a b g a4 d | g8 a b c' d'2 | e'8 d' c' b a4 f | g2 g2 |"
    vb = "d'4 d'8 e' d'4 b | c'4 c'8 d' c'4 a | b4 b8 c' b a g4 | a4 a8 b a2 | d'4 d'8 e' d'4 b | c'4 c'8 d' c'4 a | b8 c' d' b a g f4 | g2 g2 |"
    ga = grille("G Dm | G . | C G | F G | G Dm | G . | C F | G . |")
    gb = grille("G . | C F | G . | Dm . | G . | F . | G F | G . |")
    ou, L_ = 8.0, 32.0
    ordre = [(va, ga), (vb, gb), (va, ga), (vb, gb), (va, ga)]
    m.jouer("tambour", frapper("D.t.D.tt", 2, 0.5, 0.45), 0.34, 0.0, 0.2)
    m.jouer("mains", frapper("..d...d.", 2, 0.5, 0.4), 0.13, 0.3, 0.25)
    for k, (v, g) in enumerate(ordre):
        chant = decaler(lire(v, 5, force=0.56), ou + k * L_)
        qui = ["vielle", "flute_alto", "hautbois", "vielle", "flute_soprano"][k]
        m.jouer(qui, chant, {"vielle": 0.84, "flute_alto": 0.80, "hautbois": 0.62, "flute_soprano": 0.62}[qui], 0.15, 0.28, 0.84, haut=-12 if qui == "vielle" else 0)
        if k >= 2:
            m.jouer("clarinette", forcer(degre(chant, -5), 0.8), 0.42, -0.25, 0.28, 0.84)
        if k == 4:
            m.jouer("vielle", forcer(chant, 0.8), 0.52, -0.1, 0.28, 0.84, haut=-12)
        m.jouer("luth", decaler(broder(g, "0 2+3^ 1 2+3^", 43, 1.0, 0.5, 0.7), ou + k * L_), 0.58, -0.36, 0.22)
        m.jouer("contrebasse_pizz", decaler(broder(g, "0 r 1 r", 36, 1.0, 0.52, 0.8), ou + k * L_), 0.58, 0.0, 0.15)
    m.jouer("tambour", decaler(frapper("D.t.D.tt", 40, 0.5, 0.5), ou), 0.34, 0.0, 0.2)
    m.jouer("mains", decaler(frapper("..d...d.", 40, 0.5, 0.46), ou), 0.13, 0.3, 0.25)
    m.jouer("tambourin", decaler(frapper("d.ttd.tt", 24, 0.5, 0.4), ou + 2 * L_), 0.11, 0.45, 0.22)
    fin = ou + 5 * L_
    for qui, haut, volume in (("flute_soprano", 0, 0.6), ("vielle", -12, 0.7)):
        m.jouer(qui, decaler(lire("e'8 d' c' b a4 f | g4^ g^ g2 |", 5, force=0.6), fin), volume, 0.1, 0.3, 0.84, haut=haut)
    m.jouer("contrebasse_pizz", decaler(lire("c2 f | g4 d g2 |", 2, force=0.55), fin), 0.6, 0.0, 0.15)
    m.jouer("tambour", decaler(frapper("D.t.D.tt|D.D.D...", 1, 0.5, 0.55), fin), 0.36, 0.0, 0.2)
    return finir(m.rendre(2.5), -20.0)


def veillee(a):
    """La veillée : le luth au coin du feu, pour qu'on s'entende parler."""
    m = Morceau(a, 72, 4, "salle", 34)
    g = grille("Dm . | F C | G . | Am . | F . | C . | Dm Am | Dm . |")
    h = grille("F . | C . | Dm . | Am . | F . | G . | Am . | Dm . |")
    v = "a4. b8 a4 f | a4. g8 e2 | d4 g b4. a8 | a1 | c'4. b8 a4 c' | g4. f8 e4 g | f4 d e c | d1 |"
    w = "c'4 a f a | g4 e c e | f4 g a f | e1 | a4 c' f' c' | b4 d' g'4. f'8 | e'4 c' a e | d1 |"
    controler("veillee", lire(v), g)
    controler("veillee, second air", lire(w), h)
    ou, L_ = 4.0, 32.0
    m.jouer("luth", broder(grille("Dm . |"), "0 2 3 4 3 2 3 4", 38, 0.5, 0.42, 2.0), 0.70, -0.25, 0.26)
    for k, (vv, x) in enumerate([(v, g), (w, h), (v, g)]):
        m.jouer("luth", decaler(broder(x, "0 2 3 4 3 2 3 4" if k != 1 else "0 3 2 4 3 5 4 2", 38, 0.5, 0.44, 2.0), ou + k * L_), 0.68, -0.25, 0.26)
        m.jouer(["cistre", "flute_tenor", "viole"][k], decaler(lire(vv, 4 if k != 0 else 5, force=0.48), ou + k * L_), [0.66, 0.76, 0.66][k], 0.25, 0.32, 0.98)
    m.jouer("flute_tenor", decaler(lire(v, 5, force=0.36), ou + 2 * L_), 0.46, 0.38, 0.4)
    m.jouer("violoncelle", decaler([Note(t, d * 1.02, x.grave(36), 0.34) for t, d, x in h + [(t + 32, d, x) for t, d, x in g]], ou + L_), 0.36, 0.0, 0.32, 1.0)
    fin = ou + 3 * L_
    m.jouer("luth", [Note(fin + 0.08 * k, 5, n, 0.42) for k, n in enumerate((38, 45, 50, 57, 62, 65))], 0.66, -0.25, 0.3)
    m.jouer("cistre", decaler(lire("r4 a8 f d2 |", 5, force=0.36), fin), 0.6, 0.25, 0.36)
    m.allure(fin - 4, 72)
    m.allure(fin + 3, 50)
    return finir(m.rendre(3.5), -21.0)


# --- Les petites phrases ----------------------------------------------------------------------------------

# Réussite, trouvaille, quête, raté : chacune a plusieurs tours, pour qu'on ne les entende pas venir. Tout est dans le ton des airs.
PHRASES = {
    "jingle_bon": [("harpe", "e'16 a'8. r4 |", 0.9), ("psalterion", "d'16 a'8. r4 |", 0.8), ("harpe", "g'16 c''8. r4 |", 0.9), ("glock", "a16 e'8. r4 |", 0.6)],
    "jingle_objet": [("psalterion", "a16 d' f' a'4 r16 |", 0.8), ("harpe", "c'16 e' g' c''4 r16 |", 0.9), ("psalterion", "g16 c' e' g'4 r16 |", 0.8), ("harpe", "d'16 g' b' d''4 r16 |", 0.9)],
    "jingle_quete": [("flute_soprano", "d'8 e' f'16 a'8. | d''2 |", 0.62), ("trompette", "d8 d16 d a4 | d'2 |", 0.70), ("flute_alto", "f'8 e' d'16 c'8. | d'2 |", 0.72), ("flute_soprano", "b'8 a' g'16 e'8. | f'2 |", 0.60)],
    "jingle_faux": [("basson", "f8^ e^ d-4 |", 0.8), ("clarinette", "a8^ g#^ d4 |", 0.8), ("basson", "b-8^ a^ e-4 |", 0.8)],
}
SOUS_LA_PHRASE = {"jingle_quete": ["Dm", "D5", "G", "F"], "jingle_objet": ["Dm", "C", "C", "G"]}


def phrase(a, nom, k):
    qui, texte, volume = PHRASES[nom][k]
    vite = {"jingle_bon": 100, "jingle_objet": 112, "jingle_quete": 126, "jingle_faux": 116}[nom]
    m = Morceau(a, vite, 2, "cour", 60 + k)
    grave = {"basson": 3, "clarinette": 4, "trompette": 4}.get(qui, 5)
    m.jouer(qui, lire(texte, grave, 2, 0.62), volume, 0.1, 0.42, 0.9)
    if nom in ("jingle_bon", "jingle_objet"):
        m.jouer("glock" if qui != "glock" else "psalterion", lire(texte, 5, 2, 0.34), 0.30, 0.4, 0.5, 0.9, haut=12)
    if nom in SOUS_LA_PHRASE:
        pile = grille(SOUS_LA_PHRASE[nom][k], 2)[0][2].pile(48, 7)
        ou = 2.0 if nom == "jingle_quete" else 0.75
        m.jouer("harpe", [Note(ou + 0.05 * i, 2, h, 0.42) for i, h in enumerate(pile)], 0.62, -0.25, 0.42)
        if nom == "jingle_quete":
            m.jouer("tambour", [Note(0, 1, 60, 0.4, "d"), Note(1.5, 0.5, 60, 0.3, "t"), Note(2, 1, 60, 0.6, "d")], 0.32, 0.0, 0.3)
            m.jouer("luth", [Note(0, 1, pile[0], 0.5), Note(1, 1, pile[0] + 7, 0.45)], 0.5, -0.3, 0.3)
    return finir(m.rendre(1.8), {"jingle_bon": -15.5, "jingle_objet": -17.5, "jingle_quete": -17.0, "jingle_faux": -14.5}[nom], fondu=0.5)


# --- La table des matières -------------------------------------------------------------------------------

AIRS = {
    "promenade": promenade, "estampie": estampie, "marche": marche, "toits": toits, "tram": tram,
    "doree": doree, "retour": retour, "nuit": nuit, "guet": guet, "pluie": pluie, "loire": loire, "levee": levee,
    "hauteurs": hauteurs, "cour": cour, "chapelle": chapelle, "tenture": tenture, "comptoir": comptoir, "cabinet": cabinet,
    "piste": piste, "rixe": rixe, "poursuite": poursuite, "branle": branle, "veillee": veillee, "cinematique": cinematique,
    "souvenir": souvenir, "titre": titre, **airs_orgue.AIRS, **airs_tram.AIRS, **airs_pont.AIRS,
}
for _nom in PHRASES:
    for _k in range(len(PHRASES[_nom])):
        AIRS[_nom + ("_%d" % _k if _k else "")] = (lambda a, n=_nom, k=_k: phrase(a, n, k))

