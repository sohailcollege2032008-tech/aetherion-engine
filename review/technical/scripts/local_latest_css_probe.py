import functools,http.server,json,os,socketserver,threading,time
from playwright.sync_api import sync_playwright
ROOT='/home/ubuntu/.t3/scratch/2026-12-16-goal-3d-s-tier-5-b8da3eac'; SH=os.path.join(ROOT,'review/technical/screenshots'); DA=os.path.join(ROOT,'review/technical/data')
class Q(http.server.SimpleHTTPRequestHandler):
 def log_message(self,*a): pass
socketserver.TCPServer.allow_reuse_address=True; srv=socketserver.ThreadingTCPServer(('127.0.0.1',0),functools.partial(Q,directory=ROOT)); port=srv.server_address[1]; threading.Thread(target=srv.serve_forever,daemon=True).start()
ARGS=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist','--autoplay-policy=no-user-gesture-required','--disable-dev-shm-usage']
out={}
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path='/usr/bin/google-chrome',headless=True,args=ARGS)
 # desktop
 ctx=b.new_context(viewport={'width':1280,'height':720},device_scale_factor=1,bypass_csp=True); pg=ctx.new_page(); con=[]; pg.on('console',lambda m: con.append({'type':m.type,'text':m.text}) if m.type=='error' else None)
 pg.goto(f'http://127.0.0.1:{port}/index.html?quality=low&adaptive=0',wait_until='domcontentloaded',timeout=120000); pg.wait_for_function("document.body.classList.contains('is-ready')",timeout=180000); pg.wait_for_timeout(2000)
 d0=pg.evaluate("(() => { const q=s=>{const r=document.querySelector(s).getBoundingClientRect();return [Math.round(r.left),Math.round(r.top),Math.round(r.right),Math.round(r.bottom)]}; return {vw:innerWidth,vh:innerHeight,scrollW:document.documentElement.scrollWidth,enter:q('#enterBtn'),skip:q('#skipBtn'),title:q('.intro-title'),foot:q('.intro-foot'),quoteFont:getComputedStyle(document.querySelector('.intro-desc')).fontSize}; })()")
 pg.screenshot(path=os.path.join(SH,'local-desktop-intro-latestcss.png'))
 pg.click('#enterBtn'); pg.wait_for_function("document.body.classList.contains('is-entered') && window.__AETHERION__.audioStarted",timeout=20000); pg.wait_for_function("parseFloat(getComputedStyle(document.getElementById('ui')).opacity)>0.98",timeout=40000)
 pg.keyboard.press('3'); pg.wait_for_function('window.__AETHERION__.actIndex===2',timeout=10000); pg.evaluate('window.__AETHERION__.actTime=2.45'); pg.wait_for_timeout(1600)
 lvl=pg.evaluate("(() => {const l=window.__AETHERION__.audio.getLevels(); return {level:l.level,bass:l.bass,bins:Math.max(...l.bins),ctx:window.__AETHERION__.audio._ctx?.state};})()")
 pg.screenshot(path=os.path.join(SH,'local-desktop-orbit-latestcss.png'))
 out['desktop']={'intro':d0,'audio':lvl,'console_errors':con}; ctx.close()
 # mobile
 ctx=b.new_context(viewport={'width':390,'height':844},device_scale_factor=2,has_touch=True,is_mobile=True,bypass_csp=True); pg=ctx.new_page()
 pg.goto(f'http://127.0.0.1:{port}/index.html?quality=low&adaptive=0',wait_until='domcontentloaded',timeout=120000); pg.wait_for_function("document.body.classList.contains('is-ready')",timeout=180000); pg.wait_for_timeout(2200)
 m0=pg.evaluate("(() => { const q=s=>{const e=document.querySelector(s),r=e.getBoundingClientRect(),c=getComputedStyle(e);return {rect:[Math.round(r.left),Math.round(r.top),Math.round(r.right),Math.round(r.bottom)],font:c.fontSize,disp:c.display}}; return {vw:innerWidth,vh:innerHeight,scrollW:document.documentElement.scrollWidth,scrollH:document.documentElement.scrollHeight,enter:q('#enterBtn'),skip:q('#skipBtn'),title:q('.intro-title'),desc:q('.intro-desc'),note:q('.intro-note'),foot:q('.intro-foot'),specSpan:q('.spec span'),specB:q('.spec b'),eyebrow:q('.intro-top .eyebrow')}; })()")
 pg.screenshot(path=os.path.join(SH,'local-mobile-intro-latestcss.png'))
 pg.tap('#skipBtn'); pg.wait_for_function("document.body.classList.contains('is-entered') && window.__AETHERION__.actIndex===2",timeout=30000); pg.wait_for_function("parseFloat(getComputedStyle(document.getElementById('ui')).opacity)>0.98",timeout=40000); pg.wait_for_timeout(500)
 m1=pg.evaluate("(() => { const q=s=>{const e=document.querySelector(s),r=e.getBoundingClientRect(),c=getComputedStyle(e);return {rect:[Math.round(r.left),Math.round(r.top),Math.round(r.right),Math.round(r.bottom)],font:c.fontSize,disp:c.display}}; return {scrollW:document.documentElement.scrollWidth,sound:q('#soundBtn'),about:q('#aboutBtn'),auto:q('#autoBtn'),title:q('.hero-title'),quote:q('.hero-quote'),meta:q('.hero-meta'),timeline:q('.timeline')}; })()")
 pg.screenshot(path=os.path.join(SH,'local-mobile-orbit-latestcss.png'))
 out['mobile']={'intro':m0,'hud':m1}; ctx.close()
 # landscape
 ctx=b.new_context(viewport={'width':844,'height':390},device_scale_factor=2,has_touch=True,is_mobile=True,bypass_csp=True); pg=ctx.new_page()
 pg.goto(f'http://127.0.0.1:{port}/index.html?quality=low&adaptive=0',wait_until='domcontentloaded',timeout=120000); pg.wait_for_function("document.body.classList.contains('is-ready')",timeout=180000); pg.wait_for_timeout(2200)
 l0=pg.evaluate("(() => { const q=s=>{const e=document.querySelector(s),r=e.getBoundingClientRect(),c=getComputedStyle(e);return {rect:[Math.round(r.left),Math.round(r.top),Math.round(r.right),Math.round(r.bottom)],disp:c.display}}; return {vw:innerWidth,vh:innerHeight,scrollW:document.documentElement.scrollWidth,enter:q('#enterBtn'),skip:q('#skipBtn'),title:q('.intro-title'),sub:q('.intro-sub')}; })()")
 pg.screenshot(path=os.path.join(SH,'local-landscape-intro-latestcss.png'))
 out['landscape']={'intro':l0}; ctx.close(); b.close()
srv.shutdown(); srv.server_close()
print(json.dumps(out,indent=2,ensure_ascii=False)); json.dump(out,open(os.path.join(DA,'local_latest_css_probe.json'),'w'),indent=2,ensure_ascii=False)
