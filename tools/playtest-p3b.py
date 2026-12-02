#!/usr/bin/env python3
"""VOID HARVEST P3b polish playtest (v1 flow + facing checks): title -> start -> move/kill -> draft pick ->
reroll -> boss wave 5 -> arcana -> evolution via chest -> hit -> game over ->
restart with R. Logs PASS/FAIL per check + console errors to
docs/evidence/p2/playtest-run.log and screenshots to docs/evidence/p2/playtest/."""
import sys, subprocess, time, os
from playwright.sync_api import sync_playwright

PORT = sys.argv[1] if len(sys.argv) > 1 else "8913"
ROOT = os.path.expanduser("~/workspace/makefun/void-harvest/repo")
OUT = os.path.join(ROOT, "docs", "evidence", "p3b", "playtest")
LOG = os.path.join(ROOT, "docs", "evidence", "p3b", "playtest-run.log")
os.makedirs(OUT, exist_ok=True)

results = []
def check(name, cond, extra=""):
    results.append((name, bool(cond)))
    line = ("PASS " if cond else "FAIL ") + name + ((" | " + str(extra)) if extra else "")
    print(line)
    return cond

srv = subprocess.Popen([sys.executable, "-m", "http.server", PORT, "--bind", "127.0.0.1"],
                       cwd=os.path.join(ROOT, "game"), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1.5)
errors = []
try:
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=os.path.expanduser("~/.cache/ms-playwright/chromium-1148/chrome-linux/chrome"),
                              args=["--no-sandbox"])
        pg = b.new_page(viewport={"width": 1280, "height": 720})
        pg.on("console", lambda m: errors.append(f"{m.type}: {m.text}") if m.type == "error" else None)
        pg.on("pageerror", lambda e: errors.append(f"pageerror: {e}\nSTACK: {getattr(e, 'stack', '?')}"))
        pg.goto(f"http://127.0.0.1:{PORT}/index.html", wait_until="networkidle")
        pg.wait_for_timeout(2000)
        st = lambda: pg.evaluate("window.VH_DEBUG.state()")

        check("title phase", st()["phase"] == "title", st()["phase"])
        # P3b static guard: no full-circle drawing call may survive in the
        # orbit code — the "kayak lingkaran" complaint must be impossible
        # to regress by a later edit re-adding a ring.
        src = open(os.path.join(ROOT, "game", "src", "weapons.js")).read()
        check("no full-circle draw in weapons.js (no strokeCircle)", "strokeCircle" not in src, "strokeCircle present!" if "strokeCircle" in src else "clean")
        check("arc ribbon helper present", "drawArcRibbon" in src, "")
        pg.keyboard.press("Enter")
        pg.wait_for_timeout(1200)
        check("start -> playing", st()["phase"] == "playing", st()["phase"])

        # P1b: staging flag kills hit-flash AT THE SOURCE, normal play keeps it.
        pg.evaluate("""() => {
          window.VH_DEBUG.setStaging(true);
          var e = spawnEnemy('brute', 900, 300, false);
          window._staged = e;
          damageEnemy(e, 5, false);
        }""")
        fl = pg.evaluate("[window._staged.flashT, window._staged.sprite.tintFill, window._staged.hp]")
        check("staging: damage deals no white flash (flashT 0, tintFill false)",
              fl[0] == 0 and fl[1] is False, fl)
        check("staging: damage still applies (hp dropped)", fl[2] < 60, fl)
        pg.evaluate("window.VH_DEBUG.setStaging(false)")
        pg.evaluate("""() => {
          var e2 = spawnEnemy('brute', 900, 400, false);
          window._normal = e2;
          damageEnemy(e2, 5, false);
        }""")
        fl2 = pg.evaluate("[window._normal.flashT, window._normal.sprite.tintFill]")
        check("normal play: hit-flash still works (flashT>0, tintFill true)",
              fl2[0] > 0 and fl2[1] is True, fl2)
        pg.evaluate("window.VH_DEBUG.setStaging(true)")
        pg.evaluate("window.VH_DEBUG.start()")  # startRun -> resetRun
        check("resetRun clears staging on a fresh run", st()["staging"] is False, st()["staging"])
        check("fresh run restarts at score 0", st()["score"] == 0, st()["score"])

        # Move around with real keys. Headless RAF is slow (dt clamped
        # 0.05), so assert displacement in the pressed direction, not an
        # absolute distance (v1's 700/400 threshold was timing luck).
        pos0 = pg.evaluate("[window.G.player.x, window.G.player.y]")
        pg.keyboard.down("d")
        pg.wait_for_timeout(1500)
        pg.keyboard.up("d")
        pos1 = pg.evaluate("[window.G.player.x, window.G.player.y]")
        check("player moves right (D)", pos1[0] > pos0[0] + 10, (pos0, pos1))
        pg.keyboard.down("s")
        pg.wait_for_timeout(1500)
        pg.keyboard.up("s")
        pos = pg.evaluate("[window.G.player.x, window.G.player.y]")
        check("player moves down (S)", pos[1] > pos1[1] + 10, (pos1, pos))

        # ---- P2 FACING: hero aims at the nearest foe, foes face the hero. ----
        # Enemy flipX: native art faces right, so flipX must be true when
        # the hero is on the enemy's LEFT, false when on the RIGHT.
        # P2 note: test foes sit 300px out. Closer (180-260px) is fragile:
        # when the headless clock runs fast (~2.5x), the foe walks into
        # the scythe orbit (reach 60+39+30=129px) and dies mid-check, so
        # the aim target silently becomes a director edge spawn.
        def flip_of(type_id, x, y):
            pg.evaluate(f"window.VH_DEBUG.killAll(); G.spawnTimer = 5; spawnEnemy('{type_id}', {x}, {y}, false)")
            pg.wait_for_timeout(600)
            es = pg.evaluate(f"window.G.enemies.filter(function(e){{return e.type.id==='{type_id}';}}).map(function(e){{return [Math.round(e.sprite.x), Math.round(e.sprite.y), e.sprite.flipX, e.sprite.angle];}})")
            return es[0] if es else None
        hx, hy = pg.evaluate("[window.G.player.x, window.G.player.y]")
        f = flip_of('dasher', hx + 300, hy)
        check("P2 dasher right of hero flips left (flipX true)", f and f[2] is True, f)
        f = flip_of('dasher', hx - 300, hy)
        check("P2 dasher left of hero faces right (flipX false)", f and f[2] is False, f)
        f = flip_of('charger', hx + 300, hy)
        check("P2 charger right of hero flips left (flipX true)", f and f[2] is True, f)
        f = flip_of('charger', hx - 300, hy)
        check("P2 charger left of hero faces right (flipX false)", f and f[2] is False, f)
        f = flip_of('brute', hx + 300, hy)
        check("P2 brute right of hero flips (shield swaps side)", f and f[2] is True, f)
        f = flip_of('brute', hx - 300, hy)
        check("P2 brute left of hero unflipped", f and f[2] is False, f)
        # Enemy lean: tilted a few degrees toward the hero, never flat.
        f = flip_of('spitter', hx + 300, hy)
        check("P2 spitter leans toward hero (|angle|<=5, nonzero side)", f and abs(f[3]) <= 5, f)
        # Hero aim: nearest foe in each direction -> that texture.
        def aim_check(x, y, want):
            pg.evaluate(f"window.VH_DEBUG.killAll(); G.spawnTimer = 5; spawnEnemy('blob', {x}, {y}, false)")
            pg.wait_for_timeout(700)
            return pg.evaluate("[window.G.facing, window.G.player.texture.key, window.VH_DEBUG.state().aimTarget]")
        hx, hy = pg.evaluate("[window.G.player.x, window.G.player.y]")
        a = aim_check(hx, hy - 300, 'up')
        check("P2 hero faces UP at foe above", a[0] == 'up' and a[1] == 'hero-up', a)
        a = aim_check(hx + 300, hy, 'right')
        check("P2 hero faces RIGHT at foe right", a[0] == 'right' and a[1] == 'hero-right', a)
        a = aim_check(hx - 300, hy, 'left')
        check("P2 hero faces LEFT at foe left", a[0] == 'left' and a[1] == 'hero-left', a)
        a = aim_check(hx, hy + 300, 'down')
        check("P2 hero faces DOWN at foe below", a[0] == 'down' and a[1] == 'hero-down', a)
        # Hero keeps facing the aim target while walking (no key-facing).
        pg.evaluate("window.VH_DEBUG.killAll(); G.spawnTimer = 5; spawnEnemy('blob', window.G.player.x, window.G.player.y - 300, false)")
        pg.wait_for_timeout(400)
        pg.keyboard.down("d")
        pg.wait_for_timeout(800)
        pg.keyboard.up("d")
        check("P2 hero still faces foe (up) while walking right",
              pg.evaluate("window.G.facing") == 'up', pg.evaluate("window.G.facing"))
        pg.evaluate("window.VH_DEBUG.killAll()")
        # Boss: hero below the boss -> hero faces up, pupils look DOWN.
        pg.evaluate("window.VH_DEBUG.setWave(5)")
        pg.wait_for_timeout(800)
        pg.evaluate("window.VH_DEBUG.tp(640, 600)")
        pg.evaluate("window.VH_DEBUG.killAll(); G.spawnTimer = 5")  # grunts only; boss stays
        pg.wait_for_timeout(700)
        bossInfo = pg.evaluate("""() => {
          if (!window.G.boss) return null;
          return { facing: window.G.facing, angle: window.G.boss.sprite.angle,
                   pupils: window.G.boss.pupils ? window.G.boss.pupils.map(function (pu) { return [Math.round(pu.x), Math.round(pu.y)]; }) : null,
                   bossXY: [Math.round(window.G.boss.sprite.x), Math.round(window.G.boss.sprite.y)] };
        }""")
        check("P2 boss fight: hero faces UP at boss", bossInfo and bossInfo["facing"] == 'up', bossInfo)
        check("P2 boss pupils exist (2 gaze slits)", bossInfo and bossInfo["pupils"] and len(bossInfo["pupils"]) == 2, bossInfo)
        check("P2 boss pupils sit BELOW eye centres (looking down at hero)",
              bossInfo and bossInfo["pupils"] and all(py > bossInfo["bossXY"][1] - 10 for _, py in bossInfo["pupils"]), bossInfo)
        check("P2 boss head tilt small (|angle|<=9)", bossInfo and abs(bossInfo["angle"]) <= 9, bossInfo)
        # P3: magenta eyes are BIG slanted Graphics almonds now (128x84
        # main layer + white core + halo — Graphics, not the cyan 'glow'
        # texture, so the fill is true #ff2fd8), and the boss bar moved to
        # the top edge (y6, 12px strip, full width) with name/phase below
        # the centre panel (y140, P2 positions).
        bossP3 = pg.evaluate("""() => {
          var b = window.G.boss, h = window.G.hud;
          return { eyeType: b.pupils[0].type,
                   cores: b.eyeCores ? b.eyeCores.length : 0, halos: b.eyeHalos ? b.eyeHalos.length : 0,
                   eyeAngle: Math.round(b.pupils[0].angle),
                   barY: h.bossBack.y, barH: h.bossBack.displayHeight, barW: h.bossBack.displayWidth,
                   labelY: h.bossText.y, labelVisible: h.bossText.visible,
                   phaseX: Math.round(h.bossPhase.x), phaseY: h.bossPhase.y };
        }""")
        check("P3 boss eyes big magenta Graphics almonds (3 layers, slanted 22deg)",
              bossP3["eyeType"] == "Graphics" and bossP3["cores"] == 2 and bossP3["halos"] == 2
              and abs(bossP3["eyeAngle"]) == 22, bossP3)
        check("P3 boss bar on top edge (y6, 12px strip, labels y140 below panel)",
              bossP3["barY"] == 6 and bossP3["barH"] == 12 and bossP3["barW"] == 1260
              and bossP3["labelY"] == 140 and bossP3["labelVisible"]
              and bossP3["phaseX"] == 1160 and bossP3["phaseY"] == 140, bossP3)
        # Back to a clean run for the rest of the v1 flow (boss + pupils
        # are destroyed by startRun; faceLock was never set here).
        pg.evaluate("window.VH_DEBUG.start()")
        pg.wait_for_timeout(800)
        check("P2 restart clears boss + pupils", st()["bossActive"] is False, st())

        # Spawn a pack of blobs right next to the player; the scythe must kill them.
        # (Headless clock runs ~6x slow, so spawn adjacent + wait long.)
        pg.evaluate("for (var i=0;i<8;i++) spawnEnemy('blob', window.G.player.x+60+Math.random()*80, window.G.player.y+Math.random()*80-40, false)")
        # P3b: arena dark overlay heavier (0.80) + corner blobs, grid
        # nearly invisible like kit v1. G.arenaShade holds the rectangle.
        arena = pg.evaluate("""() => {
          var list = window.G.scene.children.list;
          return { rect: list.some(function (o) { return o.type === 'Rectangle' && o.depth === 1; }),
                   gfx: list.some(function (o) { return o.type === 'Graphics' && o.depth === 1; }),
                   shade: window.G.arenaShade ? window.G.arenaShade.alpha : null };
        }""")
        check("P3b arena dark overlay present (rect + mottling, depth 1, alpha 0.80)", arena["rect"] and arena["gfx"] and arena["shade"] == 0.8, arena)
        # P3b: NO full circles — the orbit is tapered energy arcs
        # (drawArcRibbon), 6 radiating bolts, 3 spark dots on the scythe.
        ring = pg.evaluate("""() => {
          var w = window.G.weapons[0];
          return { ringFx: !!w.ringFx, bolts: w.ringBolts ? w.ringBolts.length : 0,
                   sparks: w.arcSparks ? w.arcSparks.length : 0,
                   bladeSize: w.orbitSprites && w.orbitSprites[0] ? w.orbitSprites[0].displayWidth : 0 };
        }""")
        check("P3b orbit arcs FX (graphics + 6 bolts + 3 sparks, blades 72px)", ring["ringFx"] and ring["bolts"] == 6 and ring["sparks"] == 3 and ring["bladeSize"] == 72, ring)
        pg.wait_for_timeout(12000)
        s1 = st()
        check("weapons fire and kill (kills>0)", s1["kills"] > 0, s1)
        check("score rises", s1["score"] > 0, s1["score"])
        check("combo rises", s1["combo"] >= 1 or s1["bestCombo"] >= 1, s1["bestCombo"])
        check("no pageerror so far", len(errors) == 0, errors)
        pg.screenshot(path=f"{OUT}/1-combat-early.jpg", type="jpeg", quality=88)

        # XP bar: push xp to the edge, kill more, draft must open.
        pg.evaluate("window.VH_DEBUG.setStats({hp: 100, xp: 98, xpNeed: 100})")
        pg.evaluate("for (var i=0;i<6;i++) spawnEnemy('blob', window.G.player.x+30+Math.random()*30, window.G.player.y+Math.random()*40-20, false)")
        pg.wait_for_timeout(12000)
        s2 = st()
        check("draft opens on level-up", s2["phase"] == "draft", s2["phase"])
        pg.screenshot(path=f"{OUT}/2-draft.jpg", type="jpeg", quality=88)
        # P3: draft cards glow — a Graphics neon border + glow images per
        # card, pushed into the draft items after the frame (items[0]).
        glow = pg.evaluate("""() => {
          var items = window.G.draft.items;
          return { neon: items.some(function (o) { return o.type === 'Graphics'; }),
                   glows: items.filter(function (o) { return o.type === 'Image' && o.texture.key === 'glow'; }).length,
                   frameFirst: items[0].texture.key === 'cardframe' };
        }""")
        check("P3 draft cards glow (neon border + halos, frame still items[0])",
              glow["neon"] and glow["glows"] >= 6 and glow["frameFirst"], glow)
        # P1b: draft title must sit clear of the HUD panel AND the card tops.
        geom = pg.evaluate("""() => {
          var t = G.draft.title, f = G.draft.items[0];
          return { titleTop: t.y - t.height / 2, cardTop: f.y - f.displayHeight / 2,
                   cardBottom: f.y + f.displayHeight / 2 };
        }""")
        check("draft title clears panel bottom +20px", geom["titleTop"] >= 156, geom)
        check("draft card top clears title glyphs", geom["cardTop"] >= 205, geom)

        # Reroll costs gold.
        pg.evaluate("window.VH_DEBUG.setStats({gold: 500})")
        gold_before = st()["gold"]
        pg.keyboard.press("r")
        pg.wait_for_timeout(1200)
        gold_after = st()["gold"]
        check("reroll costs 50 gold", gold_after == gold_before - 50, f"{gold_before}->{gold_after}")
        pg.screenshot(path=f"{OUT}/2b-draft-rerolled.jpg", type="jpeg", quality=88)

        # Pick card 1 with the keyboard.
        w_before = st()["weapons"]
        pg.keyboard.press("1")
        pg.wait_for_timeout(1200)
        s3 = st()
        check("card pick resumes play", s3["phase"] == "playing", s3["phase"])
        check("pick changed build", s3["weapons"] != w_before or s3["passives"], (w_before, s3["weapons"]))

        # Boss wave 5.
        pg.evaluate("window.VH_DEBUG.setWave(5)")
        pg.wait_for_timeout(800)
        s4 = st()
        check("boss wave spawns Leviathan", s4["bossActive"] is True, s4)
        pg.screenshot(path=f"{OUT}/3-boss.jpg", type="jpeg", quality=88)
        # Hurt the boss hard, verify phase 2 triggers on the way down.
        pg.evaluate("damageBoss(500, false)")
        pg.wait_for_timeout(400)
        s5 = st()
        check("boss HP drops", s5["bossHp"] is not None and s5["bossHp"] < 900, s5["bossHp"])
        pg.evaluate("damageBoss(99999, false)")
        pg.wait_for_timeout(1500)
        s6 = st()
        check("boss dies, chest + score", s6["bossActive"] is False and s6["score"] > s4["score"], s6)
        check("arcana draft offered after first boss", s6["phase"] == "draft", s6["phase"])
        pg.screenshot(path=f"{OUT}/4-arcana.jpg", type="jpeg", quality=88)
        pg.keyboard.press("1")
        pg.wait_for_timeout(1200)
        s7 = st()
        check("arcana picked (MOON/SUN/STAR)", s7["arcana"] != "NONE", s7["arcana"])

        # Evolution: Lv5 scythe + Lv3 boots, kill an elite away from the player,
        # walk onto its chest.
        pg.evaluate("window.VH_DEBUG.setStats({weapons: [{id:'scythe',level:5,evolved:false,cd:0,angle:0}], passives: [{id:'boots',level:3}]})")
        pg.evaluate("spawnEnemy('brute', 640, 250, true)")
        pg.wait_for_timeout(300)
        pg.evaluate("var es=window.G.enemies.filter(function(e){return e.elite;}); if(es.length) killEnemy(es[0], true)")
        pg.wait_for_timeout(300)
        pg.evaluate("var _c = window.G.chests[window.G.chests.length-1]; if (_c) window.VH_DEBUG.tp(_c.sprite.x, _c.sprite.y)")
        pg.wait_for_timeout(2500)
        s8 = st()
        check("evolution triggers from chest", s8["evolutions"] >= 1, s8["weapons"])
        check("evolution feat recorded", "EVOLUTION!" in s8["feats"], s8["feats"])
        pg.screenshot(path=f"{OUT}/5-evolved.jpg", type="jpeg", quality=88)

        # Take a hit: make sure we are playing, spawn a blob on top of the player.
        if st()["phase"] != "playing":
            pg.evaluate("window.VH_DEBUG.start()")
            pg.wait_for_timeout(500)
        pg.evaluate("window.VH_DEBUG.setStats({hp: 100})")
        hp_before = st()["hp"]
        pg.evaluate("spawnEnemy('blob', window.G.player.x, window.G.player.y, false)")
        pg.wait_for_timeout(3000)
        hp_after = st()["hp"]
        check("enemy hit reduces HP", hp_after < hp_before, f"{hp_before}->{hp_after}")

        # Gold rises from coins.
        check("gold earned", st()["goldEarned"] > 0, st()["goldEarned"])

        # Game over + restart with R.
        pg.evaluate("window.VH_DEBUG.forceGameOver()")
        pg.wait_for_timeout(800)
        s9 = st()
        check("game over shows", s9["phase"] == "gameover", s9["phase"])
        pg.screenshot(path=f"{OUT}/6-gameover.jpg", type="jpeg", quality=88)
        # P3b: fallen hero 1.5x bigger (126x204 @ y652, alpha 0.9).
        # displaySize(126,204) + 90deg rotation renders 204 wide x 126
        # tall, so the VERTICAL span is displayWidth (126): y 652 +/- 63
        # = 589..715. Restart line moved up to y366, clear of the hero.
        fh = pg.evaluate("[window.G.gameOverUI.fallen.y, window.G.gameOverUI.fallen.displayWidth, window.G.gameOverUI.fallen.displayHeight, window.G.gameOverUI.fallen.alpha, window.G.gameOverUI.restart.y]")
        check("fallen hero 1.5x + visible (spans y589..715, alpha 0.9)", fh[0] == 652 and fh[1] == 126 and fh[2] == 204 and fh[3] == 0.9, fh)
        check("restart line clear of fallen hero (y366, hero top 589)", fh[4] == 366 and fh[4] + 12 < 589, fh)
        # P3: stats inside a cyan-bordered box; title 84px glowing, score 44px gold.
        go = pg.evaluate("""() => {
          var u = window.G.gameOverUI;
          return { box: !!u.statBox, boxW: u.statBox ? u.statBox.width : 0,
                   titleSize: parseInt(u.title.style.fontSize, 10),
                   scoreSize: parseInt(u.score.style.fontSize, 10),
                   scoreColor: u.score.style.color };
        }""")
        check("P3 game over: stat box + 84px title + 44px gold score",
              go["box"] and go["boxW"] == 680 and go["titleSize"] == 84
              and go["scoreSize"] == 44 and go["scoreColor"] == "#ffd24a", go)
        pg.keyboard.press("r")
        pg.wait_for_timeout(1200)
        s10 = st()
        check("R restarts instantly", s10["phase"] == "playing" and s10["score"] == 0, s10["phase"])

        # Pause toggle (log phase before each press for diagnosis).
        print("phase before P1:", st()["phase"])
        pg.keyboard.press("p")
        pg.wait_for_timeout(1000)
        print("phase after P1:", st()["phase"])
        check("P pauses", st()["phase"] == "paused")
        pg.keyboard.press("p")
        pg.wait_for_timeout(1000)
        print("phase after P2:", st()["phase"])
        check("P resumes", st()["phase"] == "playing")

        b.close()
finally:
    srv.terminate()

npass = sum(1 for _, ok in results if ok)
n = len(results)
print(f"\nPLAYTEST: {npass}/{n} PASS")
print("CONSOLE ERRORS:", len(errors))
for e in errors:
    print(" ", e)
with open(LOG, "w") as f:
    f.write("VOID HARVEST P3b polish playtest\n")
    for name, ok in results:
        f.write(("PASS " if ok else "FAIL ") + name + "\n")
    f.write(f"TOTAL: {npass}/{n} PASS\n")
    f.write(f"CONSOLE ERRORS: {len(errors)}\n")
    for e in errors:
        f.write("  " + e + "\n")
print("log:", LOG)
