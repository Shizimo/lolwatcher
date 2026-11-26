"""Builds the installer artwork in the palette of the app (build/installer/*.png).

Run:  .venv\\Scripts\\python.exe tools\\make_installer_art.py
"""
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "build" / "installer"

BG = (21, 12, 30)            # #150c1e
VIOLET = (83, 50, 113)       # #533271
NEON = (205, 125, 255)       # #cd7dff
MAGENTA = (233, 134, 255)    # #e986ff


def claw_mask(size, strokes, width):
    """Tapered claw slashes on an L-mask. strokes = [((x1,y1),(x2,y2)), ...] in px."""
    m = Image.new("L", size, 0)
    d = ImageDraw.Draw(m)
    for (ax, ay), (bx, by) in strokes:
        length = math.hypot(bx - ax, by - ay)
        nx, ny = -(by - ay) / length, (bx - ax) / length
        left, right = [], []
        for i in range(65):
            t = i / 64
            w = width / 2 * (math.sin(math.pi * t ** 0.8) ** 0.7)
            px, py = ax + (bx - ax) * t, ay + (by - ay) * t
            left.append((px + nx * w, py + ny * w))
            right.append((px - nx * w, py - ny * w))
        d.polygon(left + right[::-1], fill=255)
    return m


def background(w=1200, h=920):
    img = Image.new("RGB", (w, h), BG)
    # soft violet glow, top left (like the app window)
    glow = Image.new("L", (w, h), 0)
    ImageDraw.Draw(glow).ellipse((-w * 0.35, -h * 0.55, w * 0.75, h * 0.45), fill=255)
    glow = glow.filter(ImageFilter.GaussianBlur(w * 0.12)).point(lambda v: int(v * 0.55))
    img.paste(Image.new("RGB", (w, h), VIOLET), (0, 0), glow)
    # claw marks bottom right, faint with a little bloom
    s = w / 1200
    strokes = [((860 * s, 900 * s), (1050 * s, 330 * s)),
               ((960 * s, 915 * s), (1150 * s, 360 * s)),
               ((1060 * s, 925 * s), (1215 * s, 480 * s))]
    mask = claw_mask((w, h), strokes, 46 * s)
    bloom = mask.filter(ImageFilter.GaussianBlur(18 * s)).point(lambda v: int(v * 0.18))
    img.paste(Image.new("RGB", (w, h), NEON), (0, 0), bloom)
    img.paste(Image.new("RGB", (w, h), MAGENTA), (0, 0), mask.point(lambda v: int(v * 0.10)))
    return img


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    background().save(OUT / "back.png")
    icon = Image.open(ROOT / "assets" / "icon.png")
    icon.resize((116, 116), Image.LANCZOS).save(OUT / "small.png")
    print("build/installer/back.png und small.png erstellt")


if __name__ == "__main__":
    main()
