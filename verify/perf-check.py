#!/usr/bin/env python3
"""ÆTHERION performance & graphics-resource benchmark.

Measures (headless Chromium, SwiftShader) boot time, steady-state frame rate / frame times,
main-thread blocking (event-loop lag + long tasks), CPU time per frame, JS heap, per-frame
WebGL draw workload (draw calls, triangles/points, shaded-pixel estimate) and input latency.

Usage:
  python3 verify/perf-check.py --root . --tag after --out verify/perf-report.json [--repeat 2]
  python3 verify/perf-check.py --root /tmp/aetherion-preperf --tag before --out /tmp/before.json --no-input
Writes JSON and prints a compact table. No production files are modified.
"""
from __future__ import annotations
import argparse, functools, http.server, json, os, socketserver, statistics, sys, threading, time
import psutil
from playwright.sync_api import sync_playwright

ARGS = ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist',
        '--autoplay-policy=no-user-gesture-required', '--disable-dev-shm-usage', '--disable-background-timer-throttling',
        '--disable-renderer-backgrounding', '--disable-backgrounding-occluded-windows', '--hide-scrollbars']

INIT_JS = r"""
(() => {
  const p = window.__perf = {
    raf: [], longtasks: [], lagSamples: [], draws: 0, shade: 0, tris: 0, points: 0, inst: 0,
    vp: [1, 1], on: false, lagMax: 0, lagSamplesOn: [],
  };
  requestAnimationFrame(function loop(t) { p.raf.push(t); requestAnimationFrame(loop); });
  try {
    new PerformanceObserver((list) => {
      for (const e of list.getEntries()) if (p.on) p.longtasks.push(e.duration);
    }).observe({ entryTypes: ['longtask'] });
  } catch (e) {}
  let last = performance.now();
  setInterval(() => {
    const now = performance.now();
    const lag = Math.max(0, now - last - 50);
    if (p.on) { p.lagSamples.push(lag); p.lagMax = Math.max(p.lagMax, lag); }
    last = now;
  }, 50);
  const P = WebGL2RenderingContext.prototype;
  const origVP = P.viewport;
  P.viewport = function (x, y, w, h) { p.vp = [w, h]; return origVP.call(this, x, y, w, h); };
  const note = (mode, count, inst) => {
    if (!p.on) return;
    p.draws++; p.inst += inst;
    const n = count * inst;
    if (mode === 4) { p.tris += n / 3; p.shade += p.vp[0] * p.vp[1] * 0.55; }
    else if (mode === 0) { p.points += n; p.shade += Math.min(p.vp[0] * p.vp[1], n * 36); }
    else p.shade += p.vp[0] * p.vp[1];
  };
  const od = P.drawArrays;
  P.drawArrays = function (mode, first, count) { note(mode, count, 1); return od.call(this, mode, first, count); };
  const ode = P.drawElements;
  P.drawElements = function (mode, count, type, off) { note(mode, count, 1); return ode.call(this, mode, count, type, off); };
  const odi = P.drawArraysInstanced;
  P.drawArraysInstanced = function (mode, first, count, inst) { note(mode, count, inst); return odi.call(this, mode, first, count, inst); };
  const odei = P.drawElementsInstanced;
  P.drawElementsInstanced = function (mode, count, type, off, inst) { note(mode, count, inst); return odei.call(this, mode, count, type, off, inst); };
})();
"""

MODES = [
    # name, query, width, height, enter, warmup_ms, target_frames, max_ms
    {"name": "default_1440", "query": "", "w": 1440, "h": 900, "enter": True, "warmup_ms": 4500, "target_frames": 7, "max_ms": 14000},
    {"name": "soft_1440_enter", "query": "quality=soft&adaptive=0", "w": 1440, "h": 900, "enter": True, "warmup_ms": 3200, "target_frames": 8, "max_ms": 13000},
    {"name": "soft_1440_intro", "query": "quality=soft&adaptive=0", "w": 1440, "h": 900, "enter": False, "warmup_ms": 1500, "target_frames": 8, "max_ms": 13000},
    {"name": "high_1280_intro", "query": "quality=high&adaptive=0", "w": 1280, "h": 720, "enter": False, "warmup_ms": 1500, "target_frames": 6, "max_ms": 14000},
    {"name": "high_1280_enter", "query": "quality=high&adaptive=0", "w": 1280, "h": 720, "enter": True, "warmup_ms": 4000, "target_frames": 6, "max_ms": 14000},
]


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def serve(root):
    socketserver.TCPServer.allow_reuse_address = True
    srv = socketserver.ThreadingTCPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=root))
    port = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, port


def chrome_cpu_times():
    """User+system CPU seconds of every chrome descendant of this process."""
    total = 0.0
    try:
        me = psutil.Process(os.getpid())
        for pr in me.children(recursive=True):
            try:
                nm = (pr.name() or "").lower()
                if "chrome" in nm or "headless" in nm:
                    ct = pr.cpu_times()
                    total += ct.user + ct.system
            except Exception:
                pass
    except Exception:
        pass
    return total


def pct(vals, q):
    if not vals:
        return None
    s = sorted(vals)
    return s[min(len(s) - 1, max(0, int(round(q * (len(s) - 1)))))]


def run_mode(browser, base, m, want_input=True):
    ctx = browser.new_context(viewport={"width": m["w"], "height": m["h"]}, device_scale_factor=1)
    pg = ctx.new_page()
    pg.add_init_script(INIT_JS)
    pg.set_default_timeout(180000)
    console_err = []
    pg.on("console", lambda msg: console_err.append(msg.text) if msg.type == "error" else None)
    url = base + "/index.html" + (("?" + m["query"]) if m["query"] else "")
    t0 = time.time()
    pg.goto(url, wait_until="domcontentloaded", timeout=120000)
    pg.wait_for_function("document.body.classList.contains('is-ready')", timeout=180000)
    ready_s = time.time() - t0
    if m["enter"]:
        pg.click("#enterBtn")
        pg.wait_for_function("document.body.classList.contains('is-entered') && window.__AETHERION__.actIndex === 0", timeout=60000)
    pg.wait_for_timeout(m["warmup_ms"])
    info = pg.evaluate("""() => { const a = window.__AETHERION__; const rts = [];
      for (const k of Object.keys(a)) { const v = a[k]; if (v && typeof v === 'object' && 'texture' in v && 'w' in v && 'h' in v) rts.push([k, v.w, v.h, v.hdr ? 8 : 4]); }
      return { quality: a.quality, software: a.softwareGL, glRenderer: a.glRenderer, hdr: a.hdr, scale: a.renderScale, adaptive: a.adaptive, scene: [a.sceneW, a.sceneH], canvas: [a.canvas.width, a.canvas.height], dpr: a.dpr, programs: Object.keys(a.prog).length, rts, counts: { shards: a.shardCount, ticks: a.tickCount, disk: a.disk.count, dust: a.dust.count, stars: a.stars.count, streaks: a.streaks.count }, frame: a.frameCount }; }""")
    # reset measurement window
    pg.evaluate("""() => { const p = window.__perf; p.raf = []; p.longtasks = []; p.lagSamples = []; p.draws = 0; p.shade = 0; p.tris = 0; p.points = 0; p.inst = 0; p.lagMax = 0; p.on = true; window.__f0 = window.__AETHERION__.frameCount; }""")
    cpu0 = chrome_cpu_times()
    tw0 = time.time()
    while (time.time() - tw0) * 1000 < m["max_ms"]:
        pg.wait_for_timeout(250)
        f = pg.evaluate("window.__AETHERION__.frameCount - window.__f0")
        if f >= m["target_frames"]:
            break
    pg.evaluate("window.__perf.on = false")
    wall = time.time() - tw0
    cpu1 = chrome_cpu_times()
    st = pg.evaluate("""() => { const p = window.__perf; const a = window.__AETHERION__; const r = p.raf; const ft = []; for (let i = 2; i < r.length; i++) { const d = r[i] - r[i - 1]; if (d > 0.5 && d < 5000) ft.push(d); }
      const l = p.lagSamples.filter(x => x > 0); const fc = a.frameCount - window.__f0;
      return { frames: fc, raf: r.length, ft_ms: ft, longtasks: p.longtasks.slice(), lag_ms: l, draws: p.draws, tris: p.tris, points: p.points, inst: p.inst, shade: p.shade, scaleEnd: a.renderScale, sceneEnd: [a.sceneW, a.sceneH] }; }""")
    frames = max(1, st["frames"])
    ft = st["ft_ms"] or []
    ft_fps = (1000.0 / statistics.mean(ft)) if ft else None
    res = {
        "name": m["name"], "query": m["query"], "viewport": [m["w"], m["h"]], "enter": m["enter"],
        "ready_s": round(ready_s, 2),
        "frames": st["frames"], "wall_s": round(wall, 2),
        "fps": round(st["frames"] / wall, 3),
        "raf_fps": round(ft_fps, 3) if ft_fps else None,
        "frame_ms_mean": round(statistics.mean(ft), 1) if ft else None,
        "frame_ms_p50": round(pct(ft, 0.5), 1) if ft else None,
        "frame_ms_p95": round(pct(ft, 0.95), 1) if ft else None,
        "frame_ms_max": round(max(ft), 1) if ft else None,
        "longtasks_n": len(st["longtasks"]),
        "longtasks_sum_s": round(sum(st["longtasks"]) / 1000.0, 2),
        "loop_lag_mean_ms": round(statistics.mean(st["lag_ms"]), 1) if st["lag_ms"] else None,
        "loop_lag_max_ms": round(max(st["lag_ms"]), 1) if st["lag_ms"] else None,
        "cpu_ms_per_frame": round((cpu1 - cpu0) * 1000.0 / frames, 1),
        "cpu_util_pct": round((cpu1 - cpu0) / max(wall, 1e-6) * 100.0, 1),
        "draws_per_frame": round(st["draws"] / frames, 1),
        "tris_per_frame": round(st["tris"] / frames, 0),
        "points_per_frame": round(st["points"] / frames, 0),
        "shade_mpix_per_frame": round(st["shade"] / frames / 1e6, 2),
        "quality": info["quality"], "software": info["software"], "gl_renderer": info["glRenderer"], "hdr_scene": info["hdr"], "scale": info["scale"], "scale_end": st["scaleEnd"],
        "scene": info["scene"], "scene_end": st["sceneEnd"], "canvas": info["canvas"], "programs": info["programs"],
        "rts": info["rts"], "rt_mb": round(sum(w * h * b for _, w, h, b in info["rts"]) / 1048576.0, 2),
        "counts": info["counts"],
    }
    # CDP runtime/heap metrics
    try:
        cdp = ctx.new_cdp_session(pg)
        cdp.send("Performance.enable")
        met = {x["name"]: x["value"] for x in cdp.send("Performance.getMetrics")["metrics"]}
        res["js_heap_mb"] = round(met.get("JSHeapUsedSize", 0) / 1048576.0, 2)
        res["js_listeners"] = met.get("JSEventListeners")
        res["dom_nodes"] = met.get("Nodes")
        cdp.detach()
    except Exception as e:
        res["heap_error"] = str(e)
    # forced-sync render cost (3 frames)
    try:
        pg.evaluate("""() => { const a = window.__AETHERION__; const gl = a.gl; const orig = a.render.bind(a);
          a.__syncMs = []; a.__syncOn = true; a.__fSync0 = a.frameCount;
          const px = new Uint8Array(4);
          a.render = function () { const t0 = performance.now(); orig(); gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, px); const t1 = performance.now(); if (a.__syncOn) a.__syncMs.push(t1 - t0); }; }""")
        for _ in range(160):
            pg.wait_for_timeout(250)
            if pg.evaluate("window.__AETHERION__.frameCount - window.__AETHERION__.__fSync0") >= 3:
                break
        sync_ms = pg.evaluate("window.__AETHERION__.__syncMs.slice(-3)")
        res["sync_render_ms_median"] = round(statistics.median(sync_ms), 1) if sync_ms else None
    except Exception as e:
        res["sync_render_ms_median"] = None
        res["sync_error"] = str(e)
    # input latency: keyboard '3' -> Orbit title (only for entered modes)
    if m["enter"] and want_input:
        try:
            ti = time.time()
            pg.keyboard.press("3")
            pg.wait_for_function("window.__AETHERION__.actIndex === 2 && document.getElementById('heroTitle').textContent === 'Orbit'", timeout=20000, polling=20)
            res["input_latency_ms"] = round((time.time() - ti) * 1000.0, 1)
        except Exception:
            res["input_latency_ms"] = None
    res["console_errors"] = console_err[:3]
    ctx.close()
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    ap.add_argument("--tag", default="run")
    ap.add_argument("--out", default=None)
    ap.add_argument("--repeat", type=int, default=1)
    ap.add_argument("--modes", default="")
    ap.add_argument("--no-input", action="store_true")
    args = ap.parse_args()
    root = os.path.abspath(args.root)
    srv, port = serve(root)
    base = f"http://127.0.0.1:{port}"
    modes = [m for m in MODES if (not args.modes or m["name"] in args.modes.split(","))]
    runs = []
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(executable_path="/usr/bin/google-chrome", headless=True, args=ARGS)
            for rep in range(args.repeat):
                for m in modes:
                    r = run_mode(browser, base, m, want_input=not args.no_input)
                    r["rep"] = rep
                    runs.append(r)
                    print(f"[{args.tag}] {m['name']:16s} rep{rep} fps={r['fps']:.2f} frame={r['frame_ms_mean']}ms sync={r['sync_render_ms_median']}ms "
                          f"ready={r['ready_s']}s cpu/f={r['cpu_ms_per_frame']}ms shade={r['shade_mpix_per_frame']}Mpx draws/f={r['draws_per_frame']} "
                          f"lagMax={r['loop_lag_max_ms']}ms input={r.get('input_latency_ms')}ms scale={r['scale']}->{r['scale_end']}", flush=True)
            browser.close()
    finally:
        srv.shutdown()
    # aggregate median across repeats per mode
    agg = {}
    for m in modes:
        rs = [r for r in runs if r["name"] == m["name"]]
        if not rs:
            continue
        keys = ["fps", "raf_fps", "frame_ms_mean", "frame_ms_p50", "frame_ms_p95", "frame_ms_max", "cpu_ms_per_frame", "cpu_util_pct",
                "draws_per_frame", "tris_per_frame", "points_per_frame", "shade_mpix_per_frame", "longtasks_sum_s", "loop_lag_mean_ms", "loop_lag_max_ms",
                "sync_render_ms_median", "ready_s", "input_latency_ms", "js_heap_mb"]
        a = {"name": m["name"], "query": m["query"], "viewport": [m["w"], m["h"]], "enter": m["enter"], "n": len(rs), "quality": rs[0]["quality"], "scene": rs[0]["scene"],
             "canvas": rs[0]["canvas"], "gl_renderer": rs[0]["gl_renderer"], "hdr_scene": rs[0]["hdr_scene"], "programs": rs[0]["programs"], "rt_mb": rs[0]["rt_mb"], "rts": rs[0]["rts"], "counts": rs[0]["counts"],
             "scale": rs[0]["scale"], "scale_end": rs[0]["scale_end"]}
        for k in keys:
            vals = [r[k] for r in rs if isinstance(r.get(k), (int, float))]
            a[k] = round(statistics.median(vals), 3) if vals else None
        a["raw"] = rs
        agg[m["name"]] = a
    report = {"tag": args.tag, "root": root, "generated_at": time.strftime("%Y-%m-%d %H:%M:%S"), "chrome_args": ARGS, "modes": agg, "runs": runs}
    out = args.out or os.path.join(root, "verify", "perf-report.json")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w") as fh:
        json.dump(report, fh, indent=2)
    print("wrote", out)


if __name__ == "__main__":
    main()
