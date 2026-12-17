#!/usr/bin/env python3
"""Live default intro (NO query, NO spoof) + CTA hover cursor inspection + reduced-motion probe."""
import json, time, datetime
from playwright.sync_api import sync_playwright

BASE = "https://aetherion.sohail-remote.top/"
ARGS = ['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist','--autoplay-policy=no-user-gesture-required']
OUT = "review/visual-round3/shots"
rec = {"started": datetime.datetime.now(datetime.UTC).isoformat(), "shots": [], "console": [], "pageerrors": [], "requests": [], "failed_requests": []}

def wait_js(pg, expr, timeout=180, poll=0.4):
    t0=time.time()
    while time.time()-t0 < timeout:
        try:
            v=pg.evaluate(expr)
            if v: return v
        except Exception:
            pass
        time.sleep(poll)
    raise TimeoutError(expr[:120])

def frames(pg, n=1):
    f=pg.evaluate("window.__AETHERION__.frameCount")
    wait_js(pg, f"window.__AETHERION__ && window.__AETHERION__.frameCount >= {f+n}", timeout=180)

def shot(pg, name):
    p=f"{OUT}/{name}.png"; t=time.time(); pg.screenshot(path=p, timeout=300000)
    r={"name":name,"file":p,"secs":round(time.time()-t,2)}; rec["shots"].append(r); print("SHOT", name, r["secs"], flush=True)

with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True, args=ARGS)
    ctx = b.new_context(viewport={'width':1440,'height':900}, device_scale_factor=1)
    pg = ctx.new_page()
    pg.on('console', lambda m: rec["console"].append([m.type, m.text[:400]]))
    pg.on('pageerror', lambda e: rec["pageerrors"].append(str(e)[:500]))
    pg.on('request', lambda r: rec["requests"].append(r.url))
    pg.on('requestfailed', lambda r: rec["failed_requests"].append([r.url, r.failure]))
    t0=time.time()
    pg.goto(BASE, wait_until='domcontentloaded', timeout=120000)
    pg.wait_for_selector('body.is-ready', state='attached', timeout=240000)
    rec["ready_secs"]=round(time.time()-t0,2)
    pg.wait_for_timeout(3800)
    frames(pg, 1)
    rec["env"]=pg.evaluate("""() => { const a=window.__AETHERION__; const w=document.querySelector('.intro-title').getBoundingClientRect(); return {url:location.href, quality:a.quality, softwareGL:a.softwareGL, glRenderer:a.glRenderer, renderScale:a.renderScale, sceneW:a.sceneW, sceneH:a.sceneH, canvasW:a.canvas.width, canvasH:a.canvas.height, cls:document.body.className, introOpacity:getComputedStyle(document.querySelector('#intro')).opacity, titleOpacity:getComputedStyle(document.querySelector('#introTitle')).opacity, font:getComputedStyle(document.querySelector('#aboutTitle')).fontFamily, fontCheck:{bodoni72:document.fonts.check('16px "Bodoni 72"'), didot:document.fonts.check('16px Didot'), bodoniMT:document.fonts.check('16px "Bodoni MT"'), playfair:document.fonts.check('16px "Playfair Display"'), nimbus:document.fonts.check('16px "Nimbus Roman"'), helveticaNeue:document.fonts.check('16px "Helvetica Neue"')}}; }""")
    print("ENV", rec["env"], flush=True)
    shot(pg, "live-default-intro")
    # Hover the gold CTA
    bb = pg.locator('#enterBtn').bounding_box()
    pg.mouse.move(bb['x']+bb['width']*0.52, bb['y']+bb['height']*0.5)
    pg.wait_for_timeout(1000); frames(pg, 2); pg.wait_for_timeout(500)
    rec["cta_hover"]=pg.evaluate("""() => { const r=document.querySelector('#cursorRing'), d=document.querySelector('#cursorDot'), b=document.querySelector('#enterBtn'); const rr=r.getBoundingClientRect(), bb=b.getBoundingClientRect(); const cs=getComputedStyle(r), cd=getComputedStyle(d);
      return {ring:{cx:+(rr.x+rr.width/2).toFixed(1), cy:+(rr.y+rr.height/2).toFixed(1), w:rr.width, h:rr.height, opacity:cs.opacity, blend:cs.mixBlendMode, bg:cs.backgroundColor, border:cs.borderColor, cls:r.className}, dot:{cx:+(d.getBoundingClientRect().x+2.5).toFixed(1), cy:+(d.getBoundingClientRect().y+2.5).toFixed(1), opacity:cd.opacity, blend:cd.mixBlendMode, bg:cd.backgroundColor, cls:d.className}, btn:{x:+bb.x.toFixed(1),y:+bb.y.toFixed(1),w:+bb.width.toFixed(1),h:+bb.height.toFixed(1)}, hover:b.matches(':hover'), bodyCls:document.body.className}; }""")
    print("HOVER", rec["cta_hover"], flush=True)
    shot(pg, "live-default-intro-cta-hover")
    rec["finished"]=datetime.datetime.now(datetime.UTC).isoformat()
    print("errors", rec["pageerrors"], "console", rec["console"][:6], "external", [u for u in rec["requests"] if not u.startswith(BASE)], flush=True)
    b.close()

    # Reduced-motion probe
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True, args=ARGS)
    ctx = b.new_context(viewport={'width':1440,'height':900}, device_scale_factor=1, reduced_motion='reduce')
    pg = ctx.new_page(); pg.goto(BASE+'?dbg=snap', wait_until='domcontentloaded', timeout=120000)
    pg.wait_for_selector('body.is-ready', state='attached', timeout=240000)
    rec["reduced_motion"]=pg.evaluate("""() => { const a=window.__AETHERION__; const btn=document.querySelector('.btn-primary'); return {autoTour:a.autoTour, reducedMotion:a.reducedMotion, introTitleAnim:getComputedStyle(document.querySelector('.intro-title')).animationDuration, heroSwapBtnBefore:getComputedStyle(btn,'::before').display, uiTransition:getComputedStyle(document.querySelector('#ui')).transitionDuration}; }""")
    print("REDUCED", rec["reduced_motion"], flush=True)
    b.close()
    with open('review/visual-round3/raw/live_default.json','w') as f: json.dump(rec,f,indent=2)
