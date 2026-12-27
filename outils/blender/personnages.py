"""Fabrique les personnages du jeu avec Blender (module bpy) et les exporte en glTF.

Utilisation :  python3 outils/blender/personnages.py modeles [noms…]
(ou, avec Blender installé :  blender -b -P outils/blender/personnages.py -- modeles)

Chaque personnage est un seul maillage en couleurs de sommet, attaché à un squelette commun, avec quatre animations
en boucle : repos, marche, course, sprint. Son corps vient de corps.py, sa coiffure de coiffures.py. Son visage et les motifs
de ses vêtements sont dessinés par le shader toon_perso.gdshader : ce qu'il doit savoir d'eux est écrit à côté, dans
donnees/visages.json, avec les vitesses où les pieds ne glissent pas.
Le visage regarde vers +Y dans Blender, donc vers -Z dans Godot.
"""
import json
import math
import os
import sys

import bpy
from mathutils import Matrix, Quaternion, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import attirail  # noqa: E402
import foule  # noqa: E402
from coiffures import chapeau, cheveux  # noqa: E402
from corps import ACCENT, CHEVEUX, MANCHES, PEAU, UNI, X, Y, Z, Anneau, Corps, Modele, entre, foncer, lin, lisse  # noqa: E402, F401
from gens import GENS  # noqa: E402

GROSSEUR_TETE = 1.17
## Le jeu réduit un peu les modèles (scripts/personnage.gd) : les vitesses écrites dans visages.json en tiennent compte.
ECHELLE = 0.93

SQUELETTE = {
    # nom : (tête, queue, parent)
    "bassin": ((0, 0, 0.90), (0, 0, 1.00), None),
    "torse": ((0, 0, 1.00), (0, 0, 1.36), "bassin"),
    "tete": ((0, 0, 1.40), (0, 0, 1.70), "torse"),
}
for cote, sx in (("G", 1.0), ("D", -1.0)):
    SQUELETTE["bras_" + cote] = ((sx * 0.215, 0, 1.30), (sx * 0.235, 0, 1.03), "torse")
    SQUELETTE["avant_bras_" + cote] = ((sx * 0.235, 0, 1.03), (sx * 0.245, 0.02, 0.80), "bras_" + cote)
    SQUELETTE["cuisse_" + cote] = ((sx * 0.09, 0, 0.88), (sx * 0.09, 0, 0.47), "bassin")
    SQUELETTE["tibia_" + cote] = ((sx * 0.09, 0, 0.47), (sx * 0.09, 0, 0.08), "cuisse_" + cote)
    SQUELETTE["pied_" + cote] = ((sx * 0.09, 0, 0.08), (sx * 0.09, 0.14, 0.03), "tibia_" + cote)


def construire_maillage(p):
    """p : dictionnaire de couleurs et d'options (voir PERSONNAGES)."""
    m = Corps()
    for nom in SQUELETTE:
        m._indice(nom)
    haut, bas, tignasse = p["haut"], p["bas"], p["cheveux"]
    accent = p.get("accent", 0xF2C94C)
    m.zones = {accent: ACCENT, tignasse: CHEVEUX}
    if haut != accent:
        m.zones[haut] = MANCHES
    m.zones[p["peau"]] = PEAU
    m.torse(p)
    m.manches(p)
    m.cou(p)
    m.col(p)
    m.jambes(p)
    if p.get("jupe"):
        m.jupe(p)
    m.chaussures(p)
    tient = attirail.tient(p)
    tient["D"] |= bool(p.get("perche") or p.get("guidon") or p.get("sacoche") or p.get("mallette"))
    tient["G"] |= bool(p.get("cabas"))
    for cote in ("G", "D"):
        m.main(cote, p, tient[cote])
    m.tete(p)
    cheveux(m, p)
    chapeau(m, p)
    attirail.coiffe(m, p)
    accessoires(m, p)
    attirail.attirail(m, p, devant, bandouliere, cercle)
    m.grossir_la_tete(p.get("grosseur_tete", GROSSEUR_TETE))
    return m


def accessoires(m, p):
    """Ce que porte le personnage par-dessus ses vêtements."""
    tignasse, accent = p["cheveux"], p.get("accent", 0xF2C94C)
    if p.get("echarpe"):
        laine = p["echarpe"] if isinstance(p["echarpe"], int) and p["echarpe"] is not True else accent
        m.volume([Anneau((0, 0.004, 1.350), 0.086, 0.080, "torse", ax=X, ay=Y), Anneau((0, 0.006, 1.372), 0.104, 0.098, "torse", ax=X, ay=Y),
                  Anneau((0, 0.004, 1.402), 0.098, 0.092, {"torse": 0.7, "tete": 0.3}, ax=X, ay=Y), Anneau((0, 0.000, 1.422), 0.076, 0.072, {"torse": 0.6, "tete": 0.4}, ax=X, ay=Y)],
                 laine, m.zones.get(laine, UNI), 16, relief=lambda a, i, t: 1.0 + 0.04 * math.sin(a * 5 + i))
        m.lame([(0.046, 0.092, 1.388), (0.060, 0.132, 1.290), (0.066, 0.128, 1.140)], (0.034, 0.038, 0.036), 0.012, laine, "torse", vers=(0.2, 1, 0.1), zone=m.zones.get(laine, UNI))
        m.lame([(-0.010, -0.090, 1.388), (-0.040, -0.128, 1.300), (-0.050, -0.124, 1.180)], (0.034, 0.038, 0.036), 0.012, laine, "torse", vers=(-0.2, -1, 0.1), zone=m.zones.get(laine, UNI))
    if p.get("sac"):
        cuir = p.get("sac2", 0x6B4F3A)
        m.volume([Anneau((0, -0.150, 0.990), 0.108, 0.052, "torse", 3.4, ax=X, ay=Y), Anneau((0, -0.158, 1.030), 0.124, 0.064, "torse", 3.2, ax=X, ay=Y),
                  Anneau((0, -0.160, 1.180), 0.122, 0.064, "torse", 3.0, ax=X, ay=Y), Anneau((0, -0.150, 1.270), 0.108, 0.054, "torse", 2.8, ax=X, ay=Y),
                  Anneau((0, -0.136, 1.310), 0.070, 0.030, "torse", 2.6, ax=X, ay=Y)], accent, ACCENT, 16, (True, True), bombe=0.004)
        m.volume([Anneau((0, -0.215, 1.025), 0.084, 0.018, "torse", 3.4, ax=X, ay=Y), Anneau((0, -0.222, 1.060), 0.090, 0.024, "torse", 3.2, ax=X, ay=Y),
                  Anneau((0, -0.218, 1.130), 0.086, 0.018, "torse", 3.2, ax=X, ay=Y)], cuir, UNI, 14, (True, True))
        for sx in (1, -1):
            m.lame([(sx * 0.075, -0.110, 1.318), (sx * 0.112, -0.020, 1.352), (sx * 0.112, 0.080, 1.300), (sx * 0.128, 0.098, 1.180), (sx * 0.140, 0.020, 1.060), (sx * 0.110, -0.110, 1.020)],
                   (0.017, 0.017, 0.015), 0.007, cuir, "torse", zone=UNI, etapes=9)
    if p.get("cabas"):
        # Un sac de courses en toile dans la main droite, d'où dépassent des poireaux et une baguette.
        toile = p["cabas"]
        a = "avant_bras_G"
        m.volume([Anneau((0.262, 0.030, 0.400), 0.040, 0.118, a, 3.2, ax=X, ay=Y), Anneau((0.262, 0.030, 0.430), 0.054, 0.132, a, 3.0, ax=X, ay=Y),
                  Anneau((0.262, 0.030, 0.610), 0.058, 0.138, a, 2.8, ax=X, ay=Y)], toile, UNI, 14, (True, True), bombe=-0.03)
        for sx in (1, -1):
            m.volume([Anneau((0.262 + sx * 0.040, 0.030 + 0.070 * math.cos(math.pi * k / 6.0), 0.605 + 0.100 * math.sin(math.pi * k / 6.0)), 0.007, 0.007, a) for k in range(7)], toile, UNI, 5)
        m.tube((0.258, 0.100, 0.500), (0.270, 0.165, 0.790), 0.026, 0.022, 0xD9A860, a, 8)
        for k in range(3):
            m.lame([(0.256 + 0.012 * k, -0.030 + 0.014 * k, 0.560), (0.258 + 0.014 * k, -0.050 + 0.010 * k, 0.690), (0.262 + 0.020 * k, -0.085 + 0.020 * k, 0.800)], (0.012, 0.020, 0.0), 0.006,
                   0x5F9A4A if k % 2 else 0x7DB65C, a, vers=(1, 0, 0), zone=UNI, etapes=3)
    if p.get("mallette"):
        cuir, a = p["mallette"], "avant_bras_D"       # la main droite reste libre pour téléphoner
        m.volume([Anneau((-0.256, 0.028, 0.470), 0.036, 0.170, a, 6.0, ax=X, ay=Y), Anneau((-0.256, 0.028, 0.480), 0.040, 0.174, a, 6.0, ax=X, ay=Y),
                  Anneau((-0.256, 0.028, 0.660), 0.040, 0.174, a, 6.0, ax=X, ay=Y), Anneau((-0.256, 0.028, 0.672), 0.034, 0.168, a, 6.0, ax=X, ay=Y)], cuir, UNI, 16, (True, True))
        m.volume([Anneau((-0.250, 0.028 + 0.042 * math.cos(math.pi * k / 5.0), 0.672 + 0.032 * math.sin(math.pi * k / 5.0)), 0.008, 0.008, a) for k in range(6)], foncer(cuir, 0.6), UNI, 6)
        for sy in (1, -1):
            m.boule((-0.298, 0.028 + sy * 0.090, 0.640), (0.004, 0.018, 0.012), 0xE8C860, a, 6, 4)
    if p.get("tote"):
        # Un sac plat à l'épaule.
        toile = p["tote"]
        m.volume([Anneau((-0.208, -0.030, 0.905), 0.024, 0.118, "torse", 3.4, ax=X, ay=Y), Anneau((-0.212, -0.030, 0.930), 0.034, 0.128, "torse", 3.2, ax=X, ay=Y),
                  Anneau((-0.206, -0.030, 1.090), 0.030, 0.126, "torse", 3.2, ax=X, ay=Y)], toile, UNI, 14, (True, True), bombe=-0.02)
        for sx in (1, -1):
            m.volume([Anneau((entre(-0.206, -0.166, math.sin(math.pi * k / 8.0)), -0.030 + sx * 0.004 + 0.070 * math.cos(math.pi * k / 8.0), 1.085 + 0.265 * math.sin(math.pi * k / 8.0) ** 0.7), 0.006, 0.006, "torse") for k in range(9)], toile, UNI, 5)
    if p.get("cravate"):
        soie = p["cravate"]
        ou = [(0, devant(p, 0, z) + 0.008, z) for z in (1.325, 1.270, 1.235, 1.180, 1.130, 1.080)]
        m.lame([(0, 0.066, 1.378), (0, devant(p, 0, 1.345) + 0.012, 1.345), (0, devant(p, 0, 1.315) + 0.010, 1.315)], (0.011, 0.015, 0.011), 0.010, soie, "torse", vers=(0, 1, 0.3), zone=m.zones.get(soie, UNI), etapes=3)
        m.lame(ou, (0.010, 0.020, 0.0), 0.007, soie, "torse", vers=(0, 1, 0), zone=m.zones.get(soie, UNI), etapes=6)
    if p.get("noeud_pap"):
        teinte = p["noeud_pap"]
        for sx in (1, -1):
            m.lame([(sx * 0.004, 0.080, 1.366), (sx * 0.028, 0.082, 1.368), (sx * 0.056, 0.074, 1.368)], (0.010, 0.022, 0.028), 0.010, teinte, "torse", vers=(0, 1, 0.2), zone=UNI, etapes=3)
        m.boule((0, 0.086, 1.366), (0.013, 0.012, 0.014), teinte, "torse", 8, 6)
    if p.get("lunettes"):
        verres(m, p["lunettes"], True)
    if p.get("montures"):
        verres(m, p["montures"], False)
    if p.get("lunettes_front"):
        # Des lunettes de soleil remontées dans les cheveux.
        for sx in (1, -1):
            c = m.crane(sx * 26, 42, 1.22)
            m.volume([Anneau(c, 0.040, 0.036, "tete"), Anneau(c + (c - m.CENTRE).normalized() * 0.010, 0.036, 0.032, "tete")], p["lunettes_front"], UNI, 12, (True, True), bombe=0.004)
        m.volume([_fil(m.crane(-10 + 20 * k / 4.0, 44, 1.24), 0.006) for k in range(5)], p["lunettes_front"], UNI, 5)
    if p.get("moustache"):
        for sx in (1, -1):
            m.lame([(sx * 0.002, 0.146, 1.4835), (sx * 0.030, 0.146, 1.4800), (sx * 0.062, 0.130, 1.4715)], (0.011, 0.013, 0.0), 0.010, tignasse, "tete", vers=(0, 1, 0.1), etapes=4)
    if p.get("bacchantes"):
        # Grande moustache blanche en guidon de vélo.
        for sx in (1, -1):
            m.lame([(sx * 0.002, 0.148, 1.486), (sx * 0.045, 0.150, 1.474), (sx * 0.088, 0.128, 1.484), (sx * 0.108, 0.120, 1.520)], (0.014, 0.019, 0.0), 0.015, tignasse, "tete", vers=(0, 1, 0.1), etapes=6)
    if p.get("barbe"):
        # Une barbe en pointe, longue ou courte, qui bouge avec la tête.
        long = 0.20 if p["barbe"] is True else float(p["barbe"])
        pente = Vector((0, 1.0, -0.62)).normalized()
        m.volume([Anneau((0, 0.020, 1.512), 0.134, 0.146, "tete", 2.2, ax=X, ay=pente), Anneau((0, 0.026, 1.494), 0.134, 0.152, "tete", 2.2, ax=X, ay=pente),
                  Anneau((0, 0.034, 1.462), 0.116, 0.140, "tete", 2.2, ax=X, ay=pente), Anneau((0, 0.060, 1.412), 0.084, 0.096, "tete", 2.1, ax=X, ay=pente),
                  Anneau((0, 0.092, 1.398 - long * 0.45), 0.058, 0.048, "tete", ax=X, ay=Y), Anneau((0, 0.112, 1.398 - long), 0.012, 0.010, "tete", ax=X, ay=Y)],
                 tignasse, CHEVEUX, 16, (False, True), relief=lambda a, i, t: 1.0 + 0.05 * math.cos(a * 8) * min(1, i))
        for sx in (1, -1):
            m.lame([(sx * 0.141, 0.020, 1.585), (sx * 0.142, 0.032, 1.530), (sx * 0.122, 0.080, 1.468)], (0.016, 0.024, 0.0), 0.012, tignasse, "tete", etapes=4)
    if p.get("casque"):
        # Casque audio sur les oreilles.
        teinte = p["casque"]
        for sx in (1, -1):
            m.volume([Anneau((sx * 0.158, -0.008, 1.545), 0.046, 0.054, "tete", ax=Y, ay=Z), Anneau((sx * 0.176, -0.008, 1.545), 0.050, 0.058, "tete", ax=Y, ay=Z),
                      Anneau((sx * 0.192, -0.008, 1.545), 0.034, 0.040, "tete", ax=Y, ay=Z)], teinte, UNI, 14, (True, True), bombe=0.004)
        m.volume([_fil((0.180 * math.cos(math.pi * k / 12.0), -0.012, 1.560 + 0.206 * math.sin(math.pi * k / 12.0)), 0.013) for k in range(13)], teinte, UNI, 7)
    if p.get("tablier"):
        # Tablier de commerçant : bavette, pan jusqu'aux genoux, poche, et le nœud dans le dos.
        teinte = p["tablier"]
        nappe(m, p, [(1.300, 0.55), (1.235, 0.66), (1.160, 0.78), (1.075, 0.96), (1.000, 1.20)], 0.007, teinte, "torse")
        ourlet = 0.52
        nappe(m, p, [(1.005, 1.28), (0.930, 1.28), (0.840, 1.22), (0.740, 1.18), (0.640, 1.15), (ourlet, 1.12)], 0.010, teinte, "bassin", pan=True)
        nappe(m, p, [(0.870, 0.62), (0.770, 0.60)], 0.018, foncer(teinte, 0.90), "bassin", pan=True)
        for sx in (1, -1):
            m.lame([(sx * 0.052, devant(p, 0.052, 1.300) + 0.006, 1.300), (sx * 0.072, 0.060, 1.362), (sx * 0.050, -0.055, 1.398)], (0.010, 0.010, 0.010), 0.005, teinte, "torse", zone=UNI, etapes=4)
            m.lame([(sx * 0.006, -0.100, 1.004), (sx * 0.055, -0.128, 1.020), (sx * 0.075, -0.118, 0.985)], (0.010, 0.022, 0.012), 0.006, teinte, "bassin", vers=(0, -1, 0), zone=UNI, etapes=4)
            m.lame([(sx * 0.006, -0.104, 1.000), (sx * 0.026, -0.124, 0.940), (sx * 0.034, -0.122, 0.860)], (0.010, 0.014, 0.012), 0.005, teinte, "bassin", vers=(0, -1, 0), zone=UNI, etapes=3)
        m.volume([Anneau((0, 0, 0.990), 0.146, 0.108, "bassin", 2.2, ax=X, ay=Y), Anneau((0, 0, 1.012), 0.142, 0.104, {"bassin": 0.6, "torse": 0.4}, 2.2, ax=X, ay=Y)], teinte, UNI, 16)
    if p.get("fourrure"):
        # Col en fausse fourrure du blouson, fermeture à glissière, mitaines.
        for k in range(13):
            a = math.tau * k / 13
            m.boule((0.092 * math.sin(a), 0.080 * math.cos(a) + 0.002, 1.376 + 0.008 * (k % 2)), (0.037, 0.036, 0.032), p["fourrure"], "torse", 8, 6)
        m.lame([(0, devant(p, 0, 0.985) + 0.002, 0.985), (0, devant(p, 0, 1.15) + 0.002, 1.150), (0, devant(p, 0, 1.31) + 0.002, 1.310)], (0.006, 0.006, 0.006), 0.004, 0xE8E4D8, "torse", vers=(0, 1, 0), zone=UNI, etapes=4)
    if p.get("uniforme"):
        # Tunique du guet : col montant, deux rangs de boutons, épaulettes, gants blancs, ceinturon.
        teinte = p["uniforme"]
        m.volume([Anneau((0, 0, 1.340), 0.064, 0.057, "torse", ax=X, ay=Y), Anneau((0, 0, 1.384), 0.064, 0.0595, "torse", ax=X, ay=Y), Anneau((0, -0.003, 1.414), 0.057, 0.056, "torse", ax=X, ay=Y),
                  Anneau((0, -0.004, 1.416), 0.048, 0.046, "torse", ax=X, ay=Y)], teinte, UNI, 16)
        ceinturon(m, 0xF6F4EE, 0xF2C94C)
        for z in (1.060, 1.120, 1.180, 1.240):
            for sx in (1, -1):
                x = 0.040 + 0.13 * (z - 1.05)
                m.boule((sx * x, devant(p, x, z) + 0.003, z), (0.0115, 0.007, 0.0115), 0xF2C94C, "torse", 8, 5)
        for sx in (1, -1):
            m.boule((sx * 0.176, 0, 1.352), (0.052, 0.050, 0.016), 0xF2C94C, "torse", 12, 5)
            for k in range(6):
                a = -0.9 + 0.36 * k
                m.tube((sx * (0.176 + 0.050 * math.cos(a)), 0.050 * math.sin(a), 1.350), (sx * (0.180 + 0.056 * math.cos(a)), 0.054 * math.sin(a), 1.318), 0.008, 0.006, 0xF2C94C, "torse", 5)
            m.volume([Anneau((sx * 0.2435, 0.016, 0.838), 0.0445, 0.0445, "avant_bras_" + ("G" if sx > 0 else "D")), Anneau((sx * 0.2455, 0.020, 0.790), 0.047, 0.047, "avant_bras_" + ("G" if sx > 0 else "D"))],
                     teinte, UNI, 11, (False, True))
    if p.get("sifflet"):
        # Le sifflet au bout de son cordon, et une écharpe de cheffe en travers du buste.
        m.lame([(0.040, 0.060, 1.386), (0.034, 0.104, 1.300), (0.014, devant(p, 0.01, 1.21) + 0.016, 1.212)], (0.004, 0.004, 0.004), 0.004, 0xF6F4EE, "torse", vers=(0, 1, 0), zone=UNI)
        m.boule((0.010, devant(p, 0.01, 1.2) + 0.020, 1.198), (0.022, 0.015, 0.018), 0xF2C94C, "torse", 10, 6)
        m.tube((0.010, devant(p, 0.01, 1.2) + 0.022, 1.206), (0.010, devant(p, 0.01, 1.2) + 0.052, 1.212), 0.008, 0.008, 0xF2C94C, "torse", 6)
        bandouliere(m, p, 0xE8663C, 0.030, 0.150, -0.150)
    if p.get("manteau"):
        manteau(m, p)
    if p.get("clous"):
        # Blouson clouté et collier à pointes.
        for k in range(10):
            a = math.tau * k / 10
            m.tube((0.050 * math.sin(a), 0.048 * math.cos(a) - 0.002, 1.402), (0.080 * math.sin(a), 0.078 * math.cos(a), 1.408), 0.011, 0.0, 0xD8DCE8, "torse", 6)
        m.volume([Anneau((0, -0.004, 1.390), 0.050, 0.048, "torse", ax=X, ay=Y), Anneau((0, -0.004, 1.414), 0.049, 0.047, "torse", ax=X, ay=Y)], 0x1E1A22, UNI, 14)
        for sx in (1, -1):
            for k in range(3):
                m.tube((sx * (0.128 + 0.034 * k), 0.012, 1.352 - 0.012 * k), (sx * (0.134 + 0.040 * k), 0.012, 1.396 - 0.014 * k), 0.012, 0.0, 0xD8DCE8, "torse", 6)
        m.lame([(0.016, devant(p, 0.016, 0.985) + 0.002, 0.985), (0.030, devant(p, 0.03, 1.15) + 0.002, 1.150), (0.052, devant(p, 0.052, 1.30) + 0.002, 1.300)], (0.006, 0.006, 0.006), 0.004, 0xD8DCE8, "torse", vers=(0, 1, 0), zone=UNI, etapes=4)
        ceinturon(m, 0x1E1A22, 0xD8DCE8)
    if p.get("sacoche"):
        # Sacoche de contrôleuse en bandoulière, la pince à poinçonner dans une main, un ticket rose dans l'autre.
        cuir = p["sacoche"]
        bandouliere(m, p, cuir, 0.014, 0.140, -0.165)
        m.volume([Anneau((-0.190, 0.020, 0.800), 0.036, 0.086, "bassin", 3.6, ax=X, ay=Y), Anneau((-0.192, 0.020, 0.822), 0.044, 0.094, "bassin", 3.4, ax=X, ay=Y),
                  Anneau((-0.190, 0.020, 0.930), 0.042, 0.092, "bassin", 3.4, ax=X, ay=Y)], cuir, UNI, 14, (True, True), bombe=0.004)
        m.volume([Anneau((-0.205, 0.020, 0.872), 0.038, 0.096, "bassin", 3.4, ax=X, ay=Y), Anneau((-0.196, 0.020, 0.938), 0.046, 0.098, "bassin", 3.4, ax=X, ay=Y),
                  Anneau((-0.190, 0.020, 0.944), 0.040, 0.090, "bassin", 3.4, ax=X, ay=Y)], foncer(cuir, 0.72), UNI, 14, (True, True))
        m.boule((-0.243, 0.020, 0.884), (0.006, 0.014, 0.014), 0xF2C94C, "bassin", 8, 6)
        for s in (1, -1):
            m.tube((-0.232 + 0.010 * s, 0.045, 0.720), (-0.232 + 0.026 * s, 0.100, 0.632), 0.009, 0.010, 0xC8CCD8, "avant_bras_D", 6)
        m.tube((-0.232, 0.045, 0.722), (-0.232, 0.130, 0.770), 0.020, 0.012, 0xC8CCD8, "avant_bras_D", 8)
        m.boule((0.236, 0.075, 0.690), (0.004, 0.042, 0.028), 0xF6A8C0, "avant_bras_G", 6, 4)
    if p.get("guidon"):
        # Le guidon du départ : un disque rouge cerclé de blanc au bout d'un manche, et la montre à gousset.
        m.tube((-0.232, 0.028, 0.620), (-0.232, 0.090, 0.900), 0.011, 0.011, 0x6B4F3A, "avant_bras_D", 8)
        m.tube((-0.232, 0.093, 1.000), (-0.232, 0.107, 1.000), 0.115, 0.115, 0xF6F4EE, "avant_bras_D", 22)
        m.tube((-0.232, 0.088, 1.000), (-0.232, 0.112, 1.000), 0.088, 0.088, 0xD8342E, "avant_bras_D", 22)
        y = devant(p, 0.05, 1.17) + 0.020
        m.volume([_fil((0.010 + 0.072 * k / 6.0, y, 1.180 - 0.030 * math.sin(math.pi * k / 6.0)), 0.0042, "torse") for k in range(7)], 0xF2C94C, UNI, 5)
        m.tube((0.084, y - 0.012, 1.165), (0.084, y + 0.006, 1.165), 0.026, 0.026, 0xF2C94C, "torse", 14)
        m.tube((0.084, y + 0.002, 1.165), (0.084, y + 0.010, 1.165), 0.020, 0.020, 0xF6F4EE, "torse", 14)
    if p.get("perche"):
        # Perche à selfie, téléphone au bout.
        m.tube((-0.232, 0.028, 0.690), (-0.290, 0.560, 1.560), 0.011, 0.009, 0x2A2A30, "avant_bras_D", 7)
        c = Vector((-0.292, 0.575, 1.600))
        m.volume([Anneau(c + Vector((0, 0, -0.082)), 0.042, 0.010, "avant_bras_D", 5.0, ax=X, ay=Y), Anneau(c + Vector((0, 0, -0.078)), 0.046, 0.012, "avant_bras_D", 5.0, ax=X, ay=Y),
                  Anneau(c + Vector((0, 0, 0.078)), 0.046, 0.012, "avant_bras_D", 5.0, ax=X, ay=Y), Anneau(c + Vector((0, 0, 0.082)), 0.042, 0.010, "avant_bras_D", 5.0, ax=X, ay=Y)], 0x1E1F26, UNI, 14, (True, True))
        m.volume([Anneau(c + Vector((0, -0.0125, -0.070)), 0.039, 0.002, "avant_bras_D", 6.0, ax=X, ay=Y), Anneau(c + Vector((0, -0.0125, 0.070)), 0.039, 0.002, "avant_bras_D", 6.0, ax=X, ay=Y)], accent, UNI, 12, (True, True))
    if p.get("tampons"):
        # Deux tampons à la ceinture, portés comme des revolvers.
        ceinturon(m, 0x2A2A30, 0xC8CCD8)
        for sx in (1, -1):
            m.tube((sx * 0.176, 0.030, 0.845), (sx * 0.176, 0.030, 0.965), 0.020, 0.017, 0x6B4F3A, "bassin", 9)
            m.boule((sx * 0.176, 0.030, 0.985), (0.029, 0.029, 0.026), 0x8A6A4A, "bassin", 10, 8)
            m.volume([Anneau((sx * 0.176, 0.030, 0.788), 0.038, 0.048, "bassin", 4.0, ax=X, ay=Y), Anneau((sx * 0.176, 0.030, 0.848), 0.036, 0.046, "bassin", 4.0, ax=X, ay=Y)], 0xC8322E, UNI, 12, (True, True), bombe=0.004)


def _fil(c, r, os_="tete"):
    return Anneau(c, r, r, os_)


def cercle(m, c, r, epais, couleur, os_="tete", segs=20, haut=1.0, bombe=0.0):
    """Un anneau rond, vu de face : monture de lunettes, cerclage. `bombe` : de combien ses bords reculent."""
    anneaux = []
    for k in range(segs + 1):
        a = math.tau * k / segs
        d = Vector((math.cos(a), 0, math.sin(a) * haut))
        anneaux.append(Anneau(c + d * r + Vector((0, -bombe * d.x * d.x, 0)), epais, epais, os_, ax=Vector((math.cos(a), 0, math.sin(a))), ay=Y))
    m.volume(anneaux, couleur, UNI, 5)


def verres(m, couleur, pleins):
    """Des lunettes : deux cercles fins, un pont, des branches ; et des verres teintés si `pleins`."""
    for sx in (1, -1):
        c = Vector((sx * 0.0635, 0.158, 1.5385))
        cercle(m, c, 0.049, 0.0042, couleur, haut=0.96, bombe=0.010)
        if pleins:
            m.volume([Anneau(c + Vector((0, -0.010, 0)), 0.048, 0.046, "tete", ax=X, ay=Z), Anneau(c + Vector((sx * -0.002, -0.001, 0)), 0.045, 0.043, "tete", ax=X, ay=Z)], couleur, UNI, 18, (False, True), bombe=0.003)
        m.volume([_fil(q, 0.0040) for q in (c + Vector((sx * 0.049, -0.010, 0.006)), Vector((sx * 0.140, 0.086, 1.550)), Vector((sx * 0.158, 0.020, 1.555)), Vector((sx * 0.163, -0.010, 1.553)))], couleur, UNI, 5)
    m.volume([_fil((x, 0.158 + (0.004 if x == 0 else 0), 1.545 + (0.004 if x == 0 else 0)), 0.0042) for x in (-0.0155, 0.0, 0.0155)], couleur, UNI, 5)


def _tranches_du_buste(p):
    k, gros, buste = p.get("carrure", 0.5), p.get("ventre", 0.0), p.get("buste", 0.0)
    return [(0.945, 0.152 + 0.012 * k, 0.110 + 0.03 * gros), (1.000, 0.135 + 0.016 * k, 0.099 + 0.06 * gros), (1.075, 0.119 + 0.022 * k + 0.02 * gros, 0.088 + 0.065 * gros),
            (1.160, 0.136 + 0.024 * k, 0.098 + 0.040 * gros + 0.012 * buste), (1.235, 0.150 + 0.026 * k, 0.102 + 0.026 * buste), (1.300, 0.160 + 0.026 * k, 0.092 + 0.006 * buste),
            (1.336, 0.138 + 0.022 * k, 0.078), (1.378, 0.062, 0.055)]


def _rayons(p, z, pan=False):
    """Demi-largeur et demi-profondeur du vêtement à cette hauteur ; `pan` : ce qui tombe devant les jambes."""
    if pan and z < 0.945:
        t = min(1.0, (0.945 - z) / 0.33)
        if p.get("jupe"):
            ample, plis = p.get("evase", 1.0), 1.0 + (0.045 * min(1.0, 3.0 * t) if p.get("plis", 14) else 0.0)
            return ((0.155 + 0.010 * p.get("carrure", 0.5) + 0.085 * t ** 0.8 * ample) * plis, (0.118 + 0.030 * p.get("ventre", 0.0) + 0.088 * t ** 0.8 * ample) * plis)
        return 0.166 + 0.012 * t, 0.120 + 0.030 * p.get("ventre", 0.0) + 0.004 * t
    tr = _tranches_du_buste(p)
    if z <= tr[0][0]:
        return tr[0][1], tr[0][2]
    for (z0, a0, b0), (z1, a1, b1) in zip(tr, tr[1:]):
        if z <= z1:
            t = (z - z0) / (z1 - z0)
            return entre(a0, a1, t), entre(b0, b1, t)
    return tr[-1][1], tr[-1][2]


def devant(p, x, z):
    """La profondeur du devant du vêtement au point (x, z)."""
    rx, ry = _rayons(p, z)
    return ry * max(0.0, 1.0 - min(1.0, abs(x) / rx) ** 2.25) ** (1.0 / 2.25)


def nappe(m, p, tranches, epais, couleur, os_, pan=False, segs=8, zone=UNI, derriere=False):
    """Un pan de tissu posé sur le vêtement. `tranches` : (hauteur, demi-angle couvert), de haut en bas."""
    haut_, bas_ = [], []
    for z, demi in tranches:
        rx, ry = _rayons(p, z, pan)
        rangs = [[], []]
        for k in range(segs + 1):
            a = -demi + 2 * demi * k / segs + (math.pi if derriere else 0.0)
            for rang, e in ((rangs[0], epais), (rangs[1], epais * 0.35)):
                q = Vector(((rx + e) * math.copysign(abs(math.sin(a)) ** 0.89, math.sin(a)), (ry + e) * math.copysign(abs(math.cos(a)) ** 0.89, math.cos(a)), z))
                v = m.bm.verts.new(q)
                if os_ == "bassin" and z < 0.95:
                    k_ = 0.90 * lisse((0.95 - z) / 0.26)
                    g = lisse(0.5 + q.x / 0.22)
                    m._peser(v, {"bassin": 1.0 - k_, "cuisse_G": k_ * g, "cuisse_D": k_ * (1.0 - g)})
                else:
                    m._peser(v, os_)
                rang.append(v)
        haut_.append(rangs[0])
        bas_.append(rangs[1])
    faces = []
    n = len(tranches)
    for i in range(n - 1):
        for k in range(segs):
            faces.append((m.bm.faces.new((haut_[i][k], haut_[i][k + 1], haut_[i + 1][k + 1], haut_[i + 1][k])), 1))
            faces.append((m.bm.faces.new((bas_[i][k], bas_[i + 1][k], bas_[i + 1][k + 1], bas_[i][k + 1])), -1))
        for k in (0, segs):
            faces.append((m.bm.faces.new((haut_[i][k], haut_[i + 1][k], bas_[i + 1][k], bas_[i][k])), 0))
    for i in (0, n - 1):
        for k in range(segs):
            faces.append((m.bm.faces.new((haut_[i][k], haut_[i][k + 1], bas_[i][k + 1], bas_[i][k])), 0))
    centre = Vector((0, 0, sum(z for z, _ in tranches) / n))
    for f, cote in faces:
        f.smooth = True
        f.normal_update()
        milieu = f.calc_center_median()
        vers = Vector((milieu.x, milieu.y, 0)) * (cote if cote else 1)
        if cote == 0:
            vers = milieu - Vector((0, 0, 0)) - centre
            vers = Vector((vers.x, 0.0, vers.z))
        if f.normal.dot(vers) < 0:
            f.normal_flip()
        for l in f.loops:
            l[m.couleur] = lin(couleur)
            m._placer(l, zone, 0.5, 0.5)


def ceinturon(m, cuir, boucle):
    m.volume([Anneau((0, 0, 0.975), 0.146, 0.108, "bassin", 2.2, ax=X, ay=Y), Anneau((0, 0, 1.010), 0.140, 0.103, {"bassin": 0.7, "torse": 0.3}, 2.2, ax=X, ay=Y)], cuir, UNI, 18)
    m.volume([Anneau((0, 0.106, 0.992), 0.022, 0.018, "bassin", 4.0, ax=X, ay=Z), Anneau((0, 0.115, 0.992), 0.020, 0.016, "bassin", 4.0, ax=X, ay=Z)], boucle, UNI, 12, (False, True))


def bandouliere(m, p, cuir, large, x_haut, x_bas):
    """Une sangle en travers du buste, devant et derrière."""
    for s in (1, -1):
        pts = []
        for k in range(7):
            t = k / 6.0
            x, z = entre(x_haut, x_bas, t), entre(1.335, 0.955, t)
            pts.append((x, s * (devant(p, x, z) + 0.006), z))
        m.lame(pts, (large, large, large), 0.007, cuir, "torse", vers=(0, s, 0.1), zone=UNI, etapes=8)


def manteau(m, p):
    """Un long pardessus ouvert devant : deux pans, le dos, le col relevé et les boutons."""
    teinte = p["manteau"]
    bas_ = p.get("manteau_bas", 0.44)

    def poids(q, i):
        k = 0.85 * lisse((0.95 - q.z) / 0.30)
        g = lisse(0.5 + q.x / 0.24)
        return {"bassin": 1.0 - k, "cuisse_G": k * g, "cuisse_D": k * (1.0 - g)} if q.z < 0.98 else {"torse": 0.6, "bassin": 0.4}

    tr = [(1.015, 0.142, 0.106), (0.960, 0.158, 0.116), (0.860, 0.178, 0.134), (0.740, 0.196, 0.154), (0.600, 0.212, 0.172), (bas_, 0.226, 0.186)]
    anneaux = [Anneau((0, -0.006, z), rx, ry, "bassin", 2.2, i / 5.0, ax=X, ay=Y) for i, (z, rx, ry) in enumerate(tr)]
    m.volume(anneaux, teinte, m.zones.get(teinte, UNI), 20, relief=lambda a, i, t: 1.0 - 0.10 * t * math.exp(-(a / 0.16) ** 2) + 0.02 * t * math.cos(a * 6), poids=poids)
    dessous = [Anneau((0, -0.006, bas_ + 0.014), 0.219, 0.179, "bassin", 2.2, ax=X, ay=Y), Anneau((0, 0, 0.840), 0.12, 0.09, "bassin", 2.2, ax=X, ay=Y)]
    _, faces = m.volume(dessous, foncer(teinte, 0.45), UNI, 16, poids=lambda q, i: poids(q, 5) if i == 0 else {"bassin": 1.0})
    for f in faces:
        f.normal_flip()
    m.lame([(0.010, 0.114, 0.985), (0.012, 0.150, 0.800), (0.016, 0.176, bas_ + 0.01)], (0.004, 0.005, 0.005), 0.006, foncer(teinte, 0.55), "bassin", vers=(0, 1, 0), zone=UNI, etapes=5)
    for sx in (1, -1):
        m.lame([(sx * 0.062, -0.040, 1.412), (sx * 0.088, 0.030, 1.398), (sx * 0.060, 0.092, 1.330), (sx * 0.022, devant(p, 0.02, 1.2) + 0.012, 1.215)], (0.026, 0.036, 0.004), 0.012, teinte, "torse",
               vers=(sx * 0.5, 0.9, 0.2), zone=m.zones.get(teinte, UNI), etapes=7)
    for z in (1.150, 1.060, 0.960):
        for sx in (1, -1):
            m.boule((sx * 0.044, devant(p, 0.044, z) + (0.006 if z > 1 else 0.022), z), (0.013, 0.007, 0.013), p.get("boutons", 0x2A1E1A), "torse" if z > 1 else "bassin", 8, 5)


def rot_monde(os_pose, axe, angle):
    """Rotation autour d'un axe du monde, exprimée dans le repère de repos de l'os."""
    repos = os_pose.bone.matrix_local.to_quaternion()
    return repos.inverted() @ Quaternion(axe, angle) @ repos


def tour_monde(os_pose, r):
    """Une rotation donnée par (axe, angle) ou par un quaternion, dans les axes du monde au repos."""
    if isinstance(r, Quaternion):
        repos = os_pose.bone.matrix_local.to_quaternion()
        return repos.inverted() @ r @ repos
    return rot_monde(os_pose, *r)


# --- Marche et course -------------------------------------------------------------
# Le pied posé ne doit pas glisser : on décide où il touche le sol, et la jambe suit. Dans le repère du bassin, le
# sol défile vers l'arrière à vitesse constante ; c'est cette vitesse qu'on écrit dans visages.json.

CUISSE, TIBIA, HANCHE, CHEVILLE = 0.41, 0.39, 0.88, 0.08
PLANTE, TALON = (0.095, -0.08), (-0.055, -0.08)      # la plante et le talon, vus de la cheville (avant, haut)
ALLURES = {
    # durée en images (24 par seconde), sol parcouru par cycle, part du cycle au sol, premier contact, angles du pied, bassin
    "marche": dict(duree=24, tour=1.16, pose=0.62, avant=0.335, talon=0.30, orteils=0.80, bassin=-0.034, rebond=0.018, creux=0.0, levee=0.05, lacet=0.09),
    "course": dict(duree=16, tour=2.30, pose=0.32, avant=0.275, talon=0.06, orteils=1.02, bassin=-0.066, rebond=0.030, creux=0.17, levee=0.25, lacet=0.13),
    "sprint": dict(duree=14, tour=3.40, pose=0.21, avant=0.270, talon=0.00, orteils=1.10, bassin=-0.074, rebond=0.036, creux=0.13, levee=0.34, lacet=0.16),
}
COURSES = ("course", "sprint")


def tourne(q, a):
    return (q[0] * math.cos(a) - q[1] * math.sin(a), q[0] * math.sin(a) + q[1] * math.cos(a))


def pied_au_sol(a, p):
    """Cheville (avant, haut) et pente du pied à l'instant p (0 = contact) d'un pied posé."""
    sol = a["avant"] - a["tour"] * p
    if p < 0.16 * a["pose"]:
        pente = a["talon"] * (1.0 - p / (0.16 * a["pose"]))
        t = tourne(TALON, pente)
        return sol + TALON[0] - t[0], -t[1], pente
    debut = 0.58 * a["pose"]
    if p < debut:
        return sol, CHEVILLE, 0.0
    pente = -a["orteils"] * ((p - debut) / (a["pose"] - debut)) ** 1.5
    t = tourne(PLANTE, pente)
    return sol + PLANTE[0] - t[0], -t[1], pente


def pied(a, p):
    p %= 1.0
    if p <= a["pose"]:
        return pied_au_sol(a, p)
    # En l'air : du décollage au contact suivant, en gardant la vitesse aux deux bouts.
    q = (p - a["pose"]) / (1.0 - a["pose"])
    y0, z0, f0 = pied_au_sol(a, a["pose"])
    y1, z1, f1 = pied_au_sol(a, 0.0)
    v = -a["tour"] * (1.0 - a["pose"]) * 0.55
    h00, h10, h01, h11 = 2 * q ** 3 - 3 * q ** 2 + 1, q ** 3 - 2 * q ** 2 + q, -2 * q ** 3 + 3 * q ** 2, q ** 3 - q ** 2
    y = h00 * y0 + h10 * v + h01 * y1 + h11 * v
    z = entre(z0, z1, lisse(q)) + a["levee"] * math.sin(math.pi * q ** 0.85) * (1.0 - 0.35 * q)
    pente = entre(f0 * (1.0 + 0.25 * math.sin(math.pi * min(1.0, q * 2.0))), f1, lisse(min(1.0, q * 1.15)))
    return y, z, pente


def jambe(hanche, cheville):
    """Angles de la cuisse et du genou qui amènent la cheville au point voulu (avant, haut)."""
    dy, dz = cheville[0] - hanche[0], cheville[1] - hanche[1]
    d = min(math.hypot(dy, dz), CUISSE + TIBIA - 0.0015)
    a = math.acos(max(-1.0, min(1.0, (CUISSE ** 2 + d * d - TIBIA ** 2) / (2 * CUISSE * d))))
    k = math.acos(max(-1.0, min(1.0, (CUISSE ** 2 + TIBIA ** 2 - d * d) / (2 * CUISSE * TIBIA))))
    return math.atan2(dy, -dz) + a, -(math.pi - k), math.hypot(dy, dz) - d


def pose(nom, phi):
    """Angles (os -> liste de (axe, angle)) et déplacement du bassin (côté, haut) pour la phase phi."""
    s, c = math.sin(phi), math.cos(phi)
    r = {}
    if nom == "repos":
        # Le poids sur une jambe, l'autre genou souple ; les épaules montent avec le souffle.
        cote = 0.022
        r["bassin"] = [(Y, 0.035 + 0.006 * s)]
        r["torse"] = [(X, 0.020 * s), (Y, -0.052 - 0.008 * s), (Z, 0.05)]
        r["tete"] = [(X, -0.022 * s), (Y, 0.030), (Z, 0.03 * math.sin(phi * 0.5) - 0.03)]
        for nom_c, sg in (("G", 1), ("D", -1)):
            porteuse = nom_c == "G"
            hanche_z = HANCHE - 0.006 - sg * 0.09 * math.sin(0.035)
            cible = (0.0 if porteuse else 0.045, CHEVILLE)
            cuisse, genou, _ = jambe((0.0, hanche_z), cible)
            r["cuisse_" + nom_c] = [(X, cuisse), (Y, -0.035 - 0.006 * s - cote / 0.80 + (0.0 if porteuse else -0.030))]
            r["tibia_" + nom_c] = [(X, genou)]
            r["pied_" + nom_c] = [(X, -cuisse - genou), (Y, cote / 0.80 + (0.0 if porteuse else 0.030))]
            r["bras_" + nom_c] = [(X, 0.03 * s + (0.02 if porteuse else 0.07)), (Y, sg * (0.030 + 0.020 * s) + 0.030)]
            r["avant_bras_" + nom_c] = [(X, 0.16 if porteuse else 0.24)]
        return r, (cote, -0.006 - 0.003 * (1 - c))
    a = ALLURES[nom]
    course = nom in COURSES
    vif = 1.0 if nom == "sprint" else 0.0
    t = phi / math.tau
    lacet = a["lacet"] * math.cos(phi)
    haut = a["bassin"] - a["rebond"] * math.cos(2 * math.tau * (t - a["creux"]))
    if course:
        haut -= 0.012
    cote = 0.018 * math.sin(phi) if not course else 0.0
    ecarts = []
    r["bassin"] = [(Z, lacet), (Y, 0.030 * math.sin(phi + 0.6) * (0.5 if course else 1.0))]
    penche = -0.26 - 0.08 * vif if course else -0.045
    r["torse"] = [(X, penche + 0.02 * math.cos(2 * phi)), (Z, -lacet * (2.6 if course else 2.2)), (Y, -0.030 * math.sin(phi + 0.6))]
    r["tete"] = [(X, (0.17 if course else 0.03) - 0.02 * math.cos(2 * phi)), (Z, lacet * (1.6 if course else 1.2))]
    for nom_c, sg, dephase in (("G", 1.0, 0.5), ("D", -1.0, 0.0)):
        y, z, pente = pied(a, t + dephase)
        hanche = (-sg * 0.09 * math.sin(-lacet), HANCHE + haut)
        cuisse, genou, trop = jambe(hanche, (y, z))
        ecarts.append(trop)
        r["cuisse_" + nom_c] = [(X, cuisse), (Z, -lacet), (Y, -cote / 0.80)]
        r["tibia_" + nom_c] = [(X, genou)]
        r["pied_" + nom_c] = [(X, pente - cuisse - genou)]
        # Le bras opposé à la jambe : il part en avant quand la jambe de son côté recule.
        balance = -math.cos(phi + math.tau * dephase)
        ampl = 0.85 + 0.20 * vif if course else 0.42
        r["bras_" + nom_c] = [(X, ampl * balance - (0.10 if course else 0.0)), (Y, sg * (0.10 if course else 0.05))]
        r["avant_bras_" + nom_c] = [(X, (1.45 if course else 0.26) + (0.30 if course else 0.20) * max(0.0, balance)), (Z, sg * (0.35 if course else 0.05))]
    pose.trop = max(pose.trop, max(ecarts))
    # Ce qui trotte à côté se dandine d'une patte sur l'autre ; ce qui roule tremble à peine.
    r["compagnon"] = [(Y, pose.dandine * math.sin(phi)), (X, 0.4 * pose.dandine * math.cos(2 * phi))]
    return r, (cote, haut)


pose.trop = 0.0
pose.dandine = 0.0


def vitesse(nom):
    """La vitesse (m/s, dans le jeu) où l'animation colle au sol quand on la joue telle quelle."""
    a = ALLURES[nom]
    return a["tour"] / (a["duree"] / 24.0) * ECHELLE


def squelette_de(scene, objet):
    arm = bpy.data.armatures.new("Squelette")
    squelette = bpy.data.objects.new("Squelette", arm)
    scene.collection.objects.link(squelette)
    bpy.context.view_layer.objects.active = squelette
    bpy.ops.object.mode_set(mode="EDIT")
    for nom, (tete, queue, parent) in SQUELETTE.items():
        os_ = arm.edit_bones.new(nom)
        os_.head, os_.tail = tete, queue
        if parent:
            os_.parent = arm.edit_bones[parent]
    bpy.ops.object.mode_set(mode="OBJECT")
    objet.parent = squelette
    objet.modifiers.new("Armature", "ARMATURE").object = squelette
    squelette.animation_data_create()
    for pb in squelette.pose.bones:
        pb.rotation_mode = "QUATERNION"
    return squelette


def poser(squelette, angles, bassin, image=None):
    """Met le squelette dans une pose ; `bassin` : déplacement (côté, haut, avant)."""
    for pb in squelette.pose.bones:
        q = Quaternion()
        for r in angles.get(pb.name, []):
            q = tour_monde(pb, r) @ q
        pb.rotation_quaternion = q
        if image is not None:
            pb.keyframe_insert("rotation_quaternion", frame=image)
    pb = squelette.pose.bones["bassin"]
    # L'os du bassin est debout : son « y » est vers le haut, son « z » vers l'arrière du personnage.
    pb.location = pb.bone.matrix_local.to_3x3().inverted() @ Vector((bassin[0], bassin[2] if len(bassin) > 2 else 0.0, bassin[1]))
    if image is not None:
        pb.keyframe_insert("location", frame=image)


def exporter(chemin, couleurs=True):
    options = dict(filepath=chemin, export_format="GLB", export_yup=True, export_skins=True, export_animations=True,
                   export_animation_mode="NLA_TRACKS", export_materials="NONE", export_normals=True, export_texcoords=couleurs, export_force_sampling=True)
    if couleurs:
        options.update(export_vertex_color="ACTIVE", export_active_vertex_color_when_no_material=True)
    bpy.ops.export_scene.gltf(**options)


def fabriquer(nom_fichier, p, dossier):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    # Celui que suit une bête, un chou ou une poussette a un os de plus, planté au sol à côté de lui (foule.py).
    ou = foule.ou_compagnon(p)
    SQUELETTE.pop("compagnon", None)
    if ou:
        SQUELETTE["compagnon"] = ((ou[0], ou[1], 0.0), (ou[0], ou[1], 0.12), None)
    pose.dandine = 0.0 if not ou else (0.075 if p.get("chien") or p.get("cochon") else 0.014)
    scene = bpy.context.scene
    scene.render.fps = 24
    m = construire_maillage(p)
    maillage = m.vers_maillage("Personnage")
    m.bm.free()
    objet = bpy.data.objects.new("Personnage", maillage)
    scene.collection.objects.link(objet)
    for nom in m.noms_os:
        objet.vertex_groups.new(name=nom)
    maillage.color_attributes.active_color = maillage.color_attributes["Col"]
    maillage.color_attributes.render_color_index = 0
    squelette = squelette_de(scene, objet)
    for nom, duree in [("repos", 96)] + [(a, ALLURES[a]["duree"]) for a in ALLURES]:
        action = bpy.data.actions.new(nom)
        squelette.animation_data.action = action
        pas = 16 if nom == "repos" else duree
        for k in range(pas + 1):
            angles, bassin = pose(nom, 2 * math.pi * k / pas)
            poser(squelette, angles, bassin, 1 + duree * k / pas)
        piste = squelette.animation_data.nla_tracks.new()
        piste.name = nom
        piste.strips.new(nom, 1, action)
        squelette.animation_data.action = None
    poser(squelette, {}, (0, 0))
    exporter(f"{dossier}/{nom_fichier}.glb")
    return sum(len(f.vertices) - 2 for f in maillage.polygons)


# --- Ce que le jeu doit savoir de chacun ------------------------------------------

def lineaire(hexa):
    return [round(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4, 4) for x in lin(hexa)[:3]]


def fiche(p):
    """Le visage et les motifs, pour scripts/personnage.gd et shaders/perso.gdshaderinc."""
    f = {"iris": lineaire(p.get("iris", 0x3A2A22)), "poils": lineaire(p.get("sourcils", foncer(p["cheveux"], 0.55))),
         "oeil": p.get("oeil", [0.27, 0.30, 0.05, 0.42]), "teint": p.get("teint", [0.0, 0.0, 0.0, 0.0])}
    if p.get("frange", "meches") in ("meches", "droite", "meche") and p.get("coupe") not in ("chauve", "rase", "frise"):
        f["frange"] = 1.0
    for cle in ("humeur", "motif", "taille", "cils"):
        if cle in p:
            f[cle] = p[cle]
    for cle in ("motif_a", "motif_b", "levres"):
        if cle in p:
            f[cle] = lineaire(p[cle])
    return f


def ecrire_fiches(chemin):
    donnees = {"_": "Fabriqué par outils/blender/personnages.py : ne pas modifier à la main.",
               "allures": {nom: round(vitesse(nom), 3) for nom in ALLURES}, "visages": {nom: fiche(p) for nom, p in PERSONNAGES.items()}}
    with open(chemin, "w", encoding="utf-8") as f:
        json.dump(donnees, f, ensure_ascii=False, indent=1)


# Motifs du haut : 0 uni, 1 marinière, 2 veste sur chemise et cravate, 3 chemise boutonnée, 4 blouson à glissière, 5 carreaux, 6 pois,
# 7 dessin rond, 8 large bande, 9 gilet ouvert, 10 salopette, 11 losanges, 12 drap de manteau. Du bas : 0 uni, 1 jean, 2 pli, 3 carreaux, 4 bande de côté.
# `motif` : [haut, taille, bas, taille] ; `oeil` : demi-largeur, demi-hauteur, pente, écart ; `teint` : rougeur, rides, taches, barbe rase.
PERSONNAGES = {
    "personnage": dict(peau=0xFFE3D0, haut=0x3D5BA9, bas=0x2D3550, cheveux=0x5A3A6E, iris=0x6A4FB0, chaussure=0xE45B5B,
                       accent=0xF2C94C, coupe="court", echarpe=True, sac=True, sac2=0x8A5A3A, motif=[4, 1, 1, 1]),
    # --- Les passants ---
    "passant_0": dict(peau=0xFFE3D0, haut=0xC8523E, bas=0x2D3550, cheveux=0x2A1E2E, coupe="carre", frange="droite", jupe=True, iris=0x3A6A4A, sorte_col="roule",
                      collants=0x2A2433, chaussure=0x6B2A26, buste=0.8, carrure=0.1, motif=[0, 1, 0, 1], teint=[0.25, 0, 0, 0], cils=1.0),
    "passant_1": dict(peau=0xF5D2B4, haut=0xF4F1E8, bas=0x3A5078, cheveux=0x5A3A2A, coupe="court", manches_courtes=True, iris=0x5A3A22, motif=[1, 1, 1, 1], motif_a=0x2F4C8C,
                      chaussure=0xF2F2F2, semelle=0xD8483A, carrure=0.7, oeil=[0.25, 0.25, 0.06, 0.42], teint=[0, 0, 0, 0.25]),
    "passant_2": dict(peau=0xC99773, haut=0xF2C24C, bas=0x44608E, cheveux=0x2A1E2E, coupe="queue", accent=0xE45B5B, short=True, jambes_larges=0.6, iris=0x4A2E1E, sorte_col="capuche",
                      motif=[7, 1, 1, 1], motif_a=0xE45B5B, ample=1.0, longueur_haut=0.04, chaussure=0xF6F4EE, semelle=0xE45B5B, carrure=0.2, oeil=[0.29, 0.33, 0.04, 0.43], teint=[0.35, 0, 0.6, 0], cils=0.6),
    "passant_3": dict(peau=0xFFE3D0, haut=0x4FA982, bas=0x6B4F3A, cheveux=0xD8B35A, coupe="long", frange="rideau", jupe=True, ourlet=0.44, evase=1.05, plis=10, iris=0x3A5A9A,
                      motif=[9, 1, 0, 1], motif_a=0xF6EFDC, bottes=0.30, chaussure=0x7A4A2E, buste=0.9, carrure=0.1, teint=[0.3, 0, 0, 0], cils=1.0),
    "passant_4": dict(peau=0x8E5E3E, haut=0x7F68B8, bas=0xD9CDB5, cheveux=0x1E1A22, coupe="frise", chapeau="bonnet", accent=0xF08A4B, echarpe=True, iris=0x2E1C14,
                      motif=[0, 1, 2, 1], ample=0.8, chaussure=0x8A5A32, carrure=0.6, oeil=[0.26, 0.27, 0.05, 0.42]),
    "passant_5": dict(peau=0xF5D2B4, haut=0xF6F4EE, bas=0x2D3550, cheveux=0x8A3B2E, coupe="couettes", frange="droite", accent=0xD8483A, jupe=True, ourlet=0.62, plis=16, iris=0x8A5A2A,
                      sorte_col="marin", col=0x2D3550, hauteur_chaussette=0.40, chaussette=0x2D3550, chaussure=0x4A2A22, carrure=0.0, buste=0.4, oeil=[0.30, 0.34, 0.03, 0.43], teint=[0.45, 0, 0, 0], cils=0.8),
    "passant_6": dict(peau=0xFFE3D0, haut=0x4C78B8, bas=0x4A4E58, cheveux=0x4A3A32, coupe="sage", frange="raie", sac=True, accent=0x8A4A3A, sac2=0x4A3428, iris=0x4A4A52, montures=0x2A2A30,
                      sorte_col="chemise", col=0x5B86C4, motif=[5, 1, 2, 1], motif_a=0xF2EAD8, chaussure=0x5A3A2A, carrure=0.5, oeil=[0.24, 0.24, 0.0, 0.42]),
    "passant_7": dict(peau=0xC99773, haut=0xE87A3E, bas=0x3A4454, cheveux=0x3A4E9A, coupe="herisse", chapeau="casquette", a_l_envers=True, accent=0x2F6F8F, accent2=0xF2C94C, manches_courtes=True, short=True,
                      jambes_larges=1.0, longueur_haut=0.07, ample=1.0, motif=[8, 1, 4, 1], motif_a=0xF6F4EE, chaussure=0x2A2A30, hauteur_chaussette=0.24, carrure=0.5, iris=0x5A3A22, teint=[0, 0, 0.5, 0]),
    "passant_8": dict(peau=0xF2D2B8, haut=0x3C4252, bas=0x3C4252, cheveux=0x6A5A50, coupe="sage", frange="arriere", mallette=0x6B3F28, cravate=0x8A2E3A, sorte_col="chemise", col=0xF6F4EE,
                      motif=[2, 1, 2, 1], motif_a=0xF6F4EE, longueur_haut=0.07, chaussure=0x1E1A22, semelle=0x1E1A22, carrure=0.9, iris=0x3A5A6A, oeil=[0.24, 0.21, 0.03, 0.42], teint=[0, 0.35, 0, 0.35]),
    "passant_9": dict(peau=0xF2D2B8, haut=0x8E5A86, bas=0x5A5468, cheveux=0xE6E2EA, coupe="chignon", frange="arriere", epingles=0xC8A040, jupe=True, ourlet=0.46, plis=0, evase=0.7, cabas=0xE8DCC0, montures=0xB08A4A,
                      motif=[9, 1, 0, 1], motif_a=0xF2E6D0, ventre=0.7, carrure=0.2, collants=0x8A7A78, chaussure=0x4A3A3A, iris=0x5A7A8A, oeil=[0.22, 0.19, -0.05, 0.41], teint=[0.5, 1.0, 0, 0], taille=0.92),
    "passant_10": dict(peau=0xFFE3D0, haut=0xF2C94C, bas=0x4C70A8, cheveux=0xB8622E, coupe="court", chapeau="casquette", accent=0xD8483A, accent2=0xF6F4EE, sac=True, sac2=0x2D3550, iris=0x3A7A4A,
                       motif=[10, 1, 1, 1], motif_a=0x4C70A8, jambes_larges=0.7, chaussure=0xD8483A, carrure=0.0, grosseur_tete=1.46, oeil=[0.30, 0.34, 0.0, 0.43], teint=[0.5, 0, 1.0, 0], taille=0.70),
    "passant_11": dict(peau=0xE8B890, motif=[12, 1, 0, 1], haut=0xC89A62, bas=0x3A3340, cheveux=0x4A2A22, coupe="long", frange="rideau", pointe=1.16, chapeau="beret", accent=0x8A2436, manteau=0xC89A62, manteau_bas=0.50, tote=0xF2EAD8, bottes=0.36,
                       chaussure=0x2A1E22, buste=0.7, carrure=0.2, iris=0x6A4A2A, teint=[0.3, 0, 0, 0], cils=1.0, levres=0xB03A48),
    # --- L'histoire ---
    # Gaspard le Pas-Net, bouffon du roi René (cinématique d'ouverture).
    "gaspard": dict(peau=0xF5D2B4, haut=0xC8322E, bas=0xE8B830, cheveux=0x6B4F3A, coupe="court", chapeau="bouffon", accent=0xC8322E, accent2=0xE8B830,
                    chaussure=0x2E7A4A, semelle=0x2E7A4A, iris=0x3A8A4A, motif=[11, 1, 5, 1], motif_a=0xE8B830, motif_b=0xC8322E, ample=0.6, carrure=0.2, oeil=[0.27, 0.27, 0.12, 0.43], teint=[0.7, 0, 0, 0], humeur="malice"),
    # Madame Tampon, cheffe du Bureau des Anomalies Personnelles (fictif), quête Q02.
    "tampon": dict(peau=0xF2D2B8, haut=0x7A2E8A, bas=0x4A2058, cheveux=0x8A8E9E, coupe="tire", frange="arriere", chapeau="trombone", accent=0x7A2E8A, accent2=0xC8CCD8, montures=0xE8B830,
                   sorte_col="chemise", col=0xF2F2F2, chaussure=0x2A2A30, talon=0.03, iris=0x5A7A9A, jupe=True, ourlet=0.52, plis=0, evase=0.45, collants=0x4A3A52, tampons=True, buste=0.7, carrure=0.6,
                   motif=[2, 1, 0, 1], motif_a=0xF2F2F2, longueur_haut=0.05, cravate=0xC8322E, oeil=[0.26, 0.19, 0.10, 0.43], teint=[0, 0.7, 0, 0], levres=0xA02848, cils=0.7, humeur="severe"),
    # Agent d'accueil (fictif) devant le château, quête Q01.
    "agent": dict(peau=0xE8B890, haut=0x2D4A7A, bas=0x26303F, cheveux=0x3A2A22, coupe="sage", chapeau="casquette", accent=0x26303F, accent2=0xF2C94C, sorte_col="chemise", col=0xDCE6F2,
                  cravate=0x26303F, motif=[3, 1, 2, 1], motif_a=0xF2C94C, chaussure=0x1E1F26, semelle=0x1E1F26, iris=0x4A3428, carrure=0.8, ventre=0.4, oeil=[0.25, 0.19, -0.04, 0.42], teint=[0, 0.2, 0, 0.4], humeur="las"),
    # Les commerçants (fictifs) des boutiques visitables autour du Ralliement.
    "boulangere": dict(peau=0xF5D2B4, haut=0xF2E6D0, bas=0x6B4F3A, cheveux=0x8A4A2A, coupe="chignon", chignon_haut=False, chapeau="toque", accent2=0xF6F4EE, tablier=0xF6F4EE,
                       manches_courtes=True, iris=0x6A4A2A, chaussure=0x3A3A40, buste=1.0, ventre=0.5, carrure=0.4, motif=[1, 0.7, 2, 1], motif_a=0xC87A5A, teint=[0.8, 0.1, 0, 0], cils=0.6, humeur="gaie"),
    "libraire": dict(peau=0xFFE3D0, haut=0x6A7A4A, bas=0x4A4038, cheveux=0xB8B4AE, coupe="chauve", montures=0x3A2A22, sorte_col="chemise", col=0xF2F2F2, noeud_pap=0x8A3B2E,
                     motif=[11, 1, 2, 1], motif_a=0xB8A878, motif_b=0x4A5A36, iris=0x4A5A6A, moustache=True, chaussure=0x5A3A2A, carrure=0.2, oeil=[0.23, 0.22, -0.04, 0.41], teint=[0.2, 0.9, 0, 0]),
    "cafetier": dict(peau=0xC99773, haut=0xF2F2F2, bas=0x1E1F26, cheveux=0x1E1A22, coupe="sage", frange="arriere", tablier=0x33333C, moustache=True, noeud_pap=0x1E1F26, sorte_col="chemise",
                     motif=[3, 1, 2, 1], motif_a=0x33333C, iris=0x3A2A22, chaussure=0x1E1A22, carrure=0.8, ventre=0.5, oeil=[0.25, 0.22, 0.04, 0.42], teint=[0, 0.2, 0, 0.5], humeur="gaie"),
    "fleuriste": dict(peau=0xFFE3D0, haut=0xF29BC0, bas=0x4A6A4A, cheveux=0xD8B35A, coupe="natte", frange="meches", chapeau="fleur", accent=0xE8627A, tablier=0x4FA982, motif=[6, 1, 0, 1], motif_a=0xFFF4F8,
                      iris=0x3A8A4A, jupe=True, ourlet=0.50, chaussette=0xF2F2F2, chaussure=0x6B8A4A, buste=0.7, carrure=0.1, oeil=[0.29, 0.31, 0.03, 0.42], teint=[0.6, 0, 0.5, 0], cils=1.0, humeur="gaie"),
    "epicier": dict(peau=0x8E5E3E, haut=0xE8B830, bas=0x2D3550, cheveux=0x1E1A22, coupe="rase", chapeau="beret", accent=0x8A2E2E, tablier=0x3F7A4A, barbe=0.05,
                    manches_courtes=True, iris=0x2A1E1A, chaussure=0x4A3428, carrure=1.0, ventre=0.7, motif=[3, 1, 1, 1], motif_a=0x8A2E2E, oeil=[0.24, 0.23, 0.02, 0.42]),
    "vendeuse": dict(peau=0xF2D2B8, haut=0x26262C, bas=0x26262C, cheveux=0x3A4E9A, coupe="carre", frange="raie", accent=0xE8B830, montures=0xE8B830, jupe=True, ourlet=0.56, collants=0x3A3A44, col=0xF2F2F2, sorte_col="chemise",
                     motif=[6, 0.6, 0, 1], motif_a=0xE8B830, talon=0.03, buste=0.6, carrure=0.2, chaussure=0xE8B830, iris=0x5A7A9A, oeil=[0.28, 0.25, 0.09, 0.43], cils=1.0, levres=0xC83A4A, teint=[0.2, 0, 0, 0]),
    # Les deux vendeurs (fictifs) chez qui le roi trouve de quoi s'armer.
    "rolistre": dict(peau=0xF5D2B4, haut=0x6A2E6E, bas=0x3A3A48, cheveux=0x9A7048, coupe="tire", chapeau="magicien", accent=0x2D3F8A, accent2=0xF2C94C, barbe=0.24, moustache=True, montures=0xE0B040,
                     motif=[7, 1, 1, 1], motif_a=0xF2C94C, longueur_haut=0.06, ample=0.8, ventre=1.0, carrure=0.9, chaussure=0x4A2A20, iris=0x3A7A4A, oeil=[0.24, 0.23, 0.0, 0.42], teint=[0.5, 0.1, 0, 0], humeur="gaie"),
    "mangaka": dict(peau=0xFFE3D0, haut=0x2E2A3E, bas=0xF07CA8, cheveux=0x3C8CE0, coupe="carre", frange="droite", chapeau="chat", accent=0xF07CA8, montures=0xD83A3A,
                    jupe=True, plis=16, collants=0x3E3654, motif=[8, 1, 3, 1], motif_a=0xF07CA8, chaussure=0xF2F2F2, semelle=0xF07CA8, ample=1.0, carrure=0.0, buste=0.5, iris=0x8A3BB0,
                    oeil=[0.31, 0.33, 0.06, 0.43], teint=[0.7, 0, 0, 0], cils=0.8, humeur="gaie"),
    # Quête Q03 (fictifs) : Clovis Click l'influenceur, et les trois passants interviewés.
    "clovis": dict(peau=0xF6D6BE, haut=0xF2F2F2, bas=0x26262C, cheveux=0x1E1A22, coupe="rase", frange="houppe", accent=0x3CF0C8, accent2=0xF26BD0, sorte_col="capuche", col=0xF26BD0, cordon=0x3CF0C8,
                   motif=[7, 1.2, 4, 1], motif_a=0xF26BD0, motif_b=0x3CF0C8, ample=0.8, longueur_haut=0.04, chaussure=0xF2F2F2, semelle=0x3CF0C8, iris=0x3CC8F0, perche=True, lunettes_front=0xF26BD0,
                   carrure=0.4, oeil=[0.29, 0.25, 0.13, 0.43], teint=[0.3, 0, 0, 0], humeur="malice"),
    "snob": dict(peau=0xFFE3D0, haut=0x2D3550, bas=0xD9CDB5, cheveux=0xC8A060, coupe="sage", frange="raie", echarpe=0xE8B830, sorte_col="chemise", col=0xF2F2F2, chaussure=0x6B4F3A, iris=0x3A5A9A, noeud_pap=0xC8322E,
                 motif=[2, 1, 2, 1], motif_a=0xF2F2F2, longueur_haut=0.06, carrure=0.5, oeil=[0.25, 0.18, 0.06, 0.42], teint=[0, 0.1, 0, 0], humeur="severe"),
    "ado": dict(peau=0xC99773, haut=0x4FB389, bas=0x3A4E9A, cheveux=0x2A1E2E, coupe="queue", accent=0xF2C94C, sac=True, sac2=0x8A3B2E, casque=0xF08A4B, sorte_col="capuche", motif=[8, 1, 1, 1], motif_a=0xF6F4EE,
                ample=1.0, longueur_haut=0.05, chaussure=0xF2F2F2, semelle=0xF08A4B, carrure=0.2, iris=0x4A2E1E, oeil=[0.30, 0.33, 0.05, 0.43], teint=[0.3, 0, 0.7, 0], cils=0.6),
    "retraitee": dict(peau=0xF2D2B8, haut=0x8A3B5A, bas=0x4A4E58, cheveux=0xD8D8DE, coupe="chignon", frange="arriere", epingles=0xC8A040, montures=0x6B4F3A, jupe=True, ourlet=0.48, plis=0, evase=0.6, ventre=0.5, carrure=0.2,
                      collants=0x8A7A78, motif=[9, 1, 3, 1], motif_a=0xF2E6D0, motif_b=0x8A3B5A, chaussure=0x3A2A22, iris=0x4A6A8A, oeil=[0.22, 0.20, -0.04, 0.41], teint=[0.5, 1.0, 0, 0], taille=0.95),
    # Quête Q04 (fictifs) : le directeur du Grand Théâtre et son souffleur.
    "directeur": dict(peau=0xF5D2B4, haut=0x6A1E2E, bas=0x1E1F26, cheveux=0xB8B4AE, coupe="sage", frange="arriere", moustache=True, noeud_pap=0x1E1A22, echarpe=0xE8E2D4, accent=0xE8B830, sorte_col="chemise", col=0xF2F2F2,
                      motif=[2, 1, 2, 1], motif_a=0xF2F2F2, longueur_haut=0.08, chaussure=0x1E1A22, semelle=0x1E1A22, ventre=0.8, carrure=0.8, iris=0x4A3428, oeil=[0.25, 0.22, 0.03, 0.42], teint=[0.4, 0.6, 0, 0]),
    "souffleur": dict(peau=0xFFE3D0, haut=0x2E2E38, bas=0x26262C, cheveux=0x6B4F3A, coupe="court", chapeau="beret", accent=0x8A2E2E, montures=0x3A2A22, sorte_col="roule",
                      chaussure=0x1E1A22, iris=0x4A5A6A, carrure=0.1, oeil=[0.27, 0.27, -0.08, 0.42], teint=[0.2, 0.1, 0, 0], humeur="inquiet"),
    # Le guet (brigade fictive et maladroite) : deux agents et la Brigadière Sifflet.
    "guet_a": dict(peau=0xFFE3D0, haut=0x3A3F8A, bas=0x26284E, cheveux=0x5A3A2A, coupe="sage", chapeau="kepi", accent=0x3A3F8A, accent2=0xE8663C, uniforme=0xE8663C, moustache=True, gants=0xF6F4EE, sorte_col="sans",
                   chaussure=0x1E1A22, semelle=0x1E1A22, iris=0x3A6A4A, ventre=0.8, carrure=0.8, motif=[0, 1, 4, 1], motif_a=0xE8663C, oeil=[0.24, 0.22, 0.0, 0.42], teint=[0.5, 0.2, 0, 0.3]),
    "guet_b": dict(peau=0x8E5E3E, haut=0x3A3F8A, bas=0x26284E, cheveux=0x1E1A22, coupe="tire", frange="sans", chapeau="kepi", accent=0x3A3F8A, accent2=0xE8663C, uniforme=0xE8663C, gants=0xF6F4EE, sorte_col="sans",
                   chaussure=0x1E1A22, semelle=0x1E1A22, iris=0x2A1E1A, chignon_bas=True, buste=0.6, carrure=0.4, motif=[0, 1, 4, 1], motif_a=0xE8663C, oeil=[0.27, 0.25, 0.06, 0.43], cils=0.7),
    "brigadiere": dict(peau=0xF2D2B8, haut=0x3A3F8A, bas=0xF6F4EE, cheveux=0xC8502E, coupe="tire", frange="meche", chapeau="kepi", accent=0xE8663C, accent2=0x3A3F8A, uniforme=0xF2C94C, gants=0xF6F4EE, sorte_col="sans",
                       chaussure=0x1E1A22, semelle=0x1E1A22, bottes=0.40, iris=0x3A7A6A, chignon_bas=True, sifflet=True, buste=0.8, carrure=0.8, motif=[0, 1, 4, 1], motif_a=0xE8663C,
                       oeil=[0.27, 0.22, 0.12, 0.43], cils=0.8, levres=0xB03A48, teint=[0, 0.1, 0.4, 0], humeur="severe"),
    # Les Écorcheurs (fictifs) : deux loubards armés de baguettes rassises.
    "loubard_a": dict(peau=0xF5D2B4, haut=0x26222E, bas=0x5A6E9A, cheveux=0x4A3A3A, coupe="rase", frange="crete", accent=0xF23C8C, clous=True, motif=[4, 1, 1, 1], motif_a=0xD8DCE8,
                      chaussure=0x8A2E2E, bottes=0.26, iris=0x5A8A3A, sorte_col="sans", carrure=0.8, oeil=[0.25, 0.18, 0.12, 0.42], teint=[0, 0, 0, 0.6], humeur="severe"),
    "loubard_b": dict(peau=0xFFE3D0, haut=0x7A2E2E, bas=0x2A2A30, cheveux=0xD8A83A, coupe="court", chapeau="casserole", accent=0xB9C4D8, clous=True, motif=[4, 1, 1, 1], motif_a=0xD8DCE8,
                      chaussure=0x1E1A22, bottes=0.26, iris=0x3A5A9A, sorte_col="sans", barbe=0.10, ventre=1.0, carrure=1.0, oeil=[0.24, 0.20, -0.02, 0.42], teint=[0.5, 0, 0, 0]),
    # Tonton Griotte (fictif), marchand de guignolet de contrebande.
    "griotte": dict(peau=0xF5D2B4, motif=[12, 1, 0, 1], haut=0x6B5238, bas=0x2A2A30, cheveux=0x3A2A22, coupe="court", chapeau="feutre", accent=0x5A1E2A, accent2=0x1E1A22, manteau=0x6B5238, manteau_bas=0.36, moustache=True, lunettes=0x1E1A22,
                    chaussure=0x1E1A22, iris=0x3A2A22, carrure=0.7, ventre=0.3, oeil=[0.25, 0.20, 0.05, 0.42], teint=[0.4, 0.2, 0, 0.7], humeur="malice"),
    # Les transports (fictifs) : la chauffeuse de taxi, la contrôleuse du CAHOT et le chef de gare.
    "chauffeuse": dict(peau=0xF5D2B4, haut=0x7A4A2E, bas=0x2D3550, cheveux=0xD8602E, coupe="frise", chapeau="damier", accent=0xF2B632, fourrure=0xF0DDB8, motif=[4, 1, 1, 1], motif_a=0xE8E4D8, sorte_col="sans",
                       chaussure=0xC8322E, iris=0x3A8A4A, buste=1.0, ventre=0.4, carrure=0.6, oeil=[0.27, 0.24, 0.07, 0.43], teint=[0.4, 0.2, 1.0, 0], cils=0.9, levres=0xC8322E, humeur="gaie"),
    "controleuse": dict(peau=0xE8B890, haut=0x2F6F8F, bas=0x26303F, cheveux=0x1E1A22, coupe="carre", chapeau="calot", accent=0x2F6F8F, accent2=0xE9C46A, sacoche=0x8A4B32, montures=0xE0B040, jupe=True, ourlet=0.54, plis=0, evase=0.5,
                        collants=0x3A3450, sorte_col="chemise", col=0xF6F4EE, motif=[2, 1, 0, 1], motif_a=0xF6F4EE, cravate=0xE9C46A, chaussure=0x1E1A22, talon=0.03, iris=0x6A4A2A, buste=0.6, carrure=0.4,
                        oeil=[0.26, 0.20, 0.10, 0.43], cils=0.8, levres=0xA02848, humeur="severe"),
    "chef_gare": dict(peau=0xF2D2B8, haut=0x26324E, bas=0x26324E, cheveux=0xE6E6EA, coupe="sage", frange="sans", chapeau="kepi", accent=0xB8282E, accent2=0x26324E, manteau=0x26324E, motif=[12, 1, 0, 1], boutons=0xF2C94C, bacchantes=True, guidon=True,
                      chaussure=0x1E1A22, semelle=0x1E1A22, iris=0x4A6A8A, ventre=0.8, carrure=0.8, oeil=[0.23, 0.20, -0.05, 0.42], teint=[0.7, 0.9, 0, 0]),
    # La section équestre (fictive) de la v52 : le Sapeur Roupillon, planton du manège, qui dort sur sa chaise.
    "planton": dict(peau=0xF2C4A4, haut=0x2F4E8A, bas=0x26324E, cheveux=0x6A5A4A, coupe="court", frange="sans", chapeau="calot", accent=0x2F4E8A, accent2=0xE8BC42, uniforme=0xE8BC42, moustache=True, sorte_col="sans",
                    chaussure=0x1E1A22, semelle=0x1E1A22, bottes=0.34, iris=0x5A6A7A, ventre=1.0, carrure=0.6, motif=[0, 1, 4, 1], motif_a=0xE8BC42, oeil=[0.24, 0.17, -0.08, 0.42], teint=[0.5, 0.5, 0, 0.5],
                    humeur="las"),
    # Quête Q06 (fictive) : Sœur Octave, archiviste de la cathédrale le jour, DJ de la chorale le soir.
    "soeur_octave": dict(peau=0xF5D2B4, haut=0x2C3A6E, bas=0x2C3A6E, cheveux=0xD8DCE8, coupe="court", frange="meche", chapeau="guimpe", accent=0x2C3A6E, accent2=0xF8F6F0, casque_dj=0xF2742A, diapason=0xC8CCD8, lacets=0x3CF0C8,
                         cordeliere=0xF0E8D6, bracelets=[0xF2C94C, 0xE8425A, 0x3CF0C8],
                         sorte_col="sans", jupe=True, ourlet=0.17, evase=0.80, plis=9, ample=1.0, montures=0xB8322E, chaussure=0xF6F4EE, semelle=0xF2742A, iris=0x3A8A7A, buste=0.5, ventre=0.4, carrure=0.2,
                         oeil=[0.27, 0.25, 0.04, 0.42], teint=[0.5, 0.6, 0, 0], cils=0.6, humeur="malice", taille=0.96),
    # Quête Q07 (fictive) : Mina Moteur, mécanicienne, conductrice et seule employée de la ligne Z.
    "mina": dict(peau=0xE8B890, haut=0xF2C24A, bas=0x2F5F7E, cheveux=0x7A2E22, coupe="chignon", frange="meche", hublots=0xF2742A, montures=0xF2742A, cle=0xC8CCD8, gants=0x8A5A34,
                 manches_courtes=True, motif=[10, 1, 0, 1], motif_a=0x2F5F7E, accent=0xF2742A, sorte_col="sans", bottes=0.30, chaussure=0x4A3328, semelle=0x1E1A22, iris=0x3A8A6A, buste=0.7, ventre=0.2, carrure=0.6,
                 oeil=[0.28, 0.23, 0.10, 0.43], teint=[0.4, 0.3, 1.0, 0], cils=0.7, humeur="malice"),
}
# Les habitants qui se souviennent du roi (gens.py) : un modèle chacun.
PERSONNAGES.update({"gens_" + nom: p for nom, p in GENS.items()})

if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    dossier = args[0] if args else "modeles"
    for nom, p in PERSONNAGES.items():
        if len(args) > 1 and nom not in args[1:]:
            continue
        print(nom, fabriquer(nom, p, dossier), "triangles", flush=True)
    ecrire_fiches(os.path.join(os.path.dirname(os.path.abspath(dossier)), "donnees", "visages.json"))
    print("la jambe est trop courte de %.1f mm au pire ; allures : %s" % (pose.trop * 1000, {nom: round(vitesse(nom), 2) for nom in ALLURES}))
