"""Les cartons d'invitation que le roi range dans son livre : un par hôte, et chacun a son écriture.

    python3 outils/logis/cartons.py dossier_des_polices .                  # interface/cartons/*.png
    python3 outils/logis/cartons.py dossier_des_polices --planche x.jpg

Les mots viennent de `donnees/logis.json` (rubrique « carton » des soirées, outils/gens/soirees). Quinze centimètres sur dix.
"""
import json
import math
import os
import random
import sys

import skia

from dessins import tracer
from feuille import (ACIER, AZUR, BRUN, CREME, DOSSIER, ENCRE, NOIR, OR, ROUGE, SANGUINE, SAPIN, VIOLET, cercle, pattes, pigeon, polygone, trace)

L, H, POINTS = 15.0, 9.6, 36
CARTONS = {}


def carton(f):
    CARTONS[f.__name__] = f
    return f


def _fond(f, c, rond=0.35, bord=None, trait=1.0):
    f.rect(0.12, 0.12, L - 0.24, H - 0.24, c, rond=rond)
    if bord is not None:
        f.cadre(0.12, 0.12, L - 0.24, H - 0.24, bord, trait, rond)


def _coupe(f, rond=0.35):
    p = skia.Path()
    p.addRoundRect(skia.Rect.MakeXYWH(0.12, 0.12, L - 0.24, H - 0.24), rond, rond)
    f.c.clipPath(p, True)


@carton
def raymonde(f, mots):
    """Sur un coin de nappe. Il y a une tache, elle est d'origine."""
    f.c.save()
    _coupe(f, 0.2)
    f.rect(0, 0, L, H, 0xFBF4E4)
    for k in range(16):
        f.rect(k * 1.0, 0, 0.5, H, 0xC8483E, 105)
        f.rect(0, k * 1.0, L, 0.5, 0xC8483E, 105)
    f.c.restore()
    f.rect(1.55, 1.35, 12.1, 7.1, NOIR, 50, 0.15)
    f.rect(1.4, 1.2, 12.1, 7.1, 0xFDF8EA, rond=0.15)
    f.lavis(cercle(11.7, 6.7, 1.35, 1.2), 0xD9A95C, 70)
    f.lavis(cercle(12.6, 5.5, 0.35), 0xD9A95C, 80)
    f.mot(mots[0], 7.4, 3.1, 1.02, "main", 0x7E2B33, serre=11.2)
    f.mot(mots[1], 7.4, 4.7, 0.92, "main", ENCRE, serre=11)
    f.mot(mots[2], 7.4, 6.2, 0.80, "main", ENCRE, serre=10.6)
    f.mot("Raymonde", 11.6, 7.9, 0.72, "main", 0x7E2B33)
    with f.ici(2.5, 9.1, 0.145):                 # la terrine, qui en est
        f.forme("M-7 0 L-8 -7 L8 -7 L7 0 Z", 0xB8604A, 1.0, ombre=0.15)
        f.forme("M-9 -7 L9 -7 L8 -9.6 L-8 -9.6 Z", 0xD98A6A, 1.0)
        f.forme(cercle(0, -10.8, 1.6, 1.2), 0xD98A6A, 0.9)


@carton
def hector(f, mots):
    """Un billet d'embarquement, avec un talon à détacher le jour du départ. Le talon est neuf."""
    _fond(f, 0xF3EAD0, 0.5, 0x23405E, 1.6)
    f.c.save()
    _coupe(f, 0.5)
    f.rect(0, 0, 11.2, 2.2, 0x23405E)
    f.rect(11.2, 0, 4, 2.2, 0xC8483E)
    f.c.restore()
    f.encre(polygone([(11.2, 0.4), (11.2, 9.2)], False), 1.0, 0x23405E, pointille=(0.24, 0.2))
    f.mot("LA BELLE LIGÉRIENNE", 5.7, 1.55, 1.05, "titre", 0xF6EFE0, serre=9.6)
    f.mot("ALLER", 13.0, 1.6, 1.15, "affiche", 0xF6EFE0)
    f.mot(mots[0], 5.7, 3.9, 0.86, "main", 0x23405E, serre=9.8)
    f.mot(mots[1], 5.7, 5.3, 0.80, "main", 0x23405E, serre=9.8)
    f.mot(mots[2], 5.7, 6.7, 0.74, "main", 0x23405E, serre=9.8)
    for k, (a, b) in enumerate((("Classe", "debout"), ("Vent", "assis"), ("Retour", "oui"))):
        f.mot(a, 11.6, 3.15 + 1.5 * k, 0.52, "livre", BRUN, centre=0.0)
        f.mot(b, 14.4, 3.95 + 1.5 * k, 0.72, "main", 0x23405E, centre=1.0)
    with f.ici(3.0, 8.85, 0.13):                 # l'ancre
        f.encre("M0 -10 L0 0 M-3 -7.6 L3 -7.6 M-6 -4 C-5 1 5 1 6 -4", 1.6, 0x23405E)
        f.encre(cercle(0, -11.2, 1.3), 1.4, 0x23405E)
    f.encre("M4.4 8.5 Q5 8.2 5.6 8.5 Q6.2 8.8 6.8 8.5 Q7.4 8.2 8 8.5 Q8.6 8.8 9.2 8.5", 1.0, 0x23405E)
    with f.ici(12.9, 8.2, 1.0, -12):             # le tampon, un peu trop fier
        f.cadre(-1.5, -0.7, 3.0, 1.1, 0xC8483E, 1.0, 0.1)
        f.mot("EMBARQUÉ", 0, 0.12, 0.62, "affiche", 0xC8483E)


@carton
def lucien(f, mots):
    """Un pli non affranchi. Le facteur a marché dessus. Le facteur, c'est Maurice."""
    _fond(f, 0xE9D9B4, 0.15, 0x8A6A3C, 0.8)
    f.encre("M0.3 0.3 L7.5 4.6 L14.7 0.3", 0.9, 0x8A6A3C, 60)
    f.mot(mots[0], 5.7, 3.7, 0.80, "main", SANGUINE, serre=9.6)
    f.mot(mots[1], 7.5, 5.7, 0.78, "main", ENCRE, serre=13.2)
    f.mot(mots[2], 7.5, 7.3, 0.92, "main", ENCRE)
    f.c.save()                                   # le timbre : un pigeon, de profil, comme un souverain
    f.c.translate(12.7, 2.35)
    f.c.rotate(4)
    f.rect(-1.35, -1.6, 2.7, 3.2, 0xF8F3E4)
    f.rect(-1.12, -1.37, 2.24, 2.74, 0x7E9AB4)
    with f.ici(0.05, 0.85, 0.17):
        pigeon(f, 0xD9DEE4, casquette=True)
    f.mot("40 CROUS", 0, 1.26, 0.36, "affiche", 0xF8F3E4)
    f.c.restore()
    f.encre(cercle(10.4, 2.0, 1.15), 0.9, 0x5A4A6A, 150)
    f.mot("PAR LE", 10.4, 1.9, 0.42, "affiche", 0x5A4A6A, a=170)
    f.mot("TOIT", 10.4, 2.5, 0.52, "affiche", 0x5A4A6A, a=170)
    for k in range(3):
        f.encre(f"M11.6 {1.6 + 0.35 * k} Q12.2 {1.45 + 0.35 * k} 12.8 {1.6 + 0.35 * k} Q13.4 {1.75 + 0.35 * k} 14.2 {1.6 + 0.35 * k}", 0.7, 0x5A4A6A, 120)
    pattes(f, 1.2, 8.6, -5, 0.85, 13, 0x6A5A4A, 170, 0.42)


@carton
def doublure(f, mots):
    """Un carton cousu en son milieu. Chacune a signé son côté."""
    f.c.save()
    _coupe(f, 0.3)
    f.rect(0, 0, 7.5, H, 0xE4D6EE)
    f.rect(7.5, 0, 7.5, H, 0xD9EBD2)
    f.c.restore()
    f.encre(polygone([(7.5, 0.3), (7.5, 9.3)], False), 1.2, 0xC8483E, pointille=(0.36, 0.22))
    f.rect(1.0, 2.0, 13.0, 4.7, 0xFDFAF0, 235, 0.2)
    f.cadre(1.0, 2.0, 13.0, 4.7, ENCRE, 0.6, 0.2)
    f.mot(mots[0], 7.5, 3.5, 0.98, "titre", ENCRE, serre=12.2)
    f.mot(mots[1], 7.5, 4.85, 0.90, "livre", ENCRE, serre=12)
    f.mot(mots[2], 7.5, 6.1, 0.78, "livre", ENCRE, serre=12)
    f.mot("Ginette", 3.9, 8.3, 1.05, "main", VIOLET)
    f.mot("Paulette", 11.0, 8.3, 1.05, "main", 0x3E6A46)
    for x, c in ((1.1, VIOLET), (13.9, SAPIN)):
        f.forme(cercle(x, 1.1, 0.52), c, 0.8)
        for a, b in ((-0.15, -0.15), (0.15, -0.15), (-0.15, 0.15), (0.15, 0.15)):
            f.point(x + a, 1.1 + b, 0.07, 0xFFFFFF)
    f.encre("M7.5 9.2 C8.4 9.6 9 8.9 9.8 9.1", 1.0, 0xC8483E)
    f.encre("M9.7 9.1 L11.2 8.95", 1.2, 0x8A8A92)


@carton
def violette(f, mots):
    """Bordé de noir, avec une larme. À l'odeur, c'est du sucre."""
    _fond(f, 0x3A2A4E, 0.2, 0x1E1628, 1.6)
    f.cadre(0.55, 0.55, L - 1.1, H - 1.1, 0xC9A24A, 0.8, 0.15)
    f.mot(mots[0], 7.5, 3.5, 1.9, "soupir", 0xF2E3F6, serre=9.8)
    f.mot(mots[1], 7.5, 5.2, 1.15, "soupir", 0xD8C0E0, serre=12.6)
    f.mot(mots[2], 7.5, 7.0, 0.66, "livre", 0xD8C0E0, serre=12.8)
    f.forme("M13.3 2.1 C12.7 3.0 12.6 3.5 13.3 3.6 C14.0 3.5 13.9 3.0 13.3 2.1 Z", 0x9CC4CE, 0.8)
    with f.ici(1.6, 2.4, 0.15):                  # la rose noire
        f.forme(cercle(0, -4, 4.4), 0x241A30, 1.0)
        f.encre("M0 -4 C1.6 -5.6 2.6 -3 0.6 -2 C-2 -1.4 -3 -4.6 -1 -6.4 C1.4 -8 4 -5.6 3.4 -3", 1.0, 0x8A6A9A)
        f.encre("M0 0.4 C0.6 4 -0.6 7 0 10 M0 5 C2 3 4 3.4 4.6 4.4", 1.2, 0x4A6A4A)
    f.lavis(cercle(12.8, 8.35, 0.32, 0.26), 0xE0A050, 220)          # une miette, dorée
    f.lavis(cercle(12.2, 8.6, 0.16, 0.13), 0xE0A050, 220)


@carton
def achille(f, mots):
    """Une convocation en trois exemplaires. Les deux autres sont pour lui."""
    _fond(f, 0xF7F2E2, 0.08, 0x8A8A7A, 0.7)
    for k in range(9):
        f.encre(polygone([(0.6, 2.4 + 0.8 * k), (14.4, 2.4 + 0.8 * k)], False), 0.3, 0x8FB0C0, 90)
    f.encre(polygone([(2.0, 0.3), (2.0, 9.3)], False), 0.6, 0xD98A8A, 150)
    f.mot(mots[0].upper(), 7.9, 2.0, 1.15, "machine", ENCRE, serre=11)
    f.mot("Objet : vous.", 2.5, 3.5, 0.62, "machine", ENCRE, centre=0.0)
    m = mots[1].index(" ", len(mots[1]) // 2)
    f.mot(mots[1][:m], 2.5, 4.4, 0.62, "machine", ENCRE, centre=0.0, serre=11.9)
    f.mot(mots[1][m + 1:], 2.5, 5.2, 0.62, "machine", ENCRE, centre=0.0, serre=11.9)
    f.mot(mots[2], 2.5, 6.4, 0.62, "machine", ENCRE, centre=0.0, serre=11.9)
    f.mot("Pr A. Parchemin", 13.9, 8.6, 0.86, "main", 0x2A3E66, centre=1.0)
    with f.ici(5.0, 8.0, 1.0, -9):
        f.cadre(-2.3, -0.95, 4.6, 1.5, SANGUINE, 1.4, 0.12)
        f.mot("À VÉRIFIER", 0, 0.16, 0.98, "affiche", SANGUINE)
    for y in (1.2, 4.8, 8.4):
        f.lavis(cercle(1.0, y, 0.28), 0x5E564A)


@carton
def barnabe(f, mots):
    """Un billet de concert, aux coins mordus. On y entend déjà quelque chose."""
    p = trace("M0.9 0.12 L14.1 0.12 C14.1 0.6 14.4 0.9 14.88 0.9 L14.88 8.7 C14.4 8.7 14.1 9 14.1 9.48 L0.9 9.48 C0.9 9 0.6 8.7 0.12 8.7 L0.12 0.9 C0.6 0.9 0.9 0.6 0.9 0.12 Z")
    f.lavis(p, 0xF2B544)
    f.encre(p, 1.2, 0x7A2430)
    f.cadre(0.75, 0.75, L - 1.5, H - 1.5, 0x7A2430, 0.7, 0.1)
    f.mot(mots[0], 7.5, 3.1, 2.2, "cinema", 0x7A2430, serre=11)
    for k in range(5):
        y = 4.0 + 0.24 * k
        f.encre(f"M1.1 {y} C5 {y - 0.4} 10 {y + 0.4} 13.9 {y}", 0.35, 0x7A2430)
    r = random.Random(3)
    for k in range(11):
        x, y = 1.8 + 1.1 * k, 4.2 + 0.7 * r.random()
        f.lavis(cercle(x, y, 0.20, 0.15, -20), 0x7A2430)
        f.encre(polygone([(x + 0.17, y), (x + 0.17, y - 0.85)], False), 0.6, 0x7A2430)
    f.mot(mots[1], 7.5, 6.5, 0.80, "rond", 0x4A1420, serre=12.6)
    f.mot(mots[2], 7.5, 7.8, 0.66, "livre", 0x7A2430, serre=12)
    f.mot("Rang 1", 1.3, 8.6, 0.56, "affiche", 0x7A2430, centre=0.0)
    f.mot("Oreille gauche", 13.7, 8.6, 0.56, "affiche", 0x7A2430, centre=1.0)


@carton
def dede(f, mots):
    """La fiche du paladin, vide depuis deux mille neuf. Il reste du fromage sur le coin."""
    _fond(f, 0x24324A, 0.25, 0x101A2A, 1.4)
    f.cadre(0.5, 0.5, L - 1.0, H - 1.0, 0xE3B23C, 0.8, 0.1)
    f.mot(mots[0].upper(), 5.6, 2.2, 1.0, "pixels", 0xF6E3A8, serre=8.8)
    f.mot(mots[1], 5.6, 3.9, 0.66, "rond", 0xE6EEF6, serre=8.9)
    f.mot(mots[2], 5.6, 5.1, 0.66, "rond", 0xE6EEF6, serre=8.9)
    for k, (a, v) in enumerate((("COURAGE", 16), ("RUSE", 4), ("NEZ", 18))):
        y = 6.6 + 0.78 * k
        f.mot(a, 1.2, y, 0.60, "pixels", 0x9CC4CE, centre=0.0)
        for i in range(20):
            f.rect(4.4 + 0.29 * i, y - 0.40, 0.21, 0.40, 0xE3B23C if i < v else 0x3E4E6A)
    with f.ici(12.3, 4.7, 0.255):                # le dé à vingt faces, tombé sur le bon
        hexa = [(9 * math.sin(k * math.pi / 3), -9 * math.cos(k * math.pi / 3)) for k in range(6)]
        f.forme(polygone(hexa), 0x3F6FA8, 1.4)
        tri = [(0, -5.4), (5.0, 3.0), (-5.0, 3.0)]
        f.forme(polygone(tri), 0x5E92CE, 1.0)
        for a, b in ((0, 0), (0, 1), (0, 5), (1, 1), (1, 2), (1, 3), (2, 3), (2, 4), (2, 5)):
            f.encre(polygone([tri[a], hexa[b]], False), 0.9)
        f.mot("20", 0, 1.9, 5.0, "affiche", 0xFFFFFF)
    f.mot("PALADIN", 12.3, 8.5, 0.72, "pixels", 0xF6E3A8)


def principal(arguments):
    DOSSIER[0] = arguments[0]
    projet = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
    logis = json.load(open(os.path.join(projet, "donnees", "logis.json"), encoding="utf8"))["logis"]
    images = {nom: tracer(lambda f, nom=nom: CARTONS[nom](f, logis[nom]["carton"]), L, H, POINTS) for nom in logis}
    if arguments[1] == "--planche":
        l, h = next(iter(images.values())).width(), next(iter(images.values())).height()
        s = skia.Surface(2 * (l + 12), 4 * (h + 12))
        s.getCanvas().clear(skia.Color(140, 132, 118))
        for k, i in enumerate(images.values()):
            s.getCanvas().drawImage(i, k % 2 * (l + 12) + 6, k // 2 * (h + 12) + 6)
        s.makeImageSnapshot().save(arguments[2], skia.kJPEG)
        return
    dossier = os.path.join(arguments[1], "interface", "cartons")
    os.makedirs(dossier, exist_ok=True)
    for nom, i in images.items():
        i.save(os.path.join(dossier, nom + ".png"), skia.kPNG)
        print(nom, i.width(), "x", i.height(), os.path.getsize(os.path.join(dossier, nom + ".png")) // 1024, "Ko")


if __name__ == "__main__":
    principal(sys.argv[1:])
