#!/usr/bin/env python3
"""Compile les invitations : outils/gens/soirees/*.txt vers donnees/logis.json.

Un ami qui reçoit, c'est un fichier : le carton, ce qu'il dit pour inviter, à travers la porte, au retour, à table, au
réveil, puis la soirée elle-même, une petite pièce à plusieurs voix (voir LISEZ_MOI.txt, « Les soirées »).

Le fichier _communs.txt n'est pas une soirée : ce sont les phrases du narrateur (portes closes, rêves, pages d'Achille).

    python3 outils/gens/soirees.py              écrit donnees/logis.json et le bilan
    python3 outils/gens/soirees.py --jouer id   déroule une soirée au hasard des réponses, pour la relire
"""
import collections
import glob
import json
import os
import random
import re
import sys

ICI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ICI)
import compiler  # noqa: E402

PROJET = compiler.PROJET
HUMEURS = "neutre gaie joie colere severe tristesse surprise peur malice las inquiet curieux douleur sonne tendresse".split()
GESTES = ("applaudir bras_croises col content expliquer hausser mains mains_hanches parler pointer regarder_autour reverence rire saluer servir siffler "
          "surpris tamponner telephone tendre").split()
# Ceux qui parlent sans être un habitant : clé -> nom affiché, qui est aussi celui de sa voix (outils/voix/fabriquer_voix.py).
AUTRES = {"rene": "René", "cave": "Une voix, dans la cave"}
RUBRIQUES = {"invitation", "porte", "retour", "repas", "matin", "scene", "vers", "pigeons", "barre", "rythme"}
TESTS = {"dit": 3, "fait": 2, "secret": 2, "trahi": 2, "marque": 2, "jeu": 2, "balance": 2}
ORDRES = {"place": 1, "son": 1, "marque": 1, "lien": 2, "sortent": 0, "sort": 1, "entrent": 0, "entre": 1, "don": 1, "jeu": 1, "objet": 2, "vers": 1, "note": 1, "feuille": 1,
          "balance": 0, "renouer": 3, "applaudir": 0, "calme": 0, "derive": 0, "accoste": 0, "maurice": 0, "nuee": 0}

erreurs = compiler.erreurs


def ligne_dite(ou, texte, gens):
    """« qui humeur geste ?condition: Texte » vers {"q", "t", "h", "g", "si"}."""
    tete, deux, dit = texte.partition(": ")
    c = tete.split()
    if not deux or not c:
        erreurs.append(ou + " : réplique sans « qui: »")
        return None
    n = {"q": c[0], "t": compiler.propre(dit)}
    if c[0] != "*" and c[0] not in AUTRES and c[0] not in gens:
        erreurs.append("%s : qui est « %s » ?" % (ou, c[0]))
    for mot in c[1:]:
        if mot.startswith("?"):
            n.setdefault("si", []).append(condition(ou, mot[1:], gens))
        elif mot in HUMEURS:
            n["h"] = mot
        elif mot in GESTES:
            n["g"] = mot
        else:
            erreurs.append("%s : « %s » n'est ni une humeur ni un geste" % (ou, mot))
    return n


def condition(ou, mot, gens):
    c = mot.lstrip("!").split(":")
    if TESTS.get(c[0]) != len(c):
        erreurs.append("%s : condition inconnue « %s »" % (ou, mot))
    elif c[0] == "fait" and c[1] not in compiler.FAITS:
        erreurs.append("%s : fait inconnu « %s »" % (ou, mot))
    elif c[0] in ("dit", "secret", "trahi") and c[1] not in gens:
        erreurs.append("%s : habitant inconnu « %s »" % (ou, mot))
    elif c[0] == "dit" and c[2] not in [r["cle"] for q in ("question", "question2") for r in gens[c[1]]["dit"].get(q, {"r": []})["r"]]:
        erreurs.append("%s : %s n'a pas cette réponse « %s »" % (ou, c[1], mot))
    elif c[0] == "secret" and "secret" not in gens[c[1]]["dit"]:
        erreurs.append("%s : %s n'a pas de secret" % (ou, c[1]))
    return mot


def lire(chemin, gens):
    s, rubrique, label = None, None, None
    for n, ligne in enumerate(open(chemin, encoding="utf-8"), 1):
        ou = "%s:%d" % (os.path.basename(chemin), n)
        ligne = ligne.strip()
        if not ligne or ligne.startswith("#"):
            continue
        if ligne.startswith("@"):
            c = [x.strip() for x in ligne[1:].split("|")]
            s = {"hote": c[0], "salle": c[1], "titre": c[2], "seuil": int(c[3]) if c[3].isdigit() else c[3], "chez": c[4], "invites": [], "porte": [], "retour": [], "repas": [], "matin": [],
                 "invitation": {"dit": [], "roi": []}, "scene": {}, "ordre": [], "nom": os.path.splitext(os.path.basename(chemin))[0]}
            continue
        if ligne.startswith("["):
            rubrique = ligne.strip("[]")
            if rubrique not in RUBRIQUES:
                erreurs.append(ou + " : rubrique inconnue " + rubrique)
            continue
        if rubrique is None:
            code, _, reste = ligne.partition(" ")
            if code == "invites":
                s["invites"] = reste.split()
            elif code == "adresse":
                s["adresse"] = compiler.propre(reste)
            elif code == "carton":
                s["carton"] = compiler.bulles(reste)
            elif code == "sonnette":
                s["sonnette"] = reste
            else:
                erreurs.append(ou + " : en-tête inconnu " + code)
        elif rubrique == "invitation":
            if ligne.startswith(">"):
                roi, _, rep = ligne[1:].partition(" = ")
                s["invitation"]["roi"].append({"t": compiler.propre(roi), "rep": ligne_dite(ou, rep, gens)})
            else:
                s["invitation"]["dit"].append(ligne_dite(ou, ligne, gens))
        elif rubrique in ("porte", "retour", "repas", "matin"):
            s[rubrique].append(ligne_dite(ou, ligne, gens))
        elif rubrique == "vers":
            cle, _, t = ligne.partition(": ")
            s.setdefault("vers", {})[cle] = compiler.propre(t)
        elif rubrique in ("pigeons", "barre", "rythme"):
            cle, _, t = ligne.partition(" ")
            r = ligne_dite(ou, t, gens)
            r["ou" if rubrique == "pigeons" else "a"] = cle if rubrique == "pigeons" else float(cle)
            s.setdefault(rubrique, []).append(r)
        elif ligne.startswith("=="):
            label = ligne.strip("= ")
            if label in s["scene"]:
                erreurs.append(ou + " : étiquette en double " + label)
            s["scene"][label] = []
            s["ordre"].append(label)
        else:
            s["scene"][label].append(une_etape(ou, ligne, s, gens))
    s["ou"] = os.path.basename(chemin)
    return s


def une_etape(ou, ligne, s, gens):
    if ligne.startswith(">"):
        m = re.match(r"> (.+?)((?: (?:\+\w+|\?\S+))*) -> (\w+)$", ligne)
        if not m:
            erreurs.append(ou + " : choix mal écrit")
            return {}
        c = {"c": compiler.propre(m[1]), "v": m[3]}
        for mot in m[2].split():
            if mot[0] == "+":
                c.setdefault("m", []).append(mot[1:])
            else:
                c.setdefault("si", []).append(condition(ou, mot[1:], gens))
        return c
    if ligne.startswith("->"):
        return {"v": ligne[2:].strip()}
    if ligne.startswith("? "):
        m = re.match(r"\? (\S+) -> (\w+)$", ligne)
        if not m:
            erreurs.append(ou + " : aiguillage mal écrit")
            return {}
        return {"v": m[2], "si": [condition(ou, m[1], gens)]}
    if ligne.startswith("! "):
        e = ligne[2:].split()
        if e[0] not in ORDRES or len(e) - 1 < ORDRES[e[0]]:
            erreurs.append("%s : ordre inconnu ou incomplet « %s »" % (ou, ligne))
        if e[0] in ("sort", "entre", "sortent", "entrent"):
            for q in e[1:]:
                if q not in s["invites"]:
                    erreurs.append("%s : %s n'est pas invité" % (ou, q))
        if e[0] == "vers" and e[1] not in s.get("vers", {}):
            erreurs.append("%s : vers inconnu %s" % (ou, e[1]))
        return {"e": e}
    return ligne_dite(ou, ligne, gens) or {}


def toutes_les_repliques(s):
    """[(qui, texte, où)] : tout ce qui se dit à voix haute dans cette maison."""
    sortie = []

    def met(n, ou):
        if n and n.get("t") and n["q"] != "*":
            sortie.append((n["q"], n["t"], "%s, %s" % (s["nom"], ou)))
    for n in s["invitation"]["dit"] + [r["rep"] for r in s["invitation"]["roi"]]:
        met(n, "invitation")
    for cle in ("porte", "retour", "repas", "matin", "pigeons", "barre", "rythme"):
        for n in s.get(cle, []):
            met(n, cle)
    for label, etapes in s["scene"].items():
        for n in etapes:
            if "q" in n:
                met(n, label)
    return sortie


def verifier(soirees, gens):
    vues, marques = {}, {}
    for g in gens.values():
        for qui, t, ou in compiler.phrases(g):
            vues[t] = ou
            marques[(qui, compiler.empreinte(t))] = t
    muettes = []
    for s in soirees:
        for label, etapes in s["scene"].items():
            for n in etapes:
                if n.get("q") == "*":
                    muettes.append((n["t"], "%s, %s" % (s["nom"], label)))
                if "v" in n and n["v"] not in s["scene"]:
                    erreurs.append("%s, %s : étiquette inconnue %s" % (s["nom"], label, n["v"]))
                if "c" in n:
                    if len(n["c"]) > compiler.LONG_ROI:
                        erreurs.append("%s : choix de %d signes : %s" % (s["nom"], len(n["c"]), n["c"]))
                    if re.search(r"[0-9—–]", n["c"]):
                        erreurs.append("%s : chiffre ou tiret long : %s" % (s["nom"], n["c"]))
        for q in s["invites"] + [s["hote"]]:
            if q not in gens:
                erreurs.append("%s : invité inconnu %s" % (s["nom"], q))
        # Tout ce qui est écrit doit pouvoir s'entendre : une étiquette où rien ne mène est un oubli.
        vers = {n["v"] for e in s["scene"].values() for n in e if "v" in n}
        for i, label in enumerate(s["ordre"][1:]):
            avant = s["scene"][s["ordre"][i]]
            coule = not (avant and "v" in avant[-1] and "si" not in avant[-1])
            if avant and "c" in avant[-1]:
                coule = False
            if not coule and label not in vers:
                erreurs.append("%s : rien ne mène à « %s »" % (s["nom"], label))
    for qui, t, ou in [x for s in soirees for x in toutes_les_repliques(s)] + [("*", t, ou) for t, ou in muettes]:
        if len(t) > compiler.LONG + (22 if qui == "*" else 0):
            erreurs.append("%s : %d signes : %s" % (ou, len(t), t))
        if re.search(r"[0-9—–]", t):
            erreurs.append("%s : chiffre ou tiret long : %s" % (ou, t))
        if not re.search(r"[.!?…»]$", t):
            erreurs.append("%s : pas de point final : %s" % (ou, t))
        for interdit in ("belladone", "putain", "merde"):
            if interdit in t.lower():
                erreurs.append("%s : mot refusé : %s" % (ou, t))
        if t in vues:
            erreurs.append("%s : déjà dit (%s) : %s" % (ou, vues[t], t))
        vues[t] = ou
        cle = (qui, compiler.empreinte(t))
        if qui != "*" and cle in marques:
            erreurs.append("%s : même empreinte : %s | %s" % (ou, t, marques[cle]))
        marques[cle] = t


def lire_communs():
    """{rubrique: [phrases]} : ce que dit le narrateur, sans voix, hors des soirées."""
    sortie, rubrique, vues = {}, None, set()
    for n, ligne in enumerate(open(os.path.join(ICI, "soirees", "_communs.txt"), encoding="utf-8"), 1):
        ligne = ligne.strip()
        if not ligne or ligne.startswith("#"):
            continue
        if ligne.startswith("["):
            rubrique = ligne.strip("[]")
            sortie[rubrique] = []
            continue
        t = compiler.propre(ligne)
        if len(t) > 190 or not re.search(r"[.!?…»]$", t) or t in vues or "belladone" in t.lower():
            erreurs.append("_communs.txt:%d : trop long, redite, mot refusé ou pas de point final : %s" % (n, t))
        vues.add(t)
        sortie[rubrique].append(t)
    return sortie


def vrai(mots, etat):
    return all((etat["tirage"](m.lstrip("!")) != m.startswith("!")) for m in mots)


def jouer(s, graine):
    """Déroule la soirée en répondant au hasard ; rend la liste de ce qui s'est dit."""
    alea = random.Random(graine)
    memoire, marques, balance, jeu = {}, set(), collections.Counter(), [0]

    def tirage(m):
        c = m.split(":")
        if c[0] == "marque":
            return c[1] in marques
        if c[0] == "jeu":
            return str(jeu[0]) == c[1]
        if c[0] == "balance":
            ecart = balance["ginette"] - balance["paulette"]
            return {"egal": ecart == 0, "ginette": ecart > 0, "paulette": ecart < 0}[c[1]]
        return memoire.setdefault(m, alea.random() < 0.5)
    etat = {"tirage": tirage}
    dits, label, i, pas = [], s["ordre"][0], 0, 0
    while label is not None and pas < 2000:
        pas += 1
        etapes = s["scene"][label]
        if i >= len(etapes):
            k = s["ordre"].index(label) + 1
            label, i = (s["ordre"][k] if k < len(s["ordre"]) else None), 0
            continue
        n = etapes[i]
        i += 1
        if "c" in n:
            choix = [n]
            while i < len(etapes) and "c" in etapes[i]:
                choix.append(etapes[i])
                i += 1
            choix = [c for c in choix if vrai(c.get("si", []), etat)]
            if not choix:
                erreurs.append("%s, %s : aucun choix possible" % (s["nom"], label))
                return dits
            c = alea.choice(choix)
            dits.append(("  roi", " / ".join(x["c"] for x in choix) + "   =>  " + c["c"]))
            marques.update(c.get("m", []))
            label, i = c["v"], 0
        elif not vrai(n.get("si", []), etat):
            continue
        elif "v" in n:
            label, i = n["v"], 0
        elif "e" in n:
            e = n["e"]
            if e[0] == "marque":
                marques.add(e[1])
            elif e[0] == "jeu":
                jeu[0] = alea.randint(0, 3)
            elif e[0] == "balance" and len(e) > 2:
                balance[e[1]] += int(e[2])
            dits.append(("  !", " ".join(e)))
        elif "q" in n:
            dits.append((n["q"], n["t"]))
    if pas >= 2000:
        erreurs.append("%s : la soirée tourne en rond" % s["nom"])
    return dits


def charger(gens=None):
    """Toutes les soirées, sans rien écrire : la fabrique des voix s'en sert."""
    if gens is None:
        gens = {}
        for chemin in sorted(glob.glob(os.path.join(ICI, "textes", "*.txt"))):
            compiler.lire(chemin, gens)
    return [lire(c, gens) for c in sorted(glob.glob(os.path.join(ICI, "soirees", "[a-z]*.txt")))]


def main():
    gens = {}
    for chemin in sorted(glob.glob(os.path.join(ICI, "textes", "*.txt"))):
        compiler.lire(chemin, gens)
    soirees = charger(gens)
    verifier(soirees, gens)
    if "--jouer" in sys.argv:
        k = sys.argv.index("--jouer") + 1
        s = [x for x in soirees if x["nom"] == sys.argv[k]][0]
        for qui, t in jouer(s, sys.argv[k + 1] if len(sys.argv) > k + 1 else 1):
            print("%-10s %s" % (qui, t))
        return
    communs = lire_communs()
    durees = {}
    for s in soirees:
        longueurs = [sum(1 for q, _ in jouer(s, g) if not q.startswith("  ")) for g in range(300)]
        durees[s["nom"]] = (min(longueurs), sum(longueurs) // len(longueurs), max(longueurs))
    for e in dict.fromkeys(erreurs):
        print("ERREUR", e)
    total = 0
    for s in soirees:
        n = len(toutes_les_repliques(s))
        total += n
        print("%-10s %3d répliques avec voix, soirée de %d à %d bulles (%d en moyenne)" % (s["nom"], n, durees[s["nom"]][0], durees[s["nom"]][2], durees[s["nom"]][1]))
    print("%d soirées, %d répliques, %d erreurs" % (len(soirees), total, len(set(erreurs))))
    if erreurs:
        sys.exit(1)
    sortie = {}
    for s in soirees:
        s.pop("ou")
        sortie[s.pop("nom")] = s
    with open(os.path.join(PROJET, "donnees", "logis.json"), "w", encoding="utf-8") as f:
        json.dump({"_": "Fabriqué par outils/gens/soirees.py depuis outils/gens/soirees : ne pas modifier à la main.", "logis": sortie, "communs": communs}, f, ensure_ascii=False, separators=(",", ":"))
        f.write("\n")


if __name__ == "__main__":
    main()
