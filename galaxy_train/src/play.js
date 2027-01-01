// أنشطة اليد داخل القصة: صبّ القهوة، وصل النجوم، درس البيانو، الرقص على الإيقاع، والتصوير
// كلها تُرسم على لوحة واحدة فوق المشهد، ولا خسارة في أي منها
import { clamp, lerp, damp, sstep, rng } from './util.js';
const TAU = Math.PI * 2, GOLD = '#ffd98a', CREAM = '#fff3d8';
export const KEYS = [74, 76, 78, 81, 83, 85, 86];
export const SKY = {
  // الحوت: خط واحد من الذيل إلى الرأس ثم يعود من البطن
  whale: { n: 'الحوت', p: [[-.92, -.42], [-.70, -.16], [-.95, .12], [-.66, -.10], [-.25, -.34], [.28, -.40], [.74, -.20], [.90, .08], [.60, .30], [.10, .36], [-.34, .16], [-.66, -.10]] },
  train: { n: 'القطار', p: [[-.95, .30], [-.95, -.18], [-.38, -.18], [-.38, .30], [-.28, .30], [-.28, -.18], [.28, -.18], [.28, .30], [.38, .30], [.38, -.42], [.62, -.42], [.62, -.10], [.95, -.02], [.95, .30], [.38, .30]] },
  // نجمتك خماسية بزاوية عنيدة، ونجمة لمار ثمانية كاملة، ونجمة أحمد مائلة رسمتها يد لا تعرف
  mine: { n: 'نجمتك', p: [[0, -.92], [.24, -.28], [.94, -.34], [.36, .12], [.62, .80], [0, .40], [-.56, .78], [-.36, .12], [-.90, -.24], [-.22, -.28], [0, -.92]] },
  lamar: { n: 'لمار', p: [[0, -.95], [.20, -.24], [.68, -.68], [.24, -.20], [.95, 0], [.24, .20], [.68, .68], [.20, .24], [0, .95], [-.20, .24], [-.68, .68], [-.24, .20], [-.95, 0], [-.24, -.20], [-.68, -.68], [-.20, -.24], [0, -.95]] },
  madghoot: { n: 'مضغوط', p: [[0, -.9], [.26, -.3], [.9, -.28], [.4, .14], [.58, .8], [0, .42], [-.58, .8], [-.4, .14], [-.9, -.28], [-.26, -.3], [0, -.9]] },
  ahmad: { n: 'أحمد', p: [[.18, -.88], [.30, -.22], [.90, -.10], [.40, .22], [.44, .86], [-.04, .46], [-.66, .64], [-.34, .06], [-.72, -.50], [-.12, -.32], [.18, -.88]] },
  two: { n: 'اثنان على مقعد', p: [[-.55, .55], [-.55, .02], [-.40, -.30], [-.22, -.02], [-.20, .22], [.14, .22], [.16, -.06], [.32, -.38], [.50, -.04], [.52, .55]] },
};
export function makePlay({ G, $, A }) {
  const box = $('mg'), cv = $('mgC'), x = cv.getContext('2d'), M = { on: 0, x: 0, y: 0, d: 0, tap: 0, key: -1 }; let W = 1, H = 1, S = 1; G.mg = M;
  const size = () => { const w = innerWidth, h = innerHeight, r = Math.min(2, devicePixelRatio || 1); if (w !== W || h !== H || S !== r || cv.width !== (w * r | 0)) { W = w; H = h; S = r; cv.width = w * r | 0; cv.height = h * r | 0; } x.setTransform(S, 0, 0, S, 0, 0); x.clearRect(0, 0, W, H); };
  const pos = e => { M.x = e.clientX; M.y = e.clientY; };
  cv.addEventListener('pointerdown', e => { e.stopPropagation(); pos(e); M.d = 1; M.tap = 1; try { cv.setPointerCapture(e.pointerId); } catch { } }); cv.addEventListener('pointermove', pos); for (const n of ['pointerup', 'pointercancel']) cv.addEventListener(n, () => { M.d = 0; });
  addEventListener('keydown', e => { if (!M.on || e.repeat) return; if (e.code === 'Space' || e.code === 'Enter') { M.d = 1; M.tap = 1; M.kb = 1; } const k = /^Digit([1-7])$/.exec(e.code); if (k) M.key = k[1] - 1; }); addEventListener('keyup', e => { if (e.code === 'Space' || e.code === 'Enter') { M.d = 0; M.kb = 0; } });
  // غلاف عام: يفتح اللوحة، ينادي الرسم كل إطار حتى يُعيد قيمة، ثم يغلق
  function* run(type, title, hint, f, cls = '') { M.on = 1; M.type = type; M.d = M.tap = M.kb = M.skip = 0; M.key = -1; M.sol = null; const lk = G.lock; G.lock = true; box.className = 'on ' + cls; $('mgT').textContent = title || ''; $('mgH').textContent = hint || ''; let t = 0, r; yield dt => { t += dt; size(); r = M.skip ? 0 : f(t, dt); M.tap = 0; M.key = -1; return r != null; }; M.on = 0; M.type = null; box.className = ''; yield .45; G.lock = lk; return r; }
  const hint = s => { if ($('mgH').textContent !== s) $('mgH').textContent = s; };
  const glow = (c, b) => { x.shadowColor = c; x.shadowBlur = b; }, flat = () => { x.shadowBlur = 0; };
  const star = (px, py, r, a = 1, c = CREAM) => { const g = x.createRadialGradient(px, py, 0, px, py, r * 4); g.addColorStop(0, c); g.addColorStop(.18, c + 'aa'); g.addColorStop(1, c + '00'); x.globalAlpha = a; x.fillStyle = g; x.beginPath(); x.arc(px, py, r * 4, 0, TAU); x.fill(); x.fillStyle = '#fff'; x.beginPath(); for (let i = 0; i < 8; i++) { const k = i % 2 ? r * .34 : r * 1.5, b = i * TAU / 8; x.lineTo(px + Math.cos(b) * k, py + Math.sin(b) * k); } x.fill(); x.globalAlpha = 1; };

  // ── الصبّ: اضغط مطولًا، وارفع يدك عند الخط ──
  const DR = { coffee: ['#2b130b', '#6b3a1c', '#d9a066'], gold: ['#8a5a10', '#e0a030', '#fff3bf'], tea: ['#7a2c0c', '#c8641e', '#ffb35c'] };
  function* pour({ title, line = .7, kind = 'coffee' }) {
    let l = 0, sp = 0, end = 0, was = 0, gr = 0; const C = DR[kind]; const D = [];
    const q = yield* run('pour', title, 'اضغط مطولًا لتصبّ.. وارفع يدك عند الخط', (t, dt) => {
      M.sol = () => { M.d = !end && l < line - .012 ? 1 : 0; }; const on = M.d && !end && t > .35; sp = damp(sp, on ? 1 : 0, 9, dt); l = Math.min(1.03, l + sp * dt * .27); if (on) { was = 1; if ((gr -= dt) < 0) { gr = .055; A()?.pour(l); } if (l >= 1.03) end = .001; } else if (was && sp < .06 && !end) end = .001; if (end) end += dt;
      const s = Math.min(W * .56, H * .40, 330), cx = W / 2, by = H * .5 + s * .46, h = s * .78, wT = s * .5, wB = s * .33, wa = k => lerp(wB, wT, Math.pow(k, .62)), y = k => by - h * k;
      // الصحن
      x.save(); glow('rgba(0,0,0,.55)', 40); x.shadowOffsetY = 18; let g = x.createLinearGradient(cx - s * .8, 0, cx + s * .8, 0); g.addColorStop(0, '#b9b4c6'); g.addColorStop(.35, '#fffaf0'); g.addColorStop(1, '#8f8aa6'); x.fillStyle = g; x.beginPath(); x.ellipse(cx, by + s * .06, s * .80, s * .13, 0, 0, TAU); x.fill(); x.restore(); x.strokeStyle = '#d9a94f'; x.lineWidth = 2; x.beginPath(); x.ellipse(cx, by + s * .055, s * .74, s * .112, 0, 0, TAU); x.stroke();
      // المقبض
      x.strokeStyle = '#e9e2ee'; x.lineWidth = s * .062; x.lineCap = 'round'; x.beginPath(); x.moveTo(cx + wa(.82) - 3, y(.84)); x.bezierCurveTo(cx + wT + s * .30, y(.92), cx + wT + s * .26, y(.30), cx + wa(.30) - 4, y(.26)); x.stroke(); x.strokeStyle = 'rgba(120,112,150,.4)'; x.lineWidth = s * .014; x.stroke();
      const cup = () => { x.beginPath(); x.moveTo(cx - wT, y(1)); x.bezierCurveTo(cx - wT, y(.45), cx - wB * 1.18, y(.08), cx - wB * .8, y(0)); x.quadraticCurveTo(cx, y(-.06), cx + wB * .8, y(0)); x.bezierCurveTo(cx + wB * 1.18, y(.08), cx + wT, y(.45), cx + wT, y(1)); x.closePath(); };
      cup(); g = x.createLinearGradient(cx - wT, 0, cx + wT, 0); g.addColorStop(0, '#cfc8da'); g.addColorStop(.3, '#fffdf7'); g.addColorStop(.62, '#f2ebe6'); g.addColorStop(1, '#a39cb8'); x.fillStyle = g; x.fill();
      // نافذة زجاجية يظهر خلفها السائل
      x.save(); cup(); x.clip(); const iy = y(l * .86 + .05), sx = .84; x.beginPath(); x.moveTo(cx - wT * sx, y(.93)); x.bezierCurveTo(cx - wT * sx, y(.45), cx - wB * sx, y(.12), cx - wB * .58, y(.05)); x.quadraticCurveTo(cx, y(.01), cx + wB * .58, y(.05)); x.bezierCurveTo(cx + wB * sx, y(.12), cx + wT * sx, y(.45), cx + wT * sx, y(.93)); x.closePath(); x.save(); x.clip(); x.fillStyle = 'rgba(28,24,52,.92)'; x.fillRect(0, 0, W, H); if (l > .002) { g = x.createLinearGradient(0, iy, 0, by); g.addColorStop(0, C[1]); g.addColorStop(.25, C[0]); g.addColorStop(1, '#140805'); x.fillStyle = g; x.beginPath(); x.moveTo(cx - wT, by + 9); for (let i = 0; i <= 24; i++) { const u = i / 24, px = cx - wT + u * wT * 2; x.lineTo(px, iy + Math.sin(u * 9 + t * 5) * (1.2 + 3.4 * sp) + Math.sin(u * 21 - t * 8) * 1.6 * sp); } x.lineTo(cx + wT, by + 9); x.fill(); x.strokeStyle = C[2]; x.lineWidth = 3.5; x.globalAlpha = .85; x.beginPath(); for (let i = 0; i <= 24; i++) { const u = i / 24, px = cx - wT + u * wT * 2, py = iy + Math.sin(u * 9 + t * 5) * (1.2 + 3.4 * sp) + Math.sin(u * 21 - t * 8) * 1.6 * sp; i ? x.lineTo(px, py) : x.moveTo(px, py); } x.stroke(); x.globalAlpha = 1; }
      // الانسكاب
      if (sp > .02) { const w = s * .022 * sp; g = x.createLinearGradient(cx - w, 0, cx + w, 0); g.addColorStop(0, C[0]); g.addColorStop(.5, C[2]); g.addColorStop(1, C[0]); x.fillStyle = g; x.fillRect(cx - w, 0, w * 2, iy); } x.restore(); g = x.createLinearGradient(cx - wT * .8, 0, cx - wT * .4, 0); g.addColorStop(0, 'rgba(255,255,255,0)'); g.addColorStop(.5, 'rgba(255,255,255,.34)'); g.addColorStop(1, 'rgba(255,255,255,0)'); x.fillStyle = g; x.fillRect(cx - wT * .8, y(.9), wT * .4, h * .74); x.restore();
      if (sp > .02) { const w = s * .020 * sp; g = x.createLinearGradient(cx - w, 0, cx + w, 0); g.addColorStop(0, C[0]); g.addColorStop(.5, C[2]); g.addColorStop(1, C[0]); x.fillStyle = g; x.beginPath(); x.moveTo(cx - w * 1.5, -5); x.quadraticCurveTo(cx - w * .8, y(1) * .5, cx - w, y(1) + 2); x.lineTo(cx + w, y(1) + 2); x.quadraticCurveTo(cx + w * .8, y(1) * .5, cx + w * 1.5, -5); x.fill(); }
      x.strokeStyle = '#e0b45c'; x.lineWidth = 3; x.beginPath(); x.moveTo(cx - wT, y(1)); x.lineTo(cx + wT, y(1)); x.stroke();
      // الخط المطلوب
      const ly = y(line * .86 + .05), lw = wa(line * .86 + .05) * .9, ok = Math.abs(l - line) < .045; x.strokeStyle = x.fillStyle = ok ? '#fff6d0' : GOLD; x.lineWidth = 2; glow(GOLD, ok ? 18 : 7); x.setLineDash([9, 7]); x.beginPath(); x.moveTo(cx - lw, ly); x.lineTo(cx + lw, ly); x.stroke(); x.setLineDash([]); for (const d of [-1, 1]) { x.beginPath(); x.moveTo(cx + d * (lw + 4), ly); x.lineTo(cx + d * (lw + 12), ly - 6); x.lineTo(cx + d * (lw + 20), ly); x.lineTo(cx + d * (lw + 12), ly + 6); x.fill(); } flat();
      // بخار
      if (l > .1) for (let i = 0; i < 3; i++) { const px = cx + (i - 1) * s * .17, a = .16 * Math.min(1, l * 2); x.strokeStyle = `rgba(255,255,255,${a})`; x.lineWidth = s * .03; x.beginPath(); for (let k = 0; k <= 14; k++) { const u = k / 14, py = y(1.05) - u * s * .42, wv = Math.sin(u * 5 + t * 1.6 + i * 2) * s * .045 * u; k ? x.lineTo(px + wv, py) : x.moveTo(px + wv, py); } x.stroke(); }
      if (end > .75) return l - line;
    }); if (Math.abs(q) < .045) A()?.ui(1); return q;
  }

  // ── وصل النجوم ──
  function* stars(k, title = 'صِل النجوم') {
    const F = SKY[k], r = rng(k.length * 71 + 5), N = F.p.length, D = Array.from({ length: 130 }, () => [r() * 2 - 1, r() * 2 - 1, .3 + r() * 1.1, r() * 6]); let i = 0, end = 0, lx = null, ly = null, ne = 0;
    yield* run('stars', title, 'ابدأ من النجمة اللامعة، واسحب إصبعك إلى التي تليها', (t, dt) => {
      const R = Math.min(W * .46, H * .40), cx = W / 2, cy = H * .47, Q = F.p.map(p => [cx + p[0] * R * .88, cy + p[1] * R * .88]); M.sol = () => { if (end) return; const n = Q[i ? i : 0]; M.d = 1; M.x = n[0]; M.y = n[1]; };
      // عدسة المنظار
      x.fillStyle = 'rgba(3,4,14,.90)'; x.fillRect(0, 0, W, H); x.save(); x.beginPath(); x.arc(cx, cy, R * 1.06, 0, TAU); x.clip(); let g = x.createRadialGradient(cx - R * .3, cy - R * .3, 0, cx, cy, R * 1.2); g.addColorStop(0, '#24306e'); g.addColorStop(.55, '#111741'); g.addColorStop(1, '#05071a'); x.fillStyle = g; x.fillRect(cx - R * 1.1, cy - R * 1.1, R * 2.2, R * 2.2); for (const [c, a, b, s] of [['rgba(190,120,220,.16)', -.4, .3, .8], ['rgba(90,190,230,.15)', .45, -.25, .9]]) { g = x.createRadialGradient(cx + a * R, cy + b * R, 0, cx + a * R, cy + b * R, R * s); g.addColorStop(0, c); g.addColorStop(1, 'rgba(0,0,0,0)'); x.fillStyle = g; x.fillRect(cx - R * 1.1, cy - R * 1.1, R * 2.2, R * 2.2); } for (const d of D) { x.globalAlpha = .35 + .4 * Math.sin(t * 1.3 + d[3]) ** 2; x.fillStyle = '#dfe8ff'; x.beginPath(); x.arc(cx + d[0] * R * 1.06, cy + d[1] * R * 1.06, d[2], 0, TAU); x.fill(); } x.globalAlpha = 1;
      // الخطوط الموصولة
      const e = sstep(0, .9, end); x.lineCap = x.lineJoin = 'round'; if (i > 1) { glow('#9fd0ff', 14 + 16 * e); x.strokeStyle = e > 0 ? '#eaf4ff' : '#9fc8ff'; x.lineWidth = 2 + 1.6 * e; x.beginPath(); for (let k = 0; k < i; k++) k ? x.lineTo(...Q[k]) : x.moveTo(...Q[0]); x.stroke(); flat(); if (e > 0) { x.globalAlpha = .16 * e; x.fillStyle = '#9fd0ff'; x.fill(); x.globalAlpha = 1; } }
      if (!end && i > 0 && M.d) { lx = M.x; ly = M.y; x.strokeStyle = 'rgba(255,225,160,.75)'; x.lineWidth = 2; x.beginPath(); x.moveTo(...Q[i - 1]); x.lineTo(lx, ly); x.stroke(); }
      Q.forEach((q, k) => { if (k === N - 1 && F.p[k] === F.p[0]) return; const on = k < i, nx = k === i && !end; star(q[0], q[1], nx ? 6.2 + 1.6 * Math.sin(t * 5) : on ? 4.6 : 3.4, nx || on ? 1 : .55, nx ? GOLD : on ? '#cfe6ff' : '#9fb4e8'); if (nx) { x.strokeStyle = 'rgba(255,217,138,.75)'; x.lineWidth = 1.5; x.beginPath(); x.arc(q[0], q[1], 15 + 5 * ((t * .9) % 1), 0, TAU); x.stroke(); } }); x.restore();
      x.strokeStyle = '#8d5f2a'; x.lineWidth = 11; x.beginPath(); x.arc(cx, cy, R * 1.075, 0, TAU); x.stroke(); g = x.createLinearGradient(cx - R, cy - R, cx + R, cy + R); g.addColorStop(0, '#fff0c4'); g.addColorStop(.5, '#c68a3c'); g.addColorStop(1, '#ffe0a0'); x.strokeStyle = g; x.lineWidth = 5; x.stroke();
      if (!end) { if (M.d) { const q = Q[i], d = Math.hypot(M.x - q[0], M.y - q[1]); if (d < Math.max(24, R * .12)) { A()?.bell(KEYS[i % 7] + (i > 6 ? 12 : 0), 0, .09); i++; ne = t; if (i >= N) { end = .001; $('mgT').textContent = F.n; hint(''); A()?.chime(); } } } } else end += dt; if (end > 3) return 1;
    }, 'sky');
  }

  // ── المقود: حرّك يدك لتلتقط نغمات التهويدة ──
  function* steer({ title = 'المقود', n = 12 }) {
    const N = Array.from({ length: n }, (_, i) => ({ at: 1 + i * .85, x: Math.sin(i * 1.9) * .34 + Math.sin(i * .7) * .08, got: 0 })); let wx = 0, got = 0;
    yield* run('steer', title, 'اسحب إصبعك يمينًا ويسارًا، والتقط النغمات', (t, dt) => {
      const cx = W / 2, by = H * .78, fall = 2.4, span = Math.min(W, 620); const nx = N.find(q => !q.got && t < q.at + fall); M.sol = () => { if (nx) { M.d = 1; M.x = cx + nx.x * span; M.y = by; } };
      if (M.d) wx = damp(wx, clamp((M.x - cx) / span, -.42, .42), 14, dt); x.fillStyle = 'rgba(4,6,22,.72)'; x.fillRect(0, 0, W, H);
      for (const q of N) { const u = (t - q.at) / fall; if (u < 0 || q.got) continue; const py = u * by, px = cx + q.x * span * clamp(.35 + u * .65); if (u >= .97) { if (Math.abs(q.x - wx) < .09) { q.got = 1; got++; A()?.bell(KEYS[(got - 1) % 7], 0, .11); } else if (u > 1.25) { q.got = 2; } } star(px, py, 5 + u * 4, clamp(1.6 - u), GOLD); }
      const px = cx + wx * span, R = 46; x.save(); x.translate(px, by); x.rotate(wx * 3); x.strokeStyle = '#d9a94f'; x.lineWidth = 9; glow(GOLD, 14); x.beginPath(); x.arc(0, 0, R, 0, TAU); x.stroke(); x.lineWidth = 4; for (let i = 0; i < 5; i++) { x.beginPath(); x.moveTo(0, 0); x.lineTo(Math.sin(i * TAU / 5) * R, -Math.cos(i * TAU / 5) * R); x.stroke(); } flat(); x.restore(); star(px, by, 7);
      x.fillStyle = CREAM; x.font = '700 20px Alexandria'; x.textAlign = 'center'; x.fillText(got + ' / ' + n, cx, by + R + 34);
      if (t > N[n - 1].at + fall + .9) return got;
    });
    return got;
  }
  // ── الزجاج المغبّش: ارسم بإصبعك، ويأتيك رسم من الجهة الأخرى ──
  function* fog({ title, hint: h, reply = 'heart', need = 620 }) {
    const ST = []; let len = 0, cur = null, end = 0, k = 0;
    const SH = { heart: Array.from({ length: 60 }, (_, i) => { const a = i / 59 * TAU; return [Math.sin(a) ** 3 * .9, -(13 * Math.cos(a) - 5 * Math.cos(2 * a) - 2 * Math.cos(3 * a) - Math.cos(4 * a)) / 16 * .9]; }), hand: [[-.42, .9], [-.46, .25], [-.75, -.05], [-.66, -.18], [-.40, .06], [-.36, -.66], [-.22, -.68], [-.17, -.08], [-.08, -.9], [.08, -.9], [.10, -.08], [.24, -.76], [.38, -.72], [.32, -.02], [.52, -.46], [.64, -.38], [.44, .30], [.38, .9]] };
    yield* run('fog', title, h, (t, dt) => {
      const R = Math.min(W * .42, H * .34), cx = W / 2, cy = H * .48;
      M.sol = () => { if (end) return; k += .22; M.d = 1; M.x = cx + Math.cos(k) * R * .7; M.y = cy + Math.sin(k * 1.3) * R * .6; };
      if (M.d && !end) { if (!cur) ST.push(cur = []); const l = cur[cur.length - 1]; if (!l || Math.hypot(M.x - l[0], M.y - l[1]) > 4) { if (l) len += Math.min(60, Math.hypot(M.x - l[0], M.y - l[1])); cur.push([M.x, M.y]); } } else cur = null;
      let g = x.createLinearGradient(0, 0, W, H); g.addColorStop(0, 'rgba(190,206,235,.55)'); g.addColorStop(.5, 'rgba(225,232,250,.68)'); g.addColorStop(1, 'rgba(160,178,215,.55)'); x.fillStyle = g; x.fillRect(0, 0, W, H);
      x.lineCap = x.lineJoin = 'round'; x.strokeStyle = 'rgba(34,40,80,.72)'; x.lineWidth = 13; for (const s of ST) { x.beginPath(); s.forEach((p, i) => i ? x.lineTo(p[0], p[1]) : x.moveTo(p[0], p[1])); x.stroke(); }
      if (len > need && !end && !M.d) end = .001; if (len > need * 2.2 && !end) end = .001;
      if (end) { end += dt; const P = SH[reply], n = Math.max(2, Math.ceil(P.length * clamp((end - .8) / 2.6))); if (end > .8) { x.strokeStyle = 'rgba(255,190,110,.95)'; x.lineWidth = 9; glow('#ffd98a', 18); x.beginPath(); for (let i = 0; i < n; i++) { const px = cx + P[i][0] * R * .62, py = cy + P[i][1] * R * .62; i ? x.lineTo(px, py) : x.moveTo(px, py); } x.stroke(); flat(); } if (end > .8 && end - dt <= .8) A()?.chime(); if (end > 4.6) return 1; }
    });
  }

  // ── درس البيانو: هانا تعزف الجملة، ثم تعيدها أنت ──
  function* piano({ phr, title = 'أعد الجملة بعدها', solo = 0 }) {
    let j = 0, i = 0, st = solo ? 1 : 0, c = .7, miss = 0, end = 0; const lit = KEYS.map(() => 0), T = [];
    yield* run('piano', title, '', (t, dt) => {
      const P = phr[j], w = Math.min(W * .95, 660) / 7, h = Math.min(H * .30, 210), x0 = W / 2 - w * 3.5, y0 = H * .62; let hit = -1; M.sol = () => { if (st === 1 && !end && c <= 0) M.key = KEYS.indexOf(P[i]); };
      const strike = (k, g) => { lit[k] = 1; A()?.note(KEYS[k], g); T.push({ x: x0 + (k + .5) * w, y: y0, t: 0, k }); };
      if (end) { end += dt; } else if (st === 0) { hint(solo ? '' : 'استمع..'); if ((c -= dt) < 0) { if (i < P.length) { strike(KEYS.indexOf(P[i]), .34); i++; c = .5; } else { st = 1; i = 0; c = 0; } } }
      else { c -= dt; hint(solo ? 'المس المفتاح المضيء' : 'دورك'); if (M.tap && !M.kb) { const k = Math.floor((M.x - x0) / w); if (k >= 0 && k < 7 && M.y > y0 - 30 && M.y < y0 + h + 40) hit = k; } if (M.key >= 0) hit = M.key; if (hit >= 0) { const ok = KEYS[hit] === P[i]; strike(hit, ok ? .38 : .18); if (ok) { i++; miss = 0; c = .16; if (i >= P.length) { j++; i = 0; miss = 0; if (j >= phr.length) end = .001; else { st = solo ? 1 : 0; c = .9; } } } else if (++miss > 2 && !solo) { st = 0; i = 0; c = .8; miss = 0; } } }
      // المفاتيح
      const show = st === 1 && !end && (solo || miss > 0) ? KEYS.indexOf(P[i]) : -1; x.save(); glow('rgba(0,0,0,.6)', 30); x.fillStyle = '#0d0b1c'; x.beginPath(); x.roundRect(x0 - 10, y0 - 16, w * 7 + 20, h + 34, 10); x.fill(); x.restore(); x.strokeStyle = 'rgba(233,194,122,.7)'; x.lineWidth = 1.5; x.stroke();
      for (let k = 0; k < 7; k++) { lit[k] = Math.max(0, lit[k] - dt * 2.2); const L = lit[k], px = x0 + k * w, dy = L * 5; let g = x.createLinearGradient(0, y0, 0, y0 + h); g.addColorStop(0, L > .02 ? `rgb(255,${236 - 20 * L | 0},${214 - 90 * L | 0})` : '#efe6d8'); g.addColorStop(1, L > .02 ? `rgb(255,${244 - 40 * L | 0},${230 - 120 * L | 0})` : '#fffaf0'); if (L > .05) glow('#ffc766', 34 * L); x.fillStyle = g; x.beginPath(); x.roundRect(px + 2, y0 + dy, w - 4, h - 2, [2, 2, 8, 8]); x.fill(); flat(); x.fillStyle = 'rgba(60,44,80,.13)'; x.fillRect(px + 2, y0 + h - 12 + dy, w - 4, 2); if (k === show) { const q = .5 + .5 * Math.sin(t * 6); x.fillStyle = `rgba(255,190,90,${.18 + .3 * q})`; x.beginPath(); x.roundRect(px + 2, y0 + dy, w - 4, h - 2, [2, 2, 8, 8]); x.fill(); star(px + w / 2, y0 + h * .72, 5 + q * 2, 1, '#ffb347'); } }
      x.fillStyle = '#7d1f2c'; x.fillRect(x0, y0 - 5, w * 7, 5);
      // النغمات تصعد من المفاتيح
      for (const q of T) { q.t += dt; const a = clamp(1 - q.t / 2.4), py = y0 - q.t * H * .16, px = q.x + Math.sin(q.t * 2.6 + q.k) * 15; star(px, py, 3 + 4 * a, a * .9, GOLD); } while (T.length && T[0].t > 2.4) T.shift();
      // الجمل: نقاط صغيرة تبيّن أين وصلنا
      const n = phr.length; for (let k = 0; k < n; k++) star(W / 2 - (n - 1) * 13 + (n - 1 - k) * 26, y0 - 44, k < j ? 4 : 2.4, k < j ? 1 : .4, k < j ? GOLD : '#9fb4e8');
      if (end > 1.6) return 1;
    }, 'low');
  }

  // ── الرقص: انقر حين تنطبق الحلقة ──
  function* beat({ bpm = 184, n = 18, clock }) {
    const T = 60 / bpm * 2; let k = 0, good = 0, last = null, msg = '', mt = 9, sh = 0, t0 = null; const F = [];
    return yield* run('beat', '', 'انقر في أي مكان حين تنطبق الحلقة على النجمة', (t, dt) => {
      const c = clock?.(), now = c ?? t; if (t0 == null) { if (t < 1.1) return; t0 = Math.ceil(now / T) * T + T * 2; } let q = now - t0; if (q < -T * 5) { t0 -= 41.74; q = now - t0; }
      const cx = W / 2, cy = H * .72, r = Math.min(W, H) * .085; M.sol = () => { const d = q - k * T; if (k < n && Math.abs(d) < .035) M.tap = 1; }; mt += dt; sh = Math.max(0, sh - dt * 3.5);
      if (k < n) { const d = q - k * T; if (M.tap && Math.abs(d) < T * .48) { const a = Math.abs(d), g = a < .085 ? 2 : a < .17 ? 1 : 0; msg = ['قريب', 'جميل', 'رائع!'][g]; mt = 0; if (g) { good += g / 2; sh = 1; for (let i = 0; i < 9; i++) F.push({ a: Math.random() * TAU, v: 60 + Math.random() * 150, t: 0 }); } A()?.ui(g ? 1 : 2); k++; } else if (d > .24) k++; }
      for (let i = Math.min(n, k + 3) - 1; i >= k; i--) { const d = i * T - q, u = d / (T * 3); if (u > 1 || d < -.1) continue; x.strokeStyle = `rgba(255,217,138,${(1 - u) * .95})`; x.lineWidth = i === k ? 4 : 2; x.beginPath(); x.arc(cx, cy, r * (1 + Math.max(0, u) * 2.6), 0, TAU); x.stroke(); }
      x.fillStyle = 'rgba(9,10,32,.55)'; x.beginPath(); x.arc(cx, cy, r, 0, TAU); x.fill(); x.strokeStyle = '#ffe9bd'; x.lineWidth = 3; glow(GOLD, 10 + 30 * sh); x.stroke(); flat(); star(cx, cy, r * (.2 + .16 * sh), 1, GOLD); for (const f of F) { f.t += dt; const a = clamp(1 - f.t / .8), R = r + f.v * f.t; if (a > 0) star(cx + Math.cos(f.a) * R, cy + Math.sin(f.a) * R, 2.5 * a + .5, a, GOLD); } while (F.length && F[0].t > .8) F.shift();
      if (mt < .55) { x.globalAlpha = clamp(1.6 - mt * 2.6); x.fillStyle = CREAM; x.font = '600 24px Alexandria'; x.textAlign = 'center'; glow('#000', 12); x.fillText(msg, cx, cy - r * 1.5 - mt * 26); flat(); x.globalAlpha = 1; }
      if (k >= n && q - n * T > .9) return good / n;
    }, 'bare');
  }

  // ── الكاميرا: انقر حين يثبت الإطار ──
  function* focus() {
    let end = 0, ph = Math.random() * 3 + 2, q = 0;
    return yield* run('focus', '', 'انقر حين ينطبق الإطاران', (t, dt) => {
      const w = Math.min(W * .94, H * .7 * 4 / 3), h = w * .75, cx = W / 2, cy = H * .5, off = end ? q : Math.sin(t * 2.1 + ph) * .9 * (1 - .25 * clamp(t / 12)); M.sol = () => { if (t > .6 && Math.abs(off) < .05) M.tap = 1; };
      x.fillStyle = 'rgba(0,0,0,.55)'; x.fillRect(0, 0, W, cy - h / 2); x.fillRect(0, cy + h / 2, W, H); x.fillRect(0, cy - h / 2, (W - w) / 2, h); x.fillRect((W + w) / 2, cy - h / 2, W, h); x.strokeStyle = 'rgba(255,255,255,.16)'; x.lineWidth = 1; for (const k of [1 / 3, 2 / 3]) { x.beginPath(); x.moveTo(cx - w / 2 + w * k, cy - h / 2); x.lineTo(cx - w / 2 + w * k, cy + h / 2); x.moveTo(cx - w / 2, cy - h / 2 + h * k); x.lineTo(cx + w / 2, cy - h / 2 + h * k); x.stroke(); }
      const br = (ox, oy, s, c) => { x.strokeStyle = c; x.lineWidth = 2.5; for (const a of [-1, 1]) for (const b of [-1, 1]) { const px = cx + ox + a * s, py = cy + oy + b * s * .72; x.beginPath(); x.moveTo(px, py - b * 16); x.lineTo(px, py); x.lineTo(px - a * 16, py); x.stroke(); } }; const ok = Math.abs(off) < .13, s = w * .17; br(0, 0, s, 'rgba(255,255,255,.8)'); glow(GOLD, ok ? 16 : 0); br(off * w * .2, off * h * .12, s * (1 + Math.abs(off) * .35), ok ? '#ffe9a8' : 'rgba(255,190,90,.75)'); flat(); for (const a of [-1, 1]) for (const b of [-1, 1]) { const px = cx + a * (w / 2 - 12), py = cy + b * (h / 2 - 12); x.strokeStyle = '#fff'; x.lineWidth = 3; x.beginPath(); x.moveTo(px, py - b * 24); x.lineTo(px, py); x.lineTo(px - a * 24, py); x.stroke(); }
      x.fillStyle = '#ff5a4a'; if ((t * 1.3 | 0) % 2) { x.beginPath(); x.arc(cx + w / 2 - 30, cy - h / 2 + 30, 5, 0, TAU); x.fill(); }
      if (!end && M.tap && t > .4) { q = off; end = .001; } if (end) end += dt; if (end > .28) return Math.abs(q);
    }, 'bare');
  }
  return { pour, stars, piano, beat, focus, steer, fog, M };
}
