import json,time
from playwright.sync_api import sync_playwright
ARGS=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist','--autoplay-policy=no-user-gesture-required','--disable-dev-shm-usage']
URL='https://aetherion.sohail-remote.top/?quality=low&adaptive=0'
out={}
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path='/usr/bin/google-chrome',headless=True,args=ARGS)
 ctx=b.new_context(viewport={'width':390,'height':844},device_scale_factor=2,has_touch=True,is_mobile=True,bypass_csp=True); pg=ctx.new_page()
 pg.goto(URL,wait_until='domcontentloaded',timeout=120000); pg.wait_for_function("document.body.classList.contains('is-ready')",timeout=180000); pg.wait_for_timeout(1200)
 pg.tap('#skipBtn'); pg.wait_for_function("document.body.classList.contains('is-entered') && window.__AETHERION__.actIndex === 2",timeout=30000); pg.wait_for_function("parseFloat(getComputedStyle(document.getElementById('ui')).opacity)>0.98",timeout=40000); pg.wait_for_timeout(1600)
 st=pg.evaluate("""(() => { const a=window.__AETHERION__; const vis=e=>{let n=e; while(n&&n.nodeType===1){const c=getComputedStyle(n); if(c.display==='none'||c.visibility==='hidden'||parseFloat(c.opacity)===0) return false; n=n.parentElement;} return true;}; const bs=[...document.querySelectorAll('button,a')].filter(vis).map(e=>({id:e.id||null,cls:e.className,label:(e.getAttribute('aria-label')||e.textContent||'').replace(/\\s+/g,' ').trim()})); return {autoTour:a.autoTour, autoBtnDisplay:getComputedStyle(a.dom.autoBtn).display, visibleInteractive:bs, aboutKeyList:[...document.querySelectorAll('.key-list li')].map(e=>e.textContent.replace(/\\s+/g,' ').trim()), aboutButtons:[...document.querySelectorAll('#about button')].map(e=>e.textContent.replace(/\\s+/g,' ').trim())}; })()""")
 print(json.dumps(st,indent=2,ensure_ascii=False))
 # tap Eternity, confirm act 4 then force end to see auto advance; auto remains on after manual tap
 pg.tap('.chapter[data-act="4"]'); pg.wait_for_function('window.__AETHERION__.actIndex === 4',timeout=10000); pg.wait_for_timeout(300)
 pg.evaluate('window.__AETHERION__.actTime = 25.9')
 pg.wait_for_function('window.__AETHERION__.actIndex === 0',timeout=30000)
 st2=pg.evaluate("({auto:window.__AETHERION__.autoTour,act:window.__AETHERION__.actIndex,title:window.__AETHERION__.dom.heroTitle.textContent})")
 print('after manual tap Eternity + reaching end:',st2)
 out={'mobile_controls':st,'auto_advances_after_manual_touch':st2}
 json.dump(out,open('review/technical/data/mobile_auto_check.json','w'),indent=2,ensure_ascii=False)
 ctx.close(); b.close()
