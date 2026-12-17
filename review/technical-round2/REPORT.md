# ÆTHERION — Independent Technical Round-2 Review

**Reviewer:** independent senior QA lead / technical validator (did not build the project)
**Target:** https://aetherion.sohail-remote.top/ · repo `/home/ubuntu/.t3/scratch/2026-12-16-goal-3d-s-tier-5-b8da3eac`
**Audited revision:** `feat/aetherion-engine` @ `5070a85028d8195665011864374ba2526eeea8a9` (PR #1, open, mergeable, head SHA matches)
**Audit window:** 2026-12-17 00:30–01:26 UTC (08:30–09:26 local) · all probes independent; earlier `review/technical/`, `review/visual/`, `review/audio/` reports and author claims were not used as evidence.
**Verdict: NOT PASSED — 8.7 / 10 overall** (pass requires true 10/10).

> **Repo-state cutoff note:** at 00:30 UTC live, `/var/www/aetherion`, `HEAD` and `origin` all agreed byte-for-byte. Beginning ~01:09 UTC, **external uncommitted edits** appeared in the working tree (`index.html`, `css/style.css`, `js/{acts,audio,main,shaders}.js`, `verify/functional-check.py`, `.gitignore`; 309 insertions/200 deletions by 01:25 UTC). `HEAD`, `origin` and the live site remained `5070a85`; live still matches `HEAD` (`git show HEAD:<file>`) and not the worktree. This review covers the **live artifact + committed HEAD `5070a85` only**; the uncommitted WIP was neither used nor scored. This audit wrote only under `review/technical-round2/`.

---

## 1. Scores

| Category | Score | Summary |
|---|---:|---|
| Purity / zero-dependency | **10.0** | Pure HTML/CSS/JS; 7 local ES modules; zero libraries, assets, samples, fonts, remote calls. Verified static scan + runtime request log. |
| Hosting / TLS / headers / deployed↔repo sync | **9.0** | Live = repo HEAD = `/var/www/aetherion` for all 11 files; HTTP/2, valid LE cert, gzip, HSTS, nosniff, Referrer-Policy, Permissions-Policy, cache, Server stripped. Gaps: no CSP, no clickjacking protection; `Server: Caddy` on 308/405. |
| 3D engine & art direction | **9.5** | Hand-written WebGL2: 14 programs, procedural geometry/shaders, HDR path, 5 distinct acts. Fresh 1440×900 high-quality captures confirm strong original art direction and distinct moods. |
| Procedural music | **9.5** | Real Web Audio composition: 96 BPM, 5 movements, synthesis only; fresh offline renders reproduce README loudness/peak table; live audio non-silent, mute/act switching verified. |
| Procedural speech/vocalise + honesty | **9.0** | Real formant synthesiser (glottal saw + 3 formants + fricative noise, phoneme plan, ducking), no TTS/sample. Blind transcription of fresh dry stem: “UNINTELLIGIBLE / SYNTHETIC VOCALISE … no clearly intelligible words”. Copy now honest (vocalise + synced captions); residual “speech” wording in README:74/code comments. |
| Functional correctness & responsiveness | **8.5** | All core interactions pass. Caption window tracks wall/act clock, but leads the actual AudioContext session by up to ~2.4 s on this headless host; software FPS 0.3–1.0 makes feedback/transitions 3–8 s slow. |
| UX / accessibility | **7.5** | Focus traps + inert, keyboard Skip Enter/Space, 2-line mobile headline, in-flow close, portrait 44 px main controls, no overflow, reduced-motion basics all verified. Gaps: 8 px text remains, reveal pill 139×32 px (8 px font), landscape phone targets 25–38 px. |
| Robustness / performance / security | **7.5** | WebGL2 fallback, no-JS message, strict-CSP compatibility, resize, adaptive `soft` tier verified. Gaps: no CSP/frame-ancestors live, 0.3–1.0 fps software rendering / overstated “responsive”, residual reduced-motion drift. |
| Self-verification / claims / docs | **7.5** | 70/70, 33/33, 29/29 reports exist, fresh relative to prod files, and major parts reproduced independently. But README has material false claims (microtype floor, Oracle stem durations, CSP rationale, responsiveness/FPS, small table typos) and tests skip/force parts of real-time sync. |
| **Overall** | **8.7** | **NOT PASSED** |

Average of the nine category scores = 78.0 / 9 = **8.67 ≈ 8.7**. Calibration: 10 means every requirement met with verified evidence and no material defects. Here the core engineering is strong, but the phone microtype/touch-target claims, missing CSP, caption-vs-audio timing on the target software environment, and README inaccuracies are real gaps.

---

## 2. Owner requirements

| # | Requirement | Verdict | Evidence |
|---|---|---|---|
| 1 | Pure HTML/CSS/JS, no Three.js/libraries/assets, from scratch | **MET** | `static_audit.json`; 7 local imports; scan zero for fetch/XHR/WebSocket/eval/speechSynthesis/samples/fonts/base64/external scripts; runtime 10 unique same-origin resources, 0 external. |
| 2 | Hosted on server with working public link | **MET** (header hardening gap) | `live_files` 11/11 HTTP 200, live = HEAD = `/var/www/aetherion`; Caddy static `root * /var/www/aetherion; file_server; encode zstd gzip`; valid LE cert 2026-12-16→2027-03-16. No CSP/X-Frame-Options. |
| 3 | Extraordinary unique 3D demo with sound and speech/vocal synthesis made by itself | **SUBSTANTIALLY MET** | 14 raw WebGL2 programs verified + fresh high-res captures; fresh offline/live audio verified; real formant vocalise verified, honestly labelled. Intelligibility is absent by design/acknowledged limitation; vocalise quality is “buzzy/robotic” per blind transcript. |
| 4 | Self-verification + independent validator, legitimate 10/10 to pass | **NOT MET (8.7/10)** | Independent probes found P1/P2 defects below; README overclaims in several places. |

---

## 3. Verified claims ledger (HEAD 5070a85 / live)

| Claim | Verdict | Independent evidence |
|---|---|---|
| 14 GL programs | **TRUE** | Runtime `Object.keys(app.prog).length === 14`; 14 `P(...)` entries in `js/main.js`; 24 shader exports incl. `NOISE`. |
| 150 shards / 6,800 disk / 620 dust / 1,900 stars / 300 streaks / 108 ticks | **TRUE** | Runtime counts `{shards:150, disk:6800, dust:620, stars:1900, streaks:300, ticks:108}`; source calls match. |
| 9,320 points of light | **TRUE** | 6,800 accretion + 620 dust + 1,900 stars = 9,320 `GL_POINTS`. |
| 5 acts / 5 Oracle lines | **TRUE** | 5 ACTS, 5 voice specs; `acts.js` hero quotes are distinct from Oracle captions (README table lists captions, correct). |
| 10 same-origin static resources, 0 external requests | **TRUE** | First load: document + CSS + 7 modules + favicon = 10 unique, all `https://aetherion.sohail-remote.top/`; duplicate favicon later makes 11 total requests, all same-origin; 0 external in all runs. |
| 11 delivered resources live 200 + SHA-256 match repo/deploy | **TRUE** | `static_audit.json` `live_files`: index, CSS, 7 JS, favicon, og-cover all 200, correct content types, `matches_repo=true`, `matches_deploy=true`. |
| 7 local ES modules, no dependencies | **TRUE** | 7 files in `js/`; imports only `./math.js`, `./gl.js`, `./geometry.js`, `./shaders.js`, `./acts.js`, `./audio.js`; no package/lock/node_modules/vendor manifests. |
| No images/fonts/samples/base64/speechSynthesis | **TRUE** | Scan: no `<img>`, `@font-face`, CSS `url()`, data URIs, `<audio>`, `decodeAudioData`, `AudioWorklet`, `speechSynthesis`, `eval`/`new Function`. `favicon.svg` only `url(#g)` internal gradient; `og-cover.jpg` is share-card meta only, never requested by app. |
| 70/70, 33/33, 29/29 reports | **TRUE (reports exist & pass)** | `functional-report.json` 70/70 @ 08:26:08; `audio/report.json` 33/33 @ 07:50:39; `live-report.json` 29/29 @ 00:27:33 UTC. All generated after latest prod file mtimes. Freshness caveat: tests force `actTime` for several checks (see D4/D5). |
| Audio table loudness/peaks | **TRUE** | Fresh ffmpeg ebur128 from fresh renders: −14.4/−2.3; −15.0/−2.8; −13.9/−2.2; −13.3/−1.9; −14.1/−2.5 LUFS/dBFS. Matches README table. |
| “Five oracle stems (4.3–5.1 s each including pauses)” | **FALSE** | Oracle target durations: 4.30, 3.65, 4.15, 4.70, 5.05 s. Rendered stems: 6.10, 5.45, 5.95, 6.50, 6.85 s. Neither range is 4.3–5.1 s. |
| “no information text below 8.5px phone / 9.5px desktop” | **FALSE** | Phone Manifesto: 16 direct-text items at 8 px (ESC, 11 key chips, 4 stat captions). Desktop: 7 intro items <9.5 px, 16 HUD items (keycaps 8 px), 19 Manifesto items (8–9 px). |
| “No CSP … earlier script-src 'self' blocked Playwright's test evaluator” | **CSP absent: TRUE; rationale: NOT SUPPORTED** | Strict CSP probe (`default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'`) loaded, booted, entered Orbit, audio running, Space surge, Manifesto opened — zero CSP violations/errors with Playwright. |
| Oracle honesty (vocalise + captions; no “word for word”) | **SUBSTANTIALLY TRUE** | README:75, index.html:260/291, Manifesto, footer all say vocalise / not a speech engine / no TTS; no positive “word for word” claim (only historical/negated). Residual “speech” wording in README:74 and `audio.js` comments. |
| “Synced to the Oracle” at ~1 fps | **PARTIAL** | Act clock tracks wall (within frame stalls), captions appear on wall/act time; but act clock starts at click while AudioContext clock starts ~1.9–2.0 s later in this headless environment → caption window leads actual audio by up to ~2.4 s. |
| “Default hardware high; software → soft (0.56→0.42)” | **TRUE** | Live default: quality `soft`, softwareGL true, renderScale 0.56 → 0.42, scene 605×378 at 1440×900. |
| Software renderer “a few FPS … functional, synced and responsive” | **OVERSTATED** | Live default: 0.75–1.5 fps; live low 1440×900: 0.5–1.0 fps; local low 1280×720: 0.33–0.66 fps. UI transitions took 3.1 s (HUD fade-in), 3.6 s (reveal restore), 7.6 s (pill visible in one run). |
| Working tree clean / pushed | **HEAD pushed; worktree no longer clean** | `HEAD == origin == 5070a85`, ahead/behind 0/0, PR #1 open/mergeable. External WIP edits appeared mid-audit (see cutoff note). Initial status already had untracked `review/visual/*.log` and `verify/__pycache__/`. |

---

## 4. A — Purity, code & repo audit

**Evidence:** `review/technical-round2/evidence/static_audit.json`, `static_audit.log`, `desktop_live.json` (`requests`), `smoke.json`.

- **Tree/manifests:** no `package.json`, lockfiles, `node_modules`, `vendor`, import map. 7 JS modules only; all 7 imports are relative local `.js` files (`imports_all_relative_local=true`). Dynamic import only `import('./audio.js')` (local).
- **Dangerous/network APIs in production code (comments stripped):** `fetch` 0, XHR 0, WebSocket 0, EventSource 0, sendBeacon 0, importScripts 0, `new Worker` 0, external `<script src>`/`<link href>` 0, `speechSynthesis` 0, `eval`/`new Function` 0, data URIs 0, `<audio>`/`new Audio(` 0, `decodeAudioData` 0, AudioWorklet 0, `atob`/`btoa` 0, `@font-face` 0, `@import` 0, CSS `url()` 0, `<img>` 0, localStorage 0. One `innerHTML` (static chapter-button template from own `ACTS`, no user input). No Three.js code; the two `three` regex hits are prose in `index.html` (“three-tier bloom”, “No Three.js”).
- **Raw URLs in production files:** only 3 same-origin og/twitter meta URLs (`https://aetherion.sohail-remote.top/`, `/og-cover.jpg`) and SVG namespace `http://www.w3.org/2000/svg` in `favicon.svg`. No remote runtime reference.
- **Runtime request list (live low, first load):**
  `/` (document), `/css/style.css`, `/js/main.js`, `/js/math.js`, `/js/gl.js`, `/js/geometry.js`, `/js/shaders.js`, `/js/acts.js`, `/js/audio.js`, `/favicon.svg` — 10 unique same-origin, 0 external, 0 failed. A second `/favicon.svg` request occurred later (11 total), still same-origin.
- **Secrets:** secret-pattern scan across all tracked files returned 0 hits; no `.git`/README/docs exposed on live (404).
- **Counts / shaders:** verified statically and at runtime (see ledger). 14 programs, 24 shader exports, 5 rings, 5 acts, 5 voice lines, 150 shards, 6,800 disk, 620 dust, 1,900 stars, 300 streaks, 108 ticks.

**Result: Purity 10/10.**

---

## 5. B — Runtime & functional verification

All probes used `/usr/bin/google-chrome` 155.0.8059.39 headless with `--use-gl=angle --use-angle=swiftshader --enable-unsafe-swiftshader --ignore-gpu-blocklist --autoplay-policy=no-user-gesture-required`. Functional probes used `?quality=low&adaptive=0` unless stated. No probe forced `actTime`; the only instrumentation was counting `audio.surge()` calls and body `.is-surging` class mutations, plus `?dbg=snap` only for the deterministic high-res art stills.

### 5.1 Desktop live — `desktop_live.py` → `evidence/desktop_live.{json,log}`

Raw 45 checks: **44 passed**; the single raw timeout (`ui.show_reveal_button`, 7 s wait at ~1 fps) was verified functionally by mobile tap tests and local `reveal_local.py` (3.59 s to restore), so it is a **timing-slowness symptom**, not a logic failure.

Verified PASS:
- **Boot/intro:** live low boot 9.65 s (first run), 4.81–7.2 s later runs; WebGL2 + HDR true, SwiftShader; 14 programs; counts; quality `low`; 10 same-origin requests; 0 console errors/page errors/failed requests; intro attract + HUD `inert` + About `inert`.
- **Title dialog focus trap:** Tab sequence `enterBtn → skipBtn → enterBtn → skipBtn → enterBtn` (Shift+Tab wraps backward).
- **Keyboard Skip CTA:** focus `#skipBtn` + Enter enters Act III Orbit, audio starts, intro becomes `inert`/aria-hidden, HUD active. `skip_space_probe.py` additionally passes **Space and Enter on both `#skipBtn` and `#enterBtn`** (4/4): Skip → Act 3, Enter → Act 1, audio started, no errors.
- **Audio:** AudioContext `running`; non-silent levels (e.g. level 0.0938, bass 0.4311, mid 0.2295, treble 0.063); `SOUND ON`, not muted.
- **Caption Orbit:** appears with “Every orbit bends the shape of time.” / “THE ORACLE // TRANSMISSION 03” in real time.
- **All 5 acts via keys 1–5:** titles Genesis/Awakening/Orbit/Rift/Eternity, kickers, active input, `audio.act`, timeline active state and caption labels all match.
- **Manual navigation pauses auto tour:** pressing `1` while autoTour true sets autoTour false, AUTO OFF, toast “CINEMATIC TOUR PAUSED · YOU DRIVE — PRESS A OR USE MANIFESTO TO RESUME”.
- **Arrows/wrap:** act 4 → ArrowRight wraps to 0; ArrowLeft 0 → 4 → 3. Timeline click `.chapter[data-act="1"]` switches to Awakening, tour stays off.
- **Auto tour A toggle:** on/off updates `aria-pressed`, label and toast.
- **Surge:** Space increments audio.surge calls 0→1 and body `.is-surging`; canvas click increments 1→2, surge 1.0.
- **Camera:** drag changed userYaw 0→−0.616, userPitch 0→+0.126; wheel changed zoom 1→0.7692; `R` resets yaw/pitch/zoom to 0/0/1 + toast; drag then double-click resets yaw −0.44→0.
- **Mute/unmute:** `M` mutes: engine muted, aria-pressed false, label “Enable sound (M)”, levels 0, status “ENGINE ACTIVE // SILENT”; unmute restores level 0.0632/bass 0.443. Sound button click mute/unmute also passes.
- **Manifesto:** opens with `is-open`, aria-hidden false, `inert=false`, HUD `inert=true`, focus on `aboutClose`; contains “vocalise”, “not a speech engine”, “no TTS”, stats 14 / 9,320 / 150 / 0. Tab cycle stays inside `aboutClose ↔ aboutAutoBtn` for 5 presses; AUTO TOUR button toggles on/off and syncs top button; Esc closes, restores HUD inert=false, About inert=true, focus → `aboutBtn`; close button and backdrop click also close.
- **Hide/show UI:** H hides after transition (#ui visibility hidden, reveal pill visible), H shows again; reveal click restores; Esc while hidden restores. Keyboard-only path verified separately (below).
- **Full run console:** 0 errors, 0 page errors, 0 failed requests; no CSP needed.

### 5.2 Clock / captions / auto-tour / reduced motion — `clock_autotour.py`, `audioclock_probe.py`

Files: `evidence/clock_live_default.json`, `clock_live_low.json`, `autotour_live.json`, `reduced_live.json`, `tour0_live.json`, `audioclock_probe.json`, `reveal_local.json`.

- **Live default link (no query, 1440×900):** quality **`soft`** auto-selected on SwiftShader (`softwareGL=true`), renderScale 0.56 → **0.42**, scene 605×378, body `is-soft`; boot 6.26 s; intro FPS 0.75; post-enter 1.5 (headless cadence varies 0.5–1.5). 0 errors, requests unchanged.
- **Act clock vs wall (no forcing):**
  - Default soft: `actTime − wallSinceEnter` ranged **−2.64 … −0.03 s**; at frame stalls actTime freezes (e.g. wall 3.99 s / actTime 2.033) and catches up on the next frame; final actTime 17.316 at ~18.3 s after entry.
  - Live low: ranged **−3.45 … +0.03 s** (stall from wall 3.12→6.45 s stuck at actTime 3.0, then jumps to 7.8).
  - Captions: Orbit “Every orbit bends the shape of time.” visible at actTime 3.0–4.5 on wall; hides by actTime 10.45; text/label correct.
- **Act clock vs actual AudioContext session (defect D4):**
  - Default: `actTime − (ctx.currentTime − session.startedAt)` ranged **−0.09 … +2.65 s**; e.g. wall 10.65 s, actTime 10.166 s, ctx elapsed 7.995 s → act clock **+2.17 s ahead**.
  - Low: ranged **−1.06 … +2.43 s**; e.g. wall 10.45 s, actTime 10.45 s, ctx elapsed 8.03 s → **+2.42 s ahead**.
  - **Cause verified independently:** a bare AudioContext in this headless Chrome stays at `currentTime≈0.01–0.12` for the first **~2.0 s** of wall time (audio sink startup) and only then advances 1:1 (`audioclock_probe.json`: wall 0.51→ctx 0.01, wall 2.01→ctx 0.12, wall 6.02→ctx 4.12). The app starts `actTime` on click/wall but schedules the vocalise on ctx time (`start+2.4`), so on this host the caption window (wall clock) leads the audible vocalise by up to ~2.4 s and hides before/after it depending on frame stall. On normal audio hardware the offset should be small; the README's “wall/audio time … synced to the Oracle” claim is not validated for this environment.
- **Real auto-tour advance (no forcing):** Enter at Act I (22 s); advanced to Act II **Awakening** at wall **23.37 s** after click, `actTime=0.4` (frame overshoot ~1.37 s); Awakening caption “We gave it a heart of fire.” visible with actTime 3.217. PASS.
- **Manifesto pause:** while About open for 2 s, frames advanced 35→37 but actTime stayed 7.133 (clock paused) while audio continues (minor desync source).
- **`?tour=0`:** Skip enters Orbit with autoTour false, AUTO OFF. PASS.
- **Reduced motion (`reduced_motion=reduce`):** autoTour false/AUTO OFF; `.btn-primary::before` display none; intro animations and UI transitions 0.01 s; after Enter autoTour remains false. **Residual defect:** `cam.targetY` still oscillates from unguarded `0.042*sin(t*0.09+0.4)` in `updateCamera` — measured range **0.0207** over 7 s (0.1799→0.2006). Camera transitions from attract to act also take many seconds at software FPS (interpolation uses clamped `dt`), though auto/drift terms are off.
- **UI transition timing at software FPS (`reveal_local.py`, 1280×720 low, 0.33–0.66 fps):** HUD fade-in after Enter reached visible at ~3.1 s; after `H`, #ui remained visible through 4.02 s and hid at 4.31 s; the reveal pill (already `visibility:visible; pointer-events:auto`) stayed at **opacity 0 until 7.62 s** after `H`; clicking reveal restored HUD at **3.59 s**. Pure headless environment cost, but contradicts “responsive” and “only a few FPS” (measured 0.33–0.66 fps there).

### 5.3 Mobile portrait 390×844 (LIVE) — `mobile_probe.py` → `evidence/mobile_portrait.json`

Context: `is_mobile=true`, `has_touch=true`, DPR 1 (so software rendering stays feasible; CSS layout identical), Chrome mobile UA, low/adaptive=0. **24 checks: 23 PASS, 1 FAIL.**

PASS:
- Intro fits 390×844, `scrollW/H = 390/844`; Enter 350×65.5, Skip 350×44; foot visible (bottom 827) and inside; both touch targets ≥44; 0 overflow.
- Tap Enter starts Act I, audio running/non-silent; HUD visible after paint; entered scroll 390×844; brand 129×44, sound 89.8×44, Manifesto 77.7×44, chapters 46 px height (active 117.6 wide, others 51.1) — all ≥44; controls inside viewport.
- Tap timeline act (Orbit) sets act 2, **autoTour=false**, AUTO OFF, toast paused. Caption Orbit appears and fits (x16 y674.1 w358 h96.1, bottom 770.1, timeline top 784; no overlap).
- Tap canvas → audio.surge call 1, surge 1.0, `.is-surging`; Sound button tap mutes then unmutes (level 0.094).
- Manifesto opens settled: panel 0,0 390×844, close 97.1×44 at x272.9; no horizontal overflow; **headline exactly 2 lines** (36.27 px, tops 70/107: “Nothing here was” / “downloaded.”); close `position: static`, gap to title 8 px, no overlap; close & AUTO TOUR 135.8×44; panel scrollHeight 1581/client 844, footer bottom 806 reachable, close scrolls to y −719 (not sticky); AUTO TOUR button turns on and stays on after close; close tap works.
- H hide UI works; reveal tap restores; 0 console/page errors; 11 same-origin requests (duplicate favicon).
- Phone microtype in Intro/entered: no text <8.5 px (8.5 px labels exist: VOL. 01, spec labels, SOUND ON, MANIFESTO, caption label).

**FAIL — `ui.reveal_pill_touch_target_ge44`:** `#uiReveal` is **139.2 × 32 px, font-size 8 px**, visible only when UI hidden; it is the sole touch control to restore the interface. Below 44 px and below the 8.5 px phone floor. Also **Manifesto phone microtype:** 16 direct-text items at **8 px** (ESC, 11 key chips, 4 stat captions: HAND-WRITTEN GL PROGRAMS / LIVE POINTS OF LIGHT / INSTANCED OBSIDIAN SHARDS / EXTERNAL REQUESTS), plus 8.5 px “01/02/03” and 9 px CLOSE. (`mobile_portrait.json` `details.manifesto_text`.)

### 5.4 Mobile landscape 844×390 (LOCAL) — `evidence/mobile_landscape.json`

**24 checks: 21 PASS, 3 FAIL.**
- PASS: no overflow (scroll 844×390); intro fits (Enter 212.8×56.5, Skip 140.2×56.5); caption Rift fits (x272.4 y265.5 w299.2 h58.5, bottom 324 vs timeline top 350); manual tap pauses tour; tap surge works; mute works; Manifesto fits right edge, headline 2 lines (40 px, gap 12 px, close static), scroll reaches footer, AUTO TOUR works, Esc/hide/reveal etc. no console errors. Intro intentionally hides foot/desc/note/credit/sigil at this size.
- **FAIL — landscape touch targets:** entered controls: brand **144×25**, sound **100.4×34**, Manifesto **85.5×34**, all five timeline chapters **146.6×29**; Manifesto close **99.2×38**, AUTO TOUR **135.8×36**; reveal pill **139.2×32**. README says “Touch targets on phones are 44px” and “layout adapts for … landscape phone”; not true in landscape. (Even in intro, the visible CTAs are ≥56 px; the failure starts after entry.)

### 5.5 Resize / orientation — `resize_probe.py` → `evidence/resize_probe.json`

Dynamic viewport 1280×720 → 390×844 → 844×390 → 1280×720: canvas/scene resized each time (e.g. scene 794×446 → 242×523 → 523×242 → 794×446), scroll width/height always equal to viewport, 0 page errors. Portrait camera reframing (adds portrait pitch/targetY/distance) is present in code; at 0.3 fps it takes many frames to converge after a live resize (visual framing in fresh portrait context is correct). No resize defect.

---

## 6. C — Audio / vocalise honesty & quality

**Evidence:** `audio_render.py` → `audio_renders.json`, `audio/offline_*.wav`, `audio/spec/*.png`, `audio/transcribe_act2_dry.txt`; `verify/audio/report.json` inspected read-only.

- **Implementation:** `js/audio.js` (2,960 lines) is pure Web Audio: 96 BPM, 16th-note lookahead scheduler (25 ms/140 ms), 5 acts in D with distinct chord worlds/arrangements, oscillators/noise buffers/biquads/waveshapers, procedural stereo convolution IR, tempo ping-pong delay, compressor/limiter, per-act ducking, generated noise buffers. No samples, TTS, speechSynthesis, decodeAudioData, or external audio.
- **Fresh independent offline renders** (current local `js/audio.js` via `verify/audio-offline.html`, 48 kHz stereo): 5 acts × 14.0 s, 5 wet voice stems (6.10, 5.45, 5.95, 6.50, 6.85 s), Act III dry 5.75 s, Act III no-voice 14.0 s. No page/console errors.
- **Reproducibility vs repo artifacts:** byte-for-byte SHA differs (headless OfflineAudioContext run-to-run micro/non-determinism), but differences are tiny: correlation **0.9993–1.0000**, RMS within **0.01 dB** (e.g. Act III full diff RMS −50.2 dBFS, Eternity −107.2 dBFS). Not stale.
- **Fresh ffmpeg EBU R128 (acts in-mix):**

| Act | Fresh I (LUFS) | Fresh peak (dBFS) | README |
|---|---:|---:|---|
| Genesis | −14.4 | −2.3 | −14.4 / −2.3 |
| Awakening | −15.0 | −2.8 | −15.0 / −2.8 |
| Orbit | −13.9 | −2.2 | −13.9 / −2.2 |
| Rift | −13.3 | −1.9 | −13.3 / −1.9 |
| Eternity | −14.1 | −2.5 | −14.1 / −2.5 |

  Fresh Act III no-voice: −15.2 LUFS / −2.7 dBFS. Python wave analysis: stereo 48 kHz, 14.0 s, zero clipped samples, voice stems peaks −2.45…−3.04 dBFS. Own pitch estimate on fresh voice stems: median F0 **90.6–94.5 Hz** (repo report 89.7–93.3 Hz over its longer windows; consistent). Fresh spectrograms show clear rhythmic low-end in Act III and moving formant bands + fricative noise in the voice stems.
- **Blind transcription of fresh dry voice stem** (`/home/ubuntu/workspace/sohail-hub/bin/transcribe review/technical-round2/audio/blind_act2_dry.wav -o ... --context "Blind transcription ... Do not assume any expected words ... If no words are clearly intelligible, say 'UNINTELLIGIBLE / SYNTHETIC VOCALISE' ..."`, Gemini 4 Hydrogen via Antigravity):
  > **UNINTELLIGIBLE / SYNTHETIC VOCALISE**
  > Silence from 0:00 to ~0:00.7, followed by a dry, buzzy, robotic formant-synthesized vocalise from ~0:00.7 to ~0:04.1 featuring stepped pitches and muffled vowel-like formant transitions with no clearly intelligible words, followed by silence until the end.

  (The repo's historical `verify/audio/voice_act2_orbit_dry.transcript.md` says “Their orbits bend the shape of time.” — a different model run; not used here. Our fresh blind pass supports the corrected honesty framing and also confirms limited intelligibility.)
- **Honesty judgement:** The Oracle is now labelled as a stylised synthetic formant **vocalise**, with exact words carried in synced captions; Manifesto says “not a speech engine” and “No recorded samples, no speech engine, no TTS”; README:75 explicitly retracts earlier overclaim and makes no “word for word” claim; intro note “ORACLE VOICE SYNTHESISED LIVE” is defensible (synthetic voice). Residual nits: README:74 still says “all sound and speech is computed in audio.js”; `audio.js` comments still say “formant speech synthesizer” / “speech scheduler” (header comment clarifies not a speech engine). No user-facing claim of intelligible speech found.
- **Scoring:** Under the corrected framing, the vocal synthesis requirement is met (real, from-scratch, honest), but the vocalise is objectively “buzzy/robotic”, muffled and unintelligible; 9.0 reflects real engineering + honesty minus quality/consistency nits.

---

## 7. D — Robustness, accessibility, security, performance

**Evidence:** `a11y_env.json/.log`, `aria_focus_followup.json/.log`, `art_capture.json`, `mobile_*.json`, `clock_*.json`, `resize_probe.json`, `static_audit.json`.

### 7.1 Accessibility & semantics
- `html lang=en`, title, `<main id="ui">` (1), header, nav, aside, footer, section; canvas `role="img"` with descriptive label.
- Dialogs have accessible names and `aria-modal=true`: Playwright role queries found `dialog "ÆTHERION"` (1) and `dialog "Nothing here was downloaded."` (1); `aria-labelledby` resolves through the wordmark H1's `aria-label="ÆTHERION"`.
- All buttons/links have accessible names (none missing); live regions: hero `aria-live=polite`, caption `role=status aria-live=polite`, boot/toast role=status.
- Focus-visible: keyboard Tab on title CTAs and HUD controls gives `:focus-visible=true`, `outline: solid 1px rgb(155,220,255)` (current act accent), 4 px offset; HUD tab order brand → sound → auto → about → fullscreen → chapters.
- Hidden UI: when `body.ui-hidden` settled, Tab reaches only `#uiReveal`; pressing Enter on it restores UI. No hidden/inert focus stops found in visible tab cycle.
- Manifesto: focus enters close, cycles close ↔ auto-tour, stays inside, Esc restores focus to Manifesto button; background `#ui.inert=true`; title dialog HUD inert from boot.
- Reduced motion: mostly implemented (see D6 residual drift).
- **A11y gaps:** 8 px phone microtype; reveal pill 32 px; landscape targets <44 px; tiny 9 px caption label/8.5–9 px HUD labels.

### 7.2 Robustness
- **No WebGL2:** browser launched with WebGL disabled → `body is-fallback is-ready`, `#fallback` display flex/visible, heading “THE ENGINE NEEDS WEBGL2”, detail “WebGL2 is not available on this device.”, intro/boot display none, app object exists, 0 page/console errors; screenshot `shots/fallback-no-webgl.png`.
- **No JavaScript:** `.noscript` visible full viewport (z-index 300 over boot), message “ÆTHERION is a live instrument built from JavaScript. Please enable JavaScript to enter the engine.” Screenshot `shots/noscript.png`.
- **Shader/WebGL errors:** `Program` compile/link throws labeled error; app constructor catches GL init error and calls `showFallback`; contextlost handler + reload on restore (static code review).
- **Strict CSP compatibility:** see D3 — full pass.
- **Resize/orientation:** PASS (5.5).

### 7.3 Security & hosting details
- **TLS:** Let's Encrypt cert CN `aetherion.sohail-remote.top`, SAN DNS same, valid 2026-12-16 20:42:37 → 2027-03-16 20:42:36 GMT, verify result 0; HTTP/2 + alt-svc h3; HTTP→HTTPS 308.
- **Headers on HTTPS root:** `strict-transport-security: max-age=31536000`, `x-content-type-options: nosniff`, `referrer-policy: strict-origin-when-cross-origin`, `permissions-policy: camera=(), microphone=(), geolocation=()`, `cache-control: public, max-age=300`, `vary: Accept-Encoding`, `content-type: text/html; charset=utf-8`; **no `Server`**; no `Content-Security-Policy`, `X-Frame-Options`, `Cross-Origin-Opener-Policy`.
- **Compression:** gzip on text (HTML 17,221→5,549 B; CSS 56,139→12,050 B; main.js 63,615→17,919 B; audio.js 124,598→34,212 B; favicon 855→384 B); JPEG uncompressed (expected). Caddy block uses `encode zstd gzip`.
- **Caddy config:** `aetherion.sohail-remote.top { root * /var/www/aetherion; file_server; encode zstd gzip; header { Strict-Transport-Security ... X-Content-Type-Options ... Referrer-Policy ... Permissions-Policy ... Cache-Control ... -Server } }` (deployment method is a static copy served by Caddy; not documented in README).
- **Info leaks:** `/README.md`, `/docs/cover.jpg`, `/.git/config` → 404. `OPTIONS /` → 405 with `server: Caddy` (auto-handled, outside header block); HTTP 308 redirect also shows `Server: Caddy`. Minor inconsistency with “Server stripped” (true for HTTPS site responses).
- **CSP defect D3:** live has no CSP and no frame-ancestors/X-Frame-Options. README discloses absence but claims an earlier `script-src 'self'` blocked Playwright's evaluator. Our strict-CSP route-injection probe passed completely (ready true, Skip → act 2, ctx running, AudioContext non-silent, Space surge, Manifesto open, zero CSP violations, zero console/page errors — `a11y_env.json` → `csp`). The app has no inline scripts/styles needing `unsafe-inline/eval`, so a strict CSP is compatible; at minimum `frame-ancestors 'none'` + `script-src 'self'` could be added. Risk is limited (static zero-input site), but header hardening is incomplete and the justification is inaccurate.

### 7.4 Performance
- GPU-less SwiftShader host: sd default live `soft` FPS intro 0.75, after enter 1.5; low live 0.5–1.0; local low 1280×720 intro 0.67, Act I 0.33, Act II 0.66; high 1440×900 after enter 0.8 (variable, short samples). README says default ~1 fps in places and “only a few FPS”/“responsive” elsewhere.
- Rendering cost is the bottleneck: main-thread frames block UI transitions 3–8 s and input feedback; JS logic still executes promptly when the thread is free (all clicks/keys registered once processed).
- Low-tier assets/gzip sizes modest (JS ~275 KB raw / ~85–90 KB gzip total; CSS 56 KB / 12 KB gzip; HTML 17 KB / 5.5 KB gzip); HDR targets at 1440×900 soft floor 0.42; no memory-leak test run; adaptive governor works (0.56→0.42 over ~10 s on default live).

---

## 8. E — Docs, claims, evidence freshness

- **Reports:** functional 70/70 (elapsed 393.9 s, 0 errors, 0 external), audio 33/33 (elapsed 248 s, 0 errors), live 29/29 (elapsed 42 s, 11 files match). All True; timestamps after latest production mtimes at commit time. Scripts are real (not stubs), but several checks mutate `actTime` (lines 133–153, 334–360) and the audio-clock check allows 2.2 s jitter; hence they pass while missing the caption-vs-AudioContext offset and the microtype/touch landscape gaps.
- **Docs screenshots:** regenerated 08:11–08:18 after final CSS/JS edits; 11 curated screenshots (1440×900 desktop, 780×1688 mobile) plus cover/og-cover both 1200×630; fresh quality looks consistent with our independent `art-high-*` captures. README claim that docs stills are high quality seems credible (sharp, full-res).
- **README inaccuracies (D5):**
  1. “readability floor … no information text below 8.5px phone / 9.5px desktop” (line 174) — false (8 px phone Manifesto; 8–9 px desktop).
  2. “Five oracle stems (4.3–5.1 s each including pauses)” (line 146) — wrong: targets 3.65–5.05 s, rendered stems 5.45–6.85 s.
  3. Audio table: Genesis onsets/s 4.9 vs report/summary 5.0; Orbit bass split 41.6 vs 41.69/41.7 (minor).
  4. CSP rationale (line 156) not supported; strict CSP works.
  5. “page stays functional, synced and responsive” at ~1 fps / “only a few FPS” (lines 160/191) overstates measured 0.33–1.0 fps and 3–8 s UI feedback; “captions stay synced to the Oracle” not true to actual AudioContext timing in this environment.
  6. Oracle honesty mostly fixed, but residual “speech” wording in README:74 and `audio.js` comments (lines 6, 1530).
- **README positives:** transparent Round-1 history; no hidden “word for word” claim; counts 14/150/6800 etc. true; no-CSP explicitly disclosed; software-tier behavior and GPU-less limitation documented; controls/URL options accurate; live hashes verified.
- **README omits deployment steps** (static copy to `/var/www/aetherion` + Caddy block; observed in `/etc/caddy/Caddyfile`, not documented).
- **Repo/PR:** HEAD `5070a85` matches origin, ahead/behind 0/0; PR #1 open/mergeable, headRefOid matches. `.gitignore` modified and untracked review dirs present mid-audit (external; initial status had untracked visual logs + `verify/__pycache__/`). No production path was modified by this audit.

---

## 9. Prioritized defects

### P1 — blockers for 10/10
1. **Microtype legibility/claim false (D1).** Phone Manifesto: 16 text items at 8 px (ESC, 11 key chips, 4 stat captions); desktop: 8 px keycaps, 8.5 px panel code/credit, 9 px telemetry labels, etc. Contradicts README line 174 and the earlier visual/technical requirement to raise the legibility floor. Evidence: `evidence/mobile_portrait.json`, `evidence/a11y_env.json`; CSS @ `5070a85`: `.ui-reveal` 8 px (819), `.about-close kbd` 8 px (1204), `.key-list kbd` 8 px (1291), `.about-auto-btn` min-height 36/9.5 px (1313–1324), `.about-stats span` 8 px (1358).
2. **Phone touch targets below 44 px (D2).** Portrait reveal pill **139×32 px**, 8 px label; landscape entered controls **brand 25 px high, sound 34, Manifesto 34, all chapters 29**; landscape Manifesto close 38, AUTO TOUR 36. Contradicts README “Touch targets on phones are 44px”/“44px phone controls”. Evidence: `evidence/mobile_portrait.json`, `evidence/mobile_landscape.json`, `shots/portrait-live-06-ui-hidden.png`, `shots/landscape-local-06-ui-hidden.png`.
3. **No CSP or clickjacking protection; inaccurate CSP rationale (D3).** Live HTTPS headers lack `Content-Security-Policy` and `frame-ancestors`/`X-Frame-Options`. Strict `script-src 'self'` CSP probe passes with zero violations, so the README's claim that CSP breaks Playwright is not a valid reason to omit it. Evidence: `evidence/static_audit.json`, `evidence/live-headers.txt`, `evidence/a11y_env.json` (`csp`).

### P2 — notable gaps
4. **Caption-vs-audio timing + software responsiveness (D4).** On this GPU-less/headless host, AudioContext starts its clock ~2.0 s after click (`audioclock_probe.json`), while act clock/captions start at click on wall time → act clock leads audio session by up to **+2.65 s** default / **+2.43 s** low; frame stalls make actTime lag wall up to 3.45 s; UI fades/reveal take 3.1–7.6 s at 0.3–1.0 fps. Fix option: tie act/caption clock to AudioContext session start when audio is running, or delay captions by measured audio-clock offset; update README to state measured FPS and that captions are wall-clock-driven. Evidence: `clock_live_default.json`, `clock_live_low.json`, `audioclock_probe.json`, `reveal_local.json`.
5. **README factual errors (D5).** Oracle stem durations claim; onsets/bass table typos; “few FPS/ responsive / synced to Oracle” overstatement; “code comments corrected” while speech wording remains. Evidence: README lines 74, 98, 137–147, 156, 160, 174, 191 vs `static_audit.json`, `audio_renders.json`, `clock_*`.

### P3 — minor
6. **Reduced-motion residual drift (D6):** `targetY` sine not gated by `motion`; measured 0.0207 range over 7 s. Gate `0.042*Math.sin(...)` with `motion` (js/main.js:1227 @ 5070a85).
7. **Misc (D7):** Manifesto pauses act clock but audio continues; `Server: Caddy` on HTTP 308/OPTIONS; README omits deploy method; Oracle captions vs actual vocalise intelligibility is intentionally captioned-only (documented, fine). Also README:75 says “code comments have been corrected” while `audio.js` still calls it “speech synthesizer” (clarifying header comment exists).

---

## 10. What would earn 10/10

1. Raise all phone microtype to ≥8.5 px (Manifesto key chips, stat captions, ESC, reveal pill) and desktop labels to ≥9.5 px or revise the claim honestly; visually recheck.
2. Make all touch controls ≥44×44 px at every phone breakpoint, including `#uiReveal`, landscape topbar/timeline/chapters, Manifesto close, and AUTO TOUR; add landscape media rules for min-height 44.
3. Add a strict CSP (`default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'`) and/or `X-Frame-Options: DENY` via the Caddy `header` block; remove/adjust the inaccurate rationale in README; keep using `bypass_csp`/CDP if a test ever needs it.
4. Align act/caption time with the actual AudioContext session (or document wall-only semantics and verified offset); add a non-forced real-time test asserting caption visibility against audio voice/session time on SwiftShader; report honest measured FPS and UI transition latency.
5. Fix README numbers/claims (Oracle stem durations, onset/band table, FPS/responsiveness wording, speech wording) and add a tiny docs-consistency check script (counts/duration/floor assertions).
6. Gate the residual reduced-motion `targetY` sine; optionally pause audio when Manifesto opens (or keep clock running) for consistency.
7. Commit/deploy the final state (the current worktree WIP is undeployed) and re-run this independent review on the new SHA + live hash.

---

## 11. Evidence index

All paths relative to `review/technical-round2/`.

**Scripts (independent, under `scripts/`):** `smoke.py`, `static_audit.py`, `desktop_live.py`, `clock_autotour.py`, `mobile_probe.py`, `a11y_env_probe.py`, `aria_focus_followup.py`, `skip_space_probe.py`, `resize_probe.py`, `audio_render.py`, `art_capture.py`, `reveal_local.py`, `reveal_probe.py`, `audioclock_probe.py`.

**Raw JSON/log evidence (`evidence/`):**
- `static_audit.json` / `.log` — purity scan, counts, imports, git, reports, claims, live hashes/headers, gzip.
- `live-headers.txt`, `live-index.html` — raw curl headers/body.
- `desktop_live.json` / `.log` — 45 desktop live checks + requests/console.
- `skip_space_probe.json` / `.log` — Enter/Space on Skip/Enter CTAs (4/4).
- `clock_live_default.json`, `clock_live_low.json`, `autotour_live.json`, `reduced_live.json`, `tour0_live.json` — real-time clock/caption/auto-tour/reduced/tour=0.
- `audioclock_probe.json` — bare headless AudioContext clock startup offset.
- `reveal_local.json` / `.log`, `reveal_probe.log` — transition/reveal timing at 0.67→0.33 fps.
- `mobile_portrait.json`, `mobile_landscape.json`, `mobile_probe.log` — 390×844 live + 844×390 local checks, text metrics, geometry.
- `a11y_env.json` / `.log`, `aria_focus_followup.json` / `.log` — semantics, roles, focus, microtype, CSP, fallback, no-JS.
- `resize_probe.json` / `.log` — dynamic viewport changes.
- `audio_renders.json`, `audio_render.log`, `transcribe_act2_dry.log` — fresh offline renders, freshness/correlation, blind transcript path.
- `art_capture.json` / `.log` — fresh 1440×900 `quality=high&adaptive=0&dbg=snap` captures for all acts.
- `clock_autotour.log`, `smoke.json/.log`.

**Screenshots (`shots/`):**
- Live desktop: `live-low-intro.png`, `live-low-orbit-caption.png`, `live-low-manifesto.png`, `live-low-ui-hidden.png`, `live-default-intro.png`, `live-default-entered.png`, `autotour-awakening-caption.png`, `reduced-intro.png`.
- Live mobile portrait: `portrait-live-01-intro.png` … `-06-ui-hidden.png`.
- Local landscape: `landscape-local-01-intro.png` … `-06-ui-hidden.png`.
- Fresh high-res art: `art-high-intro.png`, `art-high-01-genesis.png`, `art-high-02-awakening.png`, `art-high-03-orbit.png`, `art-high-04-rift.png`, `art-high-05-eternity.png`.
- Fallback/CSP: `fallback-no-webgl.png`, `noscript.png`, `csp-local-orbit.png`.

**Audio (`audio/`):** `offline_act{0..4}_*.wav`, `offline_voice_act{0..4}_*.wav`, `offline_voice_act2_orbit_dry.wav`, `offline_act2_orbit_novoice.wav`, `blind_act2_dry.wav`, `transcribe_act2_dry.txt`, `spec/act2_orbit_spec.png`, `spec/voice_act2_dry_spec.png`, `spec/voice_act0_spec.png`; raw fresh measurements in `evidence/audio_renders.json`.

**Machine-readable verdict:** `review/technical-round2/verdict.json`.

### Reproduce core checks

```bash
cd /home/ubuntu/.t3/scratch/2026-12-16-goal-3d-s-tier-5-b8da3eac
python3 review/technical-round2/scripts/static_audit.py
python3 review/technical-round2/scripts/desktop_live.py
python3 review/technical-round2/scripts/skip_space_probe.py
python3 review/technical-round2/scripts/clock_autotour.py
python3 review/technical-round2/scripts/mobile_probe.py
python3 review/technical-round2/scripts/a11y_env_probe.py
python3 review/technical-round2/scripts/aria_focus_followup.py
python3 review/technical-round2/scripts/resize_probe.py
python3 review/technical-round2/scripts/audio_render.py
python3 review/technical-round2/scripts/art_capture.py
python3 review/technical-round2/scripts/audioclock_probe.py
```

No production files were edited by this validator. Files written by this audit are confined to `review/technical-round2/`.
