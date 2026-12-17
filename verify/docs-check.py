#!/usr/bin/env python3
"""Docs & claims consistency check for ÆTHERION.

Verifies that README numbers match the source constants and the latest verification reports,
that the microtype floor claim is true in CSS, and that known stale/incorrect phrasings are gone.
Read-only; exits 0 only when every check passes.
"""
import json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
readme = open(os.path.join(ROOT, "README.md"), encoding="utf-8").read()
css = open(os.path.join(ROOT, "css", "style.css"), encoding="utf-8").read()
main_js = open(os.path.join(ROOT, "js", "main.js"), encoding="utf-8").read()
acts_js = open(os.path.join(ROOT, "js", "acts.js"), encoding="utf-8").read()
audio_js = open(os.path.join(ROOT, "js", "audio.js"), encoding="utf-8").read()
index = open(os.path.join(ROOT, "index.html"), encoding="utf-8").read()

checks = {}
def ck(name, ok, detail=""):
    checks[name] = bool(ok)
    print(("PASS " if ok else "FAIL ") + name + (f"  [{detail}]" if detail else ""))

# ---------- source-derived facts ----------
progs = re.findall(r":\s*P\([A-Z0-9_]+,\s*[A-Z0-9_]+,\s*'[A-Za-z0-9_]+'\)", main_js)
ring_styles = 4 if "ring: [0, 1, 2, 3].map" in main_js else 0
n_progs = len(progs) + ring_styles
def seed(name):
    m = re.search(rf"build{name}\((\d+),\s*0x", main_js)
    return int(m.group(1)) if m else None
shards, ticks, disk, dust, stars, streaks = seed("ShardSeeds"), seed("TickSeeds"), seed("DiskSeeds"), seed("DustSeeds"), seed("StarData"), seed("StreakSeeds")
points = disk + dust + stars
n_acts = len(re.findall(r"\bkicker:\s*'ACT ", acts_js))
voice_targets = [float(x) for x in re.findall(r"target:\s*([0-9.]+),", audio_js[audio_js.index("const VOICE_SPECS"):audio_js.index("const isPauseTok")])]
n_voices = len(voice_targets)
bpm = int(re.search(r"const BPM = (\d+);", audio_js).group(1))
modules = sorted(f for f in os.listdir(os.path.join(ROOT, "js")) if f.endswith(".js"))
deps_absent = not any(os.path.exists(os.path.join(ROOT, f)) for f in ("package.json", "node_modules", "package-lock.json"))
ck("source_counts", n_progs == 16 and shards == 150 and ticks == 108 and disk == 6800 and dust == 620 and stars == 1900 and streaks == 300 and points == 9320 and n_acts == 5 and n_voices == 5 and bpm == 96,
   f"progs={n_progs} shards={shards} ticks={ticks} disk={disk} dust={dust} stars={stars} streaks={streaks} points={points} acts={n_acts} voices={n_voices} bpm={bpm}")
ck("zero_dependency_manifests_absent", deps_absent and len(modules) == 7 and len(re.findall(r"<script[^>]+src=\"js/", index)) == 1, f"modules={modules}")

# ---------- CSS microtype floor ----------
sizes = [float(x) for x in re.findall(r"font-size:\s*([0-9]+(?:\.[0-9]+)?)px", css)]
small = [s for s in sizes if s < 9.5 - 1e-9]
ck("css_no_literal_font_below_9_5px", len(small) == 0, f"{len(small)} below 9.5px; min={min(sizes) if sizes else None}px")
ck("css_reveal_pill_44px", ".ui-reveal" in css and re.search(r"\.ui-reveal\s*\{[^}]*min-height:\s*44px", css, re.S) is not None)
_i = css.find("@media (max-height: 620px) and (min-width: 761px)")
_j = css.find("@media (max-height: 500px)", _i)
_lblock = css[_i:_j] if _i >= 0 and _j > _i else ""
ck("css_landscape_targets_44px", bool(_lblock) and ".brand { min-height: 44px; }" in _lblock and ".ctl { min-height: 44px;" in _lblock and ".chapter { min-height: 44px;" in _lblock)

# ---------- verification reports ----------
def report(name):
    path = os.path.join(ROOT, "verify", name)
    return json.load(open(path)) if os.path.exists(path) else {}
fn = report("functional-report.json"); au = report("audio/report.json"); lv = report("live-report.json")
pab = report("perf-ab.json"); pvis = report("perf-visual-report.json")
ck("functional_report_all_passed", fn.get("all_passed") is True and fn.get("passed") == fn.get("total"), f"{fn.get('passed')}/{fn.get('total')}")
ck("audio_report_all_passed", au.get("all_passed") is True and au.get("checks"), f"{sum(1 for v in au.get('checks', {}).values() if v)}/{len(au.get('checks', {}))}")
ck("live_report_all_passed", lv.get("all_passed") is True, f"{lv.get('passed')}/{lv.get('total')}")
ck("functional_count_in_readme", f"{fn.get('passed')}/{fn.get('total')}" in readme, f"{fn.get('passed')}/{fn.get('total')}")
a_pass = sum(1 for v in au.get("checks", {}).values() if v); a_tot = len(au.get("checks", {}))
ck("audio_count_in_readme", f"{a_pass}/{a_tot}" in readme, f"{a_pass}/{a_tot}")
ck("live_count_in_readme", f"{lv.get('passed')}/{lv.get('total')}" in readme, f"{lv.get('passed')}/{lv.get('total')}")
ck("audio_report_has_music_only_and_duck_measurements", bool(au.get("music_only")) and bool(au.get("duck_margin")) and bool(au.get("voice_timbre_dry")) and bool(au.get("sfx")) and bool(au.get("long_form")))
ck("live_report_has_csp", "Content-Security-Policy" in json.dumps(lv.get("files", {})) or "content-security-policy" in json.dumps(lv).lower())
ck("perf_ab_report_all_modes_ge_2_5x", bool(pab.get("modes")) and all((e.get("speedup") or 0) >= 2.5 for e in pab["modes"].values()),
   str({k: e.get("speedup") for k, e in pab.get("modes", {}).items()}))
ck("perf_visual_guard_all_passed", pvis.get("all_pass") is True, f"failures={pvis.get('failures')}")
ck("readme_perf_speedups_present", bool(pab.get("modes")) and all(f"{e.get('speedup'):.2f}×" in readme for e in pab["modes"].values()))

# ---------- README claims ----------
must = [
    "https://aetherion.sohail-remote.top/",
    "No Three.js", "vocalise", "no speech-engine claim",
    f"{n_progs} ", "150", "6,800", "620", "1,900", "300", "9,320", "96 BPM",
    "Content-Security-Policy", "frame-ancestors", "/var/www/aetherion", "rsync",
]
for token in must:
    ck("readme_mentions:" + token[:34], token in readme)
# dynamic count tokens
for label, val in [("GL programs", n_progs), ("shards", shards), ("ticks", ticks), ("disk", disk), ("dust", dust), ("stars", stars), ("streaks", streaks), ("points", points)]:
    ck(f"readme_number:{label}={val}", str(val) in readme or f"{val:,}" in readme)
# oracle target range
lo, hi = min(voice_targets), max(voice_targets)
ck("readme_oracle_target_range_3_65_5_05", f"{lo:.2f}–{hi:.2f}" in readme or f"{lo:.2f}-{hi:.2f}" in readme, f"{lo:.2f}–{hi:.2f}")
ck("readme_music_only_tonal_section", "Music-only" in readme or "music-only" in readme)
ck("readme_honest_fps_statement", "~3–5 fps" in readme and "not 60 fps" in readme and "0.3–1.5 fps" not in readme)
ck("readme_deployment_steps", "systemctl reload caddy" in readme and "caddy:caddy" in readme)

stale = [
    "all sound and speech is computed",
    "4.3–5.1 s each",
    "idle UI dim after 12 s",
    "script-src 'self' blocked Playwright",
    "no information text below 8.5px",
    "three parallel formant bandpass filters",
]
for token in stale:
    ck("readme_no_stale:" + token[:30], token not in readme)
ck("audio_code_no_speech_scheduler_wording", "formant speech synthesizer" not in audio_js and "speech scheduler" not in audio_js)
ck("index_no_overclaim_word_for_word", "word for word" not in index.lower() or "not " in index.lower())

passed = sum(1 for v in checks.values() if v); total = len(checks)
print(f"\nDOCS CHECKS: {passed}/{total} passed")
sys.exit(0 if passed == total else 1)
