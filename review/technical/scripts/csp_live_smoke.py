import json, time, os
from playwright.sync_api import sync_playwright
ARGS=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist','--autoplay-policy=no-user-gesture-required','--disable-dev-shm-usage']
URL='https://aetherion.sohail-remote.top/?quality=low&adaptive=0'
out={'url':URL,'checks':{},'console':[],'pageerrors':[],'requests':[],'failed':[]}
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path='/usr/bin/google-chrome',headless=True,args=ARGS)
    ctx=b.new_context(viewport={'width':1280,'height':720},device_scale_factor=1)  # NO bypass_csp
    pg=ctx.new_page()
    pg.on('console',lambda m:out['console'].append({'type':m.type,'text':m.text}))
    pg.on('pageerror',lambda e:out['pageerrors'].append(str(e)))
    pg.on('request',lambda r:out['requests'].append({'url':r.url,'type':r.resource_type}))
    pg.on('requestfailed',lambda r:out['failed'].append({'url':r.url,'failure':r.failure}))
    pg.goto(URL,wait_until='domcontentloaded',timeout=120000)
    pg.wait_for_selector('body.is-ready',state='attached',timeout=180000)
    pg.wait_for_timeout(1200)
    s0=pg.evaluate("({cls:document.body.className,ready:window.__AETHERION__.ready,gl:!!window.__AETHERION__.gl,intro:getComputedStyle(document.getElementById('intro')).visibility,audioCtx:window.__AETHERION__.audio?._ctx||null,progs:Object.keys(window.__AETHERION__.prog).length})")
    pg.locator('#enterBtn').click()
    pg.wait_for_selector('body.is-entered',state='attached',timeout=30000)
    pg.wait_for_timeout(2500)
    s1=pg.evaluate("(() => { const a=window.__AETHERION__, l=a.audio.getLevels(); return {act:a.actIndex,title:a.dom.heroTitle.textContent,audioStarted:a.audioStarted,ctx:a.audio?._ctx?.state,level:l.level,bass:l.bass,binsMax:Math.max(...l.bins),activeEl:document.activeElement.tagName}; })()")
    pg.keyboard.press('3'); pg.wait_for_timeout(800)
    s2=pg.evaluate("({act:window.__AETHERION__.actIndex,title:window.__AETHERION__.dom.heroTitle.textContent,audioAct:window.__AETHERION__.audio.act})")
    pg.locator('#aboutBtn').click(); pg.wait_for_timeout(1200)
    s3=pg.evaluate("({aboutOpen:window.__AETHERION__.aboutOpen,aria:document.getElementById('about').getAttribute('aria-hidden')})")
    out['state']={'initial':s0,'entered':s1,'after_3':s2,'about':s3}
    out['checks']['boots_under_strict_csp_no_bypass']=s0['ready'] and s0['gl'] and s0['progs']==14
    out['checks']['enter_and_audio_work_under_csp']=s1['act']==0 and s1['audioStarted'] and s1['ctx']=='running' and (s1['level']>0.002 or s1['binsMax']>10)
    out['checks']['keyboard_act_switch_works_under_csp']=s2=={'act':2,'title':'Orbit','audioAct':2}
    out['checks']['manifesto_opens_under_csp']=s3=={'aboutOpen':True,'aria':'false'}
    errs=[c for c in out['console'] if c['type']=='error']; warns=[c for c in out['console'] if c['type']=='warning']
    out['checks']['zero_console_errors_under_csp']=len(errs)==0 and len(out['pageerrors'])==0 and len(out['failed'])==0
    out['checks']['all_requests_same_origin']=len(out['requests'])==10 and all(r['url'].startswith('https://aetherion.sohail-remote.top/') for r in out['requests'])
    out['summary']={'passed':sum(out['checks'].values()),'total':len(out['checks']),'errors':errs,'warnings':warns,'types':{t:sum(1 for r in out['requests'] if r['type']==t) for t in sorted(set(r['type'] for r in out['requests']))}}
    print(json.dumps(out,indent=2,ensure_ascii=False))
    json.dump(out,open('review/technical/data/csp_live_smoke.json','w'),indent=2,ensure_ascii=False)
    ctx.close(); b.close()
