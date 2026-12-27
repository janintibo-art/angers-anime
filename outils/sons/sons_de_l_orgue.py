"""Les bruits de la quête 6 (v58) : l'effet d'orage du petit orgue, sa quinte de toux, la fausse note, les réclames de Clovis qui
s'ouvrent, se ferment et chantent, et le vitrail qui s'éveille. Tout est fabriqué par synthèse, comme le reste (fabriquer_sons.py, qui
l'appelle) ; les airs, eux, sont joués par de vrais instruments (outils/musique/airs_orgue.py).

    python3 outils/sons/fabriquer_sons.py sons orgue_tempete orgue_tousse      (seulement ces sons-là)
"""
import numpy as np

from fabriquer_sons import SR, ajouter, caisse, cliquetis, cloche, enveloppe, grosse, note_hz, partiels, passe_bas, passe_haut, pieces, t_
from sons_des_amis import _bois, _silence, _souffle
from sons_du_dessous import _bulle, _glisse, voute

DEUX_PI = 2 * np.pi
## Ce que dit chaque sorte de tuyau : la force de ses harmoniques.
JEUX = {"bourdon": (1, 0.02, 0.20, 0, 0.05), "montre": (1, 0.55, 0.34, 0.20, 0.13, 0.08, 0.05),
        "anche": (0.55, 0.85, 1, 0.88, 0.74, 0.60, 0.48, 0.38, 0.30, 0.22, 0.16, 0.11, 0.08, 0.05)}


def tuyau(demi, duree, jeu="montre", force=1.0, graine=0, attaque=0.05, lache=0.10, air=(1.0, 1.0)):
    """Un tuyau, `demi` demi-tons au-dessus du la 440. `air` : la pression au fil du temps ; quand elle tombe, la note baisse et se voile."""
    t = t_(duree)
    n = len(t)
    r = np.random.default_rng(graine)
    a = np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(air)), air)
    f = note_hz(demi) * (1 - 0.16 * np.clip(1 - a, 0, 1) ** 1.6) * (1 + 0.0016 * np.sin(DEUX_PI * 5.3 * t + graine))
    ph = DEUX_PI * np.cumsum(f) / SR
    s = np.zeros(n)
    for h, k in enumerate(JEUX[jeu], 1):
        if k and h * np.max(f) < 9000:
            s += k * np.clip(a, 0, 1) ** (0.6 + 0.35 * h) * np.sin(h * ph + 0.7 * h)
    haut = note_hz(demi)
    souffle = passe_haut(passe_bas(r.normal(0, 1, n), min(haut * 7, 9000)), min(haut * 1.6, 3000))
    s += souffle * (0.05 + 0.9 * np.exp(-t / 0.022) + 0.16 * np.clip(1 - a, 0, 1))
    return s * np.minimum(1, t / attaque) * np.minimum(1, (duree - t) / lache) * force


def orgue_tempete():
    """L'effet d'orage : le registre claque, l'orgue prend son souffle, les notes les plus graves toutes à la fois, et le vent dans la
    nef. À la fin l'air manque, tout descend ; un petit tuyau s'excuse."""
    duree = 6.6
    s = _silence(duree)
    r = np.random.default_rng(5801)
    ajouter(s, _bois(210, 0.9, 5802), 0.0)
    ajouter(s, partiels([620, 1370, 2210], 0.18, 26, 5803) * 0.25, 0.01)
    aspire = _souffle(0.50, 260, 2400, 5804) * np.linspace(0, 1, int(0.50 * SR)) ** 2
    ajouter(s, aspire * 0.9, 0.06)
    # Le tonnerre : huit notes voisines, du ré le plus grave, qui se battent entre elles.
    air = (0.72, 1.0, 1.0, 1.0, 0.96, 1.0, 0.80, 0.30, 0.0)
    m = int(5.2 * SR)
    for k in range(8):
        tremble = passe_bas(r.normal(0, 1, m), 7)
        tremble = np.clip(0.72 + 0.55 * tremble / np.max(np.abs(tremble)), 0, 1.4)
        note = tuyau(-43 + k * (1 if k < 5 else 2.4), 5.2, "anche" if k % 2 else "montre", 0.30, 5810 + k, 0.10, 0.5, air)
        ajouter(s, note * tremble, 0.50 + 0.02 * k)
    roule = passe_bas(r.normal(0, 1, m), 95)
    vagues = np.interp(np.linspace(0, 1, m), [0, 0.07, 0.22, 0.34, 0.5, 0.66, 0.82, 1], [0, 1, 0.55, 1.0, 0.62, 1.0, 0.42, 0])
    ajouter(s, roule / np.max(np.abs(roule)) * 2.2 * vagues, 0.48)
    # Le vent : le même souffle dans quatre bandes, et la rafale passe de l'une à l'autre.
    blanc = r.normal(0, 1, m)
    u = np.linspace(0, 1, m)
    centre = 1.5 + 1.25 * np.sin(DEUX_PI * 1.55 * u - 1.2) + 0.35 * np.sin(DEUX_PI * 5.1 * u)
    for k, (bas, haut) in enumerate(((180, 420), (420, 950), (950, 2100), (2100, 4600))):
        bande = passe_haut(passe_bas(blanc, haut), bas)
        bande /= np.sqrt(np.mean(bande ** 2))
        ajouter(s, bande * np.exp(-((centre - k) / 0.75) ** 2) * (0.62, 0.55, 0.42, 0.26)[k] * vagues ** 0.7, 0.48)
    # Trois tuyaux crient par-dessus, en glissant.
    for k, (debut, de, vers) in enumerate(((1.0, -9, -2), (1.9, -4, 3), (2.9, 1, -6))):
        f = note_hz(0) * 2 ** (_glisse((de, vers, vers - 1), 1.7) / 12)
        ph = DEUX_PI * np.cumsum(f) / SR
        cri = sum(a * np.sin(h * ph) for h, a in enumerate((1, 0.5, 0.35, 0.18), 1)) * np.sin(np.pi * np.linspace(0, 1, len(f))) ** 1.2
        ajouter(s, cri * 0.20, debut)
    ajouter(s, cliquetis(sorted(r.uniform(0.0, 3.6, 70)), 5830, 3800)[:int(3.9 * SR)] * 0.10, 0.9)      # les feuilles de cantique
    s = voute(s, 2.6, 0.40, 5840)[:int(8.6 * SR)]
    ajouter(s, tuyau(17, 0.13, "bourdon", 0.55, 5850, 0.02, 0.05, (0.9, 1.0, 0.7)), 6.55)
    ajouter(s, tuyau(12, 0.30, "bourdon", 0.50, 5851, 0.03, 0.16, (1.0, 0.8, 0.2)), 6.74)
    n = len(s)
    s[int(7.3 * SR):] *= np.linspace(1, 0, n - int(7.3 * SR)) ** 1.5
    return s[:int(8.0 * SR)]


def orgue_tousse():
    """Quelque chose dans le tuyau de fa : deux quintes, un raclement, et un petit sifflet qui se dégage."""
    s = _silence(1.9)
    for debut, d, force in ((0.02, 0.15, 1.0), (0.28, 0.26, 0.9)):
        ajouter(s, tuyau(-28, d, "anche", 0.55 * force, 5861, 0.008, 0.06, (1.0, 0.7, 0.35)), debut)
        ajouter(s, tuyau(-16, d, "montre", 0.30 * force, 5862, 0.008, 0.06, (1.0, 0.6, 0.3)), debut)
        ajouter(s, _souffle(d, 500, 2600, 5863) * enveloppe(int(d * SR), 0.004, 0.06, 0, 0.03) * 1.2 * force, debut)
    racle = _souffle(0.30, 260, 1500, 5864)
    racle *= (0.5 + 0.5 * np.sign(np.sin(DEUX_PI * 31 * t_(0.30)))) * np.sin(np.pi * np.linspace(0, 1, len(racle)))
    ajouter(s, racle * 0.55, 0.62)
    f = _glisse((note_hz(8), note_hz(20), note_hz(20.3)), 0.26, 0.7)
    ajouter(s, np.sin(DEUX_PI * np.cumsum(f) / SR) * np.sin(np.pi * np.linspace(0, 1, len(f))) ** 0.7 * 0.30, 0.94)
    ajouter(s, cliquetis([0.02, 0.09, 0.17, 0.27, 0.38, 0.52], 5866, 4200)[:int(0.7 * SR)] * 0.16, 1.12)       # le papier qui volette
    return voute(s, 1.5, 0.30, 5867)[:int(2.6 * SR)]


def orgue_faux():
    """Trois siècles qui se marchent sur les pieds : quatre notes qui n'ont rien à se dire, et l'air qui manque."""
    s = _silence(1.25)
    for k, (demi, jeu) in enumerate(((-12, "montre"), (-11, "anche"), (-9, "montre"), (-6, "anche"), (0.6, "montre"))):
        ajouter(s, tuyau(demi, 1.05, jeu, 0.34, 5870 + k, 0.02, 0.16, (1.0, 1.0, 0.86, 0.45, 0.12)), 0.012 * k)
    return voute(s, 1.1, 0.25, 5879)[:int(1.8 * SR)]


def _bip(demis, longueur, force=0.5):
    """Un bip de téléphone, bien carré."""
    morceaux = []
    for demi in demis:
        t = t_(longueur)
        morceaux.append(np.sign(np.sin(DEUX_PI * note_hz(demi) * t)) * np.minimum(1, t / 0.002) * np.minimum(1, (longueur - t) / 0.008))
    return passe_bas(np.concatenate(morceaux), 5200) * force


def reclame_ouvre():
    """Bloup : une fenêtre de plus."""
    s = _silence(0.42)
    ajouter(s, _bulle(260, 920, 0.085), 0.0)
    ajouter(s, _bip((14, 19), 0.050, 0.34), 0.075)
    ajouter(s, cloche(note_hz(26), 0.22, 0.20), 0.13)
    return s


def reclame_ferme():
    """Un clic, et elle se replie."""
    s = _silence(0.34)
    ajouter(s, caisse(0.012, 0.9, 5880, 7000), 0.0)
    f = _glisse((1750, 900, 300), 0.15, 0.8)
    ajouter(s, passe_bas(np.sign(np.sin(DEUX_PI * np.cumsum(f) / SR)), 4200) * np.linspace(1, 0, len(f)) * 0.36, 0.012)
    ajouter(s, grosse(120, 0.12, 0.5), 0.14)
    return s


def reclame_jingle():
    """« Clo-vis Click ! » : cinq notes de synthétiseur, des mains qui claquent, et la caisse enregistreuse."""
    s = _silence(2.5)
    for debut, demi, d in ((0.0, 5, 0.13), (0.16, 5, 0.07), (0.25, 9, 0.13), (0.42, 12, 0.13), (0.60, 17, 0.52)):
        t = t_(d)
        voix = np.zeros(len(t))
        for ecart in (-0.09, 0.0, 0.09):
            ph = DEUX_PI * note_hz(demi + ecart) * t
            voix += sum(np.sin(h * ph) / h for h in range(1, 9))
        ajouter(s, passe_bas(voix, 4600) * enveloppe(len(t), 0.004, 0.6, 0.35, 0.05) * 0.24, debut)
        ajouter(s, grosse(note_hz(demi - 36), min(d + 0.1, 0.4), 0.8), debut)
    for debut in (0.25, 0.60, 0.72):
        for ecart in (0.0, 0.011, 0.024):
            ajouter(s, passe_haut(caisse(0.05, 0.75, 5890 + int(debut * 100), 7500), 900), debut + ecart)
    ajouter(s, partiels([2093, 3136, 4186, 6272], 0.9, 5.0, 5895) * 0.42, 1.16)
    ajouter(s, partiels([2637, 3951, 5274], 0.9, 5.0, 5896) * 0.42, 1.28)
    monnaie = pieces()
    ajouter(s, monnaie / np.max(np.abs(monnaie)) * 0.30, 1.38)
    return voute(s, 1.0, 0.16, 5897)[:int(2.9 * SR)]


def vitrail_eveil():
    """Un vitrail s'éveille : une quinte de flûtes qui gonfle, et la couleur qui court d'un verre à l'autre."""
    s = _silence(3.0)
    gonfle = (0.55, 1.0, 1.0, 0.95, 0.8)
    for k, (demi, force) in enumerate(((-31, 0.34), (-19, 0.30), (-12, 0.24), (-7, 0.16), (0, 0.10))):
        n = tuyau(demi, 2.6, "bourdon", force, 5900 + k, 0.55, 1.1, gonfle)
        ajouter(s, n, 0.05 + 0.04 * k)
    r = np.random.default_rng(5910)
    for k, demi in enumerate((5, 12, 17, 20, 24, 29, 32, 36)):
        ajouter(s, partiels([note_hz(demi), note_hz(demi) * 2.32, note_hz(demi) * 4.25], 1.5, 3.4, 5911 + k) * (0.24 - 0.014 * k), 0.10 + 0.062 * k)
    for _ in range(22):
        ajouter(s, cloche(note_hz(r.choice([29, 32, 36, 41, 44])), 0.5, 0.03 + 0.04 * r.random()), 0.5 + 1.9 * r.random())
    return voute(s, 2.4, 0.42, 5930)[:int(4.4 * SR)] * np.minimum(1, np.linspace(6, 0, int(4.4 * SR)))


def liste():
    """[nom, fabrique, stéréo, filtres], comme dans fabriquer_sons.py."""
    return [("orgue_tempete", orgue_tempete, False, None), ("orgue_tousse", orgue_tousse, False, None), ("orgue_faux", orgue_faux, False, None),
            ("reclame_ouvre", reclame_ouvre, False, None), ("reclame_ferme", reclame_ferme, False, None), ("reclame_jingle", reclame_jingle, False, None),
            ("vitrail_eveil", vitrail_eveil, False, None)]
