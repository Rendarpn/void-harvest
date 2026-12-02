#!/usr/bin/env python3
"""VOID HARVEST P3h polish playtest (hide live hero sprite at game over):
v1 flow + facing checks + P3e checks + P3f density checks + P3g checks.
Logs PASS/FAIL per check + console errors to
docs/evidence/p3h/playtest-run.log and screenshots to
docs/evidence/p3h/playtest/.
NOTE: run tools/shots-p3h.py FIRST — the luminance checks read the
staged screenshots (cover 1-boss.jpg, SS4) at judge-cell size, and the
scope-guard checks assert SS2/SS3 are byte-identical to P3f."""
import sys, subprocess, time, os
from playwright.sync_api import sync_playwright

PORT = sys.argv[1] if len(sys.argv) > 1 else "8914"
ROOT = os.path.expanduser("~/workspace/makefun/void-harvest/repo")
OUT = os.path.join(ROOT, "docs", "evidence", "p4", "playtest")
LOG = os.path.join(ROOT, "docs", "evidence", "p4", "playtest-run.log")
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
        # P3d: same boot race as shots-p3d (start/Enter before createGame
        # runs gets clobbered back to 'title'): wait for the player sprite.
        for _bi in range(30):
            if pg.evaluate("!!window.G.player"):
                break
            pg.wait_for_timeout(500)
        st = lambda: pg.evaluate("window.VH_DEBUG.state()")

        check("title phase", st()["phase"] == "title", st()["phase"])
        # P3c static guard: no full-circle drawing call may survive in the
        # orbit code — the "kayak lingkaran" complaint must be impossible
        # to regress by a later edit re-adding a ring.
        src = open(os.path.join(ROOT, "game", "src", "weapons.js")).read()
        check("no full-circle draw in weapons.js (no strokeCircle)", "strokeCircle" not in src, "strokeCircle present!" if "strokeCircle" in src else "clean")
        check("arc ribbon helper present", "drawArcRibbon" in src, "")
        pg.keyboard.press("Enter")
        pg.wait_for_timeout(1200)
        check("start -> playing", st()["phase"] == "playing", st()["phase"])
        # P3d: the standing hero is 124x156 now (was 100x126), collision
        # radius 52 (was 42) — hero clearly bigger than a 102px brute.
        hero = pg.evaluate("[window.G.player.displayWidth, window.G.player.displayHeight, window.PLAYER_RADIUS]")
        check("P3d hero 124x156, PLAYER_RADIUS 52", hero == [124, 156, 52], hero)

        # ---- P4 VOID SURGE: trigger, pay, timer, level 2, natural trigger. ----
        pg.evaluate("window.VH_DEBUG.setStats({xp: 0, gold: 0})")
        pg.evaluate("window.VH_DEBUG.triggerSurge(1, true)")
        sg = st()
        check("P4 surge triggers on demand (active, level 1)",
              sg["surgeActive"] is True and sg["surgeLevel"] == 1, sg)
        check("P4 surge counter shows (SURGE x1, visible)",
              pg.evaluate("window.G.hud.surgeText && window.G.hud.surgeText.visible && window.G.hud.surgeText.text") == "SURGE x1",
              pg.evaluate("window.G.hud.surgeText ? window.G.hud.surgeText.text : null"))
        check("P4 surge FX exists (wash + ring, no hard frame)",
              pg.evaluate("!!(window.G.surgeFx && window.G.surgeFx.wash && window.G.surgeFx.ring && !window.G.surgeFx.frame)"),
              pg.evaluate("window.G.surgeFx ? Object.keys(window.G.surgeFx) : null"))
        check("P4 surge feat recorded on first surge",
              "VOID SURGE" in sg["feats"], sg["feats"])
        xp0 = st()["xp"]
        pg.evaluate("gainXp(10)")
        check("P4 surge pays XP x2 (gainXp 10 -> +20)", st()["xp"] == xp0 + 20, (xp0, st()["xp"]))
        g0 = st()["gold"]
        pg.evaluate("gainGold(10)")
        check("P4 surge pays gold x2 (gainGold 10 -> +20)", st()["gold"] == g0 + 20, (g0, st()["gold"]))
        t1 = st()["surgeTimer"]
        pg.wait_for_timeout(1000)
        t2 = st()["surgeTimer"]
        check("P4 surge timer burns down", t2 < t1, (t1, t2))
        # Park the weapons + director first: a live kill extends the
        # surge timer by design, so an unparked run can never end on a
        # fixed wait. Then poll (headless dt caps at 0.05s/frame).
        pg.evaluate("window.G.weapons.forEach(function (w) { w.cd = 5; }); G.spawnTimer = 5; G.eliteTimer = 30; window.G.surgeTimer = 0.05")
        for _wait in range(10):
            if st()["surgeActive"] is False:
                break
            pg.wait_for_timeout(1000)
        sg2 = st()
        check("P4 surge ends at zero (inactive, counter hidden, FX gone)",
              sg2["surgeActive"] is False and sg2["surgeLevel"] == 0
              and pg.evaluate("window.G.hud.surgeText.visible") is False
              and pg.evaluate("window.G.surgeFx") is None, sg2)
        xp1 = st()["xp"]
        pg.evaluate("gainXp(10)")
        check("P4 pay back to x1 after the surge ends (gainXp 10 -> +10)",
              st()["xp"] == xp1 + 10, (xp1, st()["xp"]))
        # Natural trigger: 13 real kills in one combo light the surge.
        pg.evaluate("for (var i=0;i<13;i++) spawnEnemy('blob', window.G.player.x+60+Math.random()*80, window.G.player.y+Math.random()*80-40, false); window.VH_DEBUG.killAll();")
        pg.wait_for_timeout(300)
        sg3 = st()
        check("P4 13-kill combo lights the surge naturally (level 1)",
              sg3["surgeActive"] is True and sg3["surgeLevel"] == 1 and sg3["combo"] >= 12, sg3)
        # Six more kills push the combo to the 18 cap -> level 2 (x3 pay).
        pg.evaluate("for (var i=0;i<6;i++) spawnEnemy('blob', window.G.player.x+60+Math.random()*80, window.G.player.y+Math.random()*80-40, false); window.VH_DEBUG.killAll();")
        pg.wait_for_timeout(300)
        sg4 = st()
        check("P4 full 18-combo lifts the surge to level 2",
              sg4["surgeActive"] is True and sg4["surgeLevel"] == 2 and sg4["combo"] == 18, sg4)
        pg.evaluate("window.VH_DEBUG.setStats({xp: 0}); gainXp(10)")
        check("P4 surge level 2 pays XP x3 (gainXp 10 -> +30)", st()["xp"] == 30, st()["xp"])
        check("P4 surge counter reads x2 at level 2",
              pg.evaluate("window.G.hud.surgeText.text") == "SURGE x2",
              pg.evaluate("window.G.hud.surgeText.text"))
        # Let it burn out before the staging block (a fresh startRun
        # would clear it anyway, but a clean slate keeps the next checks
        # independent of the surge). Parked + polled, like the first end.
        pg.evaluate("window.G.weapons.forEach(function (w) { w.cd = 5; }); G.spawnTimer = 5; G.eliteTimer = 30; window.G.surgeTimer = 0.05")
        for _wait in range(10):
            if st()["surgeActive"] is False:
                break
            pg.wait_for_timeout(1000)
        check("P4 second surge ends cleanly", st()["surgeActive"] is False, st())
        # P3d: draft hero below the cards stays small (70x90, untouched).
        # (Checked later in the draft section via G.draft items.)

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
        # P3e: threshold +5, not +10 — under a loaded headless renderer
        # the game runs ~1 FPS, so 1500ms wall advances it ~0.1s of game
        # time = ~7-10px (run 2: D +10.5, S +7). +5 still fails a frozen
        # game (0px) while passing a genuinely moving one.
        check("player moves right (D)", pos1[0] > pos0[0] + 5, (pos0, pos1))
        pg.keyboard.down("s")
        pg.wait_for_timeout(1500)
        pg.keyboard.up("s")
        pos = pg.evaluate("[window.G.player.x, window.G.player.y]")
        check("player moves down (S)", pos[1] > pos1[1] + 5, (pos1, pos))

        # ---- P3c FACING: foes REALLY face the hero (not a flipX mirror). ----
        # P2's flipX only moved the brute's shield while its face still
        # stared at the camera (Rendi's P3b rejection). P3c checks the
        # texture key + the TRUE facing direction instead of flipX alone.
        # Positions are named from the HERO's view ("brute right of hero"
        # = the brute sits right of the hero, so it faces LEFT). Foes sit
        # 300px out (P2 note: closer is fragile — the scythe orbit kills).
        # Motion toward the hero keeps the aim direction invariant, so the
        # direction checks tolerate +-5 deg.
        def face_of(type_id, x, y, elite=False):
            pg.evaluate(f"window.VH_DEBUG.killAll(); G.spawnTimer = 5; spawnEnemy('{type_id}', {x}, {y}, {str(elite).lower()})")
            pg.wait_for_timeout(600)
            es = pg.evaluate(f"window.G.enemies.filter(function(e){{return e.type.id==='{type_id}';}}).map(function(e){{return [Math.round(e.sprite.x), Math.round(e.sprite.y), e.sprite.texture.key, e.sprite.flipX, Math.round(e.sprite.angle), Math.round(e.sprite.displayWidth)];}})")
            return es[0] if es else None
        def norm180(a):
            return ((a + 180) % 360) - 180
        def face_dir(f):
            # Face-shifted textures carry the face on the LEFT (180 deg);
            # rotation a moves it to 180+a.
            return norm180(180 + f[4])
        def nose_dir(f):
            # Profile art carries the nose at 0 deg (right); flipX mirrors
            # it to 180 deg, then rotation a applies on top.
            return f[4] if not f[3] else norm180(180 + f[4])
        hx, hy = pg.evaluate("[window.G.player.x, window.G.player.y]")
        f = face_of('brute', hx + 300, hy)
        check("P3c brute right of hero is a LEFT profile (brute-left)", f and f[2] == 'brute-left', f)
        check("P3c brute profile keeps spawn size (102px)", f and f[5] == 102, f)
        f = face_of('brute', hx - 300, hy)
        check("P3c brute left of hero is a RIGHT profile (brute-right)", f and f[2] == 'brute-right', f)
        f = face_of('brute', hx + 300, hy, elite=True)
        check("P3c elite brute right of hero is a LEFT profile, 138px", f and f[2] == 'brute-left' and abs(f[5] - 138) <= 1, f)
        f = face_of('charger', hx + 300, hy)
        check("P3c charger right of hero is a LEFT profile (charger-left)", f and f[2] == 'charger-left', f)
        f = face_of('charger', hx - 300, hy)
        check("P3c charger left of hero is a RIGHT profile (charger-right)", f and f[2] == 'charger-right', f)
        f = face_of('healer', hx + 300, hy)
        check("P3c healer right of hero is a LEFT profile (healer-left)", f and f[2] == 'healer-left', f)
        f = face_of('healer', hx - 300, hy)
        check("P3c healer left of hero is a RIGHT profile (healer-right)", f and f[2] == 'healer-right', f)
        # Profile lean: brute up-right of the hero has the hero BELOW it,
        # so the left profile's nose tips DOWN (angle in [-10, 0)).
        f = face_of('brute', hx + 300, hy - 200)
        check("P3c brute up-right leans nose DOWN at hero below (angle<0)", f and f[2] == 'brute-left' and -10 <= f[4] < 0, f)
        # Ball faces: the FACE direction (180+angle) must equal the aim.
        f = face_of('spitter', hx + 300, hy)
        check("P3c spitter right of hero: face points LEFT (face dir ~180)", f and f[2] == 'spitter-face' and abs(abs(face_dir(f)) - 180) <= 5, f)
        f = face_of('spitter', hx, hy + 300)
        check("P3c spitter below hero: face points UP (face dir ~-90)", f and f[2] == 'spitter-face' and abs(face_dir(f) + 90) <= 5, f)
        f = face_of('spiker', hx, hy - 300)
        check("P3c spiker above hero: face points DOWN (face dir ~90)", f and f[2] == 'spiker-face' and abs(face_dir(f) - 90) <= 5, f)
        # Blob/ghost: L/R swap on the dominant axis, +-90 deg when vertical.
        # (Right of hero -> face LEFT -> *-left texture; left -> *-right.)
        f = face_of('blob', hx + 300, hy)
        check("P3c blob right of hero: blob-left (face on hero side)", f and f[2] == 'blob-left', f)
        f = face_of('blob', hx - 300, hy)
        check("P3c blob left of hero: blob-right (face on hero side)", f and f[2] == 'blob-right', f)
        f = face_of('blob', hx, hy + 300)
        check("P3c blob below hero: face points UP (face dir ~-90)", f and f[2] == 'blob-left' and abs(face_dir(f) + 90) <= 5, f)
        f = face_of('ghost', hx - 300, hy)
        check("P3c ghost left of hero: ghost-right (face on hero side)", f and f[2] == 'ghost-right', f)
        f = face_of('ghost', hx, hy - 300)
        check("P3c ghost above hero: face points DOWN (face dir ~90)", f and f[2] == 'ghost-left' and abs(face_dir(f) - 90) <= 5, f)
        # Dasher/splitter: native profile, nose EXACTLY at the aim angle
        # from the foe to the hero (down-right = +45, up-right = +135).
        f = face_of('dasher', hx + 300, hy)
        check("P3c dasher right of hero: nose ~180 (faces hero left)", f and abs(abs(nose_dir(f)) - 180) <= 5, f)
        f = face_of('dasher', hx + 212, hy - 212)
        check("P3c dasher up-right of hero: nose ~135 (aim down-left)", f and abs(nose_dir(f) - 135) <= 5, f)
        f = face_of('dasher', hx - 212, hy - 212)
        check("P3c dasher up-left of hero: nose ~45 (aim down-right)", f and abs(nose_dir(f) - 45) <= 5, f)
        f = face_of('splitter', hx - 300, hy)
        check("P3c splitter left of hero: nose ~0 (faces hero right)", f and f[3] is False and abs(nose_dir(f)) <= 5, f)
        f = face_of('wisp', hx + 300, hy)
        check("P3c wisp right of hero rotates to aim (~180, faces left)", f and abs(abs(f[4]) - 180) <= 5, f)
        # Every type faces without error (one spawn each, right of hero).
        allok = True
        for tid in ['blob', 'wisp', 'spitter', 'dasher', 'spiker', 'ghost', 'charger', 'healer', 'splitter', 'brute']:
            ff = face_of(tid, hx + 300, hy)
            if not ff:
                allok = False
        check("P3c all 10 enemy types face the hero without error", allok, "")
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
        # P3d: the four hero textures have different frame sizes, so the
        # display size must survive every facing change (was 167.6x143.8
        # facing right before the loop.js fix).
        for _want, _x, _y in [('up', hx, hy - 300), ('right', hx + 300, hy), ('left', hx - 300, hy), ('down', hx, hy + 300)]:
            a = aim_check(_x, _y, _want)
            sz = pg.evaluate("[window.G.player.displayWidth, window.G.player.displayHeight]")
            check(f"P3d hero still 124x156 facing {_want}", sz == [124, 156], sz)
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
        check("P3 boss bar on top edge (y10, 20px strip, labels y150 below panel)",
              bossP3["barY"] == 10 and bossP3["barH"] == 20 and bossP3["barW"] == 1260
              and bossP3["labelY"] == 150 and bossP3["labelVisible"]
              and bossP3["phaseX"] == 1160 and bossP3["phaseY"] == 150, bossP3)
        # P3e: eyeScale lets SS3 stage a smaller boss (480px) with the
        # gaze stack rescaled to match — pupils must sit ~+/-97px off
        # centre (133 * 480/660) and the eye layers scaled 0.727, not at
        # the 660px offsets (which would put the eyes outside the head).
        eyeScale = pg.evaluate("""() => {
          var b = window.G.boss;
          b.sprite.setDisplaySize(480, 480);
          // Stage it where the capture puts it (640,270) BEFORE measuring
          // the top edge: the live spawn y152 at 660px cuts the crown,
          // which is why this check stages it explicitly.
          b.sprite.setPosition(640, 270);
          b.eyeScale = 480 / 660;
          faceBoss(b);
          return { sx: b.pupils[0].scaleX,
                   off0: [Math.round(b.pupils[0].x - b.sprite.x), Math.round(b.pupils[0].y - b.sprite.y)],
                   off1: [Math.round(b.pupils[1].x - b.sprite.x), Math.round(b.pupils[1].y - b.sprite.y)],
                   top: Math.round(b.sprite.y - b.sprite.displayHeight / 2) };
        }""")
        check("P3e boss eyeScale 480/660 rescales gaze (pupils ~+/-97px, layers 0.727)",
              abs(eyeScale["sx"] - 480 / 660) < 0.01
              and abs(abs(eyeScale["off0"][0]) - 97) <= 4 and abs(abs(eyeScale["off1"][0]) - 97) <= 4
              and eyeScale["off0"][0] < 0 < eyeScale["off1"][0], eyeScale)
        # P3e: at 480px the boss head is NOT cut by the top edge when
        # staged at y270 (top y30, below the 20px bar) — the staging math
        # the capture script uses. (Spawn y150 at 660px cuts the crown;
        # that is the live spawn moment, the boss swims down in play.)
        check("P3e staged 480px boss at y270 clears the top edge (top 30)",
              eyeScale["top"] == 30, eyeScale)
        # Back to a clean run for the rest of the v1 flow (boss + pupils
        # are destroyed by startRun; faceLock was never set here).
        pg.evaluate("window.VH_DEBUG.start()")
        pg.wait_for_timeout(800)
        check("P2 restart clears boss + pupils", st()["bossActive"] is False, st())

        # Spawn a pack of blobs right next to the player; the scythe must kill them.
        # (Headless clock runs ~6x slow, so spawn adjacent + wait long.)
        pg.evaluate("for (var i=0;i<8;i++) spawnEnemy('blob', window.G.player.x+60+Math.random()*80, window.G.player.y+Math.random()*80-40, false)")
        # P3e: arena floor lifted in the asset (arena.png mean 23->57,
        # grid dimmed to 38%) so the runtime overlay drops 0.80 -> 0.42
        # and goes dark purple (0x1a0a30) instead of near-black.
        arena = pg.evaluate("""() => {
          var list = window.G.scene.children.list;
          return { rect: list.some(function (o) { return o.type === 'Rectangle' && o.depth === 1; }),
                   gfx: list.some(function (o) { return o.type === 'Graphics' && o.depth === 1; }),
                   shade: window.G.arenaShade ? window.G.arenaShade.alpha : null,
                   shadeColor: window.G.arenaShade ? window.G.arenaShade.fillColor : null };
        }""")
        check("P3e arena dark overlay present (rect + mottling, depth 1, alpha 0.42, purple)",
              arena["rect"] and arena["gfx"] and arena["shade"] == 0.42 and arena["shadeColor"] == 0x1a0a30, arena)
        # P3c: NO full circles — the orbit is tapered energy arcs
        # (drawArcRibbon), 6 radiating bolts, 3 spark dots on the scythe.
        ring = pg.evaluate("""() => {
          var w = window.G.weapons[0];
          return { ringFx: !!w.ringFx, bolts: w.ringBolts ? w.ringBolts.length : 0,
                   sparks: w.arcSparks ? w.arcSparks.length : 0,
                   bladeSize: w.orbitSprites && w.orbitSprites[0] ? w.orbitSprites[0].displayWidth : 0 };
        }""")
        check("P3c orbit arcs FX (graphics + 6 bolts + 3 sparks, blades 72px)", ring["ringFx"] and ring["bolts"] == 6 and ring["sparks"] == 3 and ring["bladeSize"] == 72, ring)
        # P3e: the 6 bolts are SCATTERED now (fixed radial offsets +
        # angle jitter) — they must not all sit on one circle, or the
        # 300px cover reads as a dotted ring again. And the arc ribbons
        # are dimmed ~0.7x in source (main core 0.85 -> 0.60).
        bolt_r = pg.evaluate("""() => {
          var w = window.G.weapons[0], p = window.G.player;
          return w.ringBolts.map(function (b) { return Math.round(Math.hypot(b.x - p.x, b.y - p.y)); });
        }""")
        check("P3e orbit bolts scattered (6 radii, spread >40px, not one circle)",
              len(bolt_r) == 6 and max(bolt_r) - min(bolt_r) > 40, bolt_r)
        wsrc = open(os.path.join(ROOT, "game", "src", "weapons.js")).read()
        check("P3e scythe arcs dimmed in source (core 0.60) + bolt scatter arrays",
              "0xbffbff, 0.60, 26" in wsrc and "BOLT_DR" in wsrc and "BOLT_DA" in wsrc, "")
        # P3g: the cover is the RE-STAGED boss shot (hero point-blank
        # under the chin + 10 ring minions, tools/shots-p3g.py). It must
        # still be bright — median >25 and <60% dark pixels (P3f boss:
        # median 42, 41.6% dark at cell size). Reads the shot
        # tools/shots-p3g.py produced, so run the capture first.
        from PIL import Image as _PILImage
        def _cell_lum(fname):
            _im = _PILImage.open(os.path.join(ROOT, "screenshots", fname)).convert("L")
            _cell = _im.resize((250, 141), _PILImage.LANCZOS)
            _cpx = sorted(_cell.getdata())
            _cn = len(_cpx)
            return (sum(_cpx) / _cn, _cpx[_cn // 2], sum(1 for v in _cpx if v < 40) / _cn * 100)
        _ss1 = _PILImage.open(os.path.join(ROOT, "screenshots", "1-boss.jpg")).convert("L")
        _px = sorted(_ss1.getdata())
        _n = len(_px)
        _lum = (sum(_px) / _n, _px[_n // 2], sum(1 for v in _px if v < 40) / _n * 100)
        check("P3g cover is the re-staged boss shot, still bright (median >25, dark <60%)", _lum[1] > 25 and _lum[2] < 60, "mean %.1f median %d dark%% %.1f" % _lum)
        # P3g DENSITY: SS2 + SS4 at the TRUE judge-cell size (250x141).
        # SS2 is untouched (P3f numbers must reproduce); SS4's bar is now
        # dark <60% (P3f cell was 62.0% — the P3g fix is bigger labels +
        # fill lift + vortex dimming, never the thresholds).
        _lum2 = _cell_lum("2-levelup.jpg")
        check("P3g SS2 density unchanged at judge size (median >25, dark <60%)", _lum2[1] > 25 and _lum2[2] < 60, "mean %.1f median %d dark%% %.1f" % _lum2)
        _lum4 = _cell_lum("4-gameover.jpg")
        check("P3g SS4 density at judge size (median >20, dark <60%)", _lum4[1] > 20 and _lum4[2] < 60, "mean %.1f median %d dark%% %.1f" % _lum4)
        _lum3 = _cell_lum("3-combat.jpg")
        check("P4 combat density at judge size (median >25, dark <60%)", _lum3[1] > 25 and _lum3[2] < 60, "mean %.1f median %d dark%% %.1f" % _lum3)
        # P3g: the re-staged cover still shows the criterion-1 HUD —
        # score above, wave, lives/hearts — i.e. the top strip of the
        # boss shot is not a black bar: bright HUD pixels must exist in
        # the top-centre (score) and top-left (hearts) regions.
        _boss = _PILImage.open(os.path.join(ROOT, "screenshots", "1-boss.jpg")).convert("L")
        _top = _boss.crop((430, 14, 850, 144))
        _tpx = list(_top.getdata())
        _bright_top = sum(1 for v in _tpx if v > 120) / len(_tpx) * 100
        _hearts = _boss.crop((8, 14, 288, 98))
        _hpx = list(_hearts.getdata())
        _bright_hearts = sum(1 for v in _hpx if v > 120) / len(_hpx) * 100
        check("P3g boss cover keeps HUD visible (bright px in score panel + hearts panel)",
              _bright_top > 3 and _bright_hearts > 1, "score-panel bright %.1f%%, hearts-panel bright %.1f%%" % (_bright_top, _bright_hearts))
        # P4 SCOPE GUARD: SS2 must be byte-identical to P3f (SS3 is
        # re-shot with the surge, so its sha changes by design) — the
        # capture script asserts this too, but the playtest re-checks it
        # from the files on disk.
        import hashlib as _hl
        _sha2 = _hl.sha256(open(os.path.join(ROOT, "screenshots", "2-levelup.jpg"), "rb").read()).hexdigest()
        check("P4 SS2 byte-identical to P3f (sha 2cf448b1…)", _sha2 == "2cf448b12eeff5336e006cf6d646e1ab51c2074cc08822125f4e5c0c95869c80", _sha2[:12])
        _sha3 = _hl.sha256(open(os.path.join(ROOT, "screenshots", "3-combat.jpg"), "rb").read()).hexdigest()
        check("P4 SS3 changed from P3f (surge re-shoot, sha differs)", _sha3 != "1763445922987f48ab864071d4cf874ad40c22aef232bf0e17b5b2e01868e414", _sha3[:12])
        # P4 COVER HERO: the hero sprite box (x545..735, y360..600 —
        # hero 190x240 at (640,480), dead centre) must hold real hero-teal
        # pixels. The box is ~2.4x the P3g box (124x156, calibrated 3094
        # teal px), so the bar scales up: >4000. A hero hidden behind the
        # boss would read ~500.
        _hero_im = _PILImage.open(os.path.join(ROOT, "screenshots", "1-boss.jpg")).convert("RGB")
        _teal = 0
        for _hy in range(360, 600):
            for _hx in range(545, 735):
                _r, _g, _b = _hero_im.getpixel((_hx, _hy))
                if 100 <= _g <= 225 and 120 <= _b <= 235 and _r < 130 and _b - _r > 45 and _g - _r > 25:
                    _teal += 1
        check("P4 cover hero dominates his box (teal px >4000, sprite 190x240 @ y360..600)", _teal > 4000, _teal)
        # P3d: orbit blades circle just outside the bigger hero — blade
        # orbit radius 70+level*5 (was 56+level*4); at Lv1 the blade sits
        # ~75px from the hero centre. Same proportion as P3c (60 vs the
        # 63px half-height): blades pass just behind the hero's top/bottom
        # edge (depth 6, under the hero at depth 10), never through the
        # chest, and the hit check (+30px) is untouched.
        blade_r = pg.evaluate("Math.round(Math.hypot(window.G.weapons[0].orbitSprites[0].x - window.G.player.x, window.G.weapons[0].orbitSprites[0].y - window.G.player.y))")
        check("P3d scythe blade orbit radius ~75px (Lv1: 70+5)", 70 <= blade_r <= 80, blade_r)
        pg.wait_for_timeout(12000)
        s1 = st()
        check("weapons fire and kill (kills>0)", s1["kills"] > 0, s1)
        check("score rises", s1["score"] > 0, s1["score"])
        check("combo rises", s1["combo"] >= 1 or s1["bestCombo"] >= 1, s1["bestCombo"])
        check("no pageerror so far", len(errors) == 0, errors)
        pg.screenshot(path=f"{OUT}/1-combat-early.jpg", type="jpeg", quality=88)

        # XP bar: push xp to the edge, then level up through the REAL
        # gainXp path (not gem pickups: at ~1 FPS under a loaded headless
        # renderer the gems take minutes to arrive — P3d run 3 crashed on
        # exactly that race at xp 98, and the P3e run exhausted the 40x
        # poll with the draft never opening, after which the "r" reroll
        # keypress RESTARTED the run (R = restart outside a draft) and
        # zeroed the gold. The kills -> XP link is already proven above
        # (7 kills -> xp 5); gainXp(5) crosses the threshold through the
        # game's own level-up code (pendingDrafts +1, draft opens).
        pg.evaluate("window.VH_DEBUG.setStats({hp: 100, xp: 98, xpNeed: 100})")
        pg.evaluate("gainXp(5)")
        for _wait in range(15):
            if st()["phase"] == "draft":
                break
            pg.wait_for_timeout(1000)
        s2 = st()
        check("draft opens on level-up", s2["phase"] == "draft", s2["phase"])
        pg.screenshot(path=f"{OUT}/2-draft.jpg", type="jpeg", quality=88)
        # P3d: tolerate a null draft (records FAIL instead of crashing the
        # whole run with no log, as run 3 did).
        glow = pg.evaluate("""() => {
          if (!window.G.draft) return null;
          var items = window.G.draft.items;
          return { neon: items.some(function (o) { return o.type === 'Graphics'; }),
                   glows: items.filter(function (o) { return o.type === 'Image' && o.texture.key === 'glow'; }).length,
                   frameFirst: items[0].texture.key === 'cardframe' };
        }""")
        check("P3 draft cards glow (neon border + halos, frame still items[0])",
              glow and glow["neon"] and glow["glows"] >= 6 and glow["frameFirst"], glow)
        # P1b: draft title must sit clear of the HUD panel AND the card tops.
        # P3f: cards are 280x360 now (was 240x340), icon 170 (was 120),
        # name 38px (was 22), desc text is GONE (8 items/card, was 9).
        geom = pg.evaluate("""() => {
          if (!window.G.draft) return null;
          var t = G.draft.title, f = G.draft.items[0];
          var icons = G.draft.items.filter(function (o) { return o.type === 'Image' && o.displayWidth === 170; });
          var names = G.draft.items.filter(function (o) { return o.type === 'Text' && parseInt(o.style.fontSize, 10) === 38; });
          var descs = G.draft.items.filter(function (o) { return o.type === 'Text' && o.style.fontSize === '17px'; });
          return { titleTop: t.y - t.height / 2, cardTop: f.y - f.displayHeight / 2,
                   cardBottom: f.y + f.displayHeight / 2,
                   cardW: f.displayWidth, cardH: f.displayHeight,
                   bigIcons: icons.length, bigNames: names.length, descTexts: descs.length,
                   items: G.draft.items.length };
        }""")
        check("draft title clears panel bottom +12px (P3e: panel bottom 144)", geom and geom["titleTop"] >= 156, geom)
        check("draft card top clears title glyphs", geom and geom["cardTop"] >= 205, geom)
        check("P3f draft cards bigger (280x360, icon 170, name 38px, no desc)",
              geom and geom["cardW"] == 280 and geom["cardH"] == 360
              and geom["bigIcons"] == 3 and geom["bigNames"] == 3 and geom["descTexts"] == 0
              and geom["items"] == 26, geom)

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
        # P3e: poll for the arcana draft instead of a fixed wait — the
        # boss-death -> chest -> arcana sequence runs on game time, and at
        # ~1 FPS headless a fixed 1500ms only advances ~0.08s: run 2 read
        # phase 'playing' here even though the draft opened a moment later
        # (the "arcana picked" check right after it passed with MOON).
        for _wait in range(15):
            if st()["phase"] == "draft":
                break
            pg.wait_for_timeout(1000)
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
        # P4: a burning surge must die with the run — light one first.
        pg.evaluate("window.VH_DEBUG.triggerSurge(1, true)")
        pg.evaluate("window.VH_DEBUG.forceGameOver()")
        pg.wait_for_timeout(800)
        s9 = st()
        check("game over shows", s9["phase"] == "gameover", s9["phase"])
        check("P4 surge ends at game over (inactive, FX gone, counter hidden)",
              s9["surgeActive"] is False and pg.evaluate("window.G.surgeFx") is None
              and pg.evaluate("window.G.hud.surgeText.visible") is False, s9)
        # P3h: the live player sprite MUST be hidden at game over — the
        # second upright hero in SS4 was G.player rendering through the
        # 0.18 dim. The fallen hero (depth 41) is the only hero left.
        check("P3h live player hidden at game over (one hero only)",
              pg.evaluate("window.G.player.visible") is False, pg.evaluate("window.G.player.visible"))
        check("P3h fallen hero still visible at game over",
              pg.evaluate("window.G.gameOverUI.fallen.visible") is True, "")
        pg.screenshot(path=f"{OUT}/6-gameover.jpg", type="jpeg", quality=88)
        # P3f: fallen hero bigger again (150x240 @ y640, alpha 0.9).
        # displaySize(150,240) + 90deg rotation renders 240 wide x 150
        # tall, so the VERTICAL span is displayWidth (150): y 640 +/- 75
        # = 565..715. P3g: restart line moved to y412 (stat box bottom
        # is 398 now), still clear of the hero.
        fh = pg.evaluate("[window.G.gameOverUI.fallen.y, window.G.gameOverUI.fallen.displayWidth, window.G.gameOverUI.fallen.displayHeight, window.G.gameOverUI.fallen.alpha, window.G.gameOverUI.restart.y]")
        check("P3g fallen hero still bigger + visible (spans y565..715, alpha 0.9)", fh[0] == 640 and fh[1] == 150 and fh[2] == 240 and fh[3] == 0.9, fh)
        check("restart line clear of fallen hero (y412, hero top 565)", fh[4] == 412 and fh[4] + 12 < 565, fh)
        # P3: stats inside a cyan-bordered box; title 84px glowing, score 44px gold.
        # P3f: box 900 wide (was 680), stats are 6 GIANT 56px values in
        # 2 rows x 3 cols (12 stat text objects: label+value per cell).
        # P3g: title 76px, slain 44px, rank 24px, box 900x190 @ y303,
        # labels 26px (was 17px), restart y412, recap label y436.
        go = pg.evaluate("""() => {
          var u = window.G.gameOverUI;
          return { box: !!u.statBox, boxW: u.statBox.width, boxH: u.statBox.height, boxY: u.statBox.y,
                   titleSize: parseInt(u.title.style.fontSize, 10),
                   scoreSize: parseInt(u.score.style.fontSize, 10),
                   scoreColor: u.score.style.color,
                   scoreText: u.score.text,
                   slain: u.slain ? u.slain.text : null,
                   slainY: u.slain ? u.slain.y : null,
                   slainSize: u.slain ? parseInt(u.slain.style.fontSize, 10) : null,
                   titleY: u.title.y, rankY: u.rank.y, rankSize: parseInt(u.rank.style.fontSize, 10), scoreY: u.score.y,
                   statCount: u.stats.length,
                   statSizes: u.stats.filter(function (o, i) { return i % 2 === 1; }).map(function (o) { return parseInt(o.style.fontSize, 10); }),
                   labelSizes: u.stats.filter(function (o, i) { return i % 2 === 0; }).map(function (o) { return parseInt(o.style.fontSize, 10); }),
                   labelColor: u.stats[0] ? u.stats[0].style.color : null,
                   restartY: u.restart.y, recapY: u.recapLabel.y,
                   recapIcons: u.recap.filter(function (o) { return o.type === 'Image'; }).length,
                   feats: u.feats ? u.feats.text : null };
        }""")
        # P3g: the weapon-FX vortex must be dimmed at game over (ringFx /
        # bolts / sparks / blades / aura alpha ~0.12) so the recap icons
        # stop sitting on a bright spiral. (update() stops ticking
        # weapons at phase 'gameover', so these alphas stay frozen.)
        fx = pg.evaluate("""() => {
          var out = [];
          for (var i = 0; i < window.G.weapons.length; i++) {
            var w = window.G.weapons[i];
            if (w.ringFx) out.push(['ringFx', w.id, +w.ringFx.alpha.toFixed(2)]);
            if (w.orbitSprites) w.orbitSprites.forEach(function (s) { out.push(['blade', w.id, +s.alpha.toFixed(2)]); });
            if (w.ringBolts) w.ringBolts.forEach(function (s) { out.push(['bolt', w.id, +s.alpha.toFixed(2)]); });
            if (w.auraSprite) out.push(['aura', w.id, +w.auraSprite.alpha.toFixed(2)]);
          }
          return out;
        }""")
        check("P3g game-over dims the weapon-FX vortex (all FX alpha <=0.15)",
              len(fx) > 0 and all(a <= 0.15 for _, _, a in fx), fx)
        check("P4 game over: stat box 900x190 @ y303 + 76px title + 52px gold score",
              go["box"] and go["boxW"] == 900 and go["boxH"] == 190 and go["boxY"] == 303
              and go["titleSize"] == 76
              and go["scoreSize"] == 52 and go["scoreColor"] == "#ffd24a", go)
        check("P3g game over shows final score text", go["scoreText"].startswith("FINAL SCORE "), go["scoreText"])
        check("P3g stats are 6 giant 56px values (2 rows x 3 cols)",
              go["statCount"] == 12 and go["statSizes"] == [56, 56, 56, 56, 56, 56], go["statSizes"])
        check("P3g stat labels are 26px bright (was 17px grey)",
              go["labelSizes"] == [26, 26, 26, 26, 26, 26] and go["labelColor"] == "#cfe8ff", (go["labelSizes"], go["labelColor"]))
        check("P3g lower half reflowed (restart y412, recap label y436)",
              go["restartY"] == 412 and go["recapY"] == 436, (go["restartY"], go["recapY"]))
        # P3f recap is one row: every owned weapon + passive + the arcana
        # (this run owns 1 weapon + 1 passive + MOON = 3 icons; the
        # staged SS4 owns 5 + 6 + 1 = 12 — same single-row code path).
        _exp_recap = len(s9["weapons"]) + len(s9["passives"]) + (1 if s9["arcana"] != "NONE" else 0)
        check("P3g recap is one row of icons (weapons+passives+arcana)",
              go["recapIcons"] == _exp_recap, (go["recapIcons"], _exp_recap))
        check("P3g feats line still present", go["feats"] and go["feats"].startswith("FEATS:"), go["feats"])
        # P3g: death-cause line DOUBLED — 44px at y114 (was 22px at
        # y118). Header reflowed around it: title 76px @ y50, rank 24px
        # @ y142, score 44px @ y184.
        check("P4 game over shows death cause 2x (SLAIN BY THE VOID, 44px @ y114)",
              go["slain"] == "SLAIN BY THE VOID" and go["slainY"] == 114 and go["slainSize"] == 44
              and go["titleY"] == 50 and go["rankY"] == 136 and go["rankSize"] == 24 and go["scoreY"] == 186, go)
        pg.keyboard.press("r")
        pg.wait_for_timeout(1200)
        s10 = st()
        check("R restarts instantly", s10["phase"] == "playing" and s10["score"] == 0, s10["phase"])
        check("P4 surge state resets on a fresh run (inactive, 0 lit)",
              s10["surgeActive"] is False and s10["surgesThisRun"] == 0, s10)
        # P3h: the hide must not leak into the next run — startRun()
        # re-shows the live player.
        check("P3h live player visible again after restart",
              pg.evaluate("window.G.player.visible") is True, pg.evaluate("window.G.player.visible"))
        # P3e: a REAL kill names the real killer — hp 1 + a blob spawned
        # on top of the player (weapons parked so the scythe cannot kill
        # it first; contact damage lands on the next tick).
        pg.evaluate("window.VH_DEBUG.setStats({hp: 1})")
        pg.evaluate("window.G.weapons.forEach(function (w) { w.cd = 5; }); spawnEnemy('blob', window.G.player.x, window.G.player.y, false)")
        for _wait in range(10):
            if st()["phase"] == "gameover":
                break
            pg.wait_for_timeout(500)
        slain_real = pg.evaluate("[window.G.lastKiller, window.G.gameOverUI ? window.G.gameOverUI.slain.text : null]")
        check("P3e real blob kill names the killer (SLAIN BY VOID BLOB)",
              st()["phase"] == "gameover" and slain_real[0] == "VOID BLOB"
              and slain_real[1] == "SLAIN BY VOID BLOB", slain_real)
        pg.keyboard.press("r")
        pg.wait_for_timeout(1200)
        check("P3e lastKiller resets on a fresh run",
              pg.evaluate("window.G.lastKiller") is None and st()["phase"] == "playing", pg.evaluate("window.G.lastKiller"))
        # P3e: the staging path — the boss as killer, like SS4.
        pg.evaluate("window.VH_DEBUG.forceGameOver('VOID LEVIATHAN')")
        pg.wait_for_timeout(800)
        slain_boss = pg.evaluate("[window.G.lastKiller, window.G.gameOverUI ? window.G.gameOverUI.slain.text : null]")
        check("P3e boss as killer (SLAIN BY VOID LEVIATHAN)",
              st()["phase"] == "gameover" and slain_boss[0] == "VOID LEVIATHAN"
              and slain_boss[1] == "SLAIN BY VOID LEVIATHAN", slain_boss)
        pg.keyboard.press("r")
        pg.wait_for_timeout(1200)
        s10b = st()
        check("R restarts instantly (after boss kill)", s10b["phase"] == "playing" and s10b["score"] == 0, s10b["phase"])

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
    f.write("VOID HARVEST P4 breakthrough playtest\n")
    for name, ok in results:
        f.write(("PASS " if ok else "FAIL ") + name + "\n")
    f.write(f"TOTAL: {npass}/{n} PASS\n")
    f.write(f"CONSOLE ERRORS: {len(errors)}\n")
    for e in errors:
        f.write("  " + e + "\n")
print("log:", LOG)
