"""Le studio : on y joue les partitions, on y mélange les pistes, on y ajoute l'écho du lieu, et il en sort un .ogg."""
import os
import subprocess
import tempfile
import wave

import numpy as np
from scipy.signal import fftconvolve

import lutherie as L
from solfege import Note, longueur

SR = L.SR
# Les lieux où l'on joue : durée de l'écho dans le grave et dans l'aigu, premiers retours, distance.
SALLES = {
    "cour": (1.5, 0.7, 0.012, 0.010),
    "salle": (1.1, 0.6, 0.008, 0.004),
    "nef": (4.6, 2.0, 0.030, 0.030),
    "plein_air": (0.8, 0.35, 0.020, 0.012),
    "nuit": (2.6, 1.1, 0.020, 0.020),
}
PINCES = {"luth", "cistre", "harpe", "psalterion", "clavecin", "pizz", "pizz_grave", "contrebasse_pizz", "glock", "clochettes", "cloches"}
_echos = {}


def echo(salle):
    """La réponse du lieu : quelques retours nets, puis une traîne de bruit qui s'éteint plus vite dans l'aigu."""
    if salle in _echos:
        return _echos[salle]
    grave, aigu, premier, recul = SALLES[salle]
    r = np.random.default_rng(1434)
    n = int((grave * 1.15 + recul) * SR)
    t = np.arange(n) / SR
    y = np.zeros((n, 2))
    for cote in (0, 1):
        bruit = r.normal(0, 1, n)
        bandes = [(120, 500, grave), (500, 2000, (grave * 2 + aigu) / 3), (2000, 6000, (grave + aigu * 2) / 3), (6000, 14000, aigu)]
        for de, vers, duree in bandes:
            y[:, cote] += L.passe(bruit, "band", [de, vers], 1) * np.exp(-6.9 * t / duree) * (1.0 if de < 2000 else 0.7 if de < 6000 else 0.35)
        y[:, cote] *= 1.0 - np.exp(-np.maximum(t - recul, 0) / 0.012)
        y[:, cote] /= np.sqrt(np.sum(y[:, cote] ** 2))
        for k in range(9):
            i = int((premier + r.uniform(0.004, 0.011) * (k + 1) * (1 + premier * 40)) * SR)
            if i < n:
                y[i, cote] += r.choice([-1, 1]) * 0.20 * 0.84 ** k
    _echos[salle] = y
    return y


ELAN = 0.25                 # la place qu'on garde avant le premier temps, en secondes


class Morceau:
    """Un morceau : son allure, sa mesure, le lieu où il se joue, et ses pistes."""

    def __init__(self, atelier, bpm, mesure=4.0, salle="cour", graine=1, balance=0.0):
        self.atelier, self.mesure, self.salle, self.balance = atelier, mesure, salle, balance
        self.r = np.random.default_rng(graine)
        self.allures = [(0.0, float(bpm))]
        self.pistes = []
        self.bruts = []

    def allure(self, temps, bpm):
        """À partir de ce temps (en noires), on va vers cette allure ; elle change peu à peu depuis la précédente."""
        self.allures.append((float(temps), float(bpm)))

    def sauter(self, temps, bpm):
        """L'allure change d'un coup."""
        self.allures.append((float(temps) - 1e-6, self.allures[-1][1]))
        self.allures.append((float(temps), float(bpm)))

    def caler(self, *reperes):
        """Des rendez-vous avec l'image : (temps en noires, seconde). Entre deux, l'allure est celle qu'il faut."""
        self.allures = []
        for (a, s), (b, u) in zip(reperes, reperes[1:]):
            v = (b - a) * 60.0 / (u - s)
            self.allures += [(float(a), v), (float(b) - 1e-6, v)]
        return self

    def ajouter(self, signal, seconde, volume=1.0, echo_=0.25):
        """Un son tout fait (deux colonnes), posé tel quel à cette seconde."""
        self.bruts.append((signal, seconde, volume, echo_))
        return self

    def secondes(self, temps):
        """Quand tombe ce temps, en secondes (l'allure varie en ligne droite d'un repère à l'autre)."""
        s = 0.0
        for (a, va), (b, vb) in zip(self.allures, self.allures[1:] + [(1e9, self.allures[-1][1])]):
            if temps <= a:
                break
            x = min(temps, b) - a
            if abs(vb - va) < 1e-9 or b > 1e8:
                s += x * 60.0 / va
            else:
                pente = (vb - va) / (b - a)
                s += 60.0 / pente * np.log((va + pente * x) / va)
        return s

    def jouer(self, instrument, notes, volume=1.0, pan=0.0, echo_=0.25, lie=0.96, souple=0.008, egrene=0.012, large=1.0, haut=0):
        """Une piste. `lie` : quelle part de sa durée une note sonne ; `souple` : l'imprécision de la main ; `egrene` : l'écart
        entre les cordes d'un accord."""
        if notes:
            self.pistes.append((instrument, [Note(n.t, n.d, n.h + haut, n.f, n.a) for n in notes], volume, pan, echo_, lie, souple, egrene, large))
        return self

    def fin(self):
        return max(longueur(p[1]) for p in self.pistes)

    def rendre(self, queue=2.5, pile=False):
        """Joue tout. Une vraie flûte commence un peu avant le temps, pour y tomber juste : le morceau commence donc avec le tout
        premier souffle, un dixième de seconde plus tôt au plus. `pile` : il commence sur le temps même (la cinématique, qui
        suit ses images)."""
        duree = self.secondes(self.fin()) + queue + ELAN
        premier = 0.0
        n = int(duree * SR)
        sec, mouille = np.zeros((n, 2)), np.zeros((n, 2))
        self.niveaux = []
        for instrument, notes, volume, pan, echo_, lie, souple, egrene, large in self.pistes:
            y = np.zeros((n, 2))
            outil = self.atelier.instrument(instrument)
            main, avant, rang = 0.0, None, 0
            for note in sorted(notes, key=lambda x: (x.t, x.h)):
                rang = rang + 1 if avant is not None and abs(note.t - avant) < 1e-6 else 0
                avant = note.t
                main = 0.7 * main + 0.3 * self.r.normal(0, souple * 1.6)
                debut = self.secondes(note.t) + (main + self.r.normal(0, souple * 0.6) if souple else 0.0) + rang * (egrene if instrument in PINCES else 0.0)
                long_ = (self.secondes(note.t + note.d) - self.secondes(note.t)) * lie
                force = float(np.clip(note.f * self.r.normal(1.0, 0.045), 0.03, 1.0))
                for h, d0, l0 in _orner(note, long_):
                    x = outil.note(h, max(l0, 0.05), force, note.a, 0)
                    depart = max(debut + d0 - outil.avance, -ELAN)
                    premier = min(premier, depart)
                    poser(y, x, depart + ELAN, pan, large)
            y *= volume
            self.niveaux.append((instrument, float(np.sqrt(np.mean(y ** 2)))))
            sec += y * (1.0 - 0.35 * echo_)
            mouille += y * echo_
        for signal, seconde, volume, echo_ in self.bruts:
            i = int((seconde + ELAN) * SR)
            x = signal[:n - i] * volume
            sec[i:i + len(x)] += x * (1.0 - 0.35 * echo_)
            mouille[i:i + len(x)] += x * echo_
        if np.any(mouille):
            e = echo(self.salle)
            for c in (0, 1):
                retour = fftconvolve(mouille[:, c] * 0.8 + mouille[:, 1 - c] * 0.2, e[:, c])[:n]
                sec[:, c] += L.passe(retour, "high", 170, 1) * 0.95
        sec = sec[int((ELAN + (0.0 if pile else premier)) * SR):]
        m = int(0.005 * SR)
        sec[:m] *= (np.arange(m) / m)[:, None]
        return sec


def _orner(note, duree):
    """Les ornements : (hauteur, départ, durée) de chaque petite note."""
    if "&" in note.a and duree > 0.16:                      # un mordant : la note, celle du dessous, la note
        bas = note.h - (1 if int(note.h) % 12 in (0, 5) else 2)
        return [(note.h, 0.0, 0.06), (bas, 0.055, 0.06), (note.h, 0.11, duree - 0.11)]
    if "%" in note.a and duree > 0.30:                      # un trille, qui s'arrête avant la fin
        haut = note.h + (1 if int(note.h) % 12 in (4, 11) else 2)
        coups = max(int(min(duree * 0.62, 1.2) / 0.078), 3)
        coups += 1 - coups % 2
        res = [(note.h if k % 2 == 0 else haut, k * 0.078, 0.085) for k in range(coups)]
        return res[:-1] + [(note.h, (coups - 1) * 0.078, duree - (coups - 1) * 0.078)]
    return [(note.h, 0.0, duree)]


def poser(piste, x, debut, pan=0.0, large=1.0):
    i = int(debut * SR)
    if i < 0:
        x, i = x[-i:], 0
    x = x[:len(piste) - i]
    if not len(x):
        return
    g, d = np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)
    if x.ndim == 1:
        piste[i:i + len(x), 0] += x * g
        piste[i:i + len(x), 1] += x * d
    else:
        milieu, cote = (x[:, 0] + x[:, 1]) * 0.5, (x[:, 0] - x[:, 1]) * 0.5 * large
        piste[i:i + len(x), 0] += (milieu + cote) * g * 1.2
        piste[i:i + len(x), 1] += (milieu - cote) * d * 1.2


def force_sonore(y, sr=SR):
    """La force telle qu'on l'entend (LUFS, d'après la norme BS.1770, sans les silences)."""
    from scipy.signal import lfilter
    z = lfilter([1.53512485958697, -2.69169618940638, 1.19839281085285], [1.0, -1.69065929318241, 0.73248077421585], y, axis=0)
    z = lfilter([1.0, -2.0, 1.0], [1.0, -1.99004745483398, 0.99007225036621], z, axis=0)
    bloc, pas = int(0.4 * sr), int(0.1 * sr)
    if len(z) < bloc:
        return -70.0
    e = np.concatenate([[0.0], np.cumsum(np.sum(z ** 2, axis=1))])
    m = (e[bloc::pas] - e[:-bloc:pas][:len(e[bloc::pas])]) / bloc
    l_ = -0.691 + 10 * np.log10(np.maximum(m, 1e-12))
    garde = m[l_ > -70]
    if not len(garde):
        return -70.0
    seuil = -0.691 + 10 * np.log10(garde.mean()) - 10
    garde = m[(l_ > -70) & (l_ > seuil)]
    return float(-0.691 + 10 * np.log10(garde.mean()))


def limiter(y, plafond=0.89):
    """Retient les crêtes sans les écraser : le volume baisse un peu avant, et remonte doucement."""
    from scipy.ndimage import maximum_filter1d, uniform_filter1d
    crete = np.max(np.abs(y), axis=1)
    gain = np.minimum(1.0, plafond / np.maximum(crete, 1e-9))
    large = int(0.012 * SR) | 1
    gain = 1.0 - maximum_filter1d(1.0 - gain, large)
    gain = uniform_filter1d(gain, large)
    return np.clip(y * gain[:, None], -plafond * 1.02, plafond * 1.02)


# La teinte d'un petit orchestre bien enregistré : la force de chaque octave, par rapport au médium (de 250 à 1000 Hz).
OCTAVES = (31.0, 63.0, 125.0, 250.0, 500.0, 1000.0, 2000.0, 4000.0, 8000.0, 16000.0)
TEINTE = (-20.0, -6.0, -3.0, -2.0, 0.0, -3.0, -8.0, -13.5, -21.0, -31.0)


def eclaircir(y, plus=6.0, moins=3.0, part=0.7):
    """De vrais instruments joués doucement sont un peu voilés : on rapproche leur teinte de celle d'un bon disque, sans forcer
    (`plus` et `moins` : au plus, en décibels), et sans rien ajouter où il n'y a rien à entendre."""
    n = 1 << 15
    fenetre = np.hanning(n)
    f = np.fft.rfftfreq(n, 1.0 / SR)
    s = np.zeros(len(f))
    m = y.mean(axis=1)
    if len(m) < 2 * n:
        m = np.concatenate([m, np.zeros(2 * n - len(m))])
    for i in range(0, len(m) - n + 1, n // 2):
        s += np.abs(np.fft.rfft(m[i:i + n] * fenetre)) ** 2
    force = np.array([10 * np.log10(s[(f >= c / 1.414) & (f < c * 1.414)].sum() + 1e-9) for c in OCTAVES])
    medium = 10 * np.log10(np.mean(10 ** (force[3:6] / 10)))
    ecart = np.clip((np.array(TEINTE) - (force - medium)) * part, -moins, plus)
    # Le grave et le médium ne montent jamais : un air sans basse reste un air sans basse.
    ecart[:4] = np.minimum(ecart[:4], 0.0)
    ecart[4:6] = np.clip(ecart[4:6], -1.5, 1.5)
    ecart[9] = min(ecart[9], ecart[8])
    # Un peu de silence au bout, pour que le début du morceau ne déteigne pas sur la fin.
    n = len(y) + SR
    gain = 10 ** (np.interp(np.log2(np.maximum(np.fft.rfftfreq(n, 1.0 / SR), 20.0)), np.log2(OCTAVES), ecart) / 20.0)
    return np.stack([np.fft.irfft(np.fft.rfft(y[:, c], n) * gain, n)[:len(y)] for c in (0, 1)], axis=1)


def finir(y, cible=-19.0, boucle=0.0, fondu=0.0, entree=0.0):
    """La dernière main : un peu de propreté dans le grave, la teinte, la bonne force. `boucle` : la durée exacte à boucler, la
    traîne revenant sur le début ; `fondu` : les dernières secondes s'éteignent."""
    y = np.stack([L.passe(y[:, c], "high", 32) for c in (0, 1)], axis=1)
    y = eclaircir(y)
    if boucle > 0.0:
        n = int(round(boucle * SR))
        trop = y[n:]
        y = y[:n].copy()
        y[:len(trop)] += trop[:n]
    else:
        fort = np.max(np.abs(y), axis=1)
        utile = np.nonzero(fort > fort.max() * 0.0012)[0]
        y = y[:min(utile[-1] + int(0.05 * SR), len(y))].copy()
        m = int(max(fondu, 0.3) * SR)
        y[-m:] *= (0.5 + 0.5 * np.cos(np.pi * np.arange(m) / m))[:, None]
    if entree > 0.0:
        m = int(entree * SR)
        y[:m] *= (0.5 - 0.5 * np.cos(np.pi * np.arange(m) / m))[:, None]
    y *= 10.0 ** ((cible - force_sonore(y)) / 20.0)
    return limiter(y)


def ecrire(chemin, y, qualite=4):
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
        nom = tmp.name
    r = np.random.default_rng(7)
    s = np.asarray(y) * 32767 + r.uniform(-0.5, 0.5, np.shape(y))
    with wave.open(nom, "wb") as w:
        w.setnchannels(2 if np.ndim(y) == 2 else 1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(np.clip(s, -32768, 32767).astype("<i2").tobytes())
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", nom, "-c:a", "libvorbis", "-q:a", str(qualite), chemin], check=True)
    os.remove(nom)
