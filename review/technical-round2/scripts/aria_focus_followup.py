#!/usr/bin/env python3
"""Follow-up: verify ARIA dialog names via roles + corrected HUD tab order."""
import json, time, functools, http.server, socketserver, threading
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[3]; OUT=Path(__file__).resolve().parents[1]; EV=OUT/"evidence"
ARGS=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist','--autoplay-policy=no-user-gesture-required']
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a): pass
handler=functools.partial(Q, directory=str(ROOT))
class S(socketserver.ThreadingTCPServer): allow_reuse_address=True; daemon_threads=True
srv=S(("127.0.0.1",0), handler); threading.Thread(target=srv.serve_forever, daemon=True).start(); base=f"http://127.0.0.1:{srv.server_address[1]}"
out={}
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True, args=ARGS)
    pg=b.new_page(viewport={'width':1280,'height':720})
    pg.goto(base+"/?quality=low&adaptive=0", wait_until="domcontentloaded", timeout=90000)
    t0=time.time()
    while time.time()-t0<60:
        if pg.evaluate("() => window.__AETHERION__ && window.__AETHERION__.ready"): break
        time.sleep(.4)
    out['intro_dialog_name_aetherion_count']=pg.get_by_role("dialog", name="ÆTHERION").count()
    out['intro_heading_name']=pg.get_by_role("heading", name="ÆTHERION", level=1).count()
    out['intro_snapshot']=pg.locator('#intro').aria_snapshot()[:600] if hasattr(pg.locator('#intro'),'aria_snapshot') else None
    # enter
    pg.click('#enterBtn'); time.sleep(1.5)
    t0=time.time()
    while time.time()-t0<20:
        if pg.evaluate("() => parseFloat(getComputedStyle(document.getElementById('ui')).opacity)>0.95"): break
        time.sleep(.4)
    pg.evaluate("() => document.activeElement && document.activeElement.blur && document.activeElement.blur()")
    pg.keyboard.press("Tab"); time.sleep(.25)  # warm-up from document to sequential focus start
    seq=[]
    for i in range(5):
        pg.keyboard.press("Tab"); time.sleep(.2)
        seq.append(pg.evaluate("() => { const e=document.activeElement, s=getComputedStyle(e); return {id:e.id||e.className||e.tagName, fv:e.matches(':focus-visible'), outline:s.outlineStyle+' '+s.outlineWidth+' '+s.outlineColor}; }"))
    out['hud_tab_sequence_after_warmup']=seq
    # invisible tab stop check: total Tab cycle from brandLink for 12 presses to see if any hidden element focused
    cyc=[]
    for i in range(12):
        pg.keyboard.press("Tab"); time.sleep(.15)
        cyc.append(pg.evaluate("() => { const e=document.activeElement; const s=getComputedStyle(e); return {id:e.id||e.className||e.tagName, vis:s.visibility, inInert:!!e.closest('[inert]'), inAriaHidden:!!e.closest('[aria-hidden=\"true\"]')}; }"))
    out['tab_cycle_12']=cyc
    # about dialog name
    pg.click('#aboutBtn'); time.sleep(1.2)
    out['about_dialog_name_count']=pg.get_by_role("dialog", name="Nothing here was downloaded.").count()
    if hasattr(pg.locator('#about'),'aria_snapshot'): out['about_snapshot']=pg.locator('#about').aria_snapshot()[:500]
    b.close()
srv.shutdown()
print(json.dumps(out, indent=1, ensure_ascii=False))
(EV/"aria_focus_followup.json").write_text(json.dumps(out, indent=2, ensure_ascii=False))
