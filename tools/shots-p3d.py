#!/usr/bin/env python3
"""VOID HARVEST P3d re-capture (hero 124x156, P3d polish): all 4 shots, same names, JPEG 1280x720 <256 KiB.
P3d = P3c staging + bigger hero (124x156, was 100x126) + orbit arcs/blades scaled x1.24. The game code changed (dark arena, big orbit
ring + bolts, magenta boss eyes, top-edge boss bar, dramatic game over,
glowing draft cards); this script only STAGES the shots denser so the new
runtime visuals land the way kit v1 frames them:
- SS1: horde 61 strong (was 50) — ring 36 + 4 edge spawns + 10 corner
  spawns (Rendi: fill the empty corners) + clusters, solid types only
  (no ghost: its phase blink reads as a faint smudge), weapons parked the
  instant the horde lands so auto-fire cannot thin it before the freeze.
  Nearest foe is still the elite brute UP-RIGHT (770,265, d~174; every other
  foe >=230px away), so the hero aims 'right' at it. 6 staged damage
  numbers, 36-40px (P3 numbers read at 300px).
P3d staging deltas vs P3c (game code only grew the hero; staging must keep
the same gaps):
- SS3: the boss is staged at y190 (was 200): boss art bottom 190+330=520,
  hero top 600-78=522 -> 2px clear. At y200 the 156-tall hero's head would
  overlap the boss art by 8px. Boss d410 from the hero still beats every
  minion (>=446px), so the aim stays 'up'.
- SS1: elite brute (770,265) d~174 still clears the bigger hero (gap ~35px);
  ring foes r230-310 unchanged; staged numbers clear the 124x156 hero box
  (x578-702, y302-458).
- SS3: 18 minions (was 12) spread across the lower third + sides, every one
  >=400px from the hero so the boss (d410, steal threshold <370) stays the
  nearest foe and the hero keeps aiming 'up'. 3 staged numbers, 36-40px.
- SS2/SS4: P1b/P2 flow unchanged (draft geometry asserts, fallen hero).
Facing asserts (P2) kept: runtime aim must pick the direction BEFORE the
faceLock is set. P1/P1b invariants kept: staging flag, freeze, clamps,
staged numbers, draft geometry asserts, <256 KiB re-encode."""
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
  // P3: also clear stale toasts (WAVE / ELITE / FEAT) — they would sit on
  // the orbit ring (SS1/SS3) and read as clutter in the still.
  if (G.hud && G.hud.toasts) { G.hud.toasts.forEach(function (t) { t.destroy(); }); G.hud.toasts = []; }
  G.enemies.forEach(function (e) { e.sprite.clearTint(); e.flashT = 0; e._orbitHit = G.time; });
  // P3c: ghosts phase-blink (alpha 0.35 for 1.2s of every 4s) — a still
  // can catch one mid-blink as a faint smudge (SS1 top-left, SS3 sides).
  // Park every ghost in its solid phase for the shot (staging only:
  // phaseT 2.0 stays solid for 2s of game time, the shot lands inside).
  G.enemies.forEach(function (e) { if (e.type.id === 'ghost') { e.phaseT = 2; e.sprite.setAlpha(1); } });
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
        # P3d: WAIT FOR BOOT before start(). Phaser's createGame runs on a
        # later RAF tick; if VH_DEBUG.start() lands before it, startRun()
        # runs on the unbooted game (player null, guarded) and createGame
        # then clobbers phase back to 'title' — the SS1 aim assert fails
        # with facing 'down' / aimTarget None and no error anywhere.
        # (Hit twice in a row once the VM got loaded; P3c never saw it
        # because boot always won the race on a quiet machine.)
        for _bi in range(30):
            if pg.evaluate("!!window.G.player"):
                break
            pg.wait_for_timeout(500)
        print("booted (player present):", pg.evaluate("!!window.G.player"))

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
          // Left spitters face right, at the hero (spitter-face rotated 180).
          spawnEnemy('spitter', 281, 250, false);
          spawnEnemy('spitter', 300, 470, false);
          spawnEnemy('blob', 360, 500, false);
          spawnEnemy('spiker', 200, 380, false);
          // Right dasher + brute face LEFT, at the hero (dasher nose ~180, brute-left profile).
          spawnEnemy('dasher', 1050, 300, false);
          spawnEnemy('brute', 1094, 380, false);
          // P3: edge spawns so the horde fills the frame to the edges like
          // kit v1 SS1 (all >=560px from the hero, never near the elite).
          spawnEnemy('blob', 95, 230, false);
          spawnEnemy('spitter', 1185, 240, false);
          spawnEnemy('dasher', 110, 560, false);
          spawnEnemy('brute', 1170, 570, false);
          // P3c+Rendi: corner pack — the frame corners were empty grid
          // (top-left, bottom-left, bottom-right). 10 more foes, varied
          // types incl. an elite, all >=319px from the hero so the elite
          // brute (d~174) still owns the aim, all clear of the HUD panels
          // (top y<140, bottom slots y>630), staged numbers and each
          // other (>=76px apart, radii summed). Facing comes from the
          // runtime faceEnemy (P3c) via FREEZE_JS below, like the rest.
          spawnEnemy('brute', 170, 160, false);
          spawnEnemy('ghost', 280, 150, false);
          spawnEnemy('dasher', 180, 300, false);
          spawnEnemy('spitter', 110, 330, false);
          spawnEnemy('brute', 230, 555, true); // ELITE, bottom-left
          spawnEnemy('ghost', 110, 470, false);
          spawnEnemy('spitter', 1150, 480, false);
          spawnEnemy('charger', 1060, 530, false);
          spawnEnemy('ghost', 1000, 590, false);
          spawnEnemy('blob', 880, 590, false);
          // Ring: r 230-310, all sectors — never nearer than the elite.
          // P3: 36 in the ring (was 22), solid types only — no 'ghost',
          // whose 1.2s phase blink (alpha 0.35) reads as a faint smudge
          // and thins the horde visually.
          const types = ['blob','spitter','dasher','brute','spiker','wisp','charger','healer','splitter'];
          for (let i = 0; i < 36; i++) {
            const a = (i / 36) * Math.PI * 2 + Math.random() * 0.25;
            const r = 230 + Math.random() * 80;
            spawnEnemy(types[i % types.length], cx + Math.cos(a) * r, cy + Math.sin(a) * r * 0.75, false);
          }
          // P3: park the weapons + director the instant the horde lands —
          // auto-fire (wand/frost/storm/missiles) thinned the P2 horde by
          // ~10 kills in the ~1.3s before the freeze. The orbit blades
          // cannot reach the ring (radius ~64-76 vs ring >=230), so the
          // freeze below only has to stop the shooters.
          G.weapons.forEach(function (w) { w.cd = 5; });
          G.spawnTimer = 5; G.eliteTimer = 30;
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
              "| elite texture (want brute-left):", pg.evaluate("G.enemies.filter(function(e){return e.elite;}).map(function(e){return e.sprite.texture.key;})"),
              "| dasher nose angle (right of hero, want ~180):",
              pg.evaluate("G.enemies.filter(function(e){return e.type.id==='dasher';}).map(function(e){var a=e.sprite.angle; var n=e.sprite.flipX ? ((180+a+180)%360)-180 : a; return [Math.round(e.sprite.x), Math.round(n)];})"),
              "| spitter texture+angle (left of hero, want spitter-face/180):",
              pg.evaluate("G.enemies.filter(function(e){return e.type.id==='spitter';}).map(function(e){return [Math.round(e.sprite.x), e.sprite.texture.key, Math.round(e.sprite.angle)];})"),
              "| brute textures (right of hero want *-left):",
              pg.evaluate("G.enemies.filter(function(e){return e.type.id==='brute';}).map(function(e){return [Math.round(e.sprite.x), e.sprite.texture.key];})"))
        pg.evaluate("""() => {
          // Persistent staged numbers (no fade tween): Playwright's shot
          // latency eats spawnDamageNumber's 650ms fade, so plain text.
          // P3: 6 numbers, 36-40px — kit v1 SS1 is full of readable damage
          // figures; the P2 trio at 32px was too sparse and too small.
          window._stageNums = [[480, 280, '112', '#ffffff', '36px'], [700, 500, '48', '#ffffff', '36px'], [920, 470, '96', '#ffd24a', '40px'], [400, 450, '128', '#ffffff', '36px'], [880, 240, '214', '#ffd24a', '40px'], [1020, 400, '64', '#ffffff', '36px']].map(function (a) {
            return G.scene.add.text(a[0], a[1], a[2], { fontFamily: 'Arial Black, Arial', fontSize: a[4], color: a[3], stroke: '#000000', strokeThickness: 5 }).setOrigin(0.5).setDepth(25).setScrollFactor(0);
          });
        }""")
        pg.wait_for_timeout(120)
        print("combat state:", pg.evaluate("window.VH_DEBUG.state()"))
        print("P3d hero SS1 (want 124x156):", pg.evaluate("[window.G.player.displayWidth, window.G.player.displayHeight]"),
              "| brute sizes:", pg.evaluate("G.enemies.filter(function(e){return e.type.id==='brute' && !e.elite;}).map(function(e){return e.sprite.displayWidth;})"))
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
          window.G.boss.sprite.setPosition(640, 190);  // P3d: y190 keeps 2px clear of the 156-tall hero top (522)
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
          // P3c+Rendi: 6 more minions for the empty lower sides (3 left,
          // 3 right, mirrored). Every one is >=446px from the hero
          // (640,600) so the boss (d400) stays the nearest foe and the
          // runtime aim keeps facing 'up' at it; all clear of the boss
          // sprite (x 310-970), the chest (820,615), the gems and the
          // staged numbers, >=76px from every other minion. Speed 0
          // like the rest, facing still from the runtime code.
          const minions = [['spitter', 140, 300], ['dasher', 110, 430], ['wisp', 160, 560],
                           ['blob', 240, 640], ['ghost', 90, 640],
                           ['ghost', 1140, 300], ['blob', 1170, 430], ['spiker', 1120, 560],
                           ['spitter', 1040, 640], ['dasher', 1190, 640],
                           ['wisp', 360, 280], ['blob', 920, 280],
                           ['healer', 200, 360], ['charger', 220, 450], ['wisp', 85, 545],
                           ['brute', 1060, 450], ['healer', 1080, 360], ['wisp', 1195, 545]];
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
              "| minion facing (texture + angle, all must point at hero 640,600):",
              pg.evaluate("G.enemies.map(function(e){return [e.type.id, Math.round(e.sprite.x), e.sprite.texture.key, Math.round(e.sprite.angle)];})"))
        pg.evaluate("""() => {
          if (window._stageNums) window._stageNums.forEach(function (t) { t.destroy(); });
          // P3: 3 numbers, 36-40px (was 2 at 32/36px).
          window._stageNums = [[450, 280, '96', '#ffffff', '36px'], [830, 300, '140', '#ffd24a', '40px'], [980, 430, '88', '#ffffff', '36px']].map(function (a) {
            return G.scene.add.text(a[0], a[1], a[2], { fontFamily: 'Arial Black, Arial', fontSize: a[4], color: a[3], stroke: '#000000', strokeThickness: 5 }).setOrigin(0.5).setDepth(25).setScrollFactor(0);
          });
        }""")
        pg.wait_for_timeout(120)
        print("boss state:", pg.evaluate("window.VH_DEBUG.state().phase"),
              pg.evaluate("window.G.boss ? window.G.boss.hp : null"))
        print("P3d hero SS3 (want 124x156, top 522, boss bottom 520):", pg.evaluate("[window.G.player.displayWidth, window.G.player.displayHeight, Math.round(window.G.player.y - window.G.player.displayHeight / 2), Math.round(window.G.boss.sprite.y + window.G.boss.sprite.displayHeight / 2)]"))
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
print("shots-p3d done")
