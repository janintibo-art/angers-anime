"""L'atelier du luthier : tous les instruments de l'orchestre du roi.

Un instrument donne une note : note(hauteur, durée en secondes, force) -> un son mono ou stéréo à SR. Si le dossier des
banques est là (LISEZ_MOI.txt), ce sont de vrais instruments enregistrés, versés au domaine public (CC0) ; sinon, ou pour
ceux qui n'y sont pas, l'ordinateur les calcule : cordes pincées (Karplus-Strong), tuyaux, archets, anches, peaux, cloches.
"""
import glob
import hashlib
import json
import os
import re
import subprocess

import numpy as np
from scipy.signal import butter, lfilter, sosfilt

SR = 44100
rng = np.random.default_rng(1409)


def hz(h):
    return 440.0 * 2.0 ** ((h - 69.0) / 12.0)


def t_(duree):
    return np.arange(max(int(duree * SR), 8)) / SR


def passe(x, sorte, f, ordre=2):
    f = np.atleast_1d(np.asarray(f, float))
    f = np.clip(f, 15.0, SR * 0.48)
    return sosfilt(butter(ordre, f if len(f) > 1 else f[0], sorte, fs=SR, output="sos"), x)


def cloche_(x, f, q, gain):
    """Une bosse dans le spectre (la caisse de l'instrument)."""
    a = 10.0 ** (gain / 40.0)
    w = 2 * np.pi * f / SR
    al = np.sin(w) / (2 * q)
    b = [1 + al * a, -2 * np.cos(w), 1 - al * a]
    c = [1 + al / a, -2 * np.cos(w), 1 - al / a]
    return lfilter(np.array(b) / c[0], np.array(c) / c[0], x)


def bords(x, montee, descente):
    """Adoucit les deux bouts."""
    n = len(x)
    a, r = min(int(montee * SR), n // 2), min(int(descente * SR), n)
    if a > 1:
        x[:a] *= 0.5 - 0.5 * np.cos(np.pi * np.arange(a) / a)
    if r > 1:
        x[-r:] *= 0.5 + 0.5 * np.cos(np.pi * np.arange(r) / r)
    return x


# --- Les sons calculés --------------------------------------------------------------------------------

def pincee(h, duree, force, longue=2.6, clarte=0.5, place=0.19, caisse=((118, 3, 7), (214, 4, 5), (405, 3, 3)), doigt=0.0, graine=0):
    """Une corde pincée : un bruit court tourne dans une boucle de la longueur de la corde et s'y use."""
    f0 = hz(h)
    r = np.random.default_rng(int(h * 100) * 7919 + graine)
    queue = min(longue * (1.0 if h < 60 else 2.0 ** (-(h - 60) / 22.0)), 6.0)
    n = int((min(duree, queue * 1.6) + 0.35) * SR)
    d = 0.18 + 0.30 * (1.0 - clarte) + 0.12 * (1.0 - force)
    boucle = SR / f0 - d
    entier = int(boucle)
    fr = boucle - entier
    g = 10.0 ** (-3.0 / (queue * f0))
    a = np.zeros(entier + 3)
    a[0] = 1.0
    prises = np.convolve([1 - fr, fr], [1 - d, d]) * g
    a[entier:entier + 3] -= prises
    x = np.zeros(n)
    m = min(int(SR / f0) + 1, n)
    x[:m] = r.uniform(-1, 1, m)
    x = passe(x, "low", 900 + 7000 * clarte * (0.45 + 0.75 * force), 1)
    p = max(int(place * SR / f0), 1)
    y = x.copy()
    y[p:] -= 0.92 * x[:-p]
    y = lfilter([1.0], a, y)
    if doigt > 0.0:
        k = int(0.012 * SR)
        y[:k] += doigt * passe(r.normal(0, 1, k), "high", 1800) * np.exp(-np.arange(k) / (0.003 * SR))
    for f, q, gain in caisse:
        y = cloche_(y, f, q, gain)
    fin = int(min(duree, n / SR - 0.05) * SR)
    e = np.ones(n)
    e[fin:] = np.exp(-np.arange(n - fin) / (0.09 * SR))
    y = bords(y * e, 0.0008, 0.03)
    return y / (np.max(np.abs(y)) + 1e-9) * (0.25 + 0.75 * force)


def souffle(h, duree, force, spectre, attaque=0.05, relache=0.09, vibrato=(5.0, 9.0, 0.35), bruit=0.03, chiff=0.25, eclat=1.0, glisse=-25.0, graine=0):
    """Un instrument qu'on souffle ou qu'on frotte : ses harmoniques, réglées par `spectre(rang, fréquence)`, un vibrato qui
    vient après un moment, un filet d'air et l'attaque de la langue."""
    r = np.random.default_rng(int(h * 100) * 104729 + graine)
    f0 = hz(h)
    t = t_(duree + relache)
    n = len(t)
    lent = passe(r.normal(0, 1, n), "low", 3.0, 1)
    lent /= np.max(np.abs(lent)) + 1e-9
    v = vibrato[1] * np.clip((t - vibrato[2]) / 0.45, 0, 1) * np.sin(2 * np.pi * vibrato[0] * (1 + 0.04 * lent) * t + r.uniform(0, 6))
    cents = v + 3.0 * lent + glisse * np.exp(-t / 0.028)
    phase = 2 * np.pi * np.cumsum(f0 * 2.0 ** (cents / 1200.0)) / SR
    monte = 1.0 - np.exp(-t / (attaque * 0.45))
    env = monte * (0.90 + 0.10 * np.exp(-t / 0.25)) * (1 + 0.05 * lent + 0.0045 * v)
    y = np.zeros(n)
    for k in range(1, 40):
        f = f0 * k
        if f > 13500:
            break
        amp = spectre(k, f)
        if amp < 1e-4:
            continue
        # Plus on joue fort, plus les harmoniques hautes sortent ; elles viennent aussi un peu après la fondamentale.
        amp *= (0.45 + 0.75 * force) ** (eclat * min(k - 1, 9) * 0.32)
        y += amp * np.sin(k * phase + r.uniform(0, 6)) * (monte ** (1 + 0.12 * k))
    y /= np.max(np.abs(y)) + 1e-9
    air = passe(r.normal(0, 1, n), "band", [f0 * 0.9, min(f0 * 5.5, 12000)], 1)
    air /= np.std(air) + 1e-9
    y = y * env + air * bruit * (env + chiff * 6 * np.exp(-t / 0.018))
    fin = int(duree * SR)
    y[fin:] *= np.exp(-np.arange(n - fin) / (relache * 0.30 * SR))
    return bords(y, 0.004, 0.02) * (0.22 + 0.78 * force)


def formants(*bosses, pente=0.0):
    """Un spectre dessiné par ses bosses (fréquence, largeur, force)."""
    def s(k, f):
        return sum(g * np.exp(-0.5 * ((f - c) / l) ** 2) for c, l, g in bosses) * k ** pente + 0.02 / k
    return s


def flute_(h):
    grave = np.clip((79 - h) / 24.0, 0, 1)
    return lambda k, f: [0, 1.0, 0.05 + 0.10 * grave, 0.06 + 0.16 * grave, 0.012 + 0.03 * grave, 0.012 + 0.03 * grave, 0.006, 0.005, 0.003][k] if k < 9 else 0.0


ARCHET = formants((290, 90, 0.9), (470, 130, 1.0), (760, 220, 0.75), (1300, 420, 0.42), (2700, 800, 0.34), (5200, 1500, 0.08), pente=-0.55)
ALTO = formants((230, 80, 1.0), (400, 130, 1.0), (680, 240, 0.65), (1200, 400, 0.34), (2300, 700, 0.18), pente=-0.6)
CELLO = formants((110, 60, 1.0), (220, 90, 1.0), (430, 170, 0.75), (900, 320, 0.32), (1900, 600, 0.14), pente=-0.6)
HAUTBOIS = formants((420, 200, 0.45), (1080, 320, 1.0), (2900, 700, 0.42), (4300, 900, 0.10), pente=-0.10)
CHALEMIE = formants((600, 260, 0.6), (1250, 380, 1.0), (2850, 700, 0.62), (4600, 1100, 0.20), pente=-0.05)
BASSON = formants((130, 80, 0.5), (470, 150, 1.0), (1150, 280, 0.38), (2100, 500, 0.12), pente=-0.15)
CUIVRE = formants((320, 200, 0.7), (720, 330, 1.0), (1500, 620, 0.55), (2700, 900, 0.22), pente=-0.20)
VOIX = {"a": formants((620, 130, 1.0), (1080, 160, 0.55), (2500, 260, 0.16), (3300, 300, 0.08), pente=-0.4),
        "o": formants((430, 110, 1.0), (820, 130, 0.42), (2450, 240, 0.07), pente=-0.4),
        "ou": formants((330, 90, 1.0), (720, 120, 0.20), (2300, 240, 0.03), pente=-0.4)}


def clarinette_(k, f):
    return (1.0 if k % 2 else 0.10 + 0.05 * k) / k ** 1.15 * np.exp(-f / 5200.0)


def tuyau_(k, f):
    return [0, 1.0, 0.42, 0.30, 0.13, 0.12, 0.06, 0.05, 0.04][k] if k < 9 else 0.0


def choeur(h, duree, force, combien, ecart, faire, retard=0.03, graine=0):
    """Plusieurs musiciens sur la même note, jamais tout à fait ensemble ; rend de la stéréo."""
    r = np.random.default_rng(int(h) * 31 + graine)
    n = int((duree + 0.5 + retard * 2) * SR)
    y = np.zeros((n, 2))
    for k in range(combien):
        x = faire(h + r.normal(0, ecart / 100.0), duree, force, graine * 17 + k * 101 + 1)
        i = int(r.uniform(0, retard * 2) * SR)
        x = x[:n - i]
        g = 0.5 + 0.42 * ((k + 0.5) / combien * 2 - 1)
        y[i:i + len(x), 0] += x * np.cos(g * np.pi / 2)
        y[i:i + len(x), 1] += x * np.sin(g * np.pi / 2)
    return y / np.sqrt(combien) * 1.1


def partiels(freqs, duree, graine=0):
    """Des lames, des cloches : (rapport, force, durée en secondes)."""
    r = np.random.default_rng(graine)
    t = t_(duree)
    y = np.zeros(len(t))
    for f, a, d in freqs:
        if f < SR * 0.45:
            y += a * np.sin(2 * np.pi * f * t + r.uniform(0, 6)) * np.exp(-t * 6.9 / d)
    return bords(y, 0.0008, 0.05)


def cloche(h, duree, force, longue=7.0, graine=0):
    f = hz(h)
    p = [(0.5, 0.55, 1.0), (1.0, 0.60, 0.75), (1.183, 0.75, 0.62), (1.506, 0.30, 0.42), (2.0, 1.0, 0.45), (2.514, 0.28, 0.26),
         (2.662, 0.30, 0.24), (3.011, 0.40, 0.22), (4.166, 0.30 * force, 0.14), (5.433, 0.20 * force, 0.09), (6.796, 0.14 * force, 0.06)]
    y = np.zeros(int((min(longue, 9.0) + 0.2) * SR))
    for ecart in (0.0, 0.6):
        x = partiels([((f + ecart) * a, b, longue * c) for a, b, c in p], len(y) / SR, graine + int(ecart * 10))
        y[:len(x)] += x[:len(y)]
    n = int(0.02 * SR)
    y[:n] += passe(np.random.default_rng(graine).normal(0, 1, n), "band", [1200, 6500]) * np.exp(-np.arange(n) / (0.004 * SR)) * 1.2 * force
    return y / (np.max(np.abs(y)) + 1e-9) * (0.25 + 0.75 * force)


def lame(h, force, longue=1.8, durete=1.0, graine=0):
    f = hz(h)
    return partiels([(f, 1.0, longue), (f * 2.756, 0.28 * durete, longue * 0.45), (f * 5.404, 0.16 * durete * force, longue * 0.2), (f * 8.93, 0.06 * durete * force, longue * 0.1)],
                    longue + 0.1, graine) * (0.2 + 0.7 * force)


def peau(f, force, longue=0.5, sec=0.0, graine=0, claque=0.35):
    """Une peau tendue : ses modes, un petit glissement vers le grave, le choc de la main."""
    r = np.random.default_rng(graine)
    t = t_(longue + 0.15)
    glisse = 1.0 + 0.10 * force * np.exp(-t / 0.035)
    y = np.zeros(len(t))
    for rapport, a, d in ((1.0, 1.0, 1.0), (1.594, 0.55, 0.55), (2.136, 0.36, 0.42), (2.296, 0.22, 0.36), (2.653, 0.20, 0.30), (2.918, 0.15, 0.26), (3.60, 0.08, 0.2)):
        y += a * np.sin(2 * np.pi * np.cumsum(f * rapport * glisse) / SR + r.uniform(0, 1)) * np.exp(-t * 6.9 / (longue * d * (1.0 - 0.6 * sec)))
    n = int(0.05 * SR)
    b = passe(r.normal(0, 1, n), "band", [350, 4200], 1) * np.exp(-np.arange(n) / (0.007 * SR))
    y[:n] += b * claque * 1.6
    return bords(y, 0.0015, 0.05) / 2.4 * (0.2 + 0.8 * force)


def cymbalettes(force, longue=0.22, coups=((0.0, 1.0), (0.018, 0.5), (0.035, 0.3)), graine=0):
    """Les petites cymbales d'un tambourin, qui se bousculent."""
    r = np.random.default_rng(graine)
    y = np.zeros(int((longue + 0.25 + max(d for d, _ in coups)) * SR))
    freqs = r.uniform(4200, 13800, 26)
    for d, g in coups:
        i = int((d + r.uniform(0, 0.004)) * SR)
        t = t_(longue + 0.1)
        x = sum(r.uniform(0.3, 1.0) * np.sin(2 * np.pi * f * t + r.uniform(0, 6)) * np.exp(-t * r.uniform(5, 11) / longue) for f in freqs)
        x += passe(r.normal(0, 1, len(t)), "high", 6000) * 2.5 * np.exp(-t * 14 / longue)
        x = x[:len(y) - i]
        y[i:i + len(x)] += x * g
    return bords(y, 0.001, 0.05) / 14.0 * (0.15 + 0.85 * force)


def choc(f, force, longue=0.05, graine=0, bruit=0.5):
    """Du bois qui claque."""
    r = np.random.default_rng(graine)
    y = partiels([(f, 1.0, longue * 2.4), (f * 1.52, 0.5, longue * 1.6), (f * 2.41, 0.35, longue), (f * 3.3, 0.2, longue * 0.7)], longue * 2.5 + 0.02, graine)
    n = min(int(0.006 * SR), len(y))
    y[:n] += r.normal(0, 1, n) * bruit * np.exp(-np.arange(n) / (0.0015 * SR))
    return y * (0.15 + 0.6 * force)


def claque(force, graine=0, mains=5):
    r = np.random.default_rng(graine)
    y = np.zeros(int(0.32 * SR))
    for k in range(mains):
        i = int(abs(r.normal(0, 0.011)) * SR)
        n = int(0.11 * SR)
        c = r.uniform(900, 1700)
        x = passe(r.normal(0, 1, n), "band", [c * 0.6, c * 1.9], 1) * np.exp(-np.arange(n) / (r.uniform(0.010, 0.020) * SR))
        y[i:i + n] += x * r.uniform(0.5, 1.0)
    return y / np.sqrt(mains) * (0.2 + 0.8 * force) * 0.6


def puce_(h, duree, force, graine=0):
    """Une puce d'ordinateur, qui n'a jamais entendu parler de nuance : l'époque des réclames (airs_orgue.py)."""
    t = t_(duree + 0.05)
    y = np.zeros(len(t))
    for i, ecart in enumerate((-0.045, 0.055)):
        f = hz(h + ecart)
        for k in range(1, max(2, int(min(9500.0 / f, 24))) + 1):
            # Une onde carrée un peu étroite : ses rangs pairs s'entendent, elle nasille.
            y += np.sin(np.pi * k * 0.30) / k * np.exp(-(f * k / 5600.0) ** 2) * np.sin(2 * np.pi * f * k * t + graine + i)
    corps = 0.55 + 0.45 * np.exp(-t / 0.09)
    return bords(y * corps, 0.003, 0.045) * 0.5 * (0.4 + 0.6 * force)


SYNTHESE = {
    "puce": puce_,
    "luth": lambda h, d, f, g: pincee(h, d, f, 2.6, 0.52, 0.17, doigt=0.05, graine=g),
    "cistre": lambda h, d, f, g: pincee(h, d, f, 3.0, 0.74, 0.12, caisse=((190, 3, 5), (420, 3, 4), (1100, 2, 2)), doigt=0.08, graine=g),
    "harpe": lambda h, d, f, g: pincee(h, max(d, 1.6), f, 4.2, 0.40, 0.42, caisse=((160, 2, 4), (330, 3, 3)), graine=g),
    "psalterion": lambda h, d, f, g: pincee(h, max(d, 1.2), f, 3.4, 0.86, 0.09, caisse=((520, 2, 4), (1500, 2, 3)), doigt=0.05, graine=g),
    "clavecin": lambda h, d, f, g: pincee(h, d, 0.8, 3.0, 0.95, 0.10, caisse=((260, 2, 3), (900, 2, 3), (2600, 1, 4)), doigt=0.10, graine=g) * (0.6 + 0.4 * f),
    "pizz": lambda h, d, f, g: choeur(h, min(d, 0.5), f, 4, 5, lambda hh, dd, ff, gg: pincee(hh, dd, ff, 0.75, 0.34, 0.24, caisse=((280, 3, 6), (470, 3, 4)), graine=gg), 0.008, g),
    "pizz_grave": lambda h, d, f, g: choeur(h, min(d, 0.8), f, 3, 5, lambda hh, dd, ff, gg: pincee(hh, dd, ff, 1.2, 0.30, 0.22, caisse=((105, 2, 6), (220, 3, 4)), graine=gg), 0.008, g),
    "contrebasse_pizz": lambda h, d, f, g: pincee(h, min(d, 1.4), f, 1.8, 0.24, 0.24, caisse=((62, 2, 5), (105, 2, 6), (230, 3, 3)), doigt=0.04, graine=g),
    "flute_soprano": lambda h, d, f, g: souffle(h, d, f, flute_(h - 6), 0.035, 0.07, (5.2, 9, 0.30), 0.020, 0.30, 0.6, graine=g),
    "flute_alto": lambda h, d, f, g: souffle(h, d, f, flute_(h), 0.045, 0.09, (4.9, 11, 0.32), 0.026, 0.26, 0.6, graine=g),
    "flute_tenor": lambda h, d, f, g: souffle(h, d, f, flute_(h + 3), 0.055, 0.10, (4.7, 11, 0.38), 0.032, 0.22, 0.6, graine=g),
    "flute_basse": lambda h, d, f, g: souffle(h, d, f, flute_(h + 6), 0.070, 0.12, (4.4, 9, 0.45), 0.040, 0.20, 0.6, graine=g),
    "traversiere": lambda h, d, f, g: souffle(h, d, f, lambda k, fr: [0, 1.0, 0.42, 0.22, 0.10, 0.05, 0.02][k] if k < 7 else 0.0, 0.055, 0.10, (5.0, 16, 0.25), 0.045, 0.20, 0.9, graine=g),
    "vielle": lambda h, d, f, g: choeur(h, d, f, 2, 3, lambda hh, dd, ff, gg: souffle(hh, dd, ff, ARCHET, 0.075, 0.12, (5.6, 14, 0.28), 0.016, 0.45, 0.9, glisse=-14, graine=gg), 0.004, g),
    "viole": lambda h, d, f, g: choeur(h, d, f, 2, 3, lambda hh, dd, ff, gg: souffle(hh, dd, ff, ALTO, 0.095, 0.15, (5.2, 12, 0.35), 0.016, 0.40, 0.9, glisse=-12, graine=gg), 0.006, g),
    "violoncelle": lambda h, d, f, g: choeur(h, d, f, 2, 3, lambda hh, dd, ff, gg: souffle(hh, dd, ff, CELLO, 0.110, 0.18, (5.0, 14, 0.35), 0.014, 0.40, 0.9, glisse=-12, graine=gg), 0.006, g),
    "violons": lambda h, d, f, g: choeur(h, d, f, 6, 6, lambda hh, dd, ff, gg: souffle(hh, dd, ff, ARCHET, 0.18, 0.26, (5.4, 13, 0.30), 0.014, 0.10, 0.8, glisse=-6, graine=gg), 0.03, g),
    "altos": lambda h, d, f, g: choeur(h, d, f, 5, 6, lambda hh, dd, ff, gg: souffle(hh, dd, ff, ALTO, 0.20, 0.28, (5.1, 12, 0.30), 0.014, 0.10, 0.8, glisse=-6, graine=gg), 0.03, g),
    "violoncelles": lambda h, d, f, g: choeur(h, d, f, 4, 6, lambda hh, dd, ff, gg: souffle(hh, dd, ff, CELLO, 0.20, 0.30, (4.9, 12, 0.30), 0.014, 0.10, 0.8, glisse=-6, graine=gg), 0.03, g),
    "contrebasse": lambda h, d, f, g: souffle(h, d, f, CELLO, 0.16, 0.26, (4.6, 9, 0.5), 0.014, 0.25, 0.8, glisse=-10, graine=g),
    "chalemie": lambda h, d, f, g: souffle(h, d, f, CHALEMIE, 0.035, 0.06, (5.6, 10, 0.25), 0.012, 0.16, 0.5, graine=g),
    "hautbois": lambda h, d, f, g: souffle(h, d, f, HAUTBOIS, 0.045, 0.08, (5.3, 11, 0.28), 0.012, 0.14, 0.6, graine=g),
    "basson": lambda h, d, f, g: souffle(h, d, f, BASSON, 0.040, 0.08, (5.0, 8, 0.35), 0.014, 0.18, 0.6, graine=g),
    "clarinette": lambda h, d, f, g: souffle(h, d, f, clarinette_, 0.050, 0.08, (4.6, 4, 0.5), 0.014, 0.12, 0.9, graine=g),
    "trompette": lambda h, d, f, g: souffle(h, d, f, formants((700, 300, 0.7), (1350, 520, 1.0), (2600, 900, 0.6), (4200, 1300, 0.25), pente=-0.1), 0.040, 0.07, (5.4, 7, 0.4), 0.008, 0.10, 1.8, graine=g),
    "saqueboute": lambda h, d, f, g: souffle(h, d, f, CUIVRE, 0.055, 0.09, (5.0, 4, 0.5), 0.008, 0.10, 1.8, graine=g),
    "cor": lambda h, d, f, g: souffle(h, d, f, formants((240, 130, 0.9), (420, 200, 1.0), (900, 380, 0.35), pente=-0.4), 0.070, 0.12, (4.8, 4, 0.5), 0.010, 0.08, 1.6, graine=g),
    "orgue": lambda h, d, f, g: souffle(h, d, f, tuyau_, 0.040, 0.07, (4.0, 0, 9), 0.010, 0.55, 0.0, glisse=-8, graine=g),
    "orgue_plein": lambda h, d, f, g: _ensemble([souffle(h + k, d, f * v, tuyau_, 0.035, 0.07, (4.0, 0, 9), 0.008, 0.5, 0.0, glisse=-8, graine=g + i) for i, (k, v) in enumerate(((0, 1.0), (12, 0.6), (19, 0.28), (24, 0.24)))]),
    "voix": lambda h, d, f, g: choeur(h, d, f, 7, 9, lambda hh, dd, ff, gg: souffle(hh, dd, ff, VOIX["a" if ff > 0.62 else "o" if ff > 0.4 else "ou"], 0.22, 0.34, (5.3, 26, 0.35), 0.020, 0.02, 0.4, glisse=-30, graine=gg), 0.05, g),
    "harmonica": lambda h, d, f, g: _ensemble([souffle(h + e, d, f, lambda k, fr: (1.0 if k % 2 else 0.62) / k ** 0.75 * np.exp(-fr / 4200.0), 0.045, 0.06, (5.0, 3, 0.6), 0.006, 0.06, 0.6, glisse=0, graine=g + i) for i, e in enumerate((-0.05, 0.05))]),
    "glock": lambda h, d, f, g: lame(h, f, 1.9 * 2.0 ** (-(h - 84) / 24.0), 1.0, g),
    "clochettes": lambda h, d, f, g: lame(h, f, 3.4 * 2.0 ** (-(h - 72) / 30.0), 0.35, g),
    "cloches": lambda h, d, f, g: cloche(h, d, f, 7.5, g),
    "verres": lambda h, d, f, g: souffle(h, max(d, 0.8), f, lambda k, fr: [0, 1.0, 0.05, 0.02][k] if k < 4 else 0.0, 0.45, 0.5, (4.2, 5, 0.2), 0.012, 0.0, 0.0, glisse=0, graine=g),
}


def _ensemble(sons):
    y = np.zeros(max(len(s) for s in sons))
    for s in sons:
        y[:len(s)] += s
    return y * 0.6


# Les tambours : une lettre par coup.
COUPS = {
    "boum": {"d": lambda f, g: peau(49, f, 0.34, 0.75, g, 0.55), "t": lambda f, g: peau(62, f * 0.8, 0.22, 0.8, g, 0.7)},
    "tambour": {"d": lambda f, g: peau(74, f, 0.75, 0.0, g, 0.25), "t": lambda f, g: peau(152, f * 0.8, 0.28, 0.4, g, 0.6), "k": lambda f, g: peau(205, f * 0.6, 0.18, 0.6, g, 0.8)},
    "petit_tambour": {"d": lambda f, g: peau(118, f, 0.42, 0.1, g, 0.35), "t": lambda f, g: peau(246, f * 0.8, 0.2, 0.4, g, 0.7), "k": lambda f, g: peau(320, f * 0.6, 0.13, 0.6, g, 0.9)},
    "darbouka": {"d": lambda f, g: peau(98, f, 0.40, 0.0, g, 0.2), "t": lambda f, g: peau(330, f * 0.8, 0.16, 0.3, g, 1.3), "k": lambda f, g: peau(395, f * 0.6, 0.11, 0.5, g, 1.4)},
    "tabor": {"d": lambda f, g: peau(168, f, 0.24, 0.2, g, 1.5), "t": lambda f, g: peau(190, f * 0.7, 0.16, 0.4, g, 1.8), "k": lambda f, g: choc(900, f * 0.7, 0.03, g)},
    "tambourin": {"d": lambda f, g: _ensemble([peau(260, f * 0.5, 0.12, 0.5, g, 0.9), cymbalettes(f, 0.24, graine=g)]), "t": lambda f, g: cymbalettes(f, 0.12, graine=g),
                  "k": lambda f, g: cymbalettes(f * 0.7, 0.09, ((0.0, 1.0),), g), "r": lambda f, g: cymbalettes(f * 0.7, 0.10, tuple((k * 0.052, 0.4 + 0.05 * k) for k in range(11)), g)},
    "grelots": {"d": lambda f, g: cymbalettes(f, 0.34, ((0.0, 1.0), (0.03, 0.6), (0.06, 0.5), (0.1, 0.3)), g), "t": lambda f, g: cymbalettes(f * 0.7, 0.2, ((0.0, 1.0), (0.04, 0.4)), g)},
    "mains": {"d": lambda f, g: claque(f, g, 6), "t": lambda f, g: claque(f * 0.8, g, 3), "k": lambda f, g: claque(f * 0.6, g, 1)},
    "bois": {"d": lambda f, g: choc(720, f, 0.06, g), "t": lambda f, g: choc(1050, f, 0.045, g), "k": lambda f, g: choc(1650, f * 0.8, 0.03, g)},
    "claves": {"d": lambda f, g: choc(2450, f, 0.055, g, 0.15), "t": lambda f, g: choc(2450, f * 0.7, 0.05, g, 0.15)},
    "triangle": {"d": lambda f, g: partiels([(x, a, 2.4 * d) for x, a, d in ((2510, .3, 1), (4870, .8, .9), (6980, 1, .8), (9120, .7, .6), (12100, .4, .4))], 2.4, g) * 0.16 * (0.2 + 0.8 * f),
                 "t": lambda f, g: partiels([(x, a, 0.16) for x, a in ((2510, .3), (4870, .8), (6980, 1), (9120, .7))], 0.2, g) * 0.16 * f},
    "cymbalettes": {"d": lambda f, g: partiels([(x, a, 1.9 * d) for x, a, d in ((2890, 1, 1), (2925, .8, 1), (6120, .5, .6), (9800, .3, .4))], 2.0, g) * 0.2 * (0.2 + 0.8 * f)},
    "timbales": {"d": lambda f, g: peau(73.4, f, 1.7, 0.0, g, 0.30), "a": lambda f, g: peau(110, f, 1.4, 0.0, g, 0.30), "g": lambda f, g: peau(98, f, 1.5, 0.0, g, 0.30), "c": lambda f, g: peau(65.4, f, 1.7, 0.0, g, 0.30)},
    "enclume": {"d": lambda f, g: partiels([(x, a, 1.1 * d) for x, a, d in ((1830, 1, 1), (2960, .8, .7), (4410, .7, .5), (6230, .5, .4), (8900, .3, .3))], 1.2, g) * 0.25 * (0.2 + 0.8 * f)},
    "crecelle": {"d": lambda f, g: _ensemble([np.concatenate([np.zeros(int(k * 0.031 * SR)), choc(1300 + 60 * (k % 3), f, 0.02, g + k)]) for k in range(14)])},
}


# --- Les vrais instruments ----------------------------------------------------------------------------

V = "vcsl/"
O = "vsco/"
BEC = V + "Aerophones/Edge-blown Aerophones/"
IDIO = V + "Idiophones/Struck Idiophones/"
MEMB = V + "Membranophones/Struck Membranophones/"
# nom : (sorte, fichiers des notes tenues, fichiers des notes piquées, relâche, volume)
BANQUES = {
    "flute_soprano": ("tenu", BEC + "Baroque Soprano Recorder/Sustain/*.wav", BEC + "Baroque Soprano Recorder/Staccato/*.wav", 0.10, 1.0),
    "flute_alto": ("tenu", BEC + "Baroque Alto Recorder/SusVib/*.wav", BEC + "Baroque Alto Recorder/Staccato/*.wav", 0.12, 1.0),
    "flute_tenor": ("tenu", BEC + "Baroque Tenor Recorder/SusVib/*.wav", BEC + "Baroque Tenor Recorder/Staccato/*.wav", 0.13, 1.0),
    "flute_basse": ("tenu", BEC + "Baroque Bass Recorder/SusVib/*.wav", BEC + "Baroque Bass Recorder/Staccato/*.wav", 0.15, 1.0),
    "luth": ("pince", V + "Chordophones/Composite Chordophones/Strumstick/Finger/*.wav", "", 0.22, 1.0),
    "harpe": ("pince", V + "Chordophones/Composite Chordophones/Folk Harp/*.wav", "", 0.9, 1.0),
    "psalterion": ("pince", V + "Chordophones/Zithers/Psaltery, Bowed and Plucked/Pluck/*.wav", "", 0.7, 1.0),
    "psalterion_archet": ("tenu", V + "Chordophones/Zithers/Psaltery, Bowed and Plucked/LongBow/*.wav", "", 0.5, 0.65),
    "clavecin": ("pince", V + "Chordophones/Zithers/Harpsichord, Italian/Sustains/stop1/*.wav", "", 0.14, 1.35),
    "vielle": ("tenu", O + "Strings/Solo Violin/Arco Vib/*.wav", O + "Strings/Solo Violin/spic/*.wav", 0.16, 0.68),
    "violons": ("tenu", O + "Strings/Violin Section/susVib/*.wav", O + "Strings/Violin Section/Spic/*.wav", 0.30, 1.25),
    "altos": ("tenu", O + "Strings/Viola Section/susvib/*.wav", O + "Strings/Viola Section/spic/*.wav", 0.30, 1.15),
    "viole": ("tenu", O + "Strings/Viola Section/susvib/*.wav", O + "Strings/Viola Section/spic/*.wav", 0.20, 1.4),
    "violoncelles": ("tenu", O + "Strings/Cello Section/susvib/*.wav", O + "Strings/Cello Section/spic/*.wav", 0.32, 1.7),
    "violoncelle": ("tenu", O + "Strings/Cello Section/susvib/*.wav", O + "Strings/Cello Section/spic/*.wav", 0.22, 1.0),
    "pizz": ("pince", O + "Strings/Violin Section/Pizz/*.wav", "", 0.25, 1.0),
    "pizz_grave": ("pince", O + "Strings/Cello Section/pizzT/*.wav", "", 0.30, 1.0),
    "contrebasse_pizz": ("pince", O + "Strings/Solo Contrabass/Pizz/*.wav", "", 0.35, 1.0),
    "contrebasse": ("tenu", O + "Strings/Solo Contrabass/SusVib/*.wav", O + "Strings/Solo Contrabass/Spic/*.wav", 0.28, 1.0),
    "tremolo": ("tenu", O + "Strings/Violin Section/Trem/*.wav", "", 0.4, 1.1),
    "tremolo_grave": ("tenu", O + "Strings/Cello Section/trem/*.wav", "", 0.4, 1.5),
    "traversiere": ("tenu", O + "Woodwinds/Flute/susvib/*.wav", O + "Woodwinds/Flute/stac/*.wav", 0.13, 1.15),
    "hautbois": ("tenu", O + "Woodwinds/Oboe/Vib/*.wav", O + "Woodwinds/Oboe/Stacc/*.wav", 0.10, 0.66),
    "chalemie": ("tenu", O + "Woodwinds/Oboe/Sus/*.wav", O + "Woodwinds/Oboe/Stacc/*.wav", 0.08, 1.0),
    "basson": ("tenu", O + "Woodwinds/Bassoon/sus/*.wav", O + "Woodwinds/Bassoon/stac/*.wav", 0.10, 1.0),
    "clarinette": ("tenu", O + "Woodwinds/Clarinet/susLong/*.wav", O + "Woodwinds/Clarinet/stac/*.wav", 0.10, 1.0),
    "trompette": ("tenu", O + "Brass/Trumpet/sus/*.wav", O + "Brass/Trumpet/stac/*.wav", 0.10, 1.0),
    "saqueboute": ("tenu", O + "Brass/Tenor Trombone/sus/*.wav", O + "Brass/Tenor Trombone/stac/*.wav", 0.12, 1.0),
    "cor": ("tenu", O + "Brass/F Horn/sus/*.wav", O + "Brass/F Horn/stac/*.wav", 0.15, 1.0),
    "orgue": ("tenu", BEC + "Renaissance Organ/8'/*.wav", "", 0.18, 0.8),
    "orgue_plein": ("tenu", BEC + "Renaissance Organ/Full/*.wav", "", 0.18, 1.0),
    "harmonica": ("tenu", V + "Aerophones/Free Aerophones/Harmonica-Hohner-Super64/Sustains/Normal/*.wav", "", 0.10, 1.0),
    "glock": ("pince", IDIO + "Glockenspiel/*.wav", "", 1.2, 1.0),
    "clochettes": ("pince", IDIO + "Hand Chimes/*.wav", "", 1.6, 1.0),
    "cloches": ("pince", IDIO + "Tubular Bells 1/*.wav", "", 5.0, 1.0),
    "verres": ("tenu", V + "Idiophones/Friction Idiophones/Wine Glasses/Sustains/Slow/*.wav", "", 0.6, 1.0),
}
# Les tambours : une lettre par coup, plusieurs prises par lettre, de la plus douce à la plus forte.
PEAUX = {
    "tambour": {"d": MEMB + "Frame Drum/HDrumL_Hit_*.wav", "t": MEMB + "Frame Drum/HDrumL_HitMuted_*.wav", "k": MEMB + "Frame Drum/HDrumS_HitMuted_*.wav"},
    "petit_tambour": {"d": MEMB + "Frame Drum/HDrumS_Hit_*.wav", "t": MEMB + "Frame Drum/HDrumS_HitMuted_*.wav", "k": MEMB + "Frame Drum/HDrumS_HitMuted_*.wav"},
    "darbouka": {"d": MEMB + "Darbuka/Darbuka_1_*.wav", "t": MEMB + "Darbuka/Darbuka_3_*.wav", "k": MEMB + "Darbuka/Darbuka_5_*.wav"},
    "tabor": {"d": MEMB + "Snare Drum, Rope Tension/Low/RopeSnare_low_sn_*.wav", "t": MEMB + "Snare Drum, Rope Tension/Hi/*.wav", "k": MEMB + "Snare Drum, Rope Tension/RopeSnare_stick_*.wav"},
    "tambourin": {"d": IDIO + "Tambourine 1/Tamb1_Hit_*.wav", "t": IDIO + "Tambourine 1/Tamb1_Shake_*.wav", "k": IDIO + "Tambourine 2/Tamb2_Shake_*.wav", "r": IDIO + "Tambourine 1/Tamb1_Roll_*.wav"},
    "grelots": {"d": IDIO + "Sleigh Bells/Sleighbells_Hit_*.wav", "t": IDIO + "Sleigh Bells/Sleighbells_Hit_*.wav"},
    "mains": {"d": IDIO + "Claps/Clap_*.wav", "t": IDIO + "Claps/Clap_*.wav", "k": IDIO + "Claps/SoloClap_*.wav"},
    "bois": {"d": IDIO + "Woodblock/wood_click_*.wav", "t": IDIO + "Woodblock/wood_click3_*.wav", "k": IDIO + "Woodblock/wood_click2_*.wav"},
    "claves": {"d": IDIO + "Claves/Claves1_*.wav", "t": IDIO + "Claves/Claves2_*.wav"},
    "triangle": {"d": IDIO + "Triangles/Triangle1_Hit_*.wav", "t": IDIO + "Triangles/Triangle1_HitM_*.wav"},
    "cymbalettes": {"d": IDIO + "Finger Cymbals/*.wav"},
    "timbales": {"d": MEMB + "Timpani 1/Hit/*.wav", "a": MEMB + "Timpani 1/Hit/*.wav", "g": MEMB + "Timpani 1/Hit/*.wav", "c": MEMB + "Timpani 1/Hit/*.wav"},
    "enclume": {"d": IDIO + "Anvil/*.wav"},
    "crecelle": {"d": IDIO + "Ratchet/Ratchet*_Crank_*.wav"},
}
# Le poids de chaque tambour dans l'orchestre, réglé sur les airs eux-mêmes.
VOLUMES = {"grelots": 0.66, "petit_tambour": 0.60, "tambour": 0.75, "triangle": 0.70, "bois": 1.3, "tambourin": 1.3, "timbales": 1.1, "tabor": 1.1}
# Dans une même batterie, les coups du bord et du bout des doigts sont moins forts que le coup du milieu.
COUP = {"d": 1.0, "a": 1.0, "g": 1.0, "c": 1.0, "t": 0.8, "k": 0.6, "r": 0.6}
# Une note trop loin de ce que l'instrument sait jouer passe à un cousin : on n'étire pas une corde d'une octave.
PLUS_BAS = {"luth": "harpe", "vielle": "viole", "viole": "violoncelle", "altos": "violoncelles", "violons": "altos", "violoncelle": "contrebasse",
            "violoncelles": "contrebasse", "psalterion": "clavecin", "pizz": "pizz_grave", "pizz_grave": "contrebasse_pizz", "flute_soprano": "flute_alto",
            "flute_alto": "flute_tenor", "flute_tenor": "flute_basse", "cloches": "calculées"}
PLUS_HAUT = {"flute_alto": "flute_soprano", "flute_tenor": "flute_alto", "flute_basse": "flute_tenor", "viole": "vielle", "violoncelle": "viole",
             "violoncelles": "altos", "altos": "violons", "luth": "psalterion", "contrebasse": "violoncelle", "pizz_grave": "pizz", "contrebasse_pizz": "pizz_grave"}
# De combien d'octaves les noms des fichiers sont décalés, quand les mesures ne suffisent pas à le dire.
OCTAVES = {"psalterion_archet": 12.0, "cloches": 12.0}
# La note de chaque fût de timbale, mesurée (leurs noms ne la disent pas), et celle que demande chaque lettre.
FUTS = {"Timpani1": 41.4, "Timpani2": 47.0, "Timpani3": 49.6, "Timpani4": 52.6, "Timpani5": 54.7}
LETTRES = {"d": 38.0, "a": 45.0, "g": 43.0, "c": 36.0}
FORCES = {"ppp": 0.1, "pp": 0.2, "p": 0.3, "mp": 0.45, "mf": 0.6, "f": 0.8, "ff": 0.95, "fff": 1.0, "soft": 0.3, "medium": 0.6, "loud": 0.9}


def _force_du_nom(nom):
    """La force d'une prise, d'après son nom : v1, vl2, mf…"""
    m = re.search(r"(?:^|_)v(?:l)?(\d)(?=_|\.)", nom)
    if m:
        return float(m[1])
    for mot in re.split(r"[_.]", nom):
        if mot in FORCES:
            return FORCES[mot] * 10.0
    return 0.0


def _hauteur_du_nom(nom):
    m = re.search(r"_([A-G])(#?)(\d)(?=_|\.)", nom)
    return 12 * (int(m[3]) + 1) + {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}[m[1]] + (1 if m[2] else 0) if m else None


def lire_son(chemin, cache):
    """Un fichier de la banque, en stéréo à SR, sans le silence du début ; gardé tout prêt dans `cache`."""
    cle = os.path.join(cache, hashlib.md5(chemin.encode()).hexdigest() + ".npy")
    if os.path.exists(cle):
        return np.load(cle)
    brut = subprocess.run(["ffmpeg", "-v", "error", "-i", chemin, "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout
    x = np.frombuffer(brut, np.float32).reshape(-1, 2).copy()
    fort = np.max(np.abs(x), axis=1)
    crete = fort.max() + 1e-9
    i = max(int(np.argmax(fort > crete * 0.012)) - int(0.004 * SR), 0)
    utile = np.nonzero(fort > crete * 0.0015)[0]
    x = x[i:utile[-1] + 1] if len(utile) else x
    n = min(int(0.003 * SR), len(x))
    x[:n] *= np.linspace(0, 1, n)[:, None]
    os.makedirs(cache, exist_ok=True)
    np.save(cle, x)
    return x


def mesurer(x, h):
    """La vraie hauteur d'une prise, autour de celle que dit son nom (à l'octave près), par autocorrélation."""
    m = x.mean(axis=1)
    a, b = int(0.12 * SR), int(0.75 * SR)
    m = m[a:b] if len(m) > b else m[len(m) // 6:]
    if len(m) < 2048:
        return h
    n = 1 << int(np.ceil(np.log2(len(m) * 2)))
    s = np.fft.rfft(m * np.hanning(len(m)), n)
    ac = np.fft.irfft(np.abs(s) ** 2, n)[:len(m)]
    ac /= np.maximum(np.fft.irfft(np.abs(np.fft.rfft(np.hanning(len(m)), n)) ** 2, n)[:len(m)], 1e-9)
    ac /= ac[0] + 1e-12
    mieux, res = -1.0, h
    for octave in (-24, -12, 0, 12, 24):
        p = SR / hz(h + octave)
        de, vers = int(p * 0.955), int(p * 1.05) + 2
        if vers >= len(ac) * 0.8 or de < 4:
            continue
        k = de + int(np.argmax(ac[de:vers]))
        y0, y1, y2 = ac[k - 1], ac[k], ac[k + 1]
        fin = k + 0.5 * (y0 - y2) / (y0 - 2 * y1 + y2 - 1e-12)
        # La période juste ressemble à elle-même ; son double aussi : on préfère la plus courte à ressemblance égale.
        note_ = y1 + 0.02 * octave / 12.0
        if note_ > mieux:
            mieux, res = note_, 69.0 + 12.0 * np.log2(SR / fin / 440.0)
    return res


def affiner(x, h):
    """La hauteur exacte d'une prise autour de `h`, au centième près : à chaque instant le peigne d'harmoniques qui ramasse le
    plus de son, puis le milieu de tous ces instants (un vibrato tourne autour de sa note : une seule mesure s'y perdrait)."""
    m = x.mean(axis=1)
    f0 = hz(h)
    large = int(max(0.085, 7.0 / f0) * SR)
    debuts = np.arange(int(0.09 * SR), min(len(m) - large, int(1.5 * SR)), int(0.03 * SR)) if len(m) > large + 0.15 * SR else [0]
    n = 1 << 17
    ecarts = np.arange(-0.90, 0.901, 0.02)
    f = hz(h + ecarts)
    rangs = [k for k in range(1, 9) if f0 * k < 9000]
    ou = [np.minimum((f * k * n / SR + 0.5).astype(int), n // 2) for k in rangs]
    res, poids = [], []
    for d in debuts:
        morceau = m[d:d + large]
        s = np.abs(np.fft.rfft(morceau * np.hanning(len(morceau)), n))
        s = np.maximum(20.0 * np.log10(s / (s.max() + 1e-12) + 1e-6), -45.0) + 45.0
        vu = sum(s[o] / np.sqrt(k) for o, k in zip(ou, rangs))
        bons = np.nonzero(vu > vu.max() - 0.25)[0]
        res.append(float(ecarts[bons].mean()))
        poids.append(float(np.sqrt(np.mean(morceau ** 2))))
    ordre = np.argsort(res)
    cumul = np.cumsum(np.array(poids)[ordre])
    return h + float(np.array(res)[ordre][int(np.searchsorted(cumul, cumul[-1] * 0.5))])


def attaque(x):
    """En combien de temps ce son arrive à la moitié de sa force (en secondes)."""
    e = np.sqrt(np.convolve(np.max(np.abs(x[:int(1.2 * SR)]), axis=1) ** 2, np.ones(441) / 441.0, "same"))
    return float(np.argmax(e > e.max() * 0.5)) / SR


class Vrai:
    """Un instrument enregistré : à chaque note, la prise la plus proche, étirée d'un rien pour tomber juste."""

    def __init__(self, nom, racine, cache):
        self.sorte, tenues, piquees, self.relache, self.volume = BANQUES[nom]
        self.racine, self.cousins = racine, {}
        self.nom, self.cache = nom, cache
        fiche = os.path.join(cache, "fines.json")
        self.fines = json.load(open(fiche)) if os.path.exists(fiche) else {}
        self.prises = [self._ranger(racine, tenues), self._ranger(racine, piquees) if piquees else []]
        self.tour, self.avance = {}, 0.0
        self.grave = min((p[0] for p in self.prises[0]), default=0.0) - 4.6
        self.aigu = max((p[0] for p in self.prises[0]), default=127.0) + 4.6

    def _ranger(self, racine, motif):
        fiche = os.path.join(self.cache, "hauteurs.json")
        connues = json.load(open(fiche)) if os.path.exists(fiche) else {}
        res, neuf = [], False
        for c in sorted(glob.glob(os.path.join(racine, glob.escape(motif).replace("[*]", "*")))):
            nom = os.path.basename(c)
            h = _hauteur_du_nom(nom)
            if h is None:
                continue
            if c not in connues:
                x = lire_son(c, self.cache)
                connues[c] = [float(mesurer(x, h)), 10.0 ** (float(plus_fort(x[:3 * SR])) / 20.0), attaque(x)]
                neuf = True
            res.append([connues[c][0], _force_du_nom(nom), connues[c][1], c, connues[c][2]])
        if neuf:
            self._noter("hauteurs.json", connues)
        return self._accorder(res)

    def _accorder(self, prises):
        """Une mesure peut se tromper d'octave, surtout sur une corde pincée ou une cloche. Les noms, eux, ne se trompent pas :
        ils sont seulement tous décalés du même nombre d'octaves. On garde la note du nom, et on n'en cherche que les centièmes."""
        if not prises:
            return prises
        noms = [_hauteur_du_nom(os.path.basename(p[3])) for p in prises]
        ecarts = [p[0] - n for p, n in zip(prises, noms)]
        octave = OCTAVES.get(self.nom, 12.0 * round(float(np.median(ecarts)) / 12.0))
        for p, n in zip(prises, noms):
            # Une prise mal nommée : toutes ses soeurs, à toutes les forces, tombent d'accord sur une autre note.
            soeurs = [e - octave for m, e in zip(noms, ecarts) if m == n]
            autre = len(soeurs) > 2 and max(soeurs) - min(soeurs) < 0.15 and 0.6 < abs(np.mean(soeurs)) < 2.0
            juste = n + octave + (round(float(np.mean(soeurs))) if autre else 0)
            p[0] = juste if self.nom == "cloches" else self._fin(p[3], juste)
        return prises

    def _fin(self, chemin, juste):
        """La hauteur affinée d'une prise ; longue à mesurer, donc notée elle aussi dans la fiche."""
        if chemin not in self.fines or abs(self.fines[chemin] - juste) > 1.0:
            self.fines[chemin] = affiner(lire_son(chemin, self.cache), juste)
            self._noter("fines.json", self.fines)
        return self.fines[chemin]

    def _noter(self, nom, quoi):
        os.makedirs(self.cache, exist_ok=True)
        fiche = os.path.join(self.cache, nom)
        json.dump(quoi, open(fiche + ".%d" % os.getpid(), "w"))
        os.replace(fiche + ".%d" % os.getpid(), fiche)

    def existe(self):
        return len(self.prises[0]) > 0

    def _choisir(self, prises, h, force):
        ecart = min(abs(p[0] - h) for p in prises)
        proches = [p for p in prises if abs(p[0] - h) < ecart + 0.35]
        etages = sorted({p[1] for p in proches})
        etage = etages[min(int(force * len(etages)), len(etages) - 1)]
        proches = [p for p in proches if p[1] == etage]
        k = self.tour.get(round(h), 0)
        self.tour[round(h)] = k + 1
        return proches[k % len(proches)]

    def _cousin(self, nom):
        if nom not in self.cousins:
            self.cousins[nom] = Calcule(self.nom) if nom == "calculées" else Vrai(nom, self.racine, self.cache)
        return self.cousins[nom]

    def note(self, h, duree, force, facon="", graine=0):
        autre = PLUS_BAS.get(self.nom) if h < self.grave else PLUS_HAUT.get(self.nom) if h > self.aigu else None
        if autre:
            c = self._cousin(autre)
            y = c.note(h, duree, force, facon, graine)
            self.avance = c.avance
            if isinstance(c, Calcule):
                y = y * 0.10 * (0.20 + 0.80 * force) / 10.0 ** (plus_fort(y) / 20.0)
            return y
        piquee = "^" in facon and self.prises[1]
        p = self._choisir(self.prises[1 if piquee else 0], h, force)
        x = lire_son(p[3], self.cache)
        pas = 2.0 ** ((h - p[0]) / 12.0)
        # Un archet, un souffle mettent du temps à parler. Le musicien part donc un peu avant le temps (`avance`, voir studio.py),
        # et sur une note courte il entre plus franchement dans la corde.
        venue = p[4] / pas
        permis = venue if piquee or self.sorte == "pince" else min(venue, 0.030 + 0.25 * duree)
        self.avance = min(max(permis - 0.012, 0.0), 0.14)
        veut = duree + self.avance + self.relache * 2.5
        if piquee or self.sorte == "pince":
            veut = max(veut, 0.6)
        n = int(min(veut * SR, 14 * SR))
        ou = np.arange(n) * pas + (venue - permis) * pas * SR
        if self.sorte == "tenu" and not piquee and ou[-1] > len(x) - 2:
            ou = _tourner(ou, len(x))
        else:
            ou = ou[ou < len(x) - 2]
        i = ou.astype(np.int64)
        fr = (ou - i)[:, None].astype(np.float32)
        y = x[i] * (1 - fr) + x[np.minimum(i + 1, len(x) - 1)] * fr
        y = y.astype(np.float64) / (p[2] + 1e-6) * 0.10
        if venue - permis > 0.004:
            m = min(int(0.014 * SR), len(y))
            y[:m] *= (0.5 - 0.5 * np.cos(np.pi * np.arange(m) / m))[:, None]
        fin = min(int((duree + self.avance) * SR), len(y))
        if not (piquee and self.sorte == "tenu"):
            y[fin:] *= np.exp(-np.arange(len(y) - fin) / (self.relache * 0.45 * SR))[:, None]
        m = min(int(0.01 * SR), len(y))
        y[-m:] *= np.linspace(1, 0, m)[:, None]
        if force < 0.75:
            c = 1800.0 + 14000.0 * force
            y = np.stack([passe(y[:, 0], "low", c, 1), passe(y[:, 1], "low", c, 1)], axis=1)
        return y * (0.20 + 0.80 * force)


def _tourner(ou, longueur):
    """Une note plus longue que la prise : on va et vient dans son milieu, sans couture audible (va-et-vient triangulaire)."""
    a, b = longueur * 0.30, longueur * 0.80
    boucle = b - a
    res = ou.copy()
    trop = ou > b
    u = np.mod(ou[trop] - b, 2 * boucle)
    res[trop] = np.where(u < boucle, b - u, a + (u - boucle))
    return res


class Calcule:
    avance = 0.0

    def __init__(self, nom):
        self.f = SYNTHESE[nom]
        self.k = 0

    def note(self, h, duree, force, facon="", graine=0):
        self.k += 1
        return self.f(h, duree * (0.6 if "^" in facon else 1.0), force, self.k % 5)


class Peaux:
    def __init__(self, nom, racine, cache):
        self.nom, self.k, self.avance = nom, 0, 0.0
        self.prises = {}
        for lettre, motif in PEAUX.get(nom, {}).items():
            c = sorted(glob.glob(os.path.join(racine, motif)), key=lambda x: (_force_du_nom(os.path.basename(x)), x)) if racine else []
            self.prises[lettre] = c
        self.cache = cache
        self.vrai = all(self.prises.values()) if self.prises else False
        self.volume = VOLUMES.get(nom, 1.0) if self.vrai else 1.0

    def note(self, h, duree, force, facon="d", graine=0):
        self.k += 1
        lettre = facon.strip("^") or "d"
        if not self.vrai:
            table = COUPS[self.nom]
            return table.get(lettre, table["d"])(force, self.k % 7)
        c = self.prises.get(lettre) or self.prises["d"]
        etages = sorted({_force_du_nom(os.path.basename(x)) for x in c})
        etage = etages[min(int(force * len(etages)), len(etages) - 1)]
        choix = [x for x in c if _force_du_nom(os.path.basename(x)) == etage]
        pas = 1.0
        if self.nom == "timbales":
            # Le fût le plus proche de la note voulue, étiré juste ce qu'il faut.
            veut = LETTRES[lettre]
            fut = min(FUTS, key=lambda f: abs(FUTS[f] - veut))
            choix = [x for x in choix if fut in os.path.basename(x)] or choix
            pas = 2.0 ** ((veut - FUTS[fut]) / 12.0)
        x = lire_son(choix[self.k % len(choix)], self.cache).astype(np.float64)
        if pas != 1.0:
            ou = np.arange(int((len(x) - 2) / pas)) * pas
            i = ou.astype(np.int64)
            x = x[i] * (1.0 - (ou - i)[:, None]) + x[i + 1] * (ou - i)[:, None]
        self.avance = min(max(attaque(x) - 0.004, 0.0), 0.12)
        x = x[:int(min(4.0, duree + self.avance + 0.12 if lettre == "r" else 4.0) * SR)]
        if lettre == "r":
            m = min(int(0.12 * SR), len(x))
            x[-m:] *= np.linspace(1, 0, m)[:, None] ** 2
        return x / (np.max(np.abs(x)) + 1e-9) * (0.2 + 0.8 * force) * 0.62 * COUP[lettre]


# Une note du milieu de chaque instrument : c'est là qu'on règle sa force, pour que tous s'entendent pareil (voir Atelier).
MILIEU = {"flute_soprano": 81, "flute_alto": 77, "flute_tenor": 69, "flute_basse": 59, "luth": 57, "harpe": 64, "psalterion": 74, "psalterion_archet": 74,
          "clavecin": 64, "pizz": 70, "pizz_grave": 50, "contrebasse_pizz": 41, "vielle": 72, "viole": 62, "violoncelle": 55, "violons": 74, "altos": 62,
          "violoncelles": 50, "contrebasse": 40, "traversiere": 77, "hautbois": 74, "chalemie": 74, "basson": 50, "clarinette": 67, "trompette": 69,
          "saqueboute": 53, "cor": 57, "orgue": 62, "orgue_plein": 62, "voix": 62, "harmonica": 69, "glock": 86, "clochettes": 76, "cloches": 60, "verres": 74,
          "tremolo": 74, "tremolo_grave": 50, "cistre": 62, "puce": 76}
REMPLACE = {"psalterion_archet": "vielle", "tremolo": "violons", "tremolo_grave": "violoncelles", "cistre": "luth"}


def plus_fort(y, sr=SR):
    """La force (LUFS) des 0,4 seconde les plus fortes d'un son."""
    if y.ndim == 1:
        y = np.stack([y, y], axis=1) * 0.707
    z = lfilter([1.53512485958697, -2.69169618940638, 1.19839281085285], [1.0, -1.69065929318241, 0.73248077421585], y, axis=0)
    z = lfilter([1.0, -2.0, 1.0], [1.0, -1.99004745483398, 0.99007225036621], z, axis=0)
    e = np.sum(z ** 2, axis=1)
    n = int(0.4 * sr)
    e = np.concatenate([e, np.zeros(max(n - len(e), 0))])
    c = np.concatenate([[0.0], np.cumsum(e)])
    return -0.691 + 10 * np.log10(np.max(c[n:] - c[:-n]) / n + 1e-12)


class Regle:
    """Un instrument accordé en force avec les autres : une note du milieu, ni fort ni doucement, s'entend toujours pareil."""

    def __init__(self, source, nom):
        self.source = source
        essai = source.note(MILIEU.get(nom, 60), 0.7, 0.6, "d" if nom in COUPS else "")
        self.gain = 10.0 ** ((-21.0 - plus_fort(essai)) / 20.0) * getattr(source, "volume", 1.0)
        if hasattr(source, "k"):
            source.k = 0
        if hasattr(source, "tour"):
            source.tour = {}

    def note(self, *quoi):
        return self.source.note(*quoi) * self.gain

    @property
    def avance(self):
        """De combien la dernière note demandée doit partir avant son temps, pour y tomber juste."""
        return self.source.avance


class Atelier:
    """Donne les instruments par leur nom. `racine` : le dossier des banques, s'il existe."""

    def __init__(self, racine="", cache="/tmp/lutherie"):
        self.racine, self.cache, self._faits = racine, cache, {}

    def instrument(self, nom):
        if nom not in self._faits:
            if nom in COUPS:
                i = Peaux(nom, self.racine, self.cache)
            else:
                v = Vrai(nom, self.racine, self.cache) if self.racine and nom in BANQUES else None
                i = v if v and v.existe() else Calcule(nom if nom in SYNTHESE else REMPLACE[nom])
            self._faits[nom] = Regle(i, nom)
        return self._faits[nom]

    def vrais(self):
        return sorted(n for n, i in self._faits.items() if isinstance(i.source, Vrai) or getattr(i.source, "vrai", False))
