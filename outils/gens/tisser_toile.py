"""La toile d'Angers : où poser chacun des portraits de la page « Gens », pour que les fils qui les relient se croisent
le moins possible et que personne ne soit assis sur les genoux d'un autre.

    python3 tisser_toile.py dossier_du_projet            # rubrique « places » de interface/visages.json
    python3 tisser_toile.py dossier_du_projet image.png  # en plus, un croquis pour la regarder

Dépendance : pip install numpy (et Pillow pour le croquis)
"""
import json
import os
import sys

import numpy as np

LARGE = 1.45            # la page est plus large que haute
ESSAIS = 260


def distances(n, liens):
    d = np.full((n, n), 99.0)
    np.fill_diagonal(d, 0.0)
    for a, b in liens:
        d[a, b] = d[b, a] = 1.0
    for k in range(n):
        d = np.minimum(d, d[:, k:k + 1] + d[k:k + 1, :])
    return np.where(d > 50, 5.0, d)


def etirer(p, d, tours):
    """Chaque paire voudrait être à la distance de son amitié (SMACOF)."""
    n = len(p)
    w = np.where(d > 0, 1.0 / np.maximum(d, 1e-9) ** 1.6, 0.0)
    v = -w.copy()
    np.fill_diagonal(v, w.sum(1))
    vi = np.linalg.pinv(v)
    for _ in range(tours):
        e = np.sqrt(((p[:, None] - p[None]) ** 2).sum(-1))
        b = -w * d / np.maximum(e, 1e-6)
        np.fill_diagonal(b, 0.0)
        np.fill_diagonal(b, -b.sum(1))
        p = vi @ b @ p
    return p


def etaler(p, place, liens):
    """Remplit toute la page, puis écarte ceux qui se touchent. `place` : le côté d'un portrait."""
    p = (p - p.min(0)) / (p.max(0) - p.min(0)) * [LARGE, 1.0]
    for t in range(700):
        v = p[:, None] - p[None]
        # On se gêne plus en hauteur qu'en largeur : le nom est écrit dessous.
        e = np.sqrt((v[..., 0] / 1.05) ** 2 + (v[..., 1] / 1.22) ** 2) + np.eye(len(p)) * 9
        f = np.maximum(place - e, 0.0) / e
        p = p + (v * f[..., None]).sum(1) * 0.42
        # Un fil ne passe pas sur la figure de quelqu'un.
        for a, b in liens:
            s = p[b] - p[a]
            l2 = (s ** 2).sum()
            u = np.clip(((p - p[a]) @ s) / l2, 0, 1)
            q = p - (p[a] + u[:, None] * s)
            r = np.sqrt((q ** 2).sum(1))
            q[[a, b]] = 0
            gene = np.maximum(place * 0.44 - r, 0.0) * ((u > 0.04) & (u < 0.96))
            p = p + q / np.maximum(r, 1e-6)[:, None] * gene[:, None] * 0.22
        p = np.clip(p, 0, [LARGE, 1.0])
    return p


def croisements(p, liens):
    n = 0
    s = [(p[a], p[b], a, b) for a, b in liens]
    aire = lambda o, q, r: (q[0] - o[0]) * (r[1] - o[1]) - (q[1] - o[1]) * (r[0] - o[0])
    for i in range(len(s)):
        for j in range(i):
            a, b, x, y = s[i]
            c, d, z, t = s[j]
            if len({x, y, z, t}) == 4 and aire(a, b, c) * aire(a, b, d) < 0 and aire(c, d, a) * aire(c, d, b) < 0:
                n += 1
    return n


def main():
    projet = sys.argv[1]
    gens = json.load(open(os.path.join(projet, "donnees/gens.json"), encoding="utf-8"))["gens"]
    noms = list(gens)
    liens = sorted({tuple(sorted((noms.index(a), noms.index(b)))) for a in gens for b in gens[a]["liens"]})
    d = distances(len(noms), liens)
    serre = (53.0 / max(len(noms), 53)) ** 0.5        # la page a été réglée pour 53 portraits : à plus, on se serre
    hasard = np.random.default_rng(49000)
    essais = []
    for _ in range(ESSAIS):
        p = etirer(hasard.normal(size=(len(noms), 2)), d, 90)
        essais.append((croisements(p, liens), len(essais), p))
    essais.sort()
    mieux = None
    for _, _, p in essais[:14]:
        for miroir in (1, -1):
            q = etaler(p * [miroir, 1], 0.158 * serre, liens)
            e = np.sqrt(((q[:, None] - q[None]) ** 2).sum(-1)) + np.eye(len(q)) * 9
            note = croisements(q, liens) + 400 * max(0.125 * serre - e.min(), 0)
            if mieux is None or note < mieux[0]:
                mieux = (note, q, croisements(q, liens), e.min())
    p = mieux[1]
    p = (p - p.min(0)) / (p.max(0) - p.min(0))
    print("%d personnes, %d fils, %d croisements, au plus près %.3f" % (len(noms), len(liens), mieux[2], mieux[3]))
    chemin = os.path.join(projet, "interface/visages.json")
    f = json.load(open(chemin, encoding="utf-8")) if os.path.exists(chemin) else {}
    f["places"] = {n: [round(float(p[k, 0]), 4), round(float(p[k, 1]), 4)] for k, n in enumerate(noms)}
    json.dump(f, open(chemin, "w", encoding="utf-8"), ensure_ascii=False)
    if len(sys.argv) > 2:
        from PIL import Image, ImageDraw
        L, H, M = 1000, 640, 44
        im = Image.new("RGB", (L, H), (240, 226, 192))
        t = ImageDraw.Draw(im)
        o = [(M + p[k, 0] * (L - 2 * M), M + p[k, 1] * (H - 2 * M)) for k in range(len(noms))]
        for a, b in liens:
            n = gens[noms[a]]["liens"][noms[b]][0]
            t.line([o[a], o[b]], fill=(190, 60, 50) if n < 0 else ((200, 150, 40) if n >= 5 else (150, 130, 110)), width=3 if abs(n) >= 5 else 2)
        for k, n in enumerate(noms):
            t.ellipse((o[k][0] - 28, o[k][1] - 28, o[k][0] + 28, o[k][1] + 28), fill=(120, 150, 170) if gens[n]["lieux"] else (170, 140, 170), outline=(30, 20, 40))
            t.text((o[k][0] - 24, o[k][1] - 6), n[:9], fill=(20, 10, 30))
        im.save(sys.argv[2])


if __name__ == "__main__":
    main()
