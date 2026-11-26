"""Builds assets/icon.ico and assets/icon.png (three neon claw marks, palette of the app).

Run:  .venv\\Scripts\\python.exe tools\\make_icon.py
"""
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets"
S = 1024  # master size

BG_TOP, BG_BOTTOM = (42, 29, 58), (21, 12, 30)      # #2a1d3a -> #150c1e
BORDER = (83, 50, 113)                              # #533271
NEON, MAGENTA = (205, 125, 255), (233, 134, 255)    # #cd7dff, #e986ff

# Claw strokes on a 32-unit grid (same as the #i-mark symbol in ui/index.html)
CLAWS = [((7.75, 25.5), (15.25, 5.0)), ((13.25, 26.5), (20.75, 6.0)), ((18.75, 27.0), (24.25, 12.0))]


def gradient(size, top, bottom, diagonal=False):
    w, h = size
    g = Image.new("RGB", (w, h))
    px = g.load()
    for y in range(h):
        for x in range(w):
            t = ((x + y) / (w + h)) if diagonal else (y / h)
            px[x, y] = tuple(round(a + (b - a) * t) for a, b in zip(top, bottom))
    return g


def build() -> Image.Image:
    small = 256  # gradients are computed small and scaled up (fast, smooth)
    radius = int(S * 0.22)

    tile = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    shape = Image.new("L", (S, S), 0)
    ImageDraw.Draw(shape).rounded_rectangle((0, 0, S - 1, S - 1), radius=radius, fill=255)
    bg = gradient((small, small), BG_TOP, BG_BOTTOM).resize((S, S), Image.BICUBIC)
    tile.paste(bg, (0, 0), shape)

    border = Image.new("L", (S, S), 0)
    bw = int(S * 0.018)
    d = ImageDraw.Draw(border)
    d.rounded_rectangle((0, 0, S - 1, S - 1), radius=radius, fill=255)
    d.rounded_rectangle((bw, bw, S - 1 - bw, S - 1 - bw), radius=radius - bw, fill=0)
    tile.paste(Image.new("RGB", (S, S), BORDER), (0, 0), border)

    # claw mask: tapered slashes (sharp at both ends, widest a bit below the top)
    unit = S / 32
    width = S * 0.105
    claws = Image.new("L", (S, S), 0)
    d = ImageDraw.Draw(claws)
    for (x1, y1), (x2, y2) in CLAWS:
        ax, ay, bx, by = x1 * unit, y1 * unit, x2 * unit, y2 * unit
        length = ((bx - ax) ** 2 + (by - ay) ** 2) ** 0.5
        nx, ny = -(by - ay) / length, (bx - ax) / length  # unit normal
        left, right = [], []
        steps = 64
        for i in range(steps + 1):
            t = i / steps
            w = width / 2 * (math.sin(math.pi * t ** 0.8) ** 0.7)
            px, py = ax + (bx - ax) * t, ay + (by - ay) * t
            left.append((px + nx * w, py + ny * w))
            right.append((px - nx * w, py - ny * w))
        d.polygon(left + right[::-1], fill=255)

    # glow
    glow = claws.filter(ImageFilter.GaussianBlur(S * 0.035)).point(lambda v: int(v * 0.85))
    glow_layer = Image.new("RGBA", (S, S), NEON + (0,))
    glow_layer.putalpha(Image.composite(glow, Image.new("L", (S, S), 0), shape))
    tile = Image.alpha_composite(tile, glow_layer)

    # neon strokes
    neon = gradient((small, small), NEON, MAGENTA, diagonal=True).resize((S, S), Image.BICUBIC)
    tile.paste(neon, (0, 0), claws)
    return tile


def main():
    OUT.mkdir(exist_ok=True)
    master = build()
    master.resize((512, 512), Image.LANCZOS).save(OUT / "icon.png")
    sizes = [(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)]
    master.resize((256, 256), Image.LANCZOS).save(OUT / "icon.ico", sizes=sizes)
    print("assets/icon.ico und assets/icon.png erstellt")


if __name__ == "__main__":
    main()
