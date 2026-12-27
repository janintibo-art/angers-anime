"""Dessine tous les vitraux de la cathédrale dans salles/vitraux/ : python3 outils/vitraux/vitraux.py [noms…]

Les deux baies de la quête et les deux roses ont leur image à elles ; les autres baies sont rangées dans une planche. CASES dit où
trouver chacune : outils/blender/cathedrale.py s'en sert pour les poser et pour teinter la lumière qui les traverse."""
import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lancettes  # noqa: E402
import roses  # noqa: E402

DOSSIER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "salles", "vitraux")
LARGE, HAUT, ETROITE = lancettes.LARGE, lancettes.HAUT, 1.36
GRANDES = ["vierge", "eveque", "chevalier", "catherine", "jesse", "grisaille", "moderne_bleu", "moderne_vert"]
PLANCHE = (2048, 1744)
PX = 240 / LARGE                                    # points par mètre dans la planche
SEULES = {"enfance": 230.4, "roi_rene": 230.4, "rose_nord": 1536 / 10.8, "rose_sud": 1536 / 10.8}


def _cases():
    """nom : (image, [gauche, haut, droite, bas] de 0 à 1)."""
    c = {n: (n, [0.0, 0.0, 1.0, 1.0]) for n in SEULES}
    w, h = PLANCHE
    ici = lambda x, y, l, hh: ("baies", [(x + 0.5) / w, (y + 0.5) / h, (x + l - 0.5) / w, (y + hh - 0.5) / h])
    for k, n in enumerate(GRANDES):
        c[n] = ici(4 + 256 * k, 4, 240, 864)
    for k in range(4):
        c["etroite_%d" % k] = ici(4 + 144 * k, 876, 131, 864)
        c["rosette_%d" % k] = ici(620 + 144 * k, 876, 127, 127)
    return c


CASES = _cases()


def _ranger(image, nom):
    os.makedirs(DOSSIER, exist_ok=True)
    chemin = os.path.join(DOSSIER, nom + ".webp")
    Image.fromarray(image).save(chemin, quality=90, method=6)
    print(nom, image.shape[1], "x", image.shape[0], os.path.getsize(chemin) // 1024, "Ko", flush=True)


def planche():
    w, h = PLANCHE
    tout = np.full((h, w, 3), 10, np.uint8)

    def poser(im, x, y, l, hh):
        im = np.asarray(Image.fromarray(im).resize((l, hh), Image.LANCZOS))
        g = 3                                       # le bord est répété : les voisines ne bavent pas l'une sur l'autre
        tout[y - g:y + hh + g, x - g:x + l + g] = np.pad(im, ((g, g), (g, g), (0, 0)), "edge")
    for k, n in enumerate(GRANDES):
        poser(getattr(lancettes, n)(PX * 2), 4 + 256 * k, 4, 240, 864)
    for k in range(4):
        poser(lancettes.etroite(PX * 2, k), 4 + 144 * k, 876, 131, 864)
        poser(lancettes.rosette(PX * 2, k), 620 + 144 * k, 876, 127, 127)
    return tout


if __name__ == "__main__":
    noms = sys.argv[1:] or list(SEULES) + ["baies"]
    for nom in noms:
        if nom == "baies":
            _ranger(planche(), "baies")
        else:
            _ranger(getattr(roses if nom.startswith("rose") else lancettes, nom)(SEULES[nom]), nom)
