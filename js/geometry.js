// ÆTHERION — procedural geometry. Every vertex is born here, at runtime.
import { TAU } from './math.js';

export function mulberry32(seed) {
  let a = seed >>> 0;
  return function rand() {
    a |= 0; a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

export function buildSphere(latSeg = 84, lonSeg = 112) {
  const pos = [], nor = [], uv = [], idx = [];
  for (let y = 0; y <= latSeg; y++) {
    const v = y / latSeg;
    const lat = -Math.PI / 2 + v * Math.PI;
    const cl = Math.cos(lat), sl = Math.sin(lat);
    for (let x = 0; x <= lonSeg; x++) {
      const u = x / lonSeg;
      const lon = u * TAU;
      const px = cl * Math.cos(lon), py = sl, pz = cl * Math.sin(lon);
      pos.push(px, py, pz);
      nor.push(px, py, pz);
      uv.push(u, v);
    }
  }
  const row = lonSeg + 1;
  for (let y = 0; y < latSeg; y++) {
    for (let x = 0; x < lonSeg; x++) {
      const a = y * row + x, b = a + row, c = a + 1, d = b + 1;
      idx.push(a, c, b, b, c, d);
    }
  }
  return { positions: new Float32Array(pos), normals: new Float32Array(nor), uvs: new Float32Array(uv), indices: idx };
}

export function buildTorus(R, r, segU = 220, segV = 24) {
  const pos = [], nor = [], uv = [], idx = [];
  for (let j = 0; j <= segV; j++) {
    const fv = j / segV;
    const v = fv * TAU - Math.PI; // outer equator lands at uv.y = 0.5
    const cv = Math.cos(v), sv = Math.sin(v);
    for (let i = 0; i <= segU; i++) {
      const fu = i / segU;
      const u = fu * TAU;
      const cu = Math.cos(u), su = Math.sin(u);
      const rr = R + r * cv;
      pos.push(rr * cu, r * sv, rr * su);
      nor.push(cv * cu, sv, cv * su);
      uv.push(fu, fv);
    }
  }
  const row = segU + 1;
  for (let j = 0; j < segV; j++) {
    for (let i = 0; i < segU; i++) {
      const a = j * row + i, b = a + row, c = a + 1, d = b + 1;
      idx.push(a, c, b, b, c, d);
    }
  }
  return { positions: new Float32Array(pos), normals: new Float32Array(nor), uvs: new Float32Array(uv), indices: idx };
}

export function buildCrystal() {
  const pos = [], nor = [];
  const tipTop = [0, 1.28, 0];
  const tipBot = [0, -1.05, 0];
  const hex = (radius, y, phase = 0) => {
    const arr = [];
    for (let k = 0; k < 6; k++) {
      const a = (k / 6) * TAU + phase;
      arr.push([Math.cos(a) * radius, y, Math.sin(a) * radius]);
    }
    return arr;
  };
  const up = hex(0.30, 0.34, 0.16);
  const lo = hex(0.22, -0.34, 0.16);
  const tri = (a, b, c) => {
    const ab = [b[0] - a[0], b[1] - a[1], b[2] - a[2]];
    const ac = [c[0] - a[0], c[1] - a[1], c[2] - a[2]];
    let nx = ab[1] * ac[2] - ab[2] * ac[1];
    let ny = ab[2] * ac[0] - ab[0] * ac[2];
    let nz = ab[0] * ac[1] - ab[1] * ac[0];
    const l = Math.hypot(nx, ny, nz) || 1;
    nx /= l; ny /= l; nz /= l;
    for (const v of [a, b, c]) { pos.push(v[0], v[1], v[2]); nor.push(nx, ny, nz); }
  };
  for (let k = 0; k < 6; k++) {
    const n = (k + 1) % 6;
    tri(tipTop, up[n], up[k]);
    tri(up[k], up[n], lo[n]);
    tri(up[k], lo[n], lo[k]);
    tri(lo[k], lo[n], tipBot);
  }
  return { positions: new Float32Array(pos), normals: new Float32Array(nor), uvs: null, indices: null };
}

export function buildBox() {
  const pos = [], nor = [];
  const faces = [
    [[1, 1, 1], [-1, 1, 1], [-1, -1, 1], [1, -1, 1], [0, 0, 1]],
    [[-1, 1, -1], [1, 1, -1], [1, -1, -1], [-1, -1, -1], [0, 0, -1]],
    [[-1, 1, 1], [-1, 1, -1], [-1, -1, -1], [-1, -1, 1], [-1, 0, 0]],
    [[1, 1, -1], [1, 1, 1], [1, -1, 1], [1, -1, -1], [1, 0, 0]],
    [[-1, 1, -1], [-1, 1, 1], [1, 1, 1], [1, 1, -1], [0, 1, 0]],
    [[-1, -1, 1], [-1, -1, -1], [1, -1, -1], [1, -1, 1], [0, -1, 0]],
  ];
  for (const [a, b, c, d, n] of faces) {
    for (const v of [a, b, c, a, c, d]) {
      pos.push(v[0], v[1], v[2]);
      nor.push(n[0], n[1], n[2]);
    }
  }
  return { positions: new Float32Array(pos), normals: new Float32Array(nor), uvs: null, indices: null };
}

export function buildHaloQuad() {
  return {
    positions: new Float32Array([-1, -1, 0, 1, -1, 0, -1, 1, 0, 1, 1, 0]),
    normals: null,
    uvs: new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]),
    indices: [0, 1, 2, 2, 1, 3],
  };
}

export function buildDiskSeeds(count = 6800, seed = 0xa37e) {
  const rand = mulberry32(seed);
  const a = new Float32Array(count * 4);
  const b = new Float32Array(count * 2);
  for (let i = 0; i < count; i++) {
    a[i * 4 + 0] = rand();
    a[i * 4 + 1] = rand();
    a[i * 4 + 2] = rand();
    a[i * 4 + 3] = rand();
    b[i * 2 + 0] = rand();
    b[i * 2 + 1] = rand();
  }
  return { seeds: a, extra: b, count };
}

export function buildDustSeeds(count = 620, seed = 0xd057) {
  const rand = mulberry32(seed);
  const a = new Float32Array(count * 4);
  const b = new Float32Array(count * 2);
  for (let i = 0; i < count; i++) {
    a[i * 4 + 0] = rand();
    a[i * 4 + 1] = rand();
    a[i * 4 + 2] = rand();
    a[i * 4 + 3] = rand();
    b[i * 2 + 0] = rand();
    b[i * 2 + 1] = rand();
  }
  return { seeds: a, extra: b, count };
}

export function buildStarData(count = 1900, seed = 0x57a2) {
  const rand = mulberry32(seed);
  const pos = new Float32Array(count * 3);
  const seeds = new Float32Array(count * 4);
  for (let i = 0; i < count; i++) {
    const u = rand() * 2 - 1;
    const th = rand() * TAU;
    const r = 42 + rand() * 48;
    const s = Math.sqrt(1 - u * u);
    pos[i * 3 + 0] = Math.cos(th) * s * r;
    pos[i * 3 + 1] = u * r * 0.75 + 5;
    pos[i * 3 + 2] = Math.sin(th) * s * r;
    seeds[i * 4 + 0] = 0.4 + rand() * 2.4; // twinkle speed
    seeds[i * 4 + 1] = rand();            // phase
    seeds[i * 4 + 2] = rand();            // size class
    seeds[i * 4 + 3] = rand();            // color temperature
  }
  return { pos, seeds, count };
}

export function buildStreakSeeds(count = 300, seed = 0x57ea) {
  const rand = mulberry32(seed);
  const seeds = new Float32Array(count * 4);
  const extra = new Float32Array(count * 2);
  for (let i = 0; i < count; i++) {
    seeds[i * 4 + 0] = rand();
    seeds[i * 4 + 1] = rand();
    seeds[i * 4 + 2] = rand();
    seeds[i * 4 + 3] = 0.25 + rand() * 0.75;
    extra[i * 2 + 0] = rand();
    extra[i * 2 + 1] = rand();
  }
  return { seeds, extra, count };
}

export function buildShardSeeds(count = 190, seed = 0x5a4d) {
  const rand = mulberry32(seed);
  const seeds = new Float32Array(count * 4);
  const extra = new Float32Array(count * 4);
  for (let i = 0; i < count; i++) {
    seeds[i * 4 + 0] = rand();
    seeds[i * 4 + 1] = rand();
    seeds[i * 4 + 2] = rand();
    seeds[i * 4 + 3] = rand();
    extra[i * 4 + 0] = rand();
    extra[i * 4 + 1] = 0.35 + rand() * 0.9;
    extra[i * 4 + 2] = rand();
    extra[i * 4 + 3] = 0.35 + Math.pow(rand(), 1.7) * 1.1;
  }
  return { seeds, extra, count };
}

export function buildTickSeeds(count = 108, seed = 0x71c4) {
  const rand = mulberry32(seed);
  const s = new Float32Array(count * 4);
  for (let i = 0; i < count; i++) {
    s[i * 4 + 0] = i / count;
    s[i * 4 + 1] = rand();
    s[i * 4 + 2] = rand();
    s[i * 4 + 3] = rand();
  }
  return { seeds: s, count };
}
