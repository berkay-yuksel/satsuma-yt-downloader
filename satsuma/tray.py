"""Sistem tepsisi simgesi (pystray). Yoksa ya da desteklenmiyorsa sessizce devre dışı kalır."""
from __future__ import annotations

import sys
import threading

from .i18n import t as _t


class Tray:
    def __init__(self, title: str, image, on_show, on_quit, on_folder, on_cancel_all) -> None:
        self.ok = False
        self.icon = None
        if sys.platform == "darwin":  # macOS'ta tepsi ana iş parçacığı ister; Tk ile çakışır
            return
        try:
            import pystray
        except Exception:
            return
        try:
            menu = pystray.Menu(
                pystray.MenuItem(_t("Göster"), lambda *_: on_show(), default=True),
                pystray.MenuItem(_t("İndirme klasörünü aç"), lambda *_: on_folder()),
                pystray.MenuItem(_t("Tüm indirmeleri durdur"), lambda *_: on_cancel_all()),
                pystray.Menu.SEPARATOR,
                pystray.MenuItem(_t("Çıkış"), lambda *_: on_quit()),
            )
            self.icon = pystray.Icon("satsuma", image, title, menu)
            try:
                self.icon.run_detached(setup=lambda icon: None)
            except (NotImplementedError, AttributeError, TypeError):
                threading.Thread(target=lambda: self.icon.run(setup=lambda icon: None),
                                 daemon=True, name="satsuma-tray").start()
            self.ok = True
        except Exception:
            self.icon = None
            self.ok = False

    def show(self) -> None:
        if self.icon is not None:
            try:
                self.icon.visible = True
            except Exception:
                pass

    def docked(self) -> bool:
        """Simge gerçekten bir tepsiye yerleşti mi? (Linux/xorg'da tepsi yöneticisi olmayabilir)"""
        if self.icon is None:
            return False
        if type(self.icon).__module__.endswith("_xorg"):
            return bool(getattr(self.icon, "_systray_manager", None))
        return True

    def hide(self) -> None:
        if self.icon is not None:
            try:
                self.icon.visible = False
            except Exception:
                pass

    def set_title(self, text: str) -> None:
        if self.icon is not None:
            try:
                self.icon.title = text[:120]
            except Exception:
                pass

    def notify(self, message: str, title: str = "") -> None:
        if self.icon is not None:
            try:
                if self.icon.visible and getattr(self.icon, "HAS_NOTIFICATION", True):
                    self.icon.notify(message, title)
            except Exception:
                pass

    def stop(self) -> None:
        if self.icon is not None:
            try:
                self.icon.visible = False
                self.icon.stop()
            except Exception:
                pass
