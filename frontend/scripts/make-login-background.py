"""Draws the sign-in background: an office skyline at dusk, blurred out of focus,
in the navy of the app. Generated rather than downloaded, so it carries no licence.

    python frontend/scripts/make-login-background.py   -> frontend/src/assets/login-background.jpg
"""
from __future__ import annotations

import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

W, H = 1920, 1080
OUT = Path(__file__).resolve().parent.parent / "src" / "assets" / "login-background.jpg"
rng = random.Random(20261203)


def lerp(a, b, t):
    return tuple(round(x + (y - x) * t) for x, y in zip(a, b))


# sky: deep navy at the top, a pale haze over the horizon
img = Image.new("RGB", (W, H))
sky = ImageDraw.Draw(img)
stops = [(0.0, (12, 30, 52)), (0.45, (31, 64, 98)), (0.72, (92, 128, 160)), (1.0, (150, 172, 192))]
for y in range(H):
    t = y / (H - 1)
    for (t0, c0), (t1, c1) in zip(stops, stops[1:]):
        if t0 <= t <= t1:
            sky.line([(0, y), (W, y)], fill=lerp(c0, c1, (t - t0) / (t1 - t0)))
            break

# three rows of towers, the far ones lighter (aerial perspective)
layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
draw = ImageDraw.Draw(layer)
rows = [  # (base colour, min h, max h, min w, max w, window alpha)
    ((70, 100, 132), 260, 520, 70, 150, 50),
    ((38, 64, 94), 320, 700, 90, 190, 80),
    ((18, 38, 62), 380, 820, 120, 240, 110),
]
for base, hmin, hmax, wmin, wmax, wa in rows:
    x = -rng.randint(0, 80)
    while x < W:
        w = rng.randint(wmin, wmax)
        h = rng.randint(hmin, hmax)
        top = H - h
        draw.rectangle([x, top, x + w, H], fill=base + (255,))
        # lit windows: a regular grid, about a third of them on
        for wy in range(top + 18, H - 20, 26):
            for wx in range(x + 10, x + w - 14, 20):
                if rng.random() < 0.34:
                    warm = rng.random() < 0.7
                    colour = (255, 226, 170) if warm else (210, 232, 255)
                    draw.rectangle([wx, wy, wx + 9, wy + 13], fill=colour + (wa,))
        x += w + rng.randint(4, 30)
img.paste(layer, (0, 0), layer)

# out of focus, then a few soft lights in front
img = img.filter(ImageFilter.GaussianBlur(16))
glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
gd = ImageDraw.Draw(glow)
for _ in range(26):
    r = rng.randint(18, 70)
    cx, cy = rng.randint(0, W), rng.randint(int(H * 0.45), H)
    gd.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(255, 220, 160, rng.randint(25, 60)))
glow = glow.filter(ImageFilter.GaussianBlur(20))
img = Image.alpha_composite(img.convert("RGBA"), glow).convert("RGB")

OUT.parent.mkdir(parents=True, exist_ok=True)
img.save(OUT, "JPEG", quality=78, optimize=True, progressive=True)
print(OUT, OUT.stat().st_size // 1024, "KB")
