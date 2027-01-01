// رمز صاحب اللعبة: يُكتب في «كود التخصيص» فيفتح النجوم السبع (لا يُحفظ الرمز نفسه هنا، بل بصمته)
const H = s => { let a = 0xdeadbeef, b = 0x41c6ce57; for (const c of s) { const k = c.codePointAt(0); a = Math.imul(a ^ k, 2654435761); b = Math.imul(b ^ k, 1597334677); } a = Math.imul(a ^ (a >>> 16), 2246822507) ^ Math.imul(b ^ (b >>> 13), 3266489909); b = Math.imul(b ^ (b >>> 16), 2246822507) ^ Math.imul(a ^ (a >>> 13), 3266489909); return 4294967296 * (2097151 & b) + (a >>> 0); };
const norm = s => s.replace(/[٠-٩]/g, d => '٠١٢٣٤٥٦٧٨٩'.indexOf(d)).replace(/[أإآ]/g, 'ا').replace(/[^\p{L}\p{N}]/gu, '');
export const hash = s => H(norm(s)), isOwner = s => hash(s) === 5612033610261951;
