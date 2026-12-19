#!/usr/bin/env python3
"""Satsuma YouTube Downloader — başlatıcı (çift tıklayın)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

try:
    from satsuma.app import main
except ImportError as exc:  # eksik paket: kullanıcıya göster
    try:
        import tkinter.messagebox as mb
        mb.showerror("Satsuma", f"Eksik paket: {exc.name}\n\nKurulum programını (Kurulum.bat / install.sh) çalıştırın.")
    except Exception:
        print("Eksik paket:", exc)
    sys.exit(1)

main()
