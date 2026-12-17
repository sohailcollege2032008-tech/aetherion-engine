import json, time, functools, http.server, socketserver, threading
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[3]; EV=Path(__file__).resolve().parents[1]/"evidence"
ARGS=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist','--autoplay-policy=no-user-gesture-required']
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a): pass
handler=functools.partial(Q, directory=str(ROOT))
class S(socketserver.ThreadingTCPServer): allow_reuse_address=True; daemon_threads=True
srv=S(("127.0.0.1",0), handler); threading.Thread(target=srv.serve_forever, daemon=True).start(); base=f"http://127.0.0.1:{srv.server_address[1]}"
JS="""() => { const a=window.__AETHERION__; const d=document.documentElement; return {inner:[innerWidth,innerHeight], css:[a.cssW,a.cssH], canvas:[a.canvas.width,a.canvas.height], scene:[a.sceneW,a.sceneH], fpsScale:+a.renderScale.toFixed(3), cam:{dist:+a.cam.dist.toFixed(2),targetX:+a.cam.targetX.toFixed(2),targetY:+a.cam.targetY.toFixed(2),fov:+a.cam.fov.toFixed(2),yaw:+a.cam.yaw.toFixed(3)}, overflow:[d.scrollWidth,d.scrollHeight], frames:a.frameCount}; }"""
out=[]
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True, args=ARGS); pg=b.new_page(viewport={'width':1280,'height':720})
    errs=[]; pg.on("pageerror", lambda e: errs.append(str(e)[:300]))
    pg.goto(base+"/?quality=low&adaptive=0", wait_until="domcontentloaded", timeout=90000)
    t0=time.time()
    while time.time()-t0<60:
        if pg.evaluate("() => window.__AETHERION__ && window.__AETHERION__.ready"): break
        time.sleep(.4)
    pg.click('#skipBtn'); time.sleep(2.5)
    for vp in [(1280,720),(390,844),(844,390),(1280,720)]:
        pg.set_viewport_size({'width':vp[0],'height':vp[1]}); time.sleep(2.0)
        s=pg.evaluate(JS); s['requested']=vp; out.append(s); print(vp, s, flush=True)
    b.close()
srv.shutdown()
(EV/"resize_probe.json").write_text(json.dumps({"states":out,"page_errors":errs}, indent=2))
