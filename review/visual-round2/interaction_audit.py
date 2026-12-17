#!/usr/bin/env python3
"""Code + live interaction checks for ÆTHERION round-2 review (no production changes)."""
import json, time, os
from playwright.sync_api import sync_playwright
ARGS = ['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist','--autoplay-policy=no-user-gesture-required']
URL = "https://aetherion.sohail-remote.top/?quality=soft&adaptive=0&dbg=snap"
out = {}
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True, args=ARGS)
    ctx = b.new_context(viewport={'width':1440,'height':900}, device_scale_factor=1)
    page = ctx.new_page(); page.set_default_timeout(180000)
    page.goto(URL, wait_until='domcontentloaded', timeout=180000)
    page.wait_for_function("document.body.classList.contains('is-ready') && !!window.__AETHERION__ && window.__AETHERION__.ready === true", timeout=180000)
    out['boot'] = page.evaluate("() => { const a=window.__AETHERION__; return {quality:a.quality, finePointer:a.finePointer, autoTour:a.autoTour, attract:a.attract, hasCursor:document.documentElement.classList.contains('has-cursor')}; }")
    # keyboard '3' on intro enters Orbit directly
    page.keyboard.press('3')
    page.wait_for_function("document.body.classList.contains('is-entered')", timeout=30000)
    time.sleep(0.3)
    out['press3_enter'] = page.evaluate("() => { const a=window.__AETHERION__; return {act:a.actIndex, attract:a.attract, autoTour:a.autoTour, title:document.getElementById('heroTitle').textContent, body:document.body.className}; }")
    # ArrowRight -> Rift, autoTour pauses
    page.keyboard.press('ArrowRight'); time.sleep(0.25)
    out['arrowRight'] = page.evaluate("() => { const a=window.__AETHERION__; return {act:a.actIndex, title:document.getElementById('heroTitle').textContent, autoTour:a.autoTour, autoLabel:document.querySelector('#autoBtn .auto-state').textContent, toast:document.getElementById('toast').textContent, toastVisible:document.getElementById('toast').classList.contains('is-visible')}; }")
    # Space -> surge
    page.keyboard.press('Space'); time.sleep(0.12)
    out['space_surge'] = page.evaluate("() => { const a=window.__AETHERION__; return {surge:+a.surge.toFixed(2), flash:+a.flash.toFixed(3), waves:a.waves.length, surgingClass:document.body.classList.contains('is-surging')}; }")
    # H hides UI, H restores
    page.keyboard.press('h'); time.sleep(1.2)
    out['hide_ui'] = page.evaluate("() => { const a=window.__AETHERION__; const cs=getComputedStyle(document.getElementById('ui')); return {uiHidden:a.uiHidden, uiOpacity:cs.opacity, uiVisibility:cs.visibility, revealDisplay:getComputedStyle(document.getElementById('uiReveal')).display}; }")
    page.keyboard.press('h'); time.sleep(1.2)
    out['show_ui'] = page.evaluate("() => { const a=window.__AETHERION__; const cs=getComputedStyle(document.getElementById('ui')); return {uiHidden:a.uiHidden, uiOpacity:cs.opacity, uiVisibility:cs.visibility}; }")
    # I opens Manifesto; Escape closes and restores focus
    page.keyboard.press('i'); time.sleep(1.0)
    out['manifesto_open'] = page.evaluate("() => { const a=window.__AETHERION__; return {aboutOpen:a.aboutOpen, ariaHidden:document.getElementById('about').getAttribute('aria-hidden'), focus:document.activeElement.id, uiInert:document.getElementById('ui').inert}; }")
    page.keyboard.press('Escape'); time.sleep(0.4)
    out['manifesto_close'] = page.evaluate("() => { const a=window.__AETHERION__; return {aboutOpen:a.aboutOpen, focus:document.activeElement.id, uiInert:document.getElementById('ui').inert}; }")
    # Canvas click -> surge (real pointer path)
    time.sleep(0.1)
    page.mouse.click(720, 450); time.sleep(0.15)
    out['canvas_click_surge'] = page.evaluate("() => { const a=window.__AETHERION__; return {surge:+a.surge.toFixed(2), waves:a.waves.length, surgingClass:document.body.classList.contains('is-surging')}; }")
    # Hover CTA cursor state on intro requires fresh page; just report CSS + cursor z/color
    out['cursor_css'] = page.evaluate("() => { const d=getComputedStyle(document.getElementById('cursorDot')); const r=getComputedStyle(document.getElementById('cursorRing')); return {dotBg:d.backgroundColor, ringBorder:r.borderColor, z:r.zIndex, blend:r.mixBlendMode}; }")
    ctx.close(); b.close()
print(json.dumps(out, indent=2))
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'interaction-audit.json'), 'w') as f: json.dump(out, f, indent=2)
