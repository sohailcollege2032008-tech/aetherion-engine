# ÆTHERION — Independent Visual Review

**Verdict: NOT PASSED — 8.8 / 10 overall**  
_Passing bar: 10 / 10 overall. This is a very strong, shippable S-tier-adjacent piece, but it is not a zero-noticeable-flaws 10._

| Category | Score | One-line verdict |
|---|---:|---|
| 1. First impression / title card / typography / CTA / wordmark | **9.0 / 10** | Confident, editorial, expensive-looking; held back by microtype legibility and OS-dependent serif identity. |
| 2. 3D art direction (five acts) | **9.0 / 10** | Distinct palettes, scale shifts and controlled bloom; the core reads as a marbled planet rather than a plasma core, and Orbit/Rift get crowded. |
| 3. HUD / UI / telemetry / timeline / caption / cursor | **8.0 / 10** | Beautifully art-directed system with real legibility and collision problems against the brightest 3D frames. |
| 4. Mobile & landscape | **8.5 / 10** | Strong portrait reframing and a clean landscape layout; 6.5–7px copy, 32px controls and a floating manifesto close pill are real defects. |
| 5. Originality & "made from scratch without Three.js/assets" shock factor | **9.5 / 10** | Genuinely jaw-dropping as a zero-library, zero-asset WebGL2 artifact; the visual archetype itself is familiar. |
| **Overall (unweighted mean)** | **8.8 / 10** | **NOT PASSED** — clear, specific work remains before 10/10. |

I did not build this. I judged only captured pixels from the live deployment and the repo’s CSS/markup, with a senior art director / ruthless QA stance.

---

## Evidence base

- **Live target:** `https://aetherion.sohail-remote.top/`
- **Deterministic stills:** `?quality=high&adaptive=0&dbg=snap` (snap only skips camera/mood interpolation; art is unchanged), 1440×900.
- **Live default:** captured with **no query string** at 1440×900 (`live-default-intro.png`, `live-default-act1.png`) to confirm the deployed default matches.
- **Other viewports:** mobile 390×844 (touch/coarse context), landscape 844×390 (touch/coarse context). DPR 1, viewport sizes exact.
- **Wait gates:** waited for `body.is-ready`, then `#ui` opacity > 0.99 and `#heroTitle` opacity > 0.985 before HUD/act captures; captions waited for opacity 1.0; intro waited 3.2 s after ready.
- **Runtime:** Playwright + `/usr/bin/google-chrome` headless, ANGLE/SwiftShader. **0 console errors, 0 warnings, 0 page errors** across all runs.
- **No overflow:** at 1440×900, 390×844 and 844×390, `scrollWidth === innerWidth`.
- **Fonts actually resolved (via CDP `CSS.getPlatformFontsForNode`):** display serif = **Nimbus Roman**, body = **Lato**, mono = **DejaVu Sans Mono**. Wordmark and sigil are inline SVG (custom, robust).
- **Scope:** this is a visual review of stills. Motion feel, audio/score quality and the formant oracle voice are not scored here. `live-default-act1.png` was re-captured after calling `noteActivity()` so the 12 s idle dim (`ui-dim`) would not contaminate the evidence.
- **Production files untouched:** only `review/visual/` was written. (The repo already had unrelated working-tree changes from other work; I did not touch them.)

### Frame statistics (evidence for value-range claims)

Luma = 0.2126R + 0.7152G + 0.0722B on sRGB PNG pixels. “Center” = 720×720 crop around the engine (x 430–1150, y 40–760).

| Frame | Full mean luma | Full p95 | Full ≥250/255 | Full ≤8/255 | Center mean | Center p95 | Center ≥250/255 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Intro | 21.8 | 114 | 0.00% | 57.4% | 30.4 | 132 | 0.00% |
| I Genesis | **14.2** | **50** | 0.15% | **63.1%** | **20.2** | **89** | 0.01% |
| II Awakening | 26.1 | 122 | 0.17% | 35.4% | 43.4 | 177 | 0.04% |
| III Orbit | 31.9 | 150 | 0.19% | 30.4% | 50.6 | 193 | 0.07% |
| IV Rift | 30.3 | 135 | 0.19% | 34.5% | 52.1 | 187 | 0.00% |
| V Eternity | 26.2 | 130 | 0.20% | 29.5% | 40.4 | 177 | 0.08% |

**Conclusion:** clipping is under control (≤0.20% of the frame at luma ≥250; never more than 0.08% in the center crop). The problem is at the bottom end in Act I, and the *perceived* busyness in Orbit/Rift comes from bright white/gold tick blocks and shard edges, not overall overexposure.

---

## 1. First impression, title card, typography, CTA, custom wordmark — **9.0 / 10**

![Desktop intro](shots/desktop-intro.png)

![Intro CTA crop](crops/intro-cta.png)

**What works exceptionally well**

- **Composition.** The intro is a real title card, not a web hero with a canvas behind it. The custom wordmark sits at x≈69–589 with the glowing engine mass at x≈650–1390; the 60px left/right margin is shared by the eyebrow, copy, CTA and footer spec rail. The left third is quiet typography, the right two-thirds is the spectacle. The eye lands on the gold CTA after the wordmark and core.
- **Wordmark and identity.** The hand-drawn `ÆTHERION` SVG has a genuinely distinctive Æ ligature, clean optical spacing, and stays crisp at both 548px (intro) and 124px (top bar). The atom-like sigil reads at 28–46px. This is the most authored piece of identity on the page.
- **CTA hierarchy.** The gold primary button is unmissable without being garish. Two-line construction (`BEGIN THE RITUAL` / *Enter the Engine*), the 38px black arrow disc and the subtle sheen are disciplined. The outlined cyan-kicker ghost button clearly reads as the secondary path. Copy is specific and inviting.
- **Title-card rhythm.** Eyebrow tops the frame, sigil → wordmark → tracked subtitle → 3-line description → two CTAs → headphone note forms a clean vertical cadence. The bottom spec rail (`RAW WEBGL2 / 100% PROCEDURAL / GENERATIVE + FORMANT / 0 BYTES`) is a nice proof-point footer.
- **Live default parity.** `live-default-intro.png` is the same composition as the snapped still, with a slightly different orbit phase. Nothing looks patched or fragile at the layout level.

**Why not 10**

1. **The small type is too small.** The footer spec labels are 7.5px at 40% bone (`--faint` → **3.40:1** on `#03050a` before any scene sits behind them), the headphone note is 8px at 43% (**3.78:1**), and the top-right eyebrow is 8.5px at 38% (**3.15:1**). At normal 1440×900 viewing distance these read as texture, not information. See the 1:1 crops `crops/intro-top.png`, `crops/intro-foot.png`.
2. **The intro’s right side is over-populated.** The top-right shard cluster has several large, similar gold-edged polygons and bright bar segments (`crops/intro-center.png`). It looks busy/glitchy rather than obsidian; the eye has to work to find the core’s silhouette.
3. **Display typography is OS-dependent.** The wordmark is reliable SVG, but the hero/caption/telemetry serif is a system stack. Here it resolved to **Nimbus Roman** (Times-like), not the intended Bodoni/Didot. On macOS it becomes Bodoni 72/Didot (much higher contrast, tighter); on Windows Times New Roman/Georgia. The voice and metrics of the title card are therefore not fixed across machines. The Linux fallback still looks good, but it is the least distinctive version of the intended typeface.
4. **Wordmark weight at scale.** At 548px the 2.8-unit strokes are ≈4.3px, elegant but slightly hairline against the dense engine and gold CTA. Fine as a deliberate luxury cue; worth an optical check (≈3.0 stroke or 3–5% larger) at 1440.

References: `shots/desktop-intro.png`, `shots/live-default-intro.png`, `crops/intro-cta.png`, `crops/intro-top.png`, `crops/intro-foot.png`, `crops/intro-center.png`.

---

## 2. 3D art direction across the five acts — **9.0 / 10**

**Palette and framing are genuinely distinct across acts. The engine is the same core idea, but the progression reads.**

| Act | Reference | What it does well | What fails or slips |
|---|---|---|---|
| **I — Genesis** | `shots/desktop-act1-genesis.png` · `crops/act1-genesis-center.png` | Cold cobalt void; thin orbital halo lines; small centered core (≈160px) gives emptiness and restraint. The cleanest “less is more” frame. | **Too dark at normal viewing.** Mean luma 14.2, 63.1% of pixels ≤8/255, center p95 only 89. Rings and shards almost disappear; the outer armillary reads as a faint sketch, the sea is invisible. On a normal-brightness display this looks underlit rather than mysterious. |
| **II — Awakening** | `shots/desktop-act2-awakening.png` · `crops/act2-awakening-center.png` | Best-balanced act. Teal/gold palette is fresh after the blue void; the expanded gold-rimmed ring with tick marks frames the core like an ignition instrument; the core’s halo feels earned; telemetry and deck stay readable. | Core still reads as a mottled orb; the left-side shard cluster is dense and some pieces turn into dark arrowhead silhouettes. Minor. |
| **III — Orbit** | `shots/desktop-act3-orbit.png` · `crops/act3-orbit-center.png` | Peak “armillary engine” identity: largest ring spread, violet/gold sky, rich accretion particles, convincing depth and gold-on-obsidian rim light. | **Crowded focal hierarchy.** A thick ring cuts diagonally across the core; large gold shards cluster left and lower-right; bright ring slabs and shard bars run behind the telemetry card and the deck (see `crops/deck.png`). The core has to compete with its own accessories. |
| **IV — Rift** | `shots/desktop-act4-rift.png` · `crops/act4-rift-center.png` | The boldest art direction: magenta/red palette, closest camera, vertical ring splitting the core like a fracture. The core’s neon-magenta plasma is the most seductive color moment on the site. Instantly memorable act transition. | The white tick blocks on the vertical foreground ring are the brightest thing in frame and read as blown-out barcode segments; they compete with (and in places out-shout) the core. Shards read as gilded paper birds. The deck sits on a noisy magenta field. |
| **V — Eternity** | `shots/desktop-act5-eternity.png` · `crops/act5-eternity-center.png` | Best overall composition after Awakening: gold/blue/white palette, visible dark sea with soft ripples, core shifted left of center, particle braid and shard jet streaming right. The calmest, most “earned ending” frame. | The particle/shard jet lands directly behind the `CORE // Æ-05` label and runs behind the hero quote/meta; the core-marker text is hard to read in the busiest zone of the frame. |

**Craft wins (measurable / visible)**

- **No real burn-out.** Center crop pixels at luma ≥250/255 never exceed 0.08%; full frame ≤0.20%. Bloom, anamorphic streak, chromatic aberration and grain are present but restrained. Rift looks hot because of local contrast, not global clipping.
- **Depth and atmosphere.** Three-tier bloom, dark-metal rim lighting, translucent glass-panel feel, particle dust and the sea all sell scale. There is real parallax/lighting language here, not flat 2D layers.
- **Camera as art direction.** Distances/spreads change per act (I wide and quiet, II closer and brighter, III maximum ring spread, IV closest, V wide with sea). Orbit and Eternity intentionally reposition the core; the layout was designed with the art, not over it.
- **Genius moment:** Rift’s vertical ring splitting the core. That is the single strongest “poster frame” in the piece.

**Why not 10 (the art-direction blockers)**

1. **The core material reads as marbled ceramic/noise, not plasma.** In every act the core is high-frequency domain-warped veins (white/gold/blue squiggles) on a dark body. It has no convincing white-hot center, no radial temperature falloff and no generous inner corona; the visual energy is spread evenly across the sphere like a glazed marble/planet. It is pretty, but “The Impossible Engine” demands an iconic, unmistakable core material. See `crops/act3-orbit-center.png` and `crops/act5-eternity-center.png`.
2. **Same core, different tint.** The five cores share the same silhouette and noise logic; distinctness comes mostly from palette, scale and ring spread. Rift changes the glow color, not the core’s physical behavior. That keeps the set cohesive but limits each act’s “this is a different state of the engine” feeling.
3. **Shards and runes are the weakest materials.** Shards are gold-rimmed folded polygons that more often read as gilded origami/leaves than obsidian. Ring glyphs read as dash/bar blocks or a barcode, not engraved runes; on Rift the bars clip to white. These are the parts that most reveal the procedural-kit origin.
4. **Clutter / HUD intrusion in Orbit and Rift (and the intro).** In Orbit, the ring tangle and shard cloud spill into the telemetry and timeline zones; in Rift, white ring segments overpower the core; in the intro, the upper-right shard cluster is too dense. The art needs a “clean zone” discipline around UI and focal point.

References: `shots/desktop-act1-genesis.png` … `shots/desktop-act5-eternity.png`, all center crops in `crops/`.

---

## 3. HUD, UI, telemetry, timeline, caption, cursor — **8.0 / 10**

![Desktop Orbit with HUD](shots/desktop-act3-orbit.png)

![Deck crop (Orbit)](crops/deck.png)

**What works**

- **System coherence.** 60px margins align brand, hero, deck and timeline at 1440. Thin 1px rules, amber accents, tracked mono micro-labels, serif italic act titles and serif telemetry numerals form one consistent “instrument” language. Per-act accent variables visibly retint the sigil, kicker, progress fills, gauges and spotlight spectrum.
- **Telemetry card.** The big serif numeral (`9,640 K`, 46px) gives a clear anchor; gauges and spectrum are tidy and legible in isolation. Crop `crops/act3-orbit-telemetry.png` shows the card is clean on its own.
- **Timeline.** Five equal columns with act name, live elapsed/total time only on the active act, full gold track for past acts and partial fill for the active one. It reads immediately, works in five states, and adapts to a compact portrait bar on mobile.
- **Caption.** Elegant: accent rule + 8px tracked label + 28.8px italic serif quote on a gradient/blurred scrim. At 1440 it measures 506×79px and sits 63.6px above the timeline; on mobile 14px above timeline and on landscape 12.5px above. No clipping, no font overflow, no timeline collision. The copy is fully readable and the panel doesn’t obscure the core.
- **Custom cursor.** `desktop-cursor-hover-control.png` shows the 56px hover ring tracking the MANIFESTO control with amber border and a faint fill; the neutral 34px ring + 4px dot is unobtrusive. It feels premium without slowing down reading. (Mobile correctly uses no custom cursor.)
- **Manifesto (desktop).** Top view has a strong editorial hierarchy: large serif headline with gradient italic word, readable lead, 2-column blocks, key-cap grid, stats band, brand-colored 4th stat. `shots/desktop-manifesto-top.png` is clean. Bottom scroll (`shots/desktop-manifesto-bottom.png`) only clips the headline as expected for scrolling; the panel itself scrolls correctly.

**Why 8/10 — the concrete defects**

### 3.1 Microtype is below the legibility floor

Computed against flat `#03050a` (i.e. best case — no bright 3D behind, no translucent glass beneath):

| Token / element | Size | Opacity → composite | Contrast on `#03050a` | Verdict |
|---|---:|---|---:|---|
| `.micro` / `--faint` | 8.5px | 0.40 | **3.40:1** | Fails 4.5:1; too small to be decorative-only |
| `.eyebrow-right` | 8.5px | 0.38 | **3.15:1** | Nearly disappears |
| `.intro-note` (desktop / phone) | 8px / **6.8px** | 0.43 | **3.78:1** | Worst offender on phone |
| `.spec span` (desktop / phone) | 7.5px / **6.5px** | 0.40 | **3.40:1** | Labels are effectively unreadable on phone |
| `.deck-top` hints | 8px | 0.46 | **4.18:1** | Fails AA; sits over 3D |
| `.panel-foot` | 7.5px | 0.46 | **4.18:1** | Fails AA; tiny |
| `.hero-meta` desktop / phone | 8.5px / **7px** | 0.62 | 6.99:1 on flat ink; drops over ring/shards | Contrast okay only on dark; size too small on phone |
| `.chapter-time` active | 7.5px | 0.86 accent | accent okay | Barely readable at 1440 |

And these values are the **best case**. In Orbit, Rift and Eternity, bright shards/particles sit directly behind several of these labels, lowering real-world contrast below the table numbers.

### 3.2 HUD is not protected from the 3D layer

- **Orbit deck:** `crops/deck.png` shows bright gold ring slabs and a large shard crossing behind `FIVE ACTS / ONE LIVING ENGINE` and behind the `IV Rift` / `v Eternity` columns. The existing `.edge-shade` bottom gradient (0.88 at the very bottom, starting as transparent at 66%) is not enough for Orbit’s bright lower half. Text remains just readable at 1× but looks noisy and loses authority.
- **Orbit telemetry card:** the tilted giant ring and a gold shard are clearly visible through the translucent card — notably behind the header, the 9,640 numeral area and the spectrum — because the card background is only 58%→30% opaque. Crop `crops/act3-orbit-telemetry.png` shows it in isolation; the full `shots/desktop-act3-orbit.png` shows the bleed.
- **Core marker:** the label is derived from the core’s projected bounding box bottom-right, so it frequently lands on noise: in Eternity it sits on the particle/shard jet; in Orbit it sits over ring/shard clutter; in Rift it overlaps a bright ring strip. Its translucent gradient-to-transparent background does not reliably protect it.
- **Hero meta/quote:** readable thanks to the radial scrim, but the hero meta is an 8.5px tracked line sitting on fine particle/shards in Orbit and Eternity (mobile 7px sits over a bright golden bracket in `mobile-orbit.png`).

### 3.3 Smaller issues

- **Active timestamp gap.** In the timeline, `01/26` floats at the extreme right edge of the active act’s column, leaving ≈150px of empty space between `Orbit` and its time. It reads disconnected; putting time near the label or aligning it in a dedicated right column would look more intentional.
- **Manifesto mobile (reported under mobile too):** floating sticky CLOSE pill occludes body copy on scroll; headline orphan.
- **Hero font variation:** because display serif changes per OS, the timeline names, act titles and telemetry numerals will have different widths and rhythm on Windows/macOS. On Linux/Nimbus Roman, `Genesis` fits comfortably and looks refined; on Georgia/Times the page could feel less couture.

References: `shots/desktop-act3-orbit.png`, `shots/desktop-caption-orbit.png`, `shots/desktop-manifesto-top.png`, `shots/desktop-manifesto-bottom.png`, `shots/desktop-cursor-hover-control.png`, `crops/deck.png`, `crops/topbar.png`, `crops/hero-left.png`, `crops/act*-telemetry.png`.

---

## 4. Mobile & landscape — **8.5 / 10**

### Mobile portrait 390×844

<img src="shots/mobile-intro.png" alt="Mobile intro" width="300"> <img src="shots/mobile-orbit.png" alt="Mobile Orbit" width="300"> <img src="shots/mobile-caption-orbit.png" alt="Mobile Orbit with caption" width="300">

**Strengths**

- **Portrait reframing is deliberate.** On Orbit, the engine is moved below the title block (core center ≈ (194, 465)), turning the composition into a tall poster: title stack top, sphere mid, timeline bottom. The title never fights the core. This is much better than merely shrinking the desktop layout.
- **Intro hierarchy holds.** Wordmark spans x≈23–371, two CTAs are stacked full-width (348×58 primary, 348×46 ghost), arrow disc and secondary line stay aligned. The poster feel survives.
- **Caption is the best mobile surface.** 358px wide, sits 14px above the timeline, quote wraps to two lines at 21px, label at 7px. Clean dark scrim, no collision with core or timeline.
- **No horizontal overflow**, timeline fits 358px with flex-grow on the active act; top bar holds brand + SOUND ON + MANIFESTO without overlap.
- **Engine frame is dramatic.** The core is large and centered, rings fill the width, and the bottom of the ring/scene fades gracefully into the deck area.

**Defects (why not 10)**

1. **6.5–7px copy and 32px controls.** `.intro-note` is 6.8px / 3.78:1 and overlaps the engine behind it (`shots/mobile-intro.png`, y≈598). Spec labels are 6.5px at 3.40:1. Hero meta is 7px sitting on a bright ring bracket. Top control buttons are 32px tall with 7.5px labels — below the 44px touch target guideline, with only 4px gaps. These are not stylistic luxuries at phone scale; they are illegible/untappable for many users.
2. **Intro engine collides with copy.** The planet sits directly behind the description’s lower half and CTA row; the intro-shade keeps it readable, but the description’s tonal contrast varies across lines. The tiny headphones note floats on top of bright shards.
3. **Hero meta legibility in Orbit.** `ARMILLARY ONLINE / FULL RESONANCE ◆ III / V` at 7px sits on top of a gold ring bracket and shards, with reduced contrast in `mobile-orbit.png`. It should be background-protected or moved under the title line.
4. **Mobile manifesto close button occludes copy.** See `shots/mobile-manifesto-bottom.png`: the floating CLOSE / ESC pill (position sticky, floated right) lands on top of the “Every sound is computed live…” paragraph when scrolled. Also `shots/mobile-manifesto-top.png`: headline breaks as `Nothing here` / `was` / `downloaded.` — a one-word orphan line makes the otherwise premium panel look like an unhandled wrap.

<img src="shots/mobile-manifesto-top.png" alt="Mobile manifesto top" width="300"> <img src="shots/mobile-manifesto-bottom.png" alt="Mobile manifesto bottom (close overlaps copy)" width="300">

### Landscape 844×390

<img src="shots/landscape-intro.png" alt="Landscape intro" width="620"> <img src="shots/landscape-orbit.png" alt="Landscape Orbit" width="620"> <img src="shots/landscape-caption-orbit.png" alt="Landscape Orbit with caption" width="620">

**Strengths**

- **Intro fits confidently.** Wordmark at x≈40–290, CTA pair side by side (208px + 160px wide, 64px/52px tall) with engine at right, no overlap, no scroll. Dropping the description/footer is the right call.
- **Orbit holds its composition.** Kicker + 48px Orbit at left, core ≈ (460, 170), timeline full-width at bottom (y 350–379); top bar only keeps brand + SOUND ON + MANIFESTO. No telemetry clutter.
- **Caption is clean.** 297×55px, 12.5px above the timeline, 16px quote fits one line, no clipping. This is genuinely good responsive behavior.

**Defects**

- **Voice is stripped too aggressively at this size:** quote, meta, deck hints, time values and inactive act names all disappear; only the active act name remains (`III Orbit`). It still works, but the act loses its best copy and the timeline becomes “numerals + one name”. Keeping the one-line quote (13px) under the title would fit comfortably between y≈227 and y≈350.
- At `max-height: 500px` the intro hides its headphones note and all specs, which is fine; no visual bug there.
- In landscape artistically the core is only ~100px across and the engine reads busy at 844px wide; slightly larger core/dist adjustment (e.g. 7.75 instead of 8.55) would give it more presence without touching the title.

References: `shots/mobile-intro.png`, `shots/mobile-orbit.png`, `shots/mobile-caption-orbit.png`, `shots/mobile-manifesto-top.png`, `shots/mobile-manifesto-bottom.png`, `shots/landscape-intro.png`, `shots/landscape-orbit.png`, `shots/landscape-caption-orbit.png`.

---

## 5. Originality and the “would I show friends?” factor — **9.5 / 10**

- **The “made from scratch” shock is 10/10.** Raw WebGL2 + hand-written shaders + procedural geometry + Web Audio score + formant voice synthesis, zero libraries/assets/samples, running at high quality in a browser. If a friend showed me this and said “no Three.js, no textures, no models, no samples,” I would not believe them until I viewed source. The title-card footer’s `0 BYTES` claim is backed up by the visual evidence.
- **The identity is distinct:** the Æ wordmark, the armillary-engine hero, the five-act editorial-HUD wrapper and the gold/cyan/violet/magenta progression feel like one authored product rather than a shader demo with UI pasted on. The “Oracle” transmission caption and telemetry card push it toward an instrument/artifact rather than a landing page.
- **Why 9.5, not 10:** the visual archetype — glowing orb + thick armillary rings + shattered shards + starfield + bloom + CA + micro HUD — is the established high-end WebGL/Awwwards idiom. This is a top-tier execution of a familiar cosmic-engine fantasy, not a never-seen-before visual language. The identical core behavior across acts and the repeated origami-shard silhouette are where originality flattens into palette variation. Icon status would need a signature core behavior (e.g. a core that visibly fractures, ignites, or crystallizes per act) as recognizable as the Æ wordmark.

---

## 6. Prioritized fixes

Priorities are about reaching a genuine 10/10: **P0** = blocks a 10/10 claim; **P1** = major art-direction upgrades; **P2** = polish/risk reduction.

### P0 — must fix before a 10/10 claim

| # | Issue | Concrete change (composition / color / contrast / spacing) | Acceptance check |
|---|---|---|---|
| **P0-1** | Microtype below legibility floor across HUD, intro, mobile | **Contrast:** raise `--faint` 0.40 → 0.62, `--muted` 0.64 → 0.80; deck hints 0.46 → 0.70; panel-foot 0.46 → 0.68; intro eyebrow-right 0.38 → 0.58; intro note 0.43 → 0.68. **Size:** desktop floor 9.5–10px for `.micro`/`.spec span`/`.panel-foot`/`.deck-top`, 9px for `.chapter-time` (from 7.5px); phone floor 9px for `.intro-note`/`.hero-meta`, 8.5px for `.spec span`/`.caption-label`/`.ctl` (from 6.5–7.5px). **Spacing:** on phone, `.ctl` min-height 32 → 44px; hide the headphones note under 360px if space is tight. | At worst-case 3D frame behind each label (e.g. Orbit captioned), 1:1 crop shows all text ≥9px CSS and ≥4.5:1 effective contrast. No 6.5–7px information-bearing copy. |
| **P0-2** | 3D layer invades HUD zones (Orbit deck/telemetry, core marker, intro/hero meta) | **Scrims/color:** make bottom scrim reach ~0.72 at 78% and ~0.96 by 88% (plateau, not a late ramp); raise top scrim 0.64 → 0.80. Telemetry card: `rgba(7,10,17,0.84)` + `blur(22px) saturate(1.1)` (up from 0.58→0.30 gradient). Marker label: solid-ish `rgba(4,6,12,0.82)→0.94` with `blur(8px)`, not fade-to-transparent. **Composition:** pull Orbit’s foreground ring/shard tangle out of HUD zones — lower `ringSpread` 1.00 → ~0.90, `shardScale` 1.00 → ~0.86, raise camera targetY ~0.10–0.15 or distance 8.55 → ~9.0; thin out the intro/attract right-side shard cluster. | In Orbit, the timeline text, telemetry labels and marker label sit on dark ground with no bright shard/ring segment within 24px of the glyphs. Deck region max local background luma ≤~30/255. |
| **P0-3** | Core reads as marbled planet, and behaves the same in all five acts | **Material/color:** in `CORE_FS`, replace the flat high-frequency vein field with a radial thermal ramp: near-white hot center → saturated plasma convection body → thin-film dark rim; cut vein amplitude/frequency by roughly 30%, add an inner hot core and broader soft corona. **Per-act behavior:** give each act a distinct state — I quiet cold pulse, II central ignition/flare + ring lock, III banded orbital plasma, IV torn/split lobes aligned with the vertical ring, V laminar gold-white radiance feeding the right-hand jet. Keep palettes; change form/energy. | In all five acts the brightest area of the 3D frame is the core center; a 100% crop shows a readable white-hot center and limb falloff; side-by-side thumbnails of the five cores are distinguishable by shape/energy, not just hue. |
| **P0-4** | Mobile manifesto occlusion/orphan; mobile intro note unreadable | **Manifesto spacing:** replace the floating sticky `.about-close` with an in-flow header row (eyebrow + CLOSE) or a solid sticky bar with opaque panel background so scrolling copy never passes under the pill. Mobile title: `font-size: clamp(36px, 10.6vw, 44px)` or force “Nothing here was” / *downloaded.* as two lines (no orphan `was`). **Intro:** on ≤760px move the headphones note above/below the CTAs at 9px / 0.68 opacity on a dark strip, or remove it under 430px; add a slightly stronger mid-page scrim behind the description so the engine does not sit directly under small copy. | Scrolled to any position, the close control never covers text (`mobile-manifesto-bottom.png` reproduced clean). Headline is 2 lines at 390px. Intro note is ≥9px and readable over a 1:1 crop. |

### P1 — art-direction upgrades

| # | Issue | Concrete change | Acceptance check |
|---|---|---|---|
| **P1-1** | Orbit/Rift have bright accessories hotter and noisier than the focal core | **Rift:** reduce foreground tick-block luminance/width ~25–35%, break or arc-mask the vertical ring where it crosses the core (or add depth-fade so front ring stays below core peak brightness); cut shard dispersion 0.72 → ~0.55 and add depth fog on far shards. **Orbit:** thin foreground ring tube r 0.082 → ~0.06 for the largest ring, cut shard count in the lower-right/telemetry quadrant by ~25–30%, keep a 150–200px clean halo around the core. | Thumbnail test: Rift’s core is the first read, ring second; Orbit’s core has an unbroken silhouette at 50% zoom; no bright block >150 luma inside the deck strip. |
| **P1-2** | Act I Genesis is underlit | Raise `exposure` 1.05 → ~1.14, `haloIntensity` 0.78 → ~0.90, `ringReveal` 0.72 → ~0.82, `bloom` 0.72 → ~0.78; strengthen ring-rim and glyph emission. Preserve deep void in outer frame. | Center crop mean luma from 20.2 → ~28–32, p95 from 89 → ~110–120; ≤8/255 pixels drop below ~50%; ring silhouette and core clearly readable at 1×. |
| **P1-3** | Shards read as gilded origami; runes as barcode | Darken shard albedo toward near-black obsidian, reduce gold coverage to thin edge/rim highlights (~40–50% less bright face area), vary silhouettes/scales more, add depth-of-field haze to far shards. Make ring glyphs finer and grouped (engraved stroke clusters), not chunky white bars. | At 1×, shards read as dark faceted glass with glints; ring marks read as engraved script/clusters, not UI placeholder blocks. |

### P2 — polish and robustness

| # | Issue | Concrete change |
|---|---|---|
| **P2-1** | Display serif identity shifts across OS (Nimbus Roman here; Bodoni/Didot on macOS; Times/Georgia on Windows); wordmark hairline | Either draw act titles + big telemetry numerals as inline SVG outlines (matching the wordmark, which is already rock-solid), or narrow the stack and test metrics on macOS/Windows; add `text-wrap: balance` to quotes/captions. Optionally bump wordmark stroke 2.8 → 3.0 or `.brand-word` 124 → 132px for optical parity at 1440. |
| **P2-2** | Timeline active time floats far from its label; secondary tracks faint over scene | Put active time adjacent to the name (`margin-left: 10px`) or define a fixed right-aligned time sub-column; raise inactive `.chapter` opacity 0.64 → 0.78 and track background 0.16 → 0.24 once scrim is fixed. |
| **P2-3** | Landscape discards all act voice; Orbit engine relatively small | At 844×390 keep the one-line hero quote (13px) under the title; consider a slightly closer Orbit camera (e.g. dist 7.8–8.0) for more core presence without intruding on title/timeline. |

---

## 7. Screenshot index (all under `review/visual/`)

**Desktop 1440×900 (live deployment, `?quality=high&adaptive=0&dbg=snap`)**
- `shots/desktop-intro.png` — title card, deterministic intro
- `shots/live-default-intro.png` — live default intro, no query string
- `shots/live-default-act1.png` — live default after clicking Enter (Act I), non-dim re-capture
- `shots/desktop-act1-genesis.png` — Act I, actTime pinned ~1.2–2.2 s
- `shots/desktop-act2-awakening.png` — Act II
- `shots/desktop-act3-orbit.png` — Act III
- `shots/desktop-act4-rift.png` — Act IV
- `shots/desktop-act5-eternity.png` — Act V
- `shots/desktop-caption-orbit.png` — Orbit with Oracle caption at actTime 3.3 s
- `shots/desktop-cursor.png` — custom cursor over scene
- `shots/desktop-cursor-hover-control.png` — custom cursor hover ring on MANIFESTO
- `shots/desktop-manifesto-top.png` — manifesto panel, top
- `shots/desktop-manifesto-bottom.png` — manifesto panel, scrolled to bottom

**Mobile 390×844 (touch/coarse context)**
- `shots/mobile-intro.png` — intro
- `shots/mobile-orbit.png` — Act III Orbit
- `shots/mobile-caption-orbit.png` — Orbit + caption
- `shots/mobile-manifesto-top.png` — manifesto top (orphan line)
- `shots/mobile-manifesto-bottom.png` — manifesto bottom (CLOSE pill overlaps copy)

**Landscape 844×390 (touch/coarse context)**
- `shots/landscape-intro.png`
- `shots/landscape-orbit.png`
- `shots/landscape-caption-orbit.png`

**Detail crops under `review/visual/crops/`**
- `act1-genesis-center.png`, `act2-awakening-center.png`, `act3-orbit-center.png`, `act4-rift-center.png`, `act5-eternity-center.png`, `intro-center.png`
- `act1-genesis-telemetry.png`, `act3-orbit-telemetry.png`, `act4-rift-telemetry.png`
- `topbar.png`, `deck.png`, `hero-left.png`, `intro-top.png`, `intro-foot.png`, `intro-cta.png`

**Supporting measurements**
- `capture-report.json` — states, bounding boxes, computed styles, no console errors/warnings
- `probe.json` — platform font resolution, cursor state, live-default state
- `capture.py`, `probe.py` — capture scripts (read-only against production)

---

## 8. Bottom line

**8.8 / 10 overall — NOT PASSED (threshold 10/10).**

ÆTHERION is already one of the more impressive zero-dependency browser artifacts you could put in front of someone: a genuinely authored wordmark, a confident title card, five acts with real palette/camera intent, a restrained post-processing chain and a cohesive editorial-HUD wrapper. If the question were "is this shippable and worth showing off?", the answer is an easy **yes** — `live-default-intro.png` and the five act stills hold up at 1440×900.

It is not a 10 because the details that separate "very good Awwwards nominee" from "SOTY-level, zero-flaw artifact" are visible at normal viewing distance: **microtype that falls to 6.5–8.5px and 3.1–4.2:1 contrast**, **HUD/timeline legibility breaking against Orbit/Rift’s brightest 3D**, **a marbled-noise core that stays the same character in all five acts**, and **a mobile manifesto close button that sits on top of copy while the headline orphans "was"**. Fix P0-1 through P0-4 and the P1 art-direction notes, and this has a legitimate path to 10/10.
