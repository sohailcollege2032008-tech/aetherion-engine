import json, os, re, time, urllib.request
from playwright.sync_api import sync_playwright
ARGS=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist','--autoplay-policy=no-user-gesture-required','--disable-dev-shm-usage']
URL='https://aetherion.sohail-remote.top/?quality=low&adaptive=0'
out={'checks':{},'raw':{}}
def ck(n,c,note=''):
 out['checks'][n]=bool(c); print(('PASS ' if c else 'FAIL ')+n+((' | '+str(note)) if note!='' else ''),flush=True)
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path='/usr/bin/google-chrome',headless=True,args=ARGS)
 ctx=b.new_context(viewport={'width':1280,'height':720},device_scale_factor=1,bypass_csp=True); pg=ctx.new_page()
 errs=[]; pg.on('console',lambda m: errs.append({'type':m.type,'text':m.text}) if m.type in ('error','warning') else None); pg.on('pageerror',lambda e: errs.append({'type':'pageerror','text':str(e)}))
 pg.goto(URL,wait_until='domcontentloaded',timeout=120000); pg.wait_for_function("document.body.classList.contains('is-ready')",timeout=180000); pg.wait_for_timeout(1200)
 dom=pg.evaluate("""() => {
   const ids=[...document.querySelectorAll('[id]')].map(e=>e.id); const dup=[...new Set(ids.filter((x,i)=>ids.indexOf(x)!==i))];
   const q=s=>[...document.querySelectorAll(s)];
   const lands={header:q('header').length,nav:q('nav').length,main:q('main').length,footer:q('footer').length,section:q('section').length,aside:q('aside').length};
   const headings=q('h1,h2,h3').map(e=>({tag:e.tagName,text:e.textContent.replace(/\\s+/g,' ').trim().slice(0,50),visible:!!(e.offsetParent)&&getComputedStyle(e).visibility!=='hidden'}));
   const refs=q('[aria-labelledby]').map(e=>({el:e.id||e.tagName,refs:e.getAttribute('aria-labelledby').split(/\\s+/).map(id=>({id,exists:!!document.getElementById(id)}))}));
   const uses=q('use').map(u=>({href:u.getAttribute('href'),exists:!!document.querySelector(u.getAttribute('href'))}));
   const inlineScripts=q('script').filter(s=>!s.src).length; const handlers=q('*').filter(e=>[...e.attributes].some(a=>/^on/i.test(a.name))).length;
   let cssRules=0, cssSheets=0; for(const s of document.styleSheets){ try{ cssSheets++; cssRules+=s.cssRules.length; }catch(e){} }
   const meta={}; for(const m of q('meta[property],meta[name]')){ const k=m.getAttribute('property')||m.getAttribute('name'); if(k) meta[k]=m.getAttribute('content'); }
   const links=q('link').map(l=>({rel:l.rel,href:l.getAttribute('href'),as:l.as||null}));
   return {dupIds:dup, landmarks:lands, headings, ariaLabelledby:refs, svgUses:uses, inlineScripts, inlineEventHandlers:handlers, cssSheets, cssRules, meta, links,
     noscript: (q('noscript')[0]?.textContent||'').replace(/\\s+/g,' ').trim().slice(0,120), title:document.title, lang:document.documentElement.lang,
     buttonsWithoutType:q('button').filter(b=>b.getAttribute('type')!=='button').length, inputs:q('input,textarea,select,[contenteditable]').length,
     canvas:{role:document.getElementById('gl').getAttribute('role'),label:document.getElementById('gl').getAttribute('aria-label')},
     aboutAria:{role:document.getElementById('about').getAttribute('role'),modal:document.getElementById('about').getAttribute('aria-modal'),hidden:document.getElementById('about').getAttribute('aria-hidden')}};
 }""")
 out['raw']['dom']=dom
 ck('no_duplicate_ids',len(dom['dupIds'])==0,dom['dupIds'])
 ck('has_main_landmark',dom['landmarks']['main']==1,dom['landmarks'])
 ck('single_visible_h1_per_state',sum(1 for h in dom['headings'] if h['tag']=='H1' and h['visible'])==1,dom['headings'])
 ck('aria_labelledby_references_exist',all(all(r['exists'] for r in x['refs']) for x in dom['ariaLabelledby']),dom['ariaLabelledby'])
 ck('svg_use_hrefs_resolve',all(u['exists'] for u in dom['svgUses']),dom['svgUses'])
 ck('no_inline_scripts_or_handlers',dom['inlineScripts']==0 and dom['inlineEventHandlers']==0,{'inlineScripts':dom['inlineScripts'],'handlers':dom['inlineEventHandlers']})
 ck('css_parses_into_rules',dom['cssSheets']==1 and dom['cssRules']>100,{'sheets':dom['cssSheets'],'rules':dom['cssRules']})
 ck('all_buttons_type_button_no_forms',dom['buttonsWithoutType']==0 and dom['inputs']==0,{'badButtons':dom['buttonsWithoutType'],'inputs':dom['inputs']})
 ck('og_meta_points_to_same_origin_cover',dom['meta'].get('og:image')=='https://aetherion.sohail-remote.top/og-cover.jpg' and dom['meta'].get('twitter:image')=='https://aetherion.sohail-remote.top/og-cover.jpg' and dom['meta'].get('og:image:width')=='1200' and dom['meta'].get('og:image:height')=='630',{k:dom['meta'].get(k) for k in ['og:url','og:image','og:image:width','og:image:height','twitter:card']})
 ck('noscript_fallback_present',len(dom['noscript'])>30,dom['noscript'])
 ck('desktop_page_clean_before_interaction',len(errs)==0,errs)
 # fetch OG cover and verify dimensions
 try:
  from PIL import Image; import io
  req=urllib.request.Request('https://aetherion.sohail-remote.top/og-cover.jpg',method='GET'); resp=urllib.request.urlopen(req,timeout=20); raw=resp.read(); im=Image.open(io.BytesIO(raw))
  out['raw']['og_cover']={'status':resp.status,'content_type':resp.headers.get('Content-Type'),'bytes':len(raw),'size':list(im.size),'format':im.format}
  ck('og_cover_live_1200x630_jpeg',resp.status==200 and resp.headers.get('Content-Type')=='image/jpeg' and im.size==(1200,630),out['raw']['og_cover'])
 except Exception as e: ck('og_cover_live_1200x630_jpeg',False,str(e))
 ctx.close()

 # Mobile extra: auto tour control availability, pinch, cursor artifact
 ctx=b.new_context(viewport={'width':390,'height':844},device_scale_factor=2,has_touch=True,is_mobile=True,bypass_csp=True); pg=ctx.new_page(); logs=[]; pg.on('console',lambda m: logs.append({'type':m.type,'text':m.text}))
 pg.goto(URL,wait_until='domcontentloaded',timeout=120000); pg.wait_for_function("document.body.classList.contains('is-ready')",timeout=180000); pg.wait_for_timeout(1000)
 pg.tap('#skipBtn'); pg.wait_for_function("document.body.classList.contains('is-entered') && window.__AETHERION__.actIndex===2",timeout=30000); pg.wait_for_timeout(800)
 mob=pg.evaluate("""() => {
   const a=window.__AETHERION__, q=s=>[...document.querySelectorAll(s)];
   const visible=e=>{const c=getComputedStyle(e),r=e.getBoundingClientRect(); return c.display!=='none' && c.visibility!=='hidden' && parseFloat(c.opacity)>0.1 && r.width>0 && r.height>0;};
   const btns=q('button').filter(visible).map(b=>({id:b.id||null,label:b.getAttribute('aria-label')||b.textContent.replace(/\\s+/g,' ').trim()}));
   const tourMentions=(document.getElementById('about').innerText.match(/tour|auto/gi)||[]);
   return {autoTour:a.autoTour, autoBtnDisplay:getComputedStyle(a.dom.autoBtn).display, autoBtnVisible:visible(a.dom.autoBtn), visibleButtons:btns, aboutTourMentions:tourMentions, coarse:matchMedia('(pointer:coarse)').matches, pointerFine:matchMedia('(pointer:fine)').matches};
 }""")
 out['raw']['mobile_auto_tour']=mob
 ck('mobile_auto_tour_has_visible_touch_control', (not mob['autoTour']) or mob['autoBtnVisible'] or any(re.search(r'auto|tour', b['label'], re.I) for b in mob['visibleButtons']), mob)
 # pinch zoom via CDP
 cdp=ctx.new_cdp_session(pg); cdp.send('Input.dispatchTouchEvent',{'type':'touchStart','touchPoints':[{'x':170,'y':560,'id':1,'radiusX':5,'radiusY':5,'force':1},{'x':230,'y':560,'id':2,'radiusX':5,'radiusY':5,'force':1}]})
 cdp.send('Input.dispatchTouchEvent',{'type':'touchMove','touchPoints':[{'x':110,'y':560,'id':1,'radiusX':5,'radiusY':5,'force':1},{'x':290,'y':560,'id':2,'radiusX':5,'radiusY':5,'force':1}]})
 pg.wait_for_timeout(100); cdp.send('Input.dispatchTouchEvent',{'type':'touchEnd','touchPoints':[]}); pg.wait_for_timeout(150)
 pinch=pg.evaluate("({uZoom:window.__AETHERION__.userZoom,uYaw:window.__AETHERION__.userYaw,pointers:window.__AETHERION__.pointers.size,cursorActive:window.__AETHERION__.cursor.active,cursorDot:window.__AETHERION__.cursor.active,dotCls:document.getElementById('cursorDot').className,ringCls:document.getElementById('cursorRing').className,dotOpacity:getComputedStyle(document.getElementById('cursorDot')).opacity,ringOpacity:getComputedStyle(document.getElementById('cursorRing')).opacity})")
 out['raw']['mobile_pinch_and_cursor']=pinch
 ck('mobile_two_finger_pinch_zooms',pinch['uZoom']<=0.59 and pinch['pointers']==0,pinch)
 ck('mobile_touch_does_not_activate_desktop_cursor',not (pinch['dotOpacity']!='0' and 'is-active' in pinch['dotCls']),pinch)
 ck('mobile_extra_console_clean',len([c for c in logs if c['type']=='error'])==0,logs[:3])
 ctx.close(); b.close()
out['summary']={'passed':sum(out['checks'].values()),'total':len(out['checks']),'failed':[k for k,v in out['checks'].items() if not v]}
json.dump(out,open('review/technical/data/misc_probe.json','w'),indent=2,ensure_ascii=False)
print('SUMMARY',out['summary'])
