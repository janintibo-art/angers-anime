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
        ("jingle_quete", lambda: jingle([0, 4, 7, 12, 16], 0.12), True, reverb),
        ("jingle_objet", lambda: jingle([7, 12, 19], 0.08, tenue=0.9), True, reverb),
        ("jingle_bon", lambda: jingle([12, 19], 0.07, tenue=0.6), True, None),
        ("jingle_faux", lambda: jingle([-2, -8], 0.12, instrument=piano_e, tenue=0.5), True, None),
        ("ambiance_ville", ambiance_ville, False, None),
        ("ambiance_salle", ambiance_salle, False, grande),
        ("tram_roulement", roulement_tram, False, None),
        ("tram_cloche", cloche_tram, False, reverb),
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
        ("de", lambda: cliquetis([0.02, 0.15, 0.25, 0.33, 0.39, 0.43], 78, 3400), False, None),
        ("saut", lambda: pas(90) * 0.6, False, None),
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
    for nom, fabrique, stereo, filtres in a_faire:
        if voulus and nom not in voulus:
            continue
        chemin = os.path.join(dossier, nom + ".ogg")
        ecrire(chemin, fabrique(), stereo, filtres, qualite=3 if nom.startswith("musique") else 4)
        print(nom)


if __name__ == "__main__":
    main()
