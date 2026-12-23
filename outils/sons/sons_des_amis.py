"""Les sons des soirées chez les amis du roi (v42) : bruits de maison, sonnettes, et « La Valse du palier », la valse à
laquelle il manque la troisième note. Tout est fabriqué par synthèse, comme le reste (fabriquer_sons.py, qui l'appelle).

    python3 outils/sons/fabriquer_sons.py sons musique_amis ding sonnette_tuba      (seulement ces sons-là)
    python3 outils/sons/sons_des_amis.py                                            (la partition du jeu : donnees/valse.json)
"""
import json
import os

import numpy as np

import fabriquer_sons as f
from fabriquer_sons import (SR, accordeon, ajouter, caisse, cloche, cuivre, enveloppe, flute, grosse, note_hz, partiels,
                            passe_bas, passe_haut, piano_e, poser, roucoulement, t_, tambour)

DEUX_PI = 2 * np.pi


# --- Instruments ----------------------------------------------------------------------------

_pinces = {}


def pince(freq, duree, force=1.0, clarte=0.5, graine=0):
    """Une corde pincée, comme « corde », mais période par période : vingt fois plus vite."""
    cle = (round(freq, 2), round(duree, 3), clarte, graine % 5)
    if cle not in _pinces:
        n, p = int(duree * SR), max(2, int(SR / freq))
        buf = np.random.default_rng(graine % 5).uniform(-1, 1, p)
        k = 0.5 + 0.49 * clarte
        tours = []
        for _ in range(n // p + 1):
            tours.append(buf)
            buf = (k * buf + (1 - k) * np.roll(buf, -1)) * 0.996
        _pinces[cle] = np.concatenate(tours)[:n] * enveloppe(n, 0.001, 9, 0, 0.04)
    return _pinces[cle] * force


def tuba(freq, duree, force=1.0, douceur=0.0):
    """Marcelle. Plus on souffle doucement, plus elle est ronde."""
    t = t_(duree)
    e = enveloppe(len(t), 0.04 + 0.09 * douceur, 5, 0.82, 0.07 + 0.25 * douceur)
    hauteur = freq * (1 - 0.02 * np.exp(-t * 40)) * (1 + 0.0035 * np.sin(DEUX_PI * 5.1 * t) * np.clip((t - 0.25) * 4, 0, 1))
    ph = DEUX_PI * np.cumsum(hauteur) / SR
    s = np.zeros_like(t)
    for h in range(1, 14):
        if h * freq > 3600:
            break
        s += np.sin(h * ph + 0.2 * h) * e ** (0.8 + 0.3 * h) / (1 + (h * freq / (640 - 330 * douceur)) ** 2)
    souffle = passe_bas(np.random.default_rng(7).normal(0, 1, len(t)), 900) * 0.025 * e
    return (s + souffle) * force * 0.62


def triangle(freq=None, duree=2.6):
    """Un petit triangle d'école. Sa note de base est un fa : la troisième de la valse."""
    freq = freq or note_hz(20)
    t = t_(duree)
    s = np.zeros_like(t)
    for r, a, d in ((1.0, 1.0, 1.9), (1.0035, 0.5, 2.2), (2.0, 0.30, 2.6), (2.76, 0.42, 3.4), (4.07, 0.26, 5.0), (5.4, 0.15, 7.0), (6.8, 0.08, 9.0)):
        if freq * r < SR * 0.47:
            s += a * np.sin(DEUX_PI * freq * r * t + r) * np.exp(-t * d)
    coup = passe_haut(np.random.default_rng(12).normal(0, 1, len(t)), 5000) * np.exp(-t * 260) * 0.25
    return (s + coup) * enveloppe(len(t), 0.0015, 30, 0.0, 0.3)


def voix_fredonnee(notes, temps, force=1.0):
    """Quelqu'un chante, bouche presque fermée. Notes : (demi-tons, temps)."""
    total = sum(d for _, d in notes) * temps + 0.6
    s = np.zeros(int(total * SR))
    ici = 0.0
    for n, d in notes:
        if n is not None:
            dur = d * temps + 0.05
            t = t_(dur)
            e = enveloppe(len(t), 0.09, 6, 0.85, 0.12)
            fr = note_hz(n) * (1 - 0.025 * np.exp(-t * 16)) * (1 + 0.007 * np.sin(DEUX_PI * 5.0 * t + n) * np.clip(t * 2.5 - 0.3, 0, 1))
            ph = DEUX_PI * np.cumsum(fr) / SR
            v = np.zeros_like(t)
            for h in range(1, 22):
                fh = note_hz(n) * h
                if fh > 5000:
                    break
                forme = np.exp(-((fh - 420) / 190) ** 2) + 0.42 * np.exp(-((fh - 900) / 240) ** 2) + 0.10 * np.exp(-((fh - 2500) / 420) ** 2) + 0.02 / h
                v += np.sin(h * ph + h * h * 0.4) * forme
            ajouter(s, v * e * force, ici)
        ici += d * temps
    air = passe_bas(np.random.default_rng(33).normal(0, 1, len(s)), 2200) * 0.006
    return s + air * (np.abs(s) > 1e-4)


# --- La Valse du palier --------------------------------------------------------------------------

# Hauteurs en demi-tons depuis le la 440, durées en temps. Accords : la basse, puis trois notes.
FA, DO7, SIB, REM = (-28, (-12, -9, -4)), (-21, (-11, -9, -5)), (-23, (-11, -7, -4)), (-19, (-12, -7, -4))
SOLM, LA7, FA7, FA_DO, MIB = (-26, (-11, -7, -2)), (-24, (-8, -5, -2)), (-28, (-12, -6, -4)), (-21, (-12, -9, -4)), (-18, (-11, -6, -2))
_ = None

THEME = [[(3, 1), (0, 1), (_, 1)], [(3, 1), (0, 1), (_, 1)], [(5, 2), (3, 1)], [(1, 2), (-2, 1)], [(1, 1), (-2, 1), (_, 1)], [(1, 1), (-2, 1), (_, 1)], [(0, 1), (1, 1), (2, 1)], [(3, 3)],
         [(3, 1), (0, 1), (_, 1)], [(3, 1), (0, 1), (_, 1)], [(5, 1), (6, 1), (5, 1)], [(8, 3)], [(3, 2), (5, 1)], [(1, 2), (-2, 1)], [(-4, 3)], [(-4, 2), (_, 1)]]
MILIEU = [[(5, 1), (7, 1), (8, 1)], [(12, 3)], [(10, 1), (8, 1), (5, 1)], [(7, 3)], [(4, 1), (7, 1), (10, 1)], [(13, 2), (12, 1)], [(8, 2), (7, 1)], [(5, 1), (3, 1), (1, 1)]]
FIN = [[(3, 1), (0, 1), (_, 1)], [(3, 1), (0, 1), (_, 1)], [(5, 2), (3, 1)], [(1, 1), (5, 1), (10, 1)], [(8, 2), (3, 1)], [(7, 1), (5, 1), (7, 1)], [(8, 3)], [(-4, 1), (_, 2)]]
PONT = [[(8, 1), (5, 1), (1, 1)], [(10, 2), (8, 1)], [(8, 1), (5, 1), (1, 1)], [(3, 3)], [(5, 1), (3, 1), (1, 1)], [(5, 2), (3, 1)], [(0, 1), (1, 1), (3, 1)], [(-4, 2), (3, 1)],
        [(8, 1), (5, 1), (1, 1)], [(10, 2), (13, 1)], [(12, 2), (8, 1)], [(10, 3)], [(8, 1), (7, 1), (5, 1)], [(3, 2), (0, 1)], [(1, 1), (0, 1), (-2, 1)], [(3, 3)]]
SOUS_THEME = [FA, FA, SIB, DO7, DO7, DO7, FA, FA, FA, FA7, SIB, SIB, FA_DO, DO7, FA, FA]
SOUS_MILIEU = [REM, REM, SOLM, LA7, LA7, LA7, REM, DO7]
SOUS_FIN = [FA, FA, SIB, SOLM, FA_DO, DO7, FA, FA]
SOUS_PONT = [SIB, MIB, SIB, FA, SOLM, DO7, FA, FA7, SIB, MIB, SIB, DO7, REM, FA, SOLM, DO7]

# Le jeu : à quel temps le triangle doit tinter, et sur quelle note (demi-tons au-dessus de son fa).
TEMPS_DU_JEU = 0.42
DINGS = [(0, 2, 0), (1, 2, 0), (3, 2, -1), (4, 2, -1), (5, 2, -1), (7, 0, 7),
         (8, 2, 0), (9, 2, 0), (11, 0, 0), (12, 0, 4), (13, 2, -1), (14, 0, 0), (15, 2, 0),
         (16, 0, 9), (17, 0, 4), (17, 2, 9), (18, 0, 5), (19, 0, -1), (19, 2, 4), (20, 0, 4), (20, 1, 4), (20, 2, -1), (21, 0, 4), (22, 0, 9), (23, 0, 7), (23, 1, 5), (23, 2, 2),
         (24, 2, 0), (25, 2, 0), (26, 0, 5), (27, 0, 5), (27, 1, 9), (27, 2, 2), (28, 0, 0), (29, 0, -1), (29, 1, 2), (29, 2, 5), (30, 0, 4), (31, 0, 0), (31, 2, 12)]


def _ligne(piste, notes, t0, temps, instrument, force, pan, haut=0, lie=0.92, r=None):
    for n, d in notes:
        if n is not None:
            decale = r.uniform(-0.006, 0.006) if r else 0.0
            poser(piste, instrument(note_hz(n + haut), d * temps * lie, force * (r.uniform(0.92, 1.05) if r else 1.0)), max(0.0, t0 + decale), pan)
        t0 += d * temps


def _pompe(piste, accord, t0, v, m, force, instrument, muet=False):
    """La basse sur un, l'accord sur deux et trois ; quand la troisième note manque, l'accord se tait aussi."""
    basse, notes = accord
    poser(piste, pince(note_hz(basse), v * 2.4, 0.62 * force, 0.32, graine=m), t0, -0.12)
    for k in ((1,) if muet else (1, 2)):
        for i, n in enumerate(notes):
            poser(piste, instrument(note_hz(n), v * 0.8, 0.13 * force), t0 + k * v, -0.35 + 0.16 * i)


def valse_du_palier():
    """La version du concert : Marcelle mène, l'immeuble la rejoint petit à petit. Le triangle, c'est le joueur."""
    v = TEMPS_DU_JEU
    chant, sous = THEME + MILIEU + FIN, SOUS_THEME + SOUS_MILIEU + SOUS_FIN
    piste = np.zeros((int((len(chant) * 3 * v + 3.0) * SR), 2))
    r = np.random.default_rng(4242)
    guitare = lambda fr, d, a: pince(fr, d, a * 2.0, 0.6, graine=3)
    for m, mesure in enumerate(chant):
        t0 = m * 3 * v
        creux = mesure[-1][0] is None
        derniere = m == len(chant) - 1
        if derniere:                                   # tout le monde ensemble, sec, puis le silence pour le triangle
            for n in (-28, -16, -12, -9, -4, 3, 8):
                poser(piste, pince(note_hz(n), 0.5, 0.12, 0.5, graine=n + 40), t0, n / 60.0)
            poser(piste, tuba(note_hz(-28), 0.30, 0.6), t0, 0.0)
            poser(piste, accordeon(note_hz(-4), 0.22, 0.12), t0, 0.3)
            poser(piste, tambour(74, 0.25, 2), t0, 0.0)
            continue
        _ligne(piste, mesure, t0, v, tuba, 0.50, 0.02, -12, 0.90, r)
        _pompe(piste, sous[m], t0, v, m, 0.75 if m < 8 else 0.95, guitare, creux)
        if m >= 8:                                     # Madame Edith, au plafond, avec le manche
            poser(piste, tambour(70, 0.16 if m < 24 else 0.26, m), t0, -0.3)
        if 16 <= m < 24:                               # Igor fredonne, une tierce au-dessus
            for (n, d), depart in zip(mesure, np.cumsum([0] + [d for _n, d in mesure[:-1]])):
                if n is not None:
                    poser(piste, voix_fredonnee([(n - 12 + 3 if (n + 3) % 12 in (5, 8, 10, 1, 3, 0) else n - 12 + 4, d)], v, 0.16), t0 + depart * v, 0.45)
        if m >= 24:
            _ligne(piste, mesure, t0, v, accordeon, 0.20, 0.35, 0, 0.88, r)
            for k in ((1,) if creux else (1, 2)):
                poser(piste, passe_haut(caisse(0.06, 0.07, graine=m * 3 + k, coupure=8000), 1500), t0 + k * v, 0.5)
        if 28 <= m:
            _ligne(piste, mesure, t0, v, flute, 0.14, -0.4, 12, 0.9, r)
    return np.tanh(piste / np.max(np.abs(piste)) * 2.2)


def musique_amis():
    """Chez les amis du roi : la même valse, un jour où personne n'est pressé. Deux minutes, et trois façons de la jouer."""
    v = 0.50
    r = np.random.default_rng(77)
    parties = [(THEME, SOUS_THEME, "piano"), (MILIEU, SOUS_MILIEU, "flute"), (FIN, SOUS_FIN, "piano"), (PONT, SOUS_PONT, "chant"),
               (THEME, SOUS_THEME, "boite"), (MILIEU, SOUS_MILIEU, "accordeon"), (FIN, SOUS_FIN, "tous")]
    n = sum(len(p[0]) for p in parties)
    piste = np.zeros((int((n * 3 * v + 4) * SR), 2))
    doux = lambda fr, d, a: piano_e(fr, d * 2.4, a * 0.9)
    m = 0
    for chant, sous, facon in parties:
        for i, mesure in enumerate(chant):
            t0 = m * 3 * v
            creux = mesure[-1][0] is None
            _pompe(piste, sous[i], t0, v, m, 0.70, doux, creux and facon != "tous")
            if facon == "piano":
                _ligne(piste, mesure, t0, v, piano_e, 0.42, 0.10, 0, 1.6, r)
            elif facon == "flute":
                _ligne(piste, mesure, t0, v, flute, 0.24, 0.25, 0, 0.96, r)
                if i % 2 == 1:
                    _ligne(piste, [(x + 12, 1) for x in sous[i][1]], t0, v, piano_e, 0.12, -0.4, 0, 1.8, r)
            elif facon == "chant":
                _ligne(piste, mesure, t0, v, lambda fr, d, a: pince(fr, d + 0.7, a, 0.66, graine=2), 0.40, -0.15, 0, 1.0, r)
                if i >= 8:
                    _ligne(piste, mesure, t0, v, flute, 0.13, 0.35, 0, 0.95, r)
            elif facon == "boite":
                _ligne(piste, mesure, t0, v, cloche, 0.17, 0.3, 12, 1.9, r)
                _ligne(piste, mesure, t0, v, piano_e, 0.16, 0.0, 0, 1.4, r)
            elif facon == "accordeon":
                _ligne(piste, mesure, t0, v, accordeon, 0.17, 0.2, 0, 0.94, r)
            else:
                _ligne(piste, mesure, t0, v, piano_e, 0.32, 0.1, 0, 1.5, r)
                _ligne(piste, mesure, t0, v, flute, 0.15, 0.35, 0, 0.95, r)
                if i in (0, 1):                        # la troisième note, enfin : tout bas, au tuba
                    poser(piste, tuba(note_hz(-16), v * 1.6, 0.20, 0.8), t0 + 2 * v, -0.2)
            m += 1
    # La fin déborde sur le début, puis un écho qui tourne : la boucle ne s'entend pas.
    long = int(m * 3 * v * SR)
    reste = piste[long:].copy()
    piste = piste[:long]
    piste[: len(reste)] += reste
    for retard, force in ((0.083, 0.22), (0.171, 0.15), (0.290, 0.10)):
        piste += np.roll(piste[:, ::-1], int(retard * SR), axis=0) * force
    return piste


# --- Bruits de maison ----------------------------------------------------------------------------------

def _silence(duree):
    return np.zeros(int(duree * SR))


def _souffle(duree, bas, haut, graine):
    return passe_haut(passe_bas(np.random.default_rng(graine).normal(0, 1, int(duree * SR)), haut), bas)


def _bois(freq, force=1.0, graine=0, sec=30.0):
    """Un coup sur du bois."""
    s = partiels([freq, freq * 2.27, freq * 3.9], 0.35, sec, graine) * 0.8
    ajouter(s, grosse(freq * 0.55, 0.16, 0.7), 0.0)
    ajouter(s, caisse(0.02, 0.4, graine + 1, 3000), 0.0)
    return s * force


def casque():
    """Le casque du roi contre la poutre : la cabine sonne comme une église."""
    s = _silence(3.4)
    ajouter(s, _bois(140, 0.9, 3), 0.0)
    ajouter(s, partiels([262, 415, 611, 842, 1190, 1702], 3.2, 1.7, 21) * 0.8, 0.01)
    return s


def choc():
    s = _silence(0.8)
    ajouter(s, _bois(88, 1.0, 31, 16), 0.0)
    ajouter(s, _souffle(0.35, 200, 1200, 32) * enveloppe(int(0.35 * SR), 0.004, 0.09) * 0.4, 0.02)
    return s


def crou(graine=310):
    return passe_bas(roucoulement(graine), 2600)


def crou3():
    piste = np.zeros((int(3.0 * SR), 2))
    for k, (quand, cote) in enumerate(((0.0, -0.7), (0.42, 0.5), (0.95, 0.0), (1.35, 0.8), (1.5, -0.3))):
        poser(piste, crou(320 + k) * (1.0 if k < 3 else 0.5), quand, cote)
    return piste


def balai():
    s = _silence(1.8)
    for k, quand in enumerate((0.02, 0.45, 0.88)):
        ajouter(s, _bois(196, 0.9 + 0.1 * k, 40 + k, 24), quand)
    return s


def _grelot_electrique(freq, duree, tremble, graine, rouille=0.0):
    """Une sonnette de palier : un marteau qui tape très vite sur un timbre."""
    r = np.random.default_rng(graine)
    s = _silence(duree + 1.0)
    quand = 0.0
    while quand < duree:
        ecart = 1.0 / tremble * (1.0 + rouille * r.uniform(-0.5, 1.3))
        ajouter(s, partiels([freq * (1 + 0.02 * rouille * r.normal()), freq * 2.41, freq * 3.77], 0.5, 9, graine) * r.uniform(1.0 - 0.6 * rouille, 1.0) * 0.3, quand)
        quand += ecart
    return s


def double():
    piste = np.zeros((int(2.0 * SR), 2))
    poser(piste, _grelot_electrique(1180, 0.8, 24, 51), 0.0, -0.4)
    return piste


def verte():
    """La sonnette verte : onze ans de silence, et elle sonne faux."""
    s = _silence(2.8)
    ajouter(s, _grelot_electrique(907, 0.35, 13, 52, 1.0) * 0.7, 0.0)
    ajouter(s, _grelot_electrique(948, 1.0, 19, 53, 0.7), 0.55)
    return s


def brosse():
    s = _silence(2.4)
    for k in range(5):
        d = 0.34
        n = int(d * SR)
        ajouter(s, _souffle(d, 900, 6000 if k % 2 else 4600, 60 + k) * np.sin(np.pi * np.arange(n) / n) ** 1.5 * 0.7, 0.05 + k * 0.42)
    return s


def trappe():
    s = _silence(1.3)
    t = t_(0.55)
    grince = np.sign(np.sin(DEUX_PI * np.cumsum(210 + 90 * np.sin(DEUX_PI * 2.7 * t) + 40 * np.sin(DEUX_PI * 9 * t)) / SR)) * 0.10 * np.sin(np.pi * t / 0.55)
    ajouter(s, passe_bas(grince, 1800), 0.0)
    ajouter(s, _bois(104, 1.0, 70, 14), 0.62)
    return s


def argenterie():
    """Une manche pleine de petites cuillères, qui se vide."""
    r = np.random.default_rng(71)
    s = _silence(1.9)
    for k in range(13):
        ajouter(s, partiels([r.uniform(1900, 3900), r.uniform(4200, 6400), r.uniform(6500, 9000)], 0.5, 13, 72 + k) * r.uniform(0.35, 1.0) * 0.5, 0.02 + 1.15 * (k / 13.0) ** 0.7)
    return s


def pain():
    s = _silence(0.7)
    ajouter(s, _bois(170, 0.35, 74, 34), 0.02)
    for k in range(7):
        ajouter(s, caisse(0.012, 0.16, 75 + k, 7000), 0.03 + 0.021 * k)
    return s


def chanson_a_l_accordeon():
    """Huit mesures à boire. Trois touches manquent : à leur place, on n'entend que le bois."""
    v = 0.30
    muettes = (5, 8, -2)
    chant = [(-2, 1), (0, 1), (2, 1), (3, 2), (2, 1), (0, 1), (2, 1), (3, 1), (5, 3), (7, 1), (5, 1), (3, 1), (2, 2), (3, 1), (5, 1), (3, 1), (2, 1), (0, 3),
             (-2, 1), (0, 1), (2, 1), (3, 2), (5, 1), (7, 1), (8, 1), (7, 1), (5, 3), (3, 1), (2, 1), (3, 1), (5, 1), (2, 2), (-2, 6)]
    basses = [-26, -21, -14, -19, -21, -14, -26, -14, -26, -21, -14, -19, -21, -14, -26, -26]
    total = sum(d for _n, d in chant) * v
    piste = np.zeros((int((total + 1.2) * SR), 2))
    ici = 0.0
    for k, (n, d) in enumerate(chant):
        if n in muettes and d < 3:
            poser(piste, _bois(420, 0.16, 80 + k, 60), ici, 0.1)
        else:
            poser(piste, accordeon(note_hz(n), d * v * 0.93, 0.42), ici, 0.1)
            poser(piste, accordeon(note_hz(n - 12), d * v * 0.93, 0.14), ici, 0.1)
        ici += d * v
    for m in range(int(total / (3 * v))):
        b = basses[m % len(basses)]
        poser(piste, accordeon(note_hz(b), v * 0.8, 0.30), m * 3 * v, -0.25)
        for k in (1, 2):
            for n in (b + 12, b + 16, b + 19):
                poser(piste, accordeon(note_hz(n), v * 0.35, 0.09), (m * 3 + k) * v, -0.25)
    n = len(piste)
    piste *= np.clip((n - np.arange(n)) / (0.9 * SR), 0, 1)[:, None]
    return piste


def rideau():
    """Les anneaux lâchent un par un, et le velours tombe d'un bloc."""
    s = _silence(2.0)
    for k in range(9):
        ajouter(s, partiels([2100 + 170 * k, 3900 + 90 * k], 0.25, 24, 90 + k) * 0.30, 0.03 + 0.055 * k)
    n = int(0.75 * SR)
    ajouter(s, _souffle(0.75, 120, 1500, 99) * np.sin(np.pi * np.arange(n) / n) * 0.8, 0.30)
    ajouter(s, grosse(58, 0.4, 0.8), 0.92)
    ajouter(s, _souffle(0.5, 150, 900, 98) * enveloppe(int(0.5 * SR), 0.005, 0.14) * 0.7, 0.92)
    return s


def gaufre():
    s = _silence(2.4)
    ajouter(s, partiels([740, 1630, 2540], 0.3, 26, 101) * 0.5, 0.0)
    n = int(2.0 * SR)
    r = np.random.default_rng(102)
    gresille = passe_haut(r.normal(0, 1, n), 3000) * (0.35 + 0.65 * (r.random(n) > 0.985)) * enveloppe(n, 0.08, 1.0, 0.1, 0.5)
    ajouter(s, passe_bas(gresille, 9000) * 0.45, 0.08)
    return s


def berceuse():
    """Celle qu'on chante à Angers aux enfants des autres."""
    notes = [(-9, 1.5), (-5, 0.5), (-2, 1), (-5, 2), (_, 0.5), (-4, 1.5), (-5, 0.5), (-7, 1), (-9, 2), (_, 0.5), (-9, 1.5), (-7, 0.5), (-5, 1), (-2, 1), (0, 1), (-2, 2), (_, 0.5),
             (-4, 1), (-5, 1), (-7, 1), (-12, 1), (-9, 3.5)]
    return voix_fredonnee(notes, 0.52)


def note_douce():
    """La troisième note, rendue."""
    s = tuba(note_hz(-28), 3.6, 1.0, 1.0)
    ajouter(s, tuba(note_hz(-16), 3.4, 0.35, 1.0), 0.0)
    return s


def gateau():
    """Le jury délibère, la bouche pleine."""
    s = _silence(2.6)
    for k, quand in enumerate((0.05, 0.62, 0.95, 1.7)):
        ajouter(s, partiels([2350 + 180 * k, 4700 + 260 * k, 7100], 0.3, 20, 110 + k) * 0.45, quand)
    ajouter(s, f.manger() * 0.35, 1.0)
    return s


def porte_de_palier():
    s = _silence(1.2)
    ajouter(s, f.cliquetis([0.01, 0.07], 121, 2400) * 0.6, 0.0)
    ajouter(s, _bois(120, 0.8, 122, 18), 0.42)
    ajouter(s, f.cliquetis([0.01], 123, 2000) * 0.5, 0.47)
    return s


def applaudir():
    """Cinq personnes, dans une petite pièce."""
    r = np.random.default_rng(130)
    piste = np.zeros((int(2.9 * SR), 2))
    for qui in range(5):
        quand, rythme, cote = r.uniform(0.0, 0.2), r.uniform(0.17, 0.24), -0.8 + 0.4 * qui
        while quand < 2.5:
            poser(piste, caisse(r.uniform(0.025, 0.04), r.uniform(0.5, 1.0) * (1.0 - 0.28 * quand), int(r.integers(0, 1e6)), 2600 + 700 * qui), quand, cote)
            quand += rythme * r.uniform(0.92, 1.08)
    return piste


def craie():
    """Un correcteur, à l'encre rouge, deux traits."""
    s = _silence(0.65)
    for quand, d in ((0.02, 0.16), (0.27, 0.24)):
        n = int(d * SR)
        ajouter(s, _souffle(d, 2200, 7500, 140 + int(quand * 100)) * np.sin(np.pi * np.arange(n) / n) ** 0.6 * 0.6, quand)
    return s


def machine_a_ecrire():
    r = np.random.default_rng(150)
    s = _silence(2.7)
    quand = 0.02
    while quand < 1.65:
        ajouter(s, partiels([r.uniform(900, 1300), r.uniform(2600, 3400)], 0.09, 70, int(quand * 1000)) * r.uniform(0.5, 0.9), quand)
        ajouter(s, caisse(0.02, 0.6, int(quand * 999), 5200), quand)
        quand += r.choice([0.085, 0.10, 0.12, 0.19], p=[0.35, 0.3, 0.25, 0.1])
    ajouter(s, partiels([2093, 4186, 5600], 0.8, 6, 151) * 0.55, 1.72)
    for k in range(9):                                  # le chariot revient
        ajouter(s, caisse(0.012, 0.35, 160 + k, 4200), 1.95 + 0.026 * k)
    ajouter(s, _bois(260, 0.5, 152, 40), 2.2)
    return s


def balance():
    s = _silence(1.1)
    for k in range(5):
        ajouter(s, partiels([1500 + 260 * k, 3300 + 310 * k], 0.35, 17, 170 + k) * (0.42 - 0.06 * k), 0.02 + 0.11 * k)
    ajouter(s, _bois(230, 0.35, 176, 30), 0.0)
    return s


def ciseaux():
    s = _silence(1.5)
    for k, quand in enumerate((0.02, 0.36, 0.70)):
        n = int(0.10 * SR)
        ajouter(s, _souffle(0.10, 3000, 10000, 180 + k) * np.linspace(0.2, 1.0, n) * 0.4, quand)
        ajouter(s, partiels([2900 + 200 * k, 5100, 7600], 0.2, 40, 184 + k) * 0.6, quand + 0.10)
    n = int(0.35 * SR)
    ajouter(s, _souffle(0.35, 1500, 5000, 188) * np.sin(np.pi * np.arange(n) / n) * 0.25, 1.05)
    return s


def _battements(duree, graine, force=1.0):
    """Des ailes de pigeon : elles claquent."""
    r = np.random.default_rng(graine)
    s = _silence(duree + 0.2)
    quand = 0.0
    while quand < duree:
        n = int(0.05 * SR)
        ajouter(s, _souffle(0.05, 500, 3200, int(r.integers(0, 1e6))) * np.sin(np.pi * np.arange(n) / n) * force * (1.0 - 0.6 * quand / duree), quand)
        quand += r.uniform(0.075, 0.095)
    return s


def envol():
    return _battements(1.0, 190)


def sifflet_a_pigeons():
    """Un sifflet, puis quarante réponses."""
    piste = np.zeros((int(2.9 * SR), 2))
    t = t_(0.75)
    ph = DEUX_PI * np.cumsum(2300 + 420 * np.sin(DEUX_PI * 19 * t) + 500 * t) / SR
    poser(piste, (np.sin(ph) + 0.2 * np.sin(2 * ph)) * enveloppe(len(t), 0.02, 3, 0.8, 0.06) * 0.6, 0.0)
    r = np.random.default_rng(200)
    for k in range(16):
        poser(piste, _battements(r.uniform(0.5, 1.1), 210 + k, 0.35), 0.6 + r.uniform(0, 0.9), r.uniform(-0.9, 0.9))
    for k in range(4):
        poser(piste, crou(330 + k) * 0.25, 0.9 + 0.3 * k, -0.6 + 0.4 * k)
    return piste


def vague():
    """Un seau d'eau, jeté avec conviction."""
    r = np.random.default_rng(230)
    s = _silence(1.7)
    n = int(1.2 * SR)
    b = r.normal(0, 1, n)
    large = passe_bas(b, 900) * enveloppe(n, 0.05, 0.22) * 1.6 + passe_haut(passe_bas(b, 6500), 1800) * enveloppe(n, 0.03, 0.12) * 0.5
    ajouter(s, large, 0.0)
    for k in range(15):                                 # les gouttes retombent
        t = t_(0.06)
        fr = r.uniform(600, 1500)
        ajouter(s, np.sin(DEUX_PI * fr * t * (1 + 5 * t)) * np.exp(-t * 60) * r.uniform(0.05, 0.22), 0.3 + r.uniform(0, 1.0))
    return s


# --- Les sonnettes --------------------------------------------------------------------------------------------

def sonnette_cloche():
    s = _silence(3.0)
    for k, quand in enumerate((0.03, 0.52, 0.93)):
        ajouter(s, partiels([740, 1096, 1690, 2210, 3140], 2.0, 2.4, 240) * (0.7 - 0.14 * k), quand)
    for k in range(6):
        ajouter(s, caisse(0.02, 0.13, 241 + k, 6000), 0.02 + 0.07 * k)
    return s


def sonnette_corne():
    """La corne de brume. Elle craque à la fin, elle aussi a trente ans."""
    t = t_(1.9)
    fr = 116 * (1 - 0.05 * np.exp(-t * 9)) * np.where(t > 1.55, 1.0 + 0.5 * (t - 1.55), 1.0)
    ph = DEUX_PI * np.cumsum(fr) / SR
    s = sum(np.sin(h * ph + 0.4 * h) / h ** 0.75 for h in range(1, 13))
    s *= enveloppe(len(t), 0.10, 9, 0.9, 0.16)
    return passe_bas(np.tanh(0.9 * s), 1700)


def sonnette_pigeon():
    s = _silence(2.4)
    ajouter(s, f.cliquetis([0.01, 0.08], 251, 2600) * 0.3, 0.0)
    ajouter(s, partiels([1650, 2710, 4100], 0.9, 6, 252) * 0.35, 0.12)
    ajouter(s, crou(341), 0.75)
    return s


def sonnette_double():
    """Deux boutons, deux timbres, et aucune des deux n'a voulu s'accorder."""
    piste = np.zeros((int(2.6 * SR), 2))
    poser(piste, _grelot_electrique(1180, 0.45, 24, 51), 0.0, -0.6)
    poser(piste, _grelot_electrique(948, 0.45, 19, 53, 0.4), 0.62, 0.6)
    poser(piste, _grelot_electrique(1180, 0.30, 24, 54), 1.22, -0.6)
    return piste


def sonnette_soupir():
    """Deux notes de carillon, puis la maison soupire."""
    s = _silence(3.0)
    ajouter(s, cloche(note_hz(7), 1.6, 0.5), 0.0)
    ajouter(s, cloche(note_hz(4), 1.8, 0.5), 0.42)
    d = 1.3
    t = t_(d)
    ph = DEUX_PI * np.cumsum(392 * (1 - 0.34 * (t / d) ** 0.8)) / SR
    v = sum(np.sin(h * ph) * (np.exp(-((392 * h - 640) / 260) ** 2) + 0.5 * np.exp(-((392 * h - 1150) / 300) ** 2) + 0.03) for h in range(1, 9))
    souffle = _souffle(d, 500, 3500, 261) * 0.35
    ajouter(s, (v * 0.8 + souffle) * np.sin(np.pi * np.clip(t / d, 0, 1) ** 0.6) * 0.5, 1.15)
    return s


def sonnette_heurtoir():
    s = _silence(1.6)
    for k, quand in enumerate((0.02, 0.44)):
        ajouter(s, _bois(92, 1.0, 270 + k, 15), quand)
        ajouter(s, partiels([510, 1290, 2140], 0.5, 13, 272 + k) * 0.35, quand)
    return s


def sonnette_tuba():
    s = _silence(1.5)
    ajouter(s, tuba(note_hz(-28), 0.24, 1.0), 0.0)
    ajouter(s, tuba(note_hz(-21), 0.62, 1.0), 0.32)
    return s


def sonnette_de():
    s = _silence(1.4)
    ajouter(s, f.cliquetis([0.02, 0.15, 0.25, 0.33, 0.39, 0.43], 281, 3400), 0.0)
    ajouter(s, partiels([1320, 2640], 0.7, 7, 282) * 0.4, 0.62)
    return s


# --- La liste ------------------------------------------------------------------------------------------------------

def liste():
    """[nom, fabrique, stéréo, filtres], comme dans fabriquer_sons.py."""
    piece = "aecho=0.9:0.85:42|83:0.20|0.12"
    grande = "aecho=0.8:0.7:90|180|260:0.3|0.2|0.12"
    logis = {"casque": casque, "choc": choc, "crou": crou, "crou3": crou3, "balai": balai, "double": double, "verte": verte, "brosse": brosse, "trappe": trappe, "argenterie": argenterie,
             "pain": pain, "accordeon": chanson_a_l_accordeon, "rideau": rideau, "gaufre": gaufre, "berceuse": berceuse, "note_douce": note_douce, "gateau": gateau, "porte": porte_de_palier,
             "applaudir": applaudir, "craie": craie, "machine": machine_a_ecrire, "balance": balance, "ciseaux": ciseaux, "sifflet": sifflet_a_pigeons, "vague": vague, "envol": envol}
    stereo = ("crou3", "double", "accordeon", "applaudir", "sifflet")
    l = [("musique_amis", musique_amis, True, "volume=0.60"), ("valse_du_palier", valse_du_palier, True, piece + ",volume=0.62"), ("ding", triangle, False, None)]
    for nom, fabrique in logis.items():
        l.append(("logis_" + nom, fabrique, nom in stereo, grande if nom in ("casque", "berceuse", "note_douce") else piece))
    for nom, fabrique in {"cloche": sonnette_cloche, "corne": sonnette_corne, "pigeon": sonnette_pigeon, "double": sonnette_double, "soupir": sonnette_soupir, "heurtoir": sonnette_heurtoir,
                          "tuba": sonnette_tuba, "de": sonnette_de}.items():
        l.append(("sonnette_" + nom, fabrique, nom == "double", piece + (",volume=0.6" if nom == "corne" else "")))
    return l


def partition():
    """Ce que le jeu affiche (jeu_rythme.gd) : la mélodie, et les coups de triangle, en temps depuis le début."""
    chant, ici = [], 0
    for mesure in THEME + MILIEU + FIN:
        for n, d in mesure:
            if n is not None:
                chant.append([ici, d, n])
            ici += d
    return {"_": "Fabriqué par outils/sons/sons_des_amis.py : ne pas modifier à la main.", "temps": TEMPS_DU_JEU, "mesures": ici // 3, "chant": chant, "dings": [[m * 3 + t, n] for m, t, n in DINGS]}


if __name__ == "__main__":
    ou = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "donnees", "valse.json")
    with open(ou, "w", encoding="utf-8") as fichier:
        json.dump(partition(), fichier, ensure_ascii=False, separators=(",", ":"))
    print(len(DINGS), "coups de triangle")
