#!/usr/bin/env python3
"""La planche des enseignes : les noms des boutiques (tous inventés) et leurs dessins, lus par toon.gdshader.

Utilisation :  python3 fabriquer_enseignes.py dossier_polices textures/enseignes.png

Une image de 2048 x 1024 points en gris (blanc = encre) : seize rangs de 56 points, un par métier, avec quatre
noms chacun, puis un rang de seize dessins de 128 points. L'ordre des métiers est celui de TEINTES_BOUTIQUE dans
toon.gdshaderinc. Polices : Google Fonts, licence OFL (Lobster, Limelight, Abril Fatface, Bebas Neue, Righteous,
Playfair Display SC, Oleo Script, Pattaya, Bangers, Baloo 2, Overpass, MedievalSharp).
"""
import math
import sys

from PIL import Image, ImageDraw, ImageFont

NOMS = [
    ("LA MIE FOLLE", "Au Fournil Bavard", "PAIN ET PATATRAS", "La Baguette Tordue"),
    ("TOME ET PLUME", "Le Marque-Page", "L'Encre Bleue", "LIRE DEBOUT"),
    ("Le Roi Boit", "LA CHOPE FÊLÉE", "CAFÉ DU DERNIER TRAM", "Le Zinc Endormi"),
    ("La Croûte Fleurie", "LE ROI FROMAGER", "Brebis et Compagnie", "LE TROU DU GRUYÈRE"),
    ("LA POIRE ENTIÈRE", "Au Navet Heureux", "Le Panier Percé", "COURGE TOUJOURS"),
    ("Pétale Doucement", "LA TIGE", "Pot pour Pot", "Le Grand Bouquet"),
    ("TIF OU TARD", "La Mèche Courte", "PEIGNE-TOI", "L'Épi Rebelle"),
    ("Fripes et Fil", "LA CHAUSSETTE SEULE", "Maille à Partir", "LE BOUTON PERDU"),
    ("LE PION RETOURNÉ", "Jouets Turlututu", "LA TOUPIE", "Pile et Face"),
    ("PHARMACIE", "PHARMACIE DU PONT", "HERBORISTERIE", "PHARMACIE DU COIN"),
    ("CLOU ET CHEVILLE", "LA VIS SANS FIN", "QUINCAILLERIE BOULON", "AU MARTEAU POLI"),
    ("Brocante du Grenier", "VIEUX MAIS BEAU", "La Commode Boiteuse", "ANTIQUITÉS POUSSIÈRE"),
    ("DJ GUIGNO DISQUES", "LA FACE B", "Le Sillon", "BASSE ET TRÉMOLO"),
    ("Le Chou du Roi", "CACAO ET CIE", "La Tarte Renversée", "Sucre d'Orgue"),
    ("OPTIQUE LE MYOPE", "PHOTO FLOUE", "LUNETTES DE TRAVERS", "L'Œil Neuf"),
    ("La Crêpe Sautée", "BERTHE GALETTES", "Le Billig Fumant", "LE BEURRE FONDU"),
]
CAPITALES = ["BebasNeue-Regular", "Limelight-Regular", "PlayfairDisplaySC-Bold", "Righteous-Regular", "AbrilFatface-Regular", "Bangers-Regular"]
CURSIVES = ["Lobster-Regular", "OleoScript-Bold", "Pattaya-Regular", "AbrilFatface-Regular"]
LARGE, RANG, DESSIN = 512, 56, 128


def nom(polices, texte, no):
    """Un nom, aussi grand que sa case le permet."""
    liste = CAPITALES if texte.upper() == texte else CURSIVES
    fichier = "%s/%s.ttf" % (polices, liste[no % len(liste)])
    im = Image.new("L", (LARGE * 2, RANG * 2), 0)
    d = ImageDraw.Draw(im)
    taille = 104
    while True:
        f = ImageFont.truetype(fichier, taille)
        b = d.textbbox((0, 0), texte, font=f)
        if b[2] - b[0] <= LARGE * 2 - 28 and b[3] - b[1] <= RANG * 2 - 14:
            break
        taille -= 2
    d.text((LARGE - (b[0] + b[2]) / 2, RANG - (b[1] + b[3]) / 2), texte, font=f, fill=255)
    if (b[2] - b[0]) < LARGE * 1.25:
        # Un nom court est tenu par deux filets et deux losanges.
        for s in (-1, 1):
            x = LARGE + s * ((b[2] - b[0]) / 2 + 46)
            d.polygon([(x - 14, RANG), (x, RANG - 14), (x + 14, RANG), (x, RANG + 14)], fill=255)
            d.line([(x + s * 26, RANG), (LARGE + s * (LARGE - 20), RANG)], fill=255, width=7)
    return im.resize((LARGE, RANG), Image.LANCZOS)


def dessin(no):
    """Seize dessins simples, en blanc sur noir, pour les enseignes en drapeau."""
    s = 4
    im = Image.new("L", (DESSIN * s, DESSIN * s), 0)
    d = ImageDraw.Draw(im)
    e = lambda x, y, rx, ry, c=255: d.ellipse([(x - rx) * s, (y - ry) * s, (x + rx) * s, (y + ry) * s], fill=c)
    r = lambda x0, y0, x1, y1, c=255, a=0: d.rounded_rectangle([x0 * s, y0 * s, x1 * s, y1 * s], a * s, fill=c)
    p = lambda pts, c=255: d.polygon([(x * s, y * s) for x, y in pts], fill=c)
    l = lambda pts, w, c=255: d.line([(x * s, y * s) for x, y in pts], fill=c, width=int(w * s), joint="curve")
    if no == 0:      # un croissant
        e(64, 60, 46, 40); e(64, 84, 30, 38, 0); p([(8, 92), (20, 64), (36, 88)]); p([(120, 92), (108, 64), (92, 88)])
        for x0, y0, x1, y1 in ((44, 24, 50, 50), (84, 24, 78, 50), (26, 44, 40, 62), (102, 44, 88, 62)):
            l([(x0, y0), (x1, y1)], 4, 0)
    elif no == 1:    # un livre ouvert
        p([(64, 38), (16, 26), (16, 92), (64, 104)]); p([(64, 38), (112, 26), (112, 92), (64, 104)]); l([(64, 36), (64, 106)], 4, 0)
        for k in range(4):
            l([(26, 44 + 12 * k), (54, 51 + 12 * k)], 3, 0); l([(102, 44 + 12 * k), (74, 51 + 12 * k)], 3, 0)
    elif no == 2:    # une tasse qui fume
        r(24, 58, 86, 104, 255, 12); e(92, 76, 18, 16); e(92, 76, 9, 8, 0); r(16, 108, 98, 114, 255, 3)
        for x in (40, 56, 72):
            l([(x, 48), (x + 5, 38), (x - 4, 28), (x + 2, 16)], 5)
    elif no == 3:    # une part de fromage
        p([(12, 70), (100, 30), (116, 62), (116, 100), (12, 100)]); l([(12, 71), (116, 63)], 4, 0)
        e(40, 86, 9, 7, 0); e(78, 80, 7, 6, 0); e(98, 92, 6, 5, 0)
    elif no == 4:    # une pomme
        e(48, 72, 30, 34); e(80, 72, 30, 34); l([(64, 44), (66, 22)], 5); p([(66, 34), (92, 14), (90, 34), (74, 40)])
    elif no == 5:    # une fleur
        for k in range(6):
            a = k * math.tau / 6
            e(64 + 22 * math.cos(a), 46 + 22 * math.sin(a), 15, 15)
        e(64, 46, 10, 10, 0); l([(64, 72), (64, 116)], 6); p([(64, 100), (92, 80), (88, 104)]); p([(64, 108), (38, 90), (40, 112)])
    elif no == 6:    # des ciseaux
        l([(34, 14), (80, 88)], 9); l([(94, 14), (48, 88)], 9); e(88, 100, 17, 17); e(88, 100, 8, 8, 0); e(40, 100, 17, 17); e(40, 100, 8, 8, 0)
    elif no == 7:    # une chemise
        p([(40, 22), (52, 30), (76, 30), (88, 22), (118, 42), (104, 64), (92, 56), (92, 110), (36, 110), (36, 56), (24, 64), (10, 42)])
        l([(64, 32), (64, 108)], 3, 0); p([(52, 24), (76, 24), (64, 44)], 0)
    elif no == 8:    # un dé
        r(24, 24, 104, 104, 255, 14)
        for x, y in ((44, 44), (84, 44), (64, 64), (44, 84), (84, 84)):
            e(x, y, 8, 8, 0)
    elif no == 9:    # une croix
        r(48, 16, 80, 112, 255, 3); r(16, 48, 112, 80, 255, 3); r(58, 26, 70, 102, 0, 2); r(26, 58, 102, 70, 0, 2)
    elif no == 10:   # un marteau
        l([(40, 112), (78, 46)], 13); p([(48, 24), (98, 48), (90, 66), (40, 42)]); p([(98, 48), (118, 44), (108, 72), (90, 66)])
    elif no == 11:   # une pendule
        e(64, 56, 40, 40); e(64, 56, 32, 32, 0); l([(64, 56), (64, 32)], 6); l([(64, 56), (82, 66)], 6); p([(40, 112), (88, 112), (78, 92), (50, 92)])
    elif no == 12:   # un disque
        e(64, 64, 50, 50); e(64, 64, 41, 41, 0); e(64, 64, 38, 38); e(64, 64, 29, 29, 0); e(64, 64, 26, 26); e(64, 64, 6, 6, 0)
    elif no == 13:   # un petit gâteau
        p([(30, 64), (98, 64), (88, 112), (40, 112)]); e(64, 52, 38, 20); e(64, 34, 24, 16); e(64, 16, 8, 8)
        for x in (48, 64, 80):
            l([(x, 70), (x - (64 - x) * -0.15, 108)], 4, 0)
    elif no == 14:   # des lunettes
        for x in (36, 92):
            e(x, 68, 25, 23); e(x, 68, 17, 15, 0)
        l([(58, 62), (64, 57), (70, 62)], 7); l([(12, 62), (4, 48)], 7); l([(116, 62), (124, 48)], 7)
    else:            # une galette sur sa poêle
        e(54, 66, 42, 42); e(54, 66, 34, 34, 0); e(54, 66, 30, 30); l([(88, 48), (122, 24)], 11); p([(54, 66), (84, 66), (54, 96)], 0)
    return im.resize((DESSIN, DESSIN), Image.LANCZOS)


def main():
    polices, sortie = sys.argv[1:3]
    planche = Image.new("L", (LARGE * 4, 1024), 0)
    for k, noms in enumerate(NOMS):
        for i, texte in enumerate(noms):
            planche.paste(nom(polices, texte, k * 3 + i), (i * LARGE, k * RANG))
    for k in range(16):
        planche.paste(dessin(k), (k * DESSIN, 16 * RANG))
    planche.save(sortie)
    print(sortie, planche.size)


main()
