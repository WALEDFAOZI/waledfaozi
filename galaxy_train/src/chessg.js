// الشطرنج: ضد القطار (ثلاثة مستويات) أو ضد لاعب معك أونلاين
import { Chess } from 'chess.js';
const GL = { k: '♚', q: '♛', r: '♜', b: '♝', n: '♞', p: '♟' }, VAL = { p: 100, n: 320, b: 330, r: 500, q: 900, k: 0 }, F = 'abcdefgh';
const el = (tag, cls, text, parent) => { const e = document.createElement(tag); e.className = cls; if (text) e.textContent = text; parent?.append(e); return e; };
const near = s => 7 - Math.abs(F.indexOf(s[0]) - 3.5) - Math.abs(+s[1] - 4.5);
const gain = m => (m.captured ? VAL[m.captured] : 0) + (m.promotion ? VAL[m.promotion] - 100 : 0) + (m.piece === 'k' ? 0 : (near(m.to) - near(m.from)) * (m.piece === 'p' || m.piece === 'n' ? 9 : 3));
const moves = g => g.moves({ verbose: true }).sort((a, b) => gain(b) - gain(a));
function search(g, d, a, b) {
  const L = moves(g); if (!L.length) return g.isCheck() ? -100000 - d : 0; if (!d) return 0;
  for (const m of L) { let v = gain(m); if (d > 1) { g.move(m); v -= search(g, d - 1, v - b, v - a); g.undo(); } if (v > a) a = v; if (a >= b) break; }
  return a;
}
export function best(g, depth) {
  let pick = null, top = -Infinity;
  for (const m of moves(g)) { g.move(m); let v = gain(m); if (g.isCheckmate()) v = 1e6; else if (g.isDraw()) v = 0; else v -= search(g, depth - 1, -Infinity, Infinity); g.undo(); v += Math.random() * (depth < 2 ? 140 : 12); if (v > top) { top = v; pick = m; } }
  return pick;
}

export function makeChess(X) {
  let S = null, invite = null;
  const $ = i => document.getElementById(i), id = () => Math.random().toString(36).slice(2, 9);
  const stop = () => { if (S?.online && !S.over) X.send({ k: 'chx', r: S.r }); S = null; invite = null; };
  function menu() {
    stop(); const box = X.screen('الشطرنج');
    for (const [t, d] of [['ضد القطار · سهل', 1], ['ضد القطار · متوسط', 2], ['ضد القطار · صعب', 3]]) el('button', 'bgo', t, box).onclick = () => start({ level: d, me: 'w' });
    el('button', 'bgcard', 'تحدَّ لاعبًا في القطار', box).onclick = () => { if (X.online() < 2) return X.info('لا يوجد لاعبون معك الآن'); invite = id(); X.send({ k: 'chi', r: invite }); X.info('أرسلنا التحدي.. أول من يقبل يلعب معك'); };
    X.info('أنت تبدأ بالأبيض ضد القطار');
  }
  function start(o) { invite = null; S = { g: new Chess(), sel: null, over: false, r: id(), ...o }; X.screen('الشطرنج'); draw(); }
  function status() {
    const g = S.g;
    if (S.left) return 'انسحب خصمك، الفوز لك';
    if (g.isCheckmate()) { return g.turn() === S.me ? 'كش مات.. خسرت' : 'كش مات! فزت'; }
    if (g.isDraw()) return 'تعادل';
    const turn = g.turn() === S.me ? 'دورك' : S.online ? `دور ${S.opp}` : 'القطار يفكّر…';
    return (g.isCheck() ? 'كش! ' : '') + turn;
  }
  function draw() {
    const box = X.box(); box.textContent = ''; const g = S.g, board = el('div', 'chess', '', box), flip = S.me === 'b', targets = S.sel ? g.moves({ square: S.sel, verbose: true }) : [], last = g.history({ verbose: true }).at(-1);
    for (let i = 0; i < 64; i++) {
      const row = flip ? 7 - (i / 8 | 0) : i / 8 | 0, col = flip ? 7 - i % 8 : i % 8, sq = F[col] + (8 - row), p = g.get(sq), c = el('button', 'sq' + ((row + col) % 2 ? ' dk' : ''), p ? GL[p.type] + '\ufe0e' : '', board);
      if (p) c.classList.add(p.color === 'w' ? 'pw' : 'pb');
      if (sq === S.sel) c.classList.add('sel'); else if (targets.some(m => m.to === sq)) c.classList.add('tgt'); else if (last && (last.from === sq || last.to === sq)) c.classList.add('last');
      c.onclick = () => tap(sq);
    }
    S.over = !!(S.left || g.isGameOver()); X.info(status());
    if (S.over) el('button', 'bgo', 'مباراة جديدة', box).onclick = menu;
  }
  function tap(sq) {
    const g = S.g; if (S.over || g.turn() !== S.me) return;
    const m = S.sel && g.moves({ square: S.sel, verbose: true }).find(m => m.to === sq);
    if (m) { g.move({ from: m.from, to: m.to, promotion: 'q' }); S.sel = null; X.tone(420); if (S.online) X.send({ k: 'chm', r: S.r, n: g.history().length, f: m.from, t: m.to }); draw(); if (!S.online && !S.over) reply(); return; }
    S.sel = g.get(sq)?.color === S.me ? sq : null; draw();
  }
  function reply() { const me = S; setTimeout(() => { if (S !== me) return; const m = best(S.g, S.level); if (!m) return; S.g.move(m); X.tone(330); draw(); }, 250); }
  // رسائل الشبكة: دعوة، قبول، بدء، نقلة، انسحاب
  function onNet(from, who, m) {
    if (typeof m.r !== 'string') return; const r = m.r.slice(0, 12);
    if (m.k === 'chi') X.invite(`${who} يتحدّاك في الشطرنج — اقبل`, () => { stop(); const nonce = id(); S = { wait: true, r, nonce, opp: who, oid: from }; X.screen('الشطرنج'); X.info('ننتظر بدء المباراة…'); X.send({ k: 'cha', r, x: nonce }); });
    else if (m.k === 'cha' && invite === r && typeof m.x === 'string') { X.send({ k: 'chs', r, x: m.x.slice(0, 12) }); start({ online: true, me: 'w', r, opp: who, oid: from }); }
    else if (!S || S.r !== r || S.oid !== from) { if (m.k === 'chs' && S?.wait && S.r === r) { S = null; X.screen('الشطرنج'); X.info('سبقك لاعب آخر إلى هذا التحدي'); } }
    else if (m.k === 'chs' && S.wait) { if (m.x === S.nonce) start({ online: true, me: 'b', r, opp: S.opp, oid: S.oid }); else { S = null; X.info('سبقك لاعب آخر إلى هذا التحدي'); } }
    else if (m.k === 'chm' && S.g && S.g.turn() !== S.me && m.n === S.g.history().length + 1) { try { S.g.move({ from: String(m.f), to: String(m.t), promotion: 'q' }); X.tone(330); draw(); } catch { } }
    else if (m.k === 'chx' && S.g && !S.over) { S.left = true; draw(); }
  }
  return { menu, stop, onNet };
}
