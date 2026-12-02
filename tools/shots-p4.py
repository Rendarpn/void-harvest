#!/usr/bin/env python3
"""VOID HARVEST P4 re-capture: hero-first COVER (1-boss.jpg) + SURGE combat
(3-combat.jpg) + game over (4-gameover.jpg). SS2 (2-levelup.jpg) NOT
recaptured — it still goes to a tmpdir and MUST stay byte-identical to P3f
(asserted at the end).
P4 = the breakthrough round:
- COVER re-stage, hero-first: the hero renders 190x240 (was 124x156) at
  (640,480), dead centre, point-blank under the boss chin — the hero is the
  subject, the Leviathan (380px, was 480, at y215) looms behind him. 26
  minions hold the edges (>=358px from the hero, so the boss at 265px stays
  the nearest foe and the runtime aim still faces 'up'). A quiet VOID
  SURGE burns in the cover too (counter + wash + ring, no flash/toast).
- COMBAT (3-combat.jpg) now shows VOID SURGE live: triggerSurge(2) right
  before the shot — big centre flash, SURGE x2 counter + timer top-right,
  magenta wash + hero ring. Toasts are destroyed right after the trigger
  so they cannot clutter the bottom band.
- GAME OVER: final score 44 -> 56px, feats gain VOID SURGE.
Facing asserts (P2) kept; P1/P1b invariants kept; <256 KiB re-encode."""
import subprocess, time, os, sys
from playwright.sync_api import sync_playwright

PORT = sys.argv[1] if len(sys.argv) > 1 else "8943"
ROOT = os.path.expanduser("~/workspace/makefun/void-harvest/repo")
OUT = os.path.join(ROOT, "screenshots")
TMP = os.path.join(os.path.expanduser("~/workspace/makefun/tmpdir"), "void-harvest-p4")
os.makedirs(OUT, exist_ok=True)
os.makedirs(TMP, exist_ok=True)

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

        def shot_tmp(name):
            # P3f: SS1/SS3 staging still runs (identical backdrops) but the
            # shots land in tmpdir — screenshots/ keeps the P3e files until
            # the git-mv cover swap renames them byte-identical.
            pg.screenshot(path=os.path.join(TMP, name), type="jpeg", quality=88)
            print("shot (tmp sanity only):", name)

        # ---- 1. combat (P3e restage: HALO + outer 2/3 + bottom, no ring) ----
        # P3e: park the spawn director + elite timer in the SAME evaluate
        # as start() — a RAF tick between the two lets the director spawn
        # a stray foe (run 1: an ELITE dasher + a kill, horde 62 not 61).
        pg.evaluate("window.VH_DEBUG.start(); G.spawnTimer = 5; G.eliteTimer = 30;")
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
          // P3e: NO ring. Hero (640,380) gets a halo: the nearest foe is
          // the elite brute up-right (860,250, d~255) and EVERY other foe
          // is >=270px away, so the hero aims 'right' at the densest
          // cluster and the 30px aim stickiness can never be stolen while
          // the horde walks in (~1s of movement before the freeze).
          // The horde (61, same as P3d) lives in the OUTER 2/3 + BOTTOM:
          // dense up-right cluster (aim target), left/right edge columns,
          // top corners, mid-outer stragglers, and a bottom band split
          // LEFT/RIGHT of the hero (x<=390 / x>=860) so no ring forms
          // under him. Brutes only where spacing >=105px (radius 51).
          const horde = [
            // up-right cluster (aim target zone): elite + 6, d>=255.
            ['brute', 860, 250, true], ['brute', 950, 195, false],
            ['spitter', 920, 340, false], ['ghost', 1010, 260, false],
            ['dasher', 990, 360, false], ['brute', 835, 175, false],
            ['spiker', 1020, 320, false],
            // right edge column (8).
            ['blob', 1150, 200, false], ['spitter', 1180, 330, false],
            ['dasher', 1140, 410, false], ['brute', 1170, 560, false],
            ['charger', 1080, 600, false], ['spitter', 1195, 480, false],
            ['ghost', 1100, 250, false], ['blob', 1160, 160, false],
            // left edge column (8).
            ['spitter', 120, 200, false], ['blob', 90, 330, false],
            ['spiker', 140, 400, false], ['brute', 100, 580, false],
            ['dasher', 220, 600, false], ['ghost', 85, 480, false],
            ['spitter', 180, 250, false], ['charger', 110, 160, false],
            // bottom band, LEFT of the hero (9): 3x3 grid, 90px columns,
            // 75px rows; types picked so neighbouring radii never sum
            // past the spacing (no brutes in the band). x<=350 keeps the
            // halo clear below the hero.
            ['blob', 160, 475, false], ['spitter', 250, 475, false],
            ['dasher', 340, 475, false], ['wisp', 170, 550, false],
            ['blob', 255, 550, false], ['spiker', 345, 550, false],
            ['ghost', 165, 625, false], ['charger', 250, 625, false],
            ['healer', 335, 625, false],
            // bottom band, RIGHT of the hero (9): mirror of the left.
            ['blob', 930, 475, false], ['spitter', 1020, 475, false],
            ['dasher', 1110, 475, false], ['wisp', 930, 550, false],
            ['blob', 1015, 550, false], ['spiker', 1105, 550, false],
            ['ghost', 935, 625, false], ['charger', 1020, 625, false],
            ['healer', 1110, 625, false],
            // top corners (6), clear of the HUD panels (y>=150).
            ['dasher', 280, 155, false], ['ghost', 170, 165, false],
            ['spitter', 380, 160, false], ['wisp', 1000, 155, false],
            ['brute', 1110, 165, false], ['blob', 900, 160, false],
            // mid-outer stragglers (14): two side pockets at d 300-430
            // (never a ring — the top-centre stays halo, the bottom
            // centre stays halo), plus one each low on the sides.
            ['blob', 300, 300, false], ['spitter', 280, 420, false],
            ['blob', 230, 240, false], ['dasher', 380, 270, false],
            ['charger', 360, 350, false],
            ['splitter', 430, 620, false],
            ['wisp', 980, 300, false], ['charger', 1000, 420, false],
            ['blob', 1050, 240, false], ['dasher', 900, 270, false],
            ['wisp', 960, 460, false], ['splitter', 905, 440, false],
            ['wisp', 1050, 520, false],
            ['dasher', 850, 620, false],
          ];
          for (const [t, x, y, el] of horde) spawnEnemy(t, x, y, el);
          // P3: park the weapons + director the instant the horde lands —
          // auto-fire (wand/frost/storm/missiles) thinned the P2 horde by
          // ~10 kills in the ~1.3s before the freeze. The orbit blades
          // cannot reach the outer horde (radius ~75 vs horde >=255), so
          // the freeze below only has to stop the shooters.
          G.weapons.forEach(function (w) { w.cd = 5; });
          G.spawnTimer = 5; G.eliteTimer = 30;
          for (let i = 0; i < 10; i++) {
            const a = Math.random() * Math.PI * 2, r = 200 + Math.random() * 120;
            const g = G.scene.add.image(640 + Math.cos(a) * r, 380 + Math.sin(a) * r * 0.75, 'gem');
            g.setDisplaySize(30, 30); g.setDepth(3);
            G.gems.push({ sprite: g, value: 5, vx: 0, vy: 0 });
          }
          for (let i = 0; i < 6; i++) {
            const a = Math.random() * Math.PI * 2, r = 200 + Math.random() * 120;
            const c = G.scene.add.image(640 + Math.cos(a) * r, 380 + Math.sin(a) * r * 0.75, 'coin');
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
        print("SS1 horde:", pg.evaluate("window.G.enemies.length"),
              "| nearest 3 (want elite ~255, rest >=270):",
              pg.evaluate("G.enemies.map(function(e){return Math.round(Math.hypot(e.sprite.x-640, e.sprite.y-380));}).sort(function(a,b){return a-b;}).slice(0,3)"),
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
          // P3e: positions re-laid for the halo layout — all clear of the
          // 124x156 hero box (x578-702, y302-458) and over the horde.
          // P4: '112' (430,330) and '214' (950,300) moved clear of the
          // surge flash (640,210, spans ~x390-890, y178-242).
          window._stageNums = [[430, 330, '112', '#ffffff', '36px'], [920, 470, '96', '#ffd24a', '40px'], [400, 450, '128', '#ffffff', '36px'], [950, 300, '214', '#ffd24a', '40px'], [1020, 400, '64', '#ffffff', '36px'], [300, 520, '48', '#ffffff', '36px']].map(function (a) {
            return G.scene.add.text(a[0], a[1], a[2], { fontFamily: 'Arial Black, Arial', fontSize: a[4], color: a[3], stroke: '#000000', strokeThickness: 5 }).setOrigin(0.5).setDepth(25).setScrollFactor(0);
          });
          // P3e: phase the orbit arcs BEHIND the hero (he faces right, so
          // behind = left, angle PI). Scythe sweep centre = base+0.9, so
          // base = PI-0.9 = 2.24; Void Orbit sweep centre = ob+1.05 with
          // ob = angle+0.6, so angle = PI-1.05-0.6 = 1.49. Set LAST (the
          // angle advances 2.6 rad/s, so the shot lands ~0.3 rad later —
          // the 149deg sweep still sits behind the hero).
          var sc = G.weapons.filter(function (w) { return w.id === 'scythe'; })[0];
          var vo = G.weapons.filter(function (w) { return w.id === 'orbit'; })[0];
          if (sc) sc.angle = 2.24;
          if (vo) vo.angle = 1.49;
        }""")
        pg.wait_for_timeout(120)
        print("combat state:", pg.evaluate("window.VH_DEBUG.state()"))
        print("P3e hero SS1 (want 124x156):", pg.evaluate("[window.G.player.displayWidth, window.G.player.displayHeight]"),
              "| brute sizes:", pg.evaluate("G.enemies.filter(function(e){return e.type.id==='brute' && !e.elite;}).map(function(e){return e.sprite.displayWidth;})"),
              "| scythe angle (want ~2.24+drift):", pg.evaluate("G.weapons.filter(function(w){return w.id==='scythe';})[0].angle.toFixed(2)"),
              "| orbit angle (want ~1.49+drift):", pg.evaluate("G.weapons.filter(function(w){return w.id==='orbit';})[0].angle.toFixed(2)"))
        print("combat white-flash check (any enemy tintFill / flashT>0):",
              pg.evaluate("G.enemies.some(function (e) { return e.sprite.tintFill || e.flashT > 0; })"))
        # P4: trigger the surge LAST, right before the shot — the slow
        # prints above it used to sit between trigger and shot, and one
        # run let the 900ms flash delay + 500ms fade finish first (the
        # flash was already destroyed: "pinned: None"). Triggering here
        # leaves ~300ms to the shot, inside the delay.
        pg.evaluate("window.VH_DEBUG.triggerSurge(2, false)")
        pg.wait_for_timeout(150)
        pg.evaluate("if (G.hud && G.hud.toasts) { G.hud.toasts.forEach(function (t) { t.destroy(); }); G.hud.toasts = []; }")
        print("surge combat:", pg.evaluate("window.VH_DEBUG.state().surgeActive"),
              pg.evaluate("window.VH_DEBUG.state().surgeLevel"),
              pg.evaluate("window.G.hud.surgeText ? window.G.hud.surgeText.visible : null"),
              pg.evaluate("window.G.hud.surgeText ? window.G.hud.surgeText.text : null"),
              pg.evaluate("window.G.hud.surgeTime ? window.G.hud.surgeTime.text : null"))
        # P4: pin the surge flash at full alpha for the shot — the fade
        # tween is racy against the slow headless evaluates, and the first
        # capture caught the flash mid-fade (a faint watermark). If the
        # tween already destroyed it, rebuild it statically (same style).
        pg.evaluate("""() => {
          if (!window.G.surgeFx) return;
          var f = window.G.surgeFx.flash;
          if (!f) {
            f = window.G.scene.add.text(640, 210, 'VOID SURGE x' + window.G.surgeLevel, {
              fontFamily: 'Arial Black, Arial', fontSize: '64px', color: '#ff4ad8',
              stroke: '#12081f', strokeThickness: 8,
              shadow: { offsetX: 0, offsetY: 0, color: '#ff2e9e', blur: 24, stroke: true, fill: true },
            }).setOrigin(0.5).setDepth(26).setScrollFactor(0);
            window.G.surgeFx.flash = f;
          } else {
            window.G.scene.tweens.killTweensOf(f);
            f.setAlpha(1);
          }
        }""")
        print("flash alpha pinned:", pg.evaluate("window.G.surgeFx && window.G.surgeFx.flash ? window.G.surgeFx.flash.alpha : null"))
        shot("3-combat.jpg")  # P4: combat is re-shot with the surge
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
        pg.evaluate("""() => {
          // P3f: rig the draft to the P3e trio (Missile Swarm Lv1, Bolt
          // Wand Lv3, Tome Lv1) — a random roll hits that exact trio
          // ~1/286 of the time, and the task keeps the trio. Harness-only:
          // rollDraftOptions is a classic-script global, so overriding it
          // here does not touch game code; the playtest still exercises
          // the real random roll.
          window.rollDraftOptions = function () {
            return [
              { kind: 'weapon', id: 'missile', level: 1, name: 'Missile Swarm', icon: 'icon-missile', desc: 'Homing missiles (NEW)' },
              { kind: 'weapon', id: 'wand', level: 3, name: 'Bolt Wand', icon: 'icon-wand', desc: 'Bolts at nearest foe' },
              { kind: 'passive', id: 'tome', level: 1, name: 'Tome', icon: 'icon-tome', desc: '+10% XP (NEW)' },
            ];
          };
        }""")
        pg.evaluate("window.VH_DEBUG.forceDraft()")
        pg.wait_for_timeout(800)
        print("draft cards:", pg.evaluate("window.G.draft ? window.G.draft.cards.map(c => c.name + ' Lv' + c.level) : []"))
        assert pg.evaluate("window.G.draft.cards.map(c => c.name).join('|')") == "Missile Swarm|Bolt Wand|Tome"
        # P3f: the P3e SS2 shows "REROLL — 125 GOLD" + GOLD 1775 because
        # its reroll loop had rerolled 3x (50+75+100 = 225 gold spent).
        # The rigged roll returns the same trio every time, so reroll 3x
        # for real: chip 125 GOLD, gold 1775 — the TETAP numbers.
        for _rr in range(3):
            pg.evaluate("rerollDraft()")
            pg.wait_for_timeout(500)
        print("after 3 rerolls:", pg.evaluate("[window.G.gold, window.G.rerollCost, window.G.draft.cards.map(c => c.name).join('|')]"))
        assert pg.evaluate("window.G.rerollCost") == 125
        # P1b geometry assert: title text-box top >= panel bottom (144) + 12,
        # middle card frame top edge >= title glyph bottom (~199).
        # P3f: frame is 280x360 now (was 240x340) — top edge must STILL be
        # 210, and the icon/name must be the big ones.
        geom = pg.evaluate("""() => {
          var t = G.draft.title, f = G.draft.items[0];
          var ic = G.draft.items.filter(function (o) { return o.type === 'Image' && o.texture.key === 'icon-missile'; })[0];
          var nm = G.draft.items.filter(function (o) { return o.type === 'Text' && o.text === 'Missile Swarm'; })[0];
          return { titleY: t.y, titleTop: t.y - t.height / 2,
                   cardTop: f.y - f.displayHeight / 2,
                   cardBottom: f.y + f.displayHeight / 2,
                   cardW: f.displayWidth, cardH: f.displayHeight,
                   iconW: ic ? ic.displayWidth : null,
                   nameSize: nm ? parseInt(nm.style.fontSize, 10) : null,
                   items: G.draft.items.length };
        }""")
        print("draft geometry:", geom)
        assert geom["titleTop"] >= 156, geom  # 144 panel bottom + 12 gap
        assert geom["cardTop"] >= 205, geom    # clear of title glyphs (~199)
        assert geom["cardW"] == 280 and geom["cardH"] == 360, geom
        assert geom["iconW"] == 170 and geom["nameSize"] == 38, geom
        assert geom["items"] == 26, geom  # 3x8 (frame/glow/neon/icon/name/lvl/key) + reroll + hero; desc gone
        print("draft state:", pg.evaluate("window.VH_DEBUG.state().phase"))
        shot_tmp("2-levelup.jpg")  # P3g: SS2 untouched — tmp sanity only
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
          // P4: boss 380px at y215: head top 215-190=25 (below the
          // 20px boss bar, nothing cut) and bottom 215+190=405 — the hero
          // (190x240 at (640,480), top 360) stands point-blank IN FRONT
          // of the chin, hero-first. eyeScale rescales the gaze offsets
          // + eye layers (boss.js faceBoss) to the smaller head.
          window.G.boss.sprite.setDisplaySize(380, 380);
          window.G.boss.eyeScale = 380 / 660;
          window.G.boss.sprite.setPosition(640, 215);
          window.VH_DEBUG.tp(640, 480);  // P4: dead centre, hero-first duel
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
          // P4: 26 minions hold the EDGES — the centre belongs to the
          // hero-vs-boss duel. Rules, all checked: outside the boss
          // sprite box (x450-830, y25-405 — minions are depth 5, the
          // boss depth 6 would swallow any inside it); >=358px from the
          // hero (640,480) so the boss (265px) stays the nearest foe and
          // the runtime aim keeps facing 'up'; >=76px from every
          // neighbour (a dasher at (300,210) sits 78px from the ghost at
          // (350,150)). Speed 0 like the rest, facing still from the
          // runtime code.
          const minions = [['spitter', 140, 300], ['dasher', 110, 430], ['wisp', 160, 560],
                           ['blob', 240, 640], ['ghost', 90, 640],
                           ['ghost', 1140, 300], ['blob', 1170, 430], ['spiker', 1120, 560],
                           ['spitter', 1040, 640], ['dasher', 1190, 640],
                           ['healer', 200, 360], ['charger', 220, 450], ['wisp', 85, 545],
                           ['brute', 1060, 450], ['healer', 1080, 360], ['wisp', 1195, 545],
                           ['blob', 300, 300], ['spitter', 280, 420], ['dasher', 300, 210],
                           ['ghost', 350, 150], ['wisp', 290, 555],
                           ['blob', 980, 300], ['spitter', 1000, 420], ['dasher', 980, 210],
                           ['ghost', 930, 150], ['wisp', 990, 555]];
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
        # P2: the boss is the nearest foe (hero 640,480; boss 640,215;
        # minions >=358px away), so the runtime aim must face 'up' at it
        # BEFORE the lock; then pin it + face boss/minions. Pupils must
        # sit BELOW the eye centres (hero is below the boss).
        assert_aim(pg, "up", "SS3 hero->boss above")
        pg.evaluate("window.VH_DEBUG.setFaceLock('up')")
        pg.evaluate(FACE_JS)
        pg.wait_for_timeout(150)
        pg.evaluate("""() => {
          // P4 hero-first cover: the hero renders 190x240 (was 124x156)
          // at (640,480), dead centre, point-blank under the boss chin —
          // the hero is the subject, the Leviathan looms behind him. The
          // resize lands AFTER the face lock: updateHeroFacing only
          // re-applies the native size on a texture change, and the lock
          // pins 'up', so the staged size survives to the shot. A quiet
          // VOID SURGE burns too (counter + wash + ring, no flash/toast
          // — either would sit on the hero).
          window.G.player.setDisplaySize(190, 240);
          window.VH_DEBUG.triggerSurge(2, true);
        }""")
        pg.wait_for_timeout(150)
        print("P4 hero cover:", pg.evaluate("[window.G.player.displayWidth, window.G.player.displayHeight, Math.round(window.G.player.y - window.G.player.displayHeight / 2)]"),
              "| surge:", pg.evaluate("[window.VH_DEBUG.state().surgeActive, window.VH_DEBUG.state().surgeLevel]"))
        print("SS3 facing:", pg.evaluate("window.G.facing"),
              "| boss angle:", pg.evaluate("window.G.boss.sprite.angle"),
              "| boss pupils:", pg.evaluate("[window.G.boss.pupils[0].x, window.G.boss.pupils[0].y, window.G.boss.pupils[1].x, window.G.boss.pupils[1].y, window.G.boss.sprite.x, window.G.boss.sprite.y]"),
              "| minion facing (texture + angle, all must point at hero 640,480):",
              pg.evaluate("G.enemies.map(function(e){return [e.type.id, Math.round(e.sprite.x), e.sprite.texture.key, Math.round(e.sprite.angle)];})"))
        pg.evaluate("""() => {
          if (window._stageNums) window._stageNums.forEach(function (t) { t.destroy(); });
          // P3g: phase the arcs to sweep UP at the boss (hero faces up):
          // scythe sweep centre = base+0.9, orbit centre = angle+1.65;
          // up is -PI/2, so base -2.47 / angle -3.22, set LAST (the shot
          // lands ~120ms later, ~0.3 rad of drift).
          var sc2 = G.weapons.filter(function (w) { return w.id === 'scythe'; })[0];
          var vo2 = G.weapons.filter(function (w) { return w.id === 'orbit'; })[0];
          if (sc2) sc2.angle = -2.47;
          if (vo2) vo2.angle = -3.22;
          // P4: 4 numbers re-laid for the hero-first frame — '214' gold
          // at (560,330), on the boss chin where the big hero's swing
          // lands; the rest clear of the 190x240 hero box (x545-735,
          // y360-600) and on/near the boss.
          window._stageNums = [[420, 260, '96', '#ffffff', '36px'], [860, 280, '140', '#ffd24a', '40px'], [880, 470, '88', '#ffffff', '36px'], [560, 330, '214', '#ffd24a', '40px']].map(function (a) {
            return G.scene.add.text(a[0], a[1], a[2], { fontFamily: 'Arial Black, Arial', fontSize: a[4], color: a[3], stroke: '#000000', strokeThickness: 5 }).setOrigin(0.5).setDepth(25).setScrollFactor(0);
          });
        }""")
        pg.wait_for_timeout(120)
        print("boss state:", pg.evaluate("window.VH_DEBUG.state().phase"),
              pg.evaluate("window.G.boss ? window.G.boss.hp : null"))
        print("P4 hero cover (want 190x240, sprite top 360, boss 380px top 25 bottom 405):", pg.evaluate("[window.G.player.displayWidth, window.G.player.displayHeight, Math.round(window.G.player.y - window.G.player.displayHeight / 2), Math.round(window.G.boss.sprite.y - window.G.boss.sprite.displayHeight / 2), Math.round(window.G.boss.sprite.y + window.G.boss.sprite.displayHeight / 2), window.G.boss.eyeScale]"),
              "| minion dists from hero (want boss 265 nearest, every minion >=358):",
              pg.evaluate("G.enemies.map(function(e){return Math.round(Math.hypot(e.sprite.x-640, e.sprite.y-480));}).sort(function(a,b){return a-b;}).slice(0,3)"),
              "| minion count (want 26):", pg.evaluate("window.G.enemies.length"),
              "| scythe/orbit angle (want ~-2.47/-3.22 + drift):",
              pg.evaluate("[G.weapons.filter(function(w){return w.id==='scythe';})[0].angle.toFixed(2), G.weapons.filter(function(w){return w.id==='orbit';})[0].angle.toFixed(2)]"),
              "| eye offsets from boss centre (want ~+/-77, -9):",
              pg.evaluate("[Math.round(window.G.boss.pupils[0].x - window.G.boss.sprite.x), Math.round(window.G.boss.pupils[0].y - window.G.boss.sprite.y)]"))
        print("boss white-flash check (any enemy tintFill / flashT>0, boss tint):",
              pg.evaluate("G.enemies.some(function (e) { return e.sprite.tintFill || e.flashT > 0; })"),
              pg.evaluate("window.G.boss ? window.G.boss.sprite.tintFill : null"))
        shot("1-boss.jpg")  # P3g: the NEW cover, real capture
        # Same leak guard as SS1: staged numbers must not survive into SS4.
        pg.evaluate("if (window._stageNums) { window._stageNums.forEach(function (t) { t.destroy(); }); window._stageNums = null; }")
        pg.evaluate("window.VH_DEBUG.setFaceLock(null)")  # P2: SS3 lock ends here

        # ---- 4. game over (P1 numbers; P1b lifted fallen hero in game code) ----
        pg.evaluate("""window.VH_DEBUG.setStats({score: 52620, gold: 2450, goldEarned: 2450,
          kills: 1285, time: 402, wave: 7, bestCombo: 18, evolutions: 3, level: 12,
          feats: ['FIRST BLOOD','COMBO x10','BOSS SLAYER','EVOLUTION!','UNSTOPPABLE','GOLD RUSH','VOID SURGE'],
          arcana: 'moon',
          weapons: [{id:'scythe',level:5,evolved:true,evoName:'STORM REAPER',evoIcon:'icon-scythe',cd:0,angle:0},
            {id:'wand',level:5,evolved:true,evoName:'ARC LIGHTNING',evoIcon:'icon-wand',cd:0},
            {id:'blaze',level:4,evolved:false,cd:0},{id:'frost',level:3,evolved:false,cd:0},
            {id:'orbit',level:3,evolved:false,cd:0,angle:0}],
          passives: [{id:'heart',level:3},{id:'boots',level:3},{id:'magnet',level:2},
            {id:'tome',level:2},{id:'crown',level:1},{id:'clover',level:2}]})""")
        pg.evaluate("if (window.G.draft) { closeDraftUI(); window.G.phase = 'playing'; }")
        # P3e: the boss is the killer, so the death-cause line reads
        # "SLAIN BY VOID LEVIATHAN" (its burst orbs carry the same src in
        # real play — this staging just names the killer directly).
        pg.evaluate("window.VH_DEBUG.forceGameOver('VOID LEVIATHAN')")
        pg.wait_for_timeout(1200)
        pg.evaluate(CLAMP_PROPS_JS)
        print("gameover state:", pg.evaluate("window.VH_DEBUG.state().phase"),
              "| lastKiller:", pg.evaluate("window.G.lastKiller"),
              "| slain line:", pg.evaluate("window.G.gameOverUI ? window.G.gameOverUI.slain.text : null"))
        print("fallen hero:", pg.evaluate("window.G.gameOverUI ? [window.G.gameOverUI.fallen.y, window.G.gameOverUI.fallen.displayWidth, window.G.gameOverUI.fallen.displayHeight] : null"))
        # P3h: the live player sprite MUST be hidden at game over (the
        # whole point of this round) and the fallen hero must still be
        # visible — one hero only, the big one lying down.
        print("P3h live player visible (want False):", pg.evaluate("window.G.player.visible"),
              "| fallen visible (want True):", pg.evaluate("window.G.gameOverUI.fallen.visible"),
              "| live player pos:", pg.evaluate("[Math.round(window.G.player.x), Math.round(window.G.player.y)]"))
        assert pg.evaluate("window.G.player.visible") is False, "P3h: live player still visible at game over!"
        assert pg.evaluate("window.G.gameOverUI.fallen.visible") is True
        print("P3g gameover geometry:", pg.evaluate("""() => {
          var u = window.G.gameOverUI;
          return { titleY: u.title.y, titleSize: parseInt(u.title.style.fontSize, 10),
                   slain: u.slain.text, slainY: u.slain.y, slainSize: parseInt(u.slain.style.fontSize, 10),
                   rankY: u.rank.y, rankSize: parseInt(u.rank.style.fontSize, 10),
                   scoreY: u.score.y, scoreSize: parseInt(u.score.style.fontSize, 10),
                   boxY: u.statBox.y, boxW: u.statBox.width, boxH: u.statBox.height,
                   boxFill: u.statBox.fillColor,
                   labelSizes: u.stats.filter(function (o, i) { return i % 2 === 0; }).map(function (o) { return parseInt(o.style.fontSize, 10); }),
                   valueSizes: u.stats.filter(function (o, i) { return i % 2 === 1; }).map(function (o) { return parseInt(o.style.fontSize, 10); }),
                   restartY: u.restart.y, recapY: u.recapLabel.y };
        }"""))
        shot("4-gameover.jpg")

        print("pageerrors:", errs)
        b.close()
finally:
    srv.terminate()

from PIL import Image
import hashlib
for f in ["1-boss.jpg", "3-combat.jpg", "4-gameover.jpg"]:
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
# P4: luminance of the three reworked shots, full-size AND at the true
# judge-cell size (250x141). P3f baselines: cover cell 52.2/42/41.6%,
# SS4 cell 48.6/34/62.0%. Targets (set BEFORE the run): cover median
# >25, dark <60%; combat median >25, dark <60%; SS4 median >20, dark <60%.
for f in ["1-boss.jpg", "3-combat.jpg", "4-gameover.jpg"]:
    im = Image.open(os.path.join(OUT, f)).convert("L")
    px = sorted(im.getdata())
    n = len(px)
    print(f, "full mean %.1f median %d dark%% %.1f" % (sum(px) / n, px[n // 2], sum(1 for v in px if v < 40) / n * 100))
    cell = im.resize((250, 141), Image.LANCZOS)
    cpx = sorted(cell.getdata())
    cn = len(cpx)
    print(f, "cell250 mean %.1f median %d dark%% %.1f" % (sum(cpx) / cn, cpx[cn // 2], sum(1 for v in cpx if v < 40) / cn * 100))
# P4 scope guard: SS2 MUST be byte-identical to P3f (SS3 is re-shot with
# the surge, so its sha changes by design).
want = {"2-levelup.jpg": "2cf448b12eeff5336e006cf6d646e1ab51c2074cc08822125f4e5c0c95869c80"}
for f, sha in want.items():
    got = hashlib.sha256(open(os.path.join(OUT, f), "rb").read()).hexdigest()
    print(f, "sha", got, "UNCHANGED" if got == sha else "CHANGED!! want " + sha)
    assert got == sha, f
print("shots-p4 done")
