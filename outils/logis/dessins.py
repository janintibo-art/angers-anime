"""Ce qu'on lit et regarde aux murs des logis : la carte d'Hector, les poèmes de Violette, le tableau noir d'Achille…

    python3 outils/logis/dessins.py dossier_des_polices .                  # salles/dessins_*.png et salles/dessins.json
    python3 outils/logis/dessins.py dossier_des_polices --planche x.jpg [salle…]

Les modèles des logis (outils/blender/logis.py, logis_ville.py) réservent la place de chaque dessin : `s.dessin(nom, …)`.
Ici, `@dessin(salle, nom, largeur, hauteur, points)` le trace, en centimètres, y vers le bas ; `points` : pixels par centimètre.
Une image par salle, assez petite pour un téléphone. Dépendances : pip install skia-python pillow numpy
"""
import json
import math
import os
import random
import sys

import skia

from feuille import (ACIER, AZUR, BRUN, CHAIR, CRAIE, CREME, DOSSIER, ENCRE, GRIS, NOIR, OCRE, OR, PARCHEMIN, ROSE, ROUGE, SANGUINE, SAPIN,
                     VERT, VIOLET, Feuille, cercle, pattes, pigeon, polygone, spirale, trace)

DESSINS = {}
LOIRE, SABLE = 0x9CC4CE, 0xE6CF98
LAITON = 0x5A3A16


def dessin(salle, nom, l, h, points):
    def garder(f):
        DESSINS.setdefault(salle, {})[nom] = (f, l, h, points)
        return f
    return garder


# --- Raymonde ------------------------------------------------------------------------------------------------------

@dessin("chez_raymonde", "canevas", 70, 50, 6.0)
def canevas(f):
    """Un proverbe au point de croix, brodé un soir où quelqu'un parlait trop."""
    f.rect(0, 0, 70, 50, 0xF4EAD2)
    for x in range(0, 70, 1):
        f.encre(polygone([(x, 0), (x, 50)], False), 0.12, 0xB8A27A, 60)
    for y in range(0, 50, 1):
        f.encre(polygone([(0, y), (70, y)], False), 0.12, 0xB8A27A, 60)

    def points(mots, x0, y0, pas, c):
        import numpy as np
        l, h = 170, 14
        s = skia.Surface(l, h)
        s.getCanvas().clear(0xFFFFFFFF)
        g = Feuille(s.getCanvas(), l, h)
        larg = g.mot(mots, 1, 11, 13.5, "pixels", 0, centre=0.0)
        t = s.toarray()[:, :, 0] < 140
        for y, x in np.argwhere(t):
            a, b = x0 - larg * pas / 2 + x * pas, y0 + y * pas
            f.encre(polygone([(a, b), (a + pas * 0.8, b + pas * 0.8)], False), 0.85, c)
            f.encre(polygone([(a + pas * 0.8, b), (a, b + pas * 0.8)], False), 0.85, c)
    points("MANGE D'ABORD.", 35, 7.5, 0.62, 0xB02E3C)
    points("On verra après.", 35, 20.5, 0.50, 0x35567C)
    for k in range(24):                          # la frise, tout autour : des cœurs et des boudins
        for y in (2.2, 47.8):
            c = (0xC8483E, 0x4A7A52)[k % 2]
            x = 2.6 + k * 2.82
            f.encre(polygone([(x - 0.7, y - 0.7), (x + 0.7, y + 0.7)], False), 1.0, c)
            f.encre(polygone([(x + 0.7, y - 0.7), (x - 0.7, y + 0.7)], False), 1.0, c)
    for k in range(5):                           # cinq canes, dont une qui regarde ailleurs
        with f.ici(13 + 11 * k, 43.5, 1.15, miroir=k == 3):
            f.forme("M-4 -3.4 C-3 -1 2.4 -0.6 2.6 -3.4 C2.8 -5 3 -6 3.4 -6.6 C2.8 -8.2 0.8 -8 0.8 -6.2 C0.8 -5 -0.6 -4.4 -4 -3.4 Z", 0xFBF6EA, 0.8)
            f.forme("M3.3 -7 L4.9 -6.6 L3.3 -6.1 Z", 0xE09A34, 0.6)
            f.point(2.2, -6.9, 0.22)
            f.encre("M-1 -1.4 L-1 0 M0.8 -1.4 L0.8 0", 0.8, 0xE09A34)


# --- Hector --------------------------------------------------------------------------------------------------------

@dessin("chez_hector", "nathalie", 59, 10.4, 7.0)
def nathalie(f):
    f.mot("NATHALIE", 29.5, 8.0, 7.6, "titre", LAITON, espace=0.14, serre=56)


@dessin("chez_hector", "belle", 34, 17, 7.0)
def belle(f):
    f.rect(0.6, 1.0, 32.8, 15.0, 0xF6EFE0, rond=7.0)
    f.cadre(1.4, 1.8, 31.2, 13.4, 0x23405E, 1.2, 6.4)
    f.mot("La Belle", 17, 7.6, 6.2, "bateau", 0x23405E)
    f.mot("Ligérienne", 17, 13.2, 6.0, "bateau", 0xC8483E, serre=28)


def _bateau(f, c=0x8A5B3A):
    """Une toue cabanée de poche, le nez à gauche, à flot en (0, 0)."""
    f.forme("M-8 -2.6 C-6 0 -4 0.8 0 0.8 L6.4 0.8 C7.4 0 7.8 -1.2 7.9 -2 Z", c, 0.9, ombre=0.2)
    f.forme("M-1.6 -2.4 L-1.6 -5.6 L5.4 -5.6 L5.4 -2.1 Z", 0xE9D5A6, 0.8)
    f.forme("M-2.4 -5.5 L-1.8 -6.6 L5.8 -6.6 L6.2 -5.5 Z", 0x4F6E82, 0.8)
    f.encre("M3.8 -6.6 L3.8 -9 M-4.4 -2 L-4.4 -13", 1.0)
    f.forme("M-4.4 -13 L0.2 -11.6 L-4.4 -10.2 Z", ROUGE, 0.7)
    f.forme(cercle(1.0, -4.0, 0.75), 0xBFE2EC, 0.6)
    f.encre("M3.8 -9.4 C4.6 -10.4 3.4 -11 4.4 -12.2", 0.6, a=150)


@dessin("chez_hector", "carte", 186, 102, 5.2)
def carte(f):
    """La Loire, relevée par le capitaine jusqu'où il est allé. Il n'est pas allé loin."""
    f.papier(0xECD9A8, 11, 9, 0.06, (("v", 62), ("v", 124), ("h", 51)))
    rive = [(186, 47), (170, 50), (152, 44), (134, 50), (118, 58), (100, 54), (84, 48), (68, 53), (54, 62), (40, 60), (30, 57)]

    def bord(d, k):
        p = skia.Path()
        p.moveTo(rive[0][0], rive[0][1] + d)
        for i in range(1, len(rive)):
            (x0, y0), (x1, y1) = rive[i - 1], rive[i]
            e = d * (1 + 0.25 * math.sin(i * 1.7 + k))
            p.cubicTo((x0 + x1) / 2, y0 + e, (x0 + x1) / 2, y1 + e, x1, y1 + e)
        return p
    haut, bas = bord(-7.5, 0.0), bord(7.5, 2.0)
    eau = skia.Path(haut)
    q = skia.Path()
    q.reverseAddPath(bas)
    eau.addPath(q, skia.Path.AddPathMode.kExtend_AddPathMode)
    eau.close()
    f.lavis(eau, LOIRE)
    f.c.save()
    f.c.clipPath(eau, True)
    r = random.Random(4)
    for _ in range(120):                         # les courants, à la plume
        x, y = r.random() * 160 + 28, 38 + r.random() * 34
        f.encre(f"M{x:.1f} {y:.1f} Q{x + 2:.1f} {y - 1.0:.1f} {x + 4:.1f} {y:.1f}", 0.55, 0x2F6684, 130)
    f.c.restore()
    f.encre(haut, 1.5)
    f.encre(bas, 1.5)
    for x, y, a, b in ((148, 47, 9, 2.6), (106, 57, 8, 2.4), (76, 51, 9, 2.4), (92, 49, 4, 1.2)):      # les bancs de sable
        f.forme(cercle(x, y, a, b, -8), SABLE, 0.7)
        for k in range(5):
            f.point(x - a * 0.5 + k * a * 0.24, y + (k % 2 - 0.5) * b * 0.5, 0.22, BRUN)
    # Le bord du monde.
    f.encre("M27 28 C24 36 30 44 26 52 C23 60 30 70 26 78", 1.6, SANGUINE, pointille=(2.4, 1.6))
    f.mot("ICI, LE PAPIER S'ARRÊTE", 22, 56, 3.6, "titre", SANGUINE, angle=-90)
    f.mot("La mer", 13, 20, 6.0, "main", 0x2F6684)
    f.mot("(on m'a dit)", 13, 25, 3.4, "main", 0x2F6684)
    for k in range(4):
        x, y = 7 + k * 3, 30 + k % 2
        f.encre(f"M{x} {y} Q{x + 1.4} {y - 1.6} {x + 2.8} {y}", 0.8, 0x2F6684)
    # Les lieux.
    for nom, x, y, tx, ty, c in (("Les Ponts-de-Cé", 160, 41, 160, 30, 0.5), ("Bouchemaine", 116, 49, 116, 38, 0.5), ("Savennières", 92, 45, 92, 34, 0.5), ("Béhuard", 76, 51, 76, 70, 0.5),
                                ("Rochefort", 60, 68, 63, 78, 0.5), ("Chalonnes", 38, 53, 40, 45, 0.5)):
        f.forme(polygone([(x - 2, y), (x - 2, y - 2.4), (x, y - 4.2), (x + 2, y - 2.4), (x + 2, y)]), 0xF6E9C8, 0.7)
        f.encre(f"M{x} {y - 4.2} L{x} {y - 6.6}", 0.7)
        f.mot(nom, tx, ty - (0 if ty > y else 1.4), 4.6, "titre", ENCRE, centre=c)
    f.mot("(la grande ville, au nord, je n'y monte pas)", 118, 22, 3.0, "main", BRUN)
    with f.ici(166, 50, 0.95):
        _bateau(f)
    f.mot("NOUS", 166, 60.5, 4.4, "titre", SANGUINE)
    f.encre("M160 63 C150 74 132 70 126 63", 1.2, SANGUINE, pointille=(2.0, 1.4))
    f.mot("demain", 143, 75.4, 4.4, "main", SANGUINE)
    # La boulangerie, dessinée avec amour. Le monstre, avec moins de renseignements.
    with f.ici(62, 24, 1.05):
        f.forme("M-9 0 L-9 -8 L9 -8 L9 0 Z", 0xF2C98C, 0.9, ombre=0.12)
        f.forme("M-10.4 -7.8 L-8 -13 L8 -13 L10.4 -7.8 Z", 0xB8604A, 0.9)
        f.forme("M-2 0 L-2 -5.4 L2 -5.4 L2 0 Z", 0x6A4026, 0.7)
        for k in (-6, 5.6):
            f.forme(cercle(k, -3.6, 2.4, 1.3), 0xE0A050, 0.6)
            f.encre(f"M{k - 1.2} -4.4 L{k - 0.6} -3 M{k + 0.2} -4.6 L{k + 0.8} -3.2", 0.5)
        f.encre("M4 -13 C5 -15 3 -16 4.4 -18 M6 -13 C7.2 -15.4 5 -16.4 6.6 -19", 0.7, a=150)
    f.mot("Boulangerie", 62, 29.4, 4.6, "main", ROUGE)
    f.mot("(essentiel)", 62, 33, 3.0, "main", ROUGE)
    f.encre("M66 31 C72 34 73 38 72 42", 0.9, ROUGE, pointille=(1.4, 1.0))
    with f.ici(96, 86, 1.1):
        f.c.save()
        f.c.clipRect(skia.Rect.MakeLTRB(-40, -40, 40, 4.2))
        f.forme("M-24 4 C-22 -6 -14 -8 -11 0 C-9 5 -5 5 -3 0 C0 -9 8 -9 10 0 C11 4 13 4 14 0 C15 -6 17 -10 22 -10 C27 -10 29 -6 27 -3 L22 -3 C20 -3 20 0 19 4 Z", 0x7E9A8E, 1.0, ombre=0.14)
        f.c.restore()
        f.encre("M-26 4 Q-23 2.6 -20 4 Q-17 5.4 -14 4 Q-11 2.6 -8 4 Q-5 5.4 -2 4 Q1 2.6 4 4 Q7 5.4 10 4 Q13 2.6 16 4 Q19 5.4 22 4", 1.0, 0x2F6684)
        f.oeil(23, -7, 1.6, (0.4, 0.3))
        f.encre("M27 -4.4 C30 -4 31 -2 33 -3 M26.4 -3.4 C29 -2 30 0 32 0", 0.7)
        for k in range(3):
            f.forme(polygone([(-17 + k * 1.6, -5.6), (-16.2 + k * 1.6, -8), (-15.2 + k * 1.6, -5.4)]), 0xC8605A, 0.5)
    f.mot("Le Monstre", 96, 95.4, 5.0, "titre", ENCRE)
    f.mot("(taille non vérifiée : je suis parti)", 96, 99.4, 3.0, "main", ENCRE)
    # La rose des vents : deux nords, dont un rayé.
    with f.ici(161, 82, 1.0):
        for k in range(8):
            with f.ici(0, 0, 1.0, k * 45):
                f.forme(polygone([(0, -13 if k % 2 == 0 else -8), (1.8, -2), (0, 0), (-1.8, -2)]), (0xC8483E, 0xF6E9C8)[k % 2], 0.6)
        f.forme(cercle(0, 0, 2.0), OR, 0.7)
    f.mot("N", 161, 67.4, 5.0, "titre", ENCRE)
    f.mot("N", 177.5, 84, 5.0, "titre", ENCRE, barre=SANGUINE)
    f.mot("(celui-là était faux)", 183, 97.6, 2.9, "main", SANGUINE, centre=1.0)
    # Le titre.
    f.mot("ROUTE DE LA MER", 126, 11.4, 9.4, "titre", ENCRE, espace=0.05)
    f.mot("relevée par le capitaine Hector, depuis le quai", 126, 16.4, 4.0, "main", ENCRE)
    f.mot("Vent :", 20, 92, 3.8, "main", ENCRE)
    for k, m in enumerate(("pour", "contre", "assis")):
        f.mot(m, 32 + 12 * k, 92, 3.8, "main", ENCRE)
    f.encre(cercle(56, 90.8, 6.0, 2.8, -4), 0.9, SANGUINE)
    f.encre(cercle(121, 25.5, 5, 3.4, 10), 0.7, 0x8A5A2C, 70)


@dessin("chez_hector", "journal", 41, 29, 9.0)
def journal(f):
    """Le journal de bord : la preuve, jour après jour, que rien n'est arrivé."""
    gauche = ("Lundi. Vent d'ouest. Pas parti.", "Mardi. Pas de vent. Pas parti.", "Mercredi. Vent parfait.", "Trop beau pour être honnête.", "Pas parti.", "Jeudi. Raymonde a porté du pâté.",
              "Vendredi. Reste du pâté.")
    droite = ("Samedi. GRAND DÉPART.", "Dimanche. Reporté. (Bottes", "mouillées. Émotion.)", "", "Lundi. Vent d'ouest.", "Voir plus", "haut.")
    f.lignes(gauche, 1.4, 4.4, 1.75, 1.75, nom="main", c=0x2A3E66, centre=0.0, serre=17.6)
    f.lignes(droite, 22.4, 4.4, 1.75, 1.75, nom="main", c=0x2A3E66, centre=0.0, serre=17.4)
    with f.ici(34.6, 26.6, 0.58):
        _bateau(f)
    f.encre("M23 27.4 Q26 26.6 29 27.4 Q32 28.2 35 27.4 Q38 26.6 40 27.4", 0.6, 0x2A3E66)
    f.encre(cercle(8, 23.6, 3.6, 3.4), 1.6, 0x8A5A2C, 70)


@dessin("chez_hector", "oie", 44, 55, 6.4)
def oie(f):
    f.rect(0, 0, 44, 55, 0xBFD6D8)
    f.rect(0, 40, 44, 15, 0x86AEB8)
    for k in range(7):
        f.encre(f"M{2 + k * 6.4} {43 + k % 3 * 2.2} Q{4 + k * 6.4} {41.8 + k % 3 * 2.2} {6 + k * 6.4} {43 + k % 3 * 2.2}", 0.7, 0x2F6684, 160)
    f.forme("M4 48 C6 34 16 31 24 34 C25 26 21 20 23 14 C24 9 32 8 33.5 14 C35 20 30 24 31.5 33 C33 44 26 50 17 50 C11 50 7 50 4 48 Z", 0xEFE8D8, 1.2, ombre=0.10)
    f.encre("M9 44 C14 38 21 38 25 42 M11 47 C16 42 21 42 24.6 45", 0.8, a=170)
    f.forme("M32.6 13 L40.4 15.6 L32.8 17.4 Z", 0xE58A34, 0.9)
    f.encre("M33 15.4 L38.6 15.7", 0.5)
    f.oeil(29.6, 13.6, 1.5, (0.5, 0.0), 0.35, 0xF6E9C8)
    f.forme("M21.6 11.6 C21 5.4 33 3.6 34.4 10 Z", 0xF6F2E6, 1.0)
    f.forme("M21.4 11.8 C25 9.6 31 8.8 34.6 10 L34.9 12 C31 10.8 25.4 11.6 21.7 13.6 Z", 0x23405E, 1.0)
    f.lys(28.4, 7.6, 3.6)
    f.forme(cercle(22.4, 40.4, 2.2), OR, 0.7)
    f.forme("M20.8 36.6 L24 36.6 L22.4 39.4 Z", ROUGE, 0.6)
    f.forme("M5 49.6 L39 49.6 L36.6 52 L39 54.4 L5 54.4 L7.4 52 Z", 0xF6E9C8, 0.9)
    f.mot("ELLE Y VA, ELLE", 22, 53.4, 3.5, "titre", ENCRE, serre=28)


def _affiche_depart(f, quand, raye=None):
    f.papier(0xF0E3BE, 21, 4, 0.08)
    f.cadre(2, 2, 46, 60, 0x23405E, 2.0)
    f.cadre(3.4, 3.4, 43.2, 57.2, 0x23405E, 0.7)
    f.mot("La Belle Ligérienne", 25, 11.6, 6.0, "bateau", 0xC8483E, serre=40)
    with f.ici(25, 27.6, 1.02):
        _bateau(f)
    f.encre("M6 29.4 Q9 28.2 12 29.4 Q15 30.6 18 29.4 Q21 28.2 24 29.4 Q27 30.6 30 29.4 Q33 28.2 36 29.4 Q39 30.6 42 29.4", 0.9, 0x2F6684)
    f.mot(quand[0], 25, 42.4, 10.0, "affiche", 0x23405E, serre=40)
    f.mot(quand[1], 25, 54.4, 13.0, "affiche", 0xC8483E, serre=41, angle=quand[2])


@dessin("chez_hector", "depart", 50, 64, 6.0)
def depart(f):
    """L'affiche du départ. On voit qu'elle a déjà servi : dessous, il y en a d'autres."""
    _affiche_depart(f, ("PART", "DEMAIN", 0.0))
    f.mot("(sauf temps)", 25, 59.4, 3.0, "main", BRUN)


@dessin("chez_hector", "depart_hier", 50, 64, 6.0)
def depart_hier(f):
    _affiche_depart(f, ("EST PARTI", "HIER", -3.0))
    f.mot("(et revenu !)", 25, 59.4, 3.0, "main", SANGUINE)


# --- Lucien --------------------------------------------------------------------------------------------------------

RUES = ("Rue Toussaint", "Rue des Lices", "Rue Baudrière", "Rue Plantagenêt", "Rue Bressigny", "Rue Saint-Laud", "Rue du Mail", "Boulevard Ayrault", "Place Sainte-Croix", "Boulevard Foch",
        "Quai Ligny", "Quai Gambetta", "Place Mendès-France", "Rue Lenepveu", "Rue Beaurepaire", "Rue des Cordeliers", "Rue Saint-Aubin", "Rue Voltaire", "Rue d'Alsace", "Rue de la Roë",
        "Rue des Poëliers", "Rue Boisnet", "Rue Parcheminerie", "Rue de l'Espine", "Rue du Musée", "Place Freppel", "Rue Saint-Évroult", "Rue des Filles-Dieu", "Rue de la Harpe", "Rue Lionnaise",
        "Place de la Laiterie", "Rue Vauvert", "Boulevard Daviers", "Boulevard Carnot", "Rue Hanneloup", "Rue Paul-Bert", "Rue du Cornet", "Rue Saint-Julien", "Montée Saint-Maurice", "Place du Ralliement")


def _rues(bande):
    """Quarante casiers, quarante rues, dans l'ordre de la tournée : huit bandes de cinq étiquettes, de bas en haut."""
    def f(f):
        for k in range(5):
            f.mot(RUES[bande * 5 + k], 34.0 * k + 17.0, 3.75, 4.1, "grave", 0x3E2508, serre=31.5)
    return f


for _k in range(8):
    dessin("chez_lucien", "rues_%d" % _k, 170, 5.0, 5.9)(_rues(_k))


def _photo(f, x, y, l, h, angle, fond=0xC9BFA8):
    """Une photo punaisée ; rend le contexte pour dessiner dedans, l'origine au milieu du bas de l'image."""
    with f.ici(x, y, 1.0, angle):
        f.rect(-l / 2 + 0.5, -h / 2 + 0.6, l, h, NOIR, 60)
        f.rect(-l / 2, -h / 2, l, h, 0xFBF7EC)
        f.rect(-l / 2 + 0.9, -h / 2 + 0.9, l - 1.8, h - 4.0, fond)
    return f.ici(x, y, 1.0, angle)


@dessin("chez_lucien", "complot", 102, 86, 8.2)
def complot(f):
    """Toutes les preuves mènent à la même personne. Il cherche encore."""
    f.rect(0, 0, 102, 86, 0xC79A62)
    r = random.Random(8)
    for _ in range(900):
        f.point(r.random() * 102, r.random() * 86, 0.12 + 0.2 * r.random(), (0xA87A44, 0xDDB47E)[r.random() < 0.5])
    # Le plan du quartier, au milieu.
    f.rect(34, 27, 34, 28, 0xF1E8CF)
    f.c.save()
    f.c.clipRect(skia.Rect.MakeXYWH(34, 27, 34, 28))
    for a, b in (((34, 40), (68, 34)), ((44, 27), (48, 55)), ((58, 27), (56, 55)), ((34, 50), (68, 47)), ((38, 27), (36, 55))):
        f.encre(polygone([a, b], False), 4.6, 0xFFFFFF)
    f.encre(polygone([(34, 31), (68, 27.6)], False), 7, LOIRE)
    f.c.restore()
    f.cadre(34, 27, 34, 28, ENCRE, 0.5)
    f.encre(cercle(52, 44, 3.6), 1.4, SANGUINE)
    f.mot("ICI", 52, 45.2, 3.2, "main", SANGUINE)
    # Les pièces à conviction.
    with _photo(f, 16, 17, 23, 22, -4, 0xBCD0D8):
        f.rect(-10.6, 1.4, 21.2, 5.6, 0xD8C7A0)
        f.forme("M-6.4 1.4 C-7 -5 6 -5.6 6.6 1.4 Z", 0x8A4E22, 0.9, ombre=0.14)
        f.encre("M-3.4 -2.6 L-1.6 0.4 M0 -3.4 L1.6 0 M3.2 -2.6 L4.4 0.4", 0.7)
        f.mot("n° 1 : LE PAIN", 0, 10.0, 2.3, "main", ENCRE)
    with _photo(f, 52, 13, 21, 20, 2, 0xD9CFB8):
        f.forme("M-6 -8 L6 -8 L6 4.6 L-6 4.6 Z", 0x7FA0B4, 0.8)
        f.encre("M0 -8 L0 4.6 M-6 -2 L6 -2", 0.7)
        f.forme("M-7.4 4.4 L7.4 4.4 L7.4 6 L-7.4 6 Z", 0xF6E9C8, 0.7)
        f.mot("n° 2 : LA FENÊTRE", 0, 9.0, 2.0, "main", ENCRE)
    with _photo(f, 86, 17, 22, 22, 5, 0xE6D3C4):
        f.encre("M0 6.4 C0.6 2 -0.6 0 0 -3", 1.0, 0x4A7A52)
        for k in range(6):
            a = k * math.tau / 6
            f.forme(cercle(2.4 * math.cos(a), -4.6 + 2.4 * math.sin(a), 1.7), 0xE0708A, 0.6)
        f.forme(cercle(0, -4.6, 1.4), OR, 0.6)
        f.mot("n° 3 : MA FLEUR", 0, 10.0, 2.2, "main", ENCRE)
    with _photo(f, 16, 61, 22, 24, 3, 0xCFC3B0):
        f.forme("M-7 6.6 C-6 -1 6 -1 7 6.6 Z", 0x5A5148, 0.9)
        f.forme(cercle(0, -3.6, 4.0, 4.4), 0x6A6158, 0.9)
        f.forme(cercle(1.4, -8.4, 1.9), 0x5A5148, 0.8)
        f.mot("?", 0, -1.6, 6.0, "affiche", 0xF6EFDC)
        f.mot("QUI ???", 0, 11.0, 2.6, "main", SANGUINE)
    with _photo(f, 86, 62, 23, 24, -4, 0xB9CBD0):
        with f.ici(-1.2, 6.8, 0.98):
            pigeon(f, casquette=True)
        f.mot("Maurice. Sait tout.", 0, 9.6, 2.0, "main", ENCRE)
        f.mot("Refuse de parler.", 0, 11.8, 2.0, "main", ENCRE)
    # Les notes, avec une piste de farine.
    f.rect(35, 60, 32, 20, 0xF8E88C)
    f.lignes(("Farine sur le rebord.", "Farine sur la fleur.", "Farine dans le mot.", "CONCLUSION :"), 36.6, 63.8, 2.45, 1.42, nom="main", centre=0.0, c=ENCRE, serre=29)
    f.mot("un maçon ?", 51, 78.6, 3.4, "main", SANGUINE)
    f.rect(75, 37, 24, 9, 0xFBF7EC)
    f.mot("Mme Fouace ?", 87, 41.4, 2.7, "main", ENCRE, barre=SANGUINE)
    f.mot("Non. Impossible.", 87, 44.8, 2.3, "main", SANGUINE)
    f.rect(3, 36, 25, 9.4, 0xFBF7EC)
    f.mot("Six heures, tous les", 15.5, 40.0, 2.3, "main", ENCRE)
    f.mot("soirs. Même le lundi !", 15.5, 43.6, 2.3, "main", ENCRE)
    for a in ((16, 6.8), (52, 4), (86, 7), (86, 51), (16, 50)):
        f.encre(polygone([a, (52, 41)], False), 0.75, 0xB8252F, 235)
    for x, y in ((16, 6.8), (52, 4), (86, 7), (86, 51), (16, 50), (52, 41)):
        f.punaise(x, y, 0.9, (0xC8483E, 0x35567C, 0xE0B455)[int(x + y) % 3])
    pattes(f, 36, 57.6, 0, 2.6, 11, 0xFFFFFF, 190, 1.0)


@dessin("chez_lucien", "silence", 54, 24, 7.0)
def silence(f):
    f.rect(0.4, 0.4, 53.2, 23.2, 0x2B4A7A, rond=2.4)
    f.cadre(1.6, 1.6, 50.8, 20.8, 0xF6F2E6, 1.4, 1.8)
    f.mot("SILENCE", 27, 12.6, 9.6, "affiche", 0xF6F2E6, espace=0.10)
    f.mot("ils trient", 27, 19.4, 5.2, "livre", 0xF6D77A)
    for x in (3.6, 50.4):
        f.point(x, 12, 0.7, 0xC9C2B0)


# --- Les jumelles --------------------------------------------------------------------------------------------------

@dessin("chez_doublure", "devise", 140, 42, 5.2)
def devise(f):
    """Fondée à midi. L'autre moitié, quatre minutes plus tard."""
    f.lavis("M4 9 C40 3 100 3 136 9 L136 33 C100 27 40 27 4 33 Z", 0xF6EBCB)
    f.encre("M4 9 C40 3 100 3 136 9 L136 33 C100 27 40 27 4 33 Z", 1.6)
    f.encre("M6.5 11.4 C42 5.6 98 5.6 133.5 11.4", 0.8, VIOLET, pointille=(2.0, 1.2))
    f.encre("M6.5 30.2 C42 24.6 98 24.6 133.5 30.2", 0.8, SAPIN, pointille=(2.0, 1.2))
    f.mot("TOUT SE", 63, 22.6, 14.0, "titre", VIOLET, centre=1.0, serre=52)
    f.mot("RECOUD", 77, 22.6, 14.0, "titre", SAPIN, centre=0.0, serre=52)
    with f.ici(70, 18.4, 0.60, 90):              # les ciseaux, fermés, entre les deux
        f.forme("M-13 -1 L4 -1.2 L4 1 L-13 0 Z", ACIER, 0.8)
        f.forme("M-13 1 L4 1.2 L4 -0.4 L-13 0 Z", 0xD8DEE4, 0.8)
        f.encre(cercle(8.4, -3.0, 4.0, 2.6, -18), 2.2, VIOLET)
        f.encre(cercle(8.4, 3.0, 4.0, 2.6, 18), 2.2, SAPIN)
        f.point(2.4, 0, 0.8)
    f.mot("Maison fondée à midi.", 6, 40.4, 6.0, "main", 0xF6EBCB, centre=0.0)
    f.mot("À midi quatre !", 134, 40.4, 6.0, "main", 0xF6EBCB, centre=1.0)


def _manteau(f, c, clair):
    """La moitié gauche du manteau, telle qu'on la voit de face ; l'autre sœur a gardé l'autre moitié."""
    f.forme(cercle(0, -31, 4.2, 5.0), 0xF3D9BC, 0.9)
    f.encre("M-3.6 -33.6 C-4 -38 4 -39 3.8 -33 M-1.6 -31.4 L-1.0 -31.4 M1.2 -31.4 L1.8 -31.4 M-1 -28.8 C-0.4 -28 0.6 -28 1.2 -28.8", 0.8)
    f.forme("M0 -25 L-5 -24.6 C-10 -23.4 -11.4 -20 -12.4 -14 L-15 0 L-11 1.4 L-8.6 -9 C-8.8 0 -11 10 -13.6 22 L0 24.4 Z", c, 1.1, ombre=0.0)
    f.forme("M0 -25.6 L-4.6 -25 L-6.4 -19.4 L0 -14 Z", clair, 0.9)
    for y in (-10, -4, 2, 8):
        f.forme(cercle(-2.2, y, 0.9), OR, 0.6)
    f.encre("M-9.8 6 L-4.4 7.2 M-4.0 24 C-4.6 14 -4 6 -3.6 0", 0.7, a=170)
    f.encre("M-5 24 L-5 33 M-3 24.2 L-3 33", 1.0)
    f.forme("M-9 33.6 C-8 31.6 -3 31.4 -2.4 33.6 Z", NOIR, 0.7)


def _croquis(f, c, clair, miroir, notes, titre):
    f.c.save()
    if miroir:
        f.c.translate(105, 0)
        f.c.scale(-1, 1)
    dechire = polygone([(0, 0), (99, 0), (96.6, 9), (99.6, 17), (95.8, 27), (98.8, 38), (96, 47), (99.4, 57), (96.4, 66), (98.6, 74), (97, 80), (0, 80)])
    g = skia.Path(dechire)
    g.offset(0.8, 0.8)
    f.lavis(g, NOIR, 60)
    f.lavis(dechire, 0xFAF3E0)
    f.c.save()
    f.c.clipPath(dechire, True)
    for k in range(1, 21):
        f.encre(polygone([(5 * k, 0), (5 * k, 80)], False), 0.25, 0x8FB0C0, 70)
    for k in range(1, 17):
        f.encre(polygone([(0, 5 * k), (105, 5 * k)], False), 0.25, 0x8FB0C0, 70)
    with f.ici(97.5, 42, 1.02):
        _manteau(f, c, clair)
    f.c.restore()
    for k in range(3):                           # les échantillons épinglés
        with f.ici(9 + 1.0 * k, 50 + 9.4 * k, 1.0, (-8, 5, -3)[k]):
            f.forme("M-5 -4 L5 -4 L4.4 -3 L5 -2 L4.4 -1 L5 0 L4.4 1 L5 2 L4.4 3 L5 4 L-5 4 Z", (c, clair, 0xE8C27A)[k], 0.7)
            f.encre("M-1.4 -4.8 L1.4 -2.6", 0.8, 0x8A8A92)
    f.c.restore()
    x = 105 - 5 if miroir else 5
    cote = 1.0 if miroir else 0.0
    f.mot(titre, x, 11, 7.0, "titre", c, centre=cote)
    for n, (texte, raye) in enumerate(notes):
        f.mot(texte, x, 19.5 + 6.6 * n, 4.7, "main", ENCRE, centre=cote, barre=c if raye else None)
    f.punaise(8, 3, 1.1, c)
    f.punaise(88 if not miroir else 97, 3, 1.1, c)


@dessin("chez_doublure", "croquis_v", 105, 80, 5.4)
def croquis_v(f):
    _croquis(f, 0x7A559E, 0xC9B0DC, False, (("Col droit. Moi aussi.", False), ("Quatre boutons, pas cinq.", False), ("Manche : voir avec P.", True), ("voir personne", False)), "Manteau n° 12")
    f.mot("(L'autre moitié est chez l'autre.)", 5, 76.6, 4.0, "main", 0x7A559E, centre=0.0)


@dessin("chez_doublure", "croquis_g", 105, 80, 5.4)
def croquis_g(f):
    _croquis(f, 0x4F8A5A, 0xBFDDB8, True, (("Col rond, plus gentil.", False), ("Cinq boutons, un pour la chance.", False), ("Manche : demander à G.", True), ("non", False)), "Manteau n° 12")
    f.mot("(C'est moi qui l'ai dessiné.)", 100, 76.6, 4.0, "main", 0x3E6A46, centre=1.0)


# --- Violette ------------------------------------------------------------------------------------------------------

def _tape(f, lignes, taches=1, graine=0, ratures=()):
    f.rect(0, 0, f.l, f.h, 0xF8F1DE)
    r = random.Random(graine)
    for n, t in enumerate(lignes):
        if t:
            f.mot(t, 1.6 + 0.2 * r.random(), 4.0 + 2.05 * n, 1.62, "machine", 0x2E2A3A, centre=0.0, serre=14.6, barre=VIOLET if n in ratures else None)
    for _ in range(taches):
        x, y = 3 + r.random() * 12, 17 + r.random() * 5
        f.lavis(cercle(x, y, 0.5 + 0.5 * r.random(), 0.5 + 0.3 * r.random()), VIOLET, 150)


@dessin("chez_violette", "poeme_0", 17.6, 24.6, 11.0)
def poeme_0(f):
    _tape(f, ("Angers,",), 2, 1)


@dessin("chez_violette", "poeme_1", 17.6, 24.6, 11.0)
def poeme_1(f):
    _tape(f, ("Angers, danger,", "", "Trop facile.", "", "Angers, oranger,", "", "Trop de jus."), 1, 2, (0, 4))


@dessin("chez_violette", "poeme_2", 17.6, 24.6, 11.0)
def poeme_2(f):
    _tape(f, ("Ô Angers.", "", "Ô.", "", "Oh.", "", "Oh non."), 1, 3)


@dessin("chez_violette", "poeme_3", 17.6, 24.6, 11.0)
def poeme_3(f):
    _tape(f, ("Angers !", "Angers ?", "Angers…", "(Angers)", "", "Goûter."), 2, 4)


@dessin("chez_violette", "poeme_4", 17.6, 24.6, 11.0)
def poeme_4(f):
    _tape(f, ("Bon anniversaire,", "Jean-Marc.", "", "La bougie aussi,", "Jean-Marc,", "s'éteint."), 1, 5, (3, 4, 5))


@dessin("chez_violette", "poeme_5", 17.6, 24.6, 11.0)
def poeme_5(f):
    _tape(f, ("Angers, ", "ta brume est grise.", "Ton ciel est gris.", "Mon chat est gris.", "", "(Trouver une", "autre couleur.)"), 1, 6)


@dessin("chez_violette", "vers", 19, 19.3, 11.0)
def vers(f):
    f.mot("Angers,", 2.4, 9.0, 2.3, "machine", 0x2E2A3A, centre=0.0)
    f.rect(12.4, 7.0, 0.9, 2.4, 0x2E2A3A, 180)


@dessin("chez_violette", "amour", 72, 92, 5.6)
def amour(f):
    """Une vieille affiche de théâtre. La pièce n'a jamais été jouée ; l'affiche, oui."""
    f.papier(0xE8D2B4, 31, 4, 0.08)
    f.rect(4, 4, 64, 84, 0x3A2A4E)
    f.cadre(5.6, 5.6, 60.8, 80.8, 0xC9A24A, 1.4)
    f.lavis(cercle(36, 36, 19), 0xF2D9A0)
    f.lavis(cercle(36, 36, 16.4), 0xF9ECC4)
    with f.ici(36, 40, 1.12):                    # un cœur en cape, qui s'en va avec le parapluie
        f.encre("M-3.6 9 L-6.6 17 L-9.2 17.4 M3.4 9 L6.4 16.4 L4.4 18", 1.6)
        f.forme("M0 11 C-15 0 -13 -13 -5.4 -13 C-2 -13 0 -10 0 -8 C0 -10 2 -13 5.4 -13 C13 -13 15 0 0 11 Z", 0xB8354A, 1.3, ombre=0.14)
        f.forme("M-9 -11 C-16 0 -18 8 -21 13 C-14 12 -9 11 -5 7 C-9 1 -10 -5 -9 -11 Z", 0x5C4268, 1.1)
        f.encre("M8 -2 C13 -4 15 -8 16 -13", 1.4)
        f.forme("M4 -14 C8 -23 25 -23 28 -12 C24 -14.6 20 -14.6 16.4 -12.6 C13 -15 8 -15.4 4 -14 Z", 0x2A2438, 1.1)
        f.encre("M-5.6 -4.6 Q-4 -3.4 -2.4 -4.6 M2.4 -4.6 Q4 -3.4 5.6 -4.6 M-2 1.6 Q0 0 2 1.6", 1.0)
        f.lavis(cercle(5.4, -1.8, 0.6, 1.0), 0x9CC4CE)
    f.mot("L'Amour", 36, 68.6, 13.0, "soupir", 0xF2D9A0, serre=54)
    f.mot("est sorti", 36, 76.4, 8.4, "soupir", 0xF2D9A0, serre=54)
    f.mot("drame en cinq actes, dont quatre sous la pluie", 36, 81.8, 3.0, "livre", 0xD8C0E0, serre=54)


@dessin("chez_violette", "chien", 64, 80, 5.4)
def chien(f):
    """Bouchon. Il avait froid aux oreilles."""
    f.rect(0, 0, 64, 80, 0xBFE2DC)
    f.lavis(cercle(32, 34, 27), 0xF9F0C8, 160)
    f.forme("M10 80 C10 60 20 54 32 54 C44 54 54 60 54 80 Z", 0xD9A25C, 1.4, ombre=0.08)
    f.forme("M13 32 C10 22 14 14 20 16 L24 34 C24 44 20 52 16 50 C11 46 11 40 13 32 Z", 0xB8763E, 1.2)
    f.forme("M51 32 C54 22 50 14 44 16 L40 34 C40 44 44 52 48 50 C53 46 53 40 51 32 Z", 0xB8763E, 1.2)
    f.forme("M16 38 C14 22 22 16 32 16 C42 16 50 22 48 38 C48 52 40 60 32 60 C24 60 16 52 16 38 Z", 0xE6B878, 1.4)
    f.forme("M22 46 C22 38 42 38 42 46 C42 55 37 58 32 58 C27 58 22 55 22 46 Z", 0xFBF0DC, 1.0)
    f.forme("M28.4 42.6 C28.4 40.4 35.6 40.4 35.6 42.6 C35.6 45 33 46.4 32 46.4 C31 46.4 28.4 45 28.4 42.6 Z", NOIR, 0.8)
    f.encre("M32 46.4 L32 49.6 M32 49.6 C30 52.4 26.4 51.6 25.4 49 M32 49.6 C34 52.4 37.6 51.6 38.6 49", 1.2)
    f.forme("M29.6 51.6 C29.4 57 34.6 57 34.4 51.6 Z", 0xE8707E, 0.9)
    for c in (-1, 1):
        f.forme(cercle(32 + 7.6 * c, 35.4, 2.6, 3.0), NOIR, 0.6)
        f.point(33 + 7.6 * c, 34.2, 0.9, 0xFFFFFF)
        f.lavis(cercle(32 + 12.4 * c, 43, 2.8, 1.8), 0xF09A8A, 130)
    f.forme("M14 29 C12 10 26 5 32 5 C38 5 52 10 50 29 C44 24 20 24 14 29 Z", 0xC8483E, 1.4, ombre=0.0)
    f.c.save()
    f.c.clipPath(trace("M14 29 C12 10 26 5 32 5 C38 5 52 10 50 29 C44 24 20 24 14 29 Z"), True)
    for y in (11, 18):
        f.encre(f"M10 {y + 6} C20 {y} 44 {y} 54 {y + 6}", 6.0, 0xFBF0DC)
    f.c.restore()
    f.encre("M14 29 C12 10 26 5 32 5 C38 5 52 10 50 29", 1.4)
    f.forme("M12.6 32.4 C14 24 50 24 51.4 32.4 C44 27.4 20 27.4 12.6 32.4 Z", 0xF6D77A, 1.2)
    f.forme(cercle(32, 5.2, 4.4), 0xF6D77A, 1.2)
    f.mot("Bouchon", 32, 75.6, 10.0, "main", 0x6A3E1E)


# --- Achille -------------------------------------------------------------------------------------------------------

@dessin("chez_achille", "tableau", 230, 130, 4.4)
def tableau(f):
    """Le tableau noir. On devine un nez, mal effacé, dans un coin."""
    r = random.Random(3)
    for _ in range(26):                          # les vieux coups d'éponge
        x, y = r.random() * 230, r.random() * 130
        f.encre(f"M{x:.0f} {y:.0f} C{x + 12:.0f} {y - 6:.0f} {x + 26:.0f} {y + 4:.0f} {x + 40:.0f} {y - 2:.0f}", 16, CRAIE, 7)

    def craie(p, t=1.6, c=CRAIE, a=235):
        f.encre(p, t, c, a, tremble=0.5)
    f.mot("SOUTENANCE", 72, 21, 17, "titre", CRAIE, a=240)
    f.mot("« Le roi René, par lui-même »", 72, 31, 9.0, "main", 0xF6E3A8, serre=128)
    craie("M10 35.4 C50 33.6 100 36.6 136 34.8", 1.4)
    f.lignes(("Une date juste : + 2", "Un dragon : - 5", "« Je m'en souviens » : 0", "Le nez : HORS PROGRAMME"), 11, 49, 9.6, 1.42, nom="main", c=CRAIE, centre=0.0, serre=124)
    craie("M70 91.4 L121 91.4 M70 93.2 L121 92.8", 1.6, 0xE8A0A8)
    f.lignes(("0 : un imposteur", "10 : un comédien", "20 : impossible"), 12, 104, 7.6, 1.36, nom="main", c=0xBFD8E8, centre=0.0)
    # L'arbre de la famille.
    noms = (("Louis II", 160, 20), ("Yolande", 207, 20), ("RENÉ", 184, 47), ("Isabelle", 158, 70), ("Jeanne", 210, 70))
    craie("M160 24 L160 31 L207 31 L207 24 M184 31 L184 38")
    craie("M184 51 L184 58 L158 58 L158 62 M184 58 L210 58 L210 62")
    for n, x, y in noms:
        f.mot(n, x, y, 9.4 if n == "RENÉ" else 7.6, "main", 0xF6E3A8 if n == "RENÉ" else CRAIE)
    craie(cercle(184, 43.6, 17, 7.6, -3), 1.5, 0xF6E3A8)
    f.mot("lequel ?", 214, 44, 6.4, "main", 0xE8A0A8, angle=-8)
    f.mot("neuf enfants (j'ai recompté)", 184, 82, 6.2, "main", CRAIE, a=215)
    # Le nez, à demi effacé, et la mesure qui tombe juste.
    f.encre("M190 91 C189 97 201 105 204 111 C204 115 197 115 193 114 C191 118 193 122 192 126", 2.2, CRAIE, 105, tremble=0.6)
    f.encre("M187 92 L183 92 M187 115 L183 115 M185 92 L185 115", 1.3, 0xE8A0A8, 120, tremble=0.4)
    f.mot("5,4 !", 172, 106, 7.4, "main", 0xE8A0A8, a=130)
    for k in range(5):
        x = 164 + 9 * k
        f.encre(f"M{x} 97 C{x + 10} 92 {x + 22} 108 {x + 34} 100", 13, 0x35493F, 74)


@dessin("chez_achille", "portrait", 92, 122, 5.6)
def portrait(f):
    """Le portrait du roi, de profil. `portrait_roi.png` : le vrai modèle du jeu, photographié sur fond transparent."""
    f.rect(0, 0, 92, 122, 0x3A3226)
    q = skia.Paint(AntiAlias=True)
    q.setShader(skia.GradientShader.MakeRadial((52, 48), 74, [couleur_(0x8C7A50), couleur_(0x4A4030), couleur_(0x221C16)], [0.0, 0.55, 1.0]))
    f.c.drawRect(skia.Rect.MakeWH(92, 122), q)
    ici = os.path.join(os.path.dirname(os.path.abspath(__file__)), "portrait_roi.png")
    im = skia.Image.open(ici)
    k = 118.0 / im.height()
    f.c.drawImageRect(im, skia.Rect.MakeXYWH(-9, 9, im.width() * k, 118), skia.SamplingOptions(skia.CubicResampler.Mitchell()), skia.Paint())
    r = random.Random(5)
    f.c.save()                                   # le vernis, et ses craquelures
    f.c.drawRect(skia.Rect.MakeWH(92, 122), skia.Paint(Color=couleur_(0xC98A2E, 46)))
    for _ in range(170):
        x, y = r.random() * 92, r.random() * 122
        a = r.random() * math.tau
        l = 2 + 4 * r.random()
        f.encre(polygone([(x, y), (x + l * math.cos(a), y + l * math.sin(a)), (x + l * 1.6 * math.cos(a + 0.7), y + l * 1.6 * math.sin(a + 0.7))], False), 0.22, 0x1E1408, 80)
    f.c.restore()
    nx, ny0, ny1 = NEZ
    for n, (dx, c) in enumerate(((3.6, CRAIE), (9.0, 0xF6E3A8), (14.6, 0xF0A0A0))):      # trois mesures, à la craie
        x = nx + dx
        f.encre(polygone([(nx + 0.6, ny0 - n * 0.8), (x + 1.4, ny0 - n * 0.8)], False), 0.8, c, 225, tremble=0.25)
        f.encre(polygone([(nx + 0.6, ny1 + n * 0.8), (x + 1.4, ny1 + n * 0.8)], False), 0.8, c, 225, tremble=0.25)
        f.encre(polygone([(x, ny0 - n * 0.8), (x, ny1 + n * 0.8)], False), 0.9, c, 225, tremble=0.25)
        f.mot(("5,4", "5,4", "5,4 !!")[n], x + 1.2, ny1 + 7.0 + n * 5.4, 5.2, "main", c, centre=0.3)
    f.rect(23, 112, 46, 7.4, 0xC9A24A, rond=0.8)
    f.mot("RENÉ (1409 - 1480)", 46, 117.4, 5.0, "titre", 0x3A2408, serre=42)


NEZ = (63.6, 40.6, 53.0)                         # le bout du nez du portrait, le haut et le bas de l'arête (réglé sur la photo)


def couleur_(c, a=255):
    return skia.Color(c >> 16 & 255, c >> 8 & 255, c & 255, a)


@dessin("chez_achille", "frise", 150, 66, 5.6)
def frise(f):
    """Une vie en un mètre cinquante. La fin est au crayon."""
    f.papier(0xF1E6C8, 41, 4, 0.05, (("v", 50), ("v", 100)))
    f.mot("VIE DE RENÉ, DUC D'ANJOU", 75, 9.6, 7.2, "titre", ENCRE, serre=120)
    f.forme("M6 36 L136 36 L136 33 L146 38 L136 43 L136 40 L6 40 Z", 0xC8A25A, 1.0)
    dates = ((19, "1409", ("naît au château", "(je n'y étais pas)"), 0, 0x35567C), (39, "1431", ("fait prisonnier", "(repas compris)"), 1, 0xB8452F), (58, "1442", ("perd Naples", "(rendue propre)"), 0, 0xB8452F),
             (79, "1454", ("épouse Jeanne", "(bien joué)"), 1, 0xC24A6E), (102, "1480", ("meurt à Aix.", "Source : tout le monde"), 0, 0x4A3426), (131, "?", ("dans mon salon", "À VÉRIFIER"), 1, 0x7A2E8E))
    for x, an, mots, bas, c in dates:
        f.forme(cercle(x, 38, 2.0), c, 0.8)
        y = 45 if bas else 17.6
        f.encre(polygone([(x, 40.4), (x, 44)], False) if bas else polygone([(x, 35.6), (x, 31)], False), 0.9, c)
        f.mot(an, x, y + 4.4 if bas else y + 2.0, 6.4, "titre", c)
        f.mot(mots[0], x, y + 9.4 if bas else y + 7.0, 3.7, "main", ENCRE, serre=27)
        f.mot(mots[1], x, y + 13.8 if bas else y + 11.2, 3.3, "main", c, serre=27)
    f.encre(cercle(131, 54, 15, 9.6, -4), 0.9, 0x7A2E8E, tremble=0.5)


@dessin("chez_achille", "siecle", 104, 16, 5.6)
def siecle(f):
    f.mot("LE QUINZIÈME SIÈCLE", 52, 8.8, 8.0, "titre", LAITON, serre=96, espace=0.04)
    f.mot("remettre chaque année à sa place", 52, 13.8, 4.2, "livre", LAITON)


# --- Barnabé -------------------------------------------------------------------------------------------------------

@dessin("chez_barnabe", "valse", 41, 26.6, 8.4)
def valse(f):
    f.mot("La Valse du palier", 10.4, 3.4, 2.5, "livre", ENCRE, serre=17)
    f.mot("pour tuba, triangle et voisins", 30.8, 3.2, 1.7, "livre", BRUN, serre=17)
    r = random.Random(12)
    for page in (0, 1):
        for n in range(4):
            x0, y0 = 1.6 + 20.6 * page, 5.8 + 5.2 * n
            for k in range(5):
                f.encre(polygone([(x0, y0 + 0.55 * k), (x0 + 17.4, y0 + 0.55 * k)], False), 0.28, ENCRE, 200)
            f.encre(f"M{x0 + 0.8} {y0 + 2.6} C{x0 + 0.2} {y0 + 1.2} {x0 + 2.0} {y0 + 1.0} {x0 + 1.6} {y0 + 2.0} M{x0 + 1.2} {y0 - 0.5} L{x0 + 1.3} {y0 + 2.9}", 0.5)
            for m in range(4):
                xm = x0 + 2.6 + 3.7 * m
                f.encre(polygone([(xm + 3.4, y0), (xm + 3.4, y0 + 2.2)], False), 0.35)
                for t in range(3):               # un gros « pom », deux petits : c'est bien une valse
                    y = y0 + 0.4 + 1.6 * r.random() if t else y0 + 2.0
                    x = xm + 0.4 + 1.0 * t
                    f.lavis(cercle(x, y, 0.40 if t else 0.55, 0.30 if t else 0.42, -20), ENCRE)
                    f.encre(polygone([(x + 0.35, y), (x + 0.35, y - 1.7)], False), 0.34)
    f.mot("ici, la troisième note !", 31, 25.6, 1.9, "main", SANGUINE, serre=16)
    f.encre("M25.4 24.6 C24 23.6 24.4 22.4 25 21.4", 0.7, SANGUINE)
    f.encre(cercle(25.2, 21.0, 1.0), 0.7, SANGUINE)
    f.mot("POM !", 8, 25.8, 2.3, "main", SANGUINE, angle=-6)


@dessin("chez_barnabe", "palier", 52, 36, 6.0)
def palier(f):
    f.mot("FANFARE", 26, 11.0, 10.4, "cinema", 0xB8302E, serre=42)
    f.lys(26, 18.6, 9.6)
    f.mot("DU PALIER", 26, 30.2, 8.0, "cinema", 0x23405E, serre=44)
    f.mot("(un membre)", 26, 35.2, 4.0, "main", ENCRE)


@dessin("chez_barnabe", "neuvieme", 44, 44, 6.6)
def neuvieme(f):
    f.rect(0, 0, 44, 44, 0xE8A93C)
    for k in range(12):
        a = k * math.tau / 12
        f.lavis(polygone([(22, 25), (22 + 40 * math.cos(a), 25 + 40 * math.sin(a)), (22 + 40 * math.cos(a + 0.26), 25 + 40 * math.sin(a + 0.26))]), 0xF6D06A)
    with f.ici(16.5, 26.5, 1.0):                 # un tuba, à lui tout seul, qui prend toute la pochette
        tuyau = "M-7.4 -3 C-9.6 3 -8.6 12.6 -0.6 12.8 C7.4 12.8 8.8 6 7.8 -1 C7.2 -5 3.6 -6.4 0.6 -5.8 C-2.8 -5 -4 -1 -3.4 3 C-2.8 7 1.4 8.4 3.6 5.6"
        f.encre(tuyau, 11.0, 0x5A3A16)
        f.encre(tuyau, 8.0, 0xD98A2A)
        f.encre(tuyau, 2.0, 0xF6D06A)
        f.forme("M-9.6 -1.6 C-9.4 -6 -10.6 -8.6 -14 -11.4 L1.6 -13.6 C-1.6 -9.8 -3.6 -7 -4.6 -2 Z", 0xE09A34, 2.0, ombre=0.16)
        f.forme(cercle(-6.2, -12.5, 8.0, 2.1, -8), 0x7A4A16, 1.8)
        for k in range(3):
            f.encre(f"M{4.6 + 2.5 * k} -4.6 L{4.6 + 2.5 * k} 1.6", 6.4, 0x5A3A16)
            f.encre(f"M{4.6 + 2.5 * k} -4.6 L{4.6 + 2.5 * k} 1.6", 3.8, 0xF6D06A)
            f.encre(f"M{4.6 + 2.5 * k} -7 L{4.6 + 2.5 * k} -8.4", 2.4, 0x5A3A16)
    f.rect(0, 1.8, 44, 9.4, 0x7A2430)
    f.mot("LA NEUVIÈME", 22, 9.2, 7.8, "cinema", 0xF9ECC4, serre=39)
    f.mot("au tuba", 34.6, 30.2, 5.6, "bateau", 0x7A2430)
    f.mot("seul", 34.6, 35.6, 5.6, "bateau", 0x7A2430)
    f.mot("faces A, B, C, D et E", 42.6, 42.4, 2.8, "livre", 0x7A2430, centre=1.0)


@dessin("chez_barnabe", "affiche", 80, 110, 5.4)
def affiche(f):
    f.papier(0xF3E4C2, 51, 4, 0.06)
    f.rect(4, 4, 72, 24, 0xB8302E)
    f.mot("GRAND CONCERT", 40, 15.6, 11.4, "cinema", 0xF9ECC4, serre=66)
    f.mot("DE L'APRÈS-MIDI", 40, 24.8, 8.0, "cinema", 0xF6D06A, serre=62)
    f.mot("TOUS LES", 22, 38.6, 7.4, "affiche", 0x23405E)
    f.mot("JEUDIS", 22, 50.4, 14.4, "affiche", 0x23405E)
    f.mot("16 h", 58, 49.8, 19.0, "bateau", 0xB8302E, angle=-6)
    f.encre("M8 54.8 L72 54.8 M8 56.4 L72 56.4", 0.9)
    f.lignes(("Tuba", "Marcelle", "Lumières", "Public"), 10, 64.6, 5.0, 1.42, nom="livre", c=BRUN, centre=0.0)
    f.lignes(("Barnabé Cuivre", "elle-même", "la minuterie", "en face, une tasse"), 70, 64.6, 5.0, 1.42, nom="grave", c=ENCRE, centre=1.0, serre=38)
    f.encre("M8 90.6 L72 90.6", 0.9)
    f.mot("ENTRÉE LIBRE", 40, 98.6, 9.0, "affiche", 0xB8302E, serre=62)
    f.mot("Sortie aussi, hélas.", 40, 105.4, 5.0, "livre", ENCRE)


@dessin("chez_barnabe", "plaintes", 78, 106, 6.4)
def plaintes(f):
    """Les lettres d'Édith, encadrées comme des critiques de presse. Il a souligné les passages flatteurs."""
    f.rect(0, 0, 78, 106, 0x7A2430)
    f.mot("CE QU'EN DIT LA PRESSE", 39, 9.6, 7.0, "cinema", 0xF6D06A, serre=70)
    lettres = ((21, 32, -4, ("Monsieur,", "on vous entend", "du quatrième."), 1, "Quelle portée !"), (57, 33, 3, ("Monsieur,", "c'est absolument", "insoutenable."), 1, "« absolument » !"),
               (21, 62, 3, ("Monsieur,", "mes verres ont", "bougé. Seuls."), 2, "Ils dansaient !"), (57, 63, -3, ("Monsieur,", "treizième lettre.", "Je ne lâcherai rien."), 2, "Quelle fidélité !"))
    for x, y, a, mots, souligne, note in lettres:
        with f.ici(x, y, 1.0, a):
            f.rect(-15.4, -12.4, 32, 26, NOIR, 70)
            f.rect(-16, -13, 32, 26, 0xFBF7EC)
            f.lignes(mots, -14, -7.4, 3.0, 1.5, nom="machine", c=0x2E2A3A, centre=0.0, serre=28)
            l = f.largeur(mots[souligne], "machine", 3.0)
            f.encre(f"M-14 {-6.4 + 4.5 * souligne} L{-14 + min(l, 28)} {-6.0 + 4.5 * souligne}", 1.0, 0xC8483E)
            f.mot("É. Palissade", 14, 5.4, 2.4, "livre", ENCRE, centre=1.0)
            f.mot(note, 0, 10.6, 4.2, "main", 0xC8483E, serre=29)
            f.punaise(0, -11.6, 0.9, OR)
    with f.ici(39, 91, 1.0, -1.5):
        f.rect(-30, -9.4, 61, 20, NOIR, 70)
        f.rect(-31, -10, 62, 20, 0xFBF7EC)
        f.mot("RÉPÉTITION CONTRE LE TUBA", 0, -4.4, 4.4, "machine", 0x2E2A3A, serre=56)
        f.mot("RÉ", -27.8, -4.4, 4.4, "machine", 0xC8483E, centre=0.0, a=0)
        r = random.Random(9)
        for k in range(42):                      # quarante-deux signatures, dont la sienne, en grand
            x, y = -27 + (k % 14) * 4.0, -0.4 + (k // 14) * 3.4
            f.encre(f"M{x:.1f} {y:.1f} C{x + 0.8:.1f} {y - 1.6 * r.random():.1f} {x + 1.6:.1f} {y + 1.4 * r.random():.1f} {x + 2.8:.1f} {y - 0.6:.1f}", 0.5, 0x2A3E66, 200)
        f.mot("Barnabé !!", 14, 7.6, 6.2, "main", 0xC8483E, angle=-5)


# --- La fabrication ------------------------------------------------------------------------------------------------

def tracer(f, l, h, points):
    """Le dessin, en image : tracé deux fois trop grand, puis ramené à sa taille."""
    k = 2
    s = skia.Surface(int(round(l * points)) * k, int(round(h * points)) * k)
    c = s.getCanvas()
    c.clear(skia.ColorTRANSPARENT)
    c.scale(points * k, points * k)
    f(Feuille(c, l, h, 0.32 if l > 30 else 0.16 if l > 16 else 0.055))
    return s.makeImageSnapshot().resize(int(round(l * points)), int(round(h * points)), skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear))


def ranger(tailles, large):
    """Des étagères, du plus haut au plus bas. Rend les places et la hauteur prise."""
    ou, x, y, haut = {}, 0, 0, 0
    for nom, (l, h) in sorted(tailles.items(), key=lambda t: -t[1][1]):
        if x + l > large:
            x, y, haut = 0, y + haut, 0
        ou[nom] = (x, y)
        x += l + 8
        haut = max(haut, h + 8)
    return ou, y + haut


def planche(salle):
    images = {nom: tracer(*d) for nom, d in DESSINS[salle].items()}
    tailles = {nom: (i.width(), i.height()) for nom, i in images.items()}
    choix = []
    for large in (256, 512, 768, 1024, 1280, 1536, 2048):
        if large >= max(l for l, _ in tailles.values()):
            ou, haut = ranger(tailles, large)
            haut = (haut + 3) // 4 * 4
            if haut <= 2048:
                choix.append((large * haut, large, haut, ou))
    _, large, haut, ou = min(choix)
    s = skia.Surface(large, haut)
    s.getCanvas().clear(skia.ColorTRANSPARENT)
    for nom, (x, y) in ou.items():
        s.getCanvas().drawImage(images[nom], x, y)
    cases = {nom: [round(v, 5) for v in (x / large, y / haut, (x + tailles[nom][0]) / large, (y + tailles[nom][1]) / haut)] for nom, (x, y) in ou.items()}
    return s.makeImageSnapshot(), cases


def verifier(projet):
    """Chaque place gardée par un modèle a son dessin, aux mêmes proportions."""
    fiches = json.load(open(os.path.join(projet, "salles", "salles.json"), encoding="utf8"))
    for salle, fiche in fiches.items():
        for d in (fiche.get("dessins") or []) if isinstance(fiche, dict) else []:
            a = DESSINS.get(salle, {}).get(d[0])
            l, h = math.hypot(*d[4:7]) * 100, math.hypot(*d[7:10]) * 100
            if a is None:
                print("manque", salle, d[0], "%.1f x %.1f cm" % (l, h))
            elif abs(a[1] / a[2] - l / h) > 0.03 * l / h:
                print("proportions", salle, d[0], "%.1f x %.1f cm, dessiné en %.1f x %.1f" % (l, h, a[1], a[2]))


def principal(arguments):
    DOSSIER[0] = arguments[0]
    if arguments[1] == "--planche":
        noms = arguments[3:] or list(DESSINS)
        images = [planche(n)[0] for n in noms]
        s = skia.Surface(max(i.width() for i in images), sum(i.height() + 10 for i in images))
        s.getCanvas().clear(couleur_(0x7A7266))
        y = 0
        for i in images:
            s.getCanvas().drawImage(i, 0, y)
            y += i.height() + 10
        s.makeImageSnapshot().save(arguments[2], skia.kJPEG if arguments[2].endswith("jpg") else skia.kPNG)
        return
    projet, cases = arguments[1], {}
    for salle in DESSINS:
        image, cases[salle] = planche(salle)
        nom = os.path.join(projet, "salles", "dessins_" + salle + ".png")
        image.save(nom, skia.kPNG)
        print(salle, image.width(), "x", image.height(), os.path.getsize(nom) // 1024, "Ko")
    json.dump(cases, open(os.path.join(projet, "salles", "dessins.json"), "w", encoding="utf8"), ensure_ascii=False, indent=1)
    verifier(projet)


if __name__ == "__main__":
    principal(sys.argv[1:])
