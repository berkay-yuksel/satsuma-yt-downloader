#!/usr/bin/env python3
"""Satsuma YouTube Downloader — başlatıcı (çift tıklayın). Paketlenmiş Satsuma.exe'nin de giriş noktasıdır."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

try:
    from satsuma.__main__ import cli
    cli()
except ModuleNotFoundError as exc:  # eksik paket: kullanıcıya göster
    try:
        import tkinter.messagebox as mb
        from satsuma.common import Settings
        from satsuma.i18n import set_lang, t
        set_lang(Settings.load().language)
        mb.showerror("Satsuma", t("missing_package", name=exc.name))
    except Exception:
        print("Eksik paket / Missing package:", exc)
    sys.exit(1)
