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
out={}
with sync_playwright() as p:
    for key,btn,want in [("Space","#skipBtn",2),("Enter","#skipBtn",2),("Space","#enterBtn",0),("Enter","#enterBtn",0)]:
        b=p.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True, args=ARGS); pg=b.new_page(viewport={'width':1280,'height':720})
        errs=[]; pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
        pg.goto(base+"/?quality=low&adaptive=0", wait_until="domcontentloaded", timeout=90000)
        t0=time.time()
        while time.time()-t0<60:
            if pg.evaluate("() => window.__AETHERION__ && window.__AETHERION__.ready"): break
            time.sleep(.4)
        pg.focus(btn); time.sleep(.15)
        active=pg.evaluate("() => document.activeElement.id")
        pg.keyboard.press(key); time.sleep(1.2)
        s=pg.evaluate("() => { const a=window.__AETHERION__; return {attract:a.attract, actIndex:a.actIndex, title:document.getElementById('heroTitle').textContent, audioStarted:a.audioStarted, active:document.activeElement.id||document.activeElement.tagName, introInert:a.dom.intro.inert, uiInert:a.dom.ui.inert}; }")
        out[f"{btn}:{key}"]={"focus_before":active, **s, "passed": (not s['attract']) and s['actIndex']==want, "errs":errs}
        print(btn, key, out[f"{btn}:{key}"], flush=True)
        b.close()
srv.shutdown()
(EV/"skip_space_probe.json").write_text(json.dumps(out, indent=2))
