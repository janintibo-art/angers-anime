#!/usr/bin/env python3
"""Fabrique les voix des habitants (outils/gens/textes, et leurs soirées, outils/gens/soirees) : une bande par personne, sons/gens/<id>.ogg, et leur index.

Des milliers de petits fichiers pèseraient trop lourd : chaque habitant a toutes ses répliques à la suite dans une seule
bande, séparées par un court silence, et sons/gens/index.json dit où commence et combien dure chacune (en centièmes de
seconde, rangées par empreinte de la phrase, comme dans outils/gens/compiler.py).

    python3 outils/voix/fabriquer_gens.py <dossier des modèles> <cache> [--sans-bande] [--ajouter] [id…]

Avec --ajouter, les bandes déjà faites ne bougent pas (elles pèsent lourd, et le dépôt les a déjà) : ce qu'un habitant dit
de nouveau va dans une bande de plus, sons/gens/<id>_2.ogg, puis _3… et son index porte alors le numéro de la bande en
troisième place. Quelqu'un qui n'a pas encore de bande en reçoit une entière. Pour refaire quelqu'un d'un seul tenant,
effacer ses bandes avant, ou lancer sans --ajouter (tout le monde est alors refait, et les bandes en plus sont à effacer).

Le cache garde chaque réplique déjà faite : on n'attend que pour les phrases nouvelles ou changées. essais_gens.json
note les phrases qu'il a fallu tirer autrement (reconnaissance vocale : outils/voix/ecouter_voix.py --gens).
"""
import json
import os
import re
import subprocess
import sys
import time
from concurrent.futures import ProcessPoolExecutor

import numpy as np

ICI = os.path.dirname(os.path.abspath(__file__))
PROJET = os.path.dirname(os.path.dirname(ICI))
sys.path[:0] = [ICI, os.path.join(PROJET, "outils", "gens")]
import compiler          # noqa: E402
import soirees           # noqa: E402
import fabriquer_voix as fv    # noqa: E402

TAUX = fv.TAUX
SILENCE = 0.30
# Cinq heures de paroles : à cette finesse, elles pèsent un tiers de moins et se comprennent aussi bien.
FINESSE = ["-ar", "16000", "-c:a", "libvorbis", "-b:a", "20k"]
SIGLES = {"GPS": "G P S", "TGV": "T G V", "BAP": "bap"}


def a_dire(texte):
    """Un mot crié en capitales serait épelé : on le dit en minuscules, sauf les vrais sigles. « Chut », « psst » et « demat » s'écrivent comme ils s'entendent."""
    t = re.sub(r"\b[A-ZÀ-Ý]{2,}\b", lambda m: SIGLES.get(m.group(0), m.group(0).lower()), texte)
    t = re.sub(r"\b([Cc])hut\b", r"\1hute", t)
    t = re.sub(r"\b[Pp]ss+t\b", "Psitt", t)
    t = re.sub(r"\b([Dd])emat\b", r"\1émate", t)       # le bonjour breton de Soizic : on entend le « t »
    return fv.a_dire(t)


def voix(g):
    """(modèle, timbre, lenteur, hauteur, effet) d'un habitant ; « voix = Nom » reprend celle d'un personnage déjà là."""
    v = g["voix"]
    if v[0] == "=":
        nom = v[1]
        d = fv.DISTRIBUTION[nom]
        return tuple(d) + (fv.EFFETS.get(nom, ""),)
    effet = v[3] if len(v) > 3 else ""
    if v[0] in ("siwis", "upmc0", "upmc1"):
        return (v[0][:5].rstrip("01") + "-medium", None if v[0] == "siwis" else int(v[0][-1]), v[1], v[2], effet)
    return (fv.SUPERTONIC, v[0], v[1], v[2], effet)


def fichier(cache, qui, texte, essai):
    return os.path.join(cache, qui + "_" + fv.empreinte(qui, texte) + ("_%d" % essai if essai else "") + ".wav")


def fabriquer(travail):
    dossier, sortie, qui, texte, essai, (modele, timbre, lenteur, hauteur, effet) = travail
    dit = a_dire(texte)
    if modele == fv.SUPERTONIC:
        son, taux = fv._supertonic(dossier, timbre, dit, lenteur * hauteur, int(fv.empreinte(qui, texte), 16) + essai)
    else:
        son, taux = fv._piper(dossier, modele, timbre, dit, lenteur * hauteur * (1.0 + 0.04 * essai))
    if effet:
        son = fv._rhabiller(son, taux, effet)
    filtre = "asetrate=%d,aresample=%d,loudnorm=I=-18:TP=-2" % (int(taux * hauteur), TAUX)
    brut = subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "f32le", "-ar", str(taux), "-ac", "1", "-i", "-", "-af", filtre, "-ac", "1", "-ar", str(TAUX), "-f", "s16le", "-"],
                          input=son.tobytes(), check=True, capture_output=True).stdout
    x = np.frombuffer(brut, np.int16)
    # Le silence des bords ne sert à rien : on coupe, en laissant une petite marge.
    fort = np.flatnonzero(np.abs(x.astype(np.int32)) > 260)
    if len(fort):
        x = x[max(0, fort[0] - int(0.05 * TAUX)):fort[-1] + int(0.12 * TAUX)]
    temp = sortie + ".part"
    x.tofile(temp)
    os.replace(temp, sortie)
    return sortie


def toutes(gens):
    """{habitant: [phrase]} : ses conversations, puis ce qu'il dit quand on s'invite chez les uns et les autres."""
    dits = {}
    vues = [(qui, t) for g in gens.values() for qui, t, _ in compiler.phrases(g)]
    for s in soirees.charger(gens):
        vues += [(qui, t) for qui, t, _ in soirees.toutes_les_repliques(s)]
    for qui, t in vues:
        if qui in gens and t not in dits.setdefault(qui, []):
            dits[qui].append(t)
    return dits


def bande(cache, qui, textes, essais, numero=1):
    """Colle les répliques d'une personne ; rend son index {empreinte: [début, durée]} en centièmes de seconde.

    Une bande de plus (numero > 1) s'appelle <id>_<numero>.ogg, et ses entrées finissent par ce numéro."""
    vide = np.zeros(int(SILENCE * TAUX), np.int16)
    morceaux, index, n = [vide[:int(0.1 * TAUX)]], {}, int(0.1 * TAUX)
    for t in textes:
        x = np.fromfile(fichier(cache, qui, t, essais.get(qui + "|" + t, 0)), np.int16).copy()
        f = min(len(x), int(0.012 * TAUX))
        x[:f] = x[:f] * np.linspace(0, 1, f)
        x[-f:] = x[-f:] * np.linspace(1, 0, f)
        index[compiler.empreinte(t)] = [round(n / TAUX * 100), round(len(x) / TAUX * 100)] + ([numero] if numero > 1 else [])
        morceaux += [x, vide]
        n += len(x) + len(vide)
    sortie = os.path.join(PROJET, "sons", "gens", qui + ("_%d" % numero if numero > 1 else "") + ".ogg")
    os.makedirs(os.path.dirname(sortie), exist_ok=True)
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "s16le", "-ar", str(TAUX), "-ac", "1", "-i", "-", "-map_metadata", "-1", "-fflags", "+bitexact", "-flags:a", "+bitexact"]
                   + FINESSE + [sortie], input=np.concatenate(morceaux).tobytes(), check=True)
    return index


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    dossier, cache = args[:2]
    os.makedirs(cache, exist_ok=True)
    gens = {}
    import glob
    for chemin in sorted(glob.glob(os.path.join(PROJET, "outils", "gens", "textes", "*.txt"))):
        compiler.lire(chemin, gens)
    dits = {q: v for q, v in toutes(gens).items() if not args[2:] or q in args[2:]}
    carnet = os.path.join(ICI, "essais_gens.json")
    essais = json.load(open(carnet, encoding="utf-8")) if os.path.exists(carnet) else {}
    travaux = []
    for qui, textes in dits.items():
        v = voix(gens[qui])
        for t in textes:
            e = essais.get(qui + "|" + t, 0)
            f = fichier(cache, qui, t, e)
            if not os.path.exists(f):
                travaux.append((dossier, f, qui, t, e, v))
    t0 = time.time()
    if travaux:
        with ProcessPoolExecutor(min(os.cpu_count() or 1, 4)) as equipe:
            for k, _ in enumerate(equipe.map(fabriquer, travaux), 1):
                if k % 50 == 0 or k == len(travaux):
                    print("%d / %d, %d s" % (k, len(travaux), time.time() - t0), flush=True)
    if "--sans-bande" in sys.argv:
        return
    chemin = os.path.join(PROJET, "sons", "gens", "index.json")
    index = json.load(open(chemin, encoding="utf-8")) if os.path.exists(chemin) else {}
    ajouter = "--ajouter" in sys.argv
    with ProcessPoolExecutor(4) as equipe:
        faits = {}
        for q, v in dits.items():
            deja = index.get(q, {}) if ajouter and os.path.exists(os.path.join(PROJET, "sons", "gens", q + ".ogg")) else {}
            if deja:
                # Ses bandes restent telles quelles : seul ce qu'il n'a encore jamais dit en reçoit une nouvelle.
                v = [t for t in v if compiler.empreinte(t) not in deja]
                if not v:
                    continue
            faits[q] = (deja, equipe.submit(bande, cache, q, v, essais, 1 + max([1] + [e[2] for e in deja.values() if len(e) > 2]) if deja else 1))
        for q, (deja, f) in faits.items():
            index[q] = {**deja, **f.result()}
    index = {q: index[q] for q in sorted(index) if q in gens}
    with open(chemin, "w", encoding="utf-8") as f:
        json.dump(index, f, separators=(",", ":"))
        f.write("\n")
    noms = {q + ("_%d" % e[2] if len(e) > 2 else "") for q, v in index.items() for e in v.values()}
    poids = sum(os.path.getsize(os.path.join(PROJET, "sons", "gens", n + ".ogg")) for n in noms)
    duree = sum(e[1] for v in index.values() for e in v.values()) / 100
    print("%d bandes, %d répliques, %d min de voix, %.1f Mo" % (len(noms), sum(len(v) for v in index.values()), duree // 60, poids / 1e6))


if __name__ == "__main__":
    main()
