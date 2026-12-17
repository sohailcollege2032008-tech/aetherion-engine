# ÆTHERION — Independent Visual Review, Round 2

**Target:** [aetherion.sohail-remote.top](https://aetherion.sohail-remote.top/) · local commit `5070a85`  
**Review date:** 2026-12-17  
**Reviewer:** independent senior art director / visual critic (did not build this; did not read `review/visual/` reports; all opinions below are from my own live captures and the current served files)

## Verdict

# NOT PASSED — 8.8 / 10 overall

This is a very good, genuinely shippable piece with a strong identity and an obvious from-scratch wow factor. It is **not** a 10/10 under the stated bar (“genuinely exceptional, iconic, cohesive, zero noticeable flaws at normal viewing distance”). Two visible issues block it: the Eternity core reads as a pale, washed-out orb rather than hot plasma, and on mobile portrait the armillary ring/glyph layer collides with the hero quote and meta pill. Several smaller polish items are listed below.

## Scorecard

| Category | Score | Verdict |
|---|---:|---|
| 1. First impression / Intro | **9.0 / 10** | Iconic desktop title card, strong wordmark and CTA hierarchy; mobile intro buries the engine; cursor vanishes on the gold CTA. |
| 2. 3D Art Direction | **9.0 / 10** | Five acts read as distinct places with strong composition and depth; core consistency is uneven across acts. |
| 3. Materials / Lighting / Core | **8.5 / 10** | Rift, Awakening and Genesis sell plasma; Orbit leans creamy gas-giant; Eternity is pale and over-bright. Rings, shards, sea and bloom are strong. |
| 4. HUD / UI & Typography | **9.0 / 10** | Excellent editorial serif + mono system, clean telemetry/deck/caption/Manifesto; minor issues: cursor contrast, idle dim, 8.5–9.5 px microtype floor, modal focus return. |
| 5. Mobile & Landscape | **8.0 / 10** | Thoughtful portrait layout, good 44 px portrait controls and a strong mobile Manifesto; ring/glyph overlap on Orbit and sub-44 px landscape targets are real flaws. |
| 6. Originality / Polish | **9.0 / 10** | Unmistakably hand-built and memorable; not “zero noticeable flaws” yet. |
| **Overall** | **8.8 / 10** | **NOT PASSED** (pass bar: true 10/10). |

## What I captured

All captures are in `review/visual-round2/shots/`; crops are in `review/visual-round2/crops/`. Tooling and logs: `capture.py`, `recapture_clean.py`, `interaction_audit.py`, `capture-report.json`, `capture-*.log`, `interaction-audit.json`.

- **Engine:** headless Google Chrome 155 via Playwright Python, `--use-gl=angle --use-angle=swiftshader --enable-unsafe-swiftshader --ignore-gpu-blocklist --autoplay-policy=no-user-gesture-required`. Renderer reported `ANGLE (Google, Vulkan 1.3.0 (SwiftShader Device (Subzero)), SwiftShader driver)`.
- **Served = commit:** live `index.html`, `js/main.js`, and `css/style.css` SHA-256 hashes match the local `5070a85` files exactly.
- **Desktop:** 1440×900, DPR 1, `?quality=high&adaptive=0&dbg=snap` (internal scene 1440×900). Captured intro, hover CTA, all five acts at settled actTime 10 s, Orbit caption at actTime 3.3 s, Orbit surge, hovered control, Manifesto top/bottom.
- **Live default:** 1440×900, no query, DPR 1. It auto-selected `soft` (render scale 0.56, internal 806×504) on SwiftShader. Captured the live default intro.
- **Mobile:** 390×844, DPR 2, `is_mobile` + `has_touch`; high quality (internal scene 780×1688). Captured intro, Orbit, Orbit caption (actTime 3.3 s), Manifesto top/bottom.
- **Landscape:** 844×390, DPR 2, touch; high quality (1688×780). Captured intro, Orbit, Orbit caption.
- **Reduced motion:** 1440×900 with `reduced_motion='reduce'`, high quality, no snap.
- **Deterministic stills:** the project dims the HUD to opacity 0.34 after 12 s without input (`body.ui-dim`). On slow SwiftShader screenshots took 20–32 s, so I suspended the idle timer only for the canonical stills, and captured the idle-dim state separately as `*-idle-dim-*.png`. The cursor is the product’s custom cursor; it was parked at bottom-right for the desktop act stills.
- **Not modified:** no production files were touched. Everything I wrote is under `review/visual-round2/`.

![Desktop contact sheet](contact-sheet-desktop.png)

![Responsive contact sheet](contact-sheet-responsive.png)

---

## Why it is not a 10 — prioritized fix list

### P0 — blocking a 10/10 verdict

#### P0-1 · Eternity core does not read as hot plasma; Orbit leans creamy gas-giant

- **What I see:** In `desktop-act5-eternity.png` the core is a pale cream/ivory orb with soft cloud swirls, a broad white highlight across its upper-right, and very little hot saturated plasma language. At normal viewing distance it reads closer to a matte pearl/moon or over-lit gas giant than to the incandescent, tearing core of Rift. Orbit is better (it has a real hot centre) but its cream/beige belts read “Jupiter-like gas giant” more than “plasma”.
- **Evidence:** `shots/desktop-act5-eternity.png`, `shots/desktop-act3-orbit.png`, and the core comparison strip below. Measuring an approximate core-disc ROI (r ≈ 95–150 px, sRGB) gives:

  | Act | Mean lum | Lum p95 | Mean saturation | Bright & desaturated (lum > 0.55, sat < 0.18) |
  |---|---:|---:|---:|---:|
  | I Genesis | 0.549 | 0.859 | 0.38 | 17.4% |
  | II Awakening | 0.632 | 0.916 | 0.26 | 26.0% |
  | III Orbit | 0.617 | 0.913 | 0.27 | 31.0% |
  | IV Rift | 0.399 | 0.840 | 0.57 | 6.7% |
  | **V Eternity** | **0.584** | **0.929** | **0.12** | **54.1%** |

  Eternity’s core is by far the least saturated and has the largest share of bright, washed-out pixels: more than half of its disc. That matches the visual read exactly.

  ![Core comparison](crops/core-compare.png)

- **Where / how:**
  - `js/acts.js` (Eternity mood, lines ~112–123): it sets `coreLaminar: 1.0`, `coreFlare: 0.55`, `coreEnergy: 1.16`, `bloom: 0.86`, `exposure: 1.09` with light cream values (`coreB: #ffc766`, `coreC: #7fd6ff`). Deepen the body colour and pull back the broad white lift; e.g. keep the amber/gold body more saturated, lower `coreFlare`/`exposure`/`bloom` slightly, and rely on ordered laminar ribbons + a compact white-hot heart instead of a broad white wash. Target roughly Rift-like saturation contrast without losing the “calm/ordered” Eternity idea.
  - `js/shaders.js` `CORE_FS` (lines ~291–431): Eternity currently gets the broadest white mask and the weakest filaments. Concretely:
    - line 383: `col = mix(col, mix(plasma, uCoreC, 0.24) * ..., uCoreLaminar * 0.46)` — reduce the white/cream mix for laminar (e.g. 0.46 → ~0.28) and mix toward saturated `uCoreB` rather than `uCoreC`.
    - line 393: `filAmt = 0.74 * (1.0 - 0.50 * uCoreLaminar)` halves Eternity’s hot filaments; reduce that suppression (e.g. 0.50 → 0.25) so some incandescent veins survive.
    - lines 409–418: `hotEdge` grows with `uCoreFlare` and `uCoreLaminar`, and `coreMask`/`heart` stay large; shrink the white masks for laminar/less flare and keep a compact white-hot centre, letting saturated gold/amber dominate the body.
  - Orbit, `js/acts.js` lines ~63–75 + `CORE_FS`: push `coreB` a little more orange and reduce the bright desaturated fraction (presently 31%). Keep the cyan rim and the hot centre; do not flatten the bands.
  - **Verify:** re-capture the five high-quality stills with the same `?quality=high&adaptive=0&dbg=snap` setup and re-run the ROI check; Eternity should move toward high saturation and a much lower bright-desaturated share while remaining lighter/calmer than Rift.

#### P0-2 · Mobile portrait: armillary arc and glyph bars collide with hero quote / meta

- **What I see:** At 390×844 in Orbit, the upper ring arc and a cluster of bright cream/gold glyph bars sit directly behind the end of “time.” and the meta pill. In the clean Orbit still the ring crosses behind `III / V`; in the caption state the bright bars and arc obscure the final `V`, so the meta tag is degraded and the quote competes with bright geometry. This is not a dim-state artefact — it persists in the clean non-dimmed stills.
- **Evidence:** `shots/mobile-orbit.png`, `shots/mobile-caption-orbit.png` and crops below. Measured CSS boxes at 390×844: quote `x 23, y 187.6, 320×35.5`; meta pill `x 22, y 235.1, 296.3×27.5` — and the glyph cluster visibly occupies that right-hand band from about y 198–330 CSS px. The meta pill’s background is only `rgba(4, 6, 12, 0.62)`.

  ![Mobile Orbit hero + engine](crops/mobile-orbit-hero-engine.png)
  ![Mobile Orbit caption hero + engine](crops/mobile-caption-orbit-hero-engine.png)

- **Where / how:**
  - `js/main.js:1220–1227` (portrait camera): the portrait branch already adds distance and lowers the engine (`dist *= 1 + 0.24 * portrait`, `targetY = c.targetY + 0.80 * portrait`), but the outer ring still reaches up into the hero text block. Shift the engine/rings further down in portrait (e.g. `targetY` portrait offset ~0.80 → ~0.95, or modestly increase portrait distance), and/or scale down the ring/glyph layer in portrait (`ringSpread`/`ringReveal` or `uGlyphStrength` at `js/main.js:1424`). Check core-to-caption clearance: the caption top sits around y 686 CSS px, so the shift must preserve room for caption states.
  - `css/style.css` max-width 760 block (lines ~1663–1677): tighten the mobile hero vertical rhythm slightly (e.g. `.hero` top 86 → ~74–78 px, trim gaps around quote/meta by a few px) and give `.hero-meta` a stronger opaque portrait scrim (e.g. `background: rgba(4, 6, 12, 0.86)` with blur) plus a stronger localized `.hero::before` gradient so bright glyphs can never compromise 9 px text.
  - **Verify:** capture Orbit clean and caption at 390×844 (and at least Genesis/Eternity at the same size), checking all five acts because ring tilt/length changes per act.

### P1 — clear quality issues; fix before calling it 10

#### P1-1 · Landscape touch targets are well below 44 px

- **What I measured at 844×390 (touch context):** brand link `144×25` CSS px; `SOUND ON` `100.4×34`; `MANIFESTO` `85.5×34`; active timeline chapter `146.6×29`. For comparison, portrait mobile (390×844) correctly applies 44 px controls (`brand 129×44`, `SOUND ON 89.8×44`, `MANIFESTO 77.7×44`, active chapter `117.6×46`). Intro buttons in landscape are fine (`212.8×56.5` and `140.2×56.5`).
- **Evidence:** `shots/landscape-orbit.png`, `crops/landscape-orbit-topbar.png`, `capture-report.json` (`landscape-orbit` element boxes). On a real phone held sideways the header and timeline are genuinely hard to hit.
- **Where / how:** the compact-height media queries in `css/style.css` (`@media (max-height: 620px) and (min-width: 761px)`, lines ~1776–1811, and the `max-height: 500px` landscape block, lines ~1813–1831) never get the `max-width: 760px` 44 px rules. Add `.brand, .ctl, .chapter { min-height: 44px; }` inside the landscape rules (and check `.about-close` at this size too), adjust topbar/deck padding so nothing overlaps, and verify the 844×390 layout still leaves the quote and engine clear. Keep the intro note discoverable on a short landscape screen (currently `.intro-note { display: none; }`), at least in shortened form, since the sound/Oracle note is useful before entering.

#### P1-2 · Custom cursor disappears on the gold primary CTA

- **What I see:** On the intro, moving the pointer over “Enter the Engine” makes the gold cursor ring/dot blend into the gold button fill; the hover ring is barely discernible and cuts through the italic text as a faint circle. On dark buttons it works well (`desktop-hover-control.png` shows a clear ring on Manifesto).
- **Evidence:** `shots/desktop-intro-hover-cta.png`; 2× crop below (`crops/intro-hover-cta-zoom.png`). CSS check: `cursor_dot` uses `background: var(--accent)` and `cursor_ring` uses accent border with `mix-blend-mode: normal` (`css/style.css:1526–1561`). On the intro the accent is `#ffd177`, almost identical to the CTA gradient.
- **Where / how:** in `css/style.css` `.cursor-dot` / `.cursor-ring`, make the cursor surface-adaptive or use a contrasting blend: e.g. white cursor elements with `mix-blend-mode: difference` (so they invert over both dark and cream surfaces), or a two-tone ring (1 px dark outer + 1 px light inner) / a `.is-light` state toggled when hovering `.btn-primary`. Verify on the gold CTA, white bullets, the bright plasma core, and dark controls.

  ![Hover CTA cursor contrast](crops/intro-hover-cta-zoom.png)

#### P1-3 · 12-second idle dim to 0.34 makes hero/body/UI text illegible in passive viewing

- **What I see:** After 12 s without pointer/keyboard/touch activity, `body.ui-dim` fades `#topbar`, `.hero`, `.telemetry`, and `.deck` to `opacity: 0.34` (`css/style.css:805–808`, timer in `js/main.js:1106–1113`). In passive watching — especially on mobile after entering — the title, quote, meta pill, buttons, and telemetry all become ghosted. That is a severe drop for content text (roughly 2.7:1 effective contrast for white text over the dark background, and the 9 px microtype goes lower).
- **Evidence:** compare clean vs idle captures: `shots/mobile-idle-dim-orbit.png` vs `shots/mobile-orbit.png`; `shots/landscape-idle-dim-orbit.png` vs `shots/landscape-orbit.png`; `shots/desktop-reduced-motion-idle-dim-orbit.png`. The dim state also persists for reduced-motion users who are not moving the mouse (auto-tour is off there, so nothing changes after it dims).
- **Where / how:** soften the dim in `css/style.css:805–808` (e.g. opacity ~0.60–0.68), or keep the active hero/caption readable while only fading chrome (telemetry/deck/topbar) more; consider 20 s idle or a second, deeper stage. Any pointer/key/touch already restores it, so verify a passive desktop and mobile session.

### P2 — polish items worth fixing

#### P2-1 · Mobile Manifesto teaches desktop keyboard shortcuts

- **Evidence:** `shots/mobile-manifesto-bottom.png` lists `DRAG`, `SCROLL`, `CLICK`, `1–5`, arrows, `SPACE`, `A`, `M`, `H`, `R`, `F`; the top shows `CLOSE ESC` (`shots/mobile-manifesto-top.png`). On a 390 px touch phone, SCROLL, 1–5, SPACE, and F are inapplicable, pinch-zoom is never mentioned, and ESC on a close button is noise.
- **Where / how:** `index.html` Manifesto controls block (lines ~262–282) and `css/style.css`. Serve a touch legend under `(hover: none) and (pointer: coarse)` (DRAG — orbit; PINCH — closer/further; TAP — gravity surge; SOUND / MANIFESTO / AUTO TOUR buttons), hide the keyboard list there, and change `CLOSE ESC` to `CLOSE` on coarse pointers. Keep the full keyboard list on desktop.

#### P2-2 · Mobile intro buries the engine

- **Evidence:** `shots/mobile-intro.png` vs `shots/desktop-intro.png`. On desktop the engine is a co-star to the right of the copy; on mobile the title card is beautiful typography on near-black, with the engine only a very dark silhouette behind the description and CTAs. The top half is mostly empty black above the sigil. The mobile Orbit screen proves the 3D art itself is strong on that viewport.
- **Where / how:** `css/style.css:1723–1728` (mobile `.intro-shade` gradient is very dark: top 0.92, mid 0.70/0.62, bottom 0.92). Lighten the middle/right around the core while preserving text contrast (and/or reposition the engine in the intro camera for portrait) so a hint of gold plasma and rings reads on the title card without fighting the copy. Also verify the portrait intro at a shorter phone height.

#### P2-3 · Manifesto close does not restore focus to the trigger

- **Evidence:** live interaction audit (`interaction-audit.json`): opening Manifesto with `I` focuses `aboutClose` (good), but pressing Escape closes it with `document.activeElement` = `BODY`, not `#aboutBtn`. Re-tested twice; manually focusing `#aboutBtn` in the same tick after close also fails, while focusing after a later tick works.
- **Root cause / fix:** in `js/main.js` `toggleAbout()` (~lines 1051–1061) `this.dom.aboutBtn.focus({ preventScroll: true })` is called synchronously in the same task as `this.dom.ui.inert = false`; Chrome still treats the subtree as inert for focus at that instant. Defer the focus call (e.g. `requestAnimationFrame(() => this.dom.aboutBtn.focus({ preventScroll: true }))` or `setTimeout(..., 0)`) and verify `document.activeElement.id === 'aboutBtn'` after Escape/Close.

#### P2-4 · Reduced-motion loses its duration override under software/low-cost mode

- **Evidence:** app-level reduced motion works: `autoTour` is false, camera drift is zeroed (`motion = 0`), and the CTA sheen is hidden. But computed style for the hero swap under `.is-soft` reports `animation-duration: 0.45s` for reduced-motion users because `.is-soft .hero.swap ... { animation-duration: 0.45s !important; }` (`css/style.css:1870–1873`) appears after and out-specifies the `prefers-reduced-motion` rule (`css/style.css:1834–1850`).
- **Fix:** scope the `.is-soft` speed-up to `@media (prefers-reduced-motion: no-preference)` or re-assert `animation-duration: 0.01s !important` for `.is-soft .hero.swap` inside the reduced-motion block after it. This mainly affects software-GL machines, but it is a correctness hole in the a11y promise.

#### Smaller notes (not separately scored)

- **Microtype:** HUD labels/values sit at 8.5–10 px (telemetry micro labels 9.5 px, status 9 px, mobile caption label 8.5 px, deck hints 9.5 px). At 1440×900 with 1× DPR they are still crisp and legible thanks to tracking and contrast (`crops/orbit-telemetry-zoom.png`), but they are at the lower bound; do not shrink further, and keep the meta-pill scrim strong on mobile.
- **Font fallback risk:** no web fonts is a deliberate, valid constraint, but the display face resolves from a long system stack and `.hero-title { white-space: nowrap }` could render wider on platforms whose fallback serif is wider than the one Chrome uses on this Linux box. Check “Awakening” and “Eternity” on Windows/macOS-equivalent font fallbacks or add a width guard.
- **Teaser copy:** the Manifesto now explicitly and truthfully describes the Oracle as a formant synthesised vocalise with words carried by captions, not TTS — this matches the product presentation; audio was not scored.

---

## Detailed rubric notes

### 1. First impression / title card / typography / CTA / identity — 9.0

**Strengths.** The desktop intro is an immediate “this is expensive” moment: a custom vector æ-sigil and thin geometric wordmark, restrained gold accent, mono dossier microtype (“VOL. 01 — A REAL-TIME ARTIFACT”, “NO LIBRARIES · NO ASSETS · NO SAMPLES”), a big luminous armillary engine behind the right half, and a two-tier CTA with a real primary/secondary weight difference. The wordmark has its own identity rather than looking like a stock font; the italic serif “Enter the Engine” inside the gold button against the geometric wordmark is a confident pairing. The spec strip along the bottom (RAW WEBGL2 / 100% PROCEDURAL / GENERATIVE / FORMANT / 0 BYTES) frames the piece as an artifact without turning into a feature list. Hover states visibly lift the gold CTA and tint the ghost CTA; the CTA sheen is present. The live default intro (no query, 1440×900, auto `soft` tier) preserves the composition and hierarchy; it is simply a little softer internally (806×504 upscaled).

**Criticisms.** The custom cursor ring/dot loses contrast on the gold CTA (P1-2). On mobile the title card is clean and poster-like, but it hides the engine in darkness (P2-2). On 844×390 landscape, the description, note and spec strip are hidden; what remains (wordmark, subtitle, two buttons, engine) is actually well composed, but the lack of the headphones/Oracle note is a small loss (P1-1).

### 2. 3D art direction across the five acts — 9.0

**Strengths.** Each act has a clear palette, camera, and density: Genesis is cold sparse blue; Awakening gets ignition gold/teal and a tighter, brighter halo; Orbit opens into rich violet/indigo with gold and cyan; Rift turns saturated orange/magenta with thicker, faster-looking diagonal rings and a fractured brighter core; Eternity is a wide, quiet, sea-forward cream/blue/obsidian composition with a dense right-hand shard/braid cluster. Across the five stills there is real composition, not just colour swaps: engine placement, ring occlusion, shard clustering, sea visibility and background nebula all change. The five stills have meaningful value range (p99 luminance 0.77–0.89, deep blacks, no crushed midtones in the engine), and bloom stays controlled enough that rings and glyphs remain legible. Rift is the strongest single image: the diagonal dark-metal rings cutting the frame give it depth and violence without hiding the core. Awakening’s teal/gold/teal balance is restrained and elegant. The background purple/blue nebula and starfield give Orbit a genuinely cinematic backdrop. There are no obvious WebGL artefacts, z-fighting, or gross aliasing in the stills.

**Criticisms.** Eternity is the weakest canvas: its pale core lowers focal contrast against the pale sea/cream background, and the ring/glyph “piano-key” band across the top competes with the title/crowd on the right. Orbit and Eternity read more “gas giant” than plasma (P0-1). On mobile portrait, the upper ring geometry crowds the hero text (P0-2). The telemetry panel sits over background geometry by design and stays legible, but in Eternity the panel is visually heavier than the pale orb behind/left of it, slightly inverting the focal hierarchy.

### 3. Materials / lighting / core — 8.5

- **Core:** Genesis reads as an icy plasma orb with white-blue veins; Awakening and Rift clearly read as hot plasma with white-hot hearts and saturated bodies; Orbit is passable but creamy; Eternity fails the “hot plasma core” brief at normal viewing distance (numbers and fix under P0-1).
- **Rings and runes:** dark metal tubes with gold/cyan edge light, procedural tick/glyph bands, and believable occlusion around the core. In Rift the rings become a strong compositional device; in Eternity the glyph band is a bit oversized and blocky (“piano keys”), but still clearly intentional. Mobile Orbit shows some glyph bars reading as detached bright strokes at the top right; that is part of the P0-2 crowding issue.
- **Shards:** faceted obsidian plates with bright edge highlights; varied scale and clustering; no melted or flat cardboard look. The shard swarms in Rift/Eternity give depth.
- **Sea / nebula / particles:** sea reflections and horizon are visible (especially Eternity and Genesis), the nebula gives strong colour depth in Orbit/Awakening/Rift, and the particle disc/braid reads as a luminous accretion plane rather than noise. Bloom and anamorphic streaks are present but not blowing out the HUD.
- **Lighting / grade:** ACES-style filmic grade keeps highlights creamy rather than neon in places; that tastefulness becomes a liability in Eternity where contrast is too low.

### 4. HUD / UI and typography — 9.0

**Strengths.** This is a complete design system, not a template: thin geometric wordmark + sigil; editorial italic serif for act titles, quote/caption and Manifesto display; light sans for body; tracked mono for telemetry, kicker, buttons, and timeline. Top bar reads cleanly (brand + sub-label left, live status centre, four boxed controls right with keycaps). Left hero column is disciplined: accent kicker, large title, quote with gold rule, meta pill with accent border. Right telemetry panel is dark-glass, with an accent left border, readable 9.5 px labels, a large tabular core temperature, three gauges, colour-matched harmonic spectrum, and coordinates/time footer; 2× crop confirms it holds up at 1× (`crops/orbit-telemetry-zoom.png`). The centred Oracle caption is excellent: label + rule + 30 px italic serif quote on a dark glass strip above the deck, clearly separated from the hero quote and the engine. Bottom deck has helpful hints, a “FIVE ACTS / ONE LIVING ENGINE” label, and a five-column chapter timeline with numerals, italic names, time codes, progress fills, and an accent marker on the active chapter. The Manifesto is a genuinely strong read: 770 px right-side sheet, blurred backdrop, big “Nothing here was downloaded.” headline with gold-to-cyan gradient on the italic, clean two-column explanations, keycaps table, auto-tour toggle, 14 / 9,320 / 150 / 0 stats, and a full provenance footer. Overlay hierarchy (intro 30, toast 55, about 60, cursor 300) is coherent.

**Criticisms.** Custom cursor contrast on light surfaces (P1-2). Idle dim to 0.34 (P1-3). Some labels are very small; 9 px uppercase mono at 0.18–0.22em works at desktop distance but is at the edge for accessibility. The caption/meta pill blur and telemetry blur work on desktop; on mobile the meta pill needs a stronger scrim (P0-2). In the mobile Manifesto, the control legend is still desktop-keyboard copy (P2-1).

### 5. Mobile & landscape — 8.0

**Portrait 390×844 strengths.** The stacked intro reflows well: full-width wordmark, two stacked buttons with a 65.5 px primary and 44 px secondary, a two-line mono note with gold rule, and a 2×2 spec grid. The portrait Orbit screen is a strong composition overall: top bar with 44 px Sound/Manifesto controls, title, quote, meta, huge engine filling the lower two-thirds, and a compact five-step timeline showing numerals plus the active act name. Caption state uses a full-width dark glass card with 21 px italic quote, clearly readable, and the deck remains distinct below (`crops/mobile-caption-deck.png`). Mobile Manifesto is full-width and well typeset, with 44 px Close and auto-tour controls. Clean mobile stills (not dimmed) show good contrast and alignment.

**Portrait weaknesses.** The ring/glyph overlap with quote/meta in Orbit is a clear composition and legibility flaw (P0-2, images above). Mobile intro hides the engine (P2-2). Manifesto shows irrelevant keyboard shortcuts (P2-1).

**Landscape 844×390 strengths.** Intro recomposes nicely into left copy + right engine, with both CTAs side by side at 56.5 px tall, and the wordmark sized to 250 px. Orbit uses the tighter `max-height: 500px` layout well: quote stays visible at 12 px, telemetry and marker are dropped, timeline shows numerals and active act name, and the caption fits as a compact one-line 16 px strip above the deck without colliding. The engine remains the focal point.

**Landscape weaknesses.** Topbar and timeline tap targets are 25–34 px (P1-1); the intro note and description are hidden, leaving only title/subtitle/CTAs (acceptable but worth a compact note). The tiny 8.5 px kicker at 844×390 is still readable at 2× DPR, though only just.

### 6. Motion / interaction cues (code + live checks; audio not scored)

Verified live at 1440×900 (soft tier for fast interaction checks; see `interaction-audit.json`):

- **Keyboard entry:** pressing `3` on the intro enters directly into Orbit (`attract=false`, `actIndex=2`, title “Orbit”), triggering a surge (`.is-surging`).
- **Act navigation:** `ArrowRight` moves Orbit → Rift, pauses the cinematic tour, updates the Auto button to “AUTO OFF”, and shows the toast “CINEMATIC TOUR PAUSED · YOU DRIVE — PRESS A OR USE MANIFESTO TO RESUME”.
- **Surge:** `Space` and a real canvas click both set `surge = 1`, `flash = 0.09`, add a shockwave, and toggle `.is-surging`. The captured surge still (`desktop-surge-orbit.png`) shows the expanding white shock ring, brighter bloom/core, and visible chromatic warp while HUD/copy remain readable. The effect reads as a real release of energy, not a screen flash.
- **UI hide:** `H` sets `uiHidden=true`, `#ui` hides, and `#uiReveal` becomes available; `H` restores it. (My 1.2 s shell measurement caught `#ui` still mid-transition on SwiftShader; the CSS state transition is 1 s plus 0.15 s delay and is correct per code; I did not treat the slow headless transition sample as a defect.)
- **Manifesto / focus:** `I` opens Manifesto, moves focus to Close, sets `aria-hidden=false`, and makes the HUD inert; Escape closes it and clears inert. Focus return to `aboutBtn` fails synchronously (P2-3).
- **Pointer:** custom cursor appears on fine pointers, expands on button hover (seen on Manifesto control), drag orbit/wheel zoom/pinch handlers exist (`onCanvasDown/Move/Up`, `onWheel`), double-click resets view, and click-without-drag triggers surge.
- **Transitions:** act swaps animate hero children with staggered blur/translate rise (`heroRise`, `heroTitleIn`, 0.85–1.15 s) while camera/mood damp over real time; with `dbg=snap` mood/camera damp becomes instant, which was used only for deterministic stills. Act progress drives timeline fills (`--p`), time codes, telemetry, and auto-tour advance at act durations.
- **Reduced motion:** `autoTour=false`, camera drift/motion multipliers zeroed, CSS animations/transitions shortened, CTA sheen hidden; only discrepancy is the `.is-soft` 0.45 s override (P2-4).

### 7. Originality / “would I show friends?” / craft — 9.0

Yes — I would show this to friends and designers without caveat, and the “made from scratch, no Three.js, no assets” claim is immediately believable and impressive. The æ-sigil/wordmark, armillary ring/glyph system, layered plasma/sea/nebula stage, particle accretion plane, boxed control keycaps, and editorial Oracle caption all feel authored as one object. The piece is not derivative of a template; it sits in the celestial-instrument/HUD genre but has its own identity and copy voice. What keeps it from a 10 is not lack of ambition or craft but finishing discipline: one core state (Eternity) still reads unresolved, mobile composition needs a ring/text collision pass, and several interaction polish edges (cursor contrast, idle dim, landscape targets, focus return) would be called out by an exacting jury.

---

## Screenshot index

All paths relative to `review/visual-round2/`.

### Contact sheets & key evidence

| File | Shows |
|---|---|
| `contact-sheet-desktop.png` | Desktop overview: intro, live default intro, hover CTA, Acts I–V, caption, surge, Manifesto top/bottom. |
| `contact-sheet-responsive.png` | Mobile intro/Orbit/caption/Manifesto top/bottom + landscape intro/Orbit/caption. |
| `crops/core-compare.png` | Side-by-side core discs for all five acts (the P0-1 evidence). |
| `crops/desktop-act5-eternity-core.png` | Eternity core at closer crop. |
| `crops/mobile-orbit-hero-engine.png`, `crops/mobile-caption-orbit-hero-engine.png` | Mobile quote/meta vs ring/glyph collision (P0-2). |
| `crops/intro-hover-cta-zoom.png` | Gold cursor ring nearly invisible on the primary CTA (P1-2). |
| `crops/landscape-orbit-topbar.png` | Landscape topbar controls at 34 px CSS height. |
| `crops/orbit-telemetry-zoom.png` | 2× telemetry panel; microtype legibility check. |

### Desktop — 1440×900, DPR 1, `?quality=high&adaptive=0&dbg=snap`

| File | State |
|---|---|
| `shots/desktop-intro.png` | Intro settled; title, wordmark, copy, CTAs, spec strip. |
| `shots/live-default-intro.png` | Live default URL, no query; auto `soft` tier (scale 0.56, 806×504 internal). |
| `shots/desktop-intro-hover-cta.png` | Pointer over “Enter the Engine”; hover ring low-contrast evidence. |
| `shots/desktop-act1-genesis.png` | Act I Genesis, settled at actTime 10 s, no caption. |
| `shots/desktop-act2-awakening.png` | Act II Awakening, settled at actTime 10 s. |
| `shots/desktop-act3-orbit.png` | Act III Orbit, settled at actTime 10 s. |
| `shots/desktop-act4-rift.png` | Act IV Rift, settled at actTime 10 s. |
| `shots/desktop-act5-eternity.png` | Act V Eternity, settled at actTime 10 s. |
| `shots/desktop-caption-orbit.png` | Orbit at actTime 3.3 s; caption visible, opacity 1. |
| `shots/desktop-surge-orbit.png` | Orbit after `doSurge()` (same path as click/Space); captured with `surge ≈ 0.81`. |
| `shots/desktop-hover-control.png` | Pointer over Manifesto control; cursor hover ring on dark surface. |
| `shots/desktop-manifesto-top.png` | Manifesto sheet open, scrolled to top. |
| `shots/desktop-manifesto-bottom.png` | Manifesto sheet scrolled to bottom (scrollTop 233, scrollHeight 1133, clientHeight 900). |
| `shots/desktop-reduced-motion-idle-dim-orbit.png` | Reduced-motion Orbit; also illustrates the idle-dim state after 12 s. |
| `shots/desktop-*-core.png` (in `crops/`) | Core crops from the clean desktop stills. |

### Mobile — 390×844, DPR 2, touch, `?quality=high&adaptive=0&dbg=snap`

| File | State |
|---|---|
| `shots/mobile-intro.png` | Portrait title card. |
| `shots/mobile-orbit.png` | Clean Orbit (idle timer suspended), actTime ~10 s. |
| `shots/mobile-caption-orbit.png` | Clean Orbit caption, actTime 3.3 s, caption opacity 1. |
| `shots/mobile-manifesto-top.png` | Manifesto top. |
| `shots/mobile-manifesto-bottom.png` | Manifesto bottom (controls list, auto tour, stats, footer). |
| `shots/mobile-idle-dim-orbit.png` | Earlier Orbit capture where 12 s idle dim fired during slow SwiftShader screenshot; evidence for P1-3. |
| `shots/mobile-idle-dim-caption-orbit.png` | Idle-dim caption state; evidence for P1-3. |

### Landscape — 844×390, DPR 2, touch, `?quality=high&adaptive=0&dbg=snap`

| File | State |
|---|---|
| `shots/landscape-intro.png` | Landscape title card. |
| `shots/landscape-orbit.png` | Clean Orbit with quote, no caption. |
| `shots/landscape-caption-orbit.png` | Clean Orbit caption. |
| `shots/landscape-idle-dim-orbit.png`, `shots/landscape-idle-dim-caption-orbit.png` | Same states after the 12 s idle dim; evidence for P1-3. |

### Logs / data

| File | Contents |
|---|---|
| `capture-report.json` | Element boxes, computed styles, scene sizes, quality tier, body classes, frame/fps, QA notes for each capture run. |
| `capture.log`, `capture-*.log`, `capture-clean.log` | Per-shot timing and logs for each run. |
| `interaction-audit.json`, `interaction-audit.log` | Live keyboard/pointer/modal/focus checks. |
| `capture.py`, `recapture_clean.py`, `interaction_audit.py`, `probe.py` | Reproducible capture and audit scripts (only write under `review/visual-round2/`). |

---

## Closing judgment

Would I show friends and be shocked this was made from scratch without Three.js or assets? **Yes, immediately.** Is it an unmistakable 10/10 today? **No.** Fix P0-1 and P0-2, then P1-1 through P1-3 (with the P2 polish if time allows), and this becomes a legitimate 10 candidate. As it stands: **NOT PASSED — 8.8/10.**
