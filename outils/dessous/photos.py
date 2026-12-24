#!/usr/bin/env python3
"""L'album du dessous : python3 outils/dessous/photos.py <dossier des photos> <projet>

Une photo par lieu, <nom>.jpg, prise dans le jeu ; elles se rangent sur deux planches, des rectangles pour les pages du livre
et des ronds cerclés d'or pour la carte (scripts/album.gd, qui a la même liste)."""
import re
import sys

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

DOSSIER, PROJET = sys.argv[1], sys.argv[2]
code = open(PROJET + "/scripts/album.gd", encoding="utf-8").read()
LIEUX = re.findall(r'"(\w+)"', code.split("const LIEUX := [")[1].split("]")[0])
L, H, R, N = 320, 200, 128, 5
# Où regarder dans chaque photo pour en faire un rond : le milieu et la largeur, en parts de l'image.
ROND = {"chambre": (0.74, 0.42, 0.75), "halte": (0.62, 0.52, 0.72), "recette": (0.34, 0.50, 0.72)}
# Les lieux trop sombres pour une petite image : de combien on les éclaire.
CLAIR = {"necropole": 1.75, "cairn": 1.25, "casemate": 1.12, "puits": 1.1, "chambre": 1.6, "recette": 1.15, "halte": 1.1}


def rogner(im, l, h, cx=0.5, cy=0.5, part=1.0):
    k = min(im.width / l, im.height / h) * part
    w, g = l * k, h * k
    x, y = min(max(cx * im.width - w / 2, 0), im.width - w), min(max(cy * im.height - g / 2, 0), im.height - g)
    return im.resize((l, h), Image.LANCZOS, box=(x, y, x + w, y + g))


rangs = (len(LIEUX) + N - 1) // N
photos, ronds = Image.new("RGB", (L * N, H * rangs)), Image.new("RGBA", (R * N, R * rangs))
masque = Image.new("L", (R * 4, R * 4))
ImageDraw.Draw(masque).ellipse((26, 26, R * 4 - 27, R * 4 - 27), fill=255)
cercle = Image.new("RGBA", (R * 4, R * 4))
d = ImageDraw.Draw(cercle)
for marge, large, teinte in ((4, 34, (43, 26, 20, 255)), (12, 18, (214, 164, 62, 255)), (14, 6, (250, 220, 140, 255))):
    d.ellipse((marge, marge, R * 4 - 1 - marge, R * 4 - 1 - marge), outline=teinte, width=large)
masque, cercle = masque.resize((R, R), Image.LANCZOS), cercle.resize((R, R), Image.LANCZOS)
for i, nom in enumerate(LIEUX):
    im = ImageEnhance.Brightness(Image.open("%s/%s.jpg" % (DOSSIER, nom)).convert("RGB")).enhance(CLAIR.get(nom, 1.0))
    ou = (i % N, i // N)
    photos.paste(rogner(im, L, H), (ou[0] * L, ou[1] * H))
    # Sur la carte, le rond est petit : plus près, plus clair.
    r = ImageEnhance.Brightness(rogner(im, R, R, *ROND.get(nom, (0.5, 0.5, 0.8)))).enhance(1.15).filter(ImageFilter.UnsharpMask(1.2, 60, 2)).convert("RGBA")
    r.putalpha(masque)
    r.alpha_composite(cercle)
    ronds.paste(r, (ou[0] * R, ou[1] * R))
photos.save(PROJET + "/interface/dessous_photos.webp", quality=86, method=6)
ronds.save(PROJET + "/interface/dessous_ronds.png")
print("%d lieux" % len(LIEUX))
