#!/usr/bin/env python3
"""VOID HARVEST P1 polish re-capture: all 4 shots, restaged vs kit v2.
P1 scales the WORLD (hero 100x126, enemies x1.5, boss 660px, arena 1.5x),
camera stays zoom 1, so staging coords ARE screen coords (world == screen).
1-combat.jpg  hero dead centre (640,380), horde ring from ALL sides,
               elite w/ crown top-right (938,187), brute right (1094,350),
               spitter left (281,250), blobs bottom-left, gems/coins
               scattered, damage numbers.
2-levelup.jpg draft, reroll until Bolt Wand or Crown shows; hero stands
               below the cards (new in levelup.js).
3-boss.jpg    Leviathan at (640,200) -> 660px wide (52% of frame), spans
               y -130..530; hero at (640,600) -> y 537..663, BELOW the boss
               jaw with a gap; minions at the left/right edges; chest
               bottom-right of the hero; manual damage numbers on the boss
               face (damageBoss numbers would spawn at boss.y - radius =
               off-screen now).
4-gameover.jpg final score 52620 + recap + fallen hero at the bottom edge.
Output: screenshots/1-combat.jpg .. 4-gameover.jpg, JPEG 1280x720, <256 KiB."""
import subprocess, time, os, sys
from playwright.sync_api import sync_playwright

PORT = sys.argv[1] if len(sys.argv) > 1 else "8929"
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
        pg.on("console", lambda m: errs.append(f"console.{m.type}: {m.text}") if m.type == "error" else None)
        pg.goto(f"http://127.0.0.1:{PORT}/index.html", wait_until="networkidle")
        pg.wait_for_timeout(2000)

        def shot(name):
            pg.screenshot(path=os.path.join(OUT, name), type="jpeg", quality=88)
            print("shot:", name)

        # ---- 1. combat: hero dead centre, horde from ALL sides ----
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
          // Kit v2 SS1 anchor placements (world == screen).
          spawnEnemy('brute', 938, 187, true);   // elite w/ crown, top-right
          spawnEnemy('brute', 1094, 350, false); // armoured brute, right
          spawnEnemy('spitter', 281, 250, false);// spitter, left
          spawnEnemy('blob', 281, 469, false);   // blobs, bottom-left
          spawnEnemy('blob', 360, 500, false);
          spawnEnemy('spiker', 200, 380, false); // spiker, far left
          // Ring from ALL sides so the hero is surrounded, not left-heavy.
          const types = ['blob','spitter','dasher','brute','spiker','ghost','wisp'];
          for (let i = 0; i < 22; i++) {
            const a = (i / 22) * Math.PI * 2 + Math.random() * 0.25;
            const r = 130 + Math.random() * 150;
            spawnEnemy(types[i % types.length], cx + Math.cos(a) * r, cy + Math.sin(a) * r * 0.75, false);
          }
          // Scattered gems + coins around the hero.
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
          // A few close-in stragglers + fresh damage numbers right before the shot.
          const cx = 640, cy = 380;
          const types = ['blob','dasher','spitter','ghost','wisp'];
          for (let i = 0; i < 5; i++) {
            const a = Math.random() * Math.PI * 2, r = 100 + Math.random() * 60;
            spawnEnemy(types[i], cx + Math.cos(a) * r, cy + Math.sin(a) * r, false);
          }
          spawnDamageNumber(500, 300, 112, false);
          spawnDamageNumber(700, 480, 48, false);
          spawnDamageNumber(900, 480, 96, true);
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

        # ---- 3. boss wave 5: Leviathan big up top, hero BELOW its jaw ----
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
        pg.evaluate("""() => {
          if (!window.G.boss) return;
          // 84% HP so the bar shows a visible dip; freeze the chase so the
          // staged framing holds (staging-only state, no game change).
          window.G.boss.hp = 4200; window.G.boss.maxHp = 5000;
          window.G.boss.speed = 0;
          window.G.boss.sprite.setPosition(640, 200);
          window.VH_DEBUG.tp(640, 600);
        }""")
        pg.wait_for_timeout(300)
        print("boss:", pg.evaluate("window.G.boss ? [window.G.boss.sprite.x, window.G.boss.sprite.y, window.G.boss.hp] : null"),
              "player:", pg.evaluate("[window.G.player.x, window.G.player.y]"))
        pg.evaluate("""() => {
          // Minions at the left/right edges, kit v2 SS3.
          const minions = [['spitter', 180, 300], ['dasher', 150, 450], ['wisp', 220, 550],
                           ['ghost', 1100, 300], ['blob', 1130, 450], ['spiker', 1060, 550]];
          for (const [t, x, y] of minions) spawnEnemy(t, x, y, false);
          // Chest below-right of the hero + gems along the bottom.
          const ch = G.scene.add.image(820, 615, 'chest');
          ch.setDisplaySize(70, 58); ch.setDepth(3);
          G.chests.push({ sprite: ch });
          for (const [x, y] of [[430, 570], [910, 540], [310, 480]]) {
            const g = G.scene.add.image(x, y, 'gem');
            g.setDisplaySize(30, 30); g.setDepth(3);
            G.gems.push({ sprite: g, value: 3, vx: 0, vy: 0 });
          }
        }""")
        # Wait out the WAVE/BOSS toasts (fade at ~2400ms after setWave) so no
        # toast sits over the hero at shot time.
        pg.wait_for_timeout(1300)
        pg.evaluate("spawnDamageNumber(450, 280, 96, false); spawnDamageNumber(830, 300, 140, true);")
        pg.wait_for_timeout(300)
        print("boss state:", pg.evaluate("window.VH_DEBUG.state().phase"),
              pg.evaluate("window.G.boss ? window.G.boss.hp : null"),
              pg.evaluate("window.G.boss ? [window.G.boss.sprite.x, window.G.boss.sprite.y] : null"))
        shot("3-boss.jpg")

        # ---- 4. game over (same final numbers as v1) ----
        pg.evaluate("""window.VH_DEBUG.setStats({score: 52620, gold: 2450, goldEarned: 2450,
          kills: 1285, time: 402, wave: 7, bestCombo: 18, evolutions: 3, level: 12,
          feats: ['FIRST BLOOD','COMBO x10','BOSS SLAYER','EVOLUTION!','UNSTOPPABLE','GOLD RUSH'],
          arcana: 'moon',
          weapons: [{id:'scythe',level:5,evolved:true,evoName:'STORM REAPER',evoIcon:'icon-scythe',cd:0,angle:0},
            {id:'wand',level:5,evolved:true,evoName:'ARC LIGHTNING',evoIcon:'icon-wand',cd:0},
            {id:'blaze',level:4,evolved:false,cd:0},{id:'frost',level:3,evolved:false,cd:0},
            {id:'orbit',level:3,evolved:false,cd:0,angle:0}],
          passives: [{id:'heart',level:3},{id:'boots',level:3},{id:'magnet',level:2},
            {id:'tome',level:2},{id:'crown',level:1},{id:'clover',level:2}]})""")
        pg.evaluate("if (window.G.draft) { closeDraftUI(); window.G.phase = 'playing'; }")
        pg.evaluate("window.VH_DEBUG.forceGameOver()")
        pg.wait_for_timeout(1200)
        print("gameover state:", pg.evaluate("window.VH_DEBUG.state().phase"))
        shot("4-gameover.jpg")

        print("pageerrors:", errs)
        b.close()
finally:
    srv.terminate()

from PIL import Image
for f in ["1-combat.jpg", "2-levelup.jpg", "3-boss.jpg", "4-gameover.jpg"]:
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
print("shots-p1 done")
