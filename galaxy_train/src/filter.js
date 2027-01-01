// فلتر الدردشة: يحجب الشتائم الشائعة والروابط قبل عرض الرسالة عند كل لاعب
const BAD = ['كلب', 'حمار', 'حيوان', 'غبي', 'تافه', 'حقير', 'واطي', 'وسخ', 'قذر', 'زباله', 'خنزير', 'لعنه', 'العن', 'ملعون', 'كس', 'كسمك', 'طيز', 'زب', 'عرص', 'شرموط', 'شرموطه', 'قحبه', 'منيوك', 'نيك', 'انيك', 'خول', 'ديوث', 'متناك', 'fuck', 'shit', 'bitch', 'dick', 'pussy', 'asshole'];
const norm = w => w.toLowerCase().replace(/[\u064b-\u065f\u0640]/g, '').replace(/[أإآ]/g, 'ا').replace(/ة/g, 'ه').replace(/ى/g, 'ي').replace(/[^\p{L}\p{N}]/gu, '').replace(/(.)\1+/gu, '$1');
const SET = new Set(BAD.map(norm));
const bad = w => { const n = norm(w); if (!n) return false; for (const c of [n, n.replace(/^(يا|ال|و)/, ''), n.replace(/^(يا|و)?ال/, ''), n.replace(/(ك|كم|ه|ين)$/, '')]) if (SET.has(c)) return true; return false; };
export const clean = t => /(https?:\/\/|www\.|t\.me\/)/i.test(t) ? '(رابط محجوب)' : t.split(/(\s+)/).map(w => bad(w) ? '***' : w).join('');
