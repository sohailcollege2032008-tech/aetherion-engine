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

  vec3 bn = normalize(vec3(0.42, 0.78, -0.46));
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
  c += uNebC * pow(band, 1.6) * pow(dust, 2.6) * 0.30;
  c *= 1.0 - 0.44 * band * (1.0 - smoothstep(0.42, 0.62, cloud));

  float g2 = pow(max(dot(rd, normalize(vec3(0.55, -0.10, 0.82))), 0.0), 6.0);
  c += uNebB * g2 * (0.05 + 0.32 * w) * 0.40;

  // a cooler counter-glow on the far side so the sky never turns monochrome
  float g3 = pow(max(dot(rd, normalize(vec3(-0.68, 0.22, 0.56))), 0.0), 4.0);
  c += mix(uNebB, uNebC, 0.42) * g3 * (0.03 + 0.20 * w) * 0.22;

  // ionised mist in the engine's accent colour, high on the opposite side
  float g4 = pow(max(dot(rd, normalize(vec3(-0.55, 0.62, 0.56))), 0.0), 5.0);
  c += (uNebC * 0.84 + uNebB * 0.16) * g4 * (0.04 + 0.24 * w) * 0.30;

  vec3 cdir = normalize(uCorePos - uCamPos);
  float cd = max(dot(rd, cdir), 0.0);
  c += mix(uCoreB, uCoreC, 0.42) * pow(cd, 24.0) * 0.085 * uHalo;
  c += uNebC * pow(cd, 4.6) * 0.020 * uHalo;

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

  vec3 bn = normalize(vec3(0.42, 0.78, -0.46));
  float bd2 = dot(rr, bn);
  vec3 refl = mix(uNebA * 0.16, uNebA * 0.32 + uNebB * 0.065, smoothstep(0.0, 0.65, rr.y));
  refl += uNebB * exp(-bd2 * bd2 * 6.0) * (0.07 + 0.22 * w1) * 0.64;
  refl += uNebC * exp(-bd2 * bd2 * 18.0) * 0.14 * (0.3 + w1);

  vec3 sea = refl * 0.68 + uCoreA * 0.16;

  // melted reflection of the engine, stretched vertically by the ripples
  vec3 toCore = uCorePos - hit;
  float dcore = length(toCore);
  float align = max(dot(rr, toCore / max(dcore, 0.001)), 0.0);
  float glint = pow(align, 64.0) * 1.05 + pow(align, 200.0) * 2.25;
  vec3 coreCol = mix(uCoreB, uCoreC, 0.42);
  float farMirror = smoothstep(11.0, 23.0, tt); // keeps the mirror column under the engine, out of the foreground
  sea += coreCol * glint * farMirror * (0.82 + 0.42 * uHalo + 0.55 * uSurge) * exp(-dcore * 0.050);

  float radial = length(hp - uCorePos.xz);
  float under = exp(-radial * 0.34);
  sea += mix(uCoreA, uCoreB, 0.28) * under * 0.085 * uHalo;

  // slow concentric ripples emitted by the engine's gravity
  float ripple = sin(radial * 10.5 - t * 1.65 + w1 * 5.2) * exp(-radial * 0.27);
  ripple *= smoothstep(0.55, 1.35, radial);
  ripple *= 0.55 + 0.45 * sin(atan(hp.y - uCorePos.z, hp.x - uCorePos.x) * 3.0 + t * 0.25);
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

  // IV · Rift: tear the pearl into two lobes along a vertical plane aligned with the ring
  vec3 planeN = normalize(vec3(0.94, 0.12, 0.32));
  float sd = dot(n, planeN);
  float tear = exp(-pow(sd * 6.0, 2.0)) * uCoreFracture;
  float tearWave = 0.72 + 0.28 * sin(t * 2.1 + n.y * 5.0);
  vec3 tang = planeN - n * dot(n, planeN);
  float tl = length(tang);
  tang = tl > 1e-4 ? tang / tl : vec3(0.0);
  pos += tang * sign(sd) * (0.080 + 0.020 * sin(t * 1.8)) * tear * tearWave;
  pos -= n * 0.090 * tear;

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
  float facing = pow(ndv, 1.15);

  // Lower-frequency convection field (the old version was too high-frequency & marbled):
  // two octave-stacked warped FBMs give broad plasma cells instead of fine squiggles.
  float ang = t * 1.0 + p.y * 1.1;
  float ca = cos(ang), sa = sin(ang);
  vec3 pw = vec3(p.x * ca - p.z * sa, p.y, p.x * sa + p.z * ca);
  vec3 q = pw * 1.55;
  float w1, w2, n1, n2;
  vec3 warp;
  if(uLowCost > 0.5){
    w1 = fbm3Low(q * 1.02 + vec3(0.0, t * 1.35, 0.0));
    w2 = fbm3Low(q * 1.02 + vec3(4.7, -t * 1.1, 1.9));
    warp = vec3(w1, w2, (w1 + w2) * 0.5 - 0.25);
    n1 = fbm3Low(q + warp * 1.22 + vec3(0.0, -t * 1.65, 0.0));
    n2 = fbm3Low(q * 1.82 - warp * 0.95 + vec3(t * 1.05, 0.0, 2.3));
  } else {
    w1 = fbm3(q * 1.02 + vec3(0.0, t * 1.35, 0.0));
    w2 = fbm3(q * 1.02 + vec3(4.7, -t * 1.1, 1.9));
    warp = vec3(w1, w2, (w1 + w2) * 0.5 - 0.25);
    n1 = fbm3(q + warp * 1.22 + vec3(0.0, -t * 1.65, 0.0));
    n2 = fbm3(q * 1.82 - warp * 0.95 + vec3(t * 1.05, 0.0, 2.3));
  }
  float heat = clamp(n1 * 0.72 + n2 * 0.36 + 0.12, 0.0, 1.0);

  // broad, slow swirls; thin bright filaments; almost no fine static
  float bandWave = (n1 * 2.8 + n2 * 1.8 + pw.y * 1.35) * 6.28318 + t * 1.05;
  float swirl = 0.5 + 0.5 * sin(bandWave);
  float bandA = smoothstep(0.54, 0.92, swirl);
  float filament = smoothstep(0.925, 0.995, swirl);
  float fineWave = (n1 * 3.4 - n2 * 2.3 + pw.x * 1.7) * 6.28318 - t * 1.45;
  float fine = smoothstep(0.935, 0.997, 0.5 + 0.5 * sin(fineWave));

  // IV · Rift fracture fissure (aligned with the vertex split)
  float planeSd = dot(p, normalize(vec3(0.94, 0.12, 0.32)));
  float wob = 0.045 * sin(p.y * 9.0 + t * 2.0) + 0.028 * sin(p.x * 11.0 - t * 1.3);
  float fiss = exp(-pow((planeSd + wob * 0.5) * 10.5, 2.0)) * uCoreFracture;
  float fissCore = exp(-pow((planeSd + wob * 0.5) * 24.0, 2.0)) * uCoreFracture;
  float fiss2 = exp(-pow((planeSd - 0.26 + wob * 0.8) * 15.0, 2.0)) * uCoreFracture;
  float fissEdge = exp(-pow((planeSd + wob * 0.5) * 5.0, 2.0)) * uCoreFracture;

  // III · Orbit orbital bands (latitudinal belts, slowly moving)
  vec3 bandAxis = normalize(vec3(0.36, 0.86, 0.24));
  float lat = dot(p, bandAxis);
  float beltWave = 0.5 + 0.5 * sin(lat * 15.0 + 1.5 * sin(t * 1.25 + atan(p.x, p.z) * 2.0));
  float belt = smoothstep(0.54, 0.95, beltWave) * uCoreBands;

  // V · Eternity laminar flow ribbons + jet quadrant
  float lamWave = sin(dot(p, vec3(5.4, 1.7, 2.6)) - uTime * 0.9 + n1 * 2.4);
  float lam = smoothstep(0.35, 0.95, 0.5 + 0.5 * lamWave) * uCoreLaminar;
  vec3 jetDir = normalize(vec3(-0.78, 0.10, -0.62));
  float jet = pow(max(dot(p, jetDir), 0.0), 3.2) * uCoreLaminar;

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
  float beltCrest = smoothstep(0.90, 0.995, beltWave) * uCoreBands;
  float beltTrough = (1.0 - smoothstep(0.20, 0.58, beltWave)) * uCoreBands;
  col *= 1.0 - 0.34 * beltTrough;
  col += belt * mix(uCoreB, vec3(1.0, 0.43, 0.06), 0.62) * (0.56 + 0.18 * heat);
  col += beltCrest * mix(uCoreB, vec3(1.0, 0.72, 0.28), 0.55) * (0.42 + 0.18 * uPulse);
  float beltCyan = smoothstep(0.955, 0.997, 0.5 + 0.5 * sin(lat * 29.0 - 1.4 * sin(t * 1.25 + atan(p.x, p.z) * 2.0) + 0.9)) * uCoreBands;
  col += uCoreC * beltCyan * (0.34 + 0.12 * uPulse);
  // I · Genesis cold pearl tint
  col = mix(col, col * vec3(0.72, 0.90, 1.15), uCoreCold * 0.55);
  // IV · Rift dark canyon around the split
  col *= 1.0 - clamp(fissEdge * 0.88, 0.0, 0.88);

  // incandescent filaments: saturated light, not white noise
  vec3 hotVein = mix(uCoreB, vec3(1.0, 0.33, 0.05), 0.45 * (1.0 - coldMix));
  float filAmt = 0.76 * (1.0 - 0.22 * uCoreLaminar) * (1.0 - 0.30 * uCoreCold);
  col += hotVein * (filament * 1.25 + fine * 0.50) * filAmt * (0.95 + 0.30 * uPulse + 0.42 * uSurge);
  col += uCoreC * (filament * 0.30 + fine * 0.10) * (0.65 + 0.25 * uCoreBands);
  // V · Eternity laminar light lines + jet quadrant
  col += mix(uCoreB, vec3(1.0, 0.82, 0.48), 0.42) * lam * uCoreLaminar * (0.42 + 0.16 * uPulse);
  float lamGold = smoothstep(0.80, 0.99, 0.5 + 0.5 * sin(dot(p, vec3(5.0, -2.2, 2.0)) + uTime * 0.75 + n2 * 3.0));
  col += mix(uCoreB, vec3(1.0, 0.90, 0.72), 0.35) * lamGold * uCoreLaminar * (0.26 + 0.12 * uPulse);
  float lamCyan = smoothstep(0.84, 0.995, 0.5 + 0.5 * sin(dot(p, vec3(7.2, 1.6, 3.3)) - uTime * 1.05 + n1 * 2.8));
  col += uCoreC * lamCyan * uCoreLaminar * (0.28 + 0.12 * uPulse);
  col += mix(uCoreB, vec3(1.0, 0.88, 0.62), 0.35) * jet * (0.38 + 0.14 * uPulse);
  // IV · Rift glowing fissures
  vec3 fissureCol = mix(uCoreC, vec3(1.0, 0.92, 0.86), 0.38);
  col += mix(uCoreB, fissureCol, 0.55) * fiss * 1.15 * (0.8 + 0.3 * uPulse + 0.35 * uSurge);
  col += fissureCol * fissCore * 1.45;
  col += mix(uCoreB, uCoreC, 0.5) * fiss2 * 0.34;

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
  float coreMask = pow(hotCenter, 1.35) * coreMaskW;
  vec3 coreCol = mix(mix(uCoreB, vec3(1.0, 0.94, 0.82), 0.52), vec3(1.0, 0.81, 0.46), 0.55 * uCoreLaminar);
  col += coreCol * coreMask * (1.05 + 0.26 * uPulse + 0.32 * uSurge);
  float heartW = mix(0.22 + 0.26 * uCoreFlare - 0.08 * uCoreCold, 0.50, uCoreLaminar);
  float heart = pow(hotCenter, 2.6) * heartW;
  col += vec3(1.0, 0.96, 0.90) * heart * (1.0 + 0.20 * uPulse);
  col += uCoreB * pow(hotCenter, 1.5) * uCoreFlare * 0.20;

  // limb darkening + thin-film iridescent rim
  col *= mix(0.44 + 0.60 * pow(ndv, 0.78), 0.30 + 0.74 * pow(ndv, 0.86), uCoreLaminar);
  float fres = pow(1.0 - ndv, 3.2);
  vec3 film = 0.5 + 0.5 * cos(6.28318 * (fres * 1.55 + vec3(0.0, 0.33, 0.67) + t * 0.85));
  col += mix(uCoreC, film, 0.38) * fres * (0.72 + 0.40 * uPulse + 0.30 * uSurge) * (1.15 - 0.25 * uCoreCold);
  col += mix(uCoreB, uCoreC, 0.70) * pow(fres, 0.9) * 0.22;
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
uniform float uStyle;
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
  float fres = pow(1.0 - ndv, 4.2);
  vec3 L = normalize(vec3(-0.34, 0.82, 0.46));
  vec3 L2 = normalize(vec3(0.68, 0.16, 0.72));

  float key = max(dot(R, L), 0.0);
  float fill = max(dot(R, L2), 0.0);
  float sky = smoothstep(-0.45, 0.92, R.y);

  // blackened metal: almost no diffuse, crisp specular windows, cool fill
  vec3 col = uBaseCol * (0.42 + 0.85 * max(dot(N, L), 0.0));
  col += uHiCol * (pow(key, 84.0) * 1.65 + pow(key, 11.0) * 0.075);
  col += uAccent * pow(fill, 30.0) * 0.34;
  col += uEmissive * sky * 0.024;
  col += mix(uHiCol, uEmissive, 0.55) * fres * 0.065;

  // inlaid light-work, generated entirely from uv math
  float v = vUv.y;
  float u = vUv.x;
  float bd = abs(v - 0.5);
  float glyph = 0.0;

  if(uStyle < 0.5){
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
  } else if(uStyle < 1.5){
    // instrument ticks, like a chronometer
    float cells = 88.0;
    float uu = u * cells + uArcOffset;
    float f = fract(uu);
    float big = step(0.72, hash11(floor(uu) + 3.0));
    glyph = step(f, mix(0.26, 0.52, big)) * step(bd, mix(0.020, 0.038, big));
    glyph = max(glyph, 1.0 - smoothstep(0.003, 0.010, abs(bd - 0.066)));
  } else if(uStyle < 2.5){
    // twin rails with pulsing data cells
    float rails = 1.0 - smoothstep(0.003, 0.011, abs(bd - 0.070));
    float uu = u * 38.0 + uArcOffset * 3.0;
    float f = fract(uu);
    float h = hash11(floor(uu) + 19.0);
    float bits = step(0.55, h) * step(0.14, f) * step(f, 0.22 + 0.62 * h) * step(bd, 0.036);
    glyph = max(rails * 0.94, bits);
  } else {
    // dense bar-code ribbon
    float cells = 116.0;
    float uu = u * cells + uArcOffset * 5.0;
    float f = fract(uu);
    float h = hash11(floor(uu) + 4.0);
    glyph = step(0.32, h) * step(f, 0.50) * step(bd, 0.048);
    glyph = max(glyph, 1.0 - smoothstep(0.003, 0.010, abs(bd - 0.078)));
  }

  float wave = 0.72 + 0.28 * sin(u * 6.28318 * 5.0 - uTime * 1.65 + uStyle * 2.1);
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
layout(location = 3) in vec4 aSeed;
layout(location = 4) in vec4 aExtra;

uniform vec3 uCenter;
uniform vec3 uCamPos;
uniform mat4 uView;
uniform mat4 uProj;
uniform float uTime;
uniform float uPulse;
uniform float uDisperse;
uniform float uShardScale;
uniform float uOrbitSpeed;
uniform float uReveal;
uniform float uAlign;
uniform float uSeaY;

out vec3 vWorld;
out vec3 vNormal;
out vec3 vLocal;
out float vHue;

vec3 rotX(vec3 p, float a){ float c = cos(a), s = sin(a); return vec3(p.x, p.y * c - p.z * s, p.y * s + p.z * c); }
vec3 rotY(vec3 p, float a){ float c = cos(a), s = sin(a); return vec3(p.x * c + p.z * s, p.y, -p.x * s + p.z * c); }
vec3 rotZ(vec3 p, float a){ float c = cos(a), s = sin(a); return vec3(p.x * c - p.y * s, p.x * s + p.y * c, p.z); }

void main(){
  float baseR = mix(2.05, 4.50, pow(aSeed.x, 0.86));
  float tier = floor(aSeed.x * 3.0);
  float alignedR = 2.32 + tier * 0.42 + (aSeed.x * 2.0 - 1.0) * 0.10;
  float orbitR = mix(baseR, alignedR, clamp(uAlign, 0.0, 1.0)) * (1.0 + uDisperse * 0.30 * (0.35 + aSeed.w));
  float ang = aSeed.y * 6.28318 + uTime * (0.065 + 0.20 * aExtra.y) * uOrbitSpeed;
  float incl = mix(aSeed.z * 1.55 - 0.78, (aSeed.z - 0.5) * 0.20, uAlign);
  float ecc = 0.76 + 0.24 * uAlign;

  vec3 P = vec3(cos(ang) * orbitR, 0.0, sin(ang) * orbitR * ecc);
  float ci = cos(incl), si = sin(incl);
  P = vec3(P.x, P.y * ci - P.z * si, P.y * si + P.z * ci);
  float zi = (aSeed.w - 0.5) * 0.34 + uAlign * 0.04;
  float cz = cos(zi), sz = sin(zi);
  P = vec3(P.x * cz - P.y * sz, P.x * sz + P.y * cz, P.z);

  float yFloat = sin(ang * 2.0 + aSeed.y * 17.0 + uTime * 0.50) * (0.20 + 0.45 * aExtra.z) * (1.0 + uDisperse * 2.0);
  yFloat += sin(uTime * 0.55 + aSeed.y * 41.0) * uDisperse * 0.75;
  yFloat -= uAlign * 0.18;

  vec3 basePos = uCenter + P + vec3(0.0, yFloat + uAlign * 0.46, 0.0);
  basePos.y = max(basePos.y, uSeaY + 0.32);

  // orbit tangent frame: local Y of the crystal follows the orbit
  vec3 tangDir = normalize(vec3(-sin(ang), 0.0, cos(ang) * ecc));
  vec3 upRef = vec3(0.0, 1.0, 0.0);
  vec3 side = normalize(cross(tangDir, upRef));
  vec3 upv = normalize(cross(side, tangDir));

  float tumbleAmt = (0.20 + aExtra.y * 0.30) * (1.0 - 0.78 * uAlign);
  float spin = uTime * (0.30 + aExtra.z * 0.85) + aSeed.w * 37.0;
  vec3 p = aPos;
  p = rotZ(p, spin * 0.55 * tumbleAmt + aSeed.z * 2.0 * (1.0 - uAlign));
  p = rotX(p, spin * 0.75 * tumbleAmt + aSeed.y * 3.0 * (1.0 - uAlign));
  p = rotY(p, spin * 0.40 * tumbleAmt);

  // shards shrink near the lens and inside the sight-line corridor to the core,
  // so the hero pearl and its rings are never blocked by foreground debris
  vec3 camTo = basePos - uCamPos;
  float camDist = length(camTo);
  vec3 camDir = camTo / max(camDist, 0.001);
  vec3 camToCore = uCenter - uCamPos;
  float perp = length(camToCore - camDir * dot(camToCore, camDir));
  float sightClear = smoothstep(1.05, 2.0, perp);
  float lensClear = smoothstep(2.9, 5.4, camDist);
  float shrink = camDist < length(camToCore) + 0.25 ? mix(0.16, 1.0, sightClear) : 1.0;
  float sc = (0.16 + aExtra.w * 0.32) * uShardScale * uReveal * mix(0.24, 1.0, lensClear) * shrink;
  p *= vec3(0.56, 1.0, 0.56) * sc;

  vec3 n = aNormal;
  n = rotZ(n, spin * 0.55 * tumbleAmt + aSeed.z * 2.0 * (1.0 - uAlign));
  n = rotX(n, spin * 0.75 * tumbleAmt + aSeed.y * 3.0 * (1.0 - uAlign));
  n = rotY(n, spin * 0.40 * tumbleAmt);

  vec3 wp = basePos + side * p.x + tangDir * p.y + upv * p.z;
  vec3 wn = normalize(side * n.x + tangDir * n.y + upv * n.z);

  vWorld = wp;
  vNormal = wn;
  vLocal = aPos;
  vHue = vExtraHue(aExtra.x);
  gl_Position = uProj * uView * vec4(wp, 1.0);
}`.replace(/vHue = vExtraHue\(aExtra\.x\);/g, 'vHue = aExtra.x;').replace(/vHue = vHue;/g, '');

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

${NOISE}

void main(){
  vec3 N = normalize(vNormal);
  if(!gl_FrontFacing) N = -N;
  vec3 V = normalize(uCamPos - vWorld);
  if(dot(N, V) < 0.0) N = -N;
  float ndv = max(dot(N, V), 0.0);
  float fres = pow(1.0 - ndv, 3.9);          // tight glass edge, not a broad pale wash across grazing faces
  float rim = pow(1.0 - ndv, 7.0);            // crisp white-hot bevel line
  vec3 R = reflect(-V, N);
  vec3 L = normalize(vec3(-0.36, 0.82, 0.45));

  vec3 env = mix(uHiCol * 0.008, uHiCol * 0.034, smoothstep(-0.6, 0.9, R.y));
  env += uHiCol * pow(max(dot(R, L), 0.0), 96.0) * 1.45;
  env += uAccent * pow(max(dot(R, normalize(vec3(0.75, 0.12, -0.52))), 0.0), 52.0) * 0.62;

  // near-black obsidian interior with strong facet-to-facet contrast
  vec3 base = mix(uBaseCol * 0.14, uBaseCol * 0.62, 0.5 + 0.5 * N.y);
  float facet = smoothstep(-0.15, 0.85, dot(N, L));
  vec3 col = base * (0.10 + 0.34 * facet) + env * 0.24;
  col += mix(uAccent, uHiCol, vHue) * fres * (0.62 + 0.72 * uPulse + 0.62 * uSurge);
  col += mix(uHiCol, vec3(1.0), 0.35) * rim * (0.78 + 0.55 * uPulse + 0.55 * uSurge);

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
layout(location = 1) in vec3 aNormal;
layout(location = 2) in vec4 aSeed;
uniform vec3 uCenter;
uniform mat4 uView;
uniform mat4 uProj;
uniform float uTime;
uniform float uRadius;
uniform float uTiltX;
uniform float uTiltZ;
uniform float uSpeed;
uniform float uReveal;
out float vBright;
void main(){
  float a = aSeed.x * 6.28318 + uTime * 0.035 * uSpeed;
  float longTick = step(0.76, aSeed.y);
  float layer = step(0.60, aSeed.z);
  float len = mix(0.034, 0.205, longTick);
  float rad = uRadius + layer * 0.14 + aSeed.w * 0.02;

  vec3 radial = vec3(cos(a), 0.0, sin(a));
  vec3 tangent = vec3(-sin(a), 0.0, cos(a));
  vec3 local = vec3(aPos.x * 0.018, aPos.y * 0.016, aPos.z * len + (0.055 + layer * 0.12 + len * 0.5));
  vec3 rel = radial * (rad + local.z) + vec3(0.0, local.y, 0.0) + tangent * local.x;

  float cx = cos(uTiltX), sx = sin(uTiltX);
  rel = vec3(rel.x, rel.y * cx - rel.z * sx, rel.y * sx + rel.z * cx);
  float cz = cos(uTiltZ), sz = sin(uTiltZ);
  rel = vec3(rel.x * cz - rel.y * sz, rel.x * sz + rel.y * cz, rel.z);

  vec3 wp = uCenter + rel * uReveal;
  vBright = (0.32 + 0.68 * longTick) * (1.0 + 0.65 * layer);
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
  vec3 col = mix(uEmissive, uHiCol, 0.35) * vBright * (1.05 + 0.85 * uPulse) * shimmer * uOpacity;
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

  float rays = pow(abs(sin(a * 7.0 + sin(a * 3.0 - t * 0.22) * 1.65 + t * 0.08)), 30.0);
  float rayMask = exp(-d * 2.7) * smoothstep(0.12, 0.38, d);

  float ring1 = exp(-pow((d - 0.335) * 72.0, 2.0));
  float ring2 = exp(-pow((d - 0.485) * 100.0, 2.0)) * 0.50;
  float dashArc = smoothstep(0.60, 0.96, sin(a * 36.0 + t * 0.25) * 0.5 + 0.5);
  float dashGate = smoothstep(0.0, 0.3, sin(a * 3.0 - t * 0.15));
  float dashes = dashArc * dashGate * exp(-pow((d - 0.61) * 98.0, 2.0));

  float glow = exp(-d * 6.8) * 0.075 + exp(-d * 18.0) * 0.20;
  float streak = exp(-abs(vP.y) * 104.0) * exp(-abs(vP.x) * 2.9);
  float streak2 = exp(-abs(vP.y) * 236.0) * exp(-abs(vP.x) * 1.65);

  vec3 col = mix(uCoreC, uCoreB, 0.46) * (glow + ring1 * 0.055 + ring2 * 0.025);
  col += uEmissive * (rays * rayMask * (0.13 + 0.11 * uSurge) + dashes * 0.045);
  col += vec3(0.56, 0.80, 1.0) * (streak * 0.28 + streak2 * 0.19);
  col += vec3(1.0, 0.86, 0.68) * exp(-d * 21.0) * 0.26;

  // surge ring expanding across the halo
  float sr = 0.24 + (1.0 - uSurge) * 0.52;
  col += mix(uCoreC, uEmissive, 0.55) * exp(-pow((d - sr) * 38.0, 2.0)) * uSurge * 0.72;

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
  fragColor = vec4(c, 1.0);
}`;

/* ------------------------------------------------------------------ */
/*  ACCRETION DISK + DUST MOTES (procedural points)                    */
/* ------------------------------------------------------------------ */
export const POINTS_VS = /* glsl */ `#version 300 es
precision highp float;
layout(location = 0) in vec4 aSeed;
layout(location = 1) in vec2 aRand;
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

  if(uMode < 0.5){
    float r = mix(1.46, 5.10, pow(aSeed.x, 1.32));
    float ang = aSeed.y * 6.28318 + uTime * (0.52 / pow(r, 0.82)) * uFlow;
    float wob = sin(ang * 3.0 + r * 3.6 + aRand.x * 6.283 + uTime * 0.35);
    float rr = r + wob * 0.10 + uDisperse * (aRand.y - 0.5) * 0.55;
    float th = (aSeed.z - 0.5) * (0.22 + 0.10 * r) * uDiskThick;
    float y = th + sin(ang * 2.0 + aRand.y * 6.283 + uTime * 0.7) * 0.055 + uDisperse * sin(uTime * 1.6 + aSeed.y * 30.0) * 0.22;
    c = uDiskRot * vec3(cos(ang) * rr, y, sin(ang) * rr);
    if(aRand.x > 0.52) c = -c * 0.94 + vec3(0.0, 0.03, 0.0); // counter-rotating half: an accretion braid
    else c.x += sin(uTime * 0.21 + ang) * 0.08;
    size = 1.10 + 3.8 * aRand.x * aRand.x;
    float hue = smoothstep(0.15, 0.85, aSeed.w + 0.26 * sin(ang * 2.0 + r * 1.7));
    float hot = exp(-pow((r - 2.0) * 0.70, 2.0));
    col = mix(uPalA, uPalB, hue) + uHot * hot * 0.85;
    bright = (0.36 + 0.95 * aRand.y * aRand.y) * (0.68 + 0.38 * hot) * (1.0 + 0.40 * uSurge);
    vSoft = 0.0;
  } else {
    float r = mix(1.85, 6.2, aSeed.x);
    float ang = aSeed.y * 6.28318 + uTime * (0.05 + 0.10 * aRand.x) * uFlow * (1.15 - aSeed.x * 0.45);
    float y = (aSeed.z - 0.5) * 4.2 + sin(uTime * 0.34 + aSeed.x * 20.0 + aRand.y * 6.28) * 0.35;
    c = vec3(cos(ang) * r, y, sin(ang) * r * 0.82);
    size = 3.2 + 9.5 * aRand.x * aRand.x;
    col = mix(uPalB, uHot, smoothstep(0.30, 0.92, aSeed.w));
    bright = (0.18 + 0.58 * aRand.y) * (1.0 + 0.35 * uSurge + 0.35 * uDisperse);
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
  fragColor = vec4(vColor * vBright * a * uAlpha, 1.0);
}`;

/* ------------------------------------------------------------------ */
/*  DISTANT STARS                                                      */
/* ------------------------------------------------------------------ */
export const STARS_VS = /* glsl */ `#version 300 es
precision highp float;
layout(location = 0) in vec3 aPos;
layout(location = 1) in vec4 aSeed;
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
  float tw = 0.68 + 0.32 * sin(uTime * aSeed.x + aSeed.y * 6.283);
  float size = mix(0.9, 2.7, pow(aSeed.z, 3.2));
  gl_PointSize = clamp(size * uPointScale * 1.12, 1.0, 5.5);
  vec3 warm = vec3(1.0, 0.80, 0.60);
  vec3 cool = vec3(0.60, 0.78, 1.0);
  vec3 c = mix(cool, warm, smoothstep(0.58, 1.0, aSeed.w));
  vColor = mix(c, vec3(1.0), 0.30 + 0.42 * smoothstep(0.0, 0.45, aSeed.w));
  vBright = tw * (0.30 + 0.88 * pow(aSeed.z, 2.0)) * uBright;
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
  fragColor = vec4(vColor * vBright * a * 1.5, 1.0);
}`;

/* ------------------------------------------------------------------ */
/*  ORBITAL LIGHT STREAKS (instanced curved ribbons)                   */
/* ------------------------------------------------------------------ */
export const STREAK_VS = /* glsl */ `#version 300 es
precision highp float;
layout(location = 0) in vec2 aCorner;
layout(location = 1) in vec4 aSeed;
layout(location = 2) in vec2 aRand;
uniform vec3 uCenter;
uniform vec3 uCamPos;
uniform mat4 uView;
uniform mat4 uProj;
uniform mat3 uDiskRot;
uniform float uTime;
uniform float uFlow;
uniform float uDiskThick;
uniform float uDisperse;
uniform float uSurge;
uniform vec3 uPalA;
uniform vec3 uPalB;
uniform vec3 uHot;
out vec3 vColor;
out float vBright;
out float vAlong;
out float vSide;

vec3 diskPoint(float ang, float r, float omega){
  float rr = r + sin(ang * 3.0 + r * 3.6 + aRand.x * 6.283 + uTime * 0.35) * 0.10 + uDisperse * (aRand.y - 0.5) * 0.5;
  float th = (aSeed.z - 0.5) * (0.22 + 0.10 * r) * uDiskThick + sin(ang * 2.0 + aRand.y * 6.283 + uTime * 0.7) * 0.055;
  return uDiskRot * vec3(cos(ang) * rr, th, sin(ang) * rr);
}

void main(){
  float r = mix(1.68, 4.85, pow(aSeed.x, 1.22));
  float omega = (0.52 / pow(r, 0.82)) * uFlow;
  float ang = aSeed.y * 6.28318 + uTime * omega;
  float span = aSeed.w * (0.10 + 0.11 / max(r * 0.4, 1.0));
  vec3 p0 = diskPoint(ang - span, r, omega);
  vec3 p1 = diskPoint(ang + span, r, omega);
  vec3 wp = uCenter + mix(p0, p1, aCorner.x * 0.5 + 0.5);
  vec3 tang = normalize(p1 - p0 + vec3(1e-5));
  vec3 view = normalize(uCamPos - wp);
  vec3 side = normalize(cross(tang, view));
  float width = (0.012 + 0.016 * aRand.x);
  wp += side * aCorner.y * width;

  float hue = smoothstep(0.1, 0.9, aRand.y + 0.3 * sin(ang * 2.0 + r));
  vColor = mix(uPalA, uPalB, hue) + uHot * exp(-pow((r - 2.0) * 0.8, 2.0)) * 0.8;
  vBright = (0.35 + 0.60 * aRand.x) * (1.0 + 0.55 * uSurge);
  vAlong = aCorner.x;
  vSide = aCorner.y;
  gl_Position = uProj * uView * vec4(wp, 1.0);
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
  float a = pow(1.0 - abs(vAlong), 2.2) * (1.0 - vSide * vSide);
  fragColor = vec4(vColor * vBright * a * uAlpha, 1.0);
}`;

/* ------------------------------------------------------------------ */
/*  POST PROCESSING                                                    */
/* ------------------------------------------------------------------ */
export const BRIGHT_FS = /* glsl */ `#version 300 es
precision highp float;
in vec2 vUv;
out vec4 fragColor;
uniform sampler2D uTex;
uniform vec2 uTexel;
uniform float uThreshold;
uniform float uKnee;
void main(){
  vec3 c = texture(uTex, vUv + uTexel * vec2(-1.0, -1.0)).rgb;
  c += texture(uTex, vUv + uTexel * vec2(1.0, -1.0)).rgb;
  c += texture(uTex, vUv + uTexel * vec2(-1.0, 1.0)).rgb;
  c += texture(uTex, vUv + uTexel * vec2(1.0, 1.0)).rgb;
  c *= 0.25;
  float br = max(max(c.r, c.g), c.b);
  float soft = clamp((br - uThreshold + uKnee) / (2.0 * uKnee + 1e-4), 0.0, 1.0);
  float contrib = max(soft * soft * uKnee, br - uThreshold) / max(br, 1e-4);
  fragColor = vec4(c * max(contrib, 0.0), 1.0);
}`;

export const DOWNSAMPLE_FS = /* glsl */ `#version 300 es
precision highp float;
in vec2 vUv;
out vec4 fragColor;
uniform sampler2D uTex;
uniform vec2 uTexel;
void main(){
  vec3 c = texture(uTex, vUv + uTexel * vec2(-1.0, -1.0)).rgb;
  c += texture(uTex, vUv + uTexel * vec2(1.0, -1.0)).rgb;
  c += texture(uTex, vUv + uTexel * vec2(-1.0, 1.0)).rgb;
  c += texture(uTex, vUv + uTexel * vec2(1.0, 1.0)).rgb;
  fragColor = vec4(c * 0.25, 1.0);
}`;

export const BLUR_FS = /* glsl */ `#version 300 es
precision highp float;
in vec2 vUv;
out vec4 fragColor;
uniform sampler2D uTex;
uniform vec2 uDir;
void main(){
  vec3 c = texture(uTex, vUv).rgb * 0.227027;
  c += texture(uTex, vUv + uDir * 1.0).rgb * 0.1945946;
  c += texture(uTex, vUv - uDir * 1.0).rgb * 0.1945946;
  c += texture(uTex, vUv + uDir * 2.0).rgb * 0.1216216;
  c += texture(uTex, vUv - uDir * 2.0).rgb * 0.1216216;
  c += texture(uTex, vUv + uDir * 3.0).rgb * 0.0540540;
  c += texture(uTex, vUv - uDir * 3.0).rgb * 0.0540540;
  c += texture(uTex, vUv + uDir * 4.0).rgb * 0.0162162;
  c += texture(uTex, vUv - uDir * 4.0).rgb * 0.0162162;
  fragColor = vec4(c, 1.0);
}`;

export const COMPOSITE_FS = /* glsl */ `#version 300 es
precision highp float;
in vec2 vUv;
out vec4 fragColor;

uniform sampler2D uScene;
uniform sampler2D uBloom0;
uniform sampler2D uBloom1;
uniform sampler2D uBloom2;
uniform vec2 uResolution;
uniform float uTime;
uniform float uExposure;
uniform float uBloomStr;
uniform float uStreakStr;
uniform float uCA;
uniform float uWarp;
uniform float uSurge;
uniform float uGrain;
uniform float uVignette;
uniform float uFlash;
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

  // lens curvature + gravity-wave ripple during a surge
  float wave = uSurge * sin(sqrt(r2) * 38.0 - uTime * 9.0) * exp(-r2 * 7.0);
  vec2 uvW = 0.5 + c * (1.0 + 0.016 * r2 + uWarp * r2 + wave * 0.007);

  // radial chromatic aberration
  float ca = uCA + uSurge * 0.0035 + r2 * 0.0016;
  vec2 dir = c * ca;
  vec3 col;
  col.r = texture(uScene, uvW + dir).r;
  col.g = texture(uScene, uvW).g;
  col.b = texture(uScene, uvW - dir).b;

  // three-tier bloom
  vec3 bloom = texture(uBloom0, uvW).rgb * 0.50
             + texture(uBloom1, uvW).rgb * 0.34
             + texture(uBloom2, uvW).rgb * 0.27;

  // anamorphic horizontal flare pulled from the finest bloom tier
  vec3 streak = vec3(0.0);
  for(int i = -6; i <= 6; i++){
    float fi = float(i);
    streak += texture(uBloom0, uvW + vec2(fi * 0.013, 0.0)).rgb * exp(-abs(fi) * 0.42);
  }
  streak *= 0.085;

  col += bloom * uBloomStr;
  col += streak * uStreakStr * vec3(0.52, 0.78, 1.18);
  col += uHighTint * bloom * uSurge * 0.35;

  // highlight shoulder / exposure, then filmic curve
  col = max(col, 0.0) * uExposure;
  vec3 mapped = aces(col * 0.82);

  // split-tone grade + gentle contrast curve
  float l = dot(mapped, vec3(0.2126, 0.7152, 0.0722));
  mapped += uShadowTint * (1.0 - smoothstep(0.0, 0.50, l)) * 0.060;
  mapped += uHighTint * smoothstep(0.45, 1.0, l) * 0.045;
  mapped = mix(mapped, mapped * mapped * (3.0 - 2.0 * mapped), 0.20);

  // vignette, grain, surge flash
  float vig = 1.0 - smoothstep(0.28, 1.22, length(c * vec2(1.06, 1.0)));
  mapped *= mix(1.0, vig, uVignette);
  float grain = hash21(uv * uResolution + fract(uTime) * vec2(13.7, 7.3)) - 0.5;
  mapped += grain * uGrain * (0.35 + 0.65 * (1.0 - l));
  mapped += uHighTint * uFlash * 0.55;

  fragColor = vec4(clamp(mapped, 0.0, 1.0), 1.0);
}`;
