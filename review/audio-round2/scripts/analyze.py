#!/usr/bin/env python3
"""Round-2 independent DSP analysis for ÆTHERION audio audit (pure numpy + ffmpeg)."""
from __future__ import annotations
import json, math, os, re, subprocess, sys, wave
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
R2 = os.path.dirname(HERE)
ROOT = os.path.dirname(os.path.dirname(R2))
RENDERS = os.path.join(R2, "renders")
STEMS = os.path.join(R2, "stems")
OUT = os.path.join(R2, "analysis")
os.makedirs(OUT, exist_ok=True)

BANDS = [("sub", 20, 60), ("bass", 60, 160), ("lowmid", 160, 500), ("mid", 500, 2000),
         ("highmid", 2000, 5000), ("treble", 5000, 12000), ("air", 12000, 20000)]
PC_NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
NOTE_PC = {"C": 0, "C#": 1, "Db": 1, "D": 2, "D#": 3, "Eb": 3, "E": 4, "F": 5, "F#": 6, "Gb": 6, "G": 7, "G#": 8, "Ab": 8, "A": 9, "A#": 10, "Bb": 10, "B": 11}
ACT_NAMES = ["GENESIS", "AWAKENING", "ORBIT", "RIFT", "ETERNITY"]


def read_wav(path):
    with wave.open(path, "rb") as w:
        ch, sr, sw, n = w.getnchannels(), w.getframerate(), w.getsampwidth(), w.getnframes()
        raw = w.readframes(n)
    x = np.frombuffer(raw, dtype="<i2").astype(np.float64) / 32768.0
    return x.reshape(-1, ch), sr, ch, sw, n


def db(v):
    return 20.0 * math.log10(max(float(v), 1e-12))


def rms(v):
    return float(np.sqrt(np.mean(np.asarray(v, dtype=np.float64) ** 2) + 1e-24))


def ffmpeg_loudness(path):
    p = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-filter_complex", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True)
    err = p.stderr
    tail = err[err.rfind("Summary:"):] if "Summary:" in err else err
    i_m = re.findall(r"I:\s*(-?\d+(?:\.\d+)?)\s*LUFS", tail)
    p_m = re.findall(r"Peak:\s*(-?\d+(?:\.\d+)?)\s*dBFS", tail)
    lra_m = re.findall(r"LRA:\s*(-?\d+(?:\.\d+)?)\s*LU", tail)
    return {"lufs": float(i_m[-1]) if i_m else None, "true_peak": float(p_m[-1]) if p_m else None, "lra": float(lra_m[-1]) if lra_m else None}


def welch_psd(mono, sr, nfft=8192, hop=None):
    hop = hop or nfft // 2
    if len(mono) < nfft:
        nfft = 1 << int(math.floor(math.log2(max(256, len(mono)))))
        hop = nfft // 2
    win = np.hanning(nfft)
    n = 1 + max(0, (len(mono) - nfft) // hop)
    idx = np.arange(n)[:, None] * hop + np.arange(nfft)[None, :]
    fr = mono[idx] * win[None, :]
    spec = np.fft.rfft(fr, axis=1)
    psd = np.mean(np.abs(spec) ** 2, axis=0)
    freqs = np.fft.rfftfreq(nfft, 1.0 / sr)
    return freqs, psd


def band_shares(freqs, psd):
    tot = float(psd[(freqs >= 20) & (freqs <= 20000)].sum()) + 1e-24
    out = {}
    for name, lo, hi in BANDS:
        m = (freqs >= lo) & (freqs < hi)
        out[name] = 100.0 * float(psd[m].sum()) / tot
    return out


def centroid(freqs, psd, lo=20, hi=16000):
    m = (freqs >= lo) & (freqs <= hi)
    return float((freqs[m] * psd[m]).sum() / (psd[m].sum() + 1e-24))


def rolloff(freqs, psd, frac=0.85, lo=20, hi=16000):
    m = (freqs >= lo) & (freqs <= hi)
    f, p = freqs[m], psd[m]
    c = np.cumsum(p)
    i = int(np.searchsorted(c, frac * c[-1]))
    return float(f[min(i, len(f) - 1)])


def frame_rms(mono, sr, win_s=0.04, hop_s=0.02):
    win, hop = max(8, int(sr * win_s)), max(4, int(sr * hop_s))
    if len(mono) < win:
        return np.array([rms(mono)]), np.array([len(mono) / sr / 2])
    n = 1 + (len(mono) - win) // hop
    idx = np.arange(n)[:, None] * hop + np.arange(win)[None, :]
    fr = mono[idx]
    r = np.sqrt(np.mean(fr ** 2, axis=1) + 1e-24)
    t = (np.arange(n) * hop + win / 2) / sr
    return r, t


def bandpass_fft(x, sr, lo, hi):
    n = len(x)
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(n, 1.0 / sr)
    X[(f < lo) | (f > hi)] = 0
    return np.fft.irfft(X, n=n)


def a_weight_db(f):
    f = np.maximum(np.asarray(f, dtype=np.float64), 1.0)
    f2 = f * f
    ra = (12194.0 ** 2 * f2 * f2) / ((f2 + 20.6 ** 2) * np.sqrt((f2 + 107.7 ** 2) * (f2 + 737.9 ** 2)) * (f2 + 12194.0 ** 2))
    return 20 * np.log10(ra + 1e-30) + 2.0


def band_shares_a(freqs, psd):
    aw = 10 ** (a_weight_db(freqs) / 10.0)
    p = psd * aw
    tot = float(p[(freqs >= 20) & (freqs <= 20000)].sum()) + 1e-24
    return {name: round(100.0 * float(p[(freqs >= lo) & (freqs < hi)].sum()) / tot, 2) for name, lo, hi in BANDS}


def chroma_from_psd(freqs, psd, lo=90, hi=2000):
    """Fractional-semitone chroma: each bin's power split with a triangular kernel over +-0.5 semitone."""
    ch = np.zeros(12)
    m = (freqs >= lo) & (freqs <= hi)
    f = freqs[m]; p = psd[m]
    midi = 69 + 12 * np.log2(f / 440.0)
    base = np.floor(midi).astype(int)
    frac = midi - base
    np.add.at(ch, base % 12, p * (1 - frac))
    np.add.at(ch, (base + 1) % 12, p * frac)
    ch = ch / (ch.sum() + 1e-24)
    return ch


def chroma_of(seg, sr, lo=90, hi=2000, nfft=32768):
    fr, psd = welch_psd(seg, sr, nfft=nfft, hop=nfft // 2)
    return chroma_from_psd(fr, psd, lo, hi)


def onset_flux(mono, sr, nfft=1024, hop=256):
    win = np.hanning(nfft)
    n = 1 + (len(mono) - nfft) // hop
    idx = np.arange(n)[:, None] * hop + np.arange(nfft)[None, :]
    mag = np.abs(np.fft.rfft(mono[idx] * win[None, :], axis=1))
    lm = np.log1p(25.0 * mag[:, 2:])
    flux = np.maximum(0.0, np.diff(lm, axis=0)).sum(axis=1)
    t = ((np.arange(len(flux)) + 1) * hop + nfft / 2) / sr
    return flux, t, hop


def onset_stats(flux, t, sr, hop, min_gap_s=0.045):
    th = float(np.median(flux) + 0.6 * np.std(flux))
    peaks = []
    for i in range(1, len(flux) - 1):
        if flux[i] >= th and flux[i] >= flux[i - 1] and flux[i] > flux[i + 1]:
            if not peaks or (t[i] - t[peaks[-1]]) >= min_gap_s:
                peaks.append(i)
            elif flux[i] > flux[peaks[-1]]:
                peaks[-1] = i
    dur = float(t[-1] - t[0]) if len(t) > 1 else 1.0
    return {"onsets": len(peaks), "onset_rate_per_s": round(len(peaks) / max(t[-1] if len(t) else 1.0, 1e-6), 2), "onset_times": [round(float(t[i]), 3) for i in peaks]}


def tempo_and_grid(flux, t, sr, hop):
    f = flux - np.mean(flux)
    denom = float(np.sum(f * f)) + 1e-24
    max_lag = int(1.6 * sr / hop)
    ac = np.array([float(np.sum(f[:-l] * f[l:])) / denom for l in range(1, min(max_lag, len(f) - 2) + 1)])
    lags = np.arange(1, len(ac) + 1) * hop / sr
    # local maxima in 0.10..1.5 s
    peaks = []
    for i in range(2, len(ac) - 2):
        if 0.10 <= lags[i] <= 1.5 and ac[i] > ac[i - 1] and ac[i] >= ac[i + 1] and ac[i] > 0.03:
            peaks.append((float(ac[i]), float(lags[i]), 60.0 / float(lags[i])))
    peaks.sort(reverse=True)
    # strengths at the known grid periods (max within +-2% of period)
    def near(period):
        m = (lags >= period * 0.97) & (lags <= period * 1.03)
        return round(float(ac[m].max()), 3) if np.any(m) else None
    # 16th-grid concentration: flux sampled +-25 ms around every 16th-grid point; scan phase continuously 0..156.25 ms
    step = 0.15625
    mean_flux = float(np.mean(flux))
    # normalize by a smoothed baseline so the ratio is not biased by flux autocorrelation
    k = 15
    base = np.convolve(flux, np.ones(k) / k, mode="same") + 1e-9
    rel = flux / base
    best = (0.0, 0.0, 0.0)
    off_grid = []
    for ph_ms in range(0, 156, 4):
        phase = ph_ms / 1000.0
        pts = np.arange(phase + 0.02, t[-1] - 0.05, step)
        vals = []
        for pt in pts:
            m = (t >= pt - 0.025) & (t <= pt + 0.025)
            if np.any(m):
                vals.append(float(rel[m].max()))
        if vals:
            ratio = float(np.mean(vals)) / float(np.mean(rel))
            if ratio > best[0]:
                best = (ratio, ph_ms, len(vals))
    # null: same measurement on phases shifted by half a 16th (78 ms)
    return {
        "top_periodicity_peaks": [{"lag_s": round(l, 3), "bpm_equiv": round(b, 1), "acf": round(a, 3)} for a, l, b in peaks[:5]],
        "acf_at_16th_0.156s": near(0.15625), "acf_at_8th_0.3125s": near(0.3125), "acf_at_beat_0.625s": near(0.625), "acf_at_2bars_5.0s": near(5.0),
        "grid16_concentration": round(best[0], 2), "grid16_best_phase_ms": round(best[1], 1),
    }


def analyze_track(path):
    x, sr, ch, sw, n = read_wav(path)
    dur = n / sr
    mono = x.mean(axis=1)
    peak = float(np.abs(x).max())
    r = rms(x)
    clipped = int(np.sum(np.abs(x) >= 0.9995))
    fr, psd = welch_psd(mono, sr, 8192, 4096)
    shares = band_shares(fr, psd)
    l, rr = x[:, 0], x[:, 1]
    corr = float(np.corrcoef(l, rr)[0, 1]) if np.std(l) > 0 and np.std(rr) > 0 else 1.0
    mid = (l + rr) / 2; side = (l - rr) / 2
    side_ratio_db = db(rms(side)) - db(rms(mid))
    flux, ft, fhop = onset_flux(mono, sr)
    on = onset_stats(flux, ft, sr, fhop)
    tg = tempo_and_grid(flux, ft, sr, fhop)
    frc, psdc = welch_psd(mono, sr, 32768, 16384)
    chroma = chroma_from_psd(frc, psdc, 90, 2000)
    loud = ffmpeg_loudness(path)
    env_r, env_t = frame_rms(mono, sr, 0.05, 0.025)
    return {
        "file": os.path.relpath(path, ROOT), "sr": sr, "ch": ch, "bits": sw * 8, "frames": n, "duration_s": round(dur, 4),
        "lufs": loud["lufs"], "true_peak_dbfs": loud["true_peak"], "lra_lu": loud["lra"],
        "sample_peak_dbfs": round(db(peak), 2), "rms_dbfs": round(db(r), 2), "crest_db": round(db(peak) - db(r), 2),
        "clipped": clipped, "dc_offset": round(float(mono.mean()), 6),
        "stereo_corr": round(corr, 3), "side_mid_db": round(side_ratio_db, 2),
        "bands_pct": {k: round(v, 2) for k, v in shares.items()}, "bands_pct_A_weighted": band_shares_a(fr, psd), "centroid_hz": round(centroid(fr, psd), 1), "rolloff85_hz": round(rolloff(fr, psd), 1),
        "onset_rate_per_s": on["onset_rate_per_s"], "onsets": on["onsets"],
        "chroma": [round(float(c), 3) for c in chroma], "chroma_top": [PC_NAMES[i] for i in np.argsort(chroma)[::-1][:5]],
        "major_third_share": round(float(chroma[6] / (chroma[5] + chroma[6] + 1e-9)), 3),
        "major_seventh_share": round(float(chroma[1] / (chroma[0] + chroma[1] + 1e-9)), 3),
        "silence_ratio": round(float(np.mean(env_r < 10 ** (-55 / 20))), 4),
        **tg,
    }


# ------------------------- voice analyses -------------------------
def estimate_f0_series(mono, sr, t0, t1, win_s=0.06, hop_s=0.02, lo=60, hi=140):
    seg = mono[int(t0 * sr):int(t1 * sr)]
    win, hop = int(win_s * sr), int(hop_s * sr)
    lag_min, lag_max = int(sr / hi), int(sr / lo)
    k = max(1, int(sr / 800))
    f0s, ts, strengths = [], [], []
    for s in range(0, max(0, len(seg) - win), hop):
        fr = seg[s:s + win]
        if rms(fr) < 10 ** (-42 / 20):
            continue
        fr = fr - fr.mean()
        fr = np.convolve(fr, np.ones(k) / k, mode="same")
        ac = np.correlate(fr, fr, mode="full")[win - 1:]
        if ac[0] <= 0:
            continue
        ac = ac / ac[0]
        reg = ac[lag_min:min(lag_max, len(ac))]
        if len(reg) < 5:
            continue
        j = int(np.argmax(reg))
        pk = float(reg[j])
        if pk > 0.45:
            # parabolic interpolation
            if 0 < j < len(reg) - 1:
                a, b, c = reg[j - 1], reg[j], reg[j + 1]
                d = 0.5 * (a - c) / (a - 2 * b + c + 1e-12)
            else:
                d = 0.0
            f0s.append(sr / (lag_min + j + d)); ts.append(t0 + (s + win / 2) / sr); strengths.append(pk)
    return np.array(f0s), np.array(ts), np.array(strengths)


def formant_peaks_cepstrum(mono, sr, t0, t1, nfft=2048, hop=512, qmax=0.0014, qmin=0.00035):
    """Cepstrally smoothed spectral envelope on voiced frames; track F1 (200-950), F2, F3 peaks."""
    seg = mono[int(t0 * sr):int(t1 * sr)]
    win = np.hanning(nfft); freqs = np.fft.rfftfreq(nfft, 1.0 / sr)
    kmax, kmin = int(qmax * sr), int(qmin * sr)
    lif = np.zeros(nfft); lif[0] = 1.0; lif[1:kmax + 1] = 2.0; lif[-kmax:] = lif[1:kmax + 1][::-1]
    lif[:kmin + 1] = 0.0; lif[-kmin:] = 0.0
    out = []
    for s0 in range(0, max(0, len(seg) - nfft), hop):
        fr = seg[s0:s0 + nfft]
        if rms(fr) < 10 ** (-40 / 20):
            continue
        fr0 = fr - fr.mean()
        ac = np.correlate(fr0, fr0, mode="full")[nfft - 1:]
        ac = ac / (ac[0] + 1e-12)
        lmin, lmax = int(sr / 300), int(sr / 70)
        if ac[lmin:lmax].max() < 0.4:
            continue
        mag = np.abs(np.fft.rfft(fr * win)) + 1e-9
        cep = np.fft.irfft(np.log(mag), n=nfft)
        env_db = 20 * np.log10(np.exp(np.fft.rfft(cep * lif, n=nfft).real) + 1e-9)
        def peak_in(lo, hi):
            m = np.where((freqs >= lo) & (freqs <= hi))[0]
            if len(m) < 3:
                return None
            i = m[np.argmax(env_db[m])]
            if 0 < i < len(env_db) - 1 and env_db[i] >= env_db[i - 1] and env_db[i] >= env_db[i + 1]:
                return float(freqs[i])
            return None
        f1 = peak_in(200, 950)
        if not f1:
            continue
        f2 = peak_in(max(850, f1 + 150), 2350)
        if not f2:
            continue
        f3 = peak_in(max(2250, f2 + 150), 3300)
        if not f3:
            continue
        out.append((f1, f2, f3))
    arr = np.array(out) if out else np.zeros((0, 3))
    if len(arr) == 0:
        return {"frames": 0}
    return {
        "frames": int(len(arr)),
        "F1_median": round(float(np.median(arr[:, 0])), 0), "F1_iqr": [round(float(np.percentile(arr[:, 0], 25)), 0), round(float(np.percentile(arr[:, 0], 75)), 0)],
        "F2_median": round(float(np.median(arr[:, 1])), 0), "F2_iqr": [round(float(np.percentile(arr[:, 1], 25)), 0), round(float(np.percentile(arr[:, 1], 75)), 0)],
        "F3_median": round(float(np.median(arr[:, 2])), 0), "F3_iqr": [round(float(np.percentile(arr[:, 2], 25)), 0), round(float(np.percentile(arr[:, 2], 75)), 0)],
        "F2_distinct_modes": [int(x) for x in np.histogram(arr[:, 1], bins=[800, 1300, 1500, 2000, 2400])[0]],
        "F1_distinct_modes": [int(x) for x in np.histogram(arr[:, 0], bins=[200, 350, 450, 550, 700, 950])[0]],
    }


def lta_formant_peaks(mono, sr, t0, t1):
    """Long-term average spectrum: smoothed log-PSD peaks (vowel formant regions) + band shares."""
    seg = mono[int(t0 * sr):int(t1 * sr)]
    fr, psd = welch_psd(seg, sr, 4096, 2048)
    logp = np.log(psd + 1e-20)
    sm = np.convolve(logp, np.ones(41) / 41, mode="same")
    base = np.convolve(logp, np.ones(301) / 301, mode="same")
    m = (fr > 150) & (fr < 3800)
    fm, dm = fr[m], (sm - base)[m]
    pk = [(float(fm[i]), float(dm[i])) for i in range(2, len(fm) - 2) if dm[i] > dm[i - 1] and dm[i] >= dm[i + 1] and dm[i] > 0.25]
    pk = sorted(pk, key=lambda z: -z[1])[:6]
    tot = float(psd[(fr >= 20) & (fr <= 20000)].sum()) + 1e-24
    bands = {}
    for name, lo, hi in [("80_300", 80, 300), ("300_800", 300, 800), ("800_1500", 800, 1500), ("1500_2500", 1500, 2500), ("2500_4500", 2500, 4500), ("4500_12k", 4500, 12000), ("12k_up", 12000, 20000)]:
        mm = (fr >= lo) & (fr < hi)
        bands[name] = round(100.0 * float(psd[mm].sum()) / tot, 1)
    return {"peaks_hz_prominence": [[round(a), round(b, 2)] for a, b in sorted(pk)], "band_pct": bands}


def voice_stem_analysis(path, start, dur, dry=False, formants=False):
    x, sr, ch, sw, n = read_wav(path)
    mono = x.mean(axis=1)
    r, t = frame_rms(mono, sr, 0.04, 0.01)
    w0, w1 = start, start + dur
    m = (t >= w0) & (t <= w1 + 0.1)
    act = r[m] > 10 ** (-45 / 20)
    tt = t[m]
    active_frac = float(np.mean(act)) if len(act) else 0
    first = float(tt[act][0] - 0.02) if np.any(act) else None
    last = float(tt[act][-1] + 0.02) if np.any(act) else None
    ar = rms(r[m][act]) if np.any(act) else 0.0
    peak = float(np.abs(x).max())
    # pause structure: frames below -42 dB inside window
    inner = (tt > w0 + 0.25) & (tt < w1 - 0.1)
    gaps = []
    in_gap = False
    for ti, ri in zip(tt[inner], r[m][inner]):
        if ri < 10 ** (-42 / 20):
            if not in_gap:
                gaps.append([round(float(ti), 2), round(float(ti), 2)]); in_gap = True
            else:
                gaps[-1][1] = round(float(ti), 2)
        else:
            in_gap = False
    gaps = [g for g in gaps if g[1] - g[0] >= 0.04]
    # tail level
    tail_r = rms(mono[int((w1 + 0.18) * sr): int((w1 + 0.62) * sr)])
    f0, f0t, _ = estimate_f0_series(mono, sr, w0, w1)
    f0_slope = float(np.polyfit(f0t - w0, f0, 1)[0]) if len(f0) > 8 else None
    env = {
        "file": os.path.relpath(path, ROOT), "lossless": None, "sample_rate": sr, "channels": ch, "duration_s": round(n / sr, 3),
        "peak_dbfs": round(db(peak), 2), "active_rms_dbfs": round(db(ar), 2), "active_fraction": round(active_frac, 3),
        "first_active_s": round(first, 3) if first else None, "last_active_s": round(last, 3) if last else None,
        "pause_gaps_s": gaps,
        "tail_0.18_0.62s_after_end_dbfs": round(db(tail_r), 2),
        "f0_median_hz": round(float(np.median(f0)), 1) if len(f0) else None,
        "f0_p10_p90": [round(float(np.percentile(f0, 10)), 1), round(float(np.percentile(f0, 90)), 1)] if len(f0) else None,
        "f0_slope_hz_per_s": round(f0_slope, 2) if f0_slope is not None else None,
        "voiced_frames": int(len(f0)),
    }
    if formants:
        env["formants_cepstral"] = formant_peaks_cepstrum(mono, sr, w0, w1)
        env["lta"] = lta_formant_peaks(mono, sr, w0, w1)
    return env


# ------------------------- voice in mix -------------------------
def voice_in_mix(full_path, nov_path, stem_path, start, dur):
    full, sr, *_ = read_wav(full_path)
    nov, _, *_ = read_wav(nov_path)
    n = min(len(full), len(nov)); full, nov = full[:n], nov[:n]
    diff = full - nov
    md = diff.mean(axis=1)
    r, t = frame_rms(md, sr, 0.04, 0.02)
    pre = (t > 0.2) & (t < 2.2)
    during = (t >= start + 0.08) & (t <= start + dur - 0.05)
    pre_rms = rms(r[pre]); dur_rms = rms(r[during])
    first = None
    thr = max(10 ** (-52 / 20), pre_rms * 8.0)
    for ti, ri in zip(t, r):
        if ri > thr:
            first = float(ti - 0.02); break
    out = {"pre_voice_diff_rms_dbfs": round(db(pre_rms), 2), "during_speech_diff_rms_dbfs": round(db(dur_rms), 2),
           "diff_onset_above_-52dbfs_s": round(first, 3) if first is not None else None}
    # band lift (during speech)
    i0, i1 = int((start + 0.08) * sr), int((start + dur - 0.05) * sr)
    lifts = {}
    for name, lo, hi in [("60_250", 60, 250), ("250_500", 250, 500), ("500_2k", 500, 2000), ("1k_4.5k", 1000, 4500), ("250_4.5k", 250, 4500), ("4.5k_12k", 4500, 12000)]:
        a = bandpass_fft(full.mean(axis=1)[i0:i1], sr, lo, hi)
        b = bandpass_fft(nov.mean(axis=1)[i0:i1], sr, lo, hi)
        lifts[name] = round(db(rms(a)) - db(rms(b)), 2)
    out["band_lift_db_full_vs_novoice"] = lifts
    # envelope correlation diff vs aligned wet stem, 250-4500 Hz
    stem, sr2, *_ = read_wav(stem_path)
    if sr2 == sr:
        lis = bandpass_fft(md[i0:i1], sr, 250, 4500)
        shift = start - 0.35
        j0 = int((start + 0.08 - shift) * sr); j1 = j0 + (i1 - i0)
        if j1 <= len(stem):
            sm = bandpass_fft(stem.mean(axis=1)[j0:j1], sr, 250, 4500)
            w, hop = int(0.02 * sr), int(0.01 * sr)
            def env(sig):
                nn = 1 + (len(sig) - w) // hop
                ix = np.arange(nn)[:, None] * hop + np.arange(w)[None, :]
                return np.sqrt(np.mean(sig[ix] ** 2, axis=1) + 1e-20)
            ed, es = env(lis), env(sm)
            L = min(len(ed), len(es)); ed, es = ed[:L], es[:L]
            corr = float(np.corrcoef(ed, es)[0, 1])
            best = (-2, 0)
            for lag in range(-10, 11):
                a = ed[max(0, lag):L + min(0, lag)]; b = es[max(0, -lag):L - max(0, lag)]
                if len(a) > 20:
                    c = float(np.corrcoef(a, b)[0, 1])
                    if c > best[0]:
                        best = (c, lag)
            out["env_corr_250_4500hz"] = round(corr, 3)
            out["env_corr_best"] = round(best[0], 3)
            out["env_corr_best_lag_ms"] = best[1] * 10
            out["voice_stem_env_rms_rel"] = round(db(rms(es)) - db(rms(ed)), 2) if len(es) == len(ed) else None
    return out


def ducking_analysis(nov_path, duck_path, start, dur, stem_path=None):
    nov, sr, *_ = read_wav(nov_path)
    duck, _, *_ = read_wav(duck_path)
    n = min(len(nov), len(duck)); nov, duck = nov[:n], duck[:n]
    def seg_rms(x, t0, t1):
        m = x.mean(axis=1)
        return rms(m[int(t0 * sr):int(t1 * sr)])
    during = (start + 0.35, start + dur - 0.05)
    pre = (0.5, 2.0)
    rel = (start + dur + 0.95, start + dur + 1.7)
    out = {
        "duck_depth_during_db": round(db(seg_rms(duck, *during)) - db(seg_rms(nov, *during)), 2),
        "pre_voice_level_diff_db": round(db(seg_rms(duck, *pre)) - db(seg_rms(nov, *pre)), 2),
        "post_release_level_diff_db": round(db(seg_rms(duck, *rel)) - db(seg_rms(nov, *rel)), 2),
        "duckonly_during_rms_dbfs": round(db(seg_rms(duck, *during)), 2),
        "novoice_during_rms_dbfs": round(db(seg_rms(nov, *during)), 2),
    }
    if stem_path and os.path.exists(stem_path):
        stem, sr2, *_ = read_wav(stem_path)
        sm = stem.mean(axis=1); dm = duck.mean(axis=1)
        # short-term 300 ms windows every 50 ms inside the speech window; stem offset start-0.35
        w, hop = int(0.30 * sr), int(0.05 * sr)
        snrs = []
        t0 = start + 0.10
        while t0 + 0.30 <= start + dur - 0.05:
            a = int(t0 * sr); b = a + w
            j = a - int((start - 0.35) * sr)
            if j >= 0 and b <= len(dm) and j + w <= len(sm):
                sv = rms(sm[j:j + w]); bv = rms(dm[a:b])
                if sv > 10 ** (-40 / 20):
                    snrs.append(db(sv) - db(bv))
            t0 += 0.05 / 1.0 * 1.0
        if snrs:
            out["st_vs_bed_db_median"] = round(float(np.median(snrs)), 2)
            out["st_vs_bed_db_p10_p90"] = [round(float(np.percentile(snrs, 10)), 2), round(float(np.percentile(snrs, 90)), 2)]
    return out


# ------------------------- evolution / harmony -------------------------
def bar_evolution(path, bar_s=2.5, max_bars=11):
    x, sr, *_ = read_wav(path)
    mono = x.mean(axis=1)
    rows = []
    nb = min(max_bars, int(len(mono) / sr / bar_s))
    for b in range(nb):
        seg = mono[int(b * bar_s * sr): int((b + 1) * bar_s * sr)]
        r = rms(seg)
        fr, psd = welch_psd(seg, sr, 8192, 4096)
        sh = band_shares(fr, psd)
        flux, ft, fhop = onset_flux(seg, sr)
        on = onset_stats(flux, ft, sr, fhop)
        rows.append({
            "bar": b, "rms_dbfs": round(db(r), 2),
            "low_lt160_dbfs": round(db(r * math.sqrt(sh["sub"] + sh["bass"] + 1e-12)), 2),
            "mid_160_2k_dbfs": round(db(r * math.sqrt(sh["lowmid"] + sh["mid"] + 1e-12)), 2),
            "high_gt2k_dbfs": round(db(r * math.sqrt(sh["highmid"] + sh["treble"] + sh["air"] + 1e-12)), 2),
            "centroid_hz": round(centroid(fr, psd), 0), "onsets": on["onsets"],
        })
    return rows


def bass_roots(path, chords, chord_bars, max_t=14.0):
    x, sr, *_ = read_wav(path)
    mono = x.mean(axis=1)
    rows = []
    t = 0.0
    idx = 0
    while t + 0.5 < min(max_t, len(mono) / sr):
        ch = chords[idx % len(chords)]
        dur = chord_bars * 2.5
        t1 = min(t + dur, len(mono) / sr)
        seg = mono[int(t * sr): int(t1 * sr)]
        nfft = 1 << 17
        win = np.hanning(len(seg))
        X = np.abs(np.fft.rfft(seg * win, n=nfft)) ** 2
        f = np.fft.rfftfreq(nfft, 1.0 / sr)
        m = (f >= 38) & (f <= 180)
        fm, pm = f[m], X[m]
        # peak note
        k = int(np.argmax(pm))
        fpk = float(fm[k])
        midi = 69 + 12 * math.log2(fpk / 440.0)
        pk = int(round(midi)) % 12
        # pc energy
        pc = np.round(69 + 12 * np.log2(fm / 440.0)).astype(int) % 12
        e = np.zeros(12)
        for q in range(12):
            e[q] = float(pm[pc == q].sum())
        e = e / (e.sum() + 1e-24)
        root_pc = NOTE_PC[ch["root"].rstrip("0123456789")]
        fifth_pc = (root_pc + 7) % 12
        oct_pc = root_pc
        rows.append({
            "chord": ch["name"], "window_s": [round(t, 2), round(t1, 2)], "root": ch["root"], "root_pc": PC_NAMES[root_pc],
            "peak_hz": round(fpk, 1), "peak_note": PC_NAMES[pk] + str(int(round(midi)) // 12 - 1),
            "top_pcs": [PC_NAMES[i] for i in np.argsort(e)[::-1][:4]],
            "root_energy_share": round(float(e[root_pc]), 3), "fifth_share": round(float(e[fifth_pc]), 3),
            "root_plus_fifth_share": round(float(e[root_pc] + e[fifth_pc]), 3),
        })
        t += dur; idx += 1
    return rows


# ------------------------- SFX -------------------------
def sfx_metrics(path, kind):
    x, sr, *_ = read_wav(path)
    mono = x.mean(axis=1)
    peak = float(np.abs(x).max())
    r = rms(x)
    fr_psd, psd = welch_psd(mono, sr, 4096, 2048)
    sh = band_shares(fr_psd, psd)
    env, t = frame_rms(mono, sr, 0.02, 0.01)
    thr = env.max() * 10 ** (-35 / 20)
    act = np.where(env > thr)[0]
    dur_act = float(t[act[-1]] - t[act[0]]) if len(act) else 0.0
    max_step = float(np.abs(np.diff(x, axis=0)).max())
    out = {"file": os.path.relpath(path, ROOT), "peak_dbfs": round(db(peak), 2), "rms_dbfs": round(db(r), 2),
           "active_dur_-35dB_s": round(dur_act, 3), "centroid_hz": round(centroid(fr_psd, psd), 0),
           "sub_pct": round(sh["sub"], 1), "bass_pct": round(sh["bass"], 1), "max_sample_step": round(max_step, 4),
           "first_sample_abs": round(float(np.abs(x[0]).max()), 6), "last_100ms_rms_dbfs": round(db(rms(x[-int(0.1 * sr):])), 1)}
    return out, (sr, x, mono)


def key_hit(chroma, pcs):
    idx = [NOTE_PC[p] for p in pcs]
    return round(float(sum(chroma[i] for i in idx)), 3), [PC_NAMES[i] for i in np.argsort(chroma)[::-1][:5]]


# ------------------------- static arrangement checks -------------------------
def static_checks(meta):
    res = {"bpm": meta["bpm"], "step_s": meta["step"], "bar_s": meta["bar"], "master_out": meta["masterOut"], "voice_duck": meta["voiceDuck"], "acts": []}
    for A in meta["acts"]:
        info = {"name": A["name"], "chordBars": A["chordBars"], "instruments": [k for k in ("hasKick", "hasBass", "hasAcid", "hasArp", "hasLead", "hasChoir", "hasBells", "hasBoom") if A[k]], "chords": []}
        for c in A["chords"]:
            pc = lambda n: NOTE_PC[re.sub(r"-?\d+$", "", n)]
            chord_pcs = set(pc(n) for n in c["notes"])
            arp_pcs = set(pc(n) for n in (c["arp"] or []))
            lead_pcs = set(pc(l["note"]) for l in (c["leadSteps"] or []))
            root_pc = pc(c["root"])
            info["chords"].append({
                "name": c["name"], "root": c["root"],
                "arp_in_chord": len(arp_pcs - chord_pcs) == 0 if arp_pcs else None,
                "arp_outside": sorted(PC_NAMES[p] for p in (arp_pcs - chord_pcs)) if arp_pcs else [],
                "lead_in_chord": len(lead_pcs - chord_pcs) == 0 if lead_pcs else None,
                "lead_outside": sorted(PC_NAMES[p] for p in (lead_pcs - chord_pcs)) if lead_pcs else [],
                "root_matches_notes": root_pc in chord_pcs, "root_pc": PC_NAMES[root_pc],
            })
        info["all_arp_in_chord"] = all(c["arp_in_chord"] in (True, None) for c in info["chords"])
        info["all_lead_in_chord"] = all(c["lead_in_chord"] in (True, None) for c in info["chords"])
        res["acts"].append(info)
    # voice lines & phoneme token coverage
    vowels = set("IY IH EH AE AA AO UH UW AH AX ER EY AY OY AW OW".split())
    cons = set("P T K B D G S Z SH ZH F V TH DH HH CH JH M N NG L R W Y".split())
    vl = []
    for v in meta["voiceLines"]:
        toks = [t for t in v["phonemes"] if t not in ("|", "||")]
        bad = [t for t in toks if re.sub(r"[012]$", "", t) not in vowels | cons]
        vl.append({"act": v["act"], "text": v["text"], "start": v["start"], "duration": v["duration"], "tokens": len(toks), "pauses": sum(1 for t in v["phonemes"] if t in ("|", "||")), "invalid_tokens": bad})
    res["voice_lines"] = vl
    return res


def main():
    manifest = json.load(open(os.path.join(RENDERS, "manifest.json")))
    meta = manifest["meta"]
    voices = meta["voiceLines"]
    results = {"meta": {"audio_js_sha256": manifest.get("audio_js_sha256"), "renders": len(manifest["renders"])}}
    results["static"] = static_checks(meta)

    # 1) tracks
    print("== FULL MIXES (14 s, voice-in-mix) ==")
    tracks = {}
    for i in range(5):
        p = os.path.join(RENDERS, f"act{i}_full14.wav")
        a = analyze_track(p)
        tracks[i] = a
        b = a["bands_pct"]
        print(f"act{i} {ACT_NAMES[i]:9s} LUFS {a['lufs']:6.1f} truePk {a['true_peak_dbfs']:5.1f} smplPk {a['sample_peak_dbfs']:5.1f} RMS {a['rms_dbfs']:6.1f} crest {a['crest_db']:4.1f} cent {a['centroid_hz']:6.0f} on/s {a['onset_rate_per_s']:4.1f} LRA {a['lra_lu']:4.1f} corr {a['stereo_corr']:.2f} side/mid {a['side_mid_db']:5.1f}dB clip {a['clipped']} | bands " + "/".join(f"{b[k]:.1f}" for k, _, _ in BANDS))
        print(f"        chroma_top {a['chroma_top']}  major3rd(F#) share {a['major_third_share']:.2f}  major7th(C#/C#+C) share {a['major_seventh_share']:.2f}  grid16 conc {a['grid16_concentration']} phase {a['grid16_best_phase_ms']}ms  ACF16/8/beat {a['acf_at_16th_0.156s']}/{a['acf_at_8th_0.3125s']}/{a['acf_at_beat_0.625s']}")
        print(f"        periodicity peaks: {[(p['lag_s'], p['bpm_equiv'], p['acf']) for p in a['top_periodicity_peaks'][:4]]}")
    results["tracks"] = tracks

    # pairwise distinctness
    pairs = []
    for i in range(5):
        for j in range(i + 1, 5):
            vi = np.array([tracks[i]["bands_pct"][k] for k, _, _ in BANDS]); vj = np.array([tracks[j]["bands_pct"][k] for k, _, _ in BANDS])
            l1 = float(np.abs(vi - vj).sum() / 100.0)
            cen = abs(tracks[i]["centroid_hz"] - tracks[j]["centroid_hz"])
            on = abs(tracks[i]["onset_rate_per_s"] - tracks[j]["onset_rate_per_s"])
            ch = 1 - float(np.dot(tracks[i]["chroma"], tracks[j]["chroma"]) / ((np.linalg.norm(tracks[i]["chroma"]) * np.linalg.norm(tracks[j]["chroma"])) + 1e-12))
            pairs.append({"pair": f"{i}-{j}", "band_L1": round(l1, 3), "centroid_delta_hz": round(cen, 0), "onset_delta": round(on, 2), "chroma_dist": round(ch, 3)})
    results["pairwise"] = pairs
    print("== PAIRWISE ==")
    for p in pairs:
        print(" ", p)
    # stereo envelope correlation (rhythm similarity) between acts
    def env_of(path):
        x, sr, *_ = read_wav(path); m = x.mean(axis=1); r, t = frame_rms(m, sr, 0.05, 0.05); return r
    envs = [env_of(os.path.join(RENDERS, f"act{i}_full14.wav")) for i in range(5)]
    rcorr = {}
    for i in range(5):
        for j in range(i + 1, 5):
            L = min(len(envs[i]), len(envs[j]))
            rcorr[f"{i}-{j}"] = round(float(np.corrcoef(envs[i][:L], envs[j][:L])[0, 1]), 3)
    results["rms_envelope_corr"] = rcorr

    # ---- tonal balance: full mix vs music-only bed vs voice window ----
    print("\n== TONAL BALANCE: full mix vs MUSIC-ONLY bed (raw band power % | A-weighted | centroid) ==")
    tonal = {}

    def seg_tonal(mono, sr, t0, t1):
        seg = mono[int(t0 * sr):int(t1 * sr)]
        fr, psd = welch_psd(seg, sr, 8192, 4096)
        sh = band_shares(fr, psd); sha = band_shares_a(fr, psd)
        return {"rms_dbfs": round(db(rms(seg)), 2), "centroid_hz": round(centroid(fr, psd), 0), "bands_pct": {k: round(v, 2) for k, v in sh.items()}, "bands_pct_A": sha,
                "treble_air_pct": round(sh["treble"] + sh["air"], 2), "sub_bass_pct": round(sh["sub"] + sh["bass"], 2), "high_gt2k_pct": round(sh["highmid"] + sh["treble"] + sh["air"], 2)}

    for i in range(5):
        D = float(voices[i]["duration"])
        full, sr, *_ = read_wav(os.path.join(RENDERS, f"act{i}_full14.wav"))
        nov, _, *_ = read_wav(os.path.join(RENDERS, f"act{i}_novoice14.wav"))
        fm, nm = full.mean(axis=1), nov.mean(axis=1)
        row = {
            "full_14s": seg_tonal(fm, sr, 0.0, 14.0),
            "music_only_14s": seg_tonal(nm, sr, 0.0, 14.0),
            "music_pre_voice_0.2_2.2": seg_tonal(nm, sr, 0.2, 2.2),
            "music_post_voice": seg_tonal(nm, sr, min(13.5, 2.4 + D + 0.9), 14.0),
            "full_during_voice": seg_tonal(fm, sr, 2.4 + 0.05, 2.4 + D - 0.05),
            "music_only_during_voice_window": seg_tonal(nm, sr, 2.4 + 0.05, 2.4 + D - 0.05),
        }
        # how much of full-mix >2 kHz power during the voice window comes from voice vs music bed?
        def band_power(sig, lo, hi, a, b):
            seg = bandpass_fft(sig[a:b], sr, lo, hi); return float(np.mean(seg ** 2) + 1e-24)
        a, b = int((2.4 + 0.05) * sr), int((2.4 + D - 0.05) * sr)
        pf = band_power(fm, 2000, 16000, a, b); pn = band_power(nm, 2000, 16000, a, b)
        ref_pow = band_power(fm, 20, 20000, a, b)
        row["during_voice_gt2k_full_dbfs"] = round(db(math.sqrt(pf)), 2)
        row["during_voice_gt2k_music_only_dbfs"] = round(db(math.sqrt(pn)), 2)
        row["during_voice_gt2k_voice_excess_share_pct"] = round(100.0 * max(0.0, pf - pn) / max(pf, 1e-24), 1)
        # fraction of the whole 14 s full-mix >2k power that sits inside the voice window
        pf_all = band_power(fm, 2000, 16000, 0, len(fm))
        row["whole_14s_gt2k_power_inside_voice_window_pct"] = round(100.0 * (pf * (b - a)) / max(pf_all * len(fm), 1e-24), 1)
        # music-only share of >2k power outside the voice window, for context
        pn_out = band_power(nm, 2000, 16000, 0, int(2.2 * sr)) * int(2.2 * sr) + band_power(nm, 2000, 16000, b, len(nm)) * (len(nm) - b)
        pn_all = band_power(nm, 2000, 16000, 0, len(nm)) * len(nm)
        row["music_gt2k_outside_voice_vs_inside_db"] = round(db(math.sqrt(max(pn_all - pn_out, 1e-24) / max((len(nm) - (len(nm) - b) - int(2.2 * sr)), 1))) - db(math.sqrt(pn_out / max(int(2.2 * sr) + len(nm) - b, 1))), 2)
        tonal[i] = row
        print(f"act{i} {ACT_NAMES[i]:9s} FULL14: cent {row['full_14s']['centroid_hz']:5.0f} bands " + "/".join(f"{row['full_14s']['bands_pct'][k]:.1f}" for k,_,_ in BANDS) + f" | A-wt " + "/".join(f"{row['full_14s']['bands_pct_A'][k]:.1f}" for k,_,_ in BANDS))
        print(f"          MUSIC-ONLY14: cent {row['music_only_14s']['centroid_hz']:5.0f} bands " + "/".join(f"{row['music_only_14s']['bands_pct'][k]:.1f}" for k,_,_ in BANDS) + f" | A-wt " + "/".join(f"{row['music_only_14s']['bands_pct_A'][k]:.1f}" for k,_,_ in BANDS))
        print(f"          pre-voice music: cent {row['music_pre_voice_0.2_2.2']['centroid_hz']:5.0f} bass% {row['music_pre_voice_0.2_2.2']['sub_bass_pct']:.1f} high>2k% {row['music_pre_voice_0.2_2.2']['high_gt2k_pct']:.2f} | post-voice music: cent {row['music_post_voice']['centroid_hz']:5.0f} bass% {row['music_post_voice']['sub_bass_pct']:.1f} high>2k% {row['music_post_voice']['high_gt2k_pct']:.2f}")
        print(f"          during voice: full cent {row['full_during_voice']['centroid_hz']:.0f} vs music-only cent {row['music_only_during_voice_window']['centroid_hz']:.0f} | >2k: voice excess share {row['during_voice_gt2k_voice_excess_share_pct']}% ; {row['whole_14s_gt2k_power_inside_voice_window_pct']}% of 14s >2k power is inside voice window")
    results["tonal_balance"] = tonal

    # shipped verify/audio no-voice artifact: same tonal check (confirms finding is not a harness artefact)
    vp = os.path.join(ROOT, "verify", "audio", "act2_orbit_novoice.wav")
    if os.path.exists(vp):
        vx, vsr, *_ = read_wav(vp); vm = vx.mean(axis=1)
        fr, psd = welch_psd(vm, vsr, 8192, 4096); sh = band_shares(fr, psd)
        results["shipped_novoice_check"] = {"file": "verify/audio/act2_orbit_novoice.wav", "centroid_hz": round(centroid(fr, psd), 0), "bands_pct": {k: round(v, 2) for k, v in sh.items()}, "bands_pct_A": band_shares_a(fr, psd)}
        print(f"shipped verify/audio/act2_orbit_novoice.wav: centroid {results['shipped_novoice_check']['centroid_hz']} Hz bands " + "/".join(f"{sh[k]:.1f}" for k,_,_ in BANDS))

    # 2) voices
    print("\n== ORACLE STEMS ==")
    vres = {}
    for v in voices:
        i = v["act"]; d = float(v["duration"])
        wet = voice_stem_analysis(os.path.join(STEMS, f"voice{i}_wet.wav"), 0.35, d, dry=False)
        dry = voice_stem_analysis(os.path.join(STEMS, f"voice{i}_dry.wav"), 0.35, d, dry=True, formants=True)
        vres[i] = {"wet": wet, "dry": dry}
        print(f"act{i} {ACT_NAMES[i]:9s} dur {d:.2f}s | wet: active {wet['active_fraction']*100:3.0f}% RMS {wet['active_rms_dbfs']:6.1f} peak {wet['peak_dbfs']:5.1f} first/last {wet['first_active_s']}/{wet['last_active_s']} F0 {wet['f0_median_hz']} {wet['f0_p10_p90']} slope {wet['f0_slope_hz_per_s']} Hz/s tail {wet['tail_0.18_0.62s_after_end_dbfs']:6.1f} dB gaps {wet['pause_gaps_s']}")
        print(f"          dry: active {dry['active_fraction']*100:3.0f}% RMS {dry['active_rms_dbfs']:6.1f} tail {dry['tail_0.18_0.62s_after_end_dbfs']:6.1f} dB F0 {dry['f0_median_hz']} formants {dry['formants_cepstral']}")
        print(f"          dry LTA peaks {dry['lta']['peaks_hz_prominence'][:5]} | dry band% {dry['lta']['band_pct']}")
    results["voice_stems"] = vres

    # 3) voice-in-mix + ducking
    print("\n== VOICE IN MIX (full vs no-voice, aligned wet stem) ==")
    vmix = {}
    for v in voices:
        i = v["act"]; d = float(v["duration"])
        r = voice_in_mix(os.path.join(RENDERS, f"act{i}_full14.wav"), os.path.join(RENDERS, f"act{i}_novoice14.wav"), os.path.join(STEMS, f"voice{i}_wet.wav"), 2.4, d)
        vmix[i] = r
        print(f"act{i} pre-diff {r['pre_voice_diff_rms_dbfs']:7.1f} dBFS during-diff {r['during_speech_diff_rms_dbfs']:6.1f} dBFS onset@{r['diff_onset_above_-52dbfs_s']}s envCorr {r.get('env_corr_250_4500hz')} best {r.get('env_corr_best')}@{r.get('env_corr_best_lag_ms')}ms lifts {r['band_lift_db_full_vs_novoice']}")
    results["voice_in_mix"] = vmix
    duck = {}
    print("\n== DUCKING (duck-only vs no-voice, same music) ==")
    for i in (2, 4):
        d = float(voices[i]["duration"])
        dk = ducking_analysis(os.path.join(RENDERS, f"act{i}_novoice14.wav"), os.path.join(RENDERS, f"act{i}_duckonly14.wav"), 2.4, d, os.path.join(STEMS, f"voice{i}_wet.wav"))
        # voice vs ducked bed
        vs = vres[i]["wet"]["active_rms_dbfs"]; bed = dk["duckonly_during_rms_dbfs"]
        dk["voice_vs_ducked_bed_db"] = round(vs - bed, 2)
        duck[i] = dk
        print(f"act{i}: {dk}")
    results["ducking"] = duck

    # 4) evolution
    print("\n== BAR EVOLUTION (no-voice, per 2.5 s bar) ==")
    evo = {}
    for i in range(5):
        p14 = os.path.join(RENDERS, f"act{i}_novoice14.wav")
        pfull = os.path.join(RENDERS, f"act{i}_novoice_full.wav")
        rows14 = bar_evolution(p14)
        rows = bar_evolution(pfull) if os.path.exists(pfull) else rows14
        nn = 4 if len(rows) >= 8 else 2
        first_, last_ = rows[:nn], rows[-nn:]
        d_rms = np.mean([r["rms_dbfs"] for r in last_]) - np.mean([r["rms_dbfs"] for r in first_])
        d_high = np.mean([r["high_gt2k_dbfs"] for r in last_]) - np.mean([r["high_gt2k_dbfs"] for r in first_])
        d_mid = np.mean([r["mid_160_2k_dbfs"] for r in last_]) - np.mean([r["mid_160_2k_dbfs"] for r in first_])
        d_on = np.mean([r["onsets"] for r in last_]) - np.mean([r["onsets"] for r in first_])
        evo_sum = {"bars_measured": len(rows), "window": f"first{nn}_vs_last{nn}", "rms_change_db": round(float(d_rms), 2), "mid_change_db": round(float(d_mid), 2), "high_change_db": round(float(d_high), 2), "onset_change_per_bar": round(float(d_on), 2)}
        evo[f"act{i}_rows"] = rows
        results.setdefault("evolution_summary", {})[i] = evo_sum
        print(f"act{i} {ACT_NAMES[i]}: {len(rows)} bars | ΔRMS {d_rms:+.2f} dB, Δmid {d_mid:+.2f} dB, Δhigh {d_high:+.2f} dB, Δonsets/bar {d_on:+.2f}  (first{nn}→last{nn})")
        print("   per-bar RMS: " + " ".join(f"{r['rms_dbfs']:.1f}" for r in rows))
        print("   per-bar high: " + " ".join(f"{r['high_gt2k_dbfs']:.1f}" for r in rows))
        print("   per-bar cent: " + " ".join(f"{r['centroid_hz']:.0f}" for r in rows))
        print("   per-bar onsets: " + " ".join(str(r["onsets"]) for r in rows))
    results["evolution"] = {k: v for k, v in evo.items() if k.endswith("_rows")}

    # 5) harmony: bass roots
    print("\n== BASS ROOT CHECK (no-voice 14 s; low band 38-180 Hz per chord window) ==")
    bass = {}
    for i, A in enumerate(meta["acts"]):
        rows = bass_roots(os.path.join(RENDERS, f"act{i}_novoice14.wav"), A["chords"], A["chordBars"], 14.0)
        bass[i] = rows
        for r in rows:
            print(f"act{i} {r['window_s']} {r['chord']:12s} root {r['root']:4s} peak {r['peak_hz']:5.1f}Hz {r['peak_note']:4s} top {','.join(r['top_pcs']):14s} root {r['root_energy_share']:.2f} root+5th {r['root_plus_fifth_share']:.2f}")
    results["bass_roots"] = bass

    # 6) SFX
    print("\n== SFX ==")
    sfx = {}
    for name, kind in [("sfx_hover.wav", "hover"), ("sfx_click.wav", "click")]:
        m, _ = sfx_metrics(os.path.join(RENDERS, name), kind)
        sfx[kind] = m
        print(kind, {k: m[k] for k in ("peak_dbfs", "rms_dbfs", "active_dur_-35dB_s", "centroid_hz", "first_sample_abs", "max_sample_step")})
    for i in range(5):
        p = os.path.join(RENDERS, f"sfx_surge_act{i}.wav")
        if not os.path.exists(p):
            continue
        m, (sr, x, mono) = sfx_metrics(p, "surge")
        ch = chroma_of(mono[int(0.55 * sr): int(1.7 * sr)], sr, 300, 5000)
        expected = {0: ["D", "F", "A", "E"], 1: ["D", "E", "A", "C"], 2: ["D", "F", "A", "C"], 3: ["D", "F", "G#", "C#", "E"], 4: ["D", "F#", "A"]}[i]
        hit, top = key_hit(ch, expected)
        m["bell_chroma_expected_hit"] = hit; m["bell_chroma_top"] = top; m["expected_pcs"] = expected
        sfx[f"surge_{i}"] = m
        print(f"surge act{i}: peak {m['peak_dbfs']} dBFS rms {m['rms_dbfs']} dur {m['active_dur_-35dB_s']}s cent {m['centroid_hz']} sub% {m['sub_pct']} bell-pcs {top} in expected {expected}: {hit}")
    for i in range(5):
        j = (i + 1) % 5
        p = os.path.join(RENDERS, f"sfx_transition_{i}to{j}.wav")
        if not os.path.exists(p):
            continue
        m, (sr, x, mono) = sfx_metrics(p, "transition")
        ch = chroma_of(mono[int(0.82 * sr): int(1.7 * sr)], sr, 300, 5000)
        c0 = meta["acts"][j]["chords"][0]
        # expected bell pcs: top-4 arp notes (+12 keeps pc) + root+24 (keeps pc)
        base_notes = c0["arp"] if c0["arp"] else c0["notes"]
        exp_pcs = list(dict.fromkeys([re.sub(r"-?\d+$", "", n) for n in base_notes[-4:]] + [re.sub(r"-?\d+$", "", c0["root"])]))
        hit, top = key_hit(ch, exp_pcs)
        m["bell_chroma_expected_hit"] = hit; m["bell_chroma_top"] = top; m["expected_pcs"] = exp_pcs
        sfx[f"transition_{i}to{j}"] = m
        print(f"transition {i}->{j}: peak {m['peak_dbfs']} dBFS rms {m['rms_dbfs']} dur {m['active_dur_-35dB_s']}s cent {m['centroid_hz']} sub% {m['sub_pct']} bell-pcs {top} expected {exp_pcs} hit {hit}")
    results["sfx"] = sfx

    # 7) switch scenes
    sw = {}
    for name in ("switch_2to4.wav", "switch_0to1.wav"):
        p = os.path.join(RENDERS, name)
        if not os.path.exists(p):
            continue
        x, sr, *_ = read_wav(p); mono = x.mean(axis=1)
        swat = [r for r in [manifest["renders"].get(name, {}).get("switchAt")] if r] or [4.0 if "2to4" in name else 3.2]
        swat = float(manifest["renders"].get(name, {}).get("switchAt", swat[0]))
        r, t = frame_rms(mono, sr, 0.02, 0.01)
        def at(t0, t1):
            m = (t >= t0) & (t <= t1)
            return round(db(rms(r[m])), 2) if np.any(m) else None
        fade_win = (t >= swat) & (t <= swat + 1.25)
        min_i = int(np.argmin(np.where(fade_win, r, 1e9)))
        d = np.abs(np.diff(x, axis=0)).max(axis=1)
        a = int((swat - 0.02) * sr); b = int((swat + 0.03) * sr)
        step_sw = float(d[a:b].max()); p999 = float(np.percentile(d, 99.9)); dmax = float(d.max())
        info = {
            "file": name, "switchAt_s": swat,
            "rms_env_db": {"before_-0.3_-0.05": at(swat - 0.3, swat - 0.05), "at_0_0.1": at(swat, swat + 0.1), "0.25_0.5": at(swat + 0.25, swat + 0.5), "0.6_1.0": at(swat + 0.6, swat + 1.0), "1.3_1.8": at(swat + 1.3, swat + 1.8), "2.5_3.0_voiceB": at(swat + 2.5, swat + 3.0)},
            "min_rms_during_1.25s_crossfade_db": round(db(r[min_i]), 2), "min_at_s": round(float(t[min_i]), 3),
            "max_sample_step_at_switch": round(step_sw, 4), "file_step_p99.9": round(p999, 4), "file_step_max": round(dmax, 4),
        }
        sw[name] = info
        print(name, info)
    results["switch"] = sw

    # 8) determinism / reproducibility vs verify/audio
    rep = {}
    for mine, theirs in [("act0_full14.wav", "act0_genesis.wav"), ("act2_full14.wav", "act2_orbit.wav"), ("act4_full14.wav", "act4_eternity.wav"), ("act2_novoice14.wav", "act2_orbit_novoice.wav")]:
        pa, pb = os.path.join(RENDERS, mine), os.path.join(ROOT, "verify", "audio", theirs)
        if not os.path.exists(pb):
            continue
        a, *_ = read_wav(pa); b, *_ = read_wav(pb)
        n = min(len(a), len(b)); d = a[:n] - b[:n]
        rep[mine] = {"vs": "verify/audio/" + theirs, "corr": round(float(np.corrcoef(a[:n].ravel(), b[:n].ravel())[0, 1]), 6), "rms_diff_dbfs": round(db(rms(d)), 1), "max_abs_diff": round(float(np.abs(d).max()), 5), "identical_sample_frac": round(float(np.mean(a[:n] == b[:n])), 4)}
    results["reproducibility_vs_verify_audio"] = rep
    print("\n== REPRODUCIBILITY vs verify/audio ==")
    for k, v in rep.items():
        print(" ", k, v)

    with open(os.path.join(OUT, "results.json"), "w") as fh:
        json.dump(results, fh, indent=1, default=lambda o: float(o) if isinstance(o, (np.floating, np.integer)) else str(o))
    print("\nwrote", os.path.join(OUT, "results.json"))


if __name__ == "__main__":
    main()
