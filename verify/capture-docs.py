#!/usr/bin/env python3
"""Capture the curated docs/ screenshots from the current build.

QA-only helpers (`dbg=snap`, explicit waits for CSS transitions/frames) make stills
deterministic on a software GPU. Outputs JPEGs into docs/screenshots/.
Run: python3 verify/capture-docs.py
"""
import functools, http.server, os, socketserver, threading, time
from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "verify", "shots", "docs-src")
DOCS = os.path.join(ROOT, "docs", "screenshots")
PORT = 18881
BASE = f"http://127.0.0.1:{PORT}"
CHROME = "/usr/bin/google-chrome"
ARGS = ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader",
        "--ignore-gpu-blocklist", "--autoplay-policy=no-user-gesture-required", "--disable-dev-shm-usage"]

class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass

def wait_frames(pg, n=1, timeout=90000):
    base = pg.evaluate("window.__AETHERION__.frameCount")
    pg.wait_for_function(f"window.__AETHERION__.frameCount >= {base + n}", timeout=timeout)

def save_jpg(src_png, name, quality=90, max_w=None):
    os.makedirs(DOCS, exist_ok=True)
    im = Image.open(src_png).convert("RGB")
    if max_w and im.width > max_w:
        im = im.resize((max_w, round(im.height * max_w / im.width)), Image.LANCZOS)
    dst = os.path.join(DOCS, name)
    im.save(dst, quality=quality, optimize=True, progressive=True)
    print("  ->", os.path.relpath(dst, ROOT), im.size, f"{os.path.getsize(dst)//1024} KB")

def main():
    os.makedirs(OUT, exist_ok=True)
    socketserver.TCPServer.allow_reuse_address = True
    srv = socketserver.ThreadingTCPServer(("127.0.0.1", PORT), functools.partial(Quiet, directory=ROOT))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=CHROME, headless=True, args=ARGS)
        # ---------------- Desktop 1440x900 ----------------
        pg = browser.new_page(viewport={"width": 1440, "height": 900})
        pg.set_default_timeout(180000)
        errors = []
        pg.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
        pg.on("pageerror", lambda e: errors.append(str(e)))
        pg.goto(f"{BASE}/index.html?quality=high&adaptive=0&dbg=snap", wait_until="load", timeout=120000)
        pg.wait_for_function("document.body.classList.contains('is-ready')", timeout=180000)
        pg.wait_for_timeout(2600)
        wait_frames(pg, 1)
        pg.evaluate("document.getElementById('cursorRing')?.classList.remove('is-active'); document.getElementById('cursorDot')?.classList.remove('is-active');")
        intro = os.path.join(OUT, "desktop-intro.png"); pg.screenshot(path=intro, timeout=180000)
        save_jpg(intro, "01-intro.jpg")
        # enter via real click (starts audio)
        pg.click("#enterBtn")
        pg.wait_for_function("parseFloat(getComputedStyle(document.getElementById('ui')).opacity) > 0.99", timeout=40000)
        wait_frames(pg, 2)
        pg.evaluate("document.getElementById('cursorRing')?.classList.remove('is-active'); document.getElementById('cursorDot')?.classList.remove('is-active');")
        names = [(0, "02-genesis.jpg"), (1, "03-awakening.jpg"), (2, "04-orbit.jpg"), (3, "05-rift.jpg"), (4, "06-eternity.jpg")]
        for act, name in names:
            pg.evaluate(f"window.__AETHERION__.setAct({act}, {{syncAudio:false}}); window.__AETHERION__.actTime = 1.8; window.__AETHERION__.surge = 0; window.__AETHERION__.waves = []; window.__AETHERION__.noteActivity();")
            wait_frames(pg, 2)
            pg.wait_for_function("parseFloat(getComputedStyle(document.getElementById('heroTitle')).opacity) > 0.985", timeout=40000)
            pg.evaluate("window.__AETHERION__.actTime = 1.8; window.__AETHERION__.noteActivity(); document.getElementById('cursorRing')?.classList.remove('is-active'); document.getElementById('cursorDot')?.classList.remove('is-active');")
            wait_frames(pg, 1)
            path = os.path.join(OUT, f"desktop-act{act}.png"); pg.screenshot(path=path, timeout=180000)
            save_jpg(path, name)
        # caption moment
        pg.evaluate("window.__AETHERION__.setAct(2,{syncAudio:false}); window.__AETHERION__.actTime = 3.3; window.__AETHERION__.noteActivity();")
        wait_frames(pg, 2)
        pg.wait_for_function("document.getElementById('caption').classList.contains('is-visible')", timeout=30000)
        pg.wait_for_function("parseFloat(getComputedStyle(document.getElementById('caption')).opacity) > 0.97", timeout=30000)
        pg.evaluate("window.__AETHERION__.actTime = 3.4; document.getElementById('cursorRing')?.classList.remove('is-active'); document.getElementById('cursorDot')?.classList.remove('is-active');")
        wait_frames(pg, 1)
        cap = os.path.join(OUT, "desktop-caption.png"); pg.screenshot(path=cap, timeout=180000)
        save_jpg(cap, "07-oracle-caption.jpg")
        # manifesto panel
        pg.evaluate("window.__AETHERION__.toggleAbout(true)")
        pg.wait_for_function("getComputedStyle(document.querySelector('.about-panel')).transform === 'matrix(1, 0, 0, 1, 0, 0)'", timeout=30000)
        pg.wait_for_timeout(300)
        pg.evaluate("document.getElementById('cursorRing')?.classList.remove('is-active'); document.getElementById('cursorDot')?.classList.remove('is-active');")
        about = os.path.join(OUT, "desktop-manifesto.png"); pg.screenshot(path=about, timeout=180000)
        save_jpg(about, "08-manifesto.jpg")
        print("desktop console errors:", errors)
        pg.close()

        # ---------------- Mobile 390x844 @2x ----------------
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, has_touch=True)
        m = ctx.new_page(); m.set_default_timeout(180000); merrs = []
        m.on("console", lambda x: merrs.append(x.text) if x.type == "error" else None)
        m.on("pageerror", lambda e: merrs.append(str(e)))
        m.goto(f"{BASE}/index.html?quality=high&adaptive=0&dbg=snap", wait_until="load", timeout=120000)
        m.wait_for_function("document.body.classList.contains('is-ready')", timeout=180000)
        m.wait_for_timeout(2600); wait_frames(m, 1)
        p = os.path.join(OUT, "mobile-intro.png"); m.screenshot(path=p, timeout=180000); save_jpg(p, "09-mobile-intro.jpg", quality=92)
        m.tap("#skipBtn")
        m.wait_for_function("window.__AETHERION__.actIndex === 2 && parseFloat(getComputedStyle(document.getElementById('ui')).opacity) > 0.985", timeout=40000)
        wait_frames(m, 2)
        m.evaluate("window.__AETHERION__.actTime = 1.8; window.__AETHERION__.noteActivity();")
        wait_frames(m, 2)
        m.wait_for_function("parseFloat(getComputedStyle(document.getElementById('heroTitle')).opacity) > 0.985", timeout=30000)
        p = os.path.join(OUT, "mobile-orbit.png"); m.screenshot(path=p, timeout=180000); save_jpg(p, "10-mobile-orbit.jpg", quality=92)
        m.evaluate("window.__AETHERION__.setAct(4,{syncAudio:false}); window.__AETHERION__.actTime = 2.6; window.__AETHERION__.noteActivity();")
        wait_frames(m, 2)
        m.wait_for_function("document.getElementById('caption').classList.contains('is-visible') && parseFloat(getComputedStyle(document.getElementById('caption')).opacity) > 0.97", timeout=30000)
        m.evaluate("window.__AETHERION__.actTime = 3.0;")
        wait_frames(m, 1)
        p = os.path.join(OUT, "mobile-eternity.png"); m.screenshot(path=p, timeout=180000); save_jpg(p, "11-mobile-eternity-caption.jpg", quality=92)
        print("mobile console errors:", merrs)
        ctx.close()
        browser.close()
    srv.shutdown()

if __name__ == "__main__":
    main()
