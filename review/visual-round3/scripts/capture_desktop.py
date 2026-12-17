#!/usr/bin/env python3
"""ÆTHERION independent visual review — desktop 1440x900 captures (fresh, round 3).

The server has no GPU; Chrome's ANGLE/SwiftShader reports a software renderer, which makes the
site add body.is-soft (a perf fallback that hides the core marker and drops backdrop blur).
To judge the full hardware-GPU path we mask ONLY UNMASKED_RENDERER_WEBGL before page scripts run,
while the URL pins ?quality=high&adaptive=0&dbg=snap exactly as briefed. No production file is touched.
"""
import json, time, datetime
from playwright.sync_api import sync_playwright

BASE = "https://aetherion.sohail-remote.top/"
URL = BASE + "?quality=high&adaptive=0&dbg=snap"
ARGS = ['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist','--autoplay-policy=no-user-gesture-required']
SPOOF = """
(() => {
  const wrap = (proto) => {
    if (!proto || !proto.getParameter) return;
    const orig = proto.getParameter;
    proto.getParameter = function(p) {
      if (p === 0x9246) return 'ANGLE (NVIDIA, NVIDIA GeForce RTX 4080 Direct3D11 vs_5_0 ps_5_0, D3D11)';
      return orig.call(this, p);
    };
  };
  wrap(window.WebGL2RenderingContext && WebGL2RenderingContext.prototype);
  wrap(window.WebGLRenderingContext && WebGLRenderingContext.prototype);
})();
"""
OUT = "review/visual-round3/shots"
ACTS = [(0,'genesis'),(1,'awakening'),(2,'orbit'),(3,'rift'),(4,'eternity')]
record = {"url": URL, "viewport": "1440x900", "dpr": 1, "shots": [], "console": [], "pageerrors": [], "started": datetime.datetime.utcnow().isoformat()+"Z"}

def wait_js(pg, expr, timeout=120, poll=0.4):
    t0=time.time()
    while time.time()-t0 < timeout:
        try:
            v=pg.evaluate(expr)
            if v: return v
        except Exception as e:
            last=e
        time.sleep(poll)
    raise TimeoutError(f'wait_js timeout: {expr[:160]}')

def frames(pg, n=2):
    f = pg.evaluate("window.__AETHERION__.frameCount")
    wait_js(pg, f"window.__AETHERION__ && window.__AETHERION__.frameCount >= {f+n}", timeout=180)

def keep_active(pg):
    pg.evaluate("""() => { const a=window.__AETHERION__; a.idleMs=1e9; clearTimeout(a.idleTimer); document.body.classList.remove('ui-dim'); }""")

def shot(pg, name):
    p = f"{OUT}/{name}.png"
    # deterministic active HUD: SwiftShader screenshots can exceed the 20s idle-dim timer
    was_dim = pg.evaluate("document.body.classList.contains('ui-dim')")
    keep_active(pg)
    if was_dim: pg.wait_for_timeout(1000)
    t = time.time()
    pg.screenshot(path=p, timeout=240000)
    rec = pg.evaluate("""() => { const a=window.__AETHERION__; return {act:a.actIndex, actTime:a.actTime, frame:a.frameCount, surge:a.surge, waves:a.waves.length, cls:document.body.className, caption:getComputedStyle(document.querySelector('#caption')).opacity, captionShown:document.querySelector('#caption').classList.contains('is-visible'), captionText:document.querySelector('#captionText').textContent, heroTitle:document.querySelector('#heroTitle').textContent, heroOpacity:getComputedStyle(document.querySelector('#heroTitle')).opacity, uiOpacity:getComputedStyle(document.querySelector('#ui')).opacity}; }""")
    rec.update({"name": name, "file": p, "secs": round(time.time()-t, 2), "utc": datetime.datetime.utcnow().isoformat()+"Z"})
    record["shots"].append(rec)
    print("SHOT", name, rec["secs"], "s act", rec["act"], rec["actTime"], "surge", round(rec["surge"],3), "caption", rec["caption"], rec["captionShown"], flush=True)

def set_act(pg, i, at=12.0, keep_surge=False):
    pg.evaluate("""({i, at}) => { const a=window.__AETHERION__; a.setAct(i, {atTime: at, surge:false, syncAudio:false});
        a.surge=0; a.flash=0; a.waves=[]; document.body.classList.remove('is-surging'); a.idleMs=1e9; clearTimeout(a.idleTimer); document.body.classList.remove('ui-dim'); }""", {"i": i, "at": at})
    frames(pg, 2)
    pg.wait_for_timeout(1100)

def caption(pg, at=3.3):
    pg.evaluate("(at) => { const a=window.__AETHERION__; a.actTime=at; a.idleMs=1e9; clearTimeout(a.idleTimer); document.body.classList.remove('ui-dim'); }", at)
    wait_js(pg, """(() => { const c=document.querySelector('#caption'); return c.classList.contains('is-visible') && parseFloat(getComputedStyle(c).opacity) > 0.95; })()""", timeout=90)
    frames(pg, 1)
    pg.wait_for_timeout(350)

with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True, args=ARGS)
    ctx = b.new_context(viewport={'width':1440,'height':900}, device_scale_factor=1)
    ctx.add_init_script(SPOOF)
    pg = ctx.new_page()
    pg.on('console', lambda m: record["console"].append([m.type, m.text[:400]]))
    pg.on('pageerror', lambda e: record["pageerrors"].append(str(e)[:600]))
    t0 = time.time()
    pg.goto(URL, wait_until='domcontentloaded', timeout=120000)
    pg.wait_for_selector('body.is-ready', state='attached', timeout=180000)
    record["ready_secs"] = round(time.time()-t0, 2)
    pg.wait_for_timeout(3200)
    # verify readiness gates
    wait_js(pg, """(() => { const a=window.__AETHERION__; return a && a.ready && !document.body.classList.contains('is-soft'); })()""", timeout=60)
    record["env"] = pg.evaluate("""() => { const a=window.__AETHERION__; return {quality:a.quality, softwareGL:a.softwareGL, glRenderer:a.glRenderer, renderScale:a.renderScale, sceneW:a.sceneW, sceneH:a.sceneH, canvasW:a.canvas.width, canvasH:a.canvas.height, finePointer:a.finePointer, isTouch:document.body.classList.contains('is-touch'), dpr:a.dpr}; }""")
    print("ENV", record["env"], flush=True)

    # 1) Intro
    frames(pg, 1)
    shot(pg, "desktop-intro")

    # 1b) Hover over the gold CTA (custom cursor contrast)
    btn = pg.locator('#enterBtn')
    bb = btn.bounding_box()
    pg.mouse.move(bb['x'] + bb['width']*0.52, bb['y'] + bb['height']*0.5)
    pg.wait_for_timeout(900)
    frames(pg, 2)
    pg.wait_for_timeout(400)
    record["cta_hover"] = pg.evaluate("""() => { const r=document.querySelector('#cursorRing'), d=document.querySelector('#cursorDot'), b=document.querySelector('#enterBtn');
      const rr=r.getBoundingClientRect(), bb=b.getBoundingClientRect();
      return {ring:{x:rr.x+rr.width/2,y:rr.y+rr.height/2,w:rr.width,h:rr.height,opacity:getComputedStyle(r).opacity,cls:r.className}, dot:{x:d.getBoundingClientRect().x+2.5,y:d.getBoundingClientRect().y+2.5,opacity:getComputedStyle(d).opacity}, btn:{x:bb.x,y:bb.y,w:bb.width,h:bb.height}, hover:b.matches(':hover')}; }""")
    shot(pg, "desktop-intro-cta-hover")
    pg.mouse.move(1240, 180)
    pg.wait_for_timeout(300)

    # 2) Enter via real click -> Act I Genesis
    pg.locator('#enterBtn').click(timeout=30000)
    wait_js(pg, """(() => { const ui=document.querySelector('#ui'); const h=document.querySelector('#heroTitle'); return document.body.classList.contains('is-entered') && parseFloat(getComputedStyle(ui).opacity) > 0.99 && parseFloat(getComputedStyle(h).opacity) > 0.985 && window.__AETHERION__.frameCount > 2; })()""", timeout=120)
    keep_active(pg)
    pg.mouse.move(2, 898)
    pg.wait_for_timeout(300)
    record["after_enter"] = pg.evaluate("""() => { const a=window.__AETHERION__; return {act:a.actIndex, title:document.querySelector('#heroTitle').textContent, attr:document.querySelector('#heroKicker').textContent, uiOpacity:getComputedStyle(document.querySelector('#ui')).opacity}; }""")

    for i, ident in ACTS:
        if i != 0:
            set_act(pg, i, at=12.0)
        else:
            pg.evaluate("""() => { const a=window.__AETHERION__; a.actTime=12.0; a.surge=0; a.flash=0; a.waves=[]; document.body.classList.remove('is-surging'); a.idleMs=1e9; clearTimeout(a.idleTimer); document.body.classList.remove('ui-dim'); }""")
            frames(pg, 2)
            pg.wait_for_timeout(900)
        wait_js(pg, "parseFloat(getComputedStyle(document.querySelector('#heroTitle')).opacity) > 0.985", timeout=60, poll=0.2)
        shot(pg, f"desktop-act{i+1}-{ident}")
        caption(pg, 3.3)
        shot(pg, f"desktop-act{i+1}-{ident}-caption")

    # 3) Surge moment on Orbit (frozen mid-wave for deterministic still)
    set_act(pg, 2, at=10.4)
    pg.evaluate("""() => { const a=window.__AETHERION__; a.surge=1.0; a.flash=0.05; a.waves=[{t:0.18,dur:1.42,gain:1.0}]; document.body.classList.add('is-surging'); }""")
    frames(pg, 1)
    shot(pg, "desktop-orbit-surge")
    pg.evaluate("() => { const a=window.__AETHERION__; a.surge=0; a.flash=0; a.waves=[]; document.body.classList.remove('is-surging'); }")

    # 4) Manifesto top + scrolled bottom (open via real button click)
    set_act(pg, 2, at=12.0)
    pg.locator('#aboutBtn').click(timeout=30000)
    pg.wait_for_selector('#about.is-open', timeout=15000)
    pg.wait_for_timeout(1300)
    frames(pg, 2)
    record["manifesto"] = pg.evaluate("""() => { const p=document.querySelector('.about-panel'); const c=document.querySelector('#aboutClose'); const r=c.getBoundingClientRect(); return {scrollH:p.scrollHeight, clientH:p.clientHeight, scrollTop:p.scrollTop, closeRect:{x:r.x,y:r.y,w:r.width,h:r.height}, scrollW:p.scrollWidth, clientW:p.clientWidth}; }""")
    shot(pg, "desktop-manifesto-top")
    pg.evaluate("() => { const p=document.querySelector('.about-panel'); p.scrollTop = p.scrollHeight; }")
    pg.wait_for_timeout(900)
    frames(pg, 1)
    record["manifesto_bottom"] = pg.evaluate("""() => { const p=document.querySelector('.about-panel'); const c=document.querySelector('#aboutClose'); const r=c.getBoundingClientRect(); return {scrollTop:p.scrollTop, scrollH:p.scrollHeight, clientH:p.clientHeight, closeRect:{x:r.x,y:r.y,w:r.width,h:r.height}, closeVisible: r.bottom>0 && r.top<innerHeight}; }""")
    shot(pg, "desktop-manifesto-bottom")

    record["finished"] = datetime.datetime.utcnow().isoformat()+"Z"
    with open('review/visual-round3/raw/desktop_capture.json','w') as f:
        json.dump(record, f, indent=2)
    print("DONE", record["finished"], "errors", record["pageerrors"], "console_count", len(record["console"]), flush=True)
    b.close()
