#!/usr/bin/env python3
"""Probe: does the orbiting scythe actually damage a blob next to the player?"""
import subprocess, time, os, sys
from playwright.sync_api import sync_playwright

PORT = "8915"
ROOT = os.path.expanduser("~/workspace/makefun/void-harvest/repo")
srv = subprocess.Popen([sys.executable, "-m", "http.server", PORT, "--bind", "127.0.0.1"],
                       cwd=os.path.join(ROOT, "game"), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1.5)
try:
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=os.path.expanduser("~/.cache/ms-playwright/chromium-1148/chrome-linux/chrome"),
                              args=["--no-sandbox"])
        pg = b.new_page(viewport={"width": 1280, "height": 720})
        pg.on("pageerror", lambda e: print("PAGEERROR:", e))
        pg.goto(f"http://127.0.0.1:{PORT}/index.html", wait_until="networkidle")
        pg.wait_for_timeout(2000)
        pg.evaluate("window.VH_DEBUG.start()")
        pg.wait_for_timeout(500)
        pg.evaluate("spawnEnemy('blob', window.G.player.x+70, window.G.player.y, false)")
        for k in range(10):
            pg.wait_for_timeout(1000)
            print(pg.evaluate("""(() => {
              const w = window.G.weapons[0];
              const e = window.G.enemies[0];
              const blades = (w.orbitSprites||[]).map(s => [Math.round(s.x), Math.round(s.y)]);
              return { t: +window.G.time.toFixed(2), kills: window.G.kills,
                enemies: window.G.enemies.length,
                blobHp: e ? e.hp : null,
                blobPos: e ? [Math.round(e.sprite.x), Math.round(e.sprite.y)] : null,
                playerPos: [Math.round(window.G.player.x), Math.round(window.G.player.y)],
                angle: w.angle, blades, orbitSprites: (w.orbitSprites||[]).length };
            })()"""))
        b.close()
finally:
    srv.terminate()
