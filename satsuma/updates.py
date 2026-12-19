"""GitHub Releases üzerinden yeni sürüm denetimi."""
from __future__ import annotations

import json
import re
import urllib.request

from .version import GITHUB_REPO, RELEASES_URL, __version__

API = f"https://api.github.com/repos/{GITHUB_REPO}/releases/latest"


def parse(v: str) -> tuple:
    nums = re.findall(r"\d+", v or "")
    return tuple(int(x) for x in (nums + ["0", "0", "0"])[:3])


def check(timeout: float = 8) -> dict | None:
    """Daha yeni bir sürüm varsa {'version', 'url', 'notes', 'setup_url'} döner, yoksa None.
    Ağ hatasında istisna fırlatır."""
    req = urllib.request.Request(API, headers={"Accept": "application/vnd.github+json",
                                               "User-Agent": f"Satsuma/{__version__}"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        data = json.load(r)
    tag = data.get("tag_name") or ""
    if data.get("draft") or data.get("prerelease") or parse(tag) <= parse(__version__):
        return None
    setup = next((a.get("browser_download_url") for a in data.get("assets") or []
                  if str(a.get("name", "")).lower().endswith(".exe")), None)
    return {"version": tag.lstrip("v"), "url": data.get("html_url") or RELEASES_URL,
            "notes": (data.get("body") or "")[:600], "setup_url": setup}
