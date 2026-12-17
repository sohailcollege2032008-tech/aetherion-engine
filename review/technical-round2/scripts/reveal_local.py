#!/usr/bin/env python3
"""Local timing probe for CSS transitions / reveal pill / fps at low & default tiers."""
import json, threading, time, functools, http.server, socketserver, sys
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT = Path(__file__).resolve().parents[3]
ARGS=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist','--autoplay-policy=no-user-gesture-required']

class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass

def serve():
    handler = functools.partial(Q, directory=str(ROOT))
    class S(socketserver.ThreadingTCPServer):
        allow_reuse_address = True; daemon_threads = True
    srv = S(("127.0.0.1", 0), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http://127.0.0.1:{srv.server_address[1]}"

def wait_ready(pg, timeout=60):
    t0=time.time()
    while time.time()-t0<timeout:
        r=pg.evaluate("() => { const a=window.__AETHERION__; return a ? {ready:a.ready, f:a.frameCount} : null }")
        if r and r['ready']: return True, round(time.time()-t0,2), r
        time.sleep(.5)
    return False, timeout, None

def run(p, base, vp, label):
    browser = p.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True, args=ARGS)
    ctx = browser.new_context(viewport=vp)
    pg = ctx.new_page()
    out={"label":label,"vp":vp}
    pg.goto(base+"/?quality=low&adaptive=0", wait_until="domcontentloaded", timeout=90000)
    ok, bt, r = wait_ready(pg); out["boot_s"]=bt
    fps0=pg.evaluate("() => ({f:window.__AETHERION__.frameCount, t:performance.now()})"); time.sleep(3); fps1=pg.evaluate("() => ({f:window.__AETHERION__.frameCount, t:performance.now()})")
    out["intro_fps"]=round((fps1['f']-fps0['f'])/((fps1['t']-fps0['t'])/1000),2)
    pg.click('#enterBtn')
    t0=time.time(); samples=[]
    js="""() => { const a=window.__AETHERION__, u=getComputedStyle(document.getElementById('ui')), r=getComputedStyle(document.getElementById('uiReveal')); return {el:+((performance.now())/1000).toFixed(2), frames:a.frameCount, act:a.actIndex, uiHidden:a.uiHidden, ui:[u.visibility,+u.opacity], reveal:[r.visibility,+r.opacity], active:document.activeElement.id||document.activeElement.tagName}; }"""
    for i in range(16):
        time.sleep(.5); s=pg.evaluate(js); s["wall"]=round(time.time()-t0,2); samples.append(s)
    out["after_enter"]=samples
    # fps at act0
    fa=pg.evaluate("() => ({f:window.__AETHERION__.frameCount, t:performance.now()})"); time.sleep(3); fb=pg.evaluate("() => ({f:window.__AETHERION__.frameCount, t:performance.now()})")
    out["act0_fps"]=round((fb['f']-fa['f'])/((fb['t']-fa['t'])/1000),2)
    # switch to act 2 and measure fps
    pg.evaluate("() => window.__AETHERION__.userSetAct(2)"); time.sleep(2)
    fa=pg.evaluate("() => ({f:window.__AETHERION__.frameCount, t:performance.now()})"); time.sleep(3); fb=pg.evaluate("() => ({f:window.__AETHERION__.frameCount, t:performance.now()})")
    out["act2_fps"]=round((fb['f']-fa['f'])/((fb['t']-fa['t'])/1000),2)
    # hide and time until reveal computed opacity >= .95
    pg.evaluate("() => document.activeElement && document.activeElement.blur()")
    t0=time.time(); pg.keyboard.press('h'); hide_samples=[]; revealed_at=None
    for i in range(30):
        time.sleep(.25); s=pg.evaluate(js); s["wall"]=round(time.time()-t0,2); hide_samples.append(s)
        if revealed_at is None and s["uiHidden"] and s["reveal"][0]=="visible" and s["reveal"][1] >= .95: revealed_at=s["wall"]; break
    out["hide_until_pill_visible_s"]=revealed_at; out["hide_samples"]=hide_samples
    # click reveal, time until ui visible & opacity >= .95
    try:
        pg.click('#uiReveal', timeout=15000)
        t0=time.time(); back_at=None; back_samples=[]
        for i in range(40):
            time.sleep(.25); s=pg.evaluate(js); s["wall"]=round(time.time()-t0,2); back_samples.append(s)
            if (not s["uiHidden"]) and s["ui"][0]=="visible" and s["ui"][1] >= .95: back_at=s["wall"]; break
        out["reveal_click_until_ui_visible_s"]=back_at; out["back_samples"]=back_samples
    except Exception as e:
        out["reveal_click_error"]=repr(e)
    ctx.close(); browser.close(); return out

if __name__=="__main__":
    srv, base = serve()
    with sync_playwright() as p:
        out=run(p, base, {"width":1280,"height":720}, "local-1280x720-low")
    srv.shutdown()
    print(json.dumps(out, indent=1)[:5000])
    (Path(__file__).resolve().parents[1]/"evidence"/"reveal_local.json").write_text(json.dumps(out, indent=2))
