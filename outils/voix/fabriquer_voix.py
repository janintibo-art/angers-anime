"""Fabrique les voix du jeu avec Piper (synthèse vocale libre), dans sons/voix/<empreinte>.ogg.

Usage : python3 outils/voix/fabriquer_voix.py <dossier des voix .onnx> [dossier du projet]

Voix utilisées (https://huggingface.co/rhasspy/piper-voices, fr_FR) :
  siwis-medium (CC BY 4.0), upmc-medium (CC BY-SA 4.0), mls-medium (CC BY 4.0).
L'empreinte est calculée comme dans scripts/sons.gd : md5("Nom|réplique")[:16].
Il faut ffmpeg pour l'encodage en ogg.
"""
import hashlib, io, json, os, re, subprocess, sys, wave

from piper import PiperVoice, SynthesisConfig

# Personnage -> (voix, locuteur, lenteur, hauteur). Hauteur > 1 : voix plus aiguë (et plus rapide).
# Une liste : plusieurs voix se partagent les répliques (les passants).
DISTRIBUTION = {
    "Narrateur": ("siwis-medium", None, 1.12, 1.0),
    "René": ("upmc-medium", 1, 1.12, 0.94),
    "Gaspard": ("mls-medium", 6, 0.95, 1.08),
    "Pixel": ("siwis-medium", None, 0.9, 1.32),
    "Clovis Click": ("mls-medium", 74, 0.86, 1.05),
    "Madame Tampon": ("mls-medium", 25, 1.0, 0.97),
    "Monsieur Rideau": ("mls-medium", 5, 1.05, 1.0),
    "Madame Ardoise": ("upmc-medium", 0, 1.15, 0.96),
    "Agent d'accueil": ("mls-medium", 65, 1.0, 1.0),
    "Madame Fouace": ("mls-medium", 59, 1.0, 1.0),
    "Hippolyte": ("mls-medium", 27, 1.1, 1.0),
    "Zoé": ("mls-medium", 53, 0.9, 1.04),
    "Monsieur Vélin": ("mls-medium", 16, 1.05, 1.0),
    "Ludo": ("mls-medium", 45, 0.95, 1.0),
    "Capucine": ("mls-medium", 41, 1.0, 1.0),
    "Inès": ("mls-medium", 44, 0.98, 1.0),
    "Firmin, le souffleur": ("mls-medium", 52, 1.0, 1.0),
    "Monsieur Rillaud": ("mls-medium", 13, 1.0, 1.0),
    "L'imprimante": ("mls-medium", 0, 1.1, 0.8),
    "Dédé": ("mls-medium", 10, 0.95, 1.0),
    "Maud": ("mls-medium", 29, 0.95, 1.04),
    "Voix du tram": ("siwis-medium", None, 1.05, 1.0),
    "Passant": [("mls-medium", l, 0.95, 1.0) for l in (116, 40, 28, 42)],
    "Passante": [("mls-medium", l, 0.95, 1.0) for l in (113, 23, 48, 95)],
}
DEFAUT = ("mls-medium", 0, 1.0, 1.0)
# Une annonce en bas de l'écran : « Nom : « réplique » », ligne par ligne (scripts/sons.gd, _replique).
ANNONCE = re.compile(r"^([^«»:]+) : « (.+) »")


def empreinte(qui, texte):
    return hashlib.md5((qui + "|" + texte).encode("utf-8")).hexdigest()[:16]


def a_dire(texte):
    """Ce que la voix prononce : sans guillemets ni astérisques, avec les symboles écrits en mots."""
    t = texte.replace("«", "").replace("»", "").replace("*", "").replace("#", "")
    t = re.sub(r"(\d+),(\d+) €", r"\1 euros \2", t)
    t = t.replace(" €", " euros").replace(" %", " pour cent").replace("MDR", "mort de rire")
    t = t.replace("…", "...").replace("\n", " ")
    return re.sub(r"\s+", " ", t).strip()


def voix_de(qui, texte):
    v = DISTRIBUTION.get(qui, DEFAUT)
    if isinstance(v, list):
        return v[int(empreinte(qui, texte), 16) % len(v)]
    return v


def annonces(objet):
    """Les répliques des phrases affichées en bas de l'écran, où qu'elles soient dans les données."""
    if isinstance(objet, str):
        for ligne in objet.split("\n"):
            m = ANNONCE.match(ligne)
            if m and m.group(1) in DISTRIBUTION:
                yield (m.group(1), m.group(2))
    elif isinstance(objet, (dict, list)):
        for o in (objet.values() if isinstance(objet, dict) else objet):
            yield from annonces(o)


def repliques(projet):
    d = json.load(open(os.path.join(projet, "donnees/histoire.json"), encoding="utf-8"))
    vues = []
    for dial in d.get("dialogues", {}).values():
        for n in dial.get("noeuds", {}).values():
            qui, texte = n.get("qui", ""), n.get("texte", "")
            if n.get("choix") and texte == "…":
                continue
            if texte.strip() and texte != "…":
                vues.append((qui, texte))
    survie = json.load(open(os.path.join(projet, "donnees/survie.json"), encoding="utf-8"))
    vues += list(annonces([d.get("curiosites", {}), d.get("reperes", {}), survie]))
    # La cinématique d'ouverture : « Nom : « réplique » », ou une phrase de narrateur.
    cine = open(os.path.join(projet, "scripts/cinematique.gd"), encoding="utf-8").read()
    for phrase in re.findall(r'_dire\("((?:[^"\\]|\\.)+)"\)', cine):
        phrase = phrase.replace('\\"', '"')
        m = phrase.split(" : ", 1)
        if len(m) == 2 and m[1].startswith("«"):
            texte = m[1]
            texte = texte[2:] if texte.startswith("« ") else texte
            texte = texte[:-2] if texte.endswith(" »") else texte
            vues.append((m[0], texte))
        else:
            vues.append(("Narrateur", phrase))
    return list(dict.fromkeys(vues))


def main():
    dossier_voix = sys.argv[1]
    projet = sys.argv[2] if len(sys.argv) > 2 else "."
    sortie = os.path.join(projet, "sons/voix")
    os.makedirs(sortie, exist_ok=True)
    voix = {}
    gardees = set()
    for qui, texte in repliques(projet):
        nom, locuteur, lenteur, hauteur = voix_de(qui, texte)
        if nom not in voix:
            voix[nom] = PiperVoice.load(os.path.join(dossier_voix, "fr_FR-%s.onnx" % nom))
        fichier = os.path.join(sortie, empreinte(qui, texte) + ".ogg")
        gardees.add(os.path.basename(fichier))
        if os.path.exists(fichier):
            continue
        tampon = io.BytesIO()
        with wave.open(tampon, "wb") as w:
            voix[nom].synthesize_wav(a_dire(texte), w, syn_config=SynthesisConfig(
                speaker_id=locuteur, length_scale=lenteur * hauteur))
        taux = voix[nom].config.sample_rate
        filtre = "asetrate=%d,aresample=22050" % int(taux * hauteur)
        if qui == "L'imprimante":
            filtre += ",aecho=0.8:0.6:18:0.5"
        filtre += ",loudnorm=I=-18:TP=-2"
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "wav", "-i", "-", "-af", filtre,
                        "-ac", "1", "-ar", "22050", "-c:a", "libvorbis", "-q:a", "2", fichier],
                       input=tampon.getvalue(), check=True)
    # On retire les voix des répliques qui n'existent plus.
    for f in os.listdir(sortie):
        if f.endswith(".ogg") and f not in gardees:
            os.remove(os.path.join(sortie, f))
    print("%d répliques en voix dans %s" % (len(gardees), sortie))


if __name__ == "__main__":
    main()
