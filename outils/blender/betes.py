"""Les pensionnaires du Muséum des Bêtes Approximatives (voir monuments_palais.py) : aucune n'existe, toutes ont l'air sûres
d'elles. Chaque bête regarde vers +z dans son repère ; elle se pose à (x, z), tournée de `angle`, sauf mention contraire.
"""
import math

import numpy as np

from monuments import *  # noqa: F401,F403

OS, IVOIRE_VIEUX, NOIR_OEIL = 0xEDE3C8, 0xF0E6CC, 0x1C1820


def _oeil(s, ou, r, vers=(0.0, 0.0, 1.0), blanc=0xF8F5EE, paupiere=None):
    """Un œil rond : le blanc, la pupille, un éclat ; `paupiere` : la couleur d'une paupière lourde, ou rien."""
    o, d = np.array(ou, float), np.array(vers, float)
    d = d / np.linalg.norm(d)
    s.boule(o, r, blanc, 10, 7, UNI)
    s.boule(o + d * r * 0.66, r * 0.52, NOIR_OEIL, 8, 6, UNI)
    s.boule(o + d * r * 1.08 + [r * 0.14, r * 0.20, 0], r * 0.13, 0xFFFFFF, 5, 4, UNI)
    if paupiere is not None:
        s.boule(o + [0, r * 0.36, 0], (r * 1.10, r * 0.78, r * 1.10), paupiere, 10, 6, UNI)


def _touffe(s, p, d, l, r, coul):
    """Une mèche de poil, large en haut, pointue en bas."""
    p, d = np.array(p, float), np.array(d, float)
    s.tube([p, p + d * l * 0.55 + [0, -l * 0.10, 0], p + d * l + [0, -l * 0.35, 0]], [r, r * 0.75, r * 0.08], coul, 5, UNI, bouts=False)


def mammouth(s, x, z, angle=0.0, k=1.0):
    """Le mammouth frileux : bonnet, écharpe tricotée, et une patte qui voudrait rentrer."""
    poil, fonce_, clair_ = 0x7A5236, 0x5C3B26, 0x916546
    with s.ici((x, 0, z), angle):
        K = lambda *p: tuple(k * q for q in p)
        s.boule(K(0, 1.75, -0.25), K(0.85, 0.95, 1.35), poil, 22, 14, TISSU)
        s.boule(K(0, 2.28, 0.42), K(0.62, 0.62, 0.78), poil, 18, 12, TISSU)
        s.boule(K(0, 2.22, 1.42), K(0.52, 0.62, 0.55), poil, 18, 12, TISSU)
        s.boule(K(0, 2.70, 1.32), K(0.36, 0.34, 0.36), clair_, 14, 10, TISSU)
        for c in (-1, 1):
            for t, a in ((0.62, 1.0), (-1.12, 1.0)):                              # les pattes, leurs ongles, leurs franges
                s.tour(K(c * 0.48, 0, t), [(0.0, 0.0), (0.27 * k, 0.0), (0.28 * k, 0.07 * k), (0.22 * k, 0.20 * k), (0.21 * k, 0.70 * k), (0.28 * k, 1.15 * k), (0.34 * k, 1.55 * k)], poil, 14, TISSU)
                for q in (-1, 0, 1):
                    s.boule(K(c * 0.48 + q * 0.14, 0.05, t + 0.235 - abs(q) * 0.05), K(0.055, 0.045, 0.04), IVOIRE_VIEUX, 7, 5, UNI)
                for q in range(9):
                    u = math.tau * q / 9
                    _touffe(s, K(c * 0.48 + 0.26 * math.cos(u), 0.98, t + 0.26 * math.sin(u)), (0.12 * math.cos(u), -1.0, 0.12 * math.sin(u)), 0.52 * k, 0.07 * k, fonce_ if q % 2 else poil)
            s.boule(K(c * 0.54, 2.30, 1.20), K(0.07, 0.25, 0.20), fonce_, 10, 7, TISSU)      # l'oreille
            _oeil(s, K(c * 0.33, 2.36, 1.80), 0.085 * k, (c * 0.35, -0.1, 1.0), paupiere=fonce_)
            s.tube([K(c * 0.22, 2.55, 1.88), K(c * 0.44, 2.50, 1.76)], 0.028 * k, fonce_, 5, UNI)
            s.tube([K(c * 0.24, 1.92, 1.80), K(c * 0.44, 1.52, 2.30), K(c * 0.60, 1.30, 2.80), K(c * 0.56, 1.42, 3.22), K(c * 0.34, 1.72, 3.40)],
                   [0.095 * k, 0.088 * k, 0.074 * k, 0.052 * k, 0.012 * k], IVOIRE_VIEUX, 10, UNI)
        s.tube([K(0, 2.10, 1.82), K(0, 1.62, 2.14), K(0, 1.06, 2.22), K(0, 0.64, 2.36), K(0, 0.54, 2.62), K(0, 0.74, 2.80)], [0.25 * k, 0.20 * k, 0.155 * k, 0.125 * k, 0.105 * k, 0.085 * k], poil, 12, TISSU)
        for q in range(8):                                                       # les plis de la trompe
            t = q / 8
            s.tube([K(0.19 * (1 - 0.42 * t) * math.cos(a), 1.66 - 0.95 * t, 2.13 + 0.13 * t + 0.19 * (1 - 0.42 * t) * math.sin(a)) for a in np.linspace(0.15, math.pi - 0.15, 8)], 0.010 * k, fonce_, 4, UNI, bouts=False)
        for q in range(26):                                                      # la jupe de poils, sous le ventre
            u = math.tau * q / 26
            ex, ez = math.cos(u), math.sin(u)
            _touffe(s, K(0.80 * ex, 1.42 + 0.10 * math.sin(q * 2.1), -0.25 + 1.24 * ez), (0.16 * ex, -1.0, 0.16 * ez), (0.62 + 0.16 * alea(q)) * k, 0.12 * k, (fonce_, poil, clair_)[q % 3])
        for q in range(12):
            a = math.pi * (q + 0.5) / 12
            _touffe(s, K(0.40 * math.cos(a), 1.92, 1.42 + 0.40 * math.sin(a) * 0.6), (0.1 * math.cos(a), -1.0, 0.1), 0.42 * k, 0.07 * k, (fonce_, poil)[q % 2])
        s.tube([K(0, 1.85, -1.55), K(0, 1.45, -1.74), K(0, 1.05, -1.72)], [0.07 * k, 0.05 * k, 0.07 * k], fonce_, 7, TISSU)
        # Le tricot : écharpe rayée, et ses deux pans qui pendent.
        rayes = (0xC8303A, 0xF2EBDA, 0x2F6E8E)
        tour = lambda t: K(0.70 * math.cos(t), 2.12 + 0.72 * math.sin(t), 0.98 - 0.16 * math.sin(t))
        for q in range(24):
            a0, a1 = math.tau * q / 24, math.tau * (q + 1) / 24
            s.tube([tour(a0 + (a1 - a0) * t) for t in (0, 0.5, 1)], 0.15 * k, rayes[q % 3], 9, TISSU, bouts=False)
        with s.ici(K(0.34, 1.62, 1.24), base=rot((0, 0, 1), 0.10)):
            for q in range(7):
                s.boite(K(0, -0.09 - 0.17 * q, 0.02 * math.sin(q)), K(0.30, 0.175, 0.09), rayes[q % 3], style=TISSU)
            for q in range(7):
                s.tube([K(-0.12 + 0.04 * q, -1.24, 0.0), K(-0.12 + 0.04 * q, -1.38, 0.01)], 0.010 * k, rayes[q % 3], 4, TISSU)
        s.tour(K(0, 2.90, 1.28), [(0.33 * k, -0.04 * k), (0.36 * k, 0.02 * k), (0.36 * k, 0.12 * k), (0.32 * k, 0.14 * k)], 0xF2EBDA, 16, TISSU)
        s.tour(K(0, 2.90, 1.28), [(0.33 * k, 0.12 * k), (0.30 * k, 0.26 * k), (0.18 * k, 0.40 * k), (0.0, 0.46 * k)], 0xC8303A, 16, TISSU)
        s.boule(K(0, 3.40, 1.28), 0.12 * k, 0xF2EBDA, 10, 7, TISSU)
        s.solide(K(0, 1.6, -0.15), K(1.9, 3.2, 3.2))
        s.solide(K(0, 1.4, 2.35), K(1.3, 2.8, 2.0))


def dahu(s, x, z, angle=0.0):
    """Le dahu : deux pattes courtes du même côté. La pente fait le reste."""
    poil, sombre, clair_ = 0x8E5E38, 0x3E2E26, 0xD8BE94
    with s.ici((x, 0, z), angle):
        pente = lambda X: max(0.02, 0.62 - 0.80 * X)

        def roc(u, v):
            X, Z = (u - 0.5) * 1.70, (v - 0.5) * 2.0
            b = min(1.0, 9.0 * min(u, 1 - u, v, 1 - v))
            return (X, b ** 0.6 * (pente(X) + 0.035 * math.sin(7 * X + 3 * Z) * math.cos(5 * Z)), Z)
        s.nappe(roc, 18, 18, 0x9A958C, PIERRE, carte=True, envers=True)
        for q in range(16):                                         # l'herbe rase des alpages
            X, Z = -0.66 + 1.25 * alea(q), -0.78 + 1.56 * alea(q + 40)
            for j in range(4):
                s.tube([(X, pente(X) - 0.01, Z), (X + 0.05 * (j - 1.5), pente(X) + 0.11 + 0.05 * alea(q + j), Z + 0.03 * (j % 2))], [0.012, 0.002], (0x6E9A4A, 0x8AAE5A)[j % 2], 4, UNI)
        s.boule((0, 1.66, 0), (0.25, 0.27, 0.52), poil, 18, 11, TISSU)
        s.boule((0, 1.56, 0.02), (0.20, 0.20, 0.44), clair_, 14, 9, TISSU)
        for c in (-1, 1):
            X = c * 0.24
            for Z in (-0.36, 0.34):
                y = pente(X)
                s.tube([(c * 0.14, 1.66, Z), (c * 0.20, (1.60 + y) / 2, Z + 0.04), (X, y + 0.06, Z)], [0.095, 0.050, 0.036], poil, 8, TISSU)
                s.tour((X, y - 0.02, Z + 0.01), [(0.055, 0.0), (0.045, 0.08), (0.0, 0.09)], sombre, 8, UNI)
            s.tube([(c * 0.05, 2.34, 0.72), (c * 0.09, 2.62, 0.62), (c * 0.14, 2.76, 0.40), (c * 0.17, 2.70, 0.20)], [0.040, 0.034, 0.024, 0.006], 0x5A4636, 8, UNI)
            for q in range(5):
                t = 0.12 + 0.15 * q
                s.tube([(c * (0.05 + 0.055 * t) + 0.042 * (1 - t) * math.cos(a), 2.34 + 0.50 * t - 0.18 * t * t, 0.72 - 0.16 * t - 0.12 * t * t + 0.042 * (1 - t) * math.sin(a)) for a in np.linspace(0, math.tau, 9)[:-1]], 0.007, 0x3E2E26, 4, UNI, True)
            s.tube([(c * 0.08, 2.32, 0.74), (c * 0.22, 2.32, 0.70), (c * 0.30, 2.25, 0.70)], [0.030, 0.042, 0.006], poil, 7, TISSU)
            _oeil(s, (c * 0.082, 2.30, 0.88), 0.038, (c * 0.55, 0.15 * c, 1.0))
        s.tube([(0, 1.80, 0.38), (0, 2.08, 0.60), (0, 2.24, 0.70)], [0.165, 0.115, 0.100], poil, 11, TISSU)
        s.boule((0, 2.26, 0.80), (0.105, 0.110, 0.17), poil, 13, 9, TISSU)
        s.boule((0, 2.19, 0.94), (0.072, 0.066, 0.095), clair_, 11, 8, TISSU)
        s.boule((0, 2.215, 1.03), (0.032, 0.022, 0.018), sombre, 7, 5, UNI)
        s.tube([(0, 2.14, 0.93), (0.01, 2.02, 0.96), (0, 1.88, 0.94)], [0.040, 0.034, 0.004], clair_, 6, TISSU)
        s.tube([(0, 1.78, -0.48), (0, 1.90, -0.60), (0, 1.84, -0.66)], [0.045, 0.035, 0.010], poil, 6, TISSU)
        s.solide((0, 0.6, 0), (1.5, 1.2, 1.9))
        s.solide((0, 1.6, 0.1), (0.6, 2.0, 1.4))


def licorne(s, x, z, angle=0.0, y=0.0):
    """La licorne de Loire : un cheval blanc, un parapluie, beaucoup d'assurance."""
    blanc, rose, arc = 0xF6F2EC, 0xE8B4B0, (0xD8404A, 0xE88A34, 0xF0C83C, 0x5AAE5E, 0x3E86C8, 0x8A5AB0)
    with s.ici((x, y, z), angle):
        s.boule((0, 1.32, 0), (0.28, 0.31, 0.72), blanc, 18, 11, UNI)
        s.boule((0, 1.37, 0.46), (0.25, 0.32, 0.32), blanc, 14, 10, UNI)
        s.boule((0, 1.39, -0.48), (0.28, 0.32, 0.34), blanc, 14, 10, UNI)
        s.tube([(0, 1.48, 0.60), (0, 1.84, 0.84), (0, 2.12, 0.95)], [0.225, 0.155, 0.125], blanc, 12, UNI)
        s.tube([(0, 2.17, 0.90), (0, 2.06, 1.18), (0, 1.92, 1.42)], [0.130, 0.112, 0.086], blanc, 11, UNI)
        s.boule((0, 1.90, 1.43), (0.088, 0.080, 0.085), rose, 10, 8, UNI)
        for c in (-1, 1):
            s.boule((c * 0.040, 1.915, 1.505), 0.013, 0x8A5A58, 5, 4, UNI)
            s.tube([(c * 0.065, 2.25, 0.90), (c * 0.085, 2.38, 0.88), (c * 0.08, 2.46, 0.90)], [0.040, 0.034, 0.004], blanc, 7, UNI)
            _oeil(s, (c * 0.100, 2.12, 1.14), 0.045, (c * 0.9, 0.05, 0.7))
            for q in range(4):                                      # les cils
                s.tube([(c * 0.128, 2.150, 1.115 + 0.022 * q), (c * 0.172, 2.180 + 0.006 * q, 1.100 + 0.036 * q)], 0.0045, NOIR_OEIL, 3, UNI)
            for t, pied in ((0.48, 0.52), (-0.52, -0.56)):
                s.tube([(c * 0.15, 1.24, t), (c * 0.17, 0.66, t + (0.05 if t > 0 else -0.07)), (c * 0.17, 0.10, pied)], [0.115, 0.062, 0.050], blanc, 9, UNI)
                s.tour((c * 0.17, 0.0, pied + 0.01), [(0.080, 0.0), (0.060, 0.11), (0.0, 0.12)], OR_ANCIEN, 10, OR)
        for q in range(12):                                         # la crinière et la queue, arc-en-ciel
            t = q / 11
            o = np.array([0.0, 2.27 - 0.62 * t, 0.86 - 0.34 * t])
            for c in (-1, 1):
                s.tube([o, o + [c * 0.13, -0.02, -0.07], o + [c * 0.17, -0.22 - 0.05 * alea(q), -0.05]], [0.045, 0.040, 0.004], arc[(q + (c > 0)) % 6], 6, UNI)
        for q in range(9):
            a = math.tau * q / 9
            s.tube([(0.03 * math.cos(a), 1.55 + 0.03 * math.sin(a), -0.78), (0.09 * math.cos(a), 1.50, -1.00 + 0.05 * math.sin(a)), (0.13 * math.cos(a), 0.98, -1.12 + 0.09 * math.sin(a)), (0.05 * math.cos(a), 0.46, -1.06)], [0.030, 0.045, 0.040, 0.004], arc[q % 6], 6, UNI)
        # La corne : un parapluie fermé, sa ficelle nouée sous le menton.
        d = np.array([0.0, 0.60, 0.80])
        o = np.array([0.0, 2.235, 0.99])
        s.tube([o, o + d * 0.92], 0.010, 0x3A3C46, 6, METAL)
        s.tube([o + d * t for t in (0.10, 0.16, 0.30, 0.52, 0.72)], [0.014, 0.060, 0.056, 0.042, 0.014], 0x2F4E8E, 9, TISSU)
        for q in range(3):
            a = math.tau * q / 3 + 0.5
            u = np.array([math.cos(a), -0.80 * math.sin(a), 0.60 * math.sin(a)])
            s.tube([o + d * t + u * r for t, r in ((0.12, 0.050), (0.30, 0.058), (0.52, 0.044), (0.72, 0.015))], 0.008, 0x5E7EBE, 4, TISSU)
        s.tube([o + d * 0.17 + 0.064 * np.array([math.cos(a), -0.80 * math.sin(a), 0.60 * math.sin(a)]) for a in np.linspace(0, math.tau, 13)[:-1]], 0.010, 0xF2EBDA, 5, TISSU, True)
        s.tube([o + [0, 0.0, 0.0], o + [0, -0.02, -0.10], o + [0, 0.05, -0.17], o + [0, 0.13, -0.14], o + [0, 0.13, -0.08]], 0.017, 0x8A5A34, 7, BOIS)
        s.tube([(0.145 * math.cos(a), 2.09 + 0.155 * math.sin(a), 1.02 - 0.05 * math.sin(a)) for a in np.linspace(0, math.tau, 17)[:-1]], 0.008, 0xC9A468, 5, TISSU, True)
        s.solide((0, 1.1, 0.1), (0.7, 2.2, 2.4))


def escargot(s, x, z, angle=0.0, y=0.0):
    """L'escargot de course, numéro 7, casque et pots d'échappement."""
    chair, coque_, raie = 0xD8B27A, 0x2A66AE, 0xF4EEE0
    with s.ici((x, y, z), angle):
        s.tube([(0, 0.06, -0.92), (0, 0.13, -0.45), (0, 0.16, 0.15), (0, 0.22, 0.56), (0, 0.44, 0.84), (0, 0.60, 0.92)], [0.02, 0.16, 0.20, 0.18, 0.135, 0.125], chair, 13, UNI)
        s.boule((0, 0.68, 0.95), (0.145, 0.135, 0.15), chair, 12, 9, UNI)
        c0 = np.array([0.0, 0.70, -0.14])
        pts, rs = [], []
        for t in np.linspace(0, 2.7 * math.tau, 58):                # la coquille : une spirale qui se resserre
            r = 0.40 * math.exp(-0.115 * t)
            pts.append(c0 + [0.0, r * math.sin(t - 1.2), r * math.cos(t - 1.2)])
            rs.append(0.30 * math.exp(-0.110 * t))
        s.tube(pts, rs, coque_, 15, UNI)
        for c in (-1, 1):
            bord = [p + np.array([c * r * 0.80, 0, 0]) + (p - c0) * 0.42 * (r / 0.30) for p, r in zip(pts, rs)][:24]
            s.tube(bord, [0.028 * (1 - 0.02 * q) for q in range(24)], raie, 6, UNI)
            with s.ici((c * 0.315, 0.74, -0.10), math.pi / 2 * c):
                s.tour((0, 0, 0), [(0.0, 0.0), (0.205, 0.0), (0.205, 0.02), (0.0, 0.022)], raie, 20, UNI, base=rot((1, 0, 0), math.pi / 2))
                s.ecriteau("7", (0, 0.0, 0.032), 0.0, 110, 0xC8303A)
            s.tube([(c * 0.07, 0.78, 0.99), (c * 0.11, 0.98, 1.06), (c * 0.13, 1.12, 1.10)], [0.030, 0.022, 0.020], chair, 7, UNI)
            _oeil(s, (c * 0.13, 1.17, 1.12), 0.062, (c * 0.15, -0.05, 1.0))
            s.tube([(c * 0.05, 0.63, 1.07), (c * 0.08, 0.60, 1.18)], [0.018, 0.012], chair, 5, UNI)
            s.tube([(c * 0.14, 0.24, -0.30), (c * 0.17, 0.22, -0.72), (c * 0.17, 0.27, -1.02)], [0.040, 0.040, 0.055], 0xC9CDD2, 10, METAL)
        s.nappe(lambda u, v: (0.158 * math.cos(math.tau * u) * math.cos(v * math.pi / 2), 0.72 + 0.150 * math.sin(v * math.pi / 2), 0.93 + 0.165 * math.sin(math.tau * u) * math.cos(v * math.pi / 2)), 18, 7, 0xC8303A, UNI, envers=True)
        s.tube([(0.162 * math.cos(a), 0.725, 0.93 + 0.168 * math.sin(a)) for a in np.linspace(0, math.tau, 19)[:-1]], 0.014, raie, 5, UNI, True)
        s.tube([(0.07 * math.cos(a), 0.655 + 0.05 * math.sin(a), 1.085) for a in np.linspace(math.pi * 1.12, math.pi * 1.88, 8)], 0.008, 0x8A4A3A, 4, UNI)
        s.solide((0, 0.6, 0), (0.8, 1.2, 2.1))


def poisson_chat(s, x, y, z, angle=0.0, k=1.0):
    """Le poisson-chat : l'avant réclame, l'arrière nage."""
    gris, raie, eau = 0x8E929C, 0x5E626E, 0x3E9AA0
    with s.ici((x, y, z), angle):
        K = lambda *p: tuple(k * q for q in p)
        s.boule(K(0, 0.20, 0.0), K(0.125, 0.15, 0.19), gris, 14, 10, TISSU)
        s.tube([K(0, 0.20, -0.10), K(0.02, 0.16, -0.32), K(0.10, 0.17, -0.50), K(0.20, 0.22, -0.60)], [0.135 * k, 0.095 * k, 0.050 * k, 0.020 * k], eau, 12, METAL)
        for q in range(4):                                         # les écailles, en rangs
            for j in range(7):
                a = math.pi * (0.10 + 0.80 * j / 6)
                r = 0.128 - 0.018 * q
                s.boule(K(0.01 * q + r * math.cos(a), 0.185 - 0.008 * q + r * math.sin(a), -0.14 - 0.055 * q), K(0.022, 0.018, 0.020), clair(eau, 0.12 + 0.10 * (j % 2)), 6, 4, METAL)
        for c in (-1, 1):
            with s.ici(K(0.21, 0.225, -0.615), base=rot((0, 1, 0), -0.75) @ rot((1, 0, 0), c * 0.75 - 1.57)):
                s.boule(K(0, 0.11, 0), K(0.012, 0.13, 0.06), clair(eau, 0.2), 8, 7, METAL)
            s.boule(K(c * 0.07, 0.05, 0.16), K(0.045, 0.04, 0.07), 0xF2EEE6, 8, 6, TISSU)
            s.tube([K(c * 0.08, 0.20, 0.10), K(c * 0.07, 0.08, 0.15)], [0.050 * k, 0.038 * k], gris, 8, TISSU)
            s.tour(K(c * 0.070, 0.475, 0.14), [(0.042 * k, 0.0), (0.022 * k, 0.05 * k), (0.0, 0.085 * k)], gris, 7, TISSU)
            _oeil(s, K(c * 0.050, 0.425, 0.245), 0.032 * k, (c * 0.12, 0.0, 1.0), blanc=0xC8E07A)
            for q in (-1, 0, 1):
                s.tube([K(c * 0.045, 0.372, 0.262), K(c * 0.20, 0.375 + 0.030 * q, 0.262)], 0.0025 * k, 0xF8F5EE, 3, UNI, bouts=False)
        s.boule(K(0, 0.415, 0.15), K(0.120, 0.105, 0.11), gris, 14, 10, TISSU)
        s.boule(K(0, 0.375, 0.235), K(0.052, 0.036, 0.034), 0xF2EEE6, 9, 6, TISSU)
        s.boule(K(0, 0.392, 0.268), K(0.014, 0.010, 0.010), 0xD88A8A, 6, 4, UNI)
        for q in range(3):
            s.tube([K(0.055 * (q - 1), 0.512, 0.12 + 0.02 * (1 - abs(q - 1))), K(0.045 * (q - 1), 0.495, 0.20)], 0.007 * k, raie, 4, UNI)
        s.tube([K(0.128 * math.cos(a), 0.300 + 0.02 * math.sin(a), 0.10 + 0.10 * math.sin(a)) for a in np.linspace(0, math.tau, 13)[:-1]], 0.012 * k, 0xC8303A, 5, UNI, True)


def silure(s, ou, angle=0.0, long=5.5, plafond=None):
    """Le squelette du grand silure, pendu à trois fils, couronné. Il nage vers +z ; `ou` est son milieu."""
    with s.ici(ou, angle):
        n = 30
        ligne = lambda t: np.array([0.20 * math.sin(t * 5.2), 0.10 * math.sin(t * 4.0 + 0.5), (0.5 - t) * long])      # t = 0 : la tête
        env = lambda t: math.sin(math.pi * min(1.0, 0.16 + 0.84 * t) ** 0.8) ** 0.8 * (1.0 - 0.45 * t)
        for q in range(n):
            t = 0.12 + 0.82 * q / (n - 1)
            p, g = ligne(t), env(t)
            s.boule(p, (0.075 * (0.45 + 0.6 * g), 0.075 * (0.45 + 0.6 * g), 0.060), OS, 8, 6, UNI)
            s.tube([p, p + [0, 0.16 + 0.22 * g, -0.07]], [0.022, 0.006], OS, 5, UNI)
            if q < 17:
                for c in (-1, 1):
                    r = 0.18 + 0.52 * g
                    s.tube([p, p + [c * r * 0.72, -0.08, -0.03], p + [c * r * 0.90, -r * 0.60, -0.10], p + [c * r * 0.42, -r * 1.25, -0.16]], [0.022, 0.024, 0.019, 0.006], OS, 5, UNI)
            else:
                s.tube([p, p + [0, -0.12 - 0.26 * g, -0.09]], [0.020, 0.005], OS, 5, UNI)
        s.tube([ligne(t) for t in np.linspace(0.10, 0.96, 22)], 0.026, fonce(OS, 0.08), 6, UNI)
        for q in range(13):                                        # la queue
            a = -1.05 + 2.1 * q / 12
            p = ligne(0.95)
            s.tube([p, p + [0.05 * math.sin(q), 0.52 * math.sin(a), -0.46 * math.cos(a) - 0.06]], [0.016, 0.005], OS, 4, UNI)
        t0 = ligne(0.03)
        s.boule(t0 + [0, 0.02, 0.0], (0.47, 0.20, 0.50), OS, 18, 11, UNI)
        s.tube([t0 + [0.45 * math.cos(a), -0.24, 0.02 + 0.50 * math.sin(a)] for a in np.linspace(-0.25, math.pi + 0.25, 16)], 0.050, OS, 8, UNI)
        for q in range(15):
            a = 0.10 + (math.pi - 0.20) * q / 14
            for y, h in ((-0.19, 0.07), (-0.05, -0.07)):
                s.tour(t0 + [0.44 * math.cos(a), y, 0.02 + 0.48 * math.sin(a)], [(0.016, 0.0), (0.0, h)] if h > 0 else [(0.0, h), (0.016, 0.0)], 0xFFFFFF, 5, UNI)
        for c in (-1, 1):
            s.boule(t0 + [c * 0.27, 0.12, 0.20], (0.085, 0.075, 0.085), 0x3A3038, 9, 7, UNI)
            s.tube([t0 + [c * 0.36, -0.02, 0.36], t0 + [c * 0.72, 0.06, 0.70], t0 + [c * 1.02, -0.18, 0.86], t0 + [c * 1.14, -0.62, 0.76]], [0.030, 0.024, 0.016, 0.004], OS, 6, UNI)
            s.tube([t0 + [c * 0.20, -0.26, 0.42], t0 + [c * 0.30, -0.48, 0.52], t0 + [c * 0.34, -0.72, 0.46]], [0.020, 0.014, 0.004], OS, 5, UNI)
            p = ligne(0.17)
            for q in range(6):
                s.tube([p + [c * 0.30, -0.18, 0.0], p + [c * (0.62 + 0.05 * q), -0.30 - 0.03 * q, 0.16 - 0.11 * q]], [0.016, 0.004], OS, 4, UNI)
        with s.ici(tuple(t0 + [0.05, 0.19, 0.02]), base=rot((0, 0, 1), -0.16)):        # la couronne, un peu de travers
            s.tour((0, 0, 0), [(0.235, 0.0), (0.255, 0.02), (0.250, 0.13), (0.225, 0.13)], OR_ANCIEN, 20, OR)
            for q in range(8):
                a = math.tau * q / 8
                s.tour((0.245 * math.cos(a), 0.12, 0.245 * math.sin(a)), [(0.050, 0.0), (0.012, 0.13), (0.0, 0.14)], OR_ANCIEN, 5, OR)
                s.boule((0.245 * math.cos(a), 0.275, 0.245 * math.sin(a)), 0.026, OR_ANCIEN, 7, 5, OR)
                s.boule((0.256 * math.cos(a + 0.39), 0.070, 0.256 * math.sin(a + 0.39)), 0.022, (0xB0203A, 0x2E5AA8)[q % 2], 6, 5, METAL)
        if plafond is not None:
            for t in (0.14, 0.46, 0.80):
                p = ligne(t)
                s.tube([p + [0, 0.10, 0], [p[0], plafond - ou[1], p[2]]], 0.006, 0x3A3C46, 4, METAL)


def ammonite(s, o, angle=0.0, k=1.0, coul=0xB8A078, base=None):
    """Une ammonite à plat contre un mur : elle regarde vers +z."""
    with s.ici(o, angle, base):
        pts, rs = [], []
        for t in np.linspace(0, 3.2 * math.tau, 64):
            r = 0.40 * k * math.exp(-0.105 * t)
            pts.append((r * math.cos(t), r * math.sin(t), 0.02 * k))
            rs.append(0.125 * k * math.exp(-0.105 * t))
        s.tube(pts, rs, coul, 9, PIERRE)
        for q in range(26):
            t = 0.36 * q
            r, g = 0.40 * k * math.exp(-0.105 * t), 0.128 * k * math.exp(-0.105 * t)
            d = np.array([math.cos(t), math.sin(t), 0.0])
            s.tube([d * (r + g * math.cos(a)) + [0, 0, 0.02 * k + g * math.sin(a)] for a in np.linspace(0.05, math.pi - 0.05, 7)], 0.013 * k * math.exp(-0.07 * t), clair(coul, 0.14), 4, UNI, bouts=False)


def trilobite(s, o, angle=0.0, k=1.0, coul=0x4A4E58):
    """Un trilobite d'ardoise, couché contre un mur : il regarde vers +z."""
    with s.ici(o, angle):
        for q in range(9):                                          # les segments, trois lobes chacun
            y = 0.10 - 0.075 * q
            l = 0.27 * (1.0 - 0.0085 * q * q)
            s.boule((0, y * k, 0.015 * k), (l * 0.36 * k, 0.050 * k, 0.075 * k), clair(coul, 0.10), 9, 6, UNI)
            for c in (-1, 1):
                s.boule((c * l * 0.66 * k, (y - 0.018) * k, 0.0), (l * 0.36 * k, 0.044 * k, 0.048 * k), coul, 9, 6, UNI)
        s.boule((0, 0.21 * k, 0.0), (0.30 * k, 0.15 * k, 0.075 * k), coul, 14, 8, UNI)
        s.boule((0, 0.22 * k, 0.03 * k), (0.12 * k, 0.13 * k, 0.085 * k), clair(coul, 0.12), 11, 8, UNI)
        for c in (-1, 1):
            _oeil(s, (c * 0.165 * k, 0.25 * k, 0.065 * k), 0.036 * k, (c * 0.2, 0.1, 1.0))
        s.boule((0, -0.56 * k, 0.0), (0.12 * k, 0.085 * k, 0.05 * k), coul, 10, 6, UNI)


def serpent_a_sonnette(s, x, y, z, angle=0.0, k=1.0):
    """Lové, l'œil mauvais, et au bout de la queue une sonnette de vélo."""
    vert, creme = 0x7E9A46, 0xE8DCA8
    with s.ici((x, y, z), angle):
        pts, rs = [], []
        for t in np.linspace(0, 2.55 * math.tau, 46):
            r = 0.235 - 0.042 * t / math.tau
            pts.append((r * k * math.cos(t), (0.045 + 0.050 * t / math.tau) * k, r * k * math.sin(t)))
            rs.append(0.048 * k)
        fin = np.array(pts[-1])
        pts += [fin + [-0.02 * k, 0.09 * k, 0.02 * k], fin + [-0.02 * k, 0.19 * k, 0.07 * k], fin + [0, 0.24 * k, 0.16 * k]]
        rs += [0.044 * k, 0.038 * k, 0.034 * k]
        s.tube(pts, rs, vert, 10, METAL)
        for q in range(4, 44, 3):
            s.boule(np.array(pts[q]) + [0, 0.040 * k, 0], (0.030 * k, 0.014 * k, 0.030 * k), creme, 6, 4, UNI)
        t = fin + [0, 0.245 * k, 0.20 * k]
        s.boule(t, (0.050 * k, 0.036 * k, 0.068 * k), vert, 10, 7, METAL)
        for c in (-1, 1):
            _oeil(s, t + [c * 0.030 * k, 0.026 * k, 0.026 * k], 0.017 * k, (c * 0.3, 0.1, 1.0), blanc=0xF0D860)
            s.tube([t + [0, -0.010 * k, 0.062 * k], t + [0, -0.014 * k, 0.10 * k], t + [c * 0.012 * k, -0.018 * k, 0.125 * k]], 0.003 * k, 0xC8303A, 3, UNI)
        q0 = np.array(pts[0])
        s.tube([q0, q0 + [0.06 * k, 0.03 * k, -0.06 * k], q0 + [0.09 * k, 0.14 * k, -0.08 * k]], [0.046 * k, 0.030 * k, 0.014 * k], vert, 8, METAL)
        b = q0 + [0.09 * k, 0.145 * k, -0.08 * k]
        s.tour(b, [(0.052 * k, 0.0), (0.054 * k, 0.012 * k), (0.044 * k, 0.034 * k), (0.018 * k, 0.046 * k), (0.0, 0.048 * k)], 0xD8DCE2, 16, METAL)
        s.tube([b + [0.04 * k, 0.008 * k, 0.02 * k], b + [0.085 * k, 0.006 * k, 0.05 * k]], [0.006 * k, 0.010 * k], 0x3A3C46, 5, METAL)


def nid_de_poule(s, x, z, angle=0.0):
    """Un morceau de chaussée, son trou, de la paille, quatre œufs, et le cône qui veille."""
    with s.ici((x, 0, z), angle):
        trou = [(0.52 * math.cos(a) * (1 + 0.10 * math.sin(3 * a)), 0.40 * math.sin(a) * (1 + 0.12 * math.cos(2 * a + 1))) for a in np.linspace(0, math.tau, 19)[:-1]]
        bord = [(-1.15, -0.85), (1.05, -0.92), (1.18, 0.10), (1.02, 0.88), (-0.30, 0.94), (-1.10, 0.80)]
        s.boite((0, 0.05, 0), (2.7, 0.10, 2.2), 0xE8DEC8, style=BOIS)
        s.poly([(b, a) for a, b in bord], (0, 0.36, 0), (0, 0, 1), (1, 0, 0), 0x565860, UNI, trous=[[(b, a) for a, b in trou]])
        for q in range(60):                                         # le grain du goudron
            a, b = -1.0 + 2.0 * alea(q + 200), -0.80 + 1.6 * alea(q + 300)
            if (a / 0.60) ** 2 + (b / 0.48) ** 2 > 1.0:
                s.boite((a, 0.361, b), (0.035, 0.005, 0.028), (0x6E7078, 0x3E4048, 0x82848C)[q % 3], 1.3 * q, biseau=0.0)
        for (a, b), (c, d) in zip(bord, bord[1:] + bord[:1]):
            s.rect((c, 0.10, d), (a - c, 0, b - d), (0, 0.26, 0), 0x6E665C, PIERRE)
        for p, q in zip(trou, trou[1:] + trou[:1]):
            s.rect((p[0] * 0.8, 0.12, p[1] * 0.8), (q[0] * 0.8 - p[0] * 0.8, 0, q[1] * 0.8 - p[1] * 0.8), (p[0] * 0.2, 0.24, p[1] * 0.2), 0x5E5850, PIERRE, carte=False)
        s.poly([(b * 0.8, a * 0.8) for a, b in trou], (0, 0.13, 0), (0, 0, 1), (1, 0, 0), 0x5A4636, TISSU)
        s.boite((-0.80, 0.364, 0.0), (0.14, 0.006, 1.50), 0xF2EEE6, biseau=0.0)
        for q in range(46):
            a, r = math.tau * alea(q), 0.62 + 0.40 * alea(q + 60)
            p = np.array([0.40 * r * math.cos(a), 0.17 + 0.10 * alea(q + 9), 0.31 * r * math.sin(a)])
            b = a + 1.4 + alea(q + 5)
            s.tube([p, p + [0.17 * math.cos(b), 0.04 * alea(q + 3), 0.17 * math.sin(b)]], 0.008, (0xE0BE6A, 0xC9A04E, 0xEED08A)[q % 3], 3, UNI, bouts=False)
        for q in range(4):
            a = math.tau * q / 4 + 0.4
            s.boule((0.115 * math.cos(a), 0.235, 0.095 * math.sin(a)), (0.062, 0.078, 0.062), (0xF2E2CC, 0xE8CDB0)[q % 2], 11, 8, UNI)
        with s.ici((0.86, 0.36, -0.58)):                            # le cône de chantier
            s.boite((0, 0.015, 0), (0.30, 0.03, 0.30), 0xE8602A)
            for r0, r1, y0, y1, c in ((0.115, 0.088, 0.03, 0.18, 0xE8602A), (0.088, 0.060, 0.18, 0.32, 0xF4F0E8), (0.060, 0.028, 0.32, 0.50, 0xE8602A)):
                s.tour((0, 0, 0), [(r0, y0), (r1, y1)] + ([(0.0, y1)] if y1 > 0.45 else []), c, 14, UNI)
        s.solide((0, 0.18, 0), (2.7, 0.36, 2.2))


def papillons(s, o, angle=0.0, colonnes=4, rangs=3, graine=0):
    """Un cadre de papillons de pare-brise, épinglés avec soin : il regarde vers +z ; `o` est son milieu."""
    with s.ici(o, angle):
        l, h = 0.36 * colonnes + 0.14, 0.34 * rangs + 0.14
        s.rect((-l / 2, -h / 2, 0.012), (l, 0, 0), (0, h, 0), 0xF4EEDC, UNI, carte=True)
        s.cadre((-l / 2, -h / 2, 0.012), (l, 0, 0), (0, h, 0), 0.06, 0x5A3826, 0.05, BOIS)
        for i in range(colonnes):
            for j in range(rangs):
                q = graine + i * 5 + j * 3
                x, y = -l / 2 + 0.07 + 0.36 * (i + 0.5), -h / 2 + 0.07 + 0.34 * (j + 0.5)
                c = (0xF6F2E2, 0xF2DC7A, 0xEFB8B0, 0xBFDCC0, 0xC4D4EC)[q % 5]
                b = 0.55 * (0.5 - alea(q))
                with s.ici((x, y, 0.03), base=rot((0, 0, 1), b)):
                    for d in (-1, 1):                               # deux ailes pliées, et leurs lignes d'encre
                        u = np.array([d * 0.115, 0.0, 0.050])
                        v = np.array([0.0, 0.215, 0.0])
                        a0 = np.array([0.0, -0.1075, 0.0])
                        s.rect(a0 if d > 0 else a0 + u, u if d > 0 else -u, v, c, UNI, carte=False)
                        n = np.cross(u, v) * (1 if d > 0 else -1)
                        n = n / np.linalg.norm(n) * 0.002
                        for t in range(4):
                            w = a0 + v * (0.16 + 0.19 * t) + u * 0.16 + n
                            s.rect(w if d > 0 else w + u * 0.62, u * 0.62 if d > 0 else -u * 0.62, v * 0.055, 0x5A5E70 if t else 0xC8303A, UNI, carte=False)
                    s.tube([(0, 0, 0.0), (0, 0, 0.055)], 0.003, 0x9AA0AC, 4, METAL)
                    s.boule((0, 0, 0.058), 0.009, 0xC8303A, 6, 5, UNI)


def oeuf_au_plat(s, x, y, z, k=1.0, graine=0):
    """Un œuf au plat pris dans la roche, avec sa bulle."""
    s.nappe(lambda u, v: (x + k * v * 0.15 * (1 + 0.20 * math.sin(3 * math.tau * u + graine) + 0.08 * math.sin(7 * math.tau * u)) * math.cos(math.tau * u), y + 0.016 * k * (1 - v ** 3),
                          z + k * v * 0.15 * (1 + 0.20 * math.sin(3 * math.tau * u + graine) + 0.08 * math.sin(7 * math.tau * u)) * math.sin(math.tau * u)), 28, 5, 0xE9E4D6, PIERRE, envers=False)
    s.boule((x + 0.02 * k, y + 0.012 * k, z), (0.055 * k, 0.034 * k, 0.055 * k), 0xD89A34, 14, 8, UNI)


def conservateur(s, x, y, z, angle=0.0):
    """Le conservateur, en cire, endormi sur son bureau : il regarde vers +z, la tête sur ses bras croisés."""
    costume, peau, blanc = 0x3E4A5E, 0xE8B898, 0xF4F1EA
    with s.ici((x, y, z), angle):
        s.tube([(0, 0.52, -0.42), (0, 0.86, -0.36), (0, 1.02, -0.14), (0, 0.98, 0.04)], [0.21, 0.205, 0.185, 0.10], costume, 13, TISSU)
        for c in (-1, 1):
            s.tube([(c * 0.19, 1.00, -0.18), (c * 0.33, 0.88, 0.06), (c * 0.10, 0.85, 0.24), (-c * 0.10, 0.85, 0.27 + 0.02 * c)], [0.085, 0.072, 0.060, 0.050], costume, 9, TISSU)
            s.boule((-c * 0.17, 0.845, 0.28 + 0.02 * c), (0.055, 0.032, 0.042), peau, 8, 6, UNI)
            s.tube([(c * 0.10, 0.53, -0.34), (c * 0.13, 0.50, 0.06), (c * 0.13, 0.10, 0.10)], [0.095, 0.080, 0.060], fonce(costume, 0.12), 9, TISSU)
            s.boite((c * 0.13, 0.05, 0.16), (0.10, 0.09, 0.27), 0x2A2220, style=UNI)
        with s.ici((0.03, 1.035, 0.14), base=rot((0, 0, 1), -0.30) @ rot((1, 0, 0), 0.55)):
            s.boule((0, 0, 0), (0.120, 0.135, 0.130), peau, 15, 11, UNI)
            s.boule((0, -0.012, 0.128), (0.024, 0.026, 0.030), fonce(peau, 0.06), 8, 6, UNI)
            for c in (-1, 1):
                s.boule((c * 0.122, 0.0, 0.0), (0.018, 0.034, 0.026), fonce(peau, 0.05), 7, 5, UNI)
                s.tube([(c * 0.074, 0.030, 0.107), (c * 0.048, 0.020, 0.122), (c * 0.022, 0.028, 0.129)], 0.0045, 0x5A3A2E, 4, UNI)          # les yeux clos
                s.tube([(c * 0.010, -0.044, 0.130), (c * 0.050, -0.052, 0.125), (c * 0.105, -0.028, 0.098), (c * 0.125, 0.000, 0.085)], [0.020, 0.020, 0.012, 0.003], blanc, 7, TISSU)
                s.tube([(c * 0.030, 0.062, 0.120), (c * 0.082, 0.058, 0.098)], [0.012, 0.008], blanc, 5, TISSU)
                s.tube([(c * 0.050 + 0.034 * math.cos(a), 0.108 + 0.022 * math.sin(a), 0.094 + 0.024 * math.sin(a) * -1.0) for a in np.linspace(0, math.tau, 13)[:-1]], 0.0045, LAITON, 4, OR, True)
                for q in range(5):
                    s.boule((c * (0.105 - 0.006 * q), 0.030 - 0.02 * q, -0.035 - 0.018 * q), (0.030, 0.034, 0.034), blanc, 7, 5, TISSU)
        s.boite((0, 0.945, 0.055), (0.11, 0.045, 0.03), 0xC8303A, style=TISSU)
        s.solide((0, 0.55, -0.25), (0.6, 1.1, 0.7))
