// حفظ التقدّم على حساب تيليجرام (CloudStorage): يتبع اللاعب من جهاز لآخر. خارج تيليجرام يبقى الحفظ على الجهاز فقط
import { post, inTg } from './tg.js';
const KEYS = /^(gst|glook|gsh|gopen|gown|gmine|gname|gmute|gb_[\w-]+)$/, PART = 4000;
const wait = new Map(); let seq = 0;
const area = {};
function answer(type, data) { if (type === 'safe_area_changed' || type === 'content_safe_area_changed') { try { area[type] = (typeof data === 'string' ? JSON.parse(data) : data).top || 0; const t = (area.safe_area_changed || 0) + (area.content_safe_area_changed || 0); const s = document.documentElement.style; t ? s.setProperty('--sat', t + 'px') : s.removeProperty('--sat'); } catch { } return; } if (type !== 'custom_method_invoked') return; try { const d = typeof data === 'string' ? JSON.parse(data) : data, f = wait.get(d.req_id); if (f) { wait.delete(d.req_id); f(d.error ? null : d.result); } } catch { } }
function listen() {
  const T = window.Telegram ||= {}; const W = T.WebView ||= {}; const old = W.receiveEvent; W.receiveEvent = (t, d) => { old?.(t, d); answer(t, d); };
  window.TelegramGameProxy ||= { receiveEvent: answer }; window.TelegramGameProxy_receiveEvent ||= answer;
  addEventListener('message', e => { if (e.source !== window.parent || e.origin !== 'https://web.telegram.org') return; try { const m = JSON.parse(e.data); answer(m.eventType, m.eventData); } catch { } });
}
const call = (method, params) => new Promise(done => { const req_id = 'c' + (++seq) + Math.random().toString(36).slice(2, 7); wait.set(req_id, done); setTimeout(() => wait.delete(req_id) && done(null), 6000); post('web_app_invoke_custom_method', { req_id, method, params }); });
const local = () => { const o = {}; for (let i = 0; i < localStorage.length; i++) { const k = localStorage.key(i); if (KEYS.test(k)) o[k] = localStorage.getItem(k); } return JSON.stringify(o, Object.keys(o).sort()); };

async function pull() {
  const m = await call('getStorageValues', { keys: ['m'] }); if (!m) return null;               // تعذّر الاتصال
  if (!m.m) return { ts: 0 };                                                                    // لا شيء محفوظ بعد
  const { ts, n } = JSON.parse(m.m), keys = Array.from({ length: n }, (_, i) => 'd' + i), r = await call('getStorageValues', { keys }); if (!r) return null;
  return { ts, blob: keys.map(k => r[k] || '').join('') };
}
async function push(blob, ts) {
  const parts = blob.match(new RegExp(`[\\s\\S]{1,${PART}}`, 'g')) || ['{}'];
  for (let i = 0; i < parts.length; i++) if (await call('saveStorageValue', { key: 'd' + i, value: parts[i] }) == null) return false;
  return await call('saveStorageValue', { key: 'm', value: JSON.stringify({ ts, n: parts.length }) }) != null;
}

export async function cloudSync() {
  if (!inTg) return; listen(); post('web_app_request_safe_area'); post('web_app_request_content_safe_area');
  // احتياط: إذا كانت اللعبة تملأ الشاشة كلها (أزرار تيليجرام فوقها) ولم يرسل التطبيق المسافة، ننزل الأعلى بمقدار ثابت
  const full = () => { if (area.safe_area_changed || area.content_safe_area_changed) return; const s = document.documentElement.style, f = matchMedia('(pointer:coarse)').matches && innerHeight > innerWidth && innerHeight >= screen.height * .93; f ? s.setProperty('--sat', '92px') : s.removeProperty('--sat'); };
  setTimeout(full, 1500); addEventListener('resize', () => setTimeout(full, 300));
  let c = null; try { c = await pull(); } catch { return; } if (!c) return;                      // لا نرفع شيئًا قبل أن نقرأ، حتى لا نمسح المحفوظ
  const mine = +localStorage.gts || 0; let last = local();
  if (c.blob && c.ts > mine) {
    const o = JSON.parse(c.blob); for (const k in o) if (KEYS.test(k) && typeof o[k] === 'string') localStorage.setItem(k, o[k]);
    localStorage.gts = c.ts; if (local() !== last) return location.reload(); last = local();
  } else if (c.ts < mine || (!c.ts && last !== '{}')) { const ts = mine || Date.now(); localStorage.gts = ts; if (!await push(last, ts)) last = ''; }
  let busy = false;
  const sync = async () => { const now = local(); if (busy || now === last) return; busy = true; const ts = Date.now(); localStorage.gts = ts; if (await push(now, ts)) last = now; busy = false; };
  setInterval(sync, 5000); addEventListener('visibilitychange', () => document.hidden && sync());
}
