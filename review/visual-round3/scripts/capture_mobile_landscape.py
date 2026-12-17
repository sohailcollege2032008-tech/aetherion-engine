#!/usr/bin/env python3
"""ÆTHERION independent visual review — mobile 390x844 (DPR 2) + landscape 844x390 (DPR 2)."""
import json, time, datetime
from playwright.sync_api import sync_playwright

BASE = "https://aetherion.sohail-remote.top/"
URL = BASE + "?quality=high&adaptive=0&dbg=snap"
ARGS = ['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist','--autoplay-policy=no-user-gesture-required']
SPOOF = """
(() => {
  const wrap = (proto) => { if (!proto || !proto.getParameter) return; const orig = proto.getParameter;
    proto.getParameter = function(p) { if (p === 0x9246) return 'ANGLE (NVIDIA, NVIDIA GeForce RTX 4080 Direct3D11 vs_5_0 ps_5_0, D3D11)'; return orig.call(this, p); }; };
  wrap(window.WebGL2RenderingContext && WebGL2RenderingContext.prototype);
  wrap(window.WebGLRenderingContext && WebGLRenderingContext.prototype);
})();
"""
OUT = "review/visual-round3/shots"
record = {"url": URL, "shots": [], "console": [], "pageerrors": [], "started": datetime.datetime.utcnow().isoformat()+"Z"}

AUDIT_JS = """() => {
  const vis = (e) => { const c=getComputedStyle(e), r=e.getBoundingClientRect(); return c.display!=='none' && c.visibility!=='hidden' && parseFloat(c.opacity)>0.02 && r.width>0 && r.height>0; };
  const info = (sel) => { const e=document.querySelector(sel); if(!e) return null; const c=getComputedStyle(e), r=e.getBoundingClientRect(); return {sel, x:+r.x.toFixed(1), y:+r.y.toFixed(1), w:+r.width.toFixed(1), h:+r.height.toFixed(1), right:+r.right.toFixed(1), bottom:+r.bottom.toFixed(1), fs:c.fontSize, lh:c.lineHeight, display:c.display, visibility:c.visibility, opacity:c.opacity, color:c.color, text:(e.innerText||'').trim().slice(0,90)}; };
  const smallText = [];
  for (const e of document.querySelectorAll('body *')) {
    if (e.children.length>0) continue;
    if (!vis(e)) continue;
    const txt=(e.textContent||'').trim(); if(!txt) continue;
    const fs=parseFloat(getComputedStyle(e).fontSize);
    if (fs < 9.5) { const r=e.getBoundingClientRect(); smallText.push({t:txt.slice(0,40), fs, cls:e.className && e.className.toString().slice(0,40), x:Math.round(r.x), y:Math.round(r.y)}); }
  }
  const tapSmall = [];
  for (const e of document.querySelectorAll('button, a, [role=button]')) {
    if (!vis(e)) continue;
    const r=e.getBoundingClientRect();
    if (r.width < 40 || r.height < 40) tapSmall.push({txt:(e.innerText||e.getAttribute('aria-label')||'').trim().slice(0,32), w:+r.width.toFixed(1), h:+r.height.toFixed(1), cls:(e.className||'').toString().slice(0,30)});
  }
  const clipped = [];
  for (const e of document.querySelectorAll('body *')) {
    if (!vis(e)) continue; if (e.closest('.about-panel')) continue;
    const r=e.getBoundingClientRect(); if (r.width<=0) continue;
    if (r.right > innerWidth + 1.5 || r.left < -1.5) {
      // skip intentionally translated offscreen intro when entered, closed being etc.
      const c=getComputedStyle(e);
      if (e.closest('#intro') && document.body.classList.contains('is-entered')) continue;
      if (e.closest('#about') && !document.querySelector('#about').classList.contains('is-open')) continue;
      clipped.push({tag:e.tagName, id:e.id, cls:(e.className||'').toString().slice(0,36), left:+r.left.toFixed(1), right:+r.right.toFixed(1), w:+r.width.toFixed(1)});
    }
  }
  return {vw:innerWidth, vh:innerHeight, dpr:devicePixelRatio, scrollW:document.documentElement.scrollWidth, scrollH:document.documentElement.scrollHeight,
    cls:document.body.className, smallText, tapSmall: tapSmall.slice(0,30), clipped: clipped.slice(0,25),
    key:['.topbar','.brand','.controls','#hero','.hero-kicker','.hero-title','.hero-quote','.hero-meta','.telemetry','.deck','.timeline','.caption','.intro-top','.intro-center','.intro-title','.intro-sub','.intro-desc','.intro-actions','.btn-primary','.btn-ghost','.intro-note','.intro-foot','.about-panel','.about-top','.about-close','.about-title','.about-lead','.about-stats','.about-foot','#coreMarker'].map(info).filter(Boolean)};
}"""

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
    wait_js(pg, f"window.__AETHERION__ && window.__AETHERION__.frameCount >= {f+n}", timeout=240)

def keep_active(pg):
    pg.evaluate("""() => { const a=window.__AETHERION__; a.idleMs=1e9; clearTimeout(a.idleTimer); document.body.classList.remove('ui-dim'); }""")

def shot(pg, name):
    p = f"{OUT}/{name}.png"
    was_dim = pg.evaluate("document.body.classList.contains('ui-dim')")
    keep_active(pg)
    if was_dim: pg.wait_for_timeout(1000)
    t = time.time()
    pg.screenshot(path=p, timeout=300000)
    rec = pg.evaluate("""() => { const a=window.__AETHERION__; return {act:a.actIndex, actTime:+a.actTime.toFixed(2), frame:a.frameCount, surge:+a.surge.toFixed(3), cls:document.body.className, caption:getComputedStyle(document.querySelector('#caption')).opacity, captionShown:document.querySelector('#caption').classList.contains('is-visible'), captionText:document.querySelector('#captionText').textContent, heroTitle:document.querySelector('#heroTitle').textContent, heroOpacity:getComputedStyle(document.querySelector('#heroTitle')).opacity, uiOpacity:getComputedStyle(document.querySelector('#ui')).opacity}; }""")
    rec.update({"name": name, "file": p, "secs": round(time.time()-t,2), "utc": datetime.datetime.utcnow().isoformat()+"Z"})
    record["shots"].append(rec); print("SHOT", name, rec["secs"], "s act", rec["act"], rec["actTime"], "cls", rec["cls"], "cap", rec["caption"], rec["captionShown"], flush=True)

def clear(pg, at=12.0):
    pg.evaluate("(at) => { const a=window.__AETHERION__; a.actTime=at; a.surge=0; a.flash=0; a.waves=[]; document.body.classList.remove('is-surging'); a.idleMs=1e9; clearTimeout(a.idleTimer); document.body.classList.remove('ui-dim'); }", at)

def open_about(pg):
    pg.locator('#aboutBtn').click(timeout=30000)
    pg.wait_for_selector('#about.is-open', timeout=15000)
    pg.wait_for_timeout(1300)
    frames(pg, 2)

def do_viewport(p, vp, dsf, label, shots_fn):
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True, args=ARGS)
    ctx = b.new_context(viewport={'width':vp[0],'height':vp[1]}, device_scale_factor=dsf, is_mobile=True, has_touch=True)
    ctx.add_init_script(SPOOF)
    pg = ctx.new_page()
    pg.on('console', lambda m: record["console"].append([label, m.type, m.text[:300]]))
    pg.on('pageerror', lambda e: record["pageerrors"].append([label, str(e)[:500]]))
    t0=time.time()
    pg.goto(URL, wait_until='domcontentloaded', timeout=120000)
    pg.wait_for_selector('body.is-ready', state='attached', timeout=240000)
    rt=round(time.time()-t0,2)
    pg.wait_for_timeout(3500)
    frames(pg, 1)
    env = pg.evaluate("""() => { const a=window.__AETHERION__; return {quality:a.quality, softwareGL:a.softwareGL, renderScale:a.renderScale, sceneW:a.sceneW, sceneH:a.sceneH, canvasW:a.canvas.width, canvasH:a.canvas.height, dpr:a.dpr, isTouch:document.body.classList.contains('is-touch'), finePointer:a.finePointer, cls:document.body.className}; }""")
    print("ENV", label, "ready", rt, env, flush=True)
    record.setdefault("envs", {})[label] = {"ready_secs": rt, **env}
    shots_fn(pg, label)
    b.close()

def mobile_shots(pg, label):
    record.setdefault("audit", {})["mobile_intro"] = pg.evaluate(AUDIT_JS)
    shot(pg, "mobile-intro")
    # Skip prologue -> Act III Orbit (real tap)
    pg.locator('#skipBtn').click(timeout=30000)
    wait_js(pg, """(() => { const ui=document.querySelector('#ui'), h=document.querySelector('#heroTitle'); return document.body.classList.contains('is-entered') && parseFloat(getComputedStyle(ui).opacity) > 0.99 && parseFloat(getComputedStyle(h).opacity) > 0.985; })()""", timeout=180)
    clear(pg, 11.8)
    frames(pg, 2); pg.wait_for_timeout(900)
    keep_active(pg)
    record["audit"]["mobile_orbit"] = pg.evaluate(AUDIT_JS)
    shot(pg, "mobile-orbit")
    pg.evaluate("() => { const a=window.__AETHERION__; a.actTime=3.3; a.idleMs=1e9; clearTimeout(a.idleTimer); document.body.classList.remove('ui-dim'); }")
    wait_js(pg, """(() => { const c=document.querySelector('#caption'); return c.classList.contains('is-visible') && parseFloat(getComputedStyle(c).opacity) > 0.95; })()""", timeout=120)
    frames(pg, 1); pg.wait_for_timeout(350)
    record["audit"]["mobile_orbit_caption"] = pg.evaluate(AUDIT_JS)
    shot(pg, "mobile-orbit-caption")
    # Manifesto
    clear(pg, 11.8)
    frames(pg, 1)
    open_about(pg)
    record["audit"]["mobile_manifesto_top"] = pg.evaluate(AUDIT_JS)
    record["manifesto_mobile"] = pg.evaluate("""() => { const p=document.querySelector('.about-panel'), c=document.querySelector('#aboutClose'), r=c.getBoundingClientRect(); return {scrollH:p.scrollHeight, clientH:p.clientHeight, scrollW:p.scrollWidth, clientW:p.clientWidth, closeRect:{x:+r.x.toFixed(1),y:+r.y.toFixed(1),w:+r.width.toFixed(1),h:+r.height.toFixed(1)}, closeVisible:r.bottom>0 && r.top<innerHeight}; }""")
    shot(pg, "mobile-manifesto-top")
    pg.evaluate("() => { const p=document.querySelector('.about-panel'); p.scrollTop = p.scrollHeight; }")
    pg.wait_for_timeout(900); frames(pg, 1)
    record["manifesto_mobile_bottom"] = pg.evaluate("""() => { const p=document.querySelector('.about-panel'), c=document.querySelector('#aboutClose'), r=c.getBoundingClientRect(); const back=document.querySelector('#aboutBackdrop').getBoundingClientRect(); return {scrollTop:p.scrollTop, scrollH:p.scrollHeight, clientH:p.clientHeight, closeRect:{x:+r.x.toFixed(1),y:+r.y.toFixed(1),w:+r.width.toFixed(1),h:+r.height.toFixed(1)}, closeVisible:r.bottom>0 && r.top<innerHeight, backdropW:back.width, panelW:p.getBoundingClientRect().width}; }""")
    record["audit"]["mobile_manifesto_bottom"] = pg.evaluate(AUDIT_JS)
    shot(pg, "mobile-manifesto-bottom")

def landscape_shots(pg, label):
    record.setdefault("audit", {})["landscape_intro"] = pg.evaluate(AUDIT_JS)
    shot(pg, "landscape-intro")
    pg.locator('#skipBtn').click(timeout=30000)
    wait_js(pg, """(() => { const ui=document.querySelector('#ui'), h=document.querySelector('#heroTitle'); return document.body.classList.contains('is-entered') && parseFloat(getComputedStyle(ui).opacity) > 0.99 && parseFloat(getComputedStyle(h).opacity) > 0.985; })()""", timeout=180)
    clear(pg, 11.8)
    frames(pg, 2); pg.wait_for_timeout(900)
    record["audit"]["landscape_orbit"] = pg.evaluate(AUDIT_JS)
    shot(pg, "landscape-orbit")
    pg.evaluate("() => { const a=window.__AETHERION__; a.actTime=3.3; a.idleMs=1e9; clearTimeout(a.idleTimer); document.body.classList.remove('ui-dim'); }")
    wait_js(pg, """(() => { const c=document.querySelector('#caption'); return c.classList.contains('is-visible') && parseFloat(getComputedStyle(c).opacity) > 0.95; })()""", timeout=120)
    frames(pg, 1); pg.wait_for_timeout(350)
    record["audit"]["landscape_orbit_caption"] = pg.evaluate(AUDIT_JS)
    shot(pg, "landscape-orbit-caption")

with sync_playwright() as p:
    do_viewport(p, (390,844), 2, "mobile", mobile_shots)
    do_viewport(p, (844,390), 2, "landscape", landscape_shots)
    record["finished"] = datetime.datetime.utcnow().isoformat()+"Z"
    with open('review/visual-round3/raw/mobile_landscape_capture.json','w') as f:
        json.dump(record, f, indent=2)
    print("DONE", record["finished"], "errors", record["pageerrors"], flush=True)
