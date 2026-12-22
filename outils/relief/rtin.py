"""Un terrain en triangles rectangles emboîtés (RTIN) : beaucoup là où le sol bouge, presque rien en plaine.

Chaque triangle est un regroupement de demi-cases de la grille. Une fois la grille recalée sur ces triangles,
il suffit donc de lire ses quatre coins pour retrouver, au millimètre, le sol qu'on dessine et qu'on heurte :
c'est ce que fait scripts/relief.gd. Dans une case (i, j), la diagonale va du coin (i, j) au coin (i+1, j+1)
quand i + j est pair, et de (i+1, j) à (i, j+1) sinon.
"""
import numpy as np

PAVE = 64        # aucun triangle n'est plus grand qu'un pavé de 64 cases (320 m, un carré du sud)


def erreurs(h, tol):
    """Écart, compté en tolérances, qu'on ferait en se passant de chaque sommet et de tous ceux qu'il commande."""
    n = h.shape[0] - 1
    e = np.zeros_like(h)
    s = 1
    while s <= n // 2:
        d = 2 * s
        m = s // 2
        # Milieux des côtés.
        for axe in (0, 1):
            a = h if axe == 0 else h.T
            t = tol if axe == 0 else tol.T
            r = e if axe == 0 else e.T
            v = np.abs(a[0::d, s::d] - 0.5 * (a[0::d, 0:-1:d] + a[0::d, d::d])) / t[0::d, s::d]
            if m:
                # Les quatre milieux de diagonale qui en dépendent, deux de chaque côté.
                for dz in (-m, m):
                    for dx in (-m, m):
                        lignes = np.arange(0, n + 1, d) + dz
                        ok = (lignes >= 0) & (lignes <= n)
                        w = np.zeros_like(v)
                        w[ok] = r[lignes[ok]][:, (s + dx)::d]
                        v = np.maximum(v, w)
            r[0::d, s::d] = v
        # Milieux des carrés, sur l'une ou l'autre diagonale.
        k = n // d
        i, j = np.meshgrid(np.arange(k), np.arange(k))
        pair = (i + j) % 2 == 0
        c = h[s::d, s::d]
        un = 0.5 * (h[0:-1:d, 0:-1:d] + h[d::d, d::d])
        autre = 0.5 * (h[0:-1:d, d::d] + h[d::d, 0:-1:d])
        v = np.abs(c - np.where(pair, un, autre)) / tol[s::d, s::d]
        for w in (e[s::d, 0:-1:d], e[s::d, d::d], e[0:-1:d, s::d], e[d::d, s::d]):
            v = np.maximum(v, w)
        e[s::d, s::d] = v
        if s >= PAVE:
            e[0::d, s::d] = e[s::d, 0::d] = e[s::d, s::d] = np.inf
        s = d
    return e


def recaler(h, e):
    """La grille ramenée sur les triangles gardés : un sommet inutile prend la hauteur du triangle qui le couvre."""
    n = h.shape[0] - 1
    r = h.copy()
    s = n // 2
    while s >= 1:
        d = 2 * s
        k = n // d
        i, j = np.meshgrid(np.arange(k), np.arange(k))
        pair = (i + j) % 2 == 0
        v = np.where(pair, 0.5 * (r[0:-1:d, 0:-1:d] + r[d::d, d::d]), 0.5 * (r[0:-1:d, d::d] + r[d::d, 0:-1:d]))
        r[s::d, s::d] = np.where(e[s::d, s::d] > 1, r[s::d, s::d], v)
        r[0::d, s::d] = np.where(e[0::d, s::d] > 1, r[0::d, s::d], 0.5 * (r[0::d, 0:-1:d] + r[0::d, d::d]))
        r[s::d, 0::d] = np.where(e[s::d, 0::d] > 1, r[s::d, 0::d], 0.5 * (r[0:-1:d, 0::d] + r[d::d, 0::d]))
        s //= 2
    return r


def triangles(e, large, haut):
    """Les triangles gardés, en indices de grille : [xa, za, xb, zb, xc, zc], l'angle droit en c."""
    n = e.shape[0] - 1
    t = np.array([[0, 0, n, n, n, 0], [n, n, 0, 0, 0, n]])
    finis = []
    while len(t):
        mx, mz = (t[:, 0] + t[:, 2]) // 2, (t[:, 1] + t[:, 3]) // 2
        petit = np.abs(t[:, 0] - t[:, 2]) + np.abs(t[:, 1] - t[:, 3]) <= 2
        # Un triangle d'une demi-case a une diagonale de 1 : son milieu tombe entre les sommets.
        petit &= (np.abs(t[:, 0] - t[:, 2]) == 1) & (np.abs(t[:, 1] - t[:, 3]) == 1)
        coupe = ~petit & (e[mz, mx] > 1)
        finis.append(t[~coupe])
        q, mx, mz = t[coupe], mx[coupe], mz[coupe]
        t = np.concatenate([np.column_stack([q[:, 4], q[:, 5], q[:, 0], q[:, 1], mx, mz]), np.column_stack([q[:, 2], q[:, 3], q[:, 4], q[:, 5], mx, mz])])
        # Hors de la carte, il n'y a rien à garder.
        dehors = (np.minimum(np.minimum(t[:, 0], t[:, 2]), t[:, 4]) >= large) | (np.minimum(np.minimum(t[:, 1], t[:, 3]), t[:, 5]) >= haut)
        t = t[~dehors]
    r = np.concatenate(finis)
    return r[(np.maximum(np.maximum(r[:, 0], r[:, 2]), r[:, 4]) <= large) & (np.maximum(np.maximum(r[:, 1], r[:, 3]), r[:, 5]) <= haut)]


def lire(h, x0, z0, pas, x, z):
    """La même lecture que scripts/relief.gd, pour des tableaux de points."""
    u = np.clip((np.asarray(x, float) - x0) / pas, 0, h.shape[1] - 1.000001)
    v = np.clip((np.asarray(z, float) - z0) / pas, 0, h.shape[0] - 1.000001)
    i, j = u.astype(int), v.astype(int)
    u, v = u - i, v - j
    a, b, c, d = h[j, i], h[j, i + 1], h[j + 1, i], h[j + 1, i + 1]
    pair = (i + j) % 2 == 0
    # Diagonale a-d : au-dessus (u > v) a, b, d ; en dessous a, c, d. Diagonale b-c : a, b, c ou d, b, c.
    un = np.where(u > v, a + (b - a) * u + (d - b) * v, a + (d - c) * u + (c - a) * v)
    autre = np.where(u + v < 1, a + (b - a) * u + (c - a) * v, d + (c - d) * (1 - u) + (b - d) * (1 - v))
    return np.where(pair, un, autre)


def simplifier(h, tol):
    """(grille recalée, triangles) ; h et tol ont (haut + 1) lignes et (large + 1) colonnes."""
    haut, large = h.shape[0] - 1, h.shape[1] - 1
    n = 1
    while n < max(haut, large):
        n *= 2
    plein = np.pad(h.astype(np.float64), ((0, n - haut), (0, n - large)), mode="edge")
    t = np.pad(tol.astype(np.float64), ((0, n - haut), (0, n - large)), mode="constant", constant_values=1e9)
    e = erreurs(plein, t)
    r = recaler(plein, e)
    return r[:haut + 1, :large + 1], triangles(e, large, haut)
