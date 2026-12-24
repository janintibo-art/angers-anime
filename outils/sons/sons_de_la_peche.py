"""Les sons de la pêche (v50) : la canne qui fouette l'air, le moulinet qui ramène, le frein qui chante quand le poisson
tire. Tout est fabriqué par synthèse, comme le reste (fabriquer_sons.py, qui l'appelle). Le plouf et les grelots existaient.

    python3 outils/sons/fabriquer_sons.py sons lancer moulinet frein      (seulement ces sons-là)
"""
import numpy as np

from fabriquer_sons import SR, ajouter, cliquetis, passe_bas, passe_haut, t_

DEUX_PI = 2 * np.pi


def lancer():
    """Le scion fend l'air, puis le fil se dévide."""
    r = np.random.default_rng(5001)
    t = t_(0.42)
    souffle = r.normal(0, 1, len(t))
    # Un sifflement qui monte puis retombe : deux bandes de bruit que l'on croise.
    grave = passe_bas(passe_haut(souffle, 500), 1600)
    aigu = passe_bas(passe_haut(souffle, 1800), 5200)
    u = t / 0.42
    s = (grave * (1 - u) + aigu * np.sin(np.pi * u) ** 1.5 * 1.4) * np.sin(np.pi * np.clip(u * 1.25, 0, 1)) ** 2
    fil = cliquetis(list(np.arange(0.16, 0.56, 0.014)), 5002, 5200)
    sortie = np.zeros(int(0.95 * SR))
    ajouter(sortie, s * 0.8, 0.0)
    ajouter(sortie, fil[:int(0.75 * SR)] * np.linspace(0.20, 0.0, int(0.75 * SR)), 0.14)
    return sortie


def moulinet():
    """Neuf crans de manivelle."""
    s = cliquetis([0.012 + 0.031 * k for k in range(9)], 5003, 4200)
    return s[:int(0.36 * SR)]


def frein():
    """Le poisson part : le frein chante, de plus en plus vite, puis se calme."""
    instants, ici = [], 0.01
    while ici < 0.62:
        u = ici / 0.62
        instants.append(ici)
        ici += 0.009 + 0.016 * abs(u - 0.35) ** 1.3
    s = cliquetis(instants, 5004, 6200)[:int(0.72 * SR)]
    t = t_(len(s) / SR)
    chant = np.sin(DEUX_PI * np.cumsum(2100 + 700 * np.sin(np.pi * np.clip(t / 0.62, 0, 1))) / SR) * np.sin(np.pi * np.clip(t / 0.62, 0, 1)) ** 2
    return s + chant * 0.05


def liste():
    """[nom, fabrique, stéréo, filtres], comme dans fabriquer_sons.py."""
    return [("lancer", lancer, False, None), ("moulinet", moulinet, False, None), ("frein", frein, False, None)]
