#!/usr/bin/env python3
"""Outside-in check of the deployed ÆTHERION site.

Verifies the public HTTPS endpoint, security/cache headers, TLS certificate,
byte-for-byte hash equality between /var/www/aetherion and the repo, and runs
the live URL in headless Chromium (intro -> enter -> audio -> Orbit).
Writes verify/live-report.json and prints a summary. Exit 0 only if all pass.

Usage: python3 verify/live-check.py
"""
from __future__ import annotations
import hashlib, json, os, socket, ssl, subprocess, sys, time
from datetime import datetime, timezone
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TARGET_DIR = "/var/www/aetherion"
ORIGIN = "https://aetherion.sohail-remote.top"
HOST = "aetherion.sohail-remote.top"
CHROME = "/usr/bin/google-chrome"
FILES = [
    ("/", "index.html", "text/html"),
    ("/css/style.css", "css/style.css", "text/css"),
    ("/js/main.js", "js/main.js", "text/javascript"),
    ("/js/shaders.js", "js/shaders.js", "text/javascript"),
    ("/js/audio.js", "js/audio.js", "text/javascript"),
    ("/js/acts.js", "js/acts.js", "text/javascript"),
    ("/js/geometry.js", "js/geometry.js", "text/javascript"),
    ("/js/gl.js", "js/gl.js", "text/javascript"),
    ("/js/math.js", "js/math.js", "text/javascript"),
    ("/favicon.svg", "favicon.svg", "image/svg+xml"),
    ("/og-cover.jpg", "og-cover.jpg", "image/jpeg"),
]

def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()

def curl(url, extra=None):
    cmd = ["curl", "-4", "-sS", "--max-time", "40", "-D", "-", "-o", "/tmp/opencode/live-body.bin"]
    if extra: cmd += extra
    cmd.append(url)
    p = subprocess.run(cmd, capture_output=True, text=True)
    head = p.stdout
    body = b""
    if os.path.exists("/tmp/opencode/live-body.bin"):
        with open("/tmp/opencode/live-body.bin", "rb") as fh: body = fh.read()
    return p.returncode, head, body

def parse_headers(raw):
    lines = [l.strip() for l in raw.replace("\r\n", "\n").split("\n") if l.strip()]
    status = lines[0] if lines else ""
    headers = {}
    for l in lines[1:]:
        if ":" in l:
            k, v = l.split(":", 1); headers[k.strip().lower()] = v.strip()
    return status, headers

def main():
    os.makedirs(os.path.join(ROOT, "verify", "shots"), exist_ok=True)
    checks, notes, file_rows = {}, {}, []
    t0 = time.time()
    # ---- 1. HTTP + headers + hashes
    for path, rel, expect_ct in FILES:
        rc, rawhead, body = curl(ORIGIN + path)
        status, headers = parse_headers(rawhead)
        local = os.path.join(ROOT, rel)
        remote_hash = hashlib.sha256(body).hexdigest() if body else ""
        local_hash = sha256_file(local)
        deployed = os.path.join(TARGET_DIR, rel)
        deployed_hash = sha256_file(deployed) if os.path.exists(deployed) else None
        ok = (rc == 0 and status.split()[-1:] == ["200"] and expect_ct in headers.get("content-type", "")
              and remote_hash == local_hash == deployed_hash and len(body) > 0)
        checks[f"http_and_hash:{path}"] = ok
        file_rows.append({
            "path": path, "status": status, "content_type": headers.get("content-type"),
            "bytes": len(body), "sha256": remote_hash[:16], "matches_repo": local_hash == remote_hash,
            "matches_deployed": deployed_hash == remote_hash, "cache_control": headers.get("cache-control"),
        })
    # headers from a HEAD of the root
    rc, rawhead, _ = curl(ORIGIN + "/", ["-I"])
    status, headers = parse_headers(rawhead)
    for h in ("x-content-type-options", "referrer-policy", "permissions-policy", "cache-control", "strict-transport-security", "content-security-policy", "x-frame-options"):
        checks[f"security_header:{h}"] = headers.get(h, "") != ""
    csp = headers.get("content-security-policy", "")
    checks["csp_strict_self_only"] = ("default-src 'self'" in csp and "script-src 'self'" in csp and "object-src 'none'" in csp and "frame-ancestors 'none'" in csp and "'unsafe-eval'" not in csp and "'unsafe-inline'" not in csp)
    checks["x_frame_options_deny"] = headers.get("x-frame-options", "").upper() == "DENY"
    checks["http2"] = "HTTP/2" in status or "HTTP/2" in rawhead
    notes["headers_root"] = {k: headers.get(k) for k in ("cache-control", "content-type", "x-content-type-options", "x-frame-options", "referrer-policy", "permissions-policy", "strict-transport-security", "content-security-policy")}
    # server header should be stripped
    checks["server_header_stripped"] = "server" not in headers
    # compression: request gzip for CSS
    rc, rawg, bodyg = curl(ORIGIN + "/css/style.css", ["-H", "Accept-Encoding: gzip"])
    sg, hg = parse_headers(rawg)
    checks["gzip_enabled"] = hg.get("content-encoding") == "gzip"
    # ---- 2. TLS certificate
    try:
        ctx = ssl.create_default_context()
        with socket.create_connection((HOST, 443), timeout=15) as sock:
            with ctx.wrap_socket(sock, server_hostname=HOST) as ss:
                cert = ss.getpeercert()
        issuer = " | ".join(f"{k}={v}" for rdn in cert.get("issuer", ()) for k, v in rdn)
        not_after = cert.get("notAfter")
        checks["tls_valid_public_cert"] = bool(cert) and "Let's Encrypt" in issuer
        notes["tls"] = {"subject": cert.get("subject"), "issuer": issuer, "notBefore": cert.get("notBefore"), "notAfter": not_after, "tls_version": ss.version() if 'ss' in locals() else None}
    except Exception as e:
        checks["tls_valid_public_cert"] = False
        notes["tls_error"] = str(e)
    # ---- 3. Live browser smoke test from the public URL
    console, pageerrors, reqs, failed = [], [], [], []
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=CHROME, headless=True, args=[
            "--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader",
            "--ignore-gpu-blocklist", "--autoplay-policy=no-user-gesture-required", "--disable-dev-shm-usage"])
        # Test-only CSP bypass: Playwright's wait_for_function evaluates a string predicate with eval,
        # which the strict page CSP correctly blocks. The app itself needs no unsafe-eval/unsafe-inline.
        pg = browser.new_page(viewport={"width": 1280, "height": 720}, bypass_csp=True)
        pg.on("console", lambda m: console.append({"type": m.type, "text": m.text}) if m.type in ("error", "warning") else None)
        pg.on("pageerror", lambda e: pageerrors.append(str(e)))
        pg.on("request", lambda r: reqs.append(r.url))
        pg.on("requestfailed", lambda r: failed.append(r.url))
        pg.goto(ORIGIN + "/?quality=low&adaptive=0", wait_until="load", timeout=120000)
        pg.wait_for_function("document.body.classList.contains('is-ready')", timeout=120000)
        pg.wait_for_timeout(2600)
        pg.screenshot(path=os.path.join(ROOT, "verify", "shots", "live-intro.png"))
        intro = pg.evaluate("({intro:document.body.classList.contains('is-intro'), enterVisible:!!document.getElementById('enterBtn').offsetParent, ready:document.body.classList.contains('is-ready'), og:document.querySelector('meta[property=\"og:image\"]')?.content})")
        checks["live_page_ready_intro"] = intro["intro"] and intro["enterVisible"] and intro["ready"]
        checks["live_og_meta"] = intro["og"] == ORIGIN + "/og-cover.jpg"
        pg.click("#enterBtn")
        pg.wait_for_function("document.body.classList.contains('is-entered') && !document.body.classList.contains('is-intro')", timeout=30000)
        pg.wait_for_function("parseFloat(getComputedStyle(document.getElementById('ui')).opacity) > 0.985", timeout=40000)
        pg.wait_for_function("window.__AETHERION__.audio && window.__AETHERION__.audio._ctx && window.__AETHERION__.audio._ctx.state === 'running'", timeout=30000)
        pg.wait_for_function("window.__AETHERION__.audio.getLevels().level > 0.003", timeout=25000)
        st = pg.evaluate("({act:window.__AETHERION__.actIndex, title:document.getElementById('heroTitle').textContent, audioState:window.__AETHERION__.audio._ctx.state, levels:window.__AETHERION__.audio.getLevels().level, gl:!!window.__AETHERION__.gl, hdr:window.__AETHERION__.hdr})")
        checks["live_enter_audio_running"] = st["act"] == 0 and st["title"] == "Genesis" and st["audioState"] == "running" and st["levels"] > 0.003 and st["gl"]
        notes["live_state"] = {k: st[k] for k in ("act", "title", "audioState", "gl", "hdr")} | {"level": round(st["levels"], 4)}
        # jump to Orbit via keyboard
        pg.keyboard.press("3")
        pg.wait_for_function("window.__AETHERION__.actIndex === 2", timeout=15000)
        pg.wait_for_function("parseFloat(getComputedStyle(document.getElementById('heroTitle')).opacity) > 0.95", timeout=30000)
        pg.evaluate("window.__AETHERION__.actTime = 1.5; window.__AETHERION__.noteActivity();")
        pg.wait_for_timeout(900)
        pg.screenshot(path=os.path.join(ROOT, "verify", "shots", "live-orbit.png"))
        checks["live_orbit_after_key"] = pg.evaluate("document.getElementById('heroTitle').textContent") == "Orbit"
        same_origin = [u for u in reqs if u.startswith(ORIGIN) or u.startswith("data:") or u.startswith("blob:")]
        external = [u for u in reqs if u not in same_origin]
        checks["live_all_requests_same_origin"] = len(external) == 0 and len(reqs) > 0
        notes["live_requests"] = sorted(set(u.replace(ORIGIN, "") for u in reqs))
        checks["live_no_failed_requests"] = len(failed) == 0
        checks["live_no_console_errors"] = len([c for c in console if c["type"] == "error"]) == 0
        checks["live_no_page_errors"] = len(pageerrors) == 0
        notes["live_console"] = console[:5]
        pg.close()

        # ---- 3b. strict-CSP compatibility: a normal page context with NO CSP bypass, polled via page.evaluate only ----
        csp_console, csp_errors = [], []
        cp = browser.new_page(viewport={"width": 1280, "height": 720})
        cp.on("console", lambda m: csp_console.append({"type": m.type, "text": m.text}) if m.type == "error" else None)
        cp.on("pageerror", lambda e: csp_errors.append(str(e)))
        cp.goto(ORIGIN + "/?quality=low&adaptive=0", wait_until="load", timeout=120000)
        ready_ok = False
        for _ in range(80):
            try:
                if cp.evaluate("() => document.body.classList.contains('is-ready')"):
                    ready_ok = True; break
            except Exception:
                pass
            time.sleep(0.5)
        cp.click("#enterBtn")
        entered = False
        for _ in range(60):
            try:
                st = cp.evaluate("() => ({entered: document.body.classList.contains('is-entered'), ctx: window.__AETHERION__ && window.__AETHERION__.audio && window.__AETHERION__.audio._ctx ? window.__AETHERION__.audio._ctx.state : 'none'})")
                if st["entered"] and st["ctx"] == "running":
                    entered = True; break
            except Exception:
                pass
            time.sleep(0.5)
        cp.keyboard.press("3")
        orbit = False
        for _ in range(40):
            try:
                if cp.evaluate("() => window.__AETHERION__ && window.__AETHERION__.actIndex === 2"):
                    orbit = True; break
            except Exception:
                pass
            time.sleep(0.4)
        notes["csp_strict_probe"] = {"ready": ready_ok, "entered_audio_running": entered, "orbit_after_key": orbit, "console_errors": csp_console[:3], "page_errors": csp_errors[:3]}
        checks["csp_strict_page_boots_enters_switches"] = ready_ok and entered and orbit
        checks["csp_strict_page_console_clean"] = len(csp_console) == 0 and len(csp_errors) == 0
        browser.close()
    # ---- 4. third-party fetcher reachability (best effort)
    try:
        p = subprocess.run(["curl", "-4", "-sS", "--max-time", "35", "https://r.jina.ai/" + ORIGIN + "/"], capture_output=True, text=True)
        out = p.stdout
        checks["third_party_fetcher_sees_brand"] = p.returncode == 0 and ("ÆTHERION" in out or "THERION" in out or "Impossible Engine" in out)
        notes["third_party_fetcher_sample"] = out[:280].replace("\n", " ")
    except Exception as e:
        checks["third_party_fetcher_sees_brand"] = False
        notes["third_party_fetcher_error"] = str(e)

    passed = sum(1 for v in checks.values() if v); total = len(checks)
    report = {"generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "origin": ORIGIN,
              "elapsed_s": round(time.time() - t0, 1), "passed": passed, "total": total,
              "all_passed": passed == total, "checks": checks, "notes": notes, "files": file_rows}
    with open(os.path.join(ROOT, "verify", "live-report.json"), "w") as fh: json.dump(report, fh, indent=2)
    print(f"LIVE CHECKS: {passed}/{total} passed in {report['elapsed_s']}s")
    for k, v in checks.items():
        if not v: print("  FAIL", k)
    print("live_state:", json.dumps(notes.get("live_state")))
    print("tls:", json.dumps(notes.get("tls")))
    print("headers:", json.dumps(notes.get("headers_root")))
    print("requests:", len(notes.get("live_requests", [])), notes.get("live_requests", [])[:12])
    return 0 if passed == total else 1

if __name__ == "__main__":
    sys.exit(main())
