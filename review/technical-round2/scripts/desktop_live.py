#!/usr/bin/env python3
"""Independent desktop functional probe against the LIVE low-quality URL.
No production files touched. Does not force actTime. Saves evidence incrementally."""
import json, time, traceback
from pathlib import Path
from playwright.sync_api import sync_playwright

OUT = Path(__file__).resolve().parents[1]
EV = OUT / "evidence"; SH = OUT / "shots"
EV.mkdir(exist_ok=True); SH.mkdir(exist_ok=True)
URL = "https://aetherion.sohail-remote.top/?quality=low&adaptive=0"
ARGS = ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader',
        '--ignore-gpu-blocklist', '--autoplay-policy=no-user-gesture-required']

SNAP_JS = r"""() => {
  const a = window.__AETHERION__; if (!a) return {missing:true};
  const d = a.dom || {}; const $ = (id) => document.getElementById(id);
  const vis = (el) => { if (!el) return null; const s = getComputedStyle(el); const r = el.getBoundingClientRect();
    return {vis:s.visibility, disp:s.display, op:s.opacity, x:Math.round(r.x), y:Math.round(r.y), w:Math.round(r.width), h:Math.round(r.height), fs:s.fontSize}; };
  let lv = {level:0,bass:0,mid:0,treble:0};
  try { lv = a.audio ? a.audio.getLevels() : lv; } catch(e) {}
  let ctxState = null, ctxTime = null;
  try { ctxState = a.audio && a.audio._ctx ? a.audio._ctx.state : null; ctxTime = a.audio && a.audio._ctx ? a.audio._ctx.currentTime : null; } catch(e) {}
  return {
    ready:a.ready, frameCount:a.frameCount, quality:a.quality, softwareGL:a.softwareGL, hdr:a.hdr,
    glRenderer:a.glRenderer, renderScale:a.renderScale, sceneW:a.sceneW, sceneH:a.sceneH,
    progCount:a.prog ? Object.keys(a.prog).length : null,
    counts: a.disk ? {disk:a.disk.count,dust:a.dust.count,stars:a.stars.count,streaks:a.streaks.count,shards:a.shardCount,ticks:a.tickCount} : null,
    bodyClass:document.body.className, attract:a.attract, actIndex:a.actIndex, actTime:a.actTime,
    autoTour:a.autoTour, uiHidden:a.uiHidden, aboutOpen:a.aboutOpen, reducedMotion:a.reducedMotion,
    audioStarted:a.audioStarted, audioMuted:a.audioMuted, audioMutedEngine:a.audio ? a.audio.muted : null,
    audioAct:a.audio ? a.audio.act : null, ctxState, ctxTime,
    level:+((lv.level)||0).toFixed(4), bass:+((lv.bass)||0).toFixed(4), mid:+((lv.mid)||0).toFixed(4), treble:+((lv.treble)||0).toFixed(4),
    captionVisible:a.captionVisible, captionText: $('captionText') ? $('captionText').textContent : null,
    captionLabel: $('captionLabel') ? $('captionLabel').textContent : null,
    heroTitle: $('heroTitle') ? $('heroTitle').textContent : null,
    heroKicker: $('heroKicker') ? $('heroKicker').textContent : null,
    heroQuote: $('heroQuote') ? $('heroQuote').textContent : null,
    phaseText: $('phaseValue') ? $('phaseValue').textContent : null,
    surge:+a.surge.toFixed(3), waves:a.waves.length, userYaw:+a.userYaw.toFixed(5), userPitch:+a.userPitch.toFixed(5), userZoom:+a.userZoom.toFixed(4),
    camYaw:+a.cam.yaw.toFixed(4), camPitch:+a.cam.pitch.toFixed(4), camDist:+a.cam.dist.toFixed(3), targetY:+a.cam.targetY.toFixed(4),
    activeId: document.activeElement ? (document.activeElement.id || document.activeElement.tagName) : null,
    activeInAbout: !!(document.activeElement && $('about') && $('about').contains(document.activeElement)),
    activeInIntro: !!(document.activeElement && $('intro') && $('intro').contains(document.activeElement)),
    uiInert: !!$('ui').inert, introInert: !!$('intro').inert, aboutInert: !!$('about').inert,
    aboutClass: $('about').className, aboutAria: $('about').getAttribute('aria-hidden'), introAria: $('intro').getAttribute('aria-hidden'),
    introVis: vis($('intro')), uiVis: vis($('ui')), revealVis: vis($('uiReveal')),
    soundPressed: $('soundBtn').getAttribute('aria-pressed'), soundLabel: $('soundBtn').getAttribute('aria-label'),
    soundState: $('soundBtn').querySelector('.sound-state')?.textContent,
    autoPressed: $('autoBtn').getAttribute('aria-pressed'), autoState: $('autoBtn').querySelector('.auto-state')?.textContent,
    aboutAutoText: $('aboutAutoBtn').textContent, aboutAutoPressed: $('aboutAutoBtn').getAttribute('aria-pressed'),
    statusText: $('statusText').textContent, toast: $('toast').textContent,
    timelineActive: [...document.querySelectorAll('.chapter.is-active')].map(e=>e.dataset.act),
    aboutTitle: $('aboutTitle') ? $('aboutTitle').innerText : null,
  };
}"""

def snap(page):
    return page.evaluate(SNAP_JS)

def wait_for(page, cond, timeout=20, interval=0.35, desc=""):
    t0 = time.time(); last = None
    while time.time() - t0 < timeout:
        last = snap(page)
        try:
            if cond(last): return True, last
        except Exception:
            pass
        time.sleep(interval)
    return False, last

def main():
    res = {"url": URL, "started": time.strftime("%Y-%m-%d %H:%M:%S"), "checks": {}, "details": {}, "console": [], "page_errors": [], "failed_requests": [], "requests": []}
    def ck(name, ok, detail=None):
        res["checks"][name] = bool(ok)
        if detail is not None: res["details"][name] = detail
        print(("PASS " if ok else "FAIL ") + name + ("" if detail is None else " :: " + json.dumps(detail, ensure_ascii=False)[:300]), flush=True)
    def save():
        (EV / "desktop_live.json").write_text(json.dumps(res, indent=2, ensure_ascii=False))

    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True, args=ARGS)
        ctx = browser.new_context(viewport={"width": 1440, "height": 900})
        page = ctx.new_page()
        page.set_default_timeout(30000)
        page.on("console", lambda m: res["console"].append({"type": m.type, "text": m.text[:500]}))
        page.on("pageerror", lambda e: res["page_errors"].append(str(e)[:800]))
        page.on("requestfailed", lambda r: res["failed_requests"].append({"url": r.url, "failure": r.failure}))
        page.on("request", lambda r: res["requests"].append({"url": r.url, "type": r.resource_type}))
        try:
            t0 = time.time()
            page.goto(URL, wait_until="domcontentloaded", timeout=90000)
            ok, st = wait_for(page, lambda s: s.get("ready"), 60, 0.5)
            ck("boot.ready_within_60s", ok, {"boot_s": round(time.time()-t0,2), "frames": (st or {}).get("frameCount")})
            ck("boot.webgl2_hdr", bool(st and st.get("hdr") is True), {"hdr": (st or {}).get("hdr"), "glRenderer": (st or {}).get("glRenderer")})
            ck("boot.programs_14", bool(st and st.get("progCount") == 14), {"progCount": (st or {}).get("progCount")})
            ck("boot.counts", bool(st and st.get("counts") == {"disk":6800,"dust":620,"stars":1900,"streaks":300,"shards":150,"ticks":108}), (st or {}).get("counts"))
            ck("boot.quality_low_requested", bool(st and st.get("quality") == "low" and st.get("softwareGL")), {"quality":(st or {}).get("quality"),"softwareGL":(st or {}).get("softwareGL"),"scale":(st or {}).get("renderScale")})
            req_urls = [r["url"] for r in res["requests"]]
            ext = [u for u in req_urls if not u.startswith("https://aetherion.sohail-remote.top/")]
            ck("requests.10_same_origin_static", len(req_urls) == 10 and len(set(req_urls)) == 10 and not ext, {"count": len(req_urls), "urls": req_urls})
            ck("console.clean_on_boot", len(res["page_errors"]) == 0 and len([c for c in res["console"] if c["type"] in ("error",)]) == 0, {"console": res["console"], "page_errors": res["page_errors"]})
            ck("intro.attract_state", bool(st and st["attract"] and "is-intro" in st["bodyClass"] and "is-ready" in st["bodyClass"]), {"bodyClass": (st or {}).get("bodyClass")})
            ck("intro.hud_inert", bool(st and st["uiInert"] and st["aboutInert"] and not st["introInert"]), {"uiInert":(st or {}).get("uiInert"),"aboutInert":(st or {}).get("aboutInert"),"introInert":(st or {}).get("introInert")})
            ck("intro.cta_inside_viewport", bool(st and st["introVis"] and st["introVis"]["vis"] == "visible"), st.get("introVis") if st else None)
            # CTA geometry
            cta = page.evaluate("""() => { const g=id=>{const e=document.getElementById(id),r=e.getBoundingClientRect(),s=getComputedStyle(e);return {x:Math.round(r.x),y:Math.round(r.y),w:Math.round(r.width),h:Math.round(r.height),fs:s.fontSize}}; return {enter:g('enterBtn'),skip:g('skipBtn'),vw:innerWidth,vh:innerHeight}; }""")
            res["details"]["intro.cta_geometry"] = cta
            ck("intro.cta_geometry_ok", cta["enter"]["h"] >= 44 and cta["skip"]["h"] >= 44 and cta["enter"]["x"]>=0 and cta["enter"]["y"]>=0 and cta["enter"]["x"]+cta["enter"]["w"]<=cta["vw"] and cta["enter"]["y"]+cta["enter"]["h"]<=cta["vh"] and cta["skip"]["y"]+cta["skip"]["h"]<=cta["vh"], cta)
            page.screenshot(path=str(SH / "live-low-intro.png"))

            # ---- title dialog focus trap ----
            seq = []
            page.evaluate("() => { if (document.activeElement && document.activeElement.blur) document.activeElement.blur(); }")
            for k in [("Tab",False),("Tab",False),("Tab",False),("Tab",True),("Tab",True)]:
                page.keyboard.press("Shift+Tab" if k[1] else "Tab")
                time.sleep(0.15)
                seq.append(page.evaluate("() => document.activeElement ? (document.activeElement.id || document.activeElement.tagName) : null"))
            res["details"]["title_focus_sequence"] = seq
            ck("title.focus_trap_cycles_inside", seq == ["enterBtn","skipBtn","enterBtn","skipBtn","enterBtn"], seq)
            # background tabbables while title open
            ck("title.hud_inert_confirmed", bool((snap(page) or {}).get("uiInert")), None)

            # ---- keyboard activation of Skip CTA (Enter) ----
            page.focus("#skipBtn")
            page.keyboard.press("Enter")
            ok, st = wait_for(page, lambda s: (not s.get("attract")) and s.get("actIndex") == 2 and s.get("audioStarted"), 12, 0.4)
            ck("skip_enter.keyboard_enters_act3", ok, {"attract":(st or {}).get("attract"),"actIndex":(st or {}).get("actIndex"),"heroTitle":(st or {}).get("heroTitle"),"activeId":(st or {}).get("activeId")})
            ck("skip_enter.modal_semantics", bool(st and st["introInert"] and not st["uiInert"] and st["introAria"] == "true" and "is-entered" in st["bodyClass"]), {"introInert":(st or {}).get("introInert"),"uiInert":(st or {}).get("uiInert"),"introAria":(st or {}).get("introAria")})
            ok, st = wait_for(page, lambda s: s.get("ctxState") == "running" and s.get("level",0) > 0.01 and s.get("bass",0) > 0.05, 15, 0.6)
            ck("audio.running_and_non_silent", ok, {"ctxState":(st or {}).get("ctxState"),"level":(st or {}).get("level"),"bass":(st or {}).get("bass"),"mid":(st or {}).get("mid"),"treble":(st or {}).get("treble"),"audioStarted":(st or {}).get("audioStarted"),"soundPressed":(st or {}).get("soundPressed")})
            ck("audio.not_muted_after_enter", bool(st and not st["audioMuted"] and st["audioMutedEngine"] is False and st["soundPressed"] == "true" and "is-muted" not in st["bodyClass"]), {"audioMuted":(st or {}).get("audioMuted"),"engine":(st or {}).get("audioMutedEngine"),"bodyClass":(st or {}).get("bodyClass")})

            # ---- caption for Orbit (real wall-time wait, no actTime forcing) ----
            t_entry = time.time()
            ok, st = wait_for(page, lambda s: s.get("captionVisible") and s.get("captionText") and "Every orbit bends the shape of time." in s["captionText"], 14, 0.3)
            ck("caption.orbit_appears_synced", ok, {"actTime":(st or {}).get("actTime"),"wall_since_entry":round(time.time()-t_entry,2),"captionText":(st or {}).get("captionText"),"captionLabel":(st or {}).get("captionLabel")})
            page.screenshot(path=str(SH / "live-low-orbit-caption.png"))

            # ---- all 5 acts via number keys ----
            auto_before = (snap(page) or {}).get("autoTour")
            seen = []
            for key, idx, title in [("1",0,"Genesis"),("2",1,"Awakening"),("3",2,"Orbit"),("4",3,"Rift"),("5",4,"Eternity")]:
                page.keyboard.press(key)
                time.sleep(0.45)
                s = snap(page)
                seen.append({"key":key,"actIndex":s["actIndex"],"title":s["heroTitle"],"heroKicker":s["heroKicker"],"audioAct":s["audioAct"],"autoTour":s["autoTour"],"timelineActive":s["timelineActive"],"captionLabel":s["captionLabel"]})
            res["details"]["acts_keys"] = seen
            ck("acts.keys_1_to_5", all(x["actIndex"] == i and x["title"] == t and x["audioAct"] == i and x["timelineActive"] == [str(i)] for x, (_, i, t) in zip(seen, [("1",0,"Genesis"),("2",1,"Awakening"),("3",2,"Orbit"),("4",3,"Rift"),("5",4,"Eternity")])), seen)
            ck("tour.manual_key_pauses_auto", auto_before is True and seen[-1]["autoTour"] is False, {"auto_before":auto_before,"auto_after":seen[-1]["autoTour"]})

            # ---- arrows ----
            page.keyboard.press("ArrowRight"); time.sleep(0.4); s1 = snap(page)
            page.keyboard.press("ArrowLeft"); time.sleep(0.4); s2 = snap(page)
            page.keyboard.press("ArrowLeft"); time.sleep(0.4); s3 = snap(page)
            ck("acts.arrows_and_wrap", s1["actIndex"] == 0 and s2["actIndex"] == 4 and s3["actIndex"] == 3, {"right_from_4":s1["actIndex"],"left_from_0":s2["actIndex"],"left_from_4":s3["actIndex"]})

            # ---- timeline click ----
            page.click('.chapter[data-act="1"]')
            ok, st = wait_for(page, lambda s: s.get("actIndex") == 1 and s.get("heroTitle") == "Awakening", 8, 0.3)
            ck("acts.timeline_click", ok, {"actIndex":(st or {}).get("actIndex"),"title":(st or {}).get("heroTitle"),"autoTour":(st or {}).get("autoTour")})

            # ---- auto tour toggles ----
            page.evaluate("() => document.activeElement && document.activeElement.blur && document.activeElement.blur()")
            page.keyboard.press("a"); time.sleep(0.4); sa = snap(page)
            page.keyboard.press("a"); time.sleep(0.4); sb = snap(page)
            ck("tour.key_toggle_A", sa["autoTour"] is True and sa["autoPressed"] == "true" and sb["autoTour"] is False and sb["autoPressed"] == "false", {"after_first":sa["autoTour"],"after_second":sb["autoTour"],"autoState":sb["autoState"],"toast":sb["toast"]})

            # ---- auto paused on UI?? (manifesto later) ----
            # ---- Space surge ----
            page.evaluate("""() => {
              document.activeElement && document.activeElement.blur && document.activeElement.blur();
              window.__surgeCount = 0; window.__surgeClassAdds = 0;
              const a = window.__AETHERION__;
              if (a.audio && !a.audio.__wrapSurge) { const orig = a.audio.surge.bind(a.audio); a.audio.surge = function(){ window.__surgeCount++; return orig(); }; a.audio.__wrapSurge = true; }
              if (!window.__surgeObs) { window.__surgeObs = new MutationObserver(() => { if (document.body.classList.contains('is-surging')) window.__surgeClassAdds++; }); window.__surgeObs.observe(document.body, {attributes:true, attributeFilter:['class']}); }
            }""")
            time.sleep(2.0)  # allow any previous is-surging class timer to clear
            s0 = snap(page); c0 = page.evaluate("() => ({sc:window.__surgeCount, ca:window.__surgeClassAdds, body:document.body.classList.contains('is-surging')})")
            page.keyboard.press("Space"); time.sleep(0.35); s1 = snap(page); c1 = page.evaluate("() => ({sc:window.__surgeCount, ca:window.__surgeClassAdds, body:document.body.classList.contains('is-surging')})")
            ck("surge.space_key", c1["sc"] == c0["sc"] + 1 and c1["ca"] > c0["ca"] and s1["surge"] > 0.45, {"before":c0,"after":c1,"surge":s1["surge"]})
            # ---- canvas click surge ----
            time.sleep(1.1)
            c0 = page.evaluate("() => ({sc:window.__surgeCount, ca:window.__surgeClassAdds})")
            page.mouse.click(720, 450)
            time.sleep(0.35); s1 = snap(page); c1 = page.evaluate("() => ({sc:window.__surgeCount, ca:window.__surgeClassAdds, body:document.body.classList.contains('is-surging')})")
            ck("surge.canvas_click", c1["sc"] == c0["sc"] + 1 and c1["body"] and s1["surge"] > 0.45, {"before":c0,"after":c1,"surge":s1["surge"],"bodyClass":s1["bodyClass"]})
            page.screenshot(path=str(SH / "live-low-surge.png"))

            # ---- drag orbit ----
            time.sleep(1.8)
            s0 = snap(page)
            page.mouse.move(760, 500); page.mouse.down(); page.mouse.move(900, 545, steps=6); page.mouse.up()
            time.sleep(0.35); s1 = snap(page)
            ck("camera.drag_orbit", abs(s1["userYaw"] - s0["userYaw"]) > 0.2 and abs(s1["userPitch"] - s0["userPitch"]) > 0.05, {"yaw":{"before":s0["userYaw"],"after":s1["userYaw"]},"pitch":{"before":s0["userPitch"],"after":s1["userPitch"]},"surgeAfter":s1["surge"]})
            # ---- wheel zoom ----
            s0 = snap(page)
            page.mouse.move(760, 450); page.mouse.wheel(0, -320)
            time.sleep(0.35); s1 = snap(page)
            ck("camera.wheel_zoom", abs(s1["userZoom"] - s0["userZoom"]) > 0.05, {"before":s0["userZoom"],"after":s1["userZoom"]})
            # ---- reset R ----
            page.evaluate("() => document.activeElement && document.activeElement.blur && document.activeElement.blur()")
            page.keyboard.press("r"); time.sleep(0.4); s2 = snap(page)
            ck("camera.reset_R", abs(s2["userYaw"]) < 1e-6 and abs(s2["userPitch"]) < 1e-6 and abs(s2["userZoom"] - 1) < 1e-6, {"yaw":s2["userYaw"],"pitch":s2["userPitch"],"zoom":s2["userZoom"],"toast":s2["toast"]})
            # ---- double-click reset ----
            page.mouse.move(760, 500); page.mouse.down(); page.mouse.move(860, 530, steps=4); page.mouse.up(); time.sleep(0.25)
            sb = snap(page)
            page.mouse.dblclick(720, 450); time.sleep(0.45); s3 = snap(page)
            ck("camera.doubleclick_reset", abs(sb["userYaw"]) > 0.1 and abs(s3["userYaw"]) < 1e-6 and abs(s3["userZoom"] - 1) < 1e-6, {"draggedYaw":sb["userYaw"],"afterDblYaw":s3["userYaw"],"toast":s3["toast"]})

            # ---- mute/unmute M ----
            page.evaluate("() => document.activeElement && document.activeElement.blur && document.activeElement.blur()")
            page.keyboard.press("m"); time.sleep(0.6); sm = snap(page)
            page.keyboard.press("m"); time.sleep(1.2); sm2 = snap(page)
            okm, sm3 = wait_for(page, lambda s: s.get("audioStarted") and not s.get("audioMuted") and (s.get("level",0) > 0.005 or s.get("bass",0) > 0.02), 8, 0.5)
            ck("audio.mute_key", sm["audioMuted"] is True and sm["audioMutedEngine"] is True and sm["soundPressed"] == "false" and sm["soundLabel"] == "Enable sound (M)" and sm["level"] == 0 and sm["bass"] == 0 and sm["statusText"] == "ENGINE ACTIVE // SILENT", {"mutedState":{"audioMuted":sm["audioMuted"],"engine":sm["audioMutedEngine"],"pressed":sm["soundPressed"],"label":sm["soundLabel"],"level":sm["level"],"bodyClass":sm["bodyClass"],"status":sm["statusText"]}})
            ck("audio.unmute_key", okm and sm2["audioMuted"] is False and sm2["soundPressed"] == "true" and "is-muted" not in sm2["bodyClass"], {"audioMuted":sm2["audioMuted"],"pressed":sm2["soundPressed"],"levelAfterRestore":sm2["level"],"bassAfterRestore":sm2["bass"],"soundLabel":sm2["soundLabel"]})
            # sound button click
            page.click("#soundBtn"); time.sleep(0.5); sb1 = snap(page)
            page.click("#soundBtn"); time.sleep(0.8); sb2 = snap(page)
            ck("audio.mute_button_click", sb1["audioMuted"] is True and sb2["audioMuted"] is False and sb2["soundPressed"] == "true", {"click1":sb1["audioMuted"],"click2":sb2["audioMuted"]})

            # ---- Manifesto ----
            page.evaluate("() => document.activeElement && document.activeElement.blur && document.activeElement.blur()")
            page.keyboard.press("i"); time.sleep(0.7)
            sa = snap(page)
            copy = page.evaluate("() => ({about: document.getElementById('about').innerText, stats: document.querySelector('.about-stats').innerText})")
            res["details"]["manifesto_text_excerpt"] = {"has_vocalise": "vocalise" in copy["about"], "has_not_speech_engine": "not a speech engine" in copy["about"], "has_no_tts": "no TTS" in copy["about"], "stats": copy["stats"]}
            ck("manifesto.opens_with_inert_bg_and_focus", sa["aboutOpen"] is True and "is-open" in sa["aboutClass"] and sa["aboutAria"] == "false" and sa["aboutInert"] is False and sa["uiInert"] is True and sa["activeId"] == "aboutClose", {"aboutOpen":sa["aboutOpen"],"uiInert":sa["uiInert"],"aboutInert":sa["aboutInert"],"activeId":sa["activeId"],"aboutAria":sa["aboutAria"]})
            ck("manifesto.oracle_copy_honest", res["details"]["manifesto_text_excerpt"]["has_vocalise"] and res["details"]["manifesto_text_excerpt"]["has_not_speech_engine"] and res["details"]["manifesto_text_excerpt"]["has_no_tts"], res["details"]["manifesto_text_excerpt"])
            ck("manifesto.stats_claims_present", all(x in copy["stats"] for x in ["14","9,320","150","0"]) and "HAND-WRITTEN GL PROGRAMS" in copy["stats"].upper(), copy["stats"])
            page.screenshot(path=str(SH / "live-low-manifesto.png"))
            # focus trap about
            aseq = [sa["activeId"]]
            for k in [("Tab",False),("Tab",False),("Tab",True),("Tab",False)]:
                page.keyboard.press("Shift+Tab" if k[1] else "Tab"); time.sleep(0.15)
                aseq.append(page.evaluate("() => ({id: document.activeElement ? (document.activeElement.id || document.activeElement.tagName) : null, inside: !!(document.getElementById('about') && document.getElementById('about').contains(document.activeElement))})"))
            res["details"]["about_focus_sequence"] = aseq
            ids = [x if isinstance(x, str) else x["id"] for x in aseq]
            ck("manifesto.focus_trap", all(x["inside"] for x in aseq[1:]) and ids == ["aboutClose","aboutAutoBtn","aboutClose","aboutAutoBtn","aboutClose"], aseq)
            # auto tour button in Manifesto: turn ON (currently off from manual nav) then OFF
            pre_auto = (snap(page) or {}).get("autoTour")
            page.click("#aboutAutoBtn"); time.sleep(0.35); s_on = snap(page)
            page.click("#aboutAutoBtn"); time.sleep(0.35); s_off = snap(page)
            ck("manifesto.auto_tour_button", pre_auto is False and s_on["autoTour"] is True and s_on["aboutAutoText"] == "AUTO TOUR · ON" and s_on["aboutAutoPressed"] == "true" and s_on["autoPressed"] == "true" and s_off["autoTour"] is False and s_off["aboutAutoText"] == "AUTO TOUR · OFF" and s_off["aboutAutoPressed"] == "false" and s_off["autoPressed"] == "false", {"pre":pre_auto,"on":{"autoTour":s_on["autoTour"],"text":s_on["aboutAutoText"],"pressed":s_on["aboutAutoPressed"]},"off":{"autoTour":s_off["autoTour"],"text":s_off["aboutAutoText"],"pressed":s_off["aboutAutoPressed"]}})
            # Escape closes and restores focus
            page.keyboard.press("Escape"); time.sleep(0.5); sc = snap(page)
            ck("manifesto.esc_close_restores_focus", sc["aboutOpen"] is False and "is-open" not in sc["aboutClass"] and sc["aboutAria"] == "true" and sc["aboutInert"] is True and sc["uiInert"] is False and sc["activeId"] == "aboutBtn", {"aboutOpen":sc["aboutOpen"],"aria":sc["aboutAria"],"aboutInert":sc["aboutInert"],"uiInert":sc["uiInert"],"activeId":sc["activeId"]})
            # open with button, close with button
            page.click("#aboutBtn"); time.sleep(0.5); so = snap(page)
            page.click("#aboutClose"); time.sleep(0.5); sx = snap(page)
            ck("manifesto.open_close_buttons", so["aboutOpen"] is True and sx["aboutOpen"] is False and sx["activeId"] == "aboutBtn", {"opened":so["aboutOpen"],"afterCloseOpen":sx["aboutOpen"],"activeId":sx["activeId"]})
            # backdrop close
            page.click("#aboutBtn"); time.sleep(0.5)
            page.mouse.click(120, 300); time.sleep(0.5); sbg = snap(page)
            ck("manifesto.backdrop_close", sbg["aboutOpen"] is False and sbg["uiInert"] is False, {"aboutOpen":sbg["aboutOpen"],"activeId":sbg["activeId"]})

            # ---- hide / show UI ----
            page.evaluate("() => document.activeElement && document.activeElement.blur && document.activeElement.blur()")
            page.keyboard.press("h")
            okh, sh = wait_for(page, lambda s: s["uiHidden"] and "ui-hidden" in s["bodyClass"] and s["uiVis"]["vis"] == "hidden" and s["revealVis"]["vis"] == "visible" and float(s["revealVis"]["op"]) > 0.9, 7, 0.3)
            ck("ui.hide_H_after_transition", okh, {"uiHidden":sh["uiHidden"],"uiVis":sh["uiVis"],"revealVis":sh["revealVis"],"revealText": page.evaluate("() => document.getElementById('uiReveal').textContent")})
            res["details"]["ui_reveal_geometry"] = sh["revealVis"]
            page.screenshot(path=str(SH / "live-low-ui-hidden.png"))
            page.keyboard.press("h")
            oks, sr = wait_for(page, lambda s: (not s["uiHidden"]) and s["uiVis"]["vis"] == "visible" and float(s["uiVis"]["op"]) > 0.9 and "ui-hidden" not in s["bodyClass"], 7, 0.3)
            ck("ui.show_H_after_transition", oks, {"uiHidden":sr["uiHidden"],"uiVis":sr["uiVis"]})
            # hide then click reveal pill
            page.keyboard.press("h")
            okh2, _ = wait_for(page, lambda s: s["uiHidden"] and s["revealVis"]["vis"] == "visible" and float(s["revealVis"]["op"]) > 0.9, 7, 0.3)
            page.click("#uiReveal")
            okr, scr = wait_for(page, lambda s: (not s["uiHidden"]) and "ui-hidden" not in s["bodyClass"], 7, 0.3)
            ck("ui.show_reveal_button", okh2 and okr, {"uiHidden":scr["uiHidden"],"activeId":scr["activeId"]})
            # Esc restores hidden UI
            page.evaluate("() => document.activeElement && document.activeElement.blur && document.activeElement.blur()")
            page.keyboard.press("h")
            wait_for(page, lambda s: s["uiHidden"], 5, 0.2)
            page.keyboard.press("Escape")
            oke, sce = wait_for(page, lambda s: not s["uiHidden"], 7, 0.3)
            ck("ui.esc_restores", oke, {"uiHidden":sce["uiHidden"]})

            # final console/errors
            errs = [c for c in res["console"] if c["type"] == "error"]
            ck("console.zero_errors_full_run", len(errs) == 0 and len(res["page_errors"]) == 0 and len(res["failed_requests"]) == 0, {"console_errors":errs,"page_errors":res["page_errors"],"failed_requests":res["failed_requests"],"console_all":res["console"][:12],"requests_total":len(res["requests"])})
        except Exception as e:
            res["fatal"] = traceback.format_exc()
            print("FATAL", res["fatal"], flush=True)
        finally:
            save(); ctx.close(); browser.close()
    res["finished"] = time.strftime("%Y-%m-%d %H:%M:%S")
    save()
    print(f"\nSUMMARY: {sum(1 for v in res['checks'].values() if v)}/{len(res['checks'])} passed", flush=True)

if __name__ == "__main__":
    main()
