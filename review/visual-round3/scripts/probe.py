#!/usr/bin/env python3
import json, sys, time
from playwright.sync_api import sync_playwright

URL = "https://aetherion.sohail-remote.top/?quality=high&adaptive=0&dbg=snap"
ARGS = ['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist','--autoplay-policy=no-user-gesture-required']

with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True, args=ARGS)
    ctx = b.new_context(viewport={'width':1440,'height':900}, device_scale_factor=1)
    pg = ctx.new_page()
    logs=[]; errs=[]
    pg.on('console', lambda m: logs.append((m.type, m.text[:300])))
    pg.on('pageerror', lambda e: errs.append(str(e)[:500]))
    t0=time.time()
    pg.goto(URL, wait_until='domcontentloaded', timeout=120000)
    pg.wait_for_selector('body.is-ready', state='attached', timeout=180000)
    t_ready=time.time()-t0
    pg.wait_for_timeout(2500)
    info=pg.evaluate("""() => {
      const a=window.__AETHERION__; const b=document.body;
      const cs=(sel)=>{const e=document.querySelector(sel); if(!e) return null; const c=getComputedStyle(e); return {font:c.fontFamily,size:c.fontSize,opacity:c.opacity,display:c.display,color:c.color}};
      return {classes:b.className, title:document.title, quality:a.quality, softwareGL:a.softwareGL, glRenderer:a.glRenderer,
        renderScale:a.renderScale, sceneW:a.sceneW, sceneH:a.sceneH, canvasW:a.canvas.width, canvasH:a.canvas.height,
        finePointer:a.finePointer, touch:document.body.classList.contains('is-touch'), attract:a.attract, actIndex:a.actIndex, actTime:a.actTime,
        heroTitle:cs('#heroTitle'), heroTitleGrad:(()=>{const e=document.querySelector('#heroTitle');return getComputedStyle(e).backgroundImage})(),
        introOpacity:cs('#intro').opacity, uiOpacity:cs('#ui').opacity,
        introFont:cs('.intro-desc'), heroQuoteFont:cs('#heroQuote'), ctlFont:cs('.ctl'), microFont:cs('.micro'), wordmarkFont:cs('#aboutTitle'),
        coreMarker:cs('#coreMarker'), telemetry:cs('.telemetry')};
    }""")
    print(json.dumps(info, indent=2))
    print('ready_secs', round(t_ready,2), 'logs', logs[:10], 'errors', errs)
    t1=time.time()
    pg.screenshot(path='review/visual-round3/raw/probe_intro.png', timeout=240000)
    print('shot_secs', round(time.time()-t1,2))
    # check frame progression
    at1=pg.evaluate("window.__AETHERION__.frameCount")
    pg.wait_for_timeout(3000)
    at2=pg.evaluate("window.__AETHERION__.frameCount")
    print('frames in 3s', at2-at1, 'actTime', pg.evaluate("window.__AETHERION__.actTime"))
    b.close()
