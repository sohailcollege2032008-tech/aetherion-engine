import json,time
from playwright.sync_api import sync_playwright
ARGS=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist','--autoplay-policy=no-user-gesture-required','--disable-dev-shm-usage']
out={}
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path='/usr/bin/google-chrome',headless=True,args=ARGS)
 for label,url,vp in [('default_high_adaptive','https://aetherion.sohail-remote.top/?quality=high',(1440,900)),('low_1440','https://aetherion.sohail-remote.top/?quality=low&adaptive=0',(1440,900)),('high_lowvp','https://aetherion.sohail-remote.top/?quality=high&adaptive=1',(800,500))]:
  ctx=b.new_context(viewport={'width':vp[0],'height':vp[1]},device_scale_factor=1,bypass_csp=True); pg=ctx.new_page()
  t0=time.time(); pg.goto(url,wait_until='domcontentloaded',timeout=120000); pg.wait_for_function("document.body.classList.contains('is-ready')",timeout=180000); ready=time.time()-t0
  samples=[]; fprev=pg.evaluate('window.__AETHERION__.frameCount'); tp=time.time()
  for k in range(8):
   pg.wait_for_timeout(2500); st=pg.evaluate("({frame:window.__AETHERION__.frameCount,rs:window.__AETHERION__.renderScale,scene:[window.__AETHERION__.sceneW,window.__AETHERION__.sceneH],time:window.__AETHERION__.time,actTime:window.__AETHERION__.actTime})")
   now=time.time(); samples.append({'t':round(now-t0,1),'fps':round((st['frame']-fprev)/(now-tp),2),'renderScale':st['rs'],'scene':st['scene'],'appTime':round(st['time'],2)}); fprev=st['frame']; tp=now
  out[label]={'viewport':vp,'ready_s':round(ready,2),'samples':samples}
  print(label,out[label],flush=True); ctx.close()
 b.close()
json.dump(out,open('review/technical/data/adaptive_probe.json','w'),indent=2)
