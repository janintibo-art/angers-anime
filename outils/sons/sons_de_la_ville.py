"""Les bruits de la ville : ce qu'on entend quand la musique se tait. Oiseaux, cloches, terrasses, fleuve, vent, portes, pas.

    python3 outils/sons/sons_de_la_ville.py sons
    python3 outils/sons/sons_de_la_ville.py sons merle volee pas_herbe      (seulement ces sons-là, avec toutes leurs prises)

Ici, tout est calculé : c'est la version qui marche sans rien télécharger, et celle des bruits qu'aucun enregistrement libre ne
donne (les fils de la tenture, les siècles qui passent). Depuis la v49, la plupart des autres viennent de vrais enregistrements :
voir vrais_sons.py, à lancer après celui-ci. Le brouhaha des terrasses mêle les voix de synthèse des habitants (sons/gens), trop
nombreuses pour qu'on y comprenne quelque chose. Avec BANQUES=/chemin/des/banques, la musique aux fenêtres et les grelots du
bouffon prennent les vrais instruments (outils/musique/LISEZ_MOI.txt).
Chaque bruit a plusieurs prises (merle_0, merle_1…) : le jeu ne joue jamais deux fois de suite la même (scripts/sons.gd).
"""
import glob
import json
import os
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from scipy.signal import fftconvolve

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "musique"))
import lutherie as L  # noqa: E402
import studio as S  # noqa: E402
from lutherie import SR, bords, choc, partiels, passe, peau, t_  # noqa: E402

ICI = os.path.dirname(os.path.abspath(__file__))
BANQUES, CACHE = os.environ.get("BANQUES", ""), os.environ.get("CACHE", "/tmp/lutherie")


# --- Outils ---------------------------------------------------------------------------------------------

def hasard(graine):
    return np.random.default_rng(graine)


def poser(s, x, ou, force=1.0):
    i = max(int(ou * SR), 0)
    x = x[:max(len(s) - i, 0)]
    s[i:i + len(x)] += x * force


def rose(n, r):
    x = np.fft.rfft(r.normal(0, 1, n))
    x /= np.sqrt(np.maximum(np.fft.rfftfreq(n, 1 / SR), 20))
    y = np.fft.irfft(x, n)
    return y / np.std(y)


def houle(n, r, vitesse, bas=0.0, haut=1.0):
    """Une courbe qui va et vient sans se répéter, entre `bas` et `haut` ; `vitesse` en battements par seconde."""
    m = max(int(n / SR * vitesse) + 4, 4)
    y = np.interp(np.linspace(0, m - 1, n), np.arange(m), r.uniform(0, 1, m))
    k = max(int(SR / vitesse / 3), 1)
    y = np.convolve(np.pad(y, (k, k), "edge"), np.hanning(2 * k + 1) / np.sum(np.hanning(2 * k + 1)), "valid") if k < 20000 else y
    return bas + (haut - bas) * y


def boucler(x, fondu=2.0):
    """La fin se fond dans le début, à force égale : la boucle ne s'entend pas."""
    n = int(fondu * SR)
    a = np.linspace(0, np.pi / 2, n)
    a = a[:, None] if x.ndim == 2 else a
    y = x[:-n].copy()
    y[:n] = x[:n] * np.sin(a) + x[-n:] * np.cos(a)
    return y


def loin(x, metres, salle="plein_air", part=0.35):
    """Le même son, plus loin : l'air mange l'aigu, et les façades répondent."""
    y = passe(np.concatenate([x, np.zeros(int(1.2 * SR))]), "low", 16000.0 / (1.0 + metres / 22.0), 1)
    e = S.echo(salle)[:, 0]
    return y * (1 - 0.4 * part) + fftconvolve(y, e)[:len(y)] * part


def grince(duree, hauteur, r, bosses=((700, 5), (1500, 6), (2900, 7)), saccade=0.35):
    """Du bois ou une corde qui frotte et lâche, frotte et lâche."""
    n = int(duree * SR)
    f = hauteur(np.linspace(0, 1, n)) * (1 + saccade * (houle(n, r, 9) - 0.5))
    x = np.mod(np.cumsum(f) / SR, 1.0)
    x = np.where(np.diff(x, prepend=0) < 0, 1.0, 0.0) * r.uniform(0.5, 1.0, n)
    y = sum(passe(x, "band", [b * (1 - 0.5 / q), b * (1 + 0.5 / q)], 1) for b, q in bosses)
    return bords(y / (np.max(np.abs(y)) + 1e-9), 0.03, 0.05)


def bulle(f, r, longue=0.05):
    """Une bulle : une note minuscule qui monte."""
    t = t_(longue)
    return np.sin(2 * np.pi * np.cumsum(f * (1 + r.uniform(4, 11) * t)) / SR) * np.exp(-t * 4.5 / longue) * np.minimum(1, t / 0.002)


def siffle(points, duree, rangs=(1.0, 0.08, 0.02), monte=0.008, tombe=0.02, trille=(0.0, 0.0), rauque=0.0, r=None):
    """Une note d'oiseau : sa hauteur suit les points (moment, fréquence) ; `trille` : (battements par seconde, écart)."""
    t = t_(duree)
    f = np.interp(t / duree, [p[0] for p in points], [p[1] for p in points])
    k = int(0.004 * SR)
    f = np.convolve(np.pad(f, (k, k), "edge"), np.ones(2 * k + 1) / (2 * k + 1), "valid")
    if trille[0]:
        f = f * (1 + trille[1] * np.sin(2 * np.pi * trille[0] * t))
    phase = 2 * np.pi * np.cumsum(f) / SR
    y = sum(g * np.sin((i + 1) * phase) for i, g in enumerate(rangs))
    if rauque and r is not None:
        y = np.tanh(1.6 * y * (1 + rauque * passe(r.normal(0, 1, len(t)), "band", [40, 160], 1) * 6))
    return y * np.minimum(1, t / monte) * np.clip((duree - t) / tombe, 0, 1)


def voyelle(points, duree, bouches, r, souffle=0.05, rangs=26, monte=0.02, tombe=0.06):
    """Une gorge : sa hauteur suit `points`, sa bouche passe d'une forme à l'autre (moment, ((fréquence, largeur, force)…))."""
    t = t_(duree)
    u = t / duree
    f = np.interp(u, [p[0] for p in points], [p[1] for p in points])
    phase = 2 * np.pi * np.cumsum(f) / SR
    y = np.zeros(len(t))
    ou = [b[0] for b in bouches]
    formes = [[np.interp(u, ou, [b[1][k][j] for b in bouches]) for j in range(3)] for k in range(len(bouches[0][1]))]
    for k in range(1, rangs):
        fk = f * k
        if fk.min() > 12000:
            break
        y += sum(g * np.exp(-0.5 * ((fk - c) / l) ** 2) for c, l, g in formes) * np.sin(k * phase + k) / k ** 0.25
    y /= np.max(np.abs(y)) + 1e-9
    c = formes[1][0].mean()
    y += souffle * passe(r.normal(0, 1, len(t)), "band", [c * 0.6, c * 1.8], 1) * 2
    return y * np.minimum(1, t / monte) * np.clip((duree - t) / tombe, 0, 1)


def rogner(s):
    """Coupe le silence des deux bouts."""
    f = np.max(np.abs(s), axis=1) if s.ndim == 2 else np.abs(s)
    ou = np.nonzero(f > f.max() * 0.004)[0]
    return bords(s[max(ou[0] - 60, 0):ou[-1] + int(0.02 * SR)].copy(), 0.001, 0.02) if s.ndim == 1 else s[max(ou[0] - 60, 0):ou[-1] + 1].copy()


# --- Les oiseaux ------------------------------------------------------------------------------------------

def merle(g):
    """Une phrase flûtée, qui prend son temps, et un gribouillis aigu pour finir."""
    r = hasard(100 + g)
    s, t, base = np.zeros(int(4.5 * SR)), 0.02, r.uniform(1650, 2050)
    for _ in range(int(r.integers(4, 7))):
        d, f = r.uniform(0.12, 0.36), base * r.choice([0.84, 0.94, 1.0, 1.12, 1.26, 1.34])
        forme = [[(0, f), (1, f)], [(0, f * 0.86), (0.3, f), (1, f * 0.97)], [(0, f * 1.12), (1, f * 0.88)], [(0, f), (0.5, f * 1.18), (1, f * 0.95)]][int(r.integers(4))]
        poser(s, siffle(forme, d, (1.0, 0.13, 0.04), 0.02, 0.04, (28.0 * (r.random() < 0.25), 0.03)), t, r.uniform(0.7, 1.0))
        t += d + r.uniform(0.02, 0.11)
    for _ in range(int(r.integers(4, 9))):
        d, f = r.uniform(0.03, 0.07), r.uniform(4200, 6800)
        poser(s, siffle([(0, f), (0.5, f * r.uniform(0.75, 1.3)), (1, f * r.uniform(0.8, 1.2))], d, (1.0, 0.05)), t, r.uniform(0.10, 0.26))
        t += d + r.uniform(0.005, 0.03)
    return s


def mesange(g):
    """Ti-tu, ti-tu, ti-tu : une petite pompe à vélo qui grince juste."""
    r = hasard(200 + g)
    s, t = np.zeros(int(3 * SR)), 0.02
    haut, bas, d = r.uniform(4600, 5200), r.uniform(3400, 3800), r.uniform(0.08, 0.10)
    for _ in range(int(r.integers(3, 6))):
        poser(s, siffle([(0, haut * 1.03), (0.3, haut), (1, haut * 0.98)], d, (1.0, 0.10, 0.03)), t, 0.8)
        poser(s, siffle([(0, bas * 1.04), (0.3, bas), (1, bas * 0.97)], d * 1.35, (1.0, 0.14, 0.04)), t + d + 0.045, 1.0)
        t += d * 2.35 + 0.045 + 0.085
    return s


def moineau(g):
    """Une dispute de moineaux dans une haie."""
    r = hasard(300 + g)
    s, t = np.zeros(int(4 * SR)), 0.02
    for _ in range(int(r.integers(6, 13))):
        d, f = r.uniform(0.05, 0.11), r.uniform(2500, 3300)
        poser(s, siffle([(0, f * 0.82), (0.25, f * r.uniform(1.3, 1.6)), (1, f * r.uniform(0.85, 1.0))], d, (1.0, 0.45, 0.22, 0.08), 0.004, 0.02), t, r.uniform(0.35, 1.0))
        t += d + r.choice([r.uniform(0.02, 0.10), r.uniform(0.15, 0.45)])
    return s


def martinet(g):
    """Une bande qui passe en criant au ras des toits."""
    r = hasard(400 + g)
    s = np.zeros(int(3.2 * SR))
    for k in range(int(r.integers(3, 6))):
        d, f = r.uniform(0.6, 1.2), r.uniform(4700, 6000)
        x = siffle([(0, f * 1.05), (0.4, f * 1.02), (1, f * 0.90)], d, (1.0, 0.30, 0.10), 0.12, 0.3, (r.uniform(42, 60), 0.075))
        poser(s, x * np.sin(np.pi * t_(d) / d) ** 1.3, r.uniform(0.0, 1.7), r.uniform(0.3, 1.0))
    return loin(s, 18, part=0.2)


def tourterelle(g):
    """Cou-couou-cou. Cou-couou-cou. Elle a toute la matinée."""
    r = hasard(500 + g)
    s, t, f = np.zeros(int(7 * SR)), 0.02, r.uniform(470, 520)
    for _ in range(int(r.integers(3, 5))):
        for d, h, force, pause in ((0.21, 0.97, 0.6, 0.05), (0.52, 1.05, 1.0, 0.10), (0.24, 0.96, 0.55, 0.62)):
            x = siffle([(0, f * h * 0.93), (0.25, f * h), (1, f * h * 0.95)], d, (1.0, 0.10, 0.05), 0.04, 0.07)
            poser(s, x + 0.02 * passe(r.normal(0, 1, len(x)), "band", [400, 1200], 1), t, force)
            t += d + pause
    return s


def choucas(g):
    """Les choucas des tours : tchak ! Tchak ! Ils sont chez eux depuis plus longtemps que le roi."""
    r = hasard(600 + g)
    s, t = np.zeros(int(4 * SR)), 0.02
    for _ in range(int(r.integers(2, 6))):
        d, f = r.uniform(0.10, 0.17), r.uniform(620, 760)
        x = siffle([(0, f), (0.22, f * 1.95), (0.6, f * 1.7), (1, f * 1.1)], d, (0.5, 1.0, 0.8, 0.5, 0.35, 0.2, 0.12), 0.006, 0.05, rauque=0.4, r=r)
        poser(s, x, t, r.uniform(0.5, 1.0))
        t += d + r.uniform(0.16, 0.75)
    return loin(s, 14, part=0.3)


def mouette(g):
    """Une mouette de Loire, qui a un avis sur ton sandwich."""
    r = hasard(700 + g)
    s, t, f = np.zeros(int(4.5 * SR)), 0.02, r.uniform(620, 760)
    n = int(r.integers(3, 7))
    for k in range(n):
        d = r.uniform(0.42, 0.60) if k == n - 1 else r.uniform(0.20, 0.34)
        x = siffle([(0, f), (0.16, f * 1.75), (0.55, f * 1.58), (1, f * 0.98)], d, (0.4, 1.0, 0.7, 0.5, 0.32, 0.2, 0.1), 0.02, 0.08, (r.uniform(30, 40), 0.018), 0.15, r)
        poser(s, x, t, 0.6 + 0.4 * k / n)
        t += d + r.uniform(0.06, 0.16)
    return loin(s, 16, part=0.25)


def corneille(g):
    r = hasard(800 + g)
    s, t = np.zeros(int(3.6 * SR)), 0.02
    f = r.uniform(360, 420)
    for _ in range(int(r.integers(2, 5))):
        d = r.uniform(0.26, 0.40)
        x = siffle([(0, f * 0.9), (0.3, f * 1.1), (1, f * 0.82)], d, [np.exp(-0.5 * ((k * f - 1500) / 700) ** 2) + 0.05 for k in range(1, 16)], 0.03, 0.08, (68, 0.05), 0.5, r)
        poser(s, x, t, r.uniform(0.7, 1.0))
        t += d + r.uniform(0.18, 0.40)
    return loin(s, 22, part=0.3)


def chouette(g):
    """La hulotte : un appel, un silence, et le chevrotement qui fait accélérer le pas."""
    r = hasard(900 + g)
    s, f = np.zeros(int(6 * SR)), r.uniform(760, 860)
    poser(s, siffle([(0, f * 0.94), (0.3, f * 1.02), (1, f * 0.93)], 0.75, (1.0, 0.05, 0.10), 0.10, 0.2), 0.02, 0.8)
    t = 0.75 + r.uniform(1.2, 1.9)
    poser(s, siffle([(0, f), (1, f * 0.97)], 0.13, (1.0, 0.05, 0.10), 0.03, 0.05), t, 0.4)
    d = r.uniform(1.2, 1.6)
    x = siffle([(0, f * 0.96), (0.6, f * 1.04), (1, f * 0.90)], d, (1.0, 0.05, 0.12), 0.05, 0.3)
    tt = t_(d)
    poser(s, x * (1 - 0.62 * np.exp(-tt * 1.3) * (0.5 + 0.5 * np.sin(2 * np.pi * 11.5 * tt))), t + 0.36, 1.0)
    return loin(s, 35, "nuit", 0.35)


def rossignol(g):
    """Le chant des berges : une note répétée qui monte, un roulement grave, un trille."""
    r = hasard(1000 + g)
    s, t = np.zeros(int(6 * SR)), 0.02
    for figure in r.permutation(3)[:2 + g % 2]:
        if figure == 0:
            f, n = r.uniform(3000, 3600), int(r.integers(5, 9))
            for k in range(n):
                poser(s, siffle([(0, f * 1.08), (0.3, f), (1, f * 0.58)], 0.15, (1.0, 0.10)), t, 0.25 + 0.75 * k / n)
                t += 0.21
        elif figure == 1:
            f = r.uniform(1300, 1700)
            for k in range(int(r.integers(9, 15))):
                poser(s, siffle([(0, f * 0.8), (0.4, f * 1.15), (1, f * 0.9)], 0.05, (1.0, 0.25, 0.08), 0.004, 0.015), t, 0.9)
                t += 0.074
        else:
            d, f = r.uniform(0.6, 1.0), r.uniform(4200, 5200)
            poser(s, siffle([(0, f), (1, f * 0.93)], d, (1.0, 0.06), 0.08, 0.1, (19, 0.10)), t, 0.6)
            t += d
        t += r.uniform(0.25, 0.6)
    return loin(s, 12, "nuit", 0.25)


def alouette(g):
    """Un point dans le ciel, qui ne s'arrête jamais pour respirer."""
    r = hasard(1100 + g)
    s, t = np.zeros(int(9 * SR)), 0.02
    while t < 8.2:
        f, d = r.uniform(2700, 5900), r.uniform(0.032, 0.075)
        forme = [(0, f), (0.5, f * r.uniform(0.75, 1.35)), (1, f * r.uniform(0.8, 1.2))]
        for _ in range(int(r.integers(2, 6))):
            poser(s, siffle(forme, d, (1.0, 0.07), 0.004, 0.012), t, r.uniform(0.5, 1.0) * min(1, t / 0.8, (8.6 - t) / 0.8 + 0.1))
            t += d + r.uniform(0.008, 0.03)
    return loin(s, 45, part=0.12)


def coucou(g):
    r = hasard(1200 + g)
    s, f = np.zeros(int(8 * SR)), r.uniform(640, 700)
    for k in range(int(r.integers(4, 7))):
        t = 0.02 + k * 1.12
        poser(s, siffle([(0, f * 0.95), (0.2, f), (1, f * 0.99)], 0.17, (1.0, 0.12, 0.05), 0.03, 0.05), t, 1.0)
        poser(s, siffle([(0, f * 0.80), (0.2, f * 0.80), (1, f * 0.78)], 0.26, (1.0, 0.12, 0.05), 0.03, 0.09), t + 0.30, 0.9)
    return loin(s, 60, part=0.4)


def coq(g):
    """Un coq de Mûrs-Érigné, qui n'a pas la bonne heure et qui s'en moque."""
    r = hasard(1300 + g)
    s, f, t = np.zeros(int(3.5 * SR)), r.uniform(470, 540), 0.02
    bouche = ((950, 330, 1.0), (2100, 480, 0.7), (3300, 600, 0.3))
    for d, points, pause in ((0.13, [(0, 0.9), (0.5, 1.1), (1, 1.0)], 0.05), (0.11, [(0, 1.0), (1, 1.15)], 0.04), (0.24, [(0, 1.2), (0.4, 1.62), (1, 1.5)], 0.03),
                             (r.uniform(0.8, 1.1), [(0, 1.45), (0.25, 1.75), (0.7, 1.55), (1, 1.05)], 0)):
        x = voyelle([(u, h * f) for u, h in points], d, ((0, bouche), (1, bouche)), r, 0.08, 18, 0.015, 0.05)
        poser(s, np.tanh(1.8 * x), t, 1.0)
        t += d + pause
    return loin(s, 55, part=0.35)


def grenouille(g):
    """Les grenouilles des boires : rrré, rrré, rrré."""
    r = hasard(1400 + g)
    s = np.zeros(int(5 * SR))
    for _ in range(int(r.integers(2, 4))):
        t, f, pas_ = r.uniform(0, 1.2), r.uniform(1350, 2300), r.uniform(38, 52)
        for _ in range(int(r.integers(3, 7))):
            d = r.uniform(0.20, 0.34)
            tt = t_(d)
            x = (np.sin(2 * np.pi * f * tt) + 0.5 * np.sin(2 * np.pi * f * 1.46 * tt) + 0.25 * np.sin(2 * np.pi * f * 0.52 * tt)) * np.maximum(0, np.sin(2 * np.pi * pas_ * tt)) ** 2
            poser(s, x * np.sin(np.pi * tt / d) ** 0.6, t, r.uniform(0.4, 1.0))
            t += d + r.uniform(0.14, 0.30)
    return loin(s, 20, "nuit", 0.2)


# --- Les bêtes d'en bas --------------------------------------------------------------------------------------

def chien(g):
    """Un chien, trois rues plus loin, qui prévient de quelque chose."""
    r = hasard(1500 + g)
    s, t, taille = np.zeros(int(3.2 * SR)), 0.02, r.uniform(0.8, 1.35)
    bouche = ((620 * taille ** 0.5, 210, 1.0), (1250 * taille ** 0.5, 330, 0.8), (2600, 600, 0.35))
    for _ in range(int(r.integers(2, 5))):
        d = r.uniform(0.13, 0.20)
        x = voyelle([(0, 210 * taille), (0.22, 430 * taille), (0.6, 350 * taille), (1, 190 * taille)], d, ((0, bouche), (1, bouche)), r, 0.35, 28, 0.008, 0.09)
        poser(s, np.tanh(2.4 * x), t, r.uniform(0.75, 1.0))
        t += d + r.choice([r.uniform(0.14, 0.22), r.uniform(0.4, 0.75)])
    return loin(s, 40, part=0.45)


def chat(g):
    """Un chat qui a des choses à dire à un autre chat."""
    r = hasard(1600 + g)
    s, t = np.zeros(int(3.5 * SR)), 0.02
    i, a, ou = ((330, 130, 1.0), (2300, 420, 0.8), (3300, 500, 0.3)), ((820, 230, 1.0), (1500, 330, 0.8), (3100, 500, 0.3)), ((380, 140, 1.0), (850, 230, 0.6), (2800, 500, 0.1))
    for _ in range(int(r.integers(1, 3))):
        d, f = r.uniform(0.55, 1.05), r.uniform(430, 560)
        poser(s, voyelle([(0, f * 0.85), (0.3, f * 1.35), (0.65, f * 1.25), (1, f * 0.8)], d, ((0, i), (0.45, a), (1, ou)), r, 0.05, 20, 0.05, 0.15), t, 1.0)
        t += d + r.uniform(0.3, 0.8)
    return loin(s, 12, part=0.3)


# --- Les cloches ---------------------------------------------------------------------------------------------------

def bourdon(g):
    """Un seul coup de la grosse cloche."""
    return loin(L.cloche(50, 8, 0.8, 8.5, 3), 30, "cour", 0.35)[:int(9.0 * SR)]


def volee(g):
    """Trois cloches à la volée, qui ne se sont jamais mises d'accord sur la mesure."""
    r = hasard(1700 + g)
    s = np.zeros(int(23 * SR))
    for h, pas_, debut, force in ((50, 1.93, 0.0, 1.0), (53, 1.61, 1.9, 0.75), (57, 1.37, 3.4, 0.6)):
        x, t = L.cloche(h, 6, 0.7, 6.0, h), debut
        while t < 15.5:
            poser(s, x, t, force * r.uniform(0.7, 1.0) * min(1.0, (16.5 - t) / 3.0))
            t += pas_ * r.uniform(0.985, 1.015)
    return loin(s, 60, "cour", 0.4)


def cloche_village(g):
    """Deux petites cloches, au sud, qui se répondent."""
    r = hasard(1800 + g)
    s = np.zeros(int(15 * SR))
    for h, pas_, debut, force in ((69 - g, 1.18, 0.0, 1.0), (72 - g, 1.02, 1.4, 0.7)):
        x, t = L.cloche(h, 3.5, 0.6, 3.6, h), debut
        while t < 9.5:
            poser(s, x, t, force * r.uniform(0.7, 1.0))
            t += pas_ * r.uniform(0.98, 1.02)
    return loin(s, 80, "plein_air", 0.35)


def angelus(g):
    """Trois coups, trois coups, trois coups, comme tous les soirs."""
    s = np.zeros(int(17 * SR))
    x = L.cloche(57, 5, 0.7, 5.5, 5)
    for k in range(9):
        poser(s, x, k * 1.05 + (k // 3) * 1.6, 0.9)
    return loin(s, 45, "cour", 0.4)


# --- Les gens ---------------------------------------------------------------------------------------------------------

def velo(g):
    r = hasard(1900 + g)
    s = np.zeros(int(2.6 * SR))
    f = r.uniform(2150, 2700)
    for coup in range(2):
        for k in range(8):
            poser(s, partiels([(f, 1.0, 0.7), (f * 1.013, 0.8, 0.7), (f * 2.41, 0.5, 0.4), (f * 3.9, 0.25, 0.2)], 0.7, k), 0.02 + coup * 0.42 + k * 0.034, 0.14 * (1 - 0.06 * k))
    t = 0.9
    while t < 2.4:                                          # la roue libre
        poser(s, choc(3900, 0.5, 0.006, int(t * 1000)), t, 0.22 * (1 - (t - 0.9) / 1.6))
        t += 0.052 * r.uniform(0.95, 1.05) * (1 + 0.25 * (t - 0.9))
    return s


def volet(g):
    """Un volet qu'on rabat contre le mur, et son crochet."""
    r = hasard(2000 + g)
    s = np.zeros(int(1.9 * SR))
    d = r.uniform(0.45, 0.8)
    poser(s, grince(d, lambda u: 95 + 60 * u + 30 * np.sin(9 * u), r), 0.02, 0.30)
    poser(s, _ensemble([peau(150 * r.uniform(0.9, 1.1), 0.9, 0.22, 0.5, g, 0.8), choc(410, 0.9, 0.06, g)]), 0.05 + d, 0.9)
    poser(s, choc(330, 0.7, 0.05, g + 9), 0.05 + d + r.uniform(0.09, 0.14), 0.4)
    poser(s, partiels([(2350, 1, 0.12), (3710, 0.6, 0.09)], 0.15, g), 0.4 + d, 0.20)
    return loin(s, 10, part=0.3)


def _ensemble(sons):
    y = np.zeros(max(len(x) for x in sons))
    for x in sons:
        y[:len(x)] += x
    return y


def fenetre(g):
    """Une fenêtre qu'on ouvre pour mieux entendre ce qui se passe en bas."""
    r = hasard(2100 + g)
    s = np.zeros(int(1.6 * SR))
    for k, t in enumerate((0.02, 0.10, 0.31)):
        poser(s, choc(r.uniform(900, 1700), 0.8, 0.03, g * 9 + k), t, 0.5)
    poser(s, grince(0.4, lambda u: 210 + 120 * u, r), 0.33, 0.10)
    for k in range(7):                                      # les carreaux tremblent
        poser(s, partiels([(r.uniform(1800, 4200), 1, 0.06), (r.uniform(4200, 6400), 0.5, 0.04)], 0.09, k), 0.34 + k * r.uniform(0.02, 0.05), 0.12)
    poser(s, peau(120, 0.6, 0.15, 0.6, g, 0.5), 0.78, 0.5)
    return loin(s, 8, part=0.25)


def talons(g):
    """Quelqu'un de pressé, sur le pavé, qui passe et s'éloigne."""
    r = hasard(2200 + g)
    s = np.zeros(int(6.5 * SR))
    n, pas_ = int(r.integers(9, 13)), r.uniform(0.40, 0.50)
    for k in range(n):
        force = np.sin(np.pi * (k + 0.8) / (n + 0.8)) ** 1.2
        x = _ensemble([choc(r.uniform(1500, 2000), 0.9, 0.018, k + g * 31, 0.8), peau(170, 0.4, 0.05, 0.8, k, 0.3) * 0.5])
        poser(s, x, 0.05 + k * pas_ + r.uniform(-0.012, 0.012), force)
        poser(s, choc(900, 0.4, 0.012, k + 77, 0.9), 0.05 + k * pas_ + 0.07, 0.35 * force)
    return loin(s, 8, "cour", 0.30)


def valise(g):
    """Une valise à roulettes sur les pavés : l'ennemi juré des siestes."""
    r = hasard(2300 + g)
    d = r.uniform(4.0, 5.5)
    s = np.zeros(int((d + 0.3) * SR))
    t = 0.02
    while t < d:
        x = r.normal(0, 1, int(0.05 * SR)) * np.exp(-t_(0.05) * r.uniform(70, 160))
        poser(s, passe(x, "band", [260, 3600], 1), t, r.uniform(0.35, 1.0) * np.sin(np.pi * t / d) ** 1.4)
        t += r.choice([0.055, 0.075, 0.12]) * r.uniform(0.8, 1.2)
    return loin(s, 9, "cour", 0.3)


def balai(g):
    r = hasard(2400 + g)
    s, t = np.zeros(int(5 * SR)), 0.02
    for _ in range(int(r.integers(4, 7))):
        d = r.uniform(0.32, 0.46)
        x = passe(r.normal(0, 1, int(d * SR)), "band", [1300, 7500], 1) * np.sin(np.pi * np.linspace(0, 1, int(d * SR)) ** 0.6) ** 1.5
        poser(s, x, t, r.uniform(0.7, 1.0))
        t += d + r.uniform(0.16, 0.34)
    return loin(s, 6, part=0.25)


def terrasse(g):
    """Une tasse, une cuillère, deux verres : les percussions des terrasses."""
    r = hasard(2500 + g)
    s, t = np.zeros(int(2.2 * SR)), 0.02
    for _ in range(int(r.integers(1, 4))):
        quoi = int(r.integers(3))
        f = r.uniform(2300, 3400) if quoi == 0 else r.uniform(1500, 2200) if quoi == 1 else r.uniform(3800, 5600)
        d = (0.55, 0.16, 0.22)[quoi]
        x = partiels([(f, 1.0, d), (f * 1.71, 0.6, d * 0.7), (f * 2.63, 0.4, d * 0.5), (f * 4.1, 0.2, d * 0.3)], d + 0.05, int(r.integers(999)))
        poser(s, x, t, r.uniform(0.5, 1.0))
        if quoi == 1:
            poser(s, choc(f * 0.5, 0.6, 0.02, g), t, 0.6)
        t += r.uniform(0.06, 0.45)
    return loin(s, 6, part=0.2)


def chaise(g):
    """Une chaise en fer qu'on tire sur la pierre."""
    r = hasard(2600 + g)
    d = r.uniform(0.35, 0.7)
    s = np.zeros(int((d + 0.4) * SR))
    x = grince(d, lambda u: 130 + 70 * np.sin(5 * u) + 40 * u, r, ((820, 4), (1900, 5), (3600, 6)), 0.5)
    poser(s, x + 0.25 * passe(r.normal(0, 1, len(x)), "band", [900, 5000], 1), 0.02, 0.8)
    poser(s, partiels([(610, 1, 0.12), (1370, 0.6, 0.08), (2480, 0.4, 0.06)], 0.15, g), 0.04 + d, 0.6)
    return loin(s, 8, part=0.25)


def mobylette(g):
    """Une mobylette, au loin, qui met trois rues à s'en aller."""
    r = hasard(2700 + g)
    d = r.uniform(6.5, 8.5)
    t = t_(d)
    u = t / d
    tour = np.interp(u, [0, 0.35, 0.40, 0.62, 0.66, 1], [68, 104, 78, 112, 84, 118]) * np.interp(u, [0, 0.45, 0.6, 1], [1.05, 1.05, 0.93, 0.93])
    phase = np.cumsum(tour) / SR
    x = np.exp(-np.mod(phase, 1.0) * 9) * (0.8 + 0.2 * np.sin(2 * np.pi * phase / 4)) + 0.2 * r.normal(0, 1, len(t))
    y = passe(x, "band", [170, 900], 1) + 0.7 * passe(x, "band", [1100, 2400], 1)
    return loin(y * np.sin(np.pi * u) ** 2.2, 60, "cour", 0.4)


def klaxon_loin(g):
    r = hasard(2800 + g)
    s, t = np.zeros(int(1.6 * SR)), 0.02
    f = r.uniform(370, 440)
    for d in ((0.12, 0.3), (0.45,), (0.1, 0.1, 0.25))[g % 3]:
        tt = t_(d)
        x = sum(np.tanh(3 * np.sin(2 * np.pi * h * tt)) for h in (f, f * 1.26))
        poser(s, x * np.minimum(1, tt / 0.01) * np.minimum(1, (d - tt) / 0.03), t, 1.0)
        t += d + 0.09
    return loin(s, 90, "cour", 0.5)


def marteau(g):
    """Quelqu'un répare quelque chose, ou l'inverse."""
    r = hasard(2900 + g)
    s, t = np.zeros(int(4.5 * SR)), 0.02
    f = r.uniform(780, 1250)
    for k in range(int(r.integers(4, 9))):
        poser(s, _ensemble([partiels([(f, 1, 0.12), (f * 2.3, 0.6, 0.08), (f * 3.9, 0.4, 0.05)], 0.2, k), peau(190, 0.6, 0.07, 0.6, k, 0.7)]), t, r.uniform(0.6, 1.0))
        t += r.uniform(0.33, 0.42) if k % 4 != 3 else r.uniform(0.7, 1.0)
    return loin(s, 45, "cour", 0.45)


def a_la_fenetre(g):
    """Un voisin travaille son instrument. C'est le thème du roi. Il se trompe toujours au même endroit."""
    from solfege import Note, decaler, lire
    atelier = L.Atelier(BANQUES, CACHE)
    m = S.Morceau(atelier, (84, 76, 96, 70)[g], 4, "salle", 70 + g)
    if g == 0:                                              # une flûte à bec, au premier étage
        qui, v = "flute_alto", "d'2 e4 f | b4. a8 g#2 | r1 | b4 b8 a a2 | d'2 e4 f | b4. a8 g#4 r | r1 |"
    elif g == 1:                                            # quelqu'un qui commence l'accordéon
        qui, v = "harmonica", "a4 b c' a | f2 c'2 | r2 f4 f | a4 b c' b- | r1 | a4 b c' a | f2 d'2~ | d'1 |"
    elif g == 2:                                            # un clavecin, avec beaucoup de volonté
        qui, v = "clavecin", "d8 a f c' a e' f c' | g d' f c' e b r4 | g8 d' f c' e b- r4 | g8 d' f c' e b d a | d2 r2 |"
    else:                                                   # un violon de deuxième année
        qui, v = "vielle", "c'4 b8 a g4 a | c'2 a2 | d'4 c'8 b a4 b- | r2 a4 b | d'4 c'8 b a4 b | g2 e2~ | e2 r2 |"
    notes = decaler(lire(v, 4 if g == 2 else 5, force=0.5), 0)
    m.jouer(qui, [Note(n.t, n.d, n.h + (12 if g == 9 else 0), n.f, n.a) for n in notes], 0.8, 0.0, 0.4, 0.94, 0.05)
    y = np.mean(m.rendre(1.5), axis=1)
    return passe(loin(y, 16, "salle", 0.35), "band", [220, 3800], 1)


# --- L'eau et le vent -----------------------------------------------------------------------------------------------------

def clapot(g):
    r = hasard(3000 + g)
    s = np.zeros(int(1.5 * SR))
    for _ in range(int(r.integers(2, 4))):
        d, t = r.uniform(0.25, 0.5), r.uniform(0.0, 0.7)
        x = passe(r.normal(0, 1, int(d * SR)), "band", [250, 1900], 1) * np.sin(np.pi * np.linspace(0, 1, int(d * SR)) ** 0.7) ** 2
        poser(s, x, t, r.uniform(0.3, 0.7))
        for _ in range(int(r.integers(3, 9))):
            poser(s, bulle(r.uniform(260, 900), r, r.uniform(0.03, 0.07)), t + r.uniform(0.1, d + 0.1), r.uniform(0.15, 0.5))
    return s


def poisson(g):
    """Un poisson saute, juste pour voir."""
    r = hasard(3100 + g)
    s = np.zeros(int(1.3 * SR))
    poser(s, bulle(r.uniform(380, 560), r, 0.09), 0.02, 0.9)
    n = int(0.32 * SR)
    poser(s, passe(r.normal(0, 1, n), "band", [900, 6500], 1) * np.exp(-np.arange(n) / (0.07 * SR)), 0.03, 0.55)
    for k in range(9):
        poser(s, bulle(r.uniform(700, 2100), r, 0.03), 0.15 + r.uniform(0, 0.55), r.uniform(0.1, 0.4))
    return loin(s, 8, part=0.2)


def amarre(g):
    """La corde d'une barque, qui tire et qui se plaint."""
    r = hasard(3200 + g)
    d = r.uniform(0.9, 1.5)
    x = grince(d, lambda u: 38 + 26 * np.sin(np.pi * u) ** 2, r, ((420, 5), (950, 6), (1700, 6)), 0.5)
    s = np.zeros(int((d + 0.6) * SR))
    poser(s, x, 0.02, 0.8)
    poser(s, peau(95, 0.5, 0.2, 0.5, g, 0.3), d * 0.8, 0.5)
    return loin(s, 7, part=0.2)


def corne(g):
    """La corne d'une péniche, une seule fois, et tout le fleuve répond."""
    t = t_(1.7)
    x = sum(np.sin(2 * np.pi * f * k * t * (1 + 0.004 * np.exp(-t * 6))) / k ** 0.8 for f in (146.8, 220.0) for k in range(1, 12))
    return loin(passe(x, "low", 1400) * np.minimum(1, t / 0.09) * np.minimum(1, (1.7 - t) / 0.35), 140, "nef", 0.5)


def rafale(g):
    """Un coup de vent dans les feuilles."""
    r = hasard(3300 + g)
    d = r.uniform(2.6, 4.2)
    n = int(d * SR)
    e = np.sin(np.pi * np.linspace(0, 1, n) ** r.uniform(0.6, 1.0)) ** 2 * houle(n, r, 6, 0.6, 1.0)
    x = passe(r.normal(0, 1, n), "band", [1800, 9500], 1) * e ** 1.4 + 0.5 * passe(r.normal(0, 1, n), "band", [180, 700], 1) * e
    return bords(x, 0.2, 0.4)


def banniere(g):
    """Une bannière qui claque sur une tour."""
    r = hasard(3400 + g)
    s, t = np.zeros(int(2.6 * SR)), 0.05
    while t < 2.1:
        d = r.uniform(0.05, 0.10)
        x = passe(r.normal(0, 1, int(d * SR)), "band", [180, 2600], 1) * np.exp(-t_(d) * 38)
        poser(s, x, t, r.uniform(0.4, 1.0) * np.sin(np.pi * t / 2.2))
        t += r.uniform(0.09, 0.21)
    return loin(s, 12, part=0.15)


# --- Les pas du roi --------------------------------------------------------------------------------------------------------------

def _pas(g, talon, pointe, ecart=(0.07, 0.10), reste=0.45):
    """Le talon se pose, puis la pointe : deux petits chocs, jamais tout à fait les mêmes."""
    r = hasard(g)
    s = np.zeros(int(0.55 * SR))
    poser(s, talon(r), 0.002, 1.0)
    poser(s, pointe(r), 0.002 + r.uniform(*ecart), reste * r.uniform(0.7, 1.2))
    return s


def _souffle(r, bande, duree, usure, force=1.0):
    n = int(duree * SR)
    return passe(r.normal(0, 1, n), "band", list(bande), 1) * np.exp(-np.arange(n) / (usure * SR)) * force


def pas_pierre(g):
    def talon(r):
        return _ensemble([peau(r.uniform(88, 104), 0.8, 0.07, 0.6, int(r.integers(9999)), 0.5), _souffle(r, (900, 4200), 0.03, 0.005, 0.9), choc(r.uniform(1300, 1750), 0.6, 0.010, int(r.integers(9999)), 0.6) * 0.5])
    return _pas(4000 + g, talon, lambda r: _ensemble([_souffle(r, (600, 3000), 0.05, 0.010, 0.8), _souffle(r, (2600, 7000), 0.08, 0.022, 0.16)]))


def pas_mouille(g):
    def talon(r):
        s = _ensemble([peau(r.uniform(88, 104), 0.7, 0.07, 0.6, int(r.integers(9999)), 0.4), _souffle(r, (1600, 7500), 0.12, 0.028, 0.6), np.zeros(int(0.3 * SR))])
        for _ in range(int(r.integers(2, 5))):
            poser(s, bulle(r.uniform(900, 2200), r, 0.025), r.uniform(0.03, 0.20), r.uniform(0.1, 0.35))
        return s
    return _pas(4100 + g, talon, lambda r: _souffle(r, (1400, 6500), 0.10, 0.024, 0.7))


def pas_herbe(g):
    def froisse(r):
        s = np.zeros(int(0.26 * SR))
        for _ in range(int(r.integers(4, 8))):
            poser(s, _souffle(r, (1100, 6200), 0.07, r.uniform(0.008, 0.022)) * np.minimum(1, t_(0.07) / 0.004), r.uniform(0, 0.12), r.uniform(0.3, 1.0))
        return s
    return _pas(4200 + g, lambda r: _ensemble([peau(68, 0.6, 0.08, 0.7, int(r.integers(9999)), 0.05) * 0.8, froisse(r) * 0.8]), froisse, (0.08, 0.13), 0.55)


def pas_gravier(g):
    def cailloux(r):
        s = np.zeros(int(0.24 * SR))
        for _ in range(int(r.integers(13, 24))):
            poser(s, choc(r.uniform(1500, 6200), 0.7, r.uniform(0.002, 0.006), int(r.integers(99999)), 0.9), abs(r.normal(0, 0.055)), r.uniform(0.15, 0.9))
        return s
    return _pas(4300 + g, lambda r: _ensemble([peau(82, 0.5, 0.06, 0.7, int(r.integers(9999)), 0.1) * 0.6, cailloux(r)]), cailloux, (0.08, 0.12), 0.7)


def pas_bois(g):
    def talon(r):
        f = r.uniform(118, 142)
        return _ensemble([partiels([(f, 1.0, 0.16), (f * 1.72, 0.6, 0.11), (f * 2.9, 0.35, 0.07), (f * 5.2, 0.15, 0.04)], 0.2, int(r.integers(9999))) * 0.9, choc(r.uniform(700, 1000), 0.7, 0.014, int(r.integers(9999)), 0.5) * 0.6])
    s = _pas(4400 + g, talon, lambda r: _ensemble([partiels([(r.uniform(170, 210), 1.0, 0.09), (r.uniform(380, 480), 0.4, 0.05)], 0.12, int(r.integers(9999))), _souffle(r, (500, 2400), 0.04, 0.008, 0.5)]))
    if g % 3 == 2:                                          # une lame sur trois a quelque chose à dire
        poser(s, grince(0.18, lambda u: 160 + 60 * u, hasard(g)), 0.10, 0.07)
    return s


def pas_eau(g):
    def flac(r):
        s = np.zeros(int(0.45 * SR))
        poser(s, _souffle(r, (350, 4200), 0.25, 0.06, 0.8) * np.minimum(1, t_(0.25) / 0.012), 0.0)
        for _ in range(int(r.integers(5, 10))):
            poser(s, bulle(r.uniform(280, 1400), r, r.uniform(0.025, 0.06)), r.uniform(0.02, 0.30), r.uniform(0.2, 0.7))
        return s
    return _pas(4500 + g, flac, flac, (0.10, 0.15), 0.6)


def pas_ardoise(g):
    def talon(r):
        f = r.uniform(1450, 2000)
        return _ensemble([partiels([(f, 1.0, 0.07), (f * 1.62, 0.7, 0.05), (f * 2.44, 0.5, 0.035)], 0.1, int(r.integers(9999))) * 0.55, peau(r.uniform(140, 175), 0.6, 0.06, 0.6, int(r.integers(9999)), 0.5) * 0.8, _souffle(r, (1800, 8000), 0.05, 0.007, 0.6)])
    return _pas(4700 + g, talon, lambda r: _ensemble([partiels([(r.uniform(1900, 2900), 1.0, 0.045)], 0.07, int(r.integers(9999))) * 0.4, _souffle(r, (2200, 8500), 0.10, 0.030, 0.45)]), (0.06, 0.11), 0.6)


# --- Les portes -----------------------------------------------------------------------------------------------------------------------

def porte_boutique(g):
    """Une porte vitrée à ressort : la poignée, le battant, les carreaux qui commentent."""
    r = hasard(5000 + g)
    s = np.zeros(int(1.5 * SR))
    for k, t in enumerate((0.01, 0.07)):
        poser(s, choc(r.uniform(1300, 2100), 0.8, 0.02, g * 5 + k), t, 0.5)
    poser(s, grince(0.36, lambda u: 150 + 90 * u, r, ((640, 5), (1400, 6))), 0.10, 0.12)
    for k in range(5):
        poser(s, partiels([(r.uniform(1700, 3900), 1, 0.07)], 0.09, k), 0.12 + k * 0.06, 0.08)
    poser(s, _ensemble([peau(105, 0.8, 0.16, 0.6, g, 0.6), choc(520, 0.6, 0.04, g)]), 0.70 + r.uniform(0, 0.08), 0.8)
    return s


def clochette(g):
    """La clochette au-dessus de la porte d'une boutique. Il y en a sept ; chaque boutique garde la sienne."""
    r = hasard(5100 + g)
    s = np.zeros(int(1.9 * SR))
    h = (86, 88, 81, 91, 84, 93, 79)[g]
    t, force = 0.02, 1.0
    for k in range(5):
        poser(s, L.lame(h + (0.0 if k % 2 == 0 else 0.12), 0.7, 1.1, 0.8, k), t, force)
        t += r.uniform(0.09, 0.17) * (1 + 0.2 * k)
        force *= 0.62
    return s


def porte_lourde(g):
    """Une porte de château : le loquet, les gonds qui se souviennent du siège, le battant, la pierre qui résonne."""
    r = hasard(5200 + g)
    s = np.zeros(int(2.2 * SR))
    poser(s, _ensemble([choc(640, 1.0, 0.05, g), partiels([(930, 1, 0.2), (2210, 0.5, 0.12)], 0.25, g) * 0.4]), 0.01, 0.8)
    poser(s, grince(0.95, lambda u: 52 + 34 * u + 12 * np.sin(8 * u), r, ((380, 5), (820, 6), (1750, 7)), 0.4), 0.12, 0.34)
    poser(s, _ensemble([peau(58, 1.0, 0.5, 0.2, g, 0.5), peau(96, 0.7, 0.3, 0.4, g + 1, 0.6)]), 1.15, 1.0)
    e = S.echo("salle")[:, 0]
    y = np.concatenate([s, np.zeros(int(0.9 * SR))])
    return y * 0.85 + fftconvolve(y, e)[:len(y)] * 0.4


def porte_squat(g):
    """Une porte qui n'a pas servi depuis longtemps, une planche qui frotte par terre."""
    r = hasard(5300 + g)
    s = np.zeros(int(1.8 * SR))
    poser(s, grince(0.8, lambda u: 120 + 150 * u ** 2 + 30 * np.sin(14 * u), r, ((760, 6), (1650, 7), (3100, 7)), 0.6), 0.02, 0.45)
    n = int(0.6 * SR)
    poser(s, passe(r.normal(0, 1, n), "band", [300, 2300], 1) * houle(n, r, 14, 0.1, 1.0) * np.sin(np.pi * np.linspace(0, 1, n)), 0.20, 0.35)
    poser(s, _ensemble([peau(88, 0.8, 0.2, 0.5, g, 0.8), choc(370, 0.7, 0.05, g)]), 1.0, 0.8)
    poser(s, choc(290, 0.5, 0.05, g + 4), 1.0 + r.uniform(0.1, 0.16), 0.35)
    return s


# --- La cinématique ------------------------------------------------------------------------------------------------------------------------

def grelots(g):
    """Le bonnet de Gaspard."""
    r = hasard(6000 + g)
    s, t = np.zeros(int(1.4 * SR)), 0.01
    if BANQUES:
        # De vrais grelots, secoués trois ou quatre fois, et qui finissent de tinter tout seuls.
        vrais = L.Atelier(BANQUES, CACHE).instrument("grelots")
        for k in range(3 + g % 2 + g):
            vrais.note(60, 0.4, 0.5, "d")                   # d'une prise à l'autre, on ne part pas du même coup
        combien = int(r.integers(4, 7))
        for k in range(combien):
            x = np.mean(vrais.note(60, 0.6, r.uniform(0.25, 0.8), "d" if k % 2 == 0 else "t"), axis=1)
            tient = 0.10 if k < combien - 1 else 0.30        # le dernier tinte plus longtemps
            poser(s, x * np.exp(-np.maximum(np.arange(len(x)) / SR - 0.03, 0) / tient), max(t - vrais.avance, 0.0), r.uniform(0.5, 1.0))
            t += r.uniform(0.08, 0.17)
        s[-int(0.3 * SR):] *= np.linspace(1, 0, int(0.3 * SR)) ** 2
        return passe(s, "high", 700, 2)
    for k in range(int(r.integers(5, 9))):
        poser(s, L.cymbalettes(0.8, 0.16, ((0.0, 1.0),), g * 40 + k), t, r.uniform(0.3, 1.0))
        f = r.uniform(3400, 5200)
        poser(s, partiels([(f, 1, 0.16), (f * 1.52, 0.5, 0.1)], 0.2, k), t, 0.12)
        t += r.uniform(0.05, 0.16)
    return s


def verse(g):
    """Du guignolet dans une coupe : ça monte, parce que la coupe se remplit."""
    r = hasard(6100 + g)
    s, t = np.zeros(int(2.4 * SR)), 0.05
    while t < 1.9:
        u = t / 1.9
        poser(s, bulle(r.uniform(300, 520) * (1 + 1.1 * u), r, r.uniform(0.025, 0.06)), t, r.uniform(0.2, 0.8) * min(1, t / 0.15, (2.0 - t) / 0.25))
        t += r.uniform(0.010, 0.034)
    n = int(1.9 * SR)
    poser(s, passe(r.normal(0, 1, n), "band", [700, 3000], 1) * np.sin(np.pi * np.linspace(0, 1, n)) ** 0.5, 0.03, 0.07)
    return s


def froisse(g):
    """Un mur qui se plisse comme du papier : de grandes feuilles de pierre qu'on chiffonne."""
    r = hasard(6200 + g)
    d = 3.8
    s = np.zeros((int((d + 0.3) * SR), 2))
    t = 0.03
    while t < d:
        u = t / d
        longue = r.uniform(0.004, 0.05)
        x = _souffle(r, (r.uniform(300, 1500), r.uniform(2500, 9000)), longue * 4, longue)
        i, g_ = int(t * SR), r.uniform(0.2, 1.0) * np.sin(np.pi * u ** 0.8) ** 0.8
        pan = r.uniform(0.15, 0.85)
        x = x[:len(s) - i]
        s[i:i + len(x), 0] += x * g_ * (1 - pan)
        s[i:i + len(x), 1] += x * g_ * pan
        t += r.exponential(0.011) + 0.001
    grave = passe(rose(len(s), r), "low", 110) * np.sin(np.pi * np.linspace(0, 1, len(s))) ** 2 * 0.35
    return s + grave[:, None]


def siecles(g):
    """Six siècles en deux secondes et demie : tout ce qui a sonné, à l'envers, puis d'un coup le présent."""
    r = hasard(6300 + g)
    d = 2.5
    n = int(d * SR)
    s = np.zeros((n, 2))
    for k in range(16):                                     # des cloches à l'envers, de plus en plus serrées
        x = L.cloche(int(r.choice([50, 57, 62, 65, 69, 74, 77])), 1.4, 0.5, 1.5, k)[:int(1.4 * SR)][::-1]
        t = d * (1 - (1 - k / 16.0) ** 1.5) * 0.98 - 1.4
        i = int(t * SR)
        x = x[max(-i, 0):]
        i = max(i, 0)
        x = x[:n - i]
        pan = 0.5 + 0.4 * np.sin(k * 2.4)
        s[i:i + len(x), 0] += x * (1 - pan) * (0.2 + 0.05 * k)
        s[i:i + len(x), 1] += x * pan * (0.2 + 0.05 * k)
    u = np.linspace(0, 1, n)
    vent = r.normal(0, 1, n)
    souffle_ = sum(passe(vent, "band", [c, c * 1.6], 1) * np.clip(1 - np.abs(u - m) * 3.2, 0, 1) for c, m in ((250, 0.15), (500, 0.4), (1000, 0.6), (2000, 0.78), (4000, 0.95)))
    s += (souffle_ * u ** 1.5 * 0.5)[:, None]
    return s * np.minimum(1, (1 - u) / 0.02)[:, None]


def fil_lache(g):
    """Un fil d'or qui se détache de l'épaule du roi : une corde de luth, et un petit souffle."""
    h = (62, 69, 65, 74, 72, 77)[g]
    s = np.zeros(int(1.4 * SR))
    poser(s, L.pincee(h, 1.2, 0.7, 2.4, 0.8, 0.12, graine=g), 0.01, 0.9)
    poser(s, L.lame(h + 24, 0.4, 0.9, 0.6, g), 0.02, 0.12)
    poser(s, _souffle(hasard(g), (2500, 9000), 0.12, 0.03), 0.0, 0.10)
    return s


# --- Les fonds, qui tournent en boucle ---------------------------------------------------------------------------------------------------------

def _deux(faire, n, graines):
    return np.stack([faire(n, hasard(g)) for g in graines], axis=1)


def lit_air(g):
    """L'air de la ville : presque rien, mais sans lui on se croirait dans une boîte."""
    d = 46.0
    n = int(d * SR)
    x = _deux(lambda n_, r: passe(rose(n_, r), "low", 260, 1) * houle(n_, r, 0.12, 0.6, 1.0) + 0.10 * passe(rose(n_, r), "band", [500, 2200], 1) * houle(n_, r, 0.2, 0.3, 1.0), n, (1, 2))
    return boucler(x, 4.0)


def lit_rue(g):
    """La circulation, deux rues plus loin : un fond qui roule, et des voitures qui passent."""
    r = hasard(11)
    d = 52.0
    n = int(d * SR)
    x = _deux(lambda n_, q: passe(rose(n_, q), "band", [60, 420], 1) * houle(n_, q, 0.25, 0.5, 1.0), n, (12, 13)) * 0.9
    t = 1.0
    while t < d - 8.0:
        longue = r.uniform(4.5, 8.0)
        m = int(longue * SR)
        u = np.linspace(-1, 1, m)
        e = 1.0 / (1.0 + (u * r.uniform(3.0, 5.0)) ** 2) * np.cos(u * np.pi / 2) ** 2
        b = hasard(int(t * 100))
        pneus = passe(b.normal(0, 1, m), "band", [500, 2300], 1) * e ** 1.5 * 0.30 + passe(rose(m, b), "band", [70, 330], 1) * e * 0.9
        tour = r.uniform(42, 58) * (1.05 - 0.05 * u)
        pneus += 0.05 * np.sin(2 * np.pi * np.cumsum(tour) / SR) * e + 0.03 * np.sin(4 * np.pi * np.cumsum(tour) / SR) * e
        sens, force, i = r.choice([-1, 1]), r.uniform(0.35, 1.0), int(t * SR)
        x[i:i + m, 0] += pneus * force * (0.5 - 0.4 * sens * u)
        x[i:i + m, 1] += pneus * force * (0.5 + 0.4 * sens * u)
        t += r.uniform(1.6, 4.4)
    return boucler(x, 4.0)


def lit_feuilles(g):
    """Le vent dans les arbres : des milliers de petites conversations."""
    n = int(50 * SR)

    def faire(n_, r):
        gros = houle(n_, r, 0.16, 0.15, 1.0) ** 1.6
        fin = houle(n_, r, 2.4, 0.5, 1.0)
        return passe(r.normal(0, 1, n_), "band", [2200, 8800], 1) * gros * fin + 0.45 * passe(r.normal(0, 1, n_), "band", [700, 2200], 1) * gros ** 1.3 + 0.10 * passe(rose(n_, r), "low", 300, 1) * gros
    return boucler(_deux(faire, n, (21, 22)), 4.0)


def lit_eau(g):
    """La Maine et la Loire au ras du quai."""
    r = hasard(31)
    d = 42.0
    n = int(d * SR)
    x = _deux(lambda n_, q: passe(rose(n_, q), "band", [180, 900], 1) * houle(n_, q, 0.35, 0.35, 1.0) * 0.55 + passe(q.normal(0, 1, n_), "band", [900, 3600], 1) * houle(n_, q, 0.7, 0.1, 1.0) ** 2 * 0.10, n, (32, 33))
    for _ in range(520):
        b = bulle(r.uniform(240, 1100), r, r.uniform(0.03, 0.08)) * r.uniform(0.08, 0.5)
        i, pan = int(r.uniform(0, d - 0.2) * SR), r.uniform(0.1, 0.9)
        x[i:i + len(b), 0] += b * (1 - pan)
        x[i:i + len(b), 1] += b * pan
    return boucler(x, 3.0)


def lit_champs(g):
    """La levée en plein jour : l'herbe, les grillons, et personne."""
    r = hasard(41)
    d = 48.0
    n = int(d * SR)
    x = _deux(lambda n_, q: passe(q.normal(0, 1, n_), "band", [1200, 5200], 1) * houle(n_, q, 0.2, 0.1, 1.0) ** 1.5 * 0.35 + passe(rose(n_, q), "low", 320, 1) * houle(n_, q, 0.15, 0.3, 1.0) * 0.5, n, (42, 43))
    t = t_(d)[:n]
    for k in range(6):
        f, bat, pan = r.uniform(4300, 7600), r.uniform(26, 44), r.uniform(0.05, 0.95)
        chante = (houle(n, r, 0.3) > r.uniform(0.35, 0.6)).astype(float)
        m = int(0.05 * SR)
        chante = np.convolve(chante, np.ones(m) / m, "same")
        y = np.sin(2 * np.pi * f * t) * np.maximum(0, np.sin(2 * np.pi * bat * t)) ** 3 * chante * r.uniform(0.02, 0.07)
        x[:, 0] += y * (1 - pan)
        x[:, 1] += y * pan
    return boucler(x, 4.0)


def lit_nuit(g):
    """La nuit : la ville respire par le nez, un grillon tient la note."""
    r = hasard(51)
    d = 50.0
    n = int(d * SR)
    x = _deux(lambda n_, q: passe(rose(n_, q), "low", 190, 1) * houle(n_, q, 0.1, 0.5, 1.0) + 0.05 * passe(rose(n_, q), "band", [400, 1500], 1) * houle(n_, q, 0.2), n, (52, 53))
    t = t_(d)[:n]
    for f, pas_, pan, force in ((4380, 0.62, 0.2, 0.045), (4710, 0.71, 0.8, 0.03), (4150, 0.55, 0.6, 0.02)):
        cri = np.mod(t, pas_)
        e = sum(np.exp(-((cri - 0.03 - k * 0.030) / 0.008) ** 2) for k in range(4))
        y = np.sin(2 * np.pi * f * t) * e * force * houle(n, r, 0.15, 0.2, 1.0)
        x[:, 0] += y * (1 - pan)
        x[:, 1] += y * pan
    return boucler(x, 4.0)


def lit_vent(g):
    """Tout là-haut, sur les toits et les flèches."""
    n = int(44 * SR)

    def faire(n_, r):
        y = np.zeros(n_)
        for c, q in ((210, 5), (340, 8), (520, 11), (830, 13)):
            y += passe(r.normal(0, 1, n_), "band", [c * (1 - 0.5 / q), c * (1 + 0.5 / q)], 1) * houle(n_, r, 0.35, 0.0, 1.0) ** 2 * (1.6 if c > 400 else 1.0)
        return y * houle(n_, r, 0.14, 0.35, 1.0) + 0.6 * passe(rose(n_, r), "low", 240, 1) * houle(n_, r, 0.2, 0.3, 1.0) * 0.4
    return boucler(_deux(faire, n, (61, 62)), 4.0)


def lit_monde(g):
    """Le brouhaha : deux douzaines d'habitants qui parlent tous en même temps, chacun de son sujet."""
    r = hasard(71)
    d = 46.0
    n = int(d * SR)
    x = np.zeros((n, 2))
    bandes = sorted(glob.glob(os.path.join(ICI, "..", "..", "sons", "gens", "*.ogg")))
    for k in range(26):
        chemin = bandes[int(r.integers(len(bandes)))]
        longue = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", chemin], capture_output=True, text=True).stdout)
        lu = subprocess.run(["ffmpeg", "-v", "error", "-ss", "%.1f" % r.uniform(0, max(longue - d - 1, 0)), "-t", str(d), "-i", chemin, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True).stdout
        y = np.frombuffer(lu, np.float32).astype(float)
        y = np.pad(y, (0, max(n - len(y), 0)))[:n]
        y = passe(y / (np.std(y) + 1e-6), "band", [180, r.uniform(1500, 3400)], 1) * houle(n, r, 0.3, 0.35, 1.0)
        pan, force = r.uniform(0.05, 0.95), r.uniform(0.3, 1.0)
        x[:, 0] += y * force * (1 - pan)
        x[:, 1] += y * force * pan
    x /= np.std(x)
    e = S.echo("cour")
    x = x * 0.6 + np.stack([fftconvolve(x[:, c], e[:, c])[:n] for c in (0, 1)], axis=1) * 0.55
    t = 1.0
    while t < d - 2.5:                                      # la vaisselle, par-dessus
        y = terrasse(500 + int(t * 10))
        y = y / np.max(np.abs(y)) * r.uniform(0.25, 1.1)
        i, pan = int(t * SR), r.uniform(0.1, 0.9)
        y = y[:n - i]
        x[i:i + len(y), 0] += y * (1 - pan)
        x[i:i + len(y), 1] += y * pan
        t += r.exponential(1.5) + 0.2
    return boucler(x, 4.0)


def ambiance_pluie(g):
    """L'averse : un souffle large, des gouttes sur la pierre, une gouttière qui raconte sa vie."""
    r = hasard(1409)
    d = 44.0
    n = int(d * SR)
    x = _deux(lambda n_, q: passe(q.normal(0, 1, n_), "band", [1100, 9000], 1) * houle(n_, q, 0.2, 0.7, 1.0) * 0.30 + passe(rose(n_, q), "low", 700, 1) * 0.16, n, (81, 82))
    for k in range(5200):
        i, force, pan = int(r.uniform(0, d - 0.1) * SR), r.uniform(0.05, 0.5) ** 1.6, r.uniform(0.02, 0.98)
        y = r.normal(0, 1, 420) * np.exp(-np.arange(420) / r.uniform(30, 120)) * force if k % 5 else bulle(r.uniform(900, 2600), r, r.uniform(0.02, 0.04)) * force * 1.5
        x[i:i + len(y), 0] += y * (1 - pan)
        x[i:i + len(y), 1] += y * pan
    for _ in range(620):
        y = bulle(r.uniform(260, 700), r, r.uniform(0.03, 0.08)) * r.uniform(0.03, 0.13)
        i = int(r.uniform(0, d - 0.1) * SR)
        x[i:i + len(y), 0] += y * 0.8
        x[i:i + len(y), 1] += y * 0.35
    return boucler(x, 3.0)


def salle_pierre(g):
    """Une salle de château : un courant d'air qui a des siècles, une goutte de temps en temps, très loin."""
    r = hasard(91)
    d = 44.0
    n = int(d * SR)
    x = _deux(lambda n_, q: passe(rose(n_, q), "low", 170, 1) * houle(n_, q, 0.12, 0.5, 1.0) + 0.5 * passe(q.normal(0, 1, n_), "band", [300, 420], 1) * houle(n_, q, 0.2) ** 2, n, (92, 93))
    s = np.zeros(n)
    for _ in range(9):
        poser(s, choc(r.uniform(300, 900), 0.5, 0.04, int(r.integers(999))), r.uniform(1, d - 6), r.uniform(0.1, 0.4))
    e = S.echo("nef")
    return boucler(x + np.stack([fftconvolve(s, e[:, c])[:n] for c in (0, 1)], axis=1) * 1.2, 4.0)


def salle_boutique(g):
    """Une boutique : la rue derrière la vitre, un frigo qui réfléchit."""
    r = hasard(94)
    n = int(40 * SR)
    t = t_(40.0)[:n]
    x = _deux(lambda n_, q: passe(rose(n_, q), "band", [70, 380], 1) * houle(n_, q, 0.2, 0.4, 1.0), n, (95, 96))
    x += (0.05 * np.sin(2 * np.pi * 100 * t) + 0.025 * np.sin(2 * np.pi * 200 * t + 1) + 0.012 * np.sin(2 * np.pi * 300 * t))[:, None] * houle(n, r, 0.1, 0.3, 1.0)[:, None]
    return boucler(x, 4.0)


def salle_maison(g):
    """Chez quelqu'un : une horloge, une casserole, la rue très loin."""
    r = hasard(97)
    d = 40.0
    n = int((d + 4) * SR)
    x = _deux(lambda n_, q: passe(rose(n_, q), "band", [60, 260], 1) * houle(n_, q, 0.15, 0.5, 1.0) * 0.7, n, (98, 99))
    for k in range(int(d + 4)):                             # une seconde par coup : la boucle retombe juste
        y = choc(1500 if k % 2 else 1180, 0.4, 0.014, k % 2, 0.4) * 0.30
        i = int((k + 0.2) * SR)
        x[i:i + len(y)] += y[:, None] * np.array([0.35, 0.65])
    return boucler(x, 4.0)


def salle_squat(g):
    """Une maison vide : l'air passe où il veut, le bois travaille, quelque chose trotte au-dessus."""
    r = hasard(101)
    d = 46.0
    n = int(d * SR)
    x = _deux(lambda n_, q: passe(rose(n_, q), "low", 220, 1) * houle(n_, q, 0.15, 0.3, 1.0) + 1.1 * passe(q.normal(0, 1, n_), "band", [430, 560], 1) * houle(n_, q, 0.3) ** 3, n, (102, 103))
    for _ in range(8):
        y = grince(r.uniform(0.2, 0.6), lambda u: 70 + 60 * u, r) * r.uniform(0.15, 0.4) if r.random() < 0.6 else choc(r.uniform(180, 420), 0.6, 0.05, int(r.integers(999))) * 0.8
        i, pan = int(r.uniform(1, d - 3) * SR), r.uniform(0.1, 0.9)
        x[i:i + len(y), 0] += y * (1 - pan)
        x[i:i + len(y), 1] += y * pan
    return boucler(x, 4.0)


# --- La liste -------------------------------------------------------------------------------------------------------------------------------------

# Combien de prises pour chacun. Les fonds en ont une et sont en stéréo.
PRISES = {
    "merle": 6, "mesange": 4, "moineau": 5, "martinet": 4, "tourterelle": 3, "choucas": 4, "mouette": 4, "corneille": 3, "chouette": 3, "rossignol": 4, "alouette": 3,
    "coucou": 2, "coq": 2, "grenouille": 3, "chien": 5, "chat": 3, "bourdon": 1, "volee": 2, "cloche_village": 3, "angelus": 1, "velo": 3, "volet": 3, "fenetre": 3,
    "talons": 3, "valise": 2, "balai": 3, "terrasse": 6, "chaise": 3, "mobylette": 2, "klaxon_loin": 3, "marteau": 3, "a_la_fenetre": 4, "clapot": 5, "poisson": 3,
    "amarre": 3, "corne": 1, "rafale": 4, "banniere": 3,
    "pas_pierre": 8, "pas_mouille": 6, "pas_herbe": 6, "pas_gravier": 6, "pas_bois": 6, "pas_eau": 6, "pas_ardoise": 6,
    "porte_boutique": 3, "clochette": 7, "porte_lourde": 2, "porte_squat": 2, "grelots": 3, "verse": 1, "froisse": 1, "siecles": 1, "fil_lache": 6,
}
FONDS = ["lit_air", "lit_rue", "lit_feuilles", "lit_eau", "lit_champs", "lit_nuit", "lit_vent", "lit_monde", "ambiance_pluie", "salle_pierre", "salle_boutique", "salle_maison", "salle_squat"]
SEULS = ("bourdon", "angelus", "corne", "verse", "froisse", "siecles")          # une seule prise : pas de numéro


def egaliser(s, cible):
    """Tous les bruits arrivent à la même force : c'est le jeu qui décide de qui parle plus haut."""
    deux = s if s.ndim == 2 else np.stack([s, s], axis=1)
    if len(deux) < int(0.45 * SR):
        deux = np.pad(deux, ((0, int(0.45 * SR) - len(deux)), (0, 0)))
    g = 10.0 ** ((cible - S.force_sonore(deux)) / 20.0)
    return s * min(g, 0.92 / (np.max(np.abs(s)) + 1e-9))


def faire(quoi):
    nom, k, dossier = quoi
    s = globals()[nom](k)
    if nom in FONDS:
        s = S.limiter(egaliser(s, -23.0), 0.9)
        chemin = nom
    else:
        s = rogner(s)
        s = s / np.max(np.abs(s)) * 0.8 if nom.startswith("pas_") else egaliser(s, -17.0)
        chemin = nom if nom in SEULS else "%s_%d" % (nom, k)
    chemin = os.path.join(dossier, chemin + ".ogg")
    S.ecrire(chemin, s, 2 if nom in FONDS else 3)
    f = S.force_sonore(s if s.ndim == 2 else np.stack([s, s], axis=1)) if len(s) > 0.41 * SR else 0.0
    return "%-18s %5.2f s  %5.1f LUFS  crête %.2f  %4d Ko" % (os.path.basename(chemin)[:-4], len(s) / SR, f, np.max(np.abs(s)), os.path.getsize(chemin) // 1024)


if __name__ == "__main__":
    dossier = sys.argv[1] if len(sys.argv) > 1 else "sons"
    noms = sys.argv[2:] or list(PRISES) + FONDS
    os.makedirs(dossier, exist_ok=True)
    with ProcessPoolExecutor(3) as equipe:
        for ligne in equipe.map(faire, [(n, k, dossier) for n in noms for k in range(PRISES.get(n, 1))]):
            print(ligne, flush=True)
