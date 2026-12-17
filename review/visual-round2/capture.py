#!/usr/bin/env python3
"""Independent visual round-2 capture for ÆTHERION (live build). Writes only under review/visual-round2/."""
import json, os, time, sys, traceback
from playwright.sync_api import sync_playwright

BASE = "https://aetherion.sohail-remote.top/"
HIGH = BASE + "?quality=high&adaptive=0&dbg=snap"
ARGS = [
    '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader',
    '--ignore-gpu-blocklist', '--autoplay-policy=no-user-gesture-required',
]
OUT = os.path.dirname(os.path.abspath(__file__))
SHOTS = os.path.join(OUT, 'shots')
LOG = open(os.path.join(OUT, 'capture.log'), 'w')
REPORT = {'shots': {}, 'env': {}}

def log(*a):
    s = ' '.join(str(x) for x in a)
    print(s, flush=True)
    LOG.write(s + '\n'); LOG.flush()

def info(page, label=''):
    js = r"""() => {
      const a = window.__AETHERION__;
      const vis = (el) => { if (!el) return null; const cs=getComputedStyle(el); const r=el.getBoundingClientRect();
        return {x:+r.x.toFixed(1),y:+r.y.toFixed(1),w:+r.width.toFixed(1),h:+r.height.toFixed(1),
                opacity:cs.opacity,display:cs.display,visibility:cs.visibility,fontSize:cs.fontSize,
                color:cs.color, letterSpacing:cs.letterSpacing, lineHeight:cs.lineHeight}; };
      const q = (s) => vis(document.querySelector(s));
      return {
        quality: a ? a.quality : null, softwareGL: a ? a.softwareGL : null, renderer: a ? a.glRenderer : null,
        frame: a ? a.frameCount : null, fpsAvg: a ? +a.fpsAvg.toFixed(2) : null,
        renderScale: a ? a.renderScale : null, sceneW: a ? a.sceneW : null, sceneH: a ? a.sceneH : null,
        actIndex: a ? a.actIndex : null, actTime: a ? +a.actTime.toFixed(2) : null,
        attract: a ? a.attract : null, autoTour: a ? a.autoTour : null, aboutOpen: a ? a.aboutOpen : null,
        surge: a ? +a.surge.toFixed(3) : null, flash: a ? +a.flash.toFixed(3) : null,
        paused: a ? a.paused : null, reducedMotion: a ? a.reducedMotion : null,
        body: document.body.className, title: document.title,
        viewport: {w: innerWidth, h: innerHeight, dpr: devicePixelRatio, sw: document.documentElement.scrollWidth, sh: document.documentElement.scrollHeight},
        uiOp: q('#ui')?.opacity, introOp: q('#intro')?.opacity, heroTitle: q('#heroTitle'), introTitle: q('#introTitle'),
        els: {
          brand: q('.brand'), brandLink: q('#brandLink'), topStatus: q('.top-status'), controls: q('.controls'),
          soundBtn: q('#soundBtn'), autoBtn: q('#autoBtn'), aboutBtn: q('#aboutBtn'), fsBtn: q('#fullscreenBtn'),
          hero: q('.hero'), kicker: q('.hero-kicker'), quote: q('.hero-quote'), meta: q('.hero-meta'),
          telemetry: q('.telemetry'), marker: q('#coreMarker'), caption: q('#caption'), captionText: q('#captionText'),
          captionLabel: q('#captionLabel'), deck: q('.deck'), deckTop: q('.deck-top'), timeline: q('#timeline'),
          chapterActive: q('.chapter.is-active'), introCenter: q('.intro-center'), introDesc: q('.intro-desc'),
          introActions: q('.intro-actions'), enterBtn: q('#enterBtn'), skipBtn: q('#skipBtn'), introNote: q('.intro-note'),
          introFoot: q('.intro-foot'), introTop: q('.intro-top'), aboutPanel: q('.about-panel'), aboutTop: q('.about-top'),
          aboutTitle: q('.about-title'), aboutLead: q('.about-lead'),
          cursorDot: q('#cursorDot'), cursorRing: q('#cursorRing'), uiReveal: q('#uiReveal')
        }
      };
    }"""
    return page.evaluate(js)

def frames(page, n=2):
    page.evaluate("""(n) => new Promise(res => { let i=0; const f=()=>{ if (++i>=n) res(); else requestAnimationFrame(f); }; requestAnimationFrame(f); })""", n)

def shot(page, name, wait_extra=0.0):
    path = os.path.join(SHOTS, name + '.png')
    t0 = time.time()
    if wait_extra: time.sleep(wait_extra)
    st = info(page)
    page.screenshot(path=path, timeout=240000)
    dur = round(time.time() - t0, 2)
    st['shotPath'] = os.path.relpath(path, OUT)
    st['shotSeconds'] = dur
    REPORT['shots'][name] = st
    log(f'[shot] {name} {dur}s frame={st.get("frame")} fps={st.get("fpsAvg")} act={st.get("actIndex")} t={st.get("actTime")} ui={st.get("uiOp")} titleOp={None if not st.get("heroTitle") else st["heroTitle"]["opacity"]} cap={None if not st.get("els",{}).get("caption") else st["els"]["caption"]["opacity"]} surge={st.get("surge")}')
    return st

def new_page(browser, w, h, dpr=1, mobile=False):
    ctx = browser.new_context(
        viewport={'width': w, 'height': h}, device_scale_factor=dpr,
        is_mobile=bool(mobile), has_touch=bool(mobile),
        reduced_motion='no-preference',
    )
    page = ctx.new_page()
    page.set_default_timeout(240000)
    page.on('console', lambda m: log('  [console]', m.type, m.text[:240]) if m.type in ('error','warning') else None)
    page.on('pageerror', lambda e: log('  [pageerror]', str(e)[:400]))
    return ctx, page

def goto_ready(page, url):
    t0 = time.time()
    page.goto(url, wait_until='domcontentloaded', timeout=240000)
    page.wait_for_function("document.body.classList.contains('is-ready') && !!window.__AETHERION__ && window.__AETHERION__.ready === true", timeout=240000)
    log('  ready in', round(time.time()-t0, 2), 's')
    page.wait_for_function("getComputedStyle(document.getElementById('introTitle')).opacity > 0.985 && getComputedStyle(document.querySelector('.intro-foot')).opacity > 0.985", timeout=60000)
    time.sleep(0.5)

def enter_and_wait(page):
    page.locator('#enterBtn').click(timeout=60000)
    page.wait_for_function("getComputedStyle(document.getElementById('ui')).opacity > 0.99 && document.body.classList.contains('is-entered')", timeout=60000)
    frames(page, 2)
    # Deterministic stills: keep the HUD out of its 12s idle-dim state (real behaviour is captured separately).
    try:
        page.evaluate("() => { const a=window.__AETHERION__; a.idleMs = 1e9; a.noteActivity(); }")
    except Exception:
        pass
    # Park the custom cursor at the bottom-right edge so it doesn't sit over hero copy in stills.
    try:
        if page.evaluate("() => window.__AETHERION__ && window.__AETHERION__.finePointer"):
            page.mouse.move(1432, 888)
    except Exception:
        pass

def set_act(page, idx, t, clear_caption_wait=False):
    page.evaluate("""([i, t]) => {
      const a = window.__AETHERION__;
      a.autoTour = false; a.aboutOpen = false;
      a.userYaw = 0; a.userPitch = 0; a.userZoom = 1; a.inertiaYaw = 0; a.inertiaPitch = 0;
      a.ringT = 0;
      a.setAct(i, {syncAudio:false, surge:false, atTime:t});
      a.surge = 0; a.flash = 0; a.waves = []; a.autoTour = false;
      a.autoYaw = 0;
    }""", [idx, t])
    # run 2 frames so snap mood/camera is applied to GL and DOM
    frames(page, 2)
    page.wait_for_function("getComputedStyle(document.getElementById('ui')).opacity > 0.99 && getComputedStyle(document.getElementById('heroTitle')).opacity > 0.985", timeout=30000)
    time.sleep(0.25)

def open_manifesto(page):
    b = page.locator('#aboutBtn')
    b.click(timeout=60000)
    page.wait_for_function("document.getElementById('about').classList.contains('is-open') && getComputedStyle(document.querySelector('.about-backdrop')).opacity > 0.97", timeout=30000)
    page.wait_for_function("() => { const r=document.querySelector('.about-panel').getBoundingClientRect(); return Math.abs(r.right - innerWidth) < 1.5; }", timeout=30000)
    time.sleep(0.35)

def close_manifesto(page):
    page.locator('#aboutClose').click(timeout=30000)
    page.wait_for_function("!document.getElementById('about').classList.contains('is-open')", timeout=30000)
    time.sleep(0.4)

def desktop_high(browser):
    log('== DESKTOP 1440x900 DPR1 HIGH dbg=snap ==')
    ctx, page = new_page(browser, 1440, 900, 1, False)
    goto_ready(page, HIGH)
    shot(page, 'desktop-intro')

    # hover primary CTA — cursor + hover state
    box = page.locator('#enterBtn').bounding_box()
    if box:
        page.mouse.move(box['x'] + box['width']*0.55, box['y'] + box['height']*0.5)
        time.sleep(0.55); frames(page, 1)
        shot(page, 'desktop-intro-hover-cta')

    enter_and_wait(page)
    acts = [(0, 'genesis', 'Genesis'), (1, 'awakening', 'Awakening'), (2, 'orbit', 'Orbit'), (3, 'rift', 'Rift'), (4, 'eternity', 'Eternity')]
    for i, slug, title in acts:
        set_act(page, i, 10.0)
        shot(page, f'desktop-act{i+1}-{slug}')

    # Orbit caption moment at actTime 3.3
    set_act(page, 2, 3.3)
    page.wait_for_function("document.getElementById('caption').classList.contains('is-visible') && parseFloat(getComputedStyle(document.getElementById('caption')).opacity) > 0.95", timeout=30000)
    time.sleep(0.2); frames(page, 1)
    shot(page, 'desktop-caption-orbit')

    # Surge moment on Orbit
    set_act(page, 2, 10.0)
    page.evaluate("""() => { const a=window.__AETHERION__; a.doSurge(); }""")
    frames(page, 1)
    shot(page, 'desktop-surge-orbit', wait_extra=0.05)

    # Cursor over a HUD control (hover state)
    set_act(page, 2, 10.0)
    bb = page.locator('#aboutBtn').bounding_box()
    if bb: page.mouse.move(bb['x'] + bb['width']*0.5, bb['y'] + bb['height']*0.5)
    time.sleep(0.5); frames(page, 2)
    shot(page, 'desktop-hover-control')

    # Manifesto top and bottom
    open_manifesto(page)
    shot(page, 'desktop-manifesto-top')
    page.evaluate("() => { const p=document.querySelector('.about-panel'); p.scrollTop = p.scrollHeight; }")
    time.sleep(0.5)
    shot(page, 'desktop-manifesto-bottom')
    REPORT['shots']['desktop-manifesto-top']['aboutScroll'] = page.evaluate("() => { const p=document.querySelector('.about-panel'); return {top:p.scrollTop, h:p.scrollHeight, ch:p.clientHeight}; }")
    log('about scroll', REPORT['shots']['desktop-manifesto-top']['aboutScroll'])
    ctx.close()

def live_default(browser):
    log('== LIVE DEFAULT INTRO 1440x900 (no query) ==')
    ctx, page = new_page(browser, 1440, 900, 1, False)
    goto_ready(page, BASE)
    time.sleep(0.6)
    shot(page, 'live-default-intro')
    ctx.close()

def reduced_motion(browser):
    log('== REDUCED MOTION 1440x900 (high, no snap) ==')
    ctx = browser.new_context(viewport={'width':1440,'height':900}, device_scale_factor=1, reduced_motion='reduce')
    page = ctx.new_page(); page.set_default_timeout(240000)
    page.on('pageerror', lambda e: log('  [pageerror]', str(e)[:400]))
    page.goto(HIGH, wait_until='domcontentloaded', timeout=240000)
    page.wait_for_function("document.body.classList.contains('is-ready') && !!window.__AETHERION__ && window.__AETHERION__.ready === true", timeout=240000)
    time.sleep(0.6)
    st = info(page)
    REPORT['shots']['reduced-motion-base'] = st
    log('  reduced base autoTour=', st['autoTour'], 'reducedMotion=', st['reducedMotion'], 'introTitle=', st['introTitle'])
    page.locator('#skipBtn').click(timeout=60000)
    page.wait_for_function("getComputedStyle(document.getElementById('ui')).opacity > 0.99", timeout=60000)
    frames(page, 2)
    page.evaluate("() => { const a=window.__AETHERION__; a.idleMs = 1e9; a.noteActivity(); }")
    time.sleep(0.4)
    shot(page, 'desktop-reduced-motion-orbit')
    # check animations / transitions on swapped hero
    r = page.evaluate("""() => { const cs=getComputedStyle(document.querySelector('.hero-title')); const c2=getComputedStyle(document.querySelector('.btn-primary')); return {heroTitleAnim: cs.animationName, heroTitleDur: cs.animationDuration, ctaBeforeDisplay:getComputedStyle(document.querySelector('.btn-primary'),'::before').display, autoTour: window.__AETHERION__.autoTour}; }""")
    REPORT['reducedMotionChecks'] = r
    log('  reduced checks', r)
    ctx.close()

def mobile_high(browser):
    log('== MOBILE 390x844 DPR2 high dbg=snap ==')
    ctx, page = new_page(browser, 390, 844, 2, True)
    goto_ready(page, HIGH)
    shot(page, 'mobile-intro')

    # hover irrelevant on touch; enter
    enter_and_wait(page)
    set_act(page, 2, 10.0)
    shot(page, 'mobile-orbit')

    set_act(page, 2, 3.3)
    page.wait_for_function("document.getElementById('caption').classList.contains('is-visible') && parseFloat(getComputedStyle(document.getElementById('caption')).opacity) > 0.95", timeout=30000)
    time.sleep(0.2); frames(page, 1)
    shot(page, 'mobile-caption-orbit')

    open_manifesto(page)
    shot(page, 'mobile-manifesto-top')
    page.evaluate("() => { const p=document.querySelector('.about-panel'); p.scrollTop = p.scrollHeight; }")
    time.sleep(0.5)
    shot(page, 'mobile-manifesto-bottom')
    REPORT['shots']['mobile-manifesto-top']['aboutScroll'] = page.evaluate("() => { const p=document.querySelector('.about-panel'); return {top:p.scrollTop, h:p.scrollHeight, ch:p.clientHeight}; }")
    log('mobile about scroll', REPORT['shots']['mobile-manifesto-top']['aboutScroll'])
    ctx.close()

def landscape_high(browser):
    log('== LANDSCAPE 844x390 DPR2 high dbg=snap ==')
    ctx, page = new_page(browser, 844, 390, 2, True)
    goto_ready(page, HIGH)
    shot(page, 'landscape-intro')
    enter_and_wait(page)
    set_act(page, 2, 10.0)
    shot(page, 'landscape-orbit')
    set_act(page, 2, 3.3)
    page.wait_for_function("document.getElementById('caption').classList.contains('is-visible') && parseFloat(getComputedStyle(document.getElementById('caption')).opacity) > 0.95", timeout=30000)
    time.sleep(0.2); frames(page, 1)
    shot(page, 'landscape-caption-orbit')
    ctx.close()

def main():
    only = sys.argv[1:] if len(sys.argv) > 1 else []
    global REPORT
    rp = os.path.join(OUT, 'capture-report.json')
    if only and os.path.exists(rp):
        try:
            with open(rp) as f:
                REPORT = json.load(f)
            REPORT.setdefault('shots', {}); REPORT.setdefault('env', {})
        except Exception:
            pass
    t_all = time.time()
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True, args=ARGS)
        try:
            if not only or 'live' in only: live_default(browser)
            if not only or 'desktop' in only: desktop_high(browser)
            if not only or 'mobile' in only: mobile_high(browser)
            if not only or 'landscape' in only: landscape_high(browser)
            if not only or 'reduced' in only: reduced_motion(browser)
        finally:
            browser.close()
    REPORT['totalSeconds'] = round(time.time() - t_all, 1)
    with open(os.path.join(OUT, 'capture-report.json'), 'w') as f:
        json.dump(REPORT, f, indent=2)
    log('DONE total', REPORT['totalSeconds'], 's')

if __name__ == '__main__':
    main()
