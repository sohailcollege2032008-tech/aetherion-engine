#!/usr/bin/env python3
"""Default live URL (no query string), strict CSP, NO bypass_csp, normal page.
Verifies software 'soft' tier auto-selection on SwiftShader, boot under strict CSP, Enter click -> audio,
FPS measurement intro/after entry, CSP violations, requests."""
import json, time
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path('/home/ubuntu/.t3/scratch/2026-12-16-goal-3d-s-tier-5-b8da3eac')
OUT = ROOT / 'review/technical-round3/evidence'
SHOTS = ROOT / 'review/technical-round3/shots'
URL = 'https://aetherion.sohail-remote.top/'

def poll(pg, js, timeout=90, interval=0.25):
    t0 = time.time(); last = None
    while time.time() - t0 < timeout:
        try:
            last = pg.evaluate(js)
            if last: return last
        except Exception as e:
            last = f'ERR:{e}'
        time.sleep(interval)
    return last

def main():
    ev = {'url': URL, 'console': [], 'pageerrors': [], 'requests': [], 'failed': []}
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True, args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist','--autoplay-policy=no-user-gesture-required','--disable-dev-shm-usage'])
        ctx = b.new_context(viewport={'width': 1280, 'height': 720}); pg = ctx.new_page()
        pg.add_init_script("window.__cspv = []; document.addEventListener('securitypolicyviolation', e => window.__cspv.push({d:e.violatedDirective, b:e.blockedURI}));")
        pg.on('console', lambda m: ev['console'].append({'type': m.type, 'text': m.text[:200]}) if m.type in ('error','warning') else None)
        pg.on('pageerror', lambda e: ev['pageerrors'].append(str(e)))
        pg.on('request', lambda r: ev['requests'].append({'url': r.url, 'type': r.resource_type}))
        pg.on('requestfailed', lambda r: ev['failed'].append({'url': r.url, 'failure': r.failure}))
        resp = pg.goto(URL, wait_until='load', timeout=120000)
        ev['doc_status'] = resp.status
        ev['doc_headers'] = {k: resp.headers.get(k) for k in ('content-security-policy','strict-transport-security','x-content-type-options','x-frame-options','referrer-policy','permissions-policy','cache-control','content-type','server')}
        t0 = time.time(); ev['ready'] = bool(poll(pg, "() => document.body.classList.contains('is-ready')", timeout=90)); ev['ready_seconds'] = round(time.time()-t0, 2)
        ev['boot'] = pg.evaluate("() => { const a = window.__AETHERION__; return {quality: a.quality, softwareGL: a.softwareGL, renderer: a.glRenderer, isSoftClass: document.body.classList.contains('is-soft'), renderScale: a.renderScale, sceneW: a.sceneW, sceneH: a.sceneH, canvasW: a.canvas.width, canvasH: a.canvas.height, attract: a.attract, autoTour: a.autoTour, active: document.activeElement && document.activeElement.id}; }")
        # intro FPS over ~8s
        ev['intro_fps'] = pg.evaluate("""async () => { const a = window.__AETHERION__; const f0 = a.frameCount; const t0 = performance.now(); await new Promise(r => setTimeout(r, 9000)); const dt = (performance.now()-t0)/1000; return {frames: a.frameCount-f0, seconds: +dt.toFixed(2), fps: +((a.frameCount-f0)/dt).toFixed(2), renderScale: a.renderScale, sceneW: a.sceneW, sceneH: a.sceneH}; }""")
        try: pg.screenshot(path=str(SHOTS / 'live_default_soft_intro.png'), timeout=120000)
        except Exception as e: ev['intro_shot_err'] = str(e)[:150]
        # click Enter via real mouse click
        pg.click('#enterBtn')
        ent = poll(pg, "() => { const a = window.__AETHERION__; return (!a.attract && document.body.classList.contains('is-entered') && a.actIndex === 0) ? true : null; }", timeout=35)
        ev['entered_click'] = bool(ent)
        aud = poll(pg, "() => { const a = window.__AETHERION__; if (!a.audio || !a.audio._ctx) return null; const c = a.audio._ctx; const lv = a.audio.getLevels(); return (c.state === 'running' && lv.level > 0.01) ? {state: c.state, level: +lv.level.toFixed(3), bass: +lv.bass.toFixed(3), binsNonZero: Array.from(lv.bins).filter(x => x > 0).length} : null; }", timeout=45)
        ev['audio_after_click_enter'] = aud
        pg.keyboard.press('3')
        ev['orbit_after_key_3'] = bool(poll(pg, "() => window.__AETHERION__.actIndex === 2 && document.getElementById('heroTitle').textContent === 'Orbit'", timeout=20))
        ev['post_entry_fps'] = pg.evaluate("""async () => { const a = window.__AETHERION__; const f0 = a.frameCount; const t0 = performance.now(); await new Promise(r => setTimeout(r, 9000)); const dt = (performance.now()-t0)/1000; return {frames: a.frameCount-f0, seconds: +dt.toFixed(2), fps: +((a.frameCount-f0)/dt).toFixed(2), renderScale: a.renderScale, sceneW: a.sceneW, sceneH: a.sceneH, quality: a.quality}; }""")
        try: pg.screenshot(path=str(SHOTS / 'live_default_soft_orbit.png'), timeout=120000)
        except Exception as e: ev['orbit_shot_err'] = str(e)[:150]
        ev['csp_violations'] = pg.evaluate("() => window.__cspv")
        ev['final'] = pg.evaluate("() => { const a = window.__AETHERION__; return {act: a.actIndex, title: document.getElementById('heroTitle').textContent, quality: a.quality, isSoftClass: document.body.classList.contains('is-soft'), renderScale: a.renderScale, docTitle: document.title}; }")
        ctx.close(); b.close()
    reqs = ev['requests']; ev['request_count'] = len(reqs)
    ev['unique_paths'] = sorted(set(r['url'].replace(URL.rstrip('/'), '') for r in reqs))
    ev['external'] = [r for r in reqs if not r['url'].startswith(URL)]
    errors = [c for c in ev['console'] if c['type'] == 'error']
    ev['checks'] = {
        'strict_csp_header_present': "script-src 'self'" in (ev['doc_headers'].get('content-security-policy') or '') and 'unsafe-eval' not in (ev['doc_headers'].get('content-security-policy') or ''),
        'ready_under_strict_csp_no_bypass': ev['ready'],
        'soft_tier_auto_selected_on_swiftshader': ev['boot']['quality'] == 'soft' and ev['boot']['softwareGL'] and ev['boot']['isSoftClass'],
        'enter_click_enters_genesis': ev['entered_click'],
        'audio_running_non_silent': bool(ev['audio_after_click_enter']),
        'key_3_switches_to_orbit': ev['orbit_after_key_3'],
        'zero_csp_violations': len(ev['csp_violations']) == 0,
        'zero_external_requests': len(ev['external']) == 0,
        'ten_unique_same_origin_resources': len(ev['unique_paths']) == 10,
        'zero_console_errors': len(errors) == 0,
        'zero_page_errors': len(ev['pageerrors']) == 0,
    }
    ev['all_passed'] = all(ev['checks'].values())
    (OUT / 'probe_default_soft.json').write_text(json.dumps(ev, indent=2))
    print('CHECKS:', json.dumps(ev['checks'], indent=1))
    print('boot:', json.dumps(ev['boot'])); print('intro_fps:', ev['intro_fps']); print('post_entry_fps:', ev['post_entry_fps']); print('audio:', ev['audio_after_click_enter']); print('final:', ev['final']); print('unique:', ev['unique_paths'], 'total reqs', ev['request_count']); print('console warnings:', [c['text'][:80] for c in ev['console'] if c['type']=='warning'][:4]); print('errors:', errors, 'pageerrors:', ev['pageerrors'])

if __name__ == '__main__':
    main()
