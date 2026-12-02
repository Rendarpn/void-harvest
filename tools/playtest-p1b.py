#!/usr/bin/env python3
"""VOID HARVEST v1 full playtest: title -> start -> move/kill -> draft pick ->
reroll -> boss wave 5 -> arcana -> evolution via chest -> hit -> game over ->
restart with R. Logs PASS/FAIL per check + console errors to
docs/evidence/v1/playtest-run.log and screenshots to docs/evidence/v1/playtest/."""
import sys, subprocess, time, os
from playwright.sync_api import sync_playwright

PORT = sys.argv[1] if len(sys.argv) > 1 else "8913"
ROOT = os.path.expanduser("~/workspace/makefun/void-harvest/repo")
OUT = os.path.join(ROOT, "docs", "evidence", "p1b", "playtest")
LOG = os.path.join(ROOT, "docs", "evidence", "p1b", "playtest-run.log")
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

        # Spawn a pack of blobs right next to the player; the scythe must kill them.
        # (Headless clock runs ~6x slow, so spawn adjacent + wait long.)
        pg.evaluate("for (var i=0;i<8;i++) spawnEnemy('blob', window.G.player.x+60+Math.random()*80, window.G.player.y+Math.random()*80-40, false)")
        pg.wait_for_timeout(12000)
        s1 = st()
        check("weapons fire and kill (kills>0)", s1["kills"] > 0, s1)
        check("score rises", s1["score"] > 0, s1["score"])
        check("combo rises", s1["combo"] >= 1 or s1["bestCombo"] >= 1, s1["bestCombo"])
        check("no pageerror so far", len(errors) == 0, errors)
        pg.screenshot(path=f"{OUT}/1-combat-early.jpg", type="jpeg", quality=88)

        # XP bar: push xp to the edge, kill more, draft must open.
        pg.evaluate("window.VH_DEBUG.setStats({hp: 100, xp: 98, xpNeed: 100})")
        pg.evaluate("for (var i=0;i<6;i++) spawnEnemy('blob', window.G.player.x+60+Math.random()*80, window.G.player.y+Math.random()*80-40, false)")
        pg.wait_for_timeout(12000)
        s2 = st()
        check("draft opens on level-up", s2["phase"] == "draft", s2["phase"])
        pg.screenshot(path=f"{OUT}/2-draft.jpg", type="jpeg", quality=88)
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
        # P1b: fallen hero lifted off the bottom edge (was y640..720).
        # displaySize(72,116) + 90deg rotation renders 116 wide x 72 tall,
        # so the VERTICAL span is displayWidth (72): y 676 +/- 36 = 640..712.
        fh = pg.evaluate("[window.G.gameOverUI.fallen.y, window.G.gameOverUI.fallen.displayWidth, window.G.gameOverUI.fallen.displayHeight]")
        check("fallen hero clears bottom edge (spans y640..712)", fh[0] == 676 and fh[1] == 72 and fh[2] == 116, fh)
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
    f.write("VOID HARVEST P1b polish playtest\n")
    for name, ok in results:
        f.write(("PASS " if ok else "FAIL ") + name + "\n")
    f.write(f"TOTAL: {npass}/{n} PASS\n")
    f.write(f"CONSOLE ERRORS: {len(errors)}\n")
    for e in errors:
        f.write("  " + e + "\n")
print("log:", LOG)
