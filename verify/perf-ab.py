#!/usr/bin/env python3
"""Interleaved before/after performance A/B for ÆTHERION (headless Chromium + SwiftShader).

Runs the SAME browser build against two document roots in alternating order (A,B / B,A / ...),
so host-load drift affects both sides equally, and reports median real rAF frame time + FPS.

Modes:
  default      1440x900, no query (adaptive on, auto-detected soft tier), clicks Enter
  soft_enter   1440x900, quality=soft&adaptive=0, clicks Enter (audio + live HUD + captions)
  soft_intro   1440x900, quality=soft&adaptive=0, attract/intro screen
  high_intro   1280x720, quality=high&adaptive=0, full internal resolution intro
  high_enter   1280x720, quality=high&adaptive=0, clicks Enter (full internal resolution + HUD + audio)

Usage:
  python3 verify/perf-ab.py --before /tmp/aetherion-baseline --after . --out verify/perf-ab.json \
      --rounds 4 --frames 8
  (use --modes soft_enter,high_intro to limit the run)
"""
from __future__ import annotations
import argparse, functools, http.server, json, os, socketserver, statistics, threading, time
from playwright.sync_api import sync_playwright

ARGS = ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist',
        '--autoplay-policy=no-user-gesture-required', '--disable-dev-shm-usage',
        '--disable-background-timer-throttling', '--disable-renderer-backgrounding',
        '--disable-backgrounding-occluded-windows', '--hide-scrollbars']

MODES = {
    'default':     {'query': '', 'w': 1440, 'h': 900, 'enter': True,  'warmup': 1500, 'tag': 'default_1440'},
    'soft_enter':  {'query': 'quality=soft&adaptive=0', 'w': 1440, 'h': 900, 'enter': True,  'warmup': 1200, 'tag': 'soft_1440_enter'},
    'soft_intro':  {'query': 'quality=soft&adaptive=0&dbg=snap', 'w': 1440, 'h': 900, 'enter': False, 'warmup': 1200, 'tag': 'soft_1440_intro'},
    'high_intro':  {'query': 'quality=high&adaptive=0&dbg=snap', 'w': 1280, 'h': 720, 'enter': False, 'warmup': 1200, 'tag': 'high_1280_intro'},
    'high_enter':  {'query': 'quality=high&adaptive=0&dbg=snap', 'w': 1280, 'h': 720, 'enter': True,  'warmup': 1200, 'tag': 'high_1280_enter'},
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


def sample(browser, root, cfg, n=8, timeout=45.0):
    """One fresh context: measure n consecutive real rAF deltas after warm-up."""
    srv, port = serve(root)
    try:
        ctx = browser.new_context(viewport={'width': cfg['w'], 'height': cfg['h']}, device_scale_factor=1)
        pg = ctx.new_page()
        pg.set_default_timeout(200000)
        errs = []
        pg.on('console', lambda m: errs.append(m.text[:200]) if m.type == 'error' else None)
        pg.on('pageerror', lambda e: errs.append(str(e)[:200]))
        pg.goto(f'http://127.0.0.1:{port}/index.html' + (('?' + cfg['query']) if cfg['query'] else ''),
                wait_until='domcontentloaded', timeout=120000)
        pg.wait_for_function("document.body.classList.contains('is-ready')", timeout=200000)
        if cfg['enter']:
            pg.click('#enterBtn')
            pg.wait_for_function("document.body.classList.contains('is-entered')", timeout=60000)
        pg.wait_for_timeout(cfg['warmup'])
        pg.evaluate("""() => {
          window.__pa = { deltas: [], on: true };
          let last = performance.now();
          const loop = (t) => { if (window.__pa.on) window.__pa.deltas.push(t - last); last = t; requestAnimationFrame(loop); };
          requestAnimationFrame(loop);
        }""")
        f0 = pg.evaluate("window.__AETHERION__.frameCount")
        t0 = time.time()
        while time.time() - t0 < timeout:
            pg.wait_for_timeout(100)
            if pg.evaluate("window.__AETHERION__.frameCount - %d" % f0) >= n:
                break
        fc = pg.evaluate("window.__AETHERION__.frameCount - %d" % f0)
        pd = pg.evaluate("window.__pa.deltas.slice(-%d)" % (n + 2))
        pg.evaluate("window.__pa.on = false")
        wall = (time.time() - t0) * 1000.0 / max(fc, 1)
        meta = pg.evaluate("""() => { const a = window.__AETHERION__; return {
          quality: a.quality, scale: a.renderScale, scene: [a.sceneW, a.sceneH], canvas: [a.canvas.width, a.canvas.height],
          glRenderer: a.glRenderer, programs: Object.keys(a.prog).length }; }""")
        deltas = pd[1:] if len(pd) > 1 else pd          # drop the first delta (includes loop injection frame)
        deltas = [d for d in deltas if d < 5000]
        med = statistics.median(deltas) if deltas else wall
        ctx.close()
        return {'median_ms': round(med, 1), 'wall_ms': round(wall, 1), 'fps': round(1000.0 / med, 2) if med else 0.0,
                'deltas_ms': [round(d) for d in deltas], 'frames': fc, 'meta': meta, 'console_errors': errs[:2]}
    finally:
        srv.shutdown()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--before', required=True, help='document root of baseline build')
    ap.add_argument('--after', required=True, help='document root of optimised build')
    ap.add_argument('--out', default=None)
    ap.add_argument('--rounds', type=int, default=3)
    ap.add_argument('--frames', type=int, default=8)
    ap.add_argument('--modes', default='default,soft_enter,soft_intro,high_intro,high_enter')
    args = ap.parse_args()
    before = os.path.abspath(args.before)
    after = os.path.abspath(args.after)
    roots = [('before', before), ('after', after)]
    modes = [m.strip() for m in args.modes.split(',') if m.strip()]
    report = {'generated_at': time.strftime('%Y-%m-%d %H:%M:%S'), 'before_root': before, 'after_root': after,
              'chrome_args': ARGS, 'rounds': args.rounds, 'frames': args.frames, 'modes': {}}
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True, args=ARGS)
        try:
            for mode in modes:
                cfg = MODES[mode]
                vals = {'before': [], 'after': []}
                logs = []
                for r in range(args.rounds):
                    order = roots if r % 2 == 0 else list(reversed(roots))
                    for name, root in order:
                        res = sample(browser, root, cfg, args.frames)
                        vals[name].append(res['median_ms'])
                        logs.append({'round': r, 'side': name, **res})
                        print(f"[{mode}] r{r} {name:6s} median={res['median_ms']:6.1f}ms fps={res['fps']:5.2f} "
                              f"wall={res['wall_ms']:6.1f}ms scale={res['meta']['scale']} "
                              f"scene={res['meta']['scene']} errs={res['console_errors']}", flush=True)
                bmed = statistics.median(vals['before'])
                amed = statistics.median(vals['after'])
                # Primary throughput metric: median of per-round wall time per rendered frame (less quantised
                # than single rAF deltas which snap to vsync multiples on some hosts).
                bw = [x['wall_ms'] for x in logs if x['side'] == 'before']
                aw = [x['wall_ms'] for x in logs if x['side'] == 'after']
                bw_med = statistics.median(bw)
                aw_med = statistics.median(aw)
                ratio_med = (bmed / amed) if amed else None
                ratio_wall = (bw_med / aw_med) if aw_med else None
                entry = {'tag': cfg['tag'], 'query': cfg['query'], 'viewport': [cfg['w'], cfg['h']], 'enter': cfg['enter'],
                         'metric': 'wall_ms_per_frame (median across rounds)',
                         'before_wall_ms': round(bw_med, 1), 'after_wall_ms': round(aw_med, 1),
                         'before_fps': round(1000.0 / bw_med, 2), 'after_fps': round(1000.0 / aw_med, 2),
                         'speedup': round(ratio_wall, 2) if ratio_wall else None,
                         'improvement_pct': round((ratio_wall - 1.0) * 100.0, 1) if ratio_wall else None,
                         'rAF_median_before_ms': round(bmed, 1), 'rAF_median_after_ms': round(amed, 1),
                         'rAF_median_speedup': round(ratio_med, 2) if ratio_med else None,
                         'per_round_before_wall_ms': bw, 'per_round_after_wall_ms': aw,
                         'samples': logs}
                report['modes'][mode] = entry
                print(f"  => {mode}: wall/frame before {bw_med:.1f}ms ({1000/bw_med:.2f} fps) -> after {aw_med:.1f}ms "
                      f"({1000/aw_med:.2f} fps) = {ratio_wall:.2f}x ({(ratio_wall-1)*100:.0f}% faster); "
                      f"rAF median {bmed:.1f}->{amed:.1f}ms ({ratio_med:.2f}x)", flush=True)
        finally:
            browser.close()
    out = args.out or os.path.join(os.path.dirname(os.path.abspath(__file__)), 'perf-ab.json')
    with open(out, 'w') as fh:
        json.dump(report, fh, indent=2)
    print('wrote', out)


if __name__ == '__main__':
    main()
