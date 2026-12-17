#!/usr/bin/env python3
"""Independent Round-3 functional probe on LIVE URL, strict CSP (NO bypass_csp), polling via page.evaluate only.
Covers: boot, skip CTA keyboard (Enter & Space), focus traps/inert, all acts (keys/arrows/timeline click),
captions & clock vs AudioContext session (no forcing actTime), auto-tour advance/pause, Manifesto (Escape,
AUTO TOUR button, clock keeps running while open, auto-tour waits, audio keeps playing), surge (canvas click,
Space), drag/wheel/reset/dblclick, mute/unmute, hide/show UI, reveal pill, quality/soft, reduced motion,
?tour=0, fallbacks (no WebGL2, shader error, no AudioContext, no-JS).
"""
import json, time, sys
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path('/home/ubuntu/.t3/scratch/2026-12-16-goal-3d-s-tier-5-b8da3eac')
OUT = ROOT / 'review/technical-round3/evidence'
SHOTS = ROOT / 'review/technical-round3/shots'
URL = 'https://aetherion.sohail-remote.top/'

def poll(pg, js, timeout=60, interval=0.25, cond=None):
    t0 = time.time(); last = None
    while time.time() - t0 < timeout:
        try:
            last = pg.evaluate(js)
            if cond(last) if cond else last:
                return last
        except Exception as e:
            last = f'ERR:{e}'
        time.sleep(interval)
    return last

def snap(pg):
    return pg.evaluate("""() => {
        const a = window.__AETHERION__; const lv = a.audio ? a.audio.getLevels() : null;
        const ctx = a.audio ? a.audio._ctx : null;
        return {act: a.actIndex, title: document.getElementById('heroTitle').textContent, kicker: document.getElementById('heroKicker').textContent,
          quote: document.getElementById('heroQuote').textContent, docTitle: document.title, attract: a.attract, autoTour: a.autoTour,
          audioStarted: a.audioStarted, muted: a.audioMuted, ctxState: ctx ? ctx.state : 'none', audioAct: a.audio ? a.audio.act : null,
          sessionClock: a.audio && a.audio.getSessionClock ? a.audio.getSessionClock() : null, actTime: a.actTime, level: lv ? lv.level : 0,
          bass: lv ? lv.bass : 0, mid: lv ? lv.mid : 0, treble: lv ? lv.treble : 0, binsNonZero: lv && lv.bins ? Array.from(lv.bins).filter(x => x > 0).length : 0,
          surge: a.surge, waves: a.waves.length, userYaw: a.userYaw, userPitch: a.userPitch, userZoom: a.userZoom,
          camYaw: a.cam.yaw, camPitch: a.cam.pitch, camDist: a.cam.dist, camTargetY: a.cam.targetY, camTargetX: a.cam.targetX, camFov: a.cam.fov,
          captionVisible: document.getElementById('caption').classList.contains('is-visible'), captionText: document.getElementById('captionText').textContent,
          captionLabel: document.getElementById('captionLabel').textContent, captionOpacity: parseFloat(getComputedStyle(document.getElementById('caption')).opacity),
          uiHidden: a.uiHidden, aboutOpen: a.aboutOpen, uiInert: document.getElementById('ui').inert, introInert: document.getElementById('intro').inert, aboutInert: document.getElementById('about').inert,
          active: document.activeElement ? (document.activeElement.id || document.activeElement.tagName) : null, frameCount: a.frameCount, quality: a.quality, renderScale: a.renderScale,
          soundPressed: document.getElementById('soundBtn').getAttribute('aria-pressed'), soundText: document.querySelector('#soundBtn .sound-state').textContent,
          autoPressed: document.getElementById('autoBtn').getAttribute('aria-pressed'), autoText: document.querySelector('#autoBtn .auto-state').textContent,
          aboutAutoPressed: document.getElementById('aboutAutoBtn').getAttribute('aria-pressed'), aboutAutoText: document.getElementById('aboutAutoBtn').textContent,
          statusText: document.getElementById('statusText').textContent, toast: document.getElementById('toast').textContent,
          ariaCurrent: Array.from(document.querySelectorAll('.chapter')).map(e => e.getAttribute('aria-current')) };
    }""")

def new_ctx(browser, w=1280, h=720, mobile=False, touch=False, dpr=1, reduced_motion=None, java_script_enabled=True):
    kw = dict(viewport={'width': w, 'height': h}, device_scale_factor=dpr, has_touch=touch, is_mobile=mobile, java_script_enabled=java_script_enabled)
    if reduced_motion: kw['reduced_motion'] = reduced_motion
    return browser.new_context(**kw)

def attach(ev, pg, label):
    ev.setdefault('console', []); ev.setdefault('pageerrors', []); ev.setdefault('requests', []); ev.setdefault('failed', [])
    pg.on('console', lambda m: ev['console'].append({'page': label, 'type': m.type, 'text': m.text[:240]}) if m.type in ('error', 'warning') else None)
    pg.on('pageerror', lambda e: ev['pageerrors'].append({'page': label, 'error': str(e)}))
    pg.on('request', lambda r: ev['requests'].append({'page': label, 'url': r.url, 'type': r.resource_type}))
    pg.on('requestfailed', lambda r: ev['failed'].append({'page': label, 'url': r.url, 'failure': r.failure}))

def main():
    ev = {'url': URL, 'checks': {}, 'notes': {}, 'console': [], 'pageerrors': [], 'requests': [], 'failed': []}
    ck = lambda name, ok, note='': (ev['checks'].__setitem__(name, bool(ok)), ev['notes'].__setitem__(name, note) if note else None)
    def save():
        ev['passed'] = sum(1 for v in ev['checks'].values() if v); ev['total'] = len(ev['checks'])
        (OUT / 'probe_functional.json').write_text(json.dumps(ev, indent=2))
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True, args=[
            '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist',
            '--autoplay-policy=no-user-gesture-required', '--disable-dev-shm-usage'])
        # ================= MAIN DESKTOP (strict CSP, normal page) =================
        ctx = new_ctx(browser); pg = ctx.new_page(); attach(ev, pg, 'desktop')
        pg.add_init_script("window.__cspv = []; document.addEventListener('securitypolicyviolation', e => window.__cspv.push({d:e.violatedDirective, b:e.blockedURI}));")
        resp = pg.goto(URL + '?quality=low&adaptive=0', wait_until='load', timeout=120000)
        ready = poll(pg, "() => document.body.classList.contains('is-ready')", timeout=90)
        ck('desktop_boot_ready_low', ready, f'status={resp.status}')
        s0 = snap(pg)
        ck('desktop_initial_attract_state', s0['attract'] and s0['act'] == 2 and s0['uiInert'] and not s0['introInert'] and s0['aboutInert'], json.dumps({k: s0[k] for k in ('attract','act','uiInert','introInert','aboutInert','autoTour','quality','ctxState')}))
        ck('no_audiocontext_before_gesture', s0['ctxState'] == 'none' and s0['level'] == 0, s0['ctxState'])
        ev['notes']['initial_title'] = s0['title']; ev['notes']['doc_title_initial'] = s0['docTitle']
        # intro focus trap with keyboard
        pg.focus('#enterBtn')
        seq = []
        for _ in range(4):
            pg.keyboard.press('Tab'); seq.append(pg.evaluate("() => document.activeElement && document.activeElement.id"))
        ev['notes']['intro_tab_cycle'] = seq
        ck('intro_focus_trap_cycles_buttons', all(x in ('enterBtn', 'skipBtn') for x in seq) and len(set(seq)) == 2, str(seq))
        # Space activates focused Skip CTA -> enters at Orbit (act 2) natively
        pg.focus('#skipBtn')
        pg.keyboard.press('Space')
        st = poll(pg, "() => { const a = window.__AETHERION__; return (!a.attract && a.actIndex === 2 && document.body.classList.contains('is-entered')) ? {act:a.actIndex, title:document.getElementById('heroTitle').textContent, active:document.activeElement && (document.activeElement.id||document.activeElement.tagName)} : null; }", timeout=30)
        ck('keyboard_space_skip_enters_orbit', bool(st) and st['title'] == 'Orbit', str(st))
        s1 = snap(pg)
        ck('enter_inerts_intro_uninerts_hud', s1['introInert'] and not s1['uiInert'] and not s1['attract'], f"introInert={s1['introInert']} uiInert={s1['uiInert']}")
        # audio running + non-silent
        aud = poll(pg, "() => { const a = window.__AETHERION__; if (!a.audio || !a.audio._ctx) return null; const c = a.audio._ctx; const lv = a.audio.getLevels(); return (c.state === 'running' && lv.level > 0.01 && lv.binsNonZero > 0) ? {state: c.state, level: lv.level, bass: lv.bass, mid: lv.mid, treble: lv.treble, binsNonZero: Array.from(lv.bins).filter(x => x > 0).length, sampleRate: c.sampleRate} : null; }", timeout=40)
        ck('audio_running_and_non_silent_after_skip', bool(aud), json.dumps(aud))
        ev['notes']['audio'] = aud
        # keys 1..5
        act_expect = {1: (0, 'Genesis'), 2: (1, 'Awakening'), 3: (2, 'Orbit'), 4: (3, 'Rift'), 5: (4, 'Eternity')}
        keys_res = {}
        for k, (idx, title) in act_expect.items():
            pg.keyboard.press(str(k))
            ok = poll(pg, f"() => window.__AETHERION__.actIndex === {idx} && document.getElementById('heroTitle').textContent === '{title}'", timeout=15)
            s = snap(pg)
            keys_res[k] = {'ok': bool(ok), 'act': s['act'], 'title': s['title'], 'kicker': s['kicker'], 'docTitle': s['docTitle'], 'audioAct': s['audioAct'], 'ariaCurrent': s['ariaCurrent'], 'autoTour': s['autoTour']}
        ck('keys_1_to_5_switch_all_acts', all(v['ok'] and v['audioAct'] == v['act'] and v['ariaCurrent'][v['act']] == 'true' for v in keys_res.values()), json.dumps({k: v['title'] for k, v in keys_res.items()}))
        ev['notes']['keys_1_to_5'] = keys_res
        # arrow keys
        pg.keyboard.press('ArrowLeft')
        al = poll(pg, "() => window.__AETHERION__.actIndex === 3", timeout=10); s = snap(pg)
        pg.keyboard.press('ArrowRight')
        ar = poll(pg, "() => window.__AETHERION__.actIndex === 4", timeout=10); s2 = snap(pg)
        ck('arrow_keys_switch_acts', bool(al) and bool(ar) and s2['title'] == 'Eternity', f"left->Rift={s['title']} right->Eternity={s2['title']}")
        # timeline click -> Rift (4th chapter index 3) pauses auto tour
        pg.evaluate("() => window.__AETHERION__.toggleAuto(true)")  # ensure auto ON
        pg.click('.chapter[data-act="3"]')
        tl = poll(pg, "() => window.__AETHERION__.actIndex === 3 && document.getElementById('heroTitle').textContent === 'Rift'", timeout=20)
        s = snap(pg)
        ck('timeline_click_act_and_pauses_autotour', bool(tl) and s['autoTour'] is False and s['autoPressed'] == 'false' and s['autoText'] == 'AUTO OFF' and 'TOUR PAUSED' in s['toast'], f"autoTour={s['autoTour']} toast={s['toast']!r}")
        # manual nav (key) pauses tour too
        pg.keyboard.press('a') if s['autoTour'] is False else None
        poll(pg, "() => window.__AETHERION__.autoTour === true", timeout=5)
        pg.keyboard.press('2')
        poll(pg, "() => window.__AETHERION__.actIndex === 1", timeout=10)
        s = snap(pg)
        ck('manual_key_nav_pauses_autotour', s['autoTour'] is False and s['autoPressed'] == 'false', f"autoTour={s['autoTour']}")
        # ===== caption + audio session clock on Orbit (real time, no forcing) =====
        pg.keyboard.press('3')
        poll(pg, "() => window.__AETHERION__.actIndex === 2", timeout=10)
        # mark right after switch
        t_wall0 = time.time()
        m0 = pg.evaluate("() => { const a = window.__AETHERION__; const sc = a.audio.getSessionClock(); return {actTime: a.actTime, sc: sc.elapsed, scAvail: sc.available, ctx: a.audio._ctx.state, now: performance.now()}; }")
        # wait for caption visible
        cap = poll(pg, "() => { const a = window.__AETHERION__; if (document.getElementById('caption').classList.contains('is-visible')) { const sc = a.audio.getSessionClock(); return {actTime: a.actTime, sc: sc.elapsed, wall: performance.now(), text: document.getElementById('captionText').textContent, label: document.getElementById('captionLabel').textContent, opacity: parseFloat(getComputedStyle(document.getElementById('caption')).opacity)}; } return null; }", timeout=25, interval=0.15)
        ck('caption_visible_on_orbit', bool(cap) and 'Every orbit bends the shape of time.' in cap['text'] and cap['label'] == 'THE ORACLE // TRANSMISSION 03', str(cap))
        if cap:
            dt_wall = (cap['wall'] - m0['now']) / 1000.0
            # The act clock must follow the AudioContext session clock (actTime - sessionElapsed ~ 0) and
            # the caption must appear at the voice-window start (2.4 s - 0.18 s). Wall time is recorded for
            # info only: under heavy host CPU contention Chromium's AudioContext clock itself can lag wall time.
            ck('caption_follows_audio_session_clock_not_wall', abs(cap['actTime'] - cap['sc']) < 0.15 and 2.1 <= cap['actTime'] <= 3.1 and cap['opacity'] > 0.3, f"wall_dt={dt_wall:.2f}s audio_session_dt={cap['sc']-m0['sc']:.2f}s actTime={cap['actTime']:.2f}s session={cap['sc']:.2f}s delta={cap['actTime']-cap['sc']:+.2f}s")
            ev['notes']['caption_clock'] = {'wall_dt': round(dt_wall, 3), 'session_dt': round(cap['sc'] - m0['sc'], 3), 'actTime_at_visible': round(cap['actTime'], 3), 'session_at_visible': round(cap['sc'], 3), 'delta': round(cap['actTime'] - cap['sc'], 3), 'caption': cap['text']}
        # check caption hides after window (local > start+dur+1.25 = 7.8) - wait until actTime > 8.4 and check hidden
        hidden = poll(pg, "() => { const a = window.__AETHERION__; if (a.actTime > 8.6) return {actTime: a.actTime, sc: a.audio.getSessionClock().elapsed, vis: document.getElementById('caption').classList.contains('is-visible')}; return null; }", timeout=20, interval=0.3)
        ck('caption_hides_after_voice_window', bool(hidden) and hidden['vis'] is False and abs(hidden['actTime'] - hidden['sc']) < 0.3, str(hidden))
        # ===== auto-tour advance & pause =====
        pg.keyboard.press('a')  # toggle ON if off
        poll(pg, "() => window.__AETHERION__.autoTour === true", timeout=5)
        # set act to Eternity and place actTime near its end (26 s); clock is audio-session driven
        pg.keyboard.press('5'); poll(pg, "() => window.__AETHERION__.actIndex === 4", timeout=10)
        pg.evaluate("() => { const a = window.__AETHERION__; a.actTime = 25.4; }")
        adv = poll(pg, "() => { const a = window.__AETHERION__; return (a.actIndex === 0 && a.autoTour) ? {act: a.actIndex, actTime: a.actTime, title: document.getElementById('heroTitle').textContent, audioAct: a.audio.act} : null; }", timeout=20)
        ck('autotour_advances_at_act_end', bool(adv) and adv['title'] == 'Genesis' and adv['audioAct'] == 0, str(adv))
        # pause with 'a' then verify no advance
        pg.keyboard.press('a'); poll(pg, "() => window.__AETHERION__.autoTour === false", timeout=5)
        pg.evaluate("() => { window.__AETHERION__.actTime = 21.5; }")  # Genesis dur 22
        time.sleep(3.0)
        sp = snap(pg)
        ck('autotour_paused_no_advance', sp['act'] == 0 and sp['autoTour'] is False and sp['actTime'] > 22.0, f"act={sp['act']} actTime={sp['actTime']:.2f} autoTour={sp['autoTour']}")
        # ===== Manifesto: open, focus trap, inert, clock/audio keep running, auto-tour waits, AUTO TOUR button, Esc =====
        pg.keyboard.press('a'); poll(pg, "() => window.__AETHERION__.autoTour === true", timeout=5)  # auto ON
        pg.click('#aboutBtn')
        opened = poll(pg, "() => { const a = window.__AETHERION__; return a.aboutOpen && document.getElementById('about').classList.contains('is-open'); }", timeout=15)
        s = snap(pg)
        ck('manifesto_opens_focus_close_inerts_hud', bool(opened) and s['active'] == 'aboutClose' and s['aboutInert'] is False and s['uiInert'] is True, f"active={s['active']} aboutInert={s['aboutInert']} uiInert={s['uiInert']}")
        cyc = []
        for _ in range(4):
            pg.keyboard.press('Tab'); cyc.append(pg.evaluate("() => document.activeElement && (document.activeElement.id || document.activeElement.tagName)"))
        ev['notes']['manifesto_tab_cycle'] = cyc
        ck('manifesto_focus_trap', all(x in ('aboutClose', 'aboutAutoBtn') for x in cyc) and len(set(cyc)) == 2, str(cyc))
        # Manifesto AUTO TOUR button toggles off and on
        b0 = snap(pg)
        pg.click('#aboutAutoBtn'); poll(pg, "() => window.__AETHERION__.autoTour === false", timeout=5)
        b1 = snap(pg)
        pg.click('#aboutAutoBtn'); poll(pg, "() => window.__AETHERION__.autoTour === true", timeout=5)
        b2 = snap(pg)
        ck('manifesto_auto_tour_button_toggles', b0['autoTour'] and not b1['autoTour'] and b1['aboutAutoPressed'] == 'false' and b1['aboutAutoText'] == 'AUTO TOUR · OFF' and b2['autoTour'] and b2['aboutAutoPressed'] == 'true' and b2['aboutAutoText'] == 'AUTO TOUR · ON', f"{b0['aboutAutoText']} -> {b1['aboutAutoText']} -> {b2['aboutAutoText']}")
        # while Manifesto open: actTime advances, audio keeps playing, auto-tour waits at end
        pg.evaluate("() => { const a = window.__AETHERION__; a.actTime = 21.2; }")  # Genesis dur 22, just before end
        m_prev = pg.evaluate("() => { const a = window.__AETHERION__; const lv = a.audio.getLevels(); return {actTime: a.actTime, sc: a.audio.getSessionClock().elapsed, t: performance.now(), level: lv.level, ctx: a.audio._ctx.state, act: a.actIndex, frames: a.frameCount}; }")
        m_post = poll(pg, "() => { const a = window.__AETHERION__; if (a.actTime > 22.6) { const lv = a.audio.getLevels(); return {actTime: a.actTime, sc: a.audio.getSessionClock().elapsed, t: performance.now(), level: lv.level, ctx: a.audio._ctx.state, act: a.actIndex, captionVis: document.getElementById('caption').classList.contains('is-visible'), aboutOpen: a.aboutOpen, frames: a.frameCount}; } return null; }", timeout=25, interval=0.25)
        if not m_post: m_post = pg.evaluate("() => { const a = window.__AETHERION__; const lv = a.audio.getLevels(); return {actTime: a.actTime, sc: a.audio.getSessionClock().elapsed, t: performance.now(), level: lv.level, ctx: a.audio._ctx.state, act: a.actIndex, captionVis: document.getElementById('caption').classList.contains('is-visible'), aboutOpen: a.aboutOpen, frames: a.frameCount}; }")
        dt = (m_post['t'] - m_prev['t']) / 1000.0
        ck('manifesto_clock_and_audio_continue_autotour_waits', m_post['aboutOpen'] and m_post['act'] == 0 and m_post['actTime'] - m_prev['actTime'] > 1.4 and m_post['actTime'] > 22.0 and abs((m_post['actTime'] - m_prev['actTime']) - (m_post['sc'] - m_prev['sc'])) < 0.2 and m_post['ctx'] == 'running' and m_post['captionVis'] is False, f"act {m_prev['act']}->{m_post['act']} actTime {m_prev['actTime']:.2f}->{m_post['actTime']:.2f} (would have advanced at 22) session_dt={m_post['sc']-m_prev['sc']:.2f} wall_dt={dt:.2f} level={m_post['level']:.3f} ctx={m_post['ctx']}")
        ev['notes']['manifesto_wait'] = {'prev': m_prev, 'post': m_post}
        # close with Escape -> focus returns aboutBtn, inert restored, auto-tour advances since actTime > duration
        pg.keyboard.press('Escape')
        closed = poll(pg, "() => { const a = window.__AETHERION__; return (!a.aboutOpen && document.getElementById('about').inert && !document.getElementById('ui').inert && document.activeElement && document.activeElement.id === 'aboutBtn') ? true : null; }", timeout=15)
        s = snap(pg)
        ck('manifesto_escape_closes_restores_focus_inert', bool(closed), f"active={s['active']} aboutInert={s['aboutInert']} uiInert={s['uiInert']}")
        adv2 = poll(pg, "() => { const a = window.__AETHERION__; return (a.actIndex !== 0 && a.autoTour) ? {act: a.actIndex, title: document.getElementById('heroTitle').textContent} : null; }", timeout=25)
        ck('autotour_advances_after_manifesto_closed', bool(adv2), str(adv2))
        # ===== hide/show UI and reveal pill =====
        pg.keyboard.press('h')
        hid = poll(pg, "() => document.body.classList.contains('ui-hidden') && window.__AETHERION__.uiHidden", timeout=10)
        pill = pg.evaluate("() => { const b = document.getElementById('uiReveal'); const r = b.getBoundingClientRect(); const cs = getComputedStyle(b); return {w: r.width, h: r.height, fs: parseFloat(cs.fontSize), vis: cs.visibility, op: cs.opacity, pe: cs.pointerEvents, text: b.textContent.trim()}; }")
        ck('hide_ui_shows_reveal_pill_44px_9_5px', bool(hid) and pill['h'] >= 44 and pill['w'] >= 44 and pill['fs'] >= 9.5 and pill['vis'] == 'visible', json.dumps(pill))
        pg.click('#uiReveal')
        shown = poll(pg, "() => !document.body.classList.contains('ui-hidden') && !window.__AETHERION__.uiHidden", timeout=10)
        ck('reveal_pill_click_restores_ui', bool(shown))
        # ===== mute/unmute via key and button =====
        pg.evaluate("() => { const a = window.__AETHERION__; a.noteActivity(); }")
        pg.keyboard.press('m')
        muted = poll(pg, "() => { const a = window.__AETHERION__; const lv = a.audio.getLevels(); return (a.audioMuted && document.getElementById('soundBtn').getAttribute('aria-pressed') === 'false' && lv.level === 0) ? {muted: a.audioMuted, text: document.querySelector('#soundBtn .sound-state').textContent, level: lv.level, status: document.getElementById('statusText').textContent, ctx: a.audio._ctx.state} : null; }", timeout=15)
        ck('mute_key_mutes_levels_and_relabels', bool(muted) and muted['text'] == 'SOUND OFF' and muted['ctx'] == 'running', json.dumps(muted))
        pg.keyboard.press('m')
        unmuted = poll(pg, "() => { const a = window.__AETHERION__; const lv = a.audio.getLevels(); return (!a.audioMuted && lv.level > 0.005 && document.getElementById('soundBtn').getAttribute('aria-pressed') === 'true') ? {muted: a.audioMuted, text: document.querySelector('#soundBtn .sound-state').textContent, level: lv.level} : null; }", timeout=20)
        ck('unmute_key_restores_audio', bool(unmuted), json.dumps(unmuted))
        pg.click('#soundBtn')
        poll(pg, "() => window.__AETHERION__.audioMuted === true", timeout=10)
        s_off = snap(pg)
        pg.click('#soundBtn')
        poll(pg, "() => { const a = window.__AETHERION__; return a.audioMuted === false && a.audio.getLevels().level > 0.005; }", timeout=20)
        ck('sound_button_toggles_mute', s_off['muted'] and s_off['soundPressed'] == 'false' and s_off['soundText'] == 'SOUND OFF')
        # ===== surge: canvas click + Space =====
        pg.evaluate("() => { const a = window.__AETHERION__; a.surge = 0; a.waves = []; }")
        pg.mouse.click(640, 420)
        surge_click = poll(pg, "() => { const a = window.__AETHERION__; return (a.surge > 0.3 && a.waves.length > 0) ? {surge: a.surge, waves: a.waves.length} : null; }", timeout=10, interval=0.12)
        ck('canvas_click_triggers_surge', bool(surge_click), json.dumps(surge_click))
        time.sleep(1.2)
        pg.evaluate("() => { const a = window.__AETHERION__; a.surge = 0; a.waves = []; document.activeElement && document.activeElement.blur && document.activeElement.blur(); }")
        pg.keyboard.press('Space')
        surge_space = poll(pg, "() => { const a = window.__AETHERION__; return (a.surge > 0.3 && a.waves.length > 0) ? {surge: a.surge, waves: a.waves.length} : null; }", timeout=10, interval=0.12)
        ck('space_key_triggers_surge', bool(surge_space), json.dumps(surge_space))
        # ===== drag, wheel, reset, dblclick =====
        pg.evaluate("() => { const a = window.__AETHERION__; a.userYaw = 0; a.userPitch = 0; a.userZoom = 1; a.noteActivity(); }")
        pg.mouse.move(640, 430); pg.mouse.down(); pg.mouse.move(800, 500, steps=6); pg.mouse.up()
        drag = poll(pg, "() => { const a = window.__AETHERION__; return (Math.abs(a.userYaw) > 0.1 && Math.abs(a.userPitch) > 0.02) ? {yaw: a.userYaw, pitch: a.userPitch} : null; }", timeout=10)
        ck('drag_orbits_camera', bool(drag), json.dumps(drag))
        pg.mouse.move(640, 420); pg.mouse.wheel(0, -350)
        wheel = poll(pg, "() => { const a = window.__AETHERION__; return (Math.abs(a.userZoom - 1) > 0.05) ? {zoom: a.userZoom} : null; }", timeout=10)
        ck('wheel_zooms_camera', bool(wheel), json.dumps(wheel))
        pg.keyboard.press('r')
        reset = poll(pg, "() => { const a = window.__AETHERION__; return (a.userYaw === 0 && a.userPitch === 0 && a.userZoom === 1) ? true : null; }", timeout=10)
        ck('r_key_resets_view', bool(reset) and 'RECALIBRATED' in snap(pg)['toast'], snap(pg)['toast'])
        # dblclick reset
        pg.mouse.move(640, 430); pg.mouse.down(); pg.mouse.move(720, 460, steps=4); pg.mouse.up()
        poll(pg, "() => Math.abs(window.__AETHERION__.userYaw) > 0.05", timeout=10)
        pg.mouse.dblclick(640, 420)
        dbl = poll(pg, "() => { const a = window.__AETHERION__; return (a.userYaw === 0 && a.userPitch === 0 && a.userZoom === 1) ? true : null; }", timeout=10)
        ck('double_click_resets_view', bool(dbl))
        # ===== CSP violations / console =====
        ev['notes']['csp_violations_desktop'] = pg.evaluate("() => window.__cspv || []")
        ck('desktop_no_csp_violations', len(ev['notes']['csp_violations_desktop']) == 0, str(ev['notes']['csp_violations_desktop']))
        ck('desktop_no_page_errors', len([e for e in ev['pageerrors'] if e['page'] == 'desktop']) == 0, str(ev['pageerrors']))
        ck('desktop_no_console_errors', len([c for c in ev['console'] if c['page'] == 'desktop' and c['type'] == 'error']) == 0, str([c for c in ev['console'] if c['page'] == 'desktop' and c['type'] == 'error'][:3]))
        ev['notes']['console_warnings_desktop'] = [c for c in ev['console'] if c['page'] == 'desktop' and c['type'] == 'warning'][:12]
        ck('desktop_requests_all_same_origin', all(r['url'].startswith(URL) for r in ev['requests'] if r['page'] == 'desktop'), str([r for r in ev['requests'] if r['page'] == 'desktop' and not r['url'].startswith(URL)][:3]))
        ev['notes']['desktop_requests_unique'] = sorted(set(r['url'].replace(URL, '/') for r in ev['requests'] if r['page'] == 'desktop'))
        ck('desktop_no_failed_requests', len([f for f in ev['failed'] if f['page'] == 'desktop']) == 0, str([f for f in ev['failed'] if f['page'] == 'desktop'][:3]))
        try:
            pg.screenshot(path=str(SHOTS / 'desktop_orbit_after_probes.png'), timeout=90000)
        except Exception as e:
            ev['notes']['desktop_screenshot_error'] = str(e)[:200]
        ctx.close(); save()
        # ================= REDUCED MOTION context (desktop) =================
        ctx = new_ctx(browser, 1280, 720, reduced_motion='reduce'); pg = ctx.new_page(); attach(ev, pg, 'reduced')
        pg.goto(URL + '?quality=low&adaptive=0', wait_until='load', timeout=120000)
        r_ready = poll(pg, "() => document.body.classList.contains('is-ready')", timeout=90)
        rs0 = snap(pg)
        ck('reduced_motion_autotour_off_before_enter', bool(r_ready) and rs0['autoTour'] is False and rs0['autoPressed'] == 'false' and rs0['autoText'] == 'AUTO OFF', f"autoTour={rs0['autoTour']} text={rs0['autoText']}")
        pg.focus('#enterBtn'); pg.keyboard.press('Enter')
        poll(pg, "() => !window.__AETHERION__.attract && window.__AETHERION__.audioStarted", timeout=30)
        time.sleep(2.0)
        cam_samples = []
        poll(pg, "() => window.__AETHERION__.actTime > 0.4", timeout=20)
        t_start = pg.evaluate("() => window.__AETHERION__.actTime")
        for _ in range(4):
            cam_samples.append(pg.evaluate("() => { const a = window.__AETHERION__; return {t: a.actTime, yaw: a.cam.yaw, pitch: a.cam.pitch, dist: a.cam.dist, targetY: a.cam.targetY, targetX: a.cam.targetX, fov: a.cam.fov, auto: a.autoTour}; }"))
            poll(pg, f"() => window.__AETHERION__.actTime > {t_start + 0.5}", timeout=10)
            t_start = pg.evaluate("() => window.__AETHERION__.actTime")
        drift = {k: max(s[k] for s in cam_samples) - min(s[k] for s in cam_samples) for k in ('yaw','pitch','dist','targetY','targetX','fov')}
        ev['notes']['reduced_camera_samples'] = cam_samples
        ck('reduced_motion_camera_static_incl_targetY', all(v < 1e-6 for v in drift.values()) and cam_samples[-1]['t'] - cam_samples[0]['t'] > 1.2 and cam_samples[-1]['auto'] is False, json.dumps({'drift': drift, 'actTime_advance': cam_samples[-1]['t'] - cam_samples[0]['t']}))
        pg.evaluate("() => { window.__AETHERION__.actTime = 25.0; }")
        time.sleep(2.5)
        rs = snap(pg)
        ck('reduced_motion_no_autotour_advance_at_act_end', rs['act'] == 0 and rs['autoTour'] is False, f"act={rs['act']} actTime={rs['actTime']:.1f}")
        anim = pg.evaluate("() => { const dot = getComputedStyle(document.querySelector('.status-dot')); const btn = getComputedStyle(document.getElementById('enterBtn'), '::before'); return {dotAnim: dot.animationName, dotDur: dot.animationDuration, beforeDisplay: btn.display, introVis: document.body.classList.contains('is-intro')}; }")
        ck('reduced_motion_css_animations_disabled', anim['dotAnim'] == 'none' and anim['beforeDisplay'] == 'none', json.dumps(anim))
        ctx.close(); save()

        # ================= ?tour=0 =================
        ctx = new_ctx(browser, 1280, 720); pg = ctx.new_page(); attach(ev, pg, 'tour0')
        pg.goto(URL + '?quality=low&adaptive=0&tour=0', wait_until='load', timeout=120000)
        poll(pg, "() => document.body.classList.contains('is-ready')", timeout=90)
        pg.focus('#enterBtn'); pg.keyboard.press('Enter')
        poll(pg, "() => !window.__AETHERION__.attract", timeout=30)
        s = snap(pg)
        ck('tour0_query_disables_autotour', s['autoTour'] is False and s['autoPressed'] == 'false' and s['autoText'] == 'AUTO OFF', f"autoTour={s['autoTour']} text={s['autoText']}")
        ck('tour0_no_console_errors', len([c for c in ev['console'] if c['page'] == 'tour0' and c['type'] == 'error']) == 0, str([c for c in ev['console'] if c['page'] == 'tour0'][:3]))
        ctx.close(); save()

        # ================= FALLBACK: WebGL2 unavailable =================
        ctx = new_ctx(browser, 1280, 720); pg = ctx.new_page(); attach(ev, pg, 'nowebgl')
        pg.add_init_script("const _g = HTMLCanvasElement.prototype.getContext; HTMLCanvasElement.prototype.getContext = function(t, ...r) { if (t === 'webgl2' || t === 'webgl') return null; return _g.call(this, t, ...r); };")
        pg.goto(URL + '?quality=low&adaptive=0', wait_until='load', timeout=120000)
        fb = poll(pg, "() => { const f = document.getElementById('fallback'); return (!f.hidden && document.body.classList.contains('is-fallback')) ? {hidden: f.hidden, text: f.innerText.replace(/\\s+/g,' ').slice(0,220), detail: document.getElementById('fallbackDetail').textContent, cls: document.body.className} : null; }", timeout=45)
        ck('webgl2_unavailable_shows_graceful_fallback', bool(fb) and 'WEBGL2' in fb['text'], str(fb))
        ck('webgl2_fallback_no_page_errors', len([e for e in ev['pageerrors'] if e['page'] == 'nowebgl']) == 0, str([e for e in ev['pageerrors'] if e['page'] == 'nowebgl']))
        ctx.close(); save()

        # ================= FALLBACK: shader compile error =================
        ctx = new_ctx(browser, 1280, 720); pg = ctx.new_page(); attach(ev, pg, 'badshader')
        pg.add_init_script("const _gsp = WebGL2RenderingContext.prototype.getShaderParameter; let once = true; WebGL2RenderingContext.prototype.getShaderParameter = function(sh, p) { if (p === this.COMPILE_STATUS && once) { once = false; return false; } return _gsp.call(this, sh, p); }; const _gsl = WebGL2RenderingContext.prototype.getShaderInfoLog; WebGL2RenderingContext.prototype.getShaderInfoLog = function() { return 'simulated compile error'; };")
        pg.goto(URL + '?quality=low&adaptive=0', wait_until='load', timeout=120000)
        fb2 = poll(pg, "() => { const f = document.getElementById('fallback'); return (!f.hidden && document.body.classList.contains('is-fallback')) ? {text: f.innerText.replace(/\\s+/g,' ').slice(0,160), detail: document.getElementById('fallbackDetail').textContent} : null; }", timeout=45)
        ck('shader_compile_error_shows_fallback_with_detail', bool(fb2) and 'simulated compile error' in (fb2['detail'] or ''), str(fb2))
        ck('shader_compile_error_no_uncaught_pageerror', len([e for e in ev['pageerrors'] if e['page'] == 'badshader']) == 0, str([e for e in ev['pageerrors'] if e['page'] == 'badshader']))
        ev['notes']['shader_error_console'] = [c for c in ev['console'] if c['page'] == 'badshader'][:3]
        ctx.close(); save()

        # ================= FALLBACK: no AudioContext =================
        ctx = new_ctx(browser, 1280, 720); pg = ctx.new_page(); attach(ev, pg, 'noaudio')
        pg.add_init_script("try { Object.defineProperty(window, 'AudioContext', { value: undefined, configurable: true }); Object.defineProperty(window, 'webkitAudioContext', { value: undefined, configurable: true }); } catch (e) {}")
        pg.goto(URL + '?quality=low&adaptive=0', wait_until='load', timeout=120000)
        ok = poll(pg, "() => document.body.classList.contains('is-ready')", timeout=90)
        pg.focus('#enterBtn'); pg.keyboard.press('Enter')
        poll(pg, "() => !window.__AETHERION__.attract", timeout=30)
        time.sleep(1.0)
        na = snap(pg)
        pg.keyboard.press('3'); poll(pg, "() => window.__AETHERION__.actIndex === 2", timeout=10)
        na2 = snap(pg)
        ck('no_audiocontext_visuals_still_work_and_status_silent', bool(ok) and na['attract'] is False and na['audioStarted'] is False and na['audioAct'] == 0 and na2['title'] == 'Orbit' and 'SILENT' in na2['statusText'], json.dumps({k: na2[k] for k in ('title','audioStarted','muted','statusText','soundPressed','ctxState')}))
        ck('no_audiocontext_no_page_errors', len([e for e in ev['pageerrors'] if e['page'] == 'noaudio']) == 0, str([e for e in ev['pageerrors'] if e['page'] == 'noaudio']))
        ev['notes']['noaudio_console'] = [c for c in ev['console'] if c['page'] == 'noaudio'][:6]
        ctx.close(); save()

        # ================= NO-JS =================
        ctx = new_ctx(browser, 1280, 720, java_script_enabled=False); pg = ctx.new_page()
        pg.goto(URL + '/', wait_until='load', timeout=60000)
        try:
            ns = pg.evaluate("() => { const el = document.querySelector('.noscript'); if (!el) return null; const r = el.getBoundingClientRect(); const cs = getComputedStyle(el); return {text: el.textContent.trim().slice(0,120), w: r.width, h: r.height, display: cs.display, visibility: cs.visibility, bodyText: document.body.innerText.slice(0, 300)}; }")
        except Exception as e:
            ns = None; ev['notes']['noscript_eval_error'] = str(e)[:160]
        if ns is None:
            try:
                txt = pg.inner_text('body')
                ns = {'text': txt[:300], 'w': 1, 'h': 1}
            except Exception as e:
                ns = {'text': '', 'err': str(e)[:100]}
        ck('nojs_shows_noscript_enable_message', bool(ns) and 'Please enable JavaScript' in (ns.get('text') or '') and (ns.get('h') or 0) > 0, json.dumps(ns)[:400])
        ev['notes']['noscript'] = ns
        ctx.close(); save()

        browser.close()
    # requests summary across contexts
    ev['notes']['all_requests_count'] = len(ev['requests'])
    ev['notes']['external_requests'] = [r for r in ev['requests'] if not r['url'].startswith(URL)]
    ck('zero_external_requests_all_contexts', len(ev['notes']['external_requests']) == 0, str(ev['notes']['external_requests'][:3]))
    ev['passed'] = sum(1 for v in ev['checks'].values() if v); ev['total'] = len(ev['checks'])
    (OUT / 'probe_functional.json').write_text(json.dumps(ev, indent=2))
    print(f"PROBE FUNCTIONAL: {ev['passed']}/{ev['total']} passed")
    for k, v in ev['checks'].items():
        print(('PASS ' if v else 'FAIL ') + k + (f"  [{ev['notes'].get(k)}]" if not v else ''))
    print('notes keys:', {k: ev['notes'][k] for k in ('caption_clock', 'intro_tab_cycle', 'manifesto_tab_cycle', 'desktop_requests_unique', 'console_warnings_desktop') if k in ev['notes']})
    print('all checks:', json.dumps(ev['checks'], indent=0))

if __name__ == '__main__':
    main()
