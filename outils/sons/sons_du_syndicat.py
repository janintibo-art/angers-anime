"""Les bruits de la quête 8 (v60) : quatre roucoulements pour le concours, un envol de pigeons, le maillet de la juge.
Tout est fabriqué par synthèse, comme le reste (fabriquer_sons.py, qui l'appelle).

    python3 outils/sons/fabriquer_sons.py sons envol maillet roucoule_0
"""
import numpy as np

from fabriquer_sons import SR, ajouter, partiels, passe_bas, passe_haut, t_
from sons_des_amis import _bois, _silence, _souffle
from sons_du_dessous import voute

DEUX_PI = 2 * np.pi


def _gorge(duree, de, vers, roule=0.0, profond=0.0, bosse=0.0, graine=0):
    """Une gorge de pigeon : une flûte ronde, un peu d'air, et parfois un r qui roule."""
    t = t_(duree)
    u = t / duree
    f = de + (vers - de) * u + bosse * np.sin(np.pi * u)
    ph = DEUX_PI * np.cumsum(f) / SR
    s = np.sin(ph) + 0.34 * np.sin(2 * ph) + 0.14 * np.sin(3 * ph) + 0.05 * np.sin(4 * ph)
    s += 0.30 * np.sin(ph / 2) * (roule > 0)
    if roule:
        s *= 1 - profond * (0.5 + 0.5 * np.sin(DEUX_PI * roule * t))
    air = passe_haut(passe_bas(np.random.default_rng(graine).normal(0, 1, len(t)), 1500), 350)
    s += 0.10 * air
    return s * np.minimum(1, u / 0.12) * np.minimum(1, (1 - u) / 0.22) ** 0.8


def roucoule(k):
    """0 « Rou », rond et posé ; 1 « Crou », qui descend ; 2 « Rrrou », qui roule ; 3 « Cou ! », bref et haut."""
    if k == 0:
        s = _gorge(0.42, 392, 392, bosse=26, graine=6000)
    elif k == 1:
        s = _silence(0.46)
        ajouter(s, passe_bas(np.random.default_rng(6001).normal(0, 1, int(0.03 * SR)), 2600) * np.linspace(1, 0, int(0.03 * SR)) * 0.8, 0.0)
        ajouter(s, _gorge(0.43, 370, 247, graine=6002), 0.02)
    elif k == 2:
        s = _gorge(0.80, 294, 330, roule=21, profond=0.88, bosse=30, graine=6003)
    else:
        s = _gorge(0.30, 440, 640, graine=6004)
    return voute(s, 0.5, 0.10, 6010 + k)[:int((len(s) / SR + 0.25) * SR)]


def envol():
    """Une vingtaine de pigeons partent d'un coup : les ailes claquent, puis sifflent en s'éloignant."""
    s = _silence(2.4)
    r = np.random.default_rng(6020)
    for oiseau in range(18):
        debut, cadence, force = 0.02 + r.exponential(0.16), r.uniform(9, 13), r.uniform(0.35, 1.0)
        for k in range(int(r.integers(7, 15))):
            n = int(0.045 * SR)
            aile = _souffle(0.045, 260, r.uniform(2200, 4200), 6100 + oiseau * 20 + k) * np.sin(np.pi * np.arange(n) / n) ** 1.5
            claque = partiels([r.uniform(500, 900), r.uniform(1300, 1900)], 0.025, 120, 6500 + k) * (0.5 if k < 4 else 0.12)
            ou = debut + k / cadence * (1 - 0.012 * k)
            if ou < 2.2:
                ajouter(s, aile * force * 0.90 ** k, ou)
                ajouter(s, claque * force * 0.5, ou)
    air = _souffle(1.8, 500, 2600, 6021)
    ajouter(s, air * np.sin(np.pi * np.arange(len(air)) / len(air)) ** 2 * 0.10, 0.1)
    return s


def maillet():
    """Trois coups de maillet, secs et vexés."""
    s = _silence(1.5)
    for ou, force in ((0.0, 0.8), (0.24, 0.7), (0.56, 1.0)):
        ajouter(s, _bois(270, force, 6030 + int(ou * 10), 26.0), ou)
    return voute(s, 0.6, 0.14, 6040)[:int(1.6 * SR)]


def liste():
    """[nom, fabrique, stéréo, filtres], comme dans fabriquer_sons.py."""
    return [("envol", envol, False, None), ("maillet", maillet, False, None)] + [
        ("roucoule_%d" % k, lambda k=k: roucoule(k), False, None) for k in range(4)]
