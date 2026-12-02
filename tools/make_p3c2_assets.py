#!/usr/bin/env python3
"""VOID HARVEST P3c-2: rebuild spitter-face.png as a TRUE side face.

P3c bug (found by the coordinator's 4x zooms): the P3c face-shift only
translated the face box -0.13W horizontally, so the face stayed CENTRED
on the ball: the mouth's rest angle was ~94 deg (BOTTOM, jam 6) and the
eyes' ~-107 deg (TOP), not 180 deg (LEFT) as faceEnemy assumes. Rotating
by theta-180 therefore put the mouth at theta-85 deg in-game: ~78-90 deg
off the hero in all three zoomed spitters, same rotation direction.
No rotation formula can fix a centred face -- the asset must be rebuilt.

Fix: take ONLY the face features (dark eyes/mouth, white teeth/highlights,
green slime) from the original front face, scale them (0.75 x, 0.70 y) and
paste them as a compact cluster on the LEFT, centred on the body's
horizontal centreline, with the GREEN MOUTH centroid exactly at 180 deg
(body-centre height, x=0.30W). The vacated original face is diffusion-
inpainted with body colour. The rotation formula (theta-180) is then
correct as written and needs NO code change.

Mask discipline (learned the hard way): the dark predicate catches ALL
dark outlines (spikes + silhouette), and the mouth interior is CONNECTED
to the bottom edge via the drips, so a plain predicate mask erases body
outlines (black smears on the ball's top, lost bottom edge). Hence:
- green / dark-green / white pixels: the body has none, so any of them
  inside the face REGION is face;
- dark pixels: keep only connected components whose centroid is inside
  the face core (eyes + mouth interior). Spike/silhouette fragments have
  centroids at the region's edges / bottom and are dropped.
Face geometry (measured from spitter.png, 346x357): eyes at (168,138)
and (222,133), r~17px; mouth opening top y~162; slime/drips to y~328
at x 201-242.

Spiker is NOT rebuilt here: its yellow eyes already sit at rest -177.8 deg
(verified by measurement); it is verified by zoom only.
"""
import os
import sys

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from make_p3c_assets import dilate, inpaint_fill  # noqa: E402

ASSETS = os.path.join(ROOT, "game", "assets")

# Scale of the face-feature layer, and where the mouth centroid must land.
SX, SY = 0.75, 0.70
MOUTH_TARGET_X_FRAC = 0.30  # mouth centroid x, fraction of W


def main():
    import cv2

    src = Image.open(os.path.join(ASSETS, "spitter.png")).convert("RGBA")
    arr = np.asarray(src).astype(np.float32)
    H, W = arr.shape[:2]
    r, g, b, al = arr[..., 0], arr[..., 1], arr[..., 2], arr[..., 3]
    opaque = al > 128
    ys, xs = np.nonzero(opaque)
    bcx, bcy = xs.mean(), ys.mean()
    print(f"body centre=({bcx:.1f},{bcy:.1f}) frac=({bcx / W:.3f},{bcy / H:.3f})")

    box = (0.28, 0.25, 0.82, 0.95)
    x0 = int(box[0] * W)
    y0 = int(box[1] * H)
    x1 = int(box[2] * W)
    y1 = int(box[3] * H)
    bw, bh = x1 - x0, y1 - y0

    # --- 1. feature mask over the box (the face to move) ---
    box_arr = arr[y0:y1, x0:x1]
    br, bg, bb = box_arr[..., 0], box_arr[..., 1], box_arr[..., 2]
    box_op = box_arr[..., 3] > 128
    dark = ((br < 70) & (bg < 70) & (bb < 70)) & box_op
    white = ((br > 200) & (bg > 200) & (bb > 200)) & box_op
    green = (bg > 120) & (bb < 170) & (bg > br - 10) & (br < 210) & box_op
    # Slime drips have DARK-green tips (g ~80-120) that escape both the
    # bright-green and the dark predicate -- catch them too.
    dark_green = (bg > 80) & (bg > br + 20) & (bb < 120) & (br < 150) & box_op

    yy, xx = np.mgrid[y0:y1, x0:x1]  # absolute image coords
    region = np.zeros((bh, bw), dtype=bool)
    for (ecx, ecy) in ((168, 138), (222, 133)):  # eye discs, r 24
        region |= ((xx - ecx) ** 2 + (yy - ecy) ** 2) < 24 ** 2
    region |= (xx >= 100) & (xx <= 284) & (yy >= 155) & (yy <= 307)  # mouth rect
    region |= (xx >= 201) & (xx <= 242) & (yy >= 307) & (yy <= 328)  # drip zone

    feat_gw = (green | dark_green | white) & region
    # Dark components inside the region: keep only face-core ones.
    dark_reg = (dark & region).astype(np.uint8)
    n, labels, stats, cents = cv2.connectedComponentsWithStats(dark_reg, connectivity=8)
    keep_dark = np.zeros((bh, bw), dtype=bool)
    for i in range(1, n):
        cx, cy = cents[i][0] + x0, cents[i][1] + y0
        area = stats[i, cv2.CC_STAT_AREA]
        if area >= 20 and 0.32 * W <= cx <= 0.78 * W and 0.33 * H <= cy <= 0.75 * H:
            keep_dark |= labels == i
            print(f"  dark comp kept: area={area} centroid=({cx:.0f},{cy:.0f})")
        else:
            print(f"  dark comp dropped: area={area} centroid=({cx:.0f},{cy:.0f})")
    feat = feat_gw | keep_dark
    feat = dilate(feat, 3)

    # Mouth centroid (green slime) in original image coords -- the anchor.
    green_full = (g > 120) & (b < 170) & (g > r - 10) & (r < 210) & opaque
    green_full &= (np.arange(H)[:, None] >= y0) & (np.arange(H)[:, None] < y1)
    green_full &= (np.arange(W)[None, :] >= x0) & (np.arange(W)[None, :] < x1)
    gys, gxs = np.nonzero(green_full)
    mtx, mty = gxs.mean(), gys.mean()
    print(f"mouth green centroid orig=({mtx:.1f},{mty:.1f}) frac=({mtx / W:.3f},{mty / H:.3f})")

    # --- 2. erase the original face by diffusion inpainting ---
    arr[y0:y1, x0:x1] = inpaint_fill(arr[y0:y1, x0:x1].copy(), feat)

    # --- 3. feature layer: original box pixels where the (lightly dilated)
    # mask is true, transparent elsewhere; scaled (SX, SY). ---
    feat_soft = dilate(feat, 2)
    layer = np.zeros((bh, bw, 4), dtype=np.float32)
    layer[..., :3] = np.asarray(src).astype(np.float32)[y0:y1, x0:x1, :3]
    layer[..., 3] = np.asarray(src).astype(np.float32)[y0:y1, x0:x1, 3] * feat_soft
    layer_img = Image.fromarray(np.clip(layer, 0, 255).astype(np.uint8), "RGBA")
    nw, nh = max(1, int(round(bw * SX))), max(1, int(round(bh * SY)))
    layer_img = layer_img.resize((nw, nh), Image.LANCZOS)

    # Place so the mouth centroid lands at (0.30W, body-centre y).
    mrx, mry = (mtx - x0) / bw, (mty - y0) / bh
    px = int(round(MOUTH_TARGET_X_FRAC * W - mrx * nw))
    py = int(round(bcy - mry * nh))
    print(f"scaled face {nw}x{nh}, paste top-left=({px},{py}) "
          f"mouth rel=({mrx:.3f},{mry:.3f})")

    base = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA")
    canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    canvas.paste(layer_img, (px, py))
    out = Image.alpha_composite(base, canvas)

    # --- 3b. cleanup pass: any green-ish pixel OUTSIDE the new face cluster
    # (x 0.08-0.48W, y 0.30-0.72H) is a leftover drip speck -- inpaint it.
    oa = np.asarray(out).astype(np.float32)
    ogr, ogg, obb, oal = oa[..., 0], oa[..., 1], oa[..., 2], oa[..., 3]
    oop = oal > 128
    leftover = (((ogg > 120) & (obb < 170) & (ogg > ogr - 10) & (ogr < 210))
                | ((ogg > 80) & (ogg > ogr + 20) & (obb < 120) & (ogr < 150))) & oop
    yy2, xx2 = np.mgrid[0:H, 0:W]
    in_cluster = (xx2 >= 0.08 * W) & (xx2 <= 0.48 * W) & (yy2 >= 0.30 * H) & (yy2 <= 0.72 * H)
    leftover = leftover & ~in_cluster
    leftover = dilate(leftover, 2)
    if leftover.any():
        print(f"cleanup: inpainting {leftover.sum()} leftover green px")
        oa = inpaint_fill(oa, leftover)
        out = Image.fromarray(np.clip(oa, 0, 255).astype(np.uint8), "RGBA")
    out.save(os.path.join(ASSETS, "spitter-face.png"), optimize=True)
    print("saved spitter-face.png", out.size)

    # --- 4. verify the NEW asset: rest angles of mouth / eyes ---
    a2 = np.asarray(out).astype(np.float32)
    r2, g2, b2, al2 = a2[..., 0], a2[..., 1], a2[..., 2], a2[..., 3]
    op2 = al2 > 128
    ys, xs = np.nonzero(op2)
    cx2, cy2 = xs.mean(), ys.mean()
    gr2 = (g2 > 120) & (b2 < 170) & (g2 > r2 - 10) & (r2 < 210) & op2
    ys, xs = np.nonzero(gr2)
    ang = np.degrees(np.arctan2(ys.mean() - cy2, xs.mean() - cx2))
    print(f"NEW green centroid frac=({xs.mean() / W:.3f},{ys.mean() / H:.3f}) "
          f"rest-angle={ang:.1f} deg (want 180)")
    # Eyes: dark blobs with white highlights, upper half of the face.
    dk2 = ((r2 < 70) & (g2 < 70) & (b2 < 70)) & op2
    dk2[int(0.55 * H):, :] = False  # mouth interior is lower; eyes are up
    ys, xs = np.nonzero(dk2)
    ang = np.degrees(np.arctan2(ys.mean() - cy2, xs.mean() - cx2))
    print(f"NEW dark-eye centroid frac=({xs.mean() / W:.3f},{ys.mean() / H:.3f}) "
          f"rest-angle={ang:.1f} deg (want ~180, eyes sit above the axis)")
    # Leftover face specks in the vacated right half (x > 0.55W)?
    vac = gr2.copy()
    vac[:, : int(0.55 * W)] = False
    print(f"leftover green px in vacated right half: {vac.sum()}")
    print("done.")


if __name__ == "__main__":
    main()
