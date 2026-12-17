#!/usr/bin/env python3
"""Deterministic screenshot + console audit for ÆTHERION (Playwright/Chromium).

QA-only: freezes CSS motion, snaps camera/mood interpolation and advances a few
simulation frames so captures are reproducible even on a software GPU.
"""
import argparse, json, os, sys, threading, time, http.server, socketserver, functools
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "verify", "shots")
CHROME = "/usr/bin/google-chrome"

FREEZE_CSS = """
*, *::before, *::after { animation-duration: .001s !important; animation-delay: 0s !important;
  transition-duration: .001s !important; transition-delay: 0s !important; }
"""

class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass

def serve(port):
    handler = functools.partial(Quiet, directory=ROOT)
    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.ThreadingTCPServer(("127.0.0.1", port), handler)
    t = threading.Thread(target=httpd.serve_forever, daemon=True); t.start()
    return httpd

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--width", type=int, default=1440)
    ap.add_argument("--height", type=int, default=900)
    ap.add_argument("--query", default="quality=high&adaptive=0")
    ap.add_argument("--tag", default="desktop")
    ap.add_argument("--acts", default="2")
    ap.add_argument("--enter", default="click")   # click | api | none
    ap.add_argument("--start-act", type=int, default=0)
    ap.add_argument("--act-time", type=float, default=1.2)
    ap.add_argument("--capture-intro", type=int, default=1)
    ap.add_argument("--frames", type=int, default=2)
    ap.add_argument("--port", type=int, default=8731)
    ap.add_argument("--debug", default="snap")
    args = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)
    httpd = serve(args.port)
    logs = []
    extra = []
    if args.debug: extra.append("dbg=" + args.debug)
    q = args.query + ("&" + "&".join(extra) if extra else "")
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=CHROME, headless=True, args=[
            "--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader",
            "--ignore-gpu-blocklist", "--autoplay-policy=no-user-gesture-required",
            "--disable-dev-shm-usage",
        ])
        page = browser.new_page(viewport={"width": args.width, "height": args.height}, device_scale_factor=1)
        page.on("console", lambda m: logs.append({"type": m.type, "text": m.text}))
        page.on("pageerror", lambda e: logs.append({"type": "pageerror", "text": str(e)}))
        url = f"http://127.0.0.1:{args.port}/index.html?{q}"
        t0 = time.time()
        page.goto(url, wait_until="load", timeout=120000)
        page.wait_for_function("document.body.classList.contains('is-ready')", timeout=180000)

        def wait_frames(n=1, timeout=90000):
            base = page.evaluate("window.__AETHERION__.frameCount")
            page.wait_for_function(f"window.__AETHERION__.frameCount >= {base + n}", timeout=timeout)

        wait_frames(1)
        print(f"ready {time.time()-t0:.2f}s state:", page.evaluate("({gl: !!window.__AETHERION__?.gl, hdr: window.__AETHERION__?.hdr, q: window.__AETHERION__?.quality, scale: window.__AETHERION__?.renderScale, audio: !!window.__AETHERION__?.audio})"))

        if args.capture_intro:
            page.wait_for_timeout(2200)
            wait_frames(1)
            page.evaluate("document.getElementById('cursorRing')?.classList.remove('is-active')")
            page.screenshot(path=os.path.join(OUT, f"{args.tag}-intro.png"))

        if args.enter == "click":
            page.click("#enterBtn", timeout=20000)
            wait_frames(2)
            page.wait_for_function("parseFloat(getComputedStyle(document.getElementById('ui')).opacity) > 0.99", timeout=30000)
        elif args.enter == "api":
            page.evaluate(f"window.__AETHERION__.enter({args.start_act})")
            wait_frames(2)
            page.evaluate(f"window.__AETHERION__.setAct({args.start_act}, {{syncAudio:false}})")
            wait_frames(1)
            page.wait_for_function("parseFloat(getComputedStyle(document.getElementById('ui')).opacity) > 0.99", timeout=30000)
        elif args.enter == "none":
            # jump directly while keeping attract style hidden (for quick state capture)
            page.evaluate("document.body.classList.remove('is-intro'); document.body.classList.add('is-entered')")

        for a in [int(x) for x in args.acts.split(",") if x.strip() != ""]:
            if args.enter == "none":
                page.evaluate(f"window.__AETHERION__.setAct({a}, {{syncAudio:false}})")
                page.evaluate("document.body.classList.add('is-entered')")
            else:
                page.evaluate(f"window.__AETHERION__.setAct({a}, {{syncAudio:false}})")
            page.evaluate(f"window.__AETHERION__.actTime = {args.act_time}; window.__AETHERION__.surge = 0; window.__AETHERION__.waves = [];")
            wait_frames(args.frames)
            page.wait_for_function("parseFloat(getComputedStyle(document.getElementById('heroTitle')).opacity) > 0.985", timeout=30000)
            page.evaluate(f"window.__AETHERION__.actTime = {args.act_time};")
            wait_frames(1)
            page.evaluate("window.__AETHERION__.noteActivity && window.__AETHERION__.noteActivity()")
            wait_frames(1)
            path = os.path.join(OUT, f"{args.tag}-act{a}.png")
            page.screenshot(path=path)
            st = page.evaluate("({act: window.__AETHERION__.actIndex, t: +window.__AETHERION__.actTime.toFixed(2), scale: window.__AETHERION__.renderScale, frames: window.__AETHERION__.frameCount, cap: document.getElementById('caption').classList.contains('is-visible'), heroOpacity: getComputedStyle(document.getElementById('hero')).opacity, titleOpacity: getComputedStyle(document.getElementById('heroTitle')).opacity, temp: document.getElementById('tempValue').textContent})")
            print("act", a, st, "->", os.path.relpath(path, ROOT))
        errs = [l for l in logs if l["type"] in ("error", "pageerror")]
        print("CONSOLE_ERRORS", len(errs))
        for e in errs[:12]: print("  ", e)
        warns = [l for l in logs if l["type"] == "warning"]
        print("CONSOLE_WARNINGS", len(warns))
        for w in warns[:8]: print("  ", w)
        browser.close()
    httpd.shutdown()

if __name__ == "__main__":
    main()
