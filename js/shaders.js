// ÆTHERION — every shader in this file was written by hand for raw WebGL2.
// No GLSL libraries, no imported effect packs. Just math and light.

export const NOISE = /* glsl */ `
float hash11(float p){ p = fract(p * 0.1031); p *= p + 33.33; p *= p + p; return fract(p); }
float hash21(vec2 p){ vec3 p3 = fract(vec3(p.xyx) * 0.1031); p3 += dot(p3, p3.yzx + 33.33); return fract((p3.x + p3.y) * p3.z); }
float hash31(vec3 p3){ p3 = fract(p3 * 0.1031); p3 += dot(p3, p3.zyx + 31.32); return fract((p3.x + p3.y) * p3.z); }

float vnoise3(vec3 x){
  vec3 i = floor(x); vec3 f = fract(x);
  f = f * f * (3.0 - 2.0 * f);
  float n000 = hash31(i);
  float n100 = hash31(i + vec3(1.0, 0.0, 0.0));
  float n010 = hash31(i + vec3(0.0, 1.0, 0.0));
  float n110 = hash31(i + vec3(1.0, 1.0, 0.0));
  float n001 = hash31(i + vec3(0.0, 0.0, 1.0));
  float n101 = hash31(i + vec3(1.0, 0.0, 1.0));
  float n011 = hash31(i + vec3(0.0, 1.0, 1.0));
  float n111 = hash31(i + vec3(1.0, 1.0, 1.0));
  return mix(mix(mix(n000, n100, f.x), mix(n010, n110, f.x), f.y),
             mix(mix(n001, n101, f.x), mix(n011, n111, f.x), f.y), f.z);
}

float fbm3(vec3 p){
  float a = 0.5, s = 0.0;
  for(int i = 0; i < 4; i++){
    s += a * vnoise3(p);
    p = p * 2.03 + vec3(13.7, 7.1, 5.3);
    a *= 0.5;
  }
  return s / 0.9375;
}

float vnoise2(vec2 x){
  vec2 i = floor(x); vec2 f = fract(x);
  f = f * f * (3.0 - 2.0 * f);
  float a = hash21(i);
  float b = hash21(i + vec2(1.0, 0.0));
  float c = hash21(i + vec2(0.0, 1.0));
  float d = hash21(i + vec2(1.0, 1.0));
  return mix(mix(a, b, f.x), mix(c, d, f.x), f.y);
}

float fbm2(vec2 p){
  float a = 0.5, s = 0.0;
  for(int i = 0; i < 4; i++){
    s += a * vnoise2(p);
    p = p * 2.04 + vec2(11.3, 7.9);
    a *= 0.5;
  }
  return s / 0.9375;
}

// Two-octave variants used by the software-GPU tier: same shapes, roughly half the ALU cost.
float fbm3Low(vec3 p){
  return (0.5 * vnoise3(p) + 0.25 * vnoise3(p * 2.03 + vec3(13.7, 7.1, 5.3))) / 0.75;
}
float fbm3Mid(vec3 p){
  float s = 0.5 * vnoise3(p);
  p = p * 2.03 + vec3(13.7, 7.1, 5.3); s += 0.25 * vnoise3(p);
  p = p * 2.03 + vec3(13.7, 7.1, 5.3); s += 0.125 * vnoise3(p);
  return s / 0.875;
}
`;

export const FS_VS = /* glsl */ `#version 300 es
precision highp float;
layout(location = 0) in vec2 aPos;
out vec2 vUv;
void main(){
  vUv = aPos * 0.5 + 0.5;
  gl_Position = vec4(aPos, 0.0, 1.0);
}`;

/* ------------------------------------------------------------------ */
/*  COSMIC SEA + NEBULA BACKDROP                                       */
/* ------------------------------------------------------------------ */
export const BG_FS = /* glsl */ `#version 300 es
precision highp float;
in vec2 vUv;
out vec4 fragColor;

uniform vec3 uCamPos;
uniform vec3 uCamRight;
uniform vec3 uCamUp;
uniform vec3 uCamFwd;
uniform float uTanHalfFov;
uniform float uAspect;
uniform float uTime;
uniform vec3 uNebA;
uniform vec3 uNebB;
uniform vec3 uNebC;
uniform vec3 uCoreA;
uniform vec3 uCoreB;
uniform vec3 uCoreC;
uniform vec3 uCorePos;
uniform float uHalo;
uniform float uSurge;
uniform float uSeaY;
uniform float uSeaStrength;
uniform float uLowCost;

${NOISE}

vec3 skyColor(vec3 rd){
  float t = uTime;
  vec3 c = mix(uNebA * 0.16, uNebA * 0.52 + uNebB * 0.055 + uNebC * 0.012, smoothstep(-0.9, 1.0, rd.y * 0.5 + 0.5));

  vec3 bn = vec3(0.420758, 0.781407, -0.460830);
  float bd = dot(rd, bn);
  vec3 q = rd * 2.15 + vec3(0.0, t * 0.006, 0.0);
  vec3 q2 = vec3(q.x * 1.2 + q.z * 0.35, q.y, q.z * 0.8 - q.x * 0.2);
  float w, cloud;
  if(uLowCost > 0.5){
    w = vnoise3(q2 * 1.15 + vec3(1.7, 3.1, 0.4));
    cloud = fbm3Low(q2 * 1.85 + w * 1.35 + vec3(w * 0.7, -t * 0.01, 0.0));
  } else {
    w = fbm3(q2 * 1.15 + vec3(1.7, 3.1, 0.4));
    cloud = fbm3(q2 * 1.85 + w * 1.55 + vec3(w * 0.7, -t * 0.01, 0.0));
  }
  float band = exp(-bd * bd * 6.0);
  float dust = smoothstep(0.43, 0.74, cloud);
  c += uNebB * band * (0.024 + dust * 0.56) * 0.96;
  // fractional powers via sqrt/mul chains: band^1.625 and dust^2.625 (within 0.03 of 1.6/2.6)
  float bandS = sqrt(band);
  float dust2 = dust * dust;
  c += uNebC * (band * bandS * sqrt(sqrt(bandS))) * (dust2 * sqrt(dust) * sqrt(sqrt(sqrt(dust)))) * 0.30;
  c *= 1.0 - 0.44 * band * (1.0 - smoothstep(0.42, 0.62, cloud));

  float d2 = max(dot(rd, vec3(0.55420, -0.10076, 0.82626)), 0.0);
  float d2_2 = d2 * d2;
  float g2 = d2_2 * d2_2 * d2_2;                          // ^6 exact
  c += uNebB * g2 * (0.05 + 0.32 * w) * 0.40;

  // a cooler counter-glow on the far side so the sky never turns monochrome
  float d3 = max(dot(rd, vec3(-0.74890, 0.24229, 0.61675)), 0.0);
  float d3_2 = d3 * d3;
  float g3 = d3_2 * d3_2;                                 // ^4 exact
  c += mix(uNebB, uNebC, 0.42) * g3 * (0.03 + 0.20 * w) * 0.22;

  // ionised mist in the engine's accent colour, high on the opposite side
  float d4 = max(dot(rd, vec3(-0.54986, 0.61985, 0.55986)), 0.0);
  float d4_2 = d4 * d4;
  float g4 = d4_2 * d4_2 * d4;                            // ^5 exact
  c += (uNebC * 0.84 + uNebB * 0.16) * g4 * (0.04 + 0.24 * w) * 0.30;

  vec3 cdir = normalize(uCorePos - uCamPos);
  float cd = max(dot(rd, cdir), 0.0);
  float cd2 = cd * cd, cd4 = cd2 * cd2, cd8 = cd4 * cd4;
  float cd24 = cd8 * cd8 * cd8;
  c += mix(uCoreB, uCoreC, 0.42) * cd24 * 0.085 * uHalo;
  c += uNebC * (cd4 * sqrt(sqrt(cd))) * 0.020 * uHalo; // ^4.25 (≈4.6 lobe)

  // whisper-fine star dust, so the void never feels flat
  float sd = hash31(floor(rd * 460.0));
  c += vec3(0.75, 0.85, 1.0) * smoothstep(0.9975, 1.0, sd) * 0.35 * (0.6 + 0.4 * sin(t * 1.7 + sd * 80.0));
  return c;
}

vec3 seaSurface(vec3 rd){
  float t = uTime;
  float tt = (uSeaY - uCamPos.y) / rd.y;
  vec3 hit = uCamPos + rd * tt;
  vec2 hp = hit.xz;

  float w1, w2;
  if(uLowCost > 0.5){
    w1 = 0.55 * vnoise2(hp * 0.78 + vec2(t * 0.065, -t * 0.042)) + 0.45 * vnoise2(hp * 1.62 + vec2(3.1, 7.2));
    w2 = vnoise2(hp * 2.45 + vec2(-t * 0.16, t * 0.085));
  } else {
    w1 = fbm2(hp * 0.78 + vec2(t * 0.065, -t * 0.042));
    w2 = vnoise2(hp * 2.45 + vec2(-t * 0.16, t * 0.085));
  }
  float nearFade = exp(-max(tt - 15.0, 0.0) * 0.020);
  vec3 N = normalize(vec3((w1 - 0.5) * 1.25 + (w2 - 0.5) * 0.42, 1.0, (w2 - 0.5) * 1.0 + (w1 - 0.5) * 0.30));
  N.xz *= 0.20 + 0.80 * nearFade;

  vec3 rr = reflect(rd, N);
  rr.y = abs(rr.y) + 0.025;

  vec3 bn = vec3(0.420758, 0.781407, -0.460830);
  float bd2 = dot(rr, bn);
  vec3 refl = mix(uNebA * 0.16, uNebA * 0.32 + uNebB * 0.065, smoothstep(0.0, 0.65, rr.y));
  refl += uNebB * exp(-bd2 * bd2 * 6.0) * (0.07 + 0.22 * w1) * 0.64;
  refl += uNebC * exp(-bd2 * bd2 * 18.0) * 0.14 * (0.3 + w1);

  vec3 sea = refl * 0.68 + uCoreA * 0.16;

  // melted reflection of the engine, stretched vertically by the ripples
  vec3 toCore = uCorePos - hit;
  float dcore = length(toCore);
  float align = max(dot(rr, toCore / max(dcore, 0.001)), 0.0);
  float al2 = align * align, al4 = al2 * al2, al8 = al4 * al4, al16 = al8 * al8;
  float al32 = al16 * al16, al64 = al32 * al32, al200 = al64 * al64 * al64 * al8;
  float glint = al64 * 1.05 + al200 * 2.25;
  vec3 coreCol = mix(uCoreB, uCoreC, 0.42);
  float farMirror = smoothstep(11.0, 23.0, tt); // keeps the mirror column under the engine, out of the foreground
  sea += coreCol * glint * farMirror * (0.82 + 0.42 * uHalo + 0.55 * uSurge) * exp(-dcore * 0.050);

  float radial = length(hp - uCorePos.xz);
  float under = exp(-radial * 0.34);
  sea += mix(uCoreA, uCoreB, 0.28) * under * 0.085 * uHalo;

  // slow concentric ripples emitted by the engine's gravity
  float ripple = sin(radial * 10.5 - t * 1.65 + w1 * 5.2) * exp(-radial * 0.27);
  ripple *= smoothstep(0.55, 1.35, radial);
  // sin(3*theta + t*0.25) via exact triple-angle identities (no atan per pixel)
  float rdxp = hp.x - uCorePos.x, rdzp = hp.y - uCorePos.z;
  float rinv = inversesqrt(rdxp * rdxp + rdzp * rdzp + 1e-8);
  float snT = rdzp * rinv, csT = rdxp * rinv;
  float sin3 = snT * (3.0 - 4.0 * snT * snT);
  float cos3 = csT * (4.0 * csT * csT - 3.0);
  ripple *= 0.55 + 0.45 * (sin3 * cos(t * 0.25) + cos3 * sin(t * 0.25));
  sea += mix(uCoreB, uCoreC, 0.42) * ripple * 0.085 * uHalo;

  // horizon haze
  vec3 horizonCol = mix(uNebA * 0.42, uNebB * 0.46, 0.26) + uCoreB * 0.018 * uHalo;
  sea = mix(sea, horizonCol, smoothstep(42.0, 125.0, tt) * 0.90);

  // A sharp little crest highlight now and then
  float crest = smoothstep(0.78, 0.96, w2) * smoothstep(0.55, 0.8, w1) * nearFade;
  sea += uNebC * crest * 0.055;
  return sea;
}

void main(){
  vec2 ndc = vUv * 2.0 - 1.0;
  vec3 rd = normalize(uCamFwd + uCamRight * (ndc.x * uAspect * uTanHalfFov) + uCamUp * (ndc.y * uTanHalfFov));
  vec3 col = skyColor(rd);

  if(rd.y < -0.0015){
    vec3 sea = seaSurface(rd);
    float k = clamp(uSeaStrength, 0.0, 1.0);
    float blend = smoothstep(0.0, 0.045, -rd.y) * k;
    // horizon haze dissolves the reflection into the sky
    vec3 horizon = mix(uNebA * 0.42, uNebB * 0.42, 0.24) + uCoreB * 0.016 * uHalo;
    sea = mix(horizon, sea, smoothstep(0.0, 0.035, -rd.y));
    col = mix(col, sea, blend);
  }
  fragColor = vec4(col, 1.0);
}`;

/* ------------------------------------------------------------------ */
/*  THE CORE — a living pearl of plasma                                 */
/* ------------------------------------------------------------------ */
export const CORE_VS = /* glsl */ `#version 300 es
precision highp float;
layout(location = 0) in vec3 aPos;
layout(location = 1) in vec3 aNormal;
uniform vec3 uCenter;
uniform float uRadius;
uniform float uTime;
uniform float uPulse;
uniform float uSurge;
uniform float uCoreEnergy;
uniform float uReveal;
uniform float uCoreCold;
uniform float uCoreFlare;
uniform float uCoreBands;
uniform float uCoreFracture;
uniform float uCoreLaminar;
uniform mat4 uView;
uniform mat4 uProj;
out vec3 vWorld;
out vec3 vNormal;
out vec3 vLocal;

void main(){
  vec3 n = normalize(aPos);
  float t = uTime;
  float state = clamp(uCoreEnergy, 0.0, 1.6);

  // slow breathing body
  float d = 0.034 * sin(n.x * 4.2 + t * 0.82) * sin(n.y * 3.8 - t * 0.68)
          + 0.022 * sin(n.z * 5.6 + n.x * 2.0 + t * 0.55);
  d += 0.026 * uPulse * sin(n.y * 7.2 - t * 2.4 + n.z * 1.8);
  d += 0.060 * uSurge * sin(n.x * 5.0 + n.y * 6.0 - t * 5.0);

  // II · Awakening: central ignition swell
  d += 0.042 * uCoreFlare * (0.62 + 0.38 * sin(t * 2.1 + n.y * 4.0));

  // III · Orbit: orbital plasma belts bulging around the tilted axis
  vec3 bandAxis = normalize(vec3(0.36, 0.86, 0.24));
  float lat = dot(n, bandAxis);
  d += 0.030 * uCoreBands * sin(lat * 15.0 + 1.6 * sin(t * 1.1 + atan(n.x, n.z) * 2.0));

  // V · Eternity: laminar, quieter surface; I · Genesis: restrained cold ripple
  d *= mix(1.0, 0.52, uCoreLaminar);
  d *= mix(1.0, 0.70, uCoreCold);

  float rad = uRadius * uReveal * (1.0 + d * (0.60 + 0.35 * state));
  vec3 pos = n * rad;

  // IV · Rift: tear the pearl into two lobes along a diagonal plane facing the camera
  vec3 planeN = normalize(vec3(0.46, 0.30, 0.84));
  float sd = dot(n, planeN);
  float tear = exp(-pow(sd * 5.2, 2.0)) * uCoreFracture;
  float tearWave = 0.72 + 0.28 * sin(t * 2.1 + n.y * 5.0);
  vec3 tang = planeN - n * dot(n, planeN);
  float tl = length(tang);
  tang = tl > 1e-4 ? tang / tl : vec3(0.0);
  pos += tang * sign(sd) * (0.150 + 0.030 * sin(t * 1.8)) * tear * tearWave;
  pos -= n * 0.125 * tear;

  // II · Awakening: hot bulge toward the key light
  vec3 bulgeDir = normalize(vec3(-0.10, 0.35, 0.93));
  pos += bulgeDir * 0.050 * uCoreFlare * exp(-pow(length(n - bulgeDir) * 2.1, 2.0));

  vec3 wp = uCenter + pos;
  vWorld = wp;
  vNormal = n;
  vLocal = n;
  gl_Position = uProj * uView * vec4(wp, 1.0);
}`;

export const CORE_FS = /* glsl */ `#version 300 es
precision highp float;
in vec3 vWorld;
in vec3 vNormal;
in vec3 vLocal;
out vec4 fragColor;

uniform vec3 uCamPos;
uniform vec3 uCoreA;
uniform vec3 uCoreB;
uniform vec3 uCoreC;
uniform float uTime;
uniform float uPulse;
uniform float uSurge;
uniform float uCoreEnergy;
uniform float uCoreCold;
uniform float uCoreFlare;
uniform float uCoreBands;
uniform float uCoreFracture;
uniform float uCoreLaminar;
uniform float uLowCost;

${NOISE}

void main(){
  vec3 p = normalize(vLocal);
  float t = uTime * 0.115;
  vec3 N = normalize(vNormal);
  vec3 V = normalize(uCamPos - vWorld);
  float ndv = clamp(dot(N, V), 0.0, 1.0);

  // Lower-frequency convection field (the old version was too high-frequency & marbled):
  // two octave-stacked warped FBMs give broad plasma cells instead of fine squiggles.
  float ang = t * 1.0 + p.y * 1.1;
  float ca = cos(ang), sa = sin(ang);
  vec3 pw = vec3(p.x * ca - p.z * sa, p.y, p.x * sa + p.z * ca);
  vec3 q = pw * 1.55;
  float w1, w2, n1, n2;
  vec3 warp;
  if(uLowCost > 0.5){
    // warps are smooth low-frequency offsets: single-octave noise is visually equivalent here.
    w1 = vnoise3(q * 1.02 + vec3(0.0, t * 1.35, 0.0));
    w2 = vnoise3(q * 1.02 + vec3(4.7, -t * 1.1, 1.9));
    warp = vec3(w1, w2, (w1 + w2) * 0.5 - 0.25);
    n1 = fbm3Low(q + warp * 1.22 + vec3(0.0, -t * 1.65, 0.0));
    n2 = fbm3Low(q * 1.82 - warp * 0.95 + vec3(t * 1.05, 0.0, 2.3));
  } else {
    w1 = fbm3Low(q * 1.02 + vec3(0.0, t * 1.35, 0.0));
    w2 = fbm3Low(q * 1.02 + vec3(4.7, -t * 1.1, 1.9));
    warp = vec3(w1, w2, (w1 + w2) * 0.5 - 0.25);
    n1 = fbm3Mid(q + warp * 1.22 + vec3(0.0, -t * 1.65, 0.0));
    n2 = fbm3Mid(q * 1.82 - warp * 0.95 + vec3(t * 1.05, 0.0, 2.3));
  }
  float heat = clamp(n1 * 0.72 + n2 * 0.36 + 0.12, 0.0, 1.0);

  // broad, slow swirls; thin bright filaments; almost no fine static
  float bandWave = (n1 * 2.8 + n2 * 1.8 + pw.y * 1.35) * 6.28318 + t * 1.05;
  float swirl = 0.5 + 0.5 * sin(bandWave);
  float bandA = smoothstep(0.54, 0.92, swirl);
  float filament = smoothstep(0.925, 0.995, swirl);
  float fineWave = (n1 * 3.4 - n2 * 2.3 + pw.x * 1.7) * 6.28318 - t * 1.45;
  float fine = smoothstep(0.935, 0.997, 0.5 + 0.5 * sin(fineWave));

  // IV · Rift fracture fissure (aligned with the vertex split) — skipped entirely outside Rift
  float planeSd = 0.0;
  float fiss = 0.0, fissCore = 0.0, fiss2 = 0.0, fissEdge = 0.0;
  if(uCoreFracture > 0.001){
    planeSd = dot(p, vec3(0.45835, 0.29893, 0.83700));
    float wob = 0.050 * sin(p.y * 9.0 + t * 2.0) + 0.032 * sin(p.x * 11.0 - t * 1.3);
    float fw = (planeSd + wob * 0.5) * 9.0;
    float fwc = (planeSd + wob * 0.5) * 21.0;
    float fw2 = (planeSd - 0.27 + wob * 0.8) * 14.0;
    float fwe = (planeSd + wob * 0.5) * 4.3;
    fiss = exp(-fw * fw) * uCoreFracture;
    fissCore = exp(-fwc * fwc) * uCoreFracture;
    fiss2 = exp(-fw2 * fw2) * uCoreFracture;
    fissEdge = exp(-fwe * fwe) * uCoreFracture;
  }

  // III · Orbit orbital bands (latitudinal belts, slowly moving)
  float beltWave = 0.5, belt = 0.0, beltCrest = 0.0, beltTrough = 0.0, beltCyan = 0.0;
  if(uCoreBands > 0.001){
    float lat = dot(p, vec3(0.37395, 0.89332, 0.24930));
    float beltArg = atan(p.x, p.z);
    beltWave = 0.5 + 0.5 * sin(lat * 15.0 + 1.5 * sin(t * 1.25 + beltArg * 2.0));
    belt = smoothstep(0.54, 0.95, beltWave) * uCoreBands;
    beltCrest = smoothstep(0.90, 0.995, beltWave) * uCoreBands;
    beltTrough = (1.0 - smoothstep(0.20, 0.58, beltWave)) * uCoreBands;
    beltCyan = smoothstep(0.955, 0.997, 0.5 + 0.5 * sin(lat * 29.0 - 1.4 * sin(t * 1.25 + beltArg * 2.0) + 0.9)) * uCoreBands;
  }

  // V · Eternity laminar flow ribbons + jet quadrant
  float lam = 0.0, jet = 0.0, lamGold = 0.0, lamCyan = 0.0;
  if(uCoreLaminar > 0.30){
    float lamWave = sin(dot(p, vec3(5.4, 1.7, 2.6)) - uTime * 0.9 + n1 * 2.4);
    lam = smoothstep(0.35, 0.95, 0.5 + 0.5 * lamWave) * uCoreLaminar;
    float jx = max(dot(p, vec3(-0.77891, 0.09986, -0.61913)), 0.0);
    float j2 = jx * jx;
    jet = j2 * jx * sqrt(sqrt(jx)) * uCoreLaminar; // x^3.25 (≈3.2) without pow()
    lamGold = smoothstep(0.80, 0.99, 0.5 + 0.5 * sin(dot(p, vec3(5.0, -2.2, 2.0)) + uTime * 0.75 + n2 * 3.0));
    lamCyan = smoothstep(0.84, 0.995, 0.5 + 0.5 * sin(dot(p, vec3(7.2, 1.6, 3.3)) - uTime * 1.05 + n1 * 2.8));
  }

  // --- saturated plasma body over deep glass ---------------------------------------
  vec3 deepGlass = uCoreA * 0.78 + vec3(0.003, 0.004, 0.012);
  float coldMix = uCoreCold * 0.86;
  vec3 plasma = mix(uCoreB, vec3(1.0, 0.31, 0.04), 0.48 * (1.0 - coldMix));
  float bodyHeat = smoothstep(0.53, 0.82, heat);
  vec3 col = mix(deepGlass, plasma, bodyHeat * (0.68 + 0.16 * clamp(uCoreEnergy, 0.0, 1.6)));
  // slow cool swirl layer for contrast against the warm plasma
  col = mix(col, mix(plasma, uCoreC, 0.52), bandA * 0.30 * (1.0 - 0.45 * uCoreLaminar));
  // V · Eternity laminar pour replaces turbulence with smooth flowing light
  col = mix(col, mix(plasma, vec3(1.0, 0.30, 0.03), 0.34) * (0.52 + 0.28 * lam), uCoreLaminar * 0.30);
  // III · Orbit orbital belts: saturated molten crests over deep cool magnetic grooves
  col *= 1.0 - 0.34 * beltTrough;
  col += belt * mix(uCoreB, vec3(1.0, 0.43, 0.06), 0.62) * (0.56 + 0.18 * heat);
  col += beltCrest * mix(uCoreB, vec3(1.0, 0.72, 0.28), 0.55) * (0.42 + 0.18 * uPulse);
  col += uCoreC * beltCyan * (0.34 + 0.12 * uPulse);
  // I · Genesis cold pearl tint
  col = mix(col, col * vec3(0.72, 0.90, 1.15), uCoreCold * 0.55);
  // IV · Rift dark canyon around the split + two contrasting torn lobes
  if(uCoreFracture > 0.001){
    vec3 lobeTint = mix(vec3(1.12, 0.80, 0.64), vec3(0.82, 1.02, 1.22), smoothstep(-0.06, 0.06, planeSd));
    col = mix(col, col * lobeTint, uCoreFracture);
    col *= 1.0 - clamp(fissEdge * 0.95, 0.0, 0.95);
  }

  // incandescent filaments: saturated light, not white noise
  vec3 hotVein = mix(uCoreB, vec3(1.0, 0.33, 0.05), 0.45 * (1.0 - coldMix));
  float filAmt = 0.76 * (1.0 - 0.22 * uCoreLaminar) * (1.0 - 0.30 * uCoreCold);
  col += hotVein * (filament * 1.25 + fine * 0.50) * filAmt * (0.95 + 0.30 * uPulse + 0.42 * uSurge);
  col += uCoreC * (filament * 0.30 + fine * 0.10) * (0.65 + 0.25 * uCoreBands);
  // V · Eternity laminar light lines + jet quadrant
  col += mix(uCoreB, vec3(1.0, 0.82, 0.48), 0.42) * lam * uCoreLaminar * (0.42 + 0.16 * uPulse);
  col += mix(uCoreB, vec3(1.0, 0.90, 0.72), 0.35) * lamGold * uCoreLaminar * (0.26 + 0.12 * uPulse);
  col += uCoreC * lamCyan * uCoreLaminar * (0.28 + 0.12 * uPulse);
  col += mix(uCoreB, vec3(1.0, 0.88, 0.62), 0.35) * jet * (0.38 + 0.14 * uPulse);
  // IV · Rift glowing fissures
  vec3 fissureCol = mix(uCoreC, vec3(1.0, 0.92, 0.86), 0.38);
  col += mix(uCoreB, fissureCol, 0.55) * fiss * 1.35 * (0.8 + 0.3 * uPulse + 0.35 * uSurge);
  col += fissureCol * fissCore * 1.95;
  col += mix(uCoreB, uCoreC, 0.5) * fiss2 * 0.55;

  // Eternity's ordered flow is calmer/darker overall so the amber body stays saturated
  col *= 1.0 - 0.18 * uCoreLaminar;

  // V · Eternity dedicated shading: a molten gold plasma dynamo — turbulent amber cells
  // threaded by ordered spiral streams pouring into a compact white-hot eye.
  if(uCoreLaminar > 0.60){
    vec3 eDeep  = vec3(0.060, 0.012, 0.012) + uCoreA * 0.55;
    vec3 eAmber = vec3(1.00, 0.35, 0.030);
    vec3 eGold  = vec3(1.00, 0.66, 0.22);
    vec3 eWhite = vec3(1.00, 0.90, 0.72);
    vec3 vAxis = normalize(vec3(0.10, 0.24, 0.96));
    vec3 vS = normalize(cross(vAxis, vec3(0.0, 1.0, 0.0)));
    vec3 vT = cross(vAxis, vS);
    float cT = clamp(dot(p, vAxis), -1.0, 1.0);
    float theta = acos(cT);
    float phi = atan(dot(p, vS), dot(p, vT));
    float eye = exp(-theta * theta * 2.1);
    float wobble = n1 * 2.2 + n2 * 1.2;
    // turbulent amber/gold cells (same plasma family as Awakening & Rift, deeper and hotter)
    float h1 = smoothstep(0.44, 0.86, heat);
    float h2 = smoothstep(0.70, 0.96, heat);
    vec3 colE = mix(eDeep, eAmber * 0.86, h1 * 0.90);
    colE = mix(colE, eGold, h2 * 0.50);
    // ordered spiral streams: three primary arms + two finer counter-winding arms
    float armA = 0.5 + 0.5 * sin(3.0 * phi + 6.8 * theta - uTime * 0.55 + wobble * 1.8);
    float armB = 0.5 + 0.5 * sin(6.0 * phi - 11.0 * theta + uTime * 0.42 + wobble * 1.5 + 1.7);
    float armC = 0.5 + 0.5 * sin(4.0 * phi - 9.0 * theta - uTime * 0.34 + wobble * 2.2 + 0.8);
    float streamA = smoothstep(0.86, 0.992, armA);
    float streamB = smoothstep(0.90, 0.996, armB);
    float streamC = smoothstep(0.92, 0.995, armC);
    colE += mix(eAmber, eGold, 0.55) * streamA * (0.34 + 0.32 * eye);
    colE += eGold * streamB * (0.20 + 0.22 * eye);
    colE += eWhite * streamA * streamB * (0.20 + 0.50 * eye);
    colE += uCoreC * streamC * (0.34 + 0.14 * eye + 0.10 * uPulse);
    // narrow thermal veins
    vec3 hotVein = mix(uCoreB, vec3(1.0, 0.36, 0.06), 0.45);
    colE += hotVein * (filament * 0.90 + fine * 0.34) * (0.80 + 0.25 * uPulse);
    colE += eGold * eye * 0.46;
    col = mix(col, colE, uCoreLaminar);
  }

  // --- radial thermal ramp: compact white-hot heart → saturated body → dark rim ------
  float radialPos = sqrt(max(0.0, 1.0 - ndv * ndv));
  float hotEdge = 0.28 + 0.14 * uCoreFlare - 0.045 * uCoreLaminar - 0.08 * uCoreCold;
  float wobHeat = (heat - 0.5) * 0.14 + 0.035 * sin(t * 2.0 + n1 * 4.5);
  float hotCenter = 1.0 - smoothstep(0.01, max(0.17, hotEdge), radialPos + wobHeat);
  // broad warm thermal gradient around the heart (saturated amber, not white)
  float thermal = exp(-radialPos * radialPos * 3.6);
  col += plasma * thermal * (0.20 + 0.10 * uCoreFlare + 0.06 * uCoreLaminar - 0.10 * uCoreLaminar);
  float coreMaskW = mix(0.34 + 0.24 * uCoreFlare - 0.10 * uCoreCold, 0.30, uCoreLaminar);
  float hcSqrt = sqrt(hotCenter);
  float coreMask = hotCenter * hcSqrt * sqrt(sqrt(hotCenter)) * coreMaskW; // hotCenter^1.375 (≈1.35)
  vec3 coreCol = mix(mix(uCoreB, vec3(1.0, 0.94, 0.82), 0.52), vec3(1.0, 0.81, 0.46), 0.55 * uCoreLaminar);
  col += coreCol * coreMask * (1.05 + 0.26 * uPulse + 0.32 * uSurge);
  float heartW = mix(0.22 + 0.26 * uCoreFlare - 0.08 * uCoreCold, 0.50, uCoreLaminar);
  float heart = hotCenter * hotCenter * hcSqrt * sqrt(hcSqrt) * heartW; // hotCenter^2.75 (≈2.6)
  col += vec3(1.0, 0.96, 0.90) * heart * (1.0 + 0.20 * uPulse);
  col += uCoreB * (hotCenter * hcSqrt) * uCoreFlare * 0.20;

  // limb darkening + thin-film iridescent rim (sqrt/mul chains instead of pow)
  float nQ = sqrt(ndv);
  float ndv78 = nQ * sqrt(nQ);                       // ndv^0.75
  float ndv89 = ndv78 * sqrt(sqrt(nQ));              // ndv^0.875
  col *= mix(0.44 + 0.60 * ndv78, 0.30 + 0.74 * ndv89, uCoreLaminar);
  float rimT = max(1.0 - ndv, 0.0);
  float rim2 = rimT * rimT;
  float rimQ = sqrt(sqrt(rimT));                     // rim^0.25
  float fres = rim2 * rimT * rimQ;                   // (1-ndv)^3.25 (≈3.2)
  vec3 film = 0.5 + 0.5 * cos(6.28318 * (fres * 1.55 + vec3(0.0, 0.33, 0.67) + t * 0.85));
  col += mix(uCoreC, film, 0.38) * fres * (0.72 + 0.40 * uPulse + 0.30 * uSurge) * (1.15 - 0.25 * uCoreCold);
  float fresQ = sqrt(sqrt(fres));
  float fres09 = sqrt(fres) * fresQ * sqrt(fresQ);   // fres^0.875 (≈0.9)
  col += mix(uCoreB, uCoreC, 0.70) * fres09 * 0.22;
  col += mix(uCoreC, vec3(0.70, 0.88, 1.0), 0.5) * fres * uCoreCold * 0.34;

  col *= 1.0 + (0.030 + 0.03 * uCoreCold) * sin(uTime * (0.78 + 0.26 * uCoreCold)) + 0.065 * uPulse * (0.92 - 0.36 * uCoreCold);
  fragColor = vec4(col * 0.98, 1.0);
}`;

/* ------------------------------------------------------------------ */
/*  ARMILLARY RINGS — engraved dark metal                               */
/* ------------------------------------------------------------------ */
export const RING_VS = /* glsl */ `#version 300 es
precision highp float;
layout(location = 0) in vec3 aPos;
layout(location = 1) in vec3 aNormal;
layout(location = 2) in vec2 aUv;
uniform mat4 uModel;
uniform mat4 uView;
uniform mat4 uProj;
out vec3 vWorld;
out vec3 vNormal;
out vec2 vUv;
void main(){
  vec4 w = uModel * vec4(aPos, 1.0);
  vWorld = w.xyz;
  vNormal = normalize(mat3(uModel) * aNormal);
  vUv = aUv;
  gl_Position = uProj * uView * w;
}`;

export const RING_FS = /* glsl */ `#version 300 es
#define RING_STYLE 0
precision highp float;
in vec3 vWorld;
in vec3 vNormal;
in vec2 vUv;
out vec4 fragColor;

uniform vec3 uCamPos;
uniform vec3 uBaseCol;
uniform vec3 uHiCol;
uniform vec3 uEmissive;
uniform vec3 uAccent;
uniform float uTime;
uniform float uPulse;
uniform float uSurge;
uniform float uArcCount;
uniform float uArcFraction;
uniform float uArcOffset;
uniform float uGlyphStrength;
uniform float uCoreDim;

${NOISE}

void main(){
  float arcCoord = fract(vUv.x * uArcCount + uArcOffset);
  float edge = 0.0;
  if(uArcCount > 0.5){
    if(arcCoord > uArcFraction) discard;
    edge = 1.0 - smoothstep(0.0, 0.020, min(arcCoord, uArcFraction - arcCoord));
  }

  vec3 N = normalize(vNormal);
  if(!gl_FrontFacing) N = -N;
  vec3 V = normalize(uCamPos - vWorld);
  vec3 R = reflect(-V, N);
  float ndv = max(dot(N, V), 0.0);
  float om = max(1.0 - ndv, 0.0);
  float om2 = om * om;
  float fres = om2 * om2 * sqrt(sqrt(om)); // ~(1-ndv)^4.25 (visually equal to ^4.2, no pow)

  vec3 L = normalize(vec3(-0.34, 0.82, 0.46));
  vec3 L2 = normalize(vec3(0.68, 0.16, 0.72));

  float key = max(dot(R, L), 0.0);
  float fill = max(dot(R, L2), 0.0);
  float sky = smoothstep(-0.45, 0.92, R.y);

  // blackened metal: almost no diffuse, crisp specular windows, cool fill
  vec3 col = uBaseCol * (0.42 + 0.85 * max(dot(N, L), 0.0));
  float k2 = key * key, k4 = k2 * k2, k8 = k4 * k4, k16 = k8 * k8, k32 = k16 * k16, k64 = k32 * k32;
  float key84 = k64 * k16 * k4;
  float key11 = k8 * k2 * key;
  float f2 = fill * fill, f4 = f2 * f2, f8 = f4 * f4, f16 = f8 * f8;
  float fill30 = f16 * f8 * f4 * f2;
  col += uHiCol * (key84 * 1.65 + key11 * 0.075);
  col += uAccent * fill30 * 0.34;
  col += uEmissive * sky * 0.024;
  col += mix(uHiCol, uEmissive, 0.55) * fres * 0.065;

  // inlaid light-work, generated entirely from uv math
  float v = vUv.y;
  float u = vUv.x;
  float bd = abs(v - 0.5);
  float glyph = 0.0;

#if RING_STYLE == 0
    // dot-matrix runes carved along the outer equator of the hero ring
    float cells = 30.0;
    float uu = u * cells + uArcOffset * 3.0;
    float cell = floor(uu);
    float cu = fract(uu);
    float gy = (v - 0.5) * 28.0 + 2.5; // five dot rows across the tube
    float cy = floor(gy);
    float cyf = fract(gy);
    float gx = cu * 3.0;
    float cx = floor(gx);
    float cxf = fract(gx);
    float insideCell = step(0.14, cu) * step(cu, 0.86);
    float insideRow = step(-0.5, cy) * step(cy, 4.5);
    float dotShape = step(0.20, cxf) * step(cxf, 0.80) * step(0.22, cyf) * step(cyf, 0.78);
    float h = hash21(vec2(cell + 11.0, cy * 3.0 + cx + 7.0));
    float lit = step(0.46, h) * mix(step(0.42, hash21(vec2(cell - 5.0, 3.0))), 1.0, step(0.5, abs(cy - 2.0)));
    glyph = insideCell * insideRow * dotShape * lit;
    glyph = max(glyph, 1.0 - smoothstep(0.0035, 0.010, abs(bd - 0.086)));
#elif RING_STYLE == 1
    // instrument ticks, like a chronometer
    float cells = 88.0;
    float uu = u * cells + uArcOffset;
    float f = fract(uu);
    float big = step(0.72, hash11(floor(uu) + 3.0));
    glyph = step(f, mix(0.26, 0.52, big)) * step(bd, mix(0.020, 0.038, big));
    glyph = max(glyph, 1.0 - smoothstep(0.003, 0.010, abs(bd - 0.066)));
#elif RING_STYLE == 2
    // twin rails with pulsing data cells
    float rails = 1.0 - smoothstep(0.003, 0.011, abs(bd - 0.070));
    float uu = u * 38.0 + uArcOffset * 3.0;
    float f = fract(uu);
    float h = hash11(floor(uu) + 19.0);
    float bits = step(0.55, h) * step(0.14, f) * step(f, 0.22 + 0.62 * h) * step(bd, 0.036);
    glyph = max(rails * 0.94, bits);
#else
    // dense bar-code ribbon
    float cells = 116.0;
    float uu = u * cells + uArcOffset * 5.0;
    float f = fract(uu);
    float h = hash11(floor(uu) + 4.0);
    glyph = step(0.32, h) * step(f, 0.50) * step(bd, 0.048);
    glyph = max(glyph, 1.0 - smoothstep(0.003, 0.010, abs(bd - 0.078)));
#endif

  float wave = 0.72 + 0.28 * sin(u * 6.28318 * 5.0 - uTime * 1.65 + float(RING_STYLE) * 2.1);
  float dim = mix(1.0, 0.32, clamp(uCoreDim, 0.0, 1.0));
  col += uEmissive * glyph * (0.82 + 0.72 * uPulse + 0.55 * uSurge) * wave * uGlyphStrength * dim;
  col += uEmissive * edge * 0.95 * (1.0 + 0.5 * uPulse);

  fragColor = vec4(col * 0.98, 1.0);
}`;

/* ------------------------------------------------------------------ */
/*  FLOATING OBSIDIAN SHARDS (instanced)                               */
/* ------------------------------------------------------------------ */
export const SHARD_VS = /* glsl */ `#version 300 es
precision highp float;
layout(location = 0) in vec3 aPos;
layout(location = 1) in vec3 aNormal;
// Per-instance baked world-space basis columns (computed once per shard on the CPU each frame).
layout(location = 3) in vec4 aColX;   // xyz = position basis column X, w = hue
layout(location = 4) in vec4 aColY;   // xyz = position basis column Y
layout(location = 5) in vec4 aColZ;   // xyz = position basis column Z
layout(location = 6) in vec4 aNColX;  // xyz = normal basis column X, w = basePos.x
layout(location = 7) in vec4 aNColY;  // xyz = normal basis column Y, w = basePos.y
layout(location = 8) in vec4 aNColZ;  // xyz = normal basis column Z, w = basePos.z

uniform mat4 uView;
uniform mat4 uProj;

out vec3 vWorld;
out vec3 vNormal;
out vec3 vLocal;
out float vHue;

void main(){
  vec3 basePos = vec3(aNColX.w, aNColY.w, aNColZ.w);
  vec3 wp = basePos + aColX.xyz * aPos.x + aColY.xyz * aPos.y + aColZ.xyz * aPos.z;
  vec3 wn = normalize(aNColX.xyz * aNormal.x + aNColY.xyz * aNormal.y + aNColZ.xyz * aNormal.z);
  vWorld = wp;
  vNormal = wn;
  vLocal = aPos;
  vHue = aColX.w;
  gl_Position = uProj * uView * vec4(wp, 1.0);
}`;

export const SHARD_FS = /* glsl */ `#version 300 es
precision highp float;
in vec3 vWorld;
in vec3 vNormal;
in vec3 vLocal;
in float vHue;
out vec4 fragColor;

uniform vec3 uCamPos;
uniform vec3 uBaseCol;
uniform vec3 uHiCol;
uniform vec3 uEmissive;
uniform vec3 uAccent;
uniform float uPulse;
uniform float uSurge;


void main(){
  vec3 N = normalize(vNormal);
  if(!gl_FrontFacing) N = -N;
  vec3 V = normalize(uCamPos - vWorld);
  if(dot(N, V) < 0.0) N = -N;
  float ndv = max(dot(N, V), 0.0);
  float om = max(1.0 - ndv, 0.0);
  float om2 = om * om;
  float fres = om2 * om2;                    // (1-ndv)^4 (≈3.9, broad glass edge)
  float rim = om2 * om2 * om2 * om;          // (1-ndv)^7 exact: crisp white-hot bevel line
  vec3 R = reflect(-V, N);
  vec3 L = normalize(vec3(-0.36, 0.82, 0.45));

  vec3 env = mix(uHiCol * 0.008, uHiCol * 0.034, smoothstep(-0.6, 0.9, R.y));
  float ks = max(dot(R, L), 0.0);
  float ks2 = ks * ks, ks4 = ks2 * ks2, ks8 = ks4 * ks4, ks16 = ks8 * ks8, ks32 = ks16 * ks16, ks64 = ks32 * ks32;
  env += uHiCol * (ks64 * ks32) * 1.45;      // ^96 exact
  float fa = max(dot(R, vec3(0.81111, 0.12978, -0.56237)), 0.0);
  float fa2 = fa * fa, fa4 = fa2 * fa2, fa8 = fa4 * fa4, fa16 = fa8 * fa8, fa32 = fa16 * fa16;
  env += uAccent * (fa32 * fa16 * fa4) * 0.62; // ^52 exact

  // near-black obsidian interior with strong facet-to-facet contrast
  vec3 base = mix(uBaseCol * 0.14, uBaseCol * 0.62, 0.5 + 0.5 * N.y);
  float facet = smoothstep(-0.15, 0.85, dot(N, L));
  vec3 col = base * (0.10 + 0.34 * facet) + env * 0.24;
  col += mix(uAccent, uHiCol, vHue) * fres * (0.62 + 0.72 * uPulse + 0.62 * uSurge);
  col += mix(uHiCol, vec3(1.0), 0.35) * rim * (0.56 + 0.40 * uPulse + 0.42 * uSurge);

  // a molten seam along the crystal waist
  float waist = 1.0 - smoothstep(0.012, 0.10, abs(vLocal.y + 0.02));
  float radialMask = 1.0 - smoothstep(0.16, 0.30, length(vLocal.xz));
  float seam = waist * radialMask;
  col += mix(uEmissive, vec3(1.0, 0.90, 0.74), 0.30) * seam * (0.62 + 1.3 * uPulse + 0.8 * uSurge);

  fragColor = vec4(col * 0.96, 1.0);
}`;

/* ------------------------------------------------------------------ */
/*  INSTRUMENT TICK RING (instanced)                                   */
/* ------------------------------------------------------------------ */
export const TICK_VS = /* glsl */ `#version 300 es
precision highp float;
layout(location = 0) in vec3 aPos;
// Per-instance baked world-space basis columns + offset + brightness.
layout(location = 3) in vec4 aColX;
layout(location = 4) in vec4 aColY;
layout(location = 5) in vec4 aColZ;
layout(location = 6) in vec4 aOffset; // xyz = world offset, w = vBright
uniform mat4 uView;
uniform mat4 uProj;
out float vBright;
void main(){
  vec3 wp = aOffset.xyz + aColX.xyz * aPos.x + aColY.xyz * aPos.y + aColZ.xyz * aPos.z;
  vBright = aOffset.w;
  gl_Position = uProj * uView * vec4(wp, 1.0);
}`;

export const TICK_FS = /* glsl */ `#version 300 es
precision highp float;
in float vBright;
out vec4 fragColor;
uniform vec3 uHiCol;
uniform vec3 uEmissive;
uniform float uPulse;
uniform float uTime;
uniform float uOpacity;
void main(){
  float shimmer = 0.88 + 0.12 * sin(uTime * 1.3 + vBright * 20.0);
  float b = min(vBright, 1.15);
  vec3 col = mix(uEmissive, uHiCol, 0.22) * b * (0.72 + 0.52 * uPulse) * shimmer * uOpacity;
  fragColor = vec4(col, 1.0);
}`;

/* ------------------------------------------------------------------ */
/*  HALO / LENS ATMOSPHERE (billboard, additive)                       */
/* ------------------------------------------------------------------ */
export const HALO_VS = /* glsl */ `#version 300 es
precision highp float;
layout(location = 0) in vec3 aPos;
uniform vec3 uCenter;
uniform vec3 uCamRight;
uniform vec3 uCamUp;
uniform float uSize;
uniform mat4 uView;
uniform mat4 uProj;
out vec2 vP;
void main(){
  vP = aPos.xy;
  vec3 wp = uCenter + uCamRight * aPos.x * uSize + uCamUp * aPos.y * uSize;
  gl_Position = uProj * uView * vec4(wp, 1.0);
}`;

export const HALO_FS = /* glsl */ `#version 300 es
precision highp float;
in vec2 vP;
out vec4 fragColor;
uniform float uTime;
uniform float uPulse;
uniform float uSurge;
uniform float uIntensity;
uniform float uReveal;
uniform vec3 uCoreB;
uniform vec3 uCoreC;
uniform vec3 uEmissive;

void main(){
  float d = length(vP);
  float a = atan(vP.y, vP.x);
  float t = uTime;

  // pow(sin,30) as a multiplicative chain (exact, far cheaper than pow on software rasterizers)
  float rs = sin(a * 7.0 + sin(a * 3.0 - t * 0.22) * 1.65 + t * 0.08);
  float rs2 = rs * rs, rs4 = rs2 * rs2, rs8 = rs4 * rs4, rs16 = rs8 * rs8;
  float rays = rs16 * rs8 * rs4 * rs2;
  float rayMask = exp(-d * 2.7) * smoothstep(0.12, 0.38, d);

  float rr1 = (d - 0.335) * 72.0;
  float rr2 = (d - 0.485) * 100.0;
  float rr3 = (d - 0.61) * 98.0;
  float ring1 = exp(-rr1 * rr1);
  float ring2 = exp(-rr2 * rr2) * 0.50;
  float dashArc = smoothstep(0.60, 0.96, sin(a * 36.0 + t * 0.25) * 0.5 + 0.5);
  float dashGate = smoothstep(0.0, 0.3, sin(a * 3.0 - t * 0.15));
  float dashes = dashArc * dashGate * exp(-rr3 * rr3);

  float glow = exp(-d * 6.8) * 0.075 + exp(-d * 18.0) * 0.20;
  float streak = exp(-abs(vP.y) * 104.0) * exp(-abs(vP.x) * 2.9);
  float streak2 = exp(-abs(vP.y) * 236.0) * exp(-abs(vP.x) * 1.65);

  vec3 col = mix(uCoreC, uCoreB, 0.46) * (glow + ring1 * 0.055 + ring2 * 0.025);
  col += uEmissive * (rays * rayMask * (0.13 + 0.11 * uSurge) + dashes * 0.045);
  col += vec3(0.56, 0.80, 1.0) * (streak * 0.28 + streak2 * 0.19);
  col += vec3(1.0, 0.86, 0.68) * exp(-d * 21.0) * 0.26;

  // surge ring expanding across the halo
  float sr = (0.24 + (1.0 - uSurge) * 0.52);
  float srd = (d - sr) * 38.0;
  col += mix(uCoreC, uEmissive, 0.55) * exp(-srd * srd) * uSurge * 0.72;

  fragColor = vec4(col * uIntensity * uReveal * (0.88 + 0.22 * uPulse) * 0.94, 1.0);
}`;

export const SHOCK_FS = /* glsl */ `#version 300 es
precision highp float;
in vec2 vP;
out vec4 fragColor;
uniform float uProgress;
uniform vec3 uCoreC;
uniform vec3 uEmissive;
void main(){
  float d = length(vP) * 2.0;
  float p = uProgress;
  float r = p * 1.95;
  float ring = exp(-pow((d - r) * 34.0, 2.0));
  float ring2 = exp(-pow((d - r * 0.74) * 21.0, 2.0)) * 0.34;
  float fade = (1.0 - p) * (1.0 - p);
  float modu = 0.72 + 0.28 * sin(atan(vP.y, vP.x) * 12.0 + p * 9.0);
  vec3 c = mix(uCoreC, uEmissive, 0.5) * (ring + ring2) * modu * fade * 0.98;
  fragColor = vec4(c, 0.0);
}`;

/* ------------------------------------------------------------------ */
/*  ACCRETION DISK + DUST MOTES (procedural points)                    */
/* ------------------------------------------------------------------ */
export const POINTS_VS = /* glsl */ `#version 300 es
precision highp float;
layout(location = 0) in vec4 aSeed;
layout(location = 1) in vec2 aRand;
layout(location = 2) in vec4 aPre;   // disk: r, omega, size, hot   | dust: r, omega, size, colourMix
layout(location = 3) in vec4 aMeta;  // base brightness
uniform vec3 uCenter;
uniform mat4 uView;
uniform mat4 uProj;
uniform mat3 uDiskRot;
uniform float uTime;
uniform float uFlow;
uniform float uDiskThick;
uniform float uDisperse;
uniform float uSurge;
uniform float uMode;
uniform float uPointScale;
uniform float uSeaY;
uniform vec3 uPalA;
uniform vec3 uPalB;
uniform vec3 uHot;
out vec3 vColor;
out float vBright;
out float vSoft;
void main(){
  vec3 c;
  float size;
  float bright;
  vec3 col;
  float r = aPre.x;

  if(uMode < 0.5){
    float ang = aSeed.y * 6.28318 + uTime * aPre.y * uFlow;
    float wob = sin(ang * 3.0 + r * 3.6 + aRand.x * 6.283 + uTime * 0.35);
    float rr = r + wob * 0.10 + uDisperse * (aRand.y - 0.5) * 0.55;
    float th = (aSeed.z - 0.5) * (0.22 + 0.10 * r) * uDiskThick;
    float y = th + sin(ang * 2.0 + aRand.y * 6.283 + uTime * 0.7) * 0.055 + uDisperse * sin(uTime * 1.6 + aSeed.y * 30.0) * 0.22;
    c = uDiskRot * vec3(cos(ang) * rr, y, sin(ang) * rr);
    if(aRand.x > 0.52) c = -c * 0.94 + vec3(0.0, 0.03, 0.0); // counter-rotating half: an accretion braid
    else c.x += sin(uTime * 0.21 + ang) * 0.08;
    size = aPre.z;
    float hue = smoothstep(0.15, 0.85, aSeed.w + 0.26 * sin(ang * 2.0 + r * 1.7));
    col = mix(uPalA, uPalB, hue) + uHot * aPre.w * 0.85;
    bright = aMeta.x * (1.0 + 0.40 * uSurge);
    vSoft = 0.0;
  } else {
    float ang = aSeed.y * 6.28318 + uTime * aPre.y * uFlow;
    float y = (aSeed.z - 0.5) * 4.2 + sin(uTime * 0.34 + aSeed.x * 20.0 + aRand.y * 6.28) * 0.35;
    c = vec3(cos(ang) * r, y, sin(ang) * r * 0.82);
    size = aPre.z;
    col = mix(uPalB, uHot, aPre.w);
    bright = aMeta.x * (1.0 + 0.35 * uSurge + 0.35 * uDisperse);
    vSoft = 1.0;
  }

  vec3 wp = uCenter + c;
  if(uMode > 0.5) wp.y = max(wp.y, uSeaY + 0.22);
  vec4 vp = uView * vec4(wp, 1.0);
  gl_Position = uProj * vp;
  float persp = clamp(9.0 / max(-vp.z, 1.5), 0.58, 1.75);
  gl_PointSize = clamp(size * uPointScale * persp, 1.0, 42.0);

  vColor = col;
  vBright = bright * (0.84 + 0.16 * sin(uTime * (1.4 + aRand.x * 2.2) + aSeed.y * 42.0));
}`;

export const POINTS_FS = /* glsl */ `#version 300 es
precision highp float;
in vec3 vColor;
in float vBright;
in float vSoft;
out vec4 fragColor;
uniform float uAlpha;
void main(){
  vec2 p = gl_PointCoord * 2.0 - 1.0;
  float d2 = dot(p, p);
  if(d2 > 1.0) discard;
  float a;
  if(vSoft > 0.5){
    a = exp(-d2 * 3.2) * (1.0 - d2) * 0.78;
  } else {
    a = exp(-d2 * 7.5) + exp(-d2 * 2.2) * 0.42 * (1.0 - d2);
  }
  fragColor = vec4(vColor * vBright * a * uAlpha, 0.0);
}`;

/* ------------------------------------------------------------------ */
/*  DISTANT STARS                                                      */
/* ------------------------------------------------------------------ */
export const STARS_VS = /* glsl */ `#version 300 es
precision highp float;
layout(location = 0) in vec3 aPos;
layout(location = 1) in vec4 aColPhase; // rgb colour + twinkle phase
layout(location = 2) in vec3 aPre;      // twinkle speed, base brightness, sprite size
uniform mat4 uView;
uniform mat4 uProj;
uniform float uTime;
uniform float uPointScale;
uniform float uBright;
out vec3 vColor;
out float vBright;
void main(){
  vec4 vp = uView * vec4(aPos, 1.0);
  gl_Position = uProj * vp;
  float tw = 0.68 + 0.32 * sin(uTime * aPre.x + aColPhase.w);
  gl_PointSize = clamp(aPre.z * uPointScale, 1.0, 5.5);
  vColor = aColPhase.rgb;
  vBright = tw * aPre.y * uBright;
}`;

export const STARS_FS = /* glsl */ `#version 300 es
precision highp float;
in vec3 vColor;
in float vBright;
out vec4 fragColor;
void main(){
  vec2 p = gl_PointCoord * 2.0 - 1.0;
  float d2 = dot(p, p);
  if(d2 > 1.0) discard;
  float a = exp(-d2 * 8.0);
  fragColor = vec4(vColor * vBright * a * 1.5, 0.0);
}`;

/* ------------------------------------------------------------------ */
/*  ORBITAL LIGHT STREAKS (instanced curved ribbons)                   */
/* ------------------------------------------------------------------ */
export const STREAK_VS = /* glsl */ `#version 300 es
precision highp float;
layout(location = 0) in vec3 aPos;
layout(location = 1) in vec4 aCol;   // rgb colour, a brightness
layout(location = 2) in vec2 aAlong; // x along, y side
uniform mat4 uView;
uniform mat4 uProj;
out vec3 vColor;
out float vBright;
out float vAlong;
out float vSide;
void main(){
  vColor = aCol.rgb;
  vBright = aCol.w;
  vAlong = aAlong.x;
  vSide = aAlong.y;
  gl_Position = uProj * uView * vec4(aPos, 1.0);
}`;

export const STREAK_FS = /* glsl */ `#version 300 es
precision highp float;
in vec3 vColor;
in float vBright;
in float vAlong;
in float vSide;
out vec4 fragColor;
uniform float uAlpha;
void main(){
  float ta = max(1.0 - abs(vAlong), 0.0);
  float a = ta * ta * sqrt(sqrt(ta)) * (1.0 - vSide * vSide); // ta^2.5, smooth streak falloff without pow()
  fragColor = vec4(vColor * vBright * a * uAlpha, 0.0);
}`;

/* ------------------------------------------------------------------ */
/*  POST PROCESSING                                                    */
/* ------------------------------------------------------------------ */
export const BRIGHT_FS = /* glsl */ `#version 300 es
precision highp float;
in vec2 vUv;
out vec4 fragColor;
uniform sampler2D uTex;
uniform sampler2D uBg;
uniform vec2 uTexel;
uniform float uThreshold;
uniform float uKnee;
void main(){
  vec4 s = texture(uTex, vUv + uTexel * vec2(-1.0, -1.0));
  s += texture(uTex, vUv + uTexel * vec2(1.0, -1.0));
  s += texture(uTex, vUv + uTexel * vec2(-1.0, 1.0));
  s += texture(uTex, vUv + uTexel * vec2(1.0, 1.0));
  s *= 0.25;
  vec3 c = s.rgb + texture(uBg, vUv).rgb * (1.0 - s.a);
  float br = max(max(c.r, c.g), c.b);
  float soft = clamp((br - uThreshold + uKnee) / (2.0 * uKnee + 1e-4), 0.0, 1.0);
  float contrib = max(soft * soft * uKnee, br - uThreshold) / max(br, 1e-4);
  fragColor = vec4(c * max(contrib, 0.0), 1.0);
}`;

/* Additive full-screen upscale of the half-resolution halo atmosphere into the HDR scene. */
/* Final low-resolution composite -> canvas upscale (RGB, no extra processing). */
/* Single-pass multi-scale bloom + anamorphic streak combined into one HDR result: replaces the former
   10-pass blush chain and the separate streak texture, so composite needs a single bloom fetch. */
export const BLOOM_MEGA_FS = /* glsl */ `#version 300 es
precision highp float;
in vec2 vUv;
out vec4 fragColor;
uniform sampler2D uTex;
uniform vec2 uTexel;
uniform float uBloomStr;
uniform float uStreakStr;
uniform float uSurge;
uniform vec3 uHighTint;
vec3 axis4(vec2 uv, vec2 d){
  return texture(uTex, uv + vec2(d.x, 0.0)).rgb + texture(uTex, uv - vec2(d.x, 0.0)).rgb
       + texture(uTex, uv + vec2(0.0, d.y)).rgb + texture(uTex, uv - vec2(0.0, d.y)).rgb;
}
vec3 diag4(vec2 uv, vec2 d){
  return texture(uTex, uv + d).rgb + texture(uTex, uv - d).rgb
       + texture(uTex, uv + vec2(d.x, -d.y)).rgb + texture(uTex, uv + vec2(-d.x, d.y)).rgb;
}
void main(){
  vec3 c0 = texture(uTex, vUv).rgb;
  vec3 bloom = c0 * 0.202271;       // shared centres (0.50/0.34/0.27 tier weights folded in)
  // quarter-res texels: radii 1/2/4 texels match the previous half-res 2/4/8-texel UV footprint
  vec2 d0 = uTexel * 1.0;
  bloom += axis4(vUv, d0) * 0.0619207 + diag4(vUv, d0) * 0.0375568;
  vec2 d1 = uTexel * 2.0;
  bloom += axis4(vUv, d1) * 0.0418957 + diag4(vUv, d1) * 0.0266201;
  vec2 d2 = uTexel * 4.0;
  bloom += axis4(vUv, d2) * 0.0332271 + diag4(vUv, d2) * 0.0213374;

  // Anamorphic flare: the 13-tap exp(-|i|*0.42) kernel is geometric (ratio r=0.657), so adjacent taps
  // fold into one bilinear fetch at fractional offset r/(1+r)=0.3965 -> 7 fetches, same falloff.
  vec3 s = c0;
  s += (texture(uTex, vUv + vec2( 0.018154, 0.0)).rgb + texture(uTex, vUv + vec2(-0.018154, 0.0)).rgb) * 1.088758;
  s += (texture(uTex, vUv + vec2( 0.044161, 0.0)).rgb + texture(uTex, vUv + vec2(-0.044161, 0.0)).rgb) * 0.470065;
  s += (texture(uTex, vUv + vec2( 0.070168, 0.0)).rgb + texture(uTex, vUv + vec2(-0.070168, 0.0)).rgb) * 0.202914;

  vec3 combo = bloom * (uBloomStr + uHighTint * uSurge * 0.35)
             + s * (0.085 * uStreakStr) * vec3(0.52, 0.78, 1.18);
  fragColor = vec4(combo, 1.0);
}`;

export const COMPOSITE_FS = /* glsl */ `#version 300 es
precision highp float;
in vec2 vUv;
out vec4 fragColor;

uniform sampler2D uScene;
uniform sampler2D uBloom;
uniform sampler2D uBg;
uniform sampler2D uOverlay;
uniform sampler2D uOverlayIntro;
uniform sampler2D uIntroLut;
uniform vec2 uResolution;
uniform float uTime;
uniform float uExposure;
uniform float uCA;
uniform float uWarp;
uniform float uSurge;
uniform float uGrain;
uniform float uVignette;
uniform float uFlash;
uniform float uIntroShade;
uniform vec3 uShadowTint;
uniform vec3 uHighTint;

${NOISE}

vec3 aces(vec3 x){
  return clamp((x * (2.51 * x + 0.03)) / (x * (2.43 * x + 0.59) + 0.14), 0.0, 1.0);
}

void main(){
  vec2 uv = vUv;
  vec2 c = uv - 0.5;
  float r2 = dot(c, c);

  // lens curvature + gravity-wave ripple (only evaluated while a surge is active)
  float wave = 0.0;
  if(uSurge > 0.001) wave = uSurge * sin(sqrt(r2) * 38.0 - uTime * 9.0) * exp(-r2 * 7.0);
  vec2 uvW = 0.5 + c * (1.0 + 0.016 * r2 + uWarp * r2 + wave * 0.007);

  // radial chromatic aberration
  float ca = uCA + uSurge * 0.0035 + r2 * 0.0016;
  // two-tap chromatic aberration + sky composite: scene holds objects/additive light with coverage alpha,
  // sky/halo live in uBg and show through wherever coverage < 1.
  vec2 dir = c * ca;
  vec4 cR = texture(uScene, uvW + dir);
  vec4 cC = texture(uScene, uvW);
  vec3 bgc = texture(uBg, uvW).rgb;
  vec3 col = vec3(cR.r, cC.g, cC.b) + bgc * (1.0 - cC.a);

  // combined three-tier bloom + anamorphic flare (single baked texture fetch)
  col += texture(uBloom, uvW).rgb;

  // highlight shoulder / exposure, then filmic curve
  col = max(col, 0.0) * uExposure;
  vec3 mapped = aces(col * 0.82);

  // split-tone grade + gentle contrast curve
  float l = dot(mapped, vec3(0.2126, 0.7152, 0.0722));
  mapped += uShadowTint * (1.0 - smoothstep(0.0, 0.50, l)) * 0.060;
  mapped += uHighTint * smoothstep(0.45, 1.0, l) * 0.045;
  mapped = mix(mapped, mapped * mapped * (3.0 - 2.0 * mapped), 0.20);

  // overlay LUT: R = edge light factor, G = ink coverage, B = vignette.
  // While the intro card is fully opaque its shade is pre-merged with the edge LUT (one fetch total).
  bool introFull = uIntroShade > 0.999;
  vec3 ov = introFull ? texture(uOverlayIntro, vUv).rgb : texture(uOverlay, vUv).rgb;
  // vignette, grain, surge flash
  mapped *= mix(1.0, ov.b, uVignette);
  float grain = hash21(uv * uResolution + fract(uTime) * vec2(13.7, 7.3)) - 0.5;
  mapped += grain * uGrain * (0.35 + 0.65 * (1.0 - l));
  mapped += uHighTint * uFlash * 0.55;
  vec3 ink = vec3(0.007843, 0.015686, 0.035294); // #020409

  // Edge shade (formerly .edge-shade DOM layer): LUT fetch, one bilinear RGBA8 sample
  mapped = mapped * ov.r + ink * ov.g;

  // Intro title-card shade (formerly .intro-shade DOM layer): only sampled separately while fading out
  if (!introFull && uIntroShade > 0.001) {
    vec2 io = texture(uIntroLut, vUv).rg;
    vec3 sh = mapped * io.r + ink * io.g;
    mapped = mix(mapped, sh, uIntroShade);
  }

  fragColor = vec4(clamp(mapped, 0.0, 1.0), 1.0);
}`;
