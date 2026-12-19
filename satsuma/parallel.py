"""Parçalı (çok bağlantılı) HTTP indirici — duraklat / kaldığı yerden devam desteğiyle.

Dosya, HTTP Range istekleriyle sabit boyutlu parçalara bölünür; parçalar aynı anda
birden fazla bağlantı üzerinden indirilip tek dosyaya yazılır. Hangi parçaların
bittiği `<dosya>.part.satsuma` durum dosyasında tutulur; indirme duraklatılırsa
(iptal edilirse) yarım dosya ve durum korunur, sonraki denemede sadece eksik
parçalar indirilir.

yt-dlp'nin ilerleme kancaları, iptal, birleştirme (ffmpeg) ve son işlemleri aynen
çalışır. Sunucu Range desteklemiyorsa normal indiriciye geri düşer.
"""
from __future__ import annotations

import json
import os
import queue
import threading
import time

import yt_dlp
from yt_dlp.downloader.http import HttpFD
from yt_dlp.networking import Request
from yt_dlp.utils import DownloadCancelled

from .i18n import t as _t

MB = 1024 * 1024
MIN_PARALLEL_SIZE = 3 * MB      # bundan küçük dosyalar tek bağlantıyla iner
MAX_CHUNK = 8 * MB              # YouTube büyük Range isteklerini yavaşlatıyor; parçaları küçük tut
MIN_CHUNK = 1 * MB
READ_BLOCK = 64 * 1024
CHUNK_RETRIES = 6
STATE_SUFFIX = ".satsuma"


class _Fallback(Exception):
    """Paralel indirme mümkün değil — normal indiriciye dön."""


class ForbiddenError(yt_dlp.utils.DownloadError):
    """Sunucu 403/429 döndü. Israr edilmez: inmiş parçalar saklanır, motor kısa bir beklemeden
    sonra taze bir adresle ve daha az bağlantıyla kaldığı yerden yeniden dener."""


def http_status(exc) -> int | None:
    for obj in (exc, getattr(exc, "response", None), getattr(exc, "cause", None)):
        st = getattr(obj, "status", None)
        if isinstance(st, int):
            return st
    return None


def _remove(*paths):
    for p in paths:
        try:
            if p and os.path.exists(p):
                os.remove(p)
        except OSError:
            pass


class ParallelHttpFD(HttpFD):
    FD_NAME = "satsuma-parallel"

    def real_download(self, filename, info_dict):
        connections = int(self.params.get("_satsuma_connections") or 1)
        tmp = self.temp_name(filename)
        resumable = os.path.exists(tmp + STATE_SUFFIX)  # yarım parçalı indirme varsa tek bağlantıyla da sürdür
        if (connections < 2 and not resumable) or filename == "-":
            return super().real_download(filename, info_dict)
        try:
            return self._parallel(filename, tmp, info_dict, connections)
        except _Fallback:
            _remove(tmp, tmp + STATE_SUFFIX)
            return super().real_download(filename, info_dict)

    # ------------------------------------------------------------------ ağ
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
            cr = resp.headers.get("Content-Range") or ""
            if getattr(resp, "status", None) != 206 or "/" not in cr:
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

    # ------------------------------------------------------------------ durum dosyası
    @staticmethod
    def _load_state(tmp, total):
        try:
            with open(tmp + STATE_SUFFIX, encoding="utf-8") as f:
                st = json.load(f)
            if st.get("total") == total and os.path.getsize(tmp) == total:
                return int(st["chunk"]), set(st.get("done") or [])
        except Exception:
            pass
        return None, set()

    @staticmethod
    def _save_state(tmp, total, chunk, done):
        try:
            with open(tmp + STATE_SUFFIX + ".tmp", "w", encoding="utf-8") as f:
                json.dump({"total": total, "chunk": chunk, "done": sorted(done)}, f)
            os.replace(tmp + STATE_SUFFIX + ".tmp", tmp + STATE_SUFFIX)
        except OSError:
            pass

    # ------------------------------------------------------------------ ana iş
    def _parallel(self, filename, tmp, info, connections):
        url = info["url"]
        headers = info.get("http_headers") or {}
        total = self._probe(url, headers)
        if total < MIN_PARALLEL_SIZE:
            raise _Fallback("küçük dosya")

        chunk, done_chunks = self._load_state(tmp, total)
        if chunk is None:  # yeni başlangıç
            chunk = max(MIN_CHUNK, min(MAX_CHUNK, total // (connections * 3) or MIN_CHUNK))
            done_chunks = set()
            _remove(tmp, tmp + STATE_SUFFIX)
            os.makedirs(os.path.dirname(os.path.abspath(tmp)) or ".", exist_ok=True)
            with open(tmp, "wb") as f:
                f.truncate(total)
            self._save_state(tmp, total, chunk, done_chunks)

        ranges = {i: (s, min(s + chunk, total) - 1) for i, s in enumerate(range(0, total, chunk))}
        work: queue.Queue = queue.Queue()
        for i in ranges:
            if i not in done_chunks:
                work.put(i)
        resumed = sum(ranges[i][1] - ranges[i][0] + 1 for i in done_chunks if i in ranges)

        lock = threading.Lock()
        state = {"new": 0, "error": None, "forbidden": None}
        stop = threading.Event()

        def worker():
            with open(tmp, "r+b") as fh:
                while not stop.is_set():
                    try:
                        ci = work.get_nowait()
                    except queue.Empty:
                        return
                    start, end = ranges[ci]
                    size = end - start + 1
                    attempt, got = 0, 0
                    while not stop.is_set():
                        try:
                            resp = self._open(url, headers, start + got, end, timeout=30)
                            try:
                                if getattr(resp, "status", None) != 206:
                                    raise OSError(_t("Beklenmeyen yanıt: {status}", status=getattr(resp, "status", "?")))
                                fh.seek(start + got)
                                while not stop.is_set() and got < size:
                                    block = resp.read(min(READ_BLOCK, size - got))
                                    if not block:
                                        break
                                    fh.write(block)
                                    got += len(block)
                                    with lock:
                                        state["new"] += len(block)
                            finally:
                                resp.close()
                            if got >= size:
                                fh.flush()
                                with lock:
                                    done_chunks.add(ci)
                                break
                            if stop.is_set():
                                with lock:  # yarım parça: sayaçtan düş, devamda baştan inecek
                                    state["new"] -= got
                                return
                            raise OSError(_t("Bağlantı erken kapandı"))
                        except Exception as exc:
                            if stop.is_set():
                                with lock:
                                    state["new"] -= got
                                return
                            if http_status(exc) in (403, 429):
                                # YouTube reddetti: diğer bağlantılarla üstüne gitme (IP işaretlenebilir)
                                with lock:
                                    state["new"] -= got
                                    state["forbidden"] = http_status(exc)
                                stop.set()
                                return
                            attempt += 1
                            if attempt > CHUNK_RETRIES:
                                with lock:
                                    state["new"] -= got
                                    state["error"] = exc
                                stop.set()
                                return
                            time.sleep(min(2 ** attempt * 0.25, 5))

        n_threads = max(1, min(connections, work.qsize()))
        threads = [threading.Thread(target=worker, daemon=True, name=f"satsuma-dl-{i}") for i in range(n_threads)]
        self.report_destination(filename)
        start_time = time.time()
        last_save = start_time
        for t in threads:
            t.start()

        try:
            while any(t.is_alive() for t in threads):
                time.sleep(0.25)
                now = time.time()
                with lock:
                    new = state["new"]
                    snapshot = set(done_chunks)
                if now - last_save > 1.0:
                    self._save_state(tmp, total, chunk, snapshot)
                    last_save = now
                done = resumed + new
                speed = new / max(now - start_time, 1e-3)
                self._hook_progress({
                    "status": "downloading",
                    "downloaded_bytes": done,
                    "total_bytes": total,
                    "tmpfilename": tmp,
                    "filename": filename,
                    "eta": (total - done) / speed if speed > 0 else None,
                    "speed": speed,
                    "elapsed": now - start_time,
                    "_satsuma_connections": len(threads),
                }, info)  # iptal/duraklatma kancası burada DownloadCancelled fırlatabilir
        except BaseException:
            stop.set()
            for t in threads:
                t.join(timeout=5)
            with lock:
                self._save_state(tmp, total, chunk, set(done_chunks))  # devam edebilmek için
            raise

        if state["forbidden"]:
            self._save_state(tmp, total, chunk, set(done_chunks))  # inenler korunur
            raise ForbiddenError(f"HTTP Error {state['forbidden']}: Forbidden "
                                 f"({len(done_chunks)}/{len(ranges)} parça hazır, kaldığı yerden devam edilecek)")
        if state["error"] is not None or len(done_chunks) < len(ranges):
            self._save_state(tmp, total, chunk, set(done_chunks))
            if not done_chunks:
                raise _Fallback(str(state["error"]))
            raise yt_dlp.utils.DownloadError(_t("Parçalı indirme yarım kaldı: {err}", err=state["error"]))

        _remove(tmp + STATE_SUFFIX)
        self.try_rename(tmp, filename)
        self._hook_progress({
            "status": "finished",
            "downloaded_bytes": total,
            "total_bytes": total,
            "filename": filename,
            "elapsed": time.time() - start_time,
        }, info)
        return True


class SatsumaYDL(yt_dlp.YoutubeDL):
    """Uygun (http/https) indirmeleri parçalı indiriciye yönlendiren YoutubeDL."""

    def dl(self, name, info, subtitle=False, test=False):
        proto = str(info.get("protocol") or "https")
        parallel = (int(self.params.get("_satsuma_connections") or 1) > 1
                    or (isinstance(name, str) and os.path.exists(name + ".part" + STATE_SUFFIX)))
        eligible = (not test and not subtitle and name != "-" and proto in ("http", "https")
                    and info.get("url") and not str(info["url"]).startswith("data:"))
        if eligible and parallel:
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
        elif isinstance(name, str) and os.path.exists(name + ".part" + STATE_SUFFIX):
            # Parçalı indirmenin önceden ayrılmış .part dosyası normal indiriciyi yanıltmasın
            _remove(name + ".part", name + ".part" + STATE_SUFFIX)
        return super().dl(name, info, subtitle, test)
