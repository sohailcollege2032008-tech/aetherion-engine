#!/usr/bin/env python3
"""Live integration probe of https://aetherion.sohail-remote.top/ — real click, default autoplay policy."""
import json, os, sys, time
from playwright.sync_api import sync_playwright

URL = "https://aetherion.sohail-remote.top/?quality=low&adaptive=0"
OUT = "/home/ubuntu/.t3/scratch/2026-12-16-goal-3d-s-tier-5-b8da3eac/review/audio-round3/probes"
ARGS = ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader",
        "--ignore-gpu-blocklist", "--disable-dev-shm-usage"]
res = {"url": URL, "steps": {}, "console": [], "pageerrors": [], "requests": []}


def snap(page, label, extra=None):
    s = page.evaluate("""() => {
      const a = window.__AETHERION__;
      if (!a) return {app: false};
      const au = a.audio;
      const lv = au && au.getLevels ? au.getLevels() : null;
      const sc = au && au.getSessionClock ? au.getSessionClock() : null;
      return {
        app: true, attract: a.attract, actIndex: a.actIndex, actTime: a.actTime,
        audioStarted: a.audioStarted, audioMuted: a.audioMuted,
        audio: au ? { started: au.started, act: au.act, muted: au.muted,
          ctxState: au._ctx ? au._ctx.state : 'none', sr: au._ctx ? au._ctx.sampleRate : 0,
          ctxTime: au._ctx ? au._ctx.currentTime : 0, ticks: au._ticks, clock: sc } : null,
        levels: lv ? { level: lv.level, bass: lv.bass, mid: lv.mid, treble: lv.treble,
          binsMax: lv.bins ? Array.from(lv.bins).reduce((m,v)=>Math.max(m,v),0) : 0,
          binsSum: lv.bins ? Array.from(lv.bins).reduce((m,v)=>m+v,0) : 0 } : null,
        caption: { text: document.getElementById('captionText')?.textContent,
          label: document.getElementById('captionLabel')?.textContent,
          cls: document.getElementById('caption')?.className,
          visible: document.getElementById('caption')?.classList.contains('is-visible') },
        soundText: document.querySelector('.sound-state')?.textContent,
      };
    }""")
    if extra:
        s["extra"] = extra
    res["steps"][label] = s
    return s


def poll_levels(page, seconds, label):
    samples = []
    t0 = time.time()
    while time.time() - t0 < seconds:
        try:
            s = page.evaluate("""() => { const a = window.__AETHERION__; const au = a && a.audio;
              if (!au) return null; const lv = au.getLevels();
              const sc = au.getSessionClock ? au.getSessionClock() : null;
              return { level: lv.level, bass: lv.bass, mid: lv.mid, treble: lv.treble,
                binsMax: Array.from(lv.bins).reduce((m,v)=>Math.max(m,v),0),
                ctx: au._ctx ? au._ctx.state : 'none', ctxTime: au._ctx ? au._ctx.currentTime : 0,
                act: au.act, started: au.started, muted: au.muted, clock: sc,
                actTime: a.actTime, actIndex: a.actIndex,
                captionVisible: document.getElementById('caption').classList.contains('is-visible'),
                captionText: document.getElementById('captionText').textContent }; }""")
            if s:
                s["wall"] = round(time.time() - t0, 3)
                samples.append(s)
        except Exception as e:
            samples.append({"error": str(e)[:100]})
        time.sleep(0.25)
    res["steps"][label + "_samples"] = samples
    return samples


def main():
    os.makedirs(OUT, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path="/usr/bin/google-chrome", headless=True, args=ARGS)
        ctx = browser.new_context(viewport={"width": 1280, "height": 720})
        page = ctx.new_page()
        page.on("console", lambda m: res["console"].append({"type": m.type, "text": m.text[:300]}))
        page.on("pageerror", lambda e: res["pageerrors"].append(str(e)[:400]))
        page.on("request", lambda r: res["requests"].append(r.url))
        page.goto(URL, wait_until="domcontentloaded", timeout=120000)
        page.wait_for_function("window.__AETHERION__ && window.__AETHERION__.dom", timeout=120000)
        time.sleep(3)
        s0 = snap(page, "01_attract")
        print("attract:", s0.get("attract"), "ctx:", s0.get("audio"), flush=True)

        # REAL click (no autoplay override)
        page.locator("#enterBtn").click(timeout=60000)
        time.sleep(1.0)
        s1 = snap(page, "02_after_enter_1s")
        print("after enter:", s1["audio"], "levels:", s1.get("levels"), flush=True)
        poll_levels(page, 8.0, "03_entered_poll")
        snap(page, "04_after_poll_8s")

        # switch acts through the real chapter buttons
        for idx, name in [(1, "awakening"), (2, "orbit"), (3, "rift"), (4, "eternity"), (0, "genesis")]:
            try:
                page.locator(".chapter").nth(idx).click(timeout=15000)
            except Exception as e:
                res["steps"].setdefault("click_errors", []).append(f"{name}: {str(e)[:120]}")
            time.sleep(0.8)
            s = snap(page, f"act_switch_{idx}_{name}")
            print("act", idx, "-> audio.act=", s["audio"]["act"], "ctx=", s["audio"]["ctxState"], flush=True)

        # settle on Act 4 (Eternity) and poll across the oracle window (2.4 s.. 7.4 s after switch)
        page.locator(".chapter").nth(4).click(timeout=15000)
        time.sleep(0.5)
        snap(page, "05_eternity_start")
        poll_levels(page, 10.5, "06_eternity_poll")

        # mute / unmute via the sound button
        try:
            page.locator("#soundBtn").click(timeout=15000)
            time.sleep(0.8)
            snap(page, "07_muted")
            page.locator("#soundBtn").click(timeout=15000)
            time.sleep(1.5)
            snap(page, "08_unmuted")
        except Exception as e:
            res["steps"]["mute_error"] = str(e)[:200]
            # fallback via keyboard M
            page.keyboard.press("m")
            time.sleep(0.8)
            snap(page, "07_muted_fallback")
            page.keyboard.press("m")
            time.sleep(1.5)
            snap(page, "08_unmuted_fallback")

        # surge via Space / click
        lv_before = page.evaluate("() => window.__AETHERION__.audio.getLevels().level")
        page.keyboard.press("Space")
        time.sleep(0.5)
        snap(page, "09_after_space_surge")

        # suspend/resume
        try:
            page.evaluate("() => window.__AETHERION__.audio.suspend()")
            time.sleep(0.5)
            snap(page, "10_suspended")
            page.evaluate("() => window.__AETHERION__.audio.resume()")
            time.sleep(1.2)
            snap(page, "11_resumed")
        except Exception as e:
            res["steps"]["suspend_error"] = str(e)[:200]

        # mobile viewport quick look at caption layout during oracle: skip heavy
        s_end = snap(page, "12_end")
        browser.close()
    reqs = res["requests"]
    res["summary"] = {
        "total_requests": len(reqs),
        "external_requests": [u for u in reqs if not u.startswith("https://aetherion.sohail-remote.top") and not u.startswith("data:")],
        "console_errors": [c for c in res["console"] if c["type"] in ("error", "warning")],
        "pageerrors": res["pageerrors"],
    }
    json.dump(res, open(os.path.join(OUT, "live_probe.json"), "w"), indent=1)
    print("SUMMARY:", json.dumps(res["summary"])[:600])


if __name__ == "__main__":
    main()
