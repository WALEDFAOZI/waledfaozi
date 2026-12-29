"""نصوص الواجهة بالعربية والإنجليزية."""
from __future__ import annotations

import random

from .config import CATEGORY_LABELS, CATEGORY_LABELS_EN

T: dict[str, dict[str, str]] = {
"ar": {
 "welcome": "أهلًا بك في <b>بوت اختبار الأوتاكو</b> 🎌\n\nاختبر معرفتك بالأنمي: أكثر من <b>1400 سؤال</b> من الأسهل للأصعب، وألعاب، وتحدٍّ يومي، ومواجهات ومسابقات في المجموعات والقنوات.\nتحصل على <b>تقييم من 10 ولقب ومستوى وإنجازات</b>!\n\nاختر طريقة اللعب:",
 "challenge_banner": "\n\n⚔️ <b>{name}</b> تحداك! حصل على <b>{score}/10</b> ويلقّب <b>{title}</b>.\nتقبل التحدي بنفس الأسئلة؟",
 "btn_full": "🎯 الاختبار الكامل", 
 "btn_sudden": "☠️ الموت المفاجئ", 
 "btn_lang": "🌐 English", "btn_accept": "✅ أقبل التحدي", "btn_back": "◀️ رجوع",
 "btn_stale": "هذا الزر قديم 🕒 اكتب /start (أو /admin) لقائمة جديدة", "btn_images": "🖼 شخصيات بالصور", "btn_suggest": "💡 اقترح سؤالًا",
 "sg_prompt": "💡 <b>اقترح سؤالًا للبوت!</b>\nأرسل <b>5 أسطر</b> في رسالة واحدة:\n1) السؤال\n2) الجواب الصحيح\n3-5) ثلاثة خيارات خاطئة\n\nمثال:\nمن هو مؤلف One Piece؟\nإييتشيرو أودا\nماساشي كيشيموتو\nأكيرا تورياما\nتيتي كوبو\n\nللإلغاء: /cancel",
 "sg_ok": "شكرًا! وصل اقتراحك للمراجعة 🙏 وإذا قُبل ستصلك رسالة.", 
 "sg_format": "لازم 5 أسطر بالضبط: السؤال، الجواب الصحيح، ثم 3 خيارات خاطئة. أعد المحاولة أو /cancel",
 "sg_len": "السؤال بين 10 و200 حرف، وكل خيار حتى 60 حرفًا. أعد المحاولة أو /cancel",
 "sg_dupopt": "الخيارات الأربعة لازم تكون مختلفة. أعد المحاولة أو /cancel",
 "sg_exists": "هذا السؤال موجود عندنا بالفعل 👍 جرّب سؤالًا آخر.",
 "sg_limit": "وصلت الحد اليومي للاقتراحات ({n}). جرّب غدًا 🙏",
 "sg_pending": "عندك {n} اقتراحات قيد المراجعة. انتظر حتى تُراجع ثم اقترح غيرها 🙏",
 "sg_accepted": "✅ تم قبول سؤالك وأضيف إلى البنك! شكرًا لمساهمتك 🙏\n«{q}»",
 
 "cat_menu": "📂 اختر التصنيف (10 أسئلة من الأسهل للأصعب):", "no_cats": "لا توجد تصنيفات كافية حاليًا.",
 "sub_required": "🔒 للمشاركة لازم تشترك أولًا في قناتنا {ch}\nاشترك ثم اضغط «تحققت».",
 "btn_subscribe": "📢 اشترك في القناة", "btn_checked": "✅ تحققت",
 "sub_no": "ما لقيتك مشترك بعد 🙁 اشترك ثم جرّب مرة ثانية", "sub_err": "تعذّر التحقق: البوت ليس أدمن في القناة",
 "sub_ok": "✅ تمام، أهلًا بك!",
 "sub_unverifiable": "⚠️ تعذّر التحقق من الاشتراك حاليًا. نبّه صاحب البوت: لازم يكون البوت مشرفًا (أدمن) في القناة.",
 "resume_prompt": "عندك اختبار غير مكتمل (وصلت للسؤال {n}/{t}).", "btn_resume": "▶️ كمّل", "btn_new": "🆕 ابدأ من جديد",
 "cooldown": "⏳ لازم تنتظر {m} دقيقة قبل اختبار كامل جديد.\nجرّب الوضع السريع ⚡ أو الألعاب 🎮 في الأثناء، أو راجع /stats و/top",
 "bank_short": "عذرًا، بنك الأسئلة لا يكفي لهذا الوضع حاليًا. جرّب لاحقًا.",
 "q_head": "🎌 <b>السؤال {n}/{t}</b>  ·  المستوى {lvl}/10", "timer": "⏱ {s}ث",
 "btn_stop": "⛔ إنهاء", "btn_next": "التالي ▶️", "timeout": "⏰ <b>انتهى الوقت!</b>\nالجواب الصحيح: <b>{ans}</b>",
 "toast_ok": "✅ صح!", "toast_bad": "❌ غلط — الجواب: {ans}", "toast_time": "⏰ انتهى الوقت", "toast_stale": "هذا السؤال لم يعد نشطًا",
 "stopped": "تم إيقاف الاختبار. ارجع متى ما حبيت! 🎌",
 "stop_confirm": "🛑 <b>تبي تلغي الاختبار؟</b>\nلن تُحتسب نتيجته.", "stop_yes": "🛑 نعم، ألغِ", "stop_no": "↩️ لا، أكمل",
 "cancel_done": "✅ تم الإلغاء: {what}", "cancel_nothing": "ما عندك شيء جارٍ لإلغائه 🙂 اكتب /start للقائمة",
 "w_quiz": "الاختبار", "w_game": "اللعبة", "w_input": "الإدخال المعلّق",
 "g_stop": "⛔ إنهاء اللعبة", "g_stopped": "تم إنهاء اللعبة. ارجع متى ما حبيت! 🎮",
 "btn_profile": "👤 ملفي", "btn_share_profile": "📤 شارك بطاقتي مع أصدقائك",
 
 "ab_group": "👥 أضفه لمجموعة", "ab_channel": "📢 أضفه لقناة",
 "prof_head": "👤 <b>ملف {name}</b>", "prof_best": "⭐ أفضل تقييم: <b>{best}/10</b> — {title}",
 "prof_rank": "🌍 ترتيبك العام: <b>#{rank}</b>", "prof_week": "📅 ترتيبك هذا الأسبوع: <b>#{rank}</b>",
 "prof_tests": "🎯 الاختبارات الكاملة: {n}", "prof_acc": "✅ دقتك الكلية: {pct}% ({ok}/{n})",
 "prof_sudden": "☠️ أفضل «موت مفاجئ»: {n}", "prof_cat": "💪 أقوى تصنيفاتك:",
 "prof_share": "🏆 {title} بـ {score}/10 في اختبار الأوتاكو! تقدر تغلبني؟ 👇",
 "fin_head": "🏁 <b>انتهى التقييم يا {name}!</b>", "res_score": "⭐ التقييم: <b>{score} / 10</b>", "res_title": "🏷 اللقب: <b>{title}</b>",
 "res_correct": "✅ الإجابات الصحيحة: {c}/{t}", "res_pct": "📊 أفضل من {p}% من اللاعبين", "res_cat": "<b>حسب التصنيف:</b>",
 "res_suspect": "⚠️ إجاباتك كانت سريعة جدًا؛ لن تُحتسب النتيجة في المتصدرين.",
 "res_nolb": "ℹ️ نتيجة هذا الوضع لا تدخل المتصدرين (الاختبار الكامل فقط).",
 "sudden_res": "☠️ <b>الموت المفاجئ</b>\nصمدت <b>{n}</b> سؤالًا متتاليًا وانتهت رحلتك عند المستوى {lvl}.\n🏅 رقمك القياسي: <b>{best}</b>",
 "sudden_perfect": "👑 ما أخطأت ولا مرة! أنهيت كل الأسئلة بلا خطأ.",
 "vs_head": "🆚 <b>النتيجة مقابل {name}</b>", "vs_line": "أنت: <b>{me}</b>  ·  {name}: <b>{them}</b>",
 "vs_win": "🔥 فزت بالتحدي!", "vs_lose": "😅 خسرت هالمرة… جرّب مرة ثانية", "vs_draw": "🤝 تعادل!",
 "vs_dm": "⚔️ <b>{name}</b> قبل تحداك!\nأنت: <b>{them}</b>  ·  {name}: <b>{me}</b>\n{verdict}",
 "vs_dm_win": "🔥 فزت!", "vs_dm_lose": "😅 خسرت هذه الجولة", "vs_dm_draw": "🤝 تعادل!",
 "btn_again": "🔁 اختبار جديد", "btn_menu": "🏠 القائمة", "btn_share": "📤 تحدَّ صديقك", "btn_report": "🚩 أبلغ عن سؤال",
 "share_text": "حصلت على {score}/10 وصرت «{title}» في بوت اختبار الأوتاكو! تقدر تغلبني بنفس الأسئلة؟",
 "ch_gone": "هذا التحدي لم يعد متاحًا.", "ch_self": "هذا تحديك أنت 😄 شاركه مع أصدقائك!",
 "ch_done": "سبق وخضت هذا التحدي ✅ نتيجتك: <b>{score}/10</b>",
 
 "lb_empty": "ما فيه متصدرين بعد، كن الأول! 🏆", 
 
 "stats": "📈 <b>إحصائياتك</b>\nأفضل تقييم: <b>{best}/10</b> ({title})\nالترتيب: #{rank}\nعدد الاختبارات الكاملة: {n}\nأفضل «موت مفاجئ»: {sd}\nآخر النتائج: {recent}",
 "no_tests": "ما أخذت أي اختبار كامل بعد. اضغط /start 🎌",
 "rp_pick": "🚩 اختر السؤال الذي تريد الإبلاغ عنه (الأسئلة التي أخطأت فيها):", "rp_none": "ما فيه أسئلة أخطأت فيها في هذا الاختبار 👌",
 "rp_reason": "ما المشكلة في هذا السؤال؟",
 "rr_0": "الجواب الصحيح غير صحيح", "rr_1": "السؤال غامض أو فيه أكثر من جواب", "rr_2": "المعلومة قديمة", "rr_3": "خطأ إملائي", "rr_4": "الصورة غير صحيحة",
 "rp_ok": "شكرًا! وصل بلاغك للمراجعة 🙏", "rp_dup": "أبلغت عن هذا السؤال من قبل.",
 "rp_limit": "وصلت الحد اليومي للبلاغات ({n}). جرّب غدًا.", "rp_closed": "هذه الجلسة لم تعد متاحة.",
 "lang_set": "تم ✅ اللغة: العربية", "help": "/start — القائمة\n/retry — اختبار جديد\n/stats — إحصائياتك\n/top — المتصدرون\n/weekly — تقييم الأسبوع\n/profile — ملفي\n/games — الألعاب\n/suggest — اقترح سؤالًا\n/stop — إلغاء أي اختبار/لعبة\n/lang — اللغة",
 # الألعاب
 "g_menu": "🎮 <b>ألعاب أخرى</b>\nاختر لعبة:\n\n🎌 <b>كت</b>: اكتب «كت» في أي محادثة، وتصلك سؤال عن الأنمي. كل كلمة «كت» سؤال جديد من بنك أكثر من ألف سؤال.", "g_tf": "✅❌ صح أم غلط", "g_ord": "📅 رتّب حسب سنة العرض",
 "g_tf_q": "✅❌ <b>صح أم غلط؟</b>  ({n}/{t})\n\n{s}", "g_true": "✅ صح", "g_false": "❌ غلط",
 "g_ord_q": "📅 <b>({n}/{t})</b> رتّب هذه الأعمال من الأقدم إلى الأحدث بالضغط عليها بالترتيب:\n\n{picked}",
 "g_reset": "↩️ إعادة الترتيب", "g_ok": "✅ صح!", "g_bad": "❌ غلط", "g_ord_ok": "✅ ترتيب صحيح!",
 "g_ord_bad": "❌ الترتيب الصحيح: {order}", "g_end": "🏁 <b>{title}</b>\nنتيجتك: <b>{score}/{total}</b>\n🏅 أفضل نتيجة لك: <b>{best}</b>",
 "g_char": "🕵️ خمّن الشخصية من وصفها", "g_quote": "💬 خمّن الأنمي من اقتباس",
 "g_char_q": "🕵️ <b>({n}/{t})</b> من هذه الشخصية؟\n\n{s}", "g_quote_q": "💬 <b>({n}/{t})</b> من أي أنمي هذا الاقتباس؟\n\n«{s}»",
 "g_again": "🔁 العب مرة ثانية", "g_stale": "هذه الجولة انتهت",
},
"en": {
 "welcome": "Welcome to the <b>Otaku Quiz Bot</b> 🎌\n\nTest your anime knowledge: <b>1400+ questions</b> from easy to hard, games, a daily challenge, duels and contests in groups and channels.\nYou get a <b>score out of 10, a title, a level and achievements</b>!\n\nPick a mode:",
 "challenge_banner": "\n\n⚔️ <b>{name}</b> challenged you! They scored <b>{score}/10</b> and are <b>{title}</b>.\nAccept the challenge with the same questions?",
 "btn_full": "🎯 Full test", 
 "btn_sudden": "☠️ Sudden death", 
 "btn_lang": "🌐 العربية", "btn_accept": "✅ Accept challenge", "btn_back": "◀️ Back",
 "btn_stale": "This button is outdated 🕒 Send /start (or /admin) for a fresh menu", "btn_images": "🖼 Character pics", "btn_suggest": "💡 Suggest a question",
 "sg_prompt": "💡 <b>Suggest a question for the bot!</b>\nSend <b>5 lines</b> in one message:\n1) The question\n2) The correct answer\n3-5) Three wrong options\n\nExample:\nWho wrote One Piece?\nEiichiro Oda\nMasashi Kishimoto\nAkira Toriyama\nTite Kubo\n\nTo cancel: /cancel",
 "sg_ok": "Thanks! Your suggestion was sent for review 🙏 You'll get a message if it's accepted.", 
 "sg_format": "I need exactly 5 lines: the question, the correct answer, then 3 wrong options. Try again or /cancel",
 "sg_len": "The question must be 10–200 characters and each option up to 60. Try again or /cancel",
 "sg_dupopt": "All four options must be different. Try again or /cancel",
 "sg_exists": "We already have that question 👍 Try another one.",
 "sg_limit": "You reached the daily suggestion limit ({n}). Try tomorrow 🙏",
 "sg_pending": "You have {n} suggestions waiting for review. Wait for them, then suggest more 🙏",
 "sg_accepted": "✅ Your question was accepted and added to the bank! Thanks for contributing 🙏\n“{q}”",
 
 "cat_menu": "📂 Pick a category (10 questions, easy → hard):", "no_cats": "Not enough categories yet.",
 "sub_required": "🔒 To play you must first join our channel {ch}\nJoin, then tap “I joined”.",
 "btn_subscribe": "📢 Join the channel", "btn_checked": "✅ I joined",
 "sub_no": "I can't see you in the channel yet 🙁 Join and try again", "sub_err": "Can't verify: the bot is not an admin of the channel",
 "sub_ok": "✅ Welcome aboard!",
 "sub_unverifiable": "⚠️ Can't verify your subscription right now. Tell the bot owner: the bot must be an admin of the channel.",
 "resume_prompt": "You have an unfinished test (question {n}/{t}).", "btn_resume": "▶️ Resume", "btn_new": "🆕 Start over",
 "cooldown": "⏳ Please wait {m} min before another full test.\nTry ⚡ Quick mode or 🎮 games meanwhile, or check /stats and /top",
 "bank_short": "Sorry, not enough questions for this mode yet. Try later.",
 "q_head": "🎌 <b>Question {n}/{t}</b>  ·  Level {lvl}/10", "timer": "⏱ {s}s",
 "btn_stop": "⛔ Stop", "btn_next": "Next ▶️", "timeout": "⏰ <b>Time's up!</b>\nCorrect answer: <b>{ans}</b>",
 "toast_ok": "✅ Correct!", "toast_bad": "❌ Wrong — answer: {ans}", "toast_time": "⏰ Time's up", "toast_stale": "This question is no longer active",
 "stopped": "Test stopped. Come back anytime! 🎌",
 "stop_confirm": "🛑 <b>Cancel this test?</b>\nIts result won't count.", "stop_yes": "🛑 Yes, cancel", "stop_no": "↩️ No, continue",
 "cancel_done": "✅ Cancelled: {what}", "cancel_nothing": "Nothing in progress to cancel 🙂 Send /start for the menu",
 "w_quiz": "the test", "w_game": "the game", "w_input": "the pending input",
 "g_stop": "⛔ End game", "g_stopped": "Game ended. Come back anytime! 🎮",
 "btn_profile": "👤 My profile", "btn_share_profile": "📤 Share my card with friends",
 
 "ab_group": "👥 Add to a group", "ab_channel": "📢 Add to a channel",
 "prof_head": "👤 <b>{name}'s profile</b>", "prof_best": "⭐ Best score: <b>{best}/10</b> — {title}",
 "prof_rank": "🌍 Overall rank: <b>#{rank}</b>", "prof_week": "📅 Rank this week: <b>#{rank}</b>",
 "prof_tests": "🎯 Full tests taken: {n}", "prof_acc": "✅ Overall accuracy: {pct}% ({ok}/{n})",
 "prof_sudden": "☠️ Best “sudden death”: {n}", "prof_cat": "💪 Your strongest categories:",
 "prof_share": "🏆 {title} with {score}/10 in Otaku Quiz! Think you can beat me? 👇",
 "fin_head": "🏁 <b>Test complete, {name}!</b>", "res_score": "⭐ Score: <b>{score} / 10</b>", "res_title": "🏷 Title: <b>{title}</b>",
 "res_correct": "✅ Correct answers: {c}/{t}", "res_pct": "📊 Better than {p}% of players", "res_cat": "<b>By category:</b>",
 "res_suspect": "⚠️ Your answers were suspiciously fast; this result won't count on the leaderboard.",
 "res_nolb": "ℹ️ This mode doesn't count for the leaderboard (full test only).",
 "sudden_res": "☠️ <b>Sudden death</b>\nYou survived <b>{n}</b> questions in a row and fell at level {lvl}.\n🏅 Your record: <b>{best}</b>",
 "sudden_perfect": "👑 Flawless! You cleared every question without a mistake.",
 "vs_head": "🆚 <b>Result vs {name}</b>", "vs_line": "You: <b>{me}</b>  ·  {name}: <b>{them}</b>",
 "vs_win": "🔥 You won the challenge!", "vs_lose": "😅 You lost this time… try again", "vs_draw": "🤝 It's a draw!",
 "vs_dm": "⚔️ <b>{name}</b> accepted your challenge!\nYou: <b>{them}</b>  ·  {name}: <b>{me}</b>\n{verdict}",
 "vs_dm_win": "🔥 You won!", "vs_dm_lose": "😅 You lost this round", "vs_dm_draw": "🤝 Draw!",
 "btn_again": "🔁 New test", "btn_menu": "🏠 Menu", "btn_share": "📤 Challenge a friend", "btn_report": "🚩 Report a question",
 "share_text": "I scored {score}/10 and became “{title}” in the Otaku Quiz Bot! Can you beat me on the same questions?",
 "ch_gone": "This challenge is no longer available.", "ch_self": "That's your own challenge 😄 Share it with friends!",
 "ch_done": "You already took this challenge ✅ Your score: <b>{score}/10</b>",
 
 "lb_empty": "No one on the board yet — be the first! 🏆", 
 
 "stats": "📈 <b>Your stats</b>\nBest score: <b>{best}/10</b> ({title})\nRank: #{rank}\nFull tests taken: {n}\nBest “sudden death”: {sd}\nRecent results: {recent}",
 "no_tests": "You haven't taken a full test yet. Tap /start 🎌",
 "rp_pick": "🚩 Pick the question you want to report (ones you got wrong):", "rp_none": "You got no questions wrong in this test 👌",
 "rp_reason": "What's wrong with this question?",
 "rr_0": "The correct answer is wrong", "rr_1": "Ambiguous / more than one answer", "rr_2": "Outdated info", "rr_3": "Typo", "rr_4": "The image is wrong",
 "rp_ok": "Thanks! Your report was sent for review 🙏", "rp_dup": "You already reported this question.",
 "rp_limit": "You reached the daily report limit ({n}). Try tomorrow.", "rp_closed": "This session is no longer available.",
 "lang_set": "Done ✅ Language: English", "help": "/start — menu\n/retry — new test\n/stats — your stats\n/top — leaderboard\n/weekly — weekly rating\n/profile — my profile\n/games — games\n/suggest — suggest a question\n/stop — cancel any test/game\n/lang — language",
 "g_menu": "🎮 <b>Other games</b>\nPick a game:\n\n🎌 <b>Kt</b>: type «كت» in any chat and get an anime question. Each «كت» gives a new question from a bank of 1000.", "g_tf": "✅❌ True or false", "g_ord": "📅 Order by release year",
 "g_tf_q": "✅❌ <b>True or false?</b>  ({n}/{t})\n\n{s}", "g_true": "✅ True", "g_false": "❌ False",
 "g_ord_q": "📅 <b>({n}/{t})</b> Order these from oldest to newest by tapping them in order:\n\n{picked}",
 "g_reset": "↩️ Reset", "g_ok": "✅ Correct!", "g_bad": "❌ Wrong", "g_ord_ok": "✅ Correct order!",
 "g_ord_bad": "❌ Correct order: {order}", "g_end": "🏁 <b>{title}</b>\nYour score: <b>{score}/{total}</b>\n🏅 Your best: <b>{best}</b>",
 "g_char": "🕵️ Guess the character", "g_quote": "💬 Guess the anime from a quote",
 "g_char_q": "🕵️ <b>({n}/{t})</b> Who is this character?\n\n{s}", "g_quote_q": "💬 <b>({n}/{t})</b> Which anime is this quote from?\n\n“{s}”",
 "g_again": "🔁 Play again", "g_stale": "This round is over",
},
}


def t(lang: str, key: str, **kw) -> str:
    s = T.get(lang, T["ar"]).get(key)
    if s is None:
        s = T["ar"][key]
    if isinstance(s, (list, tuple)):          # مجموعة جمل: نختار واحدة عشوائيًا فلا يتكرر الرد نفسه
        s = random.choice(s)
    return s.format(**kw) if kw else s


def cat_label(lang: str, cat: str) -> str:
    table = CATEGORY_LABELS_EN if lang == "en" else CATEGORY_LABELS
    return table.get(cat, cat)


# ═════════ نبرة بشرية وروح أوتاكو ═════════
# تتجاوز النصوص الجامدة أعلاه بجمل أدفأ وأقرب للكلام العادي، ومجموعات جمل (قوائم) تتبدّل عشوائيًا.
# نحافظ على نفس المتغيرات {name} {ans} ... وعلى الكلمات المفتاحية التي تعتمد عليها الاختبارات.
T["ar"].update({
 "mode_quick": "اختبار سريع",
 "welcome": "يا هلا والله {name}! 🎌\n\nهذا <b>بوت اختبار الأوتاكو</b>: تحسب نفسك تعرف الأنمي؟ خلنا نشوف! أكثر من 1400 سؤال تبدأ سهلة وتشتد معك، وألعاب وتحديات، وفي الآخر تاخذ تقييم من 10 ولقب ومستوى تفتخر فيهم.\nوالسؤال الصعب يوزن أكثر، فلا تستخف فيه 😏\n\n🎮 وفيه كمان <b>ألعاب أخرى</b>، و⚔️ <b>تحديات</b> مع أصحابك، و🏆 <b>مسابقات</b>، و📊 <b>ترتيب</b> لأفضل اللاعبين.\n\nوش تبي تلعب؟",
 "challenge_banner": "\n\n⚔️ <b>{name}</b> يتحداك! جاب <b>{score}/10</b> ولقبه «{title}».\nتجرؤ تواجهه بنفس الأسئلة؟",
 "toast_ok": ["✅ صح عليك!", "✅ كفو!", "✅ ناكاما! 💪", "✅ هذا هو!", "✅ ضربة معلم 🔥", "✅ ما شاء الله"],
 "toast_bad": ["❌ لا… الجواب: {ans}", "❌ قربت! الجواب: {ans}", "❌ أوه لا، الجواب: {ans}", "❌ مو هذا، الجواب: {ans}"],
 "toast_time": ["⏰ فات الوقت!", "⏰ الوقت خلص!"],
 "timeout": "⏰ <b>انتهى الوقت!</b>\nكان الجواب: <b>{ans}</b>",
 "fin_head": "🏁 خلصت يا {name}!",
 "cooldown": "تعبت؟ 😄 ارتاح {m} دقيقة وارجع للاختبار الكامل.\nوفي الأثناء جرّب الوضع السريع ⚡ أو الألعاب 🎮",
 "sub_required": "قبل ما نبدأ… اشترك في قناتنا {ch} 🙏\nاشترك ثم اضغط «تحققت».",
 "sub_ok": "✅ تمام، حيّاك الله!",
 "stopped": "طيب، وقفنا هنا. ارجع متى ما حبيت 🎌",
 "stop_confirm": "🛑 <b>تبي تلغي الاختبار؟</b>\nنتيجة هالجولة ما راح تنحسب.",
 "g_stopped": "وقفنا اللعبة. ارجع متى ما حبيت 🎮",
 "no_tests": "ما أخذت أي اختبار كامل بعد 🙂 اكتب /start وجرّب أول واحد.",
 "lb_empty": "ما فيه أحد بالقائمة بعد… كن أول واحد يكتب اسمه! 🏆",
 "sg_ok": "وصل اقتراحك 🙏 بنراجعه، وإذا انقبل بتوصلك رسالة منا.",
 "sg_limit": "وصلت الحد اليومي للاقتراحات ({n}). كمّل بكرة 🙏",
 "sg_exists": "هالسؤال موجود عندنا من قبل 👍 جرّب غيره.",
 "sg_accepted": "✅ تم قبول سؤالك وصار في البنك! ممتن لك 🙏\n«{q}»",
 "vs_win": "🔥 فزت بالتحدي! الهوكاغي يبارك لك", "vs_lose": "😅 خسرت هالجولة… الثأر في المرة الجاية!",
 "ch_gone": "هذا التحدي ما عاد موجود 😅", "ch_self": "هذا تحديك أنت 😄 أرسله لأصحابك!",
 "res_line_king": ["ما شاء الله… حتى ريوك يطلب منك نصيحة 🍎", "هذا مو أوتاكو، هذا موسوعة تمشي على قدمين 👑", "اكتب اسمك في الدفتر… بس لا تقتل أحد 😂"],
 "res_line_sensei": ["سينسي! طلابك يحتاجون دروسك 🥋", "مستوى يخلي الهوكاغي يفكر يتقاعد", "شوي وتلبس التاج… جرّب مرة ثانية 💪"],
 "res_line_seasoned": ["أوتاكو متمرس! بس فيه أسئلة تكسر الظهر 😅", "قريب من القمة، لا توقف الحين!", "معلوماتك تمام، ناقصك لمسة بس"],
 "res_line_otaku": ["أوتاكو صاعد! قدامك ماراثون أنمي طويل 📺", "مو بطّال أبدًا، كمّل!", "الأساس موجود، والباقي بالمشاهدة 😉"],
 "res_line_casual": ["مشاهد لطيف، بس الأنمي أوسع من كذا 😄", "فيه مجال تتحسن، وأنت قدها", "ما عليك، حتى الأبطال يبدؤون من تحت"],
 "res_line_noob": ["لا تزعل، حتى لوفي بدأ من الصفر 🍼", "شغّل Death Note وارجع لنا 😂", "الجولة الجاية أحسن، وعد!"],
 "sd_line_low": ["سقطت بدري… الدفتر ما رحمك ☠️", "جرّب مرة ثانية، الشجاع ما يستسلم"],
 "sd_line_mid": ["مو بطّال! بس الأسئلة الصعبة تنتظرك 😈", "قدرت تصمد، كمّل للأعلى"],
 "sd_line_high": ["وحش! ما أحد يوقفك 🔥", "هذا مستوى أبطال الشونن حقيقي"],
})
T["en"].update({
 "mode_quick": "Quick test",
 "welcome": "Hey {name}, welcome aboard! 🎌\n\nThink you know your anime? Let's find out! Four-choice questions that start easy and get nasty, and at the end you get a score out of 10 and a title worth bragging about.\nHard questions are worth more, so don't skip the boss fights 😏\n\n🎮 There are also <b>more games</b>, ⚔️ <b>challenges</b> with friends, 🏆 <b>contests</b> and a 📊 <b>leaderboard</b> of top players.\n\nWhat are we playing?",
 "challenge_banner": "\n\n⚔️ <b>{name}</b> challenges you! They scored <b>{score}/10</b> and hold the title “{title}”.\nDare to face them on the same questions?",
 "toast_ok": ["✅ Nice!", "✅ That's the one!", "✅ Nakama approved 💪", "✅ Boom!", "✅ Master move 🔥", "✅ Sugoi!"],
 "toast_bad": ["❌ Nope… answer: {ans}", "❌ So close! Answer: {ans}", "❌ Oh no, answer: {ans}", "❌ Not that one, answer: {ans}"],
 "toast_time": ["⏰ Too slow!", "⏰ Time's up!"],
 "timeout": "⏰ <b>Time's up!</b>\nThe answer was: <b>{ans}</b>",
 "fin_head": "🏁 All done, {name}!",
 "cooldown": "Tired already? 😄 Rest for {m} min before another full test.\nTry ⚡ Quick mode or 🎮 games meanwhile.",
 "sub_required": "Before we start… join our channel {ch} 🙏\nJoin, then tap “I joined”.",
 "sub_ok": "✅ Perfect, welcome aboard!",
 "stopped": "Alright, we stopped here. Come back anytime 🎌",
 "stop_confirm": "🛑 <b>Cancel this test?</b>\nThis round's result won't count.",
 "g_stopped": "Game stopped. Come back anytime 🎮",
 "no_tests": "You haven't taken a full test yet 🙂 Send /start and try your first one.",
 "lb_empty": "Nobody on the board yet… be the first to write your name! 🏆",
 "sg_ok": "Got your suggestion 🙏 We'll review it, and you'll hear from us if it's accepted.",
 "sg_exists": "We already have that one 👍 Try another!",
 "sg_accepted": "✅ Your question was accepted and is now in the bank! Thank you 🙏\n“{q}”",
 "vs_win": "🔥 You won the challenge! The Hokage approves", "vs_lose": "😅 You lost this round… revenge next time!",
 "ch_gone": "That challenge isn't around anymore 😅", "ch_self": "That's your own challenge 😄 Send it to your friends!",
 "res_line_king": ["Even Ryuk would ask you for advice 🍎", "That's not an otaku, that's a walking encyclopedia 👑", "Write your name in the notebook… but don't hurt anyone 😂"],
 "res_line_sensei": ["Sensei! Your students need your lessons 🥋", "The Hokage is thinking about retiring", "A little more and you wear the crown… go again 💪"],
 "res_line_seasoned": ["Seasoned otaku! A few questions still break backs 😅", "So close to the top, don't stop now!", "Solid knowledge, just a touch more"],
 "res_line_otaku": ["Rising otaku! A long anime marathon ahead 📺", "Not bad at all, keep going!", "The foundation is there, the rest is watch time 😉"],
 "res_line_casual": ["Nice casual viewer, but anime is bigger than this 😄", "Room to grow, and you've got it in you", "Don't worry, every hero starts at the bottom"],
 "res_line_noob": ["Don't sulk, even Luffy started from zero 🍼", "Go watch Death Note and come back 😂", "Next round will be better, promise!"],
 "sd_line_low": ["Fell early… the notebook showed no mercy ☠️", "Try again, the brave never give up"],
 "sd_line_mid": ["Not bad! The hard ones are waiting for you 😈", "You held on, now climb higher"],
 "sd_line_high": ["Beast mode! Nobody can stop you 🔥", "Real shonen protagonist energy"],
})


# ═════════ الدول والموقع ═════════
T["ar"].update({
 
 
 
 
})
T["en"].update({
 
 
 
 
})



# ═════════ الإبلاغ عن كل سؤال ═════════
T["ar"]["btn_report_q"] = "🚩 أبلغ"
T["en"]["btn_report_q"] = "🚩 Report"
T["ar"]["rp_pick"] = "🚩 اختر السؤال اللي فيه خطأ (✅ أجبته صح، ❌ أخطأت، ⏭ تخطّيته):"
T["en"]["rp_pick"] = "🚩 Pick the question with a mistake (✅ got it, ❌ missed, ⏭ skipped):"
T["ar"]["rp_ok"] = "شكرًا! وصل بلاغك للمراجعة 🙏"

# ── اقترح لي أنمي ──
GENRE_NAMES = {
    "action": ("أكشن", "Action"), "adventure": ("مغامرة", "Adventure"), "fantasy": ("خيال", "Fantasy"),
    "comedy": ("كوميديا", "Comedy"), "romance": ("رومانسي", "Romance"), "drama": ("دراما", "Drama"),
    "sports": ("رياضة", "Sports"), "mystery": ("غموض", "Mystery"), "thriller": ("إثارة", "Thriller"),
    "scifi": ("خيال علمي", "Sci-Fi"), "supernatural": ("خارق للطبيعة", "Supernatural"), "music": ("موسيقى", "Music"),
    "slice": ("شريحة من الحياة", "Slice of Life"), "psychological": ("نفسي", "Psychological"),
    "school": ("مدرسي", "School"), "family": ("عائلي", "Family"), "historical": ("تاريخي", "Historical"),
}
T["ar"].update({
    "btn_anime": "🎬 اقترح لي أنمي",
    "an_menu": "🎬 <b>اقترح لي أنمي</b>\nاختر ما يناسبك، أو اترك الأمر للحظ 🎲\n<i>قائمة منتقاة بعناية وبدون محتوى مبتذل.</i>",
    "an_surprise": "🎲 فاجئني", "an_family": "👨‍👩‍👧 مناسب للجميع", "an_genre": "🎭 حسب النوع", "an_len": "⏱ حسب الطول",
    "an_pick_genre": "🎭 اختر النوع:", "an_pick_len": "⏱ اختر الطول:",
    "an_len_film": "🎞 فيلم", "an_len_short": "⚡ قصير (حتى 26 حلقة)", "an_len_medium": "📺 متوسط (27–100)", "an_len_long": "🌊 طويل جدًا",
    "an_next": "🔄 اقتراح آخر", "an_back": "⬅️ القائمة",
    "an_empty": "ما لقيت شيئًا بهذه الشروط 😅 جرّب شرطًا آخر.",
    "an_rate_all": "🟢 مناسب للجميع", "an_rate_teen": "🟡 +13", "an_rate_mature": "🟠 +16",
    "an_f_genre": "🎭 النوع", "an_f_rate": "🔞 التصنيف", "an_f_info": "📊 المعلومات", "an_f_note": "⚠️ ملاحظة",
    "an_film": "🎬 فيلم · {m} دقيقة", "an_series": "📺 {s} · {e}",
    "an_seasons": "{n} موسم", "an_eps": "{n} حلقة", 
    "an_foot": "ℹ️ المعلومات تقريبية. إن لقيت خطأ اضغط 🚩",
    "an_rp_ok": "شكرًا! سنراجع هذا العمل 🙏",
})
T["en"].update({
    "btn_anime": "🎬 Suggest anime",
    "an_menu": "🎬 <b>Suggest me an anime</b>\nPick what suits you, or leave it to luck 🎲\n<i>A carefully curated list with no crude content.</i>",
    "an_surprise": "🎲 Surprise me", "an_family": "👨‍👩‍👧 All ages", "an_genre": "🎭 By genre", "an_len": "⏱ By length",
    "an_pick_genre": "🎭 Pick a genre:", "an_pick_len": "⏱ Pick a length:",
    "an_len_film": "🎞 Movie", "an_len_short": "⚡ Short (up to 26 eps)", "an_len_medium": "📺 Medium (27–100)", "an_len_long": "🌊 Very long",
    "an_next": "🔄 Another one", "an_back": "⬅️ Menu",
    "an_empty": "Nothing matches that 😅 Try another filter.",
    "an_rate_all": "🟢 All ages", "an_rate_teen": "🟡 13+", "an_rate_mature": "🟠 16+",
    "an_f_genre": "🎭 Genre", "an_f_rate": "🔞 Rating", "an_f_info": "📊 Info", "an_f_note": "⚠️ Note",
    "an_film": "🎬 Movie · {m} min", "an_series": "📺 {s} · {e}",
    "an_seasons": "{n} season(s)", "an_eps": "{n} episodes", 
    "an_foot": "ℹ️ Info is approximate. Spot a mistake? Tap 🚩",
    "an_rp_ok": "Thanks! We'll review this title 🙏",
})

T["ar"]["btn_channel"] = "💬 قناتنا"
T["en"]["btn_channel"] = "💬 Our channel"

T["ar"].update({
    "btn_invite": "👥 ادعُ أصدقاءك",
    "iv_head": "👥 <b>ادعُ أصدقاءك</b>\nتُحسب الدعوة بعد أن يكمل صديقك أول اختبار كامل ويشترك بالقناة، وتأخذ ألقابًا خاصة.",
    "iv_count": "📨 دعواتك المكتملة: {n}", "iv_badge": "🏅 لقبك: {b}", "iv_nobadge": "🏅 لا لقب بعد، أول دعوة تعطيك لقبًا!",
    "iv_next": "🎯 باقي {k} للقب {b}", "iv_btn": "📤 شارك الرابط",
    "iv_share": "تعال جرّب اختبار الأوتاكو، شف كم تجيب من 10 🔥",
    "iv_joined": "🎉 صديقك أكمل أول اختبار واشترك! دعواتك المكتملة: {n}", "iv_badge_up": "🏅 ترقّيت للقب: {b}",
})
T["en"].update({
    "btn_invite": "👥 Invite friends",
    "iv_head": "👥 <b>Invite friends</b>\nAn invite counts once your friend finishes a full test and joins the channel. Earn special badges.",
    "iv_count": "📨 Completed invites: {n}", "iv_badge": "🏅 Your badge: {b}", "iv_nobadge": "🏅 No badge yet, your first invite earns one!",
    "iv_next": "🎯 {k} more for {b}", "iv_btn": "📤 Share link",
    "iv_share": "Come try the Otaku Quiz, see what you score out of 10 🔥",
    "iv_joined": "🎉 Your friend finished a first test and joined! Completed invites: {n}", "iv_badge_up": "🏅 New badge: {b}",
})

T["ar"]["btn_games_menu"] = "🎮 الألعاب"
T["en"]["btn_games_menu"] = "🎮 Games"
T["ar"]["more_menu"] = "⚙️ المزيد: إحصائياتي، الاقتراحات، اللغة."
T["en"]["more_menu"] = "⚙️ More: my stats, suggestions, language."

T["ar"]["pf_visit"] = "\n\n👤 شارك معك <b>{name}</b> ملفه: أفضل تقييم <b>{score}</b>/10 — {title}\nتقدر تتفوّق عليه؟ 😏"
T["en"]["pf_visit"] = "\n\n👤 <b>{name}</b> shared their profile: best score <b>{score}</b>/10 — {title}\nThink you can beat it?? 😏"
T["ar"]["btn_try_too"] = "🎯 جرّب أنت"
T["en"]["btn_try_too"] = "🎯 Try it too"

T["ar"]["sub_left"] = "⚠️ لازم تكون مشتركًا في القناة عشان تكمل. اشترك ثم اضغط «تحققت»."
T["en"]["sub_left"] = "⚠️ You must be subscribed to the channel to continue. Join, then tap “I joined”."

T["ar"].update({
    "btn_daily": "📅 التحدي اليومي", "dy_open": "📅 افتح التحدي",
    "dy_menu": "📅 <b>التحدي اليومي</b>\n🔥 سلسلتك: <b>{streak}</b> يوم · الأفضل: {best}\n\n❓ سؤال اليوم: {q}\n🎯 تحدي اليوم (5 أسئلة): {d}\n\nنفس الأسئلة لكل اللاعبين، وتتجدد منتصف الليل (توقيت مكة).",
    "dy_done": "✅ خلّصته", "dy_todo": "⏳ متاح",
    "dy_btn_q": "❓ سؤال اليوم", "dy_btn_d": "🎯 تحدي اليوم", "dy_btn_lb": "🏆 متصدرو اليوم",
    "dy_rm_on": "🔔 التذكير: يعمل (اضغط للإيقاف)", "dy_rm_off": "🔕 التذكير: متوقف (اضغط للتفعيل)",
    "dy_rm_set_on": "🔔 تمام! أذكّرك مرة واحدة بالمساء إن ما لعبت.", "dy_rm_set_off": "🔕 أوقفت التذكير.",
    "dy_remind_off": "🔕 أوقف التذكير",
    "dy_remind_streak": "🔥 سلسلتك {n} يوم في خطر! لسّا ما لعبت تحدي اليوم، لحقها قبل منتصف الليل.",
    "dy_remind_new": "📅 تحدي اليوم جاهز، 5 أسئلة بس! تعال شوف كم تجيب.",
    "dy_played": "📅 لعبت هذا اليوم. ارجع بكرة لتحدٍّ جديد 😉",
    "dy_res_q": "❓ <b>سؤال اليوم</b>\n{r}\n📊 {p}% من اللاعبين جاوبوه صح اليوم ({n} لاعب)",
    "dy_res_q_solo": "❓ <b>سؤال اليوم</b>\n{r}",
    "dy_right": "✅ إجابتك صحيحة!", "dy_wrong": "❌ إجابتك غلط، بس السلسلة محفوظة!",
    "dy_res_d": "🎯 <b>تحدي اليوم</b>\nنتيجتك: <b>{c}/{n}</b> · ⏱ {s} ث\n🏅 ترتيبك اليوم: {rank}",
    "dy_streak_now": "🔥 السلسلة: {n} يوم", "dy_streak_ms": "🎉 إنجاز! {n} يوم متواصل!",
    "dy_board_empty": "ما فيه نتائج لسا. كن الأول! 💪",
    "du_btn": "⚔️ تحدَّ صديقًا", "du_wait": "⚔️ انتهيت: <b>{c}/{n}</b>\nأرسل الرابط لصديقك ليلعب نفس الأسئلة، وأبلغك بالنتيجة.",
    "du_share_btn": "📤 أرسل لصديق", "du_share_text": "⚔️ تحدّاك في 7 أسئلة أنمي، تقدر تغلبني؟",
    "du_invite": "\n\n⚔️ <b>{name}</b> يتحداك في 7 أسئلة! نتيجته تظهر بعد ما تخلّص.",
    "du_accept": "⚔️ أقبل التحدي", "du_unavail": "هذا التحدي لم يعد متاحًا (انتهى أو أخذه شخص آخر).",
    "du_result": "⚔️ <b>نتيجة المواجهة</b>\n{a}: <b>{sa}/{n}</b>\n{b}: <b>{sb}/{n}</b>\n\n{v}",
    "du_win": "🏆 فاز {w}!", "du_draw": "🤝 تعادل!",
})
T["en"].update({
    "btn_daily": "📅 Daily challenge", "dy_open": "📅 Open challenge",
    "dy_menu": "📅 <b>Daily challenge</b>\n🔥 Your streak: <b>{streak}</b> days · Best: {best}\n\n❓ Question of the day: {q}\n🎯 Daily challenge (5 questions): {d}\n\nSame questions for everyone, resets at midnight (Mecca time).",
    "dy_done": "✅ done", "dy_todo": "⏳ available",
    "dy_btn_q": "❓ Question of the day", "dy_btn_d": "🎯 Daily challenge", "dy_btn_lb": "🏆 Today's top",
    "dy_rm_on": "🔔 Reminder: on (tap to turn off)", "dy_rm_off": "🔕 Reminder: off (tap to turn on)",
    "dy_rm_set_on": "🔔 Done! One evening reminder if you haven't played.", "dy_rm_set_off": "🔕 Reminder turned off.",
    "dy_remind_off": "🔕 Turn off reminders",
    "dy_remind_streak": "🔥 Your {n}-day streak is at risk! You haven't played today's challenge, hurry before midnight.",
    "dy_remind_new": "📅 Today's challenge is ready, just 5 questions! See what you score.",
    "dy_played": "📅 You've played today. Come back tomorrow for a new one 😉",
    "dy_res_q": "❓ <b>Question of the day</b>\n{r}\n📊 {p}% of players got it right today ({n} players)",
    "dy_res_q_solo": "❓ <b>Question of the day</b>\n{r}",
    "dy_right": "✅ Correct!", "dy_wrong": "❌ Wrong, but your streak is safe!",
    "dy_res_d": "🎯 <b>Daily challenge</b>\nYour score: <b>{c}/{n}</b> · ⏱ {s}s\n🏅 Today's rank: {rank}",
    "dy_streak_now": "🔥 Streak: {n} days", "dy_streak_ms": "🎉 Milestone! {n} days in a row!",
    "dy_board_empty": "No results yet. Be the first! 💪",
    "du_btn": "⚔️ Challenge a friend", "du_wait": "⚔️ Done: <b>{c}/{n}</b>\nSend the link to a friend so they play the same questions, and I'll tell you the result.",
    "du_share_btn": "📤 Send to a friend", "du_share_text": "⚔️ I challenge you to 7 anime questions, can you beat me?",
    "du_invite": "\n\n⚔️ <b>{name}</b> challenges you to 7 questions! Their score is revealed after you finish.",
    "du_accept": "⚔️ Accept the challenge", "du_unavail": "This challenge is no longer available (finished or taken).",
    "du_result": "⚔️ <b>Duel result</b>\n{a}: <b>{sa}/{n}</b>\n{b}: <b>{sb}/{n}</b>\n\n{v}",
    "du_win": "🏆 {w} wins!", "du_draw": "🤝 It's a draw!",
})

T["ar"]["btn_rank"] = "🏆 الترتيب"
T["en"]["btn_rank"] = "🏆 Rankings"

T["ar"].update({
                "lt_daily_head": "📅 <b>متصدرو تحدي اليوم</b>", })
T["en"].update({
                "lt_daily_head": "📅 <b>Today's daily challenge top</b>", })

T["ar"].update({
    "lbm_text": "🏆 <b>الترتيب</b>\nاختر القسم اللي تبي تشوفه:\n\n🎯 <b>الاختبار</b> — أعلى تقييم من 10 (عام وأسبوعي)\n☠️ <b>الموت المفاجئ</b> — أطول سلسلة إجابات صحيحة\n🎮 <b>الألعاب</b> — أعلى نتيجة في كل لعبة\n📅 <b>اليومي</b> — متصدرو تحدي اليوم",
    
    
    
    
})
T["en"].update({
    "lbm_text": "🏆 <b>Rankings</b>\nPick a section:\n\n🎯 <b>Test</b> — best score out of 10 (overall & weekly)\n☠️ <b>Sudden death</b> — longest correct streak\n🎮 <b>Games</b> — best score in each game\n📅 <b>Daily</b> — today's challenge leaders",
    
    
    
    
})

T["ar"].update({
    "gpk_quiz": "🎯 أسئلة عامة", "gpk_sudden": "☠️ الموت المفاجئ", "gpk_tf": "✅❌ صح أو غلط",
    "gpk_song": "🎵 خمّن الأغنية", "gpk_char": "🕵️ من الشخصية؟", "gpk_quote": "💬 من قال؟",
    "gpk_ord": "📅 أيّها أقدم؟", "gpk_images": "🖼 أسئلة صور", "gpm_xo": "❌⭕ إكس أو", "gpm_rps": "✊ حجرة ورقة مقص", "gpm_c4": "🔴🟡 أربعة في صف", "gpm_top": "🏆 الترتيب",
    "gp_menu": "🎮 <b>لعبة جماعية</b>\nاختر نوع اللعبة (لصاحب الأمر أو أدمن المجموعة):",
    "gp_lobby": "🎮 <b>{kind}</b>\n\n⏳ تبدأ بعد <b>{left}</b> ثانية — اضغط «شارك»!\n👥 المنضمون ({n}): {names}\n<i>يلزم {min} لاعبين على الأقل.</i>",
    "gp_join": "✋ شارك", "gp_start_now": "▶️ ابدأ الآن", "gp_cancel": "❌ إلغاء",
    "gp_started": "🚀 بدأت اللعبة! اللاعبون ({n}): {names}",
    "gp_round": "❓ <b>سؤال {n}/{t}</b> · ⏱ {s} ث", "gp_answered": "أجاب {a} من {n}",
    "gp_reveal": "✅ <b>سؤال {n}/{t}</b> — الجواب: <b>{a}</b>", "gp_nobody": "😅 ما أحد جاوب صح", "gp_and_more": "…و{n} آخرين صح",
    "gp_out": "خرجوا",
    "gp_final": "🏁 <b>انتهت اللعبة!</b>\n{w}\n\n{rows}\n\n<i>لعبة جديدة: /play</i>",
    "gp_winner": "الفائز: {w}", "gp_nowinner": "ما فيه فائز هالمرة 🤷",
    "gp_too_few": "❌ ما اكتمل العدد (يلزم {min} لاعبين على الأقل). جرّب مرة ثانية بـ /play", "gp_no_rounds": "⚠️ ما قدرت أجهّز أسئلة لهذه اللعبة الآن.",
    "gp_stopped": "⛔ تم إيقاف اللعبة.", "gp_busy": "⏳ فيه لعبة شغالة الآن في المجموعة. (للإيقاف: /gstop)",
    "gp_cooldown": "⏱ انتظر {s} ثانية قبل لعبة جديدة.", "gp_disabled": "ألعاب المجموعات متوقفة حاليًا.",
    "gp_host_only": "هذا الزر لصاحب الأمر أو أدمن المجموعة فقط.", "gp_gone": "هذه اللعبة انتهت أو غير موجودة.",
    "gp_already": "أنت منضم ✅", "gp_full": "اكتمل العدد الأقصى للاعبين.", "gp_joined": "انضممت ✅ استعد!",
    "gp_late": "انتهى وقت هذا السؤال ⌛", "gp_not_in": "ما انضممت لهذه اللعبة، انضم في اللعبة القادمة 😉",
    "gp_you_out": "خرجت من اللعبة 💀", "gp_changed_no": "سجّلت إجابتك من قبل ✅", "gp_got": "✅ تسجّلت إجابتك",
    "gp_song_q": "🎵 أي أنمي هذه الأغنية؟ <b>{s}</b>", "gp_char_q": "🕵️ من هي الشخصية؟ {s}", "gp_quote_q": "💬 من قال هذا الاقتباس؟ {s}",
    "gp_ord_q": "📅 أيّ هذه الأعمال عُرض أولًا؟",
    "gp_top": "🏆 <b>متصدرو المجموعة</b>\n\n📅 <b>هذا الأسبوع</b>\n{week}\n\n🌍 <b>كل الأوقات</b>\n{all}",
    "gp_lang_set": "🌐 لغة ألعاب المجموعة: العربية.",
    "gp_help": "🎌 <b>اختبار الأوتاكو</b>\nللعب مع الأصدقاء هنا اكتب /play أو أحد الأوامر: /quiz /sudden /tf /char /quote /order /images\n/gtop متصدرو المجموعة · /gstop إيقاف اللعبة · /glang تغيير اللغة (للأدمن)\nولاختبارك الشخصي افتح البوت بالخاص.",
    "gp_open_private": "💬 افتح البوت بالخاص",
})
T["en"].update({
    "gpk_quiz": "🎯 General quiz (10)", "gpk_sudden": "☠️ Sudden death (last one standing)", "gpk_tf": "✅❌ True or false",
    "gpk_song": "🎵 Guess the anime from the song", "gpk_char": "🕵️ Who's the character?", "gpk_quote": "💬 Who said it?",
    "gpk_ord": "📅 Which came first?", "gpk_images": "🖼 Image questions",
    "gp_menu": "🎮 <b>Group game</b>\nPick a game type (command sender or group admins only):",
    "gp_lobby": "🎮 <b>{kind}</b>\n\n⏳ Starts in <b>{left}</b>s — tap “Join”!\n👥 Players ({n}): {names}\n<i>At least {min} players needed.</i>",
    "gp_join": "✋ Join", "gp_start_now": "▶️ Start now", "gp_cancel": "❌ Cancel",
    "gp_started": "🚀 Game on! Players ({n}): {names}",
    "gp_round": "❓ <b>Question {n}/{t}</b> · ⏱ {s}s", "gp_answered": "{a} of {n} answered",
    "gp_reveal": "✅ <b>Question {n}/{t}</b> — Answer: <b>{a}</b>", "gp_nobody": "😅 Nobody got it right", "gp_and_more": "…and {n} more got it",
    "gp_out": "Out",
    "gp_final": "🏁 <b>Game over!</b>\n{w}\n\n{rows}\n\n<i>New game: /play</i>",
    "gp_winner": "Winner: {w}", "gp_nowinner": "No winner this time 🤷",
    "gp_too_few": "❌ Not enough players (need at least {min}). Try again with /play", "gp_no_rounds": "⚠️ Couldn't prepare questions right now.",
    "gp_stopped": "⛔ Game stopped.", "gp_busy": "⏳ A game is already running here. (Stop it: /gstop)",
    "gp_cooldown": "⏱ Wait {s}s before a new game.", "gp_disabled": "Group games are currently off.",
    "gp_host_only": "Only the command sender or a group admin can use this.", "gp_gone": "That game is over or doesn't exist.",
    "gp_already": "You're in ✅", "gp_full": "The game is full.", "gp_joined": "Joined ✅ get ready!",
    "gp_late": "Time's up for this question ⌛", "gp_not_in": "You didn't join this game, join the next one 😉",
    "gp_you_out": "You're out 💀", "gp_changed_no": "Your answer is already in ✅", "gp_got": "✅ Answer recorded",
    "gp_song_q": "🎵 Which anime is this song from? <b>{s}</b>", "gp_char_q": "🕵️ Who's the character? {s}", "gp_quote_q": "💬 Who said this quote? {s}",
    "gp_ord_q": "📅 Which of these aired first?",
    "gp_top": "🏆 <b>Group leaderboard</b>\n\n📅 <b>This week</b>\n{week}\n\n🌍 <b>All time</b>\n{all}",
    "gp_lang_set": "🌐 Group games language: English.",
    "gp_help": "🎌 <b>Otaku Quiz</b>\nTo play with friends here use /play or: /quiz /sudden /tf /char /quote /order /images\n/gtop group leaderboard · /gstop stop the game · /glang switch language (admins)\nFor your personal test open the bot in private.",
    "gp_open_private": "💬 Open the bot in private",
})

T["ar"].update({
    "lbm_text": "🏆 <b>الترتيب</b>\nاختر المدة:\n\n🌍 <b>العام</b> — أفضل نتيجة لكل لاعب على الإطلاق\n📅 <b>الأسبوعي</b> — يتصفّر كل أحد 00:00 (توقيت مكة)\n☀️ <b>اليوم</b> — يتصفّر كل منتصف ليل",
    "lbp_a": "🌍 العام", "lbp_w": "📅 الأسبوعي", "lbp_d": "☀️ اليوم",
    "lbp_s_a": "🌍 العام", "lbp_s_w": "📅 الأسبوعي", "lbp_s_d": "☀️ اليوم",
    "lbt_head_a": "🌍 <b>الترتيب العام</b>\nاختر النوع:", "lbt_head_w": "📅 <b>الترتيب الأسبوعي</b>\nاختر النوع:", "lbt_head_d": "☀️ <b>ترتيب اليوم</b>\nاختر النوع:",
    "lbt_dc": "⚡ تحدي اليوم", "lbt_q": "🎯 الاختبار", "lbt_s": "☠️ الموت المفاجئ", "lbt_tf": "✅❌ صح أم غلط", "lbt_song": "🎵 الأغنية",
    "lbt_ord": "📅 رتّب بالسنة", "lbt_char": "🕵️ الشخصية", "lbt_quote": "💬 الاقتباس",
    "lb_title": "🏆 <b>{p} · {k}</b>", "lb_back_types": "⬅️ الأنواع", "lb_back_period": "🏆 المدة",
})
T["en"].update({
    "lbm_text": "🏆 <b>Rankings</b>\nPick a period:\n\n🌍 <b>Overall</b> — each player's best ever\n📅 <b>Weekly</b> — resets every Sunday 00:00 (Mecca time)\n☀️ <b>Today</b> — resets every midnight",
    "lbp_a": "🌍 Overall (all time)", "lbp_w": "📅 Weekly", "lbp_d": "☀️ Today",
    "lbp_s_a": "🌍 Overall", "lbp_s_w": "📅 Weekly", "lbp_s_d": "☀️ Today",
    "lbt_head_a": "🌍 <b>Overall ranking</b>\nPick a type:", "lbt_head_w": "📅 <b>Weekly ranking</b>\nPick a type:", "lbt_head_d": "☀️ <b>Today's ranking</b>\nPick a type:",
    "lbt_dc": "⚡ Daily challenge", "lbt_q": "🎯 Test", "lbt_s": "☠️ Sudden death", "lbt_tf": "✅❌ True/False", "lbt_song": "🎵 Song",
    "lbt_ord": "📅 Order by year", "lbt_char": "🕵️ Character", "lbt_quote": "💬 Quote",
    "lb_title": "🏆 <b>{p} · {k}</b>", "lb_back_types": "⬅️ Types", "lb_back_period": "🏆 Period",
})

T["ar"].update({
    "btn_group": "👥 تحدٍّ في مجموعة",
    "gpm_text": "👥 <b>تحدٍّ في مجموعة</b>\n1️⃣ اضغط الزر واختر المجموعة (يُضاف البوت إليها)\n2️⃣ أعطه صلاحية إرسال الرسائل\n3️⃣ اكتب <b>/play</b> في المجموعة وتبدأ اللعبة بعد 30 ثانية!\n\n<b>الأوامر الأساسية:</b>\n▶️ <b>/play</b> تبدأ لعبة\n⏹ <b>/stop</b> توقف أي لعبة شغالة\n🏆 <b>/gtop</b> ترتيب المجموعة\n\n<i>إذا كان البوت موجودًا في المجموعة، اكتب /play مباشرة.</i>",
    "gpm_btn": "➕ اختر المجموعة", "gp_top_btn": "🏆 ترتيب المجموعة",
    "gp_top": "🏆 <b>متصدرو المجموعة</b>\n<i>🏆 انتصارات · 🎮 ألعاب · ⭐ نقاط</i>\n\n📅 <b>هذا الأسبوع</b>\n{week}\n\n🌍 <b>كل الأوقات</b>\n{all}",
    "gp_top_plain": "🏆 متصدرو المجموعة (🏆 انتصارات · 🎮 ألعاب · ⭐ نقاط)\n{all}",
})
T["en"].update({
    "btn_group": "👥 Group challenge",
    "gpm_text": "👥 <b>Challenge in a group</b>\n1️⃣ Tap the button and pick the group (the bot gets added)\n2️⃣ Give it permission to send messages\n3️⃣ Type <b>/play</b> in the group and the game starts in 30 seconds!\n\n<b>Main commands:</b>\n▶️ <b>/play</b> start a game\n⏹ <b>/stop</b> stop any running game\n🏆 <b>/gtop</b> group ranking\n\n<i>If the bot is already in the group, just type /play.</i>",
    "gpm_btn": "➕ Pick a group", "gp_top_btn": "🏆 Group ranking",
    "gp_top": "🏆 <b>Group leaderboard</b>\n<i>🏆 wins · 🎮 games · ⭐ points</i>\n\n📅 <b>This week</b>\n{week}\n\n🌍 <b>All time</b>\n{all}",
    "gp_top_plain": "🏆 Group leaderboard (🏆 wins · 🎮 games · ⭐ points)\n{all}",
})

T["ar"].update({
    "btn_channel_game": "📢 تحدٍّ في قناة",
    "ch_intro": "📢 <b>تحدٍّ في قناة</b>\n1️⃣ اضغط «اختر القناة» وأضف البوت أدمن (نشر + تعديل + حذف رسائل)\n2️⃣ بعدها يصلك هنا اختيار نوع اللعبة\n\n<i>القناة مضافة سابقًا؟ اكتب /play في القناة (سأحذف منشورك وأرسل لك القائمة هنا)، أو اختر من قنواتك أدناه.</i>",
    "ch_add_btn": "➕ اختر القناة", "ch_linked": "📢 القناة: <b>{title}</b>\nاختر نوع المسابقة:",
    "ch_rights_warn": "⚠️ البوت يحتاج صلاحية <b>نشر الرسائل وتعديلها</b> في القناة حتى تعمل المسابقة.",
    "ch_publish_fail": "ما قدرت أنشر في القناة. تأكد أن البوت أدمن فيها بصلاحية نشر وتعديل الرسائل.",
    "ch_started_toast": "🚀 نُشرت غرفة المشاركة في القناة!",
    "ch_started": "✅ نُشرت المسابقة في القناة. المشاركة مفتوحة 3 دقائق.\nتحكّم من هنا:",
    "gp_lobby_ch": "🎮 <b>مسابقة: {kind}</b>\n\n⏳ تبدأ بعد <b>{left}</b> ثانية — اضغط «شارك»!\n👥 المشاركون: <b>{n}</b>{names}\n<i>سؤال كل 30 ثانية، والأسرع يكسب نقاطًا أكثر.</i>",
})
T["en"].update({
    "btn_channel_game": "📢 Channel challenge",
    "ch_intro": "📢 <b>Challenge in a channel</b>\n1️⃣ Tap “Pick channel” and add the bot as admin (post + edit + delete messages)\n2️⃣ Then you'll get the game type menu here\n\n<i>Bot already in your channel? Type /play there (I'll delete your post and send the menu here), or pick from your channels below.</i>",
    "ch_add_btn": "➕ Pick a channel", "ch_linked": "📢 Channel: <b>{title}</b>\nPick the contest type:",
    "ch_rights_warn": "⚠️ The bot needs permission to <b>post and edit messages</b> in the channel.",
    "ch_publish_fail": "I couldn't post in the channel. Make sure the bot is an admin with post & edit rights.",
    "ch_started_toast": "🚀 The join post is live in the channel!",
    "ch_started": "✅ The contest is posted in the channel. Joining is open for 3 minutes.\nControl it here:",
    "gp_lobby_ch": "🎮 <b>Contest: {kind}</b>\n\n⏳ Starts in <b>{left}</b>s — tap “Join”!\n👥 Players: <b>{n}</b>{names}\n<i>A question every 30s; faster answers earn more points.</i>",
})
for L in ("ar", "en"):
    T[L]["gp_final"] = T[L]["gp_final"].replace("{w}\n\n{rows}", "{w}\n👥 {n}\n\n{rows}")

T["ar"]["gp_join_ch"] = "✋ شارك"
T["en"]["gp_join_ch"] = "✋ Participate"
T["ar"]["gp_joined_ch"] = "✅ تم تسجيل مشاركتك! انتظر بداية الأسئلة"
T["en"]["gp_joined_ch"] = "✅ You're in! Wait for the questions to start"

T["ar"].update({
    "ch_test_btn": "🔧 تجربة النشر", "ch_test_ok": "✅ البوت ينشر ويحذف في القناة بشكل سليم.",
    "ch_test_ok_nodel": "⚠️ البوت ينشر لكن لا يستطيع الحذف: فعّل له صلاحية «حذف الرسائل».",
    "ch_open_pm": "📩 لإكمال المسابقة افتح البوت بالخاص أولًا: @{me} ثم أعد كتابة /play",
})
T["en"].update({
    "ch_test_btn": "🔧 Test posting", "ch_test_ok": "✅ The bot can post and delete in the channel.",
    "ch_test_ok_nodel": "⚠️ The bot can post but not delete: enable the “Delete messages” right.",
    "ch_open_pm": "📩 To continue, open the bot in private first: @{me}, then type /play again",
})

T["ar"]["gp_nobody_joined"] = "😴 ما شارك أحد هذه المرة. جرّب مرة ثانية!"
T["en"]["gp_nobody_joined"] = "😴 Nobody joined this time. Try again!"

T["ar"]["gp_must_sub"] = "⚠️ لازم تشترك في قناتنا @{ch} عشان تشارك. اشترك ثم اضغط «شارك» مرة ثانية."
T["en"]["gp_must_sub"] = "⚠️ You must subscribe to our channel @{ch} to take part. Subscribe, then tap “Participate” again."

T["ar"].update({
    "btn_suggest": "💬 اقتراحات",
    "fb_menu": "💬 <b>الاقتراحات والملاحظات</b>\nرأيك يهمنا! اختر نوع رسالتك:",
    "fbk_feat": "🛠 اقتراح لتطوير البوت", "fbk_q": "❓ اقتراح سؤال", "fbk_anime": "🎬 اقتراح أنمي للقائمة",
    "fbk_bug": "🐞 مشكلة أو خطأ", "fbk_note": "💭 ملاحظة أو شكر",
    "fbp_feat": "🛠 <b>اقتراح لتطوير البوت</b>\nاكتب فكرتك في رسالة واحدة (ميزة جديدة، تحسين، لعبة…).\n<i>من 10 إلى 1000 حرف.</i>",
    "fbp_anime": "🎬 <b>اقتراح أنمي للقائمة</b>\nاكتب اسم الأنمي وسبب ترشيحه في رسالة واحدة.\n<i>القائمة للأعمال النظيفة فقط.</i>",
    "fbp_bug": "🐞 <b>مشكلة أو خطأ</b>\nاشرح ماذا حصل وأين (القائمة، اللعبة، السؤال…) وسأوصله للإدارة.",
    "fbp_note": "💭 <b>ملاحظة أو شكر</b>\nاكتب ما تريد قوله للإدارة.",
    "fb_cancel": "⬅️ رجوع", "fb_len": "اكتب من 10 إلى 1000 حرف من فضلك.",
    "fb_limit": "وصلت للحد اليومي ({n} رسائل). جرّب بكرة 🙏", "fb_pending": "عندك رسائل كثيرة لم تُراجع بعد. انتظر ردنا أولًا 🙏",
    "fb_dup": "أرسلت نفس الرسالة من قبل 😉", "fb_ok": "شكرًا! وصلت رسالتك للإدارة 💙",
    "fb_reply": "💬 <b>رد من الإدارة</b>\n\n{text}",
})
T["en"].update({
    "btn_suggest": "💬 Suggestions",
    "fb_menu": "💬 <b>Suggestions & feedback</b>\nWe value your opinion! Pick a type:",
    "fbk_feat": "🛠 Suggest a bot improvement", "fbk_q": "❓ Suggest a question", "fbk_anime": "🎬 Suggest an anime for the list",
    "fbk_bug": "🐞 Problem or bug", "fbk_note": "💭 Note or thanks",
    "fbp_feat": "🛠 <b>Bot improvement</b>\nWrite your idea in one message (new feature, improvement, game…).\n<i>10 to 1000 characters.</i>",
    "fbp_anime": "🎬 <b>Suggest an anime</b>\nWrite the anime's name and why you recommend it, in one message.\n<i>The list is for clean titles only.</i>",
    "fbp_bug": "🐞 <b>Problem or bug</b>\nExplain what happened and where (menu, game, question…) and I'll pass it on.",
    "fbp_note": "💭 <b>Note or thanks</b>\nWrite what you'd like to tell the team.",
    "fb_cancel": "⬅️ Back", "fb_len": "Please write 10 to 1000 characters.",
    "fb_limit": "Daily limit reached ({n} messages). Try tomorrow 🙏", "fb_pending": "You have many unreviewed messages. Please wait for our reply 🙏",
    "fb_dup": "You've sent this already 😉", "fb_ok": "Thanks! Your message reached the team 💙",
    "fb_reply": "💬 <b>Reply from the team</b>\n\n{text}",
})

T["ar"].update({
    "pg_level": "⭐ المستوى <b>{lv}</b> — {rank}\n{bar} {xp}/{nxt} XP",
    "pg_levelup": "🆙 ارتقيت إلى المستوى <b>{lv}</b> — {rank}!",
    "pg_ach_new": "🏅 إنجاز جديد: {icon} <b>{name}</b> (+25 XP)",
    "pg_ach_head": "🏅 <b>إنجازاتي</b> ({n}/{total})", "pg_xp_gain": "⭐ +{xp} XP",
    "btn_achs": "🏅 إنجازاتي",
})
T["en"].update({
    "pg_level": "⭐ Level <b>{lv}</b> — {rank}\n{bar} {xp}/{nxt} XP",
    "pg_levelup": "🆙 You reached level <b>{lv}</b> — {rank}!",
    "pg_ach_new": "🏅 New achievement: {icon} <b>{name}</b> (+25 XP)",
    "pg_ach_head": "🏅 <b>My achievements</b> ({n}/{total})", "pg_xp_gain": "⭐ +{xp} XP",
    "btn_achs": "🏅 My achievements",
})

T["ar"].update({
    "dy_freezes": "🧊 تجميد السلسلة: {n} (يحمي سلسلتك إن فاتك يوم)",
    "dy_freeze_used": "🧊 استُهلك تجميد لإنقاذ سلسلتك!", "dy_freeze_gain": "🧊 كسبت تجميدًا جديدًا (عندك {n})!",
    "du_rematch": "🔁 ثأر", "du_rematch_invite": "🔁 <b>{name}</b> يطلب ثأرًا منك! 7 أسئلة جديدة، تقبل؟",
})
T["en"].update({
    "dy_freezes": "🧊 Streak freezes: {n} (protects your streak if you miss a day)",
    "dy_freeze_used": "🧊 A freeze was used to save your streak!", "dy_freeze_gain": "🧊 You earned a new freeze (you have {n})!",
    "du_rematch": "🔁 Rematch", "du_rematch_invite": "🔁 <b>{name}</b> wants a rematch! 7 new questions, accept?",
})

T["ar"].update({
    "tm_none": "🛡 <b>العشائر</b>\nانضم لعشيرة أو أنشئ عشيرتك! تتنافس العشائر بمجموع خبرة أعضائها كل أسبوع، ويراها الجميع في الترتيب.\n<i>الحد الأقصى 30 عضوًا للعشيرة.</i>",
    "tm_create": "➕ أنشئ عشيرة", "tm_join_list": "🔍 انضم لعشيرة", "tm_rank_btn": "🏆 ترتيب العشائر", "tm_leave": "🚪 غادر العشيرة",
    "tm_invite": "📤 ادعُ لعشيرتك", "tm_invite_text": "انضم لعشيرتي «{name}» في بوت اختبار الأوتاكو ⚔️",
    "tm_view": "🛡 <b>{name}</b>\n👥 الأعضاء: {n}/{mx} · القائد: {leader}\n⭐ خبرة العشيرة هذا الأسبوع: <b>{wxp}</b> · ترتيبها: <b>#{rank}</b>\n\n<b>أفضل الأعضاء هذا الأسبوع</b>\n{rows}",
    "tm_ask_name": "اكتب اسم عشيرتك (من {a} إلى {b} حرفًا، بدون روابط):", "tm_name_len": "الاسم من {a} إلى {b} حرفًا من فضلك.",
    "tm_name_bad": "الاسم غير مناسب، جرّب اسمًا آخر.", "tm_taken": "هذا الاسم مستخدم، اختر اسمًا آخر.",
    "tm_created": "🎉 تم إنشاء عشيرة <b>{name}</b>! ادعُ أصدقاءك بالزر التالي.", "tm_cant": "لا يمكنك إنشاء عشيرة الآن (أنت في عشيرة أصلًا).",
    "tm_admin_no": "الأدمن لا ينضم للعشائر (حفاظًا على الخصوصية).", "tm_none_yet": "ما فيه عشائر متاحة بعد. كن أول من ينشئ عشيرة!",
    "tm_pick": "🔍 اختر عشيرة للانضمام:", "tm_joined": "🎉 انضممت للعشيرة!",
    "tm_join_gone": "هذه العشيرة غير متاحة.", "tm_join_admin": "الأدمن لا ينضم للعشائر.", "tm_join_already": "أنت فيها أصلًا ✅",
    "tm_join_in_other": "أنت في عشيرة أخرى، غادرها أولًا.", "tm_join_full": "العشيرة ممتلئة (30 عضوًا).",
    "tm_leave_ask": "متأكد من مغادرة العشيرة؟", "tm_leave_yes": "نعم، غادر", "tm_left": "غادرت العشيرة.",
    "tm_start_invite": "\n\n🛡 دُعيت للانضمام لعشيرة <b>{name}</b> ({n}/{mx}).",
    "btn_teams": "🛡 عشيرتي", "lbm_teams": "🛡 ترتيب العشائر", "lbt_team_head": "🛡 <b>ترتيب العشائر · {p}</b>\n<i>مجموع خبرة الأعضاء</i>",
})
T["en"].update({
    "tm_none": "🛡 <b>Clans</b>\nJoin a clan or create your own! Clans compete by their members' total XP every week, visible to everyone in the rankings.\n<i>Max 30 members per clan.</i>",
    "tm_create": "➕ Create a clan", "tm_join_list": "🔍 Join a clan", "tm_rank_btn": "🏆 Clan ranking", "tm_leave": "🚪 Leave clan",
    "tm_invite": "📤 Invite to your clan", "tm_invite_text": "Join my clan “{name}” in the Otaku Quiz bot ⚔️",
    "tm_view": "🛡 <b>{name}</b>\n👥 Members: {n}/{mx} · Leader: {leader}\n⭐ Clan XP this week: <b>{wxp}</b> · Rank: <b>#{rank}</b>\n\n<b>Top members this week</b>\n{rows}",
    "tm_ask_name": "Write your clan's name ({a} to {b} characters, no links):", "tm_name_len": "The name must be {a} to {b} characters.",
    "tm_name_bad": "That name isn't allowed, try another.", "tm_taken": "That name is taken, pick another.",
    "tm_created": "🎉 Clan <b>{name}</b> created! Invite your friends with the next button.", "tm_cant": "You can't create a clan now (you're already in one).",
    "tm_admin_no": "Admins don't join clans (privacy).", "tm_none_yet": "No clans available yet. Be the first to create one!",
    "tm_pick": "🔍 Pick a clan to join:", "tm_joined": "🎉 You joined the clan!",
    "tm_join_gone": "That clan isn't available.", "tm_join_admin": "Admins don't join clans.", "tm_join_already": "You're already in it ✅",
    "tm_join_in_other": "You're in another clan, leave it first.", "tm_join_full": "The clan is full (30 members).",
    "tm_leave_ask": "Sure you want to leave the clan?", "tm_leave_yes": "Yes, leave", "tm_left": "You left the clan.",
    "tm_start_invite": "\n\n🛡 You're invited to join the clan <b>{name}</b> ({n}/{mx}).",
    "btn_teams": "🛡 My clan", "lbm_teams": "🛡 Clan ranking", "lbt_team_head": "🛡 <b>Clan ranking · {p}</b>\n<i>Total member XP</i>",
})

T["ar"]["pg_ach_count"] = "🏅 الإنجازات: {n}/{total}"
T["en"]["pg_ach_count"] = "🏅 Achievements: {n}/{total}"

T["ar"].update({
    "du_share_first": "⚔️ <b>تحدٍّ جديد: 7 أسئلة</b>\nأرسل الرابط لصديقك الآن، يقدر يقبل التحدي ويلعب نفس الأسئلة في أي وقت (قبلك أو بعدك). ثم اضغط «ابدأ» لتلعب أنت.",
    "du_go": "▶️ ابدأ أسئلتي", "du_rematch_sent": "✅ أرسلت له التحدي مباشرة أيضًا.",
    "du_wait_host": "⏳ انتهيت: <b>{c}/{n}</b>\nننتظر المضيف يخلّص أسئلته، وأرسل لك النتيجة فور انتهائه.",
})
T["en"].update({
    "du_share_first": "⚔️ <b>New duel: 7 questions</b>\nSend the link to your friend now; they can accept and play the same questions any time (before or after you). Then tap “Start” to play yours.",
    "du_go": "▶️ Start my questions", "du_rematch_sent": "✅ I also sent them the challenge directly.",
    "du_wait_host": "⏳ Done: <b>{c}/{n}</b>\nWaiting for the host to finish; I'll send you the result as soon as they do.",
})

T["ar"]["gp_final"] = "🏁 <b>انتهت اللعبة!</b>\n{w}\n👥 {n}\n\n{rows}"
T["en"]["gp_final"] = "🏁 <b>Game over!</b>\n{w}\n👥 {n}\n\n{rows}"
T["ar"].update({
    "gp_try_btn": "🔥 جرّب اختبار الأوتاكو وشوف مستواك الحقيقي!",
    "gp_leave": "🚪 انسحب", "gp_left": "تم إلغاء مشاركتك ✅ تقدر تشارك ثانية قبل ما تبدأ الأسئلة",
    "gp_leave_late": "بدأت الأسئلة، ما تقدر تنسحب الآن", "gp_not_joined": "أنت غير مشارك أصلًا",
    "gp_cancel": "⛔ إلغاء اللعبة",
})
T["en"].update({
    "gp_try_btn": "🔥 Try the Otaku Quiz and see your real level!",
    "gp_leave": "🚪 Leave", "gp_left": "Your participation was cancelled ✅ You can join again before the questions start",
    "gp_leave_late": "The questions have started, you can't leave now", "gp_not_joined": "You haven't joined",
    "gp_cancel": "⛔ Cancel game",
})

T["ar"].update({
    "lb_hide_btn": "👁 إخفاء اسمي من الترتيب", "lb_show_btn": "👁 إظهار اسمي في الترتيب",
    "lb_hidden_note": "👻 أنت مخفي من الترتيب الآن. تقدر تظهر اسمك من الزر أسفل.",
    "lb_hide_on": "تم إخفاء اسمك من كل الترتيبات 👻", "lb_hide_off": "تم إظهار اسمك في الترتيب 👁",
    "lb_rank_of": "📍 ترتيبك: <b>#{rank}</b>", "lb_rank_none_q": "📍 ما دخلت الترتيب بعد، العب وكن منهم!",
    "tie_hint": "⚖️ عندك تقييم مساوٍ لبعض اللاعبين. تحدَّاهم لتحديد الأفضل (تُغلق المهلة بعد 5 ساعات):",
    "tie_btn": "⚔️ تحدَّ {name} ({score})",
    "tie_no": "لا يمكن هذا التحدي.", "tie_not": "التقييم لم يعد متساويًا.", "tie_hidden": "أحد الطرفين مخفي من الترتيب.",
    "tie_cooldown": "تحدّيت هذا اللاعب قبل قليل. جرّب بعد 24 ساعة.",
    "tie_invite": "⚖️ <b>{name}</b> عنده نفس تقييمك بالضبط! يتحداك لتحديد الأفضل بينكما.\n\n⏳ عندك <b>5 ساعات</b> تلعب فيها، وإن ما لعبت يُحسب الفوز لمن وصل لهذا التقييم أولًا.",
    "tie_timeout_win": "🏆 انتهت مهلة التحدي (5 ساعات) ولم يلعب {name}. وبما أنك وصلت لهذا التقييم أولًا، فأنت الأفضل وترتيبك أعلى منه الآن!",
    "tie_timeout_lose": "⏰ انتهت مهلة التحدي (5 ساعات) ولم تلعب، فاحتُسب الفوز لـ{name} لأنه وصل لهذا التقييم أولًا.",
    "tie_timeout_lose_played": "⏰ انتهت مهلة التحدي (5 ساعات) ولم يلعب الطرف الآخر، واحتُسب الفوز لـ{name} لأنه وصل لهذا التقييم أولًا.",
})
T["en"].update({
    "lb_hide_btn": "👁 Hide my name from rankings", "lb_show_btn": "👁 Show my name in rankings",
    "lb_hidden_note": "👻 You're hidden from the rankings. Show your name with the button below.",
    "lb_hide_on": "Your name is hidden from all rankings 👻", "lb_hide_off": "Your name is shown in rankings 👁",
    "lb_rank_of": "📍 Your rank: <b>#{rank}</b>", "lb_rank_none_q": "📍 You're not on the board yet, play and join in!",
    "tie_hint": "⚖️ Some players have the exact same score as you. Challenge them to find the best (the window closes after 5 hours):",
    "tie_btn": "⚔️ Challenge {name} ({score})",
    "tie_no": "This challenge isn't possible.", "tie_not": "Your scores are no longer tied.", "tie_hidden": "One of you is hidden from the rankings.",
    "tie_cooldown": "You challenged this player recently. Try again in 24 hours.",
    "tie_invite": "⚖️ <b>{name}</b> has the exact same score as you! They challenge you to decide who's the best.\n\n⏳ You have <b>5 hours</b> to play; if you don't, the win goes to whoever reached this score first.",
    "tie_timeout_win": "🏆 The 5-hour window closed and {name} didn't play. You reached this score first, so you're the best and rank above them now!",
    "tie_timeout_lose": "⏰ The 5-hour window closed and you didn't play, so the win went to {name} who reached this score first.",
    "tie_timeout_lose_played": "⏰ The 5-hour window closed and the other side didn't play; the win went to {name} who reached this score first.",
})

T["ar"].update({"gp_top_week": "📅 <b>متصدرو المجموعة · هذا الأسبوع</b>", "gp_top_all": "🌍 <b>متصدرو المجموعة · كل الأوقات</b>"})
T["en"].update({"gp_top_week": "📅 <b>Group top · This week</b>", "gp_top_all": "🌍 <b>Group top · All time</b>"})

T["ar"].update({
    "btn_persona": "🧬 نمط الشخصية", "ps_go": "ابدأ الاختبار",
    "ps_intro": "🧬 <b>اختبار نمط الشخصية</b>\n{n} سؤالًا. جاوب كما أنت فعلًا في العادة، لا كما تتمنى أن تكون، وقيّم كل عبارة من 1 (لا تنطبق عليّ) إلى 5 (تنطبق عليّ تمامًا).\nإن كان بعض محاورك قريبًا من التوازن نضيف أسئلة تدقيق قليلة لحسمه.\nالنتيجة تُظهر لك قربك من كل جانب، وشخصيات أنمي من نفس النمط.",
    "ps_q": "🧬 <b>سؤال {n}/{total}</b>\n{q}\n\n<i>1 = لا تنطبق عليّ · 5 = تنطبق عليّ تمامًا</i>",
    "ps_back": "↩️ السؤال السابق", "ps_again": "🔄 أعد الاختبار",
    "ps_res_head": "🧬 <b>نمط شخصيتك: {code}</b>",
    "ps_closer": "↳ أقرب إلى <b>{side}</b> ({pct}%)",
    "ps_lv0": "متوازن تقريبًا", "ps_lv1": "ميل خفيف", "ps_lv2": "ميل متوسط", "ps_lv3": "ميل قوي",
    "ps_border": "⚖️ قريب من التوازن بين {a} و{b}: قد يتبدل جانبك حسب الموقف.",
    "ps_refine": "🔎 <i>أسئلة تدقيق: بعض محاورك قريبة من التوازن، فنضيف أسئلة لحسمها.</i>",
    "ps_anime_head": "🎭 <b>شخصيات أنمي من نمط {code}</b> (أشهر 10):",
    "ps_anime_soon": "🎭 قائمة شخصيات هذا النمط قيد الإعداد.",
})
T["en"].update({
    "btn_persona": "🧬 Personality type", "ps_go": "Start the test",
    "ps_intro": "🧬 <b>Personality type test</b>\n{n} statements. Answer as you really are in everyday life, not as you wish to be; rate each from 1 (doesn't describe me) to 5 (describes me perfectly).\nIf an axis is close to balanced we add a few refinement questions.\nYou'll see how close you are to each side, and anime characters of the same type.",
    "ps_q": "🧬 <b>Question {n}/{total}</b>\n{q}\n\n<i>1 = not me · 5 = very much me</i>",
    "ps_back": "↩️ Previous question", "ps_again": "🔄 Retake the test",
    "ps_res_head": "🧬 <b>Your type: {code}</b>",
    "ps_closer": "↳ Closer to <b>{side}</b> ({pct}%)",
    "ps_lv0": "nearly balanced", "ps_lv1": "slight lean", "ps_lv2": "moderate lean", "ps_lv3": "strong lean",
    "ps_border": "⚖️ Close to balanced between {a} and {b}: your side may shift by situation.",
    "ps_refine": "🔎 <i>Refinement questions: some axes are close to balanced, so we add a few to settle them.</i>",
    "ps_anime_head": "🎭 <b>Anime characters of type {code}</b> (top 10):",
    "ps_anime_soon": "🎭 The character list for this type is coming soon.",
})

T["ar"]["mf_title"] = '🎌 <b>「 المافيا 」</b> · <i>لعبة الظلال والخيانة</i>'
T["ar"]['mf_host'] = '🎩 المضيف: {h}'
T["ar"]['mf_killers'] = 'المافيا'
T["ar"]['mf_killers_btn'] = '🎩 عدد المافيا: {k}'
T["ar"]['mf_players'] = '👥 المنضمون ({n}): {names}'
T["ar"]['mf_left'] = '⏳ تبدأ بعد {s} ثانية، ويلزم {min} لاعبين على الأقل'
T["ar"]["mf_howto"] = '📖 <b>كيف تلعب المافيا؟</b>\n🎯 <b>الهدف:</b> المواطنون يكشفون القتلة ويطردونهم، والقتلة يقتلون حتى يتساووا مع الباقين.\n1️⃣ انضم بزر «انضم». عند البدء تصلك رسالة خاصة فيها دورك (سرّي).\n2️⃣ <b>الليل:</b> القتلة يختارون ضحية، والطبيب يحمي، والمحقق يكشف فريقًا. كل ذلك من الخاص بالأزرار.\n3️⃣ <b>الصباح:</b> يُعلن من قُتل، أو أن الضحية كانت محمية.\n4️⃣ <b>النهار:</b> ناقشوا في المجموعة، ثم كل حي يصوّت لطرد من يشتبه به، أو يضغط «تخطّي».\n⚖️ يُطرد صاحب <b>الأصوات الأكثر</b>، وإن تعادل الأعلى لا يُطرد أحد.\n⏳ إذا مرت 3 جولات بدون قتل ولا طرد، يختار النظام لاعبًا عشوائيًا يخرج.\n🏆 المواطنون يفوزون بطرد كل القتلة، والقتلة يفوزون إذا تساووا مع الباقين.'
T["ar"]['mf_join'] = '✋ شارك'
T["ar"]['mf_leave'] = '🚪 انسحب'
T["ar"]['mf_start'] = '▶️ ابدأ دون انتظار الوقت'
T["ar"]['mf_cancel'] = '⛔ إلغاء'
T["ar"]["mf_skip"] = '⏭ تخطّي (ما عندي شك)'
T["ar"]['mf_r_citizen'] = 'مواطن'
T["ar"]['mf_r_killer'] = 'القاتل'
T["ar"]['mf_r_detective'] = 'المحقق'
T["ar"]['mf_r_doctor'] = 'الطبيب'
T["ar"]['mf_r_joker'] = 'المجنون'
T["ar"]['mf_desc_citizen'] = 'أنت مواطن عادي، لا قدرة لك ليلًا. في النهار ناقش وصوّت لطرد من تشك أنه من المافيا. هدفك كشف القتلة.'
T["ar"]['mf_desc_killer'] = 'أنت من المافيا 🔪. كل ليلة يختار القتلة ضحية من الأزرار هنا، والأكثر أصواتًا يُقتل. لا تكشف نفسك في النهار.'
T["ar"]['mf_desc_detective'] = '🔍 كل ليلة اختر لاعبًا لتعرف فريقه (مافيا أو مواطنون). النتيجة تصلك في الصباح (إلا لو قُتلت تلك الليلة). لا تكشف نفسك للقتلة.'
T["ar"]['mf_desc_doctor'] = '🩺 كل ليلة اختر لاعبًا لتحميه من القتل، ويمكنك حماية نفسك.'
T["ar"]['mf_desc_joker'] = '🃏 هدفك وحدك: أن يطردك الناس بالتصويت. لا قدرة لك ليلًا. إن طُردت تفوز وحدك.'
T["ar"]['mf_team_town'] = '👥 المواطنون'
T["ar"]['mf_team_mafia'] = '🎩 المافيا'
T["ar"]['mf_team_solo'] = '🃏 لاعب منفرد'
T["ar"]['mf_too_few'] = '❌ لم يكتمل العدد ({min} لاعبين على الأقل). جرّب مرة أخرى بـ /mafia'
T["ar"]['mf_config_err'] = '❌ الإعدادات غير مقبولة: {e}'
T["ar"]['mf_role_dm'] = '{icon} <b>دورك: {role}</b>\n\n{desc}\n\nفريقك: {team}\n\n<i>الأدوار سرّية حتى نهاية اللعبة، لا تكشفها.</i>'
T["ar"]['mf_dm_fail'] = '❌ ما قدرت أرسل الأدوار لبعض اللاعبين ({names}). يجب أن يفتحوا البوت بالخاص أولًا، ثم تعيدوا اللعب.'
T["ar"]['mf_n_killer'] = '🔪 اختر ضحية الليلة (زملاؤك يختارون معك، والأكثر أصواتًا يُقتل):'
T["ar"]['mf_n_doctor'] = '🩺 اختر من تحميه الليلة:'
T["ar"]['mf_n_detective'] = '🔍 اختر من تكشف فريقه:'
T["ar"]["mf_night_live"] = '🌙 <b>「 الليلة {r} · ظلام القرية 」</b>\n━━━━━━━━━━━━━━━━\n⏳ {s} ثانية\n👥 الأحياء ({n}):\n{names}\n🎩 المافيا المتبقون: <b>{k}</b>\n━━━━━━━━━━━━━━━━\n<i>القتلة يتهامسون في الظلام… والطبيب يترقب، والمحقق يبحث عن الحقيقة. الباقون ينتظرون الفجر.</i>'
T["ar"]["mf_day_live"] = '☀️ <b>「 النهار {r} · حكم الجماعة 」</b>\n━━━━━━━━━━━━━━━━\n👥 الأحياء: <b>{n}</b>\n{names}\n━━━━━━━━━━━━━━━━\n⏳ {s} ثانية\n🎩 المافيا المتبقون: <b>{k}</b>\n━━━━━━━━━━━━━━━━\n⚖️ <i>من تشك فيه؟ اضغط اسمه… أو «تخطّي» إن كنت ما تزال تتردد. يُطرد الأكثر أصواتًا، والتعادل على الأعلى = لا طرد.</i>'
T["ar"]["mf_morning_dead"] = '💀 <b>「 سقط {name} في الظلام… 」</b>\nضربة القاتل لم تُرحم، والقرية تستيقظ على الفاجعة.'
T["ar"]["mf_morning_saved"] = '🛡 <b>「 ضربة القاتل ارتدت… 」</b>\nالطبيب سبق السكين في اللحظة الأخيرة، ونجا الضحية من الموت.'
T["ar"]["mf_morning_quiet"] = '🌅 <b>「 فجر هادئ… أو هذا ما يبدو 」</b>\nلم يسقط أحد الليلة، لكن الخوف يتسلل بين الجميع.'
T["ar"]["mf_executed"] = '⚖️ <b>「 حُكم عليه بالتصويت 」</b>\n<b>{name}</b>\nسقط في ساحة الحكم.\n<i>دوره يبقى سرًّا حتى النهاية.</i>'
T["ar"]["mf_no_exec"] = '⚖️ <b>「 لم يُحسم الحكم 」</b>\nالأصوات تفرّقت، ولم يُطرد أحد اليوم.'
T["ar"]['mf_detect_res'] = '🔍 النتيجة: <b>{name}</b> من فريق {team}.'
T["ar"]["mf_end_town"] = '🎉 <b>「 انتهت الحكاية… فاز المواطنون 」</b>\nتم القضاء على كل القتلة، ونجت القرية.'
T["ar"]["mf_end_mafia"] = '🎩 <b>「 انتهت الحكاية… فازت المافيا 」</b>\nتساوى القتلة مع الباقين، وسقطت القرية في الظلام.'
T["ar"]['mf_end_solo'] = '🃏 فاز المجنون وحده!'
T["ar"]["mf_end_draw"] = '🤝 <b>「 انتهت الحكاية بالتعادل 」</b>\nوصلت اللعبة للحد الأقصى من الجولات دون حسم.'
T["ar"]['mf_end'] = '🏁 <b>انتهت اللعبة!</b>\n{head}\n\n<b>الأدوار:</b>\n{reveal}\n\n<i>الجولات: {rounds}</i>'
T["ar"]["mf_stopped"] = '⛔ <b>「 توقفت الحكاية قبل نهايتها 」</b>\nأُلغيت اللعبة.'
T["ar"]['mf_quit_live'] = '🚪 {name} غادر اللعبة وخرج منها.'
T["ar"]['mf_busy'] = '⏳ فيه لعبة شغالة في هذه المجموعة الآن.'
T["ar"]['mf_cool'] = '⏱ انتظر قليلًا قبل لعبة مافيا جديدة.'
T["ar"]['mf_gone'] = 'هذه اللعبة انتهت أو غير موجودة.'
T["ar"]['mf_already'] = 'أنت منضم بالفعل ✅'
T["ar"]['mf_full'] = 'اكتمل العدد الأقصى للاعبين.'
T["ar"]['mf_joined_toast'] = 'انضممت ✅ ستصلك رسالة خاصة بدورك عند البدء.'
T["ar"]['mf_left_toast'] = 'تم إلغاء انضمامك.'
T["ar"]['mf_not_in'] = 'أنت لست منضمًا.'
T["ar"]['mf_quit_toast'] = 'خرجت من اللعبة.'
T["ar"]['mf_host_only'] = 'هذا الزر للمضيف أو أدمن المجموعة.'
T["ar"]['mf_info_toast'] = 'الليلة: القتلة والطبيب والمحقق يتصرفون بالخاص بالأزرار. انتظر النتيجة في الصباح.'
T["ar"]['mf_late'] = 'انتهى وقت هذا الإجراء ⌛'
T["ar"]['mf_not_alive'] = 'الميت لا يصوّت.'
T["ar"]['mf_bad_target'] = 'هذا الاختيار غير صالح.'
T["ar"]['mf_voted'] = 'تم تسجيل صوتك ✅ (تقدر تغيّره قبل انتهاء الوقت)'
T["ar"]['mf_not_yours'] = 'هذا الزر ليس لدورك.'
T["ar"]['mf_pick_saved'] = 'تم تسجيل اختيارك: {name}'
T["ar"]['mf_no_channels'] = 'ما عندك قنوات مرتبطة. أضف البوت أدمن في قناتك ثم حاول.'
T["ar"]['mf_pick_channel'] = '📢 اختر القناة لبدء لعبة المافيا فيها:'
T["ar"]['mf_channel_started'] = '✅ نُشرت لعبة المافيا في القناة. تحكّم منها بالأزرار هناك.'
T["en"]['mf_title'] = '🎌 <b>Mafia · Anime game</b>'
T["en"]['mf_host'] = '🎩 Host: {h}'
T["en"]['mf_killers'] = 'Mafia'
T["en"]['mf_killers_btn'] = '🎩 Mafia: {k}'
T["en"]['mf_players'] = '👥 Players ({n}): {names}'
T["en"]['mf_left'] = '⏳ Starts in {s}s, at least {min} players needed'
T["en"]["mf_howto"] = '📖 <b>How to play Mafia</b>\n🎯 <b>Goal:</b> Citizens find and eliminate the killers; killers win when they equal the rest.\n1️⃣ Join with «Join». At the start you get a private message with your secret role.\n2️⃣ <b>Night:</b> killers pick a victim; the doctor and guard protect; the detective checks a team. All privately, with buttons.\n3️⃣ <b>Morning:</b> the result is announced: who was killed, or that the target was protected.\n4️⃣ <b>Day:</b> discuss in the group, then every living player votes to eliminate a suspect, or taps «Skip».\n⚖️ The player with the <b>most votes</b> is eliminated; a tie for first means nobody is.\n⏳ If 3 rounds pass with no death or vote, the game picks a random player to leave.\n🏆 Citizens win by eliminating all killers; killers win when they equal the rest.'
T["en"]['mf_join'] = '✋ Join'
T["en"]['mf_leave'] = '🚪 Leave'
T["en"]['mf_start'] = '▶️ Start now, no waiting'
T["en"]['mf_cancel'] = '⛔ Cancel'
T["en"]["mf_skip"] = '⏭ Skip (no suspect)'
T["en"]['mf_r_citizen'] = 'Citizen'
T["en"]['mf_r_killer'] = 'Killer'
T["en"]['mf_r_detective'] = 'Detective'
T["en"]['mf_r_doctor'] = 'Doctor'
T["en"]['mf_r_joker'] = 'Joker'
T["en"]['mf_desc_citizen'] = "You're a citizen with no night power. In the day, discuss and vote to eliminate who you think is mafia."
T["en"]['mf_desc_killer'] = "You're mafia 🔪. Each night the killers pick a victim with these buttons; the most-voted dies. Don't reveal yourself by day."
T["en"]['mf_desc_detective'] = '🔍 Each night pick a player to learn their team (mafia or citizens). You get the result in the morning (unless you are killed that night).'
T["en"]['mf_desc_doctor'] = '🩺 Each night pick a player to protect from being killed; you may protect yourself.'
T["en"]['mf_desc_joker'] = "🃏 Your goal alone: be voted out by the people. You have no night power. If you're voted out, you win alone."
T["en"]['mf_team_town'] = '👥 Citizens'
T["en"]['mf_team_mafia'] = '🎩 Mafia'
T["en"]['mf_team_solo'] = '🃏 Lone player'
T["en"]['mf_too_few'] = '❌ Not enough players (at least {min}). Try again with /mafia'
T["en"]['mf_config_err'] = '❌ Invalid settings: {e}'
T["en"]['mf_role_dm'] = "{icon} <b>Your role: {role}</b>\n\n{desc}\n\nYour team: {team}\n\n<i>Roles stay secret until the end, don't reveal yours.</i>"
T["en"]['mf_dm_fail'] = "❌ I couldn't send roles to some players ({names}). They must open the bot privately first, then restart the game."
T["en"]['mf_n_killer'] = "🔪 Pick tonight's victim (your fellow killers choose too; the most-voted dies):"
T["en"]['mf_n_doctor'] = '🩺 Pick who to protect tonight:'
T["en"]['mf_n_detective'] = '🔍 Pick whose team to check:'
T["en"]["mf_night_live"] = '🌙 <b>Night {r}</b>\n⏳ {s}s\n👥 Alive ({n}): {names}\n🎩 Mafia left: <b>{k}</b>\n\n<i>Killers, doctor and detective act in private. Everyone else waits for morning.</i>'
T["en"]["mf_day_live"] = '☀️ <b>Day {r}</b>\n⏳ {s}s\n👥 Alive: <b>{n}</b>\n🎩 Mafia left: <b>{k}</b>\n\n🗳 Tap the name of your suspect, or «Skip» if you have none. The player with the most votes is eliminated; a tie for first means nobody is.'
T["en"]['mf_morning_dead'] = '🎩 <b>{name}</b> was killed by the mafia 💀'
T["en"]['mf_morning_saved'] = '🛡 The mafia tried to kill someone tonight, but the target was protected!'
T["en"]['mf_morning_quiet'] = '☀️ A quiet night… nobody died.'
T["en"]['mf_executed'] = '⚖️ <b>Voted out</b>\n<b>{name}</b>\nFell at the place of judgment.\n<i>Their role stays secret until the end.</i>'
T["en"]['mf_no_exec'] = '⚖️ No majority, nobody was eliminated today.'
T["en"]['mf_detect_res'] = '🔍 Result: <b>{name}</b> is on the {team} side.'
T["en"]['mf_end_town'] = '🎉 Citizens win! All killers are gone.'
T["en"]['mf_end_mafia'] = '🎩 The mafia wins! They equal the citizens.'
T["en"]['mf_end_solo'] = '🃏 The Joker wins alone!'
T["en"]['mf_end_draw'] = '🤝 Draw (the round limit was reached).'
T["en"]['mf_end'] = '🏁 <b>Game over!</b>\n{head}\n\n<b>Roles:</b>\n{reveal}\n\n<i>Rounds: {rounds}</i>'
T["en"]['mf_stopped'] = '⛔ The game was cancelled.'
T["en"]['mf_quit_live'] = '🚪 {name} left the game.'
T["en"]['mf_busy'] = '⏳ A game is already running in this group.'
T["en"]['mf_cool'] = '⏱ Wait a moment before a new mafia game.'
T["en"]['mf_gone'] = "This game ended or doesn't exist."
T["en"]['mf_already'] = "You're already in ✅"
T["en"]['mf_full'] = 'The game is full.'
T["en"]['mf_joined_toast'] = "Joined ✅ you'll get a private message with your role at start."
T["en"]['mf_left_toast'] = 'Your join was cancelled.'
T["en"]['mf_not_in'] = "You haven't joined."
T["en"]['mf_quit_toast'] = 'You left the game.'
T["en"]['mf_host_only'] = 'Only the host or a group admin can use this.'
T["en"]['mf_info_toast'] = 'At night killers, doctor and detective act privately with buttons. Wait for the result in the morning.'
T["en"]['mf_late'] = "This action's time is up ⌛"
T["en"]['mf_not_alive'] = "The dead can't vote."
T["en"]['mf_bad_target'] = "That choice isn't valid."
T["en"]['mf_voted'] = 'Vote recorded ✅ (you can change it before time runs out)'
T["en"]['mf_not_yours'] = "This button isn't for your role."
T["en"]['mf_pick_saved'] = 'Choice recorded: {name}'
T["en"]['mf_no_channels'] = 'You have no linked channels. Add the bot as admin in your channel first.'
T["en"]['mf_pick_channel'] = '📢 Pick the channel to start a mafia game in:'
T["en"]['mf_channel_started'] = '✅ The mafia game is posted in the channel. Control it with the buttons there.'


T["ar"]['sp_title'] = '🎭 <b>برا السالفة</b>'
T["ar"]['sp_players'] = '👥 المنضمون ({n}): {names}'
T["ar"]['sp_left'] = 'تم إلغاء انضمامك'
T["ar"]['sp_howto'] = '📖 <b>كيف تلعب؟</b>\nالجميع يعرف سالفة واحدة (شخصية أنمي أو حيوان أو دولة أو لاعب)… إلا لاعب واحد هو <b>برا السالفة</b> ما يعرفها.\n🔁 10 جولات: المضيف يضغط «التالي»، ويختار البوت من يسأل ومن يجيب (في المجموعة).\n🗳 بعدها تصوّتون في الخاص على من برا السالفة، ولو لم تكتشفوه يكمل اللعب.\n🎯 برا السالفة إن انكشف يخمّن السالفة من قائمة.\n⭐ كل واحد يلعب لنفسه: من يكتشف برا السالفة يأخذ نقاطًا، وبرا السالفة يأخذها إن نجا أو خمّن السالفة صح.'
T["ar"]['sp_join'] = '✋ شارك'
T["ar"]['sp_leave'] = '🚪 انسحب'
T["ar"]['sp_start'] = '▶️ ابدأ'
T["ar"]['sp_cancel'] = '⛔ إلغاء'
T["ar"]['sp_too_few'] = '❌ لم يكتمل العدد ({min} لاعبين على الأقل).'
T["ar"]['sp_joined'] = 'انضممت ✅'
T["ar"]['sp_already'] = 'أنت منضم بالفعل ✅'
T["ar"]['sp_full'] = 'اكتمل العدد الأقصى.'
T["ar"]['sp_gone'] = 'هذه اللعبة انتهت أو غير موجودة.'
T["ar"]['sp_host_only'] = 'هذا الزر للمضيف أو أدمن المجموعة.'
T["ar"]['sp_busy'] = '⏳ فيه لعبة برا السالفة شغالة في المجموعة.'
T["ar"]['sp_cool'] = '⏱ انتظر قليلًا قبل لعبة جديدة.'
T["ar"]['sp_roles_done'] = '🎬 <b>تم توزيع الأدوار</b> ({n} لاعبين). تحقّقوا من رسائلكم الخاصة.'
T["ar"]['sp_in_dm'] = '🎭 <b>السالفة هي:</b> {char}\n\nالجميع يعرفها ما عدا شخص واحد حاول تكتشف مين الشخص الي ما يعرف السالفة منكم عن طريق انك تساله اسئلة بدون ما تقرب له بزيادة.'
T["ar"]['sp_out_dm'] = '🕵️ <b>أنت برا السالفة!</b>\nما تعرف السالفة. استمع للأسئلة والأجوبة وحاول تكتشفها، ولا تكشف نفسك.'
T["ar"]['sp_dm_fail'] = '❌ ما قدرت أرسل الأدوار لبعض اللاعبين ({names}). يجب أن يفتحوا البوت بالخاص أولًا.'
T["ar"]['sp_next_btn'] = '▶️ التالي'
T["ar"]['sp_ask_live'] = '❓ <b>الجولة {r}</b>\n\n<b>{a}</b>\n⬇️ يسأل\n<b>{b}</b>\n\nاكتب سؤالك في المجموعة الآن.'
T["ar"]['sp_answer_live'] = '<b>{a}</b>\n⬇️ اسأل\n<b>{b}</b>'
T["ar"]['sp_no_name'] = '🚫 {a}: لا تكتب اسم السالفة في المجموعة، حذفت رسالتك.'
T["ar"]['sp_no_delete'] = '⚠️ الرسالة تحتوي اسم السالفة، لكن ما أقدر أحذفها. اكتب بدون اسم السالفة.'
T["ar"]['sp_choose_live'] = '🗳 <b>انتهت الجولات</b> ({n} لاعبين، إضافية {extra}/{max})\nاختاروا: تصويت أم جولة إضافية؟ (لازم أكثر من نصف اللاعبين على التصويت). من لم يختر خلال 60 ثانية يُحسب على التصويت.'
T["ar"]['sp_vote_btn'] = '🗳 تصويت'
T["ar"]['sp_more_btn'] = '➕ أكمل أسئلة'
T["ar"]['sp_chosen'] = 'تم تسجيل اختيارك ✅'
T["ar"]['sp_vote_dm'] = '🗳 <b>صوّت على برا السالفة:</b> اختر اللاعب الذي تظن أنه ما يعرف السالفة.'
T["ar"]['sp_revote_live'] = '⚖️ تعادل التصويت. إعادة تصويت بين المتعادلين في الخاص.'
T["ar"]['sp_bad_vote'] = 'هذا التصويت غير صالح.'
T["ar"]['sp_voted'] = 'صوتك على {name} ✅'
T["ar"]['sp_caught'] = '🕵️ <b>تم كشف برا السالفة:</b> {name}!\nيخمّن الآن السالفة من القائمة ({s} ثانية).'
T["ar"]['sp_guess_live'] = '🎯 <b>{name}</b> يختار السالفة التي يظنها هي السالفة ({s} ثانية):'
T["ar"]['sp_guess_saved'] = 'تم استلام تخمينك ✅'
T["ar"]['sp_not_outsider'] = 'فقط برا السالفة المكشوف يخمّن.'
T["ar"]['sp_guessed'] = '🎯 تخمينه: {g}'
T["ar"]['sp_end'] = '🏁 <b>انتهت برا السالفة!</b>\n🎭 برا السالفة كان: <b>{out}</b>\nالسالفة كانت: <b>{char}</b>\n\n{outcome}'
T["ar"]['sp_stopped'] = '⛔ أُلغيت اللعبة.'
T["en"]['sp_title'] = '🎭 <b>Outside the Story</b>'
T["en"]['sp_players'] = '👥 Players ({n}): {names}'
T["en"]['sp_left'] = 'Your join was cancelled'
T["en"]['sp_howto'] = "📖 <b>How to play</b>\nEveryone knows one topic (anime character, animal, country or player)… except one player: <b>outside the story</b>, who doesn't.\n🔁 10 rounds: the host presses “Next”, the bot picks who asks and who answers (in the group).\n🗳 Then you vote in private on who's outside; if nobody is caught, the game goes on.\n🎯 If caught, the outsider guesses the topic from a list.\n⭐ Everyone plays for themselves: catching the outsider earns points; the outsider earns them by escaping or guessing the topic."
T["en"]['sp_join'] = '✋ Join'
T["en"]['sp_leave'] = '🚪 Leave'
T["en"]['sp_start'] = '▶️ Start'
T["en"]['sp_cancel'] = '⛔ Cancel'
T["en"]['sp_too_few'] = '❌ Not enough players (at least {min}).'
T["en"]['sp_joined'] = 'Joined ✅'
T["en"]['sp_already'] = "You're already in ✅"
T["en"]['sp_full'] = 'The game is full.'
T["en"]['sp_gone'] = "This game ended or doesn't exist."
T["en"]['sp_host_only'] = 'Only the host or a group admin can use this.'
T["en"]['sp_busy'] = '⏳ A game is already running in this group.'
T["en"]['sp_cool'] = '⏱ Wait a moment before a new game.'
T["en"]['sp_roles_done'] = '🎬 <b>Roles are distributed</b> ({n} players). Check your private messages.'
T["en"]['sp_in_dm'] = '🎭 <b>The topic is:</b> {char}\n\nEveryone knows it except one person. Try to find out who doesn\'t know the topic by asking questions without getting too close to them.'
T["en"]['sp_out_dm'] = "🕵️ <b>You're outside the story!</b>\nYou don't know the topic. Listen to the questions and answers, figure it out, and don't reveal yourself."
T["en"]['sp_dm_fail'] = "❌ I couldn't send roles to some players ({names}). They must open the bot privately first."
T["en"]['sp_next_btn'] = '▶️ Next'
T["en"]['sp_ask_live'] = '❓ <b>Round {r}</b>\n\n<b>{a}</b>\n⬇️ asks\n<b>{b}</b>\n\nWrite your question in the group now.'
T["en"]['sp_answer_live'] = '<b>{a}</b>\n⬇️ ask\n<b>{b}</b>'
T["en"]['sp_no_name'] = "🚫 {a}: don't type the topic's name in the group, your message was deleted."
T["en"]['sp_no_delete'] = "⚠️ That message contains the topic's name and I can't delete it. Write without the name."
T["en"]['sp_choose_live'] = '🗳 <b>Rounds are over</b> ({n} players, extra {extra}/{max})\nVote now or keep asking? Voting needs more than half of the players. Anyone who does not choose within 60s counts as voting.'
T["en"]['sp_vote_btn'] = '🗳 Vote'
T["en"]['sp_more_btn'] = '➕ Keep asking'
T["en"]['sp_chosen'] = 'Choice recorded ✅'
T["en"]['sp_vote_dm'] = "🗳 <b>Vote for the one outside the story:</b> pick the player you think doesn't know the topic."
T["en"]['sp_revote_live'] = '⚖️ Tie. A re-vote among the tied players is in private.'
T["en"]['sp_bad_vote'] = "That vote isn't valid."
T["en"]['sp_voted'] = 'Your vote for {name} ✅'
T["en"]['sp_caught'] = '🕵️ <b>Outsider caught:</b> {name}!\nThey now guess the topic from the list ({s}s).'
T["en"]['sp_guess_live'] = '🎯 <b>{name}</b> picks the topic they think it is ({s}s):'
T["en"]['sp_guess_saved'] = 'Guess received ✅'
T["en"]['sp_not_outsider'] = 'Only the caught outsider can guess.'
T["en"]['sp_guessed'] = '🎯 Their guess: {g}'
T["en"]['sp_end'] = '🏁 <b>Outside the Story is over!</b>\n🎭 The outsider was: <b>{out}</b>\nThe topic was: <b>{char}</b>\n\n{outcome}'
T["en"]['sp_stopped'] = '⛔ The game was cancelled.'

T["ar"]['sw_btn'] = '🎭 تبادل الشخصيات'
T["ar"]['sw_guess_btn'] = '🎯 خمّنت شخصيتي'
T["ar"]['sw_quit_btn'] = '🏳 استسلم'
T["ar"]['sw_invite_text'] = '🎭 <b>تبادل الشخصيات</b>\nأرسل الرابط لصديقك. أول ما يقبل تتوزع الشخصيات: كل واحد يعرف شخصية صاحبه ولا يعرف شخصيته.\nاسألوا بعض بأي طريقة تبون، وأول من يخمّن شخصيته يفوز.'
T["ar"]['sw_share_btn'] = '📤 أرسل لصديق'
T["ar"]['sw_share_text'] = 'تعال نلعب تبادل الشخصيات 🎭 أنا أعرف شخصيتك وأنت تعرف شخصيتي… من يخمّن أولًا؟'
T["ar"]['sw_accept_ask'] = '🎭 <b>{name}</b> يتحداك بتبادل الشخصيات. تقبل؟'
T["ar"]['sw_accept_btn'] = '✅ اقبل التحدي'
T["ar"]['sw_start'] = '🎭 <b>بدأ التحدي!</b>\nشخصيتك: <i>لا تعرفها</i>\nشخصية صاحبك: <b>{other}</b>\n\nاسأل صاحبك عن شخصيتك (وهو يعرف شخصيتك ويجاوب بصدق). أول من يخمّن شخصيته يفوز.'
T["ar"]['sw_guess_ask'] = '🎯 اكتب اسم الشخصية اللي تظن أنها شخصيتك (بالعربي أو الإنجليزي):'
T["ar"]['sw_wrong'] = '❌ ليست هي. كمّل تسأل!'
T["ar"]['sw_cooldown'] = '⏱ انتظر {s} ثانية بين كل تخمين وآخر.'
T["ar"]['sw_busy'] = 'أنت في تحدٍّ شخصيات آخر الآن.'
T["ar"]['sw_gone'] = 'هذا التحدي انتهى أو غير موجود.'
T["ar"]['sw_win'] = '🏆 <b>فزت!</b>'
T["ar"]['sw_lose'] = '😅 <b>خسرت هذه المرة</b>'
T["ar"]['sw_end'] = '{head}\nشخصيتك كانت: <b>{own}</b>\nشخصية صاحبك: <b>{other}</b>'
T["en"]['sw_btn'] = '🎭 Swap characters'
T["en"]['sw_guess_btn'] = '🎯 I guessed my character'
T["en"]['sw_quit_btn'] = '🏳 Give up'
T["en"]['sw_invite_text'] = "🎭 <b>Swap characters</b>\nSend the link to your friend. Once they accept, each of you gets the other's character without knowing your own.\nAsk each other however you like; the first to guess their own character wins."
T["en"]['sw_share_btn'] = '📤 Send to a friend'
T["en"]['sw_share_text'] = "Let's play Swap Characters 🎭 I know yours and you know mine… who guesses first?"
T["en"]['sw_accept_ask'] = '🎭 <b>{name}</b> challenges you to Swap Characters. Accept?'
T["en"]['sw_accept_btn'] = '✅ Accept'
T["en"]['sw_start'] = "🎭 <b>The challenge begins!</b>\nYour character: <i>unknown to you</i>\nYour friend's character: <b>{other}</b>\n\nAsk your friend about yours (they know it and answer honestly). First to guess their own wins."
T["en"]['sw_guess_ask'] = '🎯 Type the character you think is yours (Arabic or English):'
T["en"]['sw_wrong'] = '❌ Not it. Keep asking!'
T["en"]['sw_cooldown'] = '⏱ Wait {s} seconds between guesses.'
T["en"]['sw_busy'] = "You're already in another character swap."
T["en"]['sw_gone'] = "This challenge ended or doesn't exist."
T["en"]['sw_win'] = '🏆 <b>You won!</b>'
T["en"]['sw_lose'] = '😅 <b>You lost this time</b>'
T["en"]['sw_end'] = "{head}\nYour character was: <b>{own}</b>\nYour friend's character: <b>{other}</b>"

T["ar"]['btn_online'] = '🌐 لعب أونلاين'
T["ar"]['on_menu'] = '🌐 <b>لعب أونلاين</b>\nاختر اللعبة، وأوّل لاعب يلاقيك في الطابور تتنافسون على نفس الأسئلة. الأفضل يفوز، وتظهر النتيجة لكم الاثنين.'
T["ar"]['on_kind_quiz'] = '🎯 أسئلة أنمي'
T["ar"]['on_kind_tf'] = '✅❌ صح أم غلط'
T["ar"]['on_busy'] = 'أنت في مباراة أو في الطابور.'
T["ar"]['on_waiting'] = '⏳ تنتظر منافسًا في <b>{kind}</b>. أول لاعب يدخل نفس اللعبة يلاقيك تلقائيًا (ينتهي الانتظار بعد {s} ثانية).'
T["ar"]['on_cancel'] = '❌ إلغاء الانتظار'
T["ar"]['on_cancelled'] = 'تم إلغاء الانتظار.'
T["ar"]['on_timeout'] = '⏱ ما لقينا منافسًا هالمرة. جرّب مرة ثانية.'
T["ar"]['on_started'] = '⚔️ <b>بدأت المباراة</b> ({kind})! نفس الأسئلة للطرفين. كل سؤال له {secs} ثانية.'
T["ar"]['on_round'] = '<b>السؤال {n}/{total}</b> · ⏱ {secs}s\nالنتيجة: أنت {a} — المنافس {b}\n\n{q}\n\n{opts}'
T["ar"]['on_reveal_ok'] = '✅ إجابتك صحيحة!\nالجواب: <b>{right}</b>'
T["ar"]['on_reveal_bad'] = '❌ إجابتك غلط أو ما جاوبت.\nالجواب: <b>{right}</b>'
T["ar"]['on_forfeit'] = '🏳 انسحب'
T["ar"]['on_late'] = 'انتهى وقت هذا السؤال ⌛'
T["ar"]['on_already'] = 'جاوبت على هذا السؤال ✅'
T["ar"]['on_saved'] = 'تم تسجيل إجابتك ✅'
T["ar"]['on_win'] = '🏆 <b>فزت!</b>'
T["ar"]['on_lose'] = '😅 <b>خسرت</b>'
T["ar"]['on_draw'] = '🤝 <b>تعادل!</b>'
T["ar"]['on_result'] = '🏁 <b>انتهت المباراة</b>\n{head}\n\nأنت: <b>{me}</b> · المنافس ({name}): <b>{op}</b> من {n}'
T["en"]['btn_online'] = '🌐 Play online'
T["en"]['on_menu'] = '🌐 <b>Play online</b>\nPick a game. The first player who joins the queue after you is your opponent, on the same questions. The best wins, and both see the result.'
T["en"]['on_kind_quiz'] = '🎯 Anime questions'
T["en"]['on_kind_tf'] = '✅❌ True or false'
T["en"]['on_busy'] = "You're already in a match or in the queue."
T["en"]['on_waiting'] = '⏳ Waiting for an opponent in <b>{kind}</b>. The next player who picks the same game is matched with you automatically (waiting ends after {s}s).'
T["en"]['on_cancel'] = '❌ Cancel waiting'
T["en"]['on_cancelled'] = 'Waiting cancelled.'
T["en"]['on_timeout'] = '⏱ No opponent found this time. Try again.'
T["en"]['on_started'] = '⚔️ <b>Match started</b> ({kind})! Same questions for both. {secs}s per question.'
T["en"]['on_round'] = '<b>Question {n}/{total}</b> · ⏱ {secs}s\nScore: you {a} — opponent {b}\n\n{q}\n\n{opts}'
T["en"]['on_reveal_ok'] = '✅ Correct!\nAnswer: <b>{right}</b>'
T["en"]['on_reveal_bad'] = '❌ Wrong or no answer.\nAnswer: <b>{right}</b>'
T["en"]['on_forfeit'] = '🏳 Forfeit'
T["en"]['on_late'] = "Time's up for this question ⌛"
T["en"]['on_already'] = 'Already answered ✅'
T["en"]['on_saved'] = 'Answer recorded ✅'
T["en"]['on_win'] = '🏆 <b>You won!</b>'
T["en"]['on_lose'] = '😅 <b>You lost</b>'
T["en"]['on_draw'] = '🤝 <b>Draw!</b>'
T["en"]['on_result'] = '🏁 <b>Match over</b>\n{head}\n\nYou: <b>{me}</b> · Opponent ({name}): <b>{op}</b> of {n}'

T["ar"]['mf_cfg_title'] = '⚙️ <b>إعدادات لعبة المافيا</b>'
T["ar"]['mf_cfg_hint'] = 'ضبط عدد المافيا والأدوار الخاصة، ثم ابدأ. (الإعدادات تظهر لك فقط)'
T["ar"]['mf_host_dm_missing'] = '⚠️ ما قدرت أرسل لك إعدادات اللعبة. افتح البوت بالخاص أولًا: @{me} ثم أعد /mafia.'
T["ar"]['mf_joined_dm'] = '✅ انضممت للعبة المافيا! انتظر بدء اللعبة، وستصلك رسالة دورك هنا.'
T["ar"]['mf_starting'] = '▶️ تبدأ اللعبة الآن.'
T["en"]['mf_cfg_title'] = '⚙️ <b>Mafia game settings</b>'
T["en"]['mf_cfg_hint'] = 'Set the number of mafia and special roles, then start. (Settings are only shown to you)'
T["en"]['mf_host_dm_missing'] = "⚠️ I couldn't send you the game settings. Open the bot privately first: @{me}, then /mafia again."
T["en"]['mf_joined_dm'] = '✅ You joined the mafia game! Wait for the start; your role will arrive here.'
T["en"]['mf_starting'] = '▶️ The game starts now.'

T["ar"]["prof_recent"] = "🕘 آخر نتائجك: {recent}"
T["en"]["prof_recent"] = "🕘 Recent scores: {recent}"

T["ar"]["gpk_mafia"] = "🎩 المافيا"
T["en"]["gpk_mafia"] = "🎩 Mafia (anime game)"
T["ar"]["gpk_spy"] = "🎭 برا السالفة"
T["en"]["gpk_spy"] = "🎭 Outside the Story"

T["ar"].update({"du_pick_game": "⚔️ <b>تحدَّ صديقًا</b>\nاختر اللعبة:", "du_game_quiz": "🎯 أسئلة أنمي (7 أسئلة)",
                "on_opp_card": "🆚 <b>منافسك</b>\n🏅 ترتيبه العام: <b>#{rank}</b>\n⭐ أفضل تقييم: <b>{best}</b>/10 · 📝 اختبارات كاملة: {tests}\n☠️ أطول موت مفاجئ: {sd} · 🎮 ألعابه: {games}\n<i>الاسم مخفي حتى نهاية المباراة.</i>"})
T["en"].update({"du_pick_game": "⚔️ <b>Challenge a friend</b>\nPick the game:", "du_game_quiz": "🎯 Anime questions (7)",
                "on_opp_card": "🆚 <b>Your opponent</b>\n🏅 Overall rank: <b>#{rank}</b>\n⭐ Best score: <b>{best}</b>/10 · 📝 Full tests: {tests}\n☠️ Longest sudden-death streak: {sd} · 🎮 Games played: {games}\n<i>Name hidden until the match ends.</i>"})

T["ar"].update({"on_kind_sudden": "☠️ الموت المفاجئ", "on_kind_images": "🖼 شخصيات بالصور",
                "on_queue_n": "  🟢 ({n} ينتظر)"})
T["en"].update({"on_kind_sudden": "☠️ Sudden death", "on_kind_images": "🖼 Character pictures",
                "on_queue_n": "  🟢 ({n} waiting)"})

T["ar"]["on_opp_card"] = "🆚 <b>منافسك: {name}</b>\n🏅 ترتيبه العام: <b>#{rank}</b>\n⭐ أفضل تقييم: <b>{best}</b>/10 · 📝 اختبارات كاملة: {tests}\n☠️ أطول موت مفاجئ: {sd} · 🎮 ألعابه: {games}"
T["en"]["on_opp_card"] = "🆚 <b>Your opponent: {name}</b>\n🏅 Overall rank: <b>#{rank}</b>\n⭐ Best score: <b>{best}</b>/10 · 📝 Full tests: {tests}\n☠️ Longest sudden-death streak: {sd} · 🎮 Games played: {games}"

T["ar"]["btn_back_group"] = "↩️ العودة للمجموعة"
T["en"]["btn_back_group"] = "↩️ Back to the group"
T["ar"]["btn_back_channel"] = "↩️ العودة للقناة"
T["en"]["btn_back_channel"] = "↩️ Back to the channel"
T["ar"]["btn_open_private"] = "💬 افتح الخاص"
T["en"]["btn_open_private"] = "💬 Open private chat"
T["ar"]["sp_vote_dm_live"] = "🗳 التصويت بدأ في الخاص. افتح البوت واختر من تظن أنه المتطفل."
T["en"]["sp_vote_dm_live"] = "🗳 Voting has started in private. Open the bot and pick who you think is the outsider."

T["ar"]["leave_nudge"] = "👋 لاحظنا أنك غادرت {ch}\nارجع لها عشان ما يفوتك الجديد من الأنمي والتحديات 🎌"
T["en"]["leave_nudge"] = "👋 We noticed you left {ch}\nCome back so you don't miss new anime and challenges 🎌"

T["ar"]["inl_challenge_title"] = "⚔️ تحدّي الأوتاكو"
T["en"]["inl_challenge_title"] = "⚔️ Otaku challenge"
T["ar"]["inl_challenge"] = "⚔️ {name} يتحداك في اختبار الأوتاكو!\nشف كم تجيب من 10 🔥"
T["en"]["inl_challenge"] = "⚔️ {name} challenges you in the Otaku quiz!\nSee how many of 10 you get 🔥"
T["ar"]["inl_go"] = "🎯 ابدأ التحدي"
T["en"]["inl_go"] = "🎯 Start the challenge"
T["ar"]["inl_result_title"] = "🏆 نتيجتي: {score}/10"
T["en"]["inl_result_title"] = "🏆 My score: {score}/10"
T["ar"]["inl_result"] = "🏆 {name} حصل على <b>{score}/10</b> — {title}\nتقدر تتفوق عليه؟ 👇"
T["en"]["inl_result"] = "🏆 {name} scored <b>{score}/10</b> — {title}\nCan you beat that? 👇"
T["ar"]["inv_join_bonus"] = "🎁 مكافأة الانضمام بالدعوة: +{xp} خبرة"
T["en"]["inv_join_bonus"] = "🎁 Invite bonus: +{xp} XP"

T["ar"]["mf_auto_btn"] = "🎲 تلقائي حسب العدد"
T["en"]["mf_auto_btn"] = "🎲 Auto by player count"
T["ar"]["mf_tm_lobby"] = "⏳ الانتظار: {s}ث"
T["en"]["mf_tm_lobby"] = "⏳ Lobby: {s}s"
T["ar"]["mf_tm_night"] = "🌙 الليل: {s}ث"
T["en"]["mf_tm_night"] = "🌙 Night: {s}s"
T["ar"]["mf_tm_day"] = "☀️ النهار: {s}ث"
T["en"]["mf_tm_day"] = "☀️ Day: {s}s"

T["ar"]["mf_vote_status"] = "🗳 <b>{name}</b> صوّت.\n📊 صوّتوا: {done} من {total} · باقي: {left}"
T["en"]["mf_vote_status"] = "🗳 <b>{name}</b> voted.\n📊 Voted: {done} of {total} · Left: {left}"
T["ar"]["mf_quiet_death"] = "⚰️ مرت 3 جولات بدون قتل ولا طرد، فاختار القدر <b>{name}</b> ليخرج من اللعبة 💀"
T["en"]["mf_quiet_death"] = "⚰️ Three rounds passed with no death or vote, so fate chose <b>{name}</b> to leave the game 💀"

T["ar"]["mf_self_votes"] = '⏳ <b>「 من بقي صامتًا 」</b>\n{names}\n<i>صوت كل واحد منهم اعتُبر على نفسه.</i>'
T["en"]["mf_self_votes"] = "⏳ Did not vote: {names}\n↩️ Each of their votes counts for themselves."
T["ar"]["mf_vote_dm"] = "🗳 بدأ التصويت الصباحي في اللعبة.\nاضغط الزر وصوّت قبل انتهاء الوقت. من لا يصوّت يُحسب صوته على نفسه ↩️"
T["en"]["mf_vote_dm"] = "🗳 Morning voting has started.\nTap the button and vote before time runs out. If you don't vote, your vote counts for yourself ↩️"
T["ar"]["btn_go_vote"] = "🗳 صوّت الآن"
T["en"]["btn_go_vote"] = "🗳 Vote now"
T["ar"]["mf_vote_note"] = "ℹ️ من لا يصوّت يُحسب صوته على نفسه."
T["en"]["mf_vote_note"] = "ℹ️ If you don't vote, your vote counts for yourself."

T["ar"]["mf_vote_results"] = '📊 <b>「 حصيلة الأصوات 」</b>\n━━━━━━━━━━━━━━━━\n{lines}'
T["en"]["mf_vote_results"] = "📊 <b>Vote results</b> (voters are not named):\n{lines}"
T["ar"]["mf_vote_skip"] = "• ⏭ تخطّي: {n}"
T["en"]["mf_vote_skip"] = "• ⏭ Skip: {n}"

T["ar"]["mf_place_pick"] = "📍 <b>أين يكون النقاش؟</b>\nاختر مكان النقاش للمافيا:"
T["en"]["mf_place_pick"] = "📍 <b>Where should the discussion happen?</b>\nChoose where the mafia discussion takes place:"
T["ar"]["mf_place_channel"] = "💬 في القناة نفسها"
T["en"]["mf_place_channel"] = "💬 In the channel itself"
T["ar"]["mf_place_post"] = "🔗 في تعليقات منشور"
T["en"]["mf_place_post"] = "🔗 In a post's comments"
T["ar"]["mf_post_ask"] = ("🔗 <b>أرسل رابط المنشور من قناتك</b>\n"
    "مثال: <code>https://t.me/اسم_القناة/123</code>\n"
    "النقاش يكون في تعليقات هذا المنشور، والبوت يرد داخل التعليقات.\n"
    "⚠️ لازم يكون البوت أدمنًا في مجموعة التعليقات المرتبطة بالقناة، وأن يكون المنشور نُشر بعد إضافته.")
T["en"]["mf_post_ask"] = ("🔗 <b>Send the link of a post from your channel</b>\n"
    "Example: <code>https://t.me/channel_name/123</code>\n"
    "The discussion happens in that post's comments, and the bot replies inside them.\n"
    "⚠️ The bot must be an admin in the channel's linked comments group, and the post must be published after it was added.")
T["ar"]["mf_post_bad"] = "❌ هذا ما يبدو رابط منشور في قناتك. أرسل الرابط بالشكل: <code>https://t.me/اسم_القناة/123</code>"
T["en"]["mf_post_bad"] = "❌ This doesn't look like a post link from your channel. Send it like: <code>https://t.me/channel_name/123</code>"
T["ar"]["mf_post_nocopy"] = "❌ ما قدرت أجد المنشور في تعليقات القناة. تأكد أن البوت أدمن في مجموعة التعليقات، وأن المنشور نُشر بعد إضافته."
T["en"]["mf_post_nocopy"] = "❌ I couldn't find that post in the channel's comments. Make sure the bot is an admin in the comments group, and the post was published after it was added."
T["ar"]["mf_post_started"] = "🎮 لعبة المافيا بدأت في تعليقات المنشور 👇\n{link}\nانضم من هناك واللعب يكون داخل التعليقات."
T["en"]["mf_post_started"] = "🎮 Mafia started in the post's comments 👇\n{link}\nJoin from there; the game happens inside the comments."
T["ar"]["mf_post_started_ch"] = "🎮 لعبة مافيا جديدة في تعليقات هذا المنشور. ادخل التعليقات وانضم!"
T["en"]["mf_post_started_ch"] = "🎮 A new Mafia game is running in this post's comments. Open the comments and join!"
T["ar"]["mf_post_go"] = "💬 افتح التعليقات"
T["en"]["mf_post_go"] = "💬 Open the comments"

T["ar"]["mf_post_ask"] = ("🔗 <b>أرسل رابط أي رسالة من داخل تعليقات المنشور</b>\n"
    "اضغط الرسالة في التعليقات ثم «نسخ الرابط».\n"
    "النقاش يكون داخل تعليقات ذلك المنشور، واللعب والتصويت يبقى في القناة.\n"
    "⚠️ لازم تكون مجموعة التعليقات مرتبطة بالقناة، وأن يكون البوت أدمنًا فيها.")
T["en"]["mf_post_ask"] = ("🔗 <b>Send a link to any message inside the post's comments</b>\n"
    "Open a message in the comments, then «Copy link».\n"
    "Discussion happens in that post's comments; playing and voting stay in the channel.\n"
    "⚠️ The comments group must be linked to the channel, and the bot must be an admin there.")
T["ar"]["mf_post_bad"] = "❌ هذا ما يبدو رابط تعليق داخل منشور في قناتك. أرسل رابطًا بالشكل: <code>https://t.me/اسم_القناة/123?comment=456</code>"
T["en"]["mf_post_bad"] = "❌ This doesn't look like a comment link from your channel's post. Send a link like: <code>https://t.me/channel_name/123?comment=456</code>"
T["ar"]["mf_post_started"] = "🎮 بدأت اللعبة في القناة، والنقاش في تعليقات المنشور 👇\n{link}"
T["en"]["mf_post_started"] = "🎮 The game started in the channel; discussion is in the post's comments 👇\n{link}"
T["ar"]["mf_started_post"] = "🎭 <b>بدأت لعبة مافيا جديدة في القناة!</b>\n\nالتجميع شغّال الآن، اضغط على الزر أدناه للدخول إلى اللوبي والانضمام قبل ما تبدأ."
T["en"]["mf_started_post"] = "🎭 <b>A new Mafia game has started in the channel!</b>\n\nPlayers are gathering now. Tap the button below to join the lobby before it begins."

T["ar"]["mf_discuss_line"] = "💬 <b>النقاش في تعليقات المنشور الموجود بالزر</b> 👇"
T["en"]["mf_discuss_line"] = "💬 <b>Discussion in the post's comments</b> 👇 (playing and voting stay here)"
T["ar"]["mf_discuss_btn"] = "💬 النقاش في التعليقات"
T["en"]["mf_discuss_btn"] = "💬 Discuss in comments"


T["ar"]["mf_news"] = "📰 <b>أخبار الليلة {ord}</b>\n\n{body}"
T["en"]["mf_news"] = "📰 <b>Night {ord} news</b>\n\n{body}"

T["ar"]["mf_r_mayor"] = "العمدة"
T["en"]["mf_r_mayor"] = "Mayor"
T["ar"]["mf_desc_mayor"] = "🎖 أنت العمدة، من المواطنين. لا قدرة لك ليلًا. في النهار يمكنك أن تكشف نفسك مرة واحدة فقط: بعدها يُحسب صوتك مرتين. إن مت قبل أن تكشف، يبقى دورك مجهولًا."
T["en"]["mf_desc_mayor"] = "🎖 You're the Mayor, a citizen. No night power. In the day you may reveal yourself once: after that your vote counts twice. If you die before revealing, your role stays unknown."
T["ar"]["mf_mayor_dm"] = "🎖 بدأ التصويت الصباحي. تقدر تكشف نفسك الآن (مرة واحدة فقط)، فيُحسب صوتك مرتين من تلك اللحظة."
T["en"]["mf_mayor_dm"] = "🎖 Morning voting has started. You can reveal yourself now (once only), and your vote counts twice from then on."
T["ar"]["mf_reveal_btn"] = "🎖 اكشف نفسي"
T["en"]["mf_reveal_btn"] = "🎖 Reveal myself"
T["ar"]["mf_mayor_revealed"] = '🎖 <b>「 الكشف! 」</b>\nالعمدة <b>{name}</b> يكشف عن نفسه أمام الجميع!\nمن الآن يُحسب صوته مرتين.'
T["en"]["mf_mayor_revealed"] = "🎖 <b>{name}</b> is the Mayor! Their vote counts twice from now on."
T["ar"]["mf_already_revealed"] = "العمدة كشف نفسه من قبل."
T["en"]["mf_already_revealed"] = "The mayor has already revealed."

T["ar"]["mf_vote_pending"] = '⏳ <b>「 ما زالوا يترددون… 」</b>\n{names}'
T["en"]["mf_vote_pending"] = "⏳ <b>Not voted yet:</b> {names}"
T["ar"]["mf_vote_all"] = '✅ <b>「 اكتمل الحكم 」</b> الكل صوّت.'
T["en"]["mf_vote_all"] = "✅ <b>Everyone voted</b>"

T["ar"]["mf_dm_removed"] = "⚠️ ما قدرت أرسل الدور لـ {names} (لم يفتحوا البوت بالخاص أو حظروه)، فتم استبعادهم وإعادة توزيع الأدوار."
T["en"]["mf_dm_removed"] = "⚠️ I couldn't send a role to {names} (they haven't opened the bot or blocked it). They were removed and roles were dealt again."
T["ar"]["mf_night_remind"] = '⏰ <b>「 الفجر يقترب… 」</b>\nتصرّف الآن من الأزرار قبل أن يفوت الوقت.'
T["en"]["mf_night_remind"] = "⏰ Reminder: night ends soon, act now with the buttons."
T["ar"]["mf_vote_remind"] = '⏰ <b>「 لم تُدلِ بصوتك بعد! 」</b>\nصوّت قبل أن يُغلق باب الحكم، ومن يصمت يُحسب صوته على نفسه.'
T["en"]["mf_vote_remind"] = "⏰ Reminder: you haven't voted yet! Vote before time runs out; if you don't, your vote counts for yourself."
T["ar"]["mf_gone_stop"] = "⚠️ توقفت لعبة المافيا لأن الرسالة الحيّة حُذفت. ابدأ لعبة جديدة."
T["en"]["mf_gone_stop"] = "⚠️ The mafia game stopped because its live message was deleted. Start a new game."

T["ar"]["mf_mayor_warn"] = '🎖 <b>「 تحذير… العمدة بيننا 」</b>\nالعمدة <b>{name}</b> كشف نفسه! تقدرون تقتلونه، لكن الطبيب قد يحميه. أو اكسبوه إلى صفكم… فصوته إذا صوّت عليكم يُحسب مرتين.'
T["en"]["mf_mayor_warn"] = "🎖 The Mayor <b>{name}</b> revealed! Be careful: you can kill them, but the doctor may protect them. Or win them over, since their vote counts twice against you."
T["ar"]["mf_joker_out"] = '🃏 <b>「 الضحكة الأخيرة… 」</b>\n<b>{name}</b>\nهو المجنون! قبل أن يُسحب إلى الظلام، يختار من يرافقه.\n⏳ {s} ثانية، وإن لم يختر اختار القدر.'
T["en"]["mf_joker_out"] = "🃏 <b>{name}</b> was the Joker! Choose who they take with them ({s} seconds; if no one chooses, the bot does)."
T["ar"]["mf_joker_took"] = '🃏 <b>「 لن يخرج وحده… 」</b>\n<b>{joker}</b>\nسحب معه\n<b>{victim}</b>\nإلى الظلام!'
T["en"]["mf_joker_took"] = "🃏 <b>{joker}</b> took <b>{victim}</b> with them!"

T["ar"]["mf_desc_joker"] = "🃏 أنت المجنون، من المواطنين. لا قدرة لك ليلًا. إن طُردت بالتصويت يُكشف دورك، ويختار أحد الأحياء يسحبه معك خلال 60 ثانية، وإلا يختار البوت."
T["en"]["mf_desc_joker"] = "🃏 You're the Joker, on the citizens' side. No night power. If voted out, your role is revealed and someone alive is taken with you within 60 seconds, otherwise the bot picks."


T["ar"]["mf_roles_label"] = "الأدوار"
T["en"]["mf_roles_label"] = "Roles"
T["ar"]["mf_players_label"] = "المنضمون"
T["en"]["mf_players_label"] = "Players"
T["ar"]["mf_join_hint"] = "اضغط «شارك» للدخول،\nوبعدها يصلك في الخاص زر «❓ كيف ألعب؟» لتعرف كل شيء."
T["en"]["mf_join_hint"] = "Tap «Join» to enter; you'll then get a «❓ How to play» button in private."
T["ar"]["mf_help_btn"] = "❓ كيف ألعب؟"
T["en"]["mf_help_btn"] = "❓ How to play"
T["ar"]["mf_help_long"] = (
"🎌 <b>المافيا · دليل اللعبة الكامل</b>\n━━━━━━━━━━━━━━━━\n"
"🎯 <b>الهدف</b>\n"
"• المواطنون (ومعهم العمدة والطبيب والمحقق والمجنون) يكشفون القتلة ويطردونهم بالتصويت.\n"
"• القتلة يتخلصون من المواطنين حتى يتساووا معهم، أو يتجاوزوهم.\n\n"
"🎭 <b>الأدوار</b>\n"
"🔪 <b>القاتل:</b> كل ليلة يختار ضحية مع بقية القتلة، والأكثر أصواتًا يُقتل.\n"
"🩺 <b>الطبيب:</b> كل ليلة يحمي لاعبًا (ويحق له حماية نفسه). إن كان الهدف محميًا، ينجو.\n"
"🔍 <b>المحقق:</b> كل ليلة يكشف فريق لاعب: مافيا أو مواطنون.\n"
"🎖 <b>العمدة:</b> من المواطنين. يكشف نفسه مرة واحدة في النهار، فيُحسب صوته مرتين من تلك اللحظة.\n"
"🃏 <b>المجنون:</b> من المواطنين. إن طُرد بالتصويت يُكشف دوره، ويختار أحدًا يسحبه معه خلال 60 ثانية.\n"
"👥 <b>المواطن:</b> لا قدرة له، قوته في التصويت وفي الكشف عن القتلة.\n\n"
"🌙 <b>الليل</b>\n"
"القتلة يختارون ضحية، والطبيب يحمي، والمحقق يكشف. كل ذلك من الخاص بالأزرار. وإن لم يختر القتلة أحدًا يختار البوت بالنيابة عنهم.\n\n"
"🌅 <b>الصباح</b>\n"
"يُعلن إن قُتل أحد، أو إن الضحية كانت محمية، أو إن ليلة هادئة مرت.\n\n"
"☀️ <b>النهار</b>\n"
"تناقشون في التعليقات أو القناة، ثم كل حي يصوّت لطرد من يشتبه به، أو «تخطّي». من لا يصوّت يُحسب صوته على نفسه ولا يطرد أحدًا.\n"
"⚖️ يُطرد صاحب <b>الأصوات الأكثر</b>. التعادل على الأعلى = لا طرد.\n\n"
"⏳ <b>الأوقات:</b> الانتظار 5 دقائق، والليل والنهار يعدّلهما المضيف من إعداداته.\n"
"⚠️ إذا مرت 3 جولات متتالية بلا قتل ولا طرد، يختار القدر لاعبًا عشوائيًا يخرج.\n"
"━━━━━━━━━━━━━━━━\n"
"<i>أسرار الأدوار تُكشف في النهاية فقط. لا تكشف دورك بنفسك!</i>")
T["en"]["mf_help_long"] = (
"🎌 <b>Mafia · Full guide</b>\n━━━━━━━━━━━━━━━━\n"
"🎯 <b>Goal</b>\n"
"• Citizens (with the Mayor, Doctor, Detective and Joker) find and vote out the killers.\n"
"• Killers eliminate citizens until they equal or outnumber them.\n\n"
"🎭 <b>Roles</b>\n"
"🔪 <b>Killer:</b> each night picks a victim with the other killers; the most-voted dies.\n"
"🩺 <b>Doctor:</b> each night protects one player (including self). A protected target survives.\n"
"🔍 <b>Detective:</b> each night checks a player's team: mafia or citizens.\n"
"🎖 <b>Mayor:</b> a citizen. Reveals once during the day; their vote then counts twice.\n"
"🃏 <b>Joker:</b> a citizen. If voted out, the role is revealed and takes one living player along within 60 seconds.\n"
"👥 <b>Citizen:</b> no power; strength in voting and finding killers.\n\n"
"🌙 <b>Night</b>: killers pick, doctor protects, detective checks; all with buttons in private. If no killer picks, the bot picks for them.\n\n"
"🌅 <b>Morning</b>: announces a death, a protected target, or a quiet night.\n\n"
"☀️ <b>Day</b>: discuss, then every living player votes to eliminate a suspect, or skips. Not voting counts as a vote for yourself (eliminates nobody).\n"
"⚖️ The player with the <b>most votes</b> is eliminated. A tie for first = no elimination.\n\n"
"⏳ <b>Timers</b>: 5 minutes to join; the host sets night and day times.\n"
"⚠️ If 3 rounds in a row have no death or vote, fate picks a random player to leave.\n"
"━━━━━━━━━━━━━━━━\n"
"<i>Roles stay secret until the end. Don't reveal yours!</i>")

# ── النقاش قبل التصويت + أوقات جديدة ──
T["ar"]["mf_discuss_live"] = '💬 <b>「 النهار {r} · وقت النقاش 」</b>\n━━━━━━━━━━━━━━━━\n⏳ {s} ثانية للنقاش\n👥 الأحياء ({n}):\n{names}\n🎩 المافيا المتبقون: <b>{k}</b>\n━━━━━━━━━━━━━━━━\n<i>ناقشوا الآن في المجموعة أو التعليقات. بعد انتهاء الوقت تُفتح أزرار التصويت.</i>'
T["en"]["mf_discuss_live"] = '💬 <b>Day {r} · Discussion</b>\n━━━━━━━━━━━━━━━━\n⏳ {s}s to discuss\n👥 Alive ({n}):\n{names}\n🎩 Mafia left: <b>{k}</b>\n━━━━━━━━━━━━━━━━\n<i>Talk it out now. Voting buttons open when the time is up.</i>'
T["ar"]["mf_discuss_dm"] = '💬 بدأ النهار، ووقت النقاش {s} ثانية.\nاضغط الزر وشارك في النقاش، وبعده يبدأ التصويت.'
T["en"]["mf_discuss_dm"] = '💬 Day has begun. You have {s}s to discuss.\nTap the button to join the discussion; voting starts afterwards.'
T["ar"]["btn_go_discuss"] = "💬 مكان النقاش"
T["en"]["btn_go_discuss"] = "💬 Discussion"
T["ar"]["mf_discuss_wait"] = "التصويت يفتح بعد انتهاء وقت النقاش."
T["en"]["mf_discuss_wait"] = "Voting opens after the discussion ends."
T["ar"]["mf_tm_night"] = "🎩 قتل المافيا: {s}ث"
T["en"]["mf_tm_night"] = "🎩 Mafia kill: {s}s"
T["ar"]["mf_tm_discuss"] = "💬 النقاش: {s}ث"
T["en"]["mf_tm_discuss"] = "💬 Discussion: {s}s"
T["ar"]["mf_tm_day"] = "🗳 التصويت: {s}ث"
T["en"]["mf_tm_day"] = "🗳 Voting: {s}s"

T["ar"]["mf_help_long"] = (
"🎌 <b>المافيا · دليل اللعبة الكامل</b>\n━━━━━━━━━━━━━━━━\n"
"🎯 <b>الهدف</b>\n"
"• المواطنون (ومعهم العمدة والطبيب والمحقق والمجنون والقناص) يكشفون القتلة ويطردونهم بالتصويت.\n"
"• القتلة يتخلصون من المواطنين حتى يتساووا معهم، أو يتجاوزوهم.\n\n"
"🎭 <b>الأدوار</b>\n"
"🔪 <b>القاتل:</b> كل ليلة يختار ضحية مع بقية القتلة، والأكثر أصواتًا يُقتل.\n"
"🩺 <b>الطبيب:</b> كل ليلة يحمي لاعبًا (ويحق له حماية نفسه). إن كان الهدف محميًا، ينجو.\n"
"🔍 <b>المحقق:</b> كل ليلة يكشف فريق لاعب: مافيا أو مواطنون.\n"
"🎖 <b>العمدة:</b> من المواطنين. يكشف نفسه مرة واحدة في النهار، فيُحسب صوته مرتين من تلك اللحظة.\n"
"🃏 <b>المجنون:</b> من المواطنين. إن طُرد بالتصويت يُكشف دوره، ويختار أحدًا يسحبه معه خلال 60 ثانية.\n"
"🎯 <b>القناص:</b> من المواطنين، ويظهر من 10 لاعبين. عنده رصاصتان في اللعبة كلها، كل ليلة يطلق على لاعب أو يختار «لا أطلق». إن أصاب مافيا مات وكمل القناص، وإن أصاب مواطنًا مات الاثنان. والطبيب يقدر يحمي الهدف من الرصاصة.\n"
"👥 <b>المواطن:</b> لا قدرة له، قوته في النقاش والتصويت.\n\n"
"🌙 <b>الليل</b>\n"
"القتلة يختارون ضحية، والطبيب يحمي، والمحقق يكشف، والقناص يطلق أو يمتنع. كل ذلك من الخاص بالأزرار. وإن لم يختر القتلة أحدًا يختار البوت بالنيابة عنهم.\n\n"
"🌅 <b>الصباح</b>\n"
"يُعلن إن قُتل أحد، أو إن الضحية كانت محمية، أو إن ليلة هادئة مرت.\n\n"
"☀️ <b>النهار</b>\n"
"1️⃣ <b>النقاش:</b> تتكلمون في المجموعة أو التعليقات، وتصلك رسالة خاصة فيها زر يودي لمكان النقاش.\n"
"2️⃣ <b>التصويت:</b> بعد انتهاء النقاش تُفتح الأزرار، فكل حي يطرد من يشتبه به أو يضغط «تخطّي».\n"
"من لا يصوّت يُحسب صوته على نفسه ولا يطرد أحدًا.\n"
"⚖️ يُطرد صاحب <b>الأصوات الأكثر</b>. التعادل على الأعلى = لا طرد.\n\n"
"⏳ <b>الأوقات الافتراضية:</b> الانتظار 5 دقائق، والنقاش دقيقتان، والتصويت دقيقة، وقتل المافيا دقيقة. والمضيف يعدّلها من إعداداته.\n"
"⚠️ إذا مرت 3 جولات متتالية بلا قتل ولا طرد، يختار القدر لاعبًا عشوائيًا يخرج.\n"
"━━━━━━━━━━━━━━━━\n"
"<i>أسرار الأدوار تُكشف في النهاية فقط. لا تكشف دورك بنفسك!</i>")

T["en"]["mf_help_long"] = (
"🎌 <b>Mafia · Full guide</b>\n━━━━━━━━━━━━━━━━\n"
"🎯 <b>Goal</b>\n"
"• Citizens (with the Mayor, Doctor, Detective, Joker and Sniper) find and vote out the killers.\n"
"• Killers eliminate citizens until they equal or outnumber them.\n\n"
"🎭 <b>Roles</b>\n"
"🔪 <b>Killer:</b> each night picks a victim with the other killers; the most-voted dies.\n"
"🩺 <b>Doctor:</b> each night protects one player (including self). A protected target survives.\n"
"🔍 <b>Detective:</b> each night checks a player's team: mafia or citizens.\n"
"🎖 <b>Mayor:</b> a citizen. Reveals once during the day; their vote then counts twice.\n"
"🃏 <b>Joker:</b> a citizen. If voted out, the role is revealed and takes one living player along within 60 seconds.\n"
"🎯 <b>Sniper:</b> a citizen, appears from 10 players. Two bullets for the whole game; each night shoots a player or holds fire. Hit a mafia: they die and the sniper carries on. Hit a citizen: both die. The doctor can protect the target from the shot.\n"
"👥 <b>Citizen:</b> no power; strength in discussion and voting.\n\n"
"🌙 <b>Night</b>: killers pick, doctor protects, detective checks, sniper shoots or holds fire; all with buttons in private. If no killer picks, the bot picks for them.\n\n"
"🌅 <b>Morning</b>: announces a death, a protected target, or a quiet night.\n\n"
"☀️ <b>Day</b>\n"
"1️⃣ <b>Discussion:</b> talk in the group or comments; a private message with a button takes you there.\n"
"2️⃣ <b>Voting:</b> when discussion ends the buttons open; every living player votes to eliminate a suspect, or skips. Not voting counts as a vote for yourself.\n"
"⚖️ The player with the <b>most votes</b> is eliminated. A tie for first = no elimination.\n\n"
"⏳ <b>Default times:</b> join 5 min, discussion 3 min, voting 1 min, mafia kill 1 min. The host can change them.\n"
"⚠️ If 3 rounds in a row have no death or vote, fate picks a random player to leave.\n"
"━━━━━━━━━━━━━━━━\n"
"<i>Roles stay secret until the end. Don't reveal yours!</i>")

T["ar"]["btn_bot_game"] = "🎮 بوت اللعبة"
T["en"]["btn_bot_game"] = "🎮 Game bot"
T["ar"]["mf_not_player"] = "أنت لست مشاركًا في هذه اللعبة."
T["en"]["mf_not_player"] = "You are not a player in this game."

T["ar"]["mf_reveal_cfg"] = "👁 إظهار الدور عند الموت"
T["en"]["mf_reveal_cfg"] = "👁 Reveal role on death"
T["ar"]["mf_role_shown"] = "🎭 كان دوره: {role}"
T["en"]["mf_role_shown"] = "🎭 Their role was: {role}"

T["ar"]["mf_dm_removed"] = "⚠️ ما قدرت أرسل الدور لـ {names} (لم يفتحوا البوت بالخاص أو حظروه)، فتم استبعادهم.\n⏳ نفتح اللوبي {s} ثانية، ينضم غيرهم الآن."
T["en"]["mf_dm_removed"] = "⚠️ I couldn't send a role to {names} (they haven't opened the bot or blocked it), so they were removed.\n⏳ The lobby reopens for {s} seconds for others to join."

T["ar"]["mf_protect_repeat"] = "ما تقدر تحمي نفس الشخص ليلتين متتاليتين. اختر غيره."
T["en"]["mf_protect_repeat"] = "You can't protect the same person two nights in a row. Pick someone else."
T["ar"]["mf_ready_host"] = "✅ اكتمل الحد الأدنى ({n} لاعبين). تقدر تبدأ الآن، أو تنتظر انضمام غيرهم."
T["en"]["mf_ready_host"] = "✅ Minimum reached ({n} players). You can start now, or wait for more to join."

# ── مافيا أونلاين (otaku_bot/mafia_online.py) ──
T["ar"]["btn_mafia_online"] = "🎩 مافيا أونلاين"
T["en"]["btn_mafia_online"] = "🎩 Mafia online"
T["ar"]["mo_queued"] = "⏳ انضممت لطابور المافيا أونلاين ({n} الآن).\nتبدأ عند اكتمال 8 لاعبين، أو بعد {s} ثانية إن وُجد {min} على الأقل."
T["en"]["mo_queued"] = "⏳ You joined the Mafia online queue ({n} now).\nStarts at 8 players, or after {s}s if at least {min} are waiting."
T["ar"]["mo_timeout"] = "⌛ لم يكتمل العدد ({min} لاعبين على الأقل). جرّب مرة أخرى."
T["en"]["mo_timeout"] = "⌛ Not enough players ({min} needed). Try again."
T["ar"]["mo_already"] = "أنت في الطابور بالفعل."
T["en"]["mo_already"] = "You're already in the queue."
T["ar"]["mo_busy"] = "أنت في لعبة حاليًا، أنهِها أولًا."
T["en"]["mo_busy"] = "You're in a game right now. Finish it first."
T["ar"]["mo_cancel_btn"] = "❌ إلغاء الانتظار"
T["en"]["mo_cancel_btn"] = "❌ Cancel waiting"
T["ar"]["mo_cancelled"] = "تم إلغاء انتظارك."
T["en"]["mo_cancelled"] = "Your wait was cancelled."
T["ar"]["mo_started"] = "🎩 بدأت مافيا أونلاين مع {n} لاعبًا. أدوارك تصلك الآن في الخاص."
T["en"]["mo_started"] = "🎩 Online Mafia started with {n} players. Your role arrives now."
T["ar"]["mo_killer_mates"] = "🔪 زملاؤك القتلة: {names}"
T["en"]["mo_killer_mates"] = "🔪 Your fellow killers: {names}"
T["ar"]["mo_night"] = "🌙 <b>「 الليلة {r} 」</b>\nالقتلة والطبيب والمحقق يختارون الآن (⏳ {s} ثانية). الباقون ينتظرون الفجر.\n👥 الأحياء: <b>{alive}</b>\n🎩 المافيا المتبقون: <b>{mafia}</b>"
T["en"]["mo_night"] = "🌙 <b>Night {r}</b>\nThe killers, doctor and detective choose now ({s}s). Everyone else waits for dawn.\n👥 Alive: <b>{alive}</b>\n🎩 Mafia left: <b>{mafia}</b>"
T["ar"]["mo_night_wait"] = "🌙 أنت مواطن، انتظر الفجر."
T["en"]["mo_night_wait"] = "🌙 You're a citizen. Wait for dawn."
T["ar"]["mo_pick_killer"] = "🔪 اختر ضحية الليلة:"
T["en"]["mo_pick_killer"] = "🔪 Pick tonight's victim:"
T["ar"]["mo_pick_doctor"] = "🩺 اختر من تحميه الليلة (لا تقدر تحمي نفس الشخص ليلتين متتاليتين):"
T["en"]["mo_pick_doctor"] = "🩺 Pick who to protect tonight (not the same person two nights in a row):"
T["ar"]["mo_pick_detective"] = "🔍 اختر من تكشف فريقه:"
T["en"]["mo_pick_detective"] = "🔍 Pick whose team to check:"
T["ar"]["mo_late"] = "انتهى وقت هذه المرحلة."
T["en"]["mo_late"] = "This phase is over."
T["ar"]["mo_not_yours"] = "هذا الزر ليس لدورك."
T["en"]["mo_not_yours"] = "This button isn't for your role."
T["ar"]["mo_not_alive"] = "الميت لا يصوّت."
T["en"]["mo_not_alive"] = "The dead can't vote."
T["ar"]["mo_bad_target"] = "هذا الاختيار غير صالح."
T["en"]["mo_bad_target"] = "That choice isn't valid."
T["ar"]["mo_picked"] = "✅ تم اختيارك."
T["en"]["mo_picked"] = "✅ Choice saved."
T["ar"]["mo_talk"] = "☀️ <b>「 النهار {r} · النقاش 」</b>\nاكتبوا رسائلكم هنا، وتصل للجميع باسمك ({s} ثانية). ثم يبدأ التصويت.\n<i>الرسالة الواحدة كل 3 ثوانٍ، والحد 300 حرف.</i>\n👥 الأحياء: <b>{alive}</b>\n🎩 المافيا المتبقون: <b>{mafia}</b>"
T["en"]["mo_talk"] = "☀️ <b>Day {r} · Discussion</b>\nWrite your messages here; they reach everyone with your name ({s}s). Voting follows.\n<i>One message every 3 seconds, 300 characters max.</i>\n👥 Alive: <b>{alive}</b>\n🎩 Mafia left: <b>{mafia}</b>"
T["ar"]["mo_dead_talk"] = "أنت خارج اللعبة، تتابع فقط."
T["en"]["mo_dead_talk"] = "You're out of the game; you can only watch."
T["ar"]["mo_talk_rate"] = "⏳ انتظر ثلاث ثوانٍ قبل الرسالة التالية."
T["en"]["mo_talk_rate"] = "⏳ Wait three seconds before the next message."
T["ar"]["mo_talk_long"] = "الرسالة طويلة (الحد {n} حرف)."
T["en"]["mo_talk_long"] = "Message too long (max {n} characters)."
T["ar"]["mo_say"] = "👤 <b>{name}</b>: {text}"
T["en"]["mo_say"] = "👤 <b>{name}</b>: {text}"
T["ar"]["mo_vote_start"] = "🗳 <b>「 بدأ التصويت 」</b> ({s} ثانية). صوّت من الأزرار في الخاص.\n👥 الأحياء: <b>{alive}</b>\n🎩 المافيا المتبقون: <b>{mafia}</b>"
T["en"]["mo_vote_start"] = "🗳 <b>Voting started</b> ({s}s). Vote with the buttons in private.\n👥 Alive: <b>{alive}</b>\n🎩 Mafia left: <b>{mafia}</b>"
T["ar"]["mo_vote_pick"] = "🗳 من تشك فيه؟ من لا يصوّت يُحسب صوته على نفسه."
T["en"]["mo_vote_pick"] = "🗳 Who do you suspect? If you don't vote, your vote counts for yourself."
T["ar"]["mo_end_town"] = "🏆 <b>فاز المواطنون!</b> تم طرد كل القتلة."
T["en"]["mo_end_town"] = "🏆 <b>Citizens win!</b> Every killer is out."
T["ar"]["mo_end_mafia"] = "🏆 <b>فازت المافيا!</b> تساوى القتلة مع الباقين."
T["en"]["mo_end_mafia"] = "🏆 <b>Mafia wins!</b> The killers equal the rest."

T["ar"]["mo_reveal_btn"] = "🎖 اكشف نفسي (مرة واحدة)"
T["en"]["mo_reveal_btn"] = "🎖 Reveal myself (once)"
T["ar"]["mo_already_revealed"] = "كشفت نفسك من قبل."
T["en"]["mo_already_revealed"] = "You already revealed yourself."
T["ar"]["mo_mayor_revealed"] = "🎖 <b>كشف العمدة عن نفسه: {name}</b>\nصوته يُحسب مرتين من الآن."
T["en"]["mo_mayor_revealed"] = "🎖 <b>The Mayor revealed: {name}</b>\nTheir vote counts twice from now on."
T["ar"]["mo_joker_out"] = "🃏 <b>كان المجنون:</b>\n<b>{name}</b>\nيختار من يسحبه معه خلال {s} ثانية، وإلا يختار البوت."
T["en"]["mo_joker_out"] = "🃏 <b>{name} was the Joker!</b>\nThey choose who to take with them within {s} seconds; otherwise the bot picks."
T["ar"]["mo_joker_pick"] = "🃏 اختر من تسحبه معك:"
T["en"]["mo_joker_pick"] = "🃏 Pick who to take with you:"
T["ar"]["mo_joker_took"] = "🃏 سحب المجنون معه:\n<b>{name}</b>"
T["en"]["mo_joker_took"] = "🃏 The Joker took {name} with them."

T["ar"]["mo_help_btn"] = "❓ شرح المافيا"
T["en"]["mo_help_btn"] = "❓ Mafia guide"
T["ar"]["mo_help_long"] = (
"🎌 <b>مافيا أونلاين · الشرح</b>\n━━━━━━━━━━━━━━━━\n"
"🎯 <b>الهدف</b>\n"
"المواطنون يكشفون القتلة ويطردونهم بالتصويت. القتلة يقتلون حتى يتساووا مع الباقين.\n\n"
"🎟 <b>الدخول</b>\n"
"اضغط «مافيا أونلاين» وانتظر في الطابور. تبدأ الغرفة عند اكتمال 8 لاعبين (بعد 30 ثانية تنتظر من يلحق حتى 15)، أو بعد 3 دقائق إذا وُجد 5 على الأقل.\n\n"
"🎭 <b>الأدوار</b>\n"
"🔪 <b>القاتل:</b> كل ليلة يختار ضحية مع زملائه.\n"
"🔍 <b>المحقق:</b> كل ليلة يكشف فريق لاعب.\n"
"🩺 <b>الطبيب:</b> كل ليلة يحمي لاعبًا، لكن لا يحمي نفس الشخص ليلتين متتاليتين. (من 7 لاعبين)\n"
"🎖 <b>العمدة:</b> يكشف نفسه مرة واحدة في النهار، فيُحسب صوته مرتين. (من 10 لاعبين)\n"
"🃏 <b>المجنون:</b> من المواطنين. إذا طُرد يسحب معه لاعبًا خلال 60 ثانية. (من 11 لاعبًا)\n"
"🎯 <b>القناص:</b> رصاصتان في اللعبة، يطلق ليلًا أو يمتنع. مافيا: يموت المافيا ويكمل. مواطن: يموت الاثنان. الطبيب يحمي من الرصاصة. (من 12 لاعبًا)\n"
"🤐 <b>المُسكِت:</b> من المافيا. كل ليلة يسكّت لاعبًا (يجوز نفسه): لا كتابة ولا تصويت طوال النهار، ولا نفس اللاعب مرتين متتاليتين. إن لم يختر يختار البوت عنه. (من 9 لاعبين)\n"
"👔 <b>زعيم المافيا:</b> يبدو مواطنًا للمحقق، ولا يقتل إلا بعد موت القتلة. (من 13 لاعبًا)\n"
"👥 <b>المواطن:</b> قوته في النقاش والتصويت.\n\n"
"🌙 <b>الليل</b>\n"
"تصلك الأزرار في الخاص. إن لم يختر القتلة أحدًا يختار البوت.\n\n"
"☀️ <b>النهار</b>\n"
"1️⃣ <b>النقاش:</b> اكتب رسالتك هنا، وتصل للجميع باسمك. رسالة كل 3 ثوانٍ، والحد 300 حرف.\n"
"2️⃣ <b>التصويت:</b> تُفتح الأزرار في الخاص، وصوّت على من تشك فيه أو تخطّى. من لا يصوّت يُحسب صوته على نفسه.\n"
"⚖️ يُطرد صاحب <b>الأصوات الأكثر</b>، والتعادل على الأعلى = لا طرد.\n\n"
"⏳ <b>الأوقات:</b> الليل دقيقة، والنقاش دقيقتان، والتصويت دقيقة.\n"
"━━━━━━━━━━━━━━━━\n"
"<i>الأدوار سرّية حتى نهاية اللعبة، لا تكشف دورك بنفسك!</i>")
T["en"]["mo_help_long"] = (
"🎌 <b>Mafia online · Guide</b>\n━━━━━━━━━━━━━━━━\n"
"🎯 <b>Goal</b>\n"
"Citizens find and vote out the killers. Killers kill until they equal the rest.\n\n"
"🎟 <b>Joining</b>\n"
"Tap «Mafia online» and wait in the queue. The room starts at 8 players (after a 30-second window for more up to 15), or after 3 minutes if at least 5 are waiting.\n\n"
"🎭 <b>Roles</b>\n"
"🔪 <b>Killer:</b> each night picks a victim with the other killers.\n"
"🔍 <b>Detective:</b> each night checks a player's team.\n"
"🩺 <b>Doctor:</b> each night protects a player, but never the same person two nights in a row. (from 7 players)\n"
"🎖 <b>Mayor:</b> reveals once during the day; their vote then counts twice. (from 10 players)\n"
"🃏 <b>Joker:</b> a citizen. If voted out, takes a player with them within 60 seconds. (from 11 players)\n"
"🎯 <b>Sniper:</b> two bullets for the whole game, shoots at night or holds fire. Mafia: it dies and the sniper carries on. Citizen: both die. The doctor can protect from the shot. (from 12 players)\n"
"🤐 <b>Silencer:</b> mafia. Each night silences a player (self allowed): no writing, no voting all day; not the same player twice in a row. If he doesn't pick, the bot picks. (from 9 players)\n"
"👔 <b>Mafia boss:</b> looks like a citizen to the detective, and kills only once the killers are dead. (from 13 players)\n"
"👥 <b>Citizen:</b> strength in discussion and voting.\n\n"
"🌙 <b>Night</b>: buttons arrive in private. If no killer picks, the bot picks.\n\n"
"☀️ <b>Day</b>\n"
"1️⃣ <b>Discussion:</b> write your message here; it reaches everyone with your name. One message every 3 seconds, 300 characters max.\n"
"2️⃣ <b>Voting:</b> buttons open in private. Vote for a suspect or skip. Not voting counts as a vote for yourself.\n"
"⚖️ The player with the <b>most votes</b> is eliminated; a tie for first = no elimination.\n\n"
"⏳ <b>Times:</b> night 1 minute, discussion 3 minutes, voting 1 minute.\n"
"━━━━━━━━━━━━━━━━\n"
"<i>Roles stay secret until the end. Don't reveal yours!</i>")

T["ar"]["btn_online_notify"] = "🔔 إشعار الأونلاين"
T["en"]["btn_online_notify"] = "🔔 Online alerts"
T["ar"]["on_notify_on"] = "🔔 تم تفعيل إشعارات الأونلاين. بيوصلك تنبيه عند فتح أي طابور."
T["en"]["on_notify_on"] = "🔔 Online alerts are on. You'll get a message when a queue opens."
T["ar"]["on_notify_off"] = "🔕 تم إيقاف إشعارات الأونلاين."
T["en"]["on_notify_off"] = "🔕 Online alerts are off."
T["ar"]["on_notify_open"] = "🎮 بدأ طابور <b>{game}</b> الآن، تحب تنضم؟"
T["en"]["on_notify_open"] = "🎮 A <b>{game}</b> queue just opened. Want to join?"
T["ar"]["on_notify_join"] = "✅ انضم الآن"
T["en"]["on_notify_join"] = "✅ Join now"

T["ar"]["ar_title_xo"] = "❌⭕ إكس أو"
T["en"]["ar_title_xo"] = "❌⭕ Tic-tac-toe"
T["ar"]["ar_title_rps"] = "✊✋✌️ حجرة ورقة مقص"
T["en"]["ar_title_rps"] = "✊✋✌️ Rock Paper Scissors"
T["ar"]["ar_title_c4"] = "🔴🟡 أربعة في صف"
T["en"]["ar_title_c4"] = "🔴🟡 Connect Four"
T["ar"]["ar_friend_btn"] = "👥 تحدّي صديق"
T["en"]["ar_friend_btn"] = "👥 Challenge a friend"
T["ar"]["ar_menu"] = "🎲 <b>ألعاب ثنائية</b>\nاختر اللعبة: 🌐 اللعب مع أي شخص من الطابور، أو 👥 تحدّي صديق برابط."
T["en"]["ar_menu"] = "🎲 <b>Two-player games</b>\nPick a game: play a random online opponent, or 👥 challenge a friend with a link."
T["ar"]["ar_vs"] = "ضد {name}"
T["en"]["ar_vs"] = "vs {name}"
T["ar"]["ar_your_turn"] = "🟢 دورك الآن"
T["en"]["ar_your_turn"] = "🟢 Your turn"
T["ar"]["ar_their_turn"] = "⏳ دور الخصم"
T["ar"]["sp_vote_req_btn"] = "🗳 نبي التصويت"
T["en"]["sp_vote_req_btn"] = "🗳 Let's vote"
T["ar"]["sp_vote_req_ok"] = "✅ تم تسجيل طلبك"
T["en"]["sp_vote_req_ok"] = "✅ Noted"
T["ar"]["ar_cancelled"] = "⛔ تم إلغاء المباراة."
T["en"]["ar_cancelled"] = "⛔ The match was cancelled."
T["ar"]["mf_already_voted"] = "⚠️ أنت صوّتت مسبقاً على {name}، ولا يمكن تغيير صوتك."
T["en"]["mf_already_voted"] = "⚠️ You already voted for {name}. Your vote can't be changed."
T["ar"]["mf_vote_changed"] = "✅ تم تغيير صوتك من {old} إلى {new}"
T["en"]["mf_vote_changed"] = "✅ Vote changed from {old} to {new}"
T["ar"]["mf_skip_name"] = "التخطي"
T["en"]["mf_skip_name"] = "skipping"
T["ar"]["mf_vote_group_remind"] = "⏰ <b>تذكير:</b> ما صوّتوا بعد:{names}\nصوّتوا قبل ما يخلص الوقت!"
T["en"]["mf_vote_group_remind"] = "⏰ <b>Reminder:</b> not voted yet:{names}\nVote before time runs out!"
T["ar"]["mf_check_repeat"] = "🔍 حققت مع هذا الشخص قبل، جرّب شخصاً ما حققت معه بعد."
T["en"]["mf_check_repeat"] = "🔍 You already investigated this person. Pick someone you haven't checked yet."
T["ar"]["mf_mute_btn"] = "🔕 إيقاف إشعارات اللعبة"
T["en"]["mf_mute_btn"] = "🔕 Mute game notifications"
T["ar"]["mf_muted"] = "🔕 تم إيقاف الإشعارات الخاصة عن أحداث اللعبة."
T["en"]["mf_muted"] = "🔕 Private game notifications are off."
T["ar"]["grp_welcome"] = "👋 <b>أهلاً! أنا بوت الأنمي.</b>\n▶️ <b>/play</b> تبدأ لعبة في المجموعة\n⏹ <b>/stop</b> توقف أي لعبة شغالة\n🏆 <b>/gtop</b> ترتيب المجموعة"
T["en"]["grp_welcome"] = "👋 <b>Hi! I'm the Anime bot.</b>\n▶️ <b>/play</b> start a game in the group\n⏹ <b>/stop</b> stop any running game\n🏆 <b>/gtop</b> group ranking"
T["ar"]["mf_executed_killer"] = ('🔪 <b>「 انكشف القاتل! 」</b>\n<b>{name}</b>\n'
    'سقط بالتصويت… وكان من المافيا وكان القاتل!\n<i>المافيا المتبقون: {left}</i>')
T["en"]["mf_executed_killer"] = ('🔪 <b>The killer is exposed!</b>\n<b>{name}</b>\n'
    'Voted out… they were Mafia, and the Killer!\n<i>Mafia left: {left}</i>')
T["ar"]["chess_off"] = "🔧 لعبة الشطرنج متوقفة مؤقتاً."
T["en"]["chess_off"] = "🔧 Chess is paused for now."
T["ar"]["chess_not_ready"] = "⏳ الشطرنج يحتاج تجهيز الرابط، جرّب بعد قليل."
T["en"]["chess_not_ready"] = "⏳ Chess is still setting up. Try again shortly."
T["ar"]["chess_need_user"] = "❌ ما أقدر أعرف من أنت في هذي الرسالة."
T["en"]["chess_need_user"] = "❌ I can't tell who you are from this message."
T["ar"]["chess_lobby"] = "♟ <b>تحدٍّ شطرنج!</b>\nبدأه <b>{name}</b>. اضغط «العب الآن»، وأول من يدخل يصير خصمه."
T["en"]["chess_lobby"] = "♟ <b>Chess challenge!</b>\n<b>{name}</b> started it. Tap «Play now», the first to join becomes the opponent."
T["ar"]["chess_result_win"] = "🏆 فزت بالشطرنج!"
T["en"]["chess_result_win"] = "🏆 You won at chess!"
T["ar"]["chess_result_lose"] = "😵 خسرت بالشطرنج، جرّب مرة ثانية!"
T["en"]["chess_result_lose"] = "😵 You lost at chess, try again!"
T["ar"]["chess_result_draw"] = "🤝 انتهت الشطرنج بالتعادل."
T["en"]["chess_result_draw"] = "🤝 Chess ended in a draw."
T["ar"]["chess_result_win_chat"] = "🏆 انتهت الشطرنج! فاز <b>{name}</b>."
T["en"]["chess_result_win_chat"] = "🏆 Chess is over! <b>{name}</b> wins."
T["ar"]["chess_result_draw_chat"] = "🤝 انتهت الشطرنج بالتعادل."
T["en"]["chess_result_draw_chat"] = "🤝 Chess ended in a draw."
T["ar"]["mf_alive_vote"] = '👥 <b>الأحياء المتبقون ({n}):</b>{names}'
T["en"]["mf_alive_vote"] = '👥 <b>Alive ({n}):</b>{names}'
T["ar"]["btn_vote_place"] = "🗳 مكان التصويت"
T["en"]["btn_vote_place"] = "🗳 Go to the vote"
T["ar"]["mf_executed_joker"] = ('🃏 <b>「 انكشف المجنون! 」</b>\n<b>{name}</b>\n'
    'كان المجنون… وسيسحب معه أحداً إلى الموت!\n<i>يختار من يرافقه خلال 60 ثانية، وإن لم يختر اختار القدر.</i>')
T["en"]["mf_executed_joker"] = ('🃏 <b>The Joker is exposed!</b>\n<b>{name}</b>\n'
    'was the Joker… and will take someone down with them!\n<i>They choose within 60 seconds; if not, fate chooses.</i>')
T["ar"]["mf_mate_picked"] = "🔪 صديقك <b>{name}</b> اختار <b>{target}</b> لقتله. الأسبقية لمن اختار أولاً، فهذا هو الهدف."
T["en"]["mf_mate_picked"] = "🔪 Your fellow killer <b>{name}</b> picked <b>{target}</b>. The first pick decides."
T["ar"]["mf_mate_picked_alert"] = "🔪 صديقك {name} اختار {target} لقتله، والأسبقية له."
T["en"]["mf_mate_picked_alert"] = "🔪 Your fellow killer {name} picked {target}. The first pick decides."
T["ar"]["mf_rematch_notice"] = "🎮 <b>بدأت لعبة مافيا جديدة</b> في نفس الرسالة! اضغط «شارك» للانضمام."
T["en"]["mf_rematch_notice"] = "🎮 <b>A new Mafia game started</b> in the same message! Tap «Join» to play."
T["ar"]["ar_challenge_btn"] = "⚔️ تحدّاني"
T["en"]["ar_challenge_btn"] = "⚔️ Challenge me"
T["ar"]["mf_rematch_btn"] = "🔄 إعادة اللعبة"
T["en"]["mf_rematch_btn"] = "🔄 Play again"
T["ar"]["mf_first_pick"] = "🔪 <b>{name}</b> كان أول من اختار هدفه الليلة."
T["en"]["mf_first_pick"] = "🔪 <b>{name}</b> was the first to pick a target tonight."
T["ar"]["ar_turn_remind"] = "⏰ <b>{name}</b>، دورك في اللعبة! لا تخلّي الخصم ينتظر."
T["en"]["ar_turn_remind"] = "⏰ <b>{name}</b>, it's your move! Don't keep your opponent waiting."
T["en"]["ar_their_turn"] = "⏳ Their turn"
T["ar"]["ar_score"] = "النتيجة: {s}"
T["en"]["ar_score"] = "Score: {s}"
T["ar"]["ar_rps_wait"] = "🤔 اختر حركتك (الأفضل من 3 جولات)"
T["en"]["ar_rps_wait"] = "🤔 Pick your move (best of 3)"
T["ar"]["ar_rps_done"] = "✅ اخترت، بانتظار الخصم"
T["en"]["ar_rps_done"] = "✅ Picked, waiting for the opponent"
T["ar"]["ar_round"] = "الجولة: {a} ضد {b} — فاز {w}"
T["en"]["ar_round"] = "Round: {a} vs {b} — {w} wins"
T["ar"]["ar_round_draw"] = "الجولة: {a} ضد {b} — تعادل"
T["en"]["ar_round_draw"] = "Round: {a} vs {b} — draw"
T["ar"]["ar_win"] = "🏆 فزت!"
T["en"]["ar_win"] = "🏆 You won!"
T["ar"]["ar_lose"] = "😅 خسرت هذه المرة."
T["en"]["ar_lose"] = "😅 You lost this time."
T["ar"]["ar_draw"] = "🤝 تعادل!"
T["en"]["ar_draw"] = "🤝 Draw!"
T["ar"]["ar_again"] = "🎲 ألعاب ثنائية"
T["en"]["ar_again"] = "🎲 Two-player games"
T["ar"]["ar_not_now"] = "ليس دورك، أو الحركة غير صالحة."
T["en"]["ar_not_now"] = "Not your turn, or the move isn't valid."
T["ar"]["ar_busy"] = "أنت في لعبة حاليًا، أنهِها أولًا."
T["en"]["ar_busy"] = "You're in a game right now. Finish it first."
T["ar"]["ar_queued"] = "⏳ انضممت للطابور، بيوصلك خصم قريبًا."
T["en"]["ar_queued"] = "⏳ You joined the queue; an opponent will show up soon."
T["ar"]["ar_cancel"] = "❌ إلغاء"
T["en"]["ar_cancel"] = "❌ Cancel"
T["ar"]["ar_cancelled"] = "تم إلغاء انتظارك."
T["en"]["ar_cancelled"] = "Your wait was cancelled."
T["ar"]["ar_invite"] = "👥 <b>تحدّي {game}</b>\nأرسل هذا الرابط لصديقك، أول من يفتحه يدخل المباراة معك:\n{link}"
T["en"]["ar_invite"] = "👥 <b>{game} challenge</b>\nSend this link to your friend; whoever opens it first joins you:\n{link}"
T["ar"]["ar_invite_gone"] = "هذا الرابط انتهى أو استُخدم."
T["en"]["ar_invite_gone"] = "This link has expired or was already used."
T["ar"]["ar_invite_self"] = "لا تقدر تتحدى نفسك 🙂 أرسل الرابط لصديقك."
T["en"]["ar_invite_self"] = "You can't challenge yourself 🙂 Send the link to a friend."

T["ar"]["ar_menu_btn"] = "🎲 ألعاب ثنائية"
T["en"]["ar_menu_btn"] = "🎲 Two-player games"

T["ar"]["ar_join_btn"] = "✋ شارك"
T["en"]["ar_join_btn"] = "✋ Join"
T["ar"]["ar_waiting"] = "بانتظار لاعب ثانٍ… {names}"
T["en"]["ar_waiting"] = "Waiting for a second player… {names}"
T["ar"]["ar_chat_full"] = "المباراة بدأت أو انتهت."
T["en"]["ar_chat_full"] = "This match has started or ended."
T["ar"]["ar_chat_already"] = "أنت في المباراة بالفعل."
T["en"]["ar_chat_already"] = "You're already in this match."
T["ar"]["ar_chat_turn"] = "🟢 دور: {name}"
T["en"]["ar_chat_turn"] = "🟢 Turn: {name}"
T["ar"]["ar_chat_win"] = "🏆 فاز {name}!"
T["en"]["ar_chat_win"] = "🏆 {name} wins!"
T["ar"]["ar_chat_draw"] = "🤝 تعادل!"
T["en"]["ar_chat_draw"] = "🤝 Draw!"
T["ar"]["ar_rps_wait_chat"] = "🤔 بانتظار اختيار اللاعبين (سري حتى تكتمل الجولة)"
T["en"]["ar_rps_wait_chat"] = "🤔 Waiting for both picks (secret until the round ends)"

T["ar"]["ar_inline_text"] = "🎲 {name} يتحداك في <b>{game}</b>!\nاضغط الزر وادخل المباراة معه."
T["en"]["ar_inline_text"] = "🎲 {name} challenges you to <b>{game}</b>!\nTap the button to join the match."
T["ar"]["ar_inline_go"] = "🎮 اقبل التحدي"
T["en"]["ar_inline_go"] = "🎮 Accept the challenge"

T["ar"]["anon_name"] = "مجهول 🎭"
T["en"]["anon_name"] = "Anonymous 🎭"
T["en"]["pf_visit"] = T["en"]["pf_visit"].replace("Think you can beat it\n", "Think you can beat it?\n")

T["ar"]["gs_title"] = "🎮 <b>ألعابك</b>"
T["en"]["gs_title"] = "🎮 <b>Your games</b>"
T["ar"]["gs_row"] = "• {game}: {w} فوز · {l} خسارة · {d} تعادل"
T["en"]["gs_row"] = "• {game}: {w} won · {l} lost · {d} drawn"
T["ar"]["gs_mafia"] = "• {game}: {n} لعبة · {w} فوز"
T["en"]["gs_mafia"] = "• {game}: {n} games · {w} won"
T["ar"]["gs_mafia_group"] = "🎩 المافيا (مجموعات)"
T["en"]["gs_mafia_group"] = "🎩 Mafia (groups)"

T["ar"]["kt_title"] = "🎌 <b>كت</b> · سؤال عن الأنمي"
T["en"]["kt_title"] = "🎌 <b>Kt</b> · An anime question"
T["ar"]["kt_empty"] = "ما في أسئلة حاليًا."
T["en"]["kt_empty"] = "No questions available right now."

T["ar"]["gp_top_title"] = "🏆 <b>متصدرو المجموعة</b>"
T["en"]["gp_top_title"] = "🏆 <b>Group leaderboard</b>"
T["ar"]["gp_top_title_plain"] = "🏆 متصدرو المجموعة"
T["en"]["gp_top_title_plain"] = "🏆 Group leaderboard"


T["ar"]["btn_discover"] = "🧬 اكتشف نمطك"
T["en"]["btn_discover"] = "🧬 Discover your type"

T["ar"]["mo_inline_go"] = "🎩 <b>مافيا أونلاين</b>\nاضغط الزر وادخل الطابور، وتبدأ اللعبة عند اكتمال اللاعبين."
T["en"]["mo_inline_go"] = "🎩 <b>Mafia online</b>\nTap the button to join the queue; the game starts once enough players arrive."
T["ar"]["inl_on_go"] = "🎮 <b>{game}</b>\nاضغط الزر وادخل الطابور."
T["en"]["inl_on_go"] = "🎮 <b>{game}</b>\nTap the button to join the queue."
T["ar"]["inl_game_text"] = "🎮 <b>{game}</b>\nاضغط الزر وابدأ الآن!"
T["en"]["inl_game_text"] = "🎮 <b>{game}</b>\nTap the button and start now!"
T["ar"]["inl_game_go"] = "🎮 ابدأ الآن"
T["en"]["inl_game_go"] = "🎮 Start now"
T["ar"]["inl_group_text"] = "👥 <b>{game}</b>\nأضف البوت لمجموعتك وابدأ اللعب مع أصدقائك."
T["en"]["inl_group_text"] = "👥 <b>{game}</b>\nAdd the bot to your group and play with your friends."
T["ar"]["inl_group_go"] = "➕ أضفني لمجموعتك"
T["en"]["inl_group_go"] = "➕ Add me to your group"
T["ar"]["kt_title_plain"] = "🎌 كت · سؤال عن الأنمي"
T["en"]["kt_title_plain"] = "🎌 Kt · An anime question"

T["ar"]["kt_title"] = "🎌 كت انمي"
T["en"]["kt_title"] = "🎌 Kt anime"

T["ar"]["ar_inline_start"] = "🎮 <b>{game}</b>\nاضغط «انضم للتحدي» وابدأ اللعب في هذه الرسالة."
T["en"]["ar_inline_start"] = "🎮 <b>{game}</b>\nTap «Join the challenge» and play right in this message."

T["ar"]["ar_pick_mode"] = "🎲 <b>{game}</b>\nكيف تبي تلعب؟"
T["en"]["ar_pick_mode"] = "🎲 <b>{game}</b>\nHow do you want to play?"
T["ar"]["ar_online_btn"] = "🌐 لعب أونلاين"
T["en"]["ar_online_btn"] = "🌐 Play online"

T["ar"]["ps_saved"] = "💾 تم حفظ نمطك في ملفك الشخصي."
T["en"]["ps_saved"] = "💾 Your type was saved to your profile."
T["ar"]["pf_persona"] = "🧬 <b>نمطك:</b> {code}"
T["en"]["pf_persona"] = "🧬 <b>Your type:</b> {code}"
T["ar"]["pf_persona_same"] = "👥 شخصيات من نفس نمطك:"
T["en"]["pf_persona_same"] = "👥 Characters with your type:"

T["ar"]["pf_games_none"] = "🎮 <b>ألعابك:</b> لم تلعب بعد"
T["en"]["pf_games_none"] = "🎮 <b>Your games:</b> not played yet"
T["ar"]["pf_persona_none"] = "🧬 <b>نمطك:</b> لم تكتشفه بعد، جرّب «اكتشف نمطك»"
T["en"]["pf_persona_none"] = "🧬 <b>Your type:</b> not discovered yet, try «Discover your type»"

T["en"]["gpm_xo"] = "❌⭕ Tic-tac-toe"
T["en"]["gpm_rps"] = "✊ Rock Paper Scissors"
T["en"]["gpm_c4"] = "🔴🟡 Connect Four"
T["en"]["gpm_top"] = "🏆 Ranking"

T["ar"]["sp_end_btn"] = "❌ إلغاء اللعبة"
T["en"]["sp_end_btn"] = "❌ Cancel game"

T["ar"]["sp_countdown"] = "⏳ تبدأ بعد {s} ثانية، ويلزم {min}–{max} لاعبين"
T["en"]["sp_countdown"] = "⏳ Starts in {s}s, needs {min}–{max} players"

T["ar"]["mf_crashed"] = "⚠️ توقفت اللعبة بسبب خطأ فني. ابدأ لعبة جديدة بـ /mafia"
T["en"]["mf_crashed"] = "⚠️ The game stopped because of a technical error. Start a new one with /mafia"

T["ar"]["mf_vote_killer"] = "🗳 <b>صوّتت الجماعة على {name}، وكان من المافيا! 🎩</b>"
T["en"]["mf_vote_killer"] = "🗳 <b>The town voted out {name}, who was Mafia! 🎩</b>"
T["ar"]["mf_vote_other"] = "🗳 <b>صوّتت الجماعة على {name}، وكان {role}.</b>"
T["en"]["mf_vote_other"] = "🗳 <b>The town voted out {name}, who was {role}.</b>"

T["ar"]["mf_you_died"] = "🩸 <b>تم قتلك…</b>\nضربة القاتل وصلت إليك في الظلام، والقرية ستستيقظ بدونك. تابع اللعبة بصمت، ولا تكشف دورك."
T["en"]["mf_you_died"] = "🩸 <b>You were killed…</b>\nThe killer's blow reached you in the dark, and the village will wake without you. Watch the game in silence, and don't reveal your role."

T["ar"]["mf_you_joker"] = "🃏 <b>تم سحبك من قبل المجنون…</b>\nهو اختارك ليرافقه في الظلام. انتهت لعبتك مع المجنون، لكن القصة لم تنته بعد."
T["en"]["mf_you_joker"] = "🃏 <b>You were taken by the Joker…</b>\nThey chose you to go with them into the darkness. Your game is over, but the story is not finished."

T["ar"]["mf_you_voted"] = "🗳 <b>تم إقصاؤك بالتصويت…</b>\nصوّت عليك أهل القرية، ودورك يبقى سرًّا. تابع اللعبة بصمت."
T["en"]["mf_you_voted"] = "🗳 <b>You were voted out…</b>\nThe village voted you out, and your role stays secret. Watch the game in silence."

T["ar"]["mf_morning_dead_many"] = "💀 <b>「 سقط {names} في الظلام… 」</b>\nضربات القتلة لم تُرحم، والقرية تستيقظ على الفاجعة."
T["en"]["mf_morning_dead_many"] = "💀 <b>{names} fell in the dark…</b>\nThe killers struck, and the village wakes to tragedy."

T["ar"]["mf_killers_left"] = "🎩 <b>المافيا المتبقون: {n}</b>"
T["en"]["mf_killers_left"] = "🎩 <b>Mafia left: {n}</b>"

T["ar"]["mf_night_comment"] = "🌙 <b>بدأت الليلة {r}…</b>\n👥 الأحياء: <b>{n}</b>\n🎩 المافيا المتبقون: <b>{k}</b>"
T["en"]["mf_night_comment"] = "🌙 <b>Night {r} has begun…</b>\n👥 Alive: <b>{n}</b>\n🎩 Mafia left: <b>{k}</b>"
T["ar"]["mf_no_exec"] = '⚖️ <b>「 لم يُحسم الحكم 」</b>\nالتعادل على الأعلى أصواتًا = لا طرد، فلم يُطرد أحد اليوم.'
T["en"]["mf_no_exec"] = '⚖️ <b>No verdict</b>\nA tie for the most votes means no elimination, so nobody was voted out today.'

T["ar"]["sp_idle"] = "⏹ أُغلقت اللعبة لأنه ما فيه نشاط من فترة."
T["en"]["sp_idle"] = "⏹ The game was closed due to inactivity."

T["ar"]["mf_no_discuss_warn"] = "⚠️ البوت ليس أدمنًا في مجموعة تعليقات «{ch}»، ولذلك قد لا تظهر تحديثات اللعبة في التعليقات. اجعله أدمنًا هناك ثم أعد بدء اللعبة."
T["en"]["mf_no_discuss_warn"] = "⚠️ The bot isn't a member of the comments group of «{ch}», so game updates won't appear in the comments. Add it to the comments group, then start again."

T["ar"]["mf_owner_roles_msg"] = "👑 بدأت اللعبة. تقدر تشوف أدوار اللاعبين بالزر (لك فقط)."
T["en"]["mf_owner_roles_msg"] = "👑 The game started. You can see everyone's roles with the button (owner only)."
T["ar"]["mf_owner_roles_btn"] = "🕵️ أدوار اللاعبين"
T["en"]["mf_owner_roles_btn"] = "🕵️ Players' roles"
T["ar"]["mf_owner_roles_list"] = "🕵️ <b>أدوار اللاعبين</b>\n━━━━━━━━━━━━━━━━\n{lines}"
T["en"]["mf_owner_roles_list"] = "🕵️ <b>Players' roles</b>\n━━━━━━━━━━━━━━━━\n{lines}"

T["ar"]["gp_rematch_btn"] = "🔄 إعادة اللعبة"
T["en"]["gp_rematch_btn"] = "🔄 Play again"
T["ar"]["gp_rematch_notice"] = "🎮 <b>بدأت لعبة جديدة</b> في نفس الرسالة في القناة! اضغط «شارك» للانضمام."
T["en"]["gp_rematch_notice"] = "🎮 <b>A new game started</b> in the same channel post! Tap «Join» to play."
T["ar"]["gp_rematch_go"] = "🎮 افتح اللعبة"
T["en"]["gp_rematch_go"] = "🎮 Open the game"

T["ar"]["wk_title"] = "📅 <b>أبطال الأسبوع الماضي</b>"
T["en"]["wk_title"] = "📅 <b>Last week's champions</b>"
T["ar"]["wk_crown"] = "👑 تاج الأسبوع: {name}"
T["en"]["wk_crown"] = "👑 Crown of the week: {name}"
T["ar"]["wk_foot"] = "<i>أسبوع جديد، ترتيب جديد! ابدأوا لعبة: /play</i>"
T["en"]["wk_foot"] = "<i>New week, fresh ranking! Start a game: /play</i>"

T["ar"]["mf_invite_btn"] = "📨 ادعُ أصدقاءك"
T["en"]["mf_invite_btn"] = "📨 Invite your friends"
T["ar"]["mf_invite_text"] = "🎩 تعال العب معنا مافيا! اللوبي مفتوح، اضغط الرابط وانضم."
T["en"]["mf_invite_text"] = "🎩 Come play Mafia with us! The lobby is open, tap the link to join."

T["ar"]["mf_not_mafia"] = "💔 <b>لم يكن من المافيا.</b>"
T["en"]["mf_not_mafia"] = "💔 <b>He was not Mafia.</b>"

T["ar"]["sp_o_escape"] = "🕵️ نجا برا السالفة ولم ينكشف!"
T["en"]["sp_o_escape"] = "🕵️ The outsider escaped without being caught!"
T["ar"]["sp_o_caught_right"] = "🕵️ انكشف برا السالفة وخمّن السالفة صح 🎯"
T["en"]["sp_o_caught_right"] = "🕵️ The outsider was caught but guessed the topic right 🎯"
T["ar"]["sp_o_caught_wrong"] = "🕵️ انكشف برا السالفة ولم يعرف السالفة ❌"
T["en"]["sp_o_caught_wrong"] = "🕵️ The outsider was caught and missed the topic ❌"
T["ar"]["sp_pts_round"] = "⭐ <b>نقاط الجولة {n}</b>\n{rows}"
T["en"]["sp_pts_round"] = "⭐ <b>Round {n} points</b>\n{rows}"
T["ar"]["sp_pts_none"] = "ما أحد أخذ نقاط هذه الجولة"
T["en"]["sp_pts_none"] = "No points this round"
T["ar"]["sp_pts_total"] = "🏆 <b>المجموع</b>\n{rows}"
T["en"]["sp_pts_total"] = "🏆 <b>Total</b>\n{rows}"
T["ar"]["sp_again_btn"] = "🎲 لعب جولة أخرى"
T["en"]["sp_again_btn"] = "🎲 Play another round"

T["ar"]["sp_cat_anime"] = "🎌 أنمي"
T["en"]["sp_cat_anime"] = "🎌 Anime"
T["ar"]["sp_cat_animals"] = "🐾 حيوانات"
T["en"]["sp_cat_animals"] = "🐾 Animals"
T["ar"]["sp_cat_countries"] = "🌍 دول"
T["en"]["sp_cat_countries"] = "🌍 Countries"
T["ar"]["sp_cat_players"] = "⚽ لاعبين"
T["en"]["sp_cat_players"] = "⚽ Players"
T["ar"]["sp_cat_line"] = "📂 الفئة: <b>{cat}</b> (صوّتوا بالأزرار)"
T["en"]["sp_cat_line"] = "📂 Category: <b>{cat}</b> (vote with the buttons)"
T["ar"]["sp_cat_voted"] = "تم تسجيل صوتك على الفئة ✅"
T["en"]["sp_cat_voted"] = "Your category vote is saved ✅"
T["ar"]["sp_cat_dm"] = "📂 الفئة: {cat}"
T["en"]["sp_cat_dm"] = "📂 Category: {cat}"

T["ar"]["mf_repeat_btn"] = "🔁 تكرار تلقائي: {n}"
T["en"]["mf_repeat_btn"] = "🔁 Auto-repeat: {n}"
T["ar"]["mf_repeat_off"] = "بدون"
T["en"]["mf_repeat_off"] = "off"
T["ar"]["mf_repeat_set"] = "🔁 التكرار التلقائي: {n} (بعد كل لعبة بـ 15 ثانية تبدأ لعبة جديدة في نفس الرسالة)"
T["en"]["mf_repeat_set"] = "🔁 Auto-repeat: {n} (a new game starts in the same message 15s after each game)"
T["ar"]["mf_repeat_note"] = "🔁 لعبة جديدة بعد 15 ثانية (باقي {n})"
T["en"]["mf_repeat_note"] = "🔁 New game in 15s ({n} left)"

T["ar"]["mf_joker_victim_mafia"] = "🎩 <b>وكان من المافيا!</b>"
T["en"]["mf_joker_victim_mafia"] = "🎩 <b>They were Mafia!</b>"
T["ar"]["mf_joker_victim_secret"] = "💔 <b>لم يكن من المافيا.</b>\n<i>دوره يبقى سرًّا حتى النهاية.</i>"
T["en"]["mf_joker_victim_secret"] = "💔 <b>They were not Mafia.</b>\n<i>Their role stays secret until the end.</i>"

T["ar"]["mf_vote_self_tag"] = " (صوّت لنفسه)"
T["en"]["mf_vote_self_tag"] = " (voted for self)"

T["ar"]["mf_card_btn"] = "🎮 العبها مع رفاقك"
T["en"]["mf_card_btn"] = "🎮 Play it with your friends"



T["ar"]["mf_vote_self_line"] = "↩️ <i>لم يصوّتوا (لا يُحسب لهم ولا لغيرهم): {names}</i>"
T["en"]["mf_vote_self_line"] = "↩️ <i>Did not vote (counts for no one): {names}</i>"

T["ar"]["mf_unreachable"] = "🚫 <b>لم يفتح البوت بالخاص أو حظره، فاستُبعد كأنه مات:</b>\n{names}"
T["en"]["mf_unreachable"] = "🚫 <b>Did not open the bot in private or blocked it, so they are out as if dead:</b>\n{names}"

T["ar"]["ch_time_less"] = "➖ 30 ثانية"
T["en"]["ch_time_less"] = "➖ 30s"
T["ar"]["ch_time_more"] = "➕ 30 ثانية"
T["en"]["ch_time_more"] = "➕ 30s"
T["ar"]["ch_time_now"] = "⏱ المتبقي للمشاركة: {m}:{s}"
T["en"]["ch_time_now"] = "⏱ Time left to join: {m}:{s}"
T["ar"]["mf_rematch_started"] = "🔄 بدأت لعبة جديدة في نفس الرسالة! سيصل المشاركين إشعار للانضمام."
T["en"]["mf_rematch_started"] = "🔄 A new game started in the same message! Previous players get a join notice."

T["ar"]["mf_resumed"] = "🔄 <b>أُعيد تشغيل البوت وتُكمل اللعبة</b>\nنبدأ الليلة {r} من جديد."
T["en"]["mf_resumed"] = "🔄 <b>The bot restarted; the game continues</b>\nNight {r} starts over."
T["ar"]["sp_resumed"] = "🔄 <b>أُعيد تشغيل البوت وتُكمل اللعبة</b>\nنبدأ الجولة من جديد."
T["en"]["sp_resumed"] = "🔄 <b>The bot restarted; the game continues</b>\nThe round starts over."
T["ar"]["ag_restart"] = "⚠️ <b>توقفت هذه اللعبة</b> لأن البوت أُعيد تشغيله. ابدأ لعبة جديدة."
T["en"]["ag_restart"] = "⚠️ <b>This game stopped</b> because the bot restarted. Start a new one."

T["ar"]["mo_again_btn"] = "🔄 العب مرة أخرى"
T["en"]["mo_again_btn"] = "🔄 Play again"

# ── تنبيه الغياب (الرسالة الافتراضية؛ المالك يعدّلها من الإعدادات): {name} و{days} يُستبدلان ──
T["ar"]["absent_nudge"] = ("👋 اشتقنا لك يا {name}!\nلك {days} يومًا بعيد عن البوت.\n"
                           "ارجع العب سؤال اليوم أو تحدَّ صديقك، وشوف ترتيبك الآن 🏆\n\n"
                           "أرسل /start عشان نبدأ من جديد 👇")
T["en"]["absent_nudge"] = ("👋 We miss you, {name}!\nIt's been {days} days.\n"
                           "Come back for today's question or challenge a friend, and check your rank 🏆\n\n"
                           "Send /start to begin again 👇")
T["ar"]["absent_open_btn"] = "🎮 ارجع العب"
T["en"]["absent_open_btn"] = "🎮 Play now"

T["ar"]["sp_host_gone"] = "⏹ انتهت اللعبة لعدم تواجد المضيف (دقيقتان بلا ضغط «التالي»)."
T["en"]["sp_host_gone"] = "⏹ The game ended because the host was away (2 minutes without pressing Next)."
T["ar"]["mf_skip_win"] = '🤝 <b>「 قرار الجماعة: تخطّي 」</b>\nاختارت الأغلبية ألا تُطرد أحدًا اليوم، فتنتهي الجلسة بلا إعدام. عيونكم مفتوحة... فالليل قادم.'
T["en"]["mf_skip_win"] = '🤝 <b>The council chose to skip</b>\nThe majority would rather expel nobody today. Stay alert, night is coming.'
T["ar"]["mf_r_sniper"] = "القناص"
T["en"]["mf_r_sniper"] = "Sniper"
T["ar"]["mf_desc_sniper"] = "🎯 أنت القناص، من المواطنين. عندك رصاصتان في اللعبة كلها. كل ليلة تقدر تطلق على لاعب أو تختار «لا أطلق». إن أصبت مافيا يموت وتكمل، وإن أصبت مواطنًا يموت ومعه أنت. الطبيب يقدر يحمي الهدف من رصاصتك."
T["en"]["mf_desc_sniper"] = "🎯 You're the Sniper, on the citizens' side. You have two bullets for the whole game. Each night you may shoot a player or choose to hold fire. Hit a mafia and they die while you carry on; hit a citizen and both of you die. The doctor can protect the target from your shot."
T["ar"]["mf_n_sniper"] = "🎯 اختر هدف رصاصتك الليلة، أو لا تطلق:"
T["en"]["mf_n_sniper"] = "🎯 Pick your target tonight, or hold fire:"
T["ar"]["mf_n_sniper_ammo"] = "الرصاصات المتبقية: <b>{n}</b>"
T["en"]["mf_n_sniper_ammo"] = "Bullets left: <b>{n}</b>"
T["ar"]["mf_sn_skip"] = "🚫 لا أطلق"
T["en"]["mf_sn_skip"] = "🚫 Hold fire"
T["ar"]["mf_sn_hold"] = "تم: لن تطلق هذه الليلة."
T["en"]["mf_sn_hold"] = "Done: you won't shoot tonight."
T["ar"]["mf_morning_sn_mafia"] = "🎯 <b>「 طلقة القناص أصابت الهدف! 」</b>\nأطلق القناص النار على <b>{name}</b> فسقط من المافيا."
T["en"]["mf_morning_sn_mafia"] = "🎯 <b>The sniper hit the mark!</b>\nThe sniper shot <b>{name}</b>, a mafia member, who falls."
T["ar"]["mf_morning_sn_citizen"] = "🎯 <b>「 رصاصة طائشة… 」</b>\nأطلق القناص النار على <b>{name}</b> وكان مواطنًا بريئًا. سقط الاثنان."
T["en"]["mf_morning_sn_citizen"] = "🎯 <b>A fatal mistake…</b>\nThe sniper shot <b>{name}</b>, an innocent citizen. Both of them fall."
T["ar"]["mf_morning_sn_saved"] = "🛡 <b>「 الطبيب حماه من رصاصة القناص 」</b>\nأطلق القناص النار على <b>{name}</b> لكن الطبيب كان حاميه، فنجا. (الحماية هنا من القناص وليست من المافيا.)"
T["en"]["mf_morning_sn_saved"] = "🛡 <b>The doctor shielded them from the sniper</b>\nThe sniper shot <b>{name}</b>, but the doctor was protecting them. (Protected from the sniper, not from the mafia.)"
T["ar"]["mf_you_shot"] = "🎯 <b>تم قتلك…</b>\nرصاصة القناص أصابتك. تابع اللعبة بصمت، ولا تكشف دورك."
T["en"]["mf_you_shot"] = "🎯 <b>You were shot…</b>\nThe sniper's bullet found you. Watch the game in silence, and don't reveal your role."
T["ar"]["mf_sniper_self_died"] = "💔 <b>أصبت مواطنًا بريئًا…</b>\nقتلتَ مواطنًا فخسرت حياتك معه. تابع اللعبة بصمت."
T["en"]["mf_sniper_self_died"] = "💔 <b>You hit an innocent citizen…</b>\nYou killed a citizen and lost your life too. Watch the game in silence."
T["ar"]["mo_pick_sniper"] = "🎯 اختر هدف رصاصتك الليلة، أو لا تطلق (رصاصتان في اللعبة كلها):"
T["en"]["mo_pick_sniper"] = "🎯 Pick your target tonight, or hold fire (two bullets for the whole game):"
T["ar"]["mf_sniper_exec"] = "⚖️ <b>「 حكم الجماعة: إعدام القناص 」</b>\nأُعدم القناص الطائش <b>{sniper}</b> لأنه قتل مواطنًا بريئًا."
T["en"]["mf_sniper_exec"] = "⚖️ <b>The council's verdict: the sniper is executed</b>\nThe reckless sniper <b>{sniper}</b> was executed for killing an innocent citizen."
T["ar"]["mf_doc_success"] = "🩺 <b>نجحت مهمتك!</b>\nحميتَ <b>{name}</b> من الموت هذه الليلة، ونجا بفضلك. سرّك محفوظ."
T["en"]["mf_doc_success"] = "🩺 <b>Mission accomplished!</b>\nYou protected <b>{name}</b> from death tonight, and they survived thanks to you. Your secret is safe."
T["ar"]["mf_morning_sn_mafia"] = "🎯 <b>「 طلقة القناص أصابت الهدف! 」</b>\nالقناص أطلق النار على 「<b>{name}</b>」 فسقط، وكان من المافيا."
T["en"]["mf_morning_sn_mafia"] = "🎯 <b>The sniper hit the mark!</b>\nThe sniper shot 「<b>{name}</b>」, who was mafia, and they fall."
T["ar"]["mf_morning_sn_citizen"] = "🎯 <b>「 رصاصة طائشة… 」</b>\nالقناص أطلق النار على 「<b>{name}</b>」 وكان بريئًا ومات بسبب القناص الطائش."
T["en"]["mf_morning_sn_citizen"] = "🎯 <b>A fatal mistake…</b>\nThe sniper shot 「<b>{name}</b>」, who was innocent and died because of the reckless sniper."
T["ar"]["mf_morning_sn_saved"] = "🛡 <b>「 الطبيب حماه من رصاصة القناص 」</b>\nالقناص أطلق النار على 「<b>{name}</b>」 لكن الطبيب كان حاميه فنجا. (الحماية هنا من القناص وليست من المافيا.)"
T["en"]["mf_morning_sn_saved"] = "🛡 <b>The doctor shielded them from the sniper</b>\nThe sniper shot 「<b>{name}</b>」, but the doctor was protecting them, so they survive. (Protected from the sniper, not from the mafia.)"
T["ar"]["mf_day_live_head"] = '☀️ <b>「 النهار {r} · حكم الجماعة 」</b>\n━━━━━━━━━━━━━━━━\n⏳ {s} ثانية\n🎩 المافيا المتبقون: <b>{k}</b>\n━━━━━━━━━━━━━━━━\n⚖️ <i>من تشك فيه؟ اضغط اسمه… أو «تخطّي» إن كنت ما تزال تتردد. يُطرد الأكثر أصواتًا، والتعادل على الأعلى = لا طرد.</i>'
T["en"]["mf_day_live_head"] = '☀️ <b>Day {r}</b>\n⏳ {s}s\n🎩 Mafia left: <b>{k}</b>\n\n🗳 Tap the name of your suspect, or «Skip» if you have none. The player with the most votes is eliminated; a tie for first means nobody is.'

T["ar"]["mf_sniper_beaten"] = "🎯 <b>المافيا سبقتك!</b>\nقتلت المافيا <b>{name}</b> قبل أن تطلق رصاصتك عليه، وهذا في صالحك: كنت ستقتل مواطنًا بريئًا بالخطأ. رصاصتك لم تُستهلك."
T["en"]["mf_sniper_beaten"] = "🎯 <b>The mafia beat you to it!</b>\nThe mafia killed <b>{name}</b> before your bullet landed. That's lucky: you'd have killed an innocent citizen. Your bullet was not spent."

T["ar"]["mf_cfg_auto"] = "🎲 المافيا والأدوار الخاصة: <b>تلقائي حسب عدد اللاعبين</b>\n(اضغط «تلقائي» لإيقافه وتحديدها يدويًا)"
T["en"]["mf_cfg_auto"] = "🎲 Mafia and special roles: <b>automatic by player count</b>\n(tap Auto to turn it off and pick them manually)"

T["ar"]["name_taken"] = "⚠️ لم أستطع إدخالك اللعبة: يوجد مشترك باسم <b>{name}</b> مسبقًا.\nغيّر اسمك في تيليجرام ثم اضغط «شارك» مرة ثانية."
T["en"]["name_taken"] = "⚠️ I couldn't add you: a player named <b>{name}</b> has already joined.\nChange your Telegram name, then press Join again."
T["ar"]["name_taken_toast"] = "⚠️ اسمك مكرر. راجع رسالة البوت في الخاص."
T["en"]["name_taken_toast"] = "⚠️ Duplicate name. Check the bot's private message."


# ── من سارق الجوهرة؟ ────────────────────────────────────────
T["ar"]["gpk_heist"] = "💎 سارق الجوهرة"
T["en"]["gpk_heist"] = "💎 Jewel Thief"
T["ar"]["ar_title_heist"] = "سارق الجوهرة"
T["en"]["ar_title_heist"] = "Jewel Thief"
_HS = {
    "hs_title": ("💎 <b>من سارق الجوهرة؟</b>", "💎 <b>Who stole the jewel?</b>"),
    "hs_players": ("👥 المشاركون ({n}): {names}", "👥 Players ({n}): {names}"),
    "hs_countdown": ("⏳ تبدأ بعد {s} ثانية · من {min} إلى {max} لاعبين", "⏳ Starts in {s}s · {min} to {max} players"),
    "hs_join": ("✅ شارك", "✅ Join"), "hs_leave": ("🚪 انسحب", "🚪 Leave"),
    "hs_start": ("▶️ ابدأ الآن", "▶️ Start now"), "hs_cancel": ("❌ إلغاء", "❌ Cancel"),
    "hs_too_few": ("⚠️ لازم {min} لاعبين على الأقل. أُلغيت اللعبة.", "⚠️ Need at least {min} players. Game cancelled."),
    "hs_news_dm": ("💎 انتهى وقت الاختيار وتمت السرقة! السارق رقمه: <b>{num}</b>", "💎 Time is up and the jewel was stolen! The thief is number <b>{num}</b>"),
    "hs_stopped": ("🛑 أُوقفت اللعبة.", "🛑 Game stopped."),
    "hs_crashed": ("⚠️ توقفت اللعبة بسبب خطأ فني.", "⚠️ The game stopped due to a technical error."),
    "hs_btn_steal": ("🦹 أسرق", "🦹 Steal"), "hs_btn_pass": ("🙅 لا", "🙅 Pass"),
    "hs_choose_dm": ("🚪 هذا رقم دخولك للغرفة: <b>{order}</b> من {n}\nهل تود أن تحاول سرقة الجوهرة أم لا؟ عندك {s} ثانية.\nالسارق هو أول من يدخل الغرفة ويسرق.",
                     "🚪 This is your room-entry number: <b>{order}</b> of {n}\nDo you want to try stealing the jewel or not? You have {s}s.\nThe thief is the first one into the room who steals."),
    "hs_choose_live": ("🌙 وصلتكم الأرقام في الخاص! اختاروا خلال {s} ثانية…", "🌙 Numbers sent in DM! Choose within {s}s…"),
    "hs_you_thief": ("🦹 <b>أنت الذي سرق الجوهرة ونجحت سرقتك!</b>\nالآن حاول الاندماج مع البقية دون أن يكشفوك.",
                     "🦹 <b>You stole the jewel and got away with it!</b>\nNow blend in with the others without being exposed."),
    "hs_stolen_before": ("😬 سُرقت من شخص دخل الغرفة قبلك! فشلت محاولتك.",
                         "😬 It was stolen by someone who entered the room before you! Your attempt failed."),
    "hs_stolen": ("💎 <b>تمت السرقة!</b>\nالجوهرة اختفت، والسارق هو الداخل رقم <b>{num}</b> 🕵️\n\n⚖️ <b>بدأت المحاكمة!</b> عندكم {s} دقائق لاكتشاف السارق: قارنوا الأرقام، واكشفوا من يكذب في رقمه.",
                  "💎 <b>The jewel is gone!</b>\nThe thief is entrant number <b>{num}</b> 🕵️\n\n⚖️ <b>The trial begins!</b> You have {s} minutes to find the thief: compare numbers and expose whoever lies about theirs."),
    "hs_vote_live": ("🗳 <b>من السارق؟</b> صوّتوا بالأزرار، باقي {s} ثانية.", "🗳 <b>Who is the thief?</b> Vote with the buttons, {s}s left."),
    "hs_vote_note": ("🤫 تصويتك سري، وتقدر تغيّره. من لم يصوّت يُحسب كأنه صوّت على نفسه.", "🤫 Your vote is secret and can be changed. No vote counts as a vote for yourself."),
    "hs_not_player": ("ما شاركت في هذه اللعبة", "You are not in this game"),
    "hs_vote_bot": ("🤖 البوت", "🤖 The bot"), "hs_bot_name": ("البوت", "The bot"),
    "hs_voted": ("✅ صوّتت على {name}", "✅ You voted for {name}"),
    "hs_bad_vote": ("خيار غير صالح", "Invalid choice"),
    "hs_choice_locked": ("اخترت مسبقًا", "Already chosen"),
    "hs_chose_steal": ("🦹 اخترت السرقة", "🦹 You chose to steal"), "hs_chose_pass": ("🙅 اخترت لا", "🙅 You passed"),
    "hs_end_title": ("🏁 <b>انتهت اللعبة</b>", "🏁 <b>Game over</b>"),
    "hs_thief_is": ("🦹 السارق: <b>{name}</b>", "🦹 The thief: <b>{name}</b>"),
    "hs_thief_bot": ("🤖 السارق كان <b>البوت</b>!", "🤖 The thief was <b>the bot</b>!"),
    "hs_caught": ("🎯 انكشف السارق!", "🎯 The thief was caught!"),
    "hs_escaped": ("😎 نجا السارق!", "😎 The thief escaped!"),
    "hs_votes_line": ("🗳 الأصوات: {v}", "🗳 Votes: {v}"), "hs_no_votes": ("لا أصوات", "no votes"),
    "hs_table_head": ("📋 الترتيب (🦹 سارق · 🏃 محاولة فاشلة · 🙅 لم يسرق):", "📋 Order (🦹 thief · 🏃 failed try · 🙅 passed):"),
    "hs_again_btn": ("🔄 جولة جديدة", "🔄 New game"),
    "hs_busy": ("فيه لعبة شغالة الآن", "A game is already running"), "hs_cool": ("انتظر قليلًا قبل لعبة جديدة", "Wait a bit before a new game"),
    "hs_gone": ("انتهت هذه اللعبة", "This game is over"), "hs_already": ("أنت مشارك بالفعل", "You already joined"),
    "hs_full": ("اكتمل العدد", "The game is full"), "hs_joined": ("✅ انضممت", "✅ Joined"), "hs_left": ("🚪 انسحبت", "🚪 Left"),
    "hs_host_only": ("هذا الزر للمشرفين فقط", "Admins only"),
}
_HS.update({
    "hs_join_btn": ("🎮 اللعبة", "🎮 The game"),
    "hs_started_post": ("💎 <b>بدأت لعبة سارق الجوهرة!</b>\nاضغط «اللعبة» وشارك قبل ما تنتهي المهلة.", "💎 <b>A Jewel Thief game has started!</b>\nTap «The game» to join before time runs out."),
    "hs_vote_cmt": ("🗳 بدأ التصويت! صوّتوا في المنشور.", "🗳 Voting has started! Vote on the post."),
    "hs_vote_dm": ("🗳 بدأ التصويت! عندك {s} ثانية لاختيار السارق. اضغط الزر وصوّت في الرسالة.", "🗳 Voting has started! You have {s}s to pick the thief. Tap the button and vote on the message."),
    "hs_vote_btn": ("🗳 صوّت الآن", "🗳 Vote now"),
    "hs_discuss_btn": ("💬 النقاش في التعليقات", "💬 Discussion in the comments"),
    "hs_lobby_hint": ("👆 اضغط «شارك» ليفتح لك البوت في الخاص وتنضم. اللاعب يستلم رقمه وخياراته في الخاص.", "👆 Tap «Join» to open the bot privately and join. Your number and choices arrive there."),
    "hs_help_btn": ("❓ كيف ألعب؟", "❓ How to play"),
    "hs_invite_btn": ("📨 ادعُ صديقًا", "📨 Invite a friend"),
    "hs_invite_text": ("💎 تعال العب سارق الجوهرة معنا! اللوبي مفتوح، اضغط الرابط وانضم.", "💎 Come play Jewel Thief with us! The lobby is open, tap the link to join."),
    "hs_joined_dm": ("✅ انضممت للعبة سارق الجوهرة! انتظر بدء اللعبة، وسيصلك رقمك هنا.", "✅ You joined Jewel Thief! Wait for the start; your number will arrive here."),
    "hs_ready_host": ("✅ اكتمل الحد الأدنى ({n} لاعبين). تقدر تبدأ الآن أو تنتظر المزيد.", "✅ Minimum reached ({n} players). You can start now or wait for more."),
    "hs_cfg_title": ("⚙️ <b>إعدادات سارق الجوهرة</b> (للمضيف فقط)", "⚙️ <b>Jewel Thief settings</b> (host only)"),
    "hs_cfg_line": ("🔁 التكرار التلقائي: {rep}\n⏳ اللوبي: {lobby} د · 🔢 الاختيار: {choose} ث\n⚖️ المحاكمة: {discuss} د · 🗳 التصويت: {vote} ث",
                    "🔁 Auto-repeat: {rep}\n⏳ Lobby: {lobby} min · 🔢 Choosing: {choose}s\n⚖️ Trial: {discuss} min · 🗳 Vote: {vote}s"),
    "hs_cfg_hint": ("عدّل ما تريد قبل بدء اللعبة. التكرار يبدأ لعبة جديدة بنفس الإعدادات بعد كل نتيجة.", "Adjust before the game starts. Repeat starts a new game with the same settings after each result."),
    "hs_repeat_off": ("إيقاف", "off"), "hs_repeat_btn": ("🔁 تكرار: {n}", "🔁 Repeat: {n}"),
    "hs_min": ("د", "min"), "hs_sec": ("ث", "s"),
    "hs_t_lobby": ("اللوبي", "Lobby"), "hs_t_choose": ("الاختيار", "Choose"), "hs_t_discuss": ("المحاكمة", "Trial"), "hs_t_vote": ("التصويت", "Vote"),
    "hs_help_long": (
        "📖 <b>شرح لعبة سارق الجوهرة</b>\n"
        "💎 سُرقت جوهرة! أحدكم هو السارق… أو البوت نفسه.\n\n"
        "1️⃣ <b>الأرقام:</b> يصلك في الخاص رقم دخولك للغرفة (سري)، وتختار 🦹 أسرق أو 🙅 لا.\n"
        "2️⃣ <b>السارق:</b> أول من يسرق حسب الرقم (الأصغر). من حاول بعده يصله «سُرقت من شخص دخل الغرفة قبلك»، ومن اختار «لا» لا يصله شيء. "
        "وإن لم يسرق أحد فالبوت هو السارق!\n"
        "3️⃣ <b>المحاكمة:</b> يُعلَن رقم السارق وتناقشون. السارق سيكذب في رقمه، فقارنوا الأرقام واكشفوا الكاذب.\n"
        "4️⃣ <b>التصويت:</b> اختر السارق أو 🤖 البوت. تصويتك سري، ومن لم يصوّت يُحسب كأنه صوّت على نفسه.\n\n"
        "🏆 السارق الناجي +300 · من كشفه +100 · من كشف أن السارق البوت +200. التعادل ينجّي السارق.",
        "📖 <b>How to play Jewel Thief</b>\n"
        "💎 A jewel was stolen! One of you is the thief… or the bot itself.\n\n"
        "1️⃣ <b>Numbers:</b> you get a secret room-entry number in DM and choose 🦹 Steal or 🙅 Pass.\n"
        "2️⃣ <b>The thief:</b> the first to steal by number (lowest). Anyone who tried after is told it was stolen by someone who entered before; "
        "those who passed learn nothing. If nobody steals, the bot is the thief!\n"
        "3️⃣ <b>The trial:</b> the thief's number is announced and you discuss. The thief will lie about their number, so compare numbers and expose the liar.\n"
        "4️⃣ <b>Vote:</b> pick the thief or 🤖 the bot. Your vote is secret; no vote counts as a vote for yourself.\n\n"
        "🏆 Surviving thief +300 · catching them +100 · catching the bot-thief +200. A tie lets the thief escape."),
})
for _k, (_ar, _en) in _HS.items():
    T["ar"][_k], T["en"][_k] = _ar, _en
del _HS


# ── الصحفي وزعيم المافيا ────────────────────────────────────
_MF = {
    "mf_r_journalist": ("الصحفي", "Journalist"), "mf_r_boss": ("زعيم المافيا", "Mafia Boss"),
    "mf_desc_journalist": ("📰 أنت الصحفي، من المواطنين. مرة واحدة في اللعبة تختار لاعبًا فيُعلن البوت دوره أمام الجميع. إن تخطيت أو لم تختر أحدًا تقدر تختار في ليلة قادمة، ما لم تُقتل.",
                           "📰 You're the Journalist, on the citizens' side. Once per game you pick a player and the bot announces their role publicly. If you skip or pick nobody, you can pick on a later night unless you die."),
    "mf_desc_boss": ("👔 أنت زعيم المافيا. تظهر للمحقق والصحفي كأنك مواطن. لا تقتل ما دام عندك قتلة أحياء، فإن ماتوا جميعًا صار لك أن تقتل أنت.",
                     "👔 You're the Mafia Boss. You appear as a citizen to the detective and the journalist. You don't kill while killers are alive; once they are all dead you take over the killing."),
    "mf_n_journalist": ("📰 اختر لاعبًا ليُعلن البوت دوره أمام الجميع (مرة واحدة)، أو تخطَّ واختر في ليلة قادمة:",
                        "📰 Pick a player whose role the bot will announce publicly (once), or skip and pick on a later night:"),
    "mf_jr_skip": ("⏭ تخطّي هذه الليلة", "⏭ Skip tonight"),
    "mf_jr_hold": ("تخطّيت. تقدر تختار في ليلة قادمة.", "Skipped. You can pick on a later night."),
    "mf_journal_res": ("📰 <b>「 الصحفي كشف! 」</b>\n<b>{name}</b> دوره: <b>{role}</b>", "📰 <b>The journalist reveals!</b>\n<b>{name}</b>'s role: <b>{role}</b>"),
    "mf_boss_note": ("(ممكن يكون زعيم مافيا متخفي)", "(could be a disguised Mafia Boss)"),
    "mf_executed_boss": ("👔 <b>「 انكشف زعيم المافيا! 」</b>\n<b>{name}</b>\nسقط بالتصويت… وكان من المافيا وكان زعيم المافيا!\n<i>المافيا المتبقون: {left}</i>",
                         "👔 <b>The Mafia Boss is exposed!</b>\n<b>{name}</b>\nVoted out… they were Mafia, and the Mafia Boss!\n<i>Mafia left: {left}</i>"),
    "mf_joker_victim_boss": ("🎩 <b>وكان من المافيا وكان زعيم المافيا!</b>", "🎩 <b>They were Mafia, and the Mafia Boss!</b>"),
}
for _k, (_ar, _en) in _MF.items():
    T["ar"][_k], T["en"][_k] = _ar, _en
del _MF

T["ar"]["mf_help_long"] = (
"🎌 <b>المافيا · دليل اللعبة الكامل</b>\n━━━━━━━━━━━━━━━━\n"
"🎯 <b>الهدف</b>\n"
"• المواطنون: يكشفون القتلة ويطردونهم بالتصويت.\n"
"• المافيا: يقتلون حتى يتساوى عددهم مع الباقين.\n\n"
"🎭 <b>الأدوار</b>\n"
"🔪 <b>القاتل:</b> كل ليلة يختار مع زملائه ضحية، والأكثر أصواتًا يُقتل.\n"
"🤐 <b>المُسكِت:</b> من المافيا (يظهر عند مافيا اثنين فأكثر). كل ليلة يسكّت لاعبًا (يجوز نفسه): لا كتابة ولا تصويت طوال النهار التالي، ولا نفس اللاعب مرتين متتاليتين. إن لم يختر يختار البوت عنه. لا يقتل إلا إذا مات كل رفاقه.\n"
"👔 <b>زعيم المافيا:</b> يظهر عند 3 مافيا، وهو واحد منهم. لا يقتل ما دام عنده قتلة أحياء، فإن ماتوا جميعًا صار القتل له. يظهر للمحقق والصحفي كمواطن عادي.\n"
"🩺 <b>الطبيب:</b> يحمي لاعبًا كل ليلة (حتى نفسه).\n"
"🔍 <b>المحقق:</b> يكشف فريق لاعب كل ليلة: مافيا أو مواطنون.\n"
"📰 <b>الصحفي:</b> مرة واحدة في اللعبة يختار لاعبًا فيُعلن البوت دوره للجميع، دون ذكر اسم الصحفي. إن تخطى أو لم يختر، يقدر في ليلة قادمة ما لم يُقتل.\n"
"🔮 <b>المسحور:</b> من المواطنين. إن قتلته المافيا ليلًا يسحب القاتل معه ويُكشف أنه من المافيا.\n"
"🎖 <b>العمدة:</b> يكشف نفسه مرة في النهار، فيُحسب صوته مرتين.\n"
"🎯 <b>القناص:</b> رصاصتان في اللعبة كلها. إن أصاب مافيا مات وكمل، وإن أصاب مواطنًا مات الاثنان.\n"
"🃏 <b>المجنون:</b> مع المواطنين. إن طُرد بالتصويت يسحب معه لاعبًا خلال 60 ثانية.\n"
"👥 <b>المواطن:</b> لا قدرة له، قوته في النقاش والتصويت.\n\n"
"👥 <b>الأدوار حسب عدد اللاعبين</b>\n"
"• <b>5:</b> قاتل + مواطنون\n"
"• <b>6:</b> + محقق\n"
"• <b>7:</b> + طبيب\n"
"• <b>8:</b> + عمدة\n"
"• <b>9:</b> قاتل + مُسكِت\n"
"• <b>10:</b> + مجنون + قناص\n"
"• <b>11-12:</b> + صحفي\n"
"• <b>13 فأكثر:</b> 3 مافيا (قاتل + مُسكِت + زعيم) + مسحور\n"
"<i>(والمضيف يقدر يغيّر الأدوار من إعداداته)</i>\n\n"
"🔁 <b>سير اللعبة</b>\n"
"🌙 <b>الليل:</b> كل صاحب دور يتصرف من الخاص بالأزرار. وإن لم يختر القتلة يختار البوت عنهم.\n"
"🌅 <b>الصباح:</b> يُعلن من قُتل، أو أن الضحية كانت محمية، أو ليلة هادئة.\n"
"☀️ <b>النهار:</b> نقاش في المجموعة أو التعليقات (يصلك زر في الخاص يودي له)، ثم تصويت بالأزرار لطرد من تشك فيه أو «تخطّي».\n"
"⚖️ يُطرد صاحب الأصوات الأكثر، والتعادل = لا طرد. من لا يصوّت يُحسب صوته على نفسه.\n\n"
"⏳ الانتظار 5 دقائق، النقاش دقيقتان، التصويت دقيقة، قتل المافيا دقيقة (والمضيف يعدّلها).\n"
"⚠️ بعد 3 جولات بلا قتل ولا طرد يخرج لاعب عشوائي.\n"
"━━━━━━━━━━━━━━━━\n"
"<i>الأدوار سرّية إلى النهاية. لا تكشف دورك بنفسك!</i>")

T["en"]["mf_help_long"] = (
"🎌 <b>Mafia · Guide</b>\n━━━━━━━━━━━━━━━━\n"
"🎯 <b>Goal</b>\n"
"• Citizens: find and vote out the killers.\n"
"• Mafia: kill until they equal everyone else.\n\n"
"🎭 <b>Roles</b>\n"
"🔪 <b>Killer:</b> each night picks a victim with teammates; most votes dies.\n"
"🤐 <b>Silencer:</b> mafia (appears with 2 or more mafia). Each night silences a player (self allowed): no writing, no voting for the whole next day; not the same player twice in a row. If he doesn't pick, the bot picks for him. Kills only once all his mafia mates are dead.\n"
"👔 <b>Mafia Boss:</b> appears with 3 mafia, one of them. Doesn't kill while other killers live; once they're all dead, the kill is theirs. Looks like a plain citizen to the Detective and Journalist.\n"
"🩺 <b>Doctor:</b> protects a player each night (self allowed).\n"
"🔍 <b>Detective:</b> checks a player's team each night.\n"
"📰 <b>Journalist:</b> once per game picks a player and the bot announces their role to all, without naming the journalist. If they skip or don't choose, they may try again a later night unless killed.\n"
"🔮 <b>Cursed:</b> a citizen. If the mafia kills them at night, the killer is dragged down and exposed as mafia.\n"
"🎖 <b>Mayor:</b> reveals once by day; vote counts twice.\n"
"🎯 <b>Sniper:</b> two bullets all game. Hit a mafia: they die, sniper lives. Hit a citizen: both die.\n"
"🃏 <b>Joker:</b> on the citizens' side. If voted out, takes a player along within 60 seconds.\n"
"👥 <b>Citizen:</b> no power; discussion and voting.\n\n"
"👥 <b>Roles by player count</b>\n"
"• <b>5:</b> 1 killer + citizens\n"
"• <b>6:</b> + detective\n"
"• <b>7:</b> + doctor\n"
"• <b>8:</b> + mayor\n"
"• <b>9:</b> killer + silencer\n"
"• <b>10:</b> + joker + sniper\n"
"• <b>11-12:</b> + journalist\n"
"• <b>13+:</b> 3 mafia (killer + silencer + boss) + cursed\n"
"<i>(The host can change roles in settings)</i>\n\n"
"🔁 <b>Flow</b>\n"
"🌙 <b>Night:</b> role holders act privately with buttons. If killers don't pick, the bot does.\n"
"🌅 <b>Morning:</b> announces a death, a protected target, or a quiet night.\n"
"☀️ <b>Day:</b> discuss in the group or comments (a private button takes you there), then vote with buttons or skip.\n"
"⚖️ Most votes is out; a tie = nobody. Not voting counts as a vote for yourself.\n\n"
"⏳ Join 5 min, discussion 2 min, vote 1 min, mafia kill 1 min (host can change).\n"
"⚠️ After 3 rounds with no death or vote, a random player leaves.\n"
"━━━━━━━━━━━━━━━━\n"
"<i>Roles stay secret to the end. Don't reveal yours!</i>")

T["ar"]["mf_sniper_boss"] = "👔 <b>وكان زعيم المافيا!</b>"
T["en"]["mf_sniper_boss"] = "👔 <b>And they were the Mafia Boss!</b>"

T["ar"]["mf_boss_alive"] = "(زعيم المافيا حي)"
T["en"]["mf_boss_alive"] = "(the Mafia Boss is alive)"

for _k, _ar, _en in (
    ("mf_r_cursed", "المسحور", "Cursed"),
    ("mf_desc_cursed", "🔮 أنت المسحور، من المواطنين. لا قدرة لك ليلًا. إن قتلتك المافيا ليلًا يسحب القاتل معه إلى القبر، ويُكشف أنه من المافيا.",
     "🔮 You're the Cursed, on the citizens' side. No night power. If the mafia kills you at night, the killer is dragged down with you and exposed as mafia."),
    ("mf_cursed_res", "🔮 <b>「 لعنة المسحور! 」</b>\n<b>{name}</b> كان المسحور… وسحب معه <b>{killer}</b> إلى القبر! وكان من المافيا.",
     "🔮 <b>The Cursed's curse!</b>\n<b>{name}</b> was the Cursed… and dragged <b>{killer}</b> to the grave! They were mafia."),
    ("mf_cursed_boss", "🔮 <b>「 لعنة المسحور! 」</b>\n<b>{name}</b> كان المسحور… وسحب معه <b>{killer}</b> إلى القبر! وكان من المافيا وكان زعيم المافيا!",
     "🔮 <b>The Cursed's curse!</b>\n<b>{name}</b> was the Cursed… and dragged <b>{killer}</b> to the grave! They were mafia, and the Mafia Boss!"),
):
    T["ar"][_k] = _ar
    T["en"][_k] = _en

for _k, _ar, _en in (
    ("mf_r_silencer", "المُسكِت", "Silencer"),
    ("mf_desc_silencer", "🤐 أنت المُسكِت، من المافيا. كل ليلة تختار لاعبًا (ويجوز نفسك) فيُمنع من الكتابة والتصويت طوال النهار التالي، وإن لم تختر يختار البوت عنك. لا تقتل إلا إذا مات كل رفاقك من المافيا. لا تكشف نفسك.",
     "🤐 You're the Silencer, on the mafia. Each night you pick a player (yourself allowed) who can neither write nor vote for the whole next day (if you don't pick, the bot picks for you). You only kill once all your mafia mates are dead. Don't reveal yourself."),
    ("mf_n_silence", "🤐 اختر لاعبًا ليُسكَّت طوال النهار القادم (لا كتابة ولا تصويت). يجوز نفسك، ولا نفس اللاعب ليلتين متتاليتين. إن لم تختر يختار البوت عنك:",
     "🤐 Pick a player to silence for the whole next day (no writing, no voting). Yourself is allowed, not the same player two nights in a row. If you don't pick, the bot picks for you:"),
    ("mf_silenced_pub", "🤐 <b>「 تم تسكيت {name}! 」</b>\nلا كتابة ولا تصويت له طوال هذا النهار.",
     "🤐 <b>{name} has been silenced!</b>\nNo writing and no voting for them all day."),
    ("mf_silenced_dm", "🤐 <b>تم تسكيتك!</b>\nلا تكتب ولا تصوّت طوال هذا النهار.",
     "🤐 <b>You have been silenced!</b>\nNo writing and no voting for this whole day."),
    ("mf_silenced_vote", "🤐 تم تسكيتك: لا تصويت لك اليوم.", "🤐 You're silenced: no voting today."),
):
    T["ar"][_k] = _ar
    T["en"][_k] = _en

for _k, _ar, _en in (
    ("mf_silenced_novote", "🤐 <b>{name}</b> مُسكَّت اليوم: ما يقدر يصوّت على أي أحد.",
     "🤐 <b>{name}</b> is silenced today: can't vote for anyone."),
    ("mf_sniper_silencer", "🤐 <b>وكان المُسكِت!</b>", "🤐 <b>And they were the Silencer!</b>"),
    ("mf_joker_victim_silencer", "🤐 <b>وكان من المافيا وكان المُسكِت!</b>", "🤐 <b>They were Mafia, and the Silencer!</b>"),
    ("mf_cursed_silencer", "🔮 <b>「 لعنة المسحور! 」</b>\n<b>{name}</b> كان المسحور… وسحب معه <b>{killer}</b> إلى القبر! وكان من المافيا وكان المُسكِت!",
     "🔮 <b>The Cursed's curse!</b>\n<b>{name}</b> was the Cursed… and dragged <b>{killer}</b> to the grave! They were mafia, and the Silencer!"),
    ("mf_executed_silencer", "🤐 <b>「 انكشف المُسكِت! 」</b>\n<b>{name}</b>\nسقط بالتصويت… وكان من المافيا وكان المُسكِت!\n<i>المافيا المتبقون: {left}</i>",
     "🤐 <b>The Silencer is exposed!</b>\n<b>{name}</b>\nVoted out… they were Mafia, and the Silencer!\n<i>Mafia left: {left}</i>"),
):
    T["ar"][_k] = _ar
    T["en"][_k] = _en

for _k, _ar, _en in (
    ("mf_reveal_confirm", "🎖 <b>متأكد أنك تبي تكشف نفسك؟</b>\nيعرف الجميع أنك العمدة ويُحسب صوتك مرتين، ولا يمكن التراجع.",
     "🎖 <b>Are you sure you want to reveal yourself?</b>\nEveryone will know you're the Mayor (your vote counts twice). This can't be undone."),
    ("mf_reveal_yes", "✅ نعم، اكشف نفسي", "✅ Yes, reveal me"),
    ("mf_reveal_no", "↩️ إلغاء", "↩️ Cancel"),
):
    T["ar"][_k] = _ar
    T["en"][_k] = _en

T["ar"]["mf_jr_beaten"] = "📰 القاتل سبقك: <b>{name}</b> قُتل هذه الليلة قبل أن تكشف دوره. لم تُستهلك قدرتك، ويمكنك استخدامها الليلة القادمة."
T["en"]["mf_jr_beaten"] = "📰 The killer beat you to it: <b>{name}</b> was killed tonight before you could reveal their role. Your ability isn't used up, you can use it again next night."

T["ar"]["mf_unsilenced_pub"] = "🔓 تم فك التسكيت عن <b>{name}</b>."
T["en"]["mf_unsilenced_pub"] = "🔓 <b>{name}</b> is no longer silenced."
T["ar"]["mf_unsilenced_dm"] = "🔓 <b>انتهى التسكيت!</b>\nيمكنك الآن الكلام مع البقية."
T["en"]["mf_unsilenced_dm"] = "🔓 <b>Your silence is over!</b>\nYou can talk with everyone again."

T["ar"]["mf_sniper_killer"] = "🔪 <b>وكان القاتل!</b>"
T["en"]["mf_sniper_killer"] = "🔪 <b>And they were a Killer!</b>"

T["ar"]["mf_resumed_day"] = "🔄 <b>أُعيد تشغيل البوت وتُكمل اللعبة</b>\nنبدأ نهار الجولة {r} من جديد (نتيجة الليل محفوظة)."
T["en"]["mf_resumed_day"] = "🔄 <b>The bot restarted; the game continues</b>\nDay {r} starts over (the night result is kept)."

for _k, _ar, _en in (
    ("mf_confirm_yes", "✅ نعم، تأكيد", "✅ Yes, confirm"),
    ("mf_confirm_no", "↩️ رجوع", "↩️ Back"),
    ("mf_confirm_sniper", "🎯 <b>متأكد أنك تبي تطلق على {name}؟</b>\nإذا كان مواطنًا تموت معه، والرصاصة لا تُسترجع.",
     "🎯 <b>Are you sure you want to shoot {name}?</b>\nIf they're a citizen you die with them, and the bullet is gone."),
    ("mf_confirm_journalist", "📰 <b>متأكد أنك تبي تكشف دور {name} أمام الجميع؟</b>\nقدرتك مرة واحدة في اللعبة.",
     "📰 <b>Are you sure you want to reveal {name}'s role to everyone?</b>\nYour ability works once per game."),
    ("mf_confirm_joker", "🃏 <b>متأكد أنك تبي تسحب {name} معك؟</b>\nلا يمكن التراجع.",
     "🃏 <b>Are you sure you want to take {name} with you?</b>\nThis can't be undone."),
    ("mf_confirm_joker_sent", "🃏 أرسلت لك رسالة تأكيد في الخاص.", "🃏 I sent you a confirmation message in private."),
    ("mf_confirm_joker_back", "↩️ تراجعت. اختر من الرسالة في المجموعة.", "↩️ Cancelled. Pick again from the group message."),
    ("mf_confirm_joker_done", "🃏 تم، ستسحب <b>{name}</b> معك.", "🃏 Done, you take <b>{name}</b> with you."),
):
    T["ar"][_k] = _ar
    T["en"][_k] = _en

T["ar"]["mf_showvotes_btn"] = "🗳 إظهار من صوّت على من"
T["en"]["mf_showvotes_btn"] = "🗳 Show who voted for whom"
T["ar"]["mf_vote_results_named"] = '📊 <b>「 حصيلة الأصوات 」</b>\n━━━━━━━━━━━━━━━━\n{lines}'
T["en"]["mf_vote_results_named"] = "📊 <b>Vote results</b>\n━━━━━━━━━━━━━━━━\n{lines}"

for _k, _ar, _en in (
    ("mf_silence_repeat", "🤐 سكّتّ هذا الشخص الليلة الماضية. اختر غيره.", "🤐 You silenced this player last night. Pick someone else."),
    ("mf_no_ammo", "🎯 انتهت رصاصاتك.", "🎯 You're out of bullets."),
    ("mf_jr_used", "📰 استخدمت قدرتك من قبل: مرة واحدة في اللعبة.", "📰 You already used your ability: once per game."),
):
    T["ar"][_k] = _ar
    T["en"][_k] = _en

for _k,_ar,_en in (
    ("mf_hostquiet_btn_on","🔔 إشعارات المضيف: مفعّلة","🔔 Host alerts: on"),
    ("mf_hostquiet_btn_off","🔕 إشعارات المضيف: متوقفة","🔕 Host alerts: off"),
    ("mf_hostquiet_on","🔕 تم إيقاف إشعارات المضيف (اكتمال العدد، النتيجة، إعادة اللعبة).","🔕 Host alerts off (ready, result, rematch)."),
    ("mf_hostquiet_off","🔔 تم تفعيل إشعارات المضيف.","🔔 Host alerts on."),
):
    T["ar"][_k]=_ar; T["en"][_k]=_en

for _k,_ar,_en in (
 ("mf_help_long",
"""🎌 <b>المافيا · دليل اللعبة الكامل</b>
━━━━━━━━━━━━━━━━
🎯 <b>الهدف</b>
• المواطنون: يكشفون القتلة ويطردونهم بالتصويت.
• المافيا: يقتلون حتى يتساوى عددهم مع الباقين.

🔁 <b>سير اللعبة</b>
🌙 <b>الليل:</b> أصحاب الأدوار يتصرفون من الخاص بالأزرار. والقتلة يختارون ضحية.
🌅 <b>الصباح:</b> يُعلن من قُتل، أو ليلة هادئة.
☀️ <b>النهار:</b> نقاش في المجموعة أو التعليقات، ثم تصويت لطرد من تشك فيه أو «تخطّي».
⚖️ يُطرد صاحب الأصوات الأكثر، والتعادل = لا طرد. من لا يصوّت يُحسب صوته على نفسه.

⏳ الانتظار 5 دقائق، النقاش دقيقتان، التصويت دقيقة (والمضيف يعدّلها).
⚠️ بعد 3 جولات بلا قتل ولا طرد يخرج لاعب عشوائي.
━━━━━━━━━━━━━━━━
<i>الأدوار سرّية إلى النهاية. لا تكشف دورك بنفسك!</i>""",
"""🎌 <b>Mafia · Guide</b>
━━━━━━━━━━━━━━━━
🎯 <b>Goal</b>
• Citizens: find and vote out the killers.
• Mafia: kill until they equal everyone else.

🔁 <b>Flow</b>
🌙 <b>Night:</b> role holders act privately with buttons; killers pick a victim.
🌅 <b>Morning:</b> announces a death, or a quiet night.
☀️ <b>Day:</b> discuss in the group or comments, then vote someone out or skip.
⚖️ Most votes is out; a tie = nobody. Not voting counts as a vote for yourself.

⏳ Join 5 min, discussion 2 min, vote 1 min (host can change).
⚠️ After 3 rounds with no death or vote, a random player leaves.
━━━━━━━━━━━━━━━━
<i>Roles stay secret to the end. Don't reveal yours!</i>"""),
 ("mf_help_roles_btn","📖 شرح الأدوار","📖 Roles guide"),
 ("mf_help_roles",
"""🎭 <b>الأدوار</b>
━━━━━━━━━━━━━━━━
<b>🎩 المافيا</b>
🔪 <b>القاتل:</b> كل ليلة يختار مع زملائه ضحية.
🤐 <b>المُسكِت:</b> يسكّت لاعبًا كل ليلة (يجوز نفسه): لا كتابة ولا تصويت في النهار التالي (إن لم يختر يختار البوت عنه). لا يقتل إلا إذا مات رفاقه.
👔 <b>زعيم المافيا:</b> لا يقتل ما دام عنده قتلة أحياء. يظهر للمحقق والصحفي كمواطن.

<b>👥 المواطنون</b>
🩺 <b>الطبيب:</b> يحمي لاعبًا كل ليلة (حتى نفسه).
🔍 <b>المحقق:</b> يكشف فريق لاعب كل ليلة.
📰 <b>الصحفي:</b> مرة واحدة يكشف دور لاعب للجميع (بدون ذكر اسمه).
🔮 <b>المسحور:</b> إن قتلته المافيا يسحب القاتل معه.
🎖 <b>العمدة:</b> يكشف نفسه مرة فيُحسب صوته مرتين.
🎯 <b>القناص:</b> رصاصتان. إن أصاب مافيا مات المصاب، وإن أصاب مواطنًا يموت هو والمصاب.
🃏 <b>المجنون:</b> إن طُرد بالتصويت يسحب معه لاعبًا.
👥 <b>المواطن:</b> بلا قدرة، قوته في النقاش والتصويت.

👥 <b>الأدوار حسب عدد اللاعبين</b>
• <b>5:</b> قاتل + مواطنون
• <b>6:</b> + محقق
• <b>7:</b> + طبيب
• <b>8:</b> + عمدة
• <b>9:</b> قاتل + مُسكِت
• <b>10:</b> + مجنون + قناص
• <b>11-12:</b> + صحفي
• <b>13+:</b> 3 مافيا (قاتل + مُسكِت + زعيم) + مسحور
<i>(المضيف يقدر يغيّر الأدوار من إعداداته)</i>""",
"""🎭 <b>Roles</b>
━━━━━━━━━━━━━━━━
<b>🎩 Mafia</b>
🔪 <b>Killer:</b> each night picks a victim with teammates.
🤐 <b>Silencer:</b> silences a player each night (self allowed): no chat or vote next day (the bot picks if he doesn't). Kills only once his mates are dead.
👔 <b>Boss:</b> doesn't kill while other killers live. Looks like a citizen to Detective and Journalist.

<b>👥 Citizens</b>
🩺 <b>Doctor:</b> protects a player each night (self allowed).
🔍 <b>Detective:</b> checks a player's team each night.
📰 <b>Journalist:</b> once, reveals a player's role to all (without naming themself).
🔮 <b>Cursed:</b> if the mafia kills them, the killer dies too.
🎖 <b>Mayor:</b> reveals once; vote counts twice.
🎯 <b>Sniper:</b> two bullets. Hit mafia: target dies. Hit a citizen: both die.
🃏 <b>Joker:</b> if voted out, takes a player along.
👥 <b>Citizen:</b> no power; discussion and voting.

👥 <b>Roles by player count</b>
• <b>5:</b> 1 killer + citizens
• <b>6:</b> + detective
• <b>7:</b> + doctor
• <b>8:</b> + mayor
• <b>9:</b> killer + silencer
• <b>10:</b> + joker + sniper
• <b>11-12:</b> + journalist
• <b>13+:</b> 3 mafia (killer + silencer + boss) + cursed
<i>(Host can change roles in settings)</i>"""),
):
    T["ar"][_k]=_ar; T["en"][_k]=_en
T["ar"]["mf_morning_sn_saved"] = "🛡 <b>「 الطبيب حماه من رصاصة القناص 」</b>\nالقناص أطلق النار على أحد اللاعبين، لكن الطبيب كان حاميه فنجا. (الحماية هنا من القناص وليست من المافيا.)"
T["en"]["mf_morning_sn_saved"] = "🛡 <b>The doctor shielded them from the sniper's bullet</b>\nThe sniper shot at one of the players, but the doctor was protecting them and they survived. (This protection was from the sniper, not the mafia.)"

for _k,_ar,_en in (
 ("mf_pick_team","🎭 <b>اختر فريقك</b>\nقبل ما ينتهي وقت الانتظار. إن لم تختر يكون دورك عشوائيًا.","🎭 <b>Pick your team</b>\nBefore the lobby ends. If you don't, your role is random."),
 ("mf_pick_town","👥 مواطن","👥 Citizen side"),
 ("mf_pick_mafia","🎩 مافيا","🎩 Mafia"),
 ("mf_pick_random","🎲 عشوائي","🎲 Random"),
 ("mf_pick_any","🎲 أي دور من الفريق","🎲 Any role of this team"),
 ("mf_pick_back","↩️ رجوع","↩️ Back"),
 ("mf_pick_role_town","👥 اختر دورك من المواطنين. إن لم يتوفر الدور في هذه اللعبة يُعطى أقرب دور متاح.","👥 Pick your citizen role. If unavailable this game, the nearest available one is used."),
 ("mf_pick_role_mafia","🎩 اختر نوعك من المافيا. إن لم يتوفر يُعطى أقرب نوع متاح.","🎩 Pick your mafia type. If unavailable, the nearest available one is used."),
 ("mf_pick_done","✅ تم اختيارك: <b>{pick}</b>\nإن لم يتوفر هذا الدور بالعدد النهائي يُعطى أقرب دور في نفس الفريق. تقدر تغيّر قبل انتهاء الوقت.","✅ Chosen: <b>{pick}</b>\nIf unavailable at the final count you get the nearest role on that team. You can change it until the lobby ends."),
 ("mf_pick_done_random","🎲 دورك سيكون عشوائيًا. تقدر تغيّر قبل انتهاء الوقت.","🎲 Your role will be random. You can change it until the lobby ends."),
 ("mf_pick_any_town","أي دور مواطن","any citizen role"),
 ("mf_pick_any_mafia","أي نوع مافيا","any mafia type"),
 ("mf_pick_closed","انتهى وقت الاختيار.","Choosing time is over."),
):
    T["ar"][_k]=_ar; T["en"][_k]=_en
T["ar"]["mf_try_btn"] = "🎮 جرّب البوت مع أصدقائك"
T["en"]["mf_try_btn"] = "🎮 Try the bot with your friends"
for _k,_ar,_en in (
 ("mf_pick_result","🎭 اختيارك: <b>{want}</b>\nحصلت على: <b>{got}</b>","🎭 Your pick: <b>{want}</b>\nYou got: <b>{got}</b>"),
 ("mf_pick_result_none","🎭 لم يُسجَّل لك اختيار فدورك عشوائي.","🎭 No pick was recorded, so your role is random."),
):
    T["ar"][_k]=_ar; T["en"][_k]=_en
T["ar"]["mf_cfg_head_general"] = "─── ⚙️ إعدادات عامة ───"
T["en"]["mf_cfg_head_general"] = "─── ⚙️ General settings ───"
T["ar"]["mf_cfg_head_roles"] = "─── 🎭 إعدادات أدوار اللاعبين ───"
T["en"]["mf_cfg_head_roles"] = "─── 🎭 Player roles settings ───"

for _k,_ar,_en in (
 ("mf_mafia_say","{icon} <b>{role} ({name})</b> : {text}","{icon} <b>{role} ({name})</b> : {text}"),
 ("mf_mafia_chat_hint","💬 اكتب هنا في الخاص أي رسالة وتصل لزملائك المافيا فقط.","💬 Type any message here and only your mafia mates get it."),
):
    T["ar"][_k]=_ar; T["en"][_k]=_en

# ── شرح المافيا (مطابق للّعبة تمامًا): رسالتان في القروب/القناة، ورسالة في الأونلاين ──
T["ar"]["mf_help_long"] = (
"🎌 <b>المافيا · طريقة اللعب</b>\n━━━━━━━━━━━━━━━━\n"
"🎯 <b>الهدف</b>\n"
"• <b>المواطنون:</b> يطردون كل المافيا بالتصويت.\n"
"• <b>المافيا:</b> يقتلون حتى يتساوى عددهم مع الباقين.\n\n"
"🚪 <b>قبل البداية</b>\n"
"• اضغط «شارك» وافتح البوت في الخاص، وتصلك رسالة تأكيد فيها «انسحب» و«كيف ألعب؟».\n"
"• من 5 إلى 20 لاعبًا. تبدأ اللعبة عند انتهاء الانتظار أو لما يبدأها المضيف.\n"
"• عند البداية يصلك دورك سرًّا في الخاص.\n\n"
"🔁 <b>كل جولة</b>\n"
"🌙 <b>1) الليل (60 ثانية):</b> أصحاب الأدوار يتصرفون من الخاص بالأزرار. القتلة يختارون ضحية، والأول يختار تُنفَّذ ضربته.\n"
"🌅 <b>2) الصباح:</b> يُعلن البوت من قُتل، أو أن الليلة هادئة. ومن سُكِّت يُعلن اسمه قبل النهار.\n"
"☀️ <b>3) النقاش (دقيقتان):</b> في المجموعة، أو في تعليقات المنشور بالقناة.\n"
"🗳 <b>4) التصويت (دقيقة):</b> كل حي يصوّت على من يشك فيه أو «تخطّي».\n\n"
"⚖️ <b>نتيجة التصويت</b>\n"
"• يُطرد صاحب الأصوات الأكثر.\n"
"• التعادل على الأعلى، أو غلبة «تخطّي» = لا أحد يُطرد. لكن إن كان في اللعبة <b>قاضٍ</b> حيّ وحصل تعادل (بين لاعبين، أو بين لاعب و«تخطّي») يرجع إليه الحكم فيختار من الخاص من يُطرد أو يتجاهل. إن مات القاضي فلا حكم.\n"
"• من لا يصوّت يُحسب صوته على نفسه. ومن سُكِّت لا يصوّت.\n\n"
"🌙 <b>أولوية الليل</b>\n"
"1️⃣ حماية الطبيب  2️⃣ رصاصة القناص  3️⃣ ضربة المافيا.\n"
"من أصابه القناص تسقط فعلته تلك الليلة (قتل، تحقيق، تسكيت، كشف).\n"
"☠️ <b>السم</b> (من المسمّم): يعلن الخبر اسم الضحية، وتموت صباح الليلة الثانية ويُكشف دورها، ولا يعالجه الطبيب ولا الشامان.\n\n"
"🎩 <b>دردشة المافيا:</b> اكتب في خاص البوت أي رسالة فتصل لزملائك المافيا باسمك.\n\n"
"⚠️ بعد 3 جولات بلا قتل ولا طرد يخرج لاعب عشوائي.\n"
"⚙️ المضيف يقدر يغيّر الأدوار والأوقات من إعداداته.\n"
"━━━━━━━━━━━━━━━━\n"
"<i>الأدوار سرّية إلى النهاية، لا تكشف دورك بنفسك!</i>")
T["en"]["mf_help_long"] = (
"🎌 <b>Mafia · How to play</b>\n━━━━━━━━━━━━━━━━\n"
"🎯 <b>Goal</b>\n"
"• <b>Citizens:</b> vote out every mafia member.\n"
"• <b>Mafia:</b> kill until they equal everyone else.\n\n"
"🚪 <b>Before the start</b>\n"
"• Tap «Join» and open the bot in private; you get a confirmation with «Leave» and «How to play».\n"
"• 5 to 20 players. The game starts when the wait ends or the host starts it.\n"
"• At the start you get your role secretly in private.\n\n"
"🔁 <b>Each round</b>\n"
"🌙 <b>1) Night (60s):</b> role holders act privately with buttons. Killers pick a victim; the first pick counts.\n"
"🌅 <b>2) Morning:</b> the bot announces who died, or a quiet night. Whoever was silenced is named before the day.\n"
"☀️ <b>3) Discussion (2 min):</b> in the group, or in the post's comments for channels.\n"
"🗳 <b>4) Voting (1 min):</b> every living player votes for a suspect or «Skip».\n\n"
"⚖️ <b>Vote result</b>\n"
"• Most votes is out.\n"
"• A tie for first, or «Skip» winning = nobody is out. But if a living <b>Judge</b> is in the game and there is a tie (between players, or between a player and «Skip»), the verdict goes back to them: they privately pick who is out, or skip. If the Judge is dead, there is no ruling.\n"
"• Not voting counts as a vote for yourself. A silenced player can't vote.\n\n"
"🌙 <b>Night priority</b>\n"
"1️⃣ Doctor's protection  2️⃣ Sniper's bullet  3️⃣ Mafia strike.\n"
"Whoever the sniper hits loses their action that night (kill, check, silence, reveal).\n"
"☠️ <b>Poison</b> (from the Poisoner): the news names the victim, who dies on the morning of the second night with their role revealed. Neither the Doctor nor the Shaman can cure it.\n\n"
"🎩 <b>Mafia chat:</b> write any message to the bot in private and your mafia mates get it with your name.\n\n"
"⚠️ After 3 rounds with no death or vote, a random player leaves.\n"
"⚙️ The host can change roles and timings in settings.\n"
"━━━━━━━━━━━━━━━━\n"
"<i>Roles stay secret to the end. Don't reveal yours!</i>")
T["ar"]["mf_help_roles"] = (
"🎭 <b>شرح الأدوار</b>\n━━━━━━━━━━━━━━━━\n"
"🎩 <b>فريق المافيا</b>\n"
"<i>ترتيب من يقتل: القاتل، فإذا مات ينتقل القتل للزعيم، ثم المُسكِت، ثم العرّاف.</i>\n"
"🔪 <b>القاتل:</b> كل ليلة يختار ضحية.\n"
"🤐 <b>المُسكِت (من 9 لاعبين):</b> كل ليلة يسكّت لاعبًا (يجوز نفسه، ولا نفس اللاعب ليلتين متتاليتين): لا كتابة ولا تصويت طوال النهار التالي. إن لم يختر يختار البوت عنه. لا يقتل إلا إذا مات القاتل والزعيم.\n"
"👔 <b>زعيم المافيا (من 13 لاعبًا):</b> يبدو مواطنًا للمحقق والصحفي. لا يقتل إلا بعد موت كل القتلة.\n"
"🧿 <b>العرّاف (من 18 لاعبًا):</b> كل ليلة يختار مواطنًا فيصله دوره بالضبط صباحًا (لا يفحص رفاقه، ولا يكرر حتى ينتهي الجميع). إن لم يختر يختار البوت. لا يقتل إلا بعد موت القاتل والمُسكِت والزعيم.\n\n"
"👥 <b>فريق المواطنين</b>\n"
"🧑 <b>المواطن:</b> بلا قدرة، قوته في النقاش والتصويت.\n"
"🔍 <b>المحقق (من 9 لاعبين):</b> كل ليلة يفحص فريق لاعب، والنتيجة تصله صباحًا في الخاص.\n"
"🩺 <b>الطبيب (من 7 لاعبين):</b> كل ليلة يحمي لاعبًا (يجوز نفسه، ولا نفس اللاعب ليلتين متتاليتين).\n"
"🎖 <b>العمدة (من 10 لاعبين):</b> يكشف نفسه مرة فيُحسب صوته بصوتين.\n"
"🃏 <b>المجنون (من 11 لاعبًا):</b> من المواطنين. إن طُرد بالتصويت يسحب معه لاعبًا خلال 60 ثانية، وإلا يختار القدر.\n"
"🎯 <b>القناص (من 12 لاعبًا):</b> رصاصتان طوال اللعبة، يطلق ليلًا أو يمتنع. إن أصاب مافيا مات المصاب، وإن أصاب مواطنًا مات هو والمصاب. الطبيب يحمي من الرصاصة.\n"
"📰 <b>الصحفي (من 14 لاعبًا):</b> مرة واحدة في اللعبة يكشف دور لاعب للجميع.\n"
"🔮 <b>المسحور (من 15 لاعبًا):</b> إن قتلته المافيا ليلًا يسحب القاتل معه.\n"
"⚖️ <b>القاضي (من 16 لاعبًا):</b> إن تعادل لاعبان أو أكثر على الأعلى أصواتًا، أو تعادل لاعب مع «تخطّي»، يرجع الحكم إليه: يختار من الخاص من يُطرد أو يتخطّى. الخبر العلني لا يذكر اسمه. إن مات فلا حكم، ويبقى التعادل بلا طرد.\n"
"🧪 <b>المسمّم (من 18 لاعبًا):</b> مرة واحدة يضع سمًّا في طعام لاعب: يُعلن الخبر اسم الضحية دون ذكر المسمّم، وتموت الضحية بعد ليلتين ويُكشف دورها، ولا يعالجها الطبيب ولا الشامان، ولو مات قبل الموعد فلا يُعلن موته مرة ثانية. إذا بقي 7 أحياء أو أقل يلزمه الاختيار، وإن لم يختر يختار البوت عنه.\n"
"🕯 <b>الشامان (من 19 لاعبًا):</b> مرة واحدة في اللعبة، حتى الليلة الرابعة، يعيد لاعبًا قُتل ليلًا (بالمافيا أو القناص أو اللعنة). لا يعيد من طُرد بالتصويت ولا المسحور ولا من مات بالسم. يُعلن رجوعه في الصباح ويبقى دوره سرًّا. له تخطٍّ في الليالي الأولى، لكن في الليلة الرابعة لا تخطّي: إن لم يؤكد اختياره يؤكده البوت عنه أو يختار عنه. إن مات قبل الاستخدام تسقط قدرته.\n"
"━━━━━━━━━━━━━━━━\n"
"<i>الأدوار سرّية، وتظهر كلها في نهاية اللعبة.</i>")
T["en"]["mf_help_roles"] = (
"🎭 <b>Roles guide</b>\n━━━━━━━━━━━━━━━━\n"
"🎩 <b>Mafia team</b>\n"
"<i>Kill order: the killer; if they die, killing passes to the boss, then the silencer, then the seer.</i>\n"
"🔪 <b>Killer:</b> picks a victim each night.\n"
"🤐 <b>Silencer (from 9 players):</b> silences a player each night (self allowed, never the same player two nights in a row): no writing, no voting all next day. If they don't pick, the bot does. Kills only once the killer and the boss are dead.\n"
"👔 <b>Mafia boss (from 13 players):</b> looks like a citizen to the detective and journalist. Kills only after all killers are dead.\n"
"🧿 <b>Seer (from 18 players):</b> each night picks a citizen and learns their exact role in the morning (never checks mates, no repeats until everyone is done). If they don't pick, the bot does. Kills only after the killer, silencer and boss are dead.\n\n"
"👥 <b>Citizens team</b>\n"
"🧑 <b>Citizen:</b> no power; strength in discussion and voting.\n"
"🔍 <b>Detective (from 9 players):</b> checks a player's team each night; the result arrives in private in the morning.\n"
"🩺 <b>Doctor (from 7 players):</b> protects a player each night (self allowed, never the same player two nights in a row).\n"
"🎖 <b>Mayor (from 10 players):</b> reveals once; their vote then counts twice.\n"
"🃏 <b>Joker (from 11 players):</b> a citizen. If voted out, takes a player along within 60 seconds, otherwise fate picks.\n"
"🎯 <b>Sniper (from 12 players):</b> two bullets for the whole game, shoots at night or holds fire. Mafia hit: the target dies. Citizen hit: both die. The doctor protects from the bullet.\n"
"📰 <b>Journalist (from 14 players):</b> once per game, reveals a player's role to everyone.\n"
"🔮 <b>Cursed (from 15 players):</b> if the mafia kills them at night, the killer dies with them.\n"
"⚖️ <b>Judge (from 16 players):</b> if two or more players tie for the most votes, or a player ties with «Skip», the verdict goes to the Judge, who picks privately who is expelled or skips. The public news never names them. If they die, there is no ruling and the tie means no expulsion.\n"
"🧪 <b>Poisoner (from 18 players):</b> once per game puts poison in a player's food: the news names the victim without naming the poisoner, and the victim dies after two nights with their role revealed; neither the Doctor nor the Shaman can cure it, and if the victim dies earlier it isn't announced again. With 7 or fewer players left they must choose, and the bot picks for them if they don't.\n"
"🕯 <b>Shaman (from 19 players):</b> once per game, up to night 4, brings back a player killed at night (by the mafia, the sniper or the curse), never someone voted out, nor the Cursed, nor anyone who died of poison. The return is announced in the morning and the role stays secret. Skipping is allowed in the early nights, but not on night 4: if they haven't confirmed, the bot confirms their pick or chooses for them. If they die before using it, the power is lost.\n"
"━━━━━━━━━━━━━━━━\n"
"<i>Roles are secret, all revealed at the end of the game.</i>")
T["ar"]["mo_help_long"] = (
"🎌 <b>مافيا أونلاين · طريقة اللعب</b>\n━━━━━━━━━━━━━━━━\n"
"🎯 <b>الهدف</b>\n"
"• <b>المواطنون:</b> يطردون كل المافيا بالتصويت.\n"
"• <b>المافيا:</b> يقتلون حتى يتساوى عددهم مع الباقين.\n\n"
"🎟 <b>الدخول</b>\n"
"اضغط «مافيا أونلاين» وانتظر في الطابور. تبدأ الغرفة عند اكتمال 8 لاعبين (بعد 30 ثانية تنتظر من يلحق حتى 15)، أو بعد 3 دقائق إذا وُجد 5 على الأقل. كل شيء يجري في الخاص مع البوت.\n\n"
"🔁 <b>كل جولة</b>\n"
"🌙 <b>1) الليل (دقيقة):</b> تصلك الأزرار في الخاص. القتلة يختارون ضحية (الأول يختار)، وإن لم يختر أحد يختار البوت.\n"
"🌅 <b>2) الصباح:</b> يُعلن من قُتل. ومن سُكِّت يُعلن اسمه.\n"
"💬 <b>3) النقاش (3 دقائق):</b> اكتب هنا فتصل رسالتك للجميع باسمك. رسالة كل 3 ثوانٍ والحد 300 حرف.\n"
"🗳 <b>4) التصويت (دقيقة):</b> أزرار في الخاص، صوّت على من تشك فيه أو «تخطّي».\n\n"
"⚖️ <b>نتيجة التصويت</b>\n"
"• يُطرد صاحب الأصوات الأكثر، والتعادل على الأعلى = لا أحد.\n"
"• من لا يصوّت يُحسب صوته على نفسه. ومن سُكِّت لا يصوّت.\n\n"
"🌙 <b>أولوية الليل:</b> 1️⃣ الطبيب  2️⃣ رصاصة القناص  3️⃣ ضربة المافيا. من أصابه القناص تسقط فعلته تلك الليلة.\n\n"
"🎩 <b>المافيا:</b> اكتب في الليل أو أثناء التصويت فتصل رسالتك لزملائك فقط باسمك.\n\n"
"🎭 <b>الأدوار</b>\n"
"🔪 <b>القاتل:</b> كل ليلة يختار ضحية.\n"
"🤐 <b>المُسكِت:</b> كل ليلة يسكّت لاعبًا (يجوز نفسه، ولا نفس اللاعب مرتين): لا كتابة ولا تصويت طوال النهار. إن لم يختر يختار البوت. لا يقتل إلا إذا مات رفاقه. (من 9 لاعبين)\n"
"👔 <b>زعيم المافيا:</b> يبدو مواطنًا للمحقق، ولا يقتل إلا بعد موت القتلة. (من 13 لاعبًا)\n"
"🔍 <b>المحقق:</b> كل ليلة يفحص فريق لاعب، والنتيجة تصله صباحًا. (من 7 لاعبين)\n"
"🩺 <b>الطبيب:</b> كل ليلة يحمي لاعبًا (يجوز نفسه، ولا نفس اللاعب ليلتين متتاليتين). (من 8 لاعبين)\n"
"🎖 <b>العمدة:</b> يكشف نفسه مرة في التصويت فيُحسب صوته بصوتين. (من 10 لاعبين)\n"
"🃏 <b>المجنون:</b> من المواطنين. إن طُرد يسحب معه لاعبًا خلال 60 ثانية. (من 11 لاعبًا)\n"
"🎯 <b>القناص:</b> رصاصتان، يطلق ليلًا أو يمتنع. مافيا: يموت المصاب. مواطن: يموت الاثنان. الطبيب يحمي من الرصاصة. (من 12 لاعبًا)\n"
"🧑 <b>المواطن:</b> قوته في النقاش والتصويت.\n"
"<i>(لا صحفي ولا مسحور في الأونلاين)</i>\n\n"
"⚠️ بعد 3 جولات بلا قتل ولا طرد يخرج لاعب عشوائي.\n"
"━━━━━━━━━━━━━━━━\n"
"<i>الأدوار سرّية حتى نهاية اللعبة، لا تكشف دورك بنفسك!</i>")
T["en"]["mo_help_long"] = (
"🎌 <b>Mafia online · How to play</b>\n━━━━━━━━━━━━━━━━\n"
"🎯 <b>Goal</b>\n"
"• <b>Citizens:</b> vote out every mafia member.\n"
"• <b>Mafia:</b> kill until they equal everyone else.\n\n"
"🎟 <b>Joining</b>\n"
"Tap «Mafia online» and wait in the queue. The room starts at 8 players (after a 30-second window for more up to 15), or after 3 minutes if at least 5 are waiting. Everything happens in private with the bot.\n\n"
"🔁 <b>Each round</b>\n"
"🌙 <b>1) Night (1 min):</b> buttons arrive in private. Killers pick a victim (the first pick counts); if none picks, the bot does.\n"
"🌅 <b>2) Morning:</b> who died is announced. Whoever was silenced is named.\n"
"💬 <b>3) Discussion (3 min):</b> write here and your message reaches everyone with your name. One message every 3 seconds, 300 characters max.\n"
"🗳 <b>4) Voting (1 min):</b> buttons in private; vote for a suspect or «Skip».\n\n"
"⚖️ <b>Vote result</b>\n"
"• Most votes is out; a tie for first = nobody.\n"
"• Not voting counts as a vote for yourself. A silenced player can't vote.\n\n"
"🌙 <b>Night priority:</b> 1️⃣ Doctor  2️⃣ Sniper's bullet  3️⃣ Mafia strike. Whoever the sniper hits loses their action that night.\n\n"
"🎩 <b>Mafia:</b> write during the night or the vote and only your mates get it, with your name.\n\n"
"🎭 <b>Roles</b>\n"
"🔪 <b>Killer:</b> picks a victim each night.\n"
"🤐 <b>Silencer:</b> silences a player each night (self allowed, not the same player twice): no writing, no voting all day. The bot picks if they don't. Kills only once their mates are dead. (from 9 players)\n"
"👔 <b>Mafia boss:</b> looks like a citizen to the detective; kills only after the killers are dead. (from 13 players)\n"
"🔍 <b>Detective:</b> checks a player's team each night; the result arrives in the morning. (from 7 players)\n"
"🩺 <b>Doctor:</b> protects a player each night (self allowed, never the same player two nights in a row). (from 8 players)\n"
"🎖 <b>Mayor:</b> reveals once in the vote; their vote counts twice. (from 10 players)\n"
"🃏 <b>Joker:</b> a citizen. If voted out, takes a player along within 60 seconds. (from 11 players)\n"
"🎯 <b>Sniper:</b> two bullets, shoots at night or holds fire. Mafia hit: the target dies. Citizen hit: both die. The doctor protects from the bullet. (from 12 players)\n"
"🧑 <b>Citizen:</b> strength in discussion and voting.\n"
"<i>(No journalist or cursed in online)</i>\n\n"
"⚠️ After 3 rounds with no death or vote, a random player leaves.\n"
"━━━━━━━━━━━━━━━━\n"
"<i>Roles stay secret to the end. Don't reveal yours!</i>")

for _k,_ar,_en in (
 ("mf_r_shaman","الشامان","Shaman"),
 ("mf_r_seer","العرّاف","Seer"),
 ("mf_desc_shaman","🕯 أنت الشامان، من المواطنين. مرة واحدة في اللعبة، حتى الليلة الرابعة، تقدر تعيد إلى الحياة لاعبًا قُتل ليلًا (بالمافيا أو القناص أو اللعنة). لا تعيد من طُرد بالتصويت. العائد يرجع بدوره سرًّا، ويُعلن عودته في الصباح. لو متّ قبل الاستخدام تسقط قدرتك.","🕯 You're the Shaman, on the citizens' side. Once per game, up to night 4, you can bring back a player who was killed at night (by the mafia, the sniper or the curse). You can't bring back someone voted out. They return with their role still secret, and the return is announced in the morning. If you die before using it, the power is lost."),
 ("mf_desc_seer","🧿 أنت العرّاف، من المافيا. كل ليلة تختار مواطنًا واحدًا فيصلك دوره بالضبط صباحًا (ولا تفحص رفاقك). شاركه مع المافيا بالدردشة السرّية. لا تقتل إلا إذا مات القاتل والمُسكِت والزعيم. لا تكشف نفسك.","🧿 You're the Seer, on the mafia. Each night you pick one citizen and learn their exact role in the morning (you can't check your mates). Share it with the mafia in the secret chat. You only kill once the killer, silencer and boss are dead. Don't reveal yourself."),
 ("mf_n_shaman","🕯 اختر من تعيده إلى الحياة (مرة واحدة، حتى الليلة 4)، أو تخطَّ واحتفظ بقدرتك لليلة قادمة. في الليلة الأخيرة المسموحة إن لم تقرر يختار البوت عنك:","🕯 Pick who to bring back (once, up to night 4), or skip and keep your power for a later night. On the last allowed night, if you don't decide, the bot picks for you:"),
 ("mf_n_seer","🧿 اختر مواطنًا لتعرف دوره بالضبط (لا تفحص من كشفته حتى تنتهي الدورة). إن لم تختر يختار البوت عنك:","🧿 Pick a citizen to learn their exact role (no repeats until the cycle ends). If you don't pick, the bot picks for you:"),
 ("mf_confirm_shaman","🕯 <b>متأكد أنك تبي تعيد {name} إلى الحياة؟</b>\nقدرتك مرة واحدة في اللعبة.","🕯 <b>Are you sure you want to bring {name} back?</b>\nYou only have one use per game."),
 ("mf_sh_used","🕯 استخدمت قدرتك من قبل.","🕯 You've already used your power."),
 ("mf_revived_pub","🕯 <b>「 الشامان يستدعي الأرواح… 」</b>\nتهتزّ القرية، وتضيء النار الزرقاء في الظلام…\nقام <b>الشامان</b> بإعادة <b>{name}</b> إلى الحياة!\n👻 عاد من بين الأموات، ودوره يبقى سرًّا.","🕯 <b>「 The Shaman calls the spirits… 」</b>\nThe village trembles as a blue flame lights the dark…\nThe <b>Shaman</b> has brought <b>{name}</b> back to life!\n👻 Returned from the dead, their role stays secret."),
 ("mf_revived_dm","🕯 <b>عدت إلى الحياة!</b>\nأعادك الشامان. دورك كما هو، والجميع يعرف الآن أنك رجعت.","🕯 <b>You're back from the dead!</b>\nThe Shaman revived you. Your role is unchanged, and everyone now knows you returned."),
 ("mf_shaman_done","🕯 <b>تم استدعاء الروح!</b>\nأعدت <b>{name}</b> إلى الحياة. قدرتك انتهت.","🕯 <b>Spirit summoned!</b>\nYou brought <b>{name}</b> back. Your power is now used up."),
 ("mf_seer_res","🧿 <b>「 الرؤيا 」</b>\nدور <b>{name}</b> هو: <b>{role}</b>.","🧿 <b>「 The Vision 」</b>\n<b>{name}</b> is: <b>{role}</b>."),
 ("mf_sniper_seer","🧿 <b>وكان العرّاف!</b>","🧿 <b>And they were the Seer!</b>"),
 ("mf_joker_victim_seer","🧿 <b>وكان من المافيا وكان العرّاف!</b>","🧿 <b>They were Mafia, and the Seer!</b>"),
 ("mf_cursed_seer","🔮 <b>「 لعنة المسحور! 」</b>\n<b>{name}</b> كان المسحور… وسحب معه <b>{killer}</b> إلى القبر! وكان من المافيا وكان العرّاف!","🔮 <b>The Cursed's curse!</b>\n<b>{name}</b> was the Cursed… and dragged <b>{killer}</b> to the grave! They were mafia, and the Seer!"),
 ("mf_executed_seer","🧿 <b>「 انكشف العرّاف! 」</b>\n<b>{name}</b>\nسقط بالتصويت… وكان من المافيا وكان العرّاف!\n<i>المافيا المتبقون: {left}</i>","🧿 <b>The Seer is exposed!</b>\n<b>{name}</b>\nVoted out… they were Mafia, and the Seer!\n<i>Mafia left: {left}</i>"),
):
    T["ar"][_k]=_ar; T["en"][_k]=_en

for _k, _ar, _en in (
    ("mf_sh_must", "🕯 هذه آخر ليلة لك، لا تخطّي: اختر من تعيده.", "🕯 This is your last night, no skipping: pick who to bring back."),
    ("mf_n_shaman_last", "🕯 آخر ليلة لقدرتك، ولا تخطّي: اختر من تعيده إلى الحياة. إن لم تختر يختار البوت عنك:", "🕯 Your last night to use the power, no skipping: pick who to bring back. If you don't, the bot picks for you:"),
):
    T["ar"][_k], T["en"][_k] = _ar, _en

for _k, _ar, _en in (
    ("mf_r_judge", "القاضي", "Judge"),
    ("mf_desc_judge", "⚖️ أنت القاضي، من المواطنين. لا قدرة لك ليلًا. إذا تعادل لاعبان أو أكثر على الأعلى أصواتًا (أو لاعب مع «تخطّي»)، يرجع الحكم إليك: تصلك رسالة خاصة تختار فيها من يُطرد، أو تتجاهل فلا يُطرد أحد. إن مت قبل التعادل فلا حكم بعدك.", "⚖️ You're the Judge, on the citizens' side. No night power. If two or more players tie for the most votes (or a player ties with «Skip»), the verdict comes back to you: you get a private message to choose who is expelled, or ignore it and nobody is expelled. If you die first, nobody breaks ties."),
    ("mf_judge_back", "⚖️ <b>「 تعادل الأصوات! 」</b>\nتعادلت الأصوات على الأعلى بين:\n{names}\n\nفرجع الحكم إلى <b>القاضي</b>… عليه أن يحكم بين هؤلاء، أو يتجاهل فلا يُطرد أحد.", "⚖️ <b>「 Tied vote! 」</b>\nThe votes tied at the top between:\n{names}\n\nSo the verdict goes back to the <b>Judge</b>… who must rule between them, or ignore it and nobody is expelled."),
    ("mf_judge_dm", "⚖️ <b>「 رجع الحكم إليك 」</b>\nتعادل هؤلاء على الأعلى أصواتًا. اختر من يُطرد، أو تجاهل فلا يُطرد أحد. إن لم تختر يُعتبر تجاهلًا:", "⚖️ <b>「 The verdict is yours 」</b>\nThese players tied for the most votes. Choose who is expelled, or ignore and nobody is. No choice counts as ignoring:"),
    ("mf_judge_skip", "تجاهل الحكم", "Ignore"),
    ("mf_judge_saved", "تم تسجيل حكمك", "Your verdict is recorded"),
    ("mf_judge_late", "انتهى وقت الحكم", "Verdict time is over"),
    ("mf_judge_ruled", "🔨 <b>「 حكم القاضي 」</b>\nقال القاضي كلمته، ونُفِّذ الحكم.", "🔨 <b>「 The Judge has ruled 」</b>\nThe Judge has spoken, and the verdict is carried out."),
    ("mf_judge_ignored", "⚖️ <b>「 تجاهل القاضي الحكم 」</b>\nلم يُطرد أحد اليوم.", "⚖️ <b>「 The Judge ignored the verdict 」</b>\nNobody was expelled today."),
    ("mf_no_judge", "⚖️ <b>「 لا يوجد قاضٍ ليحكم 」</b>\nتعادل المتهمون ولا قاضي حيّ ليفصل بينهم، فلا حكم نهائي ولم يُطرد أحد اليوم.", "⚖️ <b>「 No Judge to rule 」</b>\nThe accused tied and there is no living Judge to decide between them, so there is no final verdict and nobody was expelled today."),
):
    T["ar"][_k], T["en"][_k] = _ar, _en

for _k, _ar, _en in (
    ("mf_r_poisoner", "المسمّم", "Poisoner"),
    ("mf_desc_poisoner", "🧪 أنت المسمّم، من المواطنين. مرة واحدة في اللعبة تضع سمًّا في طعام لاعب تختاره ليلًا: يُعلن الخبر اسمه، ويموت بعد ليلتين ويُكشف دوره. لا يعرف أحد أنك صاحب السم. قد يكون هدفك بريئًا فاحذر. إن متّ في الليلة نفسها يضيع سمّك.", "🧪 You're the Poisoner, on the citizens' side. Once per game you put poison in a player's food at night: the news names them, and they die after two nights with their role revealed. Nobody learns it was you. Your target may be innocent, so be careful. If you die the same night, the poison is wasted."),
    ("mf_n_poisoner", "🧪 اختر من تضع السم في طعامه (مرة واحدة، يموت بعد ليلتين ويُكشف دوره)، أو تخطَّ واحتفظ بسمّك لليلة قادمة:", "🧪 Pick whose food to poison (once; they die after two nights, role revealed), or skip and keep your poison for a later night:"),
    ("mf_confirm_poisoner", "🧪 <b>متأكد أنك تبي تضع السم في طعام {name}؟</b>\nقدرتك مرة واحدة في اللعبة، وتقتله بعد ليلتين.", "🧪 <b>Are you sure you want to poison {name}?</b>\nYou only have one use per game, and they die after two nights."),
    ("mf_po_used", "استخدمت سمّك فعلًا", "You already used your poison"),
    ("mf_poison_put", "☠️ <b>「 سمٌّ في الطعام! 」</b>\nتم وضع سم في طعام <b>{name}</b>، وسوف يموت بعد ليلتين ويكشف دوره.", "☠️ <b>「 Poison in the food! 」</b>\nPoison was put in <b>{name}</b>'s food. They will die in two nights and their role will be revealed."),
    ("mf_poison_you", "☠️ <b>سُمّ طعامك!</b>\nستموت بعد ليلتين ويُكشف دورك. أمامك يومان لتفعل ما تقدر عليه.", "☠️ <b>Your food was poisoned!</b>\nYou will die in two nights and your role will be revealed. You have two days to do what you can."),
    ("mf_poison_done", "🧪 تم وضع السم في طعام <b>{name}</b>. يموت بعد ليلتين.", "🧪 Poison was put in <b>{name}</b>'s food. They die in two nights."),
    ("mf_poison_death", "☠️ <b>「 مات بالسم! 」</b>\nسقط <b>{name}</b> ميتًا بعد أن سُمّ طعامه… وكان دوره: <b>{role}</b>.", "☠️ <b>「 Died of poison! 」</b>\n<b>{name}</b> collapsed after the poison in their food took effect… their role was <b>{role}</b>."),
):
    T["ar"][_k], T["en"][_k] = _ar, _en

for _k, _ar, _en in (
    ("mf_po_must", "🧪 بقي 7 أحياء أو أقل، لا تخطّي: اختر من تسمّمه.", "🧪 Seven or fewer players are left, no skipping: pick whom to poison."),
    ("mf_n_poisoner_last", "🧪 بقي 7 أحياء أو أقل، ولا تخطّي: اختر من تضع السم في طعامه. إن لم تختر يختار البوت عنك:", "🧪 Seven or fewer players are left, no skipping: pick whose food to poison. If you don't, the bot picks for you:"),
):
    T["ar"][_k], T["en"][_k] = _ar, _en

for _k, _ar, _en in (
    ("mf_try_btn", "🎮 جرّب البوت", "🎮 Try the bot"),
    ("mf_sub_btn", "🔔 نبّهني اذا انتهت", "🔔 Notify me when it ends"),
    ("mf_sub_ok", "🔔 تمام! بنرسل لك هنا لما تبدأ لعبة مافيا جديدة في هذا المكان.", "🔔 Done! I'll message you here when a new mafia game starts in that place."),
    ("mf_sub_new", "🎭 بدأت لعبة مافيا جديدة ({name})!\nتبي تنضم؟", "🎭 A new mafia game just started ({name})!\nWant to join?"),
    ("mf_sub_off_btn", "🔕 إيقاف التنبيه", "🔕 Stop alerts"),
    ("mf_sub_off_done", "🔕 تم إيقاف التنبيه.", "🔕 Alerts stopped."),
):
    T["ar"][_k], T["en"][_k] = _ar, _en

T["ar"]["mf_sub_ok"] = "🔔 تمام! بنرسل لك هنا مرة وحدة لما تبدأ لعبة مافيا جديدة في هذا المكان."
T["en"]["mf_sub_ok"] = "🔔 Done! I'll message you here once when a new mafia game starts in that place."

T["ar"]["mf_cursed_killer"] = "🔮 <b>「 لعنة المسحور! 」</b>\n<b>{name}</b> كان المسحور… وسحب معه <b>{killer}</b> إلى القبر! وكان من المافيا وكان القاتل!"
T["en"]["mf_cursed_killer"] = "🔮 <b>The Cursed's curse!</b>\n<b>{name}</b> was the Cursed… and dragged <b>{killer}</b> to the grave! They were mafia, and the Killer!"
T["ar"]["mf_not_player"] = "أنت لست مشاركًا في هذه اللعبة.\nتقدر تشارك في الجولة القادمة: اضغط زر «🔔 نبّهني اذا انتهت» ويوصلك تنبيه عند بدء لعبة جديدة."
T["en"]["mf_not_player"] = "You are not a player in this game.\nYou can join the next round: tap «🔔 Notify me when it ends» and you'll get an alert when a new game starts."
T["ar"]["mf_no_quit"] = "🚫 ما يمكن الانسحاب بعد بدء اللعبة.\nلو غبت يكمل البوت بالنيابة عنك: يختار لك في الليل، ويحسب صوتك على نفسك في التصويت."
T["en"]["mf_no_quit"] = "🚫 You can't leave once the game has started.\nIf you're away, the bot plays for you: it picks for you at night and your vote counts for yourself."
T["ar"]["mf_poison_death_mafia"] = "☠️ <b>「 مات بالسم! 」</b>\nسقط <b>{name}</b> ميتًا بعد أن سُمّ طعامه… وكان من المافيا، ودوره: <b>{role}</b>."
T["en"]["mf_poison_death_mafia"] = "☠️ <b>「 Died of poison! 」</b>\n<b>{name}</b> collapsed after the poison in their food took effect… they were mafia, and their role was: <b>{role}</b>."
T["ar"]["mf_judge_dm"] = "⚖️ <b>「 رجع الحكم إليك 」</b>\nتعادلت الأصوات بين المتهمين:\n{names}\n\nاحكم بينهم: اختر من يُطرد منهم، أو تجاهل فلا يُطرد أحد. إن لم تختر يُعتبر تجاهلًا."
T["en"]["mf_judge_dm"] = "⚖️ <b>「 The verdict is yours 」</b>\nThe votes tied between the accused:\n{names}\n\nRule between them: choose who is expelled, or ignore and nobody is. No choice counts as ignoring."
T["ar"]["mf_judge_ruled"] = "🔨 <b>「 حكم القاضي 」</b>\nقال القاضي كلمته: الحكم على <b>{name}</b>، ونُفِّذ."
T["en"]["mf_judge_ruled"] = "🔨 <b>「 The Judge has ruled 」</b>\nThe Judge has spoken: the verdict falls on <b>{name}</b>, and it is carried out."
T["ar"]["mf_night_comment"] = "🌙 <b>بدأت الليلة {r}…</b>\n👥 الأحياء: <b>{n}</b>\n{names}\n🎩 المافيا المتبقون: <b>{k}</b>"
T["en"]["mf_night_comment"] = "🌙 <b>Night {r} has begun…</b>\n👥 Alive: <b>{n}</b>\n{names}\n🎩 Mafia left: <b>{k}</b>"
T["ar"]["mf_journal_mafia"] = "(من المافيا 🎩)"
T["en"]["mf_journal_mafia"] = "(Mafia 🎩)"
T["ar"]["mf_sub_ok"] = "🔔 تمام! بنرسل لك هنا مرة وحدة لما تنتهي هذه اللعبة."
T["en"]["mf_sub_ok"] = "🔔 Done! I'll message you here once when this game ends."
T["ar"]["mf_sub_end"] = "🏁 انتهت لعبة المافيا. تقدر تنضم للجولة القادمة!"
T["en"]["mf_sub_end"] = "🏁 The mafia game has ended. You can join the next round!"
T["ar"]["mf_not_player"] = "أنت لست مشاركًا في هذه اللعبة.\nاضغط «🔔 نبّهني اذا انتهت» وبنرسل لك لما تنتهي."
T["en"]["mf_not_player"] = "You are not a player in this game.\nTap «🔔 Notify me when it ends» and I'll message you when it's over."
T["ar"]["btn_go_game"] = "🎮 رسالة اللعبة"
T["en"]["btn_go_game"] = "🎮 Game message"
T["ar"]["mf_last_call"] = "🚨🚨 <b>آخر دقيقة!</b> 🚨🚨\n\n⏰ <b>60 ثانية فقط</b> وتبدأ لعبة المافيا 🎭\n🔒 بعدها يُقفل الباب ولا أحد يدخل.\n\n👇 اضغط الزر الآن وانضم قبل ما تفوتك الجولة!"
T["en"]["mf_last_call"] = "🚨🚨 <b>LAST MINUTE!</b> 🚨🚨\n\n⏰ Only <b>60 seconds</b> until the mafia game starts 🎭\n🔒 After that the door locks.\n\n👇 Tap the button now and join before you miss it!"
T["ar"]["fn_type_head"] = "🧬 <b>{name}</b>\nنمط الشخصية: <b>{code}</b>"
T["en"]["fn_type_head"] = "🧬 <b>{name}</b>\nPersonality type: <b>{code}</b>"
T["ar"]["fn_no_type"] = "🧬 <b>{name}</b>\nما عرفت نمط الشخصية بعد! اضغط الزر واختبر نمطك في الخاص بدقائق."
T["en"]["fn_no_type"] = "🧬 <b>{name}</b>\nI don't know this personality type yet! Tap the button and take the test in private in a few minutes."
T["ar"]["fn_test_btn"] = "🧬 اختبر نمطك"
T["en"]["fn_test_btn"] = "🧬 Take the test"
T["ar"]["fn_retest_btn"] = "🔄 أعد اختبار نمطك"
T["en"]["fn_retest_btn"] = "🔄 Retake the test"
T["ar"]["im_title"] = "🎭 <b>تخيل</b>"
T["en"]["im_title"] = "🎭 <b>Imagine</b>"
T["ar"]["im_next"] = "🎲 سيناريو آخر"
T["en"]["im_next"] = "🎲 Another scenario"

T["ar"]["mf_custom_btn"] = "🎛 تخصيص"
T["en"]["mf_custom_btn"] = "🎛 Customize"
T["ar"]["mf_times_btn"] = "⏱ تخصيص الوقت"
T["en"]["mf_times_btn"] = "⏱ Customize timing"
T["ar"]["mf_cfg_post_head"] = "🎮 بدأت اللعبة في القناة، والنقاش في تعليقات المنشور 👇"
T["en"]["mf_cfg_post_head"] = "🎮 The game started in the channel; discussion is in the post's comments 👇"
T["ar"]["mf_change_post_btn"] = "✏️ تغيير المنشور"
T["en"]["mf_change_post_btn"] = "✏️ Change post"
T["ar"]["mf_post_changed"] = "✅ تم تغيير مكان النقاش إلى المنشور الجديد."
T["en"]["mf_post_changed"] = "✅ Discussion moved to the new post."
T["ar"]["mf_cfg_started"] = "🎮 بدأت اللعبة في القناة،"
T["en"]["mf_cfg_started"] = "🎮 The game has started in the channel,"
T["ar"]["mf_cfg_note"] = "⚙️ يمكنك ضبط أي إعدادات للعبة من هنا قبل أن تبدأ"
T["en"]["mf_cfg_note"] = "⚙️ You can adjust any game settings here before you start"
T["ar"]["mf_back_cfg"] = "↩️ رجوع للإعدادات"
T["en"]["mf_back_cfg"] = "↩️ Back to settings"
T["ar"]["g_need_group"] = "👥 <b>{game}</b> تحتاج قروب\n\nتُلعب مع أصدقائك داخل مجموعة تيليجرام.\n1️⃣ اضغط الزر واختر مجموعتك (يُضاف البوت إليها)\n2️⃣ اكتب <b>/play</b> في المجموعة واختر اللعبة"
T["en"]["g_need_group"] = "👥 <b>{game}</b> needs a group\n\nIt's played with your friends inside a Telegram group.\n1️⃣ Tap the button and pick your group (the bot gets added)\n2️⃣ Type <b>/play</b> in the group and pick the game"
T["ar"]["mf_leave_yes"] = "✅ نعم، انسحب"
T["en"]["mf_leave_yes"] = "✅ Yes, leave"
T["ar"]["mf_leave_no"] = "↩️ تراجع"
T["en"]["mf_leave_no"] = "↩️ Cancel"
T["ar"]["mf_last_list"] = "👥 <b>المنضمون حتى الآن ({n}):</b>"
T["en"]["mf_last_list"] = "👥 <b>Joined so far ({n}):</b>"
T["ar"]["mf_force_btn"] = "🎯 تحديد الأدوار (للمالك)"
T["en"]["mf_force_btn"] = "🎯 Assign roles (owner)"
T["ar"]["mf_force_title"] = "🎯 <b>تحديد الأدوار</b>\nالمنضمون الآن: <b>{n}</b>\nهذه الأدوار المهمة في هذا العدد. اختر دورًا ثم اللاعب الذي تريده فيه، وباقي الأدوار تتوزع عشوائيًا على البقية (ولا يُختار أحد كمواطن)."
T["en"]["mf_force_title"] = "🎯 <b>Assign roles</b>\nJoined now: <b>{n}</b>\nThese are the key roles for this size. Pick a role then the player; the rest are random (nobody is assigned as a citizen)."
T["ar"]["mf_force_pick"] = "اختر اللاعب لدور {role}:"
T["en"]["mf_force_pick"] = "Pick the player for {role}:"
T["ar"]["mf_force_clear"] = "🗑 إزالة"
T["en"]["mf_force_clear"] = "🗑 Clear"
T["ar"]["mf_force_close"] = "✖️ إغلاق"
T["en"]["mf_force_close"] = "✖️ Close"
T["ar"]["mf_kick_btn"] = "🚪 طرد لاعب"
T["en"]["mf_kick_btn"] = "🚪 Kick a player"
T["ar"]["mf_kick_warn"] = "🚪 <b>طرد لاعب</b>\n\n⚠️ لا تستخدم هذا الزر إلا لسبب، مثل شخص غشّ أو أفسد اللعبة.\n\nاختر اللاعب الذي تريد طرده:"
T["en"]["mf_kick_warn"] = "🚪 <b>Kick a player</b>\n\n⚠️ Only use this for a real reason, e.g. someone cheated or ruined the game.\n\nPick the player to kick:"
T["ar"]["mf_kick_ask"] = "✍️ اكتب <b>سبب</b> طرد <b>{name}</b> (رسالة قصيرة، حتى 120 حرفًا). سيُنشر السبب للجميع."
T["en"]["mf_kick_ask"] = "✍️ Type the <b>reason</b> for kicking <b>{name}</b> (short, up to 120 chars). It will be shown to everyone."
T["ar"]["mf_kick_bad_reason"] = "اكتب السبب نصًا قصيرًا (حتى 120 حرفًا)."
T["en"]["mf_kick_bad_reason"] = "Send the reason as short text (up to 120 chars)."
T["ar"]["mf_kicked"] = "🚪 <b>تم طرد {name} من اللعبة</b> عن طريق مضيف اللعبة.\n📝 السبب: {reason}"
T["en"]["mf_kicked"] = "🚪 <b>{name} was kicked from the game</b> by the game host.\n📝 Reason: {reason}"
T["ar"]["mf_host_panel"] = "🎮 <b>بدأت اللعبة!</b>\n\n🛠 <b>أدوات المضيف</b>\n🚨 <b>زر الطرد للحالات الطارئة فقط</b> (غش أو إفساد اللعبة). لا تستخدمه لأي سبب آخر: سيُعلَن اسم المطرود وسببه للجميع."
T["en"]["mf_host_panel"] = "🎮 <b>The game has started!</b>\n\n🛠 <b>Host tools</b>\n🚨 <b>The kick button is for emergencies only</b> (cheating or ruining the game). Don't use it for anything else: the kicked player and the reason are announced to everyone."
T["ar"]["mf_kick_warn"] = "🚨 <b>طرد لاعب — للحالات الطارئة فقط</b>\n\n⚠️ لا تستخدم هذا الزر إلا لسبب جدّي، مثل شخص غشّ أو أفسد اللعبة. الطرد نهائي، ويُعلَن اسم المطرود وسببه للجميع.\n\nاختر اللاعب الذي تريد طرده:"
T["en"]["mf_kick_warn"] = "🚨 <b>Kick a player — emergencies only</b>\n\n⚠️ Only use this for a serious reason, e.g. someone cheated or ruined the game. It is final, and the name and reason are announced to everyone.\n\nPick the player to kick:"

T["ar"]["mf_help_long"] = (
"🎌 <b>المافيا · شرح بسيط</b>\n━━━━━━━━━━━━━━━━\n"
"🎯 <b>الفكرة</b>\n"
"فيه مافيا (قتلة) مخفيين بين اللاعبين.\n"
"• المواطنون يفوزون إذا طردوا كل المافيا.\n"
"• المافيا تفوز إذا صار عددها مثل عدد الباقين.\n\n"
"🔁 <b>كيف تمشي اللعبة</b>\n"
"🌙 <b>الليل:</b> كل واحد عنده دور يضغط زر في الخاص (المافيا تختار ضحية).\n"
"🌅 <b>الصباح:</b> البوت يعلن من مات.\n"
"☀️ <b>النهار:</b> ناقشوا، ثم صوّتوا على من تشكّون فيه. الأكثر أصواتًا يُطرد، والتعادل = ما أحد يطرد.\n"
"وتتكرر الجولات حتى يفوز فريق.\n\n"
"🎭 <b>الأدوار</b>\n"
"🔪 <b>القاتل:</b> يقتل واحدًا كل ليلة مع فريقه.\n"
"🤐 <b>المُسكِت:</b> من المافيا، يمنع لاعبًا من الكتابة والتصويت طوال النهار.\n"
"👔 <b>زعيم المافيا:</b> من المافيا، ويظهر للمحقق كمواطن.\n"
"🩺 <b>الطبيب:</b> يحمي لاعبًا من القتل كل ليلة.\n"
"🔍 <b>المحقق:</b> يعرف هل لاعب من المافيا أو لا.\n"
"📰 <b>الصحفي:</b> مرة واحدة يكشف دور لاعب للجميع.\n"
"🔮 <b>المسحور:</b> إذا قتلته المافيا ينكشف القاتل.\n"
"🎖 <b>العمدة:</b> صوته يُحسب مرتين بعد ما يكشف نفسه.\n"
"🎯 <b>القناص:</b> رصاصتان: يقتل بهما من يشك فيه، وإذا أخطأ ومات بريء يموت معه.\n"
"🃏 <b>المجنون:</b> إذا طردوه بالتصويت يسحب معه لاعبًا.\n"
"👥 <b>المواطن:</b> بدون قدرة، سلاحه النقاش والتصويت.\n\n"
"⚙️ المضيف يقدر يغيّر الأدوار والأوقات من إعداداته.\n"
"━━━━━━━━━━━━━━━━\n"
"<i>الأدوار سرّية، لا تكشف دورك!</i>")

T["en"]["mf_help_long"] = (
"🎌 <b>Mafia · Quick guide</b>\n━━━━━━━━━━━━━━━━\n"
"🎯 <b>The idea</b>\n"
"Some players are secretly mafia (killers).\n"
"• Citizens win by voting out all the mafia.\n"
"• Mafia win when they equal everyone else.\n\n"
"🔁 <b>How a round goes</b>\n"
"🌙 <b>Night:</b> everyone with a role taps a button in private (mafia pick a victim).\n"
"🌅 <b>Morning:</b> the bot announces who died.\n"
"☀️ <b>Day:</b> discuss, then vote on who you suspect. Most votes is out; a tie = nobody.\n"
"Rounds repeat until a team wins.\n\n"
"🎭 <b>Roles</b>\n"
"🔪 <b>Killer:</b> kills one player each night with the team.\n"
"🤐 <b>Silencer:</b> mafia; stops a player from writing and voting for the day.\n"
"👔 <b>Mafia Boss:</b> mafia; looks like a citizen to the Detective.\n"
"🩺 <b>Doctor:</b> protects a player from being killed each night.\n"
"🔍 <b>Detective:</b> learns whether a player is mafia.\n"
"📰 <b>Journalist:</b> once, reveals a player's role to everyone.\n"
"🔮 <b>Cursed:</b> if the mafia kills them, the killer is exposed.\n"
"🎖 <b>Mayor:</b> vote counts twice after revealing.\n"
"🎯 <b>Sniper:</b> two bullets; if they hit an innocent, both die.\n"
"🃏 <b>Joker:</b> if voted out, takes a player with them.\n"
"👥 <b>Citizen:</b> no power; discussion and voting.\n\n"
"⚙️ The host can change roles and timings in settings.\n"
"━━━━━━━━━━━━━━━━\n"
"<i>Roles are secret, don't reveal yours!</i>")
T["ar"]["mf_seer_team"] = "📢 <b>إعلان لجميع المافيا</b>\n🧿 العرّاف كشف <b>{name}</b> وكان دوره: <b>{role}</b>"
T["en"]["mf_seer_team"] = "📢 <b>Announcement to all mafia</b>\n🧿 The Seer revealed <b>{name}</b> and their role was: <b>{role}</b>"
T["ar"]["mf_team_kill"] = "🔪 القاتل <b>{name}</b> اختار أن يقتل <b>{target}</b>."
T["en"]["mf_team_kill"] = "🔪 The killer <b>{name}</b> chose to kill <b>{target}</b>."
T["ar"]["mf_team_silence"] = "🤐 المُسكِت <b>{name}</b> اختار أن يسكّت <b>{target}</b>."
T["en"]["mf_team_silence"] = "🤐 The Silencer <b>{name}</b> chose to silence <b>{target}</b>."
T["ar"].update({"gm_tf": "✅❌ صح أم غلط", "gm_ord": "📅 رتّب بالسنة", "gm_char": "🕵️ خمّن الشخصية", "gm_quote": "💬 خمّن بالاقتباس",
                "gm_rps": "✊ حجرة ورقة مقص", "gm_h_duo": "─── ⚔️ ألعاب ثنائية ───", "gm_h_grp": "─── 👥 ألعاب القروبات ───",
                "gpk_mafia_s": "🎩 المافيا"})
T["en"].update({"gm_tf": "✅❌ True or false", "gm_ord": "📅 Order by year", "gm_char": "🕵️ Guess the character", "gm_quote": "💬 Guess by quote",
                "gm_rps": "✊ Rock Paper Scissors", "gm_h_duo": "─── ⚔️ Two players ───", "gm_h_grp": "─── 👥 Group games ───",
                "gpk_mafia_s": "🎩 Mafia"})
T["ar"]["chan_hint"] = "📢 جديد الأنمي في قناتنا @{ch}"
T["en"]["chan_hint"] = "📢 Latest anime news on our channel @{ch}"
T["ar"].update({
    "on_set_title": "🔔 <b>إشعارات الألعاب</b>\nاختر ما تريد أن يصلك: بدء طابور لعبة أونلاين، أو بدء لعبة في قناتنا الرئيسية.",
    "on_set_master": "الإشعارات: ", "on_set_on": "✅ شغّالة", "on_set_off": "🔕 مقفلة",
    "on_set_games": "─── 🎮 الألعاب التي تنبّهني ───", "on_set_channel": "ألعاب القناة الرئيسية",
    "on_ch_open": "📢 بدأت لعبة <b>{game}</b> في قناتنا الآن، تحب تنضم؟", "on_ch_join": "▶️ ادخل اللعبة"})
T["en"].update({
    "on_set_title": "🔔 <b>Game alerts</b>\nPick what you want to hear about: an online game queue opening, or a game starting in our main channel.",
    "on_set_master": "Alerts: ", "on_set_on": "✅ on", "on_set_off": "🔕 off",
    "on_set_games": "─── 🎮 Games I want alerts for ───", "on_set_channel": "Main channel games",
    "on_ch_open": "📢 A <b>{game}</b> game just started in our channel. Want to join?", "on_ch_join": "▶️ Join the game"})
T["ar"].update({
    "ov_title": "🕵️ <b>أدوار اللاعبين</b>\n👥 العدد: <b>{n}</b> · ✅ أحياء: <b>{a}</b> · ☠️ أموات: <b>{d}</b>",
    "ov_town": "🏘 <b>فريق المواطنين</b> ({a}/{n} حيّ)", "ov_mafia": "🎩 <b>فريق المافيا</b> ({a}/{n} حيّ)",
    "ov_refresh": "🔄 تحديث"})
T["en"].update({
    "ov_title": "🕵️ <b>Players' roles</b>\n👥 Total: <b>{n}</b> · ✅ alive: <b>{a}</b> · ☠️ dead: <b>{d}</b>",
    "ov_town": "🏘 <b>Town team</b> ({a}/{n} alive)", "ov_mafia": "🎩 <b>Mafia team</b> ({a}/{n} alive)",
    "ov_refresh": "🔄 Refresh"})
T["ar"]["fn_persona_wait"] = "⏳ تقدر تكتب «نمطي» بعد {m} دقيقة."
T["en"]["fn_persona_wait"] = "⏳ You can use «my type» again in {m} min."
T["ar"]["fn_gt_none"] = "ما فيه أحد من هذا القروب أجرى اختبار النمط بعد. اكتبوا «شخصيتي» أو افتحوا الاختبار من الزر."
T["en"]["fn_gt_none"] = "Nobody here has taken the personality test yet."
T["ar"]["fn_gt_head"] = "🧬 <b>أنماط القروب</b> ({n} أجروا الاختبار)"
T["en"]["fn_gt_head"] = "🧬 <b>Group types</b> ({n} took the test)"
T["ar"]["fn_gt_top"] = "🏆 الأكثر انتشارًا: <b>{code}</b>"
T["en"]["fn_gt_top"] = "🏆 Most common: <b>{code}</b>"
T["ar"]["mf_team_vote"] = "🗳 <b>{voter}</b> (من المافيا) صوّت على: <b>{target}</b>"
T["en"]["mf_team_vote"] = "🗳 <b>{voter}</b> (mafia) voted for: <b>{target}</b>"
T["ar"]["mf_team_vote_changed"] = "🔄 <b>{voter}</b> (من المافيا) غيّر صوته إلى: <b>{target}</b>"
T["en"]["mf_team_vote_changed"] = "🔄 <b>{voter}</b> (mafia) changed the vote to: <b>{target}</b>"
T["ar"]["mf_mafia_media"] = "{icon} <b>{role}</b> — <b>{name}</b> أرسل:"
T["en"]["mf_mafia_media"] = "{icon} <b>{role}</b> — <b>{name}</b> sent:"
T["ar"].update({
    "ga_head": "💬 <b>تفاعل القروب</b> — {title}", "ga_none": "ما فيه رسائل مسجّلة لهذي الفترة بعد.",
    "ga_t": "الكلي", "ga_w": "هذا الأسبوع", "ga_m": "هذا الشهر ({a})", "ga_l": "الشهر الماضي ({a})",
    "ga_b_t": "الكلي", "ga_b_w": "الأسبوع", "ga_b_m": "الشهر", "ga_b_l": "الشهر الماضي"})
T["en"].update({
    "ga_head": "💬 <b>Group activity</b> — {title}", "ga_none": "No messages recorded for this period yet.",
    "ga_t": "All time", "ga_w": "This week", "ga_m": "This month ({a})", "ga_l": "Last month ({a})",
    "ga_b_t": "All time", "ga_b_w": "Week", "ga_b_m": "Month", "ga_b_l": "Last month"})
T["ar"]["fn_pair_how"] = "💞 رد على رسالة شخص بكلمة «توافق» وأعرض لك نسبة توافق نمطيكما."
T["en"]["fn_pair_how"] = "💞 Reply to someone's message with «match» to see how your types fit."
T["ar"]["fn_pair_missing"] = "🧬 <b>{name}</b> ما أجرى اختبار النمط بعد، فما أقدر أحسب التوافق. اضغط الزر وسوّه بدقائق."
T["en"]["fn_pair_missing"] = "🧬 <b>{name}</b> hasn't taken the personality test yet, so I can't compute the match."
T["ar"]["fn_pair_wait"] = "⏳ انتظر دقيقة قبل ما تحسب توافقًا ثانيًا."
T["en"]["fn_pair_wait"] = "⏳ Wait a minute before checking another match."
T["ar"]["mf_del_done"] = "🗑 حُذفت رسالتك من عند زملائك."
T["en"]["mf_del_done"] = "🗑 Your message was deleted for your teammates."
T["ar"].update({"rv_total": "👥 عدد اللاعبين: <b>{n}</b>", "rv_town": "🏘 <b>فريق المواطنين</b> ({n})", "rv_mafia": "🎩 <b>فريق المافيا</b> ({n})"})
T["en"].update({"rv_total": "👥 Players: <b>{n}</b>", "rv_town": "🏘 <b>Town team</b> ({n})", "rv_mafia": "🎩 <b>Mafia team</b> ({n})"})
T["ar"].update({"rv_total": "👥 عدد اللاعبين: <b>{n}</b> · 💚 أحياء: <b>{a}</b> · ☠️ أموات: <b>{d}</b>",
    "rv_town": "🏘 <b>فريق المواطنين</b> ({n}) — 💚 {a} · ☠️ {d}", "rv_mafia": "🎩 <b>فريق المافيا</b> ({n}) — 💚 {a} · ☠️ {d}"})
T["en"].update({"rv_total": "👥 Players: <b>{n}</b> · 💚 alive: <b>{a}</b> · ☠️ dead: <b>{d}</b>",
    "rv_town": "🏘 <b>Town team</b> ({n}) — 💚 {a} · ☠️ {d}", "rv_mafia": "🎩 <b>Mafia team</b> ({n}) — 💚 {a} · ☠️ {d}"})
T["ar"].update({
    "mf_auto_kill": "🤖 <b>{name}</b> لم يختر، فاختار البوت بالنيابة عنه قتل <b>{target}</b>.",
    "mf_auto_silence": "🤖 المُسكِت <b>{name}</b> لم يختر، فاختار البوت بالنيابة عنه تسكيت <b>{target}</b>.",
    "mf_auto_seer": "🤖 العرّاف <b>{name}</b> لم يختر، فاختار البوت بالنيابة عنه كشف <b>{target}</b>.",
    "mf_auto_vote": "🤖 <b>{name}</b> لم يصوّت، فسجّل البوت صوته على نفسه بالنيابة."})
T["en"].update({
    "mf_auto_kill": "🤖 <b>{name}</b> did not pick, so the bot picked <b>{target}</b> to kill on their behalf.",
    "mf_auto_silence": "🤖 The Silencer <b>{name}</b> did not pick, so the bot silenced <b>{target}</b> on their behalf.",
    "mf_auto_seer": "🤖 The Seer <b>{name}</b> did not pick, so the bot checked <b>{target}</b> on their behalf.",
    "mf_auto_vote": "🤖 <b>{name}</b> did not vote, so the bot counted their vote on themselves."})
