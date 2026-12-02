#!/usr/bin/env python3
"""VOID HARVEST P1 re-take, shots 1 and 3 only.
Fixes vs shots-p1.py run 1:
- damage numbers spawned 120ms (not 300ms) before the shot so they are
  still ~80% alpha and readable (kit SS1/SS3 both show big numbers);
- shot 1: destroy any stray elite-drop chest near the frame edges before
  the shot (run 1 had one half cut off at x~1270);
- shot 3: killAll the leftover combat horde + full HP before staging so
  the hero cannot die mid-staging.
Output: screenshots/1-combat.jpg, 3-boss.jpg, JPEG 1280x720, <256 KiB."""
import subprocess, time, os, sys
from playwright.sync_api import sync_playwright

PORT = sys.argv[1] if len(sys.argv) > 1 else "8935"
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
        pg.on("console", lambda m: errs.append(f"console.{m.type}: {m.text}") if m.type == "error" else None)
        pg.goto(f"http://127.0.0.1:{PORT}/index.html", wait_until="networkidle")
        pg.wait_for_timeout(2000)

        def shot(name):
            pg.screenshot(path=os.path.join(OUT, name), type="jpeg", quality=88)
            print("shot:", name)

        # ---- 1. combat (same staging as shots-p1.py) ----
        pg.evaluate("window.VH_DEBUG.start()")
        pg.wait_for_timeout(600)
        pg.evaluate("""window.VH_DEBUG.setStats({score: 18000, gold: 876, kills: 372, time: 213,
          wave: 3, xp: 2194, xpNeed: 2500, combo: 18, bestCombo: 18, level: 6,
          weapons: [{id:'scythe',level:3,evolved:false,cd:0,angle:0},{id:'wand',level:2,evolved:false,cd:0},
            {id:'blaze',level:3,evolved:false,cd:0},{id:'frost',level:2,evolved:false,cd:0},
            {id:'storm',level:2,evolved:false,cd:0},{id:'orbit',level:2,evolved:false,cd:0,angle:0},
            {id:'aura',level:1,evolved:false,cd:0}],
          passives: [{id:'heart',level:2},{id:'boots',level:3},{id:'magnet',level:2},
            {id:'tome',level:1},{id:'crown',level:2},{id:'clover',level:3}]})""")
        pg.evaluate("""() => {
          const cx = 640, cy = 380;
          spawnEnemy('brute', 938, 187, true);
          spawnEnemy('brute', 1094, 350, false);
          spawnEnemy('spitter', 281, 250, false);
          spawnEnemy('blob', 281, 469, false);
          spawnEnemy('blob', 360, 500, false);
          spawnEnemy('spiker', 200, 380, false);
          const types = ['blob','spitter','dasher','brute','spiker','ghost','wisp'];
          for (let i = 0; i < 22; i++) {
            const a = (i / 22) * Math.PI * 2 + Math.random() * 0.25;
            const r = 130 + Math.random() * 150;
            spawnEnemy(types[i % types.length], cx + Math.cos(a) * r, cy + Math.sin(a) * r * 0.75, false);
          }
          for (let i = 0; i < 10; i++) {
            const a = Math.random() * Math.PI * 2, r = 150 + Math.random() * 150;
            const g = G.scene.add.image(cx + Math.cos(a) * r, cy + Math.sin(a) * r * 0.75, 'gem');
            g.setDisplaySize(30, 30); g.setDepth(3);
            G.gems.push({ sprite: g, value: 5, vx: 0, vy: 0 });
          }
          for (let i = 0; i < 6; i++) {
            const a = Math.random() * Math.PI * 2, r = 150 + Math.random() * 150;
            const c = G.scene.add.image(cx + Math.cos(a) * r, cy + Math.sin(a) * r * 0.75, 'coin');
            c.setDisplaySize(26, 26); c.setDepth(3);
            G.coins.push({ sprite: c, value: 10, vx: 0, vy: 0 });
          }
        }""")
        pg.wait_for_timeout(500)
        pg.evaluate("""() => {
          const cx = 640, cy = 380;
          const types = ['blob','dasher','spitter','ghost','wisp'];
          for (let i = 0; i < 5; i++) {
            const a = Math.random() * Math.PI * 2, r = 100 + Math.random() * 60;
            spawnEnemy(types[i], cx + Math.cos(a) * r, cy + Math.sin(a) * r, false);
          }
          // Drop any stray chest hugging the frame edges (elite-drop drift).
          for (let i = G.chests.length - 1; i >= 0; i--) {
            const x = G.chests[i].sprite.x;
            if (x < 100 || x > 1180) { G.chests[i].sprite.destroy(); G.chests.splice(i, 1); }
          }
        }""")
        pg.wait_for_timeout(180)
        pg.evaluate("""() => {
          // Freeze hit-flashes for the shot: with a dense horde + 7 auto-fire
          // weapons, some enemy is always mid white-flash (0.08s) and reads
          // as a white splat on the still. Staging-only: clear tints, park
          // all weapon cooldowns, mark orbit hits fresh, drop enemy bullets.
          G.enemies.forEach(function (e) { e.sprite.clearTint(); e.flashT = 0; e._orbitHit = G.time; });
          G.weapons.forEach(function (w) { w.cd = 5; });
          G.ebullets.forEach(function (b) { b.sprite.destroy(); }); G.ebullets = [];
          if (G.player) G.player.clearTint();
          if (G.boss) G.boss.burstCd = 5;
        }""")
        pg.wait_for_timeout(100)
        pg.evaluate("""() => {
          // Persistent staged numbers (no fade tween): Playwright's shot
          // latency eats spawnDamageNumber's 650ms fade, so plain text.
          window._stageNums = [[500, 300, '112', '#ffffff', '32px'], [700, 480, '48', '#ffffff', '32px'], [900, 480, '96', '#ffd24a', '36px']].map(function (a) {
            return G.scene.add.text(a[0], a[1], a[2], { fontFamily: 'Arial Black, Arial', fontSize: a[4], color: a[3], stroke: '#000000', strokeThickness: 5 }).setOrigin(0.5).setDepth(25).setScrollFactor(0);
          });
        }""")
        pg.wait_for_timeout(120)
        print("combat state:", pg.evaluate("window.VH_DEBUG.state()"))
        shot("1-combat.jpg")

        # ---- 3. boss wave 5 ----
        pg.evaluate("window.VH_DEBUG.killAll()")
        pg.evaluate("""window.VH_DEBUG.setStats({score: 47900, gold: 1200, kills: 890, time: 310,
          wave: 5, xp: 400, xpNeed: 2500, combo: 18, bestCombo: 18, level: 9, hp: 140,
          feats: ['GOLD RUSH'],
          weapons: [{id:'scythe',level:4,evolved:false,cd:0,angle:0},{id:'wand',level:3,evolved:false,cd:0},
            {id:'blaze',level:3,evolved:false,cd:0},{id:'frost',level:3,evolved:false,cd:0},
            {id:'storm',level:2,evolved:false,cd:0},{id:'orbit',level:3,evolved:false,cd:0,angle:0},
            {id:'missile',level:2,evolved:false,cd:0}],
          passives: [{id:'heart',level:3},{id:'boots',level:2},{id:'magnet',level:2},
            {id:'tome',level:2},{id:'crown',level:1},{id:'clover',level:2}]})""")
        pg.evaluate("window.VH_DEBUG.setWave(5)")
        pg.wait_for_timeout(1200)
        pg.evaluate("""() => {
          if (!window.G.boss) return;
          window.G.boss.hp = 4200; window.G.boss.maxHp = 5000;
          window.G.boss.speed = 0;
          window.G.boss.sprite.setPosition(640, 200);
          window.VH_DEBUG.tp(640, 600);
        }""")
        pg.wait_for_timeout(300)
        pg.evaluate("""() => {
          const minions = [['spitter', 180, 300], ['dasher', 150, 450], ['wisp', 220, 550],
                           ['ghost', 1100, 300], ['blob', 1130, 450], ['spiker', 1060, 550]];
          for (const [t, x, y] of minions) spawnEnemy(t, x, y, false);
          const ch = G.scene.add.image(820, 615, 'chest');
          ch.setDisplaySize(70, 58); ch.setDepth(3);
          G.chests.push({ sprite: ch });
          for (const [x, y] of [[430, 570], [910, 540], [310, 480]]) {
            const g = G.scene.add.image(x, y, 'gem');
            g.setDisplaySize(30, 30); g.setDepth(3);
            G.gems.push({ sprite: g, value: 3, vx: 0, vy: 0 });
          }
        }""")
        pg.wait_for_timeout(1300)
        pg.evaluate("""() => {
          // Freeze hit-flashes for the shot: with a dense horde + 7 auto-fire
          // weapons, some enemy is always mid white-flash (0.08s) and reads
          // as a white splat on the still. Staging-only: clear tints, park
          // all weapon cooldowns, mark orbit hits fresh, drop enemy bullets.
          G.enemies.forEach(function (e) { e.sprite.clearTint(); e.flashT = 0; e._orbitHit = G.time; });
          G.weapons.forEach(function (w) { w.cd = 5; });
          G.ebullets.forEach(function (b) { b.sprite.destroy(); }); G.ebullets = [];
          if (G.player) G.player.clearTint();
          if (G.boss) G.boss.burstCd = 5;
        }""")
        pg.wait_for_timeout(100)
        pg.evaluate("""() => {
          if (window._stageNums) window._stageNums.forEach(function (t) { t.destroy(); });
          window._stageNums = [[450, 280, '96', '#ffffff', '32px'], [830, 300, '140', '#ffd24a', '36px']].map(function (a) {
            return G.scene.add.text(a[0], a[1], a[2], { fontFamily: 'Arial Black, Arial', fontSize: a[4], color: a[3], stroke: '#000000', strokeThickness: 5 }).setOrigin(0.5).setDepth(25).setScrollFactor(0);
          });
        }""")
        pg.wait_for_timeout(120)
        print("boss state:", pg.evaluate("window.VH_DEBUG.state().phase"),
              pg.evaluate("window.G.boss ? window.G.boss.hp : null"))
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
print("shots-p1-retake3 done")
