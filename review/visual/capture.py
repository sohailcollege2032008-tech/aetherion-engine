#!/usr/bin/env python3
"""Visual review capture for ÆTHERION (read-only against production).

Uses the live deployment with deterministic art flags for stills:
  ?quality=high&adaptive=0&dbg=snap
Also captures the untouched live default intro (no query).
Writes only into review/visual/shots/.
"""
import argparse, json, os, sys, time
from playwright.sync_api import sync_playwright

BASE = "https://aetherion.sohail-remote.top/"
Q = "?quality=high&adaptive=0&dbg=snap"
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "shots")
CHROME = "/usr/bin/google-chrome"
ARGS = [
    "--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader",
    "--ignore-gpu-blocklist", "--autoplay-policy=no-user-gesture-required",
    "--disable-dev-shm-usage",
]
ACTS = ["genesis", "awakening", "orbit", "rift", "eternity"]


def parse_opts():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="", help="comma list: live,desktop,mobile,landscape")
    ap.add_argument("--base", default=BASE)
    return ap.parse_args()


def new_page(browser, width, height, mobile=False, logs=None):
    ctx = browser.new_context(
        viewport={"width": width, "height": height},
        device_scale_factor=1,
        is_mobile=mobile,
        has_touch=mobile,
        locale="en-US",
    )
    page = ctx.new_page()
    if logs is not None:
        page.on("console", lambda m: logs.append({"type": m.type, "text": m.text}))
        page.on("pageerror", lambda e: logs.append({"type": "pageerror", "text": str(e)}))
    return ctx, page


def wait_frames(page, n=1, timeout=180000):
    base = page.evaluate("window.__AETHERION__ ? window.__AETHERION__.frameCount : 0")
    page.wait_for_function(
        "(base) => window.__AETHERION__ && window.__AETHERION__.frameCount >= base",
        arg=base + n, timeout=timeout,
    )


def ready(page, settle_ms=3200):
    page.goto(page.url, wait_until="domcontentloaded", timeout=120000)
    page.wait_for_function("document.body.classList.contains('is-ready')", timeout=240000)
    wait_frames(page, 2)
    page.wait_for_timeout(settle_ms)
    wait_frames(page, 1)


def goto(page, url, settle_ms=3200):
    page.goto(url, wait_until="domcontentloaded", timeout=120000)
    page.wait_for_function("document.body.classList.contains('is-ready')", timeout=240000)
    wait_frames(page, 2)
    page.wait_for_timeout(settle_ms)
    wait_frames(page, 1)


def kill_cursor(page):
    page.evaluate("""() => {
      const a = window.__AETHERION__;
      if (a && a.cursor) a.cursor.active = false;
      for (const id of ['cursorDot','cursorRing']) {
        const el = document.getElementById(id);
        if (el) { el.classList.remove('is-active','is-hover','is-down'); }
      }
    }""")


def enter_engine(page, click=True):
    if click:
        page.click("#enterBtn", timeout=30000)
    else:
        page.evaluate("window.__AETHERION__.enter(0)")
    wait_frames(page, 2)
    page.wait_for_function(
        "parseFloat(getComputedStyle(document.getElementById('ui')).opacity) > 0.99", timeout=30000
    )
    kill_cursor(page)


def set_act(page, idx, t=1.2, frames=3):
    page.evaluate(
        """([i, t]) => {
          const a = window.__AETHERION__;
          a.setAct(i, {syncAudio:false});
          a.actTime = t; a.surge = 0; a.waves = []; a.flash = 0;
        }""", [idx, t],
    )
    wait_frames(page, 2)
    page.wait_for_function(
        "parseFloat(getComputedStyle(document.getElementById('heroTitle')).opacity) > 0.985", timeout=45000
    )
    # re-pin time/flash after animation settles, then capture a clean frame
    page.evaluate(
        """([i, t]) => {
          const a = window.__AETHERION__;
          a.actTime = t; a.surge = 0; a.waves = []; a.flash = 0;
        }""", [idx, t],
    )
    wait_frames(page, frames)
    kill_cursor(page)
    page.evaluate("window.__AETHERION__.noteActivity && window.__AETHERION__.noteActivity()")
    wait_frames(page, 1)


def set_caption(page, idx, t=3.3, frames=3):
    page.evaluate(
        """([i, t]) => {
          const a = window.__AETHERION__;
          a.setAct(i, {syncAudio:false});
          a.actTime = t; a.surge = 0; a.waves = []; a.flash = 0;
        }""", [idx, t],
    )
    wait_frames(page, 2)
    page.wait_for_function(
        "parseFloat(getComputedStyle(document.getElementById('heroTitle')).opacity) > 0.985", timeout=45000
    )
    page.evaluate(
        """(t) => {
          const a = window.__AETHERION__;
          a.actTime = t; a.surge = 0; a.waves = []; a.flash = 0;
        }""", t,
    )
    page.wait_for_function(
        "document.getElementById('caption').classList.contains('is-visible')", timeout=15000
    )
    page.wait_for_timeout(900)  # caption CSS transition 0.6s
    page.evaluate("""() => {
      const a = window.__AETHERION__;
      a.actTime = 3.3; a.surge = 0; a.waves = []; a.flash = 0;
      a.captionAct = -1; // force text refresh for current act
    }""")
    wait_frames(page, frames)
    kill_cursor(page)
    page.evaluate("window.__AETHERION__.noteActivity && window.__AETHERION__.noteActivity()")
    wait_frames(page, 1)


BOX_JS = """() => {
  const out = {};
  const ids = ['topbar','brandLink','hero','heroTitle','heroQuote','heroMeta','telemetry','coreMarker','caption','timeline'];
  for (const id of ids) {
    const el = document.getElementById(id);
    if (!el) continue;
    const cs = getComputedStyle(el);
    const r = el.getBoundingClientRect();
    out[id] = {x: +r.x.toFixed(1), y: +r.y.toFixed(1), w: +r.width.toFixed(1), h: +r.height.toFixed(1),
               right: +r.right.toFixed(1), bottom: +r.bottom.toFixed(1), display: cs.display,
               visibility: cs.visibility, opacity: cs.opacity};
  }
  out._viewport = {w: innerWidth, h: innerHeight};
  out._scroll = {sw: document.documentElement.scrollWidth, sh: document.documentElement.scrollHeight};
  for (const id of ['heroKicker','heroTitle','heroQuote','heroTag','heroActIndex','tempValue','captionLabel','captionText','deck']) {
    const el = document.getElementById(id) || document.querySelector('.' + id);
    if (!el) continue;
    const cs = getComputedStyle(el);
    out['style_'+id] = {fontSize: cs.fontSize, lineHeight: cs.lineHeight, color: cs.color, fontFamily: cs.fontFamily.slice(0,60)};
  }
  return out;
}"""


def snapshot_state(page, tag):
    st = page.evaluate("""() => {
      const a = window.__AETHERION__;
      return {
        act: a.actIndex, actTime: +a.actTime.toFixed(2), frameCount: a.frameCount,
        renderScale: a.renderScale, quality: a.quality,
        heroOpacity: getComputedStyle(document.getElementById('hero')).opacity,
        titleOpacity: getComputedStyle(document.getElementById('heroTitle')).opacity,
        uiOpacity: getComputedStyle(document.getElementById('ui')).opacity,
        caption: document.getElementById('caption').classList.contains('is-visible'),
        captionOpacity: getComputedStyle(document.getElementById('caption')).opacity,
        heroTitle: document.getElementById('heroTitle').textContent,
        captionText: document.getElementById('captionText').textContent,
        activeChapter: (document.querySelector('.chapter.is-active .chapter-name') || {}).textContent || '',
        bodyClass: document.body.className,
      };
    }""")
    return {"tag": tag, **st}


def capture_desktop(browser, base, report, logs):
    ctx, page = new_page(browser, 1440, 900, False, logs)
    goto(page, base + Q)
    page.screenshot(path=os.path.join(OUT, "desktop-intro.png"))
    report.append(snapshot_state(page, "desktop-intro"))

    enter_engine(page, click=True)
    for i, name in enumerate(ACTS):
        set_act(page, i, 1.2)
        path = os.path.join(OUT, f"desktop-act{i+1}-{name}.png")
        page.screenshot(path=path)
        report.append(snapshot_state(page, f"desktop-act{i+1}-{name}"))

    set_caption(page, 2, 3.3)
    page.screenshot(path=os.path.join(OUT, "desktop-caption-orbit.png"))
    report.append(snapshot_state(page, "desktop-caption-orbit"))

    # Manifesto panel (desktop), top and scrolled bottom
    page.evaluate("window.__AETHERION__.toggleAbout(true)")
    page.wait_for_function("document.getElementById('about').classList.contains('is-open')", timeout=15000)
    page.wait_for_timeout(1100)
    wait_frames(page, 1)
    kill_cursor(page)
    page.evaluate("document.getElementById('aboutClose').blur()")
    page.screenshot(path=os.path.join(OUT, "desktop-manifesto-top.png"))
    report.append(snapshot_state(page, "desktop-manifesto-top"))
    page.evaluate("""() => { const p = document.querySelector('.about-panel'); p.scrollTop = p.scrollHeight; }""")
    page.wait_for_timeout(400)
    wait_frames(page, 1)
    page.screenshot(path=os.path.join(OUT, "desktop-manifesto-bottom.png"))
    report.append(snapshot_state(page, "desktop-manifesto-bottom"))

    # Layout boxes (after closing)
    page.evaluate("window.__AETHERION__.toggleAbout(false)")
    page.wait_for_timeout(900)
    report.append({"tag": "desktop-boxes", "boxes": page.evaluate(BOX_JS)})
    ctx.close()


def capture_mobile(browser, base, report, logs):
    ctx, page = new_page(browser, 390, 844, True, logs)
    goto(page, base + Q)
    page.screenshot(path=os.path.join(OUT, "mobile-intro.png"))
    report.append(snapshot_state(page, "mobile-intro"))

    enter_engine(page, click=True)
    set_act(page, 2, 1.2)
    page.screenshot(path=os.path.join(OUT, "mobile-orbit.png"))
    report.append(snapshot_state(page, "mobile-orbit"))

    set_caption(page, 2, 3.3)
    page.screenshot(path=os.path.join(OUT, "mobile-caption-orbit.png"))
    report.append(snapshot_state(page, "mobile-caption-orbit"))
    report.append({"tag": "mobile-boxes", "boxes": page.evaluate(BOX_JS)})

    # Mobile manifesto
    page.evaluate("window.__AETHERION__.toggleAbout(true)")
    page.wait_for_function("document.getElementById('about').classList.contains('is-open')", timeout=15000)
    page.wait_for_timeout(1100)
    wait_frames(page, 1)
    kill_cursor(page)
    page.evaluate("document.getElementById('aboutClose').blur()")
    page.screenshot(path=os.path.join(OUT, "mobile-manifesto-top.png"))
    page.evaluate("""() => { const p = document.querySelector('.about-panel'); p.scrollTop = p.scrollHeight; }""")
    page.wait_for_timeout(400)
    wait_frames(page, 1)
    page.screenshot(path=os.path.join(OUT, "mobile-manifesto-bottom.png"))
    ctx.close()


def capture_landscape(browser, base, report, logs):
    ctx, page = new_page(browser, 844, 390, True, logs)
    goto(page, base + Q)
    page.screenshot(path=os.path.join(OUT, "landscape-intro.png"))
    report.append(snapshot_state(page, "landscape-intro"))

    enter_engine(page, click=True)
    set_act(page, 2, 1.2)
    page.screenshot(path=os.path.join(OUT, "landscape-orbit.png"))
    report.append(snapshot_state(page, "landscape-orbit"))
    report.append({"tag": "landscape-boxes", "boxes": page.evaluate(BOX_JS)})

    set_caption(page, 2, 3.3)
    page.screenshot(path=os.path.join(OUT, "landscape-caption-orbit.png"))
    report.append(snapshot_state(page, "landscape-caption-orbit"))
    ctx.close()


def capture_live_default(browser, base, report, logs):
    ctx, page = new_page(browser, 1440, 900, False, logs)
    goto(page, base, settle_ms=3800)
    page.screenshot(path=os.path.join(OUT, "live-default-intro.png"))
    report.append(snapshot_state(page, "live-default-intro"))
    # Also capture the live default (no snap, adaptive on) after entering, for a reality check.
    enter_engine(page, click=True)
    page.wait_for_timeout(2600)
    wait_frames(page, 2)
    page.evaluate("""() => {
      const a = window.__AETHERION__;
      a.actTime = 1.2; a.surge = 0; a.waves = [];
    }""")
    wait_frames(page, 2)
    kill_cursor(page)
    page.screenshot(path=os.path.join(OUT, "live-default-orbit.png"))
    report.append(snapshot_state(page, "live-default-orbit"))
    ctx.close()


def main():
    args = parse_opts()
    os.makedirs(OUT, exist_ok=True)
    only = [s.strip() for s in args.only.split(",") if s.strip()]
    report, logs = [], []
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=CHROME, headless=True, args=ARGS)
        jobs = [
            ("live", capture_live_default),
            ("desktop", capture_desktop),
            ("mobile", capture_mobile),
            ("landscape", capture_landscape),
        ]
        for name, fn in jobs:
            if only and name not in only:
                continue
            t0 = time.time()
            print(f"== {name} ==", flush=True)
            try:
                fn(browser, args.base, report, logs)
                print(f"   done in {time.time()-t0:.1f}s", flush=True)
            except Exception as e:
                print(f"   FAILED after {time.time()-t0:.1f}s: {type(e).__name__}: {e}", flush=True)
                report.append({"tag": f"{name}-ERROR", "error": f"{type(e).__name__}: {e}"})
            with open(os.path.join(HERE, "capture-report.json"), "w") as f:
                json.dump({"states": report, "console": [l for l in logs if l["type"] in ("error","warning","pageerror")]}, f, indent=2)
        browser.close()
    errs = [l for l in logs if l["type"] in ("error", "pageerror")]
    warns = [l for l in logs if l["type"] == "warning"]
    print(f"CONSOLE errors={len(errs)} warnings={len(warns)}")
    for e in (errs + warns)[:20]:
        print("  ", e["type"], e["text"][:200])


if __name__ == "__main__":
    main()
