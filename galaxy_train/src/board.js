// متصدرو ألعاب البوت: لقطة يرفعها البوت إلى Supabase، واللعبة تقرأها فقط
import { NET } from './netcfg.js';
import { clip } from './net.js';
export function makeBoard() {
  const $ = i => document.getElementById(i), box = $('lbBox'), tabs = $('lbT'), info = $('lbI');
  let data = [], cur = 0;
  const note = t => { info.textContent = t; };
  function draw() {
    tabs.textContent = ''; box.textContent = '';
    data.forEach((k, i) => { const b = document.createElement('button'); b.className = 'chip' + (i === cur ? ' on' : ''); b.textContent = clip(k.t, 20); b.onclick = () => { cur = i; draw(); }; tabs.append(b); });
    (data[cur]?.rows || []).slice(0, 10).forEach((r, i) => { const row = document.createElement('div'); row.className = 'grow'; row.textContent = `${i + 1}. ${clip(r.n, 24)} — ${Number(r.s) || 0}`; box.append(row); });
  }
  async function open() {
    $('lb').classList.add('on'); data = []; draw(); note('… نحمّل');
    const { url, key } = globalThis.__NET || NET;
    try {
      const h = { apikey: key }; if (key.startsWith('eyJ')) h.Authorization = 'Bearer ' + key;
      const res = await fetch(url + '/rest/v1/leaderboard?id=eq.bot&select=data', { headers: h });
      const rows = res.ok ? await res.json() : [];
      data = Array.isArray(rows[0]?.data?.kinds) ? rows[0].data.kinds : []; cur = 0; draw();
      note(data.length ? 'أعلى عشرة في كل لعبة، من البوت' : 'لا توجد نتائج من البوت بعد');
    } catch { note('تعذّر الاتصال، حاول بعد قليل'); }
  }
  $('lbX').onclick = () => $('lb').classList.remove('on');
  $('bBoard').onclick = open;
  return { open };
}
