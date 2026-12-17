#!/usr/bin/env python3
"""Small follow-up probe: actual platform fonts, custom cursor still, clean live default Act I."""
import json, os, time
from playwright.sync_api import sync_playwright
from capture import OUT, HERE, CHROME, ARGS, BASE, Q, goto, wait_frames, enter_engine, kill_cursor, set_act, new_page

def platform_fonts(cdp, page, selector):
    doc = cdp.send("DOM.getDocument", {"depth": 1})
    node = cdp.send("DOM.querySelector", {"nodeId": doc["root"]["nodeId"], "selector": selector})
    if not node.get("nodeId"):
        return []
    try:
        r = cdp.send("CSS.getPlatformFontsForNode", {"nodeId": node["nodeId"]})
        return [{"familyName": f["familyName"], "glyphCount": f["glyphCount"], "isCustomFont": f["isCustomFont"]} for f in r.get("fonts", [])]
    except Exception as e:
        return [{"error": str(e)}]

def main():
    out = {"fonts": {}, "notes": []}
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=CHROME, headless=True, args=ARGS)
        ctx, page = new_page(browser, 1440, 900, False, [])
        cdp = ctx.new_cdp_session(page)
        cdp.send("DOM.enable"); cdp.send("CSS.enable")
        goto(page, BASE + Q)
        for sel in ["#heroTitle", "#introTitle svg", ".intro-sub", ".intro-desc", "#tempValue", ".chapter-name", ".brand-word"]:
            out["fonts"][sel] = platform_fonts(cdp, page, sel)
        enter_engine(page, click=True)
        set_act(page, 2, 1.2)
        # Cursor idle/hover captures
        page.mouse.move(760, 560, steps=3)
        wait_frames(page, 2)
        page.screenshot(path=os.path.join(OUT, "desktop-cursor.png"))
        page.mouse.move(1238, 45, steps=3)  # over MANIFESTO button
        wait_frames(page, 2)
        page.screenshot(path=os.path.join(OUT, "desktop-cursor-hover-control.png"))
        out["cursor_after"] = page.evaluate("({dot: getComputedStyle(document.getElementById('cursorDot')).opacity, ring: getComputedStyle(document.getElementById('cursorRing')).opacity, ringCls: document.getElementById('cursorRing').className})")
        ctx.close()

        # Clean live default Act I (no query, adaptive on) without idle dim
        ctx, page = new_page(browser, 1440, 900, False, [])
        page.goto(BASE, wait_until="domcontentloaded", timeout=120000)
        page.wait_for_function("document.body.classList.contains('is-ready')", timeout=240000)
        wait_frames(page, 2)
        page.wait_for_timeout(3200)
        wait_frames(page, 1)
        page.screenshot(path=os.path.join(OUT, "live-default-intro.png"))
        enter_engine(page, click=True)
        page.wait_for_timeout(2200)
        wait_frames(page, 2)
        page.evaluate("""() => { const a = window.__AETHERION__; a.actTime = 1.2; a.surge = 0; a.waves = []; a.flash = 0; a.noteActivity(); }""")
        wait_frames(page, 3)
        kill_cursor(page)
        page.evaluate("window.__AETHERION__.noteActivity()")
        wait_frames(page, 1)
        page.screenshot(path=os.path.join(OUT, "live-default-act1.png"))
        out["live_default"] = page.evaluate("""() => { const a = window.__AETHERION__; return {act: a.actIndex, t: +a.actTime.toFixed(2), scale: a.renderScale, hero: getComputedStyle(document.getElementById('hero')).opacity, ui: getComputedStyle(document.getElementById('ui')).opacity, cls: document.body.className}; }""")
        ctx.close()
        browser.close()
    with open(os.path.join(HERE, "probe.json"), "w") as f:
        json.dump(out, f, indent=2)
    print(json.dumps(out, indent=2))

if __name__ == "__main__":
    main()
