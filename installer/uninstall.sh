#!/usr/bin/env bash
# Satsuma YouTube Downloader — kaldırıcı / uninstaller (macOS / Linux)
set -uo pipefail
if [[ "$(uname)" == "Darwin" ]]; then
    APPDIR="$HOME/Library/Application Support/Satsuma"
else
    APPDIR="${XDG_DATA_HOME:-$HOME/.local/share}/satsuma-app"
fi
UILANG="$(head -n1 "$APPDIR/lang.txt" 2>/dev/null | tr -d '[:space:]')"
[[ "$UILANG" == "en" ]] || UILANG="tr"
m() { if [[ "$UILANG" == "en" ]]; then printf '%s' "$2"; else printf '%s' "$1"; fi; }

read -r -p "$(m 'Satsuma kaldırılsın mı? İndirilen videolar silinmez. [e/H] ' 'Uninstall Satsuma? Downloaded videos are kept. [y/N] ')" ok
[[ "$ok" =~ ^[eEyY]$ ]] || exit 0
pkill -f "$APPDIR/Satsuma.pyw" 2>/dev/null || true
(cd "$APPDIR" && "$APPDIR/.venv/bin/python" -m satsuma --remove-shortcuts >/dev/null 2>&1) || true
rm -rf -- "$APPDIR"
read -r -p "$(m 'Ayarlar (~/.satsuma) da silinsin mi? [e/H] ' 'Delete the settings (~/.satsuma) too? [y/N] ')" ok
if [[ "$ok" =~ ^[eEyY]$ ]]; then rm -rf -- "$HOME/.satsuma"; fi
m "Satsuma kaldırıldı." "Satsuma was uninstalled."; echo
