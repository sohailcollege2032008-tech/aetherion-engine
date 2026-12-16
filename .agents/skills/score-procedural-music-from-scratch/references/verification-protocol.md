# Verification protocol — commands, gates, and traps

Everything here was run on ÆTHERION (`verify/audio-check.py`, `verify/audio-offline.html`,
`verify/audio-report.json`, `verify/functional-check.py`). Reuse the structure.

## 1. Offline harness

`verify/audio-offline.html` imports `../js/audio.js` and exposes:

```js
window.verify = {
  ready: false,
  engine: new AudioEngine(),
  async renderBase64(opts) {            // opts: {act, seconds, includeVoice, voiceOnly, voiceDry, sampleRate}
    const buf = await renderOffline(opts);
    return abToBase64(bufferToWav(buf));
  },
  async renderVoiceDryBase64(act, seconds) { /* voiceOnly + voiceDry */ },
  liveStart(act), liveSetAct(act), liveSurge(), liveHover(), liveClick(), liveMute(b), liveSuspend(), liveResume(), liveDispose()
};
```

Playwright driver essentials:

```python
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b = p.chromium.launch(executable_path="/usr/bin/google-chrome", headless=True,
        args=["--use-gl=angle","--use-angle=swiftshader","--enable-unsafe-swiftshader",
              "--ignore-gpu-blocklist","--autoplay-policy=no-user-gesture-required"])
    pg = b.new_page()
    pg.goto("http://127.0.0.1:PORT/verify/audio-offline.html", wait_until="load")
    pg.wait_for_function("window.verify && window.verify.ready === true")
    b64 = pg.evaluate("(o) => window.verify.renderBase64(o)", {"act": 2, "seconds": 14, "includeVoice": True})
```

**Trap:** never use `wait_for_function("window.verify && window.verify.renderBase64")` — Playwright calls a returned
function as the predicate, so it invokes `renderBase64()` with no args. Wait on a boolean flag instead.

## 2. Tracks and stems to render

| Render | Purpose |
|---|---|
| `act{0..4}.wav` — 14 s, stereo, voice in mix | loudness, bands, onsets, distinctness, overall peak |
| `voice_act{0..4}.wav` — `voiceOnly`, line at 0.35 s, length ≈ duration + 1.8 s | voice activity, pitch, formants, captions timing |
| `voice_act2_orbit_dry.wav` — `voiceOnly + voiceDry` | intelligibility listening / ASR, clean envelope reference |
| `act2_orbit_novoice.wav` — Act 2, `includeVoice:false` | voice-in-mix comparison |
| optional: extra dry voice stems for all acts | blind ASR/listening passes |

## 3. Analysis gates (suggested acceptance ranges)

Use `ffmpeg -af ebur128=peak=true` for integrated LUFS + true peak; numpy for the rest.

- **Format:** 48 kHz, stereo, exact duration; file size ≈ sr × seconds × 4 + 44 bytes.
- **Peak / clipping:** sample peak ≤ −0.8 dBFS, true peak ≤ −0.8 dBFS, clipped samples = 0, |DC offset| < 0.01.
- **Loudness:** integrated LUFS within −20…−13 (sweet spot −16…−13 for demo playback), no long silence
  (e.g. < 5% below −55 dBFS), audible RMS −20…−14 dBFS, crest factor roughly 8–16 dB.
- **Tonal balance:** percent energy across 7 bands. Starting targets: sub 2–20%, bass 20–45%, low-mid 15–35%,
  mid 10–20%, high-mid 4–10%, treble 2–8%, air 0.3–3%. Treat this as a red-flag detector, not a formula.
- **Distinctness:** every pair of acts should differ in band profile and/or onset density; print a pairwise table
  (profile L1 fraction, centroid delta Hz, onset-rate delta). Adjacent acts should be clearly distinct.
- **Voice stems:** active fraction ≥ 95% inside the speech window after lead, active RMS > −30 dBFS, peak < −0.8,
  median F0 in the design range (ÆTHERION: 84–100 Hz), clear formant bands on spectrogram.
- **Voice-in-mix:** see §4.

## 4. Voice-in-mix measurement — align the windows!

Definitions: mix voice starts at `V0 = 2.4 s`; voice-only stems place the line at `S0 = 0.35 s`; duration `D`.

```
diff = full_mix - no_voice_mix
band_lo, band_hi = 250, 4500 Hz
mix window   = [V0 + 0.05, V0 + D + 0.05]
stem window  = [S0 + 0.05, S0 + D + 0.05]
env(x)       = 20 ms RMS frames, 10 ms hop
corr         = corrcoef(env(bandpass(diff[mix_window])), env(bandpass(stem[stem_window])))
band_lift_dB = RMS(bandpass(full[mix_window])) - RMS(bandpass(novoice[mix_window]))
```

Pass criteria used: correlation ≥ 0.2 with best lag within ±30 ms (ÆTHERION got 0.983 at 0 ms); band lift
positive and meaningful (250–4500 Hz +5.8 dB). Report pre-voice residual RMS (`[0.15, 2.15] s`): numeric graph
differences of −45 to −112 dBFS are normal when nodes are added; don't demand bit-exact silence or assert offline
waveforms are byte-identical across runs (they aren't, because of summing order/compressor state).

**Bugs this catches:**
- silent voice due to disconnected `mix` path (band lift ≈ 0, correlation meaningless);
- misaligned stem slicing (correlation ≈ 0 despite voice present);
- ducking-only diff (if voice is too quiet, diff is mostly ducked music; correlation vs stem will be low).

## 5. Speech intelligibility (separate from presence)

Acoustic presence ≠ intelligible words. For each dry voice stem:

1. Play/transcribe blind with no captions and no sentence hints in the transcript prompt. On this server the tool
   is `transcribe <file.wav> --context "..."` (Gemini 4 Hydrogen, one at a time; writes `<stem>.transcript.md`).
2. Compare recognized words to the exact caption (normalize case/punctuation); count key content words recovered.
3. Run at least two passes/different files. Inconsistent results ("orbit", "fire", "to be" recovered in one pass,
   `[unclear]` in another) mean intelligibility is not reliable.
4. If unreliable: mark speech claim as not met; either improve (formant branch gains/source harmonics/vowel
   targets/consonant bursts/durations — then re-test blind) or ship it honestly as a stylised/wordless oracle voice
   with captions. Never call it "word for word" on acoustic evidence alone.

## 6. Live engine tests (real clicks)

Use Playwright real clicks on `verify/audio-offline.html` (or the app) and assert:
- before `start()`: `engine._ctx == null` (or no AudioContext created), `getLevels()` zeros + 48 bins, all no-ops safe;
- clicking Start: context running, levels non-zero, repeat start idempotent;
- all 5 acts: switch + non-zero levels; Surge audible (levels move);
- mute: levels → 0; unmute restores; suspend zeros; resume restores; dispose closes cleanly; no console errors;
- in the main app: `start()` in the Enter click, `setAct()` updates score, captions follow wall clock, volume
  toggle updates UI; switching acts rapidly (5 times) doesn't throw.

## 7. Spectrograms / overviews

```
ffmpeg -y -v error -i act.wav -lavfi "showspectrumpic=s=1200x520:legend=1:scale=log:fscale=log:color=fiery" spec.png
```
Generate per act + per voice stem, plus an overview sheet (waveform envelope + spectrogram + voice window).
Look for: dead top end (bass-heavy mix), missing speech bands, clipping/vertical stripes, gaps, formant motion.

## 8. Independent review

Give a separate reviewer (no access to your reasoning, just the WAVs, spectrograms, analysis + rules) a strict
rubric: intelligibility, musical arrangement, mix balance, synthesis authenticity, test quality. Fix their P0s
before claiming done.

## 9. Performance & environment notes

- Offline render of a 14 s act with Web Audio under SwiftShader can take 6–30 s depending on load. Run the suite
  in background and cache; avoid CPU contention with other browsers.
- Live playback doesn't depend on GPU speed; audio uses AudioContext time. But **if the app's visual clock is
  clamped** (`dt = min(rawDt, 0.1)`), captions/auto-tour desync from audio on slow renderers. Track act wall time
  separately (`actTime += min(rawDt, 1.5)`) and use it for captions, auto-advance and UI timers.
