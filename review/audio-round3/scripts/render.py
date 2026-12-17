#!/usr/bin/env python3
"""Round-3 independent offline renders of the CURRENT js/audio.js via verify/audio-offline.html.
Resumable: skips files that already exist; fresh browser per render (host is CPU-starved)."""
import base64, functools, json, os, sys, threading, time
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from playwright.sync_api import sync_playwright

ROOT = "/home/ubuntu/.t3/scratch/2026-12-16-goal-3d-s-tier-5-b8da3eac"
OUT = os.path.join(ROOT, "review/audio-round3/renders")
ACT_FILES = ["genesis", "awakening", "orbit", "rift", "eternity"]
ARGS = ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader",
        "--ignore-gpu-blocklist", "--autoplay-policy=no-user-gesture-required",
        "--disable-dev-shm-usage", "--disable-background-networking"]


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def serve():
    h = functools.partial(Quiet, directory=ROOT)
    ThreadingHTTPServer.allow_reuse_address = True
    s = ThreadingHTTPServer(("127.0.0.1", 0), h)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return s, s.server_address[1]


def open_page(p, base, console):
    browser = p.chromium.launch(executable_path="/usr/bin/google-chrome", headless=True, args=ARGS)
    page = browser.new_page()
    page.on("console", lambda m: console.append((m.type, m.text)))
    page.on("pageerror", lambda e: console.append(("pageerror", str(e))))
    page.goto(f"{base}/verify/audio-offline.html", wait_until="load", timeout=120000)
    page.wait_for_function("window.verify && window.verify.ready === true", timeout=120000)
    return browser, page


def main():
    os.makedirs(OUT, exist_ok=True)
    srv, port = serve()
    base = f"http://127.0.0.1:{port}"
    console = []
    meta_path = os.path.join(ROOT, "review/audio-round3/analysis/render_meta" + os.environ.get("META_SUFFIX", "") + ".json")
    meta = {"renders": [], "console": []}
    if os.path.exists(meta_path):
        try:
            meta = json.load(open(meta_path))
        except Exception:
            pass
    done = {r["name"] for r in meta.get("renders", []) if os.path.exists(os.path.join(OUT, r["name"]))}
    with sync_playwright() as p:
        browser, page = open_page(p, base, console)
        lines = page.evaluate("window.verify.voiceLines")
        meta["voiceLines"] = lines
        browser.close()
        print("voiceLines:", json.dumps(lines, ensure_ascii=False)[:300])

        jobs = []
        for a, nm in enumerate(ACT_FILES):
            jobs.append((f"mix_{nm}_14.wav", {"act": a, "seconds": 14, "includeVoice": True}, "renderBase64"))
        for a, nm in enumerate(ACT_FILES):
            secs = round(lines[a]["duration"] + 1.8, 3)
            jobs.append((f"voicedry_{nm}.wav", {"act": a, "seconds": secs, "includeVoice": True, "voiceOnly": True, "voiceDry": True}, "renderBase64"))
            jobs.append((f"voicewet_{nm}.wav", {"act": a, "seconds": secs, "includeVoice": True, "voiceOnly": True}, "renderBase64"))
        for a, nm in enumerate(ACT_FILES):
            jobs.append((f"bed_{nm}_14.wav", {"act": a, "seconds": 14, "includeVoice": False}, "renderBase64"))
        for a, nm in enumerate(ACT_FILES):
            jobs.append((f"duck_{nm}_14.wav", {"act": a, "seconds": 14, "includeVoice": False, "duckOnly": True}, "renderBase64"))
        for a, nm in enumerate(ACT_FILES):
            secs = round(lines[a]["duration"] + 1.8, 3)
            jobs.append((f"voicewet_{nm}.wav", {"act": a, "seconds": secs, "includeVoice": True, "voiceOnly": True}, "renderBase64"))
            jobs.append((f"voicedry_{nm}.wav", {"act": a, "seconds": secs, "includeVoice": True, "voiceOnly": True, "voiceDry": True}, "renderBase64"))
        for a, nm in enumerate(ACT_FILES):
            jobs.append((f"long_{nm}_25.wav", {"act": a, "seconds": 25, "includeVoice": False}, "renderBase64"))
        for a, nm in enumerate(ACT_FILES):
            jobs.append((f"sfx_surge_{nm}.wav", {"kind": "surge", "act": a}, "renderSfxBase64"))
        for a in range(5):
            jobs.append((f"sfx_transition_{a}to{(a+1)%5}.wav", {"kind": "transition", "from": a, "to": (a + 1) % 5}, "renderSfxBase64"))
        jobs.append(("sfx_hover.wav", {"kind": "hover"}, "renderSfxBase64"))
        jobs.append(("sfx_click.wav", {"kind": "click"}, "renderSfxBase64"))

        import re as _re
        flt = os.environ.get("RENDER_FILTER")
        for name, opts, fn in jobs:
            path = os.path.join(OUT, name)
            if flt and not _re.search(flt, name):
                continue
            if os.path.exists(path) and os.path.getsize(path) > 1000:
                continue
            t0 = time.time()
            ok = False
            for attempt in range(3):
                try:
                    browser, page = open_page(p, base, console)
                    b64 = page.evaluate("([opts, fn]) => window.verify[fn](opts)", [opts, fn])
                    data = base64.b64decode(b64)
                    with open(path, "wb") as f:
                        f.write(data)
                    browser.close()
                    ok = True
                    ms = int((time.time() - t0) * 1000)
                    meta["renders"] = [r for r in meta.get("renders", []) if r["name"] != name]
                    meta["renders"].append({"name": name, "opts": opts, "bytes": len(data), "ms": ms, "attempt": attempt + 1})
                    json.dump(meta, open(meta_path, "w"), indent=1)
                    print(f"{name}: {len(data)} bytes in {ms} ms (attempt {attempt+1})", flush=True)
                    break
                except Exception as e:
                    print(f"{name}: attempt {attempt+1} failed: {str(e)[:160]}", flush=True)
                    try:
                        browser.close()
                    except Exception:
                        pass
                    time.sleep(2)
            if not ok:
                print(f"FAILED {name}", flush=True)

        meta["console"] = console
        json.dump(meta, open(meta_path, "w"), indent=1)
    srv.shutdown()
    print("done; console entries:", len(console))
    for c in console[:10]:
        print("  ", c)


if __name__ == "__main__":
    main()
