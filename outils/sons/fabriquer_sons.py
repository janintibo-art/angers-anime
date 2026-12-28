"""Fabrique toute la musique et tous les bruitages du jeu par synthèse (numpy), sans aucun
échantillon extérieur : tout est original et libre de droits. Sortie en .ogg (ffmpeg).

    python3 outils/sons/fabriquer_sons.py sons
    python3 outils/sons/fabriquer_sons.py sons manger pieces     (seulement ces sons-là)

Chaque son est tiré d'une graine fixe : relancer le script redonne les mêmes fichiers.
"""
import os
import subprocess
import sys
import tempfile
import wave

import numpy as np

SR = 32000


def ecrire(chemin, signal, stereo=False, filtres=None, qualite=4):
    """Écrit un signal float (-1..1) en .ogg, après filtres ffmpeg facultatifs."""
    s = np.asarray(signal, dtype=np.float64)
    if stereo and s.ndim == 1:
        s = np.stack([s, s], axis=1)
    crete = np.max(np.abs(s)) or 1.0
    s = s / crete * 0.89
    nb = 2 if s.ndim == 2 else 1
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
        nom = tmp.name
    with wave.open(nom, "wb") as w:
        w.setnchannels(nb)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((s * 32767).astype("<i2").tobytes())
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-i", nom]
    if filtres:
        cmd += ["-af", filtres]
    cmd += ["-c:a", "libvorbis", "-q:a", str(qualite), chemin]
    subprocess.run(cmd, check=True)
    os.remove(nom)


def t_(duree):
    return np.arange(int(duree * SR)) / SR


def enveloppe(n, attaque=0.005, decroissance=0.3, maintien=0.0, relache=0.05):
    t = np.arange(n) / SR
    e = np.minimum(1.0, t / max(attaque, 1e-4))
    e *= maintien + (1 - maintien) * np.exp(-np.maximum(0, t - attaque) / max(decroissance, 1e-4))
    fin = int(relache * SR)
    if 0 < fin < n:
        e[-fin:] *= np.linspace(1, 0, fin)
    return e


def note_hz(n):
    """n : demi-tons depuis le la 440."""
    return 440.0 * 2 ** (n / 12)


def passe_bas(x, coupure):
    """Passe-bas simple par FFT (assez bon pour des bruits)."""
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    X *= 1 / (1 + (f / coupure) ** 4)
    return np.fft.irfft(X, len(x))


def passe_haut(x, coupure):
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    X *= 1 / (1 + (coupure / np.maximum(f, 1)) ** 4)
    return np.fft.irfft(X, len(x))


# --- Instruments --------------------------------------------------------------------

def piano_e(f, duree, force=1.0):
    """Piano électrique doux (deux sinus et une touche de FM)."""
    t = t_(duree)
    mod = np.sin(2 * np.pi * f * 2 * t) * 0.9 * np.exp(-t * 6)
    s = np.sin(2 * np.pi * f * t + mod) + 0.25 * np.sin(2 * np.pi * f * 2 * t) * np.exp(-t * 3)
    return s * enveloppe(len(t), 0.004, 0.9, 0.0, 0.08) * force


def cloche(f, duree, force=1.0):
    """Boîte à musique / clochette : partiels inharmoniques."""
    t = t_(duree)
    s = sum(a * np.sin(2 * np.pi * f * r * t) * np.exp(-t * d) for r, a, d in
            ((1, 1, 2.2), (2.76, 0.45, 4), (5.4, 0.25, 7), (8.93, 0.12, 10)))
    return s * enveloppe(len(t), 0.002, 5, 0, 0.05) * force


def corde(f, duree, force=1.0, clarte=0.5, graine=0):
    """Corde pincée (Karplus-Strong) : luth, pizzicato, basse."""
    n = int(duree * SR)
    p = max(2, int(SR / f))
    r = np.random.default_rng(graine)
    buf = r.uniform(-1, 1, p)
    out = np.zeros(n)
    k = 0.5 + 0.49 * clarte
    for i in range(n):
        out[i] = buf[i % p]
        buf[i % p] = k * buf[i % p] + (1 - k) * buf[(i + 1) % p]
        buf[i % p] *= 0.996
    return out * enveloppe(n, 0.001, 9, 0, 0.04) * force


def nappe(freqs, duree, force=1.0, douceur=1.0):
    """Nappe de cordes synthétiques : dents de scie adoucies, légère désaccordée."""
    t = t_(duree)
    s = np.zeros_like(t)
    for f in freqs:
        for de in (-0.15, 0.15):
            for h in range(1, 6):
                s += np.sin(2 * np.pi * (f + de) * h * t + h) / (h ** (1.4 + douceur))
    e = np.minimum(1, t / 0.6) * np.minimum(1, (duree - t) / 0.6)
    return s * e * force / max(1, len(freqs))


def flute(f, duree, force=1.0):
    t = t_(duree)
    vib = np.sin(2 * np.pi * 5.2 * t) * 0.006 * np.minimum(1, t / 0.4)
    phase = 2 * np.pi * np.cumsum(f * (1 + vib)) / SR
    s = np.sin(phase) + 0.12 * np.sin(2 * phase) + 0.04 * np.sin(3 * phase)
    souffle = passe_bas(np.random.default_rng(3).normal(0, 1, len(t)), 3000) * 0.03
    return (s + souffle) * enveloppe(len(t), 0.06, 4, 0.7, 0.12) * force


def accordeon(f, duree, force=1.0):
    t = t_(duree)
    s = np.zeros_like(t)
    for de in (0, 1.8):
        ph = 2 * np.pi * (f + de) * t
        s += np.sign(np.sin(ph)) * 0.3 + np.sin(ph) + 0.4 * np.sin(2 * ph) + 0.2 * np.sin(3 * ph)
    return passe_bas(s, 2400) * enveloppe(len(t), 0.03, 3, 0.75, 0.08) * force * 0.5


def caisse(duree=0.08, force=1.0, graine=0, coupure=6000):
    """Petit bruit court : shaker, balai, pas."""
    n = int(duree * SR)
    b = np.random.default_rng(graine).normal(0, 1, n)
    return passe_bas(b, coupure) * enveloppe(n, 0.001, duree / 3, 0, 0.005) * force


def grosse(f=55, duree=0.4, force=1.0):
    t = t_(duree)
    ph = 2 * np.pi * np.cumsum(f * (1 + 2.5 * np.exp(-t * 30))) / SR
    return np.sin(ph) * enveloppe(len(t), 0.002, 0.15, 0, 0.05) * force


def poser(piste, son, debut, pan=0.0):
    i = int(debut * SR)
    if i >= len(piste):
        return
    fin = min(len(piste), i + len(son))
    g, d = np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)
    piste[i:fin, 0] += son[: fin - i] * g
    piste[i:fin, 1] += son[: fin - i] * d


# --- Musiques -----------------------------------------------------------------------

def ville_jour():
    """Tranche de vie façon anime : ré majeur, 92 bpm, I-V-vi-IV, piano électrique, basse, shaker."""
    bpm, mesures = 92, 16
    temps = 60 / bpm
    duree = mesures * 4 * temps
    piste = np.zeros((int(duree * SR) + SR, 2))
    # Accords en demi-tons depuis la 440 (ré = -7).
    grille = [(-7, [-7, -3, 0]), (-14, [-14 + 12, -10 + 12, -7 + 12]), (-12, [-12 + 12, -8 + 12, -5 + 12]), (-16, [-16 + 12, -12 + 12, -9 + 12])]
    gamme = [-7, -5, -3, -2, 0, 2, 4, 5, 7, 9]
    r = np.random.default_rng(49)
    motif_a = [4, 5, 4, 2, 1, 2, 4, 6]
    motif_b = [6, 7, 6, 4, 5, 4, 2, 1]
    for m in range(mesures):
        basse, accord = grille[m % 4]
        t0 = m * 4 * temps
        for b in (0, 2.5):
            poser(piste, corde(note_hz(basse - 12), temps * 1.4, 0.55, 0.3, graine=m), t0 + b * temps, -0.1)
        for k, n in enumerate(accord):
            for b in (0, 1.5, 3):
                poser(piste, piano_e(note_hz(n), temps * 1.2, 0.16), t0 + (b + 0.02 * k) * temps, -0.3 + 0.3 * k)
        if m >= 2:
            motif = motif_a if (m // 4) % 2 == 0 else motif_b
            for k in range(8):
                if r.random() < 0.18 and k % 2 == 1:
                    continue
                degre = motif[k] + (1 if m % 4 == 3 and k > 5 else 0)
                f = note_hz(gamme[degre % len(gamme)] + 12)
                poser(piste, cloche(f, temps * 1.5, 0.22) if m >= 8 else piano_e(f, temps, 0.26), t0 + k * 0.5 * temps, 0.25)
        for k in range(8):
            poser(piste, caisse(0.06, 0.05 if k % 2 else 0.08, graine=k + m * 8, coupure=9000), t0 + k * 0.5 * temps, 0.4)
        if m % 2 == 0:
            poser(piste, grosse(60, 0.3, 0.25), t0, 0)
    return piste[: int(duree * SR)]


def ville_nuit():
    """Nuit : la mineur, 70 bpm, nappe et boîte à musique."""
    bpm, mesures = 70, 12
    temps = 60 / bpm
    duree = mesures * 4 * temps
    piste = np.zeros((int(duree * SR) + SR, 2))
    grille = [[0, 3, 7], [-4, 0, 3], [-9, -5, -2], [-2, 2, 5]]
    r = np.random.default_rng(7)
    for m in range(mesures):
        acc = grille[m % 4]
        t0 = m * 4 * temps
        poser(piste, nappe([note_hz(n - 12) for n in acc], 4 * temps + 0.4, 0.5), t0, 0)
        poser(piste, corde(note_hz(acc[0] - 24), temps * 3, 0.3, 0.2, graine=m), t0, 0)
        for k in range(4):
            if r.random() < 0.7:
                n = acc[r.integers(0, 3)] + 12 + 12 * (r.random() < 0.3)
                poser(piste, cloche(note_hz(n), temps * 2.5, 0.18), t0 + (k + 0.5 * (r.random() < 0.3)) * temps, r.uniform(-0.5, 0.5))
    return piste[: int(duree * SR)]


def theatre():
    """Valse de théâtre en fa majeur : pizzicati, accordéon, flûte."""
    bpm, mesures = 150, 32
    temps = 60 / bpm
    duree = mesures * 3 * temps
    piste = np.zeros((int(duree * SR) + SR, 2))
    grille = [(-4, [0, 4, 8]), (-11, [1, 5, 8]), (-6, [1, 5, 8]), (-4, [0, 3, 8])]
    melodie = [8, 10, 12, 13, 12, 10, 8, 7, 5, 7, 8, 10, 8, 7, 5, 3]
    for m in range(mesures):
        b, acc = grille[(m // 2) % 4]
        t0 = m * 3 * temps
        poser(piste, corde(note_hz(b - 12), temps * 1.6, 0.6, 0.35, graine=m), t0, -0.2)
        for k in (1, 2):
            for i, n in enumerate(acc):
                poser(piste, corde(note_hz(n - 4), temps * 0.8, 0.18, 0.6, graine=m * 9 + k * 3 + i), t0 + k * temps, 0.1 * i)
        n = melodie[m % 16] - 4 + 12
        instrument = accordeon if (m // 8) % 2 == 0 else flute
        poser(piste, instrument(note_hz(n), temps * 2.6, 0.32), t0, 0.3)
        if m % 2 == 1:
            poser(piste, instrument(note_hz(n - 2), temps * 0.9, 0.22), t0 + 2 * temps, 0.3)
    return piste[: int(duree * SR)]


def medieval():
    """Cour du roi René en 1456 : bourdon, luth et flûte en ré dorien."""
    bpm, mesures = 84, 12
    temps = 60 / bpm
    duree = mesures * 4 * temps
    piste = np.zeros((int(duree * SR) + SR, 2))
    t = t_(duree)
    bourdon = (np.sin(2 * np.pi * note_hz(-19) * t) + 0.5 * np.sin(2 * np.pi * note_hz(-12) * t) + 0.2 * np.sin(2 * np.pi * note_hz(-12) * 3 * t))
    bourdon *= np.minimum(1, t / 2) * np.minimum(1, (duree - t) / 2) * 0.12
    piste[: len(t), 0] += bourdon
    piste[: len(t), 1] += bourdon
    dorien = [-7, -5, -4, -2, 0, 2, 3, 5]
    luth = [0, 2, 4, 2, 3, 2, 1, 0, 4, 5, 4, 2, 1, 2, 0, 0]
    chant = [4, 5, 7, 5, 4, 2, 4, 1, 4, 5, 7, 7, 6, 5, 4, 4]
    for m in range(mesures):
        t0 = m * 4 * temps
        for k in range(4):
            d = luth[(m * 4 + k) % 16]
            poser(piste, corde(note_hz(dorien[d] - 12), temps * 1.8, 0.4, 0.55, graine=m * 4 + k), t0 + k * temps, -0.35)
            poser(piste, corde(note_hz(dorien[d] - 5), temps, 0.15, 0.55, graine=99 + m * 4 + k), t0 + (k + 0.5) * temps, -0.35)
        if m >= 2:
            d = chant[m % 16]
            poser(piste, flute(note_hz(dorien[d % 8] + 12), temps * 2, 0.3), t0, 0.3)
            poser(piste, flute(note_hz(dorien[chant[(m + 5) % 16] % 8] + 12), temps * 1.8, 0.24), t0 + 2 * temps, 0.3)
        if m % 2 == 0:
            poser(piste, grosse(80, 0.35, 0.3), t0, 0)
            poser(piste, grosse(80, 0.35, 0.18), t0 + 2.5 * temps, 0)
    return piste[: int(duree * SR)]


def poursuite():
    """Course-poursuite, façon galop de foire : ré mineur, 164 bpm, pompe basse et accordéon,
    caisse claire aux balais, une flûte moqueuse qui répond. 24 mesures, bouclées sans couture."""
    bpm, mesures = 164, 24
    temps = 60 / bpm
    duree = mesures * 4 * temps
    piste = np.zeros((int(duree * SR) + SR, 2))
    # Demi-tons depuis le la 440 : basse, puis notes de l'accord (ré m, sol m, la 7, si b, fa, do).
    rem, solm, la7 = (-31, [-7, -4, 0]), (-26, [-7, -2, 1]), (-24, [-8, -5, -2])
    sib, fa, do = (-23, [-7, -4, 1]), (-28, [-4, 0, 3]), (-33, [-5, -2, 3])
    grille = [rem, rem, solm, la7, rem, sib, la7, rem,
              fa, do, fa, la7, rem, solm, la7, la7,
              rem, rem, solm, la7, rem, sib, la7, rem]
    # Une croche par case ; None : silence.
    a = [[5, 4, 5, 8, 12, 8, 5, 4], [5, None, 5, None, 8, 5, None, 5], [10, 8, 10, 13, 17, 13, 10, 8], [7, 8, 7, 4, 7, None, 4, None],
         [5, 4, 5, 8, 12, 8, 5, 4], [13, 12, 13, 8, 5, None, 8, None], [7, 4, 7, 10, 12, 10, 7, 4], [5, None, 8, None, 5, None, None, None]]
    b = [[8, None, 12, 8, 15, None, 12, None], [7, None, 10, 7, 15, None, 10, None], [8, 10, 12, 13, 15, 13, 12, 10], [12, None, 11, None, 12, None, 7, None],
         [17, 16, 17, 12, 8, None, 12, None], [13, 12, 13, 10, 5, None, 10, None], [4, 5, 7, 8, 9, 10, 11, 12], [13, None, 12, None, 10, None, 7, None]]
    r = np.random.default_rng(31)
    for m in range(mesures):
        basse, accord = grille[m]
        t0 = m * 4 * temps
        quinte = basse + 7 if basse < -26 else basse - 5
        for k, n in enumerate((basse, quinte, basse, quinte)):
            poser(piste, corde(note_hz(n + 12), temps * 0.85, 0.75, 0.35, graine=m * 4 + k), t0 + k * temps, -0.1)
        for k in range(4):
            for i, n in enumerate(accord):
                poser(piste, accordeon(note_hz(n + 12), temps * 0.32, 0.13), t0 + (k + 0.5) * temps, -0.35 + 0.1 * i)
        motif = b[m % 8] if 8 <= m < 16 else a[m % 8]
        for k, n in enumerate(motif):
            if n is None:
                continue
            tenue = temps * (0.42 if k + 1 < 8 and motif[k + 1] is not None else 0.8)
            if 8 <= m < 16:
                poser(piste, flute(note_hz(n), tenue + 0.05, 0.34), t0 + k * 0.5 * temps, 0.3)
            else:
                poser(piste, accordeon(note_hz(n), tenue, 0.36), t0 + k * 0.5 * temps, 0.2)
                if m >= 16:
                    poser(piste, cloche(note_hz(n + 12), temps * 0.7, 0.10), t0 + k * 0.5 * temps, 0.5)
        if m % 4 == 3 and m < 16:
            # La flûte ricane au bout de la phrase.
            for k, n in enumerate((19, 17, 19, 17)):
                poser(piste, flute(note_hz(n), temps * 0.24, 0.22), t0 + (3 + 0.25 * k) * temps, 0.6)
        for k in range(8):
            fort = 0.24 if k % 2 == 1 else 0.10
            poser(piste, passe_haut(caisse(0.09, fort * r.uniform(0.85, 1.1), graine=500 + k + m * 8, coupure=7500), 900), t0 + k * 0.5 * temps, 0.35)
        if m % 8 == 7:
            for k in range(6):
                poser(piste, passe_haut(caisse(0.08, 0.10 + 0.03 * k, graine=900 + k + m, coupure=7000), 700), t0 + (3 + k / 6) * temps, 0.2)
        for k in (0, 2):
            poser(piste, grosse(64, 0.22, 0.42), t0 + k * temps, 0)
    # Ce qui dépasse de la fin revient au début, puis un écho circulaire : la boucle ne s'entend pas.
    n = int(duree * SR)
    reste = piste[n:].copy()
    piste = piste[:n]
    piste[: len(reste)] += reste
    for retard, force in ((0.065, 0.18), (0.130, 0.10)):
        piste += np.roll(piste[:, ::-1], int(retard * SR), axis=0) * force
    return piste


def cuivre(f, duree, force=1.0):
    """Une trompette de héraut : l'attaque arrive par en dessous, et plus elle souffle, plus elle brille."""
    t = t_(duree)
    e = enveloppe(len(t), 0.028, 4, 0.72, 0.05)
    hauteur = f * (1 - 0.03 * np.exp(-t * 55)) * (1 + 0.004 * np.sin(2 * np.pi * 5.6 * t) * np.clip((t - 0.18) * 5, 0, 1))
    ph = 2 * np.pi * np.cumsum(hauteur) / SR
    s = np.zeros_like(t)
    for h in range(1, 14):
        if h * f > 11000:
            break
        s += np.sin(h * ph + 0.3 * h) * e ** (0.7 + 0.22 * h) / (1 + (h * f / 1500) ** 2)
    return s * force * 0.42


def vielle(duree, coups, force=1.0):
    """Vielle à roue : trois cordes qui bourdonnent, et le « chien » qui grésille aux `coups` (instants en secondes)."""
    t = t_(duree)
    s = np.zeros_like(t)
    for f, a in ((note_hz(-19), 1.0), (note_hz(-12), 0.8), (note_hz(-7) * 1.003, 0.35)):
        for h in range(1, 9):
            s += a * np.sin(2 * np.pi * f * h * t + h * 0.7) / h ** 0.9
    s /= 4
    chien = np.zeros_like(t)
    for d in coups:
        i = int(d * SR)
        m = min(len(t) - i, int(0.11 * SR))
        if m > 200:
            chien[i:i + m] = np.maximum(chien[i:i + m], enveloppe(m, 0.004, 0.05, 0, 0.02))
    roue = 0.85 + 0.15 * np.sin(2 * np.pi * 1.53 * t)
    return (passe_bas(s, 1500) * roue + 0.22 * passe_haut(np.tanh(6 * s) * chien, 900)) * force


def tambour(f, force=1.0, graine=0):
    """Tambour de parade : la peau, puis la baguette."""
    s = grosse(f, 0.32, 1.0)
    n = len(s)
    return (s + 0.35 * passe_bas(np.random.default_rng(graine).normal(0, 1, n), 1500) * enveloppe(n, 0.001, 0.03, 0, 0.01)) * force


def grelots(force=1.0, graine=0):
    """Les cymbalettes d'un tambourin."""
    r = np.random.default_rng(graine)
    t = t_(0.14)
    s = sum(np.sin(2 * np.pi * f * t + r.uniform(0, 6)) for f in r.uniform(5200, 10500, 9)) / 5 * np.exp(-t * 38)
    return (s + 0.4 * passe_haut(r.normal(0, 1, len(t)), 6000) * np.exp(-t * 60)) * force


def titre():
    """Le thème de l'écran-titre. Une danse de cour en ré, bien droite, avec héraut et vielle à roue ; à la fin de la
    phrase la musique déraille pour de bon (le disque ralentit, un tram sonne, un pigeon commente) et repart en valse
    musette ; puis les deux orchestres finissent par s'entendre. Boucle d'une minute vingt environ."""
    r = np.random.default_rng(1480)
    c, v = 60 / (92 * 3), 0.232                        # la croche de la danse, le temps de la valse
    # Hauteurs en demi-tons depuis le la 440 ; durées en croches. Accords : basse, puis trois notes.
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

    def ligne(piste, notes, t0, temps, instrument, force, pan, haut=0, lie=0.94):
        for n, d in notes:
            if n is not None:
                poser(piste, instrument(note_hz(n + haut), d * temps * lie, force * r.uniform(0.92, 1.05)), max(0.0, t0 + r.uniform(-0.005, 0.005)), pan)
            t0 += d * temps

    def frapper(piste, t0, m, fort):
        coups = ((78, 0.52), None, (150, 0.13), (92, 0.32), None, (150, 0.17)) if m % 4 != 3 else ((78, 0.52), None, (92, 0.24), (92, 0.32), (150, 0.18), (92, 0.28))
        for k, coup in enumerate(coups):
            if coup:
                poser(piste, tambour(coup[0], coup[1] * fort, graine=m * 6 + k), t0 + k * c, -0.05)
            if k in (2, 5):
                poser(piste, grelots(0.10 * fort, graine=400 + m * 6 + k), t0 + k * c, 0.35)

    def luth(piste, t0, m, force):
        for moitie in (0, 1):
            basse, accord = sous[m][moitie]
            poser(piste, corde(note_hz(basse), c * 2.6, 0.55 * force, 0.35, graine=m * 7 + moitie), t0 + moitie * 3 * c, -0.25)
            for k in (1, 2):
                poser(piste, corde(note_hz(accord[(k + moitie) % 3]), c * 1.5, 0.26 * force, 0.6, graine=m * 11 + k + moitie * 3), t0 + (moitie * 3 + k) * c, -0.45)

    def orchestre(mesures, seconde_fois):
        """La danse, d'une traite : le luth et la flûte d'abord, le héraut à la seconde phrase."""
        piste = np.zeros((int((mesures + 2) * 6 * c * SR), 2))
        for m in range(mesures):
            t0 = m * 6 * c
            luth(piste, t0, m, 1.0)
            frapper(piste, t0, m, 1.0 if m >= 8 or seconde_fois else 0.7)
            if m < 8:
                ligne(piste, danse[m], t0, c, flute, 0.34, 0.2, 12)
                ligne(piste, danse[m], t0, c, cuivre if seconde_fois else corde, 0.20 if seconde_fois else 0.30, -0.1)
            else:
                ligne(piste, danse[m], t0, c, cuivre, 0.40, -0.05)
                ligne(piste, [(tierce.get(n, n), d) for n, d in danse[m]], t0, c, flute, 0.22, 0.35, 0 if seconde_fois else 12)
            if seconde_fois:
                # L'accordéon s'est assis avec eux et personne n'a rien dit.
                for k in (1, 2, 4, 5):
                    for i, n in enumerate(sous[m][k // 3][1]):
                        poser(piste, accordeon(note_hz(n + 12), c * 0.45, 0.075), t0 + k * c, 0.25 + 0.1 * i)
                if m % 2 == 1:
                    ligne(piste, danse[m], t0, c, cloche, 0.07, 0.5, 24)
        return piste

    fin = 82.0
    piste = np.zeros((int(fin * SR) + 4 * SR, 2))
    # 1. La vielle s'accorde, le héraut annonce.
    debut_danse = 4 * 6 * c
    coups = [m * 6 * c + k * c for m in range(20) for k in (0, 2, 3, 5)]
    d_vielle = debut_danse + 15 * 6 * c
    bourdon = vielle(d_vielle, coups, 0.15)
    bourdon *= np.clip(t_(d_vielle) / 1.6, 0, 1)
    poser(piste, bourdon, 0.0, 0.0)
    for m in range(4):
        frapper(piste, m * 6 * c, m, 0.45 + 0.15 * m)
    annonce = [[(-7, 1), (-7, 1), (-7, 1), (0, 3)], [(0, 1), (0, 1), (0, 1), (5, 3)]]
    for k in range(2):
        ligne(piste, annonce[k], (2 + k) * 6 * c, c, cuivre, 0.40, -0.15)
        ligne(piste, [(n - 5 if n == 5 else n - 7, d) for n, d in annonce[k]], (2 + k) * 6 * c, c, cuivre, 0.24, 0.15)
    # 2. La danse, puis le déraillement : la dernière note est un demi-ton trop haut, et le disque ralentit.
    danse_1 = orchestre(15, False)
    fausse = np.zeros((int(1.7 * SR), 2))
    poser(fausse, cuivre(note_hz(6), 1.6, 0.46), 0.0, -0.05)
    poser(fausse, flute(note_hz(9), 1.6, 0.22), 0.0, 0.35)
    poser(fausse, vielle(1.6, [0.0, 0.2, 0.4, 0.6, 0.8, 1.0], 0.16), 0.0, 0.0)
    poser(fausse, tambour(78, 0.6, 5), 0.0, 0.0)
    ici = debut_danse
    i = int(ici * SR)
    piste[i:i + len(danse_1)] += danse_1[:len(danse_1)]
    ici += 15 * 6 * c
    d = 2.1
    lu = t_(d)
    lu = (lu - lu ** 2 / (2 * d)) * SR
    i = int(ici * SR)
    for cote in (0, 1):
        piste[i:i + len(lu), cote] += np.interp(lu, np.arange(len(fausse)), fausse[:, cote]) * np.linspace(1, 0.55, len(lu))
    ici += d
    poser(piste, cloche_tram() * 0.30, ici - 0.25, 0.45)
    poser(piste, roucoulement(301) * 0.22, ici + 0.75, -0.4)
    ici += 1.95
    for k in range(3):
        poser(piste, partiels([980, 1490], 0.09, 45, 60 + k) * 0.10, ici + k * v, 0.3)
    ici += 3 * v
    # 3. La valse : l'accordéon prend la place, la flûte lui répond dans les tenues.
    for m in range(16):
        t0 = ici + m * 6 * v
        basse, accord = pompe[m]
        for moitie in (0, 1):
            b = basse if moitie == 0 else (basse + 7 if basse < -22 else basse - 5)
            poser(piste, corde(note_hz(b), v * 2.2, 0.66, 0.3, graine=900 + m * 2 + moitie), t0 + moitie * 3 * v, -0.15)
            for k in (1, 2):
                for i, n in enumerate(accord):
                    poser(piste, accordeon(note_hz(n + 12), v * 0.42, 0.085), t0 + (moitie * 3 + k) * v, -0.4 + 0.12 * i)
                poser(piste, passe_haut(caisse(0.07, 0.07, graine=1200 + m * 6 + k + moitie * 3, coupure=8000), 1200), t0 + (moitie * 3 + k) * v, 0.4)
        ligne(piste, valse[m], t0, v, accordeon, 0.34, 0.12)
        if m >= 8:
            ligne(piste, valse[m], t0, v, cloche, 0.08, 0.5, 12)
        if m % 2 == 1 and m < 15:
            suite = pompe[m][1]
            ligne(piste, [(suite[0] + 12, 1), (suite[1] + 12, 1), (suite[2] + 12, 1)], t0 + 3 * v, v, flute, 0.17, -0.35, 12)
    ici += 16 * 6 * v
    # 4. On se regarde, on compte, on s'accorde : la vielle revient, le tambour roule.
    pont = [sib, la7, sib, la7]
    for m in range(4):
        t0 = ici + m * 6 * c
        basse, accord = pont[m]
        poser(piste, corde(note_hz(basse), c * 5, 0.6, 0.3, graine=1500 + m), t0, -0.2)
        for k in range(6):
            poser(piste, corde(note_hz(accord[k % 3] + (12 if k > 2 else 0)), c * 1.6, 0.26, 0.6, graine=1600 + m * 6 + k), t0 + k * c, -0.4 + 0.1 * k)
            if m == 3:
                for e in (0, 0.5):
                    poser(piste, tambour(100, 0.08 + 0.035 * k, graine=1700 + k), t0 + (k + e) * c, 0)
        ligne(piste, [(1, 3), (-2, 3)] if m % 2 == 0 else [(-3 + 1, 2), (0, 1), (4, 3)], t0, c, flute, 0.20, 0.3, 12)
    ici += 4 * 6 * c
    # 5. Tout le monde ensemble, et le héraut a le dernier mot.
    ensemble = orchestre(16, True)
    i = int(ici * SR)
    n = min(len(ensemble), len(piste) - i)
    piste[i:i + n] += ensemble[:n]
    d_vielle = 18 * 6 * c
    bourdon = vielle(d_vielle, [m * 6 * c + k * c for m in range(18) for k in (0, 2, 3, 5)], 0.13)
    bourdon *= np.clip(t_(d_vielle) / 0.4, 0, 1) * np.clip((d_vielle - t_(d_vielle)) / 1.6, 0, 1)
    poser(piste, bourdon, ici, 0.0)
    ici += 16 * 6 * c
    ligne(piste, [(0, 1), (0, 1), (0, 1), (5, 5)], ici, c, cuivre, 0.38, -0.15)
    ligne(piste, [(-7, 1), (-7, 1), (-7, 1), (-2 + 2, 5)], ici, c, cuivre, 0.24, 0.15)
    poser(piste, cloche(note_hz(17), 1.6, 0.16), ici + 3 * c, 0.5)
    frapper(piste, ici, 3, 0.8)
    poser(piste, tambour(78, 0.5, 9), ici + 6 * c, 0)
    ici += 10 * c
    # Ce qui dépasse de la fin revient au début, puis un écho circulaire : la boucle ne s'entend pas.
    n = int(ici * SR)
    reste = piste[n:].copy()
    piste = piste[:n]
    piste[: len(reste)] += reste
    for retard, force in ((0.071, 0.20), (0.152, 0.13), (0.241, 0.08)):
        piste += np.roll(piste[:, ::-1], int(retard * SR), axis=0) * force
    return piste


# --- Jingles ------------------------------------------------------------------------

def jingle(notes, ecart=0.11, instrument=cloche, tenue=1.2):
    duree = ecart * len(notes) + tenue
    piste = np.zeros((int(duree * SR) + SR // 2, 2))
    for k, n in enumerate(notes):
        poser(piste, instrument(note_hz(n), tenue, 0.5), k * ecart, -0.3 + 0.6 * k / max(1, len(notes) - 1))
    return piste


# --- Bruitages ----------------------------------------------------------------------

def pas(graine, bois=False):
    r = np.random.default_rng(graine)
    n = int(0.16 * SR)
    choc = passe_bas(r.normal(0, 1, n), 900 if bois else 1600) * enveloppe(n, 0.002, 0.03, 0, 0.02)
    grain = passe_haut(r.normal(0, 1, n), 2500) * enveloppe(n, 0.001, 0.012, 0, 0.01) * (0.15 if bois else 0.35)
    corps = grosse(110 if bois else 70, 0.16, 0.5 if bois else 0.3)[:n]
    return choc + grain + corps


def bruit_rose(n, graine):
    r = np.random.default_rng(graine)
    X = np.fft.rfft(r.normal(0, 1, n))
    f = np.fft.rfftfreq(n, 1 / SR)
    X /= np.sqrt(np.maximum(f, 20))
    return np.fft.irfft(X, n)


def boucle_douce(x, fondu=1.0):
    """Rend un son bouclable : la fin se fond dans le début."""
    n = int(fondu * SR)
    debut, fin = x[:n].copy(), x[-n:].copy()
    a = np.linspace(0, 1, n)
    x = x[: len(x) - n].copy()
    x[:n] = debut * a + fin * (1 - a)
    return x


def ambiance_ville():
    duree = 24.0
    n = int(duree * SR)
    vent = passe_bas(bruit_rose(n, 1), 500) * 0.5
    rumeur = passe_bas(bruit_rose(n, 2), 220) * (0.7 + 0.3 * np.sin(2 * np.pi * t_(duree) / 8))
    s = vent + rumeur
    r = np.random.default_rng(5)
    for k in range(9):
        # Petits oiseaux : glissandos aigus.
        t0 = r.uniform(0.5, duree - 2)
        for j in range(r.integers(2, 5)):
            d = 0.07 + r.uniform(0, 0.05)
            tt = t_(d)
            f0 = r.uniform(2800, 4200)
            ph = 2 * np.pi * np.cumsum(f0 * (1 + 0.25 * np.sin(np.pi * tt / d))) / SR
            i = int((t0 + j * 0.12) * SR)
            s[i:i + len(tt)] += np.sin(ph) * np.sin(np.pi * tt / d) * 0.05
    return boucle_douce(s)


def ambiance_salle():
    duree = 20.0
    n = int(duree * SR)
    s = passe_bas(bruit_rose(n, 11), 400) * 0.25
    r = np.random.default_rng(12)
    for k in range(70):
        # Murmures : petites bouffées de voix filtrées (formants approximatifs).
        d = r.uniform(0.2, 0.6)
        i = int(r.uniform(0, duree - 1) * SR)
        b = r.normal(0, 1, int(d * SR))
        v = passe_bas(passe_haut(b, 250), 1100) * np.sin(np.pi * np.arange(len(b)) / len(b)) * r.uniform(0.03, 0.08)
        s[i:i + len(v)] += v
    return boucle_douce(s)


def roulement_tram():
    duree = 8.0
    n = int(duree * SR)
    t = t_(duree)
    s = passe_bas(bruit_rose(n, 21), 300) * 0.8 + 0.15 * np.sin(2 * np.pi * 48 * t) + 0.06 * np.sin(2 * np.pi * 96 * t)
    for k in range(16):
        # Les joints des rails : un petit « tac-tac ».
        i = int(k * 0.5 * SR)
        s[i:i + 3000] += grosse(90, 3000 / SR, 0.3)[:3000]
    return boucle_douce(s, 0.5)


def cloche_tram():
    s = np.zeros(int(1.6 * SR))
    for k, f in enumerate((1180, 1180)):
        c = cloche(f, 1.2, 0.6)
        i = int(k * 0.28 * SR)
        s[i:i + len(c)] += c[: len(s) - i]
    return s


def moteur(duree, tour, harmoniques, grain, graine):
    """Moteur bouclable : `tour` allumages par seconde, chacun un peu différent, sur un souffle."""
    fondu = 0.5
    n = int((duree + fondu) * SR)
    t = np.arange(n) / SR
    r = np.random.default_rng(graine)
    tour = round(tour * duree) / duree          # un nombre entier de tours : la boucle ne saute pas
    s = np.zeros(n)
    for h, force in enumerate(harmoniques, 1):
        s += force * np.sin(2 * np.pi * tour * h * t + r.uniform(0, 6.28))
    # Chaque allumage frappe plus ou moins fort : c'est ce qui fait « moteur » et pas « orgue ».
    coups = 0.75 + 0.25 * r.uniform(-1, 1, int(tour * duree) + 1)
    s *= coups[(np.arange(n) * tour / SR).astype(int) % int(tour * duree)]
    s = passe_bas(np.tanh(1.6 * s), 900)
    souffle = passe_bas(passe_haut(bruit_rose(n, graine + 1), 120), 1500)
    souffle /= np.max(np.abs(souffle))
    return boucle_douce(s / np.max(np.abs(s)) + grain * souffle * (0.7 + 0.3 * np.sin(2 * np.pi * tour * t)), fondu)


def portes_pneumatiques():
    """Portes de bus : un soupir d'air comprimé, puis les deux battants."""
    n = int(1.15 * SR)
    t = np.arange(n) / SR
    air = passe_haut(np.random.default_rng(501).normal(0, 1, n), 1500)
    s = 0.22 * air * np.minimum(1, t / 0.03) * np.exp(-np.maximum(0, t - 0.25) * 5.5)
    ajouter(s, grosse(95, 0.25, 0.8), 0.62)
    ajouter(s, cliquetis([0.0, 0.05], 502, 1800, 0.6)[: int(0.3 * SR)] * 0.5, 0.63)
    ajouter(s, 0.10 * air[: int(0.18 * SR)] * np.linspace(1, 0, int(0.18 * SR)), 0.80)
    return s


def bip(notes, longueur=0.09, ecart=0.13):
    """Un composteur content de lui : petits bips francs."""
    s = np.zeros(int((ecart * len(notes) + 0.25) * SR))
    for k, f in enumerate(notes):
        t = t_(longueur)
        v = np.sin(2 * np.pi * f * t) + 0.35 * np.sin(2 * np.pi * 2 * f * t) + 0.15 * np.sin(2 * np.pi * 3 * f * t)
        ajouter(s, v * np.minimum(1, t / 0.004) * np.minimum(1, (longueur - t) / 0.012), k * ecart)
    return s


def timbre_arret():
    """Arrêt demandé : une seule note de timbre, un peu fêlée."""
    s = np.zeros(int(1.0 * SR))
    ajouter(s, cloche(932, 0.9, 0.8), 0.0)
    ajouter(s, cloche(941, 0.7, 0.35), 0.012)
    return s


def carillon_gare():
    """Quatre notes d'annonce, à nous : elles montent, hésitent, et la dernière retombe un peu faux."""
    s = np.zeros(int(2.4 * SR))
    for k, (n, faux) in enumerate(((2, 1.0), (9, 1.0), (5, 1.0), (-3, 0.982))):
        f = note_hz(n) * faux
        t = t_(1.25)
        v = (np.sin(2 * np.pi * f * t) + 0.30 * np.sin(2 * np.pi * 4 * f * t) * np.exp(-t * 9)) * np.exp(-t * 2.6)
        v *= 1 + 0.18 * np.sin(2 * np.pi * 5.2 * t)
        ajouter(s, v * np.minimum(1, t / 0.004) * 0.5, k * 0.34)
    return s


def klaxon():
    """Avertisseur à deux tons, bref et vexé."""
    s = np.zeros(int(0.75 * SR))
    for debut, longueur in ((0.0, 0.16), (0.24, 0.42)):
        t = t_(longueur)
        v = sum(np.tanh(3 * np.sin(2 * np.pi * f * t + 0.4 * np.sin(2 * np.pi * f * 2 * t))) for f in (392, 494))
        ajouter(s, passe_bas(v, 2600) * np.minimum(1, t / 0.008) * np.minimum(1, (longueur - t) / 0.03) * 0.4, debut)
    return s


def train_avertisseur():
    """Le train part : deux notes graves qui se cherchent, avec du souffle."""
    n = int(2.2 * SR)
    s = np.zeros(n)
    for debut, longueur, f in ((0.0, 0.6, 277.0), (0.62, 1.3, 220.0)):
        t = t_(longueur)
        g = f * (1 - 0.03 * np.exp(-t * 14))
        ph = 2 * np.pi * np.cumsum(g) / SR
        v = sum(np.sin(h * ph) / h ** 1.1 for h in range(1, 8))
        v += 0.12 * passe_haut(np.random.default_rng(int(f)).normal(0, 1, len(t)), 900)
        ajouter(s, v * np.minimum(1, t / 0.05) * np.minimum(1, (longueur - t) / 0.18) * 0.4, debut)
    return s


def roulement_train():
    """Une rame qui avance au pas : grondement, et les bogies sur les joints, deux par deux."""
    duree, fondu = 8.0, 0.5
    n = int((duree + fondu) * SR)
    t = np.arange(n) / SR
    s = passe_bas(bruit_rose(n, 511), 240) * 0.9 + 0.10 * np.sin(2 * np.pi * 41 * t) + 0.05 * np.sin(2 * np.pi * 410 * t)
    for k in range(5):
        for d, force in ((0.0, 0.45), (0.17, 0.38), (0.74, 0.42), (0.91, 0.34)):
            i = int((k * 1.7 + d) * SR)
            c = grosse(105, 0.14, force)
            c = c + 0.06 * force * passe_haut(np.random.default_rng(k * 7 + 3).normal(0, 1, len(c)), 1800) * np.exp(-t_(0.14)[: len(c)] * 60)
            fin = min(n, i + len(c))
            s[i:fin] += c[: fin - i]
    return boucle_douce(s, fondu)


def roucoulement(graine):
    r = np.random.default_rng(graine)
    morceaux = []
    for k in range(r.integers(2, 4)):
        d = r.uniform(0.25, 0.45)
        t = t_(d)
        f = r.uniform(380, 460) * (1 - 0.15 * t / d)
        ph = 2 * np.pi * np.cumsum(f) / SR
        am = 0.6 + 0.4 * np.sin(2 * np.pi * 28 * t)
        v = (np.sin(ph) + 0.3 * np.sin(2 * ph)) * am * np.sin(np.pi * t / d)
        morceaux += [v, np.zeros(int(0.08 * SR))]
    return np.concatenate(morceaux)


def fontaine():
    duree = 10.0
    n = int(duree * SR)
    s = passe_haut(passe_bas(np.random.default_rng(31).normal(0, 1, n), 4500), 300) * 0.4
    r = np.random.default_rng(32)
    for k in range(260):
        # Gouttes : petites notes qui montent.
        d = 0.03
        t = t_(d)
        f = r.uniform(700, 1800)
        ph = 2 * np.pi * np.cumsum(f * (1 + 1.5 * t / d)) / SR
        i = int(r.uniform(0, duree - 0.1) * SR)
        s[i:i + len(t)] += np.sin(ph) * np.exp(-t * 90) * r.uniform(0.05, 0.2)
    return boucle_douce(s, 0.5)


def porte():
    n = int(0.9 * SR)
    t = t_(0.9)
    # Grincement : une fréquence qui hésite, puis le bruit sourd du battant.
    f = 520 + 160 * np.sin(2 * np.pi * 3.1 * t) + 90 * np.sin(2 * np.pi * 11 * t)
    ph = 2 * np.pi * np.cumsum(f) / SR
    grince = np.sign(np.sin(ph)) * 0.08 * np.minimum(1, t / 0.1) * np.maximum(0, 1 - t / 0.55)
    s = passe_bas(grince, 2500)
    coup = grosse(70, 0.35, 0.9)
    i = int(0.55 * SR)
    s[i:i + len(coup)] += coup[: n - i]
    return s


def applaudissements(mecanique=False, duree=4.0, graine=41):
    """Le vrai public applaudit en désordre ; la piste de Clovis répète le même motif à l'identique."""
    n = int(duree * SR)
    s = np.zeros(n)
    r = np.random.default_rng(graine)
    if mecanique:
        motif = [(r.uniform(0, 0.5), r.uniform(0.4, 1)) for k in range(40)]
        claq = caisse(0.025, 1, graine=1, coupure=5000)
        for rep in range(int(duree / 0.5)):
            for d, a in motif:
                i = int((rep * 0.5 + d) * SR)
                if i + len(claq) < n:
                    s[i:i + len(claq)] += claq * a
        s += 0.02 * np.sin(2 * np.pi * 60 * t_(duree))
        return s
    for k in range(int(duree * 160)):
        claq = caisse(r.uniform(0.015, 0.035), r.uniform(0.3, 1), graine=int(r.integers(0, 1e6)), coupure=r.uniform(2500, 7000))
        i = int(r.uniform(0, duree - 0.05) * SR)
        s[i:i + len(claq)] += claq
    return s * np.minimum(1, t_(duree) / 0.2) * np.minimum(1, (duree - t_(duree)) / 1.2)


def babil(hauteur, graine, syllabes=10):
    """Petite « voix » de personnage, façon jeu : syllabes chantonnées sur des voyelles."""
    r = np.random.default_rng(graine)
    voyelles = [(730, 1090), (270, 2290), (300, 870), (530, 1840), (570, 840)]
    morceaux = []
    for k in range(syllabes):
        d = r.uniform(0.06, 0.11)
        t = t_(d)
        f0 = hauteur * (1 + 0.12 * r.normal()) * (1 + 0.1 * t / d)
        ph = 2 * np.pi * np.cumsum(f0) / SR
        F1, F2 = voyelles[r.integers(0, len(voyelles))]
        v = np.zeros_like(t)
        for h in range(1, 14):
            fh = f0 * h
            v += np.sin(h * ph) * (np.exp(-((fh - F1) / 180) ** 2) + 0.6 * np.exp(-((fh - F2) / 250) ** 2) + 0.05 / h)
        morceaux += [v * np.sin(np.pi * t / d) ** 0.7, np.zeros(int(r.uniform(0.01, 0.04) * SR))]
    return np.concatenate(morceaux)


def boire():
    s = np.zeros(int(1.0 * SR))
    for k in range(3):
        d = 0.14
        t = t_(d)
        ph = 2 * np.pi * np.cumsum(220 * (1 + 2 * t / d)) / SR
        g = np.sin(ph) * np.sin(np.pi * t / d)
        i = int((0.1 + k * 0.28) * SR)
        s[i:i + len(g)] += g
    return passe_bas(s, 1500)


def papier():
    n = int(0.5 * SR)
    b = passe_haut(np.random.default_rng(51).normal(0, 1, n), 1800)
    return b * (0.4 + 0.6 * np.abs(np.sin(np.pi * np.arange(n) / n * 5))) * enveloppe(n, 0.01, 0.2, 0, 0.05)


def manger():
    """Trois bouchées : un croquant bref, puis une mastication plus sourde."""
    r = np.random.default_rng(61)
    s = np.zeros(int(1.3 * SR))
    for k in range(3):
        n = int(0.10 * SR)
        croc = passe_haut(r.normal(0, 1, n), 1500) * (r.random(n) > 0.55) * enveloppe(n, 0.002, 0.035, 0, 0.02)
        i = int((0.05 + k * 0.40) * SR)
        s[i:i + n] += croc
        m = int(0.14 * SR)
        mache = passe_bas(r.normal(0, 1, m), 700) * np.sin(np.pi * np.arange(m) / m) * 0.7
        j = i + int(0.17 * SR)
        s[j:j + m] += mache
    return passe_bas(s, 5200)


def pieces():
    """Quelques pièces qui tintent dans une bourse."""
    r = np.random.default_rng(62)
    s = np.zeros(int(0.9 * SR))
    for k in range(5):
        d = 0.35
        t = t_(d)
        f = 2900 * (1 + 0.35 * r.random())
        son = sum(np.sin(2 * np.pi * f * h * t) * np.exp(-t * (14 + 9 * j)) / (j + 1) for j, h in enumerate((1.0, 1.51, 2.31)))
        i = int((0.02 + k * 0.075 + 0.02 * r.random()) * SR)
        s[i:i + len(son)] += son * (0.5 + 0.5 * r.random())
    return s


def lame(sortir=True):
    """Une lame qui glisse dans son fourreau : le chant du métal monte quand elle sort,
    descend et se ferme d'un petit choc quand elle rentre."""
    r = np.random.default_rng(71 if sortir else 72)
    duree = 0.95 if sortir else 0.5
    t = t_(duree)
    n = len(t)
    glisse = 0.26 if sortir else 0.30
    x = np.clip(t / glisse, 0, 1)
    frotte = passe_haut(r.normal(0, 1, n), 2600) * np.where(t < glisse, np.sin(np.pi * x) ** 0.7, 0) * 0.5
    chant = np.zeros(n)
    for k, f in enumerate((2350, 3480, 4710, 6240)):
        glissement = f * (0.86 + 0.14 * x) if sortir else f * (1.0 - 0.16 * x)
        phase = 2 * np.pi * np.cumsum(glissement) / SR
        force = x ** 1.5 * np.exp(-np.maximum(0, t - glisse) * (5 + 2.2 * k)) if sortir else (1 - x) * 0.5
        chant += np.sin(phase + k) * force / (k + 1.6)
    s = frotte + chant * 0.6
    if not sortir:
        i = int(glisse * SR)
        m = n - i
        s[i:] += passe_bas(r.normal(0, 1, m), 1800) * np.exp(-np.arange(m) / SR * 45) * 1.6
    return s * np.minimum(1.0, (n - np.arange(n)) / (0.03 * SR))


def fendre():
    """L'air fendu par la lame : un souffle dont la hauteur monte puis retombe."""
    r = np.random.default_rng(73)
    t = t_(0.42)
    n = len(t)
    b = r.normal(0, 1, n)
    grave, moyen, clair = passe_bas(b, 700), passe_bas(passe_haut(b, 700), 1900), passe_haut(b, 2400)
    x = t / t[-1]
    bosse = np.exp(-((x - 0.42) / 0.17) ** 2)
    pointe = np.exp(-((x - 0.45) / 0.09) ** 2)
    return grave * bosse * 0.9 + moyen * bosse * 1.2 + clair * pointe * 0.7


def alarme():
    """Alarme de voiture de dessin animé : deux notes qui se chamaillent, puis un klaxon vexé."""
    morceaux = []
    for k in range(7):
        t = t_(0.24)
        f = 940 if k % 2 == 0 else 700
        s = sum(np.sin(2 * np.pi * f * h * t) / h for h in (1, 3, 5))
        morceaux.append(s * np.minimum(1, np.minimum(t, t[-1] - t) / 0.008))
    morceaux.append(np.zeros(int(0.12 * SR)))
    for d in (0.16, 0.5):
        t = t_(d)
        s = sum(np.sin(2 * np.pi * f * h * t) / h for f in (392, 494) for h in (1, 2, 3, 4))
        morceaux.append(s * 0.8 * np.minimum(1, np.minimum(t, t[-1] - t) / 0.01))
        morceaux.append(np.zeros(int(0.08 * SR)))
    return passe_bas(np.concatenate(morceaux), 4200)


def cliquetis(instants, graine, coupure=2600, creux=0.0):
    """Une suite de petits chocs mécaniques ; `creux` ajoute un coup sourd au dernier."""
    r = np.random.default_rng(graine)
    s = np.zeros(int((instants[-1] + 0.35) * SR))
    for i in instants:
        m = int(0.05 * SR)
        choc = passe_bas(r.normal(0, 1, m), coupure) * np.exp(-np.arange(m) / SR * 130)
        choc += np.sin(2 * np.pi * (1250 + 500 * r.random()) * np.arange(m) / SR) * np.exp(-np.arange(m) / SR * 95) * 0.4
        d = int(i * SR)
        s[d:d + m] += choc * (0.7 + 0.3 * r.random())
    if creux:
        coup = grosse(82, 0.26, creux)
        d = int(instants[-1] * SR)
        s[d:d + len(coup)] += coup[:len(s) - d]
    return s


def fouille():
    """Une main qui farfouille : tissu froissé, bricoles qui s'entrechoquent."""
    r = np.random.default_rng(76)
    n = int(0.7 * SR)
    t = np.arange(n) / SR
    froisse = passe_bas(passe_haut(r.normal(0, 1, n), 500), 3200)
    vagues = np.zeros(n)
    for centre in (0.10, 0.27, 0.47):
        vagues += np.exp(-((t - centre) / 0.055) ** 2) * (0.6 + 0.4 * r.random())
    s = froisse * vagues
    petit = cliquetis([0.06, 0.18, 0.33, 0.36], 77, 4200) * 0.35
    m = min(n, len(petit))
    s[:m] += petit[:m]
    return s * np.minimum(1.0, (n - np.arange(n)) / (0.05 * SR))


def guet():
    """« ! » : deux cordes pincées qui grincent ensemble, on vient de se faire voir."""
    s = np.zeros(int(0.8 * SR))
    for k, (note, force) in enumerate(((3, 1.0), (9, 0.9), (14, 0.8))):
        son = corde(note_hz(note), 0.7, force, 0.55, graine=80 + k)
        d = int(0.018 * k * SR)
        m = min(len(son), len(s) - d)
        s[d:d + m] += son[:m]
    coup = grosse(110, 0.2, 0.5)
    s[:len(coup)] += coup
    return s


# --- Le guet, la bagarre ---------------------------------------------------------------

def sifflet():
    """Sifflet à roulette : un coup bref, un coup long, et la bille qui tourne dedans."""
    r = np.random.default_rng(81)
    morceaux = []
    for d in (0.15, 0.62):
        t = t_(d)
        bille = np.sin(2 * np.pi * 37 * t + 0.6 * np.sin(2 * np.pi * 5 * t))
        f = 2320 * (1 + 0.013 * bille) * (1 - 0.07 * np.exp(-t * 70))
        ph = 2 * np.pi * np.cumsum(f) / SR
        s = np.sin(ph) + 0.55 * np.sin(ph * 1.083) + 0.18 * np.sin(2 * ph)
        s += passe_haut(r.normal(0, 1, len(t)), 2200) * 0.22
        s *= 0.66 + 0.34 * bille
        s *= np.minimum(1, t / 0.012) * np.minimum(1, (d - t) / 0.045)
        morceaux += [s, np.zeros(int(0.055 * SR))]
    return np.concatenate(morceaux)


def partiels(freqs, duree, chute, graine=0):
    """Un objet qu'on frappe : des sinus inharmoniques, les aigus s'éteignent plus vite."""
    t = t_(duree)
    r = np.random.default_rng(graine)
    s = np.zeros_like(t)
    for k, f in enumerate(freqs):
        s += np.sin(2 * np.pi * f * t + r.uniform(0, 6)) * np.exp(-t * chute * (1 + 0.45 * k)) / (1 + 0.5 * k)
    return s * np.minimum(1, t / 0.001) * np.minimum(1, (duree - t) / 0.03)


def ajouter(s, son, debut):
    d = int(debut * SR)
    m = min(len(son), len(s) - d)
    s[d:d + m] += son[:m]


def menottes():
    """Cric-cric-clac, deux fois."""
    s = np.zeros(int(0.95 * SR))
    for main, depart in enumerate((0.02, 0.40)):
        for k in range(9):
            cran = partiels((3100 + 90 * k, 5200, 7300), 0.03, 170, graine=k)
            ajouter(s, cran * 0.35, depart + 0.017 * k)
        ajouter(s, partiels((1850, 2960, 4420), 0.25, 26, graine=20 + main), depart + 0.17)
        ajouter(s, caisse(0.03, 0.8, graine=40 + main, coupure=5000), depart + 0.17)
    return s


def grille_fermee():
    """La porte de la cellule : elle grince, puis elle claque."""
    s = np.zeros(int(1.9 * SR))
    t = t_(0.42)
    f = 610 + 260 * (t / 0.42) ** 2 + 26 * np.sin(2 * np.pi * 23 * t)
    ph = 2 * np.pi * np.cumsum(f) / SR
    grince = passe_haut(np.sign(np.sin(ph)) * 0.4 + np.sin(2.01 * ph), 500)
    grince *= np.sin(np.pi * t / 0.42) ** 0.6 * (0.6 + 0.4 * np.sin(2 * np.pi * 31 * t))
    ajouter(s, passe_bas(grince, 3000) * 0.28, 0.02)
    ajouter(s, partiels((196, 311, 468, 733, 1090, 1610), 1.35, 3.4, graine=83), 0.47)
    ajouter(s, grosse(70, 0.35, 1.3), 0.47)
    ajouter(s, caisse(0.06, 0.9, graine=84, coupure=3500), 0.47)
    ajouter(s, partiels((2150, 3380), 0.12, 45, graine=85) * 0.4, 0.60)
    return s


def feuillage():
    """Des branches qu'on écarte pour s'accroupir dedans."""
    r = np.random.default_rng(86)
    n = int(0.85 * SR)
    t = np.arange(n) / SR
    vent = passe_haut(r.normal(0, 1, n), 2300)
    bosses = np.zeros(n)
    for centre, large, force in ((0.12, 0.05, 1.0), (0.27, 0.06, 0.7), (0.42, 0.05, 0.9), (0.62, 0.07, 0.4)):
        bosses += force * np.exp(-((t - centre) / large) ** 2)
    s = vent * bosses * (0.75 + 0.25 * r.random(n))
    for i in (0.10, 0.24, 0.40, 0.44):
        ajouter(s, caisse(0.018, 1.6, graine=int(i * 100), coupure=3000), i)
    return s


def verre():
    """Des bouteilles qui se cognent dans un sac."""
    s = np.zeros(int(0.75 * SR))
    for k, (i, f) in enumerate(((0.02, 1880), (0.11, 2230), (0.25, 2010))):
        ajouter(s, partiels((f, f * 2.32, f * 3.94), 0.42, 13, graine=k) * (1.0 - 0.22 * k), i)
    return s


def rire():
    """Un rire de dessin animé : six « ha » qui dégringolent."""
    r = np.random.default_rng(87)
    s = np.zeros(int(1.25 * SR))
    for k in range(6):
        d = 0.115
        t = t_(d)
        f0 = 245 * (1.12 - 0.055 * k) * (1 + 0.10 * np.sin(np.pi * t / d))
        ph = np.cumsum(f0) / SR
        source = 2 * (ph % 1.0) - 1
        voix = sum(a * (passe_bas(passe_haut(source, f * 0.82), f * 1.18)) for f, a in ((780, 1.0), (1250, 0.7), (2600, 0.25)))
        voix *= np.sin(np.pi * t / d) ** 0.7
        souffle = passe_bas(passe_haut(r.normal(0, 1, int(0.045 * SR)), 900), 3200) * 0.10
        ajouter(s, souffle, 0.02 + 0.185 * k)
        ajouter(s, voix * (1.0 - 0.09 * k), 0.055 + 0.185 * k)
    return s


def coup_poing():
    """PAF : un claquement sec sur un gros coussin."""
    s = np.zeros(int(0.30 * SR))
    ajouter(s, caisse(0.05, 1.0, graine=88, coupure=3800), 0.0)
    ajouter(s, passe_haut(caisse(0.018, 0.9, graine=89, coupure=8000), 1500), 0.0)
    ajouter(s, grosse(92, 0.22, 1.3), 0.004)
    return s


def coup_lame():
    """BONK : le plat de la lame sur un crâne de dessin animé, entre la casserole et la cloche."""
    s = np.zeros(int(0.75 * SR))
    t = t_(0.7)
    tombe = 1 + 0.10 * np.exp(-t * 28)
    for k, f in enumerate((388, 655, 1013, 1642)):
        ph = 2 * np.pi * np.cumsum(f * tombe) / SR
        s[: len(t)] += np.sin(ph) * np.exp(-t * (7 + 5 * k)) / (1 + 0.55 * k)
    ajouter(s, grosse(120, 0.12, 0.8), 0.0)
    ajouter(s, caisse(0.02, 0.7, graine=90, coupure=5000), 0.0)
    return s


def coup_mousse():
    """BOING : un gros boudin de mousse qui s'écrase et rebondit."""
    s = np.zeros(int(0.42 * SR))
    ajouter(s, caisse(0.07, 1.0, graine=91, coupure=1300), 0.0)
    t = t_(0.36)
    f = 150 + 85 * np.exp(-t * 9) + 26 * np.sin(2 * np.pi * 17 * t) * np.exp(-t * 5)
    ph = 2 * np.pi * np.cumsum(f) / SR
    ressort = (np.sin(ph) + 0.35 * np.sin(2 * ph) + 0.12 * np.sin(3 * ph)) * np.exp(-t * 11)
    ajouter(s, ressort * 0.75, 0.012)
    return s


def parade():
    """TING : la parade au bon moment, claire et longue."""
    s = np.zeros(int(1.1 * SR))
    ajouter(s, partiels((1760, 2794, 4435, 5920), 1.05, 4.2, graine=92), 0.0)
    ajouter(s, partiels((3520, 5588), 0.7, 7, graine=93) * 0.35, 0.05)
    ajouter(s, caisse(0.012, 0.8, graine=94, coupure=9000), 0.0)
    return s


def etoiles():
    """Les petites étoiles tournent autour de la tête."""
    s = np.zeros(int(2.0 * SR))
    for k, n in enumerate((19, 26, 22, 28, 24, 31, 26, 22, 19)):
        ajouter(s, cloche(note_hz(n), 0.7, 0.8 * (1 - 0.07 * k)), 0.02 + 0.135 * k)
    t = np.arange(len(s)) / SR
    return s * (0.8 + 0.2 * np.sin(2 * np.pi * 6.5 * t))


def prise():
    """Un gantelet qui se plaque sur la pierre : un petit choc de métal, puis le grattement des doigts."""
    s = np.zeros(int(0.24 * SR))
    ajouter(s, passe_bas(caisse(0.05, 1.0, graine=95, coupure=2200), 1800), 0.0)
    ajouter(s, partiels((1530, 2420, 3890), 0.14, 34, graine=96) * 0.30, 0.0)
    n = int(0.13 * SR)
    r = np.random.default_rng(97)
    gratte = passe_haut(r.normal(0, 1, n), 1900) * np.sin(np.pi * np.arange(n) / n) ** 1.5
    ajouter(s, gratte * (0.6 + 0.4 * np.sign(np.sin(2 * np.pi * 62 * np.arange(n) / SR))) * 0.16, 0.055)
    return s


def hisse():
    """Il se rétablit : l'armure frotte sur le rebord, trois plaques tintent, une botte se pose."""
    s = np.zeros(int(0.85 * SR))
    n = int(0.42 * SR)
    r = np.random.default_rng(98)
    frotte = passe_bas(passe_haut(r.normal(0, 1, n), 700), 3000) * np.sin(np.pi * np.linspace(0, 1, n) ** 0.7) ** 1.3
    ajouter(s, frotte * 0.30, 0.0)
    for k, (d, f) in enumerate(((0.07, 1720), (0.21, 2210), (0.33, 1930))):
        ajouter(s, partiels((f, f * 1.58, f * 2.61), 0.18, 26, graine=99 + k) * 0.22, d)
    ajouter(s, pas(93) * 0.9, 0.50)
    ajouter(s, pas(94) * 0.6, 0.63)
    return s


def chute():
    """Un roi en armure qui arrive en bas : le choc, la ferraille, et une pièce qui tourne avant de se taire."""
    s = np.zeros(int(1.9 * SR))
    ajouter(s, grosse(66, 0.40, 1.5), 0.0)
    ajouter(s, caisse(0.09, 1.1, graine=103, coupure=2600), 0.0)
    r = np.random.default_rng(104)
    for k in range(11):
        f = r.uniform(900, 2600)
        ajouter(s, partiels((f, f * 1.47, f * 2.35, f * 3.2), 0.30, 15, graine=105 + k) * 0.42 * 0.88 ** k, 0.012 + 0.030 * k * (1 + 0.06 * k))
    d, ecart = 0.62, 0.125
    while d < 1.55:
        ajouter(s, partiels((2050, 3280, 4900), 0.12, 38, graine=130) * 0.24 * (0.35 + 0.65 * ecart / 0.125), d)
        d += ecart
        ecart = max(ecart * 0.84, 0.016)
    return s


def ambiance_pluie():
    """L'averse : un souffle large, le crépitement des gouttes sur la pierre, et une gouttière qui coule."""
    duree = 17.0
    n = int(duree * SR)
    r = np.random.default_rng(1409)
    t = t_(duree)
    souffle = passe_haut(passe_bas(r.normal(0, 1, n), 7000), 900) * 0.16
    fond = passe_bas(bruit_rose(n, 1410), 700) * 0.30
    s = (souffle + fond) * (0.88 + 0.12 * np.sin(2 * np.pi * t / 8.0))
    for k in range(2600):
        # Une goutte : un petit choc mat, parfois une note brève (elle tombe dans une flaque).
        i = int(r.uniform(0, duree - 0.08) * SR)
        m = int(r.uniform(0.004, 0.014) * SR)
        force = r.uniform(0.02, 0.11) ** 1.2
        s[i:i + m] += r.normal(0, 1, m) * np.exp(-np.arange(m) / m * 5) * force
        if k % 9 == 0:
            tt = t_(r.uniform(0.02, 0.05))
            f = r.uniform(900, 2300)
            s[i:i + len(tt)] += np.sin(2 * np.pi * np.cumsum(f * (1 + 6 * tt)) / SR) * np.exp(-tt * 90) * force * 1.6
    # La gouttière : des bulles graves qui se suivent.
    for k in range(260):
        i = int(r.uniform(0, duree - 0.15) * SR)
        tt = t_(r.uniform(0.03, 0.08))
        f = r.uniform(260, 620)
        s[i:i + len(tt)] += np.sin(2 * np.pi * np.cumsum(f * (1 + 4 * tt)) / SR) * np.sin(np.pi * tt / tt[-1]) * 0.035
    return boucle_douce(s)


def tissage():
    """Les fils d'or se tissent : un arpège de harpe qui monte, des paillettes, un souffle qui passe."""
    s = np.zeros(int(3.4 * SR))
    for k, demi in enumerate((-12, -5, 0, 3, 7, 10, 12, 15, 19, 22, 24, 27, 31)):
        c = corde(note_hz(demi), 1.6, 0.30 + 0.02 * k, 0.75, 1500 + k)
        ajouter(s, c, 0.05 + 0.085 * k)
    r = np.random.default_rng(1434)
    for k in range(26):
        ajouter(s, cloche(note_hz(r.choice([24, 27, 31, 34, 36, 39])), 0.7, 0.05 + 0.05 * r.random()), 0.5 + 2.0 * r.random())
    n = len(s)
    vent = passe_haut(passe_bas(r.normal(0, 1, n), 3800), 500)
    s += vent * np.sin(np.pi * np.minimum(1.0, np.arange(n) / n * 1.25)) ** 2 * 0.045
    return s


def tram_z():
    """Le Tram Z : une nappe qui flotte, une horloge au loin et des clochettes qui tournent en rond (boucle de 8 s)."""
    n = 8 * SR
    t = np.arange(n) / SR
    s = np.zeros(n)
    r = np.random.default_rng(1409)
    # Des fréquences au huitième de hertz : la boucle se referme sans couture.
    for demi, force in ((-24, 0.90), (-17, 0.55), (-9, 0.42), (-5, 0.36), (2, 0.24), (10, 0.13)):
        for ecart in (-1, 0, 1):
            f = (round(note_hz(demi) * 8) + ecart) / 8
            s += force / 3 * np.sin(2 * np.pi * (f * t + r.random()))
    s *= 0.74 + 0.26 * np.sin(2 * np.pi * t / 8 - 1.2)

    def en_rond(son, debut):
        i = (int(debut * SR) + np.arange(len(son))) % n
        np.add.at(s, i, son)

    for k, demi in enumerate((22, 29, 27, 34, 31, 27, 36, 34, 29, 22, 31, 27, 34, 39, 31, 29)):
        en_rond(cloche(note_hz(demi), 1.8, 0.16), 0.5 * k)
    for k in range(8):
        en_rond(partiels([1900, 2650, 3900] if k % 2 == 0 else [1400, 2050, 3000], 0.09, 60, 1472 + k) * 0.13, 0.25 + k)
    souffle = passe_haut(passe_bas(r.normal(0, 1, n), 1500), 300)
    s += souffle * (0.030 + 0.022 * np.sin(2 * np.pi * t / 4))
    return s


def case_manga():
    """Une case qui claque : la feuille fend l'air, puis un coup de taiko et un claquement de bois."""
    s = np.zeros(int(0.75 * SR))
    r = np.random.default_rng(1456)
    m = int(0.13 * SR)
    souffle = passe_haut(r.normal(0, 1, m), 1800) * np.linspace(0, 1, m) ** 2 * 0.30
    s[:m] += souffle
    ajouter(s, grosse(62, 0.5, 1.0), 0.12)
    ajouter(s, partiels([1020, 1530, 2210], 0.16, 38, 1457) * 0.35, 0.12)
    return s


def pixels():
    """Un contrat qui part en carrés : des bips qui dégringolent et se clairsèment."""
    s = np.zeros(int(1.5 * SR))
    r = np.random.default_rng(1472)
    for k in range(46):
        ou = 1.25 * (k / 46.0) ** 1.4
        tt = t_(0.035 + 0.03 * r.random())
        f = 1900 * 2 ** (-2.6 * ou) * r.choice([1.0, 1.26, 1.5])
        ajouter(s, np.sign(np.sin(2 * np.pi * f * tt)) * np.exp(-tt * 40) * 0.16 * (1.1 - ou * 0.7), ou)
    return passe_bas(s, 6500)


def voix_de_bete(duree, hauteur, bouche, chevrote=(0.0, 0.0), souffle=0.04, graine=0):
    """Un cri de bête de parchemin. `hauteur` et `bouche` : points (instant, valeur) ; la bouche s'ouvre de 0 à 1.
    `chevrote` : battements par seconde, et profondeur."""
    t = t_(duree)
    f0 = np.interp(t, *zip(*hauteur)) * (1 + 0.035 * chevrote[1] * np.sin(2 * np.pi * chevrote[0] * t))
    ouvert = np.interp(t, *zip(*bouche))
    ph = 2 * np.pi * np.cumsum(f0) / SR
    s = np.zeros_like(t)
    for h in range(1, 32):
        fh = f0 * h
        s += np.sin(h * ph + h * h * 0.4) * (np.exp(-((fh - (260 + 380 * ouvert)) / 130) ** 2)
            + (0.10 + 0.55 * ouvert) * np.exp(-((fh - (800 + 900 * ouvert)) / 210) ** 2) + 0.22 * ouvert * np.exp(-((fh - 2650) / 320) ** 2) + 0.05 / h)
    s += passe_bas(np.random.default_rng(graine).normal(0, 1, len(t)), 2200) * souffle * ouvert
    return s * (1 - chevrote[1] * (0.35 + 0.35 * np.sin(2 * np.pi * chevrote[0] * t + 0.8)))


def mouton():
    """« Bêêê » : la voix tremble, la bouche s'ouvre d'un coup."""
    s = voix_de_bete(0.95, [(0, 300), (0.08, 352), (0.6, 338), (0.95, 290)], [(0, 0), (0.07, 0.85), (0.8, 0.9), (0.95, 0.5)], (8.6, 1.0), 0.05, 21)
    return s * enveloppe(len(s), 0.03, 9, 0.8, 0.22)


def vache():
    """« Meuuuh » : les lèvres fermées, puis tout le pré."""
    s = voix_de_bete(1.7, [(0, 112), (0.3, 138), (0.9, 146), (1.7, 98)], [(0, 0), (0.22, 0.05), (0.55, 0.62), (1.2, 0.55), (1.7, 0.1)], (5.0, 0.12), 0.07, 22)
    return s * enveloppe(len(s), 0.12, 9, 0.85, 0.35)


def trompette():
    """Un héraut de marge : trois notes fières, et la quatrième se prend les pieds dans le tapis."""
    s = np.zeros(int(1.65 * SR))
    for k, (n, d) in enumerate(((-7, 0.10), (-7, 0.10), (-7, 0.10), (0, 0.24))):
        ajouter(s, cuivre(note_hz(n), d, 1.0), 0.02 + (0.115 * k))
    t = t_(0.95)
    # La note tenue craque : elle décroche d'un ton, se rattrape, et s'éteint en canard.
    monte = np.interp(t, [0, 0.22, 0.27, 0.36, 0.42, 0.7, 0.95], [5, 5, 3.2, 3.0, 5.2, 5.0, 3.4])
    ph = 2 * np.pi * np.cumsum(note_hz(0) * 2 ** (monte / 12)) / SR
    e = enveloppe(len(t), 0.03, 4, 0.7, 0.16)
    note = sum(np.sin(h * ph + 0.3 * h) * e ** (0.7 + 0.22 * h) / (1 + (h * 587 / 1500) ** 2) for h in range(1, 14))
    ajouter(s, note * 0.42, 0.64)
    return s


def logo():
    """Les lettres sautent un rail : la roue grince, puis huit petits chocs se suivent et le dernier sonne."""
    s = np.zeros(int(1.6 * SR))
    r = np.random.default_rng(1880)
    t = t_(0.30)
    ph = 2 * np.pi * np.cumsum(1750 + 700 * t / 0.30 + 60 * np.sin(2 * np.pi * 31 * t)) / SR
    grince = (np.sin(ph) + 0.5 * np.sin(2.02 * ph)) * (0.5 + 0.5 * passe_bas(r.normal(0, 1, len(t)), 90) / 0.06).clip(0, 1)
    ajouter(s, grince * np.sin(np.pi * t / 0.30) * 0.05, 0.0)
    for k in range(8):
        ou = 0.10 + 0.075 * k
        ajouter(s, grosse(120 + 9 * k, 0.12, 0.35), ou)
        ajouter(s, partiels([410 + 37 * k, 930 + 61 * k, 1710 + 90 * k], 0.20, 26, 70 + k) * 0.16, ou)
    ajouter(s, partiels([523, 1254, 2290, 3410], 0.75, 5.5, 88) * 0.26, 0.70)
    return passe_bas(s, 7000)


def tampon():
    """Le tampon de la mairie : poum sur la table, puis l'encre qui se décolle."""
    s = np.zeros(int(0.42 * SR))
    r = np.random.default_rng(33)
    ajouter(s, grosse(88, 0.20, 1.0), 0.01)
    n = int(0.05 * SR)
    ajouter(s, passe_bas(r.normal(0, 1, n), 2100) * enveloppe(n, 0.001, 0.012, 0, 0.01) * 0.7, 0.01)
    n = int(0.10 * SR)
    ajouter(s, passe_haut(r.normal(0, 1, n), 2600) * np.sin(np.pi * np.arange(n) / n) ** 2 * 0.10, 0.19)
    return s


def bouton():
    """Un bouton de parchemin : un petit toc de bois, sec."""
    s = np.zeros(int(0.14 * SR))
    ajouter(s, partiels([760, 1290, 2140], 0.10, 62, 34) * 0.55, 0.004)
    ajouter(s, caisse(0.03, 0.30, graine=35, coupure=3200), 0.002)
    return s


def dechirer():
    """Une page qu'on déchire en deux gestes : le papier crépite, de plus en plus aigu."""
    s = np.zeros(int(0.95 * SR))
    r = np.random.default_rng(36)
    for debut, d, force in ((0.02, 0.30, 0.8), (0.40, 0.42, 1.0)):
        n = int(d * SR)
        x = np.arange(n) / n
        fibres = np.interp(np.arange(n), np.arange(n // 160 + 2) * 160, r.uniform(0.05, 1, n // 160 + 2)) ** 2
        b = r.normal(0, 1, n)
        grain = passe_haut(b, 1500) * (1 - x) + passe_haut(b, 3800) * x * 1.3
        ajouter(s, passe_bas(grain, 7200) * fibres * np.minimum(1, x * 14) * np.minimum(1, (1 - x) * 9) * force, debut)
    return s


def main():
    dossier = sys.argv[1] if len(sys.argv) > 1 else "sons"
    voulus = sys.argv[2:]
    os.makedirs(dossier, exist_ok=True)
    reverb = "aecho=0.8:0.6:60|120:0.25|0.15"
    grande = "aecho=0.8:0.7:90|180|260:0.3|0.2|0.12"
    a_faire = [
        ("musique_ville_jour", lambda: ville_jour(), True, reverb),
        ("musique_ville_nuit", lambda: ville_nuit(), True, grande),
        ("musique_theatre", lambda: theatre(), True, grande),
        ("musique_cinematique", lambda: medieval(), True, grande),
        ("musique_poursuite", lambda: poursuite(), True, "volume=0.55"),
        ("musique_titre", titre, True, "volume=0.8"),
        ("jingle_quete", lambda: jingle([0, 4, 7, 12, 16], 0.12), True, reverb),
        ("jingle_objet", lambda: jingle([7, 12, 19], 0.08, tenue=0.9), True, reverb),
        ("jingle_bon", lambda: jingle([12, 19], 0.07, tenue=0.6), True, None),
        ("jingle_faux", lambda: jingle([-2, -8], 0.12, instrument=piano_e, tenue=0.5), True, None),
        ("ambiance_ville", ambiance_ville, False, None),
        ("ambiance_salle", ambiance_salle, False, grande),
        ("ambiance_pluie", ambiance_pluie, False, None),
        ("tissage", tissage, False, grande),
        ("tram_z", tram_z, False, None),
        ("case_manga", case_manga, False, reverb),
        ("pixels", pixels, False, None),
        ("trompette", trompette, False, reverb),
        ("mouton", mouton, False, reverb),
        ("vache", vache, False, reverb),
        ("logo", logo, False, reverb),
        ("tampon", tampon, False, None),
        ("bouton", bouton, False, None),
        ("dechirer", dechirer, False, None),
        ("declencheur", lambda: cliquetis([0.005, 0.09], 79, 3200), False, None),
        ("tram_roulement", roulement_tram, False, None),
        ("tram_cloche", cloche_tram, False, reverb),
        ("moteur_bus", lambda: moteur(6.0, 38, (1, 0.8, 0.5, 0.45, 0.2, 0.15), 0.35, 601), False, None),
        ("moteur_taxi", lambda: moteur(5.0, 62, (1, 0.45, 0.4, 0.15, 0.1), 0.22, 603), False, None),
        ("portes", portes_pneumatiques, False, None),
        ("ticket", lambda: bip((1480, 1976)), False, None),
        ("arret_demande", timbre_arret, False, None),
        ("carillon_gare", carillon_gare, False, grande),
        ("klaxon", klaxon, False, reverb),
        ("train_depart", train_avertisseur, False, grande),
        ("train_roulement", roulement_train, False, None),
        ("fontaine", fontaine, False, None),
        ("porte", porte, False, reverb),
        ("applaudissements", lambda: applaudissements(False), False, grande),
        ("applaudissements_faux", lambda: applaudissements(True), False, None),
        ("boire", boire, False, None),
        ("papier", papier, False, None),
        ("manger", manger, False, None),
        ("pieces", pieces, False, None),
        ("degainer", lambda: lame(True), False, reverb),
        ("rengainer", lambda: lame(False), False, None),
        ("fendre", fendre, False, None),
        ("alarme", alarme, False, reverb),
        ("portiere", lambda: cliquetis([0.02, 0.06, 0.19], 74, 2000, 0.9), False, None),
        ("poignee", lambda: cliquetis([0.02, 0.07, 0.24, 0.29], 75), False, None),
        ("fouille", fouille, False, None),
        ("guet", guet, False, reverb),
        ("sifflet", sifflet, False, reverb),
        ("menottes", menottes, False, None),
        ("grille", grille_fermee, False, grande),
        ("feuillage", feuillage, False, None),
        ("verre", verre, False, None),
        ("rire", rire, False, None),
        ("coup_poing", coup_poing, False, None),
        ("coup_lame", coup_lame, False, None),
        ("coup_mousse", coup_mousse, False, None),
        ("parade", parade, False, reverb),
        ("etoiles", etoiles, False, reverb),
        ("de", lambda: cliquetis([0.02, 0.15, 0.25, 0.33, 0.39, 0.43], 78, 3400), False, None),
        ("saut", lambda: pas(90) * 0.6, False, None),
        ("prise", prise, False, None),
        ("hisse", hisse, False, None),
        ("chute", chute, False, reverb),
        ("atterrissage", lambda: np.concatenate([pas(91) + pas(92), np.zeros(1000)]), False, None),
    ]
    for k in range(4):
        a_faire.append(("pas_pierre_%d" % k, lambda k=k: pas(100 + k), False, None))
        a_faire.append(("pas_bois_%d" % k, lambda k=k: pas(200 + k, bois=True), False, None))
    for k in range(3):
        a_faire.append(("pigeon_%d" % k, lambda k=k: roucoulement(300 + k), False, None))
    # Babils : une hauteur par personnage, plusieurs variantes chacun.
    for nom, hauteur in (("grave", 105), ("moyen", 150), ("aigu", 230), ("tres_aigu", 330)):
        for k in range(3):
            a_faire.append(("babil_%s_%d" % (nom, k), lambda h=hauteur, k=k: babil(h, 400 + k * 7 + int(h)), False, None))
    import sons_des_amis          # les soirées chez les amis du roi ; il se sert des instruments d'ici
    a_faire += sons_des_amis.liste()
    import sons_des_squats        # les maisons abandonnées (v43)
    a_faire += sons_des_squats.liste()
    import sons_du_dessous        # les galeries, les rats, la crue (v44)
    a_faire += sons_du_dessous.liste()
    import sons_des_fonds         # la draisine, le lac, l'ardoise (v45)
    a_faire += sons_des_fonds.liste()
    import sons_de_la_peche       # la canne, le moulinet, le frein (v50)
    a_faire += sons_de_la_peche.liste()
    import sons_de_l_orgue        # l'orage de l'orgue, les réclames, les vitraux (v58)
    a_faire += sons_de_l_orgue.liste()
    import sons_du_tram_z         # le Tram Z vu du dedans, et son composteur (v59)
    a_faire += sons_du_tram_z.liste()
    import sons_du_syndicat       # les pigeons en grève, le concours, le tribunal (v60)
    a_faire += sons_du_syndicat.liste()
    for nom, fabrique, stereo, filtres in a_faire:
        if voulus and nom not in voulus:
            continue
        chemin = os.path.join(dossier, nom + ".ogg")
        ecrire(chemin, fabrique(), stereo, filtres, qualite=3 if nom.startswith("musique") else 4)
        print(nom)


if __name__ == "__main__":
    main()
