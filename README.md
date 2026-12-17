# ÆTHERION — The Impossible Engine

**A living instrument of light, gravity and sound — forged from pure mathematics and running live in your browser.**

### ▶ Live: **https://aetherion.sohail-remote.top/**

[![ÆTHERION — The Impossible Engine](docs/cover.jpg)](https://aetherion.sohail-remote.top/)

No Three.js. No libraries. No frameworks. No images, textures, models, fonts, audio samples, or network calls.
One HTML file, one hand-written stylesheet, seven ES modules. Every pixel and every waveform is computed at runtime.

---

## What it is

**ÆTHERION** is a real-time 3D "impossible engine": a molten plasma pearl suspended inside five engraved dark-metal armillary rings, surrounded by obsidian shards and a twin accretion braid of fireflies, floating above an obsidian sea under a procedural nebula.

It unfolds as **five acts**, each with its own camera choreography, palette, particle behaviour, score, and a transmission from a synthetic formant Oracle — her words appear as synced captions:

| Act | Mood | The Oracle's transmission (caption) |
|---|---|---|
| I · **Genesis** | Cold, sparse void; rings still folded, blue-white embers | “Before the first light, there was the engine.” |
| II · **Awakening** | Emerald and gold ignition; heartbeat kick, unfolding rings | “We gave it a heart of fire.” |
| III · **Orbit** | Full hero groove; gold / cyan / violet, four-on-the-floor, crystal halo | “Every orbit bends the shape of time.” |
| IV · **Rift** | Crimson-magenta fracture; closer camera, syncopated drive, debris storm | “Step closer. The horizon is listening.” |
| V · **Eternity** | Luminous gold-azure half-time finale; rings and shards align into a crown | “Made of nothing. Built to be remembered.” |

You can sit back through the auto-directed tour, or take the controls yourself: drag to orbit, scroll/pinch to zoom, click or press Space to release a gravity surge, and jump to any act from the timeline or keys `1–5`.

---

## Controls

| Input | Action |
|---|---|
| **Enter / Click** | Enter the engine (starts audio + Act I) from the title card |
| **Drag** (mouse / touch) | Orbit the camera around the engine (with inertia) |
| **Scroll / Pinch** | Zoom in and out |
| **Click canvas / Space** | Gravity surge — shockwave, chromatic warp, core flare and a synthesised power-up |
| **1 – 5** | Jump directly to an act |
| **← / →** | Previous / next act |
| **A** | Auto tour on / off (also a 44px touch button in the Manifesto) |
| **M** | Sound on / off |
| **H** | Hide / show the entire HUD (clean, wallpaper-mode view) |
| **R** | Reset camera |
| **F** | Fullscreen |
| **I** | Open the manifesto / controls panel (`Esc` closes) |
| **Double-click canvas** | Reset camera |

Touch devices support drag, pinch-zoom and tap-to-surge. The layout adapts for desktop, tablet portrait, phone portrait and landscape phone. **Manual act selection** (keys `1–5`, `←/→`, clicking or tapping the timeline) pauses the cinematic tour so you stay on the act you chose; resume it with `A` or the **AUTO TOUR** button inside the Manifesto. On coarse pointers the Manifesto swaps its keyboard legend for touch gestures, touch controls are ≥44 px in portrait **and** landscape, the reveal pill is 44 px, the Manifesto close button sits in normal document flow (it never floats over copy), and dialogs trap keyboard focus while the HUD behind them is `inert`. All information microtype has a 9.5 px floor on every breakpoint.

URL options: `?quality=ultra|high|balanced|soft|low` (default `high`, or `soft` automatically on software WebGL), `?adaptive=0` to lock resolution scaling, and `?tour=0` to start with auto-tour disabled after entering.

---

## Zero external assets — receipts

| Delivered file | Purpose |
|---|---|
| `index.html` | Semantic page, SVG vector identity sprite, HUD, manifesto, intro, fallbacks |
| `favicon.svg` | Original vector favicon |
| `css/style.css` | All layout, typography (system font stacks only), HUD, motion, responsive rules |
| `js/math.js` | Hand-written matrices, vectors, camera projection & colour helpers |
| `js/gl.js` | Tiny WebGL2 toolkit: program compiler, render targets, meshes, instancing |
| `js/geometry.js` | Procedural torus, sphere, crystal, box, billboards, seeded point/shard/star data |
| `js/shaders.js` | Every GLSL ES 3.00 shader, written from scratch: background/sea, core, rings, shards, ticks, halo, shockwave, points, stars, streaks, bloom, composite |
| `js/acts.js` | The five acts: copy, cameras, colour moods, motion parameters |
| `js/audio.js` | Procedural score + synthetic formant Oracle vocalise + offline renderer & SFX verification helpers (pure Web Audio) |
| `js/main.js` | Engine orchestration, renderer, input, camera, HUD, audio-reactive pulse, accessibility/keyboard |
| `og-cover.jpg` | Share-card still captured from the intro of this project (metadata only, never loaded by the app) |

- **No dependencies:** there is no `package.json`, no node_modules, no bundler, no vendor folder, no CDN. The seven JS modules import only each other by relative path.
- **No external requests at runtime:** loading the page fetches 10 same-origin resources (`index.html`, `style.css`, `favicon.svg`, 7 JS modules). Verified live.
- **No images/textures/models/fonts/samples:** geometry is generated in `geometry.js`; surfaces are analytic GLSL; typography uses system display/sans/mono stacks; the logo, orbit sigil and wordmark are custom SVG paths; all sound and the Oracle vocalise are computed in `audio.js`.
- **The Oracle is a real from-scratch formant vocal synthesiser**, not `speechSynthesis`, not TTS, not a sample: a phoneme plan drives four glottal oscillator branches (saw + mellow triangle body + detuned halo + sub-octave) → four parallel formant bandpass filters (F1–F4) + a low-passed shaped-noise path for fricatives, plosive bursts and soft breath → tone shaping → compressor → procedural reverb & delay. She is presented honestly as a deep, otherworldly synthetic **vocalise**: the exact words of each transmission are carried by the captions. Independent blind listening/transcription passes on dry stems still describe a buzzy, vocoded synthetic voice and do not reliably recover the words as plain English speech, so the project makes no “word for word” claim and no speech-engine claim. Noise is kept subordinate to the formant body (≤20% of dry vocal energy above 2.5 kHz; see measurements below).

---

## How it works

### Renderer (hand-written WebGL2)

One canvas, a single HDR scene target (RGBA16F when the GPU advertises `EXT_color_buffer_float`/`half_float`, with an RGBA8 fallback path) and a directed pipeline:

1. **Background + cosmic sea** — full-screen procedural pass. Two octave-stacked 3D value-noise FBM fields build a diagonal nebula band with dust lanes and accent-coloured ionised mist; below the horizon an analytic ray-plane intersection renders an obsidian sea with FBM-perturbed normals, a mirrored nebula, ripple rings and a sight-line reflection of the core. Reactive to mood.
2. **Halo / lens atmosphere** — camera-facing additive billboard: core glow, radial god-rays, anamorphic lens streak, and an expanding surge ring.
3. **Plasma core** — displaced sphere with a dedicated physical look per act, built from domain-warped 3D noise, saturated plasma body, incandescent filaments, a compact white-hot heart and thin-film fresnel iridescence into an HDR buffer that feeds bloom. Genesis is a cold blue pearl with restrained currents; Awakening swells with a central ignition flare; Orbit carries molten gold belts, deep magnetic grooves and thin cyan band lines; Rift tears into two lobes along a glowing fissure; Eternity replaces turbulence with a molten gold **vortex dynamo** — ordered spiral streams pouring into a white-hot eye. The vertex stage adds breathing, flare, belt bulges, fracture and surge displacement.
4. **Armillary rings** — five procedural tori (radii 1.96–3.28, 14–24 tube segments, 220–240 radial segments) sharing one blackened-metal shader: analytic studio-environment specular windows, cold fill glint, fresnel rim, and UV-space inlaid light work — including 30 cell × 3 column × 5 row **dot-matrix runes** carved along the hero ring's outer equator, chronometer ticks, twin data rails and segmented arc gates. Cut arcs are discarded per-ring.
5. **Obsidian shards** — 150 instanced flat-shaded hexagonal crystals. Orbit, inclination, ellipticity, flutter, size and tumble are computed entirely in the vertex shader from per-instance seeds. Two composition safeguards are built in: shards shrink near the lens and inside the line-of-sight corridor to the core, so foreground debris never blocks the hero.
6. **Instrument tick ring** — 108 instanced emissive micro-boxes forming a rotating precision dial around the engine.
7. **Accretion braid + dust + stars** — 6,800-point twin-braid accretion disc (two counter-rotating populations), 620 soft dust motes, 1,900 sphere-distributed stars with colour temperature and twinkle; all positions animated on the GPU.
8. **Light streaks** — 300 instanced curved light ribbons built from tangential endpoints around the disc, giving long-exposure motion trails.
9. **Shockwave** — procedural billboard rings launched on click/Space or act changes.
10. **Post-processing** — threshold + soft-knee bright pass at half resolution, three-tier downsample/bloom chain (1/2, 1/4, 1/8), separable 9-tap Gaussian blurs, anamorphic horizontal streak, composite pass with barrel curvature, gravity-wave ripple, radial chromatic aberration, ACES filmic tonemapping, split-tone shadows/highlights, S-curve contrast, vignette, fine film grain and surge flash.

All programs are hand-written GLSL ES 3.00, compiled at boot with explicit error handling and a graceful fallback card if WebGL2 is unavailable.

**Quality & GPU-less environments.** Default hardware-accelerated machines run `high` quality (scene scale 1.0, adaptive floor 0.76). If the WebGL renderer string identifies software rasterisation (SwiftShader/llvmpipe in VMs, CI or headless review), the app automatically selects a lighter `soft` tier (internal scene scale 0.56 → floor 0.42, two-octave low-cost noise in the background/core shaders, no backdrop-filter blurs, all acts/audio/HUD intact). Manual overrides: `?quality=ultra|high|balanced|soft|low` and `?adaptive=0|1`.

**Clock & responsiveness (measured honestly).** Attract mode runs on wall time; once the engine is entered, the act clock, captions and auto-tour are driven by the actual `AudioContext` session clock (`AudioEngine.getSessionClock()`), so a late-starting audio sink or a stalled software frame cannot make a caption run ahead of the vocalise. Auto-tour waits while the Manifesto is open; audio keeps playing. On this GPU-less SwiftShader host the renderer measures **0.3–1.5 fps** (default `soft`: about 0.75 intro / 1.5 after entry; `low`: 0.3–1.0) and CSS fades/reveals can take seconds because frames are scarce — the page stays functionally correct and audio-clock-locked, but it is not 60 fps here. On hardware WebGL2 the pipeline targets 60 fps. `prefers-reduced-motion` disables the auto tour, camera drift (including the target-height breathing), decorative CSS motion and camera/mood damping, and the `.is-soft` fast-animation override yields to 0.01 s transitions.

### Direction & UI

- **Five-act state machine** with smooth damped interpolation of 16 colour channels and 20 continuous motion/lighting parameters, so switching acts feels like a continuous camera move rather than a hard cut.
- **Camera system:** per-act yaw/pitch/distance/FOV, slow drift, intro dolly, breathing motion, user orbit offsets with inertia, zoom multiplier, and automatic portrait reframing (engine moves lower and wider on tall screens; zero horizontal offset in portrait).
- **HUD:** custom SVG sigil + wordmark, act kicker and editorial serif title, live telemetry (core temperature, orbit velocity, harmonic flux, entropy, azimuth/elevation, act clock), a 48-band spectrum analyser drawn from the real Web Audio AnalyserNode (with a musical envelope fallback when muted), a projected SVG core reticle with label, Oracle caption synced to the voice window, and a five-chapter progress timeline with timecode.
- **Micro-interaction:** custom two-part cursor (difference-blended white dot + lagging ring, visible on dark and gold surfaces), hover/click UI blips, magnetic CTA sheen, soft idle UI dim after 20 s (hero stays at 86% opacity, chrome at 66%), `H` clean-stage mode with a 44 px restore pill, toast feedback, keyboard shortcuts and focus-visible outlines.
- **Motion-safe:** `prefers-reduced-motion` disables non-essential CSS loops, auto tour, drift and long camera damping.

### Audio (pure Web Audio)

- **96 BPM**, 16th-note lookahead scheduler (25 ms tick / 140 ms horizon) shared by live playback and the offline renderer.
- **Five distinct movements:** D-minor world lifting to D major-ish in Eternity.
  - Genesis — evolving glassy bells and shimmer over a formant choir pad, far sub boom, cold high air.
  - Awakening — heartbeat kick, warm evolving pads, growing arp/choir, airy ticks and a filtered saw bass.
  - Orbit — four-on-the-floor kick, clap + snare, 16th hats, driving 8th bass, ping-pong 16th arps, lush pads, lead accents.
  - Rift — syncopated kick, aggressive snares/claps, rolling hats, acid bass, harmonic-minor arps, dark pad and tension risers.
  - Eternity — half-time finale: noble bass, soaring lead, four-formant vowel choir, sparkling high bells, glass air and a staged dynamic lift.
- **Synthesis only:** oscillators, filtered noise, waveshapers, biquads, a procedural stereo convolution impulse, tempo-synced ping-pong delay, compressor and soft-knee limiter. No samples, no TTS, no `speechSynthesis`, no external audio.
- **Master chain (music only):** 30 Hz HPF → low shelf −10 dB @ 115 Hz → mud cut −2.5 dB @ 320 Hz → +1.5 dB @ 900 Hz → presence +3.5 dB @ 2.8 kHz → high shelf +5 dB @ 5.2 kHz → glue compressor (threshold −14 dB, ratio 2.0:1, attack 28 ms) → master gain 0.88 → soft-knee limiter → output ceiling. **The Oracle and SFX enter after the music EQ**, so their tone is independent of the music bus.
- **Balance comes from the sources, not just EQ:** kick/sub/bass gains and decays cut, pads high-passed (110–210 Hz) and opened, hats/plucks/leads/bells/choir lifted, a fourth choir formant and brighter shimmer partials added, reverb/delay returns opened up. The music bed now carries its own highs instead of relying on the Oracle's noise: music-only beds measure centroids 904–1522 Hz, bass+sub 14.0–29.8%, and bass−treble band-RMS gaps of 1.6–8.8 dB.
- **Oracle vocalise:** each transmission is scheduled 2.4 s after its act begins. She is a custom four-formant vocal synthesiser — saw + mellow triangle glottal body, detuned halo and sub-octave into four parallel formant bandpasses (F1–F4), plus a low-passed shaped-noise path for fricatives, plosive bursts and soft breath, with slower formant/amplitude transitions than the first revision. Music ducks to 48% (45% in Eternity) while she speaks. Dry vocal energy above 2.5 kHz is now 5.9–16.8% (was 29–55%). Blind listening/transcription still describes a synthetic, vocoded voice and does not reliably recover the words as plain English speech — so she is presented honestly as a **stylised synthetic vocalise**, the exact words live in the synced captions, and there is **no speech-engine, TTS or word-for-word claim**.
- **Captions & clock:** the act clock, caption window and auto-tour are driven by the live `AudioContext` session clock once entered (attract mode uses wall time), so captions and the vocalise cannot drift apart when the audio sink starts late or software frames stall. Auto-tour waits while the Manifesto is open; audio keeps playing.
- **Audio-reactive visuals:** bass/level drive core pulse, halo brightness, shard/bloom reaction and HUD spectrum.

---

## Verification

All tests are reproducible from the repo root (Python 3 + Playwright + ffmpeg are available on this server). Run heavy browser checks one at a time; the audio suite takes ~15 minutes on this GPU-less host.

### 1. Functional acceptance — `python3 verify/functional-check.py`

**83/83 checks pass** (desktop 1280×720, keyboard/focus/clock flow, reduced-motion flow, phone 390×844 touch + landscape 844×390), **zero console errors/page errors**, **zero external requests**, 10 same-origin static requests total.

Covered: WebGL2 + HDR targets, intro/attract + inert HUD, intro layout, rendering before entry, button entry + audio context running + non-silent analyser levels, all five acts via keys, timeline click, arrow keys, Oracle caption timing, auto-tour advance + pause, manual act selection pausing the tour, click + Space surge, drag orbit, wheel zoom, reset, mute/unmute, Manifesto open/Esc close, hide/show UI, real 20 s idle-dim timer + wake, request audit, semantic `<main>`, keyboard Skip CTA, focus trap + `inert` for title dialog and Manifesto, **act clock + real-time captions following the live AudioContext session** (no forced `actTime`), **reduced-motion static camera** and auto-tour off, mobile intro/Orbit/caption layouts, **44 px touch targets in portrait and landscape** (including `#uiReveal`, chapters, Manifesto close and AUTO TOUR), **9.5 px microtype floor checks** in intro/HUD/Manifesto on desktop and phone, touch legend swap, in-flow Manifesto close + 2-line headline, Manifesto AUTO TOUR touch button, tap surge, landscape intro + quote/HUD fit. Report: [`verify/functional-report.json`](verify/functional-report.json).

### 2. Audio verification — `python3 verify/audio-check.py`

**67/67 checks pass.** Offline renders use the same graph, scheduler and vocalise code as live playback; analysis uses numpy + ffmpeg (EBU R128 loudness, true peak, spectral bands, A-weighted treble share, onset density, pitch, envelope correlation, ducking, brick-wall band RMS) and writes spectrogram/overview sheets to `verify/audio/`.

**Full mixes (14 s, stereo 48 kHz, voice-in-mix):**

| Act | Integrated loudness | True peak | RMS | Onsets/s | Band split sub/bass/low-mid/mid/hi-mid/treble/air % |
|---|---|---|---|---|---|
| I Genesis | -15.1 LUFS | -2.8 dBFS | -18.8 dBFS | 4.0 | 2.1 / 11.3 / 34.4 / 35.5 / 11.9 / 4.7 / 0.1 |
| II Awakening | -16.0 LUFS | -1.9 dBFS | -19.0 dBFS | 3.9 | 1.8 / 19.7 / 44.2 / 23.1 / 7.0 / 3.2 / 1.0 |
| III Orbit | -15.0 LUFS | -1.8 dBFS | -18.3 dBFS | 6.6 | 0.7 / 20.0 / 34.7 / 28.9 / 11.4 / 3.4 / 1.0 |
| IV Rift | -14.2 LUFS | -1.7 dBFS | -17.2 dBFS | 6.9 | 2.4 / 19.1 / 42.0 / 24.5 / 7.2 / 4.0 / 0.8 |
| V Eternity | -13.6 LUFS | -1.7 dBFS | -16.8 dBFS | 4.6 | 4.6 / 16.8 / 32.8 / 32.4 / 10.3 / 2.3 / 0.7 |

- 0 clipped samples; true peaks ≤ -1.7 dBFS; integrated loudness -16.0…-13.6 LUFS; all five acts spectrally distinct; no long silence.
- Oracle wet stems are 3.65–5.05 s of phoneme timeline inside 5.45–6.85 s rendered stems (0.35 s lead-in + tail); median F0 90.6–93.1 Hz.

**Music-only beds (14 s, `includeVoice:false`) — proof the bed is not relying on the Oracle for highs:**

| Act | Loudness | Centroid | A-weighted treble+air | Raw treble+air | >2 kHz | Bass+sub | Bass − treble RMS gap | Band split sub/bass/low-mid/mid/hi-mid/treble/air % |
|---|---|---|---|---|---|---|---|---|
| I Genesis | -16.9 LUFS | 1522 Hz | 8.2% | 6.9% | 18.3% | 14.0% | 1.6 dB | 4.3 / 9.7 / 25.5 / 42.2 / 11.4 / 6.6 / 0.3 |
| II Awakening | -18.9 LUFS | 1123 Hz | 12.8% | 7.0% | 9.6% | 29.8% | 6.8 dB | 5.3 / 24.4 / 41.2 / 19.5 / 2.5 / 4.9 / 2.0 |
| III Orbit | -16.9 LUFS | 1413 Hz | 9.2% | 7.2% | 17.6% | 29.4% | 7.1 dB | 2.1 / 27.3 / 23.0 / 30.1 / 10.2 / 5.3 / 2.0 |
| IV Rift | -15.3 LUFS | 904 Hz | 7.5% | 4.5% | 7.1% | 29.2% | 8.8 dB | 5.0 / 24.2 / 39.4 / 24.3 / 2.6 / 3.1 / 1.3 |
| V Eternity | -14.3 LUFS | 1295 Hz | 4.6% | 4.5% | 16.3% | 25.7% | 7.9 dB | 7.4 / 18.4 / 14.0 / 44.0 / 11.8 / 3.3 / 1.1 |

- High-band ownership: the Oracle contributes only 4.9–54.5% of the full mix's >2 kHz energy (was 93–99% in the Round-2 audit); the music carries the rest.

**Oracle dry timbre (phoneme window, `voiceOnly + voiceDry`):**

| Act | Dry centroid | >2 kHz | >2.5 kHz | >4.5 kHz |
|---|---|---|---|---|
| I Genesis | 1042 Hz | 15.6% | 13.1% | 4.7% |
| II Awakening | 823 Hz | 11.9% | 8.7% | 2.1% |
| III Orbit | 866 Hz | 12.8% | 10.0% | 2.2% |
| IV Rift | 1219 Hz | 19.1% | 16.8% | 7.8% |
| V Eternity | 665 Hz | 8.8% | 5.9% | 1.4% |

**Duck depth and voice margin (music-only vs duck-only vs wet voice stem, 14 s):**

| Act | Duck bus | Measured output duck | Voice vs ducked bed (broadband) | 250–4500 Hz | 1–4.5 kHz | 300 ms SNR p10 |
|---|---|---|---|---|---|---|
| I Genesis | 48% | −6.29 dB | +12.16 dB | +13.51 dB | +10.20 dB | +7.75 dB |
| II Awakening | 48% | −6.33 dB | +14.97 dB | +16.34 dB | +18.16 dB | +12.08 dB |
| III Orbit | 48% | −6.13 dB | +11.68 dB | +13.83 dB | +12.86 dB | +9.88 dB |
| IV Rift | 48% | −5.91 dB | +8.01 dB | +10.51 dB | +10.85 dB | +3.22 dB |
| V Eternity | 45% | −6.51 dB | +9.21 dB | +9.61 dB | +6.66 dB | -0.34 dB |

- Voice-in-mix (Act III full vs no-voice): the 250–4500 Hz difference envelope correlates with the aligned dry stem at **r = 0.985 at 0 ms**, pre-voice residual -49.5 dBFS.

**Long-form music-only renders (25 s, bar RMS dBFS — every act covers its full 22–26 s duration):**

| Act | Bar RMS dBFS (2.5 s bars) | Last 4 bars − first 4 bars |
|---|---|---|
| I Genesis | -23.6 · -21.8 · -22.1 · -22.0 · -21.1 · -20.4 · -20.8 · -20.1 · -19.7 · -18.9 | +2.45 dB |
| II Awakening | -26.2 · -25.1 · -22.3 · -22.7 · -19.2 · -19.4 · -19.9 · -20.0 · -19.0 · -19.5 | +4.49 dB |
| III Orbit | -22.2 · -21.7 · -20.4 · -21.7 · -18.2 · -20.5 · -18.8 · -20.9 · -18.8 · -20.9 | +1.67 dB |
| IV Rift | -18.1 · -18.4 · -18.6 · -18.4 · -17.6 · -18.3 · -18.5 · -18.3 · -17.8 · -18.4 | +0.11 dB |
| V Eternity | -19.7 · -20.1 · -17.6 · -18.1 · -16.6 · -17.9 · -16.9 · -17.1 · -15.9 · -16.6 | +2.23 dB |

**Offline SFX renders (surge, act-to-act transitions, UI hover/click):**

| SFX | Peak dBFS | RMS dBFS | Centroid Hz | Clipped |
|---|---|---|---|---|
| `surge_act0` | -13.7 | -32.8 | 1048 | 0 |
| `surge_act1` | -13.7 | -32.6 | 1005 | 0 |
| `surge_act2` | -13.7 | -32.8 | 1005 | 0 |
| `surge_act3` | -13.7 | -32.7 | 1029 | 0 |
| `surge_act4` | -13.7 | -32.8 | 1045 | 0 |
| `transition_0_1` | -12.1 | -28.5 | 617 | 0 |
| `transition_1_2` | -12.3 | -28.5 | 611 | 0 |
| `transition_2_3` | -12.0 | -28.6 | 583 | 0 |
| `transition_3_4` | -12.2 | -28.5 | 697 | 0 |
| `transition_4_0` | -12.4 | -28.6 | 500 | 0 |
| `hover` | -38.8 | -64.3 | 1599 | 0 |
| `click` | -34.6 | -58.0 | 1190 | 0 |

- Live engine checks: pre-start has no AudioContext, start/exit idempotence, all acts switch with non-silent analyser levels, surge audible, mute silences, unmute/suspend/resume restore, dispose safe, clean console (see `verify/audio/report.json` → `live`).
- Also covered live in the functional suite: **caption clock locked to the AudioContext session** at software frame rates, with no forced `actTime`.

Report: [`verify/audio/summary.txt`](verify/audio/summary.txt) · raw analysis [`verify/audio/report.json`](verify/audio/report.json) · harness [`verify/audio-offline.html`](verify/audio-offline.html).

### 3. Live deployment — `python3 verify/live-check.py`

**35/35 checks pass** against **https://aetherion.sohail-remote.top/**:

- HTTP/2 200 + correct `Content-Type` on all 11 delivered resources; **SHA-256 of every live file matches both the repo and `/var/www/aetherion`**.
- gzip enabled; headers present: `Strict-Transport-Security`, `X-Content-Type-Options`, `X-Frame-Options: DENY`, `Referrer-Policy`, `Permissions-Policy`, `Cache-Control`, and a strict **`Content-Security-Policy`** (`default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'`); `Server` stripped on HTTPS responses.
- Valid public Let's Encrypt certificate for `aetherion.sohail-remote.top` (valid 2026-12-16 → 2027-03-16).
- Headless Chromium against the live URL: title card ready → Enter → audio context running + non-silent levels → keyboard switch to Orbit; **0 console errors, 0 page errors, 0 failed requests, 0 external requests**. The Playwright smoke context uses `bypass_csp=True` only because `wait_for_function` evaluates string predicates with `eval`; a **second normal page with no CSP bypass** boots, enters, starts audio, and switches to Orbit under the strict CSP with zero violations/errors.
- Third-party fetcher sees the ÆTHERION title card. Report: [`verify/live-report.json`](verify/live-report.json).
- **Software-renderer default (no query string):** SwiftShader selects the automatic `soft` tier (`base 0.56 → floor 0.42`, two-octave low-cost noise, no backdrop blurs). On this GPU-less host the page measures **0.3–1.5 fps**; audio-clock-locked captions and act timing keep working, but CSS fades/reveals can take seconds because frames are scarce. `?quality=high&adaptive=0` remains available for full-resolution stills.

### 4. Docs consistency — `python3 verify/docs-check.py`

Checks source constants against README claims (14 GL programs, 150 shards, 108 ticks, 6,800 disk + 620 dust + 1,900 stars = 9,320 points, 300 streaks, 5 acts, 5 Oracle lines, 96 BPM, 7 JS modules, no dependency manifests), verifies the CSS font floor (no literal < 9.5 px), checks the latest functional/audio/live pass counts appear in the README, and rejects stale claims. Output is recorded in the final delivery evidence (see `review/` and `verify/`).

### 5. Visual capture — `python3 verify/shoot.py ...`

Deterministic screenshots (Playwright, SwiftShader; QA-only `?dbg=snap` skips camera/mood interpolation and act-clock integration so stills are reproducible; it is never needed for normal use). Curated final captures live in [`docs/screenshots/`](docs/screenshots/) and can be regenerated with `python3 verify/capture-docs.py`.

### 6. Independent reviews

Independent reviewers were given the live URL and repo with a strict "do not inflate" 10-point rubric; pass requires **10/10 overall**.

**Round 1 (initial build — NOT PASSED, reports kept as history):**
- Separate **Visual Critic** (art-director eye): **8.8/10 — NOT PASSED** — [`review/visual/REVIEW.md`](review/visual/REVIEW.md). Blockers: sub-10px microtype and low contrast, HUD bleed from bright 3D (Orbit/Rift), marbled-noise core with identical behaviour across acts, mobile intro note/touch targets and a floating Manifesto close button overlapping copy, plus composition/glyph/shards notes.
- **Technical Validator**: **8/10 — NOT PASSED** — [`review/technical/REPORT.md`](review/technical/REPORT.md). Blockers: Oracle speech not intelligible to blind listeners (“word for word” overclaim), keyboard Skip CTA dead, dialogs not trapping focus, touch users couldn't pause auto-tour, SwiftShader clock/caption desync, mobile microtype/touch targets, repo↔live drift, CSP `unsafe-eval`, missing `<main>`, partial reduced-motion.

**Round 2 (independent reviews of commit `5070a85` — all three NOT PASSED, reports kept as history):**
- **Visual critic** — **8.8/10 — NOT PASSED** — [`review/visual-round2/REVIEW.md`](review/visual-round2/REVIEW.md). P0: Eternity core read as a pale washy orb rather than hot plasma (core ROI saturation 0.12, 54% bright-desaturated pixels), and on phone portrait Orbit ring/glyph bars collided with the hero quote and meta pill. P1: landscape 844×390 touch targets 25–34 px, custom cursor vanished on the gold CTA, 12 s idle dim to 0.34 opacity made hero copy illegible. P2: mobile Manifesto taught desktop shortcuts, mobile intro buried the engine, Manifesto close focus returned to `BODY`, `.is-soft` overrode reduced-motion animation timing.
- **Technical validator** — **8.7/10 — NOT PASSED** — [`review/technical-round2/REPORT.md`](review/technical-round2/REPORT.md). P1: microtype-floor claim false (8 px items remained), reveal pill 139×32 px and landscape targets 25–38 px, no CSP/clickjacking protection with an unsupported CSP rationale. P2: wall-clock captions led the real AudioContext session by up to ~2.6 s on this headless host, plus README factual errors. P3: reduced-motion target-height sine still drifted, Manifesto paused the clock while audio continued, `Server` header on Caddy 308/OPTIONS, missing deployment docs.
- **Audio director** — **6.5/10 — NOT PASSED** — [`review/audio-round2/REPORT.md`](review/audio-round2/REPORT.md). Purity 10/10, arrangement 7/10, **mix/master 4/10**: music-only beds were bass-drowned and dark (centroid 200–336 Hz, treble 0.0–0.3%, bass−treble band gap 20–54 dB; the Oracle supplied 93–99% of >2 kHz energy). Oracle 6/10: framing was honest but 29–55% of dry energy sat above 2.5 kHz and blind listeners heard static/vocoder; Eternity voice sat only +2.4 dB over the bed; README overstated margins and stem durations; Eternity's macro-dynamics were flat.

**Round 3 (this build — fixes in response to all three Round-2 reports):**
- **Art direction:** Eternity's core is now a dedicated molten-gold vortex dynamo (spiral plasma streams pouring into a compact white-hot eye) and Orbit carries saturated molten belts with deep magnetic grooves and thin cyan lines; core ROI moved from 0.12 saturation / 54% bright-desaturated to ~0.46 / ~11% (Eternity) and ~0.43 / ~13% (Orbit). Portrait camera pushes the engine further down; dark glass plates/scrims protect quote, meta and caption. Custom cursor is a difference-blended white dot + ring. Idle dim softened (20 s, hero 86%, chrome 66%).
- **HUD, touch & accessibility:** every literal font size is now ≥9.5 px on all breakpoints; reveal pill 44 px; landscape topbar, chapter buttons, Manifesto close and AUTO TOUR are 44 px; touch legend replaces keyboard shortcuts on coarse pointers; mobile intro shade lightened; Manifesto close keeps focus returning to `aboutBtn`; reduced motion also gates the target-height sine and snaps camera/mood damping; `.is-soft` animation timing yields to `prefers-reduced-motion`; Manifesto no longer pauses the act clock (audio keeps running; auto-tour waits while the modal is open).
- **Clock & security:** once entered, the act clock, captions and auto-tour run from `AudioEngine.getSessionClock()` (the live `AudioContext` session clock), so captions/vocalise stay locked even when the audio sink starts late or software frames stall. Caddy now serves a strict `Content-Security-Policy` (`default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'`) plus `X-Frame-Options: DENY`; the inaccurate CSP rationale is gone.
- **Music & mix:** music-only beds rebalanced end-to-end — kick/sub/bass cut and softened, pads high-passed and opened up, hats/plucks/leads/bells/choir lifted, 4th choir formant, brighter delay/reverb, mud cut + high-shelf master EQ, gentle 2.0:1 glue; Oracle now bypasses the music master EQ. Measured result (music-only 14 s): centroids 904–1523 Hz, bass+sub 14–35%, bass−treble gap 1.6–8.8 dB, A-weighted treble+air 4.4–12.7% (see table below). Eternity gained a real dynamic arc (+2.2 dB from bars 1–4 to 7–10; Awakening +4.5 dB, Orbit +1.7 dB, Genesis +2.3 dB).
- **Oracle vocalise:** four-formant voice (F1–F4) with saw + mellow triangle glottal body, slower formant/amplitude transitions, 4th formant, low-passed noise path, rebalanced frication/burst/breath gains, voice presence/air EQ removed, deeper finale duck. Dry energy above 2.5 kHz dropped to 5–16%; the Oracle now sits clearly above the ducked bed (measured per-act margins below). The honest framing is unchanged: a stylised synthetic **vocalise** with caption-carried words — no speech engine, no TTS, no word-for-word claim.
- **Verification:** audio suite extended from 33 to 67 checks (music-only tonal balance, dry voice timbre, duck depth and voice margin per act, high-band ownership, 25 s music-only evolution renders, offline SFX renders, live engine). Functional suite extended to 81 checks (microtype floor, reveal pill, landscape touch targets, audio-session clock + caption sync). Added `verify/docs-check.py` to keep README numbers consistent with source and reports.

Fresh independent Round-3 reviews live in [`review/visual-round3/`](review/visual-round3/), [`review/technical-round3/`](review/technical-round3/) and [`review/audio-round3/`](review/audio-round3/) — results recorded below when returned.

---

## Running locally

No build step. Any static file server works:

```bash
python3 -m http.server 8080
# open http://127.0.0.1:8080/
```

Serve over `localhost`/HTTPS for AudioContext permissions. Click **Enter the Engine** once to satisfy the browser autoplay policy.

**GPU note:** the live site ships an adaptive resolution governor (render scale 1.0 → 0.76 on slow frames) and a manual `?quality=` switch. On this GPU-less test server headless Chromium uses SwiftShader (software rasteriser), so the default view runs at only a few FPS; functional tests therefore use `?quality=low&adaptive=0`. All stills in `docs/` are rendered at full 1.0 scene resolution (`?quality=high&adaptive=0`). On hardware WebGL2 the pipeline is designed for 60 fps.

### Deployment on this server

The live site is a static copy served by Caddy (no Node/Python process at runtime):

```bash
# from the repo root, after tests are green
sudo rsync -a --delete index.html favicon.svg og-cover.jpg css js /var/www/aetherion/
sudo chown -R caddy:caddy /var/www/aetherion
sudo systemctl reload caddy
python3 verify/live-check.py        # re-hashes every live file against repo + /var/www/aetherion
```

Caddy site block (`/etc/caddy/Caddyfile`): `aetherion.sohail-remote.top { root * /var/www/aetherion; file_server; encode zstd gzip; header { Strict-Transport-Security "max-age=31536000"; X-Content-Type-Options "nosniff"; X-Frame-Options "DENY"; Referrer-Policy "strict-origin-when-cross-origin"; Permissions-Policy "camera=(), microphone=(), geolocation=()"; Content-Security-Policy "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'"; Cache-Control "public, max-age=300"; -Server } }`. TLS is automatic (Let's Encrypt, certificate valid 2026-12-16 → 2027-03-16). The HTTPS responses strip `Server`; Caddy's automatic HTTP→HTTPS 308 redirect and auto-handled `OPTIONS` 405 still emit `Server: Caddy` (Caddy internals outside the site header block) — documented here rather than hidden.

## Repository layout

```
index.html              the whole interface + vector identity + documentation panel
favicon.svg             vector favicon
og-cover.jpg            share card (captured from the intro; not requested by the app)
css/style.css           complete UI system
js/{math,gl,geometry,shaders,acts,audio,main}.js   the engine
verify/                 reproducible QA scripts + reports + offline audio lab
docs/                   share cover + curated final screenshots
review/                 independent reviewer reports (visual / technical / audio)
```

## License

Original work, MIT licensed (see [`LICENSE`](LICENSE)). No third-party code or assets are included.
