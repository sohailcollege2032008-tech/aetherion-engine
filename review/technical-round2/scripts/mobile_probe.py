#!/usr/bin/env python3
"""Mobile portrait 390x844 (LIVE) + landscape 844x390 (LOCAL) touch, layout, microtype, Manifesto, reveal pill."""
import json, time, functools, http.server, socketserver, threading, traceback
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT = Path(__file__).resolve().parents[3]; OUT = Path(__file__).resolve().parents[1]; EV = OUT/"evidence"; SH = OUT/"shots"
EV.mkdir(exist_ok=True); SH.mkdir(exist_ok=True)
ARGS = ['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist','--autoplay-policy=no-user-gesture-required']

class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
def serve():
    handler=functools.partial(Q, directory=str(ROOT))
    class S(socketserver.ThreadingTCPServer): allow_reuse_address=True; daemon_threads=True
    srv=S(("127.0.0.1",0), handler); threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http://127.0.0.1:{srv.server_address[1]}"

LAYOUT_JS = r"""() => {
  const a = window.__AETHERION__;
  const rect = (el) => { if(!el) return null; const r=el.getBoundingClientRect(), s=getComputedStyle(el); return {x:+r.x.toFixed(1),y:+r.y.toFixed(1),w:+r.width.toFixed(1),h:+r.height.toFixed(1),right:+r.right.toFixed(1),bottom:+r.bottom.toFixed(1),vis:s.visibility,disp:s.display,op:+s.opacity,pos:s.position,fs:s.fontSize}; };
  const $ = id => document.getElementById(id);
  const vw=innerWidth, vh=innerHeight;
  const clickables = [...document.querySelectorAll('button, a[href], [role=button], input')].filter(el => {
    const s=getComputedStyle(el), r=el.getBoundingClientRect();
    return s.display!=='none' && s.visibility!=='hidden' && +s.opacity>0.01 && r.width>0 && r.height>0 && !el.closest('[inert]') && !el.closest('[aria-hidden="true"]');
  }).map(el => ({tag:el.tagName, id:el.id||null, cls:el.className&&typeof el.className==='string'?el.className:null, text:(el.innerText||el.getAttribute('aria-label')||'').trim().replace(/\s+/g,' ').slice(0,45), ...rect(el)}));
  const sel = (q) => q.startsWith('#') ? $(q.slice(1)) : document.querySelector(q);
  const key = {};
  for (const [k,q] of [['intro','#intro'],['introTitle','#introTitle'],['enterBtn','#enterBtn'],['skipBtn','#skipBtn'],['introNote','.intro-note'],['introFoot','.intro-foot'],['introCenter','.intro-center'],['introDesc','.intro-desc'],['introTop','.intro-top'],['topbar','#topbar'],['brandLink','#brandLink'],['soundBtn','#soundBtn'],['aboutBtn','#aboutBtn'],['autoBtn','#autoBtn'],['fullscreenBtn','#fullscreenBtn'],['hero','#hero'],['heroKicker','#heroKicker'],['heroTitle','#heroTitle'],['heroQuote','#heroQuote'],['heroMeta','#heroMeta'],['caption','#caption'],['timeline','#timeline'],['uiReveal','#uiReveal'],['about','#about'],['aboutPanel','.about-panel'],['aboutClose','#aboutClose'],['aboutTitle','#aboutTitle'],['aboutLead','.about-lead'],['aboutAutoBtn','#aboutAutoBtn']]) key[k]=rect(sel(q));
  const lv = a && a.audio ? a.audio.getLevels() : {};
  return {vw,vh, scrollW:document.documentElement.scrollWidth, scrollH:document.documentElement.scrollHeight, bodyScrollW:document.body.scrollWidth, bodyScrollH:document.body.scrollHeight,
    bodyClass:document.body.className, ready:a?.ready, quality:a?.quality, frames:a?.frameCount, fpsScale:a?.renderScale,
    attract:a?.attract, actIndex:a?.actIndex, actTime:a?.actTime, autoTour:a?.autoTour, autoPressed:$('autoBtn').getAttribute('aria-pressed'), autoState:$('autoBtn').querySelector('.auto-state').textContent,
    aboutOpen:a?.aboutOpen, uiHidden:a?.uiHidden, captionVisible:a?.captionVisible, captionText:$('captionText').textContent, heroTitle:$('heroTitle').textContent,
    toast:$('toast').textContent, aboutAutoText:$('aboutAutoBtn').textContent, aboutAutoPressed:$('aboutAutoBtn').getAttribute('aria-pressed'),
    ctxState:a?.audio?._ctx?.state||null, level:+(lv.level||0).toFixed(3), bass:+(lv.bass||0).toFixed(3), muted:a?.audioMuted,
    clickables, key,
    aboutPanelScroll:{top:document.querySelector('.about-panel')?.scrollTop, h:document.querySelector('.about-panel')?.scrollHeight, ch:document.querySelector('.about-panel')?.clientHeight}
  };
}"""

TEXT_JS = r"""() => {
  const out=[];
  const baseFallback=[3,5,10];
  const parseColor=(s)=>{ const m=/rgba?\(([^)]+)\)/.exec(s||''); if(!m) return null; const p=m[1].split(',').map(x=>parseFloat(x)); return {r:p[0],g:p[1],b:p[2],a:p.length>3?p[3]:1}; };
  const over=(fg,bg)=>({r:fg.r*fg.a+bg.r*(1-fg.a), g:fg.g*fg.a+bg.g*(1-fg.a), b:fg.b*fg.a+bg.b*(1-fg.a), a:1});
  const lum=(c)=>{ const f=v=>{v/=255; return v<=0.03928?v/12.92:Math.pow((v+0.055)/1.055,2.4)}; return 0.2126*f(c.r)+0.7152*f(c.g)+0.0722*f(c.b); };
  const contrast=(c1,c2)=>{ const l1=lum(c1), l2=lum(c2); return (Math.max(l1,l2)+0.05)/(Math.min(l1,l2)+0.05); };
  const transparent=(c)=>!c || c.a<=0.02;
  for (const el of document.querySelectorAll('body *')) {
    if (['SCRIPT','STYLE','NOSCRIPT','BR','SVG','PATH','CIRCLE','ELLIPSE','USE'].includes(el.tagName)) continue;
    if (el.closest('[inert]') || el.closest('[aria-hidden="true"]')) continue;
    const cs=getComputedStyle(el), r=el.getBoundingClientRect();
    if (cs.display==='none' || cs.visibility==='hidden' || +cs.opacity<0.05 || r.width<1 || r.height<1) continue;
    // direct text nodes only
    let txt=''; for (const n of el.childNodes) if (n.nodeType===3) txt += n.textContent;
    txt=txt.replace(/\s+/g,' ').trim(); if (!txt) continue;
    // bg: walk ancestors to find first opaque-ish background-color or gradient
    let bg=null, bgDesc=''; let n=el;
    while (n && n.nodeType===1) {
      const s=getComputedStyle(n); const c=parseColor(s.backgroundColor);
      if (s.backgroundImage && s.backgroundImage!=='none' && (n.id==='about'|| n.classList.contains('about-panel') || n.id==='intro' || n.id==='caption' || n.classList.contains('intro-shade'))) { bgDesc='gradient:'+n.id; }
      if (c && c.a>0.55) { bg=c; bgDesc=(n.id||n.className||n.tagName).toString().slice(0,30); break; }
      n=n.parentElement;
    }
    if (!bg) { bg={r:3,g:5,b:10,a:1}; bgDesc='page-base'; }
    const fg0=parseColor(cs.color)||{r:255,g:255,b:255,a:1};
    const fg=over(fg0,bg);
    const ratio=contrast(fg,bg);
    out.push({text:txt.slice(0,55), tag:el.tagName, id:el.id||null, cls:(typeof el.className==='string'?el.className:'').slice(0,45), fs:+parseFloat(cs.fontSize).toFixed(2), fw:cs.fontWeight, color:cs.color, bg:bgDesc, estContrast:+ratio.toFixed(2), w:+r.width.toFixed(0), h:+r.height.toFixed(0), x:+r.x.toFixed(0), y:+r.y.toFixed(0)});
  }
  return out;
}"""

def wait_for(pg, js_cond, timeout=15, interval=0.3):
    t0=time.time(); last=None
    while time.time()-t0<timeout:
        last=pg.evaluate(LAYOUT_JS)
        try:
            if js_cond(last): return True, last
        except Exception: pass
        time.sleep(interval)
    return False, last

def wait_ready(pg, timeout=70):
    t0=time.time()
    while time.time()-t0<timeout:
        r=pg.evaluate("() => { const a=window.__AETHERION__; return a ? {ready:a.ready, frames:a.frameCount} : null }")
        if r and r.get('ready'): return True, round(time.time()-t0,2)
        time.sleep(.35)
    return False, timeout

def inside(r, vw, vh, tol=1.0):
    return r and r['x'] >= -tol and r['y'] >= -tol and r['right'] <= vw+tol and r['bottom'] <= vh+tol and r['vis']=='visible' and r['disp']!='none'

def overlap(a,b):
    if not a or not b: return False
    return not (a['right'] <= b['x']+0.5 or b['right'] <= a['x']+0.5 or a['bottom'] <= b['y']+0.5 or b['bottom'] <= a['y']+0.5)

TITLE_LINES_JS = r"""() => {
  const el=document.getElementById('aboutTitle'); const range=document.createRange(); range.selectNodeContents(el);
  const rects=[...range.getClientRects()].filter(r=>r.width>1&&r.height>1).map(r=>({top:+r.top.toFixed(1),bottom:+r.bottom.toFixed(1),left:+r.left.toFixed(1),right:+r.right.toFixed(1),w:+r.width.toFixed(1),h:+r.height.toFixed(1)}));
  const tops=[]; for (const r of rects.sort((a,b)=>a.top-b.top)) { if (!tops.some(t=>Math.abs(t-r.top)<3)) tops.push(r.top); }
  const cs=getComputedStyle(el); const close=document.getElementById('aboutClose').getBoundingClientRect(); const title=el.getBoundingClientRect();
  const closeCs=getComputedStyle(document.getElementById('aboutClose'));
  return {lineCount:tops.length, tops, rects, innerText:el.innerText, fontSize:cs.fontSize, lineHeight:cs.lineHeight, closePos:closeCs.position, closeBottom:+close.bottom.toFixed(1), titleTop:+title.top.toFixed(1), gap:+(title.top-close.bottom).toFixed(1), closeRect:{x:+close.x.toFixed(1),y:+close.y.toFixed(1),w:+close.width.toFixed(1),h:+close.height.toFixed(1)}};
}"""

def run_flow(p, base, label, vp):
    out={"label":label,"vp":vp,"base":base,"checks":{},"details":{}}
    def ck(n, ok, d=None):
        out["checks"][n]=bool(ok)
        if d is not None: out["details"][n]=d
        print(("PASS " if ok else "FAIL ")+f"[{label}] "+n+("" if d is None else " :: "+json.dumps(d, ensure_ascii=False)[:700]), flush=True)
    browser=p.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True, args=ARGS)
    ctx=browser.new_context(viewport=vp, is_mobile=True, has_touch=True, device_scale_factor=1, user_agent="Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/155.0.0.0 Mobile Safari/537.36")
    pg=ctx.new_page(); cons=[]; errs=[]; reqs=[]
    pg.on("console", lambda m: cons.append({"type":m.type,"text":m.text[:300]}))
    pg.on("pageerror", lambda e: errs.append(str(e)[:500]))
    pg.on("request", lambda r: reqs.append(r.url))
    url=base+"/?quality=low&adaptive=0"
    pg.goto(url, wait_until="domcontentloaded", timeout=90000)
    ok, bt=wait_ready(pg); out["boot_s"]=bt
    ck("boot.ready", ok, {"boot_s":bt})
    okp, L=wait_for(pg, lambda s: s["key"]["introTitle"] and s["key"]["introTitle"]["op"]>0.9 and s["key"]["introFoot"] and s["key"]["introFoot"]["op"]>0.9 and s["key"]["enterBtn"] and s["key"]["enterBtn"]["op"]>0.9, 12, 0.3)
    out["details"]["intro_painted"]=okp
    out["details"]["intro_layout"]=L
    ck("intro.no_overflow", L["scrollW"]<=vp["width"] and L["scrollH"]<=vp["height"], {"scrollW":L["scrollW"],"scrollH":L["scrollH"],"vw":vp["width"],"vh":vp["height"]})
    req=[k for k in ["enterBtn","skipBtn","introFoot","introTitle","introCenter","introTop"] if L["key"][k] and L["key"][k]["disp"]!="none"]
    ck("intro.key_inside", all(inside(L["key"][k],vp["width"],vp["height"]) for k in req), {k:L["key"][k] for k in ["enterBtn","skipBtn","introFoot","introTitle","introCenter","introTop","introNote"]})
    small_cta=[c for c in L["clickables"] if min(c["w"],c["h"])<44]
    # For CTA require height >=44 and width >=44
    ck("intro.touch_targets_ge44", all(c["h"]>=44 and c["w"]>=44 for c in L["clickables"]), {"clickables":[(c["id"],c["tag"],c["w"],c["h"]) for c in L["clickables"]],"below44":[(c["id"],c["tag"],c["w"],c["h"]) for c in small_cta]})
    T=pg.evaluate(TEXT_JS); out["details"]["intro_text"]=T
    pg.screenshot(path=str(SH / f"{label}-01-intro.png"))

    # Enter engine (tap Enter)
    pg.tap("#enterBtn")
    ok, L=wait_for(pg, lambda s: (not s["attract"]) and s["actIndex"]==0 and s["ctxState"]=="running" and s["level"]>0.005, 20, 0.4)
    ck("enter.tap_starts_engine_audio", ok, {"actIndex":L["actIndex"],"ctx":L["ctxState"],"level":L["level"],"bass":L["bass"],"autoTour":L["autoTour"]})
    # wait for UI to paint/visible
    oku, L=wait_for(pg, lambda s: s["key"]["hero"]["vis"]=="visible" and s["key"]["timeline"]["vis"]=="visible", 12, 0.3)
    ck("entered.hud_painted", oku, {"hero":L["key"]["hero"],"timeline":L["key"]["timeline"]})
    out["details"]["entered_layout"]=L
    ck("entered.no_overflow", L["scrollW"]<=vp["width"] and L["scrollH"]<=vp["height"], {"scrollW":L["scrollW"],"scrollH":L["scrollH"]})
    keys=["topbar","brandLink","soundBtn","aboutBtn","hero","heroTitle","heroQuote","timeline"]
    ck("entered.key_inside", all(inside(L["key"][k],vp["width"],vp["height"]) for k in keys), {k:L["key"][k] for k in keys})
    ctrl=[c for c in L["clickables"] if c["id"] in ("brandLink","soundBtn","aboutBtn","autoBtn","fullscreenBtn") or (c["cls"] or "").find("chapter")>=0]
    ck("entered.touch_targets_ge44", all(c["h"]>=44 and c["w"]>=44 for c in ctrl), {"controls":[(c["id"] or c["cls"],c["tag"],c["w"],c["h"],c["text"]) for c in ctrl],"below44":[(c["id"] or c["cls"],c["w"],c["h"]) for c in ctrl if c["w"]<44 or c["h"]<44]})
    T=pg.evaluate(TEXT_JS); out["details"]["entered_text"]=T
    pg.screenshot(path=str(SH / f"{label}-02-entered.png"))

    # ---- manual touch act selection pauses auto tour ----
    pre=L["autoTour"]
    # tap Act IV (chapter data-act=3)
    target = '.chapter[data-act="3"]' if vp["width"]>500 else '.chapter[data-act="2"]'
    want_idx = 3 if vp["width"]>500 else 2
    pg.tap(target)
    ok, L=wait_for(pg, lambda s: s["actIndex"]==want_idx and s["autoTour"] is False, 10, 0.3)
    ck("touch.manual_act_pauses_auto", pre is True and ok and L["autoPressed"]=="false" and L["autoState"]=="AUTO OFF" and "PAUSED" in L["toast"].upper(), {"beforeAuto":pre,"actIndex":L["actIndex"],"heroTitle":L["heroTitle"],"autoTour":L["autoTour"],"autoPressed":L["autoPressed"],"autoState":L["autoState"],"toast":L["toast"]})
    # wait caption for selected act
    want_cap = {2:"Every orbit bends the shape of time.", 3:"Step closer. The horizon is listening."}[want_idx]
    okc, Lc=wait_for(pg, lambda s: s["captionVisible"] and want_cap in s["captionText"] and s["key"]["caption"]["vis"]=="visible" and s["key"]["caption"]["op"]>0.8, 14, 0.3)
    ck("touch.caption_visible_and_fits", okc and inside(Lc["key"]["caption"], vp["width"], vp["height"]) and not overlap(Lc["key"]["caption"], Lc["key"]["timeline"]), {"captionVisible":Lc["captionVisible"],"captionText":Lc["captionText"],"actTime":Lc["actTime"],"rect":Lc["key"]["caption"],"timeline":Lc["key"]["timeline"],"heroQuote":Lc["key"]["heroQuote"]})
    pg.screenshot(path=str(SH / f"{label}-03-caption.png"))

    # ---- tap-to-surge ----
    pg.evaluate("""() => { window.__surgeCount=0; window.__surgeCls=0; const a=window.__AETHERION__; if (a.audio && !a.audio.__wrapSurge) { const o=a.audio.surge.bind(a.audio); a.audio.surge=function(){window.__surgeCount++; return o();}; a.audio.__wrapSurge=true; } }""")
    # find a safe canvas point (hit test)
    pt=pg.evaluate("""() => { const vw=innerWidth, vh=innerHeight; const cands=[[vw*0.5, vh*0.60],[vw*0.5, vh*0.52],[vw*0.5, vh*0.45],[vw*0.15, vh*0.55]]; for (const [x,y] of cands) { const e=document.elementFromPoint(x,y); if (e && e.id==='gl') return {x:Math.round(x),y:Math.round(y)}; } return null; }""")
    if pt:
        pg.touchscreen.tap(pt["x"], pt["y"]); time.sleep(0.5)
    s=pg.evaluate("() => ({sc:window.__surgeCount, surge:window.__AETHERION__.surge, body:document.body.className})")
    ck("touch.tap_canvas_surge", bool(pt) and s["sc"]>=1 and s["surge"]>0.4, {"point":pt,"surgeCalls":s["sc"],"surge":round(s["surge"],3),"body":s["body"]})

    # ---- mute button tap ----
    pg.tap("#soundBtn"); time.sleep(.5); Lm=pg.evaluate(LAYOUT_JS)
    pg.tap("#soundBtn"); okm, Lu=wait_for(pg, lambda s: s["muted"] is False and s["level"]>0.003, 8, 0.4)
    ck("touch.sound_button_mute_unmute", Lm["muted"] is True and Lm["autoPressed"]=="true" or (Lm["muted"] is True and okm and Lu["muted"] is False), {"mutedAfter1":Lm["muted"],"mutedAfter2":Lu["muted"],"level":Lu["level"]})

    # ---- Manifesto ----
    pg.tap("#aboutBtn")
    oko, L=wait_for(pg, lambda s: s["aboutOpen"] and s["key"]["aboutClose"]["vis"]=="visible" and s["key"]["aboutClose"]["op"]>0.9 and s["key"]["aboutClose"]["x"]>=0 and s["key"]["aboutClose"]["right"]<=s["vw"]+1 and s["key"]["aboutPanel"] and abs(s["key"]["aboutPanel"]["right"]-s["vw"])<=2 and s["key"]["aboutTitle"]["vis"]=="visible", 20, 0.3)
    ck("manifesto.opens_on_tap", oko, {"aboutOpen":L["aboutOpen"],"close":L["key"]["aboutClose"],"panel":L["key"]["aboutPanel"]})
    out["details"]["manifesto_layout_top"]=L
    ck("manifesto.no_horizontal_overflow", L["scrollW"]<=vp["width"] and L["key"]["aboutPanel"]["right"]<=vp["width"]+1 and L["key"]["aboutClose"]["right"]<=vp["width"]+1, {"scrollW":L["scrollW"],"panel":L["key"]["aboutPanel"],"close":L["key"]["aboutClose"]})
    tl=pg.evaluate(TITLE_LINES_JS); out["details"]["about_title_lines"]=tl
    ck("manifesto.headline_two_lines", tl["lineCount"]==2, tl)
    ck("manifesto.close_in_flow_no_overlap", tl["closePos"] in ("static","relative") and tl["gap"]>=-1, {"closePos":tl["closePos"],"closeBottom":tl["closeBottom"],"titleTop":tl["titleTop"],"gap":tl["gap"]})
    m_ctrl=[c for c in L["clickables"] if c["id"] in ("aboutClose","aboutAutoBtn")]
    ck("manifesto.touch_targets_ge44", all(c["h"]>=44 and c["w"]>=44 for c in m_ctrl) and len(m_ctrl)==2, [(c["id"],c["w"],c["h"]) for c in m_ctrl])
    T=pg.evaluate(TEXT_JS); out["details"]["manifesto_text"]=T
    pg.screenshot(path=str(SH / f"{label}-04-manifesto-top.png"))
    # scroll panel to bottom: close should move away (not sticky/fixed) and bottom reachable
    scroll_info=pg.evaluate("""() => { const p=document.querySelector('.about-panel'); p.scrollTop=p.scrollHeight; const c=document.getElementById('aboutClose').getBoundingClientRect(); const pr=p.getBoundingClientRect(); const foot=document.querySelector('.about-foot').getBoundingClientRect(); return {scrollTop:p.scrollTop, scrollH:p.scrollHeight, clientH:p.clientHeight, closeY:+c.y.toFixed(1), closeBottom:+c.bottom.toFixed(1), panelTop:+pr.top.toFixed(1), panelBottom:+pr.bottom.toFixed(1), footTop:+foot.top.toFixed(1), footBottom:+foot.bottom.toFixed(1), vh:innerHeight}; }""")
    out["details"]["manifesto_scroll"]=scroll_info
    ck("manifesto.scroll_reaches_footer_and_close_not_sticky", scroll_info["scrollH"]>scroll_info["clientH"] and scroll_info["closeBottom"] < scroll_info["panelTop"]+1 and scroll_info["footBottom"] <= scroll_info["panelBottom"]+1, scroll_info)
    pg.screenshot(path=str(SH / f"{label}-05-manifesto-bottom.png"))
    # back to top, tap AUTO TOUR on, then close via button
    pg.evaluate("() => { document.querySelector('.about-panel').scrollTop=0; }"); time.sleep(.3)
    pg.tap("#aboutAutoBtn"); time.sleep(.5); L1=pg.evaluate(LAYOUT_JS)
    pg.tap("#aboutClose"); oku, L2=wait_for(pg, lambda s: (not s["aboutOpen"]) and s["key"]["hero"]["vis"]=="visible" and s["key"]["aboutClose"]["x"]>=s["vw"]-2, 20, 0.3)
    ck("manifesto.mobile_auto_tour_button", L1["autoTour"] is True and L1["aboutAutoText"]=="AUTO TOUR · ON" and L1["aboutAutoPressed"]=="true" and L1["autoPressed"]=="true" and oku and L2["autoTour"] is True and L2["autoPressed"]=="true", {"inManifesto":{"autoTour":L1["autoTour"],"text":L1["aboutAutoText"],"pressed":L1["aboutAutoPressed"],"topPressed":L1["autoPressed"]},"afterClose":{"open":L2["aboutOpen"],"autoTour":L2["autoTour"],"topPressed":L2["autoPressed"],"hero":L2["key"]["hero"],"close":L2["key"]["aboutClose"],"title":L2["heroTitle"],"uiHidden":L2["uiHidden"]}})

    # ---- hide/show UI + reveal pill target ----
    pg.evaluate("() => document.activeElement && document.activeElement.blur && document.activeElement.blur()")
    pg.keyboard.press("h")
    okh, Lh=wait_for(pg, lambda s: s["uiHidden"] and s["key"]["uiReveal"]["vis"]=="visible" and s["key"]["uiReveal"]["op"]>0.9, 12, 0.3)
    ck("ui.hide_on_mobile", okh, {"uiHidden":Lh["uiHidden"],"reveal":Lh["key"]["uiReveal"]})
    rv=Lh["key"]["uiReveal"]
    ck("ui.reveal_pill_touch_target_ge44", bool(rv and rv["w"]>=44 and rv["h"]>=44), {"reveal":rv,"revealFont":rv["fs"] if rv else None,"text":"H · SHOW INTERFACE"})
    out["details"]["reveal_text_metrics"]=pg.evaluate("() => { const e=document.getElementById('uiReveal'), s=getComputedStyle(e); return {text:e.textContent, fs:s.fontSize, w:e.getBoundingClientRect().width, h:e.getBoundingClientRect().height}; }")
    pg.screenshot(path=str(SH / f"{label}-06-ui-hidden.png"))
    pg.tap("#uiReveal")
    okr, Lr=wait_for(pg, lambda s: (not s["uiHidden"]) and s["key"]["hero"]["vis"]=="visible" and s["key"]["hero"]["op"]>0.9, 12, 0.3)
    ck("ui.reveal_tap_restores", okr, {"uiHidden":Lr["uiHidden"],"hero":Lr["key"]["hero"]})

    errs_c=[c for c in cons if c["type"]=="error"]
    ck("console.clean", len(errs_c)==0 and len(errs)==0, {"console_errors":errs_c,"page_errors":errs,"requests":len(reqs)})
    out["console"]=cons; out["page_errors"]=errs; out["requests"]=reqs
    ctx.close(); browser.close()
    return out

if __name__=="__main__":
    srv, local = serve()
    res={}
    try:
        with sync_playwright() as p:
            res["portrait_live"]=run_flow(p, "https://aetherion.sohail-remote.top", "portrait-live", {"width":390,"height":844})
            (EV/"mobile_portrait.json").write_text(json.dumps(res["portrait_live"], indent=2, ensure_ascii=False))
            res["landscape_local"]=run_flow(p, local, "landscape-local", {"width":844,"height":390})
            (EV/"mobile_landscape.json").write_text(json.dumps(res["landscape_local"], indent=2, ensure_ascii=False))
    except Exception:
        traceback.print_exc()
    finally:
        srv.shutdown()
