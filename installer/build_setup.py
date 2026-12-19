#!/usr/bin/env python3
"""Satsuma-<sürüm>-Windows-x64-Setup.exe üretir (Linux, macOS ya da Windows üzerinde çalışır).

Gerekenler: Python 3.9+, pip, Pillow ve NSIS (`makensis`).
  Linux : sudo apt install nsis
  macOS : brew install makensis
  Win   : winget install NSIS.NSIS

Kullanım:  python installer/build_setup.py

Adımlar:
  1. Windows için Tkinter içeren bağımsız Python'u indirir (python-build-standalone)
  2. Gerekli paketlerin Windows sürümlerini bu Python'a kurar
  3. Deno'yu (YouTube için JavaScript motoru) indirir
  4. Uygulamayı kopyalar, .pyc'leri önceden derler
  5. Sihirbaz görsellerini ve simgeleri üretir
  6. NSIS ile Satsuma.exe başlatıcısını ve kurulum sihirbazını derler
"""
from __future__ import annotations

import compileall
import py_compile
import os
import shutil
import subprocess
import sys
import tarfile
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BUILD = ROOT / "build"
DL = BUILD / "dl"
STAGE = BUILD / "stage"
DIST = ROOT / "dist"

PYTHON_URL = os.environ.get(
    "SATSUMA_PYTHON_URL",
    "https://github.com/astral-sh/python-build-standalone/releases/download/20260718/"
    "cpython-3.12.13%2B20260718-x86_64-pc-windows-msvc-install_only_stripped.tar.gz")
DENO_URL = "https://github.com/denoland/deno/releases/latest/download/deno-x86_64-pc-windows-msvc.zip"
PY_TAG = "3.12"

sys.path.insert(0, str(ROOT))
from satsuma.version import AUTHOR, REPO_URL, __version__  # noqa: E402


def log(msg: str) -> None:
    print(f"\n▶ {msg}", flush=True)


def download(url: str, dest: Path) -> Path:
    if dest.exists() and dest.stat().st_size > 0:
        return dest
    dest.parent.mkdir(parents=True, exist_ok=True)
    print(f"  indiriliyor: {url}")
    with urllib.request.urlopen(url) as r, open(dest.with_suffix(".tmp"), "wb") as f:
        shutil.copyfileobj(r, f)
    dest.with_suffix(".tmp").rename(dest)
    return dest


def find_makensis() -> str:
    for cand in (shutil.which("makensis"), r"C:\Program Files (x86)\NSIS\makensis.exe", r"C:\Program Files\NSIS\makensis.exe"):
        if cand and Path(cand).exists():
            return cand
    sys.exit("makensis bulunamadı. NSIS kurun (Linux: apt install nsis, Windows: winget install NSIS.NSIS).")


def make_images() -> None:
    from PIL import Image, ImageDraw, ImageFont
    from satsuma.logo import make_logo, save_assets

    assets = save_assets(BUILD / "assets")
    shutil.copy(assets["ico"], BUILD / "setup.ico")
    shutil.copy(assets["ico"], STAGE / "satsuma.ico")

    def font(size):
        for name in ("Poppins-Bold.ttf", "DejaVuSans-Bold.ttf", "segoeuib.ttf", "Arial Bold.ttf"):
            for base in ("/usr/share/fonts/truetype/google-fonts", "/usr/share/fonts/truetype/dejavu",
                         r"C:\Windows\Fonts", "/Library/Fonts", "/System/Library/Fonts/Supplemental"):
                p = Path(base) / name
                if p.exists():
                    return ImageFont.truetype(str(p), size)
        return ImageFont.load_default()

    # karşılama/bitiş sayfası yan görseli: 164x314 (2x çizip küçültülür)
    W, H = 328, 628
    img = Image.new("RGB", (W, H))
    top, bot = (255, 160, 64), (226, 86, 12)
    px = img.load()
    for y in range(H):
        t = y / (H - 1)
        c = tuple(int(top[i] + (bot[i] - top[i]) * t) for i in range(3))
        for x in range(W):
            px[x, y] = c
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(glow).ellipse((-120, 60, W + 120, 520), fill=(255, 236, 200, 70))
    img = Image.alpha_composite(img.convert("RGBA"), glow)
    logo = make_logo(236)
    img.alpha_composite(logo, ((W - 236) // 2, 150))
    d = ImageDraw.Draw(img)
    f1, f2 = font(44), font(19)
    for text, f, y, a in (("Satsuma", f1, 418, 255), ("YouTube Downloader", f2, 474, 235), (f"v{__version__}", f2, 548, 210), ("github.com/berkay-yuksel", font(14), 584, 190)):
        w = d.textlength(text, font=f)
        d.text(((W - w) / 2, y), text, font=f, fill=(255, 255, 255, a))
    img.convert("RGB").resize((164, 314), Image.LANCZOS).save(BUILD / "wizard.bmp")

    # üst başlık görseli: 150x57
    hdr = Image.new("RGBA", (300, 114), (255, 255, 255, 255))
    hdr.alpha_composite(make_logo(96), (196, 9))
    hdr.convert("RGB").resize((150, 57), Image.LANCZOS).save(BUILD / "header.bmp")


def main() -> None:
    makensis = find_makensis()
    log(f"Satsuma {__version__} kurulum paketi hazırlanıyor")
    if STAGE.exists():
        shutil.rmtree(STAGE)
    STAGE.mkdir(parents=True)

    log("1/6 Windows için Python")
    py_tar = download(PYTHON_URL, DL / "python-win.tar.gz")
    with tarfile.open(py_tar) as tf:
        tf.extractall(BUILD / "py-extract")
    shutil.move(str(BUILD / "py-extract" / "python"), STAGE / "runtime")
    shutil.rmtree(BUILD / "py-extract", ignore_errors=True)
    for junk in ("include", "libs", "Scripts"):
        shutil.rmtree(STAGE / "runtime" / junk, ignore_errors=True)

    log("2/6 Paketler (Windows sürümleri)")
    site = STAGE / "runtime" / "Lib" / "site-packages"
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--disable-pip-version-check",
                    "--target", str(site), "--platform", "win_amd64", "--python-version", PY_TAG,
                    "--implementation", "cp", "--only-binary=:all:", "--upgrade",
                    "-r", str(ROOT / "requirements.txt")], check=True)
    for junk in ("bin", "Xlib", "share"):
        shutil.rmtree(site / junk, ignore_errors=True)

    log("3/6 Deno")
    deno_zip = download(DENO_URL, DL / "deno-win.zip")
    (STAGE / "bin").mkdir()
    with zipfile.ZipFile(deno_zip) as zf:
        zf.extract("deno.exe", STAGE / "bin")

    log("4/6 Uygulama dosyaları")
    app = STAGE / "app"
    app.mkdir()
    shutil.copytree(ROOT / "satsuma", app / "satsuma", ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    for f in ("Satsuma.pyw", "CHANGELOG.md", "README.md", "requirements.txt"):
        shutil.copy(ROOT / f, app / f)
    print("  .pyc dosyaları derleniyor (ilk açılışı hızlandırır)…")
    if sys.version_info[:2] == tuple(int(x) for x in PY_TAG.split(".")):
        for target in (app, site, STAGE / "runtime" / "Lib"):
            compileall.compile_dir(str(target), quiet=1, workers=0,
                                   invalidation_mode=py_compile.PycInvalidationMode.UNCHECKED_HASH)
    else:
        print(f"  (atlandı: derleme için Python {PY_TAG} gerekir)")

    log("5/6 Görseller ve simgeler")
    make_images()

    log("6/6 NSIS: başlatıcı ve kurulum sihirbazı")
    DIST.mkdir(exist_ok=True)
    defs = [f"-DVERSION={__version__}", f"-DPUBLISHER={AUTHOR}", f"-DREPO_URL={REPO_URL}"]
    subprocess.run([makensis, "-V2", "-INPUTCHARSET", "UTF8", *defs, f"-DOUTDIR={STAGE}",
                    str(ROOT / "installer" / "launcher.nsi")], check=True)
    os.remove(STAGE / "satsuma.ico")
    subprocess.run([makensis, "-V2", "-INPUTCHARSET", "UTF8", *defs, f"-DSTAGE={STAGE}", f"-DOUTDIR={DIST}",
                    str(ROOT / "installer" / "setup.nsi")], check=True)
    out = DIST / f"Satsuma-{__version__}-Windows-x64-Setup.exe"
    import hashlib
    digest = hashlib.sha256(out.read_bytes()).hexdigest()
    (DIST / (out.name + ".sha256")).write_text(f"{digest}  {out.name}\n", encoding="utf-8")
    log(f"Hazır: {out}  ({out.stat().st_size / 1024 / 1024:.0f} MB)\n  SHA-256: {digest}")


if __name__ == "__main__":
    main()
