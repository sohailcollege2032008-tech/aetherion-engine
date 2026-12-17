#!/usr/bin/env python3
"""Functional acceptance test for ÆTHERION (independent of the visual reviewer).

Drives the live page in headless Chromium/SwiftShader through the real UI:
boot -> intro -> enter -> acts -> captions -> auto tour -> surge -> drag/wheel ->
mute/unmute -> manifesto -> hide/show UI -> mobile & landscape layouts.
Writes verify/functional-report.json and exits non-zero if any check fails.

Usage: python3 verify/functional-check.py
"""
from __future__ import annotations
import functools, http.server, json, os, socketserver, sys, threading, time, traceback
from PIL import Image
import numpy as np
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "verify", "shots")
CHROME = "/usr/bin/google-chrome"
TEXT_MIN_JS = """(rootSel) => {
  const root = rootSel ? document.querySelector(rootSel) : document.body;
  const out = [];
  const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
  while (walker.nextNode()) {
    const n = walker.currentNode; const t = n.textContent.trim(); if (!t) continue;
    const el = n.parentElement; if (!el) continue;
    if (el.closest('.noscript, script, style')) continue;
    const cs = getComputedStyle(el);
    if (el.checkVisibility && !el.checkVisibility({ checkOpacity: true, checkVisibilityCSS: true })) continue;
    const r = el.getBoundingClientRect(); if (r.width < 1 || r.height < 1) continue;
    out.push({ tag: el.tagName, id: el.id || '', cls: (el.className && el.className.baseVal !== undefined ? el.className.baseVal : el.className) || '', fs: parseFloat(cs.fontSize), text: t.slice(0, 28) });
  }
  return out;
}"""

PORT = 18879
BASE = f"http://127.0.0.1:{PORT}"

class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass

def start_server():
    socketserver.TCPServer.allow_reuse_address = True
    handler = functools.partial(Quiet, directory=ROOT)
    srv = socketserver.ThreadingTCPServer(("127.0.0.1", PORT), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv

class Audit:
    def __init__(self):
        self.checks = {}
        self.notes = {}
        self.console = []
        self.pageerrors = []
        self.requests = []
        self.failed_requests = []
    def check(self, name, cond, note=""):
        self.checks[name] = bool(cond)
        if note: self.notes[name] = str(note)
        print(("PASS " if cond else "FAIL ") + name + (f"  [{note}]" if note else ""))
    def summary(self):
        p = sum(1 for v in self.checks.values() if v)
        return p, len(self.checks)

def wait_frames(pg, n=1, timeout=60000):
    base = pg.evaluate("window.__AETHERION__.frameCount")
    pg.wait_for_function(f"window.__AETHERION__.frameCount >= {base + n}", timeout=timeout)

def new_page(browser, w, h, touch=False, dpr=1):
    ctx = browser.new_context(viewport={"width": w, "height": h}, device_scale_factor=dpr, has_touch=touch, is_mobile=False)
    pg = ctx.new_page()
    return ctx, pg

def attach(audit, pg, label):
    pg.on("console", lambda m: audit.console.append({"page": label, "type": m.type, "text": m.text}) if m.type in ("error", "warning") else None)
    pg.on("pageerror", lambda e: audit.pageerrors.append({"page": label, "error": str(e)}))
    pg.on("request", lambda r: audit.requests.append({"page": label, "url": r.url, "type": r.resource_type}))
    pg.on("requestfailed", lambda r: audit.failed_requests.append({"page": label, "url": r.url, "failure": r.failure}))

def main():
    os.makedirs(OUT, exist_ok=True)
    srv = start_server()
    audit = Audit()
    t0 = time.time()
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=CHROME, headless=True, args=[
            "--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader",
            "--ignore-gpu-blocklist", "--autoplay-policy=no-user-gesture-required",
            "--disable-dev-shm-usage",
        ])
        # ============================== DESKTOP ==============================
        ctx, pg = new_page(browser, 1280, 720)
        attach(audit, pg, "desktop")
        t_boot = time.time()
        pg.goto(f"{BASE}/index.html?quality=low&adaptive=0", wait_until="load", timeout=120000)
        pg.wait_for_function("document.body.classList.contains('is-ready')", timeout=120000)
        wait_frames(pg, 1)
        ready_s = round(time.time() - t_boot, 2)
        audit.check("boot_ready_within_60s", ready_s < 60.0, f"ready {ready_s}s after navigation (incl. first WebGL frame on SwiftShader), quality={pg.evaluate('window.__AETHERION__.quality')}")
        audit.check("webgl2_context", pg.evaluate("!!window.__AETHERION__.gl && window.__AETHERION__.gl instanceof WebGL2RenderingContext"))
        audit.check("hdr_targets_when_available", pg.evaluate("window.__AETHERION__.hdr === true"), "EXT_color_buffer_float on SwiftShader")
        audit.check("audio_engine_constructed", pg.evaluate("!!window.__AETHERION__.audio && window.__AETHERION__.audioStarted === false"), "no AudioContext before gesture")
        st0 = pg.evaluate("({a: window.__AETHERION__.attract, intro: document.body.classList.contains('is-intro'), title: document.title})")
        audit.check("intro_attract_state", st0["a"] and st0["intro"])
        audit.check("intro_cta_visible", pg.locator("#enterBtn").is_visible() and pg.locator("#skipBtn").is_visible())
        # intro layout within viewport
        ib = pg.evaluate("(()=>{const r=document.getElementById('enterBtn').getBoundingClientRect(); const t=document.querySelector('.intro-foot').getBoundingClientRect(); const l=document.querySelector('.intro-title').getBoundingClientRect(); return {e:[r.left,r.top,r.right,r.bottom], f:[t.left,t.top,t.right,t.bottom], l:[l.left,l.top,l.right,l.bottom]}})()")
        audit.check("intro_layout_in_viewport", ib["e"][0] >= 0 and ib["e"][2] <= 1281 and ib["e"][3] <= 721 and ib["f"][3] <= 721 and ib["l"][2] <= 1281, str(ib))
        # intro screenshot before click
        pg.screenshot(path=os.path.join(OUT, "functional-desktop-intro.png"))
        im = np.asarray(Image.open(os.path.join(OUT, "functional-desktop-intro.png")).convert("RGB"), dtype=np.float32) / 255.0
        audit.check("canvas_renders_before_enter", im.std() > 0.04 and im[:, :, :3].max() > 0.5, f"std={im.std():.3f}")

        # ---- Enter via real button click
        pg.click("#enterBtn")
        pg.wait_for_function("document.body.classList.contains('is-entered') && !document.body.classList.contains('is-intro')", timeout=20000)
        pg.wait_for_function("parseFloat(getComputedStyle(document.getElementById('ui')).opacity) > 0.985", timeout=30000)
        wait_frames(pg, 2)
        s1 = pg.evaluate("({act:window.__AETHERION__.actIndex, attract:window.__AETHERION__.attract, started:window.__AETHERION__.audioStarted, muted:window.__AETHERION__.audioMuted, ctxState: window.__AETHERION__.audio?._ctx?.state || window.__AETHERION__.audio?.ctx?.state, title:document.getElementById('heroTitle').textContent, docTitle:document.title, introHidden:document.getElementById('intro').getAttribute('aria-hidden'), introVis:getComputedStyle(document.getElementById('intro')).visibility})")
        audit.check("enter_starts_act_one", s1["act"] == 0 and not s1["attract"] and s1["started"] and not s1["muted"], str(s1))
        audit.check("enter_hides_intro", s1["introHidden"] == "true" and s1["introVis"] == "hidden")
        audit.check("audio_context_running", s1["ctxState"] == "running", str(s1["ctxState"]))
        audit.check("hero_shows_genesis", s1["title"] == "Genesis" and "Genesis" in s1["docTitle"])
        pg.wait_for_function("window.__AETHERION__.audio.getLevels().level > 0.004", timeout=20000)
        lv = pg.evaluate("window.__AETHERION__.audio.getLevels()")
        audit.check("audio_levels_live", lv["level"] > 0.004 and lv["bass"] > 0.01 and len(lv["bins"]) == 48, f"level={lv['level']:.3f} bass={lv['bass']:.3f} bins={len(lv['bins'])}")

        # ---- Every act via keyboard
        expected = ["Genesis", "Awakening", "Orbit", "Rift", "Eternity"]
        for i in range(1, 5):
            pg.keyboard.press(str(i + 1))
            pg.wait_for_function(f"window.__AETHERION__.actIndex === {i}", timeout=15000)
            pg.wait_for_function("parseFloat(getComputedStyle(document.getElementById('heroTitle')).opacity) > 0.95", timeout=30000)
            info = pg.evaluate("({title:document.getElementById('heroTitle').textContent, kicker:document.getElementById('heroKicker').textContent, audioAct:window.__AETHERION__.audio.act, active:[...document.querySelectorAll('.chapter')].findIndex(b=>b.classList.contains('is-active'))})")
            audit.check(f"act_{i+1}_keyboard_and_ui", info["title"] == expected[i] and info["active"] == i and info["audioAct"] == i, f"{info['title']} / {info['kicker']}")
        # ---- Timeline click
        pg.click('.chapter[data-act="3"]')
        pg.wait_for_function("window.__AETHERION__.actIndex === 3", timeout=15000)
        wait_frames(pg, 1)
        audit.check("timeline_click_act4", pg.evaluate("document.getElementById('heroTitle').textContent") == "Rift")
        # ---- Arrow keys
        pg.keyboard.press("ArrowRight")
        pg.wait_for_function("window.__AETHERION__.actIndex === 4", timeout=15000)
        pg.keyboard.press("ArrowLeft")
        pg.wait_for_function("window.__AETHERION__.actIndex === 3", timeout=15000)
        audit.check("arrow_keys_switch_acts", True)

        # ---- Caption timing (Oracle line at +2.4 s)
        pg.evaluate("window.__AETHERION__.setAct(2,{syncAudio:false}); window.__AETHERION__.actTime = 2.45; window.__AETHERION__.noteActivity();")
        pg.wait_for_function("document.getElementById('caption').classList.contains('is-visible')", timeout=20000)
        wait_frames(pg, 1)
        cap = pg.evaluate("({txt:document.getElementById('captionText').textContent, label:document.getElementById('captionLabel').textContent, op:getComputedStyle(document.getElementById('caption')).opacity, line: window.__AETHERION__.audio ? null : null})")
        audit.check("caption_visible_on_voice_window", "Every orbit bends the shape of time." in cap["txt"] and "TRANSMISSION 03" in cap["label"], cap["txt"])
        # after voice window + grace it hides (force actTime then let the next frame update)
        pg.evaluate("window.__AETHERION__.actTime = 9.0")
        wait_frames(pg, 2)
        pg.wait_for_function("!document.getElementById('caption').classList.contains('is-visible')", timeout=20000)
        audit.check("caption_hides_after_window", True)

        # ---- Auto tour advance & pause
        pg.evaluate("window.__AETHERION__.setAct(3,{syncAudio:false}); window.__AETHERION__.autoTour = true; window.__AETHERION__.actTime = 23.97;")
        pg.wait_for_function("window.__AETHERION__.actIndex === 4", timeout=30000)
        audit.check("auto_tour_advances", True, "Rift -> Eternity at act end")
        pg.keyboard.press("a")
        pg.wait_for_function("window.__AETHERION__.autoTour === false", timeout=10000)
        pg.evaluate("window.__AETHERION__.actTime = 25.95;")
        wait_frames(pg, 2)
        still = pg.evaluate("window.__AETHERION__.actIndex")
        audit.check("auto_tour_can_pause", still == 4, f"stayed on act {still}")
        pg.keyboard.press("a")
        pg.wait_for_function("window.__AETHERION__.autoTour === true", timeout=10000)
        audit.check("auto_tour_toggle_key", True)

        # ---- Surge via canvas click (Space and click)
        pg.evaluate("window.__AETHERION__.surge = 0; window.__AETHERION__.waves = []; window.__AETHERION__.setAct(2,{syncAudio:false});")
        wait_frames(pg, 1)
        pg.mouse.click(720, 380)
        pg.wait_for_function("window.__AETHERION__.surge > 0.25 && window.__AETHERION__.waves.length >= 1", timeout=12000)
        sg = pg.evaluate("({surge:window.__AETHERION__.surge, waves:window.__AETHERION__.waves.length, cls:document.body.classList.contains('is-surging')})")
        audit.check("click_canvas_surge", sg["surge"] > 0.25 and sg["waves"] >= 1, str(sg))
        base_waves = sg["waves"]
        pg.keyboard.press("Space")
        pg.wait_for_function(f"window.__AETHERION__.waves.length > {base_waves}", timeout=12000)
        audit.check("space_key_surge", True)
        pg.screenshot(path=os.path.join(OUT, "functional-desktop-surge.png"))

        # ---- Drag orbit + wheel zoom + R reset (wait for surge to fade)
        before = pg.evaluate("({yaw:window.__AETHERION__.userYaw, pitch:window.__AETHERION__.userPitch, zoom:window.__AETHERION__.userZoom})")
        pg.mouse.move(690, 360); pg.mouse.down(); pg.mouse.move(820, 420, steps=6); pg.mouse.up()
        wait_frames(pg, 1)
        after = pg.evaluate("({yaw:window.__AETHERION__.userYaw, pitch:window.__AETHERION__.userPitch, zoom:window.__AETHERION__.userZoom})")
        audit.check("drag_orbits_camera", abs(after["yaw"] - before["yaw"]) > 0.2 and abs(after["pitch"] - before["pitch"]) > 0.05, f"yaw {before['yaw']:.2f}->{after['yaw']:.2f}, pitch {before['pitch']:.2f}->{after['pitch']:.2f}")
        pg.mouse.move(700, 360); pg.mouse.wheel(0, -420); wait_frames(pg, 1)
        z = pg.evaluate("window.__AETHERION__.userZoom")
        audit.check("wheel_zooms_camera", z < 0.95, f"zoom={z:.3f}")
        pg.keyboard.press("r"); pg.wait_for_function("window.__AETHERION__.userYaw === 0 && window.__AETHERION__.userZoom === 1", timeout=8000)
        audit.check("reset_view_key", True)

        # ---- Mute / unmute through the real button
        pg.click("#soundBtn")
        pg.wait_for_function("window.__AETHERION__.audioMuted === true && document.body.classList.contains('is-muted')", timeout=10000)
        pg.wait_for_function("window.__AETHERION__.audio.getLevels().level === 0", timeout=15000)
        lab = pg.evaluate("document.querySelector('#soundBtn .sound-state').textContent")
        audit.check("mute_button_mutes_and_relabels", lab == "SOUND OFF", lab)
        pg.click("#soundBtn")
        pg.wait_for_function("window.__AETHERION__.audioMuted === false && !document.body.classList.contains('is-muted')", timeout=10000)
        pg.wait_for_function("window.__AETHERION__.audio.getLevels().level > 0.002", timeout=20000)
        audit.check("unmute_restores_audio", True, pg.evaluate("document.querySelector('#soundBtn .sound-state').textContent"))

        # ---- Manifesto panel
        pg.click("#aboutBtn")
        pg.wait_for_function("document.getElementById('about').classList.contains('is-open') && document.getElementById('about').getAttribute('aria-hidden') === 'false'", timeout=15000)
        pg.wait_for_function("getComputedStyle(document.querySelector('.about-panel')).transform === 'matrix(1, 0, 0, 1, 0, 0)'", timeout=30000)
        txt = pg.evaluate("document.querySelector('.about-lead').textContent + ' ' + [...document.querySelectorAll('.about-stats b')].map(e=>e.textContent).join(',')")
        audit.check("manifesto_opens_with_claims", "Nothing here was" not in txt and "0" in txt and "9,320" in txt, txt[:90])
        small_about_d = [x for x in pg.evaluate(TEXT_MIN_JS, "#about") if x["fs"] < 9.5 - 0.01]
        audit.check("desktop_manifesto_microtype_floor_9_5px", len(small_about_d) == 0, f"{len(small_about_d)} items <9.5px: {small_about_d[:4]}")
        pg.screenshot(path=os.path.join(OUT, "functional-desktop-manifesto.png"))
        pg.keyboard.press("Escape")
        pg.wait_for_function("!document.getElementById('about').classList.contains('is-open') && document.getElementById('about').getAttribute('aria-hidden') === 'true'", timeout=10000)
        audit.check("manifesto_escape_closes", True)

        # ---- Hide UI (H) + restore by button
        pg.keyboard.press("h")
        pg.wait_for_function("document.body.classList.contains('ui-hidden')", timeout=10000)
        pg.wait_for_function("parseFloat(getComputedStyle(document.getElementById('ui')).opacity) < 0.03", timeout=30000)
        pg.wait_for_function("parseFloat(getComputedStyle(document.getElementById('uiReveal')).opacity) > 0.95", timeout=30000)
        pg.screenshot(path=os.path.join(OUT, "functional-desktop-ui-hidden.png"))
        audit.check("hide_ui_cleans_stage", True)
        rev_d = pg.evaluate("(()=>{const e=document.getElementById('uiReveal'); const r=e.getBoundingClientRect(); return {w:Math.round(r.width),h:Math.round(r.height),fs:parseFloat(getComputedStyle(e).fontSize)}})()")
        audit.check("reveal_pill_touch_target_and_microtype", rev_d["h"] >= 44 and rev_d["w"] >= 44 and rev_d["fs"] >= 9.5, str(rev_d))
        pg.click("#uiReveal")
        pg.wait_for_function("!document.body.classList.contains('ui-hidden')", timeout=10000)
        pg.wait_for_function("parseFloat(getComputedStyle(document.getElementById('ui')).opacity) > 0.98", timeout=30000)
        audit.check("ui_reveal_button_restores", True)

        # ---- idle auto-dim (real timer at shortened delay) & wake on pointer activity
        pg.evaluate("window.__AETHERION__.idleMs = 650; window.__AETHERION__.noteActivity();")
        pg.wait_for_function("document.body.classList.contains('ui-dim')", timeout=6000)
        audit.check("idle_dim_activates_after_timeout", pg.evaluate("document.body.classList.contains('ui-dim')"))
        pg.mouse.move(660, 360)
        pg.wait_for_function("!document.body.classList.contains('ui-dim')", timeout=5000)
        audit.check("idle_dim_clears_on_activity", not pg.evaluate("document.body.classList.contains('ui-dim')"))
        pg.evaluate("window.__AETHERION__.idleMs = 12000; window.__AETHERION__.noteActivity();")

        # ---- external request audit
        reqs = audit.requests
        ext = [r for r in reqs if not r["url"].startswith(BASE) and not r["url"].startswith("data:") and not r["url"].startswith("blob:")]
        by_type = {}
        for r in reqs:
            by_type[r["type"]] = by_type.get(r["type"], 0) + 1
        audit.check("zero_external_requests", len(ext) == 0, f"{len(reqs)} total requests, types={by_type}")
        allowed_ext = (".html", ".css", ".js", ".svg", ".jpg", ".ico")
        local_reqs = [r for r in reqs if r["url"].startswith(BASE)]
        bad_assets = [r["url"] for r in local_reqs if not r["url"].split("?")[0].endswith(allowed_ext)]
        audit.check("only_own_static_assets", len(local_reqs) > 0 and len(bad_assets) == 0, f"{len(local_reqs)} same-origin requests, unexpected={bad_assets}")
        audit.check("no_failed_requests_desktop", len([r for r in audit.failed_requests if r["page"] == "desktop"]) == 0)
        errs_d = [c for c in audit.console if c["page"] == "desktop" and c["type"] == "error"]
        audit.check("no_console_errors_desktop", len(errs_d) == 0, str(errs_d[:2]))
        ctx.close()

        # ============================== KEYBOARD / FOCUS / CLOCK ==============================
        ctxk, pk = new_page(browser, 1280, 720)
        attach(audit, pk, "keyboard")
        pk.goto(f"{BASE}/index.html?quality=low&adaptive=0", wait_until="load", timeout=120000)
        pk.wait_for_function("document.body.classList.contains('is-ready')", timeout=120000)
        wait_frames(pk, 1)
        inert0 = pk.evaluate("({ui:document.getElementById('ui').inert, intro:document.getElementById('intro').inert, about:document.getElementById('about').inert, main:document.getElementById('ui').tagName})")
        audit.check("semantic_main_and_inert_intro", inert0["main"] == "MAIN" and inert0["ui"] is True and inert0["intro"] is False and inert0["about"] is True, str(inert0))
        # Tab from the page lands inside the title dialog, never on the inert HUD behind it
        pk.keyboard.press("Tab")
        a1 = pk.evaluate("document.activeElement && document.activeElement.id")
        pk.focus("#skipBtn")
        pk.keyboard.press("Tab")
        a2 = pk.evaluate("document.activeElement && document.activeElement.id")
        pk.keyboard.press("Shift+Tab")
        a3 = pk.evaluate("document.activeElement && document.activeElement.id")
        audit.check("intro_focus_trap", a1 in ("enterBtn", "skipBtn") and a2 == "enterBtn" and a3 == "skipBtn", f"tab order: {a1} -> {a2} -> {a3}")
        # Keyboard activation of the focused Skip CTA (previous bug: preventDefault swallowed Enter/Space)
        pk.keyboard.press("Enter")
        pk.wait_for_function("document.body.classList.contains('is-entered') && window.__AETHERION__.actIndex === 2", timeout=30000)
        wait_frames(pk, 1)
        audit.check("keyboard_skip_cta_enters_orbit", pk.evaluate("document.getElementById('heroTitle').textContent") == "Orbit")
        # Real-clock sync: once the AudioContext session is running, the act/caption clock follows the audio clock
        pk.wait_for_function("window.__AETHERION__.actTime > 0.35 && window.__AETHERION__.audio && window.__AETHERION__.audio._ctx", timeout=40000)
        mark = pk.evaluate("({w: performance.now(), a: window.__AETHERION__.actTime, c: window.__AETHERION__.audio?._ctx?.currentTime || 0, f: window.__AETHERION__.frameCount, s: window.__AETHERION__.audio?._session?.startedAt || 0})")
        pk.wait_for_function(f"window.__AETHERION__.frameCount >= {mark['f'] + 3} && window.__AETHERION__.actTime - {mark['a']} > 1.2", timeout=30000)
        mark2 = pk.evaluate("({w: performance.now(), a: window.__AETHERION__.actTime, c: window.__AETHERION__.audio?._ctx?.currentTime || 0, f: window.__AETHERION__.frameCount, s: window.__AETHERION__.audio?._session?.startedAt || 0})")
        wall_d = (mark2["w"] - mark["w"]) / 1000.0; act_d = mark2["a"] - mark["a"]; aud_d = mark2["c"] - mark["c"]
        real_fps = (mark2["f"] - mark["f"]) / max(wall_d, 1e-3)
        audit.check("act_clock_follows_audio_session", abs(act_d - aud_d) < 0.45 and aud_d > 0.35 * wall_d, f"wall +{wall_d:.2f}s, act {act_d:+.2f}s, audio {aud_d:+.2f}s, effective_fps={real_fps:.2f} (act follows audio clock; audio can lag wall under heavy CPU starvation)")
        # Captions appear on real elapsed time, without forcing actTime, and stay locked to the AudioContext session
        pk.wait_for_function("document.getElementById('caption').classList.contains('is-visible') && parseFloat(getComputedStyle(document.getElementById('caption')).opacity) > 0.9", timeout=30000)
        cap_now = pk.evaluate("({t: window.__AETHERION__.actTime, txt: document.getElementById('captionText').textContent, c: window.__AETHERION__.audio?._ctx?.currentTime || 0, s: window.__AETHERION__.audio?._session?.startedAt || 0})")
        cap_aud = cap_now["c"] - cap_now["s"]
        audit.check("caption_synced_on_real_audio_clock", 2.15 <= cap_now["t"] <= 8.2 and abs(cap_now["t"] - cap_aud) < 0.55 and "Every orbit bends the shape of time." in cap_now["txt"], f"caption at actTime {cap_now['t']:.2f}s, audio session {cap_aud:.2f}s, delta {cap_now['t']-cap_aud:+.2f}s")
        small_desk = [x for x in pk.evaluate(TEXT_MIN_JS, "#ui") if x["fs"] < 9.5 - 0.01]
        audit.check("desktop_microtype_floor_9_5px", len(small_desk) == 0, f"{len(small_desk)} items <9.5px: {small_desk[:4]}")

        # Manual navigation pauses the auto tour (touch/keyboard users are never yanked away)
        pk.keyboard.press("1")
        pk.wait_for_function("window.__AETHERION__.actIndex === 0", timeout=15000)
        audit.check("manual_nav_pauses_auto_tour", pk.evaluate("window.__AETHERION__.autoTour") is False and pk.evaluate("window.__AETHERION__.actIndex") == 0)
        # Manifesto focus trap + inert background
        pk.click("#aboutBtn")
        pk.wait_for_function("document.getElementById('about').classList.contains('is-open')", timeout=15000)
        inert_about = pk.evaluate("({ui:document.getElementById('ui').inert, about:document.getElementById('about').inert, active:document.activeElement && document.activeElement.id})")
        seen = []
        for _ in range(4):
            pk.keyboard.press("Tab")
            seen.append(pk.evaluate("({id:document.activeElement && document.activeElement.id, inside: !!document.activeElement.closest('#about')})"))
        pk.keyboard.press("Shift+Tab")
        seen.append(pk.evaluate("({id:document.activeElement && document.activeElement.id, inside: !!document.activeElement.closest('#about')})"))
        audit.check("manifesto_modal_traps_focus_and_inerts_hud", inert_about["ui"] is True and inert_about["about"] is False and inert_about["active"] == "aboutClose" and all(x["inside"] for x in seen), f"start={inert_about['active']}, cycle={[x['id'] for x in seen]}")
        pk.keyboard.press("Escape")
        pk.wait_for_function("!document.getElementById('about').classList.contains('is-open')", timeout=10000)
        pk.wait_for_function("document.activeElement && document.activeElement.id === 'aboutBtn'", timeout=10000)
        after_close = pk.evaluate("({ui:document.getElementById('ui').inert, about:document.getElementById('about').inert, active:document.activeElement && document.activeElement.id})")
        audit.check("manifesto_close_restores_inert_and_focus", after_close["ui"] is False and after_close["about"] is True and after_close["active"] == "aboutBtn", str(after_close))
        errs_k = [c for c in audit.console if c["page"] == "keyboard" and c["type"] == "error"]
        audit.check("no_console_errors_keyboard_flow", len(errs_k) == 0, str(errs_k[:2]))
        ctxk.close()

        # ============================== REDUCED MOTION ==============================
        ctxr = browser.new_context(viewport={"width": 1280, "height": 720}, reduced_motion="reduce")
        pr = ctxr.new_page(); attach(audit, pr, "reduced")
        pr.goto(f"{BASE}/index.html?quality=low&adaptive=0", wait_until="load", timeout=120000)
        pr.wait_for_function("document.body.classList.contains('is-ready')", timeout=120000)
        rm = pr.evaluate("({rm: window.__AETHERION__.reducedMotion, auto: window.__AETHERION__.autoTour, btn: document.querySelector('#autoBtn .auto-state').textContent})")
        audit.check("reduced_motion_disables_auto_tour_and_reports", rm["rm"] is True and rm["auto"] is False and rm["btn"] == "AUTO OFF", str(rm))
        # Enter via keyboard Skip and verify the camera breathing/target-height drift is truly off.
        pr.keyboard.press("3")
        pr.wait_for_function("document.body.classList.contains('is-entered') && window.__AETHERION__.actIndex === 2", timeout=30000)
        wait_frames(pr, 3)
        cam1 = pr.evaluate("({w: performance.now(), yaw: window.__AETHERION__.cam.yaw, pitch: window.__AETHERION__.cam.pitch, ty: window.__AETHERION__.cam.targetY, fov: window.__AETHERION__.cam.fov, dist: window.__AETHERION__.cam.dist})")
        pr.wait_for_timeout(2600); wait_frames(pr, 2)
        cam2 = pr.evaluate("({w: performance.now(), yaw: window.__AETHERION__.cam.yaw, pitch: window.__AETHERION__.cam.pitch, ty: window.__AETHERION__.cam.targetY, fov: window.__AETHERION__.cam.fov, dist: window.__AETHERION__.cam.dist, auto: window.__AETHERION__.autoTour})")
        drift = max(abs(cam2["yaw"] - cam1["yaw"]), abs(cam2["pitch"] - cam1["pitch"]), abs(cam2["ty"] - cam1["ty"]), abs(cam2["dist"] - cam1["dist"]))
        fov_drift = abs(cam2["fov"] - cam1["fov"])
        audit.check("reduced_motion_camera_is_static", drift < 2e-3 and fov_drift < 0.02 and cam2["auto"] is False, f"max camera drift {drift:.6f}, fov drift {fov_drift:.4f} deg over {(cam2['w']-cam1['w'])/1000:.2f}s")
        ctxr.close()

        # ============================== MOBILE 390x844 ==============================
        ctx, pg = new_page(browser, 390, 844, touch=True, dpr=2)
        attach(audit, pg, "mobile")
        pg.goto(f"{BASE}/index.html?quality=low&adaptive=0", wait_until="load", timeout=120000)
        pg.wait_for_function("document.body.classList.contains('is-ready')", timeout=120000)
        pg.wait_for_timeout(2500); wait_frames(pg, 1)
        pg.screenshot(path=os.path.join(OUT, "functional-mobile-intro.png"))
        mb = pg.evaluate("(()=>{const q=s=>{const r=document.querySelector(s).getBoundingClientRect(); return [Math.round(r.left),Math.round(r.top),Math.round(r.right),Math.round(r.bottom)]}; return {vw:innerWidth, vh:innerHeight, enter:q('#enterBtn'), skip:q('#skipBtn'), title:q('.intro-title'), note:q('.intro-note'), foot:q('.intro-foot'), scroll:document.documentElement.scrollWidth}})()")
        audit.check("mobile_intro_no_horizontal_overflow", mb["scroll"] <= 390 and mb["enter"][0] >= 0 and mb["enter"][2] <= 390 and mb["title"][2] <= 391, str(mb))
        audit.check("mobile_intro_cta_and_foot_on_screen", mb["enter"][3] <= 844 and mb["skip"][3] <= 844 and mb["foot"][3] <= 844, f"foot bottom {mb['foot'][3]}")
        small_mi = [x for x in pg.evaluate(TEXT_MIN_JS, None) if x["fs"] < 9.5 - 0.01]
        audit.check("mobile_intro_microtype_floor_9_5px", len(small_mi) == 0, f"{len(small_mi)} items <9.5px: {small_mi[:4]}")
        pg.tap("#skipBtn")
        pg.wait_for_function("document.body.classList.contains('is-entered') && window.__AETHERION__.actIndex === 2", timeout=30000)
        pg.wait_for_function("parseFloat(getComputedStyle(document.getElementById('ui')).opacity) > 0.985", timeout=30000)
        wait_frames(pg, 2)
        mob = pg.evaluate("(()=>{const vis=id=>{const e=id==='telemetry'?document.querySelector('.telemetry'):(id==='coreMarker'?document.getElementById('coreMarker'):document.getElementById(id)); return !!e && getComputedStyle(e).display!=='none'}; const r=document.getElementById('heroTitle').getBoundingClientRect(); const ch=[...document.querySelectorAll('.chapter')].map(e=>{const b=e.getBoundingClientRect(); return [Math.round(b.left),Math.round(b.right),Math.round(b.height)]}); return {act:window.__AETHERION__.actIndex, telemetry:vis('telemetry'), marker:vis('coreMarker'), title:document.getElementById('heroTitle').textContent, titleRect:[Math.round(r.left),Math.round(r.top),Math.round(r.right),Math.round(r.bottom)], chapters:ch, scroll:document.documentElement.scrollWidth, vw:innerWidth, vh:innerHeight, captionFont: getComputedStyle(document.getElementById('captionText')).fontSize}})()")
        audit.check("mobile_skip_to_orbit_layout", mob["act"] == 2 and mob["title"] == "Orbit" and not mob["telemetry"] and not mob["marker"] and mob["titleRect"][0] >= 0 and mob["titleRect"][2] <= 390, str(mob))
        audit.check("mobile_timeline_fits", all(c[0] >= 0 and c[1] <= 390 and c[2] >= 36 for c in mob["chapters"]) and mob["scroll"] <= 390, str(mob["chapters"]))
        audit.check("mobile_title_is_legible_size", mob["titleRect"][3] - mob["titleRect"][1] >= 48 and mob["captionFont"] and float(mob["captionFont"].replace("px", "")) >= 18, f"title h={mob['titleRect'][3]-mob['titleRect'][1]} caption={mob['captionFont']}")
        pg.screenshot(path=os.path.join(OUT, "functional-mobile-orbit.png"))
        tgt = pg.evaluate("(()=>{const hs=[...document.querySelectorAll('.ctl')].filter(e=>e.offsetParent).map(e=>Math.round(e.getBoundingClientRect().height)); const b=document.getElementById('brandLink').getBoundingClientRect(); return {ctl:hs, brand:Math.round(b.height)}})()")
        audit.check("mobile_touch_targets_44px", len(tgt["ctl"]) >= 2 and all(h >= 44 for h in tgt["ctl"]) and tgt["brand"] >= 44, str(tgt))
        small_mh = [x for x in pg.evaluate(TEXT_MIN_JS, "#ui") if x["fs"] < 9.5 - 0.01]
        audit.check("mobile_hud_microtype_floor_9_5px", len(small_mh) == 0, f"{len(small_mh)} items <9.5px: {small_mh[:4]}")
        mob_targets = pg.evaluate("(()=>{const arr=[...document.querySelectorAll('.chapter')].map(e=>Math.round(e.getBoundingClientRect().height)); return {chapters:arr}})()")
        audit.check("mobile_chapter_touch_heights_44px", len(mob_targets["chapters"]) == 5 and all(h >= 44 for h in mob_targets["chapters"]), str(mob_targets))
        # tap top-visible chapter button (Genesis) to confirm touch navigation + auto pause
        pg.tap('.chapter[data-act="0"]')
        pg.wait_for_function("window.__AETHERION__.actIndex === 0", timeout=15000)
        audit.check("mobile_touch_timeline_nav", pg.evaluate("document.getElementById('heroTitle').textContent") == "Genesis")
        audit.check("mobile_manual_tap_pauses_auto_tour", pg.evaluate("window.__AETHERION__.autoTour") is False)
        pg.evaluate("window.__AETHERION__.actTime = 21.9;")
        wait_frames(pg, 2)
        audit.check("mobile_auto_tour_stays_paused", pg.evaluate("window.__AETHERION__.actIndex") == 0, f"actIndex={pg.evaluate('window.__AETHERION__.actIndex')}")
        # Manifesto on mobile: in-flow close button + working AUTO TOUR toggle
        pg.evaluate("window.__AETHERION__.actTime = 5.0;")
        pg.tap("#aboutBtn")
        pg.wait_for_function("document.getElementById('about').classList.contains('is-open')", timeout=15000)
        pg.wait_for_function("getComputedStyle(document.querySelector('.about-panel')).transform === 'matrix(1, 0, 0, 1, 0, 0)'", timeout=30000)
        mob_about = pg.evaluate("(()=>{const c=document.getElementById('aboutClose'); const t=document.getElementById('aboutTitle'); const cs=getComputedStyle(t); return {pos:getComputedStyle(c).position, btn:document.getElementById('aboutAutoBtn').textContent, titleH:Math.round(t.getBoundingClientRect().height), lh:parseFloat(cs.lineHeight), fs:cs.fontSize}})()")
        audit.check("mobile_manifesto_close_not_sticky", mob_about["pos"] == "static", str({k: mob_about[k] for k in ('pos', 'btn', 'titleH', 'fs')}))
        audit.check("mobile_manifesto_headline_two_lines", mob_about["titleH"] <= 2.35 * mob_about["lh"] or mob_about["titleH"] <= 105, str(mob_about))
        legend = pg.evaluate("({touch:getComputedStyle(document.querySelector('.key-list-touch')).display, desk:getComputedStyle(document.querySelector('.key-list-desktop')).display, esc:getComputedStyle(document.querySelector('#aboutClose kbd')).display, touchClass:document.body.classList.contains('is-touch')})")
        audit.check("mobile_manifesto_touch_legend", legend["touch"] == "grid" and legend["desk"] == "none" and legend["esc"] == "none" and legend["touchClass"] is True, str(legend))
        small_ma = [x for x in pg.evaluate(TEXT_MIN_JS, "#about") if x["fs"] < 9.5 - 0.01]
        audit.check("mobile_manifesto_microtype_floor_9_5px", len(small_ma) == 0, f"{len(small_ma)} items <9.5px: {small_ma[:4]}")
        about_targets = pg.evaluate("(()=>{const f=id=>{const r=document.getElementById(id).getBoundingClientRect(); return [Math.round(r.width), Math.round(r.height)]}; return {close:f('aboutClose'), auto:f('aboutAutoBtn')}})()")
        audit.check("mobile_manifesto_targets_44px", about_targets["close"][1] >= 44 and about_targets["auto"][1] >= 44 and about_targets["close"][0] >= 44 and about_targets["auto"][0] >= 44, str(about_targets))
        pg.screenshot(path=os.path.join(OUT, "functional-mobile-manifesto.png"))
        pg.tap("#aboutAutoBtn")
        audit.check("about_auto_tour_button_resumes", pg.evaluate("window.__AETHERION__.autoTour") is True and "ON" in pg.evaluate("document.getElementById('aboutAutoBtn').textContent"))
        pg.tap("#aboutAutoBtn")
        audit.check("about_auto_tour_button_pauses", pg.evaluate("window.__AETHERION__.autoTour") is False)
        pg.tap("#aboutClose")
        pg.wait_for_function("!document.getElementById('about').classList.contains('is-open')", timeout=10000)
        # tap empty canvas -> surge
        pg.touchscreen.tap(195, 640)
        pg.wait_for_function("window.__AETHERION__.surge > 0.2", timeout=15000)
        audit.check("mobile_tap_surge", True)
        # caption on mobile should fit viewport
        pg.evaluate("window.__AETHERION__.setAct(4,{syncAudio:false}); window.__AETHERION__.actTime = 2.6; window.__AETHERION__.noteActivity();")
        pg.wait_for_function("document.getElementById('caption').classList.contains('is-visible')", timeout=20000)
        wait_frames(pg, 1)
        cr = pg.evaluate("(()=>{const r=document.getElementById('caption').getBoundingClientRect(); return [Math.round(r.left),Math.round(r.top),Math.round(r.right),Math.round(r.bottom), innerWidth, innerHeight]})()")
        audit.check("mobile_caption_in_viewport", cr[0] >= 0 and cr[2] <= 390 and cr[3] <= 844 and cr[1] > 300, str(cr))
        pg.screenshot(path=os.path.join(OUT, "functional-mobile-eternity-caption.png"))
        errs_m = [c for c in audit.console if c["page"] == "mobile" and c["type"] == "error"]
        audit.check("no_console_errors_mobile", len(errs_m) == 0, str(errs_m[:2]))
        ctx.close()

        # ============================== LANDSCAPE PHONE 844x390 ==============================
        ctx, pg = new_page(browser, 844, 390, touch=True, dpr=2)
        attach(audit, pg, "landscape")
        pg.goto(f"{BASE}/index.html?quality=low&adaptive=0", wait_until="load", timeout=120000)
        pg.wait_for_function("document.body.classList.contains('is-ready')", timeout=120000)
        pg.wait_for_timeout(2500); wait_frames(pg, 1)
        lb = pg.evaluate("(()=>{const q=s=>{const e=document.querySelector(s); const r=e.getBoundingClientRect(); return [Math.round(r.left),Math.round(r.top),Math.round(r.right),Math.round(r.bottom), getComputedStyle(e).display]}; return {vw:innerWidth, vh:innerHeight, enter:q('#enterBtn'), skip:q('#skipBtn'), title:q('.intro-title'), scroll:document.documentElement.scrollWidth}})()")
        audit.check("landscape_intro_fits", lb["enter"][4] != "none" and lb["enter"][3] <= 390 and lb["enter"][2] <= 844 and lb["title"][3] <= 390, str(lb))
        pg.screenshot(path=os.path.join(OUT, "functional-landscape-intro.png"))
        pg.tap("#enterBtn")
        pg.wait_for_function("document.body.classList.contains('is-entered')", timeout=30000)
        pg.wait_for_function("parseFloat(getComputedStyle(document.getElementById('ui')).opacity) > 0.985", timeout=30000)
        wait_frames(pg, 2)
        lh = pg.evaluate("(()=>{const t=document.getElementById('heroTitle').getBoundingClientRect(); const d=document.querySelector('.deck').getBoundingClientRect(); const q=document.querySelector('.controls').getBoundingClientRect(); return {title:[Math.round(t.left),Math.round(t.top),Math.round(t.right),Math.round(t.bottom)], deck:[Math.round(d.top),Math.round(d.bottom)], controls:[Math.round(q.left),Math.round(q.right)], scroll:document.documentElement.scrollWidth, vw:innerWidth}})()")
        audit.check("landscape_hud_fits", lh["title"][2] <= 844 and lh["title"][3] <= lh["deck"][0] + 10 and lh["controls"][1] <= 844 and lh["scroll"] <= 844, str(lh))
        l_tgt = pg.evaluate("(()=>{const h=e=>Math.round(e.getBoundingClientRect().height); const ctl=[...document.querySelectorAll('.ctl')].filter(e=>e.offsetParent).map(e=>({txt:e.textContent.trim().slice(0,12), h:h(e), w:Math.round(e.getBoundingClientRect().width)})); const ch=[...document.querySelectorAll('.chapter')].map(e=>h(e)); return {brand:h(document.getElementById('brandLink')), ctl, chapters:ch, scroll:document.documentElement.scrollWidth}})()")
        audit.check("landscape_touch_targets_44px", l_tgt["brand"] >= 44 and len(l_tgt["ctl"]) >= 1 and all(x["h"] >= 44 and x["w"] >= 44 for x in l_tgt["ctl"]) and all(x >= 44 for x in l_tgt["chapters"]), str(l_tgt))
        pg.screenshot(path=os.path.join(OUT, "functional-landscape-act1.png"))
        pg.tap("#aboutBtn")
        pg.wait_for_function("document.getElementById('about').classList.contains('is-open')", timeout=15000)
        l_about = pg.evaluate("(()=>{const f=id=>{const r=document.getElementById(id).getBoundingClientRect(); return [Math.round(r.width), Math.round(r.height)]}; return {close:f('aboutClose'), auto:f('aboutAutoBtn'), scroll:document.documentElement.scrollWidth}})()")
        audit.check("landscape_about_targets_44px", l_about["close"][1] >= 44 and l_about["auto"][1] >= 44 and l_about["scroll"] <= 844, str(l_about))
        pg.tap("#aboutClose")
        pg.wait_for_function("!document.getElementById('about').classList.contains('is-open')", timeout=10000)
        pg.keyboard.press("h")
        pg.wait_for_function("document.body.classList.contains('ui-hidden')", timeout=10000)
        l_rev = pg.evaluate("(()=>{const r=document.getElementById('uiReveal').getBoundingClientRect(); return {w:Math.round(r.width),h:Math.round(r.height)}})()")
        audit.check("landscape_reveal_target_44px", l_rev["h"] >= 44 and l_rev["w"] >= 44, str(l_rev))
        errs_l = [c for c in audit.console if c["page"] == "landscape" and c["type"] == "error"]
        audit.check("no_console_errors_landscape", len(errs_l) == 0, str(errs_l[:2]))
        ctx.close()

        # ============================== CONSOLE WARNINGS + QUALITY FALLBACK ==============================
        warns = [c for c in audit.console if c["type"] == "warning"]
        audit.check("no_console_warnings_any_page", len(warns) == 0, str(warns[:2]))
        ctxq, pq = new_page(browser, 1280, 720)
        attach(audit, pq, "quality-fallback")
        pq.goto(f"{BASE}/index.html?quality=not-a-tier&adaptive=0", wait_until="load", timeout=120000)
        pq.wait_for_function("document.body.classList.contains('is-ready')", timeout=120000)
        qfb = pq.evaluate("({quality: window.__AETHERION__.quality, soft: window.__AETHERION__.softwareGL})")
        audit.check("invalid_quality_falls_back_to_detected_tier", qfb["soft"] is True and qfb["quality"] == "soft", str(qfb))
        ctxq.close()

        browser.close()
    srv.shutdown()

    passed, total = audit.summary()
    report = {
        "generated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "elapsed_s": round(time.time() - t0, 1),
        "passed": passed, "total": total, "all_passed": passed == total,
        "checks": audit.checks, "notes": audit.notes,
        "console_warnings_or_errors": audit.console, "page_errors": audit.pageerrors,
        "requests_total": len(audit.requests),
        "requests_external": [r for r in audit.requests if not r["url"].startswith(BASE) and not r["url"].startswith("data:") and not r["url"].startswith("blob:")],
        "failed_requests": audit.failed_requests,
        "request_urls": sorted(set(r["url"].replace(BASE, "") for r in audit.requests)),
    }
    with open(os.path.join(ROOT, "verify", "functional-report.json"), "w") as fh:
        json.dump(report, fh, indent=2)
    print(f"\nFUNCTIONAL CHECKS: {passed}/{total} passed · elapsed {report['elapsed_s']}s")
    fails = [k for k, v in audit.checks.items() if not v]
    if fails: print("FAILED:", fails)
    print("console:", [c for c in audit.console if c["type"] == "error"][:5], "pageerrors:", audit.pageerrors[:3])
    return 0 if passed == total else 1

if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:
        traceback.print_exc()
        sys.exit(2)
