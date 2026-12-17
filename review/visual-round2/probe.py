#!/usr/bin/env python3
import time, json, sys
from playwright.sync_api import sync_playwright

URL = "https://aetherion.sohail-remote.top/?quality=high&adaptive=0&dbg=snap"
ARGS = ['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist','--autoplay-policy=no-user-gesture-required']

with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True, args=ARGS)
    ctx = b.new_context(viewport={'width':1440,'height':900}, device_scale_factor=1)
    page = ctx.new_page()
    page.on('console', lambda m: print('CONSOLE', m.type, m.text[:300], flush=True))
    page.on('pageerror', lambda e: print('PAGEERROR', e, flush=True))
    t0=time.time()
    page.goto(URL, wait_until='domcontentloaded', timeout=180000)
    print('goto', round(time.time()-t0,2), flush=True)
    page.wait_for_function("document.body.classList.contains('is-ready') && window.__AETHERION__ && window.__AETHERION__.ready", timeout=180000)
    print('ready', round(time.time()-t0,2), flush=True)
    info = page.evaluate("""() => { const a=window.__AETHERION__; return {q:a.quality, sw:a.softwareGL, renderer:a.glRenderer, frame:a.frameCount, fps:a.fpsAvg, scale:a.renderScale, sceneW:a.sceneW, sceneH:a.sceneH, body:document.body.className, introOp:getComputedStyle(document.getElementById('intro')).opacity, titleOp:getComputedStyle(document.getElementById('introTitle')).opacity}; }""")
    print(json.dumps(info, indent=2), flush=True)
    time.sleep(3)
    t1=time.time()
    page.screenshot(path='review/visual-round2/shots/_probe_intro.png', timeout=180000)
    print('screenshot intro took', round(time.time()-t1,2), 'total', round(time.time()-t0,2), flush=True)
    info = page.evaluate("""() => { const a=window.__AETHERION__; return {frame:a.frameCount, fps:a.fpsAvg, scale:a.renderScale, sceneW:a.sceneW, sceneH:a.sceneH}; }""")
    print(json.dumps(info), flush=True)
    b.close()
