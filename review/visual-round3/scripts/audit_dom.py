#!/usr/bin/env python3
"""DOM / typography / overlap measurements for the desktop 1440x900 build (read-only)."""
import json, time, datetime
from playwright.sync_api import sync_playwright

URL = "https://aetherion.sohail-remote.top/?quality=high&adaptive=0&dbg=snap"
ARGS = ['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist','--autoplay-policy=no-user-gesture-required']
SPOOF = """
(() => { const wrap=(proto)=>{ if(!proto||!proto.getParameter) return; const o=proto.getParameter; proto.getParameter=function(p){ if(p===0x9246) return 'ANGLE (NVIDIA, NVIDIA GeForce RTX 4080 Direct3D11 vs_5_0 ps_5_0, D3D11)'; return o.call(this,p); }; };
 wrap(window.WebGL2RenderingContext&&WebGL2RenderingContext.prototype); wrap(window.WebGLRenderingContext&&WebGLRenderingContext.prototype); })();
"""
JS = """() => {
  const vis=(e)=>{const c=getComputedStyle(e), r=e.getBoundingClientRect(); return c.display!=='none'&&c.visibility!=='hidden'&&parseFloat(c.opacity)>0.02&&r.width>0&&r.height>0;};
  const info=(sel)=>{const e=document.querySelector(sel); if(!e) return null; const c=getComputedStyle(e), r=e.getBoundingClientRect(); return {x:+r.x.toFixed(1),y:+r.y.toFixed(1),w:+r.width.toFixed(1),h:+r.height.toFixed(1),right:+r.right.toFixed(1),bottom:+r.bottom.toFixed(1),fs:c.fontSize,lh:c.lineHeight,display:c.display,visibility:c.visibility,opacity:c.opacity,color:c.color,bg:c.backgroundColor,font:c.fontFamily.split(',')[0],text:(e.innerText||'').trim().replace(/\\s+/g,' ').slice(0,80)};};
  const small=[]; const over=[];
  for(const e of document.querySelectorAll('body *')){ if(!vis(e)) continue; const txt=(e.textContent||'').trim(); const r=e.getBoundingClientRect();
    if(!e.children.length && txt){ const fs=parseFloat(getComputedStyle(e).fontSize); if(fs<9.5) small.push({t:txt.slice(0,36),fs,cls:(e.className||'').toString().slice(0,28)}); }
    if(r.right>innerWidth+1 || r.left<-1){ if(e.closest('.about:not(.is-open)')) continue; if(e.closest('#intro')&&document.body.classList.contains('is-entered')) continue; over.push({tag:e.tagName,id:e.id,cls:(e.className||'').toString().slice(0,28),l:+r.left.toFixed(1),r:+r.right.toFixed(1)}); }
  }
  const sels=['.topbar','.brand','.top-status','.controls','.telemetry','.hero','.hero-kicker','.hero-title','.hero-quote','.hero-meta','.core-marker','.marker-label','.caption','.caption-label','.caption-text','.deck','.deck-top','.timeline','.chapter.is-active','.intro-top','.intro-sigil','.intro-title','.intro-sub','.intro-desc','.intro-actions','.btn-primary','.btn-ghost','.intro-note','.intro-foot','.intro-credit','.toast','.about-panel','.about-top','.about-close','.about-title','.about-lead','.about-grid','.about-stats','.about-foot'];
  const out={}; for(const s of sels) out[s]=info(s);
  return {vw:innerWidth,vh:innerHeight,dpr:devicePixelRatio,scrollW:document.documentElement.scrollWidth,cls:document.body.className,smallText:small.slice(0,20),overflow:over.slice(0,15),rects:out};
}"""

rec={"started":datetime.datetime.now(datetime.UTC).isoformat(),"views":{}}
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome',headless=True,args=ARGS)
    ctx=b.new_context(viewport={'width':1440,'height':900},device_scale_factor=1); ctx.add_init_script(SPOOF)
    pg=ctx.new_page(); pg.goto(URL,wait_until='domcontentloaded',timeout=120000)
    pg.wait_for_selector('body.is-ready',state='attached',timeout=180000)
    pg.wait_for_timeout(3500)
    rec["views"]["intro"]=pg.evaluate(JS)
    # hover CTA bounding box
    bb=pg.locator('#enterBtn').bounding_box(); rec["cta_rect"]=bb
    pg.mouse.move(bb['x']+bb['width']*0.52, bb['y']+bb['height']*0.5); pg.wait_for_timeout(1200)
    rec["cta_hover"]=pg.evaluate("""() => { const b=document.querySelector('#enterBtn'), r=document.querySelector('#cursorRing'), d=document.querySelector('#cursorDot'); const cs=getComputedStyle(r), cd=getComputedStyle(d); return {hover:b.matches(':hover'), ringCls:r.className, ringW:getComputedStyle(r).width, ringBlend:cs.mixBlendMode, ringBg:cs.backgroundColor, ringBorder:cs.borderColor, dotBg:cd.backgroundColor, dotBlend:cd.mixBlendMode}; }""")
    # real click enter
    pg.mouse.click(bb['x']+bb['width']*0.52, bb['y']+bb['height']*0.5)
    time.sleep(2.5)
    pg.evaluate("() => { const a=window.__AETHERION__; a.idleMs=1e9; clearTimeout(a.idleTimer); document.body.classList.remove('ui-dim'); a.actIndex=0; a.autoTour=false; a.actTime=12.0; a.surge=0; a.flash=0; a.waves=[]; a.applyActUI(0,true); }")
    time.sleep(2.5)
    rec["views"]["act1"]=pg.evaluate(JS)
    pg.locator('#aboutBtn').click(timeout=30000); pg.wait_for_selector('#about.is-open',timeout=15000); pg.wait_for_timeout(1300)
    rec["views"]["manifesto_top"]=pg.evaluate(JS)
    pg.evaluate("() => { const p=document.querySelector('.about-panel'); p.scrollTop=p.scrollHeight; }"); pg.wait_for_timeout(700)
    rec["views"]["manifesto_bottom"]=pg.evaluate(JS)
    rec["manifesto_metrics"]=pg.evaluate("""() => { const p=document.querySelector('.about-panel'), c=document.querySelector('#aboutClose'); const r=c.getBoundingClientRect(); return {scrollH:p.scrollHeight,clientH:p.clientHeight,scrollTop:p.scrollTop,close:{x:+r.x.toFixed(1),y:+r.y.toFixed(1),w:+r.width.toFixed(1),h:+r.height.toFixed(1)},closeVisible:r.bottom>0&&r.top<innerHeight,panelW:p.getBoundingClientRect().width}; }""")
    rec["finished"]=datetime.datetime.now(datetime.UTC).isoformat()
    b.close()
with open('review/visual-round3/raw/dom_audit.json','w') as f: json.dump(rec,f,indent=2)
print("OK")
