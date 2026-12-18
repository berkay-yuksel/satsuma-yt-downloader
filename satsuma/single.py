"""Tek örnek: uygulama zaten açıksa yeni açılış onu öne getirir (ve bağlantıları ona iletir)."""
from __future__ import annotations

import socket
import threading

PORT = 47815
MAGIC = b"SATSUMA1"


def notify_running(urls: list[str]) -> bool:
    """Çalışan bir örnek varsa ona mesaj gönderir ve True döner."""
    try:
        with socket.create_connection(("127.0.0.1", PORT), timeout=0.6) as s:
            s.sendall(MAGIC + b"\n" + "\n".join(urls).encode("utf-8"))
            s.shutdown(socket.SHUT_WR)
            return s.recv(2) == b"OK"
    except OSError:
        return False


def serve(on_message) -> socket.socket | None:
    """Dinleyici başlatır; on_message(list[str]) her bağlantıda çağrılır (arka plan iş parçacığında)."""
    try:
        srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        srv.bind(("127.0.0.1", PORT))
        srv.listen(4)
    except OSError:
        return None

    def loop():
        while True:
            try:
                conn, _ = srv.accept()
            except OSError:
                return
            with conn:
                try:
                    conn.settimeout(2)
                    data = b""
                    while True:
                        chunk = conn.recv(65536)
                        if not chunk:
                            break
                        data += chunk
                    if data.startswith(MAGIC):
                        conn.sendall(b"OK")
                        lines = data[len(MAGIC):].decode("utf-8", "ignore").split("\n")
                        on_message([x for x in lines if x.strip()])
                except OSError:
                    pass

    threading.Thread(target=loop, daemon=True, name="satsuma-single").start()
    return srv
