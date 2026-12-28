#!/usr/bin/env python3
"""Compile les habitants d'Angers : outils/gens/textes/*.txt vers donnees/gens.json.

Un habitant, c'est une cinquantaine de lignes. Un code au début de chaque ligne dit à quoi elle sert (voir LISEZ_MOI.txt).
« / » sépare les bulles qui se suivent, ou les variantes d'un bonjour. Le jeu ne redit jamais une phrase : la même phrase
deux fois chez la même personne est donc une erreur, tout comme un ami qui n'existe pas ou une phrase trop longue.

    python3 outils/gens/compiler.py            écrit donnees/gens.json et le bilan
    python3 outils/gens/compiler.py --voir id  montre tout ce que dit une personne
"""
import collections
import glob
import hashlib
import json
import os
import re
import sys

ICI = os.path.dirname(os.path.abspath(__file__))
PROJET = os.path.dirname(os.path.dirname(ICI))
LONG = 158          # une bulle doit tenir sur trois lignes au téléphone
LONG_ROI = 84       # et un choix sur une seule
LONG_REDIT = 150    # un secret que le roi répète (« Entre nous : <nom> <le secret en court> ») tient sur deux

LIEUX = {
    "ralliement": (300, -60), "theatre": (287, -40), "impasse": (317, -190), "chateau": (-225, 120), "statue": (-172, 150), "academie": (-203, 234),
    "gare": (-28, 625), "cathedrale": (62, 10), "saint_aubin": (190, 180), "foch": (430, 215), "haras": (300, 376), "lices": (80, 382), "maine": (-205, -60),
    "beaurepaire": (-225, -354), "doutre": (-408, -500), "quai": (-760, -215), "moliere": (27, -397), "mairie": (712, -130), "mendes": (780, -290),
    "leroy": (529, 646), "lafayette": (99, 1067), "strasbourg": (153, 1485), "jean_vilar": (-473, 2834), "roseraie": (130, 2940), "madeleine": (1486, 1225),
    "justices": (2237, 1910), "athletis": (2076, 3224), "ponts_de_ce": (2270, 4980), "loire": (2451, 5800), "louet": (2419, 6455), "erigne": (1950, 7690),
    "murs": (1440, 7618), "roche": (955, 7765), "fontenelle": (2033, 7257),
}

FAITS = ("vol voiture impot coup ecorcheurs detrousse prison evasion guignolet aumone poubelle malaise chute grimpe sommet papiers clovis theatre "
         "cadeau facteur fraude deguisement jumelles bavard soiree squat slip peche grelot conteur orgue tram_z syndicat").split()
CIELS = ("pluie nuit soir soleil matin").split()
TRAITS = ("bavard rancune coeur mefiance humour").split()
SERVICES = ("manger boire argent soin ticket cache temoin habit").split()
# Un nom de code par sorte de ligne ; ceux de VARIANTES se lisent « une variante / une autre ».
UNIQUES = {"1": "premiere", "n": "presente", "t": "tort", "p": "pardon", "w": "contradiction", "tr": "trahi", "cf": "confiance", "sr": "secret_recu", "ni": "nie", "av": "avoue"}
VARIANTES = {"b": "bonjour", "a": "ami", "x": "froid", "d": "adieu"}
PAR_CLE = {"v": "avis", "s": "source", "f": "faits", "f+": "exagere", "h": "habit", "m": "ciel", "q": "quete"}

POSTES = os.path.join(ICI, "postes.json")      # où se tient chacun de ceux qui ont une place à eux (poser_postes.py)

erreurs, avis_ = [], []


def empreinte(texte):
    """La même que Cerveau.empreinte() dans le jeu : le début du md5."""
    return hashlib.md5(texte.encode("utf-8")).hexdigest()[:5]


def propre(texte):
    """Une seule espace, l'apostrophe droite comme dans tout le jeu."""
    texte = re.sub(r"\s+", " ", texte.strip()).replace("’", "'").replace("...", "…")
    return texte


def bulles(texte):
    return [propre(b) for b in texte.split(" / ") if b.strip()]


def lire(chemin, gens):
    qui = None
    question = None
    for n, ligne in enumerate(open(chemin, encoding="utf-8"), 1):
        ou = "%s:%d" % (os.path.basename(chemin), n)
        ligne = ligne.rstrip("\n")
        if not ligne.strip() or ligne.lstrip().startswith("#"):
            continue
        if ligne.startswith("@"):
            c = [x.strip() for x in ligne[1:].split("|")]
            if len(c) != 5:
                erreurs.append(ou + " : en-tête à cinq parties attendu"); continue
            qui = {"id": c[0], "nom": propre(c[1]), "court": propre(c[2]), "allure": propre(c[3]), "genre": c[4], "lieux": [], "heures": "tout", "traits": {}, "aime": [], "deteste": [],
                   "bio": "", "liens": {}, "dit": {"rappel": {}, "avis": {}, "source": {}, "faits": {}, "exagere": {}, "habit": {}, "ciel": {}, "cadeau": {}, "episodes": [], "commissions": [], "apartes": []}, "ou": ou}
            if c[0] in gens:
                erreurs.append(ou + " : %s existe déjà" % c[0])
            gens[c[0]] = qui
            continue
        if ligne.startswith("+"):
            # La suite de quelqu'un qui existe déjà : ce qu'un ancien dit des nouveaux venus.
            qui = gens.get(ligne[1:].strip())
            if qui is None:
                erreurs.append(ou + " : suite de %s, qui n'existe pas encore" % ligne[1:].strip())
            continue
        if qui is None:
            erreurs.append(ou + " : ligne avant tout en-tête"); continue
        code, _, reste = ligne.strip().partition(" ")
        reste = reste.strip()
        d = qui["dit"]
        if code == "voix":
            c = reste.split()
            qui["voix"] = ["=", reste[1:].strip()] if c[0] == "=" else [c[0], float(c[1]), float(c[2])] + c[3:]
        elif code == "lieux":
            for l in reste.split():
                nom, _, r = l.partition(":")
                if nom not in LIEUX:
                    erreurs.append(ou + " : lieu inconnu " + nom); continue
                qui["lieux"].append([LIEUX[nom][0], LIEUX[nom][1], int(r or 180)])
        elif code == "poste":
            # « poste ici x z angle [haut] » : une place fixe (haut : debout sur un plancher, tant de mètres au-dessus du sol) ;
            # « poste metier fromager lices » : devant une vraie devanture de ce métier.
            c = reste.split()
            qui["poste"] = {"x": float(c[1]), "z": float(c[2]), "angle": float(c[3])} if c[0] == "ici" else {"metier": c[1], "pres": c[2]}
            if c[0] == "ici" and len(c) > 4:
                qui["poste"]["haut"] = float(c[4])
            if c[0] != "ici" and c[2] not in LIEUX:
                erreurs.append(ou + " : lieu inconnu " + c[2])
        elif code == "heures":
            qui["heures"] = reste
            if reste not in ("tout", "jour", "nuit"):
                erreurs.append(ou + " : heures inconnues")
        elif code == "traits":
            c = reste.split()
            qui["traits"] = {c[k]: int(c[k + 1]) for k in range(0, len(c), 2)}
            if sorted(qui["traits"]) != sorted(TRAITS):
                erreurs.append(ou + " : traits attendus " + " ".join(TRAITS))
        elif code in ("aime", "deteste"):
            qui[code] = reste.split()
        elif code == "bio":
            qui["bio"] = propre(reste)
        elif code == "lien":
            c = reste.split(" ", 2)
            qui["liens"][c[0]] = [int(c[1]), propre(c[2])]
        elif code in ("?", "?2"):
            question = {"q": bulles(reste), "r": []}
            d["question" if code == "?" else "question2"] = question
        elif code == "-":
            m = re.match(r"(\S+) ([+-]?\d+) (.+?) > (.+)$", reste)
            if not m or question is None:
                erreurs.append(ou + " : réponse mal écrite"); continue
            question["r"].append({"cle": m[1], "lien": int(m[2]), "roi": propre(m[3]), "dit": bulles(m[4])})
        elif code == "r":
            cle, _, t = reste.partition(" ")
            d["rappel"][cle] = bulles(t)
        elif code in ("e", "e!"):
            m = re.match(r"(.+?) > (.+?) # (.+?)(?: ~ (.+))?$", reste)
            if not m:
                erreurs.append(ou + " : épisode mal écrit"); continue
            ep = {"roi": propre(m[1]), "dit": bulles(m[2]), "note": propre(m[3])}
            if code == "e!":
                if not m[4]:
                    erreurs.append(ou + " : un secret se résume après « ~ »")
                ep["court"] = propre(m[4] or "")
                d["secret"] = ep
            else:
                d["episodes"].append(ep)
        elif code in ("g+", "g=", "g-", "gm"):
            d["cadeau"][{"g+": "aime", "g=": "bof", "g-": "deteste", "gm": "rappel"}[code]] = bulles(reste)
        elif code == "z":
            genre, _, t = reste.partition(" ")
            genre, _, quoi = genre.partition(":")
            if genre not in SERVICES:
                erreurs.append(ou + " : service inconnu " + genre)
            d["service"] = {"genre": genre, "quoi": quoi, "dit": bulles(t)}
        elif code == "z2":
            d["service2"] = bulles(reste)
        elif code == "c":
            m = re.match(r"(\S+) (.+?) = (.+?) > (.+?) < (.+)$", reste)
            if not m:
                erreurs.append(ou + " : commission mal écrite"); continue
            d["commissions"].append({"pour": m[1], "demande": bulles(m[2]), "roi": propre(m[3]), "reaction": bulles(m[4]), "retour": bulles(m[5])})
        elif code in ("fl", "tq"):
            m = re.match(r"(.+?) > (.+)$", reste)
            if not m:
                erreurs.append(ou + " : flatterie ou taquinerie sans « > »"); continue
            d["flatter" if code == "fl" else "taquiner"] = {"roi": propre(m[1]), "dit": bulles(m[2])}
        elif code == "o":
            m = re.match(r"(\S+) (.+?) / (.+)$", reste)
            if not m:
                erreurs.append(ou + " : aparté mal écrit"); continue
            d["apartes"].append({"avec": m[1], "soi": propre(m[2]), "autre": propre(m[3])})
        elif code in PAR_CLE:
            cle, _, t = reste.partition(" ")
            if cle in d.setdefault(PAR_CLE[code], {}):
                erreurs.append(ou + " : %s %s en double" % (code, cle))
            d[PAR_CLE[code]][cle] = bulles(t)
        elif code in VARIANTES:
            d.setdefault(VARIANTES[code], []).extend(bulles(reste))
        elif code in UNIQUES:
            d[UNIQUES[code]] = bulles(reste)
        else:
            erreurs.append(ou + " : code inconnu « %s »" % code)


def phrases(g):
    """Tout ce que dit une personne avec sa voix : [(texte, sorte)] ; ce qui est dit par une autre est rendu à celle-ci."""
    d = g["dit"]
    sortie = []

    def met(quoi, ou, voix=None):
        for t in ([quoi] if isinstance(quoi, str) else quoi):
            if t != "…":        # un silence ne se dit pas
                sortie.append((voix or g["id"], t, ou))
    for cle in list(UNIQUES.values()) + list(VARIANTES.values()) + ["service2"]:
        met(d.get(cle, []), cle)
    for cle in ("question", "question2"):
        if cle in d:
            met(d[cle]["q"], cle)
            for r in d[cle]["r"]:
                met(r["dit"], cle)
    for cle in ("rappel", "avis", "source", "faits", "exagere", "habit", "ciel", "cadeau", "quete"):
        for k, v in d.get(cle, {}).items():
            met(v, cle + " " + k)
    for ep in d["episodes"] + ([d["secret"]] if "secret" in d else []):
        met(ep["dit"], "épisode")
    if "service" in d:
        met(d["service"]["dit"], "service")
    for c in d["commissions"]:
        met(c["demande"], "commission"); met(c["reaction"], "commission", c["pour"]); met(c["retour"], "commission")
    for cle in ("flatter", "taquiner"):
        if cle in d:
            met(d[cle]["dit"], cle)
    for o in d["apartes"]:
        met(o["soi"], "aparté"); met(o["autre"], "aparté", o["avec"])
    return sortie


def choix_du_roi(g):
    d = g["dit"]
    c = [r["roi"] for q in ("question", "question2") if q in d for r in d[q]["r"]]
    c += [e["roi"] for e in d["episodes"]] + ([d["secret"]["roi"]] if "secret" in d else [])
    return c + [x["roi"] for x in d["commissions"]] + [d[k]["roi"] for k in ("flatter", "taquiner") if k in d]


def verifier(gens, articles):
    toutes = collections.defaultdict(list)
    for g in gens.values():
        for qui, t, ou in phrases(g):
            toutes[qui].append((t, "%s (%s)" % (g["id"], ou)))
    vues = {}
    suites = collections.defaultdict(set)
    for qui, liste in toutes.items():
        if qui not in gens:
            erreurs.append("%s parle sans exister : %s" % (qui, liste[0][1])); continue
        marques = {}
        for t, ou in liste:
            if len(t) > LONG:
                erreurs.append("%s : %d caractères : %s" % (ou, len(t), t))
            if re.search(r"[0-9—–]", t):
                erreurs.append("%s : chiffre ou tiret long : %s" % (ou, t))
            if not re.search(r"[.!?…»]$", t):
                erreurs.append("%s : pas de point final : %s" % (ou, t))
            for interdit in ("belladone", "putain", "merde"):
                if interdit in t.lower():
                    erreurs.append("%s : mot refusé : %s" % (ou, t))
            m = empreinte(t)
            if m in marques:
                erreurs.append("%s : même phrase ou même empreinte : %s | %s" % (ou, t, marques[m]))
            marques[m] = t
            if t in vues:
                erreurs.append("%s : déjà dit par %s : %s" % (ou, vues[t], t))
            vues[t] = ou
            mots = re.findall(r"[\wà-öø-ÿœ]+", t.lower())
            for k in range(len(mots) - 5):
                suites[" ".join(mots[k:k + 6])].add(t)
    for s, ts in suites.items():
        if len(ts) > 1:
            avis_.append("formule reprise : « %s » : %s" % (s, " | ".join(sorted(ts))[:230]))
    roi = collections.Counter()
    formules = json.load(open(os.path.join(PROJET, "donnees", "causeries.json"), encoding="utf-8"))
    redites = formules["roi"]["secret"] + formules["roi_tu"]["secret"]
    for g in gens.values():
        d = g["dit"]
        i = g["id"]
        for t in choix_du_roi(g):
            roi[t] += 1
            if len(t) > LONG_ROI:
                erreurs.append("%s : choix du roi de %d caractères : %s" % (i, len(t), t))
            if re.search(r"[0-9—–]", t):
                erreurs.append("%s : chiffre ou tiret long dans un choix : %s" % (i, t))
        if "secret" in d:
            # Le roi le répète avec ses propres formules (donnees/causeries.json) : la plus longue doit encore tenir.
            court = d["secret"]["court"]
            n = max(len("« %s »" % m.replace("{court}", g["court"]).replace("{secret?}", court.rstrip(".") + " ?").replace("{secret}", court)) for m in redites)
            if n > LONG_REDIT:
                erreurs.append("%s : secret trop long à répéter, %d caractères avec la formule du roi (%d au plus) : %s" % (i, n, LONG_REDIT, court))
        for l in g["liens"]:
            if l not in gens:
                erreurs.append("%s connaît %s, qui n'existe pas" % (i, l))
            elif i not in gens[l]["liens"]:
                erreurs.append("%s connaît %s, mais %s ne connaît pas %s" % (i, l, l, i))
        for cle in ("avis", "source"):
            for k in d[cle]:
                if k not in g["liens"]:
                    erreurs.append("%s : %s sur %s, qui n'est pas dans ses liens" % (i, cle, k))
            for k in g["liens"]:
                if k not in d[cle]:
                    avis_.append("%s : pas de « %s » pour %s" % (i, cle, k))
        for k in list(d["faits"]) + list(d["exagere"]):
            if k not in FAITS:
                erreurs.append("%s : fait inconnu %s" % (i, k))
        for k in d["ciel"]:
            if k not in CIELS:
                erreurs.append("%s : ciel inconnu %s" % (i, k))
        for a in g["aime"] + g["deteste"] + list(d["habit"]) + ([d["service"]["quoi"]] if d.get("service", {}).get("quoi") else []):
            if a not in articles:
                erreurs.append("%s : article inconnu %s" % (i, a))
        for a in d["habit"]:
            if a in articles and not articles[a].get("place"):
                erreurs.append("%s : %s ne se porte pas" % (i, a))
        for c in d["commissions"]:
            if c["pour"] not in g["liens"]:
                erreurs.append("%s : commission pour %s, hors de ses liens" % (i, c["pour"]))
        for o in d["apartes"]:
            if o["avec"] not in g["liens"]:
                erreurs.append("%s : aparté avec %s, hors de ses liens" % (i, o["avec"]))
        for q in ("question", "question2"):
            if q in d:
                if len(d[q]["r"]) != 3:
                    erreurs.append("%s : %s a %d réponses au lieu de 3" % (i, q, len(d[q]["r"])))
                for r in d[q]["r"]:
                    if r["cle"] not in d["rappel"]:
                        erreurs.append("%s : pas de rappel pour la réponse %s" % (i, r["cle"]))
        if "question" in d and sorted(r["cle"] for r in d["question"]["r"]) != ["acteur", "perdu", "roi"]:
            erreurs.append("%s : la première question attend roi, acteur, perdu" % i)
        for cle in ("bonjour", "adieu"):
            if len(d.get(cle, [])) < 3:
                erreurs.append("%s : moins de trois « %s »" % (i, cle))
        for cle in ("tort", "pardon", "contradiction", "nie", "avoue", "secret", "flatter", "taquiner", "question2"):
            if cle not in d:
                erreurs.append("%s : il manque « %s »" % (i, cle))
        for cle in ("aime", "bof", "deteste", "rappel"):
            if cle not in d["cadeau"]:
                erreurs.append("%s : il manque le cadeau « %s »" % (i, cle))
        if len(d["episodes"]) < 3 or len(d["faits"]) < 3 or not g["traits"] or "voix" not in g:
            erreurs.append("%s : fiche incomplète (épisodes, faits, traits ou voix)" % i)
    for t, n in roi.items():
        if n > 1:
            avis_.append("choix du roi repris %d fois : %s" % (n, t))
    return toutes


def poser(gens):
    """Ceux qui ont une place à eux : devant leur boutique (postes.json, écrit par poser_postes.py), ou là où le texte le dit."""
    places = json.load(open(POSTES, encoding="utf-8")) if os.path.exists(POSTES) else None
    for g in gens.values():
        p = g.get("poste")
        if p is None:
            continue
        if "metier" in p:
            if places is None or g["id"] not in places:
                (avis_ if places is None else erreurs).append("%s : pas encore de place devant une devanture (poser_postes.py)" % g["id"])
                del g["poste"]
                continue
            p = g["poste"] = places[g["id"]]
        if not g["lieux"]:
            g["lieux"] = [[round(p["x"]), round(p["z"]), 60]]


def main():
    gens = {}
    for chemin in sorted(glob.glob(os.path.join(ICI, "textes", "*.txt"))):
        lire(chemin, gens)
    poser(gens)
    articles = json.load(open(os.path.join(PROJET, "donnees", "survie.json"), encoding="utf-8"))["articles"]
    toutes = verifier(gens, articles)
    if "--voir" in sys.argv:
        for t, ou in toutes[sys.argv[sys.argv.index("--voir") + 1]]:
            print("%-28s %s" % (ou, t))
        return
    for e in erreurs:
        print("ERREUR", e)
    for a in avis_ if "--avis" in sys.argv else []:
        print("avis  ", a)
    n = sum(len(v) for v in toutes.values())
    car = sum(len(t) for v in toutes.values() for t, _ in v)
    print("%d habitants, %d phrases, %d caractères, %d erreurs, %d avis" % (len(gens), n, car, len(erreurs), len(avis_)))
    if erreurs and "--force" not in sys.argv:
        sys.exit(1)
    for g in gens.values():
        g.pop("ou")
    with open(os.path.join(PROJET, "donnees", "gens.json"), "w", encoding="utf-8") as f:
        json.dump({"_": "Fabriqué par outils/gens/compiler.py depuis outils/gens/textes : ne pas modifier à la main.", "gens": gens}, f, ensure_ascii=False, separators=(",", ":"))
        f.write("\n")


if __name__ == "__main__":
    main()
