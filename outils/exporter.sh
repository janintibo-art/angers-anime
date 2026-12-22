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

echo "== Import du projet =="
"$GODOT" --headless --import > /tmp/import.log 2>&1 || true
tail -3 /tmp/import.log

echo "== Essais : murs (en trois parts), intérieurs, téléphone =="
# Lancés ensemble, chacun avec son dossier de sauvegardes. Un seul raté arrête l'export.
essai() {
  local nom="$1"; shift
  mkdir -p "/tmp/essais/$nom"
  XDG_DATA_HOME="/tmp/essais/$nom" "$GODOT" --headless --fixed-fps 60 res://tests/test_auto.tscn -- "$@" > "/tmp/essais/$nom.log" 2>&1 || true
}
if [ "${SANS_TEST:-0}" != "1" ]; then
  for k in 0 1 2; do essai "murs_$k" --murs-seuls "--part=$k/3" & done
  { essai interieurs --interieurs-seuls; essai telephone --tactile-seul; } &
  wait
  rate=0
  for nom in murs_0 murs_1 murs_2 interieurs telephone; do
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
"$GODOT" --headless --export-debug "Android" build/android/AngersAnime.apk
echo "== Plugin OpenXR Vendors (Quest) =="
mkdir -p /tmp/vendors addons
curl -sSL -o /tmp/vendors/vendors.zip "https://github.com/GodotVR/godot_openxr_vendors/releases/download/${VENDORS_VERSION}/godotopenxrvendorsaddon.zip"
unzip -q -o /tmp/vendors/vendors.zip -d /tmp/vendors
cp -r /tmp/vendors/asset/addons/godotopenxrvendors addons/
"$GODOT" --headless --import > /tmp/import2.log 2>&1 || true
echo "== Export Quest 3 =="
"$GODOT" --headless --export-debug "Quest 3" build/quest/AngersAnimeQuest.apk

ls -la build/*/
for f in build/pc/AngersAnime.exe build/pcvr/AngersAnimeVR.exe build/android/AngersAnime.apk build/quest/AngersAnimeQuest.apk; do
  [ -s "$f" ] || { echo "Fichier manquant : $f"; exit 1; }
done
echo "== Les 4 versions sont prêtes =="
