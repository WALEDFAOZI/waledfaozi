// VRM → حزمة خفيفة: أطلس واحد + هيكل واحد + مثلثات مبسّطة. لا يشتغل داخل اللعبة؛ فقط عند التجهيز.
import fs from 'fs'; import path from 'path'; import sharp from 'sharp';
import { MeshoptSimplifier } from 'meshoptimizer'; import { MaxRectsPacker } from 'maxrects-packer'; import { gzipSync } from 'fflate';
await MeshoptSimplifier.ready;
const SRC = process.argv[2], OUT = process.argv[3], LIST = (process.argv[4] || '').split(',').filter(Boolean);
const ATLAS = 2048;
const MORPH = ['Fcl_EYE_Close', 'Fcl_ALL_Joy', 'Fcl_ALL_Fun', 'Fcl_ALL_Surprised', 'Fcl_ALL_Sorrow', 'Fcl_MTH_A', 'Fcl_MTH_I', 'Fcl_MTH_O'];
const CT = { 5120: Int8Array, 5121: Uint8Array, 5122: Int16Array, 5123: Uint16Array, 5125: Uint32Array, 5126: Float32Array };
const NC = { SCALAR: 1, VEC2: 2, VEC3: 3, VEC4: 4, MAT4: 16 };
const cls = n => /EyeIris|EyeHighlight|FaceEyeline|FaceEyelash|FaceBrow/.test(n) ? 4 : /Face_00_SKIN|FaceMouth|EyeWhite/.test(n) ? 3 : /HairBack|Hair_00|HAIR/.test(n) ? 2 : /SKIN/.test(n) ? 0 : 1;
const layer = n => /EyeIris/.test(n) ? 0 : /EyeHighlight/.test(n) ? 1 : /Eyeline/.test(n) ? 2 : /Eyelash/.test(n) ? 3 : 4;
const texW = (n, c) => c === 4 ? 1.25 : /FaceMouth/.test(n) ? .3 : /EyeWhite/.test(n) ? .35 : c === 3 ? .7 : c === 2 ? .62 : c === 0 ? .42 : .8;

for (const id of LIST) await one(id);

async function one(id) {
  const b = fs.readFileSync(path.join(SRC, id + '.vrm')); const n = b.readUInt32LE(12);
  const J = JSON.parse(b.subarray(20, 20 + n).toString()), B0 = 28 + n, V = J.extensions.VRM;
  const acc = i => { const a = J.accessors[i], c = NC[a.type], T = CT[a.componentType], len = a.count * c;
    if (a.bufferView == null) return applySparse(a, new T(len), c);
    const v = J.bufferViews[a.bufferView], off = B0 + (v.byteOffset || 0) + (a.byteOffset || 0), es = c * T.BYTES_PER_ELEMENT, st = v.byteStride || es;
    const out = new T(len), dv = b.buffer.slice(b.byteOffset + off, b.byteOffset + off + (a.count - 1) * st + es);
    if (st === es) out.set(new T(dv)); else for (let k = 0; k < a.count; k++) out.set(new T(dv.slice(k * st, k * st + es)), k * c);
    return applySparse(a, out, c); };
  const applySparse = (a, out, c) => { if (!a.sparse) return out; const s = a.sparse; const g = (bv, bo, T, cnt) => { const v = J.bufferViews[bv], o = b.byteOffset + B0 + (v.byteOffset || 0) + (bo || 0); return new T(b.buffer.slice(o, o + cnt * T.BYTES_PER_ELEMENT)); };
    const I = g(s.indices.bufferView, s.indices.byteOffset, CT[s.indices.componentType], s.count), D = g(s.values.bufferView, s.values.byteOffset, CT[a.componentType], s.count * c);
    for (let k = 0; k < s.count; k++) for (let m = 0; m < c; m++) out[I[k] * c + m] = D[k * c + m]; return out; };
  const images = {}; const image = async k => images[k] ??= await (async () => { const v = J.bufferViews[J.images[k].bufferView]; const r = await sharp(b.subarray(B0 + (v.byteOffset || 0), B0 + (v.byteOffset || 0) + v.byteLength)).ensureAlpha().raw().toBuffer({ resolveWithObject: true }); return { w: r.info.width, h: r.info.height, d: r.data }; })();
  // ── الهيكل ──
  const par = new Int32Array(J.nodes.length).fill(-1); J.nodes.forEach((d, i) => (d.children || []).forEach(c => par[c] = i));
  const hum = {}; V.humanoid.humanBones.forEach(h => hum[h.bone] = h.node);
  const keep = new Set(Object.entries(hum).filter(([k]) => !/Eye$/.test(k)).map(([, v]) => v)); const springs = [];
  const chain = i => [i, ...(J.nodes[i].children || []).flatMap(chain)];
  V.secondaryAnimation.boneGroups.forEach(g => { if (/Bust|UpperArm|LowerArm|Sleeve/i.test(g.comment || '') || !g.bones.length) return;
    g.bones.forEach(r => { const c = chain(r); c.forEach(x => keep.add(x)); springs.push({ r, kind: g.comment, st: g.stiffiness, dr: g.dragForce, gp: g.gravityPower, hr: g.hitRadius, cg: g.colliderGroups }); }); });
  for (const k of [...keep]) { let p = par[k]; while (p >= 0 && !keep.has(p)) p = par[p]; }
  const world = i => { let x = 0, y = 0, z = 0; for (let k = i; k >= 0; k = par[k]) { const t = J.nodes[k].translation || [0, 0, 0]; x += t[0]; y += t[1]; z += t[2]; } return [-x, y, -z]; };
  const nodes = [...keep].sort((a, c) => depth(a) - depth(c) || a - c); function depth(i) { let d = 0; while (par[i] >= 0) { i = par[i]; d++; } return d; }
  const nid = new Map(nodes.map((v, i) => [v, i])); const up = i => { while (i >= 0 && !nid.has(i)) i = par[i]; return i < 0 ? 0 : nid.get(i); };
  const bones = nodes.map(i => { const p = par[i] < 0 ? -1 : (() => { let k = par[i]; while (k >= 0 && !nid.has(k)) k = par[k]; return k < 0 ? -1 : nid.get(k); })(); const w = world(i), pw = p < 0 ? [0, 0, 0] : world(nodes[p]); return [p, ...w.map((x, k) => +(x - pw[k]).toFixed(5))]; });
  const hmap = {}; for (const k in hum) if (nid.has(hum[k])) hmap[k] = nid.get(hum[k]);
  const colliders = V.secondaryAnimation.colliderGroups.map(g => [up(g.node), g.colliders.map(c => [-c.offset.x, c.offset.y, c.offset.z * (1), c.radius].map(x => +x.toFixed(4)))]); // VRM0: إزاحة بمحور Unity (z معكوس) ثم دوران 180°
  // ── الأوجه ──
  const P = []; // {mat, verts:{pos,nrm,uv,j,w}, idx, morph}
  for (const nd of J.nodes) { if (nd.mesh == null) continue; const me = J.meshes[nd.mesh], sk = J.skins[nd.skin]; const names = me.extras?.targetNames || me.primitives[0].extras?.targetNames || [];
    for (const p of me.primitives) { const a = p.attributes; P.push({ mat: p.material, name: J.materials[p.material].name, pos: acc(a.POSITION), nrm: acc(a.NORMAL), uv: acc(a.TEXCOORD_0), j: acc(a.JOINTS_0), w: acc(a.WEIGHTS_0), wt: J.accessors[a.WEIGHTS_0].componentType, idx: acc(p.indices), sk: sk.joints, tg: (p.targets || []).map((t, i) => [names[i], t]) }); } }
  // ── جزر الـUV لكل خامة ──
  const rects = []; const packer = { scale: 1 };
  for (const p of P) {
    const ti = J.materials[p.mat].pbrMetallicRoughness?.baseColorTexture?.index ?? V.materialProperties[p.mat].textureProperties._MainTex; p.img = await image(J.textures[ti].source); p.c = cls(p.name); p.l = layer(p.name);
    const { w, h, d } = p.img, al = (u, v) => d[(Math.min(h - 1, Math.max(0, (v - Math.floor(v)) * h | 0)) * w + Math.min(w - 1, Math.max(0, (u - Math.floor(u)) * w | 0))) * 4 + 3];
    const th = p.c === 4 ? 6 : 110, out = [];
    for (let t = 0; t < p.idx.length; t += 3) { const [A, B, C] = [p.idx[t], p.idx[t + 1], p.idx[t + 2]]; let ok = false;
      for (let i = 0; i <= 6 && !ok; i++) for (let k = 0; k <= 6 - i; k++) { const x = i / 6, y = k / 6, z = 1 - x - y; if (al(p.uv[A * 2] * x + p.uv[B * 2] * y + p.uv[C * 2] * z, p.uv[A * 2 + 1] * x + p.uv[B * 2 + 1] * y + p.uv[C * 2 + 1] * z) > th) { ok = true; break; } }
      if (ok) out.push(A, B, C); }
    p.tri = out; const uf = new Int32Array(p.uv.length / 2).map((_, i) => i); const f = i => { while (uf[i] !== i) i = uf[i] = uf[uf[i]]; return i; };
    for (let t = 0; t < out.length; t += 3) { uf[f(out[t])] = f(out[t + 1]); uf[f(out[t + 1])] = f(out[t + 2]); }
    let isl = new Map(); for (const i of new Set(out)) { const r = f(i); let o = isl.get(r); if (!o) isl.set(r, o = { a: 1e9, b: 1e9, c: -1e9, d: -1e9, v: [] }); const x = p.uv[i * 2] * w, y = p.uv[i * 2 + 1] * h; o.a = Math.min(o.a, x); o.b = Math.min(o.b, y); o.c = Math.max(o.c, x); o.d = Math.max(o.d, y); o.v.push(i); }
    isl = [...isl.values()]; for (let ch = true; ch;) { ch = false; for (let i = 0; i < isl.length; i++) for (let k = i + 1; k < isl.length; k++) { const A = isl[i], B = isl[k]; if (A.a <= B.c + 3 && B.a <= A.c + 3 && A.b <= B.d + 3 && B.b <= A.d + 3) { A.a = Math.min(A.a, B.a); A.b = Math.min(A.b, B.b); A.c = Math.max(A.c, B.c); A.d = Math.max(A.d, B.d); A.v = A.v.concat(B.v); isl.splice(k, 1); k--; ch = true; } } }
    isl.forEach(o => rects.push({ ...o, p, s: texW(p.name, p.c) }));
  }
  // خامات تشترك بنفس الصورة والمستطيل تُدمج (الأطلس لا يكررها)
  const uniq = []; for (const r of rects) { const q = uniq.find(q => q.p.img === r.p.img && Math.abs(q.a - r.a) < 2 && Math.abs(q.b - r.b) < 2 && Math.abs(q.c - r.c) < 2 && Math.abs(q.d - r.d) < 2); if (q) r.same = q; else uniq.push(r); }
  const PAD = 5; let lo = .2, hi = 2.2, best = null;
  for (let it = 0; it < 14; it++) { const g = (lo + hi) / 2, pk = new MaxRectsPacker(ATLAS, ATLAS, 0, { smart: false, pot: false, square: false, allowRotation: false }); const its = uniq.map(r => { const s = Math.min(r.s * g, r.p.c === 4 ? 1.5 : 1.0); return { width: Math.ceil((r.c - r.a) * s) + PAD * 2, height: Math.ceil((r.d - r.b) * s) + PAD * 2, r, sc: s }; });
    if (its.some(i => i.width > ATLAS || i.height > ATLAS)) { hi = g; continue; } pk.addArray(its); if (pk.bins.length === 1) { best = pk.bins[0].rects; packer.scale = g; lo = g; } else hi = g; }
  const col = Buffer.alloc(ATLAS * ATLAS * 3), alp = Buffer.alloc(ATLAS * ATLAS), has = new Uint8Array(ATLAS * ATLAS);
  for (const q of best) { const r = q.r, { w, h, d } = r.p.img; r.q = q;
    for (let y = 0; y < q.height; y++) for (let x = 0; x < q.width; x++) { const fx = r.a + (x - PAD + .5) / q.sc - .5, fy = r.b + (y - PAD + .5) / q.sc - .5; let R = 0, G = 0, Bl = 0, A = 0, W = 0; const k = Math.max(1, Math.round(1 / q.sc));
      for (let sy = 0; sy < k; sy++) for (let sx = 0; sx < k; sx++) { const ux = fx + (sx - (k - 1) / 2) / (k * q.sc), uy = fy + (sy - (k - 1) / 2) / (k * q.sc); const x0 = Math.floor(ux), y0 = Math.floor(uy), tx = ux - x0, ty = uy - y0;
        for (let c = 0; c < 4; c++) { const px = Math.min(w - 1, Math.max(0, x0 + (c & 1))), py = Math.min(h - 1, Math.max(0, y0 + (c >> 1))), ww = ((c & 1) ? tx : 1 - tx) * ((c >> 1) ? ty : 1 - ty), o = (py * w + px) * 4, a = d[o + 3]; W += ww; A += a * ww; const wa = ww * (a + .02); R += d[o] * wa; G += d[o + 1] * wa; Bl += d[o + 2] * wa; } }
      const o = (q.y + y) * ATLAS + q.x + x, wa = A + .02 * W; A /= W; alp[o] = Math.round(A); col[o * 3] = Math.min(255, R / wa); col[o * 3 + 1] = Math.min(255, G / wa); col[o * 3 + 2] = Math.min(255, Bl / wa); if (A > 8) has[o] = 1; } }
  // ما خارج مثلثات الـUV خلفية بيضاء في الأصل؛ نستبدلها بامتداد أقرب لون حتى لا تظهر نقاط على الدرزات
  const msk = new Uint8Array(ATLAS * ATLAS); for (const r of rects) { const rr = r.same || r, q = rr.q, vs = new Set(r.v), p = r.p; const X = v => q.x + PAD + (p.uv[v * 2] * p.img.w - rr.a) * q.sc, Y = v => q.y + PAD + (p.uv[v * 2 + 1] * p.img.h - rr.b) * q.sc;
    for (let t = 0; t < p.tri.length; t += 3) { if (!vs.has(p.tri[t])) continue; const P3 = [0, 1, 2].map(k => [X(p.tri[t + k]), Y(p.tri[t + k])]); const [A, B, C] = P3, ar = (B[0] - A[0]) * (C[1] - A[1]) - (B[1] - A[1]) * (C[0] - A[0]), sg = ar < 0 ? -1 : 1; const x0 = Math.max(0, Math.floor(Math.min(A[0], B[0], C[0]) - 1)), x1 = Math.min(ATLAS - 1, Math.ceil(Math.max(A[0], B[0], C[0]) + 1)), y0 = Math.max(0, Math.floor(Math.min(A[1], B[1], C[1]) - 1)), y1 = Math.min(ATLAS - 1, Math.ceil(Math.max(A[1], B[1], C[1]) + 1));
      const E = [[A, B], [B, C], [C, A]].map(([a, b]) => { const l = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1; return [-(b[1] - a[1]) / l * sg, (b[0] - a[0]) / l * sg, a[0], a[1]]; }); for (let y = y0; y <= y1; y++) for (let x = x0; x <= x1; x++) { const cx = x + .5, cy = y + .5; if (E.every(e => (cx - e[2]) * e[0] + (cy - e[3]) * e[1] > -.35)) msk[y * ATLAS + x] = 1; } } }
  { let c = []; const m2 = msk.slice(); for (let i = 0; i < m2.length; i++) if (m2[i]) c.push(i); for (let it = 0; it < 8; it++) { const nx = []; for (const i of c) { const x = i % ATLAS, y = i / ATLAS | 0; for (const [dx, dy] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) { const k = (y + dy) * ATLAS + x + dx; if (x + dx < 0 || y + dy < 0 || x + dx >= ATLAS || y + dy >= ATLAS || m2[k]) continue; m2[k] = 1; alp[k] = alp[i]; nx.push(k); } } c = nx; } for (let i = 0; i < msk.length; i++) { if (!msk[i]) has[i] = 0; if (!m2[i]) alp[i] = 0; } }
  // تمديد اللون خارج الحواف الشفافة حتى لا تظهر هالة سوداء
  let cur = []; for (let i = 0; i < has.length; i++) if (has[i]) { const x = i % ATLAS, y = i / ATLAS | 0; if ((x && !has[i - 1]) || (x < ATLAS - 1 && !has[i + 1]) || (y && !has[i - ATLAS]) || (y < ATLAS - 1 && !has[i + ATLAS])) cur.push(i); }
  while (cur.length) { const nx = []; for (const i of cur) { const x = i % ATLAS, y = i / ATLAS | 0; for (const [dx, dy] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) { const X = x + dx, Y = y + dy; if (X < 0 || Y < 0 || X >= ATLAS || Y >= ATLAS) continue; const k = Y * ATLAS + X; if (has[k]) continue; has[k] = 1; col[k * 3] = col[i * 3]; col[k * 3 + 1] = col[i * 3 + 1]; col[k * 3 + 2] = col[i * 3 + 2]; nx.push(k); } } cur = nx; }
  await sharp(col, { raw: { width: ATLAS, height: ATLAS, channels: 3 } }).webp({ quality: 80, effort: 6, smartSubsample: true }).toFile(path.join(OUT, `c${id}.webp`));
  await sharp(alp, { raw: { width: ATLAS, height: ATLAS, channels: 1 } }).webp({ quality: 70, effort: 6 }).toFile(path.join(OUT, `c${id}a.webp`));
  // ── تجميع الشبكات: main (جسم/ملابس/شعر) ، face (يتحرك) ، eyes (شفاف بالترتيب) ──
  const M = { main: mk(), face: mk(), eyes: mk() }; function mk() { return { pos: [], nrm: [], uv: [], j: [], w: [], c: [], idx: [], mt: MORPH.map(() => []) }; }
  const order = [...rects.keys()].sort((a, c) => rects[a].p.c === 4 && rects[c].p.c === 4 ? rects[a].p.l - rects[c].p.l : 0); const done = new Map();
  for (const p of [...new Set(order.map(i => rects[i].p))]) {
    const m = p.c === 4 ? M.eyes : p.c === 3 ? M.face : M.main; const ruv = new Map(); for (const r of rects) if (r.p === p) for (const v of r.v) ruv.set(v, r);
    const mt = m === M.main ? [] : MORPH.map(nm => { const t = p.tg.find(t => t[0] === nm); return t && t[1].POSITION != null ? acc(t[1].POSITION) : null; });
    const rm = new Map(); const ws = p.wt === 5126 ? 1 : p.wt === 5121 ? 1 / 255 : 1 / 65535;
    for (const v of p.tri) { let k = rm.get(v); if (k == null) { k = m.pos.length / 3; rm.set(v, k); const r = ruv.get(v), q = (r.same || r).q, rr = r.same || r;
        m.pos.push(-p.pos[v * 3], p.pos[v * 3 + 1], -p.pos[v * 3 + 2]); m.nrm.push(-p.nrm[v * 3], p.nrm[v * 3 + 1], -p.nrm[v * 3 + 2]);
        m.uv.push((q.x + PAD + (p.uv[v * 2] * p.img.w - rr.a) * q.sc) / ATLAS, (q.y + PAD + (p.uv[v * 2 + 1] * p.img.h - rr.b) * q.sc) / ATLAS);
        const jw = new Map(); for (let c = 0; c < 4; c++) { const ww = p.w[v * 4 + c] * ws; if (ww > 0) { const jj = up(p.sk[p.j[v * 4 + c]]); jw.set(jj, (jw.get(jj) || 0) + ww); } } const l = [...jw].sort((a, c) => c[1] - a[1]).slice(0, 4), s = l.reduce((a, x) => a + x[1], 0) || 1; while (l.length < 4) l.push([0, 0]);
        m.j.push(...l.map(x => x[0])); let wi = l.map(x => Math.round(x[1] / s * 255)); wi[0] += 255 - wi.reduce((a, x) => a + x, 0); m.w.push(...wi); m.c.push(p.c === 3 ? 3 : p.c);
        if (m !== M.main) MORPH.forEach((_, i) => { const t = mt[i]; m.mt[i].push(...(t ? [-t[v * 3], t[v * 3 + 1], -t[v * 3 + 2]] : [0, 0, 0])); }); }
      m.idx.push(k); } }
  // تبسيط الجسم
  const before = M.main.idx.length / 3; { const m = M.main, nv = m.pos.length / 3, at = new Float32Array(nv * 8); for (let i = 0; i < nv; i++) { at.set([m.nrm[i * 3], m.nrm[i * 3 + 1], m.nrm[i * 3 + 2], m.uv[i * 2] * 8, m.uv[i * 2 + 1] * 8, m.w[i * 4] / 255, m.j[i * 4] / 40, m.c[i]], i * 8); }
    const tgt = Math.min(m.idx.length, 3 * Math.max(15000, Math.min(19000, before * .55 | 0))); const [ix] = MeshoptSimplifier.simplifyWithAttributes(new Uint32Array(m.idx), new Float32Array(m.pos), 3, at, 8, [.35, .35, .35, 1, 1, .3, .3, 1], null, tgt, .02, []); m.idx = [...ix]; compact(m); }
  function compact(m) { const rm = new Map(), o = { pos: [], nrm: [], uv: [], j: [], w: [], c: [] }; m.idx = m.idx.map(v => { let k = rm.get(v); if (k == null) { k = rm.size; rm.set(v, k); for (const [q, c] of [['pos', 3], ['nrm', 3], ['uv', 2], ['j', 4], ['w', 4], ['c', 1]]) for (let i = 0; i < c; i++) o[q].push(m[q][v * c + i]); } return k; }); Object.assign(m, o); }
  // إخراج: كل حقل بفروقات متتابعة ثم gzip
  const chunks = [], meta = { id, bones, hum: hmap, springs: springs.map(s => [nid.get(s.r), s.kind, +s.st.toFixed(3), +s.dr.toFixed(3), +s.gp.toFixed(3), +s.hr.toFixed(4), s.cg]), colliders, mesh: {}, credit: `${V.meta.title} — ${V.meta.author}` };
  const put = (arr, comps, bits) => { const nn = arr.length / comps, by = bits / 8, o = new Uint8Array(arr.length * by); let p = 0; for (let c = 0; c < comps; c++) { let pv = 0; for (let i = 0; i < nn; i++) { const v = arr[i * comps + c]; let dlt = (v - pv) & (bits === 16 ? 65535 : 255); pv = v; if (bits === 16) { const s = (dlt << 16) >> 16, z = ((s << 1) ^ (s >> 31)) & 65535; o[p + i] = z & 255; o[p + i + nn] = z >> 8; } else { const s = (dlt << 24) >> 24; o[p + i] = ((s << 1) ^ (s >> 31)) & 255; } } p += nn * by; } chunks.push(o); };
  for (const k in M) { const m = M[k], nv = m.pos.length / 3; let lo = [1e9, 1e9, 1e9], hi = [-1e9, -1e9, -1e9]; for (let i = 0; i < nv; i++) for (let c = 0; c < 3; c++) { lo[c] = Math.min(lo[c], m.pos[i * 3 + c]); hi[c] = Math.max(hi[c], m.pos[i * 3 + c]); } const sc = Math.max(hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2]);
    if (nv > 65535) throw Error('too many verts'); const sm = new Map(); for (let i = 0; i < nv; i++) { const key = [0, 1, 2].map(c => Math.round(m.pos[i * 3 + c] * 5000)).join(); let o = sm.get(key); if (!o) sm.set(key, o = [0, 0, 0]); for (let c = 0; c < 3; c++) o[c] += m.nrm[i * 3 + c]; m.key ??= []; m.key[i] = key; }
    const oct = (x, y, z) => { const s = Math.abs(x) + Math.abs(y) + Math.abs(z) || 1; x /= s; y /= s; z /= s; if (z < 0) { const X = (1 - Math.abs(y)) * (x < 0 ? -1 : 1), Y = (1 - Math.abs(x)) * (y < 0 ? -1 : 1); x = X; y = Y; } return [Math.round(x * 127), Math.round(y * 127)]; };
    const nr = [], ns = []; for (let i = 0; i < nv; i++) { nr.push(...oct(m.nrm[i * 3], m.nrm[i * 3 + 1], m.nrm[i * 3 + 2])); ns.push(...oct(...sm.get(m.key[i]))); }
    put(m.pos.map((v, i) => Math.round((v - lo[i % 3]) / sc * 65535)), 3, 16); put(nr, 2, 8); put(ns, 2, 8); put(m.uv.map(v => Math.round(v * 65535)), 2, 16); put(m.j, 4, 8); put(m.w, 4, 8); put(m.c, 1, 8); put(m.idx, 1, 16);
    let ms = 0; if (k !== 'main') { m.mt.forEach(t => t.forEach(v => ms = Math.max(ms, Math.abs(v)))); m.mt.forEach(t => put(t.map(v => Math.round(v / ms * 32767)), 3, 16)); }
    meta.mesh[k] = { nv, ni: m.idx.length, lo, sc, ms, mt: k === 'main' ? 0 : MORPH.length }; }
  const js = Buffer.from(JSON.stringify(meta)), hd = Buffer.alloc(4); hd.writeUInt32LE(js.length); const raw = Buffer.concat([hd, js, ...chunks]); const gz = gzipSync(raw, { level: 9 }); fs.writeFileSync(path.join(OUT, `c${id}.bin`), gz);
  const sz = f => (fs.statSync(path.join(OUT, f)).size / 1024 | 0) + 'KB';
  console.log(id, 'tris', before, '→', M.main.idx.length / 3, 'face', M.face.idx.length / 3, 'eyes', M.eyes.idx.length / 3, 'bones', bones.length, 'springs', springs.length, [...new Set(springs.map(s => s.kind))].join('/'), 'atlas×' + packer.scale.toFixed(2), sz(`c${id}.bin`), sz(`c${id}.webp`), sz(`c${id}a.webp`), 'h', (M.face.pos.reduce((a, v, i) => i % 3 === 1 ? Math.max(a, v) : a, 0)).toFixed(2));
}
