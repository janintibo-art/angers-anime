"""Les vrais bruits de la ville : ceux qui viennent d'enregistrements versés au domaine public (CC0), découpés, nettoyés, posés.

    python3 -I outils/sons/vrais_sons.py CLIPS sons
    python3 -I outils/sons/vrais_sons.py CLIPS sons merle porte feu         (seulement ceux-là, avec toutes leurs prises)

CLIPS est le dossier des enregistrements : <numéro Freesound>.wav, tirés de FSD50K (Hugging Face), uniquement ceux que leur auteur
a versés au domaine public. Le titre et l'auteur de chacun sont dans sons/CREDITS.txt. Ce que personne n'a enregistré, ou pas assez
bien, reste calculé (sons_de_la_ville.py, fabriquer_sons.py) ; les deux arrivent à la même force, sous les mêmes noms.
"""
import os
import sys
import wave
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from scipy.ndimage import uniform_filter
from scipy.signal import istft, stft

ICI = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [ICI, os.path.join(ICI, "..", "musique")]
import studio as S  # noqa: E402
from lutherie import SR, bords, passe  # noqa: E402
from sons_de_la_ville import boucler, egaliser, hasard, houle, loin, poser, rogner  # noqa: E402

CLIPS = ""
# Les bruits de sons/ gardent la force de ceux qu'ils remplacent (LUFS), pour que le reste du jeu n'ait rien à changer.
FORCES = {"porte": -17.0, "boire": -13.0, "glop": -13.0, "pieces": -13.0, "papier": -13.0, "dechirer": -14.0, "vache": -14.0, "mouton": -14.5,
          "canard": -12.0, "applaudissements": -18.5, "feu": -20.0, "fontaine": -10.0, "tic_tac": -21.7, "ronron": -23.0, "verse": -17.0,
          "pas_pierre": -25.3, "pas_mouille": -19.5, "pas_herbe": -20.0, "pas_gravier": -20.4, "pas_bois": -19.6, "pas_eau": -18.0}


# --- La table de découpe --------------------------------------------------------------------------------

def lire(numero):
    with wave.open(os.path.join(CLIPS, "%s.wav" % numero)) as w:
        x = np.frombuffer(w.readframes(w.getnframes()), "<i2").reshape(-1, w.getnchannels())[:, 0].astype(float) / 32768.0
        assert w.getframerate() == SR
    return x


def nettoyer(x, part=1.0):
    """Le souffle de fond d'un enregistrement : ce qui reste, dans chaque bande, aux moments les plus calmes. On l'enlève en
    douceur, sans descendre à zéro (un silence parfait s'entendrait plus que le souffle)."""
    f, t, z = stft(x, SR, nperseg=2048, noverlap=1536)
    force = np.abs(z)
    fond = np.percentile(force, 18, axis=1, keepdims=True) * 2.2
    garde = np.clip((uniform_filter(force, (3, 3)) - fond) / (uniform_filter(force, (3, 3)) + 1e-12), 0.0, 1.0) ** 0.8
    garde = np.maximum(uniform_filter(garde, (3, 3)), 10 ** (-18.0 * part / 20.0))
    y = istft(z * (1 - part + part * garde), SR, nperseg=2048, noverlap=1536)[1]
    return y[:len(x)] if len(y) >= len(x) else np.pad(y, (0, len(x) - len(y)))


def C(numero, de=0.0, a=99.0, haut=80, bas=0, demi=0.0, net=0.0, force=1.0, ou=0.0, monte=0.004, tombe=0.06, inverse=False):
    """Un extrait : de telle seconde à telle seconde, sans les graves sous `haut` ni les aigus au-dessus de `bas`, `demi` demi-tons plus
    haut (et plus vite), nettoyé (`net`, de 0 à 1), posé à la seconde `ou`."""
    return dict(numero=numero, de=de, a=a, haut=haut, bas=bas, demi=demi, net=net, force=force, ou=ou, monte=monte, tombe=tombe, inverse=inverse)


def extraire(c):
    x = lire(c["numero"])
    if c["net"]:
        x = nettoyer(x, c["net"])
    if c["haut"]:
        x = passe(x, "high", c["haut"], 4)
    if c["bas"]:
        x = passe(x, "low", c["bas"], 2)
    x = x[int(max(c["de"], 0.0) * SR):int(min(c["a"], len(x) / SR) * SR)]
    if c["demi"]:
        ou = np.arange(0, len(x) - 1, 2 ** (c["demi"] / 12.0))
        x = np.interp(ou, np.arange(len(x)), x)
    if c["inverse"]:
        x = x[::-1].copy()
    return bords(x.copy(), c["monte"], c["tombe"]) * c["force"]


def P(*extraits, eloigne=0, salle="plein_air", part=0.3, bas=0):
    """Une prise : un ou plusieurs extraits. `eloigne` : à combien de mètres on l'entend (l'air et les façades s'en mêlent)."""
    return dict(extraits=extraits, eloigne=eloigne, salle=salle, part=part, bas=bas)


def prise(p):
    morceaux = [(c, extraire(c)) for c in p["extraits"]]
    s = np.zeros(max(int(c["ou"] * SR) + len(x) for c, x in morceaux) + 1)
    for c, x in morceaux:
        poser(s, x, c["ou"])
    if p["bas"]:
        s = passe(s, "low", p["bas"], 1)
    return loin(s, p["eloigne"], p["salle"], p["part"]) if p["eloigne"] else s


def rang(numero, coups, longue=0.42, **quoi):
    """Une prise par pas, par gorgée, par coup : les moments où ils commencent dans l'enregistrement."""
    return [P(C(numero, t - 0.012, t + longue, **quoi)) for t in coups]


# --- Dans sons/ville ----------------------------------------------------------------------------------------

CORBEAU = dict(haut=650, net=1.0, monte=0.01)
VILLE = {
    "merle": [P(C(189522, haut=1000)), P(C(189521, haut=1000)), P(C(189524, haut=1000)), P(C(189525, haut=1000)), P(C(189527, haut=1000)),
              P(C(189528, haut=1000)),
              P(C(189523, haut=1000, net=0.6))],
    "mesange": [P(C(429156, 0.0, 1.52, haut=2200)), P(C(429156, 0.25, 1.12, haut=2200, tombe=0.03)), P(C(182501, 3.95, 6.1, haut=3000, net=1.0)),
                P(C(429156, 0.25, 1.52, haut=2200, demi=-0.8)),
                P(C(429156, 0.0, 0.70, haut=2200, demi=0.5, tombe=0.02), C(429156, 0.25, 1.52, haut=2200, demi=0.5, ou=0.95))],
    "moineau": [P(C(369546, 0.95, 2.75, haut=1200)), P(C(182503, 4.70, 6.15, haut=1500, net=0.9)),
                P(C(182503, 0.25, 0.55, haut=1500, net=0.9), C(182503, 2.0, 2.3, haut=1500, net=0.9, ou=0.62)),
                P(C(182503, 8.30, 10.1, haut=1500, net=0.9)), P(C(182503, 6.45, 8.0, haut=1500, net=0.9)),
                P(C(369546, 0.0, 0.45, haut=1200), C(369546, 1.0, 1.9, haut=1200, ou=0.75))],
    "martinet": [P(C(395629, 2.45, 5.9, haut=2300, net=0.9, monte=0.1, tombe=0.6)),
                 P(C(395629, 11.0, 14.6, haut=2300, net=0.9, monte=0.15, tombe=0.5)),
                 P(C(395629, 2.45, 4.6, haut=2300, net=0.9, demi=-0.9, monte=0.1, tombe=0.4)),
                 P(C(395629, 11.6, 13.9, haut=2300, net=0.9, demi=0.8, monte=0.2, tombe=0.5))],
    "tourterelle": [P(C(319512, 1.85, 4.80, haut=260, bas=1800, net=0.6)), P(C(319512, 4.85, 7.80, haut=260, bas=1800, net=0.6)),
                    P(C(319512, 7.90, 12.1, haut=260, bas=1800, net=0.6))],
    "corneille": [P(C(67356, 0.42, 2.0, **CORBEAU), eloigne=20), P(C(67356, 2.58, 4.5, **CORBEAU), eloigne=20),
                  P(C(66763, 0.25, 1.85, **CORBEAU), eloigne=20),
                  P(C(67356, 5.9, 6.6, **CORBEAU), C(67356, 2.6, 3.25, ou=1.05, **CORBEAU), eloigne=20)],
    # Le choucas est le petit cousin de la corneille : la même gorge, plus courte et plus haute.
    "choucas": [P(C(67356, 0.47, 0.80, demi=7, **CORBEAU), C(67356, 2.66, 2.98, demi=6.5, ou=0.42, **CORBEAU), eloigne=12, salle="cour"),
                P(C(66763, 0.29, 0.62, demi=6.5, **CORBEAU), eloigne=12, salle="cour"),
                P(C(67356, 3.90, 4.20, demi=7.5, **CORBEAU), C(67356, 5.98, 6.30, demi=7, ou=0.33, **CORBEAU),
                C(66763, 1.16, 1.45, demi=7, ou=0.78, **CORBEAU), eloigne=12, salle="cour"),
                P(C(66763, 1.16, 1.50, demi=6, **CORBEAU), C(67356, 1.41, 1.72, demi=6.5, ou=0.55, **CORBEAU), eloigne=12, salle="cour")],
    "mouette": [P(C(75195, 0.05, 1.93, haut=500, tombe=0.15)), P(C(73497, 0.0, 3.62, haut=750, net=0.7)),
                P(C(166703, 0.60, 4.2, haut=900, net=1.0, tombe=0.3)),
                P(C(263786, haut=500), C(263786, haut=500, demi=-0.6, ou=0.55, force=0.8),
                C(263786, haut=500, demi=-1.2, ou=1.25, force=0.6), eloigne=15),
                P(C(174888, 4.2, 10.9, haut=1200, net=1.0, monte=0.1, tombe=0.4))],
    "chouette": [P(C(72718, 0.65, 7.25, haut=200, tombe=0.3)), P(C(72718, 8.0, 12.6, haut=200, tombe=0.3)),
                 P(C(72718, 12.9, 17.0, haut=200, tombe=0.4))],
    "alouette": [P(C(244357, 0.0, 7.0, haut=1200, monte=0.5, tombe=1.0)), P(C(244357, 7.0, 14.2, haut=1200, monte=0.5, tombe=1.0)),
                 P(C(244357, 14.4, 21.6, haut=1200, monte=0.5, tombe=1.0))],
    "coq": [P(C(391313, haut=250), eloigne=45), P(C(371216, 0.05, 2.1, haut=250), eloigne=45), P(C(233160, 0.25, 2.0, haut=250), eloigne=45),
            P(C(411424, 0.0, 2.9, haut=250, net=0.8), eloigne=45),
            P(C(332063, 0.05, 2.35, haut=250, net=0.9), eloigne=45)],
    "grenouille": [P(C(396491, 0.0, 2.7, haut=1100, net=0.9, tombe=0.1)), P(C(396490, 0.0, 2.65, haut=1100, net=0.9, tombe=0.1)),
                   P(C(274216, 0.0, 5.1, haut=700, net=0.8, monte=0.2, tombe=0.4)),
                   P(C(274216, 18.6, 24.1, haut=700, net=0.8, monte=0.2, tombe=0.4))],
    "chien": [P(C(118961, 0.27, 0.8, haut=120), eloigne=35), P(C(118962, 0.0, 2.05, haut=120, net=0.7), eloigne=35),
              P(C(118964, 0.10, 1.05, haut=120), eloigne=35),
              P(C(372521, haut=150), C(372521, haut=150, demi=0.5, ou=0.62, force=0.85), eloigne=25),
              P(C(277058, haut=150), C(277058, haut=150, demi=-0.4, ou=0.48), C(277058, haut=150, ou=1.35, force=0.8), eloigne=35),
              P(C(118963, haut=120), C(118961, 0.27, 0.8, haut=120, ou=0.9, force=0.9), eloigne=35)],
    "chat": [P(C(110010, 0.08, 0.84, haut=250)), P(C(110011, 0.12, 1.4, haut=250, net=0.6)), P(C(412017, 0.22, 1.2, haut=300)),
             P(C(412016, 1.9, 2.7, haut=300)), P(C(381783, 0.0, 1.10, haut=300, net=0.8))],
    "velo": [P(C(378904, 6.3, 12.2, haut=250, monte=0.8, tombe=1.6)), P(C(378908, 9.1, 14.6, haut=350, net=0.8, monte=0.4, tombe=0.6)),
             P(C(378903, 6.2, 10.7, haut=250, monte=1.0, tombe=0.3)),
             P(C(433861, 2.2, 6.4, haut=500, net=0.7, monte=0.5, tombe=1.4))],
    "fenetre": [P(C(51049, 0.18, 0.95, haut=100, net=0.6), eloigne=10, salle="cour"),
                P(C(51049, 1.22, 2.12, haut=100, net=0.6), eloigne=10, salle="cour"),
                P(C(51049, 0.18, 0.95, haut=100, net=0.6, demi=-2), C(51049, 2.35, 2.72, haut=100, net=0.6, ou=0.95), eloigne=10, salle="cour")],
    "talons": [P(C(424600, 0.55, 5.8, haut=120, net=0.6), eloigne=8, salle="cour"), P(C(391920, 0.0, 6.0, haut=100), eloigne=8, salle="cour"),
               P(C(429310, 1.2, 5.6, haut=200, net=0.8), eloigne=8, salle="cour"),
               P(C(52285, 0.6, 3.95, haut=300, net=0.8), eloigne=8, salle="cour")],
    "terrasse": [P(C(214847, 0.0, 0.85, haut=400)), P(C(214848, 1.33, 2.3, haut=400)), P(C(214849, 0.0, 1.45, haut=400)),
                 P(C(214850, 1.36, 2.2, haut=400)), P(C(11592, 0.18, 1.0, haut=300)),
                 P(C(11593, 0.06, 0.9, haut=300)), P(C(366205, 5.0, 6.0, haut=500, net=0.5)), P(C(366205, 7.0, 7.5, haut=500, net=0.5)),
                 P(C(239006, 3.08, 3.8, haut=500, net=0.5)),
                 P(C(239006, 4.36, 4.9, haut=400, net=0.5)), P(C(429494, 0.70, 1.2, haut=500, net=0.5))],
    "chaise": [P(C(188204, 0.75, 1.55, haut=150, monte=0.05, tombe=0.10)), P(C(371023, 0.58, 1.32, haut=250, net=0.8)),
               P(C(188204, 7.35, 8.0, haut=150, demi=1.5, monte=0.04, tombe=0.12)),
               P(C(188204, 16.9, 17.5, haut=150, demi=-1, monte=0.04, tombe=0.08), C(188204, 20.1, 20.5, haut=150, demi=-1, ou=0.72, monte=0.03, tombe=0.08)),
               P(C(159645, 0.55, 1.35, haut=200, net=0.5))],
    "mobylette": [P(C(3185, 0.9, 8.6, haut=70, net=0.6, monte=0.7, tombe=1.6), eloigne=30),
                  P(C(166717, 3.2, 13.6, haut=70, net=0.6, monte=1.2, tombe=1.2), eloigne=30),
                  P(C(55035, 0.0, 9.0, haut=70, net=0.8, monte=0.4, tombe=2.5), eloigne=30)],
    "klaxon_loin": [P(C(179858, 0.6, 1.7, haut=300, net=0.8), eloigne=60, salle="cour"),
                    P(C(322130, 1.12, 1.85, haut=250, net=0.8), eloigne=60, salle="cour"),
                    P(C(433578, 0.0, 0.75, haut=250, net=0.7), eloigne=60, salle="cour"),
                    P(C(264993, 5.95, 6.75, haut=300, net=0.9), eloigne=60, salle="cour")],
    "marteau": [P(C(342542, 0.0, 1.4, haut=130, net=0.4), eloigne=45, salle="cour"), P(C(207782, 0.12, 2.5, haut=130), eloigne=45, salle="cour"),
                P(C(202231, 0.12, 2.4, haut=130), eloigne=45, salle="cour"),
                P(C(394891, 0.72, 3.2, haut=130, net=0.5), eloigne=45, salle="cour")],
    "clapot": [P(C(390287, 5.85, 7.1, haut=180, monte=0.08, tombe=0.25)), P(C(390287, 7.55, 8.75, haut=180, monte=0.08, tombe=0.25)),
               P(C(390287, 15.0, 16.35, haut=180, monte=0.08, tombe=0.25)),
               P(C(390287, 19.0, 20.0, haut=180, monte=0.08, tombe=0.25)), P(C(364694, 6.9, 8.0, haut=180, monte=0.15, tombe=0.4)),
               P(C(364694, 16.9, 18.0, haut=180, monte=0.15, tombe=0.4)),
               P(C(364694, 18.4, 19.5, haut=180, monte=0.15, tombe=0.4)), P(C(390287, 20.0, 21.5, haut=180, monte=0.08, tombe=0.3))],
    "poisson": [P(C(148317, 0.0, 1.2, haut=120, tombe=0.35)), P(C(189504, 0.0, 0.75, haut=250, net=0.5)), P(C(186746, haut=150)),
                P(C(186748, haut=150)), P(C(269003, haut=200, net=0.7)), P(C(186747, haut=150))],
    "rafale": [P(C(371719, 0.0, 5.2, haut=180, monte=1.4, tombe=1.8)), P(C(347557, 9.6, 14.2, haut=250, monte=1.0, tombe=1.5)),
               P(C(368453, 2.3, 8.0, haut=250, monte=1.2, tombe=1.6)),
               P(C(371719, 5.0, 11.5, haut=180, monte=1.6, tombe=2.2)), P(C(347557, 1.0, 4.6, haut=250, monte=0.9, tombe=1.4))],
    "banniere": [P(C(244976, haut=60), C(244979, haut=60, ou=0.46, force=0.8), C(244978, haut=60, ou=0.92, force=0.9), C(244977, haut=60, ou=1.33),
                 C(244979, haut=60, demi=-1.5, ou=1.95, force=0.6)),
                 P(C(244977, haut=60, demi=-1), C(244978, haut=60, ou=0.38, force=0.7), C(244976, haut=60, demi=1, ou=0.95),
                 C(244979, haut=60, ou=1.62, force=0.7)),
                 P(C(244979, haut=60, force=0.7), C(244976, haut=60, demi=-2, ou=0.55), C(244977, haut=60, demi=0.7, ou=1.02, force=0.8),
                 C(244978, haut=60, demi=-1, ou=1.36, force=0.6), C(244976, haut=60, ou=2.0, force=0.5))],
    "porte_boutique": [P(C(195849, 1.10, 2.35, haut=60)), P(C(324509, 0.12, 1.1, haut=60)), P(C(352439, 0.0, 1.15, haut=60)),
                       P(C(195849, 7.32, 8.4, haut=60))],
    "clochette": [P(C(397621, 0.0, 2.6, haut=700, demi=d, tombe=0.7)) for d in (0.0, 2.0, -5.0, -2.0, 4.0, -3.5, 6.0)],
    "porte_lourde": [P(C(273466, 0.02, 0.95, haut=70, demi=-5, net=0.4, force=1.6, tombe=0.12),
                     C(397917, 0.30, 1.1, haut=45, ou=1.18, force=0.75), eloigne=6, salle="salle", part=0.45),
                     P(C(323553, 5.0, 5.9, haut=70, demi=-6, net=0.6, force=1.8, tombe=0.12),
                     C(330395, haut=45, ou=1.20, force=1.8), eloigne=6, salle="salle", part=0.45),
                     P(C(261465, 1.55, 2.6, haut=60, net=0.5, force=1.8),
                     C(406197, 0.29, 1.4, haut=45, bas=2500, net=0.7, ou=1.02, force=0.30), eloigne=6, salle="salle", part=0.45)],
    "porte_squat": [P(C(216879, 0.0, 1.2, haut=90, net=0.4)),
                    P(C(216881, 1.1, 4.0, haut=150, net=0.8, force=2.0), C(216879, 0.72, 1.2, haut=90, ou=2.7, force=0.35)),
                    P(C(383816, 0.85, 2.7, haut=100, net=0.6), C(383816, 5.0, 6.8, haut=100, net=0.6, ou=1.7)),
                    P(C(275471, 1.6, 4.6, haut=150, net=0.8))],
}


# --- Les cloches : un vrai coup, rejoué comme on sonne ----------------------------------------------------------------------

def coup(numero, de, a, demi=0.0, haut=70, bas=0, net=0.0, longue=0.0):
    """Un coup de cloche, sa traîne allongée si l'enregistrement s'arrête trop tôt."""
    x = extraire(C(numero, de, a, haut=haut, bas=bas, demi=demi, net=net, monte=0.002, tombe=1.2 if longue else 0.5))
    if longue:
        x = np.concatenate([x, np.zeros(int(longue * SR))])
        e = np.random.default_rng(1409).normal(0, 1, int(longue * 1.2 * SR)) * np.exp(-np.arange(int(longue * 1.2 * SR)) / SR * 6.9 / (longue * 1.2))
        from scipy.signal import fftconvolve
        y = fftconvolve(x, e / np.sqrt(np.sum(e ** 2)))[:len(x)]
        x = x + 0.6 * y * np.minimum(1.0, np.arange(len(x)) / (0.5 * SR))
    return x


def sonner(coups, duree, metres, salle, part):
    """Des coups posés où il faut : [(le son, à quelle seconde, sa force)…]."""
    s = np.zeros(int(duree * SR))
    for x, t, force in coups:
        poser(s, x, t, force)
    return bords(loin(s, metres, salle, part), 0.002, 1.5)


def bourdon(k):
    """Un coup de la grosse cloche de la cathédrale."""
    return sonner([(coup(76405, 0.0, 4.44, demi=-1.5, longue=3.0), 0.0, 1.0)], 9.0, 25, "cour", 0.35)


def volee(k):
    """À la volée : les cloches ne se sont jamais mises d'accord sur la mesure."""
    r = hasard(1700 + k)
    trois = [(coup(329324, 7.55, 14.6, demi=-2, haut=150, bas=5000, net=0.8), 1.93, 0.0, 1.0),
                  (coup(329324, 14.68, 21.6, demi=1, haut=150, bas=5000, net=0.8), 1.61, 1.9, 0.75),
             (coup(329324, 21.73, 28.6, demi=3 + 2 * k, haut=150, bas=5000, net=0.8), 1.37, 3.4, 0.7)]
    coups = []
    for x, pas_, debut, force in trois:
        t = debut
        while t < 15.5:
            coups.append((x, t, force * r.uniform(0.7, 1.0) * min(1.0, (16.5 - t) / 3.0)))
            t += pas_ * r.uniform(0.985, 1.015)
    return sonner(coups, 22.0, 60, "cour", 0.35)


def angelus(k):
    """Trois coups, trois coups, trois coups, comme tous les soirs."""
    x = coup(329324, 14.68, 21.6, haut=150, bas=5000, net=0.8)
    return sonner([(x, j * 1.5 + (j // 3) * 1.9, 0.9) for j in range(9)], 20.0, 45, "cour", 0.35)


def cloche_village(k):
    """Au sud, trois clochers, trois voix : deux qui tintent, une qui sonne l'heure et qui tient à le faire savoir."""
    if k == 0:
        x = extraire(C(429175, 4.6, 16.4, haut=250, net=0.8, monte=0.01, tombe=1.8))
    elif k == 1:
        r = hasard(1801)
        a, b = coup(329324, 21.73, 28.6, demi=6, haut=200, bas=6000, net=0.8), coup(329324, 7.55, 14.6, demi=8, haut=200, bas=6000, net=0.8)
        x = np.zeros(int(13 * SR))
        for y, pas_, t, force in ((a, 1.30, 0.0, 1.0), (b, 1.12, 1.5, 0.7)):
            while t < 8.6:
                poser(x, y, t, force * r.uniform(0.7, 1.0))
                t += pas_ * r.uniform(0.98, 1.02)
    else:
        x = extraire(C(219045, 5.38, 18.3, haut=200, net=0.8, monte=0.004, tombe=1.8))
    return bords(loin(x, 70, "plein_air", 0.3), 0.004, 1.2)


FAITS = {"bourdon": (bourdon, 1), "volee": (volee, 2), "angelus": (angelus, 1), "cloche_village": (cloche_village, 3)}
CORNE = P(C(398415, 0.15, 6.4, haut=70, demi=-3, tombe=0.8), eloigne=130, part=0.4)


# --- À la racine de sons/ : les pas, les portes, la table, les bêtes -----------------------------------------------------------------

RACINE = {
    "pas_pierre": rang(321543, (1.32, 1.84, 2.42, 3.00, 3.59, 4.13, 4.69, 5.26), 0.36, haut=90, net=0.5),
    "pas_mouille": rang(404472, (0.24, 0.85, 1.42, 1.95, 2.42, 3.07, 3.60, 4.70), 0.40, haut=250, net=0.8),
    "pas_herbe": rang(48248, (0.0, 0.58, 1.03, 1.53, 2.00, 2.57, 3.59, 4.67), 0.34, haut=260, net=0.7),
    "pas_gravier": rang(364702, (0.41, 0.93, 1.60, 2.16, 4.07, 4.75), 0.42, haut=180, net=0.6) + rang(419931, (4.06, 5.42), 0.42, haut=180, net=0.6),
    "pas_bois": rang(405114, (0.01, 0.97, 2.36, 3.48, 4.54), 0.45, haut=60) + rang(119914, (1.72, 2.28, 2.83), 0.40, haut=60, net=0.7),
    "pas_eau": rang(249930, (0.63, 1.05, 1.34, 1.74, 2.06, 2.43, 2.74), 0.36, haut=250, net=0.5),
    "porte": [P(C(324508, 2.60, 3.85, haut=60)), P(C(324509, 2.16, 3.1, haut=60)), P(C(352439, 2.82, 3.7, haut=60))],
    "boire": [P(C(418853, 0.0, 0.5, haut=70), C(418853, 0.88, 1.5, haut=70, ou=0.52)),
              P(C(418853, 3.68, 4.22, haut=70), C(418853, 1.85, 2.42, haut=70, ou=0.56))],
    "verse": [P(C(108429, 0.55, 2.95, haut=150, monte=0.02, tombe=0.35))],
    "glop": [P(C(418853, 1.85, 2.42, haut=70)), P(C(418853, 6.55, 7.2, haut=70))],
    "pieces": [P(C(349279, 0.0, 0.95, haut=300)), P(C(349275, 0.15, 0.8, haut=300)), P(C(349278, haut=300)), P(C(349280, haut=300)),
               P(C(349277, haut=300)), P(C(349276, 0.13, 0.7, haut=300))],
    "papier": [P(C(398897, 0.0, 0.75, haut=200)), P(C(398898, 0.12, 0.9, haut=200)), P(C(334201, 0.0, 0.4, haut=200, net=0.5)),
               P(C(272015, 0.0, 0.8, haut=200, net=0.4)), P(C(398898, 0.85, 1.7, haut=200))],
    "dechirer": [P(C(389805, 0.44, 0.98, haut=120), C(389805, 1.93, 2.2, haut=120, ou=0.52)), P(C(415202, 1.10, 1.95, haut=120))],
    "vache": [P(C(233145, 3.25, 5.15, haut=70, net=0.5)), P(C(233145, 0.8, 2.2, haut=70, net=0.5))],
    "mouton": [P(C(266689, 0.88, 2.1, haut=250, net=0.5)), P(C(266688, 1.8, 2.9, haut=250, net=0.5)), P(C(266688, 0.42, 1.35, haut=250, net=0.5))],
    "canard": [P(C(416519, 1.85, 2.2, haut=500, net=0.8), C(416519, 11.9, 12.2, haut=500, net=0.8, ou=0.30)), P(C(418509, haut=300, tombe=0.03)),
               P(C(416519, 13.4, 13.95, haut=500, net=0.8))],
    "applaudissements": [P(C(333386, 0.0, 5.0, haut=120, net=0.4, tombe=1.6)), P(C(138113, 0.3, 5.3, haut=120, tombe=1.6)),
                         P(C(138111, 0.5, 5.7, haut=120, net=0.4, tombe=1.6))],
}


# --- Dans sons/cheval : la section équestre de la v52 (ecurie.gd) -----------------------------------------------------------------

FER = dict(haut=120, monte=0.002, tombe=0.05)
CHEVAL = {
    # Un fer sur le pavé : un vrai cheval ferré qui marche, coup par coup ; et trois noix de coco, parce que c'est la tradition.
    "sabot": rang(345656, (2.11, 2.36, 2.99, 4.20, 4.43, 7.29, 11.32, 11.68), 0.20, **FER) + rang(362959, (3.15, 8.18, 11.72), 0.22, **FER),
    # Sur le sable et sur l'herbe : un cheval qui s'arrête dans un pré, et les mêmes fers, étouffés et plus graves.
    "terre": [P(C(343165, 0.985, 1.20, haut=60, tombe=0.06)), P(C(343165, 1.475, 1.605, haut=60, tombe=0.04)),
              P(C(343165, 1.60, 1.86, haut=60, tombe=0.08)), P(C(343165, 0.555, 0.70, haut=60, tombe=0.05))]
             + rang(345656, (2.11, 4.20, 7.29, 11.32), 0.22, haut=70, bas=650, demi=-5, monte=0.002, tombe=0.07),
    "hennit": [P(C(347036, 1.28, 3.75, haut=200, tombe=0.15)), P(C(149024, 3.35, 5.35, haut=200, net=0.5, monte=0.03, tombe=0.2)),
               P(C(184503, 0.25, 1.55, haut=200, tombe=0.1)), P(C(385947, 5.0, 6.9, haut=300, net=0.8, monte=0.03, tombe=0.2)),
               P(C(149024, 2.22, 2.70, haut=200, net=0.5), C(149024, 5.46, 6.70, haut=200, net=0.5, ou=0.55, tombe=0.15))],
    # Le poney ne hennit pas : il réclame.
    "hennit_poney": [P(C(398091, 15.0, 16.1, haut=200, net=0.6, tombe=0.1)), P(C(398091, 18.3, 20.55, haut=200, net=0.6, tombe=0.15))],
    "ebroue": [P(C(397236, 0.38, 0.95, haut=120, tombe=0.1)), P(C(397236, 1.87, 2.42, haut=120, tombe=0.1)),
               P(C(400702, 6.12, 6.75, haut=150, net=0.8, monte=0.02, tombe=0.12)),
               P(C(400702, 17.68, 18.28, haut=150, net=0.8, monte=0.02, tombe=0.12))],
    # Celui qui broute, et celui qui a trouvé une carotte.
    "mache": [P(C(365138, 12.7, 14.1, haut=300, net=0.6, monte=0.03, tombe=0.15)), P(C(365138, 14.85, 16.15, haut=300, net=0.6, monte=0.03, tombe=0.15)),
              P(C(365138, 18.5, 20.1, haut=300, net=0.6, monte=0.03, tombe=0.15)), P(C(382290, 1.45, 2.75, haut=250, net=0.5, tombe=0.1)),
              P(C(382290, 10.1, 11.4, haut=250, net=0.5, tombe=0.1))],
}
# Un coup de sabot est bref : à la force d'un pas du roi sur la pierre, il porterait trop peu ; on le pose un peu au-dessus.
FORCES.update({"sabot": -21.0, "terre": -22.0})


# --- Les fonds : deux extraits différents, un par oreille ------------------------------------------------------------------------------

def nappe(morceaux, duree, fondu=2.5, **quoi):
    """Met bout à bout des extraits qui se fondent l'un dans l'autre, jusqu'à cette durée : [(numéro, de, à, force)…]."""
    s = np.zeros(int((duree + fondu) * SR))
    t, k = 0.0, 0
    n = int(fondu * SR)
    while t < duree + fondu:
        numero, de, a, force = morceaux[k % len(morceaux)]
        x = extraire(C(numero, de, a, monte=0.001, tombe=0.001, **quoi))
        x = x / (np.sqrt(np.mean(x ** 2)) + 1e-9) * force
        m = min(n, len(x) // 3)
        x[:m] *= np.sin(np.linspace(0, np.pi / 2, m))
        x[-m:] *= np.cos(np.linspace(0, np.pi / 2, m))
        poser(s, x, t)
        t += (len(x) - m) / SR
        k += 1
    return s


def deux(gauche, droite, duree, fondu=2.5, **quoi):
    return boucler(np.stack([nappe(gauche, duree, fondu, **quoi), nappe(droite, duree, fondu, **quoi)], axis=1), fondu)


def boucle_(numero, de, a, fondu=1.0, **quoi):
    return boucler(extraire(C(numero, de, a, monte=0.001, tombe=0.001, **quoi)), fondu)


def pencher(s, r, vitesse=0.05, creux=0.55):
    """Un fond ne reste pas plat : il respire, et pas du même côté en même temps. Le tour se referme sur lui-même."""
    n = len(s)
    t = np.arange(n) / n * 2 * np.pi
    for c in range(2):
        v = sum(r.uniform(0.4, 1.0) * np.sin(k * t + r.uniform(0, 6.28)) for k in range(1, max(int(n / SR * vitesse), 1) + 2))
        v = (v - v.min()) / (v.max() - v.min() + 1e-9)
        s[:, c] *= creux + (1 - creux) * v
    return s


def melange(s, *autres):
    """Pose des nappes l'une sur l'autre ; toutes ont la même longueur."""
    for x, force in autres:
        s = s + x[:len(s)] * force
    return s


def lit_rue():
    # Un seul camion et un seul autocar en quarante-huit secondes, pas du même côté : on ne les remarque pas revenir.
    gauche = [(394913, 0.5, 16.8, 1.0), (336651, 0.5, 20.0, 0.9), (319184, 18.0, 28.8, 0.9), (263523, 7.0, 19.0, 0.8)]
    droite = [(263523, 0.5, 19.0, 0.8), (319184, 0.3, 28.8, 1.0), (394913, 0.5, 10.0, 0.9)]
    return pencher(deux(gauche, droite, 48, 3.0, haut=70, bas=9000), hasard(1), 0.05, 0.6)


def lit_feuilles():
    # Le froissement des feuilles d'un côté, le souffle dans les branches de l'autre : chacun va et vient à son pas.
    feuilles = deux([(347557, 0.4, 18.6, 1.0)], [(347557, 7.0, 18.6, 1.0), (347557, 0.4, 9.5, 1.0)], 46, 3.0, haut=160)
    souffle = deux([(371719, 0.2, 13.9, 1.0)], [(371719, 1.5, 11.0, 1.0)], 46, 3.0, haut=200)
    return melange(pencher(feuilles, hasard(2), 0.09, 0.25), (pencher(souffle, hasard(7), 0.07, 0.10), 0.42))


def lit_eau():
    fleuve = deux([(367808, 0.5, 14.7, 1.0)], [(367812, 0.5, 14.7, 1.0)], 39, 3.0, haut=120, bas=6000)
    bord = deux([(390287, 5.0, 23.0, 1.0), (364694, 0.3, 21.0, 1.0)], [(364694, 6.0, 21.0, 1.0), (390287, 8.0, 23.0, 1.0)], 39, 3.0, haut=200)
    return melange(pencher(fleuve, hasard(3), 0.06, 0.7), (bord, 0.55))


def lit_champs():
    champs = deux([(429192, 2.6, 23.4, 1.0)], [(429192, 12.0, 23.4, 1.0), (429192, 2.6, 13.0, 1.0)], 44, 3.0, haut=170, net=0.5)
    return melange(champs, (pencher(deux([(397679, 0.3, 14.0, 1.0)], [(397679, 5.0, 14.0, 1.0)], 44, 3.0, haut=3000), hasard(4), 0.08, 0.1), 0.10))


def lit_nuit():
    pres = deux([(263865, 0.05, 7.0, 1.0)], [(263865, 2.4, 7.0, 0.35), (263865, 0.05, 4.9, 0.35)], 46, 1.2, haut=2500, net=0.9)
    loin_ = deux([(424871, 0.3, 11.2, 1.0)], [(320061, 4.4, 9.8, 1.0), (424871, 3.0, 11.2, 1.0)], 46, 2.5, haut=2500, bas=9000)
    air = deux([(405135, 0.3, 14.6, 1.0)], [(405135, 5.0, 14.6, 1.0)], 46, 3.0, haut=70, bas=1500)
    n = min(len(pres), len(loin_), len(air))
    return melange(pencher(pres[:n], hasard(5), 0.06, 0.15) * 0.8, (loin_[:n], 0.30), (air[:n], 0.55))


def lit_vent():
    return pencher(deux([(361414, 0.8, 18.4, 0.8), (69509, 0.2, 9.7, 1.0), (26189, 0.5, 9.2, 0.9)], [(69509, 0.2, 9.7, 1.0), (26189, 0.5, 9.2, 0.9),
                         (361414, 3.0, 18.4, 0.7)], 40, 3.0, haut=60, bas=6000), hasard(6), 0.10, 0.35)


def ambiance_pluie():
    averse = deux([(21189, 0.2, 9.8, 1.0), (54964, 0.3, 12.8, 1.0)], [(54964, 0.3, 12.8, 1.0), (21189, 0.2, 9.8, 1.0)], 41, 2.5, haut=130, bas=9000)
    gouttes = deux([(119500, 0.3, 15.0, 1.0)], [(119500, 6.0, 15.0, 1.0), (119500, 0.3, 8.0, 1.0)], 41, 1.5, haut=250)
    n = min(len(averse), len(gouttes))
    # Les grosses gouttes tombent tout près du micro : on les retient, sinon elles obligent toute l'averse à se taire.
    gouttes = S.limiter(gouttes[:n] / (np.sqrt(np.mean(gouttes ** 2)) + 1e-9) * 0.12, 0.5) / 0.12 * np.sqrt(np.mean(averse ** 2))
    return melange(averse[:n], (gouttes, 0.55))


def feu():
    return melange(boucle_(370938, 0.6, 15.6, 1.5, haut=90, net=0.3), (boucle_(419223, 0.8, 15.8, 1.5, haut=70, bas=900), 0.4))


def fontaine():
    return boucle_(156969, 3.0, 18.0, 2.0, haut=120)


def tic_tac():
    s = np.zeros(2 * SR)
    poser(s, extraire(C(188033, 2.13, 2.36, haut=150, monte=0.002, tombe=0.08)), 0.02)
    poser(s, extraire(C(188033, 3.15, 3.40, haut=150, monte=0.002, tombe=0.08)), 1.02)
    return s


def ronron():
    return boucle_(86756, 2.0, 2.0 + 0.6 + 7.66, 0.6, haut=45, net=0.4)


# nom : (la recette, sa force en LUFS, dans quel dossier)
FONDS = {"lit_rue": (lit_rue, -23, "ville"), "lit_feuilles": (lit_feuilles, -23, "ville"), "lit_eau": (lit_eau, -23, "ville"),
         "lit_champs": (lit_champs, -23, "ville"),
         "lit_nuit": (lit_nuit, -23, "ville"), "lit_vent": (lit_vent, -23, "ville"), "ambiance_pluie": (ambiance_pluie, -23, ""),
         "feu": (feu, None, ""), "fontaine": (fontaine, None, ""), "tic_tac": (tic_tac, None, ""), "ronron": (ronron, None, "")}


def faire(quoi):
    nom, k, dossier = quoi
    if nom in FONDS:
        recette, cible, ou = FONDS[nom]
        s = recette()
        s = a_la_force(s, cible) if cible else s
        chemin = os.path.join(ou, nom)
    elif nom in FAITS:
        s = egaliser(rogner(FAITS[nom][0](k)), -17.0)
        chemin = os.path.join("ville", nom if FAITS[nom][1] == 1 else "%s_%d" % (nom, k))
    elif nom in CHEVAL:
        s = egaliser(rogner(prise(CHEVAL[nom][k])), -17.0)
        chemin = os.path.join("cheval", "%s_%d" % (nom, k))
    else:
        racine = nom in RACINE
        s = rogner(prise(CORNE if nom == "corne" else (RACINE if racine else VILLE)[nom][k]))
        s = egaliser(s, -17.0)
        # Les bruits de tous les jours s'appellent porte, porte_1, porte_2 ; ceux de la ville, merle_0, merle_1.
        seul = nom == "corne" or (racine and not nom.startswith("pas_") and k == 0)
        chemin = os.path.join("" if racine else "ville", nom if seul else "%s_%d" % (nom, k))
    chemin = os.path.join(dossier, chemin + ".ogg")
    os.makedirs(os.path.dirname(chemin), exist_ok=True)
    if nom in FORCES:
        s = a_la_force(s, FORCES[nom])
    S.ecrire(chemin, s, 2.5 if nom in FONDS else 3.5)
    return "%-22s %5.2f s  crête %.2f  %4d Ko" % (chemin[len(dossier) + 1:-4], len(s) / SR, np.max(np.abs(s)), os.path.getsize(chemin) // 1024)


def a_la_force(s, cible):
    """À cette force-là, quitte à retenir un peu les crêtes : un vrai pas claque plus sec qu'un pas calculé."""
    y = s if s.ndim == 2 else np.stack([s, s], axis=1)
    m = int(0.45 * SR)
    for _ in range(3):                                      # retenir une crête enlève un peu de force : on y revient
        f = S.force_sonore(np.pad(y, ((0, max(m - len(y), 0)), (0, 0))))
        y = S.limiter(y * 10.0 ** ((cible - f) / 20.0), 0.92)
    return y if s.ndim == 2 else y[:, 0]


def commencer(clips):
    global CLIPS
    CLIPS = clips


def combien(nom):
    if nom in CHEVAL:
        return len(CHEVAL[nom])
    return 1 if nom in FONDS or nom == "corne" else FAITS[nom][1] if nom in FAITS else len(RACINE[nom] if nom in RACINE else VILLE[nom])


def numeros():
    """Tous les enregistrements dont on se sert, et pour quoi (outils/sons/credits.py en fait la liste des auteurs)."""
    import inspect
    import re
    res = {}
    for table in (VILLE, RACINE, CHEVAL):
        for nom, prises in table.items():
            for p in prises or []:
                for c in p["extraits"]:
                    res.setdefault(int(c["numero"]), set()).add(("cheval/" + nom) if table is CHEVAL else nom)
    for nom, f in [(n, v[0]) for n, v in list(FONDS.items()) + list(FAITS.items())]:
        for m in re.findall(r"\((\d{4,6}),", inspect.getsource(f)):            # « C(156969, 3.0… », « (347557, 0.4… »
            res.setdefault(int(m), set()).add(nom)
    res.setdefault(398415, set()).add("corne")
    return res


if __name__ == "__main__":
    clips, dossier = sys.argv[1], sys.argv[2]
    noms = sys.argv[3:] or [n for n in list(VILLE) + list(FAITS) + ["corne"] + list(RACINE) + list(FONDS) + list(CHEVAL)]
    with ProcessPoolExecutor(3, initializer=commencer, initargs=(clips,)) as equipe:
        for ligne in equipe.map(faire, [(n, k, dossier) for n in dict.fromkeys(noms) for k in range(combien(n))]):
            print(ligne, flush=True)
