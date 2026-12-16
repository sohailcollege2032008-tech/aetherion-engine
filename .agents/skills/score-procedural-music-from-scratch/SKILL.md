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
- Keep instrument dry levels moderate (e.g. pad bus around 0.4–0.5, kick ~0.8, bass ~0.5) and sum through a
  session trim into shared FX. **Headroom is cheaper than rescue.**
- Put sub and kick in mono-compatible paths; keep stereo width in pads, hats, plucks and reverb returns.
- Use 3–4 fixed FX returns (music reverb, ping-pong delay, voice reverb, voice delay), not per-note reverbs.

### 7.2 Master chain (default order)
```
session buses ─┐
musicDuck ─────┴─ mix ─► EQ (tonal balance) ─► glue compressor ─► masterGain ─► soft limiter waveshaper
                                                                        ─► outGain (ceiling) ─► offlineFade ─► analyser ─► destination
voice chain ────────────────────────────────► mix
SFX dry ────────────────────────────────────► mix
```
- **If you add an EQ chain, connect `mix` through it — not just the music bus.** A classic bug is leaving voice
  and SFX wired to a dead-end `mix` node; the music plays, the voice is silent, and only a voice-only stem test
  catches it.
- **Fix tonal balance before adding more compression.** In ÆTHERION the first render was heavily bass-heavy
  (Orbit: ~71% of energy in 60–160 Hz, only ~4% mids, ~0.4% treble). A master EQ fixed it:
  low shelf `-7.5 dB @ 115 Hz`, peaking `+2.4 dB @ 850 Hz`, presence `+4.5 dB @ 3.2 kHz`, high shelf
  `+5.5 dB @ 6.8 kHz`, master gain ~0.68, glue comp threshold −18 dB / knee 18 / ratio 2.8 / attack 14 ms /
  release 0.24 s, soft-knee limiter, final ceiling ≈ −1.3 dBFS. Result: Orbit bands 3/42/24/17/9/4.5/0.9%
  and loudness −13.9 LUFS; all acts −15.0…−13.3 LUFS, peaks < −1.8 dBFS, 0 clipping.
- **Loudness targets for a demo:** roughly −16 to −13 LUFS integrated, true peak ≤ −1 dBFS, 0 clipped samples,
  crest factor not crushed (9–15 dB is fine). Leave transient snap.
- **Speaker check:** listen on laptop/phone speakers at low volume — if the arp/voice disappears, your mix is
  all sub. Measure band percentages as a sanity check, but trust ears for musical balance.

### 7.3 Voice mixing
- Voice needs **presence** (peaking EQ ~+3 dB @ 2.5–3 kHz, high-pass 85 Hz, gentle compressor) and
  **space** (own reverb/delay sends). Keep the dry voice clearly above the music bed.
- Duck the music bed ~−4 to −6 dB while she speaks, with 0.1–0.25 s ramps; do not duck SFX dry.
- In mix tests, shoot for voice RMS ~5 dB above the ducked music bed, or roughly +5 to +8 dB mid-band lift in the
  speech window. Verify with an aligned voice-in-mix correlation (see Section 8).

---

## 8. Verification protocol (prove it, don't vibe it)

Build an offline harness (`verify/audio-offline.html`) and a Python check script that:

1. **Runs headless Chromium** (Playwright; software GPU is fine for audio) and loads the page over local HTTP so
   ES modules work. Expose `window.verify.renderBase64(opts)` calling the real `renderOffline()`.
2. **Renders each act (e.g. 14 s, 48 kHz stereo, voice in mix)** plus voice-only stems (line at 0.35 s) and a
   no-voice version of Act 2. Save WAVs and analyze with numpy + ffmpeg:
   - duration, channels, sample rate, file size;
   - **EBU R128 integrated LUFS + true peak** (`ffmpeg -af ebur128`), sample peak, RMS, clipping count, DC offset;
   - **band energy split** (sub 20–60, bass 60–160, low-mid 160–500, mid 500–2k, high-mid 2k–5k, treble 5k–12k,
     air 12k–20k Hz) and spectral centroid;
   - **onset rate per second** (event density) and silence ratio;
   - pairwise act distinctness (band-profile distance, centroid delta, onset delta);
   - voice stems: active fraction, F0 median / 10–90 percentile (autocorrelation on a clean vowel window),
     spectral centroid, first/last active time.
3. **Aligned voice-in-mix check.** Mix places the line at `voice_start = 2.4 s`; the voice-only stem places it at
   `0.35 s`. Compare the **250–4500 Hz envelope** of `(full − novoice)` over `[2.4+0.05, 2.4+duration+0.05]`
   with the **stem** over `[0.35+0.05, 0.35+duration+0.05]`. You should see r ≥ 0.8 at ~0 lag. **Do not slice
   the stem at the mix time** — that was a real bug that silently dropped the first 2.4 s of speech and produced
   r≈0. Also, pre-voice residual between full and no-voice renders is not bit-exact (graph summing/compressor
   state differs; often −55 to −112 dBFS); use a threshold like < −45 dBFS rather than demanding silence, and
   don't claim bit-exact offline determinism.
4. **Loudness gates** (suggested): each act −20…−13 LUFS, peaks ≤ −0.8 dBFS, zero clipped samples, no long
   silence, all acts distinguishable; voice stems active after lead, F0 in target range.
5. **Live engine test:** click real buttons through Playwright and assert AudioContext running, non-silent
   analyser levels, all acts switch, surge audible, mute silences levels, unmute restores, suspend/resume,
   dispose safe, zero console errors. Include `AudioEngine` constructed before gesture has no AudioContext.
6. **Spectrograms:** render log-frequency spectrogram PNGs for every act and every voice stem + a combined
   overview sheet. They expose dead high end, gaps, clipping, missing voice, and band imbalance at a glance.
7. **Speech intelligibility is its own gate.** Numeric presence/correlation proves the voice is audible, not
   intelligible. Run blind listening/ASR on dry voice stems (no captions, no hints). If listeners can't recover
   the words reliably, either fix articulation or describe it honestly as a stylised/“wordless” oracle voice
   with on-screen captions. Never write "pronounces word for word" until proven.

Useful acceptance numbers from ÆTHERION after fixes (see `references/verification-protocol.md` for commands):
acts LUFS −15.0…−13.3; true peaks −2.8…−1.9 dBFS; 0 clipped; Orbit bands 3.1/41.6/24.1/17.0/8.8/4.5/0.9%;
voice-in-mix mid-band envelope r = 0.983 @ 0 ms; +5.8 dB presence lift in 250–4500 Hz; 33/33 audio checks.

### Pitfalls that actually cost time
- Voice silent while music plays → a master EQ chain was wired only to the music bus, leaving `voiceDry → mix`
  disconnected. Always include a **voice-only render test**; it catches this in seconds.
- Bass-heavy first mix → fix with tonal EQ + master gain, not by compressing harder.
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
