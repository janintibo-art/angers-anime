"""Les sons du fond des ardoisières (v45) : la draisine et sa pompe, l'ardoise qui s'ouvre, l'eau du lac, un rire qui n'avait pas
servi, et trois musiques. La même mélodie sert deux fois : en mineur et sans se presser tant qu'il fait nuit, en canon et en
majeur quand il fait jour. Tout est fabriqué par synthèse (fabriquer_sons.py, qui l'appelle).

    python3 outils/sons/fabriquer_sons.py sons plouf musique_fonds      (seulement ces sons-là)
"""
import numpy as np

from fabriquer_sons import (SR, accordeon, ajouter, boucle_douce, bruit_rose, caisse, cloche, enveloppe, flute, grelots, grosse, nappe,
                            note_hz, partiels, passe_bas, passe_haut, poser, t_, tambour, voix_de_bete)
from sons_des_amis import _silence, pince, tuba
from sons_du_dessous import DEUX_PI, _bulle, _chant, _chante, _eau, _glisse, _goutte, _ligne, _n, _refermer, clarinette, marimba, scie, voute


def _bruit(n, graine):
    return np.random.default_rng(graine).normal(0, 1, n)


def _bois(f=180, force=1.0, graine=1, sec=26):
    """Un madrier sur un autre."""
    s = partiels([f, f * 1.72, f * 2.9, f * 4.3], 0.30, sec, graine)
    n = int(0.010 * SR)
    s[:n] += passe_bas(_bruit(n, graine), 3500) * np.linspace(1, 0, n) * 0.8
    return s * force


def _craque(duree, bas, haut, graine, force=1.0):
    """Du bois qui se plaint : des à-coups de plus en plus serrés, chacun sa petite note."""
    r = np.random.default_rng(graine)
    s = _silence(duree + 0.2)
    ici = 0.0
    while ici < duree:
        u = ici / duree
        f = np.interp(u, [0, 1], [bas, haut]) * r.uniform(0.92, 1.08)
        ajouter(s, partiels([f, f * 2.3, f * 3.9], 0.07, 60, graine + int(ici * 1000)) * r.uniform(0.35, 1.0), ici)
        ici += r.uniform(0.010, 0.038) * (1.35 - 0.8 * np.sin(np.pi * u))
    return s * force


def _pierre(haut=1.0, force=1.0, graine=1, chute=16):
    """Une lame d'ardoise : ça sonne, c'est même à cela qu'on reconnaît la bonne."""
    s = partiels([1240 * haut, 2075 * haut, 3310 * haut, 4720 * haut, 6150 * haut], 0.6, chute, graine)
    n = int(0.006 * SR)
    s[:n] += passe_haut(_bruit(n, graine), 2600) * np.linspace(1, 0, n) * 1.2
    return s * force


# --- La draisine ----------------------------------------------------------------------------------------------------------------

def pompe():
    """Han : la poignée descend, la bielle pousse, l'essieu répond."""
    s = _silence(0.62)
    f = _glisse((520, 610, 470), 0.24)
    ajouter(s, _chante(f, (0.5, 0.35, 0.28, 0.18)) * np.sin(np.pi * np.linspace(0, 1, len(f))) ** 0.6 * 0.15, 0.0)
    ajouter(s, _bois(118, 0.9, 4501, 20), 0.02)
    ajouter(s, grosse(70, 0.22, 0.75), 0.03)
    ajouter(s, partiels([940, 1530, 2480], 0.22, 22, 4502) * 0.24, 0.20)
    return s


def pompe_vide():
    """À côté : la poignée descend toute seule, et la bielle le fait savoir."""
    s = _silence(0.5)
    f = _glisse((760, 1120, 690), 0.30)
    ajouter(s, _chante(f, (0.4, 0.4, 0.3, 0.2)) * np.sin(np.pi * np.linspace(0, 1, len(f))) ** 0.5 * 0.13, 0.0)
    ajouter(s, _bois(230, 0.35, 4506, 40), 0.24)
    return s


def draisine():
    """Quatre roues, deux rails, un joint tous les trois mètres (boucle de 2,4 s)."""
    d = 2.4
    n = int(d * SR)
    roule = boucle_douce(passe_bas(passe_haut(bruit_rose(n + SR, 4510), 70), 620), 1.0)[:n]
    s = roule / np.std(roule) * 0.10
    for k in range(4):
        for j, force in ((0.0, 0.55), (0.13, 0.42)):
            ou = int((k * 0.6 + j) * SR)
            coup = _bois(96 + 6 * (k % 2), force, 4511 + k, 24) + 0.0
            coup[: int(0.3 * SR)] += partiels([610, 1020, 1710], 0.3, 26, 4515 + k)[: int(0.3 * SR)] * force * 0.18
            idx = (ou + np.arange(len(coup))) % n
            np.add.at(s, idx, coup)
    return s


# --- Fendre ------------------------------------------------------------------------------------------------------------------------

def ardoise_fendue():
    """Le ciseau, le coup, et la pierre qui s'ouvre comme un livre neuf."""
    s = _silence(0.95)
    ajouter(s, _bois(260, 0.75, 4520, 34), 0.0)
    ajouter(s, _pierre(1.0, 0.70, 4521, 11), 0.012)
    r = np.random.default_rng(4522)
    for k in range(16):                                            # la fente court d'un bord à l'autre
        ajouter(s, _pierre(r.uniform(0.9, 1.7), 0.10 * (1 - k / 20), 4530 + k, 60), 0.03 + 0.0075 * k)
    ajouter(s, _pierre(1.32, 0.34, 4523, 9), 0.17)
    return voute(s, 1.4, 0.22, 4524)


def ardoise_cassee():
    """À côté du milieu : du gravier, et un petit silence gêné."""
    r = np.random.default_rng(4526)
    s = _silence(1.1)
    ajouter(s, _bois(230, 0.7, 4527, 34), 0.0)
    for k in range(34):
        ajouter(s, _pierre(r.uniform(0.7, 2.0), 0.26 * r.uniform(0.3, 1.0) * np.exp(-k / 16), 4550 + k, 70), 0.01 + 0.02 * k * r.uniform(0.5, 1.3))
    return voute(s, 1.2, 0.2, 4528)


# --- La soupe, le fil -----------------------------------------------------------------------------------------------------------------

def soupe():
    """Clap : une vague de poireau contre le bord."""
    s = _silence(0.5)
    ajouter(s, _bulle(210, 320, 0.12, 0.7), 0.0)
    ajouter(s, _bulle(330, 520, 0.08, 0.5), 0.10)
    n = int(0.24 * SR)
    ajouter(s, passe_bas(passe_haut(_bruit(n, 4560), 500), 2600) * np.hanning(n) * 0.22, 0.03)
    return s


def fil():
    """Le câble : on pose un pied, il le dit à l'autre bout."""
    s = _silence(1.5)
    f = 82 * (1 + 0.010 * np.sin(DEUX_PI * 3.1 * t_(1.4)) * np.exp(-t_(1.4) * 2))
    ajouter(s, _chante(f, (1.0, 0.55, 0.40, 0.26, 0.20, 0.12, 0.10)) * np.exp(-t_(1.4) * 3.2) * np.minimum(1, t_(1.4) / 0.006) * 0.55, 0.0)
    ajouter(s, partiels([1310, 2140], 0.2, 30, 4562) * 0.08, 0.0)
    return voute(s, 2.4, 0.45, 4563)


# --- L'eau ------------------------------------------------------------------------------------------------------------------------------

def plongeon():
    """Quarante-deux mètres de vent dans un manteau."""
    d = 3.2
    n = int(d * SR)
    t = np.arange(n) / SR
    vent = passe_bas(passe_haut(_bruit(n, 4570), 180), 1500)
    aigu = passe_haut(passe_bas(_bruit(n, 4571), 5200), 1400)
    u = t / d
    claque = 0.72 + 0.28 * np.sin(DEUX_PI * np.cumsum(np.interp(u, [0, 1], [5, 19])) / SR)
    return (vent * (0.10 + 0.90 * u ** 1.4) * 0.55 + aigu * u ** 2.6 * 0.34) * claque * np.minimum(1, t / 0.15) * np.minimum(1, (d - t) / 0.02)


def plouf():
    """Le mot juste. Dans une salle de cent mètres de haut, il reste un moment."""
    s = _silence(2.6)
    ajouter(s, grosse(46, 0.6, 1.5), 0.0)
    n = int(0.9 * SR)
    t = np.arange(n) / SR
    ajouter(s, passe_bas(passe_haut(_bruit(n, 4575), 260), 5200) * np.exp(-t * 5.2) * np.minimum(1, t / 0.004) * 0.95, 0.0)
    ajouter(s, _bulle(74, 210, 0.42, 1.0), 0.10)                    # le trou d'eau qui se referme
    r = np.random.default_rng(4576)
    for k in range(26):
        ajouter(s, _bulle(r.uniform(260, 900), r.uniform(700, 1500), r.uniform(0.03, 0.08), 0.24 * r.uniform(0.3, 1)), 0.28 + 1.6 * r.random() ** 1.6)
    for k in range(16):
        ajouter(s, _goutte(r.uniform(900, 2400), 4580 + k, 0.4 * r.uniform(0.3, 1)), 0.55 + 1.7 * r.random())
    return voute(s, 4.2, 0.75, 4577)


def perche():
    """La perche entre dans l'eau, pousse, ressort ; trois gouttes la suivent."""
    s = _silence(1.9)
    ajouter(s, _bulle(180, 300, 0.10, 0.5), 0.0)
    n = int(1.0 * SR)
    ajouter(s, passe_bas(passe_haut(_bruit(n, 4590), 240), 1500) * np.sin(np.pi * np.linspace(0, 1, n)) ** 1.4 * 0.26, 0.06)
    for k, (ou, haut) in enumerate(((1.12, 1180), (1.33, 940), (1.61, 1420))):
        ajouter(s, _goutte(haut, 4591 + k, 0.55), ou)
    return voute(s, 3.2, 0.55, 4595)


# --- Le bassicot ----------------------------------------------------------------------------------------------------------------------------

def bassicot():
    """La poulie, la corde, le bois : tout grince, chacun son tour (boucle de 4,8 s)."""
    d = 4.8
    n = int(d * SR)
    s = np.zeros(n)
    def pose(x, ou):
        idx = (int(ou * SR) + np.arange(len(x))) % n
        np.add.at(s, idx, x)
    for k in range(4):
        f = _glisse((640 + 30 * (k % 2), 820, 700), 0.46)
        pose(_chante(f, (0.5, 0.3, 0.26, 0.14)) * np.sin(np.pi * np.linspace(0, 1, len(f))) ** 0.8 * 0.075, 0.1 + 1.2 * k)
        pose(_craque(0.45, 150, 230, 4600 + k, 0.24), 0.62 + 1.2 * k)
        pose(_bois(92, 0.25, 4605 + k, 22), 1.05 + 1.2 * k)
    corde = boucle_douce(passe_bas(passe_haut(bruit_rose(n + SR, 4609), 300), 1100), 1.0)[:n]
    return voute(s + corde / np.std(corde) * 0.020, 2.2, 0.35, 4610, rond=True)


# --- Le rire, les planches, le soleil ---------------------------------------------------------------------------------------------------------

def _ha(f0, duree, force, ouvert, graine):
    """Un « ha » : la gorge, trois formants, un peu d'air devant."""
    t = t_(duree)
    f = f0 * (1.10 - 0.22 * t / duree) * (1 + 0.012 * np.sin(DEUX_PI * 31 * t + graine))
    source = 2 * ((np.cumsum(f) / SR) % 1.0) - 1
    voix = sum(a * passe_bas(passe_haut(source, c * 0.80), c * 1.22) for c, a in ((560 + 260 * ouvert, 1.0), (1080 + 180 * ouvert, 0.75), (2450, 0.30), (3300, 0.12)))
    voix *= np.sin(np.pi * np.minimum(t / duree, 1.0)) ** 0.55
    s = np.zeros(int(0.05 * SR) + len(voix))
    air = passe_bas(passe_haut(_bruit(int(0.07 * SR), graine), 800), 3600)
    s[: len(air)] += air * np.hanning(len(air)) * 0.16
    s[int(0.05 * SR):] += voix
    return s * force


def rire_seraphin():
    """Il n'a pas servi depuis 1987 : il tousse, il cale, et puis il démarre."""
    r = np.random.default_rng(1987)
    s = _silence(8.2)
    ici = 0.10
    for f, d, force, ouvert, pause in ((118, 0.10, 0.20, 0.1, 0.55), (124, 0.10, 0.24, 0.2, 0.30), (130, 0.11, 0.30, 0.2, 0.62), (140, 0.12, 0.42, 0.4, 0.22), (150, 0.12, 0.50, 0.5, 0.20), (160, 0.12, 0.55, 0.6, 0.42)):
        ajouter(s, _ha(f, d, force, ouvert, int(f)), ici)
        ici += pause
    for vague in range(3):                                          # et là, c'est parti
        n = (9, 10, 12)[vague]
        for k in range(n):
            u = k / n
            f = (196, 214, 232)[vague] * (1.10 - 0.26 * u) * r.uniform(0.97, 1.03)
            ajouter(s, _ha(f, 0.115, 0.95 * (1 - 0.35 * u), 0.8 + 0.2 * np.sin(k), 300 + vague * 20 + k), ici)
            ici += 0.152
        ajouter(s, passe_haut(passe_bas(_bruit(int(0.32 * SR), 340 + vague), 2600), 700) * np.hanning(int(0.32 * SR)) * 0.20, ici)
        ici += 0.36
    return voute(s, 4.6, 0.85, 1988)


def tremblement():
    """La chambre répond. D'abord le sable, ensuite les planches."""
    d = 6.5
    n = int(d * SR)
    t = np.arange(n) / SR
    u = t / d
    s = passe_bas(_bruit(n, 4620), 70)
    s = s / np.std(s) * 0.42 * np.sin(np.pi * np.minimum(u * 0.62, 1.0)) ** 1.3
    r = np.random.default_rng(4621)
    for k in range(60):
        ajouter(s, _pierre(r.uniform(0.8, 1.8), 0.07 * r.uniform(0.3, 1.0), 4630 + k, 70), 0.6 + 5.2 * r.random())
    ajouter(s, _craque(1.6, 90, 150, 4622, 0.55), 1.8)
    ajouter(s, _craque(2.2, 110, 210, 4623, 0.80), 3.9)
    return voute(s, 3.4, 0.6, 4624)


def bouchon():
    """Les planches lâchent, tombent de cent mètres, et l'eau les reçoit."""
    s = _silence(6.4)
    for k, ou in enumerate((0.0, 0.13, 0.21, 0.40)):
        ajouter(s, _bois(120 + 25 * k, 1.0, 4640 + k, 12), ou)
        ajouter(s, passe_haut(_bruit(int(0.05 * SR), 4645 + k), 900) * np.linspace(1, 0, int(0.05 * SR)) * 0.8, ou)
    n = int(2.4 * SR)
    t = np.arange(n) / SR
    ajouter(s, passe_bas(passe_haut(_bruit(n, 4650), 120), 900) * (t / 2.4) ** 1.8 * 0.55, 0.5)
    ajouter(s, grosse(38, 1.0, 1.9), 2.95)
    n = int(1.6 * SR)
    t = np.arange(n) / SR
    ajouter(s, passe_bas(passe_haut(_bruit(n, 4651), 160), 4200) * np.exp(-t * 2.6) * np.minimum(1, t / 0.006) * 1.1, 2.95)
    r = np.random.default_rng(4652)
    for k in range(9):
        ajouter(s, _bois(r.uniform(100, 240), 0.5 * r.uniform(0.4, 1), 4655 + k, 16), 3.05 + 1.3 * r.random())
    for k in range(34):
        ajouter(s, _goutte(r.uniform(700, 2200), 4670 + k, 0.45 * r.uniform(0.3, 1)), 3.6 + 2.5 * r.random())
    return voute(s, 4.4, 0.7, 4653)


def soleil():
    """Quand le jour arrive au fond : un accord qui s'ouvre, comme une main."""
    d = 9.0
    s = np.zeros((int((d + 3) * SR), 2))
    for k, (note, ou) in enumerate((("D3", 0.0), ("A3", 0.35), ("D4", 0.7), ("F#4", 1.15), ("A4", 1.6), ("D5", 2.1), ("E5", 2.7), ("A5", 3.3))):
        poser(s, nappe([note_hz(_n(note)), note_hz(_n(note)) * 1.004], d - ou, 0.30, 1.4), ou, -0.7 + 0.2 * k)
        poser(s, cloche(note_hz(_n(note) + 12), 3.0, 0.15), ou + 0.10, 0.6 - 0.17 * k)
    r = np.random.default_rng(4700)
    for k in range(46):
        poser(s, cloche(note_hz(_n(("D6", "E6", "F#6", "A6", "B6")[r.integers(5)])), 0.8, 0.035 * r.uniform(0.3, 1)), 2.2 + 6.0 * r.random(), r.uniform(-0.9, 0.9))
    return voute(s, 3.6, 0.6, 4701)


def eponge():
    """L'éponge sur l'ardoise : cinq siècles qui coulent (boucle de 1,6 s, un aller et un retour)."""
    d = 1.6
    n = int(d * SR)
    t = np.arange(n) / SR
    x = boucle_douce(passe_haut(passe_bas(_bruit(n + SR, 4710), 3400), 420), 0.5)[:n]
    s = x / np.std(x) * 0.20 * np.abs(np.sin(np.pi * t / 0.8)) ** 0.7
    f = 1150 + 260 * np.sin(DEUX_PI * t / 0.8)
    s += _chante(f, (0.5, 0.25)) * np.abs(np.sin(np.pi * t / 0.8)) ** 3 * 0.035
    for k in range(5):
        g = _goutte(900 + 170 * k, 4711 + k, 0.30)
        idx = (int((0.21 + 0.29 * k) * SR) + np.arange(len(g))) % n
        np.add.at(s, idx, g)
    return s


# --- Les chats, Mémé Asaphe -------------------------------------------------------------------------------------------------------------------------

def chat_plat():
    """« Miaou », mais dur : la pierre sonne derrière."""
    d = 0.62
    s = voix_de_bete(d, [(0, 520), (0.14, 760), (0.34, 700), (d, 430)], [(0, 0.0), (0.16, 0.9), (0.40, 0.6), (d, 0.05)], (7.0, 0.10), 0.03, 4720)
    s = s / max(np.abs(s).max(), 1e-6) * enveloppe(len(s), 0.04, 8, 0.85, 0.16)
    x = _silence(1.0)
    ajouter(x, s, 0.0)
    ajouter(x, _pierre(0.62, 0.16, 4721, 8), 0.02)
    return voute(x, 1.2, 0.2, 4722)


def ronron():
    """Une porte de grange contente (boucle de 3 s)."""
    d = 3.0
    n = int(d * SR)
    t = np.arange(n) / SR
    coups = 0.5 + 0.5 * np.sin(DEUX_PI * 24 * t)
    souffle = 0.62 + 0.38 * np.sin(DEUX_PI * t / 1.5 - 0.6)
    x = boucle_douce(passe_bas(passe_haut(_bruit(n + SR, 4725), 60), 620), 0.6)[:n]
    return x / np.std(x) * coups ** 3 * souffle * 0.30


def aiguilles():
    """Dix paires d'aiguilles et une seule laine (boucle de 4 s)."""
    d = 4.0
    n = int(d * SR)
    s = np.zeros(n)
    r = np.random.default_rng(4730)
    for k in range(32):
        ou = (k * d / 32 + r.normal(0, 0.012)) % d
        for j, dt in enumerate((0.0, 0.045)):
            c = partiels([2900 * r.uniform(0.92, 1.1), 4600, 6900], 0.06, 75, 4731 + k * 2 + j) * (0.13 if j == 0 else 0.08) * (1.4 if k % 4 == 0 else 1.0)
            np.add.at(s, (int((ou + dt) * SR) + np.arange(len(c))) % n, c)
    return s


def pic():
    """Un coup de pic à l'autre bout de la chambre."""
    s = _silence(0.5)
    ajouter(s, _pierre(0.9, 0.5, 4740, 20), 0.0)
    ajouter(s, _bois(300, 0.3, 4741, 40), 0.0)
    return voute(passe_bas(s, 2600), 3.6, 0.9, 4742)


def ambiance_fonds():
    """Cent mètres de noir : on n'entend presque rien, mais on entend qu'il est grand (boucle de 32 s)."""
    d = 32.0
    n = int(d * SR)
    r = np.random.default_rng(4750)
    t = np.arange(n) / SR
    air = np.stack([boucle_douce(passe_bas(bruit_rose(n + SR, 4751 + c), 130), 1.0)[:n] for c in (0, 1)], axis=1)
    air /= np.std(air)
    air *= (0.75 + 0.25 * np.sin(DEUX_PI * t / d * 3))[:, None] * 0.030
    s = np.zeros((n, 2))
    for i in range(11):                                              # des gouttes qui tombent de très haut
        poser(s, _goutte(r.uniform(620, 1300), 4760 + i, 0.20 * r.uniform(0.5, 1)), (i + r.random()) * d / 11.5, r.uniform(-0.8, 0.8))
    for k, (ou, cote) in enumerate(((3.1, -0.7), (4.0, -0.7), (4.9, -0.7), (13.4, 0.6), (14.3, 0.6), (21.7, -0.2), (22.5, -0.2), (23.3, -0.2), (24.1, -0.2))):
        poser(s, passe_bas(_pierre(0.85 + 0.05 * (k % 3), 0.10, 4780 + k, 22), 2200), ou, cote)
    poser(s, _craque(1.1, 120, 170, 4790, 0.05), 17.2, 0.4)
    poser(s, _craque(0.9, 140, 110, 4791, 0.05), 28.5, -0.5)
    return voute(s, 4.8, 0.95, 4795, rond=True) + air


# --- Les musiques -----------------------------------------------------------------------------------------------------------------------------------------

def musique_fonds():
    """La grande chambre, la nuit : quatre accords, une mélodie, et l'écho qui la reprend un temps trop tard (boucle de 73 s)."""
    v = 60.0 / 66.0
    r = np.random.default_rng(1455)
    mesures = 20
    piste = np.zeros((int((mesures * 4 * v + 6) * SR), 2))
    sous = ["Dm", "Bb", "Gm", "A"]
    basse = {"Dm": ("D2", "D3 A3 D4 F4 A4"), "Bb": ("Bb1", "Bb2 F3 Bb3 D4 F4"), "Gm": ("G1", "G2 D3 G3 Bb3 D4"), "A": ("A1", "A2 E3 A3 C#4 E4")}
    p1 = ["F4:2 E4:1 D4:1", "D4:2 F4:2", "G4:2 Bb4:1 G4:1", "A4:3 _:1"]
    p2 = ["A4:1.5 Bb4:.5 A4:1 F4:1", "Bb4:1.5 C5:.5 Bb4:1 F4:1", "D5:2 Bb4:2", "C#5:3 _:1"]
    p3 = ["D5:1.5 C#5:.5 D5:2", "Bb4:1 D5:1 F5:2", "G5:1.5 F5:.5 D5:2", "E5:2 C#5:1 _:1"]
    rien = ["_:4"] * 4
    chant = rien + p1 + p2 + p3 + p1
    harpe = lambda fr, d, a: pince(fr, max(d, 2.2), a, 0.40, graine=7)
    echo = np.zeros_like(piste)
    for m in range(mesures):
        t0 = m * 4 * v
        a, notes = basse[sous[m % 4]]
        poser(piste, nappe([note_hz(_n(a) + 12), note_hz(_n(a) + 19)], 4.4 * v, 0.20, 2.0), max(t0 - 0.1, 0), 0.0)
        poser(piste, harpe(note_hz(_n(a)), 3.0, 0.42), t0, -0.1)
        monte = [_n(x) for x in notes.split()]
        for k, i in enumerate((0, 1, 2, 3, 4, 3, 2, 1)):
            if k == 0 or (m % 4 == 3 and k > 5):
                continue
            poser(piste, harpe(note_hz(monte[i]), 1.8, (0.13 if k % 2 else 0.17) * r.uniform(0.9, 1.1)), t0 + k * v / 2 + r.uniform(-0.008, 0.008), -0.45 + 0.12 * k)
        jeu = (scie, clarinette, scie, clarinette)[(m // 4 - 1) % 4]
        for notes_, ou, force, pan in ((_chant(chant[m]), piste, 0.34, 0.10), (_chant(chant[m]), echo, 0.24, 0.0)):
            _ligne(ou, notes_, t0 + (v if ou is echo else 0.0), v, jeu if ou is piste else scie, force, pan, 0 if ou is piste else 12, 0.96, None)
        if m % 4 == 3:
            poser(piste, cloche(note_hz(_n("A5")), 3.5, 0.07), t0 + 3 * v, 0.5)
        if m in (6, 11, 15, 18):
            poser(piste, _goutte(1320, 1455 + m, 0.28), t0 + 2.5 * v, -0.6)
    # L'écho : la même chose, loin, sur le côté, un temps après.
    for c, decale, force in ((0, 0.0, 0.20), (1, 2 * v, 0.13)):
        y = passe_bas(echo[:, 0] + echo[:, 1], 1700) * force
        n0 = int(decale * SR)
        piste[n0:, c] += y[: len(y) - n0]
    piste = _refermer(piste, mesures * 4 * v)
    return voute(piste, 4.2, 0.60, 1456, rond=True)


def musique_fonds_jour():
    """Le même air, en majeur et en canon : chacun entre à son tour, et personne n'attend personne (boucle de 60 s)."""
    v = 60.0 / 144.0
    r = np.random.default_rng(1986)
    sous = ["D", "Bm", "G", "A"]
    basse = {"D": ("D3", "A3 D4 F#4"), "Bm": ("B2", "F#3 B3 D4"), "G": ("G2", "G3 B3 D4"), "A": ("A2", "G3 C#4 E4")}
    p = [["F#4:2 E4:1", "D4:2 F#4:1", "G4:2 B4:1", "A4:3"],
         ["A4:1 B4:.5 A4:.5 F#4:1", "B4:1 C#5:.5 B4:.5 F#4:1", "D5:2 B4:1", "C#5:2 E5:1"],
         ["D5:1.5 C#5:.5 D5:1", "B4:1 D5:1 F#5:1", "G5:1.5 F#5:.5 D5:1", "E5:2 C#5:1"],
         ["F#5:.5 E5:.5 D5:.5 E5:.5 F#5:1", "D5:.5 C#5:.5 B4:.5 C#5:.5 D5:1", "B4:.5 C#5:.5 D5:.5 E5:.5 G5:1", "E5:.5 F#5:.5 E5:.5 C#5:.5 A4:1"],
         ["A5:2 F#5:1", "D5:1 F#5:1 B5:1", "B5:1 A5:.5 G5:.5 D5:1", "A5:3"]]
    violon = lambda fr, d, a: pince(fr, max(d, 0.32), a, 0.72, graine=5)
    voix = [(accordeon, 0.36, 0.05, 0), (violon, 0.52, -0.45, 0), (flute, 0.30, 0.50, 12)]
    # Trois voix, la même suite de cinq phrases, chacune partie quatre mesures après la précédente ; douze tours, et on referme.
    suite = [0, 1, 2, 3, 4, 2, 3, 1, 0, 1, 3, 4]
    mesures = 4 * len(suite)
    piste = np.zeros((int((mesures * 3 * v + 4) * SR), 2))
    for m in range(mesures):
        t0 = m * 3 * v
        tour, i = m // 4, m % 4
        a, notes = basse[sous[i]]
        poser(piste, tuba(note_hz(_n(a)), v * 1.1, 0.34), t0, -0.05)
        poser(piste, tambour(88, 0.24, 1990 + m), t0, 0.0)
        for k in (1, 2):
            for j, x in enumerate(notes.split()):
                poser(piste, pince(note_hz(_n(x) + 12), 0.4, 0.16, 0.55, graine=9), t0 + k * v + 0.006 * j, -0.3 + 0.1 * j)
            poser(piste, grelots(0.11, 2050 + m * 2 + k), t0 + k * v, 0.35)
            if tour >= 3:
                poser(piste, passe_haut(caisse(0.05, 0.16, 2200 + m * 2 + k, 8000), 1500), t0 + k * v, 0.2)
        for n_voix, (jeu, force, pan, haut) in enumerate(voix):
            rang = tour - n_voix
            if tour < len(suite) and (rang >= 0 or tour >= 3):
                _ligne(piste, _chant(p[suite[rang % len(suite)]][i]), t0, v, jeu, force, pan, haut, 0.90, r)
        if tour in (4, 5, 9, 10, 11):
            _ligne(piste, _chant(p[suite[tour]][i]), t0, v, marimba, 0.22, 0.65, 12, 1.0, r)
        if i == 0 and tour % 2 == 0:
            poser(piste, cloche(note_hz(_n("D5")), 2.6, 0.16), t0, -0.6)
        if i == 3:
            for k in range(3):
                poser(piste, tambour(140, 0.08 + 0.05 * k, 2400 + m * 3 + k), t0 + (2 + k / 3) * v, 0.15)
    piste = _refermer(piste, mesures * 3 * v)
    return voute(piste, 2.4, 0.34, 1987, rond=True)


# La poignée descend sur le premier temps de chaque mesure (scripts/draisine.gd, PAS) : le jeu se joue à l'oreille.
PAS = 1.2


def musique_ligne():
    """La Ligne du Fond : on pompe sur le premier temps, on respire sur le deuxième (deux temps à 100, boucle de 57,6 s)."""
    v = PAS / 2
    r = np.random.default_rng(1909)
    a_ = ["D4:1 E4:.5 F4:.5", "A4:1 F4:1", "G4:.5 F4:.5 E4:.5 G4:.5", "F4:1 D4:1", "D4:1 F4:.5 A4:.5", "D5:1.5 C5:.5", "Bb4:.5 A4:.5 G4:.5 E4:.5", "A4:1.5 _:.5"]
    a2 = ["D4:1 E4:.5 F4:.5", "A4:1 F4:1", "G4:.5 F4:.5 E4:.5 G4:.5", "F4:1 A4:1", "D5:1 C5:.5 Bb4:.5", "A4:1 G4:.5 F4:.5", "E4:.5 F4:.5 E4:.5 C#4:.5", "D4:1.5 _:.5"]
    sa = ["Dm", "Dm", "C", "Dm", "Dm", "Bb", "Gm", "A"]
    s2 = ["Dm", "Dm", "C", "Dm", "Bb", "F", "A", "Dm"]
    b_ = ["F4:.5 A4:.5 C5:1", "C5:.5 A4:.5 F4:1", "G4:.5 Bb4:.5 D5:1", "C5:1.5 _:.5", "D5:.5 C5:.5 Bb4:.5 A4:.5", "Bb4:.5 A4:.5 G4:.5 F4:.5", "E4:.5 G4:.5 C#5:.5 E5:.5", "A4:1.5 _:.5"]
    sb = ["F", "F", "Gm", "C", "Bb", "Gm", "A", "A"]
    basse = {"Dm": ("D2", "A3 D4 F4"), "C": ("C2", "G3 C4 E4"), "Bb": ("Bb1", "Bb3 D4 F4"), "Gm": ("G1", "Bb3 D4 G4"), "A": ("A1", "A3 C#4 E4"), "F": ("F2", "A3 C4 F4")}
    parties = [(a_, sa, 0), (a2, s2, 1), (b_, sb, 2), (a_, sa, 2), (b_, sb, 3), (a2, s2, 3)]
    mesures = sum(len(x[0]) for x in parties)
    piste = np.zeros((int((mesures * PAS + 3) * SR), 2))
    m = 0
    for chant, accords, plein in parties:
        for i, mesure in enumerate(chant):
            t0 = m * PAS
            a, notes = basse[accords[i]]
            poser(piste, tuba(note_hz(_n(a) + 12), v * 0.8, 0.40), t0, -0.05)
            poser(piste, grosse(64, 0.24, 0.55), t0, 0.0)
            poser(piste, partiels([1180, 1890, 2950, 4100], 0.4, 13, 1500 + m) * 0.11, t0, 0.25)          # l'enclume
            for j, x in enumerate(notes.split()):
                poser(piste, accordeon(note_hz(_n(x) + 12), v * 0.45, 0.075), t0 + v, -0.4 + 0.1 * j)
            poser(piste, passe_haut(caisse(0.06, 0.24, 1600 + m, 7000), 1200), t0 + v, 0.2)
            if plein >= 1:
                for q in (0.5, 1.5):
                    poser(piste, passe_haut(caisse(0.03, 0.10, 1700 + m * 2 + int(q), 9000), 2500), t0 + q * v, 0.4)
            ligne = _chant(mesure)
            if plein in (0, 1, 3):
                _ligne(piste, ligne, t0, v, clarinette, 0.42, 0.10, 0, 0.82, r)
            if plein >= 1:
                _ligne(piste, ligne, t0, v, accordeon, 0.26, -0.15, 12, 0.80, r)
            if plein >= 2:
                _ligne(piste, ligne, t0, v, marimba, 0.30, 0.45, 12, 1.0, r)
            if plein == 3:
                _ligne(piste, [(x if x is None else x + 3 if accords[i] in ("F", "Bb", "C") else x + 4, d) for x, d in ligne], t0, v, flute, 0.12, -0.5, 12, 0.7, r)
            m += 1
    piste = _refermer(piste, mesures * PAS)
    return voute(piste, 1.6, 0.26, 1910, rond=True)


def liste():
    """[nom, fabrique, stéréo, filtres], comme dans fabriquer_sons.py."""
    return [("pompe", pompe, False, None), ("pompe_vide", pompe_vide, False, "volume=0.7"), ("draisine", draisine, False, "volume=0.8"),
            ("ardoise_fendue", ardoise_fendue, False, None), ("ardoise_cassee", ardoise_cassee, False, "volume=0.8"),
            ("soupe", soupe, False, "volume=0.7"), ("fil", fil, False, "volume=0.8"), ("plongeon", plongeon, False, None), ("plouf", plouf, False, None), ("perche", perche, False, "volume=0.7"),
            ("bassicot", bassicot, False, "volume=0.7"), ("rire_seraphin", rire_seraphin, False, None), ("tremblement", tremblement, False, None), ("bouchon", bouchon, False, None),
            ("soleil", soleil, True, "volume=0.9"), ("eponge", eponge, False, "volume=0.7"), ("chat_plat", chat_plat, False, "volume=0.7"), ("ronron", ronron, False, "volume=0.5"),
            ("aiguilles", aiguilles, False, "volume=0.5"), ("pic", pic, False, "volume=0.6"), ("ambiance_fonds", ambiance_fonds, True, "volume=0.8"),
            ("musique_fonds", musique_fonds, True, "volume=0.62"), ("musique_fonds_jour", musique_fonds_jour, True, "volume=0.62"), ("musique_ligne", musique_ligne, True, "volume=0.75")]
