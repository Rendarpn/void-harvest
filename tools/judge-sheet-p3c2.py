#!/usr/bin/env python3
"""VOID HARVEST P3c-2 evidence: 300px proofs + judge sheet, same layout as P2.
- N-300px.jpg: each screenshot resized to 300px wide (300x169), JPEG q82.
- judge-sheet-p3c2.jpg: 1280x800 canvas, SS1 large (768x432) on top, the
  other three as 384x216 cells below — the P2 sheet layout."""
import os
from PIL import Image

ROOT = os.path.expanduser("~/workspace/makefun/void-harvest/repo")
SHOTS = os.path.join(ROOT, "screenshots")
OUT = os.path.join(ROOT, "docs", "evidence", "p3c2")
os.makedirs(OUT, exist_ok=True)

names = ["1-combat.jpg", "2-levelup.jpg", "3-boss.jpg", "4-gameover.jpg"]
imgs = []
for i, name in enumerate(names, 1):
    im = Image.open(os.path.join(SHOTS, name)).convert("RGB")
    assert im.size == (1280, 720), (name, im.size)
    small = im.resize((300, 169), Image.LANCZOS)
    small.save(os.path.join(OUT, f"{i}-300px.jpg"), "JPEG", quality=82, optimize=True)
    print(f"{i}-300px.jpg", os.path.getsize(os.path.join(OUT, f"{i}-300px.jpg")), "bytes")
    imgs.append(im)

sheet = Image.new("RGB", (1280, 800), (13, 6, 24))
sheet.paste(imgs[0].resize((768, 432), Image.LANCZOS), (256, 8))
for j, im in enumerate(imgs[1:]):
    sheet.paste(im.resize((384, 216), Image.LANCZOS), (16 + j * 432, 520))
sheet.save(os.path.join(OUT, "judge-sheet-p3c2.jpg"), "JPEG", quality=88, optimize=True)
print("judge-sheet-p3c2.jpg", os.path.getsize(os.path.join(OUT, "judge-sheet-p3c2.jpg")), "bytes")
print("judge-sheet-p3c2 done")
