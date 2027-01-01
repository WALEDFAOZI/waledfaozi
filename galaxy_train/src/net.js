// اللعب أونلاين: كل قطار قناة لحظية تتّسع لعدد محدود، وإذا امتلأ انتقل اللاعب للقطار التالي
import { RealtimeClient } from '@supabase/realtime-js';
import { NET } from './netcfg.js';
const cfg = () => globalThis.__NET || NET;
export const MAX = 50;
export const TRAINS = 30;
export const netReady = () => !!(cfg().url && cfg().key);
const str = (v, n) => String(v ?? '').replace(/[\u0000-\u001f\u007f\u200b-\u200f\u202a-\u202e\u2066-\u2069]/g, ' ').trim().slice(0, n);
export const clip = str;
export function connect(on) {
  const { url, key } = cfg(), id = Math.random().toString(36).slice(2, 12), seen = new Map();
  const sock = new RealtimeClient(url.replace(/^http/, 'ws').replace(/\/+$/, '') + '/realtime/v1', { params: { apikey: key }, vsn: '1.0.0' });
  let ch, train = 1, tracked = false, dead = false;
  const send = (event, payload) => { if (ch?.state === 'joined' && tracked) ch.send({ type: 'broadcast', event, payload: { ...payload, id } }); };
  function enter() {
    tracked = false; const c = ch = sock.channel('train-' + train, { config: { broadcast: { self: false }, presence: { key: id } } });
    c.on('presence', { event: 'sync' }, () => {
      if (c !== ch || dead) return; const st = c.presenceState(), ids = Object.keys(st).filter(k => k !== id);
      if (!tracked) { if (ids.length >= MAX && train < TRAINS) { train++; sock.removeChannel(c); return enter(); } tracked = true; c.track(on.hello()); }
      for (const k of ids) { const v = st[k][st[k].length - 1], sig = JSON.stringify([v.n, v.l]); if (seen.get(k) !== sig) { seen.set(k, sig); on.join(k, v); } }
      for (const k of [...seen.keys()]) if (!st[k]) { seen.delete(k); on.leave(k); }
      on.count(seen.size + 1, train);
    });
    c.on('broadcast', { event: 'p' }, ({ payload }) => payload && seen.has(payload.id) && on.move(payload.id, payload));
    c.on('broadcast', { event: 'm' }, ({ payload }) => payload && seen.has(payload.id) && on.chat(payload.id, str(payload.t, 80)));
    c.on('broadcast', { event: 'g' }, ({ payload }) => payload && seen.has(payload.id) && on.game(payload.id, payload));
    c.subscribe(s => { if (c !== ch || dead) return; if (s === 'SUBSCRIBED') { if (tracked) c.track(on.hello()); } else if (s === 'CHANNEL_ERROR' || s === 'TIMED_OUT') on.count(0, train); });
  }
  enter();
  return {
    move: m => send('p', m), chat: t => send('m', { t: str(t, 80) }),
    game: m => send('g', m),
    update: () => { if (tracked && ch.state === 'joined') ch.track(on.hello()); },
    close: () => { dead = true; for (const k of seen.keys()) on.leave(k); seen.clear(); sock.removeAllChannels(); sock.disconnect(); },
  };
}
