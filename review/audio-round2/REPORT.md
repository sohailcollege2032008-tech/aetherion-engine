# ÆTHERION — Round-2 Independent Audio Audit

**Auditor:** independent audio director / mixing engineer / speech-synthesis reviewer (subagent; did not build the project)
**Target:** live <https://aetherion.sohail-remote.top/> · repo `5070a85` (`js/audio.js` sha256 `d0c8461e…b615640`, identical in repo, `/var/www/aetherion` and live)
**Date:** 2026-12-17 · **Scope:** procedural score, SFX, Oracle vocalise, mix/master, claims accuracy
**Files touched:** only under `review/audio-round2/` (no production file, no `verify/` artifact modified)

---

## 1. Verdict

# NOT PASSED — Overall 6.5 / 10

| # | Category | Score | One-line verdict |
|---|---|---:|---|
| a | Procedural synthesis authenticity / purity | **10 / 10** | Genuinely 100% synthesized Web Audio, zero samples/TTS/network; clean shared-arrangement architecture |
| b | Musical composition & arrangement | **7 / 10** | Coherent harmony, 5 distinct movements, real entries/evolution in Awakening/Orbit/Eternity; Eternity dynamics flat, melodic layers masked by the bed |
| c | Mix / master quality & loudness | **4 / 10** | Loudness/peaks are clean, but the **music-only bed is severely bass-drowned and dark** (centroid 200–336 Hz, treble ≤0.3 %, hats 20–54 dB under bass). The "balanced" full-mix table exists only because the Oracle's frication noise supplies 88–99 % of all >2 kHz energy |
| d | Sound design / SFX / transitions | **7 / 10** | Surge/transitions are key-matched, click-free, well-timed; UI blips nicely quiet; but bright noise-heavy crash/Oracle frication contrasts harshly with the dark bed |
| e | Oracle vocalise design + honest framing | **6 / 10** | Framing is now honest (vocalise + captions, no TTS/word-for-word claim) and real formant synthesis is verified (F0 91–94 Hz, F1/F2/F3 moving); **timbre is noise-forward and blind listeners hear "distorted static / bit-crushed vocoder"**; 4/5 lines fully unintelligible, Act V voice barely above the ducked bed |
| f | Live integration / robustness | **9 / 10** | 32/32 live checks pass under default autoplay policy; all API paths safe, no leaks, no console errors, live = repo; minor: wall-clock captions can race a delayed audio clock under <1 fps starvation |
| g | Verification & claims accuracy | **6 / 10** | Reproducible, well-built harness and corrected Oracle copy — **but it missed the tonal defect that is visible in its own `report.json` (`2_novoice` centroid 294 Hz)**, and README retains several inaccurate claims |

**Why not 10:** the deliverable's central audible artifact — the music bed for 9–10 s of every 14 s and the bed of every act — is bass-drowned and almost devoid of highs; the mix only *measures* balanced while the Oracle's noisy fricatives are playing. The vocalise itself is described by blind listeners as harsh distorted static/vocoder rather than a vocalise. Those are material, user-audible defects, not polish items. Everything else (purity, harmony, transitions, live engine) is strong and should be kept.

> **Environment note.** During the audit the shared 8-core server was heavily loaded (load average ~20–30 from other agents' Chrome/ffmpeg/next processes), and unrelated non-audio working-tree edits appeared at ~09:09–09:13 (`.gitignore`, `css/style.css`, `index.html`, `js/acts.js`, `js/main.js`, `js/shaders.js`, `verify/functional-check.py`) — **not mine**; `js/audio.js` remained untouched (`d0c8461e…`) and the live site still served commit `5070a85`. Offline render timings (2–158 s per render) reflect that contention, not the product. Live page ran at 0.97–1.46 fps under SwiftShader (no GPU).

---

## 2. Method & commands

All renders are **fresh** (nothing quoted from `verify/audio/` except cross-checks):

```bash
# 1) Fresh offline renders via production js/audio.js (review/audio-round2/harness.html)
python3 review/audio-round2/scripts/render_all.py full14 novoice14       # 5 full 14 s + 5 no-voice 14 s
python3 review/audio-round2/scripts/render_all.py voices                # 5 wet + 5 dry voice-only stems (48 kHz stereo)
python3 review/audio-round2/scripts/render_all.py duck sfx switch       # duck-only 14 s (act 2,4), 5 surges, 5 transitions, hover/click, 2 switch scenes
python3 review/audio-round2/scripts/render_all.py long                  # 26 s no-voice Eternity/Orbit, 24 s Awakening
# 2) Independent DSP analysis (numpy + ffmpeg ebur128)
python3 review/audio-round2/scripts/analyze.py > review/audio-round2/analysis/analyze_stdout.txt
# 3) Blind listening (LLM tool, neutral prompt, one at a time)
transcribe review/audio-round2/stems/voice{0..4}_dry.wav --context "Blind listening test…"
transcribe review/audio-round2/renders/act{2,3,4}_full14.wav review/audio-round2/renders/act2_novoice14.wav --context "Blind listening review…"
# 4) Live integration probe (real clicks / keys, MutationObserver timing)
python3 review/audio-round2/scripts/live_probe.py
```

The harness imports the shipped module unchanged and — for SFX/duck-only/switch-scene renders that `renderOffline()` does not expose — imports a copy of the **same source text** with extra exports appended in a Blob module. Production files were never modified.

---

## 3. (a) Procedural synthesis authenticity — 10/10

| Check | Result |
|---|---|
| Samples / audio files / external assets | **None.** No `.wav/.mp3/.ogg/.flac` references, no `fetch(`, `XMLHttpRequest`, `decodeAudioData`, `<audio>`, `new Audio(` in `js/` |
| TTS / speech engines | **None.** No `speechSynthesis`, `SpeechSynthesisUtterance`, AudioWorklet, importScripts, remote module |
| Synthesis primitives in `js/audio.js` | 40 node-creation call sites: `createOscillator`, `createBufferSource` (seeded PRNG noise only), `createConvolver` (procedural stereo IR: damped noise + early reflections + pre-delay, energy-normalised), `createBiquadFilter`, `createWaveShaper`, `createDynamicsCompressor`, `createAnalyser`, `createStereoPanner`, `createDelay` |
| Arrangement sharing | Live `AudioEngine._tick()` (25 ms timer / 140 ms lookahead, 16th-note grid, 96 BPM) and `renderOffline()` both call the same `triggerStep()`; `buildGraph()`/`createSession()` shared |
| API completeness | `start`, `setAct`, `surge`, `uiHover`, `uiClick`, `setMuted`/`muted`, `suspend`, `resume`, `dispose`, `getLevels` (48 log bins + level/bass/mid/treble), `act`, `started` — all present and exercised live |
| Determinism | Offline no-voice render matches shipped `verify/audio` to −108.7 dBFS RMS (98.55 % identical samples); full mixes with voice differ only at −47…−50 dBFS RMS (corr ≥0.9996) due to Web Audio's non-bit-exact summing — harmless |
| Purity nits | `makeTransient()` uses `Math.random()` for the SFX noise offset (procedural randomness, fine); "formant speech synthesizer" wording in internal comments only |

No purity or authenticity problem exists. (The mix/timbre defects below are tuning, not fake samples.)

---

## 4. (c) Mix / master — the central finding

### 4.1 Loudness, peaks, format (fresh 14 s renders, stereo 48 kHz)

| Act | LUFS (I) | LRA | True pk dBFS | Sample pk dBFS | RMS dBFS | Crest dB | Centroid Hz | Onsets/s | Stereo corr | Side/Mid dB | Clipped |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0 Genesis | −14.4 | 4.9 | −2.3 | −2.3 | −17.5 | 15.2 | 1434 | 4.4 | 0.78 | −9.1 | 0 |
| 1 Awakening | −15.0 | 5.7 | −2.8 | −2.9 | −17.6 | 14.7 | 891 | 6.3 | 0.88 | −12.0 | 0 |
| 2 Orbit | −13.9 | 4.2 | −2.2 | −2.4 | −16.8 | 14.4 | 994 | 8.0 | 0.93 | −14.2 | 0 |
| 3 Rift | −13.3 | 3.7 | −1.9 | −2.0 | −16.5 | 14.5 | 1464 | 8.2 | 0.90 | −12.8 | 0 |
| 4 Eternity | −14.1 | 2.9 | −2.5 | −2.6 | −16.2 | 13.7 | 712 | 7.1 | 0.93 | −14.7 | 0 |

Loudness targets, true-peak ceiling and clipping hygiene are met (peaks ≤ −1.9 dBFS, 0 clipped, DC ≈ 0). Onsets/s differs from the README's detector by ±0.3–1.7 (methodology sensitivity: my flux threshold/merge logic) — loudness/peak numbers match the shipped table to 0.1.

**Raw band power % of the 14 s full mix (voice included)** — matches README:

| Act | sub 20–60 | bass 60–160 | lowmid 160–500 | mid 500–2k | highmid 2–5k | treble 5–12k | air 12–20k |
|---|---:|---:|---:|---:|---:|---:|---:|
| 0 | 18.6 | 13.8 | 35.0 | 12.7 | 9.2 | 9.0 | 1.7 |
| 1 | 8.6 | 32.7 | 32.4 | 14.0 | 7.5 | 3.9 | 0.9 |
| 2 | 3.1 | 41.7 | 24.1 | 16.9 | 8.8 | 4.5 | 0.9 |
| 3 | 5.6 | 21.7 | 35.5 | 18.8 | 6.8 | 10.1 | 1.5 |
| 4 | 20.4 | 40.2 | 17.3 | 12.5 | 6.0 | 2.9 | 0.7 |

### 4.2 The same 14 s with the Oracle removed (`includeVoice:false`) — **the bed is bass-drowned and dark**

| Act | Centroid Hz | Raw bands sub/bass/lowmid/mid/highmid/treble/air | A-weighted treble+air % | Bass+sub % | >2 kHz % |
|---|---:|---|---:|---:|---:|
| 0 Genesis | **200** | 23.1 / 28.6 / 44.4 / 3.6 / 0.4 / **0.0 / 0.0** | 0.0 | 51.6 | 0.4 |
| 1 Awakening | **229** | 13.3 / 44.7 / 33.2 / 8.4 / 0.1 / **0.2 / 0.1** | 1.6 | 58.0 | 0.4 |
| 2 Orbit | **294** | 5.8 / 57.8 / 23.0 / 11.8 / 1.2 / **0.3 / 0.1** | 1.3 | 63.6 | 1.6 |
| 3 Rift | **336** | 10.1 / 30.3 / 42.0 / 16.6 / 0.7 / **0.3 / 0.1** | 1.2 | 40.4 | 1.1 |
| 4 Eternity | **248** | 24.6 / 54.0 / 11.0 / 8.8 / 1.3 / **0.3 / 0.1** | 2.1 | 78.6 | 1.7 |

Music-only band RMS (time-domain brickwall FFT, dBFS, no-voice 14 s):

| Act | sub 20–60 | bass 60–160 | lowmid 160–500 | mid 500–2k | highmid 2–5k | treble 5–12k | air 12–20k | bass − treble gap |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 0 | −24.3 | −24.2 | −21.9 | −32.8 | −42.5 | −78.0 | −95.4 | **53.8 dB** |
| 1 | −26.3 | −21.9 | −23.0 | −29.0 | −48.4 | −44.5 | −48.5 | **22.6 dB** |
| 2 | −29.4 | −19.5 | −23.5 | −26.5 | −36.2 | −42.9 | −47.9 | **23.4 dB** |
| 3 | −26.6 | −22.0 | −20.6 | −24.6 | −38.6 | −42.0 | −48.4 | **20.0 dB** |
| 4 | −24.1 | −18.1 | −25.6 | −26.6 | −35.1 | −41.1 | −47.3 | **23.0 dB** |

Pre-voice `[0.2, 2.2 s]` (i.e. what the live page plays on Enter before she speaks) is identical to no-voice to −112 dBFS: centroids 205 / 218 / 233 / 364 / **173** Hz; bass+sub 49.5 / 53.5 / 76.9 / 36.1 / **86.6 %**; energy >2 kHz 0.55 / 0.04 / 0.59 / 1.03 / 0.75 %. Post-voice `[after speech + 0.9 s → 14 s]`: centroids 194 / 256 / 335 / 361 / 305 Hz.

**Who owns the treble?** During the Oracle window the full-mix centroid jumps to 3138 / 2312 / 2497 / 3412 / 1719 Hz (vs music-only 201 / 200 / 260 / 305 / 234 Hz in the same window), and the Oracle supplies **99.3 / 99.9 / 97.8 / 98.4 / 92.9 %** of the >2 kHz excess power. **98.8 / 97.1 / 91.1 / 94.1 / 87.7 %** of the whole 14 s >2 kHz energy sits inside her 4–5 s window (which is only ~31 % of the clip). High-band lift when she speaks: **+52.8 / +34.6 / +21.9 / +21.1 / +16.6 dB** in 4.5–12 kHz.

**Visual confirmation:** `analysis/spec_act2_full14.png` vs `analysis/spec_act2_novoice14.png` — the bottom 20–170 Hz is saturated white/yellow while everything above 2 kHz in the music-only render is near-black; in the full mix the only bright broadband content is the orange noise columns between 2.3–5.8 s (the Oracle).

**The shipped verification contains this too:** `verify/audio/report.json` → `tracks["2_novoice"]` has `spectral_centroid_hz: 294.1` and bands `[5.83, 57.81, 23.01, 11.75, 1.24, 0.26, 0.08]`. The fact was measured but never turned into a check or mentioned in the README, whose band table only shows the voice-inclusive mix and concludes "Master tonal balance (sub tame, presence/air lift)".

**Code causes (for the implementers):** kick 0.82–0.95 gain with 36–46 Hz sine body (Eternity kick 0.95, 0.72 s decay at 36 Hz) + bass 0.52 with 0.72 sub sine + 2-bar sub drones 0.19–0.30; low-mid pads/choir overlapping bass; master low shelf only −7.5 dB at 115 Hz while hats (0.045–0.076) and bells (0.052–0.08) are 10–15 dB too quiet in the mix; glue compressor (thr −18, ratio 2.8, attack 14 ms, release 240 ms) is driven by the kick/sub and pumps the upper layers down. A live probe corroboration: right after Enter on Act 0, `getLevels()` reported `bass 0.80, mid 0.36, treble 0.00`.

### 4.3 Ducking & voice-to-bed margin

| Measurement | Act III Orbit | Act V Eternity |
|---|---:|---:|
| Duck-bus nominal gain | 0.50 (−6.02 dB) | 0.50 (−6.02 dB) |
| **Measured output reduction while speaking** (duck-only vs no-voice, same music) | **−4.25 dB** | **−4.17 dB** |
| Pre-voice / post-release level diff | 0.00 / 0.00 dB | 0.00 / 0.00 dB |
| Voice wet stem vs ducked bed, broadband RMS | **+4.7 dB** | **+2.4 dB** |
| Voice vs ducked bed, 250–4500 Hz | **+10.2 dB** | **+9.4 dB** |
| Voice vs ducked bed, 1–4.5 kHz | +14.2 dB | +11.3 dB |
| Short-term (300 ms) SNR median [p10, p90] | +4.8 dB [2.9, 6.4] | **+2.4 dB [−4.8, 7.0]** |

The glue compressor recovers ~1.8 dB of the duck, so the music actually drops ~4.2 dB at the master output. In Eternity the voice is only ~2.4 dB above the ducked bed broadband and drops **below** the bed in ~10 % of 300 ms windows (p10 = −4.8 dB). README's "she sits ~5–6 dB above the ducked bed" is not supported as a single figure: broadband it is +4.7 dB (Orbit) to +2.4 dB (Eternity); the speech band is ~+9.4–10.2 dB over the ducked bed.

---

## 5. (b) Composition, harmony, arrangement

**Static chord/harmony verification (from arrangement metadata):**

- All 20 chords: every arp note is a chord tone (`arp_in_chord = true` everywhere); every bass root is a chord tone.
- Leads in chord **except two colour tones**: Orbit `Bbmaj7` has a non-accented 16th `G5` (13th/6th passing note, step 11); Eternity `Gadd9` lead uses `E5`/`F#5` (6th/maj7 colour over G). Musically acceptable.
- Bass root check (low band 38–180 Hz per chord window, no-voice 14 s): peak note matches root for all windows except Orbit where the 5th/octave peaks (A2 over Dm, F2 over Bb, C3 over F) — root energy share 0.36–0.47, root+5th 0.77–0.86 there; Genesis 0.58–0.72 root (0.66–0.83 root+5th), Awakening 0.68–0.76 (0.81–0.95), Rift 0.28–0.45 (0.51–0.62), Eternity 0.75–0.90 (0.89–0.91). Harmony/bass alignment is coherent.
- **D-minor → D-major lift verified:** chroma top-5 — Genesis `A D F E A#`, Awakening `C F A G D`, Orbit `F A C D A#`, Rift `A D E C F`, Eternity **`D B F# G C#`**. Major-third share `F#/(F#+F)` = 0.21 / 0.24 / 0.24 / 0.38 / **0.78**. Eternity's Dadd9–Bm11–Gadd9–Aadd9 lift is real and measurable.
- **96 BPM grid verified:** onset-flux ACF at 16th 0.155 s / 8th 0.3125 s / beat 0.625 s = Genesis 0.486/0.424/0.463, Awakening 0.441/0.580/0.519, Orbit **0.613/0.590/0.591**, Rift **0.606/0.562/0.568**, Eternity 0.242/0.375/0.334 (half-time; 8th-note pulse strongest). 16th-grid flux concentration vs mean: 1.6 / 3.1 / **3.9** / **3.8** / 2.6×.

**Evolution across bars (no-voice, 2.5 s bars; Awakening 9 bars, Orbit 10, Eternity 10, Genesis/Rift 5 bars available from 14 s):**

| Act | Bars | RMS dB per bar | >2 kHz dB per bar | Onsets per bar | Δ first→last (RMS / mid / high / onsets) |
|---|---:|---|---|---|---|
| 0 Genesis | 5 | −19.7 −17.7 −18.5 −18.0 −18.3 | −22.6 −21.3 −21.4 −21.0 −25.5 | 23 27 33 32 27 | +0.5 / +0.5 / −1.3 dB / +4.5 |
| 1 Awakening | 9 | −20.3 −19.3 −18.0 −19.1 −16.4 −16.6 −17.4 −17.1 −16.7 | −33.8 −30.2 −30.2 −27.5 −16.3 −25.3 −24.5 −21.9 −15.4 | 3 3 7 8 19 15 15 16 21 | **+2.2 / +1.8 / +8.6 dB / +11.5** |
| 2 Orbit | 10 | −17.3 −17.2 −17.6 −17.4 −16.5 −16.5 −17.2 −17.1 −16.8 −16.9 | −20.1 −18.0 −15.8 −18.5 −11.1 −14.2 −12.2 −15.9 −12.2 −15.1 | 15 15 15 16 18 15 23 23 25 23 | +0.4 / +0.6 / **+4.3 dB** / **+8.3** |
| 3 Rift | 5 | −16.8 −16.9 −17.0 −17.0 −16.5 | −17.4 −17.6 −18.1 −17.4 −14.7 | 16 16 15 19 21 | +0.1 / +0.3 / +1.5 dB / +4.0 |
| 4 Eternity | 10 | −15.0 −17.6 −15.1 −16.7 −15.3 −17.9 −15.2 −17.8 −14.8 −17.0 | −16.2 −13.9 −14.4 −13.7 −12.6 −13.9 −14.6 −12.7 −11.2 −12.0 | 11 9 11 12 21 17 16 19 22 16 | **−0.1** / +0.7 / +1.9 dB / +7.5 |

- Awakening's multi-phase build (heartbeat → ticks → arp → bass → choir → riser/crash/fill) is real: onsets 3→21/bar, >2 kHz +8.6 dB.
- Orbit develops: lead enters phase 1, octave layers, ghost shakers, denser arps (onsets 15→25). Rift is cyclic by design (1-bar chords, acid pattern A/B/C, 4-bar crashes); Genesis unfolds over 4-bar stages (only stage 0→1 fits in 14 s; its 22 s act was not rendered in full).
- Eternity is **flat in macro-dynamics** (−0.13 dB RMS over 10 bars; RMS alternates with the 2-bar chord cycle: D/G/A chords with long sub roots are louder than Bm11). The "lift" is only +1.9 dB in >2 kHz and +7.5 onsets/bar; with the mix as it stands, the choir/pad/lead growth is not translating to audible energy.
- Pairwise distinctness (full mix): band L1 0.28–0.67; centroids 712–1464 Hz; chroma distance 0.065–0.335; onset-rate deltas up to 3.65/s. All five acts are genuinely distinct in score and timbre.

**Composition verdict:** the arrangement data is thoughtful and coherent; it is undermined by a mix that hides the plucks/leads/bells/hats under kick+sub. Score 7/10.

---

## 6. (e) Oracle vocalise — acoustic verification, listening, honesty

### 6.1 Acoustic measurements (my fresh renders)

| Act | Duration | Wet active % / RMS dBFS / peak | F0 median [p10–p90] Hz | F0 slope Hz/s | F1 / F2 / F3 medians (cepstral, frames) | Dry tail (wet tail) | Dry energy >2.5 kHz |
|---|---:|---|---:|---:|---|---:|---:|
| 0 Genesis | 4.30 s | 100 % / −17.2 / −2.5 | 93.0 [87.6–98.1] | −2.44 | 492 / 1711 / 2648 (147) | −56.5 (−39.1) | **48.3 %** |
| 1 Awakening | 3.65 s | 97 % / −17.3 / −2.9 | 93.6 [85.9–99.6] | −4.47 | 469 / 1406 / 2648 (133) | −55.8 (−40.5) | **35.6 %** |
| 2 Orbit | 4.15 s | 100 % / −17.2 / −2.5 | 93.3 [85.7–99.6] | −3.24 | 469 / 1734 / 2648 (147) | −53.5 (−39.1) | **40.1 %** |
| 3 Rift | 4.70 s | 100 % / −17.0 / −2.5 | 90.6 [85.0–97.0] | −1.47 | 469 / 1711 / 2672 (152) | −53.3 (−39.8) | **54.6 %** |
| 4 Eternity | 5.05 s | 98 % / −18.0 / −3.0 | 91.6 [86.7–97.4] | −1.64 | 422 / 1852 / 2672 (173) | −50.3 (−41.5) | **29.2 %** |

- Real formant synthesis confirmed: deep 91–94 Hz glottal F0 with declination, moving F1 (two modes: ~420–490 Hz mostly; LTA peaks include 328/410/504/551 Hz), F2 modes around 1.0–1.25 kHz (AH/AA/AO) and 1.7–1.9 kHz (EH/IH/EY), F3 ~2.65 kHz. Long-term average spectra: Genesis peaks 422/492/961/1078/1172 Hz; Orbit 410/492/1020/1055/1172; Awakening 328/422/504/949/1242; Eternity 328/410/480/984/1020. Vowel-tract behaviour is genuine, not a saw through one static filter.
- Duration/activity: all warm and bright stems active 97–100 %; wet tail decays ~−39…−41 dBFS 0.2–0.6 s after the line (reverb present), dry tail −50…−56 dBFS.
- **Timbre is noise-heavy:** 29–55 % of the *dry* voice's energy is above 2.5 kHz (Rift 4.5–12 kHz alone = 35.8 %; Genesis 26.8 %), from the frication/breath noise layer (`nGain` 0.6–0.95 bursts, 0.5–0.95 fricatives, 0.022 breath) sitting against a voiced path through narrow Q 6.8–11 bandpasses, then further boosted by voice EQ +3.2 dB @2.8 k and +2.2 dB @5.2 k. The wet stems' centroids are 2204–4090 Hz.

### 6.2 Blind listening (transcribe / Gemini-4-Hydrogen, neutral prompt, one at a time; LLM tool, Arabic bias, may hallucinate)

| Stem | Truth | What the tool reported |
|---|---|---|
| Act 0 dry | "Before the first light, there was the engine." | **[غير واضح]** "non-lexical distorted robotic vocalization, **rhythmic bursts of static noise**, electronic synth texture; no clearly intelligible words… heavily processed, metallic, bit-crushed and vocoded low-pitched synthetic voice" |
| Act 1 dry | "We gave it a heart of fire." | **[غير واضح]** "مفيش كلمات مفهومة… نبضات صوتية إلكترونية غير لفظية… heavily distorted/vocoded… hiss" |
| Act 2 dry | "Every orbit bends the shape of time." | **[غير واضح]** "choppy, unintelligible speech-like syllables / vocoded synth texture; no intelligible words… heavily distorted, metallic, **bit-crushed** and vocoded robotic voice texture" |
| Act 3 dry | "Step closer. The horizon is listening." | **"Step closer."** [غير واضح] — "heavily processed, robotic, vocoded voice… metallic distortion, electronic clicks, and faint synth/static texture" |
| Act 4 dry | "Made of nothing. Built to be remembered." | **[synth drone and rhythmic static/glitch bursts]** [غير واضح] — "heavily vocoded, bitcrushed, and robotic… **harsh electronic synth textures and percussive static noise** that render the syllables unintelligible" |

- Only Act 3 yielded any words (2/7 content words: "Step closer."); 4/5 lines were wholly unintelligible. The shipped `verify/audio/voice_act2_orbit_dry.transcript.md`'s earlier lucky reading ("Their orbits bend the shape of time.") **did not reproduce** on my fresh stem — consistent with README's statement that blind passes did not reliably recover the words.
- **Honesty about the tool:** when asked for tonal balance, the same LLM called `act2_novoice14` "warm and well balanced… crisp hi-hats clearly audible" and claimed a "brighter upper-register lift ~00:09–14" in the full mix — both contradicted by measurements (music-only centroid 294 Hz, treble 0.3 %, no post-voice lift) and the spectrogram. Its tonal-balance claims were therefore discarded; its speech/intelligibility reports agree with the noise measurements and are reported as supporting, not sole, evidence.
- Full-mix listening notes: Act 2/4 voice "sits quite prominently upfront… somewhat jarring against the smooth ambient bed"; Act 3 "dark, warm, slightly bass/low-mid heavy"; Act 4 "drums understated, hi-hats faint… voice more forward in midrange".

### 6.3 Voice-in-mix verification (full vs no-voice, aligned wet stem) — all five acts

| Act | Diff RMS pre-voice dBFS | Diff during speech dBFS | Diff onset s | Envelope corr 250–4500 Hz | Best lag | Lift 250–4500 Hz | Lift 1–4.5 kHz | Lift 4.5–12 kHz |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 0 | −112.8 | −15.9 | 2.30 | **0.974** | 0 ms | +5.66 dB | +12.9 dB | +52.8 dB |
| 1 | −113.1 | −16.2 | 2.30 | **0.978** | 0 ms | +6.16 dB | +15.5 dB | +34.6 dB |
| 2 | −111.9 | −16.1 | 2.30 | **0.981** | 0 ms | +5.76 dB | +9.7 dB | +21.9 dB |
| 3 | −61.9* | −15.9 | 2.32 | **0.967** | 0 ms | +2.56 dB | +9.3 dB | +21.1 dB |
| 4 | −52.4* | −16.5 | 2.36 | **0.986** | 0 ms | +4.99 dB | +6.9 dB | +16.6 dB |

\* Acts 3–4 full-vs-no-voice difference is not zero before speech because adding the voice chain perturbs Web Audio's non-bit-exact output at ~−52/−62 dBFS (35–40 dB under the music; inaudible; post-voice residual −58/−44.5 dBFS). The aligned envelope correlation at 0 ms lag (0.967–0.986) proves voice content is present exactly where scheduled.

### 6.4 Honesty of framing

- **index.html is honest** (checked at commit `5070a85` / live): "our own formant vocal **synthesiser** … **a deep, otherworldly vocalise** carrying five original transmissions; the exact words appear in the synced captions. **No recorded samples, no speech engine, no TTS.**"; about-foot: "The vocalise is a stylised synthetic voice, **not a speech engine**; the transmissions are written out in the captions."; intro: "SOUND + ORACLE VOICE SYNTHESISED LIVE", "GENERATIVE / FORMANT".
- **README is honest about intelligibility** (line 75: "not `speechSynthesis`, not TTS, not a sample… presented honestly as a deep, otherworldly synthetic vocalise… blind passes did not reliably recover every word… no 'word for word' claim").
- Leftover wording nits (non-blocking): README line 74 "all sound **and speech** is computed in `audio.js`"; internal comments "per-phoneme formant **speech** synthesizer" (`audio.js` lines 6, 312, 1530); README "Five oracle stems (**4.3–5.1 s** each including pauses)" — actual durations are **3.65, 4.15, 4.30, 4.70, 5.05 s**; README "sits **~5–6 dB** above the ducked bed" — measured +4.7/+2.4 dB broadband (Orbit/Eternity), +10.2/+9.4 dB in 250–4500 Hz.
- **Design verdict:** the formant engine and the caption-carried-text framing are sound, but the delivered timbre does not match the intended "deep, otherworldly vocalise": noise/frication dominates (40–55 % of dry energy >2.5 kHz) and blind listeners describe static, glitches and bit-crushing. It also triggers the bed's treble deficit. (e) = 6/10.

---

## 7. (d) SFX, transitions, switch scenes

| Asset | Peak dBFS | RMS dBFS | Active (−35 dB) s | Centroid Hz | Sub % | Key-match (bell-window chroma in expected pcs) |
|---|---:|---:|---:|---:|---:|---:|
| hover | −38.9 | −63.4 | 0.05 | 1582 | — | quiet as intended |
| click | −34.7 | −57.0 | 0.07 | 1140 | — | quiet as intended |
| surge act 0 / 1 / 2 / 3 / 4 | −13.2 / −13.2 / −13.9 / −13.5 / −13.5 | −33.4 / −33.1 / −33.4 / −33.4 / −33.2 | 2.54–2.55 | 2045–2297 | 7.1–7.8 | 0.836 / 0.893 / 0.885 / 0.911 / 0.898 |
| transition 0→1 / 1→2 / 2→3 / 3→4 / 4→0 | −9.6 / −11.9 / −11.3 / −11.8 / −11.8 | −32.3 / −32.3 / −32.6 / −32.2 / −32.3 | 3.70–3.84 | 3287–3716 | 23.0–24.0 | 0.961 / 0.959 / 0.958 / 0.957 / 0.576* |

\* 4→0 destination is Genesis, whose "arp" falls back to chord notes (D3 F3 A3 E4); top pcs were C D A E C# (C/C# from low partials) — still D-minor chord-consistent.

- Surges: rising filtered sweep + noise whoosh + sub thump + splash + 5-note chime arp in the act's key — verified all five keys.
- Transitions: deep impact (f0 92→30 Hz), reverse swell, riser, crash at +0.74 s, 4-note sparkle cluster + root chime in destination key — verified 0.96 key hit for transitions into acts 1–4.
- **Switch scenes** (simulated live `setAct` crossfade, old act fades 1.25 s while new act starts at +0.045 s + transition SFX + destination Oracle at +2.4 s):
  - `2→4` at 4.0 s: RMS envelope before −28.4 dB → 0–0.1 s −15.3 → 0.25–0.5 s −13.7 → 0.6–1.0 s −14.2 → 1.3–1.8 s −15.9 → destination voice window −17.3 dBFS. Minimum during the 1.25 s crossfade −30.8 dBFS at 4.0 s (no dead gap); max sample step at switch 0.057 vs file p99.9 0.385 (no click).
  - `0→1` at 3.2 s: before −26.7 → −23.1 → −20.4 → −19.5 → −19.9 → −16.4 dBFS; min −31.2 dBFS at 3.3 s; step 0.058 vs p99.9 0.361.
- Judgment: design and key-integration are good; the only issue is that these bright, noisy crashes/risers (centroids 3.3–3.7 kHz) are the *only* upper-band events in the score besides the Oracle — another symptom of the bed's treble deficit. 7/10.

---

## 8. (f) Live integration — https://aetherion.sohail-remote.top/

Files: `js/audio.js`, `js/main.js`, `index.html` live hashes = repo `5070a85` (`audio.js` also = `/var/www/aetherion`). 11 requests total (10 unique, all same-origin), HTTP 200, HSTS/nosniff/referrer/permissions headers present.

**Default autoplay policy (no `--autoplay-policy` flag), real click on ENTER — 32/32 checks PASS:**

| Check | Evidence |
|---|---|
| Pre-enter | `AudioEngine` constructed with no AudioContext (`ctx=none`), levels zeros with 48 bins; `surge/setAct/setMuted` safe no-ops |
| Enter (real click) | context `running` at 44.1 kHz, scheduler timer on, session started, levels within 2.2 s: level 0.113, bass 0.798, mid 0.363, **treble 0.000** (live corroboration of the dark bed), binsMax 209 |
| Caption Act I | shown at `actTime 2.30 s`, 2.36 s after click, text exact ("Before the first light, there was the engine."), voice scheduled `sessionStart + 2.400 s`; audio-clock offset 0.76 s at 1.38 fps (audio thread lagging wall clock under starvation) |
| Act clock | Δact/Δwall = **1.000** over 5 rAF frames |
| HUD spectrum | 4 live canvas snapshots (1 s apart) all non-blank and hash changes (pixel data tracks analyser); muted snapshots also non-blank and changing (fallback envelope) |
| Key `3` → Orbit | actIndex 2, title Orbit, `audio.act=2`, old session count 1 → 0 after 2.5 s (cleanup), one new voice scheduled at +2.4 s, levels non-zero, caption at `actTime 2.37 s` with exact text |
| Mute / unmute (`M`) | muted: `audio.muted=true`, levels all 0 / bins 0, UI "SOUND OFF"; unmuted: levels 0.245 / binsMax 213 restored |
| Space surge | `_lastSurgeAt` −10 → 25.53, `app.surge` 0.65, levels 0.196 sustained |
| Suspend / resume | state `suspended`, levels 0 → `running`, levels 0.130 restored, `_ticks` continue (972 → 1009) |
| Rapid act switches (4,5,2,4 in 140 ms steps) | ends on Rift, `_oldSessions=0`, one voice, context running |
| Dispose | `started=false`, `_ctx=null`, timer cleared, oldSessions 0, levels 0; post-dispose calls safe; **restart `start(2)` works**: running, act 2, levels 0.143 / binsMax 207 |
| Hygiene | console errors 0, page errors 0, failed requests 0, external requests 0 |

**With the task-specified flags (`--autoplay-policy=no-user-gesture-required …`) — 30/32:** all functional checks pass except two caption-clock checks in a pass where the host was starved (rAF 0.97 fps, page load 8.3 s): `ctx.resume()` completed ~5.5 s after the click, the wall-clock act clock started at click, so the caption fired at `actTime 6.47 s` / `sinceClick 13.2 s` (still within the 2.22–7.95 s window) while the audio clock was at 12.0 s. Environment artifact of CPU starvation — but it exposes a minor design coupling: **captions/act clock run on wall time, audio on the AudioContext clock**; if the audio thread is delayed, captions can lead the voice by seconds. Tying the caption clock to the audio session clock (or clamping to session start) would make it robust even at <1 fps.

---

## 9. (g) Verification & claims accuracy

| Claim (README / artifacts) | Measured / found | Verdict |
|---|---|---|
| Pure Web Audio, no samples/TTS/libraries/assets | Confirmed in code, grep, network log (0 external) | ✅ |
| 96 BPM, 5 acts, D minor → D major lift | ACF/grid + chroma F# share 0.78 in Eternity vs 0.21–0.38 | ✅ |
| "33/33 checks pass" (`verify/audio-check.py`) | `report.json`: 33/33 true; 248 s; fresh renders reproduce artifacts (corr ≥0.9996, no-voice −108.7 dBFS) | ✅ reproducible |
| Oracle: 5 transmissions at +2.4 s, captions synced, ducking 50 % | Schedules verified; captions exact; duck bus 0.50; **measured output duck −4.2 dB** | ⚠️ wording (nominal vs measured) |
| "Acoustic measurements confirm she sits **~5–6 dB** above the ducked bed" | Broadband: **+4.7 dB** (Orbit), **+2.4 dB** (Eternity, p10 −4.8 dB); 250–4500 Hz: +10.2 / +9.4 dB | ❌ overstated for Eternity / band conflation |
| "Five oracle stems (**4.3–5.1 s** each including pauses)" | Actual: **3.65, 4.15, 4.30, 4.70, 5.05 s** | ❌ minor factual error |
| "F0 median 90–94 Hz, 10–90th 84–100 Hz" | 90.6–93.6 Hz; [85.0–99.6] | ✅ |
| Act III voice-in-mix r = 0.983 @0 ms; +5.8 dB 250–4.5k; +3.9 mid; +9.6 presence | Mine: r 0.981 @0 ms; +5.76; (500–2k +4.66); (1–4.5k +9.70) | ✅ |
| Band-split table + "Master tonal balance (sub tame, presence/air lift)" | Table is the voice-inclusive mix; **music-only bed has centroid 200–336 Hz, treble 0.0–0.3 %, air 0.0–0.1 %, bass−treble gap 20–54 dB**; Oracle supplies 93–99 % of >2 kHz power | ❌ misleading; verification blind spot (own `2_novoice` report entry shows centroid 294 Hz) |
| "all sound **and speech** is computed in audio.js" (line 74) | No speech engine; vocalise only | ⚠️ wording nit |
| "blind passes did not reliably recover every word… no word-for-word claim" | My blind run: 4/5 unintelligible, 1/5 "Step closer." only | ✅ honest |
| Offline verification covers each act | Renders are **14 s = 5.6 bars**, acts are 22–26 s (8.8–10.4 bars); Eternity's phase-3 lift (bar 6+) and Awakening's later phases were untested by the shipped check; I rendered 24–26 s for acts 1, 2, 4 | ⚠️ gap (partly closed here) |
| SFX / transitions / duck depth / crossfades verified | Not covered by shipped audio checks; verified here | ⚠️ gap |
| Live 29/29 + 70/70 functional | Shipped reports contain 29/29 and 70/70; my independent live probe 32/32 (default policy) | ✅ |

Additional verification weaknesses observed: `voice_in_mix_absent_without_voice` accepts pre-diff < −45 dBFS although acts 3–4 residual is −52/−62 dBFS (explained only in a comment); `acts_lufs_-20_to_-13` is a very wide band; `acts_differ` thresholds are lenient; no music-only or voice-timbre checks. The harness itself is clean, reproducible and well documented.

---

## 10. Prioritized fixes

### P0 — Mix tonal balance (the ship-blocker)
1. **Rebalance the music bed** so music-only renders land in a normal range (target: music-only centroid ≥ 500–900 Hz for acts 1–4; A-weighted treble+air ≥ 5–10 % in beat acts; bass−treble band RMS gap ≤ ~12–15 dB instead of 20–54 dB):
   - Cut low end: kick gains 0.82–0.95 → ~0.55–0.65, Eternity kick decay 0.72 → ~0.45 s and f1 36 → 42–46 Hz; bass `gain` 0.52 → ~0.34–0.38 and sub layer 0.72 → ~0.5; sub drones 0.27–0.30 → 0.15–0.18; master low shelf −7.5 → −10…−12 dB @110–120 Hz; consider master HPF at 28–32 Hz.
   - Lift upper layers 8–12 dB in relative level: hats 0.045–0.076 → 0.16–0.26, bells 0.052–0.08 → 0.12–0.18, plucks 0.175 → 0.28–0.36, leads 0.17 → 0.26–0.30, choir/pads presence +3–6 dB; high-pass pads/arp/choir/bells at 120–180 Hz so they stop masking under bass.
   - Soften pump: glue compressor ratio 2.8 → 2.0, attack 14 → 25–30 ms (or sidechain-HPF), so kick/sub don't duck the mids/highs.
2. **Re-verify tonal balance on MUSIC-ONLY renders** (pre-voice, post-voice, full no-voice) with hard thresholds in `verify/audio-check.py`; add the music-only rows to the README table and label the existing table as voice-inclusive.

### P0/P1 — Oracle timbre
3. **Rebalance glottal vs noise path:** reduce frication/aspiration/burst gains by ~8–12 dB (`ustop` burst 0.6 → ~0.2, asp 0.33 → ~0.1; fric `an` 0.5–0.95 → 0.15–0.3; `aff` burst 0.36–0.5 → 0.15–0.2; breath 0.022 → 0.008–0.012), low-pass the noise path around 4.5–5 kHz (instead of raw 6.6 kHz band-pass), dial voice EQ presence +3.2 → +1.0 dB and air +2.2 → 0 dB. Target: dry energy >2.5 kHz ≤ ~20–25 % (currently 29–55 %); blind listeners describe voice/vocalise, not static/bit-crushed noise.
4. **Smooth the vocalise:** slower vowel-to-vowel formant/amplitude transitions, longer carries on vowels between consonants (less chopped "burst-static" cadence), optionally add a 4th formant and a sustained vowel-choir underside; keep the verified deep F0 and F1/F2/F3 movement. Fix Eternity intelligibility/audibility separately by either deeper duck (e.g. 0.40 in Act V) or raising her by ~2–3 dB.

### P1 — Claims & verification
5. **Fix README text:** stem durations 3.65–5.05 s; replace "~5–6 dB above the ducked bed" with measured per-act/broadband vs 250–4500 Hz numbers and "duck bus 50 % → measured −4.2 dB at output"; change "all sound and speech" → "all sound and the Oracle vocalise"; rename internal "speech synthesizer/scheduler" comments to vocalise/formant voice; add a music-only balance row/section to the README audio table.
6. **Extend `verify/audio-check.py`:** music-only tonal checks; SFX/transition key-hit & no-click checks; switch-crossfade continuity; duck-depth + voice-to-bed margin per act; 14 s renders → full act durations (22–26 s) or at least 10-bar renders; make the voice-in-mix pre-diff check robust to the −52/−62 dBFS renderer residual.

### P2 — Robustness & musical polish
7. **Caption clock vs audio clock:** once the audio session starts, drive caption gating (and optionally auto-tour timing) from `sessionStartedAt + audioCtx.currentTime` or offset the wall clock by the session-start delay; ensure a caption cannot be skipped when rAF interval exceeds the window. This makes captions safe even at <1 fps / starved audio threads.
8. **Eternity macro-dynamics:** −0.13 dB RMS from bars 1–4 to 7–10; add a real dynamic arc (reduced opening, fuller lift at bars 6–9 with choir octave + bells + lead) — it will only matter once fixes 1–2 let the upper layers through.

---

## 11. Artifacts (all under `review/audio-round2/`)

| Path | Contents |
|---|---|
| `REPORT.md` | this report |
| `harness.html` | independent render harness (imports production `js/audio.js`, instrumented copy only for SFX/internals) |
| `scripts/render_all.py`, `scripts/render_all.log` / `render_long.log` | render driver + logs |
| `scripts/analyze.py`, `analysis/analyze_stdout.txt`, `analysis/results.json` | full numeric results (loudness, bands, tonal balance, chroma, tempo/grid, bass roots, evolution, Oracle formants/F0/LTA, voice-in-mix, ducking, SFX, switch scenes, reproducibility) |
| `scripts/live_probe.py`, `analysis/live_probe.json` | live integration probe (default autoplay policy + flags pass) |
| `renders/act{0..4}_full14.wav`, `act{0..4}_novoice14.wav` | fresh 14 s stereo 48 kHz renders (with / without Oracle) |
| `renders/act{1,2,4}_novoice_full.wav` | longer no-voice renders (24 / 26 / 26 s) for evolution |
| `renders/act{2,4}_duckonly14.wav` | ducking-only renders (no voice) |
| `renders/sfx_surge_act{0..4}.wav`, `sfx_transition_{0..4}to{next}.wav`, `sfx_hover.wav`, `sfx_click.wav`, `switch_2to4.wav`, `switch_0to1.wav` | SFX / transition / switch-scene renders |
| `stems/voice{0..4}_wet.wav`, `stems/voice{0..4}_dry.wav` | Oracle wet & dry stems + `*.transcript.md` blind transcripts |
| `renders/act{2,3,4}_full14.transcript.md`, `renders/act2_novoice14.transcript.md` | blind listening notes on full mixes / bed |
| `analysis/spec_act2_full14.png`, `analysis/spec_act2_novoice14.png` | spectrogram comparison (music-only vs full mix, Act III) |
| `renders/manifest.json` | render manifest with SHA-256 of every WAV + arrangement metadata |
