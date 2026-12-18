#!/usr/bin/env bash
# Satsuma YouTube Downloader — macOS / Linux kurulumu (setup)
set -euo pipefail
SRC="$(cd "$(dirname "$0")" && pwd)"
if [[ "$(uname)" == "Darwin" ]]; then
    APPDIR="$HOME/Library/Application Support/Satsuma"
else
    APPDIR="${XDG_DATA_HOME:-$HOME/.local/share}/satsuma-app"
fi

# 0) Dil / Language  (SATSUMA_LANG=tr|en ile sorulmadan da seçilebilir)
UILANG="${SATSUMA_LANG:-}"
if [[ "$UILANG" != "tr" && "$UILANG" != "en" ]]; then
    case "${LC_ALL:-${LANG:-}}" in tr*) UILANG="tr" ;; *) UILANG="en" ;; esac
    if [[ -t 0 ]]; then
        echo
        echo "  Satsuma YouTube Downloader"
        echo
        echo "  Dil seçin / Choose your language:"
        echo "    1 - Türkçe"
        echo "    2 - English"
        read -r -p "  [1/2]: " ans || true
        case "$ans" in 1) UILANG="tr" ;; 2) UILANG="en" ;; esac
    fi
fi
m() { if [[ "$UILANG" == "en" ]]; then printf '%s\n' "$2"; else printf '%s\n' "$1"; fi; }

echo
m "  Satsuma YouTube Downloader — Kurulum" "  Satsuma YouTube Downloader — Setup"
echo

# 1) Python + tkinter
PY=""
FIRST=""
for c in python3.13 python3.12 python3.11 python3.10 python3 python; do
    if command -v "$c" >/dev/null 2>&1 && "$c" -c 'import sys; sys.exit(0 if sys.version_info >= (3,9) else 1)' 2>/dev/null; then
        [[ -n "$FIRST" ]] || FIRST="$c"
        if "$c" -c 'import tkinter' 2>/dev/null; then PY="$c"; break; fi
    fi
done
[[ -n "$PY" ]] || PY="$FIRST"   # tkinter'lı yoksa aşağıda ne kurulacağı söylenir
if [[ -z "$PY" ]]; then
    m "HATA: Python 3.9+ bulunamadı. macOS: brew install python  |  Ubuntu: sudo apt install python3" \
      "ERROR: Python 3.9+ not found. macOS: brew install python  |  Ubuntu: sudo apt install python3"
    exit 1
fi
if ! "$PY" -c 'import tkinter' 2>/dev/null; then
    m "HATA: $PY için tkinter eksik." "ERROR: tkinter is missing for $PY."
    echo "  macOS (Homebrew): brew install python-tk"
    echo "  Ubuntu/Debian   : sudo apt install python3-tk python3-venv"
    echo "  Fedora          : sudo dnf install python3-tkinter"
    exit 1
fi
echo "[1/5] Python: $("$PY" --version)"

# 2) Dosyalar
m "[2/5] Dosyalar kopyalanıyor: $APPDIR" "[2/5] Copying files to: $APPDIR"
mkdir -p "$APPDIR"
if [[ "$SRC" != "$APPDIR" ]]; then
    (cd "$SRC" && tar --exclude=.venv --exclude=__pycache__ --exclude=.git --exclude=dist --exclude=build -cf - .) | (cd "$APPDIR" && tar -xf -)
fi

# 3) Paketler
m "[3/5] Paketler kuruluyor…" "[3/5] Installing packages…"
[[ -x "$APPDIR/.venv/bin/python" ]] || "$PY" -m venv "$APPDIR/.venv"
VPY="$APPDIR/.venv/bin/python"
"$VPY" -m pip install --disable-pip-version-check -q --upgrade pip
"$VPY" -m pip install --disable-pip-version-check -q --upgrade -r "$APPDIR/requirements.txt"

# 4) Deno
m "[4/5] Deno kontrol ediliyor…" "[4/5] Checking Deno…"
if ! command -v deno >/dev/null 2>&1 && [[ ! -x "$HOME/.deno/bin/deno" ]]; then
    if command -v brew >/dev/null 2>&1; then brew install deno || true
    else curl -fsSL https://deno.land/install.sh | sh -s -- -y >/dev/null || true
    fi
fi

# 5) Dil + kısayollar + kaldırıcı
m "[5/5] Kısayollar oluşturuluyor…" "[5/5] Creating shortcuts…"
(cd "$APPDIR" && "$VPY" -m satsuma --set-language "$UILANG" >/dev/null)
(cd "$APPDIR" && "$VPY" -m satsuma --install-shortcuts >/dev/null)
printf '%s\n' "$UILANG" > "$APPDIR/lang.txt"
cp "$APPDIR/installer/uninstall.sh" "$APPDIR/uninstall.sh"
chmod +x "$APPDIR/uninstall.sh"
VER="$(cd "$APPDIR" && "$VPY" -m satsuma --version)"

echo
m "  Kurulum tamamlandı: $VER" "  Setup complete: $VER"
m "  Uygulamalar menüsünde ve masaüstünde 'Satsuma' kısayolu var." \
  "  A 'Satsuma' shortcut is in the applications menu and on the desktop."
m "  Kaldırmak için: \"$APPDIR/uninstall.sh\"" "  To uninstall: \"$APPDIR/uninstall.sh\""
echo
(cd "$APPDIR" && nohup "$VPY" Satsuma.pyw >/dev/null 2>&1 &)
