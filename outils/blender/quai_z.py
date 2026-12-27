"""Ce que Mina a posé sur le quai (quête 7, v59) : le vieux composteur du Tram Z et sa caisse à outils. Export glTF.

Utilisation :  python3 outils/blender/quai_z.py modeles

Cotes dans le repère du jeu (X le long du quai, Y vers le haut, Z vers celui qui composte), comme mobilier.py. Objets inventés.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from personnages import Modele  # noqa: E402
from decor import exporter  # noqa: E402
from mobilier import B, S, T, fil  # noqa: E402

NUIT, LAITON, CUIVRE, CREME, ROUGE, FER, BOIS = 0x2E2A5C, 0xE0B455, 0xC8743A, 0xF2E4C4, 0xD8482E, 0x3A3C46, 0x9A6236
FILS = (0xF2B84A, 0x46D2DE, 0xE8609C)


def composteur():
    """Une borne de 1896 qui n'a jamais été démontée : un fût tourné, une boîte à fente, un levier, une cloche."""
    m = Modele()
    T(m, (0, 0, 0), (0, 0.10, 0), 0.23, 0.21, FER, 16)
    T(m, (0, 0.10, 0), (0, 0.17, 0), 0.17, 0.12, LAITON, 16)
    T(m, (0, 0.17, 0), (0, 0.82, 0), 0.085, 0.070, NUIT, 14)
    for y in (0.34, 0.66):
        T(m, (0, y, 0), (0, y + 0.045, 0), 0.105, 0.105, LAITON, 16)
    # Trois fils qui montent le long du fût.
    for k, c in enumerate(FILS):
        fil(m, [(0.098 * math.cos(q * 0.8 + 2.1 * k), 0.16 + 0.66 * q / 14, 0.098 * math.sin(q * 0.8 + 2.1 * k)) for q in range(15)], 0.012, c, 5)
    B(m, (0, 1.06, 0), (0.40, 0.48, 0.26), NUIT, 0.05)
    B(m, (0, 0.83, 0), (0.44, 0.05, 0.30), LAITON, 0.015)
    B(m, (0, 1.30, 0), (0.44, 0.05, 0.30), LAITON, 0.015)
    B(m, (0, 1.10, 0.131), (0.28, 0.17, 0.02), CREME, 0.01)           # le cadran et la fente
    B(m, (0, 1.045, 0.146), (0.20, 0.022, 0.012), 0x14121C, 0.0)
    B(m, (0, 0.945, 0.134), (0.24, 0.05, 0.02), CUIVRE, 0.01)
    B(m, (0.05, 1.02, 0.18), (0.085, 0.008, 0.10), 0xF8F3E6, 0.0)     # un billet oublié là
    T(m, (0.20, 1.10, 0), (0.27, 1.10, 0), 0.035, 0.035, LAITON, 10)   # le levier
    fil(m, [(0.26, 1.10, 0), (0.29, 1.24, 0.03), (0.30, 1.40, 0.06)], 0.016, FER)
    S(m, (0.30, 1.43, 0.065), (0.040, 0.040, 0.040), ROUGE, 10, 8)
    T(m, (0, 1.32, 0), (0, 1.38, 0), 0.030, 0.030, LAITON, 8)          # la cloche
    S(m, (0, 1.38, 0), (0.105, 0.085, 0.105), LAITON, 14, 8, lambda p: p.z > 1.378)
    S(m, (0, 1.475, 0), (0.022, 0.022, 0.022), CUIVRE, 8, 6)
    return m


def caisse():
    """La caisse à outils, ouverte, où l'on s'assoit ; une burette, une clé de douze, un thermos."""
    m = Modele()
    B(m, (0, 0.17, 0), (0.66, 0.32, 0.34), ROUGE, 0.03)
    B(m, (0, 0.335, 0), (0.68, 0.03, 0.36), 0xB83A24, 0.01)
    B(m, (0, 0.44, -0.19), (0.68, 0.24, 0.035), 0xB83A24, 0.012)
    for x in (-0.20, 0.20):
        B(m, (x, 0.25, 0.175), (0.06, 0.08, 0.02), LAITON, 0.008)
    for k, (x, c) in enumerate(((-0.22, 0xC8CCD8), (-0.08, 0xF2B632), (0.06, 0xC8CCD8), (0.20, 0x3A78C8))):
        T(m, (x, 0.32, 0.02), (x + 0.03 * (-1) ** k, 0.52, 0.05), 0.016, 0.014, c, 7)
    T(m, (0.52, 0, 0.10), (0.52, 0.11, 0.10), 0.085, 0.080, 0xB9C4D8, 14)
    T(m, (0.52, 0.11, 0.10), (0.52, 0.18, 0.10), 0.080, 0.022, 0xB9C4D8, 14)
    fil(m, [(0.52, 0.17, 0.10), (0.56, 0.27, 0.13), (0.62, 0.30, 0.17)], 0.010, 0xB9C4D8)
    T(m, (-0.50, 0, 0.12), (-0.50, 0.25, 0.12), 0.050, 0.050, 0x2F7A56, 12)
    T(m, (-0.50, 0.25, 0.12), (-0.50, 0.32, 0.12), 0.045, 0.038, CREME, 12)
    T(m, (-0.36, 0.014, 0.33), (-0.10, 0.014, 0.42), 0.014, 0.014, 0xC8CCD8, 7)
    S(m, (-0.38, 0.016, 0.322), (0.034, 0.013, 0.034), 0xC8CCD8, 8, 4)
    return m


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    for nom, faire in (("quai_z_composteur", composteur), ("quai_z_caisse", caisse)):
        print(nom, exporter(faire(), nom, args[0] if args else "modeles"), "triangles")
