#!/usr/bin/env python3
"""Clean (non idle-dimmed) mobile + landscape Orbit/caption stills for round-2 review."""
import json, os, time
from playwright.sync_api import sync_playwright

BASE = "https://aetherion.sohail-remote.top/?quality=high&adaptive=0&dbg=snap"
ARGS = ['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist','--autoplay-policy=no-user-gesture-required']
OUT = os.path.dirname(os.path.abspath(__file__)); SHOTS = os.path.join(OUT, 'shots')

def frames(page, n=2):
    page.evaluate("""(n) => new Promise(res => { let i=0; const f=()=>{ if (++i>=n) res(); else requestAnimationFrame(f); }; requestAnimationFrame(f); })""", n)

def run(browser, label, w, h):
    print('==', label, w, h, '==', flush=True)
    ctx = browser.new_context(viewport={'width':w,'height':h}, device_scale_factor=2, is_mobile=True, has_touch=True)
    page = ctx.new_page(); page.set_default_timeout(300000)
    page.on('pageerror', lambda e: print('  [pageerror]', str(e)[:300], flush=True))
    page.goto(BASE, wait_until='domcontentloaded', timeout=300000)
    page.wait_for_function("document.body.classList.contains('is-ready') && !!window.__AETHERION__ && window.__AETHERION__.ready === true", timeout=300000)
    page.wait_for_function("getComputedStyle(document.getElementById('introTitle')).opacity > 0.985 && getComputedStyle(document.querySelector('.intro-foot')).opacity > 0.985", timeout=60000)
    page.locator('#enterBtn').click(timeout=60000)
    page.wait_for_function("getComputedStyle(document.getElementById('ui')).opacity > 0.99", timeout=60000)
    frames(page, 2)
    page.evaluate("() => { const a=window.__AETHERION__; a.idleMs=1e9; a.noteActivity(); }")

    # Orbit, settled, no caption
    page.evaluate("""() => { const a=window.__AETHERION__; a.autoTour=false; a.userYaw=0; a.userPitch=0; a.userZoom=1; a.setAct(2,{syncAudio:false,surge:false,atTime:10.0}); a.surge=0; a.flash=0; a.waves=[]; a.autoTour=false; a.idleMs=1e9; a.noteActivity(); }""")
    frames(page, 2)
    page.wait_for_function("getComputedStyle(document.getElementById('heroTitle')).opacity > 0.985", timeout=30000)
    page.evaluate("() => { const a=window.__AETHERION__; a.idleMs=1e9; a.noteActivity(); }")
    time.sleep(0.3)
    path = os.path.join(SHOTS, f'{label}-orbit.png')
    page.screenshot(path=path, timeout=300000)
    post = page.evaluate("() => ({body: document.body.className, act: window.__AETHERION__.actIndex, actTime: +window.__AETHERION__.actTime.toFixed(2), dim: document.body.classList.contains('ui-dim'), heroOp:getComputedStyle(document.getElementById('heroTitle')).opacity, uiOp:getComputedStyle(document.getElementById('ui')).opacity})")
    print('shot', path, post, flush=True)

    # Orbit, caption moment at 3.3
    page.evaluate("""() => { const a=window.__AETHERION__; a.setAct(2,{syncAudio:false,surge:false,atTime:3.3}); a.surge=0; a.flash=0; a.waves=[]; a.idleMs=1e9; a.noteActivity(); }""")
    frames(page, 2)
    page.wait_for_function("getComputedStyle(document.getElementById('heroTitle')).opacity > 0.985 && document.getElementById('caption').classList.contains('is-visible') && parseFloat(getComputedStyle(document.getElementById('caption')).opacity) > 0.95", timeout=30000)
    page.evaluate("() => { const a=window.__AETHERION__; a.idleMs=1e9; a.noteActivity(); }")
    time.sleep(0.25); frames(page, 1)
    page.evaluate("() => { const a=window.__AETHERION__; a.idleMs=1e9; a.noteActivity(); }")
    path = os.path.join(SHOTS, f'{label}-caption-orbit.png')
    page.screenshot(path=path, timeout=300000)
    post = page.evaluate("() => ({body: document.body.className, act: window.__AETHERION__.actIndex, actTime: +window.__AETHERION__.actTime.toFixed(2), dim: document.body.classList.contains('ui-dim'), heroOp:getComputedStyle(document.getElementById('heroTitle')).opacity, capOp:getComputedStyle(document.getElementById('caption')).opacity, capText:document.getElementById('captionText').textContent})")
    print('shot', path, post, flush=True)
    ctx.close()

with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True, args=ARGS)
    try:
        run(b, 'mobile', 390, 844)
        run(b, 'landscape', 844, 390)
    finally:
        b.close()
print('DONE', flush=True)
