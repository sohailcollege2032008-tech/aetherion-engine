#!/usr/bin/env python3
"""Independent Round-3 audio spot-check.

Strategy (fast + independent):
 1. Re-render Act III/Orbit stems ourselves from the CURRENT js/audio.js via verify/audio-offline.html +
    window.verify.renderBase64 (full 14 s, no-voice 14 s, duckOnly 14 s, voice wet 5.95 s, voice dry 5.75 s,
    plus two SFX). Compare SHA-256 with verify/audio/*.wav to test determinism / whether the author's
    suite outputs correspond to the current code (audio.js was edited at 10:39:49 while that suite ran).
 2. Independently analyse with numpy/ffmpeg:
      - music-only tonal stats for all 5 acts (verify/audio/act*_novoice.wav)
      - dry Oracle >2.5 kHz share for all 5 acts (verify/audio/voice_act*_dry.wav)
      - duck depth + voice margins for all 5 acts (novoice + duckonly + voice wet)
      - voice-in-mix correlation (act2_orbit.wav vs act2_orbit_novoice.wav vs dry)
      - 25 s long-form bar RMS (verify/audio/act*_long25.wav)
      - SFX stats (verify/audio/sfx_*.wav)
    plus full analysis of our own re-rendered Act III stems.
Writes only under review/technical-round3/audio.
"""
import base64, functools, hashlib, http.server, json, math, os, subprocess, sys, threading, time, wave
from pathlib import Path
import numpy as np
from playwright.sync_api import sync_playwright

ROOT = Path('/home/ubuntu/.t3/scratch/2026-12-16-goal-3d-s-tier-5-b8da3eac')
OUT = ROOT / 'review/technical-round3/audio'
VA = ROOT / 'verify/audio'
OUT.mkdir(parents=True, exist_ok=True)
BANDS = [('sub_20_60',20,60),('bass_60_160',60,160),('lowmid_160_500',160,500),('mid_500_2000',500,2000),('highmid_2k_5k',2000,5000),('treble_5k_12k',5000,12000),('air_12k_20k',12000,20000)]
VOICE_DUR = {0:4.30, 1:3.65, 2:4.15, 3:4.70, 4:5.05}
ACT_FILES = ['act0_genesis', 'act1_awakening', 'act2_orbit', 'act3_rift', 'act4_eternity']

class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass

def start_server():
    handler = functools.partial(Quiet, directory=str(ROOT))
    httpd = http.server.ThreadingHTTPServer(('127.0.0.1', 0), handler)
    port = httpd.server_address[1]
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd, port

def read_wav(path):
    with wave.open(str(path), 'rb') as w:
        ch, sr, sw, n = w.getnchannels(), w.getframerate(), w.getsampwidth(), w.getnframes()
        raw = w.readframes(n)
    x = np.frombuffer(raw, dtype='<i2').astype(np.float64) / 32768.0
    return x.reshape(-1, ch), sr

def db(v): return 20.0 * math.log10(max(float(v), 1e-12))

def lufs(path):
    p = subprocess.run(['ffmpeg','-hide_banner','-nostats','-i',str(path),'-filter_complex','ebur128=peak=true','-f','null','-'], capture_output=True, text=True)
    tail = p.stderr[p.stderr.rfind('Summary:'):] if 'Summary:' in p.stderr else p.stderr
    import re
    i_m = re.findall(r'I:\s*(-?\d+(?:\.\d+)?)\s*LUFS', tail); p_m = re.findall(r'Peak:\s*(-?\d+(?:\.\d+)?)\s*dBFS', tail)
    return (float(i_m[-1]) if i_m else None, float(p_m[-1]) if p_m else None)

def a_weight_power(f):
    f2 = f*f
    ra = (12194.0**2 * f2*f2) / ((f2 + 20.6**2) * np.sqrt((f2 + 107.7**2) * (f2 + 737.9**2)) * (f2 + 12194.0**2))
    return ra*ra*1.2589

def avg_psd(mono, sr, nfft):
    hop = nfft // 2; win = np.hanning(nfft); n = 1 + max(0, (len(mono) - nfft)//hop)
    idx = np.arange(n)[:, None]*hop + np.arange(nfft)[None, :]
    P = np.mean(np.abs(np.fft.rfft(mono[idx]*win[None, :], axis=1))**2, axis=0)
    return P, np.fft.rfftfreq(nfft, 1.0/sr)

def band_rms(mono, sr, lo, hi):
    X = np.fft.rfft(mono); f = np.fft.rfftfreq(len(mono), 1.0/sr); X[(f < lo) | (f >= hi)] = 0
    y = np.fft.irfft(X, n=len(mono)); return db(math.sqrt(float(np.mean(y*y)) + 1e-20))

def track_basic(path):
    x, sr = read_wav(path); mono = x.mean(axis=1)
    L, TP = lufs(path)
    return {'dur': round(len(mono)/sr, 3), 'peak_dbfs': round(db(np.abs(x).max()), 2), 'rms_dbfs': round(db(np.sqrt(np.mean(x*x))), 2),
            'clipped': int(np.sum(np.abs(x) >= 0.9995)), 'lufs': L, 'true_peak': TP}

def music_tonal(path):
    x, sr = read_wav(path); mono = x.mean(axis=1)
    P, f = avg_psd(mono, sr, 8192)
    band = (f >= 20) & (f <= 20000); tot = float(P[band].sum()) + 1e-20
    aw = a_weight_power(f); awt = float((P[band]*aw[band]).sum()) + 1e-20
    ta = (f >= 5000) & (f < 20000); bs = (f >= 20) & (f < 160)
    br = band_rms(mono, sr, 60, 160); tr = band_rms(mono, sr, 5000, 12000)
    return {'centroid_hz': round(float((f[band]*P[band]).sum()/tot), 1),
            'bands_pct': {n: round(100.0*float(P[(f>=lo)&(f<hi)].sum())/tot, 2) for n,lo,hi in BANDS},
            'bass_sub_pct': round(100.0*float(P[bs].sum())/tot, 2),
            'treble_air_raw_pct': round(100.0*float(P[ta].sum())/tot, 2),
            'treble_air_a_weighted_pct': round(100.0*float((P[ta]*aw[ta]).sum())/awt, 2),
            'bass_rms_dbfs': round(br, 2), 'treble_rms_dbfs': round(tr, 2), 'bass_minus_treble_db': round(br-tr, 2)}

def voice_dry_timbre(path, dur):
    x, sr = read_wav(path); mono = x.mean(axis=1)
    seg = mono[int(0.35*sr): int((0.35+dur+0.15)*sr)]
    P, f = avg_psd(seg, sr, 4096)
    tot = float(P[(f >= 20) & (f <= 20000)].sum()) + 1e-20
    m = (f >= 20) & (f <= 16000)
    return {'centroid_hz': round(float((f[m]*P[m]).sum()/(P[m].sum()+1e-20)), 1),
            'above_2k_pct': round(100.0*float(P[f >= 2000].sum())/tot, 2),
            'above_2_5k_pct': round(100.0*float(P[f >= 2500].sum())/tot, 2),
            'above_4_5k_pct': round(100.0*float(P[f >= 4500].sum())/tot, 2)}

def duck_and_margin(novoice, duckonly, voicewet, dur, voice_start=2.4):
    nov, sr = read_wav(novoice); duck, _ = read_wav(duckonly); wet, _ = read_wav(voicewet)
    a0 = int((voice_start+0.15)*sr); a1 = int((voice_start+dur-0.15)*sr)
    w0 = int((0.35+0.15)*sr); w1 = w0 + (a1-a0)
    bf = nov[a0:a1].mean(axis=1); bd = duck[a0:a1].mean(axis=1); wm = wet[w0:w1].mean(axis=1)
    m = min(len(bf), len(bd), len(wm)); bf, bd, wm = bf[:m], bd[:m], wm[:m]
    rms = lambda s: math.sqrt(float(np.mean(s*s)) + 1e-20)
    def bp(sig, lo, hi):
        X = np.fft.rfft(sig); f = np.fft.rfftfreq(len(sig), 1.0/sr); X[(f < lo) | (f > hi)] = 0
        return np.fft.irfft(X, n=len(sig))
    win = int(0.3*sr); hop = win//2
    snrs = [db(rms(wm[s:s+win])) - db(rms(bd[s:s+win])) for s in range(0, m-win, hop)]
    return {'duck_depth_db': round(db(rms(bf)) - db(rms(bd)), 2),
            'voice_vs_ducked_broadband_db': round(db(rms(wm)) - db(rms(bd)), 2),
            'voice_vs_ducked_250_4500_db': round(db(rms(bp(wm,250,4500))) - db(rms(bp(bd,250,4500))), 2),
            'voice_vs_ducked_1k_4500_db': round(db(rms(bp(wm,1000,4500))) - db(rms(bp(bd,1000,4500))), 2),
            'snr_300ms_p10_db': round(float(np.percentile(snrs, 10)), 2) if snrs else None,
            'snr_300ms_median_db': round(float(np.median(snrs)), 2) if snrs else None}

def voice_in_mix(full, nov, dry, dur, voice_start=2.4):
    F, sr = read_wav(full); N, _ = read_wav(nov); D, _ = read_wav(dry)
    n = min(len(F), len(N)); diff = (F[:n] - N[:n]).mean(axis=1)
    win = int(0.04*sr); hop = int(0.02*sr)
    def frame_rms(sig):
        nn = 1 + (len(sig)-win)//hop
        idx = np.arange(nn)[:, None]*hop + np.arange(win)[None, :]
        return np.sqrt(np.mean(sig[idx]**2, axis=1) + 1e-20), (np.arange(nn)*hop + win/2)/sr
    r, t = frame_rms(diff)
    pre = (t > 0.15) & (t < 2.15); during = (t >= voice_start+0.05) & (t <= voice_start+dur-0.05)
    rms = lambda s: math.sqrt(float(np.mean(s*s)) + 1e-20)
    out = {'diff_pre_dbfs': round(db(rms(r[pre])), 2), 'diff_during_dbfs': round(db(rms(r[during])), 2)}
    def bp(sig, lo, hi):
        X = np.fft.rfft(sig); f = np.fft.rfftfreq(len(sig), 1.0/sr); X[(f < lo) | (f > hi)] = 0
        return np.fft.irfft(X, n=len(sig))
    i0, i1 = int((voice_start+0.05)*sr), min(n, int((voice_start+dur+0.05)*sr))
    j0 = int((0.35+0.05)*sr); j1 = j0 + (i1-i0)
    dm = bp((F[:n].mean(axis=1) - N[:n].mean(axis=1))[i0:i1], 250, 4500)
    sm = bp(D.mean(axis=1)[j0:j1], 250, 4500)
    w2 = int(0.02*sr); h2 = int(0.01*sr)
    def env(sig):
        nn = 1 + (len(sig)-w2)//h2
        idx = np.arange(nn)[:, None]*h2 + np.arange(w2)[None, :]
        return np.sqrt(np.mean(sig[idx]**2, axis=1) + 1e-20)
    ed, es = env(dm), env(sm); L = min(len(ed), len(es)); ed, es = ed[:L], es[:L]
    corr = float(np.corrcoef(ed, es)[0, 1]); best = (-2, 0)
    for lag in range(-8, 9):
        a = ed[max(0, lag): L + min(0, lag)]; b = es[max(0, -lag): L - max(0, lag)]
        if len(a) > 20 and np.std(a) > 0 and np.std(b) > 0:
            c = float(np.corrcoef(a, b)[0, 1])
            if c > best[0]: best = (c, lag)
    out['envelope_corr'] = round(corr, 3); out['best_lag_ms'] = best[1]*10
    return out

def high_band_ownership(full, nov):
    F, sr = read_wav(full); N, _ = read_wav(nov); n = min(len(F), len(N))
    def he(sig):
        m = sig.mean(axis=1); X = np.fft.rfft(m); f = np.fft.rfftfreq(len(m), 1.0/sr); X[f < 2000] = 0
        y = np.fft.irfft(X, n=len(m)); return float(np.sum(y*y))
    ef = he(F[:n]); en = he(N[:n]); ex = max(0.0, ef-en)
    return {'full_high_energy': round(ef, 2), 'music_only_high_energy': round(en, 2), 'oracle_excess_share_pct': round(100.0*ex/max(ef, 1e-12), 2)}

def bar_rms(path, bar_s=2.5, max_bars=11):
    x, sr = read_wav(path); mono = x.mean(axis=1); out = []
    for b in range(max_bars):
        i0 = int(b*bar_s*sr); i1 = int((b+1)*bar_s*sr)
        if i1 > len(mono): break
        seg = mono[i0:i1]; out.append(round(db(math.sqrt(float(np.mean(seg*seg))+1e-20)), 2))
    return out

def sfx_stats(path):
    x, sr = read_wav(path); mono = x.mean(axis=1)
    P, f = avg_psd(mono, sr, 4096); tot = float(P[(f>=20)&(f<=20000)].sum())+1e-20
    m = (f>=20)&(f<=16000)
    return {'dur': round(len(mono)/sr, 2), 'peak_dbfs': round(db(np.abs(x).max()), 2), 'rms_dbfs': round(db(np.sqrt(np.mean(x*x))), 2),
            'centroid_hz': round(float((f[m]*P[m]).sum()/(P[m].sum()+1e-20)), 0), 'clipped': int(np.sum(np.abs(x) >= 0.9995))}

def main():
    httpd, port = start_server(); base = f'http://127.0.0.1:{port}'
    renders = [
        ('rerender_act2_full14', {'act': 2, 'seconds': 14, 'includeVoice': True}, VA / 'act2_orbit.wav'),
        ('rerender_act2_novoice14', {'act': 2, 'seconds': 14, 'includeVoice': False}, VA / 'act2_orbit_novoice.wav'),
        ('rerender_act2_duckonly14', {'act': 2, 'seconds': 14, 'duckOnly': True}, VA / 'act2_orbit_duckonly.wav'),
        ('rerender_act2_voicewet', {'act': 2, 'seconds': 5.95, 'voiceOnly': True}, VA / 'voice_act2_orbit.wav'),
        ('rerender_act2_voicedry', {'act': 2, 'seconds': 5.75, 'voiceOnly': True, 'voiceDry': True}, VA / 'voice_act2_orbit_dry.wav'),
        ('rerender_act4_voicedry', {'act': 4, 'seconds': 6.65, 'voiceOnly': True, 'voiceDry': True}, VA / 'voice_act4_eternity_dry.wav'),
    ]
    sfx_renders = [('rerender_sfx_surge_act2', {'kind': 'surge', 'act': 2, 'seconds': 2.8}, VA / 'sfx_surge_act2.wav'),
                   ('rerender_sfx_hover', {'kind': 'hover', 'seconds': 1.0}, VA / 'sfx_hover.wav')]
    console = []; pageerrors = []; det = {}
    t0 = time.time()
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True, args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--disable-dev-shm-usage','--autoplay-policy=no-user-gesture-required'])
        pg = browser.new_page(viewport={'width': 900, 'height': 600})
        pg.set_default_timeout(600000)
        pg.on('console', lambda m: console.append({'type': m.type, 'text': m.text[:300]}) if m.type == 'error' else None)
        pg.on('pageerror', lambda e: pageerrors.append(str(e)))
        pg.goto(base + '/verify/audio-offline.html', wait_until='load', timeout=60000)
        pg.wait_for_function('window.verify && window.verify.ready === true', timeout=30000)
        meta = pg.evaluate('() => ({voiceLines: window.verify.voiceLines})')
        for name, opts, ref in renders:
            ts = time.time()
            raw = base64.b64decode(pg.evaluate('(o) => window.verify.renderBase64(o)', opts))
            path = OUT / f'{name}.wav'; path.write_bytes(raw)
            if ref is not None and ref.exists():
                a = hashlib.sha256(raw).hexdigest(); b = hashlib.sha256(ref.read_bytes()).hexdigest()
                det[name] = {'ref': str(ref.relative_to(ROOT)), 'same_sha256': a == b, 'mine_sha': a[:16], 'ref_sha': b[:16]}
            print(f"rendered {name} {len(raw)} bytes in {time.time()-ts:.1f}s", flush=True)
        for name, opts, ref in sfx_renders:
            ts = time.time()
            raw = base64.b64decode(pg.evaluate('(o) => window.verify.renderSfxBase64(o)', opts))
            path = OUT / f'{name}.wav'; path.write_bytes(raw)
            if ref is not None and ref.exists():
                a = hashlib.sha256(raw).hexdigest(); b = hashlib.sha256(ref.read_bytes()).hexdigest()
                det[name] = {'ref': str(ref.relative_to(ROOT)), 'same_sha256': a == b, 'mine_sha': a[:16], 'ref_sha': b[:16]}
            print(f"rendered {name} {len(raw)} bytes in {time.time()-ts:.1f}s", flush=True)
        browser.close()
    httpd.shutdown()
    res = {'elapsed_render_s': round(time.time()-t0, 1), 'voiceLines': meta['voiceLines'], 'console_errors': console, 'page_errors': pageerrors,
           'determinism_vs_existing': det, 'ours': {}, 'existing_analysis': {}, 'checks': {}}
    # --- our own renders (Act III) analysis ---
    o = res['ours']
    o['act2_full14'] = track_basic(OUT / 'rerender_act2_full14.wav')
    o['act2_novoice14'] = track_basic(OUT / 'rerender_act2_novoice14.wav'); o['act2_novoice14']['tonal'] = music_tonal(OUT / 'rerender_act2_novoice14.wav')
    o['act2_duckonly14'] = track_basic(OUT / 'rerender_act2_duckonly14.wav')
    o['act2_voicewet'] = track_basic(OUT / 'rerender_act2_voicewet.wav')
    o['act2_voicedry'] = track_basic(OUT / 'rerender_act2_voicedry.wav'); o['act2_voicedry']['dry_timbre'] = voice_dry_timbre(OUT / 'rerender_act2_voicedry.wav', VOICE_DUR[2])
    o['act2_duck_margin'] = duck_and_margin(OUT/'rerender_act2_novoice14.wav', OUT/'rerender_act2_duckonly14.wav', OUT/'rerender_act2_voicewet.wav', VOICE_DUR[2])
    o['act2_voice_in_mix'] = voice_in_mix(OUT/'rerender_act2_full14.wav', OUT/'rerender_act2_novoice14.wav', OUT/'rerender_act2_voicedry.wav', VOICE_DUR[2])
    o['act2_high_band_ownership'] = high_band_ownership(OUT/'rerender_act2_full14.wav', OUT/'rerender_act2_novoice14.wav')
    o['act4_dry_timbre'] = voice_dry_timbre(OUT / 'rerender_act4_voicedry.wav', VOICE_DUR[4])
    o['sfx_surge_act2'] = sfx_stats(OUT / 'rerender_sfx_surge_act2.wav'); o['sfx_hover'] = sfx_stats(OUT / 'rerender_sfx_hover.wav')
    # --- analysis of existing suite WAVs (for acts 0,1,2,3,4 + long form + SFX), independent numpy implementation ---
    ex = res['existing_analysis']
    for i, fn in enumerate(ACT_FILES):
        e = {}
        if (VA / f'{fn}_novoice.wav').exists():
            e['music_only'] = music_tonal(VA / f'{fn}_novoice.wav')
            e['novoice_basic'] = track_basic(VA / f'{fn}_novoice.wav')
        if (VA / f'voice_{fn}_dry.wav').exists():
            e['dry_timbre'] = voice_dry_timbre(VA / f'voice_{fn}_dry.wav', VOICE_DUR[i])
        if (VA / f'{fn}_duckonly.wav').exists() and (VA / f'voice_{fn}.wav').exists():
            e['voice_stem_basic'] = track_basic(VA / f'voice_{fn}.wav')
            e['duck_margin'] = duck_and_margin(VA / f'{fn}_novoice.wav', VA / f'{fn}_duckonly.wav', VA / f'voice_{fn}.wav', VOICE_DUR[i])
        if (VA / f'{fn}.wav').exists():
            e['full_basic'] = track_basic(VA / f'{fn}.wav')
            e['high_band_ownership'] = high_band_ownership(VA / f'{fn}.wav', VA / f'{fn}_novoice.wav')
        if (VA / f'{fn}_long25.wav').exists():
            bars = bar_rms(VA / f'{fn}_long25.wav'); e['long25_bar_rms'] = bars; e['long25_delta_last4_minus_first4_db'] = round(float(np.mean(bars[-4:]) - np.mean(bars[:4])), 2)
        ex[str(i)] = e
    ex['voice_in_mix_act2_existing'] = voice_in_mix(VA/'act2_orbit.wav', VA/'act2_orbit_novoice.wav', VA/'voice_act2_orbit_dry.wav', VOICE_DUR[2])
    ex['sfx'] = {p.name: sfx_stats(p) for p in sorted(VA.glob('sfx_*.wav'))}
    # --- checks ---
    c = res['checks']
    c['no_console_errors'] = len(console) == 0 and len(pageerrors) == 0
    c['act2_dry_above_2_5k_le_20'] = o['act2_voicedry']['dry_timbre']['above_2_5k_pct'] <= 20.0
    c['all_dry_above_2_5k_le_20'] = all(ex[str(i)]['dry_timbre']['above_2_5k_pct'] <= 20.0 for i in range(5))
    c['duck_depth_3_to_7db_act2_ours'] = 3.0 <= o['act2_duck_margin']['duck_depth_db'] <= 7.0
    c['all_duck_depth_3_to_7db'] = all(3.0 <= ex[str(i)]['duck_margin']['duck_depth_db'] <= 7.0 for i in range(5))
    c['all_voice_margin_250_4500_ge_7db'] = all(ex[str(i)]['duck_margin']['voice_vs_ducked_250_4500_db'] >= 7.0 for i in range(5))
    c['music_only_centroids_all_match_readme_range_904_1522'] = all(890 <= ex[str(i)]['music_only']['centroid_hz'] <= 1530 for i in range(5))
    c['music_only_bass_sub_all_le_30'] = all(ex[str(i)]['music_only']['bass_sub_pct'] <= 30.0 for i in range(5))
    c['act2_voice_in_mix_corr_ge_0_9_ours'] = o['act2_voice_in_mix']['envelope_corr'] >= 0.9
    c['long25_act4_dynamic_arc_range_ge_1_5db'] = (max(ex['4']['long25_bar_rms']) - min(ex['4']['long25_bar_rms'])) >= 1.5
    c['sfx_all_unclipped'] = all(v['clipped'] == 0 for v in ex['sfx'].values())
    c['rerenders_deterministic_vs_existing'] = all(v['same_sha256'] for v in det.values()) and len(det) >= 6
    res['all_checks_passed'] = all(bool(v) for v in c.values())
    (OUT / 'spotcheck.json').write_text(json.dumps(res, indent=2))
    print('=== SUMMARY ===')
    print(json.dumps({'elapsed_render_s': res['elapsed_render_s'], 'determinism_vs_existing': det, 'checks': c, 'all_checks_passed': res['all_checks_passed'], 'console_errors': console, 'page_errors': pageerrors}, indent=2))
    print('OURS act2_full14:', o['act2_full14']); print('OURS act2_novoice14:', o['act2_novoice14']); print('OURS act2_voicedry:', o['act2_voicedry'])
    print('OURS act2_duck_margin:', o['act2_duck_margin']); print('OURS act2_voice_in_mix:', o['act2_voice_in_mix']); print('OURS act2 high ownership:', o['act2_high_band_ownership'])
    print('OURS act4 dry timbre:', o['act4_dry_timbre']); print('OURS sfx:', o['sfx_surge_act2'], o['sfx_hover'])
    for i in range(5):
        e = ex[str(i)]
        print(f"ACT {i}: music centroid {e['music_only']['centroid_hz']} Hz, bass+sub {e['music_only']['bass_sub_pct']}%, treble+air A {e['music_only']['treble_air_a_weighted_pct']}%, raw {e['music_only']['treble_air_raw_pct']}%, gap {e['music_only']['bass_minus_treble_db']} dB | dry >2.5k {e['dry_timbre']['above_2_5k_pct']}% centroid {e['dry_timbre']['centroid_hz']} | duck {e['duck_margin']['duck_depth_db']} dB, margin broad {e['duck_margin']['voice_vs_ducked_broadband_db']}, 250-4500 {e['duck_margin']['voice_vs_ducked_250_4500_db']}, 1k-4500 {e['duck_margin']['voice_vs_ducked_1k_4500_db']}, p10 {e['duck_margin']['snr_300ms_p10_db']} | long25 delta {e['long25_delta_last4_minus_first4_db']} dB bars {e['long25_bar_rms']} | ownership {e['high_band_ownership']['oracle_excess_share_pct']}%")
    print('EXISTING act2 voice_in_mix:', ex['voice_in_mix_act2_existing'])
    for k, v in ex['sfx'].items(): print('EXISTING', k, v)

if __name__ == '__main__':
    main()
