#!/usr/bin/env python3
"""VOID HARVEST P3e assets: brighter arena floor + dimmer grid, blob eyes that read.

Two measured defects (P3d screenshots, Pillow):
1. Arena floor near-black: arena.png mean 23.3 / median 18, 88.4% pixels
   <40. SS1 mean 38.5 / median 12 / 76% dark. Fix: lift the dark floor
   toward dark purple in the ASSET (tone curve on shadow pixels only),
   dim the cyan grid lines in the asset (they were median lum 128), then
   the runtime overlay in main.js can drop 0.80 -> 0.32 (it only has to
   finish the grid off now, not carry the whole darkening).
2. Blob eyes are HOLES: the eye interiors are alpha-0 pixels (leftover
   RGB ~102,1,102) inside a semi-transparent dark ring + black pupil, so
   in-game the eyes show the dark arena through them — "ungu gelap di
   atas ungu gelap". Fix: flood-fill from the borders through alpha-0
   pixels; the unreachable transparent pixels are the enclosed eye holes
   (same for blob-left/blob-right, whose faces were shifted in P3c) and
   get a hot-magenta vertical-gradient fill at alpha 255. The black
   pupils are opaque already and stay on top. Rim light: the light
   lavender highlight pixels (rim + drips) are brightened x1.35.

Deterministic (PIL/numpy only); writes game/assets/*.png in place.
Run: ~/workspace/imgtools-venv/bin/python tools/make_p3e_assets.py
"""
import os

import numpy as np
from PIL import Image
from collections import deque

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(ROOT, "game", "assets")


def interior_holes(alpha):
    """Boolean mask of alpha==0 pixels NOT reachable from the image border
    (4-connectivity through alpha==0 pixels). Those are enclosed holes."""
    h, w = alpha.shape
    ext = np.zeros((h, w), dtype=bool)
    dq = deque()
    for x in range(w):
        for y in (0, h - 1):
            if alpha[y, x] == 0 and not ext[y, x]:
                ext[y, x] = True
                dq.append((y, x))
    for y in range(h):
        for x in (0, w - 1):
            if alpha[y, x] == 0 and not ext[y, x]:
                ext[y, x] = True
                dq.append((y, x))
    while dq:
        y, x = dq.popleft()
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            ny, nx = y + dy, x + dx
            if 0 <= ny < h and 0 <= nx < w and alpha[ny, nx] == 0 and not ext[ny, nx]:
                ext[ny, nx] = True
                dq.append((ny, nx))
    return (alpha == 0) & (~ext)


def fix_blob(name):
    path = os.path.join(ASSETS, name)
    im = np.array(Image.open(path).convert("RGBA")).astype(np.float64)
    alpha = im[:, :, 3]
    holes = interior_holes(alpha)
    n = int(holes.sum())
    print(f"{name}: interior hole px {n}")
    if n:
        # Hot-magenta vertical gradient fill: brighter at the top of each
        # hole, deeper at the bottom (keeps a hint of shading, still pops).
        ys, xs = np.where(holes)
        y0, y1 = ys.min(), ys.max()
        t = (ys - y0) / max(1, (y1 - y0))  # 0 top -> 1 bottom
        top = np.array([255.0, 96.0, 226.0])     # #ff60e2
        bot = np.array([224.0, 38.0, 186.0])     # #e026ba
        col = top[None, :] * (1 - t)[:, None] + bot[None, :] * t[:, None]
        im[ys, xs, 0:3] = col
        im[ys, xs, 3] = 255.0
    # Rim light: light-lavender highlight pixels (rim + drips), brighten.
    r, g, b = im[:, :, 0], im[:, :, 1], im[:, :, 2]
    lum = 0.2126 * r + 0.7152 * g + 0.0722 * b
    rim = (alpha > 150) & (lum > 95) & (b > r) & (b > g)
    print(f"{name}: rim px brightened {int(rim.sum())}")
    im[:, :, 0:3][rim] = np.clip(im[:, :, 0:3][rim] * 1.35, 0, 255)
    Image.fromarray(np.clip(im, 0, 255).astype(np.uint8), "RGBA").save(path)
    return n


def fix_arena():
    path = os.path.join(ASSETS, "arena.png")
    arr = np.array(Image.open(path).convert("RGB")).astype(np.float64)
    r, g, b = arr[:, :, 0], arr[:, :, 1], arr[:, :, 2]
    lum = 0.2126 * r + 0.7152 * g + 0.0722 * b
    # 1) Dim the cyan grid lines (median lum 128, 1.7% of pixels): scale
    #    to 38% so the lattice drops to a faint teal. Crystals are
    #    brighter (lum > 170) and keep their cores.
    grid = (g > 100) & (b > 100) & (r < 90) & (g > r + 40) & (lum < 170)
    print(f"arena: grid px dimmed {int(grid.sum())} ({grid.mean() * 100:.2f}%)")
    arr[grid] *= 0.38
    # 2) Lift the dark floor toward dark purple: shadow pixels (lum < 88,
    #    not grid, not crystal) move 70% of the way to lum 88, hue kept
    #    by per-channel scaling. Rocks/nebula edges lift with the floor;
    #    bright crystals/nebula (lum >= 88) are untouched.
    r, g, b = arr[:, :, 0], arr[:, :, 1], arr[:, :, 2]
    lum = 0.2126 * r + 0.7152 * g + 0.0722 * b
    shadow = (lum < 88) & (lum > 4) & (~grid)
    target = lum + (88.0 - lum) * 0.70
    scale = np.ones_like(lum)
    # P3e: cap 4.0 (was 3.0) — at 3.0 the darkest floor pixels (lum ~18)
    # could only reach ~54, so the median barely moved between lift
    # strengths; 4.0 lets them reach their target (~67) without touching
    # the bright crystals/nebula.
    scale[shadow] = np.clip(target[shadow] / lum[shadow], 1.0, 4.0)
    arr = np.clip(arr * scale[:, :, None], 0, 255)
    Image.fromarray(arr.astype(np.uint8), "RGB").save(path)
    out = np.array(Image.open(path).convert("L")).astype(float)
    print(f"arena: new mean {out.mean():.1f} median {np.median(out):.0f} "
          f"dark% {(out < 40).mean() * 100:.1f}")


if __name__ == "__main__":
    for name in ["blob.png", "blob-left.png", "blob-right.png"]:
        fix_blob(name)
    fix_arena()
    print("make_p3e_assets done")
