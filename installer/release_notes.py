#!/usr/bin/env python3
"""CHANGELOG.md'den geçerli sürümün bölümünü çıkarıp GitHub Release metni üretir."""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from satsuma.version import REPO_URL, __version__  # noqa: E402

text = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
m = re.search(rf"^## \[{re.escape(__version__)}\][^\n]*\n(.*?)(?=^## \[|\Z)", text, re.S | re.M)
body = m.group(1).strip() if m else "Ayrıntılar için CHANGELOG.md dosyasına bakın."

print(f"""## 🍊 Satsuma {__version__}

**İndir:** aşağıdaki *Assets* bölümünden `Satsuma-{__version__}-Windows-x64-Setup.exe` dosyasını indirip çalıştırın.
Python ya da başka bir şey kurmanıza gerek yok. Yönetici izni istemez.

> Kurulum dosyası dijital imzalı değil; Windows uyarı verirse **Ek bilgi › Yine de çalıştır**.

{body}

---
SHA-256 doğrulaması için `Satsuma-{__version__}-Windows-x64-Setup.exe.sha256` dosyasına bakın.
Sorun mu var? → {REPO_URL}/issues
""")
