"""Fait écouter les voix du jeu à une reconnaissance vocale et liste celles qu'on ne comprend pas.

Usage : python3 outils/voix/ecouter_voix.py <dossier du modèle> [dossier du projet] [--noms "Nom;Nom"] [--sauf <projet d'avant>]
        python3 outils/voix/ecouter_voix.py <dossier du modèle> [dossier du projet] --gens [--noms "ginette;achille"]

Il faut ffmpeg, pip install faster-whisper, et les fichiers config.json, tokenizer.json,
vocabulary.txt et model.bin de https://huggingface.co/Systran/faster-whisper-small (MIT).
Les répliques passent par paquets d'une demi-minute ; seules celles qui clochent sont réécoutées une à une.
--sauf : seulement les voix que l'ancienne version n'avait pas. Pour une réplique ratée, ajouter son empreinte
à outils/voix/essais.json ({"empreinte": 1}, puis 2…) et relancer fabriquer_voix.py avec
--refaire <empreinte> : la voix sera tirée autrement.

Avec --gens, ce sont les bandes des habitants (sons/gens) : compter un quart d'heure pour leurs cinq heures de paroles.
Une réplique ratée se corrige dans outils/voix/essais_gens.json ({"ginette|la phrase": 1}), puis fabriquer_gens.py.

Leçon de la v31 : de la v26 à la v30, 250 répliques étaient un charabia que ni la durée des
fichiers ni leur spectre ne laissaient voir.
"""
import os, re, subprocess, sys, unicodedata
from concurrent.futures import ProcessPoolExecutor

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fabriquer_voix import a_dire, empreinte, repliques

TAUX = 16000
SEUIL = 0.30          # part de lettres fausses au-delà de laquelle une réplique est suspecte
SEUIL_PAQUET = 0.20   # au-delà, dans un paquet, la réplique est réécoutée toute seule
FENETRE = 27.0        # secondes : la reconnaissance travaille par tranches de trente secondes
_modele = None


def lire(fichier):
    brut = subprocess.run(["ffmpeg", "-v", "error", "-i", fichier, "-f", "s16le", "-ac", "1", "-ar", str(TAUX), "-"],
                          capture_output=True, check=True).stdout
    return np.frombuffer(brut, np.int16).astype(np.float32) / 32768


def lettres(texte):
    t = unicodedata.normalize("NFD", texte.lower().replace("œ", "oe"))
    return re.sub(r"[^a-z0-9]", "", t)


def erreur(dit, entendu):
    """Part de lettres à changer pour passer de l'un à l'autre : indulgente avec les homophones."""
    a, b = lettres(dit), lettres(entendu)
    ligne = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        coin, ligne[0] = ligne[0], i
        for j, y in enumerate(b, 1):
            coin, ligne[j] = ligne[j], min(ligne[j] + 1, ligne[j - 1] + 1, coin + (x != y))
    return ligne[-1] / max(1, len(a))


def erreurs_du_paquet(dits, entendu):
    """La même mesure pour chaque réplique d'un paquet : on aligne les lettres dites et entendues, et chaque lettre fausse
    est comptée à la réplique où elle tombe."""
    suites = [lettres(t) for t in dits]
    a, b = "".join(suites), lettres(entendu)
    cout = np.zeros((len(a) + 1, len(b) + 1), np.int32)
    cout[:, 0], cout[0] = np.arange(len(a) + 1), np.arange(len(b) + 1)
    vb = np.frombuffer(b.encode(), np.uint8)
    rang = np.arange(len(b) + 1)
    for i, x in enumerate(a.encode(), 1):
        l = np.minimum(cout[i - 1, 1:] + 1, cout[i - 1, :-1] + (vb != x))
        l = np.concatenate([[i], l])
        cout[i] = np.minimum.accumulate(l - rang) + rang      # les lettres entendues en trop, d'un coup
    fautes = np.zeros(len(a) + 1)
    i, j = len(a), len(b)
    while i or j:
        if i and j and cout[i, j] == cout[i - 1, j - 1] + (a[i - 1] != b[j - 1]):
            fautes[i - 1] += a[i - 1] != b[j - 1]
            i, j = i - 1, j - 1
        elif i and cout[i, j] == cout[i - 1, j] + 1:
            fautes[i - 1] += 1
            i -= 1
        else:
            fautes[max(i - 1, 0)] += 1
            j -= 1
    r, n = [], 0
    for s in suites:
        r.append(float(fautes[n:n + len(s)].sum()) / max(1, len(s)))
        n += len(s)
    return r


def ecouter(modele, son):
    segments, _ = modele.transcribe(son, language="fr", beam_size=1, temperature=0.0, max_new_tokens=200,
                                    condition_on_previous_text=False, without_timestamps=True)
    return " ".join(s.text.strip() for s in segments)


def un_paquet(travail):
    global _modele
    dossier, paquet = travail
    if _modele is None:
        from faster_whisper import WhisperModel
        _modele = WhisperModel(dossier, device="cpu", compute_type="int8", cpu_threads=1)
    blanc = np.zeros(int(0.7 * TAUX), np.float32)
    sons = [lire(f) for _, _, f in paquet]
    ensemble = np.concatenate([x for s in sons for x in (blanc, s)] + [blanc])
    r = []
    for (qui, texte, _), s, faute in zip(paquet, sons, erreurs_du_paquet([a_dire(t) for _, t, _ in paquet], ecouter(_modele, ensemble))):
        if faute < SEUIL_PAQUET:
            continue
        entendu = ecouter(_modele, np.concatenate([blanc, s, blanc]))
        r.append((erreur(a_dire(texte), entendu), qui, texte, entendu, len(s) / TAUX))
    return r


def une_bande(travail):
    """Les répliques d'un habitant qu'on ne comprend pas, telles qu'on les entend dans le jeu."""
    global _modele
    dossier, projet, qui, textes, rangs = travail
    from fabriquer_gens import a_dire as dit
    if _modele is None:
        from faster_whisper import WhisperModel
        _modele = WhisperModel(dossier, device="cpu", compute_type="int8", cpu_threads=1)
    # Un rang finit par le numéro de sa bande quand ce n'est pas la première (fabriquer_gens.py --ajouter).
    pistes = {k: lire(os.path.join(projet, "sons/gens", qui + ("_%d" % k if k > 1 else "") + ".ogg")) for k in {(e + [1])[2] for e in rangs}}
    blanc = np.zeros(int(0.7 * TAUX), np.float32)
    sons = [pistes[(e + [1])[2]][e[0] * TAUX // 100:(e[0] + e[1]) * TAUX // 100] for e in rangs]
    r, k = [], 0
    while k < len(textes):
        n, duree = k, 0.0
        while n < len(textes) and (n == k or duree + len(sons[n]) / TAUX + 0.7 < FENETRE):
            duree += len(sons[n]) / TAUX + 0.7
            n += 1
        ensemble = np.concatenate([x for s in sons[k:n] for x in (blanc, s)] + [blanc])
        for t, s, faute in zip(textes[k:n], sons[k:n], erreurs_du_paquet([dit(t) for t in textes[k:n]], ecouter(_modele, ensemble))):
            if faute >= SEUIL_PAQUET:
                entendu = ecouter(_modele, np.concatenate([blanc, s, blanc]))
                r.append((erreur(dit(t), entendu), qui, t, entendu, len(s) / TAUX))
        k = n
    return qui, [x for x in r if x[0] > SEUIL]


def les_gens(dossier, projet, noms, avant=None):
    import glob, json
    from fabriquer_gens import compiler, soirees, toutes
    gens, total, suspectes = {}, 0, []
    for chemin in sorted(glob.glob(os.path.join(projet, "outils/gens/textes/*.txt"))):
        compiler.lire(chemin, gens)
    index = json.load(open(os.path.join(projet, "sons/gens/index.json"), encoding="utf-8"))
    dits = {q: v for q, v in toutes(gens).items() if noms is None or q in noms}
    if "--soirees" in sys.argv:          # seulement ce qui se dit pendant les invitations
        chez = {(q, t) for s in soirees.charger(gens) for q, t, _ in soirees.toutes_les_repliques(s)}
        dits = {q: l for q, v in dits.items() if (l := [t for t in v if (q, t) in chez])}
    if avant:                            # et de cela, seulement ce que l'ancienne version ne disait pas
        deja = json.load(open(os.path.join(avant, "sons/gens/index.json"), encoding="utf-8"))
        dits = {q: l for q, v in dits.items() if (l := [t for t in v if compiler.empreinte(t) not in deja.get(q, {})])}
    travaux = [(dossier, projet, q, l, [index[q][compiler.empreinte(t)] for t in l]) for q, l in sorted(dits.items(), key=lambda x: -len(x[1]))]
    with ProcessPoolExecutor(min(os.cpu_count() or 1, 4)) as equipe:
        for qui, r in equipe.map(une_bande, travaux):
            total += len(dits[qui])
            suspectes += r
            for part, _, texte, entendu, secondes in sorted(r, reverse=True):
                print("%.2f  %.1f s  %s|%s\n      entendu : %s" % (part, secondes, qui, texte, entendu), flush=True)
            print("%s : %d répliques, %d suspectes" % (qui, len(dits[qui]), len(r)), flush=True)
    print("%d répliques écoutées, %d suspectes" % (total, len(suspectes)))


def main():
    args = sys.argv[1:]
    noms = None
    if "--noms" in args:
        i = args.index("--noms")
        noms = set(args[i + 1].split(";"))
        del args[i:i + 2]
    avant = None
    if "--sauf" in args:
        i = args.index("--sauf")
        avant = args[i + 1]
        del args[i:i + 2]
    gens = "--gens" in args
    args = [a for a in args if a != "--gens"]
    dossier = args[0]
    projet = args[1] if len(args) > 1 else "."
    if gens:
        return les_gens(dossier, projet, noms, avant)
    paquets, duree = [[]], 0.0
    total = 0
    for qui, texte in repliques(projet):
        if noms is not None and qui not in noms:
            continue
        if avant and os.path.exists(os.path.join(avant, "sons/voix", empreinte(qui, texte) + ".ogg")):
            continue
        fichier = os.path.join(projet, "sons/voix", empreinte(qui, texte) + ".ogg")
        if not os.path.exists(fichier):
            print("SANS VOIX  %s : %s" % (qui, texte))
            continue
        total += 1
        # Durée probable, d'après le texte : inutile d'ouvrir le fichier pour ranger les paquets.
        prevue = 1.5 + len(texte) / 13.0
        if paquets[-1] and duree + prevue > FENETRE:
            paquets.append([])
            duree = 0.0
        paquets[-1].append((qui, texte, fichier))
        duree += prevue
    suspectes = []
    with ProcessPoolExecutor(min(os.cpu_count() or 1, 4)) as equipe:
        for k, r in enumerate(equipe.map(un_paquet, [(dossier, p) for p in paquets if p]), 1):
            suspectes += [x for x in r if x[0] > SEUIL]
            if k % 20 == 0:
                print("… %d paquets sur %d, %d suspectes" % (k, len(paquets), len(suspectes)), flush=True)
    for part, qui, texte, entendu, secondes in sorted(suspectes, reverse=True):
        print("%.2f  %s  %.1f s  %s : %s\n      entendu : %s" % (part, empreinte(qui, texte), secondes, qui, texte, entendu))
    print("%d répliques écoutées, %d suspectes" % (total, len(suspectes)))


if __name__ == "__main__":
    main()
