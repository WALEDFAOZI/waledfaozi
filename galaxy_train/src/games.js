// ألعاب المقصورات: لكل مقصورة لعبة فردية ولعبة جماعية. الجماعية تعطي الجميع نفس الجولة (بذرة واحدة) ثم تُرتَّب النتائج
import { rng } from './util.js';
import { makeChess } from './chessg.js';
const AR = n => String(n).replace(/\d/g, d => '٠١٢٣٤٥٦٧٨٩'[d]);
const el = (cls, text, parent) => { const e = document.createElement(text === '' || cls.startsWith('b') ? 'button' : 'div'); e.className = cls; if (text) e.textContent = text; parent?.append(e); return e; };
const shuffle = (a, r) => { for (let i = a.length - 1; i > 0; i--) { const j = r() * (i + 1) | 0; [a[i], a[j]] = [a[j], a[i]]; } return a; };
const grid = (p, cols, n, cls = '') => { const g = el('ggrid ' + cls, null, p); g.style.gridTemplateColumns = `repeat(${cols},1fr)`; return Array.from({ length: n }, () => el('bcell', '', g)); };
const down = (e, f) => { e.onpointerdown = ev => { ev.preventDefault(); f(ev); }; };

// كل لعبة: c = { box, r (عشوائي موحّد), info(نص), end(نقاط), every(ms,f), after(ms,f), frame(f), tone(hz) }
const dodge = c => { const road = el('gfield', null, c.box), me = el('gship', null, road), rocks = []; let lane = 1, t = 0, next = 0; const put = () => me.style.left = lane * 33.33 + 16.66 + '%'; put();
  down(road, e => { const b = road.getBoundingClientRect(); lane = Math.max(0, Math.min(2, lane + (e.clientX > b.left + b.width / 2 ? 1 : -1))); put(); });
  c.frame(dt => { t += dt; if ((next -= dt) <= 0) { next = Math.max(.38, .95 - t * .018); const e = el('grock', null, road), k = c.r() * 3 | 0; e.style.left = k * 33.33 + 16.66 + '%'; rocks.push({ e, k, y: -8 }); }
    for (const o of [...rocks]) { o.y += dt * (44 + t * 1.6); o.e.style.top = o.y + '%'; if (o.k === lane && o.y > 76 && o.y < 90) return c.end(Math.round(t * 10)); if (o.y > 105) { o.e.remove(); rocks.splice(rocks.indexOf(o), 1); } }
    c.info(`النقاط ${AR(Math.round(t * 10))} · المس يمين أو يسار`); if (t > 60) c.end(600); }); };
const reaction = c => { const pad = el('bpad', '', c.box); let i = 0, t0 = 0, total = 0, timer, lock = false;
  const arm = () => { t0 = 0; lock = false; pad.className = 'bpad'; pad.textContent = 'انتظر الضوء الأخضر'; c.info(`المحاولة ${AR(i + 1)} من ٥`); timer = c.after(1200 + c.r() * 2600, () => { t0 = performance.now(); pad.className = 'bpad go'; pad.textContent = 'الآن!'; }); };
  down(pad, () => { if (lock) return; lock = true; clearTimeout(timer); const s = t0 ? Math.max(0, Math.round(1000 - (performance.now() - t0) * 1.5)) : 0; total += s; pad.className = 'bpad wait'; pad.textContent = t0 ? AR(s) : 'مبكّر!'; c.after(800, () => { if (++i >= 5) c.end(total); else arm(); }); }); arm(); };
const memory = c => { const S = shuffle([...'★★☾☾♥♥♣♣♠♠♦♦✿✿☀☀'], c.r), cells = grid(c.box, 4, 16); let first = null, lock = 0, found = 0, moves = 0;
  cells.forEach((e, i) => down(e, () => { if (lock || e.textContent) return; e.textContent = S[i]; if (!first) { first = e; return; } moves++; if (first.textContent === e.textContent) { first.classList.add('ok'); e.classList.add('ok'); first = null; if (++found === 8) c.end(Math.max(50, 1000 - (moves - 8) * 40)); } else { lock = 1; const a = first; first = null; c.after(650, () => { a.textContent = e.textContent = ''; lock = 0; }); } c.info(`المحاولات ${AR(moves)}`); })); c.info('اكشف كل تذكرتين متشابهتين'); };
const odd = c => { const P = [['ب', 'ت'], ['ج', 'ح'], ['د', 'ذ'], ['ر', 'ز'], ['س', 'ش'], ['ص', 'ض'], ['ط', 'ظ'], ['ع', 'غ'], ['ف', 'ق']]; let score = 0, left = 30; const holder = el('', null, c.box);
  const round = () => { holder.textContent = ''; const [a, b] = P[c.r() * P.length | 0], k = c.r() * 30 | 0; grid(holder, 5, 30).forEach((e, i) => { e.textContent = i === k ? b : a; down(e, () => { if (i === k) { score += 100; round(); } else { score = Math.max(0, score - 30); e.classList.add('bad'); } show(); }); }); };
  const show = () => c.info(`جد الحرف المختلف · ${AR(left)} ث · ${AR(score)}`); round(); show(); c.every(1000, () => { if (--left <= 0) c.end(score); else show(); }); };
const pour = c => { const cup = el('gcup', null, c.box), tea = el('gtea', null, cup), line = el('gline', null, cup), btn = el('bpad small', 'اضغط مطوّلًا للصبّ', c.box); let i = 0, h = 0, on = false, goal = 0, total = 0, busy = false;
  const next = () => { h = 0; busy = false; goal = 45 + c.r() * 45; tea.style.height = '0%'; line.style.bottom = goal + '%'; c.info(`الكوب ${AR(i + 1)} من ٥ · أوقف عند الخط`); };
  const stop = () => { if (!on || busy) return; on = false; busy = true; const s = Math.max(0, Math.round(200 - Math.abs(h - goal) * 14)); total += s; c.info(`${AR(s)} نقطة`); c.after(750, () => { if (++i >= 5) c.end(total); else next(); }); };
  down(btn, e => { if (!busy) { on = true; try { btn.setPointerCapture(e.pointerId); } catch { } } }); btn.onpointerup = btn.onpointercancel = stop; c.frame(dt => { if (on) { h += dt * (38 + i * 9); tea.style.height = Math.min(100, h) + '%'; if (h >= 100) stop(); } }); next(); };
const orders = c => { const N = ['شاي', 'قهوة', 'كعكة', 'عصير'], show = el('gbig', null, c.box), cells = grid(c.box, 2, 4), seq = []; let at = 0, can = false, score = 0;
  const round = () => { can = false; at = 0; seq.push(c.r() * 4 | 0); show.textContent = '…'; c.info('احفظ الطلبات بالترتيب'); const gap = Math.max(420, 760 - seq.length * 30); seq.forEach((k, i) => { c.after(500 + i * gap, () => show.textContent = N[k]); c.after(500 + i * gap + gap * .72, () => show.textContent = ''); }); c.after(500 + seq.length * gap, () => { can = true; show.textContent = 'دورك'; c.info(`الطلبات: ${AR(seq.length)}`); }); };
  cells.forEach((e, k) => { e.textContent = N[k]; down(e, () => { if (!can) return; if (k !== seq[at]) { can = false; e.classList.add('bad'); return void c.after(600, () => c.end(score)); } score += 20; if (++at === seq.length) { can = false; score += 50; c.after(500, round); } }); }); round(); };
const NAMES = ['ناروتو', 'ساسكي', 'لوفي', 'زورو', 'ليفاي', 'ايرين', 'ميكاسا', 'غوكو', 'فيجيتا', 'كيلوا', 'ايتاتشي', 'كاكاشي', 'تانجيرو', 'نيزوكو', 'ايتشيغو', 'سايتاما', 'كونان', 'غوجو', 'هيناتا', 'سانجي'];
const scramble = c => { const list = shuffle([...NAMES], c.r).slice(0, 6); let i = 0, score = 0, got = ''; const out = el('gbig', null, c.box), holder = el('', null, c.box), skip = el('bchip2', 'امسح', c.box); let word = '', cells = [];
  const round = () => { word = list[i]; got = ''; out.textContent = '؟'; holder.textContent = ''; let L = [...word]; do shuffle(L, c.r); while (L.join('') === word && new Set(L).size > 1); cells = grid(holder, 4, L.length); cells.forEach((e, k) => { e.textContent = L[k]; down(e, () => { e.disabled = true; got += L[k]; out.textContent = got; if (got.length === word.length) { if (got === word) { score += 100; c.after(450, nxt); out.textContent = got + ' ✓'; } else c.after(450, clear); } }); }); c.info(`رتّب اسم شخصية أنمي · ${AR(i + 1)} من ٦`); };
  const clear = () => { got = ''; out.textContent = '؟'; cells.forEach(e => e.disabled = false); }; const nxt = () => { if (++i >= list.length) c.end(score); else round(); }; down(skip, clear); round(); let left = 90; c.every(1000, () => { if (--left <= 0) c.end(score); }); };
const QA = [['ما اسم قرية ناروتو؟', 'الورق', 'الرمل', 'الضباب', 'الغيم'], ['من قائد طاقم قبعة القش؟', 'لوفي', 'زورو', 'سانجي', 'نامي'], ['ما سلاح زورو؟', 'السيوف', 'القوس', 'الرمح', 'المطرقة'], ['من صديق غون المقرّب في «القنّاص»؟', 'كيلوا', 'كورابيكا', 'ليوريو', 'هيسوكا'], ['ما الذي يجمعه غوكو ورفاقه لتحقيق أمنية؟', 'كرات التنين', 'أحجار القمر', 'مفاتيح الزمن', 'أوراق الحظ'],
  ['من أخو ساسكي؟', 'إيتاتشي', 'كاكاشي', 'أوبيتو', 'غارا'], ['ما اسم أخت تانجيرو؟', 'نيزوكو', 'شينوبو', 'كاناو', 'ميتسوري'], ['من هو «المحقق الصغير»؟', 'كونان', 'هيجي', 'كايتو', 'كوغورو'], ['بمَ تُكتب الأسماء في «مذكرة الموت»؟', 'مفكرة', 'سيف', 'خاتم', 'مرآة'], ['من يهزم خصومه بلكمة واحدة؟', 'سايتاما', 'جينوس', 'بوروس', 'غارو'],
  ['ما حلم لوفي؟', 'ملك القراصنة', 'أقوى سيّاف', 'أفضل طاهٍ', 'رسم خريطة العالم'], ['من يحمل الثعلب ذا الذيول التسعة؟', 'ناروتو', 'ساسكي', 'غارا', 'لي'], ['ما مهنة سانجي في الطاقم؟', 'الطاهي', 'الطبيب', 'الملّاح', 'النجّار'], ['ما لون شعر غوجو؟', 'أبيض', 'أسود', 'أحمر', 'أخضر'], ['من معلّم الفريق السابع؟', 'كاكاشي', 'جيرايا', 'إيروكا', 'أسوما'], ['ضد ماذا يقاتل إيرين؟', 'العمالقة', 'الشياطين', 'الأشباح', 'الآليين']];
const quiz = c => { const list = shuffle([...QA], c.r).slice(0, 8); let i = 0, score = 0, t0 = 0, lock = false; const q = el('gbig q', null, c.box), holder = el('', null, c.box);
  const round = () => { lock = false; const [text, right, ...wrong] = list[i]; q.textContent = text; holder.textContent = ''; const A = shuffle([right, ...wrong], c.r); t0 = performance.now(); grid(holder, 1, 4).forEach((e, k) => { e.textContent = A[k]; down(e, () => { if (lock) return; lock = true; if (A[k] === right) { score += 60 + Math.max(0, Math.round(60 - (performance.now() - t0) / 100)); e.classList.add('ok'); } else e.classList.add('bad'); c.after(700, () => { if (++i >= list.length) c.end(score); else round(); }); }); }); c.info(`السؤال ${AR(i + 1)} من ٨ · الأسرع يأخذ أكثر`); }; round(); };
const simon = c => { const F = [262, 330, 392, 523], cells = grid(c.box, 2, 4, 'simon'), seq = []; let at = 0, can = false;
  const lit = k => { cells[k].classList.add('lit'); c.tone(F[k]); c.after(300, () => cells[k].classList.remove('lit')); };
  const round = () => { can = false; at = 0; seq.push(c.r() * 4 | 0); seq.forEach((k, i) => c.after(700 + i * 480, () => lit(k))); c.after(700 + seq.length * 480, () => { can = true; c.info(`دورك · ${AR(seq.length)} نغمة`); }); c.info('استمع…'); };
  cells.forEach((e, k) => down(e, () => { if (!can) return; lit(k); if (k !== seq[at]) { can = false; return void c.after(700, () => c.end((seq.length - 1) * 60)); } if (++at === seq.length) { can = false; c.after(600, round); } })); round(); };
const rhythm = c => { const road = el('gfield beat', null, c.box), notes = []; let t = 0, next = .4, score = 0; el('ghit', null, road);
  down(road, e => { const b = road.getBoundingClientRect(), k = Math.max(0, Math.min(2, (e.clientX - b.left) / b.width * 3 | 0)), n = notes.find(o => o.k === k && o.y > 66 && o.y < 96); if (n) { score += Math.max(10, Math.round(50 - Math.abs(n.y - 82) * 3)); c.tone([330, 392, 494][k]); n.e.remove(); notes.splice(notes.indexOf(n), 1); } else score = Math.max(0, score - 5); });
  c.frame(dt => { t += dt; if (t < 27 && (next -= dt) <= 0) { next = .42 + (c.r() < .35 ? .42 : .14); const k = c.r() * 3 | 0, e = el('gnote', null, road); e.style.left = k * 33.33 + 16.66 + '%'; notes.push({ e, k, y: -6 }); }
    for (const o of [...notes]) { o.y += dt * 52; o.e.style.top = o.y + '%'; if (o.y > 104) { o.e.remove(); notes.splice(notes.indexOf(o), 1); } } c.info(`المس العمود عند الخط · ${AR(score)}`); if (t > 30) c.end(score); }); };
const lamps = c => { const on = Array(16).fill(false), flip = i => { const x = i % 4, y = i / 4 | 0; for (const [dx, dy] of [[0, 0], [1, 0], [-1, 0], [0, 1], [0, -1]]) { const a = x + dx, b = y + dy; if (a >= 0 && a < 4 && b >= 0 && b < 4) on[b * 4 + a] = !on[b * 4 + a]; } };
  for (const i of shuffle([...Array(16).keys()], c.r).slice(0, 5)) flip(i); const cells = grid(c.box, 4, 16, 'lamps'); let moves = 0, left = 120;
  const draw = () => { cells.forEach((e, i) => e.classList.toggle('lit', on[i])); c.info(`أطفئ كل المصابيح · اللمسات ${AR(moves)}`); }; cells.forEach((e, i) => down(e, () => { flip(i); moves++; draw(); if (!on.some(Boolean)) c.end(Math.max(100, 1200 - moves * 40)); })); draw(); c.every(1000, () => { if (--left <= 0) c.end(0); }); };
const pillows = c => { const cells = grid(c.box, 3, 12, 'tall'); let score = 0, left = 30; const who = Array(12).fill(null);
  cells.forEach((e, i) => down(e, () => { if (!who[i]) return; score = Math.max(0, score + (who[i] === 'وسادة!' ? 50 : -80)); e.classList.add(who[i] === 'وسادة!' ? 'ok' : 'bad'); who[i] = null; c.after(220, () => { e.textContent = ''; e.className = 'bcell'; }); }));
  c.every(520, () => { const i = c.r() * 12 | 0, k = c.r() < .74 ? 'وسادة!' : 'نائم'; if (who[i] || cells[i].textContent) return; who[i] = k; cells[i].textContent = k; c.after(Math.max(650, 1250 - (30 - left) * 22), () => { if (who[i]) { who[i] = null; cells[i].textContent = ''; } }); });
  const show = () => c.info(`اضرب الوسائد ودع النائم · ${AR(left)} ث · ${AR(score)}`); show(); c.every(1000, () => { if (--left <= 0) c.end(score); else show(); }); };
const numbers = c => { const L = shuffle(Array.from({ length: 25 }, (_, i) => i + 1), c.r), cells = grid(c.box, 5, 25); let next = 1, t = 0;
  cells.forEach((e, i) => { e.textContent = AR(L[i]); down(e, () => { if (L[i] !== next) return; e.classList.add('ok'); if (++next > 25) c.end(Math.max(100, Math.round(2000 - t * 25))); }); }); c.frame(dt => { t += dt; c.info(`المس النجوم من ١ إلى ٢٥ · التالي ${AR(next)} · ${AR(t | 0)} ث`); if (t > 90) c.end(0); }); };
const catcher = c => { const sky = el('gfield', null, c.box); let score = 0, left = 30;
  c.every(480, () => { const gold = c.r() < .16, s = el('bstar' + (gold ? ' gold' : ''), '★', sky); s.style.left = 6 + c.r() * 82 + '%'; s.style.top = 4 + c.r() * 84 + '%'; down(s, () => { score += gold ? 60 : 20; s.remove(); show(); }); c.after(gold ? 750 : 1300, () => s.remove()); });
  const show = () => c.info(`اصطد النجوم، والذهبية أغلى · ${AR(left)} ث · ${AR(score)}`); show(); c.every(1000, () => { if (--left <= 0) c.end(score); else show(); }); };

// ── التحديات: متاحة في كل المقصورات، وتُلعب مع كل من في القطار ──
const SONGS = [[330, 330, 349, 392, 392, 349, 330, 294, 262, 262, 294, 330, 330, 294, 294], [262, 262, 392, 392, 440, 440, 392, 349, 349, 330, 330, 294, 294, 262], [330, 294, 262, 294, 330, 330, 330, 294, 294, 294, 330, 392, 392]];
const piano = c => { const road = el('gfield piano', null, c.box), tiles = [], song = SONGS[c.r() * SONGS.length | 0]; let score = 0, n = 0, lane = -1, t = 0, over = false;
  const add = y => { let k; do k = c.r() * 4 | 0; while (k === lane); lane = k; const e = el('gtile', null, road); e.style.left = k * 25 + '%'; tiles.push({ e, k, y }); };
  for (let i = 0; i < 5; i++) add(48 - i * 26);
  down(road, e => { if (over) return; const b = road.getBoundingClientRect(), k = Math.max(0, Math.min(3, (e.clientX - b.left) / b.width * 4 | 0)), o = tiles[0]; if (o.k !== k) { over = true; o.e.classList.add('miss'); c.tone(110); return void c.after(600, () => c.end(score)); } c.tone(song[n++ % song.length]); o.e.remove(); tiles.shift(); score += 10; add(tiles.at(-1).y - 26); });
  c.frame(dt => { if (over) return; t += dt; const v = 20 + Math.min(46, score / 12); for (const o of tiles) { o.y += v * dt; o.e.style.top = o.y + '%'; } c.info(`المس المفاتيح بالترتيب · ${AR(score)}`); if (tiles[0].y > 100 || t > 60) { over = true; c.end(score); } }); };
const math = c => { const q = el('gbig', null, c.box), holder = el('', null, c.box); q.style.direction = 'ltr'; let score = 0, left = 45;
  const round = () => { const op = c.r() * 3 | 0, a = op === 2 ? 2 + c.r() * 11 | 0 : 8 + c.r() * 60 | 0, b = op === 2 ? 2 + c.r() * 11 | 0 : 3 + c.r() * 40 | 0, [x, y] = op === 1 && b > a ? [b, a] : [a, b], v = op === 0 ? x + y : op === 1 ? x - y : x * y; q.textContent = `${AR(x)} ${'+−×'[op]} ${AR(y)}`; const L = new Set([v]); while (L.size < 4) { const w = v + ((c.r() * 21 | 0) - 10); if (w >= 0) L.add(w); } holder.textContent = ''; const A = shuffle([...L], c.r); grid(holder, 2, 4).forEach((e, i) => { e.textContent = AR(A[i]); down(e, () => { score = Math.max(0, score + (A[i] === v ? 50 : -30)); round(); show(); }); }); };
  const show = () => c.info(`أسرع حساب · ${AR(left)} ث · ${AR(score)}`); round(); show(); c.every(1000, () => { if (--left <= 0) c.end(score); else show(); }); };
const INK = [['أحمر', '#ff6b6b'], ['أزرق', '#5fb0ff'], ['أخضر', '#6fe39a'], ['أصفر', '#ffd75e']];
const colors = c => { const word = el('gbig', null, c.box); word.style.fontSize = '54px'; const cells = grid(c.box, 2, 4); let ink = 0, score = 0, left = 30;
  const round = () => { ink = c.r() * 4 | 0; const w = (ink + 1 + (c.r() * 3 | 0)) % 4; word.textContent = INK[w][0]; word.style.color = INK[ink][1]; };
  cells.forEach((e, i) => { e.textContent = INK[i][0]; down(e, () => { score = Math.max(0, score + (i === ink ? 40 : -40)); round(); show(); }); });
  const show = () => c.info(`اختر لون الخط، لا الكلمة · ${AR(left)} ث · ${AR(score)}`); round(); show(); c.every(1000, () => { if (--left <= 0) c.end(score); else show(); }); };
const holes = c => { const cells = grid(c.box, 4, 16, 'lamps'); let lit = -1, score = 0, left = 30;
  const hop = () => { if (lit >= 0) cells[lit].classList.remove('lit'); let k; do k = c.r() * 16 | 0; while (k === lit); lit = k; cells[k].classList.add('lit'); };
  cells.forEach((e, i) => down(e, () => { if (i === lit) { score += 25; c.tone(440 + (score % 400)); hop(); } else score = Math.max(0, score - 15); show(); }));
  const show = () => c.info(`المس المصباح المضيء بأسرع ما تقدر · ${AR(left)} ث · ${AR(score)}`); hop(); show(); c.every(1000, () => { if (--left <= 0) c.end(score); else show(); }); };
export const CHALLENGES = [['piano', 'تحدي البيانو', piano], ['math', 'تحدي الحساب', math], ['colors', 'تحدي الألوان', colors], ['flash', 'تحدي السرعة', holes]];

// بترتيب المقصورات: [الفردية، الجماعية]
export const GAMES = [
  [['dodge', 'تفادي النيازك', dodge], ['signal', 'إشارة الانطلاق', reaction]],
  [['memory', 'ذاكرة التذاكر', memory], ['odd', 'الحرف المتنكّر', odd]],
  [['pour', 'صبّ الشاي', pour], ['orders', 'طلبات المطعم', orders]],
  [['names', 'رتّب الاسم', scramble], ['quiz', 'تحدّي الأنمي', quiz]],
  [['simon', 'لحن الذاكرة', simon], ['rhythm', 'إيقاع الصالة', rhythm]],
  [['lamps', 'أطفئ المصابيح', lamps], ['pillows', 'حرب الوسائد', pillows]],
  [['numbers', 'ترتيب النجوم', numbers], ['catch', 'صيد النجوم', catcher]],
];
const byId = id => { for (const [car, pair] of GAMES.entries()) for (const [k, g] of pair.entries()) if (g[0] === id) return { car, group: k === 1, id, name: g[1], play: g[2] }; const x = CHALLENGES.find(g => g[0] === id); return x ? { group: true, id, name: x[1], play: x[2] } : null; };

export function makeGames(X) {
  const $ = i => document.getElementById(i), box = $('gmBox'), title = $('gmT'), info = $('gmI');
  let timers = [], raf = 0, round = null, inviteT, ac;
  const stopAll = () => { for (const t of timers) { clearTimeout(t); clearInterval(t); } timers = []; cancelAnimationFrame(raf); };
  const screen = t => { stopAll(); box.textContent = ''; info.textContent = ''; title.textContent = t; $('gm').classList.add('on'); X.lock(true); };
  const close = () => { stopAll(); chess?.stop(); round = null; box.textContent = ''; $('gm').classList.remove('on'); X.lock(false); };
  const best = (id, s) => { let b = 0; try { b = +localStorage['gb_' + id] || 0; if (s > b) localStorage['gb_' + id] = s; } catch { } return b; };
  const tone = hz => { try { ac ||= new AudioContext(); const o = ac.createOscillator(), g = ac.createGain(), t = ac.currentTime, v = .12 * X.volume(); o.frequency.value = hz; o.type = 'triangle'; g.gain.setValueAtTime(v + .0001, t); g.gain.exponentialRampToValueAtTime(.0001, t + .35); o.connect(g).connect(ac.destination); o.start(t); o.stop(t + .36); } catch { } };
  function run(game, seed, done) {
    screen(game.name); let over = false, last = performance.now(), f = null;
    const c = { box, r: rng(seed), tone, info: t => { if (info.textContent !== t) info.textContent = t; }, after: (ms, fn) => { const t = setTimeout(() => !over && fn(), ms); timers.push(t); return t; }, every: (ms, fn) => timers.push(setInterval(() => !over && fn(), ms)), frame: fn => { f = fn; const step = now => { if (over) return; const dt = Math.min(.05, (now - last) / 1000); last = now; f(dt); if (!over) raf = requestAnimationFrame(step); }; raf = requestAnimationFrame(step); }, end: s => { if (over) return; over = true; stopAll(); done(s); } };
    game.play(c);
  }
  // دعوة صغيرة في الزاوية: انضمام، أو تجاهل فلا تصل دعوات عشر دقائق
  const hideInv = () => { clearTimeout(inviteT); $('gmInv').classList.remove('on'); };
  const invite = (text, accept, ms = 12000) => { if (Date.now() < +(localStorage.ginv || 0)) return; $('invT').textContent = text; $('gmInv').classList.add('on'); clearTimeout(inviteT); inviteT = setTimeout(hideInv, ms); $('invY').onclick = () => { hideInv(); accept(); }; $('invN').onclick = () => { hideInv(); try { localStorage.ginv = Date.now() + 6e5; } catch { } }; };
  const chess = makeChess({ send: m => X.send(m), online: () => X.online(), screen: t => { screen(t); round = null; return box; }, box: () => box, info: t => info.textContent = t, invite, tone });
  function solo(game) { run(game, Math.random() * 1e9 | 0, s => { const b = best(game.id, s); screen(game.name); el('gbig', AR(s) + ' نقطة', box); info.textContent = s > b ? 'رقم قياسي جديد!' : `أفضل نتيجة لك: ${AR(b)}`; down(el('bgo', 'العب مرة ثانية', box), () => solo(game)); }); }
  function table() {
    if (!round?.done) return; screen(round.game.name); const L = [...round.scores.values()].sort((a, b) => b.s - a.s);
    L.forEach((p, i) => el('grow' + (p.me ? ' me' : ''), `${AR(i + 1)}. ${p.n} — ${AR(p.s)}`, box)); info.textContent = L.length > 1 ? 'الترتيب (يتحدّث كلما انتهى لاعب)' : X.online() ? 'ننتظر بقية اللاعبين…' : 'لا يوجد لاعبون الآن، جرّب لاحقًا مع أصحابك';
    down(el('bgo', 'جولة جديدة', box), () => host(round.game));
  }
  function join(game, r, seed, wait) {
    const R = round = { id: r, game, done: false, scores: new Map() }; let left = Math.round(wait / 1000); screen(game.name); const big = el('gbig', AR(left), box); info.textContent = 'تبدأ الجولة للجميع بعد لحظات';
    const begin = () => run(game, seed, s => { if (round !== R) return; R.done = true; R.scores.set('me', { n: X.name(), s, me: true }); best(game.id, s); X.send({ k: 'sc', r, s }); table(); });
    if (left <= 0) return begin(); timers.push(setInterval(() => { if (--left <= 0) begin(); else big.textContent = AR(left); }, 1000));
  }
  function host(game) { const r = Math.random().toString(36).slice(2, 9), seed = Math.random() * 1e9 | 0, wait = X.online() > 1 ? 8000 : 3000; X.send({ k: 'inv', g: game.id, r, seed, w: wait }); join(game, r, seed, wait); }
  function menu(car) {
    if (!GAMES[car]) return X.toast('ألعاب المقصورة', 'لا ألعاب في هذه المقصورة');
    screen('ألعاب المقصورة');
    for (const [k, [id, name]] of GAMES[car].entries()) { const g = byId(id), b = el('bgcard', '', box); el('gk', k ? 'جماعية' : 'فردية', b); el('gn', name, b); down(b, () => k ? host(g) : solo(g)); }
    down(el('bgo', 'التحديات', box), challenges); down(el('bgo', 'الشطرنج', box), chess.menu); info.textContent = 'لكل مقصورة لعبتان، تنقّل لتجد الباقي';
  }
  function challenges() {
    screen('التحديات'); for (const [id, name] of CHALLENGES) { const b = el('bgcard', '', box); el('gn', name, b); down(b, () => host(byId(id))); }
    info.textContent = X.online() > 1 ? 'تصل دعوة لكل من في القطار' : 'العب وحدك، أو ادعُ أصحابك للقطار';
  }
  function onNet(id, who, m) {
    if (typeof m?.k === 'string' && m.k.startsWith('ch')) return chess.onNet(id, who, m);
    if (m?.k === 'inv') { const g = byId(m.g); if (!g?.group || typeof m.r !== 'string' || !Number.isFinite(m.seed)) return; const until = performance.now() + 8000; invite(`${who}: «${g.name}»`, () => join(g, m.r.slice(0, 12), m.seed, Math.max(0, until - performance.now())), 8000); }
    else if (m?.k === 'sc' && round && m.r === round.id && Number.isFinite(m.s)) { round.scores.set(id, { n: who, s: Math.max(0, Math.min(99999, m.s | 0)) }); table(); }
  }
  $('gmX').onclick = close; $('bGame').onclick = () => menu(X.car());
  return { menu, close, onNet, get open() { return $('gm').classList.contains('on'); } };
}
