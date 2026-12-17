# ÆTHERION — Independent Technical Validation · Round 3

**Validator:** fresh independent senior QA lead / technical validator (did not build the project; no reliance on author or earlier-reviewer claims).
**Audit date:** 2026-12-17 10:51–11:42 (+08:00).
**Target:** live `https://aetherion.sohail-remote.top/` + repo `/home/ubuntu/.t3/scratch/2026-12-16-goal-3d-s-tier-5-b8da3eac` on `feat/aetherion-engine`, **HEAD = origin = PR #1 head = `b8e2592ae8c80b7a949f77a2bd650a9450f39a1d`** ("chore: refresh live verification report (35/35)"), working tree clean at audit start (PR #1: OPEN, MERGEABLE).

> **Concurrent-edit note:** at **11:37:25** another actor (not this validator; not this review dir) wrote uncommitted changes to `index.html`, `css/style.css`, `js/{audio,main,shaders}.js` and `verify/*` in the working tree. They were **not** committed, **not** deployed to `/var/www/aetherion`, and the live site still serves `b8e2592` (verified by SHA-256 at 11:40). All findings and scores below are for the **live artifact = HEAD `b8e2592`**; the uncommitted edits were not audited or used.

---

## Verdict

# NOT PASSED — overall **9.5 / 10** (raw category mean 9.67)

All four owner requirements are substantively met and independently evidenced (pure zero-dependency HTML/CSS/JS, working public HTTPS host, strong procedural 3D + music + honest formant vocalise, reproducible self-verification, no tester manipulation). However, two real behavioural defects and several verified claim/docs mismatches at HEAD mean the deliverable does not yet meet the "true 10/10, no material defects" bar. All findings are narrow and cheap to fix (see §Defects).

| # | Category | Score |
|---|---|---|
| 1 | Purity / zero-dependency | **10.0** |
| 2 | Hosting / TLS / headers / deployed↔repo sync | **10.0** |
| 3 | 3D engine & art direction | **10.0** |
| 4 | Procedural music | **10.0** |
| 5 | Procedural vocalise + honesty | **10.0** |
| 6 | Functional correctness & responsiveness | **9.5** |
| 7 | UX / accessibility | **9.0** |
| 8 | Robustness / performance / security | **9.5** |
| 9 | Self-verification / claims / docs | **9.0** |

**Environment:** GPU-less host; headless Google Chrome 143 (`/usr/bin/google-chrome`) with `--use-gl=angle --use-angle=swiftshader --enable-unsafe-swiftshader --ignore-gpu-blocklist --autoplay-policy=no-user-gesture-required`. Other reviewer agents ran concurrent SwiftShader renders (load average 7–38 during the audit). All my runtime probes on the live URL used **normal pages with no `bypass_csp`**, polling with `page.evaluate` arrow functions and real clicks/taps/keys; the strict CSP never blocked evaluation or app code (0 CSP violations).

**Scripts (all under `review/technical-round3/scripts/`):** `host_audit.py`, `probe_functional.py`, `probe_autotour_clock.py`, `probe_responsive.py`, `probe_default_soft.py`, `audio_spotcheck.py`.
**Evidence:** `review/technical-round3/evidence/*.json|log`, `review/technical-round3/audio/`, `review/technical-round3/shots/`, `review/technical-round3/verdict.json`.

---

## A. Purity / code / repo — **10/10**

**Source facts (my grep/AST counts, `evidence/host_audit.json` → `source_facts`):**

| Claim | Claimed | Verified |
|---|---|---|
| GL programs | 14 | **14** (`this.prog` in `js/main.js`; 23 `#version 300 es` shaders, 24 shader exports) |
| Shards / ticks | 150 / 108 | **150 / 108** (`buildShardSeeds(150…)`, `buildTickSeeds(108…)`) |
| Disk / dust / stars | 6,800 / 620 / 1,900 | **6,800 / 620 / 1,900**, sum **9,320** |
| Streaks | 300 | **300** |
| Acts / Oracle lines | 5 / 5 | **5 / 5** (`js/acts.js`, `VOICE_SPECS` in `js/audio.js`) |
| BPM | 96 | **96** (`const BPM = 96`) |
| JS modules / rings | 7 / 5 | **7 / 5** |

- **No dependency manifests:** no `package.json`, lockfile, `node_modules`, `vendor/`, `requirements.txt`, `pyproject.toml` in the repo. The 7 JS modules import only each other; the single dynamic `import('./audio.js')` in `js/main.js:37` is a same-origin relative module.
- **No network APIs in production files:** `fetch(`, `XMLHttpRequest`, `WebSocket`, `EventSource`, `sendBeacon`, `eval(`, `new Function` = **0 hits**. `http(s)://` appears only in own-site `og:`/`twitter:` meta tags (index.html:12,13,20) and the SVG `xmlns` (favicon.svg:1).
- **No samples / TTS / images / fonts:** `speechSynthesis|SpeechSynthesisUtterance` = 0, `new Audio(` = 0, `@font-face` = 0, `new Image` = 0, no base64 blobs; CSS uses system font stacks only; all graphics are inline SVG paths / procedural WebGL2 geometry (`js/geometry.js`); `js/audio.js` builds every sound from oscillators, seeded noise buffers, biquads, waveshapers, procedural convolution IRs and a four-formant vocal-tract synth (`scheduleVoiceLine`).
- **Live request audit:** desktop live page issues **10 unique same-origin resources** (`/`, `/css/style.css`, `/favicon.svg`, 7 × `/js/*.js`), 11 HTTP requests total (Chrome re-requests favicon), **0 external**, 0 failed — identical set on portrait and landscape. Across 8 live contexts: 62 requests, all `https://aetherion.sohail-remote.top` (`probe_functional.json`, `probe_default_soft.json`).
- **No tester manipulation:** grep for `playwright|webdriver|headless|validator|reviewer|__test` in production files → only an explanatory code comment (`js/main.js:86`). No user-agent sniffing or test-only branches. `?dbg=snap` is documented QA-only interpolation freeze, not tester-specific.
- **No secrets:** regex scan for API keys/private keys/tokens across tracked files → 0 hits.
- `og-cover.jpg` (1200×630, 126,948 B) is delivered for share cards and never requested by the app; `docs/cover.jpg` is byte-identical.

---

## B. Hosting / TLS / headers / deployed↔repo sync — **10/10**

**SHA-256 live = repo HEAD = `/var/www/aetherion` for all 11 delivered files** (`host_audit.json`):

| File | SHA-256 (live = HEAD = /var/www) |
|---|---|
| index.html | `72e656f65713ebb3e0278eb6ac093b7132d8256909ecdde34e8a29f58b06dd40` |
| favicon.svg | `ab9bad4ac82a7bb803b9fda90e36f86c6cc91dfcab588fc189d01b1f0fa4fe92` |
| og-cover.jpg | (all three equal; see `host_audit.json`) |
| css/style.css | `cbcfe331ebc0a31102aab04f94d3f85bf887b89621047993109de05f02424b6f` |
| js/acts.js | `5e51030360bc397d24f9280204f9c54203ed50ba2469b04530966e9ecfc96d28` |
| js/audio.js | `7cab72f7342c982842893c3387826edb7b01646b44928bc466bace2df5ff1df2` |
| js/geometry.js | `065ca1eeb389db401fb069b2155f039af9023dbf9b962c763b19e4a73d764e5c` |
| js/gl.js | `26af200a0ca68b0f2aed1a4bb877f4206241a6e86b6bb6e8816889e4edc53855` |
| js/main.js | `19bfc5d38d2dbed9cb53fb531439754e873be398a9a8602a8c2d33b68cd7c68f` |
| js/math.js | `3daa37bcccf0cb7e720b828e6b2cf7d1842212e5c09ad47223e50dc56301344a` |
| js/shaders.js | `b6084d4e3c567b11598097489c79d73a9d785c6e1db6e8cf88d78b79a8f5933d` |

- **HTTP/2 200**, correct `Content-Type` for all 11; `gzip` on all 10 text assets (`index.html` 17,747 → 5,626 wire bytes; `js/audio.js` 128,682 → 35,285; `js/main.js` 64,984 → 18,321), `Vary: Accept-Encoding`, `og-cover.jpg` identity.
- **HTTPS headers (all files):** `content-security-policy: default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'`; `strict-transport-security: max-age=31536000`; `x-content-type-options: nosniff`; `x-frame-options: DENY`; `referrer-policy: strict-origin-when-cross-origin`; `permissions-policy: camera=(), microphone=(), geolocation=()`; `cache-control: public, max-age=300`; **no `Server` header** on any HTTPS response.
- **HTTP→HTTPS:** `HTTP/1.1 308` → `https://aetherion.sohail-remote.top/` with `Server: Caddy`; `OPTIONS /` → `HTTP/2 405 allow: GET, HEAD` with `server: Caddy`. README documents exactly this (§Deployment) — verified true, not hidden.
- **TLS:** Let's Encrypt `CN=YE2`, cert `subject=CN aetherion.sohail-remote.top`, valid `Dec 16 20:42:37 2026 GMT → Mar 16 20:42:36 2027 GMT`; `openssl … -verify_return_error` exit 0; TLS 1.2 (ECDHE-ECDSA-AES128-GCM-SHA256) and TLS 1.3 (TLS_AES_128_GCM_SHA256) accepted. Matches README dates.
- **Caddyfile live:** `/etc/caddy/Caddyfile:508` block matches the README deployment snippet, `root * /var/www/aetherion`, `-Server`, CSP header block.
- `/var/www/aetherion` holds exactly the 11 files (plus `css/`, `js/` dirs); no `verify/`, `review/`, or source scripts are deployed.

---

## C. Runtime / functional verification (my Playwright probes on the LIVE URL)

### C1. Strict CSP normal page, default URL (no query string) — `probe_default_soft.json` → **11/11**
- `doc_status 200`; CSP header exact; **no `bypass_csp`**; ready under strict CSP; **0 CSP violations**; 0 console errors, 0 page errors, 0 external requests, 10 unique same-origin resources.
- **Software `soft` tier auto-selected on SwiftShader**: renderer `ANGLE (Google, Vulkan 1.3.0 (SwiftShader Device (Subzero)), SwiftShader driver)`, `quality=soft`, `softwareGL=true`, `body.is-soft`, `renderScale 0.56 → 0.495 → 0.42` adaptive, scene 717×403 → 538×302.
- Real click `#enterBtn` → entered Act I Genesis; **AudioContext `running`, levels non-zero** (42/48 bins active, bass 0.243); key `3` → Orbit; doc title updates.
- **Measured FPS (default soft, under host load ≈10):** intro **1.22 fps** over 9 s, after entry **0.56 fps** over 9 s. Fresh `functional-check` rerun measured **1.79 fps** (low tier). Across my probes: 0.28–1.79 fps. README's "0.3–1.5 fps (soft ≈0.75 intro / 1.5 after entry; low 0.3–1.0)" is in the right range; the host is genuinely GPU-less and the page stays responsive/correct.

### C2. Desktop strict-CSP flow probes — `probe_functional.json`, `probe_autotour_clock.json`
Passing checks (all real events on live URL):
- Boot (low tier), initial attract state (`attract`, act 2, `#ui.inert=true`, `#intro.inert=false`, `#about.inert=true`, no AudioContext before gesture).
- Intro focus trap cycles `#enterBtn ⇄ #skipBtn`; **keyboard Space on focused `#skipBtn` enters Act III Orbit** (native button activation; fresh 83/83 rerun also confirms Enter on Skip). Intro inert after enter, HUD un-inert.
- Audio after keyboard Skip: running, samples rising to level 0.245 / bass 0.668 / 48-bin max 194, non-silent.
- Keys `1–5` → all five acts (titles Genesis/Awakening/Orbit/Rift/Eternity, kickers, `aria-current`, `document.title`, `audio.act` in sync). `←/→` wrap correctly.
- Timeline click → Rift + **auto-tour pauses** (`autoTour=false`, `AUTO OFF`, toast "CINEMATIC TOUR PAUSED …"); manual key nav also pauses.
- Captions: "Every orbit bends the shape of time." / "THE ORACLE // TRANSMISSION 03" visible on Orbit voice window, hides after window; **driven by audio-session deltas, not wall clock** (fresh rerun: wall +1.67 s, act +1.67 s, audio +1.67 s; caption at actTime 4.03 vs audio session 4.05 s, Δ −0.02 s). *See D2 for the one-frame offset I measured under load.*
- Auto-tour: advances at act end (Genesis→Awakening; after Manifesto close Awakening→Orbit), pauses with `A` and stays put past act end.
- Manifesto: opens, focuses `#aboutClose`, `#about` non-inert / HUD inert; Tab cycle confined to `[aboutAutoBtn, aboutClose]`; **AUTO TOUR button toggles OFF→ON with text/aria-sync**; **act clock and audio keep advancing while open (actTime 23.2→>24.8, d_act == d_session < 0.15 s, level 0.309, ctx running) and auto-tour waits** (stayed on Awakening past its 24 s end); Esc closes, focus returns `#aboutBtn`, inert restored; auto-tour then advances.
- Hide/show UI via `H` → reveal pill **162.6×44 px, font 9.5 px**, click restores; mute/unmute via `M` and `#soundBtn` (aria-pressed, SOUND OFF/ON, levels 0 ↔ non-zero); canvas click surge, Space surge; drag orbit (yaw −0.57, pitch +0.17), wheel zoom, `R` reset, double-click reset; all requests same-origin; 0 console errors/page errors/CSP violations.
- `?tour=0` → auto-tour off (`AUTO OFF`), no errors.
- **Reduced motion** (separate context, `prefers-reduced-motion: reduce`): auto-tour off before/after enter; CSS animations off (`animation-name: none`, `.btn-primary::before display:none`); no auto-tour advance past act end. **Camera yaw/pitch/dist/targetX/targetY drift = 0.00000** (incl. targetY); **but FOV drifts — see D1.**
- **Fallbacks:** WebGL2 refused → `#fallback` visible with "THE ENGINE NEEDS WEBGL2" + "WebGL2 is not available on this device.", 0 uncaught errors; simulated shader compile error → fallback with `[shader background.vs] simulated compile error`, 0 uncaught page errors (one handled `console.error`); `AudioContext` undefined → visuals/acts work, status "ENGINE ACTIVE // SILENT", no errors; JS disabled → visible noscript panel "…Please enable JavaScript to enter the engine.".
- Probe result tallies: `probe_functional` 44/52. Six failures were probe-side sequencing/timing artefacts (my probe pressed a manual key which pauses auto-tour by design, and a Manifesto tap landed during the 0.15 s HUD visibility delay; all re-tested properly and PASS in `probe_autotour_clock`), one was a 0.28 s caption-vs-session offset under load (D2), and one was the reduced-motion FOV drift (D1). `probe_autotour_clock` 9/13: all auto-tour / Manifesto-clock / fallback checks PASS; failures are D1 (FOV after enter + after act switch) and D2 (caption visible sampled at actTime 4.284 vs session 4.904 → +0.620 s lag; the 4.284 s sample is also past my 3.2 s sampling window because frames were ~1 s apart). Net: **two real behavioural observations (D1, D2)**; everything else passes.

### C3. Official functional suite re-run on current HEAD — **83/83 PASS**
Ran in a clean `/tmp/r3repo` copy of HEAD (so the repo's own report was untouched): `python3 verify/functional-check.py` → **`FUNCTIONAL CHECKS: 83/83 passed · elapsed 187.7s`**, `console: []`, `pageerrors: []`, 0 external/failed requests, report copied to `evidence/functional_rerun_report.json`, log `evidence/functional_rerun_quiet.log`.
- Notes: boot ready 7.67 s; `act_clock_follows_audio_session`: wall +1.67 s, act +1.67 s, audio +1.67 s, 1.79 fps; `caption_synced_on_real_audio_clock`: actTime 4.03 s vs audio 4.05 s (Δ −0.02 s); reduced-motion camera drift 0.000000 (its test does not include FOV); mobile/landscape targets 44 px, headline two lines (74 px / 36.995 px LH), touch legend, in-flow close.
- A first rerun attempt while another reviewer's browser starved the CPU (load ≈37, 0.28 fps) failed one check: `act_clock_follows_audio_session [wall +10.57s, act +6.06s, audio +6.06s]` — `act == audio` exactly; Chromium's AudioContext clock itself lagged wall time under starvation. Environment artefact, not an app defect; the quiet rerun passes.

### C4. Responsive / touch probes (LIVE, normal pages, `has_touch + is_mobile`) — `probe_responsive.json` → **43/43 PASS**

**Portrait 390×844** (coarse pointer, `body.is-touch`, dpr 2):
- Intro: Enter 370×66, Skip 370×44, in viewport; microtype floor **min 9.5 px, 0 bad**; no horizontal overflow (scrollWidth 390).
- Tap Skip → Orbit (AudioContext running, auto-tour ON). HUD visible targets at final layout: brand 129×44, SOUND 95.4×44, MANIFESTO 84×44, chapters 51.1/51.1/117.6/51.1/51.1 × 46 — all ≥44 px; `#autoBtn` & `#fullscreenBtn` hidden; microtype floor min 9.5 px; no overflow. Tap canvas → surge (wave + surge > 0.3).
- Manifesto: opens via tap, touch legend (`DRAG/PINCH/TAP/SOUND/MANIFESTO/AUTO TOUR`) shown, desktop legend and ESC kbd hidden; final layout measured after slide-in: **CLOSE 62.2×44, `position: static`** (in flow), bottom 62 ≤ title top 70 ≤ lead top 158 (no overlap); **headline 74.0 px tall = 2.0 × 36.995 line-height**, fs 36.27 px, "Nothing here was downloaded."; AUTO TOUR 128.7×44, `aria-pressed=true`; microtype min 9.5 px; no horizontal overflow. AUTO TOUR button toggles OFF→ON with text sync (tested after scrolling it into view as a user would — panel is 844 client / 1,463 scroll height, `overflow-y:auto`).
- Tap chapter I → Genesis, auto-tour pauses (`AUTO OFF`, toast); reopen Manifesto shows `AUTO TOUR · OFF`; tap resumes `ON`; close returns HUD. Caption on Orbit: visible, opacity 1, rect [16, 684.4, 358, 97.6] inside 390×844, fs 21 px, text "Every orbit bends the shape of time." Reveal pill 162.6×44 in viewport, fs 9.5; tap restores UI. 0 console/page errors.

**Landscape 844×390** (coarse):
- Intro: Enter 212.8×57.3, Skip 140.2×57.3, both in viewport; microtype 9.5 px floor; no overflow. Tap Skip → Orbit.
- Visible controls: brand 144×44, SOUND 102.4×44, MANIFESTO 87.5×44 (auto/fullscreen intentionally hidden); chapters 146.6×44 each; microtype 9.5 px; no overflow.
- Manifesto: final panel [74, 0, 770, 390], CLOSE 62.2×44, AUTO TOUR 128.7×44, microtype 9.5 px, no h-overflow. Caption on Orbit visible (opacity 1, fs 16 px, rect [272, 265, 299, 59] in viewport, text correct). Reveal pill 162.6×44 in viewport; tap restores. 0 console/page errors.

**My live screenshots** (`review/technical-round3/shots/`): `live_default_soft_intro.png`, `live_default_soft_orbit.png`, `desktop_orbit_after_probes.png`, `portrait_intro.png`, `portrait_orbit_caption.png`, `portrait_manifesto.png`, `landscape_intro.png`, `landscape_manifesto.png`, `landscape_orbit_caption.png` — visually rich, legible, on-brand; the engine reads clearly on desktop, portrait and landscape.

---

## D. Audio / vocalise — independent spot-check — **10/10** (music, vocalise+honesty)

`audio_spotcheck.py` renders via `verify/audio-offline.html` → `window.verify.renderBase64(opts)` from a clean local server of HEAD, and re-analyses with my own numpy/ffmpeg implementation (not the author's functions). Full JSON: `review/technical-round3/audio/spotcheck.json`, log `evidence/audio_spotcheck.log`.

**Determinism note:** byte SHA-256 differs run-to-run for full mixes/voice stems/surge SFX (Web Audio offline summing/compressor residual at −45…−112 dBFS; `makeTransient` in `js/audio.js:910` seeds RNG with `Math.random()`), while `hover` matches bit-exactly. So SHA equality is not a valid staleness test; **metric reproduction is.**

**Current-code re-renders (Act III, my renders) vs author report:**

| Measurement | Report | My re-render (current HEAD) |
|---|---|---|
| Act III full 14 s | −15.0 LUFS, TP −1.8, 0 clipped | **−15.0 LUFS, TP −1.8, 0 clipped** |
| Act III no-voice centroid | 1413 Hz, bass+sub 29.4%, A treble+air 9.2%, raw 7.2%, gap 7.1 dB | **1413.2 Hz, 29.40%, 9.19%, 7.25%, 7.08 dB** (bands identical to 0.01%) |
| Act III dry Oracle (>2.5 kHz) | 9.98% (>2k 12.8, >4.5k 2.2), centroid 865.5 | **9.98%, 12.80%, 2.20%, 865.5 Hz** |
| Act III duck depth / voice margin | −6.13 dB; +11.68 / +13.83 / +12.86 / p10 +9.88 dB | **−6.12 dB; +11.67 / +13.80 / +12.80 / p10 +9.90 dB** |
| Act III voice-in-mix envelope corr | r = 0.985 @ 0 ms; pre-voice residual −49.5 dBFS | **r = 0.978 @ 0 ms; −49.45 dBFS; during −15.67 dBFS** |
| Act V dry Oracle (>2.5 kHz) | 5.88%, centroid 664.9 | **5.88%, 664.9 Hz** (from current-code dry stem) |
| Act III high-band ownership | 30.39% | **30.39%** |

**Independent analysis of the suite WAVs (all five acts, own numpy/ffmpeg):**

| Act | Music-only centroid / bass+sub / A treble+air / raw / gap | Dry Oracle >2.5 kHz (centroid) | Duck depth; voice vs ducked (250–4500 Hz; 1–4.5 kHz; 300 ms p10) | 25 s bar-RMS delta | >2 kHz excess share |
|---|---|---|---|---|---|
| I Genesis | 1522 Hz / 13.96% / 8.15% / 6.86% / 1.56 dB | 13.14% (1041.6 Hz) | −6.29 dB; +13.51; +10.20; +7.75 dB | +2.45 dB | 37.91% |
| II Awakening | 1123 Hz / 29.79% / 12.81% / 6.96% / 6.80 dB | 8.66% (823.1 Hz) | −6.33 dB; +16.34; +18.16; +12.08 dB | +4.49 dB | 54.51% |
| III Orbit | 1413 Hz / 29.40% / 9.19% / 7.25% / 7.08 dB | 9.98% (865.5 Hz) | −6.13 dB; +13.83; +12.86; +9.88 dB | +1.67 dB | 30.39% |
| IV Rift | 904 Hz / 29.21% / 7.55% / 4.46% / 8.83 dB | 16.80% (1219.0 Hz) | −5.91 dB; +10.51; +10.85; +3.22 dB | +0.11 dB | 51.07% |
| V Eternity | 1295 Hz / 25.73% / 4.56% / 4.47% / 7.94 dB | 5.88% (664.9 Hz) | −6.51 dB; +9.61; +6.66; **−0.34 dB** | +2.23 dB | 4.87% |

All values reproduce README tables / `verify/audio/report.json` (README main tables: **0 numeric mismatches**; verified across loudness, true-peak, RMS, band vectors, centroids, dry timbre, duck/margins, long-form bars, SFX peaks/RMS/centroids/clipping). SFX: all 0 clipped, peaks −13.7 (surge) / −12.0…−12.4 (transitions) / −38.8 (hover) / −34.6 dBFS (click); my re-renders match. Voice-weights: transforms are genuinely four-formant (`js/audio.js:1580-1610`: 4 bandpass F1–F4 + low-passed shaped noise, saw + triangle + detuned halo + sub), no samples/TTS. Long-form 25 s bars show the claimed arcs (Rift flat by design, not claimed to build).

**Honesty & blind transcription:** README/Manifesto/index repeatedly state "stylised synthetic vocalise; captions carry the words; no speech engine, no TTS, no word-for-word claim" — verified in text; no such claim found that contradicts it. My blind Gemini (`gemini-4-hydrogen-high`, no context) transcriptions of current-code dry stems:
- Act III dry → `[غير واضح]` (unclear) — `audio/transcribe_act2_dry.md`
- Act V dry → `[غير واضح] to be able` — `audio/transcribe_act4_dry.md`
This is consistent with the README's honest disclaimer ("does not reliably recover the words as plain English speech"), not a contradiction: the project explicitly presents captions as carrying the words and makes no speech-engine claim.

**Minor:** the report was produced while `js/audio.js` was edited at 10:39:49 (suite 10:31:30–10:47:35; `act4_eternity_duckonly.wav` 10:39:20, long-form/SFX/live after) — see D4. Also Act V's 300 ms SNR p10 is −0.34 dB (weakest moment), and the README prints this honestly.

---

## E. Robustness / accessibility / security / performance

- **Security:** strict CSP with no `unsafe-inline`/`unsafe-eval`, `frame-ancestors 'none'` + `X-Frame-Options: DENY`, `object-src 'none'`, `base-uri 'none'`, `form-action 'none'`, HSTS 1 y, nosniff, referrer, permissions, no inline scripts/styles/handlers in `index.html`, no `eval`/`new Function`, no dynamic HTML with user input (only static act data → `innerHTML` in `buildChapterButtons`), no external links/`target=_blank`, no secrets. Verified 0 CSP violations on normal pages.
- **Fallbacks verified live:** WebGL2 unavailable, shader compile error, AudioContext unavailable, JS disabled — all graceful with 0 uncaught errors.
- **Accessibility:** semantic `<main>`, `<header>`, `<nav>`, `<aside>`, `<footer>`, dialogs with `role=dialog aria-modal` + labels, `inert` on background, focus traps in intro/Manifesto, focus-visible outlines, aria-pressed labels, live regions, 9.5 px microtype floor across desktop/portrait/landscape/Manifesto, 44 px targets in portrait & landscape, touch legend, in-flow Manifesto close, two-line mobile headline, reduced-motion auto-tour off + CSS motion off + yaw/pitch/dist/targets snapped. **Gap:** FOV damping not snapped under reduced motion (D1). Minor: two `<h1>` elements exist in DOM (one per state, non-active hidden/inert); `<html lang="en">`.
- **Performance:** honest software tier (`soft` auto on SwiftShader, adaptive 0.56→0.42, low-cost shaders, no backdrop blur), quality overrides `soft/low/balanced/high/ultra`, `?adaptive=0`, `?tour=0`, measured 0.28–1.79 fps depending on host contention (1.22 intro / 0.56 post-entry default-soft; 1.79 low in fresh suite), documented honestly (0.3–1.5 fps, "not 60 fps here", 60 fps target on hardware unverifiable on this GPU-less box). Audio cleanup: old sessions faded + disconnected on timer, `dispose()` closes context; no leaks observed in console.
- **Console:** zero errors/page errors in all runs; **7 Chrome warnings** on audio playback: `Oscillator.frequency.value 23502 / 24899.6 / 27948.8 / 37307.2 outside nominal range [-22050, 22050]; value will be clamped.` (D5, non-error).
- **Nits (code reading):** invalid `?quality=foo` → `'high'` even on SwiftShader (js/main.js:78-79); in an AudioContext-less browser `toggleMute()` briefly toasts "SOUND ARMED" before `start()` resolves false and reverts (D6).

---

## F. Docs / claims / evidence

- `python3 verify/docs-check.py` → **49/49 passed** (reproduced at 10:53).
- README main measurement tables vs `verify/audio/report.json`: **0 mismatches** for all full-mix, music-only, dry-timbre, duck/margin, long-form and SFX values; counts (14 GL programs, 150, 108, 6,800, 620, 1,900, 9,320, 300, 5 acts, 5 lines, 96 BPM, 7 modules) all true; "10 same-origin resources" true (10 unique URLs); FPS caveat, Oracle disclaimer, CSP, TLS dates, deployment commands, Caddy block, 308/OPTIONS `Server: Caddy` caveat, microtype/touch/clock/Mani-festo claims verified.
- **Verified inaccuracies at HEAD (D3):**
  - README:259 "Functional suite extended to **81** checks" — actual **83/83** (line 134 and reports say 83).
  - README:257 "A-weighted treble+air **4.4–12.7%**" — measured 4.56–12.81 (≈4.6–12.8; own table lists 8.2/12.8/9.2/7.5/4.6).
  - README:257 "bass+sub **14–35%**" — measured 13.96–29.79 (35% is the test threshold, not the max).
  - README:257 "(see table **below**)" — table is above.
  - README:258 "voice presence/air EQ **removed**" — code keeps `peaking 2600 Hz +1.5 dB` and `lowshelf 190 Hz +2.5 dB` (`js/audio.js:822-823`); high-shelf was replaced, presence reduced from +3.2.
  - `verify/audio-offline.html:107` voice note still says three formants F1–F3, highpass 85 Hz, duck 50% (current: four F1–F4, 115 Hz, 48% / 45%).
- **Report freshness (D4):** author `verify/functional-report.json` generated `10:36:19`; last `js/audio.js` edit `10:39:49`; author audio suite ran `10:31:30→10:47:35` spanning that edit (`act4_eternity_duckonly.wav` 10:39:20; long-form/SFX/live after). Independent current-code re-renders reproduce all reported metrics within rounding and a fresh functional run is 83/83, so substance is current; timestamps are the only hygiene gap.
- **Author reports vs my re-runs:** functional **83/83** reproducible (fresh 187.7 s, 0 errors); audio 67/67 metrics independently reproduced; live 35/35 facts independently re-verified (headers, hashes, TLS, CSP normal page, requests, fallbacks); docs 49/49 reproduced.
- Git: branch `feat/aetherion-engine`; HEAD = origin = PR #1 head `b8e2592…`; PR OPEN/MERGEABLE; `review/technical-round3/` untracked. Uncommitted working-tree edits by another actor at 11:37:25 are documented at the top and were not part of this assessment.

---

## Defects (prioritized)

| ID | Pri | Area | Defect | Evidence | Fix |
|---|---|---|---|---|---|
| **D1** | **P2** | Accessibility / reduced motion / README claim | **Camera FOV is still damped under `prefers-reduced-motion`** → camera is not static; README "camera/mood damping disabled" is false; author's reduced-motion test omits FOV. Measured after Enter: FOV 37.5903 → 36.7971 over 7.8 s act time; after key 4 (Rift): 37.0669 → 38.5206 (converging to 39.5). yaw/pitch/dist/targetX/targetY are 0.00000 drift. | `evidence/probe_autotour_clock.json` (`reduced_enter_samples`, `reduced_rift_samples`), `evidence/probe_functional.json` (`reduced_camera_samples`) | `js/main.js` `updateCamera`: `damp(this.cam.fov, …, (this.dbg.includes('snap') \|\| this.reducedMotion) ? 1000 : 1.3, dt)`; add `fov` to the reduced-motion static-camera check. |
| **D2** | **P3** | Audio-session clock / captions | **Act clock integrates audio-session deltas from the first rendered frame after enter/setAct** (first frame adds 0), so `actTime` lags `ctx.currentTime − session.startedAt` by the interval to the next rendered frame: caption visible at `actTime=4.284` vs audio session `4.904` (**+0.620 s lag**) at ~1 fps; 0.28 s in another run; 0.02 s in the quiet 83/83 run. No wall-clock drift and no accumulation, but on the software tier captions can appear up to one frame after the vocalise starts — README's "driven by the actual AudioContext session clock … cannot drift apart" overstates exactness. | `evidence/probe_autotour_clock.json` (`caption_clock`), `evidence/probe_functional.json` (`caption_clock`), `evidence/functional_rerun_report.json` | On first available frame after a sync set `actTime = sc.elapsed` (or `_audioElapsedPrev = 0`); then actTime == session elapsed absolutely. |
| **D3** | **P3** | Docs / claims | **README round-3 narrative factual slips** ("81 checks" vs 83; "4.4–12.7%" vs 4.56–12.81; "14–35%" vs 13.96–29.79; "voice presence/air EQ removed" while +1.5 dB @2.6 k and +2.5 dB lowshelf @190 remain; "see table below" when above) and **stale `verify/audio-offline.html` voice copy** (F1–F3 / 85 Hz / 50%). | README:257-259, `js/audio.js:822-823`, `verify/audio-offline.html:107` | Correct the four lines and harness note; add these tokens to `docs-check.py`. |
| **D4** | **P3** | Evidence freshness | Author functional/audio reports' timestamps straddle the last `js/audio.js` edit (functional 10:36:19 < 10:39:49; audio suite 10:31:30–10:47:35). Substance confirmed current by my re-renders (metrics within rounding) and fresh 83/83 rerun, but WAV SHA-256 is not bit-reproducible (offline residual; `Math.random()` in `makeTransient`), so report+code should be refreshed/committed together. | `stat` mtimes; `evidence/audio_spotcheck.log` (`determinism_vs_existing`), `evidence/functional_rerun_report.json` | Re-run reports after final code edit, commit together; note non-bit-exact determinism in report metadata. |
| **D5** | **P4** | Console cleanliness | 7 non-error Chrome warnings: `Oscillator.frequency.value … outside nominal range [-22050, 22050]` (up to 37,307 Hz) during audio/SFX; clamped automatically. | `evidence/functional_rerun_report.json` `console_warnings_or_errors`, author `verify/functional-report.json` | Clamp oscillator sweep endpoints to Nyquist. |
| **D6** | **P4** | Minor robustness nits | Invalid `?quality=` coerces to `high` even on SwiftShader (js/main.js:78-79); in an AudioContext-less browser `toggleMute()` briefly toasts "SOUND ARMED" before `start()` resolves false. | code reading | Invalid quality → default/soft tier; arm via `startAudioFor` result. |

**What already passes cleanly (do not regress):** all purity/zero-asset facts, SHA equality of 11 files, CSP/headers/TLS/gzip/Server stripping, 10 same-origin resources & 0 external, strict-CSP normal-page boot/enter/audio/acts, all mobile/landscape layout & 44 px/9.5 px/legend/two-line/in-flow targets, focus traps + inert, Manifesto clock/audio/auto-tour behaviour, auto-tour advance/pause, mute/surge/drag/wheel/reset, `?tour=0`, WebGL2/shader/no-audio/no-JS fallbacks, soft auto-tier on default URL, audio claims (music-only balance, dry Oracle timbre, duck/margins, long-form arcs, SFX, honest vocalise framing), docs-check 49/49 and fresh functional 83/83.

---

## Evidence index

- `review/technical-round3/verdict.json` — machine-readable verdict, scores, defects.
- `review/technical-round3/evidence/host_audit.json|.log`, `gzip_check.log` — headers, TLS, SHA-256 equality, purity scan, source facts, CSS font floor, secret scan.
- `review/technical-round3/evidence/probe_default_soft.json|.log` — default live URL, strict CSP no-bypass, soft tier, FPS, audio, requests.
- `review/technical-round3/evidence/probe_functional.json|.log` — desktop flows, captions/clock, auto-tour, Manifesto, reduced motion, fallbacks, no-JS.
- `review/technical-round3/evidence/probe_autotour_clock.json|.log` — auto-tour/Manifesto re-test, caption-vs-session clock, reduced-motion FOV measurements.
- `review/technical-round3/evidence/probe_responsive.json|.log` — portrait 390×844 + landscape 844×390 targets, microtype, Manifesto, captions, tap surge, reveal pill.
- `review/technical-round3/evidence/functional_rerun_report.json`, `functional_rerun_quiet.log`, `functional_rerun.log` — fresh 83/83 run on HEAD and the load-37 environment-failure run.
- `review/technical-round3/audio/spotcheck.json`, `evidence/audio_spotcheck.log`, `audio/rerender_*.wav`, `audio/transcribe_act2_dry.md`, `audio/transcribe_act4_dry.md`, `evidence/transcribe_act*.log` — independent audio renders, analysis, blind transcription.
- `review/technical-round3/shots/` — live screenshots (desktop default-soft intro/orbit, portrait intro/orbit+Manifesto, landscape intro/Manifesto/orbit+caption).
- Source evidence: `verify/docs-check.py` run (49/49) at 10:53; `git status`, `gh pr view 1`.
