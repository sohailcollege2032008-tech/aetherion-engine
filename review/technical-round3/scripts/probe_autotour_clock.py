#!/usr/bin/env python3
"""Focused follow-up probe (strict CSP, live URL): audio after keyboard Skip; auto-tour advance/pause with
proper manual-nav semantics; Manifesto AUTO TOUR button, clock keeps running / auto-tour waits / close;
caption vs audio-session elapsed with no forcing; reduced-motion FOV damping check."""
import json, time
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path('/home/ubuntu/.t3/scratch/2026-12-16-goal-3d-s-tier-5-b8da3eac')
OUT = ROOT / 'review/technical-round3/evidence'
URL = 'https://aetherion.sohail-remote.top/'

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

def main():
    ev = {'checks': {}, 'notes': {}}
    ck = lambda n, ok, note='': (ev['checks'].__setitem__(n, bool(ok)), ev['notes'].__setitem__(n, note))
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True, args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist','--autoplay-policy=no-user-gesture-required','--disable-dev-shm-usage'])
        logs = []
        ctx = b.new_context(viewport={'width': 1280, 'height': 720}); pg = ctx.new_page()
        pg.on('console', lambda m: logs.append((m.type, m.text[:180])) if m.type in ('error', 'warning') else None)
        pg.on('pageerror', lambda e: logs.append(('pageerror', str(e))))
        pg.goto(URL + '?quality=low&adaptive=0', wait_until='load', timeout=120000)
        ready = poll(pg, "() => document.body.classList.contains('is-ready')", timeout=110)
        ev['notes']['ready'] = bool(ready)
        # ---- 1. Skip CTA via keyboard Space + sample audio state
        pg.focus('#skipBtn'); pg.keyboard.press('Space')
        poll(pg, "() => !window.__AETHERION__.attract && window.__AETHERION__.actIndex === 2", timeout=30)
        aud_samples = []
        t0 = time.time()
        while time.time() - t0 < 30:
            s = pg.evaluate("""() => { const a = window.__AETHERION__; const c = a.audio._ctx; const lv = a.audio.getLevels(); const sc = a.audio.getSessionClock();
                return {t: +(performance.now()/1000).toFixed(1), reached: a.audio._started, ctx: c ? c.state : 'none', cur: c ? +c.currentTime.toFixed(2) : null, startedAt: a.audio._session ? +a.audio._session.startedAt.toFixed(2) : null, sc: sc.available ? +sc.elapsed.toFixed(2) : null, level: +lv.level.toFixed(4), bass: +lv.bass.toFixed(3), mid: +lv.mid.toFixed(3), treble: +lv.treble.toFixed(3), binsMax: Math.max(...lv.bins), muted: a.audioMuted, audioStarted: a.audioStarted}; }""")
            aud_samples.append(s)
            if s['sc'] is not None and s['sc'] >= 4.0: break
            time.sleep(0.4)
        ev['notes']['skip_audio_samples'] = aud_samples[:14]
        good = [s for s in aud_samples if s['ctx'] == 'running' and s['level'] > 0.01 and s['binsMax'] > 0]
        ck('skip_space_audio_running_non_silent', len(good) > 0, f"samples={len(aud_samples)} good={len(good)} first={aud_samples[:3]} last={aud_samples[-1:]}")
        # ---- 2. auto-tour: fresh Enter on act 0 with autoTour ON (avoid manual-nav)
        pg.click('#brandLink')  # reset view + setAct(0) (pauses auto tour if on) - then explicitly resume
        poll(pg, "() => window.__AETHERION__.actIndex === 0", timeout=15)
        pg.evaluate("() => { const a = window.__AETHERION__; if (!a.autoTour) a.toggleAuto(false); a.actTime = 0; }")
        poll(pg, "() => window.__AETHERION__.autoTour === true", timeout=5)
        # let clock run; auto advance at 22 s: set actTime to 21.2 and wait for advance without any manual act nav
        pg.evaluate("() => { window.__AETHERION__.actTime = 21.2; }")
        adv = poll(pg, "() => { const a = window.__AETHERION__; return (a.actIndex === 1 && a.autoTour) ? {act: a.actIndex, title: document.getElementById('heroTitle').textContent, audioAct: a.audio.act, actTime: a.actTime, session: a.audio.getSessionClock()} : null; }", timeout=30)
        ck('autotour_advances_at_act_end', bool(adv) and adv['title'] == 'Awakening' and adv['audioAct'] == 1, json.dumps(adv))
        # pause with 'a' then no advance past act end
        pg.keyboard.press('a'); poll(pg, "() => window.__AETHERION__.autoTour === false", timeout=5)
        pg.evaluate("() => { window.__AETHERION__.actTime = 23.2; }")  # Awakening dur 24
        # poll until actTime > 25 (i.e., past end) using audio clock
        past = poll(pg, "() => { const a = window.__AETHERION__; return (a.actTime > 25.0) ? {act: a.actIndex, actTime: +a.actTime.toFixed(2), auto: a.autoTour} : null; }", timeout=25, interval=0.3)
        ck('autotour_paused_no_advance_past_end', bool(past) and past['act'] == 1 and past['auto'] is False, json.dumps(past))
        # ---- 3. Manifesto: open (autoTour still OFF); AUTO TOUR button -> ON; clock runs, auto-tour waits; close -> advances
        pg.click('#aboutBtn'); poll(pg, "() => window.__AETHERION__.aboutOpen", timeout=15)
        s0 = pg.evaluate("() => ({text: document.getElementById('aboutAutoBtn').textContent, pressed: document.getElementById('aboutAutoBtn').getAttribute('aria-pressed'), auto: window.__AETHERION__.autoTour})")
        pg.click('#aboutAutoBtn'); poll(pg, "() => window.__AETHERION__.autoTour === true", timeout=5)
        s1 = pg.evaluate("() => ({text: document.getElementById('aboutAutoBtn').textContent, pressed: document.getElementById('aboutAutoBtn').getAttribute('aria-pressed'), auto: window.__AETHERION__.autoTour})")
        pg.click('#aboutAutoBtn'); poll(pg, "() => window.__AETHERION__.autoTour === false", timeout=5)
        s2 = pg.evaluate("() => ({text: document.getElementById('aboutAutoBtn').textContent, pressed: document.getElementById('aboutAutoBtn').getAttribute('aria-pressed'), auto: window.__AETHERION__.autoTour})")
        pg.click('#aboutAutoBtn'); poll(pg, "() => window.__AETHERION__.autoTour === true", timeout=5)
        s3 = pg.evaluate("() => ({text: document.getElementById('aboutAutoBtn').textContent, pressed: document.getElementById('aboutAutoBtn').getAttribute('aria-pressed'), auto: window.__AETHERION__.autoTour})")
        ck('manifesto_auto_tour_button_toggles_off_on', s0['text'] == 'AUTO TOUR · OFF' and s0['pressed'] == 'false' and s1['text'] == 'AUTO TOUR · ON' and s1['pressed'] == 'true' and s2['text'] == 'AUTO TOUR · OFF' and s3['text'] == 'AUTO TOUR · ON', f"{s0} -> {s1} -> {s2} -> {s3}")
        # while open: act clock must advance past 24 (Awakening dur) but stay on act 1; audio running & non-silent; session delta == actTime delta
        pg.evaluate("() => { window.__AETHERION__.actTime = 23.2; }")
        m0 = pg.evaluate("() => { const a = window.__AETHERION__; const lv = a.audio.getLevels(); return {act: a.actIndex, actTime: +a.actTime.toFixed(3), sc: +a.audio.getSessionClock().elapsed.toFixed(3), level: lv.level, ctx: a.audio._ctx.state, t: performance.now()}; }")
        m1 = poll(pg, "() => { const a = window.__AETHERION__; if (a.actTime > 24.8) { const lv = a.audio.getLevels(); return {act: a.actIndex, actTime: +a.actTime.toFixed(3), sc: +a.audio.getSessionClock().elapsed.toFixed(3), level: lv.level, ctx: a.audio._ctx.state, aboutOpen: a.aboutOpen, captionVis: document.getElementById('caption').classList.contains('is-visible'), t: performance.now()}; } return null; }", timeout=25, interval=0.25)
        if not m1: m1 = pg.evaluate("() => { const a = window.__AETHERION__; const lv = a.audio.getLevels(); return {act: a.actIndex, actTime: a.actTime, sc: a.audio.getSessionClock().elapsed, level: lv.level, ctx: a.audio._ctx.state, aboutOpen: a.aboutOpen, captionVis: document.getElementById('caption').classList.contains('is-visible'), t: performance.now()}; }")
        d_act = m1['actTime'] - m0['actTime']; d_sc = m1['sc'] - m0['sc']
        ck('manifesto_open_clock_audio_continue_autotour_waits', m1['aboutOpen'] and m1['act'] == 1 and m0['act'] == 1 and m1['actTime'] > 24.0 and abs(d_act - d_sc) < 0.15 and m1['ctx'] == 'running' and m1['level'] > 0.005 and m1['captionVis'] is False, f"act {m0['act']}->{m1['act']} actTime {m0['actTime']}->{m1['actTime']} (Awakening ends at 24.0) d_act={d_act:.3f} d_session={d_sc:.3f} ctx={m1['ctx']} level={m1['level']:.3f} captionVis={m1['captionVis']}")
        ev['notes']['manifesto_wait'] = {'m0': m0, 'm1': m1}
        # close via Escape -> focus aboutBtn, auto-tour should advance to next act since actTime > 24
        pg.keyboard.press('Escape')
        cl = poll(pg, "() => { const a = window.__AETHERION__; return (!a.aboutOpen && document.activeElement && document.activeElement.id === 'aboutBtn') ? true : null; }", timeout=15)
        ck('manifesto_escape_closes_focus_aboutBtn', bool(cl))
        adv2 = poll(pg, "() => { const a = window.__AETHERION__; return (a.actIndex !== 1 && a.autoTour) ? {act: a.actIndex, title: document.getElementById('heroTitle').textContent} : null; }", timeout=30)
        ck('autotour_advances_after_manifesto_closed', bool(adv2), json.dumps(adv2))
        # ---- 4. caption timing vs AudioContext session clock without forcing actTime
        pg.keyboard.press('a')  # ensure auto off? toggle; manual nav below also pauses
        poll(pg, "() => window.__AETHERION__.autoTour === false || window.__AETHERION__.autoTour === true", timeout=3)
        pg.keyboard.press('3')  # manual nav -> Orbit, pauses auto-tour
        poll(pg, "() => window.__AETHERION__.actIndex === 2", timeout=15)
        sw = pg.evaluate("() => { const a = window.__AETHERION__; const sc = a.audio.getSessionClock(); return {t: performance.now(), actTime: a.actTime, sc: sc.elapsed, avail: sc.available, auto: a.autoTour}; }")
        samples = []
        t0 = time.time()
        while time.time() - t0 < 40:
            s = pg.evaluate("() => { const a = window.__AETHERION__; const c = document.getElementById('caption'); const sc = a.audio.getSessionClock(); return {wall: performance.now(), frame: a.frameCount, actTime: +a.actTime.toFixed(3), sc: +sc.elapsed.toFixed(3), vis: c.classList.contains('is-visible'), op: +parseFloat(getComputedStyle(c).opacity).toFixed(2), text: document.getElementById('captionText').textContent.slice(0, 24)}; }")
            samples.append(s)
            if s['vis'] and s['op'] > 0.9: break
            time.sleep(0.2)
        cap = samples[-1]
        lag = cap['sc'] - cap['actTime']
        ev['notes']['caption_clock'] = {'switch': sw, 'at_visible': cap, 'session_minus_actTime_lag_s': round(lag, 3), 'samples': samples[:6]}
        ck('caption_visible_in_voice_window', cap['vis'] and cap['op'] > 0.9 and 2.15 <= cap['actTime'] <= 3.2 and 'Every orbit' in cap['text'], json.dumps(cap))
        ck('act_clock_tracks_audio_session_clock', lag >= -0.05 and lag < 1.2 and abs(cap['sc'] - sw['sc'] - (cap['actTime'] - sw['actTime'])) <= 0.35, f"lag(session-actTime)={lag:+.3f}s at caption visible; switch actTime={sw['actTime']} sc={sw['sc']} -> at_visible actTime={cap['actTime']} sc={cap['sc']} (wall {round((cap['wall']-sw['t'])/1000,2)}s)")
        logs_main = [l for l in logs if l[0] in ('error', 'pageerror')]
        ck('no_console_or_page_errors', len(logs_main) == 0, str(logs_main[:3]))
        ev['notes']['console_warnings'] = [l for l in logs if l[0] == 'warning'][:8]
        ctx.close()

        # ---- 5. reduced motion: camera static incl. FOV after entering & switching acts
        ctx = b.new_context(viewport={'width': 1280, 'height': 720}, reduced_motion='reduce'); pg = ctx.new_page()
        pg.goto(URL + '?quality=low&adaptive=0', wait_until='load', timeout=120000)
        poll(pg, "() => document.body.classList.contains('is-ready')", timeout=110)
        pg.focus('#enterBtn'); pg.keyboard.press('Enter')
        poll(pg, "() => !window.__AETHERION__.attract && window.__AETHERION__.actTime > 0.3", timeout=40)
        rs = []
        for _ in range(6):
            rs.append(pg.evaluate("() => { const a = window.__AETHERION__; return {act: a.actIndex, t: +a.actTime.toFixed(2), fov: +a.cam.fov.toFixed(4), yaw: +a.cam.yaw.toFixed(4), pitch: +a.cam.pitch.toFixed(4), dist: +a.cam.dist.toFixed(4), targetY: +a.cam.targetY.toFixed(4), targetX: +a.cam.targetX.toFixed(4), auto: a.autoTour}; }"))
            time.sleep(1.6)
        ev['notes']['reduced_enter_samples'] = rs
        drift_enter = {k: round(max(x[k] for x in rs) - min(x[k] for x in rs), 5) for k in ('fov','yaw','pitch','dist','targetY','targetX')}
        ck('reduced_motion_camera_static_after_enter', all(v < 1e-4 for k, v in drift_enter.items() if k != 'fov'), json.dumps(drift_enter))
        ck('reduced_motion_fov_static_after_enter', drift_enter['fov'] < 1e-4, f"FOV drifted {drift_enter['fov']} deg over ~{rs[-1]['t']-rs[0]['t']:.1f}s act time: {[x['fov'] for x in rs]} (README: camera damping disabled under reduced motion)")
        # switch to Rift (act 3 via key 4) and sample fov
        pg.keyboard.press('4'); poll(pg, "() => window.__AETHERION__.actIndex === 3", timeout=15)
        r4 = []
        for _ in range(4):
            r4.append(pg.evaluate("() => { const a = window.__AETHERION__; return {t: +a.actTime.toFixed(2), fov: +a.cam.fov.toFixed(4), yaw: +a.cam.yaw.toFixed(4), targetY: +a.cam.targetY.toFixed(4)}; }"))
            time.sleep(1.5)
        ev['notes']['reduced_rift_samples'] = r4
        ck('reduced_motion_fov_static_on_act_switch', (max(x['fov'] for x in r4) - min(x['fov'] for x in r4)) < 1e-4, f"after switch to Rift fov samples: {[x['fov'] for x in r4]} (target 39.5)")
        ctx.close(); b.close()
    ev['passed'] = sum(1 for v in ev['checks'].values() if v); ev['total'] = len(ev['checks'])
    (OUT / 'probe_autotour_clock.json').write_text(json.dumps(ev, indent=2))
    print(f"PROBE FOLLOWUP: {ev['passed']}/{ev['total']} passed")
    for k, v in ev['checks'].items(): print(('PASS ' if v else 'FAIL ') + k + (f"  [{ev['notes'].get(k)}]" if not v else ''))
    print('notes:', json.dumps({k: ev['notes'][k] for k in ('caption_clock', 'reduced_enter_samples', 'reduced_rift_samples') if k in ev['notes']}, indent=1)[:2200])

if __name__ == '__main__':
    main()
