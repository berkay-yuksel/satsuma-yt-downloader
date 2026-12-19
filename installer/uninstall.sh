#!/usr/bin/env bash
# Satsuma YouTube Downloader — kaldırıcı (macOS / Linux)
set -uo pipefail
if [[ "$(uname)" == "Darwin" ]]; then
    APPDIR="$HOME/Library/Application Support/Satsuma"
else
    APPDIR="${XDG_DATA_HOME:-$HOME/.local/share}/satsuma-app"
fi
read -r -p "Satsuma kaldırılsın mı? İndirilen videolar silinmez. [e/H] " ok
[[ "$ok" =~ ^[eEyY]$ ]] || exit 0
pkill -f "$APPDIR/Satsuma.pyw" 2>/dev/null || true
(cd "$APPDIR" && "$APPDIR/.venv/bin/python" -m satsuma --remove-shortcuts >/dev/null 2>&1) || true
rm -rf -- "$APPDIR"
read -r -p "Ayarlar (~/.satsuma) da silinsin mi? [e/H] " ok
if [[ "$ok" =~ ^[eEyY]$ ]]; then rm -rf -- "$HOME/.satsuma"; fi
echo "Satsuma kaldırıldı."
