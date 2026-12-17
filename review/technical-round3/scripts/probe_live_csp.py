#!/usr/bin/env python3
"""Independent probe #1: LIVE URL, strict CSP, NO bypass_csp, default quality (no query string).
Verifies: boot under strict CSP, 10 same-origin static requests (no external), soft tier on software GL,
Enter CTA -> audio running + non-silent, keyboard 3 -> Orbit, zero console/page errors/CSP violations.
"""
import json, time, sys
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path('/home/ubuntu/.t3/scratch/2026-12-16-goal-3d-s-tier-5-b8da3eac')
OUT = ROOT / 'review/technical-round3/evidence'
SHOTS = ROOT / 'review/technical-round3/shots'
URL = 'https://aetherion.sohail-remote.top/'

def poll(pg, js, timeout=90, interval=0.25):
    t0 = time.time()
    last = None
    while time.time() - t0 < timeout:
        try:
            last = pg.evaluate(js)
            if last:
                return last
        except Exception as e:
            last = f'ERR {e}'
        time.sleep(interval)
    return last

def main():
    ev = {'url': URL, 'bypass_csp': False, 'console': [], 'pageerrors': [], 'requests': [], 'failed': [], 'csp_violations': []}
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True, args=[
            '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader',
            '--ignore-gpu-blocklist', '--autoplay-policy=no-user-gesture-required', '--disable-dev-shm-usage'])
        ctx = browser.new_context(viewport={'width': 1280, 'height': 720}, device_scale_factor=1)
        pg = ctx.new_page()
        pg.add_init_script("window.__cspv = []; document.addEventListener('securitypolicyviolation', e => window.__cspv.push({directive:e.violatedDirective, blocked:e.blockedURI, src:e.sourceFile, line:e.lineNumber}));")
        pg.on('console', lambda m: ev['console'].append({'type': m.type, 'text': m.text[:300]}) if m.type in ('error', 'warning') else None)
        pg.on('pageerror', lambda e: ev['pageerrors'].append(str(e)))
        pg.on('request', lambda r: ev['requests'].append({'url': r.url, 'type': r.resource_type, 'method': r.method}))
        pg.on('requestfailed', lambda r: ev['failed'].append({'url': r.url, 'failure': r.failure}))
        resp = pg.goto(URL, wait_until='load', timeout=120000)
        ev['doc_status'] = resp.status
        ev['doc_csp'] = resp.headers.get('content-security-policy')
        ev['doc_server'] = resp.headers.get('server')
        t0 = time.time()
        ready = poll(pg, "() => document.body.classList.contains('is-ready')", timeout=90)
        ev['ready'] = bool(ready)
        ev['ready_seconds'] = round(time.time() - t0, 2)
        ev['boot_state'] = pg.evaluate("() => ({cls: document.body.className, title: document.title, q: window.__AETHERION__ && window.__AETHERION__.quality, soft: window.__AETHERION__ && window.__AETHERION__.softwareGL, renderer: window.__AETHERION__ && window.__AETHERION__.glRenderer, auto: window.__AETHERION__ && window.__AETHERION__.autoTour, attract: window.__AETHERION__ && window.__AETHERION__.attract, uiInert: document.getElementById('ui').inert, introInert: document.getElementById('intro').inert, aboutInert: document.getElementById('about').inert, active: document.activeElement && document.activeElement.id })")
        # focus Enter button and activate via keyboard (native button activation) under strict CSP
        pg.focus('#enterBtn')
        ev['focus_enter'] = pg.evaluate("() => document.activeElement && document.activeElement.id")
        pg.keyboard.press('Enter')
        entered = poll(pg, "() => document.body.classList.contains('is-entered') && !window.__AETHERION__.attract", timeout=30)
        ev['entered_via_keyboard_enter'] = bool(entered)
        audio = poll(pg, "() => { const a = window.__AETHERION__; if (!a || !a.audio) return null; const c = a.audio._ctx; const lv = a.audio.getLevels(); return (c && c.state === 'running' && lv.level > 0.01) ? {state: c.state, level: lv.level, bass: lv.bass, mid: lv.mid, treble: lv.treble, binsNonZero: Array.from(lv.bins).filter(x => x > 0).length} : null; }", timeout=45)
        ev['audio_after_enter'] = audio
        ev['state_after_enter'] = pg.evaluate("() => { const a = window.__AETHERION__; return {act: a.actIndex, title: document.getElementById('heroTitle').textContent, started: a.audioStarted, muted: a.audioMuted, autoTour: a.autoTour, active: document.activeElement ? document.activeElement.tagName + '#' + document.activeElement.id : null}; }")
        # keyboard 3 -> Orbit
        pg.keyboard.press('3')
        got_orbit = poll(pg, "() => window.__AETHERION__.actIndex === 2 && document.getElementById('heroTitle').textContent === 'Orbit'", timeout=20)
        ev['keyboard_3_orbit'] = bool(got_orbit)
        ev['state_after_3'] = pg.evaluate("() => { const a = window.__AETHERION__; return {act: a.actIndex, title: document.getElementById('heroTitle').textContent, autoTour: a.autoTour, audioAct: a.audio ? a.audio.act : null, ctx: a.audio && a.audio._ctx ? a.audio._ctx.state : null, toast: document.getElementById('toast').textContent}; }")
        # let it render a bit and capture screenshot
        time.sleep(4)
        pg.screenshot(path=str(SHOTS / 'live_csp_desktop_orbit.png'))
        ev['fps_measure'] = pg.evaluate("""async () => {
            const a = window.__AETHERION__; const f0 = a.frameCount; const t0 = performance.now();
            await new Promise(r => setTimeout(r, 8000));
            return {frames: a.frameCount - f0, seconds: (performance.now() - t0) / 1000, fps: (a.frameCount - f0) / ((performance.now() - t0) / 1000), renderScale: a.renderScale, sceneW: a.sceneW, sceneH: a.sceneH, canvasW: a.canvas.width, canvasH: a.canvas.height};
        }""")
        ev['csp_violations'] = pg.evaluate("() => window.__cspv")
        ev['final'] = pg.evaluate("() => ({cls: document.body.className, act: window.__AETHERION__.actIndex, title: document.title, cspMeta: !!document.querySelector('meta[http-equiv=Content-Security-Policy]')})")
        ctx.close(); browser.close()
    reqs = ev['requests']
    origins = {}
    for r in reqs:
        o = r['url'].split('/')[0] + '//' + r['url'].split('/')[2]
        origins[o] = origins.get(o, 0) + 1
    ev['request_count'] = len(reqs)
    ev['request_origins'] = origins
    ev['request_unique'] = sorted(set(r['url'].replace('https://aetherion.sohail-remote.top', '') for r in reqs))
    ev['external_requests'] = [r for r in reqs if not r['url'].startswith('https://aetherion.sohail-remote.top/')]
    (OUT / 'probe_live_csp.json').write_text(json.dumps(ev, indent=2))
    print(json.dumps({k: ev[k] for k in ('doc_status', 'ready', 'ready_seconds', 'boot_state', 'focus_enter', 'entered_via_keyboard_enter', 'audio_after_enter', 'state_after_enter', 'keyboard_3_orbit', 'state_after_3', 'fps_measure', 'csp_violations', 'request_count', 'request_origins', 'request_unique', 'external_requests', 'failed', 'console', 'pageerrors')}, indent=2))

if __name__ == '__main__':
    main()
