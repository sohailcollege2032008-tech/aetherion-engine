#!/usr/bin/env python3
"""Independent live functional/network/accessibility probe for AETHERION (live URL)."""
import json, time, os, sys, traceback
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright
from PIL import Image
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
OUT = os.path.join(ROOT, 'review', 'technical')
SHOTS = os.path.join(OUT, 'screenshots')
DATA = os.path.join(OUT, 'data')
LOGS = os.path.join(OUT, 'logs')
for d in (SHOTS, DATA, LOGS): os.makedirs(d, exist_ok=True)
ORIGIN = 'https://aetherion.sohail-remote.top'
URL = ORIGIN + '/?quality=low&adaptive=0'
ARGS = ['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist','--autoplay-policy=no-user-gesture-required','--disable-dev-shm-usage']
EXPECTED_ACTS = [('Genesis','ACT I — THE VOID'),('Awakening','ACT II — IGNITION'),('Orbit','ACT III — ORBIT'),('Rift','ACT IV — THE RIFT'),('Eternity','ACT V — ETERNITY')]
VOICE = [
    ('Before the first light, there was the engine.', 4.30),
    ('We gave it a heart of fire.', 3.65),
    ('Every orbit bends the shape of time.', 4.15),
    ('Step closer. The horizon is listening.', 4.70),
    ('Made of nothing. Built to be remembered.', 5.05),
]

result = {'url': URL, 'started_at': time.strftime('%Y-%m-%d %H:%M:%S'), 'checks': {}, 'notes': {}, 'raw': {}}
requests, responses, failed, console, pageerrors, dialogs, external_attempts = [], [], [], [], [], [], []

def check(name, cond, note=''):
    ok = bool(cond)
    result['checks'][name] = ok
    if note != '': result['notes'][name] = note
    print(('PASS ' if ok else 'FAIL ') + name + ((' | ' + str(note)) if note != '' else ''), flush=True)
    return ok

def wait_frames(pg, n=1, timeout=60000):
    base = pg.evaluate('window.__AETHERION__.frameCount')
    pg.wait_for_function(f'window.__AETHERION__.frameCount >= {base + n}', timeout=timeout)

def shot(pg, name):
    p = os.path.join(SHOTS, name)
    pg.screenshot(path=p)
    return p

def img_stats(path):
    im = np.asarray(Image.open(path).convert('RGB'), dtype=np.float32) / 255.0
    lum = 0.2126*im[:,:,0] + 0.7152*im[:,:,1] + 0.0722*im[:,:,2]
    return {'std_lum': round(float(lum.std()), 4), 'mean_lum': round(float(lum.mean()), 4),
            'p99_lum': round(float(np.percentile(lum, 99)), 4), 'max_rgb': round(float(im.max()), 4),
            'bright_frac_gt_0.5': round(float((lum > 0.5).mean()), 5),
            'nonblack_frac_gt_0.02': round(float((lum > 0.02).mean()), 4)}

try:
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True, args=ARGS)
        ctx = browser.new_context(viewport={'width': 1280, 'height': 720}, device_scale_factor=1)
        pg = ctx.new_page()
        pg.on('request', lambda r: requests.append({'url': r.url, 'method': r.method, 'type': r.resource_type, 'is_navigation': r.is_navigation_request()}))
        pg.on('response', lambda r: responses.append({'url': r.url, 'status': r.status, 'type': r.request.resource_type, 'ct': r.headers.get('content-type'), 'len': r.headers.get('content-length'), 'enc': r.headers.get('content-encoding')}))
        pg.on('requestfailed', lambda r: failed.append({'url': r.url, 'failure': r.failure, 'type': r.request.resource_type}))
        pg.on('console', lambda m: console.append({'type': m.type, 'text': m.text}))
        pg.on('pageerror', lambda e: pageerrors.append(str(e)))
        pg.on('dialog', lambda d: (dialogs.append({'type': d.type, 'message': d.message}), d.dismiss()))
        def route(r):
            u = r.request.url
            if u.startswith(ORIGIN + '/') or u.startswith('data:') or u.startswith('blob:'):
                r.continue_()
            else:
                external_attempts.append({'url': u, 'type': r.request.resource_type})
                r.abort()
        pg.route('**/*', route)

        # ---------- NAVIGATION / BOOT ----------
        t0 = time.time()
        pg.goto(URL, wait_until='domcontentloaded', timeout=120000)
        t_dcl = time.time() - t0
        pg.wait_for_function("document.body.classList.contains('is-ready')", timeout=180000)
        t_ready = time.time() - t0
        pg.wait_for_load_state('load', timeout=30000)
        pg.wait_for_timeout(2500)  # CSS intro entrance animations
        wait_frames(pg, 1)
        t_boot = {'domcontentloaded_s': round(t_dcl, 2), 'is_ready_s': round(t_ready, 2), 'after_anim_s': round(time.time()-t0, 2)}
        result['raw']['boot'] = t_boot
        check('boot_ready_within_60s_swiftshader', t_ready < 60, t_boot)

        # network audit (all requests generated across the whole session so far; updated at end too)
        perf_res = pg.evaluate("performance.getEntriesByType('resource').map(e=>({name:e.name, initiatorType:e.initiatorType, transferSize:e.transferSize, encodedBodySize:e.encodedBodySize, duration:Math.round(e.duration)}))")
        dom_refs = pg.evaluate("""[...document.querySelectorAll('[src],[href]')].map(e=>({tag:e.tagName, attr:e.getAttribute('src')?'src':'href', val:e.getAttribute('src')||e.getAttribute('href')}))""")
        result['raw']['perf_resources_initial'] = perf_res
        result['raw']['dom_refs_initial'] = dom_refs
        allowed_paths = {'/', '/index.html', '/css/style.css', '/favicon.svg', '/js/main.js', '/js/math.js', '/js/gl.js', '/js/geometry.js', '/js/shaders.js', '/js/acts.js', '/js/audio.js'}
        def url_ok(u):
            p = urlparse(u)
            if p.scheme not in ('https','http'): return p.scheme in ('data','blob')
            return f'{p.scheme}://{p.netloc}' == ORIGIN and (p.path in allowed_paths or p.path == '')
        req_ok = all(url_ok(r['url']) for r in requests)
        same_origin = [r for r in requests if r['url'].startswith(ORIGIN + '/')]
        check('all_requests_same_origin_and_route', req_ok, {'total': len(requests), 'same_origin': len(same_origin), 'urls': [r['url'].replace(ORIGIN,'') for r in requests]})
        check('zero_external_requests_or_attempts', len(external_attempts) == 0 and all(r['url'].startswith(ORIGIN + '/') for r in requests), {'attempted_external': external_attempts})
        allowed_types = {'document','stylesheet','script','other'}
        type_set = sorted(set(r['type'] for r in requests))
        check('only_document_stylesheet_script_svg_requests', set(type_set) <= allowed_types and all(urlparse(r['url']).path in ('/', '/index.html', '/css/style.css', '/favicon.svg') or urlparse(r['url']).path.endswith('.js') for r in same_origin), {'types': {t: sum(1 for r in requests if r['type']==t) for t in type_set}, 'count': len(requests), 'urls': sorted(set(urlparse(r['url']).path for r in same_origin))})
        resp_ok = all(r['status'] == 200 for r in responses if r['url'].startswith(ORIGIN + '/') and urlparse(r['url']).path != '/favicon.ico')
        check('all_live_responses_http_200', resp_ok, [{'status': r['status'], 'path': urlparse(r['url']).path, 'type': r['type']} for r in responses])
        bad_ct = [r for r in responses if (urlparse(r['url']).path.endswith('.js') and 'javascript' not in (r['ct'] or '')) or (urlparse(r['url']).path.endswith('.css') and 'text/css' not in (r['ct'] or '')) or (urlparse(r['url']).path.endswith('.svg') and 'image/svg' not in (r['ct'] or '')) or ((urlparse(r['url']).path in ('/','/index.html')) and 'text/html' not in (r['ct'] or ''))]
        check('live_content_types_correct', len(bad_ct) == 0, bad_ct)
        check('dom_external_references_absent', all((r['val'].startswith('#') or r['val'].startswith('css/') or r['val'].startswith('js/') or r['val'] == 'favicon.svg') for r in dom_refs), dom_refs)

        # ---------- INTRO / WEBGL / STATIC CLAIMS ----------
        info0 = pg.evaluate("""() => {
          const a = window.__AETHERION__, gl = a.gl, dbg = gl.getExtension('WEBGL_debug_renderer_info');
          const progs = Object.entries(a.prog).map(([k,p]) => ({k, linked: gl.getProgramParameter(p.program, gl.LINK_STATUS) === true}));
          return {
            bodyClass: document.body.className,
            glIsWebGL2: gl instanceof WebGL2RenderingContext,
            glVersion: gl.getParameter(gl.VERSION), glsl: gl.getParameter(gl.SHADING_LANGUAGE_VERSION),
            renderer: dbg ? gl.getParameter(dbg.UNMASKED_RENDERER_WEBGL) : gl.getParameter(gl.RENDERER),
            vendor: dbg ? gl.getParameter(dbg.UNMASKED_VENDOR_WEBGL) : gl.getParameter(gl.VENDOR),
            glError: gl.getError(), hdr: a.hdr,
            hdrExts: {color_float: !!gl.getExtension('EXT_color_buffer_float'), color_half_float: !!gl.getExtension('EXT_color_buffer_half_float')},
            canvas: [a.canvas.width, a.canvas.height], canvasCss: [a.canvas.clientWidth, a.canvas.clientHeight],
            scene: [a.sceneW, a.sceneH], renderScale: a.renderScale, dpr: devicePixelRatio,
            progCount: progs.length, progs,
            rings: a.rings.length,
            ringMeshTris: a.rings.map(r => r.mesh.count),
            coreMeshCount: a.coreMesh.count,
            shardCount: a.shardCount, shardVerts: a.shardMesh.count,
            diskCount: a.disk.count, dustCount: a.dust.count, starsCount: a.stars.count, streaksCount: a.streaks.count,
            lightsSum: a.disk.count + a.dust.count + a.stars.count,
            tickCount: a.tickCount, tickVertsPerInstance: a.tickMesh.count,
            timelineButtons: [...document.querySelectorAll('.chapter')].map(b => ({act:b.dataset.act, label:b.getAttribute('aria-label'), text:b.innerText.replace(/\\s+/g,' ').trim()})),
            voiceLines: a.audio ? a.audio.constructor.name : null,
            frameCount: a.frameCount, quality: a.quality, adaptive: a.adaptive,
            bootVis: getComputedStyle(document.getElementById('boot')).visibility,
            introVis: getComputedStyle(document.getElementById('intro')).visibility,
            introOpacity: getComputedStyle(document.getElementById('intro')).opacity,
            enterVisible: !!document.getElementById('enterBtn').offsetParent, skipVisible: !!document.getElementById('skipBtn').offsetParent,
            introTop: document.querySelector('.intro-top').getBoundingClientRect().toJSON(),
            enterRect: document.getElementById('enterBtn').getBoundingClientRect().toJSON(),
            skipRect: document.getElementById('skipBtn').getBoundingClientRect().toJSON(),
            titleRect: document.querySelector('.intro-title').getBoundingClientRect().toJSON(),
            footRect: document.querySelector('.intro-foot').getBoundingClientRect().toJSON(),
            docTitle: document.title, lang: document.documentElement.lang,
            viewport: [innerWidth, innerHeight], scroll: [document.documentElement.scrollWidth, document.documentElement.scrollHeight],
            audioBeforeGesture: a.audioStarted, ctxBeforeGesture: a.audio ? a.audio._ctx : 'no-audio-object',
            introAria: {role: document.getElementById('intro').getAttribute('role'), modal: document.getElementById('intro').getAttribute('aria-modal'), labelledby: document.getElementById('intro').getAttribute('aria-labelledby')},
            stats: {shards: a.shardCount, disk: a.disk.count, streaks: a.streaks.count, stars: a.stars.count, dust: a.dust.count, points: a.disk.count + a.dust.count + a.stars.count, programs: progs.length},
          };
        }""")
        result['raw']['initial'] = info0
        check('webgl2_context_active', info0['glIsWebGL2'] and info0['glError'] == 0, {'version': info0['glVersion'], 'renderer': info0['renderer'], 'glError': info0['glError']})
        check('all_14_gl_programs_linked', info0['progCount'] == 14 and all(p['linked'] for p in info0['progs']), {'count': info0['progCount'], 'progs': info0['progs']})
        check('geometry_claims_match_code', info0['stats'] == {'shards':150,'disk':6800,'streaks':300,'stars':1900,'dust':620,'points':9320,'programs':14} and info0['rings'] == 5, info0['stats'])
        check('intro_visible_and_ctas_in_viewport', info0['introVis'] == 'visible' and float(info0['introOpacity']) > 0.99 and info0['enterVisible'] and info0['skipVisible'] and info0['enterRect']['top'] >= 0 and info0['enterRect']['bottom'] <= 720 and info0['footRect']['bottom'] <= 720 and info0['scroll'][0] <= 1280, {'enter': [info0['enterRect'][k] for k in ('left','top','right','bottom')], 'skip': [info0['skipRect'][k] for k in ('left','top','right','bottom')], 'foot': [info0['footRect'][k] for k in ('left','top','right','bottom')], 'overflow': info0['scroll'], 'x': info0['scroll'][0]})
        check('intro_dialog_semantics', info0['introAria'] == {'role':'dialog','modal':'true','labelledby':'introTitle'} and info0['lang'] == 'en', info0['introAria'])
        check('no_audiocontext_before_user_gesture', info0['audioBeforeGesture'] is False and info0['ctxBeforeGesture'] is None, {'started': info0['audioBeforeGesture'], 'ctx': info0['ctxBeforeGesture']})
        check('timeline_has_5_accessible_act_buttons', len(info0['timelineButtons']) == 5 and 'Act I: Genesis' == info0['timelineButtons'][0]['label'] and 'Act V: Eternity' == info0['timelineButtons'][4]['label'], [b['label'] for b in info0['timelineButtons']])
        p_intro = shot(pg, 'live-desktop-intro.png')
        st = img_stats(p_intro); result['raw']['intro_shot_stats'] = st
        check('canvas_intro_rendered_nonblank', st['std_lum'] > 0.05 and st['p99_lum'] > 0.5 and st['bright_frac_gt_0.5'] > 0.01, st)

        # FPS sample while intro (5 s wall)
        f0 = pg.evaluate('window.__AETHERION__.frameCount'); tf0 = time.time(); pg.wait_for_timeout(5000); f1 = pg.evaluate('window.__AETHERION__.frameCount'); tf1 = time.time()
        fps_intro = round((f1-f0)/(tf1-tf0), 2); result['raw']['fps_intro_wall_5s'] = fps_intro
        print('FPS at 1280x720 low (intro, 5s wall):', fps_intro, flush=True)

        # ---------- ENTER ----------
        pg.click('#enterBtn')
        pg.wait_for_function("document.body.classList.contains('is-entered') && !document.body.classList.contains('is-intro') && window.__AETHERION__.actIndex === 0", timeout=20000)
        t_enter = time.time()
        pg.wait_for_function("parseFloat(getComputedStyle(document.getElementById('ui')).opacity) > 0.98", timeout=30000)
        wait_frames(pg, 1)
        s1 = pg.evaluate("""() => { const a=window.__AETHERION__; return {act:a.actIndex, attract:a.attract, audioStarted:a.audioStarted, audioMuted:a.audioMuted, state:a.audio?._ctx?.state, sampleRate:a.audio?._ctx?.sampleRate, title:a.dom.heroTitle.textContent, kicker:a.dom.heroKicker.textContent, docTitle:document.title, introVis:getComputedStyle(a.dom.intro).visibility, introAria:a.dom.intro.getAttribute('aria-hidden'), activeEl:document.activeElement && document.activeElement.id, soundLabel:a.dom.soundBtn.getAttribute('aria-label'), soundPressed:a.dom.soundBtn.getAttribute('aria-pressed'), soundText:a.dom.soundBtn.querySelector('.sound-state').textContent, status:a.dom.statusText.textContent, auto:a.autoTour, autoPressed:a.dom.autoBtn.getAttribute('aria-pressed')}; }""")
        result['raw']['entered'] = s1
        check('enter_cta_starts_genesis', s1['act'] == 0 and s1['attract'] is False and s1['title'] == 'Genesis' and 'Genesis' in s1['docTitle'], s1)
        check('intro_hidden_after_enter', s1['introVis'] == 'hidden' and s1['introAria'] == 'true', {'vis': s1['introVis'], 'aria': s1['introAria']})
        check('audio_context_running_after_gesture', s1['audioStarted'] and s1['state'] == 'running' and s1['sampleRate'] in (44100, 48000), {'state': s1['state'], 'sr': s1['sampleRate'], 'label': s1['soundLabel'], 'pressed': s1['soundPressed']})
        # sample audio levels over ~2.5s
        lvl = []
        for _ in range(10):
            lv = pg.evaluate("(() => { const l=window.__AETHERION__.audio.getLevels(); return {level:l.level,bass:l.bass,mid:l.mid,treble:l.treble,binsMax:Math.max(...l.bins),binsLen:l.bins.length}; })()")
            lvl.append(lv); pg.wait_for_timeout(250)
        lvagg = {k: round(max(v[k] for v in lvl), 4) for k in ('level','bass','mid','treble','binsMax')}
        lvagg['binsLen'] = lvl[-1]['binsLen']; lvagg['samples'] = len(lvl)
        result['raw']['audio_levels_after_enter'] = lvagg
        check('live_audio_levels_non_silent', lvagg['level'] > 0.02 and lvagg['bass'] > 0.02 and lvagg['binsMax'] > 10 and lvagg['binsLen'] == 48, lvagg)

        # Natural clock vs audio clock after ~8s wall (SwiftShader slowdown probe)
        while time.time() - t_enter < 8.5:
            pg.wait_for_timeout(250)
        syn = pg.evaluate("""() => { const a=window.__AETHERION__; return {actTime:a.actTime, audioTime:a.audio?._ctx?.currentTime, voiceStart:2.4, voiceDuration:4.3, captionVisible:a.captionVisible, captionClass:a.dom.caption.classList.contains('is-visible'), whisper:(()=>{const l=a.audio.getLevels();return {level:l.level,bass:l.bass}})()}; }""")
        syn['wall_since_enter_s'] = round(time.time() - t_enter, 2)
        syn['actTime_lag_vs_audio_s'] = round(syn['audioTime'] - syn['actTime'], 2) if syn['audioTime'] is not None else None
        result['raw']['clock_sync_natural'] = syn
        print('natural clock sync:', syn, flush=True)
        p_act0 = shot(pg, 'live-desktop-act0-genesis.png')
        result['raw']['act0_shot_stats'] = img_stats(p_act0)

        # ---------- FIVE ACTS + CAPTIONS ----------
        for i in range(5):
            pg.keyboard.press(str(i+1))
            pg.wait_for_function(f'window.__AETHERION__.actIndex === {i}', timeout=15000)
            pg.wait_for_timeout(350)
            st_act = pg.evaluate("""(i) => { const a=window.__AETHERION__; const ch=[...document.querySelectorAll('.chapter')]; return {act:a.actIndex, title:a.dom.heroTitle.textContent, kicker:a.dom.heroKicker.textContent, quote:a.dom.heroQuote.textContent, tag:a.dom.heroTag.textContent, index:a.dom.heroActIndex.textContent, audioAct:a.audio?a.audio.act:null, audioState:a.audio ? (a.audio._ctx ? a.audio._ctx.state : null) : null, activeChapter:ch.findIndex(c=>c.classList.contains('is-active')), ariaCurrent:ch.map(c=>c.getAttribute('aria-current')), docTitle:document.title, accent:getComputedStyle(document.documentElement).getPropertyValue('--accent').trim()}; }""", i)
            exp_title, exp_kicker = EXPECTED_ACTS[i]
            check(f'act_{i+1}_key_reachable_and_synced', st_act['act'] == i and st_act['title'] == exp_title and st_act['kicker'] == exp_kicker and st_act['index'] == f"{['I','II','III','IV','V'][i]} / V" and st_act['audioAct'] == i and st_act['activeChapter'] == i and st_act['ariaCurrent'][i] == 'true' and exp_title in st_act['docTitle'], st_act)
            # caption inside oracle window, use state jump because SwiftShader is ~1 fps (natural sync measured above)
            pg.evaluate("window.__AETHERION__.actTime = 2.45")
            wait_frames(pg, 1, timeout=30000)
            cap = pg.evaluate("""() => { const a=window.__AETHERION__; const c=a.dom.caption; const r=c.getBoundingClientRect(); return {visible:a.captionVisible, cls:c.classList.contains('is-visible'), text:a.dom.captionText.textContent, label:a.dom.captionLabel.textContent, opacity:getComputedStyle(c).opacity, rect:[r.left,r.top,r.right,r.bottom], vw:innerWidth, vh:innerHeight}; }""")
            exp_text, dur = VOICE[i]
            check(f'act_{i+1}_oracle_caption_in_window', cap['visible'] and cap['cls'] and cap['text'] == f'“{exp_text}”' and f'TRANSMISSION 0{i+1}' in cap['label'] and cap['rect'][0] >= 0 and cap['rect'][2] <= 1280 and cap['rect'][3] <= 720, cap)
            if i in (0,1,2,3,4):
                shot(pg, f'live-desktop-act{i+1}-caption.png')
            # caption hides after voice window
            pg.evaluate(f"window.__AETHERION__.actTime = {2.4 + dur + 1.5}")
            wait_frames(pg, 2, timeout=30000)
            hid = pg.evaluate("({v:window.__AETHERION__.captionVisible, cls:window.__AETHERION__.dom.caption.classList.contains('is-visible'), actTime:window.__AETHERION__.actTime})")
            check(f'act_{i+1}_oracle_caption_hides_after_window', (not hid['v']) and (not hid['cls']), hid)

        # ---------- TIMELINE + ARROWS ----------
        pg.click('.chapter[data-act="3"]')
        pg.wait_for_function('window.__AETHERION__.actIndex === 3', timeout=15000)
        tl = pg.evaluate("({title:window.__AETHERION__.dom.heroTitle.textContent, audioAct:window.__AETHERION__.audio.act, active:[...document.querySelectorAll('.chapter')].findIndex(b=>b.classList.contains('is-active'))})")
        check('timeline_click_navigates_to_act4', tl == {'title':'Rift','audioAct':3,'active':3}, tl)
        pg.keyboard.press('ArrowRight'); pg.wait_for_function('window.__AETHERION__.actIndex === 4', timeout=10000)
        ar = pg.evaluate("({title:window.__AETHERION__.dom.heroTitle.textContent, audioAct:window.__AETHERION__.audio.act})")
        pg.keyboard.press('ArrowLeft'); pg.wait_for_function('window.__AETHERION__.actIndex === 3', timeout=10000)
        al = pg.evaluate("({title:window.__AETHERION__.dom.heroTitle.textContent, audioAct:window.__AETHERION__.audio.act})")
        check('arrow_keys_prev_next_acts', ar['title']=='Eternity' and ar['audioAct']==4 and al['title']=='Rift' and al['audioAct']==3, {'right': ar, 'left': al})

        # ---------- AUTO TOUR ----------
        tauto0 = pg.evaluate("({auto:window.__AETHERION__.autoTour, act:window.__AETHERION__.actIndex, pressed:window.__AETHERION__.dom.autoBtn.getAttribute('aria-pressed'), label:window.__AETHERION__.dom.autoBtn.querySelector('.auto-state').textContent, dur:[22,24,26,24,26][window.__AETHERION__.actIndex]})")
        # default autoTour should be true
        check('auto_tour_on_by_default', tauto0['auto'] is True and tauto0['pressed'] == 'true' and tauto0['label'] == 'AUTO ON', tauto0)
        pg.evaluate("window.__AETHERION__.actTime = 23.92")  # Act 4 (index 3) duration 24
        pg.wait_for_function('window.__AETHERION__.actIndex === 4', timeout=30000)
        ta1 = pg.evaluate("({act:window.__AETHERION__.actIndex, title:window.__AETHERION__.dom.heroTitle.textContent, audioAct:window.__AETHERION__.audio.act, auto:window.__AETHERION__.autoTour})")
        check('auto_tour_advances_at_act_end', ta1 == {'act':4,'title':'Eternity','audioAct':4,'auto':True}, ta1)
        pg.click('#autoBtn')
        pg.wait_for_function('window.__AETHERION__.autoTour === false', timeout=10000)
        wait_frames(pg, 1)
        tp = pg.evaluate("({auto:window.__AETHERION__.autoTour, act:window.__AETHERION__.actIndex, pressed:window.__AETHERION__.dom.autoBtn.getAttribute('aria-pressed'), label:window.__AETHERION__.dom.autoBtn.querySelector('.auto-state').textContent, toast:window.__AETHERION__.dom.toast.textContent})")
        check('auto_tour_button_pauses', tp['auto'] is False and tp['pressed'] == 'false' and tp['label'] == 'AUTO OFF' and tp['act'] == 4, tp)
        pg.evaluate("window.__AETHERION__.actTime = 27.0")
        wait_frames(pg, 3, timeout=30000)
        still = pg.evaluate("({act:window.__AETHERION__.actIndex, actTime:window.__AETHERION__.actTime, title:window.__AETHERION__.dom.heroTitle.textContent})")
        check('auto_tour_paused_does_not_advance', still['act'] == 4 and still['title'] == 'Eternity' and still['actTime'] > 27, still)
        pg.keyboard.press('a')
        pg.wait_for_function('window.__AETHERION__.autoTour === true', timeout=10000)
        pg.wait_for_function('window.__AETHERION__.actIndex === 0', timeout=30000)
        tr = pg.evaluate("({auto:window.__AETHERION__.autoTour, act:window.__AETHERION__.actIndex, pressed:window.__AETHERION__.dom.autoBtn.getAttribute('aria-pressed'), label:window.__AETHERION__.dom.autoBtn.querySelector('.auto-state').textContent, title:window.__AETHERION__.dom.heroTitle.textContent})")
        check('auto_tour_resumes_with_A_and_advances', tr['auto'] is True and tr['act'] == 0 and tr['pressed'] == 'true' and tr['label'] == 'AUTO ON' and tr['title'] == 'Genesis', tr)
        pg.click('#autoBtn'); pg.wait_for_function('window.__AETHERION__.autoTour === false', timeout=10000)

        # ---------- SURGE (click + Space) ----------
        pg.click('.chapter[data-act="2"]')
        pg.wait_for_function('window.__AETHERION__.actIndex === 2', timeout=10000)
        wait_frames(pg, 1)
        pg.evaluate("window.__AETHERION__.surge = 0; window.__AETHERION__.flash = 0; window.__AETHERION__.waves = []")
        pg.mouse.click(820, 430)
        sg1 = pg.evaluate("({surge:window.__AETHERION__.surge, waves:window.__AETHERION__.waves.length, cls:document.body.classList.contains('is-surging'), activeTag:document.activeElement.tagName, activeId:document.activeElement.id})")
        shot(pg, 'live-desktop-surge.png')
        check('canvas_click_triggers_surge', sg1['surge'] >= 0.99 and sg1['waves'] >= 1 and sg1['cls'] is True and sg1['activeTag'] != 'BUTTON', sg1)
        base_waves = sg1['waves']
        pg.keyboard.press('Space')
        sg2 = pg.evaluate("({surge:window.__AETHERION__.surge, waves:window.__AETHERION__.waves.length, cls:document.body.classList.contains('is-surging')})")
        check('space_triggers_surge', sg2['waves'] == base_waves + 1 and sg2['surge'] >= 0.99 and sg2['cls'] is True, sg2)

        # ---------- DRAG / WHEEL / RESET ----------
        pg.keyboard.press('r')
        pg.wait_for_function('window.__AETHERION__.userYaw === 0 && window.__AETHERION__.userPitch === 0 && window.__AETHERION__.userZoom === 1', timeout=10000)
        wait_frames(pg, 1)
        cam0 = pg.evaluate("({uYaw:window.__AETHERION__.userYaw, uPitch:window.__AETHERION__.userPitch, uZoom:window.__AETHERION__.userZoom, yaw:window.__AETHERION__.cam.yaw, pitch:window.__AETHERION__.cam.pitch})")
        pg.mouse.move(780, 380); pg.mouse.down(); pg.mouse.move(960, 440, steps=8); pg.mouse.up()
        pg.wait_for_timeout(120)
        cam1 = pg.evaluate("({uYaw:window.__AETHERION__.userYaw, uPitch:window.__AETHERION__.userPitch, uZoom:window.__AETHERION__.userZoom, yaw:window.__AETHERION__.cam.yaw, pitch:window.__AETHERION__.cam.pitch, dragging:document.body.classList.contains('is-dragging')})")
        check('drag_orbits_camera', abs(cam1['uYaw'] - cam0['uYaw']) > 0.4 and abs(cam1['uPitch'] - cam0['uPitch']) > 0.08, {'before': cam0, 'after': cam1})
        pg.mouse.move(800, 400); pg.mouse.wheel(0, -360)
        pg.wait_for_timeout(120)
        z1 = pg.evaluate("({uZoom:window.__AETHERION__.userZoom, yaw:window.__AETHERION__.cam.yaw, pitch:window.__AETHERION__.cam.pitch})")
        check('wheel_zooms_in', z1['uZoom'] < 0.85, z1)
        pg.keyboard.press('r')
        pg.wait_for_function('window.__AETHERION__.userYaw === 0 && window.__AETHERION__.userPitch === 0 && window.__AETHERION__.userZoom === 1', timeout=10000)
        rst = pg.evaluate("({uYaw:window.__AETHERION__.userYaw, uPitch:window.__AETHERION__.userPitch, uZoom:window.__AETHERION__.userZoom, toast:window.__AETHERION__.dom.toast.textContent})")
        check('R_key_resets_camera', rst['uYaw']==0 and rst['uPitch']==0 and rst['uZoom']==1 and 'RECALIBRATED' in rst['toast'], rst)
        # dblclick reset
        pg.mouse.move(780, 380); pg.mouse.down(); pg.mouse.move(860, 400, steps=4); pg.mouse.up()
        pg.wait_for_timeout(100)
        pg.mouse.dblclick(800, 420)
        pg.wait_for_timeout(120)
        rst2 = pg.evaluate("({uYaw:window.__AETHERION__.userYaw, uPitch:window.__AETHERION__.userPitch, uZoom:window.__AETHERION__.userZoom})")
        check('double_click_resets_camera', rst2 == {'uYaw':0,'uPitch':0,'uZoom':1}, rst2)
        wait_frames(pg, 2, timeout=30000)  # allow camera to settle for screenshots

        # ---------- MUTE / UNMUTE ----------
        pg.click('#soundBtn')
        pg.wait_for_function('window.__AETHERION__.audioMuted === true && document.body.classList.contains("is-muted")', timeout=10000)
        pg.wait_for_timeout(500)
        mt = pg.evaluate("""() => { const a=window.__AETHERION__, l=a.audio.getLevels(); return {muted:a.audioMuted, audioMuted:a.audio.muted, label:a.dom.soundBtn.getAttribute('aria-label'), pressed:a.dom.soundBtn.getAttribute('aria-pressed'), text:a.dom.soundBtn.querySelector('.sound-state').textContent, status:a.dom.statusText.textContent, level:l.level, bass:l.bass, binsMax:Math.max(...l.bins), ctxState:a.audio._ctx?.state, toast:a.dom.toast.textContent}; }""")
        check('mute_button_mutes_and_relabels', mt['muted'] and mt['audioMuted'] and mt['pressed']=='false' and mt['label']=='Enable sound (M)' and mt['text']=='SOUND OFF' and mt['status']=='ENGINE ACTIVE // SILENT' and mt['level']==0 and mt['binsMax']==0, mt)
        pg.click('#soundBtn')
        pg.wait_for_function('window.__AETHERION__.audioMuted === false && !document.body.classList.contains("is-muted")', timeout=10000)
        pg.wait_for_function('window.__AETHERION__.audio.getLevels().level > 0.002', timeout=20000)
        pg.wait_for_timeout(250)
        ut = pg.evaluate("""() => { const a=window.__AETHERION__, l=a.audio.getLevels(); return {muted:a.audioMuted, label:a.dom.soundBtn.getAttribute('aria-label'), pressed:a.dom.soundBtn.getAttribute('aria-pressed'), text:a.dom.soundBtn.querySelector('.sound-state').textContent, status:a.dom.statusText.textContent, level:l.level, bass:l.bass, binsMax:Math.max(...l.bins), ctxState:a.audio._ctx?.state, toast:a.dom.toast.textContent}; }""")
        check('unmute_button_restores_audio', (not ut['muted']) and ut['pressed']=='true' and ut['label']=='Mute sound (M)' and ut['text']=='SOUND ON' and ut['level']>0.002 and ut['binsMax']>0 and ut['ctxState']=='running', ut)
        # keyboard M toggle
        pg.keyboard.press('m'); pg.wait_for_function('window.__AETHERION__.audioMuted === true', timeout=5000)
        pg.keyboard.press('m'); pg.wait_for_function('window.__AETHERION__.audioMuted === false', timeout=5000)
        check('M_key_mutes_and_unmutes', True, 'M toggled twice')

        # ---------- MANIFESTO ----------
        pg.click('#aboutBtn')
        pg.wait_for_function('document.getElementById("about").classList.contains("is-open") && document.getElementById("about").getAttribute("aria-hidden")==="false"', timeout=10000)
        pg.wait_for_timeout(1000)
        ab = pg.evaluate("""() => { const a=document.getElementById('about'), p=document.querySelector('.about-panel'); const r=p.getBoundingClientRect(); return {open:a.classList.contains('is-open'), ariaHidden:a.getAttribute('aria-hidden'), role:a.getAttribute('role'), modal:a.getAttribute('aria-modal'), labelledby:a.getAttribute('aria-labelledby'), activeEl:document.activeElement.id, panelRect:[r.left,r.top,r.right,r.bottom], scrollH:p.scrollHeight, clientH:p.clientHeight, scrollTop:p.scrollTop, lead:document.querySelector('.about-lead').textContent, title:document.getElementById('aboutTitle').textContent, stats:[...document.querySelectorAll('.about-stats b')].map(e=>e.textContent), statLabels:[...document.querySelectorAll('.about-stats span')].map(e=>e.textContent), foot:document.querySelector('.about-foot').textContent, aboutOpen:window.__AETHERION__.aboutOpen, bodyClass:document.body.className}; }""")
        result['raw']['manifesto'] = ab
        check('manifesto_opens_and_focuses_close', ab['open'] and ab['ariaHidden']=='false' and ab['aboutOpen'] and ab['activeEl']=='aboutClose' and ab['role']=='dialog' and ab['modal']=='true', {'open':ab['open'],'ariaHidden':ab['ariaHidden'],'activeEl':ab['activeEl'],'role':ab['role'],'modal':ab['modal'],'panel':ab['panelRect'],'scroll':[ab['scrollTop'],ab['clientH'],ab['scrollH']]})
        check('manifesto_claims_present', ab['stats'] == ['14','9,320','150','0'] and 'Nothing here was' in ab['title'] and 'No network calls' in ab['foot'] and 'zero dependencies' in ab['foot'], {'stats': list(zip(ab['stats'], ab['statLabels'])), 'title': ab['title']})
        # scroll to bottom to confirm reachable
        pg.evaluate("document.querySelector('.about-panel').scrollTop = document.querySelector('.about-panel').scrollHeight")
        pg.wait_for_timeout(250)
        sb = pg.evaluate("(() => { const p=document.querySelector('.about-panel'); const r=document.getElementById('aboutClose').getBoundingClientRect(); const f=document.querySelector('.about-foot').getBoundingClientRect(); return {scrollTop:p.scrollTop, max:p.scrollHeight-p.clientHeight, closeRect:[r.top,r.bottom], footRect:[f.top,f.bottom], vh:innerHeight}; })()")
        check('manifesto_panel_scrolls_to_bottom', sb['scrollTop'] > 0 and sb['scrollTop'] >= sb['max'] - 2, sb)
        shot(pg, 'live-desktop-manifesto.png')
        pg.keyboard.press('Escape')
        pg.wait_for_function('!document.getElementById("about").classList.contains("is-open") && document.getElementById("about").getAttribute("aria-hidden")==="true"', timeout=10000)
        ac = pg.evaluate("({open:window.__AETHERION__.aboutOpen, activeEl:document.activeElement.id, ariaHidden:document.getElementById('about').getAttribute('aria-hidden'), toast:window.__AETHERION__.dom.toast.textContent})")
        check('manifesto_escape_closes_and_restores_focus', (not ac['open']) and ac['activeEl']=='aboutBtn' and ac['ariaHidden']=='true', ac)
        # keyboard I open, close button click
        pg.keyboard.press('i')
        pg.wait_for_function('window.__AETHERION__.aboutOpen === true', timeout=5000)
        pg.wait_for_timeout(900)
        pg.click('#aboutClose')
        pg.wait_for_function('window.__AETHERION__.aboutOpen === false', timeout=5000)
        check('manifesto_keyboard_I_and_close_button', True, 'I opened, close button closed')
        # backdrop click
        pg.keyboard.press('i'); pg.wait_for_function('window.__AETHERION__.aboutOpen === true', timeout=5000); pg.wait_for_timeout(900)
        pg.mouse.click(80, 400)
        pg.wait_for_function('window.__AETHERION__.aboutOpen === false', timeout=5000)
        check('manifesto_backdrop_click_closes', True, 'clicked backdrop at (80,400)')

        # ---------- HIDE / SHOW UI ----------
        pg.keyboard.press('h')
        pg.wait_for_function('document.body.classList.contains("ui-hidden")', timeout=5000)
        pg.wait_for_timeout(1300)
        hh = pg.evaluate("({hidden:window.__AETHERION__.uiHidden, uiVis:getComputedStyle(document.getElementById('ui')).visibility, uiOp:getComputedStyle(document.getElementById('ui')).opacity, uiPE:getComputedStyle(document.getElementById('ui')).pointerEvents, revealVis:getComputedStyle(document.getElementById('uiReveal')).visibility, revealOp:getComputedStyle(document.getElementById('uiReveal')).opacity, revealRect:document.getElementById('uiReveal').getBoundingClientRect().toJSON(), scroll:[document.documentElement.scrollWidth, innerWidth]})")
        check('H_hides_ui_and_shows_reveal', hh['hidden'] and hh['uiVis']=='hidden' and float(hh['uiOp'])<0.03 and hh['uiPE']=='none' and hh['revealVis']=='visible' and float(hh['revealOp'])>0.95, hh)
        p_hid = shot(pg, 'live-desktop-ui-hidden.png'); result['raw']['ui_hidden_shot_stats'] = img_stats(p_hid)
        check('ui_hidden_stage_screenshot_valid', img_stats(p_hid)['std_lum'] > 0.04, img_stats(p_hid))
        pg.click('#uiReveal')
        pg.wait_for_function('!document.body.classList.contains("ui-hidden")', timeout=5000)
        pg.wait_for_timeout(1300)
        hr = pg.evaluate("({hidden:window.__AETHERION__.uiHidden, uiVis:getComputedStyle(document.getElementById('ui')).visibility, uiOp:getComputedStyle(document.getElementById('ui')).opacity, revealVis:getComputedStyle(document.getElementById('uiReveal')).visibility, activeTag:document.activeElement.tagName, activeId:document.activeElement.id})")
        check('reveal_button_restores_ui', (not hr['hidden']) and hr['uiVis']=='visible' and float(hr['uiOp'])>0.98 and hr['revealVis']=='hidden', hr)
        # H restore also
        pg.keyboard.press('h'); pg.wait_for_function('window.__AETHERION__.uiHidden === true', timeout=5000)
        pg.keyboard.press('h'); pg.wait_for_function('window.__AETHERION__.uiHidden === false', timeout=5000)
        pg.wait_for_timeout(1300)
        check('H_key_restores_ui', float(pg.evaluate("getComputedStyle(document.getElementById('ui')).opacity")) > 0.98, 'opacity restored')

        # ---------- RESIZE ----------
        wait_frames(pg, 1)
        sz0 = pg.evaluate("({cw:window.__AETHERION__.canvas.width, ch:window.__AETHERION__.canvas.height, sw:window.__AETHERION__.sceneW, sh:window.__AETHERION__.sceneH, rtw:window.__AETHERION__.rtScene.w, rth:window.__AETHERION__.rtScene.h, cssW:window.__AETHERION__.cssW, cssH:window.__AETHERION__.cssH})")
        pg.set_viewport_size({'width':1024,'height':600})
        pg.wait_for_timeout(900)
        sz1 = pg.evaluate("({cw:window.__AETHERION__.canvas.width, ch:window.__AETHERION__.canvas.height, sw:window.__AETHERION__.sceneW, sh:window.__AETHERION__.sceneH, rtw:window.__AETHERION__.rtScene.w, rth:window.__AETHERION__.rtScene.h, cssW:window.__AETHERION__.cssW, cssH:window.__AETHERION__.cssH})")
        check('resize_updates_canvas_and_targets', sz0['cw']==1280 and sz0['ch']==720 and sz1['cw']==1024 and sz1['ch']==600 and sz1['sw']==round(1024*0.66) and sz1['sh']==round(600*0.66) and sz1['rtw']==sz1['sw'] and sz1['rth']==sz1['sh'], {'before': sz0, 'after': sz1})
        pg.set_viewport_size({'width':1280,'height':720}); pg.wait_for_timeout(500); wait_frames(pg, 1)

        # ---------- DOM ACCESSIBILITY BASICS ----------
        a11y = pg.evaluate("""() => {
          const q = s => [...document.querySelectorAll(s)];
          const name = e => (e.getAttribute('aria-label') || e.innerText || e.getAttribute('title') || '').replace(/\\s+/g,' ').trim();
          const buttons = q('button').map(e => ({id:e.id||null, text:name(e), visible: !!(e.offsetWidth||e.offsetHeight), pressed:e.getAttribute('aria-pressed'), type:e.type, w:Math.round(e.getBoundingClientRect().width), h:Math.round(e.getBoundingClientRect().height), fontSize:getComputedStyle(e).fontSize}));
          const links = q('a').map(e => ({id:e.id||null, text:name(e), href:e.getAttribute('href'), visible:!!(e.offsetWidth||e.offsetHeight)}));
          const landmarks = {header:q('header').length, nav:q('nav').length, main:q('main').length, footer:q('footer').length};
          const headings = q('h1,h2,h3').map(e => ({tag:e.tagName, text:e.innerText.replace(/\\s+/g,' ').trim(), vis:getComputedStyle(e).visibility, display:getComputedStyle(e).display}));
          return {buttons, links, landmarks, headings, htmlLang:document.documentElement.lang, canvasLabel:document.getElementById('gl').getAttribute('aria-label'), canvasRole:document.getElementById('gl').getAttribute('role'),
            focusOutline: getComputedStyle(document.querySelector('.chapter')).outlineStyle, reduceMotionQuery: matchMedia('(prefers-reduced-motion: reduce)').matches,
            ctlSizes: q('.ctl').filter(e=>e.offsetParent).map(e=>({id:e.id, w:Math.round(e.getBoundingClientRect().width), h:Math.round(e.getBoundingClientRect().height), font:getComputedStyle(e).fontSize}))};
        }""")
        result['raw']['a11y'] = a11y
        unlabeled_btn = [b for b in a11y['buttons'] if not b['text']]
        unlabeled_link = [l for l in a11y['links'] if not l['text']]
        check('all_buttons_and_links_have_accessible_names', len(unlabeled_btn)==0 and len(unlabeled_link)==0, {'buttons': len(a11y['buttons']), 'links': len(a11y['links']), 'unlabeled_buttons': unlabeled_btn, 'unlabeled_links': unlabeled_link})
        check('controls_are_real_buttons_with_pressed_states', all(b['type']=='button' for b in a11y['buttons']) and all(b['pressed'] in ('true','false') for b in a11y['buttons'] if b['id'] in ('soundBtn','autoBtn','fullscreenBtn')), [b for b in a11y['buttons'] if b['id'] in ('soundBtn','autoBtn','fullscreenBtn','aboutBtn')])
        check('canvas_has_img_role_and_description', a11y['canvasRole']=='img' and len(a11y['canvasLabel'] or '') > 30, {'role':a11y['canvasRole'], 'label_len':len(a11y['canvasLabel'] or '')})

        # ---------- FINAL NETWORK + CONSOLE ----------
        pg.wait_for_load_state('networkidle', timeout=10000)
        errs = [c for c in console if c['type'] == 'error']
        warns = [c for c in console if c['type'] == 'warning']
        result['raw']['console'] = console
        result['raw']['pageerrors'] = pageerrors
        result['raw']['dialogs'] = dialogs
        result['raw']['failed_requests'] = failed
        result['raw']['requests'] = requests
        result['raw']['responses'] = responses
        result['raw']['external_attempts'] = external_attempts
        check('no_console_errors', len(errs) == 0, errs[:5])
        check('no_page_errors', len(pageerrors) == 0, pageerrors[:5])
        check('no_failed_requests', len(failed) == 0, failed[:5])
        check('no_dialogs', len(dialogs) == 0, dialogs[:5])
        print('console warnings:', warns[:5], flush=True)

        # final request recheck after full session
        final_reqs = list(requests)
        check('session_total_zero_external_requests', all(r['url'].startswith(ORIGIN + '/') for r in final_reqs) and len(external_attempts)==0, {'total': len(final_reqs), 'types': {t: sum(1 for r in final_reqs if r['type']==t) for t in sorted(set(r['type'] for r in final_reqs))}, 'paths': sorted(set(urlparse(r['url']).path for r in final_reqs))})
        ctx.close(); browser.close()

except Exception as e:
    result['fatal_error'] = traceback.format_exc()
    print(result['fatal_error'], flush=True)

passed = sum(1 for v in result['checks'].values() if v)
result['summary'] = {'passed': passed, 'total': len(result['checks']), 'failed': [k for k,v in result['checks'].items() if not v]}
result['finished_at'] = time.strftime('%Y-%m-%d %H:%M:%S')
with open(os.path.join(DATA, 'live_audit.json'), 'w') as fh:
    json.dump(result, fh, indent=2, ensure_ascii=False)
print(f"\nSUMMARY: {passed}/{len(result['checks'])} checks passed; failed={result['summary']['failed']}", flush=True)
sys.exit(0 if passed == len(result['checks']) and 'fatal_error' not in result else 1)
