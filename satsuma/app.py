"""Satsuma — ana pencere ve arayüz bileşenleri."""
from __future__ import annotations

import copy
import os
import queue
import subprocess
import sys
import threading
import time
import tkinter as tk
import webbrowser
from pathlib import Path
from tkinter import filedialog, messagebox, ttk
from tkinter import font as tkfont

import customtkinter as ctk
import yt_dlp
from PIL import ImageTk
from yt_dlp.utils import sanitize_filename

from . import shortcuts, single, winshell
from .i18n import LANG, LANGUAGES, pct
from .i18n import detect_language_for_auto
from .i18n import t as tr
from .common import (ACCENT, ACCENT_H, ACCENT_SOFT, APP_ROOT, ASSETS_DIR, BG, BORDER, CARD, CARD2, CARD3,
                     CONFIG_DIR, DEFAULT_CHOICES, FROZEN, GREEN, IS_MAC, IS_WIN, MUTED, RED, TEXT, TIER_NAMES,
                     TRACK, YELLOW, Env, Settings, clean_error, extract_urls, fmt_size, fmt_time, link_kind,
                     open_path, quality_label, LOG_FILE, log_event)
from .engine import Entry, Media, Task, probe, probe_entry, worker_download
from .logo import make_logo, save_assets
from .tray import Tray
from . import updates
from .version import (APP_FULL_NAME, APP_ID, APP_NAME, AUTHOR, ISSUES_URL, RELEASES_URL, REPO_URL,
                      __version__)

PLACEHOLDER = tr("YouTube bağlantısını buraya yapıştırın — video, playlist ya da kanal.\n"
                "Birden fazla bağlantı için her satıra bir tane yazın.")


def pick(mode_color):
    """(açık, koyu) renk çiftinden geçerli temadakini seçer (ttk/tk widget'ları için)."""
    if isinstance(mode_color, (tuple, list)):
        return mode_color[1] if ctk.get_appearance_mode() == "Dark" else mode_color[0]
    return mode_color


# =========================================================================== küçük yardımcılar
class Fonts:
    def __init__(self) -> None:
        fam = "Segoe UI" if IS_WIN else (None if not IS_MAC else "SF Pro Text")
        kw = {"family": fam} if fam else {}
        self.family = fam or tkfont.nametofont("TkDefaultFont").actual("family")
        self.title = ctk.CTkFont(size=20, weight="bold", **kw)
        self.h = ctk.CTkFont(size=14, weight="bold", **kw)
        self.big = ctk.CTkFont(size=16, weight="bold", **kw)
        self.body = ctk.CTkFont(size=13, **kw)
        self.bodyb = ctk.CTkFont(size=13, weight="bold", **kw)
        self.small = ctk.CTkFont(size=12, **kw)
        self.smallb = ctk.CTkFont(size=12, weight="bold", **kw)
        self.tiny = ctk.CTkFont(size=11, **kw)
        self.tinyb = ctk.CTkFont(size=11, weight="bold", **kw)
        self.icon = ctk.CTkFont(size=22, weight="bold", **kw)


def ghost(master, text, command, f: Fonts, width=0, height=32, **kw):
    return ctk.CTkButton(master, text=text, command=command, width=width, height=height, corner_radius=8,
                         fg_color=CARD2, hover_color=CARD3, text_color=TEXT, font=f.small, **kw)


def primary(master, text, command, f: Fonts, width=0, height=38, **kw):
    return ctk.CTkButton(master, text=text, command=command, width=width, height=height, corner_radius=10,
                         fg_color=ACCENT, hover_color=ACCENT_H, text_color="#FFFFFF",
                         text_color_disabled=("#F4E7DC", "#8C6A52"), font=f.bodyb, **kw)


# =========================================================================== tablo stili
def style_tree(widget, fonts: "Fonts") -> str:
    style = ttk.Style(widget)
    try:
        style.theme_use("clam")
    except tk.TclError:
        pass
    scale = ctk.ScalingTracker.get_widget_scaling(widget)
    name = "Satsuma.Treeview"
    bg, fg = pick(CARD2), pick(TEXT)
    style.configure(name, background=bg, fieldbackground=bg, foreground=fg, borderwidth=0,
                    rowheight=int(26 * scale), font=(fonts.family, 10))
    style.configure(name + ".Heading", background=pick(CARD3), foreground=pick(MUTED), relief="flat",
                    font=(fonts.family, 9, "bold"), borderwidth=0)
    style.map(name, background=[("selected", pick(ACCENT_SOFT))], foreground=[("selected", fg)])
    style.map(name + ".Heading", background=[("active", pick(CARD3))])
    style.layout(name, [("Treeview.treearea", {"sticky": "nswe"})])
    return name


def make_tree(owner, parent, fonts, columns, widths, height=7, selectmode="browse"):
    """Kenarlıklı çerçeve içinde tema uyumlu Treeview + kaydırma çubuğu. (frame, tree) döner."""
    name = style_tree(owner, fonts)
    frame = ctk.CTkFrame(parent, fg_color=CARD2, corner_radius=10)
    frame.grid_columnconfigure(0, weight=1)
    tree = ttk.Treeview(frame, columns=[c for c, _ in columns], show="headings", height=height,
                        style=name, selectmode=selectmode)
    for (cid, head), (w, stretch, anchor) in zip(columns, widths):
        tree.heading(cid, text=head, anchor=anchor)
        tree.column(cid, width=w, stretch=stretch, anchor=anchor)
    tree.grid(row=0, column=0, sticky="nsew", padx=6, pady=6)
    sb = ctk.CTkScrollbar(frame, command=tree.yview, button_color=CARD3, button_hover_color=MUTED)
    sb.grid(row=0, column=1, sticky="ns", pady=6)
    tree.configure(yscrollcommand=sb.set)
    for tag, color in (("off", MUTED), ("err", RED), ("ok", GREEN), ("run", ACCENT), ("wait", YELLOW)):
        tree.tag_configure(tag, foreground=pick(color))
    return frame, tree


def text_bar(frac: float, width: int = 10) -> str:
    n = max(0, min(width, round(frac * width)))
    return "▰" * n + "▱" * (width - n)


# =========================================================================== kuyruk kartı
STATUS_STYLE = {
    "queued": (tr("Sırada"), MUTED),
    "downloading": (tr("İndiriliyor"), ACCENT),
    "processing": (tr("İşleniyor"), YELLOW),
    "paused": (tr("Duraklatıldı"), YELLOW),
    "done": (tr("Tamamlandı"), GREEN),
    "error": (tr("Hata"), RED),
    "cancelled": (tr("İptal edildi"), MUTED),
}


def child_status_text(c: Task) -> tuple[str, str, str]:
    """(durum, ilerleme, etiket) — playlist tablosundaki bir video satırı için."""
    if c.status == "downloading":
        bits = [pct(c.progress)]
        if c.speed:
            bits.append(f"{fmt_size(c.speed)}/s")
        if c.eta is not None:
            bits.append(f"{fmt_time(c.eta)}")
        return "  ".join(bits), text_bar(c.progress), "run"
    if c.status == "processing":
        return (c.stage or tr("İşleniyor…")).rstrip("…") + "…", text_bar(c.progress), "wait"
    if c.status == "queued":
        return tr("Sırada"), text_bar(0), "off"
    if c.status == "paused":
        return tr("Duraklatıldı  {p}", p=pct(c.progress)), text_bar(c.progress), "wait"
    if c.status == "done":
        return tr("Tamamlandı ✓"), text_bar(1), "ok"
    if c.status == "error":
        return tr("Hata: ") + (c.error or "?"), "", "err"
    if c.status == "cancelled":
        return tr("Atlandı"), "", "off"
    return c.status, "", ""


class TaskCard(ctk.CTkFrame):
    def __init__(self, master, app: "App", task: Task) -> None:
        super().__init__(master, fg_color=CARD, corner_radius=14, border_width=1, border_color=BORDER)
        self.app, self.task, f = app, task, app.fonts
        self.grid_columnconfigure(2, weight=1)

        self.check = ctk.CTkCheckBox(self, text="", width=22, checkbox_width=18, checkbox_height=18,
                                     corner_radius=5, fg_color=ACCENT, hover_color=ACCENT_H, border_color=CARD3,
                                     command=self._toggle)
        self.check.grid(row=0, column=0, rowspan=3, padx=(14, 0))

        self.thumb = ctk.CTkLabel(self, text="▶", width=128, height=72, corner_radius=10,
                                  fg_color=CARD2, text_color=MUTED, font=f.icon)
        self.thumb.grid(row=0, column=1, rowspan=3, padx=(10, 14), pady=12, sticky="w")

        top = ctk.CTkFrame(self, fg_color="transparent")
        top.grid(row=0, column=2, sticky="ew", pady=(12, 0))
        top.grid_columnconfigure(0, weight=1)
        self.top = top
        self.title = ctk.CTkLabel(top, text="", font=f.bodyb, text_color=TEXT, anchor="w", justify="left")
        self.title.grid(row=0, column=0, sticky="ew")
        self.badge = ctk.CTkLabel(top, text="", font=f.tinyb, corner_radius=6, height=20, fg_color=CARD2)
        self.badge.grid(row=0, column=1, padx=(10, 0))

        self.meta = ctk.CTkLabel(self, text="", font=f.small, text_color=MUTED, anchor="w", justify="left")
        self.meta.grid(row=1, column=2, sticky="ew", pady=(2, 0))

        self.bar = ctk.CTkProgressBar(self, height=6, corner_radius=3, fg_color=TRACK, progress_color=ACCENT)
        self.bar.set(0)
        self.bar.grid(row=2, column=2, sticky="ew", pady=(6, 12))

        self.btns = ctk.CTkFrame(self, fg_color="transparent")
        self.btns.grid(row=0, column=3, rowspan=3, padx=12, sticky="e")
        self._btn_state = None
        self._last_w = 0
        top.bind("<Configure>", self._wrap)

        self.tree = None
        self.panel = None
        if task.is_group:
            self._build_children()

        for w in (self, self.thumb, self.title, self.meta, top):
            w.bind("<Button-3>", self._menu)
            w.bind("<Double-Button-1>", lambda e: self.app.play_task(self.task))
            if IS_MAC:
                w.bind("<Button-2>", self._menu)
        if task.thumb is not None:
            self.set_thumb(task.thumb)
        self.refresh()

    # ------------------------------------------------------------------ playlist tablosu
    def _build_children(self) -> None:
        f, a, t = self.app.fonts, self.app, self.task
        self.toggle_btn = ctk.CTkButton(self.btns, text="", width=118, height=28, corner_radius=8, font=f.small,
                                        fg_color="transparent", hover_color=CARD2, text_color=MUTED,
                                        command=self._toggle_panel)
        panel = ctk.CTkFrame(self, fg_color="transparent")
        panel.grid_columnconfigure(0, weight=1)
        self.panel = panel
        n = len(t.children)
        frame, tree = make_tree(self, panel, f,
                                [("idx", "#"), ("title", tr("Video")), ("state", tr("Durum")), ("bar", tr("İlerleme")), ("size", tr("Boyut"))],
                                [(44, False, "center"), (340, True, "w"), (250, False, "w"),
                                 (110, False, "w"), (90, False, "e")],
                                height=min(max(n, 2), 8), selectmode="extended")
        frame.grid(row=0, column=0, sticky="ew")
        for cid in t.children:
            c = a.tasks.get(cid)
            if c:
                tree.insert("", "end", iid=str(cid), values=(c.entry_index, c.title, "", "", ""))
        tree.bind("<Double-Button-1>", self._tree_double)
        tree.bind("<Button-3>", self._tree_menu)
        if IS_MAC:
            tree.bind("<Button-2>", self._tree_menu)
        tree.bind("<<TreeviewSelect>>", lambda e: self._paint_toolbar())
        self.tree = tree

        bar = ctk.CTkFrame(panel, fg_color="transparent")
        bar.grid(row=1, column=0, sticky="ew", pady=(6, 0))
        self.tb = {}
        for key, label in (("pause", tr("Duraklat")), ("resume", tr("▶  Devam et")), ("skip", tr("Atla")),
                           ("retry", tr("Tekrar dene")), ("front", tr("Öne al")), ("play", tr("Oynat"))):
            b = ghost(bar, label, lambda k=key: self._child_action(k), f, height=28)
            b.pack(side="left", padx=(0, 6))
            self.tb[key] = b
        self.sel_info = ctk.CTkLabel(bar, text="", font=f.tiny, text_color=MUTED)
        self.sel_info.pack(side="right")

    def _toggle_panel(self) -> None:
        self.task.expanded = not self.task.expanded
        self.refresh()

    def _selected_children(self) -> list[Task]:
        if self.tree is None:
            return []
        return [self.app.tasks[int(i)] for i in self.tree.selection() if int(i) in self.app.tasks]

    def _paint_toolbar(self) -> None:
        sel = self._selected_children()
        can = {
            "pause": any(c.active or c.status == "queued" for c in sel),
            "resume": any(c.status == "paused" for c in sel),
            "skip": any(not c.finished for c in sel),
            "retry": any(c.status in ("error", "cancelled") for c in sel),
            "front": any(c.waiting for c in sel),
            "play": any(c.status == "done" for c in sel),
        }
        for k, b in self.tb.items():
            b.configure(state="normal" if can[k] else "disabled")
        self.sel_info.configure(text=tr("{n} video seçili", n=len(sel)) if sel else tr("Satır seçip işlem yapın (Ctrl/Shift ile çoklu)"))

    def _child_action(self, key: str) -> None:
        a = self.app
        sel = self._selected_children()
        if key == "pause":
            for c in sel:
                a.pause_task(c)
        elif key == "resume":
            for c in sel:
                a.resume_task(c)
        elif key == "skip":
            for c in sel:
                a.cancel_task(c)
        elif key == "retry":
            for c in sel:
                a.retry_task(c)
        elif key == "front":
            a.move_to_front(self.task, sel)
        elif key == "play":
            for c in sel[:1]:
                a.play_task(c)
        a.refresh_task(self.task)

    def _tree_double(self, ev) -> None:
        iid = self.tree.identify_row(ev.y)
        if iid and int(iid) in self.app.tasks:
            self.app.play_task(self.app.tasks[int(iid)])

    def _tree_menu(self, ev) -> None:
        iid = self.tree.identify_row(ev.y)
        if not iid:
            return
        if iid not in self.tree.selection():
            self.tree.selection_set(iid)
        sel = self._selected_children()
        a = self.app
        m = self._new_menu()
        if any(c.status == "done" for c in sel):
            m.add_command(label=tr("Oynat"), command=lambda: a.play_task(sel[0]))
            m.add_command(label=tr("Klasörde göster"), command=lambda: a.reveal_task(sel[0]))
            m.add_separator()
        for key, label in (("pause", tr("Duraklat")), ("resume", tr("Devam et")), ("skip", tr("Atla")),
                           ("retry", tr("Tekrar dene")), ("front", tr("Öne al"))):
            if str(self.tb[key].cget("state")) == "normal":
                m.add_command(label=label, command=lambda k=key: self._child_action(k))
        m.add_separator()
        m.add_command(label=tr("Tarayıcıda aç"), command=lambda: webbrowser.open(sel[0].url))
        self._popup(m, ev)

    def _refresh_children(self) -> None:
        if self.tree is None:
            return
        try:
            for cid in self.task.children:
                c = self.app.tasks.get(cid)
                if c is None or not self.tree.exists(str(cid)):
                    continue
                state, bar, tag = child_status_text(c)
                size = fmt_size(sum(os.path.getsize(p) for p in c.files if os.path.exists(p))) if c.status == "done" \
                    else fmt_size(c.est_size, approx=True)
                vals = (c.entry_index, c.title, state, bar, size)
                if tuple(str(v) for v in self.tree.item(str(cid), "values")) != tuple(str(v) for v in vals):
                    self.tree.item(str(cid), values=vals, tags=(tag,) if tag else ())
            order = [str(cid) for cid in self.task.children if self.tree.exists(str(cid))]
            if list(self.tree.get_children()) != order:
                for i, iid in enumerate(order):
                    self.tree.move(iid, "", i)
            self._paint_toolbar()
        except tk.TclError:
            pass

    # ------------------------------------------------------------------ genel
    def _toggle(self) -> None:
        self.task.selected = bool(self.check.get())
        self.app.selection_changed()

    def _wrap(self, e=None):
        width = e.width if e else self.top.winfo_width()
        if width < 50 or abs(width - self._last_w) < 6:
            return
        self._last_w = width
        scale = ctk.ScalingTracker.get_widget_scaling(self)
        w = int(width / scale)
        badge = int(self.badge.winfo_reqwidth() / scale)
        self.title.configure(wraplength=max(w - badge - 16, 120))
        self.meta.configure(wraplength=max(w - 4, 120))

    def _new_menu(self) -> tk.Menu:
        return tk.Menu(self, tearoff=0, bg=pick(CARD), fg=pick(TEXT), activebackground=pick(ACCENT),
                       activeforeground="#FFFFFF", bd=0, relief="flat", font=(self.app.fonts.family, 10))

    @staticmethod
    def _popup(m: tk.Menu, event) -> None:
        try:
            m.tk_popup(event.x_root, event.y_root)
        finally:
            m.grab_release()

    def _menu(self, event) -> None:
        t, a = self.task, self.app
        m = self._new_menu()
        if t.status == "done" or (t.is_group and any(a.tasks[c].status == "done" for c in t.children if c in a.tasks)):
            m.add_command(label=tr("Oynat"), command=lambda: a.play_task(t))
            m.add_command(label=tr("Klasörde göster"), command=lambda: a.reveal_task(t))
            m.add_separator()
        if t.active or t.status == "queued":
            m.add_command(label=tr("Duraklat"), command=lambda: a.pause_task(t))
        if t.status == "paused" or (t.is_group and a.group_has(t, "paused")):
            m.add_command(label=tr("Devam et"), command=lambda: a.resume_task(t))
        m.add_command(label=tr("Tarayıcıda aç"), command=lambda: webbrowser.open(t.url))
        m.add_command(label=tr("Bağlantıyı kopyala"), command=lambda: (a.clipboard_clear(), a.clipboard_append(t.url)))
        m.add_separator()
        if t.finished:
            m.add_command(label=tr("Tekrar indir") if not t.is_group else tr("Hatalıları tekrar dene"), command=lambda: a.retry_task(t))
        else:
            m.add_command(label=tr("İptal et"), command=lambda: a.cancel_task(t))
        m.add_command(label=tr("Kuyruktan kaldır"), command=lambda: a.remove_task(t))
        self._popup(m, event)

    def _set_buttons(self, kind: str) -> None:
        if kind == self._btn_state:
            return
        self._btn_state = kind
        for w in self.btns.winfo_children():
            if w is not getattr(self, "toggle_btn", None):
                w.destroy()
            else:
                w.grid_forget()
        f, t, a = self.app.fonts, self.task, self.app
        rows = []
        if kind == "done":
            rows.append(ctk.CTkButton(self.btns, text=tr("▶  Oynat"), width=118, height=32, corner_radius=8, font=f.smallb,
                                      fg_color=ACCENT_SOFT, hover_color=CARD3, text_color=ACCENT,
                                      command=lambda: a.play_task(t)))
            rows.append(ghost(self.btns, tr("Klasörde göster"), lambda: a.reveal_task(t), f, width=118))
        elif kind == "failed":
            rows.append(ghost(self.btns, tr("Tekrar dene"), lambda: a.retry_task(t), f, width=118))
            rows.append(ghost(self.btns, tr("Kaldır"), lambda: a.remove_task(t), f, width=118))
        elif kind == "paused":
            rows.append(ctk.CTkButton(self.btns, text=tr("▶  Devam et"), width=118, height=32, corner_radius=8, font=f.smallb,
                                      fg_color=ACCENT_SOFT, hover_color=CARD3, text_color=ACCENT,
                                      command=lambda: a.resume_task(t)))
            rows.append(ghost(self.btns, tr("İptal"), lambda: a.cancel_task(t), f, width=118))
        else:
            rows.append(ghost(self.btns, tr("Duraklat"), lambda: a.pause_task(t), f, width=118))
            rows.append(ghost(self.btns, tr("İptal"), lambda: a.cancel_task(t), f, width=118))
        for i, b in enumerate(rows):
            b.grid(row=i, column=0, pady=3)
        if t.is_group:
            self.toggle_btn.grid(row=len(rows), column=0, pady=(3, 0))

    def set_thumb(self, img) -> None:
        if img is None:
            return
        self._img = ctk.CTkImage(light_image=img, dark_image=img, size=(128, 72))
        self.thumb.configure(image=self._img, text="", fg_color="transparent")

    def refresh(self) -> None:
        t, a = self.task, self.app
        if bool(self.check.get()) != t.selected:
            self.check.select() if t.selected else self.check.deselect()
        title = t.title or t.url
        if self.title.cget("text") != title:
            self.title.configure(text=title)
        label, color = STATUS_STYLE.get(t.status, ("", MUTED))
        self.badge.configure(text=f"  {label}  ", text_color=color)

        q = quality_label(t.quality, short=True)
        bits: list[str] = []
        if t.is_group:
            kids = [a.tasks[c] for c in t.children if c in a.tasks]
            cnt = lambda *st: sum(1 for c in kids if c.status in st)  # noqa: E731
            bits = [tr("Playlist · {n} video", n=len(kids)), tr("{n} tamamlandı", n=cnt("done"))]
            if cnt("downloading", "processing"):
                bits.append(tr("{n} iniyor", n=cnt("downloading", "processing")))
            if cnt("queued"):
                bits.append(tr("{n} sırada", n=cnt("queued")))
            if cnt("paused"):
                bits.append(tr("{n} duraklatıldı", n=cnt("paused")))
            if cnt("error"):
                bits.append(tr("{n} hatalı", n=cnt("error")))
            if cnt("cancelled"):
                bits.append(tr("{n} atlandı", n=cnt("cancelled")))
            speed = sum(c.speed or 0 for c in kids if c.status == "downloading")
            if speed:
                bits.append(f"{fmt_size(speed)}/s")
            bits.append(q)
        elif t.status == "queued":
            bits = [tr("Sırada"), q]
            if t.est_size:
                bits.append(fmt_size(t.est_size, approx=True))
        elif t.status == "downloading":
            bits.append(pct(t.progress))
            if t.speed:
                bits.append(f"{fmt_size(t.speed)}/s")
            if t.eta is not None:
                bits.append(tr("{t} kaldı", t=fmt_time(t.eta)))
            bits.append(q)
            if t.connections > 1:
                bits.append(tr("{n} paralel bağlantı", n=t.connections))
        elif t.status == "processing":
            bits = [t.stage or tr("İşleniyor…")]
        elif t.status == "paused":
            bits = [tr("Duraklatıldı · {p}", p=pct(t.progress)), tr("kaldığı yerden devam eder")]
        elif t.status == "done":
            size = sum(os.path.getsize(p) for p in t.files if os.path.exists(p))
            bits = [q, fmt_size(size)] + ([os.path.basename(t.files[-1])] if t.files else [])
        elif t.status == "error":
            bits = [t.error or tr("Bilinmeyen hata")]
        elif t.status == "cancelled":
            bits = [tr("İndirme iptal edildi")]
        if not t.is_group and t.status in ("queued", "downloading") and t.subtitles:
            bits.append(tr("Altyazılı"))
        text = "  ·  ".join(b for b in bits if b)
        if self.meta.cget("text") != text:
            self.meta.configure(text=text, text_color=RED if t.status == "error" else MUTED)

        if t.progress <= 0.004 and t.status not in ("done", "downloading"):
            self.bar.configure(progress_color=TRACK)
            self.bar.set(0)
        elif t.status == "done":
            self.bar.configure(progress_color=GREEN)
            self.bar.set(1)
        elif t.status in ("error", "cancelled"):
            self.bar.configure(progress_color=RED if t.status == "error" else MUTED)
            self.bar.set(t.progress)
        else:
            self.bar.configure(progress_color=YELLOW if t.status in ("processing", "paused") else ACCENT)
            self.bar.set(t.progress)

        if t.status == "done":
            kind = "done"
        elif t.status in ("error", "cancelled"):
            kind = "failed"
        elif t.status == "paused":
            kind = "paused"
        else:
            kind = "active"
        self._set_buttons(kind)

        if t.is_group:
            self.toggle_btn.configure(text=(tr("▴  Videoları gizle") if t.expanded else tr("▾  Videolar ({n})", n=len(t.children))))
            if t.expanded:
                if not self.panel.winfo_ismapped():
                    self.panel.grid(row=3, column=1, columnspan=3, sticky="ew", padx=(10, 12), pady=(0, 12))
                self._refresh_children()
            elif self.panel.winfo_ismapped():
                self.panel.grid_forget()


# =========================================================================== önizleme paneli
class Preview(ctk.CTkFrame):
    """Bağlantı yapıştırılınca açılır: başlık, mevcut kaliteler + boyutlar, playlist seçimi."""

    def __init__(self, master, app: "App") -> None:
        super().__init__(master, fg_color="transparent")
        self.app = app
        self.f = app.fonts
        self.grid_columnconfigure(0, weight=1)
        self.urls: list[str] = []
        self.mode_for: dict[str, bool] = {}          # url -> noplaylist
        self.cache: dict = {}                        # (url, noplaylist) -> Media | str(hata) | None(yükleniyor)
        self.quality: str | None = None
        self.subs = app.settings.subtitles
        self.token = 0
        self.tree: ttk.Treeview | None = None
        self._entry_dirty = False
        self._sem = threading.Semaphore(4)

    # ------------------------------------------------------------------ durum
    def key(self, url):
        return (url, self.mode_for.get(url, True))

    def items(self):
        return [(u, self.cache.get(self.key(u))) for u in self.urls]

    def set_urls(self, urls: list[str]) -> None:
        if urls == self.urls:
            return
        self.urls = urls
        self.token += 1
        for u in urls:
            if u not in self.mode_for:
                kind = link_kind(u)
                pref = self.app.settings.playlist_link
                self.mode_for[u] = kind == "mix" or (kind == "mixed" and pref != "playlist")
            self._ensure_probe(u)
        self.quality = None
        self.render()

    def clear(self) -> None:
        self.set_urls([])

    def _ensure_probe(self, url: str) -> None:
        k = self.key(url)
        if k in self.cache and not isinstance(self.cache[k], str):
            return
        self.cache[k] = None
        s, env = copy.deepcopy(self.app.settings), self.app.env

        def run():
            with self._sem:
                try:
                    res = probe(url, k[1], s, env)
                except Exception as exc:
                    res = clean_error(exc)
            self.app.call_soon(lambda: self._probed(k, res))

        threading.Thread(target=run, daemon=True).start()

    def _probed(self, k, res) -> None:
        self.cache[k] = res
        if k[0] in self.urls and self.key(k[0]) == k:
            if isinstance(res, Media) and res.kind == "playlist" and len(self.urls) == 1:
                self._start_entry_details(res)
            self.render()

    def _start_entry_details(self, m: Media) -> None:
        token = self.token
        pending = [e for e in m.entries if e.state == "pending" and e.url]
        if not pending:
            return
        q: queue.Queue = queue.Queue()
        for e in pending:
            q.put(e)
        s, env = copy.deepcopy(self.app.settings), self.app.env

        def worker():
            while self.token == token:
                try:
                    e = q.get_nowait()
                except queue.Empty:
                    return
                if e.state != "pending":
                    continue
                probe_entry(e, s, env)
                if e.state == "error":
                    e.selected = False
                self._entry_dirty = True

        for _ in range(min(4, len(pending))):
            threading.Thread(target=worker, daemon=True).start()

    def toggle_playlist_mode(self, url: str, noplaylist: bool) -> None:
        self.mode_for[url] = noplaylist
        self.token += 1
        self._ensure_probe(url)
        self.quality = None
        k = self.key(url)
        if isinstance(self.cache.get(k), Media) and self.cache[k].kind == "playlist":
            self._start_entry_details(self.cache[k])
        self.render()

    def tick(self) -> None:
        """Ana döngüden çağrılır; playlist boyutları geldikçe tabloyu günceller."""
        if self._entry_dirty:
            self._entry_dirty = False
            keys = [k for k, _, _ in self.options()]
            if getattr(self, "_chip_keys", None) is not None and keys != self._chip_keys:
                self._rerender_keep_scroll()
            else:
                self.refresh_numbers()

    def _rerender_keep_scroll(self) -> None:
        pos = self.tree.yview()[0] if self.tree is not None and self.tree.winfo_exists() else 0
        self.render()
        if self.tree is not None:
            self.tree.yview_moveto(pos)

    # ------------------------------------------------------------------ hesaplar
    def options(self) -> list[tuple[str, str, str]]:
        """[(anahtar, üst satır, alt satır)]"""
        items = [m for _, m in self.items() if isinstance(m, Media)]
        if not items:
            return []
        s = self.app.settings
        single_video = len(self.urls) == 1 and items[0].kind == "video"
        out = []
        if single_video and items[0].formats.tiers:
            fm = items[0].formats
            for t in fm.tiers:
                sub = fmt_size(fm.size_for(str(t)), approx=True) or TIER_NAMES.get(t, "")
                out.append((str(t), quality_label(str(t), fm.fps.get(t), short=True), sub))
        else:
            tiers = set()
            for m in items:
                if m.kind == "video":
                    tiers |= set(m.formats.tiers)
                else:
                    known = [e.formats.tiers for e in m.entries if e.formats]
                    if known:  # videoların gerçek kaliteleri geldikçe sadece onları göster
                        for k in known:
                            tiers |= set(k)
                    else:
                        tiers |= set(DEFAULT_CHOICES)
            out.append(("best", tr("En yüksek"), self._size_label("best")))
            for t in sorted((t for t in tiers if t >= 144), reverse=True):
                out.append((str(t), quality_label(str(t), short=True), self._size_label(str(t)) or TIER_NAMES.get(t, "")))
        out.append(("audio", tr("Ses · {fmt}", fmt=s.audio_format.upper()), self._size_label("audio") or tr("sadece ses")))
        return out

    def _size_label(self, q: str) -> str:
        total, partial = self.total_size(q)
        if not total:
            return ""
        return fmt_size(total, approx=True) + ("+" if partial else "")

    def total_size(self, q: str) -> tuple[int, bool]:
        total, partial = 0, False
        for _, m in self.items():
            if not isinstance(m, Media):
                continue
            if m.kind == "video":
                sz = m.formats.size_for(q)
                total += sz
                partial |= not sz
            else:
                for e in m.entries:
                    if not e.selected:
                        continue
                    if e.formats:
                        sz = e.formats.size_for(q)
                        total += sz
                        partial |= not sz
                    else:
                        partial = True
        return total, partial

    def default_quality(self) -> str | None:
        items = [m for _, m in self.items() if isinstance(m, Media)]
        opts = [k for k, _, _ in self.options()]
        if not items or not opts:
            return None
        tiers = [int(k) for k in opts if k.isdigit()]
        pref = self.app.settings.preferred(tiers)
        if pref is None:
            return None
        if pref == "best" and "best" not in opts:
            return str(max(tiers)) if tiers else opts[0]
        return pref if pref in opts else (str(max(tiers)) if tiers else opts[0])

    # ------------------------------------------------------------------ çizim
    def render(self) -> None:
        for w in self.winfo_children():
            w.destroy()
        self.tree = None
        self.chips = {}
        if not self.urls:
            self.grid_remove()
            self.app.after_preview_change()
            return
        self.grid()
        items = self.items()
        ready = [m for _, m in items if isinstance(m, Media)]
        loading = [u for u, m in items if m is None]
        errors = [(u, m) for u, m in items if isinstance(m, str)]

        if len(self.urls) == 1 and not ready:
            if loading:
                self._loading()
            else:
                self._error(errors[0][1])
            self.app.after_preview_change()
            return

        if self.quality is None or self.quality not in {k for k, _, _ in self.options()}:
            self.quality = self.default_quality()

        row = 0
        if len(self.urls) == 1:
            m = ready[0]
            self._header(m).grid(row=row, column=0, sticky="ew")
            row += 1
            self._chips().grid(row=row, column=0, sticky="ew", pady=(12, 0))
            row += 1
            if m.kind == "playlist":
                self._entry_table(m).grid(row=row, column=0, sticky="nsew", pady=(10, 0))
                row += 1
        else:
            self._multi_header(len(ready), len(loading), len(errors)).grid(row=row, column=0, sticky="ew")
            row += 1
            self._chips().grid(row=row, column=0, sticky="ew", pady=(10, 0))
            row += 1
            self._multi_table().grid(row=row, column=0, sticky="nsew", pady=(10, 0))
            row += 1
        self._actions().grid(row=row, column=0, sticky="ew", pady=(12, 0))
        self.app.after_preview_change()

    def _loading(self) -> None:
        box = ctk.CTkFrame(self, fg_color="transparent")
        box.grid(row=0, column=0, sticky="ew", pady=6)
        box.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(box, text=tr("Bağlantı inceleniyor… kaliteler ve dosya boyutları hesaplanıyor"),
                     font=self.f.small, text_color=MUTED, anchor="w").grid(row=0, column=0, sticky="ew")
        bar = ctk.CTkProgressBar(box, mode="indeterminate", height=4, fg_color=TRACK, progress_color=ACCENT)
        bar.grid(row=1, column=0, sticky="ew", pady=(8, 0))
        bar.start()

    def _error(self, msg: str) -> None:
        box = ctk.CTkFrame(self, fg_color="transparent")
        box.grid(row=0, column=0, sticky="ew", pady=6)
        box.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(box, text="⚠  " + msg, font=self.f.small, text_color=RED, anchor="w", justify="left",
                     wraplength=760).grid(row=0, column=0, sticky="ew")
        ghost(box, tr("Tekrar dene"), self._retry, self.f, width=100).grid(row=0, column=1, padx=(10, 0))

    def _retry(self) -> None:
        for u in self.urls:
            if isinstance(self.cache.get(self.key(u)), str):
                self._ensure_probe(u)
        self.render()

    def _header(self, m: Media) -> ctk.CTkFrame:
        f = self.f
        box = ctk.CTkFrame(self, fg_color="transparent")
        box.grid_columnconfigure(1, weight=1)
        if m.thumb is not None:
            self._thumb_img = ctk.CTkImage(light_image=m.thumb, dark_image=m.thumb, size=(176, 99))
            ctk.CTkLabel(box, image=self._thumb_img, text="").grid(row=0, column=0, rowspan=3, padx=(0, 16), sticky="nw")
        else:
            ctk.CTkLabel(box, text="▶", width=176, height=99, corner_radius=12, fg_color=CARD2, text_color=MUTED,
                         font=f.icon).grid(row=0, column=0, rowspan=3, padx=(0, 16), sticky="nw")
        ctk.CTkLabel(box, text=m.title, font=f.big, text_color=TEXT, anchor="w", justify="left",
                     wraplength=560).grid(row=0, column=1, sticky="ew")
        if m.kind == "playlist":
            meta = [tr("Playlist · {n} video", n=len(m.entries)), m.uploader, fmt_time(m.duration)]
        else:
            meta = [m.uploader, fmt_time(m.duration), m.formats.max_res]
        ctk.CTkLabel(box, text="  ·  ".join(x for x in meta if x), font=f.small, text_color=MUTED,
                     anchor="w").grid(row=1, column=1, sticky="ew", pady=(2, 0))

        url = self.urls[0]
        if link_kind(url) == "mixed":
            seg = ctk.CTkSegmentedButton(box, values=[tr("Sadece bu video"), tr("Tüm oynatma listesi")], font=f.small,
                                         selected_color=ACCENT, selected_hover_color=ACCENT_H,
                                         command=lambda v: self.toggle_playlist_mode(url, v == tr("Sadece bu video")))
            seg.set(tr("Sadece bu video") if self.mode_for.get(url, True) else tr("Tüm oynatma listesi"))
            seg.grid(row=2, column=1, sticky="w", pady=(8, 0))
        elif m.kind == "video":
            ctk.CTkLabel(box, text=self._subs_info(m), font=f.tiny, text_color=MUTED, anchor="w",
                         justify="left").grid(row=2, column=1, sticky="ew", pady=(6, 0))
        return box

    def _subs_info(self, m: Media) -> str:
        want = [x.strip() for x in self.app.settings.sub_langs.split(",") if x.strip()]
        if not m.subs and not m.auto_subs:
            return tr("Altyazı yok")
        parts = []
        for lang in want:
            if lang == "all":
                parts.append(tr("{n} dil", n=len(m.subs)))
            elif lang in m.subs:
                parts.append(f"{lang} ✓")
            elif lang in m.auto_subs or any(a.startswith(lang + "-") for a in m.auto_subs):
                parts.append(tr("{lang} (otomatik)", lang=lang))
            else:
                parts.append(f"{lang} ✗")
        extra = tr("  ·  toplam {n} altyazı", n=len(m.subs)) if m.subs else ""
        return tr("Altyazı: ") + ", ".join(parts) + extra

    def _multi_header(self, ready, loading, errors) -> ctk.CTkFrame:
        box = ctk.CTkFrame(self, fg_color="transparent")
        bits = [tr("{n} bağlantı", n=len(self.urls))]
        if loading:
            bits.append(tr("{n} inceleniyor…", n=loading))
        if errors:
            bits.append(tr("{n} hatalı", n=errors))
        ctk.CTkLabel(box, text="  ·  ".join(bits), font=self.f.h, text_color=TEXT, anchor="w").pack(side="left")
        return box

    def _chips(self) -> ctk.CTkFrame:
        f = self.f
        box = ctk.CTkFrame(self, fg_color="transparent")
        ctk.CTkLabel(box, text=tr("Kalite"), font=f.smallb, text_color=MUTED, anchor="w").grid(row=0, column=0, sticky="nw", pady=(10, 0), padx=(0, 12))
        wrap = ctk.CTkFrame(box, fg_color="transparent")
        wrap.grid(row=0, column=1, sticky="w")
        self.chips = {}
        per_row = 10
        opts = self.options()
        self._chip_keys = [k for k, _, _ in opts]
        for i, (key, top, sub) in enumerate(opts):
            b = ctk.CTkButton(wrap, text=f"{top}\n{sub}" if sub else top, width=88, height=46, corner_radius=10,
                              font=f.small, border_width=1, command=lambda k=key: self.select(k))
            b.grid(row=i // per_row, column=i % per_row, padx=(0, 6), pady=3)
            self.chips[key] = b
        self._paint_chips()
        if self.quality is None:
            ctk.CTkLabel(box, text=tr("İndirmek için bir kalite seçin"), font=f.tiny, text_color=YELLOW,
                         anchor="w").grid(row=1, column=1, sticky="w")
        return box

    def _paint_chips(self) -> None:
        for key, b in self.chips.items():
            sel = key == self.quality
            b.configure(fg_color=ACCENT if sel else CARD2, hover_color=ACCENT_H if sel else CARD3,
                        text_color="#FFFFFF" if sel else TEXT, border_color=ACCENT if sel else BORDER)

    def select(self, key: str) -> None:
        was_none = self.quality is None
        self.quality = key
        if was_none:
            self.render()
        else:
            self._paint_chips()
            self.refresh_numbers()

    # --- tablolar -----------------------------------------------------------
    def _make_tree(self, parent, columns, widths, height=7) -> ttk.Treeview:
        frame, tree = make_tree(self, parent, self.f, columns, widths, height=height)
        frame.grid(row=1, column=0, sticky="nsew")
        self.tree = tree
        return tree

    def _entry_table(self, m: Media) -> ctk.CTkFrame:
        f = self.f
        box = ctk.CTkFrame(self, fg_color="transparent")
        box.grid_columnconfigure(0, weight=1)
        bar = ctk.CTkFrame(box, fg_color="transparent")
        bar.grid(row=0, column=0, sticky="ew", pady=(0, 6))
        ghost(bar, tr("Tümünü seç"), lambda: self._select_all(m, True), f, height=28).pack(side="left")
        ghost(bar, tr("Hiçbiri"), lambda: self._select_all(m, False), f, height=28).pack(side="left", padx=6)
        ghost(bar, tr("Tersine çevir"), lambda: self._invert(m), f, height=28).pack(side="left")
        self.sel_label = ctk.CTkLabel(bar, text="", font=f.small, text_color=MUTED)
        self.sel_label.pack(side="right")
        tree = self._make_tree(box, [("sel", "✓"), ("idx", "#"), ("title", tr("Başlık")), ("dur", tr("Süre")), ("size", tr("Boyut"))],
                               [(36, False, "center"), (44, False, "center"), (420, True, "w"),
                                (70, False, "e"), (100, False, "e")])
        for e in m.entries:
            tree.insert("", "end", iid=str(e.index), values=self._entry_values(e))
        tree.bind("<Button-1>", lambda ev: self._tree_click(ev, m))
        tree.bind("<space>", lambda ev: self._tree_space(m))
        self._entries_media = m
        self.refresh_numbers()
        return box

    def _entry_values(self, e: Entry):
        q = self.quality or "best"
        if e.state == "error":
            size = tr("kullanılamıyor")
        elif e.formats:
            size = fmt_size(e.formats.size_for(q), approx=True) or "?"
        else:
            size = "…"
        tag = "err" if e.state == "error" else ("" if e.selected else "off")
        return (("☑" if e.selected else "☐"), e.index, e.title, fmt_time(e.duration), size), tag

    def _tree_click(self, ev, m: Media):
        if self.tree is None or self.tree.identify_region(ev.x, ev.y) == "heading":
            return
        iid = self.tree.identify_row(ev.y)
        if not iid:
            return
        e = next((x for x in m.entries if str(x.index) == iid), None)
        if e and e.state != "error":
            e.selected = not e.selected
            self.refresh_numbers()

    def _tree_space(self, m: Media):
        if self.tree is None:
            return
        for iid in self.tree.selection():
            e = next((x for x in m.entries if str(x.index) == iid), None)
            if e and e.state != "error":
                e.selected = not e.selected
        self.refresh_numbers()

    def _select_all(self, m: Media, value: bool) -> None:
        for e in m.entries:
            e.selected = value and e.state != "error"
        self.refresh_numbers()

    def _invert(self, m: Media) -> None:
        for e in m.entries:
            if e.state != "error":
                e.selected = not e.selected
        self.refresh_numbers()

    def _multi_table(self) -> ctk.CTkFrame:
        box = ctk.CTkFrame(self, fg_color="transparent")
        box.grid_columnconfigure(0, weight=1)
        tree = self._make_tree(box, [("sel", "✓"), ("title", tr("Başlık")), ("type", tr("Tür")), ("dur", tr("Süre")), ("size", tr("Boyut"))],
                               [(36, False, "center"), (420, True, "w"), (130, False, "w"),
                                (70, False, "e"), (100, False, "e")], height=min(max(len(self.urls), 3), 7))
        self.multi_sel = getattr(self, "multi_sel", {})
        for i, u in enumerate(self.urls):
            self.multi_sel.setdefault(u, True)
            tree.insert("", "end", iid=str(i), values=())
        tree.bind("<Button-1>", self._multi_click)
        self.refresh_numbers()
        return box

    def _multi_values(self, url: str):
        m = self.cache.get(self.key(url))
        on = self.multi_sel.get(url, True)
        q = self.quality or "best"
        if m is None:
            return ("…", url, tr("İnceleniyor…"), "", ""), "off"
        if isinstance(m, str):
            return ("✗", url, tr("Hata"), "", m[:40]), "err"
        if m.kind == "playlist":
            kind, size = tr("Playlist · {n}", n=len(m.entries)), "—"
        else:
            kind, size = tr("Video"), fmt_size(m.formats.size_for(q), approx=True) or "?"
        return ("☑" if on else "☐", m.title, kind, fmt_time(m.duration), size), "" if on else "off"

    def _multi_click(self, ev):
        if self.tree is None or self.tree.identify_region(ev.x, ev.y) == "heading":
            return
        iid = self.tree.identify_row(ev.y)
        if iid:
            u = self.urls[int(iid)]
            if isinstance(self.cache.get(self.key(u)), Media):
                self.multi_sel[u] = not self.multi_sel.get(u, True)
                self.refresh_numbers()

    def refresh_numbers(self) -> None:
        """Tabloyu, çip boyutlarını ve ekle düğmesini yeniden hesaplar (tam yeniden çizim olmadan)."""
        try:
            if self.tree is not None and self.tree.winfo_exists():
                if len(self.urls) == 1:
                    m = getattr(self, "_entries_media", None)
                    if m is not None:
                        for e in m.entries:
                            vals, tag = self._entry_values(e)
                            self.tree.item(str(e.index), values=vals, tags=(tag,) if tag else ())
                        sel = sum(1 for e in m.entries if e.selected)
                        done = sum(1 for e in m.entries if e.state != "pending")
                        calc = "" if done == len(m.entries) else tr("  ·  boyutlar hesaplanıyor {done}/{total}", done=done, total=len(m.entries))
                        self.sel_label.configure(text=tr("{sel}/{total} video seçili{calc}", sel=sel, total=len(m.entries), calc=calc))
                else:
                    for i, u in enumerate(self.urls):
                        vals, tag = self._multi_values(u)
                        self.tree.item(str(i), values=vals, tags=(tag,) if tag else ())
            for key, b in getattr(self, "chips", {}).items():
                if not b.winfo_exists():
                    continue
                opt = next((o for o in self.options() if o[0] == key), None)
                if opt:
                    text = f"{opt[1]}\n{opt[2]}" if opt[2] else opt[1]
                    if b.cget("text") != text:
                        b.configure(text=text)
            self._paint_add()
        except tk.TclError:
            pass

    # --- eylemler -----------------------------------------------------------
    def _actions(self) -> ctk.CTkFrame:
        f = self.f
        box = ctk.CTkFrame(self, fg_color="transparent")
        box.grid_columnconfigure(1, weight=1)
        self.sub_sw = ctk.CTkSwitch(box, text=tr("Altyazıları da indir"), font=f.small, text_color=TEXT,
                                    progress_color=ACCENT, command=lambda: setattr(self, "subs", bool(self.sub_sw.get())))
        if self.subs:
            self.sub_sw.select()
        self.sub_sw.grid(row=0, column=0, sticky="w")
        ghost(box, tr("Vazgeç"), self.app.clear_input, f, width=90, height=38).grid(row=0, column=2, padx=(0, 8))
        self.add_btn = primary(box, tr("Kuyruğa ekle"), self.app.add_from_preview, f, width=260)
        self.add_btn.grid(row=0, column=3)
        self._paint_add()
        return box

    def _paint_add(self) -> None:
        b = getattr(self, "add_btn", None)
        if b is None or not b.winfo_exists():
            return
        jobs = self.collect(dry=True)
        if self.quality is None:
            b.configure(text=tr("Önce kalite seçin"), state="disabled")
        elif not jobs:
            b.configure(text=tr("Seçili video yok"), state="disabled")
        else:
            total, partial = self.total_size(self.quality)
            n = sum(j["count"] for j in jobs)
            size = f"  ·  {fmt_size(total, approx=True)}{'+' if partial else ''}" if total else ""
            text = tr("{n} videoyu kuyruğa ekle{size}", n=n, size=size) if n > 1 else tr("Videoyu kuyruğa ekle{size}", size=size)
            b.configure(text=text, state="normal")

    def collect(self, dry: bool = False) -> list[dict]:
        """Kuyruğa eklenecek işleri döndürür."""
        if self.quality is None:
            return []
        jobs = []
        for u, m in self.items():
            if not isinstance(m, Media):
                continue
            if len(self.urls) > 1 and not getattr(self, "multi_sel", {}).get(u, True):
                continue
            if m.kind == "video":
                jobs.append(dict(url=u, noplaylist=True, is_playlist=False, items=None, count=1, title=m.title,
                                 thumb=m.thumb, size=m.formats.size_for(self.quality)))
            else:
                sel = [e for e in m.entries if e.selected]
                if not sel:
                    continue
                usable = [e for e in m.entries if e.state != "error"]
                items = None if len(sel) == len(usable) and len(usable) == len(m.entries) else ",".join(str(e.index) for e in sel)
                size = sum(e.formats.size_for(self.quality) for e in sel if e.formats)
                jobs.append(dict(url=u, noplaylist=False, is_playlist=True, items=items, count=len(sel),
                                 title=m.title, thumb=m.thumb, size=size, entries=sel))
        return jobs


# =========================================================================== ayarlar sayfası
class SettingsPage(ctk.CTkScrollableFrame):
    def __init__(self, master, app: "App") -> None:
        super().__init__(master, fg_color="transparent")
        self.app = app
        self.f = app.fonts
        self.grid_columnconfigure(0, weight=1)
        self._row_i = 0
        self.build()

    @property
    def s(self) -> Settings:
        return self.app.settings

    def changed(self, **kw) -> None:
        for k, v in kw.items():
            setattr(self.s, k, v)
        self.app.settings_changed(kw)

    # ------------------------------------------------------------------ yapı taşları
    def section(self, title: str, hint: str = "") -> ctk.CTkFrame:
        card = ctk.CTkFrame(self, fg_color=CARD, corner_radius=14, border_width=1, border_color=BORDER)
        card.grid(row=self._row_i, column=0, sticky="ew", padx=8, pady=7)
        self._row_i += 1
        ctk.CTkLabel(card, text=title, font=self.f.h, text_color=TEXT, anchor="w").pack(fill="x", padx=18, pady=(14, 0))
        if hint:
            ctk.CTkLabel(card, text=hint, font=self.f.tiny, text_color=MUTED, anchor="w", justify="left",
                         wraplength=760).pack(fill="x", padx=18)
        inner = ctk.CTkFrame(card, fg_color="transparent")
        inner.pack(fill="x", padx=18, pady=(8, 14))
        return inner

    def row(self, parent, label: str, hint: str = "") -> ctk.CTkFrame:
        r = ctk.CTkFrame(parent, fg_color="transparent")
        r.pack(fill="x", pady=5)
        left = ctk.CTkFrame(r, fg_color="transparent")
        left.pack(side="left", fill="x", expand=True)
        ctk.CTkLabel(left, text=label, font=self.f.body, text_color=TEXT, anchor="w").pack(fill="x")
        if hint:
            ctk.CTkLabel(left, text=hint, font=self.f.tiny, text_color=MUTED, anchor="w").pack(fill="x")
        return r

    def seg(self, row, values, current, on_change) -> ctk.CTkSegmentedButton:
        sb = ctk.CTkSegmentedButton(row, values=values, font=self.f.small, selected_color=ACCENT,
                                    selected_hover_color=ACCENT_H, command=on_change)
        sb.set(current)
        sb.pack(side="right")
        return sb

    def switch(self, parent, text, value, key, hint="") -> ctk.CTkSwitch:
        r = self.row(parent, text, hint)
        sw = ctk.CTkSwitch(r, text="", width=46, progress_color=ACCENT)
        sw.configure(command=lambda: self.changed(**{key: bool(sw.get())}))
        if value:
            sw.select()
        sw.pack(side="right")
        return sw

    # ------------------------------------------------------------------ içerik
    def build(self) -> None:
        f, s = self.f, self.s

        sec = self.section(tr("Çözünürlük"), tr("Bağlantı yapıştırıldığında hangi kalitenin seçili geleceği. "
                                              "Video o kalitede yoksa mevcut olan en yakın alt kalite seçilir."))
        self.mode = ctk.StringVar(value=s.quality_mode)
        for val, text in (("ask", tr("Her indirmede sor (hiçbiri seçili gelmesin)")),
                          ("best", tr("Her zaman en yüksek çözünürlük")),
                          ("default", tr("Varsayılan çözünürlük"))):
            ctk.CTkRadioButton(sec, text=text, variable=self.mode, value=val, font=f.body, text_color=TEXT,
                               fg_color=ACCENT, hover_color=ACCENT_H, radiobutton_width=18, radiobutton_height=18,
                               command=self._mode).pack(anchor="w", pady=4)
        r = self.row(sec, tr("Varsayılan çözünürlük"))
        self.def_q = self.seg(r, [f"{q}p" for q in DEFAULT_CHOICES], f"{s.default_quality}p",
                              lambda v: self.changed(default_quality=v.rstrip("p")))
        self._mode(save=False)

        sec = self.section(tr("İndirme"))
        r = ctk.CTkFrame(sec, fg_color="transparent")
        r.pack(fill="x", pady=5)
        ctk.CTkLabel(r, text=tr("Klasör"), font=f.body, text_color=TEXT).pack(side="left", padx=(0, 12))
        self.dir = ctk.CTkEntry(r, height=34, font=f.small, fg_color=CARD2, border_color=BORDER, text_color=TEXT)
        self.dir.insert(0, s.download_dir)
        self.dir.pack(side="left", fill="x", expand=True)
        self.dir.bind("<Return>", lambda e: self._dir_commit())
        self.dir.bind("<FocusOut>", lambda e: self._dir_commit())
        ghost(r, tr("Değiştir…"), self._browse, f, width=90, height=34).pack(side="left", padx=(8, 0))
        r = self.row(sec, tr("Video biçimi"), tr("mp4 her yerde oynar; mkv tüm kodekleri olduğu gibi saklar"))
        self.seg(r, ["mp4", "mkv"], s.container, lambda v: self.changed(container=v))
        r = self.row(sec, tr("Ses biçimi"), tr("“Ses” kalitesi seçildiğinde"))
        self.seg(r, ["mp3", "m4a", "opus"], s.audio_format, lambda v: self.changed(audio_format=v))
        self.switch(sec, tr("Parçalı indirme"), s.parallel, "parallel",
                    tr("Dosyayı parçalara bölüp aynı anda birden fazla bağlantıyla indirir, sonra birleştirir"))
        r = self.row(sec, tr("Bağlantı sayısı"), tr("Parça başına eşzamanlı bağlantı"))
        self.seg(r, ["4", "8", "16"], str(s.connections), lambda v: self.changed(connections=int(v)))
        r = self.row(sec, tr("Aynı anda indirilecek video"))
        self.seg(r, ["1", "2", "3", "4"], str(s.concurrent), lambda v: self.changed(concurrent=int(v)))
        self.switch(sec, tr("Playlist videolarını numaralandır"), s.playlist_numbering, "playlist_numbering",
                    tr("001 - Başlık.mp4 (playlist kendi adıyla bir klasöre iner)"))
        r = self.row(sec, tr("Hem video hem liste içeren bağlantı"), tr("watch?v=…&list=… biçimindeki bağlantılar"))
        pl = {tr("Sor"): "ask", tr("Sadece video"): "video", tr("Tüm liste"): "playlist"}
        self.seg(r, list(pl), {v: k for k, v in pl.items()}[s.playlist_link], lambda v: self.changed(playlist_link=pl[v]))

        sec = self.section(tr("Altyazı"), tr("Dil kodlarını virgülle ayırın: tr,en,de — tüm diller için: all"))
        self.switch(sec, tr("Altyazıları varsayılan olarak indir"), s.subtitles, "subtitles")
        r = self.row(sec, tr("Diller"))
        self.langs = ctk.CTkEntry(r, width=200, height=32, font=f.small, fg_color=CARD2, border_color=BORDER, text_color=TEXT)
        self.langs.insert(0, s.sub_langs)
        self.langs.pack(side="right")
        self.langs.bind("<Return>", lambda e: self._langs_commit())
        self.langs.bind("<FocusOut>", lambda e: self._langs_commit())
        self.switch(sec, tr("Otomatik oluşturulan altyazıları da kullan"), s.auto_subs, "auto_subs")
        self.switch(sec, tr("Altyazıyı videoya göm"), s.embed_subs, "embed_subs", tr("Kapalıysa video yanında ayrı .srt dosyası olur"))

        sec = self.section(tr("Pencere ve görünüm"))
        r = self.row(sec, "Dil  ·  Language" if LANG == "tr" else "Language  ·  Dil", tr("Değişiklik yeniden başlatınca uygulanır"))
        lg = {tr("Otomatik"): "auto", **{name: code for code, name in LANGUAGES.items()}}
        self.seg(r, list(lg), {v: k for k, v in lg.items()}.get(s.language, tr("Otomatik")),
                 lambda v: self._language(lg[v]))
        r = self.row(sec, tr("Tema"))
        th = {tr("Koyu"): "dark", tr("Açık"): "light", tr("Sistem"): "system"}
        self.seg(r, list(th), {v: k for k, v in th.items()}[s.theme], lambda v: self.changed(theme=th[v]))
        tray_note = "" if not IS_MAC else tr("macOS'ta desteklenmez")
        r = self.row(sec, tr("Kapat (✕) düğmesi"), tray_note)
        ca = {tr("Uygulamadan çık"): "quit", tr("Tepsiye küçült"): "tray"}
        sb = self.seg(r, list(ca), {v: k for k, v in ca.items()}[s.close_action], lambda v: self.changed(close_action=ca[v]))
        if IS_MAC:
            sb.configure(state="disabled")
        sw = self.switch(sec, tr("Simge durumuna küçültünce sistem tepsisine gönder"), s.minimize_to_tray, "minimize_to_tray",
                         tr("İndirmeler arka planda sürer; tepsideki mandalinaya tıklayınca geri gelir"))
        if IS_MAC:
            sw.configure(state="disabled")
        self.switch(sec, tr("İndirme bitince bildirim göster"), s.notify, "notify")

        sec = self.section(tr("Kısayollar"), tr("Masaüstüne ve Başlat menüsüne Satsuma kısayolu") if IS_WIN
                           else tr("Masaüstüne ve uygulamalar menüsüne Satsuma kısayolu"))
        r = ctk.CTkFrame(sec, fg_color="transparent")
        r.pack(fill="x", pady=4)
        self.sc_label = ctk.CTkLabel(r, text="", font=f.small, text_color=MUTED, anchor="w")
        self.sc_label.pack(side="left")
        ghost(r, tr("Kısayolları kaldır"), self._sc_remove, f, height=34).pack(side="right")
        primary(r, tr("Kısayol oluştur"), self._sc_create, f, height=34).pack(side="right", padx=8)
        self._sc_status()

        sec = self.section(tr("Gelişmiş"), tr("Yaş kısıtlı videolar veya “bot olmadığınızı doğrulayın” hatası için "
                                            "tarayıcıdaki YouTube oturumunu kullanabilirsiniz"))
        r = self.row(sec, tr("Çerezleri şu tarayıcıdan al"))
        cb = ctk.CTkOptionMenu(r, values=["none", "chrome", "firefox", "edge", "brave", "opera", "vivaldi", "safari"],
                               width=140, font=f.small, fg_color=CARD2, button_color=CARD3, button_hover_color=BORDER,
                               text_color=TEXT, dropdown_font=f.small, command=lambda v: self.changed(cookies_browser=v))
        cb.set(s.cookies_browser)
        cb.pack(side="right")
        r = self.row(sec, tr("yt-dlp motorunu güncelle"), tr("YouTube değişiklik yaptığında indirmeler bozulursa"))
        self.upd = ghost(r, tr("Güncelle"), self._update, f, width=110, height=34)
        self.upd.pack(side="right")
        if FROZEN:
            self.upd.configure(state="disabled", text=tr("Kurulumla gelir"))
        r = self.row(sec, tr("Günlük dosyasını aç"), tr("Sorun olursa bu dosyayı paylaşın") + f"  ·  {LOG_FILE}")
        ghost(r, tr("Günlük dosyasını aç"), self._open_log, f, height=34).pack(side="right")

        sec = self.section(tr("Hakkında"))
        r = ctk.CTkFrame(sec, fg_color="transparent")
        r.pack(fill="x")
        self._logo = ctk.CTkImage(light_image=make_logo(128), dark_image=make_logo(128), size=(64, 64))
        ctk.CTkLabel(r, image=self._logo, text="").pack(side="left", padx=(0, 16), anchor="n")
        info = ctk.CTkFrame(r, fg_color="transparent")
        info.pack(side="left", fill="x", expand=True)
        ctk.CTkLabel(info, text=f"{APP_FULL_NAME}  v{__version__}", font=f.h, text_color=TEXT, anchor="w").pack(fill="x")
        author = ctk.CTkFrame(info, fg_color="transparent")
        author.pack(fill="x", pady=(2, 0))
        ctk.CTkLabel(author, text=tr("Geliştirici: {author}  ·  ", author=AUTHOR), font=f.small, text_color=MUTED).pack(side="left")
        link = ctk.CTkLabel(author, text=REPO_URL.replace("https://", ""), font=f.smallb, text_color=ACCENT, cursor="hand2")
        link.pack(side="left")
        link.bind("<Button-1>", lambda e: webbrowser.open(REPO_URL))
        env = self.app.env
        lines = [
            f"yt-dlp {yt_dlp.version.__version__}   ·   "
            f"FFmpeg {'✓' if env.ffmpeg else '✗'}   ·   "
            "JavaScript: " + (', '.join(env.js_runtimes) if env.js_runtimes else tr('✗ (Deno önerilir)')),
            tr("Ayarlar: {path}", path=CONFIG_DIR),
        ]
        ctk.CTkLabel(info, text="\n".join(lines), font=f.tiny, text_color=MUTED, anchor="w", justify="left").pack(fill="x", pady=(6, 0))
        self.upd_status = ctk.CTkLabel(info, text="", font=f.small, text_color=MUTED, anchor="w")
        self.upd_status.pack(fill="x", pady=(6, 0))

        row = ctk.CTkFrame(sec, fg_color="transparent")
        row.pack(fill="x", pady=(12, 0))
        primary(row, tr("GitHub'da aç"), lambda: webbrowser.open(REPO_URL), f, height=34).pack(side="left")
        self.chk_btn = ghost(row, tr("Güncellemeleri denetle"), self._check_updates, f, height=34)
        self.chk_btn.pack(side="left", padx=8)
        ghost(row, tr("Sorun bildir"), lambda: webbrowser.open(ISSUES_URL), f, height=34).pack(side="left")
        ghost(row, tr("Sürüm notları"), self._changelog, f, height=34).pack(side="left", padx=8)
        ghost(row, tr("Varsayılanlara dön"), self._reset, f, height=34).pack(side="right")
        self.switch(sec, tr("Açılışta güncellemeleri denetle"), self.s.check_updates, "check_updates",
                    tr("Günde en fazla bir kez GitHub'daki son sürüme bakar"))

    def _check_updates(self) -> None:
        self.chk_btn.configure(state="disabled", text=tr("Denetleniyor…"))
        self.app.check_updates(manual=True, done=self._check_done)

    def _check_done(self, result, error) -> None:
        try:
            self.chk_btn.configure(state="normal", text=tr("Güncellemeleri denetle"))
            if error:
                self.upd_status.configure(text=tr("Denetlenemedi: internet bağlantısını kontrol edin"), text_color=RED)
            elif result:
                self.upd_status.configure(text=tr("Yeni sürüm var: v{v} — üstteki bildirimden indirebilirsiniz", v=result["version"]),
                                          text_color=ACCENT)
            else:
                self.upd_status.configure(text=tr("✓ En güncel sürümü kullanıyorsunuz (v{v})", v=__version__), text_color=GREEN)
        except tk.TclError:
            pass

    # ------------------------------------------------------------------ olaylar
    def _language(self, code: str) -> None:
        self.changed(language=code)
        new = code if code != "auto" else detect_language_for_auto()
        if new != LANG and messagebox.askyesno(APP_NAME, tr("Dil değişikliği için Satsuma yeniden başlatılsın mı?")
                                               + ("\n\nRestart Satsuma to switch the language?" if LANG == "tr" else ""),
                                               parent=self.app):
            self.app.restart_app()

    def _mode(self, save=True) -> None:
        self.def_q.configure(state="normal" if self.mode.get() == "default" else "disabled")
        if save:
            self.changed(quality_mode=self.mode.get())

    def _browse(self) -> None:
        d = filedialog.askdirectory(parent=self.app, initialdir=self.dir.get() or str(Path.home()))
        if d:
            self.dir.delete(0, "end")
            self.dir.insert(0, d)
            self._dir_commit()

    def _dir_commit(self) -> None:
        v = self.dir.get().strip()
        if v and v != self.s.download_dir:
            self.changed(download_dir=v)

    def _langs_commit(self) -> None:
        v = self.langs.get().strip() or "tr,en"
        if v != self.s.sub_langs:
            self.changed(sub_langs=v)

    def _sc_status(self) -> None:
        self.sc_label.configure(text=tr("✓ Kısayollar mevcut") if shortcuts.installed() else tr("Henüz kısayol yok"))

    def _sc_create(self) -> None:
        try:
            made = shortcuts.install()
            self.app.toast(tr("Kısayol oluşturuldu") if made else tr("Kısayol oluşturulamadı"))
        except Exception as exc:
            messagebox.showerror(APP_NAME, tr("Kısayol oluşturulamadı:\n{err}", err=exc), parent=self.app)
        self._sc_status()

    def _sc_remove(self) -> None:
        shortcuts.uninstall()
        self.app.toast(tr("Kısayollar kaldırıldı"))
        self._sc_status()

    def _update(self) -> None:
        self.upd.configure(state="disabled", text=tr("Güncelleniyor…"))

        def run():
            try:
                flags = 0x08000000 if IS_WIN else 0
                r = subprocess.run([sys.executable, "-m", "pip", "install", "-U", "yt-dlp[default]"],
                                   capture_output=True, text=True, timeout=300, creationflags=flags)
                ok = r.returncode == 0
                msg = tr("yt-dlp güncellendi. Değişikliğin geçerli olması için Satsuma'yı yeniden başlatın.") if ok \
                    else (r.stderr or r.stdout)[-400:]
            except Exception as exc:
                ok, msg = False, str(exc)
            self.app.call_soon(lambda: self._update_done(ok, msg))

        threading.Thread(target=run, daemon=True).start()

    def _update_done(self, ok: bool, msg: str) -> None:
        try:
            self.upd.configure(state="normal", text=tr("Güncelle"))
        except tk.TclError:
            pass
        (messagebox.showinfo if ok else messagebox.showerror)(APP_NAME, msg, parent=self.app)

    def _open_log(self) -> None:
        if not LOG_FILE.exists():
            log_event("Günlük oluşturuldu")
        open_path(str(LOG_FILE))

    def _changelog(self) -> None:
        webbrowser.open(RELEASES_URL)

    def _reset(self) -> None:
        if not messagebox.askyesno(APP_NAME, tr("Tüm ayarlar varsayılana dönsün mü?"), parent=self.app):
            return
        self.app.reset_settings()


# =========================================================================== ana pencere
class App(ctk.CTk):
    def __init__(self) -> None:
        winshell.set_process_app_id(APP_ID)  # pencere oluşmadan önce: görev çubuğu kimliği
        self.settings = Settings.load()
        ctk.set_appearance_mode(self.settings.theme)
        try:
            super().__init__(className="Satsuma")
        except TypeError:
            super().__init__()
        self.env = Env()
        self.fonts = Fonts()
        self.tasks: dict[int, Task] = {}
        self.cards: dict[int, TaskCard] = {}
        self.order: list[int] = []
        self._next_id = 1
        self.events: queue.Queue = queue.Queue()
        self.calls: queue.Queue = queue.Queue()
        self.tray: Tray | None = None
        self.hidden = False
        self._closing = False
        self._last_text = ""
        self._text_changed_at = 0.0
        self._toast_job = None

        self.title(APP_FULL_NAME)
        self.geometry("1120x820")
        self.minsize(880, 640)
        self.configure(fg_color=BG)
        self._set_icon()

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)
        self._build_header()
        self._build_banner()
        self.body = ctk.CTkFrame(self, fg_color="transparent")
        self.body.grid(row=2, column=0, sticky="nsew")
        self.body.grid_columnconfigure(0, weight=1)
        self.body.grid_rowconfigure(0, weight=1)
        self.main_page = ctk.CTkFrame(self.body, fg_color="transparent")
        self.main_page.grid(row=0, column=0, sticky="nsew")
        self.main_page.grid_columnconfigure(0, weight=1)
        self.main_page.grid_rowconfigure(2, weight=1)
        self.settings_page: SettingsPage | None = None
        self._build_input()
        self._build_queue()
        self._build_footer()
        self._build_toast()

        self.protocol("WM_DELETE_WINDOW", self.on_close)
        self.bind("<Unmap>", self._on_unmap)
        self.after(120, self._poll)
        self.after(4000, self.check_updates)
        if IS_WIN:
            self.after(250, self._apply_taskbar_identity)
            threading.Thread(target=shortcuts.fix_app_ids, daemon=True).start()

    # ------------------------------------------------------------------ simge
    def _set_icon(self) -> None:
        try:
            self._icons = [ImageTk.PhotoImage(make_logo(s)) for s in (256, 64, 32, 16)]
            self.iconphoto(True, *self._icons)
        except Exception:
            pass
        if IS_WIN:
            try:
                ico = save_assets(ASSETS_DIR)["ico"]
                self.iconbitmap(default=str(ico))
            except Exception:
                pass

    def _apply_taskbar_identity(self) -> None:
        """Görev çubuğuna sabitlenince pythonw.exe değil Satsuma (mandalina) sabitlensin."""
        try:
            exe, args, _ = shortcuts.launcher()
            cmd = " ".join(f'"{x}"' for x in [exe, *args])
            if exe.lower().endswith("satsuma.exe"):
                icon = f"{exe},0"
            else:
                icon = f"{save_assets(ASSETS_DIR)['ico']},0"
            winshell.set_window_identity(winshell.toplevel_hwnd(self), APP_ID, cmd, icon, APP_NAME)
        except Exception:
            pass

    # ------------------------------------------------------------------ yapı
    def _build_header(self) -> None:
        f = self.fonts
        head = ctk.CTkFrame(self, fg_color="transparent")
        head.grid(row=0, column=0, sticky="ew", padx=26, pady=(18, 10))
        head.grid_columnconfigure(1, weight=1)
        self._logo_img = ctk.CTkImage(light_image=make_logo(128), dark_image=make_logo(128), size=(46, 46))
        ctk.CTkLabel(head, image=self._logo_img, text="").grid(row=0, column=0, rowspan=2, padx=(0, 12))
        ctk.CTkLabel(head, text=APP_NAME, font=f.title, text_color=TEXT, anchor="w").grid(row=0, column=1, sticky="sw")
        ctk.CTkLabel(head, text=f"YouTube Downloader  ·  v{__version__}", font=f.small, text_color=MUTED,
                     anchor="w").grid(row=1, column=1, sticky="nw")
        col = 2
        ghost(head, tr("Klasörü aç"), self.open_download_dir, f, width=104, height=36).grid(row=0, column=col, rowspan=2, padx=4)
        col += 1
        if not IS_MAC:
            ghost(head, tr("Tepsiye küçült"), self.hide_to_tray, f, width=118, height=36).grid(row=0, column=col, rowspan=2, padx=4)
            col += 1
        self.settings_btn = ghost(head, tr("⚙  Ayarlar"), self.toggle_settings, f, width=110, height=36)
        self.settings_btn.grid(row=0, column=col, rowspan=2, padx=(4, 0))

    def _build_banner(self) -> None:
        # bildirim alanı: güncelleme duyurusu ve eksik bileşen uyarısı alt alta
        self.notices = ctk.CTkFrame(self, fg_color="transparent", height=1)  # boşken yer kaplamasın
        self.notices.grid(row=1, column=0, sticky="ew", padx=26)
        msgs = []
        if not self.env.ffmpeg:
            msgs.append(tr("FFmpeg bulunamadı: 720p üstü, MP3 ve altyazı gömme çalışmaz. Kurulum: pip install imageio-ffmpeg"))
        if not self.env.js_runtimes:
            msgs.append(tr("Deno bulunamadı: YouTube'da bazı kaliteler eksik görünebilir. Kurulum programını yeniden çalıştırın ya da deno.com"))
        self.banner = ctk.CTkFrame(self.notices, fg_color=("#FEF3C7", "#2A2210"), corner_radius=10)
        if not msgs:
            return
        self.banner.pack(fill="x", pady=(0, 10))
        self.banner.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(self.banner, text="\n".join("⚠  " + m for m in msgs), font=self.fonts.small, text_color=YELLOW,
                     anchor="w", justify="left", wraplength=900).grid(row=0, column=0, sticky="ew", padx=14, pady=10)
        ctk.CTkButton(self.banner, text="✕", width=28, height=28, fg_color="transparent", hover_color=CARD3,
                      text_color=YELLOW, command=self.banner.pack_forget).grid(row=0, column=1, padx=8)

    def _build_input(self) -> None:
        f = self.fonts
        card = ctk.CTkFrame(self.main_page, fg_color=CARD, corner_radius=16, border_width=1, border_color=BORDER)
        card.grid(row=0, column=0, sticky="ew", padx=26)
        card.grid_columnconfigure(0, weight=1)
        self.input_card = card

        top = ctk.CTkFrame(card, fg_color="transparent")
        top.grid(row=0, column=0, sticky="ew", padx=14, pady=14)
        top.grid_columnconfigure(0, weight=1)
        self.urls = ctk.CTkTextbox(top, height=62, font=f.body, fg_color=CARD2, border_width=0,
                                   corner_radius=10, text_color=MUTED, wrap="none")
        self.urls.grid(row=0, column=0, sticky="ew")
        self._ph = True
        self.urls.insert("1.0", PLACEHOLDER)
        self.urls.bind("<FocusIn>", self._ph_clear)
        self.urls.bind("<FocusOut>", self._ph_restore)
        for seq in ("<Control-Return>", "<Command-Return>"):
            self.urls.bind(seq, lambda e: (self.add_from_preview(), "break")[1])
        side = ctk.CTkFrame(top, fg_color="transparent")
        side.grid(row=0, column=1, sticky="ns", padx=(10, 0))
        primary(side, tr("Yapıştır"), self.paste, f, width=110, height=62).pack(fill="both", expand=True)

        self.preview = Preview(card, self)
        self.preview.grid(row=1, column=0, sticky="ew", padx=16, pady=(0, 16))
        self.preview.grid_remove()

    def _build_queue(self) -> None:
        f = self.fonts
        head = ctk.CTkFrame(self.main_page, fg_color="transparent")
        head.grid(row=1, column=0, sticky="ew", padx=28, pady=(16, 6))
        head.grid_columnconfigure(2, weight=1)
        self.all_check = ctk.CTkCheckBox(head, text="", width=22, checkbox_width=18, checkbox_height=18, corner_radius=5,
                                         fg_color=ACCENT, hover_color=ACCENT_H, border_color=CARD3, command=self._select_all)
        self.all_check.grid(row=0, column=0, padx=(12, 10))
        ctk.CTkLabel(head, text=tr("İndirme kuyruğu"), font=f.h, text_color=TEXT).grid(row=0, column=1, sticky="w")
        self.stats = ctk.CTkLabel(head, text="", font=f.small, text_color=MUTED)
        self.stats.grid(row=0, column=2, sticky="w", padx=12)
        self.selbar = ctk.CTkFrame(head, fg_color="transparent")
        self.sel_count = ctk.CTkLabel(self.selbar, text="", font=f.smallb, text_color=ACCENT)
        self.sel_count.pack(side="left", padx=(0, 10))
        ghost(self.selbar, tr("Seçilenleri kaldır"), self.remove_selected, f, height=30).pack(side="left")
        ghost(self.selbar, tr("Seçilenleri durdur"), self.cancel_selected, f, height=30).pack(side="left", padx=6)
        ghost(self.selbar, tr("Seçimi temizle"), lambda: self._select_all(False), f, height=30).pack(side="left")

        self.list = ctk.CTkScrollableFrame(self.main_page, fg_color="transparent", corner_radius=0)
        self.list.grid(row=2, column=0, sticky="nsew", padx=18)
        self.list.grid_columnconfigure(0, weight=1)
        self.empty = ctk.CTkFrame(self.list, fg_color="transparent")
        self._empty_logo = ctk.CTkImage(light_image=make_logo(128, arrow=False), dark_image=make_logo(128, arrow=False), size=(64, 64))
        ctk.CTkLabel(self.empty, image=self._empty_logo, text="").pack(pady=(44, 8))
        ctk.CTkLabel(self.empty, text=tr("Kuyruk boş"), font=f.h, text_color=TEXT).pack()
        ctk.CTkLabel(self.empty, text=tr("Yukarıya bir bağlantı yapıştırın; kaliteyi ve boyutu görüp kuyruğa ekleyin."),
                     font=f.small, text_color=MUTED).pack(pady=(4, 0))
        self.empty.grid(row=0, column=0, sticky="ew")

    def _build_footer(self) -> None:
        f = self.fonts
        foot = ctk.CTkFrame(self.main_page, fg_color="transparent")
        foot.grid(row=3, column=0, sticky="ew", padx=26, pady=(6, 16))
        foot.grid_columnconfigure(0, weight=1)
        self.total_bar = ctk.CTkProgressBar(foot, height=4, fg_color=TRACK, progress_color=ACCENT)
        self.total_bar.set(0)
        self.total_bar.grid(row=0, column=0, sticky="ew", padx=(2, 16))
        ghost(foot, tr("Tamamlananları temizle"), self.clear_finished, f).grid(row=0, column=1, padx=(0, 8))
        ghost(foot, tr("Tümünü durdur"), self.cancel_all, f).grid(row=0, column=2)

    def _build_toast(self) -> None:
        self.toast_lbl = ctk.CTkLabel(self, text="", font=self.fonts.smallb, fg_color=("#1F1B16", "#F4EFE9"),
                                      text_color=("#FFFFFF", "#16130F"), corner_radius=10, height=36)

    # ------------------------------------------------------------------ güncellemeler
    def check_updates(self, manual: bool = False, done=None) -> None:
        if not manual:
            if not self.settings.check_updates or time.time() - self.settings.last_update_check < 20 * 3600:
                return

        def run():
            try:
                res, err = updates.check(), None
            except Exception as exc:
                res, err = None, exc
            self.call_soon(lambda: self._updates_result(res, err, done))

        threading.Thread(target=run, daemon=True).start()

    def _updates_result(self, res, err, done) -> None:
        if err is None:
            self.settings.last_update_check = time.time()
            self.settings.save()
        if res:
            self.show_update(res)
        if done:
            done(res, err)

    def show_update(self, res: dict) -> None:
        f = self.fonts
        bar = getattr(self, "update_bar", None)
        if bar is not None:
            bar.destroy()
        bar = ctk.CTkFrame(self.notices, fg_color=ACCENT_SOFT, corner_radius=10)
        bar.pack(fill="x", pady=(0, 10), before=self.banner if self.banner.winfo_manager() else None)
        bar.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(bar, text=tr("🍊  Yeni sürüm yayında: Satsuma v{new}  (kullandığınız: v{cur})", new=res["version"], cur=__version__),
                     font=f.bodyb, text_color=ACCENT, anchor="w").grid(row=0, column=0, sticky="ew", padx=14, pady=10)
        url = res.get("setup_url") or res["url"]
        primary(bar, tr("İndir"), lambda: webbrowser.open(url), f, width=90, height=32).grid(row=0, column=1, padx=4)
        ghost(bar, tr("Neler yeni?"), lambda: webbrowser.open(res["url"]), f, height=32).grid(row=0, column=2, padx=4)
        ctk.CTkButton(bar, text="✕", width=28, height=28, fg_color="transparent", hover_color=CARD3, text_color=ACCENT,
                      command=bar.destroy).grid(row=0, column=3, padx=(4, 8))
        self.update_bar = bar
        if self.hidden and self.tray:
            self.tray.notify(tr("Satsuma v{v} yayında.", v=res["version"]), APP_NAME)

    def toast(self, text: str, ms: int = 1800) -> None:
        self.toast_lbl.configure(text=f"   {text}   ")
        self.toast_lbl.place(relx=0.5, rely=1.0, y=-24, anchor="s")
        self.toast_lbl.lift()
        if self._toast_job:
            self.after_cancel(self._toast_job)
        self._toast_job = self.after(ms, self.toast_lbl.place_forget)

    # ------------------------------------------------------------------ giriş alanı
    def _ph_clear(self, _e=None) -> None:
        if self._ph:
            self.urls.delete("1.0", "end")
            self.urls.configure(text_color=TEXT)
            self._ph = False

    def _ph_restore(self, _e=None) -> None:
        if not self.urls.get("1.0", "end").strip():
            self.urls.delete("1.0", "end")
            self.urls.insert("1.0", PLACEHOLDER)
            self.urls.configure(text_color=MUTED)
            self._ph = True

    def input_text(self) -> str:
        return "" if self._ph else self.urls.get("1.0", "end")

    def paste(self) -> None:
        try:
            text = self.clipboard_get()
        except Exception:
            text = ""
        if not extract_urls(text):
            self.toast(tr("Panoda bağlantı yok"))
            return
        self._ph_clear()
        current = self.urls.get("1.0", "end").strip()
        self.urls.insert("end", ("\n" if current else "") + text.strip())
        self._text_changed_at = 0  # beklemeden incele
        self._check_input(force=True)

    def append_urls(self, urls: list[str]) -> None:
        if not urls:
            return
        self._ph_clear()
        current = self.urls.get("1.0", "end").strip()
        self.urls.insert("end", ("\n" if current else "") + "\n".join(urls))
        self._check_input(force=True)

    def clear_input(self) -> None:
        self.urls.delete("1.0", "end")
        self._ph_restore()
        self._last_text = ""
        self.preview.clear()
        self.focus_set()

    def _check_input(self, force: bool = False) -> None:
        text = self.input_text()
        now = time.monotonic()
        if text != self._last_text:
            self._last_text = text
            self._text_changed_at = now
            if not force:
                return
        if force or (self._text_changed_at and now - self._text_changed_at > 0.45):
            self._text_changed_at = 0
            self.preview.set_urls(extract_urls(text))

    def after_preview_change(self) -> None:
        pass

    # ------------------------------------------------------------------ kuyruk
    def _new_task(self, **kw) -> Task:
        t = Task(id=self._next_id, **kw)
        self._next_id += 1
        self.tasks[t.id] = t
        return t

    def add_from_preview(self) -> None:
        p = self.preview
        jobs = p.collect()
        if not jobs:
            if p.urls and p.quality is None:
                self.toast(tr("Önce bir kalite seçin"))
            return
        for j in jobs:
            if j["is_playlist"]:
                g = self._new_task(url=j["url"], quality=p.quality, subtitles=p.subs, is_group=True, is_playlist=True,
                                   title=j["title"], thumb=j["thumb"], est_size=j["size"] or 0,
                                   count=len(j["entries"]))
                folder = sanitize_filename(j["title"] or "Playlist", restricted=False).strip() or "Playlist"
                folder = folder.replace("%", "%%")[:120]
                for e in j["entries"]:
                    c = self._new_task(url=e.url, quality=p.quality, subtitles=p.subs, parent=g.id, folder=folder,
                                       entry_index=e.index, title=e.title, duration=e.duration,
                                       est_size=e.formats.size_for(p.quality) if e.formats else 0)
                    g.children.append(c.id)
                t = g
            else:
                t = self._new_task(url=j["url"], quality=p.quality, subtitles=p.subs, title=j["title"],
                                   thumb=j["thumb"], est_size=j["size"] or 0)
            self.order.append(t.id)
            self.cards[t.id] = TaskCard(self.list, self, t)
        self._regrid()
        self.toast(tr("{n} öğe kuyruğa eklendi", n=len(jobs)) if len(jobs) > 1 else tr("Kuyruğa eklendi"))
        self.clear_input()

    def _start(self, t: Task) -> None:
        resume = t.status == "queued" and t.progress > 0 and t.pause_requested
        t.status, t.files, t.errors, t.error = "downloading", [], [], ""
        if not resume:
            t.progress = 0.0
        t.speed, t.eta, t.stage, t.notified, t.pause_requested = None, None, "", False, False
        t.cancel_event = threading.Event()
        self.refresh_task(t)
        s = copy.deepcopy(self.settings)
        threading.Thread(target=worker_download, args=(t, s, self.env, self.events.put), daemon=True).start()

    def call_soon(self, fn) -> None:
        """Başka iş parçacığından arayüz işlemi istemek için (thread-safe)."""
        self.calls.put(fn)

    def refresh_task(self, t: Task) -> None:
        """Görevin (ya da alt görevse ait olduğu playlist'in) kartını günceller."""
        top = self.tasks.get(t.parent) if t.parent else t
        if top is None:
            return
        if top.is_group:
            self._update_group(top)
        card = self.cards.get(top.id)
        if card is not None:
            card.refresh()

    def _poll(self) -> None:
        if self._closing:
            return
        try:
            while True:
                try:
                    fn = self.calls.get_nowait()
                except queue.Empty:
                    break
                try:
                    fn()
                except Exception as exc:
                    print("UI çağrısı başarısız:", exc, file=sys.stderr)
            dirty: dict[int, Task] = {}
            while True:
                try:
                    tid, kind, data = self.events.get_nowait()
                except queue.Empty:
                    break
                t = self.tasks.get(tid)
                if t is None:
                    continue
                try:
                    self._handle(t, kind, data)
                except Exception as exc:
                    print("Olay işlenemedi:", kind, exc, file=sys.stderr)
                top = self.tasks.get(t.parent) if t.parent else t
                if top is not None:
                    dirty[top.id] = top
            for top in dirty.values():
                self.refresh_task(top)
            self._check_input()
            self.preview.tick()
            self._schedule()
            self._update_stats()
        finally:
            if not self._closing:
                self.after(120, self._poll)

    def _handle(self, t: Task, kind: str, data) -> None:
        if kind == "progress":
            if t.status in ("downloading", "processing") and not t.cancel_event.is_set():
                t.status = "downloading"
                t.progress = data["progress"]
                t.speed, t.eta = data["speed"], data["eta"]
                t.connections = data.get("connections") or 0
                if data.get("title") and not t.title:
                    t.title = data["title"]
        elif kind == "stage":
            if t.status in ("downloading", "processing") and not t.cancel_event.is_set():
                t.status, t.stage = "processing", data
        elif kind == "file":
            if data not in t.files:
                t.files.append(data)
        elif kind == "cancelled":
            t.speed, t.eta = None, None
            t.status = "paused" if t.pause_requested else "cancelled"
        elif kind == "finished":
            t.errors = data["errors"]
            if t.files:
                t.status, t.progress = "done", 1.0
                if not t.parent:
                    self._notify_done(t)
            else:
                t.status = "error"
                t.error = t.errors[-1] if t.errors else tr("İndirilemedi.")

    def _update_group(self, g: Task) -> None:
        kids = [self.tasks[c] for c in g.children if c in self.tasks]
        if not kids:
            return
        st = {c.status for c in kids}
        before = g.status
        if st & {"downloading"}:
            g.status = "downloading"
        elif st & {"processing"}:
            g.status = "processing"
        elif "queued" in st:
            g.status = "queued"
        elif "paused" in st:
            g.status = "paused"
        elif "done" in st:
            g.status = "done"
        elif st == {"cancelled"}:
            g.status = "cancelled"
        else:
            g.status = "error"
        counted = [c for c in kids if c.status != "cancelled"] or kids
        g.progress = sum(1.0 if c.status == "done" else c.progress for c in counted) / len(counted)
        g.files = [f for c in kids for f in c.files]
        g.speed = sum(c.speed or 0 for c in kids if c.status == "downloading") or None
        if g.status == "done" and before != "done":
            self._notify_done(g)

    def group_has(self, g: Task, status: str) -> bool:
        return any(self.tasks[c].status == status for c in g.children if c in self.tasks)

    def _notify_done(self, t: Task) -> None:
        if t.notified or not self.settings.notify:
            return
        t.notified = True
        name = t.title or tr("İndirme")
        what = tr("{name} playlist'i indirildi.", name=name) if t.is_group else tr("{name} indirildi.", name=name)
        if self.hidden and self.tray and self.tray.ok:
            self.tray.notify(what, APP_NAME)
        elif not any(x.active for x in self.tasks.values() if x is not t and not x.is_group):
            self.bell()

    def _runnable(self):
        """Kuyruk sırasına göre indirilebilir (grup olmayan) görevler."""
        for tid in self.order:
            t = self.tasks.get(tid)
            if t is None:
                continue
            if t.is_group:
                for cid in t.children:
                    c = self.tasks.get(cid)
                    if c is not None:
                        yield c
            else:
                yield t

    def _schedule(self) -> None:
        active = sum(1 for t in self.tasks.values() if t.active and not t.is_group)
        if active >= self.settings.concurrent:
            return
        for t in self._runnable():
            if t.status == "queued":
                self._start(t)
                active += 1
                if active >= self.settings.concurrent:
                    break

    def _update_stats(self) -> None:
        ts = [t for t in self.tasks.values() if not t.is_group]
        c = {k: sum(1 for t in ts if t.status in v) for k, v in {
            "active": ("downloading", "processing"), "queued": ("queued",), "paused": ("paused",),
            "done": ("done",), "error": ("error",)}.items()}
        parts = []
        if c["active"]:
            parts.append(tr("{n} indiriliyor", n=c["active"]))
        if c["queued"]:
            parts.append(tr("{n} sırada", n=c["queued"]))
        if c["paused"]:
            parts.append(tr("{n} duraklatıldı", n=c["paused"]))
        if c["done"]:
            parts.append(tr("{n} tamamlandı", n=c["done"]))
        if c["error"]:
            parts.append(tr("{n} hatalı", n=c["error"]))
        text = "  ·  ".join(parts)
        if text != self.stats.cget("text"):
            self.stats.configure(text=text)
        running = [t for t in ts if t.status in ("downloading", "processing", "queued")]
        if running:
            avg = sum(t.progress for t in running) / len(running)
            self.total_bar.configure(progress_color=ACCENT)
            self.total_bar.set(avg)
            title = f"{pct(avg)} — {APP_FULL_NAME}"
            tray_title = tr("{app} — {p} ({n} indirme)", app=APP_NAME, p=pct(avg), n=len(running))
        else:
            self.total_bar.configure(progress_color=GREEN if c["done"] else ACCENT)
            self.total_bar.set(1 if c["done"] else 0)
            title, tray_title = APP_FULL_NAME, APP_FULL_NAME
        if self.title() != title:
            self.title(title)
        if self.tray:
            self.tray.set_title(tray_title)

    def _regrid(self) -> None:
        for i, tid in enumerate(reversed(self.order)):
            self.cards[tid].grid(row=i + 1, column=0, sticky="ew", padx=8, pady=5)
        if self.order:
            self.empty.grid_remove()
        else:
            self.empty.grid(row=0, column=0, sticky="ew")
        self.selection_changed()

    # ------------------------------------------------------------------ seçim
    def _top_tasks(self) -> list[Task]:
        return [self.tasks[i] for i in self.order if i in self.tasks]

    def selection_changed(self) -> None:
        tops = self._top_tasks()
        n = sum(1 for t in tops if t.selected)
        if n:
            self.sel_count.configure(text=tr("{n} seçili", n=n))
            self.selbar.grid(row=0, column=3, sticky="e")
            self.stats.grid_remove()
        else:
            self.selbar.grid_remove()
            self.stats.grid()
        all_sel = bool(tops) and n == len(tops)
        if bool(self.all_check.get()) != all_sel:
            self.all_check.select() if all_sel else self.all_check.deselect()

    def _select_all(self, value: bool | None = None) -> None:
        if value is None:
            value = bool(self.all_check.get())
        for t in self._top_tasks():
            t.selected = value
            self.cards[t.id].refresh()
        self.selection_changed()

    def remove_selected(self) -> None:
        for t in [t for t in self._top_tasks() if t.selected]:
            self.remove_task(t, regrid=False)
        self._regrid()

    def cancel_selected(self) -> None:
        for t in self._top_tasks():
            if t.selected and not t.finished:
                self.cancel_task(t)

    # ------------------------------------------------------------------ görev eylemleri
    def _kids(self, t: Task) -> list[Task]:
        return [self.tasks[c] for c in t.children if c in self.tasks] if t.is_group else [t]

    def pause_task(self, t: Task) -> None:
        for c in self._kids(t):
            if c.active:
                c.pause_requested = True
                c.cancel_event.set()
                c.status, c.stage = "processing", tr("Duraklatılıyor…")
            elif c.status == "queued":
                c.status = "paused"
        self.refresh_task(t)

    def resume_task(self, t: Task) -> None:
        for c in self._kids(t):
            if c.status == "paused":
                c.status = "queued"
                c.pause_requested = c.progress > 0
                c.cancel_event = threading.Event()
        self.refresh_task(t)

    def cancel_task(self, t: Task) -> None:
        for c in self._kids(t):
            c.pause_requested = False
            c.cancel_event.set()
            if c.active:
                c.status, c.stage = "processing", tr("Durduruluyor…")
            elif not c.finished:
                c.status = "cancelled"
        self.refresh_task(t)

    def cancel_all(self) -> None:
        for t in self._top_tasks():
            if not t.finished:
                self.cancel_task(t)

    def retry_task(self, t: Task) -> None:
        for c in self._kids(t):
            if c.status in ("error", "cancelled") or (not t.is_group and c.status == "done"):
                c.status, c.error, c.progress, c.pause_requested = "queued", "", 0.0, False
                c.cancel_event = threading.Event()
        self.refresh_task(t)

    def move_to_front(self, g: Task, kids: list[Task]) -> None:
        ids = [c.id for c in kids if c.waiting]
        if not ids:
            return
        g.children = ids + [c for c in g.children if c not in ids]
        for c in kids:
            if c.status == "paused":
                self.resume_task(c)
        if g.id in self.order:  # playlist'in kendisini de kuyrukta öne al
            self.order.remove(g.id)
            self.order.insert(0, g.id)
            self._regrid()
        self.refresh_task(g)

    def remove_task(self, t: Task, regrid: bool = True) -> None:
        for c in self._kids(t):
            c.pause_requested = False
            c.cancel_event.set()
            if c is not t:
                self.tasks.pop(c.id, None)
        t.cancel_event.set()
        self.tasks.pop(t.id, None)
        if t.id in self.order:
            self.order.remove(t.id)
        card = self.cards.pop(t.id, None)
        if card:
            card.destroy()
        if regrid:
            self._regrid()

    def clear_finished(self) -> None:
        for t in [t for t in self._top_tasks() if t.status in ("done", "cancelled")]:
            self.remove_task(t, regrid=False)
        self._regrid()

    def play_task(self, t: Task) -> None:
        files = [p for p in t.files if os.path.exists(p)]
        if not files:
            return
        if len(files) == 1:
            open_path(files[0])
            return
        folder = os.path.dirname(files[0])
        name = "".join(ch for ch in (t.title or "playlist")[:80] if ch not in '\\/:*?"<>|')
        m3u = os.path.join(folder, f"{name}.m3u")
        try:
            with open(m3u, "w", encoding="utf-8") as fh:
                fh.write("#EXTM3U\n")
                for p in sorted(files):
                    fh.write(os.path.relpath(p, folder) + "\n")
            open_path(m3u)
        except OSError:
            open_path(files[0])

    def reveal_task(self, t: Task) -> None:
        files = [p for p in t.files if os.path.exists(p)]
        if t.is_group and files:
            open_path(os.path.dirname(files[0]))
        elif files:
            open_path(files[-1], select=True)
        else:
            self.open_download_dir()

    def open_download_dir(self) -> None:
        d = Path(self.settings.download_dir).expanduser()
        d.mkdir(parents=True, exist_ok=True)
        open_path(str(d))

    # ------------------------------------------------------------------ ayarlar
    def toggle_settings(self) -> None:
        if self.settings_page is not None and self.settings_page.winfo_ismapped():
            self.settings_page.grid_remove()
            self.main_page.grid()
            self.settings_btn.configure(text=tr("⚙  Ayarlar"))
        else:
            if self.settings_page is None:
                self.settings_page = SettingsPage(self.body, self)
            self.main_page.grid_remove()
            self.settings_page.grid(row=0, column=0, sticky="nsew", padx=18, pady=(0, 14))
            self.settings_btn.configure(text=tr("←  Geri"))

    def settings_changed(self, changes: dict) -> None:
        self.settings.save()
        if "theme" in changes:
            ctk.set_appearance_mode(self.settings.theme)
            self.after(50, self.preview.render)
        if "subtitles" in changes:
            self.preview.subs = self.settings.subtitles
        if {"quality_mode", "default_quality", "audio_format", "container", "sub_langs"} & set(changes):
            self.preview.quality = None
            self.preview.render()
        self.toast(tr("Kaydedildi ✓"), 1100)

    def reset_settings(self) -> None:
        theme = self.settings.theme
        self.settings = Settings(theme=theme)
        self.settings.save()
        if self.settings_page is not None:
            self.settings_page.destroy()
            self.settings_page = None
        self.settings_btn.configure(text=tr("⚙  Ayarlar"))
        self.main_page.grid()
        self.toggle_settings()
        self.toast(tr("Ayarlar sıfırlandı"))

    # ------------------------------------------------------------------ tepsi / pencere
    def _ensure_tray(self) -> bool:
        if self.tray is None:
            self.tray = Tray(APP_FULL_NAME, make_logo(64),
                             on_show=lambda: self.call_soon(self.show_window),
                             on_quit=lambda: self.call_soon(lambda: self.quit_app(force=False)),
                             on_folder=lambda: self.call_soon(self.open_download_dir),
                             on_cancel_all=lambda: self.call_soon(self.cancel_all))
        return self.tray.ok

    def hide_to_tray(self) -> None:
        if not self._ensure_tray():
            self.iconify()
            self.toast(tr("Sistem tepsisi bu sistemde kullanılamıyor"))
            return
        self.tray.show()
        self.update_idletasks()
        time.sleep(0.15)
        if not self.tray.docked():  # simge görünmüyorsa pencereyi kaybetmeyelim
            self.tray.hide()
            self.iconify()
            self.toast(tr("Sistem tepsisi bulunamadı; pencere küçültüldü"))
            return
        self.hidden = True
        self.withdraw()
        if not getattr(self, "_tray_hint", False):
            self._tray_hint = True
            self.tray.notify(tr("Satsuma arka planda çalışmaya devam ediyor. Geri getirmek için simgeye tıklayın."), APP_NAME)

    def show_window(self) -> None:
        self.hidden = False
        self.deiconify()
        self.state("normal")
        self.lift()
        try:
            self.attributes("-topmost", True)
            self.after(300, lambda: self.attributes("-topmost", False))
            self.focus_force()
        except tk.TclError:
            pass
        if self.tray:
            self.tray.hide()

    def _on_unmap(self, event) -> None:
        if event.widget is not self or self.hidden or self._closing:
            return
        if self.settings.minimize_to_tray and not IS_MAC:
            self.after(30, lambda: self.state() == "iconic" and self.hide_to_tray())

    def external_open(self, urls: list[str]) -> None:
        """İkinci kez açılmaya çalışıldığında çağrılır."""
        self.show_window()
        self.append_urls(urls)

    def on_close(self) -> None:
        if self.settings.close_action == "tray" and not IS_MAC and self._ensure_tray():
            self.hide_to_tray()
        else:
            self.quit_app()

    def restart_app(self) -> None:
        """Satsuma'yı kapatıp yeniden açar (ör. dil değişince)."""
        active = [t for t in self.tasks.values() if not t.is_group and (t.active or t.status == "queued")]
        if active and not messagebox.askyesno(APP_NAME, tr("{n} indirme devam ediyor ya da sırada.\nÇıkarsanız yarım kalacaklar. Çıkılsın mı?",
                                                           n=len(active)), parent=self):
            return
        srv = getattr(self, "_single_srv", None)
        if srv is not None:  # yeni açılan örnek "zaten açık" sanmasın
            try:
                srv.close()
            except OSError:
                pass
        script = os.path.abspath(sys.argv[0]) if sys.argv and sys.argv[0].endswith((".pyw", ".py")) else None
        cmd = [sys.executable] + ([script] if script else ["-m", "satsuma"])
        try:
            flags = 0x00000008 | 0x00000200 if IS_WIN else 0  # DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP
            subprocess.Popen(cmd, cwd=str(APP_ROOT), creationflags=flags, close_fds=True)
        except Exception as exc:
            messagebox.showerror(APP_NAME, str(exc), parent=self)
            return
        self.quit_app(force=True)

    def quit_app(self, force: bool = False) -> None:
        if self._closing:
            return
        active = [t for t in self.tasks.values() if not t.is_group and (t.active or t.status == "queued")]
        if active and not force:
            if self.hidden:
                self.show_window()
            if not messagebox.askyesno(APP_NAME, tr("{n} indirme devam ediyor ya da sırada.\nÇıkarsanız yarım kalacaklar. Çıkılsın mı?",
                                                   n=len(active)), parent=self):
                return
        self._closing = True
        for t in self.tasks.values():
            t.cancel_event.set()
        try:
            self.settings.save()
        except Exception:
            pass
        if self.tray:
            self.tray.stop()
        _kill_children()
        try:
            self.withdraw()
            self.update_idletasks()
            self.destroy()
        except Exception:
            pass
        # yt-dlp'nin arka plan iş parçacıkları ve ffmpeg süreci Python'u açık tutmasın:
        os._exit(0)


def _kill_children() -> None:
    try:
        import psutil
        for c in psutil.Process().children(recursive=True):
            try:
                c.kill()
            except Exception:
                pass
    except Exception:
        pass


def main(argv: list[str] | None = None) -> None:
    argv = list(sys.argv[1:] if argv is None else argv)
    urls = extract_urls(" ".join(argv))
    if single.notify_running(urls):
        return  # zaten açık: öne getirildi
    ctk.set_default_color_theme("dark-blue")
    app = App()
    app._single_srv = single.serve(lambda u: app.call_soon(lambda: app.external_open(u)))
    if urls:
        app.after(300, lambda: app.append_urls(urls))
    try:
        app.mainloop()
    finally:
        os._exit(0)
