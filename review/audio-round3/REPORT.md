# ÆTHERION — Independent Audio Audit, Round 3

**Reviewer:** fresh independent audio director / mixing engineer / speech-synthesis reviewer (did not build this project)
**Date:** 2026-12-17
**Target:** live https://aetherion.sohail-remote.top/ · repo `/home/ubuntu/.t3/scratch/2026-12-16-goal-3d-s-tier-5-b8da3eac` @ `b8e2592ae8c80b7a949f77a2bd650a9450f39a1d` (clean tree for tracked files)
**Constraint honoured:** wrote only under `review/audio-round3/`; no production or `verify/` file was modified.

---

## Verdict

**NOT PASSED — overall 8.9 / 10.** Strong, cohesive, honest, genuinely synthesised work with verified live integration; not a 10 because of measurable, localised mix/master and Oracle-timbre gaps (Eternity vocalise masking, borderline top-end, buzzy/muddy vocalise character heard blind, Nyquist-clamped Eternity shimmer partial, stale verify-harness copy, and a few wording overstatements).

| Category | Score | One-line rationale |
|---|---|---|
| (a) Procedural synthesis authenticity / purity | **10 / 10** | Zero samples/TTS/speechSynthesis/fetch/imports; oscillators + seeded noise + biquads + waveshapers + procedural convolution IRs + ping-pong delay; offline and live share the exact graph and arrangement code. |
| (b) Musical composition & arrangement | **9 / 10** | Five genuinely distinct, harmonically coherent movements in D; verified builds in Genesis/Awakening/Orbit/Eternity; gaps: Awakening & Orbit reuse the same four-chord loop, Rift is dynamically flat (LRA 1.0 LU, +0.11 dB across 25 s). |
| (c) Mix / master tonal balance & loudness | **8 / 10** | Beds are no longer bass-drowned (centroids 904–1523 Hz, bass+sub 14.0–29.9 %, gap 1.6–8.8 dB; blind listeners hear beds as clean/bright); but Eternity is borderline at the top (A-weighted treble+air 4.5 %), and the Oracle is masked at times in Eternity (1–4.5 kHz margin +6.7 dB, 300 ms SNR p10 −0.40 dB, min −7.5 dB). Rift is dark-edged (904 Hz, 68.6 % below 500 Hz). |
| (d) Sound design / SFX / transitions | **9 / 10** | Rich 18-instrument palette, clean unclipped SFX (surge −13.7 dBFS, transition −11.9…−12.1, UI hover −38.8 / click −34.6), key-coloured chimes, shared FX, smooth crossfades; minor: SFX power is heavily sub/bass weighted (transitions 87 % <160 Hz), Eternity shimmer partial exceeds Nyquist. |
| (e) Oracle vocalise design + honest framing | **8 / 10** | Framing is fully honest and corroborated by blind transcription (0/5 captions recovered). Vocalise is a real 4-formant synth with correct timing, ducking and ±0 ms envelope lock, but blind listeners still hear a harsh, buzzing, muffled robotic vocoder; Rift adds sibilant fizz to the darkest bed, and Eternity's lower voice/bed margin creates masking. |
| (f) Live integration / robustness | **9 / 10** | Live files = HEAD (SHA-256); real click starts AudioContext at 44.1 kHz under default autoplay policy; all acts, mute/unmute, suspend/resume, surge, captions, zero console errors, zero external requests; minor: one Eternity oscillator-clamp console warning; first-frame clock delta is dropped on a 0.3–1.5 fps host. |
| (g) Verification & claims accuracy | **9 / 10** | README measurement tables reproduce to ≤0.1 dB / ≤2 Hz / ≤0.3 pp on 42 fresh renders; honest limitations; minor: “all five acts spectrally distinct” overstated (Awakening vs Rift band-profile L1 6.1 %), “clean console” ignores the warning, `verify/audio-offline.html` has stale voice text, “deterministic render” is not bit-exact. |

**Overall: 8.9 / 10 — NOT PASSED** (passing requires a true 10/10).

---

## 1. What was inspected and rendered

- `js/audio.js` (3 020 lines, HEAD, SHA-256 prefix `7cab72f7342c9828`), `js/main.js` clock/caption/action paths, `index.html`, `README.md`, `verify/audio-offline.html`, `verify/audio-check.py` (read only), `verify/audio/summary.txt` + `report.json` (read only).
- **42 fresh offline WAVs** rendered by me through `verify/audio-offline.html` → `window.verify.renderBase64` / `renderSfxBase64` with headless `/usr/bin/google-chrome` (Playwright; flags `--use-gl=angle --use-angle=swiftshader --enable-unsafe-swiftshader --ignore-gpu-blocklist --autoplay-policy=no-user-gesture-required`), saved under `review/audio-round3/renders/`:
  - 5 full mixes (14 s, 48 kHz stereo, voice in mix)
  - 5 music-only beds (`includeVoice:false`, 14 s)
  - 5 duck-only beds (`includeVoice:false, duckOnly:true`, 14 s)
  - 5 wet voice-only stems (`voiceOnly:true`, `duration + 1.8 s`)
  - 5 dry voice-only stems (`voiceOnly:true, voiceDry:true`)
  - 5 long-form music-only renders (25 s)
  - 5 surge SFX, 5 act-to-act transitions, 1 hover, 1 click
- **Own DSP analysis** (`review/audio-round3/scripts/analyze.py`, no code shared with `verify/audio-check.py`): ffmpeg `ebur128=peak=true` for LUFS/true peak, numpy FFT band shares, centroids, A-weighted treble+air, brick-wall band RMS, per-bar RMS, 5 s segment features, 300 ms SNR distributions, in-mix difference envelopes and correlation.
- **Live probes** on the real URL with default autoplay policy (`live_probe.py`, `live_probe2.py`), **blind transcription** (`transcribe` on 5 dry stems, 1 wet stem, 1 full mix) and **blind listening descriptions** (sanctioned `agylib` Gemini multimodal listener, 6 clips) stored under `review/audio-round3/probes/`.
- **Determinism probe** (`determinism_probe.py` + saved `det_*.wav`).

Note on host: GPU-less shared VPS, load average 21–37 during this audit; 14 s offline renders took 14–82 s and 25 s renders 52–156 s. I did **not** run `verify/audio-check.py` because it writes into `verify/audio/` (forbidden for this review); I compared my fresh numbers against the committed report instead.

### Live = repo HEAD (byte-exact)

| File | Repo SHA-256 (16) | Live SHA-256 (16) |
|---|---|---|
| `index.html` | `72e656f65713ebb3` | `72e656f65713ebb3` |
| `js/audio.js` | `7cab72f7342c9828` | `7cab72f7342c9828` |
| `js/main.js` | `19bfc5d38d2dbed9` | `19bfc5d38d2dbed9` |
| `js/acts.js` | `5e51030360bc397d` | `5e51030360bc397d` |

(`README.md` and `verify/audio-offline.html` return 404 live, as expected.)

---

## 2. Architecture & purity (evidence from `js/audio.js`)

- **Pure synthesis confirmed.** `js/audio.js` has **zero `import` statements**, no `fetch`/XHR/WebSocket/Audio element/`speechSynthesis`/`decodeAudioData`. The only `createBufferSource` nodes use a 4 s seeded-PRNG white-noise buffer (`makeNoiseBuffer`, L661–670) for drums, risers, crashes and the Oracle's noise path; the only `createBuffer` calls are that noise buffer and the two procedural stereo impulse responses (`makeReverbIR`, L672–713: damped decaying noise + early reflections, seeded, energy-normalised). Everything else is OscillatorNode (sine/sawtooth/triangle/square, LFSR-free), BiquadFilter, WaveShaper, DynamicsCompressor, Delay, StereoPanner and Gain.
- **Public API present and exercised:** `AudioEngine.start`, `setAct`, `surge`, `uiHover`, `uiClick`, `setMuted`, `suspend`, `resume`, `dispose`, `getLevels`, `getSessionClock`, getters `muted/act/started`; plus `VOICE_LINES`, `renderOffline`, `renderOfflineSfx`, `bufferToWav`.
- **Scheduler:** 96 BPM, 16th = 0.15625 s, bar = 2.5 s (L71–74); live `setInterval(25 ms)` lookahead `now + 0.14 s`, skips missed steps after a stall instead of bursting, guard 48/tick, exceptions swallowed (L2680–2714). Offline loops `triggerStep(ctx, sess, a, n, n*STEP, …)` using the same function (L2530–2569). `renderOfflineSfx` uses the same `buildGraph` + `playSurge/playTransition/playUiHover/playUiClick`.
- **Session / crossfades:** each act gets a session with dry/reverb-send/delay-send gains scaled by `ACT.trim` (0.74 / 1.27 / 1 / 1 / 1) and a per-session pad LFO. `setAct` cancels the old voice (55 ms ramp), holds the duck parameter and releases it to 1 over 0.16 s, fades the old session's dry + sends to 0 over 1.25 s, schedules the new session at `now + 0.045`, adds the transition SFX and restarts the step clock; old sessions clean up after 1.6 s (L2716–2869).
- **Master chain (L745–792):** `mix` → 30 Hz HPF → low-shelf −10 dB @115 Hz → peak −2.5 dB @320 → peak +1.5 dB @900 → peak +3.5 dB @2.8 k → high-shelf +5 dB @5.2 k → `preGlue` → glue compressor (−14 dB, knee 16, 2:1, 28 ms attack, 0.22 s release) → masterGain 0.88 → soft-knee waveshaper (knee 0.58, 4 097-pt curve, 2× oversample) → outGain 0.86 → 30 ms offline fade → AnalyserNode → destination. Matches README.
- **Shared music FX:** procedural 3.1 s IR (decay 2.6, pre-delay 0.024, 8 early reflections, HP 170, LP 9 000, return 0.72); dotted-8th ping-pong delay (3 × STEP = 0.46875 s, feedback 0.32, LP 4 800, return 0.58). Returns go through `musicDuck`.
- **Voice chain (L819–858, 1551–1784):** `lineOut` → HP 75 → `voiceInput` 2.1 → HP 115 → peak 2 600 Hz +1.5 dB → low-shelf 190 Hz +2.5 dB → compressor (−22 dB, knee 16, 2.8:1, 4 ms attack, 0.14 s release) → dry 1.25 + rev send 0.24 (3.9 s procedural IR, decay 3.1, HP 140, LP 6 200, return 0.72) + delay send 0.085 (4 × STEP = 0.625 s, fb 0.24, LP 2 600, return 0.5) → `preGlue`. Signal path: 4 glottal branches (saw 0.80, triangle 0.50, +7 cent saw 0.15, sub-octave saw 0.05) → 4 parallel bandpass formants (Q 5.6 / 6.8 / 8.2 / 7.5, gains 1.0 / 0.90 / 0.52 / 0.22) + shaped noise (bandpass → 4.8 k LP → gain) → `formantSum`. 11 vowel targets + 5 diphthongs + 26 consonant definitions, 5 token plans with captions; buildVoicePlan applies phrase-final ×1.3 lengthening and a 97→~81 Hz declination contour clamped 78–104 Hz.
- **Routing after music EQ confirmed:** voice dry/reverb/delay and SFX dry and UI bus connect to `preGlue`, bypassing the music EQ and `musicDuck`; SFX wet sends enter the shared music reverb/delay inputs (so only SFX dry bypasses ducking). Music duck: linear ramp to 0.48 (0.45 in Eternity) starting 0.1 s before the line, hold through `duration + 0.08 s`, release over 0.62 s.
- **SFX:** `playSurge` (rising saw/sine sweep 0.62 s → 4×, airy noise whoosh, sub thump 74→42 Hz, crest crash, 5-bell arpeggio in the act's key, ~1.3 s), `playTransition` (impact 92→30 Hz 1.9 s decay, reverse swell 0.72 s, riser 0.7 s, crash + destination-key bell sparkle + root chime at +0.74 s), `playUiHover` (1 480→1 860 Hz sine chirp, 21 ms peak), `playUiClick` (two-note 880/1 320 Hz tick + 3.6 kHz noise transient).
- **Minor purity/code notes:** `makeTransient` (SFX only) seeds its noise-offset RNG from `Math.random()` (L910), so SFX renders are not bit-reproducible; offline mixes are also not bit-exact across runs (see §3.8). Neither affects synthesis purity.

---

## 3. Independent measurements (fresh renders)

Artifacts: `review/audio-round3/renders/*.wav`, `analysis/analysis.json`, `analysis/analysis.txt`.

### 3.1 Full mixes — 14 s, voice in mix, 48 kHz stereo

| Act | LUFS (I) | True peak dBFS | Sample peak | Clipped | RMS dBFS | Crest dB | Onsets/s | Centroid Hz | Bands sub/bass/lowmid/mid/hi-mid/treble/air % |
|---|---|---|---|---|---|---|---|---|---|
| I Genesis | −15.1 | −2.9 | −2.9 | 0 | −18.8 | 16.0 | 4.0 | 1255 | 2.1 / 11.3 / 34.4 / 35.6 / 11.9 / 4.7 / 0.1 |
| II Awakening | −16.0 | −1.9 | −2.0 | 0 | −19.0 | 17.0 | 3.9 | 956 | 1.8 / 19.7 / 44.2 / 23.1 / 7.0 / 3.2 / 1.0 |
| III Orbit | −15.0 | −1.8 | −1.8 | 0 | −18.3 | 16.5 | 6.6 | 1118 | 0.7 / 20.0 / 34.6 / 29.0 /11.3 / 3.4 / 1.0 |
| IV Rift | −14.2 | −1.7 | −1.9 | 0 | −17.2 | 15.3 | 6.9 | 1008 | 2.4 / 19.1 / 42.0 / 24.5 / 7.2 / 4.0 / 0.8 |
| V Eternity | −13.6 | −1.7 | −2.0 | 0 | −16.8 | 14.8 | 4.6 | 1018 | 4.6 / 16.8 / 32.9 / 32.4 / 10.4 / 2.3 / 0.7 |

- Loudness window −16.0…−13.6 LUFS; true peak ≤ −1.7 dBFS; 0 clipped samples; stereo correlation 0.78–0.91; no silence holes.
- Pairwise distinctness (full mixes; band-vector L1, centroid Δ, onset Δ): Genesis–Awakening 38.3 % / 299 Hz / 0.14; Genesis–Orbit 19.6 % / 137 Hz / 2.64; Genesis–Rift 32.9 % / 247 Hz / 2.86; Genesis–Eternity 17.1 % / 237 Hz / 0.57; Awakening–Orbit 21.4 % / 162 Hz / 2.78; **Awakening–Rift 6.1 % / 52 Hz / 3.00**; Awakening–Eternity 30.8 % / 62 Hz / 0.71; Orbit–Rift 19.4 % / 110 Hz / 0.22; Orbit–Eternity 14.4 % / 100 Hz / 2.07; **Rift–Eternity 26.5 % / 10 Hz / 2.29**. So all five differ clearly in rhythm/density, but Awakening vs Rift are nearly identical in band balance and Rift vs Eternity in centroid.

### 3.2 Music-only beds — 14 s (`includeVoice:false`)

| Act | LUFS | TP dBFS | Centroid (20–20 k) | A-wtd treble+air % | Raw treble+air % | >2 kHz % | Bass+sub % | Brick-wall bass 60–160 minus treble 5–12 k (dB) | Onsets/s | Bands sub/bass/lowmid/mid/hi-mid/treble/air % |
|---|---|---|---|---|---|---|---|---|---|---|
| I Genesis | −16.9 | −5.8 | 1523 | 8.2 | 6.9 | 18.4 | 14.0 | **1.6** | 8.1 | 4.3 / 9.7 / 25.5 / 42.2 / 11.4 / 6.6 / 0.3 |
| II Awakening | −18.9 | −1.9 | 1125 | 12.9 | 7.0 | 9.6 | 29.9 | 6.8 | 3.5 | 5.4 / 24.5 / 41.3 / 19.3 / 2.5 / 4.9 / 2.1 |
| III Orbit | −16.9 | −1.8 | 1413 | 9.2 | 7.2 | 17.6 | 29.4 | 7.1 | 6.3 | 2.1 / 27.3 / 23.0 / 30.1 / 10.2 / 5.3 / 2.0 |
| IV Rift | −15.3 | −1.7 | **904** | 7.5 | 4.5 | 7.1 | 29.2 | **8.8** | 6.6 | 5.0 / 24.2 / 39.4 / 24.3 / 2.6 / 3.1 / 1.3 |
| V Eternity | −14.3 | −1.7 | 1295 | **4.5** | 4.5 | 16.3 | 25.7 | 7.9 | 4.2 | 7.4 / 18.3 / 13.9 / 44.1 / 11.8 / 3.3 / 1.1 |

Interpretation (audio-director judgement):
- **No longer bass-drowned or dark**: bass+sub ≤ 29.9 %, bass−treble gap ≤ 8.8 dB, centroids 904–1523 Hz. Blind LLM listeners describe the Genesis, Rift and Eternity beds as clean/balanced with bright upper synths and no audible harshness or muddiness (`probes/blind_desc/bed_*.desc.txt`).
- **Eternity top end is the weak spot**: A-weighted treble+air 4.55 % (lowest; verification gate is 4.0 %), raw treble+air 4.46 %, air band only 1.1 %, while sub is the highest of all acts (7.4 %) and 500–2 000 Hz carries 44.1 % of power. It reads as warm/mid-heavy rather than sparkling; still acceptable to ear (blind listener heard bright bells over warm strings), but it is the narrowest margin in the tonal balance.
- **Rift is dark-edged**: centroid 904 Hz, 68.6 % of power below 500 Hz, high-mid only 2.6 %, gap 8.8 dB. Fits “dark Rift” but is the least open bed. Rift's 25 s arc (below) shows it brightening only slightly.
- **Awakening 14 s bed is quiet/warm** (−18.9 LUFS, low-mid 41.3 %, hi-mid 2.5 %): the first 14 s covers its sparse opening phases; by 25 s it opens up strongly (centroid 648→1316 Hz, A-wtd treble+air 3.6→16.7 %).
- **Genesis** has the smallest bass−treble gap (1.6 dB) — almost as much 5–12 k as 60–160 Hz — yet its power sits in low-mid/mid (67.7 %), so it is airy, not thin or brittle.

### 3.3 High-band ownership (>2 kHz energy unique to the Oracle)

| Act | Excess share of full-mix >2 kHz energy | Full-mix >2 kHz % | Bed >2 kHz % |
|---|---|---|---|
| I Genesis | 38.0 % | 16.7 | 18.4 |
| II Awakening | 54.7 % | 11.2 | 9.6 |
| III Orbit | 30.4 % | 15.7 | 17.6 |
| IV Rift | 51.3 % | 12.0 | 7.1 |
| V Eternity | 4.8 % | 13.4 | 16.3 |

The music bed carries the highs in every act; the Oracle is not propping up the spectrum (Eternity 4.8 %, Orbit 30.4 %, worst case Awakening 54.7 %). Confirmed independently; matches README range 4.9–54.5 %.

### 3.4 Oracle dry timbre (`voiceOnly + voiceDry`, phoneme window 0.35 s → 0.35 + D)

| Act | Line duration | Active window (s) | Centroid Hz | >2 kHz % | >2.5 kHz % | >4.5 kHz % | Harmonic-bin share* % | F0 median Hz (P10–P90) | Active RMS / peak dBFS |
|---|---|---|---|---|---|---|---|---|---|
| I Genesis | 4.30 | 0.36–4.26 (3.90 s) | 1042 | 15.6 | **13.1** | 4.7 | 66.2 | 93.0 (86.9–98.2) | −16.7 / −3.4 |
| II Awakening | 3.65 | 0.44–3.52 (3.08 s) | 823 | 11.9 | **8.7** | 2.1 | 67.7 | 94.8 (86.9–99.8) | −16.1 / −3.4 |
| III Orbit | 4.15 | 0.34–4.06 (3.72 s) | 865 | 12.8 | **10.0** | 2.2 | 62.1 | 93.7 (88.1–99.5) | −16.1 / −3.3 |
| IV Rift | 4.70 | 0.34–4.66 (4.32 s) | **1219** | 19.2 | **16.8** | 7.8 | 55.0 | 91.4 (86.2–97.6) | −16.6 / −3.3 |
| V Eternity | 5.05 | 0.44–4.92 (4.48 s) | **665** | 8.8 | **5.9** | 1.3 | 77.2 | 92.5 (86.3–97.8) | −16.3 / −3.7 |

\* my own proxy: share of 4096-pt power spectrum within ±(1.8 % or 20 Hz) of harmonics 1–30 of the median F0. Not a purity measure, just a voiced-body indicator.

- Dry >2.5 kHz energy is 5.9–16.8 % (all ≤20 %), an order-of-magnitude change from the Round-2 “29–55 %”, and harmonic share 55–77 % confirms the formant body dominates over noise. F0 median 91.4–94.8 Hz (README's own estimator reports 90.6–93.1 Hz; both inside the designed 78–104 Hz range).
- Direction of the mismatch is worth noting: **Rift is the brightest/most sibilant vocalise (16.8 % >2.5 k, 7.8 % >4.5 k, centroid 1219 Hz) placed over the darkest bed (904 Hz)**; **Eternity is the darkest vocalise (centroid 665 Hz, 5.9 % >2.5 k) placed over the densest/loudest bed** — the opposite pairing of what each would benefit from.

### 3.5 Oracle wet stems (`voiceOnly`, line at 0.35 s)

| Act | Rendered length | Speech RMS dBFS | LUFS | True peak dBFS | Centroid Hz | Clipped | Silent tail RMS dBFS |
|---|---|---|---|---|---|---|---|
| I Genesis | 6.10 s | −16.4 | −12.9 | −2.8 | 1043 | 0 | −49.0 |
| II Awakening | 5.45 s | −15.8 | −12.5 | −3.1 | 825 | 0 | −50.8 |
| III Orbit | 5.95 s | −15.9 | −12.5 | −3.2 | 880 | 0 | −48.8 |
| IV Rift | 6.50 s | −16.5 | −12.8 | −2.8 | 1222 | 0 | −47.3 |
| V Eternity | 6.85 s | −16.1 | −12.8 | −3.1 | 667 | 0 | −52.3 |

Wet stems sit at −12.5…−12.9 LUFS standalone with peaks ≤ −2.8 dBFS and a real reverb tail (the old tail-silence defect is gone; tail RMS −47…−52 dBFS).

### 3.6 Ducking depth and voice margin (bed vs duck-only vs wet voice, 14 s)

Duck bus is linear 0.48 (Eternity 0.45). Output-level duck (RMS bed ÷ duck-only inside speech window, and 50 ms-frame ratio p10–p90):

| Act | Duck bus | Measured output duck (dB) | 50 ms frame duck median (p10–p90) dB |
|---|---|---|---|
| I Genesis | 48 % | −6.29 | 6.31 (6.25–6.35) |
| II Awakening | 48 % | −6.33 | 6.37 (6.30–6.38) |
| III Orbit | 48 % | −6.12 | 6.23 (5.96–6.36) |
| IV Rift | 48 % | −5.92 | 6.01 (5.68–6.23) |
| V Eternity | 45 % | −6.53 | 6.61 (6.31–6.90) |

Voice-to-ducked-bed margins (all dB):

| Act | Wet stem vs ducked bed: broadband | 250–4500 Hz | 1–4.5 kHz | 300 ms SNR median | 300 ms SNR p10 | 300 ms SNR min | In-mix diff vs ducked: broadband / 250–4500 / 1–4.5 k | In-mix 300 ms p10 | Env corr r(0 ms) / best lag |
|---|---|---|---|---|---|---|---|---|---|
| I Genesis | +12.17 | +13.52 | +10.21 | +13.14 | +7.77 | −0.77 | +12.12 / +13.43 / +10.18 | +7.70 | 0.984 / 0 ms |
| II Awakening | +14.97 | +16.34 | +18.16 | +15.45 | +12.08 | −0.67 | +14.95 / +16.29 / +18.15 | +12.03 | 0.981 / 0 ms |
| III Orbit | +11.67 | +13.81 | +12.80 | +11.71 | +9.90 | +5.88 | +11.56 / +13.67 / +12.73 | +9.82 | 0.983 / 0 ms |
| IV Rift | +8.02 | +10.51 | +10.87 | +8.38 | +3.21 | −8.23 | +7.89 / +10.35 / +10.80 | +3.15 | 0.984 / 0 ms |
| V Eternity | +9.22 | +9.62 | **+6.69** | +9.81 | **−0.40** | −7.48 | +9.13 / +9.48 / +6.62 | **−0.33** | 0.991 / 0 ms |

- In-mix numbers (from `mix − duckOnly`, which includes glue-compressor interaction) agree with the standalone-stem method within 0.1–0.2 dB, so the conclusions are robust.
- Voice enters at +0 ms lag relative to the mix difference in every act (envelope correlation 0.981–0.991 in 250–4 500 Hz).
- **Eternity**: 1–4.5 kHz margin only +6.69 dB and 300 ms SNR p10 −0.40 dB (worst −7.5 dB): in roughly 10 % of 300 ms windows the vocalise is at or below the ducked bed. **Rift**: p10 +3.21 dB, min −8.23 dB (short dips, e.g. under snare transients). G/A/O are comfortable (p10 ≥ +7.7 dB).

### 3.7 Long-form music-only renders (25 s = 10 bars; bars at 2.5 s)

| Act | 25 s LUFS | LRA LU | Bar RMS dBFS (bars 1→10) | Mean bars 7–10 minus 1–4 (dB) | 5 s segment story (RMS dBFS · centroid Hz · A-wtd T+A % · onsets/s) |
|---|---|---|---|---|---|
| I Genesis | −15.9 | 3.4 | −23.55 · −21.76 · −22.07 · −22.03 · −21.12 · −20.43 · −20.83 · −20.15 · −19.71 · −18.95 | **+2.44** | −22.6 · 1433 · 7.5 · 9.8 → −22.1 · 1503 · 7.0 · 6.6 → −20.8 · 1611 · 9.7 · 7.0 → −20.5 · 1595 · 9.0 · 8.0 → −19.3 · 1582 · 7.5 · 10.4 |
| II Awakening | −17.5 | 6.1 | −26.25 · −25.15 · −22.26 · −22.67 · −19.22 · −19.35 · −19.90 · −19.97 · −19.03 · −19.46 | **+4.49** | −25.7 · 648 · 3.6 · 1.4 → −22.5 · 754 · 8.3 · 3.0 → −19.3 · 1241 · 15.9 · 6.2 → −19.9 · 1186 · 13.5 · 6.2 → −19.2 · 1316 · 16.7 · 6.2 |
| III Orbit | −16.4 | 3.8 | −22.25 · −21.73 · −20.35 · −21.66 · −18.22 · −20.48 · −18.79 · −20.88 · −18.77 · −20.87 | **+1.67** | −22.0 · 1005 · 10.2 · 6.2 → −21.0 · 1341 · 10.1 · 6.2 → −19.2 · 1462 · 8.4 · 6.2 → −19.7 · 1459 · 8.6 · 9.4 → −19.7 · 1528 · 10.3 · 9.4 |
| IV Rift | −15.4 | **1.0** | −18.11 · −18.41 · −18.54 · −18.41 · −17.61 · −18.31 · −18.52 · −18.33 · −17.75 · −18.42 | **+0.11** | −18.3 · 825 · 6.6 · 6.2 → −18.5 · 833 · 7.8 · 7.0 → −18.0 · 871 · 7.9 · 6.2 → −18.4 · 847 · 7.9 · 7.0 → −18.1 · 939 · 8.3 · 9.4 |
| V Eternity | −13.4 | 4.5 | −19.70 · −20.06 · −17.58 · −18.12 · −16.60 · −17.92 · −16.92 · −17.16 · −15.91 · −16.57 | **+2.22** | −19.9 · 998 · 4.4 · 3.0 → −17.8 · 1190 · 3.7 · 3.2 → −17.2 · 1412 · 4.9 · 6.0 → −17.0 · 1269 · 5.0 ·6.2 → −16.2 · 1594 · 4.8 · 6.0 |

- **Genesis** builds continuously (bells densify across 4-bar stages, pad filter opens, fifth drone enters at stage 1; +2.44 dB, centroid 1433→1582, onsets 9.8→10.4/s).
- **Awakening** is the clearest staged build (+4.49 dB, LRA 6.1 LU): bars 1–2 breath/heartbeat only; bars 3–4 arp+sparse bass; bars 5–8 16th arps + 8th bass + octave layer + risers/crashes; bars 9–10 full lift. Centroid 648→1316 Hz, A-wtd treble+air 3.6→16.7 %, onsets 1.4→6.2/s.
- **Orbit** builds in layers (centroid 1005→1528 Hz, onset density 6.2→9.4/s when ghost shakers enter at phase 3, octave arp/lead layers entering from phase 1–2), with a 2-bar breathing pattern (chord bars louder than the bars after). Low-band onsets show the 4-on-floor + 8th bass pulse (every 0.3125 s).
- **Rift** evolves timbrally (centroid 825→939, arp octave layer & 32nd hats in loop 1, risers/impacts at bars 4/8) but is dynamically flat (LRA 1.0 LU, +0.11 dB) — a wall of sound from bar 1, no lift or release. Low-band onsets confirm syncopated kick pattern (0.47, 0.94, 1.25, 1.72, 2.19 s …).
- **Eternity** has a real staged finale arc (+2.22 dB, centroid 998→1594 Hz, onsets 3.0→6.2/s): bar 1–2 opening with pads + choir + bells; pickups & lead enter phase 1 (bar 3); octave choir/shimmer + ghost 16ths + sub impacts/crashes at bar 5 and bar 9; 4-bar riser into bar 9; bar 8 tom/snare fill. Low-band onsets confirm half-time: big kicks on bar downbeats (2.5 s spacing) with snare/clap on beat 3 (≈1.25 s offset, half-time backbeat). Its A-weighted treble+air however stays low throughout (3.7–5.0 %).

### 3.8 Determinism / residual note

- Two consecutive offline renders of the same 5 s / 6 s music-only clip are **not bit-exact** (`analysis/determinism.json`; saved `analysis/det_bed_a.wav` vs `det_bed_b.wav`): 6 s Act II bed diff RMS **−47.5 dBFS**, peak diff −23.8 dBFS, beginning around 0.75 s and spread over the render (delay/reverb wet paths); a 6 s Act II bed run-to-run diff was −46.0 dBFS RMS. So “deterministic render” in `audio-check.py` / `audio.js` is approximate: it is deterministic in composition/seed but Web Audio's convolution/delay rendering introduces low-level numerical variance (order −46 dBFS RMS, ≈ −26 dB below the music).
- Consequence: the “pre-voice residual” of full-vs-no-voice differs per act/render (−41.9 dBFS Eternity, −49.4 Genesis, −103.6…−107.2 Awakening/Orbit/Rift) and mostly measures render variance, not voice leakage. It is inaudible and does not change any conclusion (the 2.4 s-before-voice window is silent in level terms), but README's single “−49.5 dBFS” figure should be described as typical render residual rather than an exact deterministic value.

### 3.9 SFX offline renders

| SFX | Peak dBFS | RMS dBFS | LUFS | True peak | Centroid Hz | Clipped | Active above −45 dBFS | Sub / bass / lowmid / hi-mid+ % of power |
|---|---|---|---|---|---|---|---|---|
| surge_act0 (Genesis) | −13.7 | −32.8 | −28.7 | −13.7 | 1040 | 0 | 1.54 s from 0.03 s | 44.9 / 12.1 / … |
| surge_act1 (Awakening) | −13.7 | −32.6 | −28.2 | −13.7 | 1005 | 0 | 1.56 s | 42.0 / 11.3 / … |
| surge_act2 (Orbit) | −13.7 | −32.7 | −28.7 | −13.7 | 1014 | 0 | 1.56 s | 42.9 / 11.5 / … |
| surge_act3 (Rift) | −13.7 | −32.7 | −28.3 | −13.7 | 1025 | 0 | 1.50 s | 42.8 / 11.5 / … |
| surge_act4 (Eternity) | −13.7 | −32.7 | −28.6 | −13.7 | 1057 | 0 | 1.56 s | 43.2 / 11.6 / … |
| transition 0→1 | −11.9 | −28.5 | −25.9 | −11.8 | 613 | 0 | 1.98 s | 52.4 / 34.5 / 4.2 hi-mid |
| transition 1→2 | −12.0 | −28.5 | −26.0 | −12.0 | 610 | 0 | 1.94 s | 52.8 / 34.5 / 4.3 |
| transition 2→3 | −12.1 | −28.6 | −26.1 | −12.0 | 584 | 0 | 1.92 s | 53.1 / 34.6 / 3.2 |
| transition 3→4 | −11.9 | −28.5 | −25.6 | −11.9 | 684 | 0 | 1.92 s | 53.1 / 34.6 / 6.3 |
| transition 4→0 | −12.1 | −28.6 | −26.1 | −12.1 | 504 | 0 | 1.53 s | 53.1 / 34.4 / 0.6 |
| hover | −38.8 | −64.3 | −55.9 | −38.7 | 1599 | 0 | ≤0.03 s | — |
| click | −34.6 | −58.0 | −51.0 | −34.6 | 1190 | 0 | 0.02 s | — |

SFX are clean, unclipped, well separated in loudness (UI blips ~25 dB below surges), and key-coloured per act. In power terms surges are 54–57 % below 160 Hz and transitions **87 % below 160 Hz** (52–53 % sub) — the sub thump/impact dominates energy over the sweep and chime; this can read boomy on small speakers even though peak levels are modest. `makeTransient`'s unseeded RNG makes SFX noise offsets vary slightly between renders (peaks/centroids still match within 0.2 dB / 5 Hz of the committed report).

### 3.10 Comparison against committed `verify/audio` report and README tables

Every core table reproduces on my fresh renders (within rounding): full-mix LUFS/TP/RMS/onsets/bands/centroids, bed tonal table (e.g. Eternity A-wtd 4.5 vs 4.6; Awakening centroid 1125 vs 1123), ownership (38.0/54.7/30.4/51.3/4.8 vs range 4.9–54.5), dry timbre, duck depth and margins (within 0.05 dB), long-form bars (within 0.06 dB) and bar-mean deltas (+2.44/+4.49/+1.67/+0.11/+2.22 vs +2.45/+4.49/+1.67/+0.11/+2.23), SFX table. The committed report is 67/67; `verify/audio/*.wav` has mtimes 10:31 vs `js/audio.js` 10:39, but a fresh render still reproduces its numbers, so it is materially current (not merely trusted). My live-engine findings match the report's live section (15/15 checks pass in it).

---

## 4. Blind listening & transcription (Oracle honesty and timbre)

**Method.** `transcribe` (sanctioned Gemini multimodal listener, `gemini-4-hydrogen-high`, one at a time) with a neutral context (“Short standalone audio clip, no other context.”), and a second blind-listening description pass via the same `agylib` listener after converting the clip to mono mp3, with no captions or expected words supplied. These are LLM listeners — useful as independent ears, capable of hallucination; I report them verbatim as evidence of intelligibility and timbre, not as ground truth.

### Blind transcription (`probes/blind/*.transcript.md`)

| Clip | Expected caption | Blind transcript |
|---|---|---|
| `voicedry_genesis.wav` | Before the first light, there was the engine. | `[غير واضح]` (unclear) |
| `voicedry_awakening.wav` | We gave it a heart of fire. | `[غير واضح]` |
| `voicedry_orbit.wav` | Every orbit bends the shape of time. | `[غير واضح] بتبدل لا شيء [غير واضح]` |
| `voicedry_rift.wav` | Step closer. The horizon is listening. | `[غير واضح]` |
| `voicedry_eternity.wav` | Made of nothing. Built to be remembered. | `[غير واضح] to be able` |
| `voicewet_orbit.wav` | Every orbit bends the shape of time. | `[غير واضح]` |
| `mix_orbit_14.wav` | Every orbit bends the shape of time. | `Every object [غير واضح]` |

**Conclusion:** 0 of 5 captions recovered from dry stems; only scattered two-word approximations in wet/full mix (“to be able”, “Every object”). This confirms the product is **not** intelligible word-for-word speech and that the current framing (stylised synthetic vocalise, captions carry the text, no TTS/speech-engine claim) is **truthful and necessary**.

### Blind listening descriptions (`probes/blind_desc/*.desc.txt`)

- **`voicedry_orbit.wav`:** “No intelligible speech… speech-cadenced vowel and consonant-like fragments resembling ‘eh’, ‘ya’, ‘ba/la’, ‘tay/kay’… low-to-mid robotic vocoder and harsh buzzing synth timbre that sounds heavily distorted and muffled… faint background hiss and grainy static with muddy low-mid resonance.”
- **`voicewet_genesis.wav`:** “No intelligible speech; heavily distorted, speech-like fragments… low-pitched, gravelly robotic vocoder with harsh, buzzy distortion and a reverberant tail… dark, low-register electronic rumble and sharp high-frequency static fizz synced to the voice, with muddy low-mids.”
- **`mix_rift_14.wav`:** “No intelligible speech, only heavily smeared syllable-like fragments roughly sounding like ‘step cho-shuh’ followed by ‘la-rai-za-ri-zai’. The voice has a robotic vocoder timbre… gritty buzzing low-mid synth carrier paired with bursts of static-like sibilant noise… electronic synthwave backing with punchy kick, crisp snare/hats, pulsing low-mid bass, sustained pads; moderately bright and clear, while the overlapping vocoder introduces **gritty high-frequency fizz and slight low-mid muddiness**.”
- **`mix_eternity_14.wav`:** “No intelligible speech, only heavily slurred vocal-like syllables roughly ‘bay-da-la-vay… weh-too-bee-ay-buh’. The voice has a deep, low-pitched robotic vocoder timbre with a **muffled, boxy buzz**. Behind it: upbeat synth-pop with bright high-register arps, warm mid pads, steady drums, deep bass; upper synths crisp and bright, low-mids around the vocoder slightly muddy.”
- **`bed_genesis_14.wav`:** “No speech, no voice-like elements… smooth electronic synth tones… warm sustained low-to-mid pad… bright high-register bell-like notes… clean and airy, clear upper-register brightness, no audible harshness or muddiness.”
- **`bed_eternity_14.wav`:** “No spoken voice or vocoder… smooth, airy synth pad… bright bell-like arpeggios in mid-to-high register over warm sustained synth strings and a soft, steady electronic beat… clean and bright without noticeable harshness or muddiness.”
- **`bed_rift_14.wav`:** “Clean analog-style electronic synth tones… driving low-register pulsing bassline, punchy kick and crisp snare, mid-to-high synth chords/arps… moderate brightness, clean balance, no noticeable harshness or muddiness.”

**Audio-director judgment:** the score is no longer dark/bass-drowned and the Oracle is clearly audible in the mixes (the blind listener transcribes cadence fragments and complains about the vocoder, not about inaudibility). But the vocalise itself still sounds like a harsh, buzzy, boxy, slightly muddy robotic vocoder rather than a refined cinematic “deep, otherworldly vocalise”; the fizz in Rift and the boxy low-mid mud in Eternity are the least polished moments. Since the product explicitly claims a stylised synthetic vocalise and not natural speech, this is a **timbre-quality gap, not a truthfulness defect** (honesty 10/10; design ~7.5–8/10).

---

## 5. Live integration & robustness (live URL, real click, no autoplay override)

Artifacts: `review/audio-round3/probes/live_probe.json`, `live_probe2.json`, logs.

| Check | Result |
|---|---|
| Attract (pre-click) | `AudioEngine.started=false`, no AudioContext (`ctx=none`), zero levels — no context created before gesture. |
| Real click on `#enterBtn` (Playwright trusted click, default autoplay policy) | `audioStarted=true`, `AudioContext.state=running`, sampleRate 44 100 Hz, `getSessionClock()` available; levels rise from 0.033 → 0.228 within 1.5 s and to 0.271 over 8 s (bass 0.716, mid 0.629, treble 0.224, max analyser bin 203). |
| Act switching | Chapter buttons 1→2→3→4→5→1 all update `audio.act`, keep context running and levels non-silent (Eternity poll max level 0.297, bass 0.757, mid 0.575, treble 0.317, binmax 199); key `3` switches to index 2 and resets the session clock. |
| Mute / unmute | `#soundBtn` click and `M` key: muted → `getLevels()` all zero, `SOUND OFF`; unmute → levels restored (0.125/0.295/0.242/0.126; M-key 0.180/0.542/0.411/0.146). |
| Surge | Click on the stage: analyser level 0.228 → 0.312, treble 0.179 → 0.344 (audible power-up). Space with blurred focus calls `doSurge()` without toggling mute; Space while a button is focused activates that button natively (expected browser behaviour, not a bug). |
| Suspend / resume | `audio.suspend()` → ctx `suspended`, clock unavailable, levels zero; `resume()` → running, clock available. |
| Captions & clock | Captions appear/hide from `app.actTime`, which is accumulated from `AudioEngine.getSessionClock()` deltas once audio runs (`main.js` L1133–1172). Caption window is `[2.22 s, 2.4 + D + 1.25 s]` vs voice `[2.40, 2.40 + D]`. In probe 1/2 captions became visible at actTime 2.80/2.57 after switching; correct text per act. On this GPU-less host frames run at ~0.3–1.5 fps, so `actTime` advances in 1–3 s jumps and lags the audio clock between frames; additionally the first frame with `_audioElapsedPrev=null` discards the elapsed time since session start, leaving a fixed offset (observed ≈0.3 s after enter and ≈0.9 s after an act switch) that persists until the next `setAct`. On 60 fps hardware the offset is ≤ one frame (~16 ms). |
| Console / page errors | 0 errors, 0 page errors in probe 2; probe 1 recorded **1 warning**: `Oscillator.frequency.value 24899.6 outside nominal range [-22050, 22050]; value will be clamped.` (Eternity shimmer partial; offline at 48 kHz shows 3 clamps: 24899.6, 27948.8, 37307.2 Hz). |
| Network audit | 11 requests, all same-origin static files (`index.html`, `css/style.css`, 6 JS modules, `favicon.svg`); **0 external requests**. Strict CSP/COOP headers present. |

**Origin of the oscillator clamp (code):** `playShimmer` (L1293–1320) emits partials at ×3.985 and ×7.94 of each note. In Act 4 `triggerChord` (L2090–2095) calls it on `chord.arpMidis.slice(-4).map(+12)` → e.g. Gadd9 gives G7 × 7.94 = 24 899.6 Hz, Dadd9 gives A7 × 7.94 = 27 948.8 Hz and D8 × 7.94 = 37 307.2 Hz; Bm11 gives F♯7 × 7.94 = 23 502 Hz (exceeds 22 050 at 44.1 kHz live). Those partials are clamped by Web Audio (silenced) and generate console warnings. Fix: skip any partial with `f * mult >= 0.45 * sampleRate` (or lower the top multiplier), and/or low-pass the shimmer.

---

## 6. Copied-claims audit (index.html / README / harness)

| Claim | Evidence | Status |
|---|---|---|
| Pure Web Audio, no samples / TTS / `speechSynthesis` / libraries / external audio | Code inspection + request audit + offline purity checks | **True** |
| 96 BPM, five movements in D minor lifting to D major-ish, shared procedural convolution reverb + ping-pong delay | Code + fresh renders (half-time Eternity with Aadd9/Bm11/Gadd9/Dadd9; harmonic-minor A7b9 in Rift) | **True** |
| Master chain numbers, Oracle/SFX post-EQ routing, 48 % / 45 % duck | Code L745–864; measured output duck −5.9…−6.5 dB | **True** |
| Music-only beds: centroids 904–1522 Hz, bass+sub 14.0–29.8 %, gap 1.6–8.8 dB | Mine: 904–1523 Hz, 14.0–29.9 %, 1.6–8.8 dB | **True (rounding only)** |
| Full-mix table, 0 clipped, TP ≤ −1.7 dBFS, −16.0…−13.6 LUFS | Mine: identical within 0.1 dB | **True** |
| Dry vocalise >2.5 kHz = 5.9–16.8 %, wet stems 5.45–6.85 s, F0 medians ~91–93 Hz | Mine: 5.9–16.8 %, 5.45–6.85 s, medians 91.4–94.8 Hz (estimator difference) | **True** |
| Duck/margin table and env correlation r=0.985 at 0 ms, residual −49.5 dBFS | Mine: table within 0.05 dB, r 0.981–0.991 @ 0 ms; residual −41.9…−107 dBFS depending on render (non-determinism) | **True in substance; residual figure is render-dependent** |
| Long-form bar table & last-4−first-4 deltas | Mine: within 0.06 dB / 0.01 dB | **True** |
| SFX table | Mine: within 0.2 dB / 5 Hz (unseeded SFX noise offsets) | **True** |
| “all five acts spectrally distinct” (README L152) | Awakening vs Rift band L1 6.1 %, centroid Δ 52 Hz; Rift vs Eternity centroid Δ 10 Hz — distinct by rhythm/onsets, not by band profile in all pairs | **Overstated (minor)** |
| “live console clean” (README L216) | 0 errors, but 1 Eternity oscillator warning at 44.1 kHz (3 at 48 kHz offline) | **Mostly true; minor** |
| Oracle framing (stylised synthetic vocalise, captions carry text, not speech/TTS) in `index.html` L260/L299 and README | Blind transcripts recover 0/5; blind listener describes robotic vocoder; copy explicitly disclaims speech engine/TTS/word-for-word | **True and honest** |
| `verify/audio-offline.html` note: “three parallel F1/F2/F3 bandpass formants”, “highpass 85 Hz”, “Music ducks to 50 % (−6 dB)” | Actual: 4 formants, HP 115 Hz, duck 48 % (45 % Eternity) — stale harness copy (page returns 404 live) | **Stale (minor)** |
| “deterministic render” (`audio-check.py` L1070) | Repeat renders differ ~−46 dBFS RMS (peak diff up to −20 dBFS) due to Web Audio convolution/delay numerics | **Approximate (minor)** |

---

## 7. Prioritized fixes (to reach 10/10)

**P1 — material mix / Oracle issues**
1. **Unmask the Oracle in Eternity.** Eternity has the lowest 1–4.5 kHz margin (+6.69 dB), 300 ms SNR p10 −0.40 dB / min −7.5 dB. Options: push Eternity duck to 0.40–0.42, dip the bed's 1–4.5 kHz region slightly more during the voice (e.g. −2 dB peaking @ 2.4 kHz keyed to the duck), raise voice presence/level in Eternity, or pull the bell/choir octave layers back ~1 dB while the Oracle speaks; target 1–4.5 kHz margin ≥ +9 dB and 300 ms p10 ≥ +3 dB in every act (Rift also dips to +3.2 dB p10; smooth the snare/hat energy under speech there).
2. **Lift Eternity's top end.** A-weighted treble+air 4.5 % (gate ≥4.0 %, lowest of all acts) with raw treble+air 4.5 % and sub 7.4 %. Open the Eternity bells/shimmer (bell `lp` 9 800→12 000, shimmer gain ×1.5, add a gentle +1.5–2 dB high shelf on the Eternity session pad/choir or globally @ 5.2 k→6 dB) and trim the long sub root slightly; target A-wtd treble+air ≥ 6–7 % and centroid ≥ 1 400 Hz while keeping the warm body.
3. **Refine the Oracle timbre.** Blind listeners still hear “harsh buzzing, heavily distorted, muffled/boxy, muddy low-mid” — even though the framing is honest. Concretely: (a) reduce saw branch weight in favour of triangle (0.80/0.50 → ~0.62/0.68) and lower sub-octave saw 0.05 → 0.02–0.03; (b) reduce level-dependent harshness by moving the 4th formant (Q 7.5, gain 0.22) and noise path LP to 4 200 Hz, and reducing fricative `an` values in Rift-like fricative clusters by ~25 %; (c) add a gentle high-pass/low-mid cut around 250–350 Hz on the voice (currently low-shelf +2.5 dB @ 190 Hz adds to the boxy low-mid) and a 3.5–4 kHz presence shaping; (d) re-run blind listening and target “smooth synthetic vowel/choir-like voice, not harsh”.
4. **Swap/rebalance the Rift–Eternity vocalise pairing.** Rift's dry stem is the brightest (centroid 1219 Hz, 16.8 % >2.5 k, 7.8 % >4.5 k) over the darkest bed (904 Hz) → audible fizz/mud in the blind mix report. Lower Rift's frication gains (S/SH/Z/T bursts) and/or brighten the Rift bed slightly (pad cutoff/distortion, open hats); Eternity's darker vocalise (665 Hz, 5.9 % >2.5 k) can carry a little more 3–5 kHz presence since it sits over a dense bed.

**P2 — code robustness / cleanliness**
5. **Clamp shimmer partials below Nyquist** in `playShimmer` (`if (freq*mult >= 0.45*sampleRate) continue;` or cap ×7.94 → ×5.9 in Eternity) to remove the clamped 24 899.6 / 27 948.8 / 37 307.2 Hz oscillators and the live console warning.
6. **Clock sync nit:** in `main.js` `tick()`, when `_audioElapsedPrev === null` and `sc.available`, set `actTime = sc.elapsed` (or `clockDt = sc.elapsed` on first available frame after enter/setAct) instead of `0`, removing the fixed first-frame offset (observed ≈0.9 s at 0.3–1.5 fps on this host; ≤16 ms on 60 fps hardware).
7. **Seed SFX transient RNG** (`makeTransient`: use a deterministic seed) so SFX renders are reproducible; optionally state in the verify script/README that offline renders are numerically near-deterministic (≈−46 dBFS run-to-run residual) rather than bit-exact.
8. **Fix stale verify harness text** (`verify/audio-offline.html` L107): four parallel F1–F4 formants, HP 115 Hz, duck 48 % (45 % Eternity), voice EQ/compressor chain.
9. **Tighten wording:** README L152 “all five acts spectrally distinct” → “all five acts distinct in rhythm, density and energy; band profiles differ most pairs (Awakening–Rift closest)”; README L216 “clean console” → “zero console errors (Web Audio may log frequency-clamp warnings unless fixed)”. Also align the two slightly different bed-table summaries (4.6–12.8 % vs 4.4–12.7 %) after the next measurement run.

**P3 — musical polish (optional, for a 10)**
10. Give Rift a macro-dynamic arc (LRA 1.0 LU / +0.11 dB): pull bars 1–4 down 1.5–2 dB or strip an octave layer in loop 0, then lift loop 1 (+ hats/arp octave already exist) so the act builds like the others; differentiate Awakening/Orbit's shared four-chord loop (e.g. substitute a Gm7 or Dm/F inversion in Act 2's second half).
11. Reduce transition sub dominance a little (52–53 % sub, 34.5 % bass, 87 % <160 Hz): trim impact gain 0.36 → 0.30 and add 1–2 dB more crash/bell sparkle so transitions read as cinematic air-moves as well as impacts.

---

## 8. Hardware & environment caveats

- No GPU on this host; SwiftShader WebGL runs the live page at ~0.3–1.5 fps (measured here: act clock advancing in 1–3 s jumps), so live caption/animation timing cannot be judged at hardware frame rates. All audio-clock-locked caption behaviour was verified through `AudioContext` state, `getSessionClock()`, and `actTime` deltas.
- Host load averaged 21–37 during the audit; 3 Chrome render attempts crashed under contention (retried automatically; all 42 renders completed). None of the completed artifacts show corruption (hashes/lengths consistent, metrics match committed report).
- Blind LLM listeners (Gemini via `transcribe`/`agylib`) can hallucinate or mis-name instruments (e.g. calling Rift's syncopated kick “four-on-the-floor”); their value here is consistency across five independent clips on the two questions that matter: **no intelligible words**, and **robotic/harsh/muddy vocalise timbre vs clean/bright beds**.

---

## 9. Artifact index (all under `review/audio-round3/`)

| Path | Contents |
|---|---|
| `REPORT.md` | This report |
| `renders/` | 42 fresh WAVs: `mix_*_14`, `bed_*_14`, `duck_*_14`, `long_*_25`, `voicewet_*`, `voicedry_*`, `sfx_surge_*`, `sfx_transition_*`, `sfx_hover`, `sfx_click` |
| `scripts/render.py` | Resumable Playwright offline renderer for the 42 WAVs |
| `scripts/analyze.py` | Independent DSP analysis → `analysis/analysis.json`, `analysis/analysis.txt` |
| `scripts/live_probe.py`, `scripts/live_probe2.py` | Live URL probes → `probes/live_probe.json`, `probes/live_probe2.json`, `.log` |
| `scripts/determinism_probe.py` | Repeat-render hash probe → `analysis/determinism.json` |
| `scripts/blind_transcribe.sh`, `scripts/blind_describe.py` | Blind transcription / blind listening harnesses |
| `probes/blind/` | 7 blind transcripts + logs |
| `probes/blind_desc/` | 7 blind descriptions + logs (one failed attempt for `mix_eternity_14` was retried successfully) |
| `analysis/render_meta*.json`, `renderA.log`, `renderB.log` | Render metadata, timings, console warnings captured during offline renders |
| `analysis/det_bed_a.wav`, `det_bed_b.wav`, `det_duck_a/b.wav` | Repeat-render determinism clips |
