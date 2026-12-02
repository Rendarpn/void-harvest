#!/usr/bin/env python3
"""VOID HARVEST P3c assets: true side-profile variants + face-shifted ball variants.

P3c fixes Rendi's rejection of P3b: flipX on a FRONT-facing sprite only moves
the shield — the face still stares at the camera. So:
- brute / charger / healer: AI-generated strict side profiles facing LEFT
  (tools/raw-p3c/*.png, same style + magenta bg as the original sheets),
  chroma-keyed with the repo pipeline, padded square, mirrored for RIGHT.
- spitter / spiker: face-shifted LEFT variant (eyes+mouth moved to the
  hero side of the ball); runtime rotates it to the exact aim angle, so the
  face points at the hero from any direction. One asset each.
- blob / ghost: face-shifted LEFT + mirrored RIGHT variants; runtime picks
  by dominant axis (L/R swap, or rotate the LEFT variant +-90 deg when the
  hero is mostly above/below).
- dasher / splitter / wisp: no new asset — runtime aim-angle rotation.

Face-shift method (PIL/numpy, deterministic): erase the face at its
original position by diffusion-inpainting the eye/mouth shapes IN THE
ORIGINAL IMAGE (the fill grows from the hole's own border, so the local
shading gradient survives), then paste the face box shifted toward the
hero side (feathered). The vacated area is body colour, not a second face.
"""
import os
import sys

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from chroma_key import chroma_key, trim  # noqa: E402

RAW3C = os.path.join(ROOT, "tools", "raw-p3c")
ASSETS = os.path.join(ROOT, "game", "assets")

PROFILES = [
    ("media-generation-brute-profile-left-0-dca9b011-4998-45c7-926a-bb9fa3a2d126.png", "brute"),
    ("media-generation-charger-profile-left-0-d36e5680-01d6-4e43-88fe-fdc9242524f9.png", "charger"),
    ("media-generation-healer-profile-left-0-3649a31c-9ba0-4d2d-90c0-a14cc7e67305.png", "healer"),
]


def pad_square(img):
    """Pad a trimmed RGBA sprite to a square canvas (centred, transparent)."""
    w, h = img.size
    s = max(w, h)
    out = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    out.paste(img, ((s - w) // 2, (s - h) // 2))
    return out


def make_profiles():
    for raw_name, stem in PROFILES:
        src = Image.open(os.path.join(RAW3C, raw_name))
        left = pad_square(trim(chroma_key(src)))
        left.save(os.path.join(ASSETS, stem + "-left.png"), optimize=True)
        right = left.transpose(Image.FLIP_LEFT_RIGHT)
        right.save(os.path.join(ASSETS, stem + "-right.png"), optimize=True)
        print(f"{stem}-left.png {left.size} | {stem}-right.png {right.size}")


def feather_weight(h, w, f):
    """2D weight map: 1 inside, linear ramp to 0 over f px at the edges."""
    f = max(1, int(f))
    yy = np.minimum(np.arange(h), np.arange(h)[::-1]).astype(np.float32)
    xx = np.minimum(np.arange(w), np.arange(w)[::-1]).astype(np.float32)
    wy = np.clip(yy / f, 0, 1)
    wx = np.clip(xx / f, 0, 1)
    return (wy[:, None] * wx[None, :])[..., None]


def inpaint_fill(patch, mask, iters=1200):
    """Fill masked pixels by diffusion from their neighbours (numpy).

    Unlike a flat median fill, diffusion preserves the local shading
    gradient, so the erased face leaves no visible flat band or rectangle.
    RGB only: the alpha channel is left untouched, so a hole next to
    transparent background cannot bleed translucency into the body.
    """
    filled = patch.copy()
    if not mask.any():
        return filled
    for c in range(3):
        vals = patch[..., c][~mask]
        filled[..., c][mask] = float(np.median(vals)) if vals.size else 0.0
    unknown = mask.copy()
    for _ in range(iters):
        if not unknown.any():
            break
        pad = np.pad(filled, ((1, 1), (1, 1), (0, 0)), mode="edge")
        avg = (pad[:-2, 1:-1] + pad[2:, 1:-1] + pad[1:-1, :-2] + pad[1:-1, 2:]) * 0.25
        # Jacobi diffusion: masked pixels take the neighbour mean each
        # pass, unmasked pixels stay fixed, so the fill grows inward from
        # the real shading at the hole's edge.
        filled[unknown] = avg[unknown]
    filled[..., 3] = patch[..., 3]
    return filled


def dilate(mask, px=4):
    """Binary dilation by px (catches the anti-aliased outline/shadow ring
    around a face feature, which the colour predicate alone misses)."""
    m = mask.copy()
    for _ in range(px):
        pad = np.pad(m, 1, mode="edge")
        m = pad[:-2, 1:-1] | pad[2:, 1:-1] | pad[1:-1, :-2] | pad[1:-1, 2:] | m
    return m


def face_shift(src_name, out_stem, box, shift_frac, feature_fn, geom_fn=None, strip_only=False, fill="diffuse"):
    """Build a LEFT-facing variant of a front-facing ball sprite."""
    img = Image.open(os.path.join(ASSETS, src_name)).convert("RGBA")
    arr = np.asarray(img).astype(np.float32)
    H, W = arr.shape[:2]
    x0 = int(box[0] * W)
    y0 = int(box[1] * H)
    x1 = int(box[2] * W)
    y1 = int(box[3] * H)
    bw, bh = x1 - x0, y1 - y0
    dx = int(round(shift_frac * W))  # negative = toward the left (hero side)
    f = max(4, int(0.08 * bw))

    # 1. Erase the face at its ORIGINAL position by inpainting the holes
    #    IN THE ORIGINAL IMAGE (diffusion from the hole's own border, so
    #    the local shading gradient is preserved). An earlier version
    #    filled from the horizontally mirrored body — the mirror flips the
    #    shading gradient, so the patch read as a flat rectangle/band.
    if geom_fn is not None:
        yy, xx = np.mgrid[y0:y1, x0:x1]
        feat = geom_fn(xx, yy, W, H)
    else:
        feat = feature_fn(arr[y0:y1, x0:x1])
    if strip_only:
        # Spitter only: the mouth is huge — inpainting the whole mouth
        # leaves a flat band. But the shifted paste already covers
        # everything except the vacated strip [x1+dx-f, x1], so only that
        # narrow strip needs erasing (the original right eye + mouth end
        # + bottom drip all sit in it).
        xx = np.arange(x0, x1)[None, :].repeat(bh, axis=0)
        feat = feat & (xx >= (x1 + dx - f))
    feat = dilate(feat, 4)
    if fill == "flat":
        # Flat body colour (RGB only, alpha untouched): for a narrow strip
        # on a mottled-but-uniform body this beats diffusion, whose
        # dark-to-purple gradient across the strip reads as a band. The
        # colour is the median of PLAIN BODY pixels only (purple, opaque)
        # — the dark mouth interior must not skew it.
        patch = arr[y0:y1, x0:x1].copy()
        whole = np.asarray(img).astype(np.float32)
        r, g, b, a = whole[..., 0], whole[..., 1], whole[..., 2], whole[..., 3]
        body = (b > r + 30) & (r > 70) & (r < 130) & (g > 50) & (g < 110) & (b > 120) & (b < 200) & (a > 200)
        for c in range(3):
            vals = whole[..., c][body]
            patch[..., c][feat] = float(np.median(vals)) if vals.size else 0.0
        arr[y0:y1, x0:x1] = patch
    else:
        arr[y0:y1, x0:x1] = inpaint_fill(arr[y0:y1, x0:x1].copy(), feat)

    # 2. Paste the original face box shifted left (feathered, keeps alpha).
    face = np.asarray(img).astype(np.float32)[y0:y1, x0:x1].copy()
    wgt = feather_weight(bh, bw, f)
    nx0, nx1 = x0 + dx, x1 + dx
    if nx0 < 0:  # clip the shifted box to the canvas
        face = face[:, -nx0:]
        wgt = wgt[:, -nx0:]
        nx0 = 0
    dst = arr[y0:y1, nx0:nx1]
    fa = (face[..., 3:4] / 255.0) * wgt
    arr[y0:y1, nx0:nx1] = fa * face + (1.0 - fa) * dst

    out = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA")
    out.save(os.path.join(ASSETS, out_stem + "-left.png"), optimize=True)
    out.transpose(Image.FLIP_LEFT_RIGHT).save(
        os.path.join(ASSETS, out_stem + "-right.png"), optimize=True)
    print(f"{out_stem}-left/right.png {out.size} (face box {bw}x{bh}, dx {dx})")


def dark(p):
    r, g, b = p[..., 0], p[..., 1], p[..., 2]
    return ((r < 70) & (g < 70) & (b < 70)) | ((r < 60) & (g < 120) & (b < 60))


def white(p):
    r, g, b = p[..., 0], p[..., 1], p[..., 2]
    return (r > 200) & (g > 200) & (b > 200)


def spitter_feat(p):
    r, g, b = p[..., 0], p[..., 1], p[..., 2]
    green = (g > 120) & (b < 170) & (g > r - 10) & (r < 210)  # slime, incl. yellow-green drips
    return dark(p) | white(p) | green


def spiker_feat(p):
    r, g, b = p[..., 0], p[..., 1], p[..., 2]
    yellow = (r > 160) & (g > 110) & (b < 150) & (r > b + 40)  # angry yellow eyes
    return dark(p) | yellow


def _circles(xx, yy, W, H, centres, r):
    m = np.zeros(xx.shape, dtype=bool)
    for cx, cy in centres:
        m |= ((xx - cx * W) ** 2 + (yy - cy * H) ** 2) < (r * W) ** 2
    return m


def blob_geom(xx, yy, W, H):
    # Eye circles at original (0.40/0.63) AND mirrored (0.60/0.37) x, plus
    # the drip strips hanging below each eye.
    m = _circles(xx, yy, W, H, [(0.40, 0.40), (0.63, 0.40), (0.60, 0.40), (0.37, 0.40)], 0.10)
    m |= ((xx > 0.30 * W) & (xx < 0.50 * W) & (yy > 0.48 * H) & (yy < 0.64 * H))
    m |= ((xx > 0.52 * W) & (xx < 0.72 * W) & (yy > 0.48 * H) & (yy < 0.64 * H))
    return m


def ghost_geom(xx, yy, W, H):
    # Eye ellipses (rx a little wide so the mirrored eye is covered too).
    m = np.zeros(xx.shape, dtype=bool)
    for cx in (0.43, 0.585):
        m |= (((xx - cx * W) / (0.07 * W)) ** 2 + ((yy - 0.42 * H) / (0.085 * H)) ** 2) < 1
    return m


def main():
    make_profiles()
    # box = (x0, y0, x1, y1) as fractions; shift -0.13W = face to the left.
    # P3c-2 WARNING: do NOT re-run the spitter face_shift -- it builds the
    # BROKEN centred face (mouth at rest ~94 deg, ~85 deg off the hero
    # in-game). spitter-face.png is now built by tools/make_p3c2_assets.py
    # (true side face, mouth rest 179.1 deg). Re-running this line would
    # silently reintroduce the P3c bug. (Line kept commented as the record.)
    # face_shift("spitter.png", "spitter-face", (0.28, 0.25, 0.82, 0.95), -0.13, spitter_feat, strip_only=True, fill="flat")
    face_shift("spiker.png", "spiker-face", (0.30, 0.36, 0.72, 0.62), -0.13, spiker_feat)
    face_shift("blob.png", "blob", (0.28, 0.26, 0.74, 0.68), -0.13, None, blob_geom)
    face_shift("ghost.png", "ghost", (0.30, 0.26, 0.70, 0.56), -0.13, None, ghost_geom)
    print("done.")


if __name__ == "__main__":
    main()
