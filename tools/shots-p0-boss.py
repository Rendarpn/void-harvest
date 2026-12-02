#!/usr/bin/env python3
"""VOID HARVEST P0 re-take, shot 3 only (1-combat + 2-levelup already verified).
Boss fix: headless RAF runs slow (dt clamped 0.05), so the Leviathan only
creeps ~15px in 4s of real time and stays parked over the label/RANK chip.
Staging-only teleport: G.boss.sprite.y = 320 right after the HP set, the
same class of debug-state staging as the HP set in shots.py — no game change.
That reproduces v1's framing (boss centre ~320, label + bar over clear bg).
Output: screenshots/3-boss.jpg, JPEG 1280x720, <256 KiB."""
import subprocess, time, os, sys
from playwright.sync_api import sync_playwright

PORT = sys.argv[1] if len(sys.argv) > 1 else "8927"
ROOT = os.path.expanduser("~/workspace/makefun/void-harvest/repo")
OUT = os.path.join(ROOT, "screenshots")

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
        pg.goto(f"http://127.0.0.1:{PORT}/index.html", wait_until="networkidle")
        pg.wait_for_timeout(2000)

        pg.evaluate("window.VH_DEBUG.start()")
        pg.wait_for_timeout(600)
        pg.evaluate("""window.VH_DEBUG.setStats({score: 47900, gold: 1200, kills: 890, time: 310,
          wave: 5, xp: 400, xpNeed: 2500, combo: 18, bestCombo: 18, level: 9,
          weapons: [{id:'scythe',level:4,evolved:false,cd:0,angle:0},{id:'wand',level:3,evolved:false,cd:0},
            {id:'blaze',level:3,evolved:false,cd:0},{id:'frost',level:3,evolved:false,cd:0},
            {id:'storm',level:2,evolved:false,cd:0},{id:'orbit',level:3,evolved:false,cd:0,angle:0},
            {id:'missile',level:2,evolved:false,cd:0}],
          passives: [{id:'heart',level:3},{id:'boots',level:2},{id:'magnet',level:2},
            {id:'tome',level:2},{id:'crown',level:1},{id:'clover',level:2}]})""")
        pg.evaluate("window.VH_DEBUG.setWave(5)")
        pg.wait_for_timeout(1200)
        # HP pool + teleport to v1 framing (centre y=320). tickBoss() reads
        # sprite.x/y as the boss position, so this stays consistent in-game.
        pg.evaluate("if (window.G.boss) { window.G.boss.hp = 5000; window.G.boss.maxHp = 5000; window.G.boss.sprite.y = 320; }")
        pg.wait_for_timeout(500)
        print("boss y:", pg.evaluate("window.G.boss ? window.G.boss.sprite.y : null"))
        pg.evaluate("""() => {
          const cx = 640, cy = 320;
          const types = ['spitter','dasher','wisp','ghost','blob','spiker'];
          for (let i = 0; i < 8; i++) {
            const a = (i / 8) * Math.PI * 2 + Math.random() * 0.3;
            const r = 150 + Math.random() * 100;
            spawnEnemy(types[i % types.length], cx + Math.cos(a) * r, cy + Math.sin(a) * r * 0.7, false);
          }
        }""")
        pg.wait_for_timeout(400)
        pg.evaluate("damageBoss(48, false); damageBoss(60, true);")
        pg.wait_for_timeout(300)
        print("boss state:", pg.evaluate("window.VH_DEBUG.state().phase"),
              pg.evaluate("window.G.boss ? window.G.boss.hp : null"),
              pg.evaluate("window.G.boss ? window.G.boss.sprite.y : null"))
        pg.screenshot(path=os.path.join(OUT, "3-boss.jpg"), type="jpeg", quality=88)
        print("shot: 3-boss.jpg")
        print("pageerrors:", errs)
        b.close()
finally:
    srv.terminate()

from PIL import Image
path = os.path.join(OUT, "3-boss.jpg")
size = os.path.getsize(path)
print("3-boss.jpg", size, "bytes")
q = 82
while size >= 262144 and q >= 60:
    im = Image.open(path)
    im.save(path, "JPEG", quality=q, optimize=True)
    size = os.path.getsize(path)
    print("  re-encoded q", q, "->", size)
    q -= 4
print("shots-p0-boss done")
