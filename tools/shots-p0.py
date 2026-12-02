#!/usr/bin/env python3
"""VOID HARVEST P0 polish re-capture: shots 1-3 only (4-gameover.jpg untouched).
P0-1: dense horde ring around the hero right before the shot (staging only,
      no balance/spawn-rate change) + scattered gems/coins + damage numbers.
P0-2: draft re-capture after the levelup.js wrap fix; re-rolls until Bolt Wand
      or Crown (the previously clipped cards) is on screen, to prove the fix.
P0-3: boss re-capture after the hud.js label/bar move; minions staged around
      the boss + two jittered damage numbers right before the shot.
Output: screenshots/1-combat.jpg, 2-levelup.jpg, 3-boss.jpg as JPEG 1280x720,
re-encoded to <256 KiB."""
import subprocess, time, os, sys
from playwright.sync_api import sync_playwright

PORT = sys.argv[1] if len(sys.argv) > 1 else "8923"
ROOT = os.path.expanduser("~/workspace/makefun/void-harvest/repo")
OUT = os.path.join(ROOT, "screenshots")
VENV_PY = os.path.expanduser("~/workspace/imgtools-venv/bin/python")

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

        # ---- 1. combat (wave 3, HUD kept as v1: ~18.7k / 377 / x18 / 2192) ----
        pg.evaluate("window.VH_DEBUG.start()")
        pg.wait_for_timeout(600)
        pg.evaluate("""window.VH_DEBUG.setStats({score: 18700, gold: 874, kills: 377, time: 213,
          wave: 3, xp: 2192, xpNeed: 2500, combo: 18, bestCombo: 18, level: 6,
          weapons: [{id:'scythe',level:3,evolved:false,cd:0,angle:0},{id:'wand',level:2,evolved:false,cd:0},
            {id:'blaze',level:3,evolved:false,cd:0},{id:'frost',level:2,evolved:false,cd:0},
            {id:'storm',level:2,evolved:false,cd:0},{id:'orbit',level:2,evolved:false,cd:0,angle:0},
            {id:'aura',level:1,evolved:false,cd:0}],
          passives: [{id:'heart',level:2},{id:'boots',level:3},{id:'magnet',level:2},
            {id:'tome',level:1},{id:'crown',level:2},{id:'clover',level:3}]})""")
        # Dense horde ring around the hero (640,380), spawned LAST so the
        # auto-fire weapons have no time to thin it out before the shot.
        pg.evaluate("""() => {
          const cx = 640, cy = 380;
          const types = ['blob','spitter','dasher','brute','spiker','ghost','wisp'];
          for (let i = 0; i < 28; i++) {
            const a = (i / 28) * Math.PI * 2 + Math.random() * 0.2;
            const r = 130 + Math.random() * 150;
            spawnEnemy(types[i % types.length], cx + Math.cos(a) * r, cy + Math.sin(a) * r * 0.75, false);
          }
          spawnEnemy('brute', cx - 260, cy - 120, true); // elite with crown
          // Scattered gems + coins, outside magnet range so they stay put.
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
        # A few close-in stragglers + fresh damage numbers right before the shot.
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

        # ---- 2. level-up draft (EVOLUTION READY; want Bolt Wand / Crown) ----
        pg.evaluate("""window.VH_DEBUG.setStats({score: 8320, gold: 2000, kills: 188, time: 95,
          wave: 2, xp: 620, xpNeed: 1000, level: 3,
          weapons: [{id:'scythe',level:5,evolved:false,cd:0,angle:0},
            {id:'wand',level:2,evolved:false,cd:0},{id:'blaze',level:2,evolved:false,cd:0}],
          passives: [{id:'boots',level:3},{id:'heart',level:1}]})""")
        pg.evaluate("window.VH_DEBUG.forceDraft()")
        pg.wait_for_timeout(800)
        for attempt in range(6):
            names = pg.evaluate("window.G.draft ? window.G.draft.cards.map(c => c.name + '|' + c.desc) : []")
            print("draft try", attempt, names)
            if any("Bolt Wand" in n or n.startswith("Crown|") for n in names):
                break
            pg.evaluate("rerollDraft()")
            pg.wait_for_timeout(600)
        print("draft state:", pg.evaluate("window.VH_DEBUG.state().phase"))
        shot("2-levelup.jpg")
        pg.keyboard.press("1")
        pg.wait_for_timeout(1200)

        # ---- 3. boss wave 5 ----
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
        pg.wait_for_timeout(800)
        # Minions staged around the boss so the frame is not empty.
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
        # Two damage numbers on the boss right before the shot (jitter fix live).
        pg.evaluate("damageBoss(48, false); damageBoss(60, true);")
        pg.wait_for_timeout(300)
        print("boss state:", pg.evaluate("window.VH_DEBUG.state().phase"), pg.evaluate("window.G.boss ? window.G.boss.hp : null"))
        shot("3-boss.jpg")

        print("pageerrors:", errs)
        b.close()
finally:
    srv.terminate()

# Re-encode only the 3 new shots to <256 KiB with Pillow until each fits.
from PIL import Image
for f in ["1-combat.jpg", "2-levelup.jpg", "3-boss.jpg"]:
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
print("shots-p0 done")
