#!/usr/bin/env python3
"""Independent Round-3 responsive/touch probe on LIVE URL (strict CSP, normal pages, evaluate-only polling).
Phone portrait 390x844 and landscape 844x390, has_touch + is_mobile (coarse pointer).
Covers: intro fit, tap Skip, 44px targets, microtype floor >=9.5px, touch legend, in-flow Manifesto close,
two-line headline, AUTO TOUR touch button, manual act selection pausing auto-tour, caption in viewport,
reveal pill, overflow, console errors.
"""
import json, time
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path('/home/ubuntu/.t3/scratch/2026-12-16-goal-3d-s-tier-5-b8da3eac')
OUT = ROOT / 'review/technical-round3/evidence'
SHOTS = ROOT / 'review/technical-round3/shots'
URL = 'https://aetherion.sohail-remote.top/'

MICROTYPE_JS = """(rootSel) => {
  const root = document.querySelector(rootSel) || document.body;
  const out = [];
  const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
  while (walker.nextNode()) {
    const n = walker.currentNode; const t = n.textContent.trim(); if (!t) continue;
    const el = n.parentElement; if (!el) continue;
    if (el.closest('.noscript, script, style, svg')) continue;
    const cs = getComputedStyle(el);
    if (cs.display === 'none' || cs.visibility === 'hidden' || parseFloat(cs.opacity) < 0.05) continue;
    const r = el.getBoundingClientRect(); if (r.width < 1 || r.height < 1) continue;
    if (el.offsetParent === null && cs.position !== 'fixed') continue;
    out.push({fs: parseFloat(cs.fontSize), text: t.slice(0, 32), id: el.id || '', cls: String(el.className && el.className.baseVal !== undefined ? el.className.baseVal : el.className).slice(0, 40)});
  }
  const visible = out.length;
  return {count: out.length, bad: out.filter(x => x.fs < 9.5 - 1e-6), minFs: out.reduce((m, x) => Math.min(m, x.fs), 99)};
}"""

TARGETS_JS = """(sels) => Array.from(document.querySelectorAll(sels)).map(el => {
  const r = el.getBoundingClientRect(); const cs = getComputedStyle(el);
  const vis = cs.display !== 'none' && cs.visibility !== 'hidden' && parseFloat(cs.opacity) > 0.05 && r.width > 0 && r.height > 0;
  return {id: el.id || '', cls: String(el.className || '').slice(0, 26), tag: el.tagName, text: (el.innerText || el.getAttribute('aria-label') || '').replace(/\\s+/g, ' ').trim().slice(0, 22), w: +r.width.toFixed(1), h: +r.height.toFixed(1), x: +r.x.toFixed(1), y: +r.y.toFixed(1), fs: parseFloat(cs.fontSize), vis};
})"""

def poll(pg, js, timeout=60, interval=0.25):
    t0 = time.time(); last = None
    while time.time() - t0 < timeout:
        try:
            last = pg.evaluate(js)
            if last: return last
        except Exception as e:
            last = f'ERR:{e}'
        time.sleep(interval)
    return last

def attach(ev, pg, label):
    ev.setdefault('console', []); ev.setdefault('pageerrors', []); ev.setdefault('requests', [])
    pg.on('console', lambda m: ev['console'].append({'page': label, 'type': m.type, 'text': m.text[:240]}) if m.type in ('error', 'warning') else None)
    pg.on('pageerror', lambda e: ev['pageerrors'].append({'page': label, 'error': str(e)}))
    pg.on('request', lambda r: ev['requests'].append({'page': label, 'url': r.url, 'type': r.resource_type}))

def tap_el(pg, sel):
    pg.evaluate("(s) => { const e = document.querySelector(s); if (e && e.scrollIntoView) e.scrollIntoView({block: 'center', inline: 'center'}); }", sel)
    time.sleep(0.7)
    r = pg.evaluate("(s) => { const e = document.querySelector(s); const r = e.getBoundingClientRect(); return {x: r.x + r.width/2, y: r.y + r.height/2, w: r.width, h: r.height}; }", sel)
    pg.touchscreen.tap(r['x'], r['y'])
    return r

def overflow(pg):
    return pg.evaluate("() => ({sw: document.documentElement.scrollWidth, bw: document.body.scrollWidth, iw: window.innerWidth, ih: window.innerHeight, sh: document.documentElement.scrollHeight})")

def main():
    ev = {'url': URL, 'checks': {}, 'notes': {}, 'console': [], 'pageerrors': [], 'requests': []}
    ck = lambda name, ok, note='': (ev['checks'].__setitem__(name, bool(ok)), ev['notes'].__setitem__(name, note))
    def save():
        ev['passed'] = sum(1 for v in ev['checks'].values() if v); ev['total'] = len(ev['checks'])
        (OUT / 'probe_responsive.json').write_text(json.dumps(ev, indent=2))
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True, args=[
            '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist',
            '--autoplay-policy=no-user-gesture-required', '--disable-dev-shm-usage'])
        # ===================== PHONE PORTRAIT 390x844 =====================
        ctx = browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, has_touch=True, is_mobile=True)
        pg = ctx.new_page(); attach(ev, pg, 'portrait')
        pg.goto(URL + '?quality=low&adaptive=0', wait_until='load', timeout=120000)
        ready = poll(pg, "() => document.body.classList.contains('is-ready')", timeout=110)
        envs = pg.evaluate("() => ({coarse: matchMedia('(pointer: coarse)').matches, hoverNone: matchMedia('(hover: none)').matches, touchClass: document.body.classList.contains('is-touch'), soft: document.body.classList.contains('is-soft'), quality: window.__AETHERION__.quality, dpr: window.devicePixelRatio, sw: document.documentElement.scrollWidth, iw: innerWidth, vh: innerHeight})")
        ck('portrait_boot_and_touch_env', bool(ready) and envs['touchClass'] and envs['soft'], json.dumps(envs))
        # intro: targets + microtype + overflow
        t_intro = pg.evaluate(TARGETS_JS, '#enterBtn, #skipBtn')
        mt_intro = pg.evaluate(MICROTYPE_JS, 'body')
        of_intro = overflow(pg)
        ck('portrait_intro_targets_44px_within_viewport', all(t['h'] >= 44 and t['w'] >= 44 and t['x'] >= 0 and t['y'] >= 0 and t['x'] + t['w'] <= 390.5 and t['y'] + t['h'] <= 844.5 for t in t_intro if t['vis']), json.dumps(t_intro))
        ck('portrait_intro_microtype_floor_9_5px', len(mt_intro['bad']) == 0, json.dumps(mt_intro))
        ck('portrait_intro_no_horizontal_overflow', of_intro['sw'] <= 390 and of_intro['bw'] <= 390, json.dumps(of_intro))
        try: pg.screenshot(path=str(SHOTS / 'portrait_intro.png'), timeout=120000)
        except Exception as e: ev['notes']['portrait_intro_shot_err'] = str(e)[:160]
        # tap Skip CTA
        tap_el(pg, '#skipBtn')
        st = poll(pg, "() => { const a = window.__AETHERION__; return (!a.attract && a.actIndex === 2 && a.audioStarted) ? {act: a.actIndex, title: document.getElementById('heroTitle').textContent, auto: a.autoTour, ctx: a.audio._ctx ? a.audio._ctx.state : 'none'} : null; }", timeout=35)
        ck('portrait_tap_skip_enters_orbit_audio', bool(st) and st['title'] == 'Orbit' and st['ctx'] == 'running' and st['auto'] is True, str(st))
        poll(pg, "() => getComputedStyle(document.getElementById('ui')).visibility === 'visible' && parseFloat(getComputedStyle(document.getElementById('ui')).opacity) > 0.9", timeout=20)
        time.sleep(0.6)
        # HUD stats + targets
        hud_t = pg.evaluate(TARGETS_JS, '#brandLink, #soundBtn, #aboutBtn, #autoBtn, #fullscreenBtn, .chapter')
        hud_vis = [t for t in hud_t if t['vis']]
        mt_hud = pg.evaluate(MICROTYPE_JS, '#ui')
        of_hud = overflow(pg)
        ck('portrait_hud_visible_targets_44px', all(t['h'] >= 44 and t['w'] >= 44 and t['x'] >= -0.5 and t['x'] + t['w'] <= 390.5 for t in hud_vis), json.dumps(hud_vis))
        ck('portrait_hud_microtype_floor_9_5px', len(mt_hud['bad']) == 0, json.dumps(mt_hud))
        ck('portrait_hud_no_horizontal_overflow', of_hud['sw'] <= 390 and of_hud['bw'] <= 390, json.dumps(of_hud))
        ck('portrait_hides_desktop_auto_fullscreen_controls', all(not t['vis'] for t in hud_t if t['id'] in ('autoBtn', 'fullscreenBtn')), json.dumps([t for t in hud_t if t['id'] in ('autoBtn','fullscreenBtn')]))
        ev['notes']['portrait_hud_targets'] = hud_vis
        # tap-to-surge on the canvas (touch pointerdown/up with little movement)
        pg.evaluate("() => { const a = window.__AETHERION__; a.surge = 0; a.waves = []; }")
        pg.touchscreen.tap(195, 560)
        tsg = poll(pg, "() => { const a = window.__AETHERION__; return (a.surge > 0.3 && a.waves.length > 0) ? {surge: +a.surge.toFixed(2), waves: a.waves.length} : null; }", timeout=15, interval=0.15)
        ck('portrait_tap_canvas_triggers_surge', bool(tsg), str(tsg))
        # open Manifesto via tap
        tap_el(pg, '#aboutBtn')
        op = poll(pg, "() => { const a = window.__AETHERION__; return (a.aboutOpen && document.getElementById('about').classList.contains('is-open')) ? {active: document.activeElement && document.activeElement.id, touchLegend: getComputedStyle(document.querySelector('.key-list-touch')).display, deskLegend: getComputedStyle(document.querySelector('.key-list-desktop')).display, escKbd: getComputedStyle(document.querySelector('.about-close kbd')).display, titleText: document.getElementById('aboutTitle').innerText.replace(/\\s+/g, ' ').trim()} : null; }", timeout=20)
        poll(pg, "() => getComputedStyle(document.querySelector('.about-panel')).transform === 'matrix(1, 0, 0, 1, 0, 0)'", timeout=25)
        time.sleep(0.3)
        ck('portrait_manifesto_opens_touch_legend', isinstance(op, dict) and op.get('touchLegend') == 'grid' and op.get('deskLegend') == 'none' and op.get('escKbd') == 'none', str(op))
        if not isinstance(op, dict): op = {}
        man = pg.evaluate("""() => {
            const close = document.getElementById('aboutClose'); const title = document.getElementById('aboutTitle'); const auto = document.getElementById('aboutAutoBtn');
            const lead = document.querySelector('.about-lead'); const panel = document.querySelector('.about-panel');
            const cr = close.getBoundingClientRect(); const tr = title.getBoundingClientRect(); const lr = lead.getBoundingClientRect(); const ar = auto.getBoundingClientRect();
            const cs = getComputedStyle(close); const tcs = getComputedStyle(title); const pcs = getComputedStyle(panel);
            const touchItems = Array.from(document.querySelectorAll('.key-list-touch li')).filter(li => getComputedStyle(li).display !== 'none').map(li => li.innerText.replace(/\\s+/g, ' ').trim());
            return {titleText: title.innerText.replace(/\s+/g, ' ').trim(), close: [cr.x, cr.y, cr.width, cr.height], closePos: cs.position, title: [tr.x, tr.y, tr.width, tr.height], titleFs: parseFloat(tcs.fontSize), titleLh: parseFloat(tcs.lineHeight), leadTop: lr.y, auto: [ar.x, ar.y, ar.width, ar.height], autoText: auto.textContent, autoPressed: auto.getAttribute('aria-pressed'), touchItems, panelClientH: panel.clientHeight, panelScrollH: panel.scrollHeight, panelOverflowY: pcs.overflowY, panelTop: panel.getBoundingClientRect().top, vw: innerWidth, vh: innerHeight, sw: document.documentElement.scrollWidth};
        }""")
        ev['notes']['portrait_manifesto_metrics'] = man
        ck('portrait_manifesto_close_in_flow_no_overlap', man['closePos'] in ('static', 'relative') and man['close'][3] >= 44 and man['close'][1] + man['close'][3] <= man['title'][1] + 1 and man['close'][1] + man['close'][3] <= man['leadTop'], f"pos={man['closePos']} close={man['close']} titleY={man['title'][1]} leadTop={man['leadTop']}")
        ck('portrait_manifesto_two_line_headline', 1.6 <= man['title'][3] / max(man['titleLh'], 1e-6) <= 2.25 and 'Nothing here was downloaded.' in (op.get('titleText') or man.get('titleText') or ''), f"h={man['title'][3]:.1f} lh={man['titleLh']:.2f} fs={man['titleFs']:.1f} ratio={man['title'][3]/max(man['titleLh'],1e-6):.2f} text={op.get('titleText')}")
        ck('portrait_manifesto_close_and_auto_tour_44px', man['close'][2] >= 44 and man['close'][3] >= 44 and man['auto'][2] >= 44 and man['auto'][3] >= 44 and man['autoPressed'] == 'true' and 'AUTO TOUR' in man['autoText'], f"close={man['close']} auto={man['auto']} text={man['autoText']}")
        ck('portrait_touch_legend_content', any('PINCH' in x for x in man['touchItems']) and any('TAP' in x for x in man['touchItems']) and any('AUTO TOUR' in x for x in man['touchItems']) and not any('SCROLL' in x for x in man['touchItems']), str(man['touchItems'])[:300])
        mt_man = pg.evaluate(MICROTYPE_JS, '#about')
        ck('portrait_manifesto_microtype_floor_9_5px', len(mt_man['bad']) == 0, json.dumps(mt_man))
        ck('portrait_manifesto_no_horizontal_overflow', man['sw'] <= 390, f"sw={man['sw']}")
        try: pg.screenshot(path=str(SHOTS / 'portrait_manifesto.png'), timeout=120000)
        except Exception as e: ev['notes']['portrait_manifesto_shot_err'] = str(e)[:160]
        # AUTO TOUR button inside Manifesto toggles
        tap_el(pg, '#aboutAutoBtn')
        tw = poll(pg, "() => { const a = window.__AETHERION__; return (a.autoTour === false && document.getElementById('aboutAutoBtn').getAttribute('aria-pressed') === 'false') ? document.getElementById('aboutAutoBtn').textContent : null; }", timeout=15)
        tap_el(pg, '#aboutAutoBtn')
        tw2 = poll(pg, "() => { const a = window.__AETHERION__; return (a.autoTour === true && document.getElementById('aboutAutoBtn').getAttribute('aria-pressed') === 'true') ? document.getElementById('aboutAutoBtn').textContent : null; }", timeout=15)
        ck('portrait_manifesto_auto_tour_button_toggles', tw == 'AUTO TOUR · OFF' and tw2 == 'AUTO TOUR · ON', f"{tw} -> {tw2}")
        # close manifesto via tap
        tap_el(pg, '#aboutClose')
        cl = poll(pg, "() => { const a = window.__AETHERION__; return (!a.aboutOpen && document.getElementById('about').inert && !document.getElementById('ui').inert) ? {active: document.activeElement && (document.activeElement.id || document.activeElement.tagName)} : null; }", timeout=20)
        ck('portrait_manifesto_close_tap_restores_hud', bool(cl), str(cl))
        ev['notes']['portrait_close_active'] = cl
        # manual act selection by tap pauses auto-tour
        pg.evaluate("() => { const a = window.__AETHERION__; if (!a.autoTour) a.toggleAuto(false); }")
        time.sleep(0.4)
        tap_el(pg, '.chapter[data-act="0"]')
        man_sel = poll(pg, "() => { const a = window.__AETHERION__; return (a.actIndex === 0 && a.autoTour === false && document.getElementById('heroTitle').textContent === 'Genesis') ? {act: a.actIndex, auto: a.autoTour, autoText: document.querySelector('#autoBtn .auto-state').textContent, toast: document.getElementById('toast').textContent} : null; }", timeout=25)
        ck('portrait_tap_manual_act_pauses_autotour', bool(man_sel), str(man_sel))
        # open manifesto -> AUTO TOUR shows OFF; tap to resume ON; close -> auto true
        tap_el(pg, '#aboutBtn')
        poll(pg, "() => { const p = document.querySelector('.about-panel'); return window.__AETHERION__.aboutOpen && getComputedStyle(p).transform === 'matrix(1, 0, 0, 1, 0, 0)'; }", timeout=25)
        time.sleep(0.5)
        off = pg.evaluate("() => ({text: document.getElementById('aboutAutoBtn').textContent, pressed: document.getElementById('aboutAutoBtn').getAttribute('aria-pressed')})")
        tap_el(pg, '#aboutAutoBtn')
        on = poll(pg, "() => { const a = window.__AETHERION__; return (a.autoTour === true) ? document.getElementById('aboutAutoBtn').textContent : null; }", timeout=15)
        tap_el(pg, '#aboutClose')
        poll(pg, "() => !window.__AETHERION__.aboutOpen", timeout=20)
        ck('portrait_manifesto_resumes_paused_tour', off['text'] == 'AUTO TOUR · OFF' and off['pressed'] == 'false' and on == 'AUTO TOUR · ON', f"off={off} on={on}")
        # stop auto-tour for caption capture: tap chapter 2 (Orbit) then wait for caption
        tap_el(pg, '.chapter[data-act="2"]')
        poll(pg, "() => window.__AETHERION__.actIndex === 2 && window.__AETHERION__.autoTour === false", timeout=20)
        cap = poll(pg, "() => { const a = window.__AETHERION__; if (a.actIndex === 2 && a.actTime >= 2.2 && a.actTime <= 6.2) { const c = document.getElementById('caption'); const r = c.getBoundingClientRect(); const cs = getComputedStyle(c); if (c.classList.contains('is-visible') && parseFloat(cs.opacity) > 0.7) return {t: a.actTime, sc: a.audio.getSessionClock().elapsed, visClass: c.classList.contains('is-visible'), opacity: parseFloat(cs.opacity), rect: [r.x, r.y, r.width, r.height], fs: parseFloat(getComputedStyle(document.getElementById('captionText')).fontSize), text: document.getElementById('captionText').textContent, vw: innerWidth, vh: innerHeight, sw: document.documentElement.scrollWidth, title: document.getElementById('heroTitle').textContent}; } return null; }", timeout=35, interval=0.25)
        ck('portrait_caption_visible_and_in_viewport', bool(cap) and cap['visClass'] and cap['opacity'] > 0.5 and cap['rect'][0] >= 0 and cap['rect'][1] >= 0 and cap['rect'][0] + cap['rect'][2] <= 391 and cap['rect'][1] + cap['rect'][3] <= 845 and cap['sw'] <= 390, json.dumps(cap))
        try: pg.screenshot(path=str(SHOTS / 'portrait_orbit_caption.png'), timeout=120000)
        except Exception as e: ev['notes']['portrait_orbit_shot_err'] = str(e)[:160]
        # hide/show UI via reveal pill (H key on hardware keyboard) and measure pill
        pg.keyboard.press('h')
        poll(pg, "() => document.body.classList.contains('ui-hidden')", timeout=10)
        time.sleep(0.6)
        pill = pg.evaluate("() => { const b = document.getElementById('uiReveal'); const r = b.getBoundingClientRect(); const cs = getComputedStyle(b); return {w: r.width, h: r.height, x: r.x, y: r.y, fs: parseFloat(cs.fontSize), vis: cs.visibility, op: cs.opacity, inView: r.x >= 0 && r.y >= 0 && r.x + r.width <= innerWidth && r.y + r.height <= innerHeight}; }")
        ck('portrait_reveal_pill_44px_label_ge_9_5px', pill['h'] >= 44 and pill['w'] >= 44 and pill['fs'] >= 9.5 and pill['vis'] == 'visible' and pill['inView'], json.dumps(pill))
        tap_el(pg, '#uiReveal')
        shown = poll(pg, "() => !window.__AETHERION__.uiHidden && !document.body.classList.contains('ui-hidden')", timeout=15)
        ck('portrait_reveal_pill_tap_restores_ui', bool(shown))
        ck('portrait_no_console_errors', len([c for c in ev['console'] if c['page'] == 'portrait' and c['type'] == 'error']) == 0, str([c for c in ev['console'] if c['page'] == 'portrait' and c['type'] == 'error'][:3]))
        ck('portrait_no_page_errors', len([e for e in ev['pageerrors'] if e['page'] == 'portrait']) == 0, str([e for e in ev['pageerrors'] if e['page'] == 'portrait'][:3]))
        ev['notes']['portrait_requests_unique'] = sorted(set(r['url'].replace(URL, '/') for r in ev['requests'] if r['page'] == 'portrait'))
        ctx.close(); save()

        # ===================== LANDSCAPE PHONE 844x390 =====================
        ctx = browser.new_context(viewport={'width': 844, 'height': 390}, device_scale_factor=2, has_touch=True, is_mobile=True)
        pg = ctx.new_page(); attach(ev, pg, 'landscape')
        pg.goto(URL + '?quality=low&adaptive=0', wait_until='load', timeout=120000)
        ready = poll(pg, "() => document.body.classList.contains('is-ready')", timeout=110)
        envs = pg.evaluate("() => ({coarse: matchMedia('(pointer: coarse)').matches, touchClass: document.body.classList.contains('is-touch'), quality: window.__AETHERION__.quality, sw: document.documentElement.scrollWidth, iw: innerWidth, vh: innerHeight})")
        ck('landscape_boot_and_touch_env', bool(ready) and envs['touchClass'], json.dumps(envs))
        t_intro = pg.evaluate(TARGETS_JS, '#enterBtn, #skipBtn')
        mt_intro = pg.evaluate(MICROTYPE_JS, 'body')
        of_intro = overflow(pg)
        ck('landscape_intro_targets_44px_within_viewport', all(t['h'] >= 44 and t['w'] >= 44 and t['x'] >= -0.5 and t['y'] >= -0.5 and t['x'] + t['w'] <= 844.5 and t['y'] + t['h'] <= 390.5 for t in t_intro if t['vis']), json.dumps(t_intro))
        ck('landscape_intro_microtype_floor_9_5px', len(mt_intro['bad']) == 0, json.dumps(mt_intro))
        ck('landscape_intro_no_horizontal_overflow', of_intro['sw'] <= 844 and of_intro['bw'] <= 844, json.dumps(of_intro))
        try: pg.screenshot(path=str(SHOTS / 'landscape_intro.png'), timeout=120000)
        except Exception as e: ev['notes']['landscape_intro_shot_err'] = str(e)[:160]
        # tap skip -> Orbit
        tap_el(pg, '#skipBtn')
        st = poll(pg, "() => { const a = window.__AETHERION__; return (!a.attract && a.actIndex === 2) ? {act: a.actIndex, title: document.getElementById('heroTitle').textContent, auto: a.autoTour} : null; }", timeout=35)
        ck('landscape_tap_skip_enters_orbit', bool(st) and st['title'] == 'Orbit', str(st))
        poll(pg, "() => getComputedStyle(document.getElementById('ui')).visibility === 'visible' && parseFloat(getComputedStyle(document.getElementById('ui')).opacity) > 0.9", timeout=20)
        time.sleep(0.6)
        lt = pg.evaluate(TARGETS_JS, '#brandLink, #soundBtn, #autoBtn, #aboutBtn, #fullscreenBtn, .chapter')
        lt_vis = [t for t in lt if t['vis']]
        mt_hud = pg.evaluate(MICROTYPE_JS, '#ui')
        of_hud = overflow(pg)
        ev['notes']['landscape_targets'] = lt
        ck('landscape_visible_targets_44px', all(t['h'] >= 44 and t['w'] >= 44 and t['x'] >= -0.5 and t['x'] + t['w'] <= 844.5 and t['y'] + t['h'] <= 390.5 for t in lt_vis), json.dumps(lt_vis))
        ck('landscape_hud_microtype_floor_9_5px', len(mt_hud['bad']) == 0, json.dumps(mt_hud))
        ck('landscape_hud_no_horizontal_overflow', of_hud['sw'] <= 844 and of_hud['bw'] <= 844, json.dumps(of_hud))
        # open Manifesto
        tap_el(pg, '#aboutBtn')
        op = poll(pg, "() => window.__AETHERION__.aboutOpen && document.getElementById('about').classList.contains('is-open')", timeout=20)
        poll(pg, "() => getComputedStyle(document.querySelector('.about-panel')).transform === 'matrix(1, 0, 0, 1, 0, 0)'", timeout=25)
        time.sleep(0.3)
        man = pg.evaluate("""() => { const close = document.getElementById('aboutClose'); const auto = document.getElementById('aboutAutoBtn'); const panel = document.querySelector('.about-panel');
            const cr = close.getBoundingClientRect(); const ar = auto.getBoundingClientRect(); const pr = panel.getBoundingClientRect();
            return {close: [cr.x, cr.y, cr.width, cr.height], auto: [ar.x, ar.y, ar.width, ar.height], autoText: auto.textContent, panel: [pr.x, pr.y, pr.width, pr.height], panelScrollH: panel.scrollHeight, panelClientH: panel.clientHeight, sw: document.documentElement.scrollWidth, vw: innerWidth, vh: innerHeight}; }""")
        mt_man = pg.evaluate(MICROTYPE_JS, '#about')
        ck('landscape_manifesto_close_and_auto_tour_44px', bool(op) and man['close'][2] >= 44 and man['close'][3] >= 44 and man['auto'][2] >= 44 and man['auto'][3] >= 44, json.dumps(man))
        ck('landscape_manifesto_microtype_floor_9_5px', len(mt_man['bad']) == 0, json.dumps(mt_man))
        ck('landscape_manifesto_no_horizontal_overflow', man['sw'] <= 844, f"sw={man['sw']}")
        try: pg.screenshot(path=str(SHOTS / 'landscape_manifesto.png'), timeout=120000)
        except Exception as e: ev['notes']['landscape_manifesto_shot_err'] = str(e)[:160]
        tap_el(pg, '#aboutClose')
        poll(pg, "() => !window.__AETHERION__.aboutOpen", timeout=20)
        # caption while on Orbit: tap chapter 2 to pause auto-tour and restart Act III
        tap_el(pg, '.chapter[data-act="2"]')
        poll(pg, "() => window.__AETHERION__.actIndex === 2 && window.__AETHERION__.autoTour === false", timeout=20)
        cap = poll(pg, "() => { const a = window.__AETHERION__; if (a.actIndex === 2 && a.actTime >= 2.2 && a.actTime <= 6.2) { const c = document.getElementById('caption'); const r = c.getBoundingClientRect(); const cs = getComputedStyle(c); if (c.classList.contains('is-visible') && parseFloat(cs.opacity) > 0.7) { const ch = document.getElementById('heroTitle').getBoundingClientRect(); const deck = document.querySelector('.deck').getBoundingClientRect(); return {t: a.actTime, visClass: c.classList.contains('is-visible'), opacity: parseFloat(cs.opacity), rect: [r.x, r.y, r.width, r.height], fs: parseFloat(getComputedStyle(document.getElementById('captionText')).fontSize), text: document.getElementById('captionText').textContent, title: [ch.x, ch.y, ch.width, ch.height], deckY: deck.y, vw: innerWidth, vh: innerHeight, sw: document.documentElement.scrollWidth}; } } return null; }", timeout=35, interval=0.25)
        ck('landscape_caption_visible_in_viewport', bool(cap) and cap['visClass'] and cap['opacity'] > 0.5 and cap['rect'][0] >= 0 and cap['rect'][1] >= 0 and cap['rect'][0] + cap['rect'][2] <= 845 and cap['rect'][1] + cap['rect'][3] <= 391 and cap['sw'] <= 844, json.dumps(cap))
        try: pg.screenshot(path=str(SHOTS / 'landscape_orbit_caption.png'), timeout=120000)
        except Exception as e: ev['notes']['landscape_orbit_shot_err'] = str(e)[:160]
        # hide UI -> reveal pill
        pg.keyboard.press('h')
        poll(pg, "() => document.body.classList.contains('ui-hidden')", timeout=10)
        time.sleep(0.6)
        pill = pg.evaluate("() => { const b = document.getElementById('uiReveal'); const r = b.getBoundingClientRect(); const cs = getComputedStyle(b); return {w: r.width, h: r.height, x: r.x, y: r.y, fs: parseFloat(cs.fontSize), vis: cs.visibility, inView: r.x >= 0 && r.y >= 0 && r.x + r.width <= innerWidth && r.y + r.height <= innerHeight}; }")
        ck('landscape_reveal_pill_44px_in_viewport', pill['h'] >= 44 and pill['w'] >= 44 and pill['fs'] >= 9.5 and pill['vis'] == 'visible' and pill['inView'], json.dumps(pill))
        tap_el(pg, '#uiReveal')
        ck('landscape_reveal_pill_tap_restores_ui', bool(poll(pg, "() => !window.__AETHERION__.uiHidden", timeout=15)))
        ck('landscape_no_console_errors', len([c for c in ev['console'] if c['page'] == 'landscape' and c['type'] == 'error']) == 0, str([c for c in ev['console'] if c['page'] == 'landscape' and c['type'] == 'error'][:3]))
        ck('landscape_no_page_errors', len([e for e in ev['pageerrors'] if e['page'] == 'landscape']) == 0, str([e for e in ev['pageerrors'] if e['page'] == 'landscape'][:3]))
        ctx.close(); save()
        browser.close()
    ev['notes']['external_requests'] = [r for r in ev['requests'] if not r['url'].startswith(URL)]
    ck('responsive_zero_external_requests', len(ev['notes']['external_requests']) == 0, str(ev['notes']['external_requests'][:3]))
    ev['passed'] = sum(1 for v in ev['checks'].values() if v); ev['total'] = len(ev['checks'])
    (OUT / 'probe_responsive.json').write_text(json.dumps(ev, indent=2))
    print(f"PROBE RESPONSIVE: {ev['passed']}/{ev['total']} passed")
    for k, v in ev['checks'].items():
        print(('PASS ' if v else 'FAIL ') + k + (f"  [{ev['notes'].get(k)}]" if not v else ''))
    print('console errors/warnings:', [c for c in ev['console']][:10])

if __name__ == '__main__':
    main()
