#!/usr/bin/env python3
"""Clock/caption sync at software frame rates, live default soft tier, and real auto-tour advance."""
import json, time, traceback
from pathlib import Path
from playwright.sync_api import sync_playwright
OUT = Path(__file__).resolve().parents[1]; EV = OUT / "evidence"; SH = OUT / "shots"
ARGS = ['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist','--autoplay-policy=no-user-gesture-required']

STATE = r"""() => {
  const a = window.__AETHERION__; if (!a) return {missing:true};
  const now = performance.now();
  const enterT = window.__enterT || null;
  const lv = a.audio ? a.audio.getLevels() : {};
  return {now:+now.toFixed(1), wallSinceEnter: enterT ? +((now-enterT)/1000).toFixed(2) : null,
    frames:a.frameCount, actIndex:a.actIndex, actTime:+a.actTime.toFixed(3), autoTour:a.autoTour, attract:a.attract,
    quality:a.quality, softwareGL:a.softwareGL, renderScale:+a.renderScale.toFixed(3), sceneW:a.sceneW, sceneH:a.sceneH, canvasW:a.canvas.width, canvasH:a.canvas.height,
    bodyClass:document.body.className, captionVisible:a.captionVisible, captionText:document.getElementById('captionText').textContent, captionLabel:document.getElementById('captionLabel').textContent,
    heroTitle:document.getElementById('heroTitle').textContent, heroQuote:document.getElementById('heroQuote').textContent,
    ctxState: a.audio && a.audio._ctx ? a.audio._ctx.state : null, ctxTime: a.audio && a.audio._ctx ? +a.audio._ctx.currentTime.toFixed(3) : null,
    sessStart: a.audio && a.audio._session ? +a.audio._session.startedAt.toFixed(3) : null, audioAct: a.audio ? a.audio.act : null,
    level:+(lv.level||0).toFixed(3), bass:+(lv.bass||0).toFixed(3), phase:document.getElementById('phaseValue').textContent,
    autoPressed:document.getElementById('autoBtn').getAttribute('aria-pressed'), autoState:document.querySelector('#autoBtn .auto-state').textContent,
    targetY:+a.cam.targetY.toFixed(4), camYaw:+a.cam.yaw.toFixed(5), camPitch:+a.cam.pitch.toFixed(5), camDist:+a.cam.dist.toFixed(4)};
}"""

def wait_ready(pg, timeout=70):
    t0=time.time()
    while time.time()-t0<timeout:
        r=pg.evaluate("() => { const a=window.__AETHERION__; return a ? {ready:a.ready, frames:a.frameCount} : null }")
        if r and r.get('ready'): return True, round(time.time()-t0,2)
        time.sleep(.4)
    return False, timeout

def sample_clock(pg, seconds=11, interval=0.65):
    t0=time.time(); rows=[]
    while time.time()-t0 < seconds:
        s=pg.evaluate(STATE)
        if s.get("wallSinceEnter") is not None:
            s["clock_err_s"]=round(s["actTime"]-s["wallSinceEnter"],2)
            if s.get("ctxTime") is not None and s.get("sessStart") is not None:
                s["audio_err_s"]=round(s["actTime"]-(s["ctxTime"]-s["sessStart"]),2)
        rows.append(s); time.sleep(interval)
    return rows

def run_live(p, label, url):
    out={"label":label, "url":url, "samples":[]}
    browser=p.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True, args=ARGS)
    ctx=browser.new_context(viewport={"width":1440,"height":900}); pg=ctx.new_page()
    cons=[]; errs=[]; reqs=[]
    pg.on("console", lambda m: cons.append({"type":m.type,"text":m.text[:300]}))
    pg.on("pageerror", lambda e: errs.append(str(e)[:500]))
    pg.on("request", lambda r: reqs.append(r.url))
    pg.goto(url, wait_until="domcontentloaded", timeout=90000)
    ok, bt = wait_ready(pg); out["boot_s"]=bt; out["ready"]=ok
    f0=pg.evaluate("() => ({f:window.__AETHERION__.frameCount,t:performance.now()})"); time.sleep(4); f1=pg.evaluate("() => ({f:window.__AETHERION__.frameCount,t:performance.now()})")
    out["intro_fps"]=round((f1['f']-f0['f'])/((f1['t']-f0['t'])/1000),2)
    out["intro_state"]=pg.evaluate(STATE)
    pg.screenshot(path=str(SH / f"{label}-intro.png"))
    # install enter timestamp listener and click Enter
    pg.evaluate("""() => { const b=document.getElementById('enterBtn'); b.addEventListener('click', () => { window.__enterT = performance.now(); }, {capture:true, once:true}); }""")
    pg.click("#enterBtn")
    time.sleep(0.3)
    rows=sample_clock(pg, 11.5 if "default" in label else 9.5, 0.65)
    out["samples"]=rows
    out["post_state"]=pg.evaluate(STATE)
    out["post_enter_fps"]=None
    # sample a final 4s for fps
    a=pg.evaluate("() => ({f:window.__AETHERION__.frameCount,t:performance.now()})"); time.sleep(4); b=pg.evaluate("() => ({f:window.__AETHERION__.frameCount,t:performance.now()})")
    out["post_enter_fps"]=round((b['f']-a['f'])/((b['t']-a['t'])/1000),2)
    out["final_state"]=pg.evaluate(STATE)
    out["console_errors"]=[c for c in cons if c["type"]=="error"]; out["page_errors"]=errs; out["requests"]=reqs
    pg.screenshot(path=str(SH / f"{label}-entered.png"))
    ctx.close(); browser.close(); return out

def run_autotour(p, url):
    out={"url":url, "samples":[]}
    browser=p.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True, args=ARGS)
    ctx=browser.new_context(viewport={"width":1280,"height":720}); pg=ctx.new_page()
    cons=[]; errs=[]
    pg.on("console", lambda m: cons.append({"type":m.type,"text":m.text[:300]}))
    pg.on("pageerror", lambda e: errs.append(str(e)[:500]))
    pg.goto(url, wait_until="domcontentloaded", timeout=90000)
    ok, bt = wait_ready(pg); out["boot_s"]=bt
    pg.evaluate("""() => { const b=document.getElementById('enterBtn'); b.addEventListener('click', () => { window.__enterT = performance.now(); }, {capture:true, once:true}); }""")
    pg.click("#enterBtn")
    t0=time.time(); rows=[]; advanced=None
    while time.time()-t0 < 30:
        s=pg.evaluate(STATE); rows.append(s)
        if s.get("actIndex")==1 and s.get("actTime",0) < 4:
            advanced=s; break
        time.sleep(0.7)
    out["samples"]=rows; out["advanced_to_awakening"]=advanced
    out["advanced_wall_s"]=round(time.time()-t0,2)
    if advanced:
        # wait for Awakening caption (real time)
        t1=time.time(); cap=None; caprows=[]
        while time.time()-t1 < 12:
            s=pg.evaluate(STATE); caprows.append(s)
            if s.get("captionVisible") and "We gave it a heart of fire." in (s.get("captionText") or ""):
                cap=s; break
            time.sleep(.6)
        out["awakening_caption"]=cap; out["awakening_caption_wall_since_advance"]=round(time.time()-t1,2)
        pg.screenshot(path=str(SH / "autotour-awakening-caption.png"))
        # auto tour pauses act clock while Manifesto is open (code check + measurement)
        pg.keyboard.press("i"); time.sleep(2.5); s_open=pg.evaluate(STATE); time.sleep(2.0); s_open2=pg.evaluate(STATE)
        out["manifesto_pause"]={"open":s_open.get("aboutOpen"), "actTime_a":s_open.get("actTime"), "actTime_b":s_open2.get("actTime"), "frames_a":s_open.get("frames"), "frames_b":s_open2.get("frames")}
        pg.keyboard.press("Escape"); time.sleep(.8)
    out["console_errors"]=[c for c in cons if c["type"]=="error"]; out["page_errors"]=errs
    ctx.close(); browser.close(); return out

def run_reduced(p, url):
    out={"url":url}
    browser=p.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True, args=ARGS)
    ctx=browser.new_context(viewport={"width":1280,"height":720}, reduced_motion="reduce"); pg=ctx.new_page()
    pg.goto(url, wait_until="domcontentloaded", timeout=90000)
    ok, bt=wait_ready(pg); out["boot_s"]=bt
    out["pre_state"]=pg.evaluate(STATE)
    out["css_anim"]=pg.evaluate("""() => { const e=document.querySelector('.btn-primary'); const before=getComputedStyle(e,'::before'); const intro=getComputedStyle(document.querySelector('.intro-top')); return {pseudoDisplay:before.display, introTopAnim:getComputedStyle(document.querySelector('.intro-sigil')).animationDuration, sigilAnim:getComputedStyle(document.querySelector('.intro-title')).animationDuration, transition:getComputedStyle(document.getElementById('ui')).transitionDuration}; }""")
    pg.screenshot(path=str(SH / "reduced-intro.png"))
    pg.click("#enterBtn"); time.sleep(.8)
    # sample camera/motion over ~7s real time
    rows=[]
    for i in range(9):
        rows.append(pg.evaluate(STATE)); time.sleep(.8)
    out["samples"]=rows
    # manual act 5 to test no auto-advance? just inspect autoTour false and targetY variation
    ty=[r.get("targetY") for r in rows if r.get("targetY") is not None]
    out["targetY_range"]=round(max(ty)-min(ty),4) if ty else None
    out["autoTour_after"]=pg.evaluate("() => window.__AETHERION__.autoTour")
    ctx.close(); browser.close(); return out

def run_tour0(p, url):
    out={"url":url}
    browser=p.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True, args=ARGS)
    ctx=browser.new_context(viewport={"width":1280,"height":720}); pg=ctx.new_page()
    pg.goto(url, wait_until="domcontentloaded", timeout=90000)
    ok, bt=wait_ready(pg)
    pg.click("#skipBtn"); time.sleep(1.2)
    out["state"]=pg.evaluate(STATE); out["boot_s"]=bt
    ctx.close(); browser.close(); return out

if __name__=="__main__":
    res={}
    try:
        with sync_playwright() as p:
            res["live_default"]=run_live(p, "live-default", "https://aetherion.sohail-remote.top/")
            (EV/"clock_live_default.json").write_text(json.dumps(res["live_default"], indent=2, ensure_ascii=False))
            print("live_default done", {k:res["live_default"].get(k) for k in ("boot_s","intro_fps","post_enter_fps")}, flush=True)
            res["live_low"]=run_live(p, "live-low", "https://aetherion.sohail-remote.top/?quality=low&adaptive=0")
            (EV/"clock_live_low.json").write_text(json.dumps(res["live_low"], indent=2, ensure_ascii=False))
            print("live_low done", {k:res["live_low"].get(k) for k in ("boot_s","intro_fps","post_enter_fps")}, flush=True)
            res["autotour"]=run_autotour(p, "https://aetherion.sohail-remote.top/?quality=low&adaptive=0")
            (EV/"autotour_live.json").write_text(json.dumps(res["autotour"], indent=2, ensure_ascii=False))
            print("autotour done advanced_wall", res["autotour"].get("advanced_wall_s"), flush=True)
            res["reduced"]=run_reduced(p, "https://aetherion.sohail-remote.top/?quality=low&adaptive=0")
            (EV/"reduced_live.json").write_text(json.dumps(res["reduced"], indent=2, ensure_ascii=False))
            print("reduced done", res["reduced"].get("autoTour_after"), res["reduced"].get("targetY_range"), flush=True)
            res["tour0"]=run_tour0(p, "https://aetherion.sohail-remote.top/?quality=low&adaptive=0&tour=0")
            (EV/"tour0_live.json").write_text(json.dumps(res["tour0"], indent=2, ensure_ascii=False))
            print("tour0 done", flush=True)
    except Exception:
        traceback.print_exc()
