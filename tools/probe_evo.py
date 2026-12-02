#!/usr/bin/env python3
"""Probe evolution flow + gem pickup, step by step."""
import subprocess, time, os, sys
from playwright.sync_api import sync_playwright

PORT = "8917"
ROOT = os.path.expanduser("~/workspace/makefun/void-harvest/repo")
srv = subprocess.Popen([sys.executable, "-m", "http.server", PORT, "--bind", "127.0.0.1"],
                       cwd=os.path.join(ROOT, "game"), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1.5)
try:
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=os.path.expanduser("~/.cache/ms-playwright/chromium-1148/chrome-linux/chrome"),
                              args=["--no-sandbox"])
        pg = b.new_page(viewport={"width": 1280, "height": 720})
        pg.on("pageerror", lambda e: print("PAGEERROR:", e))
        pg.goto(f"http://127.0.0.1:{PORT}/index.html", wait_until="networkidle")
        pg.wait_for_timeout(2000)
        pg.evaluate("window.VH_DEBUG.start()")
        pg.wait_for_timeout(500)
        # --- gem probe ---
        pg.evaluate("for (var i=0;i<4;i++) spawnEnemy('blob', window.G.player.x+70, window.G.player.y, false)")
        pg.wait_for_timeout(6000)
        print("after kills:", pg.evaluate("({kills: window.G.kills, xp: window.G.xp, gemsOnField: window.G.gems.length, magnet: window.G.magnet})"))
        # --- evolution probe ---
        pg.evaluate("window.VH_DEBUG.setStats({weapons: [{id:'scythe',level:5,evolved:false,cd:0,angle:0}], passives: [{id:'boots',level:3}]})")
        print("readyEvos:", pg.evaluate("readyEvolutions().map(function(e){return e.name;})"))
        pg.evaluate("spawnEnemy('brute', 640, 250, true)")
        pg.wait_for_timeout(400)
        print("elites:", pg.evaluate("window.G.enemies.filter(function(e){return e.elite;}).length"))
        pg.evaluate("var es=window.G.enemies.filter(function(e){return e.elite;}); if(es.length) killEnemy(es[0], true)")
        pg.wait_for_timeout(400)
        print("after elite kill:", pg.evaluate("({chests: window.G.chests.length, chestPos: window.G.chests.map(function(c){return [Math.round(c.sprite.x), Math.round(c.sprite.y)];}), phase: window.G.phase})"))
        pg.evaluate("window.VH_DEBUG.tp(640, 250)")
        for k in range(6):
            pg.wait_for_timeout(1000)
            print("t+", k, pg.evaluate("({phase: window.G.phase, chests: window.G.chests.length, evos: window.G.evolutions, weapons: window.VH_DEBUG.state().weapons, playerPos: [Math.round(window.G.player.x), Math.round(window.G.player.y)]})"))
        b.close()
finally:
    srv.terminate()
