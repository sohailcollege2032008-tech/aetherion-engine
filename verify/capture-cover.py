#!/usr/bin/env python3
"""Capture a 1200x630 share cover from the live intro (local static server, deterministic still)."""
import functools, http.server, os, socketserver, threading
from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "verify", "shots", "docs-src")
os.makedirs(OUT, exist_ok=True)
CHROME = "/usr/bin/google-chrome"
ARGS = ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist",
        "--autoplay-policy=no-user-gesture-required", "--disable-dev-shm-usage"]

class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass

def main():
    socketserver.TCPServer.allow_reuse_address = True
    srv = socketserver.ThreadingTCPServer(("127.0.0.1", 18886), functools.partial(Quiet, directory=ROOT))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(executable_path=CHROME, headless=True, args=ARGS)
            pg = b.new_page(viewport={"width": 1200, "height": 630}, device_scale_factor=1)
            pg.set_default_timeout(180000)
            pg.goto("http://127.0.0.1:18886/index.html?quality=high&adaptive=0&dbg=snap", wait_until="load", timeout=120000)
            pg.wait_for_function("document.body.classList.contains('is-ready')", timeout=180000)
            pg.wait_for_timeout(2600)
            pg.evaluate("window.__AETHERION__.noteActivity(); document.getElementById('cursorRing')?.classList.remove('is-active'); document.getElementById('cursorDot')?.classList.remove('is-active');")
            base = pg.evaluate("window.__AETHERION__.frameCount")
            pg.wait_for_function(f"window.__AETHERION__.frameCount >= {base + 2}", timeout=120000)
            src = os.path.join(OUT, "cover-1200x630.png")
            pg.screenshot(path=src, timeout=180000)
            b.close()
    finally:
        srv.shutdown()
    im = Image.open(src).convert("RGB")
    for name in ("docs/cover.jpg", "og-cover.jpg"):
        dst = os.path.join(ROOT, name)
        im.save(dst, quality=88, optimize=True, progressive=True)
        print("wrote", dst, im.size, os.path.getsize(dst) // 1024, "KB")

if __name__ == "__main__":
    main()
