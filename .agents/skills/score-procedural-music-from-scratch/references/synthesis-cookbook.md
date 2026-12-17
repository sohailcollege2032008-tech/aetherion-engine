# Synthesis cookbook — Web Audio starting points

All recipes are pure Web Audio (oscillators, noise buffers, biquads, wave shapers, gains, convolution). Values are
starting points; tune by act energy and verify by measurement.

## Core helpers

```js
const gainNode = (ctx, v = 1) => { const g = ctx.createGain(); g.gain.value = v; return g; };
const biquad = (ctx, type, freq, q = 0.7, gainDb = 0) => {
  const f = ctx.createBiquadFilter(); f.type = type; f.frequency.value = freq; f.Q.value = q;
  if (gainDb) f.gain.value = gainDb; return f;
};
// Exponential-ish envelope: hold at t, linear/exp ramp down over decay, then stop.
```

Use a seeded RNG (`mulberry32`) for any random choices so offline renders stay reproducible.

## Instruments

### Kick
```
osc: sine; gain env: 0.0001 → peak (0.9) in 2 ms → exp to 0.0001 over decay (0.3–0.45 s)
frequency: f0 170 Hz → exponentialRampToValueAtTime(f1 46 Hz, t + 0.055)
click: 6–10 ms noise burst through bandpass 2.8–3.2 kHz, gain 0.25–0.35 → highpass 1.5 kHz
```
Variants: heartbeat (lower f0, softer click, shorter), half-time (longer decay 0.55–0.7 s, gain 0.95, lowpassed tail).

### Snare / clap
```
body: triangle 185 Hz + triangle 330 Hz, short decay 70–110 ms, gain 0.25
noise: white noise → bandpass 1900–2200 Hz (Q 0.7) + highpass 800 Hz → decay 120–180 ms
clap: 3–4 bursts of bandpassed noise (1.1–1.6 kHz) at t, +10 ms, +20 ms, +30 ms, last one longer (180 ms)
```
Send snare/clap to music reverb (0.12–0.2 linear).

### Hats / shaker / ticks
```
noise → highpass 7000–8500 Hz → gain decay 0.025–0.06 s (closed) / 0.14–0.22 s (open)
velocities: accent off-beats; 16th patterns with 3–5 velocity levels
```

### Bass / sub
```
sub: sine at root (e.g. D2 = 73.4 Hz or D1 = 36.7 Hz), gain 0.3–0.55, attack 0.01, decay 0.2–0.4, sustain 0.55, release 0.1
growl: sawtooth at root ×0.5 or same octave → lowpass (cutoff 350–900 Hz, Q 2–4) with filter env:
       cutoff = base + envAmt * exp(-(t - t0)/fdecay) ; envelope on gain ~0.35
grit (Act IV): tanh waveshaper after lowpass, mild oversampling
sidechain: route both through a bassDuck gain; at each kick, dip to ~0.45–0.55 and recover over 0.2 s
```

### Pad chord
```
per note: 3 oscillators (triangle + saw + saw) detuned [-7, 0, +7] cents, panned [-0.6, 0, +0.6]
sum → lowpass (cutoff per act, Q 0.8–1.9) → gain envelope: attack 0.4–1.25 s, sustain, release 1–2 s
slow LFO (0.05–0.1 Hz, depth 100–260 Hz) on filter cutoff; open cutoff across phases (e.g. ×0.84 → ×1.10)
gain per note scaled by register; send to reverb (0.3–0.5)
```

### Pluck / arp
```
osc: sawtooth or triangle (+ optional square an octave up, -12 dB) at chord-tone MIDI
filter: lowpass cutoff 1400–2200, Q 2.5–3.5; cutoff exp-decay to base over 0.08–0.14 s
amp env: attack 0.003 s, decay 0.12–0.22 s, sustain 0.0–0.15, release 0.12 s
velocity: 0.65–1.0 from pattern accents; send reverb 0.16–0.24, delay 0.28–0.34
```

### FM bell
```
carrier sine at MIDI f; modulator sine at f * ratio (1.4–3.5 inharmonic), modIndex decaying 1.4 → 0.02 over 0.5 s
amp env: 2–4 ms attack, exp decay 1.6–2.6 s; low mix (gain 0.05–0.12), reverb 0.55–0.65, delay 0.25–0.3
```

### Formant choir pad
```
per note: 2–3 sawtooth oscillators detuned ±8 cents → 3 parallel bandpass filters
formants: [F1, F2, F3] e.g. [340, 720, 2500] or [420, 820, 2600] Hz; Q [7, 9, 10]; gains [1.0, 0.42, 0.16]
amp env: attack 1.1–1.5 s, release 1.6–2.0 s; lowpass ~2.3–2.8 kHz after sum; heavy reverb (0.58–0.65)
```

### Riser / impact / reverse swell
```
riser: noise → bandpass (400 → 3500 Hz over 1.2 s, Q 1.2) → gain 0 → 0.25 → 0; or pitched saw sweep
impact: sine 75 → 32 Hz over 0.25 s, gain 0.4 → 0 over 2.2 s; short noise click
reverse swell: noise → highpass 800 Hz → exponential gain rise from 0.0001 over 1.0 s, cut at peak
```

## Shared FX

### Procedural convolution reverb
```
makeReverbIR(ctx, seconds=3.1, decay=2.6, seed, {preDelay=0.025, early=8}):
  stereo buffer length = seconds * sr; seedable RNG
  for each channel: noise * exp(-decay * t / seconds) with a low-passed tail (mix filtered noise)
  add ~8 early reflections at 12–100 ms with alternating signs and small gains
  apply preDelay by offsetting the noise start; normalise energy (sum of squares = 1)
  ConvolverNode { normalize:false, buffer: ir }
```
Put highpass ~170 Hz and lowpass ~6–7 kHz on the return, return gain ~0.7.

### Ping-pong delay
```
input (mono) → delayL → lowpass(lp ~3.2 kHz) → panner(-0.72) → merged
                        ↘ delayR → lowpass(lp) → panner(+0.72) → merged
              delayR output → feedback (0.3–0.4) → delayL
time = dotted 8th = 3 * STEP (e.g. 0.46875 s at 96 BPM)
```

## Master chain defaults (demo)

```
music mix → HPF(30 Hz) → lowshelf(115 Hz, −10 dB) → peaking(320 Hz, Q .9, −2.5 dB) → peaking(900 Hz, Q .75, +1.5 dB)
    → peaking(2800 Hz, Q .8, +3.5 dB) → highshelf(5200 Hz, +5 dB) → preGlue ─┐
voice chain (own HPF/EQ/comp, reverb + delay returns) ────────────────────────┼→ preGlue
SFX dry + UI bus ─────────────────────────────────────────────────────────────┘
preGlue → DynamicsCompressor(threshold −14, knee 16, ratio 2.0, attack 0.028, release 0.22)
    → masterGain(0.88) → WaveShaper(soft-knee, oversample 2x) → outGain(0.86) → offlineFade(1) → Analyser(fftSize 1024) → destination
```
Notes:
- Put the Analyser **after** final output gain (post-master) so `getLevels()` reflects what the user hears.
- **Voice and SFX enter at `preGlue`, after the music EQ** — otherwise the music high-shelf boosts the Oracle's
  fricatives and the music low-shelf thins her body. Keep the music EQ on the music bus only.
- Do the balancing at the instrument level before touching this EQ: cut kick/sub/bass and pad low-mids, lift
  upper instruments (hats/plucks/leads/bells/choir) and pad cutoffs.
- Soft limiter curve: `y = tanh(drive * x) / tanh(drive)` with `drive ≈ 0.55–0.65` over x ∈ [−1, 1]; oversample.
- `renderOfflineSfx({kind:'surge'|'transition'|'hover'|'click'})` renders the production SFX graph offline for
  level/no-clipping checks.

## Voice chain (current project)

```
voiceInput(×2.25) → HP 115 Hz → peaking 320 Hz (−2.8 dB, Q .9) → peaking 2500 Hz (+1.0 dB, Q .85)
  → DynamicsCompressor(threshold −22, knee 16, ratio 2.8, attack 4 ms, release 0.14 s)
  → voiceDry(1.25) → preGlue
  → reverb send 0.24 → vocal convolver (3.9 s, decay 3.1) → HP 140 / LP 6200 → return 0.72 → preGlue
  → delay send 0.085 → ping-pong (4 * STEP, feedback 0.24, LP 2600) → return 0.5 → preGlue
```
- **Glottal source:** saw 0.64 + mellow triangle 0.66 (same pitch) + detuned saw halo 0.12 (+7 cents) + small
  sub saw 0.025 (×0.5). Pure saw through Q≈10 bandpasses sounds like a buzzy vocoder; the triangle body softens it.
- **Formants:** four parallel bandpasses, Q ≈ 5.6 / 6.8 / 8.2 / 7.0, gains 1.0 / 0.90 / 0.52 / 0.18, F4 ≈ 3500 Hz
  tracking F3. Shaped noise path: bandpass → **lowpass 4.2 kHz** → low gain, so dry energy above 2.5 kHz stays
  ≈ 6–16%. Use slow `setTargetAtTime` constants (0.02–0.07 s) for legato vowels and soft bursts.
- **Phrase pauses:** do not gate to dead silence during `|`/`||` pauses — sustain a soft hum (voice gain ≈ 0.32)
  through the same formants. It reads as continuous vocalise and prevents 300 ms SNR dips wherever the bed
  re-takes the foreground between phrases (Eternity's 300 ms SNR p10 went from −0.4 to +6 dB).
- **Ducking + keyed presence dip:** set `musicDuck` gain 1 → 0.48 (0.42 in Eternity) over 0.22 s starting 0.1 s
  before the line, hold through `duration + 0.08`, recover over 0.54 s. In parallel, sweep the music master
  peaking @ 2.8 kHz (Q .8) from +3.5 dB down to −4.8 dB during the same window and restore after (reset both in
  `_cancelVoice`). SFX bypasses all of this. Measure the actual output duck with a duck-only render: here −6.4…
  −8.6 dB; wet voice vs ducked bed is +8.2…+14.3 dB broadband, +9.8…+15.9 dB @ 250–4500 Hz, +10.2…+22.2 dB
  @ 1–4.5 kHz, p10 +6.0…+11.5 dB.
- Music-only beds measure centroids 869–1719 Hz, A-weighted treble+air 6.5–12.8%, bass+sub 13.3–29.8%,
  bass−treble RMS gap 0.4–8.9 dB.

## Formant speech notes (read before shipping claims)

- A readable classic design is a glottal source with a **rich harmonic series** (sawtooth-like) feeding parallel
  bandpass formants F1–F3 (+F4) plus a shaped noise path for fricatives and bursts.
- Compensate source rolloff: passbands above F1 need more branch gain than F1 (otherwise vowels collapse to "uh").
- Vowel-dependent relative gains matter: high vowels (IY, UW) need weaker F1; back vowels (AO, UH) weaker F2.
- Keep consonant closures/bursts audible; 20 ms bursts, 10 ms voice-bar gaps; use 60–120 ms fricatives.
- Peak/clip checks are not intelligibility checks. Always run **blind listening or ASR on dry stems** (no
  captions). If words aren't reliably recovered, call it a stylised/wordless oracle vocalise and let captions
  carry the text; never claim "word for word" without evidence.
