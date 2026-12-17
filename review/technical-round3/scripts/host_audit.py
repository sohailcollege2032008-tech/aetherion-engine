#!/usr/bin/env python3
"""Independent Round-3 host/deployment/purity audit for AETHERION. Read-only."""
import hashlib, json, os, re, ssl, socket, subprocess, sys, gzip, io
from pathlib import Path

ROOT = Path('/home/ubuntu/.t3/scratch/2026-12-16-goal-3d-s-tier-5-b8da3eac')
OUT = ROOT / 'review/technical-round3/evidence'
OUT.mkdir(parents=True, exist_ok=True)
BASE = 'https://aetherion.sohail-remote.top'
FILES = ['index.html', 'favicon.svg', 'og-cover.jpg', 'css/style.css',
         'js/acts.js', 'js/audio.js', 'js/geometry.js', 'js/gl.js', 'js/main.js', 'js/math.js', 'js/shaders.js']

def curl(args):
    p = subprocess.run(['curl', '-sS', '-D', '-', '-o', '/tmp/_body.bin'] + args, capture_output=True, timeout=60)
    raw = p.stdout
    # split header/body boundary
    idx = raw.find(b'\r\n\r\n')
    hdr = raw[:idx].decode('latin1') if idx >= 0 else raw.decode('latin1')
    body = raw[idx+4:] if idx >= 0 else b''
    return hdr, body

def parse_headers(hdr):
    lines = hdr.split('\r\n')
    first = lines[0] if lines else ''
    h = {}
    for l in lines[1:]:
        if ':' in l:
            k, v = l.split(':', 1)
            h[k.strip().lower()] = v.strip()
    return first, h

result = {'files': {}, 'issues': []}

for f in FILES:
    hdr, body = curl(['--compressed', f'{BASE}/{f}'])
    first, h = parse_headers(hdr)
    hdr_plain, raw_body = curl([f'{BASE}/{f}'])
    _, hp = parse_headers(hdr_plain)
    # note: -D - goes to stdout; -o writes body to file. Body here is not available via stdout because -o used.
    live_bytes = Path('/tmp/_body.bin').read_bytes()
    live_sha = hashlib.sha256(live_bytes).hexdigest()
    repo_sha = hashlib.sha256((ROOT / f).read_bytes()).hexdigest()
    www_sha = hashlib.sha256((Path('/var/www/aetherion') / f).read_bytes()).hexdigest()
    # raw (uncompressed-on-wire check) with --compressed curl auto-decompresses; request identity separately
    hdr_id, _ = curl(['-H', 'Accept-Encoding: identity', f'{BASE}/{f}'])
    _, hid = parse_headers(hdr_id)
    id_len = int(hid.get('content-length', '-1')) if hid.get('content-length', '').isdigit() else None
    result['files'][f] = {
        'status': first, 'sha_live': live_sha, 'sha_repo': repo_sha, 'sha_www': www_sha,
        'consistent': live_sha == repo_sha == www_sha,
        'content_type': h.get('content-type'), 'content_encoding_compressed_req': h.get('content-encoding'),
        'identity_content_length': id_len, 'identity_bytes': len(live_bytes),
        'cache_control': h.get('cache-control'), 'csp': h.get('content-security-policy'),
        'hsts': h.get('strict-transport-security'), 'nosniff': h.get('x-content-type-options'),
        'xfo': h.get('x-frame-options'), 'referrer': h.get('referrer-policy'),
        'permissions': h.get('permissions-policy'), 'server': h.get('server'),
        'gzip_ok': 'gzip' in (hid.get('content-encoding') or ''),
    }
    if not result['files'][f]['consistent']:
        result['issues'].append(f'SHA mismatch: {f}')
    if hid.get('server'):
        result['issues'].append(f"Server header on HTTPS for {f}: {hid.get('server')}")

# index.html with gzip header view
hdr_g, _ = curl(['-H', 'Accept-Encoding: gzip', '-o', '/dev/null', f'{BASE}/index.html'])
first_g, hg = parse_headers(hdr_g)
result['index_gzip_headers'] = {'first': first_g, **hg}

# HTTP redirect & OPTIONS
p = subprocess.run(['curl', '-sS', '-D', '-', '-o', '/dev/null', 'http://aetherion.sohail-remote.top/'], capture_output=True)
result['http_redirect'] = p.stdout.decode('latin1')
p = subprocess.run(['curl', '-sS', '-D', '-', '-o', '/dev/null', '-X', 'OPTIONS', f'{BASE}/'], capture_output=True)
result['options'] = p.stdout.decode('latin1')
p = subprocess.run(['curl', '-sS', '-I', f'{BASE}/'], capture_output=True)
result['head_index'] = p.stdout.decode('latin1')

# TLS certificate via openssl s_client
try:
    p = subprocess.run(['openssl', 's_client', '-servername', 'aetherion.sohail-remote.top', '-connect', 'aetherion.sohail-remote.top:443', '-showcerts'], input=b'', capture_output=True, timeout=25)
    txt = p.stdout.decode('latin1', 'replace')
    m = re.search(r'subject=(.*)', txt); issuer = re.search(r'issuer=(.*)', txt)
    result['tls'] = {
        'subject': m.group(1).strip() if m else None,
        'issuer': issuer.group(1).strip() if issuer else None,
        'verify_returncode': subprocess.run(['openssl', 's_client', '-servername', 'aetherion.sohail-remote.top', '-connect', 'aetherion.sohail-remote.top:443', '-verify_return_error'], input=b'', capture_output=True, timeout=25).returncode,
    }
    p2 = subprocess.run(['bash', '-c', "echo | openssl s_client -servername aetherion.sohail-remote.top -connect aetherion.sohail-remote.top:443 2>/dev/null | openssl x509 -noout -dates -subject -issuer"], capture_output=True, text=True, timeout=25)
    result['tls']['x509'] = p2.stdout.strip().splitlines()
except Exception as e:
    result['tls'] = {'error': str(e)}

# TLS versions
try:
    p3 = subprocess.run(['bash', '-c', "for v in tls1_2 tls1_3; do echo -n \"$v: \"; echo | openssl s_client -$v -servername aetherion.sohail-remote.top -connect aetherion.sohail-remote.top:443 2>&1 | grep -m1 -E 'Protocol|Protocol *:|New, ' | head -1; done"], capture_output=True, text=True, timeout=30)
    result['tls']['versions'] = p3.stdout.strip()
except Exception as e:
    result['tls']['versions_error'] = str(e)

# Repo manifests & dependency check
manifests = []
for pat in ['package.json', 'package-lock.json', 'yarn.lock', 'pnpm-lock.yaml', 'bun.lockb', 'node_modules', 'vendor', 'requirements.txt', 'pyproject.toml']:
    if (ROOT / pat).exists():
        manifests.append(pat)
result['dependency_manifests'] = manifests
result['top_level_tree'] = sorted([p.name for p in ROOT.iterdir()])
result['deployed_tree'] = sorted([str(p.relative_to('/var/www/aetherion')) for p in Path('/var/www/aetherion').rglob('*')])

# Purity scan
patterns = {
    'http_url': r'https?://',
    'fetch': r'\bfetch\s*\(',
    'xhr': r'XMLHttpRequest',
    'websocket': r'WebSocket',
    'eventsource': r'EventSource',
    'sendbeacon': r'sendBeacon',
    'dynamic_import_any': r'\bimport\s*\(',
    'speechSynthesis': r'speechSynthesis|SpeechSynthesisUtterance',
    'audio_element': r'new\s+Audio\s*\(',
    'font_face': r'@font-face',
    'binary_assets': r'\.(png|jpe?g|webp|gif|mp3|ogg|wav|woff2?|ttf|otf|glb|gltf|obj|fbx|hdr|exr|wasm)\b',
    'base64': r'base64',
    'three': r'THREE\.|three\.js|three\.min',
    'other_libs': r'\b(gsap|babylon|pixi|d3|matter|tone\.js|Tone\.|howler|p5\.js|react|vue|jquery|\$\(|lodash)\b',
    'eval': r'\beval\s*\(|new\s+Function\s*\(',
}
prod = ['index.html', 'css/style.css', 'favicon.svg'] + sorted(str(p.relative_to(ROOT)) for p in (ROOT / 'js').glob('*.js'))
scan = {}
for name, rx in patterns.items():
    hits = []
    for f in prod:
        for i, line in enumerate((ROOT / f).read_text().splitlines(), 1):
            if re.search(rx, line, re.I):
                # ignore the CSS/JS comment line in main.js top and xmlns URLs in SVG; record all for transparency
                hits.append((f, i, line.strip()[:160]))
    scan[name] = hits
result['purity_scan'] = {k: {'count': len(v), 'hits': v[:12]} for k, v in scan.items()}

# Factual constants from source
main = (ROOT / 'js/main.js').read_text()
geo = (ROOT / 'js/geometry.js').read_text()
audio = (ROOT / 'js/audio.js').read_text()
acts = (ROOT / 'js/acts.js').read_text()
facts = {
    'gl_programs_in_prog_obj': len(re.findall(r"^\s{6}\w+: P\(", main, re.M)),
    'shards_buildShardSeeds': re.search(r'buildShardSeeds\((\d+)', main).group(1),
    'ticks_buildTickSeeds': re.search(r'buildTickSeeds\((\d+)', main).group(1),
    'disk_buildDiskSeeds': re.search(r'buildDiskSeeds\((\d+)', main).group(1),
    'dust_buildDustSeeds': re.search(r'buildDustSeeds\((\d+)', main).group(1),
    'stars_buildStarData': re.search(r'buildStarData\((\d+)', main).group(1),
    'streaks_buildStreakSeeds': re.search(r'buildStreakSeeds\((\d+)', main).group(1),
    'points_sum': 6800 + 620 + 1900,
    'acts_count': len(re.findall(r"^\s{2}\{\n\s+id:", acts, re.M)),
    'oracle_lines_count': len(re.findall(r"\{ act: \d, text:", main)),
    'bpm': re.search(r'const BPM = (\d+)', audio).group(1),
    'js_modules': len(list((ROOT / 'js').glob('*.js'))),
    'rings_count': len(re.findall(r"\{ R: [0-9.]+, r:", main)),
}
result['source_facts'] = facts

# CSS literal font sizes below 9.5px
css = (ROOT / 'css/style.css').read_text()
small = []
for i, line in enumerate(css.splitlines(), 1):
    for m in re.finditer(r'font-size:\s*([0-9.]+)px', line):
        if float(m.group(1)) < 9.5:
            small.append((i, line.strip()))
result['css_font_sizes_below_9_5px'] = small

# secret scan
secret_rx = r'(sk-[A-Za-z0-9]{16,}|AKIA[0-9A-Z]{16}|ghp_[A-Za-z0-9]{20,}|-----BEGIN [A-Z ]*PRIVATE KEY-----|xox[baprs]-[A-Za-z0-9-]{10,}|AIza[0-9A-Za-z_-]{30,})'
sec_hits = []
for p in list((ROOT).rglob('*')):
    if '.git' in p.parts or not p.is_file() or p.stat().st_size > 2_000_000:
        continue
    if 'review/' in str(p.relative_to(ROOT)) or 'verify/audio/' in str(p.relative_to(ROOT)):
        continue
    try:
        t = p.read_text(errors='ignore')
    except Exception:
        continue
    for m in re.finditer(secret_rx, t):
        sec_hits.append((str(p.relative_to(ROOT)), m.group(0)[:12] + '...'))
result['secret_scan_hits'] = sec_hits[:20]

(OUT / 'host_audit.json').write_text(json.dumps(result, indent=2))

# concise stdout
print('FILES:')
for f, d in result['files'].items():
    print(f"  {f:18s} {d['status']:12s} sha_ok={d['consistent']} ct={d['content_type']} gzip={d['gzip_ok']} id_len={d['identity_content_length']}/{d['identity_bytes']} server={d['server']} cache={d['cache_control']}")
print('CSP:', result['files']['index.html']['csp'])
print('HSTS:', result['files']['index.html']['hsts'], '| nosniff:', result['files']['index.html']['nosniff'], '| xfo:', result['files']['index.html']['xfo'], '| ref:', result['files']['index.html']['referrer'], '| perm:', result['files']['index.html']['permissions'])
print('index gzip resp:', first_g, hg.get('content-encoding'), hg.get('vary'))
print('HTTP redirect:', result['http_redirect'].replace('\r\n', ' | '))
print('OPTIONS:', result['options'].replace('\r\n', ' | '))
print('TLS:', json.dumps(result['tls'], indent=2))
print('manifests:', manifests)
print('source facts:', facts)
print('css <9.5px:', small[:5], 'count', len(small))
print('purity scan counts:', {k: v['count'] for k, v in result['purity_scan'].items()})
for k in ('http_url', 'binary_assets', 'dynamic_import_any', 'speechSynthesis', 'font_face', 'three', 'other_libs'):
    for h in result['purity_scan'][k]['hits'][:6]:
        print('   ', k, h)
print('secret hits:', sec_hits[:5])
print('issues:', result['issues'])
