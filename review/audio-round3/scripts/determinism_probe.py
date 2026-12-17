#!/usr/bin/env python3
"""Determinism probe: render short clips repeatedly and compare hashes (same page vs fresh pages)."""
import base64, functools, hashlib, json, os, threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from playwright.sync_api import sync_playwright

ROOT = "/home/ubuntu/.t3/scratch/2026-12-16-goal-3d-s-tier-5-b8da3eac"
ARGS = ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader",
        "--ignore-gpu-blocklist", "--autoplay-policy=no-user-gesture-required", "--disable-dev-shm-usage"]


class Q(SimpleHTTPRequestHandler):
    def log_message(self, *a): pass


def main():
    h = functools.partial(Q, directory=ROOT)
    ThreadingHTTPServer.allow_reuse_address = True
    srv = ThreadingHTTPServer(("127.0.0.1", 0), h)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_address[1]}"
    res = {}
    with sync_playwright() as p:
        for label in ["same_page", "fresh_page_1", "fresh_page_2"]:
            b = p.chromium.launch(executable_path="/usr/bin/google-chrome", headless=True, args=ARGS)
            pg = b.new_page()
            pg.goto(f"{base}/verify/audio-offline.html", wait_until="load")
            pg.wait_for_function("window.verify && window.verify.ready === true", timeout=120000)
            opts = {"act": 4, "seconds": 5, "includeVoice": False}
            h1 = hashlib.sha256(base64.b64decode(pg.evaluate("(o)=>window.verify.renderBase64(o)", opts))).hexdigest()[:16]
            if label == "same_page":
                h2 = hashlib.sha256(base64.b64decode(pg.evaluate("(o)=>window.verify.renderBase64(o)", opts))).hexdigest()[:16]
                res["same_page_second"] = h2
            res[label] = h1
            b.close()
    srv.shutdown()
    print(json.dumps(res, indent=1))
    json.dump(res, open(os.path.join(ROOT, "review/audio-round3/analysis/determinism.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
