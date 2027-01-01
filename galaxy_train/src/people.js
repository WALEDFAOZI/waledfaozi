// شخصيات الأنمي: فك الحزم، تظليل مرسوم (toon)، هيكل وحركة محسوبة، وفيزياء الشعر/الذيل/التنورة
import * as THREE from 'three'; import { gunzipSync } from 'fflate'; import { clamp, lerp, sstep, damp, rng } from './util.js';
const D = Math.PI / 180;
export const HB = ['hips', 'spine', 'chest', 'upperChest', 'neck', 'head', 'leftShoulder', 'leftUpperArm', 'leftLowerArm', 'leftHand', 'rightShoulder', 'rightUpperArm', 'rightLowerArm', 'rightHand', 'leftUpperLeg', 'leftLowerLeg', 'leftFoot', 'leftToes', 'rightUpperLeg', 'rightLowerLeg', 'rightFoot', 'rightToes', ...['left', 'right'].flatMap(s => ['Thumb', 'Index', 'Middle', 'Ring', 'Little'].flatMap(f => ['Proximal', 'Intermediate', 'Distal'].map(p => s + f + p)))];
const B = Object.fromEntries(HB.map((n, i) => [n, i])), NB = HB.length, FING = 22;
export const MORPHS = { blink: 0, joy: 1, fun: 2, wow: 3, sad: 4, A: 5, I: 6, O: 7 };

// ── فك الحزمة ──
export function decodePack(gz) {
  const r = gunzipSync(gz), dv = new DataView(r.buffer, r.byteOffset); const jl = dv.getUint32(0, true); const meta = JSON.parse(new TextDecoder().decode(r.subarray(4, 4 + jl))); let o = 4 + jl;
  const get = (n, comps, bits) => { const out = bits === 16 ? new Uint16Array(n * comps) : new Uint8Array(n * comps);
    for (let c = 0; c < comps; c++) { let pv = 0; for (let i = 0; i < n; i++) { let z = bits === 16 ? r[o + i] | (r[o + i + n] << 8) : r[o + i]; z = (z >>> 1) ^ -(z & 1); pv = bits === 16 ? (pv + z) & 65535 : (pv + z) & 255; out[i * comps + c] = pv; } o += n * bits / 8; } return out; };
  const oct = (a, n) => { const q = new Int8Array(n * 4); for (let i = 0; i < n; i++) { let x = ((a[i * 2] << 24) >> 24) / 127, y = ((a[i * 2 + 1] << 24) >> 24) / 127, z = 1 - Math.abs(x) - Math.abs(y); if (z < 0) { const X = (1 - Math.abs(y)) * (x < 0 ? -1 : 1); y = (1 - Math.abs(x)) * (y < 0 ? -1 : 1); x = X; } const l = Math.hypot(x, y, z) || 1; q[i * 4] = x / l * 127; q[i * 4 + 1] = y / l * 127; q[i * 4 + 2] = z / l * 127; } return q; };
  const geo = {};
  for (const k of ['main', 'face', 'eyes']) { const m = meta.mesh[k], g = new THREE.BufferGeometry(); const p = get(m.nv, 3, 16), nr = get(m.nv, 2, 8), ns = get(m.nv, 2, 8), uv = get(m.nv, 2, 16), j = get(m.nv, 4, 8), w = get(m.nv, 4, 8), c = get(m.nv, 1, 8), ix = get(m.ni, 1, 16);
    const P = new Float32Array(m.nv * 3); for (let i = 0; i < P.length; i++) P[i] = m.lo[i % 3] + p[i] / 65535 * m.sc;
    g.setAttribute('position', new THREE.BufferAttribute(P, 3)); g.setAttribute('normal', new THREE.BufferAttribute(oct(nr, m.nv), 4, true)); g.setAttribute('aSmooth', new THREE.BufferAttribute(oct(ns, m.nv), 4, true)); g.setAttribute('uv', new THREE.BufferAttribute(uv, 2, true)); g.setAttribute('skinIndex', new THREE.BufferAttribute(j, 4)); g.setAttribute('skinWeight', new THREE.BufferAttribute(w, 4, true));
    const cl = new Uint8Array(m.nv * 4); for (let i = 0; i < m.nv; i++) cl[i * 4] = c[i]; g.setAttribute('aCls', new THREE.BufferAttribute(cl, 4)); g.setIndex(new THREE.BufferAttribute(ix, 1));
    if (m.mt) { g.morphAttributes.position = []; g.morphTargetsRelative = true; for (let t = 0; t < m.mt; t++) { const q = get(m.nv, 3, 16), F = new Float32Array(m.nv * 3); for (let i = 0; i < F.length; i++) F[i] = ((q[i] << 16) >> 16) / 32767 * m.ms; g.morphAttributes.position.push(new THREE.BufferAttribute(F, 3)); } }
    geo[k] = g; }
  const nb = meta.bones.length, bp = new Float32Array(nb * 3); meta.bones.forEach((b, i) => { for (let c = 0; c < 3; c++) bp[i * 3 + c] = b[1 + c] + (b[0] >= 0 ? bp[b[0] * 3 + c] : 0); });
  const h2c = new Int16Array(nb).fill(-1); for (const k in meta.hum) if (B[k] != null) h2c[meta.hum[k]] = B[k];
  const kids = meta.bones.map(() => []); meta.bones.forEach((b, i) => b[0] >= 0 && kids[b[0]].push(i));
  const sj = []; for (const [r0, kind, st, dr, gp, hr, cg] of meta.springs) (function go(i) { const c = kids[i][0]; const ax = c != null ? [meta.bones[c][1], meta.bones[c][2], meta.bones[c][3]] : (() => { const b = meta.bones[i], l = Math.hypot(b[1], b[2], b[3]) || 1; return [b[1] / l * .07, b[2] / l * .07, b[3] / l * .07]; })(); const L = Math.hypot(...ax) || .01; sj.push({ i, ax: ax.map(v => v / L), L, st, dr, gp: gp + (kind === 'Skirt' ? .1 : .03), hr, cg }); kids[i].forEach(go); })(r0);
  sj.sort((a, b) => a.i - b.i); const sIdx = new Int16Array(nb).fill(-1); sj.forEach((s, k) => sIdx[s.i] = k);
  return { meta, geo, nb, bp, h2c, sj, sIdx, leg: [Math.abs(meta.bones[meta.hum.leftLowerLeg][2]), Math.abs(meta.bones[meta.hum.leftFoot][2])], ankle: bp[meta.hum.leftFoot * 3 + 1], hipY: bp[meta.hum.hips * 3 + 1], height: meta.mesh.face.lo[1] + .24 };
}

// ── الخامة ──
export const toonU = { uRim: { value: new THREE.Color(.55, .7, 1.2) }, uRimK: { value: .55 }, uExpo: { value: 1 } };
const HUE = `vec3 recol(vec3 c, vec4 t){ float l=dot(c,vec3(.3,.59,.11)); return mix(c, t.rgb*(l*1.5+.02), t.a);} `;
function toonMat(tex, alp, tint, kind) {
  const m = new THREE.MeshToonMaterial({ map: tex, alphaMap: alp, side: kind === 'main' ? THREE.DoubleSide : THREE.FrontSide });
  if (kind === 'eyes') { m.transparent = true; m.depthWrite = false; m.polygonOffset = true; m.polygonOffsetFactor = -1; m.polygonOffsetUnits = -2; } else m.alphaTest = .45;
  m.onBeforeCompile = s => { Object.assign(s.uniforms, toonU, tint);
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute vec4 aCls; varying float vCls; varying vec3 vWN;').replace('#include <skinnormal_vertex>', '#include <skinnormal_vertex>\n vCls=aCls.x; vWN=normalize(mat3(modelMatrix)*objectNormal);');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>\nvarying float vCls; varying vec3 vWN; uniform vec3 uRim; uniform float uRimK; uniform vec4 uHair, uCloth; uniform float uFlash; uniform vec3 uAmb; ${HUE}`)
      .replace('#include <alphamap_fragment>', `#include <alphamap_fragment>\n if(vCls>1.5&&vCls<2.5) diffuseColor.rgb=recol(diffuseColor.rgb,uHair); else if(vCls>.5&&vCls<1.5) diffuseColor.rgb=recol(diffuseColor.rgb,uCloth);`)
      .replace('#include <lights_toon_fragment>', 'ToonMaterial material; material.diffuseColor = vec3(1.);')
      .replace('#include <opaque_fragment>', `
        vec3 alb=diffuseColor.rgb, N=normalize(normal), Vv=normalize(vViewPosition);
        vec3 dir=reflectedLight.directDiffuse*PI, amb=uAmb*(.80+.42*smoothstep(-.5,.9,vWN.y)+.25*smoothstep(-.2,.9,dot(N,normalize(vec3(.35,.25,.9))))); float dl=dot(dir,vec3(.3,.59,.11));
        vec3 sh = vCls<.5||vCls>2.5 ? vec3(.93,.66,.64) : vCls>1.5 ? vec3(.60,.56,.74) : vec3(.62,.60,.76); if(vCls>3.5) sh=vec3(.95);
        float key=dot(vWN,normalize(vec3(.1,.85,.25)))*.5+.5; float lm=max(smoothstep(.05,.55,dl),smoothstep(.30,.50,key)*.75); vec3 L=amb*.98+dir*.30; L=L/(1.+.42*dot(L,vec3(.333)));
        outgoingLight = alb*mix(sh,vec3(1.),lm)*L;
        float nv=clamp(dot(N,Vv),0.,1.);
        if(vCls<3.5){ float rim=smoothstep(.55,.95,1.-nv)*(.35+.65*smoothstep(-.3,.8,vWN.y)); outgoingLight+= min(uRim,vec3(1.1))*rim*uRimK*(vCls>2.5?.2:vCls<.5?.3:.55)*(alb*.75+.06); }
        if(vCls>1.5&&vCls<2.5){ float y=dot(N,normalize(vec3(0.,.75,.66))); float band=smoothstep(.86,.95,y)*(1.-smoothstep(.955,.995,y)); outgoingLight+= (alb*.8+.12)*L*band*.55; }
        outgoingLight+=uFlash*vec3(.6,.8,1.)*(1.-nv);
        #include <opaque_fragment>`); };
  m.customProgramCacheKey = () => 'toon-' + kind; return m;
}
function outlineMat(tex, alp, tint) {
  const m = new THREE.MeshBasicMaterial({ map: tex, alphaMap: alp, alphaTest: .45, side: THREE.BackSide });
  m.onBeforeCompile = s => { Object.assign(s.uniforms, toonU, tint);
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute vec4 aCls, aSmooth; varying float vCls;').replace('#include <project_vertex>', `#include <project_vertex>
      { vCls=aCls.x; vec3 sn=aSmooth.xyz;
      #ifdef USE_SKINNING
        mat4 sm=skinWeight.x*getBoneMatrix(skinIndex.x)+skinWeight.y*getBoneMatrix(skinIndex.y)+skinWeight.z*getBoneMatrix(skinIndex.z); sn=mat3(sm)*sn;
      #endif
      vec3 vn=normalize(normalMatrix*sn); float d=clamp(-mvPosition.z,.35,7.); mvPosition.xyz+=vn*(.00105+.00085*d)*(vCls>2.5?.8:1.); mvPosition.z-=.002; gl_Position=projectionMatrix*mvPosition; }`);
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>\nvarying float vCls; uniform vec4 uHair, uCloth; uniform vec3 uRim; ${HUE}`).replace('#include <opaque_fragment>', `
      if(vCls>1.5&&vCls<2.5) outgoingLight=recol(outgoingLight,uHair); else if(vCls>.5&&vCls<1.5) outgoingLight=recol(outgoingLight,uCloth);
      outgoingLight*= (vCls<.5||vCls>2.5)?vec3(.32,.16,.16):vec3(.13,.12,.17); outgoingLight+=vec3(.004,.003,.008);
      #include <opaque_fragment>`); };
  m.customProgramCacheKey = () => 'toon-outline'; return m;
}

// ── منحنيات المشي (دورة كاملة من ملامسة الكعب) ──
const cyc = a => { const n = a.length; return p => { p = (p % 1 + 1) % 1 * n; const i = Math.floor(p), f = p - i, [x, y, z, w] = [a[(i + n - 1) % n], a[i % n], a[(i + 1) % n], a[(i + 2) % n]]; return .5 * (2 * y + (z - x) * f + (2 * x - 5 * y + 4 * z - w) * f * f + (3 * y - x - 3 * z + w) * f * f * f); }; };
const W = { hip: cyc([30, 27, 19, 9, 0, -9, -11, 4, 21, 31]), knee: cyc([4, 17, 15, 8, 5, 12, 38, 61, 46, 12]), foot: cyc([2, -7, 3, 8, 11, 7, -19, -8, 2, 3]) };
const R = { hip: cyc([38, 30, 14, -6, -20, -12, 12, 38, 54, 48]), knee: cyc([18, 42, 38, 22, 28, 70, 104, 100, 62, 24]), foot: cyc([4, 14, 18, 2, -26, -16, 0, 6, 6, 4]) };

const q0 = new Float32Array(4); const E = new Float32Array(NB * 3), O = new Float32Array(NB * 3), T = new Float32Array(NB * 3), hipO = [0, 0, 0];
const S = (b, x, y, z) => { const i = B[b] * 3; T[i] = x * D; T[i + 1] = y * D; T[i + 2] = z * D; };
function fingers(curl, side) { for (let s = 0; s < 2; s++) { if (side != null && s !== side) continue; const g = s ? 1 : -1; for (let f = 1; f < 5; f++) for (let p = 0; p < 3; p++) T[(FING + s * 15 + f * 3 + p) * 3 + 2] = g * curl * (1 + f * .07) * (p ? 1.15 : .8) * D; for (let p = 0; p < 3; p++) T[(FING + s * 15 + p) * 3 + 1] = g * curl * .35 * D; } }
const CLIP = {
  idle(t, p) { const s = Math.sin(t * .62 + p.ph), br = Math.sin(t * 1.55 + p.ph), w = s * 1.0; S('hips', 1, 2 * s, w * 1.6 + 1.2); S('spine', 1.5, -s, -w * 1.1 - .8); S('chest', -1 + br * .9, 0, -w * .6); S('upperChest', -1.5 + br * .8, 0, 0); S('neck', 3, 0, 0); S('head', -1 - br * .5, 2 * Math.sin(t * .31 + p.ph), -w * .8);
    S('leftShoulder', 0, 0, -3 + br * .7); S('rightShoulder', 0, 0, 3 - br * .7); S('leftUpperArm', 3 + br, 6, -73 - br); S('rightUpperArm', 2 + br, -6, 74 + br); S('leftLowerArm', 0, -14 - br * 2, 0); S('rightLowerArm', 0, 17 + br * 2, 0); S('leftHand', 0, -4, -4); S('rightHand', 0, 4, 5); fingers(17);
    S('leftUpperLeg', -3, -5, -w * 1.6 + 1.5); S('leftLowerLeg', 5, 0, 0); S('leftFoot', -2, -5, 0); S('rightUpperLeg', -.5, 7, -w * 1.6 - 3.5); S('rightLowerLeg', 2, 0, 0); S('rightFoot', -1.5, 4, 2); },
  walk(t, p) { gait(p, W, 1.12, 4.5, 24, 16); },
  run(t, p) { gait(p, R, 1, 11, 44, 74); S('spine', 9, 0, 0); S('neck', -4, 0, 0); S('head', -6, 0, 0); },
  sit(t, p) { const br = Math.sin(t * 1.4 + p.ph), s = Math.sin(t * .4 + p.ph); S('hips', -4, 0, 0); S('spine', 3, s * 2, 0); S('chest', 1 + br * .8, s * 1.5, 0); S('upperChest', br * .7, 0, 0); S('neck', 4, 0, 0); S('head', -3 - br * .4, 3 * s, s * 1.5); S('leftShoulder', 0, 0, -3); S('rightShoulder', 0, 0, 3);
    S('leftUpperArm', -24, 2, -68); S('rightUpperArm', -22, -2, 68); S('leftLowerArm', 0, -58 + br, 0); S('rightLowerArm', 0, 60 - br, 0); S('leftHand', 0, 6, -12); S('rightHand', 0, -6, 12); fingers(14);
    S('leftUpperLeg', -84, 5, 2); S('rightUpperLeg', -84, -5, -2); S('leftLowerLeg', 84, 0, 0); S('rightLowerLeg', 84, 0, 0); S('leftFoot', 3, 0, 0); S('rightFoot', 3, 0, 0); },
};
function gait(p, G, amp, rot, armA, elbow) { const f = p.cycle, c = Math.cos(f * Math.PI * 2), c2 = Math.cos(f * Math.PI * 4 - .5);
  S('hips', 2, rot * c, 2.2 * Math.sin(f * Math.PI * 2)); S('spine', 2, -rot * .9 * c, -1.6 * Math.sin(f * Math.PI * 2)); S('chest', 0, -rot * .7 * c, -.6 * Math.sin(f * Math.PI * 2)); S('upperChest', -1, -rot * .25 * c, 0); S('neck', 1, rot * .45 * c, 0); S('head', -2 + c2 * .7, rot * .45 * c, 0);
  const a = Math.cos(f * Math.PI * 2 - .25); S('leftShoulder', 0, -3 * a, -3); S('rightShoulder', 0, -3 * a, 3); S('leftUpperArm', 4 + armA * a, 5, -75); S('rightUpperArm', 4 - armA * a, -5, 75); S('leftLowerArm', 0, -elbow - armA * .35 * (1 - a), 0); S('rightLowerArm', 0, elbow + armA * .35 * (1 + a), 0); S('leftHand', 0, 0, -6); S('rightHand', 0, 0, 6); fingers(elbow > 40 ? 55 : 22);
  for (const [s, o] of [['left', 0], ['right', .5]]) { const g = s === 'left' ? 1 : -1; S(s + 'UpperLeg', -G.hip(f + o) * amp, -rot * .8 * c, -g * 1.2); S(s + 'LowerLeg', G.knee(f + o), 0, 0); S(s + 'Foot', -G.foot(f + o), g * 4, 0); S(s + 'Toes', -Math.max(0, -G.foot(f + o)) * 1.1, 0, 0); } }
const ARMS = [6, 7, 8, 9, 10, 11, 12, 13, ...Array.from({ length: 30 }, (_, i) => 22 + i)], RARM = [10, 11, 12, 13, ...Array.from({ length: 15 }, (_, i) => 37 + i)], UP = [1, 2, 3, 4, 5, ...ARMS];
const OVER = {
  wave: { mask: [...RARM, 1, 2, 5], f(t) { const s = Math.sin(t * 10); S('spine', 0, 0, -3); S('chest', 0, 0, -3); S('head', -2, 0, 5); S('rightShoulder', 0, 0, -8); S('rightUpperArm', -14, 0, -32); S('rightLowerArm', -8, 30, -62 + s * 20); S('rightHand', 0, 0, -6 + s * 12); fingers(3, 1); } },
  talk: { mask: UP, f(t, p) { const a = Math.sin(t * 2.3 + p.ph), b = Math.sin(t * 3.1 + 1.3 + p.ph), c = Math.sin(t * 1.7); S('spine', 2, 2 * a, 0); S('chest', 1, 2 * b, 0); S('neck', 2, 0, 0); S('head', 3 * b, 4 * a, 3 * c); S('leftShoulder', 0, 0, -2); S('rightShoulder', 0, 0, 2); S('leftUpperArm', -22 - 9 * a, 4, -66); S('rightUpperArm', -26 - 11 * b, -6, 62); S('leftLowerArm', 20 * a, -74 - 12 * b, 0); S('rightLowerArm', -22 * b, 84 + 14 * a, 0); S('leftHand', 0, -10 * a, 10); S('rightHand', 0, 10 * b, -14); fingers(16 + 8 * c); } },
  drink: { mask: [...RARM, 4, 5], f(t) { const u = sstep(.1, .35, (t * .16) % 1) * (1 - sstep(.55, .8, (t * .16) % 1)); S('neck', 2 - 6 * u, 0, 0); S('head', -1 - 7 * u, 0, 0); S('rightShoulder', 0, 0, 2 - 4 * u); S('rightUpperArm', -30 - 22 * u, -14, 66 - 8 * u); S('rightLowerArm', 0, 78 + 52 * u, 0); S('rightHand', 0, 0, 0); fingers(42, 1); } },
  piano: { mask: UP, f(t, p) { const a = Math.sin(t * 1.9), b = Math.sin(t * 2.7 + 1); S('spine', 6 + 2 * a, 0, 2 * b); S('chest', 4, 0, 0); S('neck', 7, 0, 0); S('head', 6 + 3 * a, 5 * b, 2 * a); S('leftShoulder', 0, 0, 0); S('rightShoulder', 0, 0, 0); S('leftUpperArm', -40, 6 + 7 * a, -58); S('rightUpperArm', -40, -6 - 7 * b, 58); S('leftLowerArm', 0, -52 - 5 * b, 4); S('rightLowerArm', 0, 52 + 5 * a, -4); S('leftHand', 0, 0, 6 + 6 * Math.sin(t * 9)); S('rightHand', 0, 0, -6 - 6 * Math.sin(t * 12)); fingers(24 + 10 * Math.sin(t * 11)); } },
  dance: { mask: Array.from({ length: NB }, (_, i) => i), f(t) { const b = t * Math.PI * 2 * 1.0, s = Math.sin(b), s2 = Math.sin(b * 2), c = Math.cos(b); S('hips', 2, 9 * s, 5 * s); S('spine', 2 + 3 * s2, -6 * s, -5 * s); S('chest', -2 + 3 * s2, -7 * s, -3 * s); S('upperChest', -2, -3 * s, 0); S('neck', 2, 4 * s, 2 * s); S('head', -3 * s2, 6 * s, 6 * s);
    const u = .5 + .5 * Math.sin(b * .25); S('leftShoulder', 0, 0, 6 * u); S('rightShoulder', 0, 0, -6 * u); S('leftUpperArm', -30 - 14 * s, 10, lerp(-52, 28, u) + 10 * s); S('rightUpperArm', -30 + 14 * s, -10, lerp(52, -28, u) + 10 * s); S('leftLowerArm', -20 * c, -78 - 20 * s2, 0); S('rightLowerArm', -20 * c, 78 + 20 * s2, 0); S('leftHand', 0, 0, 14 * s2); S('rightHand', 0, 0, -14 * s2); fingers(20 + 12 * s2);
    S('leftUpperLeg', -10 - 8 * Math.max(0, s), -12, -5 * s + 5); S('rightUpperLeg', -10 - 8 * Math.max(0, -s), 12, -5 * s - 5); S('leftLowerLeg', 16 + 20 * Math.max(0, s), 0, 0); S('rightLowerLeg', 16 + 20 * Math.max(0, -s), 0, 0); S('leftFoot', -6 + 12 * Math.max(0, s), -6, 0); S('rightFoot', -6 + 12 * Math.max(0, -s), 6, 0); } },
  cheer: { mask: UP, f(t) { const s = Math.sin(t * 9), u = Math.abs(s); S('spine', -4, 0, 0); S('chest', -5, 0, 0); S('neck', -3, 0, 0); S('head', -8 + 3 * s, 0, 0); S('leftShoulder', 0, 0, 12); S('rightShoulder', 0, 0, -12); S('leftUpperArm', -14, 0, 48 + 12 * u); S('rightUpperArm', -14, 0, -48 - 12 * u); S('leftLowerArm', 0, -32 + 16 * u, 0); S('rightLowerArm', 0, 32 - 16 * u, 0); fingers(58); } },
  lean: { mask: UP, f(t, p) { const a = Math.sin(t * .8 + p.ph); S('spine', 9, 0, 0); S('chest', 4 + a, 0, 0); S('neck', -3, 0, 0); S('head', -7, 6 * a, 0); S('leftShoulder', 0, 0, 0); S('rightShoulder', 0, 0, 0); S('leftUpperArm', -46, 10, -52); S('rightUpperArm', -46, -10, 52); S('leftLowerArm', 0, -50, 0); S('rightLowerArm', 0, 50, 0); fingers(26); } },
  hold: { mask: [...RARM], f() { S('rightShoulder', 0, 0, 2); S('rightUpperArm', -16, -10, 68); S('rightLowerArm', 0, 88, 0); S('rightHand', 0, 0, 0); fingers(42, 1); } },
};

// ── الشخص ──
const mQ = (a, ai, b, bi, o, oi) => { const ax = a[ai], ay = a[ai + 1], az = a[ai + 2], aw = a[ai + 3], bx = b[bi], by = b[bi + 1], bz = b[bi + 2], bw = b[bi + 3]; o[oi] = aw * bx + ax * bw + ay * bz - az * by; o[oi + 1] = aw * by - ax * bz + ay * bw + az * bx; o[oi + 2] = aw * bz + ax * by - ay * bx + az * bw; o[oi + 3] = aw * bw - ax * bx - ay * by - az * bz; };
const rv = [0, 0, 0], rot = (q, i, x, y, z) => { const a = q[i], b = q[i + 1], c = q[i + 2], w = q[i + 3]; const tx = 2 * (b * z - c * y), ty = 2 * (c * x - a * z), tz = 2 * (a * y - b * x); rv[0] = x + w * tx + b * tz - c * ty; rv[1] = y + w * ty + c * tx - a * tz; rv[2] = z + w * tz + a * ty - b * tx; return rv; };
let PID = 0;
export class Person {
  constructor(pack, tex, { hair, cloth, scale = 1, outline = true, seed = 1 } = {}) {
    this.pack = pack; this.id = PID++; const r = rng(seed * 7919 + 13); this.ph = r() * 9; this.root = new THREE.Group(); this.body = new THREE.Group(); this.root.add(this.body); this.body.scale.setScalar(scale); this.scale = scale;
    this.tint = { uHair: { value: new THREE.Vector4(...(hair || [1, 1, 1, 0])) }, uCloth: { value: new THREE.Vector4(...(cloth || [1, 1, 1, 0])) }, uFlash: { value: 0 }, uAmb: { value: new THREE.Color(.75, .72, .78) } };
    const nb = pack.nb; this.skel = new THREE.Skeleton(Array.from({ length: nb }, () => new THREE.Bone()), Array.from({ length: nb }, () => new THREE.Matrix4())); this.skel.computeBoneTexture(); this.skel.update = () => {};
    this.q = new Float32Array(nb * 4); this.wq = new Float32Array(nb * 4); this.wp = new Float32Array(nb * 3); this.cur = new Float32Array(pack.sj.length * 3); this.prv = new Float32Array(pack.sj.length * 3); this.springInit = false;
    this.meshes = []; const sph = new THREE.Sphere(new THREE.Vector3(0, .9, 0), 1.25);
    const add = (k, mat, sh) => { const m = new THREE.SkinnedMesh(pack.geo[k], mat); m.bindMode = THREE.DetachedBindMode; m.bind(this.skel, new THREE.Matrix4()); m.boundingSphere = sph; m.castShadow = sh; m.receiveShadow = sh; this.body.add(m); this.meshes.push(m); return m; };
    this.mMain = add('main', toonMat(tex.map, tex.alpha, this.tint, 'main'), true); this.mFace = add('face', toonMat(tex.map, tex.alpha, this.tint, 'face'), true); this.mEyes = add('eyes', toonMat(tex.map, tex.alpha, this.tint, 'eyes'), false); this.mEyes.renderOrder = 2; this.mFace.receiveShadow = false;
    if (outline) { const om = outlineMat(tex.map, tex.alpha, this.tint); this.out = [add('main', om, false), add('face', om, false)]; }
    this.mw = new Float32Array(8); this.clip = { idle: 1, walk: 0, run: 0, sit: 0 }; this.over = {}; this.speed = 0; this.cycle = r(); this.t = r() * 50; this.sitting = false; this.seatY = .47; this.act = null; this.look = null; this.lookY = 0; this.lookX = 0; this.mood = 'fun'; this.moodK = .25; this.talking = 0; this.nextBlink = 1 + r() * 3; this.blink = 0; this.step = 0; this.hx = 0; this.vis = true; this.pos = new THREE.Vector3(); this.yaw = 0; this.lean = 0;
  }
  headY() { return (this.wp[this.pack.meta.hum.head * 3 + 1] + .22) * this.scale; }
  handPos(out, side = 'right') { const i = this.pack.meta.hum[side + 'Hand']; rot(this.wq, i * 4, (side === 'right' ? -1 : 1) * .075, -.035, .02); const x = (this.wp[i * 3] + rv[0]) * this.scale, y = (this.wp[i * 3 + 1] + rv[1]) * this.scale, z = (this.wp[i * 3 + 2] + rv[2]) * this.scale, c = Math.cos(this.yaw), s = Math.sin(this.yaw); return out.set(this.pos.x + x * c + z * s, this.pos.y + y, this.pos.z - x * s + z * c); }
  setOutline(v) { this.out?.forEach(m => m.visible = v); }
  update(dt, { springs = true, detail = true } = {}) {
    dt = Math.min(dt, .05); this.t += dt; const P = this.pack, t = this.t, sp = this.speed, prevC = this.cycle;
    const wr = sstep(2.0, 3.4, sp), wm = sstep(.05, .55, sp); this.cycle += sp * dt / lerp(1.28, 2.5, wr) / (P.leg[0] + P.leg[1]) * .8 / this.scale; this.step = (Math.floor(this.cycle * 2) !== Math.floor(prevC * 2) && wm > .5) ? 1 : 0; this.cycle %= 1;
    const C = this.clip, k = 1 - Math.exp(-9 * dt); const tg = this.sitting ? { idle: 0, walk: 0, run: 0, sit: 1 } : { idle: 1 - wm, walk: wm * (1 - wr), run: wm * wr, sit: 0 }; let sum = 0; for (const c in C) { C[c] += (tg[c] - C[c]) * k; if (C[c] < .002) C[c] = 0; sum += C[c]; }
    E.fill(0); for (const c in C) if (C[c] > 0) { T.fill(0); CLIP[c](t, this); const w = C[c] / sum; for (let i = 0; i < E.length; i++) E[i] += T[i] * w; }
    const acts = this.act ? [this.act] : []; for (const a of acts) this.over[a] ??= 0; for (const a in this.over) { this.over[a] = damp(this.over[a], this.act === a ? 1 : 0, 7, dt); const w = sstep(0, 1, this.over[a]); if (w < .003) { if (this.act !== a) delete this.over[a]; continue; } T.fill(0); OVER[a].f(t, this); const full = a === 'dance' ? this.sitting ? 0 : 1 : 1; for (const i of OVER[a].mask) for (let c = 0; c < 3; c++) { const o = i * 3 + c; E[o] = lerp(E[o], T[o], w * full); } }
    // نظرة الرأس
    let ly = 0, lx = 0; if (this.look) { const dx = this.look.x - this.pos.x, dz = this.look.z - this.pos.z, dy = this.look.y - (this.pos.y + this.headY() - .1); let a = Math.atan2(dx, dz) - this.yaw; a = Math.atan2(Math.sin(a), Math.cos(a)); if (Math.abs(a) < 1.75) { ly = clamp(a, -1.15, 1.15); lx = clamp(-Math.atan2(dy, Math.hypot(dx, dz)), -.5, .5); } }
    this.lookY = damp(this.lookY, ly, 5, dt); this.lookX = damp(this.lookX, lx, 5, dt); E[B.neck * 3 + 1] += this.lookY * .35; E[B.head * 3 + 1] += this.lookY * .5; E[B.upperChest * 3 + 1] += this.lookY * .15; E[B.head * 3] += this.lookX * .7; E[B.neck * 3] += this.lookX * .3; E[B.spine * 3 + 2] += this.lean;
    // أوزان → رباعيات
    const q = this.q, wq = this.wq, wp = this.wp, bn = P.meta.bones, h2c = P.h2c;
    for (let i = 0; i < P.nb; i++) { const h = h2c[i], o = i * 4; if (h < 0) { q[o] = q[o + 1] = q[o + 2] = 0; q[o + 3] = 1; continue; } const x = E[h * 3] / 2, y = E[h * 3 + 1] / 2, z = E[h * 3 + 2] / 2, c1 = Math.cos(x), c2 = Math.cos(y), c3 = Math.cos(z), s1 = Math.sin(x), s2 = Math.sin(y), s3 = Math.sin(z); q[o] = s1 * c2 * c3 + c1 * s2 * s3; q[o + 1] = c1 * s2 * c3 - s1 * c2 * s3; q[o + 2] = c1 * c2 * s3 + s1 * s2 * c3; q[o + 3] = c1 * c2 * c3 - s1 * s2 * s3; }
    // تثبيت القدم على الأرض: ارتفاع الحوض من أطول رجل
    const ground = s => { const h = E[B[s + 'UpperLeg'] * 3], kn = E[B[s + 'LowerLeg'] * 3], f = E[B[s + 'Foot'] * 3], a = h, b = h + kn, c = b + f; const ay = -P.leg[0] * Math.cos(a) - P.leg[1] * Math.cos(b), A = P.ankle; const heel = ay - A * Math.cos(c) + .05 * Math.sin(c), toe = ay - A * Math.cos(c) - .13 * Math.sin(c); return Math.min(heel, toe); };
    const sitW = C.sit / sum, hipOff = P.bp[P.meta.hum.hips * 3 + 1] - P.bp[P.meta.hum.leftUpperLeg * 3 + 1]; let gy = -Math.min(ground('left'), ground('right')) + hipOff; if (C.run > .2) gy += Math.max(0, Math.sin(this.cycle * Math.PI * 4 + .9)) * .045 * C.run;
    const hy = lerp(gy, this.seatY / this.scale + .075 + hipOff, sitW);
    for (let i = 0; i < P.nb; i++) { const b = bn[i], p = b[0]; if (p < 0) { wq.set(q.subarray(i * 4, i * 4 + 4), i * 4); wp[i * 3] = b[1] + this.hx; wp[i * 3 + 1] = i === P.meta.hum.hips ? hy : b[2]; wp[i * 3 + 2] = b[3]; continue; } if (i === P.meta.hum.hips) { mQ(wq, p * 4, q, i * 4, wq, i * 4); wp[i * 3] = P.bp[i * 3]; wp[i * 3 + 1] = hy; wp[i * 3 + 2] = P.bp[i * 3 + 2]; continue; } mQ(wq, p * 4, q, i * 4, wq, i * 4); rot(wq, p * 4, b[1], b[2], b[3]); wp[i * 3] = wp[p * 3] + rv[0]; wp[i * 3 + 1] = wp[p * 3 + 1] + rv[1]; wp[i * 3 + 2] = wp[p * 3 + 2] + rv[2]; }
    if (springs && P.sj.length) this.sim(dt); else this.springInit = false;
    const bm = this.skel.boneMatrices, bp = P.bp; for (let i = 0; i < P.nb; i++) { const x = wq[i * 4], y = wq[i * 4 + 1], z = wq[i * 4 + 2], w = wq[i * 4 + 3], o = i * 16; const a = 1 - 2 * (y * y + z * z), b = 2 * (x * y + w * z), c = 2 * (x * z - w * y), d = 2 * (x * y - w * z), e = 1 - 2 * (x * x + z * z), f = 2 * (y * z + w * x), g = 2 * (x * z + w * y), h = 2 * (y * z - w * x), j = 1 - 2 * (x * x + y * y); bm[o] = a; bm[o + 1] = b; bm[o + 2] = c; bm[o + 3] = 0; bm[o + 4] = d; bm[o + 5] = e; bm[o + 6] = f; bm[o + 7] = 0; bm[o + 8] = g; bm[o + 9] = h; bm[o + 10] = j; bm[o + 11] = 0; const X = bp[i * 3], Y = bp[i * 3 + 1], Z = bp[i * 3 + 2]; bm[o + 12] = wp[i * 3] - (a * X + d * Y + g * Z); bm[o + 13] = wp[i * 3 + 1] - (b * X + e * Y + h * Z); bm[o + 14] = wp[i * 3 + 2] - (c * X + f * Y + j * Z); bm[o + 15] = 1; }
    this.skel.boneTexture.needsUpdate = true; this.root.rotation.y = this.yaw;
    // الوجه
    if (detail) { this.nextBlink -= dt; if (this.nextBlink < 0) { this.blink = .17; this.nextBlink = 1.6 + Math.random() * 4; } this.blink = Math.max(0, this.blink - dt); const bl = this.blink > 0 ? Math.sin(Math.PI * clamp(1 - this.blink / .17)) : 0; const w = this.mw, M = MORPHS; const mk = { joy: 0, fun: 0, wow: 0, sad: 0 }; mk[this.mood] = this.moodK; for (const n in mk) w[M[n]] = damp(w[M[n]], mk[n], 6, dt); const tk = this.talking; w[M.blink] = bl * (1 - w[M.joy]); const a = tk ? Math.max(0, Math.sin(t * 17) * .5 + Math.sin(t * 11.3) * .5) * tk : 0; w[M.A] = damp(w[M.A], a * .75, 24, dt); w[M.O] = damp(w[M.O], tk ? Math.max(0, Math.sin(t * 7.7)) * .35 * tk : 0, 20, dt); w[M.I] = damp(w[M.I], tk ? Math.max(0, Math.sin(t * 9.1 + 2)) * .35 * tk : 0, 20, dt); for (const m of [this.mFace, this.mEyes, this.out?.[1]]) if (m?.morphTargetInfluences) for (let i = 0; i < 8; i++) m.morphTargetInfluences[i] = w[i]; }
  }
  sim(dt) { const P = this.pack, wq = this.wq, wp = this.wp, cy = Math.cos(this.yaw), sy = Math.sin(this.yaw), sc = this.scale, { x: px, y: py, z: pz } = this.pos, cur = this.cur, prv = this.prv, bn = P.meta.bones;
    const toM = (a, o, r) => { const x = a[o] - px, z = a[o + 2] - pz; r[0] = (x * cy - z * sy) / sc; r[1] = (a[o + 1] - py) / sc; r[2] = (x * sy + z * cy) / sc; }, toW = (r, a, o) => { a[o] = px + (r[0] * cy + r[2] * sy) * sc; a[o + 1] = py + r[1] * sc; a[o + 2] = pz + (-r[0] * sy + r[2] * cy) * sc; };
    const col = P.meta.colliders.map(([n, cs]) => cs.map(c => { rot(wq, n * 4, c[0], c[1], c[2]); return [wp[n * 3] + rv[0], wp[n * 3 + 1] + rv[1], wp[n * 3 + 2] + rv[2], c[3]]; })); const c = [0, 0, 0], p = [0, 0, 0], n = [0, 0, 0], st = Math.min(1, dt * 60) / 60;
    const fw = this.wind || 0;
    for (let i = 0; i < P.nb; i++) { const b = bn[i], pa = b[0], s = P.sIdx[i]; if (pa < 0 || P.h2c[i] >= 0) continue; rot(wq, pa * 4, b[1], b[2], b[3]); const X = wp[i * 3] = wp[pa * 3] + rv[0], Y = wp[i * 3 + 1] = wp[pa * 3 + 1] + rv[1], Z = wp[i * 3 + 2] = wp[pa * 3 + 2] + rv[2]; mQ(wq, pa * 4, this.q, i * 4, wq, i * 4); if (s < 0) continue; const J = P.sj[s], o = s * 3; rot(wq, pa * 4, J.ax[0], J.ax[1], J.ax[2]); const rx = rv[0], ry = rv[1], rz = rv[2];
      if (!this.springInit) { n[0] = X + rx * J.L; n[1] = Y + ry * J.L; n[2] = Z + rz * J.L; toW(n, cur, o); toW(n, prv, o); continue; }
      toM(cur, o, c); toM(prv, o, p); const dr = 1 - J.dr, sf = J.st * st * 1.0; let d2 = Math.hypot(c[0] - X, c[1] - Y, c[2] - Z); if (d2 > J.L * 6) { c[0] = p[0] = X + rx * J.L; c[1] = p[1] = Y + ry * J.L; c[2] = p[2] = Z + rz * J.L; }
      const wv = fw * Math.sin(this.t * 3 + i) * .002; n[0] = c[0] + (c[0] - p[0]) * dr + rx * sf + wv; n[1] = c[1] + (c[1] - p[1]) * dr + ry * sf - J.gp * st; n[2] = c[2] + (c[2] - p[2]) * dr + rz * sf - fw * .0015;
      const nm = () => { const x = n[0] - X, y = n[1] - Y, z = n[2] - Z, l = J.L / (Math.hypot(x, y, z) || 1); n[0] = X + x * l; n[1] = Y + y * l; n[2] = Z + z * l; }; nm(); for (const g of J.cg) for (const k of col[g] || []) { const x = n[0] - k[0], y = n[1] - k[1], z = n[2] - k[2], R = k[3] + J.hr, d = Math.hypot(x, y, z); if (d < R && d > 1e-5) { const f = R / d; n[0] = k[0] + x * f; n[1] = k[1] + y * f; n[2] = k[2] + z * f; nm(); } }
      toW(c, prv, o); toW(n, cur, o); const tx = (n[0] - X) / J.L, ty = (n[1] - Y) / J.L, tz = (n[2] - Z) / J.L; q0[0] = ry * tz - rz * ty; q0[1] = rz * tx - rx * tz; q0[2] = rx * ty - ry * tx; q0[3] = 1 + rx * tx + ry * ty + rz * tz; const l = Math.hypot(q0[0], q0[1], q0[2], q0[3]) || 1; for (let k = 0; k < 4; k++) q0[k] /= l; const o4 = i * 4; const a = [wq[o4], wq[o4 + 1], wq[o4 + 2], wq[o4 + 3]]; mQ(q0, 0, a, 0, wq, o4); }
    this.springInit = true; }
}
