"""İndirme motoru: bağlantı inceleme (önizleme) ve indirme işçileri."""
from __future__ import annotations

import io
import re
import sys
import threading
import time
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path

from PIL import Image, ImageDraw
from yt_dlp.postprocessor import PostProcessor
from yt_dlp.utils import DownloadCancelled

import copy

from .common import TIERS, Env, Settings, clean_error, log_event
from .i18n import t as _t
from .parallel import SatsumaYDL

RETRY_WAITS = (5, 15, 30)   # 403 sonrası bekleme süreleri (sn); her denemede bağlantı yarıya iner

SIDE_EXT = (".vtt", ".srt", ".ttml", ".srv1", ".srv2", ".srv3", ".json3",
            ".ass", ".lrc", ".jpg", ".jpeg", ".png", ".webp")

PP_LABELS = {
    "Merger": _t("Video ve ses birleştiriliyor…"),
    "ExtractAudio": _t("Ses dönüştürülüyor…"),
    "EmbedSubtitle": _t("Altyazı gömülüyor…"),
    "SubtitlesConvertor": _t("Altyazı dönüştürülüyor…"),
    "EmbedThumbnail": _t("Kapak resmi ekleniyor…"),
    "Metadata": _t("Bilgiler yazılıyor…"),
    "MoveFiles": _t("Son dokunuşlar…"),
}


# =========================================================================== veri
@dataclass
class Formats:
    tiers: list = field(default_factory=list)        # mevcut çözünürlükler (büyükten küçüğe)
    fps: dict = field(default_factory=dict)          # tier -> en yüksek fps
    sizes: dict = field(default_factory=dict)        # "1080" / "best" / "audio" -> bayt
    max_res: str = ""

    def size_for(self, q: str) -> int:
        if q in self.sizes:
            return self.sizes[q] or 0
        if q.isdigit() and self.tiers:
            want = int(q)
            lower = [t for t in self.tiers if t <= want]
            pick = max(lower) if lower else min(self.tiers)
            return self.sizes.get(str(pick)) or 0
        return self.sizes.get("best") or 0


@dataclass
class Entry:
    index: int
    url: str
    title: str
    duration: float | None = None
    selected: bool = True
    formats: Formats | None = None
    state: str = "pending"   # pending | ok | error
    error: str = ""


@dataclass
class Media:
    url: str
    kind: str = "video"            # video | playlist
    title: str = ""
    uploader: str = ""
    duration: float | None = None
    video_id: str = ""
    thumb: object = None
    formats: Formats = field(default_factory=Formats)
    subs: list = field(default_factory=list)
    auto_subs: list = field(default_factory=list)
    entries: list = field(default_factory=list)
    noplaylist: bool = True
    link_kind: str = "plain"       # plain | mixed | mix
    playlist_count: int = 0        # 'mixed' bağlantıda listenin boyu (bilinmiyorsa 0)


@dataclass
class Task:
    id: int
    url: str
    quality: str
    subtitles: bool
    noplaylist: bool = True
    is_playlist: bool = False
    playlist_items: str | None = None
    count: int = 1
    title: str = ""
    thumb: object = None
    est_size: int = 0
    status: str = "queued"   # queued | downloading | processing | paused | done | error | cancelled
    # playlist: grup görevi ve alt görevleri (her video ayrı görev)
    is_group: bool = False
    parent: int = 0
    children: list = field(default_factory=list)
    folder: str = ""
    entry_index: int = 0
    duration: float | None = None
    expanded: bool = True
    pause_requested: bool = False
    index: int = 0
    progress: float = 0.0
    speed: float | None = None
    eta: float | None = None
    stage: str = ""
    connections: int = 0
    files: list = field(default_factory=list)
    errors: list = field(default_factory=list)
    error: str = ""
    selected: bool = False
    notified: bool = False
    cancel_event: threading.Event = field(default_factory=threading.Event)

    @property
    def active(self) -> bool:
        return self.status in ("downloading", "processing")

    @property
    def finished(self) -> bool:
        return self.status in ("done", "error", "cancelled")

    @property
    def waiting(self) -> bool:
        return self.status in ("queued", "paused")


# =========================================================================== yardımcılar
class Log:
    def __init__(self) -> None:
        self.errors: list[str] = []   # kullanıcıya gösterilecek (çevrilmiş) mesajlar
        self.raw: list[str] = []      # ham mesajlar (403 tespiti ve günlük dosyası için)

    def debug(self, msg):
        pass

    def info(self, msg):
        pass

    def warning(self, msg):
        pass

    def error(self, msg):
        self.raw.append(str(msg))
        self.errors.append(clean_error(msg))

    def forbidden(self) -> bool:
        """Son hata YouTube'un reddi (403/429) mi? Bu durumda taze adresle yeniden denenebilir."""
        text = " ".join(self.raw[-3:]).lower()
        return any(k in text for k in ("http error 403", "http error 429", "forbidden", "too many requests"))


class _Collector(PostProcessor):
    def __init__(self, callback) -> None:
        super().__init__(None)
        self._cb = callback

    def run(self, info):
        self._cb(info.get("filepath"))
        return [], info


def base_opts(s: Settings, env: Env) -> dict:
    opts: dict = {
        "quiet": True,
        "no_warnings": True,
        "noprogress": True,
        "socket_timeout": 20,
        "retries": 10,
        "fragment_retries": 10,
        "concurrent_fragment_downloads": max(4, s.connections if s.parallel else 4),
    }
    if env.ffmpeg:
        opts["ffmpeg_location"] = env.ffmpeg
    if env.js_runtimes:
        opts["js_runtimes"] = env.js_runtimes
    if s.cookies_browser and s.cookies_browser != "none":
        opts["cookiesfrombrowser"] = (s.cookies_browser,)
    return opts


def _snap(dim: int) -> int:
    for t in sorted(TIERS):
        if t >= dim * 0.95:
            return t
    return max(TIERS)


def analyze_formats(formats: list, duration: float | None, container: str = "mp4",
                    need_merge: bool = True) -> Formats:
    """Mevcut çözünürlükleri, fps'i ve her kalite için tahmini boyutu çıkarır.
    Boyut seçimi yt-dlp'nin `-S res:N,fps,ext` mantığını taklit eder."""

    def size_of(f):
        sz = f.get("filesize") or f.get("filesize_approx")
        if not sz and f.get("tbr") and duration:
            sz = f["tbr"] * 1000 / 8 * duration
        return int(sz or 0)

    audio, videos = 0, []
    for f in formats:
        vc, ac = f.get("vcodec"), f.get("acodec")
        has_v, has_a = vc not in (None, "none"), ac not in (None, "none")
        if not has_v and has_a:
            audio = max(audio, size_of(f))
            continue
        h, w = f.get("height"), f.get("width")
        if not has_v or not h:
            continue
        if not need_merge and not has_a:
            continue  # ffmpeg yoksa sadece birleşik biçimler indirilebilir
        dim = min(w, h) if w else h
        m = re.match(r"(\d{3,4})p", f.get("format_note") or "")
        tier = int(m.group(1)) if m else _snap(dim)
        videos.append({"dim": dim, "tier": tier, "fps": int(f.get("fps") or 0), "size": size_of(f),
                       "mp4": f.get("ext") == "mp4", "combined": has_a, "wh": (w or 0, h)})
    out = Formats()
    if not videos:
        if audio:
            out.sizes["audio"] = audio
        return out

    def pick(limit):
        cand = [v for v in videos if v["dim"] <= limit] or [min(videos, key=lambda v: v["dim"])]
        top = max(v["dim"] for v in cand)
        cand = [v for v in cand if v["dim"] == top]
        return max(cand, key=lambda v: (v["fps"], v["mp4"] if container == "mp4" else 0, v["size"]))

    tiers = sorted({v["tier"] for v in videos}, reverse=True)
    out.tiers = tiers
    for v in videos:
        out.fps[v["tier"]] = max(out.fps.get(v["tier"], 0), v["fps"])
    dims_by_tier = {t: max(v["dim"] for v in videos if v["tier"] == t) for t in tiers}
    for t in tiers:
        v = pick(dims_by_tier[t])
        out.sizes[str(t)] = v["size"] + (0 if v["combined"] else audio) if v["size"] else 0
    best = pick(10 ** 6)
    out.sizes["best"] = best["size"] + (0 if best["combined"] else audio) if best["size"] else 0
    out.sizes["audio"] = audio
    w, h = max(videos, key=lambda v: v["wh"][0] * v["wh"][1])["wh"]
    out.max_res = f"{w}×{h}" if w else f"{h}p"
    return out


def rounded(img: Image.Image, radius: int) -> Image.Image:
    img = img.convert("RGBA")
    mask = Image.new("L", img.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, *img.size), radius=radius, fill=255)
    img.putalpha(mask)
    return img


def cover_crop(img: Image.Image, w: int, h: int) -> Image.Image:
    sr, dr = img.width / img.height, w / h
    if sr > dr:
        nw = int(img.height * dr)
        x = (img.width - nw) // 2
        img = img.crop((x, 0, x + nw, img.height))
    else:
        nh = int(img.width / dr)
        y = (img.height - nh) // 2
        img = img.crop((0, y, img.width, y + nh))
    return img.resize((w, h), Image.LANCZOS)


def fetch_thumbnail(info: dict, video_id: str | None) -> Image.Image | None:
    urls = []
    if video_id and re.fullmatch(r"[\w-]{11}", video_id):
        urls += [f"https://i.ytimg.com/vi/{video_id}/hqdefault.jpg", f"https://i.ytimg.com/vi/{video_id}/mqdefault.jpg"]
    if info.get("thumbnail"):
        urls.append(info["thumbnail"])
    for t in reversed(info.get("thumbnails") or []):
        if t.get("url"):
            urls.append(t["url"])
            break
    for url in urls:
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=8) as r:
                img = Image.open(io.BytesIO(r.read()))
                img.load()
            return rounded(cover_crop(img.convert("RGB"), 320, 180), 16)
        except Exception:
            continue
    return None


def _sub_langs(d: dict | None) -> list:
    return sorted(k for k in (d or {}) if k != "live_chat")


# =========================================================================== önizleme
def probe(url: str, noplaylist: bool, s: Settings, env: Env) -> Media:
    """Bağlantıyı inceler (indirmeden). Hata durumunda istisna fırlatır."""
    log = Log()
    opts = base_opts(s, env) | {"skip_download": True, "extract_flat": "in_playlist",
                                 "noplaylist": noplaylist, "logger": log, "ignoreerrors": False}
    with SatsumaYDL(opts) as ydl:
        info = ydl.extract_info(url, download=False)
    if not info:
        raise RuntimeError(log.errors[-1] if log.errors else _t("Bilgi alınamadı"))
    m = Media(url=url, title=info.get("title") or url,
              uploader=info.get("uploader") or info.get("channel") or "", noplaylist=noplaylist)
    if info.get("_type") == "playlist" or "entries" in info:
        m.kind = "playlist"
        for i, e in enumerate(info.get("entries") or [], start=1):
            if not e:
                continue
            eurl = e.get("url") or e.get("webpage_url") or ""
            if e.get("ie_key") == "Youtube" and e.get("id") and not eurl.startswith("http"):
                eurl = f"https://www.youtube.com/watch?v={e['id']}"
            title = e.get("title") or f"Video {i}"
            ent = Entry(index=i, url=eurl, title=title, duration=e.get("duration"))
            if title in ("[Private video]", "[Deleted video]"):
                ent.state, ent.error, ent.selected = "error", _t("Özel ya da silinmiş"), False
            m.entries.append(ent)
        if not m.entries:
            raise RuntimeError(_t("Playlist boş ya da erişilemiyor."))
        first = next((e for e in (info.get("entries") or []) if e), {})
        m.thumb = fetch_thumbnail(info if info.get("thumbnails") else first, first.get("id"))
        m.duration = sum(e.duration or 0 for e in m.entries) or None
    else:
        m.kind = "video"
        m.video_id = info.get("id") or ""
        m.duration = info.get("duration")
        m.formats = analyze_formats(info.get("formats") or [], m.duration, s.container, bool(env.ffmpeg))
        m.subs = _sub_langs(info.get("subtitles"))
        m.auto_subs = _sub_langs(info.get("automatic_captions"))
        m.thumb = fetch_thumbnail(info, m.video_id)
    return m


def probe_entry(entry: Entry, s: Settings, env: Env) -> None:
    """Playlist içindeki tek videonun biçimlerini/boyutunu doldurur."""
    try:
        log = Log()
        opts = base_opts(s, env) | {"skip_download": True, "noplaylist": True, "logger": log}
        with SatsumaYDL(opts) as ydl:
            info = ydl.extract_info(entry.url, download=False, process=True)
        entry.duration = entry.duration or info.get("duration")
        entry.formats = analyze_formats(info.get("formats") or [], entry.duration, s.container, bool(env.ffmpeg))
        entry.state = "ok"
    except Exception as exc:
        entry.state, entry.error = "error", clean_error(exc)


# =========================================================================== indirme
def build_download_opts(task: Task, s: Settings, env: Env, log: Log, phook, pphook) -> dict:
    out = Path(s.download_dir).expanduser()
    if task.folder:  # playlist alt görevi: playlist klasörüne, sıra numarasıyla
        prefix = f"{task.entry_index:03d} - " if s.playlist_numbering and task.entry_index else ""
        tmpl = str(out / task.folder / (prefix.replace("%", "%%") + "%(title)s.%(ext)s"))
    elif task.is_playlist:
        name = ("%(playlist_index)03d - " if s.playlist_numbering else "") + "%(title)s.%(ext)s"
        tmpl = str(out / "%(playlist_title,playlist_id)s" / name)
    else:
        tmpl = str(out / "%(title)s.%(ext)s")

    opts = base_opts(s, env) | {
        "outtmpl": {"default": tmpl},
        "noplaylist": not task.is_playlist,
        "ignoreerrors": True,
        "logger": log,
        "progress_hooks": [phook],
        "postprocessor_hooks": [pphook],
        "trim_file_name": 180,
        "windowsfilenames": sys.platform.startswith("win"),
        "_satsuma_connections": s.connections if s.parallel else 1,
    }
    if task.is_playlist and task.playlist_items:
        opts["playlist_items"] = task.playlist_items

    pps: list = []
    q = task.quality
    if q == "audio":
        opts["format"] = "ba/b"
        if env.ffmpeg:
            pps.append({"key": "FFmpegExtractAudio", "preferredcodec": s.audio_format, "preferredquality": "0"})
            pps.append({"key": "FFmpegMetadata", "add_metadata": True})
            if s.audio_format in ("mp3", "m4a"):
                opts["writethumbnail"] = True
                pps.append({"key": "EmbedThumbnail", "already_have_thumbnail": False})
    else:
        sort = ["res" if q == "best" else f"res:{q}", "fps"]
        if s.container == "mp4":
            sort.append("ext:mp4:m4a")
        opts["format_sort"] = sort
        if env.ffmpeg:
            opts["format"] = "bv*+ba/b"
            opts["merge_output_format"] = s.container
        else:
            opts["format"] = "b"

    if task.subtitles:
        langs = [x.strip() for x in s.sub_langs.split(",") if x.strip()] or ["tr", "en"]
        opts.update(writesubtitles=True, writeautomaticsub=s.auto_subs,
                    subtitleslangs=langs, subtitlesformat="srt/vtt/best")
        if env.ffmpeg:
            pps.insert(0, {"key": "FFmpegSubtitlesConvertor", "format": "srt", "when": "before_dl"})
            if s.embed_subs and q != "audio":
                pps.append({"key": "FFmpegEmbedSubtitle", "already_have_subtitle": False})
    opts["postprocessors"] = pps
    return opts


def worker_download(task: Task, s: Settings, env: Env, emit) -> None:
    log = Log()
    last = [0.0]
    seen_items: list = []
    tmpfiles: set = set()

    def check_cancel():
        if task.cancel_event.is_set():
            raise DownloadCancelled("İptal edildi")

    def phook(d):
        check_cancel()
        if d.get("status") != "downloading":
            return
        if (d.get("filename") or "").lower().endswith(SIDE_EXT):
            return
        if d.get("tmpfilename"):
            tmpfiles.add(d["tmpfilename"])
        now = time.monotonic()
        if now - last[0] < 0.2:
            return
        last[0] = now
        info = d.get("info_dict") or {}
        total = d.get("total_bytes") or d.get("total_bytes_estimate") or 0
        done = d.get("downloaded_bytes") or 0
        if total:
            frac = min(done / total, 1.0)
        elif d.get("fragment_count"):
            frac = (d.get("fragment_index") or 0) / d["fragment_count"]
        else:
            frac = 0.0
        has_v = info.get("vcodec") not in (None, "none")
        has_a = info.get("acodec") not in (None, "none")
        if task.quality == "audio" or not env.ffmpeg or has_v == has_a:
            item = frac
        elif has_v:
            item = frac * 0.85
        else:
            item = 0.85 + frac * 0.15
        if task.is_playlist:
            key = info.get("id") or info.get("playlist_index")
            if key not in seen_items:
                seen_items.append(key)
            idx = len(seen_items)
            n = max(task.count, idx)
            overall = ((idx - 1) + item) / n
        else:
            n, idx, overall = 1, 1, item
        emit((task.id, "progress", {
            "progress": overall, "speed": d.get("speed"), "eta": d.get("eta"), "index": idx, "count": n,
            "connections": d.get("_satsuma_connections") or 0,
            "title": None if task.is_playlist else info.get("title"),
        }))

    def pphook(d):
        check_cancel()
        if d.get("status") == "started":
            label = PP_LABELS.get(d.get("postprocessor"))
            if label:
                emit((task.id, "stage", label))

    produced: list = []

    def on_file(path):
        if path:
            produced.append(path)
            emit((task.id, "file", path))

    def cancelled() -> None:
        _cleanup(task, tmpfiles)
        emit((task.id, "cancelled", None))

    Path(s.download_dir).expanduser().mkdir(parents=True, exist_ok=True)
    conns = s.connections if s.parallel else 1
    waits = RETRY_WAITS
    for attempt in range(len(waits) + 1):
        log = Log()
        s_try = copy.copy(s)
        s_try.connections = max(1, conns)
        s_try.parallel = conns > 1
        try:
            opts = build_download_opts(task, s_try, env, log, phook, pphook)
            with SatsumaYDL(opts) as ydl:
                ydl.add_post_processor(_Collector(on_file), when="after_move")
                ydl.download([task.url])
        except DownloadCancelled:
            return cancelled()
        except Exception as exc:
            if task.cancel_event.is_set():
                return cancelled()
            log.raw.append(str(exc))
            log.errors.append(clean_error(exc))
        if task.cancel_event.is_set():
            return cancelled()
        if log.raw:
            log_event(f"HATA [{task.url}] deneme {attempt + 1}, {conns} bağlantı: {log.raw[-1]}")
        if produced or not log.forbidden() or attempt == len(waits):
            break
        # YouTube reddetti: bekle, taze adres al, bağlantıyı yarıya indir, kaldığı yerden devam et
        wait = waits[attempt]
        conns = max(1, conns // 2)
        log_event(f"YENİDEN DENEME [{task.url}] {wait} sn sonra, {conns} bağlantı")
        for left in range(wait * 4, 0, -1):
            if left % 4 == 0:
                emit((task.id, "stage", _t("Erişim reddedildi (403). {s} sn sonra {n} bağlantıyla kaldığı yerden devam edilecek… ({a}/{b})",
                                         s=left // 4, n=conns, a=attempt + 2, b=len(waits) + 1)))
            time.sleep(0.25)
            if task.cancel_event.is_set():
                return cancelled()
    emit((task.id, "finished", {"errors": log.errors}))


def _cleanup(task: Task, tmpfiles: set) -> None:
    """İptalde yarım dosyaları siler; duraklatmada devam edebilmek için korur."""
    if task.pause_requested:
        return
    import os
    for p in tmpfiles:
        for f in (p, p + ".satsuma", p + ".ytdl"):
            try:
                if os.path.exists(f):
                    os.remove(f)
            except OSError:
                pass
