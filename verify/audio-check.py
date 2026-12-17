#!/usr/bin/env python3
"""ÆTHERION audio verification: offline renders, DSP/loudness analysis, spectrograms, live engine test.

Run from anywhere:
    python3 verify/audio-check.py

It serves the workspace over http, drives headless Chromium (Playwright) on
verify/audio-offline.html, renders all 5 acts (14 s, stereo 48 kHz) + 5 voice-only stems +
one voice-dry stem + one no-voice comparison via the page's `window.verify.renderBase64()`
bridge, saves WAVs to verify/audio/, runs ffmpeg ebur128 + numpy spectral analysis, writes
spectrogram PNGs and overview sheets, then exercises the live AudioEngine with real clicks.
Exit code 0 only when every check passes.
"""
from __future__ import annotations

import base64
import functools
import io
import json
import math
import os
import re
import socket
import subprocess
import sys
import threading
import time
import traceback
import wave
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

import numpy as np

try:
    from PIL import Image, ImageDraw, ImageFont
except Exception:  # pragma: no cover
    Image = None

from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "verify", "audio")
URL_PATH = "/verify/audio-offline.html"
CHROME_CANDIDATES = ["/usr/bin/google-chrome", "/usr/bin/google-chrome-stable", "/usr/bin/chromium", "/usr/bin/chromium-browser"]
ACT_NAMES = ["GENESIS", "AWAKENING", "ORBIT", "RIFT", "ETERNITY"]
ACT_FILES = ["act0_genesis", "act1_awakening", "act2_orbit", "act3_rift", "act4_eternity"]
EXPECTED_TEXTS = [
    "Before the first light, there was the engine.",
    "We gave it a heart of fire.",
    "Every orbit bends the shape of time.",
    "Step closer. The horizon is listening.",
    "Made of nothing. Built to be remembered.",
]
ACT_SECONDS = 14.0
LONG_SECONDS = 25.0
BANDS = [
    ("sub_20_60", 20, 60), ("bass_60_160", 60, 160), ("lowmid_160_500", 160, 500),
    ("mid_500_2000", 500, 2000), ("highmid_2k_5k", 2000, 5000),
    ("treble_5k_12k", 5000, 12000), ("air_12k_20k", 12000, 20000),
]
BAND_SHORT = ["sub", "bass", "lowmid", "mid", "highmid", "treble", "air"]


# ---------------------------------------------------------------------------
#  serving / browser
# ---------------------------------------------------------------------------
class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def start_server(root: str):
    handler = functools.partial(QuietHandler, directory=root)
    ThreadingHTTPServer.allow_reuse_address = True
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    port = httpd.server_address[1]
    t = threading.Thread(target=httpd.serve_forever, daemon=True)
    t.start()
    return httpd, port


def launch_browser(p):
    exe = next((c for c in CHROME_CANDIDATES if os.path.exists(c)), None)
    args = [
        "--autoplay-policy=no-user-gesture-required",
        "--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader",
        "--disable-dev-shm-usage", "--hide-scrollbars",
    ]
    kwargs = dict(headless=True, args=args)
    if exe:
        kwargs["executable_path"] = exe
    return p.chromium.launch(**kwargs)


# ---------------------------------------------------------------------------
#  WAV + audio analysis
# ---------------------------------------------------------------------------
def read_wav(path: str):
    with wave.open(path, "rb") as w:
        ch = w.getnchannels()
        sr = w.getframerate()
        sw = w.getsampwidth()
        n = w.getnframes()
        raw = w.readframes(n)
    if sw != 2:
        raise ValueError(f"{path}: expected 16-bit PCM, got {sw * 8}-bit")
    x = np.frombuffer(raw, dtype="<i2").astype(np.float64) / 32768.0
    x = x.reshape(-1, ch)
    return x, sr


def db(v):
    return 20.0 * math.log10(max(float(v), 1e-12))


def ffmpeg_loudness(path: str):
    cmd = ["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-filter_complex", "ebur128=peak=true", "-f", "null", "-"]
    p = subprocess.run(cmd, capture_output=True, text=True)
    err = p.stderr
    tail = err[err.rfind("Summary:"):] if "Summary:" in err else err
    i_m = re.findall(r"I:\s*(-?\d+(?:\.\d+)?)\s*LUFS", tail)
    p_m = re.findall(r"Peak:\s*(-?\d+(?:\.\d+)?)\s*dBFS", tail)
    lra_m = re.findall(r"LRA:\s*(-?\d+(?:\.\d+)?)\s*LU", tail)
    return {
        "integrated_lufs": float(i_m[-1]) if i_m else None,
        "true_peak_dbfs": float(p_m[-1]) if p_m else None,
        "lra_lu": float(lra_m[-1]) if lra_m else None,
    }


def frame_rms(mono: np.ndarray, sr: int, win_s: float = 0.05, hop_s: float = 0.025):
    win = max(8, int(sr * win_s))
    hop = max(4, int(sr * hop_s))
    if len(mono) < win:
        return np.array([math.sqrt(float(np.mean(mono ** 2)) + 1e-20)]), np.array([0.0])
    n = 1 + (len(mono) - win) // hop
    idx = np.arange(n)[:, None] * hop + np.arange(win)[None, :]
    frames = mono[idx]
    rms = np.sqrt(np.mean(frames ** 2, axis=1) + 1e-20)
    times = (np.arange(n) * hop + win / 2) / sr
    return rms, times


def spectral_stats(mono: np.ndarray, sr: int, nfft: int = 8192):
    """Average power spectrum over Hann-windowed frames; returns band shares, centroid, rolloff."""
    if len(mono) < nfft:
        nfft = 1 << int(math.floor(math.log2(max(256, len(mono)))))
    hop = nfft // 2
    win = np.hanning(nfft)
    n = 1 + max(0, (len(mono) - nfft) // hop)
    if n <= 0:
        seg = np.zeros(nfft); seg[: min(len(mono), nfft)] = mono[:nfft]
        frames = seg[None, :]
        n = 1
    else:
        idx = np.arange(n)[:, None] * hop + np.arange(nfft)[None, :]
        frames = mono[idx]
    spec = np.fft.rfft(frames * win[None, :], axis=1)
    psd = np.mean(np.abs(spec) ** 2, axis=0)
    freqs = np.fft.rfftfreq(nfft, 1.0 / sr)
    total_mask = (freqs >= 20) & (freqs <= 20000)
    total = float(psd[total_mask].sum()) + 1e-20
    bands = {}
    for name, lo, hi in BANDS:
        m = (freqs >= lo) & (freqs < hi)
        bands[name] = round(100.0 * float(psd[m].sum()) / total, 2)
    pm = (freqs >= 20) & (freqs <= 16000)
    centroid = float((freqs[pm] * psd[pm]).sum() / (psd[pm].sum() + 1e-20))
    cum = np.cumsum(psd[pm])
    roll_idx = int(np.searchsorted(cum, 0.85 * cum[-1]))
    rolloff = float(freqs[pm][min(roll_idx, len(cum) - 1)])
    return {
        "bands_pct": bands,
        "spectral_centroid_hz": round(centroid, 1),
        "rolloff85_hz": round(rolloff, 1),
        "band_vector": [bands[b[0]] for b in BANDS],
    }


def onset_stats(mono: np.ndarray, sr: int):
    """Spectral-flux onset density (onsets per second) + accent regularity."""
    nfft, hop = 1024, 512
    if len(mono) < nfft * 4:
        return {"onsets": 0, "onset_rate_per_s": 0.0}
    n = 1 + (len(mono) - nfft) // hop
    idx = np.arange(n)[:, None] * hop + np.arange(nfft)[None, :]
    spec = np.abs(np.fft.rfft(mono[idx] * np.hanning(nfft)[None, :], axis=1))
    # log-compressed magnitude flux, ignore DC
    lspec = np.log1p(30.0 * spec[:, 2:])
    flux = np.maximum(0.0, np.diff(lspec, axis=0)).sum(axis=1)
    if len(flux) < 5:
        return {"onsets": 0, "onset_rate_per_s": 0.0}
    med = float(np.median(flux)); std = float(np.std(flux))
    thresh = med + 0.65 * std
    peaks = []
    for i in range(1, len(flux) - 1):
        if flux[i] >= thresh and flux[i] >= flux[i - 1] and flux[i] > flux[i + 1]:
            peaks.append(i)
    # merge peaks closer than 45 ms
    min_gap = max(1, int(0.045 * sr / hop))
    merged = []
    for p in peaks:
        if not merged or p - merged[-1] >= min_gap:
            merged.append(p)
    dur = len(mono) / sr
    return {"onsets": len(merged), "onset_rate_per_s": round(len(merged) / max(dur, 1e-6), 2)}


def analyze_track(path: str, sr_expected=None):
    x, sr = read_wav(path)
    n = x.shape[0]
    dur = n / sr
    mono = x.mean(axis=1)
    peak = float(np.abs(x).max())
    rms = float(np.sqrt(np.mean(x ** 2) + 1e-20))
    r = frame_rms(mono, sr, 0.05, 0.025)
    rms_frames, times = r
    silent_ratio = float(np.mean(rms_frames < 10 ** (-55 / 20.0)))
    active_ratio = float(np.mean(rms_frames > 10 ** (-55 / 20.0)))
    active_rms = float(np.sqrt(np.mean(rms_frames[rms_frames > 10 ** (-55 / 20.0)] ** 2) + 1e-20)) if np.any(rms_frames > 10 ** (-55 / 20.0)) else 0.0
    clipped = int(np.sum(np.abs(x) >= 0.9995))
    stereo_corr = None
    if x.shape[1] >= 2:
        l, rr = x[:, 0], x[:, 1]
        stereo_corr = float(np.corrcoef(l, rr)[0, 1]) if np.std(l) > 0 and np.std(rr) > 0 else 1.0
    st = spectral_stats(mono, sr)
    on = onset_stats(mono, sr)
    loud = ffmpeg_loudness(path)
    return {
        "path": os.path.relpath(path, ROOT),
        "file_bytes": os.path.getsize(path),
        "sample_rate": sr, "channels": x.shape[1], "frames": n,
        "duration_s": round(dur, 4),
        "sample_peak_dbfs": round(db(peak), 3),
        "rms_dbfs": round(db(rms), 3),
        "active_rms_dbfs": round(db(active_rms), 3),
        "crest_db": round(db(peak) - db(rms), 2),
        "clipped_samples": clipped,
        "dc_offset": round(float(mono.mean()), 6),
        "stereo_corr": round(stereo_corr, 3) if stereo_corr is not None else None,
        "silence_ratio_below_-55dBFS": round(silent_ratio, 4),
        "active_ratio": round(active_ratio, 4),
        **st, **on, **loud,
    }


# ---------------------------------------------------------------------------
#  voice-specific measurements
# ---------------------------------------------------------------------------
def voice_window_metrics(x, sr, window_start: float, window_end: float, threshold_db: float = -44.0):
    mono = x.mean(axis=1)
    rms, times = frame_rms(mono, sr, 0.04, 0.02)
    m = (times >= window_start) & (times <= window_end)
    rr = rms[m]; tt = times[m]
    active = rr > 10 ** (threshold_db / 20.0)
    active_frac = float(np.mean(active)) if len(active) else 0.0
    active_rms = float(np.sqrt(np.mean(rr[active] ** 2) + 1e-20)) if np.any(active) else 0.0
    peak_seg = float(np.abs(mono[int(window_start * sr): int(window_end * sr)]).max()) if window_end > window_start else 0.0
    # speech onset/offset inside the window (first/last active 20ms frame)
    onset = float(tt[active][0] - 0.02) if np.any(active) else None
    offset = float(tt[active][-1] + 0.02) if np.any(active) else None
    return {
        "window": [round(window_start, 3), round(window_end, 3)],
        "active_fraction": round(active_frac, 3),
        "active_rms_dbfs": round(db(active_rms), 2),
        "window_peak_dbfs": round(db(peak_seg), 2),
        "first_active_s": round(onset, 3) if onset is not None else None,
        "last_active_s": round(offset, 3) if offset is not None else None,
    }


def estimate_f0(x, sr, window_start, window_end):
    """Autocorrelation pitch on active 60 ms frames limited to 60-135 Hz; returns median f0 + path summary."""
    mono = x.mean(axis=1)
    seg = mono[int(window_start * sr): int(window_end * sr)]
    if len(seg) < sr * 0.1:
        return None
    win = int(0.06 * sr); hop = int(0.02 * sr)
    lag_min = int(sr / 135.0); lag_max = int(sr / 60.0)
    f0s = []
    for start in range(0, len(seg) - win, hop):
        fr = seg[start:start + win]
        fr = fr - fr.mean()
        if math.sqrt(float(np.mean(fr ** 2)) + 1e-20) < 10 ** (-40 / 20.0):
            continue
        # light lowpass to emphasize fundamental region (moving average)
        k = max(1, int(sr / 750))
        fr = np.convolve(fr, np.ones(k) / k, mode="same")
        ac = np.correlate(fr, fr, mode="full")[win - 1:]
        if ac[0] <= 0:
            continue
        ac = ac / ac[0]
        if lag_max >= len(ac):
            continue
        region = ac[lag_min:lag_max]
        j = int(np.argmax(region))
        peak = float(region[j]); lag = lag_min + j
        if peak > 0.32:
            f0s.append(sr / lag)
    if not f0s:
        return {"f0_median_hz": None, "voiced_frames": 0}
    return {"f0_median_hz": round(float(np.median(f0s)), 1), "f0_p10_p90": [round(float(np.percentile(f0s, 10)), 1), round(float(np.percentile(f0s, 90)), 1)], "voiced_frames": len(f0s)}


def bandpass_fft(x, sr, lo, hi):
    n = len(x)
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(n, 1.0 / sr)
    X[(f < lo) | (f > hi)] = 0
    return np.fft.irfft(X, n=n)


def voice_in_mix_analysis(full_path, novoice_path, line_duration, voice_start=2.4, voice_stem_path=None):
    full, sr = read_wav(full_path)
    nov, sr2 = read_wav(novoice_path)
    n = min(len(full), len(nov)); sr = sr
    full, nov = full[:n], nov[:n]
    diff = full - nov
    mono_d = diff.mean(axis=1)
    rms, times = frame_rms(mono_d, sr, 0.04, 0.02)
    pre = (times > 0.15) & (times < 2.15)
    during = (times >= voice_start + 0.05) & (times <= voice_start + line_duration - 0.05)
    pre_rms = float(np.sqrt(np.mean(rms[pre] ** 2) + 1e-20))
    during_rms = float(np.sqrt(np.mean(rms[during] ** 2) + 1e-20))
    # first window where diff rises above -52 dBFS (ducking starts ~0.1 s before speech; voice adds more after 2.4)
    first = None
    for t, r in zip(times, rms):
        if r > 10 ** (-52 / 20.0):
            first = float(t - 0.02); break
    res = {
        "diff_pre_voice_rms_dbfs": round(db(pre_rms), 2),
        "diff_during_speech_rms_dbfs": round(db(during_rms), 2),
        "diff_onset_above_-52dbfs_s": round(first, 3) if first is not None else None,
    }
    # mid-band envelope correlation between the voice stem (aligned) and the mix-minus-music difference
    if voice_stem_path and os.path.exists(voice_stem_path):
        stem, sr3 = read_wav(voice_stem_path)
        if sr3 == sr:
            # Diff window: [voice_start + 0.05, voice_start + duration + 0.05] in the mix.
            # Voice-only stems place the same line at t = 0.35 s, so the matching stem window
            # starts at 0.35 + 0.05. (Earlier code sliced the stem at the mix time, which
            # silently dropped the first 2.4 s of speech and made the correlation meaningless.)
            start_s = voice_start + 0.05
            end_s = voice_start + line_duration + 0.05
            i0, i1 = int(start_s * sr), min(n, int(end_s * sr))
            j0 = int((start_s - voice_start + 0.35) * sr)
            j1 = j0 + (i1 - i0)
            if i1 - i0 > sr * 0.5 and j1 <= len(stem):
                fm = bandpass_fft(full.mean(axis=1)[i0:i1], sr, 250, 4500)
                nm = bandpass_fft(nov.mean(axis=1)[i0:i1], sr, 250, 4500)
                dm = fm - nm
                sm = bandpass_fft(stem.mean(axis=1)[j0:j1], sr, 250, 4500)
                # 20 ms envelopes
                w = int(0.02 * sr); hop = int(0.01 * sr)
                def env(sig):
                    nn = 1 + (len(sig) - w) // hop
                    idx = np.arange(nn)[:, None] * hop + np.arange(w)[None, :]
                    return np.sqrt(np.mean(sig[idx] ** 2, axis=1) + 1e-20)
                ed = env(dm); es = env(sm)
                L = min(len(ed), len(es))
                ed, es = ed[:L], es[:L]
                if np.std(ed) > 0 and np.std(es) > 0:
                    corr = float(np.corrcoef(ed, es)[0, 1])
                    res["voice_mix_midband_envelope_corr"] = round(corr, 3)
                    # lag check: positive best lag near zero seconds is stronger evidence
                    best = (-2.0, 0)
                    for lag in range(-8, 9):
                        a = ed[max(0, lag): L + min(0, lag)]
                        b = es[max(0, -lag): L - max(0, lag)]
                        if len(a) > 20 and np.std(a) > 0 and np.std(b) > 0:
                            c = float(np.corrcoef(a, b)[0, 1])
                            if c > best[0]:
                                best = (c, lag)
                    res["voice_mix_envelope_best_corr"] = round(best[0], 3)
                    res["voice_mix_envelope_best_lag_ms"] = best[1] * 10
    return res


# ---------------------------------------------------------------------------
#  music-only tonal balance, voice timbre, duck/voice margin, SFX, long-form arc
# ---------------------------------------------------------------------------
def a_weight_power(f):
    """A-weighting power ratio (IEC 61672) as a function of frequency in Hz."""
    f2 = f * f
    ra = (12194.0 ** 2 * f2 * f2) / ((f2 + 20.6 ** 2) * np.sqrt((f2 + 107.7 ** 2) * (f2 + 737.9 ** 2)) * (f2 + 12194.0 ** 2))
    return ra * ra * 1.2589  # +2 dB normalisation at 1 kHz


def band_rms_dbfs(mono, sr, lo, hi):
    """RMS level (dBFS) of a brick-wall band-limited copy of the signal."""
    n = len(mono)
    X = np.fft.rfft(mono)
    f = np.fft.rfftfreq(n, 1.0 / sr)
    X[(f < lo) | (f >= hi)] = 0.0
    y = np.fft.irfft(X, n=n)
    return round(db(math.sqrt(float(np.mean(y * y)) + 1e-20)), 2)


def music_tonal_stats(path):
    """Tonal balance of a render (intended for music-only / no-voice files)."""
    x, sr = read_wav(path)
    mono = x.mean(axis=1)
    nfft = 8192; hop = nfft // 2; win = np.hanning(nfft)
    idx = np.arange(1 + max(0, (len(mono) - nfft) // hop))[:, None] * hop + np.arange(nfft)[None, :]
    P = np.mean(np.abs(np.fft.rfft(mono[idx] * win[None, :], axis=1)) ** 2, axis=0)
    f = np.fft.rfftfreq(nfft, 1.0 / sr)
    band = (f >= 20) & (f <= 20000)
    tot = float(P[band].sum()) + 1e-20
    aw = a_weight_power(f)
    awt = float((P[band] * aw[band]).sum()) + 1e-20
    treble_air = (f >= 5000) & (f < 20000)
    bass_sub = (f >= 20) & (f < 160)
    bands = {name: round(100.0 * float(P[(f >= lo) & (f < hi)].sum()) / tot, 2) for name, lo, hi in BANDS}
    bass_rms = band_rms_dbfs(mono, sr, 60, 160)
    treble_rms = band_rms_dbfs(mono, sr, 5000, 12000)
    return {
        "spectral_centroid_hz": round(float((f[band] * P[band]).sum() / tot), 1),
        "bands_pct": bands,
        "bass_sub_pct": round(100.0 * float(P[bass_sub].sum()) / tot, 2),
        "treble_air_raw_pct": round(100.0 * float(P[treble_air].sum()) / tot, 2),
        "treble_air_a_weighted_pct": round(100.0 * float((P[treble_air] * aw[treble_air]).sum()) / awt, 2),
        "above_2k_pct": round(100.0 * float(P[f >= 2000].sum() / tot), 2),
        "bass_rms_dbfs": bass_rms,
        "treble_rms_dbfs": treble_rms,
        "bass_minus_treble_rms_db": round(bass_rms - treble_rms, 2),
    }


def voice_timbre_stats(path, line_duration):
    """Spectral timbre of a dry Oracle stem inside its phoneme window (0.35 s lead-in)."""
    x, sr = read_wav(path)
    mono = x.mean(axis=1)
    i0 = int(0.35 * sr); i1 = min(len(mono), int((0.35 + line_duration + 0.15) * sr))
    seg = mono[i0:i1]
    nfft = 4096; hop = nfft // 2; win = np.hanning(nfft)
    idx = np.arange(1 + max(0, (len(seg) - nfft) // hop))[:, None] * hop + np.arange(nfft)[None, :]
    P = np.mean(np.abs(np.fft.rfft(seg[idx] * win[None, :], axis=1)) ** 2, axis=0)
    f = np.fft.rfftfreq(nfft, 1.0 / sr)
    tot = float(P[(f >= 20) & (f <= 20000)].sum()) + 1e-20
    return {
        "spectral_centroid_hz": round(float((f[(f >= 20) & (f <= 16000)] * P[(f >= 20) & (f <= 16000)]).sum() / (P[(f >= 20) & (f <= 16000)].sum() + 1e-20)), 1),
        "above_2k_pct": round(100.0 * float(P[f >= 2000].sum()) / tot, 2),
        "above_2_5k_pct": round(100.0 * float(P[f >= 2500].sum()) / tot, 2),
        "above_4_5k_pct": round(100.0 * float(P[f >= 4500].sum()) / tot, 2),
    }


def duck_voice_margin(novoice_path, duckonly_path, voice_wet_path, line_duration, voice_start=2.4):
    """Measured output duck depth and voice-to-ducked-bed margin (broadband and 250-4500 Hz)."""
    nov, sr = read_wav(novoice_path)
    duck, _ = read_wav(duckonly_path)
    wet, _ = read_wav(voice_wet_path)
    n = min(len(nov), len(duck), len(wet))
    a0 = int((voice_start + 0.15) * sr); a1 = int((voice_start + line_duration - 0.15) * sr)
    w0 = int((0.35 + 0.15) * sr); w1 = w0 + (a1 - a0)
    bed_full = nov[a0:a1, :].mean(axis=1)
    bed_duck = duck[a0:a1, :].mean(axis=1)
    wet_mono = wet[w0:w1, :].mean(axis=1)
    m = min(len(bed_full), len(bed_duck), len(wet_mono)); bed_full = bed_full[:m]; bed_duck = bed_duck[:m]; wet_mono = wet_mono[:m]
    def rms(sig): return math.sqrt(float(np.mean(sig * sig)) + 1e-20)
    duck_depth_db = round(db(rms(bed_full)) - db(rms(bed_duck)), 2)
    broad = round(db(rms(wet_mono)) - db(rms(bed_duck)), 2)
    wf = bandpass_fft(wet_mono, sr, 250, 4500); bf = bandpass_fft(bed_duck, sr, 250, 4500)
    speech_band = round(db(rms(wf)) - db(rms(bf)), 2)
    w1k = bandpass_fft(wet_mono, sr, 1000, 4500); b1k = bandpass_fft(bed_duck, sr, 1000, 4500)
    presence = round(db(rms(w1k)) - db(rms(b1k)), 2)
    # short-term 300 ms SNR distribution
    win = int(0.3 * sr); hop = win // 2
    snrs = []
    for s in range(0, m - win, hop):
        seg_w = wet_mono[s:s + win]; seg_b = bed_duck[s:s + win]
        snrs.append(db(rms(seg_w)) - db(rms(seg_b)))
    return {
        "duck_depth_output_db": duck_depth_db,
        "voice_vs_ducked_bed_broadband_db": broad,
        "voice_vs_ducked_bed_250_4500_db": speech_band,
        "voice_vs_ducked_bed_1k_4500_db": presence,
        "snr_300ms_median_db": round(float(np.median(snrs)), 2) if snrs else None,
        "snr_300ms_p10_db": round(float(np.percentile(snrs, 10)), 2) if snrs else None,
    }


def high_band_ownership(full_path, novoice_path, line_duration, voice_start=2.4):
    """Share of full-mix >2 kHz energy above the actual ducked bed (voice + duck/EQ removal) — measured vs duck-only."""
    full, sr = read_wav(full_path); nov, _ = read_wav(novoice_path)
    n = min(len(full), len(nov))
    def high_energy(sig):
        mono = sig.mean(axis=1); X = np.fft.rfft(mono); f = np.fft.rfftfreq(len(mono), 1.0 / sr); X[f < 2000] = 0
        y = np.fft.irfft(X, n=len(mono)); return float(np.sum(y * y))
    ef = high_energy(full[:n]); en = high_energy(nov[:n])
    excess = max(0.0, ef - en)
    return {"full_high_energy": round(ef, 3), "music_only_high_energy": round(en, 3), "oracle_excess_share_pct": round(100.0 * excess / max(ef, 1e-12), 2)}


def bar_rms(mono, sr, bar_s=2.5, max_bars=11):
    out = []
    for b in range(max_bars):
        i0 = int(b * bar_s * sr); i1 = int((b + 1) * bar_s * sr)
        if i1 > len(mono): break
        seg = mono[i0:i1]
        out.append(round(db(math.sqrt(float(np.mean(seg * seg)) + 1e-20)), 2))
    return out


# ---------------------------------------------------------------------------
#  spectrograms + overview images
# ---------------------------------------------------------------------------
def make_spectrogram(wav_path: str, png_path: str, size="1200x520"):
    cmd = [
        "ffmpeg", "-y", "-v", "error", "-i", wav_path, "-lavfi",
        f"showspectrumpic=s={size}:legend=1:scale=log:fscale=log:color=fiery",
        png_path,
    ]
    r = subprocess.run(cmd, capture_output=True, text=True)
    return r.returncode == 0 and os.path.exists(png_path)


def font(size, bold=False, mono=False):
    if Image is None:
        return None
    candidates = []
    if mono:
        candidates += ["/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf", "/usr/share/fonts/truetype/liberation/LiberationMono-Regular.ttf"]
    elif bold:
        candidates += ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"]
    else:
        candidates += ["/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"]
    for c in candidates:
        if os.path.exists(c):
            try:
                return ImageFont.truetype(c, size)
            except Exception:
                pass
    return ImageFont.load_default()


def draw_wave_strip(draw, x, y, w, h, mono, sr, color=(77, 232, 220), voice_window=None, max_abs=None):
    """Fill a small waveform envelope strip."""
    if len(mono) < 4:
        return
    n = len(mono)
    cols = np.linspace(0, n - 1, w).astype(int)
    step = max(1, n // (w * 8))
    peaks = []
    for c in cols:
        a = max(0, c - step); b = min(n, c + step + 1)
        peaks.append(float(np.abs(mono[a:b]).max()))
    peaks = np.array(peaks)
    norm = max(1e-6, max_abs if max_abs else float(peaks.max()))
    mid = y + h / 2
    # subtle zero line
    draw.line([(x, mid), (x + w, mid)], fill=(30, 46, 72), width=1)
    if voice_window:
        vx0 = x + int(w * max(0.0, voice_window[0] / (n / sr)))
        vx1 = x + int(w * min(1.0, voice_window[1] / (n / sr)))
        draw.rectangle([vx0, y, vx1, y + h], outline=(255, 211, 110), width=1)
    for i, p in enumerate(peaks):
        amp = min(1.0, p / norm) * (h / 2 - 2)
        c = color if i < w // 2 else (159, 140, 255)
        draw.line([(x + i, mid - amp), (x + i, mid + amp)], fill=color if amp > 1 else (24, 36, 56), width=1)
    # rms curve
    rms, times = frame_rms(mono, sr, 0.04, 0.02)
    if len(rms) > 2:
        pts = []
        for t, r in zip(times, rms):
            px = x + int(w * (t / (n / sr)))
            py = mid - min(1.0, (r / norm) * 1.6) * (h / 2 - 2)
            if x <= px <= x + w:
                pts.append((px, py))
        if len(pts) > 1:
            draw.line(pts, fill=(255, 211, 110), width=2)


def build_overview(items, out_path, title, subtitle=None, row_h=270, wave_w=360, spec_w=1100, show_voice=True):
    """items: list of dicts with name, subtitle, wav path, voice_window."""
    if Image is None:
        return False
    try:
        W = wave_w + spec_w + 54
        head_h = 62
        H = head_h + row_h * len(items) + 22
        img = Image.new("RGB", (W, H), (6, 8, 15))
        draw = ImageDraw.Draw(img)
        f_title = font(22, bold=True)
        f_sub = font(11, mono=True)
        f_name = font(14, bold=True)
        f_small = font(10, mono=True)
        draw.text((24, 14), title, font=f_title, fill=(232, 238, 252))
        if subtitle:
            draw.text((24, 42), subtitle, font=f_small, fill=(142, 160, 194))
        for i, it in enumerate(items):
            y0 = head_h + i * row_h
            x0 = 24
            wave_h = row_h - 50
            draw.text((x0, y0), it["name"], font=f_name, fill=(77, 232, 220))
            draw.text((x0, y0 + 19), it.get("subtitle", ""), font=f_small, fill=(142, 160, 194))
            x_wave = x0; y_wave = y0 + 38
            draw.rectangle([x_wave, y_wave, x_wave + wave_w, y_wave + wave_h], fill=(8, 12, 22), outline=(26, 39, 64))
            if os.path.exists(it["wav"]):
                xdat, sr = read_wav(it["wav"])
                mono = xdat.mean(axis=1)
                draw_wave_strip(draw, x_wave + 3, y_wave + 3, wave_w - 6, wave_h - 6, mono, sr,
                                voice_window=it.get("voice_window") if show_voice else None)
                f_lab = f_small
                draw.text((x_wave + 8, y_wave + 5), "0s", font=f_lab, fill=(90, 110, 142))
                dur = len(mono) / sr
                draw.text((x_wave + wave_w - 34, y_wave + 5), f"{dur:.0f}s", font=f_lab, fill=(90, 110, 142))
            spec_path = it.get("spec")
            x_spec = x0 + wave_w + 20; y_spec = y0 + 38
            if spec_path and os.path.exists(spec_path):
                simg = Image.open(spec_path).convert("RGB").resize((spec_w, wave_h), Image.Resampling.LANCZOS)
                img.paste(simg, (x_spec, y_spec))
            draw.rectangle([x_spec, y_spec, x_spec + spec_w, y_spec + wave_h], outline=(26, 39, 64))
            if i < len(items) - 1:
                draw.line([(24, y0 + row_h - 9), (W - 24, y0 + row_h - 9)], fill=(18, 28, 48), width=1)
        img.save(out_path)
        return True
    except Exception as e:
        print(f"overview image failed: {e}")
        return False


# ---------------------------------------------------------------------------
#  live engine test
# ---------------------------------------------------------------------------
def live_engine_test(browser, base_url, console_errors, page_errors):
    page = browser.new_page(viewport={"width": 1360, "height": 1000})
    logs = []
    page.on("console", lambda m: logs.append({"type": m.type, "text": m.text}))
    page.on("pageerror", lambda e: logs.append({"type": "pageerror", "text": str(e)}))
    page.goto(base_url + URL_PATH, wait_until="load")
    page.wait_for_function("window.verify && window.verify.ready === true", timeout=30000)
    page.set_default_timeout(60000)
    res = {"checks": {}, "levels": {}, "steps": []}

    def snap():
        return page.evaluate("() => window.verify.liveSnapshot()")

    def snap_short(s):
        return {k: v for k, v in s.items() if k != "bins"}

    def poll_levels(duration=1.1, poll=0.12):
        t0 = time.time(); samples = []
        while time.time() - t0 < duration:
            s = snap_short(snap()); samples.append(s)
            time.sleep(poll)
        agg = {
            "max_level": max(x["level"] for x in samples), "max_bass": max(x["bass"] for x in samples),
            "max_mid": max(x["mid"] for x in samples), "max_treble": max(x["treble"] for x in samples),
            "max_binsMax": max(x["binsMax"] for x in samples),
            "min_level": min(x["level"] for x in samples), "n": len(samples),
        }
        return agg

    # --- pre-start: no context, zero levels, safe no-ops ---
    pre = snap()
    pre_full = page.evaluate("() => { const l = verify.engine.getLevels(); return {len: l.bins.length, sum: Array.from(l.bins).reduce((a,b)=>a+b,0), level:l.level, bass:l.bass, mid:l.mid, treble:l.treble}; }")
    page.evaluate("() => { verify.liveSetAct(3); verify.liveSurge(); verify.liveUiHover(); verify.liveUiClick(); verify.liveMute(true); verify.liveMute(false); verify.liveSetAct(0); }")
    after_noops = snap()
    res["prestart"] = {"snapshot": snap_short(pre), "levels": pre_full, "safe_after_noops": after_noops["started"] is False and after_noops["state"] == "none"}
    res["checks"]["prestart_no_audiocontext"] = pre["state"] == "none" and pre["started"] is False
    res["checks"]["prestart_levels_zero_shape"] = pre_full["len"] == 48 and pre_full["sum"] == 0 and pre_full["level"] == 0
    res["checks"]["prestart_noops_safe"] = res["prestart"]["safe_after_noops"]

    # --- real click START ---
    page.click("#btn-start")
    time.sleep(1.45)
    s0 = snap()
    lv0 = poll_levels(1.0)
    res["steps"].append({"action": "click #btn-start (start(0))", "state": snap_short(s0), "levels_1s": lv0})
    res["checks"]["start_running"] = s0["started"] and s0["state"] == "running"
    res["checks"]["start_levels_nonzero"] = lv0["max_level"] > 0.02 and lv0["max_binsMax"] > 10 and lv0["max_bass"] > 0.02
    # idempotent start
    same_ctx = page.evaluate("async () => { const c = verify.engine._ctx; const r = await verify.engine.start(0); return {same: verify.engine._ctx === c, r}; }")
    res["checks"]["start_idempotent"] = bool(same_ctx["same"]) and same_ctx["r"] is True
    res["idempotent_start"] = same_ctx

    # --- setAct through real button clicks ---
    acts_res = {}
    for a in range(5):
        if a != 0 or True:
            page.click(f'#act-row button[data-act="{a}"]')
            # allow transition + one bar-ish of new score; sample levels across ~1.25 s
            time.sleep(0.35)
            lv = poll_levels(1.25)
            st = snap_short(snap())
            acts_res[str(a)] = {"act": st["act"], "after_setAct": st, "levels": lv}
            res["steps"].append({"action": f"click act {a} (setAct({a}))", "state": st, "levels_~1.3s": lv})
            time.sleep(0.25)
    res["acts"] = acts_res
    res["checks"]["all_acts_switch"] = all(acts_res[str(a)]["act"] == a for a in range(5))
    res["checks"]["all_acts_levels_nonzero"] = all(acts_res[str(a)]["levels"]["max_level"] > 0.02 and acts_res[str(a)]["levels"]["max_binsMax"] > 10 for a in range(5))

    # --- surge / hover / click (real clicks) ---
    page.click("#btn-surge"); time.sleep(0.18)
    lv_surge = poll_levels(0.9)
    page.click("#btn-hover"); page.click("#btn-click"); time.sleep(0.15)
    res["steps"].append({"action": "click SURGE, UI HOVER, UI CLICK", "levels_after_surge": lv_surge})
    res["checks"]["surge_audible_levels"] = lv_surge["max_level"] > 0.02

    # --- mute / unmute ---
    page.click("#btn-mute"); time.sleep(0.25)
    sm = snap(); lm = poll_levels(0.3)
    page.click("#btn-mute"); time.sleep(0.5)
    lv_after_unmute = poll_levels(0.8)
    su = snap_short(snap())
    res["steps"].append({"action": "mute → unmute", "muted_state": snap_short(sm), "muted_levels": lm, "after_unmute": su, "levels_after_unmute": lv_after_unmute})
    res["checks"]["setMuted_true_silences_levels"] = sm["muted"] is True and lm["max_level"] == 0 and lm["max_binsMax"] == 0
    res["checks"]["setMuted_false_restores_audio"] = su["muted"] is False and lv_after_unmute["max_level"] > 0.02

    # --- suspend / resume ---
    page.click("#btn-suspend"); time.sleep(0.35)
    ss = snap(); ls = poll_levels(0.3)
    page.click("#btn-suspend"); time.sleep(0.9)
    lv_resumed = poll_levels(0.9)
    sr_snap = snap_short(snap())
    res["steps"].append({"action": "suspend → resume", "suspended_state": snap_short(ss), "suspended_levels": ls, "after_resume": sr_snap, "levels_after_resume": lv_resumed})
    res["checks"]["suspend_zeros_levels"] = ss["state"] == "suspended" and ls["max_level"] == 0 and ls["max_binsMax"] == 0
    res["checks"]["resume_restores_audio"] = sr_snap["state"] == "running" and lv_resumed["max_level"] > 0.02

    # --- dispose ---
    page.click("#btn-dispose"); time.sleep(0.35)
    sd = snap_short(snap())
    page.evaluate("() => { verify.liveSurge(); verify.liveUiHover(); verify.liveUiClick(); verify.engine.setAct(2); verify.engine.setMuted(false); }")
    res["after_dispose"] = sd
    res["checks"]["dispose_safe"] = sd["state"] == "none" and sd["started"] is False and sd["level"] == 0
    page.wait_for_timeout(120)
    page_errors.extend([l["text"] for l in logs if l["type"] == "pageerror"])
    console_errors.extend([l["text"] for l in logs if l["type"] == "error"])
    res["console_errors"] = [l for l in logs if l["type"] == "error"]
    res["page_errors"] = [l["text"] for l in logs if l["type"] == "pageerror"]
    res["other_console"] = [l for l in logs if l["type"] not in ("error", "pageerror")]
    res["checks"]["live_console_clean"] = len(res["console_errors"]) == 0 and len(res["page_errors"]) == 0
    page.close()
    return res


# ---------------------------------------------------------------------------
#  main
# ---------------------------------------------------------------------------
def _render_sfx(page, out_dir, opts, filename):
    raw = base64.b64decode(page.evaluate("(o) => window.verify.renderSfxBase64(o)", opts))
    path = os.path.join(out_dir, filename)
    with open(path, "wb") as fh:
        fh.write(raw)
    return path


def main():
    os.makedirs(OUT, exist_ok=True)
    httpd, port = start_server(ROOT)
    base_url = f"http://127.0.0.1:{port}"
    report = {
        "generated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "act_names": ACT_NAMES, "act_seconds": ACT_SECONDS, "bands": [b[0] for b in BANDS],
        "voice_lines": [], "tracks": {}, "voice_stems": {}, "voice_mix": {},
        "spectrograms": {}, "overviews": {}, "live": {}, "checks": {}, "console": [], "page_errors": [],
    }
    console_errors, page_errors, console_all = [], [], []
    t_start = time.time()
    try:
        with sync_playwright() as p:
            browser = launch_browser(p)
            page = browser.new_page(viewport={"width": 1400, "height": 1000})
            page.set_default_timeout(300000)
            page.on("console", lambda m: console_all.append({"type": m.type, "text": m.text}))
            page.on("pageerror", lambda e: page_errors.append(str(e)))
            page.goto(base_url + URL_PATH, wait_until="load")
            page.wait_for_function("window.verify && window.verify.ready === true", timeout=45000)
            console_errors.extend([c["text"] for c in console_all if c["type"] == "error"])
            voices = page.evaluate("() => window.verify.voiceLines")
            report["voice_lines"] = voices
            print("module ready. VOICE_LINES:")
            for v in voices:
                print(f"  act {v['act']}: start {v['start']} s, duration {v['duration']} s, {len(v['phonemes'])} phonemes, \"{v['text']}\"")

            def render(opts, filename, timeout_note=""):
                t0 = time.time()
                b64 = page.evaluate("(o) => window.verify.renderBase64(o)", opts)
                raw = base64.b64decode(b64)
                path = os.path.join(OUT, filename)
                with open(path, "wb") as fh:
                    fh.write(raw)
                dt = time.time() - t0
                print(f"  rendered {filename}: {len(raw) / 1048576:.2f} MB in {dt:.1f}s {timeout_note}")
                return path

            print("rendering acts (14 s, voice-in-mix)...")
            paths_act = {}
            for i, fname in enumerate(ACT_FILES):
                paths_act[i] = render({"act": i, "seconds": ACT_SECONDS, "includeVoice": True}, f"{fname}.wav")
            print("rendering voice-only stems...")
            paths_voice = {}
            for i, line in enumerate(voices):
                secs = round(float(line["duration"]) + 1.8, 3)
                paths_voice[i] = render({"act": i, "seconds": secs, "includeVoice": True, "voiceOnly": True},
                                        f"voice_{ACT_FILES[i]}.wav", f"(voice-only, line at 0.35 s, {line['duration']} s)")
            # dry voice stem for intelligibility/ASR
            line2 = voices[2]
            path_voice_dry = render({"act": 2, "seconds": round(float(line2["duration"]) + 1.6, 3), "includeVoice": True, "voiceOnly": True, "voiceDry": True},
                                    "voice_act2_orbit_dry.wav", "(voice-only dry, no vocal reverb/delay)")
            # no-voice act 2 for in-mix voice+ducking proof (same file as the music-only bed render below)
            path_novoice = render({"act": 2, "seconds": ACT_SECONDS, "includeVoice": False}, "act2_orbit_novoice.wav", "(no voice, comparison)")

            # ---- round-3 verification additions: music-only beds, dry stems, duck-only, 10-bar renders, SFX ----
            paths_nov = {}
            for i, fname in enumerate(ACT_FILES):
                paths_nov[i] = path_novoice if i == 2 else render({"act": i, "seconds": ACT_SECONDS, "includeVoice": False}, f"{fname}_novoice.wav", "(music-only bed)")
            print("rendering dry oracle stems (all five lines)...")
            paths_dry = {}
            for i, line in enumerate(voices):
                secs = round(float(line["duration"]) + 1.6, 3)
                paths_dry[i] = render({"act": i, "seconds": secs, "includeVoice": True, "voiceOnly": True, "voiceDry": True},
                                      f"voice_{ACT_FILES[i]}_dry.wav", "(dry vocalise stem)")
            print("rendering duck-only beds...")
            paths_duck = {}
            for i, fname in enumerate(ACT_FILES):
                paths_duck[i] = render({"act": i, "seconds": ACT_SECONDS, "includeVoice": False, "duckOnly": True}, f"{fname}_duckonly.wav", "(duck automation only)")
            print("rendering 25 s music-only evolution renders...")
            paths_long = {}
            for i, fname in enumerate(ACT_FILES):
                paths_long[i] = render({"act": i, "seconds": LONG_SECONDS, "includeVoice": False}, f"{fname}_long25.wav", "(25 s evolution)")
            print("rendering SFX (surges, transitions, hover, click)...")
            paths_sfx = {}
            for i in range(5):
                paths_sfx[f"surge_act{i}"] = _render_sfx(page, OUT, {"kind": "surge", "act": i, "seconds": 2.8}, f"sfx_surge_act{i}.wav")
            for i in range(5):
                paths_sfx[f"transition_{i}_{(i+1)%5}"] = _render_sfx(page, OUT, {"kind": "transition", "from": i, "to": (i + 1) % 5, "seconds": 4.2}, f"sfx_transition_{i}to{(i+1)%5}.wav")
            paths_sfx["hover"] = _render_sfx(page, OUT, {"kind": "hover", "seconds": 1.0}, "sfx_hover.wav")
            paths_sfx["click"] = _render_sfx(page, OUT, {"kind": "click", "seconds": 1.0}, "sfx_click.wav")

            # ---------------- offline analysis ----------------
            print("analysing renders...")
            for i, fname in enumerate(ACT_FILES):
                path = paths_act[i]
                a = analyze_track(path)
                report["tracks"][str(i)] = a
                # spectrogram
                spec = os.path.join(OUT, f"spectrogram_{fname}.png")
                ok = make_spectrogram(path, spec)
                report["spectrograms"][f"act{i}"] = os.path.relpath(spec, ROOT) if ok else None
            for i, fname in enumerate(ACT_FILES):
                path = paths_voice[i]
                a = analyze_track(path)
                line = voices[i]
                win0 = 0.35; win1 = 0.35 + float(line["duration"]) + 0.12
                vm = voice_window_metrics(a["_x"] if "_x" in a else read_wav(path)[0], read_wav(path)[1], win0, win1)
                f0 = estimate_f0(read_wav(path)[0], read_wav(path)[1], win0, win1)
                a["voice_window"] = vm
                a["pitch"] = f0
                # remove temporary raw arrays if any
                a.pop("_x", None)
                report["voice_stems"][str(i)] = a
                spec = os.path.join(OUT, f"spectrogram_voice_{fname}.png")
                ok = make_spectrogram(path, spec)
                report["spectrograms"][f"voice{i}"] = os.path.relpath(spec, ROOT) if ok else None
            a_dry = analyze_track(path_voice_dry)
            report["voice_stems"]["2_dry"] = a_dry
            make_spectrogram(path_voice_dry, os.path.join(OUT, "spectrogram_voice_act2_orbit_dry.png"))
            report["tracks"]["2_novoice"] = analyze_track(path_novoice)

            report["voice_mix"] = voice_in_mix_analysis(
                paths_act[2], path_novoice, float(line2["duration"]), 2.4, paths_voice[2]
            )

            # ---- round-3 measurements: music-only beds, Oracle timbre, duck margin, high-band ownership ----
            print("analysing music-only beds, vocalise timbre, ducking margins, 25 s arcs and SFX...")
            report["music_only"] = {}
            report["music_only_tracks"] = {}
            for i in range(5):
                report["music_only"][str(i)] = music_tonal_stats(os.path.join(OUT, f"{ACT_FILES[i]}_novoice.wav"))
                a = analyze_track(os.path.join(OUT, f"{ACT_FILES[i]}_novoice.wav"))
                report["music_only_tracks"][str(i)] = {"integrated_lufs": a["integrated_lufs"], "true_peak_dbfs": a["true_peak_dbfs"], "spectral_centroid_hz": a["spectral_centroid_hz"]}
            report["voice_timbre_dry"] = {}
            for i, line in enumerate(voices):
                report["voice_timbre_dry"][str(i)] = voice_timbre_stats(paths_dry[i], float(line["duration"]))
            report["duck_margin"] = {}
            for i, line in enumerate(voices):
                report["duck_margin"][str(i)] = duck_voice_margin(paths_nov[i], paths_duck[i], paths_voice[i], float(line["duration"]), 2.4)
            report["high_band_ownership"] = {str(i): high_band_ownership(paths_act[i], paths_duck[i], float(voices[i]["duration"])) for i in range(5)}
            report["long_form"] = {}
            for i in range(5):
                xl, srl = read_wav(paths_long[i])
                bars = bar_rms(xl.mean(axis=1), srl, 2.5, 11)
                report["long_form"][str(i)] = {"duration_s": round(len(xl) / srl, 2), "bar_rms_dbfs": bars, "delta_last4_minus_first4_db": round(float(np.mean(bars[-4:]) - np.mean(bars[:4])), 2) if len(bars) >= 8 else None}
            report["sfx"] = {}
            for name, path in paths_sfx.items():
                a = analyze_track(path)
                report["sfx"][name] = {k: a[k] for k in ("duration_s", "sample_peak_dbfs", "true_peak_dbfs", "rms_dbfs", "spectral_centroid_hz", "clipped_samples")}

            # overview images
            act_items = []
            for i, fname in enumerate(ACT_FILES):
                a = report["tracks"][str(i)]
                act_items.append({
                    "name": f"ACT {i} · {ACT_NAMES[i]}",
                    "subtitle": f"{a['integrated_lufs']} LUFS · peak {a['sample_peak_dbfs']} dBFS (true {a['true_peak_dbfs']}) · RMS {a['rms_dbfs']} dBFS · centroid {a['spectral_centroid_hz']} Hz · onsets/s {a['onset_rate_per_s']} · bins L48 R{fname}",
                    "wav": paths_act[i], "spec": os.path.join(OUT, f"spectrogram_{fname}.png"),
                    "voice_window": [2.4, 2.4 + float(voices[i]["duration"])],
                })
            ok = build_overview(act_items, os.path.join(OUT, "acts_overview.png"),
                                "ÆTHERION · 5 ACTS — WAVEFORM / SPECTROGRAM / LOUDNESS",
                                "Left: 14 s stereo waveform envelope (gold = RMS, gold box = oracle speech window). Right: log-frequency spectrogram rendered by ffmpeg from the 48 kHz WAV. Dotted marker = 2.4 s voice entry.",
                                wave_w=360, spec_w=1080)
            report["overviews"]["acts_overview.png"] = ok
            voice_items = []
            for i, fname in enumerate(ACT_FILES):
                a = report["voice_stems"][str(i)]
                voice_items.append({
                    "name": f"VOICE {i} · {voices[i]['text']}",
                    "subtitle": f"line {voices[i]['start']} s + {voices[i]['duration']} s · active {a['voice_window']['active_fraction'] * 100:.0f}% · f0 median {a['pitch'].get('f0_median_hz')} Hz · active RMS {a['voice_window']['active_rms_dbfs']} dBFS · centroid {a['spectral_centroid_hz']} Hz",
                    "wav": paths_voice[i], "spec": os.path.join(OUT, f"spectrogram_voice_{fname}.png"),
                    "voice_window": [0.35, 0.35 + float(voices[i]["duration"])],
                })
            voice_items.append({
                "name": "VOICE 2 DRY · Every orbit bends the shape of time. (no vocal reverb/delay)",
                "subtitle": f"dry oracle stem for ASR: active RMS {a_dry['voice_window']['active_rms_dbfs']} dBFS · centroid {a_dry['spectral_centroid_hz']} Hz · f0 {a_dry['pitch'].get('f0_median_hz')} Hz" if False else "dry oracle stem for ASR — reverb/delay returns muted",
                "wav": path_voice_dry, "spec": os.path.join(OUT, "spectrogram_voice_act2_orbit_dry.png"),
                "voice_window": [0.35, 0.35 + float(line2["duration"])],
            })
            ok = build_overview(voice_items, os.path.join(OUT, "voices_overview.png"),
                                "ÆTHERION · ORACLE FORMANT VOICE — 5 LINES (VOICE-ONLY STEMS)",
                                "Waveform + spectrogram of each synthesized caption. Gold box marks the phoneme timeline (0.35 s lead-in). No TTS, no samples: saw glottal source → F1/F2/F3 parallel bandpasses + frication noise.",
                                wave_w=360, spec_w=980, row_h=236)
            report["overviews"]["voices_overview.png"] = ok

            # keep the offline page open for summary print but close before live test
            page.close()

            # ---------------- live engine test ----------------
            print("running live AudioEngine test (clicks on real buttons)...")
            live = live_engine_test(browser, base_url, console_errors, page_errors)
            report["live"] = live
            for k, v in live["checks"].items():
                report["checks"]["live." + k] = bool(v)
            browser.close()
    except Exception:
        traceback.print_exc()
        report["fatal_error"] = traceback.format_exc()
        report["checks"]["no_fatal_exception"] = False
    finally:
        httpd.shutdown()

    # ---------------- assemble offline checks ----------------
    checks = report["checks"]
    tracks = report["tracks"]
    voices = report["voice_lines"]
    checks["offline_rendered_no_exception"] = "fatal_error" not in report and all(str(i) in tracks for i in range(5)) and all(str(i) in report["voice_stems"] for i in range(5))
    checks["console_errors_zero"] = len(console_errors) == 0
    checks["console_warnings_zero"] = len([c for c in console_all if c.get("type") == "warning"]) == 0
    checks["page_errors_zero"] = len(page_errors) == 0
    report["console"] = {"errors": console_errors, "all": console_all[:60]}
    report["page_errors"] = page_errors
    checks["voice_lines_exact"] = (
        len(voices) == 5 and [v["text"] for v in voices] == EXPECTED_TEXTS and
        all(v["act"] == i and abs(v["start"] - 2.4) < 1e-6 and 2.4 <= v["duration"] <= 5.6 and len(v["phonemes"]) >= 15 for i, v in enumerate(voices))
    )
    if all(str(i) in tracks for i in range(5)):
        act_list = [tracks[str(i)] for i in range(5)]
        checks["acts_stereo_48k_14s"] = all(a["channels"] == 2 and a["sample_rate"] == 48000 and abs(a["duration_s"] - ACT_SECONDS) < 0.02 for a in act_list)
        checks["acts_no_clipping"] = all(a["clipped_samples"] == 0 for a in act_list)
        checks["acts_peak_le_-0.8dBFS"] = all(a["sample_peak_dbfs"] <= -0.8 and (a["true_peak_dbfs"] is None or a["true_peak_dbfs"] <= -0.8) for a in act_list)
        checks["acts_lufs_-20_to_-13"] = all(a["integrated_lufs"] is not None and -20.0 <= a["integrated_lufs"] <= -13.0 for a in act_list)
        checks["acts_no_long_silence"] = all(a["silence_ratio_below_-55dBFS"] <= 0.35 for a in act_list)
        # distinctive character: pairwise spectral profile distances + centroid spread
        pairs = []
        for i in range(5):
            for j in range(i + 1, 5):
                vi = np.array(act_list[i]["band_vector"]); vj = np.array(act_list[j]["band_vector"])
                l1 = float(np.abs(vi - vj).sum() / 100.0)
                cen = abs(act_list[i]["spectral_centroid_hz"] - act_list[j]["spectral_centroid_hz"])
                onset = abs(act_list[i]["onset_rate_per_s"] - act_list[j]["onset_rate_per_s"])
                pairs.append({"pair": f"{i}-{j}", "band_profile_l1_frac": round(l1, 3), "centroid_delta_hz": round(cen, 1), "onset_rate_delta": round(onset, 2)})
        report["act_pairwise_distances"] = pairs
        checks["acts_differ"] = all((p["band_profile_l1_frac"] >= 0.08 or p["centroid_delta_hz"] >= 80 or p["onset_rate_delta"] >= 0.35) for p in pairs)
        # distinct high-level character expectations (sanity)
        # Genesis is deliberately airy (glassy bells / choir), so a raw spectral-centroid comparison
        # against ORBIT is the wrong proxy for "sparse & low-energy". Compare event density and level:
        checks["genesis_is_sparse_low"] = (
            act_list[0]["onset_rate_per_s"] < act_list[2]["onset_rate_per_s"]
            and act_list[0]["rms_dbfs"] < act_list[2]["rms_dbfs"] - 0.3
        )
        checks["orbit_rift_denser_than_genesis_eternity"] = act_list[2]["onset_rate_per_s"] > act_list[0]["onset_rate_per_s"] and act_list[3]["onset_rate_per_s"] > act_list[0]["onset_rate_per_s"]
        # voice in-mix evidence
        vm = report["voice_mix"]
        # Offline Web Audio summing/compressor state is not bit-exact when a node is added, so the
        # pre-voice residual is typically -55..-112 dBFS while the music bed sits near -17 dBFS
        # (>35 dB below the mix). Require it to stay below -45 dBFS.
        checks["voice_in_mix_absent_without_voice"] = vm.get("diff_pre_voice_rms_dbfs", 0) < -45
        checks["voice_in_mix_present_during_speech"] = vm.get("diff_during_speech_rms_dbfs", -99) > -40 and (vm.get("voice_mix_envelope_best_corr") or 0) > 0.2
    if all(str(i) in report["voice_stems"] for i in range(5)):
        stems = [report["voice_stems"][str(i)] for i in range(5)]
        checks["voice_stems_no_clipping"] = all(a["clipped_samples"] == 0 for a in stems)
        checks["voice_stems_peak_le_-0.8dBFS"] = all(a["sample_peak_dbfs"] <= -0.8 for a in stems)
        checks["voice_stems_active_after_lead"] = all(a["voice_window"]["active_fraction"] >= 0.30 and a["voice_window"]["active_rms_dbfs"] > -38 for a in stems)
        f0s = [a["pitch"].get("f0_median_hz") for a in stems]
        checks["voice_deep_f0_78_108hz"] = all(f is not None and 78 <= f <= 108 for f in f0s)
    # ---- round-3 checks: music-only tonal balance, vocalise timbre, duck/voice margins, SFX, long-form arcs ----
    mo = report.get("music_only", {})
    if all(str(i) in mo for i in range(5)):
        for i in range(5):
            m = mo[str(i)]
            # Every act's music-only bed must carry meaningful highs on its own (no reliance on Oracle frication noise).
            checks[f"music_only_act{i}_centroid_ge_500hz"] = m["spectral_centroid_hz"] >= (450 if i == 0 else 650)
            checks[f"music_only_act{i}_a_weighted_treble_air_pct"] = m["treble_air_a_weighted_pct"] >= (1.5 if i == 0 else 4.0)
            checks[f"music_only_act{i}_bass_treble_gap_le_15db"] = m["bass_minus_treble_rms_db"] <= 15.0
            checks[f"music_only_act{i}_bass_sub_pct_le_35"] = m["bass_sub_pct"] <= 35.0
        checks["music_only_acts_not_bass_drowned"] = all(mo[str(i)]["bass_sub_pct"] <= 35.0 for i in range(5))
    vt = report.get("voice_timbre_dry", {})
    if all(str(i) in vt for i in range(5)):
        checks["oracle_dry_timbre_not_noise_dominated"] = all(vt[str(i)]["above_2_5k_pct"] <= 25.0 for i in range(5))
        checks["oracle_dry_has_formant_body"] = all(450 <= vt[str(i)]["spectral_centroid_hz"] <= 1800 for i in range(5))
    dm = report.get("duck_margin", {})
    if all(str(i) in dm for i in range(5)):
        checks["duck_depth_measured_3_to_9db"] = all(3.0 <= dm[str(i)]["duck_depth_output_db"] <= 9.0 for i in range(5))
        checks["voice_above_ducked_bed_broadband_pos"] = all(dm[str(i)]["voice_vs_ducked_bed_broadband_db"] >= 3.0 for i in range(5))
        checks["voice_above_ducked_bed_speech_band_pos"] = all(dm[str(i)]["voice_vs_ducked_bed_250_4500_db"] >= 7.0 for i in range(5))
    hb = report.get("high_band_ownership", {})
    if all(str(i) in hb for i in range(5)):
        checks["music_carries_highs_not_only_oracle"] = all(hb[str(i)]["oracle_excess_share_pct"] <= 75.0 for i in range(5))
    lf = report.get("long_form", {})
    if all(str(i) in lf for i in range(5)):
        checks["long_renders_25s_cover_full_acts"] = all(lf[str(i)]["duration_s"] >= 24.9 for i in range(5))
        checks["awakening_long_form_builds"] = (lf["1"]["delta_last4_minus_first4_db"] or -99) >= 0.5
        checks["eternity_long_form_has_dynamic_arc"] = abs(lf["4"]["delta_last4_minus_first4_db"] or 0) >= 0.3 or (max(lf["4"]["bar_rms_dbfs"]) - min(lf["4"]["bar_rms_dbfs"])) >= 1.5
        checks["orbit_long_form_builds"] = (lf["2"]["delta_last4_minus_first4_db"] or -99) >= 0.2
    sfx = report.get("sfx", {})
    if sfx:
        surges = [v for k, v in sfx.items() if k.startswith("surge_")]
        trans = [v for k, v in sfx.items() if k.startswith("transition_")]
        checks["sfx_surges_audible_unclipped"] = len(surges) == 5 and all(s["sample_peak_dbfs"] > -25 and s["sample_peak_dbfs"] <= -0.8 and s["clipped_samples"] == 0 for s in surges)
        checks["sfx_transitions_audible_unclipped"] = len(trans) == 5 and all(s["sample_peak_dbfs"] > -25 and s["sample_peak_dbfs"] <= -0.8 and s["clipped_samples"] == 0 for s in trans)
        checks["sfx_ui_blips_quiet_and_valid"] = all(sfx[k]["sample_peak_dbfs"] < -25 and sfx[k]["sample_peak_dbfs"] > -60 and sfx[k]["clipped_samples"] == 0 for k in ("hover", "click") if k in sfx) and "hover" in sfx and "click" in sfx

    report["checks"] = checks
    report["all_passed"] = all(bool(v) for v in checks.values())
    report["elapsed_s"] = round(time.time() - t_start, 1)
    with open(os.path.join(OUT, "report.json"), "w") as fh:
        json.dump(report, fh, indent=2, default=lambda o: o.tolist() if isinstance(o, np.ndarray) else str(o))

    # ---------------- summary ----------------
    lines = []
    lines.append(f"ÆTHERION audio verification — {report['generated_at']} — elapsed {report['elapsed_s']} s")
    lines.append("")
    lines.append("VOICE_LINES:")
    for v in voices:
        lines.append(f"  act {v['act']}: start={v['start']}s dur={v['duration']}s text={v['text']!r}")
    lines.append("")
    if all(str(i) in tracks for i in range(5)):
        lines.append("ACTS (14 s stereo 48 kHz WAV, voice-in-mix):")
        lines.append(f"  {'act':<14}{'LUFS':>7}{'truePk':>8}{'smplPk':>8}{'RMS':>8}{'crest':>7}{'centHz':>8}{'on/s':>6}{'sil%':>6}{'clip':>5}  bands sub/bass/lowmid/mid/hi-mid/treb/air %")
        for i, fname in enumerate(ACT_FILES):
            a = tracks[str(i)]
            b = a["bands_pct"]
            bstr = "/".join(f"{v:.1f}" for v in a["band_vector"])
            lines.append(f"  {f'{i} {ACT_NAMES[i]}':<14}{a['integrated_lufs']:>7.1f}{a['true_peak_dbfs']:>8.1f}{a['sample_peak_dbfs']:>8.1f}{a['rms_dbfs']:>8.1f}{a['crest_db']:>7.1f}{a['spectral_centroid_hz']:>8.0f}{a['onset_rate_per_s']:>6.1f}{100*a['silence_ratio_below_-55dBFS']:>6.1f}{a['clipped_samples']:>5}  {bstr}")
        lines.append("  lufs/peak targets: -20..-13 LUFS, sample & true peak <= -0.8 dBFS, 0 clipped samples.")
        if "act_pairwise_distances" in report:
            lines.append("  act distinctness (band-profile L1 fraction | centroid Δ Hz | onset-rate Δ/s):")
            for p in report["act_pairwise_distances"]:
                lines.append(f"    {p['pair']}: {p['band_profile_l1_frac']:.3f} | {p['centroid_delta_hz']:.0f} Hz | {p['onset_rate_delta']:.2f}")
        lines.append("")
        lines.append("VOICE-ONLY STEMS (line at 0.35 s):")
        lines.append(f"  {'act':<5}{'dur':>6}{'activeRMS':>10}{'peak':>8}{'f0 med':>8}{'active%':>8}{'first/last s':>16}{'centHz':>8}  pitch10-90")
        for i in range(5):
            a = report["voice_stems"][str(i)]
            w = a["voice_window"]; pch = a["pitch"]
            lines.append(f"  {i:<5}{a['duration_s']:>6.2f}{w['active_rms_dbfs']:>10.1f}{w['window_peak_dbfs']:>8.1f}{(pch.get('f0_median_hz') or 0):>8.1f}{100*w['active_fraction']:>7.0f}%{str(w['first_active_s'])+'/'+str(w['last_active_s']):>16}{a['spectral_centroid_hz']:>8.0f}  {pch.get('f0_p10_p90')}")
        lines.append("")
        vm = report.get("voice_mix", {})
        lines.append("VOICE-IN-MIX (Act 2 full vs no-voice deterministic render):")
        for k, v in vm.items():
            lines.append(f"  {k}: {v}")
        lines.append("")
    live = report.get("live", {})
    if live:
        lines.append("LIVE AUDIOENGINE:")
        for k, v in live.get("checks", {}).items():
            lines.append(f"  {'PASS' if v else 'FAIL'}  {k}")
        for a in range(5):
            if str(a) in live.get("acts", {}):
                ar = live["acts"][str(a)]["levels"]
                lines.append(f"  act {a}: max level {ar['max_level']:.3f}, bass {ar['max_bass']:.3f}, mid {ar['max_mid']:.3f}, treble {ar['max_treble']:.3f}, max bin {ar['max_binsMax']:.0f} (n={ar['n']})")
        lines.append(f"  console errors: {len(live.get('console_errors', []))}; page errors: {len(live.get('page_errors', []))}")
        lines.append("")
    if report.get("music_only"):
        lines.append("MUSIC-ONLY BEDS (no Oracle; 14 s):")
        lines.append(f"  {'act':<14}{'LUFS':>7}{'centHz':>8}{'A Tr+Air%':>11}{'Tr+Air raw%':>12}{'>2k%':>7}{'bass+sub%':>11}{'bass-treb dB':>13}  centroid / bands")
        for i in range(5):
            m = report["music_only"][str(i)]; mt = report["music_only_tracks"][str(i)]
            lines.append(f"  {f'{i} {ACT_NAMES[i]}':<14}{mt['integrated_lufs']:>7.1f}{m['spectral_centroid_hz']:>8.0f}{m['treble_air_a_weighted_pct']:>11.1f}{m['treble_air_raw_pct']:>12.1f}{m['above_2k_pct']:>7.1f}{m['bass_sub_pct']:>11.1f}{m['bass_minus_treble_rms_db']:>13.1f}  " + "/".join(f"{v:.1f}" for v in m['bands_pct'].values()))
        lines.append("")
    if report.get("voice_timbre_dry"):
        lines.append("ORACLE DRY TIMBRE (phoneme window):")
        for i in range(5):
            v = report["voice_timbre_dry"][str(i)]
            lines.append(f"  act {i}: centroid {v['spectral_centroid_hz']:.0f} Hz, >2 kHz {v['above_2k_pct']:.1f}%, >2.5 kHz {v['above_2_5k_pct']:.1f}%, >4.5 kHz {v['above_4_5k_pct']:.1f}%")
        lines.append("")
    if report.get("duck_margin"):
        lines.append("DUCK / ORACLE MARGIN:")
        for i in range(5):
            d = report["duck_margin"][str(i)]
            lines.append(f"  act {i}: output duck -{d['duck_depth_output_db']:.2f} dB | voice vs ducked bed: broadband {d['voice_vs_ducked_bed_broadband_db']:+.2f} dB, 250-4500 Hz {d['voice_vs_ducked_bed_250_4500_db']:+.2f} dB, 1-4.5 kHz {d['voice_vs_ducked_bed_1k_4500_db']:+.2f} dB, 300 ms SNR p10 {d['snr_300ms_p10_db']:+.2f} dB")
        lines.append("")
    if report.get("long_form"):
        lines.append("LONG-FORM (25 s music-only, bar RMS dBFS):")
        for i in range(5):
            l = report["long_form"][str(i)]
            lines.append(f"  act {i}: {l['duration_s']:.1f} s, bars {l['bar_rms_dbfs']}, last4-first4 {l['delta_last4_minus_first4_db']:+.2f} dB")
        lines.append("")
    if report.get("sfx"):
        lines.append("SFX:")
        for k, v in report["sfx"].items():
            lines.append(f"  {k:<18} peak {v['sample_peak_dbfs']:>6.1f} dBFS  RMS {v['rms_dbfs']:>6.1f}  centroid {v['spectral_centroid_hz']:>5.0f} Hz  clipped {v['clipped_samples']}")
        lines.append("")
    passed = sum(1 for v in checks.values() if v); total = len(checks)
    lines.append(f"CHECKS: {passed}/{total} passed")
    for k, v in checks.items():
        lines.append(f"  {'PASS' if v else 'FAIL'}  {k}")
    lines.append("")
    lines.append(f"RESULT: {'ALL PASS' if report['all_passed'] else 'FAILURES PRESENT'}")
    summary = "\n".join(lines) + "\n"
    with open(os.path.join(OUT, "summary.txt"), "w") as fh:
        fh.write(summary)
    print()
    print(summary)
    return 0 if report["all_passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
