"""Les habitants d'Angers (tous inventés) que le roi rencontre dans la rue, et qui se souviennent de lui.

Un modèle chacun : la recette suit les mêmes clés que PERSONNAGES (personnages.py), plus celles d'attirail.py.
Leur caractère, leurs amis et leurs répliques sont dans outils/gens/textes/.
"""

GENS = {
    # Les sœurs Doublure : la même coupe, deux couleurs, onze ans de silence.
    "ginette": dict(peau=0xF5D2B4, haut=0x9A7CC0, bas=0x9A7CC0, cheveux=0xC8C4CE, coupe="carre", frange="rideau", chapeau="cloche", accent=0x6E4F9E, accent2=0xF2E6D0, manteau=0x9A7CC0, manteau_bas=0.46,
                    motif=[12, 1, 0, 1], jupe=True, ourlet=0.54, plis=0, evase=0.05, collants=0x8A7A78, chaussure=0x4A3A3A, montures=0x5A4A6A, ventre=0.4, carrure=0.3, buste=0.5, iris=0x5A7A9A,
                    oeil=[0.23, 0.19, 0.06, 0.41], teint=[0.3, 0.9, 0, 0], levres=0xA04858, humeur="severe", taille=0.95),
    "paulette": dict(peau=0xF5D2B4, haut=0x7DB08E, bas=0x7DB08E, cheveux=0xC8C4CE, coupe="carre", frange="rideau", chapeau="cloche", accent=0x3F7A5A, accent2=0xF2C8D0, manteau=0x7DB08E, manteau_bas=0.46,
                     motif=[12, 1, 0, 1], jupe=True, ourlet=0.54, plis=0, evase=0.05, collants=0x8A7A78, chaussure=0x4A3A3A, montures=0x3F5A4A, ventre=0.4, carrure=0.3, buste=0.5, iris=0x5A7A9A,
                     oeil=[0.24, 0.22, -0.05, 0.41], teint=[0.6, 0.9, 0, 0], levres=0xC06070, taille=0.95),
    # Le professeur Achille Parchemin, neuf cents pages sur le roi René, et une certitude : ce n'est pas lui.
    "achille": dict(peau=0xFFE3D0, haut=0x8A5A3A, bas=0x5A4A3E, cheveux=0xE0DCD6, coupe="herisse", frange="piques", montures=0x2A2A30, noeud_pap=0x2F5A4A, moustache=True, sorte_col="chemise", col=0xF6F4EE,
                    motif=[5, 0.8, 2, 1], motif_a=0xC89A62, longueur_haut=0.06, livres=[0x8A2E3A, 0x2F4C8C, 0x3F7A4A, 0xC8A03C], chaussure=0x4A2E22, ventre=0.4, carrure=0.4, iris=0x4A5A6A,
                    oeil=[0.24, 0.22, 0.05, 0.42], teint=[0.1, 0.8, 0, 0], humeur="severe"),
    # Perrine Colombage, guide : l'Histoire, avec quelques améliorations.
    "perrine": dict(peau=0xF5D2B4, haut=0xE8663C, bas=0x2D3550, cheveux=0xB8622E, coupe="natte", frange="meches", motif=[9, 1, 1, 1], motif_a=0xF6F4EE, badge=0x2F6F8F, parapluie_tenu=0xE8B830, fanion=0xD8342E,
                    bottes=0.30, chaussure=0x7A4A2E, buste=0.6, carrure=0.3, iris=0x3A7A5A, oeil=[0.28, 0.30, 0.06, 0.42], teint=[0.5, 0, 0.8, 0], cils=0.9, humeur="gaie"),
    # Clotilde Murmure, bibliothécaire, et Barnabé Cuivre, tuba : elle chuchote, il n'entend rien.
    "clotilde": dict(peau=0xFFE3D0, haut=0x7FA6B8, bas=0x6A5A6A, cheveux=0x6A4A3A, coupe="chignon", frange="rideau", montures=0x6A4A3A, sorte_col="roule", jupe=True, ourlet=0.40, plis=12, evase=0.8, collants=0x5A4A5A,
                     livres=[0x4FA982, 0xE8B830, 0x8A3B5A], chaussure=0x5A3A2A, buste=0.4, carrure=0.0, iris=0x5A6A9A, oeil=[0.28, 0.31, -0.06, 0.42], teint=[0.7, 0, 0, 0], cils=0.8, humeur="inquiet"),
    "barnabe": dict(peau=0xF5D2B4, haut=0xC8322E, bas=0xF2EEE2, cheveux=0x8A3B2E, coupe="court", chapeau="casquette", accent=0xA82626, accent2=0xF2C94C, bacchantes=True, uniforme=0xF6F4EE, gants=0xF6F4EE, sorte_col="sans",
                    tuba=0xF2B93A, chaussure=0x1E1A22, semelle=0x1E1A22, ventre=1.0, carrure=1.0, motif=[0, 1, 4, 1], motif_a=0xC8322E, iris=0x4A6A3A, oeil=[0.25, 0.22, 0.0, 0.42], teint=[0.9, 0.2, 0, 0], humeur="gaie"),
    # Mireille Potin, et Lucien Moineau, qui sait qui dirige vraiment la ville.
    "mireille": dict(peau=0xF2D2B8, haut=0xF29BC0, bas=0x7F68B8, cheveux=0xC8502E, coupe="tire", frange="arriere", chapeau="bigoudis", accent=0x7FC8E8, accent2=0xF2C94C, motif=[6, 1, 0, 1], motif_a=0xFFF4F8, jupe=True, ourlet=0.44, plis=0, evase=0.7,
                     collants=0xC89A8A, chaussure=0xE8425A, montures=0xE8425A, cabas=0xF2C94C, levres=0xD83A5A, buste=1.0, ventre=0.5, carrure=0.4, iris=0x3A8A6A, oeil=[0.27, 0.26, 0.10, 0.43], teint=[0.5, 0.6, 0, 0], cils=1.0, humeur="malice"),
    "lucien": dict(peau=0xF2D2B8, haut=0x6B6A4A, bas=0x4A4A40, cheveux=0x9A948C, coupe="court", chapeau="beret", accent=0x4A5A6A, pigeon_tete=True, pigeon_haut=1.755, manteau=0x6B6A4A, manteau_bas=0.52, motif=[12, 1, 0, 1], barbe=0.05, jumelles=0x2A2A30,
                   chaussure=0x4A3428, ventre=0.3, carrure=0.4, iris=0x6A5A3A, oeil=[0.28, 0.30, -0.02, 0.42], teint=[0.5, 0.8, 0, 0.6], humeur="inquiet"),
    # Norbert Valise attend le train de Saumur ; Rosalie Caténaire aime les trams, et l'un d'eux en particulier.
    "norbert": dict(peau=0xFFE3D0, haut=0xD8C49A, bas=0x4A5A6A, cheveux=0x7A6A5A, coupe="sage", frange="raie", manteau=0xD8C49A, manteau_bas=0.44, motif=[12, 1, 0, 1], valise=0x9A4A3A, moustache=True, montures=0x4A4A52,
                    chaussure=0x5A3A2A, carrure=0.4, iris=0x5A6A7A, oeil=[0.24, 0.23, -0.05, 0.41], teint=[0.1, 0.5, 0, 0.2], humeur="las"),
    "rosalie": dict(peau=0xE8B890, haut=0xF6F1E4, bas=0x2F6F8F, cheveux=0x2A1E2E, coupe="couettes", frange="droite", accent=0xE45B5B, motif=[1, 1.4, 1, 1], motif_a=0xE45B5B, appareil=0x4A4E58, badge=0x2F6F8F, montures=0xE45B5B,
                    chaussure=0xE45B5B, buste=0.3, carrure=0.1, iris=0x3A6A8A, oeil=[0.29, 0.32, 0.04, 0.43], teint=[0.5, 0, 0.6, 0], cils=0.7, humeur="gaie"),
    # Émile Bigorneau, vingt-deux ans de pêche et pas un poisson ; le commandant Hector Boussole, un bateau et pas un voyage.
    "emile": dict(peau=0xE8B890, haut=0x6A8A5A, bas=0x5A5A4A, cheveux=0xB8B4AE, coupe="court", chapeau="bob", accent=0x9AA860, accent2=0x4A5A34, motif=[9, 1, 1, 1], motif_a=0xF2E6D0, barbe=0.05, canne_peche=0x8A5A3A, seau=0x4FA9D8,
                  bottes=0.46, chaussure=0x3F5A4A, ventre=0.6, carrure=0.5, iris=0x4A7A8A, oeil=[0.24, 0.20, -0.04, 0.41], teint=[0.7, 0.8, 0, 0.5]),
    "hector": dict(peau=0xE8B890, haut=0xF4F1E8, bas=0x26324E, cheveux=0xF0F0F2, coupe="court", chapeau="marine", accent=0x26324E, accent2=0xF6F4EE, motif=[1, 1.2, 0, 1], motif_a=0x26324E, barbe=0.12, moustache=True, pipe=0x7A4A2E,
                   chaussure=0xF6F4EE, semelle=0x26324E, ventre=0.9, carrure=0.9, iris=0x3A7AAA, oeil=[0.25, 0.22, 0.02, 0.42], teint=[0.8, 0.9, 0, 0]),
    # Balthazar Zénith, météo : quatre-vingts pour cent de certitude, zéro pour cent de réussite.
    "balthazar": dict(peau=0xF0BE8C, haut=0x4FB0E8, bas=0x4FB0E8, cheveux=0xD8B35A, coupe="sage", frange="arriere", motif=[2, 1, 2, 1], motif_a=0xFDFBF2, sorte_col="chemise", col=0xFDFBF2, cravate=0xF2C94C, longueur_haut=0.07, badge=0xF2C94C,
                      parapluie_tenu=0xF27CA8, chaussure=0xF6F4EE, carrure=0.8, iris=0x3A9AD0, oeil=[0.27, 0.25, 0.05, 0.43], teint=[0.3, 0.1, 0, 0], humeur="gaie"),
    # Théodule Pincemaille compte ses mots ; Violette Soupir, sa locataire, les fait rimer.
    "theodule": dict(peau=0xF2D2B8, haut=0x6A6458, bas=0x5A5448, cheveux=0xA8A29A, coupe="chauve", chapeau="haut_de_forme", accent=0x46423C, accent2=0x7A6A50, motif=[2, 1, 3, 1], motif_a=0xD8CDB5, sorte_col="chemise", col=0xE8E2D4, longueur_haut=0.08,
                     favoris=True, canne=0x4A3428, chaussure=0x3A2E26, carrure=0.0, iris=0x6A6A4A, oeil=[0.22, 0.16, 0.10, 0.41], teint=[0, 1.0, 0, 0], humeur="severe", taille=0.94),
    "violette": dict(peau=0xFFE3D0, haut=0x5A3A7A, bas=0x3E2A5A, cheveux=0x8A7AC8, coupe="long", frange="rideau", jupe=True, ourlet=0.20, plis=12, evase=0.9, echarpe=0xB0A0E0, carnet=0x8A2E4A, fleur_cheveux=0x5A2E7A, chaussure=0x2A1E32,
                     buste=0.5, carrure=0.0, iris=0x7A5AB0, oeil=[0.29, 0.30, -0.08, 0.42], teint=[0.2, 0, 0, 0], levres=0x9A5A8A, cils=1.0, humeur="tristesse"),
    # Igor Trémolo, baryton sans voix.
    "igor": dict(peau=0xF5D2B4, haut=0x1E1F26, bas=0x1E1F26, cheveux=0x2A1E1E, coupe="sage", frange="arriere", motif=[2, 1, 2, 1], motif_a=0xF6F4EE, sorte_col="chemise", col=0xF6F4EE, noeud_pap=0xF6F4EE, longueur_haut=0.09, barbe=0.09, moustache=True,
                 echarpe=0xC8322E, chaussure=0x1E1A22, semelle=0x1E1A22, ventre=1.0, carrure=1.0, iris=0x4A2E22, oeil=[0.26, 0.24, 0.04, 0.42], teint=[0.4, 0.2, 0, 0], taille=1.04),
    # Aminata Sow, infirmière de nuit, et Karim Bolide, son frère, livreur en retard.
    "aminata": dict(peau=0x7A4C32, haut=0xF6F4EE, bas=0x5AB8C8, cheveux=0x1E1A22, coupe="chignon", frange="arriere", manteau=0xF6F4EE, manteau_bas=0.54, motif=[12, 1, 0, 1], stethoscope=0x2A2A30, chaussure=0xF6F4EE, semelle=0x5AB8C8,
                    buste=0.7, carrure=0.3, iris=0x2E1C14, oeil=[0.27, 0.22, -0.02, 0.43], teint=[0, 0.2, 0, 0], cils=0.9, levres=0x8A3A3A, humeur="las"),
    "karim": dict(peau=0x8E5E3E, haut=0x2FB8A0, bas=0x2A2A30, cheveux=0x1E1A22, coupe="court", chapeau="casque_velo", accent=0xF2C94C, manches_courtes=True, short=True, motif=[8, 1, 4, 1], motif_a=0xF6F4EE, sac_cube=0x2FB8A0, sac2=0xF2C94C,
                  gants=0x2A2A30, hauteur_chaussette=0.22, chaussure=0xF2F2F2, semelle=0xF2C94C, carrure=0.5, iris=0x3A2A1E, oeil=[0.27, 0.27, 0.05, 0.42], teint=[0, 0, 0, 0.6]),
    # Bastien Foulée, qui court, et Jeanne Boulon, sa sœur, qui répare.
    "bastien": dict(peau=0xFFE3D0, haut=0xD2EC3C, bas=0x2D3550, cheveux=0xB8622E, coupe="court", chapeau="bandeau", accent=0xE8425A, accent2=0xF6F4EE, manches_courtes=True, short=True, jambes_larges=0.5, dossard=0xC8322E,
                    hauteur_chaussette=0.20, chaussure=0xE8425A, semelle=0xF6F4EE, carrure=0.3, iris=0x3A7A5A, oeil=[0.27, 0.28, -0.04, 0.42], teint=[1.0, 0, 0.4, 0]),
    "jeanne": dict(peau=0xF5D2B4, haut=0xF2F0E8, bas=0x3F5F8A, cheveux=0xB8622E, coupe="queue", frange="meche", chapeau="bandeau", accent=0xC8322E, accent2=0xF6F4EE, motif=[10, 1, 1, 1], motif_a=0x3F5F8A, manches_courtes=True, cle=0xB9C4D8, gants=0x8A5A3A,
                   bottes=0.24, chaussure=0x4A2E22, buste=0.6, carrure=0.8, iris=0x3A7A5A, oeil=[0.26, 0.23, 0.09, 0.42], teint=[0.3, 0, 0.5, 0], cils=0.4, humeur="severe"),
    # Maître Cornélius Virgule, notaire ; Madame Ursule, qui voit très bien le passé.
    "cornelius": dict(peau=0xFFE3D0, haut=0x26262C, bas=0x2E2E36, cheveux=0x4A3A32, coupe="sage", frange="raie", manteau=0x26262C, manteau_bas=0.40, motif=[12, 1, 2, 1], noeud_pap=0xF6F4EE, monocle=0xE8C860, favoris=True, mallette=0x6A2E22,
                      chaussure=0x1E1A22, semelle=0x1E1A22, carrure=0.3, iris=0x4A5A6A, oeil=[0.24, 0.20, 0.07, 0.42], teint=[0, 0.4, 0, 0], humeur="severe"),
    "ursule": dict(peau=0xC99773, haut=0x6A2E6E, bas=0x2E2A5A, cheveux=0x1E1A22, coupe="long", frange="rideau", chapeau="foulard", accent=0xC8322E, accent2=0xE8A83A, motif=[11, 1, 0, 1], motif_a=0x8A3B7A, motif_b=0x4A2A6A, jupe=True, ourlet=0.18, plis=12, evase=1.05,
                   echarpe=0x2F8A7A, boule_cristal=0x9AD0F0, collier=0xF2C94C, chaussure=0x4A2A22, buste=0.8, carrure=0.3, ventre=0.2, iris=0x3A9A7A, oeil=[0.29, 0.27, 0.10, 0.43], teint=[0.2, 0.4, 0, 0], levres=0xB03A48, cils=1.0, humeur="malice"),
    # Kévin Respawn, persuadé d'être dans un jeu ; Yuki Hanamura, persuadée d'être dans un manga.
    "kevin": dict(peau=0xFFE3D0, haut=0x26262C, bas=0x3A4E7A, cheveux=0x4FD08A, coupe="herisse", frange="piques", casque=0x7F4BD8, manette=0x3A3A4A, sorte_col="capuche", col=0x26262C, cordon=0x4FE08A, motif=[7, 1.1, 1, 1], motif_a=0x4FE08A, ample=1.0, longueur_haut=0.06,
                  chaussure=0xF2F2F2, semelle=0x7F4BD8, carrure=0.3, iris=0x3A9A5A, oeil=[0.28, 0.27, 0.0, 0.43], teint=[0.2, 0, 0.5, 0]),
    "yuki": dict(peau=0xFFE8D8, haut=0xE8B0C4, bas=0x3A4A7A, cheveux=0x1E1A22, coupe="long", frange="droite", fleur_cheveux=0xF27CA8, motif=[9, 1, 0, 1], motif_a=0xFDFBF2, jupe=True, ourlet=0.54, plis=16, evase=0.9, collants=0xF2EEE8, appareil=0xE8DCC0, tote=0xFDFBF2,
                 chaussure=0x5A2E2A, buste=0.4, carrure=0.0, iris=0x4A3428, oeil=[0.30, 0.31, 0.05, 0.43], teint=[0.6, 0, 0, 0], cils=0.8, humeur="gaie"),
    # Léontine Grenier, brocanteuse : tout a un prix, elle comprise.
    "leontine": dict(peau=0xF2D2B8, haut=0xC8A03C, bas=0x6A3A2E, cheveux=0xC890A0, coupe="frise", motif=[11, 1, 0, 1], motif_a=0xE0C070, motif_b=0x8A5A2A, etiquettes=True, collier=0x4FA982, montures=0x4FA982, jupe=True, ourlet=0.34, plis=0, evase=0.8, collants=0x6A4A5A,
                     tote=0x8A3B5A, chaussure=0x4FA982, buste=0.9, ventre=0.5, carrure=0.4, iris=0x6A5A2A, oeil=[0.25, 0.20, 0.09, 0.42], teint=[0.4, 0.7, 0, 0], levres=0xC83A4A, cils=0.8, humeur="malice"),
    # Placide Marbre, statue vivante, de la tête aux sandales.
    "placide": dict(peau=0xCFCFCA, haut=0xC4C4BE, bas=0xBABAB4, cheveux=0xB4B4AE, sourcils=0x9A9A94, coupe="court", chapeau="laurier", accent=0xA2A29C, jupe=True, ourlet=0.14, plis=14, evase=0.5, echarpe=0xD2D2CC, collants=0xCFCFCA, chaussure=0xA6A6A0, semelle=0x9A9A94,
                    carrure=0.6, iris=0x9A9A94, oeil=[0.25, 0.22, 0.0, 0.42], teint=[0, 0, 0, 0], humeur="neutre"),
    # Édith Palissade signe contre, Gontran Girouette vote pour.
    "edith": dict(peau=0xF5D2B4, haut=0x2F8A5A, bas=0x2F8A5A, cheveux=0xB89A5A, coupe="tire", frange="meche", motif=[2, 1, 0, 1], motif_a=0xF6F4EE, sorte_col="chemise", col=0xF6F4EE, jupe=True, ourlet=0.50, plis=0, evase=0.45, collants=0x4A4A52, talon=0.03,
                  megaphone=0xE8663C, planchette=0x8A5A3A, badge=0xE8425A, montures=0x2A2A30, chaussure=0x1E1A22, buste=0.6, carrure=0.6, iris=0x4A6A4A, oeil=[0.25, 0.20, 0.12, 0.42], teint=[0.5, 0.5, 0, 0], levres=0xB83A48, cils=0.5, humeur="severe"),
    "gontran": dict(peau=0xF5D2B4, haut=0x2F4C8C, bas=0x2F4C8C, cheveux=0x6A4A2A, coupe="sage", frange="raie", motif=[2, 1, 2, 1], motif_a=0xF6F4EE, sorte_col="chemise", col=0xF6F4EE, cravate=0x4FB389, tricolore=True, pochette=0xF2C94C, longueur_haut=0.08,
                    chaussure=0x4A2A1E, ventre=0.4, carrure=0.8, iris=0x4A7A9A, oeil=[0.26, 0.24, 0.02, 0.43], teint=[0.3, 0.2, 0, 0], humeur="gaie"),
    # Le sud : Raymonde Treille et sa vigne, Félicie Lagrimpe et sa paroi, Jean-Loup Garenne et son ennui, Domitille Rucher et ses abeilles.
    "raymonde": dict(peau=0xF2C4A4, haut=0x8A2E4A, bas=0x5A6A3A, cheveux=0x8A4A2A, coupe="natte", chapeau="canotier", accent=0x8A2E4A, motif=[5, 1, 0, 1], motif_a=0xF2E6D0, manches_courtes=True, tablier=0x4A6A8A, jupe=True, ourlet=0.46, panier=0xC89A5A, bottes=0.34, chaussure=0x4F7A3A,
                     ventre=0.9, carrure=0.9, buste=1.0, iris=0x5A3A22, oeil=[0.26, 0.24, 0.0, 0.42], teint=[1.0, 0.4, 0.3, 0], humeur="joie"),
    "felicie": dict(peau=0xE8B890, haut=0xE8425A, bas=0x4A4E58, cheveux=0xD8B35A, coupe="queue", chapeau="casque_velo", accent=0x4FA9D8, manches_courtes=True, jambes_larges=0.5, corde=0xF08A4B, chaussure=0xF2C94C, semelle=0x1E1A22, buste=0.5, carrure=0.6,
                    iris=0x3A8AAA, oeil=[0.29, 0.29, 0.06, 0.42], teint=[0.4, 0, 1.0, 0], cils=0.5, humeur="gaie"),
    "jeanloup": dict(peau=0xF2C4A4, haut=0x5A6A44, bas=0x6B5238, cheveux=0x5A4A3A, coupe="sage", chapeau="kepi", accent=0x5A6A44, accent2=0x8A6A3A, motif=[3, 1, 0, 1], motif_a=0xE8C860, sorte_col="chemise", moustache=True, badge=0xE8C860, canne=0x6B4F3A, bottes=0.42, chaussure=0x4A2A1E,
                     ventre=0.5, carrure=0.7, iris=0x5A7A3A, oeil=[0.24, 0.20, -0.06, 0.42], teint=[0.6, 0.4, 0, 0.4], humeur="las"),
    "domitille": dict(peau=0xF5D2B4, haut=0xF6F0DC, bas=0xEDE6CE, cheveux=0xC88A3A, coupe="natte", chapeau="voile", accent=0xE8A83A, accent2=0xE6EAEE, motif=[4, 1, 0, 1], motif_a=0xC8A86A, sorte_col="sans", ample=0.8, enfumoir=0x8A4A2E, gants=0xE8A83A, bottes=0.30, chaussure=0x8A6A3A,
                      buste=0.5, carrure=0.2, iris=0x7A5A1E, oeil=[0.27, 0.27, -0.03, 0.42], teint=[0.5, 0.1, 0.7, 0], cils=0.7, humeur="gaie"),
    # Sous la ville (outils/dessous/) : l'égoutière de la Régie des Profondeurs, le dernier fidèle de Mithra, le caviste.
    "regine": dict(peau=0xF2C4A4, haut=0xF2C94C, bas=0xE8663C, cheveux=0xB8583A, coupe="natte", chapeau="casque_lampe", accent=0xF6F4EE, accent2=0x2F6F8F, motif=[10, 1, 0, 1], motif_a=0xE8663C, gants=0x3A3F4A, cle=0xB9C4D8, bottes=0.46, chaussure=0x3E7A5A,
                   semelle=0x1E1A22, buste=0.8, ventre=0.5, carrure=0.8, jambes_larges=0.4, iris=0x3A7A5A, oeil=[0.27, 0.24, 0.02, 0.42], teint=[0.7, 0.3, 0.8, 0], cils=0.7, levres=0xB8483A, humeur="gaie"),
    "taurin": dict(peau=0xE8B890, haut=0xEFE6D2, bas=0xE6DABF, cheveux=0xF2F0EC, sourcils=0xD8D4CC, coupe="chauve", chapeau="phrygien", accent=0xC0342C, accent2=0xE8B84A, sorte_col="sans", jupe=True, ourlet=0.34, plis=12, evase=0.5, echarpe=0xA83A2E,
                   collants=0xE8B890, chaussure=0x8A5A32, semelle=0x5A3A22, barbe=0.26, moustache=True, canne=0x8A5A32, ample=0.8, carrure=0.3, iris=0x5A7A9A, oeil=[0.25, 0.23, -0.06, 0.42], teint=[0.4, 1.0, 0, 0]),
    # Au fond des ardoisières : celle qui compte, celui qui fend, celle qui marche sur le vide.
    "honorine": dict(peau=0xF5D2B4, haut=0x3C4668, bas=0x3C4668, cheveux=0x8C8794, coupe="chignon", frange="raie", craie=0xF6F2E4, montures=0xC8302E, sorte_col="chemise", col=0xF6F1E4, manteau=0x3C4668, manteau_bas=0.50, jupe=True, ourlet=0.30, plis=10, evase=0.55,
                     livres=[0x7A2A34], manchettes=0x1E1A22, collants=0x4A4454, chaussure=0x2A2430, buste=0.4, carrure=0.1, ventre=0.2, iris=0x5A6E94, oeil=[0.24, 0.19, 0.08, 0.41], teint=[0.1, 0.9, 0, 0], levres=0xA83A44, cils=0.5, humeur="severe", taille=0.96),
    "seraphin": dict(peau=0xE8B890, haut=0xF0EADA, bas=0x5A5F6E, cheveux=0xB8B2A8, sourcils=0x8A8278, coupe="court", chapeau="casquette", accent=0x4A5672, accent2=0x33405E, tablier=0x6B4A32, sorte_col="chemise", col=0xE6DCC6, bacchantes=True, chiffons=[0xB8433A, 0xE8D9B8, 0x4E6A9A, 0x9A7A4A],
                   chaussure=0xA8743E, semelle=0x7A5230, ventre=0.4, carrure=1.0, iris=0x5A6A7A, oeil=[0.23, 0.17, -0.07, 0.41], teint=[0.3, 1.0, 0, 0.4], humeur="las", taille=1.03),
    "blondine": dict(peau=0xF2C4A4, haut=0xF6F1E4, bas=0x3E6A94, cheveux=0xF0CC6A, coupe="queue", frange="meches", chapeau="casque_lampe", accent=0xE8663C, accent2=0xF6F4EE, motif=[1, 1.3, 0, 1], motif_a=0x3E6A94, manches_courtes=True, corde=0xD2B27C, perche_du_fil=0xF6EFDC, short=True, hauteur_chaussette=0.14, chaussette=0xF6F1E4,
                     chaussure=0xD2B27C, semelle=0xB08E5A, buste=0.6, carrure=0.2, iris=0x3A8AAA, oeil=[0.29, 0.31, 0.07, 0.43], teint=[0.5, 0, 0.9, 0.2], cils=0.8, humeur="gaie", taille=0.98),
    "celestin": dict(peau=0xF2C4A4, haut=0xF4F1E8, bas=0x4A3A44, cheveux=0x9A8A84, coupe="court", chapeau="beret", accent=0x26324E, tablier=0x7A4A2E, sorte_col="chemise", col=0xF4F1E8, bacchantes=True, bouteille=0x2E5A3A, tastevin=0xD8DEE8, ventre=1.2, carrure=0.9,
                     chaussure=0x3A2A22, semelle=0x1E1A22, iris=0x6A4A2A, oeil=[0.24, 0.20, -0.03, 0.42], teint=[1.0, 0.5, 0.4, 0.3], humeur="gaie"),
}
# Chez lui, Barnabé pose Marcelle dans le bon fauteuil : le même homme, les bras vides.
GENS["barnabe_libre"] = {cle: v for cle, v in GENS["barnabe"].items() if cle != "tuba"}
