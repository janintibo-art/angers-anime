#!/usr/bin/env python3
"""Rassemble les textes du dessous dans donnees/dessous.json : python3 outils/dessous/textes.py .

textes_gens.py : les scènes et les conversations. textes_lieux.py : les lieux, les choses, le journal. textes_fonds.py : tout
ce qui se passe au fond des ardoisières. On vérifie en passant
que rien n'est écrit deux fois, que chaque réponse mène quelque part et que la typographie est celle du jeu."""
import json
import os
import re
import sys

import textes_fonds as F
import textes_gens as G
import textes_lieux as L

ICI = sys.argv[1] if len(sys.argv) > 1 else "."
vus = {}


def relire(texte, ou):
    assert "’" not in texte and "\u00a0" not in texte and "\u202f" not in texte, "%s : apostrophe ou espace à corriger dans « %s »" % (ou, texte)
    assert "—" not in texte and " – " not in texte, "%s : tiret long dans « %s »" % (ou, texte)
    assert texte not in vus, "%s et %s : « %s »" % (ou, vus[texte], texte)
    assert not re.search(r"[^ «(…]\?|[^ «(…?!]!|[a-zé];", texte.replace("?!", "?")), "%s : espace manquante dans « %s »" % (ou, texte)
    if texte and texte != "…":
        vus[texte] = ou
    return texte


def noeuds(nom, scene, prefixe=""):
    """Une suite de répliques → les nœuds de dialogue.gd."""
    cles = [prefixe + (o[2].get("nom", "") if len(o) > 2 and "nom" in o[2] else "r%d" % k) for k, o in enumerate(scene)]
    res = {}
    for k, o in enumerate(scene):
        qui, texte, opt = o[0], o[1], (o[2] if len(o) > 2 else {})
        n = {"qui": qui, "texte": texte}
        if not prefixe:
            relire(texte, nom)
        if qui == "" and texte:
            n["muet"] = True
        if "choix" in opt:
            n["texte"] = texte or "…"
            n["choix"] = [{"texte": r, "vers": v} for r, v in opt["choix"]]
        else:
            suite = opt["suite"] if "suite" in opt else (cles[k + 1] if k + 1 < len(cles) else "")
            if suite:
                n["suite"] = suite if suite.startswith(prefixe) else prefixe + suite
        for c in ("humeur", "effets", "autres"):
            if c in opt:
                n[c] = opt[c]
        for a in opt.get("autres", []):
            relire(a, nom)
        res[cles[k]] = n
    for n in res.values():
        for c in n.get("choix", []):
            if c["vers"].startswith("@"):
                autre, noeud = c["vers"][1:].split(".")
                res = {**res, **noeuds(autre, G.SCENES[autre], autre + "/")}
                c["vers"] = autre + "/" + noeud
            elif prefixe and not c["vers"].startswith(prefixe):
                c["vers"] = prefixe + c["vers"]
    for n in res.values():
        for v in [c["vers"] for c in n.get("choix", [])] + ([n["suite"]] if n.get("suite") else []):
            assert v in res, "%s : « %s » ne mène nulle part" % (nom, v)
    return {"debut": cles[0], "noeuds": res} if not prefixe else res


def liste(l, ou):
    return [relire(t, ou) for t in l]


def reunir():
    """Les Fonds rejoignent le reste : mêmes tiroirs, et aucun nom ne sert deux fois."""
    for nom, tiroir, ajout in (("scène", G.SCENES, F.SCENES), ("conversation", G.CAUSERIES, F.CAUSERIES), ("silence", G.SILENCES, F.SILENCES), ("lieu", L.LIEUX, F.LIEUX), ("indice", L.INDICES, F.INDICES),
                               ("effet", L.EFFETS, F.EFFETS)):
        double = set(tiroir) & set(ajout)
        assert not double, "%s en double : %s" % (nom, ", ".join(double))
        tiroir.update(ajout)


def main():
    reunir()
    d = {"_": "Fabriqué par outils/dessous/textes.py : ne pas modifier à la main."}
    d["scenes"] = {n: noeuds(n, s) for n, s in G.SCENES.items()}
    d["causeries"] = {q: [noeuds("%s %d" % (q, k), s) for k, s in enumerate(l)] for q, l in G.CAUSERIES.items()}
    d["silences"] = {q: liste(l, "silence de " + q) for q, l in G.SILENCES.items()}
    d["courtisans"] = {r: {"nom": n, "mots": liste(l, r)} for r, (n, l) in G.COURTISANS.items()}
    d["lieux"] = {}
    for nom, l in L.LIEUX.items():
        f = {"nom": l["nom"], "arrivee": relire(l["arrivee"], nom)}
        if "points" in l:
            f["points"] = {c: {"verbe": v, "mots": liste(m, nom + ", " + c)} for c, (v, m) in l["points"].items()}
        if nom in L.INDICES:
            f["indice"] = relire(L.INDICES[nom], "indice de " + nom)
        d["lieux"][nom] = f
    d["jetons"] = {k: relire(t, "jeton " + k) for k, t in L.JETONS.items()}
    d["grades"] = L.NOMS_DES_GRADES
    d["effets"] = {k: liste(l, k) for k, l in L.EFFETS.items()}
    d["communs"] = {k: liste(l, k) for k, l in L.COMMUNS.items()}
    d["nacelle"] = {k: liste(l, "nacelle, " + k) for k, l in L.NACELLE.items()}
    d["etapes"] = {k: {"histoire": h, "objectif": o} for k, (h, o) in L.ETAPES.items()}
    d["fonds"] = {"etapes": {k: {"histoire": relire(h, "fonds, " + k), "objectif": relire(o, "fonds, " + k) if o else ""} for k, (h, o) in F.ETAPES.items()},
                  "lexique": [[mot, relire(sens, "lexique")] for mot, sens in F.LEXIQUE], "verite": relire(F.VERITE, "vérité")}
    plan = json.load(open(os.path.join(ICI, "donnees/dessous_plan.json"), encoding="utf-8"))
    for nom in list(plan["regards"]) + list(plan["salles"]):
        assert nom in d["lieux"], "lieu sans nom : " + nom
    json.dump(d, open(os.path.join(ICI, "donnees/dessous.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print("%d scènes, %d causeries, %d lieux, %d phrases différentes, %d ko" % (len(d["scenes"]), sum(map(len, d["causeries"].values())), len(d["lieux"]), len(vus), os.path.getsize(os.path.join(ICI, "donnees/dessous.json")) // 1024))


if __name__ == "__main__":
    main()
