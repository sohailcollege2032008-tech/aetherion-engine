# Case study — ÆTHERION's five-act score

What was built, why it worked, and what the first pass got wrong. Numbers come from
`verify/audio/summary.txt` / `verify/audio/report.json` after the director's mix pass.

## The Act Bible

Global: **96 BPM** (beat 0.625 s, bar 2.5 s, 16th 0.15625 s), **D tonal centre**, stereo 48 kHz, shared procedural
reverb + dotted-8th ping-pong delay (delay time 0.46875 s). Every act is a separate session with a seeded RNG.
Chords are 2 bars each except Rift (1 bar each).

| | I · GENESIS | II · AWAKENING | III · ORBIT | IV · RIFT | V · ETERNITY |
|---|---|---|---|---|---|
| **Job** | cold void, tuning the ear | warmth & ignition | the hero groove | pressure, danger, closest camera | release, ascension |
| **Energy** | 2 | 5 | 7.5 | 8.5 | 7 (size > speed) |
| **Harmony** | Dm(add9) · B♭maj7♯11 · Gm9 · A7sus4(♭13), 2 bars each | Dm9 · B♭maj7 · Fmaj9 · Cadd9, 2 bars each | Dm(add9) · B♭maj7 · Fmaj9 · Cadd9, 2 bars each | Dm(add9) · B♭ · Gm · A7♭9 (1 bar each; 8-bar loop) | D(add9) · G(add9) · Bm11 · A(add9), 2 bars each |
| **Signature** | glassy FM bells + formant choir pad + far sub boom | heartbeat kick + opening warm pad + soft arp | 4-on-floor kick, 16th pluck arp with delay, lead phrases | syncopated kick, acid bass, harmonic-minor arp, risers | half-time kick/snare, vowel choir "aah", bell cascades |
| **Pad** | cutoff 430, slow 1.25 s attack, tri+saw×2, lots of reverb | cutoff 1020, opens across phases, tri+saw×2 | cutoff 1850, 3 saws, wider stereo, brighter | dark distorted saws, tension lift on A7♭9 bars | soaring bright saws + extra octave choir from phase 2 |
| **Rhythm** | none (boom every 2 bars) | heartbeat kick `0,8`-feel, ticks/hats enter later | kick 0/4/8/12, clap+snare on 4/12, 16th hats, 8th bass, 16th arps | syncopated kick (0,3,6,10,12 variants), heavier claps, rolling hats, acid 16th bass | half-time kick 0/10, big snare 8, 8th/16th bell patterns |
| **USP / colour** | void, emptiness, cold | first gold warmth after blue | gold/cyan/violet full spectrum | magenta/red, tension | white-gold/azure, relief |

Act trims stayed 1.0; all differences come from composition, arrangement and per-act synthesis settings.

## What the synth layer actually contained

- **Pads:** `playPadChord` — detuned multi-wave oscillators per chord note, low-pass filter with slow LFO and a
  per-act phase-open envelope (`openStart` → `openEnd`), long attack/release, shared reverb.
- **Choir:** `playChoirPad` — saw oscillators through 3 parallel formant band-pass filters (per-act formant sets:
  Genesis 340/720/2500; Awakening 420/820/2600; Orbit/Eternity brighter), slow attack, heavy reverb.
- **Sub:** `playSub` — sine/triangle at the chord root, long envelopes, very low mix, no reverb in dance acts.
- **Arp/pluck:** filtered saw/tri with a fast filter decay (`fdecay` ~0.1 s) and velocity accents; dotted-8th
  ping-pong delay send.
- **Bell:** FM operator with inharmonic ratio (2.005 in Genesis, etc.), decaying index, long tail, reverb+delay.
- **Lead (Orbit):** short two-oscillator detuned voice, 3–6 notes per chord, phrase rests left open.
- **Bass:** sub sine + filtered saw growl; Act 3 8th-note patterns (`BASS8_A/B/C`), Act 4 16th acid patterns with
  filter envelope, Rift waveshaper grit; sidechain-ducked by the kick.
- **Drums:** synthesized kick (pitch-swept sine + click), snare/clap (noise + tone; clap as stacked bursts),
  closed/open hats and shaker (filtered noise), toms, crashes, reverse swells, risers, sub impacts.
- **Transitions:** `setAct` fades previous dry/reverb/delay buses over ~1.25 s, starts the new session, and plays
  a short transition: sub impact + reverse swell + noise riser + crash + destination-key chimes.
- **Surge SFX:** ~1.3 s key-aware rising sweep + chime arpeggio + soft sub thump that bypasses music ducking.
- **UI sounds:** very quiet, short pitched blips; safe no-ops before `start()`.

## The v1 → director's-pass story (why iteration matters)

The first complete render from the audio subagent was structurally impressive — five real acts, a working
formant voice, spectrograms, and an offline harness — but failed four of its own acceptance checks:

| Symptom (v1) | Measurement | Root cause | Fix |
|---|---|---|---|
| Music far too bass-heavy, muddy on small speakers | Orbit: 70.8% energy in 60–160 Hz, 4.1% mid, 0.4% treble | Instrument mix summed without tonal correction; kick+sub+bass dominated master | Inserted master EQ: lowshelf −7.5 dB @115 Hz, peaking +2.4 dB @850 Hz, +4.5 dB @3.2 kHz, highshelf +5.5 dB @6.8 kHz; master gain .9→.68; glue threshold −16→−18, ratio 3→2.8 |
| Too loud vs target | LUFS −12.8…−9.9 | Same + limiter ceiling | After EQ/gain: −15.0…−13.3 LUFS, true peaks −2.8…−1.9 dBFS |
| Voice too quiet under music | Voice stem active ~-19 dB RMS; music duck only −3.35 dB | Voice gain low, music bed high, too much vocal reverb/delay | Voice input ×1.9, dry gain 1.18, EQ +3.2 dB @2.8 kHz, air shelf +2.2 dB, reverb send .34→.24, delay .13→.085; duck 0.68→0.50 (−6 dB); longer phrases (targets 4.3/3.65/4.15/4.7/5.05 s) |
| Voice line missing from test diff | Test correlation ≈ 0 | Test sliced the voice-only stem at the mix time (2.75 s) instead of its own 0.35 s offset, dropping the first 2.4 s of speech; ducking also confounds raw diff if windows are wrong | Align diff `[2.4+0.05, 2.4+dur+0.05]` with stem `[0.35+0.05, 0.35+dur+0.05]` → r = 0.983 @ 0 ms |

> **Superseded settings (Round 4 final):** the Round-1/2 master EQ (−7.5/+5.5 dB), voice EQ (+3.2/+2.2 dB),
> and 50% duck listed above were later replaced after independent reviewers showed the music-only bed was still
> bass-drowned and the voice noise-forward. Current final settings live in `SKILL.md` §7 and
> `synthesis-cookbook.md`: 30 Hz HPF, low shelf −10 dB @115, mud cut −2.5 dB @320, +1.5 dB @900, +3.5 dB @2.8k,
> high shelf +5 dB @5.2k, glue 2.0:1 / 28 ms / −14 dB; voice chain HP 115 → −2.8 dB @320 → +1.0 dB @2.5k → comp;
> duck 48% (42% Eternity) + keyed presence dip (+3.5 → −4.8 dB @2.8k) during the Oracle window.

The director's pass also caught and fixed a self-inflicted bug: when the master EQ chain was inserted, only the
music bus was connected into it, leaving `voiceDry → mix` with no path to the compressor. Music sounded, voice
was silent. A 10-second voice-only offline render exposed it immediately; rewiring `mix → EQ → glue` fixed it.
**Lesson: always keep a voice-only render test in the suite.**

## Voice design as built

- One public line per act (`VOICE_LINES`), all starting at 2.4 s.
- Phoneme plans generated from ARPAbet-like tokens: stress-marked vowels + consonants + `|`/`||` pauses; raw
  durations scaled to a per-act target (4.3, 3.65, 4.15, 4.7, 5.05 s).
- Deep pitch contour around 97→81 Hz (stressed syllables +5.5 Hz, phrase-final falls), slight monotone drift.
- Synthesizer: slottable glottal oscillator(s) → 3–4 parallel bandpass formants (F1/F2/F3 + optional F4) + shaped
  noise frication/plosive path immediately after the measurement mics; vowel-dependent relative formant gains
  (high vowels reduce F1, back vowels reduce F2) are intended to improve vowel colour.
- Music is ducked to 50% while she speaks; voice has its own long reverb + ping-pong delay.
- **Honest caveat:** acoustic presence is verified (stems active, F0 90–94 Hz, +5.8 dB 250–4500 Hz lift, r .983),
  but intelligibility to a human listener is a separate gate. Independent listening passes on the dry stems
  reported inconsistent word recognition. The skill's rule: do not claim “pronounces word for word” unless blind
  listeners/ASR recover the words reliably. If improving formants/consonants doesn't get there, either keep the
  voice wordless and let captions carry the meaning, or bring in a genuinely intelligible from-scratch speech
  method and re-test.

## Reusable creative choices from this score

1. **One key world, lifted at the end** (D minor → D major-ish) gave the finale goosebumps without needing a new
   sound palette.
2. **Same tempo, different groove DNA** kept transitions seamless while each act felt like its own track.
3. **A choir pad in Acts I, II, V** (not in III/IV) made the finale feel like a return, not a repeat.
4. **The hero groove arrives at Act III**, after a full act of ignition — paying off the intro's promise.
5. **Act IV gets closer and meaner**, Act V gets wider and slower. Camera closeness and rhythmic density moved
   together.
6. **Non-chord tones are prepared**: 7ths and 9ths live in pads/arps, while bass stays on roots — richness
   without mud.
7. **Short-term hooks inside long-term evolution**: 2-bar chord rhythm + 16th pluck pattern + phase-based layer
   adds.
