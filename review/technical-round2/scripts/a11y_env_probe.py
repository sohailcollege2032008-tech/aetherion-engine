#!/usr/bin/env python3
"""A11y/semantics/focus/CSP/fallback probe on LOCAL copy (read-only)."""
import json, time, functools, http.server, socketserver, threading, traceback
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[3]; OUT=Path(__file__).resolve().parents[1]; EV=OUT/"evidence"; SH=OUT/"shots"
ARGS=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist','--autoplay-policy=no-user-gesture-required']
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a): pass
def serve():
    handler=functools.partial(Q, directory=str(ROOT))
    class S(socketserver.ThreadingTCPServer): allow_reuse_address=True; daemon_threads=True
    srv=S(("127.0.0.1",0), handler); threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http://127.0.0.1:{srv.server_address[1]}"
def wait_ready(pg, timeout=70):
    t0=time.time()
    while time.time()-t0<timeout:
        r=pg.evaluate("() => { const a=window.__AETHERION__; return a ? {ready:a.ready,frames:a.frameCount} : null }")
        if r and r.get('ready'): return True, round(time.time()-t0,2)
        time.sleep(.35)
    return False, timeout

TEXT_JS = r"""() => {
  const out=[];
  const parseColor=(s)=>{ const m=/rgba?\(([^)]+)\)/.exec(s||''); if(!m) return null; const p=m[1].split(',').map(x=>parseFloat(x)); return {r:p[0],g:p[1],b:p[2],a:p.length>3?p[3]:1}; };
  const over=(fg,bg)=>({r:fg.r*fg.a+bg.r*(1-fg.a), g:fg.g*fg.a+bg.g*(1-fg.a), b:fg.b*fg.a+bg.b*(1-fg.a), a:1});
  const lum=(c)=>{ const f=v=>{v/=255; return v<=0.03928?v/12.92:Math.pow((v+0.055)/1.055,2.4)}; return 0.2126*f(c.r)+0.7152*f(c.g)+0.0722*f(c.b); };
  const contrast=(c1,c2)=>{ const l1=lum(c1), l2=lum(c2); return (Math.max(l1,l2)+0.05)/(Math.min(l1,l2)+0.05); };
  for (const el of document.querySelectorAll('body *')) {
    if (['SCRIPT','STYLE','NOSCRIPT','BR','SVG','PATH','CIRCLE','ELLIPSE','USE'].includes(el.tagName)) continue;
    if (el.closest('[inert]') || el.closest('[aria-hidden="true"]') || el.closest('.boot')) continue;
    const cs=getComputedStyle(el), r=el.getBoundingClientRect();
    if (cs.display==='none' || cs.visibility==='hidden' || +cs.opacity<0.05 || r.width<1 || r.height<1) continue;
    let txt=''; for (const n of el.childNodes) if (n.nodeType===3) txt += n.textContent;
    txt=txt.replace(/\s+/g,' ').trim(); if (!txt) continue;
    out.push({text:txt.slice(0,60), tag:el.tagName, id:el.id||null, cls:(typeof el.className==='string'?el.className:'').slice(0,50), fs:+parseFloat(cs.fontSize).toFixed(2), fw:cs.fontWeight, color:cs.color, op:+cs.opacity, x:+r.x.toFixed(0), y:+r.y.toFixed(0)});
  }
  return out;
}"""

SEM_JS = r"""() => {
  const $=s=>document.querySelector(s);
  const nameOf=(el)=>((el.getAttribute('aria-label')||el.innerText||el.textContent||'').trim().replace(/\s+/g,' '));
  const btns=[...document.querySelectorAll('button, a[href]')].map(el=>({tag:el.tagName,id:el.id||null,name:nameOf(el).slice(0,60),inert:!!el.closest('[inert]'),ariaHidden:!!el.closest('[aria-hidden="true"]'),vis:getComputedStyle(el).visibility,disp:getComputedStyle(el).display}));
  const focusableInHidden=btns.filter(b=>!b.inert && !b.ariaHidden && b.vis==='hidden').map(b=>b.id||b.name);
  const headings=[...document.querySelectorAll('h1,h2,h3,h4')].map(h=>({tag:h.tagName,text:nameOf(h).slice(0,50),inert:!!h.closest('[inert]'),ariaHidden:!!h.closest('[aria-hidden="true"]'),hiddenAttr:h.hidden}));
  const counts={}; for (const t of ['main','header','nav','aside','footer','section','dialog','h1','h2','h3']) counts[t]=document.querySelectorAll(t).length;
  const dialogs=[...document.querySelectorAll('[role=dialog]')].map(d=>({id:d.id,modal:d.getAttribute('aria-modal'),labelledby:d.getAttribute('aria-labelledby'),label:document.getElementById(d.getAttribute('aria-labelledby')||'')?.textContent?.trim().slice(0,50),hidden:d.getAttribute('aria-hidden'),inert:d.inert}));
  const c=$('#gl'); const live=[...document.querySelectorAll('[aria-live]')].map(e=>({id:e.id,role:e.getAttribute('role'),live:e.getAttribute('aria-live')}));
  return {lang:document.documentElement.lang, title:document.title, counts, dialogs, canvas:{role:c.getAttribute('role'),label:c.getAttribute('aria-label')}, live,
    buttonsMissingName:btns.filter(b=>!b.name).map(b=>b.tag+':'+b.id), focusableInHidden, headings, notInertVisibleOutside:btns.filter(b=>!b.inert&&!b.ariaHidden&&b.vis==='visible'&&b.disp!=='none').map(b=>({id:b.id,name:b.name.slice(0,30)})),
    metaViewport:$('meta[name=viewport]')?.content, hasNoscript:!!document.querySelector('noscript'), noscriptText:document.querySelector('noscript')?.textContent?.trim().slice(0,80)};
}"""

def run_main(p, base):
    out={"checks":{},"details":{}}
    def ck(n, ok, d=None):
        out["checks"][n]=bool(ok); 
        if d is not None: out["details"][n]=d
        print(("PASS " if ok else "FAIL ")+n+("" if d is None else " :: "+json.dumps(d,ensure_ascii=False)[:600]), flush=True)
    browser=p.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True, args=ARGS)
    ctx=browser.new_context(viewport={"width":1440,"height":900}); pg=ctx.new_page()
    cons=[]; errs=[]
    pg.on("console", lambda m: cons.append({"type":m.type,"text":m.text[:300]})); pg.on("pageerror", lambda e: errs.append(str(e)[:400]))
    pg.goto(base+"/?quality=low&adaptive=0", wait_until="domcontentloaded", timeout=90000)
    ok,bt=wait_ready(pg); time.sleep(1.2)
    sem=pg.evaluate(SEM_JS); out["details"]["semantics_intro"]=sem
    ck("semantics.landmarks_and_lang", sem["lang"]=="en" and sem["counts"]["main"]==1 and sem["counts"]["header"]>=1 and sem["counts"]["nav"]==1 and sem["counts"]["aside"]==1 and sem["counts"]["footer"]==1 and sem["counts"]["section"]>=2, {"lang":sem["lang"],"counts":sem["counts"],"title":sem["title"]})
    ck("semantics.canvas_role_label", sem["canvas"]["role"]=="img" and "plasma core" in (sem["canvas"]["label"] or ""), sem["canvas"])
    ck("semantics.buttons_have_names", len(sem["buttonsMissingName"])==0, sem["buttonsMissingName"])
    ck("semantics.dialogs_modal_labelled", all(d["modal"]=="true" and d["label"] for d in sem["dialogs"]), sem["dialogs"])
    ck("semantics.live_regions", any(l["id"]=="caption" and l["role"]=="status" and l["live"]=="polite" for l in sem["live"]) and any(l["role"]=="status" for l in sem["live"]), sem["live"])
    ck("semantics.noscript_present", sem["hasNoscript"], sem["noscriptText"])
    # focus-visible on title dialog
    pg.evaluate("() => document.activeElement && document.activeElement.blur && document.activeElement.blur()")
    pg.keyboard.press("Tab"); time.sleep(.2)
    f1=pg.evaluate("() => { const e=document.activeElement, s=getComputedStyle(e); return {id:e.id, fv:e.matches(':focus-visible'), outline:s.outlineStyle+' '+s.outlineWidth+' '+s.outlineColor, offset:s.outlineOffset}; }")
    pg.keyboard.press("Tab"); time.sleep(.2)
    f2=pg.evaluate("() => { const e=document.activeElement, s=getComputedStyle(e); return {id:e.id, fv:e.matches(':focus-visible'), outline:s.outlineStyle+' '+s.outlineWidth+' '+s.outlineColor, offset:s.outlineOffset}; }")
    ck("focus.visible_outline_on_cta", f1["id"]=="enterBtn" and f1["fv"] and "solid" in f1["outline"] and f2["id"]=="skipBtn" and f2["fv"], {"enter":f1,"skip":f2})
    T=pg.evaluate(TEXT_JS); out["details"]["text_intro"]=T
    small=sorted([x for x in T if x["fs"]<9.5], key=lambda x:x["fs"])
    out["details"]["desktop_intro_below_9_5"]=[(x["fs"],x["text"][:42]) for x in small]
    # Enter
    pg.click("#enterBtn"); time.sleep(1.5)
    # wait UI painted
    t0=time.time()
    while time.time()-t0<20:
        if pg.evaluate("() => parseFloat(getComputedStyle(document.getElementById('ui')).opacity)>0.95"): break
        time.sleep(.4)
    T2=pg.evaluate(TEXT_JS); out["details"]["text_entered"]=T2
    small2=sorted([x for x in T2 if x["fs"]<9.5], key=lambda x:x["fs"])
    out["details"]["desktop_entered_below_9_5"]=[(x["fs"],x["text"][:42]) for x in small2]
    # Tab focus-visible on HUD controls after canvas focus
    pg.evaluate("() => document.activeElement && document.activeElement.blur && document.activeElement.blur()")
    tabs=[]
    for i in range(4):
        pg.keyboard.press("Tab"); time.sleep(.15)
        tabs.append(pg.evaluate("() => { const e=document.activeElement, s=getComputedStyle(e); return {id:e.id||e.className||e.tagName, fv:e.matches(':focus-visible'), outline:s.outlineStyle+' '+s.outlineWidth+' '+s.outlineColor}; }"))
    out["details"]["hud_tab_sequence"]=tabs
    ck("focus.hud_tab_order_and_outline", [x["id"] for x in tabs][:4]==["brandLink","soundBtn","autoBtn","aboutBtn"] and all(x["fv"] and "solid" in x["outline"] for x in tabs), tabs)
    # hide UI, Tab should only reach uiReveal
    pg.evaluate("() => document.activeElement && document.activeElement.blur && document.activeElement.blur()")
    pg.keyboard.press("h")
    t0=time.time()
    while time.time()-t0<12:
        s=pg.evaluate("() => ({hidden:window.__AETHERION__.uiHidden, uiVis:getComputedStyle(document.getElementById('ui')).visibility, op:+getComputedStyle(document.getElementById('uiReveal')).opacity})")
        if s["hidden"] and s["uiVis"]=="hidden" and s["op"]>0.95: break
        time.sleep(.4)
    pg.evaluate("() => document.activeElement && document.activeElement.blur && document.activeElement.blur()")
    pg.keyboard.press("Tab"); time.sleep(.2)
    hid_tab=pg.evaluate("() => document.activeElement ? (document.activeElement.id || document.activeElement.tagName) : null")
    pg.keyboard.press("Enter"); time.sleep(.8)
    hid_restored=pg.evaluate("() => window.__AETHERION__.uiHidden")
    ck("a11y.hidden_ui_only_reveal_tabbable_and_keyboard_restore", hid_tab=="uiReveal" and hid_restored is False, {"tab_target":hid_tab,"restored_by_enter":not hid_restored})
    # wait visible again
    t0=time.time()
    while time.time()-t0<12:
        if pg.evaluate("() => parseFloat(getComputedStyle(document.getElementById('ui')).opacity)>0.95"): break
        time.sleep(.4)
    # Manifesto text
    pg.click("#aboutBtn"); time.sleep(1.2)
    t0=time.time()
    while time.time()-t0<15:
        s=pg.evaluate("() => { const c=document.getElementById('aboutClose').getBoundingClientRect(); return {open:window.__AETHERION__.aboutOpen, x:c.x, w:innerWidth}; }")
        if s["open"] and s["x"]>0 and s["x"]+50<s["w"]: break
        time.sleep(.3)
    T3=pg.evaluate(TEXT_JS); out["details"]["text_manifesto"]=T3
    small3=sorted([x for x in T3 if x["fs"]<9.5], key=lambda x:x["fs"])
    out["details"]["desktop_manifesto_below_9_5"]=[(x["fs"],x["text"][:42]) for x in small3]
    out["details"]["desktop_min_fs_by_phase"]={"intro":min(x["fs"] for x in T) if T else None,"entered":min(x["fs"] for x in T2) if T2 else None,"manifesto":min(x["fs"] for x in T3) if T3 else None}
    ck("microtype.desktop_floor_9_5_claim_check", len(small)==0 and len(small2)==0 and len(small3)==0, {"below_9_5_intro":out["details"]["desktop_intro_below_9_5"],"below_9_5_entered":out["details"]["desktop_entered_below_9_5"],"below_9_5_manifesto":out["details"]["desktop_manifesto_below_9_5"][:25],"minima":out["details"]["desktop_min_fs_by_phase"]})
    pg.keyboard.press("Escape"); time.sleep(.4)
    ck("console.clean_local", len([c for c in cons if c["type"]=="error"])==0 and len(errs)==0, {"errors":[c for c in cons if c["type"]=="error"],"page_errors":errs})
    ctx.close(); browser.close(); return out

def run_csp(p, base):
    csp="default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'"
    out={"csp":csp}
    browser=p.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True, args=ARGS)
    ctx=browser.new_context(viewport={"width":1280,"height":720}); pg=ctx.new_page()
    cons=[]; errs=[]
    pg.on("console", lambda m: cons.append({"type":m.type,"text":m.text[:400]})); pg.on("pageerror", lambda e: errs.append(str(e)[:400]))
    def add_csp(route):
        if route.request.resource_type=="document":
            resp=route.fetch(); headers=dict(resp.headers); headers["content-security-policy"]=csp
            route.fulfill(response=resp, headers=headers)
        else: route.continue_()
    pg.route("**/*", add_csp)
    pg.goto(base+"/?quality=low&adaptive=0", wait_until="domcontentloaded", timeout=90000)
    ok,bt=wait_ready(pg)
    pg.click("#skipBtn"); time.sleep(1.0)
    ok2=False; t0=time.time()
    while time.time()-t0<15:
        s=pg.evaluate("() => ({act:window.__AETHERION__.actIndex, ctx:window.__AETHERION__.audio?._ctx?.state||null, lvl:window.__AETHERION__.audio?window.__AETHERION__.audio.getLevels().level:0})")
        if s["act"]==2 and s["ctx"]=="running" and s["lvl"]>0.002: ok2=True; break
        time.sleep(.4)
    # interaction under CSP
    pg.evaluate("() => { window.__sc=0; const a=window.__AETHERION__; if(a.audio){const o=a.audio.surge.bind(a.audio); a.audio.surge=function(){window.__sc++; return o();};} document.activeElement.blur(); }")
    pg.keyboard.press("Space"); time.sleep(.4)
    pg.keyboard.press("i"); time.sleep(1.5)
    st=pg.evaluate("() => ({ready:window.__AETHERION__.ready, act:window.__AETHERION__.actIndex, about:window.__AETHERION__.aboutOpen, sc:window.__sc, surge:window.__AETHERION__.surge})")
    out.update({"ready":ok,"boot_s":bt,"interactive":ok2,"state":st,"console":cons,"page_errors":errs,"csp_violations":[c for c in cons if 'Content Security Policy' in c['text'] or 'Refused to' in c['text']]})
    pg.screenshot(path=str(SH/"csp-local-orbit.png"))
    ctx.close(); browser.close()
    print("CSP probe:", {k:out[k] for k in ("ready","interactive","state")}, "violations:", out["csp_violations"][:3], "errs:", errs[:2], flush=True)
    return out

def run_fallback(p, base):
    out={}
    browser=p.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True, args=['--disable-webgl','--disable-webgl2','--disable-gpu','--disable-software-rasterizer','--autoplay-policy=no-user-gesture-required'])
    ctx=browser.new_context(viewport={"width":1280,"height":720}); pg=ctx.new_page()
    cons=[]; errs=[]
    pg.on("console", lambda m: cons.append({"type":m.type,"text":m.text[:400]})); pg.on("pageerror", lambda e: errs.append(str(e)[:400]))
    pg.goto(base+"/?quality=low&adaptive=0", wait_until="domcontentloaded", timeout=90000)
    time.sleep(2.5)
    s=pg.evaluate("""() => { const f=document.getElementById('fallback'); const cs=getComputedStyle(f); const intro=document.getElementById('intro'); return {body:document.body.className, fallbackHidden:f.hidden, fallbackDisplay:cs.display, fallbackVis:cs.visibility, heading:f.querySelector('h2')?.textContent, detail:document.getElementById('fallbackDetail')?.textContent, introDisplay:getComputedStyle(intro).display, bootDisplay:getComputedStyle(document.getElementById('boot')).display, hasApp:!!window.__AETHERION__}; }""")
    out={"state":s,"console":cons,"page_errors":errs}
    pg.screenshot(path=str(SH/"fallback-no-webgl.png"))
    ctx.close(); browser.close()
    print("FALLBACK probe:", s, "errs:", errs[:2], "cons:", cons[:2], flush=True)
    return out

def run_nojs(p, base):
    out={}
    browser=p.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True, args=ARGS)
    ctx=browser.new_context(viewport={"width":1280,"height":720}, java_script_enabled=False); pg=ctx.new_page()
    pg.goto(base+"/?quality=low&adaptive=0", wait_until="domcontentloaded", timeout=90000); time.sleep(.8)
    s=pg.evaluate("() => { const n=document.querySelector('.noscript'); return {has:n?true:false}; }") if False else None
    vis=pg.locator(".noscript").is_visible(); txt=pg.locator(".noscript").inner_text(); box=pg.locator(".noscript").bounding_box()
    out={"noscript_visible":vis,"text":txt,"box":box}
    pg.screenshot(path=str(SH/"noscript.png"))
    ctx.close(); browser.close()
    print("NOJS probe:", out, flush=True)
    return out

if __name__=="__main__":
    srv, base = serve(); res={}
    try:
        with sync_playwright() as p:
            res["main"]=run_main(p, base)
            res["csp"]=run_csp(p, base)
            res["fallback"]=run_fallback(p, base)
            res["nojs"]=run_nojs(p, base)
    except Exception:
        traceback.print_exc()
    finally:
        srv.shutdown()
    (EV/"a11y_env.json").write_text(json.dumps(res, indent=2, ensure_ascii=False))
