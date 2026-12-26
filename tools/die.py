#!/usr/bin/env python3
"""Draw the Substrate chip: a die whose blocks are the site's eight sections, laid
out as on the home page, wire-bonded into its package. Original artwork, after
photographs of a DEC Alpha 21066A (public domain, Wikimedia Commons).

    python3 tools/die.py out.webp [--flat]    # needs numpy and Pillow
"""
import math
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

rng = np.random.default_rng(21066)
W, H = 4200, 2700                       # the chip seen from straight above
DX, DY, DW, DH = 1120, 640, 1960, 1420  # the die inside it
GOLD = (232, 186, 96)
C = dict(gitops="#5cc8c0", k8s="#6cb2f0", containers="#6fcf8e", linux="#f0b44c", cs="#b79af2",
         networking="#f58f7c", python="#9fd36a", tools="#d8c27a")


def rgb(h):
    return np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], float)


def mix(c, f, to=(12, 16, 26)):
    return tuple(int(v) for v in np.clip(np.array(to) + (np.asarray(c, float) - np.array(to)) * f, 0, 255))


def cells(d, x, y, w, h, c, row, lo, hi):
    """Standard-cell logic: rows of gates of uneven width, with metal over them."""
    yy = y
    while yy + row <= y + h:
        xx = x
        dens = rng.uniform(.25, .7)
        while xx < x + w:
            cw = int(rng.integers(lo, hi))
            d.rectangle([xx, yy, min(xx + cw, x + w), yy + row - 3], fill=mix(c, float(np.clip(rng.normal(dens, .16), .12, 1.15))))
            xx += cw + 2
        yy += row
    for _ in range(w * h // 9000):
        ly, lx = int(rng.integers(y, y + h)), int(rng.integers(x, x + w))
        ln = int(rng.exponential(w * .12)) + 20
        d.line([lx, ly, min(lx + ln, x + w), ly], fill=mix(c, rng.uniform(.8, 1.2)), width=2)
        if rng.random() < .5:
            d.line([lx, ly, lx, min(ly + ln // 3, y + h)], fill=mix(c, .95), width=2)


def array(d, x, y, w, h, c, nx, ny, cell, gap=14):
    """Memory: banks of identical cells split by decoder strips."""
    bw, bh = (w - gap * (nx - 1)) / nx, (h - gap * (ny - 1)) / ny
    for i in range(nx):
        for j in range(ny):
            bx, by = x + i * (bw + gap), y + j * (bh + gap)
            tone = rng.uniform(.5, .8)
            d.rectangle([bx, by, bx + bw, by + bh], fill=mix(c, tone * .55))
            for a in np.arange(bx + 3, bx + bw - cell, cell + 2):
                for b in np.arange(by + 3, by + bh - cell, cell + 2):
                    d.rectangle([a, b, a + cell - 1, b + cell - 1], fill=mix(c, tone * rng.uniform(.8, 1.35)))
            d.rectangle([bx, by, bx + bw, by + bh], outline=mix(c, 1.0), width=2)


def bus(d, x, y, w, h, c):
    """Long parallel wires with taps leaving them."""
    d.rectangle([x, y, x + w, y + h], fill=mix(c, .22))
    for a in range(x + 6, x + w - 4, 9):
        d.line([a, y, a, y + h], fill=mix(c, rng.uniform(.45, 1.1)), width=4)
    for _ in range(90):
        b, a = int(rng.integers(y, y + h)), int(rng.integers(x, x + w - 40))
        d.line([a, b, a + int(rng.integers(30, 120)), b], fill=mix(c, 1.15), width=3)


def chip():
    im = Image.new("RGB", (W, H), (30, 38, 62))
    d = ImageDraw.Draw(im)
    # the ceramic, with a little grain
    grain = np.asarray(im, "float32") + rng.normal(0, 3.2, (H, W, 1)).astype("float32") + np.linspace(8, -8, W, dtype="float32")[None, :, None]
    im = Image.fromarray(np.clip(grain, 0, 255).astype("uint8"))
    d = ImageDraw.Draw(im)
    # gold pins, four rows deep on every side
    for r in range(4):
        o = 95 + r * 118
        for x in range(o, W - o + 1, 118):
            for y in (o, H - o):
                pin(d, x, y)
        for y in range(o + 118, H - o - 60, 118):
            for x in (o, W - o):
                pin(d, x, y)
    # the cavity: a stepped shelf, then the floor
    for k, col in ((150, (12, 15, 25)), (138, (52, 63, 98)), (72, (17, 21, 35)), (60, (150, 140, 108))):
        d.rounded_rectangle([DX - 190 - k, DY - 190 - k + 40, DX + DW + 190 + k, DY + DH + 190 + k - 40], 60, fill=col)
    d.rounded_rectangle([DX - 215, DY - 175, DX + DW + 215, DY + DH + 175], 34, fill=(58, 58, 62))
    # bond wires, fanning out from the die to gold fingers
    for side in range(4):
        n = 84 if side < 2 else 60
        for i in range(n):
            t = (i + .5) / n
            if side < 2:
                sy = -1 if side == 0 else 1
                a = (DX + 30 + t * (DW - 60), DY + 12 if side == 0 else DY + DH - 12)
                b = (DX - 130 + t * (DW + 260), a[1] + sy * 150)
                f = [b[0] - 7, min(b[1], b[1] + sy * 62), b[0] + 7, max(b[1], b[1] + sy * 62)]
            else:
                sx = -1 if side == 2 else 1
                a = (DX + 12 if side == 2 else DX + DW - 12, DY + 30 + t * (DH - 60))
                b = (a[0] + sx * 180, DY - 90 + t * (DH + 180))
                f = [min(b[0], b[0] + sx * 74), b[1] - 7, max(b[0], b[0] + sx * 74), b[1] + 7]
            d.rectangle(f, fill=mix(GOLD, rng.uniform(.75, 1.05)))
            d.line([a[0] + 5, a[1] + 7, b[0] + 5, b[1] + 7], fill=(24, 24, 30), width=5)
            d.line([*a, *b], fill=(214, 206, 190), width=5)
    die(d)
    return im


def pin(d, x, y):
    d.ellipse([x - 33, y - 29, x + 41, y + 45], fill=(14, 17, 29))
    for r, f in ((34, .62), (27, .95), (15, .5), (9, 1.25)):
        d.ellipse([x - r, y - r, x + r, y + r], fill=mix(GOLD, f))


def die(d):
    x0, y0, x1, y1 = DX, DY, DX + DW, DY + DH
    d.rectangle([x0 - 10, y0 - 10, x1 + 10, y1 + 10], fill=(10, 12, 20))
    d.rectangle([x0, y0, x1, y1], fill=(38, 34, 44))
    for i in range(84):                 # bond pads
        px = x0 + 30 + (i + .5) / 84 * (DW - 60)
        for py in (y0 + 12, y1 - 12):
            d.rectangle([px - 8, py - 8, px + 8, py + 8], fill=mix(GOLD, 1.0))
    for i in range(60):
        py = y0 + 30 + (i + .5) / 60 * (DH - 60)
        for px in (x0 + 12, x1 - 12):
            d.rectangle([px - 8, py - 8, px + 8, py + 8], fill=mix(GOLD, 1.0))
    x0, y0, x1, y1 = x0 + 40, y0 + 40, x1 - 40, y1 - 40
    d.rectangle([x0, y0, x1, y0 + 34], fill=mix((255, 192, 83), 1.0))  # the surface everything stands on
    for a in range(x0 + 10, x1, 26):
        d.line([a, y0 + 4, a, y0 + 30], fill=mix((255, 192, 83), .7), width=3)
    y0 += 50
    side, col, g = 250, 190, 16
    lx, rx = x0 + side + g, x1 - 2 * col - 2 * g
    lw, lh = rx - lx, (y1 - y0 - 4 * g) // 5
    k = {n: rgb(h) for n, h in C.items()}
    bus(d, x0, y0, side, 4 * lh + 3 * g, k["networking"])
    y = y0
    cells(d, lx, y, lw * 58 // 100, lh, k["gitops"], 17, 8, 62)
    array(d, lx + lw * 58 // 100 + g, y, lw - lw * 58 // 100 - g, lh, k["gitops"], 3, 2, 9)
    y += lh + g
    array(d, lx, y, lw, lh, k["k8s"], 8, 2, 16, 18)
    y += lh + g
    for i in range(6):
        w6 = (lw - 5 * g) // 6
        cells(d, lx + i * (w6 + g), y, w6, lh // 4, k["containers"], 12, 4, 20)
        for j in range(1, 4):
            array(d, lx + i * (w6 + g), y + j * lh // 4 + 4, w6, lh // 4 - 8, k["containers"], 1, 1, 7)
    y += lh + g
    cells(d, lx, y, lw * 30 // 100, lh, k["linux"], 11, 4, 26)
    cells(d, lx + lw * 30 // 100 + g, y, lw - lw * 30 // 100 - g, lh, k["linux"], 21, 10, 90)
    y += lh + g
    array(d, x0, y, lw + side + g, y1 - y, k["cs"], 10, 1, 8, 12)
    for n, cx in (("python", rx + g), ("tools", rx + g + col + g)):
        cells(d, cx, y0, col, (y1 - y0) * 45 // 100, k[n], 14, 6, 46)
        array(d, cx, y0 + (y1 - y0) * 45 // 100 + g, col, y1 - y0 - (y1 - y0) * 45 // 100 - g, k[n], 2, 6, 10)


def shine(im):
    """Thin-film colour and a band of light across the die, as polished silicon has."""
    a = np.asarray(im, "float32") / 255
    yy, xx = np.mgrid[0:H, 0:W].astype("float32")
    t = (xx * .8 + yy) / 900
    film = np.stack([np.sin(t), np.sin(t + 2.1), np.sin(t + 4.2)], -1) * .09
    band = np.exp(-(((xx - .9 * yy) - 1250) / 420) ** 2)[..., None] * .34
    inside = np.zeros((H, W, 1), "float32")
    inside[DY:DY + DH, DX:DX + DW] = 1
    a = a * (1 + inside * (film * 1.6 + band)) + inside * band * .07
    return Image.fromarray((np.clip(a, 0, 1) * 255).astype("uint8"))


def tilt(im, size=(2400, 1200)):
    """Look at it from above and to one side, with the far edge out of focus."""
    w, h = size
    quad = [(-250, 60), (2160, -560), (2960, 1010), (290, 2010)]  # where the chip's corners land
    m, v = [], []
    for (x, y), (X, Y) in zip(quad, [(0, 0), (W, 0), (W, H), (0, H)]):
        m += [[x, y, 1, 0, 0, 0, -X * x, -X * y], [0, 0, 0, x, y, 1, -Y * x, -Y * y]]
        v += [X, Y]
    out = im.filter(ImageFilter.GaussianBlur(.8)).transform(size, Image.Transform.PERSPECTIVE, tuple(np.linalg.solve(np.array(m, float), v)), Image.Resampling.BICUBIC, fillcolor=(30, 38, 62))
    yy, xx = np.mgrid[0:h, 0:w].astype("float32")
    dist = np.hypot((xx - w * .5) / w, (yy - h * .52) / h * .75)
    a = np.asarray(out, "float32")
    soft = np.asarray(out.filter(ImageFilter.GaussianBlur(9)), "float32")
    f = np.clip((dist - .26) / .3, 0, 1)[..., None]
    a = (a * (1 - f) + soft * f) * (1.14 - 1.35 * np.clip(dist - .12, 0, 1) ** 1.1)[..., None]
    glow = np.asarray(Image.fromarray(np.clip((a - 165) * 1.6, 0, 255).astype("uint8")).filter(ImageFilter.GaussianBlur(14)), "float32")
    return Image.fromarray(np.clip(a + glow * .4, 0, 255).astype("uint8"))


if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1].startswith("-"):
        sys.exit(__doc__)
    art = shine(chip())
    (art if "--flat" in sys.argv else tilt(art)).save(sys.argv[1], quality=86)
