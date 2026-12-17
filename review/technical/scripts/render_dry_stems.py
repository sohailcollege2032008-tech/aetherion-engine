import base64, functools, http.server, json, os, socketserver, threading, time
from playwright.sync_api import sync_playwright
ROOT='/home/ubuntu/.t3/scratch/2026-12-16-goal-3d-s-tier-5-b8da3eac'
DATA=os.path.join(ROOT,'review/technical/data')
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a): pass
socketserver.TCPServer.allow_reuse_address=True
srv=socketserver.ThreadingTCPServer(('127.0.0.1',0), functools.partial(Q,directory=ROOT)); port=srv.server_address[1]
threading.Thread(target=srv.serve_forever,daemon=True).start()
ARGS=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist','--autoplay-policy=no-user-gesture-required','--disable-dev-shm-usage']
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path='/usr/bin/google-chrome',headless=True,args=ARGS)
    ctx=b.new_context(viewport={'width':1200,'height':800},bypass_csp=True); pg=ctx.new_page()
    pg.goto(f'http://127.0.0.1:{port}/verify/audio-offline.html',wait_until='load',timeout=120000)
    pg.wait_for_function('window.verify && window.verify.ready === true',timeout=60000)
    vl=pg.evaluate('window.verify.voiceLines')
    out={}
    for i in [0,1,3,4]:
        secs=round(float(vl[i]['duration'])+1.6,3)
        t0=time.time(); b64=pg.evaluate('(o)=>window.verify.renderBase64(o)',{'act':i,'seconds':secs,'includeVoice':True,'voiceOnly':True,'voiceDry':True})
        p=os.path.join(DATA,f'dry_act{i}.wav'); open(p,'wb').write(base64.b64decode(b64)); out[str(i)]={'path':p,'seconds':secs,'render_s':round(time.time()-t0,1)}
        print(i,secs,out[str(i)]['render_s'],flush=True)
    json.dump(out,open(os.path.join(DATA,'dry_stems.json'),'w'),indent=2)
    ctx.close(); b.close()
srv.shutdown(); srv.server_close()
