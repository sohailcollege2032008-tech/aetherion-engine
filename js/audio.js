/**
 * ÆTHERION — The Impossible Engine · procedural audio director, score, and formant oracle.
 *
 * Everything in this module is synthesized from first principles with the Web Audio API:
 * oscillators, noise buffers, biquad filters, waveshapers, convolution reverb, a tempo-synced
 * ping-pong delay, a per-phoneme formant vocalise synthesiser, and an offline render path that
 * shares the exact same graph and arrangement code as the live engine. No samples, no TTS,
 * no external libraries, no network requests.
 *
 * Public API
 * ----------
 *  VOICE_LINES : Array<{ act:number, text:string, start:number, duration:number, phonemes:string[] }>
 *      5 oracle transmissions, one per act. `start` is seconds after the act begins (2.4 s),
 *      `duration` is the vocalise length in seconds; `text` is the exact caption (the Oracle is
 *      a stylised synthetic formant vocalise — captions carry the words; not a speech engine).
 *
 *  class AudioEngine
 *      new AudioEngine()            Safe before any user gesture; creates no AudioContext.
 *      await start(initialAct=0)    Call from a user gesture. Creates the AudioContext/master chain
 *                                   and starts the generative score. Idempotent. Resolves true/false.
 *      setAct(index)                Switch to act 0..4 (index is clamped). Plays a short cinematic
 *                                   riser/impact/crash transition, crossfades the old act out over
 *                                   ~1.3 s, and schedules the new oracle line at start + 2.4 s.
 *                                   Safe no-op before start(); safe with invalid indices.
 *      surge()                      ~1.3 s interactive power-up: filtered saw/sine sweep + shimmy chime
 *                                   arpeggio in the current act's key + soft sub thump.
 *      uiHover() / uiClick()        Very quiet, short pitched UI blips. Safe no-ops before start.
 *      setMuted(bool) / get muted   Smooth master mute (post-compressor). getLevels() returns zeros muted.
 *      suspend() / resume()         Optional AudioContext suspend/resume helpers (async).
 *      getLevels()                  Cheap per-frame HUD data:
 *                                   { level, bass, mid, treble, bins:Uint8Array(48) }
 *                                   Smoothed 0..1 numbers + 48 log-spaced 0..255 spectrum bins.
 *                                   Returns zeros of the right shape before start / when suspended.
 *      dispose()                    Stops timers, fades voice, closes the AudioContext safely.
 *      get act() / get started()    Read-only convenience state.
 *
 *  await renderOffline({ act=2, seconds=12, includeVoice=true, sampleRate=48000 })
 *      Renders a stereo AudioBuffer with an OfflineAudioContext using the SAME graph,
 *      arrangement, synthesis, voice, and transition code. Additional verification-only options:
 *      voiceOnly=false (only the oracle line, at 0.35 s), voiceDry=false (no reverb/delay on voice).
 *
 *  bufferToWav(audioBuffer) -> ArrayBuffer
 *      Encodes any AudioBuffer as a 16-bit PCM stereo WAV.
 *
 * Musical system
 * --------------
 *  96 BPM; 16th note = 0.15625 s; bar = 2.5 s. All acts are in D (D minor world lifting to
 *  D major in Act 4 ETERNITY):
 *    0 GENESIS   — cold D-minor drone, formant choir pad, glassy sparse bells, far-off sub boom.
 *    1 AWAKENING — heartbeat kick, warm evolving pads, sub bass, soft arpeggio, airy ticks.
 *    2 ORBIT     — four-on-the-floor hero groove: kick, clap+snare, 16th hats, 8th bass, ping-pong
 *                  16th pluck arp, lush pad, bright lead accents.
 *    3 RIFT      — syncopated heavy kick, aggressive snares/claps, rolling hats, acid bass,
 *                  harmonic-minor arp, distorted dark pad, tension risers.
 *    4 ETERNITY  — half-time majestic finale in D major-ish (Dadd9–Bm11–Gadd9–Aadd9): huge
 *                  kick/snare, soaring pad + "aah" vowel choir, sparkling bells, noble bass.
 *  A 16th-note lookahead scheduler (25 ms timer, 140 ms window) triggers deterministic patterns;
 *  phases evolve continuously over 2- and 4-bar spans so 22–26 s acts keep developing.
 *
 * Mix graph
 * ---------
 *  instruments -> session dry/rev/del buses -> musicDuck (voice ducking) -> music HPF + EQ ->
 *  preGlue -> glue comp -> masterGain -> soft-knee limiter WaveShaper -> outGain (ceiling) -> Analyser -> output.
 *  Shared music reverb (procedural stereo IR) + tempo-synced ping-pong dotted-8th delay, opened up for air.
 *  Oracle voice: saw + mellow triangle glottal body (+detuned halo +sub octave) -> 4 parallel formant
 *  bandpasses (F1-F4) + low-passed shaped noise frication/breath -> HP 115 Hz -> low-shelf/presence EQ ->
 *  compressor -> dry + dedicated long vocal reverb + vocal ping-pong delay -> preGlue (bypasses music EQ).
 *  SFX/UI also enter at preGlue. Music ducks to 48% (42% in Eternity) with a keyed presence dip while she speaks.
 */

const BPM = 96;
const BEAT = 60 / BPM;
const STEP = BEAT / 4; // 16th note = 0.15625 s
const BAR = BEAT * 4; // 2.5 s
const ACT_COUNT = 5;
const DEFAULT_VOICE_START = 2.4;
const LOOKAHEAD = 0.14;
const TIMER_MS = 25;
const MASTER_OUT = 0.86; // -1.31 dBFS hardware ceiling after the soft limiter
const VOICE_DUCK = 0.48; // music bed drops to 48% (-6.4 dB) while the oracle speaks
const voiceDuckForAct = (act) => (act === 4 ? 0.42 : VOICE_DUCK); // finale sits slightly deeper under the Oracle
const TWO_PI = Math.PI * 2;

// ============================================================================
//  0. Small utilities
// ============================================================================

const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
const clampAct = (i) => {
  const n = Number(i);
  if (!Number.isFinite(n)) return 0;
  return clamp(Math.trunc(n), 0, ACT_COUNT - 1);
};
const lerp = (a, b, t) => a + (b - a) * t;

/** Deterministic 32-bit seeded PRNG (mulberry32). */
function mulberry32(seed) {
  let a = seed >>> 0;
  return function rng() {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

const NOTE_OFFSETS = { C: 0, 'C#': 1, Db: 1, D: 2, 'D#': 3, Eb: 3, E: 4, F: 5, 'F#': 6, Gb: 6, G: 7, 'G#': 8, Ab: 8, A: 9, 'A#': 10, Bb: 10, B: 11 };

/** Note name ("F#5") or MIDI number -> MIDI number. Middle C (C4) = 60. */
function midiOf(note) {
  if (typeof note === 'number') return note;
  const m = /^([A-G][#b]?)(-?\d+)$/.exec(String(note).trim());
  if (!m) throw new Error(`Invalid note name: ${note}`);
  return 12 * (parseInt(m[2], 10) + 1) + NOTE_OFFSETS[m[1]];
}
const hz = (midi) => 440 * Math.pow(2, (midi - 69) / 12);
const hzName = (note) => hz(midiOf(note));

// ============================================================================
//  1. Oracle voice: phoneme tables, caption tokens, plans
// ============================================================================

/** Vowel formant targets (F1, F2, F3 Hz) — deep male / oracle tract. */
const VOWEL_F = {
  IY: [280, 2250, 3000],
  IH: [400, 1950, 2550],
  EH: [550, 1780, 2480],
  AE: [680, 1700, 2420],
  AA: [740, 1120, 2440],
  AO: [590, 860, 2400],
  UH: [450, 1020, 2240],
  UW: [320, 870, 2240],
  AH: [640, 1190, 2390],
  AX: [500, 1480, 2500],
  ER: [490, 1350, 1680],
};

/** Diphthongs glide from their first vowel target to the second. */
const DIPHTHONGS = {
  EY: ['EH', 'IY'],
  AY: ['AA', 'IH'],
  OY: ['AO', 'IY'],
  AW: ['AA', 'UH'],
  OW: ['AO', 'UW'],
};

const VOWEL_SET = new Set(Object.keys(VOWEL_F));

/**
 * Consonant definitions.
 *  kind: ustop (voiceless stop) | vstop (voiced stop) | fric | aff (affricate) | voiced (nasal/approx)
 *  f/dur/locus/noise data drive the formant + frication scheduler below.
 */
const CONS = {
  // voiceless plosives
  P: { kind: 'ustop', dur: 0.100, closed: 0.46, burstF: 900, burstQ: 1.2, aspF: 1400, aspQ: 0.55, aspG: 0.085, locus: [250, 900, 2200] },
  T: { kind: 'ustop', dur: 0.100, closed: 0.46, burstF: 4300, burstQ: 1.35, aspF: 2100, aspQ: 0.55, aspG: 0.085, locus: [250, 1800, 2700] },
  K: { kind: 'ustop', dur: 0.105, closed: 0.48, burstF: 2400, burstQ: 1.25, aspF: 1900, aspQ: 0.55, aspG: 0.09, locus: [250, 2300, 2500] },
  // voiced plosives
  B: { kind: 'vstop', dur: 0.072, closed: 0.52, burstF: 800, burstQ: 1.1, aspF: 1100, aspQ: 0.6, aspG: 0.04, locus: [250, 900, 2200] },
  D: { kind: 'vstop', dur: 0.070, closed: 0.50, burstF: 3600, burstQ: 1.2, aspF: 1900, aspQ: 0.6, aspG: 0.04, locus: [250, 1700, 2600] },
  G: { kind: 'vstop', dur: 0.075, closed: 0.52, burstF: 2300, burstQ: 1.1, aspF: 1700, aspQ: 0.6, aspG: 0.04, locus: [250, 2200, 2450] },
  // fricatives (nf/nq = noise bandpass centre/Q, an = noise gain, av = voice gain)
  S: { kind: 'fric', dur: 0.115, nf: 5400, nq: 1.35, an: 0.19, av: 0, locus: [300, 1900, 2700] },
  Z: { kind: 'fric', dur: 0.095, nf: 5200, nq: 1.25, an: 0.12, av: 0.42, locus: [300, 1800, 2700] },
  SH: { kind: 'fric', dur: 0.120, nf: 2900, nq: 1.35, an: 0.20, av: 0, locus: [300, 1900, 2500] },
  ZH: { kind: 'fric', dur: 0.085, nf: 2800, nq: 1.25, an: 0.12, av: 0.42, locus: [300, 1900, 2500] },
  F: { kind: 'fric', dur: 0.100, nf: 4000, nq: 0.55, an: 0.09, av: 0, locus: [300, 1300, 2500] },
  V: { kind: 'fric', dur: 0.072, nf: 3700, nq: 0.55, an: 0.06, av: 0.42, locus: [300, 1300, 2500] },
  TH: { kind: 'fric', dur: 0.095, nf: 4600, nq: 0.5, an: 0.085, av: 0, locus: [300, 1500, 2600] },
  DH: { kind: 'fric', dur: 0.062, nf: 4200, nq: 0.5, an: 0.05, av: 0.50, locus: [300, 1500, 2600] },
  HH: { kind: 'fric', dur: 0.078, nf: 1500, nq: 0.45, an: 0.13, av: 0, locus: [500, 1500, 2500] },
  // affricates (closure then frication)
  CH: { kind: 'aff', dur: 0.145, closed: 0.36, nf: 3000, nq: 1.2, an: 0.19, av: 0, burstG: 0.12, locus: [250, 1900, 2600] },
  JH: { kind: 'aff', dur: 0.105, closed: 0.36, nf: 2800, nq: 1.2, an: 0.12, av: 0.42, burstG: 0.09, locus: [250, 1900, 2600] },
  // nasals and approximants (voiced, formant targets, lower amplitude)
  M: { kind: 'voiced', dur: 0.075, f: [250, 1050, 2200], av: 0.58 },
  N: { kind: 'voiced', dur: 0.075, f: [260, 1650, 2600], av: 0.58 },
  NG: { kind: 'voiced', dur: 0.078, f: [260, 2300, 2750], av: 0.55 },
  L: { kind: 'voiced', dur: 0.072, f: [350, 1150, 2700], av: 0.82 },
  R: { kind: 'voiced', dur: 0.068, f: [430, 1250, 1600], av: 0.80 },
  W: { kind: 'voiced', dur: 0.072, f: [300, 650, 2200], av: 0.76 },
  Y: { kind: 'voiced', dur: 0.068, f: [280, 2200, 3000], av: 0.80 },
};

const VOICE_SPECS = [
  {
    act: 0,
    text: 'Before the first light, there was the engine.',
    target: 4.30,
    tokens: ['B', 'IH0', 'F', 'AO1', 'R', 'DH', 'AH0', 'F', 'ER1', 'S', 'T', 'L', 'AY1', 'T', '|', 'DH', 'EH1', 'R', 'W', 'AH0', 'Z', 'DH', 'IY0', 'EH1', 'N', 'JH', 'AH0', 'N', '||'],
  },
  {
    act: 1,
    text: 'We gave it a heart of fire.',
    target: 3.65,
    tokens: ['W', 'IY1', 'G', 'EY1', 'V', 'IH1', 'T', 'AH0', 'HH', 'AA1', 'R', 'T', 'AH0', 'V', 'F', 'AY1', 'ER0', '||'],
  },
  {
    act: 2,
    text: 'Every orbit bends the shape of time.',
    target: 4.15,
    tokens: ['EH1', 'V', 'R', 'IY0', 'AO1', 'R', 'B', 'IH0', 'T', 'B', 'EH1', 'N', 'D', 'Z', 'DH', 'AH0', 'SH', 'EY1', 'P', 'AH0', 'V', 'T', 'AY1', 'M', '||'],
  },
  {
    act: 3,
    text: 'Step closer. The horizon is listening.',
    target: 4.70,
    tokens: ['S', 'T', 'EH1', 'P', 'K', 'L', 'OW1', 'S', 'ER0', '||', 'DH', 'AH0', 'HH', 'ER0', 'AY1', 'Z', 'AH0', 'N', 'IH0', 'Z', 'L', 'IH1', 'S', 'AH0', 'N', 'IH0', 'NG', '||'],
  },
  {
    act: 4,
    text: 'Made of nothing. Built to be remembered.',
    target: 5.05,
    tokens: ['M', 'EY1', 'D', 'AH0', 'V', 'N', 'AH1', 'TH', 'IH0', 'NG', '||', 'B', 'IH1', 'L', 'T', 'T', 'UW1', 'B', 'IY1', 'R', 'IH0', 'M', 'EH1', 'M', 'B', 'ER0', 'D', '||'],
  },
];

const isPauseTok = (tok) => tok === '|' || tok === '||';

function parseTok(tok) {
  if (isPauseTok(tok)) return { tok, pause: true, base: tok, stress: 0 };
  const m = /^([A-Z]+)([012])?$/.exec(tok);
  if (!m) throw new Error(`Invalid phoneme token: ${tok}`);
  return { tok, pause: false, base: m[1], stress: m[2] === undefined ? 0 : Number(m[2]) };
}

function rawTokenDur(tok) {
  if (tok === '|') return 0.26;
  if (tok === '||') return 0.38;
  const { base, stress } = parseTok(tok);
  if (DIPHTHONGS[base]) {
    const d = stress === 1 ? 0.165 : stress === 2 ? 0.115 : 0.09;
    return d + 0.06;
  }
  if (VOWEL_SET.has(base)) {
    if (base === 'ER' && stress === 0) return 0.095;
    return stress === 1 ? 0.165 : stress === 2 ? 0.115 : 0.085;
  }
  const c = CONS[base];
  if (!c) throw new Error(`Missing phoneme definition: ${base}`);
  return c.dur;
}

/** Build timing/prosody plan for one VOICE_SPECS line. */
function buildVoicePlan(spec) {
  const raw = [];
  for (let i = 0; i < spec.tokens.length; i++) {
    let d = rawTokenDur(spec.tokens[i]);
    const next = spec.tokens[i + 1];
    // phrase-final lengthening on the last word before a pause or sentence end
    if (!isPauseTok(spec.tokens[i]) && (next === undefined || isPauseTok(next))) d *= 1.3;
    raw.push(d);
  }
  const sum = raw.reduce((a, b) => a + b, 0);
  const scale = spec.durationScale || spec.target / sum;
  let t = 0;
  const items = spec.tokens.map((tok, i) => {
    const dur = raw[i] * scale;
    const item = { tok, ...parseTok(tok), t, dur, f0: 92 };
    t += dur;
    return item;
  });

  // group into phrases between pauses
  const phrases = [];
  let cur = [];
  for (const it of items) {
    if (it.pause) {
      if (cur.length) {
        phrases.push(cur);
        cur = [];
      }
    } else cur.push(it);
  }
  if (cur.length) phrases.push(cur);

  // expressive pitch contour: deep 97 Hz declination to ~81 Hz, stressed bumps, phrase-final falls
  phrases.forEach((ph, pi) => {
    const ps = ph[0].t;
    const pe = ph[ph.length - 1].t + ph[ph.length - 1].dur;
    for (let j = 0; j < ph.length; j++) {
      const it = ph[j];
      const prog = clamp((it.t - ps) / Math.max(0.25, pe - ps), 0, 1);
      let f = 97 - pi * 2.3 - 9.5 * prog;
      if (it.stress === 1) f += 5.5;
      else if (it.stress === 2) f += 2.5;
      if (j === ph.length - 1) f -= 2.8;
      it.phraseIdx = pi;
      it.phraseFirst = j === 0;
      it.phraseLast = j === ph.length - 1;
      it.f0 = clamp(f, 78, 104);
      it.progress = prog;
    }
  });

  return { items, duration: t, phrases, scale };
}

/** Build the public VOICE_LINES array (5 objects with exact captions + ARPAbet-like phonemes). */
function makeVoiceLines() {
  return VOICE_SPECS.map((spec) => ({
    act: spec.act,
    text: spec.text,
    start: DEFAULT_VOICE_START,
    duration: Number(spec.target.toFixed(3)),
    phonemes: spec.tokens.slice(),
  }));
}

export const VOICE_LINES = makeVoiceLines();
const VOICE_PLANS = VOICE_SPECS.map((spec) => buildVoicePlan(spec));
const TOK_INFO = new Map(); // cached parsed tokens for the vocalise scheduler
function infoFor(tok) {
  let info = TOK_INFO.get(tok);
  if (info) return info;
  const p = parseTok(tok);
  if (p.pause) info = { ...p, kind: 'pause' };
  else if (DIPHTHONGS[p.base]) info = { ...p, kind: 'diph', f0: VOWEL_F[DIPHTHONGS[p.base][0]], f1: VOWEL_F[DIPHTHONGS[p.base][1]] };
  else if (VOWEL_SET.has(p.base)) info = { ...p, kind: 'vowel', f: VOWEL_F[p.base] };
  else info = { ...p, kind: 'cons', def: CONS[p.base] };
  TOK_INFO.set(tok, info);
  return info;
}

// ============================================================================
//  2. Song data — 5 acts, coherent in D, each with its own harmonic world
// ============================================================================

function chord(def) {
  const c = {
    ...def,
    rootMidi: midiOf(def.root),
    noteMidis: def.notes.map(midiOf),
    arpMidis: (def.arp || def.notes).map(midiOf),
    bellMidis: (def.bells || []).map(midiOf),
    choirMidis: (def.choir || []).map(midiOf),
    shimmerMidis: (def.shimmer || []).map(midiOf),
    leadSteps: (def.lead || []).map((l) => ({ ...l, midi: midiOf(l.note) })),
  };
  return c;
}

const LEADS = {
  orbitDm: [
    { step: 0, note: 'D5', dur: 0.62, vel: 1.0 }, { step: 4, note: 'F5', dur: 0.42, vel: 0.82 },
    { step: 6, note: 'E5', dur: 0.34, vel: 0.78 }, { step: 8, note: 'D5', dur: 0.95, vel: 1.0 },
    { step: 12, note: 'A4', dur: 0.42, vel: 0.8 }, { step: 14, note: 'C5', dur: 0.34, vel: 0.82 },
  ],
  orbitBb: [
    { step: 0, note: 'F5', dur: 0.5, vel: 0.92 }, { step: 3, note: 'D5', dur: 0.42, vel: 0.82 },
    { step: 6, note: 'F5', dur: 0.34, vel: 0.8 }, { step: 8, note: 'A5', dur: 0.95, vel: 1.0 },
    { step: 11, note: 'G5', dur: 0.34, vel: 0.82 }, { step: 12, note: 'F5', dur: 0.42, vel: 0.86 },
    { step: 14, note: 'D5', dur: 0.34, vel: 0.82 },
  ],
  orbitF: [
    { step: 0, note: 'A5', dur: 0.5, vel: 0.95 }, { step: 3, note: 'C6', dur: 0.42, vel: 0.9 },
    { step: 6, note: 'A5', dur: 0.34, vel: 0.86 }, { step: 8, note: 'C6', dur: 0.95, vel: 1.0 },
    { step: 11, note: 'A5', dur: 0.34, vel: 0.86 }, { step: 12, note: 'G5', dur: 0.42, vel: 0.88 },
    { step: 14, note: 'E5', dur: 0.34, vel: 0.82 },
  ],
  orbitC: [
    { step: 0, note: 'G5', dur: 0.5, vel: 0.95 }, { step: 3, note: 'E5', dur: 0.42, vel: 0.85 },
    { step: 6, note: 'G5', dur: 0.34, vel: 0.86 }, { step: 8, note: 'C6', dur: 0.95, vel: 1.0 },
    { step: 11, note: 'B5', dur: 0.34, vel: 0.86 }, { step: 12, note: 'G5', dur: 0.42, vel: 0.88 },
    { step: 14, note: 'D5', dur: 0.34, vel: 0.82 },
  ],
  eternityD: [
    { step: 0, note: 'F#5', dur: 1.05, vel: 0.82 }, { step: 8, note: 'E5', dur: 0.55, vel: 0.72 },
    { step: 12, note: 'D5', dur: 1.05, vel: 0.86 }, { step: 24, note: 'A4', dur: 0.55, vel: 0.68 },
    { step: 28, note: 'D5', dur: 0.82, vel: 0.78 },
  ],
  eternityBm: [
    { step: 0, note: 'D5', dur: 0.92, vel: 0.78 }, { step: 6, note: 'F#5', dur: 0.55, vel: 0.74 },
    { step: 8, note: 'A5', dur: 1.1, vel: 0.9 }, { step: 20, note: 'F#5', dur: 0.55, vel: 0.74 },
    { step: 24, note: 'E5', dur: 0.55, vel: 0.7 }, { step: 28, note: 'D5', dur: 0.88, vel: 0.78 },
  ],
  eternityG: [
    { step: 0, note: 'B4', dur: 0.9, vel: 0.76 }, { step: 6, note: 'D5', dur: 0.55, vel: 0.74 },
    { step: 8, note: 'G5', dur: 1.15, vel: 0.92 }, { step: 20, note: 'F#5', dur: 0.55, vel: 0.76 },
    { step: 24, note: 'E5', dur: 0.55, vel: 0.72 }, { step: 28, note: 'D5', dur: 0.88, vel: 0.78 },
  ],
  eternityA: [
    { step: 0, note: 'E5', dur: 0.95, vel: 0.8 }, { step: 8, note: 'C#5', dur: 0.55, vel: 0.74 },
    { step: 12, note: 'E5', dur: 0.55, vel: 0.78 }, { step: 16, note: 'A5', dur: 1.15, vel: 0.92 },
    { step: 28, note: 'E5', dur: 0.6, vel: 0.74 },
  ],
};

const ACTS = [
  // --------------------------------------------------------------------------
  // ACT 0 — GENESIS (D minor, cold mysterious void)
  // --------------------------------------------------------------------------
  {
    name: 'GENESIS',
    seed: 0x1001,
    trim: 0.74,
    chordBars: 2,
    chords: [
      chord({
        name: 'Dm(add9)', root: 'D2', notes: ['D2', 'A2', 'D3', 'F3', 'A3', 'E4'],
        choir: ['D4', 'A4', 'E5'], shimmer: ['D6', 'A6', 'F6', 'E7'],
        bells: ['A5', 'E5', 'D6', 'F5', 'E6'],
      }),
      chord({
        name: 'Bbmaj7#11', root: 'Bb1', notes: ['Bb1', 'F2', 'Bb2', 'D3', 'A3', 'E4'],
        choir: ['D4', 'F4', 'A4', 'E5'], shimmer: ['D6', 'A6', 'F6', 'E7'],
        bells: ['D6', 'A5', 'F5', 'C6', 'E6'],
      }),
      chord({
        name: 'Gm9', root: 'G1', notes: ['G1', 'D2', 'G2', 'Bb2', 'F3', 'A3', 'D4'],
        choir: ['D4', 'G4', 'Bb4', 'A4'], shimmer: ['D6', 'A6', 'Bb6', 'F6'],
        bells: ['D6', 'Bb5', 'G5', 'A5', 'F6'],
      }),
      chord({
        name: 'A7sus4(b13)', root: 'A1', notes: ['A1', 'E2', 'A2', 'D3', 'G3', 'F4'],
        choir: ['E4', 'A4', 'D5', 'F5'], shimmer: ['E6', 'A6', 'D7', 'G6'],
        bells: ['E6', 'A5', 'D6', 'F5', 'G6'],
      }),
    ],
    pad: {
      hp: 110, cutoff: 700, q: 1.5, attack: 1.25, release: 1.9, waves: ['triangle', 'sawtooth', 'sawtooth'],
      detunes: [0, -7, 7], pans: [0, -0.62, 0.62], osc: 0.54, gain: 0.34, lfoRate: 0.055, lfoDepth: 110,
      rev: 0.48, openStart: 0.86, openEnd: 1.28,
    },
    choir: { formants: [380, 780, 2650, 4200], qs: [7, 9, 10, 8], weights: [1.0, 0.50, 0.30, 0.18], gain: 0.46, attack: 1.5, release: 2.0, rev: 0.62, cutoff: 6000, osc: 0.34 },
    bells: { gain: 0.24, dur: 2.3, index: 1.45, ratio: 2.01, rev: 0.56, del: 0.28 },
    boom: { gain: 0.22, f0: 74, f1: 35, pitchTime: 0.22, decay: 1.9, click: 0.05, rev: 0.45, far: true },
  },

  // --------------------------------------------------------------------------
  // ACT 1 — AWAKENING (D minor warmth: Dm9 – Bbmaj7 – Fmaj9 – Cadd9)
  // --------------------------------------------------------------------------
  {
    name: 'AWAKENING',
    seed: 0x2002,
    trim: 1.27,
    chordBars: 2,
    chords: [
      chord({
        name: 'Dm9', root: 'D2', notes: ['D2', 'A2', 'D3', 'F3', 'A3', 'C4', 'E4'],
        arp: ['D4', 'F4', 'A4', 'C5', 'E5', 'A5', 'C6', 'D6'],
      }),
      chord({
        name: 'Bbmaj7', root: 'Bb1', notes: ['Bb1', 'F2', 'Bb2', 'D3', 'F3', 'A3', 'D4'],
        arp: ['D4', 'F4', 'A4', 'Bb4', 'D5', 'F5', 'A5', 'D6'],
      }),
      chord({
        name: 'Fmaj9', root: 'F2', notes: ['F2', 'C3', 'F3', 'A3', 'C4', 'E4', 'G4'],
        arp: ['F4', 'A4', 'C5', 'E5', 'G5', 'A5', 'C6', 'E6'],
      }),
      chord({
        name: 'Cadd9', root: 'C2', notes: ['C2', 'G2', 'C3', 'E3', 'G3', 'D4', 'E4'],
        arp: ['C4', 'E4', 'G4', 'D5', 'E5', 'G5', 'C6', 'D6'],
      }),
    ],
    pad: {
      hp: 210, cutoff: 2100, q: 0.8, attack: 0.7, release: 1.4, waves: ['triangle', 'sawtooth', 'sawtooth'],
      detunes: [0, -8, 8], pans: [0, -0.58, 0.58], osc: 0.44, gain: 0.24, lfoRate: 0.07, lfoDepth: 220,
      rev: 0.34, openStart: 0.84, openEnd: 1.12,
    },
    choir: { formants: [440, 900, 2900, 4300], qs: [7, 9, 10, 8], weights: [1.0, 0.52, 0.32, 0.20], gain: 0.46, attack: 1.1, release: 1.6, rev: 0.56, cutoff: 6400, osc: 0.34 },
    arp: { gain: 0.33, cutoff: 2300, q: 2.3, fdecay: 0.13, rev: 0.25, del: 0.32 },
  },

  // --------------------------------------------------------------------------
  // ACT 2 — ORBIT (hero groove; D minor: Dm – Bb – F – C)
  // --------------------------------------------------------------------------
  {
    name: 'ORBIT',
    seed: 0x3003,
    trim: 1.0,
    chordBars: 2,
    chords: [
      chord({
        name: 'Dm(add9)', root: 'D2', notes: ['D2', 'A2', 'D3', 'F3', 'A3', 'C4', 'E4', 'A4'],
        arp: ['D4', 'F4', 'A4', 'C5', 'D5', 'E5', 'F5', 'A5', 'C6', 'D6'], lead: LEADS.orbitDm,
      }),
      chord({
        name: 'Bbmaj7', root: 'Bb1', notes: ['Bb1', 'F2', 'Bb2', 'D3', 'F3', 'A3', 'C4', 'F4'],
        arp: ['D4', 'F4', 'Bb4', 'C5', 'D5', 'F5', 'A5', 'Bb5', 'D6', 'F6'], lead: LEADS.orbitBb,
      }),
      chord({
        name: 'Fmaj9', root: 'F2', notes: ['F2', 'C3', 'F3', 'A3', 'C4', 'E4', 'G4', 'C5'],
        arp: ['F4', 'A4', 'C5', 'E5', 'F5', 'G5', 'A5', 'C6', 'E6', 'F6'], lead: LEADS.orbitF,
      }),
      chord({
        name: 'Cmaj9', root: 'C2', notes: ['C2', 'G2', 'C3', 'E3', 'G3', 'B3', 'D4', 'G4'],
        arp: ['C4', 'E4', 'G4', 'B4', 'C5', 'D5', 'E5', 'G5', 'B5', 'D6'], lead: LEADS.orbitC,
      }),
    ],
    pad: {
      hp: 170, cutoff: 2850, q: 0.76, attack: 0.38, release: 1.0, waves: ['sawtooth', 'sawtooth', 'sawtooth'],
      detunes: [-9, 0, 9], pans: [-0.65, 0, 0.65], osc: 0.38, gain: 0.27, lfoRate: 0.085, lfoDepth: 300,
      rev: 0.32, openStart: 0.86, openEnd: 1.12,
    },
    arp: { gain: 0.32, cutoff: 2400, q: 3.2, fdecay: 0.11, rev: 0.18, del: 0.34 },
    lead: { gain: 0.29, cutoff: 4400, q: 1.0, attack: 0.022, release: 0.24, detune: 7, rev: 0.3, del: 0.28 },
    kick: { gain: 0.40, f0: 175, f1: 50, pitchTime: 0.052, decay: 0.24, click: 0.34, rev: 0.025 },
    bass: { gain: 0.205, cutoff: 780, q: 3.0, envAmt: 2.2, fdecay: 0.13, sub: 0.44, saw: 0.68 },
  },

  // --------------------------------------------------------------------------
  // ACT 3 — RIFT (harmonic-minor urgency; 1-bar chords: Dm Bb Gm A7b9 Dm Bbmaj7 Gm A7b9)
  // --------------------------------------------------------------------------
  {
    name: 'RIFT',
    seed: 0x4004,
    trim: 1.0,
    chordBars: 1,
    chords: [
      chord({
        name: 'Dm(add9)', root: 'D2', notes: ['D2', 'A2', 'D3', 'F3', 'A3', 'C4', 'E4'],
        arp: ['D4', 'F4', 'A4', 'C5', 'D5', 'F5', 'A5', 'C6'],
      }),
      chord({
        name: 'Bb', root: 'Bb1', notes: ['Bb1', 'F2', 'Bb2', 'D3', 'F3', 'A3', 'D4'],
        arp: ['Bb3', 'D4', 'F4', 'A4', 'Bb4', 'D5', 'F5', 'A5'], major7: true,
      }),
      chord({
        name: 'Gm', root: 'G1', notes: ['G1', 'D2', 'G2', 'Bb2', 'D3', 'F3', 'Bb3', 'D4'],
        arp: ['G3', 'Bb3', 'D4', 'F4', 'G4', 'Bb4', 'D5', 'F5'],
      }),
      chord({
        name: 'A7b9', root: 'A1', notes: ['A1', 'E2', 'A2', 'C#3', 'E3', 'G3', 'Bb3', 'C#4'],
        arp: ['A3', 'C#4', 'E4', 'G4', 'Bb4', 'C#5', 'E5', 'G5'],
      }),
      chord({
        name: 'Dm(add9)', root: 'D2', notes: ['D2', 'A2', 'D3', 'F3', 'A3', 'C4', 'E4'],
        arp: ['D4', 'F4', 'A4', 'C5', 'D5', 'F5', 'A5', 'C6'],
      }),
      chord({
        name: 'Bbmaj7#11', root: 'Bb1', notes: ['Bb1', 'F2', 'Bb2', 'D3', 'F3', 'A3', 'E4'],
        arp: ['Bb3', 'D4', 'F4', 'A4', 'D5', 'E5', 'A5', 'D6'], major7: true,
      }),
      chord({
        name: 'Gm', root: 'G1', notes: ['G1', 'D2', 'G2', 'Bb2', 'D3', 'F3', 'Bb3', 'D4'],
        arp: ['G3', 'Bb3', 'D4', 'F4', 'G4', 'Bb4', 'D5', 'F5'],
      }),
      chord({
        name: 'A7b9', root: 'A1', notes: ['A1', 'E2', 'A2', 'C#3', 'E3', 'G3', 'Bb3', 'C#4'],
        arp: ['A3', 'C#4', 'E4', 'G4', 'Bb4', 'C#5', 'E5', 'G5'],
      }),
    ],
    pad: {
      hp: 190, cutoff: 1500, q: 1.3, attack: 0.12, release: 0.38, waves: ['sawtooth', 'square', 'sawtooth'],
      detunes: [-11, 0, 10], pans: [-0.62, 0, 0.62], osc: 0.38, gain: 0.22, lfoRate: 0.19, lfoDepth: 180,
      rev: 0.2, openStart: 0.9, openEnd: 1.1, distort: 1.7,
    },
    acid: { gain: 0.155, cutoff: 600, envAmt: 4.4, q: 10.5, drive: 2.5, fdecay: 0.085, sub: 0.24 },
    arp: { gain: 0.355, cutoff: 3050, q: 3.8, fdecay: 0.07, rev: 0.1, del: 0.22 },
  },

  // --------------------------------------------------------------------------
  // ACT 4 — ETERNITY (half-time D major-ish finale: Dadd9 – Bm11 – Gadd9 – Aadd9)
  // --------------------------------------------------------------------------
  {
    name: 'ETERNITY',
    seed: 0x5005,
    trim: 0.90,
    chordBars: 2,
    chords: [
      chord({
        name: 'Dadd9', root: 'D2', notes: ['D2', 'A2', 'D3', 'F#3', 'A3', 'D4', 'E4', 'F#4', 'A4'],
        choir: ['D4', 'F#4', 'A4', 'E5'], arp: ['D5', 'F#5', 'A5', 'D6', 'E6', 'F#6', 'A6', 'D7'], lead: LEADS.eternityD,
      }),
      chord({
        name: 'Bm11', root: 'B1', notes: ['B1', 'F#2', 'B2', 'D3', 'F#3', 'A3', 'D4', 'E4', 'F#4'],
        choir: ['B3', 'D4', 'F#4', 'A4', 'D5'], arp: ['B4', 'D5', 'F#5', 'A5', 'B5', 'D6', 'E6', 'F#6'], lead: LEADS.eternityBm,
      }),
      chord({
        name: 'Gadd9', root: 'G1', notes: ['G1', 'D2', 'G2', 'A2', 'D3', 'G3', 'B3', 'D4', 'A4'],
        choir: ['B3', 'D4', 'G4', 'B4', 'D5'], arp: ['G4', 'B4', 'D5', 'G5', 'A5', 'B5', 'D6', 'G6'], lead: LEADS.eternityG,
      }),
      chord({
        name: 'Aadd9', root: 'A1', notes: ['A1', 'E2', 'A2', 'B2', 'E3', 'A3', 'C#4', 'E4', 'A4'],
        choir: ['C#4', 'E4', 'A4', 'B4', 'E5'], arp: ['A4', 'B4', 'C#5', 'E5', 'A5', 'B5', 'C#6', 'E6'], lead: LEADS.eternityA,
      }),
    ],
    pad: {
      hp: 150, cutoff: 3400, q: 0.7, attack: 0.7, release: 1.65, waves: ['sawtooth', 'sawtooth', 'sawtooth'],
      detunes: [-10, 0, 10], pans: [-0.66, 0, 0.66], osc: 0.40, gain: 0.28, lfoRate: 0.065, lfoDepth: 360,
      rev: 0.4, openStart: 0.86, openEnd: 1.14,
    },
    choir: {
      formants: [780, 1220, 3100, 4600], qs: [8, 10, 11, 8], weights: [1.0, 0.62, 0.42, 0.46],
      gain: 0.62, attack: 0.72, release: 1.45, rev: 0.54, cutoff: 8200, osc: 0.36,
    },
    lead: { gain: 0.31, cutoff: 4700, q: 0.85, attack: 0.09, release: 0.32, detune: 10, rev: 0.4, del: 0.24 },
  },
];

// ============================================================================
//  3. DSP helpers, session graph, procedural reverb + delay
// ============================================================================

function gainNode(ctx, value = 1) {
  const g = ctx.createGain();
  g.gain.value = value;
  return g;
}

function biquad(ctx, type, freq, q = 0.7, gainDb = 0) {
  const f = ctx.createBiquadFilter();
  f.type = type;
  f.frequency.value = freq;
  f.Q.value = q;
  if (gainDb) f.gain.value = gainDb;
  return f;
}

function stPanner(ctx, pan = 0) {
  const p = ctx.createStereoPanner();
  p.pan.value = clamp(pan, -1, 1);
  return p;
}

/** Cancel scheduled automation at `t` and hold the current value (with fallback). */
function holdParam(param, t) {
  if (typeof param.cancelAndHoldAtTime === 'function') {
    try {
      param.cancelAndHoldAtTime(t);
      return;
    } catch (err) {
      /* fall through */
    }
  }
  const v = param.value;
  param.cancelScheduledValues(t);
  param.setValueAtTime(v, t);
}

function softClipSample(x, knee) {
  const a = Math.abs(x);
  if (a <= knee) return x;
  return Math.sign(x) * (knee + (1 - knee) * Math.tanh((a - knee) / (1 - knee)));
}

/** Transparent below ±0.58, smooth saturating ceiling above — final limiter-ish waveshaper. */
function makeMasterCurve(knee = 0.58, n = 4097) {
  const curve = new Float32Array(n);
  for (let i = 0; i < n; i++) {
    const x = (i / (n - 1)) * 2 - 1;
    curve[i] = softClipSample(x, knee);
  }
  return curve;
}

/** Normalized tanh saturation: maps [-1,1] to [-1,1]; small signals get ~drive x gain. */
function makeDriveCurve(drive = 2, n = 2049) {
  const curve = new Float32Array(n);
  const s = 1 / Math.tanh(drive);
  for (let i = 0; i < n; i++) {
    const x = (i / (n - 1)) * 2 - 1;
    curve[i] = Math.tanh(drive * x) * s;
  }
  return curve;
}

/** Seeded white-noise buffer (4 s mono) used for hats, snares, claps, risers, fricatives. */
function makeNoiseBuffer(ctx, seed = 0xc0ffee) {
  const sr = ctx.sampleRate;
  const len = Math.floor(sr * 4);
  const buf = ctx.createBuffer(1, len, sr);
  const data = buf.getChannelData(0);
  const rng = mulberry32(seed);
  for (let i = 0; i < len; i++) data[i] = rng() * 2 - 1;
  return buf;
}

/** Procedural stereo impulse response: damped decaying noise + early reflections, energy-normalised. */
function makeReverbIR(ctx, seconds, decayCurve, seed, opts = {}) {
  const sr = ctx.sampleRate;
  const len = Math.max(1, Math.floor(sr * seconds));
  const buf = ctx.createBuffer(2, len, sr);
  const preDelay = Math.floor(sr * (opts.preDelay || 0.022));
  const earlyCount = opts.early === undefined ? 7 : opts.early;
  for (let ch = 0; ch < 2; ch++) {
    const data = buf.getChannelData(ch);
    const rng = mulberry32(seed + ch * 7919);
    let lp = 0;
    for (let i = preDelay; i < len; i++) {
      const tt = (i - preDelay) / sr;
      const x = rng() * 2 - 1;
      // frequency-dependent damping: bright early, progressively darker tail
      const a = 0.2 + 0.5 * Math.exp(-tt / Math.max(0.05, seconds * 0.22));
      lp += a * (x - lp);
      const env = Math.pow(1 - tt / seconds, decayCurve) * Math.exp(-tt / (seconds * 0.38));
      const fadeIn = Math.min(1, tt / 0.012);
      data[i] = lp * env * fadeIn * 0.55;
    }
    // sparse early reflections (kept out of the sub range via mild smoothing)
    for (let k = 0; k < earlyCount; k++) {
      const tt = 0.012 + rng() * 0.085 + k * 0.006;
      const idx = preDelay + Math.floor(tt * sr);
      if (idx < len) {
        const amp = (0.35 - k * 0.035) * (rng() < 0.5 ? -1 : 1);
        const width = 3 + (k % 3) * 2;
        for (let w = -width; w <= width; w++) {
          const j = idx + w;
          if (j >= 0 && j < len) data[j] += amp * (1 - Math.abs(w) / (width + 1)) * 0.22;
        }
      }
    }
    // normalise each channel to unit energy so convolution return gain is meaningful
    let sumSq = 0;
    for (let i = 0; i < len; i++) sumSq += data[i] * data[i];
    const norm = 1 / Math.sqrt(sumSq + 1e-12);
    for (let i = 0; i < len; i++) data[i] *= norm;
  }
  return buf;
}

/** Tempo-synced ping-pong delay: input -> L(dT) -> R(dT) -> feedback -> L, filtered, panned. */
function createPingPong(ctx, { time, feedback = 0.36, lp = 3200 }) {
  const input = gainNode(ctx, 1);
  input.channelCount = 1;
  input.channelCountMode = 'explicit';
  input.channelInterpretation = 'speakers';
  const dL = ctx.createDelay(2.5);
  const dR = ctx.createDelay(2.5);
  dL.delayTime.value = time;
  dR.delayTime.value = time;
  const lpL = biquad(ctx, 'lowpass', lp, 0.5);
  const lpR = biquad(ctx, 'lowpass', lp, 0.5);
  const fb = gainNode(ctx, feedback);
  const panL = stPanner(ctx, -0.72);
  const panR = stPanner(ctx, 0.72);
  const merged = gainNode(ctx, 1);
  input.connect(dL);
  dL.connect(lpL);
  lpL.connect(panL);
  lpL.connect(dR);
  dR.connect(lpR);
  lpR.connect(panR);
  lpR.connect(fb);
  fb.connect(dL);
  panL.connect(merged);
  panR.connect(merged);
  return { input, output: merged, dL, dR, fb, lpL, lpR };
}

/** Build the complete master graph for live or offline use. */
function buildGraph(ctx, opts = {}) {
  const voiceFxScale = opts.voiceFxScale === undefined ? 1 : opts.voiceFxScale;
  const mix = gainNode(ctx, 1);

  // glue compressor -> master trim -> limiter waveshaper -> -1.3 dBFS ceiling -> fade -> analyser
  const glue = ctx.createDynamicsCompressor();
  glue.threshold.value = -14;
  glue.knee.value = 16;
  glue.ratio.value = 2.0;
  glue.attack.value = 0.028;
  glue.release.value = 0.22;
  const masterGain = gainNode(ctx, 0.88);
  const shaper = ctx.createWaveShaper();
  shaper.curve = makeMasterCurve(0.58, 4097);
  shaper.oversample = '2x';
  const outGain = gainNode(ctx, MASTER_OUT);
  const offlineFade = gainNode(ctx, 1);
  const analyser = ctx.createAnalyser();
  analyser.fftSize = 1024;
  analyser.smoothingTimeConstant = 0.78;
  analyser.minDecibels = -90;
  analyser.maxDecibels = -12;

  // preGlue sums the EQ'd music bed with the Oracle and SFX (voice keeps its own EQ, unfiltered by the music bus)
  const preGlue = gainNode(ctx, 1);
  preGlue.connect(glue);

  // master tonal balance: sub-sonic HPF, tame bass & mud build-up, presence + air lift
  const musicHP = biquad(ctx, 'highpass', 30, 0.7);
  const musicEQlow = biquad(ctx, 'lowshelf', 115, 0.7, -10.0);
  const musicEQmud = biquad(ctx, 'peaking', 320, 0.9, -2.5);
  const musicEQmid = biquad(ctx, 'peaking', 900, 0.75, 1.5);
  const musicEQpres = biquad(ctx, 'peaking', 2800, 0.8, 3.5);
  const musicEQhigh = biquad(ctx, 'highshelf', 5200, 0.7, 5.0);
  mix.connect(musicHP);
  musicHP.connect(musicEQlow);
  musicEQlow.connect(musicEQmud);
  musicEQmud.connect(musicEQmid);
  musicEQmid.connect(musicEQpres);
  musicEQpres.connect(musicEQhigh);
  musicEQhigh.connect(preGlue);
  glue.connect(masterGain);
  masterGain.connect(shaper);
  shaper.connect(outGain);
  outGain.connect(offlineFade);
  offlineFade.connect(analyser);
  analyser.connect(ctx.destination);

  // music bed ducking bus
  const musicDuck = gainNode(ctx, 1);
  musicDuck.connect(mix);

  // shared procedural music reverb
  const musicRevIn = gainNode(ctx, 1);
  const musicConvolver = ctx.createConvolver();
  musicConvolver.normalize = false;
  musicConvolver.buffer = makeReverbIR(ctx, 3.1, 2.6, 0x51a7, { preDelay: 0.024, early: 8 });
  const musicRevHP = biquad(ctx, 'highpass', 170, 0.7);
  const musicRevLP = biquad(ctx, 'lowpass', 9000, 0.6);
  const musicRevReturn = gainNode(ctx, 0.72);
  musicRevIn.connect(musicConvolver);
  musicConvolver.connect(musicRevHP);
  musicRevHP.connect(musicRevLP);
  musicRevLP.connect(musicRevReturn);
  musicRevReturn.connect(musicDuck);

  // shared tempo-synced ping-pong delay (dotted 8th = 3 sixteenths = 0.46875 s)
  const delayTime = STEP * 3;
  const musicDelay = createPingPong(ctx, { time: delayTime, feedback: 0.32, lp: 4800 });
  const musicDelayIn = musicDelay.input;
  const musicDelayReturn = gainNode(ctx, 0.58);
  musicDelay.output.connect(musicDelayReturn);
  musicDelayReturn.connect(musicDuck);

  // ---- oracle voice chain (not ducked; keeps the vocalise clearly above the music) ----
  const voiceInput = gainNode(ctx, 2.25);
  const voiceHP = biquad(ctx, 'highpass', 115, 0.7);
  const voiceMud = biquad(ctx, 'peaking', 320, 0.9, -2.8);   // cut boxy low-mid
  const voiceEQ = biquad(ctx, 'peaking', 2500, 0.85, 1.0);   // gentle clarity only; no high boost on fricatives
  const voiceTone = biquad(ctx, 'lowpass', 5200, 0.6);       // soften harsh upper buzz before the compressor
  const voiceComp = ctx.createDynamicsCompressor();
  voiceComp.threshold.value = -22;
  voiceComp.knee.value = 16;
  voiceComp.ratio.value = 2.8;
  voiceComp.attack.value = 0.004;
  voiceComp.release.value = 0.14;
  const voiceDry = gainNode(ctx, 1.25);
  voiceInput.connect(voiceHP);
  voiceHP.connect(voiceMud);
  voiceMud.connect(voiceEQ);
  voiceEQ.connect(voiceTone);
  voiceTone.connect(voiceComp);
  voiceComp.connect(voiceDry);
  voiceDry.connect(preGlue);

  const voiceRevSend = gainNode(ctx, 0.24 * voiceFxScale);
  const voiceConvolver = ctx.createConvolver();
  voiceConvolver.normalize = false;
  voiceConvolver.buffer = makeReverbIR(ctx, 3.9, 3.1, 0x0dac1e, { preDelay: 0.035, early: 5 });
  const voiceRevHP = biquad(ctx, 'highpass', 140, 0.7);
  const voiceRevLP = biquad(ctx, 'lowpass', 6200, 0.6);
  const voiceRevReturn = gainNode(ctx, 0.72);
  voiceComp.connect(voiceRevSend);
  voiceRevSend.connect(voiceConvolver);
  voiceConvolver.connect(voiceRevHP);
  voiceRevHP.connect(voiceRevLP);
  voiceRevLP.connect(voiceRevReturn);
  voiceRevReturn.connect(preGlue);

  const voiceDelay = createPingPong(ctx, { time: STEP * 4, feedback: 0.24, lp: 2600 });
  const voiceDelaySend = gainNode(ctx, 0.085 * voiceFxScale);
  const voiceDelayReturn = gainNode(ctx, 0.5);
  voiceComp.connect(voiceDelaySend);
  voiceDelaySend.connect(voiceDelay.input);
  voiceDelay.output.connect(voiceDelayReturn);
  voiceDelayReturn.connect(preGlue);

  // SFX / surge dry bus: bypasses music ducking so interactive feedback always lands.
  const sfxDry = gainNode(ctx, 1);
  sfxDry.connect(preGlue);
  const uiBus = gainNode(ctx, 1);
  uiBus.connect(preGlue);

  return {
    ctx, mix, preGlue, glue, masterGain, shaper, outGain, offlineFade, analyser, musicDuck, musicEQpres,
    musicRevIn, musicConvolver, musicRevReturn, musicDelay, musicDelayIn, musicDelayReturn,
    voiceInput, voiceDry, voiceComp, voiceRevReturn, voiceDelayReturn,
    sfxDry, uiBus,
    noiseBuf: makeNoiseBuffer(ctx, 0xc0ffee),
    rng: mulberry32(0x9e3779b9),
  };
}

/** Create an act playback session (fadeable dry bus + trim-scaled send buses + bass duck bus + pad LFO). */
function createSession(ctx, graph, act, startTime) {
  const A = ACTS[act];
  const trim = A.trim;
  const dry = gainNode(ctx, trim);
  const fade = gainNode(ctx, 1);
  dry.connect(fade);
  fade.connect(graph.musicDuck);

  const rev = gainNode(ctx, trim);
  rev.connect(graph.musicRevIn);
  const del = gainNode(ctx, trim);
  del.connect(graph.musicDelayIn);

  const bassDuck = gainNode(ctx, 1);
  bassDuck.connect(dry);

  const padLFO = ctx.createOscillator();
  padLFO.type = 'sine';
  padLFO.frequency.value = A.pad.lfoRate || 0.08;
  const padLfoGain = gainNode(ctx, A.pad.lfoDepth || 0);
  padLFO.connect(padLfoGain);
  try { padLFO.start(startTime); } catch (err) { /* already started */ }

  return {
    act, cfg: A, trim, dry, fade, rev, del, bassDuck, padLFO, padLfoGain,
    noiseBuf: graph.noiseBuf, rng: mulberry32(A.seed), graph, cleanupTimer: null, startedAt: startTime,
  };
}

/** A transient send context for SFX (surge, transition): dry bypasses music duck, sends use music FX. */
function makeTransient(ctx, graph) {
  return {
    act: -1, cfg: null, trim: 1, dry: graph.sfxDry, rev: graph.musicRevIn, del: graph.musicDelayIn,
    bassDuck: graph.sfxDry, noiseBuf: graph.noiseBuf, rng: mulberry32(0x51f0),
    graph,
  };
}

/** Connect an instrument's output node to dry and/or FX sends of a session. */
function routeOut(node, sess, dry = 1, rev = 0, del = 0) {
  const ctx = node.context;
  if (dry > 0) {
    const g = gainNode(ctx, dry);
    node.connect(g);
    g.connect(sess.dry);
  }
  if (rev > 0) {
    const g = gainNode(ctx, rev);
    node.connect(g);
    g.connect(sess.rev);
  }
  if (del > 0) {
    const g = gainNode(ctx, del);
    node.connect(g);
    g.connect(sess.del);
  }
}

/** Skip scheduling notes that fall outside an offline render horizon. */
function inHorizon(opts, t) {
  return !opts || !opts.horizon || t <= opts.horizon - 0.04;
}

/** Schedule a classic exponential-decay percussive envelope. */
function percEnv(param, t, peak, attack, decay, endValue = 0.0001) {
  const p = Math.max(1e-5, peak);
  param.setValueAtTime(0.0001, t);
  param.linearRampToValueAtTime(p, t + Math.max(0.0005, attack));
  param.exponentialRampToValueAtTime(Math.max(0.00002, endValue), t + attack + decay);
}

/** Schedule a smooth attack / hold / release ADSR envelope on a gain AudioParam. */
function asrEnv(param, t, peak, attack, holdEnd, release) {
  const p = Math.max(1e-5, peak);
  param.setValueAtTime(0.0001, t);
  param.linearRampToValueAtTime(p, t + Math.max(0.001, attack));
  param.setValueAtTime(p, Math.max(t + attack, holdEnd));
  param.linearRampToValueAtTime(0.0001, Math.max(t + attack, holdEnd) + Math.max(0.005, release));
}

// ============================================================================
//  4. Instruments / percussion / FX
// ============================================================================

function noiseSrc(ctx, sess) {
  const src = ctx.createBufferSource();
  src.buffer = sess.noiseBuf;
  return src;
}

function offsetTime(sess, span = 0.7) {
  return sess.rng() * span;
}

/** Sidechain-style bass dip after a kick; slight recovery over `time` seconds. */
function duckBass(sess, t, depth = 0.52, time = 0.22) {
  const g = sess.bassDuck.gain;
  g.setValueAtTime(1, t);
  g.linearRampToValueAtTime(depth, t + 0.018);
  g.linearRampToValueAtTime(1, t + time);
}

/** Synthetic kick: pitch-swept sine + transient noise click. */
function playKick(ctx, sess, t, o = {}) {
  const {
    gain = 0.82, f0 = 160, f1 = 46, pitchTime = 0.055, decay = 0.36, click = 0.28,
    clickFreq = 2800, rev = 0.02, duck = 0.52, duckTime = 0.22, lowpass = 0, far = false,
  } = o;
  const osc = ctx.createOscillator();
  osc.type = 'sine';
  osc.frequency.setValueAtTime(f0, t);
  osc.frequency.exponentialRampToValueAtTime(Math.max(18, f1), t + pitchTime);
  const amp = gainNode(ctx, 0);
  percEnv(amp.gain, t, gain, 0.004, decay);
  osc.connect(amp);

  let body = amp;
  if (lowpass) {
    const lp = biquad(ctx, 'lowpass', lowpass, 0.6);
    amp.connect(lp);
    body = lp;
  }
  let out = body;
  if (far) {
    // distant sub boom: add a low, dark rumble bloom and wash
    const rumbleG = gainNode(ctx, 1);
    const n = noiseSrc(ctx, sess);
    const nlp = biquad(ctx, 'lowpass', 110, 0.6);
    const ng = gainNode(ctx, 0);
    percEnv(ng.gain, t, gain * 0.55, 0.08, decay * 0.8, 0.00005);
    n.connect(nlp); nlp.connect(ng); ng.connect(rumbleG);
    n.start(t, offsetTime(sess)); n.stop(t + decay + 0.15);
    body.connect(rumbleG);
    out = rumbleG;
  }
  routeOut(out, sess, 1, rev, 0);

  // noise click
  if (click > 0) {
    const n = noiseSrc(ctx, sess);
    const bp = biquad(ctx, 'bandpass', clickFreq, 0.9);
    const cg = gainNode(ctx, 0);
    percEnv(cg.gain, t, gain * click, 0.001, 0.011, 0.00002);
    n.connect(bp); bp.connect(cg); cg.connect(sess.dry);
    n.start(t, offsetTime(sess)); n.stop(t + 0.04);
  }
  osc.start(t);
  osc.stop(t + decay + 0.06);
  if (duck > 0) duckBass(sess, t, duck, duckTime);
}

/** Noise snare with pitched triangle body; `drive` adds aggressive saturation. */
function playSnare(ctx, sess, t, o = {}) {
  const {
    gain = 0.4, tone = 185, toneEnd = 145, decay = 0.19, noiseDecay = 0.18, toneGain = 0.55,
    noiseGain = 0.8, rev = 0.22, del = 0, pan = 0, drive = 0, bright = 1,
  } = o;
  const n = noiseSrc(ctx, sess);
  const hp = biquad(ctx, 'highpass', 520, 0.7);
  const bp = biquad(ctx, 'bandpass', 1850 * bright, 0.55);
  const lp = biquad(ctx, 'lowpass', 9200, 0.6);
  const ng = gainNode(ctx, 0);
  percEnv(ng.gain, t, gain * noiseGain, 0.002, noiseDecay, 0.0001);
  n.connect(hp); hp.connect(bp); bp.connect(lp); lp.connect(ng);
  let nOut = ng;
  if (drive > 0) {
    const ws = ctx.createWaveShaper();
    ws.curve = makeDriveCurve(drive);
    ws.oversample = '2x';
    const post = gainNode(ctx, 0.85);
    ng.connect(ws); ws.connect(post);
    nOut = post;
  }
  const pn = stPanner(ctx, pan);
  nOut.connect(pn);
  routeOut(pn, sess, 1, rev, del);
  n.start(t, offsetTime(sess)); n.stop(t + noiseDecay + 0.08);

  // pitched body
  const osc = ctx.createOscillator();
  osc.type = 'triangle';
  osc.frequency.setValueAtTime(tone, t);
  osc.frequency.exponentialRampToValueAtTime(Math.max(40, toneEnd), t + Math.min(0.09, decay * 0.6));
  const og = gainNode(ctx, 0);
  percEnv(og.gain, t, gain * toneGain, 0.002, Math.max(0.06, decay * 0.55), 0.0001);
  const op = stPanner(ctx, pan);
  osc.connect(og); og.connect(op);
  routeOut(op, sess, 1, rev * 0.6, 0);
  osc.start(t); osc.stop(t + decay + 0.08);
}

/** Multi-burst clap: stereo noise pairs with 3 sharp bursts and a tail. */
function playClap(ctx, sess, t, o = {}) {
  const { gain = 0.3, decay = 0.16, freq = 1350, q = 1.0, rev = 0.22, spread = 0.5, spacing = 0.011, hp = 480 } = o;
  const sides = [-1, 1];
  for (const side of sides) {
    const n = noiseSrc(ctx, sess);
    const f = biquad(ctx, 'bandpass', freq * (side > 0 ? 1.04 : 0.97), q);
    const h = biquad(ctx, 'highpass', hp, 0.6);
    const g = gainNode(ctx, 0);
    g.gain.setValueAtTime(0.0001, t);
    for (let i = 0; i < 3; i++) {
      const bt = t + i * spacing;
      const amp = gain * (i === 2 ? 1.0 : 0.62 + 0.13 * i);
      g.gain.linearRampToValueAtTime(amp, bt + 0.0016);
      if (i < 2) g.gain.exponentialRampToValueAtTime(gain * 0.08, bt + spacing - 0.001);
      else g.gain.exponentialRampToValueAtTime(0.0001, bt + 0.0016 + decay);
    }
    n.connect(f); f.connect(h); h.connect(g);
    const p = stPanner(ctx, side * spread);
    g.connect(p);
    routeOut(p, sess, 1, rev, 0);
    n.start(t, offsetTime(sess)); n.stop(t + 2 * spacing + decay + 0.08);
  }
}

/** Filtered-noise hat / shaker. decay ~0.03 closed, ~0.12 open. */
function playHat(ctx, sess, t, o = {}) {
  const {
    gain = 0.06, decay = 0.035, hp = 7200, bp = 9800, q = 0.75, pan = 0, rev = 0.02, attack = 0.001, noiseDecay,
  } = o;
  const n = noiseSrc(ctx, sess);
  const h = biquad(ctx, 'highpass', Math.max(5000, hp * 0.9), 0.65);
  const b = biquad(ctx, 'bandpass', bp * 0.95, Math.max(0.5, q * 0.8));
  const g = gainNode(ctx, 0);
  percEnv(g.gain, t, gain * 1.3, attack, noiseDecay === undefined ? decay : noiseDecay, 0.0001);
  n.connect(h); h.connect(b); b.connect(g);
  const p = stPanner(ctx, pan);
  g.connect(p);
  routeOut(p, sess, 1, rev, 0);
  n.start(t, offsetTime(sess)); n.stop(t + attack + (noiseDecay === undefined ? decay : noiseDecay) + 0.05);
}

/** Sine-drop tom / timpani hit with soft noise transient. */
function playTom(ctx, sess, t, o = {}) {
  const { gain = 0.35, f0 = 130, f1 = 68, decay = 0.24, pan = 0, rev = 0.24, click = 0.12 } = o;
  const osc = ctx.createOscillator();
  osc.type = 'sine';
  osc.frequency.setValueAtTime(f0, t);
  osc.frequency.exponentialRampToValueAtTime(Math.max(30, f1), t + decay * 0.55);
  const g = gainNode(ctx, 0);
  percEnv(g.gain, t, gain, 0.004, decay, 0.0001);
  const p = stPanner(ctx, pan);
  osc.connect(g); g.connect(p);
  routeOut(p, sess, 1, rev, 0);
  osc.start(t); osc.stop(t + decay + 0.08);
  if (click > 0) {
    const n = noiseSrc(ctx, sess);
    const lp = biquad(ctx, 'lowpass', 1200, 0.6);
    const cg = gainNode(ctx, 0);
    percEnv(cg.gain, t, gain * click, 0.002, 0.035, 0.0001);
    n.connect(lp); lp.connect(cg); cg.connect(p);
    n.start(t, offsetTime(sess)); n.stop(t + 0.08);
  }
}

/** Rising filtered-noise riser used into 4/8-bar section changes and transitions. */
function playRiser(ctx, sess, t, dur, o = {}) {
  const { gain = 0.11, f0 = 320, f1 = 6800, q = 1.15, rev = 0.34, hp = 0, pan = 0, tail = 0.045 } = o;
  const n = noiseSrc(ctx, sess);
  const b = biquad(ctx, 'bandpass', f0, q);
  b.frequency.setValueAtTime(f0, t);
  b.frequency.exponentialRampToValueAtTime(f1, t + dur);
  const g = gainNode(ctx, 0);
  g.gain.setValueAtTime(0.0001, t);
  g.gain.exponentialRampToValueAtTime(Math.max(0.0002, gain), t + dur * 0.96);
  g.gain.linearRampToValueAtTime(0.0001, t + dur + tail);
  let src = b;
  if (hp > 0) {
    const h = biquad(ctx, 'highpass', hp, 0.7);
    b.connect(h);
    src = h;
  }
  n.connect(b);
  src.connect(g);
  const p = stPanner(ctx, pan);
  g.connect(p);
  routeOut(p, sess, 1, rev, 0);
  n.start(t, offsetTime(sess, 0.5)); n.stop(t + dur + tail + 0.05);
}

/** Reverse-cymbal style bright noise swell into a downbeat. */
function playReverseSwell(ctx, sess, t, dur, o = {}) {
  playRiser(ctx, sess, t, dur, { gain: 0.085, f0: 2600, f1: 9200, q: 0.75, rev: 0.4, hp: 3200, tail: 0.025, ...o });
}

/** Bright noise crash with exponential tail. */
function playCrash(ctx, sess, t, o = {}) {
  const { gain = 0.2, decay = 1.6, rev = 0.38, hp = 4200, pan = 0 } = o;
  for (const side of [-1, 1]) {
    const n = noiseSrc(ctx, sess);
    const h = biquad(ctx, 'highpass', hp, 0.7);
    const b = biquad(ctx, 'bandpass', 7800 * (side > 0 ? 1.08 : 0.94), 0.55);
    const g = gainNode(ctx, 0);
    percEnv(g.gain, t, gain, 0.006, decay, 0.0001);
    n.connect(h); h.connect(b); b.connect(g);
    const p = stPanner(ctx, pan + side * 0.45);
    g.connect(p);
    routeOut(p, sess, 1, rev, 0);
    n.start(t, offsetTime(sess, 0.6)); n.stop(t + decay + 0.12);
  }
}

/** Deep transition impact: pitch-dropping sub + dark noise wash + quiet crash. */
function playImpact(ctx, sess, t, o = {}) {
  const { gain = 0.42, f0 = 88, f1 = 31, decay = 1.7, rev = 0.4, wash = 0.12, crash = 0.1 } = o;
  const osc = ctx.createOscillator();
  osc.type = 'sine';
  osc.frequency.setValueAtTime(f0, t);
  osc.frequency.exponentialRampToValueAtTime(f1, t + 0.24);
  const og = gainNode(ctx, 0);
  percEnv(og.gain, t, gain, 0.006, decay, 0.0001);
  osc.connect(og);
  routeOut(og, sess, 1, rev * 0.5, 0);
  osc.start(t); osc.stop(t + decay + 0.1);
  if (wash > 0) {
    const n = noiseSrc(ctx, sess);
    const lp = biquad(ctx, 'lowpass', 520, 0.45);
    const g = gainNode(ctx, 0);
    percEnv(g.gain, t, gain * wash * 2.2, 0.02, 1.15, 0.0001);
    n.connect(lp); lp.connect(g);
    routeOut(g, sess, 1, 0.28, 0);
    n.start(t, offsetTime(sess, 0.5)); n.stop(t + 1.3);
  }
  if (crash > 0) playCrash(ctx, sess, t, { gain: gain * crash, decay: 1.25, rev: 0.35, hp: 3500 });
}

/** Warm detuned supersaw-style pad chord through a lowpass filter + shared slow filter LFO. */
function playPadChord(ctx, sess, t, dur, notes, cfg, sectionScale = 1, gainScale = 1) {
  const n = notes.length;
  const norm = 1 / Math.sqrt(Math.max(1, n));
  const filt = biquad(ctx, 'lowpass', cfg.cutoff, cfg.q);
  const c0 = cfg.cutoff * sectionScale * (cfg.openStart || 0.85);
  const c1 = cfg.cutoff * sectionScale * (cfg.openEnd || 1.1);
  filt.frequency.setValueAtTime(Math.max(60, c0), t);
  filt.frequency.linearRampToValueAtTime(Math.max(80, c1), t + Math.max(0.2, dur * 0.92));
  if (sess.padLfoGain) sess.padLfoGain.connect(filt.frequency);

  let postFilter = filt;
  if (cfg.distort) {
    const ws = ctx.createWaveShaper();
    ws.curve = makeDriveCurve(cfg.distort);
    ws.oversample = '2x';
    const dg = gainNode(ctx, 0.95);
    filt.connect(ws); ws.connect(dg);
    postFilter = dg;
  }

  const env = gainNode(ctx, 0);
  env.gain.setValueAtTime(0.0001, t);
  env.gain.linearRampToValueAtTime(1, t + cfg.attack);
  env.gain.setValueAtTime(1, t + Math.max(cfg.attack + 0.01, dur - 0.04));
  env.gain.linearRampToValueAtTime(0.0001, t + dur + cfg.release);
  postFilter.connect(env);
  const lev = gainNode(ctx, cfg.gain * gainScale);
  const padHP = biquad(ctx, 'highpass', cfg.hp || 120, 0.7);
  env.connect(padHP);
  padHP.connect(lev);
  routeOut(lev, sess, 1, cfg.rev || 0, 0);

  for (let i = 0; i < n; i++) {
    const f = hz(notes[i]);
    for (let j = 0; j < cfg.waves.length; j++) {
      const osc = ctx.createOscillator();
      osc.type = cfg.waves[j];
      osc.frequency.value = f;
      osc.detune.value = cfg.detunes[j] || 0;
      const og = gainNode(ctx, cfg.osc * norm);
      const p = stPanner(ctx, cfg.pans[j] || 0);
      osc.connect(og); og.connect(p); p.connect(filt);
      osc.start(t);
      osc.stop(t + dur + cfg.release + 0.08);
    }
  }
}

/** Formant "choir" pad: detuned saws -> 3 parallel vowel bandpass formants. Used for distant oohs and Eternity's aahs. */
function playChoirPad(ctx, sess, t, dur, notes, cfg, gainScale = 1) {
  if (!notes || !notes.length) return;
  const n = notes.length;
  const bus = gainNode(ctx, 1);
  const norm = 1 / Math.sqrt(n);
  for (let i = 0; i < n; i++) {
    const f = hz(notes[i]);
    for (let k = 0; k < 2; k++) {
      const osc = ctx.createOscillator();
      osc.type = 'sawtooth';
      osc.frequency.value = f;
      osc.detune.value = k === 0 ? -7 : 7;
      const p = stPanner(ctx, k === 0 ? -0.55 : 0.55);
      const og = gainNode(ctx, cfg.osc * norm);
      osc.connect(og); og.connect(p); p.connect(bus);
      osc.start(t);
      osc.stop(t + dur + cfg.release + 0.08);
    }
  }
  const formantSum = gainNode(ctx, 1);
  const nFormants = Math.min(4, cfg.formants.length);
  for (let i = 0; i < nFormants; i++) {
    const f = biquad(ctx, 'bandpass', cfg.formants[i], cfg.qs[i]);
    const g = gainNode(ctx, cfg.weights[i]);
    bus.connect(f); f.connect(g); g.connect(formantSum);
  }
  const lp = biquad(ctx, 'lowpass', cfg.cutoff || 5200, 0.6);
  const env = gainNode(ctx, 0);
  env.gain.setValueAtTime(0.0001, t);
  env.gain.linearRampToValueAtTime(1, t + cfg.attack);
  env.gain.setValueAtTime(1, t + Math.max(cfg.attack + 0.01, dur - 0.05));
  env.gain.linearRampToValueAtTime(0.0001, t + dur + cfg.release);
  formantSum.connect(lp); lp.connect(env);
  const lev = gainNode(ctx, cfg.gain * gainScale);
  env.connect(lev);
  routeOut(lev, sess, 1, cfg.rev || 0, 0);
}

/** High sine-cluster shimmer layer (Act 0 cold air / pad sparkle). */
function playShimmer(ctx, sess, t, dur, notes, gainLevel, o = {}) {
  if (!notes || !notes.length) return;
  const { attack = 1.4, release = 1.8, rev = 0.65, panSpread = 0.55 } = o;
  const n = notes.length;
  const partials = [
    { mult: 0.997, lvl: 0.72, pan: -1, atk: 0.9 },
    { mult: 1.003, lvl: 0.72, pan: 1, atk: 1.0 },
    { mult: 2.0, lvl: 0.52, pan: -0.2, atk: 0.8 },  // upper octave (5-7 kHz): A-weighted treble body
    { mult: 3.0, lvl: 0.38, pan: 0.15, atk: 0.76 },  // 12th (7-10.5 kHz): treble presence
    { mult: 3.985, lvl: 0.46, pan: 0.35, atk: 0.72 }, // glassy 2-octave partial -> air band
    { mult: 7.94, lvl: 0.14, pan: -0.4, atk: 0.9 },  // fine frost partial (clamped below Nyquist)
  ];
  for (let i = 0; i < n; i++) {
    const f = hz(notes[i]);
    for (const pt of partials) {
      if (f * pt.mult >= 0.45 * ctx.sampleRate) continue; // never schedule oscillators near/above Nyquist
      const osc = ctx.createOscillator();
      osc.type = 'sine';
      osc.frequency.value = f * pt.mult;
      const g = gainNode(ctx, 0);
      g.gain.setValueAtTime(0.0001, t);
      g.gain.linearRampToValueAtTime((gainLevel * pt.lvl) / Math.sqrt(n), t + attack * pt.atk);
      g.gain.setValueAtTime((gainLevel * pt.lvl) / Math.sqrt(n), t + Math.max(attack * pt.atk, dur - 0.1));
      g.gain.linearRampToValueAtTime(0.0001, t + dur + release);
      const p = stPanner(ctx, pt.pan * panSpread * (0.5 + 0.5 * (i / Math.max(1, n - 1))));
      osc.connect(g); g.connect(p);
      routeOut(p, sess, 1, rev, 0);
      osc.start(t); osc.stop(t + dur + release + 0.08);
    }
  }
}

/** Pure sine sub / drone with slow envelope. */
function playSub(ctx, sess, t, dur, midi, o = {}) {
  const { gain = 0.26, attack = 0.08, release = 0.35, rev = 0, duckBus = false } = o;
  const osc = ctx.createOscillator();
  osc.type = 'sine';
  osc.frequency.value = hz(midi);
  const g = gainNode(ctx, 0);
  asrEnv(g.gain, t, gain, attack, t + dur, release);
  osc.connect(g);
  if (duckBus) g.connect(sess.bassDuck); else routeOut(g, sess, 1, rev, 0);
  osc.start(t); osc.stop(t + dur + release + 0.08);
}

/** Filtered saw + sine sub bass voice with filter envelope. */
function playBass(ctx, sess, t, dur, midi, o = {}) {
  const {
    gain = 0.5, cutoff = 650, q = 3, envAmt = 2.0, fdecay = 0.13, sub = 0.72, saw = 0.48,
    attack = 0.006, release = 0.055, sustain = 0.82, detune = 4,
  } = o;
  const f = hz(midi);
  const sum = gainNode(ctx, 1);
  const relStart = Math.max(t + attack, t + dur);

  // sine sub layer
  const subOsc = ctx.createOscillator();
  subOsc.type = 'sine';
  subOsc.frequency.value = f;
  const sg = gainNode(ctx, 0);
  sg.gain.setValueAtTime(0.0001, t);
  sg.gain.linearRampToValueAtTime(gain * sub, t + Math.min(0.03, attack));
  sg.gain.setValueAtTime(gain * sub, relStart);
  sg.gain.linearRampToValueAtTime(0.0001, relStart + release);
  subOsc.connect(sg); sg.connect(sum);
  subOsc.start(t); subOsc.stop(relStart + release + 0.06);

  // filtered saw pair
  const filt = biquad(ctx, 'lowpass', cutoff, q);
  filt.frequency.setValueAtTime(Math.max(80, cutoff * envAmt), t);
  filt.frequency.exponentialRampToValueAtTime(Math.max(70, cutoff * 0.55), t + Math.max(0.04, fdecay));
  const env = gainNode(ctx, 0);
  const relStartSaw = Math.max(t + attack + 0.002, t + dur);
  env.gain.setValueAtTime(0.0001, t);
  env.gain.linearRampToValueAtTime(gain * saw, t + Math.min(0.04, attack + 0.002));
  env.gain.linearRampToValueAtTime(gain * saw * sustain, Math.min(relStartSaw, t + Math.max(attack + 0.002, fdecay)));
  env.gain.setValueAtTime(gain * saw * sustain, relStartSaw);
  env.gain.linearRampToValueAtTime(0.0001, relStartSaw + release);
  for (const d of [-detune, detune]) {
    const osc = ctx.createOscillator();
    osc.type = 'sawtooth';
    osc.frequency.value = f;
    osc.detune.value = d;
    osc.connect(filt);
    osc.start(t); osc.stop(t + dur + release + 0.06);
  }
  filt.connect(env); env.connect(sum);
  sum.connect(sess.bassDuck);
}

/** Resonant saturated acid / gritty 16th bass voice. */
function playAcid(ctx, sess, t, dur, midi, o = {}) {
  const {
    gain = 0.22, cutoff = 480, envAmt = 4.3, q = 10.5, drive = 2.4, fdecay = 0.085, sub = 0.34, release = 0.035,
  } = o;
  const f = hz(midi);
  const filt = biquad(ctx, 'lowpass', cutoff * 0.35, q);
  const peak = Math.min(9000, Math.max(300, cutoff * envAmt));
  filt.frequency.setValueAtTime(peak, t);
  filt.frequency.exponentialRampToValueAtTime(Math.max(140, cutoff * 0.38), t + fdecay);

  const env = gainNode(ctx, 0);
  env.gain.setValueAtTime(0.0001, t);
  env.gain.linearRampToValueAtTime(gain, t + 0.004);
  env.gain.exponentialRampToValueAtTime(gain * 0.72, t + Math.min(dur * 0.75, 0.085));
  env.gain.setValueAtTime(gain * 0.6, t + dur);
  env.gain.linearRampToValueAtTime(0.0001, t + dur + release);

  const mix = gainNode(ctx, 1);
  const oscs = [
    ['sawtooth', 0, 0.56],
    ['square', 0, 0.34],
    ['sawtooth', 12, 0.14],
  ];
  for (const [wave, semi, level] of oscs) {
    const osc = ctx.createOscillator();
    osc.type = wave;
    osc.frequency.value = f * Math.pow(2, semi / 12);
    const g = gainNode(ctx, level);
    osc.connect(g); g.connect(mix);
    osc.start(t); osc.stop(t + dur + release + 0.06);
  }
  mix.connect(filt); filt.connect(env);
  const ws = ctx.createWaveShaper();
  ws.curve = makeDriveCurve(drive);
  ws.oversample = '2x';
  const post = gainNode(ctx, 0.85);
  env.connect(ws); ws.connect(post); post.connect(sess.bassDuck);

  const subOsc = ctx.createOscillator();
  subOsc.type = 'sine';
  subOsc.frequency.value = f;
  const sg = gainNode(ctx, 0);
  sg.gain.setValueAtTime(0.0001, t);
  sg.gain.linearRampToValueAtTime(gain * sub, t + 0.005);
  sg.gain.setValueAtTime(gain * sub, t + dur);
  sg.gain.linearRampToValueAtTime(0.0001, t + dur + release);
  subOsc.connect(sg); sg.connect(sess.bassDuck);
  subOsc.start(t); subOsc.stop(t + dur + release + 0.06);
}

/** Plucked synth arp: two detuned oscillators -> resonant lowpass envelope -> amp decay; sends to delay + reverb. */
function playPluck(ctx, sess, t, freq, o = {}) {
  const {
    gain = 0.16, dur = 0.24, cutoff = 1600, q = 3.2, fdecay = 0.1, attack = 0.003,
    wave1 = 'sawtooth', wave2 = 'sawtooth', detune = 6, rev = 0.16, del = 0.3, pan = 0, dry = 1,
  } = o;
  const mix = gainNode(ctx, 1);
  for (const [wave, det, level] of [[wave1, -detune, 0.6], [wave2, detune, 0.48]]) {
    const osc = ctx.createOscillator();
    osc.type = wave;
    osc.frequency.value = freq;
    osc.detune.value = det;
    const g = gainNode(ctx, level);
    osc.connect(g); g.connect(mix);
    osc.start(t); osc.stop(t + dur + 0.04);
  }
  const filt = biquad(ctx, 'lowpass', cutoff * 2.45, q);
  filt.frequency.setValueAtTime(Math.min(13000, cutoff * 2.45), t);
  filt.frequency.exponentialRampToValueAtTime(Math.max(160, cutoff * 0.5), t + Math.max(0.035, fdecay));
  const amp = gainNode(ctx, 0);
  amp.gain.setValueAtTime(0.0001, t);
  amp.gain.linearRampToValueAtTime(gain, t + attack);
  amp.gain.exponentialRampToValueAtTime(0.0001, t + Math.max(attack + 0.03, dur));
  mix.connect(filt); filt.connect(amp);
  const p = stPanner(ctx, pan);
  amp.connect(p);
  routeOut(p, sess, dry, rev, del);
}

/** FM glass bell + tine partial. */
function playBell(ctx, sess, t, freq, o = {}) {
  const {
    gain = 0.09, dur = 2.0, index = 1.2, ratio = 2.005, pan = 0, rev = 0.5, del = 0.28,
    attack = 0.005, tine = 0.22, lp = 9000, detune = 0,
  } = o;
  const car = ctx.createOscillator();
  car.type = 'sine';
  car.frequency.value = freq;
  car.detune.value = detune;
  const mod = ctx.createOscillator();
  mod.type = 'sine';
  mod.frequency.value = freq * ratio;
  const mg = gainNode(ctx, 0);
  const idx = Math.min(freq * index, 9000);
  mg.gain.setValueAtTime(Math.max(1, idx), t);
  mg.gain.exponentialRampToValueAtTime(Math.max(0.5, idx * 0.06), t + Math.min(0.75, dur * 0.45));
  mod.connect(mg); mg.connect(car.frequency);

  const amp = gainNode(ctx, 0);
  amp.gain.setValueAtTime(0.0001, t);
  amp.gain.linearRampToValueAtTime(gain, t + attack);
  amp.gain.exponentialRampToValueAtTime(gain * 0.32, t + dur * 0.24);
  amp.gain.exponentialRampToValueAtTime(0.0001, t + dur);
  const lpN = biquad(ctx, 'lowpass', lp, 0.6);
  car.connect(lpN); lpN.connect(amp);

  // optional octave tine for glassiness
  if (tine > 0) {
    const tineOsc = ctx.createOscillator();
    tineOsc.type = 'sine';
    tineOsc.frequency.value = freq * 2.004;
    const tg = gainNode(ctx, 0);
    tg.gain.setValueAtTime(0.0001, t);
    tg.gain.linearRampToValueAtTime(gain * tine, t + 0.003);
    tg.gain.exponentialRampToValueAtTime(0.0001, t + dur * 0.46);
    tineOsc.connect(tg); tg.connect(lpN);
    tineOsc.start(t); tineOsc.stop(t + dur * 0.5 + 0.05);
  }
  const p = stPanner(ctx, pan);
  amp.connect(p);
  routeOut(p, sess, 1, rev, del);
  car.start(t); mod.start(t);
  car.stop(t + dur + 0.06); mod.stop(t + dur + 0.06);
}

/** Supersaw-style lead / soft string line: two detuned saws + sine sub, lowpass, sustained envelope. */
function playLead(ctx, sess, t, freq, dur, o = {}) {
  const {
    gain = 0.16, cutoff = 3200, q = 1.1, attack = 0.022, release = 0.24, detune = 7,
    rev = 0.3, del = 0.28, pan = 0, wave = 'sawtooth', sub = 0.22, dry = 1, decayTo = 0.82,
  } = o;
  const filt = biquad(ctx, 'lowpass', cutoff, q);
  filt.frequency.setValueAtTime(Math.max(200, cutoff * 0.72), t);
  filt.frequency.linearRampToValueAtTime(cutoff, t + Math.max(0.03, attack));
  const amp = gainNode(ctx, 0);
  const relStart = Math.max(t + attack, t + dur);
  amp.gain.setValueAtTime(0.0001, t);
  amp.gain.linearRampToValueAtTime(gain, t + attack);
  amp.gain.linearRampToValueAtTime(gain * decayTo, Math.min(relStart, t + attack + Math.min(0.16, dur * 0.5)));
  amp.gain.setValueAtTime(gain * decayTo, relStart);
  amp.gain.linearRampToValueAtTime(0.0001, relStart + release);
  filt.connect(amp);

  for (const [det, pn, level] of [[-detune, -0.38, 0.5], [detune, 0.38, 0.5]]) {
    const osc = ctx.createOscillator();
    osc.type = wave;
    osc.frequency.value = freq;
    osc.detune.value = det;
    const p = stPanner(ctx, pn);
    const g = gainNode(ctx, level);
    osc.connect(g); g.connect(p); p.connect(filt);
    osc.start(t); osc.stop(t + dur + release + 0.07);
  }
  if (sub > 0) {
    const so = ctx.createOscillator();
    so.type = 'sine';
    so.frequency.value = freq * 0.5;
    const sg = gainNode(ctx, sub);
    so.connect(sg); sg.connect(filt);
    so.start(t); so.stop(t + dur + release + 0.07);
  }
  const outPan = stPanner(ctx, pan);
  amp.connect(outPan);
  routeOut(outPan, sess, dry, rev, del);
}

// ============================================================================
//  5. Oracle formant vocalise synthesiser (per-phoneme scheduling)
// ============================================================================

const PRESENCE_BASE_DB = 3.5;   // music master peaking @ 2.8 kHz (0.8 Q)
const PRESENCE_DUCK_DB = -4.8;  // keyed sidechain dip in the 1-4.5 kHz presence zone while the Oracle speaks
function scheduleVoiceDuck(graph, tVoice, duration, depth = VOICE_DUCK) {
  const p = graph.musicDuck.gain;
  const t0 = Math.max(0, tVoice - 0.1);
  p.setValueAtTime(1, t0);
  p.linearRampToValueAtTime(depth, t0 + 0.22);
  p.setValueAtTime(depth, tVoice + duration + 0.08);
  p.linearRampToValueAtTime(1, tVoice + duration + 0.62);
  // Voice-keyed dynamic presence dip: carves the bed's 1-4.5 kHz presence zone slightly further under the Oracle.
  if (graph.musicEQpres) {
    const q = graph.musicEQpres.gain;
    q.setValueAtTime(PRESENCE_BASE_DB, t0);
    q.linearRampToValueAtTime(PRESENCE_DUCK_DB, t0 + 0.22);
    q.setValueAtTime(PRESENCE_DUCK_DB, tVoice + duration + 0.08);
    q.linearRampToValueAtTime(PRESENCE_BASE_DB, tVoice + duration + 0.62);
  }
}

/**
 * Schedule one oracle line into graph.voiceInput at absolute time lineT.
 * Returns { cancel(now), endTime } for live act switching.
 */
function scheduleVoiceLine(ctx, graph, act, lineT, opts = {}) {
  const plan = VOICE_PLANS[act];
  const D = plan.duration;
  const decay = D + 0.35; // natural tail stop offset
  const lineClean = biquad(ctx, 'highpass', 75, 0.6);
  const lineOut = gainNode(ctx, 1);
  lineOut.connect(lineClean);
  lineClean.connect(graph.voiceInput);

  // ---- glottal excitation: saw main + slightly detuned shimmer + sub-octave ----
  const voiceG = gainNode(ctx, 0.0001); // voicing envelope on the glottal path
  const branches = [
    { wave: 'sawtooth', gain: 0.56, mult: 1, detune: 0 },   // glottal buzz
    { wave: 'triangle', gain: 0.74, mult: 1, detune: 0 },   // soft glottal body (mellower, less bit-crushed)
    { wave: 'sawtooth', gain: 0.11, mult: 1, detune: 7 },   // +7 cents halo
    { wave: 'sawtooth', gain: 0.022, mult: 0.5, detune: 0 }, // minimal sub octave (no mud)
  ];
  const glottalOscs = [];
  for (const b of branches) {
    const osc = ctx.createOscillator();
    osc.type = b.wave;
    osc.detune.value = b.detune;
    const g = gainNode(ctx, b.gain);
    osc.connect(g);
    g.connect(voiceG);
    glottalOscs.push({ osc, mult: b.mult });
  }

  // four parallel formant bandpass filters fed by the voiced glottal path
  const formantSum = gainNode(ctx, 1);
  const formants = [
    { f: biquad(ctx, 'bandpass', 500, 4.8), g: gainNode(ctx, 1.0) },
    { f: biquad(ctx, 'bandpass', 1500, 5.8), g: gainNode(ctx, 0.90) },
    { f: biquad(ctx, 'bandpass', 2500, 7.0), g: gainNode(ctx, 0.50) },
    { f: biquad(ctx, 'bandpass', 3500, 6.2), g: gainNode(ctx, 0.15) },
  ];
  for (const { f, g } of formants) {
    voiceG.connect(f);
    f.connect(g);
    g.connect(formantSum);
  }

  // shaped noise path: fricatives, plosive bursts, aspiration and a whisper/breath layer
  const nSrc = ctx.createBufferSource();
  nSrc.buffer = graph.noiseBuf;
  nSrc.loop = true;
  const nFilt = biquad(ctx, 'bandpass', 5000, 1.2);
  const nLP = biquad(ctx, 'lowpass', 4200, 0.7);
  const nGain = gainNode(ctx, 0.0001);
  nSrc.connect(nFilt);
  nFilt.connect(nLP);
  nLP.connect(nGain);
  nGain.connect(formantSum);
  formantSum.connect(lineOut);

  const fParams = formants.map((x) => x.f.frequency);
  voiceG.gain.setValueAtTime(0.0001, lineT);
  nGain.gain.setValueAtTime(0.0001, lineT);
  nFilt.frequency.setValueAtTime(1800, lineT);
  nFilt.Q.setValueAtTime(1.2, lineT);

  // ---- pitch contour schedule ----
  const first = plan.items[0];
  const initF0 = 96;
  for (const { osc, mult } of glottalOscs) {
    osc.frequency.setValueAtTime(initF0 * mult, lineT);
  }
  for (const it of plan.items) {
    if (it.pause) continue;
    const rampT = Math.min(0.05, Math.max(0.02, it.dur * 0.35));
    const tEvent = lineT + it.t + rampT;
    const target = it.f0;
    for (const { osc, mult } of glottalOscs) {
      osc.frequency.linearRampToValueAtTime(target * mult, tEvent);
    }
  }

  const setFormants = (f, t, tau) => {
    formants[0].f.frequency.setTargetAtTime(clamp(f[0], 150, 4500), t, tau);
    formants[1].f.frequency.setTargetAtTime(clamp(f[1], 350, 6500), t, tau);
    formants[2].f.frequency.setTargetAtTime(clamp(f[2], 800, 8500), t, tau);
    formants[3].f.frequency.setTargetAtTime(clamp(3500 + (f[2] - 2500) * 0.3, 2800, 5200), t, tau);
  };

  // prime formants with the first voiced target
  let primed = false;
  for (const it of plan.items) {
    const info = infoFor(it.tok);
    if (info.kind === 'vowel' || info.kind === 'diph') {
      setFormants(info.kind === 'diph' ? info.f0 : info.f, lineT + it.t, 0.012);
      primed = true;
      break;
    }
  }
  if (!primed) setFormants([500, 1500, 2500], lineT, 0.012);

  // ---- per-token articulation / envelope schedule ----
  for (const it of plan.items) {
    const info = infoFor(it.tok);
    const t = lineT + it.t;
    const d = it.dur;

    if (info.pause) {
      // Keep a soft sustained vocalise hum through phrase pauses instead of cutting to silence:
      // smoother musical line and no holes where the bed re-takes the foreground.
      voiceG.gain.setTargetAtTime(0.32, t + 0.015, 0.05);
      nGain.gain.setTargetAtTime(0.002, t + 0.01, 0.03);
      continue;
    }

    if (info.kind === 'vowel' || info.kind === 'diph') {
      const amp = info.stress === 1 ? 0.94 : info.stress === 2 ? 0.86 : 0.80;
      voiceG.gain.setTargetAtTime(amp, t, 0.024);
      if (info.kind === 'diph') {
        setFormants(info.f0, t, 0.04);
        const tMid = t + d * 0.46;
        setFormants(info.f1, tMid, 0.07);
        nFilt.frequency.setTargetAtTime(info.f0[1], t, 0.03);
        nFilt.frequency.setTargetAtTime(info.f1[1], tMid, 0.06);
        nFilt.Q.setTargetAtTime(1.35, t, 0.03);
        nGain.gain.setTargetAtTime(0.0055, t, 0.03);
      } else {
        setFormants(info.f, t, 0.045);
        nFilt.frequency.setTargetAtTime(info.f[1], t, 0.04);
        nFilt.Q.setTargetAtTime(1.3, t, 0.03);
        nGain.gain.setTargetAtTime(0.0048, t, 0.03);
      }
      continue;
    }

    const def = info.def;
    if (info.kind === 'voiced') {
      setFormants(def.f, t, 0.032);
      voiceG.gain.setTargetAtTime(def.av, t, 0.022);
      nFilt.frequency.setTargetAtTime(def.f[1], t, 0.03);
      nFilt.Q.setTargetAtTime(1.2, t, 0.03);
      nGain.gain.setTargetAtTime(0.003, t, 0.03);
      continue;
    }

    if (def.kind === 'fric') {
      setFormants(def.locus, t, 0.018);
      if (def.av > 0) voiceG.gain.setTargetAtTime(def.av, t, 0.02);
      else voiceG.gain.setTargetAtTime(0.0001, t, 0.014);
      nFilt.frequency.setValueAtTime(def.nf, t);
      nFilt.Q.setValueAtTime(def.nq, t);
      nGain.gain.setTargetAtTime(def.an, t + Math.min(0.012, d * 0.1), 0.008);
      // gentle taper at the tail of long fricatives so they do not smear into vowels
      nGain.gain.setTargetAtTime(def.an * 0.72, t + d * 0.8, 0.02);
      continue;
    }

    if (def.kind === 'ustop' || def.kind === 'vstop') {
      const closed = d * def.closed;
      const burstDur = Math.min(0.014, d * 0.17);
      setFormants(def.locus, t, 0.018);
      if (def.kind === 'ustop') voiceG.gain.setTargetAtTime(0.0001, t, 0.012);
      else voiceG.gain.setTargetAtTime(0.03, t, 0.012); // voice bar during closure
      // silence closure
      nGain.gain.setTargetAtTime(0.0008, t, 0.004);

      const tb = t + closed;
      // burst
      nFilt.frequency.setValueAtTime(def.burstF, tb);
      nFilt.Q.setValueAtTime(def.burstQ, tb);
      const burstAmp = def.kind === 'ustop' ? 0.145 : 0.10;
      nGain.gain.setTargetAtTime(burstAmp, tb, 0.002);
      // aspiration
      const ta = tb + burstDur;
      nGain.gain.setTargetAtTime(def.aspG, ta, 0.006);
      nFilt.frequency.setTargetAtTime(def.aspF, ta, 0.012);
      nFilt.Q.setTargetAtTime(def.aspQ, ta, 0.012);
      continue;
    }

    if (def.kind === 'aff') {
      const closed = d * def.closed;
      const tf = t + closed;
      setFormants(def.locus, t, 0.018);
      voiceG.gain.setTargetAtTime(0.0001, t, 0.006);
      nGain.gain.setTargetAtTime(0.0008, t, 0.004);
      // burst into frication
      nFilt.frequency.setValueAtTime(Math.min(7000, def.nf * 1.35), tf);
      nFilt.Q.setValueAtTime(def.nq, tf);
      nGain.gain.setTargetAtTime(def.burstG, tf, 0.002);
      nGain.gain.setTargetAtTime(def.an, tf + 0.012, 0.005);
      nFilt.frequency.setTargetAtTime(def.nf, tf + 0.012, 0.012);
      if (def.av > 0) voiceG.gain.setTargetAtTime(def.av, tf + 0.014, 0.014);
      continue;
    }
  }

  // final release
  const tEnd = lineT + D;
  voiceG.gain.setTargetAtTime(0.0001, tEnd + 0.012, 0.022);
  nGain.gain.setTargetAtTime(0.002, tEnd + 0.012, 0.03);

  // start/stop sources
  for (const { osc } of glottalOscs) {
    osc.start(lineT);
    osc.stop(tEnd + 0.5);
  }
  nSrc.start(lineT, 0);
  nSrc.stop(tEnd + 0.5);

  const sources = [...glottalOscs.map((x) => x.osc), nSrc];
  let cancelled = false;
  const cancel = (now) => {
    if (cancelled) return;
    cancelled = true;
    const p = lineOut.gain;
    holdParam(p, now);
    p.linearRampToValueAtTime(0, now + 0.055);
    const stopAt = Math.max(now + 0.08, lineT + 0.002);
    for (const s of sources) {
      try { s.stop(stopAt); } catch (err) { /* already ended */ }
    }
    setTimeout(() => {
      try { lineOut.disconnect(); lineClean.disconnect(); } catch (err) { /* noop */ }
    }, 450);
  };
  return { cancel, endTime: tEnd, startTime: lineT, duration: D };
}

// ============================================================================
//  6. SFX: surge, transitions, UI
// ============================================================================

const SURGE_NOTES = [
  ['D6', 'F6', 'A6', 'E7', 'A7'],
  ['D6', 'E6', 'A6', 'C7', 'D7'],
  ['D6', 'F6', 'A6', 'C7', 'D7'],
  ['D6', 'F6', 'G#6', 'C#7', 'E7'],
  ['D6', 'F#6', 'A6', 'D7', 'F#7'],
];

/** Rising filtered saw/sine sweep + splash -> sub thump -> shimmering chime arpeggio in key (~1.3 s). */
function playSurge(ctx, graph, act, now) {
  const tx = makeTransient(ctx, graph);
  const t = now + 0.004;
  const root = ACTS[act].chords[0].rootMidi;
  const f0 = hz(root + 12); // e.g. D3-ish, comfortable sweep start
  const f1 = f0 * 4;
  const dur = 0.62;

  // --- rising sweep: saw + sine through an opening lowpass ---
  const filt = biquad(ctx, 'lowpass', 420, 3.8);
  filt.frequency.setValueAtTime(420, t);
  filt.frequency.exponentialRampToValueAtTime(6400, t + dur * 0.93);
  const swAmp = gainNode(ctx, 0);
  swAmp.gain.setValueAtTime(0.0001, t);
  swAmp.gain.exponentialRampToValueAtTime(0.34, t + 0.085);
  swAmp.gain.exponentialRampToValueAtTime(0.22, t + dur * 0.62);
  swAmp.gain.exponentialRampToValueAtTime(0.0001, t + dur + 0.09);
  for (const [wave, lvl, det] of [['sawtooth', 0.62, -6], ['sawtooth', 0.4, 8], ['sine', 0.38, 0]]) {
    const osc = ctx.createOscillator();
    osc.type = wave;
    osc.detune.value = det;
    osc.frequency.setValueAtTime(f0 * (wave === 'sine' ? 2 : 1), t);
    osc.frequency.exponentialRampToValueAtTime(f1 * (wave === 'sine' ? 2 : 1), t + dur * 0.9);
    const g = gainNode(ctx, lvl);
    osc.connect(g); g.connect(filt);
    osc.start(t); osc.stop(t + dur + 0.16);
  }
  filt.connect(swAmp);
  const swPan = stPanner(ctx, 0);
  swAmp.connect(swPan);
  routeOut(swPan, tx, 1, 0.3, 0.14);

  // airy noise whoosh riding the sweep
  const nn = noiseSrc(ctx, tx);
  const nb = biquad(ctx, 'bandpass', 1400, 1.15);
  nb.frequency.setValueAtTime(1400, t);
  nb.frequency.exponentialRampToValueAtTime(8200, t + dur * 0.92);
  const ng = gainNode(ctx, 0);
  ng.gain.setValueAtTime(0.0001, t);
  ng.gain.exponentialRampToValueAtTime(0.11, t + 0.09);
  ng.gain.exponentialRampToValueAtTime(0.0001, t + dur + 0.06);
  nn.connect(nb); nb.connect(ng);
  routeOut(ng, tx, 1, 0.25, 0.1);
  nn.start(t, 0.2); nn.stop(t + dur + 0.12);

  // soft sub thump at the press
  const sub = ctx.createOscillator();
  sub.type = 'sine';
  sub.frequency.setValueAtTime(74, t);
  sub.frequency.exponentialRampToValueAtTime(42, t + 0.075);
  const sg = gainNode(ctx, 0);
  percEnv(sg.gain, t, 0.16, 0.008, 0.30, 0.0001);
  sub.connect(sg);
  routeOut(sg, tx, 1, 0.08, 0);
  sub.start(t); sub.stop(t + 0.42);

  // immediate bright attack at press time: glass ping + airy splash so the surge lands in the upper bands at once
  playBell(ctx, tx, t, hz(root + 36), { gain: 0.13, dur: 0.62, index: 1.25, ratio: 2.005, rev: 0.36, del: 0.28, tine: 0.26, lp: 11000 });
  {
    const sp = noiseSrc(ctx, tx);
    const sf = biquad(ctx, 'bandpass', 3400, 0.8);
    const spg = gainNode(ctx, 0);
    percEnv(spg.gain, t, 0.14, 0.002, 0.17, 0.0001);
    sp.connect(sf); sf.connect(spg); routeOut(spg, tx, 1, 0.3, 0.1);
    sp.start(t, 0.31); sp.stop(t + 0.24);
  }

  // tiny bright splash at the sweep crest
  playCrash(ctx, tx, t + dur * 0.86, { gain: 0.10, decay: 0.55, rev: 0.4, hp: 5000 });

  // shimmering chime arpeggio in the act's key (first notes land inside the attack window)
  const notes = SURGE_NOTES[act].map(hzName);
  const offsets = [0.015, 0.095, 0.185, 0.285, 0.41];
  for (let i = 0; i < notes.length; i++) {
    const tt = t + offsets[i] + 0.02;
    playBell(ctx, tx, tt, notes[i], {
      gain: 0.10 * (i === notes.length - 1 ? 0.9 : 1), dur: 0.9 - i * 0.03, index: 1.15,
      ratio: 3.01, pan: (i % 2 ? 0.36 : -0.36), rev: 0.46, del: 0.36, tine: 0.24, lp: 10200,
    });
  }
}

/** Cinematic act transition: deep impact now + reverse swell into a riser + crash and key-colored sparkle at +0.78 s. */
function playTransition(ctx, graph, fromAct, toAct, now) {
  const tx = makeTransient(ctx, graph);
  const t = now + 0.004;
  playImpact(ctx, tx, t, { gain: 0.21, f0: 92, f1: 34, decay: 1.45, rev: 0.42, wash: 0.1, crash: 0.07 });
  // immediate bright air burst + destination-root ping at t=0 so the switch lands instantly above the sub band
  {
    const sp = noiseSrc(ctx, tx);
    const sf = biquad(ctx, 'bandpass', 2900, 0.7);
    const spg = gainNode(ctx, 0);
    percEnv(spg.gain, t, 0.13, 0.002, 0.34, 0.0001);
    sp.connect(sf); sf.connect(spg); routeOut(spg, tx, 1, 0.35, 0.12);
    sp.start(t, 0.43); sp.stop(t + 0.42);
  }
  {
    const ch0 = ACTS[toAct].chords[0];
    playBell(ctx, tx, t, hz(ch0.arpMidis[ch0.arpMidis.length - 1]), { gain: 0.085, dur: 0.9, index: 1.1, ratio: 2.005, rev: 0.45, del: 0.3, tine: 0.22, lp: 10500 });
  }
  // reverse swell leading into the crash hit
  playReverseSwell(ctx, tx, t, 0.72, { gain: 0.10 });
  // upward riser with slight tail that lands on the new downbeat shimmer
  playRiser(ctx, tx, t + 0.02, 0.7, { gain: 0.125, f0: 460, f1: 7600, q: 1.0, rev: 0.35 });
  const hit = t + 0.74;
  playCrash(ctx, tx, hit, { gain: 0.16, decay: 1.6, rev: 0.42, hp: 4100 });
  // sparkle cluster in the destination key
  const ch = ACTS[toAct].chords[0];
  const top = ch.arpMidis.slice(-4).map((m) => m + 12);
  const notes = top.map((m) => hz(m));
  for (let i = 0; i < notes.length; i++) {
    playBell(ctx, tx, hit + i * 0.055, notes[i], {
      gain: 0.06, dur: 1.15, index: 1.0, ratio: 2.005, pan: i % 2 ? 0.3 : -0.3, rev: 0.48, del: 0.32, tine: 0.2, lp: 10200,
    });
  }
  // soft key-root chime anchoring the new act
  playBell(ctx, tx, hit, hz(ch.rootMidi + 24), { gain: 0.05, dur: 1.4, index: 1.05, ratio: 2.005, rev: 0.5, del: 0.25, tine: 0.2, lp: 10000 });
  void fromAct;
}

/** Subtle UI hover blip: short, quiet sine/chirp. */
function playUiHover(ctx, graph) {
  const t = ctx.currentTime + 0.004;
  const osc = ctx.createOscillator();
  osc.type = 'sine';
  osc.frequency.setValueAtTime(1480, t);
  osc.frequency.exponentialRampToValueAtTime(1860, t + 0.035);
  const g = gainNode(ctx, 0);
  percEnv(g.gain, t, 0.021, 0.004, 0.042, 0.0001);
  osc.connect(g); g.connect(graph.uiBus);
  osc.start(t); osc.stop(t + 0.07);
}

/** Subtle UI click: two-note soft glass tick + tiny airy transient. */
function playUiClick(ctx, graph) {
  const t = ctx.currentTime + 0.004;
  for (const [freq, gain, delay, dur] of [[880, 0.034, 0, 0.055], [1320, 0.022, 0.018, 0.05]]) {
    const osc = ctx.createOscillator();
    osc.type = 'sine';
    const tt = t + delay;
    osc.frequency.setValueAtTime(freq * 0.94, tt);
    osc.frequency.exponentialRampToValueAtTime(freq, tt + 0.02);
    const g = gainNode(ctx, 0);
    percEnv(g.gain, tt, gain, 0.003, dur, 0.0001);
    osc.connect(g); g.connect(graph.uiBus);
    osc.start(tt); osc.stop(tt + dur + 0.04);
  }
  const n = ctx.createBufferSource();
  n.buffer = graph.noiseBuf;
  const h = biquad(ctx, 'bandpass', 3600, 1.2);
  const ng = gainNode(ctx, 0);
  percEnv(ng.gain, t, 0.012, 0.001, 0.018, 0.0001);
  n.connect(h); h.connect(ng); ng.connect(graph.uiBus);
  n.start(t, 0.4); n.stop(t + 0.04);
}

// ============================================================================
//  7. Arrangement engine — one 16th-step trigger function shared by live + offline
// ============================================================================

const BASS8_A = [0, 0, 12, 0, 0, 7, 12, 7];
const BASS8_B = [0, 0, 12, 0, 0, 7, 12, 10];
const BASS8_C = [0, 12, 0, 7, 0, 12, 7, 10];
const ACID_P0 = [0, 0, 12, 0, 0, 7, 12, 0, 0, 0, 12, 7, 0, 12, 10, 12];
const ACID_P1 = [0, 12, 0, 0, 12, 0, 7, 12, 0, 0, 12, 7, 0, 12, 7, 10];
const ACID_P2 = [0, 0, 12, 0, 7, 0, 12, 0, 0, 0, 12, 7, 0, 10, 12, 7];
const ORBIT_ARP_PATTERNS = [
  [0, 1, 2, 3, 2, 1, 2, 3, 0, 1, 2, 3, 4, 3, 2, 1],
  [0, 2, 1, 3, 2, 4, 3, 2, 0, 2, 1, 3, 4, 5, 4, 3],
  [1, 2, 3, 4, 3, 2, 1, 2, 1, 2, 3, 4, 5, 4, 3, 2],
  [0, 1, 2, 3, 4, 3, 2, 1, 0, 1, 2, 3, 5, 4, 3, 2],
];
const RIFT_ARP_PATTERNS = [
  [0, 1, 2, 3, 4, 3, 2, 1, 0, 1, 2, 3, 4, 5, 4, 3],
  [0, 2, 3, 4, 3, 2, 0, 2, 1, 2, 4, 5, 4, 3, 2, 1],
  [4, 3, 2, 1, 2, 3, 4, 5, 4, 3, 2, 1, 0, 1, 2, 3],
];
const AWAKE_ARP_16 = [
  [0, 1, 2, 3, 4, 3, 2, 1, 0, 1, 2, 3, 4, 5, 4, 3],
  [1, 2, 3, 4, 3, 2, 1, 2, 1, 2, 3, 4, 5, 4, 3, 2],
];
const ETERNITY_BELL_PATTERNS = [
  [0, 2, 1, 3, 4, 3, 2, 1],
  [0, 1, 3, 2, 4, 5, 4, 2],
];

function scheduleChordPhrases(ctx, sess, act, chord, chordIdx, bar, time, opts) {
  const A = ACTS[act];
  if (act === 0) {
    // sparse glassy bells (get denser as the 4-bar stages unfold)
    const stage = Math.min(3, Math.floor(bar / 4));
    const patterns = [
      [6, 12, 22, 27],
      [2, 6, 12, 18, 22, 27],
      [2, 6, 9, 12, 16, 22, 25, 27],
      [0, 3, 6, 9, 12, 16, 19, 22, 25, 27, 30],
    ];
    const pat = patterns[stage];
    const bells = chord.bellMidis;
    for (let j = 0; j < pat.length; j++) {
      const tt = time + pat[j] * STEP;
      if (!inHorizon(opts, tt)) continue;
      const note = bells[(j + chordIdx * 2) % bells.length];
      const g = A.bells.gain * (0.84 + 0.08 * stage) * (pat[j] % 4 === 0 ? 1.08 : 0.9);
      playBell(ctx, sess, tt, hz(note), {
        gain: g, dur: A.bells.dur, index: A.bells.index, ratio: A.bells.ratio,
        rev: A.bells.rev, del: A.bells.del, pan: j % 2 ? 0.4 : -0.4, tine: 0.26, lp: 12000,
      });
      if (stage >= 1 && j % 2 === 1) {
        // faint high double-octave glass sparkle
        playBell(ctx, sess, tt + STEP * 0.5, hz(note) * 2, {
          gain: g * 0.42, dur: 1.5, index: 1.1, ratio: 3.005, rev: 0.62, del: 0.32,
          pan: j % 2 ? -0.3 : 0.3, tine: 0.1, lp: 10500,
        });
      }
    }
  } else if (act === 2) {
    // bright hero lead accents from the 2nd two-bar phase onward
    const phase = Math.floor(bar / 2);
    if (phase >= 1 || opts.forceLeads) {
      const c = A.lead;
      const gainScale = phase === 1 ? 0.66 : 0.96;
      for (const l of chord.leadSteps) {
        const tt = time + l.step * STEP;
        if (!inHorizon(opts, tt)) continue;
        playLead(ctx, sess, tt, hz(l.midi), l.dur, {
          gain: c.gain * gainScale * l.vel, cutoff: c.cutoff, q: c.q, attack: c.attack, release: c.release,
          detune: c.detune, rev: c.rev, del: c.del, pan: -0.06, sub: 0.22, wave: 'sawtooth', decayTo: 0.84,
        });
        if (phase >= 4 && l.vel >= 0.9) {
          // high harmony octave on the held hero notes for later passes
          playLead(ctx, sess, tt + 0.012, hz(l.midi + 12), l.dur, {
            gain: c.gain * 0.26 * l.vel, cutoff: c.cutoff + 600, q: 0.9, attack: 0.03, release: 0.22,
            detune: 6, rev: 0.34, del: 0.26, pan: 0.24, sub: 0, wave: 'sawtooth', decayTo: 0.8,
          });
        }
      }
    }
  } else if (act === 4) {
    // soaring soft-string lead from phase 1 onward
    const phase = Math.floor(bar / 2);
    if (phase >= 1 || opts.forceLeads) {
      const c = A.lead;
      const gainScale = phase === 1 ? 0.82 : 1.0;
      for (const l of chord.leadSteps) {
        const tt = time + l.step * STEP;
        if (!inHorizon(opts, tt)) continue;
        playLead(ctx, sess, tt, hz(l.midi), l.dur, {
          gain: c.gain * gainScale * l.vel, cutoff: c.cutoff, q: c.q, attack: c.attack, release: c.release,
          detune: c.detune, rev: c.rev, del: c.del, pan: 0.08, sub: 0.26, wave: 'sawtooth', decayTo: 0.88,
        });
        if (phase >= 3) {
          playLead(ctx, sess, tt + 0.02, hz(l.midi - 12), l.dur, {
            gain: c.gain * 0.34 * l.vel, cutoff: 2200, q: 0.8, attack: 0.12, release: 0.34,
            detune: 8, rev: 0.46, del: 0.18, pan: -0.22, sub: 0, wave: 'sawtooth', decayTo: 0.88,
          });
        }
      }
    }
  }
}

/** Chord-bound layers triggered on the first bar of every chord (pads, choir, drones, shimmer, phrases). */
function triggerChord(ctx, sess, act, chord, chordIdx, bar, time, opts) {
  const A = ACTS[act];
  const CB = A.chordBars;
  const chordDur = CB * BAR;
  switch (act) {
    case 0: {
      const stage = Math.min(3, Math.floor(bar / 4));
      const p = A.pad;
      playPadChord(ctx, sess, time, chordDur, chord.noteMidis, p, 0.92 + 0.09 * stage, 0.86 + 0.055 * stage);
      playSub(ctx, sess, time, chordDur, chord.rootMidi, { gain: 0.12 + 0.012 * stage, attack: 1.3, release: 1.8, rev: 0.12 });
      // softly add a fifth drone an octave up in later stages for cold width
      if (stage >= 1) playSub(ctx, sess, time, chordDur, chord.rootMidi + 19, { gain: 0.046, attack: 1.8, release: 2.0, rev: 0.35 });
      playChoirPad(ctx, sess, time, chordDur, chord.choirMidis, A.choir, 0.72 + 0.12 * stage);
      playShimmer(ctx, sess, time, chordDur, chord.shimmerMidis, 0.105 * (0.72 + 0.16 * stage), { attack: 1.5, release: 1.9, rev: 0.66 });
      scheduleChordPhrases(ctx, sess, act, chord, chordIdx, bar, time, opts);
      break;
    }
    case 1: {
      const phase = Math.floor(bar / 2);
      const k = Math.min(phase, 4);
      const p = A.pad;
      playPadChord(ctx, sess, time, chordDur, chord.noteMidis, p, 0.82 + 0.085 * k, 0.84 + 0.05 * k);
      // long sine sub root enters under the warm pad
      playSub(ctx, sess, time, chordDur, chord.rootMidi, { gain: 0.060 + 0.010 * k, attack: 0.14, release: 0.8, rev: 0.05 });
      if (phase >= 1) {
        // warm choir-like top layer grows gently, using the top chord tones
        const top = chord.noteMidis.slice(-3).map((m) => m + 12);
        playChoirPad(ctx, sess, time, chordDur, top, A.choir, 0.60 + 0.15 * Math.min(phase, 3));
      }
      break;
    }
    case 2: {
      const phase = Math.floor(bar / 2);
      const k = Math.min(phase, 5);
      playPadChord(ctx, sess, time, chordDur, chord.noteMidis, A.pad, 0.86 + 0.06 * k, 0.9 + 0.035 * k);
      scheduleChordPhrases(ctx, sess, act, chord, chordIdx, bar, time, opts);
      break;
    }
    case 3: {
      const loop = Math.floor(bar / 8);
      const tension = chord.name.indexOf('A7b9') === 0 ? 1.12 : 1.0;
      playPadChord(ctx, sess, time, chordDur, chord.noteMidis, A.pad, (0.62 + 0.20 * Math.min(loop, 4)) * tension, 0.96);
      playSub(ctx, sess, time, chordDur, chord.rootMidi, { gain: 0.095, attack: 0.04, release: 0.25, rev: 0.03 });
      break;
    }
    case 4: {
      const phase = Math.floor(bar / 2);
      const k = Math.min(phase, 5);
      playPadChord(ctx, sess, time, chordDur, chord.noteMidis, A.pad, 0.84 + 0.08 * k, 0.74 + 0.075 * k);
      // huge "aah" choir layer; grows across phases but is present from the opening chord
      const choirLevel = 0.46 + 0.165 * Math.min(phase, 4);
      playChoirPad(ctx, sess, time, chordDur, chord.choirMidis, A.choir, choirLevel);
      // extra shimmering octave choir + glass air from phase 1 onward (the finale's growing lift)
      if (phase >= 1) {
        playChoirPad(ctx, sess, time, chordDur, chord.choirMidis.slice(1, 4).map((m) => m + 12), {
          ...A.choir, gain: A.choir.gain * 0.4, rev: 0.62, cutoff: 6800,
        }, Math.min(1, 0.55 + 0.13 * (phase - 2)));
      }
      // Eternity glass air: present from the opening chord, opening up across phases (opens the 5-12 kHz top)
      playShimmer(ctx, sess, time, chordDur, chord.arpMidis.slice(-4).map((m) => m + 12), (phase >= 1 ? 0.086 : 0.055) * (0.55 + 0.18 * Math.min(phase, 4)), { attack: 1.1, release: 1.5, rev: 0.52, panSpread: 0.6 });
      // long noble sub root under the bass pattern
      playSub(ctx, sess, time, chordDur, chord.rootMidi, { gain: 0.044 + 0.008 * Math.min(phase, 4), attack: 0.22, release: 0.8, rev: 0.06 });
      scheduleChordPhrases(ctx, sess, act, chord, chordIdx, bar, time, opts);
      break;
    }
    default:
      break;
  }
}

// ---- Act-specific 16th-step triggers ---------------------------------------

function stepGenesis(ctx, sess, A, bar, s, time, chord, chordIdx, barInChord, opts) {
  // only a far-off sub boom every two bars; everything else unfolds on chord boundaries
  if (s === 0 && bar % 2 === 0) {
    const b = A.boom;
    playKick(ctx, sess, time, { ...b, duck: 0, rev: b.rev, lowpass: 160, far: true });
  }
}

function stepAwakening(ctx, sess, A, bar, s, time, chord, chordIdx, barInChord, opts) {
  const phase = Math.floor(bar / 2); // two-bar phases: 0 breath, 1 arp/ticks, 2 bass+16th arp, 3+ full lift
  const k = Math.min(phase, 4);
  // heartbeat kick: lub-dub twice per bar, spaced >= 2 steps so sidechain ducks never collide
  if (s === 0 || s === 8) {
    playKick(ctx, sess, time, {
      gain: 0.22 + 0.028 * k, f0: 104, f1: 48, pitchTime: 0.06, decay: 0.20, click: 0.14, rev: 0.02,
      duck: 0.56, duckTime: 0.22,
    });
  } else if (s === 2 || s === 10) {
    playKick(ctx, sess, time, {
      gain: 0.12 + 0.018 * k, f0: 90, f1: 48, pitchTime: 0.055, decay: 0.16, click: 0.08, rev: 0.02,
      duck: 0.62, duckTime: 0.2,
    });
  }

  // airy ticks & hats
  if (phase === 0) {
    if (s === 2 || s === 10) playHat(ctx, sess, time, { gain: 0.15, decay: 0.06, hp: 7400, bp: 9600, pan: s === 2 ? -0.2 : 0.2, rev: 0.08, noiseDecay: 0.085 });
  } else if (phase === 1) {
    if (s % 2 === 0) playHat(ctx, sess, time, { gain: s % 4 === 2 ? 0.22 : 0.14, decay: 0.055, hp: 7200, bp: 9600, pan: s % 4 === 2 ? 0.2 : -0.12, rev: 0.06 });
  } else {
    if (s % 2 === 0) {
      const off = s % 4 === 2;
      playHat(ctx, sess, time, { gain: off ? 0.26 : 0.18, decay: off ? 0.16 : 0.055, hp: off ? 6800 : 7500, bp: 9800, pan: off ? 0.22 : -0.14, rev: 0.07 });
    } else {
      playHat(ctx, sess, time, { gain: 0.11 + 0.016 * Math.min(phase, 3), decay: 0.04, hp: 7600, bp: 10200, pan: 0.16, rev: 0.04 });
    }
  }

  // soft arpeggio begins in phase 1 (8ths), becomes 16ths from phase 2
  if (phase >= 1) {
    const c = A.arp;
    const velBase = phase === 1 ? 0.72 : 1.0;
    const pat16 = AWAKE_ARP_16[(bar + Math.floor(phase / 2)) % AWAKE_ARP_16.length];
    const arp = chord.arpMidis;
    const playOne = (idx, tt, vel, octave = 1) => {
      if (!inHorizon(opts, tt)) return;
      const freq = hz(arp[idx % arp.length] + (octave > 1 ? 12 : 0));
      const cutoff = c.cutoff + 190 * k + (vel > 0.9 ? 320 : 0);
      playPluck(ctx, sess, tt, freq, {
        gain: c.gain * velBase * vel * (octave > 1 ? 0.42 : 1), dur: phase >= 2 ? 0.27 : 0.34, cutoff, q: c.q,
        fdecay: c.fdecay, rev: c.rev, del: c.del, pan: (idx % 2 ? 0.26 : -0.26), wave1: 'sawtooth', wave2: 'triangle', detune: 4, attack: 0.005,
      });
    };
    if (phase === 1) {
      const pat8 = [0, 1, 2, 3, 2, 1, 2, 3];
      if (s % 2 === 0) playOne(pat8[(s / 2) % 8], time, s % 4 === 0 ? 0.95 : 0.78);
    } else {
      const idx = pat16[s];
      const vel = s % 4 === 0 ? 1.0 : s % 4 === 2 ? 0.86 : 0.68;
      playOne(idx, time, vel);
      if (phase >= 3 && s % 4 === 2) playOne(idx, time + 0.005, vel * 0.9, 2);
    }
  }

  // filtered warm saw bass enters in phase 1; driving 8ths from phase 2
  if (phase === 1) {
    if (s === 0 || s === 6 || s === 8) {
      const off = s === 6 ? 7 : 0;
      playBass(ctx, sess, time, 0.42, chord.rootMidi + off, {
        gain: 0.15, cutoff: 440 + 60 * k, q: 2.0, envAmt: 2.1, fdecay: 0.16, sub: 0.46, saw: 0.62,
        attack: 0.018, release: 0.1, sustain: 0.85, detune: 3,
      });
    }
  } else if (phase >= 2) {
    if (s % 2 === 0) {
      const idx = s / 2;
      const pat = barInChord === 0 ? [0, 0, 7, 0, 12, 0, 7, 0] : [0, 0, 7, 0, 12, 0, 7, 7];
      const off = pat[idx];
      playBass(ctx, sess, time, 0.215, chord.rootMidi + off, {
        gain: 0.16, cutoff: 500 + 75 * k + (s % 4 === 0 ? 90 : 0), q: 2.1, envAmt: 2.0, fdecay: 0.14,
        sub: 0.46, saw: 0.62, attack: 0.007, release: 0.055, sustain: 0.82, detune: 3,
      });
    }
  }

  // section lift cues: short riser into bar 4, soft crash on the downbeat, tiny fill at bar 7
  if (s === 8 && bar % 4 === 3) {
    playRiser(ctx, sess, time + 0.04, 1.21, { gain: 0.075 + 0.01 * Math.min(phase, 3), f0: 360, f1: 6200, rev: 0.36 });
  }
  if (s === 0 && bar > 0 && bar % 4 === 0) {
    playCrash(ctx, sess, time, { gain: 0.14 + 0.025 * Math.min(phase, 3), decay: 1.5, rev: 0.4, hp: 4600 });
  }
  if (bar % 8 === 7) {
    if (s === 12 || s === 13 || s === 14 || s === 15) {
      const vel = 0.16 + (s - 12) * 0.045;
      playSnare(ctx, sess, time, { gain: vel, tone: 200, toneEnd: 155, decay: 0.12, noiseDecay: 0.1, rev: 0.2, pan: 0.15 });
    }
  }
}

function stepOrbit(ctx, sess, A, bar, s, time, chord, chordIdx, barInChord, opts) {
  const phase = Math.floor(bar / 2);
  const k = Math.min(phase, 5);
  const K = A.kick;
  // four-on-the-floor kick
  if (s % 4 === 0) {
    playKick(ctx, sess, time, { ...K, duck: 0.52, duckTime: 0.22 });
  }
  // crisp clap + snare on 2 and 4
  if (s === 4 || s === 12) {
    playSnare(ctx, sess, time, { gain: 0.37, tone: 188, toneEnd: 148, decay: 0.19, noiseDecay: 0.18, rev: 0.2, toneGain: 0.5, noiseGain: 0.82 });
    playClap(ctx, sess, time - 0.004, { gain: 0.29, decay: 0.145, freq: 1390, q: 1.0, rev: 0.24, spread: 0.48, spacing: 0.0105 });
  }
  // 16th hats / shaker with offbeat open hats from phase 1
  {
    const open = phase >= 1 ? (s === 2 || s === 6 || s === 10 || s === 14) : (s === 14);
    const accent = s % 4 === 0 ? 1.0 : s % 4 === 2 ? 0.84 : 0.55;
    const pan = s % 2 === 0 ? -0.14 : 0.18;
    if (open) {
      playHat(ctx, sess, time, { gain: 0.235 + 0.012 * Math.min(phase, 3), decay: 0.15, hp: 6700, bp: 9600, q: 0.7, pan: -pan, rev: 0.07 });
      playHat(ctx, sess, time, { gain: 0.115, decay: 0.045, hp: 7600, bp: 10400, pan: 0.0, rev: 0.03 });
    } else {
      playHat(ctx, sess, time, { gain: 0.25 * accent, decay: s % 4 === 0 ? 0.065 : 0.045, hp: 7300, bp: 9900, pan, rev: 0.03 });
    }
    // extra ghost shaker 16ths once the groove is fully open
    if (phase >= 3 && s % 2 === 1) {
      playHat(ctx, sess, time + STEP * 0.5, { gain: 0.12, decay: 0.045, hp: 6600, bp: 9000, q: 0.6, pan: 0.25, rev: 0.045 });
    }
  }
  // driving 8th-note bass with filter movement + sidechain pump
  if (s % 2 === 0) {
    const idx = s / 2;
    const B = A.bass;
    const pat = bar % 4 === 3 ? BASS8_C : barInChord === 0 ? BASS8_A : BASS8_B;
    const off = pat[idx];
    const accent = s % 4 === 0 ? 1.0 : 0.9;
    playBass(ctx, sess, time, 0.225, chord.rootMidi + off, {
      gain: B.gain * (0.93 + 0.02 * Math.min(phase, 3)) * accent, cutoff: B.cutoff + 135 * k + (s % 4 === 0 ? 130 : 0),
      q: B.q, envAmt: B.envAmt, fdecay: B.fdecay, sub: B.sub, saw: B.saw, attack: 0.005, release: 0.05, sustain: 0.8, detune: 4,
    });
  }
  // plucked 16th arp with ping-pong delay (+ octave layer from phase 2)
  {
    const C = A.arp;
    const pat = ORBIT_ARP_PATTERNS[(barInChord + Math.floor(phase / 2)) % ORBIT_ARP_PATTERNS.length];
    const idx = s === 15 && bar % 4 === 3 ? pat[14] + 1 : pat[s];
    const arp = chord.arpMidis;
    const vel = s % 4 === 0 ? 1.0 : s % 4 === 2 ? 0.86 : 0.68;
    const tt = time;
    if (inHorizon(opts, tt)) {
      const frequency = hz(arp[Math.min(arp.length - 1, idx)]);
      playPluck(ctx, sess, tt, frequency, {
        gain: C.gain * (0.9 + 0.025 * Math.min(phase, 3)) * vel, dur: phase >= 2 ? 0.25 : 0.22,
        cutoff: C.cutoff + 285 * k + (s % 4 === 0 ? 380 : 0), q: C.q, fdecay: C.fdecay,
        rev: C.rev, del: C.del, pan: s % 2 ? 0.23 : -0.23, wave1: 'sawtooth', wave2: 'sawtooth', detune: 6, attack: 0.003,
      });
      if (phase >= 2 && (phase >= 3 || s % 2 === 0)) {
        playPluck(ctx, sess, tt + 0.003, frequency * 2, {
          gain: C.gain * vel * 0.42 * (phase >= 3 ? 1.0 : 0.78), dur: 0.19,
          cutoff: 2250 + 200 * Math.min(phase, 4) + (s % 4 === 0 ? 350 : 0), q: 3.0, fdecay: 0.075,
          rev: 0.2, del: 0.32, pan: s % 2 ? -0.3 : 0.3, wave1: 'sawtooth', wave2: 'triangle', detune: 5, attack: 0.002,
        });
      }
    }
  }
  // fills, risers, crashes
  if (s === 8 && bar % 4 === 3) {
    playRiser(ctx, sess, time + 0.04, 1.21, { gain: 0.095, f0: 300, f1: 6600, rev: 0.36 });
  }
  if (s === 0 && bar > 0 && bar % 4 === 0) {
    playCrash(ctx, sess, time, { gain: 0.19, decay: 1.65, rev: 0.4, hp: 4300 });
  }
  if (bar % 4 === 3) {
    if (s === 14) playSnare(ctx, sess, time, { gain: 0.22, tone: 205, toneEnd: 160, decay: 0.12, noiseDecay: 0.1, rev: 0.2, pan: -0.12 });
    if (s === 15) { playSnare(ctx, sess, time, { gain: 0.3, tone: 212, toneEnd: 165, decay: 0.12, noiseDecay: 0.11, rev: 0.2, pan: 0.14 }); playTom(ctx, sess, time, { gain: 0.26, f0: 138, f1: 74, decay: 0.2, pan: -0.18, rev: 0.22 }); }
  }
  if (bar % 8 === 7) {
    if (s >= 10 && s <= 15) {
      playSnare(ctx, sess, time, { gain: 0.14 + (s - 10) * 0.04, tone: 200 + (s - 10) * 3, toneEnd: 155, decay: 0.11, noiseDecay: 0.09, rev: 0.18, pan: (s % 2 ? 0.2 : -0.2) });
    }
    if (s === 12) playTom(ctx, sess, time, { gain: 0.32, f0: 128, f1: 68, decay: 0.24, pan: -0.28, rev: 0.24 });
    if (s === 14) playTom(ctx, sess, time, { gain: 0.34, f0: 108, f1: 58, decay: 0.26, pan: 0.28, rev: 0.24 });
  }
}

function stepRift(ctx, sess, A, bar, s, time, chord, chordIdx, barInChord, opts) {
  const loop = Math.floor(bar / 8);
  const local = bar % 8;
  // syncopated heavier kick (min spacing 2 steps = 0.3125 s so sidechain ducks stay clean)
  const kicks = [0, 3, 6, 8, 11, 14];
  if (kicks.includes(s)) {
    const heavy = s === 0 || s === 8;
    playKick(ctx, sess, time, {
      gain: (heavy ? 0.50 : 0.40) + 0.05 * Math.min(loop, 2), f0: 178, f1: 47, pitchTime: 0.048, decay: heavy ? 0.28 : 0.24, click: 0.36,
      clickFreq: 3100, rev: 0.025, duck: heavy ? 0.5 : 0.58, duckTime: 0.21, lowpass: heavy ? 0 : 260,
    });
    if (heavy) {
      // low tom layer reinforces the heaviness
      playTom(ctx, sess, time + 0.008, { gain: 0.11, f0: 96, f1: 54, decay: 0.19, rev: 0.08, click: 0 });
    }
  }
  // aggressive claps & snares on 2 and 4
  if (s === 4 || s === 12) {
    playSnare(ctx, sess, time, {
      gain: 0.42 * (0.86 + 0.09 * Math.min(loop, 2)), tone: 196, toneEnd: 150, decay: 0.17, noiseDecay: 0.16, rev: 0.22, toneGain: 0.50, noiseGain: 0.90,
      bright: 1.12, drive: 1.35,
    });
    playClap(ctx, sess, time - 0.003, { gain: 0.27, decay: 0.135, freq: 1550, q: 0.95, rev: 0.22, spread: 0.5, spacing: 0.0095, hp: 560 });
  }
  // ghost snares add a nervous off-grid urgency
  if (s === 7 && bar % 2 === 1) playSnare(ctx, sess, time, { gain: 0.17, tone: 205, toneEnd: 160, decay: 0.1, noiseDecay: 0.085, rev: 0.16, pan: -0.18, bright: 1.15 });
  if (s === 15 && bar % 2 === 0 && bar % 8 !== 7) playSnare(ctx, sess, time, { gain: 0.19, tone: 208, toneEnd: 162, decay: 0.1, noiseDecay: 0.085, rev: 0.16, pan: 0.18, bright: 1.15 });
  // rolling 16th hats with accented opens; 32nd rolls on turnaround bars
  {
    const accent = s % 4 === 0 ? 1.0 : s % 4 === 2 ? 0.9 : 0.62;
    playHat(ctx, sess, time, { gain: (0.26 + 0.03 * Math.min(loop, 2)) * accent, decay: s % 4 === 2 ? 0.15 : 0.054, hp: s % 4 === 2 ? 7000 : 7500, bp: s % 4 === 2 ? 9700 : 10200, pan: s % 2 ? 0.16 : -0.16, rev: 0.035 });
    if (loop >= 1 && s % 2 === 1) {
      playHat(ctx, sess, time + STEP * 0.5, { gain: 0.115, decay: 0.04, hp: 7800, bp: 10600, pan: s % 2 ? -0.24 : 0.24, rev: 0.03 });
    }
    if (bar % 4 === 3 && s >= 12) {
      playHat(ctx, sess, time + STEP * 0.5, { gain: 0.13, decay: 0.035, hp: 7400, bp: 10000, pan: s % 2 ? 0.28 : -0.28, rev: 0.03 });
    }
  }
  // acid / gritty rolling 16th bass
  {
    const acid = A.acid;
    const pat = bar % 3 === 1 ? ACID_P1 : bar % 3 === 2 ? ACID_P2 : ACID_P0;
    let off = pat[s];
    if (chord.major7 && off === 10) off = 11;
    const accented = s % 4 === 0 || s === 6 || s === 14;
    if (inHorizon(opts, time)) {
      playAcid(ctx, sess, time, 0.122, chord.rootMidi + off, {
        gain: acid.gain * (accented ? 1.12 : 0.9) * (0.80 + 0.12 * Math.min(loop, 2)), cutoff: acid.cutoff + 55 * Math.min(loop, 3) + (accented ? 150 : 0),
        envAmt: acid.envAmt + (accented ? 0.6 : 0), q: acid.q, drive: acid.drive, fdecay: acid.fdecay, sub: acid.sub,
      });
    }
  }
  // urgent harmonic-minor 16th arp
  {
    const C = A.arp;
    const pat = RIFT_ARP_PATTERNS[(bar + local) % RIFT_ARP_PATTERNS.length];
    const arp = chord.arpMidis;
    const idx = Math.min(arp.length - 1, pat[s]);
    const vel = s % 4 === 0 ? 1.0 : s % 4 === 2 ? 0.88 : 0.7;
    const tt = time;
    if (inHorizon(opts, tt)) {
      const frequency = hz(arp[idx]);
      playPluck(ctx, sess, tt, frequency, {
        gain: A.arp.gain * (0.72 + 0.16 * Math.min(loop, 3)) * vel, dur: 0.155, cutoff: 2000 + 260 * Math.min(loop, 3) + (s % 4 === 0 ? 330 : 0),
        q: 4.0, fdecay: 0.055, rev: 0.11, del: 0.21, pan: s % 2 ? 0.27 : -0.27, wave1: 'sawtooth', wave2: 'square', detune: 5, attack: 0.002,
      });
      if (loop >= 1 && s % 2 === 0) {
        playPluck(ctx, sess, tt + 0.003, frequency * 2, {
          gain: 0.085 * vel, dur: 0.12, cutoff: 2700, q: 3.4, fdecay: 0.05, rev: 0.13, del: 0.2,
          pan: s % 2 ? -0.32 : 0.32, wave1: 'sawtooth', wave2: 'square', detune: 4, attack: 0.002,
        });
      }
    }
  }
  // tension cues
  if (s === 8 && bar % 4 === 3) {
    playRiser(ctx, sess, time + 0.04, 1.21, { gain: 0.105, f0: 340, f1: 7200, q: 1.2, rev: 0.34 });
  }
  if (s === 0 && bar > 0 && bar % 4 === 0) {
    playCrash(ctx, sess, time, { gain: 0.18, decay: 1.5, rev: 0.36, hp: 4100 });
  }
  if (s === 0 && bar > 0 && bar % 8 === 0) {
    playImpact(ctx, sess, time, { gain: 0.24, f0: 86, f1: 34, decay: 1.5, wash: 0.1, crash: 0 });
  }
  if (bar % 8 === 7) {
    if (s >= 12 && s <= 15) {
      playSnare(ctx, sess, time, { gain: 0.16 + (s - 12) * 0.065, tone: 200, toneEnd: 150, decay: 0.11, noiseDecay: 0.09, rev: 0.2, pan: (s % 2 ? 0.22 : -0.22), drive: 1.2 });
    }
    if (s === 10) playTom(ctx, sess, time, { gain: 0.3, f0: 124, f1: 64, decay: 0.24, pan: -0.3, rev: 0.22 });
    if (s === 14) playTom(ctx, sess, time, { gain: 0.32, f0: 102, f1: 54, decay: 0.25, pan: 0.3, rev: 0.22 });
  }
}

function stepEternity(ctx, sess, A, bar, s, time, chord, chordIdx, barInChord, opts) {
  const phase = Math.floor(bar / 2);
  const k = Math.min(phase, 5);

  // half-time huge kick pattern: deep kick on 1, softer pickup after the snare, optional 2nd pickup
  if (s === 0) {
    playKick(ctx, sess, time, {
      gain: 0.40 + 0.02 * Math.min(phase, 4), f0: 140, f1: 47, pitchTime: 0.066, decay: 0.36, click: 0.30, rev: 0.06, duck: 0.56, duckTime: 0.23,
    });
  } else if (s === 10 && phase >= 1) {
    playKick(ctx, sess, time, { gain: 0.18, f0: 112, f1: 46, pitchTime: 0.058, decay: 0.27, click: 0.14, rev: 0.035, duck: 0.60, duckTime: 0.22 });
  } else if (s === 14 && phase >= 3) {
    playKick(ctx, sess, time, { gain: 0.17, f0: 102, f1: 45, pitchTime: 0.05, decay: 0.25, click: 0.10, rev: 0.03, duck: 0.64, duckTime: 0.22 });
  }

  // huge reverbed snare + clap on beat 3 (step 8)
  if (s === 8) {
    playSnare(ctx, sess, time, {
      gain: 0.46, tone: 164, toneEnd: 118, decay: 0.27, noiseDecay: 0.30, toneGain: 0.54, noiseGain: 0.94, rev: 0.46, del: 0.1, bright: 1.08,
    });
    playClap(ctx, sess, time - 0.004, { gain: 0.34, decay: 0.24, freq: 1180, q: 0.92, rev: 0.46, spread: 0.52, spacing: 0.0135, hp: 460 });
  }

  // airy shaker / hats: sparse 8ths, ghost 16ths once the lift arrives
  {
    if (s % 2 === 0) {
      const acc = s % 4 === 0 ? 1.0 : 0.72;
      playHat(ctx, sess, time, {
        gain: (0.24 + 0.036 * k) * acc, decay: 0.095, hp: 7800, bp: 9800, q: 0.65,
        pan: s % 4 === 0 ? -0.2 : 0.22, rev: 0.08,
      });
    } else if (phase >= 2) {
      playHat(ctx, sess, time, { gain: 0.135, decay: 0.055, hp: 8200, bp: 10400, pan: s % 4 === 1 ? 0.3 : -0.3, rev: 0.06 });
    }
  }

  // sparkling high bell arpeggio on 8ths + 16th sparkles
  {
    const arp = chord.arpMidis;
    const pat = ETERNITY_BELL_PATTERNS[(barInChord + Math.floor(phase / 2)) % ETERNITY_BELL_PATTERNS.length];
    if (s % 2 === 0) {
      const j = s / 2;
      const idx = pat[j % pat.length];
      const note = arp[idx % arp.length];
      const tt = time;
      if (inHorizon(opts, tt)) {
        const accent = s % 4 === 0;
        playBell(ctx, sess, tt, hz(note), {
          gain: (accent ? 0.34 : 0.26) * (0.78 + 0.09 * k), dur: 1.3 + 0.08 * k, index: 1.55, ratio: 3.005, rev: 0.42, del: 0.34,
          pan: j % 2 ? 0.38 : -0.38, tine: 0.26, lp: 11800,
        });
      }
    }
    if (phase >= 1 && (s === 3 || s === 7 || s === 11 || s === 15)) {
      const tt = time;
      if (inHorizon(opts, tt)) {
        const note = arp[(s * 3 + chordIdx * 2 + 2) % arp.length] + 12;
        playBell(ctx, sess, tt, hz(note), {
          gain: 0.21 + 0.022 * Math.min(phase, 3), dur: 0.86, index: 1.3, ratio: 2.003, rev: 0.42, del: 0.36,
          pan: s % 4 === 3 ? -0.5 : 0.5, tine: 0.18, lp: 12500,
        });
      }
    }
  }

  // noble bass: long root + fifth/octave movement under the half-time drums
  {
    const root = chord.rootMidi;
    const cut = 760 + 70 * k;
    if (s === 0) {
      playBass(ctx, sess, time, 1.48, root, {
        gain: 0.25, cutoff: cut + 140, q: 2.1, envAmt: 2.25, fdecay: 0.45, sub: 0.46, saw: 0.66,
        attack: 0.03, release: 0.28, sustain: 0.86, detune: 4,
      });
    } else if (s === 10 && phase >= 1) {
      playBass(ctx, sess, time, 0.36, root + 7, {
        gain: 0.175, cutoff: cut + 120, q: 2.0, envAmt: 2.0, fdecay: 0.2, sub: 0.46, saw: 0.64, attack: 0.014, release: 0.12, sustain: 0.84, detune: 4,
      });
    } else if (s === 12) {
      playBass(ctx, sess, time, 0.48, root + 12, {
        gain: 0.20, cutoff: cut + 180, q: 2.0, envAmt: 2.0, fdecay: 0.22, sub: 0.46, saw: 0.66, attack: 0.014, release: 0.14, sustain: 0.84, detune: 4,
      });
    } else if (s === 14 && phase >= 2) {
      playBass(ctx, sess, time, 0.22, root + 7, {
        gain: 0.145, cutoff: cut + 100, q: 2.0, envAmt: 1.9, fdecay: 0.16, sub: 0.46, saw: 0.64, attack: 0.012, release: 0.1, sustain: 0.82, detune: 4,
      });
    }
  }

  // majestic lift: riser into bar 4, huge crash + sub impact + shimmer at the downbeat; fill at bar 7
  if (s === 8 && bar % 4 === 3) {
    playReverseSwell(ctx, sess, time, 1.22, { gain: 0.085, hp: 3000 });
    playRiser(ctx, sess, time + 0.04, 1.21, { gain: 0.11, f0: 280, f1: 6400, q: 1.1, rev: 0.38 });
  }
  if (s === 0 && bar > 0 && bar % 4 === 0) {
    playImpact(ctx, sess, time, { gain: 0.24, f0: 86, f1: 34, decay: 1.6, rev: 0.42, wash: 0.1, crash: 0.085 });
    playCrash(ctx, sess, time, { gain: 0.19, decay: 1.9, rev: 0.44, hp: 4100 });
  }
  if (bar % 8 === 7) {
    if (s >= 12 && s <= 13) {
      playSnare(ctx, sess, time, { gain: 0.2 + (s - 12) * 0.12, tone: 200, toneEnd: 150, decay: 0.12, noiseDecay: 0.1, rev: 0.3, pan: 0.16 });
    }
    if (s === 14) playTom(ctx, sess, time, { gain: 0.4, f0: 122, f1: 62, decay: 0.3, pan: -0.26, rev: 0.3 });
    if (s === 15) playTom(ctx, sess, time, { gain: 0.42, f0: 98, f1: 50, decay: 0.34, pan: 0.26, rev: 0.3 });
  }
}

/** Master 16th-step trigger: identical for live scheduler and offline render. */
function triggerStep(ctx, sess, act, step, time, opts = {}) {
  const A = ACTS[act];
  const bar = Math.floor(step / 16);
  const s = step - bar * 16;
  const CB = A.chordBars;
  const chordIdx = Math.floor(bar / CB) % A.chords.length;
  const barInChord = bar % CB;
  const chord = A.chords[chordIdx];
  if (s === 0 && barInChord === 0) {
    triggerChord(ctx, sess, act, chord, chordIdx, bar, time, opts);
  }
  switch (act) {
    case 0: stepGenesis(ctx, sess, A, bar, s, time, chord, chordIdx, barInChord, opts); break;
    case 1: stepAwakening(ctx, sess, A, bar, s, time, chord, chordIdx, barInChord, opts); break;
    case 2: stepOrbit(ctx, sess, A, bar, s, time, chord, chordIdx, barInChord, opts); break;
    case 3: stepRift(ctx, sess, A, bar, s, time, chord, chordIdx, barInChord, opts); break;
    case 4: stepEternity(ctx, sess, A, bar, s, time, chord, chordIdx, barInChord, opts); break;
    default: break;
  }
}

// ============================================================================
//  8. Offline renderer + WAV encoder
// ============================================================================

/**
 * Render one act offline with an OfflineAudioContext using the same graph and scheduler as live playback.
 * @param {object} options
 * @param {number} [options.act=2]         act 0..4
 * @param {number} [options.seconds=12]    render length in seconds
 * @param {boolean} [options.includeVoice=true]
 * @param {number} [options.sampleRate=48000]
 * @param {boolean} [options.voiceOnly=false]  verification helper: render only the oracle line (at 0.35 s)
 * @param {boolean} [options.voiceDry=false]   verification helper: disable vocal reverb/delay
 * @returns {Promise<AudioBuffer>}
 */
export async function renderOffline({ act = 2, seconds = 12, includeVoice = true, sampleRate = 48000, voiceOnly = false, voiceDry = false, duckOnly = false } = {}) {
  const OAC = (typeof globalThis !== 'undefined' && (globalThis.OfflineAudioContext || globalThis.webkitOfflineAudioContext)) || null;
  if (!OAC) throw new Error('OfflineAudioContext is not available in this environment');
  const a = clampAct(act);
  const sr = clamp(Math.round(Number(sampleRate) || 48000), 8000, 96000);
  const secs = clamp(Number(seconds) || 12, 0.25, 180);
  const frames = Math.max(1, Math.ceil(secs * sr));
  const ctx = new OAC(2, frames, sr);
  const graph = buildGraph(ctx, { voiceFxScale: voiceDry ? 0 : 1 });

  if (!voiceOnly) {
    const actStart = 0;
    const sess = createSession(ctx, graph, a, actStart);
    const horizon = secs - 0.02;
    const stepCount = Math.max(1, Math.ceil((horizon - actStart) / STEP));
    for (let n = 0; n < stepCount; n++) {
      triggerStep(ctx, sess, a, n, actStart + n * STEP, { offline: true, horizon });
    }
    // let the act LFO stop safely after the render window
    try { sess.padLFO.stop(secs + 2); } catch (err) { /* noop */ }
  }

  if (duckOnly) {
    // verification helper: music with the vocalise ducking automation only (no voice)
    const line = VOICE_LINES[a];
    scheduleVoiceDuck(graph, line.start, line.duration, voiceDuckForAct(a));
  } else if (includeVoice) {
    const line = VOICE_LINES[a];
    const voiceStart = voiceOnly ? 0.35 : line.start;
    scheduleVoiceLine(ctx, graph, a, voiceStart, {});
    if (!voiceOnly) scheduleVoiceDuck(graph, voiceStart, line.duration, voiceDuckForAct(a));
  }

  // clean ending fade (10 ms) so offline files never end on a click
  const fadeStart = Math.max(0, secs - 0.03);
  graph.offlineFade.gain.setValueAtTime(1, fadeStart);
  graph.offlineFade.gain.linearRampToValueAtTime(0.0001, secs - 0.002);

  return await ctx.startRendering();
}

/**
 * Verification helper: render one interactive SFX offline (surge / transition / hover / click)
 * through the exact production graph so it can be checked for level, clipping and no console errors.
 */
export async function renderOfflineSfx({ kind = 'surge', act = 0, from = 0, to = 1, seconds = 0, sampleRate = 48000 } = {}) {
  const OAC = (typeof globalThis !== 'undefined' && (globalThis.OfflineAudioContext || globalThis.webkitOfflineAudioContext)) || null;
  if (!OAC) throw new Error('OfflineAudioContext is not available in this environment');
  const sr = clamp(Math.round(Number(sampleRate) || 48000), 8000, 96000);
  const defSecs = kind === 'surge' ? 2.8 : kind === 'transition' ? 4.2 : 1.0;
  const secs = clamp(Number(seconds) || defSecs, 0.25, 20);
  const ctx = new OAC(2, Math.max(1, Math.ceil(secs * sr)), sr);
  const graph = buildGraph(ctx, { voiceFxScale: 1 });
  const t = 0.02;
  if (kind === 'surge') playSurge(ctx, graph, clampAct(act), t);
  else if (kind === 'transition') playTransition(ctx, graph, clampAct(from), clampAct(to), t);
  else if (kind === 'hover') playUiHover(ctx, graph);
  else if (kind === 'click') playUiClick(ctx, graph);
  else throw new Error(`Unknown SFX kind: ${kind}`);
  const fadeStart = Math.max(0, secs - 0.03);
  graph.offlineFade.gain.setValueAtTime(1, fadeStart);
  graph.offlineFade.gain.linearRampToValueAtTime(0.0001, secs - 0.002);
  return await ctx.startRendering();
}

/** Encode an AudioBuffer as a 16-bit PCM stereo WAV ArrayBuffer. */
export function bufferToWav(audioBuffer) {
  const channels = 2;
  const frames = audioBuffer.length;
  const sr = audioBuffer.sampleRate;
  const bytesPerSample = 2;
  const dataSize = frames * channels * bytesPerSample;
  const buffer = new ArrayBuffer(44 + dataSize);
  const view = new DataView(buffer);
  const writeStr = (off, str) => {
    for (let i = 0; i < str.length; i++) view.setUint8(off + i, str.charCodeAt(i));
  };
  writeStr(0, 'RIFF');
  view.setUint32(4, 36 + dataSize, true);
  writeStr(8, 'WAVE');
  writeStr(12, 'fmt ');
  view.setUint32(16, 16, true);
  view.setUint16(20, 1, true); // PCM
  view.setUint16(22, channels, true);
  view.setUint32(24, sr, true);
  view.setUint32(28, sr * channels * bytesPerSample, true);
  view.setUint16(32, channels * bytesPerSample, true);
  view.setUint16(34, 16, true);
  writeStr(36, 'data');
  view.setUint32(40, dataSize, true);

  const ch0 = audioBuffer.getChannelData(0);
  const ch1 = audioBuffer.numberOfChannels > 1 ? audioBuffer.getChannelData(1) : ch0;
  const rng = mulberry32(0x7a11);
  let off = 44;
  for (let i = 0; i < frames; i++) {
    for (let c = 0; c < 2; c++) {
      const x = c === 0 ? ch0[i] : ch1[i];
      // TPDF dither (deterministic) before 16-bit quantization
      const d = (rng() - rng()) / 65536;
      const v = clamp(x + d, -1, 1);
      view.setInt16(off, Math.round(v * 32767), true);
      off += 2;
    }
  }
  return buffer;
}

// ============================================================================
//  9. Live AudioEngine
// ============================================================================

const ZERO_BIN_COUNT = 48;

class AudioEngine {
  constructor() {
    this._ctx = null;
    this._graph = null;
    this._session = null;
    this._oldSessions = [];
    this._timer = null;
    this._started = false;
    this._muted = false;
    this._act = 0;
    this._voice = null;
    this._nextStep = 0;
    this._nextStepTime = 0;
    this._freqBytes = null;
    this._bins = new Uint8Array(ZERO_BIN_COUNT);
    this._bandEdges = null;
    this._levels = { level: 0, bass: 0, mid: 0, treble: 0 };
    this._lastSurgeAt = -10;
    this._starting = null;
    this._disposed = false;
    this._ticks = 0;
  }

  get muted() { return this._muted; }
  get act() { return this._act; }
  get started() { return this._started; }

  /** Elapsed seconds in the current AudioContext session, or {available:false} while starting/suspended. */
  getSessionClock() {
    const ctx = this._ctx, sess = this._session;
    if (!ctx || !sess || !this._started) return { available: false, elapsed: 0 };
    if (ctx.state !== 'running') return { available: false, elapsed: 0 };
    return { available: true, elapsed: Math.max(0, ctx.currentTime - sess.startedAt) };
  }

  // ---------------------------------------------------------------- internals
  _ensureTimer() {
    if (this._timer !== null) return;
    this._timer = setInterval(() => this._tick(), TIMER_MS);
  }

  _tick() {
    const ctx = this._ctx;
    const sess = this._session;
    if (!ctx || !sess || ctx.state !== 'running') return;
    try {
      const now = ctx.currentTime;
      // recover gracefully after a throttled background tab: skip missed steps, do not burst
      if (this._nextStepTime < now - 0.3) {
        const behind = Math.ceil((now - this._nextStepTime) / STEP);
        this._nextStep += behind;
        this._nextStepTime += behind * STEP;
        if (this._nextStepTime < now + 0.01) {
          this._nextStepTime = now + 0.02;
        }
      }
      const horizon = now + LOOKAHEAD;
      let guard = 0;
      while (this._nextStepTime < horizon && guard++ < 48) {
        const t = this._nextStepTime;
        if (t >= now - 0.03) {
          triggerStep(ctx, sess, this._act, this._nextStep, t, { offline: false });
        }
        this._nextStep++;
        this._nextStepTime += STEP;
      }
      this._ticks++;
    } catch (err) {
      // never let a scheduling hiccup break the main app; drop this tick
    }
  }

  _fadeOldSession(sess, now, fade = 1.25) {
    if (!sess) return;
    // dry fade + trim-scaled sends (so reverb/delay tails of the old act fade too)
    const f = sess.fade.gain;
    holdParam(f, now);
    f.linearRampToValueAtTime(0, now + fade);
    for (const bus of [sess.rev, sess.del]) {
      const p = bus.gain;
      holdParam(p, now);
      p.linearRampToValueAtTime(0, now + fade);
    }
    try { sess.padLFO.stop(now + fade + 0.15); } catch (err) { /* already stopped */ }
    const cleanup = () => {
      try { sess.fade.disconnect(); } catch (err) { /* noop */ }
      try { sess.dry.disconnect(); } catch (err) { /* noop */ }
      try { sess.rev.disconnect(); } catch (err) { /* noop */ }
      try { sess.del.disconnect(); } catch (err) { /* noop */ }
      try { sess.bassDuck.disconnect(); } catch (err) { /* noop */ }
      try { sess.padLfoGain.disconnect(); } catch (err) { /* noop */ }
      this._oldSessions = this._oldSessions.filter((x) => x !== sess);
    };
    sess.cleanupTimer = setTimeout(cleanup, (fade + 0.35) * 1000);
    this._oldSessions.push(sess);
  }

  _cancelVoice(now) {
    if (this._voice) {
      try { this._voice.cancel(now); } catch (err) { /* noop */ }
      this._voice = null;
    }
    if (this._graph) {
      // release the music duck hold immediately; any future scheduled duck is cancelled
      const p = this._graph.musicDuck.gain;
      holdParam(p, now);
      p.linearRampToValueAtTime(1, now + 0.16);
      if (this._graph.musicEQpres) {
        const q = this._graph.musicEQpres.gain;
        holdParam(q, now);
        q.linearRampToValueAtTime(PRESENCE_BASE_DB, now + 0.16);
      }
    }
  }

  _startActSession(act, startTime) {
    const ctx = this._ctx;
    const graph = this._graph;
    const sess = createSession(ctx, graph, act, startTime);
    this._session = sess;
    this._nextStep = 0;
    this._nextStepTime = startTime;
    // schedule oracle line at start + 2.4 s and duck the music bed while she speaks
    const line = VOICE_LINES[act];
    const vStart = startTime + line.start;
    this._voice = scheduleVoiceLine(ctx, graph, act, vStart, {});
    scheduleVoiceDuck(graph, vStart, line.duration, voiceDuckForAct(act));
    return sess;
  }

  // ---------------------------------------------------------------- public API
  /**
   * Create the AudioContext + master chain (call inside a user gesture) and begin the score for initialAct.
   * Idempotent. Resolves true on success, false when Web Audio is unavailable.
   */
  async start(initialAct = 0) {
    const a = clampAct(initialAct);
    if (this._starting) return this._starting;
    if (this._ctx && this._started && this._ctx.state !== 'closed') {
      // idempotent: resume if needed, keep the existing context, optionally switch act
      if (this._ctx.state === 'suspended') {
        try { await this._ctx.resume(); } catch (err) { /* still blocked; keep silent */ }
      }
      this._ensureTimer();
      if (a !== this._act) this.setAct(a);
      return true;
    }
    const AC = (typeof window !== 'undefined' && (window.AudioContext || window.webkitAudioContext)) || null;
    if (!AC) return false;

    const run = async () => {
      let ctx;
      try {
        ctx = new AC({ latencyHint: 'interactive' });
      } catch (err) {
        try { ctx = new AC(); } catch (err2) { return false; }
      }
      this._disposed = false;
      this._ctx = ctx;
      this._started = true;
      this._act = a;
      this._graph = buildGraph(ctx, { voiceFxScale: 1 });
      const g = this._graph;
      this._freqBytes = new Uint8Array(g.analyser.frequencyBinCount);
      // 48 log-spaced HUD bands, 34 Hz .. 15.5 kHz
      const binHz = (ctx.sampleRate / 2) / g.analyser.frequencyBinCount;
      const edges = [];
      const loHz = 34, hiHz = 15500;
      for (let i = 0; i < ZERO_BIN_COUNT; i++) {
        const f0 = loHz * Math.pow(hiHz / loHz, i / ZERO_BIN_COUNT);
        const f1 = loHz * Math.pow(hiHz / loHz, (i + 1) / ZERO_BIN_COUNT);
        edges.push([clamp(Math.floor(f0 / binHz), 0, g.analyser.frequencyBinCount - 1), clamp(Math.ceil(f1 / binHz), 1, g.analyser.frequencyBinCount)]);
      }
      this._bandEdges = edges;
      this._bins.fill(0);
      this._levels = { level: 0, bass: 0, mid: 0, treble: 0 };

      // muted pref
      const p = g.outGain.gain;
      const now = ctx.currentTime;
      p.cancelScheduledValues(now);
      p.setValueAtTime(this._muted ? 0 : MASTER_OUT, now);

      try {
        if (ctx.state === 'suspended') await ctx.resume();
      } catch (err) { /* autoplay may still block; start() will resume on a later call/gesture */ }

      if (ctx.state === 'closed') { this._ctx = null; this._graph = null; this._started = false; return false; }
      const startTime = ctx.currentTime + 0.05;
      this._startActSession(a, startTime);
      this._ensureTimer();
      this._tick(); // schedule initial steps immediately
      return true;
    };

    this._starting = run().finally(() => { this._starting = null; });
    return this._starting;
  }

  /**
   * Switch the score to act 1..4/0..4 with a short cinematic transition and schedule the new oracle line.
   * Safe no-op before start(); safe with any index (clamped 0..4).
   */
  setAct(index) {
    const a = clampAct(index);
    const ctx = this._ctx;
    if (!ctx || !this._graph || ctx.state === 'closed') {
      this._act = a;
      return;
    }
    const now = ctx.currentTime;
    // ignore duplicate calls fired within milliseconds for the same act (already switching)
    if (this._session && a === this._act && now - this._session.startedAt < 0.12) return;
    const prev = this._session;
    this._act = a;

    // stop/replace the previous oracle and its duck schedule immediately
    this._cancelVoice(now);

    // fade out the old score over ~1.25 s (dry + sends) and let tails ring naturally
    if (prev) this._fadeOldSession(prev, now, 1.25);

    // if a start() is still in flight, it will build the session for this._act shortly
    if (!this._started) return;

    const startTime = now + 0.045;
    this._startActSession(a, startTime);
    // short cinematic transition: impact + reverse swell + riser + crash + destination-key chimes
    try { playTransition(ctx, this._graph, prev ? prev.act : a, a, now); } catch (err) { /* never break visuals */ }
    this._tick();
  }

  /** ~1.3 s interactive power-up SFX in the current act's key. Safe no-op before start. */
  surge() {
    const ctx = this._ctx, g = this._graph;
    if (!ctx || !g || !this._started || ctx.state === 'closed' || this._muted) return;
    const now = ctx.currentTime;
    if (now - this._lastSurgeAt < 0.045) return;
    this._lastSurgeAt = now;
    try { playSurge(ctx, g, this._act, now + 0.006); } catch (err) { /* noop */ }
  }

  /** Very quiet short hover chirp. Safe no-op before start / when muted. */
  uiHover() {
    const ctx = this._ctx, g = this._graph;
    if (!ctx || !g || !this._started || ctx.state !== 'running' || this._muted) return;
    try { playUiHover(ctx, g); } catch (err) { /* noop */ }
  }

  /** Very quiet short click tick. Safe no-op before start / when muted. */
  uiClick() {
    const ctx = this._ctx, g = this._graph;
    if (!ctx || !g || !this._started || ctx.state !== 'running' || this._muted) return;
    try { playUiClick(ctx, g); } catch (err) { /* noop */ }
  }

  setMuted(flag) {
    this._muted = !!flag;
    const ctx = this._ctx, g = this._graph;
    if (!ctx || !g) return;
    try {
      const p = g.outGain.gain;
      const now = ctx.currentTime;
      holdParam(p, now);
      p.setTargetAtTime(this._muted ? 0 : MASTER_OUT, now, 0.012);
    } catch (err) { /* noop */ }
  }

  async suspend() {
    const ctx = this._ctx;
    if (!ctx || ctx.state === 'closed') return;
    try { await ctx.suspend(); } catch (err) { /* noop */ }
  }

  async resume() {
    const ctx = this._ctx;
    if (!ctx || ctx.state === 'closed') return;
    try {
      await ctx.resume();
      this._ensureTimer();
      this._tick();
    } catch (err) { /* noop */ }
  }

  /**
   * Live HUD levels. Returns smoothed { level, bass, mid, treble } (0..1) and a 48-band
   * Uint8Array `bins` (0..255). Zeros of the right shape before start, when suspended, or muted.
   */
  getLevels() {
    const zeros = () => {
      this._bins.fill(0);
      this._levels.level = 0;
      this._levels.bass = 0;
      this._levels.mid = 0;
      this._levels.treble = 0;
      return { level: 0, bass: 0, mid: 0, treble: 0, bins: this._bins };
    };
    const ctx = this._ctx, g = this._graph;
    if (!ctx || !g || !g.analyser || !this._started || ctx.state !== 'running' || this._muted) return zeros();
    try {
      g.analyser.getByteFrequencyData(this._freqBytes);
      const sr = ctx.sampleRate;
      const binsCount = this._freqBytes.length;
      const hzPerBin = (sr / 2) / binsCount;
      const bytes = this._freqBytes;
      const edges = this._bandEdges;
      // 48 log-spaced bands for the HUD
      for (let i = 0; i < ZERO_BIN_COUNT; i++) {
        const [b0, b1] = edges[i];
        let sum = 0, n = 0;
        for (let k = b0; k < b1; k++) { const v = bytes[k] / 255; sum += v * v; n++; }
        const v = n ? Math.sqrt(sum / n) * 1.12 : 0;
        this._bins[i] = Math.min(255, Math.round(v * 255));
      }
      // band means straight from the analyser bins (dB-mapped byte data)
      const rangeMean = (flo, fhi) => {
        const i0 = clamp(Math.floor(flo / hzPerBin), 0, binsCount - 1);
        const i1 = clamp(Math.ceil(fhi / hzPerBin), i0 + 1, binsCount);
        let s = 0;
        for (let k = i0; k < i1; k++) s += bytes[k] / 255;
        return s / Math.max(1, i1 - i0);
      };
      const bassRaw = rangeMean(20, 165);
      const midRaw = rangeMean(180, 2200);
      const trebleRaw = rangeMean(2400, 12500);
      let all = 0;
      for (let i = 0; i < binsCount; i++) { const v = bytes[i] / 255; all += v * v; }
      const levelRaw = Math.sqrt(all / binsCount) * 1.12;
      const toUnit = (v) => clamp((v - 0.06) / 0.84, 0, 1);
      const attack = 0.42, release = 0.1;
      const smooth = (prev, target) => prev + (target - prev) * (target > prev ? attack : release);
      this._levels.level = clamp(smooth(this._levels.level, toUnit(levelRaw)), 0, 1);
      this._levels.bass = clamp(smooth(this._levels.bass, toUnit(bassRaw * 1.08)), 0, 1);
      this._levels.mid = clamp(smooth(this._levels.mid, toUnit(midRaw * 1.08)), 0, 1);
      this._levels.treble = clamp(smooth(this._levels.treble, toUnit(trebleRaw * 1.1)), 0, 1);
      return {
        level: this._levels.level, bass: this._levels.bass, mid: this._levels.mid, treble: this._levels.treble, bins: this._bins,
      };
    } catch (err) {
      return zeros();
    }
  }

  /** Stop timers, fade voices, close the AudioContext and release the graph. Safe to call repeatedly. */
  dispose() {
    this._disposed = true;
    this._started = false;
    if (this._timer !== null) {
      clearInterval(this._timer);
      this._timer = null;
    }
    const ctx = this._ctx;
    const now = ctx && ctx.state !== 'closed' ? ctx.currentTime : 0;
    try { this._cancelVoice(now); } catch (err) { /* noop */ }
    for (const sess of [this._session, ...this._oldSessions]) {
      if (!sess) continue;
      if (sess.cleanupTimer) { try { clearTimeout(sess.cleanupTimer); } catch (err) { /* noop */ } }
      try { sess.fade.gain.cancelScheduledValues(now); sess.fade.gain.setValueAtTime(0, now); } catch (err) { /* noop */ }
      try { sess.rev.gain.setValueAtTime(0, now); sess.del.gain.setValueAtTime(0, now); } catch (err) { /* noop */ }
      try { sess.padLFO.stop(now + 0.02); } catch (err) { /* already stopped */ }
      try { sess.fade.disconnect(); sess.dry.disconnect(); sess.rev.disconnect(); sess.del.disconnect(); } catch (err) { /* noop */ }
    }
    this._session = null;
    this._oldSessions = [];
    this._voice = null;
    this._graph = null;
    this._ctx = null;
    this._freqBytes = null;
    this._bandEdges = null;
    this._bins.fill(0);
    this._levels = { level: 0, bass: 0, mid: 0, treble: 0 };
    if (ctx && ctx.state !== 'closed') {
      try {
        const ret = ctx.close();
        if (ret && typeof ret.catch === 'function') ret.catch(() => {});
      } catch (err) { /* noop */ }
    }
  }
}

export { AudioEngine };
export default AudioEngine;
