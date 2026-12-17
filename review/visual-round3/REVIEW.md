# ÆTHERION — Independent Visual Review, Round 3

**Reviewer:** fresh senior art director / visual critic (did not build this project)
**Date:** 2026-12-17 (UTC)
**Target:** https://aetherion.sohail-remote.top/
**Build verified:** commit `b8e2592ae8c80b7a949f77a2bd650a9450f39a1d` — live `index.html`, `css/style.css`, all `js/*.js`, `favicon.svg` and `og-cover.jpg` are byte-identical (SHA-256) to the local repo.

---

## Verdict

# NOT PASSED — Overall 9.3 / 10

A genuinely exceptional piece of from-scratch WebGL work — the strongest acts are jaw-dropping — but it is not a true 10/10 yet. There is one real mobile usability flaw, one weak first-impression composition on mobile, and a handful of visible polish issues an expert would call out.

| Category | Score |
|---|---:|
| First impression / Intro | **9.2** / 10 |
| 3D Art Direction | **9.4** / 10 |
| Materials / Lighting / Core | **9.3** / 10 |
| HUD / UI & Typography | **9.1** / 10 |
| Mobile & Landscape | **8.9** / 10 |
| Originality / Polish | **9.5** / 10 |
| **Overall** | **9.3 / 10** |

**Calibration:** 9 = very good, shippable, with noticeable flaws; 10 = genuinely exceptional, iconic, cohesive, zero noticeable flaws at normal viewing distance. Passing requires a true 10/10.

---

## Method & capture integrity

- **Own pixels only.** 25 fresh screenshots + DOM measurements, captured with Playwright Python driving `/usr/bin/google-chrome` headless on SwiftShader. I did not read or use earlier reviewer reports.
- **Full-quality stills** use `?quality=high&adaptive=0&dbg=snap` at `1440×900` DPR 1 (desktop), `390×844` DPR 2 (mobile) and `844×390` DPR 2 (landscape). Waited for `body.is-ready`, `#ui` computed opacity > 0.99, `#heroTitle` opacity > 0.985, and captions `.is-visible` + opacity > 0.95.
- **Hardware-path note (important).** SwiftShader reports a software renderer, which makes the site add `body.is-soft` — a deliberate perf fallback that hides the core marker, disables backdrop blur, and uses 0.56 render scale. To judge the intended hardware-GPU design, the primary still set masks **only** `UNMASKED_RENDERER_WEBGL` before page scripts run, so `softwareGL=false`, `renderScale=1.0`, full `1440×900` / `780×1688` canvas and the full HUD (incl. core marker) render. No production file was touched. The real, unmodified live default is captured separately at no query / no mask.
- **Active HUD in stills.** SwiftShader screenshots take 20–40 s, longer than the site's 20 s idle-dim timer. Studio stills therefore disable the idle timer so they show the active HUD; the real 20 s dim (`ui-dim`, topbar/deck 0.66, marker 0.5) was observed and looks intentional. The live-default capture was not adjusted.
- **Cursor.** On desktop, the custom cursor is parked at the bottom-left edge (tiny partial ring) for clean act stills, except the dedicated hover captures. This is a harness artefact, not a defect.
- **Health:** zero page errors, zero console errors, zero external network requests across all captures (`raw/desktop_capture.json`, `raw/mobile_landscape_capture.json`, `raw/live_default.json`).
- **Layout checks:** no horizontal page overflow at 1440 / 390 / 844; no visible text under 9.5 px; on mobile/landscape no visible clickable control under 40 px (top-bar and Manifesto controls measure 44 px; desktop top-bar controls are 35 px tall, judged acceptable for mouse use). Details in `raw/dom_audit.json` and `raw/mobile_landscape_capture.json`.
- **Not scored:** audio/score/voice quality (by brief). The Oracle is honestly presented as a stylised synthetic vocalise with captions; the Manifesto explicitly says “not a speech engine, no TTS” and the intro says “SOUND + ORACLE VOICE SYNTHESISED LIVE”. Good.

### Screenshot index

| Set | Files (under `shots/`) |
|---|---|
| Desktop intro | [desktop-intro.png](shots/desktop-intro.png) · [desktop-intro-cta-hover.png](shots/desktop-intro-cta-hover.png) |
| Live default intro (no query, no mask) | [live-default-intro.png](shots/live-default-intro.png) · [live-default-intro-cta-hover.png](shots/live-default-intro-cta-hover.png) |
| Acts I–V clean (active HUD) | [desktop-act1-genesis.png](shots/desktop-act1-genesis.png) · [desktop-act2-awakening.png](shots/desktop-act2-awakening.png) · [desktop-act3-orbit.png](shots/desktop-act3-orbit.png) · [desktop-act4-rift.png](shots/desktop-act4-rift.png) · [desktop-act5-eternity.png](shots/desktop-act5-eternity.png) |
| Acts I–V captions | [desktop-act1-genesis-caption.png](shots/desktop-act1-genesis-caption.png) · [desktop-act2-awakening-caption.png](shots/desktop-act2-awakening-caption.png) · [desktop-act3-orbit-caption.png](shots/desktop-act3-orbit-caption.png) · [desktop-act4-rift-caption.png](shots/desktop-act4-rift-caption.png) · [desktop-act5-eternity-caption.png](shots/desktop-act5-eternity-caption.png) |
| Surge | [desktop-orbit-surge.png](shots/desktop-orbit-surge.png) |
| Manifesto (desktop) | [desktop-manifesto-top.png](shots/desktop-manifesto-top.png) · [desktop-manifesto-bottom.png](shots/desktop-manifesto-bottom.png) |
| Mobile 390×844 @2x | [mobile-intro.png](shots/mobile-intro.png) · [mobile-orbit.png](shots/mobile-orbit.png) · [mobile-orbit-caption.png](shots/mobile-orbit-caption.png) · [mobile-manifesto-top.png](shots/mobile-manifesto-top.png) · [mobile-manifesto-bottom.png](shots/mobile-manifesto-bottom.png) |
| Landscape 844×390 @2x | [landscape-intro.png](shots/landscape-intro.png) · [landscape-orbit.png](shots/landscape-orbit.png) · [landscape-orbit-caption.png](shots/landscape-orbit-caption.png) |

---

## 1. First impression / Intro — 9.2

![Desktop intro](shots/desktop-intro.png)

**What lands.** The desktop title card is immediate, confident and editorial. A bespoke geometric hairline wordmark `ÆTHERION` sits opposite a real 3D hero (gold-pearl core, tilted armillary rings, particle disk, glassy debris) with the gold sigil echoing the scene. Composition is balanced: copy occupies x 60–608, the engine owns x ~650–1400, and the edge/radial shades merge them instead of splitting the page. Hierarchy is clear: wordmark (548 px wide) → gold CTA `Enter the Engine` (275×71 px) → engine → description → specs. The top eyebrow pair, CTA micro-labels and bottom spec strip are exactly the kind of typographic furniture that reads “designed”, not “demo”.

**Where it falls short.**
- **Mobile intro buries the hero.** In [mobile-intro.png](shots/mobile-intro.png) the 3D engine is almost completely hidden under the 4-line description and full-width opaque CTA stack. What should be the wow moment becomes a gold button on a mostly black screen, with a large dead zone (~150 px) between the top eyebrow and the sigil. Compare [mobile-orbit.png](shots/mobile-orbit.png), where the same scene is spectacular once the intro clears. (See P1-2.)
- **Display serif is machine-dependent.** On Linux (fc-match → `NimbusRoman-Regular.otf`) the stack falls through “Bodoni 72 / Didot / Bodoni MT / Playfair Display” to Nimbus/Times. It still reads as a classic italic, but the intended couture Didot/Bodoni contrast is absent; Linux/Android/ChromeOS users get a more generic newspaper italic. The custom SVG wordmark protects the core identity, so this is a downgrade, not a break.
- **Live-default software tier is visibly soft.** Unmodified no-query capture on this GPU-less server (`quality=soft`, renderScale 0.56, scene 806×504 upscaled) → [live-default-intro.png](shots/live-default-intro.png). It stays coherent and readable, but rings/glyphs and core detail go mushy vs the 1.0 render. Expected on hardware GPUs; noted as graceful degradation.
- **Custom cursor over the gold CTA.** [desktop-intro-cta-hover.png](shots/desktop-intro-cta-hover.png) / enlarged [crop_cta_hover_2x.png](raw/crop_cta_hover_2x.png): the difference-blended ring turns navy on gold and is clearly visible (contrast passes); however the 56 px ring + 18% difference disc sits right across the word “Engine”, slightly washing/occluding the label. Minor hover polish (P2-7).

**Landscape intro** ([landscape-intro.png](shots/landscape-intro.png)) is much better than mobile: 250 px wordmark, engine visible at right, single-row CTAs, note line, no specs/clutter; clean and cinematic.

---

## 2. 3D Art Direction across the five acts — 9.4

All five acts share a deliberate stage grammar — italic hero left, engine centre-right, telemetry right, timeline bottom — but each gets a convincing emotional register.

| Act | Clean | Caption | Reads as |
|---|---|---|---|
| I Genesis | [shot](shots/desktop-act1-genesis.png) | [shot](shots/desktop-act1-genesis-caption.png) | Cold blue-white pearl in a sparse dark armillary cage; icy, quiet, “void”. |
| II Awakening | [shot](shots/desktop-act2-awakening.png) | [shot](shots/desktop-act2-awakening-caption.png) | Teal sky + gold/amber core with a white-hot ignition flare; rings open and shatter outward. |
| III Orbit | [shot](shots/desktop-act3-orbit.png) | [shot](shots/desktop-act3-orbit-caption.png) | Purple/indigo nebula, cream-gold molten belts with cyan grooves, dominant foreground ring. |
| IV Rift | [shot](shots/desktop-act4-rift.png) | [shot](shots/desktop-act4-rift-caption.png) | Coral/magenta storm, jagged fractured core with incandescent fissure, heavy dispersion. |
| V Eternity | [shot](shots/desktop-act5-eternity.png) | [shot](shots/desktop-act5-eternity-caption.png) | Dark steel-blue sea, ordered amber dynamo, aligned halo arcs and shard swarm; calm resolution. |

![Orbit clean](shots/desktop-act3-orbit.png)

**Strengths**
- **Focal hierarchy works in every act.** Core is always the brightest, clearest object; hero title is the only element competing at 115 px; telemetry is third; caption and timeline sit in reserved dark zones. Nothing important is lost behind the ring cage except brief overlaps at the top bar, which the scrim absorbs.
- **Act III Orbit is the showpiece.** The foreground ring cuts a deliberate diagonal across the core, the belts/grooves read as layered plasma, and the shard field has real depth. It looks like a still from a title sequence, not a WebGL exercise.
- **Act V Eternity genuinely resolves the piece.** Shards align into an ordered orbit, the tick/glyph halo tightens around the core, the sea gets visible ripples/horizon, and the warm gold is balanced by cooler HUD accents. The final caption “Made of nothing. Built to be remembered.” lands.
- **Act IV Rift is bold and unmistakably different.** The jagged silhouette, coral/magenta palette, chromatic fringing and dispersed debris sell fracture without needing new geometry.
- **Captions sit cleanly over every act** (desktop 522–593 px panel, 29.5 px italic; mobile 358 px, 21 px, 2-line wrap). The blurred accent label, vertical rule and quote typography are consistent and legible.

**Critique**
- **Rift copy zone gets noisy at early act time.** In [desktop-act4-rift-caption.png](shots/desktop-act4-rift-caption.png) (t≈4 s) a fast bright streak/particle slices through the cyan/coral kicker `ACT IV — THE RIFT` and magenta shards crowd the top-centre status. Title and quote survive on the hero scrim; the kicker is the weak point. (P2-4.)
- **Shard material is the least convincing 3D element.** In Awakening and especially Rift, several large pieces read as flat pale triangles / paper “birds” (Rift top-left, huge dark chevrons) rather than dense faceted obsidian. In Orbit and Eternity they read better because grouping and lighting support them. (P2-5.)
- **Five acts share one skeleton.** Same stage layout, same spherical core, camera orbit, same particle sea. The shader/palette/dispersion changes are sufficient to distinguish them, but a critic could call it “five spectacular skins of one scene”. Not a defect for a five-act single instrument; just the ceiling on originality of the *scene structure*.
- **Eternity reads as ordered amber dynamo/halo more than “vortex”.** The ordered streams and white-hot eye are visible (see crop [crop_desktop-act5-eternity.png](raw/crop_desktop-act5-eternity.png)); the spiral arms are subtle in a still compared to Orbit’s belts. Motion presumably sells the vortex; in stills it’s the least overtly swirling core of the five.
- **Narrative mismatch (minor):** Genesis is titled “In the beginning, there was no light” / “Cold start”, yet the core is already a bright, fully formed ice pearl. It reads as cold, but not as a dark pre-ignition void.

**Surge** — [desktop-orbit-surge.png](shots/desktop-orbit-surge.png) captures the residual mid-wave state (surge 0.341 at capture because SwiftShader took 19 s; shockwave ring, halo expansion, warp/CA and core brightening are visible, and `triggerSurge`/`SHOCK_FS`/flash/warp paths are present in code). The effect is real; a peak-flash still is hard to freeze on this renderer but no fake or missing surge was found.

---

## 3. Materials / Lighting / Core — 9.3

Detail crops: [Genesis core](raw/crop_genesis_core.png) · [Awakening core](raw/crop_desktop-act2-awakening.png) · [Orbit core](raw/crop_desktop-act3-orbit.png) · [Rift core](raw/crop_desktop-act4-rift.png) · [Eternity core](raw/crop_desktop-act5-eternity.png).

- **Cold pearl Genesis:** convincing icy glass/gas-giant surface with white-blue filaments and thin-film rim; not just a palette shift. It looks like a frozen pearl, though slightly closer to a bright gas planet than a cold singularity.
- **Ignition Awakening:** the white-hot flare region, teal Fresnel edge and gold/teal nebula work; at t≈4 the hotspot flattens some swirl detail into a white blob (see caption shot), but the clean t≈12.7 still ([shot](shots/desktop-act2-awakening.png)) holds its shape. Bloom is controlled; no blown-out HUD.
- **Molten belts Orbit:** the best core material. Layered cream/gold belts, deep bronze grooves, cyan edge lines and a hot heart read as actual plasma strata rather than painted noise.
- **Fractured Rift:** jagged deformed silhouette, dark canyon and hot pink-white fissure read clearly; chromatic splitting on rings/core fits the act.
- **Ordered Eternity:** deep amber/copper body with bright laminar streaks, white-hot eye and a flowing particle band; the “vortex” swirl is subtler than expected but the ordered alignment story is clear.
- **Rings / runes:** genuinely good. Dark metal with sharp speculars, procedural glyph notch bands, dashed outer arcs, tick ring, four-point glints in Orbit. They look like engraved instrument hardware, not extruded torus primitives.
- **Sea / nebula:** purple-gold nebula in Orbit, teal energy field in Awakening, magenta cloud in Rift, dark rippled sea in Eternity. Eternity and Orbit benefit most from the horizon/reflection depth.
- **Value range / bloom:** good dark stage with bright highlights; edge/hero/caption scrims keep typography inside a safe exposure. Telemetry panel is opaque enough over every act.
- **Material deductions:** shard flatness/transparency in Awakening/Rift; Eternity’s vortex subtlety; Rift’s busy bright cloud in the upper-left copy field.

---

## 4. HUD / UI & Typography — 9.1

- **Microtype scale & legibility.** Every visible text run measures ≥ 9.5 px (DOM audit `smallText: []` on desktop/mobile/landscape). At DPR 1 on 1440 the 9.5 px mono labels and telemetry are crisp; the 2× enlargement [crop_genesis_telemetry_2x.png](raw/crop_genesis_telemetry_2x.png) shows clean spacing, consistent tabular numerals, clear hierarchy (46 px core temperature vs 9.5 px labels, three gauges, 48-bar spectrum, coords/phase footer). Text contrast on the dark panel and scrims is strong. (9.5 px is inherently small, but that is the intended instrument aesthetic and it stays readable.)
- **Telemetry.** Right panel (252×373.5 at x=1127.5, y=255.8) is well structured and changes value/colour per act. **Inconsistency:** its header is hard-coded `Æ–01 / LIVE` in every act while the core marker updates to `CORE // Æ-02…05` ([Eternity shot](shots/desktop-act5-eternity.png) shows telemetry `Æ-01` beside marker `CORE // Æ-05`). Reads as stale or ambiguous unless “Æ-01” means telemetry unit 01; labelling it `UNIT Æ-01 / LIVE` would resolve it. (P2-6.)
- **Core marker.** Thin reticle around the core with `CORE // Æ-0x` + live `AU` distance adds real instrument character. It stays clear of the telemetry panel at 1440, though its label sits only ~22 px left of the telemetry edge in some acts. **Z-order defect:** `.core-marker` has `z-index: 1` and `.caption` has no z-index, so marker arcs and labels paint **above** the caption. Visible in [crop_rift_caption_marker.png](raw/crop_rift_caption_marker.png): an orange arc crosses the caption panel right above the quote. (P2-3.)
- **Hero typography.** 115.2 px italic gradient serif with optical-size feel; kicker 10.5 px mono with rule; quote 18.1 px light sans; meta strip 9.5 px mono in a blurred dark chip. Works. In Rift, the kicker collides with a bright fast streak at t≈4 (P2-4). In every act, the title ends before the core cage; no truncation.
- **Caption.** Strong: accent label + 1 px rule + 29.5 px italic serif quote; 522–593 px wide; 54 px above deck hints. Right gradient ends at 0.28 alpha — slightly lopsided, but text stays legible in all five captured moments. Marker-over-caption is the only clutter.
- **Timeline / deck.** Five chapter columns with numeral, italic name, active time counter, 2 px progress track + glowing notch; deck hints left/centre/right. Clear, elegant, legible. Active chapter uses accent colour; completed chapters show a full track. Mobile collapses to numerals + expanded active name cleanly.
- **Top bar.** Sigil + 124 px vector wordmark + `THE IMPOSSIBLE ENGINE` left, live status centre, four compact controls right (34–35 px tall, 9.5 px mono, kbd chips). Clean, though the desktop buttons are short (mouse-only; fine).
- **Manifesto.** Excellent editorial layout on desktop ([top](shots/desktop-manifesto-top.png), [bottom](shots/desktop-manifesto-bottom.png)): 770 px right panel, 56 px headline with gold→teal italic gradient, two-column 01/02 + full-width controls, 44 px key chips, auto-tour toggle, stats row, honest fine print. Backdrop blur dims the engine almost to black; fine for reading. **On mobile** ([top](shots/mobile-manifesto-top.png), [bottom](shots/mobile-manifesto-bottom.png)) the layout is just as well typeset, but the Close button scrolls 601 px off-screen with no alternative exit. (P1-1.)
- **Custom cursor.** Difference-blended dot + ring; hover ring 56 px with 18% difference fill. Visible on dark and gold; overlaps CTA label (P2-7). Hidden on touch/coarse pointers.
- **Discovery on touch.** No gesture hint on the mobile/landscape HUD: desktop has `DRAG TO ORBIT · SCROLL TO ZOOM · CLICK TO SURGE`, but mobile hides `.deck-top`, so touch gestures are only documented inside the Manifesto. (P2-8.)

---

## 5. Mobile & Landscape — 8.9

![Mobile Orbit](shots/mobile-orbit.png)

**Mobile 390×844 @2x**
- **Orbit & Orbit caption** ([clean](shots/mobile-orbit.png), [caption](shots/mobile-orbit-caption.png)) are superb. The engine fills the lower two-thirds beneath the hero copy; the caption panel (358×98 CSS px at y=672) sits 14 px above the 46 px timeline with a gold rule, label and two-line italic quote. Header fits: brand 129 px + controls 184 px with 24 px spare; both controls are 44 px tall. No overflow, no clipped labels, no sub-9.5 px text.
- **Timeline** is a smart responsive solution: five numerals/tracks, active chapter expands to show its name (`III Orbit`), 46 px touch height, gold fill/notch. Clear.
- **Intro** is the weak point (detailed in §1 / P1-2): engine invisible behind text; empty upper band; footer specs 2×2, CTA 350×66 + skip 350×44; all readable, but the art is buried.
- **Manifesto top/bottom:** excellent reading typography and layout, with numbered sections, touch-specific controls list (DRAG/PINCH/TAP/SOUND/MANIFESTO/AUTO TOUR), auto-tour button (44 px), 2×2 stats and 11.5 px fine print. **Flaw:** panel is 390 px = full viewport (backdrop 390 px, zero clickable backdrop area), content height 1463 px vs 844 px viewport; at the bottom the Close button rect is `y = -601`, invisible. No bottom close, no swipe-to-dismiss, overscroll contained. A user at the stats/footer must scroll 619 px back up to leave. (P1-1, evidence: `raw/mobile_landscape_capture.json`, `shots/mobile-manifesto-bottom.png`.)

**Landscape 844×390 @2x**
- **Intro** ([shot](shots/landscape-intro.png)): 250 px wordmark, hidden sigil/description/footer, engine visible right, single row of 57 px tall CTAs, 9.5 px note line. Clean and well balanced. No overflow; 15 px spare under note; buttons 212.8×57.3 and 140.2×57.3.
- **Orbit** ([clean](shots/landscape-orbit.png), [caption](shots/landscape-orbit-caption.png)): full-bleed engine, hero left at 46.8 px title, no telemetry/marker/hints, timeline 44 px tall at bottom, caption 299×59.3 at y=264.8–324 with 11 px gap above the timeline. Touch controls (Sound 44 px, Manifesto 44 px) remain. Reads like a proper landscape mode, not a squeezed desktop.
- **No small tap targets / overflow / clipped text** at either size (audits clean). Note: landscape Manifesto was not separately captured (not requested); it shares the same `.about-panel` CSS and is likely to have the same non-sticky Close issue at 390 px height.

---

## 6. Motion / interaction / reduced motion — (not separately scored; feeds Originality/Polish)

- **Surge:** Space / click / tap / double-click reset; `triggerSurge` adds wave ring, flash, warp, halo, CA and audio surge; captured mid-wave in [desktop-orbit-surge.png](shots/desktop-orbit-surge.png). Hover ticks, click sfx, vibration on touch (12 ms) present.
- **Act transitions:** `setAct` cross-damps 25 mood scalars (mood/camera snap for stills; 1.55/1.15 damping live), replays hero copy with staggered rise/blur animation (`heroRise`, `heroTitleIn`), updates accent CSS vars, timeline, caption, title, spectrum palette; `applyActUI` verified live (`heroTitle` = Genesis after real click). Auto-tour advances acts on duration unless reduced motion; manual act jump pauses auto-tour with toast.
- **Hover / cursor / buttons:** CTA lift + sheen + arrow slide, ghost button accent border, top-bar buttons accent hover, chapter hover opacity, custom cursor ring `is-hover`/`is-down`, focus-visible outlines, `kbd` shortcuts. Manifesto opens/closes with slide+fade, focus trap, inert background, Esc; verified open state via real click.
- **Reduced motion:** live probe with `reduced_motion='reduce'` returned `{autoTour:false, reducedMotion:true, introTitleAnim:'0.01s', heroSwapBtnBefore:'none', uiTransition:'0.01s'}`; code also zeroes camera drift/dolly and snaps damping. Properly handled.
- **Drag / wheel / pinch / touch:** pointer drag yaw/pitch with inertia, wheel zoom clamp 0.56–1.56, two-finger pinch, short tap = surge, double-click = reset. Not separately exercised via synthetic drag in this review; code paths read clean and consistent with the live click/act switching.
- **Minor:** no first-run touch gesture hint on the main HUD (P2-8). Audio sync/voice not evaluated by brief.

---

## 7. Originality / “would I show friends?” — 9.5

Yes — this is the kind of piece you send to friends with “this is raw WebGL2, no Three.js, no textures, no models, no samples”. The armillary-engine-on-a-sea with engraved dark-metal rings, procedural glyphs, 150 shards, twin particle braid and a formant Oracle is a coherent authored art direction, not a shader demo. It avoids the usual Three.js portfolio look (no glassy cards, no default OrbitControls, no stock typography grid) and the HUD/editorial copy system turns it into an *instrument/artifact*. Familiar genre tropes (cosmic orb, sci-fi reticle, italic serif titles) are executed with real taste and unusual cohesion.

It loses the last half-point for the five-acts-one-skeleton repetition, flat shard moments, Rift copy-zone clutter, marker-over-caption z-order, and the mobile issues above — polish/craft rather than concept.

---

## Prioritized fix list

### P0 — blocking
None. Every core flow works, no crashes, no layout overflow, no unreadable essential text.

### P1 — fix before calling this 10/10

| # | Fix | Where / how | Evidence |
|---|---|---|---|
| **P1-1** | **Mobile Manifesto loses its only close control after scroll.** | `css/style.css`: make `.about-top` sticky inside `.about-panel` (`position: sticky; top: 0; z-index: 5; padding-block: 12px; background: linear-gradient(180deg, rgba(8,10,18,.98), rgba(8,10,18,.88)); backdrop-filter: blur(12px)`) with safe-area top, or add a persistent bottom-right floating Close / swipe-down-to-close. Keep the 44 px target. Also consider `history.pushState`/Escape-equivalent back handling. | [mobile-manifesto-bottom.png](shots/mobile-manifesto-bottom.png); `manifesto_mobile_bottom`: scrollH 1463 / clientH 844, `closeRect.y = -601`, `closeVisible=false`, `backdropW = panelW = 390`. Desktop bottom loses Close too but keeps backdrop + Esc. |
| **P1-2** | **Mobile intro buries the 3D hero.** | `css/style.css` ≤760 px: lighten `.intro-shade` over the engine band (currently 0.60–0.66 alpha mid stops) and reduce the dead upper gap; `js/main.js` `updateCamera`: give `attract` a portrait-specific target/dist so the core + rings sit in a clear band (e.g. above the CTA or between description and footer) instead of behind the CTA stack. Validate on 390×844 and 360×800. Acceptance: core/rings clearly readable in the first mobile frame without hurting copy contrast. | [mobile-intro.png](shots/mobile-intro.png) vs [mobile-orbit.png](shots/mobile-orbit.png); `.intro-center` spans y=148–622 while the engine is dimmed/covered behind desc/actions. |

### P2 — visible polish an expert will notice

| # | Fix | Where / how | Evidence |
|---|---|---|---|
| **P2-3** | **Core-marker arcs paint over the Oracle caption.** | `css/style.css`: `.caption { z-index: 2; }` (above `.core-marker` at 1), and optionally fade/hide marker while caption is visible (`body:has(.caption.is-visible) .core-marker { opacity:.45 }`) or add class toggle in `updateCaptions`. | [desktop-act4-rift-caption.png](shots/desktop-act4-rift-caption.png) + [crop_rift_caption_marker.png](raw/crop_rift_caption_marker.png): orange marker arc crosses the caption panel above the quote. |
| **P2-4** | **Rift kicker and top-centre status collide with bright fast streaks at t≈4 s.** | Strengthen `.hero::before` scrim and add a dark text-shadow / local scrim to `.hero-kicker`; in `acts.js` Rift mood lower `nebC` / streak brightness in the left third or reduce `palA` streak alpha near the copy zone. Also add slight top-centre scrim behind `.top-status`. | [desktop-act4-rift-caption.png](shots/desktop-act4-rift-caption.png): bright streak crosses `ACT IV — THE RIFT`; compare clean t≈12.7. |
| **P2-5** | **Obsidian shards read as flat pale paper triangles in Awakening/Rift.** | `SHARD_FS` in `js/shaders.js`: darken interior/base, remove/lighten low-alpha pale faces, sharpen thin Fresnel edge highlight, increase facet-normal contrast; bias shard seeds/scales so huge low-elevation chevrons near the camera are rarer. Target: they read as dense black glass with specular edges, not translucent cutouts. | [desktop-act4-rift.png](shots/desktop-act4-rift.png) top-left chevrons; [desktop-act2-awakening.png](shots/desktop-act2-awakening.png) left flakes; compare better grouping in [desktop-act5-eternity.png](shots/desktop-act5-eternity.png). |
| **P2-6** | **Telemetry header hard-codes `Æ-01 / LIVE` in every act while the marker updates `CORE // Æ-02…05`.** | `index.html` (`.panel-code`) + `applyActUI` in `js/main.js`: either update to `UNIT Æ-01 / LIVE` (clear unit id) or set per-act code. | Eternity: telemetry `Æ-01 / LIVE`, marker `CORE // Æ-05`; same in all five act stills. |
| **P2-7** | **Hover cursor ring + 18% difference disc overlaps/veils the CTA label.** | `css/style.css`: for `.cursor-ring.is-hover` over light surfaces use a 44–46 px outline-only ring (`background: transparent`) or drop fill alpha to ≤.06; keep white dot. Contrast is fine — this is purely overlap. | [desktop-intro-cta-hover.png](shots/desktop-intro-cta-hover.png) + [crop_cta_hover_2x.png](raw/crop_cta_hover_2x.png). |
| **P2-8** | **No touch gesture hint on the HUD; hints live only in the Manifesto.** | `index.html` / mobile CSS: show a transient 9.5 px line above the timeline for the first ~6 s after first entry on touch (`DRAG TO ORBIT · PINCH TO ZOOM · TAP TO SURGE`), auto-dismiss; keep Manifesto list. | [mobile-orbit.png](shots/mobile-orbit.png) / [landscape-orbit.png](shots/landscape-orbit.png) hide `.deck-top`; touch list appears only after opening Manifesto ([mobile-manifesto-top.png](shots/mobile-manifesto-top.png)). |
| **P2-9 (optional)** | **Software-renderer default looks visibly soft.** | If software fallback matters for demos/CI, raise `soft.base` 0.56 → ~0.66 + light sharpening, or add a small `LITE RENDER` indicator; otherwise document it as fallback only. | [live-default-intro.png](shots/live-default-intro.png) (0.56 upscaled) vs [desktop-intro.png](shots/desktop-intro.png). |

---

## What is genuinely excellent (do not break these)

- The **Orbit, Awakening and Eternity moments** — strong enough to anchor a launch trailer or Awwwards submission on their own.
- **Cohesive identity across 3D + UI + copy**: sigil, hairline vector wordmark, mono instrument labels, italic serif titles, time-coded five-act structure, five Oracle transmissions.
- **Restraint in the HUD**: telemetry/marker/caption/timeline feel authored and optional, not dashboard clutter; accent colour shifts per act; text stays legible over the art.
- **Honest framing** of the tech and the Oracle vocalise (intro + Manifesto fine print); no fake TTS claims.
- **Accessibility/craft details**: focus trap, inert modals, aria labels/live regions, keyboard shortcuts, reduced-motion handling, 44 px touch targets, mobile-specific controls list, no external requests, zero runtime errors.
- **Originality of execution**: raw WebGL2/WebAudio, zero libraries/assets/samples — and it actually looks and feels like a finished artifact.

---

## Bottom line

**9.3 / 10 — NOT PASSED.** A true 10 is within reach and needs no concept change: fix the mobile Manifesto close, rescue the mobile intro hero, and sweep the five cheap P2s (caption z-order, Rift text scrim, shard material, telemetry code consistency, cursor-ring overlap). Re-review on real hardware GPU at 1440/390/844 after those fixes; the desktop art already sits at 9.5 territory.

*Artifacts:* screenshots `review/visual-round3/shots/*.png` (25 files); raw measurement logs `review/visual-round3/raw/*.json`; capture scripts `review/visual-round3/scripts/*.py`. Production files unchanged (`git status`: only `review/*-round3/` untracked).
