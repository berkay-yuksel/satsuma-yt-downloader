"""Ortak sabitler, renkler, ayarlar ve yardımcı fonksiyonlar."""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
from dataclasses import asdict, dataclass, field, fields
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from .version import __version__
from .i18n import t as _t

# --------------------------------------------------------------------------- yollar
CONFIG_DIR = Path.home() / ".satsuma"
SETTINGS_FILE = CONFIG_DIR / "settings.json"
LEGACY_SETTINGS = Path.home() / ".yt_indirici" / "settings.json"
ASSETS_DIR = CONFIG_DIR / "assets"
APP_ROOT = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent))
IS_WIN = sys.platform.startswith("win")
IS_MAC = sys.platform == "darwin"
FROZEN = bool(getattr(sys, "frozen", False))

# --------------------------------------------------------------------------- renkler (açık, koyu)
BG = ("#F6F4F1", "#0F0F11")
CARD = ("#FFFFFF", "#18181B")
CARD2 = ("#F1EEEA", "#212126")
CARD3 = ("#E6E1DB", "#2B2B31")
BORDER = ("#E7E2DC", "#29292F")
TEXT = ("#16130F", "#EEECE9")
MUTED = ("#736B62", "#8F8B86")
ACCENT = ("#EA580C", "#FF8A3D")
ACCENT_H = ("#C2410C", "#F97316")
ACCENT_SOFT = ("#FFEDD5", "#3A2416")
GREEN = ("#15803D", "#4ADE80")
YELLOW = ("#B45309", "#FBBF24")
RED = ("#DC2626", "#F87171")
TRACK = ("#E8E3DD", "#26262B")

TIERS = [4320, 2160, 1440, 1080, 720, 480, 360, 240, 144]
DEFAULT_CHOICES = [2160, 1440, 1080, 720, 480, 360]
TIER_NAMES = {4320: "8K", 2160: "4K", 1440: "2K", 1080: "Full HD", 720: "HD"}


# --------------------------------------------------------------------------- biçimlendirme
def quality_label(q: str, fps: int | None = None, short: bool = False) -> str:
    if q == "best":
        return _t("En yüksek")
    if q == "audio":
        return _t("Ses")
    if str(q).isdigit():
        n = int(q)
        base = f"{n}p" + (str(fps) if fps and fps > 30 else "")
        if not short and n in TIER_NAMES:
            base += f" ({TIER_NAMES[n]})"
        return base
    return str(q)


def fmt_size(n: float | None, approx: bool = False) -> str:
    if not n:
        return ""
    pre = "~" if approx else ""
    for unit in ("B", "KB", "MB", "GB"):
        if n < 1024:
            return f"{pre}{n:.0f} {unit}" if unit in ("B", "KB") else f"{pre}{n:.1f} {unit}"
        n /= 1024
    return f"{pre}{n:.2f} TB"


def fmt_time(sec: float | None) -> str:
    if sec is None:
        return ""
    sec = int(sec)
    h, rem = divmod(sec, 3600)
    m, s = divmod(rem, 60)
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m:02d}:{s:02d}"


_ANSI = re.compile(r"\x1b\[[0-9;]*m")


def clean_error(msg) -> str:
    msg = _ANSI.sub("", str(msg)).strip()
    msg = re.sub(r"^(ERROR:\s*)+", "", msg)
    msg = re.sub(r"^\[[^\]]+\]\s*[\w-]+:\s*", "", msg)
    msg = re.sub(r"\s*\(caused by .*\)\s*$", "", msg, flags=re.S)
    msg = re.sub(r"^Unable to download webpage:\s*", "", msg)
    low = msg.lower()
    table = [
        ("not a bot", _t("YouTube bot doğrulaması istiyor. Ayarlar › Gelişmiş'ten tarayıcı çerezlerini seçin.")),
        ("confirm your age", _t("Yaş kısıtlamalı video. Ayarlar › Gelişmiş'ten tarayıcı çerezlerini seçin.")),
        ("private video", _t("Bu video özel (gizli).")),
        ("members-only", _t("Bu video yalnızca kanal üyelerine açık.")),
        ("video unavailable", _t("Video kullanılamıyor (kaldırılmış ya da bölge kısıtlı).")),
        ("http error 403", _t("Erişim reddedildi (403). Ayarlar › Gelişmiş'ten yt-dlp'yi güncelleyin.")),
        ("http error 429", _t("Çok fazla istek (429). Bir süre bekleyip tekrar deneyin.")),
        ("unsupported url", _t("Desteklenmeyen bağlantı.")),
        ("is not a valid url", _t("Geçersiz bağlantı.")),
        ("ffmpeg", _t("FFmpeg gerekli ama bulunamadı ya da hata verdi.")),
        ("no space left", _t("Diskte yer kalmadı.")),
        ("getaddrinfo failed", _t("İnternet bağlantısı yok.")),
        ("name or service not known", _t("İnternet bağlantısı yok.")),
    ]
    for key, tr in table:
        if key in low:
            return tr
    return msg[:220] or _t("Bilinmeyen hata")


# --------------------------------------------------------------------------- bağlantılar
URL_RE = re.compile(r"https?://\S+|(?:www\.|m\.|music\.)?(?:youtube\.com|youtu\.be)/\S+", re.I)


def extract_urls(text: str) -> list[str]:
    out, seen = [], set()
    for m in URL_RE.findall(text or ""):
        url = m.strip().rstrip(",;)")
        if not url.lower().startswith("http"):
            url = "https://" + url
        if url not in seen:
            seen.add(url)
            out.append(url)
    return out


def link_kind(url: str) -> str:
    """'mixed' (video + liste), 'mix' (YouTube Mix/radyo) ya da 'plain'."""
    try:
        u = urlparse(url)
        qs = parse_qs(u.query)
        lst = (qs.get("list") or [""])[0]
        if not lst:
            return "plain"
        has_video = "v" in qs or "youtu.be" in u.netloc or "/shorts/" in u.path
        if lst.startswith(("RD", "UL")):
            return "mix" if has_video else "plain"
        return "mixed" if has_video else "plain"
    except Exception:
        return "plain"


# --------------------------------------------------------------------------- sistem
def open_path(path: str, select: bool = False) -> bool:
    try:
        if IS_WIN:
            if select and os.path.isfile(path):
                subprocess.Popen(["explorer", "/select,", os.path.normpath(path)])
            else:
                os.startfile(path)  # type: ignore[attr-defined]
        elif IS_MAC:
            subprocess.Popen(["open", "-R", path] if select and os.path.isfile(path) else ["open", path])
        else:
            if select and os.path.isfile(path):
                path = os.path.dirname(path)
            subprocess.Popen(["xdg-open", path])
        return True
    except Exception:
        return False


LOG_FILE = CONFIG_DIR / "satsuma.log"


def log_event(text: str) -> None:
    """Hata ve yeniden denemeleri ~/.satsuma/satsuma.log dosyasına yazar (1 MB'ı geçince sıfırlanır)."""
    try:
        import time as _time
        CONFIG_DIR.mkdir(parents=True, exist_ok=True)
        if LOG_FILE.exists() and LOG_FILE.stat().st_size > 1_000_000:
            LOG_FILE.write_text("", encoding="utf-8")
        try:
            import yt_dlp
            ver = yt_dlp.version.__version__
        except Exception:
            ver = "?"
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(f"{_time.strftime('%Y-%m-%d %H:%M:%S')}  v{__version__}  yt-dlp {ver}  {text}\n")
    except Exception:
        pass


def default_download_dir() -> str:
    base = Path.home() / "Downloads"
    if not base.exists():
        base = Path.home()
    return str(base / "Satsuma")


class Env:
    """FFmpeg ve JavaScript çalışma ortamını bulur."""

    def __init__(self) -> None:
        self.ffmpeg = self._find_ffmpeg()
        self.js_runtimes = self._find_js()

    @staticmethod
    def _find_ffmpeg() -> str | None:
        here = Path(sys.executable).parent if FROZEN else APP_ROOT
        for cand in (here / "ffmpeg.exe", here / "ffmpeg", here / "bin" / "ffmpeg.exe", here / "bin" / "ffmpeg",
                     here.parent / "bin" / "ffmpeg.exe"):
            if cand.is_file():
                return str(cand)
        path = shutil.which("ffmpeg")
        if path:
            return path
        try:
            import imageio_ffmpeg
            return imageio_ffmpeg.get_ffmpeg_exe()
        except Exception:
            return None

    @staticmethod
    def _find_js() -> dict:
        found: dict = {}
        home = Path.home()
        extra = {
            "deno": [APP_ROOT / "bin" / "deno.exe", APP_ROOT.parent / "bin" / "deno.exe", APP_ROOT / "bin" / "deno",
                     home / ".deno" / "bin" / "deno", home / ".deno" / "bin" / "deno.exe",
                     Path(os.environ.get("LOCALAPPDATA", "")) / "Microsoft" / "WinGet" / "Links" / "deno.exe"],
            "node": [],
            "bun": [home / ".bun" / "bin" / "bun", home / ".bun" / "bin" / "bun.exe"],
        }
        for name in ("deno", "node", "bun"):
            path = shutil.which(name) or next((str(p) for p in extra[name] if str(p) and p.is_file()), None)
            if path:
                found[name] = {"path": path}
        return found


# --------------------------------------------------------------------------- ayarlar
@dataclass
class Settings:
    quality_mode: str = "default"      # ask | best | default
    default_quality: str = "720"
    download_dir: str = field(default_factory=default_download_dir)
    container: str = "mp4"             # mp4 | mkv
    audio_format: str = "mp3"          # mp3 | m4a | opus
    subtitles: bool = False
    sub_langs: str = "tr,en"
    auto_subs: bool = True
    embed_subs: bool = True
    concurrent: int = 2
    parallel: bool = True              # parçalı (çok bağlantılı) indirme
    connections: int = 8
    playlist_numbering: bool = True
    playlist_link: str = "ask"         # ask | video | playlist
    cookies_browser: str = "none"
    theme: str = "dark"                # dark | light | system
    language: str = "auto"             # auto | tr | en
    close_action: str = "quit"         # quit | tray
    minimize_to_tray: bool = False
    notify: bool = True
    check_updates: bool = True
    last_update_check: float = 0.0
    version: str = __version__

    @classmethod
    def load(cls) -> "Settings":
        for src in (SETTINGS_FILE, LEGACY_SETTINGS):
            try:
                data = json.loads(src.read_text(encoding="utf-8"))
            except Exception:
                continue
            names = {f.name for f in fields(cls)}
            old_version = str(data.get("version") or "")
            s = cls(**{k: v for k, v in data.items() if k in names})
            if not old_version.startswith("0.") and s.default_quality == "1080":
                s.default_quality = "720"  # 0.3.0: yeni varsayılan 720p
            if src == LEGACY_SETTINGS and "YT İndirici" in s.download_dir:
                s.download_dir = default_download_dir()
            s.version = __version__
            return s
        return cls()

    def save(self) -> None:
        try:
            CONFIG_DIR.mkdir(parents=True, exist_ok=True)
            tmp = SETTINGS_FILE.with_suffix(".tmp")
            tmp.write_text(json.dumps(asdict(self), ensure_ascii=False, indent=2), encoding="utf-8")
            os.replace(tmp, SETTINGS_FILE)
        except Exception:
            pass

    def preferred(self, available: list[int]) -> str | None:
        """Ayarlara göre önceden seçilecek kalite (None = kullanıcı seçsin)."""
        if self.quality_mode == "ask":
            return None
        if self.quality_mode == "best" or not available:
            return "best"
        want = int(self.default_quality)
        lower = [t for t in available if t <= want]
        return str(max(lower)) if lower else str(min(available))
