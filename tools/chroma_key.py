#!/usr/bin/env python3
"""VOID HARVEST asset pipeline: chroma-key magenta #FF00FF to transparent,
slice sprite sheets into individual PNGs, convert arena background to PNG.

Usage: python3 tools/chroma_key.py
Input : tools/raw/*.webp (generated sprite sheets + arena background)
Output: game/assets/*.png (transparent sprites + arena.png)
"""
import os
from PIL import Image
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "tools", "raw")
OUT = os.path.join(ROOT, "game", "assets")

MAGENTA = np.array([255, 0, 255], dtype=np.float32)


def chroma_key(img, lo=48.0, hi=140.0):
    """Return RGBA image with magenta keyed out (soft edge between lo/hi)."""
    arr = np.asarray(img.convert("RGB")).astype(np.float32)
    dist = np.sqrt(((arr - MAGENTA) ** 2).sum(axis=2))
    alpha = np.clip((dist - lo) / (hi - lo), 0.0, 1.0) * 255.0
    # Despill: pull residual magenta out of semi-transparent edge pixels.
    r = arr[:, :, 0]
    g = arr[:, :, 1]
    b = arr[:, :, 2]
    spill = np.minimum(r, b) - g  # magenta-ish excess over green
    fix = np.clip(spill, 0, None)
    arr[:, :, 0] = np.clip(r - fix * 0.6, 0, 255)
    arr[:, :, 2] = np.clip(b - fix * 0.6, 0, 255)
    rgba = np.dstack([arr.astype(np.uint8), alpha.astype(np.uint8)])
    return Image.fromarray(rgba, "RGBA")


def trim(img, pad=4):
    """Crop to the non-transparent bounding box plus padding."""
    bbox = img.getbbox()
    if bbox is None:
        return img
    x0 = max(0, bbox[0] - pad)
    y0 = max(0, bbox[1] - pad)
    x1 = min(img.width, bbox[2] + pad)
    y1 = min(img.height, bbox[3] + pad)
    return img.crop((x0, y0, x1, y1))


def slice_sheet(path, cols, rows, names, outdir):
    img = Image.open(path)
    w, h = img.size
    cw, ch = w // cols, h // rows
    print(f"{os.path.basename(path)}: {w}x{h} -> cell {cw}x{ch}")
    for idx, name in enumerate(names):
        col, row = idx % cols, idx // cols
        inset = 6  # guard against neighbor-cell bleed at grid seams
        cell = img.crop((col * cw + inset, row * ch + inset,
                         (col + 1) * cw - inset, (row + 1) * ch - inset))
        keyed = trim(chroma_key(cell))
        out = os.path.join(outdir, name + ".png")
        keyed.save(out, optimize=True)
        print(f"  {name}.png {keyed.size}")


def main():
    os.makedirs(OUT, exist_ok=True)
    raw_files = {f: os.path.join(RAW, f) for f in os.listdir(RAW)
                 if f.lower().endswith((".webp", ".png", ".jpg", ".jpeg"))}
    arena = next(p for f, p in raw_files.items() if "arena-bg" in f)
    sheet_a = next(p for f, p in raw_files.items() if "sprites-a" in f)
    sheet_b = next(p for f, p in raw_files.items() if "sprites-b" in f)
    icons = next((p for f, p in raw_files.items() if "icons" in f), None)
    card = next((p for f, p in raw_files.items() if "cardframe" in f), None)

    # Arena background: straight convert, resize to 1280x720 if needed.
    bg = Image.open(arena).convert("RGB")
    if bg.size != (1280, 720):
        bg = bg.resize((1280, 720), Image.LANCZOS)
    bg.save(os.path.join(OUT, "arena.png"), optimize=True)
    print(f"arena.png {bg.size}")

    # Sheet A: 4x4 grid.
    names_a = [
        "hero-down", "hero-up", "hero-left", "hero-right",
        "blob", "spitter", "dasher", "brute",
        "spiker", "ghost", "charger", "healer",
        "splitter", "wisp", "elite", "boss",
    ]
    slice_sheet(sheet_a, 4, 4, names_a, OUT)

    # Sheet B: 4x2 grid.
    names_b = ["gem", "coin", "chest", "glow", "slash", "bolt", "orb", "crown"]
    slice_sheet(sheet_b, 4, 2, names_b, OUT)

    if icons:
        names_c = [
            "icon-scythe", "icon-wand", "icon-blaze", "icon-frost",
            "icon-storm", "icon-orbit", "icon-ember", "icon-missile",
            "icon-heart", "icon-boots", "icon-magnet", "icon-tome",
            "icon-clover", "icon-moon", "icon-sun", "icon-star",
        ]
        slice_sheet(icons, 4, 4, names_c, OUT)

    if card:
        frame = trim(chroma_key(Image.open(card)))
        frame.save(os.path.join(OUT, "cardframe.png"), optimize=True)
        print(f"cardframe.png {frame.size}")
    print("done.")


if __name__ == "__main__":
    main()
