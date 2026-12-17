import time, json
from playwright.sync_api import sync_playwright
ARGS=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist','--autoplay-policy=no-user-gesture-required']
with sync_playwright() as p:
 b=p.chromium.launch(executable_path='/usr/bin/google-chrome',headless=True,args=ARGS)
 pg=b.new_page(viewport={'width':1440,'height':900})
 pg.goto('https://aetherion.soil-remote.top/?quality=low&adaptive=0' if False else 'https://aetherion.sohail-remote.top/?quality=low&adaptive=0', wait_until='domcontentloaded', timeout=90000)
 for _ in range(120):
  if pg.evaluate("() => window.__AETHERION__ && window.__AETHERION__.ready"): break
  time.sleep(.5)
 pg.click('#enterBtn'); time.sleep(1.5)
 js="""() => { const a=window.__AETHERION__, r=document.getElementById('uiReveal'), cs=getComputedStyle(r), u=getComputedStyle(document.getElementById('ui')); return {uiHidden:a.uiHidden, body:document.body.className, reveal:{vis:cs.visibility,op:cs.opacity,pe:cs.pointerEvents,rect:[r.getBoundingClientRect().x,r.getBoundingClientRect().y,r.getBoundingClientRect().width,r.getBoundingClientRect().height]}, ui:{vis:u.visibility,op:u.opacity}, active:document.activeElement.id||document.activeElement.tagName}; }"""
 def show(tag): print(tag, json.dumps(pg.evaluate(js)), flush=True)
 show('entered')
 pg.evaluate("() => document.activeElement.blur()")
 pg.keyboard.press('h')
 for i in range(8): time.sleep(.5); show(f'hide1 +{0.5*(i+1):.1f}s')
 pg.keyboard.press('h')
 for i in range(6): time.sleep(.5); show(f'show +{0.5*(i+1):.1f}s')
 pg.keyboard.press('h')
 for i in range(8): time.sleep(.5); show(f'hide2 +{0.5*(i+1):.1f}s')
 print('clicking reveal', flush=True)
 pg.click('#uiReveal'); time.sleep(1); show('after reveal click')
 b.close()
