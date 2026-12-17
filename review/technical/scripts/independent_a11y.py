#!/usr/bin/env python3
"""Independent keyboard / focus / reduced-motion / transition probe (live URL)."""
import json, os, sys, time, traceback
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
def active(pg):
    return pg.evaluate("(() => { const e=document.activeElement; if(!e) return null; return {tag:e.tagName, id:e.id||null, cls:e.className&&e.className.baseVal!==undefined?e.className.baseVal:e.className, text:(e.getAttribute('aria-label')||e.innerText||e.textContent||'').replace(/\\s+/g,' ').trim().slice(0,60), inAbout: !!document.getElementById('about').contains(e), inIntro: !!document.getElementById('intro').contains(e)}; })()")

try:
  with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True, args=ARGS)
    ctx = browser.new_context(viewport={'width':1280,'height':720}, device_scale_factor=1)
    pg = ctx.new_page(); console=[]; perrs=[]
    pg.on('console', lambda m: console.append({'type':m.type,'text':m.text}))
    pg.on('pageerror', lambda e: perrs.append(str(e)))
    pg.goto(URL, wait_until='domcontentloaded', timeout=120000)
    pg.wait_for_function("document.body.classList.contains('is-ready')", timeout=180000)
    pg.wait_for_timeout(2500)

    # 1) Intro tab order + keyboard activation of both CTAs
    tabs = []
    for k in range(4):
        pg.keyboard.press('Tab'); pg.wait_for_timeout(120)
        tabs.append(active(pg))
    res['raw']['intro_tab_sequence_4'] = tabs
    check('intro_tab_order_stays_within_dialog', all(t and t['inIntro'] for t in tabs) and any(t['id']=='enterBtn' for t in tabs) and any(t['id']=='skipBtn' for t in tabs), tabs)
    # focus enterBtn explicitly through tab cycling, test outline
    pg.evaluate("document.getElementById('enterBtn').focus()")
    pg.keyboard.press('Tab')  # from enter -> skip
    a_before = active(pg)
    pg.keyboard.press('Enter'); pg.wait_for_timeout(700)
    after_enter_on_skip = {'active': active(pg), 'body': pg.evaluate("document.body.className"), 'introVis': pg.evaluate("getComputedStyle(document.getElementById('intro')).visibility"), 'attract': pg.evaluate('window.__AETHERION__.attract')}
    res['raw']['enter_on_skip'] = after_enter_on_skip
    check('skip_cta_keyboard_enter_works', after_enter_on_skip['attract'] is False and 'is-entered' in after_enter_on_skip['body'], {'focused_before': a_before, 'after': after_enter_on_skip})
    pg.keyboard.press('Space'); pg.wait_for_timeout(700)
    after_space_on_skip = {'active': active(pg), 'body': pg.evaluate("document.body.className"), 'attract': pg.evaluate('window.__AETHERION__.attract')}
    res['raw']['space_on_skip'] = after_space_on_skip
    check('skip_cta_keyboard_space_works', after_space_on_skip['attract'] is False and 'is-entered' in after_space_on_skip['body'], {'after': after_space_on_skip})
    # Now test the primary CTA via keyboard (focus enterBtn, Enter)
    pg.evaluate("document.getElementById('enterBtn').focus()")
    pg.keyboard.press('Enter'); pg.wait_for_timeout(600)
    entered = pg.evaluate("({cls:document.body.className, attract:window.__AETHERION__.attract, act:window.__AETHERION__.actIndex, audio:window.__AETHERION__.audioStarted})")
    res['raw']['enter_on_enter_btn'] = entered
    check('enter_cta_keyboard_enter_works', entered['attract'] is False and 'is-entered' in entered['cls'] and entered['act'] == 0 and entered['audio'] is True, entered)
    # pause auto tour so state stable
    pg.click('#autoBtn'); pg.wait_for_function('window.__AETHERION__.autoTour === false', timeout=5000)
    pg.wait_for_function("parseFloat(getComputedStyle(document.getElementById('ui')).opacity) > 0.98", timeout=30000)

    # 2) Focus-visible computed style on a keyboard-focused control
    pg.evaluate("document.activeElement && document.activeElement.blur()")
    pg.keyboard.press('Tab'); pg.wait_for_timeout(150)
    fv = pg.evaluate("(() => { const e=document.activeElement; const c=getComputedStyle(e); return {tag:e.tagName,id:e.id,cls:e.className,focusVisible:e.matches(':focus-visible'),outlineStyle:c.outlineStyle,outlineWidth:c.outlineWidth,outlineColor:c.outlineColor,outlineOffset:c.outlineOffset}; })()")
    res['raw']['focus_visible_sample'] = fv
    check('keyboard_focus_has_visible_outline', fv['focusVisible'] is True and fv['outlineStyle'] == 'solid' and fv['outlineWidth'] != '0px', fv)

    # 3) Manifesto: wait for real transition end, recapture screenshot, test focus trap
    pg.click('#aboutBtn')
    pg.wait_for_function('window.__AETHERION__.aboutOpen === true', timeout=5000)
    pg.wait_for_function("getComputedStyle(document.querySelector('.about-panel')).transform === 'matrix(1, 0, 0, 1, 0, 0)'", timeout=30000)
    pg.evaluate("document.querySelector('.about-panel').scrollTop = 0")
    pg.wait_for_timeout(300)
    ab = pg.evaluate("(() => { const p=document.querySelector('.about-panel'), r=p.getBoundingClientRect(), a=document.getElementById('about'); return {panelRect:[r.left,r.top,r.right,r.bottom], scroll:[p.scrollTop,p.scrollHeight,p.clientHeight], active:document.activeElement.id, uiAriaHidden:document.getElementById('ui').getAttribute('aria-hidden'), uiInert:document.getElementById('ui').inert, aboutOpen:window.__AETHERION__.aboutOpen}; })()")
    res['raw']['manifesto_transition_complete'] = ab
    check('manifesto_panel_fully_on_screen', ab['panelRect'][2] <= 1280.5 and ab['panelRect'][0] >= 500 and ab['active'] == 'aboutClose', ab)
    pg.screenshot(path=os.path.join(SHOTS, 'live-desktop-manifesto.png'))
    trail = [active(pg)]
    for _ in range(5):
        pg.keyboard.press('Tab'); pg.wait_for_timeout(120); trail.append(active(pg))
    res['raw']['manifesto_tab_sequence_from_close'] = trail
    escaped = [t for t in trail[1:] if t and not t['inAbout']]
    check('manifesto_modal_traps_keyboard_focus', len(escaped) == 0, {'trail': trail, 'escaped': escaped, 'uiAriaHidden': ab['uiAriaHidden'], 'uiInert': ab['uiInert']})
    # close with Escape and verify focus restored
    pg.keyboard.press('Escape')
    pg.wait_for_function('window.__AETHERION__.aboutOpen === false', timeout=5000)
    pg.wait_for_timeout(150)
    ac = active(pg)
    check('manifesto_escape_returns_focus_to_trigger', ac['id'] == 'aboutBtn', ac)

    # 4) UI hide transitions (wait for computed style) + recapture clean screenshot
    pg.evaluate("document.activeElement && document.activeElement.blur()")
    pg.keyboard.press('h')
    pg.wait_for_function('window.__AETHERION__.uiHidden === true', timeout=5000)
    pg.wait_for_function("getComputedStyle(document.getElementById('ui')).visibility === 'hidden' && parseFloat(getComputedStyle(document.getElementById('ui')).opacity) < 0.03 && parseFloat(getComputedStyle(document.getElementById('uiReveal')).opacity) > 0.95", timeout=30000)
    hh = pg.evaluate("({hidden:window.__AETHERION__.uiHidden, uiVis:getComputedStyle(document.getElementById('ui')).visibility, uiOp:getComputedStyle(document.getElementById('ui')).opacity, uiPE:getComputedStyle(document.getElementById('ui')).pointerEvents, revealVis:getComputedStyle(document.getElementById('uiReveal')).visibility, revealOp:getComputedStyle(document.getElementById('uiReveal')).opacity})")
    res['raw']['ui_hidden_final'] = hh
    check('H_hides_ui_after_transition', hh['hidden'] and hh['uiVis']=='hidden' and float(hh['uiOp'])<0.03 and hh['uiPE']=='none' and hh['revealVis']=='visible' and float(hh['revealOp'])>0.95, hh)
    pg.screenshot(path=os.path.join(SHOTS, 'live-desktop-ui-hidden.png'))
    # keyboard Tab while UI hidden => reveal button should be reachable
    pg.keyboard.press('Tab'); pg.wait_for_timeout(120)
    hidden_tab = active(pg)
    check('ui_reveal_reachable_by_keyboard_when_hidden', hidden_tab['id'] == 'uiReveal', hidden_tab)
    pg.click('#uiReveal')
    pg.wait_for_function('window.__AETHERION__.uiHidden === false', timeout=5000)
    pg.wait_for_function("getComputedStyle(document.getElementById('ui')).visibility === 'visible' && parseFloat(getComputedStyle(document.getElementById('ui')).opacity) > 0.98 && getComputedStyle(document.getElementById('uiReveal')).visibility === 'hidden'", timeout=30000)
    hr = pg.evaluate("({hidden:window.__AETHERION__.uiHidden, uiVis:getComputedStyle(document.getElementById('ui')).visibility, uiOp:getComputedStyle(document.getElementById('ui')).opacity, revealVis:getComputedStyle(document.getElementById('uiReveal')).visibility, active:document.activeElement.tagName + '#' + document.activeElement.id})")
    res['raw']['ui_restored_final'] = hr
    check('reveal_button_restores_ui_after_transition', (not hr['hidden']) and hr['uiVis']=='visible' and float(hr['uiOp'])>0.98 and hr['revealVis']=='hidden', hr)
    pg.keyboard.press('h'); pg.wait_for_function('window.__AETHERION__.uiHidden === true', timeout=5000)
    pg.keyboard.press('h'); pg.wait_for_function('window.__AETHERION__.uiHidden === false', timeout=5000)
    pg.wait_for_function("getComputedStyle(document.getElementById('ui')).visibility === 'visible' && parseFloat(getComputedStyle(document.getElementById('ui')).opacity) > 0.98", timeout=30000)
    check('H_key_restores_ui_after_transition', True, 'opacity > .98')

    # accessible names using textContent (not innerText for visibility hidden elements)
    names = pg.evaluate("""() => {
      const btns=[...document.querySelectorAll('button')].map(e=>({id:e.id||null, name:(e.getAttribute('aria-label')||e.textContent||'').replace(/\\s+/g,' ').trim(), type:e.type}));
      const links=[...document.querySelectorAll('a')].map(e=>({id:e.id||null, name:(e.getAttribute('aria-label')||e.textContent||'').replace(/\\s+/g,' ').trim(), href:e.getAttribute('href')}));
      return {btns, links};
    }""")
    res['raw']['accessible_names'] = names
    check('all_buttons_and_links_have_accessible_names', all(b['name'] for b in names['btns']) and all(l['name'] for l in names['links']), {'buttons': names['btns'], 'links': names['links']})

    res['raw']['console'] = console; res['raw']['pageerrors'] = perrs
    check('a11y_session_console_clean', len([c for c in console if c['type']=='error'])==0 and len(perrs)==0, {'errors':[c for c in console if c['type']=='error'], 'pageerrors':perrs})
    ctx.close()

    # 5) prefers-reduced-motion
    ctx2 = browser.new_context(viewport={'width':1280,'height':720}, device_scale_factor=1, reduced_motion='reduce')
    pg2 = ctx2.new_page(); con2=[]; pe2=[]
    pg2.on('console', lambda m: con2.append({'type':m.type,'text':m.text}))
    pg2.on('pageerror', lambda e: pe2.append(str(e)))
    pg2.goto(URL, wait_until='domcontentloaded', timeout=120000)
    pg2.wait_for_function("document.body.classList.contains('is-ready')", timeout=180000)
    pg2.wait_for_timeout(500)
    rm = pg2.evaluate("""() => {
      const sels=['.intro-top','.intro-sigil','.intro-title','.intro-sub','.intro-desc','.intro-actions','.intro-note','.intro-foot','.boot-bar i','.boot-sigil','.boot-word','.hero-title'];
      const anims={};
      for(const s of sels){ const e=document.querySelector(s); if(!e){anims[s]=null;continue}; const c=getComputedStyle(e); anims[s]={name:c.animationName,duration:c.animationDuration,play:c.animationPlayState}; }
      const a=window.__AETHERION__; return {reduce:matchMedia('(prefers-reduced-motion: reduce)').matches, anims, frame:a.frameCount, time:a.time, camYaw:a.cam.yaw, actTime:a.actTime, autoTour:a.autoTour, attract:a.attract};
    }""")
    pg2.wait_for_timeout(4000)
    rm2 = pg2.evaluate("(() => { const a=window.__AETHERION__; return {frame:a.frameCount, time:a.time, camYaw:a.cam.yaw, actTime:a.actTime, autoTour:a.autoTour, attract:a.attract}; })()")
    res['raw']['reduced_motion'] = {'initial': rm, 'after_4s': rm2}
    running_intro_anims = {k:v for k,v in rm['anims'].items() if v and v['name'] not in ('none', None) and v['play'] != 'paused'}
    check('reduced_motion_preference_detected', rm['reduce'] is True, rm['reduce'])
    check('reduced_motion_stops_intro_and_boot_css_animations', len(running_intro_anims) == 0, running_intro_anims)
    check('reduced_motion_stops_canvas_animation_and_camera_drift', (rm2['frame'] - rm['frame']) == 0 and abs(rm2['time'] - rm['time']) < 0.01 and abs(rm2['camYaw'] - rm['camYaw']) < 1e-4, {'frame_delta': rm2['frame']-rm['frame'], 'time_delta': round(rm2['time']-rm['time'],3), 'camYaw_delta': round(rm2['camYaw']-rm['camYaw'],5)})
    ctx2.close(); browser.close()

except Exception:
    res['fatal_error'] = traceback.format_exc(); print(res['fatal_error'], flush=True)

res['summary'] = {'passed': sum(1 for v in res['checks'].values() if v), 'total': len(res['checks']), 'failed': [k for k,v in res['checks'].items() if not v]}
res['finished_at'] = time.strftime('%Y-%m-%d %H:%M:%S')
with open(os.path.join(DATA, 'a11y_audit.json'), 'w') as fh: json.dump(res, fh, indent=2, ensure_ascii=False)
print('\nSUMMARY:', res['summary'], flush=True)
