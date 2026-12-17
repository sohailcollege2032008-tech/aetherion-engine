#!/usr/bin/env python3
"""Independent mobile, landscape, fallback, context-loss and local-repo smoke audit."""
import json, os, sys, time, traceback, threading, functools, http.server, socketserver
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
OUT = os.path.join(ROOT, 'review', 'technical')
SHOTS, DATA = os.path.join(OUT, 'screenshots'), os.path.join(OUT, 'data')
os.makedirs(SHOTS, exist_ok=True); os.makedirs(DATA, exist_ok=True)
ORIGIN = 'https://aetherion.sohail-remote.top'
URL = ORIGIN + '/?quality=low&adaptive=0'
ARGS = ['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist','--autoplay-policy=no-user-gesture-required','--disable-dev-shm-usage']
res = {'url': URL, 'started_at': time.strftime('%Y-%m-%d %H:%M:%S'), 'checks': {}, 'notes': {}, 'raw': {}}
def check(name, cond, note=''):
    ok = bool(cond); res['checks'][name] = ok
    if note != '': res['notes'][name] = note
    print(('PASS ' if ok else 'FAIL ') + name + ((' | ' + str(note)) if note != '' else ''), flush=True)
    return ok

def wait_frames(pg, n=1, timeout=60000):
    base = pg.evaluate('window.__AETHERION__.frameCount')
    pg.wait_for_function(f'window.__AETHERION__.frameCount >= {base + n}', timeout=timeout)

def mk_page(browser, w, h, dpr=2, touch=True, mobile=True):
    ctx = browser.new_context(viewport={'width':w,'height':h}, device_scale_factor=dpr, has_touch=touch, is_mobile=mobile, bypass_csp=True)
    pg = ctx.new_page()
    logs={'console':[], 'pageerrors':[], 'failed':[], 'requests':[]}
    pg.on('console', lambda m: logs['console'].append({'type':m.type,'text':m.text}))
    pg.on('pageerror', lambda e: logs['pageerrors'].append(str(e)))
    pg.on('requestfailed', lambda r: logs['failed'].append({'url':r.url,'failure':r.failure}))
    pg.on('request', lambda r: logs['requests'].append({'url':r.url,'type':r.resource_type}))
    return ctx, pg, logs

try:
  with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True, args=ARGS)

    # ===================== MOBILE 390x844 =====================
    ctx, pg, logs = mk_page(browser, 390, 844, dpr=2, touch=True, mobile=True)
    t0=time.time(); pg.goto(URL, wait_until='domcontentloaded', timeout=120000)
    pg.wait_for_function("document.body.classList.contains('is-ready')", timeout=180000)
    tready=round(time.time()-t0,2)
    pg.wait_for_timeout(2600); wait_frames(pg, 1)
    q = lambda pg, s: pg.evaluate("(s)=>{const e=document.querySelector(s); if(!e) return null; const r=e.getBoundingClientRect(), c=getComputedStyle(e); return {x:Math.round(r.left*10)/10,y:Math.round(r.top*10)/10,r:Math.round(r.right*10)/10,b:Math.round(r.bottom*10)/10,w:Math.round(r.width*10)/10,h:Math.round(r.height*10)/10,vis:c.visibility,disp:c.display,op:c.opacity,font:c.fontSize,color:c.color};}", s)
    mi = {s: q(pg, s) for s in ['#enterBtn','#skipBtn','.intro-title','.intro-sub','.intro-desc','.intro-actions','.intro-note','.intro-foot','.intro-top','.intro-sigil']}
    meta = pg.evaluate("({vw:innerWidth,vh:innerHeight,dpr:devicePixelRatio,scrollW:document.documentElement.scrollWidth,scrollH:document.documentElement.scrollHeight,innerW:innerWidth,bodyScrollW:document.body.scrollWidth,touch:'ontouchstart' in window,maxTouch:navigator.maxTouchPoints})")
    res['raw']['mobile_boot_s']=tready; res['raw']['mobile_intro_metrics']=mi; res['raw']['mobile_meta']=meta
    pg.screenshot(path=os.path.join(SHOTS, 'live-mobile-intro.png'))
    in_view = lambda r: r and r['x'] >= -0.5 and r['r'] <= meta['vw'] + 0.5 and r['y'] >= -0.5 and r['b'] <= meta['vh'] + 0.5
    check('mobile_intro_no_overflow_and_all_cta_in_view', meta['scrollW'] <= 390 and meta['vw'] == 390 and meta['vh'] == 844 and all(in_view(mi[s]) for s in ['#enterBtn','#skipBtn','.intro-title','.intro-desc','.intro-foot','.intro-top']), {'meta':meta, 'rects':{k:[v['x'],v['y'],v['r'],v['b']] for k,v in mi.items()}})
    check('mobile_intro_touch_targets_44px', mi['#enterBtn']['h'] >= 44 and mi['#skipBtn']['h'] >= 44, {'enter_h':mi['#enterBtn']['h'],'skip_h':mi['#skipBtn']['h']})
    check('mobile_intro_legibility_fonts', float(mi['.intro-desc']['font'].replace('px','')) >= 14 and float(mi['.intro-note']['font'].replace('px','')) >= 10, {'desc':mi['.intro-desc']['font'],'note':mi['.intro-note']['font'],'sub':mi['.intro-sub']['font'],'eyebrow_display':mi['.intro-top']['font']})
    pg.tap('#skipBtn')
    pg.wait_for_function("document.body.classList.contains('is-entered') && window.__AETHERION__.actIndex === 2", timeout=30000)
    pg.wait_for_function("parseFloat(getComputedStyle(document.getElementById('ui')).opacity) > 0.98", timeout=40000)
    wait_frames(pg, 1)
    pg.wait_for_timeout(400)
    ms = {s: q(pg, s) for s in ['.topbar','.brand','#soundBtn','#aboutBtn','#autoBtn','#fullscreenBtn','.hero','.hero-kicker','.hero-title','.hero-quote','.hero-meta','.telemetry','.core-marker','.deck','.timeline','.chapter[data-act="0"]','.chapter[data-act="4"]','#caption']}
    mstate = pg.evaluate("({act:window.__AETHERION__.actIndex,title:window.__AETHERION__.dom.heroTitle.textContent,audioAct:window.__AETHERION__.audio.act,audioStarted:window.__AETHERION__.audioStarted,ctxState:window.__AETHERION__.audio?._ctx?.state,scrollW:document.documentElement.scrollWidth,vw:innerWidth,vh:innerHeight,chapters:[...document.querySelectorAll('.chapter')].map(e=>{const r=e.getBoundingClientRect();return [Math.round(r.left),Math.round(r.right),Math.round(r.top),Math.round(r.bottom),getComputedStyle(e).minHeight]}), soundLabel:document.getElementById('soundBtn').getAttribute('aria-label')})")
    res['raw']['mobile_after_skip']={'metrics':ms,'state':mstate}
    pg.screenshot(path=os.path.join(SHOTS, 'live-mobile-orbit.png'))
    check('mobile_skip_enters_orbit_with_audio_running', mstate['act']==2 and mstate['title']=='Orbit' and mstate['audioAct']==2 and mstate['audioStarted'] and mstate['ctxState']=='running', {k:mstate[k] for k in ('act','title','audioAct','audioStarted','ctxState')})
    check('mobile_hud_no_horizontal_overflow_and_in_viewport', mstate['scrollW'] <= 390 and all(ms[s]['x'] >= -0.5 and ms[s]['r'] <= 390.5 and ms[s]['b'] <= 844.5 for s in ['.brand','#soundBtn','#aboutBtn','.hero-title','.hero-quote','.hero-meta','.timeline']), {'scrollW':mstate['scrollW'], 'brand':ms['.brand'], 'sound':ms['#soundBtn'], 'about':ms['#aboutBtn'], 'title':ms['.hero-title'], 'quote':ms['.hero-quote'], 'timeline':ms['.timeline']})
    check('mobile_hides_desktop_only_chrome', ms['.telemetry']['disp']=='none' and ms['.core-marker']['disp']=='none' and ms['#autoBtn']['disp']=='none' and ms['#fullscreenBtn']['disp']=='none', {'telemetry':ms['.telemetry']['disp'],'marker':ms['.core-marker']['disp'],'auto':ms['#autoBtn']['disp'],'fullscreen':ms['#fullscreenBtn']['disp']})
    check('mobile_titles_and_timeline_legible', float(ms['.hero-title']['font'].replace('px','')) >= 40 and ms['.chapter[data-act="0"]']['h'] >= 44 and all(0 <= c[0] and c[1] <= 390 for c in mstate['chapters']), {'title_font':ms['.hero-title']['font'],'quote_font':ms['.hero-quote']['font'],'chapters':mstate['chapters']})
    check('mobile_topbar_controls_44px_touch_font', ms['#soundBtn']['h'] >= 44 and ms['#aboutBtn']['h'] >= 44 and float(ms['#soundBtn']['font'].replace('px','')) >= 11, {'sound':[ms['#soundBtn']['w'],ms['#soundBtn']['h'],ms['#soundBtn']['font']], 'about':[ms['#aboutBtn']['w'],ms['#aboutBtn']['h'],ms['#aboutBtn']['font']], 'brand':[ms['.brand']['w'],ms['.brand']['h']]})

    # Touch drag via CDP
    cdp = ctx.new_cdp_session(pg)
    y0 = pg.evaluate("({uYaw:window.__AETHERION__.userYaw,uPitch:window.__AETHERION__.userPitch})")
    cdp.send('Input.dispatchTouchEvent', {'type':'touchStart','touchPoints':[{'x':210,'y':560,'id':1,'radiusX':5,'radiusY':5,'force':1}]})
    for i,(x,y) in enumerate([(230,565),(255,570),(280,575),(300,580)]):
        cdp.send('Input.dispatchTouchEvent', {'type':'touchMove','touchPoints':[{'x':x,'y':y,'id':1,'radiusX':5,'radiusY':5,'force':1}]})
        pg.wait_for_timeout(60)
    cdp.send('Input.dispatchTouchEvent', {'type':'touchEnd','touchPoints':[]})
    pg.wait_for_timeout(150)
    y1 = pg.evaluate("({uYaw:window.__AETHERION__.userYaw,uPitch:window.__AETHERION__.userPitch,dragging:document.body.classList.contains('is-dragging'),pointers:window.__AETHERION__.pointers.size})")
    res['raw']['mobile_touch_drag']={'before':y0,'after':y1}
    check('mobile_one_finger_touch_drag_orbits', abs(y1['uYaw']-y0['uYaw']) > 0.2 and abs(y1['uPitch']-y0['uPitch']) > 0.02 and not y1['dragging'], {'before':y0,'after':y1})
    # reset view then tap empty canvas for surge
    pg.evaluate("window.__AETHERION__.resetView()")
    w0 = pg.evaluate("window.__AETHERION__.waves.length")
    pg.touchscreen.tap(195, 560)
    pg.wait_for_timeout(100)
    sur = pg.evaluate("({surge:window.__AETHERION__.surge,waves:window.__AETHERION__.waves.length,cls:document.body.classList.contains('is-surging')})")
    check('mobile_tap_canvas_triggers_surge', sur['surge'] >= 0.99 and sur['waves'] > w0 and sur['cls'], sur)
    # timeline tap to act 5
    pg.tap('.chapter[data-act="4"]')
    pg.wait_for_function('window.__AETHERION__.actIndex === 4', timeout=15000)
    pg.wait_for_timeout(300)
    pg.evaluate("window.__AETHERION__.actTime = 2.45")
    wait_frames(pg, 1, timeout=30000)
    pg.wait_for_function("document.getElementById('caption').classList.contains('is-visible') && parseFloat(getComputedStyle(document.getElementById('caption')).opacity) > 0.95", timeout=15000)
    pg.wait_for_timeout(300)
    mc = {s: q(pg, s) for s in ['#caption','.caption-text','.caption-label','.timeline','.chapter[data-act="0"]','.chapter[data-act="4"]']}
    mcap = pg.evaluate("({act:window.__AETHERION__.actIndex,title:window.__AETHERION__.dom.heroTitle.textContent,text:document.getElementById('captionText').textContent,label:document.getElementById('captionLabel').textContent})")
    res['raw']['mobile_caption']={'metrics':mc,'state':mcap}
    pg.screenshot(path=os.path.join(SHOTS, 'live-mobile-eternity-caption.png'))
    check('mobile_eternity_visible_and_timeline_tap_works', mcap['act']==4 and mcap['title']=='Eternity' and mcap['text']=='“Made of nothing. Built to be remembered.”', mcap)
    check('mobile_caption_fits_viewport_above_timeline', mc['#caption']['x'] >= 0 and mc['#caption']['r'] <= 390 and mc['#caption']['y'] > 300 and mc['#caption']['b'] <= mc['.chapter[data-act="0"]']['y'] + 0.5 and float(mc['.caption-text']['font'].replace('px','')) >= 18, {'caption':mc['#caption'],'text_font':mc['.caption-text']['font'],'chapter0':mc['.chapter[data-act="0"]']})
    # mobile manifesto
    pg.tap('#aboutBtn')
    pg.wait_for_function('window.__AETHERION__.aboutOpen === true', timeout=5000)
    pg.wait_for_function("getComputedStyle(document.querySelector('.about-panel')).transform === 'matrix(1, 0, 0, 1, 0, 0)'", timeout=30000)
    pg.wait_for_timeout(250)
    ma = pg.evaluate("(() => { const a=document.getElementById('about'), p=document.querySelector('.about-panel'), r=p.getBoundingClientRect(), c=document.getElementById('aboutClose').getBoundingClientRect(); return {panel:[r.left,r.top,r.right,r.bottom], close:[c.left,c.top,c.right,c.bottom], scroll:[p.scrollTop,p.scrollHeight,p.clientHeight], panelScrollW:p.scrollWidth, panelClientW:p.clientWidth, docScrollW:document.documentElement.scrollWidth, stats:[...document.querySelectorAll('.about-stats b')].map(e=>e.textContent), active:document.activeElement.id, titleFont:getComputedStyle(document.querySelector('.about-title')).fontSize}; })()")
    res['raw']['mobile_manifesto']=ma
    pg.screenshot(path=os.path.join(SHOTS, 'live-mobile-manifesto.png'))
    check('mobile_manifesto_fullwidth_visible_scrollable', ma['panel']==[0,0,390,844] and ma['close'][2] <= 390 and ma['close'][3] > 0 and ma['scroll'][1] > ma['scroll'][2] and ma['panelScrollW'] <= ma['panelClientW'] and ma['active']=='aboutClose' and ma['stats']==['14','9,320','150','0'], ma)
    pg.evaluate("document.querySelector('.about-panel').scrollTop = document.querySelector('.about-panel').scrollHeight")
    pg.wait_for_timeout(200)
    pg.tap('#aboutClose')
    pg.wait_for_function('window.__AETHERION__.aboutOpen === false', timeout=5000)
    check('mobile_manifesto_close_button_tap_works', True, 'closed')
    res['raw']['mobile_console']={'errors':[c for c in logs['console'] if c['type']=='error'],'pageerrors':logs['pageerrors'],'failed':logs['failed'],'requests':sorted(set(urlparse(r['url']).path for r in logs['requests'])),'total_requests':len(logs['requests']),'types':{t:sum(1 for r in logs['requests'] if r['type']==t) for t in sorted(set(r['type'] for r in logs['requests']))}}
    check('mobile_no_console_or_page_errors', len([c for c in logs['console'] if c['type']=='error'])==0 and len(logs['pageerrors'])==0 and len(logs['failed'])==0, res['raw']['mobile_console'])
    check('mobile_requests_same_origin_only', all(r['url'].startswith(ORIGIN+'/') for r in logs['requests']), res['raw']['mobile_console']['types'])
    ctx.close()

    # ===================== LANDSCAPE 844x390 =====================
    ctx, pg, logs = mk_page(browser, 844, 390, dpr=2, touch=True, mobile=True)
    pg.goto(URL, wait_until='domcontentloaded', timeout=120000)
    pg.wait_for_function("document.body.classList.contains('is-ready')", timeout=180000)
    pg.wait_for_timeout(2600); wait_frames(pg,1)
    li = {s: q(pg, s) for s in ['#enterBtn','#skipBtn','.intro-title','.intro-sub','.intro-desc','.intro-note','.intro-foot','.intro-top','.intro-sigil','.intro-credit']}
    lm = pg.evaluate("({vw:innerWidth,vh:innerHeight,scrollW:document.documentElement.scrollWidth,scrollH:document.documentElement.scrollHeight})")
    res['raw']['landscape_intro']={'metrics':li,'meta':lm}
    pg.screenshot(path=os.path.join(SHOTS, 'live-landscape-intro.png'))
    check('landscape_intro_fits_without_overflow', lm['vw']==844 and lm['vh']==390 and lm['scrollW'] <= 844 and li['#enterBtn']['disp']!='none' and li['#enterBtn']['b'] <= 390 and li['#enterBtn']['r'] <= 844 and li['#skipBtn']['b'] <= 390 and li['.intro-title']['b'] <= 390 and li['.intro-title']['y'] >= 0, {'meta':lm,'enter':li['#enterBtn'],'skip':li['#skipBtn'],'title':li['.intro-title'],'actions_disp':getattr(pg,'x',None)})
    pg.tap('#enterBtn')
    pg.wait_for_function("document.body.classList.contains('is-entered') && window.__AETHERION__.actIndex === 0", timeout=30000)
    pg.wait_for_function("parseFloat(getComputedStyle(document.getElementById('ui')).opacity) > 0.98", timeout=40000)
    wait_frames(pg,1); pg.wait_for_timeout(400)
    ls = {s: q(pg, s) for s in ['.topbar','.brand','#soundBtn','#autoBtn','#aboutBtn','#fullscreenBtn','.hero','.hero-kicker','.hero-title','.hero-quote','.hero-meta','.telemetry','.core-marker','.deck','.deck-top','.timeline','.hint-right','#caption']}
    lstate = pg.evaluate("({act:window.__AETHERION__.actIndex,title:window.__AETHERION__.dom.heroTitle.textContent,audioAct:window.__AETHERION__.audio.act,scrollW:document.documentElement.scrollWidth,vw:innerWidth,vh:innerHeight,ctx:window.__AETHERION__.audio?._ctx?.state,chapters:[...document.querySelectorAll('.chapter')].map(e=>{const r=e.getBoundingClientRect();return [Math.round(r.left),Math.round(r.top),Math.round(r.right),Math.round(r.bottom)]})})")
    res['raw']['landscape_after_enter']={'metrics':ls,'state':lstate}
    pg.screenshot(path=os.path.join(SHOTS, 'live-landscape-act1.png'))
    check('landscape_hud_fits_without_overflow', lstate['scrollW'] <= 844 and all(ls[s]['x'] >= -0.5 and ls[s]['r'] <= 844.5 for s in ['.brand','#soundBtn','#aboutBtn','.hero-title','.deck','.timeline']) and ls['.hero-title']['b'] <= ls['.deck']['y'] + 1 and ls['.deck']['b'] <= 390.5, {'title':ls['.hero-title'],'deck':ls['.deck'],'timeline':ls['.timeline'],'brand':ls['.brand'],'sound':ls['#soundBtn'],'about':ls['#aboutBtn'],'chapters':lstate['chapters']})
    check('landscape_hides_secondary_controls_and_keeps_sound_manifesto', ls['#autoBtn']['disp']=='none' and ls['#fullscreenBtn']['disp']=='none' and ls['#soundBtn']['disp']!='none' and ls['#aboutBtn']['disp']!='none' and ls['.telemetry']['disp']=='none', {'auto':ls['#autoBtn']['disp'],'full':ls['#fullscreenBtn']['disp'],'sound':ls['#soundBtn']['disp'],'about':ls['#aboutBtn']['disp'],'telemetry':ls['.telemetry']['disp']})
    # caption in landscape
    pg.evaluate("window.__AETHERION__.actTime = 2.45")
    wait_frames(pg,1,timeout=30000)
    pg.wait_for_function("document.getElementById('caption').classList.contains('is-visible') && parseFloat(getComputedStyle(document.getElementById('caption')).opacity) > 0.95", timeout=15000)
    pg.wait_for_timeout(300)
    lc = {s: q(pg, s) for s in ['#caption','.caption-text','.timeline','.deck','.hero-title']}
    lcap = pg.evaluate("({act:window.__AETHERION__.actIndex,text:document.getElementById('captionText').textContent,label:document.getElementById('captionLabel').textContent})")
    res['raw']['landscape_caption']={'metrics':lc,'state':lcap}
    pg.screenshot(path=os.path.join(SHOTS, 'live-landscape-caption.png'))
    check('landscape_caption_visible_fits_above_deck', lcap['text']=='“Before the first light, there was the engine.”' and lc['#caption']['x'] >= 0 and lc['#caption']['r'] <= 844 and lc['#caption']['b'] <= lc['.deck']['y'] + 1 and lc['#caption']['y'] > lc['.hero-title']['b'] and float(lc['.caption-text']['font'].replace('px','')) >= 15, {'caption':lc['#caption'],'text_font':lc['.caption-text']['font'],'deck':lc['.deck']['y'],'title':lc['.hero-title']})
    check('landscape_no_console_or_page_errors', len([c for c in logs['console'] if c['type']=='error'])==0 and len(logs['pageerrors'])==0 and len(logs['failed'])==0, {'errors':[c for c in logs['console'] if c['type']=='error'],'pageerrors':logs['pageerrors']})
    ctx.close()

    # ===================== FALLBACK: NO WEBGL2 =====================
    ctx = browser.new_context(viewport={'width':1280,'height':720}, device_scale_factor=1, bypass_csp=True)
    pg = ctx.new_page(); fcon=[]; fpe=[]; pg.on('console', lambda m: fcon.append({'type':m.type,'text':m.text})); pg.on('pageerror', lambda e: fpe.append(str(e)))
    pg.add_init_script("""(() => { const orig = HTMLCanvasElement.prototype.getContext; HTMLCanvasElement.prototype.getContext = function(type, ...args) { if (type === 'webgl2' || type === 'webgl' || type === 'experimental-webgl') return null; return orig.call(this, type, ...args); }; })();""")
    pg.goto(URL, wait_until='load', timeout=120000); pg.wait_for_timeout(1200)
    fb = pg.evaluate("(() => { const f=document.getElementById('fallback'), r=f.getBoundingClientRect(); return {body:document.body.className, hidden:f.hidden, display:getComputedStyle(f).display, visibility:getComputedStyle(f).visibility, heading:f.querySelector('h2').textContent, text:f.querySelector('p').textContent, detail:document.getElementById('fallbackDetail').textContent, rect:[r.left,r.top,r.right,r.bottom], scrollW:document.documentElement.scrollWidth, introDisp:getComputedStyle(document.getElementById('intro')).display, bootDisp:getComputedStyle(document.getElementById('boot')).display, uiDisp:getComputedStyle(document.getElementById('ui')).display, hasGl:!!(window.__AETHERION__ && window.__AETHERION__.gl), htmlClass:document.documentElement.className}; })()")
    res['raw']['fallback_no_webgl']={'state':fb,'console':fcon,'pageerrors':fpe}
    pg.screenshot(path=os.path.join(SHOTS, 'live-fallback-no-webgl2.png'))
    check('fallback_shown_when_webgl2_unavailable', ('is-fallback' in fb['body']) and ('is-ready' in fb['body']) and fb['hidden'] is False and fb['display']=='flex' and fb['visibility']=='visible' and 'WebGL2' in fb['heading'] and 'WebGL2 is not available' in fb['detail'], fb)
    check('fallback_hides_intro_boot_ui_and_fits', fb['introDisp']=='none' and fb['bootDisp']=='none' and fb['uiDisp']=='none' and fb['scrollW'] <= 1280 and fb['rect']==[0,0,1280,720], {k:fb[k] for k in ('introDisp','bootDisp','uiDisp','scrollW','rect')})
    check('fallback_no_webgl_console_clean', len([c for c in fcon if c['type']=='error'])==0 and len(fpe)==0, {'console':fcon,'pageerrors':fpe})
    ctx.close()

    # ===================== FALLBACK: SIMULATED SHADER COMPILE FAILURE =====================
    ctx = browser.new_context(viewport={'width':1280,'height':720}, device_scale_factor=1, bypass_csp=True)
    pg = ctx.new_page(); scon=[]; spe=[]; pg.on('console', lambda m: scon.append({'type':m.type,'text':m.text})); pg.on('pageerror', lambda e: spe.append(str(e)))
    pg.add_init_script("""(() => { const P = WebGL2RenderingContext.prototype; const orig = P.getShaderParameter; P.getShaderParameter = function(sh, pname) { if (pname === this.COMPILE_STATUS) return false; return orig.call(this, sh, pname); }; P.getShaderInfoLog = function() { return 'simulated shader compile failure'; }; })();""")
    pg.goto(URL, wait_until='load', timeout=120000)
    pg.wait_for_function("document.body.classList.contains('is-fallback')", timeout=30000); pg.wait_for_timeout(500)
    sfb = pg.evaluate("(() => { const f=document.getElementById('fallback'); return {body:document.body.className, display:getComputedStyle(f).display, detail:document.getElementById('fallbackDetail').textContent, introDisp:getComputedStyle(document.getElementById('intro')).display, bootVis:getComputedStyle(document.getElementById('boot')).visibility, toast:document.getElementById('toast').textContent}; })()")
    res['raw']['fallback_shader_failure']={'state':sfb,'console':scon,'pageerrors':spe}
    pg.screenshot(path=os.path.join(SHOTS, 'live-fallback-shader-error.png'))
    check('shader_compile_failure_route_to_fallback_with_message', ('is-fallback' in sfb['body']) and sfb['display']=='flex' and 'simulated shader compile failure' in sfb['detail'] and sfb['introDisp']=='none' and len(spe)==0, sfb)
    check('shader_compile_failure_is_logged_to_console', any(c['type']=='error' and 'GL init failed' in c['text'] for c in scon), scon)
    ctx.close()

    # ===================== WEBGL CONTEXT LOSS HANDLER =====================
    ctx = browser.new_context(viewport={'width':1280,'height':720}, device_scale_factor=1, bypass_csp=True)
    pg = ctx.new_page(); clogs=[]; cperr=[]; pg.on('console', lambda m: clogs.append({'type':m.type,'text':m.text})); pg.on('pageerror', lambda e: cperr.append(str(e)))
    pg.goto(URL, wait_until='domcontentloaded', timeout=120000); pg.wait_for_function("document.body.classList.contains('is-ready')", timeout=180000)
    pg.click('#enterBtn'); pg.wait_for_function('window.__AETHERION__.attract === false', timeout=10000); wait_frames(pg,1,timeout=60000)
    ev = pg.evaluate("(() => { const a=window.__AETHERION__; const ev=new Event('webglcontextlost',{cancelable:true}); const dispatch=document.getElementById('gl').dispatchEvent(ev); return {dispatch, defaultPrevented:ev.defaultPrevented, contextLost:a.contextLost, toast:document.getElementById('toast').textContent, toastVisible:document.getElementById('toast').classList.contains('is-visible')}; })()")
    fc0 = pg.evaluate('window.__AETHERION__.frameCount'); pg.wait_for_timeout(1500); fc1 = pg.evaluate('window.__AETHERION__.frameCount')
    res['raw']['context_loss']={'event':ev,'frame_delta_after_loss':fc1-fc0,'console':clogs,'pageerrors':cperr}
    check('webgl_context_loss_flagged_and_toast_shown', ev['defaultPrevented'] and ev['contextLost'] and 'GRAPHICS CONTEXT LOST' in ev['toast'] and ev['toastVisible'], ev)
    check('rendering_paused_after_context_loss_no_errors', fc1 == fc0 and len([c for c in clogs if c['type']=='error'])==0 and len(cperr)==0, {'frame_delta':fc1-fc0,'pageerrors':cperr})
    ctx.close()

    # ===================== LOCAL REPO SMOKE =====================
    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    socketserver.TCPServer.allow_reuse_address = True
    handler = functools.partial(Quiet, directory=ROOT)
    srv = socketserver.ThreadingTCPServer(('127.0.0.1', 0), handler)
    port = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    local_url = f'http://127.0.0.1:{port}/index.html?quality=low&adaptive=0'
    ctx, pg, logs = mk_page(browser, 1280, 720, dpr=1, touch=False, mobile=False)
    t0=time.time(); pg.goto(local_url, wait_until='domcontentloaded', timeout=120000)
    pg.wait_for_function("document.body.classList.contains('is-ready')", timeout=180000)
    lt = time.time()-t0
    pg.click('#enterBtn'); pg.wait_for_function("document.body.classList.contains('is-entered') && window.__AETHERION__.audioStarted", timeout=20000)
    pg.wait_for_timeout(1800)
    lv = pg.evaluate("(() => { const a=window.__AETHERION__, l=a.audio.getLevels(); return {state:a.audio._ctx?.state, level:l.level,bass:l.bass,bins:Math.max(...l.bins),act:a.actIndex,title:a.dom.heroTitle.textContent}; })()")
    pg.keyboard.press('3'); pg.wait_for_function('window.__AETHERION__.actIndex === 2', timeout=10000); pg.wait_for_timeout(300)
    pg.evaluate('window.__AETHERION__.actTime = 2.45'); wait_frames(pg,1,timeout=60000)
    lt2 = pg.evaluate("({act:window.__AETHERION__.actIndex,title:window.__AETHERION__.dom.heroTitle.textContent,audioAct:window.__AETHERION__.audio.act,caption:window.__AETHERION__.dom.captionText.textContent,captionVisible:window.__AETHERION__.captionVisible})")
    pg.screenshot(path=os.path.join(SHOTS, 'local-desktop-orbit.png'))
    loc = {'local_url':local_url,'ready_s':round(lt,2),'audio':lv,'orbit':lt2,'requests':[urlparse(r['url']).path for r in logs['requests']],'console_errors':[c for c in logs['console'] if c['type']=='error'],'pageerrors':logs['pageerrors'],'failed':logs['failed']}
    res['raw']['local_smoke']=loc
    check('local_repo_boots_enters_audio_and_acts', lv['state']=='running' and lv['level']>0.01 and lv['bins']>10 and lt2['act']==2 and lt2['title']=='Orbit' and lt2['audioAct']==2 and lt2['captionVisible'] and lt2['caption']=='“Every orbit bends the shape of time.”', loc)
    check('local_repo_requests_same_origin_only', all(r['url'].startswith(f'http://127.0.0.1:{port}/') for r in logs['requests']) and len(logs['requests']) >= 10, sorted(set(urlparse(r['url']).path for r in logs['requests'])))
    check('local_repo_no_console_or_page_errors', len(loc['console_errors'])==0 and len(loc['pageerrors'])==0 and len(loc['failed'])==0, {'console_errors':loc['console_errors'],'pageerrors':loc['pageerrors'],'failed':loc['failed']})
    ctx.close(); srv.shutdown(); srv.server_close()
    browser.close()

except Exception:
    res['fatal_error'] = traceback.format_exc(); print(res['fatal_error'], flush=True)

res['summary'] = {'passed': sum(1 for v in res['checks'].values() if v), 'total': len(res['checks']), 'failed': [k for k,v in res['checks'].items() if not v]}
res['finished_at'] = time.strftime('%Y-%m-%d %H:%M:%S')
with open(os.path.join(DATA, 'multi_audit.json'), 'w') as fh: json.dump(res, fh, indent=2, ensure_ascii=False)
print('\nSUMMARY:', res['summary'], flush=True)
