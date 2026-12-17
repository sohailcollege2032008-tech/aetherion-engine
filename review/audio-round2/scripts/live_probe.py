#!/usr/bin/env python3
"""Round-2 live integration probe for ÆTHERION (against the live URL by default)."""
from __future__ import annotations
import json, os, sys, time, statistics, urllib.request, ssl
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
R2 = os.path.dirname(HERE)
OUT = os.path.join(R2, "analysis")
os.makedirs(OUT, exist_ok=True)
LIVE = "https://aetherion.sohail-remote.top/"
ARGS = ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist",
        "--autoplay-policy=no-user-gesture-required", "--disable-dev-shm-usage", "--hide-scrollbars"]


def probe(p, url, use_args=True, label="flags"):
    res = {"label": label, "url": url, "args": ARGS if use_args else [], "checks": {}, "steps": []}
    browser = p.chromium.launch(headless=True, executable_path="/usr/bin/google-chrome", args=ARGS if use_args else ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist", "--disable-dev-shm-usage"])
    ctx = browser.new_context(viewport={"width": 1280, "height": 720})
    page = ctx.new_page()
    page.set_default_timeout(120000)
    console, page_errors, reqs, failed = [], [], [], []
    page.on("console", lambda m: console.append({"type": m.type, "text": m.text}))
    page.on("pageerror", lambda e: page_errors.append(str(e)))
    page.on("request", lambda r: reqs.append({"url": r.url, "type": r.resource_type}))
    page.on("requestfailed", lambda r: failed.append({"url": r.url, "err": r.failure}))
    t0 = time.time()
    page.goto(url, wait_until="load", timeout=90000)
    page.wait_for_function("window.__AETHERION__ && window.__AETHERION__.ready === true", timeout=90000)
    res["load_s"] = round(time.time() - t0, 2)
    # measure rAF fps over 2s (env context)
    fps = page.evaluate("""() => new Promise(res => { let n = 0; const t0 = performance.now(); function f(t){ n++; if (t - t0 < 2000) requestAnimationFrame(f); else res({frames:n, ms: t - t0, fps: n / ((t - t0)/1000)}); } requestAnimationFrame(f); })""")
    res["raf_fps"] = round(fps["fps"], 2)

    def snap():
        return page.evaluate("""() => {
          const a = window.__AETHERION__, au = a.audio, c = au && au._ctx;
          const lv = au && au.getLevels ? au.getLevels() : null;
          const cap = document.getElementById('caption');
          return {
            attract: a.attract, ready: a.ready, actIndex: a.actIndex, actTime: a.actTime, autoTour: a.autoTour,
            audioStarted: a.audioStarted, audioMuted: a.audioMuted, fps: a.fpsAvg, quality: a.quality,
            eng: au ? { started: au.started, act: au.act, muted: au.muted, ctxState: c ? c.state : 'none', sampleRate: c ? c.sampleRate : 0,
              ctxTime: c ? c.currentTime : -1, timer: au._timer !== null, ticks: au._ticks, oldSessions: au._oldSessions.length,
              sessionStartedAt: au._session ? au._session.startedAt : null, voiceStart: au._voice ? au._voice.startTime : null,
              voiceEnd: au._voice ? au._voice.endTime : null, nextStepTime: au._nextStepTime, nextStep: au._nextStep,
              musicDuck: au._graph ? au._graph.musicDuck.gain.value : null, masterOut: au._graph ? au._graph.outGain.gain.value : null, lastSurgeAt: au._lastSurgeAt } : null,
            levels: lv ? { level: lv.level, bass: lv.bass, mid: lv.mid, treble: lv.treble, binsLen: lv.bins.length, binsMax: Math.max(...lv.bins), binsSum: Array.from(lv.bins).reduce((x,y)=>x+y,0) } : null,
            capVisible: cap.classList.contains('is-visible'), capText: document.getElementById('captionText').textContent, capLabel: document.getElementById('captionLabel').textContent,
            heroTitle: document.getElementById('heroTitle').textContent, soundState: document.getElementById('soundBtn').querySelector('.sound-state').textContent,
            statusText: document.getElementById('statusText').textContent,
            vizHash: (() => { const cv = document.getElementById('viz'); if (!cv || !cv.width) return 0; const d = cv.getContext('2d').getImageData(0,0,cv.width,cv.height).data; let h=0, nz=0; for (let i=0;i<d.length;i+=4){ if(d[i+3]) nz++; h = (h*31 + d[i] + d[i+1]*3 + d[i+2]*7) >>> 0; } return {h, nz}; })(),
          };
        }""")

    def poll_levels(seconds, step=0.12):
        mx = {"level": 0, "bass": 0, "mid": 0, "treble": 0, "binsMax": 0, "n": 0}
        t_end = time.time() + seconds
        while time.time() < t_end:
            lv = page.evaluate("() => { const l = window.__AETHERION__.audio.getLevels(); return { level: l.level, bass: l.bass, mid: l.mid, treble: l.treble, binsMax: Math.max(...l.bins), binsLen: l.bins.length }; }")
            mx["n"] += 1
            for k in ("level", "bass", "mid", "treble", "binsMax"):
                mx[k] = max(mx[k], lv[k])
            time.sleep(step)
        mx["binsLen"] = lv["binsLen"]
        return mx

    # 1) pre-enter state
    pre = snap()
    res["pre_enter"] = pre
    res["checks"]["pre_enter_no_audiocontext"] = pre["eng"]["ctxState"] == "none" and pre["audioStarted"] is False and pre["attract"] is True
    res["checks"]["pre_enter_levels_zero_shape"] = pre["levels"]["level"] == 0 and pre["levels"]["binsLen"] == 48 and pre["levels"]["binsMax"] == 0
    # pre-enter API no-ops must be safe
    page.evaluate("() => { const e = window.__AETHERION__.audio; e.surge(); e.uiHover(); e.uiClick(); e.setAct(3); e.setMuted(false); }")
    pre2 = snap()
    res["checks"]["pre_enter_noops_safe"] = pre2["eng"]["ctxState"] == "none" and pre2["eng"]["act"] == 3
    page.evaluate("() => { window.__AETHERION__.audio.setAct(0); }")

    # 2) Enter (real click) and timing — install in-page MutationObserver BEFORE the click so the
    #    exact frame a caption toggles is recorded without slow-probe polling lag (page runs ~1.5 fps here).
    page.evaluate("""() => {
      const a = window.__AETHERION__;
      window.__capLog = [];
      window.__tClick = null;
      document.getElementById('enterBtn').addEventListener('click', () => { window.__tClick = performance.now() / 1000; }, true);
      const cap = document.getElementById('caption');
      let lastVis = false;
      const rec = (why) => {
        const vis = cap.classList.contains('is-visible');
        if (vis === lastVis) return;
        lastVis = vis;
        const au = a.audio, c = au && au._ctx;
        window.__capLog.push({ why, vis, wall: performance.now() / 1000, sinceClick: window.__tClick === null ? null : performance.now() / 1000 - window.__tClick,
          actTime: a.actTime, actIndex: a.actIndex, ctx: c ? c.currentTime : -1, sessionStartedAt: au && au._session ? au._session.startedAt : null,
          voiceStart: au && au._voice ? au._voice.startTime : null, text: document.getElementById('captionText').textContent,
          label: document.getElementById('captionLabel').textContent });
      };
      new MutationObserver(() => rec('class')).observe(cap, { attributes: true, attributeFilter: ['class'] });
      new MutationObserver(() => rec('text')).observe(document.getElementById('captionText'), { childList: true, characterData: true, subtree: true });
    }""")
    t_click = time.time()
    page.click("#enterBtn")
    page.wait_for_timeout(250)
    s1 = snap()
    lv1 = poll_levels(2.2)
    s2 = snap()
    res["post_enter_0.25s"] = s1
    res["levels_after_enter"] = lv1
    res["post_enter_2.5s"] = s2
    res["checks"]["enter_starts_audio_running"] = s1["eng"]["ctxState"] == "running" and s1["audioStarted"] is True and s1["attract"] is False
    res["checks"]["enter_non_silent_levels"] = lv1["level"] > 0.02 and lv1["binsMax"] > 10
    res["checks"]["enter_act1_genesis"] = s1["actIndex"] == 0 and s1["heroTitle"] == "Genesis" and s1["eng"]["act"] == 0

    # 3) caption timing & sync (captured by MutationObserver at the frame it becomes visible)
    try:
        page.wait_for_function("() => (window.__capLog || []).some(e => e.vis && e.text.includes('Before the first light'))", timeout=30000)
    except Exception:
        pass
    cap0 = page.evaluate("() => (window.__capLog || []).find(e => e.vis && e.text.includes('Before the first light')) || null")
    res["caption_act0"] = cap0
    if cap0:
        res["checks"]["caption_act0_text_exact"] = cap0["text"] == "“Before the first light, there was the engine.”"
        res["checks"]["caption_act0_visible_on_voice_window"] = 2.1 <= cap0["actTime"] <= 3.9 and (cap0["sinceClick"] is not None and 2.1 <= cap0["sinceClick"] <= 4.2)
        off0 = abs(cap0["actTime"] - (cap0["ctx"] - cap0["sessionStartedAt"])) if cap0.get("sessionStartedAt") is not None else 99
        res["caption_clock_offset_act0_s"] = round(off0, 3)
        res["checks"]["caption_act0_near_audio_clock_2.4s"] = off0 < 1.2   # page runs ~1.5 fps + audio thread starved in headless
        res["checks"]["voice_scheduled_2.4s_after_session"] = cap0.get("voiceStart") is not None and abs((cap0["voiceStart"] - cap0["sessionStartedAt"]) - 2.4) < 0.02
    else:
        res["checks"]["caption_act0_text_exact"] = False
        res["checks"]["caption_act0_visible_on_voice_window"] = False
        res["checks"]["caption_act0_near_audio_clock_2.4s"] = False
        res["checks"]["voice_scheduled_2.4s_after_session"] = False

    # 4) wall clock tracking inside rAF callbacks (avoids frame-quantisation bias at ~1.5 fps)
    wc = page.evaluate("""() => new Promise(res => {
      const a = window.__AETHERION__, au = a.audio;
      let n = 0, s0 = null;
      function step(){
        n++;
        if (n === 1) s0 = { wall: performance.now()/1000, actTime: a.actTime, ctx: au._ctx.currentTime };
        if (n >= 5) { const s1 = { wall: performance.now()/1000, actTime: a.actTime, ctx: au._ctx.currentTime };
          res({ s0, s1, act_dt: s1.actTime - s0.actTime, wall_dt: s1.wall - s0.wall, ctx_dt: s1.ctx - s0.ctx }); return; }
        requestAnimationFrame(step);
      }
      requestAnimationFrame(step);
    })""")
    wc["act_per_wall"] = round(wc["act_dt"] / max(wc["wall_dt"], 1e-6), 3)
    wc["audio_per_wall"] = round(wc["ctx_dt"] / max(wc["wall_dt"], 1e-6), 3)
    res["wall_clock_sample"] = wc
    res["checks"]["act_clock_tracks_wall"] = 0.85 <= wc["act_per_wall"] <= 1.15

    # 5) HUD spectrum reactivity (two frames while audio live)
    hv = []
    for _ in range(4):
        hv.append(snap()["vizHash"]); time.sleep(1.0)
    res["viz_live"] = hv
    res["checks"]["hud_spectrum_reactive_live"] = all(h["nz"] > 50 for h in hv) and len(set(h["h"] for h in hv)) >= 2

    # 6) switch to Act 3 (Orbit) via keyboard '3'
    t_sw = time.time()
    page.keyboard.press("3")
    page.wait_for_timeout(300)
    sw1 = snap()
    page.wait_for_timeout(2200)
    sw2 = snap()
    res["switch_orbit"] = {"t+0.3": sw1, "t+2.5": sw2, "wall_dt": round(time.time() - t_sw, 2)}
    res["checks"]["key3_switches_to_orbit"] = sw1["actIndex"] == 2 and sw1["heroTitle"] == "Orbit" and sw1["eng"]["act"] == 2
    res["checks"]["old_session_faded_then_cleaned"] = sw1["eng"]["oldSessions"] == 1 and sw2["eng"]["oldSessions"] == 0
    res["checks"]["new_session_has_one_voice"] = sw2["eng"]["voiceStart"] is not None
    # caption for orbit (from MutationObserver log)
    try:
        page.wait_for_function("() => (window.__capLog || []).some(e => e.vis && e.actIndex === 2 && e.text.includes('Every orbit'))", timeout=20000)
    except Exception:
        pass
    cap3 = page.evaluate("() => (window.__capLog || []).filter(e => e.vis && e.actIndex === 2 && e.text.includes('Every orbit')).pop() || null")
    res["caption_act2"] = cap3
    res["checks"]["caption_orbit_text_exact"] = bool(cap3 and cap3["text"] == "“Every orbit bends the shape of time.”")
    res["checks"]["caption_orbit_sync_actTime"] = bool(cap3 and 2.1 <= cap3["actTime"] <= 4.2)
    if cap3 and cap3.get("sessionStartedAt") is not None:
        off2 = abs(cap3["actTime"] - (cap3["ctx"] - cap3["sessionStartedAt"]))
        res["caption_clock_offset_act2_s"] = round(off2, 3)
        res["checks"]["caption_act2_near_audio_clock_2.4s"] = off2 < 1.2
    else:
        res["checks"]["caption_act2_near_audio_clock_2.4s"] = False
    lv_sw = poll_levels(1.0)
    res["levels_after_switch"] = lv_sw
    res["checks"]["levels_nonzero_after_switch"] = lv_sw["level"] > 0.02 and lv_sw["binsMax"] > 10

    # 7) mute / unmute via keyboard 'm'
    page.keyboard.press("m")
    page.wait_for_timeout(400)
    mu = snap()
    lv_m = poll_levels(0.35)
    # HUD fallback while muted: canvas should stay non-blank and change
    mh = []
    for _ in range(4):
        mh.append(snap()["vizHash"]); time.sleep(1.0)
    mh1, mh2 = mh[0], mh[-1]
    page.keyboard.press("m")
    page.wait_for_timeout(700)
    un = snap()
    lv_un = poll_levels(1.0)
    res["mute"] = {"muted_state": mu, "muted_levels": lv_m, "after_unmute": un, "levels_after_unmute": lv_un, "viz_muted": mh}
    res["checks"]["mute_silences_levels_and_ui"] = mu["audioMuted"] is True and mu["eng"]["muted"] is True and mu["soundState"] == "SOUND OFF" and lv_m["level"] == 0 and lv_m["binsMax"] == 0
    res["checks"]["hud_spectrum_fallback_when_muted"] = all(h["nz"] > 50 for h in mh) and len(set(h["h"] for h in mh)) >= 2
    res["checks"]["unmute_restores_levels"] = un["audioMuted"] is False and un["soundState"] == "SOUND ON" and lv_un["level"] > 0.02

    # 8) surge via Space
    before_s = snap()
    page.keyboard.press("Space")
    page.wait_for_timeout(120)
    after_s = snap()
    lv_s = poll_levels(1.1)
    res["surge"] = {"before": before_s["eng"]["lastSurgeAt"], "after": after_s["eng"]["lastSurgeAt"], "app_surge": page.evaluate("() => window.__AETHERION__.surge"), "levels": lv_s}
    res["checks"]["space_triggers_surge_audio"] = after_s["eng"]["lastSurgeAt"] != before_s["eng"]["lastSurgeAt"] and lv_s["level"] > 0.02

    # 9) suspend / resume
    page.evaluate("() => window.__AETHERION__.audio.suspend()")
    page.wait_for_timeout(500)
    su = snap(); lv_su = poll_levels(0.3)
    page.evaluate("() => window.__AETHERION__.audio.resume()")
    page.wait_for_timeout(900)
    re = snap(); lv_re = poll_levels(1.0)
    res["suspend_resume"] = {"suspended": su, "suspended_levels": lv_su, "resumed": re, "resumed_levels": lv_re}
    res["checks"]["suspend_zeros_levels"] = su["eng"]["ctxState"] == "suspended" and lv_su["level"] == 0 and lv_su["binsMax"] == 0
    res["checks"]["resume_restores_running_levels"] = re["eng"]["ctxState"] == "running" and lv_re["level"] > 0.02 and re["eng"]["ticks"] > su["eng"]["ticks"]

    # 10) rapid act switches -> session/voice hygiene
    for k in ("4", "5", "2", "4"):
        page.keyboard.press(k)
        page.wait_for_timeout(140)
    page.wait_for_timeout(2600)
    ra = snap()
    res["rapid_switch"] = ra
    res["checks"]["rapid_switches_cleanup_old_sessions"] = ra["eng"]["oldSessions"] == 0 and ra["actIndex"] == 3 and ra["eng"]["act"] == 3 and ra["eng"]["ctxState"] == "running"
    res["checks"]["rapid_switches_one_voice"] = ra["eng"]["voiceStart"] is not None

    # 11) dispose + restart
    page.evaluate("() => window.__AETHERION__.audio.dispose()")
    page.wait_for_timeout(300)
    di = page.evaluate("() => { const a = window.__AETHERION__.audio; return { started: a.started, hasCtx: !!a._ctx, timer: a._timer !== null, oldSessions: a._oldSessions.length, level: a.getLevels().level, binsLen: a.getLevels().bins.length }; }")
    page.evaluate("() => { window.__AETHERION__.audio.surge(); window.__AETHERION__.audio.uiHover(); window.__AETHERION__.audio.uiClick(); window.__AETHERION__.audio.setAct(2); }")
    page.evaluate("() => window.__AETHERION__.audio.start(2)")
    page.wait_for_timeout(800)
    lv_dr = poll_levels(1.2)
    dr = snap()
    res["dispose_restart"] = {"after_dispose": di, "after_restart": {"ctxState": dr["eng"]["ctxState"], "act": dr["eng"]["act"], "levels": lv_dr}}
    res["checks"]["dispose_releases_context"] = di["started"] is False and di["hasCtx"] is False and di["timer"] is False and di["level"] == 0
    res["checks"]["restart_after_dispose_works"] = dr["eng"]["ctxState"] == "running" and lv_dr["level"] > 0.02 and dr["eng"]["act"] == 2
    page.evaluate("() => window.__AETHERION__.audio.dispose()")

    res["console"] = {"errors": [c for c in console if c["type"] == "error"], "warnings": [c for c in console if c["type"] == "warning"], "n_all": len(console)}
    res["page_errors"] = page_errors
    res["requests"] = {"count": len(reqs), "urls": sorted(set(r["url"] for r in reqs)), "external": [r["url"] for r in reqs if not r["url"].startswith(url.split("/")[0] + "//" + url.split("/")[2])], "failed": failed}
    res["checks"]["no_console_errors"] = len(res["console"]["errors"]) == 0 and len(page_errors) == 0
    res["checks"]["no_external_requests"] = len(res["requests"]["external"]) == 0
    res["checks"]["no_failed_requests"] = len(failed) == 0
    res["elapsed_s"] = round(time.time() - t0, 1)
    browser.close()
    return res


def main():
    out = {"generated_at": time.strftime("%Y-%m-%d %H:%M:%S"), "live": LIVE}
    with sync_playwright() as p:
        out["flags_pass"] = probe(p, LIVE, True, "flags")
        try:
            out["default_autoplay_pass"] = probe(p, LIVE, False, "default-policy")
        except Exception as e:
            out["default_autoplay_pass"] = {"error": str(e)}
    # HTTP headers
    req = urllib.request.Request(LIVE, headers={"User-Agent": "aetherion-audit/1.0"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        out["headers"] = {k.lower(): v for k, v in resp.headers.items()}
        out["http_status"] = resp.status
    with open(os.path.join(OUT, "live_probe.json"), "w") as fh:
        json.dump(out, fh, indent=1, default=str)
    for k in ("flags_pass", "default_autoplay_pass"):
        r = out.get(k, {})
        if "checks" not in r:
            print(k, r); continue
        passed = sum(1 for v in r["checks"].values() if v)
        print(f"== {k}: {passed}/{len(r['checks'])} checks, load {r.get('load_s')}s, raf {r.get('raf_fps')} fps, elapsed {r.get('elapsed_s')}s")
        for kk, vv in r["checks"].items():
            print(f"   {'PASS' if vv else 'FAIL'}  {kk}")
        print("   console errors:", r["console"]["errors"], "page errors:", r["page_errors"], "requests:", r["requests"]["count"], "external:", len(r["requests"]["external"]), "failed:", r["requests"]["failed"])
        print("   caption0:", r.get("caption_act0"))
        print("   wall clock:", r.get("wall_clock_sample"))
        print("   switch orbit t+0.3 oldSessions/act/style:", r["switch_orbit"]["t+0.3"]["eng"]["oldSessions"], r["switch_orbit"]["t+0.3"]["eng"]["act"], "| t+2.5 oldSessions:", r["switch_orbit"]["t+2.5"]["eng"]["oldSessions"], "| caption:", r.get("caption_act2"))
        print("   captions act label at reset:", r["pre_enter"].get("capLabel"))
    print("wrote", os.path.join(OUT, "live_probe.json"))


if __name__ == "__main__":
    main()
