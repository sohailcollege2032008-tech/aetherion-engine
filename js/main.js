// ÆTHERION — The Impossible Engine
// Raw WebGL2 renderer, motion system, input, HUD and deep-link API.
// No Three.js. No libraries. No textures. No models. No samples.

import {
  TAU, clamp, lerp, smoothstep, damp, fract, hexToRgb, mixRgb, rgbToCss,
  v3Add, v3Sub, v3Scale, v3Cross, v3Norm, v3Len,
  m4Identity, m4Mul, m4Translate, m4Scale, m4RotX, m4RotY, m4RotZ,
  m4Perspective, m4LookAt, projectPoint,
} from './math.js';
import { createContext, Program, RenderTarget, makeFullscreenVAO, createMesh, addInstanceBuffer } from './gl.js';
import {
  buildSphere, buildTorus, buildCrystal, buildBox, buildHaloQuad,
  buildDiskSeeds, buildDustSeeds, buildStarData, buildStreakSeeds, buildShardSeeds, buildTickSeeds,
} from './geometry.js';
import {
  FS_VS, BG_FS, CORE_VS, CORE_FS, RING_VS, RING_FS, SHARD_VS, SHARD_FS,
  TICK_VS, TICK_FS, HALO_VS, HALO_FS, SHOCK_FS, POINTS_VS, POINTS_FS,
  STARS_VS, STARS_FS, STREAK_VS, STREAK_FS, BRIGHT_FS, DOWNSAMPLE_FS,
  BLUR_FS, COMPOSITE_FS,
} from './shaders.js';
import { ACTS, VEC_MOOD_KEYS, NUM_MOOD_KEYS, WORLD } from './acts.js';

// ---------------------------------------------------------------------------
// Audio module (synthesised locally; dynamic import keeps the visuals alive
// even if audio is blocked by an exotic browser).
// ---------------------------------------------------------------------------
let AudioEngine = null;
let VOICE_LINES = [
  { act: 0, text: 'Before the first light, there was the engine.', start: 2.4, duration: 5.8 },
  { act: 1, text: 'We gave it a heart of fire.', start: 2.4, duration: 4.4 },
  { act: 2, text: 'Every orbit bends the shape of time.', start: 2.4, duration: 5.0 },
  { act: 3, text: 'Step closer. The horizon is listening.', start: 2.4, duration: 5.2 },
  { act: 4, text: 'Made of nothing. Built to be remembered.', start: 2.4, duration: 5.6 },
];
try {
  const mod = await import('./audio.js');
  if (mod && typeof mod.AudioEngine === 'function') AudioEngine = mod.AudioEngine;
  if (mod && Array.isArray(mod.VOICE_LINES)) VOICE_LINES = mod.VOICE_LINES;
} catch (err) {
  console.warn('[ÆTHERION] audio module not available:', err && err.message);
}

const $ = (id) => document.getElementById(id);

// Ring definitions — geometry is generated from these parameters at boot.
const RINGS = [
  // R, r, segU, segV, style, arcCount, arcFraction, arcOffset, glyph, spin, x, y, z, phase, dir
  { R: 2.55, r: 0.072, segU: 240, segV: 24, style: 0, arcCount: 0, arcFrac: 1.0, arcOffset: 0.00, glyph: 1.42, spin: 0.095, x: 1.13, y: 0.30, z: 0.22, phase: 0.4, dir: 1 },
  { R: 1.96, r: 0.036, segU: 220, segV: 18, style: 2, arcCount: 0, arcFrac: 1.0, arcOffset: 0.21, glyph: 1.80, spin: -0.235, x: 0.40, y: -0.42, z: -0.55, phase: 1.7, dir: -1 },
  { R: 2.94, r: 0.046, segU: 240, segV: 20, style: 3, arcCount: 3, arcFrac: 0.70, arcOffset: 0.13, glyph: 1.00, spin: 0.068, x: 1.33, y: 0.10, z: -0.34, phase: 0.0, dir: 1 },
  { R: 2.26, r: 0.052, segU: 220, segV: 22, style: 1, arcCount: 0, arcFrac: 1.0, arcOffset: 0.37, glyph: 1.18, spin: -0.155, x: 0.84, y: 0.65, z: 0.72, phase: 2.6, dir: -1 },
  { R: 3.28, r: 0.022, segU: 240, segV: 14, style: 2, arcCount: 7, arcFrac: 0.44, arcOffset: 0.04, glyph: 1.90, spin: 0.042, x: 0.90, y: 0.80, z: -0.18, phase: 1.1, dir: 1 },
];

class AetherionApp {
  constructor() {
    this.canvas = $('gl');
    this.ctx = createContext(this.canvas);
    if (!this.ctx) {
      this.showFallback('WebGL2 is not available on this device.');
      return;
    }
    this.gl = this.ctx.gl;
    this.hdr = this.ctx.hdr;

    const params = new URLSearchParams(location.search);
    this.dbg = params.get('dbg') || '';
    this.reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    this.finePointer = window.matchMedia('(hover: hover) and (pointer: fine)').matches;
    let glRenderer = '';
    try {
      const dbgInfo = this.gl.getExtension('WEBGL_debug_renderer_info');
      if (dbgInfo) glRenderer = String(this.gl.getParameter(dbgInfo.UNMASKED_RENDERER_WEBGL) || '');
    } catch (err) { /* renderer string is optional */ }
    this.glRenderer = glRenderer;
    this.softwareGL = /swiftshader|llvmpipe|software|softpipe|basic render/i.test(glRenderer);
    const qParam = params.get('quality');
    const knownQ = ['ultra', 'high', 'balanced', 'low', 'soft'];
    const qRaw = qParam ? qParam.toLowerCase() : '';
    this.quality = knownQ.includes(qRaw) ? qRaw : (this.softwareGL ? 'soft' : 'high'); // invalid ?quality= falls back to the detected default tier
    const qualityMap = {
      ultra: { base: 1.0, floor: 1.0, adaptive: false },
      high: { base: 1.0, floor: 0.76, adaptive: params.get('adaptive') !== '0' },
      balanced: { base: 0.86, floor: 0.68, adaptive: true },
      low: { base: 0.62, floor: 0.50, adaptive: params.get('adaptive') === '1' },
      // GPU-less machines (SwiftShader/llvmpipe in VMs, CI, headless review): lighter internal
      // resolution while keeping all five acts, audio and HUD fully functional.
      soft: { base: 0.56, floor: 0.42, adaptive: params.get('adaptive') !== '0' },
    };
    this.qcfg = qualityMap[this.quality];
    this.baseQuality = this.qcfg.base;
    this.renderScale = this.baseQuality;
    this.adaptive = this.qcfg.adaptive;
    this.adaptFloor = this.qcfg.floor;
    this.adaptTimer = 0;
    this.fpsAvg = 60;

    // State
    this.time = 0;
    this.actIndex = 2;
    this.actTime = 3.2;
    this.attract = true;
    this.booting = true;
    this.ready = false;
    this.autoTour = params.get('tour') !== '0' && !this.reducedMotion;
    this.uiHidden = false;
    this.aboutOpen = false;
    this.audioStarted = false;
    this.audioMuted = false;
    this.frameCount = 0;
    this.lastFrame = 0;
    this._audioElapsedPrev = null;
    this._syncActClock = false;
    this.cssW = Math.max(1, innerWidth);
    this.cssH = Math.max(1, innerHeight);
    this.sceneW = 1;
    this.sceneH = 1;

    this.userYaw = 0;
    this.userPitch = 0;
    this.userZoom = 1;
    this.inertiaYaw = 0;
    this.inertiaPitch = 0;
    this.pointers = new Map();
    this.drag = null;
    this.pinch = null;

    this.surge = 0;
    this.flash = 0;
    this.waves = [];
    this.pulse = 0.3;
    this.pulseSynth = 0.3;
    this.audioPart = 0;
    this.captionAct = -1;
    this.captionVisible = false;
    this.idleTimer = 0;
    this.idleMs = 20000;
    this.telemetryClock = 0;
    this.vizBars = new Float32Array(48).fill(0.05);
    this.cursor = { x: innerWidth * 0.5, y: innerHeight * 0.5, tx: innerWidth * 0.5, ty: innerHeight * 0.5, rx: innerWidth * 0.5, ry: innerHeight * 0.5, active: false };
    this.toastTimer = 0;

    // Pre-parse moods
    this.moods = ACTS.map((a) => this.parseMood(a.mood));
    this.moodCur = this.cloneMood(this.moods[2]);

    this.cam = {
      yaw: ACTS[2].camera.yaw, pitch: ACTS[2].camera.pitch, dist: ACTS[2].camera.dist,
      targetX: 0, targetY: ACTS[2].camera.targetY, fov: ACTS[2].camera.fov,
    };
    this.eye = [0, 2, 9];
    this.target = [0, 0, 0];
    this.right = [1, 0, 0];
    this.up = [0, 1, 0];
    this.fwd = [0, 0, -1];
    this.view = m4Identity();
    this.proj = m4Identity();
    this.viewProj = m4Identity();

    // Disk tilt matrix: the accretion braid leans into the halo
    this.diskRotM4 = m4Mul(m4RotZ(-0.11), m4RotX(0.27));
    this.diskRot3 = new Float32Array([
      this.diskRotM4[0], this.diskRotM4[1], this.diskRotM4[2],
      this.diskRotM4[4], this.diskRotM4[5], this.diskRotM4[6],
      this.diskRotM4[8], this.diskRotM4[9], this.diskRotM4[10],
    ]);

    // Audio
    this.audio = null;
    if (AudioEngine) {
      try { this.audio = new AudioEngine(); } catch (err) { console.warn('[ÆTHERION] audio init:', err); }
    }

    this.dom = this.collectDom();
    this.buildChapterButtons();
    // Modal semantics: while the title card is up the HUD behind it is inert.
    this.dom.ui.inert = true;
    this.dom.intro.inert = false;
    this.dom.about.inert = true;

    try {
      this.initGL();
      this.initGeometry();
    } catch (err) {
      console.error('[ÆTHERION] GL init failed:', err);
      this.showFallback(err && err.message ? err.message : 'The engine could not start on this GPU.');
      return;
    }

    this.bindEvents();
    this.dom.html.classList.toggle('has-cursor', this.finePointer);
    this.dom.body.classList.toggle('is-soft', this.softwareGL);
    const touchLike = window.matchMedia('(hover: none), (pointer: coarse)').matches || (navigator.maxTouchPoints > 0 && window.matchMedia('(pointer: coarse)').matches);
    this.dom.body.classList.toggle('is-touch', touchLike);
    this.resize();
    this.applyActUI(2, true);
    this.updateSoundUI();
    this.updateAutoUI();

    // First paint, then remove the boot curtain.
    this.lastFrame = 0;
    requestAnimationFrame((t) => this.tick(t));
  }

  // ------------------------------------------------------------------------
  //  Boot / fallback
  // ------------------------------------------------------------------------
  showFallback(message) {
    document.body.classList.remove('is-intro');
    document.body.classList.add('is-fallback', 'is-ready');
    const fb = $('fallback');
    if (fb) {
      fb.hidden = false;
      const d = $('fallbackDetail');
      if (d) d.textContent = message || '';
    }
    const boot = $('boot');
    if (boot) boot.setAttribute('aria-hidden', 'true');
  }

  collectDom() {
    return {
      html: document.documentElement,
      body: document.body,
      boot: $('boot'),
      bootLog: $('bootLog'),
      intro: $('intro'),
      enterBtn: $('enterBtn'),
      skipBtn: $('skipBtn'),
      ui: $('ui'),
      topbar: $('topbar'),
      soundBtn: $('soundBtn'),
      autoBtn: $('autoBtn'),
      aboutBtn: $('aboutBtn'),
      fullscreenBtn: $('fullscreenBtn'),
      hero: $('hero'),
      heroKicker: $('heroKicker'),
      heroTitle: $('heroTitle'),
      heroQuote: $('heroQuote'),
      heroTag: $('heroTag'),
      heroActIndex: $('heroActIndex'),
      marker: $('coreMarker'),
      markerTag: $('markerTag'),
      markerDist: $('markerDist'),
      caption: $('caption'),
      captionText: $('captionText'),
      captionLabel: $('captionLabel'),
      timeline: $('timeline'),
      chapterEls: [],
      tempValue: $('tempValue'),
      orbitValue: $('orbitValue'),
      fluxValue: $('fluxValue'),
      entropyValue: $('entropyValue'),
      orbitFill: $('orbitFill'),
      fluxFill: $('fluxFill'),
      entropyFill: $('entropyFill'),
      coordsValue: $('coordsValue'),
      phaseValue: $('phaseValue'),
      viz: $('viz'),
      statusDot: $('statusDot'),
      statusText: $('statusText'),
      about: $('about'),
      aboutClose: $('aboutClose'),
      aboutAutoBtn: $('aboutAutoBtn'),
      aboutBackdrop: $('aboutBackdrop'),
      aboutStats: $('aboutStats'),
      toast: $('toast'),
      uiReveal: $('uiReveal'),
      cursorDot: $('cursorDot'),
      cursorRing: $('cursorRing'),
      fallback: $('fallback'),
      fallbackDetail: $('fallbackDetail'),
    };
  }

  buildChapterButtons() {
    const frag = document.createDocumentFragment();
    ACTS.forEach((act, i) => {
      const btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'chapter';
      btn.dataset.act = String(i);
      btn.setAttribute('aria-label', `Act ${act.numeral}: ${act.title}`);
      btn.innerHTML = `
        <span class="chapter-top">
          <span class="chapter-num">${act.numeral}</span>
          <span class="chapter-name">${act.title}</span>
          <span class="chapter-time" data-time>00:00</span>
        </span>
        <span class="chapter-track"><span class="chapter-fill"></span></span>
      `;
      this.dom.timeline.appendChild(btn);
      this.dom.chapterEls.push(btn);
    });
  }

  // ------------------------------------------------------------------------
  //  WebGL setup
  // ------------------------------------------------------------------------
  initGL() {
    const gl = this.gl;
    const P = (vs, fs, label) => new Program(gl, vs, fs, label);
    this.prog = {
      bg: P(FS_VS, BG_FS, 'background'),
      core: P(CORE_VS, CORE_FS, 'core'),
      ring: P(RING_VS, RING_FS, 'ring'),
      shard: P(SHARD_VS, SHARD_FS, 'shard'),
      tick: P(TICK_VS, TICK_FS, 'tick'),
      halo: P(HALO_VS, HALO_FS, 'halo'),
      shock: P(HALO_VS, SHOCK_FS, 'shock'),
      points: P(POINTS_VS, POINTS_FS, 'points'),
      stars: P(STARS_VS, STARS_FS, 'stars'),
      streak: P(STREAK_VS, STREAK_FS, 'streak'),
      bright: P(FS_VS, BRIGHT_FS, 'bright'),
      down: P(FS_VS, DOWNSAMPLE_FS, 'downsample'),
      blur: P(FS_VS, BLUR_FS, 'blur'),
      composite: P(FS_VS, COMPOSITE_FS, 'composite'),
    };

    this.fs = makeFullscreenVAO(gl);

    this.rtScene = new RenderTarget(gl, 4, 4, { hdr: this.hdr, depth: true });
    this.rtB = [];
    this.rtBt = [];
    this.rtBb = [];
    for (let i = 0; i < 3; i++) {
      this.rtB.push(new RenderTarget(gl, 4, 4, { hdr: this.hdr }));
      this.rtBt.push(new RenderTarget(gl, 4, 4, { hdr: this.hdr }));
      this.rtBb.push(new RenderTarget(gl, 4, 4, { hdr: this.hdr }));
    }
    gl.enable(gl.DEPTH_TEST);
    gl.depthFunc(gl.LEQUAL);
    gl.disable(gl.CULL_FACE);
    gl.clearDepth(1.0);
    gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1);
  }

  initGeometry() {
    const gl = this.gl;
    this.fsMode = gl.TRIANGLES;

    this.coreMesh = createMesh(gl, buildSphere(84, 112));
    this.haloMesh = createMesh(gl, buildHaloQuad());

    this.rings = RINGS.map((r) => ({
      ...r,
      mesh: createMesh(gl, buildTorus(r.R, r.r, r.segU, r.segV)),
    }));

    // Shards
    const crystal = buildCrystal();
    const shardSeeds = buildShardSeeds(150, 0x5a4d);
    this.shardMesh = createMesh(gl, crystal);
    addInstanceBuffer(gl, this.shardMesh, 3, shardSeeds.seeds, 4);
    addInstanceBuffer(gl, this.shardMesh, 4, shardSeeds.extra, 4);
    this.shardCount = shardSeeds.count;

    // Tick ring
    const tickSeeds = buildTickSeeds(108, 0x71c4);
    this.tickMesh = createMesh(gl, buildBox());
    addInstanceBuffer(gl, this.tickMesh, 2, tickSeeds.seeds, 4);
    this.tickMesh.count = 36;
    this.tickCount = tickSeeds.count;

    // Point clouds
    this.disk = this.makePointCloud(buildDiskSeeds(6800, 0xa37e));
    this.dust = this.makePointCloud(buildDustSeeds(620, 0xd057));
    this.stars = this.makeStars(buildStarData(1900, 0x57a2));
    this.streaks = this.makeStreaks(buildStreakSeeds(300, 0x57ea));

    // Scratch matrices
    this.mTmpA = m4Identity();
    this.mTmpB = m4Identity();
  }

  makePointCloud({ seeds, extra, count }) {
    const gl = this.gl;
    const vao = gl.createVertexArray();
    gl.bindVertexArray(vao);
    const b1 = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, b1);
    gl.bufferData(gl.ARRAY_BUFFER, seeds, gl.STATIC_DRAW);
    gl.enableVertexAttribArray(0);
    gl.vertexAttribPointer(0, 4, gl.FLOAT, false, 0, 0);
    const b2 = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, b2);
    gl.bufferData(gl.ARRAY_BUFFER, extra, gl.STATIC_DRAW);
    gl.enableVertexAttribArray(1);
    gl.vertexAttribPointer(1, 2, gl.FLOAT, false, 0, 0);
    gl.bindVertexArray(null);
    return { vao, count, buffers: [b1, b2] };
  }

  makeStars({ pos, seeds, count }) {
    const gl = this.gl;
    const vao = gl.createVertexArray();
    gl.bindVertexArray(vao);
    const b1 = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, b1);
    gl.bufferData(gl.ARRAY_BUFFER, pos, gl.STATIC_DRAW);
    gl.enableVertexAttribArray(0);
    gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 0, 0);
    const b2 = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, b2);
    gl.bufferData(gl.ARRAY_BUFFER, seeds, gl.STATIC_DRAW);
    gl.enableVertexAttribArray(1);
    gl.vertexAttribPointer(1, 4, gl.FLOAT, false, 0, 0);
    gl.bindVertexArray(null);
    return { vao, count, buffers: [b1, b2] };
  }

  makeStreaks(data) {
    const gl = this.gl;
    const { seeds, extra, count } = data;
    const vao = gl.createVertexArray();
    gl.bindVertexArray(vao);
    const corners = new Float32Array([-1, -1, 1, -1, 1, 1, -1, -1, 1, 1, -1, 1]);
    const b0 = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, b0);
    gl.bufferData(gl.ARRAY_BUFFER, corners, gl.STATIC_DRAW);
    gl.enableVertexAttribArray(0);
    gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);

    const b1 = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, b1);
    gl.bufferData(gl.ARRAY_BUFFER, seeds, gl.STATIC_DRAW);
    gl.enableVertexAttribArray(1);
    gl.vertexAttribPointer(1, 4, gl.FLOAT, false, 0, 0);
    gl.vertexAttribDivisor(1, 1);

    const b2 = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, b2);
    gl.bufferData(gl.ARRAY_BUFFER, extra, gl.STATIC_DRAW);
    gl.enableVertexAttribArray(2);
    gl.vertexAttribPointer(2, 2, gl.FLOAT, false, 0, 0);
    gl.vertexAttribDivisor(2, 1);
    gl.bindVertexArray(null);
    return { vao, count, buffers: [b0, b1, b2] };
  }

  // ------------------------------------------------------------------------
  //  Sizing & adaptive resolution
  // ------------------------------------------------------------------------
  resize() {
    const w = Math.max(1, window.innerWidth);
    const h = Math.max(1, window.innerHeight);
    this.cssW = w;
    this.cssH = h;
    let dpr = Math.min(window.devicePixelRatio || 1, 2);
    const maxPixels = w < 800 ? 2.0e6 : 3.2e6;
    if (w * h * dpr * dpr > maxPixels) dpr = Math.sqrt(maxPixels / (w * h));
    this.dpr = dpr;
    const cw = Math.max(2, Math.round(w * dpr));
    const ch = Math.max(2, Math.round(h * dpr));
    if (this.canvas.width !== cw) this.canvas.width = cw;
    if (this.canvas.height !== ch) this.canvas.height = ch;
    this.applyRenderScale();
    this.drawCursorSize = 1;
  }

  applyRenderScale() {
    const cw = this.canvas.width, ch = this.canvas.height;
    const sw = Math.max(64, Math.round(cw * this.renderScale));
    const sh = Math.max(64, Math.round(ch * this.renderScale));
    this.sceneW = sw;
    this.sceneH = sh;
    this.rtScene.resize(sw, sh);
    for (let i = 0; i < 3; i++) {
      const bw = Math.max(8, Math.round(sw / (2 << i)));
      const bh = Math.max(8, Math.round(sh / (2 << i)));
      this.rtB[i].resize(bw, bh);
      this.rtBt[i].resize(bw, bh);
      this.rtBb[i].resize(bw, bh);
    }
  }

  // ------------------------------------------------------------------------
  //  Mood parsing / interpolation
  // ------------------------------------------------------------------------
  parseMood(m) {
    const out = {};
    for (const k of VEC_MOOD_KEYS) out[k] = hexToRgb(m[k]);
    for (const k of NUM_MOOD_KEYS) out[k] = m[k];
    return out;
  }
  cloneMood(m) {
    const out = {};
    for (const k of VEC_MOOD_KEYS) out[k] = m[k].slice();
    for (const k of NUM_MOOD_KEYS) out[k] = m[k];
    return out;
  }

  // ------------------------------------------------------------------------
  //  UI: acts, captions, telemetry
  // ------------------------------------------------------------------------
  applyActUI(index, instant = false) {
    const act = ACTS[index];
    const ui = act.ui;
    const root = this.dom.html.style;
    const acc = hexToRgb(ui.accent);
    const acc2 = hexToRgb(ui.accent2);
    root.setProperty('--accent', ui.accent);
    root.setProperty('--accent-2', ui.accent2);
    root.setProperty('--accent-rgb', `${Math.round(acc[0] * 255)}, ${Math.round(acc[1] * 255)}, ${Math.round(acc[2] * 255)}`);
    root.setProperty('--accent2-rgb', `${Math.round(acc2[0] * 255)}, ${Math.round(acc2[1] * 255)}, ${Math.round(acc2[2] * 255)}`);

    const d = this.dom;
    d.heroKicker.textContent = act.kicker;
    d.heroTitle.textContent = act.title;
    d.heroQuote.textContent = act.quote;
    d.heroTag.textContent = act.tag;
    d.heroActIndex.textContent = `${act.numeral} / V`;
    if (d.markerTag) d.markerTag.textContent = `CORE // Æ-0${index + 1}`;

    if (!instant) {
      d.hero.classList.remove('swap');
      void d.hero.offsetWidth;
      d.hero.classList.add('swap');
    }

    d.chapterEls.forEach((el, i) => {
      el.classList.toggle('is-active', i === index);
      el.classList.toggle('is-past', i < index);
      if (i === index) el.setAttribute('aria-current', 'true');
      else el.removeAttribute('aria-current');
    });

    if (d.captionLabel) d.captionLabel.textContent = `THE ORACLE // TRANSMISSION 0${index + 1}`;
    this.captionAct = -1;
    this.captionVisible = false;
    d.caption.classList.remove('is-visible');

    // Drop the spectrum gradient cache so the new act's colour takes over.
    this.vizGrad = null;
    this.vizGradAct = index;
    document.title = `ÆTHERION — ${act.title} · The Impossible Engine`;
  }

  updateSoundUI() {
    const d = this.dom;
    const on = this.audioStarted && !this.audioMuted;
    d.body.classList.toggle('is-muted', !on);
    d.soundBtn.setAttribute('aria-pressed', on ? 'true' : 'false');
    d.soundBtn.setAttribute('aria-label', on ? 'Mute sound (M)' : 'Enable sound (M)');
    const state = d.soundBtn.querySelector('.sound-state');
    if (state) state.textContent = on ? 'SOUND ON' : 'SOUND OFF';
    d.statusText.textContent = this.attract ? 'STANDBY // ATTRACT MODE' : (on ? 'ENGINE ACTIVE // LIVE SYNTHESIS' : 'ENGINE ACTIVE // SILENT');
  }

  updateCaptions() {
    const d = this.dom;
    const line = VOICE_LINES.find((v) => v.act === this.actIndex);
    const local = this.actTime;
    let show = false;
    if (!this.attract && !this.uiHidden && !this.aboutOpen && line) {
      show = local >= (line.start - 0.18) && local <= (line.start + line.duration + 1.25);
    }
    if (show) {
      if (this.captionAct !== this.actIndex) {
        d.captionText.textContent = `“${line.text}”`;
        this.captionAct = this.actIndex;
      }
      if (!this.captionVisible) {
        this.captionVisible = true;
        d.caption.classList.add('is-visible');
      }
    } else if (this.captionVisible) {
      this.captionVisible = false;
      d.caption.classList.remove('is-visible');
    }
    d.body.classList.toggle('caption-on', show);
  }

  updateTelemetry(dt) {
    this.telemetryClock += dt;
    if (this.telemetryClock < 0.075) return;
    this.telemetryClock = 0;
    const d = this.dom;
    const i = this.actIndex;
    const t = this.time;
    const a = this.actTime;
    const p = this.pulse;
    const lv = this.audioStarted && !this.audioMuted ? this.audioLevels || {} : {};

    const temp = Math.round(5200 + [0, 1620, 2410, 4360, 3180][i] + p * 1850 + Math.sin(t * 1.7 + a * 0.3) * 42);
    const orbit = clamp([0.214, 0.438, 0.612, 0.887, 0.703][i] + p * 0.043 + Math.sin(t * 0.8) * 0.004, 0, 9);
    const flux = clamp(0.46 + p * 0.34 + (lv.mid || 0) * 0.22 + Math.sin(t * 1.1 + i) * 0.035, 0.05, 1);
    const entropy = clamp(0.11 + [0.02, 0.16, 0.28, 0.57, 0.08][i] + p * 0.07 + Math.sin(t * 0.6 + 2.0) * 0.02, 0.01, 1);

    d.tempValue.textContent = temp.toLocaleString('en-US');
    d.orbitValue.textContent = `${orbit.toFixed(3)} c`;
    d.fluxValue.textContent = `${Math.round(flux * 100)}%`;
    d.entropyValue.textContent = `${entropy.toFixed(2)}`;
    d.orbitFill.style.transform = `scaleX(${clamp(orbit / 1.05, 0, 1)})`;
    d.fluxFill.style.transform = `scaleX(${flux})`;
    d.entropyFill.style.transform = `scaleX(${entropy})`;
    const az = ((this.cam.yaw * 180 / Math.PI) % 360 + 360) % 360;
    const el = this.cam.pitch * 180 / Math.PI;
    d.coordsValue.textContent = `AZ ${az.toFixed(1)}° · EL +${el.toFixed(1)}°`;
    if (d.phaseValue) d.phaseValue.textContent = `${String(Math.floor(a)).padStart(2, '0')}.${String(Math.floor(fract(a) * 100)).padStart(2, '0')}s`;
  }

  updateTimeline() {
    const act = ACTS[this.actIndex];
    const dur = act.duration;
    const prog = this.attract ? 0 : clamp(this.actTime / dur, 0, 1);
    this.dom.chapterEls.forEach((el, i) => {
      const p = i < this.actIndex ? 1 : i === this.actIndex ? prog : 0;
      el.style.setProperty('--p', p.toFixed(4));
      const timeEl = el.querySelector('[data-time]');
      if (timeEl) {
        const cur = i === this.actIndex ? (this.attract ? 0 : Math.min(this.actTime, ACTS[i].duration)) : (i < this.actIndex ? ACTS[i].duration : 0);
        timeEl.textContent = `${String(Math.floor(cur)).padStart(2, '0')}/${String(ACTS[i].duration).padStart(2, '0')}`;
      }
    });
  }

  drawViz() {
    const cv = this.dom.viz;
    if (!cv || !cv.offsetParent) return;
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    const w = Math.round(cv.clientWidth * dpr);
    const h = Math.round(cv.clientHeight * dpr);
    if (!w || !h) return;
    if (cv.width !== w || cv.height !== h) { cv.width = w; cv.height = h; this.vizGrad = null; }
    const ctx = cv.getContext('2d');
    ctx.clearRect(0, 0, w, h);
    if (!this.vizGrad || this.vizGradAct !== this.actIndex) {
      const ui = ACTS[this.actIndex].ui;
      const g = ctx.createLinearGradient(0, 0, w, 0);
      const c1 = hexToRgb(ui.accent), c2 = hexToRgb(ui.accent2);
      g.addColorStop(0, rgbToCss(c1, 0.22));
      g.addColorStop(0.45, rgbToCss(c1, 0.95));
      g.addColorStop(1, rgbToCss(c2, 0.92));
      this.vizGrad = g;
      this.vizGradAct = this.actIndex;
      this.vizGradW = w;
    }
    const n = this.vizBars.length;
    const gap = Math.max(1.5 * dpr, w * 0.28 / n);
    const bw = (w - gap * (n - 1)) / n;
    ctx.fillStyle = this.vizGrad;
    for (let i = 0; i < n; i++) {
      const v = clamp(this.vizBars[i], 0.03, 1);
      const bh = Math.max(1.5 * dpr, v * (h - 2 * dpr));
      const x = i * (bw + gap);
      ctx.fillRect(x, h - bh, bw, bh);
    }
  }

  // ------------------------------------------------------------------------
  //  Input
  // ------------------------------------------------------------------------
  bindEvents() {
    const d = this.dom;
    window.addEventListener('resize', () => this.resize());
    window.addEventListener('orientationchange', () => setTimeout(() => this.resize(), 120));
    document.addEventListener('visibilitychange', () => { this.lastFrame = 0; });

    // Intro
    d.enterBtn.addEventListener('click', () => this.enter(0));
    d.skipBtn.addEventListener('click', () => this.enter(2));
    const brand = $('brandLink');
    if (brand) {
      brand.addEventListener('click', (e) => {
        e.preventDefault();
        if (this.attract) return;
        this.resetView();
        this.setAct(0);
        this.showToast('ENGINE RESET — ACT I · GENESIS');
      });
    }

    // HUD buttons
    d.timeline.addEventListener('click', (e) => {
      const btn = e.target.closest('.chapter');
      if (!btn) return;
      const i = Number(btn.dataset.act);
      if (Number.isFinite(i)) {
        this.audioClick();
        if (this.attract) this.enter(i);
        else this.userSetAct(i);
      }
    });
    d.soundBtn.addEventListener('click', () => { this.audioClick(); this.toggleMute(); });
    d.autoBtn.addEventListener('click', () => { this.audioClick(); this.toggleAuto(); });
    d.aboutBtn.addEventListener('click', () => { this.audioClick(); this.toggleAbout(true); });
    d.fullscreenBtn.addEventListener('click', () => { this.audioClick(); this.toggleFullscreen(); });
    d.aboutClose.addEventListener('click', () => { this.audioClick(); this.toggleAbout(false); });
    if (d.aboutAutoBtn) d.aboutAutoBtn.addEventListener('click', () => { this.audioClick(); this.toggleAuto(true); });
    d.aboutBackdrop.addEventListener('click', () => this.toggleAbout(false));
    if (d.uiReveal) d.uiReveal.addEventListener('click', () => this.toggleUI(false));

    // Keyboard
    window.addEventListener('keydown', (e) => this.onKey(e));

    // Pointer / drag / pinch / cursor
    window.addEventListener('pointermove', (e) => this.onPointerMoveWindow(e), { passive: true });
    window.addEventListener('pointerdown', (e) => this.onPointerDownWindow(e), { passive: true });
    window.addEventListener('pointerup', (e) => this.onPointerUpWindow(e), { passive: true });
    window.addEventListener('pointercancel', (e) => this.onPointerUpWindow(e), { passive: true });

    this.canvas.addEventListener('pointermove', (e) => this.onCanvasMove(e));
    this.canvas.addEventListener('pointerup', (e) => this.onCanvasUp(e));
    this.canvas.addEventListener('pointercancel', (e) => this.onCanvasUp(e));
    this.canvas.addEventListener('pointerdown', (e) => this.onCanvasDown(e));
    this.canvas.addEventListener('wheel', (e) => this.onWheel(e), { passive: false });
    this.canvas.addEventListener('dblclick', () => { this.resetView(); });
    this.canvas.addEventListener('webglcontextlost', (e) => {
      e.preventDefault();
      this.contextLost = true;
      this.showToast('GRAPHICS CONTEXT LOST — RESTORING');
    });
    this.canvas.addEventListener('webglcontextrestored', () => location.reload());

    // Hover ticks for buttons
    document.addEventListener('pointerover', (e) => {
      const b = e.target.closest && e.target.closest('button');
      if (b && !b.contains(e.relatedTarget)) {
        this.audioHover();
        d.cursorRing.classList.add('is-hover');
      }
    });
    document.addEventListener('pointerout', (e) => {
      const b = e.target.closest && e.target.closest('button');
      if (b && !b.contains(e.relatedTarget)) d.cursorRing.classList.remove('is-hover');
    });

    document.addEventListener('fullscreenchange', () => this.updateFullscreenUI());
  }

  trapFocus(e, container) {
    if (e.key !== 'Tab') return false;
    const els = [...container.querySelectorAll('button:not([disabled]), a[href], input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])')]
      .filter((el) => el instanceof HTMLElement && el.offsetParent !== null && getComputedStyle(el).visibility !== 'hidden');
    if (!els.length) return false;
    const first = els[0], last = els[els.length - 1];
    const ae = document.activeElement;
    if (!container.contains(ae)) {
      e.preventDefault();
      (e.shiftKey ? last : first).focus();
      return true;
    }
    if (e.shiftKey && (ae === first || ae === container)) { e.preventDefault(); last.focus(); return true; }
    if (!e.shiftKey && ae === last) { e.preventDefault(); first.focus(); return true; }
    return false;
  }

  onKey(e) {
    const tag = (e.target && e.target.tagName) || '';
    const typing = tag === 'INPUT' || tag === 'TEXTAREA';
    if (typing) return;
    const key = e.key;
    const code = e.code;

    if (this.aboutOpen) {
      if (this.trapFocus(e, this.dom.about)) return;
      if (key === 'Escape' || key === 'i' || key === 'I') { e.preventDefault(); this.toggleAbout(false); }
      return;
    }

    if (this.attract) {
      if (this.trapFocus(e, this.dom.intro)) return;
      if (key === 'Enter' || code === 'Space') {
        const ae = document.activeElement;
        // Let a focused button perform its own native activation (Enter the Engine / Skip prologue).
        if (ae && ae.tagName === 'BUTTON') return;
        e.preventDefault();
        this.enter(0);
      } else if (key === '3') {
        e.preventDefault();
        this.enter(2);
      }
      return;
    }

    if (code === 'Space') {
      const ae = document.activeElement;
      if (ae && ae.tagName === 'BUTTON') return; // don't hijack keyboard activation
      e.preventDefault();
      this.doSurge();
    } else if (key >= '1' && key <= '5') {
      this.userSetAct(Number(key) - 1);
    } else if (key === 'ArrowRight') {
      this.userSetAct((this.actIndex + 1) % ACTS.length);
    } else if (key === 'ArrowLeft') {
      this.userSetAct((this.actIndex + ACTS.length - 1) % ACTS.length);
    } else if (key === 'm' || key === 'M') {
      this.toggleMute();
    } else if (key === 'h' || key === 'H') {
      this.toggleUI(!this.uiHidden);
    } else if (key === 'a' || key === 'A') {
      this.toggleAuto(true);
    } else if (key === 'r' || key === 'R') {
      this.resetView();
    } else if (key === 'f' || key === 'F') {
      this.toggleFullscreen();
    } else if (key === 'i' || key === 'I' || key === '?') {
      this.toggleAbout(true);
    } else if (key === 'Escape') {
      if (this.uiHidden) this.toggleUI(false);
    }
    this.noteActivity();
  }

  onPointerMoveWindow(e) {
    if (!this.finePointer || e.pointerType === 'touch') return;
    const c = this.cursor;
    c.tx = e.clientX; c.ty = e.clientY;
    if (!c.active) {
      c.active = true;
      c.x = c.tx; c.y = c.ty; c.rx = c.tx; c.ry = c.ty;
      this.dom.cursorDot.classList.add('is-active');
      this.dom.cursorRing.classList.add('is-active');
    }
    this.noteActivity();
  }

  onPointerDownWindow(e) {
    if (!this.finePointer || e.pointerType === 'touch') return;
    this.dom.cursorRing.classList.add('is-down');
    this.noteActivity();
  }

  onPointerUpWindow(e) {
    this.dom.cursorRing.classList.remove('is-down');
  }

  onCanvasDown(e) {
    if (this.attract || this.aboutOpen) return;
    if (e.button !== undefined && e.button !== 0 && e.pointerType === 'mouse') return;
    try { this.canvas.setPointerCapture(e.pointerId); } catch (err) { /* ignore */ }
    this.pointers.set(e.pointerId, { x: e.clientX, y: e.clientY });
    this.noteActivity();
    if (this.pointers.size === 1) {
      this.drag = {
        id: e.pointerId, sx: e.clientX, sy: e.clientY, lx: e.clientX, ly: e.clientY,
        start: performance.now(), moved: 0, pinch: false, lastT: performance.now(),
      };
      this.inertiaYaw = 0;
      this.inertiaPitch = 0;
      this.drag.velYaw = 0;
      this.drag.velPitch = 0;
    } else if (this.pointers.size === 2) {
      const pts = [...this.pointers.values()];
      const dx = pts[0].x - pts[1].x, dy = pts[0].y - pts[1].y;
      this.pinch = { dist: Math.hypot(dx, dy) || 1, zoom: this.userZoom };
      if (this.drag) { this.drag.pinch = true; this.drag.moved = 30; }
    }
    this.dom.body.classList.add('is-dragging');
  }

  onCanvasMove(e) {
    if (!this.pointers.has(e.pointerId)) return;
    const p = this.pointers.get(e.pointerId);
    const px = p.x, py = p.y;
    p.x = e.clientX; p.y = e.clientY;

    if (this.pointers.size === 2 && this.pinch) {
      const pts = [...this.pointers.values()];
      const dx = pts[0].x - pts[1].x, dy = pts[0].y - pts[1].y;
      const d = Math.hypot(dx, dy) || 1;
      this.userZoom = clamp(this.pinch.zoom * (this.pinch.dist / d), 0.56, 1.56);
      return;
    }
    if (!this.drag || this.drag.id !== e.pointerId) return;
    const dx = e.clientX - px, dy = e.clientY - py;
    const now = performance.now();
    const dt = Math.max(8, now - this.drag.lastT);
    this.drag.lastT = now;
    this.drag.moved += Math.hypot(dx, dy);
    this.drag.lx = e.clientX; this.drag.ly = e.clientY;
    const kY = 0.0044, kP = 0.0028;
    this.userYaw -= dx * kY;
    this.userPitch = clamp(this.userPitch + dy * kP, -0.20, 0.42);
    this.drag.velYaw = lerp(this.drag.velYaw || 0, -(dx * kY) / (dt / 16.67), 0.35);
    this.drag.velPitch = lerp(this.drag.velPitch || 0, (dy * kP) / (dt / 16.67), 0.35);
  }

  onCanvasUp(e) {
    if (!this.pointers.has(e.pointerId)) return;
    this.pointers.delete(e.pointerId);
    try { this.canvas.releasePointerCapture(e.pointerId); } catch (err) { /* ignore */ }
    const now = performance.now();
    if (this.pointers.size === 0) {
      const drag = this.drag;
      if (drag && !drag.pinch && drag.moved < 7 && now - drag.start < 420) {
        this.doSurge();
      } else if (drag && !drag.pinch && now - drag.start < 420) {
        this.inertiaYaw = clamp(drag.velYaw || 0, -0.045, 0.045);
        this.inertiaPitch = clamp(drag.velPitch || 0, -0.018, 0.018);
      }
      this.drag = null;
      this.pinch = null;
      this.dom.body.classList.remove('is-dragging');
    } else if (this.pointers.size === 1) {
      // lift one finger from a pinch: continue as a drag with the remaining pointer
      this.pinch = null;
      const [id, p] = [...this.pointers.entries()][0];
      this.drag = { id, sx: p.x, sy: p.y, lx: p.x, ly: p.y, start: performance.now(), moved: 30, pinch: true, lastT: now, velYaw: 0, velPitch: 0 };
    }
  }

  onWheel(e) {
    if (this.attract || this.aboutOpen) return;
    e.preventDefault();
    const dy = e.deltaMode === 1 ? e.deltaY * 16 : e.deltaY;
    this.userZoom = clamp(this.userZoom * Math.exp(dy * 0.00082), 0.56, 1.56);
    this.noteActivity();
  }

  // ------------------------------------------------------------------------
  //  Actions
  // ------------------------------------------------------------------------
  enter(index = 0) {
    if (!this.attract) { if (index !== this.actIndex) this.setAct(index); return; }
    const i = clamp(index | 0, 0, ACTS.length - 1);
    this.attract = false;
    this.dom.body.classList.remove('is-intro');
    this.dom.body.classList.add('is-entered');
    this.dom.intro.setAttribute('aria-hidden', 'true');
    this.dom.intro.inert = true;
    this.dom.ui.inert = false;
    this.actIndex = i;
    this.actTime = 0;
    this._audioElapsedPrev = null;
    this._syncActClock = true;
    this.captionAct = -1;
    this.captionVisible = false;
    this.applyActUI(i, false);
    this.startAudioFor(i);
    this.triggerSurge(0.82, { wave: true, flash: 0.10 });
    this.updateSoundUI();
    this.noteActivity();
    if (document.activeElement && document.activeElement.blur) document.activeElement.blur();
  }

  startAudioFor(index) {
    if (!this.audio) return Promise.resolve(false);
    try {
      const res = this.audio.start(index);
      this.audioStarted = true;
      this.audioMuted = false;
      // audio.start(act) already starts that act's score and schedules its oracle line.
      return Promise.resolve(res).then((ok) => {
        if (ok === false) {
          this.audioStarted = false;
          this.updateSoundUI();
          return false;
        }
        return true;
      }).catch((err) => {
        console.warn('[ÆTHERION] audio start failed:', err);
        this.audioStarted = false;
        this.updateSoundUI();
        return false;
      });
    } catch (err) {
      console.warn('[ÆTHERION] audio start failed:', err);
      this.audioStarted = false;
      this.updateSoundUI();
      return Promise.resolve(false);
    }
  }

  userSetAct(index) {
    const i = ((index % ACTS.length) + ACTS.length) % ACTS.length;
    const wasAuto = this.autoTour;
    if (wasAuto) this.autoTour = false;
    this.setAct(i, { syncAudio: this.audioStarted });
    this.updateAutoUI();
    if (wasAuto) this.showToast('CINEMATIC TOUR PAUSED · YOU DRIVE — PRESS A OR USE MANIFESTO TO RESUME', 3200);
  }

  setAct(index, opts = {}) {
    const i = ((index % ACTS.length) + ACTS.length) % ACTS.length;
    this.actIndex = i;
    this.actTime = Number.isFinite(opts.atTime) ? Math.max(0, opts.atTime) : 0;
    this._audioElapsedPrev = null;
    this._syncActClock = (opts.syncAudio !== false && !!this.audio && this.audioStarted);
    this.captionAct = -1;
    this.captionVisible = false;
    this.applyActUI(i, false);
    if (opts.syncAudio !== false && this.audio && this.audioStarted) {
      try { this.audio.setAct(i); } catch (err) { console.warn('[ÆTHERION] setAct audio:', err); }
    }
    if (opts.surge !== false) this.triggerSurge(0.86, { wave: true, flash: 0.10 });
    this.noteActivity();
  }

  doSurge() {
    if (this.attract || this.aboutOpen) return;
    this.triggerSurge(1.0, { wave: true, flash: 0.09 });
    if (this.audio && typeof this.audio.surge === 'function') {
      try { this.audio.surge(); } catch (err) { /* ignore */ }
    }
    if (navigator.vibrate) { try { navigator.vibrate(12); } catch (err) { /* ignore */ } }
    this.noteActivity();
  }

  triggerSurge(strength = 1, opts = {}) {
    const s = clamp(strength, 0, 1.5);
    this.surge = Math.max(this.surge, s);
    if (opts.flash) this.flash = Math.max(this.flash, opts.flash);
    if (opts.wave !== false) {
      this.waves.push({ t: 0, dur: 1.42, gain: 0.72 + 0.28 * s });
      if (this.waves.length > 5) this.waves.shift();
    }
    const body = this.dom.body;
    body.classList.remove('is-surging');
    void body.offsetWidth;
    body.classList.add('is-surging');
    clearTimeout(this._surgeClsTimer);
    this._surgeClsTimer = setTimeout(() => body.classList.remove('is-surging'), 900);
  }

  toggleMute() {
    if (!this.audio) {
      this.showToast('AUDIO UNAVAILABLE IN THIS BROWSER');
      return;
    }
    if (!this.audioStarted) {
      this.audioMuted = false;
      const pending = this.startAudioFor(this.actIndex);
      // Do not announce "armed" before the AudioContext actually starts; report the real outcome.
      Promise.resolve(pending).then((ok) => {
        if (ok) {
          this.audioMuted = false;
          this.updateSoundUI();
          this.showToast('SOUND ON');
        } else {
          this.audioStarted = false;
          this.audioMuted = false;
          this.updateSoundUI();
          this.showToast('AUDIO UNAVAILABLE IN THIS BROWSER');
        }
      });
      return;
    }
    this.audioMuted = !this.audioMuted;
    try { this.audio.setMuted(this.audioMuted); } catch (err) { /* ignore */ }
    this.updateSoundUI();
    this.showToast(this.audioMuted ? 'SOUND MUTED' : 'SOUND ON');
  }

  updateAutoUI() {
    const d = this.dom;
    d.autoBtn.setAttribute('aria-pressed', this.autoTour ? 'true' : 'false');
    const v = d.autoBtn.querySelector('.auto-state');
    if (v) v.textContent = this.autoTour ? 'AUTO ON' : 'AUTO OFF';
    if (d.aboutAutoBtn) {
      d.aboutAutoBtn.setAttribute('aria-pressed', this.autoTour ? 'true' : 'false');
      d.aboutAutoBtn.textContent = this.autoTour ? 'AUTO TOUR · ON' : 'AUTO TOUR · OFF';
    }
  }

  toggleAuto(announce = true) {
    this.autoTour = !this.autoTour;
    this.updateAutoUI();
    if (announce) this.showToast(this.autoTour ? 'CINEMATIC TOUR — RESUMED' : 'CINEMATIC TOUR — PAUSED · YOU DRIVE');
    this.noteActivity();
  }

  toggleUI(force) {
    const next = typeof force === 'boolean' ? force : !this.uiHidden;
    this.uiHidden = next;
    this.dom.body.classList.toggle('ui-hidden', next);
    if (next) this.showToast('INTERFACE HIDDEN — PRESS H TO RESTORE');
    this.noteActivity();
  }

  toggleAbout(open) {
    const next = typeof open === 'boolean' ? open : !this.aboutOpen;
    this.aboutOpen = next;
    this.dom.body.classList.toggle('about-open', next);
    this.dom.about.classList.toggle('is-open', next);
    this.dom.about.setAttribute('aria-hidden', next ? 'false' : 'true');
    this.dom.about.inert = !next;
    this.dom.ui.inert = next;
    if (next) {
      this.updateAutoUI();
      this.dom.aboutClose.focus({ preventScroll: true });
    } else {
      // Chrome still treats the just-un-inerted HUD as inert for focus in the same task; defer a frame.
      requestAnimationFrame(() => {
        if (!this.aboutOpen) this.dom.aboutBtn.focus({ preventScroll: true });
      });
    }
    this.noteActivity();
  }

  async toggleFullscreen() {
    try {
      if (!document.fullscreenElement) {
        await document.documentElement.requestFullscreen();
      } else {
        await document.exitFullscreen();
      }
    } catch (err) {
      this.showToast('FULLSCREEN UNAVAILABLE');
    }
    this.updateFullscreenUI();
  }

  updateFullscreenUI() {
    const on = !!document.fullscreenElement;
    this.dom.fullscreenBtn.setAttribute('aria-pressed', on ? 'true' : 'false');
    const s = this.dom.fullscreenBtn.querySelector('.fs-state');
    if (s) s.textContent = on ? 'EXIT FS' : 'FULLSCREEN';
  }

  resetView() {
    this.userYaw = 0;
    this.userPitch = 0;
    this.userZoom = 1;
    this.inertiaYaw = 0;
    this.inertiaPitch = 0;
    this.showToast('VIEW RECALIBRATED');
  }

  audioHover() { if (this.audio && typeof this.audio.uiHover === 'function') { try { this.audio.uiHover(); } catch (err) { /* ignore */ } } }
  audioClick() { if (this.audio && typeof this.audio.uiClick === 'function') { try { this.audio.uiClick(); } catch (err) { /* ignore */ } } }

  showToast(text, ms = 1900) {
    const el = this.dom.toast;
    if (!el) return;
    el.textContent = text;
    el.classList.add('is-visible');
    clearTimeout(this.toastTimer);
    this.toastTimer = setTimeout(() => el.classList.remove('is-visible'), ms);
  }

  noteActivity() {
    if (this.idleTimer) clearTimeout(this.idleTimer);
    this.dom.body.classList.remove('ui-dim');
    if (this.attract) return;
    this.idleTimer = setTimeout(() => {
      if (!this.attract && !this.aboutOpen && !this.uiHidden) this.dom.body.classList.add('ui-dim');
    }, this.idleMs);
  }

  // ------------------------------------------------------------------------
  //  Frame
  // ------------------------------------------------------------------------
  tick(now) {
    requestAnimationFrame((t) => this.tick(t));
    if (this.contextLost) return;
    if (!this.lastFrame) this.lastFrame = now;
    const rawDt = (now - this.lastFrame) / 1000;
    this.lastFrame = now;
    const dt = clamp(rawDt, 0.001, 0.1);
    // Once entered, the act/caption clock is driven by the actual AudioContext session clock so
    // captions, auto-tour and the vocalise stay locked even if the audio sink starts late or the
    // software renderer stalls. Attract mode (no audio) uses wall time.
    const snapClock = this.dbg.includes('snap');
    let clockDt = snapClock ? dt : clamp(rawDt, 0.001, 30.0);
    if (!snapClock && !this.attract && this.audioStarted && this.audio && typeof this.audio.getSessionClock === 'function') {
      const sc = this.audio.getSessionClock();
      if (sc && sc.available) {
        const prev = this._audioElapsedPrev;
        if (prev === null || sc.elapsed < prev) {
          // First frame of a freshly entered/synced audio session: jump straight to the audio session's elapsed
          // time so a slow first frame on a software renderer cannot drop the opening interval.
          if (this._syncActClock) { this.actTime = sc.elapsed; this._syncActClock = false; }
          clockDt = 0;
        } else {
          clockDt = clamp(sc.elapsed - prev, 0, 30.0);
        }
        this._audioElapsedPrev = sc.elapsed;
      } else {
        // Audio session exists but is starting/suspended: freeze the act clock with it.
        this._audioElapsedPrev = null;
        clockDt = 0;
      }
    } else if (this.attract) {
      this._audioElapsedPrev = null;
      this._syncActClock = false;
    }

    this.time += dt;

    // Act clock / auto tour (auto-tour waits while the Manifesto modal is open; audio keeps playing)
    if (this.attract) {
      this.actTime += clockDt;
      if (this.actTime > 120) this.actTime = 3.2;
    } else {
      this.actTime += clockDt;
      const dur = ACTS[this.actIndex].duration;
      if (this.autoTour && !this.aboutOpen && this.actTime >= dur) {
        const next = (this.actIndex + 1) % ACTS.length;
        this.setAct(next, { syncAudio: true, surge: true });
      }
    }

    this.updateMood(dt);
    this.updateCamera(dt);
    this.updateEnergy(dt);
    this.updateEffects(dt);
    this.updateCaptions();
    this.updateTelemetry(rawDt);
    this.updateTimeline();
    this.updateCursor(dt);
    this.drawViz();
    this.updateMarker();

    this.render();

    // First frames: lift the boot curtain.
    this.frameCount++;
    if (!this.ready && this.frameCount >= 3) {
      this.ready = true;
      this.booting = false;
      this.dom.body.classList.add('is-ready');
    }

    // FPS sampling (raw, uncapped) and adaptive resolution
    const instFps = 1 / Math.max(rawDt, 0.0005);
    this.fpsAvg = lerp(this.fpsAvg, instFps, 0.06);
    if (this.adaptive && this.frameCount > 8 && Number.isFinite(rawDt)) {
      this.adaptTimer += rawDt;
      if (this.adaptTimer > 1.8) {
        this.adaptTimer = 0;
        if (rawDt > 0.036 && this.renderScale > this.adaptFloor) {
          this.renderScale = Math.max(this.adaptFloor, this.renderScale - 0.065);
          this.applyRenderScale();
        } else if (rawDt < 0.0185 && this.renderScale < this.baseQuality) {
          this.renderScale = Math.min(this.baseQuality, this.renderScale + 0.03);
          this.applyRenderScale();
        }
      }
    }
  }

  updateMood(dt) {
    const displayAct = this.attract ? 2 : this.actIndex;
    const target = this.moods[displayAct];
    const cur = this.moodCur;
    const snap = (this.dbg.includes('snap') || this.reducedMotion) ? 1000 : 1;
    for (const k of VEC_MOOD_KEYS) {
      const c = cur[k], t = target[k];
      c[0] = damp(c[0], t[0], 1.55 * snap, dt);
      c[1] = damp(c[1], t[1], 1.55 * snap, dt);
      c[2] = damp(c[2], t[2], 1.55 * snap, dt);
    }
    for (const k of NUM_MOOD_KEYS) cur[k] = damp(cur[k], target[k], 1.15 * snap, dt);
  }

  updateCamera(dt) {
    const displayAct = this.attract ? 2 : this.actIndex;
    const c = ACTS[displayAct].camera;
    const aspect = this.cssW / Math.max(1, this.cssH);
    const wide = smoothstep(1.02, 1.55, aspect);
    const portrait = 1 - smoothstep(0.82, 1.18, aspect);
    const t = this.actTime;

    // Inertia from drag release
    if (!this.attract) {
      this.userYaw += this.inertiaYaw * dt * 60 * 0.16;
      this.userPitch += this.inertiaPitch * dt * 60 * 0.16;
      this.userPitch = clamp(this.userPitch, -0.20, 0.42);
      this.inertiaYaw *= Math.exp(-dt * 3.4);
      this.inertiaPitch *= Math.exp(-dt * 3.4);
    }

    const drift = this.attract ? 0.028 : c.drift;
    const motion = this.reducedMotion ? 0 : 1;
    const shortLand = portrait < 0.5 ? clamp((560 - this.cssH) / 200, 0, 1) : 0;
    let yaw = c.yaw + (t * drift + 0.055 * Math.sin(t * 0.125 + 0.3)) * motion + (this.attract ? 0 : this.userYaw);
    let pitch = c.pitch + 0.024 * Math.sin(t * 0.165 + 0.9) * motion + (this.attract ? 0 : this.userPitch);
    let dist = c.dist + (c.introDolly * Math.exp(-t * 0.21) + 0.22 * Math.sin(t * 0.105 + 0.2)) * motion;
    dist *= 1 + (this.attract ? 0.20 : 0.33) * portrait;
    dist *= 1 - 0.09 * shortLand;
    if (!this.attract) dist *= this.userZoom;
    // In portrait the engine sits lower on screen, beneath the title block.
    pitch = clamp(pitch + 0.035 * portrait, 0.025, 0.63);
    dist = clamp(dist, 4.4, 20.5);
    const targetX = -1.02 * wide;
    // Portrait attract (title card) frames the engine larger and higher so it reads in the clear band
    // between the copy and the CTA stack; normal portrait pushes it lower beneath the title block.
    const pTarget = this.attract ? 0.78 * portrait : 0.98 * portrait;
    const targetY = c.targetY + pTarget + 0.042 * Math.sin(t * 0.09 + 0.4) * motion;

    const k = (this.dbg.includes('snap') || this.reducedMotion) ? 1000 : 1.25;
    const ks = (this.dbg.includes('snap') || this.reducedMotion) ? 1000 : 1.0;
    this.cam.yaw = damp(this.cam.yaw, yaw, k, dt);
    this.cam.pitch = damp(this.cam.pitch, pitch, k, dt);
    this.cam.dist = damp(this.cam.dist, dist, k, dt);
    this.cam.targetX = damp(this.cam.targetX, targetX, ks, dt);
    this.cam.targetY = damp(this.cam.targetY, targetY, k, dt);
    this.cam.fov = damp(this.cam.fov, c.fov + 5.0 * portrait, (this.dbg.includes('snap') || this.reducedMotion) ? 1000 : 1.3, dt);

    const cam = this.cam;
    const cp = Math.cos(cam.pitch), sp = Math.sin(cam.pitch);
    const cy = Math.cos(cam.yaw), sy = Math.sin(cam.yaw);
    const dir = [sy * cp, sp, cy * cp];
    this.target = [cam.targetX, cam.targetY, 0];
    this.eye = [this.target[0] + dir[0] * cam.dist, this.target[1] + dir[1] * cam.dist, this.target[2] + dir[2] * cam.dist];
    const fwd = [-dir[0], -dir[1], -dir[2]];
    let right = v3Cross(fwd, [0, 1, 0]);
    if (v3Len(right) < 1e-5) right = [1, 0, 0];
    right = v3Norm(right);
    const up = v3Cross(right, fwd);
    this.fwd = fwd; this.right = right; this.up = up;

    this.view = m4LookAt(this.eye, this.target, up);
    this.proj = m4Perspective(cam.fov * Math.PI / 180, aspect, 0.08, 180);
    this.viewProj = m4Mul(this.proj, this.view);
  }

  updateEnergy(dt) {
    const displayAct = this.attract ? 2 : this.actIndex;
    let levels = null;
    if (this.audio && this.audioStarted && typeof this.audio.getLevels === 'function') {
      try { levels = this.audio.getLevels(); } catch (err) { levels = null; }
    }
    this.audioLevels = levels || { level: 0, bass: 0, mid: 0, treble: 0, bins: null };
    const live = this.audioStarted && !this.audioMuted && levels && levels.level > 0.002;

    const beatPhase = fract(this.time * 1.6); // 96 BPM
    const kick = Math.exp(-beatPhase * 7.0);
    const slow = 0.5 + 0.5 * Math.sin(this.time * 2.15 + 0.4);
    const actPulse = [0.38, 0.80, 1.0, 1.12, 0.84][displayAct];
    this.pulseSynth = (kick * 0.72 + slow * 0.28) * actPulse;
    this.audioPart = live ? clamp((levels.bass || 0) * 2.1 + (levels.level || 0) * 0.55, 0, 1.25) : 0;
    this.pulse = clamp(this.audioPart * 0.85 + this.pulseSynth * 0.38, 0, 1.35);
    if (displayAct === 0 && !this.attract) this.pulse *= 0.72;

    // Spectrum display: real analyser when sound is live, otherwise a procedural envelope
    const n = this.vizBars.length;
    const bins = live && levels.bins && levels.bins.length ? levels.bins : null;
    for (let i = 0; i < n; i++) {
      let target;
      if (bins) {
        const bi = Math.min(bins.length - 1, Math.floor(i / n * bins.length));
        const v = (bins[bi] || 0) / 255;
        const slope = 0.55 + 0.85 * Math.pow(1 - i / n, 0.65);
        target = clamp(v * slope * 1.65 + 0.03, 0, 1);
      } else {
        const x = i / n;
        const env = Math.pow(1 - x, 0.72) * (0.18 + 0.72 * (0.55 * kick + 0.45 * slow)) * actPulse;
        const wob = 0.55 + 0.45 * Math.sin(this.time * (2.2 + x * 7.0) + i * 0.72 + displayAct);
        target = clamp(env * (0.55 + 0.45 * wob) + 0.045 + 0.12 * Math.sin(this.time * 1.3 + i * 0.3) * (1 - x), 0.03, 1);
      }
      // peak-hold-ish smoothing: rises fast, falls slower
      const prev = this.vizBars[i];
      this.vizBars[i] = target > prev ? lerp(prev, target, 0.55) : lerp(prev, target, 0.14);
    }
  }

  updateEffects(dt) {
    this.surge *= Math.exp(-dt * 2.15);
    if (this.surge < 0.002) this.surge = 0;
    this.flash *= Math.exp(-dt * 6.2);
    if (this.flash < 0.002) this.flash = 0;
    for (const w of this.waves) w.t += dt / w.dur;
    if (this.waves.length) this.waves = this.waves.filter((w) => w.t < 1);
  }

  updateCursor(dt) {
    if (!this.cursor.active) return;
    const c = this.cursor;
    const kd = 1 - Math.exp(-dt * 26);
    const kr = 1 - Math.exp(-dt * 12);
    c.x = lerp(c.x, c.tx, kd); c.y = lerp(c.y, c.ty, kd);
    c.rx = lerp(c.rx, c.tx, kr); c.ry = lerp(c.ry, c.ty, kr);
    this.dom.cursorDot.style.transform = `translate3d(${c.x.toFixed(1)}px, ${c.y.toFixed(1)}px, 0) translate(-50%, -50%)`;
    this.dom.cursorRing.style.transform = `translate3d(${c.rx.toFixed(1)}px, ${c.ry.toFixed(1)}px, 0) translate(-50%, -50%)`;
  }

  updateMarker() {
    const d = this.dom;
    const center = WORLD.engineCenter;
    const p = projectPoint(center, this.viewProj);
    const px = (p.x * 0.5 + 0.5) * this.cssW;
    const py = (1 - (p.y * 0.5 + 0.5)) * this.cssH;
    const p2 = projectPoint([center[0] + this.right[0] * WORLD.coreRadius, center[1] + this.right[1] * WORLD.coreRadius, center[2] + this.right[2] * WORLD.coreRadius], this.viewProj);
    const rx = ((p2.x - p.x) * 0.5) * this.cssW;
    const ry = (-(p2.y - p.y) * 0.5) * this.cssH;
    const rpx = Math.hypot(rx, ry);
    const size = clamp(rpx * 4.1, 230, 760);
    d.marker.style.width = `${size.toFixed(1)}px`;
    d.marker.style.height = `${size.toFixed(1)}px`;
    d.marker.style.transform = `translate3d(${px.toFixed(1)}px, ${py.toFixed(1)}px, 0) translate(-50%, -50%)`;
    if (d.markerDist) {
      d.markerDist.textContent = `${this.cam.dist.toFixed(2)} AU`;
    }
    d.marker.style.opacity = this.attract || this.aboutOpen ? '0' : '';
  }

  // ------------------------------------------------------------------------
  //  Render
  // ------------------------------------------------------------------------
  render() {
    const gl = this.gl;
    const m = this.moodCur;
    const center = WORLD.engineCenter;
    const time = this.time;
    const pulse = this.pulse;
    const surge = this.surge;
    const act = this.attract ? 2 : this.actIndex;
    const sceneH = this.sceneH;
    const pointScale = Math.max(0.55, sceneH / 900);
    const pulseForAct = clamp(pulse, 0, 1.35);

    // ----- 1. SCENE TARGET ------------------------------------------------
    this.rtScene.bind();
    gl.disable(gl.BLEND);
    gl.disable(gl.DEPTH_TEST);
    gl.depthMask(true);
    gl.clearColor(0, 0, 0, 1);
    gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);

    // Background & living sea
    {
      const p = this.prog.bg.use();
      p.v3('uCamPos', this.eye).v3('uCamRight', this.right).v3('uCamUp', this.up).v3('uCamFwd', this.fwd)
        .f('uTanHalfFov', Math.tan(this.cam.fov * Math.PI / 360)).f('uAspect', this.cssW / Math.max(1, this.cssH))
        .f('uTime', time).v3('uNebA', m.nebA).v3('uNebB', m.nebB).v3('uNebC', m.nebC)
        .v3('uCoreA', m.coreA).v3('uCoreB', m.coreB).v3('uCoreC', m.coreC).v3('uCorePos', center)
        .f('uHalo', m.haloIntensity).f('uSurge', surge).f('uSeaY', WORLD.seaY).f('uSeaStrength', m.seaStrength)
        .f('uLowCost', (this.quality === 'soft' && !this.dbg.includes('full')) ? 1.0 : 0.0);
      gl.bindVertexArray(this.fs.vao);
      gl.drawArrays(gl.TRIANGLES, 0, 3);
    }

    // Halo / lens atmosphere (additive, behind solid bodies)
    gl.enable(gl.BLEND);
    gl.blendFunc(gl.ONE, gl.ONE);
    gl.disable(gl.DEPTH_TEST);
    gl.depthMask(false);
    {
      const p = this.prog.halo.use();
      p.v3('uCenter', center).v3('uCamRight', this.right).v3('uCamUp', this.up).f('uSize', 7.55)
        .m4('uView', this.view).m4('uProj', this.proj).f('uTime', time).f('uPulse', pulseForAct)
        .f('uSurge', surge).f('uIntensity', m.haloIntensity * (0.94 + 0.14 * m.coreFlare + 0.08 * m.coreLaminar)).f('uReveal', clamp(m.coreReveal, 0, 1.1))
        .v3('uCoreB', m.coreB).v3('uCoreC', m.coreC).v3('uEmissive', m.emissive);
      this.haloMesh.draw();
    }

    // Opaque solids
    gl.disable(gl.BLEND);
    gl.enable(gl.DEPTH_TEST);
    gl.depthMask(true);

    // Core
    {
      const p = this.prog.core.use();
      p.v3('uCenter', center).f('uRadius', WORLD.coreRadius).f('uTime', time).f('uPulse', pulseForAct)
        .f('uSurge', surge).f('uCoreEnergy', m.coreEnergy).f('uReveal', m.coreReveal)
        .f('uCoreCold', m.coreCold).f('uCoreFlare', m.coreFlare).f('uCoreBands', m.coreBands)
        .f('uCoreFracture', m.coreFracture).f('uCoreLaminar', m.coreLaminar)
        .f('uLowCost', (this.quality === 'soft' && !this.dbg.includes('full')) ? 1.0 : 0.0)
        .m4('uView', this.view).m4('uProj', this.proj)
        .v3('uCamPos', this.eye).v3('uCoreA', m.coreA).v3('uCoreB', m.coreB).v3('uCoreC', m.coreC);
      this.coreMesh.draw();
    }

    // Armillary rings
    {
      const p = this.prog.ring.use();
      p.v3('uCamPos', this.eye).v3('uBaseCol', m.ringBase).v3('uHiCol', m.ringHi)
        .v3('uEmissive', m.emissive).v3('uAccent', m.accent)
        .f('uTime', time).f('uPulse', pulseForAct).f('uSurge', surge).f('uCoreDim', 0)
        .m4('uView', this.view).m4('uProj', this.proj);
      const T = m4Translate(center[0], center[1], center[2]);
      for (let i = 0; i < this.rings.length; i++) {
        const r = this.rings[i];
        const spread = m.ringSpread;
        const scale = clamp(m.ringReveal * (1 + (spread - 1) * (i === 0 ? 0.15 : i === 2 ? 0.55 : 0.32)), 0.02, 1.25);
        const tx = r.x * spread + Math.sin(time * 0.21 + i * 1.7) * 0.012 * spread;
        const tz = r.z * spread + Math.cos(time * 0.17 + i) * 0.014 * spread;
        const ty = r.y + (spread - 1) * 0.42 * r.dir;
        const orient = m4Mul(m4RotZ(tz), m4Mul(m4RotX(tx), m4RotY(ty)));
        const spin = m4RotY(r.phase + time * r.spin * m.ringSpeed);
        const model = m4Mul(T, m4Mul(orient, m4Mul(spin, m4Scale(scale))));
        p.m4('uModel', model)
          .f('uArcCount', r.arcCount).f('uArcFraction', r.arcFrac).f('uArcOffset', r.arcOffset)
          .f('uGlyphStrength', r.glyph * (0.78 + 0.22 * clamp(m.ringSpread, 0, 1.3)) * (act === 3 ? 0.72 : 1.0))
          .f('uStyle', r.style);
        r.mesh.draw();
      }
    }

    // Floating shards
    {
      const p = this.prog.shard.use();
      p.v3('uCenter', center).m4('uView', this.view).m4('uProj', this.proj).f('uTime', time)
        .f('uPulse', pulseForAct).f('uDisperse', m.shardDisperse).f('uShardScale', m.shardScale)
        .f('uOrbitSpeed', m.orbitSpeed).f('uReveal', clamp(m.ringReveal, 0, 1.06)).f('uAlign', m.align)
        .f('uSeaY', WORLD.seaY).v3('uCamPos', this.eye).v3('uBaseCol', m.ringBase)
        .v3('uHiCol', m.ringHi).v3('uEmissive', m.emissive).v3('uAccent', m.accent).f('uSurge', surge);
      gl.bindVertexArray(this.shardMesh.vao);
      gl.drawArraysInstanced(gl.TRIANGLES, 0, this.shardMesh.count, this.shardCount);
    }

    // Instrument tick ring
    if (m.tickReveal > 0.02) {
      const p = this.prog.tick.use();
      p.v3('uCenter', center).m4('uView', this.view).m4('uProj', this.proj).f('uTime', time)
        .f('uRadius', 2.88).f('uTiltX', 1.07 + (m.ringSpread - 1) * 0.25).f('uTiltZ', 0.24 + (m.ringSpread - 1) * 0.12)
        .f('uSpeed', m.ringSpeed).f('uReveal', clamp(m.tickReveal, 0, 1.08)).v3('uHiCol', m.ringHi)
        .v3('uEmissive', m.emissive).f('uPulse', pulseForAct).f('uOpacity', clamp(m.tickReveal, 0, 1.05));
      gl.bindVertexArray(this.tickMesh.vao);
      gl.drawArraysInstanced(gl.TRIANGLES, 0, 36, this.tickCount);
    }

    // ----- 2. ADDITIVE PARTICLES & LIGHT --------------------------------
    gl.enable(gl.BLEND);
    gl.blendFunc(gl.ONE, gl.ONE);
    gl.enable(gl.DEPTH_TEST);
    gl.depthMask(false);

    // Stars
    {
      const p = this.prog.stars.use();
      p.m4('uView', this.view).m4('uProj', this.proj).f('uTime', time).f('uPointScale', pointScale)
        .f('uBright', 1.0 + 0.15 * (m.haloIntensity - 1));
      gl.bindVertexArray(this.stars.vao);
      gl.drawArrays(gl.POINTS, 0, this.stars.count);
    }

    // Accretion disk + dust
    {
      const p = this.prog.points.use();
      p.v3('uCenter', center).m4('uView', this.view).m4('uProj', this.proj).m3('uDiskRot', this.diskRot3)
        .f('uTime', time).f('uFlow', m.diskFlow).f('uDiskThick', m.diskThick).f('uDisperse', m.shardDisperse)
        .f('uSurge', surge).f('uPointScale', pointScale).f('uSeaY', WORLD.seaY)
        .v3('uPalA', m.palA).v3('uPalB', m.palB).v3('uHot', m.hot);

      p.f('uMode', 0).f('uAlpha', clamp(m.diskAlpha, 0, 1.2) * 0.80);
      gl.bindVertexArray(this.disk.vao);
      gl.drawArrays(gl.POINTS, 0, this.disk.count);

      p.f('uMode', 1).f('uAlpha', 0.46 * clamp(m.diskAlpha, 0.3, 1.2));
      gl.bindVertexArray(this.dust.vao);
      gl.drawArrays(gl.POINTS, 0, this.dust.count);
    }

    // Orbital light streaks
    {
      const p = this.prog.streak.use();
      p.v3('uCenter', center).v3('uCamPos', this.eye).m4('uView', this.view).m4('uProj', this.proj)
        .m3('uDiskRot', this.diskRot3).f('uTime', time).f('uFlow', m.diskFlow).f('uDiskThick', m.diskThick)
        .f('uDisperse', m.shardDisperse).f('uSurge', surge).v3('uPalA', m.palA).v3('uPalB', m.palB)
        .v3('uHot', m.hot).f('uAlpha', 0.70 * clamp(m.diskAlpha, 0.3, 1.15));
      gl.bindVertexArray(this.streaks.vao);
      gl.drawArraysInstanced(gl.TRIANGLES, 0, 6, this.streaks.count);
    }

    // Shockwaves (always on top, additive)
    if (this.waves.length) {
      gl.disable(gl.DEPTH_TEST);
      const p = this.prog.shock.use();
      for (const w of this.waves) {
        const e = clamp(w.t, 0, 1);
        const eased = 1 - Math.pow(1 - e, 3);
        p.v3('uCenter', center).v3('uCamRight', this.right).v3('uCamUp', this.up)
          .f('uSize', 8.2 + eased * 2.2).m4('uView', this.view).m4('uProj', this.proj)
          .f('uProgress', eased).v3('uCoreC', m.coreC).v3('uEmissive', m.emissive);
        this.haloMesh.draw();
      }
    }

    // ----- 3. POST PROCESSING -------------------------------------------
    gl.disable(gl.BLEND);
    gl.disable(gl.DEPTH_TEST);
    gl.depthMask(true);

    // Bright pass: scene -> B0
    this.rtB[0].bind();
    {
      const p = this.prog.bright.use();
      p.tex('uTex', this.rtScene.texture)
        .v2('uTexel', 1 / this.rtScene.w, 1 / this.rtScene.h)
        .f('uThreshold', 0.78).f('uKnee', 0.34);
      gl.bindVertexArray(this.fs.vao);
      gl.drawArrays(gl.TRIANGLES, 0, 3);
    }
    // Downsample chain
    for (let i = 1; i < 3; i++) {
      this.rtB[i].bind();
      const p = this.prog.down.use();
      p.tex('uTex', this.rtB[i - 1].texture).v2('uTexel', 1 / this.rtB[i - 1].w, 1 / this.rtB[i - 1].h);
      gl.bindVertexArray(this.fs.vao);
      gl.drawArrays(gl.TRIANGLES, 0, 3);
    }
    // Separable blur each tier
    for (let i = 0; i < 3; i++) {
      const bw = this.rtB[i].w, bh = this.rtB[i].h;
      this.rtBt[i].bind();
      let p = this.prog.blur.use();
      p.tex('uTex', this.rtB[i].texture).v2('uDir', 1 / bw, 0);
      gl.bindVertexArray(this.fs.vao);
      gl.drawArrays(gl.TRIANGLES, 0, 3);

      this.rtBb[i].bind();
      p = this.prog.blur.use();
      p.tex('uTex', this.rtBt[i].texture).v2('uDir', 0, 1 / bh);
      gl.bindVertexArray(this.fs.vao);
      gl.drawArrays(gl.TRIANGLES, 0, 3);
    }

    // Composite -> canvas
    gl.bindFramebuffer(gl.FRAMEBUFFER, null);
    gl.viewport(0, 0, this.canvas.width, this.canvas.height);
    {
      const p = this.prog.composite.use();
      p.tex('uScene', this.rtScene.texture).tex('uBloom0', this.rtBb[0].texture)
        .tex('uBloom1', this.rtBb[1].texture).tex('uBloom2', this.rtBb[2].texture)
        .v2('uResolution', this.canvas.width, this.canvas.height).f('uTime', time)
        .f('uExposure', m.exposure).f('uBloomStr', m.bloom).f('uStreakStr', 0.34 + 0.20 * surge + 0.10 * (m.haloIntensity - 1))
        .f('uCA', m.ca).f('uWarp', 0.010 + (act === 3 ? 0.012 : 0) + 0.02 * surge)
        .f('uSurge', surge).f('uGrain', m.grain).f('uVignette', m.vignette).f('uFlash', this.flash)
        .v3('uShadowTint', m.shadowTint).v3('uHighTint', m.highTint);
      gl.bindVertexArray(this.fs.vao);
      gl.drawArrays(gl.TRIANGLES, 0, 3);
    }
    gl.bindVertexArray(null);
  }
}

const app = new AetherionApp();
window.__AETHERION__ = app;
