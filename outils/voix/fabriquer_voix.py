"""Fabrique les voix du jeu par synthèse vocale, dans sons/voix/<empreinte>.ogg.

Usage : python3 outils/voix/fabriquer_voix.py <dossier des modèles> [dossier du projet] [--refaire "Nom;Nom"]

Seules les répliques sans fichier sont fabriquées ; --refaire refait toutes celles des
personnages cités. Il faut ffmpeg, et deux moteurs qui tournent sans carte graphique :
  Piper (pip install piper-tts), modèles fr_FR de https://huggingface.co/rhasspy/piper-voices :
    siwis-medium (CC BY 4.0) et upmc-medium (CC BY-SA 4.0), fichiers .onnx et .onnx.json.
    Surtout pas les voix « mls » : sur des phrases courtes, elles parlent un charabia.
  Supertonic 3 (pip install supertonic), https://huggingface.co/Supertone/supertonic-3
    (OpenRAIL-M), dans le sous-dossier « supertonic-3 ». Dix timbres, M1 à M5 et F1 à F5,
    que l'on peut mélanger : « M2+M4 ».

L'empreinte est calculée comme dans scripts/sons.gd : md5("Nom|réplique")[:16].
Après chaque changement : python3 outils/voix/ecouter_voix.py (reconnaissance vocale).
"""
import glob, hashlib, io, json, os, re, subprocess, sys, wave
from concurrent.futures import ProcessPoolExecutor

import numpy as np

SUPERTONIC = "supertonic-3"
# Personnage -> (modèle, locuteur ou timbre, lenteur, hauteur). Hauteur > 1 : voix plus aiguë.
# Une liste : plusieurs voix se partagent les répliques (les agents, les passants…).
DISTRIBUTION = {
    "Narrateur": ("siwis-medium", None, 1.12, 1.0),
    "René": ("upmc-medium", 1, 1.12, 0.94),
    "Pixel": ("siwis-medium", None, 0.9, 1.32),
    "Madame Ardoise": ("upmc-medium", 0, 1.15, 0.96),
    "Voix du tram": ("siwis-medium", None, 1.05, 1.0),
    "Gaspard": (SUPERTONIC, "M1", 0.95, 1.14),
    "Clovis Click": (SUPERTONIC, "M1", 0.84, 1.03),
    "Madame Tampon": (SUPERTONIC, "F3", 0.98, 0.95),
    "Monsieur Rideau": (SUPERTONIC, "M5", 1.0, 1.0),
    "Agent d'accueil": (SUPERTONIC, "M4", 0.96, 1.02),
    "Madame Fouace": (SUPERTONIC, "F5", 0.96, 1.0),
    "Hippolyte": (SUPERTONIC, "M2", 1.08, 1.12),
    "Zoé": (SUPERTONIC, "F2", 0.88, 1.05),
    "Monsieur Vélin": (SUPERTONIC, "M2+M3", 1.08, 0.98),
    "Ludo": (SUPERTONIC, "M1+M4", 0.92, 1.0),
    "Capucine": (SUPERTONIC, "F4", 0.96, 1.0),
    "Inès": (SUPERTONIC, "F1", 0.94, 1.0),
    "Firmin, le souffleur": (SUPERTONIC, "M3", 1.0, 1.0),
    "Monsieur Rillaud": (SUPERTONIC, "M3+M5", 0.98, 0.94),
    "L'imprimante": (SUPERTONIC, "F3", 1.1, 0.9),
    "Dédé": (SUPERTONIC, "M3", 0.92, 1.06),
    "Maud": (SUPERTONIC, "F2+F4", 0.92, 1.0),
    "Brigadière Sifflet": (SUPERTONIC, "F5", 0.92, 0.90),
    "Agent du guet": [(SUPERTONIC, "M4", 0.90, 0.95), (SUPERTONIC, "M3+M4", 0.90, 1.08)],
    "Agente du guet": [(SUPERTONIC, "F1", 0.90, 0.95), (SUPERTONIC, "F3+F4", 0.90, 1.0)],
    "Tonton Griotte": (SUPERTONIC, "M5", 1.02, 0.88),
    "Josiane Compteur": (SUPERTONIC, "F2+F5", 0.90, 0.93),
    "Madame Poinçon": (SUPERTONIC, "F1+F3", 1.02, 0.93),
    "Anselme Retard": (SUPERTONIC, "M2+M5", 1.12, 0.95),
    "Voix de la gare": (SUPERTONIC, "F1+F4", 1.02, 1.03),
    "Loubard": [(SUPERTONIC, "M1", 0.90, 0.88), (SUPERTONIC, "M4", 0.88, 1.12)],
    "Une voix, dans la cave": (SUPERTONIC, "M2+M4", 0.98, 1.0),
    # Le dessous (v44). Les rats sont petits : leur voix aussi. Le puits répond au roi avec sa propre voix.
    "Régine": (SUPERTONIC, "F3+F5", 0.92, 0.91),
    "Célestin Goulot": (SUPERTONIC, "M1+M3", 1.02, 0.90),
    "Taurin": (SUPERTONIC, "M4+M5", 1.08, 0.91),
    "Grignote Ier": (SUPERTONIC, "M1+M2", 1.04, 1.36),
    "Le chambellan": (SUPERTONIC, "M5", 1.06, 1.30),
    "Garde à la fourchette": (SUPERTONIC, "M4", 0.92, 1.33),
    "Garde de la cour": (SUPERTONIC, "M3", 0.92, 1.30),
    "Le pilote": (SUPERTONIC, "M1+M5", 0.90, 1.24),
    "Dame Rillette": (SUPERTONIC, "F2", 0.98, 1.26),
    "Bourgeois Croûton": (SUPERTONIC, "M2+M4", 1.0, 1.24),
    "Le batteur": (SUPERTONIC, "M1+M4", 0.90, 1.34),
    "Le percussionniste": (SUPERTONIC, "M1+M3", 0.92, 1.28),
    "Le puits": ("upmc-medium", 1, 1.12, 0.94),
    # Au fond des ardoisières (v45). Edmond parle du fond de sa cabane ; l'Écho, de partout à la fois.
    "Honorine Créance": (SUPERTONIC, "F3", 1.03, 0.89),
    "Séraphin Fendard": (SUPERTONIC, "M3+M5", 1.14, 0.84),
    "Blondine Filin": (SUPERTONIC, "F1+F2", 0.90, 1.08),
    "Edmond": (SUPERTONIC, "M4", 1.02, 0.90),
    "L'Écho": (SUPERTONIC, "F4", 1.06, 0.97),
    "Mémé Asaphe": (SUPERTONIC, "F5", 1.16, 0.83),
    "Bielle": (SUPERTONIC, "F2+F4", 0.88, 1.33),
    # Les trésors (v48). Une serrure parle du fond de sa boîte.
    "La Serrure": (SUPERTONIC, "F1+F5", 1.0, 0.98),
    # La section équestre (v52). Le planton parle comme on bâille ; le haut-parleur, du haut de son poteau.
    "Sapeur Roupillon": (SUPERTONIC, "M2+M4", 1.12, 0.86),
    "Haut-parleur de la caserne": (SUPERTONIC, "M1+M5", 1.0, 1.02),
    # La Maison d'Adam (v57) : du bois qui parle, chacun dans son poteau (FILTRES). Un timbre cité deux fois compte double.
    "Tricouillard": (SUPERTONIC, "M3+M3+M5", 0.92, 0.88),
    "Flûtiau": (SUPERTONIC, "M1+M2", 1.02, 1.15),
    "Bourdon": (SUPERTONIC, "M4+M5+M5", 1.12, 0.82),
    "Aubépine": (SUPERTONIC, "F1+F4", 1.06, 1.05),
    "Copeau": (SUPERTONIC, "M2+M2+M4", 1.05, 1.06),
    "La Maison": (SUPERTONIC, "F3+F5+F5", 1.18, 0.80),
    # Un pigeon qui se prend pour un paon.
    "Narcisse": (SUPERTONIC, "M1+M5+M5", 0.96, 1.30),
    # L'orgue du dernier avertissement (v58) : celle qui compte les temps, et celle qui brode, dont la voix a des fils qui dépassent (FILTRES).
    "Sœur Octave": (SUPERTONIC, "F4+F4+F1", 0.98, 0.95),
    "La Brodeuse": (SUPERTONIC, "F5+F1", 1.10, 1.04),
    # Le tram qui refuse de travailler (v59) : la mécanicienne, et la rame, qui parle par un cornet de cuivre (FILTRES).
    "Mina Moteur": (SUPERTONIC, "F2+F2+F3", 0.96, 1.08),
    "Tram Z": (SUPERTONIC, "M5+M4", 1.08, 0.90),
    # Les pigeons syndiqués (v60) : un président qui tonne dans un mégaphone (FILTRES), trois délégués, une diva, une juge qui dort.
    "Président Jabot": (SUPERTONIC, "M4+M4+M5", 0.94, 1.06),
    "Ventre-Creux": (SUPERTONIC, "M2+M1", 0.92, 1.30),
    "Dame Plumeau": (SUPERTONIC, "F3+F1", 0.94, 1.16),
    "Père Goutte-d'Or": (SUPERTONIC, "M5+M3", 1.16, 0.96),
    "La Roucoulante": (SUPERTONIC, "F5+F5+F2", 1.04, 0.98),
    "Rafale": (SUPERTONIC, "F2+F1", 0.86, 1.14),
    "Juge Hulotte": (SUPERTONIC, "F3+F5", 1.30, 0.84),
    "Maître Ricane": (SUPERTONIC, "M1+M4", 0.88, 1.18),
    "Passant": [(SUPERTONIC, t, 0.94, h) for t, h in (("M1", 0.97), ("M2", 1.04), ("M3", 1.0), ("M1+M5", 1.05))],
    "Passante": [(SUPERTONIC, t, 0.94, h) for t, h in (("F1", 1.04), ("F2", 0.95), ("F3", 1.06), ("F4+F5", 1.0))],
}
DEFAUT = (SUPERTONIC, "M3", 1.0, 1.0)
# Traitements particuliers (fonctions plus bas) : l'imprimante parle en robot, le souffleur chuchote.
EFFETS = {"L'imprimante": "robot", "Firmin, le souffleur": "chuchote"}
# Filtres de ffmpeg : la gare parle dans ses haut-parleurs, et le quai lui répond ; la cave de Raymonde est sous le plancher.
FILTRES = {"Voix de la gare": "highpass=f=320,lowpass=f=4200,aecho=0.8:0.6:85|170:0.22|0.12,",
           "Une voix, dans la cave": "lowpass=f=1500,aecho=0.8:0.7:55|120:0.35|0.2,",
           "Le puits": "lowpass=f=1900,aecho=0.8:0.85:230|460|720:0.5|0.34|0.2,",
           "Edmond": "lowpass=f=3000,aecho=0.8:0.55:18|37:0.30|0.18,",
           "L'Écho": "aecho=0.85:0.85:210|450|760:0.42|0.26|0.15,",
           "Mémé Asaphe": "vibrato=f=5.4:d=0.16,",
           "La Serrure": "highpass=f=240,aecho=0.85:0.55:7|13|19:0.40|0.28|0.18,",
           **{nom: "highpass=f=110,equalizer=f=430:t=q:w=1.3:g=4,aecho=0.9:0.55:4|9|16:0.34|0.24|0.15,"
              for nom in ("Tricouillard", "Flûtiau", "Bourdon", "Aubépine", "Copeau")},
           "La Maison": "equalizer=f=210:t=q:w=1.1:g=4,lowpass=f=5200,aecho=0.85:0.7:23|51|97|180:0.32|0.25|0.18|0.12,",
           "La Brodeuse": "highpass=f=130,equalizer=f=3400:t=q:w=1.2:g=3,aecho=0.88:0.72:29|61|127|241|397:0.30|0.24|0.18|0.13|0.08,",
           "Tram Z": "highpass=f=260,lowpass=f=3900,equalizer=f=900:t=q:w=1.2:g=4,aecho=0.85:0.6:11|23|41:0.34|0.22|0.14,",
           "Président Jabot": "highpass=f=190,equalizer=f=1500:t=q:w=1.0:g=3,aecho=0.9:0.5:9|17:0.24|0.14,",
           "Haut-parleur de la caserne": "highpass=f=420,lowpass=f=3400,aecho=0.8:0.6:95|190:0.25|0.13,"}
# Une annonce en bas de l'écran : « Nom : « réplique » », ligne par ligne (scripts/sons.gd, _replique).
ANNONCE = re.compile(r"^([^«»:]+) : « (.+) »")
TAUX = 22050


def empreinte(qui, texte):
    return hashlib.md5((qui + "|" + texte).encode("utf-8")).hexdigest()[:16]


# Les noms que les voix écorchent, écrits comme ils s'entendent (« Guillaume » devenait « Dionne »).
PRONONCE = {"Guillaume": "Guihome", "Sebille": "Sébille"}


def a_dire(texte):
    """Ce que la voix prononce : sans guillemets ni astérisques, avec les symboles écrits en mots."""
    t = texte.replace("«", "").replace("»", "").replace("*", "").replace("#", "").replace("™", "")
    for ecrit, entendu in PRONONCE.items():
        t = re.sub(r"\b%s\b" % ecrit, entendu, t)
    t = re.sub(r"(\d+),(\d+) €", r"\1 euros \2", t)
    t = t.replace(" €", " euros").replace(" %", " pour cent").replace("MDR", "mort de rire")
    t = t.replace("…", "...").replace("\n", " ")
    # Un mot crié en capitales serait épelé lettre par lettre.
    t = re.sub(r"\b[A-ZÀ-Ý]{4,}\b", lambda m: m.group(0).lower(), t)
    return re.sub(r"\s+", " ", t).strip()


_UNITES = ("zéro un deux trois quatre cinq six sept huit neuf dix onze douze treize quatorze quinze seize dix-sept dix-huit dix-neuf").split()
_DIZAINES = {2: "vingt", 3: "trente", 4: "quarante", 5: "cinquante", 6: "soixante", 7: "soixante", 8: "quatre-vingt", 9: "quatre-vingt"}


def en_lettres(n):
    """De 0 à 2999 : Supertonic se perd dans les années (« 1998 ») et dans les prix (« 99 »)."""
    if n < 20:
        return _UNITES[n]
    if n < 100:
        d, u = n // 10, n % 10
        if d in (7, 9):
            u += 10
        if u == 0:
            return _DIZAINES[d] + ("s" if d == 8 else "")
        return _DIZAINES[d] + (" et " if u in (1, 11) and d < 8 else "-") + _UNITES[u]
    grand, nom = (1000, "mille") if n >= 1000 else (100, "cent")
    tete, reste = n // grand, n % grand
    return ((en_lettres(tete) + " " if tete > 1 else "") + nom + (" " + en_lettres(reste) if reste else "")).strip()


def annees(texte):
    return re.sub(r"\b(?:[12]\d{3}|[2-9]\d)\b", lambda m: en_lettres(int(m.group(0))), texte)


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
            # « autres » : ce que la même personne dit à la place, les fois suivantes (dialogue.gd).
            vues += [(n.get("qui", ""), t) for t in [n.get("texte", "")] + n.get("autres", []) if t.strip() and t != "…"]
    survie = json.load(open(os.path.join(projet, "donnees/survie.json"), encoding="utf-8"))
    transports = json.load(open(os.path.join(projet, "donnees/transports.json"), encoding="utf-8"))
    guide = json.load(open(os.path.join(projet, "donnees/guide.json"), encoding="utf-8"))
    accueil = json.load(open(os.path.join(projet, "donnees/accueil.json"), encoding="utf-8"))
    squats = json.load(open(os.path.join(projet, "donnees/squats.json"), encoding="utf-8"))
    vues += list(annonces([d.get("curiosites", {}), d.get("reperes", {}), d.get("domaine", {}), d.get("couchant", {}),
                           d.get("sommets", {}), d.get("escalade", {}), survie, transports, guide["fil"], squats]))
    # Le dessous (outils/dessous/textes.py) : les scènes, les causeries, et tout ce qui se dit en passant.
    dessous = json.load(open(os.path.join(projet, "donnees/dessous.json"), encoding="utf-8"))
    for dial in list(dessous["scenes"].values()) + [c for liste in dessous["causeries"].values() for c in liste]:
        for n in dial["noeuds"].values():
            vues += [(n["qui"], t) for t in [n["texte"]] + n.get("autres", []) if t.strip() and t != "…" and not n.get("muet")]
    vues += list(annonces([v for k, v in dessous.items() if k not in ("scenes", "causeries")]))
    # Le livre et l'écran-titre : les conseils de Pixel, les saynètes, et ce que le roi pense de chaque bouton.
    vues += [("Pixel", t) for t in list(guide["conseils"].values()) + list(guide["recueils"].values())]
    vues += [(qui, texte) for scene in accueil["saynetes"] for qui, texte, *_ in scene]
    vues += [("René", t) for t in accueil["boutons"].values()]
    # Le pigeonnier (scripts/page_pigeonnier.gd).
    colombier = json.load(open(os.path.join(projet, "donnees/colombier.json"), encoding="utf-8"))
    vues += [(qui, t) for phrases in colombier.values() for qui, t in phrases]
    # Les chasses au trésor (outils/tresors/textes.py).
    tresors = json.load(open(os.path.join(projet, "donnees/tresors.json"), encoding="utf-8"))
    vues += list(annonces(tresors))
    serrure = tresors["serrure"]
    vues += [(qui, t) for scene in ("rencontre", "adieu") for qui, t in serrure[scene]]
    vues += [("La Serrure", t) for sorte in ("salut", "juste", "encore", "derniere", "derogation") for t in serrure[sorte]]
    for e in [e for c in tresors["chasses"] for e in c["etapes"]]:
        vues += [("Pixel", e["vrai"]), ("La Serrure", e["question"])] + [("La Serrure", r[1]) for r in e["reponses"][1:]]
    # La section équestre (scripts/ecurie.gd) : ce que disent le roi, le planton et le haut-parleur de la caserne.
    vues += list(annonces(json.load(open(os.path.join(projet, "donnees/chevaux.json"), encoding="utf-8"))["dits"]))
    # Les vingt monuments (scripts/visites.gd) : ce que dit le roi en y entrant.
    vues += list(annonces(json.load(open(os.path.join(projet, "donnees/monuments.json"), encoding="utf-8"))["dits"]))
    # Les sculptures de la Maison d'Adam, le soir, une fois leur affaire finie (scripts/maison_bavarde.gd), et ce que la
    # maison raconte pendant qu'elle se rebâtit (RECIT, scripts/souvenir_maison.gd).
    vues += [(ligne[0], ligne[1]) for reserve in d["bavardages"].values() for b in reserve if isinstance(b, dict) for ligne in b["lignes"]]
    # De même pour la nuit de la cathédrale (scripts/orgue.gd) et la grande scène de la Brodeuse.
    for script in ("souvenir_maison", "orgue", "scene_brodeuse", "ligne_z", "piquet", "roucoulade"):
        vues += re.findall(r'"([^"«:]+) : « ([^"]+) »"', open(os.path.join(projet, "scripts/%s.gd" % script), encoding="utf-8").read())
    # Les vrais souvenirs du roi (scripts/souvenirs.gd) : il raconte, Pixel vérifie.
    memoire = json.load(open(os.path.join(projet, "donnees/souvenirs.json"), encoding="utf-8"))
    vues += [("René", t) for f in memoire["souvenirs"].values() for t in f["recit"]]
    vues += [(qui, t) for qui, t in memoire["dits"].values()]
    # Les phrases écrites dans le code même : Sons.dire("Nom", "réplique").
    for chemin in sorted(glob.glob(os.path.join(projet, "scripts/*.gd"))):
        vues += re.findall(r'Sons\.dire\("([^"]+)", "([^"]+)"', open(chemin, encoding="utf-8").read())
    # Les invitations : ce que René répond à table, et la voix qui sort de la cave (outils/gens/soirees.py).
    sys.path.insert(0, os.path.join(projet, "outils/gens"))
    import soirees
    vues += [(soirees.AUTRES[qui], t) for s in soirees.charger() for qui, t, _ in soirees.toutes_les_repliques(s) if qui in soirees.AUTRES]
    # Les arrêts : la voix du tram les annonce tous, et le roi aussi quand on lui confie le micro.
    reseau = json.load(open(os.path.join(projet, "donnees/reseau.json"), encoding="utf-8"))
    for nom in dict.fromkeys(p[1].removesuffix(", retour") for p in reseau["poteaux"]):
        vues.append(("Voix du tram", transports["reseau"]["annonce"] % nom))
        vues.append(("René", transports["reseau"]["annonce_roi"] % nom))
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


# --- Moteurs -----------------------------------------------------------------------------

_modeles = {}


def _piper(dossier, nom, locuteur, texte, lenteur):
    try:
        from piper_tts import PiperVoice, SynthesisConfig    # le nouveau nom du paquet
    except ImportError:
        from piper import PiperVoice, SynthesisConfig
    if nom not in _modeles:
        _modeles[nom] = PiperVoice.load(os.path.join(dossier, "fr_FR-%s.onnx" % nom))
    tampon = io.BytesIO()
    with wave.open(tampon, "wb") as w:
        _modeles[nom].synthesize_wav(texte, w, syn_config=SynthesisConfig(speaker_id=locuteur, length_scale=lenteur))
    tampon.seek(0)
    with wave.open(tampon) as w:
        son = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
    return son, _modeles[nom].config.sample_rate


def _supertonic(dossier, timbre, texte, lenteur, graine):
    from supertonic import TTS
    from supertonic.core import Style
    if SUPERTONIC not in _modeles:
        _modeles[SUPERTONIC] = TTS(model=SUPERTONIC, model_dir=os.path.join(dossier, SUPERTONIC),
                                   auto_download=False, intra_op_num_threads=1)
    moteur = _modeles[SUPERTONIC]
    styles = [moteur.get_voice_style(t) for t in timbre.split("+")]
    style = Style(np.mean([x.ttl for x in styles], axis=0).astype(np.float32),
                  np.mean([x.dp for x in styles], axis=0).astype(np.float32))
    np.random.seed(graine % 2 ** 32)   # la même réplique donne toujours le même fichier
    son, _ = moteur.synthesize(texte, voice_style=style, lang="fr", total_steps=10, speed=1.0 / lenteur)
    return np.asarray(son, np.float32).reshape(-1), moteur.sample_rate


def _rhabiller(son, taux, sorte):
    """Refait la phase du son, tranche par tranche : nulle, la voix devient celle d'un robot ;
    tirée au sort sur des tranches très courtes, elle chuchote."""
    n = int(taux * (0.040 if sorte == "robot" else 0.012)) // 2 * 2
    pas = n // 4
    fenetre = np.hanning(n)
    alea = np.random.default_rng(49)
    sortie = np.zeros(len(son) + n)
    for i in range(0, len(son) - n, pas):
        force = np.abs(np.fft.rfft(son[i:i + n] * fenetre))
        phase = np.zeros(len(force)) if sorte == "robot" else alea.uniform(0, 2 * np.pi, len(force))
        tranche = np.fft.irfft(force * np.exp(1j * phase), n)
        sortie[i:i + n] += (np.fft.fftshift(tranche) if sorte == "robot" else tranche) * fenetre
    return (sortie / max(np.abs(sortie).max(), 1e-6) * 0.8).astype(np.float32)


def fabriquer(travail):
    dossier, fichier, qui, texte, essai = travail
    nom, locuteur, lenteur, hauteur = voix_de(qui, texte)
    # La hauteur se règle en relisant plus vite : la lenteur compense, pour garder le même débit.
    if nom == SUPERTONIC:
        son, taux = _supertonic(dossier, locuteur, annees(a_dire(texte)), lenteur * hauteur, int(empreinte(qui, texte), 16) + essai)
    else:
        son, taux = _piper(dossier, nom, locuteur, a_dire(texte), lenteur * hauteur)
    if qui in EFFETS:
        son = _rhabiller(son, taux, EFFETS[qui])
    filtre = "asetrate=%d,aresample=%d,%sloudnorm=I=-18:TP=-2" % (int(taux * hauteur), TAUX, FILTRES.get(qui, ""))
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "f32le", "-ar", str(taux), "-ac", "1", "-i", "-",
                    "-af", filtre, "-ac", "1", "-ar", str(TAUX), "-c:a", "libvorbis", "-q:a", "2", fichier],
                   input=son.tobytes(), check=True)


def main():
    args = sys.argv[1:]
    refaire = set()
    if "--refaire" in args:
        i = args.index("--refaire")
        refaire = set(args[i + 1].split(";"))
        del args[i:i + 2]
    dossier = args[0]
    projet = args[1] if len(args) > 1 else "."
    sortie = os.path.join(projet, "sons/voix")
    os.makedirs(sortie, exist_ok=True)
    # Les répliques que la reconnaissance vocale n'avait pas comprises : un autre tirage.
    essais = {}
    carnet = os.path.join(projet, "outils/voix/essais.json")
    if os.path.exists(carnet):
        essais = json.load(open(carnet, encoding="utf-8"))
    gardees = set()
    travaux = []
    for qui, texte in repliques(projet):
        nom = empreinte(qui, texte)
        gardees.add(nom + ".ogg")
        fichier = os.path.join(sortie, nom + ".ogg")
        if qui in refaire or nom in refaire or not os.path.exists(fichier):
            travaux.append((dossier, fichier, qui, texte, int(essais.get(nom, 0))))
    if travaux:
        with ProcessPoolExecutor(min(os.cpu_count() or 1, 4)) as equipe:
            for k, _ in enumerate(equipe.map(fabriquer, travaux), 1):
                if k % 25 == 0 or k == len(travaux):
                    print("%d / %d" % (k, len(travaux)), flush=True)
    # On retire les voix des répliques qui n'existent plus.
    for f in os.listdir(sortie):
        if f.endswith(".ogg") and f not in gardees:
            os.remove(os.path.join(sortie, f))
    print("%d répliques en voix dans %s" % (len(gardees), sortie))


if __name__ == "__main__":
    main()
