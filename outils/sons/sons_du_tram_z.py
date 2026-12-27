"""Les bruits de la quête 7 (v59) : le roulement du Tram Z vu du dedans, son vieux composteur, ses portes, son frein et sa mauvaise
humeur. Tout est fabriqué par synthèse, comme le reste (fabriquer_sons.py, qui l'appelle).

    python3 outils/sons/fabriquer_sons.py sons tram_z_roule composteur
"""
import numpy as np

from fabriquer_sons import SR, ajouter, cliquetis, cloche, note_hz, partiels, passe_bas, passe_haut, t_
from sons_des_amis import _silence, _souffle
from sons_du_dessous import voute

DEUX_PI = 2 * np.pi


def tram_z_roule():
    """Sous le plancher : un moteur qui chante bas, et les joints des rails deux par deux. La boucle dure quatre temps de la musique."""
    n = int(round(SR * 8 * 60 / 112))
    t = np.arange(n) / SR
    tour = lambda f: round(f * n / SR) * SR / n                    # un nombre entier de tours : la boucle se referme
    r = np.random.default_rng(1896)
    s = np.zeros(n)
    for f, force in ((52, 0.50), (104, 0.34), (156, 0.16), (311, 0.07), (622, 0.03)):
        s += force * np.sin(DEUX_PI * tour(f) * t + 0.5 * np.sin(DEUX_PI * tour(0.47) * t))
    b = np.fft.rfft(r.normal(0, 1, n))                             # un souffle qui boucle : on le façonne en fréquences
    f = np.fft.rfftfreq(n, 1 / SR)
    b *= 1 / (1 + (f / 260) ** 2) * (f > 40)
    b = np.fft.irfft(b, n)
    s += 0.42 * b / np.max(np.abs(b)) * (0.8 + 0.2 * np.sin(DEUX_PI * tour(0.94) * t))
    temps = 60 / 112
    for k in range(8):
        for ecart, force in ((0.0, 1.0), (0.13, 0.7)):
            coup = partiels([88, 141, 236, 510], 0.24, 22, 60 + k) * 0.55 * force + passe_bas(r.normal(0, 1, int(0.24 * SR)), 700)[:int(0.24 * SR)] * np.exp(-t_(0.24) / 0.02) * 0.6 * force
            i = (int((k + 0.02) * temps * SR + ecart * SR) + np.arange(len(coup))) % n
            np.add.at(s, i, coup)
    return s


def composteur():
    """KA-CHONK, une dent, un ressort, et la petite cloche qui a l'air contente."""
    s = _silence(1.5)
    ajouter(s, cliquetis([0.0, 0.05, 0.09, 0.13], 5930, 2400)[:int(0.3 * SR)] * 0.35, 0.02)
    ajouter(s, partiels([120, 233, 402, 870], 0.30, 16, 5931) * 0.9, 0.20)
    ajouter(s, passe_haut(np.random.default_rng(5932).normal(0, 1, int(0.03 * SR)), 1800) * np.linspace(1, 0, int(0.03 * SR)) * 0.7, 0.20)
    ajouter(s, partiels([310, 640, 1210], 0.22, 20, 5933) * 0.45, 0.34)
    for k in range(5):
        ajouter(s, partiels([900 - 60 * k, 1730 - 90 * k], 0.09, 40, 5934 + k) * 0.16 * 0.8 ** k, 0.40 + 0.045 * k)
    for demi, debut in ((22, 0.62), (29, 0.74)):
        ajouter(s, cloche(note_hz(demi), 1.1, 0.34), debut)
    return voute(s, 0.7, 0.16, 5940)[:int(1.9 * SR)]


def tram_z_porte():
    """Les deux battants se plient, un soupir d'air, un claquement de bois."""
    s = _silence(1.7)
    air = _souffle(0.75, 900, 5200, 5950)
    ajouter(s, air * np.linspace(1, 0, len(air)) ** 1.5 * 0.7, 0.0)
    ajouter(s, cliquetis(sorted(np.random.default_rng(5951).uniform(0, 0.55, 16)), 5952, 1500)[:int(0.75 * SR)] * 0.22, 0.12)
    ajouter(s, partiels([96, 188, 330, 610], 0.35, 14, 5953) * 0.9, 0.78)
    ajouter(s, partiels([150, 420], 0.20, 24, 5954) * 0.4, 0.90)
    return voute(s, 0.8, 0.2, 5955)[:int(1.8 * SR)]


def tram_z_frein():
    """Un long miaulement de rail, qui descend, puis « tchhh »."""
    d = 2.4
    t = t_(d)
    f = np.interp(t, [0, 1.6, d], [1480, 1320, 760]) * (1 + 0.004 * np.sin(DEUX_PI * 6.1 * t))
    ph = DEUX_PI * np.cumsum(f) / SR
    s = (np.sin(ph) + 0.4 * np.sin(2.01 * ph) + 0.2 * np.sin(2.98 * ph)) * 0.16 * np.sin(np.pi * np.clip(t / d, 0, 1)) ** 0.8
    res = _silence(3.6)
    ajouter(res, s, 0.0)
    air = _souffle(0.9, 1200, 6500, 5960)
    ajouter(res, air * np.linspace(1, 0, len(air)) ** 2 * 0.6, 2.25)
    ajouter(res, partiels([82, 160, 310], 0.4, 12, 5961) * 0.7, 2.20)
    return voute(res, 1.2, 0.25, 5962)[:int(3.6 * SR)]


def tram_z_bougon():
    """Un tram vexé : son avertisseur fait la lippe, deux notes qui baissent."""
    s = _silence(1.1)
    for demi, debut, d in ((-7, 0.0, 0.26), (-13, 0.30, 0.55)):
        t = t_(d)
        f = note_hz(demi) * (1 - 0.10 * (t / d) ** 2)
        ph = DEUX_PI * np.cumsum(f) / SR
        k = sum(a * np.sin(h * ph) for h, a in enumerate((0.6, 1, 0.7, 0.5, 0.3, 0.2, 0.12), 1))
        ajouter(s, k * 0.30 * np.minimum(1, t / 0.02) * np.minimum(1, (d - t) / 0.08), debut)
    return voute(s, 0.6, 0.15, 5970)[:int(1.3 * SR)]


def liste():
    """[nom, fabrique, stéréo, filtres], comme dans fabriquer_sons.py."""
    return [("tram_z_roule", tram_z_roule, False, None), ("composteur", composteur, False, None), ("tram_z_porte", tram_z_porte, False, None),
            ("tram_z_frein", tram_z_frein, False, None), ("tram_z_bougon", tram_z_bougon, False, None)]
