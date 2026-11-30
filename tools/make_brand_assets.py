"""Generate supperddns brand assets (logo.png / favicon.ico).

Pure Pillow drawing, no external SVG renderer required:
    python tools/make_brand_assets.py
Outputs:
    myddns/static/logo.png      512x512 in-app logo
    myddns/favicon.ico          multi-size icon 16/32/48/64/128/256
"""

import math
import os

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PKG = os.path.join(ROOT, "myddns")
STATIC = os.path.join(PKG, "static")

SS = 4                 # supersampling factor
SIZE = 512             # final size
W = SIZE * SS
FONT = r"C:\Windows\Fonts\segoeuib.ttf"

NAVY = (30, 58, 138)
BLUE = (37, 99, 235)
CYAN = (34, 211, 238)


def lerp(a, b, t):
    return tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3))


def gradient_tile(size):
    """Diagonal linear gradient background."""
    img = Image.new("RGB", (size, size))
    px = img.load()
    for y in range(size):
        for x in range(size):
            t = (x / size * 0.62 + y / size * 0.38)
            if t < 0.55:
                c = lerp(NAVY, BLUE, t / 0.55)
            else:
                c = lerp(BLUE, CYAN, (t - 0.55) / 0.45)
            px[x, y] = c
    return img


def rounded_mask(size, radius):
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, size - 1, size - 1], radius=radius, fill=255)
    return mask


def build():
    tile = gradient_tile(W).convert("RGBA")

    # Inner thin stroke + top-right highlight for depth
    overlay = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    d = ImageDraw.Draw(overlay)
    c = W / 2
    d.ellipse([c - 176 * SS, c - 176 * SS, c + 176 * SS, c + 176 * SS],
              outline=(255, 255, 255, 26), width=2 * SS)
    glow = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    ImageDraw.Draw(glow).ellipse([W * 0.42, -W * 0.38, W * 1.32, W * 0.52],
                                 fill=(255, 255, 255, 26))
    overlay = Image.alpha_composite(overlay, glow)
    tile = Image.alpha_composite(tile, overlay)

    # Letter S
    text_layer = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    td = ImageDraw.Draw(text_layer)
    font = ImageFont.truetype(FONT, 300 * SS)
    bbox = td.textbbox((0, 0), "S", font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    # Optical centering: shift left to balance the orbit arc on the right
    x = (W - tw) / 2 - bbox[0] - 14 * SS
    y = (W - th) / 2 - bbox[1] - 4 * SS
    td.text((x, y), "S", font=font, fill=(255, 255, 255, 255))
    tile = Image.alpha_composite(tile, text_layer)

    # Orbit arc + endpoint: continuous IP synchronization
    ring = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    rd = ImageDraw.Draw(ring)
    box = [c - 172 * SS, c - 172 * SS, c + 172 * SS, c + 172 * SS]
    rd.arc(box, start=226, end=344, fill=(224, 247, 255, 235), width=11 * SS)
    end = math.radians(-16)  # PIL: 0 degree points right, angles grow clockwise
    ex = c + 172 * SS * math.cos(end)
    ey = c + 172 * SS * math.sin(end)
    r = 12 * SS
    rd.ellipse([ex - r, ey - r, ex + r, ey + r], fill=(224, 247, 255, 245))
    tile = Image.alpha_composite(tile, ring)

    tile.putalpha(rounded_mask(W, 108 * SS))
    logo = tile.resize((SIZE, SIZE), Image.LANCZOS)
    logo.save(os.path.join(STATIC, "logo.png"), optimize=True)

    # favicon: the orbit arc blurs at small size, keep the S only
    base = gradient_tile(W).convert("RGBA")
    fl = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    fd = ImageDraw.Draw(fl)
    ffont = ImageFont.truetype(FONT, 330 * SS)
    fb = fd.textbbox((0, 0), "S", font=ffont)
    fw, fh = fb[2] - fb[0], fb[3] - fb[1]
    fd.text(((W - fw) / 2 - fb[0], (W - fh) / 2 - fb[1] - 4 * SS), "S",
            font=ffont, fill=(255, 255, 255, 255))
    base = Image.alpha_composite(base, fl)
    base.putalpha(rounded_mask(W, 120 * SS))
    small = base.resize((256, 256), Image.LANCZOS)
    small.save(os.path.join(PKG, "favicon.ico"),
               sizes=[(256, 256), (128, 128), (64, 64), (48, 48), (32, 32), (16, 16)])


if __name__ == "__main__":
    build()
    print("done")
