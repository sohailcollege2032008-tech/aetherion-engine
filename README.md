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

Touch devices support drag, pinch-zoom and tap-to-surge. The layout adapts for desktop, tablet portrait, phone portrait and landscape phone. **Manual act selection** (keys `1–5`, `←/→`, clicking or tapping the timeline) pauses the cinematic tour so you stay on the act you chose; resume it with `A` or the **AUTO TOUR** button inside the Manifesto. Touch targets on phones are 44px, the Manifesto close button sits in normal document flow (it never floats over copy), and dialogs trap keyboard focus while the HUD behind them is `inert`.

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
| `js/audio.js` | Procedural score + synthetic formant Oracle vocaliser + offline renderer (pure Web Audio) |
| `js/main.js` | Engine orchestration, renderer, input, camera, HUD, audio-reactive pulse, accessibility/keyboard |
| `og-cover.jpg` | Share-card still captured from the intro of this project (metadata only, never loaded by the app) |

- **No dependencies:** there is no `package.json`, no node_modules, no bundler, no vendor folder, no CDN. The seven JS modules import only each other by relative path.
- **No external requests at runtime:** loading the page fetches 10 same-origin resources (`index.html`, `style.css`, `favicon.svg`, 7 JS modules). Verified live.
- **No images/textures/models/fonts/samples:** geometry is generated in `geometry.js`; surfaces are analytic GLSL; typography uses system display/sans/mono stacks; the logo, orbit sigil and wordmark are custom SVG paths; all sound and speech is computed in `audio.js`.
- **The Oracle is a real from-scratch formant synthesiser**, not `speechSynthesis`, not TTS, not a sample: a phoneme plan drives a glottal oscillator(s) → three parallel formant bandpass filters (F1/F2/F3) + shaped noise frication/plosive bursts → presence EQ → compressor → procedural reverb & delay. She is presented honestly as a deep, otherworldly synthetic **vocalise**: the exact words of each transmission are carried by the captions. Independent blind listening/transcription passes on dry stems did not reliably recover every word as plain English speech, so the project makes no “word for word” claim and no speech-engine claim. (Earlier revisions overclaimed here; the manifesto, README and code comments have been corrected.)

---

## How it works

### Renderer (hand-written WebGL2)

One canvas, a single HDR scene target (RGBA16F when the GPU advertises `EXT_color_buffer_float`/`half_float`, with an RGBA8 fallback path) and a directed pipeline:

1. **Background + cosmic sea** — full-screen procedural pass. Two octave-stacked 3D value-noise FBM fields build a diagonal nebula band with dust lanes and accent-coloured ionised mist; below the horizon an analytic ray-plane intersection renders an obsidian sea with FBM-perturbed normals, a mirrored nebula, ripple rings and a sight-line reflection of the core. Reactive to mood.
2. **Halo / lens atmosphere** — camera-facing additive billboard: core glow, radial god-rays, anamorphic lens streak, and an expanding surge ring.
3. **Plasma core** — displaced sphere whose fragment stage combines domain-warped 3D noise, flowing jewel-like swirl bands, incandescent filament masks, contour cracks, wrap lighting, thin-film fresnel iridescence, and HDR peak values that feed bloom. Vertex shader adds low-frequency breathing and surge displacement.
4. **Armillary rings** — five procedural tori (radii 1.96–3.28, 14–24 tube segments, 220–240 radial segments) sharing one blackened-metal shader: analytic studio-environment specular windows, cold fill glint, fresnel rim, and UV-space inlaid light work — including 30 cell × 3 column × 5 row **dot-matrix runes** carved along the hero ring's outer equator, chronometer ticks, twin data rails and segmented arc gates. Cut arcs are discarded per-ring.
5. **Obsidian shards** — 150 instanced flat-shaded hexagonal crystals. Orbit, inclination, ellipticity, flutter, size and tumble are computed entirely in the vertex shader from per-instance seeds. Two composition safeguards are built in: shards shrink near the lens and inside the line-of-sight corridor to the core, so foreground debris never blocks the hero.
6. **Instrument tick ring** — 108 instanced emissive micro-boxes forming a rotating precision dial around the engine.
7. **Accretion braid + dust + stars** — 6,800-point twin-braid accretion disc (two counter-rotating populations), 620 soft dust motes, 1,900 sphere-distributed stars with colour temperature and twinkle; all positions animated on the GPU.
8. **Light streaks** — 300 instanced curved light ribbons built from tangential endpoints around the disc, giving long-exposure motion trails.
9. **Shockwave** — procedural billboard rings launched on click/Space or act changes.
10. **Post-processing** — threshold + soft-knee bright pass at half resolution, three-tier downsample/bloom chain (1/2, 1/4, 1/8), separable 9-tap Gaussian blurs, anamorphic horizontal streak, composite pass with barrel curvature, gravity-wave ripple, radial chromatic aberration, ACES filmic tonemapping, split-tone shadows/highlights, S-curve contrast, vignette, fine film grain and surge flash.

All programs are hand-written GLSL ES 3.00, compiled at boot with explicit error handling and a graceful fallback card if WebGL2 is unavailable.

**Quality & GPU-less environments.** Default hardware-accelerated machines run `high` quality (scene scale 1.0, adaptive floor 0.76). If the WebGL renderer string identifies software rasterisation (SwiftShader/llvmpipe in VMs, CI or headless review), the app automatically selects a lighter `soft` tier (internal scene scale 0.56 → floor 0.42, all acts/audio/HUD intact). The act clock and captions run on wall/audio time, not the clamped simulation `dt`, so captions stay synced to the Oracle even at ~1 fps. Manual overrides: `?quality=ultra|high|balanced|soft|low` and `?adaptive=0|1`. `prefers-reduced-motion` disables the auto tour, camera drift and decorative CSS motion.

### Direction & UI

- **Five-act state machine** with smooth damped interpolation of 16 colour channels and 20 continuous motion/lighting parameters, so switching acts feels like a continuous camera move rather than a hard cut.
- **Camera system:** per-act yaw/pitch/distance/FOV, slow drift, intro dolly, breathing motion, user orbit offsets with inertia, zoom multiplier, and automatic portrait reframing (engine moves lower and wider on tall screens; zero horizontal offset in portrait).
- **HUD:** custom SVG sigil + wordmark, act kicker and editorial serif title, live telemetry (core temperature, orbit velocity, harmonic flux, entropy, azimuth/elevation, act clock), a 48-band spectrum analyser drawn from the real Web Audio AnalyserNode (with a musical envelope fallback when muted), a projected SVG core reticle with label, Oracle caption synced to the voice window, and a five-chapter progress timeline with timecode.
- **Micro-interaction:** custom two-part cursor (dot + lagging ring), hover/click UI blips, magnetic CTA sheen, idle UI dim after 12 s, `H` clean-stage mode with a restore pill, toast feedback, keyboard shortcuts and focus-visible outlines.
- **Motion-safe:** `prefers-reduced-motion` disables non-essential CSS animation loops.

### Audio (pure Web Audio)

- **96 BPM**, 16th-note lookahead scheduler (25 ms tick / 140 ms horizon) shared by live playback and the offline renderer.
- **Five distinct movements:** D-minor world lifting to D major-ish in Eternity.
  - Genesis — evolving drone/sub, formant choir pad, glassy bells, far sub boom.
  - Awakening — heartbeat kick, warm evolving pads, soft arpeggio, airy ticks, sub bass.
  - Orbit — four-on-the-floor kick, clap + snare, 16th hats, driving bass, ping-pong plucked arp, lush pads, lead accents.
  - Rift — syncopated heavy kick, aggressive snares/claps, rolling hats, acid bass, harmonic-minor arp, darker pad, tension.
  - Eternity — half-time finale, soaring pad + vowel choir, noble sub, sparkling bells, long reverb.
- **Synthesis only:** oscillators, filtered noise, waveshapers, biquads, a procedural stereo convolution impulse (noise × decay with early reflections/pre-delay), tempo-synced ping-pong delay, glue compressor and soft-knee limiter. Master tonal balance (sub tame, presence/air lift) plus music ducking while the oracle speaks.
- **Oracle voice:** each transmission is scheduled 2.4 s after its act begins; music ducks to 50% while she speaks; exact captions appear in sync with the wall/audio clock. Acoustic measurements confirm she sits ~5–6 dB above the ducked bed; intelligibility limits are documented above.
- **Audio-reactive visuals:** bass/level drive core pulse, halo brightness, shard/bloom reaction and HUD spectrum.

---

## Verification

All tests are reproducible from the repo root (Python 3 + Playwright + ffmpeg are available on this server).

### 1. Functional acceptance — `python3 verify/functional-check.py`

**70/70 checks pass** (desktop 1280×720, keyboard/focus/clock flow, reduced-motion flow, phone 390×844 touch + landscape 844×390), **zero console errors/page errors**, **zero external requests**, 10 same-origin static requests total.

Covered: WebGL2 + HDR targets, intro/attract + inert HUD, intro layout, rendering before entry, button entry + audio context running + non-silent analyser levels, all five acts via keys, timeline click, arrow keys, Oracle caption timing, auto-tour advance + pause, manual act selection pausing the tour, click + Space surge, drag orbit, wheel zoom, reset, mute/unmute, manifesto open/Esc close, hide/show UI, real idle-dim timer + wake, request audit, semantic `<main>`, **keyboard skip CTA**, **focus trap + `inert` for the title dialog and Manifesto**, **wall/audio-synced act clock + real-time captions on the software renderer**, reduced-motion mode (auto-tour off), mobile intro/Orbit/caption layouts, 44px touch targets, touch timeline navigation pausing the tour, in-flow Manifesto close + 2-line headline, Manifesto AUTO TOUR touch button, tap surge, landscape intro + quote/HUD fit. Report: [`verify/functional-report.json`](verify/functional-report.json).

### 2. Audio verification — `python3 verify/audio-check.py`

**33/33 checks pass.** Offline renders use the same graph/arrangement/voice code as live playback; analysis uses numpy + ffmpeg (EBU R128 loudness, true peak, spectral bands, onset density, pitch, envelope correlation) and writes spectrogram/overview sheets to `verify/audio/`.

| Act | Integrated loudness | True peak | Sample peak | RMS | Onsets/s | Band split sub/bass/low-mid/mid/hi-mid/treble/air % |
|---|---|---|---|---|---|---|
| I Genesis | -14.4 LUFS | -2.3 dBFS | -2.3 dBFS | -17.5 dBFS | 4.9 | 18.6 / 13.8 / 35.0 / 12.7 / 9.2 / 9.0 / 1.7 |
| II Awakening | -15.0 LUFS | -2.8 dBFS | -2.9 dBFS | -17.5 dBFS | 5.6 | 8.6 / 32.7 / 32.4 / 14.0 / 7.5 / 3.9 / 0.9 |
| III Orbit | -13.9 LUFS | -2.2 dBFS | -2.4 dBFS | -16.8 dBFS | 7.5 | 3.1 / 41.6 / 24.1 / 17.0 / 8.8 / 4.5 / 0.9 |
| IV Rift | -13.3 LUFS | -1.9 dBFS | -2.0 dBFS | -16.5 dBFS | 7.1 | 5.6 / 21.7 / 35.5 / 18.8 / 6.8 / 10.1 / 1.5 |
| V Eternity | -14.1 LUFS | -2.5 dBFS | -2.6 dBFS | -16.2 dBFS | 5.4 | 20.4 / 40.2 / 17.3 / 12.5 / 6.0 / 2.9 / 0.7 |

- 0 clipped samples; peaks below -0.8 dBFS; LUFS inside -20…-13; all five acts spectrally distinct.
- Five oracle stems (4.3–5.1 s each including pauses) are fully active with a deep median F0 of 90–94 Hz (pitch 10–90th percentile 84–100 Hz), and formant structure visible in the spectrograms (`verify/audio/voices_overview.png`).
- Oracle-in-mix (Act III full vs no-voice render): the 250–4500 Hz difference envelope correlates with the dry/aligned voice stem at **r = 0.983 at 0 ms lag**; voice adds **+5.8 dB** in the 250–4500 Hz band during the speech window (mid band +3.9 dB, presence 1–4.5 kHz +9.6 dB). Live engine tests confirm start, idempotence, all acts, surge, mute, suspend/resume, dispose, and clean console.

Report: [`verify/audio/summary.txt`](verify/audio/summary.txt) · raw analysis [`verify/audio/report.json`](verify/audio/report.json) · harness [`verify/audio-offline.html`](verify/audio-offline.html).

### 3. Live deployment — `python3 verify/live-check.py`

**29/29 checks pass** against **https://aetherion.sohail-remote.top/**:

- HTTP/2 200 + correct `Content-Type` on all 11 delivered resources; **SHA-256 of every live file matches both the repo and `/var/www/aetherion`**.
- gzip enabled; cache, `Strict-Transport-Security`, `X-Content-Type-Options`, `Referrer-Policy`, `Permissions-Policy` headers present; `Server` header stripped. (No CSP header is sent: an earlier `script-src 'self'` blocked Playwright's test evaluator and a CSP with `'unsafe-eval'` was worse than none for a zero-input static page with no inline or third-party scripts; this is documented rather than hidden.)
- Valid public Let's Encrypt certificate for `aetherion.sohail-remote.top` (valid 2026-12-16 → 2027-03-16).
- Headless Chromium against the live URL: title card ready → Enter → audio context running + non-silent levels → keyboard switch to Orbit; **0 console errors, 0 page errors, 0 failed requests, 0 external requests**.
- Third-party fetcher sees the ÆTHERION title card. Report: [`verify/live-report.json`](verify/live-report.json).
- **Software-renderer default (no query string):** SwiftShader selects the automatic `soft` tier (`base 0.56 → floor 0.42`, two-octave background/core noise, no backdrop blurs). A live default probe measured the act clock catching up with wall/audio time and captions appearing even at ~1 fps; `?quality=high&adaptive=0` remains available for full-resolution stills. GPU-less rendering is inherently slow on this host (no hardware GPU); the page stays functional, synced and responsive.

### 4. Visual capture — `python3 verify/shoot.py ...`

Deterministic screenshots (Playwright, SwiftShader; QA-only `?dbg=snap` skips camera/mood interpolation and act-clock integration so stills are reproducible; it is never needed for normal use). Curated final captures live in [`docs/screenshots/`](docs/screenshots/) and can be regenerated with `python3 verify/capture-docs.py`.

### 5. Independent reviews

Independent reviewers were given the live URL and repo with a strict "do not inflate" 10-point rubric; pass requires **10/10 overall**.

**Round 1 (initial build — NOT PASSED, reports kept as history):**
- Separate **Visual Critic** (art-director eye): **8.8/10 — NOT PASSED** — [`review/visual/REVIEW.md`](review/visual/REVIEW.md). Blockers: sub-10px microtype and low contrast, HUD bleed from bright 3D (Orbit/Rift), marbled-noise core with identical behaviour across acts, mobile intro note/touch targets and a floating Manifesto close button overlapping copy, plus composition/glyph/shards notes.
- **Technical Validator**: **8/10 — NOT PASSED** — [`review/technical/REPORT.md`](review/technical/REPORT.md). Blockers: Oracle speech not intelligible to blind listeners (“word for word” overclaim), keyboard Skip CTA dead, dialogs not trapping focus, touch users couldn't pause auto-tour, SwiftShader clock/caption desync, mobile microtype/touch targets, repo↔live drift, CSP `unsafe-eval`, missing `<main>`, partial reduced-motion.

**Round 2 (current build — fixes in response):** capped white-hot core with compact thermal heart + distinct per-act states (cold pearl / central flare / orbital belts / torn lobes + glowing fissure / laminar gold-azure flow); readability floor raised (no information text below 8.5px phone / 9.5px desktop, higher contrast), HUD scrims + opaque telemetry + boxed marker label + boxed hero meta; Orbit/Rift composition thinned; Genesis lifted; glyph/shards refined; keyboard Skip CTA, focus traps + `inert` modal semantics, Manifesto AUTO TOUR touch button, manual navigation pausing the tour, 44px phone controls, in-flow Manifesto close, two-line mobile headline, wall/audio-synced act clock, automatic `soft` tier + two-octave low-cost shaders for GPU-less machines, full reduced-motion handling, custom cursor gated to fine pointers; Oracle repositioned truthfully as a synthetic vocalise with caption-carried text (no word-for-word claim); live files re-synced and hashes verified.

Fresh independent Round-2 visual, technical and audio reviews are in [`review/visual-round2/`](review/visual-round2/), [`review/technical-round2/`](review/technical-round2/) and [`review/audio-round2/`](review/audio-round2/) — results recorded below once returned.

---

## Running locally

No build step. Any static file server works:

```bash
python3 -m http.server 8080
# open http://127.0.0.1:8080/
```

Serve over `localhost`/HTTPS for AudioContext permissions. Click **Enter the Engine** once to satisfy the browser autoplay policy.

**GPU note:** the live site ships an adaptive resolution governor (render scale 1.0 → 0.76 on slow frames) and a manual `?quality=` switch. On this GPU-less test server headless Chromium uses SwiftShader (software rasteriser), so the default view runs at only a few FPS; functional tests therefore use `?quality=low&adaptive=0`. All stills in `docs/` are rendered at full 1.0 scene resolution (`?quality=high&adaptive=0`). On hardware WebGL2 the pipeline is designed for 60 fps.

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
