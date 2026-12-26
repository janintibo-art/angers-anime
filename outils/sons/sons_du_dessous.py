"""Les sons du dessous (v44) : les plaques de fonte, les vannes, les rats, la crue et sa baignoire, le train qui n'est plus là, et
trois musiques : celle des galeries, celle de la descente, et la fanfare de la cour des rats. Tout est fabriqué par synthèse,
comme le reste (fabriquer_sons.py, qui l'appelle).

    python3 outils/sons/fabriquer_sons.py sons plaque musique_dessous      (seulement ces sons-là)
"""
import numpy as np

from fabriquer_sons import (SR, accordeon, ajouter, boucle_douce, bruit_rose, caisse, cloche, cuivre, enveloppe, flute,
                            grelots, grosse, note_hz, partiels, passe_bas, passe_haut, poser, t_, tambour)
from sons_des_amis import _silence, _souffle, pince, tuba
from sons_des_squats import _grincement

DEUX_PI = 2 * np.pi


def voute(x, duree=1.5, part=0.35, graine=44, rond=False):
    """L'écho d'une galerie : un souffle qui s'éteint, les aigus d'abord. `rond` : la queue de la fin revient au début (boucles)."""
    x = np.asarray(x, dtype=np.float64)
    if x.ndim == 2:
        return np.stack([voute(x[:, c], duree, part, graine + c, rond) for c in (0, 1)], axis=1)
    n = int(duree * SR)
    t = np.arange(n) / SR
    r = np.random.default_rng(graine)
    rep = passe_bas(r.normal(0, 1, n), 900) * np.exp(-6.2 * t / duree) + 0.45 * passe_haut(passe_bas(r.normal(0, 1, n), 4200), 900) * np.exp(-11.0 * t / duree)
    rep *= np.minimum(1.0, t / 0.018)
    rep /= np.sqrt(np.sum(rep ** 2))
    long = len(x) if rond else len(x) + n
    y = np.fft.irfft(np.fft.rfft(x, long) * np.fft.rfft(rep, long), long)
    sec = x if rond else np.concatenate([x, np.zeros(n)])
    return sec * (1.0 - 0.35 * part) + y * part * 1.6


def _glisse(freqs, duree, courbe=1.0):
    """Une fréquence qui passe par ces valeurs, de la première à la dernière."""
    u = np.linspace(0, 1, int(duree * SR)) ** courbe
    return np.interp(u, np.linspace(0, 1, len(freqs)), freqs)


def _chante(freq, harmoniques=(1.0,)):
    """Une onde dont la fréquence varie ; les harmoniques trop hautes se taisent."""
    ph = DEUX_PI * np.cumsum(freq) / SR
    return sum(a * np.sin(h * ph) for h, a in enumerate(harmoniques, 1) if a and h * np.max(freq) < SR * 0.46)


def _bulle(f0, f1, duree, force=1.0):
    """Une bulle qui crève : elle monte en se vidant."""
    f = _glisse((f0, f0 * 1.04, f1), duree, 1.6)
    n = len(f)
    return _chante(f, (1.0, 0.18)) * np.minimum(1, np.arange(n) / (0.004 * SR)) * np.exp(-3.4 * np.arange(n) / n) * force


def _goutte(haut, graine, force=1.0):
    """Plic : le choc, puis la petite note qui remonte."""
    s = _silence(0.16)
    ajouter(s, passe_haut(np.random.default_rng(graine).normal(0, 1, int(0.004 * SR)), 2500) * 0.25, 0.0)
    ajouter(s, _bulle(haut, haut * 1.55, 0.075), 0.007)
    return s * force


def _fonte(force=1.0, sourd=1.0, graine=1):
    """Cent livres de fonte. `sourd` : à quelle vitesse elle s'éteint, 1 en l'air, 6 dans son cadre."""
    s = partiels([233, 371, 588, 829, 1174, 1630, 2210], 1.5, 3.4 * sourd, graine)
    n = int(0.03 * SR)
    s[:n] += passe_bas(np.random.default_rng(graine).normal(0, 1, n), 5200) * np.exp(-np.arange(n) / (0.004 * SR)) * 0.9
    ajouter(s, grosse(62, 0.30, 0.9), 0.0)
    return s * force


def _racle(duree, bas, haut, graine, cadence=(30, 46)):
    """La fonte sur le pavé : du grain, par secousses."""
    r = np.random.default_rng(graine)
    n = int(duree * SR)
    grain = passe_haut(passe_bas(r.normal(0, 1, n), haut), bas)
    u = np.arange(n) / n
    secousse = 0.5 + 0.5 * np.sin(DEUX_PI * np.cumsum(np.interp(u, [0, 1], cadence)) / SR + 1.7 * passe_bas(r.normal(0, 1, n), 9) * 6)
    chant = partiels([371 * 1.01, 829, 1630], duree, 0.2, graine + 1)[:n]
    return (grain * (0.35 + 0.65 * secousse) + 0.16 * chant * secousse) * np.sin(np.pi * u) ** 0.55


# --- Les plaques -----------------------------------------------------------------------------------------------------------

def plaque():
    """Le crochet, l'effort, la plaque qui glisse, et sa chute à plat ; dessous, la galerie répond."""
    s = _silence(2.3)
    ajouter(s, partiels([1870, 3140, 4420], 0.12, 34, 5001) * 0.5, 0.01)
    ajouter(s, _fonte(0.34, 5.0, 5002), 0.16)
    ajouter(s, _racle(0.62, 260, 3800, 5003) * 1.15, 0.26)
    ajouter(s, _fonte(1.0, 1.25, 5004), 0.93)
    ajouter(s, _fonte(0.46, 1.5, 5005), 1.13)
    ajouter(s, _fonte(0.20, 1.8, 5006), 1.24)
    return voute(s, 2.0, 0.42, 5007)


def plaque_coincee():
    """Elle bouge d'un doigt et se rassoit."""
    s = _silence(0.95)
    ajouter(s, partiels([1870, 3140], 0.09, 40, 5011) * 0.4, 0.01)
    ajouter(s, _racle(0.17, 320, 3000, 5012) * 0.7, 0.08)
    ajouter(s, _fonte(0.9, 6.5, 5013), 0.24)
    ajouter(s, _fonte(0.4, 8.0, 5014), 0.37)
    return s


# --- Les rats --------------------------------------------------------------------------------------------------------------

def _couine(f0, f1, duree, force, graine):
    f = _glisse((f0, max(f0, f1) * 1.12, f1), duree) * (1 + 0.03 * np.sin(DEUX_PI * 46 * t_(duree) + graine))
    n = len(f)
    return _chante(f, (1.0, 0.30, 0.10)) * np.sin(np.pi * np.arange(n) / n) ** 0.7 * force


def rats():
    """On a entendu quelqu'un : des griffes sur la dalle, et trois avis différents sur la direction à prendre."""
    r = np.random.default_rng(5020)
    s = _silence(1.9)
    for file in range(3):                                      # trois paires de pattes, chacune son allure
        ici, pas = 0.05 + 0.16 * file, 1 / r.uniform(17, 24)
        while ici < 1.25 + 0.18 * file:
            loin = np.interp(ici, [0, 0.5, 1.6], [0.6, 1.0, 0.15])
            ajouter(s, partiels([2350 * r.uniform(0.85, 1.2), 4100 * r.uniform(0.9, 1.1)], 0.02, 230, int(r.integers(1 << 20))) * 0.30 * loin * r.uniform(0.5, 1), ici)
            ici += pas * r.uniform(0.75, 1.3)
    for ou, f0, f1, d, a in ((0.02, 2900, 3900, 0.09, 0.55), (0.14, 3500, 2700, 0.12, 0.45), (0.46, 3200, 4300, 0.07, 0.32), (0.56, 4200, 3100, 0.10, 0.30), (0.98, 3300, 2500, 0.14, 0.16)):
        ajouter(s, _couine(f0, f1, d, a, ou * 10), ou)
    return s


# --- Les pas ----------------------------------------------------------------------------------------------------------------

def pas_dans_l_eau(k):
    """Une botte de roi dans dix centimètres d'eau."""
    r = np.random.default_rng(5025 + k)
    s = _silence(0.30)
    n = int(0.15 * SR)
    gerbe = passe_haut(passe_bas(r.normal(0, 1, n), 6200), 500) * enveloppe(n, 0.006, 0.042, 0, 0.03)
    ajouter(s, gerbe * 0.8, 0.0)
    ajouter(s, grosse(82, 0.13, 0.55), 0.004)
    for _ in range(4):
        f = r.uniform(420, 1150)
        ajouter(s, _bulle(f, f * r.uniform(1.4, 1.9), r.uniform(0.025, 0.055), r.uniform(0.20, 0.45)), r.uniform(0.03, 0.18))
    return s


# --- L'eau -----------------------------------------------------------------------------------------------------------------

def _eau(duree, bas, haut, graine, bouillon=1.0):
    """De l'eau qui se dépêche : un souffle qui bouillonne, et des bulles dessus."""
    r = np.random.default_rng(graine)
    n = int(duree * SR)
    lent = passe_bas(r.normal(0, 1, n), 7)
    lent /= np.max(np.abs(lent)) or 1.0
    s = passe_haut(passe_bas(r.normal(0, 1, n), haut), bas) * (1 + 0.6 * lent) + 1.6 * passe_bas(bruit_rose(n, graine + 1), 260)
    s /= np.std(s) * 4
    for _ in range(int(26 * duree * bouillon)):
        f = r.uniform(220, 900)
        ajouter(s, _bulle(f, f * r.uniform(1.3, 1.9), r.uniform(0.03, 0.09), r.uniform(0.04, 0.16)), r.uniform(0, max(duree - 0.12, 0.01)))
    return s


def vanne():
    """Trois quarts de tour qui coûtent, puis le tuyau se souvient de son métier."""
    s = _silence(3.6)
    for k, (ou, d, a) in enumerate(((0.02, 0.42, 0.7), (0.62, 0.46, 0.85), (1.26, 0.38, 1.0))):
        ajouter(s, _grincement(d, (46 + 9 * k, 74 + 12 * k), (560 + 55 * k, 1180 + 90 * k, 2240, 3350), 5030 + k, 0.55 * a), ou)
        ajouter(s, partiels([410, 1010, 1730, 2650], 0.30, 15, 5034 + k) * 0.65 * a, ou + d + 0.03)
    ajouter(s, partiels([118, 233, 402, 655], 1.1, 5.5, 5037) * 0.8, 1.74)
    eau = _eau(1.95, 180, 3400, 5038)
    eau *= np.interp(np.arange(len(eau)) / SR, [0, 0.35, 1.2, 1.95], [0, 1.0, 0.75, 0.0]) ** 1.2
    ajouter(s, eau * 1.9, 1.62)
    return s


def eau_lointaine():
    """Quelque part, plus bas, tout un quartier d'eau change d'avis."""
    d = 4.6
    s = _eau(d, 90, 1500, 5040, 0.6)
    s *= np.interp(np.arange(len(s)) / SR, [0, 0.9, 1.6, 3.0, d], [0, 0.55, 1.0, 0.45, 0.0])
    ajouter(s, grosse(41, 1.2, 0.9) * 0.8, 1.05)
    ajouter(s, partiels([104, 187, 311], 1.8, 2.6, 5041) * 0.30, 1.15)
    return passe_bas(voute(s, 2.6, 0.75, 5042), 1900)


def crue():
    """Dans la baignoire, l'oreille au ras de l'eau (boucle de huit secondes)."""
    s = _eau(9.0, 200, 5200, 5045, 1.4)
    t = np.arange(len(s)) / SR
    clapot = 0.5 + 0.5 * np.sin(DEUX_PI * 1.6 * t + 1.1 * np.sin(DEUX_PI * 0.4 * t))
    s += passe_haut(np.random.default_rng(5046).normal(0, 1, len(s)), 2600) * 0.055 * clapot ** 3
    return boucle_douce(s, 1.0)


def bulles_grasses(nombre, duree, graine):
    r = np.random.default_rng(graine)
    s = _silence(duree + 0.5)
    for k in range(nombre):
        f = r.uniform(110, 290)
        ajouter(s, _bulle(f, f * r.uniform(1.5, 2.6), r.uniform(0.10, 0.24), r.uniform(0.5, 1.0)), duree * (k + r.uniform(0, 0.8)) / nombre)
    return s


def gras():
    """Le Gras vous a remarqué. Cela prend du temps et fait de la place."""
    s = bulles_grasses(8, 0.85, 5050)
    n = int(0.95 * SR)
    mou = 1.6 * passe_haut(passe_bas(np.random.default_rng(5051).normal(0, 1, n), 1600), 160) * np.sin(np.pi * np.arange(n) / n) ** 2
    mou *= 0.55 + 0.45 * np.sin(DEUX_PI * 17 * t_(0.95) + 2 * np.sin(DEUX_PI * 3 * t_(0.95)))
    ajouter(s, mou * 1.3, 0.05)
    ajouter(s, _chante(_glisse((98, 74, 124, 88), 0.9), (0.7, 0.8, 0.7, 0.5, 0.35, 0.25, 0.15)) * np.sin(np.pi * np.linspace(0, 1, int(0.9 * SR))) * 0.45, 0.08)
    return s


def glop():
    """Avalé."""
    s = _silence(0.55)
    f = _glisse((150, 210, 620, 260), 0.17)
    ajouter(s, _chante(f, (1.0, 0.35, 0.12)) * np.sin(np.pi * np.arange(len(f)) / len(f)) ** 0.5, 0.0)
    ajouter(s, passe_bas(caisse(0.03, 0.9, 5055, 2600), 2600), 0.155)
    ajouter(s, _bulle(330, 640, 0.09, 0.55), 0.21)
    ajouter(s, _bulle(210, 470, 0.12, 0.40), 0.31)
    return s


def canard():
    """Canard de bain, caoutchouc, trois francs. Il dit la même chose en entrant et en sortant."""
    s = _silence(0.52)
    for ou, notes, d, a in ((0.0, (820, 1460, 1380, 1120), 0.17, 1.0), (0.24, (1010, 1290, 940), 0.15, 0.55)):
        f = _glisse(notes, d) * (1 + 0.022 * np.sin(DEUX_PI * 71 * t_(d)))
        v = _chante(f, (1.0, 0.55, 0.62, 0.30, 0.28, 0.12, 0.10))
        souffle = passe_haut(np.random.default_rng(5060).normal(0, 1, len(f)), 2400) * 0.10
        ajouter(s, (np.tanh(1.5 * v) + souffle) * np.sin(np.pi * np.arange(len(f)) / len(f)) ** 0.45 * a, ou)
    return s


def toc_vitre():
    """Trois coups sur le hublot. Du dehors."""
    s = _silence(1.35)
    for k, (ou, a) in enumerate(((0.02, 0.8), (0.30, 0.9), (0.62, 1.0))):
        ajouter(s, partiels([392, 905, 1540, 2380], 0.34, 21, 5070 + k) * a, ou)
        ajouter(s, grosse(118, 0.16, 0.8 * a), ou)
    s = passe_bas(s, 1700)
    for k, f in enumerate((310, 420, 365)):
        ajouter(s, _bulle(f, f * 1.7, 0.07, 0.14), 0.85 + 0.11 * k)
    return s


# --- La boule de fort --------------------------------------------------------------------------------------------------------

def boule():
    """Du buis cerclé de fer sur la dalle : elle penche du côté fort à chaque tour (boucle de deux secondes)."""
    d, fondu = 2.0, 0.2
    n = int((d + fondu) * SR)
    t = np.arange(n) / SR
    tour = 0.62 + 0.38 * np.sin(DEUX_PI * 3.0 * t)
    s = passe_haut(passe_bas(np.random.default_rng(5080).normal(0, 1, n), 620), 90) * tour * 1.5
    s += passe_haut(passe_bas(np.random.default_rng(5081).normal(0, 1, n), 2600), 900) * 0.16 * tour ** 2
    s /= np.std(s) * 5
    for k in range(6):
        ajouter(s, partiels([240, 610, 1180], 0.07, 60, 5082 + k) * (0.34 if k % 2 == 0 else 0.20), k / 3.0 + 0.03)
    return boucle_douce(s, fondu)


# --- Le train qui n'est plus là ----------------------------------------------------------------------------------------------

def _sifflet_a_vapeur(duree, notes, force, graine, tombe=0.0):
    t = t_(duree)
    s = np.zeros_like(t)
    e = np.minimum(1, t / 0.09) * np.minimum(1, (duree - t) / 0.30)
    for k, nom in enumerate(notes):
        f = nom * (1 - 0.05 * np.exp(-t * 9)) * (1 - tombe * (t / duree) ** 2) * (1 + 0.004 * np.sin(DEUX_PI * 6.3 * t + k))
        s += _chante(f, (1.0, 0.30, 0.16, 0.06)) / len(notes)
    souffle = passe_haut(passe_bas(np.random.default_rng(graine).normal(0, 1, len(t)), 5200), 900) * 0.20
    return (s + souffle) * e * force


def train_fantome():
    """Il siffle dans un tunnel muré, arrive, passe, et s'en va dans l'autre mur. Onze secondes, et personne aux guichets."""
    d = 11.0
    n = int(d * SR)
    t = np.arange(n) / SR
    accord = (466.2, 554.4, 698.5)                              # si bémol mineur : il n'y a pas de quoi rire
    s = np.zeros(n)
    ajouter(s, passe_bas(_sifflet_a_vapeur(1.15, accord, 0.42, 5090), 2200), 0.15)
    ajouter(s, passe_bas(_sifflet_a_vapeur(0.45, accord, 0.36, 5091), 2200), 1.42)
    # Le roulement : il grossit jusqu'au passage (5,6 s), et baisse d'un demi-ton en s'éloignant.
    force = np.interp(t, [0, 1.2, 3.2, 5.0, 5.7, 6.6, 8.4, 10.4, d], [0, 0.04, 0.20, 0.80, 1.0, 0.70, 0.22, 0.03, 0]) ** 1.15
    r = np.random.default_rng(5092)
    gronde = passe_bas(r.normal(0, 1, n), 170) * 3.4 + passe_haut(passe_bas(r.normal(0, 1, n), 1500), 200) * 0.55
    s += gronde / np.std(gronde) * 0.20 * force
    doppler = np.interp(t, [0, 5.1, 6.1, d], [1.0, 1.0, 0.90, 0.90])
    ici = 1.6
    k = 0
    while ici < 10.2:                                           # la machine souffle quatre fois par tour de roue
        a = np.interp(ici, t[::800], force[::800])
        pic = 1.0 if k % 4 == 0 else 0.62
        m = int(0.13 * SR)
        bouffee = passe_haut(passe_bas(r.normal(0, 1, m), 2300), 240) * enveloppe(m, 0.008, 0.040, 0, 0.02)
        ajouter(s, bouffee * 0.85 * a * pic, ici)
        if k % 4 in (0, 1):
            ajouter(s, partiels([176, 415, 890], 0.10, 38, 5093 + k % 7) * 0.40 * a, ici + 0.05)
        ici += 0.178 / np.interp(ici, t[::800], doppler[::800])
        k += 1
    # Au passage, il salue ; la note tombe avec lui.
    ajouter(s, _sifflet_a_vapeur(1.9, tuple(1.06 * f for f in accord), 0.62, 5099, 0.13), 4.75)
    # Et les voyageurs soupirent d'une seule voix.
    for j, f in enumerate((233.1, 277.2, 349.2)):
        ph = DEUX_PI * np.cumsum(f * (1 - 0.055 * np.clip((t - 5.6) / 4.0, 0, 1)) * (1 + 0.007 * np.sin(DEUX_PI * 4.6 * t + 2 * j))) / SR
        s += (np.sin(ph) + 0.5 * np.sin(2 * ph) + 0.12 * np.sin(3 * ph)) * 0.050 * np.interp(t, [0, 4.2, 6.2, 7.6, 10.2, d], [0, 0, 0.7, 1.0, 0, 0])
    return voute(s, 2.4, 0.62, 5100)[: int(12.2 * SR)] * np.interp(np.arange(int(12.2 * SR)) / SR, [0, 11.2, 12.2], [1, 1, 0])


# --- L'air des galeries --------------------------------------------------------------------------------------------------------

def ambiance_dessous():
    """Personne, mais pas tout à fait : l'air qui passe, des gouttes qui comptent, un tuyau qui réfléchit (boucle de 28 s)."""
    d = 28.0
    n = int(d * SR)
    r = np.random.default_rng(5110)
    t = np.arange(n) / SR
    air = np.stack([boucle_douce(passe_bas(bruit_rose(n + SR, 5111 + c), 210), 1.0)[:n] for c in (0, 1)], axis=1)
    air /= np.std(air)
    air *= (0.8 + 0.2 * np.sin(DEUX_PI * t / d * 2))[:, None] * 0.030
    s = np.zeros((n, 2))
    fuites = [(880, 1.93, -0.6), (1320, 2.71, 0.5), (1040, 4.37, 0.15)]           # trois fuites, chacune sa mesure
    for k, (haut, pas, cote) in enumerate(fuites):
        tours = max(int(round(d / pas)), 1)
        for i in range(tours):
            if r.random() < 0.16:
                continue
            ou = (i * d / tours + 0.37 * k + r.normal(0, 0.05)) % (d - 0.3)
            poser(s, _goutte(haut * r.uniform(0.94, 1.07), 5120 + i, 0.16 * r.uniform(0.6, 1.0)), ou, cote)
    for ou, f, cote in ((6.4, 92, -0.4), (17.9, 74, 0.6), (18.35, 74, 0.6)):       # le tuyau
        poser(s, partiels([f, f * 2.4, f * 4.1, f * 6.6], 1.2, 5, int(f)) * 0.055, ou, cote)
    return voute(s, 2.6, 0.85, 5130, rond=True) + air


# --- Les musiques ------------------------------------------------------------------------------------------------------------------

_NOMS = {"C": -9, "D": -7, "E": -5, "F": -4, "G": -2, "A": 0, "B": 2}


def _n(nom):
    """« D4 », « Bb3 », « C#5 » : en demi-tons depuis le la 440."""
    return _NOMS[nom[0]] + (1 if "#" in nom else -1 if "b" in nom[1:] else 0) + 12 * (int(nom[-1]) - 4)


def _chant(texte):
    """« D4:1 F4:.5 _:1 » : des notes et leurs temps ; _ se tait."""
    return [(None if mot.split(":")[0] == "_" else _n(mot.split(":")[0]), float(mot.split(":")[1])) for mot in texte.split()]


def _ligne(piste, notes, t0, temps, instrument, force, pan, haut=0, lie=0.92, r=None, ternaire=False):
    """`ternaire` : la seconde croche arrive en retard, comme quelqu'un qui marche sur la pointe des pieds."""
    ici = 0.0
    for n, d in notes:
        fin = ici + d
        if n is not None:
            a, b = (_boite(ici), _boite(fin)) if ternaire else (ici, fin)
            decale = r.uniform(-0.006, 0.006) if r else 0.0
            poser(piste, instrument(note_hz(n + haut), max((b - a) * temps * lie, 0.05), force * (r.uniform(0.90, 1.05) if r else 1.0)), max(0.0, t0 + a * temps + decale), pan)
        ici = fin


def _boite(temps):
    """Le temps ternaire : la demie tombe aux deux tiers."""
    entier = np.floor(temps + 1e-6)
    u = temps - entier
    return entier + (u * 4 / 3 if u <= 0.5 else 2 / 3 + (u - 0.5) * 2 / 3)


def _refermer(piste, secondes):
    """Ce qui dépasse de la fin revient au début : la boucle ne s'entend pas."""
    long = int(round(secondes * SR))
    reste = piste[long:].copy()
    piste = piste[:long]
    piste[: len(reste)] += reste
    return piste


def clarinette(f, duree, force=1.0):
    """Une clarinette basse qui a pris l'humidité : creuse, avec un peu d'air."""
    t = t_(duree)
    e = enveloppe(len(t), 0.030, 5, 0.80, min(0.09, duree * 0.4))
    haut = f * (1 - 0.015 * np.exp(-t * 32)) * (1 + 0.0032 * np.sin(DEUX_PI * 4.9 * t) * np.clip((t - 0.22) * 4, 0, 1))
    ph = DEUX_PI * np.cumsum(haut) / SR
    s = np.zeros_like(t)
    for h, a in ((1, 1.0), (2, 0.06), (3, 0.55), (4, 0.07), (5, 0.36), (7, 0.24), (9, 0.13), (11, 0.07)):
        if h * f < 7000:
            s += a * np.sin(h * ph + 0.4 * h) * e ** (0.7 + 0.16 * h)
    air = passe_haut(passe_bas(np.random.default_rng(9).normal(0, 1, len(t)), 3200), 700) * 0.022 * e
    return (s + air) * force * 0.62


def scie(f, duree, force=1.0):
    """La scie musicale : une seule note qui n'est jamais tout à fait sûre d'elle."""
    t = t_(duree)
    trouve = f * (1 - 0.055 * np.exp(-t * 9))
    haut = trouve * (1 + 0.0125 * np.sin(DEUX_PI * 5.6 * t) * np.clip((t - 0.12) * 5, 0, 1))
    return _chante(haut, (1.0, 0.07, 0.035)) * enveloppe(len(t), min(0.12, duree * 0.3), 6, 0.80, min(0.22, duree * 0.4)) * force * 0.75


def marimba(f, duree, force=1.0):
    """Des lames de bois, ou une rangée de conserves pleines d'eau."""
    t = t_(max(duree, 0.45))
    s = sum(a * np.sin(DEUX_PI * f * h * t) * np.exp(-t * c) for h, a, c in ((1, 1.0, 5.5), (3.93, 0.32, 17), (9.2, 0.12, 40)) if f * h < SR * 0.45)
    return s * enveloppe(len(t), 0.0015, 30, 0, 0.05) * force


def mirliton(f, duree, force=1.0):
    """Une trompette grande comme le pouce, jouée par quelqu'un de sa taille."""
    t = t_(duree)
    haut = f * (1 - 0.05 * np.exp(-t * 48)) * (1 + 0.007 * np.sin(DEUX_PI * 7.2 * t) * np.clip((t - 0.10) * 7, 0, 1))
    s = _chante(haut, (1.0, 0.85, 0.75, 0.55, 0.42, 0.30, 0.20, 0.12))
    s = passe_haut(np.tanh(1.6 * s), 620)
    return s * enveloppe(len(t), 0.014, 3, 0.70, min(0.035, duree * 0.3)) * force * 0.40


def conserve(force=1.0, graine=0, haut=1.0):
    """Un coup sur une boîte de conserve."""
    s = partiels([780 * haut, 1370 * haut, 2210 * haut, 3140 * haut], 0.16, 26, graine)
    n = int(0.012 * SR)
    s[:n] += passe_haut(np.random.default_rng(graine).normal(0, 1, n), 1800) * np.linspace(1, 0, n) * 0.7
    return s * force


def musique_dessous():
    """Les galeries : l'air de la cour du roi, sur la pointe des pieds, avec une fuite d'eau à la batterie (boucle de 80 s)."""
    v = 0.625
    r = np.random.default_rng(1909)                             # l'année du plan des égouts
    mesures = 32
    piste = np.zeros((int((mesures * 4 * v + 4) * SR), 2))
    pizz = lambda fr, d, a: pince(fr, max(d, 0.55), a, 0.34, graine=2)
    gratte = lambda fr, d, a: pince(fr, max(d, 0.4), a, 0.58, graine=4)
    basses = {
        "Dm": "D2:1 _:1 A2:1 _:1", "Dm+": "D2:1 _:1 F2:1 F#2:1", "G": "G2:1 _:1 D2:1 _:1", "A": "A2:1 _:1 E2:1 G#2:1", "Am": "A2:1 _:1 E2:1 _:1",
        "F": "F2:1 _:1 C3:1 _:1", "C": "C2:1 _:1 G2:1 C#2:1", "DA": "D2:1 _:1 A2:1 _:1", "Bb": "Bb2:1 _:1 F2:1 _:1", "Bb+": "Bb2:1 _:1 F2:1 G#2:1",
        "Gm": "G2:1 _:1 D2:1 _:1", "E": "E2:1 _:1 B2:1 _:1", "D.": "D2:1 _:1 _:1 A2:1"}
    accords = {"Dm": "D4 F4 A4", "Dm+": "D4 F4 A4", "G": "D4 G4 B4", "A": "C#4 G4 A4", "Am": "C4 E4 A4", "F": "C4 F4 A4", "C": "C4 E4 G4", "DA": "D4 F4 A4", "Bb": "D4 F4 Bb4",
               "Bb+": "D4 F4 Bb4", "Gm": "D4 G4 Bb4", "E": "D4 G#4 B4", "D.": "D4 F4 A4"}
    suite = (["Dm", "Dm+", "G", "Am", "F", "C", "DA", "Dm"] + ["Bb", "A", "Bb", "Am", "Gm", "Dm", "E", "A"]
             + ["Dm", "Dm+", "G", "Am", "F", "C", "DA", "Dm"] + ["D.", "D.", "D.", "D.", "Bb+", "A", "Dm+", "A"])
    # L'air du titre, le sol en moins, les silences en plus.
    air = ["D3:1 E3:.5 F3:1 G3:.5 _:1", "A3:1.5 D4:1 C4:.5 _:1", "B3:1 A3:.5 G3:1 B3:.5 _:1", "A3:2.5 _:1.5",
           "A3:1 G3:.5 F3:1 A3:.5 _:1", "G3:1 F3:.5 E3:1 C3:.5 _:1", "D3:1 F3:.5 E3:1 C#3:.5 _:1", "D3:2 _:2"]
    reponse = [None, "_:3 F5:.5 E5:.5", None, "_:2.5 E5:.5 C5:.5 A4:.5", None, "_:3 E5:.5 G5:.5", "_:3 A4:.5 C#5:.5", "_:2 D5:.5 A4:.5 F4:.5 D4:.5"]
    soupir = ["D5:3 F5:1", "E5:4", "D5:2 Bb4:2", "C5:3 E5:1", "D5:2 G5:2", "F5:3 E5:1", "D5:2 B4:2", "C#5:2.5 _:1.5"]
    loin = [None, "_:1 A4:.5 A4:.25 A4:.25 D5:1 _:1", None, "_:1 D5:.5 D5:.25 D5:.25 F5:1 _:1"]        # la fanfare, à trois rues d'ici
    for m in range(mesures):
        t0 = m * 4 * v
        partie, i = m // 8, m % 8
        accord = [_n(x) for x in accords[suite[m]].split()]
        _ligne(piste, _chant(basses[suite[m]]), t0, v, pizz, 0.50, -0.08, 0, 1.0, r)
        # La batterie : une goutte sur deux et quatre, une conserve au loin, un tuyau pour finir les phrases.
        for k in (1, 3):
            poser(piste, _goutte(1180 if k == 1 else 1480, 1900 + m * 4 + k, 0.26), t0 + k * v, 0.45 if k == 1 else -0.45)
            if partie in (0, 2):
                for j, n in enumerate(accord):
                    poser(piste, gratte(note_hz(n), 0.22, 0.15), t0 + k * v + 0.008 * j, -0.35)
        if partie >= 1 or i >= 4:
            poser(piste, _goutte(1960, 1950 + m, 0.12), t0 + _boite(2.5) * v, 0.15)
        if partie == 2:
            for k in (0.5, 1.5, 2.5, 3.5):
                poser(piste, passe_haut(caisse(0.035, 0.10, 2000 + m * 8 + int(k * 2), 9000), 3000), t0 + _boite(k) * v, 0.3)
        if i == 7:
            poser(piste, partiels([147, 352, 604, 980], 1.0, 6.5, 2100 + m) * 0.20, t0 + 3 * v, 0.6)
        if partie == 0:
            _ligne(piste, _chant(air[i]), t0, v, clarinette, 0.46, 0.05, 0, 0.90, r, True)
            if reponse[i]:
                _ligne(piste, _chant(reponse[i]), t0, v, marimba, 0.26, 0.40, 0, 1.0, r, True)
        elif partie == 1:
            _ligne(piste, _chant(soupir[i]), t0, v, scie, 0.30, 0.20, 0, 1.0, None)
            montee = [accord[0], accord[1], accord[2], accord[1] + 12, accord[2], accord[1]]
            for k in range(6):
                poser(piste, marimba(note_hz(montee[k]), 0.5, 0.17 if k else 0.24), t0 + k * (4 * v / 6) + r.uniform(-0.004, 0.004), -0.5 + 0.17 * k)
        elif partie == 2:
            _ligne(piste, _chant(air[i]), t0, v, marimba, 0.42, 0.25, 12, 1.0, r, True)
            _ligne(piste, _chant(air[i]), t0, v, clarinette, 0.26, -0.30, 0, 0.55, r, True)
            if reponse[i]:
                _ligne(piste, _chant(reponse[i]), t0, v, flute, 0.16, 0.10, 0, 0.8, r, True)
        else:
            if i < 4 and loin[i]:
                lointain = np.zeros((int(5 * v * SR), 2))
                _ligne(lointain, _chant(loin[i]), 0.0, v, mirliton, 0.5, 0.0, 0, 0.8, r)
                lointain = np.stack([passe_bas(lointain[:, c], 1500) for c in (0, 1)], axis=1)
                a = int(t0 * SR)
                piste[a:a + len(lointain)] += voute(lointain, 1.8, 0.9, 1910)[: len(lointain)] * 0.30
            if i >= 4:
                _ligne(piste, _chant(["F3:1.5 D3:1 F3:.5 _:1", "E3:1.5 C#3:1 E3:.5 _:1", "D3:1 F3:.5 A3:1 D4:.5 _:1", "C#4:1 A3:.5 G3:1 E3:.5 C#3:1"][i - 4]), t0, v, clarinette, 0.42, 0.05, 0, 0.88, r, True)
    piste = _refermer(piste, mesures * 4 * v)
    return voute(piste, 1.9, 0.34, 1911, rond=True)


def fanfare_des_rats():
    """L'harmonie royale du dessous : trois mirlitons, un tuba emprunté, deux conserves. Un air à eux, puis le nôtre, de mémoire (29 s)."""
    v = 60.0 / 132.0
    r = np.random.default_rng(132)
    marche = ["C5:.5 C5:.25 C5:.25 F5:1 F5:1 A5:1", "G5:.5 F5:.5 E5:.5 F5:.5 G5:1 C5:1", "C5:.5 C5:.25 C5:.25 G5:1 G5:1 Bb5:1", "A5:.5 G5:.5 F5:.5 G5:.5 A5:2",
              "C6:1 A5:.5 F5:.5 D6:1 Bb5:1", "C6:1 A5:.5 F5:.5 A5:1 C5:1", "D5:.5 E5:.5 F5:.5 D5:.5 C5:1 E5:1", "F5:1 C5:.5 C5:.5 F5:1 _:1",
              "F5:1 G5:.5 A5:1 Bb5:.5 _:1", "C6:1.5 F6:1 Eb6:.5 _:1", "D6:1 C6:.5 Bb5:1 D6:.5 _:1", "C6:3 _:1",
              "C6:1 Bb5:.5 A5:1 C6:.5 _:1", "Bb5:1 A5:.5 G5:1 C5:.5 _:1", "D5:.5 F5:.5 E5:.5 G5:.5 F5:.5 A5:.5 G5:.5 B5:.5", "F5:1 C5:.25 C5:.25 C5:.5 F5:1 _:1"]
    sous = ["F", "C", "C", "F", "Bb", "F", "C", "F", "F", "F", "Bb", "F", "F", "C", "C", "F"]
    basse = {"F": ("F2", "C3", "A3 C4 F4"), "C": ("C3", "G2", "Bb3 C4 E4"), "Bb": ("Bb2", "F2", "Bb3 D4 F4")}
    tierce = {"F": 4, "C": 3, "Bb": 4}
    n = len(marche)
    piste = np.zeros((int((n * 4 * v + 3) * SR), 2))
    for m in range(n):
        t0 = m * 4 * v
        a, b, accord = basse[sous[m]]
        for k, nom in ((0, a), (2, b)):
            poser(piste, tuba(note_hz(_n(nom) + 12), v * 0.72, 0.42), t0 + k * v, 0.0)
            poser(piste, tambour(96, 0.36, 1320 + m * 4 + k), t0 + k * v, -0.1)
        for k in (1, 3):
            for j, nom in enumerate(accord.split()):
                poser(piste, mirliton(note_hz(_n(nom)), v * 0.36, 0.13), t0 + k * v, -0.45 + 0.1 * j)
            poser(piste, conserve(0.42, 1340 + k, 1.0), t0 + k * v, 0.25)
            poser(piste, grelots(0.22, 1350 + m * 4 + k), t0 + k * v, 0.4)
        for k in ((2.5, 2.75) if m % 2 == 0 else (0.5, 1.5, 2.5, 3.25, 3.5, 3.75)):
            poser(piste, conserve(0.20, 1360 + int(k * 4), 1.32), t0 + k * v, 0.35)
        _ligne(piste, _chant(marche[m]), t0, v, mirliton, 0.52, 0.05, 0, 0.80, r)
        _ligne(piste, [(x if x is None else x - tierce[sous[m]], d) for x, d in _chant(marche[m])], t0 + 0.012, v, mirliton, 0.26, 0.45, 0, 0.72, r)
        if m >= 8:
            _ligne(piste, _chant(marche[m]), t0, v, marimba, 0.16, -0.4, 12, 1.0, r)
    # Le troisième mirliton se trompe une fois par tour. C'est le neveu.
    poser(piste, mirliton(note_hz(_n("F#5")), v * 1.5, 0.30), 11 * 4 * v + 0.05, 0.6)
    return _refermer(piste, n * 4 * v)


def musique_descente():
    """La descente : un galop d'accordéon qui a perdu ses freins, et qui monte d'un ton quand il n'y a plus d'espoir (boucle de 51 s)."""
    v = 0.40
    r = np.random.default_rng(54)
    a_ = ["D5:.5 A4:.25 D5:.25 F5:.5 E5:.5", "D5:.5 C#5:.5 D5:.5 A4:.5", "Bb4:.5 D5:.25 Bb4:.25 G4:.5 Bb4:.5", "A4:1 C#5:.5 E5:.5",
          "D5:.5 A4:.25 D5:.25 F5:.5 A5:.5", "G5:.5 F5:.25 E5:.25 C5:.5 E5:.5", "F5:.5 E5:.25 D5:.25 C#5:.5 E5:.5", "D5:1 _:1"]
    sa = ["Dm", "Dm", "Gm", "A", "Dm", "C", "A", "Dm"]
    b_ = ["F5:.5 F5:.25 G5:.25 A5:.5 F5:.5", "G5:.5 G5:.25 A5:.25 Bb5:.5 G5:.5", "A5:.5 A5:.25 Bb5:.25 C6:.5 A5:.5", "Bb5:.5 A5:.25 G5:.25 F5:.5 E5:.5",
          "D5:.25 E5:.25 F5:.25 G5:.25 A5:.5 F5:.5", "Bb5:.5 G5:.5 D5:.5 G5:.5", "A5:.25 G5:.25 F5:.25 E5:.25 C#5:.5 E5:.5", "A4:.5 A4:.25 A4:.25 A4:1"]
    sb = ["F", "C", "F", "Bb", "Dm", "Gm", "A", "A"]
    c_ = ["C5:1.5 A4:.5", "F5:2", "E5:.5 F5:.5 G5:1", "C5:2", "C5:1.5 E5:.5", "G5:2", "Bb5:.5 A5:.5 G5:1", "A5:2",
          "C5:1.5 A4:.5", "F5:2", "A5:.5 G5:.5 F5:1", "D5:2", "Bb4:1 D5:1", "C#5:1 E5:1", "D5:.5 F5:.5 A5:.5 D6:.5", "C#6:2"]
    sc = ["F", "F", "C", "C", "C", "C", "C", "F", "F", "F", "F", "Bb", "Gm", "A", "Dm", "A"]
    parties = [(a_, sa, "seul", 0), (a_, sa, "tous", 0), (b_, sb, "tous", 0), (a_, sa, "tous", 0), (c_, sc, "cuivres", 0), (a_, sa, "tous", 2), (b_, sb, "tous", 2)]
    basse = {"Dm": ("D2", "A2", "A3 D4 F4"), "Gm": ("G2", "D2", "Bb3 D4 G4"), "A": ("A2", "E2", "A3 C#4 G4"), "C": ("C3", "G2", "Bb3 C4 E4"), "F": ("F2", "C3", "A3 C4 F4"), "Bb": ("Bb2", "F2", "Bb3 D4 F4")}
    # Pour finir, quatre mesures qui redescendent l'escalier jusqu'au premier ton, un pied après l'autre.
    marches = ["B4:.5 D#5:.5 F#5:.5 A5:.5", "Bb4:.5 D5:.5 F5:.5 G#5:.5", "A4:.5 C#5:.5 E5:.5 G5:.5", "A5:.25 G5:.25 F5:.25 E5:.25 D5:.25 C#5:.25 B4:.25 A4:.25"]
    n = sum(len(p[0]) for p in parties) + len(marches)
    piste = np.zeros((int((n * 2 * v + 3) * SR), 2))
    ligne = lambda notes, t0, instrument, force, pan, haut=0, lie=0.86: _ligne(piste, notes, t0, v, instrument, force, pan, haut, lie, r)

    def fond(m, t0, accord, haut, force):
        a, b, notes = basse[accord]
        for k, nom in ((0, a), (1, b)):
            poser(piste, tuba(note_hz(_n(nom) + haut), v * 0.62, 0.27 * force), t0 + k * v, -0.05)
            poser(piste, tambour(84, 0.24 * force, 540 + m * 2 + k), t0 + k * v, 0.0)
            for j, x in enumerate(notes.split()):
                poser(piste, accordeon(note_hz(_n(x) + haut + 12), v * 0.30, 0.085 * force), t0 + (k + 0.5) * v, -0.45 + 0.1 * j)
            poser(piste, passe_haut(caisse(0.07, 0.34 * force, 560 + m * 2 + k, 7500), 900), t0 + (k + 0.5) * v, 0.25)
            for q in (0.25, 0.75):
                poser(piste, passe_haut(caisse(0.03, 0.12 * force, 580 + m * 4 + int(q * 4) + k, 9000), 2200), t0 + (k + q) * v, 0.35)

    m = 0
    for chant, sous, facon, haut in parties:
        for i, mesure in enumerate(chant):
            t0 = m * 2 * v
            notes = _chant(mesure)
            fond(m, t0, sous[i], haut, 0.8 if facon == "seul" else 1.0)
            if facon in ("seul", "tous"):
                ligne(notes, t0, accordeon, 0.44, 0.10, haut)
            if facon == "tous":
                ligne(notes, t0, lambda fr, d, a: pince(fr, max(d, 0.18), a, 0.78, graine=3), 0.62, -0.30, haut)
                ligne(notes, t0, flute, 0.24, 0.30, haut + 12, 0.75)
                if i % 2 == 1:
                    poser(piste, cuivre(note_hz(_n(basse[sous[i]][2].split()[2]) + haut + 12), v * 0.5, 0.20), t0 + 1.5 * v, 0.5)
            if facon == "cuivres":
                ligne(notes, t0, cuivre, 0.50, -0.05, haut, 0.93)
                ligne([(x if x is None else x - 5, d) for x, d in notes], t0, cuivre, 0.20, 0.35, haut, 0.93)
                montee = [_n(x) + 12 for x in basse[sous[i]][2].split()]
                for k in range(8):
                    poser(piste, accordeon(note_hz(montee[(0, 1, 2, 1, 0, 1, 2, 1)[k]]), v * 0.2, 0.13), t0 + k * v / 4, 0.4)
            if i == len(chant) - 1:                                  # un roulement, et on repart
                for k in range(6):
                    poser(piste, tambour(150, 0.12 + 0.05 * k, 600 + k), t0 + (1.25 + k / 8.0) * v, 0.1)
            m += 1
    for i, mesure in enumerate(marches):
        t0 = m * 2 * v
        ligne(_chant(mesure), t0, accordeon, 0.42, 0.10)
        ligne(_chant(mesure), t0, flute, 0.22, -0.3, 12)
        poser(piste, tuba(note_hz(_n(("B2", "Bb2", "A2", "A2")[i])), v * 1.6, 0.30), t0, -0.05)
        for k in range(8):
            poser(piste, tambour(120, 0.14 + 0.035 * i + 0.01 * k, 620 + k), t0 + k * v / 4, 0.0)
        m += 1
    piste = _refermer(piste, n * 2 * v)
    return voute(piste, 1.0, 0.20, 541, rond=True)


def goutte_de_grotte(k):
    """Une goutte dans un seau, sous une voûte de carton-pierre (la grotte de la Baumette, v56)."""
    return voute(_goutte((880, 1010, 790, 940)[k], 60 + k), 0.9, 0.30, 90 + k)


def liste():
    """[nom, fabrique, stéréo, filtres], comme dans fabriquer_sons.py."""
    return [("plaque", plaque, False, None), ("plaque_coincee", plaque_coincee, False, None), ("rats", rats, False, "volume=0.6"), ("vanne", vanne, False, None),
            ("eau_lointaine", eau_lointaine, False, None), ("crue", crue, False, None), ("gras", gras, False, None), ("glop", glop, False, None), ("canard", canard, False, "volume=0.6"),
            ("toc_vitre", toc_vitre, False, None), ("boule", boule, False, None), ("train_fantome", train_fantome, False, None), ("ambiance_dessous", ambiance_dessous, True, "volume=0.8"),
            ("musique_dessous", musique_dessous, True, "volume=0.62"), ("fanfare_des_rats", lambda: np.mean(fanfare_des_rats(), axis=1), False, None), ("musique_descente", musique_descente, True, "volume=0.9")] + [
            ("pas_eau_%d" % k, lambda k=k: pas_dans_l_eau(k), False, None) for k in range(4)] + [
            ("goutte_%d" % k, lambda k=k: goutte_de_grotte(k), False, "volume=0.7") for k in range(4)]
