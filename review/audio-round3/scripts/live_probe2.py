#!/usr/bin/env python3
"""Focused live probe: surge via canvas click, M mute/unmute, levels, caption/clock race."""
import json, time
from playwright.sync_api import sync_playwright
URL="https://aetherion.sohail-remote.top/?quality=low&adaptive=0"
ARGS=["--use-gl=angle","--use-angle=swiftshader","--enable-unsafe-swiftshader","--ignore-gpu-blocklist","--disable-dev-shm-usage"]
out={"samples":[],"console":[],"pageerrors":[]}
with sync_playwright() as p:
    b=p.chromium.launch(executable_path="/usr/bin/google-chrome",headless=True,args=ARGS)
    pg=b.new_page(viewport={"width":1280,"height":720})
    pg.on("console", lambda m: out["console"].append({"type":m.type,"text":m.text[:300]}))
    pg.on("pageerror", lambda e: out["pageerrors"].append(str(e)[:300]))
    pg.goto(URL, wait_until="domcontentloaded", timeout=120000)
    pg.wait_for_function("window.__AETHERION__ && window.__AETHERION__.dom", timeout=120000)
    time.sleep(2)
    pg.locator("#enterBtn").click(timeout=60000)
    time.sleep(3.0)
    get="""() => { const a=window.__AETHERION__, au=a.audio, lv=au.getLevels();
      return { wall: performance.now()/1000, level: lv.level, bass: lv.bass, mid: lv.mid, treble: lv.treble,
        ctx: au._ctx ? au._ctx.state : 'none', muted: a.audioMuted, clock: au.getSessionClock(),
        act: au.act, actIndex: a.actIndex, actTime: a.actTime, _ticks: au._ticks,
        capVis: document.getElementById('caption').classList.contains('is-visible'),
        capText: document.getElementById('captionText').textContent,
        active: document.activeElement ? document.activeElement.id || document.activeElement.tagName : null }; }"""
    def s(tag):
        v=pg.evaluate(get); v["tag"]=tag; out["samples"].append(v); return v
    for i in range(6):
        s("baseline"); time.sleep(0.4)
    # click non-button area of the stage (viewport center) -> doSurge
    pg.mouse.click(640, 400)
    for i in range(8):
        time.sleep(0.18); s("after_click_surge")
    # blur focus then Space surge
    pg.evaluate("() => document.activeElement && document.activeElement.blur()")
    pg.keyboard.press("Space")
    for i in range(6):
        time.sleep(0.18); s("after_space_surge")
    # M key mute/unmute
    pg.keyboard.press("m"); time.sleep(0.6); s("muted_M")
    pg.keyboard.press("m"); time.sleep(1.2); s("unmuted_M")
    # act 2 via key 3
    pg.keyboard.press("3"); time.sleep(1.0); s("act3_key")
    # wait for caption window using actTime sampled when frames run
    for i in range(30):
        time.sleep(0.5); v=s("wait_caption"); 
        if v["capVis"]: break
    b.close()
json.dump(out, open("/home/ubuntu/.t3/scratch/2026-12-16-goal-3d-s-tier-5-b8da3eac/review/audio-round3/probes/live_probe2.json","w"), indent=1)
for v in out["samples"]:
    c=v["clock"]; el=round(c["elapsed"],2) if c and c.get("available") else None
    print(f"{v['tag']:18s} lvl {v['level']:.3f} bass {v['bass']:.3f} mid {v['mid']:.3f} treb {v['treble']:.3f} ctx {v['ctx']} muted {v['muted']} act {v['actIndex']} actTime {v['actTime']:.2f} clock {el} cap {v['capVis']} active={v['active']}")
print("console:", out["console"], "pageerrors:", out["pageerrors"])
