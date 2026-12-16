// ÆTHERION — minimal hand-written math kit (no libraries).

export const TAU = Math.PI * 2;
export const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
export const lerp = (a, b, t) => a + (b - a) * t;
export const smoothstep = (a, b, x) => {
  const t = clamp((x - a) / (b - a), 0, 1);
  return t * t * (3 - 2 * t);
};
export const damp = (current, target, lambda, dt) =>
  current + (target - current) * (1 - Math.exp(-lambda * dt));
export const fract = (x) => x - Math.floor(x);

export function v3(x = 0, y = 0, z = 0) {
  return [x, y, z];
}
export function v3Add(a, b) {
  return [a[0] + b[0], a[1] + b[1], a[2] + b[2]];
}
export function v3Sub(a, b) {
  return [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
}
export function v3Scale(a, s) {
  return [a[0] * s, a[1] * s, a[2] * s];
}
export function v3Dot(a, b) {
  return a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
}
export function v3Cross(a, b) {
  return [
    a[1] * b[2] - a[2] * b[1],
    a[2] * b[0] - a[0] * b[2],
    a[0] * b[1] - a[1] * b[0],
  ];
}
export function v3Len(a) {
  return Math.hypot(a[0], a[1], a[2]);
}
export function v3Norm(a) {
  const l = Math.hypot(a[0], a[1], a[2]) || 1;
  return [a[0] / l, a[1] / l, a[2] / l];
}

export function hexToRgb(hex) {
  const h = hex.replace('#', '');
  const n = parseInt(h.length === 3 ? h.split('').map((c) => c + c).join('') : h, 16);
  return [((n >> 16) & 255) / 255, ((n >> 8) & 255) / 255, (n & 255) / 255];
}
export function rgbToCss(a, alpha = 1) {
  const c = a.map((v) => Math.round(clamp(v, 0, 1) * 255));
  return `rgba(${c[0]}, ${c[1]}, ${c[2]}, ${alpha})`;
}
export function mixRgb(a, b, t) {
  return [lerp(a[0], b[0], t), lerp(a[1], b[1], t), lerp(a[2], b[2], t)];
}

// Column-major 4x4 matrices.
export function m4Identity() {
  const m = new Float32Array(16);
  m[0] = m[5] = m[10] = m[15] = 1;
  return m;
}
export function m4Mul(a, b) {
  const o = new Float32Array(16);
  for (let c = 0; c < 4; c++) {
    for (let r = 0; r < 4; r++) {
      o[c * 4 + r] =
        a[0 * 4 + r] * b[c * 4 + 0] +
        a[1 * 4 + r] * b[c * 4 + 1] +
        a[2 * 4 + r] * b[c * 4 + 2] +
        a[3 * 4 + r] * b[c * 4 + 3];
    }
  }
  return o;
}
export function m4Translate(x, y, z) {
  const m = m4Identity();
  m[12] = x;
  m[13] = y;
  m[14] = z;
  return m;
}
export function m4Scale(x, y = x, z = x) {
  const m = m4Identity();
  m[0] = x;
  m[5] = y;
  m[10] = z;
  return m;
}
export function m4RotX(a) {
  const m = m4Identity();
  const c = Math.cos(a), s = Math.sin(a);
  m[5] = c; m[6] = s; m[9] = -s; m[10] = c;
  return m;
}
export function m4RotY(a) {
  const m = m4Identity();
  const c = Math.cos(a), s = Math.sin(a);
  m[0] = c; m[2] = -s; m[8] = s; m[10] = c;
  return m;
}
export function m4RotZ(a) {
  const m = m4Identity();
  const c = Math.cos(a), s = Math.sin(a);
  m[0] = c; m[1] = s; m[4] = -s; m[5] = c;
  return m;
}
export function m4Perspective(fovY, aspect, near, far) {
  const f = 1 / Math.tan(fovY / 2);
  const m = new Float32Array(16);
  m[0] = f / aspect;
  m[5] = f;
  m[10] = (far + near) / (near - far);
  m[11] = -1;
  m[14] = (2 * far * near) / (near - far);
  return m;
}
export function m4LookAt(eye, target, up) {
  const f = v3Norm(v3Sub(target, eye));
  const s = v3Norm(v3Cross(f, up));
  const u = v3Cross(s, f);
  const m = new Float32Array(16);
  m[0] = s[0]; m[4] = s[1]; m[8] = s[2];
  m[1] = u[0]; m[5] = u[1]; m[9] = u[2];
  m[2] = -f[0]; m[6] = -f[1]; m[10] = -f[2];
  m[12] = -v3Dot(s, eye);
  m[13] = -v3Dot(u, eye);
  m[14] = v3Dot(f, eye);
  m[15] = 1;
  return m;
}
export function m4Basis(right, up, fwd) {
  // mat3 for disk tilt, column-major
  return new Float32Array([
    right[0], right[1], right[2],
    up[0], up[1], up[2],
    fwd[0], fwd[1], fwd[2],
  ]);
}

export function projectPoint(world, viewProj) {
  const x = world[0], y = world[1], z = world[2];
  const cx = viewProj[0] * x + viewProj[4] * y + viewProj[8] * z + viewProj[12];
  const cy = viewProj[1] * x + viewProj[5] * y + viewProj[9] * z + viewProj[13];
  const cw = viewProj[3] * x + viewProj[7] * y + viewProj[11] * z + viewProj[15];
  const iw = cw !== 0 ? 1 / cw : 0;
  return { x: cx * iw, y: cy * iw, w: cw };
}
