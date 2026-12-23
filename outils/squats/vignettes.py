#!/usr/bin/env python3
"""Range les photos des trouvailles (vignettes.gd) dans interface/trouvailles.png, cernées d'encre comme les objets du sac.

    python3 outils/squats/vignettes.py dossier_des_photos .
"""
import json, os, sys
import numpy as np
from PIL import Image, ImageFilter

PHOTOS, ICI = sys.argv[1], sys.argv[2]
CASE, COLONNES = 128, 7
ENCRE = (43, 32, 54)


def cerner(image):
    """Le trait : la silhouette, épaissie, sous l'objet."""
    alpha = image.getchannel("A")
    gros = alpha.filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(3))
    gros = Image.fromarray((np.clip((np.asarray(gros, float) - 60) / 90, 0, 1) * 255).astype(np.uint8), "L")
    fond = Image.new("RGBA", image.size, ENCRE + (0,))
    fond.putalpha(gros)
    fond.alpha_composite(image)
    return fond.resize((CASE, CASE), Image.LANCZOS)


def main():
    noms = list(json.load(open(os.path.join(ICI, "donnees", "squats.json"), encoding="utf-8"))["objets"])
    rangs = -(-len(noms) // COLONNES)
    planche = Image.new("RGBA", (CASE * COLONNES, CASE * rangs), (0, 0, 0, 0))
    for i, nom in enumerate(noms):
        planche.paste(cerner(Image.open(os.path.join(PHOTOS, nom + ".png")).convert("RGBA")), (CASE * (i % COLONNES), CASE * (i // COLONNES)))
    planche.save(os.path.join(ICI, "interface", "trouvailles.png"))
    with open(os.path.join(ICI, "interface", "trouvailles.json"), "w", encoding="utf-8") as f:
        json.dump({"case": CASE, "colonnes": COLONNES, "noms": noms}, f)
    print(len(noms), "vignettes", planche.size)


if __name__ == "__main__":
    main()
