"""Masaüstü / Başlat menüsü / Uygulamalar kısayolları (Windows, macOS, Linux)."""
from __future__ import annotations

import os
import plistlib
import shutil
import stat
import subprocess
import sys
from pathlib import Path

from .common import APP_ROOT, ASSETS_DIR, FROZEN, IS_MAC, IS_WIN
from .logo import save_assets
from .version import APP_FULL_NAME, APP_ID, APP_NAME, __version__


def launcher() -> tuple[str, list[str], str]:
    """(çalıştırılabilir, argümanlar, çalışma klasörü)"""
    if FROZEN:
        return sys.executable, [], str(Path(sys.executable).parent)
    exe = Path(sys.executable)
    if IS_WIN:
        pyw = exe.with_name("pythonw.exe")
        if pyw.exists():
            exe = pyw
    script = APP_ROOT / "Satsuma.pyw"
    return str(exe), [str(script)], str(APP_ROOT)


def _desktop_dir() -> Path:
    if IS_WIN:
        try:
            out = subprocess.run(["powershell", "-NoProfile", "-Command", "[Environment]::GetFolderPath('Desktop')"],
                                 capture_output=True, text=True, timeout=15, creationflags=0x08000000)
            if out.stdout.strip():
                return Path(out.stdout.strip())
        except Exception:
            pass
    else:
        try:
            out = subprocess.run(["xdg-user-dir", "DESKTOP"], capture_output=True, text=True, timeout=5)
            if out.stdout.strip():
                return Path(out.stdout.strip())
        except Exception:
            pass
    return Path.home() / "Desktop"


def _targets() -> dict:
    if IS_WIN:
        start = Path(os.environ.get("APPDATA", Path.home())) / "Microsoft" / "Windows" / "Start Menu" / "Programs"
        return {"desktop": _desktop_dir() / f"{APP_NAME}.lnk", "menu": start / f"{APP_NAME}.lnk"}
    if IS_MAC:
        return {"app": Path.home() / "Applications" / f"{APP_NAME}.app", "desktop": _desktop_dir() / f"{APP_NAME}.app"}
    apps = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share")) / "applications"
    return {"menu": apps / "satsuma.desktop", "desktop": _desktop_dir() / "satsuma.desktop"}


def _ps_quote(s: str) -> str:
    return "'" + str(s).replace("'", "''") + "'"


def _win_lnk(path: Path, exe: str, args: list[str], workdir: str, icon: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    arg = " ".join(f'"{a}"' for a in args)
    ps = (
        "$s=(New-Object -ComObject WScript.Shell).CreateShortcut(" + _ps_quote(path) + ");"
        f"$s.TargetPath={_ps_quote(exe)};$s.Arguments={_ps_quote(arg)};"
        f"$s.WorkingDirectory={_ps_quote(workdir)};$s.IconLocation={_ps_quote(icon + ',0')};"
        f"$s.Description={_ps_quote(APP_FULL_NAME)};$s.Save()"
    )
    subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", ps],
                   check=True, capture_output=True, timeout=30, creationflags=0x08000000)
    _win_set_id(path)


def _win_set_id(path: Path) -> None:
    """Kısayola uygulama kimliğini yazar; böylece görev çubuğuna sabitlenince Python değil Satsuma simgesi çıkar."""
    try:
        from .winprops import set_shortcut_id
        set_shortcut_id(str(path), APP_ID)
    except Exception:
        pass


def relaunch_command() -> str:
    """Görev çubuğundan açılırken çalıştırılacak tam komut satırı."""
    exe, args, _ = launcher()
    return subprocess.list2cmdline([exe, *args])


def ensure_ids() -> None:
    """Eski sürümün oluşturduğu kısayollara da kimliği ekler (Windows, açılışta arka planda çağrılır)."""
    if IS_WIN:
        for p in _targets().values():
            if p.is_file():
                _win_set_id(p)


def _mac_app(app: Path, exe: str, args: list[str], workdir: str, icns: str | None) -> None:
    if app.exists():
        shutil.rmtree(app)
    macos = app / "Contents" / "MacOS"
    res = app / "Contents" / "Resources"
    macos.mkdir(parents=True)
    res.mkdir(parents=True)
    run = macos / APP_NAME
    quoted = " ".join(f'"{a}"' for a in [exe, *args])
    run.write_text(f'#!/bin/bash\ncd "{workdir}"\nexec {quoted} "$@"\n', encoding="utf-8")
    run.chmod(run.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    plist = {"CFBundleName": APP_NAME, "CFBundleDisplayName": APP_FULL_NAME, "CFBundleExecutable": APP_NAME,
             "CFBundleIdentifier": "app.satsuma.downloader", "CFBundleVersion": __version__,
             "CFBundleShortVersionString": __version__, "CFBundlePackageType": "APPL"}
    if icns:
        shutil.copy(icns, res / "satsuma.icns")
        plist["CFBundleIconFile"] = "satsuma.icns"
    with open(app / "Contents" / "Info.plist", "wb") as f:
        plistlib.dump(plist, f)


def _linux_desktop(path: Path, exe: str, args: list[str], workdir: str, icon: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    cmd = " ".join(f'"{a}"' for a in [exe, *args])
    path.write_text(
        "[Desktop Entry]\nType=Application\n"
        f"Name={APP_NAME}\nGenericName=YouTube Downloader\nComment={APP_FULL_NAME}\n"
        f"Exec={cmd} %U\nPath={workdir}\nIcon={icon}\nTerminal=false\n"
        "Categories=Network;AudioVideo;\nStartupWMClass=Satsuma\n", encoding="utf-8")
    path.chmod(0o755)
    subprocess.run(["gio", "set", str(path), "metadata::trusted", "true"], capture_output=True)


def install(desktop: bool = True, menu: bool = True) -> list[str]:
    """Kısayolları oluşturur, oluşturulan yolları döndürür."""
    assets = save_assets(ASSETS_DIR)
    exe, args, workdir = launcher()
    made: list[str] = []
    t = _targets()
    if IS_WIN:
        for key, want in (("desktop", desktop), ("menu", menu)):
            if want:
                _win_lnk(t[key], exe, args, workdir, str(assets["ico"]))
                made.append(str(t[key]))
    elif IS_MAC:
        _mac_app(t["app"], exe, args, workdir, str(assets.get("icns")) if assets.get("icns") else None)
        made.append(str(t["app"]))
        if desktop:
            if t["desktop"].is_symlink() or t["desktop"].exists():
                t["desktop"].unlink()
            t["desktop"].symlink_to(t["app"])
            made.append(str(t["desktop"]))
    else:
        for key, want in (("menu", menu), ("desktop", desktop)):
            if want:
                _linux_desktop(t[key], exe, args, workdir, str(assets["png"]))
                made.append(str(t[key]))
    return made


def uninstall() -> list[str]:
    removed = []
    for p in _targets().values():
        try:
            if p.is_symlink() or p.is_file():
                p.unlink()
                removed.append(str(p))
            elif p.is_dir():
                shutil.rmtree(p)
                removed.append(str(p))
        except Exception:
            pass
    return removed


def installed() -> bool:
    return any(p.exists() for p in _targets().values())
