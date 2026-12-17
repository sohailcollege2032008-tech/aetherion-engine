---
name: score-procedural-music-from-scratch
description: "How to compose, synthesize, mix and verify an original cinematic/procedural score entirely from scratch in code (Web Audio API, zero samples, zero libraries, zero external assets) and direct a DeepSeek subagent to do the same. Use whenever you need music/SFX/a synthetic voice for a 3D demo, game, interactive site, or film cue that must feel authored rather than stock — or when the user asks how to pick a mood, stay creative under constraints, make a multi-act score evolve, mix it cleanly, or judge whether it is actually good. اقرأها قبل أي مهمة «اعمل موسيقى/ساوند من الصفر» أو «الموسيقى تبقه حلوة ومتناسبة مع الجو» أو «إزاي السب إيجنت يطلع موسيقى حلوة بدون سامبلز أو مكتبات» — خاصة لو المخرج النهائي HTML/JS خالص بدون أصول خارجية."
---

# Scoring Procedural Music From Scratch

A practical playbook for making music that sounds **composed, not generated**: a multi-act dramatic arc, real
harmony and groove, hand-built synth timbres, a clean master, and a synthesised voice — all from code, with no
samples, no sample libraries, no DAW, and no external files.

> **The core idea.** A great generative score is not a random note generator; it is **direction encoded as code**.
> The composer's job is to decide what each section *does to the listener*, then pick tempo, mode, density,
> timbre, and mix moves that achieve it, then put those decisions into a repeatable 16th-note arrangement engine
> and *measure* the result. The subagent (or you) only improvises inside that emotional architecture.

This skill was distilled from building **ÆTHERION — The Impossible Engine** (`js/audio.js`, 5 acts, 96 BPM,
pure Web Audio). Read `references/act-bible-aetherion.md` for the real case study and
`references/synthesis-cookbook.md`, `references/verification-protocol.md`, `references/brief-template.md` when
you need the concrete numbers, checks, or a copy-paste subagent brief.

---

## 1. The workflow at a glance

1. **Define the drama first, not the notes.** Write a one-page *Act Bible*: one row per movement with its job,
   energy, colour, texture, groove and what changes from the previous act.
2. **Fix a few constraints on purpose.** One global tempo (e.g. 96 BPM), one tonal home that can travel, a small
   synth-family count, one 16th-note grid, shared FX sends. Constraints create coherence and make the remaining
   choices expressive.
3. **Design harmony, groove, timbre and arrangement per act** (Sections 2–5), with one *signature element* per
   act and at least one lift/contrast at the end.
4. **Build the live engine and an offline renderer from the same code** (Section 6). If verification renders a
   different arrangement than the user hears, your tests are fiction.
5. **Mix with numbers.** Measure loudness, peaks, band balance, and voice level; master to targets
   (Section 7).
6. **Verify like a sceptic.** Offline renders, EBU R128, spectral bands, onset density, aligned voice-in-mix
   correlation, real-browser live tests, zero clipping, zero console errors (Section 8). Treat speech as the
   highest-risk part and test it with blind listeners/ASR.
7. **Have an independent reviewer judge musicality and mix** and fix the top defects before shipping.

If you are directing a subagent, write the Act Bible + API contract + synthesis recipes + verification commands
into a single brief (template in `references/brief-template.md`) and give it ownership of one file. Keep the
visual/UI integration and final mix decisions yourself.

---

## 2. Pick the mood: turn a visual/emotional arc into musical dials

Never ask "what sounds cool?" Ask "what should the listener *feel* in these 15 seconds, and how do I make that
unmistakable?"

### 2.1 Six dials for every act

| Dial | Low end | High end | What it controls |
|---|---|---|---|
| **Energy** | drone, breath, space | drive, syncopation, brightness | kick density, bass pattern, hats, filter cutoff, overall level |
| **Weight** | floating, glassy, airy | grounded, huge, subby | sub-bass amount, low chord voicings, boom/kick size, reverb length |
| **Colour** | minor, modal, suspended | major, luminous, open | chord quality, lead timbre, top-end sheen |
| **Density** | few events, long decays | busy, arpeggiated, layered | how many instruments play per bar, 16th activity, delay feedback |
| **Motion** | static pad, slow swell | propulsive pattern, rising arps | rhythmic subdivision, filter LFOs, frequency of fills |
| **Tension** | resolved, consonant | biting, unresolved | added tensions (9, 11, ♭9, sus), tritone/leading tones, distortion, noise |

Pick numeric values (0–10) for each act. If two adjacent acts have the same profile, you do not have an act —
you have a remix. Put the dials in the Act Bible.

### 2.2 A five-act dramatic shape that works for demos

This is a reusable arc for an "engine / world / product" reveal; adapt the labels, keep the contrast logic:

1. **Void (Genesis):** cold, spacious, restrained. Low drone, shimmer, sparse glassy bells, far-off boom.
   Energy 2/10 — the ear is being tuned.
2. **Ignition (Awakening):** warmth arrives. Heartbeat kick, opening pad filter, sub enters, soft arp. Energy 5/10.
3. **Flow (Orbit):** the hero groove. Full drum kit, driving bass, 16th plucks, wide pads, melodic lead.
   Energy 7.5/10 — this is the "single" of the score.
4. **Pressure (Rift):** challenge. Closest/heaviest feel, syncopated kick, acid bass, harmonic-minor tension,
   risers, aggressive percussion. Energy 8.5/10 — intensity comes from *tension*, not just loudness.
5. **Release / Transcendence (Eternity):** lift the mode (minor → parallel major / relative major), half-time
   hugeness, choir "aah", bell cascades, long reverb. Energy 7/10 with more *size* than Act 3.

**Key trick: make the final act a harmonic lift, not just a louder version of the climax.** In ÆTHERION the whole
score lives in D: D minor world (Dm(add9), B♭maj7, Fmaj9, Cadd9, Gm9, A7sus), then Eternity opens into
D(add9) – G(add9) – Bm11 – A(add9). Same root, new light.

### 2.3 Musical mood → concrete choices (quick mapping)

- **Cold / mysterious:** low sub drone, minor add9/sus chords, no drums or a far boom, glassy inharmonic bell partials,
  long reverb, narrow filter, sparse high shimmer, slow 2-bar chord rhythm.
- **Ignition / hope:** warm triangle+saw pad opening through a low-pass over 2 bars, heartbeat kick, rising
  arpeggio, first sub-bass root, gentle hats, add9/maj7 chords.
- **Heroic / confident:** 4-on-the-floor kick, clap/snare on 2 & 4, 16th hats, 8th-note octave bass, 16th
  pluck arp with ping-pong delay, wide detuned pad, short singing lead.
- **Danger / urgency:** syncopated kick, doubled/clap snare, rolling 16th hats, harmonic minor (raised 7th),
  acid filter bass, minor 2nd/♭9 colour, faster filter LFO, distortion, risers.
- **Divine / resolved:** half-time drums with a huge snare, parallel major / add9 voicings, formant choir pad,
  bell arpeggios, broad stereo, long convolution tail, warm sub under a noble bass line.

### 2.4 Creativity ritual (how to avoid generic loops)

Ask these before writing notes:

1. What is the **one unmistakable 4-bar moment** for this act? (e.g. Rift's vertical ring split = syncopated
   acid bass + minor-second stab; Eternity = half-time choir lift.)
2. What does the listener hear **first** (0–2 s), **recognise** (bar 2), and **reward** (bar 4–8)?
3. What instrument **enters** and what **leaves** at each 2-bar boundary?
4. What is the **lowest** note and what is the **highest** shimmer? Keep the middle for the ear's focus.
5. Where is the **silence or breath**? A bar with only sub + bell can hit harder than a full mix.
6. What single **motif** (3–5 notes or a rhythmic cell) returns transformed in every act?
7. Which **tone colour** is reserved for the finale so it feels earned? (Do not spend the choir/bells in Act 1.)
8. If the demo were 20 seconds shorter, what would you cut? Cut it anyway.

Good generative writing comes from **commitment to a small palette and contrast between sections**, not from
adding more layers to the same loop. Use `setAct` transitions to create a real breath: a short reverse swell,
sub drop/boom, riser, crash, and the destination key's chime.

---

## 3. Harmony & voicings

- **Write chords as data, not vibes:** a chord is `{ name, root, notes[], arp[], lead[], choir[], shimmer[], bells[] }`.
  Compute MIDI note numbers once; use them everywhere (pads, arp, bell, choir, bass root).
- **Use colour chords:** add9, maj7, m9, 6/9, sus2/sus4, 7sus4(♭13), maj7♯11. They give emotion without needing
  complex melodies.
- **Voice across 2–3 octaves and leave gaps:** e.g. root low in bass, fifth/root around octave 2–3, colour
  tones (9, 3, 7) in octave 4. Avoid stacking thirds in the low register — it turns to mud when the bass and
  kick arrive.
- **Arpeggios from chord tones, not scale noodling:** build 8–10 note arrays per chord, e.g.
  `['D4','F4','A4','C5','D5','E5','F5','A5','C6','D6']`; index them by a 16-step pattern so the pluck always
  lands on a chord colour.
- **Leads:** 3–6 notes per chord, longer note on the downbeat, short answering phrase; leave rests. Sitting in
  the chord's pentatonic/diatonic set is enough; rhythm and silence make it sing.
- **Bass:** follow chord roots; write 8th or 16th patterns (octave, fifth, octave+7th, walking approach). Keep
  the sub layer simple (root, maybe fifth/octave) and the growl layer (filtered saw) rhythmic.
- **Harmonic rhythm:** 2 bars per chord in wide/ambient acts, 1 bar per chord in pressure acts. Let the last
  act breathe again. Use one unexpected chord (relative major, ♭VI, ♭VII, secondary dominant) to create a turn.

**Voicing sanity check:** if you mute the drums and the pad+arp alone still make you feel the mood, the writing
is doing its job; if the arp is playing random scale notes, fix it before touching the mixer.

---

## 4. Rhythm, groove and arrangement

- **Fixed grid.** Pick 96 BPM (or 90/100/120) → beat = 60/BPM, 16th = beat/4, bar = 4 beats. Every pattern is a
  16-step (or 8-step) array. Deterministic seeded patterns beat unseeded `Math.random()` so renders and tests
  are reproducible.
- **Give each act a different kick DNA:**
  - heartbeat: kick on two adjacent 8ths once or twice per bar, soft, no click;
  - four-on-the-floor: steps 0, 4, 8, 12 with sidechain-style duck on the bass/pad;
  - syncopated: e.g. steps 0, 3, 6, 10, 12 with extra ghost notes and 16th hats;
  - half-time: kick on 0 and 10, huge snare on step 8, more space between.
- **Backbeat & hats:** clap/snare on steps 4 and 12 (or 8 in half-time), closed/open hats on 8ths/16ths, shaker
  or ticks for air. Add a fill/ghost variation every 2–4 bars.
- **Sidechain / ducking:** schedule a short gain dip on the bass/pad bus at each kick (or a bus-level envelope)
  so the low end pumps cleanly instead of fighting. Keep duck time ~0.2 s and depth 0.5–0.6.
- **Arrange in phases, not a loop.** Use `bar % 2`, `bar % 4`, `stage` or `phase` counters to add/remove layers,
  open the pad filter, add octave arps, swap bass variations, and change fills. A 22–26 s act should feel like
  3–4 small chapters.
- **Transitions:** on act change, fade the old session buses out over ~1.1–1.3 s while the old reverb/delay
  tails ring, start the new session with a small offset, and layer a short procedural transition (pitch-rising
  filtered noise riser + sub impact + crash + destination arp chime). Mute/cut previous voice cleanly.
- **SFX:** design a `surge()` power-up in the current key (sweep + chime arpeggio + sub thump) and quiet UI
  hover/click blips. They are part of the score's sound world.

---

## 5. Sound design: synth archetypes, no samples

Each "instrument" is a tiny, readable function. Build a reusable library (`makeSynth`, `makePad`, `makeBass`,
`makeKick`, `makeSnare`, `makeHat`, `makePluck`, `makeBell`, `makeChoir`, `makeRiser`, `makeImpact`) instead of
one-off noodling. Detailed parameter starting points are in `references/synthesis-cookbook.md`. Essentials:

- **Kick:** sine oscillator with exponential pitch drop (e.g. 170 → 46 Hz in 55 ms) + gain decay (0.3–0.4 s) +
  very short band-passed noise click. Layer a low-passed tail for half-time acts.
- **Snare / clap:** band-passed noise burst + two short triangle/sine tones (180–230 Hz body, 330–400 Hz crack);
  clap = 3–4 staggered noise bursts 8–12 ms apart. Route the snare to reverb.
- **Hats / shaker:** high-passed (6–8 kHz) noise with very short decays (15–70 ms), velocity accents on off-beats.
- **Bass:** sine/triangle sub at the root + low-passed saw "growl" with an ADSR filter envelope; add gentle
  waveshaper distortion for Rift. Keep mono under ~150 Hz.
- **Pad:** 3+ detuned oscillators per note (saw/triangle), low-pass filter moving via slow LFO + phase state,
  slow attack/release, stereo spread by panning detuned voices. Open the cutoff across bars for "bloom".
- **Pluck / arp:** triangle or saw→low-pass with fast filter decay (60–140 ms) and short amp decay; send to
  dotted-8th ping-pong delay + plate/hall reverb. Velocity variation is what makes it musical, not just 16ths.
- **FM bell:** carrier sine + modulator at an inharmonic ratio (1.4, 2.005, 2.76, 3.5), decaying modulation
  index; long release; low mix level with reverb/delay.
- **Choir pad:** detuned saws summed into 3 parallel band-pass "formant" filters (e.g. 340/720/2500 Hz, Q 7–10)
  with slow attack, feeding lush reverb. This is the "aah" layer for transcendent moments.
- **Shimmer:** high sine partials / filtered saw with slow tremolo, low gain, wide stereo.
- **Percussion extras:** toms (pitch-dropped sine), stacked claps, reverse-noise swells, sub impacts.
- **Reverb & delay (shared):** build a stereo convolution impulse at runtime (exponentially decaying noise +
  pre-delay + early reflections, normalized) and a tempo-synced ping-pong delay (e.g. dotted 8th = 3 sixteenths)
  with low-pass in the feedback loop. Sends per instrument; never put reverb on the sub.

### Why synthesis recipes work better than "just oscillators"
A raw oscillator sounds cheap because it lacks **envelope, filtering, stereo placement, and room**. Every sound
above is a small combination: source + filter + amp/filter envelope + send. That is the whole trick.

---

## 6. Engine architecture (live + offline from one code path)

Implement these principles whether you write the module yourself or direct a subagent:

- **No AudioContext before a user gesture.** Constructing the engine must be safe before `start()`. Create the
  context inside `start()` (called from a click/keydown).
- **Idempotent `start(initialAct)`**, `setAct(index)`, `surge()`, `uiHover()`, `uiClick()`, `setMuted(bool)`,
  `suspend()/resume()`, `dispose()`, and `getLevels(): { level, bass, mid, treble, bins }` (48 log-spaced bins).
  Never let an audio exception break the visual app — wrap calls.
- **Lookahead scheduler:** `setInterval(~25 ms)` schedules steps up to ~0.14 s ahead against `ctx.currentTime`.
  Keep patterns data-driven and deterministic. Never use `setTimeout` per note.
- **Act sessions:** each act is a session with its own fadeable dry/reverb/delay buses and seeded RNG; switching
  acts crossfades old buses to zero (let tails ring) and starts the new pattern clock. One shared master chain.
- **Voice scheduling:** schedule the oracle line at `actStart + 2.4 s`; duck the music bed with a gain
  automation while the line plays; cancel/reschedule smoothly on act switch.
- **Offline renderer shares the same arrangement code:** `OfflineAudioContext` + `renderOffline({act, seconds,
  includeVoice})` calls the exact same graph builder, session creator and step function as live playback. This
  is non-negotiable for trustworthy verification.
- **HUD telemetry:** `AnalyserNode` after the master (fftSize 1024, smoothing .78); smooth levels in
  `getLevels()`. When muted, return zeros, and let the UI use a synthetic envelope fallback so the HUD never
  freezes.
- **Clock discipline:** captions and auto-tour must follow wall/audio time, not a clamped visual integration
  `dt`. If frames drop to 1 fps, audio keeps playing at real time — clamped simulation time desyncs captions
  from speech. Use raw elapsed time (capped only for huge tab-hidden gaps) for the act clock.
- **Autoplay reality:** headless/desktop tests can use `--autoplay-policy=no-user-gesture-required`, but real
  browsers require the click. Design the intro CTA to call `start()` directly inside the gesture handler.

---

## 7. Mixing & mastering

### 7.1 Gain staging
- **Do not start with "club" source levels.** In ÆTHERION the first pass used kick ~0.82–0.95, bass ~0.52 with
  a 0.72 sub layer, pads 0.40–0.50 and hats only 0.045–0.076. The full-mix loudness table looked fine
  (−15…−13 LUFS, balanced bands) **only because the Oracle's frication noise supplied 93–99% of all >2 kHz
  energy during her 4–5 s line**. With the voice removed, every bed measured bass-drowned and dark
  (centroid 200–336 Hz, treble 0.0–0.3%, bass−treble RMS gap 20–54 dB).
- **Stage for the music-only bed first:** keep kick peaks ~0.20–0.45 (shorter decays for dense kicks), bass gain
  ~0.15–0.25 with sub ~0.44–0.52, pads gain ~0.24–0.34 and **high-pass them** (≈110–210 Hz) so they stop piling
  up at 160–500 Hz, sub drones ≤0.12, and lift the upper layers much more than feels natural solo: hats ×2–3,
  plucks/leads ×1.5–2, bells ×2, choir ×1.5 plus a 4th formant. Then tune by measurement, not by heritage presets.
- Put sub and kick in mono-compatible paths; keep stereo width in pads, hats, plucks and reverb returns.
- Use fixed FX returns (music reverb, ping-pong delay, voice reverb, voice delay), not per-note reverbs.

### 7.2 Master chain (default order)
```
session buses ─┐
musicDuck ─────┴─ mix ─► music HPF ─► music EQ (low shelf, mud cut, presence, air) ─┐
                                                                                      ├─► preGlue ─► glue comp ─► masterGain ─► soft limiter ─► outGain ─► fade ─► analyser
voice chain (own HPF/EQ/comp, rev + delay returns) ──────────────────────────────────┤
SFX dry + UI bus ────────────────────────────────────────────────────────────────────┘
```
- **Voice and SFX go AFTER the music EQ (`preGlue`), not into `mix`.** Routing them into `mix` makes the
  music low shelf and high shelf reshape the Oracle too; separating them lets the music get its bass cut/air
  lift while the voice keeps its own tone. The old classic bug — a parallel EQ chain leaving `voiceDry → mix`
  as a dead end — is still caught by the voice-only render test.
- **Fix tonal balance at the sources before EQ.** ÆTHERION's final master chain is mild: 30 Hz HPF, low shelf
  −10 dB @ 115 Hz, mud cut −2.5 dB @ 320 Hz, +1.5 dB @ 900 Hz, presence +3.5 dB @ 2.8 kHz, high shelf
  +5 dB @ 5.2 kHz, glue comp 2.0:1 / 28 ms attack / −14 dB threshold, master gain 0.88, soft-knee limiter,
  ceiling ≈ −1.3 dBFS. The heavy lifting was cutting kick/sub/bass and lifting hats/plucks/leads/choir/pads
  cutoffs; +7.5 dB of highshelf on a dark mix only amplifies the noise floor, it does not create missing harmonics.
- **Loudness targets for a demo:** roughly −16 to −13 LUFS integrated (after the voice enters), true peak
  ≤ −1.5 dBFS, 0 clipped samples, crest factor not crushed (10–16 dB is fine).
- **Speaker check:** listen on laptop/phone speakers at low volume. If the arp/voice disappears, the mix is all
  sub. Measure the **music-only** bed as a sanity check; never judge tonal balance from the voice-inclusive mix.

### 7.3 Voice mixing
- **Design the Oracle timbre like a voice, not a vocoder:** four parallel formant bandpasses (F1–F4) fed by a
  glottal source that includes a mellow triangle body beside the saw (pure saw through narrow Q≈9–11 resonators
  is the "bit-crushed vocoder" sound listeners complain about), lower Q≈5–8, plus a low-passed shaped-noise path
  (LP ≈4.8 kHz) for fricatives/plosives/breath. Keep dry vocal energy above 2.5 kHz **≤20–25%**; the first pass
  measured 29–55% and blind listeners heard "rhythmic bursts of static / harsh distorted static".
- **Smooth the cadence:** slower formant/amplitude `setTargetAtTime` constants (≈0.02–0.07 s), softer bursts, no
  hard gating. Rate voice/tone via the **dry** stem metrics; use blind ASR only as supporting evidence for
  intelligibility (it is unreliable on tonal balance and sometimes hallucinates words).
- **Keep the voice's own EQ modest:** 0.7× high-pass around 110 Hz, low shelf +2.5 dB @ 190 Hz for warmth, gentle
  presence +1.5 dB @ 2.6 kHz; do not stack +3.2 dB presence and +2.2 dB air on an already bright fricative mix.
- **Ducking:** duck the music bus (not SFX) to 0.48 (≈−6.4 dB) normally and 0.45 in the finale; the glue
  compressor recovers ~0.3–0.8 dB, so measure the **actual output reduction** on a duck-only render (target
  −4…−7 dB). Aim for voice vs ducked bed ≈ +6…+12 dB broadband and ≥+9 dB in 250–4500 Hz, and check that the
  voice is not so loud that full-mix LUFS blows past −13 LUFS.
- **Stems for margin tests:** `voiceOnly:true` puts the same line at 0.35 s, so when comparing against the mix
  window at 2.4 s, align by `0.35 + offset`. Add `duckOnly:true` (no voice, only ducking automation) so margin and
  duck depth are measured rather than inferred.

---

## 8. Verification protocol (prove it, don't vibe it)

Build an offline harness (`verify/audio-offline.html`) and a Python check script that:

1. **Runs headless Chromium** (Playwright; software GPU is fine for audio) and loads the page over local HTTP so
   ES modules work. Expose `window.verify.renderBase64(opts)` calling the real `renderOffline()`.
2. **Render the full matrix, not just the voice-in-mix clips:**
   - each act **with voice** (14 s, 48 kHz stereo) — final loudness/peak/band table;
   - each act **music-only** (`includeVoice:false`) — **the tonal-balance gate**; compute centroid,
     A-weighted treble+air share, raw bands, time-domain brick-wall band RMS (bass 60–160 vs treble 5k–12k gap),
     bass+sub share, and share of >2 kHz energy that exists only because of the Oracle (<75%, ideally <50%);
   - each act **duck-only** (`includeVoice:false, duckOnly:true`) — measured output duck depth;
   - 5 **wet voice-only stems** (line at 0.35 s) and 5 **dry voice-only stems** (`voiceDry:true`) —
     F0, formant movement, active fraction, and dry >2.5 kHz energy share (≤25%);
   - each act **25 s music-only** (covers the full 22–26 s act) — per-bar RMS to prove builds/lifts are real
     (Awakening/Eternity should grow several dB, not sit flat);
   - **offline SFX** (5 surges, 5 transitions, hover, click) via a `renderOfflineSfx` helper — audible, unclipped.
   Analyze WAVs with numpy + ffmpeg:
   - duration, channels, sample rate, file size;
   - **EBU R128 integrated LUFS + true peak** (`ffmpeg -af ebur128`), sample peak, RMS, clipping count, DC offset;
   - **band energy split** (sub 20–60, bass 60–160, low-mid 160–500, mid 500–2k, high-mid 2k–5k, treble 5k–12k,
     air 12k–20k Hz) and spectral centroid;
   - **onset rate per second** (event density) and silence ratio;
   - pairwise act distinctness (band-profile distance, centroid delta, onset delta);
   - voice stems: active fraction, F0 median / 10–90 percentile (autocorrelation on a clean vowel window),
     spectral centroid, first/last active time.
3. **Aligned voice-in-mix check.** Mix places the line at `voice_start = 2.4 s`; the voice-only stem places it at
   `0.35 s`. Compare the 250–4500 Hz envelope of `(full − novoice)` over `[2.4+0.05, 2.4+duration+0.05]`
   with the **stem** over `[0.35+0.05, 0.35+duration+0.05]` — expect r ≥ 0.8 at ~0 lag. **Do not slice the stem
   at the mix time** (silently drops the first 2.4 s). Pre-voice residual is not bit-exact (graph summing/compressor
   state differs; ≈ −50…−112 dBFS) — use < −45 dBFS, not silence. For duck/margin, compare **wet stem vs
   duck-only bed** in the same window (broadband, 250–4500 Hz, 1–4.5 kHz, 300 ms SNR p10).
4. **Gates** (suggested): full-mix acts −20…−13 LUFS, peaks ≤ −0.8 dBFS, 0 clipped, no long silence, all acts
   distinguishable; music-only centroid ≥ ~500–900 Hz (ambient Genesis can be lower), A-weighted treble+air
   ≥ ~5% on beat acts, bass−treble RMS gap ≤ 12–15 dB, bass+sub ≤ ~30–35%; measured output duck 3–7 dB, voice
   broadband ≥ +3 dB over the ducked bed and ≥ +7 dB in 250–4500 Hz; dry voice >2.5 kHz ≤ 25% and centroid
   450–1800 Hz; 25 s acts show a real arc; offline SFX audible and unclipped.
5. **Live engine test:** click real buttons through Playwright and assert AudioContext running, non-silent
   analyser levels, all acts switch, surge audible, mute silences levels, unmute restores, suspend/resume,
   dispose safe, zero console errors. Include `AudioEngine` constructed before gesture has no AudioContext.
6. **Spectrograms:** render log-frequency spectrogram PNGs for every act and every voice stem + a combined
   overview sheet. They expose dead high end, gaps, clipping, missing voice, and band imbalance at a glance.
7. **Speech intelligibility is its own gate.** Numeric presence/correlation proves the voice is audible, not
   intelligible. Run blind listening/ASR on dry voice stems (no captions, no hints). If listeners can't recover
   the words reliably, either fix articulation or describe it honestly as a stylised/“wordless” oracle voice
   with on-screen captions. Never write "pronounces word for word" until proven.

Useful acceptance numbers from ÆTHERION after the Round-4 mix/voice rebuild (see `references/verification-protocol.md` for commands):
full mixes −16.5…−13.5 LUFS, true peaks −3.4…−1.8 dBFS, 0 clipped; **music-only beds** centroids 869–1719 Hz,
A-weighted treble+air 6.5–12.8%, bass+sub 13.3–29.8%, bass−treble RMS gap 0.4–8.9 dB; dry Oracle >2.5 kHz
5.9–16.2% (centroid 717–1189 Hz); measured output duck −6.4…−8.6 dB (42% Eternity + keyed presence dip);
voice vs ducked bed +8.2…+14.3 dB broadband, +9.8…+15.9 dB @ 250–4500 Hz, +10.2…+22.2 dB @ 1–4.5 kHz, 300 ms
SNR p10 +6.0…+11.5 dB; voice-in-mix envelope r = 0.985 @ 0 ms; 68/68 audio checks. Blind ASR still describes a
synthetic, vocoded voice — keep the “vocalise + captions” framing.

### Pitfalls that actually cost time
- Voice silent while music plays → a master EQ chain was wired only to the music bus, leaving `voiceDry → mix`
  disconnected. Always include a **voice-only render test**; it catches this in seconds.
- **Bass-heavy first mix → fix it at the sources AND with EQ, not by compressing harder.** A master EQ alone
  (−7.5 dB low shelf, +5.5 dB high shelf) on club-level kick/bass/pad left the music-only bed bass-drowned;
  cutting the low sources by 4–12 dB and lifting the upper layers was what actually fixed it.
- **The voice-inclusive mix can lie about tonal balance.** A noisy vocal layer can make a bass-drowned bed's
  band table look balanced. Gate on **music-only** renders and measure how much of >2 kHz energy the Oracle
  uniquely supplies.
- **Timbre after fixing noise:** eliminating noise-percentage metrics is necessary, not sufficient. Blind
  listeners may still call a four-formant synth "robotic/vocoded"; keep claims honest ("synthetic vocalise +
  caption-carried text") and judge timbre with formant/noise-energy measurements plus listening.
- **Duck depth:** a 0.40–0.50 duck bus can measure only −4.2 dB at the output because the glue compressor
  recovers gain. Always render `duckOnly` and measure the output difference.
- `setAct` duplicate calls within ~0.12 s → avoid double-starting a transition or duplicate voice lines.
- Ducking makes `full − novoice` uncorrelated with the voice envelope if you test on the raw difference; the
  envelope still correlates once windows are aligned. Check correlation, mid-band lift, and pre-voice residual
  separately.
- Speech stems that measure “present” but cannot be transcribed are a **content** failure, not a test failure.
- If verification files run 14 s acts and take 3–4 min, run them in the background and cache results; do not
  re-run mid-edit.

---

## 9. Directing a music subagent (the quick way to get this quality)

The ÆTHERION score came from a single DeepSeek subagent given a strong brief and a tight contract. Replicate it:

1. **Give it the Act Bible and the emotional arc** (Section 2). State tempo, key journey, chord suggestions,
   signature element per act, and what each transition should feel like. Let it choose exact voicings/patterns
   within that.
2. **Give it the API contract verbatim** (`AudioEngine` methods, `VOICE_LINES`, `renderOffline`, `bufferToWav`,
   `getLevels` shape) and the file boundary (e.g. only `js/audio.js`, `verify/audio-*`). It must not touch the
   renderer.
3. **Give it the synthesis recipes & master targets** (Sections 5–7) so it doesn't rediscover basic DSP.
4. **Demand a self-verifying offline harness** in the same brief: shared graph, ebur128, spectrograms, live
   click tests, exact commands to reproduce. Require numeric evidence, not "sounds good".
5. **Forbid external assets, samples, TTS, speechSynthesis, libraries and network.** Everything synthesized.
6. **Review the result yourself.** In ÆTHERION the subagent's first pass had great material (consistent
   harmony, distinct acts, lush pads, working voice presence) but failed its own loudness/density checks and was
   bass-heavy. The director's pass fixed master EQ/gain, then tuned voice level/ducking and speech pace, then
   caught the silent-voice regression via a voice-only render. Budget for that second pass.
7. **Ask for a short report** (files, API, measured numbers, open risks). Do not accept vibes-only reports.

Copy-paste brief skeleton: `references/brief-template.md`. Case study + exact v1→v2 changes:
`references/act-bible-aetherion.md`.

---

## 10. Skill maintenance / self-check before delivering a score

- [ ] Act Bible exists; adjacent acts differ on ≥4 of the 6 dials.
- [ ] Final act has a real lift (harmony/choir/half-time/long reverb), not merely more volume.
- [ ] Every act has at least one evolving parameter across bars and one signature timbre/pattern.
- [ ] All instruments are synthesized in code; no samples, TTS, libraries, or network.
- [ ] Live engine is gesture-safe, idempotent, crossfades acts, ducks voice, exposes levels, handles mute,
      suspend/resume/dispose, and swallows audio errors without breaking visuals.
- [ ] Offline renderer shares the arrangement code and passes loudness/peak/band/voice checks.
- [ ] Captions/auto-tour follow wall-clock/audio time, not clamped visual `dt`.
- [ ] Voice intelligibility checked blind, or claims/captions adjusted honestly.
- [ ] Verification report and independent review are saved alongside the code.

**Links to bundled references**
- `references/act-bible-aetherion.md` — full case study: 5 acts, exact chord/instrument choices, v1 failures and fixes.
- `references/synthesis-cookbook.md` — copy-paste Web Audio recipes & master chain defaults.
- `references/verification-protocol.md` — exact measurements, scripts, thresholds, and bugs to avoid.
- `references/brief-template.md` — fill-in brief for a music subagent.
