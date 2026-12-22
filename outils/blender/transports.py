"""Fabrique les véhicules et le mobilier des transports : bus, taxi, train, poteaux d'arrêt. Export glTF.

Utilisation :  python3 outils/blender/transports.py modeles [nom...]
(ou, avec Blender installé :  blender -b -P outils/blender/transports.py -- modeles)

Mêmes conventions que decor.py : l'avant regarde +Y dans Blender (donc -Z dans Godot), le blanc pur
est teinté par le jeu, le magenta pur devient la couleur de la ligne. Tout est inventé : ni le bus,
ni le train, ni leurs couleurs ne reprennent ceux d'une compagnie existante.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from personnages import Modele  # noqa: E402
from decor import BLANC, GRIS, MAGENTA, NOIR, VITRE, bloc, exporter, roue, voiture  # noqa: E402

CREME, ACIER, SOMBRE = 0xF6F1E4, 0x9AA0AB, 0x3A3D48
PHARE, FEU, AMBRE = 0xFFF8DC, 0xC8302C, 0xF2A33A


def vitrage(m, x, y0, y1, z0, z1, pas, couleur_montant=BLANC):
    """Bandeau vitré sur le flanc `x`, coupé par des montants réguliers."""
    s = 1.0 if x > 0 else -1.0
    bloc(m, (x + s * 0.008, (y0 + y1) / 2, (z0 + z1) / 2), (0.03, y1 - y0, z1 - z0), VITRE)
    n = max(1, round((y1 - y0) / pas))
    for k in range(1, n):
        bloc(m, (x + s * 0.013, y0 + (y1 - y0) * k / n, (z0 + z1) / 2), (0.03, 0.08, z1 - z0), couleur_montant)
    # Reflet clair en biais sur une vitre sur deux, comme dans un dessin animé.
    for k in range(0, n, 2):
        y = y0 + (y1 - y0) * (k + 0.5) / n

        def biais(co):
            if co.z > 0:
                co.y += 0.22
        bloc(m, (x + s * 0.016, y - 0.1, (z0 + z1) / 2), (0.02, 0.16, (z1 - z0) * 0.86), 0x4A5D7E, 0.0, biais)


def porte(m, x, y, largeur, z0, z1, cadre=0xDDE3EA):
    s = 1.0 if x > 0 else -1.0
    zc, h = (z0 + z1) / 2, z1 - z0
    bloc(m, (x + s * 0.014, y, zc), (0.03, largeur, h), cadre)
    for d in (-1, 1):
        bloc(m, (x + s * 0.022, y + d * largeur * 0.245, zc + 0.08), (0.03, largeur * 0.40, h * 0.76), VITRE)
    bloc(m, (x + s * 0.028, y, zc), (0.03, 0.035, h), 0x50545C)


def bus():
    m = Modele()
    L, larg, bas, haut = 11.0, 2.55, 0.34, 3.02

    def galbe(co):
        if co.y > 0 and co.z > 0:
            co.y -= 0.20
        if co.y < 0 and co.z > 0:
            co.y += 0.08

    bloc(m, (0, 0, (bas + haut) / 2), (larg, L, haut - bas), BLANC, 0.15, galbe, segments=3)
    bloc(m, (0, 0, 0.37), (larg - 0.06, L - 0.16, 0.26), SOMBRE)
    x = larg / 2
    for s in (1, -1):
        # Bande à la couleur de la ligne, qui remonte vers l'arrière, et filet doré.
        bloc(m, (s * (x + 0.004), 0.15, 0.80), (0.03, L - 0.9, 0.26), MAGENTA)

        def vague(co):
            if co.y < 0:
                co.z += 0.0 if co.z < 0 else 0.75
        bloc(m, (s * (x + 0.005), -4.15, 1.02), (0.03, 2.1, 0.22), MAGENTA, 0.0, vague)
        bloc(m, (s * (x + 0.006), 0.15, 0.965), (0.03, L - 0.9, 0.035), 0xE9C46A)
        bloc(m, (s * (x + 0.004), 0.0, 2.80), (0.03, L - 0.7, 0.12), MAGENTA)
    vitrage(m, -x, -4.9, 4.55, 1.38, 2.55, 1.35)
    vitrage(m, x, -4.9, 3.55, 1.38, 2.55, 1.35)
    porte(m, x, 4.25, 1.15, 0.44, 2.62)
    porte(m, x, -0.35, 1.35, 0.44, 2.62)
    # Pare-brise, girouette, phares, essuie-glaces, plaque.
    yv = L / 2

    def pare_brise(co):
        if co.z > 0:
            co.y -= 0.17
    bloc(m, (0, yv - 0.045, 1.86), (larg - 0.22, 0.10, 1.42), VITRE, 0.05, pare_brise)
    bloc(m, (0, yv - 0.17, 2.78), (1.9, 0.14, 0.30), NOIR, 0.03)
    bloc(m, (0, yv + 0.012, 0.88), (larg - 0.5, 0.05, 0.30), MAGENTA, 0.02)
    bloc(m, (0, yv + 0.03, 0.42), (larg - 0.1, 0.12, 0.24), SOMBRE, 0.05)
    bloc(m, (0, yv + 0.095, 0.43), (0.5, 0.02, 0.12), 0xF4F1E8)
    m.boule((0, yv + 0.03, 0.90), (0.15, 0.05, 0.15), 0xE9C46A, "racine", 12, 8)      # écusson
    for s in (1, -1):
        m.boule((s * 0.92, yv + 0.0, 0.88), (0.19, 0.08, 0.15), PHARE, "racine", 12, 8)
        m.boule((s * 1.16, yv - 0.06, 0.88), (0.08, 0.07, 0.10), AMBRE, "racine", 8, 6)
        m.tube((s * 0.35, yv + 0.02, 1.20), (s * 0.75, yv - 0.02, 1.72), 0.012, 0.010, NOIR, "racine", 4)
        # Grands rétroviseurs en oreilles.
        m.tube((s * 1.18, yv - 0.22, 2.66), (s * 1.46, yv + 0.20, 2.56), 0.03, 0.03, SOMBRE, "racine", 6)
        bloc(m, (s * 1.46, yv + 0.20, 2.28), (0.20, 0.08, 0.46), SOMBRE, 0.03)
        bloc(m, (s * 1.46, yv + 0.155, 2.28), (0.15, 0.02, 0.38), 0xBFDDF0)
        # Feux arrière.
        bloc(m, (s * 1.08, -yv + 0.0, 1.05), (0.16, 0.05, 0.42), FEU, 0.02)
        bloc(m, (s * 1.08, -yv + 0.0, 1.38), (0.16, 0.05, 0.16), AMBRE, 0.02)
        for y in (3.0, -3.0):
            roue(m, s * (x - 0.14), y, 0.46, 0.28)
            m.boule((s * (x + 0.002), y, 0.48), (0.035, 0.58, 0.58), SOMBRE, "racine", 12, 6, garder=lambda co: co.z > 0.42)
    bloc(m, (0, -yv + 0.015, 2.05), (larg - 0.5, 0.06, 0.95), VITRE, 0.03)
    for k in range(4):
        bloc(m, (0, -yv - 0.005, 0.72 + k * 0.11), (1.3, 0.03, 0.05), SOMBRE)
    bloc(m, (0, -yv - 0.02, 0.44), (larg - 0.1, 0.10, 0.22), SOMBRE, 0.04)
    # Toit : climatisation, trappe, antenne.
    bloc(m, (0, -1.6, 3.11), (1.75, 2.7, 0.22), 0xE3E6EA, 0.07, segments=2)
    bloc(m, (0, 1.7, 3.05), (0.9, 0.9, 0.08), ACIER, 0.03)
    m.tube((0.5, 4.2, 3.0), (0.5, 4.0, 3.45), 0.012, 0.006, NOIR, "racine", 4)
    return m


def taxi():
    m = voiture("berline")
    # Lanterne de toit et damier sur les portières.
    bloc(m, (0, -0.28, 1.375), (0.74, 0.20, 0.05), NOIR, 0.01)
    bloc(m, (0, -0.28, 1.475), (0.64, 0.17, 0.17), 0xFFF1BE, 0.03)
    for s in (1, -1):
        for k in range(20):
            for r in range(2):
                y = -1.33 + k * 0.14
                if abs(y - 1.445) < 0.36 or abs(y + 1.425) < 0.36:
                    continue                            # passages de roue
                bloc(m, (s * 0.885, y, 0.50 + r * 0.075), (0.02, 0.14, 0.075), NOIR if (k + r) % 2 else 0xF7F5EE)
    return m


def train(genre):
    """Voiture de 19 m du chemin de fer ; `tete` a un nez arrondi vers l'avant."""
    m = Modele()
    tete = genre == "tete"
    L, larg, bas, haut = 19.0, 2.85, 0.75, 3.85

    def nez(co):
        if tete and co.y > 0:
            co.x *= 0.66
            if co.z > 0:
                co.y -= 2.3
                co.x *= 0.88
            else:
                co.y -= 0.25

    bloc(m, (0, 0, (bas + haut) / 2), (larg, L, haut - bas), 0xF1F0EC, 0.22, nez, segments=3)
    bloc(m, (0, -0.4 if tete else 0, 0.62), (larg - 0.2, L - (1.6 if tete else 0.3), 0.55), SOMBRE)
    x = larg / 2
    y1 = 5.9 if tete else 9.1
    for s in (1, -1):
        bloc(m, (s * (x + 0.004), (y1 - 9.3) / 2, 1.22), (0.03, y1 + 9.3, 0.42), MAGENTA)
        bloc(m, (s * (x + 0.005), (y1 - 9.3) / 2, 1.47), (0.03, y1 + 9.3, 0.06), 0xE9C46A)
        bloc(m, (s * (x + 0.004), (y1 - 9.3) / 2, 3.42), (0.03, y1 + 9.3, 0.14), MAGENTA)
        vitrage(m, s * x, -9.0, y1 - 0.2, 1.95, 2.95, 1.75, 0xF1F0EC)
        for y in ((-6.2, 3.4) if tete else (-6.2, 6.2)):
            porte(m, s * x, y, 1.5, 0.92, 3.22, 0xE9C46A)
    if tete:
        def pare_brise(co):
            if co.z > 0:
                co.y -= 1.45
                co.x *= 0.88
        bloc(m, (0, 8.98, 2.62), (larg * 0.66 - 0.12, 0.14, 1.35), VITRE, 0.05, pare_brise)
        bloc(m, (0, 9.22, 1.50), (larg * 0.66 - 0.02, 0.12, 0.62), MAGENTA, 0.04)
        for s in (1, -1):
            m.boule((s * 0.66, 9.27, 1.50), (0.17, 0.06, 0.12), PHARE, "racine", 10, 6)
            m.boule((s * 0.70, 9.24, 1.18), (0.12, 0.06, 0.08), FEU, "racine", 8, 6)
        bloc(m, (0, 9.05, 0.72), (larg * 0.6, 0.5, 0.4), SOMBRE, 0.06)
    # Bogies, toiture, soufflets.
    for y in (-6.4, 6.0 if tete else 6.4):
        bloc(m, (0, y, 0.42), (2.0, 3.0, 0.34), 0x2A2C33, 0.04)
        for s in (1, -1):
            for d in (-1.0, 1.0):
                m.tube((s * 0.66, y + d, 0.42), (s * 0.82, y + d, 0.42), 0.42, 0.42, 0x50545C, "racine", 14)
    bloc(m, (0, -0.8, haut + 0.06), (1.7, 11.5, 0.22), ACIER, 0.06)
    bloc(m, (0, -L / 2 - 0.12, 2.25), (larg - 0.45, 0.45, 2.8), SOMBRE)
    if not tete:
        bloc(m, (0, L / 2 + 0.12, 2.25), (larg - 0.45, 0.45, 2.8), SOMBRE)
        m.tube((0, 4.0, haut + 0.15), (0, 4.9, haut + 0.95), 0.04, 0.035, 0x50545C, "racine", 5)
        m.tube((0, 4.9, haut + 0.95), (0, 4.1, haut + 1.75), 0.035, 0.03, 0x50545C, "racine", 5)
        bloc(m, (0, 4.1, haut + 1.78), (1.7, 0.10, 0.05), SOMBRE)
    return m


def poteau_bus():
    """Poteau d'arrêt : disque à la couleur de la ligne, cadre des horaires. Face vers la rue (+Y)."""
    m = Modele()
    m.tube((0, 0, 0), (0, 0, 0.12), 0.16, 0.13, SOMBRE, "racine", 10)
    m.tube((0, 0, 0.1), (0, 0, 2.95), 0.035, 0.035, ACIER, "racine", 8)
    for s in (1, -1):
        m.tube((0, 0, 2.72), (0, s * 0.045, 2.72), 0.30, 0.30, MAGENTA, "racine", 20)
        m.tube((0, s * 0.04, 2.72), (0, s * 0.055, 2.72), 0.235, 0.235, 0xF7F5EE, "racine", 20)
        # Petit bus dessiné dans le disque.
        bloc(m, (0, s * 0.06, 2.74), (0.28, 0.012, 0.16), MAGENTA, 0.0)
        bloc(m, (0, s * 0.066, 2.765), (0.23, 0.012, 0.06), 0xF7F5EE)
        for d in (-0.08, 0.08):
            m.tube((d, s * 0.055, 2.655), (d, s * 0.07, 2.655), 0.026, 0.026, NOIR, "racine", 8)
    bloc(m, (0.0, 0, 2.28), (0.80, 0.09, 0.20), 0xF7F5EE, 0.01)
    bloc(m, (0, 0, 1.45), (0.46, 0.06, 0.72), SOMBRE, 0.015)
    for s in (1, -1):
        bloc(m, (0, s * 0.032, 1.45), (0.40, 0.012, 0.66), 0xF7F5EE)
        for k in range(6):
            bloc(m, (0, s * 0.04, 1.68 - k * 0.09), (0.32, 0.008, 0.028), 0x9FB0C8 if k else MAGENTA)
    return m


def borne_taxi():
    m = Modele()
    m.tube((0, 0, 0), (0, 0, 0.14), 0.18, 0.14, SOMBRE, "racine", 10)
    m.tube((0, 0, 0.1), (0, 0, 3.0), 0.045, 0.045, SOMBRE, "racine", 8)
    bloc(m, (0, 0, 2.78), (0.92, 0.18, 0.34), 0xF2B632, 0.04)
    for s in (1, -1):
        for k in range(8):
            bloc(m, (-0.385 + k * 0.11, s * 0.092, 2.585), (0.11, 0.012, 0.05), NOIR if k % 2 else 0xF7F5EE)
    m.tube((0, 0, 2.95), (0, 0, 3.10), 0.07, 0.05, AMBRE, "racine", 8)
    return m


def distributeur():
    """Distributeur de titres de transport ; l'écran regarde +Y."""
    m = Modele()
    bloc(m, (0, 0, 0.92), (0.84, 0.62, 1.76), 0x2F5D8C, 0.05, segments=2)
    bloc(m, (0, 0.0, 0.05), (0.90, 0.68, 0.10), SOMBRE)
    bloc(m, (0, 0.30, 1.62), (0.76, 0.05, 0.24), 0xE9C46A, 0.01)

    def pente(co):
        if co.z > 0:
            co.y -= 0.10
    bloc(m, (-0.08, 0.315, 1.26), (0.50, 0.05, 0.36), 0xBFE6F2, 0.02, pente)
    for k in range(3):
        bloc(m, (-0.08, 0.345 - k * 0.028, 1.17 + k * 0.10), (0.36, 0.01, 0.035), 0x3F6E9E)
    bloc(m, (0.30, 0.318, 1.22), (0.12, 0.05, 0.22), 0x22303F, 0.01)
    bloc(m, (0.30, 0.345, 1.28), (0.09, 0.02, 0.015), 0xF7F5EE)
    bloc(m, (0, 0.315, 0.72), (0.46, 0.04, 0.16), 0x1E2A38, 0.02)
    bloc(m, (0.10, 0.36, 0.70), (0.13, 0.09, 0.006), 0xF7F5EE)        # un billet oublié
    return m


def chariot():
    """Chariot à bagages chargé de trois valises."""
    m = Modele()
    bloc(m, (0, 0, 0.26), (0.60, 1.05, 0.05), ACIER, 0.01)
    for s in (1, -1):
        m.tube((s * 0.27, -0.50, 0.26), (s * 0.27, -0.66, 1.02), 0.02, 0.02, ACIER, "racine", 6)
        for y in (0.42, -0.42):
            m.tube((s * 0.24, y, 0.10), (s * 0.29, y, 0.10), 0.10, 0.10, NOIR, "racine", 10)
            m.tube((s * 0.26, y, 0.10), (s * 0.26, y, 0.26), 0.015, 0.015, ACIER, "racine", 5)
    m.tube((-0.28, -0.66, 1.02), (0.28, -0.66, 1.02), 0.025, 0.025, 0xD8342E, "racine", 6)
    valise_a(m, (0, 0.02, 0.29), 0x8A4B32, (0.52, 0.86, 0.24))
    valise_a(m, (0.02, -0.05, 0.53), 0x2F6F6B, (0.46, 0.70, 0.20))
    valise_a(m, (-0.03, 0.08, 0.73), 0xD9A441, (0.36, 0.52, 0.16))
    return m


def valise_a(m, base, couleur, taille):
    x, y, z = base
    l, p, h = taille
    bloc(m, (x, y, z + h / 2), (l, p, h), couleur, 0.04, segments=2)
    for s in (1, -1):
        bloc(m, (x, y + s * p * 0.27, z + h / 2), (l + 0.012, 0.04, h + 0.012), 0x4A3428, 0.0)
    bloc(m, (x + l / 2 + 0.02, y, z + h / 2), (0.03, 0.16, 0.05), 0x4A3428, 0.01)


MODELES = {
    "bus": bus, "taxi": taxi, "train_tete": lambda: train("tete"), "train_milieu": lambda: train("milieu"),
    "poteau_bus": poteau_bus, "borne_taxi": borne_taxi, "distributeur": distributeur, "chariot": chariot,
}

if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    dossier = args[0] if args else "modeles"
    for nom, fabrique in MODELES.items():
        if len(args) > 1 and nom not in args[1:]:
            continue
        print(nom, exporter(fabrique(), "transport_" + nom, dossier), "triangles")
