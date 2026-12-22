"""Fait écouter les voix du jeu à une reconnaissance vocale et liste celles qu'on ne comprend pas.

Usage : python3 outils/voix/ecouter_voix.py <dossier du modèle> [dossier du projet] [--noms "Nom;Nom"]

Il faut ffmpeg, pip install faster-whisper, et les fichiers config.json, tokenizer.json,
vocabulary.txt et model.bin de https://huggingface.co/Systran/faster-whisper-small (MIT).
Compter une minute ou deux pour tout le jeu. Pour une réplique ratée, ajouter son empreinte
à outils/voix/essais.json ({"empreinte": 1}, puis 2…) et relancer fabriquer_voix.py avec
--refaire <empreinte> : la voix sera tirée autrement.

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
SEUIL_PAQUET = 0.10   # au-delà, le paquet est réécouté réplique par réplique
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
    if erreur(" ".join(a_dire(t) for _, t, _ in paquet), ecouter(_modele, ensemble)) < SEUIL_PAQUET:
        return []
    r = []
    for (qui, texte, _), s in zip(paquet, sons):
        entendu = ecouter(_modele, np.concatenate([blanc, s, blanc]))
        r.append((erreur(a_dire(texte), entendu), qui, texte, entendu, len(s) / TAUX))
    return r


def main():
    args = sys.argv[1:]
    noms = None
    if "--noms" in args:
        i = args.index("--noms")
        noms = set(args[i + 1].split(";"))
        del args[i:i + 2]
    dossier = args[0]
    projet = args[1] if len(args) > 1 else "."
    paquets, duree = [[]], 0.0
    total = 0
    for qui, texte in repliques(projet):
        if noms is not None and qui not in noms:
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
        for r in equipe.map(un_paquet, [(dossier, p) for p in paquets if p]):
            suspectes += [x for x in r if x[0] > SEUIL]
    for part, qui, texte, entendu, secondes in sorted(suspectes, reverse=True):
        print("%.2f  %s  %.1f s  %s : %s\n      entendu : %s" % (part, empreinte(qui, texte), secondes, qui, texte, entendu))
    print("%d répliques écoutées, %d suspectes" % (total, len(suspectes)))


if __name__ == "__main__":
    main()
