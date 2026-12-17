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
  STARS_VS, STARS_FS, STREAK_VS, STREAK_FS, BRIGHT_FS, BLOOM_MEGA_FS,
  COMPOSITE_FS,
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
  { R: 2.55, r: 0.072, segU: 144, segV: 16, style: 0, arcCount: 0, arcFrac: 1.0, arcOffset: 0.00, glyph: 1.42, spin: 0.095, x: 1.13, y: 0.30, z: 0.22, phase: 0.4, dir: 1 },
  { R: 1.96, r: 0.036, segU: 136, segV: 14, style: 2, arcCount: 0, arcFrac: 1.0, arcOffset: 0.21, glyph: 1.80, spin: -0.235, x: 0.40, y: -0.42, z: -0.55, phase: 1.7, dir: -1 },
  { R: 2.94, r: 0.046, segU: 144, segV: 16, style: 3, arcCount: 3, arcFrac: 0.70, arcOffset: 0.13, glyph: 1.00, spin: 0.068, x: 1.33, y: 0.10, z: -0.34, phase: 0.0, dir: 1 },
  { R: 2.26, r: 0.052, segU: 136, segV: 16, style: 1, arcCount: 0, arcFrac: 1.0, arcOffset: 0.37, glyph: 1.18, spin: -0.155, x: 0.84, y: 0.65, z: 0.72, phase: 2.6, dir: -1 },
  { R: 3.28, r: 0.022, segU: 144, segV: 12, style: 2, arcCount: 7, arcFrac: 0.44, arcOffset: 0.04, glyph: 1.90, spin: 0.042, x: 0.90, y: 0.80, z: -0.18, phase: 1.1, dir: 1 },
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
    this.introShade = 1;       // opacity of the intro title-card shade, rendered inside the composite pass
    this.introFading = false;
    this.introFadeT = 0;
    this.uiAccum = 0;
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
      ring: [0, 1, 2, 3].map((st) => new Program(gl, RING_VS, RING_FS.replace('#define RING_STYLE 0', `#define RING_STYLE ${st}`), `ring${st}`)),
      shard: P(SHARD_VS, SHARD_FS, 'shard'),
      tick: P(TICK_VS, TICK_FS, 'tick'),
      halo: P(HALO_VS, HALO_FS, 'halo'),
      shock: P(HALO_VS, SHOCK_FS, 'shock'),
      points: P(POINTS_VS, POINTS_FS, 'points'),
      stars: P(STARS_VS, STARS_FS, 'stars'),
      streak: P(STREAK_VS, STREAK_FS, 'streak'),
      bright: P(FS_VS, BRIGHT_FS, 'bright'),
      bloomMega: P(FS_VS, BLOOM_MEGA_FS, 'bloomMega'),
      composite: P(FS_VS, COMPOSITE_FS, 'composite'),
    };

    this.fs = makeFullscreenVAO(gl);
    this.buildOverlayLUTs();

    this.rtScene = new RenderTarget(gl, 4, 4, { hdr: false, depth: true });
    this.rtBgQ = new RenderTarget(gl, 4, 2, { hdr: false });       // quarter-res sky + sea + halo (LDR)
    this.rtBright = new RenderTarget(gl, 4, 4, { hdr: false });    // quarter-res bright pass (LDR)
    this.rtBloom = new RenderTarget(gl, 4, 4, { hdr: false });     // quarter-res combined bloom + flare (LDR)
    gl.enable(gl.DEPTH_TEST);
    gl.depthFunc(gl.LEQUAL);
    gl.disable(gl.CULL_FACE);
    gl.clearDepth(1.0);
    gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1);
  }


  // Precomputed frame-overlay LUTs (RGBA8, bilinear): R = edge light factor, G = ink coverage, B = vignette.
  // Replaces the piecewise CSS-gradient + smoothstep ALU in the composite pass with a single texture fetch.
  buildOverlayLUTs() {
    const gl = this.gl;
    const N = 256;
    const soft = this.softwareGL;
    const aVstops = soft ? [0.88, 0.18, 0.0, 0.66, 0.90, 0.97, 0.99] : [0.86, 0.16, 0.0, 0.58, 0.86, 0.96, 0.99];
    const aHstops = soft ? [0.66, 0.26, 0.0, 0.0, 0.48] : [0.62, 0.22, 0.0, 0.0, 0.44];
    const edgeV = (t, s) => {
      let a = s[0];
      a = lerp(a, s[1], clamp(t / 0.15, 0, 1));
      a = lerp(a, s[2], clamp((t - 0.15) / 0.37, 0, 1));
      a = lerp(a, s[3], clamp((t - 0.52) / 0.19, 0, 1));
      a = lerp(a, s[4], clamp((t - 0.71) / 0.10, 0, 1));
      a = lerp(a, s[5], clamp((t - 0.81) / 0.10, 0, 1));
      a = lerp(a, s[6], clamp((t - 0.91) / 0.09, 0, 1));
      return a;
    };
    const edgeH = (t, s) => {
      let b = s[0];
      b = lerp(b, s[1], clamp(t / 0.27, 0, 1));
      b = lerp(b, s[2], clamp((t - 0.27) / 0.19, 0, 1));
      b = lerp(b, s[3], clamp((t - 0.46) / 0.30, 0, 1));
      b = lerp(b, s[4], clamp((t - 0.76) / 0.24, 0, 1));
      return b;
    };
    const radialA = (t) => {
      let a = 0.0;
      a = lerp(a, 0.06, clamp(t / 0.34, 0, 1));
      a = lerp(a, 0.54, clamp((t - 0.34) / 0.38, 0, 1));
      a = lerp(a, 0.88, clamp((t - 0.72) / 0.28, 0, 1));
      return a;
    };
    const introFactor = (u, v) => {
      const yT = 1 - v;
      let a0 = 0.92;
      a0 = lerp(a0, 0.0, clamp(v / 0.28, 0, 1));
      a0 = lerp(a0, 0.72, clamp((v - 0.82) / 0.18, 0, 1));
      let a1 = 0.90;
      a1 = lerp(a1, 0.74, clamp(u / 0.24, 0, 1));
      a1 = lerp(a1, 0.22, clamp((u - 0.24) / 0.28, 0, 1));
      a1 = lerp(a1, 0.08, clamp((u - 0.52) / 0.26, 0, 1));
      a1 = lerp(a1, 0.28, clamp((u - 0.78) / 0.22, 0, 1));
      const a2 = radialA(Math.hypot((u - 0.67) / 0.70, (yT - 0.47) / 0.80));
      return (1 - a2) * (1 - a1) * (1 - a0);
    };
    const edge = new Uint8Array(N * N * 4);
    const combined = new Uint8Array(N * N * 4);
    for (let y = 0; y < N; y++) {
      const v = (y + 0.5) / N;
      const aV = edgeV(1 - v, aVstops);
      for (let x = 0; x < N; x++) {
        const u = (x + 0.5) / N;
        const aH = edgeH(u, aHstops);
        const f = (1 - aV) * (1 - aH);
        const dx = (u - 0.5) * 1.06, dy = v - 0.5;
        const vig = 1 - smoothstep(0.28, 1.22, Math.hypot(dx, dy));
        const o = (y * N + x) * 4;
        edge[o] = Math.round(f * 255);
        edge[o + 1] = Math.round((1 - f) * 255);
        edge[o + 2] = Math.round(vig * 255);
        edge[o + 3] = 255;
        // fully visible intro card: edge + intro shade collapsed into one sample
        const fc = f * introFactor(u, v);
        combined[o] = Math.round(fc * 255);
        combined[o + 1] = Math.round((1 - fc) * 255);
        combined[o + 2] = Math.round(vig * 255);
        combined[o + 3] = 255;
      }
    }
    const mk = (data, n) => {
      const tex = gl.createTexture();
      gl.bindTexture(gl.TEXTURE_2D, tex);
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, n, n, 0, gl.RGBA, gl.UNSIGNED_BYTE, data);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
      return tex;
    };
    this.edgeLutTex = mk(edge, N);
    this.introEdgeLutTex = mk(combined, N);
    // partial-fade intro LUT (only sampled during the 1.15 s title-card fade)
    const M = 192;
    const intro = new Uint8Array(M * M * 4);
    for (let y = 0; y < M; y++) {
      const v = (y + 0.5) / M;
      for (let x = 0; x < M; x++) {
        const u = (x + 0.5) / M;
        const f = introFactor(u, v);
        const o = (y * M + x) * 4;
        intro[o] = Math.round(f * 255);
        intro[o + 1] = Math.round((1 - f) * 255);
        intro[o + 2] = 0; intro[o + 3] = 255;
      }
    }
    this.introLutTex = mk(intro, M);
    gl.bindTexture(gl.TEXTURE_2D, null);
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

    // Shards: orbit matrices are computed once per instance on the CPU each frame (150 transforms)
    // and uploaded as instanced attributes, instead of re-running the full orbital/rotation math in
    // the vertex shader for every one of the 72 vertices of each crystal.
    const crystal = buildCrystal();
    this.shardSeeds = buildShardSeeds(150, 0x5a4d);
    this.shardMesh = createMesh(gl, crystal);
    this.shardInst = this.makeDynamicInstances(this.shardMesh, 3, 6, this.shardSeeds.count);
    this.shardCount = this.shardSeeds.count;

    // Tick ring: same per-instance transform bake (108 ticks x 36 vertices).
    this.tickSeeds = buildTickSeeds(108, 0x71c4);
    this.tickMesh = createMesh(gl, buildBox());
    this.tickInst = this.makeDynamicInstances(this.tickMesh, 3, 4, this.tickSeeds.count);
    this.tickMesh.count = 36;
    this.tickCount = this.tickSeeds.count;

    // Point clouds
    this.disk = this.makePointCloud(buildDiskSeeds(6800, 0xa37e), 0);
    this.dust = this.makePointCloud(buildDustSeeds(620, 0xd057), 1);
    this.stars = this.makeStars(buildStarData(1900, 0x57a2));
    this.streaks = this.makeStreaks(buildStreakSeeds(300, 0x57ea));

    // Scratch matrices
    this.mTmpA = m4Identity();
    this.mTmpB = m4Identity();
  }

  makeDynamicInstances(mesh, startLoc, nVec4, count) {
    const gl = this.gl;
    const data = new Float32Array(count * nVec4 * 4);
    const buf = gl.createBuffer();
    gl.bindVertexArray(mesh.vao);
    gl.bindBuffer(gl.ARRAY_BUFFER, buf);
    gl.bufferData(gl.ARRAY_BUFFER, data, gl.DYNAMIC_DRAW);
    const stride = nVec4 * 16;
    for (let i = 0; i < nVec4; i++) {
      const loc = startLoc + i;
      gl.enableVertexAttribArray(loc);
      gl.vertexAttribPointer(loc, 4, gl.FLOAT, false, stride, i * 16);
      gl.vertexAttribDivisor(loc, 1);
    }
    gl.bindVertexArray(null);
    mesh.buffers.push({ buf, loc: startLoc });
    return { buf, data, count, nVec4 };
  }

  makePointCloud({ seeds, extra, count }, mode) {
    const gl = this.gl;
    // Precompute per-particle static terms once (radius, angular speed, sprite size, colour mix, base brightness)
    // so the vertex shader only evaluates the per-frame motion.
    const pre = new Float32Array(count * 4);
    const meta = new Float32Array(count * 4);
    for (let i = 0; i < count; i++) {
      const sx = seeds[i * 4], sw = seeds[i * 4 + 3];
      const rx = extra[i * 2], ry = extra[i * 2 + 1];
      if (mode === 0) {
        const r = lerp(1.46, 5.10, Math.pow(sx, 1.32));
        const omega = 0.52 / Math.pow(r, 0.82);
        const size = 1.10 + 3.8 * rx * rx;
        const hot = Math.exp(-Math.pow((r - 2.0) * 0.70, 2.0));
        pre[i * 4] = r; pre[i * 4 + 1] = omega; pre[i * 4 + 2] = size; pre[i * 4 + 3] = hot;
        meta[i * 4] = (0.36 + 0.95 * ry * ry) * (0.68 + 0.38 * hot);
      } else {
        const r = lerp(1.85, 6.2, sx);
        const omega = (0.05 + 0.10 * rx) * (1.15 - sx * 0.45);
        const size = 3.2 + 9.5 * rx * rx;
        pre[i * 4] = r; pre[i * 4 + 1] = omega; pre[i * 4 + 2] = size; pre[i * 4 + 3] = smoothstep(0.30, 0.92, sw);
        meta[i * 4] = 0.18 + 0.58 * ry;
      }
    }
    const vao = gl.createVertexArray();
    gl.bindVertexArray(vao);
    const attach = (loc, data, size) => {
      const b = gl.createBuffer();
      gl.bindBuffer(gl.ARRAY_BUFFER, b);
      gl.bufferData(gl.ARRAY_BUFFER, data, gl.STATIC_DRAW);
      gl.enableVertexAttribArray(loc);
      gl.vertexAttribPointer(loc, size, gl.FLOAT, false, 0, 0);
      return b;
    };
    const b1 = attach(0, seeds, 4);
    const b2 = attach(1, extra, 2);
    const b3 = attach(2, pre, 4);
    const b4 = attach(3, meta, 4);
    gl.bindVertexArray(null);
    return { vao, count, buffers: [b1, b2, b3, b4] };
  }

  makeStars({ pos, seeds, count }) {
    const gl = this.gl;
    // Precompute star colour, twinkle phase/speed, base brightness and sprite size once at boot.
    const colPhase = new Float32Array(count * 4);
    const pre = new Float32Array(count * 3);
    const white = [1, 1, 1];
    for (let i = 0; i < count; i++) {
      const sx = seeds[i * 4], sy = seeds[i * 4 + 1], sz = seeds[i * 4 + 2], sw = seeds[i * 4 + 3];
      const warm = [1.0, 0.80, 0.60], cool = [0.60, 0.78, 1.0];
      const tw = smoothstep(0.58, 1.0, sw);
      const cw = 0.30 + 0.42 * smoothstep(0.0, 0.45, sw);
      colPhase[i * 4] = lerp(lerp(cool[0], warm[0], tw), white[0], cw);
      colPhase[i * 4 + 1] = lerp(lerp(cool[1], warm[1], tw), white[1], cw);
      colPhase[i * 4 + 2] = lerp(lerp(cool[2], warm[2], tw), white[2], cw);
      colPhase[i * 4 + 3] = sy * TAU;
      pre[i * 3] = sx;
      pre[i * 3 + 1] = 0.30 + 0.88 * Math.pow(sz, 2.0);
      pre[i * 3 + 2] = lerp(0.9, 2.7, Math.pow(sz, 3.2)) * 1.12;
    }
    const vao = gl.createVertexArray();
    gl.bindVertexArray(vao);
    const attach = (loc, data, size) => {
      const b = gl.createBuffer();
      gl.bindBuffer(gl.ARRAY_BUFFER, b);
      gl.bufferData(gl.ARRAY_BUFFER, data, gl.STATIC_DRAW);
      gl.enableVertexAttribArray(loc);
      gl.vertexAttribPointer(loc, size, gl.FLOAT, false, 0, 0);
      return b;
    };
    const b1 = attach(0, pos, 3);
    const b2 = attach(1, colPhase, 4);
    const b3 = attach(2, pre, 3);
    gl.bindVertexArray(null);
    return { vao, count, buffers: [b1, b2, b3] };
  }

  makeStreaks(data) {
    const gl = this.gl;
    this.streakSeeds = data;
    const count = data.count;
    // One merged triangle list (300 ribbons x 6 vertices): world position, colour+brightness, along/side.
    const verts = new Float32Array(count * 6 * 9);
    const vao = gl.createVertexArray();
    gl.bindVertexArray(vao);
    const buf = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, buf);
    gl.bufferData(gl.ARRAY_BUFFER, verts, gl.DYNAMIC_DRAW);
    const stride = 9 * 4;
    gl.enableVertexAttribArray(0);
    gl.vertexAttribPointer(0, 3, gl.FLOAT, false, stride, 0);
    gl.enableVertexAttribArray(1);
    gl.vertexAttribPointer(1, 4, gl.FLOAT, false, stride, 12);
    gl.enableVertexAttribArray(2);
    gl.vertexAttribPointer(2, 2, gl.FLOAT, false, stride, 28);
    gl.bindVertexArray(null);
    return { vao, count: count * 6, buffers: [buf], verts, buf };
  }

  // Per-frame ribbon bake: 300 ribbons (p0, p1, side, colour) expanded to 1,800 world-space vertices and
  // uploaded once — one non-instanced draw, no per-vertex orbital trig.
  updateStreakInstances() {
    const m = this.moodCur;
    const t = this.time;
    const surge = this.surge;
    const center = WORLD.engineCenter;
    const eye = this.eye;
    const R = this.diskRot3;
    const seeds = this.streakSeeds.seeds, extra = this.streakSeeds.extra;
    const out = this.streaks.verts;
    const flow = m.diskFlow, thick = m.diskThick, disperse = m.shardDisperse;
    const palA = m.palA, palB = m.palB, hotPal = m.hot;
    const CX = [-1, 1, 1, -1, 1, -1], CY = [-1, -1, 1, -1, 1, 1];
    for (let i = 0; i < this.streakSeeds.count; i++) {
      const k = i * 4, e = i * 2;
      const sx = seeds[k], sy = seeds[k + 1], sz = seeds[k + 2], sw = seeds[k + 3];
      const rx = extra[e], ry = extra[e + 1];
      const r = lerp(1.68, 4.85, Math.pow(sx, 1.22));
      const omega = (0.52 / Math.pow(r, 0.82)) * flow;
      const ang = sy * TAU + t * omega;
      const span = sw * (0.10 + 0.11 / Math.max(r * 0.4, 1.0));
      const rOff = rx * TAU + t * 0.35, thPh = ry * TAU + t * 0.7;
      const dp = (a) => {
        const rr = r + Math.sin(a * 3.0 + r * 3.6 + rOff) * 0.10 + disperse * (ry - 0.5) * 0.5;
        const th = (sz - 0.5) * (0.22 + 0.10 * r) * thick + Math.sin(a * 2.0 + thPh) * 0.055;
        const cx = Math.cos(a) * rr, cz = Math.sin(a) * rr;
        return [R[0] * cx + R[3] * th + R[6] * cz, R[1] * cx + R[4] * th + R[7] * cz, R[2] * cx + R[5] * th + R[8] * cz];
      };
      const p0 = dp(ang - span), p1 = dp(ang + span);
      let tx = p1[0] - p0[0] + 1e-5, ty = p1[1] - p0[1] + 1e-5, tz = p1[2] - p0[2] + 1e-5;
      const tl = Math.hypot(tx, ty, tz) || 1; tx /= tl; ty /= tl; tz /= tl;
      const wpx = center[0] + (p0[0] + p1[0]) * 0.5, wpy = center[1] + (p0[1] + p1[1]) * 0.5, wpz = center[2] + (p0[2] + p1[2]) * 0.5;
      let vx = eye[0] - wpx, vy = eye[1] - wpy, vz = eye[2] - wpz;
      const vl = Math.hypot(vx, vy, vz) || 1; vx /= vl; vy /= vl; vz /= vl;
      let sdx = ty * vz - tz * vy, sdy = tz * vx - tx * vz, sdz = tx * vy - ty * vx;
      const sl = Math.hypot(sdx, sdy, sdz) || 1; sdx /= sl; sdy /= sl; sdz /= sl;
      const width = 0.012 + 0.016 * rx;
      const hue = smoothstep(0.1, 0.9, ry + 0.3 * Math.sin(ang * 2.0 + r));
      const hot = Math.exp(-Math.pow((r - 2.0) * 0.8, 2.0)) * 0.8;
      const cr = lerp(palA[0], palB[0], hue) + hotPal[0] * hot;
      const cg = lerp(palA[1], palB[1], hue) + hotPal[1] * hot;
      const cb = lerp(palA[2], palB[2], hue) + hotPal[2] * hot;
      const bright = (0.35 + 0.60 * rx) * (1.0 + 0.55 * surge);
      for (let v = 0; v < 6; v++) {
        const cx = CX[v], cy = CY[v];
        const mixT = cx * 0.5 + 0.5;
        const o = (i * 6 + v) * 9;
        out[o] = center[0] + p0[0] + (p1[0] - p0[0]) * mixT + sdx * cy * width;
        out[o + 1] = center[1] + p0[1] + (p1[1] - p0[1]) * mixT + sdy * cy * width;
        out[o + 2] = center[2] + p0[2] + (p1[2] - p0[2]) * mixT + sdz * cy * width;
        out[o + 3] = cr; out[o + 4] = cg; out[o + 5] = cb; out[o + 6] = bright;
        out[o + 7] = cx; out[o + 8] = cy;
      }
    }
    const gl = this.gl;
    gl.bindBuffer(gl.ARRAY_BUFFER, this.streaks.buf);
    gl.bufferSubData(gl.ARRAY_BUFFER, 0, out);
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
    this.applyRenderScale();
    this.drawCursorSize = 1;
  }

  applyRenderScale() {
    // The WebGL canvas backing store IS the internal render resolution; CSS stretches it to the viewport,
    // so the browser compositor performs the final bilinear upscale for free (no full-res blit pass).
    const fw = Math.max(2, Math.round(this.cssW * this.dpr));
    const fh = Math.max(2, Math.round(this.cssH * this.dpr));
    const sw = Math.max(64, Math.round(fw * this.renderScale));
    const sh = Math.max(64, Math.round(fh * this.renderScale));
    if (this.canvas.width !== sw) this.canvas.width = sw;
    if (this.canvas.height !== sh) this.canvas.height = sh;
    this.sceneW = sw;
    this.sceneH = sh;
    this.rtScene.resize(sw, sh);
    this.rtBgQ.resize(Math.max(8, Math.round(sw / 4)), Math.max(8, Math.round(sh / 4)));
    // Bloom chain runs at quarter scene resolution: 1/16 the fragments of the scene.
    const bw = Math.max(8, Math.round(sw / 4)), bh = Math.max(8, Math.round(sh / 4));
    this.rtBright.resize(bw, bh);
    this.rtBloom.resize(bw, bh);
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
    if (this.reducedMotion) { this.introShade = 0; this.introFading = false; }
    else { this.introFadeT = 0; this.introFading = true; }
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
      // Chrome still treats the just-un-inerted HUD as inert for focus in the same task; defer a frame
      // (macrotask + rAF so focus returns promptly even when software frames are scarce).
      const restoreAboutFocus = () => { if (!this.aboutOpen) this.dom.aboutBtn.focus({ preventScroll: true }); };
      setTimeout(restoreAboutFocus, 0);
      requestAnimationFrame(restoreAboutFocus);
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

    if (this.introFading) {
      this.introFadeT += Math.min(Math.max(rawDt, 0.001), 0.1);
      const p = clamp(this.introFadeT / 1.15, 0, 1);
      this.introShade = 1 - (p * p * (3 - 2 * p));
      if (p >= 1) { this.introFading = false; this.introShade = 0; }
    } else {
      this.introShade = this.attract ? 1 : 0;
    }

    this.updateMood(dt);
    this.updateCamera(dt);
    this.updateEnergy(dt);
    this.updateEffects(dt);
    this.updateCaptions();
    // HUD DOM updates are throttled on the software-renderer tier so per-frame style/paint invalidations
    // do not dominate frame time; readouts still refresh ~6x/s. Hardware tiers update every frame as before.
    this.uiAccum += Math.min(rawDt, 0.25);
    const uiDt = this.uiAccum;
    const uiTick = !this.softwareGL || uiDt >= 0.16 || this.frameCount < 3;
    if (uiTick) {
      this.uiAccum = 0;
      const domDt = this.softwareGL ? uiDt : rawDt;
      this.updateTelemetry(domDt);
      this.updateTimeline();
      this.drawViz();
      this.updateCursor(domDt);
      this.updateMarker();
    }

    this.render();

    // First frames: lift the boot curtain.
    this.frameCount++;
    if (!this.ready && this.frameCount >= 3) {
      this.ready = true;
      this.booting = false;
      this.dom.body.classList.add('is-ready');
    }

    // FPS sampling (raw, uncapped) and adaptive resolution. Slow frames react faster (shorter window,
    // larger step) so a struggling device reaches a comfortable internal resolution within a few frames.
    const instFps = 1 / Math.max(rawDt, 0.0005);
    this.fpsAvg = lerp(this.fpsAvg, instFps, 0.06);
    if (this.adaptive && this.frameCount > 3 && Number.isFinite(rawDt)) {
      this.adaptTimer += rawDt;
      const verySlow = rawDt > 0.085;
      if (this.adaptTimer > (verySlow ? 0.7 : 1.6)) {
        this.adaptTimer = 0;
        if (rawDt > 0.036 && this.renderScale > this.adaptFloor) {
          const step = rawDt > 0.16 ? 0.09 : verySlow ? 0.07 : 0.055;
          this.renderScale = Math.max(this.adaptFloor, this.renderScale - step);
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

  // Per-instance transform bake for floating shards. Mirrors the original vertex shader math exactly,
  // but runs once per shard (150) instead of once per crystal vertex (~10,800 invocations).
  updateShardInstances() {
    const m = this.moodCur;
    const t = this.time;
    const center = WORLD.engineCenter;
    const eye = this.eye;
    const out = this.shardInst.data;
    const seeds = this.shardSeeds.seeds, extra = this.shardSeeds.extra;
    const align = m.align;
    const disperse = m.shardDisperse;
    const orbitSpeed = m.orbitSpeed;
    const shardScale = m.shardScale;
    const reveal = clamp(m.ringReveal, 0, 1.06);
    const seaY = WORLD.seaY;
    const camToCoreX = center[0] - eye[0], camToCoreY = center[1] - eye[1], camToCoreZ = center[2] - eye[2];
    const distToCore = Math.hypot(camToCoreX, camToCoreY, camToCoreZ) || 0.001;
    const alignC = clamp(align, 0, 1);
    for (let i = 0; i < this.shardCount; i++) {
      const k = i * 4;
      const sx = seeds[k], sy = seeds[k + 1], szz = seeds[k + 2], sww = seeds[k + 3];
      const ex = extra[k], ey = extra[k + 1], ez = extra[k + 2], ew = extra[k + 3];
      const baseR = lerp(2.05, 4.50, Math.pow(sx, 0.86));
      const tier = Math.floor(sx * 3.0);
      const alignedR = 2.32 + tier * 0.42 + (sx * 2.0 - 1.0) * 0.10;
      const orbitR = lerp(baseR, alignedR, alignC) * (1.0 + disperse * 0.30 * (0.35 + sww));
      const ang = sy * TAU + t * (0.065 + 0.20 * ey) * orbitSpeed;
      const incl = lerp(szz * 1.55 - 0.78, (szz - 0.5) * 0.20, alignC);
      const ecc = 0.76 + 0.24 * alignC;
      let px = Math.cos(ang) * orbitR, py = 0.0, pz = Math.sin(ang) * orbitR * ecc;
      const ci = Math.cos(incl), si = Math.sin(incl);
      let ty = py * ci - pz * si; pz = py * si + pz * ci; py = ty;
      const zi = (sww - 0.5) * 0.34 + alignC * 0.04;
      const czi = Math.cos(zi), szi = Math.sin(zi);
      ty = px * szi + py * czi; px = px * czi - py * szi; py = ty;
      let yFloat = Math.sin(ang * 2.0 + sy * 17.0 + t * 0.50) * (0.20 + 0.45 * ez) * (1.0 + disperse * 2.0);
      yFloat += Math.sin(t * 0.55 + sy * 41.0) * disperse * 0.75;
      yFloat -= alignC * 0.18;
      const bx = center[0] + px, by = Math.max(center[1] + py + yFloat + alignC * 0.46, seaY + 0.32), bz = center[2] + pz;

      // tangent frame
      const sag = Math.sin(ang);
      let tx = -sag, tz = Math.cos(ang) * ecc;
      const tl = Math.hypot(tx, tz) || 1; tx /= tl; tz /= tl;
      let sdx = -tz, sdz = tx; // cross(tangDir, up) = (-tz, 0, tx)
      let upx = -sdz * 0 - 0, // cross(side, tangDir)
          upy = sdz * tx - sdx * tz,
          upz = sdx * 0 - 0 * tx;
      upx = 0 * tz - sdz * 0; // (side.y*tang.z - side.z*tang.y) with side.y=0 → -sdz*0 = 0
      // side = (sdx, 0, sdz); up = side × tang = (0*tz - sdz*0, sdz*tx - sdx*tz, sdx*0 - 0*tx) = (0, sdz*tx - sdx*tz, 0)??
      // NOTE: both side and tang are horizontal, so side × tang is vertical (0, ±1, 0).
      upx = 0; upz = 0; upy = (sdz * tx - sdx * tz) >= 0 ? 1 : -1;

      // camera lens / sight-line shrink
      const ctx = bx - eye[0], cty = by - eye[1], ctz = bz - eye[2];
      const camDist = Math.hypot(ctx, cty, ctz) || 0.001;
      const invCd = 1 / camDist;
      const cdx = ctx * invCd, cdy = cty * invCd, cdz = ctz * invCd;
      const cdv = camToCoreX * cdx + camToCoreY * cdy + camToCoreZ * cdz;
      const perp = Math.hypot(camToCoreX - cdx * cdv, camToCoreY - cdy * cdv, camToCoreZ - cdz * cdv);
      const sightClear = smoothstep(1.05, 2.0, perp);
      const lensClear = smoothstep(2.9, 5.4, camDist);
      const shrink = camDist < distToCore + 0.25 ? lerp(0.16, 1.0, sightClear) : 1.0;
      const sc = (0.16 + ew * 0.32) * shardScale * reveal * lerp(0.24, 1.0, lensClear) * shrink;
      const su = 0.56 * sc, sv = sc, sw = 0.56 * sc;

      // rotation R = Ry(aY) * Rx(aX) * Rz(aZ), applied to basis vectors
      const tumbleAmt = (0.20 + ey * 0.30) * (1.0 - 0.78 * alignC);
      const spin = t * (0.30 + ez * 0.85) + sww * 37.0;
      const aZ = spin * 0.55 * tumbleAmt + szz * 2.0 * (1.0 - alignC);
      const aX = spin * 0.75 * tumbleAmt + sy * 3.0 * (1.0 - alignC);
      const aY = spin * 0.40 * tumbleAmt;
      const czr = Math.cos(aZ), szr = Math.sin(aZ), cxr = Math.cos(aX), sxr = Math.sin(aX), cyr = Math.cos(aY), syr = Math.sin(aY);
      // rotated images of e_x, e_y, e_z
      // e_x: Rz -> (czr, szr, 0); Rx -> (czr, szr*cxr, szr*sxr); Ry -> (czr*cyr + szr*sxr*syr, szr*cxr, -czr*syr + szr*sxr*cyr)
      const r0x = czr * cyr + szr * sxr * syr, r0y = szr * cxr, r0z = -czr * syr + szr * sxr * cyr;
      // e_y: Rz -> (-szr, czr, 0); Rx -> (-szr, czr*cxr, czr*sxr); Ry -> (-szr*cyr + czr*sxr*syr, czr*cxr, szr*syr + czr*sxr*cyr)
      const r1x = -szr * cyr + czr * sxr * syr, r1y = czr * cxr, r1z = szr * syr + czr * sxr * cyr;
      // e_z: Rz -> (0,0,1); Rx -> (0, -sxr, cxr); Ry -> (syr*cxr, -sxr, cyr*cxr)
      const r2x = syr * cxr, r2y = -sxr, r2z = cyr * cxr;

      const o = i * 24;
      // colX = side*su*r0.x + tang*sv*r0.y + up*sw*r0.z
      out[o + 0] = sdx * su * r0x + tx * sv * r0y;
      out[o + 1] = upy * sw * r0z;
      out[o + 2] = sdz * su * r0x + tz * sv * r0y;
      out[o + 3] = ex; // hue
      out[o + 4] = sdx * su * r1x + tx * sv * r1y;
      out[o + 5] = upy * sw * r1z;
      out[o + 6] = sdz * su * r1x + tz * sv * r1y;
      out[o + 7] = 0;
      out[o + 8] = sdx * su * r2x + tx * sv * r2y;
      out[o + 9] = upy * sw * r2z;
      out[o + 10] = sdz * su * r2x + tz * sv * r2y;
      out[o + 11] = 0;
      // normal columns
      out[o + 12] = sdx * r0x + tx * r0y;
      out[o + 13] = upy * r0z;
      out[o + 14] = sdz * r0x + tz * r0y;
      out[o + 15] = bx;
      out[o + 16] = sdx * r1x + tx * r1y;
      out[o + 17] = upy * r1z;
      out[o + 18] = sdz * r1x + tz * r1y;
      out[o + 19] = by;
      out[o + 20] = sdx * r2x + tx * r2y;
      out[o + 21] = upy * r2z;
      out[o + 22] = sdz * r2x + tz * r2y;
      out[o + 23] = bz;
    }
    const gl = this.gl;
    gl.bindBuffer(gl.ARRAY_BUFFER, this.shardInst.buf);
    gl.bufferSubData(gl.ARRAY_BUFFER, 0, out);
  }

  // Per-instance transform bake for the instrument tick ring (108 ticks instead of 3,888 vertex evaluations).
  updateTickInstances(reveal) {
    const m = this.moodCur;
    const t = this.time;
    const center = WORLD.engineCenter;
    const out = this.tickInst.data;
    const seeds = this.tickSeeds.seeds;
    const tiltX = 1.07 + (m.ringSpread - 1) * 0.25;
    const tiltZ = 0.24 + (m.ringSpread - 1) * 0.12;
    const cx = Math.cos(tiltX), sx = Math.sin(tiltX);
    const cz = Math.cos(tiltZ), sz = Math.sin(tiltZ);
    for (let i = 0; i < this.tickCount; i++) {
      const k = i * 4;
      const a = seeds[k] * TAU + t * 0.035 * m.ringSpeed;
      const longTick = seeds[k + 1] >= 0.76 ? 1 : 0;
      const layer = seeds[k + 2] >= 0.60 ? 1 : 0;
      const len = longTick ? 0.205 : 0.034;
      const rad = 2.88 + layer * 0.14 + seeds[k + 3] * 0.02;
      const zoff = 0.055 + layer * 0.12 + len * 0.5;
      const ca = Math.cos(a), sa = Math.sin(a);
      // radial = (ca, 0, sa), tangent = (-sa, 0, ca)
      // v' = Rz(Rx(v)): rx = Rz_x((vx, vy*cx - vz*sx, vy*sx + vz*cx))
      const zofR = rad + zoff;
      const ofx = ca * zofR, ofz = sa * zofR;
      const ofy1 = -ofz * sx, ofz1 = ofz * cx;
      const o = i * 16;
      out[o + 0] = (-sa * 0.018) * cz - (0) * sz; // colX x part (vy=0 for tangent)
      const txv = -sa * 0.018, tyv = 0, tzv = ca * 0.018;
      const ty1 = tyv * cx - tzv * sx, tz1 = tyv * sx + tzv * cx;
      out[o + 0] = (txv * cz - ty1 * sz) * reveal;
      out[o + 1] = (txv * sz + ty1 * cz) * reveal;
      out[o + 2] = tz1 * reveal;
      out[o + 3] = 0;
      // colY = R * (0, 0.016, 0)
      const yy1 = 0.016 * cx, yz1 = 0.016 * sx;
      out[o + 4] = (-yy1 * sz) * reveal;
      out[o + 5] = (yy1 * cz) * reveal;
      out[o + 6] = yz1 * reveal;
      out[o + 7] = 0;
      // colZ = R * radial * len
      const zx = ca * len, zz = sa * len;
      const zy1 = -zz * sx, zz1 = zz * cx;
      out[o + 8] = (zx * cz - zy1 * sz) * reveal;
      out[o + 9] = (zx * sz + zy1 * cz) * reveal;
      out[o + 10] = zz1 * reveal;
      out[o + 11] = 0;
      // offset + brightness
      out[o + 12] = center[0] + (ofx * cz - ofy1 * sz) * reveal;
      out[o + 13] = center[1] + (ofx * sz + ofy1 * cz) * reveal;
      out[o + 14] = center[2] + ofz1 * reveal;
      out[o + 15] = (0.32 + 0.68 * longTick) * (1.0 + 0.65 * layer);
    }
    const gl = this.gl;
    gl.bindBuffer(gl.ARRAY_BUFFER, this.tickInst.buf);
    gl.bufferSubData(gl.ARRAY_BUFFER, 0, out);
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

    // ----- 1. SCENE TARGET & SKY LAYER ----------------------------------
    // Sky + sea + halo are smooth, low-frequency light layers: rendered together in a quarter-resolution LDR
    // target and combined with the object scene inside the bright + composite passes (no full-res copy blits).
    {
      const q = this.rtBgQ;
      q.bind();
      gl.disable(gl.BLEND);
      gl.disable(gl.DEPTH_TEST);
      gl.depthMask(false);
      const p = this.prog.bg.use();
      p.v3('uCamPos', this.eye).v3('uCamRight', this.right).v3('uCamUp', this.up).v3('uCamFwd', this.fwd)
        .f('uTanHalfFov', Math.tan(this.cam.fov * Math.PI / 360)).f('uAspect', this.cssW / Math.max(1, this.cssH))
        .f('uTime', time).v3('uNebA', m.nebA).v3('uNebB', m.nebB).v3('uNebC', m.nebC)
        .v3('uCoreA', m.coreA).v3('uCoreB', m.coreB).v3('uCoreC', m.coreC).v3('uCorePos', center)
        .f('uHalo', m.haloIntensity).f('uSurge', surge).f('uSeaY', WORLD.seaY).f('uSeaStrength', m.seaStrength)
        .f('uLowCost', (this.quality === 'soft' && !this.dbg.includes('full')) ? 1.0 : 0.0);
      gl.bindVertexArray(this.fs.vao);
      gl.drawArrays(gl.TRIANGLES, 0, 3);
      // Halo / lens atmosphere, additively blended over the sky directly in rtBgQ
      gl.enable(gl.BLEND);
      gl.blendFunc(gl.ONE, gl.ONE);
      const hp = this.prog.halo.use();
      hp.v3('uCenter', center).v3('uCamRight', this.right).v3('uCamUp', this.up).f('uSize', 7.55)
        .m4('uView', this.view).m4('uProj', this.proj).f('uTime', time).f('uPulse', pulseForAct)
        .f('uSurge', surge).f('uIntensity', m.haloIntensity * (0.94 + 0.14 * m.coreFlare + 0.08 * m.coreLaminar)).f('uReveal', clamp(m.coreReveal, 0, 1.1))
        .v3('uCoreB', m.coreB).v3('uCoreC', m.coreC).v3('uEmissive', m.emissive);
      this.haloMesh.draw();
    }
    // Object scene target: cleared to transparent (coverage alpha = 0 sky, 1 opaque) + depth 1
    this.rtScene.bind();
    gl.disable(gl.BLEND);
    gl.disable(gl.DEPTH_TEST);
    gl.depthMask(true);
    gl.clearColor(0, 0, 0, 0);
    gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);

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

    // Armillary rings (each style has its own specialised shader: no runtime style branching)
    {
      const T = m4Translate(center[0], center[1], center[2]);
      const glyphBase = 0.78 + 0.22 * clamp(m.ringSpread, 0, 1.3);
      for (let i = 0; i < this.rings.length; i++) {
        const r = this.rings[i];
        const p = this.prog.ring[r.style].use();
        const spread = m.ringSpread;
        const scale = clamp(m.ringReveal * (1 + (spread - 1) * (i === 0 ? 0.15 : i === 2 ? 0.55 : 0.32)), 0.02, 1.25);
        const tx = r.x * spread + Math.sin(time * 0.21 + i * 1.7) * 0.012 * spread;
        const tz = r.z * spread + Math.cos(time * 0.17 + i) * 0.014 * spread;
        const ty = r.y + (spread - 1) * 0.42 * r.dir;
        const orient = m4Mul(m4RotZ(tz), m4Mul(m4RotX(tx), m4RotY(ty)));
        const spin = m4RotY(r.phase + time * r.spin * m.ringSpeed);
        const model = m4Mul(T, m4Mul(orient, m4Mul(spin, m4Scale(scale))));
        p.v3('uCamPos', this.eye).v3('uBaseCol', m.ringBase).v3('uHiCol', m.ringHi)
          .v3('uEmissive', m.emissive).v3('uAccent', m.accent)
          .f('uTime', time).f('uPulse', pulseForAct).f('uSurge', surge).f('uCoreDim', 0)
          .m4('uView', this.view).m4('uProj', this.proj).m4('uModel', model)
          .f('uArcCount', r.arcCount).f('uArcFraction', r.arcFrac).f('uArcOffset', r.arcOffset)
          .f('uGlyphStrength', r.glyph * glyphBase * (act === 3 ? 0.72 : 1.0));
        r.mesh.draw();
      }
    }

    // Floating shards (per-instance transforms baked on CPU, uploaded once per frame)
    {
      this.updateShardInstances();
      const p = this.prog.shard.use();
      p.m4('uView', this.view).m4('uProj', this.proj).f('uPulse', pulseForAct).f('uSurge', surge)
        .v3('uCamPos', this.eye).v3('uBaseCol', m.ringBase)
        .v3('uHiCol', m.ringHi).v3('uEmissive', m.emissive).v3('uAccent', m.accent);
      gl.bindVertexArray(this.shardMesh.vao);
      gl.drawArraysInstanced(gl.TRIANGLES, 0, this.shardMesh.count, this.shardCount);
    }

    // Instrument tick ring (per-instance transforms baked on CPU)
    if (m.tickReveal > 0.02) {
      const tickReveal = clamp(m.tickReveal, 0, 1.08);
      this.updateTickInstances(tickReveal);
      const p = this.prog.tick.use();
      p.m4('uView', this.view).m4('uProj', this.proj).v3('uHiCol', m.ringHi)
        .v3('uEmissive', m.emissive).f('uPulse', pulseForAct).f('uOpacity', clamp(m.tickReveal, 0, 1.05));
      gl.bindVertexArray(this.tickMesh.vao);
      gl.drawArraysInstanced(gl.TRIANGLES, 0, 36, this.tickCount);
    }

    // ----- 2. ADDITIVE PARTICLES & LIGHT --------------------------------
    // RGB adds, alpha coverage is left untouched (ZERO source / ONE dest) so sky pixels stay alpha 0.
    gl.enable(gl.BLEND);
    gl.blendFuncSeparate(gl.ONE, gl.ONE, gl.ZERO, gl.ONE);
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

    // Orbital light streaks (merged non-instanced triangle list baked on CPU)
    {
      this.updateStreakInstances();
      const p = this.prog.streak.use();
      p.m4('uView', this.view).m4('uProj', this.proj).f('uAlpha', 0.70 * clamp(m.diskAlpha, 0.3, 1.15));
      gl.bindVertexArray(this.streaks.vao);
      gl.drawArrays(gl.TRIANGLES, 0, this.streaks.count);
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

    // Bright pass: coverage scene + sky layer -> quarter-res LDR bright buffer
    this.rtBright.bind();
    {
      const p = this.prog.bright.use();
      p.tex('uTex', this.rtScene.texture).tex('uBg', this.rtBgQ.texture)
        .v2('uTexel', 1 / this.rtScene.w, 1 / this.rtScene.h)
        .f('uThreshold', 0.78).f('uKnee', 0.34);
      gl.bindVertexArray(this.fs.vao);
      gl.drawArrays(gl.TRIANGLES, 0, 3);
    }
    // Single-pass multi-scale bloom + anamorphic streak, pre-combined into quarter-res LDR rtBloom
    this.rtBloom.bind();
    {
      const p = this.prog.bloomMega.use();
      p.tex('uTex', this.rtBright.texture)
        .v2('uTexel', 1 / this.rtBright.w, 1 / this.rtBright.h)
        .f('uBloomStr', m.bloom).f('uStreakStr', 0.34 + 0.20 * surge + 0.10 * (m.haloIntensity - 1))
        .f('uSurge', surge).v3('uHighTint', m.highTint);
      gl.bindVertexArray(this.fs.vao);
      gl.drawArrays(gl.TRIANGLES, 0, 3);
    }

    // Composite straight to the (internal-resolution) canvas; the compositor upscales it to the viewport.
    gl.bindFramebuffer(gl.FRAMEBUFFER, null);
    gl.viewport(0, 0, this.canvas.width, this.canvas.height);
    {
      const p = this.prog.composite.use();
      p.tex('uScene', this.rtScene.texture).tex('uBloom', this.rtBloom.texture).tex('uBg', this.rtBgQ.texture)
        .tex('uOverlay', this.edgeLutTex).tex('uOverlayIntro', this.introEdgeLutTex).tex('uIntroLut', this.introLutTex)
        .v2('uResolution', this.canvas.width, this.canvas.height).f('uTime', time)
        .f('uExposure', m.exposure)
        .f('uCA', m.ca).f('uWarp', 0.010 + (act === 3 ? 0.012 : 0) + 0.02 * surge)
        .f('uSurge', surge).f('uGrain', m.grain).f('uVignette', m.vignette).f('uFlash', this.flash)
        .f('uIntroShade', this.introShade)
        .v3('uShadowTint', m.shadowTint).v3('uHighTint', m.highTint);
      gl.bindVertexArray(this.fs.vao);
      gl.drawArrays(gl.TRIANGLES, 0, 3);
    }
    gl.bindVertexArray(null);
  }
}

const app = new AetherionApp();
window.__AETHERION__ = app;
