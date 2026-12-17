# Brief template — commissioning a from-scratch score from a DeepSeek music subagent

Fill this in before spawning. Keep the brief concrete, measured, and bounded to one module so the main agent can
integrate and judge it. Replace `<...>` placeholders.

---

## 0. Context & constraints

- Project: `<one-line product/demo description + emotional promise>`.
- Deliverable: fully procedural Web Audio module `<js/audio.js>` used by a `<WebGL2/canvas/...>` experience.
- **Hard rules:** zero external libraries/assets/samples/CDNs; no `speechSynthesis`, no TTS, no `<audio>`, no
  `fetch`/XHR; every sound and the spoken voice must be synthesized in-browser by code you write. Only edit
  `<js/audio.js>`, `<verify/audio-offline.html>`, `<verify/audio-check.py>`, and `<verify/audio/>`.
- Target: stereo 48 kHz, 60 fps-friendly, works on desktop + mobile browsers after a user gesture.

## 1. The Act Bible (mood → dials)

| Act | Name | Job / feel | Energy (1–10) | Key · chords | Groove | Signature timbre | Must NOT have |
|---|---|---|---|---|---|---|---|
| 0 | `<Genesis>` | `<cold void>` | `<2>` | `<Dm(add9) · Bbmaj7 · Gm9 · A7sus>` | `<none / far boom>` | `<glass bells + choir pad>` | `<drums>` |
| 1 | `<Awakening>` | `<ignition>` | `<5>` | `<...>` | `<heartbeat kick>` | `<opening pad + arp>` | `<full kit>` |
| 2 | `<Orbit>` | `<hero groove>` | `<7.5>` | `<...>` | `<4-on-floor + 16th hats>` | `<delay pluck arp + lead>` | `<acid distortion>` |
| 3 | `<Rift>` | `<pressure>` | `<8.5>` | `<Dm · Bb · Gm · A7b9>` | `<syncopated kick + rolling hats>` | `<acid bass + minor arp>` | `<half-time>` |
| 4 | `<Eternity>` | `<ascension>` | `<7 (size)>` | `<Dadd9 · Gadd9 · Bm11 · Aadd9>` | `<half-time huge kick/snare>` | `<choir aah + bell cascades>` | `<same groove as Act 3>` |

Global: `<96>` BPM; tonal journey `<D minor → D major-ish at Act 4>`; shared procedural reverb + dotted-8th
ping-pong delay. Each act = its own fadeable session with seeded RNG.

Include any concrete chords/voicings, patterns, or lead phrases you want; leave room for the subagent to invent
within the act.

## 2. Public API contract (must match verbatim)

```js
export const VOICE_LINES = [
  { act: 0, text: "<exact caption 0>", start: 2.4, duration: <s>, phonemes: [...] },
  // ... 5 lines
];
export class AudioEngine {
  constructor();                         // NO AudioContext before start()
  async start(initialAct = 0);           // call inside user gesture; idempotent; creates context & begins score
  setAct(index);                         // 0..4, crossfades acts, schedules this act's VOICE_LINE at +start
  surge();                               // ~1.3 s power-up SFX in current key, bypasses music duck
  uiHover(); uiClick();                  // very quiet UI blips, no-ops before start()
  setMuted(bool); get muted;
  suspend(); resume(); dispose();
  getLevels();                           // { level, bass, mid, treble, bins: Uint8Array(48) }, zeros when paused/muted
  get act(); get started();
}
export async function renderOffline({ act=2, seconds=12, includeVoice=true, sampleRate=48000, voiceOnly=false, voiceDry=false });
export function bufferToWav(audioBuffer); // 16-bit PCM stereo WAV ArrayBuffer
```

Main app will use exactly: `VOICE_LINES`, `new AudioEngine()`, `start(act)`, `setAct(i)`, `surge()`, `setMuted`,
`getLevels()`, `uiHover()`, `uiClick()`.

## 3. Musical requirements

- 96 BPM, 16th-note lookahead scheduler (25 ms timer / 140 ms window). Every act has distinct energy,
  instrumentation, progression, and patterns; acts evolve over 2/4/8-bar phases (no 4-second loop).
- Required sounds: detuned pads with moving low-pass, sub + filtered bass, synthesized kit per act, chord-tone
  arpeggios with ping-pong delay, bell/FM accents, optional formant choir, risers/impacts/crashes on act changes;
  shared procedural convolution reverb + delay; sidechain ducking on bass/pad at kicks; shared master chain.
- Voice: our own formant speech synthesizer (glottal source → parallel formant filters + shaped noise frication/
  bursts → HP/EQ/compressor → dry + own reverb/delay). No TTS/speechSynthesis/samples. Music ducks to ~50–60%
  while speaking. Line start 2.4 s after act start. Exact captions:
  `0: "..." · 1: "..." · 2: "..." · 3: "..." · 4: "..."`.
- Mix targets: integrated loudness `<−16…−13 LUFS>`, true peak `<−1 dBFS>`, zero clipped samples, tonal balance
  not bass-dominated (rough bands: bass 20–45%, low-mid 15–35%, mid 10–20%, high-mid 4–10%, treble 2–8%).
  Avoid clipping, sub mud, and buried voice. Put master tonal EQ **after** mixing all buses including voice.

## 4. Verification the subagent must build and run

1. `verify/audio-offline.html` exposing `window.verify.ready`, `renderBase64(opts)`, live test bridge.
2. `verify/audio-check.py` using Playwright + headless Chromium + numpy/ffmpeg that renders:
   all 5 acts (14 s, voice in mix), 5 voice-only stems, a dry voice stem, and an Act-2 no-voice comparison;
   then measures LUFS/true peak/peaks/RMS/clipping, 7-band energy, spectral centroid, onset rate, pairwise act
   distinctness, voice stems (active fraction, F0), aligned voice-in-mix correlation, and writes spectrograms +
   overview sheets + `report.json`/`summary.txt`.
3. Live AudioEngine test via real button clicks: start, idempotent start, all acts, surge, mute/unmute,
   suspend/resume, dispose, no console errors.
4. Speech intelligibility: render dry voice stems and run a blind listening/transcription pass; report recovered
   words honestly. If the voice isn't reliably intelligible, say so (do not claim "word for word").
5. Run `python3 verify/audio-check.py` to completion; fix failures; include raw numbers in your final report.

## 5. Deliverable format

Report back: files written, API summary, measured table per act (LUFS, peaks, bands, onsets), voice measurements
& intelligibility transcript, exact commands used, pitfalls/quirks, and anything the main app must know for
integration. Do not edit renderer/UI files. Do not ask questions — decide, implement, measure, iterate.

---

### Director's checklist when the subagent returns

- [ ] Run the check script yourself; read warnings and failed checks, not just "done".
- [ ] Listen (or ASR) to the dry voice stems; verify intelligibility claim.
- [ ] Inspect spectrograms: dead highs? bass mud? gaps? voice buried?
- [ ] If bass-heavy: add master tonal EQ as in `synthesis-cookbook.md`; keep voice wired through master.
- [ ] Re-render a voice-only stem after any graph edit to confirm voice is still audible.
- [ ] Check live scheduler against app clock (captions use wall time).
- [ ] Update README/manifesto claims to match verified facts.
