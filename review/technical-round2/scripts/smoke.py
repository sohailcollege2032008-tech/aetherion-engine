#!/usr/bin/env python3
"""Independent smoke probe: live default vs low, local low. Read-only."""
import json, sys, time
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parents[1] / "evidence"
ARGS = ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader',
        '--ignore-gpu-blocklist', '--autoplay-policy=no-user-gesture-required']

def probe(browser, url, label, wait_ready=60):
    ctx = browser.new_context(viewport={"width": 1440, "height": 900})
    page = ctx.new_page()
    console, errs, reqs = [], [], []
    page.on("console", lambda m: console.append({"type": m.type, "text": m.text[:400]}))
    page.on("pageerror", lambda e: errs.append(str(e)[:600]))
    page.on("request", lambda r: reqs.append({"url": r.url, "type": r.resource_type}))
    t0 = time.time()
    try:
        page.goto(url, wait_until="domcontentloaded", timeout=90000)
        ready = False
        ready_ms = None
        while time.time() - t0 < wait_ready:
            st = page.evaluate("""() => {
              const a = window.__AETHERION__; if (!a) return null;
              return {ready: !!a.ready, booting: a.booting, frames: a.frameCount, quality: a.quality,
                      softwareGL: a.softwareGL, glRenderer: a.glRenderer, hdr: a.hdr,
                      bodyClass: document.body.className, progCount: a.prog ? Object.keys(a.prog).length : null,
                      counts: a.disk ? {disk:a.disk.count, dust:a.dust.count, stars:a.stars.count, streaks:a.streaks.count, shards:a.shardCount, ticks:a.tickCount}:null,
                      renderScale: a.renderScale, scene:[a.sceneW,a.sceneH], canvas:[a.canvas.width,a.canvas.height]};
            }""")
            if st and st.get("ready"):
                ready = True; ready_ms = round((time.time()-t0)*1000); break
            time.sleep(0.5)
        # sample fps for 3 s
        s0 = page.evaluate("() => ({f: window.__AETHERION__?.frameCount||0, t: performance.now()})")
        time.sleep(3)
        s1 = page.evaluate("() => ({f: window.__AETHERION__?.frameCount||0, t: performance.now()})")
        fps = round((s1['f']-s0['f'])/((s1['t']-s0['t'])/1000),2) if s1['t']>s0['t'] else None
        res = {"label": label, "url": url, "ready": ready, "ready_ms": ready_ms, "fps": fps,
               "state": st, "console": console, "page_errors": errs, "requests": reqs,
               "request_count": len(reqs),
               "external": [r for r in reqs if not (r['url'].startswith(url.split('?')[0].rsplit('/',0)[0]) or r['url'].startswith('https://aetherion.sohail-remote.top/') or r['url'].startswith('http://127.0.0.1'))]}
        page.screenshot(path=str(OUT / f"smoke-{label}.png"))
    except Exception as e:
        res = {"label": label, "url": url, "error": repr(e), "console": console, "page_errors": errs, "requests": reqs}
    ctx.close()
    return res

def main():
    out = []
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True, args=ARGS)
        for label, url in [
            ("live-low", "https://aetherion.sohail-remote.top/?quality=low&adaptive=0"),
        ]:
            r = probe(browser, url, label); out.append(r); print(json.dumps(r, ensure_ascii=False)[:2500], flush=True)
        browser.close()
    (OUT / "smoke.json").write_text(json.dumps(out, indent=2, ensure_ascii=False))

if __name__ == "__main__":
    main()
