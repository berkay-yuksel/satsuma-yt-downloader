"""Parçalı (çok bağlantılı) HTTP indirici.

Dosya, HTTP Range istekleriyle parçalara bölünür; parçalar aynı anda birden fazla
bağlantı üzerinden indirilip tek dosyada birleştirilir. yt-dlp'nin ilerleme
kancaları, iptal, birleştirme (ffmpeg) ve son işlemleri aynen çalışmaya devam eder.

Sunucu Range desteklemiyorsa ya da bir sorun olursa otomatik olarak yt-dlp'nin
normal indiricisine geri düşer.
"""
from __future__ import annotations

import os
import queue
import threading
import time

import yt_dlp
from yt_dlp.downloader.http import HttpFD
from yt_dlp.networking import Request
from yt_dlp.utils import DownloadCancelled

from .i18n import t as _tr

MB = 1024 * 1024
MIN_PARALLEL_SIZE = 3 * MB      # bundan küçük dosyalar tek bağlantıyla iner
MAX_CHUNK = 8 * MB              # YouTube büyük Range isteklerini yavaşlatıyor; parçaları küçük tut
MIN_CHUNK = 1 * MB
READ_BLOCK = 64 * 1024
CHUNK_RETRIES = 6


class _Fallback(Exception):
    """Paralel indirme mümkün değil — normal indiriciye dön."""


class ParallelHttpFD(HttpFD):
    FD_NAME = "satsuma-parallel"

    def real_download(self, filename, info_dict):
        connections = int(self.params.get("_satsuma_connections") or 1)
        if connections < 2 or filename == "-":
            return super().real_download(filename, info_dict)
        tmp = self.temp_name(filename)
        try:
            return self._parallel(filename, tmp, info_dict, connections)
        except _Fallback:
            self._remove(tmp)
            return super().real_download(filename, info_dict)

    # ------------------------------------------------------------------ yardımcılar
    @staticmethod
    def _remove(path):
        try:
            if path and os.path.exists(path):
                os.remove(path)
        except OSError:
            pass

    def _open(self, url, headers, start=None, end=None, timeout=None):
        h = dict(headers or {})
        if start is not None:
            h["Range"] = f"bytes={start}-{end}"
        h.setdefault("Accept-Encoding", "identity")
        ext = {"timeout": timeout} if timeout else {}
        return self.ydl.urlopen(Request(url, headers=h, extensions=ext))

    def _probe(self, url, headers):
        try:
            resp = self._open(url, headers, 0, 0, timeout=20)
        except Exception as exc:
            raise _Fallback(str(exc))
        try:
            status = getattr(resp, "status", None)
            cr = resp.headers.get("Content-Range") or ""
            if status != 206 or "/" not in cr:
                raise _Fallback("Range desteklenmiyor")
            total = cr.rsplit("/", 1)[1].strip()
            if not total.isdigit():
                raise _Fallback("Boyut bilinmiyor")
            return int(total)
        finally:
            try:
                resp.close()
            except Exception:
                pass

    # ------------------------------------------------------------------ ana iş
    def _parallel(self, filename, tmp, info, connections):
        url = info["url"]
        headers = info.get("http_headers") or {}
        total = self._probe(url, headers)
        if total < MIN_PARALLEL_SIZE:
            raise _Fallback("küçük dosya")

        chunk = max(MIN_CHUNK, min(MAX_CHUNK, total // (connections * 3) or MIN_CHUNK))
        ranges = [(s, min(s + chunk, total) - 1) for s in range(0, total, chunk)]
        work: queue.Queue = queue.Queue()
        for r in ranges:
            work.put(r)

        self._remove(tmp)  # eski/yarım .part dosyasıyla karışmasın
        os.makedirs(os.path.dirname(os.path.abspath(tmp)) or ".", exist_ok=True)
        with open(tmp, "wb") as f:
            f.truncate(total)

        lock = threading.Lock()
        state = {"done": 0, "error": None}
        stop = threading.Event()

        def worker():
            with open(tmp, "r+b") as fh:
                while not stop.is_set():
                    try:
                        start, end = work.get_nowait()
                    except queue.Empty:
                        return
                    attempt, got = 0, 0
                    while not stop.is_set():
                        try:
                            resp = self._open(url, headers, start + got, end, timeout=30)
                            try:
                                if getattr(resp, "status", None) != 206:
                                    raise OSError(f"Beklenmeyen yanıt: {getattr(resp, 'status', '?')}")
                                fh.seek(start + got)
                                while not stop.is_set():
                                    block = resp.read(min(READ_BLOCK, end - start + 1 - got))
                                    if not block:
                                        break
                                    fh.write(block)
                                    got += len(block)
                                    with lock:
                                        state["done"] += len(block)
                                    if got >= end - start + 1:
                                        break
                            finally:
                                resp.close()
                            if got >= end - start + 1:
                                break
                            raise OSError("Bağlantı erken kapandı")
                        except Exception as exc:  # parça yeniden denenir (kaldığı yerden)
                            if stop.is_set():
                                return
                            attempt += 1
                            if attempt > CHUNK_RETRIES:
                                state["error"] = exc
                                stop.set()
                                return
                            time.sleep(min(2 ** attempt * 0.25, 5))

        threads = [threading.Thread(target=worker, daemon=True, name=f"satsuma-dl-{i}")
                   for i in range(min(connections, len(ranges)))]
        self.report_destination(filename)
        start_time = time.time()
        for t in threads:
            t.start()

        try:
            while any(t.is_alive() for t in threads):
                time.sleep(0.25)
                with lock:
                    done = state["done"]
                elapsed = max(time.time() - start_time, 1e-3)
                speed = done / elapsed
                self._hook_progress({
                    "status": "downloading",
                    "downloaded_bytes": done,
                    "total_bytes": total,
                    "tmpfilename": tmp,
                    "filename": filename,
                    "eta": (total - done) / speed if speed > 0 else None,
                    "speed": speed,
                    "elapsed": elapsed,
                    "_satsuma_connections": len(threads),
                }, info)  # iptal kancası burada DownloadCancelled fırlatabilir
        except BaseException:
            stop.set()
            for t in threads:
                t.join(timeout=5)
            self._remove(tmp)
            raise

        if state["error"] is not None or state["done"] < total:
            if state["done"] == 0:
                raise _Fallback(str(state["error"]))
            self._remove(tmp)
            raise yt_dlp.utils.DownloadError(_tr("parallel_failed", e=state["error"]))

        elapsed = time.time() - start_time
        self.try_rename(tmp, filename)
        self._hook_progress({
            "status": "finished",
            "downloaded_bytes": total,
            "total_bytes": total,
            "filename": filename,
            "elapsed": elapsed,
        }, info)
        return True


class SatsumaYDL(yt_dlp.YoutubeDL):
    """Uygun (http/https) indirmeleri parçalı indiriciye yönlendiren YoutubeDL."""

    def dl(self, name, info, subtitle=False, test=False):
        proto = str(info.get("protocol") or "https")
        if (not test and not subtitle and name != "-"
                and int(self.params.get("_satsuma_connections") or 1) > 1
                and proto in ("http", "https") and info.get("url")
                and not str(info["url"]).startswith("data:")):
            try:
                fd = ParallelHttpFD(self, self.params)
                for ph in self._progress_hooks:
                    fd.add_progress_hook(ph)
                new_info = self._copy_infodict(info)
                if new_info.get("http_headers") is None:
                    new_info["http_headers"] = self._calc_headers(new_info)
                return fd.download(name, new_info, subtitle)
            except (DownloadCancelled, yt_dlp.utils.DownloadError, KeyboardInterrupt):
                raise
            except AttributeError:  # yt-dlp iç API'si değişirse normal yola dön
                pass
        return super().dl(name, info, subtitle, test)
