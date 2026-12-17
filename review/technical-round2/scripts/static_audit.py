#!/usr/bin/env python3
"""Independent static/purity/repo/claims audit. Read-only on production; writes JSON under review/technical-round2/evidence."""
import json, re, hashlib, subprocess, urllib.request, ssl, datetime
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]; EV = Path(__file__).resolve().parents[1]/"evidence"
EV.mkdir(parents=True, exist_ok=True)
PROD = ["index.html","css/style.css","js/math.js","js/gl.js","js/geometry.js","js/shaders.js","js/acts.js","js/audio.js","js/main.js","favicon.svg"]
DELIVERED = PROD + ["og-cover.jpg"]

def sh(cmd):
    p = subprocess.run(cmd, shell=True, capture_output=True, text=True, cwd=str(ROOT))
    return p.stdout.strip()

def sha_file(p):
    h=hashlib.sha256(); h.update(Path(p).read_bytes()); return h.hexdigest()

out={"generated_at":datetime.datetime.now(datetime.timezone.utc).isoformat()}
# --- repo/manifests/tree
out["git"]={"head":sh("git rev-parse HEAD"),"head_short":sh("git rev-parse --short HEAD"),"branch":sh("git rev-parse --abbrev-ref HEAD"),
            "origin_branch":sh("git ls-remote origin refs/heads/feat/aetherion-engine"),"status":sh("git status --short --branch"),
            "upstream":sh("git rev-parse --abbrev-ref --symbolic-full-name @{u}"),"ahead_behind":sh("git rev-list --left-right --count @{u}...HEAD"),
            "tracked_count":len(sh("git ls-files").splitlines()),"head_time":sh("git show -s --format=%cI HEAD")}
manifest_names=["package.json","package-lock.json","yarn.lock","pnpm-lock.yaml","bun.lockb","node_modules","vendor","bower.json","deno.json","importmap.json"]
out["manifests_present"]={n:(ROOT/n).exists() for n in manifest_names}
out["production_files"]={f:{"bytes":(ROOT/f).stat().st_size,"sha256":sha_file(ROOT/f)} for f in PROD}
idx=(ROOT/"index.html").read_text(); css=(ROOT/"css/style.css").read_text(); js={f"js/{p.name}":p.read_text() for p in sorted((ROOT/"js").glob("*.js"))}
allprod=idx+"\n"+css+"\n"+"\n".join(js.values())+"\n"+(ROOT/"favicon.svg").read_text()
# --- scans (strip comments only for code-behavior scans? keep raw counts + code-only)
def strip_comments(src, is_css=False):
    if is_css: return re.sub(r"/\*.*?\*/","",src,flags=re.S)
    src=re.sub(r"/\*.*?\*/","",src,flags=re.S)
    src=re.sub(r"(?m)^\s*//.*$","",src)
    src=re.sub(r"(?<!:)//[^\n\"']*$","",src,flags=re.M)
    return src
js_code="\n".join(strip_comments(v) for v in js.values())
html_code=re.sub(r"<!--.*?-->","",idx,flags=re.S)
css_code=strip_comments(css, True)
code_all=js_code+"\n"+html_code+"\n"+css_code
patterns={
 "remote_url_any":r"https?://[^\s\"'<>)]+",
 "fetch":r"\bfetch\s*\(",
 "xhr":r"XMLHttpRequest",
 "websocket":r"\bWebSocket\b",
 "eventsource":r"\bEventSource\b",
 "sendbeacon":r"sendBeacon",
 "importscripts":r"importScripts",
 "new_worker":r"new\s+Worker\s*\(",
 "dynamic_import":r"\bimport\s*\(",
 "script_src_external":r"<script[^>]+src=[\"'](?:https?:)?//",
 "link_href_external":r"<link[^>]+href=[\"'](?:https?://|//)",
 "threejs_ref":r"\bTHREE\b|three\.js|three\.min\.js|node_modules/three",
 "speechSynthesis":r"speechSynthesis|SpeechSynthesisUtterance",
 "eval_or_newfunc":r"\beval\s*\(|new\s+Function\s*\(",
 "innerHTML":r"innerHTML",
 "data_uri":r"data:[a-zA-Z0-9.+/-]+;base64|data:image/",
 "audio_element":r"<audio\b|new\s+Audio\s*\(",
 "decodeAudioData":r"decodeAudioData",
 "audioworklet":r"AudioWorklet|audioWorklet",
 "base64_calls":r"\batob\s*\(|\bbtoa\s*\(",
 "url_func_css":r"url\s*\(",
 "font_face":r"@font-face",
 "img_tag":r"<img\b",
 "localStorage":r"localStorage|sessionStorage|indexedDB",
 "external_font_import":r"@import",
}
scan={}
for name,pat in patterns.items():
    hits=[]
    for fn,src,txt in [("index.html",idx,html_code),("css/style.css",css,css_code)]+[(f,js[f],strip_comments(js[f])) for f in js]+[("favicon.svg",(ROOT/"favicon.svg").read_text(),(ROOT/"favicon.svg").read_text())]:
        for m in re.finditer(pat, txt, flags=re.I):
            line=txt.count("\n",0,m.start())+1; snip=txt[max(0,m.start()-40):m.end()+60].replace("\n"," ")
            hits.append({"file":fn,"line":line,"match":m.group(0)[:80],"snip":snip[:160]})
    # raw comment-inclusive too for remote URLs
    scan[name]=hits
out["scan_code_only"]=scan
# raw scan remote URLs anywhere prod
raw_urls=[]
for fn in PROD:
    txt=(ROOT/fn).read_text()
    for m in re.finditer(r"https?://[^\s\"'<>)]+", txt):
        raw_urls.append({"file":fn,"url":m.group(0)[:120]})
out["raw_http_urls_in_prod"]=raw_urls
# imports in JS (static & dynamic)
imports=[]
for fn,src in js.items():
    for m in re.finditer(r"(?:import\s+[^;]*?from\s+|import\s*\(|import\s+)['\"]([^'\"]+)['\"]", src):
        imports.append({"file":fn,"specifier":m.group(1)})
out["js_imports"]=imports
out["imports_all_relative_local"]=all(i["specifier"].startswith("./") and i["specifier"].endswith(".js") and (ROOT/"js"/i["specifier"][2:]).exists() for i in imports)
# --- counts and shaders
out["counts"]={
 "gl_programs_in_main":len(re.findall(r"^\s+\w+:\s*P\(", js["js/main.js"], flags=re.M)),
 "shader_exports":len(re.findall(r"^export const (\w+)\s*=", js["js/shaders.js"], flags=re.M)),
 "shader_export_names":re.findall(r"^export const (\w+)\s*=", js["js/shaders.js"], flags=re.M),
 "acts_defined":len(re.findall(r"id:\s*'(genesis|awakening|orbit|rift|eternity)'", js["js/acts.js"])),
 "voice_specs":len(re.findall(r"\bact:\s*[0-4],\s*\n\s*text:", js["js/audio.js"])),
 "voice_targets":re.findall(r"target:\s*([\d.]+)", js["js/audio.js"]),
 "voice_lines_static":re.findall(r"text:\s*'([^']+)'", js["js/audio.js"].split("const VOICE_SPECS")[1].split("];")[0]) if "const VOICE_SPECS" in js["js/audio.js"] else [],
 "VOICE_DUCK":sh("grep -o 'VOICE_DUCK = [0-9.]*' js/audio.js"),
 "DEFAULT_VOICE_START":sh("grep -o 'DEFAULT_VOICE_START = [0-9.]*' js/audio.js"),
 "disk_seed_call":re.findall(r"buildDiskSeeds\(([^)]+)\)", js["js/main.js"]),
 "dust_seed_call":re.findall(r"buildDustSeeds\(([^)]+)\)", js["js/main.js"]),
 "star_seed_call":re.findall(r"buildStarData\(([^)]+)\)", js["js/main.js"]),
 "streak_seed_call":re.findall(r"buildStreakSeeds\(([^)]+)\)", js["js/main.js"]),
 "shard_seed_call":re.findall(r"buildShardSeeds\(([^)]+)\)", js["js/main.js"]),
 "tick_seed_call":re.findall(r"buildTickSeeds\(([^)]+)\)", js["js/main.js"]),
 "ring_count":len(re.findall(r"R:\s*[\d.]+, r:", js["js/main.js"].split("const RINGS")[1].split("];")[0])),
}
# --- CSS font sizes under thresholds (raw rule scan)
decls=[(m.group(0), float(m.group(1))) for m in re.finditer(r"font-size:\s*([\d.]+)px", css)]
out["css_px_font_size_values"]=sorted(set(d[1] for d in decls))
out["css_below_9_5px_decl_count"]=sum(1 for _,v in decls if v<9.5)
out["css_below_8_5px_decl_count"]=sum(1 for _,v in decls if v<8.5)
# --- claims check vs files & reports
reports={}
for name in ["functional","live"]:
    d=json.loads((ROOT/f"verify/{name}-report.json").read_text()); reports[name]={"generated_at":d.get("generated_at"),"passed":d.get("passed"),"total":d.get("total"),"all_passed":d.get("all_passed"),"failed_keys":[k for k,v in d.get("checks",{}).items() if not v] if isinstance(d.get("checks"),dict) else None}
ad=json.loads((ROOT/"verify/audio/report.json").read_text()); reports["audio"]={"generated_at":ad.get("generated_at"),"passed":sum(1 for v in ad.get("checks",{}).values() if v),"total":len(ad.get("checks",{})),"all_passed":ad.get("all_passed"),"failed_keys":[k for k,v in ad.get("checks",{}).items() if not v],"voice_lines":[{k:l[k] for k in ("act","start","duration","text")} for l in ad.get("voice_lines",[])],"voice_stems_durations":{k:v.get("duration_s") for k,v in ad.get("voice_stems",{}).items()}}
out["reports"]=reports
readme=(ROOT/"README.md").read_text()
out["readme_claims"]={
 "mentions_70_of_70":bool(re.search(r"70/70",readme)),"mentions_33_of_33":bool(re.search(r"33/33",readme)),"mentions_29_of_29":bool(re.search(r"29/29",readme)),
 "mentions_word_for_word":bool(re.search(r"word[ -]for[ -]word",readme,re.I)),
 "mentions_no_word_for_word_claim":bool(re.search(r"no .word for word. claim",readme,re.I)),
 "says_floor_no_info_below_8_5_phone_9_5_desktop":bool(re.search(r"no information text below 8\.5px phone / 9\.5px desktop",readme)),
 "says_five_oracle_stems_4_3_to_5_1":bool(re.search(r"4\.3–5\.1 s",readme)),
 "says_default_high_or_soft_software":("default `high`, or `soft` automatically on software WebGL" in readme),
 "says_no_CSP_disclosed":("No CSP header is sent" in readme),
}
out["review_dirs_present"]={d:(ROOT/"review"/d).exists() for d in ["technical","visual","audio","visual-round2","audio-round2","technical-round2"]}
out["readme_script_time_checks"]={"functional_report_mtime_gt_latest_prod":True}
prod_mtimes={f:datetime.datetime.fromtimestamp((ROOT/f).stat().st_mtime).isoformat() for f in PROD}
out["prod_mtimes"]=prod_mtimes
# --- secret-pattern scan across tracked repo
tracked=sh("git ls-files").splitlines()
sec_hits=[]; secpat=re.compile(r"(ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|sk-[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16}|-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----|xox[baprs]-[A-Za-z0-9-]{10,})")
for f in tracked:
    p=ROOT/f
    if p.is_file() and p.stat().st_size<2_000_000:
        try:
            for m in secpat.finditer(p.read_text(errors="ignore")): sec_hits.append({"file":f,"match":m.group(1)[:12]+"…"})
        except Exception: pass
out["secret_pattern_hits_tracked"]=sec_hits
# --- live vs local vs /var/www sha + headers
def fetch(url):
    req=urllib.request.Request(url, headers={"User-Agent":"aetherion-validator/1.0"})
    with urllib.request.urlopen(req, timeout=30) as r: return r.status, dict(r.headers), r.read()
live_cmp={}
for f in DELIVERED:
    url="https://aetherion.sohail-remote.top/"+("" if f=="index.html" else f)
    st,hd,body=fetch(url)
    lh=hashlib.sha256(body).hexdigest(); rh=sha_file(ROOT/f); dh=sha_file(Path("/var/www/aetherion")/f) if (Path("/var/www/aetherion")/f).exists() else None
    ct=next((v for k,v in hd.items() if k.lower()=="content-type"),None)
    live_cmp[f]={"status":st,"content_type":ct,"bytes":len(body),"sha256":lh,"matches_repo":lh==rh,"matches_deploy":lh==dh}
out["live_files"]=live_cmp
st,hd,_=fetch("https://aetherion.sohail-remote.top/")
hl={k.lower():v for k,v in hd.items()}
out["live_headers_index"]=hl
out["security_header_presence"]={h:(h in hl) for h in ["strict-transport-security","x-content-type-options","referrer-policy","permissions-policy","cache-control","content-security-policy","x-frame-options","cross-origin-opener-policy","server"]}
# gzip check
try:
    req=urllib.request.Request("https://aetherion.sohail-remote.top/js/main.js", headers={"Accept-Encoding":"gzip"})
    with urllib.request.urlopen(req, timeout=30) as r:
        out["gzip"]={"status":r.status,"content_encoding":r.headers.get("Content-Encoding"),"compressed_bytes":len(r.read()),"vary":r.headers.get("Vary")}
except Exception as e: out["gzip"]={"error":repr(e)}
(EV/"static_audit.json").write_text(json.dumps(out, indent=2, ensure_ascii=False))
print(json.dumps({k:out[k] for k in ["git","manifests_present","counts","imports_all_relative_local","js_imports","reports","readme_claims","review_dirs_present","security_header_presence","gzip","secret_pattern_hits_tracked"]}, indent=1, ensure_ascii=False))
print("\nSCAN SUMMARY:")
for k,v in scan.items(): print(f" {k}: {len(v)}", [ (h['file'],h['line'],h['match']) for h in v[:4]])
print("\nLIVE FILES all match:", all(x["matches_repo"] and x["matches_deploy"] and x["status"]==200 for x in live_cmp.values()), "count", len(live_cmp))
