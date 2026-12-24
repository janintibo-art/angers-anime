"""Le solfège : lire une partition écrite en toutes lettres, une grille d'accords, un rythme.

Une portée s'écrit comme on la dicte : « d'2 e4 f | b,4. a8 a2 ». La lettre donne la note (c d e f g a b, avec # ou -),
' et , montent ou descendent d'une octave par rapport à celle de la portée, le chiffre donne la durée (1 ronde, 2 blanche,
4 noire, 8 croche, 16 ; un point l'allonge, t en fait un triolet) et reste valable jusqu'au suivant. La barre | vérifie la
mesure : si le compte n'y est pas, on s'arrête en disant où. Après une note : ~ la lie à la suivante, ^ la pique, > l'accentue,
% la trille, & la mord ; { } avant elle, une petite note. <d f a> est un accord, r un silence, :0.7 change la force.
"""
import re
from dataclasses import dataclass, replace

GAMME = {"c": 0, "d": 2, "e": 4, "f": 5, "g": 7, "a": 9, "b": 11}
BLANCHES = [0, 2, 4, 5, 7, 9, 11]
JETON = re.compile(r"^(?:\{(?P<petite>[^}]+)\})?(?P<quoi><[^>]+>|r|[a-g][#-]?[',]*)(?P<duree>\d+\.{0,2}t?)?(?P<signes>[~^>%&]*)$")
HAUTEUR = re.compile(r"^([a-g])([#-]?)([',]*)$")


@dataclass
class Note:
    t: float            # son début, en noires
    d: float            # sa durée, en noires
    h: float            # sa hauteur (60 : le do du milieu)
    f: float = 0.6      # sa force, de 0 à 1
    a: str = ""         # sa façon : ^ piquée, > accentuée, % trillée, & mordue, une lettre pour un tambour


def hauteur(mot, octave):
    m = HAUTEUR.match(mot)
    if not m:
        raise ValueError("note illisible : " + mot)
    return 12 * (octave + 1) + GAMME[m[1]] + {"#": 1, "-": -1, "": 0}[m[2]] + 12 * (m[3].count("'") - m[3].count(","))


def _duree(mot):
    triolet = mot.endswith("t")
    mot = mot.rstrip("t")
    points = mot.count(".")
    d = 4.0 / int(mot.rstrip("."))
    d *= 2.0 - 0.5 ** points
    return d * 2 / 3 if triolet else d


def lire(texte, octave=5, mesure=4.0, force=0.6, debut=0.0):
    """La portée devient une liste de notes ; `debut` en noires."""
    notes, t, d, attente, no = [], 0.0, 1.0, {}, 1
    texte = re.sub(r"<([^>]+)>", lambda m: "<" + m[1].replace(" ", "_") + ">", texte)
    for mot in texte.split():
        if mot == "|":
            if abs(t / mesure - round(t / mesure)) > 1e-6:
                raise ValueError("mesure %d : %.3f temps, il en faut %g (%s…)" % (no, t - mesure * (no - 1), mesure, texte[:50]))
            no = round(t / mesure) + 1
            continue
        if mot.startswith(":"):
            force = float(mot[1:])
            continue
        m = JETON.match(mot)
        if not m:
            raise ValueError("signe illisible : %s (mesure %d)" % (mot, no))
        if m["duree"]:
            d = _duree(m["duree"])
        if m["quoi"] != "r":
            signes = m["signes"]
            quoi = m["quoi"].strip("<>").split("_")
            if m["petite"]:
                notes.append(Note(debut + t - 0.11, 0.13, hauteur(m["petite"], octave), force * 0.75, "petite"))
            for q in quoi:
                h = hauteur(q, octave)
                if h in attente:                                # la suite d'une note liée
                    attente[h].d += d
                    n = attente.pop(h)
                else:
                    n = Note(debut + t, d, h, min(1.0, force * (1.25 if ">" in signes else 1.0)), signes.replace("~", "").replace(">", ""))
                    notes.append(n)
                if "~" in signes:
                    attente[h] = n
        t += d
    if abs(t / mesure - round(t / mesure)) > 1e-6:
        raise ValueError("la portée finit au milieu d'une mesure : %.3f temps (%s…)" % (t, texte[:50]))
    return notes


def longueur(notes):
    return max((n.t + n.d for n in notes), default=0.0)


def decaler(notes, temps):
    return [replace(n, t=n.t + temps) for n in notes]


def transposer(notes, demi_tons):
    return [replace(n, h=n.h + demi_tons) for n in notes]


def degre(notes, pas):
    """Monte ou descend de `pas` degrés de la gamme blanche : tierce au-dessus = 2, sixte au-dessous = -5."""
    res = []
    for n in notes:
        o, r = divmod(int(round(n.h)), 12)
        if r not in BLANCHES:
            res.append(replace(n, h=n.h + {2: 3, -2: -3, -5: -8, 5: 8, 4: 7, -3: -5}.get(pas, 0)))
            continue
        k = o * 7 + BLANCHES.index(r) + pas
        res.append(replace(n, h=(k // 7) * 12 + BLANCHES[k % 7]))
    return res


def forcer(notes, facteur):
    return [replace(n, f=max(0.02, min(1.0, n.f * facteur))) for n in notes]


def gonfler(notes, de, vers):
    """Un crescendo (ou l'inverse) d'un bout à l'autre."""
    fin = longueur(notes)
    debut = min((n.t for n in notes), default=0.0)
    return [replace(n, f=max(0.02, min(1.0, n.f * (de + (vers - de) * (n.t - debut) / max(fin - debut, 1e-6))))) for n in notes]


def piquer(notes, part=0.45):
    return [replace(n, a=n.a + "^", d=n.d * part) for n in notes]


def balancer(notes, part=0.62):
    """Fait swinguer les croches : la seconde de chaque temps arrive en retard."""
    res = []
    for n in notes:
        reste = n.t % 1.0
        res.append(replace(n, t=n.t + part - 0.5, d=max(n.d - (part - 0.5), 0.1)) if abs(reste - 0.5) < 1e-6 else n)
    return res


def fauxbourdon(notes, finales=2.9):
    """Deux voix sous le chant, à la quarte et à la sixte, comme on l'écrivait du temps du roi (Dufay, Binchois) ; les notes
    longues s'ouvrent en quinte et octave."""
    haute, basse = [], []
    for n in notes:
        h = int(round(n.h))
        if n.d >= finales:
            haute.append(replace(n, h=h - 5))
            basse.append(replace(n, h=h - 12))
        elif h % 12 == 1:                                   # do dièse : la sensible double, sol dièse et mi
            haute.append(replace(n, h=h - 5))
            basse.append(replace(n, h=h - 9))
        else:
            haute += degre([n], -3)
            basse += degre([n], -5)
    return haute, basse


def garder(notes, de, vers):
    return [n for n in notes if de <= n.t < vers]


def repeter(notes, fois, temps):
    return [replace(n, t=n.t + k * temps) for k in range(fois) for n in notes]


# --- Les accords --------------------------------------------------------------------------------------

SORTES = {"": [0, 4, 7], "m": [0, 3, 7], "5": [0, 7], "m7": [0, 3, 7, 10], "maj7": [0, 4, 7, 11], "7": [0, 4, 7, 10],
          "sus4": [0, 5, 7], "sus2": [0, 2, 7], "m9": [0, 3, 7, 10, 14], "add9": [0, 4, 7, 14], "dim": [0, 3, 6], "6": [0, 4, 7, 9], "m6": [0, 3, 7, 9]}


class Accord:
    def __init__(self, nom):
        self.nom = nom
        nom, _, basse = nom.partition("/")
        m = re.match(r"^([A-G])([#-]?)(.*)$", nom)
        if not m or m[3] not in SORTES:
            raise ValueError("accord inconnu : " + nom)
        self.fond = (GAMME[m[1].lower()] + {"#": 1, "-": -1, "": 0}[m[2]]) % 12
        self.tons = [(self.fond + i) % 12 for i in SORTES[m[3]]]
        self.basse = (GAMME[basse[0].lower()] + (1 if basse.endswith("#") else -1 if basse.endswith("-") else 0)) % 12 if basse else self.fond

    def grave(self, plancher):
        """La basse de l'accord, à partir de `plancher`."""
        return plancher + (self.basse - plancher) % 12

    def pile(self, plancher, combien=8, depuis_la_basse=True):
        """Les notes de l'accord, du grave à l'aigu, à partir de sa basse."""
        h = self.grave(plancher) if depuis_la_basse else plancher
        res = [h] if depuis_la_basse else []
        k = h + (1 if depuis_la_basse else 0)
        while len(res) < combien:
            if k % 12 in self.tons:
                res.append(k)
            k += 1
        return res


def grille(texte, mesure=4.0, debut=0.0):
    """« Dm . | G Dm | F » : chaque mesure se partage entre ses accords ; un point prolonge. Rend [(début, durée, accord)…]."""
    res, t = [], debut
    for case in texte.split("|"):
        noms = case.split()
        if not noms:
            continue
        for nom in noms:
            d = mesure / len(noms)
            if nom == ".":
                a, b, c = res[-1]
                res[-1] = (a, b + d, c)
            else:
                res.append((t, d, Accord(nom)))
            t += d
    return res


def duree_de(grille_):
    return max(t + d for t, d, _ in grille_) - min(t for t, _, _ in grille_)


def broder(grille_, motif, plancher, valeur=0.5, force=0.5, tenue=1.0, creux=0.75, combien=9, laisser=False):
    """Un accompagnement : le motif (« 0 2 3 4 3 2 », rangs dans l'accord ; r : silence ; 0+3 : ensemble) se répète, en
    repartant à chaque accord. `creux` : la force des notes qui ne tombent pas sur un temps. `laisser` : les notes sonnent
    jusqu'à l'accord suivant."""
    rangs = motif.split()
    res = []
    for t, d, a in grille_:
        pile = a.pile(plancher, combien)
        for k in range(int(round(d / valeur))):
            mot = rangs[k % len(rangs)]
            if mot == "r":
                continue
            for r in mot.split("+"):
                piquee = r.endswith("^")
                h = pile[min(int(r.rstrip("^")), len(pile) - 1)]
                duree = (d - k * valeur) if laisser else valeur * tenue
                sur = abs(k * valeur - round(k * valeur)) < 1e-6
                res.append(Note(t + k * valeur, duree * (0.4 if piquee else 1.0), h, force * (1.0 if k == 0 else 0.88 if sur else creux), "^" if piquee else ""))
    return res


def plaquer(grille_, plancher, combien=3, force=0.45, part=0.98, saut=0):
    """Des accords tenus ; chaque voix prend la note la plus proche de celle qu'elle quitte."""
    res, avant = [], None
    for t, d, a in grille_:
        pile = a.pile(plancher, combien + 5, depuis_la_basse=False)
        if avant is None:
            choix = pile[saut:saut + combien]
        else:
            choix = []
            for h in avant:
                libres = [p for p in pile if p not in choix] or pile
                choix.append(min(libres, key=lambda p: (abs(p - h), p)))
            choix.sort()
        avant = choix
        res += [Note(t, d * part, h, force) for h in choix]
    return res


def frapper(motif, fois=1, valeur=0.5, force=0.6, debut=0.0):
    """Un rythme : « D.t.d.t. ». Une majuscule frappe plus fort ; la lettre choisit le coup (voir lutherie.py)."""
    motif = motif.replace(" ", "").replace("|", "")
    return [Note(debut + (k + r * len(motif)) * valeur, valeur, 60, force * (1.0 if c.isupper() else 0.62), c.lower())
            for r in range(fois) for k, c in enumerate(motif) if c != "."]


def controler(titre, melodie, grille_):
    """Dit où une note longue frotte contre l'accord : une seconde ou une septième tenue sur un temps fort."""
    alertes = []
    for n in melodie:
        if n.d < 0.95:
            continue
        for t, d, a in grille_:
            if t - 1e-6 <= n.t < t + d - 1e-6:
                r = int(round(n.h)) % 12
                if r not in a.tons and any((r - x) % 12 in (1, 11) for x in a.tons):
                    alertes.append("mesure %.2f : %s tenu sur %s" % (n.t, "do do# ré ré# mi fa fa# sol sol# la la# si".split()[r], a.nom))
    if alertes:
        print("  %s : %s" % (titre, " ; ".join(alertes)))
    return alertes
