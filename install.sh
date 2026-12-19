#!/usr/bin/env bash
# Satsuma YouTube Downloader — macOS / Linux kurulumu
set -euo pipefail
SRC="$(cd "$(dirname "$0")" && pwd)"
if [[ "$(uname)" == "Darwin" ]]; then
    APPDIR="$HOME/Library/Application Support/Satsuma"
else
    APPDIR="${XDG_DATA_HOME:-$HOME/.local/share}/satsuma-app"
fi

echo
echo "  Satsuma YouTube Downloader — Kurulum"
echo

# 1) Python + tkinter
PY=""
for c in python3.13 python3.12 python3.11 python3.10 python3 python; do
    if command -v "$c" >/dev/null 2>&1 && "$c" -c 'import sys; sys.exit(0 if sys.version_info >= (3,9) else 1)' 2>/dev/null; then
        PY="$c"; break
    fi
done
if [[ -z "$PY" ]]; then
    echo "HATA: Python 3.9+ bulunamadı. macOS: brew install python  |  Ubuntu: sudo apt install python3"
    exit 1
fi
if ! "$PY" -c 'import tkinter' 2>/dev/null; then
    echo "HATA: $PY için tkinter eksik."
    echo "  macOS (Homebrew): brew install python-tk"
    echo "  Ubuntu/Debian   : sudo apt install python3-tk python3-venv"
    echo "  Fedora          : sudo dnf install python3-tkinter"
    exit 1
fi
echo "[1/5] Python: $("$PY" --version)"

# 2) Dosyalar
echo "[2/5] Dosyalar kopyalanıyor: $APPDIR"
mkdir -p "$APPDIR"
if [[ "$SRC" != "$APPDIR" ]]; then
    (cd "$SRC" && tar --exclude=.venv --exclude=__pycache__ --exclude=.git --exclude=dist --exclude=build -cf - .) | (cd "$APPDIR" && tar -xf -)
fi

# 3) Paketler
echo "[3/5] Paketler kuruluyor…"
[[ -x "$APPDIR/.venv/bin/python" ]] || "$PY" -m venv "$APPDIR/.venv"
VPY="$APPDIR/.venv/bin/python"
"$VPY" -m pip install --disable-pip-version-check -q --upgrade pip
"$VPY" -m pip install --disable-pip-version-check -q --upgrade -r "$APPDIR/requirements.txt"

# 4) Deno
echo "[4/5] Deno kontrol ediliyor…"
if ! command -v deno >/dev/null 2>&1 && [[ ! -x "$HOME/.deno/bin/deno" ]]; then
    if command -v brew >/dev/null 2>&1; then brew install deno || true
    else curl -fsSL https://deno.land/install.sh | sh -s -- -y >/dev/null || true
    fi
fi

# 5) Kısayollar + kaldırıcı
echo "[5/5] Kısayollar oluşturuluyor…"
(cd "$APPDIR" && "$VPY" -m satsuma --install-shortcuts >/dev/null)
cp "$APPDIR/installer/uninstall.sh" "$APPDIR/uninstall.sh"
chmod +x "$APPDIR/uninstall.sh"
VER="$(cd "$APPDIR" && "$VPY" -m satsuma --version)"

echo
echo "  Kurulum tamamlandı: $VER"
echo "  Uygulamalar menüsünde ve masaüstünde 'Satsuma' kısayolu var."
echo "  Kaldırmak için: \"$APPDIR/uninstall.sh\""
echo
(cd "$APPDIR" && nohup "$VPY" Satsuma.pyw >/dev/null 2>&1 &)
