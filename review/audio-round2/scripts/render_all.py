#!/usr/bin/env python3
"""Round-2 independent audio render driver for ÆTHERION.

Serves the repo over localhost, drives review/audio-round2/harness.html in headless Chrome
(SwiftShader), renders fresh WAVs into review/audio-round2/renders/ and stems/ and writes
renders/manifest.json. Does not touch production files.
"""
from __future__ import annotations
import base64, functools, hashlib, json, os, sys, threading, time, traceback
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
R2 = os.path.dirname(HERE)
ROOT = os.path.dirname(os.path.dirname(R2))
RENDERS = os.path.join(R2, "renders")
STEMS = os.path.join(R2, "stems")
os.makedirs(RENDERS, exist_ok=True)
os.makedirs(STEMS, exist_ok=True)


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def start_server():
    h = functools.partial(Quiet, directory=ROOT)
    ThreadingHTTPServer.allow_reuse_address = True
    srv = ThreadingHTTPServer(("127.0.0.1", 0), h)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, srv.server_address[1]


def launch(p):
    args = [
        "--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist",
        "--autoplay-policy=no-user-gesture-required", "--disable-dev-shm-usage", "--hide-scrollbars",
    ]
    return p.chromium.launch(headless=True, executable_path="/usr/bin/google-chrome", args=args)


def main():
    only = set(sys.argv[1:])
    srv, port = start_server()
    manifest = {"generated_at": time.strftime("%Y-%m-%d %H:%M:%S"), "renders": {}, "meta": None}
    sha = hashlib.sha256(open(os.path.join(ROOT, "js", "audio.js"), "rb").read()).hexdigest()
    manifest["audio_js_sha256"] = sha
    t_all = time.time()
    try:
        with sync_playwright() as p:
            browser = launch(p)
            page = browser.new_page(viewport={"width": 1280, "height": 800})
            page.set_default_timeout(600000)
            logs = []
            page.on("console", lambda m: logs.append({"type": m.type, "text": m.text}))
            page.on("pageerror", lambda e: logs.append({"type": "pageerror", "text": str(e)}))
            page.goto(f"http://127.0.0.1:{port}/review/audio-round2/harness.html", wait_until="load")
            page.wait_for_function("window.audit && window.audit.ready === true", timeout=60000)
            meta = page.evaluate("() => window.audit.arrangementMeta()")
            manifest["meta"] = meta
            voices = meta["voiceLines"]
            print(f"harness ready; audio.js sha256={sha[:16]}…; {len(voices)} voice lines", flush=True)

            def save(name, b64, subdir, extra=None):
                raw = base64.b64decode(b64)
                path = os.path.join(subdir, name)
                with open(path, "wb") as fh:
                    fh.write(raw)
                manifest["renders"][name] = {"path": os.path.relpath(path, ROOT), "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}
                if extra:
                    manifest["renders"][name].update(extra)
                return path

            def want(name, cat):
                if only and not (cat in only or name in only):
                    return False
                mf0 = os.path.join(RENDERS, "manifest.json")
                if "force" not in only and os.path.exists(mf0):
                    try:
                        if name in json.load(open(mf0)).get("renders", {}):
                            return False
                    except Exception:
                        pass
                return True

            def render(name, subdir, js, *args, extra=None, cat=None):
                cat = cat or ("full14" if "_full14" in name else "novoice14" if "_novoice14" in name else "voices" if name.startswith("voice") else "duck" if "duckonly" in name else "long" if "novoice_full" in name else "sfx" if name.startswith("sfx_") else "switch" if name.startswith("switch_") else "other")
                if not want(name, cat):
                    return
                t0 = time.time()
                res = page.evaluate(js, *args)
                if isinstance(res, str):
                    res = {"wav": res}
                save(name, res["wav"], subdir, extra)
                dt = time.time() - t0
                print(f"  {name}: {dt:.1f}s" + (f" peak={res.get('peak'):.4f} rms={res.get('rms'):.5f}" if "peak" in res else ""), flush=True)

            # A. 14 s full mixes WITH voice, all 5 acts
            for i in range(5):
                render(f"act{i}_full14.wav", RENDERS, "(o) => window.audit.renderBase64(o)",
                       {"act": i, "seconds": 14, "includeVoice": True, "sampleRate": 48000}, extra={"kind": "full14", "act": i})

            # B. 14 s no-voice mixes, all 5 acts
            for i in range(5):
                render(f"act{i}_novoice14.wav", RENDERS, "([a, s]) => window.audit.renderNoVoice(a, s)", [i, 14], extra={"kind": "novoice14", "act": i})

            # C. Oracle stems: wet (voice-only at 0.35 s through full FX/master) and dry (no vocal rev/delay)
            for v in voices:
                i = v["act"]
                secs = round(float(v["duration"]) + 1.8, 3)
                render(f"voice{i}_wet.wav", STEMS, "(o) => window.audit.renderBase64(o)",
                       {"act": i, "seconds": secs, "includeVoice": True, "voiceOnly": True, "sampleRate": 48000}, extra={"kind": "voice_wet", "act": i}, cat="voices")
                secs_d = round(float(v["duration"]) + 1.6, 3)
                render(f"voice{i}_dry.wav", STEMS, "(o) => window.audit.renderBase64(o)",
                       {"act": i, "seconds": secs_d, "includeVoice": True, "voiceOnly": True, "voiceDry": True, "sampleRate": 48000}, extra={"kind": "voice_dry", "act": i}, cat="voices")

            # D. duck-only renders (no voice audio, ducking automation only) per act
            for i in (2, 4):
                render(f"act{i}_duckonly14.wav", RENDERS, "([a, s]) => window.audit.renderDuckOnly(a, s)", [i, 14], extra={"kind": "duckonly14", "act": i}, cat="duck")

            # E. full-length no-voice renders for late-act evolution (26 s = 10.4 bars, covers Eternity's 26 s act)
            for i, secs in ((4, 26.0), (1, 24.0), (2, 26.0)):
                render(f"act{i}_novoice_full.wav", RENDERS, "([a, s]) => window.audit.renderNoVoice(a, s)", [i, secs], extra={"kind": "novoice_full", "act": i}, cat="long")

            # F. SFX renders
            for i in range(5):
                render(f"sfx_surge_act{i}.wav", RENDERS, "(o) => window.audit.renderSfx('surge', o)", {"act": i, "seconds": 2.6}, extra={"kind": "surge", "act": i}, cat="sfx")
            for i in range(5):
                j = (i + 1) % 5
                render(f"sfx_transition_{i}to{j}.wav", RENDERS, "(o) => window.audit.renderSfx('transition', o)", {"from": i, "to": j, "seconds": 4.0}, extra={"kind": "transition"}, cat="sfx")
            render("sfx_hover.wav", RENDERS, "(o) => window.audit.renderSfx('hover', o)", {"seconds": 0.8}, extra={"kind": "hover"}, cat="sfx")
            render("sfx_click.wav", RENDERS, "(o) => window.audit.renderSfx('click', o)", {"seconds": 0.8}, extra={"kind": "click"}, cat="sfx")

            # G. switch scenes (setAct crossfade + transition + destination oracle)
            render("switch_2to4.wav", RENDERS, "([f, t, sw, sec]) => window.audit.renderSwitchScene(f, t, sw, sec)", [2, 4, 4.0, 11.5], extra={"kind": "switch", "from": 2, "to": 4, "switchAt": 4.0}, cat="switch")
            render("switch_0to1.wav", RENDERS, "([f, t, sw, sec]) => window.audit.renderSwitchScene(f, t, sw, sec)", [0, 1, 3.2, 10.5], extra={"kind": "switch", "from": 0, "to": 1, "switchAt": 3.2}, cat="switch")

            manifest["console"] = logs
            manifest["elapsed_s"] = round(time.time() - t_all, 1)
            print(f"done in {manifest['elapsed_s']}s; console entries: {len(logs)}", flush=True)
            browser.close()
    except Exception:
        traceback.print_exc()
        manifest["fatal"] = traceback.format_exc()
    finally:
        srv.shutdown()
    # merge with previous manifest if partial run
    mf = os.path.join(RENDERS, "manifest.json")
    if only and os.path.exists(mf):
        old = json.load(open(mf))
        old["renders"].update(manifest.get("renders", {}))
        if manifest.get("meta"):
            old["meta"] = manifest["meta"]
        old["audio_js_sha256"] = manifest.get("audio_js_sha256", old.get("audio_js_sha256"))
        old["console"] = manifest.get("console", old.get("console"))
        old["elapsed_s"] = manifest.get("elapsed_s", old.get("elapsed_s"))
        manifest = old
    with open(mf, "w") as fh:
        json.dump(manifest, fh, indent=2)
    print("manifest:", mf)
    return 0 if "fatal" not in manifest else 1


if __name__ == "__main__":
    sys.exit(main())
