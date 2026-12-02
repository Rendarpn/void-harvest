#!/usr/bin/env python3
"""VOID HARVEST P0 re-take: shots 1 and 3 only (2-levelup.jpg already verified good).
Shot 1: lower staged score/kills (16800/367) so combat drift lands ~18700/~377.
Shot 3: +3s wait after the boss-HP set so the Leviathan descends to ~y300
        (label + RANK chip sit over clear background, bar clear of the sprite).
Output: screenshots/1-combat.jpg, 3-boss.jpg as JPEG 1280x720, <256 KiB."""
import subprocess, time, os, sys
from playwright.sync_api import sync_playwright

PORT = sys.argv[1] if len(sys.argv) > 1 else "8925"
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

        def shot(name):
            pg.screenshot(path=os.path.join(OUT, name), type="jpeg", quality=88)
            print("shot:", name)

        # ---- 1. combat (drift compensation: stage low, land ~18700 / ~377) ----
        pg.evaluate("window.VH_DEBUG.start()")
        pg.wait_for_timeout(600)
        pg.evaluate("""window.VH_DEBUG.setStats({score: 16800, gold: 874, kills: 367, time: 213,
          wave: 3, xp: 2192, xpNeed: 2500, combo: 18, bestCombo: 18, level: 6,
          weapons: [{id:'scythe',level:3,evolved:false,cd:0,angle:0},{id:'wand',level:2,evolved:false,cd:0},
            {id:'blaze',level:3,evolved:false,cd:0},{id:'frost',level:2,evolved:false,cd:0},
            {id:'storm',level:2,evolved:false,cd:0},{id:'orbit',level:2,evolved:false,cd:0,angle:0},
            {id:'aura',level:1,evolved:false,cd:0}],
          passives: [{id:'heart',level:2},{id:'boots',level:3},{id:'magnet',level:2},
            {id:'tome',level:1},{id:'crown',level:2},{id:'clover',level:3}]})""")
        pg.evaluate("""() => {
          const cx = 640, cy = 380;
          const types = ['blob','spitter','dasher','brute','spiker','ghost','wisp'];
          for (let i = 0; i < 28; i++) {
            const a = (i / 28) * Math.PI * 2 + Math.random() * 0.2;
            const r = 130 + Math.random() * 150;
            spawnEnemy(types[i % types.length], cx + Math.cos(a) * r, cy + Math.sin(a) * r * 0.75, false);
          }
          spawnEnemy('brute', cx - 260, cy - 120, true);
          for (let i = 0; i < 10; i++) {
            const a = Math.random() * Math.PI * 2, r = 200 + Math.random() * 140;
            const g = G.scene.add.image(cx + Math.cos(a) * r, cy + Math.sin(a) * r * 0.75, 'gem');
            g.setDisplaySize(20, 20); g.setDepth(3);
            G.gems.push({ sprite: g, value: 5, vx: 0, vy: 0 });
          }
          for (let i = 0; i < 6; i++) {
            const a = Math.random() * Math.PI * 2, r = 200 + Math.random() * 140;
            const c = G.scene.add.image(cx + Math.cos(a) * r, cy + Math.sin(a) * r * 0.75, 'coin');
            c.setDisplaySize(18, 18); c.setDepth(3);
            G.coins.push({ sprite: c, value: 10, vx: 0, vy: 0 });
          }
        }""")
        pg.wait_for_timeout(500)
        pg.evaluate("""() => {
          const cx = 640, cy = 380;
          const types = ['blob','dasher','spitter','ghost','wisp'];
          for (let i = 0; i < 5; i++) {
            const a = Math.random() * Math.PI * 2, r = 90 + Math.random() * 60;
            spawnEnemy(types[i], cx + Math.cos(a) * r, cy + Math.sin(a) * r, false);
          }
          spawnDamageNumber(cx - 120, cy - 90, 48, false);
          spawnDamageNumber(cx + 140, cy - 60, 72, true);
          spawnDamageNumber(cx + 60, cy + 110, 36, false);
        }""")
        pg.wait_for_timeout(300)
        print("combat state:", pg.evaluate("window.VH_DEBUG.state()"))
        shot("1-combat.jpg")

        # ---- 3. boss wave 5 (longer descend wait) ----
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
        pg.evaluate("if (window.G.boss) { window.G.boss.hp = 5000; window.G.boss.maxHp = 5000; }")
        # Let the boss chase the player down to ~y300 before staging minions.
        pg.wait_for_timeout(3000)
        print("boss y before minions:", pg.evaluate("window.G.boss ? window.G.boss.sprite.y : null"))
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
        shot("3-boss.jpg")

        print("pageerrors:", errs)
        b.close()
finally:
    srv.terminate()

from PIL import Image
for f in ["1-combat.jpg", "3-boss.jpg"]:
    path = os.path.join(OUT, f)
    size = os.path.getsize(path)
    print(f, size, "bytes")
    q = 82
    while size >= 262144 and q >= 60:
        im = Image.open(path)
        im.save(path, "JPEG", quality=q, optimize=True)
        size = os.path.getsize(path)
        print("  re-encoded q", q, "->", size)
        q -= 4
print("shots-p0-retake done")
