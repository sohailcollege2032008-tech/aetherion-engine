#!/usr/bin/env python3
import json, time
from playwright.sync_api import sync_playwright

SPOOF = """
(() => {
  const orig = WebGL2RenderingContext.prototype.getParameter;
  WebGL2RenderingContext.prototype.getParameter = function(p) {
    if (p === 0x9246) return 'ANGLE (NVIDIA, NVIDIA GeForce RTX 4080 Direct3D11 vs_5_0 ps_5_0, D3D11)';
    return orig.call(this, p);
  };
})();
"""
URL = "https://aetherion.sohail-remote.top/?quality=high&adaptive=0&dbg=snap"
ARGS = ['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist','--autoplay-policy=no-user-gesture-required']
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True, args=ARGS)
    ctx = b.new_context(viewport={'width':1440,'height':900}, device_scale_factor=1)
    ctx.add_init_script(SPOOF)
    pg = ctx.new_page()
    logs=[]; errs=[]
    pg.on('console', lambda m: logs.append((m.type, m.text[:300])))
    pg.on('pageerror', lambda e: errs.append(str(e)[:500]))
    t0=time.time()
    pg.goto(URL, wait_until='domcontentloaded', timeout=120000)
    pg.wait_for_selector('body.is-ready', state='attached', timeout=180000)
    t_ready=time.time()-t0
    pg.wait_for_timeout(3500)
    info=pg.evaluate("""() => {const a=window.__AETHERION__; return {cls:document.body.className, softwareGL:a.softwareGL, glRenderer:a.glRenderer, quality:a.quality, frames:a.frameCount, marker:getComputedStyle(document.querySelector('#coreMarker')).display, cursor:getComputedStyle(document.querySelector('#cursorRing')).display};}""")
    print(info, 'ready', round(t_ready,2), 'errs', errs, 'logs', logs[:5])
    t1=time.time(); pg.screenshot(path='review/visual-round3/raw/spoof_intro.png', timeout=240000); print('shot', round(time.time()-t1,2))
    f1=pg.evaluate("window.__AETHERION__.frameCount"); pg.wait_for_timeout(3000); f2=pg.evaluate("window.__AETHERION__.frameCount"); print('frames/3s', f2-f1)
    b.close()
