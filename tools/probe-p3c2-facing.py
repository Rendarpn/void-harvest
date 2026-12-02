#!/usr/bin/env python3
"""P3c-2 facing probe: clean, unoccluded zooms for the cases the staged
screenshots hide behind the boss / HUD slots:
- blob at (640,180): hero BELOW -> angle -90, face must be on the BOTTOM.
- blob at (640,590): hero ABOVE -> angle +90, face must be on the TOP.
- splitter at (400,380): hero RIGHT -> axis 0 deg (horizontal).
- splitter at (880,180): hero LEFT-DOWN -> axis ~140 deg.
- wisp at (900,380): hero LEFT -> cluster rotates 180 (no readable face).
- spitter at (880,560): hero LEFT-UP -> mouth left-up (extra quadrant).
Saves docs/evidence/p3c2/verify-crops/probe-*.jpg (4x crops) + probe-full.jpg.
"""
import subprocess, time, os, sys
from playwright.sync_api import sync_playwright

PORT = sys.argv[1] if len(sys.argv) > 1 else "8942"
ROOT = os.path.expanduser("~/workspace/makefun/void-harvest/repo")
OUT = os.path.join(ROOT, "docs", "evidence", "p3c2", "verify-crops")
os.makedirs(OUT, exist_ok=True)

srv = subprocess.Popen([sys.executable, "-m", "http.server", PORT, "--bind", "127.0.0.1"],
                       cwd=os.path.join(ROOT, "game"), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1.5)
try:
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=os.path.expanduser("~/.cache/ms-playwright/chromium-1148/chrome-linux/chrome"),
                              args=["--no-sandbox"])
        pg = b.new_page(viewport={"width": 1280, "height": 720})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.on("console", lambda m: errs.append(f"console.{m.type}: {m.text}") if m.type == "error" else None)
        pg.goto(f"http://127.0.0.1:{PORT}/index.html", wait_until="networkidle")
        pg.wait_for_timeout(2000)
        pg.evaluate("window.VH_DEBUG.start()")
        pg.evaluate("window.VH_DEBUG.setStaging(true)")
        pg.wait_for_timeout(500)
        pg.evaluate("""() => {
          window.VH_DEBUG.tp(640, 380);
          G.weapons.forEach(function (w) { w.cd = 5; });
          G.spawnTimer = 5; G.eliteTimer = 30;
          var spots = [['blob', 640, 180], ['blob', 640, 590],
                       ['splitter', 400, 380], ['splitter', 880, 180],
                       ['wisp', 900, 380], ['spitter', 880, 560]];
          for (var i = 0; i < spots.length; i++) {
            var e = spawnEnemy(spots[i][0], spots[i][1], spots[i][2], false);
            e.speed = 0;
          }
        }""")
        pg.wait_for_timeout(600)
        print("facing:",
              pg.evaluate("G.enemies.map(function(e){return [e.type.id, Math.round(e.sprite.x), Math.round(e.sprite.y), e.sprite.texture.key, Math.round(e.sprite.angle), e.sprite.flipX];})"))
        pg.evaluate("G.enemies.forEach(function (e) { e.sprite.clearTint(); e.flashT = 0; })")
        pg.evaluate("G.weapons.forEach(function (w) { w.cd = 5; })")
        pg.evaluate("G.shots.forEach(function (s) { s.sprite.destroy(); }); G.shots = []")
        pg.screenshot(path=os.path.join(OUT, "probe-full.jpg"), type="jpeg", quality=88)
        print("pageerrors:", errs)
        b.close()
finally:
    srv.terminate()

from PIL import Image
full = os.path.join(OUT, "probe-full.jpg")
targets = [
    ("probe-blob-below-hero.jpg", 640, 180),   # hero below -> face BOTTOM
    ("probe-blob-above-hero.jpg", 640, 590),   # hero above -> face TOP
    ("probe-splitter-right.jpg", 400, 380),    # hero right -> axis 0
    ("probe-splitter-leftdown.jpg", 880, 180), # hero left-down -> axis ~140
    ("probe-wisp-left.jpg", 900, 380),         # hero left -> cluster 180
    ("probe-spitter-leftup.jpg", 880, 560),    # hero left-up -> mouth left-up
]
im = Image.open(full)
for name, cx, cy in targets:
    size = 170
    x0 = max(0, cx - size // 2); y0 = max(0, cy - size // 2)
    c = im.crop((x0, y0, x0 + size, y0 + size)).resize((size * 4, size * 4), Image.LANCZOS)
    c.save(os.path.join(OUT, name), "JPEG", quality=88)
    print(name, c.size)
print("probe done")
