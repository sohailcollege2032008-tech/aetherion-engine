#!/usr/bin/env python3
"""Fresh independent full-resolution (high) captures of intro + five acts from LOCAL copy (?dbg=snap)."""
import json, time, functools, http.server, socketserver, threading
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[3]; OUT=Path(__file__).resolve().parents[1]; SH=OUT/"shots"; EV=OUT/"evidence"
ARGS=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist','--autoplay-policy=no-user-gesture-required']
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a): pass
handler=functools.partial(Q, directory=str(ROOT))
class S(socketserver.ThreadingTCPServer): allow_reuse_address=True; daemon_threads=True
srv=S(("127.0.0.1",0), handler); threading.Thread(target=srv.serve_forever, daemon=True).start(); base=f"http://127.0.0.1:{srv.server_address[1]}"
res={"shots":{}}
def wait_frames(pg, n=2, timeout=40):
    t0=time.time(); start=pg.evaluate("() => ({f:window.__AETHERION__.frameCount,t:performance.now()})")
    while time.time()-t0<timeout:
        s=pg.evaluate("() => ({f:window.__AETHERION__.frameCount,t:performance.now(),ready:window.__AETHERION__.ready})")
        if s["ready"] and s["f"]>=start["f"]+n: return s
        time.sleep(.4)
    return s
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True, args=ARGS)
    pg=b.new_page(viewport={'width':1440,'height':900})
    cons=[]; errs=[]; pg.on("console", lambda m: cons.append({"type":m.type,"text":m.text[:200]})); pg.on("pageerror", lambda e: errs.append(str(e)[:300]))
    pg.goto(base+"/?quality=high&adaptive=0&dbg=snap", wait_until="domcontentloaded", timeout=90000)
    t0=time.time(); s=None
    while time.time()-t0<90:
        s=pg.evaluate("() => { const a=window.__AETHERION__; return a ? {ready:a.ready,f:a.frameCount,q:a.quality,sw:a.softwareGL,rs:a.renderScale,scene:[a.sceneW,a.sceneH]} : null }")
        if s and s.get("ready"): break
        time.sleep(.5)
    res["boot_s"]=round(time.time()-t0,2); res["state"]=s
    time.sleep(1.0)
    pg.screenshot(path=str(SH/"art-high-intro.png")); res["shots"]["intro"]={"path":"shots/art-high-intro.png"}
    # enter with Enter button click
    pg.click('#enterBtn'); time.sleep(.5)
    # wait UI visible + frames; capture Genesis
    def cap(idx,name,key):
        if key:
            pg.evaluate("() => document.activeElement && document.activeElement.blur && document.activeElement.blur()")
            pg.keyboard.press(key)
        st=wait_frames(pg, 2, 45)
        # extra settle for css / transition
        time.sleep(.6)
        pg.screenshot(path=str(SH/f"art-high-{name}.png"))
        info=pg.evaluate("() => { const a=window.__AETHERION__; const cs=getComputedStyle(document.getElementById('ui')); const hs=getComputedStyle(document.getElementById('heroTitle')); return {act:a.actIndex, title:document.getElementById('heroTitle').textContent, frames:a.frameCount, ui:[cs.visibility,+cs.opacity], heroOp:+hs.opacity, heroTransform:hs.transform, moodCoreB:a.moodCur.coreB.map(x=>+x.toFixed(2)), moodKeys:a.moodCur.coreFracture}; }")
        res["shots"][name]={"path":f"shots/art-high-{name}.png","info":info}
        print(name, info, flush=True)
    cap(0,"01-genesis",None)
    cap(1,"02-awakening","2")
    cap(2,"03-orbit","3")
    cap(3,"04-rift","4")
    cap(4,"05-eternity","5")
    f0=pg.evaluate("() => ({f:window.__AETHERION__.frameCount,t:performance.now()})"); time.sleep(5); f1=pg.evaluate("() => ({f:window.__AETHERION__.frameCount,t:performance.now()})")
    res["post_fps"]=round((f1['f']-f0['f'])/((f1['t']-f0['t'])/1000),2)
    res["console"]=cons; res["page_errors"]=errs
    b.close()
srv.shutdown()
(EV/"art_capture.json").write_text(json.dumps(res, indent=2, ensure_ascii=False))
print("done", {k:res[k] for k in ("boot_s","state","post_fps")}, "errs", errs[:2], "cons", [c for c in cons if c["type"]=="error"][:2])
