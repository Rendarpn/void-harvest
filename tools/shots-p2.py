#!/usr/bin/env python3
"""VOID HARVEST P2 re-capture: all 4 shots, same names, JPEG 1280x720 <256 KiB.
P2 = FACING. Runtime facing is in the game code (loop.js updateHeroFacing /
faceEnemy, boss.js faceBoss + gaze pupils); this script only STAGES the
shots so the runtime logic lands on the intended direction, then pins it
with the capture-only faceLock as belt and braces:
- SS1: nearest foe is the elite brute UP-RIGHT of the hero (770,265,
  d~174; every other foe >=230px away), so the hero aims 'right' at it —
  back/three-quarter view like kit v2 SS1, scythe toward the elite.
  Left spitters face right, right dasher/brute face left (flipX).
- SS3: hero below the boss (640,600 vs boss 640,200); the boss is the
  nearest foe so the hero aims 'up' at it, and the boss pupils look DOWN.
  Side minions face the hero (left ones right, right ones left).
- SS2/SS4: P1b flow unchanged (draft hero front-facing; fallen hero).
The script ASSERTS the runtime aim picked the direction BEFORE the
faceLock is set (retry loop), so the shot proves the game code, not the
lock. P1/P1b invariants kept: staging flag, freeze, clamps, staged
numbers, draft geometry asserts, <256 KiB re-encode."""
import subprocess, time, os, sys
from playwright.sync_api import sync_playwright

PORT = sys.argv[1] if len(sys.argv) > 1 else "8941"
ROOT = os.path.expanduser("~/workspace/makefun/void-harvest/repo")
OUT = os.path.join(ROOT, "screenshots")
os.makedirs(OUT, exist_ok=True)

FREEZE_JS = """() => {
  // P1b freeze: park all damage sources, clear every tint, stop the
  // spawn director, and clamp every field object fully inside the frame.
  // G.staging (set right after start) already kills hit-flashes at the
  // source; this only removes in-flight visuals + edge strays.
  G.enemies.forEach(function (e) { e.sprite.clearTint(); e.flashT = 0; e._orbitHit = G.time; });
  G.weapons.forEach(function (w) { w.cd = 5; });
  G.shots.forEach(function (s) { s.sprite.destroy(); }); G.shots = [];
  G.ebullets.forEach(function (b) { b.sprite.destroy(); }); G.ebullets = [];
  if (G.player) G.player.clearTint();
  if (G.boss) { G.boss.burstCd = 5; G.boss.flashT = 0; G.boss.sprite.clearTint(); }
  G.spawnTimer = 5; G.eliteTimer = 30;
  // C4: nothing half-cut at the frame edges. Enemies keep a 70px centre
  // margin (an elite brute's radius is 69px, so x>=70 is fully inside).
  G.enemies.forEach(function (e) {
    var s = e.sprite;
    s.x = Math.max(70, Math.min(1210, s.x));
    s.y = Math.max(140, Math.min(660, s.y));
    if (e.crown) e.crown.setPosition(s.x, s.y - e.radius - 8);
  });
  [G.gems, G.coins].forEach(function (list) {
    list.forEach(function (it) {
      it.sprite.x = Math.max(40, Math.min(1240, it.sprite.x));
      it.sprite.y = Math.max(140, Math.min(680, it.sprite.y));
    });
  });
  G.chests.forEach(function (it) {
    it.sprite.x = Math.max(45, Math.min(1235, it.sprite.x));
    it.sprite.y = Math.max(140, Math.min(680, it.sprite.y));
  });
}"""

FACE_JS = """() => {
  // P2: apply the runtime facing code once on demand (it also runs every
  // frame in the loop): every enemy flips/leans toward the hero, the boss
  // tilts + its gaze pupils track the hero.
  G.enemies.forEach(function (e) { faceEnemy(e); });
  if (G.boss) faceBoss(G.boss);
}"""

def assert_aim(pg, want, label, tries=6):
    # P2: the RUNTIME aim logic must pick `want` on its own (faceLock not
    # set yet). Retry briefly: headless frames are slow, facing settles a
    # few frames after the spawns land.
    for i in range(tries):
        got = pg.evaluate("window.G.facing")
        aim = pg.evaluate("window.VH_DEBUG.state().aimTarget")
        print(f"aim {label} try {i}: facing={got} aimTarget={aim} (want {want})")
        if got == want:
            return
        pg.wait_for_timeout(150)
    raise AssertionError(f"aim {label}: runtime facing never became {want}, last={got}")

CLAMP_PROPS_JS = """() => {
  // SS4 only: enemies/boss are gone at game over; clamp leftover props.
  [G.gems, G.coins].forEach(function (list) {
    list.forEach(function (it) {
      it.sprite.x = Math.max(40, Math.min(1240, it.sprite.x));
      it.sprite.y = Math.max(140, Math.min(680, it.sprite.y));
    });
  });
  G.chests.forEach(function (it) {
    it.sprite.x = Math.max(45, Math.min(1235, it.sprite.x));
    it.sprite.y = Math.max(140, Math.min(680, it.sprite.y));
  });
}"""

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

        # ---- 1. combat (P1 staging, retake3 freeze + P1b staging flag) ----
        pg.evaluate("window.VH_DEBUG.start()")
        pg.evaluate("window.VH_DEBUG.setStaging(true)")
        print("staging on:", pg.evaluate("window.VH_DEBUG.state().staging"))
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
          // P2: the NEAREST foe is the elite brute UP-RIGHT (770,265,
          // d~174) so the hero aims 'right' at it, scythe toward the
          // elite like kit v2 SS1. Every other foe is >=230px away.
          spawnEnemy('brute', 770, 265, true);
          // Up-right cluster around the elite (kit: elite top-right).
          spawnEnemy('brute', 950, 200, false);
          spawnEnemy('spitter', 900, 340, false);
          spawnEnemy('ghost', 1010, 260, false);
          // Left spitters spit right, at the hero (flipX false).
          spawnEnemy('spitter', 281, 250, false);
          spawnEnemy('spitter', 300, 470, false);
          spawnEnemy('blob', 360, 500, false);
          spawnEnemy('spiker', 200, 380, false);
          // Right dasher + brute face LEFT, at the hero (flipX true).
          spawnEnemy('dasher', 1050, 300, false);
          spawnEnemy('brute', 1094, 380, false);
          // Ring: r 230-300, all sectors — never nearer than the elite.
          const types = ['blob','spitter','dasher','brute','spiker','ghost','wisp'];
          for (let i = 0; i < 22; i++) {
            const a = (i / 22) * Math.PI * 2 + Math.random() * 0.25;
            const r = 230 + Math.random() * 70;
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
        # P2: no extra close spawns — the elite brute must stay the
        # nearest foe so the hero keeps aiming up-right at it.
        pg.wait_for_timeout(180)
        pg.evaluate(FREEZE_JS)
        pg.wait_for_timeout(100)
        # P2: runtime aim must already face 'right' (elite up-right)
        # BEFORE the lock is set; then pin it + face every enemy.
        assert_aim(pg, "right", "SS1 hero->elite up-right")
        pg.evaluate("window.VH_DEBUG.setFaceLock('right')")
        pg.evaluate(FACE_JS)
        pg.wait_for_timeout(150)
        print("SS1 facing:", pg.evaluate("window.G.facing"),
              "| elite flipX:", pg.evaluate("G.enemies.filter(function(e){return e.elite;}).map(function(e){return e.sprite.flipX;})"),
              "| dasher flipX (right of hero, want true):",
              pg.evaluate("G.enemies.filter(function(e){return e.type.id==='dasher';}).map(function(e){return [Math.round(e.sprite.x), e.sprite.flipX];})"),
              "| spitter flipX (left of hero, want false):",
              pg.evaluate("G.enemies.filter(function(e){return e.type.id==='spitter';}).map(function(e){return [Math.round(e.sprite.x), e.sprite.flipX];})"))
        pg.evaluate("""() => {
          // Persistent staged numbers (no fade tween): Playwright's shot
          // latency eats spawnDamageNumber's 650ms fade, so plain text.
          window._stageNums = [[500, 300, '112', '#ffffff', '32px'], [700, 480, '48', '#ffffff', '32px'], [900, 480, '96', '#ffd24a', '36px']].map(function (a) {
            return G.scene.add.text(a[0], a[1], a[2], { fontFamily: 'Arial Black, Arial', fontSize: a[4], color: a[3], stroke: '#000000', strokeThickness: 5 }).setOrigin(0.5).setDepth(25).setScrollFactor(0);
          });
        }""")
        pg.wait_for_timeout(120)
        print("combat state:", pg.evaluate("window.VH_DEBUG.state()"))
        print("combat white-flash check (any enemy tintFill / flashT>0):",
              pg.evaluate("G.enemies.some(function (e) { return e.sprite.tintFill || e.flashT > 0; })"))
        shot("1-combat.jpg")
        # Staged numbers are shot-only: destroy them so they cannot leak
        # into the draft (SS2) or game-over (SS4) frames as stray digits.
        pg.evaluate("if (window._stageNums) { window._stageNums.forEach(function (t) { t.destroy(); }); window._stageNums = null; }")
        pg.evaluate("window.VH_DEBUG.setFaceLock(null)")  # P2: SS1 lock ends here

        # ---- 2. level-up draft (P1 flow; P1b layout in game code) ----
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
        # P1b geometry assert: title text-box top >= panel bottom (136) + 20,
        # middle card frame top edge >= title glyph bottom (~199).
        geom = pg.evaluate("""() => {
          var t = G.draft.title, f = G.draft.items[0];
          return { titleY: t.y, titleTop: t.y - t.height / 2,
                   cardTop: f.y - f.displayHeight / 2,
                   cardBottom: f.y + f.displayHeight / 2 };
        }""")
        print("draft geometry:", geom)
        assert geom["titleTop"] >= 156, geom  # 136 panel bottom + 20 gap
        assert geom["cardTop"] >= 205, geom    # clear of title glyphs (~199)
        print("draft state:", pg.evaluate("window.VH_DEBUG.state().phase"))
        shot("2-levelup.jpg")
        pg.keyboard.press("1")
        pg.wait_for_timeout(1200)

        # ---- 3. boss wave 5 (P1 staging + P1b freeze) ----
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
          // P2: silently clear the SS1 horde (no score/kills change) so
          // the boss is the nearest foe, and park the director so no edge
          // spawn can steal the aim mid-staging (a bottom-edge spawn can
          // land 30px from the hero). Minions below are staged speed 0
          // (same precedent as boss speed 0 in P1b) so none walks into
          // aim range; their facing still comes from the runtime code.
          G.enemies.forEach(function (e) { if (e.crown) e.crown.destroy(); e.sprite.destroy(); });
          G.enemies = [];
          G.spawnTimer = 5; G.eliteTimer = 30;
        }""")
        pg.wait_for_timeout(300)
        pg.evaluate("""() => {
          const minions = [['spitter', 180, 300], ['dasher', 150, 450], ['wisp', 220, 550],
                           ['ghost', 1100, 300], ['blob', 1130, 450], ['spiker', 1060, 550]];
          for (const [t, x, y] of minions) { var _e = spawnEnemy(t, x, y, false); _e.speed = 0; }
          const ch = G.scene.add.image(820, 615, 'chest');
          ch.setDisplaySize(70, 58); ch.setDepth(3);
          G.chests.push({ sprite: ch });
          for (const [x, y] of [[430, 570], [910, 540], [310, 480]]) {
            const g = G.scene.add.image(x, y, 'gem');
            g.setDisplaySize(30, 30); g.setDepth(3);
            G.gems.push({ sprite: g, value: 3, vx: 0, vy: 0 });
          }
        }""")
        pg.wait_for_timeout(800)
        pg.evaluate(FREEZE_JS)
        pg.wait_for_timeout(100)
        # P2: the boss is the nearest foe (hero 640,600; boss 640,200;
        # minions >=500px away), so the runtime aim must face 'up' at it
        # BEFORE the lock; then pin it + face boss/minions. Pupils must
        # sit BELOW the eye centres (hero is below the boss).
        assert_aim(pg, "up", "SS3 hero->boss above")
        pg.evaluate("window.VH_DEBUG.setFaceLock('up')")
        pg.evaluate(FACE_JS)
        pg.wait_for_timeout(150)
        print("SS3 facing:", pg.evaluate("window.G.facing"),
              "| boss angle:", pg.evaluate("window.G.boss.sprite.angle"),
              "| boss pupils:", pg.evaluate("[window.G.boss.pupils[0].x, window.G.boss.pupils[0].y, window.G.boss.pupils[1].x, window.G.boss.pupils[1].y, window.G.boss.sprite.x, window.G.boss.sprite.y]"),
              "| minion flipX (left want false, right want true):",
              pg.evaluate("G.enemies.map(function(e){return [e.type.id, Math.round(e.sprite.x), e.sprite.flipX];})"))
        pg.evaluate("""() => {
          if (window._stageNums) window._stageNums.forEach(function (t) { t.destroy(); });
          window._stageNums = [[450, 280, '96', '#ffffff', '32px'], [830, 300, '140', '#ffd24a', '36px']].map(function (a) {
            return G.scene.add.text(a[0], a[1], a[2], { fontFamily: 'Arial Black, Arial', fontSize: a[4], color: a[3], stroke: '#000000', strokeThickness: 5 }).setOrigin(0.5).setDepth(25).setScrollFactor(0);
          });
        }""")
        pg.wait_for_timeout(120)
        print("boss state:", pg.evaluate("window.VH_DEBUG.state().phase"),
              pg.evaluate("window.G.boss ? window.G.boss.hp : null"))
        print("boss white-flash check (any enemy tintFill / flashT>0, boss tint):",
              pg.evaluate("G.enemies.some(function (e) { return e.sprite.tintFill || e.flashT > 0; })"),
              pg.evaluate("window.G.boss ? window.G.boss.sprite.tintFill : null"))
        shot("3-boss.jpg")
        # Same leak guard as SS1: staged numbers must not survive into SS4.
        pg.evaluate("if (window._stageNums) { window._stageNums.forEach(function (t) { t.destroy(); }); window._stageNums = null; }")
        pg.evaluate("window.VH_DEBUG.setFaceLock(null)")  # P2: SS3 lock ends here

        # ---- 4. game over (P1 numbers; P1b lifted fallen hero in game code) ----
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
        pg.evaluate(CLAMP_PROPS_JS)
        print("gameover state:", pg.evaluate("window.VH_DEBUG.state().phase"))
        print("fallen hero:", pg.evaluate("window.G.gameOverUI ? [window.G.gameOverUI.fallen.y, window.G.gameOverUI.fallen.displayWidth, window.G.gameOverUI.fallen.displayHeight] : null"))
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
print("shots-p2 done")
