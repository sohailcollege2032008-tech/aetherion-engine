#!/usr/bin/env python3
"""Round-3 independent DSP analysis of fresh renders (no code shared with verify/audio-check.py)."""
import json, math, os, re, subprocess, sys, wave
import numpy as np

ROOT = "/home/ubuntu/.t3/scratch/2026-12-16-goal-3d-s-tier-5-b8da3eac"
R = os.path.join(ROOT, "review/audio-round3/renders")
A = os.path.join(ROOT, "review/audio-round3/analysis")
ACTS = ["genesis", "awakening", "orbit", "rift", "eternity"]
NAMES = ["I Genesis", "II Awakening", "III Orbit", "IV Rift", "V Eternity"]
BANDS = [("sub", 20, 60), ("bass", 60, 160), ("lowmid", 160, 500), ("mid", 500, 2000),
         ("highmid", 2000, 5000), ("treble", 5000, 12000), ("air", 12000, 20000)]
META = json.load(open(os.path.join(A, "render_meta.json")))
VL = META["voiceLines"]


def db(v):
    return 20.0 * math.log10(max(float(v), 1e-12))


def read_wav(name):
    with wave.open(os.path.join(R, name), "rb") as w:
        ch, sr, sw, n = w.getnchannels(), w.getframerate(), w.getsampwidth(), w.getnframes()
        raw = w.readframes(n)
    x = np.frombuffer(raw, dtype="<i2").astype(np.float64) / 32768.0
    return x.reshape(-1, ch), sr


def rms(sig):
    return math.sqrt(float(np.mean(sig * sig)) + 1e-20)


def ffmpeg_ebur(name):
    p = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", os.path.join(R, name),
                        "-filter_complex", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True)
    t = p.stderr
    tail = t[t.rfind("Summary:"):] if "Summary:" in t else t
    mi = re.search(r"I:\s+(-?[\d.]+)\s+LUFS", tail)
    mp = re.search(r"Peak:\s+(-?[\d.]+)\s+dBFS", tail)
    mlra = re.search(r"LRA:\s+(-?[\d.]+)\s+LU", tail)
    return {"lufs": float(mi.group(1)) if mi else None, "true_peak": float(mp.group(1)) if mp else None,
            "lra": float(mlra.group(1)) if mlra else None}


def psd(mono, sr, nfft=8192):
    if len(mono) < nfft:
        nfft = 1 << int(math.floor(math.log2(max(256, len(mono)))))
    hop = nfft // 2
    win = np.hanning(nfft)
    n = 1 + max(0, (len(mono) - nfft) // hop)
    if n <= 0:
        seg = np.zeros(nfft); seg[:len(mono)] = mono
        fr = seg[None, :]
    else:
        idx = np.arange(n)[:, None] * hop + np.arange(nfft)[None, :]
        fr = mono[idx]
    P = np.mean(np.abs(np.fft.rfft(fr * win[None, :], axis=1)) ** 2, axis=0)
    f = np.fft.rfftfreq(nfft, 1.0 / sr)
    return f, P


def a_weight(f):
    f2 = f * f
    ra = (12194.0 ** 2 * f2 ** 2) / ((f2 + 20.6 ** 2) * np.sqrt((f2 + 107.7 ** 2) * (f2 + 737.9 ** 2)) * (f2 + 12194.0 ** 2))
    return ra * ra * 1.2589


def spectral(mono, sr):
    f, P = psd(mono, sr)
    tot = float(P[(f >= 20) & (f <= 20000)].sum()) + 1e-20
    bands = {nm: round(100.0 * float(P[(f >= lo) & (f < hi)].sum()) / tot, 2) for nm, lo, hi in BANDS}
    m = (f >= 20) & (f <= 16000)
    cent = float((f[m] * P[m]).sum() / (P[m].sum() + 1e-20))
    m20 = (f >= 20) & (f <= 20000)
    cent20 = float((f[m20] * P[m20]).sum() / (P[m20].sum() + 1e-20))
    aw = a_weight(f)
    awt = float((P[(f >= 20) & (f <= 20000)] * aw[(f >= 20) & (f <= 20000)]).sum()) + 1e-20
    ta = (f >= 5000) & (f < 20000)
    return {
        "centroid": round(cent, 1), "centroid_20k": round(cent20, 1), "bands": bands,
        "bass_sub_pct": round(100.0 * float(P[(f >= 20) & (f < 160)].sum()) / tot, 2),
        "raw_treble_air_pct": round(100.0 * float(P[ta].sum()) / tot, 2),
        "a_treble_air_pct": round(100.0 * float((P[ta] * aw[ta]).sum()) / awt, 2),
        "above_2k_pct": round(100.0 * float(P[f >= 2000].sum()) / tot, 2),
    }


def band_sig(mono, sr, lo, hi):
    n = len(mono)
    X = np.fft.rfft(mono)
    f = np.fft.rfftfreq(n, 1.0 / sr)
    X[(f < lo) | (f >= hi)] = 0.0
    return np.fft.irfft(X, n=n)


def band_rms(mono, sr, lo, hi):
    return db(rms(band_sig(mono, sr, lo, hi)))


def onset_rate(mono, sr):
    nfft, hop = 1024, 512
    if len(mono) < nfft * 4:
        return 0.0
    n = 1 + (len(mono) - nfft) // hop
    idx = np.arange(n)[:, None] * hop + np.arange(nfft)[None, :]
    S = np.abs(np.fft.rfft(mono[idx] * np.hanning(nfft)[None, :], axis=1))
    L = np.log1p(30.0 * S[:, 2:])
    flux = np.maximum(0.0, np.diff(L, axis=0)).sum(axis=1)
    thr = np.median(flux) + 0.65 * np.std(flux)
    peaks = [i for i in range(1, len(flux) - 1) if flux[i] >= thr and flux[i] >= flux[i - 1] and flux[i] > flux[i + 1]]
    gap = max(1, int(0.045 * sr / hop))
    merged = []
    for p in peaks:
        if not merged or p - merged[-1] >= gap:
            merged.append(p)
    return round(len(merged) / (len(mono) / sr), 2)


def track_stats(name):
    x, sr = read_wav(name)
    mono = x.mean(axis=1)
    pk = float(np.abs(x).max())
    clipped = int(np.sum(np.abs(x) >= 0.9995))
    eb = ffmpeg_ebur(name)
    sp = spectral(mono, sr)
    corr = float(np.corrcoef(x[:, 0], x[:, 1])[0, 1]) if x.shape[1] > 1 else 1.0
    return {"file": name, "dur": round(len(x) / sr, 3), "sr": sr, "peak_dbfs": round(db(pk), 2),
            "clipped": clipped, "rms_dbfs": round(db(rms(x)), 2), "crest": round(db(pk) - db(rms(x)), 2),
            "stereo_corr": round(corr, 3), "onset_rate": onset_rate(mono, sr), **eb, **sp}


def frame_rms(mono, win_s, hop_s, sr):
    w = int(win_s * sr); h = int(hop_s * sr)
    n = 1 + max(0, (len(mono) - w) // h)
    idx = np.arange(n)[:, None] * h + np.arange(w)[None, :]
    return np.sqrt(np.mean(mono[idx] ** 2, axis=1) + 1e-20), (np.arange(n) * h + w / 2) / sr


def env(sig, sr, win_s=0.02, hop_s=0.01):
    w = int(win_s * sr); h = int(hop_s * sr)
    n = 1 + (len(sig) - w) // h
    idx = np.arange(n)[:, None] * h + np.arange(w)[None, :]
    return np.sqrt(np.mean(sig[idx] ** 2, axis=1) + 1e-20)


def corr(a, b):
    if np.std(a) == 0 or np.std(b) == 0:
        return 0.0
    return float(np.corrcoef(a, b)[0, 1])


def main():
    out = {}
    # ---- full mixes
    out["mix"] = [track_stats(f"mix_{n}_14.wav") for n in ACTS]
    # ---- music-only beds
    beds = []
    for i, n in enumerate(ACTS):
        st = track_stats(f"bed_{n}_14.wav")
        x, sr = read_wav(f"bed_{n}_14.wav")
        mono = x.mean(axis=1)
        st["bass_rms_60_160"] = round(band_rms(mono, sr, 60, 160), 2)
        st["treble_rms_5k_12k"] = round(band_rms(mono, sr, 5000, 12000), 2)
        st["bass_minus_treble_db"] = round(st["bass_rms_60_160"] - st["treble_rms_5k_12k"], 2)
        beds.append(st)
    out["bed"] = beds
    # ---- high-band ownership (>2k energy unique to Oracle in full mix vs music-only)
    own = []
    for i, n in enumerate(ACTS):
        fx, sr = read_wav(f"mix_{n}_14.wav"); bx, _ = read_wav(f"bed_{n}_14.wav"); dx, _ = read_wav(f"duck_{n}_14.wav")
        m = min(len(fx), len(bx), len(dx))
        fm, bm, dm = fx[:m].mean(axis=1), bx[:m].mean(axis=1), dx[:m].mean(axis=1)
        def hi_energy(s):
            y = band_sig(s, sr, 2000, 20000)
            return float(np.sum(y * y))
        ef, eb = hi_energy(fm), hi_energy(bm)
        # in-mix excess: full - duck-only (the bed at its ducked level, same timeline)
        yf = band_sig(fm, sr, 2000, 20000); yd = band_sig(dm, sr, 2000, 20000)
        # excess energy vs ducked bed during voice window
        s0, s1 = int((VL[i]["start"] + 0.1) * sr), int((VL[i]["start"] + VL[i]["duration"] - 0.05) * sr)
        ew = float(np.sum((yf[s0:s1]) ** 2)); ed = float(np.sum((yd[s0:s1]) ** 2))
        own.append({"excess_share_of_full_high_energy_pct": round(100.0 * max(0.0, ef - eb) / max(ef, 1e-12), 2),
                    "excess_vs_ducked_in_speech_pct": round(100.0 * max(0.0, ew - ed) / max(ew, 1e-12), 2),
                    "full_high_db": round(10 * math.log10(max(ef, 1e-12)), 2), "bed_high_db": round(10 * math.log10(max(eb, 1e-12)), 2)})
    out["high_ownership"] = own
    # ---- dry voice
    dry = []
    for i, n in enumerate(ACTS):
        x, sr = read_wav(f"voicedry_{n}.wav")
        mono = x.mean(axis=1)
        D = VL[i]["duration"]; i0 = int(0.35 * sr); i1 = min(len(mono), int((0.35 + D + 0.1) * sr))
        seg = mono[i0:i1]
        f, P = psd(seg, sr, 4096)
        tot = float(P[(f >= 20) & (f <= 20000)].sum()) + 1e-20
        m = (f >= 20) & (f <= 16000)
        cent = float((f[m] * P[m]).sum() / (P[m].sum() + 1e-20))
        # F0 via autocorrelation on voiced frames
        w = int(0.06 * sr); hop = int(0.02 * sr)
        f0s = []
        for s in range(0, len(seg) - w, hop):
            fr = seg[s:s + w]; fr = fr - fr.mean()
            if rms(fr) < 0.03: continue
            k = max(1, int(sr / 700)); fr2 = np.convolve(fr, np.ones(k) / k, mode="same")
            ac = np.correlate(fr2, fr2, mode="full")[w - 1:]; ac /= ac[0] + 1e-20
            lag0, lag1 = int(sr / 135), int(sr / 60)
            reg = ac[lag0:lag1]; j = int(np.argmax(reg))
            if reg[j] > 0.3: f0s.append(sr / (lag0 + j))
        # harmonic-to-total ratio estimate: energy within +-1.5% of harmonics of median f0 (1..30) vs total (voiced timbre proxy)
        f0m = float(np.median(f0s)) if f0s else 90.0
        harm = np.zeros_like(P, dtype=bool)
        for h in range(1, 31):
            fc = f0m * h
            harm |= (np.abs(f - fc) <= max(20.0, 0.018 * fc))
        # activity
        fr, tt = frame_rms(mono, 0.04, 0.02, sr)
        act_mask = (tt >= 0.35) & (tt <= 0.35 + D + 0.1) & (fr > 10 ** (-44 / 20))
        first = float(tt[act_mask][0] - 0.02) if act_mask.any() else None
        last = float(tt[act_mask][-1] + 0.02) if act_mask.any() else None
        dry.append({"dur": round(D, 3), "centroid": round(cent, 1),
                    "above_2k_pct": round(100.0 * float(P[f >= 2000].sum()) / tot, 2),
                    "above_2_5k_pct": round(100.0 * float(P[f >= 2500].sum()) / tot, 2),
                    "above_4_5k_pct": round(100.0 * float(P[f >= 4500].sum()) / tot, 2),
                    "harmonic_share_pct": round(100.0 * float(P[harm].sum()) / tot, 2),
                    "f0_median": round(f0m, 1), "f0_p10_p90": [round(float(np.percentile(f0s, 10)), 1), round(float(np.percentile(f0s, 90)), 1)] if f0s else None,
                    "active_first_s": round(first, 3) if first else None, "active_last_s": round(last, 3) if last else None,
                    "active_dur_s": round(last - first, 2) if first else None,
                    "dry_power_above_2_5k_share_pct": round(100.0 * float(P[f >= 2500].sum()) / tot, 2)})
    out["voice_dry"] = dry
    # ---- wet voice stems
    wet = []
    for i, n in enumerate(ACTS):
        st = track_stats(f"voicewet_{n}.wav")
        x, sr = read_wav(f"voicewet_{n}.wav"); mono = x.mean(axis=1)
        D = VL[i]["duration"]; a0 = int((0.35 + 0.1) * sr); a1 = int((0.35 + D - 0.05) * sr)
        st["speech_rms_dbfs"] = round(db(rms(mono[a0:a1])), 2)
        st["speech_peak_dbfs"] = round(db(float(np.abs(mono[a0:a1]).max())), 2)
        wet.append(st)
    out["voice_wet"] = wet
    # ---- duck + margins
    duck = []
    for i, n in enumerate(ACTS):
        bx, sr = read_wav(f"bed_{n}_14.wav"); dx, _ = read_wav(f"duck_{n}_14.wav"); wx, _ = read_wav(f"voicewet_{n}.wav")
        fx, _ = read_wav(f"mix_{n}_14.wav"); dryx, _ = read_wav(f"voicedry_{n}.wav")
        D = VL[i]["duration"]; vs = VL[i]["start"]
        a0 = int((vs + 0.15) * sr); a1 = int((vs + D - 0.15) * sr)
        bm = bx.mean(axis=1); dm = dx.mean(axis=1); fm = fx.mean(axis=1)
        bed_full = bm[a0:a1]; bed_duck = dm[a0:a1]
        duck_db = db(rms(bed_full)) - db(rms(bed_duck))
        # 50 ms-frame duck ratio median inside speech (output-level)
        fr_b, t_b = frame_rms(bm, 0.05, 0.025, sr); fr_d, _ = frame_rms(dm, 0.05, 0.025, sr)
        mm = (t_b >= vs + 0.2) & (t_b <= vs + D - 0.1)
        ratio_frames = 20 * np.log10((fr_b[mm] + 1e-12) / (fr_d[mm] + 1e-12))
        # wet stem vs ducked bed (standalone render; verify's method)
        w0 = int((0.35 + 0.15) * sr); w1 = w0 + (a1 - a0)
        wm = wx.mean(axis=1)[w0:w1]
        n = min(len(wm), len(bed_duck)); wm = wm[:n]; bd = bed_duck[:n]
        def rel(a, b): return db(rms(a)) - db(rms(b))
        def relband(a, b, lo, hi): return db(rms(band_sig(a, sr, lo, hi)[:len(a)])) - db(rms(band_sig(b, sr, lo, hi)[:len(b)]))
        win = int(0.3 * sr); hop = int(0.15 * sr)
        snrs_wet = [rel(wm[s:s + win], bd[s:s + win]) for s in range(0, n - win, hop)]
        # in-mix: diff = full - duckOnly (same timeline, includes glue-compressor interaction)
        diff = (fm - dm)[a0:a1]
        bd2 = bed_duck
        snrs_diff = [rel(diff[s:s + win], bd2[s:s + win]) for s in range(0, len(diff) - win, hop)]
        # envelope correlation of mid-band diff vs aligned dry stem
        df = band_sig(fm - dm, sr, 250, 4500)[a0:a1]
        d0 = int((0.35 + 0.15) * sr); d1 = d0 + (a1 - a0)
        ds = band_sig(dryx.mean(axis=1), sr, 250, 4500)[d0:d1]
        ed, es = env(df, sr), env(ds, sr)
        L = min(len(ed), len(es)); ed, es = ed[:L], es[:L]
        r0 = corr(ed, es)
        best = (-2, 0)
        for lag in range(-15, 16):
            a = ed[max(0, lag):L + min(0, lag)]; b = es[max(0, -lag):L - max(0, lag)]
            if len(a) > 30:
                c = corr(a, b)
                if c > best[0]: best = (c, lag)
        # pre-voice residual full - bed (silence before voice, no duck yet)
        p0, p1 = int(0.3 * sr), int(2.1 * sr)
        pre_res = db(rms((fm - bm)[p0:p1]))
        duck.append({
            "duck_bus_target_pct": 45 if i == 4 else 48,
            "duck_output_db": round(duck_db, 2),
            "duck_frame_median_db": round(float(np.median(ratio_frames)), 2),
            "duck_frame_p10_p90_db": [round(float(np.percentile(ratio_frames, 10)), 2), round(float(np.percentile(ratio_frames, 90)), 2)],
            "wet_vs_ducked_broadband_db": round(rel(wm, bd), 2),
            "wet_vs_ducked_250_4500_db": round(relband(wm, bd, 250, 4500), 2),
            "wet_vs_ducked_1k_4500_db": round(relband(wm, bd, 1000, 4500), 2),
            "wet_snr300_median_db": round(float(np.median(snrs_wet)), 2),
            "wet_snr300_p10_db": round(float(np.percentile(snrs_wet, 10)), 2),
            "wet_snr300_min_db": round(float(np.min(snrs_wet)), 2),
            "inmix_diff_vs_ducked_broadband_db": round(rel(diff, bd2), 2),
            "inmix_diff_vs_ducked_250_4500_db": round(relband(diff, bd2, 250, 4500), 2),
            "inmix_diff_vs_ducked_1k_4500_db": round(relband(diff, bd2, 1000, 4500), 2),
            "inmix_snr300_median_db": round(float(np.median(snrs_diff)), 2),
            "inmix_snr300_p10_db": round(float(np.percentile(snrs_diff, 10)), 2),
            "env_corr_r0": round(r0, 3), "env_corr_best": round(best[0], 3), "env_corr_best_lag_ms": best[1] * 10,
            "pre_voice_residual_dbfs": round(pre_res, 2),
        })
    out["duck"] = duck
    # ---- long-form 25 s
    longf = []
    for i, n in enumerate(ACTS):
        x, sr = read_wav(f"long_{n}_25.wav"); mono = x.mean(axis=1)
        bars = []
        for b in range(10):
            seg = mono[int(b * 2.5 * sr):int((b + 1) * 2.5 * sr)]
            bars.append(round(db(rms(seg)), 2))
        segs = []
        for k in range(5):
            seg = mono[int(k * 5 * sr):int((k + 1) * 5 * sr)]
            sp = spectral(seg, sr)
            segs.append({"t": f"{k*5}-{(k+1)*5}s", "rms": round(db(rms(seg)), 2), "centroid": sp["centroid"],
                         "a_treb_air": sp["a_treble_air_pct"], "onset_rate": onset_rate(seg, sr)})
        first4 = sum(bars[:4]) / 4.0; last4 = sum(bars[6:10]) / 4.0
        st = {"bars_rms": bars, "segments": segs, "first4_vs_last4_db": round(last4 - first4, 2),
              "max_adjacent_bar_jump_db": round(max(abs(bars[k + 1] - bars[k]) for k in range(9)), 2),
              "long_lufs": ffmpeg_ebur(f"long_{n}_25.wav")["lufs"]}
        longf.append(st)
    out["long"] = longf
    # ---- sfx
    sfx = []
    for suf in [f"sfx_surge_{n}.wav" for n in ACTS] + [f"sfx_transition_{k}to{(k+1)%5}.wav" for k in range(5)] + ["sfx_hover.wav", "sfx_click.wav"]:
        if not os.path.exists(os.path.join(R, suf)):
            continue
        x, sr = read_wav(suf); mono = x.mean(axis=1)
        pk = float(np.abs(x).max()); sp = spectral(mono, sr)
        # time of peak and effective duration above -45 dBFS
        fr, tt = frame_rms(mono, 0.01, 0.005, sr)
        act = tt[fr > 10 ** (-45 / 20)]
        sfx.append({"file": suf, "dur": round(len(x) / sr, 2), "peak_dbfs": round(db(pk), 2), "rms_dbfs": round(db(rms(x)), 2),
                    "centroid": sp["centroid"], "clipped": int(np.sum(np.abs(x) >= 0.9995)),
                    "active_s": round(float(act[-1] - act[0]), 2) if len(act) else 0.0,
                    "active_first_s": round(float(act[0]), 2) if len(act) else None})
    out["sfx"] = sfx
    json.dump(out, open(os.path.join(A, "analysis.json"), "w"), indent=1)

    # ---- print compact tables
    print("== MIX 14s ==")
    print("act        LUFS  TP    smpPk clip  RMS   onset  cent  sub/bass/lowmid/mid/highmid/treb/air")
    for nm, s in zip(NAMES, out["mix"]):
        b = s["bands"]
        print(f"{nm:11s} {s['lufs']:6.1f} {s['true_peak']:5.1f} {s['peak_dbfs']:5.1f} {s['clipped']:3d} {s['rms_dbfs']:6.1f} {s['onset_rate']:5.1f} {s['centroid']:6.0f} " + "/".join(f"{b[k]:.1f}" for k, _, _ in BANDS))
    print("== BED (music-only) 14s ==")
    print("act        LUFS  TP   cent20  A_TA% raw_TA% >2k%  bass+sub% bass-treb(dB)  onset  bands")
    for nm, s in zip(NAMES, out["bed"]):
        b = s["bands"]
        print(f"{nm:11s} {s['lufs']:6.1f} {s['true_peak']:5.1f} {s['centroid_20k']:6.0f} {s['a_treble_air_pct']:5.1f} {s['raw_treble_air_pct']:6.1f} {s['above_2k_pct']:5.1f} {s['bass_sub_pct']:7.1f} {s['bass_minus_treble_db']:8.1f} {s['onset_rate']:6.1f}  " + "/".join(f"{b[k]:.1f}" for k, _, _ in BANDS))
    print("== HIGH-BAND OWNERSHIP ==")
    for nm, s in zip(NAMES, out["high_ownership"]):
        print(nm, s)
    print("== VOICE DRY ==")
    for nm, s in zip(NAMES, out["voice_dry"]):
        print(nm, s)
    print("== VOICE WET ==")
    for nm, s in zip(NAMES, out["voice_wet"]):
        print(nm, {k: s[k] for k in ["dur", "lufs", "true_peak", "peak_dbfs", "rms_dbfs", "speech_rms_dbfs", "centroid", "clipped"]})
    print("== DUCK ==")
    for nm, s in zip(NAMES, out["duck"]):
        print(nm, s)
    print("== LONG 25s ==")
    for nm, s in zip(NAMES, out["long"]):
        print(nm, "LUFS", s["long_lufs"], "bars", s["bars_rms"], "first4->last4", s["first4_vs_last4_db"])
        for sg in s["segments"]:
            print("    ", sg)
    print("== SFX ==")
    for s in out["sfx"]:
        print(s)


if __name__ == "__main__":
    main()
