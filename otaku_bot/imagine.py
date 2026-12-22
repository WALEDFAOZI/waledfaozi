"""سيناريوهات «تخيل»: قوالب × شخصيات × أماكن/مسابقات/مواضيع + سيناريوهات مكتوبة بالكامل (آلاف التوليفات).

القوالب عمدًا بلا أفعال تتأثر بجنس الشخصية (الشخصية دائمًا مفعول به أو بعد «مع/ضد»)، فتصحّ لكل الشخصيات.
"""
from __future__ import annotations

import random

CHARS = [
    ("ناروتو", "Naruto"), ("لوفي", "Luffy"), ("غوكو", "Goku"), ("ليفاي", "Levi"), ("إيرين", "Eren"),
    ("ميكاسا", "Mikasa"), ("ساسكي", "Sasuke"), ("كاكاشي", "Kakashi"), ("ليلوش", "Lelouch"), ("إل", "L"),
    ("لايت", "Light"), ("غون", "Gon"), ("كيلوا", "Killua"), ("تانجيرو", "Tanjiro"), ("زينيتسو", "Zenitsu"),
    ("غوجو", "Gojo"), ("إيتادوري", "Itadori"), ("ديكو", "Deku"), ("باكوغو", "Bakugo"), ("توتورو", "Totoro"),
    ("هاول", "Howl"), ("سبايك", "Spike"), ("ساكورا", "Sakura"), ("نامي", "Nami"), ("زورو", "Zoro"),
    ("سانجي", "Sanji"), ("تشوبر", "Chopper"), ("بيكاتشو", "Pikachu"), ("دورايمون", "Doraemon"), ("كونان", "Conan"),
    ("إدوارد إلريك", "Edward Elric"), ("أنيا", "Anya"), ("لويد", "Loid"), ("سايتاما", "Saitama"), ("ريمورو", "Rimuru"),
    ("هيناتا", "Hinata"), ("كيكي", "Kiki"), ("سوسكي", "Sosuke"), ("ميغومي", "Megumi"), ("أرمين", "Armin"),
]
PLACES = [
    ("في مصعد معطّل", "in a broken elevator"), ("على جزيرة معزولة", "on a deserted island"),
    ("في المدرسة ليلًا", "at school at night"), ("في صحراء بلا ماء", "in a desert with no water"),
    ("في مطعم مزدحم", "in a crowded restaurant"), ("في طائرة تتأخر ساعات", "on a plane delayed for hours"),
    ("في مكتبة مغلقة", "in a locked library"), ("في غابة مظلمة", "in a dark forest"),
    ("في قطار يسير بلا توقف", "on a train that never stops"), ("في مدينة ألعاب فارغة", "in an empty amusement park"),
    ("في قصر قديم", "in an old mansion"), ("في سوق شعبي", "in a busy street market"),
    ("على قمة جبل", "on top of a mountain"), ("في مركز تسوق ليلًا", "in a mall at night"),
    ("في بيت بلا كهرباء", "in a house with no electricity"), ("في مخيم وسط العاصفة", "in a camp during a storm"),
    ("في سفينة تائهة", "on a lost ship"), ("في غرفة لا تُفتح", "in a room that won't open"),
]
CONTESTS = [
    ("في مسابقة طبخ", "in a cooking contest"), ("في سباق ركض", "in a running race"),
    ("في لعبة شطرنج", "in a chess match"), ("في مبارزة غناء", "in a singing battle"),
    ("في اختبار رياضيات", "in a math exam"), ("في لعبة ورق", "in a card game"),
    ("في ماراثون", "in a marathon"), ("في مسابقة رسم", "in a drawing contest"),
    ("في لعبة غميضة", "in a game of hide and seek"), ("في تحدّي من يصمت أطول", "in a who-stays-silent-longest challenge"),
    ("في مسابقة أكل", "in an eating contest"), ("في لعبة أسئلة وأجوبة", "in a quiz game"),
]
DESTS = [
    ("جزيرة مجهولة", "an unknown island"), ("مدينة مهجورة", "an abandoned city"),
    ("الفضاء", "outer space"), ("عالم الأحلام", "the dream world"), ("أقصى الشمال", "the far north"),
    ("بلد لا تعرف لغته", "a country whose language you don't speak"), ("الماضي", "the past"), ("المستقبل", "the future"),
    ("قرية في الجبال", "a village in the mountains"),
]
SUBJECTS = [
    ("الرياضيات", "math"), ("اللغة العربية", "Arabic"), ("الطبخ", "cooking"), ("قيادة السيارة", "driving"),
    ("التصوير", "photography"), ("اللغة الإنجليزية", "English"), ("الأدب", "literature"), ("الإسعافات الأولية", "first aid"),
    ("إدارة المال", "money management"), ("الصبر", "patience"),
]
TOPICS = [
    ("الحب", "love"), ("الدراسة", "studying"), ("المال", "money"), ("الصداقة", "friendship"),
    ("اختيار الوظيفة", "choosing a career"), ("ترتيب الوقت", "time management"), ("السفر", "travel"),
    ("مواجهة الخوف", "facing fear"), ("النوم المبكر", "sleeping early"), ("الصحة", "health"),
]
DAYS = [("3", "3"), ("5", "5"), ("7", "7"), ("10", "10")]

FRAMES = [
    ("تخيل إنك عالق {p} مع {c}. وش أول شي تسويه؟", "Imagine you're stuck {p} with {c}. What's the first thing you do?"),
    ("تخيل إنك تتحدى {c} {g}. تفوز ولا تخسر؟ وليش؟", "Imagine you challenge {c} {g}. Do you win or lose, and why?"),
    ("لو تعيش {n} أيام في بيت واحد مع {c}، وش أكثر شي يضايقك وش أكثر شي يعجبك؟",
     "If you lived {n} days in the same house as {c}, what would annoy you most and what would you like most?"),
    ("لو تقدر تتبادل مكانك مع {c} ليوم كامل، وش أول شي تسويه؟", "If you could swap places with {c} for a whole day, what's the first thing you'd do?"),
    ("تخيل إنك تدرّس {c} {s}. وش تتوقع يصير في الحصة؟", "Imagine you're teaching {c} {s}. What do you expect to happen in class?"),
    ("لو تنصح {c} بنصيحة وحدة عن {t}، وش تكون؟", "If you could give {c} one piece of advice about {t}, what would it be?"),
    ("تخيل إنك تسافر مع {c} إلى {d}. مين فيكم يضيّع الطريق؟", "Imagine you travel with {c} to {d}. Who gets lost first?"),
    ("لو تختار {c} شريكًا لك {g}، تضمن الفوز ولا تخاطر؟", "If you pick {c} as your partner {g}, is the win guaranteed or risky?"),
    ("تخيل رسالة وصلتك الحين من {c}. وش تتوقع مكتوب فيها؟", "Imagine a message just reached you from {c}. What do you think it says?"),
    ("لو تقابل {c} {p} ويطلب منك خدمة وحدة، وش تتوقع تكون؟", "If you met {c} {p} and got asked for one favor, what do you think it would be?"),
    ("تخيل إنك تطبخ عشاء لـ {c}. وش تطبخ، وش ردة فعله؟", "Imagine you cook dinner for {c}. What do you make, and how do they react?"),
    ("لو لازم تحمي {c} من خطر واحد، وش الخطر اللي تتوقعه؟", "If you had to protect {c} from one danger, what danger would you expect?"),
    ("تخيل إنك مدير {c} في العمل لمدة أسبوع. وش أكبر مشكلة تواجهك؟", "Imagine you're {c}'s boss at work for a week. What's the biggest problem you face?"),
    ("لو تكتب لـ {c} رسالة اعتذار عن شي ما سويته، وش تكتب؟", "If you wrote {c} an apology for something you didn't do, what would you write?"),
    ("تخيل إنك مع {c} في رحلة {d}. مين يختار الطريق، ومين يتذمر أكثر؟", "Imagine you're on a trip to {d} with {c}. Who picks the route and who complains more?"),
    ("لو يصير {c} زميلك في الفصل، وش أول موقف مضحك تتوقعه؟", "If {c} became your classmate, what's the first funny moment you'd expect?"),
]

HAND = [
    ("تخيل إنك صحيت ولقيت نفسك داخل أنمي بدون قوى خارقة. أي أنمي تتمنى يكون، وكيف تنجو؟",
     "Imagine you wake up inside an anime with no superpowers. Which anime would you wish for, and how do you survive?"),
    ("لو يصير عندك قوة وحدة فقط من أنمي، أي قوة تختار وليش؟", "If you could have just one power from any anime, which would you choose and why?"),
    ("تخيل إن كل الأنمي اختفى من العالم غدًا. وش أول شي تسويه؟", "Imagine every anime vanished from the world tomorrow. What's the first thing you do?"),
    ("لو لازم تعيش في مدرسة أنمي ليوم واحد، أي مدرسة تختار؟", "If you had to live one day at an anime school, which would you pick?"),
    ("تخيل إنك المنتج الوحيد لموسم جديد من أنمي ملغي. أي أنمي تنقذ؟", "Imagine you're the only producer who can save a cancelled anime. Which one do you rescue?"),
    ("لو تقدر تغيّر نهاية أنمي واحد، أي أنمي وأي نهاية؟", "If you could change the ending of one anime, which anime and what ending?"),
    ("تخيل إنك رئيس دولة من عالم أنمي. وش أول قرار تتخذه؟", "Imagine you're the president of a country from an anime world. What's your first decision?"),
    ("لو يطلعون لك نسخة أنمي من حياتك، وش اسمها ومين يكون البطل الصديق؟", "If your life got an anime adaptation, what would it be called and who'd be your sidekick?"),
    ("تخيل إنك تقدر تسأل شخصية أنمي سؤالًا واحدًا بصدق تام. مين تسأل وش تسأل؟", "Imagine you can ask any anime character one question and get an honest answer. Who and what?"),
    ("لو تعيش في أنمي رياضة، أي رياضة تبغى تكون فيها بطل؟", "If you lived in a sports anime, which sport would you want to be champion in?"),
    ("تخيل إنك تفتح محل في عالم أنمي. وش نوع المحل وكيف تسميه؟", "Imagine you open a shop in an anime world. What kind of shop and what's its name?"),
    ("لو تُعطى تذكرة لحضور حدث واحد في أي أنمي، أي حدث تختار؟", "If you were given a ticket to one event in any anime, which event would you pick?"),
    ("تخيل إنك صوت الراوي في أنمي حياتك. وش أول جملة تقولها؟", "Imagine you're the narrator of the anime of your life. What's your opening line?"),
    ("لو تسوي فريق من 3 شخصيات أنمي لمهمة صعبة، مين تختار؟", "If you formed a team of 3 anime characters for a hard mission, who would you pick?"),
    ("تخيل إنك مدرّب فريق من شخصيات أنمي ضد بطولة العالم. مين تضم؟", "Imagine you coach a team of anime characters against the world championship. Who do you pick?"),
    ("لو يقدرون شخصيات أنمي يدخلون شقتك لدقيقة، وش تخفي أول؟", "If anime characters could walk into your room for a minute, what would you hide first?"),
    ("تخيل إنك بطل قصة حب مدرسية في أنمي. وش أكثر موقف محرج تتوقع يصير لك؟", "Imagine you're the lead in a school romance anime. What's the most embarrassing moment you'd expect?"),
    ("لو يصير اسم سلاحك المميز مثل أنميات الأكشن، وش يكون اسمه؟", "If your signature weapon had an action-anime name, what would it be?"),
    ("تخيل إنك شرير في أنمي. وش خطتك الشريرة، وكم تفشل فيها؟", "Imagine you're an anime villain. What's your evil plan and how badly does it fail?"),
    ("لو تقدر تسافر لأي حلقة في أي أنمي، أي حلقة تختار تشوفها حيّة؟", "If you could travel to any episode of any anime, which would you watch live?"),
    ("تخيل إنك تعلّق بالصوت على معركة مشهورة. أي معركة تختار؟", "Imagine you're commentating on a famous fight. Which fight do you pick?"),
    ("لو لازم تختار أنمي واحد تشوفه بقية حياتك، أي أنمي؟", "If you had to pick one anime to watch for the rest of your life, which?"),
    ("تخيل إنك تعيش في حلقة «فلر» مملة. وش تسوي عشان تجعلها حماسية؟", "Imagine you're stuck in a boring filler episode. What do you do to make it exciting?"),
    ("لو تُعطى ميزانية لإنتاج فيلم أنمي من فكرتك، وش القصة باختصار؟", "If you had a budget to make an anime film from your idea, what's the story in one line?"),
    ("تخيل إن كل شخصية في أنمي تعرف إنها في أنمي. وش أول شي تسويه؟", "Imagine every character in an anime knew they were in an anime. What's the first thing they'd do?"),
    ("لو تقدر تعطي شخصية أنمي يوم إجازة كامل، مين تعطيه وش تبغاه يسوي؟", "If you could give an anime character a full day off, who and what would you want them to do?"),
    ("تخيل إنك تطلب من أبطال الأنمي يشاركون في مسابقة مواهب. مين يفوز؟", "Imagine anime heroes join a talent show. Who wins?"),
    ("لو يبنون لك تمثالًا في أنمي، على ماذا يكون الإنجاز المكتوب فيه؟", "If an anime built you a statue, what achievement would be written on it?"),
    ("تخيل إنك تصير الصديق المقرّب لأقوى شخصية. وش أصعب شي في هالصداقة؟", "Imagine you become best friends with the strongest character. What's the hardest part of that friendship?"),
    ("لو تُجمع كل شخصياتك المفضلة في بيت واحد، مين يطلع أول واحد منه؟", "If all your favorite characters lived in one house, who'd move out first?"),
    ("تخيل إنك تقدر تعيّن اسمًا جديدًا لأي أنمي. أي أنمي وش اسمه الجديد؟", "Imagine you can rename any anime. Which anime and what new name?"),
    ("لو يصير عندك حيوان أليف من أنمي، أي حيوان وكيف تسميه؟", "If you had a pet from an anime, which one and what would you name it?"),
    ("تخيل إنك تدخل مطعمًا مشهورًا في أنمي. وش الطبق اللي تطلبه؟", "Imagine you walk into a famous restaurant from an anime. What dish do you order?"),
    ("لو لازم تهرب من وحش في أنمي، أي أنمي تختار أقل خطرًا؟", "If you had to escape a monster in an anime, which anime would be the least dangerous?"),
    ("تخيل إنك تعلّم شخصية أنمي كيف تستخدم تيليجرام. وش أول درس؟", "Imagine you teach an anime character how to use Telegram. What's the first lesson?"),
    ("لو شخصية أنمي دخلت مجموعتك في تيليجرام، وش أول رسالة ترسلها؟", "If an anime character joined your Telegram group, what's their first message?"),
    ("تخيل إنك تقدر تختار أغنية افتتاحية لحياتك. وش اسمها ومين المغني؟", "Imagine you can choose an opening song for your life. What is it and who sings?"),
    ("لو يعطونك إجازة أسبوع داخل عالم أنمي، أي عالم تختار؟", "If you got a week's vacation inside an anime world, which would you choose?"),
    ("تخيل إنك صرت معلّم البطل في أنمي. وش أول تمرين تعطيه؟", "Imagine you become the hero's mentor in an anime. What's the first exercise you give?"),
    ("لو لازم تختار بين السرعة الخارقة أو القوة الخارقة بأنمي، وش تختار؟", "If you had to choose between super speed or super strength, which one?"),
    ("تخيل إنك تقدر تتحدث مع حيوان في أنمي. أي حيوان وش تسأله؟", "Imagine you can talk to an animal from an anime. Which one and what do you ask?"),
    ("لو تُعطى ميزة واحدة تظهر في كل أنمي تشوفه، وش تكون؟", "If you got one trait that shows up in every anime you watch, what would it be?"),
    ("تخيل إن الحلقة القادمة من أنمي تحبه تنزل الليلة. وش تسوي عشان تنتظر؟", "Imagine the next episode of your favorite anime drops tonight. What do you do while waiting?"),
    ("لو تُحكم محكمة أنمي، أي شخصية تحكم عليها بالسجن وليش؟", "If you ran an anime court, which character would you sentence and why?"),
    ("تخيل إنك تقدر تدمج أنميين في أنمي واحد. أيهما وش اسمه؟", "Imagine you can merge two animes into one. Which two and what's it called?"),
    ("لو لازم تعيش حياة الشخصية الثانوية الأكثر تهميشًا، مين تختار؟", "If you had to live the life of the most overlooked side character, who would you pick?"),
    ("تخيل إنك تكتب ملخّص أنمي في سطر واحد بدون حرق. اكتب لنا ملخص أنمي تحبه!", "Imagine you write a one-line, spoiler-free summary of an anime. Write one for an anime you love!"),
    ("لو تقدر تمنع موت شخصية واحدة في كل الأنمي، مين تنقذ؟", "If you could prevent one character's death in all of anime, who would you save?"),
    ("تخيل إنك تسوي حفلة لشخصيات أنمي. مين تدعو ومين ما تدعو؟", "Imagine you throw a party for anime characters. Who do you invite and who don't you?"),
    ("لو يقدر أنمي يتحول لواقع ليوم واحد، أي أنمي تختار؟", "If one anime could become real for a day, which would you pick?"),
    ("تخيل إنك المدرب الأخير لفريق الأنمي المفضل لك. وش أول قرار تتخذه؟", "Imagine you're the final coach of your favorite anime team. What's your first decision?"),
]

HAND += [
    ('تخيل إنك صرت شرير في أنمي ولازم تخسر في النهاية. وش خطتك عشان تفوز؟', "Imagine you became an anime villain who must lose in the end. What's your plan to win?"),
    ('لو تفتح مطعم في عالم أنمي، أي عالم وش القائمة؟', "If you opened a restaurant in an anime world, which world and what's on the menu?"),
    ('تخيل إن شخصيتك المفضلة صارت زميلك في الشغل. وش أكثر شي يضايقك فيها؟', 'Imagine your favorite character became your coworker. What annoys you most about them?'),
    ('لو تقدر تبدل جسمك مع شخصية أنمي ليوم واحد، مين تختار؟', 'If you could swap bodies with an anime character for a day, who would you choose?'),
    ('تخيل إنك تسوي أنمي من قصة حياتك. وش اسمه ومن يمثل دورك؟', "Imagine you make an anime from your life story. What's its title and who voices you?"),
    ('لو تعيش في عالم ناروتو، أي قرية تنتمي لها وليش؟', "If you lived in Naruto's world, which village would you belong to and why?"),
    ('تخيل إن كل قوى الأنمي ظهرت في العالم الحقيقي. وش أول مشكلة بتصير؟', "Imagine every anime power appeared in the real world. What's the first problem?"),
    ('لو تقدر ترسل رسالة لشخصية أنمي، مين ووش تقول؟', 'If you could send a message to an anime character, who and what would you say?'),
    ('تخيل إنك مدير مدرسة أنمي. أي شخصيات تقبلها وأي شخصيات تطردها؟', "Imagine you're an anime school principal. Which characters do you admit and which do you expel?"),
    ('لو يصير لك سيف أسطوري من أنمي، أي سيف تختار؟', 'If you could own a legendary anime sword, which would you pick?'),
    ('تخيل إنك تصحى كل يوم داخل أنمي مختلف. أي أنمي تخاف تصحى فيه؟', 'Imagine you wake up in a different anime every day. Which one do you fear waking up in?'),
    ('لو تدخل مسابقة طبخ مع شخصيات أنمي، من تتوقع يفوز؟', 'If you entered a cooking contest with anime characters, who do you expect to win?'),
    ('تخيل إن بطل أنمي استقال من إنقاذ العالم. وش السبب برأيك؟', "Imagine an anime hero quit saving the world. What's the reason?"),
    ('لو تكون قائد فريق من ثلاث شخصيات أنمي، من تختار؟', 'If you led a team of three anime characters, who would you pick?'),
    ('تخيل إنك تنام وتحلم بأنمي. وش يكون الحلم؟', "Imagine you fall asleep and dream an anime. What's the dream?"),
    ('لو تقدر تسكن بيت من أنمي، أي بيت تختار؟', 'If you could live in a house from an anime, which would you choose?'),
    ('تخيل إنك بطل أنمي لكن صوتك بس يطلع مثل الكرتون. كيف تتصرف؟', "Imagine you're an anime hero but your voice sounds like a cartoon. How do you act?"),
    ('لو تسافر مع شخصية أنمي رحلة طويلة بالسيارة، مين تختار؟', 'If you took a long road trip with an anime character, who would you choose?'),
    ('تخيل إن مانجتك المفضلة تتوقف للأبد. وش تسوي؟', 'Imagine your favorite manga stops forever. What do you do?'),
    ('لو تقدر تعطي شخصية أنمي نصيحة قبل أكبر خطأ لها، مين وش النصيحة؟', 'If you could advise an anime character before their biggest mistake, who and what advice?'),
    ('تخيل إنك صرت شخصية خلفية في أنمي. كيف تنجو من أول حلقة؟', 'Imagine you became a background character in an anime. How do you survive episode one?'),
    ('لو تلعب مباراة كرة مع شخصيات أنمي، أي فريق تسوي؟', 'If you played a football match with anime characters, what team would you build?'),
    ('تخيل إنك ورثت سر عائلي من أنمي. وش يكون السر؟', 'Imagine you inherited a family secret from an anime. What is it?'),
    ('لو تقدر تمنع حلقة وحدة من الصدور، أي حلقة؟', 'If you could prevent one episode from airing, which would it be?'),
    ('تخيل إن شخصية شريرة طلبت صداقتك. تقبل ولا ترفض؟', 'Imagine a villain sends you a friend request. Accept or decline?'),
    ('لو تسوي نادي أنمي في مدرستك، وش اسمه وأول نشاط؟', "If you started an anime club at school, what's its name and first activity?"),
    ('تخيل إنك تقدر تتكلم مع أي شخصية أنمي في اتصال واحد. مين وعن وش؟', 'Imagine you can call any anime character once. Who and about what?'),
    ('لو تحصل على ثلاث أمنيات في عالم أنمي، وش تطلب؟', 'If you got three wishes in an anime world, what would you ask for?'),
    ('تخيل إنك مدرب بوكيمون أول يوم. أي بوكيمون تبدأ فيه؟', "Imagine it's your first day as a Pokémon trainer. Which Pokémon do you start with?"),
    ('لو تغير اسمك لاسم شخصية أنمي، أي اسم تختار؟', "If you changed your name to an anime character's name, which would you choose?"),
    ('تخيل إن الأنمي كله صار صامت بدون صوت. أي أنمي يبقى ممتع؟', 'Imagine all anime became silent. Which one stays fun?'),
    ('لو تقدر تضيف شخصية جديدة لأنمي مشهور، وش تكون قدرتها؟', 'If you could add a new character to a famous anime, what would their power be?'),
    ('تخيل إنك تتخانق مع شخصية أنمي على آخر قطعة بيتزا. مين تواجه؟', 'Imagine you argue with an anime character over the last slice of pizza. Who do you face?'),
    ('لو تكون المخبر الوحيد في أنمي جريمة، كيف تبدأ التحقيق؟', 'If you were the only detective in a crime anime, how would you start investigating?'),
    ('تخيل إنك تقدر توقف الوقت 10 ثواني. وش تسوي؟', 'Imagine you can stop time for 10 seconds. What do you do?'),
    ('لو تقدر تحيي شخصية ماتت في أنمي، مين ترجع؟', 'If you could revive one character who died in an anime, who would you bring back?'),
    ('تخيل إنك صرت أفضل صديق للبطل. كيف تساعده بدون ما تأخذ مكانه؟', "Imagine you're the hero's best friend. How do you help without taking their place?"),
    ('لو تعيش في عالم ون بيس، أي دور تختار: قرصان، بحرية، أو ثوري؟', "If you lived in One Piece's world, which would you choose: pirate, marine, or revolutionary?"),
    ('تخيل إنك تكتب رسالة وداع لأنمي انتهى. وش تقول فيها؟', 'Imagine writing a farewell letter to an anime that ended. What do you say?'),
    ('لو تقدر تنتقل لعالم أنمي وتبقى فيه للأبد، أي عالم؟', 'If you could move to an anime world forever, which one?'),
]


def make(rng: random.Random, lang: str = "ar") -> str:
    """سيناريو عشوائي: إما مكتوب بالكامل، أو قالب مملوء بعناصر عشوائية."""
    i = 0 if lang == "ar" else 1
    if rng.random() < 0.3:
        return rng.choice(HAND)[i]
    frame = rng.choice(FRAMES)[i]
    return frame.format(c=rng.choice(CHARS)[i], p=rng.choice(PLACES)[i], g=rng.choice(CONTESTS)[i],
                        d=rng.choice(DESTS)[i], s=rng.choice(SUBJECTS)[i], t=rng.choice(TOPICS)[i],
                        n=rng.choice(DAYS)[i])
