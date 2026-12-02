#!/usr/bin/env python3
"""VOID HARVEST v1 smoke test: serve game/, load in headless Chromium,
collect console/page errors, screenshot the title screen."""
import sys, subprocess, time, os
from playwright.sync_api import sync_playwright

PORT = sys.argv[1] if len(sys.argv) > 1 else "8911"
ROOT = os.path.expanduser("~/workspace/makefun/void-harvest/repo")
OUT = os.path.join(ROOT, "docs", "evidence", "v1")
os.makedirs(OUT, exist_ok=True)

srv = subprocess.Popen([sys.executable, "-m", "http.server", PORT, "--bind", "127.0.0.1"],
                       cwd=os.path.join(ROOT, "game"), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1.5)
errors = []
try:
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=os.path.expanduser("~/.cache/ms-playwright/chromium-1148/chrome-linux/chrome"),
                              args=["--no-sandbox"])
        pg = b.new_page(viewport={"width": 1280, "height": 720})
        pg.on("console", lambda m: errors.append(f"{m.type}: {m.text}") if m.type in ("error", "warning") else None)
        pg.on("pageerror", lambda e: errors.append(f"pageerror: {e}"))
        pg.goto(f"http://127.0.0.1:{PORT}/index.html", wait_until="networkidle")
        pg.wait_for_timeout(2500)
        print("VH_DEBUG present:", pg.evaluate("!!window.VH_DEBUG"))
        print("phase:", pg.evaluate("window.VH_DEBUG.state().phase"))
        pg.screenshot(path=f"{OUT}/smoke-title.jpg", type="jpeg", quality=88)
        print("CONSOLE ISSUES:", len(errors))
        for e in errors:
            print(" ", e)
        b.close()
finally:
    srv.terminate()
print("smoke done")
