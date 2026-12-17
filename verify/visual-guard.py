#!/usr/bin/env python3
"""Deterministic visual-quality guard for ÆTHERION performance work.

Captures pixel-exact-comparable stills from a baseline root and an optimised root using a virtual
rAF clock, frozen render loop, fixed mood/time/camera and CSS animations/transitions disabled.
For every act (intro + five acts) and tier (high full-res, soft), compares the after frame against
the before frame and reports PSNR, mean absolute error, p95/p99 error, 8x8-window SSIM (luma) and
mean luminance delta. Fails (exit 1) if any image falls below the quality floors.

Usage:
  python3 verify/visual-guard.py --before /tmp/aetherion-baseline --after . \
      --out verify/perf-visual-report.json --shots-dir /tmp/aetherion-visual-guard
"""
from __future__ import annotations
import argparse, functools, http.server, json, os, socketserver, sys, threading
import numpy as np
from PIL import Image
from playwright.sync_api import sync_playwright

ARGS = ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist',
        '--autoplay-policy=no-user-gesture-required', '--disable-dev-shm-usage',
        '--disable-background-timer-throttling', '--disable-renderer-backgrounding',
        '--disable-backgrounding-occluded-windows', '--hide-scrollbars']

VT_JS = r"""
(() => {
  let vt = 0, hold = false;
  window.__vtHold = (v) => { hold = !!v; };
  const orig = window.requestAnimationFrame.bind(window);
  window.requestAnimationFrame = (cb) => orig(() => {
    const a = window.__AETHERION__;
    if (!hold && a && document.body.classList.contains('is-ready') && a.frameCount >= 4) hold = true;
    if (!hold) vt += 16.6667;
    else if (a) a.lastFrame = vt;
    cb(vt);
  });
  const pn = performance.now.bind(performance);
  performance.now = () => hold ? vt : pn();
  window.__resumeLoop = () => { const a = window.__AETHERION__; if (a && a.__paused) { delete a.tick; a.__paused = false; a.tick(pn()); } };
})();
"""

STATES = [('intro', None), ('genesis', 0), ('awakening', 1), ('orbit', 2), ('rift', 3), ('eternity', 4)]
TIERS = {
    'high': {'query': 'quality=high&adaptive=0&dbg=snap', 'w': 1280, 'h': 720},
    'soft': {'query': 'quality=soft&adaptive=0&dbg=snap', 'w': 1280, 'h': 720},
}


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def serve(root):
    socketserver.TCPServer.allow_reuse_address = True
    srv = socketserver.ThreadingTCPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=root))
    port = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, port


def capture(browser, root, tier, side, outdir):
    cfg = TIERS[tier]
    srv, port = serve(os.path.abspath(root))
    try:
        ctx = browser.new_context(viewport={'width': cfg['w'], 'height': cfg['h']}, device_scale_factor=1)
        pg = ctx.new_page()
        pg.set_default_timeout(300000)
        pg.add_init_script(VT_JS)
        errs = []
        pg.on('console', lambda m: errs.append(m.text[:200]) if m.type == 'error' else None)
        pg.on('pageerror', lambda e: errs.append(str(e)[:200]))
        pg.goto(f'http://127.0.0.1:{port}/index.html?{cfg["query"]}', wait_until='domcontentloaded', timeout=120000)
        pg.wait_for_function("document.body.classList.contains('is-ready')", timeout=200000)
        # deterministic typography/layout: no time-dependent CSS animation phases
        pg.add_style_tag(content="*,*::before,*::after{animation:none!important;transition:none!important}")
        pg.wait_for_timeout(250)
        paths = {}
        for name, act in STATES:
            if act is not None:
                pg.evaluate("window.__resumeLoop && window.__resumeLoop()")
                pg.evaluate("""(act) => { const a = window.__AETHERION__;
                  if (a.attract) a.enter(0);
                  a.autoTour = false; a.audioStarted = false; a.audioMuted = true;
                  try { if (a.audio && a.audio.stop) a.audio.stop(); } catch (e) {}
                  a.introShade = 0; a.introFading = false; a.time = 3.0;
                  a.setAct(act, { syncAudio: false }); a.actTime = 2.0;
                  a.surge = 0; a.flash = 0; a.waves = []; a.aboutOpen = false;
                }""", act)
            f0 = pg.evaluate("window.__AETHERION__.frameCount")
            pg.wait_for_function(f"(window.__AETHERION__.frameCount >= {f0 + 6})", timeout=200000, polling=100)
            # freeze the loop (next scheduled rAF becomes a no-op), pin time/mood/pulse/camera, render one exact frame
            pg.evaluate("""(isIntro) => { const a = window.__AETHERION__; a.tick = () => {}; a.__paused = true;
              if (isIntro) { a.time = 0.0727; a.actTime = 3.2727; } else { a.time = 3.0; a.actTime = 2.0; }
              a.updateEnergy(0.016); a.updateMood(0.016); a.updateCamera(0.016); a.updateEffects(0.0); a.updateCaptions();
              a.render(); }""", name == 'intro')
            pg.wait_for_timeout(120)
            path = os.path.join(outdir, f'{tier}-{side}-{name}.png')
            pg.screenshot(path=path, timeout=240000)
            paths[name] = path
        ctx.close()
        return paths, errs
    finally:
        srv.shutdown()


def metrics(before_path, after_path):
    a = np.asarray(Image.open(before_path).convert('RGB'), dtype=np.float32)
    b = np.asarray(Image.open(after_path).convert('RGB'), dtype=np.float32)
    diff = np.abs(a - b)
    mse = float(((a - b) ** 2).mean())
    psnr = float(10.0 * np.log10(255.0 ** 2 / max(mse, 1e-9)))
    g1, g2 = a.mean(2), b.mean(2)
    h, w = g1.shape
    h8, w8 = h // 8, w // 8
    x = g1[:h8 * 8, :w8 * 8].reshape(h8, 8, w8, 8)
    y = g2[:h8 * 8, :w8 * 8].reshape(h8, 8, w8, 8)
    mx, my = x.mean((1, 3)), y.mean((1, 3))
    vx, vy = x.var((1, 3)), y.var((1, 3))
    cxy = ((x - mx[:, None, :, None]) * (y - my[:, None, :, None])).mean((1, 3))
    c1, c2 = (0.01 * 255) ** 2, (0.03 * 255) ** 2
    ssim = float((((2 * mx * my + c1) * (2 * cxy + c2)) / ((mx * mx + my * my + c1) * (vx + vy + c2))).mean())
    return {
        'psnr_db': round(psnr, 2),
        'mean_abs_255': round(float(diff.mean()), 3),
        'p95_abs_255': round(float(np.percentile(diff, 95)), 1),
        'p99_abs_255': round(float(np.percentile(diff, 99)), 1),
        'ssim8_luma': round(ssim, 4),
        'luma_before': round(float(a.mean()), 3),
        'luma_after': round(float(b.mean()), 3),
        'luma_delta_pct': round(float((b.mean() - a.mean()) / max(a.mean(), 1e-6) * 100.0), 2),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--before', required=True)
    ap.add_argument('--after', required=True)
    ap.add_argument('--out', default=None)
    ap.add_argument('--shots-dir', default='/tmp/aetherion-visual-guard')
    ap.add_argument('--tiers', default='high,soft')
    ap.add_argument('--min-ssim', type=float, default=0.92)
    ap.add_argument('--min-psnr', type=float, default=26.0)
    ap.add_argument('--max-mean-abs', type=float, default=4.0)
    args = ap.parse_args()
    os.makedirs(args.shots_dir, exist_ok=True)
    report = {'generated_at': __import__('time').strftime('%Y-%m-%d %H:%M:%S'),
              'before_root': os.path.abspath(args.before), 'after_root': os.path.abspath(args.after),
              'floors': {'min_ssim8': args.min_ssim, 'min_psnr_db': args.min_psnr, 'max_mean_abs_255': args.max_mean_abs},
              'tiers': {}}
    failures = []
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True, args=ARGS)
        try:
            for tier in [t.strip() for t in args.tiers.split(',') if t.strip()]:
                pb, eb = capture(browser, args.before, tier, 'before', args.shots_dir)
                pa, ea = capture(browser, args.after, tier, 'after', args.shots_dir)
                tier_res = {'console_errors_before': eb[:2], 'console_errors_after': ea[:2], 'states': {}}
                for name, _ in STATES:
                    m = metrics(pb[name], pa[name])
                    ok = (m['ssim8_luma'] >= args.min_ssim and m['psnr_db'] >= args.min_psnr
                          and m['mean_abs_255'] <= args.max_mean_abs)
                    m['passes_floor'] = ok
                    tier_res['states'][name] = m
                    print(f"[{tier}] {name:9s} PSNR={m['psnr_db']:5.2f}dB mean_abs={m['mean_abs_255']:.3f} "
                          f"p99={m['p99_abs_255']:.0f} ssim8={m['ssim8_luma']:.4f} "
                          f"luma {m['luma_before']:.2f}->{m['luma_after']:.2f} ({m['luma_delta_pct']:+.2f}%) "
                          f"{'PASS' if ok else 'FAIL'}", flush=True)
                    if not ok:
                        failures.append(f'{tier}/{name}')
                report['tiers'][tier] = tier_res
        finally:
            browser.close()
    report['failures'] = failures
    report['all_pass'] = not failures
    out = args.out or os.path.join(os.path.dirname(os.path.abspath(__file__)), 'perf-visual-report.json')
    with open(out, 'w') as fh:
        json.dump(report, fh, indent=2)
    print('wrote', out, '| all_pass =', not failures)
    sys.exit(0 if not failures else 1)


if __name__ == '__main__':
    main()
