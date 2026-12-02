#!/usr/bin/env python3
"""VOID HARVEST P3h evidence: 300px proofs + judge sheet + TRUE judge-size
sheet, all in the NEW order (boss cover first).
- N-300px.jpg: each screenshot resized to 300px wide (300x169), JPEG q82.
- judge-sheet-p3h.jpg: 1280x800 canvas, cover (1-boss.jpg) large (768x432)
  on top, the other three as 384x216 cells below — the P2/P3e sheet layout.
- judge-768.jpg: the TRUE judge-size sheet, 768px wide: cover 768x432 on
  top, the other three as 250x141 cells below (768x581 total) — the size
  the jury actually sees. Layout mirrors the coordinator-made P3e
  judge-768.jpg (768x581).
- cell-N-250.jpg: each 250x141 judge cell on its own, for luminance
  measurement in the note.
Also prints full-size + cell luminance for all four shots."""
import os
from PIL import Image

ROOT = os.path.expanduser("~/workspace/makefun/void-harvest/repo")
SHOTS = os.path.join(ROOT, "screenshots")
OUT = os.path.join(ROOT, "docs", "evidence", "p3h")
os.makedirs(OUT, exist_ok=True)

# NEW order: boss is the cover now (cover swap, byte-identical files).
names = ["1-boss.jpg", "2-levelup.jpg", "3-combat.jpg", "4-gameover.jpg"]
imgs = []
for i, name in enumerate(names, 1):
    im = Image.open(os.path.join(SHOTS, name)).convert("RGB")
    assert im.size == (1280, 720), (name, im.size)
    small = im.resize((300, 169), Image.LANCZOS)
    small.save(os.path.join(OUT, f"{i}-300px.jpg"), "JPEG", quality=82, optimize=True)
    print(f"{i}-300px.jpg", os.path.getsize(os.path.join(OUT, f"{i}-300px.jpg")), "bytes")
    cell = im.resize((250, 141), Image.LANCZOS)
    cell.save(os.path.join(OUT, f"cell-{i}-250.jpg"), "JPEG", quality=82, optimize=True)
    imgs.append(im)

sheet = Image.new("RGB", (1280, 800), (13, 6, 24))
sheet.paste(imgs[0].resize((768, 432), Image.LANCZOS), (256, 8))
for j, im in enumerate(imgs[1:]):
    sheet.paste(im.resize((384, 216), Image.LANCZOS), (16 + j * 432, 520))
sheet.save(os.path.join(OUT, "judge-sheet-p3h.jpg"), "JPEG", quality=88, optimize=True)
print("judge-sheet-p3h.jpg", os.path.getsize(os.path.join(OUT, "judge-sheet-p3h.jpg")), "bytes")

# True judge-size sheet: 768 wide; cover 768x432 + 3 cells 250x141.
j768 = Image.new("RGB", (768, 581), (13, 6, 24))
j768.paste(imgs[0].resize((768, 432), Image.LANCZOS), (0, 0))
for j, im in enumerate(imgs[1:]):
    j768.paste(im.resize((250, 141), Image.LANCZOS), (j * 259, 440))
j768.save(os.path.join(OUT, "judge-768.jpg"), "JPEG", quality=88, optimize=True)
print("judge-768.jpg", os.path.getsize(os.path.join(OUT, "judge-768.jpg")), "bytes")

for name, im in zip(names, imgs):
    g = im.convert("L")
    px = sorted(g.getdata())
    n = len(px)
    cell = g.resize((250, 141), Image.LANCZOS)
    cpx = sorted(cell.getdata())
    cn = len(cpx)
    print("%s full mean %.1f median %d dark%% %.1f | cell250 mean %.1f median %d dark%% %.1f"
          % (name, sum(px) / n, px[n // 2], sum(1 for v in px if v < 40) / n * 100,
             sum(cpx) / cn, cpx[cn // 2], sum(1 for v in cpx if v < 40) / cn * 100))
print("judge-sheet-p3h done")
