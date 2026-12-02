#!/usr/bin/env python3
"""VOID HARVEST v1 screenshot capture: 4 deterministic shots via VH_DEBUG hooks.
1-combat.jpg   cover: wave 3 combat, full HUD, damage numbers
2-levelup.jpg  draft with 3 named cards + build panel + EVOLUTION READY
3-boss.jpg     wave 5 boss, VOID LEVIATHAN bar PHASE 1 OF 2
4-gameover.jpg game over + final score + stats + build recap + arcana
Output: screenshots/ as JPEG 1280x720, re-encoded to <256 KiB."""
import subprocess, time, os, sys
from playwright.sync_api import sync_playwright

PORT = sys.argv[1] if len(sys.argv) > 1 else "8919"
ROOT = os.path.expanduser("~/workspace/makefun/void-harvest/repo")
OUT = os.path.join(ROOT, "screenshots")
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
        pg.goto(f"http://127.0.0.1:{PORT}/index.html", wait_until="networkidle")
        pg.wait_for_timeout(2000)

        def shot(name):
            pg.screenshot(path=os.path.join(OUT, name), type="jpeg", quality=88)
            print("shot:", name)

        def spawn_pack(types, n_each=3):
            for t in types:
                pg.evaluate(
                    f"for (var i=0;i<{n_each};i++) spawnEnemy('{t}', 300+Math.random()*680, 200+Math.random()*340, false)")

        # ---- 1. combat (wave 3, rich HUD) ----
        pg.evaluate("window.VH_DEBUG.start()")
        pg.wait_for_timeout(600)
        pg.evaluate("""window.VH_DEBUG.setStats({score: 12450, gold: 850, kills: 342, time: 204,
          wave: 3, xp: 2140, xpNeed: 2500, combo: 12, bestCombo: 12, level: 6,
          weapons: [{id:'scythe',level:3,evolved:false,cd:0,angle:0},{id:'wand',level:2,evolved:false,cd:0},
            {id:'blaze',level:3,evolved:false,cd:0},{id:'frost',level:2,evolved:false,cd:0},
            {id:'storm',level:2,evolved:false,cd:0},{id:'orbit',level:2,evolved:false,cd:0,angle:0},
            {id:'aura',level:1,evolved:false,cd:0}],
          passives: [{id:'heart',level:2},{id:'boots',level:3},{id:'magnet',level:2},
            {id:'tome',level:1},{id:'crown',level:2},{id:'clover',level:3}]})""")
        spawn_pack(['blob', 'spitter', 'dasher', 'brute', 'spiker', 'ghost'], 4)
        pg.evaluate("spawnEnemy('brute', 1050, 250, true)")
        pg.wait_for_timeout(1800)
        # fresh damage numbers right before the shot
        pg.evaluate("for (var i=0;i<3;i++) spawnEnemy('blob', window.G.player.x+80, window.G.player.y-40+i*40, false)")
        pg.wait_for_timeout(800)
        shot("1-combat.jpg")

        # ---- 2. level-up draft (EVOLUTION READY) ----
        pg.evaluate("""window.VH_DEBUG.setStats({score: 8320, gold: 420, kills: 188, time: 95,
          wave: 2, xp: 620, xpNeed: 1000, level: 3,
          weapons: [{id:'scythe',level:5,evolved:false,cd:0,angle:0},
            {id:'wand',level:2,evolved:false,cd:0},{id:'blaze',level:2,evolved:false,cd:0}],
          passives: [{id:'boots',level:3},{id:'heart',level:1}]})""")
        pg.evaluate("window.VH_DEBUG.forceDraft()")
        pg.wait_for_timeout(1500)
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
        # Boss must survive the shot window: give it a big HP pool.
        pg.evaluate("if (window.G.boss) { window.G.boss.hp = 5000; window.G.boss.maxHp = 5000; }")
        pg.wait_for_timeout(1200)
        spawn_pack(['spitter', 'dasher', 'wisp'], 2)
        pg.evaluate("damageBoss(60, true)")
        pg.wait_for_timeout(900)
        print("boss state:", pg.evaluate("window.VH_DEBUG.state().phase"), pg.evaluate("window.G.boss ? window.G.boss.hp : null"))
        shot("3-boss.jpg")

        # ---- 4. game over ----
        pg.evaluate("""window.VH_DEBUG.setStats({score: 52340, gold: 2450, goldEarned: 2450,
          kills: 1284, time: 402, wave: 7, bestCombo: 18, evolutions: 3, level: 12,
          feats: ['FIRST BLOOD','COMBO x10','BOSS SLAYER','EVOLUTION!','UNSTOPPABLE','GOLD RUSH'],
          arcana: 'moon',
          weapons: [{id:'scythe',level:5,evolved:true,evoName:'STORM REAPER',evoIcon:'icon-scythe',cd:0,angle:0},
            {id:'wand',level:5,evolved:true,evoName:'ARC LIGHTNING',evoIcon:'icon-wand',cd:0},
            {id:'blaze',level:4,evolved:false,cd:0},{id:'frost',level:3,evolved:false,cd:0},
            {id:'orbit',level:3,evolved:false,cd:0,angle:0}],
          passives: [{id:'heart',level:3},{id:'boots',level:3},{id:'magnet',level:2},
            {id:'tome',level:2},{id:'crown',level:1},{id:'clover',level:2}]})""")
        # Close any open draft (e.g. a late arcana) before forcing game over.
        pg.evaluate("if (window.G.draft) { closeDraftUI(); window.G.phase = 'playing'; }")
        pg.evaluate("window.VH_DEBUG.forceGameOver()")
        pg.wait_for_timeout(1200)
        print("gameover state:", pg.evaluate("window.VH_DEBUG.state().phase"))
        shot("4-gameover.jpg")

        print("pageerrors:", errs)
        b.close()
finally:
    srv.terminate()

# Re-encode any shot over 256 KiB with Pillow until it fits.
from PIL import Image
for f in sorted(os.listdir(OUT)):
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
print("shots done")
