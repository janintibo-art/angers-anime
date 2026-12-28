#!/usr/bin/env bash
# Exporte les 4 versions du jeu (PC, PCVR, Android, Quest 3).
# Utilisé par GitHub Actions ; marche aussi sur un PC Linux.
# Variables attendues : GODOT (chemin de l'exécutable Godot 4.8),
# ANDROID_HOME (SDK Android), JAVA_HOME (JDK 17).
set -euo pipefail

cd "$(dirname "$0")/.."
GODOT="${GODOT:-godot}"
VENDORS_VERSION="5.2.1-stable"
GODOT_VERSION="4.8"

# Le plugin OpenXR Vendors ne sert qu'au Quest : on l'installe juste avant
# cet export pour que les versions PC, PCVR et Android restent un seul fichier.
rm -rf addons/godotopenxrvendors

echo "== Réglages de l'éditeur (SDK Android, Java, clé de signature) =="
CONFIG="${XDG_CONFIG_HOME:-$HOME/.config}/godot"
mkdir -p "$CONFIG"
# Une clé neuve à chaque export : elle naît sur la machine de GitHub et disparaît avec elle. Le dépôt
# est public, aucune clé ne doit y être rangée. En échange, Android demande de désinstaller
# l'ancienne version avant d'installer la nouvelle.
CLE="$HOME/angers_debug.keystore"
if [ ! -f "$CLE" ]; then
  keytool -genkeypair -v -keystore "$CLE" -storepass android -alias androiddebugkey -keypass android \
    -keyalg RSA -keysize 2048 -validity 10000 -dname "CN=Android Debug,O=Android,C=US" >/dev/null 2>&1
fi
cat > "$CONFIG/editor_settings-${GODOT_VERSION}.tres" <<EOF
[gd_resource type="EditorSettings" format=3]

[resource]
export/android/android_sdk_path = "${ANDROID_HOME}"
export/android/java_sdk_path = "${JAVA_HOME}"
export/android/debug_keystore = "${CLE}"
export/android/debug_keystore_user = "androiddebugkey"
export/android/debug_keystore_pass = "android"
EOF
export GODOT_ANDROID_KEYSTORE_DEBUG_PATH="$CLE"
export GODOT_ANDROID_KEYSTORE_DEBUG_USER="androiddebugkey"
export GODOT_ANDROID_KEYSTORE_DEBUG_PASSWORD="android"
# Les APK partent en version finale (« release ») : la version de mise au point vérifie chaque ligne de script, et le Quest rame.
# Même clé d'un jour pour les signer.
export GODOT_ANDROID_KEYSTORE_RELEASE_PATH="$CLE"
export GODOT_ANDROID_KEYSTORE_RELEASE_USER="androiddebugkey"
export GODOT_ANDROID_KEYSTORE_RELEASE_PASSWORD="android"

echo "== Import du projet =="
"$GODOT" --headless --import > /tmp/import.log 2>&1 || true
tail -3 /tmp/import.log

echo "== Essais : murs, intérieurs, téléphone, transports, sud, ouest, escalade, livre, habitants, chevaux, monuments, maison d'Adam, souvenirs, soirées, squats, dessous, ardoisières, casque, promenade, sons =="
# Quatre à la fois, chacun avec son dossier de sauvegardes. La ville vit au hasard (passants, voitures) : un essai
# raté se refait une fois, et ses échecs restent écrits plus bas. Raté deux fois, il arrête l'export.
# Il arrive aussi que Godot tombe tout seul (« signal 11 ») : son moteur sonore relit parfois un réglage déjà jeté, quand les
# images défilent bien plus vite que le son, ce qui n'arrive qu'ici. Le jeu n'y est pour rien : l'essai repart, quatre fois au plus.
ESSAIS=(
  "murs_0 --murs-seuls --part=0/3 --qualite=basse"
  "murs_1 --murs-seuls --part=1/3 --qualite=basse"
  "murs_2 --murs-seuls --part=2/3 --qualite=basse"
  "murs_du_sud_0 --sud-seul --parties=murs --part=0/2 --qualite=basse"
  "murs_du_sud_1 --sud-seul --parties=murs --part=1/2 --qualite=basse"
  "arrets --transports-seuls --parties=arrets --qualite=moyenne"
  "sud --sud-seul --parties=quartiers,bords,bus,tram,domaine --qualite=moyenne"
  "ouest --ouest-seul --parties=coutures,bords,murs,plages,pont --qualite=basse"
  "couchant --ouest-seul --parties=couchant,taxi,vie --qualite=moyenne"
  "telephone --tactile-seul --qualite=moyenne"
  "escalade --escalade-seule --parties=sol,obstacles,coins,falaises,chute,souffle,interdits --qualite=basse"
  "toits_0 --escalade-seule --parties=facades,sommets --part=0/2 --nombre=60 --qualite=moyenne"
  "toits_1 --escalade-seule --parties=facades,sommets --part=1/2 --nombre=60 --qualite=moyenne"
  "interieurs --interieurs-seuls"
  "image --image-seule --qualite=moyenne"
  "livre --menus-seuls --parties=pages,manette,habits,carte,regnes,quetes,mots --qualite=basse"
  "pelote --menus-seuls --parties=fil,trajets --qualite=basse"
  "pigeonnier --pigeons-seuls --qualite=basse"
  "gens --gens-seuls --qualite=moyenne"
  "peche --peche-seule --parties=donnees,quete,rates --qualite=moyenne"
  "peche_rives --peche-seule --parties=rives,boutiques --qualite=moyenne"
  "places --peche-seule --parties=postes --qualite=moyenne"
  "chevaux --chevaux-seuls --parties=donnees,manege,montures,vol,saut --qualite=moyenne"
  "planton --chevaux-seuls --parties=planton,reprise,garde_fous,portes,flanerie,carte --qualite=moyenne"
  "monuments --monuments-seuls --parties=donnees,etages,estrades,visites,voisines,reprise,carte --qualite=moyenne"
  "monuments_portes --monuments-seuls --parties=portes,salles --qualite=moyenne"
  "maison_adam --adam-seul --qualite=moyenne"
  "orgue --orgue-seul --parties=donnees,marche,places,console,scene --qualite=moyenne"
  "orgue_quete --orgue-seul --parties=quete,bavardages,reprise,visite --qualite=moyenne"
  "tram_z --tram-z-seul --parties=donnees,quai,cabine,pupitre --qualite=moyenne"
  "tram_z_quete --tram-z-seul --parties=quete,presser,reprise,apres --qualite=moyenne"
  "pont --pont-seul --parties=donnees,pont,route,table,concours --qualite=moyenne"
  "pont_quete --pont-seul --parties=quete,tribunal,estrade,reprise,apres --qualite=moyenne"
  "souvenirs --souvenirs-seuls --qualite=moyenne"
  "soirees_0 --logis-seuls --parties=soirees --maisons=raymonde,hector,dede --qualite=moyenne"
  "soirees_1 --logis-seuls --parties=soirees --maisons=lucien,violette,achille --qualite=moyenne"
  "soirees_2 --logis-seuls --parties=soirees --maisons=doublure,barnabe --qualite=moyenne"
  "logis --logis-seuls --parties=donnees,portes,invitation,jeux,sauvegarde --qualite=moyenne"
  "chez_les_amis --logis-seuls --parties=vivre --qualite=moyenne"
  "squats --squats-seuls --parties=donnees,rues,porter,sauvegarde --qualite=moyenne"
  "squats_0 --squats-seuls --parties=ouvrir,meubler,vivre --maisons=montee,nord,place,doutre,gare --qualite=moyenne"
  "squats_1 --squats-seuls --parties=ouvrir,meubler,vivre --maisons=madeleine,pyramide,marceau,quai,cholet --qualite=moyenne"
  "galeries_0 --dessous-seul --parties=marche --galeries=0/3 --qualite=moyenne"
  "galeries_1 --dessous-seul --parties=marche --galeries=1/3 --qualite=moyenne"
  "galeries_2 --dessous-seul --parties=marche --galeries=2/3 --qualite=moyenne"
  "passages_0 --dessous-seul --parties=passages --galeries=0/3 --qualite=moyenne"
  "passages_1 --dessous-seul --parties=passages --galeries=1/3 --qualite=moyenne"
  "passages_2 --dessous-seul --parties=passages --galeries=2/3 --qualite=moyenne"
  "dessous --dessous-seul --parties=salles,fil --qualite=moyenne"
  "royaume --dessous-seul --parties=histoire --qualite=moyenne"
  "fonds --fonds-seuls --parties=lieux,chats,machines,passages --qualite=moyenne"
  "fonds_pelote --fonds-seuls --parties=fil,plouf,livre --qualite=moyenne"
  "fonds_histoire --fonds-seuls --parties=trajet,corvees --qualite=moyenne"
  "fonds_lac --fonds-seuls --parties=lac --qualite=moyenne"
  "casque_0 --casque-seul --parties=mots,pas,paroles,livre,gestes --qualite=moyenne"
  "casque_1 --casque-seul --parties=etal,portes,voyage,dessous,rebatir,ecran --qualite=moyenne"
  "promenade --promenade-seule --parties=textes,soleil,compter,imprevus,chez_soi,petits,livre --qualite=moyenne"
  "promenade_chasse --promenade-seule --parties=chasse,sud --qualite=moyenne"
  "promenade_rues --promenade-seule --parties=suivre --qualite=moyenne"
  "tresors_0 --promenade-seule --parties=etapes --part=0/3 --qualite=moyenne"
  "tresors_1 --promenade-seule --parties=etapes --part=1/3 --qualite=moyenne"
  "tresors_2 --promenade-seule --parties=etapes --part=2/3 --qualite=moyenne"
  "sons --sons-seuls --parties=fichiers,prises,maestro,paysage,sols,portes --qualite=moyenne"
  "prologue --sons-seuls --parties=prologue --qualite=moyenne"
)
LIMITE="${LIMITE_ESSAI:-480}"   # secondes : un essai en demande 20 à 90
essai() {
  local nom="$1" p journal rates=0 pannes=0; shift
  journal="/tmp/essais/$nom.log"
  while [ "$rates" -lt 2 ] && [ "$pannes" -lt 4 ]; do
    rm -rf "/tmp/essais/$nom"      # pas de sauvegarde laissée par l'essai d'avant
    mkdir -p "/tmp/essais/$nom"
    : > "$journal"
    XDG_DATA_HOME="/tmp/essais/$nom" timeout -k 10 "$LIMITE" "$GODOT" --headless --fixed-fps 60 res://tests/test_auto.tscn -- "$@" > "$journal" 2>&1 &
    p=$!
    # Le bilan est la dernière ligne de l'essai. Très rarement, le moteur se fige ensuite, en se fermant :
    # l'essai est jugé, on lui laisse dix secondes et on n'attend pas plus.
    while kill -0 "$p" 2>/dev/null && ! grep -q "TESTS TERMINES" "$journal"; do sleep 1; done
    for _ in 1 2 3 4 5 6 7 8 9 10; do kill -0 "$p" 2>/dev/null || break; sleep 1; done
    kill "$p" 2>/dev/null || true
    wait "$p" 2>/dev/null || true
    if grep -q "TESTS TERMINES, echecs = 0" "$journal"; then return 0; fi
    if grep -q "TESTS TERMINES" "$journal"; then
      rates=$((rates + 1))
      echo "$nom : raté ($rates)"
    elif grep -q "crashed with signal" "$journal"; then
      pannes=$((pannes + 1))
      echo "$nom : le moteur s'est arrêté tout seul ($pannes)"
    else
      # Sans bilan ni adieu, il s'est figé en route : un essai va bien plus vite que le temps réel. Celui-là ne repart qu'une fois.
      pannes=$((pannes + 2))
      echo "$nom : le moteur s'est figé"
    fi
    grep -E "ECHEC" "$journal" | sed "s/^/   $nom : /" || true
  done
}
if [ "${SANS_TEST:-0}" != "1" ]; then
  for e in "${ESSAIS[@]}"; do
    while [ "$(jobs -rp | wc -l)" -ge 4 ]; do wait -n || true; done
    essai $e &
  done
  wait
  rate=0
  for e in "${ESSAIS[@]}"; do
    nom="${e%% *}"
    echo "-- $nom"
    grep -E "ECHEC|TESTS" "/tmp/essais/$nom.log" || true
    grep -q "TESTS TERMINES, echecs = 0" "/tmp/essais/$nom.log" || { echo "Essai raté : $nom"; tail -5 "/tmp/essais/$nom.log"; rate=1; }
  done
  [ "$rate" = 0 ] || exit 1
fi

echo "== Modèle de compilation Android (pour le Quest) =="
if [ ! -f android/build/build.gradle ]; then
  MODELES="$HOME/.local/share/godot/export_templates/${GODOT_VERSION}.stable"
  mkdir -p android/build
  unzip -q -o "$MODELES/android_source.zip" -d android/build
  echo "${GODOT_VERSION}.stable" > android/.build_version
  touch android/build/.gdignore
fi

mkdir -p build/pc build/pcvr build/android build/quest
echo "== Export PC =="
"$GODOT" --headless --export-release "PC" build/pc/AngersAnime.exe
echo "== Export PCVR =="
"$GODOT" --headless --export-release "PCVR" build/pcvr/AngersAnimeVR.exe
echo "== Export Android =="
"$GODOT" --headless --export-release "Android" build/android/AngersAnime.apk
echo "== Plugin OpenXR Vendors (Quest) =="
mkdir -p /tmp/vendors addons
curl -sSL -o /tmp/vendors/vendors.zip "https://github.com/GodotVR/godot_openxr_vendors/releases/download/${VENDORS_VERSION}/godotopenxrvendorsaddon.zip"
unzip -q -o /tmp/vendors/vendors.zip -d /tmp/vendors
cp -r /tmp/vendors/asset/addons/godotopenxrvendors addons/
"$GODOT" --headless --import > /tmp/import2.log 2>&1 || true
echo "== Export Quest 3 =="
"$GODOT" --headless --export-release "Quest 3" build/quest/AngersAnimeQuest.apk

ls -la build/*/
for f in build/pc/AngersAnime.exe build/pcvr/AngersAnimeVR.exe build/android/AngersAnime.apk build/quest/AngersAnimeQuest.apk; do
  [ -s "$f" ] || { echo "Fichier manquant : $f"; exit 1; }
done
echo "== Les 4 versions sont prêtes =="
