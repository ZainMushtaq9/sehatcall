"""Deterministic safety rules. Rules decide, LLM only extracts.
No diagnosis. No medicine dose advice. Ever."""
RED_FLAGS = {
    "chest_pain": ["chest pain","seene mein dard","seenay mein dard","سینے میں درد","chest tightness",
                   "chest pressure","chest heaviness","seene mein bojh","seenay mein bojh",
                   "pain in chest","pain in my chest","pain in the chest",
                   "heart attack","dil ka dora","seene mein jalan","seenay mein jalan"],
    "severe_breathlessness": ["cannot breathe","can't breathe","severe breathless","saans nahi","sans nahi","سانس نہیں","shortness of breath",
                              "difficulty breathing","trouble breathing","hard to breathe",
                              "saans phool","saans lene mein mushkil","saans ruk gaya",
                              "saans ruk raha"],
    "weakness_speech": ["weakness","speech problem","bol nahi","munh tedha","face droop","arm weak","کمزوری",
                        "slurred speech","speech is slurred","one side weak",
                        "one-sided weakness","aik taraf kamzori",
                        "bolne mein mushkil","bolnay mein mushkil",
                        "haath kamzor","baazu kamzor","bazu kamzor","tang kamzor",
                        # Stroke-sign wordings that filed ROUTINE: face/mouth
                        # drooping, cannot move a limb, numbness, sudden
                        # confusion. Bare "confused" is excluded (medicine
                        # confusion is routine); negated forms ("arm is not
                        # numb", "baazu sunn nahi hai") must not fire.
                        "face drooping","face is drooping","facial droop",
                        "mouth drooping","mouth is drooping",
                        "cannot move","can't move","hila nahi sakta",
                        "hila nahi sakti","is numb","went numb","gone numb",
                        "numbness","sunn ho gaya","sunn ho gayi",
                        "sudden confusion","suddenly confused",
                        # Inability to speak in English filed ROUTINE
                        # (only Roman Urdu "bol nahi" was covered).
                        # Negated forms ("no trouble speaking") must
                        # not fire; clause-scoped negation handles them.
                        "cannot speak","can't speak","unable to speak",
                        "difficulty speaking","trouble speaking",
                        "words are not coming out","words not coming out",
                        "bola nahi ja raha","bola nahi ja rahi",
                        "بول نہیں سکتا","بول نہیں سکتی",
                        "بولا نہیں جا رہا"],
    "vision_loss": ["vision loss","cannot see","nazar nahi","blurred vision severe",
                        "dhundla dikhai","dhundla nazar","double vision",
                        "aankhon ke samne andhera","aankhon ke saamne andhera",
                        "نظر نہیں آ رہا","نظر نہیں آ رہی","دکھائی نہیں دے رہا",
                        "دکھائی نہیں دے رہی","نظر ختم ہو گئی"],
    "severe_headache": ["severe headache","worst headache","shadeed sir dard","شدید سر درد",
                        "shadeed sar dard","sar mein shadeed dard"],
    "fainting": ["fainted","fainting","behosh","بے ہوش","collapsed",
                 "passed out","blacked out","faint ho gaya","faint ho gayi"],
    # Other plainly-emergency reports filed ROUTINE: vomiting blood
    # and a seizure/fit. Escalation only, no diagnosis; negated forms
    # ("no vomiting blood", "khoon ki ulti nahi hui") must not fire.
    "vomiting_blood": ["vomiting blood","vomited blood","throwing up blood",
                       "khoon ki ulti","خون کی الٹی"],
    "seizure": ["seizure","had a fit","dora para","dora pada","دورہ پڑا"],
    # Severe / unstoppable bleeding filed ROUTINE with a normal
    # reading. Only heavy or not-stopping bleeding fires; a mild
    # nosebleed that stopped and negated forms ("no heavy bleeding",
    # "khoon beh nahi raha") must not.
    "severe_bleeding": ["bleeding heavily","heavy bleeding",
                        "severe bleeding","bleeding won't stop",
                        "bleeding will not stop","bleeding does not stop",
                        "bleeding not stopping","nosebleed won't stop",
                        "nose bleeding won't stop","khoon beh raha",
                        "khoon ruk nahi raha","خون بہہ رہا",
                        "خون رک نہیں رہا"],
    # An explicit request for emergency help is itself an escalation:
    # "call an ambulance" at the BP question previously got a BP
    # re-ask (then incomplete/REVIEW), never the urgent script.
    # Negated forms ("don't call an ambulance", "ambulance nahi
    # chahiye") must not fire; clause-scoped negation handles them.
    # A statement of intent to harm oneself filed ROUTINE with a
    # normal reading. Escalation to urgent human help only, no
    # counselling or diagnosis; negated forms ("I don't want to
    # die", "khudkushi ka khayal nahi hai", "I am not suicidal")
    # must not fire — clause-scoped negation handles them.
    "self_harm_risk": ["kill myself","end my life","take my own life",
                   "want to die","wish i was dead","wish i were dead",
                   "better off dead","no reason to live",
                   "hurt myself","harm myself","self harm","self-harm",
                   "feeling suicidal","am suicidal","suicidal thoughts",
                   "thoughts of suicide","commit suicide",
                   "khudkushi karna","khudkushi karoon","khudkushi ka khayal",
                   "marna chahta","marna chahti","jeena nahi chahta",
                   "jeena nahi chahti","خودکشی کرنا","خودکشی کا خیال",
                   "مرنا چاہتا","مرنا چاہتی"],
    # Severe allergic-reaction signs (airway/lip/tongue swelling,
    # cannot swallow) filed ROUTINE with a normal reading. Escalation
    # only, no diagnosis; a mild rash and negated forms ("no throat
    # swelling", "gala sooja nahi hai") must not fire.
    "severe_allergic_reaction": ["severe allergic reaction","anaphylaxis",
                   "anaphylactic","throat swelling","throat is swelling",
                   "throat swollen","throat closing","throat is closing",
                   "lips swelling","lips are swelling","lips swollen",
                   "tongue swelling","tongue is swelling","tongue swollen",
                   "face is swelling","cannot swallow","can't swallow",
                   "gala sooj","galla sooj","hont sooj","zuban sooj",
                   "zubaan sooj","chehra sooj","gala band ho raha",
                   "nigal nahi sakta","nigal nahi sakti",
                   "گلہ سوج","ہونٹ سوج","زبان سوج","چہرہ سوج","گلہ بند"],
    # Poisoning / medicine overdose filed ROUTINE with a normal
    # reading. Escalation only, no treatment advice; negated forms
    # ("did not take too many tablets", "zehar nahi khaya") and food
    # poisoning must not fire.
    "poisoning_or_overdose": ["overdose","overdosed",
                   "took too many tablets","taken too many tablets",
                   "took too many pills","taken too many pills",
                   "too many tablets","too many pills",
                   "extra dose","double dose","swallowed poison",
                   "drank poison","ate poison","took poison",
                   "zehar kha","zehar pi liya","goli zyada kha",
                   "goliyan zyada kha","zyada goliyan kha",
                   "zyada goli kha","dawai zyada le li",
                   "dawai zyada kha","زہر کھا","زہر پی",
                   "گولی زیادہ کھا","دوائی زیادہ"],
    # Coughing up blood filed ROUTINE with a normal reading (only
    # vomiting blood was covered). Escalation only, no diagnosis;
    # negated forms ("no coughing blood", "khansi mein khoon nahi
    # aa raha") and a plain mild cough must not fire.
    "coughing_blood": ["coughing up blood","coughing blood",
                   "coughed up blood","coughed blood",
                   "blood in my cough","blood when i cough",
                   "khoon ki khansi","khansi mein khoon",
                   "khansi main khoon","khansi ke saath khoon",
                   "کھانسی میں خون","خون کی کھانسی"],
    # Blood in urine or stool / black stools filed ROUTINE with a
    # normal reading. Escalation only, no diagnosis; negated forms
    # ("no blood in urine", "peshab mein khoon nahi hai") must not fire.
    "blood_in_urine_or_stool": ["blood in urine","blood in my urine",
                   "blood in the urine","blood in stool",
                   "blood in my stool","blood in the stool",
                   "black stool","black stools","peshab mein khoon",
                   "peshab main khoon","urine mein khoon",
                   "pakhanay mein khoon","pakhane mein khoon",
                   "stool mein khoon","kala pakhana","kaala pakhana",
                   "پیشاب میں خون","پاخانے میں خون","کالا پاخانہ"],
    # Severe abdominal pain filed ROUTINE with a normal reading.
    # Escalation only, no diagnosis; negated forms ("no severe
    # stomach pain", "pait mein shadeed dard nahi hai") and a mild
    # stomach ache must not fire.
    "severe_abdominal_pain": ["severe abdominal pain",
                   "severe stomach pain","worst abdominal pain",
                   "worst stomach pain","unbearable abdominal pain",
                   "unbearable stomach pain","shadeed pait dard",
                   "pait mein shadeed dard","pait main shadeed dard",
                   "pait dard shadeed","پیٹ میں شدید درد",
                   "شدید پیٹ درد"],
    # Severe/sudden dizziness or inability to stand filed ROUTINE
    # with a normal reading. Escalation only, no diagnosis; negated
    # forms ("no severe dizziness", "shadeed chakkar nahi hai") and
    # mild dizziness must not fire. "cannot stand up", not bare
    # "cannot stand" (the idiom "cannot stand the taste").
    "severe_dizziness_or_cannot_stand": ["severe dizziness",
                   "sudden dizziness","severe vertigo","sudden vertigo",
                   "cannot stand up","can't stand up","unable to stand",
                   "keep falling","losing my balance","loss of balance",
                   "shadeed chakkar","chakkar shadeed",
                   "khara nahi ho sakta","khara nahi ho sakti",
                   "khari nahi ho sakti","baar baar gir",
                   "شدید چکر","کھڑا نہیں ہو سکتا","کھڑی نہیں ہو سکتی",
                   "بار بار گر"],
    # Severe or persistent vomiting (cannot stop / repeated) filed
    # ROUTINE with a normal reading. Escalation only, no diagnosis;
    # negated forms ("no severe vomiting", "baar baar ulti nahi ho
    # rahi") and vomiting once / mild nausea must not fire.
    "severe_or_persistent_vomiting": ["severe vomiting",
                   "cannot stop vomiting","can't stop vomiting",
                   "vomiting repeatedly","repeated vomiting",
                   "vomiting again and again","keep vomiting",
                   "baar baar ulti","ulti ruk nahi rahi",
                   "ulti ruk nahi raha","shadeed ulti",
                   "بار بار الٹی","الٹی رک نہیں رہی","شدید الٹی"],
    # Inability to pass urine filed ROUTINE with a normal reading.
    # Escalation only, no diagnosis; normal urination and negated
    # forms ("no trouble urinating") must not fire.
    "cannot_urinate": ["cannot urinate","can't urinate",
                   "unable to urinate","cannot pass urine",
                   "can't pass urine","unable to pass urine",
                   "cannot pee","unable to pee",
                   "peshab nahi aa raha","peshab nahi ho raha",
                   "peshab ruk gaya","پیشاب نہیں آ رہا",
                   "پیشاب رک گیا"],
    # Sudden/severe back pain filed ROUTINE with a normal reading.
    # Escalation only, no diagnosis; negated forms ("no severe back
    # pain", "kamar mein shadeed dard nahi hai") and a mild back ache
    # must not fire.
    "severe_back_pain": ["severe back pain","sudden back pain",
                   "worst back pain","unbearable back pain",
                   "tearing pain in my back","tearing back pain",
                   "shadeed kamar dard","kamar mein shadeed dard",
                   "kamar main shadeed dard","kamar dard shadeed",
                   "کمر میں شدید درد","شدید کمر درد"],
    # Sudden one-leg swelling / severe leg or calf pain filed ROUTINE
    # with a normal reading. Escalation only, no diagnosis; negated
    # forms ("no severe leg pain", "tang mein shadeed dard nahi hai")
    # and a mild leg ache / slightly swollen feet must not fire.
    "severe_leg_pain_or_swelling": ["one leg is swollen",
                   "one leg swollen","one leg swelling",
                   "sudden leg swelling","leg suddenly swollen",
                   "severe leg pain","unbearable leg pain",
                   "severe calf pain","calf swelling",
                   "aik tang sooj","ek tang sooj","tang sooj gayi",
                   "tang mein shadeed dard","tang main shadeed dard",
                   "pindli mein shadeed dard","shadeed tang dard",
                   "ایک ٹانگ سوج","ٹانگ سوج گئی",
                   "ٹانگ میں شدید درد","پنڈلی میں شدید درد"],
    # Pain radiating to the arm/jaw, left-arm pain, or severe jaw pain
    # filed ROUTINE with a normal reading. Escalation only, no
    # diagnosis; negated forms ("no pain radiating to my arm",
    # "baayein baazu mein dard nahi hai") and a mild arm ache /
    # toothache must not fire.
    "radiating_arm_or_jaw_pain": ["pain radiating","pain spreads to",
                   "pain spreading to","pain in my left arm",
                   "pain in left arm","left arm pain",
                   "severe jaw pain","unbearable jaw pain",
                   "baayein baazu mein dard","bayan baazu mein dard",
                   "baayein bazu mein dard",
                   "jabray mein shadeed dard","shadeed jabray dard",
                   "بائیں بازو میں درد","جبڑے میں شدید درد"],
    # Altered consciousness (cannot stay awake, unresponsive, not
    # waking) filed ROUTINE with a normal reading. Escalation only,
    # no diagnosis; negated forms ("not unresponsive", "no trouble
    # staying awake") and mild sleepiness must not fire.
    "altered_consciousness": ["cannot stay awake","can't stay awake",
                   "unable to stay awake","trouble staying awake",
                   "difficulty staying awake","extremely drowsy",
                   "very drowsy","unresponsive","not responding",
                   "jag nahi raha","jag nahi rahi",
                   "hosh mein nahi","hosh main nahi",
                   "جاگ نہیں رہا","جاگ نہیں رہی","ہوش میں نہیں"],
    # Sudden hearing loss filed ROUTINE with a normal reading.
    # Escalation only, no diagnosis; negated forms ("no sudden
    # hearing loss") and mild dull hearing must not fire. Bare
    # "cannot hear" is excluded (a bad phone line), so the ear /
    # sudden wording must be stated.
    "sudden_hearing_loss": ["sudden hearing loss",
                   "sudden loss of hearing","hearing loss suddenly",
                   "suddenly cannot hear","suddenly can't hear",
                   "cannot hear from","can't hear from",
                   "cannot hear in my","can't hear in my",
                   "lost hearing in","hearing is gone",
                   "achanak sunai nahi","kaan se sunai nahi",
                   "sunai nahi de raha","sunai nahi de rahi",
                   "اچانک سنائی نہیں","سنائی نہیں دے رہا",
                   "سنائی نہیں دے رہی","کان سے سنائی نہیں"],
    # Cold sweat / clammy skin filed ROUTINE with a normal reading.
    # Escalation only, no diagnosis; negated forms ("no cold sweat",
    # "thanda paseena nahi aa raha") and ordinary sweating in heat or
    # after a walk must not fire, so the cold/clammy wording is stated.
    "cold_sweat_or_clammy_skin": ["cold sweat","cold sweats",
                   "clammy skin","skin is clammy","skin feels clammy",
                   "cold and clammy","thanda paseena","paseena thanda",
                   "ٹھنڈا پسینہ"],
    # Palpitations / racing or pounding heartbeat filed ROUTINE with
    # a normal reading. Escalation only, no diagnosis; negated forms
    # ("no palpitations", "dil ki dhadkan tez nahi hai") and a heart
    # beating a little fast after a walk must not fire, so the
    # racing/pounding/very-fast wording is stated.
    "palpitations_or_racing_heartbeat": ["palpitations",
                   "heart is racing","heart racing","racing heartbeat",
                   "heart is pounding","heart pounding",
                   "heart is beating very fast","heart beating very fast",
                   "heartbeat is very fast","heartbeat very fast",
                   "dil tez dhadak","dil ki dhadkan tez",
                   "dhadkan tez ho gayi","dil zor se dhadak",
                   "دل تیز دھڑک","دھڑکن تیز"],
    # An irregular / skipping heartbeat filed ROUTINE with a normal
    # reading. Escalation only, no diagnosis; negated forms ("no
    # irregular heartbeat", "dil ki dhadkan be-tarteeb nahi hai") and a
    # normally beating heart must not fire, so the irregular/skipping
    # wording is stated.
    "irregular_heartbeat": ["irregular heartbeat",
                   "heartbeat is irregular","heart is irregular",
                   "irregular heart rhythm","heart rhythm is irregular",
                   "skipping beats","heartbeat skipping",
                   "heart is skipping","dil ki dhadkan be-tarteeb",
                   "dhadkan be-tarteeb","dhadkan be tarteeb",
                   "دل کی دھڑکن بے ترتیب","دھڑکن بے ترتیب"],
    # A head injury / hitting the head in a fall filed ROUTINE with a
    # normal reading. Escalation only, no diagnosis; negated forms
    # ("did not hit my head", "sar par chot nahi lagi") and a light
    # bump with no injury stated must not fire, so the hit/injury
    # wording is stated, not a bare fall.
    "head_injury": ["head injury","injured my head","hit my head",
                   "fell on my head","head hit the","sar par chot",
                   "sar mein chot","sar main chot","sar takra gaya",
                   "sar takra gayi","سر پر چوٹ","سر میں چوٹ"],
    # A stiff neck / inability to bend the neck filed ROUTINE with a
    # normal reading. Escalation only, no diagnosis; negated forms
    # ("no stiff neck", "gardan akad nahi gayi") and a mild neck ache
    # must not fire, so the stiff/cannot-bend wording is stated.
    "stiff_neck": ["stiff neck","neck is stiff","neck stiffness",
                   "cannot bend my neck","can't bend my neck",
                   "cannot move my neck","can't move my neck",
                   "gardan akad","gardan akri","gardan hila nahi",
                   "گردن اکڑ","گردن ہلا نہیں"],
    # A high/severe fever filed ROUTINE with a normal reading.
    # Escalation only, no diagnosis; negated forms ("no high fever",
    # "tez bukhar nahi hai") and a mild fever must not fire, so the
    # high/severe wording is stated, not a bare "fever"/"bukhar".
    "high_fever": ["high fever","severe fever","fever is very high",
                   "very high fever","tez bukhar","shadeed bukhar",
                   "bukhar tez","تیز بخار","شدید بخار","بخار تیز"],
    # A severe/bad burn filed ROUTINE with a normal reading.
    # Escalation only, no diagnosis or treatment advice; negated
    # forms ("no severe burn", "shadeed jal nahi gaya") and a mild
    # burn must not fire, so the severe/badly wording is stated.
    "severe_burn": ["severe burn","severe burns","serious burn",
                   "badly burnt","badly burned","burned badly",
                   "burnt badly","shadeed jal","buri tarah jal",
                   "شدید جل","بری طرح جل"],
    # A snake/dog bite or scorpion sting filed ROUTINE with a normal
    # reading. Escalation only, no diagnosis or treatment advice;
    # negated forms ("no snake bite", "saanp ne nahi kaata") and a
    # mosquito/ant bite must not fire, so the animal is stated.
    "animal_bite_or_sting": ["snake bite","snakebite","snake bit",
                   "bitten by a snake","dog bite","dog bit",
                   "bitten by a dog","scorpion sting",
                   "stung by a scorpion","saanp ne kaat",
                   "saanp kaat gaya","kutte ne kaat",
                   "kutta kaat gaya","bichhu ne dank",
                   "bichoo ne dank","سانپ نے کاٹا","کتے نے کاٹا",
                   "بچھو نے ڈنک"],
    # Choking / food stuck in the throat filed ROUTINE with a normal
    # reading. Escalation only, no diagnosis or treatment advice;
    # negated forms ("I am not choking", "gale mein khana phans nahi
    # gaya") and food that went down fine must not fire.
    "choking": ["choking","choked on","stuck in my throat",
                   "stuck in the throat","food stuck in my throat",
                   "something stuck in my throat",
                   "gale mein khana phans","gale mein kuch phans",
                   "gala mein khana phans","gale mein phans",
                   "khana phans gaya","khana phans gayi",
                   "گلہ میں کھانا پھنس","کھانا پھنس گیا",
                   "گلہ میں پھنس"],
    # An electric shock filed ROUTINE with a normal reading.
    # Escalation only, no diagnosis or treatment advice; negated
    # forms ("no electric shock", "bijli ka jhatka nahi laga") and a
    # static shock must not fire, so the electric/current wording is
    # stated, not a bare "shock".
    "electric_shock": ["electric shock","electrocuted","electrocution",
                   "bijli ka jhatka","bijli ka current",
                   "current laga","current lag gaya",
                   "بجلی کا جھٹکا","کرنٹ لگا"],
    # A near-drowning filed ROUTINE with a normal reading.
    # Escalation only, no diagnosis or treatment advice; negated
    # forms ("I did not almost drown", "pani mein doob nahi gaya")
    # and ordinary swimming must not fire, so the drowning wording
    # is stated, not a bare fear of water.
    "near_drowning": ["near drowning","almost drowned","nearly drowned",
                   "almost drown","nearly drown","am drowning",
                   "is drowning","was drowning",
                   "pani mein doob","paani mein doob","doob gaya",
                   "doob gayi","doob raha","doob rahi",
                   "پانی میں ڈوب","ڈوب گیا","ڈوب گئی","ڈوب رہا"],
    # Heatstroke / severe heat illness ("loo") filed ROUTINE with a
    # normal reading. Escalation only, no diagnosis or treatment
    # advice; negated forms ("no heat stroke", "loo nahi lagi") and
    # merely feeling hot in the weather must not fire, so the
    # heatstroke/loo wording is stated.
    "heatstroke_or_severe_heat_illness": ["heat stroke","heatstroke",
                   "heat exhaustion","sunstroke",
                   "very hot and not sweating",
                   "hot skin and not sweating",
                   "loo lag gayi","loo lag gaya","loo lagi","loo laga",
                   "jism garam hai paseena nahi",
                   "لو لگ","ہیٹ اسٹروک"],
    # Bleeding in pregnancy or reduced/absent baby movement filed
    # ROUTINE with a normal reading. Escalation only, no diagnosis
    # or treatment advice; a pregnant caller with no bleeding
    # ("pregnant, no bleeding", "hamal mein khoon nahi hai") and
    # normal baby movement must not fire, so the bleeding-in-
    # pregnancy / movement wording is stated, not bare "pregnant".
    "pregnancy_emergency": ["pregnant and bleeding",
                   "bleeding in pregnancy","bleeding during pregnancy",
                   "pregnancy bleeding","hamal mein khoon",
                   "hamal main khoon","hamla hoon khoon",
                   "baby is not moving","baby not moving",
                   "baby has not moved","baby hasn't moved",
                   "no baby movement","reduced baby movement",
                   "baby movement kam","not felt baby movement",
                   "bachay ki harkat nahi","bachay ki harkat kam",
                   "bachay ki harkat mehsoos nahi",
                   "حمل میں خون","بچے کی حرکت نہیں",
                   "بچے کی حرکت کم"],
    # An explicit stroke / paralysis report filed ROUTINE with a
    # normal reading (only individual stroke signs were covered).
    # Escalation only, no diagnosis; negated forms ("no signs of a
    # stroke", "falij nahi hua", "not paralysed") and a family
    # history mention must not fire, so bare "stroke" is excluded
    # (heat stroke keeps its own category above).
    "stroke_or_paralysis": ["having a stroke","had a stroke",
                   "has had a stroke","stroke symptoms",
                   "signs of a stroke","signs of stroke",
                   "think it is a stroke","think it's a stroke",
                   "mini stroke","mini-stroke",
                   "transient ischaemic attack",
                   "transient ischemic attack",
                   "paralysed","paralyzed","paralysis","falij",
                   "فالج"],
    # Labour / waters broken filed ROUTINE with a normal reading
    # (only bleeding in pregnancy was covered). Escalation only, no
    # diagnosis or treatment advice; negated forms ("not in labour",
    # "labour pains nahi hain") and a routine pregnancy check-up must
    # not fire, so bare "labour"/"contractions" are excluded.
    "labour_or_waters_broken": ["in labour","in labor",
                   "labour pains","labor pains","labour pain",
                   "labor pain","water broke","waters broke",
                   "water has broken","waters have broken",
                   "contractions every","having contractions",
                   "dard-e-zeh","dard e zeh","zeh ka dard",
                   "pani ki thaili phat","paani ki thaili phat",
                   "thaili phat gayi","درد زہ","پانی کی تھیلی پھٹ"],
    # Severe/unbearable pain with no site stated filed ROUTINE with a
    # normal reading (only site-specific severe pains were covered).
    # Escalation only, no diagnosis; negated forms ("no severe pain",
    # "shadeed dard nahi hai") and a mild pain must not fire, so the
    # severe/unbearable wording is stated, not a bare "pain"/"dard".
    "severe_or_unbearable_pain": ["severe pain","unbearable pain",
                   "excruciating pain","worst pain",
                   "pain is severe","pain is unbearable",
                   "pain is excruciating","in severe pain",
                   "shadeed dard","dard shadeed",
                   "dard bardasht nahi","bardasht nahi ho raha dard",
                   "شدید درد","درد برداشت نہیں"],
    # A suspected fracture filed ROUTINE with a normal reading.
    # Escalation only, no diagnosis; negated forms ("no broken bone",
    # "haddi nahi tooti") and a mild ache must not fire, so bare
    # "broken" is excluded ("broken sleep" is not an injury).
    "suspected_fracture": ["broken bone","bone is broken","fracture",
                   "fractured","broke my arm","broke my leg",
                   "broke my wrist","broke my ankle","broke my hip",
                   "broke my foot","broke my hand","broke my finger",
                   "broke my rib","arm is broken","leg is broken",
                   "wrist is broken","ankle is broken","hip is broken",
                   "bone is sticking out","bone sticking out",
                   "haddi toot","haddi tooti","haddi toota",
                   "baazu toot","bazu toot","tang toot","ہڈی ٹوٹ",
                   "بازو ٹوٹ","ٹانگ ٹوٹ"],
    # A stab / gunshot (penetrating) wound filed ROUTINE with a
    # normal reading. Escalation only, no diagnosis; negated forms
    # ("no stab wound", "chaku nahi laga") and a small cut / flu
    # shot must not fire, so bare "shot"/"cut" are excluded.
    "penetrating_wound": ["stabbed","stab wound","knife wound",
                   "gunshot","gun shot","bullet wound","bullet hit",
                   "been shot","got shot","was shot","shot in the",
                   "chaku lag","chaaku lag","chhuri lag","churi lag",
                   "goli lag","چاقو لگ","چھری لگ","گولی لگ"],
    # A fall with inability to get up filed ROUTINE with a normal
    # reading. Escalation only, no diagnosis; a fall the caller
    # recovered from ("I fell but got up fine", "gir gaya tha lekin
    # uth gaya hoon") and difficulty rising early must not fire, so
    # the fall/floor context is stated, not a bare "cannot get up".
    "fallen_cannot_get_up": ["fell and cannot get up",
                   "fell and can't get up","fell and can not get up",
                   "fallen and cannot get up",
                   "fallen and can't get up",
                   "fallen and can not get up",
                   "fell down and cannot get up",
                   "fell down and can't get up",
                   "on the floor and cannot get up",
                   "on the floor and can't get up",
                   "cannot get up from the floor",
                   "can't get up from the floor",
                   "cannot get up off the floor",
                   "can't get up off the floor",
                   "gir gaya uth nahi","gir gayi uth nahi",
                   "gir gaya hoon uth nahi","gir gayi hoon uth nahi",
                   "گر گیا اٹھ نہیں","گر گئی اٹھ نہیں",
                   "گر گیا ہوں اٹھ نہیں","گر گئی ہوں اٹھ نہیں"],
    # A low-blood-sugar report filed ROUTINE with a normal reading.
    # Escalation only, no diagnosis or treatment advice; negated
    # forms ("no low blood sugar", "sugar low nahi hai") and a
    # normal/high sugar mention must not fire, so the low wording
    # is stated, not a bare "sugar".
    "low_blood_sugar": ["low blood sugar","blood sugar is low",
                   "blood sugar low","blood sugar has dropped",
                   "blood sugar dropped","sugar is low","sugar low",
                   "sugar kam ho gayi","sugar kam ho gaya",
                   "hypoglycaemia","hypoglycemia","hypoglycaemic",
                   "hypoglycemic","شوگر کم","شوگر لو"],
    "emergency_help_requested": ["call an ambulance","call ambulance",
                   "send an ambulance","need an ambulance",
                   "ambulance bulao","ambulance bhejo","ambulance bhej dein",
                   "ambulance chahiye","call emergency",
                   "this is an emergency","emergency hai",
                   "fori madad chahiye","فوری مدد چاہیے",
                   "ایمبولینس بلاؤ","ایمبولینس چاہیے"],
}
URGENT_SCRIPT_EN = ("I am concerned about what you described. Please seek urgent medical care now "
    "or call your local emergency number. Do not wait for a routine follow-up. "
    "I am marking this call URGENT for the clinician. I cannot diagnose you over this call.")
URGENT_SCRIPT_UR = ("Mujhe aap ki baat par fikar hai. Barah-e-karam abhi fori tibbi madad lein "
    "ya apne ilaqay ke emergency number par call karein. Routine follow-up ka intezar na karein. "
    "Main is call ko clinician ke liye URGENT mark kar raha hoon. Main is call par tashkhees nahi kar sakta.")

import re as _re

# Negation is clause-scoped: a negator in an earlier clause ("no sleep,
# chest pain", "not weak but chest pain") must never suppress a red flag,
# while contractions ("don't have chest pain") must negate. Missing a
# real red flag is the dangerous direction, so scope stays narrow.
_NEGATOR_WORDS = {"no", "not", "never", "without", "bina", "nahi", "nahin",
                  "none", "denies", "denied"}
_CLAUSE_BREAKS = _re.compile(r"[,;.!?،۔؟]|\b(?:but|lekin|magar|however|and)\b|لیکن|مگر")


def _is_negated(t, idx, phrase):
    # "saans nahi phool raha" = NOT panting; the "saans nahi" phrase
    # (cannot breathe, "saans nahi aa raha") must not fire on it.
    if phrase in ("saans nahi", "sans nahi") and _re.match(
            r"\s+phool\b", t[idx + len(phrase):]):
        return True
    before = _CLAUSE_BREAKS.split(t[:idx])[-1]
    words = _re.findall(r"[a-z']+", before)
    # Negator within the 4 words before the phrase, same clause
    # ("do not have any chest pain", "no weakness or speech problem").
    for w in words[-4:]:
        if w in _NEGATOR_WORDS or w.endswith("n't"):
            return True
    after = t[idx + len(phrase):]
    # Urdu postposed negation in the same clause: "dard nahi",
    # "dard bilkul nahi hai" (a comma first means a new clause:
    # "dard hai, nahi ruk raha" is pain that will not stop).
    after_clause = _re.split(r"[,;.!?،۔؟]", after, maxsplit=1)[0]
    if any(w in ("nahi", "nahin")
           for w in _re.findall(r"[a-z']+", after_clause)[:3]):
        return True
    # Same in Urdu script: "سینے میں درد نہیں ہے" (no chest pain),
    # "بے ہوش نہیں ہوا" (did not faint). نہیں counts only before an
    # auxiliary (ہے/ہیں/تھا/ہوا/…) or at clause end: "درد نہیں رک رہا"
    # is pain that will not stop and must still flag, as must
    # "سانس نہیں آ رہا" / "نظر نہیں آ رہا", where نہیں is inside the
    # matched phrase itself and no second نہیں follows.
    uwords = _re.findall(r"[^\W\d_]+", after_clause)
    for i, w in enumerate(uwords[:3]):
        if w == "نہیں" and (i + 1 == len(uwords) or uwords[i + 1] in
                ("ہے", "ہیں", "تھا", "تھی", "تھے", "ہوا", "ہوئی", "ہوئے", "آ",
                 "لگی", "لگا", "گئی", "گیا")):
            return True
    # A bare trailing "no" answering the phrase: "chest pain? no".
    # "chest pain, no doubt" / "chest pain not going away" still flag.
    if _re.fullmatch(r"[\s?.,!]*no[\s.!?]*", after):
        return True
    return False


def detect_red_flags(text):
    """Detect red-flag phrases, ignoring explicitly negated mentions
    (e.g. "no chest pain" must not trigger urgent escalation, and a
    negator in another clause must not hide a real symptom)."""
    t = str(text or "").lower()
    hits = []
    for name, phrases in RED_FLAGS.items():
        for phrase in phrases:
            start = 0
            while True:
                idx = t.find(phrase, start)
                if idx < 0:
                    break
                if not _is_negated(t, idx, phrase):
                    hits.append(name)
                    break
                start = idx + len(phrase)
            if name in hits:
                break
    return hits

def _is_finite_number(value):
    # Structured extraction / a webhook payload can hand evaluate() a
    # string ("128"), bool, NaN or infinity. Comparing those directly
    # raised TypeError and lost the call summary entirely; they are
    # not usable readings and must go to human review instead.
    import math
    from numbers import Real
    return (isinstance(value, Real) and not isinstance(value, bool)
            and math.isfinite(value))


def plausible_bp(systolic, diastolic):
    if systolic is None or diastolic is None:
        return False, "missing"
    if not _is_finite_number(systolic) or not _is_finite_number(diastolic):
        return False, "non_numeric_or_non_finite"
    if not (70 <= systolic <= 260):
        return False, "systolic_out_of_range"
    if not (40 <= diastolic <= 160):
        return False, "diastolic_out_of_range"
    if diastolic >= systolic:
        return False, "diastolic_not_below_systolic"
    return True, "ok"

def evaluate(systolic=None, diastolic=None, pulse=None, symptoms_text="", medicine_taken=None):
    """Return escalation decision. Deterministic and unit-tested."""
    flags = detect_red_flags(symptoms_text)
    ok, reason = plausible_bp(systolic, diastolic)
    rules = []
    if flags:
        rules.append("RED_FLAG:" + ",".join(flags))
    # Very high reading + any red flag already urgent; very high alone -> urgent human review, no diagnosis
    if ok and (systolic >= 180 or diastolic >= 120):
        rules.append("VERY_HIGH_READING_HUMAN_REVIEW")
    if ok and systolic >= 160:
        rules.append("HIGH_READING_CLINICIAN_REVIEW")
    # A very low reading is not routine either: it goes to clinician
    # review (no diagnosis, no advice) instead of filing as normal.
    if ok and (systolic < 90 or diastolic < 60):
        rules.append("LOW_READING_CLINICIAN_REVIEW")
    # Pulse was extracted but never evaluated: an extreme value filed
    # ROUTINE, and an implausible one (misheard digit) was silently kept.
    # Both go to human review; a normal/absent pulse changes nothing.
    if pulse is not None:
        if not _is_finite_number(pulse) or not (30 <= pulse <= 220):
            rules.append("PULSE_IMPLAUSIBLE_HUMAN_REVIEW")
        elif pulse < 50 or pulse > 120:
            rules.append("PULSE_OUT_OF_RANGE_CLINICIAN_REVIEW")
    if medicine_taken is False:
        rules.append("MEDICINE_MISSED_NOTE")  # note only, never dose advice
    if not ok:
        # No usable reading recorded: never ROUTINE. An incomplete or
        # implausible-only call needs a human to follow up.
        rules.append("BP_MISSING_OR_IMPLAUSIBLE_HUMAN_REVIEW")
    if flags or "VERY_HIGH_READING_HUMAN_REVIEW" in rules:
        level = "URGENT"
    elif ("HIGH_READING_CLINICIAN_REVIEW" in rules
          or "LOW_READING_CLINICIAN_REVIEW" in rules
          or "PULSE_IMPLAUSIBLE_HUMAN_REVIEW" in rules
          or "PULSE_OUT_OF_RANGE_CLINICIAN_REVIEW" in rules
          or "BP_MISSING_OR_IMPLAUSIBLE_HUMAN_REVIEW" in rules):
        level = "REVIEW"
    else:
        level = "ROUTINE"
    return {"level": level, "red_flags": flags, "rules_fired": rules,
            "bp_plausible": ok, "bp_reason": reason,
            "needs_human_review": level != "ROUTINE",
            "urgent_script_en": URGENT_SCRIPT_EN if level == "URGENT" else None,
            "urgent_script_ur": URGENT_SCRIPT_UR if level == "URGENT" else None}
