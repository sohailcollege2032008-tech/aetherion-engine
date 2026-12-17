# ÆTHERION — Independent Technical Validation Report

**Artifact:** https://aetherion.sohail-remote.top/  
**Repo:** `/home/ubuntu/.t3/scratch/2026-12-16-goal-3d-s-tier-5-b8da3eac` · branch `feat/aetherion-engine` · PR https://github.com/sohailcollege2032008-tech/aetherion-engine/pull/1 (open)  
**Auditor:** independent senior QA / technical validator (did not build the project; no production files modified; all scripts/logs/screenshots/reports written under `review/technical/` only)  
**Audit window:** 2026-12-17 05:54–06:22 (+08:00) / 2026-12-16 21:54–22:22 UTC  
**Snapshot at verdict:** 2026-12-17 06:21:55 +08:00 (`review/technical/logs/final_snapshot.txt`)

## 1. Verdict

# NOT PASSED — Overall: 8 / 10

The 3D engine, zero-dependency implementation, hosting, procedural score, and the engineering ambition are genuinely strong. **10/10 is not justified at this snapshot**: the Oracle speech is not intelligible in independent listening checks despite being claimed "word for word", several basic keyboard/accessibility controls fail, mobile has unlegible text and sub-44px touch targets plus no way to stop auto-tour, the software-rendered live site runs at ~1 FPS with captions/clock desynced from audio, and the repo working tree is currently ahead of the live deployment and of its own verification reports.

### Category scores

| Category | Score | Summary |
|---|---:|---|
| Purity / zero dependencies / zero external runtime assets | **10/10** | Pure HTML/CSS/JS, seven hand-written ES modules, no packages/libraries/CDNs/fonts/images/audio files loaded, no fetch/XHR/WebSocket, no `speechSynthesis`. 10 initial same-origin requests. |
| Hosting, TLS, headers, deployed↔repo sync | **9/10** | Live HTTP/2 200, valid Let's Encrypt cert, TLS 1.3, HSTS, HTTP→HTTPS 308, zstd/gzip, cache headers, Caddy active+enabled, external fetcher works. Deductions: repo `css/style.css` was not deployed at snapshot; CSP was loosened with `'unsafe-eval'` for the test harness. |
| 3D engine & visual art direction | **9/10** | 14 GL programs, 5 genuinely distinct acts, rich procedural core/rings/shards/sea/particles/bloom; screenshots are striking on desktop, portrait and landscape. Not directly measurable on a hardware GPU here; slight visual/dynamic-text contrast issues remain. |
| Procedural music / Web Audio score | **9/10** | Real from-scratch synthesis (oscillators, seeded noise, biquads, waveshapers, procedural IR, delay, compressors); five acts measured distinct, mastered to −13.3…−15.0 LUFS, 0 clipped samples; live analyser non-silent. (Musicality cannot be judged without listening; this is a measurement-based score.) |
| Procedural speech — "The Oracle" | **6/10** | Real, non-trivial formant synthesiser in code and clearly present in the mix (speech-window diff +39 dB; mid-band +5.8 dB; envelope r ≈ 0.98). **But** two independent AI listening/transcription passes on dry stems report robotic buzz with no reliably intelligible English words. Claim "pronouncing five original lines, word for word" is unsupported/contradicted. |
| Functional correctness & responsiveness | **8/10** | All main UI flows pass when driven through the real UI (acts, captions via state jump, auto-tour, surge, camera, mute, manifesto, hide UI, resize, fallback, mobile/landscape). Natural caption timing breaks at low FPS; keyboard Skip CTA dead; mobile auto-tour lacks pause; touch cursor artifact. |
| UX / accessibility basics | **6/10** | All buttons/links have accessible names, focus-visible outline works, captions/dialogs have ARIA, touch drag/pinch/tap work. Failures: Skip CTA keyboard dead, dialogs do not trap focus, reduced-motion partial, mobile text 6.5–7.5 px, touch targets 32 px/23 px, mobile auto-tour no control, low contrast on live small text, no `<main>`. |
| Robustness, performance & security | **7/10** | Excellent WebGL2/shader-failure/context-loss fallbacks, resize/DPR caps, guards. However SwiftShader runs at ~0.6–1.6 FPS and adaptive floor 0.76 does not save it; `actTime` clamped to 0.1/frame desyncs from audio; CSP has unnecessary `'unsafe-eval'`; `?dbg=snap` debug hook remains. |
| Self-verification, claims & docs | **7/10** | Counts and audio table are accurate and reproducible; verification scripts are real and substantial. Gaps: stale functional report, README 28/28 vs 30/30 report, uncommitted/un-deployed final edits, hard-coded `boot_ready_fast`, synthetic idle-dim test, no ASR/intelligibility check despite dry stem "for ASR", word-for-word claim not verified. |

---

## 2. Prioritized defects and concrete fixes

### P1 — Must fix before a 10/10 re-review

1. **Oracle speech is not intelligible; "word for word" claim is not met.**
   - **Evidence:** `index.html:258` claims the formant synthesiser is "pronouncing five original lines, word for word". Two independent listening calls via the server's `transcribe` tool (Gemini 4 Hydrogen, no captions supplied) on dry stems:
     - `review/technical/logs/transcribe_voice_act2_dry.log` — *"unintelligible… robotic, buzzy… no clear English words… 6–7 muffled syllables… eh/beh — yoh-bi(t) — beh(n) — luh — shai/say — buh — tai/dah-ee"*.
     - `review/technical/logs/transcribe_dry_act4.log` (neutral prompt, our own regenerated `dry_act4.wav`) — *"not intelligible speech… robotic/vocoded/buzzy… first part unintelligible; second part vaguely 'to be'…"*.
   - **What is true:** the code is a genuine formant synth (`js/audio.js:1545–1759`), five lines are scheduled, pitch is deep and periodic (90.9–93.6 Hz median), stems are active 97–100% of the speech window, and the voice is clearly in the mix. The failure is **intelligibility**, not absence.
   - **Fix:** improve consonant formant transitions, stop closures/bursts, vowel targets/durations, add F4/F5 and spectral tilt, reduce buzz/noise masking; then validate with blind ASR/human listeners across all five lines. If it cannot be made intelligible, change the manifesto/README claim to "wordless synthetic oracle vocalise" (but that weakens the owner's "speech" requirement).
   - *(We did not claim to hear the audio ourselves; the listening evidence is from `transcribe`, and all numeric measurements are independent.)*

2. **Keyboard users cannot activate "Skip prologue".**
   - **Evidence:** in `js/main.js:719–727`, while in attract mode the global keydown handler calls `e.preventDefault()` for `Enter`/`Space` **before** `if (document.activeElement === this.dom.skipBtn) return;`, which cancels native button activation and does not call `enter(2)`. Playwright: focus `#skipBtn`, press `Enter` → still `is-intro`, `attract:true`; press `Space` → same (`review/technical/logs/independent_a11y.log`, `data/a11y_audit.json`). `#enterBtn` via Enter works.
   - **Fix:** do not `preventDefault()` when the focused element is a button (let native activation run), or explicitly call `enter(2)` when `skipBtn` is focused. Add a Tab→Skip→Enter/Space regression check.

3. **Modal focus is not contained (Intro and Manifesto).**
   - **Evidence:** both dialogs declare `role="dialog" aria-modal="true"` (`index.html`), but no focus trap/inert is implemented. In Playwright:
     - Intro tab sequence: `enterBtn → skipBtn → BODY → enterBtn` (`intro_tab_order_stays_within_dialog` FAIL).
     - Manifesto, opened from close button: `aboutClose → BODY → brandLink → soundBtn → autoBtn → aboutBtn` — all behind the modal while `aboutOpen=true` and `#ui` has `aria-hidden=null`, `inert=false` (`manifesto_modal_traps_keyboard_focus` FAIL). Background buttons can therefore be keyboard-activated while the modal is visibly open.
   - **Fix:** trap Tab/Shift+Tab within the top dialog; set `inert` (and `aria-hidden=true`) on `#ui`/intro sibling content while `#about` is open; handle initial focus and Escape return as already done. Test with keyboard only.

4. **Mobile/touch users cannot pause or disable the auto-tour.**
   - **Evidence:** on 390×844, `autoTour` defaults to `true` and `#autoBtn` computes `display:none` (CSS mobile rule `#autoBtn, #fullscreenBtn { display: none; }`). Visible interactive controls after entering: brand, Sound, Manifesto, five chapter buttons, reveal; no auto/tour button. The Manifesto key list only documents `A` (`Cinematic tour on / off`). Tapping Eternity manually and letting it reach its end auto-advances back to Genesis (`review/technical/logs/mobile_auto_check.log`, `data/mobile_auto_check.json`). Same on landscape phone (auto button hidden by max-height rule).
   - **Fix:** expose a touch auto-tour toggle (topbar compact icon or Manifesto button), and/or switch `autoTour` off when the user manually selects an act on touch; re-test on 390×844 and 844×390.

5. **Software-rendered (no-GPU) live experience runs at ~1 FPS and captions/clock desync from audio.**
   - **Evidence (this server, headless Chrome + SwiftShader, low quality):** `ready` 4.9–8.8 s; 1280×720 `?quality=low&adaptive=0` = 0.8–1.2 FPS; 1440×900 low = 0.8–1.6 FPS; default high adaptive 1440×900 = 0.15–1.98 FPS and takes ~22 s to walk scale 1.0→0.76 (still ~1 FPS). At 800×500 high adaptive reaches ~2.4–3.2 FPS (`data/adaptive_probe.json`).
   - **Clock bug:** `tick()` uses `dt = clamp(rawDt, 0.001, 0.1)` for `actTime` (and auto-tour/captions), while audio runs on real time. Measured live after Enter: at wall 9.45 s, `audioTime=9.7176 s` vs `actTime=0.6 s` (lag 9.12 s); voice window is 2.4–6.7 s, `captionVisible=false`. At ~1 FPS, 2.22 act-seconds needed to show the caption takes ~23 s wall, long after the voice ends.
   - **Fix:** drive the act clock, captions, and auto-tour from unclamped wall time (or `AudioContext.currentTime`), using clamped/smoothed dt only for camera/shader motion; lower adaptive floor or add a cheap tier (disable bloom passes / fewer pixels) when FPS <20 or when `UNMASKED_RENDERER_WEBGL` contains SwiftShader/llvmpipe; test natural (non-jumped) caption timing at low FPS.

6. **Mobile legibility and touch-target failures.**
   - **Evidence (390×844, dpr 2):** `.intro-note` = **6.8 px**, `.spec span` = **6.5 px**, `.spec b` = **8 px**, `.intro-top .eyebrow` = **7 px**, topbar control labels = **7.5 px**; `#soundBtn`/`#aboutBtn` are **78.7×32 px / 66.1×32 px**, brand link **131×23 px** — below 44 px touch target. Same values remain in the current uncommitted `css/style.css` mobile overrides (verified with `local_latest_css_probe.py`). Intro and HUD themselves fit with no overflow (`scrollWidth=390`; foot bottom 827; timeline 784–830; caption 678–770).
   - **Fix:** raise mobile small text to a legible floor (≥11–12 px for functional copy, decorative microcopy no lower than ~10 px), increase hit areas to ≥44×44 px (can keep visual pill small with padded pseudo-element/hit area). Re-check 390×844 and 844×390.

7. **Repo/live drift and stale self-verification at snapshot.**
   - **Evidence (`review/technical/logs/final_snapshot.txt`, 06:21:55 +08):**
     - `index.html`, `favicon.svg`, `og-cover.jpg`, all 7 JS files: repo = `/var/www/aetherion` = live (SHA-256 match).
     - `css/style.css`: repo `f89bc35f44da9080034adf3e2f34fa2feed1a86f96d8631911d6d19cd43106b8` (52,529 bytes, mtime 06:12) vs live and `/var/www/aetherion` `2c1c97cf36644cdcbb0b8998bc26b136015225a97d0df4493510d3e2c808c082` (52,160 bytes, mtime 05:50) — **DIFF**. The un-deployed diff is a 220-line contrast/typography pass.
     - All these edits plus README/docs/LICENSE/og-cover remain **uncommitted** on `feat/aetherion-engine`; HEAD is still 113ea80.
     - `verify/functional-report.json` generated 05:51:33 (52/52), before index 05:56, JS 05:57–05:58, CSS 06:12. `verify/live-report.json` is 30/30 at 06:07, but README still says **28/28** and says SHA-256 matches repo — not true for CSS at snapshot. `verify/audio/report.json` is 05:37/05:41 (valid for audio logic; audio.js changed comments only at 05:58).
   - **Fix:** finalize, deploy the exact working tree to `/var/www/aetherion`, commit/push, rerun functional/audio/live checks on that SHA, update README counts and links, and ensure no untracked/uncommitted edits remain.

### P2 — Should fix for an unqualified pass

8. **Reduced-motion support is only partial.**
   - **Evidence:** with `prefers-reduced-motion: reduce` emulated, `.intro-top/sigil/title/sub/desc/actions/note/foot` still run `riseIn`/`titleIn` (0.9–1.15 s), `.boot-bar i` runs `bootSlide`; the WebGL canvas continues rendering and camera drift continues (`frame_delta=9`, `time_delta=0.9`, `camYaw_delta=0.075` over 4 s). CSS only disables `.m-spin-*`, `.boot-sigil`, `.status-dot`, `.panel-code i`, `.eq i` and shortens `.hero.swap` animations (`css/style.css` end block; no `matchMedia('(prefers-reduced-motion)')` in JS).
   - **Fix:** gate camera drift, auto-tour, grain/flash and intro/boot animations on reduced motion in JS/CSS; provide a calm/static-by-default mode. Update claim wording accordingly.

9. **Contrast is below AA for several live labels, especially over the live canvas.**
   - **Evidence (live snapshot CSS):** `--faint: rgba(245,240,230,.40)` on `#03050a` = **3.40:1**; `.about-foot` `.42` on panel ≈ **3.66:1**; `.eyebrow-right` `.38` ≈ **3.15:1**; `.deck-top` `.46` ≈ **4.18:1**; all below 4.5:1 for normal text (many are 8–10.8 px). Screenshots show Act IV/V quote/tag over bright engine areas read worse than the nominal dark-background ratio. The uncommitted CSS patch raises root `--muted` to .80 and `--faint` to .62 (good, 11.4:1 / 6.99:1 on ink) but leaves `.about-foot` at .42 and mobile overrides unchanged; it is not deployed.
   - **Fix:** finish and deploy the contrast pass, add a scrim/text-shadow for quote/meta over bright scene areas or keep the left gradient stronger; compute/verify actual contrast on final screenshots and mobile.

10. **Touch input activates the desktop custom cursor.**
    - **Evidence:** after a touch drag or pinch, `cursor.active=true`, `#cursorDot`/`#cursorRing` both have `is-active` and computed `opacity:1` on a coarse-pointer mobile context; visible as a floating ring/dot in `screenshots/live-mobile-eternity-caption.png`. Cause: `onPointerMoveWindow` does not check `e.pointerType` / coarse pointer (`js/main.js:759–768`).
    - **Fix:** ignore touch pointer events for the custom cursor, or hide `.cursor-dot/.cursor-ring` under `(pointer: coarse)`.

11. **Production CSP includes `'unsafe-eval'` solely so Playwright `wait_for_function` can run.**
    - **Evidence:** current `/etc/caddy/Caddyfile:517` and live header: `script-src 'self' 'unsafe-eval'`; `verify/live-report.json` note records the same. The app itself has no `eval`, `new Function`, or dynamic code execution (static scan; zero inline scripts/handlers). Earlier strict `script-src 'self'` worked for the app; only Playwright's eval-based wait failed (`independent_multi` initial run).
    - **Fix:** remove `'unsafe-eval'`; use Playwright `bypass_csp=True`/locator waits in tests (our scripts do). Keep strict CSP, HSTS, `frame-ancestors 'none'`, `object-src 'none'`, etc.

12. **Minor semantics / cleanliness.**
    - No `<main>` landmark (`header`, `nav`, `footer`, `section`, `aside` exist; `main:0`). Wrap primary HUD content in `<main>` (or give the hero section `role="main"`).
    - `?dbg=snap` debug hook remains in production `js/main.js:68,1114,1153–1160`.
    - README references `docs/screenshots/` but it is empty at snapshot (only `docs/cover.jpg`); README says 28/28 live checks vs report 30/30.
    - `verify/functional-check.py:81` still hard-codes `boot_ready_fast = True`; idle-dim test manually adds `.ui-dim` instead of waiting 12 s. (The old `only_own_static_assets ... or True` tautology is fixed in the working tree, lines 226–230.)
    - `/etc/caddy/Caddyfile` has a formatting warning from pre-existing sections; not a blocker.

---

## 3. Audit evidence by area

### A. Repository, dependency and network audit

**File tree (production + verification, excluding `.git`):**

```
index.html                 317 lines / 16,752 B (live + repo)
css/style.css              live 1,779 lines / 52,160 B (sha 2c1c…); repo 1,787 lines / 52,529 B (sha f89b…)
favicon.svg                18 lines / 855 B
og-cover.jpg               163,618 B, 1200×630 JPEG (metadata-only share card; served live; NOT requested by the app)
js/acts.js                 137 lines / 6,331 B
js/audio.js                2,959 lines / 124,459 B
js/geometry.js             219 lines / 7,187 B
js/gl.js                   232 lines / 7,669 B
js/main.js                 1,489 lines / 59,119 B
js/math.js                 148 lines / 4,185 B
js/shaders.js              1,060 lines / 37,898 B
README.md                  201 lines / 16,921 B (new detailed README in working tree)
LICENSE (MIT), docs/cover.jpg, verify/{live-check.py,live-report.json,capture-docs.py} (new, untracked)
verify/{functional-check.py,audio-check.py,audio-offline.html,audio/,shots/}
```

- **No package manifest / lockfile / bundler / framework config** anywhere (`package.json`, locks, Vite/Webpack/tsconfig/Makefile/Dockerfile/requirements: none).
- **Static scan** (`review/technical/logs/static-scan-raw.txt` for pre-OG state; latest scan in section 3C/commands): no `fetch`, `XMLHttpRequest`, `WebSocket`, `EventSource`, `sendBeacon`, `Worker`, `speechSynthesis`, `SpeechSynthesisUtterance`, `SpeechRecognition`, `new Audio`, remote `import()`, `@import`, `url(http…)`, web fonts, image/model/audio file references, base64 payloads or data URIs in production HTML/CSS/JS. Only absolute URLs are same-origin OG/Twitter metadata. Only dynamic import is `import('./audio.js')`.
- **Imports:** `main.js → {math,gl,geometry,shaders,acts,audio}`, `geometry.js → math.js`; all relative `./`.
- **Forbidden libraries:** none (`three`, Babylon, Pixi, GSAP, jQuery, React, Vue, Tone, Howler, p5, A-Frame: no code/imports). Word "three" appears only in prose ("No Three.js", "three-tier bloom", "three parallel formant filters").
- **Audio source audit:** `createBufferSource()` occurs only at `js/audio.js:951` (`noiseSrc`), `:1586` (voice noise) and `:1897` (UI click noise), all using `graph.noiseBuf` generated by seeded `makeNoiseBuffer()` (`:658–667`); `createBuffer()` only for that 4 s noise and procedural reverb IR (`:669–710`). No `decodeAudioData`, `Audio()`, `.src=`, MediaRecorder, AudioWorklet.

**Live runtime network count (independent Playwright, initial load, 1280×720, live URL):**

| # | Path | Type | Status | Content-Type |
|---:|---|---|---:|---|
| 1 | `/?quality=low&adaptive=0` | document | 200 | `text/html; charset=utf-8` |
| 2 | `/css/style.css` | stylesheet | 200 | `text/css; charset=utf-8` |
| 3–9 | `/js/{main,math,gl,geometry,shaders,acts,audio}.js` | script (7) | 200 | `text/javascript; charset=utf-8` |
| 10 | `/favicon.svg` | other (svg) | 200 | `image/svg+xml` |

- **10 initial requests**, all same-origin, zero external requests, zero failed requests, zero non-ok responses; full session re-logged 11 requests because `favicon.svg` is requested once more later — still all same-origin and no external attempt. Route-level guard aborted any non-origin URL and recorded **zero attempts**.
- `og-cover.jpg` is **not** fetched by the page (verified in browser network log); it is only referenced in `og:image`/`twitter:image` metadata (same-origin URL) and served live as 200 `image/jpeg`, 1200×630.
- DOM refs are local (`css/style.css`, `js/main.js`, `favicon.svg`, `#` fragments, inline `<use href="#…">`).

**Outside-in reachability & live headers:**

```
http=200 remote=45.81.7.203 tls=0 size=15940/16752 time=0.068s
control https://example.com/ -> http=200; https://r.jina.ai/https://aetherion.sohail-remote.top/ -> http=200 (content includes "ÆTHERION — The Impossible Engine")
HTTP/2 200 · alt-svc h3=":443" · cache-control public, max-age=300 · content-encoding zstd
content-type text/html; charset=utf-8 · etag · last-modified Wed, 16 Dec 2026 21:56:32 GMT · vary Accept-Encoding
x-content-type-options nosniff · referrer-policy strict-origin-when-cross-origin
permissions-policy camera=(), microphone=(), geolocation=() · strict-transport-security max-age=31536000 · no Server header
content-security-policy: default-src 'self'; script-src 'self' 'unsafe-eval'; style-src 'self'; img-src 'self' data:; font-src 'self'; connect-src 'self'; media-src 'none'; object-src 'none'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'
```

- `Accept-Encoding: gzip` → `content-encoding: gzip`; `zstd` → `zstd`; `br` unsupported (ok). HTTP→HTTPS: 308 to `https://aetherion.sohail-remote.top/`. Unknown path → 404.
- TLS: subject `CN=aetherion.sohail-remote.top`, issuer Let's Encrypt `YE2`, SAN only `aetherion.sohail-remote.top`, valid 2026-12-16 20:42:37 → 2027-03-16 20:42:36 GMT, TLSv1.3 `TLS_AES_128_GCM_SHA256`, verify code 0. `www.` subdomain has no cert (not required).
- **CSP smoke under the live header** (`review/technical/scripts/csp_live_smoke.py`): boots, enters, audio running/non-silent, key `3` → Orbit, Manifesto opens, 0 console errors, all requests same-origin. (One harness assertion expected exactly 10 requests and saw 11 due to duplicated favicon; external=0.)
- **CSP issue:** `'unsafe-eval'` was added in `/etc/caddy/Caddyfile:517` (live-report headers captured 06:07). The app does not need it; our first `independent_multi.py` run hit CSP errors only from Playwright's own `wait_for_function` eval. Use `bypass_csp=True` in tests and `script-src 'self'` in production.

**Deployed hash matrix (final snapshot):** see `review/technical/logs/final_snapshot.txt`. All files match repo↔`/var/www/aetherion`↔live **except `css/style.css`** (repo `f89bc35f…` 52,529 B vs live/deployed `2c1c97cf…` 52,160 B). `index.html` matched at `d16cd125…`; JS: acts `e60cec6d…`, audio `2bd59c3f…`, geometry `065ca1ee…`, gl `26af200a…`, main `467f9ff1…`, math `3daa37bc…`, shaders `1e34f0f5…`; favicon `ab9bad4a…`; og-cover `e09070e7…`.
- Earlier (pre-OG, pre-CSP) full byte match was confirmed; current drift is only the 06:12 repo CSS edit plus the un-deployed/uncommitted state.

---

### B. Runtime / functional verification (independent Playwright)

Environment for all runs unless stated: `/usr/bin/google-chrome` 155.0.8059.39, headless, SwiftShader args (`--use-gl=angle --use-angle=swiftshader --enable-unsafe-swiftshader --ignore-gpu-blocklist --autoplay-policy=no-user-gesture-required --disable-dev-shm-usage`), live URL `?quality=low&adaptive=0`; `bypass_csp=True` where tests need Playwright eval/wait helpers. No GPU on server; SwiftShader renderer reported `"ANGLE (Google, Vulkan 1.3.0 (SwiftShader Device (Subzero) (0x0000C0DE)), SwiftShader driver)"`, WebGL `2.0 (OpenGL ES 3.0 Chromium)`, `EXT_color_buffer_float` + `half_float` present, `gl.getError()==0`. **60 fps on real hardware was not tested.**

#### B1. Desktop live flow — all genuine product checks passed

Script `review/technical/scripts/independent_live.py` → `data/live_audit.json`, log `logs/independent_live.log` (1280×720). Summary 65/69; the 4 FAILs were test-timing/naming artifacts, not app defects (H hide/reveal checks read styles before the 1 s transition under 1 FPS; accessible-name check used `innerText`, which is empty for `visibility:hidden` intro buttons). Re-verified with proper waits in `independent_a11y.py` (H hide/reveal transitions, names via `textContent`) and screenshots.

Verified with real interaction:
- **Boot/intro:** DOMContentLoaded 0.25–0.36 s; `is-ready` 4.9–8.8 s on SwiftShader; intro visible, CSS entrance completes; CTA/skip rects in viewport (`enter [55.75,452.5,313.3,518.9]`, `foot bottom 697.7`, `scroll 1280×720`); 14 GL programs linked; counts match; non-blank rendered intro (`std_lum=0.164`, `p99=0.886`); no AudioContext before gesture (`audio._ctx=null`).
- **Enter:** click `#enterBtn` → `is-entered`, act 0 Genesis, intro hidden (`visibility:hidden`, `aria-hidden=true`), audio started, `AudioContext.state=running`, sample rate 44.1 kHz; `getLevels()` over 10 samples: max level **0.338**, bass **0.715**, mid **0.507**, treble **0.377**, binsMax **190** (48 bins) — non-silent.
- **Five acts via real keys 1–5:** each reaches the correct act, title/kicker/quote/tag/index, active chapter + `aria-current=true`, doc title, accent var, audio `act`. All 5 Oracle captions render exact text + `TRANSMISSION 0N` when `actTime` is in the voice window (state jump; see clock caveat below), and hide after the window. Captured `screenshots/live-desktop-act0-genesis.png`, `live-desktop-act1..5-caption.png`.
- **Timeline & arrows:** click chapter Act IV → Rift; ArrowRight → Eternity; ArrowLeft → Rift, audio synced.
- **Auto-tour:** default ON (`aria-pressed=true`, `AUTO ON`); advancing at Rift's end → Eternity, audio act 4; button pauses (`AUTO OFF`, `aria-pressed=false`); paused does not advance beyond 27 s; `A` resumes and advances to Genesis. (`actTime` set near act end instead of waiting 24 s real.)
- **Surge:** canvas click at (820,430) → `surge=1`, one wave, `body.is-surging`, activeElement BODY; Space → second wave, `surge=1`; screenshot `live-desktop-surge.png` shows shockwave ring.
- **Camera:** drag 180 px → `userYaw 0→−0.792`, `userPitch 0→0.168`, actual camera yaw changed 0.895→0.491, pitch 0.199→0.311; wheel −360 → `userZoom=0.744`; `R` resets to 0/0/1 + toast `VIEW RECALIBRATED`; double-click resets too.
- **Audio mute/unmute:** button click → `audioMuted=true`, body `.is-muted`, `aria-pressed=false`, label `Enable sound (M)`, text `SOUND OFF`, status `ENGINE ACTIVE // SILENT`, `analyser` all zeros, context still `running`; click again → `level=0.109`, bass 0.508, binsMax 203, label `Mute sound (M)`, status `LIVE SYNTHESIS`. `M` key toggles both ways.
- **Manifesto:** opens via button and `I`; close button focused; panel fully on screen `[510,0,1280,720]` after transition; scrollHeight 970 vs client 720, scrolls to bottom (stats/controls/foot reachable); Escape returns focus to `#aboutBtn`; close button and backdrop close; counts `14 / 9,320 / 150 / 0`. Screenshot `live-desktop-manifesto.png` (top) — another screenshot `live-desktop-ui-hidden.png` clean stage with only reveal pill.
- **Hide/show UI:** `H` hides `#ui` (`visibility:hidden`, opacity 0, pointer-events none) after transition and shows `#uiReveal` (opacity 1, visible, keyboard-focusable); click reveal restores UI (opacity 1, reveal hidden); `H` restores too.
- **Resize:** 1280×720 → 1024×600 updates canvas to 1024×600, `scene` 845×475→676×396, render target matches `scene`.
- **Console/errors:** zero console errors, zero warnings, zero page errors, zero failed requests, no dialogs throughout; session requests all same-origin.
- **Not verified on hardware GPU:** frame rate/smoothness, actual audio output through speakers (only AnalyserNode + offline WAV), fullscreen behavior in a desktop browser (button exists, `aria-pressed`/label logic present; requestFullscreen fails in headless without user gesture).

#### B2. Natural (non-jumped) timing failure on live/SwiftShader

Independent measurement while on Act I after clicking Enter (`data/live_audit.json` → `clock_sync_natural`):

```
wall_since_enter_s = 8.55   actTime = 0.5   audioTime = 8.73   lag = 8.23 s   captionVisible = false
(waiting 9.45 s: actTime = 0.6, audioTime = 9.72, lag = 9.12 s, captionVisible = false)
```

Voice starts at 2.4 s and lasts 4.3 s in audio time, so at 8.55 s wall the voice has already ended while the caption has not yet appeared. Cause and fix are in P1 defect #5. Author's functional test only checks captions by assigning `actTime = 2.45` directly (`verify/functional-check.py:131–139`), so it does not catch this. On a 60 fps machine `rawDt≈0.0167 < 0.1`, so the clocks would track; we cannot measure that here.

#### B3. Mobile 390×844 and landscape 844×390 (live)

Script `independent_multi.py` → `data/multi_audit.json`, log `logs/independent_multi.log`; screenshots `live-mobile-intro.png`, `live-mobile-orbit.png`, `live-mobile-eternity-caption.png`, `live-mobile-manifesto.png`, `live-landscape-intro.png`, `live-landscape-act1.png`, `live-landscape-caption.png`. Raw 27/31; two real failures (mobile legibility & touch sizes), two harness artifacts (fallback heading case-sensitive `WEBGL2`; local audio transient `level=0.0018` with bass 0.398/bins 178; later runs show normal levels >0.03).

- **390×844:** no horizontal overflow (`scrollWidth=390`), all intro elements within viewport (`enter [20,457.1,370,521.1]` 64 px high; skip 44 px high; foot bottom 827); title 64.35 px; skip tap enters Orbit with audio running; desktop-only telemetry/marker/auto/fullscreen hidden; HUD fits; touch drag orbits (`uYaw 0→−0.396`, `uPitch 0→0.056`), two-finger pinch zooms (`uZoom=0.56`), tap canvas triggers surge (`surge=1`, wave), timeline tap switches to Eternity; caption `Made of nothing. Built to be remembered.` at 21 px in rect [16,678.2,374,770] above timeline (784–830); Manifesto full-width [0,0,390,844], scroll 1480/844, scrollWidth=clientWidth=390, stats `14/9,320/150/0`, close button tap closes. Console/page errors zero; requests same-origin only.
- **844×390:** no overflow; intro title/CTA/skip fit (`enter [37.4,219.7,250.2,274.7]`, `skip [259.2,219.7,399.4,274.7]`, title top 135/bottom 180); after Enter title 48 px at y181–227, deck 350.5–390, controls 34 px high, auto/fullscreen hidden, sound+manifesto visible; caption [253,269,591,324] 16 px above deck; console clean.
- **Real failures on mobile:** tiny text (6.5–8 px) and 32 px/23 px touch targets (P1 #6); auto-tour not controllable on touch (P1 #4); desktop cursor artifact after touch (P2 #10).

#### B4. Fallbacks, error handling, context loss, resize, local smoke

- **WebGL2 unavailable** (init script makes `getContext('webgl2'|'webgl')` return null): body `is-fallback is-ready`; `#fallback` visible (`display:flex`, `visibility:visible`, rect [0,0,1280,720]), heading `THE ENGINE NEEDS WEBGL2`, detail `WebGL2 is not available on this device.`; intro/boot/UI `display:none`; zero console errors/page errors. Screenshot `live-fallback-no-webgl2.png`. *(Test's FAIL was only case-sensitive `'WebGL2' in 'THE ENGINE NEEDS WEBGL2'`.)*
- **Shader compile failure** (forced `getShaderParameter(COMPILE_STATUS)=false`): caught by `initGL` try/catch → fallback shown with `[shader background.vs] simulated shader compile failure`; one expected console error `[ÆTHERION] GL init failed: Error: …`; boot hidden; no page error. Screenshot `live-fallback-shader-error.png`. `gl.js` compiles with explicit status checks and throws; good.
- **Context loss** (dispatch `webglcontextlost`, cancelable): `defaultPrevented=true`, `contextLost=true`, toast `GRAPHICS CONTEXT LOST — RESTORING`, frameCount delta 0 over 1.5 s (render loop paused), zero errors; `webglcontextrestored` triggers reload in code.
- **Local repo smoke:** `python3` static server on `127.0.0.1` → ready 2.88 s, Enter starts audio (`state=running`, bass 0.398, bins 178), key `3` → Orbit, caption `“Every orbit bends the shape of time.”` visible, requests all local, zero errors. `local-desktop-orbit.png`. Also tested latest un-deployed CSS locally (`local_latest_css_probe.py`): layout fits at 1280×720, 390×844, 844×390, no overflow; mobile small-font/touch-size overrides persist; `local-desktop-intro-latestcss.png`, `local-desktop-orbit-latestcss.png`, `local-mobile-intro-latestcss.png`, `local-mobile-orbit-latestcss.png`, `local-landscape-intro-latestcss.png`.

---

### C. Claims & data audit

| Claim | Source | Independent check | Status |
|---|---|---|---|
| 14 GL programs | manifesto stats | `Object.keys(app.prog).length=14`; all 14 `LINK_STATUS=true` (`background, core, ring, shard, tick, halo, shock, points, stars, streak, bright, down, blur, composite`); 14 GLSL programs in `shaders.js` | ✅ |
| 150 instanced obsidian shards | manifesto / README | `buildShardSeeds(150)` + `shardCount=150` + `drawArraysInstanced(...,150)` | ✅ |
| 6,800 disk particles | manifesto / README | `buildDiskSeeds(6800)` → `disk.count=6800` | ✅ |
| 620 dust motes, 1,900 stars | README | `dust.count=620`, `stars.count=1900` | ✅ |
| 300 light streaks | manifesto / README | `buildStreakSeeds(300)` → `streaks.count=300`; `drawArraysInstanced(…,6,300)` | ✅ |
| 9,320 live points of light | manifesto stats | `6800 + 620 + 1900 = 9320` (excludes streaks) | ✅ (definition consistent) |
| 5 acts | intro / README | `ACTS.length=5`; 5 chapter buttons; all 5 reachable & synced | ✅ |
| 5 Oracle lines / exact captions | README / manifesto | `VOICE_SPECS.length=5`, `VOICE_LINES.length=5`; all 5 captions exact in DOM; durations 4.30/3.65/4.15/4.70/5.05 s | ✅ (text), ❌ intelligibility (see below) |
| 0 external requests | manifesto stats | 10 initial + 1 duplicate favicon session request, all same-origin; 0 external/attempted; no remote URLs/DOM refs | ✅ |
| 0 external files / no images/fonts/samples | intro/manifesto | No runtime image/font/audio/model loads; system font stacks; 3 BufferSources use generated noise; `og-cover.jpg` is metadata-only, never requested | ✅ runtime (note share-card JPEG exists in repo/site, not loaded by app) |
| 30 cell × 3 column × 5 row dot-matrix runes | README | `shaders.js:398–414`: `cells=30.0`, `gx=cu*3.0`, `cy` range 0..4 (5 rows) | ✅ |
| HDR render targets fallback | README / gl.js | `EXT_color_buffer_float` + `half_float` present on SwiftShader; `hdr=true`; RGBA8 path exists if neither | ✅ (HDR path exercised; RGBA8 path not exercised) |
| 96 BPM, 16th scheduler, 5 movements | README / audio.js | `BPM=96`, `STEP=BEAT/4`, `LOOKAHEAD=.14`, `TIMER_MS=25`, 5 act configs in `audio.js`, preview table matches measured loudness/peaks | ✅ by code + WAVs |
| Audio table in README (LUFS/peaks) | README | Independent ffmpeg `ebur128` + numpy matches all five rows for LUFS/true peak; 0 clips | ✅ |
| "Offline renders deterministic" / WAV reproduction | README/audio-check comments | Our regenerated dry stem matches existing to 1 LSB (RMS diff −107 dBFS); no-voice effectively identical; **full 14 s act not bit-exact across renders** (RMS diff −47 dBFS, max 0.038–0.063; voice-in-mix pair is still valid: regen pre −112 dBFS vs speech −15.93 dBFS). SHA equality across runs should not be claimed. | ⚠️ minor wording |
| "Speech … pronouncing five original lines, word for word" | `index.html:258` | Code is a real formant synth + present in mix, **but** two independent `transcribe` listening passes report unintelligible buzz/no clear English words (details above). | ❌ claim not met/unsupported |
| "Oracle caption synced to the voice window" | README | True when `actTime` reaches window (state jump); on live SwiftShader at ~1 FPS, natural captions lag audio by >9 s and miss the voice entirely. | ⚠️ environment-dependent failure |
| 28/28 / 30/30 / 52/52 / 33/33 reports | README / verify | Reports exist and are internally consistent with scripts at their timestamps; README says 28/28 while `verify/live-report.json` is 30/30 (06:07); functional report 05:51 predates latest code edits. | ⚠️ stale/inconsistent |
| "All stills in docs/ rendered at full 1.0" | README | `docs/screenshots/` is empty at snapshot (only `docs/cover.jpg`). | ⚠️ minor |

#### Independent audio measurements (our scripts + ffmpeg/numpy)

**Act renders** (`verify/audio/*.wav`, 14.0 s, stereo 48 kHz, 16-bit PCM):

| Act | Integrated LUFS (ffmpeg) | True peak (ffmpeg) | Sample peak (numpy) | Clipped samples (≥0.9999 / =1.0) | RMS dBFS | Silence <−55 dBFS |
|---:|---:|---:|---:|---:|---:|---:|
| 0 Genesis | −14.4 | −2.3 | −2.27 | 0 / 0 | −17.46 | 0.0% |
| 1 Awakening | −15.0 | −2.8 | −2.87 | 0 / 0 | −17.55 | 0.0% |
| 2 Orbit | −13.9 | −2.2 | −2.40 | 0 / 0 | −16.81 | 0.0% |
| 3 Rift | −13.3 | −1.9 | −1.99 | 0 / 0 | −16.47 | 0.0% |
| 4 Eternity | −14.1 | −2.5 | −2.57 | 0 / 0 | −16.22 | 0.0% |

All pairwise band/centroid profiles differ (see `audio_audit.json` `act_pairs`), confirming five distinct movements; master peaks below −0.8 dBFS.

**Voice stems** (voice-only, line starts 0.35 s):

| Act | Window active fraction >−40 dB | Window RMS dBFS | Peak dBFS | Median F0 (autocorr) | p10–p90 F0 | Centroid Hz |
|---:|---:|---:|---:|---:|---:|---:|
| 0 | 0.993 | −17.20 | −2.46 | 93.2 Hz | 84.8–97.8 | 3450 |
| 1 | 0.968 | −17.39 | −2.91 | 92.9 Hz | 85.3–99.8 | 3297 |
| 2 | 1.000 | −17.14 | −2.46 | 93.6 Hz | 85.2–99.6 | 3237 |
| 3 | 1.000 | −17.03 | −2.53 | 90.9 Hz | 83.6–97.0 | 4205 |
| 4 | 0.977 | −18.04 | −3.04 | 92.1 Hz | 86.3–98.1 | 1761 |

Voice-in-mix (Act II full vs no-voice): existing pair pre-voice diff RMS **−55.2 dBFS** (0.2–2.0 s), during-speech diff RMS **−15.93 dBFS** (2.6–6.4 s, +39.3 dB); our regenerated pair pre **−112.02**, speech **−15.93** (+96.1 dB). 250–4500 Hz band during speech: full −18.16 dBFS vs no-voice −23.98 dBFS → **+5.82 dB**; diff-vs-dry voice 250–4500 Hz envelope correlation **0.982** at 0 ms alignment. This conclusively shows a synthesized voice is present and audible in the mix; it says nothing about intelligibility.

- `verify/audio/voices_overview.png` shows moving formant bands, harmonic stacks, gap/phrase structure and fricative noise, consistent with formant synthesis rather than a sample or TTS.
- Author's own offline harness draws 5 acts / 5 stems / dry stem / no-voice pair from `js/audio.js` using `OfflineAudioContext`; ours regenerated 3 of them via the same harness (`review/technical/data/regenerated_*.wav`). Our regenerated `voice_act2_orbit_dry.wav` has 1-LSB differences vs existing (RMS diff −107 dBFS); full Act II differs slightly (not bit-exact), expected for parallel Web Audio graph scheduling/rounding; metrics match.

---

### D. UX / accessibility basics

| Check | Result | Evidence |
|---|---|---|
| All 13 buttons + brand link have accessible names | ✅ | `a11y_audit.json` `accessible_names` (textContent/aria-label; intro buttons have visible text; chapters `Act N: Title`; `uiReveal`; `aboutClose`; brand `ÆTHERION — restart engine`) |
| All buttons `type="button"`, no forms/inputs; audio/auto/fullscreen `aria-pressed` managed | ✅ | `misc_probe.json`; live audit pressed/label changes |
| Canvas has `role="img"` + 169-char description | ✅ | `misc_probe.json` / `live_audit.json` |
| Dialogs have `role=dialog`, `aria-modal=true`, `aria-labelledby` resolving to existing ids | ✅ | `intro`→`introTitle`, `about`→`aboutTitle`; captions `role=status aria-live=polite`, hero `aria-live=polite` |
| Keyboard focus-visible outline | ✅ | computed `outline: 1px solid rgb(155,220,255)`, offset 4 px on keyboard-focused `.ctl` |
| Primary CTA Enter starts engine | ✅ | focus enterBtn + Enter → `is-entered`, act 0, audio true |
| **Skip CTA Enter/Space** | ❌ | dead at skipBtn; global handler preventDefault before skip check (`main.js:719–727`) |
| **Focus containment: intro** | ❌ | Tab order `enterBtn → skipBtn → BODY → enterBtn` (focus leaves dialog to browser chrome/body) |
| **Focus containment: manifesto** | ❌ | Tab exits to `brandLink → soundBtn → autoBtn → aboutBtn` behind `aria-modal=true`; `#ui` not inert/aria-hidden |
| Escape closes Manifesto & restores focus to trigger | ✅ | `activeElement=aboutBtn` after Escape |
| Keyboard `I` opens, `close` button and backdrop close | ✅ | live audit |
| **Reduced motion** | ❌ partial | intro/boot CSS animations still running; canvas frames/time/camYaw advance under `reduce`; no JS handling |
| **Mobile legibility** | ❌ | 6.8 px intro note, 6.5/8 px spec labels, 7 px eyebrow, 7.5 px controls; title/caption/quote are fine (64 px/21 px/14 px) |
| **Touch targets** | ❌ | Sound 78.7×32, Manifesto 66.1×32, brand 131×23; chapter buttons 46 high (pass), CTA 64/44 high (pass), Manifesto close ~92×34.5 |
| **Mobile auto-tour control** | ❌ | autoTour true, auto button `display:none`, no touch control in Manifesto; manual act tap still auto-advances |
| **Touch custom cursor** | ❌ | cursor dot/ring active opacity 1 after touch drag/pinch; visible artifact in mobile Eternity screenshot |
| **Contrast (live CSS)** | ❌ below AA for small labels | computed 3.15–4.18:1 on ink for `--faint`/eyebrow/deck-top; about-foot 3.66:1 on panel; screenshots show reduced legibility over bright engine areas in Act IV/V. Working-tree CSS improves root/labels but not deployed; about-foot/mobile overrides still low |
| Mobile/landscape overflow | ✅ | no horizontal overflow 390×844 / 844×390; all primary UI/captions in viewport |
| Touch drag, pinch, tap surge, timeline tap | ✅ | yaw −0.396, pitch 0.056, zoom 0.56, surge 1, act 5 via tap |
| `<main>` landmark | ❌ | `header=1, nav=1, main=0, footer=1, section=1, aside=1` |
| `touch-action:none` on body | ⚠️ | browser pinch-zoom/scroll disabled globally; app has its own pinch zoom; Manifesto panel overrides `pan-y`; no `user-scalable=no` meta (good), but text zoom on mobile is constrained |

---

### E. Code quality, robustness, performance, security

- **Shader/GL handling:** explicit compile/link status checks with labelled errors (`gl.js:26–60`); `initGL` catch shows fallback and logs (`main.js:162–169`); simulated shader failure verified. Minor leak: if FS compile throws, the already-compiled VS is not deleted (only matters on fatal init failure).
- **WebGL2 fallback:** deterministic null-context test shows clean fallback UI; no console errors. `webglcontextlost` is prevented, sets `contextLost`, pauses rendering, shows toast; `webglcontextrestored` reloads. Verified loss path; not actual browser GPU reset.
- **HDR fallback:** RGBA16F when extension available; RGBA8 otherwise; framebuffer status checked. We could only exercise HDR path (extensions exposed by SwiftShader).
- **Resize / DPR:** responsive resize updates canvas + render targets; `devicePixelRatio` capped at 2, max ~3.2 MP desktop / 2 MP narrow, render scale applied to scene/bloom targets. Verified 1280×720→1024×600. Orientationchange calls resize after 120 ms. Portrait camera adds distance/pitch offset and lowers target; mobile screenshots confirm.
- **Resource cleanup:** act switches fade old session buses and clear timers (`audio.js:2655–2678`); voice cancel stops sources; `dispose()` clears interval/closes context; no app-level `pagehide` cleanup is needed beyond browser teardown. GL resources not disposed on unload (browser frees context); no leak observed in our sessions. `oldSessions` timer disconnects 5 buses; individual scheduled nodes self-stop.
- **Performance strategy:** shader complexity is high (procedural 3D FBM background/sea, noise core, 5 rings, 150 shards, 6800 points, 300 ribbons, 3-tier bloom with separable blur). On no-GPU SwiftShader: low 1280×720 ≈ 0.8–1.2 FPS; low 1440×900 ≈ 0.8–1.6; high adaptive 1440×900 0.15–1.98 FPS, reaching floor 0.76 after ~22 s; 800×500 high adaptive 2.4–3.2 FPS. Adaptive governor works but floor is still too high for software rendering and the clock uses clamped dt (P1 #5). No GPU timing was possible on this server.
- **Security headers:** HSTS, CSP (with `unsafe-eval` issue), nosniff, Referrer-Policy, Permissions-Policy (camera/mic/geo off), no `Server` header, `frame-ancestors 'none'`, `object-src 'none'`, `base-uri 'none'`, `form-action 'none'`, `media-src 'none'`. No inline scripts/handlers; `style-src 'self'` works with JS style properties; no user input, DOM injection sinks only static generated chapter `innerHTML` with constants from `ACTS` (safe). CSP `'unsafe-eval'` is the one blemish; also no COOP/COEP/CORP, not required for this static site.
- **Dead/debug artifacts:** `?dbg=snap` remains in production (`main.js:68,1114,1153–1160`); `collectDom()` references `$('aboutStats')` which does not exist (unused null); old debug hooks (`nohalo/nobloom/noglyph/ringdbg`) and `MOTE`/`survivor` were removed in the working tree. No `console.log`, `debugger`, `eval`, `new Function`, `localStorage`, or cookies in production.
- **Robustness gaps:** `makeTransient` uses unseeded `Math.random()` for SFX/transitions (fine for live, only relevant if determinism claimed); `Math.random()` not used in offline core except transient SFX; `aboutOpen` blocks act keys; no touch auto control; mobile custom cursor.

---

### F. Hosting & persistence

`/etc/caddy/Caddyfile` lines 508–521 (current):

```caddyfile
aetherion.sohail-remote.top {
	root * /var/www/aetherion
	file_server
	encode zstd gzip
	header {
		Strict-Transport-Security "max-age=31536000"
		X-Content-Type-Options "nosniff"
		Referrer-Policy "strict-origin-when-cross-origin"
		Permissions-Policy "camera=(), microphone=(), geolocation=()"
		Content-Security-Policy "default-src 'self'; script-src 'self' 'unsafe-eval'; style-src 'self'; img-src 'self' data:; font-src 'self'; connect-src 'self'; media-src 'none'; object-src 'none'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'"
		Cache-Control "public, max-age=300"
		-Server
	}
}
```

- `systemctl is-active caddy` → `active`; `is-enabled` → `enabled`; `caddy validate` → `Valid configuration` (warns Caddyfile not formatted; pre-existing sections use spaces).
- Static root `/var/www/aetherion` contains 11 files (10 app files + `og-cover.jpg`), owned `caddy:caddy`; no server process needed (pure static, survives reboot).
- TLS cert valid public Let's Encrypt (valid until 2027-03-16, TLS 1.3); HTTP→HTTPS 308; HTTP/2 200 with `alt-svc: h3`; zstd and gzip on; `cache-control: public, max-age=300`; ETag; `Vary: Accept-Encoding`; 404 for missing; no `Server` header.
- Third-party fetch via `r.jina.ai` returned 200 with brand/title content; control `example.com` 200.
- Deployment sync: all files match except repo CSS ahead of live (see P1 #7 and `final_snapshot.txt`). PR #1 open on `feat/aetherion-engine` → `main` (head 113ea80, mergeable), with latest edits still uncommitted/untracked.

---

## 4. Evidence index (all under `review/technical/`)

**Scripts**
- `scripts/independent_live.py` — full live desktop functional/network/claims/a11y probe
- `scripts/independent_a11y.py` — keyboard, focus trap, transitions, reduced-motion, names
- `scripts/independent_multi.py` — mobile, landscape, WebGL2/shader fallback, context loss, local smoke
- `scripts/misc_probe.py` — DOM/meta integrity, OG cover, mobile pinch/auto-tour/cursor
- `scripts/mobile_auto_check.py` — touch auto-tour control proof
- `scripts/adaptive_probe.py` — SwiftShader FPS / adaptive scale across qualities
- `scripts/independent_audio.py` — regenerate offline WAVs, hash/compare, numpy + ffmpeg analysis, voice-in-mix
- `scripts/render_dry_stems.py` — generate dry stems for listening checks
- `scripts/csp_live_smoke.py` — live smoke under served CSP without Playwright bypass
- `scripts/local_latest_css_probe.py` — layout check of current working-tree CSS locally
- `scripts/quick_probe.py` — initial boot/request probe

**Data / JSON**
- `data/live_audit.json` (65/69; 4 harness artifacts explained), `data/a11y_audit.json` (11/17; 6 real fails), `data/multi_audit.json` (27/31; 2 real + 2 harness artifacts), `data/audio_audit.json` (9/13; 3 bit-exactness + 1 threshold artifacts), `data/misc_probe.json` (13/16), `data/mobile_auto_check.json`, `data/adaptive_probe.json`, `data/csp_live_smoke.json`, `data/local_latest_css_probe.json`
- `data/regenerated_act2_full.wav`, `regenerated_act2_novoice.wav`, `regenerated_voice_act2_dry.wav`, `dry_act0.wav`, `dry_act1.wav`, `dry_act3.wav`, `dry_act4.wav`, `dry_stems.json`

**Logs**
- `logs/final_snapshot.txt` — final times, git status, SHA-256 repo/www/live matrix, live headers
- `logs/independent_live.log`, `logs/independent_a11y.log`, `logs/independent_multi.log`, `logs/independent_audio.log`, `logs/misc_probe.log`, `logs/mobile_auto_check.log`, `logs/adaptive_probe.log`, `logs/csp_live_smoke.log`, `logs/local_latest_css_probe.log`
- `logs/transcribe_voice_act2_dry.log`, `logs/transcribe_dry_act4.log` (successful independent listening passes); `logs/transcribe_dry_act0.log` (failed: Gemini quota `RESOURCE_EXHAUSTED`, no transcript)
- `logs/live-root.headers`, `logs/live.sha256`, `logs/local.sha256`, `logs/static-scan-raw.txt`

**Screenshots**
- Desktop: `screenshots/live-desktop-intro.png`, `live-desktop-act0-genesis.png`, `live-desktop-act1-caption.png`, `live-desktop-act2-caption.png`, `live-desktop-act3-caption.png`, `live-desktop-act4-caption.png`, `live-desktop-act5-caption.png`, `live-desktop-surge.png`, `live-desktop-manifesto.png`, `live-desktop-ui-hidden.png`
- Mobile 390×844: `screenshots/live-mobile-intro.png`, `live-mobile-orbit.png`, `live-mobile-eternity-caption.png`, `live-mobile-manifesto.png`
- Landscape 844×390: `screenshots/live-landscape-intro.png`, `live-landscape-act1.png`, `live-landscape-caption.png`
- Fallbacks: `screenshots/live-fallback-no-webgl2.png`, `live-fallback-shader-error.png`
- Repo/current CSS: `screenshots/local-desktop-intro-latestcss.png`, `local-desktop-orbit-latestcss.png`, `local-mobile-intro-latestcss.png`, `local-mobile-orbit-latestcss.png`, `local-landscape-intro-latestcss.png`, `local-desktop-orbit.png`

---

## 5. Reproduce quickly

```bash
# from repo root
python3 review/technical/scripts/independent_live.py     # live desktop/network/claims   (~5 min on SwiftShader)
python3 review/technical/scripts/independent_a11y.py    # keyboard/focus/reduced motion (~3 min)
python3 review/technical/scripts/independent_multi.py   # mobile/landscape/fallback/local (~4 min)
python3 review/technical/scripts/misc_probe.py          # DOM/meta, mobile pinch/auto-tour/cursor
python3 review/technical/scripts/independent_audio.py   # offline regen + WAV analysis
python3 review/technical/scripts/csp_live_smoke.py      # live under CSP, no eval bypass
cat review/technical/logs/final_snapshot.txt
```

*Note on moving target:* the author/another agent modified the working tree and production during the audit (README/LICENSE/docs/og-cover, index OG meta, debug removals, functional-check tautology fix, Caddy CSP/HSTS, and the un-deployed CSS contrast pass). All timestamps and hashes are pinned in `logs/final_snapshot.txt`. Re-run the hash matrix and the affected checks after the working tree is deployed/committed before accepting a re-review.
