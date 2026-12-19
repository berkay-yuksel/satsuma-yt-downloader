"""Satsuma logosu — kod ile çizilen mandalina (dış dosya gerektirmez)."""
from __future__ import annotations

import math
from functools import lru_cache

from PIL import Image, ImageChops, ImageDraw, ImageFilter

_BASE = 1024


def _lerp(a, b, t):
    return tuple(int(round(x + (y - x) * t)) for x, y in zip(a, b))


def _radial(size, center, radius, stops):
    """Basit radyal degrade (stops: [(t, rgb), ...])."""
    w, h = size
    small = (w // 4, h // 4)
    img = Image.new("RGB", small)
    px = img.load()
    cx, cy = center[0] / 4, center[1] / 4
    r = radius / 4
    for y in range(small[1]):
        for x in range(small[0]):
            t = min(math.hypot(x - cx, y - cy) / r, 1.0)
            for (t0, c0), (t1, c1) in zip(stops, stops[1:]):
                if t <= t1:
                    px[x, y] = _lerp(c0, c1, (t - t0) / max(t1 - t0, 1e-6))
                    break
            else:
                px[x, y] = stops[-1][1]
    return img.resize(size, Image.BICUBIC)


def _leaf(length, width, color, vein):
    img = Image.new("RGBA", (length, width), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    pts = []
    for i in range(0, 181, 4):  # badem/yaprak biçimi: iki yay
        a = math.radians(i)
        x = (1 - math.cos(a)) / 2 * (length - 1)
        y = width / 2 - math.sin(a) ** 1.25 * (width / 2 - 2)
        pts.append((x, y))
    for i in range(180, -1, -4):
        a = math.radians(i)
        x = (1 - math.cos(a)) / 2 * (length - 1)
        y = width / 2 + math.sin(a) ** 1.25 * (width / 2 - 2)
        pts.append((x, y))
    d.polygon(pts, fill=color)
    d.line([(length * 0.06, width / 2), (length * 0.9, width / 2)], fill=vein, width=max(2, width // 14))
    return img


@lru_cache(maxsize=8)
def make_logo(size: int = 256, arrow: bool = True) -> Image.Image:
    S = _BASE
    canvas = Image.new("RGBA", (S, S), (0, 0, 0, 0))

    # gövde: hafif basık mandalina
    bx0, by0, bx1, by1 = 92, 196, 932, 960
    body_mask = Image.new("L", (S, S), 0)
    ImageDraw.Draw(body_mask).ellipse((bx0, by0, bx1, by1), fill=255)

    grad = _radial((S, S), (390, 430), 640, [
        (0.0, (255, 196, 92)),
        (0.35, (255, 152, 38)),
        (0.75, (244, 112, 16)),
        (1.0, (214, 82, 8)),
    ])
    body = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    body.paste(grad, (0, 0), body_mask)

    # kabuk gözenekleri
    pores = Image.new("L", (S, S), 0)
    pd = ImageDraw.Draw(pores)
    import random
    rnd = random.Random(7)
    for _ in range(420):
        x, y = rnd.randint(bx0, bx1), rnd.randint(by0, by1)
        r = rnd.choice((3, 4, 5))
        pd.ellipse((x - r, y - r, x + r, y + r), fill=38)
    pores = ImageChops.multiply(pores, body_mask).filter(ImageFilter.GaussianBlur(1.5))
    body.alpha_composite(Image.merge("RGBA", (*Image.new("RGB", (S, S), (170, 60, 0)).split(), pores)))

    # parlama
    shine = Image.new("L", (S, S), 0)
    ImageDraw.Draw(shine).ellipse((230, 300, 470, 470), fill=150)
    shine = shine.filter(ImageFilter.GaussianBlur(40))
    shine = ImageChops.multiply(shine, body_mask)
    body.alpha_composite(Image.merge("RGBA", (*Image.new("RGB", (S, S), (255, 245, 220)).split(), shine)))

    # gölge
    shadow = Image.new("L", (S, S), 0)
    ImageDraw.Draw(shadow).ellipse((bx0 + 40, by0 + 60, bx1 + 10, by1 + 24), fill=90)
    shadow = shadow.filter(ImageFilter.GaussianBlur(28))
    canvas.alpha_composite(Image.merge("RGBA", (*Image.new("RGB", (S, S), (60, 20, 0)).split(), shadow)))
    canvas.alpha_composite(body)

    # sap çukuru + sap
    d = ImageDraw.Draw(canvas)
    d.ellipse((470, 208, 556, 252), fill=(196, 84, 10, 255))
    d.rounded_rectangle((494, 150, 528, 236), radius=16, fill=(92, 62, 30, 255))

    # yaprak
    leaf = _leaf(380, 170, (70, 168, 72, 255), (38, 120, 50, 255))
    leaf = leaf.rotate(28, resample=Image.BICUBIC, expand=True)
    canvas.alpha_composite(leaf, (500, 34))

    # kıvrımlı ok: gövdenin sağ kenarını içeriden takip ederek aşağı iner
    if arrow:
        cx, cy = (bx0 + bx1) / 2, (by0 + by1) / 2
        rx, ry = (bx1 - bx0) / 2 - 108, (by1 - by0) / 2 - 104
        a0, a1 = math.radians(-46), math.radians(40)
        steps = 400
        pts = [(cx + rx * math.cos(a0 + (a1 - a0) * i / steps), cy + ry * math.sin(a0 + (a1 - a0) * i / steps))
               for i in range(steps + 1)]
        ex, ey = pts[-1]
        tx, ty = -rx * math.sin(a1), ry * math.cos(a1)          # uçtaki teğet (aşağı-sola)
        tl = math.hypot(tx, ty)
        tx, ty = tx / tl, ty / tl
        nx, ny = -ty, tx
        width, head_len, head_w = 60, 132, 100
        shaft = [p for p in pts if (p[0] - ex) * tx + (p[1] - ey) * ty < -head_len * 0.35]
        ar = Image.new("RGBA", (S, S), (0, 0, 0, 0))
        ad = ImageDraw.Draw(ar)
        white = (255, 255, 255, 255)
        r = width / 2
        for sx, sy in shaft:  # pürüzsüz, yuvarlak uçlu gövde
            ad.ellipse((sx - r, sy - r, sx + r, sy + r), fill=white)
        base_x, base_y = ex - tx * head_len * 0.45, ey - ty * head_len * 0.45
        tip = (ex + tx * head_len * 0.55, ey + ty * head_len * 0.55)
        left = (base_x + nx * head_w, base_y + ny * head_w)
        right = (base_x - nx * head_w, base_y - ny * head_w)
        ad.polygon([tip, left, right], fill=white)
        # ok ucunun köşelerini hafifçe yumuşat
        ar = ar.filter(ImageFilter.GaussianBlur(0.8))
        sh = ar.split()[3].filter(ImageFilter.GaussianBlur(16)).point(lambda v: v * 0.38)
        canvas.alpha_composite(Image.merge("RGBA", (*Image.new("RGB", (S, S), (150, 50, 0)).split(), sh)), (6, 12))
        canvas.alpha_composite(ar)

    return canvas.resize((size, size), Image.LANCZOS)


def save_assets(folder) -> dict:
    """PNG, ICO ve (mümkünse) ICNS dosyalarını üretir."""
    from pathlib import Path
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    big = make_logo(512)
    out = {"png": folder / "satsuma.png", "ico": folder / "satsuma.ico", "icns": folder / "satsuma.icns"}
    big.save(out["png"])
    big.save(out["ico"], sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
    try:
        big.save(out["icns"])
    except Exception:
        out.pop("icns")
    return out
