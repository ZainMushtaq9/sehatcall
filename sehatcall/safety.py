"""Deterministic safety rules. Rules decide, LLM only extracts.
No diagnosis. No medicine dose advice. Ever."""
RED_FLAGS = {
    "chest_pain": ["chest pain","seene mein dard","seenay mein dard","سینے میں درد","chest tightness",
                   "chest pressure","chest heaviness","seene mein bojh","seenay mein bojh",
                   # Roman Urdu chest-tightness (jakdan) filed ROUTINE
                   # while "chest tightness" escalated.
                   "seene mein jakdan","seenay mein jakdan","سینے میں جکڑن",
                   "pain in chest","pain in my chest","pain in the chest",
                   "heart attack","dil ka dora","seene mein jalan","seenay mein jalan",
                   # Crushing/heavy-weight chest phrasings filed ROUTINE:
                   # "chest feels crushed", "elephant sitting on my
                   # chest", "seene par bojh". Negated forms and lifting
                   # a weight at the gym must not fire.
                   "chest feels crushed","chest is being crushed",
                   "elephant sitting on my chest","elephant on my chest",
                   "heavy weight on my chest","weight on my chest",
                   "chest feels heavy","seene par bojh","seenay par bojh",
                   "سینے پر بوجھ",
                   # Spelling / verb synonyms of chest pain filed
                   # ROUTINE: "seene me dard" (me, not mein),
                   # "chest hurts", "seena dukh raha hai". Negated
                   # forms must not fire.
                   "seene me dard","seenay me dard","chest hurts",
                   "chest is hurting","chest hurting",
                   "seena dukh raha","seene mein dukh raha",
                   # Chest-tightness word-order variants filed ROUTINE
                   # while "chest tightness" escalated: "tight chest",
                   # "tightness in my chest", "chest feels tight", and
                   # Roman Urdu "seena jakra hua" / "seene mein
                   # jakrahat" (only "seene mein jakdan" was covered).
                   # Negated forms ("chest is not tight", "seena jakra
                   # hua nahi hai") must not fire.
                   "tight chest","tightness in chest",
                   "tightness in my chest","tightness in the chest",
                   "chest feels tight","chest is tight",
                   "chest feeling tight","seena jakra hua",
                   "seena jakda hua","seene mein jakrahat",
                   "seenay mein jakrahat",
                   # Chest-discomfort / heavy-or-tight-feeling and
                   # Roman Urdu/Urdu-script ghutan (constriction)
                   # wordings filed ROUTINE, although chest pain,
                   # pressure, heaviness and tightness escalated.
                   # Negated forms must not fire.
                   "chest discomfort","discomfort in chest",
                   "discomfort in my chest","discomfort in the chest",
                   "heavy feeling in chest","heavy feeling in my chest",
                   "tight feeling in chest","tight feeling in my chest",
                   "seene mein ghutan","seenay mein ghutan",
                   "seene me ghutan","seenay me ghutan",
                   "seena ghut raha","سینے میں گھٹن",
                   # Pressure word-order / Roman Urdu dabao filed
                   # ROUTINE although "chest pressure" escalated:
                   # "pressure on my chest", "seene par dabao hai".
                   # Chest must be stated, so blood pressure / peer
                   # pressure / pressure cooker do not fire; negated
                   # forms ("no pressure on my chest", "seene par
                   # dabao nahi hai") must not fire.
                   "pressure on my chest","pressure on the chest",
                   "pressure in my chest","pressure in the chest",
                   "pressure on chest","pressure in chest",
                   "seene par dabao","seenay par dabao",
                   "seene mein dabao","seenay mein dabao",
                   "سینے پر دباؤ","سینے میں دباؤ",
                   # Chest uneasiness / bechaini filed ROUTINE although
                   # "chest discomfort" escalated. Chest must be stated,
                   # so general restlessness ("bechaini hai") and negated
                   # forms ("seene mein bechaini nahi hai") do not fire.
                   "chest uneasiness","uneasiness in chest",
                   "uneasiness in my chest","uneasiness in the chest",
                   "uneasy feeling in chest","uneasy feeling in my chest",
                   "seene mein bechaini","seenay mein bechaini",
                   "seene me bechaini","seenay me bechaini",
                   "seena bechain","سینے میں بے چینی",
                   # Heart/dil pain and severity-inserted chest pain
                   # filed ROUTINE although "chest pain" / "seene mein
                   # dard" escalated: "heart pain", "dil mein dard",
                   # "seene mein tez dard" (tez breaks the substring).
                   # Negated forms ("no heart pain", "dil mein dard
                   # nahi hai") must not fire; heartburn/acidity alone
                   # stays ROUTINE.
                   "heart pain","pain in heart","pain in my heart",
                   "pain in the heart","heart hurts","heart is hurting",
                   "dil mein dard","dil me dard","dil dard kar raha",
                   "dil dukh raha","دل میں درد",
                   "seene mein tez dard","seenay mein tez dard",
                   "seene mein shadeed dard","seenay mein shadeed dard",
                   "سینے میں تیز درد","سینے میں شدید درد"],
    "severe_breathlessness": ["cannot breathe","can't breathe","severe breathless","saans nahi","sans nahi","سانس نہیں","shortness of breath",
                              "difficulty breathing","trouble breathing","hard to breathe",
                              "saans phool","saans lene mein mushkil","saans ruk gaya",
                              "saans ruk raha",
                              # Gasping / cannot-catch-breath / severe
                              # wheezing / suffocating-breath wordings
                              # filed ROUTINE (only cannot-breathe and
                              # shortness-of-breath were covered).
                              # Escalation only, no diagnosis; mild
                              # wheezing and negated forms ("not
                              # gasping for air", "saans ghut nahi
                              # raha") must not fire, so bare
                              # "wheezing" is excluded.
                              "gasping for air","gasping for breath",
                              "cannot catch my breath",
                              "can't catch my breath",
                              "cannot catch his breath",
                              "cannot catch her breath",
                              "severe wheezing","wheezing badly",
                              "wheezing severely",
                              "saans ghut raha","saans ghut rahi",
                              "سانس گھٹ رہا","سانس گھٹ رہی",
                              # Cannot-breathe spellings without the
                              # apostrophe / split "can not", and
                              # breath-stopping present tense
                              # ("saans band ho raha hai") filed
                              # ROUTINE; only "can't/cannot breathe"
                              # and past "saans band ho gaya" were
                              # covered. Negated forms ("not
                              # struggling to breathe", "saans band
                              # nahi ho raha") and breathing normally
                              # must not fire.
                              "cant breathe","can not breathe",
                              "couldn't breathe","couldnt breathe",
                              "unable to breathe","not able to breathe",
                              "struggling to breathe",
                              "saans band ho raha","saans band ho rahi",
                              "sans band ho raha","sans band ho rahi",
                              "saans rukne laga","saans rukne lagi",
                              "dam band ho raha","dam band ho rahi",
                              "سانس بند ہو رہا","سانس بند ہو رہی",
                              # Word-order synonym filed ROUTINE:
                              # "breathing difficulty" (= difficulty
                              # breathing). Bare "breathlessness"
                              # stays excluded: mild breathlessness
                              # after stairs is routine by design.
                              "breathing difficulty",
                              # Equivalent plain wordings filed ROUTINE
                              # although "shortness of breath" /
                              # "difficulty breathing" escalated:
                              # "short of breath", "breathing is
                              # difficult", Roman Urdu/Urdu-script
                              # "saans lene mein takleef". Bare
                              # "breathless" stays excluded (mild
                              # breathlessness after stairs is routine
                              # by design); negated forms ("not short
                              # of breath", "saans lene mein takleef
                              # nahi hai") must not fire.
                              "short of breath","breathing is difficult",
                              "difficult to breathe","very breathless",
                              "severely breathless","laboured breathing",
                              "labored breathing",
                              "saans lene mein takleef",
                              "saans lene mein dushwari",
                              "saans mein takleef",
                              "سانس لینے میں تکلیف"],
    "weakness_speech": ["weakness","speech problem","bol nahi","munh tedha","face droop","arm weak","کمزوری",
                        "slurred speech","speech is slurred","one side weak",
                        # Reversed word order filed ROUTINE: "speech
                        # slurred" / "slurring speech". Negated "speech
                        # is not slurred" must not fire.
                        "speech slurred","slurring speech",
                        "words are slurred","speech slurring",
                        "one-sided weakness","aik taraf kamzori",
                        "bolne mein mushkil","bolnay mein mushkil",
                        "haath kamzor","baazu kamzor","bazu kamzor","tang kamzor",
                        # "X mein kamzori" word order and bare "tongue/
                        # arm numb" filed ROUTINE; sudden-confusion
                        # Roman Urdu order ("confused ho gaya achanak")
                        # likewise. Bare "confused" stays excluded.
                        "baazu mein kamzori","bazu mein kamzori",
                        "haath mein kamzori","tang mein kamzori",
                        "taang mein kamzori","tongue numb","arm numb",
                        "leg numb","hand numb","face numb",
                        "confused ho gaya achanak",
                        "confused ho gayi achanak","achanak confused ho",
                        # Stroke-sign wordings that filed ROUTINE: face/mouth
                        # drooping, cannot move a limb, numbness, sudden
                        # confusion. Bare "confused" is excluded (medicine
                        # confusion is routine); negated forms ("arm is not
                        # numb", "baazu sunn nahi hai") must not fire.
                        "face drooping","face is drooping","facial droop",
                        "mouth drooping","mouth is drooping",
                        "cannot move","can't move","hila nahi sakta",
                        # Limb-not-moving word order filed ROUTINE
                        # ("haath nahi hil raha"); only "hila nahi
                        # sakta" was covered. Moving normally
                        # ("haath hil raha hai") must not fire.
                        "haath nahi hil raha","bazu nahi hil raha",
                        "baazu nahi hil raha","tang nahi hil rahi",
                        "taang nahi hil rahi",
                        # Urdu-script limb-not-moving and pair/paon
                        # Roman Urdu filed ROUTINE, although the
                        # bazu/tang Roman forms escalated. Moving
                        # normally ("بازو ہل رہا ہے") must not fire.
                        "pair nahi hil raha","paon nahi hil raha",
                        "paun nahi hil raha",
                        "بازو نہیں ہل رہا","ٹانگ نہیں ہل رہی",
                        "ہاتھ نہیں ہل رہا","پاؤں نہیں ہل رہا",
                        "بازو ہلا نہیں سکتی","ٹانگ ہلا نہیں سکتا",
                        "ٹانگ ہلا نہیں سکتی","ہاتھ ہلا نہیں سکتا",
                        "ہاتھ ہلا نہیں سکتی",
                        "hila nahi sakti","is numb","went numb","gone numb",
                        "numbness","sunn ho gaya","sunn ho gayi",
                        "sudden confusion","suddenly confused",
                        # Confusion word-order / severity variants and
                        # not-recognising-people filed ROUTINE. Bare
                        # "confused" stays excluded (medicine timing);
                        # negated forms ("no severe confusion",
                        # "achanak uljhan nahi hai") must not fire.
                        "confused suddenly","suddenly very confused",
                        "severe confusion","severely confused",
                        "confused and disoriented","suddenly disoriented",
                        "doesn't know where he is","doesn't know where she is",
                        "does not know where he is","does not know where she is",
                        "pehchan nahi raha","pehchan nahi rahi",
                        "achanak uljhan","achanak confuse",
                        "اچانک الجھن","شدید الجھن",
                        "پہچان نہیں رہا","پہچان نہیں رہی",
                        # Inability to speak in English filed ROUTINE
                        # (only Roman Urdu "bol nahi" was covered).
                        # Negated forms ("no trouble speaking") must
                        # not fire; clause-scoped negation handles them.
                        "cannot speak","can't speak","unable to speak",
                        "difficulty speaking","trouble speaking",
                        "words are not coming out","words not coming out",
                        "bola nahi ja raha","bola nahi ja rahi",
                        "بول نہیں سکتا","بول نہیں سکتی",
                        "بولا نہیں جا رہا",
                        # Sudden limb-weakness / numbness wordings filed
                        # ROUTINE (only the noun "weakness", "arm weak"
                        # and "is numb" were covered): "arm is suddenly
                        # weak", "face feels numb", "lips are numb",
                        # "cannot feel my arm". Limb/face-specific or
                        # sudden wording only, so ordinary tiredness
                        # ("feeling weak today") does not fire; negated
                        # forms ("not suddenly weak", "haath achanak
                        # kamzor nahi hai") must not fire.
                        "suddenly weak","suddenly became weak",
                        "arm feels weak","leg feels weak",
                        "hand feels weak","side feels weak",
                        "one side is weak","left side weak",
                        "right side weak","feels numb","are numb",
                        "feeling numb","feel numb",
                        "cannot feel my","can't feel my",
                        "cannot feel the","can't feel the",
                        "no feeling in my","has no feeling",
                        "achanak kamzor","haath sunn","baazu sunn",
                        "bazu sunn","tang sunn","chehra sunn",
                        "اچانک کمزور","ہاتھ سن","بازو سن",
                        "ٹانگ سن","چہرہ سن",
                        # Spelling / word-order variants of the same
                        # stroke signs filed ROUTINE: single-n "sun"
                        # numbness ("haath sun ho gaya"), "terha"
                        # spelling for a twisted face/mouth ("munh
                        # terha ho gaya"; only "tedha" was covered),
                        # adjective-first "drooping face", slurred
                        # speech as "zuban larkhara rahi hai" and
                        # "bolna mushkil ho raha hai" (only "bolne
                        # mein mushkil" was covered). Negated forms
                        # ("haath sun nahi hai", "munh terha nahi
                        # hua", "no drooping face") must not fire.
                        "haath sun","baazu sun","bazu sun",
                        "tang sun","taang sun","pair sun",
                        "chehra sun","munh sun",
                        "munh terha","chehra terha","munh tedha ho",
                        "drooping face","drooping mouth",
                        "zuban larkhara","zuban larkharai",
                        "bolna mushkil","bolna mushkil ho",
                        "منہ ٹیڑھا","چہرہ ٹیڑھا","زبان لڑکھڑا",
                        # Garbled / wrong-words speech filed ROUTINE
                        # (only slurred speech and words-not-coming-out
                        # were covered). Negated forms ("my speech is
                        # not garbled", "words are coming out fine")
                        # must not fire.
                        "garbled speech","speech is garbled",
                        "speech sounds garbled","words are garbled",
                        "words coming out wrong",
                        "words are coming out wrong",
                        "words coming out garbled",
                        "words are coming out garbled",
                        "words coming out mixed up",
                        "words are coming out mixed up",
                        # Jumbled / mixed-up / cannot-find-words speech
                        # filed ROUTINE (garbled and coming-out-mixed-up
                        # were covered). Negated forms ("words are not
                        # jumbled", "not mixing up my words", "alfaz
                        # ulat pulat nahi ho rahe") must not fire.
                        "words are coming out jumbled",
                        "words coming out jumbled",
                        "words are jumbled","jumbled words",
                        "speech is jumbled","jumbled speech",
                        "words are mixed up","mixing up my words",
                        "mixing up words","mixed up words",
                        "cannot find my words","can't find my words",
                        "cannot find the words","can't find the words",
                        "cannot find the right words",
                        "struggling to find words",
                        "words will not come out",
                        "words won't come out",
                        "talking nonsense",
                        "alfaz ulat pulat","lafz nahi mil rahe",
                        "alfaz nahi mil rahe",
                        "الفاظ الٹ پلٹ","لفظ نہیں مل رہے",
                        "الفاظ نہیں مل رہے",
                        # Limb-weakness word order / spelling variants
                        # filed ROUTINE (only "arm weak", "arm feels
                        # weak" and "tang kamzor" were covered): "arm
                        # is weak", "weak leg", "legs are weak",
                        # "taang kamzor" (double-a spelling), Urdu
                        # script limb + kamzor. Limb-specific only, so
                        # general tiredness ("I feel weak today") does
                        # not fire; negated forms ("arm is not weak",
                        # "no weak arm", "taang kamzor nahi hai") must
                        # not fire.
                        "arm is weak","leg is weak","hand is weak",
                        "arms are weak","legs are weak","hands are weak",
                        "weak arm","weak leg","weak hand",
                        "arms weak","legs weak","hands weak",
                        "taang kamzor","pair kamzor","paon kamzor",
                        "paun kamzor",
                        "بازو کمزور","ٹانگ کمزور","ہاتھ کمزور",
                        "پاؤں کمزور",
                        # Adjective-first numbness, copula side-weakness
                        # and drooped/uneven-face wordings filed ROUTINE
                        # (only "arm numb", "right side weak", "face
                        # drooping" and "uneven smile" were covered):
                        # "numb arm", "right side is weak", "weak left
                        # side", "face has drooped", "face looks
                        # uneven". Limb/face-specific only, so "numb
                        # with cold" does not fire; negated forms
                        # ("no numb arm", "right side is not weak",
                        # "face is not uneven") must not fire.
                        "numb arm","numb leg","numb hand","numb foot",
                        "numb face","numb arms","numb legs","numb hands",
                        "right side is weak","left side is weak",
                        "weak right side","weak left side",
                        "face has drooped","mouth drooped",
                        "mouth has drooped","face looks uneven",
                        "face is uneven","uneven face",
                        # One-sided face numbness in Roman Urdu /
                        # Urdu script filed ROUTINE, although
                        # "face numb on one side" and "chehra sunn"
                        # escalated: the aik-hissa/aik-taraf wording
                        # breaks the "chehra sunn" substring. Negated
                        # forms ("chehre ka aik hissa sunn nahi hai")
                        # must not fire.
                        "chehre ka aik hissa sunn",
                        "chehre ka ek hissa sunn",
                        "chehre ki aik taraf sunn",
                        "chehre ki ek taraf sunn",
                        "chehre ka aik side sunn",
                        "چہرے کا ایک حصہ سن",
                        "چہرے کی ایک طرف سن",
                        # Half-face / munh (mouth) and one-sided
                        # face-weakness variants of the same sign
                        # filed ROUTINE: "chehre ka aadha hissa
                        # sunn", "munh ka aik hissa sunn", "one side
                        # of face weak", "chehre ka aik hissa
                        # kamzor". Negated forms ("chehre ka aadha
                        # hissa sunn nahi hai", "one side of my face
                        # is not weak") must not fire.
                        "chehre ka aadha hissa sunn",
                        "chehre ki aadhi taraf sunn",
                        "chehra aadha sunn",
                        "munh ka aik hissa sunn",
                        "munh ka ek hissa sunn",
                        "munh ki aik taraf sunn",
                        "munh ki ek taraf sunn",
                        "munh ka aadha hissa sunn",
                        "chehre ki dahini taraf sunn",
                        "chehre ki bayein taraf sunn",
                        "chehre ki baayein taraf sunn",
                        "چہرے کا آدھا حصہ سن",
                        "منہ کا ایک حصہ سن",
                        "منہ کی ایک طرف سن",
                        "one side of face weak",
                        "one side of my face is weak",
                        "one side of the face is weak",
                        "half face weak","half of face weak",
                        "half of my face is weak",
                        "face weak on one side",
                        "chehre ka aik hissa kamzor",
                        "chehre ka ek hissa kamzor",
                        "chehre ki aik taraf kamzor",
                        "chehre ka aadha hissa kamzor",
                        "munh ka aik hissa kamzor",
                        "چہرے کا ایک حصہ کمزور",
                        "چہرے کا آدھا حصہ کمزور",
                        # Copula/feels face-weakness and crooked-smile
                        # wordings filed ROUTINE (only "one side of my
                        # face is weak" / "uneven smile" were covered):
                        # "one side of face is weak", "face feels weak",
                        # "chehra kamzor", "smile looks crooked".
                        # Negated forms ("face is not weak", "chehra
                        # kamzor nahi hai", "no crooked smile") must
                        # not fire.
                        "one side of face is weak",
                        "face is weak on one side",
                        "face feels weak","face is weak",
                        "chehra kamzor","munh kamzor","چہرہ کمزور",
                        "smile is crooked","smile looks crooked",
                        "crooked smile","muskarahat tedhi",
                        "muskurahat tedhi",
                        # Mouth/smile droops and face/mouth tilted
                        # to one side (Roman Urdu / Urdu script)
                        # filed ROUTINE, although "face droops"
                        # escalated: "mouth droops on one side",
                        # "chehra aik taraf jhuk gaya". Negated
                        # forms ("mouth does not droop", "chehra
                        # aik taraf jhuk nahi gaya") must not fire.
                        "mouth droops","smile droops",
                        "chehra aik taraf jhuk gaya",
                        "chehra ek taraf jhuk gaya",
                        "munh aik taraf jhuk gaya",
                        "munh ek taraf jhuk gaya",
                        "چہرہ ایک طرف جھک گیا",
                        "منہ ایک طرف جھک گیا",
                        # Sagging / lopsided face wordings and
                        # Roman Urdu / Urdu-script latak (hanging)
                        # without "aik taraf" filed ROUTINE,
                        # although "face droops" and "chehra aik
                        # taraf latak gaya" escalated: "face
                        # sagging on one side", "lopsided smile",
                        # "smile only on one side", "chehra latak
                        # gaya". Negated forms ("face is not
                        # sagging", "no lopsided smile", "chehra
                        # latak nahi gaya") must not fire.
                        "face sagging","face is sagging",
                        "face sagged","mouth sagging",
                        "cheek sagging","cheek is drooping",
                        "cheek droops","lip droops",
                        "lips drooping","lopsided face",
                        "lopsided smile","face looks lopsided",
                        "smile looks lopsided",
                        "smile only on one side",
                        "smile is only on one side",
                        "chehra latak gaya","munh latak gaya",
                        "chehre ka aik hissa latak gaya",
                        "chehre ka ek hissa latak gaya",
                        "muskarahat aik taraf",
                        "muskurahat aik taraf",
                        "چہرہ لٹک گیا","منہ لٹک گیا",
                        # Sudden numbness with achanak inserted filed
                        # ROUTINE ("haath achanak sun ho gaya") although
                        # "haath sun" escalated; the adverb broke the
                        # substring. Negated forms must not fire.
                        "haath achanak sun","baazu achanak sun",
                        "bazu achanak sun","taang achanak sun",
                        "tang achanak sun","pair achanak sun",
                        "chehra achanak sun","munh achanak sun",
                        "haath mein achanak sunpan",
                        "baazu mein achanak sunpan",
                        "ہاتھ اچانک سن","بازو اچانک سن",
                        "ٹانگ اچانک سن","پاؤں اچانک سن",
                        "چہرہ اچانک سن"],
    # Sudden vision-loss wordings filed ROUTINE with a normal reading
    # (only "vision loss" / "cannot see" were covered): "went blind
    # in one eye", "vision went black", "can't see from my left eye".
    # Escalation only, no diagnosis; negated forms ("no sudden vision
    # loss", "dikhai band nahi hua"), mild blurriness and long-standing
    # blindness since childhood must not fire, so bare "blind" is
    # excluded and the sudden/lost wording is stated.
    "vision_loss": ["vision loss","cannot see","nazar nahi","blurred vision severe",
                        "dhundla dikhai","dhundla nazar","double vision",
                        "aankhon ke samne andhera","aankhon ke saamne andhera",
                        "نظر نہیں آ رہا","نظر نہیں آ رہی","دکھائی نہیں دے رہا",
                        "دکھائی نہیں دے رہی","نظر ختم ہو گئی",
                        "sudden vision loss","suddenly lost vision",
                        "lost my vision","lost vision in",
                        "vision went black","vision has gone",
                        "vision is gone","went blind","gone blind",
                        "sudden blindness","suddenly blind",
                        "i can't see","i can not see",
                        "can't see from","can't see in my",
                        "can't see out of","unable to see",
                        "dikhai band","nazar band ho",
                        "achanak dikhai nahi","achanak nazar",
                        "dikhai nahi de raha","dikhai nahi de rahi",
                        "اچانک نظر بند","دکھائی بند","نظر بند ہو گئی",
                        "اچانک دکھائی نہیں",
                        "achanak andha","achanak andhi","nazar chali gayi",
                        "nazar chali gai","nazar khatam ho gayi",
                        "اچانک اندھا ہو گیا","اچانک اندھی ہو گئی",
                        # One-eye blurred vision filed ROUTINE. The
                        # one-eye wording is stated, so ordinary mild
                        # blurriness in both eyes still does not fire;
                        # negated forms ("aik aankh se dhundla nahi
                        # dikh raha") must not fire.
                        "blurry in one eye","one eye is blurry",
                        "one eye vision blurry","vision blurry in one eye",
                        "aik aankh se dhundla","aik aankh se nazar dhundli",
                        "aik aankh ki nazar dhundli",
                        "ek aankh se dhundla","ek aankh se nazar dhundli",
                        # Sudden blurred vision / vision lost in one
                        # eye filed ROUTINE; gradual both-eye blur
                        # still does not fire.
                        "sudden blurred vision","suddenly blurred vision",
                        "vision blurred suddenly","vision suddenly blurred",
                        "vision lost in one eye","one eye vision lost",
                        "vision lost",
                        # "Blurry" (not "blurred") sudden-vision forms
                        # filed ROUTINE; gradual both-eye blur still
                        # does not fire.
                        "sudden blurry vision","suddenly blurry vision",
                        "vision blurry suddenly","vision suddenly blurry",
                        "vision went blurry suddenly",
                        "vision went suddenly blurry",
                        # Roman Urdu double vision ("dohri nazar"),
                        # sudden-darkening ("aankhon ke aage
                        # andhera", "sab kala nazar", "everything
                        # went dark", "vision blacked out") and
                        # reversed sudden-blur wordings filed ROUTINE,
                        # although English "double vision" / "vision
                        # went black" escalated. Negated forms
                        # ("dohri nazar nahi hai", "everything did not
                        # go dark") must not fire.
                        "dohri nazar","dohari nazar","دوہری نظر",
                        "aankhon ke aage andhera",
                        "aankhon ke age andhera",
                        "آنکھوں کے آگے اندھیرا",
                        "sab kala nazar","sab kaala nazar",
                        "everything went dark","everything goes dark",
                        "vision blacked out",
                        "nazar dhundli ho gayi achanak",
                        "achanak nazar dhundli",
                        "suddenly everything looks blurry",
                        "suddenly everything looks blurred",
                        # "Vision went dark" / "everything went black"
                        # and singular-eye / Urdu-script andhera
                        # filed ROUTINE, although "vision went
                        # black" / "everything went dark" escalated.
                        # Negated forms ("vision did not go dark",
                        # "aankh ke saamne andhera nahi aaya") do
                        # not match; a room going dark does not fire.
                        "vision went dark","everything went black",
                        "aankh ke saamne andhera",
                        "aankh ke samne andhera",
                        "آنکھوں کے سامنے اندھیرا",
                        "آنکھ کے سامنے اندھیرا"],
    # Thunderclap / bursting-head wordings filed ROUTINE with a normal
    # reading (only "severe/worst headache" and shadeed sar dard were
    # covered). Escalation only, no diagnosis; negated forms ("no
    # thunderclap headache", "sar phat nahi raha") and a mild headache
    # must not fire, so bare "headache"/"sar dard" are excluded.
    "severe_headache": ["severe headache","worst headache","shadeed sir dard","شدید سر درد",
                        "shadeed sar dard","sar mein shadeed dard",
                        "thunderclap headache","headache like a thunderclap",
                        "explosive headache","headache came on suddenly",
                        "head feels like it is bursting",
                        "head feels like bursting","head is about to burst",
                        "sar phat raha","sar phatne wala","sar phat jayega",
                        "سر پھٹ رہا","سر پھٹنے والا"],
    # About-to-faint / feeling faint filed ROUTINE with a normal
    # reading (only a completed faint was covered). Escalation only,
    # no diagnosis; negated forms ("not feeling faint", "behosh hone
    # wala nahi hoon") and mild light-headedness must not fire, so
    # bare "dizzy"/"lightheaded" are excluded.
    "fainting": ["fainted","fainting","behosh","بے ہوش","collapsed",
                 "passed out","blacked out","faint ho gaya","faint ho gayi",
                 "about to faint","going to faint","feel like fainting",
                 "feeling like fainting","feeling faint","feel faint",
                 "feels faint","about to pass out","going to pass out",
                 "about to collapse","going to collapse",
                 "almost fainted","nearly fainted",
                 "almost passed out","nearly passed out",
                 "behosh hone wala","behosh hone wali",
                 "girne wala hoon","girne wali hoon",
                 # Future/modal faint ("I feel like I will faint",
                 # "I might faint", "gir jaunga") filed ROUTINE;
                 # only about/going-to forms were covered. Negated
                 # "will not faint" / "gir nahi jaunga" do not
                 # contain these phrases and must not fire.
                 "will faint","might faint","may faint",
                 "will pass out","might pass out","may pass out",
                 "will collapse","might collapse","may collapse",
                 "gir jaunga","gir jaungi",
                 "بے ہوش ہونے والا","بے ہوش ہونے والی",
                 "گرنے والا ہوں","گرنے والی ہوں",
                 "گر جاؤں گا","گر جاؤں گی"],
    # Other plainly-emergency reports filed ROUTINE: vomiting blood
    # and a seizure/fit. Escalation only, no diagnosis; negated forms
    # ("no vomiting blood", "khoon ki ulti nahi hui") must not fire.
    # "blood in my vomit" / coffee-ground vomit wordings filed ROUTINE
    # with a normal reading (only "vomiting blood" was covered).
    # Escalation only, no diagnosis; negated forms ("no blood in my
    # vomit", "ulti mein khoon nahi hai") and mild nausea / drinking
    # coffee must not fire.
    "vomiting_blood": ["vomiting blood","vomited blood","throwing up blood",
                       "threw up blood","vomited up blood",
                       "blood in my vomit","blood in the vomit",
                       "blood in vomit","blood in my vomiting",
                       "bloody vomit","vomit has blood",
                       "coffee ground vomit","coffee-ground vomit",
                       "coffee grounds vomit","coffee ground vomiting",
                       "vomit looks like coffee grounds",
                       "vomited coffee ground","coffee ground material",
                       "coffee grounds material",
                       "ulti mein coffee jaisa kala",
                       "ulti main coffee jaisa kala",
                       "khoon ki ulti","ulti mein khoon",
                       "ulti main khoon","ulti ke saath khoon",
                       "خون کی الٹی","الٹی میں خون",
                       # Adjective forms ("blood-stained vomit",
                       # "khoon wali ulti") filed ROUTINE; only
                       # "bloody vomit" / "blood in vomit" were
                       # covered. Negated forms ("no blood-stained
                       # vomit", "khoon wali ulti nahi hui") and
                       # plain vomiting must not fire.
                       "blood-stained vomit","blood stained vomit",
                       "vomit is bloody","khoon wali ulti",
                       "ulti khoon wali","خون والی الٹی",
                       # Clot forms ("blood clots in vomit",
                       # "khoon ke lothre ulti mein") filed ROUTINE;
                       # only "vomiting blood clots" matched.
                       # Negated forms must not fire.
                       "blood clots in vomit",
                       "blood clots in my vomit",
                       "blood clots in the vomit",
                       "khoon ke lothre ulti mein",
                       "ulti mein khoon ke lothre",
                       "الٹی میں خون کے لوتھڑے"],
    # Convulsion wordings filed ROUTINE with a normal reading (only
    # "seizure" / "had a fit" / "dora para" were covered):
    # "he is convulsing", "shaking uncontrollably", "mirgi ka dora"
    # without "para". Escalation only, no diagnosis; negated forms
    # ("no convulsions", "mirgi ka dora nahi para") and mild
    # shivering/trembling must not fire, so bare "shaking"/"kaanp"
    # are excluded and the uncontrollable/convulsion wording is stated.
    "seizure": ["seizure","had a fit","dora para","dora pada","دورہ پڑا",
                "convulsing","convulsions","convulsion","convulsive",
                "shaking uncontrollably","uncontrollable shaking",
                "body is jerking","jerking movements",
                "mirgi ka dora","mirgi ka attack",
                # "daura" transliteration of the same word filed
                # ROUTINE ("mirgi ka daura para hai"); negated
                # "mirgi ka daura nahi para" must not fire.
                "daura para","daura pada","mirgi ka daura",
                "jhatke aa rahe","jhatke lag rahe",
                # Completed-episode forms filed ROUTINE: "dora par
                # gaya hai" / "jhatke aa gaye" (only the para/pada
                # and present-tense jhatke forms were covered).
                # Negated "dora nahi para" / "jhatke nahi aaye" must
                # not fire.
                "dora par gaya","dora pad gaya","daura par gaya",
                "daura pad gaya","jhatke aa gaye","jhatke lag gaye",
                "دورہ پڑ گیا","جھٹکے آ گئے",
                "مرگی کا دورہ","جھٹکے آ رہے",
                # "fits" wordings filed ROUTINE (only "had a fit"
                # was covered): present/completed and Roman Urdu
                # forms. Bare "fits" is excluded ("shirt fits
                # well"); negated "fits nahi par rahe" must not fire.
                "having a fit","having fits","fits par rahe",
                "fits par gaye","fit par raha","fits aa rahe",
                "fit aa raha",
                # "Doura" transliteration of the same word filed
                # ROUTINE ("doura par gaya tha"); only the dora/daura
                # spellings were covered. Negated "doura nahi para"
                # must not fire.
                "doura para","doura pada","doura par gaya",
                "doura pad gaya","mirgi ka doura",
                # Present-continuous forms filed ROUTINE ("daura
                # par raha hai"); only completed para/par-gaya
                # forms were covered. Negated "daura nahi par
                # raha" does not match and must not fire.
                "daura par raha","daura pad raha",
                "dora par raha","dora pad raha",
                "doura par raha","doura pad raha",
                "دورہ پڑ رہا","دورہ پڑ رہی"],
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
                        "خون رک نہیں رہا",
                        # Spurting/spraying/gushing (arterial-type) bleeding
                        # filed ROUTINE: only heavy/not-stopping wording
                        # was covered. Blood must be stated, so spraying
                        # water/paint does not fire; negated forms
                        # ("no spurting blood", "khoon phawware ki tarah
                        # nahi nikal raha") must not.
                        "spurting blood","blood is spurting",
                        "blood spurting","blood is spraying",
                        "blood spraying","spraying blood",
                        "arterial bleeding","blood pumping out",
                        "blood is pumping out","blood gushing",
                        "gushing blood","blood is gushing",
                        "khoon phawware","khoon fawware","خون فوارے",
                        # "khoon band nahi ho raha" / "khoon nahi ruk
                        # raha" word orders filed ROUTINE; only "khoon
                        # ruk nahi raha" was covered. Bleeding that
                        # stopped ("khoon band ho gaya hai") must not.
                        "khoon band nahi ho raha","khoon band nahi ho rahi",
                        "khoon nahi ruk raha","khoon nahi band ho raha",
                        # Unstoppable/heavy gum bleeding filed ROUTINE:
                        # only contiguous "bleeding heavily/will not
                        # stop" was covered, so the gum word orders
                        # missed. Bare/stopped gum bleeding and
                        # negated forms must not fire; Urdu will-not-
                        # stop forms keep "nahi"/"نہیں" inside phrase.
                        "bleeding from my gums will not stop",
                        "bleeding from my gums won't stop",
                        "bleeding from my gums is not stopping",
                        "bleeding from my gums not stopping",
                        "bleeding from gums will not stop",
                        "bleeding from gums won't stop",
                        "bleeding from gums is not stopping",
                        "blood from my gums will not stop",
                        "blood from my gums won't stop",
                        "blood from my gums is not stopping",
                        "gums are bleeding a lot","gums bleeding a lot",
                        "masoodon se khoon ruk nahi raha",
                        "masoodon se khoon band nahi ho raha",
                        "masoodon se bohat khoon","masoodon se zyada khoon",
                        "khoon masoodon se aa raha hai aur ruk nahi raha",
                        "مسوڑوں سے خون رک نہیں رہا",
                        "مسوڑوں سے بہت خون","مسوڑوں سے زیادہ خون",
                        "مسوڑوں سے خون آ رہا ہے اور رک نہیں رہا",
                        # "gums are bleeding and ..." / "gums won't
                        # stop bleeding" / prolonged and khoon-before-
                        # bohat orders filed ROUTINE (same gap fixed
                        # for nose bleeding). Little/stopped/negated
                        # gum bleeding must not fire.
                        "gums are bleeding and won't stop",
                        "gums are bleeding and will not stop",
                        "gums are bleeding and is not stopping",
                        "gums won't stop bleeding",
                        "gums will not stop bleeding",
                        "gums have been bleeding for half an hour",
                        "gums have been bleeding for 30 minutes",
                        "gums have been bleeding for thirty minutes",
                        "gums have been bleeding for 20 minutes",
                        "gums have been bleeding for twenty minutes",
                        "gums have been bleeding for an hour",
                        "masoodon se khoon bohat aa raha",
                        "masoodon se khoon boht aa raha",
                        "masoodon se khoon zyada aa raha",
                        "مسوڑوں سے خون بہت آ رہا",
                        "مسوڑوں سے خون زیادہ آ رہا"],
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
                   "مرنا چاہتا","مرنا چاہتی",
                   "khudkashi karna","khudkashi ka khayal",
                   "apni jaan lena chahta","apni jaan lena chahti",
                   # Thinking-of / wanting-to forms and the English
                   # loanword in Roman Urdu filed ROUTINE: only
                   # "khudkushi karna / ka khayal" were covered.
                   "khudkushi ka soch","khudkushi karne",
                   "khudkashi ka soch","khudkashi karne",
                   "suicide karna","suicide ka khayal",
                   "suicide ka soch","khud ko khatam",
                   "zindagi khatam karna","khud ko maar",
                   "jeene ka dil nahi","zinda nahi rehna",
                   "خودکشی کا سوچ","خود کو ختم","زندگی ختم کرنا",
                   "جینے کا دل نہیں"],
    # Severe allergic-reaction signs (airway/lip/tongue swelling,
    # cannot swallow) filed ROUTINE with a normal reading. Escalation
    # only, no diagnosis; a mild rash and negated forms ("no throat
    # swelling", "gala sooja nahi hai") must not fire. The swollen
    # adjective forms ("face is swollen", "lips are swollen",
    # "swollen tongue") also filed ROUTINE while the swelling verb
    # forms escalated, so both wordings are stated.
    "severe_allergic_reaction": ["severe allergic reaction","anaphylaxis",
                   "anaphylactic","throat swelling","throat is swelling",
                   "throat swollen","throat is swollen","swollen throat",
                   "throat closing","throat is closing",
                   "lips swelling","lips are swelling","lips swollen",
                   "lips are swollen","swollen lips",
                   "tongue swelling","tongue is swelling","tongue swollen",
                   "tongue is swollen","swollen tongue",
                   "face is swelling","face swelling","face is swollen",
                   "face swollen","swollen face",
                   # "Swelling of ..." noun forms filed ROUTINE
                   # ("swelling of lips and tongue", "swelling of the
                   # tongue") although the verb forms escalated.
                   "swelling of lips","swelling of the lips",
                   "swelling of my lips","swelling of tongue",
                   "swelling of the tongue","swelling of my tongue",
                   "swelling of face","swelling of the face",
                   "swelling of my face","swelling of throat",
                   "swelling of the throat","swelling of my throat",
                   # Singular "lip swelling", past-tense "swelled up"
                   # and the "honth" spelling filed ROUTINE although
                   # "lips swelling" / "hont sooj" escalated.
                   "lip swelling","lip is swelling","lip swollen",
                   "swollen lip","lips swelled","lip swelled",
                   "swelling lips","swelling lip","swelling tongue",
                   "swelling face","swelling throat",
                   "tongue swelled","face swelled","throat swelled",
                   "honth sooj",
                   "cannot swallow","can't swallow",
                   "gala sooj","galla sooj","hont sooj","zuban sooj",
                   "zubaan sooj","chehra sooj","gala band ho raha",
                   # "zabaan/zaban" spellings and the "jeebh" synonym
                   # for tongue filed ROUTINE although "zuban sooj"
                   # escalated; negated forms must not fire.
                   "zabaan sooj","zaban sooj","jeebh sooj",
                   # Mouth/cheek swelling filed ROUTINE although
                   # lip/tongue/face swelling escalated; negated
                   # forms ("mouth is not swollen", "munh sooja
                   # nahi hai") must not fire.
                   "mouth swelling","mouth is swelling",
                   "mouth swollen","mouth is swollen",
                   "swollen mouth","swelling of mouth",
                   "swelling of the mouth","swelling of my mouth",
                   "cheek swelling","cheeks swelling",
                   "cheek is swelling","cheeks are swelling",
                   "cheek swollen","cheeks swollen",
                   "cheek is swollen","cheeks are swollen",
                   "swollen cheek","swollen cheeks",
                   "swelling of cheeks","swelling of the cheeks",
                   "munh sooj","mooh sooj","gaal sooj",
                   # Neck/jaw swelling and "has/have swollen" forms
                   # for the sites above filed ROUTINE although the
                   # present-tense forms escalated; negated forms
                   # ("neck is not swollen", "gardan sooji nahi
                   # hai") must not fire.
                   "neck swelling","neck is swelling",
                   "neck swollen","neck is swollen","swollen neck",
                   "neck has swollen","swelling of neck",
                   "swelling of the neck","swelling of my neck",
                   "swelling in neck","swelling in my neck",
                   "jaw swelling","jaw is swelling",
                   "jaw swollen","jaw is swollen","swollen jaw",
                   "jaw has swollen","swelling of jaw",
                   "swelling of the jaw","swelling of my jaw",
                   "throat has swollen","lips have swollen",
                   "lip has swollen","tongue has swollen",
                   "face has swollen","mouth has swollen",
                   "cheek has swollen","cheeks have swollen",
                   "gardan sooj","jabda sooj","jabra sooj",
                   # "Swelling in/around my ..." and Roman Urdu
                   # "X mein soojan" (swelling in X) filed ROUTINE
                   # although "swelling of my ..." escalated; negated
                   # forms ("no swelling in my lips", "munh mein
                   # soojan nahi hai") must not fire.
                   "swelling in my lips","swelling in my lip",
                   "swelling in my tongue","swelling in my face",
                   "swelling in my throat","swelling in my mouth",
                   "swelling in my cheek","swelling in my cheeks",
                   "swelling in my jaw",
                   "swelling around my lips","swelling around my lip",
                   "swelling around my tongue",
                   "swelling around my face",
                   "swelling around my throat",
                   "swelling around my mouth",
                   "swelling around my cheek",
                   "swelling around my cheeks",
                   "swelling around my jaw",
                   "munh mein soojan","mooh mein soojan",
                   "gaal mein soojan","hont mein soojan",
                   "honth mein soojan","gardan mein soojan",
                   "zuban mein soojan","zabaan mein soojan",
                   "chehra mein soojan","gala mein soojan",
                   "jabda mein soojan","jeebh mein soojan",
                   "منہ میں سوجن","گال میں سوجن","ہونٹ میں سوجن",
                   "گردن میں سوجن","زبان میں سوجن","چہرے میں سوجن",
                   "گلہ میں سوجن","جبڑے میں سوجن",
                   # Swelling that has started / is getting worse
                   # and Roman Urdu "X par soojan aa gayi" /
                   # "soojan badh rahi" filed ROUTINE although the
                   # present-tense forms escalated; negated forms
                   # ("lips have not started swelling", "honton par
                   # soojan nahi aayi") must not fire.
                   "lips have started swelling",
                   "lip has started swelling",
                   "tongue has started swelling",
                   "face has started swelling",
                   "throat has started swelling",
                   "mouth has started swelling",
                   "cheeks have started swelling",
                   "neck has started swelling",
                   "jaw has started swelling",
                   "swelling has started in my lips",
                   "swelling has started in my tongue",
                   "swelling has started in my face",
                   "swelling has started in my throat",
                   "swelling has started in my mouth",
                   "swelling is getting worse in my lips",
                   "swelling is getting worse in my throat",
                   "swelling is increasing in my lips",
                   "swelling is increasing in my throat",
                   "honton par soojan aa","hont par soojan aa",
                   "chehre par soojan aa","munh par soojan aa",
                   "gaal par soojan aa","gardan par soojan aa",
                   "gale mein soojan badh","munh mein soojan badh",
                   "chehre par soojan badh","honton par soojan badh",
                   "ہونٹوں پر سوجن آ","چہرے پر سوجن آ",
                   "منہ پر سوجن آ","گلہ میں سوجن بڑھ",
                   # "X feels swollen" and throat-tightness forms
                   # filed ROUTINE although "X is swollen" escalated;
                   # negated forms ("tongue does not feel swollen",
                   # "no throat tightness") must not fire. Site-
                   # specific, so an ankle that feels swollen does
                   # not read as an airway sign.
                   "tongue feels swollen","lips feel swollen",
                   "lip feels swollen","face feels swollen",
                   "throat feels swollen","mouth feels swollen",
                   "cheek feels swollen","cheeks feel swollen",
                   "neck feels swollen","jaw feels swollen",
                   "throat feels tight","throat tightness",
                   "tight throat","gala tang","gale mein tangi",
                   "گلہ تنگ","گلہ میں تنگی",
                   # "Puffy / puffing up" and Roman Urdu "X phool
                   # gaya" (site has swollen up) filed ROUTINE
                   # although "X is swollen" escalated; negated
                   # forms ("lips are not puffy", "chehra phool
                   # nahi gaya") and a non-airway site ("ankle is
                   # puffy") must not fire. Site-specific only.
                   "lips are puffy","lip is puffy","puffy lips",
                   "puffy lip","face is puffy","puffy face",
                   "tongue is puffy","puffy tongue",
                   "cheeks are puffy","cheek is puffy",
                   "puffy cheeks","puffy cheek","mouth is puffy",
                   "puffy mouth","throat is puffy","puffy throat",
                   "neck is puffy","jaw is puffy",
                   "face is puffing up","lips are puffing up",
                   "cheeks are puffing up","tongue is puffing up",
                   "lips puffed up","lip puffed up",
                   "face puffed up","tongue puffed up",
                   "cheeks puffed up","mouth puffed up",
                   "chehra phool","hont phool","honth phool",
                   "munh phool","gaal phool","zuban phool",
                   "gala phool","gardan phool",
                   "چہرہ پھول","ہونٹ پھول","منہ پھول","گال پھول",
                   "زبان پھول","گلہ پھول",
                   # "Enlarged / getting bigger" for an airway site
                   # and throat/airway narrowing filed ROUTINE
                   # although "X is swollen" escalated; negated
                   # forms ("tongue is not enlarged", "zuban badi
                   # nahi hui") and a non-airway site ("ankle is
                   # enlarged") must not fire. Site-specific only.
                   "tongue is enlarged","enlarged tongue",
                   "tongue has enlarged","tongue enlarged",
                   "lips are enlarged","enlarged lips",
                   "lip is enlarged","enlarged lip",
                   "face is enlarged","enlarged face",
                   "throat is enlarged","mouth is enlarged",
                   "cheeks are enlarged","cheek is enlarged",
                   "neck is enlarged","jaw is enlarged",
                   "tongue is getting bigger",
                   "lips are getting bigger",
                   "lip is getting bigger",
                   "face is getting bigger",
                   "throat is getting bigger",
                   "mouth is getting bigger",
                   "cheeks are getting bigger",
                   "neck is getting bigger",
                   "jaw is getting bigger",
                   "tongue too big for my mouth",
                   "tongue is too big for my mouth",
                   "tongue does not fit in my mouth",
                   "throat is narrowing","throat narrowing",
                   "airway is narrowing","airway narrowing",
                   "airway is closing","airway closing",
                   "throat is getting narrower",
                   "airway is getting narrower",
                   "zuban badi ho","zabaan badi ho",
                   "jeebh badi ho","hont bare ho",
                   "honth bare ho","chehra bada ho",
                   "munh bada ho","gaal bare ho",
                   "زبان بڑی ہو","ہونٹ بڑے ہو","چہرہ بڑا ہو",
                   "nigal nahi sakta","nigal nahi sakti",
                   # Blocked-airway / cannot-swallow-saliva wordings
                   # filed ROUTINE although "airway is closing" and
                   # "cannot swallow my saliva" escalated; negated
                   # forms ("no airway blockage", "airway is not
                   # blocked", "saliva is not dripping") must not
                   # fire. Escalation only, no diagnosis.
                   "airway is blocked","airway blocked",
                   "airway blockage","throat is blocked",
                   "throat blocked","throat blockage",
                   "saliva is dripping","saliva dripping",
                   "drool is dripping","saliva is flowing out",
                   "thook nigla nahi ja raha",
                   "thook bahar gir raha","thook beh raha",
                   "saans ki naali band","sans ki naali band",
                   "gala band lag raha","gala band lag rahi",
                   "سانس کی نالی بند","تھوک نگلا نہیں جا رہا",
                   "گلہ سوج","ہونٹ سوج","زبان سوج","چہرہ سوج","گلہ بند",
                   "جیبھ سوج","منہ سوج","گال سوج","گردن سوج","جبڑا سوج",
                   # Adverb/whole-site swelling and unable-to-swallow
                   # forms filed ROUTINE although "tongue is swollen"
                   # and "cannot swallow" escalated: "tongue is
                   # suddenly swollen", "swelling of my whole face",
                   # "unable to swallow water". Site-specific, so a
                   # suddenly swollen ankle does not fire; negated
                   # forms ("tongue is not suddenly swollen", "not
                   # unable to swallow") must not fire.
                   "tongue is suddenly swollen",
                   "lips are suddenly swollen",
                   "lip is suddenly swollen",
                   "face is suddenly swollen",
                   "throat is suddenly swollen",
                   "mouth is suddenly swollen",
                   "cheeks are suddenly swollen",
                   "cheek is suddenly swollen",
                   "neck is suddenly swollen",
                   "jaw is suddenly swollen",
                   "swelling of my whole face",
                   "swelling of the whole face",
                   "swelling of whole face",
                   "whole face has swollen",
                   "unable to swallow","not able to swallow",
                   "zuban achanak sooj","zabaan achanak sooj",
                   "jeebh achanak sooj","hont achanak sooj",
                   "honth achanak sooj","chehra achanak sooj",
                   "gala achanak sooj","munh achanak sooj",
                   "paani nahi nigal sakta",
                   "paani nahi nigal sakti",
                   "pani nahi nigal sakta",
                   "pani nahi nigal sakti",
                   "زبان اچانک سوج","چہرہ اچانک سوج",
                   "ہونٹ اچانک سوج","گلہ اچانک سوج",
                   "منہ اچانک سوج","پانی نگل نہیں سکتا",
                   "پانی نگل نہیں سکتی"],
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
                   "zehar kha","zehar pi liya",
                   # "zeher" transliteration filed ROUTINE
                   # ("zeher kha liya hai"); an ingestion verb is
                   # still required, so bare/metaphorical "zeher"
                   # and "zeher nahi khaya" do not fire.
                   "zeher kha","zeher pi liya","zeher pee liya",
                   "goli zyada kha",
                   "goliyan zyada kha","zyada goliyan kha",
                   "zyada goli kha","dawai zyada le li",
                   "dawai zyada kha","زہر کھا","زہر پی",
                   "گولی زیادہ کھا","دوائی زیادہ",
                   # Named substances / pill types: the modifier broke
                   # the contiguous phrases above ("ate rat poison",
                   # "too many sleeping pills" filed ROUTINE). An
                   # ingestion verb is required, so cleaning with
                   # bleach or rat poison in a cupboard does not fire.
                   "ate rat poison","took rat poison",
                   "swallowed rat poison","eaten rat poison",
                   "swallowed bleach","swallow bleach","drank bleach",
                   "swallowed detergent","drank detergent",
                   "drank kerosene","swallowed kerosene",
                   "drank petrol","swallowed petrol",
                   "ate pesticide","swallowed pesticide",
                   "swallowed insecticide","drank insecticide",
                   "drank cleaning liquid","swallowed cleaning liquid",
                   "too many sleeping pills","too many sleeping tablets",
                   "too many painkillers",
                   "swallowed a whole bottle of medicine",
                   "bleach pi liya","bleach pee liya",
                   "mitti ka tel pi liya","mitti ka tel pee liya",
                   "choohay maar dawa kha","chohe maar dawa kha",
                   "بلیچ پی لیا","چوہے مار دوا کھا",
                   # Wrong-medicine / accidental double-dose forms filed
                   # ROUTINE ("took the wrong medicine", "dawa double
                   # le li"). An accident/wrong marker is required, so
                   # two tablets taken as prescribed does not fire;
                   # negated forms must not fire either.
                   "took the wrong medicine","taken the wrong medicine",
                   "took wrong medicine","took the wrong tablet",
                   "took the wrong pill","wrong medicine by mistake",
                   "accidentally took two tablets",
                   "accidentally took two pills",
                   "took two tablets by mistake",
                   "took two pills by mistake",
                   "took an extra tablet by mistake",
                   "ghalat dawa le li","ghalat dawai le li",
                   "ghalat goli le li","ghalti se do goliyan",
                   "do goliyan ghalti se","ghalti se do goli",
                   "dawa double le li","dawai double le li",
                   "double dawa le li","double dawai le li",
                   "zyada dawa le li","zyada dawai le li",
                   "غلط دوائی لے لی","غلط دوا لے لی",
                   "دوائی ڈبل لے لی","غلطی سے دو گولیاں"],
    # Coughing up blood filed ROUTINE with a normal reading (only
    # vomiting blood was covered). Escalation only, no diagnosis;
    # negated forms ("no coughing blood", "khansi mein khoon nahi
    # aa raha") and a plain mild cough must not fire.
    "coughing_blood": ["coughing up blood","coughing blood",
                   "coughed up blood","coughed blood",
                   "blood in my cough","blood when i cough",
                   "khoon ki khansi","khansi mein khoon",
                   "khansi main khoon","khansi ke saath khoon",
                   "کھانسی میں خون","خون کی کھانسی",
                   # Sputum forms ("bloody sputum", "blood in
                   # sputum", "khoon wala balgham") and the
                   # clinical word haemoptysis filed ROUTINE;
                   # only cough-worded forms were covered.
                   # Negated forms ("no bloody sputum",
                   # "balgham mein khoon nahi hai") and a plain
                   # cough / clear sputum must not fire.
                   "bloody sputum","blood in sputum",
                   "blood in my sputum","blood in the sputum",
                   "blood-stained sputum","blood stained sputum",
                   "sputum is bloody","haemoptysis","hemoptysis",
                   "khoon wala balgham","balgham mein khoon",
                   "balgham main khoon","بلغم میں خون",
                   "خون والا بلغم",
                   # Clot forms ("blood clots in sputum",
                   # "khoon ke lothre balgham mein") filed ROUTINE.
                   "blood clots in sputum",
                   "blood clots in my sputum",
                   "blood clots in the sputum",
                   "khoon ke lothre balgham mein",
                   "بلغم میں خون کے لوتھڑے"],
    # Blood in urine or stool / black stools filed ROUTINE with a
    # normal reading. Escalation only, no diagnosis; negated forms
    # ("no blood in urine", "peshab mein khoon nahi hai") must not fire.
    # Word-order variants ("stool is black", "pakhana kala ho gaya"),
    # tarry-stool and cola/dark-brown urine forms likewise filed
    # ROUTINE while "black stool" escalated; a normal brown stool or
    # light-yellow urine must not fire.
    "blood_in_urine_or_stool": ["blood in urine","blood in my urine",
                   "blood in the urine","blood in stool",
                   "blood in my stool","blood in the stool",
                   "black stool","black stools","peshab mein khoon",
                   "peshab main khoon","urine mein khoon",
                   "pakhanay mein khoon","pakhane mein khoon",
                   "stool mein khoon","kala pakhana","kaala pakhana",
                   "tarry stool","tarry stools","black and tarry",
                   "stool is black","stools are black",
                   "stool turned black","stool has turned black",
                   "melena","melaena","cola coloured urine",
                   "cola colored urine","urine is cola",
                   "dark brown urine","urine is dark brown",
                   "pakhana kala ho gaya","pakhana kala hai",
                   "peshab gehra bhura","peshab ka rang gehra bhura",
                   # Blood-first word order ("khoon peshab mein aa
                   # raha hai") filed ROUTINE; only peshab-first was
                   # covered. The aa-raha wording keeps the negated
                   # "khoon peshab mein nahi aa raha" from firing.
                   "khoon peshab mein aa raha","khoon peshab main aa raha",
                   "khoon pakhanay mein aa raha",
                   "khoon pakhane mein aa raha",
                   "پیشاب میں خون","پاخانے میں خون","کالا پاخانہ",
                   "پاخانہ کالا ہو گیا","پیشاب گہرا بھورا",
                   "خون پیشاب میں آ رہا","خون پاخانے میں آ رہا",
                   # Adjective forms ("bloody stool", "khoon wala
                   # pakhana") filed ROUTINE; only "blood in ..." was
                   # covered. Explicit blood wording only -- a red
                   # colour alone is not added. Negated forms ("no
                   # bloody stool", "khoon wala pakhana nahi hai")
                   # must not fire.
                   "bloody stool","bloody stools","bloody urine",
                   "blood-stained stool","blood stained stool",
                   "blood-stained urine","blood stained urine",
                   "stool is bloody","stools are bloody",
                   "urine is bloody","khoon wala pakhana",
                   "khoon wala pakhane","khoon wala peshab",
                   "pakhana khoon wala","peshab khoon wala",
                   "خون والا پاخانہ","خون والا پیشاب",
                   # Clot forms ("blood clots in urine/stool",
                   # "khoon ke lothre peshab mein") filed ROUTINE;
                   # only "clots of blood in urine" matched. A
                   # clot elsewhere ("blood clot in my leg") and
                   # negated forms must not fire here.
                   "blood clots in urine",
                   "blood clots in my urine",
                   "blood clots in the urine",
                   "blood clots in stool",
                   "blood clots in my stool",
                   "blood clots in the stool",
                   "blood clots in stools",
                   "khoon ke lothre peshab mein",
                   "khoon ke lothre pakhanay mein",
                   "khoon ke lothre pakhane mein",
                   "pakhana mein khoon ke lothre",
                   "پیشاب میں خون کے لوتھڑے",
                   "پاخانے میں خون کے لوتھڑے",
                   # Passing/with forms ("blood when I pass
                   # urine", "peshab ke saath khoon aa raha
                   # hai", "blood in my pee/poop") filed ROUTINE;
                   # only "blood in urine/stool" was covered.
                   # Explicit blood wording only; negated forms
                   # ("no blood when I pass urine", "peshab ke
                   # saath khoon nahi hai") must not fire.
                   "passing blood","blood when i pass urine",
                   "blood when passing urine",
                   "blood when i pass stool",
                   "blood when passing stool",
                   "blood in my pee","blood in pee",
                   "blood in my poop","blood in poop",
                   "blood in the toilet","blood on toilet paper",
                   "blood from back passage",
                   "peshab ke saath khoon",
                   "pakhanay ke saath khoon",
                   "pakhane ke saath khoon",
                   "khoon aa raha hai peshab mein",
                   "khoon aa raha hai pakhanay mein",
                   "pee mein khoon","poop mein khoon",
                   "پیشاب کے ساتھ خون","پاخانے کے ساتھ خون"],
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
                   "شدید پیٹ درد",
                   # "tez" (sharp/severe) and "pet" spelling filed
                   # ROUTINE ("pet mein tez dard"); only "shadeed" /
                   # "pait" forms were covered. Negated and mild
                   # ("pet mein halka dard") must not fire.
                   "pait mein tez dard","pet mein tez dard",
                   "tez pait dard","tez pet dard"],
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
                   # Dizzy-and-falling word order ("chakkar aa raha
                   # hai gir raha hoon") filed ROUTINE; only shadeed
                   # chakkar / baar baar gir were covered. Mild
                   # "halka chakkar" and negated "gir nahi raha"
                   # must not fire.
                   "chakkar aa raha hai gir raha",
                   "chakkar aa raha hai gir rahi",
                   "chakkar aa rahe hain gir raha",
                   "chakkar aa rahe hain gir rahi",
                   "chakkar se gir raha","chakkar se gir rahi",
                   # Severe-dizziness word order ("chakkar aa raha
                   # hai shadeed") filed ROUTINE; mild halka chakkar
                   # still does not fire.
                   "chakkar aa raha hai shadeed",
                   "chakkar aa rahe hain shadeed",
                   "chakkar bohat shadeed",
                   # "Bohat chakkar" (very dizzy) filed ROUTINE;
                   # only shadeed chakkar was covered. Mild
                   # "halka/thoda chakkar" and negated
                   # "bohat chakkar nahi hai" must not fire.
                   "bohat chakkar","bahut chakkar","boht chakkar",
                   "chakkar bohat","chakkar bahut",
                   "بہت چکر","چکر بہت",
                   "چکر آ رہا ہے شدید",
                   "شدید چکر","کھڑا نہیں ہو سکتا","کھڑی نہیں ہو سکتی",
                   "بار بار گر","چکر آ رہا ہے گر رہا",
                   "چکر آ رہا ہے گر رہی"],
    # Severe or persistent vomiting (cannot stop / repeated) filed
    # ROUTINE with a normal reading. Escalation only, no diagnosis;
    # negated forms ("no severe vomiting", "baar baar ulti nahi ho
    # rahi") and vomiting once / mild nausea must not fire.
    "severe_or_persistent_vomiting": ["severe vomiting",
                   "cannot stop vomiting","can't stop vomiting",
                   "vomiting repeatedly","repeated vomiting",
                   "vomiting again and again","keep vomiting",
                   "baar baar ulti","ulti ruk nahi rahi",
                   # Repeated-vomiting word order ("ulti aa rahi hai
                   # baar baar") filed ROUTINE; vomiting once still
                   # does not fire.
                   "ulti aa rahi hai baar baar","ulti aa rahi hai bar bar",
                   "ulti ho rahi hai baar baar","ulti ho rahi hai bar bar",
                   "الٹی آ رہی ہے بار بار",
                   "ulti ruk nahi raha","shadeed ulti",
                   "بار بار الٹی","الٹی رک نہیں رہی","شدید الٹی"],
    # Inability to pass urine filed ROUTINE with a normal reading.
    # Escalation only, no diagnosis; normal urination and negated
    # forms ("no trouble urinating") must not fire.
    # No-urine-output forms ("not passed urine since yesterday",
    # "no urine since yesterday", "stopped passing urine") filed
    # ROUTINE with a normal reading while "cannot pass urine"
    # escalated. Escalation only, no diagnosis; passing urine
    # normally / no problem passing urine must not fire.
    "cannot_urinate": ["cannot urinate","can't urinate",
                   "unable to urinate","cannot pass urine",
                   "can't pass urine","unable to pass urine",
                   "cannot pee","unable to pee",
                   "not passed urine","haven't passed urine",
                   "hasn't passed urine","no urine since",
                   "no urine for","stopped passing urine",
                   "urine has stopped","not urinated",
                   "haven't urinated","hasn't urinated","anuria",
                   "peshab nahi aa raha","peshab nahi ho raha",
                   "peshab ruk gaya","peshab band ho gaya",
                   "peshab nahi kiya","urine nahi ho raha",
                   "urine nahi aa raha","urine ruk gaya",
                   "urine band ho gaya","پیشاب نہیں آ رہا",
                   "پیشاب رک گیا","پیشاب بند ہو گیا",
                   # Present-tense / output / bilkul-inserted forms
                   # filed ROUTINE with a normal reading although
                   # "cannot pass urine" / "peshab nahi aa raha"
                   # escalated: "not passing (any) urine", "did not
                   # pass urine", "no urine output / coming out",
                   # "urine is not coming", "cannot pass any urine",
                   # and Roman Urdu / Urdu-script "peshab bilkul
                   # nahi aa raha" / "peshab aa hi nahi raha".
                   # Passing urine normally and "peshab bilkul theek
                   # aa raha hai" must not fire.
                   "not passing urine","not passing any urine",
                   "did not pass urine","didn't pass urine",
                   "no urine output","urine output has stopped",
                   "not producing urine","no urine coming out",
                   "urine is not coming","urine not coming out",
                   "cannot pass any urine","can't pass any urine",
                   "peshab bilkul nahi aa raha",
                   "peshab bilkul nahi ho raha",
                   "peshab bilkul band hai",
                   "peshab bilkul ruk gaya",
                   "peshab aa hi nahi raha",
                   "peshab ho hi nahi raha",
                   "urine bilkul nahi aa raha",
                   "پیشاب بالکل نہیں آ رہا","پیشاب بالکل بند ہے",
                   "پیشاب آ ہی نہیں رہا"],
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
                   "aik taang sooj","ek taang sooj","taang sooj gayi",
                   "taang mein shadeed dard","shadeed taang dard",
                   "ایک ٹانگ سوج","ٹانگ سوج گئی",
                   "ٹانگ میں شدید درد","پنڈلی میں شدید درد",
                   # Sudden leg swelling with achanak inserted filed
                   # ROUTINE ("taang achanak sooj gayi") although
                   # "taang sooj gayi" escalated.
                   "taang achanak sooj","tang achanak sooj",
                   "taang mein achanak soojan",
                   "tang mein achanak soojan",
                   "ٹانگ اچانک سوج","ٹانگ میں اچانک سوجن"],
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
                   "بائیں بازو میں درد","جبڑے میں شدید درد",
                   # Travelling-pain wordings filed ROUTINE (only
                   # "radiating/spreading" were covered): "pain going
                   # to my left arm", "dard baazu tak ja raha hai",
                   # "seene ka dard jabde tak ja raha", jaw pain with
                   # sweating. Destination (arm/jaw/shoulder/neck) or
                   # the sweating pairing is stated, so a mild ache
                   # or toothache alone still does not fire; negated
                   # forms ("pain is not going to my left arm",
                   # "dard baazu tak nahi ja raha") do not match.
                   "pain going to my left arm","pain going to my arm",
                   "pain going to my jaw","pain going to my shoulder",
                   "pain going to my neck",
                   "pain travelling to my arm",
                   "pain traveling to my arm",
                   "pain travelling to my jaw",
                   "pain traveling to my jaw",
                   "pain shooting to my arm","pain shooting to my jaw",
                   "pain moves to my arm","pain moving to my arm",
                   "pain moving to my jaw",
                   "jaw pain and sweating","jaw pain with sweating",
                   "pain in my jaw and sweating",
                   "dard baazu tak ja raha","dard bazu tak ja raha",
                   "dard baazu tak ja rahi","dard kandhe tak ja raha",
                   "dard gardan tak ja raha",
                   "seene ka dard jabde tak","seene ka dard jabray tak",
                   "seenay ka dard jabde tak",
                   "seenay ka dard jabray tak",
                   "dard jabde tak ja raha","dard jabray tak ja raha",
                   "درد بازو تک جا رہا","سینے کا درد جبڑے تک",
                   "درد جبڑے تک جا رہا","درد کندھے تک جا رہا",
                   # Left-arm / jabre spelling and "going down"
                   # travelling-pain forms filed ROUTINE although
                   # "dard baazu tak ja raha" escalated. Negated
                   # forms ("dard baayein baazu tak nahi ja raha")
                   # do not match; mild arm ache still does not fire.
                   "dard baayein baazu tak ja raha",
                   "dard bayein bazu tak ja raha",
                   "dard baayein bazu tak ja raha",
                   "dard jabre tak ja raha",
                   "pain going down my left arm",
                   "pain going down my arm",
                   "pain going down the left arm",
                   "درد بائیں بازو تک جا رہا",
                   # Spreading (phail raha) forms and "pain is
                   # spreading to" filed ROUTINE, although
                   # "dard baazu tak ja raha" / "pain spreading
                   # to" escalated. Destination is stated, so
                   # bare "dard phail raha hai" does not fire;
                   # negated forms do not match.
                   "pain is spreading to",
                   "dard baazu tak phail raha",
                   "dard bazu tak phail raha",
                   "dard kandhay tak phail raha",
                   "dard kandhe tak phail raha",
                   "dard jabray tak phail raha",
                   "dard jabre tak phail raha",
                   "درد بازو تک پھیل رہا",
                   "درد جبڑے تک پھیل رہا",
                   "درد کندھے تک پھیل رہا"],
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
                   "جاگ نہیں رہا","جاگ نہیں رہی","ہوش میں نہیں",
                   # Unconscious / cannot-be-woken reports filed ROUTINE
                   # with a normal reading (only unresponsive / not
                   # responding were covered). Escalation only, no
                   # diagnosis; negated forms ("not unconscious, just
                   # sleeping", "hosh aa gaya hai") and ordinary sleep
                   # must not fire, and "unconscious bias" is guarded
                   # in _is_negated.
                   "unconscious","not waking up","isn't waking up",
                   "is not waking up","won't wake up",
                   "will not wake up","cannot wake","can't wake",
                   "unable to wake","cannot be woken","can't be woken",
                   "hasn't woken up","has not woken up",
                   "not woken up","still not awake",
                   "hosh nahi aa raha","hosh nahi aa rahi",
                   "jagaya nahi ja raha","jagaya nahi ja rahi",
                   # Lost/not-conscious and bare "hosh nahi hai" forms
                   # filed ROUTINE although "unconscious" and "hosh
                   # mein nahi" escalated; "fully conscious", "hosh
                   # mein hai" and "did not lose consciousness" must
                   # not fire.
                   "lost consciousness","lose consciousness",
                   "losing consciousness","not conscious",
                   "hosh nahi hai","hosh nahi tha","hosh nahi thi",
                   "ہوش نہیں آ رہا","ہوش نہیں آ رہی",
                   "جگایا نہیں جا رہا"],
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
                   "thanda pasina","pasina thanda",
                   "ٹھنڈا پسینہ",
                   # Suddenly pale / pale-and-clammy / mottled skin
                   # and face-gone-white forms filed ROUTINE while
                   # "clammy skin" escalated. Sudden/combined wording
                   # is stated, so a bit pale, ordinary sweating, or
                   # negated forms ("not suddenly pale", "chehra
                   # peela nahi para") must not fire.
                   "pale and clammy","suddenly pale",
                   "suddenly gone pale","face went white",
                   "face has gone white","face gone white",
                   "lips have gone white","lips gone white",
                   "mottled skin","skin is mottled",
                   "skin looks mottled","skin has gone mottled",
                   "chehra peela par gaya","chehra peela pad gaya",
                   "rang peela par gaya","rang peela pad gaya",
                   "hont safed par gaye","hont safed pad gaye",
                   "jild thandi aur chipchipi",
                   "چہرہ پیلا پڑ گیا","رنگ پیلا پڑ گیا",
                   "ہونٹ سفید پڑ گئے","جلد ٹھنڈی اور چپچپی",
                   # Ashen face / cold-damp or grey-and-clammy skin
                   # forms filed ROUTINE while "clammy skin"
                   # escalated. Combined wording is stated, so
                   # negated forms ("no ashen face", "skin is not
                   # cold and damp") must not fire.
                   "ashen face","face looks ashen","face is ashen",
                   "skin looks ashen","ashen skin","turned ashen",
                   "gone ashen","cold and damp","cold damp skin",
                   "cold and sweaty","grey and clammy",
                   "gray and clammy","face has turned grey",
                   "face has turned gray",
                   "jild thandi aur paseenay wali",
                   "thandi chipchipi jild",
                   "جلد ٹھنڈی اور پسینے والی","ٹھنڈی چپچپی جلد",
                   # Waxy / bloodless skin or face and colour-drained
                   # forms filed ROUTINE while "clammy skin" and
                   # suddenly-pale forms escalated. Site/combined
                   # wording is stated, so a waxing appointment and
                   # negated forms ("face is not drained of colour",
                   # "chehre ka rang nahi ura") must not fire.
                   "waxy skin","skin looks waxy","skin is waxy",
                   "waxy face","face looks waxy","face is waxy",
                   "bloodless face","face is bloodless",
                   "bloodless lips","lips are bloodless",
                   "drained of colour","drained of color",
                   "colour drained from my face",
                   "color drained from my face",
                   "colour has drained","color has drained",
                   "chehre ka rang ur gaya","chehre ka rang ud gaya",
                   "rang bilkul ur gaya","rang bilkul ud gaya",
                   "jild mom jaisi","chehra mom jaisa",
                   "چہرے کا رنگ اڑ گیا","رنگ بالکل اڑ گیا",
                   "جلد موم جیسی","چہرہ موم جیسا"],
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
                   # Repeated/intensified forms ("dil zor zor se
                   # dhadak raha hai", "dil bohat tez dhadak raha")
                   # filed ROUTINE; a heart beating normally or a
                   # little fast after a walk must not fire.
                   "dil zor zor se dhadak","dhadkan zor zor se",
                   "dil bohat tez dhadak","dil bahut tez dhadak",
                   # The "dharak/dharkan" transliteration filed
                   # ROUTINE ("dil tez dharak raha hai", "dil ki
                   # dharkan tez hai") although the "dhadak/dhadkan"
                   # spelling escalated; negated forms must not fire.
                   "dil tez dharak","dil ki dharkan tez",
                   "dharkan tez ho gayi","dharkan bohat tez",
                   "dil zor se dharak","dil zor zor se dharak",
                   "dharkan zor zor se","dil bohat tez dharak",
                   "dil bahut tez dharak",
                   "دل تیز دھڑک","دھڑکن تیز","دل زور زور سے دھڑک"],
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
                   "گردن اکڑ","گردن ہلا نہیں",
                   # Became-stiff / cannot-turn word orders and Roman
                   # Urdu akarr / hil nahi rahi filed ROUTINE; only
                   # stiff-neck and cannot-bend/move were covered.
                   # Negated and can-turn/mild-ache forms must not fire.
                   "neck suddenly became stiff","neck became stiff",
                   "neck has become stiff","neck went stiff",
                   "cannot turn my neck","can't turn my neck",
                   "unable to turn my neck","unable to move my neck",
                   "unable to bend my neck",
                   "gardan achanak akad","gardan achanak akarr",
                   "gardan akarr","gardan hil nahi rahi",
                   "gardan ghuma nahi sakta","gardan ghuma nahi sakti",
                   "گردن اچانک اکڑ","گردن ہل نہیں رہی",
                   "گردن گھما نہیں سکتا","گردن گھما نہیں سکتی"],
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
                   "شدید جل","بری طرح جل",
                   "jism par aag lag gayi","kapron mein aag lag gayi",
                   "جسم پر آگ لگ گئی"],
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
                   "بچھو نے ڈنک",
                   # Cat/monkey/generic animal bites, the "kuttay"
                   # spelling and the "ne kata" past form filed
                   # ROUTINE although dog/snake bites escalated.
                   "cat bite","bitten by a cat","monkey bite",
                   "bitten by a monkey","animal bite",
                   "bitten by an animal","kuttay ne kaat",
                   "kutte ne kata","kuttay ne kata",
                   "saanp ne kata","billi ne kaat","billi ne kata",
                   "bandar ne kaat","bandar ne kata",
                   "janwar ne kaat","janwar ne kata",
                   "bichhu ne kaat","bichoo ne kaat",
                   "بلی نے کاٹا","بندر نے کاٹا","جانور نے کاٹا",
                   "کتے نے کاٹ لیا"],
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
                   "گلہ میں پھنس",
                   "gala ghut raha","gala ghut rahi","gala ghut gaya",
                   "dam ghut raha","dam ghut rahi",
                   "گلا گھٹ رہا","دم گھٹ رہا"],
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
                   "بچے کی حرکت کم",
                   # First-person Roman Urdu / Urdu-script forms filed
                   # ROUTINE: only "hamal mein khoon" / "hamla hoon
                   # khoon" (no "aur", one spelling) and "bachay ki
                   # harkat nahi" were covered. Negated forms
                   # ("haamla hoon aur khoon nahi aa raha", "bacha
                   # harkat kar raha hai") must not fire; the
                   # postposed-nahi check handles the first.
                   "haamla hoon aur khoon","hamla hoon aur khoon",
                   "haamla hoon khoon","haamla hoon, khoon",
                   "hamla hoon, khoon","pregnant hoon aur bleeding",
                   "bacha harkat nahi","baby ki movement nahi",
                   "حاملہ ہوں اور خون","بچہ حرکت نہیں",
                   # Word-order / third-person forms filed ROUTINE:
                   # "pregnant bleeding", "bleeding while pregnant",
                   # "woh hamla hai aur khoon aa raha hai". Negated
                   # "pregnant, no bleeding" must not fire.
                   "pregnant bleeding","bleeding while pregnant",
                   "pregnant hoon bleeding","hamla hai aur khoon",
                   "haamla hai aur khoon",
                   # Mixed-language / movement-stopped forms filed
                   # ROUTINE: "pregnancy mein khoon", "hamla hoon
                   # bleeding", "bacha hil nahi raha" (hilna, not
                   # harkat) and "bachay ki harkat band ho gayi"
                   # (stopped, not nahi/kam). Negated forms
                   # ("pregnancy mein khoon nahi hai", "bacha hil
                   # raha hai", "bachay ki harkat band nahi hui")
                   # must not fire.
                   "pregnancy mein khoon","pregnancy mein bleeding",
                   "hamla hoon bleeding","haamla hoon bleeding",
                   "hamla hai bleeding","haamla hai bleeding",
                   "hamla aurat ko khoon","haamla aurat ko khoon",
                   "bacha hil nahi","bachay ki harkat band",
                   "bacha ki harkat band","bachay ki harkat ruk",
                   "بچہ ہل نہیں","بچے کی حرکت بند",
                   "بچے کی حرکت رک"],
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
                   "lakwa mar gaya","lakwa ho gaya","lakwa par gaya",
                   "فالج","لقوہ مار گیا"],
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
                   # Bone through the skin (open fracture wording
                   # without "fracture") filed ROUTINE; negated
                   # forms ("haddi bahir nahi nikli", Urdu-script
                   # negation) must not fire, so the protruding
                   # verb is stated, never bare "haddi bahir".
                   "bone poking through","bone is poking through",
                   "bone is poking out",
                   "bone protruding","bone through the skin",
                   "bone through my skin","haddi bahir nikal",
                   "haddi bahar nikal","haddi bahir aa gayi",
                   "haddi bahar aa gayi","ہڈی باہر نکل",
                   "haddi toot","haddi tooti","haddi toota",
                   "baazu toot","bazu toot","tang toot","ہڈی ٹوٹ",
                   "بازو ٹوٹ","ٹانگ ٹوٹ",
                   # A deformed limb / limb bent at an odd angle
                   # filed ROUTINE with a normal reading.
                   # Escalation only, no diagnosis; negated forms
                   # ("arm is not deformed", "haddi tedhi nahi
                   # hui") and normal bending must not fire, so
                   # the deformed/odd-angle wording is stated,
                   # never bare "bent"/"tedha".
                   "limb is deformed","arm is deformed",
                   "leg is deformed","wrist is deformed",
                   "ankle is deformed","arm looks deformed",
                   "leg looks deformed","wrist looks deformed",
                   "ankle looks deformed",
                   "bent at an odd angle","bent at a strange angle",
                   "bent the wrong way","haddi tedhi ho gayi",
                   "bazu tedha ho gaya","baazu tedha ho gaya",
                   "tang tedhi ho gayi","ہڈی ٹیڑھی ہو گئی",
                   "بازو ٹیڑھا ہو گیا","ٹانگ ٹیڑھی ہو گئی"],
    # A stab / gunshot (penetrating) wound filed ROUTINE with a
    # normal reading. Escalation only, no diagnosis; negated forms
    # ("no stab wound", "chaku nahi laga") and a small cut / flu
    # shot must not fire, so bare "shot"/"cut" are excluded.
    # An impaled / embedded object ("rod impaled in his leg",
    # "knife stuck in his chest", "sariya ghus gaya") and a reversed
    # severed limb ("her hand was severed") also filed ROUTINE.
    # The object and a body possessive are stated, so a nail stuck
    # in a tyre and a splinter/thorn in a finger do not fire.
    "penetrating_wound": ["stabbed","stab wound","knife wound",
                   "gunshot","gun shot","bullet wound","bullet hit",
                   "been shot","got shot","was shot","shot in the",
                   "impaled","knife stuck in","knife is stuck in",
                   "rod stuck in","rod is stuck in",
                   "glass is stuck in my","glass is stuck in his",
                   "glass is stuck in her","nail is stuck in my",
                   "nail is stuck in his","nail is stuck in her",
                   "metal is stuck in my","metal is stuck in his",
                   "metal is stuck in her",
                   "nail stuck in my","nail stuck in his",
                   "nail stuck in her","glass stuck in my",
                   "glass stuck in his","glass stuck in her",
                   "metal stuck in my","metal stuck in his",
                   "metal stuck in her","arrow stuck in",
                   "screwdriver stuck in","embedded in my leg",
                   "embedded in his leg","embedded in her leg",
                   "embedded in my chest","embedded in his chest",
                   "embedded in her chest","embedded in my abdomen",
                   "embedded in his abdomen","embedded in her abdomen",
                   "sariya ghus","chaku ghus","chaaku ghus",
                   "keel ghus","سریا گھس","چاقو گھس",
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
                   "hypoglycemic","شوگر کم","شوگر لو",
                   # Severity-inserted and glucose-synonym forms filed
                   # ROUTINE ("blood sugar is very low" — "very" breaks
                   # the "blood sugar is low" substring; "glucose is
                   # low" — only the sugar wording was covered), as
                   # did Roman Urdu / Urdu-script "sugar bohat kam"
                   # (only "sugar kam ho gayi" was covered). Negated
                   # forms ("blood sugar is not very low", "glucose
                   # is not low", "sugar bohat kam nahi hai") and a
                   # slightly/a-bit low sugar must not fire.
                   "blood sugar is very low","sugar is very low",
                   "blood sugar is extremely low",
                   "sugar is extremely low",
                   "blood sugar is dangerously low",
                   "sugar is dangerously low",
                   "blood sugar very low","sugar very low",
                   "glucose is low","glucose low","low glucose",
                   "blood glucose is low","blood glucose low",
                   "low blood glucose","glucose is very low",
                   "blood glucose is very low",
                   "sugar bohat kam","sugar bahut kam",
                   "sugar bohat low","sugar bahut low",
                   "شوگر بہت کم","شوگر بہت لو"],
    # A very-high-blood-sugar report filed ROUTINE with a normal
    # reading (only the low-sugar wording was covered). Escalation
    # only, no diagnosis or treatment advice; negated forms
    # ("blood sugar is not very high", "sugar bohat zyada nahi hai")
    # and a mildly raised sugar ("blood sugar is a bit high",
    # "sugar slightly high") must not fire, so the very/extremely/
    # dangerously/bohat wording is stated, not a bare "sugar high".
    "very_high_blood_sugar": ["very high blood sugar",
                   "blood sugar is very high","blood sugar very high",
                   "extremely high blood sugar",
                   "blood sugar is extremely high",
                   "dangerously high blood sugar",
                   "blood sugar is dangerously high",
                   "sugar is very high","sugar very high",
                   "sugar is extremely high","sugar bohat zyada",
                   "sugar bahut zyada","sugar bohat high",
                   "hyperglycaemia","hyperglycemia",
                   "hyperglycaemic","hyperglycemic",
                   "diabetic ketoacidosis","ketoacidosis",
                   "شوگر بہت زیادہ",
                   # Glucose-synonym forms filed ROUTINE ("glucose is
                   # very high") although the sugar wording escalated.
                   # Only the very/extremely/dangerously wording is
                   # stated, so a slightly/a-bit high glucose and
                   # negated forms ("glucose is not very high") must
                   # not fire.
                   "glucose is very high","blood glucose is very high",
                   "very high glucose","very high blood glucose",
                   "glucose is extremely high",
                   "blood glucose is extremely high",
                   "glucose is dangerously high",
                   "blood glucose is dangerously high"],
    # Blue lips / fingertips (cyanosis) filed ROUTINE with a normal
    # reading. Escalation only, no diagnosis; negated forms ("no blue
    # lips", "hont neele nahi hain") and blue lipstick/clothing must
    # not fire, so the lips/fingers wording is stated, not bare "blue".
    "blue_lips_or_fingertips": ["blue lips","lips are blue",
                   "lips turning blue","lips turned blue",
                   "lips are turning blue","lips have turned blue",
                   "fingertips turning blue","fingers turning blue",
                   "fingertips are blue","fingernails are blue",
                   "nails turning blue","cyanosis","cyanotic",
                   "hont neele","hont neelay","ungliyan neeli",
                   "neelay hont","neele hont","neeli ungliyan",
                   "nakhun neele","ہونٹ نیلے","انگلیاں نیلی",
                   # Blue-face Roman Urdu filed ROUTINE while
                   # "face turning blue" escalated; negated
                   # "chehra neela nahi hai" must not fire.
                   "chehra neela","chehra neeli","چہرہ نیلا",
                   # Adjective-first blue nails/fingertips and
                   # blue/grey skin, lips or face filed ROUTINE
                   # while "fingernails are blue" escalated.
                   # Site-specific, so blue lipstick/clothing or
                   # a blue bruise does not fire; negated forms
                   # ("no blue fingernails", "naakhun neelay
                   # nahi hue") must not fire.
                   "blue fingernails","blue fingertips","blue nails",
                   "skin looks blue","skin turning blue",
                   "skin is turning blue","skin turned blue",
                   "skin looks grey","skin turning grey",
                   "skin is turning grey","skin turned grey",
                   "skin looks gray","skin turning gray",
                   "skin is turning gray","skin turned gray",
                   "lips are grey","lips turning grey",
                   "lips turned grey","grey lips",
                   "lips are gray","lips turning gray",
                   "lips turned gray","gray lips",
                   "face looks grey","face turning grey",
                   "face turned grey","face looks gray",
                   "face turning gray","face turned gray",
                   "naakhun neelay","naakhun neele","nakhun neelay",
                   "jild neeli","hont surmai","chehra surmai",
                   "ناخن نیلے","جلد نیلی","ہونٹ سرمئی","چہرہ سرمئی"],
    # Bloody diarrhoea filed ROUTINE with a normal reading (blood in
    # stool was covered, the diarrhoea wording was not). Escalation
    # only, no diagnosis; negated forms ("no bloody diarrhoea",
    # "khooni dast nahi hain") and mild diarrhoea must not fire, so
    # the blood wording is stated, not a bare "diarrhoea"/"dast".
    "bloody_diarrhoea": ["bloody diarrhoea","bloody diarrhea",
                   "blood in diarrhoea","blood in my diarrhoea",
                   "blood in diarrhea","blood in my diarrhea",
                   "blood in loose stools","bloody loose stools",
                   "khooni dast","dast mein khoon","dast main khoon",
                   "خونی دست","دست میں خون"],
    # Severe eye pain / eye injury / chemical in the eye filed
    # ROUTINE with a normal reading (vision loss was covered, these
    # wordings were not). Escalation only, no diagnosis or treatment
    # advice; negated forms ("no severe eye pain", "aankh mein tezab
    # nahi gira") and mild eye irritation must not fire, so the
    # severe/injury/chemical wording is stated, not a bare "eye".
    "severe_eye_pain_or_chemical_in_eye": ["severe eye pain",
                   "unbearable eye pain","worst eye pain",
                   "eye injury","injured my eye",
                   "chemical in my eye","chemical in the eye",
                   "chemical splashed","acid in my eye",
                   "acid in the eye","aankh mein tezab",
                   "aankh main tezab","aankh mein chemical",
                   "aankh main chemical","آنکھ میں تیزاب",
                   "آنکھ میں کیمیکل",
                   # Eye swollen shut / severe eye swelling also filed
                   # ROUTINE; negated forms ("eye is not swollen shut",
                   # "aankh sooj kar band nahi hui") and mild puffiness
                   # must not fire, so swollen-shut/severe is stated.
                   "eye is swollen shut","eye swollen shut",
                   "eyes are swollen shut","eyes swollen shut",
                   "eyelid is swollen shut","eyelid swollen shut",
                   "severe eye swelling","eye swelling is severe",
                   "severe swelling of the eye",
                   "severe swelling around the eye",
                   "severe swelling around my eye",
                   "aankh sooj kar band","aankhein sooj kar band",
                   "آنکھ سوج کر بند",
                   # A stuck foreign body / eye struck by an object
                   # also filed ROUTINE; ordinary dust that clears and
                   # negated forms must not fire, so stuck/hit wording
                   # is stated, not a bare "in my eye".
                   "something is stuck in my eye",
                   "something stuck in my eye",
                   "object stuck in my eye",
                   "foreign body in my eye",
                   "metal in my eye","glass in my eye",
                   "shard in my eye","eye was hit by",
                   "something hit my eye","object hit my eye",
                   "aankh mein kuch phans gaya",
                   "aankh mein kuch phas gaya",
                   "aankh main kuch phans gaya",
                   "آنکھ میں کچھ پھنس گیا"],
    # Sudden loss of bladder/bowel control filed ROUTINE with a
    # normal reading. Escalation only, no diagnosis; negated forms
    # ("no loss of bladder control", "peshab par control hai") and
    # mild leakage must not fire, so the loss/cannot-control wording
    # is stated, not a bare "leakage".
    "loss_of_bladder_or_bowel_control": ["lost control of my bladder",
                   "lost control of my bowels","lost control of my bowel",
                   "losing control of my bladder",
                   "losing control of my bowels",
                   "loss of bladder control","loss of bowel control",
                   "cannot control my urine","can't control my urine",
                   "cannot control my bladder","can't control my bladder",
                   "cannot control my bowels","can't control my bowels",
                   "cannot control my bowel","can't control my bowel",
                   "unable to control my bladder",
                   "unable to control my bowels",
                   "no control over my bladder","no control over my urine",
                   "no control over my bowels",
                   "bladder control is gone","bowel control is gone",
                   "peshab par control nahi","peshab ka control nahi",
                   "peshab control nahi raha","peshab control nahi rahi",
                   "pakhanay par control nahi","pakhane par control nahi",
                   "pakhana control nahi raha",
                   "پیشاب پر کنٹرول نہیں","پاخانے پر کنٹرول نہیں"],
    # Sudden testicular pain/swelling filed ROUTINE with a normal
    # reading (severe-pain wording was covered, sudden onset was
    # not). Escalation only, no diagnosis; negated forms ("no
    # sudden testicular pain", "khusiye mein achanak dard nahi hai")
    # and a mild ache must not fire, so the sudden/severe wording
    # is stated, not a bare "testicle".
    "sudden_testicular_pain_or_swelling": ["sudden testicular pain",
                   "severe testicular pain","sudden pain in my testicle",
                   "sudden pain in the testicle",
                   "sudden testicle pain","testicle suddenly swollen",
                   "sudden testicle swelling","sudden testicular swelling",
                   "testicular torsion",
                   "khusiye mein achanak dard","khusyon mein achanak dard",
                   "khusiye mein shadeed dard","khusyon mein shadeed dard",
                   "khusiya achanak sooj","khusiya sooj gaya",
                   "خصیے میں اچانک درد","خصیوں میں اچانک درد",
                   "خصیے میں شدید درد","خصیہ اچانک سوج"],
    # An asthma attack filed ROUTINE with a normal reading (only
    # breathlessness wordings were covered). Escalation only, no
    # diagnosis or treatment advice; negated forms ("no asthma
    # attack", "damay ka dora nahi para") and controlled/mild asthma
    # must not fire, so bare "asthma"/"dama" are excluded.
    "asthma_attack": ["asthma attack","severe asthma",
                   "having an asthma","damay ka dora","dama ka dora",
                   "damay ka attack","dama ka attack",
                   "shadeed dama","دمے کا دورہ","شدید دمہ"],
    # Severe dehydration / cannot keep fluids down filed ROUTINE
    # with a normal reading. Escalation only, no diagnosis or
    # treatment advice; negated forms ("no severe dehydration",
    # "shadeed paani ki kami nahi hai") and mild dehydration with
    # fluids staying down must not fire, so bare "dehydration" /
    # "paani ki kami" are excluded.
    "severe_dehydration_or_cannot_keep_fluids_down": [
                   "severe dehydration","severely dehydrated",
                   "cannot keep fluids down","can't keep fluids down",
                   "unable to keep fluids down",
                   "cannot keep water down","can't keep water down",
                   "cannot keep anything down",
                   "can't keep anything down","nothing stays down",
                   "shadeed paani ki kami","shadeed pani ki kami",
                   "paani ki shadeed kami","pani ki shadeed kami",
                   "paani bhi nahi ruk raha","pani bhi nahi ruk raha",
                   "koi cheez nahi ruk rahi","kuch bhi nahi ruk raha",
                   "paani pi nahi sakta","paani pi nahi sakti",
                   "pani pi nahi sakta","pani pi nahi sakti",
                   "شدید پانی کی کمی","پانی کی شدید کمی",
                   "پانی بھی نہیں رک رہا","کوئی چیز نہیں رک رہی",
                   "پانی پی نہیں سکتا","پانی پی نہیں سکتی"],
    # Not breathing / no pulse / cardiac arrest filed ROUTINE with a
    # normal reading (only breathlessness wordings were covered).
    # Escalation only, no diagnosis or treatment advice; negated
    # forms ("has not stopped breathing", "saans band nahi hai")
    # and breathing normally must not fire, so bare "breathing" /
    # "pulse" are excluded.
    "not_breathing_or_no_pulse": ["stopped breathing",
                   "breathing stopped","is not breathing",
                   "isn't breathing","not breathing at all",
                   # Bare / third-person forms filed ROUTINE: only
                   # "is not breathing" was covered, so "patient
                   # not breathing", "she's not breathing", "they
                   # are not breathing" and "breathing has stopped"
                   # missed, as did present-state "saans band hai".
                   # "no/not breathing difficulty" is guarded in
                   # _is_negated; breathing normally must not fire.
                   "not breathing","aren't breathing",
                   "arent breathing","isnt breathing",
                   "wasnt breathing","werent breathing",
                   "no breathing","breathing has stopped",
                   "saans band hai","sans band hai",
                   "سانس بند ہے",
                   "no pulse","pulse is gone","no heartbeat",
                   "heart stopped","heart has stopped",
                   "cardiac arrest","saans band ho gaya",
                   "saans band ho gayi","saans ruk gayi",
                   "dil ruk gaya","nabz nahi chal rahi",
                   "nabz nahi chal raha","سانس بند ہو گیا",
                   "سانس بند ہو گئی","دل رک گیا",
                   "نبض نہیں چل رہی",
                   "nabz nahi mil rahi","nabz nahi mil raha",
                   "dharkan ruk gayi","dharkan ruk gaya",
                   "نبض نہیں مل رہی","دھڑکن رک گئی"],
    # Sudden inability to walk / bear weight, or a dislocated joint,
    # filed ROUTINE with a normal reading. Escalation only, no
    # diagnosis; negated forms ("no dislocated shoulder", "kandha
    # utar nahi gaya") and mild difficulty walking must not fire, so
    # bare "cannot walk" (cannot walk fast/far) is excluded.
    "cannot_walk_or_dislocated_joint": ["suddenly cannot walk",
                   "suddenly can't walk","suddenly unable to walk",
                   "sudden inability to walk","cannot walk at all",
                   "can't walk at all","unable to walk at all",
                   "cannot bear weight","can't bear weight",
                   "unable to bear weight","cannot put weight on",
                   "can't put weight on","unable to put weight on",
                   "dislocated shoulder","shoulder is dislocated",
                   "dislocated hip","hip is dislocated",
                   "dislocated knee","knee is dislocated",
                   "dislocated jaw","jaw is dislocated",
                   "chal nahi sakta","chal nahi sakti",
                   "chala nahi ja raha","chala nahi ja rahi",
                   "tang par wazan nahi dal sakta",
                   "tang par wazan nahi dal sakti",
                   "kandha utar gaya","kandha utar gayi",
                   "kandha utar","چل نہیں سکتا","چل نہیں سکتی",
                   "چلا نہیں جا رہا","کندھا اتر گیا","کندھا اتر"],
    # A locked jaw / inability to open the mouth filed ROUTINE with
    # a normal reading. Escalation only, no diagnosis; negated forms
    # ("no locked jaw", "jabda band nahi hua") and a mild jaw ache /
    # clicking jaw must not fire, so bare "jaw"/"munh" are excluded.
    "locked_jaw_or_cannot_open_mouth": ["locked jaw","jaw is locked",
                   "jaw locked","lockjaw","jaw is stuck","jaw stuck",
                   "cannot open my mouth","can't open my mouth",
                   "unable to open my mouth","cannot open mouth",
                   "can't open mouth","unable to open mouth",
                   "mouth will not open","mouth won't open",
                   "mouth is not opening","mouth not opening",
                   "munh khul nahi raha","munh nahi khul raha",
                   "munh khul nahi rahi","jabda band","jabda jam",
                   "jabda akra","منہ کھل نہیں رہا","منہ نہیں کھل رہا",
                   "جبڑا بند","جبڑا جام"],
    # A painful hernia bulge that cannot be pushed back in filed
    # ROUTINE with a normal reading. Escalation only, no diagnosis;
    # negated forms ("no painful hernia bulge", "hernia phans nahi
    # gaya") and a painless bulge that goes back in must not fire, so
    # bare "hernia"/"ubhar" are excluded.
    "painful_stuck_hernia_bulge": ["painful hernia bulge",
                   "hernia bulge is painful","hernia is painful and stuck",
                   "cannot push the hernia back","can't push the hernia back",
                   "unable to push the hernia back",
                   "cannot push hernia back","hernia will not go back in",
                   "hernia won't go back in","hernia is stuck out",
                   "hernia bulge is stuck","strangulated hernia",
                   "hernia ka ubhar wapas nahi ja raha",
                   "hernia ka ubhar wapas nahi ja rahi",
                   "hernia phans gaya","hernia phans gayi",
                   "hernia mein shadeed dard",
                   "ہرنیا کا ابھار واپس نہیں جا رہا","ہرنیا پھنس گیا",
                   "ہرنیا میں شدید درد"],
    # A prolonged painful erection (priapism) filed ROUTINE with a
    # normal reading. Escalation only, no diagnosis; negated forms
    # ("no painful erection", "dard wala erection nahi hai") and a
    # mild/occasional erection problem must not fire, so bare
    # "erection" is excluded and pain/prolonged wording is stated.
    "prolonged_painful_erection": ["priapism","painful erection",
                   "erection is painful","prolonged erection",
                   "erection will not go down","erection won't go down",
                   "erection not going down","erection has lasted",
                   "erection lasting hours","erection for four hours",
                   "erection for five hours","erection for six hours",
                   "dard wala erection","erection mein shadeed dard",
                   "erection khatam nahi ho raha",
                   "erection khatam nahi ho rahi",
                   "دردناک سختی","سختی ختم نہیں ہو رہی",
                   "عضو تناسل میں شدید درد"],
    # A swallowed button battery, magnet or sharp object filed
    # ROUTINE with a normal reading. Escalation only, no diagnosis
    # or treatment advice; negated forms ("did not swallow a
    # button battery", "battery nahi nigali") and a missing battery
    # that was not swallowed must not fire, so bare "battery" /
    # "magnet" / "nigal" are excluded and swallowing is stated.
    "swallowed_battery_magnet_or_sharp_object": [
                   "swallowed a button battery",
                   "swallowed button battery","swallowed a battery",
                   "swallowed battery","button battery swallowed",
                   "swallowed a magnet","swallowed magnet",
                   "swallowed magnets","magnet swallowed",
                   "swallowed a sharp object",
                   "swallowed sharp object","swallowed a needle",
                   "swallowed a safety pin","battery nigal",
                   "magnet nigal","maqnaatees nigal","sui nigal",
                   "keel nigal","بیٹری نگل","مقناطیس نگل",
                   "سوئی نگل",
                   # A swallowed coin filed ROUTINE with a normal
                   # reading. The swallow verb is required, so a
                   # missing-but-not-swallowed coin or playing with
                   # coins does not fire; negated forms must not
                   # fire either.
                   "swallowed a coin","swallowed coin",
                   "coin swallowed","sikka nigal","sikka nigla",
                   "سکہ نگل"],
    # An amputated/severed finger or limb, or a crush injury, filed
    # ROUTINE with a normal reading. Escalation only, no diagnosis
    # or first-aid advice; negated forms ("no severed finger",
    # "ungli kat nahi gayi") and a small cut must not fire, so bare
    # "cut"/"kat" are excluded and severing/crushing is stated.
    "amputated_or_crushed_limb": ["amputated","amputation",
                   "severed finger","severed thumb","severed hand",
                   "severed foot","severed toe","severed arm",
                   "severed leg","severed limb",
                   "finger was severed","thumb was severed",
                   "hand was severed","foot was severed",
                   "toe was severed","arm was severed",
                   "leg was severed","limb was severed",
                   "finger cut off","thumb cut off","hand cut off",
                   "foot cut off","toe cut off","arm cut off",
                   "leg cut off","finger was cut off",
                   "crush injury","crushed hand","crushed leg",
                   "crushed foot","crushed arm","crushed finger",
                   "hand was crushed","leg was crushed",
                   "foot was crushed","ungli kat gayi","ungli kat gaya",
                   "angootha kat","haath kat gaya","haath kat gayi",
                   "paon kat","tang kat","bazu kat",
                   "haath kuchla","tang kuchli","paon kuchla",
                   "ungli kuchli","انگلی کٹ گئی","ہاتھ کٹ گیا",
                   "پاؤں کٹ گیا","ہاتھ کچلا گیا"],
    # Rectal bleeding filed ROUTINE with a normal reading (blood in
    # stool was covered, bleeding from the rectum/back passage was
    # not). Escalation only, no diagnosis; negated forms ("no rectal
    # bleeding", "bawaseer se khoon nahi aa raha") and sore piles
    # with no bleeding stated must not fire, so bare "piles" /
    # "bawaseer" are excluded and bleeding is stated.
    "rectal_bleeding": ["rectal bleeding","bleeding from my rectum",
                   "bleeding from the rectum","bleeding from rectum",
                   "bleeding from my back passage",
                   "bleeding from back passage",
                   "blood from my rectum","blood from rectum",
                   "blood from my back passage",
                   "pakhane ke raste khoon","pakhanay ke raste khoon",
                   "pakhane se khoon aa","pakhanay se khoon aa",
                   "bawaseer se khoon","bawasir se khoon",
                   "مقعد سے خون","پاخانے کے راستے خون",
                   "بواسیر سے خون"],
    # Bleeding or clear fluid from the ear filed ROUTINE with a
    # normal reading. Escalation only, no diagnosis; negated forms
    # ("no blood from my ear", "kaan se khoon nahi aa raha") and
    # mild ear pain / wax must not fire, so bare "ear" / "kaan" are
    # excluded and bleeding/fluid is stated.
    "bleeding_or_fluid_from_ear": ["bleeding from my ear",
                   "bleeding from the ear","bleeding from his ear",
                   "bleeding from her ear","bleeding from ear",
                   "blood coming from my ear","blood coming from the ear",
                   "blood is coming from my ear","blood from my ear",
                   "blood from the ear","blood dripping from my ear",
                   "blood leaking from my ear","ear is bleeding",
                   "ear bleeding","clear fluid leaking from my ear",
                   "clear fluid from my ear","fluid leaking from my ear",
                   "fluid dripping from my ear","kaan se khoon",
                   "kan se khoon","kaan se saaf paani",
                   "کان سے خون","کان سے صاف پانی"],
    # A purple / non-blanching (does-not-fade-when-pressed) rash
    # filed ROUTINE with a normal reading. Escalation only, no
    # diagnosis; negated forms ("no purple rash", "jamni daanay
    # nahi hain") and a mild/fading rash must not fire, so bare
    # "rash" / "daanay" are excluded and purple/non-fading is stated.
    "purple_or_non_blanching_rash": ["purple rash",
                   "non-blanching rash","non blanching rash",
                   "rash that does not fade","rash does not fade",
                   "rash that doesn't fade","rash doesn't fade",
                   "rash that will not fade",
                   "spots that do not fade when pressed",
                   "petechial rash","petechiae",
                   "purple spots on my skin","purple spots on the skin",
                   "jamni daanay","jamni danay",
                   "daanay dabane se khatam nahi",
                   "danay dabane se khatam nahi",
                   "جامنی دانے","دانے دبانے سے ختم نہیں"],
    # Severe/sudden pelvic pain filed ROUTINE with a normal reading
    # (site-specific severe pains elsewhere were covered). Escalation
    # only, no diagnosis; negated forms ("no severe pelvic pain",
    # "zair-e-naaf mein shadeed dard nahi hai") and a mild pelvic ache
    # must not fire, so the severe/sudden wording is stated, not a
    # bare "pelvic"/"naaf".
    "severe_or_sudden_pelvic_pain": ["severe pelvic pain",
                   "sudden pelvic pain","unbearable pelvic pain",
                   "worst pelvic pain","pelvic pain is severe",
                   "severe pain in my pelvis",
                   "sudden pain in my pelvis",
                   "severe pain in the pelvis",
                   "sudden pain in the pelvis",
                   "zair-e-naaf mein shadeed dard",
                   "zair e naaf mein shadeed dard",
                   "zair-e-naaf shadeed dard",
                   "naaf ke neeche shadeed dard",
                   "naaf ke nichay shadeed dard",
                   "زیر ناف شدید درد","ناف کے نیچے شدید درد"],
    # Heavy vaginal / period bleeding filed ROUTINE with a normal
    # reading (pregnancy bleeding and generic heavy bleeding were
    # covered, this wording was not). Escalation only, no diagnosis;
    # negated forms ("no heavy vaginal bleeding",
    # "mahwari mein shadeed khoon nahi aa raha") and light period
    # bleeding must not fire, so the heavy/severe wording is stated,
    # not a bare "period"/"mahwari".
    "heavy_vaginal_bleeding": ["heavy vaginal bleeding",
                   "severe vaginal bleeding",
                   "vaginal bleeding is heavy",
                   "vaginal bleeding is severe",
                   "heavy period bleeding","severe period bleeding",
                   "soaking a pad every hour",
                   "soaking through a pad every hour",
                   "mahwari mein shadeed khoon",
                   "mahwari main shadeed khoon",
                   "shadeed mahwari ka khoon",
                   "شدید ماہواری کا خون","ماہواری میں شدید خون"],
    # A household gas leak / carbon-monoxide exposure filed ROUTINE
    # with a normal reading. Escalation only, no diagnosis or
    # safety instructions beyond the urgent script; negated forms
    # ("no gas leak", "gas leak nahi hai") and stomach gas
    # ("mild gas in stomach") must not fire, so bare "gas" is
    # excluded and leak/smell/carbon-monoxide wording is stated.
    "gas_leak_or_carbon_monoxide": ["gas leak","gas is leaking",
                   "gas leaking","leaking gas","smell of gas",
                   "smells like gas","strong gas smell",
                   "carbon monoxide","gas leak ho rahi",
                   "gas leak ho raha","gas ki boo aa rahi",
                   "gas ki boo aa raha","geyser se gas",
                   "گیس لیک","گیس کی بو آ رہی","کاربن مونو آکسائیڈ"],
    # A chemical/acid burn on the skin filed ROUTINE with a normal
    # reading (severe burn and acid-in-eye were covered, this wording
    # was not). Escalation only, no diagnosis or treatment advice;
    # negated forms ("no chemical burn", "tezab nahi gira",
    # Urdu-script negation) and a mild splash with no burn must not
    # fire, so burn/acid-fell wording is stated, not bare "chemical".
    "chemical_or_acid_burn": ["chemical burn","chemical burns",
                   "acid burn","acid burns","burned by acid",
                   "burnt by acid","burned by chemicals",
                   "acid fell on","acid spilled on","acid splashed on",
                   "tezab gir gaya","tezab gir gayi","tezab se jal",
                   "chemical se jal","تیزاب گر گیا","تیزاب سے جل",
                   "کیمیکل سے جل"],
    # A lightning strike filed ROUTINE with a normal reading
    # (electric shock from a wire was covered, this was not).
    # Escalation only, no diagnosis; negated forms ("no lightning
    # strike", "bijli nahi giri", Urdu-script negation) and weather
    # with no strike ("thunder and lightning outside") must not
    # fire, so bare "lightning"/"bijli" is excluded and strike
    # wording is stated.
    "lightning_strike": ["struck by lightning","hit by lightning",
                   "lightning struck","lightning hit me",
                   "lightning hit him","lightning hit her",
                   "lightning strike hit","bijli giri",
                   "aasmaani bijli","asmani bijli",
                   "آسمانی بجلی گری","بجلی گری ہے"],
    # A person trapped under rubble / a collapsed structure filed
    # ROUTINE with a normal reading. Escalation only, no rescue or
    # treatment advice; negated forms ("not trapped under rubble",
    # "malbe ke neeche phans nahi gaya", Urdu-script negation) and
    # feeling stuck in traffic must not fire, so trapped-under /
    # collapsed-on wording is stated, not bare "trapped"/"phans".
    "trapped_under_rubble_or_structure": ["trapped under",
                   "trapped beneath","pinned under","pinned beneath",
                   "buried under rubble","buried under the rubble",
                   "buried beneath rubble","stuck under rubble",
                   "trapped in a collapsed","trapped in collapsed",
                   "trapped in the collapsed",
                   "building collapsed on","roof collapsed on",
                   "wall collapsed on","house collapsed on",
                   "malbe ke neeche phans","malbe mein phans",
                   "malbay ke neeche phans","deewar ke neeche phans",
                   "malbay talay phans","malbe talay phans",
                   "malbe ke neeche daba","malbay ke neeche daba",
                   "ملبے کے نیچے پھنس","ملبے میں پھنس",
                   "ملبے تلے پھنس","ملبے کے نیچے دبا"],
    # Hypothermia / frostbite filed ROUTINE with a normal reading
    # (heatstroke was covered, severe cold injury was not).
    # Escalation only, no diagnosis or treatment advice; negated
    # forms ("no hypothermia", "jism jam nahi gaya", Urdu-script
    # negation) and merely feeling cold must not fire, so the
    # hypothermia/frostbite/frozen-body wording is stated, not
    # bare "cold"/"thand"/"sardi".
    "hypothermia_or_frostbite": ["hypothermia","frostbite",
                   "frostbitten","frost bitten",
                   "thand se jam gaya","thand se jam gayi",
                   "sardi se jam gaya","sardi se jam gayi",
                   "jism jam gaya","haath jam gaye",
                   "pair jam gaye","ungliyan jam gayi",
                   "ہائپوتھرمیا","فراسٹ بائٹ",
                   "سردی سے جم گیا","ٹھنڈ سے جم گیا","جسم جم گیا"],
    # A severe / prolonged / unstoppable nosebleed filed ROUTINE
    # with a normal reading (relevant on a hypertension follow-up).
    # Escalation only, no diagnosis or treatment advice; negated
    # forms ("no severe nosebleed", "naak se khoon band ho gaya")
    # and a small stopped nosebleed must not fire, so bare
    # "nosebleed"/"naak se khoon" is excluded and severity,
    # duration or will-not-stop wording is stated. The Urdu
    # will-not-stop forms keep "nahi"/"نہیں" inside the phrase so
    # postposed-negation handling does not suppress them.
    "severe_or_unstoppable_nosebleed": [
                   "severe nosebleed","heavy nosebleed",
                   "nosebleed will not stop","nosebleed won't stop",
                   "nosebleed is not stopping",
                   "nosebleed not stopping",
                   "nose bleeding will not stop",
                   "nose bleeding won't stop",
                   "bleeding from my nose will not stop",
                   "bleeding from my nose won't stop",
                   "bleeding from my nose is not stopping",
                   "bleeding from the nose will not stop",
                   "nosebleed for over","nosebleed for thirty",
                   "nosebleed for 30","nosebleed for twenty",
                   "nosebleed for 20","nosebleed for an hour",
                   # "that" / two-word "nose bleed" / bare
                   # "bleeding from nose" / "blood from nose"
                   # word orders of the same severe, prolonged or
                   # unstoppable nosebleed filed ROUTINE.
                   "nosebleed that will not stop",
                   "nosebleed that won't stop",
                   "nosebleed that is not stopping",
                   "severe nose bleed","heavy nose bleed",
                   "nose bleed will not stop","nose bleed won't stop",
                   "nose bleed is not stopping",
                   "nose bleed not stopping",
                   "nose bleed for an hour","nose bleed for 20",
                   "nose bleed for twenty","nose bleed for 30",
                   "nose bleed for thirty",
                   "bleeding from nose will not stop",
                   "bleeding from nose won't stop",
                   "bleeding from nose is not stopping",
                   "bleeding from nose not stopping",
                   "bleeding from nose for an hour",
                   "bleeding from my nose for an hour",
                   "bleeding from the nose for an hour",
                   "blood from nose will not stop",
                   "blood from nose won't stop",
                   "blood from nose is not stopping",
                   "blood from nose not stopping",
                   "blood from my nose will not stop",
                   "blood from my nose won't stop",
                   "blood from my nose is not stopping",
                   "blood from my nose not stopping",
                   "blood from the nose will not stop",
                   "blood from the nose won't stop",
                   "blood from the nose is not stopping",
                   "blood from the nose not stopping",
                   "naak se shadeed khoon","naak se khoon band nahi",
                   "naak se khoon ruk nahi",
                   "naak se bohat khoon","naak se boht khoon",
                   "naak se zyada khoon",
                   "ناک سے شدید خون","ناک سے خون بند نہیں",
                   "ناک سے خون رک نہیں","ناک سے بہت خون آ رہا",
                   "ناک سے زیادہ خون آ رہا",
                   # "nose is bleeding and ..." / "nose won't stop
                   # bleeding" / prolonged "has been bleeding"
                   # and khoon-before-bohat orders filed ROUTINE.
                   "nose is bleeding and won't stop",
                   "nose is bleeding and will not stop",
                   "nose is bleeding and is not stopping",
                   "nose is bleeding a lot",
                   "nose won't stop bleeding",
                   "nose will not stop bleeding",
                   "nose is not stopping bleeding",
                   "nose has been bleeding for half an hour",
                   "nose has been bleeding for 30 minutes",
                   "nose has been bleeding for thirty minutes",
                   "nose has been bleeding for 20 minutes",
                   "nose has been bleeding for twenty minutes",
                   "nose has been bleeding for an hour",
                   "naak se khoon bohat aa raha",
                   "naak se khoon boht aa raha",
                   "naak se khoon zyada aa raha",
                   "ناک سے خون بہت آ رہا",
                   "ناک سے خون زیادہ آ رہا"],
    # A suddenly pale / blue / cold limb filed ROUTINE with a normal
    # reading. Escalation only, no diagnosis or treatment advice;
    # negated forms ("my foot is not blue", "paon neela nahi hai",
    # Urdu-script negation) and merely cold hands/feet must not fire,
    # so a colour change or pale-and-cold wording is stated, not
    # bare "cold"/"thanda".
    "pale_blue_or_cold_limb": ["turned blue","gone blue","turning blue",
                   "foot is blue","leg is blue","hand is blue",
                   "arm is blue","toes are blue","fingers are blue",
                   "turned pale","gone pale","pale and cold",
                   "cold and pale","foot is pale","leg is pale",
                   "hand is pale","arm is pale",
                   "paon neela","pair neela","haath neela",
                   "tang neeli","ungliyan neeli",
                   "paon safed aur thanda","haath safed aur thanda",
                   "tang safed aur thandi",
                   "safed aur thanda ho gaya","safed aur thandi ho gayi",
                   "پاؤں نیلا ہو گیا","ہاتھ نیلا ہو گیا",
                   "ٹانگ نیلی ہو گئی","ہاتھ سفید اور ٹھنڈا ہو گیا",
                   "پاؤں سفید اور ٹھنڈا ہو گیا"],
    # Sudden staggering / loss of coordination filed ROUTINE with a
    # normal reading (severe dizziness and cannot-walk were covered,
    # this stroke-sign wording was not). Escalation only, no
    # diagnosis or treatment advice; negated forms ("not suddenly
    # staggering", "ladkhada nahi raha", Urdu-script negation) and
    # a trip/stumble with no sudden wording must not fire, so
    # sudden / veering / cannot-walk-straight wording is stated,
    # not bare "staggering"/"ladkhada".
    "sudden_staggering_or_loss_of_coordination": [
                   "suddenly staggering","sudden staggering",
                   "staggering to one side","veering to one side",
                   "veering to the left","veering to the right",
                   "cannot walk straight","can't walk straight",
                   "unable to walk straight",
                   "loss of coordination","lost coordination",
                   "suddenly uncoordinated","sudden uncoordination",
                   "achanak ladkhada","ladkhada raha","ladkhada rahi",
                   "seedha chal nahi","اچانک لڑکھڑا","لڑکھڑا رہا",
                   "لڑکھڑا رہی","سیدھا چل نہیں"],
    # Sudden double vision filed ROUTINE with a normal reading
    # unless the exact "sudden double vision" wording was used.
    # Escalation only, no diagnosis or treatment advice; negated
    # forms ("not suddenly seeing double", "do nazar nahi aa raha",
    # Urdu-script negation) must not fire, so sudden / started /
    # achanak wording is stated for the see-double forms.
    "sudden_double_vision": ["suddenly see double",
                   "suddenly seeing double","seeing double suddenly",
                   "sudden double vision","double vision suddenly",
                   "started seeing double","began seeing double",
                   "achanak do nazar","do do nazar aa raha",
                   "do do nazar aa rahi","har cheez do nazar",
                   "اچانک دو نظر","دو دو نظر آ رہا","دو دو نظر آ رہی",
                   "ہر چیز دو نظر"],
    # A suddenly drooping eyelid / inability to close one eye filed
    # ROUTINE with a normal reading (face drooping was covered, the
    # eyelid wording was not). Escalation only, no diagnosis or
    # treatment advice; negated forms ("no drooping eyelid",
    # "palak giri nahi hai", Urdu-script negation) and sleepy/heavy
    # eyelids or long-standing droopy eyelids must not fire, so the
    # drooping/drooped or cannot-close wording is stated, not bare
    # "droopy"/"palak".
    "sudden_drooping_eyelid_or_cannot_close_eye": [
                   "drooping eyelid","eyelid is drooping",
                   "eyelid drooping","eyelid drooped","eyelid droops",
                   "one eyelid droops","eyelid is drooped",
                   "eyelid has drooped","eyelid suddenly drooped",
                   "suddenly drooping eyelid",
                   "cannot close my eye","can't close my eye",
                   "unable to close my eye","cannot close one eye",
                   "can't close one eye","unable to close one eye",
                   "palak gir gayi","palak gir gaya",
                   "palak achanak gir","aankh band nahi ho rahi",
                   "aankh band nahi ho raha",
                   "پلک گر گئی","پلک اچانک گر",
                   "آنکھ بند نہیں ہو رہی"],
    # Sudden inability to lift a limb / a limb that stopped moving
    # or working filed ROUTINE with a normal reading ("cannot move"
    # was covered, "cannot lift my arm" and "arm suddenly stopped
    # moving" were not). Escalation only, no diagnosis or treatment
    # advice; negated forms ("not suddenly unable to lift my arm",
    # "baazu uthana mushkil nahi hai", Urdu-script can-lift form)
    # and not lifting heavy weights must not fire, so a named limb
    # is stated, not bare "cannot lift".
    "sudden_limb_cannot_lift_or_stopped_moving": [
                   "cannot lift my arm","can't lift my arm",
                   "unable to lift my arm","cannot lift my leg",
                   "can't lift my leg","unable to lift my leg",
                   "cannot lift my hand","can't lift my hand",
                   "unable to lift my hand",
                   # Side-qualified, "raise" and won't-lift wordings
                   # filed ROUTINE ("cannot lift my right arm",
                   # "can't raise my arm", "my leg won't lift");
                   # only the unqualified cannot-lift forms above
                   # were covered. A named limb is still stated, so
                   # not lifting weights/a box does not fire, and
                   # negated forms ("not unable to lift my right
                   # arm", "I can lift my arm fine") must not fire.
                   "cannot lift my right arm","can't lift my right arm",
                   "unable to lift my right arm",
                   "cannot lift my left arm","can't lift my left arm",
                   "unable to lift my left arm",
                   "cannot lift my right leg","can't lift my right leg",
                   "unable to lift my right leg",
                   "cannot lift my left leg","can't lift my left leg",
                   "unable to lift my left leg",
                   "cannot lift my right hand","can't lift my right hand",
                   "unable to lift my right hand",
                   "cannot lift my left hand","can't lift my left hand",
                   "unable to lift my left hand",
                   "cannot raise my arm","can't raise my arm",
                   "unable to raise my arm",
                   "cannot raise my right arm","can't raise my right arm",
                   "unable to raise my right arm",
                   "cannot raise my left arm","can't raise my left arm",
                   "unable to raise my left arm",
                   "cannot raise my leg","can't raise my leg",
                   "unable to raise my leg",
                   "cannot raise my right leg","can't raise my right leg",
                   "unable to raise my right leg",
                   "cannot raise my left leg","can't raise my left leg",
                   "unable to raise my left leg",
                   "cannot raise my hand","can't raise my hand",
                   "unable to raise my hand",
                   "arm won't lift","leg won't lift","hand won't lift",
                   "arm will not lift","leg will not lift",
                   "hand will not lift",
                   "arm suddenly stopped moving",
                   "leg suddenly stopped moving",
                   "hand suddenly stopped moving",
                   "arm stopped moving","leg stopped moving",
                   "hand stopped moving",
                   "hand suddenly stopped working",
                   "arm suddenly stopped working",
                   "baazu utha nahi sakta","baazu utha nahi sakti",
                   "bazu utha nahi sakta","haath utha nahi sakta",
                   "haath utha nahi sakti","tang utha nahi sakta",
                   "tang utha nahi sakti",
                   "baazu hilna band ho gaya",
                   "haath kaam karna band",
                   # Present-tense "is not moving / won't move" and
                   # Roman Urdu "hil nahi raha/rahi" filed ROUTINE
                   # (only stopped-moving / cannot-lift were covered).
                   "arm is not moving","arm not moving",
                   "leg is not moving","leg not moving",
                   "hand is not moving","hand not moving",
                   "foot is not moving","foot not moving",
                   "arm won't move","leg won't move",
                   "hand won't move","foot won't move",
                   "arm will not move","leg will not move",
                   "hand will not move","foot will not move",
                   "haath hil nahi raha","baazu hil nahi raha",
                   "bazu hil nahi raha","tang hil nahi rahi",
                   "pair hil nahi raha","haath hil nahi sakta",
                   "baazu hil nahi sakta","tang hil nahi sakti",
                   "بازو اٹھا نہیں سکتا","بازو اٹھا نہیں سکتی",
                   "ہاتھ اٹھا نہیں سکتا","ٹانگ اٹھا نہیں سکتا",
                   "بازو ہلا نہیں سکتا","بازو ہلنا بند ہو گیا",
                   "ہاتھ ہل نہیں رہا","بازو ہل نہیں رہا",
                   "ٹانگ ہل نہیں رہی",
                   # Arm drift / keeps falling and Urdu-script
                   # feminine cannot-lift forms filed ROUTINE.
                   "arm drifts down","arm drifting down",
                   "arm keeps falling down","arm keeps dropping down",
                   "left arm keeps falling","right arm keeps falling",
                   "ٹانگ اٹھا نہیں سکتی","ہاتھ اٹھا نہیں سکتی",
                   # taang (double-a) / plural taangein not-moving
                   # spellings filed ROUTINE although "tang hil nahi
                   # rahi" escalated.
                   "taang hil nahi rahi","taangein hil nahi rahi",
                   "taangein hil nahi raheen",
                   "taang hil nahi sakti","taangein hil nahi sakti",
                   "ٹانگیں ہل نہیں رہی","ٹانگیں ہل نہیں رہیں",
                   # "nahi pa raha/rahi" (not able to) forms filed
                   # ROUTINE although "utha nahi sakta" and "hil nahi
                   # raha" escalated. A named limb is still stated, so
                   # not lifting a weight/box does not fire, and the
                   # able forms ("haath utha pa raha hoon") must not.
                   "haath utha nahi pa raha","haath utha nahi pa rahi",
                   "baazu utha nahi pa raha","baazu utha nahi pa rahi",
                   "bazu utha nahi pa raha","bazu utha nahi pa rahi",
                   "tang utha nahi pa raha","tang utha nahi pa rahi",
                   "taang utha nahi pa raha","taang utha nahi pa rahi",
                   "taangein utha nahi pa rahi",
                   "taangein utha nahi pa raheen",
                   "pair utha nahi pa raha","pair utha nahi pa rahi",
                   "haath hil nahi pa raha","haath hil nahi pa rahi",
                   "baazu hil nahi pa raha","baazu hil nahi pa rahi",
                   "bazu hil nahi pa raha","bazu hil nahi pa rahi",
                   "tang hil nahi pa raha","tang hil nahi pa rahi",
                   "taang hil nahi pa raha","taang hil nahi pa rahi",
                   "taangein hil nahi pa rahi",
                   "taangein hil nahi pa raheen",
                   "pair hil nahi pa raha","pair hil nahi pa rahi",
                   "haath hila nahi pa raha","haath hila nahi pa rahi",
                   "baazu hila nahi pa raha","baazu hila nahi pa rahi",
                   "bazu hila nahi pa raha","bazu hila nahi pa rahi",
                   "tang hila nahi pa raha","tang hila nahi pa rahi",
                   "taang hila nahi pa raha","taang hila nahi pa rahi",
                   "taangein hila nahi pa rahi",
                   "taangein hila nahi pa raheen",
                   "pair hila nahi pa raha","pair hila nahi pa rahi",
                   "ہاتھ اٹھا نہیں پا رہا","ہاتھ اٹھا نہیں پا رہی",
                   "بازو اٹھا نہیں پا رہا","بازو اٹھا نہیں پا رہی",
                   "ٹانگ اٹھا نہیں پا رہا","ٹانگ اٹھا نہیں پا رہی",
                   "ٹانگیں اٹھا نہیں پا رہیں","پاؤں اٹھا نہیں پا رہا",
                   "ہاتھ ہل نہیں پا رہا","ہاتھ ہل نہیں پا رہی",
                   "بازو ہل نہیں پا رہا","ٹانگ ہل نہیں پا رہی",
                   "ٹانگیں ہل نہیں پا رہیں",
                   "ہاتھ ہلا نہیں پا رہا","بازو ہلا نہیں پا رہا",
                   "ٹانگ ہلا نہیں پا رہی",
                   # "achanak" (suddenly) between the limb and
                   # "hil nahi raha/rahi", and English limb-
                   # "suddenly numb", filed ROUTINE although the
                   # same forms without "achanak" / "went numb"
                   # escalated. A named limb is stated, so a limb
                   # moving again and negated numbness do not fire.
                   "haath achanak hil nahi raha",
                   "baazu achanak hil nahi raha",
                   "bazu achanak hil nahi raha",
                   "tang achanak hil nahi rahi",
                   "taang achanak hil nahi rahi",
                   "taangein achanak hil nahi rahi",
                   "taangein achanak hil nahi raheen",
                   "pair achanak hil nahi raha",
                   "arm suddenly numb","leg suddenly numb",
                   "hand suddenly numb","foot suddenly numb",
                   "ہاتھ اچانک ہل نہیں رہا","بازو اچانک ہل نہیں رہا",
                   "ٹانگ اچانک ہل نہیں رہی","ٹانگیں اچانک ہل نہیں رہیں"],
    # Sudden inability to smile / face or mouth hanging on one side
    # filed ROUTINE with a normal reading (face drooping was covered,
    # "cannot smile on one side" and Roman/Urdu forms were not).
    # Escalation only, no diagnosis or treatment advice; being able
    # to smile normally must not fire, so inability / one-side
    # hanging is stated, not bare "smile"/"muskura".
    "sudden_cannot_smile_or_face_hangs_one_side": [
                   "cannot smile","can't smile","unable to smile",
                   "smile is uneven","uneven smile",
                   "mouth hangs on one side","face hangs on one side",
                   "mouth hanging on one side",
                   "face hanging on one side",
                   "muskura nahi sakta","muskura nahi sakti",
                   "aik taraf muskura nahi",
                   "munh aik taraf latak gaya",
                   "chehra aik taraf latak gaya",
                   "munh ek taraf latak gaya",
                   "مسکرا نہیں سکتا","مسکرا نہیں سکتی",
                   "چہرہ ایک طرف لٹک گیا","منہ ایک طرف لٹک گیا"],
    # Tongue drooping/deviating to one side, mouth leaking from one
    # side, and English cannot-close-one-eye filed ROUTINE with a
    # normal reading (face drooping and Roman Urdu aankh band nahi
    # were covered). Escalation only, no diagnosis; negated forms
    # and closing the eye normally must not fire, so one-side /
    # inability wording is stated, not bare "tongue"/"eye".
    "tongue_one_side_mouth_leaking_cannot_close_eye": [
                   "tongue is drooping to one side",
                   "tongue droops to one side",
                   "tongue deviates to one side",
                   "tongue hangs to one side",
                   "tongue hanging to one side",
                   "tongue goes to one side",
                   "mouth is leaking from one side",
                   "mouth leaking from one side",
                   "water leaks from one side of my mouth",
                   "water leaking from one side of my mouth",
                   "cannot close my left eye",
                   "can't close my left eye",
                   "cannot close my right eye",
                   "can't close my right eye",
                   "cannot close one eye",
                   "can't close one eye",
                   "one eye will not close",
                   "eye will not close",
                   "zuban aik taraf latak gayi",
                   "zuban ek taraf latak gayi",
                   "munh se pani aik taraf se gir raha",
                   "munh se paani aik taraf se gir raha",
                   "زبان ایک طرف لٹک گئی",
                   "منہ سے پانی ایک طرف سے گر رہا"],
    # Sudden inability to grip / things dropping from one hand
    # filed ROUTINE with a normal reading (limb cannot-lift was
    # covered, grip loss was not). Escalation only, no diagnosis
    # or treatment advice; being able to grip normally must not
    # fire, so inability / dropping-from-hand is stated, not
    # bare "grip"/"pakad".
    "sudden_cannot_grip_or_dropping_from_hand": [
                   "cannot grip","can't grip","unable to grip",
                   "grip is weak in one hand","weak grip in one hand",
                   "grip weak in one hand","one hand grip is weak",
                   "lost my grip","grip suddenly gone",
                   "cannot hold anything","can't hold anything",
                   "unable to hold anything",
                   "things keep dropping from my hand",
                   "dropping things from my hand",
                   "dropping from my hand",
                   "pakad achanak khatam","pakad khatam ho gayi",
                   "haath se cheezein gir rahi",
                   "haath se cheezain gir rahi",
                   "cheezein haath se gir rahi",
                   "اچانک پکڑ ختم","پکڑ ختم ہو گئی",
                   "ہاتھ سے چیزیں گر رہی",
                   "چیزیں ہاتھ سے گر رہی",
                   # Hand-function loss filed ROUTINE although
                   # cannot-grip / dropping-from-my-hand escalated:
                   # fingers not moving, dropping from a named
                   # left/right hand, clumsy hand, cannot button /
                   # hold a cup / open hand / make a fist, grip
                   # gone in one hand, Urdu/Roman Urdu fingers not
                   # moving. Normal movement / can-do forms and
                   # negated dropping must not fire.
                   "fingers are not moving","fingers not moving",
                   "one hand keeps dropping things",
                   "dropping things from my left hand",
                   "dropping things from my right hand",
                   "hand is clumsy","cannot button my shirt",
                   "can't button my shirt","cannot hold a cup",
                   "can't hold a cup","grip is gone in one hand",
                   "hand will not open","cannot open my left hand",
                   "cannot open my right hand",
                   "cannot make a fist","can't make a fist",
                   "ungliyan nahi hil rahi","ungliyan nahi hil rahin",
                   "انگلیاں نہیں ہل رہیں"],
    # Sudden leg/foot dragging or foot drop filed ROUTINE with a
    # normal reading (cannot-lift and cannot-walk-straight were
    # covered, dragging was not). Escalation only, no diagnosis or
    # treatment advice; negated forms ("leg is not dragging",
    # "paon ghaseet nahi raha", Urdu-script negation), shoes
    # dragging on the floor, and long-standing foot drop since
    # childhood must not fire, so a named leg/foot dragging or
    # sudden foot-drop wording is stated, not bare "dragging".
    "sudden_leg_dragging_or_foot_drop": [
                   "leg is dragging","foot is dragging",
                   "dragging my leg","dragging my foot",
                   "leg started dragging","foot started dragging",
                   "sudden foot drop","suddenly foot drop",
                   "paon ghaseet raha","paon ghaseet rahi",
                   "tang ghaseet raha","tang ghaseet rahi",
                   "paon ghaseet kar chal","tang ghaseet kar chal",
                   "اچانک پاؤں گھسیٹ","پاؤں گھسیٹ رہا",
                   "پاؤں گھسیٹ رہی","ٹانگ گھسیٹ رہا",
                   # Leg-function loss filed ROUTINE: named-side
                   # dragging, knee buckling, leg giving way,
                   # stumbling to one side, cannot lift a named
                   # foot, leg will not bear weight, tripping over
                   # a foot, foot slapping the ground, Urdu-script
                   # dragging the leg while walking. Negated /
                   # can-do forms must not fire.
                   "dragging my left leg","dragging my right leg",
                   "dragging my left foot","dragging my right foot",
                   "knee keeps buckling","knee is buckling",
                   "leg gives way","leg gave way",
                   "stumbling to one side","stumble to one side",
                   "cannot lift my left foot",
                   "cannot lift my right foot",
                   "can't lift my left foot",
                   "can't lift my right foot",
                   "leg will not bear weight",
                   "leg won't bear weight",
                   "tripping over my left foot",
                   "tripping over my right foot",
                   "foot slaps the ground","foot slapping the ground",
                   "ٹانگ گھسیٹ کر چل","پاؤں گھسیٹ کر چل"],
    # Sudden difficulty understanding speech / words making no
    # sense filed ROUTINE with a normal reading (slurred speech
    # and words-not-coming-out were covered, not understanding
    # speech was not). Escalation only, no diagnosis or
    # treatment advice; being able to understand normally and
    # not understanding a foreign language must not fire, so
    # speech / what-people-are-saying / my-words wording is
    # stated, not bare "cannot understand"/"samajh nahi".
    "sudden_cannot_understand_speech_or_words_no_sense": [
                   "cannot understand speech",
                   "can't understand speech",
                   "unable to understand speech",
                   "cannot understand what people are saying",
                   "can't understand what people are saying",
                   "cannot understand what anyone is saying",
                   "can't understand what anyone is saying",
                   "cannot understand what they are saying",
                   "my words make no sense",
                   "words make no sense suddenly",
                   "speaking gibberish","talking gibberish",
                   "speech makes no sense",
                   "achanak baat samajh nahi",
                   "baat samajh nahi aa rahi",
                   "baat samajh nahi aa raha",
                   "logon ki baat samajh nahi",
                   "alfaz samajh nahi aa rahe",
                   "اچانک بات سمجھ نہیں",
                   "بات سمجھ نہیں آ رہی",
                   "لوگوں کی بات سمجھ نہیں",
                   "الفاظ سمجھ نہیں آ رہے"],
    # Unequal pupils (one pupil bigger / different sizes) filed
    # ROUTINE with a normal reading. Escalation only, no diagnosis;
    # equal pupils ("pupils are equal", "putliyan barabar hain")
    # and negated forms ("no unequal pupils") must not fire, so
    # inequality is stated, not bare "pupil".
    "unequal_pupils": ["one pupil is bigger","one pupil bigger",
                   "one pupil is larger","one pupil larger",
                   "pupils are unequal","unequal pupils",
                   "pupils are different sizes",
                   "pupil sizes are different",
                   "pupils are not equal",
                   "aik aankh ki putli bari","ek aankh ki putli bari",
                   "putliyan barabar nahi","putlian barabar nahi",
                   "ایک آنکھ کی پتلی بڑی","پتلیاں برابر نہیں"],
    # Curtain/shadow over vision, sudden shower of floaters or
    # flashes of light in an eye filed ROUTINE with a normal
    # reading (vision loss / double vision / unequal pupils were
    # covered, these were not). Escalation only, no diagnosis;
    # negated forms, room curtains and long-standing mild
    # floaters must not fire, so vision/eye wording or a sudden
    # shower/flashes wording is stated, not bare "curtain".
    "curtain_or_shadow_over_vision_or_sudden_floaters_flashes": [
                   "curtain over my vision","curtain over vision",
                   "curtain coming down over my vision",
                   "curtain is coming down over my vision",
                   "curtain coming down over my eye",
                   "curtain is coming down over my eye",
                   "curtain over my eye","shadow over my vision",
                   "shadow over vision","shadow over my eye",
                   "sudden shower of floaters",
                   "shower of floaters suddenly",
                   "sudden flashes of light in my eye",
                   "sudden flashes of light in my left eye",
                   "sudden flashes of light in my right eye",
                   "flashes of light suddenly in my eye",
                   "aankh ke samne parda","aankh ke saamne parda",
                   "nazar ke samne parda","nazar ke saamne parda",
                   "aankh mein achanak chamak",
                   "آنکھ کے سامنے پردہ","نظر کے سامنے پردہ",
                   "آنکھ میں اچانک چمک"],
    # A deep/gaping cut or wound filed ROUTINE with a normal
    # reading (only heavy bleeding / penetrating wounds were
    # covered). Escalation only, no diagnosis or treatment advice;
    # negated forms ("no deep cut", "gehra zakham nahi hai"), a
    # small cut, and a price "deep cut" must not fire, so the
    # deep/gaping wording is stated, not a bare "cut"/"zakham".
    "deep_cut_or_wound": ["deep cut","deep wound","deep gash",
                   "cut is deep","wound is deep","gaping wound",
                   "wound is gaping","deep laceration",
                   "gehra zakham","zakham gehra","gehra cut",
                   "gehra ghaao","گہرا زخم","زخم گہرا","گہرا گھاؤ"],
    # A fall from a height (roof, ladder, tree, balcony) filed
    # ROUTINE with a normal reading (only fallen-and-cannot-get-up
    # was covered). Escalation only, no diagnosis or treatment
    # advice; negated forms ("I have not fallen from a height",
    # "chat se gir nahi gaya", Urdu-script negation), a fall the
    # caller recovered from, and a near-fall ("girne wala tha
    # lekin bach gaya") must not fire, so the height source and
    # the completed-fall verb are stated, not bare "fell"/"gir".
    "fall_from_height": ["fell from the roof","fell from a roof",
                   "fallen from the roof","fallen from a roof",
                   "fell off the roof","fell off a roof",
                   "fell from a ladder","fell off a ladder",
                   "fallen from a ladder","fell from a height",
                   "fallen from a height","fell from a tree",
                   "fell off a tree","fallen from a tree",
                   "fell from the balcony","fell off the balcony",
                   "fell from scaffolding","fell off scaffolding",
                   "chat se gir gaya","chat se gir gayi",
                   "chhat se gir gaya","chhat se gir gayi",
                   "chat se neeche gir","chhat se neeche gir",
                   "oonchai se gir gaya","oonchai se gir gayi",
                   "unchai se gir gaya","unchai se gir gayi",
                   "darakht se gir gaya","darakht se gir gayi",
                   "چھت سے گر گیا","چھت سے گر گئی",
                   "اونچائی سے گر گیا","اونچائی سے گر گئی",
                   "درخت سے گر گیا","درخت سے گر گئی"],
    # Bowel-obstruction signs (cannot pass stool, faecal vomiting,
    # rigid/swollen-hard abdomen) filed ROUTINE with a normal
    # reading. Escalation only, no diagnosis; mild constipation,
    # passing stool normally, mild stomach gas and negated forms
    # ("pakhana band nahi hua") must not fire, so bare
    # "constipation"/"pait phool" are excluded.
    "bowel_obstruction_signs": ["cannot pass stool",
                   "can't pass stool","unable to pass stool",
                   "has not passed stool","have not passed stool",
                   "not passed stool since","no stool since",
                   "no stool for","cannot pass gas or stool",
                   "vomiting faeces","vomiting feces",
                   "faecal vomiting","fecal vomiting",
                   "vomited faeces","vomited feces",
                   "rigid abdomen","abdomen is rigid",
                   "abdomen is swollen and hard",
                   "stomach is swollen and hard",
                   "abdomen swollen hard","stomach swollen hard",
                   "bowel obstruction","intestinal obstruction",
                   "pakhana nahi ho raha","pakhana band ho gaya",
                   "pait sakht ho gaya","pait sakht ho gayi",
                   "pait phool gaya aur pakhana nahi",
                   "پاخانہ نہیں ہو رہا","پاخانہ بند ہو گیا",
                   "پیٹ سخت ہو گیا","پیٹ پھول گیا اور پاخانہ نہیں"],
    # Fruity/acetone breath or deep rapid breathing filed ROUTINE
    # with a normal reading. Escalation only, no diagnosis or
    # treatment advice; negated forms ("no fruity breath", "saans
    # gehra aur tez nahi hai"), eating fruit, a deep-breathing
    # exercise and breathing fast after a walk must not fire, so
    # the fruity/acetone or deep-and-rapid wording is stated.
    "fruity_breath_or_deep_rapid_breathing": ["fruity breath",
                   "breath smells fruity","breath smell fruity",
                   "smells fruity","smell fruity",
                   "fruity-smelling breath","fruity smelling breath",
                   "acetone breath","breath smells like acetone",
                   "breath smells of acetone",
                   "breath smells like nail polish",
                   "deep rapid breathing","deep and rapid breathing",
                   "rapid deep breathing","breathing deep and fast",
                   "breathing deeply and rapidly","kussmaul",
                   "saans gehra aur tez","gehra aur tez saans",
                   "munh se meethi boo","saans se meethi boo",
                   "سانس گہرا اور تیز","منہ سے میٹھی بو"],
    # Throat-closing / cannot-swallow-saliva forms filed ROUTINE
    # with a normal reading ("severe difficulty swallowing",
    # "gala band ho gaya"). Escalation only, no diagnosis;
    # negated forms and mild/occasional tablet-swallowing
    # difficulty must not fire, so severe/sudden/saliva wording
    # is stated.
    "throat_closing_or_cannot_swallow_saliva": [
                   "severe difficulty swallowing",
                   "sudden difficulty swallowing",
                   "suddenly difficulty swallowing",
                   "difficulty swallowing saliva",
                   "difficulty swallowing my saliva",
                   "throat feels like closing",
                   "throat feels like it is closing",
                   "throat feels like it's closing",
                   "feels like my throat is closing",
                   "drooling and unable to swallow",
                   "gala band ho gaya","gala band ho gayi",
                   "galla band ho gaya","laar nigal nahi pa raha",
                   "laar nigal nahi pa rahi",
                   "thook nigal nahi pa raha",
                   "thook nigal nahi pa rahi",
                   "لعاب نگل نہیں"],
    # Sudden memory loss filed ROUTINE with a normal reading.
    # Escalation only, no diagnosis; negated forms ("no sudden
    # memory loss") and ordinary forgetfulness ("I forgot my
    # medicine yesterday", "yaad nahi aa raha dawa li thi ya nahi")
    # must not fire, so the sudden wording is stated, not bare
    # "forgot" / "yaad nahi".
    "sudden_memory_loss": ["sudden memory loss","sudden amnesia",
                   "suddenly lost my memory","suddenly lost his memory",
                   "suddenly lost her memory",
                   "suddenly cannot remember","suddenly can't remember",
                   "suddenly can not remember",
                   "suddenly does not remember",
                   "suddenly doesn't remember",
                   "suddenly forgotten everything",
                   "suddenly forgot everything",
                   "achanak yaad nahi aa raha",
                   "achanak yaad nahi aa rahi",
                   "achanak kuch yaad nahi",
                   "achanak sab bhool gaya","achanak sab bhool gayi",
                   "اچانک کچھ یاد نہیں","اچانک سب بھول گیا",
                   "اچانک سب بھول گئی"],
    # A newborn/infant not feeding or lethargic filed ROUTINE with a
    # normal reading. Escalation only, no diagnosis; a baby feeding
    # well / sleeping normally and negated forms ("baby is not
    # refusing to feed") must not fire, so the baby/infant wording
    # is stated, not bare "not feeding".
    "infant_not_feeding_or_lethargic": ["newborn baby is not feeding",
                   "newborn is not feeding","baby is not feeding",
                   "baby not feeding","infant is not feeding",
                   "infant not feeding","baby has stopped feeding",
                   "baby stopped feeding","newborn stopped feeding",
                   "baby refusing to feed","baby refuses to feed",
                   "infant refusing to feed","baby will not feed",
                   "baby won't feed","baby is lethargic",
                   "infant is lethargic","newborn is lethargic",
                   "lethargic baby","lethargic infant",
                   "bacha doodh nahi pee raha",
                   "bachi doodh nahi pee rahi",
                   "nawzaida doodh nahi pee raha",
                   "bacha doodh peena band kar diya",
                   "بچہ دودھ نہیں پی رہا","نوزائیدہ دودھ نہیں پی رہا",
                   # "pi" spelling, stopped/refusing and has-not-fed
                   # forms filed ROUTINE although the "pee" spelling
                   # and "baby is not feeding" escalated. Feeding
                   # normally must not fire.
                   "bacha doodh nahi pi raha",
                   "bachi doodh nahi pi rahi",
                   "nawzaida bacha doodh nahi pi raha",
                   "nawzaida bachi doodh nahi pi rahi",
                   "bachay ne doodh peena band kar diya",
                   "bachi ne doodh peena band kar diya",
                   "bacha doodh peene se inkaar kar raha",
                   "bachi doodh peene se inkaar kar rahi",
                   "baby has not fed","newborn has not fed",
                   "infant has not fed","baby has not been feeding",
                   "newborn has not been feeding",
                   "baby is too sleepy to feed",
                   "newborn is too sleepy to feed",
                   "بچی دودھ نہیں پی رہی",
                   "نوزائیدہ بچی دودھ نہیں پی رہی"],
    # Uncontrolled / whole-body shaking filed ROUTINE with a normal
    # reading. Escalation only, no diagnosis; slight hand tremor,
    # shivering a little from cold and negated forms must not fire,
    # so the uncontrolled / cannot-stop / severe wording is stated,
    # not bare "shaking" / "kaanp".
    "uncontrolled_shaking": ["uncontrolled shaking",
                   "shaking uncontrollably","trembling uncontrollably",
                   "uncontrolled trembling","severe shaking",
                   "cannot stop shaking","can't stop shaking",
                   "can not stop shaking","cannot stop trembling",
                   "can't stop trembling","whole body is shaking",
                   "whole body shaking","entire body is shaking",
                   "body shaking uncontrollably",
                   "shadeed kapkapi","kaanpna ruk nahi raha",
                   "kaanpna ruk nahi rahi",
                   "jism kaanp raha hai ruk nahi",
                   "jism kaanp raha ruk nahi",
                   "شدید کپکپی","جسم کانپ رہا ہے رک نہیں",
                   "کانپنا رک نہیں رہا"],
    # A crush injury to a hand/foot/limb filed ROUTINE with a normal
    # reading. Escalation only, no diagnosis or treatment advice;
    # negated forms ("no crush injury", "haath kuchla nahi gaya"),
    # feeling emotionally crushed and crushed ice/garlic must not
    # fire, so a body part or "crush injury" is stated, not bare
    # "crushed".
    "crush_injury": ["crush injury","crushed my hand","crushed his hand",
                   "crushed her hand","crushed my foot","crushed his foot",
                   "crushed her foot","crushed my leg","crushed his leg",
                   "crushed her leg","crushed my arm","crushed my finger",
                   "crushed my fingers","crushed my toe","crushed my toes",
                   "hand is crushed","hand was crushed","foot is crushed",
                   "foot was crushed","leg is crushed","leg was crushed",
                   "arm is crushed","finger is crushed","fingers are crushed",
                   "limb is crushed","limb was crushed",
                   "haath kuchla gaya","haath kuchal gaya",
                   "paon kuchla gaya","tang kuchli gayi",
                   "baazu kuchla gaya","ungli kuchli gayi",
                   "ہاتھ کچلا گیا","پاؤں کچلا گیا","ٹانگ کچلی گئی",
                   "بازو کچلا گیا","انگلی کچلی گئی"],
    # A limb trapped/caught in a machine filed ROUTINE with a normal
    # reading (trapped-under-rubble and crush injury were covered,
    # machine entrapment was not). Escalation only, no diagnosis or
    # treatment advice; feeling trapped, trapped in traffic and
    # negated forms must not fire, so a body part + machine is
    # stated, not bare "trapped".
    "limb_trapped_in_machine": [
                   "hand trapped in the machine","hand is trapped in the machine",
                   "hand caught in the machine","hand is caught in the machine",
                   "hand stuck in the machine","arm trapped in the machine",
                   "arm is trapped in the machine","arm caught in the machine",
                   "finger trapped in the machine","finger caught in the machine",
                   "fingers trapped in the machine","leg trapped in the machine",
                   "foot trapped in the machine","foot caught in the machine",
                   "cannot free my hand from the machine",
                   "cannot pull my hand out of the machine",
                   "cannot remove my hand from the machine",
                   "haath machine mein phans gaya","haath machine mein phans gayi",
                   "ungli machine mein phans gayi","baazu machine mein phans gaya",
                   "paon machine mein phans gaya","tang machine mein phans gayi",
                   "ہاتھ مشین میں پھنس گیا","انگلی مشین میں پھنس گئی",
                   "بازو مشین میں پھنس گیا","پاؤں مشین میں پھنس گیا"],
    # A tooth knocked out by trauma filed ROUTINE with a normal
    # reading; replantation is time-sensitive, so escalate URGENT.
    # Escalation only, no diagnosis or treatment advice; mild
    # toothache, a child's loose tooth, a lost filling and negated
    # forms must not fire, so trauma wording is stated, not bare
    # "tooth came out" / "daant nikal gaya".
    "knocked_out_tooth": ["tooth knocked out","teeth knocked out",
                   "tooth was knocked out","tooth got knocked out",
                   "knocked my tooth out","knocked his tooth out",
                   "knocked her tooth out","knocked out my tooth",
                   "knocked out his tooth","knocked out her tooth",
                   "tooth came out when i fell",
                   "tooth fell out after the fall",
                   "girne se daant nikal gaya",
                   "chot se daant nikal gaya",
                   "chot lagne se daant nikal gaya",
                   "daant toot kar nikal gaya",
                   "چوٹ سے دانت نکل گیا","گرنے سے دانت نکل گیا"],
    # A suspected spinal injury filed ROUTINE with a normal reading
    # (fracture/head-injury wordings were covered, neck/back/spine
    # were not). Escalation only, no diagnosis or movement advice;
    # a sore back, mild neck pain and negated forms must not fire,
    # so break/spine/loss-of-feeling wording is stated, not bare
    # "back pain" / "neck pain".
    "suspected_spinal_injury": ["broken neck","neck is broken",
                   "broke my neck","broke his neck","broke her neck",
                   "broken back","back is broken",
                   "spinal injury","spine injury","injured his spine",
                   "injured her spine","injury to the spine",
                   "cannot feel his legs","cannot feel her legs",
                   "can't feel his legs","can't feel her legs",
                   "no feeling in his legs","no feeling in her legs",
                   "gardan toot gayi","gardan toot gaya",
                   "kamar toot gayi","reedh ki haddi toot gayi",
                   "reedh ki haddi mein chot",
                   "tangon mein hiss nahi","tangon mein ehsaas nahi",
                   "گردن ٹوٹ گئی","ریڑھ کی ہڈی ٹوٹ گئی",
                   "ٹانگوں میں حس نہیں"],
    # Smoke inhalation / trapped in a fire filed ROUTINE with a
    # normal reading (severe burns and gas leaks were covered, fire
    # smoke was not). Escalation only, no diagnosis or rescue advice;
    # cooking smoke, a smoke smell and negated forms must not fire,
    # so inhaling/trapped/on-fire wording is stated, not bare "smoke".
    "smoke_inhalation_or_trapped_in_fire": [
                   "smoke inhalation","inhaled smoke",
                   "inhaled a lot of smoke","inhaled thick smoke",
                   "inhale smoke","breathed in smoke",
                   "breathing in smoke","trapped in a burning",
                   "trapped in the burning","trapped in burning",
                   "trapped inside a burning","trapped inside burning",
                   "trapped in a fire","trapped in fire",
                   "trapped in the fire","stuck in a burning",
                   "stuck in burning","stuck in fire",
                   "cannot get out of the burning",
                   "can't get out of the burning",
                   "house is on fire","building is on fire",
                   "room is on fire",
                   "aag mein phans gaya","aag mein phans gayi",
                   "aag mein phans gaye","aag ke dhuwan",
                   "dhuwan saans mein chala gaya",
                   "dhuwan saans mein gaya",
                   "dhuwan saans mein bhar gaya",
                   "saans mein dhuwan chala gaya",
                   "saans mein dhuwan gaya",
                   "ghar mein aag lag gayi","kamre mein aag lag gayi",
                   "آگ میں پھنس گیا","آگ میں پھنس گئی",
                   "دھواں سانس میں چلا گیا","گھر میں آگ لگ گئی"],
    # Trapped in / swept away by flood water filed ROUTINE with a
    # normal reading (near-drowning and trapped-under-rubble were
    # covered, flood entrapment was not). Escalation only, no
    # rescue advice; flood water in the street and negated forms
    # must not fire, so trapped/swept-away wording is stated, not
    # bare "flood" / "selaab".
    "trapped_or_swept_away_by_flood": [
                   "trapped in flood","trapped in the flood",
                   "trapped in flood water","trapped in floodwater",
                   "trapped by flood","stuck in flood",
                   "stuck in the flood","trapped in rising water",
                   "stuck in rising water",
                   "swept away by flood","swept away by the flood",
                   "swept away in flood","carried away by flood",
                   "carried away by the flood",
                   "selaab mein phans gaya","selaab mein phans gayi",
                   "selaab mein phans gaye",
                   "selaab ke paani mein phans",
                   "paani mein phans gaya","paani mein phans gayi",
                   "selaab mein beh gaya","selaab mein beh gayi",
                   "selaab ka bahao le gaya",
                   "سیلاب میں پھنس گیا","سیلاب میں پھنس گئی",
                   "پانی میں پھنس گیا","سیلاب میں بہہ گیا"],
    # Hit / run over / crushed by a vehicle filed ROUTINE with a
    # normal reading. Escalation only, no diagnosis; a dented car,
    # a minor parking bump with no one hurt and negated forms must
    # not fire, so person-hit/run-over/crushed wording is stated,
    # not bare "car accident" / "takkar".
    "hit_or_run_over_by_vehicle": [
                   "run over by","was run over","got run over",
                   "hit by a car","hit by a bus","hit by a truck",
                   "hit by a motorcycle","hit by a motorbike",
                   "hit by a rickshaw","hit by a tractor",
                   "hit by a train","hit by a vehicle",
                   "knocked down by a car","knocked down by a bus",
                   "knocked down by a motorcycle",
                   "knocked down by a truck","knocked down by a vehicle",
                   "crushed under a car","crushed under a tractor",
                   "crushed under a truck","crushed under a bus",
                   "crushed under a vehicle","crushed by a vehicle",
                   "serious road accident","major road accident",
                   "gaari ne takkar maar di","gaari ne takkar mari",
                   "motorcycle ne takkar maar di",
                   "truck ne takkar maar di","bus ne takkar maar di",
                   "gaari ke neeche aa gaya","gaari ke neeche aa gayi",
                   "tractor ke neeche aa gaya","truck ke neeche aa gaya",
                   "gaari ne kuchal diya","truck ne kuchal diya",
                   "گاڑی نے ٹکر مار دی","گاڑی کے نیچے آ گیا",
                   "گاڑی کے نیچے آ گئی","ٹرک نے کچل دیا"],
    # Sudden / uncontrolled drooling filed ROUTINE with a normal
    # reading, although mouth leaking from one side and drooling
    # with inability to swallow escalated. Escalation only, no
    # diagnosis; baby drooling normally and negated forms must not
    # fire, so sudden/keep/one-side/cannot-control wording is
    # stated, not bare "drooling".
    "sudden_drooling_or_cannot_control_saliva": [
                   "suddenly drooling","started drooling suddenly",
                   "suddenly started drooling","keep drooling",
                   "drooling from one side","drooling from my mouth",
                   "saliva drooling","saliva is drooling",
                   "saliva leaking from my mouth",
                   "cannot control my saliva","can't control my saliva",
                   "cannot control saliva","drool coming out of my mouth",
                   "munh se raal gir","munh se laar gir",
                   "raal tapak rahi","laar tapak rahi",
                   "منہ سے رال گر","منہ سے لعاب گر","رال ٹپک رہی",
                   # Uncontrolled / cannot-stop drooling and saliva
                   # flowing (beh rahi) forms filed ROUTINE, although
                   # sudden drooling and cannot-control-saliva
                   # escalated. Uncontrolled/cannot-stop/flowing
                   # wording is stated, not bare "drooling", so a baby
                   # drooling normally and negated forms do not fire.
                   "drooling uncontrollably","uncontrolled drooling",
                   "cannot stop drooling","can't stop drooling",
                   "can not stop drooling",
                   "saliva flowing from","saliva is flowing from",
                   "drool flowing from","drool is flowing from",
                   "saliva flowing out","drool flowing out",
                   "drooling and cannot close",
                   "drooling and can't close",
                   "raal beh rahi","laar beh rahi",
                   "raal beh raha","laar beh raha",
                   "منہ سے رال بہہ","رال بہہ رہی","لعاب بہہ رہا"],
    # Sudden altered mental state in plain English filed ROUTINE
    # with a normal reading, although sudden confusion and Roman
    # Urdu not-recognising-people escalated. Escalation only, no
    # diagnosis; bare "confused" (medicine timing), can-recognise
    # and negated forms must not fire, so sudden/cannot-recognise
    # wording is stated.
    "sudden_altered_mental_state": [
                   "suddenly feel confused","feel confused suddenly",
                   "suddenly feeling confused",
                   "cannot recognize","can't recognize",
                   "cannot recognise","can't recognise",
                   "does not recognize","doesn't recognize",
                   "does not recognise","doesn't recognise",
                   "not recognizing anyone","not recognising anyone",
                   "does not know who i am","doesn't know who i am",
                   "does not know who he is","does not know who she is",
                   "sudden personality change",
                   "sudden behaviour change","sudden behavior change",
                   "acting strange suddenly","suddenly acting strange",
                   "suddenly not himself","suddenly not herself",
                   "achanak ajeeb bartao","اچانک عجیب برتاؤ"],
    # Oral tingling/itching, stridor/noisy breathing and sudden
    # hoarse/muffled voice filed ROUTINE with a normal reading,
    # although lip/tongue swelling and throat tightness escalated.
    # Escalation only, no diagnosis; negated forms, an itchy arm
    # and a mild rash must not fire, so the airway site or sudden
    # voice wording is stated, not bare "tingling"/"itching".
    "oral_tingling_itching_or_noisy_breathing": [
                   "lips are tingling","lips tingling",
                   "tingling in my lips","tongue is tingling",
                   "tongue tingling","tingling in my tongue",
                   "mouth is tingling","tingling in my mouth",
                   "throat is itching","itching in my throat",
                   "mouth is itching","itching in my mouth",
                   "lips are itching","tongue is itching",
                   "honton mein jhanjhanahat","zuban mein jhanjhanahat",
                   "munh mein khujli","gale mein khujli",
                   "honton par khujli",
                   "stridor","noisy breathing","breathing is noisy",
                   "whistling sound when breathing",
                   "suddenly hoarse","voice suddenly became hoarse",
                   "sudden hoarseness","voice suddenly muffled",
                   "suddenly muffled",
                   # Sudden voice-loss / throat-closed forms filed
                   # ROUTINE, although sudden hoarseness and throat
                   # closing escalated. Sudden/closed wording is
                   # stated, so a mild sore throat, a voice a bit
                   # hoarse since yesterday and negated forms
                   # ("voice has not suddenly gone", "awaz achanak
                   # band nahi hui") do not fire.
                   "voice has suddenly gone","voice suddenly gone",
                   "suddenly lost my voice","suddenly lost his voice",
                   "suddenly lost her voice",
                   "voice suddenly disappeared",
                   "voice has suddenly disappeared",
                   "throat feels closed","throat is closed up",
                   "throat closed up","throat feels closed up",
                   "awaz achanak band","awaaz achanak band",
                   "awaz achanak chali gayi",
                   "gala band mehsoos",
                   "آواز اچانک بند","اچانک آواز بند",
                   "آواز اچانک چلی گئی",
                   "ہونٹوں میں جھنجھناہٹ","زبان میں جھنجھناہٹ",
                   "منہ میں کھجلی","گلہ میں کھجلی"],
    # Oral numbness in Roman Urdu / Urdu script (sunn pan, plural
    # "hont sunn ho gaye") filed ROUTINE with a normal reading,
    # although English lip/tongue numbness and singular "munh sunn
    # ho gaya" escalated. Escalation only, no diagnosis; negated
    # forms and a non-airway site ("pair mein sunn pan") must not
    # fire, so the airway site is stated, not bare "sunn pan".
    "oral_numbness_sunn_pan": [
                   "honton mein sunn pan","honton par sunn pan",
                   "hont sunn ho gaye","honton sunn",
                   "munh mein sunn pan","zuban mein sunn pan",
                   "gale mein sunn pan","gala mein sunn pan",
                   "chehre par sunn pan","chehre mein sunn pan",
                   "ہونٹ سن","زبان سن","منہ سن","گلہ سن",
                   "ہونٹوں میں سن پن","منہ میں سن پن",
                   "زبان میں سن پن","چہرے پر سن پن"],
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
    # "do nazar nahi aa raha" = NOT seeing double; the "nazar nahi"
    # phrase (cannot see) must not fire on it. Same for "dohri nazar
    # nahi hai" (no double vision) and "sab kala nazar nahi aa raha"
    # (not seeing everything black), and in Urdu script.
    if phrase == "nazar nahi" and _re.search(
            r"\b(?:do|dohri|dohari|kala|kaala)\s+$", t[:idx]):
        return True
    if phrase.startswith("نظر نہیں") and t[:idx].rstrip().endswith(
            ("دو", "دوہری", "کالا")):
        return True
    # "blue lipstick" contains "blue lips" as a substring.
    if phrase == "blue lips" and t[idx + len(phrase):].startswith("tick"):
        return True
    # "severe painkiller shortage" contains "severe pain"; the plural
    # "severe pains" / "chest pains" must still flag.
    if phrase.endswith("pain") and t[idx + len(phrase):].startswith(
            "killer"):
        return True
    # A price "deep cut" is not a wound.
    if phrase == "deep cut" and _re.match(
            r"\s+in\s+(?:[a-z]+\s+){0,2}?(?:price|prices|cost|costs|rate|rates)\b",
            t[idx + len(phrase):]):
        return True
    # "unconscious bias" is not a loss of consciousness.
    if phrase == "unconscious" and _re.match(
            r"\s+bias\b", t[idx + len(phrase):]):
        return True
    # "no breathing difficulty" / "not breathing problems" denies a
    # difficulty; it is not a report of absent breathing.
    if phrase in ("no breathing", "not breathing") and _re.match(
            r"\s+(?:difficulty|difficulties|trouble|problems?|issues?)\b",
            t[idx + len(phrase):]):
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
                ("ہے", "ہیں", "ہوں", "تھا", "تھی", "تھے", "ہوا", "ہوئی", "ہوئے", "ہو", "آ",
                 "آیا", "آئی", "آئے",
                 "لگی", "لگا", "گئی", "گیا", "گری", "گرا", "پڑا", "پڑی")):
            return True
    # A bare trailing "no" answering the phrase: "chest pain? no".
    # "chest pain, no doubt" / "chest pain not going away" still flag.
    if _re.fullmatch(r"[\s?.,!]*no[\s.!?]*", after):
        return True
    return False


# Severe-burn word orders a substring list cannot state: the severity
# word separated from the verb ("burned my hand badly", "burnt his arm
# badly", "jal gaya hai shadeed") filed ROUTINE, while the contiguous
# "burned badly" / "shadeed jal" already escalated. Same clause only
# (no comma/period between verb and severity), negation checked on the
# whole match, and a mild burn ("burned my hand a little") never fires.
_SEVERE_BURN_PATTERNS = (
    _re.compile(r"\b(?:burned|burnt)\b[^,;.!?]{0,30}?\bbadly\b"),
    _re.compile(r"\bburn\s+is\s+(?:very\s+)?severe\b"),
    _re.compile(r"\bjal\s+(?:gaya|gayi|gaye)\b[^,;.!?]{0,20}?\bshadeed\b"),
)


# Site-specific severe pain filed ROUTINE with a normal reading: the
# generic phrases ("severe pain", "pain is severe") escalate, but a
# body site between the severity word and "pain" ("severe shoulder
# pain", "unbearable knee pain", "pain in my shoulder is severe",
# "shoulder pain is severe") broke the contiguous phrases, and only
# a few sites (back, leg, jaw, abdomen, head) had their own entries.
# Same severity words as the generic list, site words only between
# them, negation checked on the whole match; mild pain and "shoulder
# pain is not severe" never fire.
_SEVERE_PAIN_PATTERNS = (
    _re.compile(r"\b(?:severe|unbearable|excruciating|worst)\s+"
                r"(?:[a-z]+\s+){1,3}pain\b"),
    _re.compile(r"\bpain\s+in\s+(?:my\s+|the\s+|his\s+|her\s+)?"
                r"(?:[a-z]+\s+){0,2}?(?:is|feels)\s+(?:very\s+)?"
                r"(?:severe|unbearable|excruciating)\b"),
    _re.compile(r"\b[a-z]+\s+pain\s+(?:is|feels)\s+(?:very\s+)?"
                r"(?:severe|unbearable|excruciating)\b"),
)


# A numeric high temperature filed ROUTINE: "fever 105 degrees",
# "temperature 104", "bukhar 104 hai", "39.5 degree bukhar" (only the
# words "high fever" / "tez bukhar" were covered). The fever /
# temperature / bukhar label must be stated next to the number, so a
# bare number or a room temperature never fires. Threshold is
# 103 F / 39.4 C; a mild fever (100 F, 38 C) does not fire.
_HIGH_FEVER_NUMERIC = _re.compile(
    r"\b(?:fever|temperature|temp|bukhar)\b[^,;.!?]{0,20}?"
    r"\b(\d{2,3}(?:\.\d)?)\b"
    r"|\b(\d{2,3}(?:\.\d)?)\s*(?:degrees?|°)?\s*(?:fever|bukhar)\b"
    r"|بخار[^,;.!?،۔؟]{0,20}?(\d{2,3}(?:\.\d)?)")


def _numeric_high_fever(t):
    for match in _HIGH_FEVER_NUMERIC.finditer(t):
        value = float(next(g for g in match.groups() if g is not None))
        # 39-45 reads as Celsius, 100-115 as Fahrenheit; anything
        # else next to the label is not a body temperature.
        if not ((39.4 <= value <= 45) or (103 <= value <= 115)):
            continue
        if _re.search(r"\b(?:not|nahi|nahin)\b", match.group(0)):
            continue  # "fever is not 104, it is 100"
        before = _CLAUSE_BREAKS.split(t[:match.start()])[-1]
        if _re.search(r"\b(?:room|weather|outside|ambient)\b",
                      " ".join(_re.findall(r"[a-z']+", before)[-3:])):
            continue  # room temperature, not the caller's
        if not _is_negated(t, match.start(), match.group(0)):
            return True
    return False


# A numeric low oxygen saturation filed ROUTINE: "oxygen 88",
# "SpO2 89", "saturation 85 percent" (no oxygen wording was covered).
# The oxygen / SpO2 / saturation label must be stated next to the
# number, and the value must read as a saturation (50-89), so an
# oxygen flow rate ("oxygen 2 litres") or a normal saturation
# ("oxygen 98") never fires. Escalation only, no diagnosis.
_LOW_OXYGEN_NUMERIC = _re.compile(
    r"\b(?:oxygen\s+saturation|oxygen\s+level|oxygen|spo2|sp\s*o2|"
    r"o2\s+saturation|saturation)\b[^,;.!?]{0,20}?\b(\d{2,3})\b"
    r"|آکسیجن[^,;.!?،۔؟]{0,20}?(\d{2,3})")


def _numeric_low_oxygen(t):
    for match in _LOW_OXYGEN_NUMERIC.finditer(t):
        value = int(next(g for g in match.groups() if g is not None))
        if not (50 <= value <= 89):
            continue
        if _re.search(r"\b(?:not|nahi|nahin)\b", match.group(0)):
            continue  # "oxygen is not 88, it is 98"
        if not _is_negated(t, match.start(), match.group(0)):
            return True
    return False


# A numeric extreme blood sugar filed ROUTINE: "sugar 40",
# "glucose 45 mg/dl", "sugar 450 hai" (only low/very-high wording was
# covered). The sugar / glucose label must be stated next to the
# number; mg/dL thresholds are <70 (low) and >=400 (very high), or
# <3.9 / >=22.2 when mmol is stated. A normal/raised reading
# (120/180/250), table sugar ("sugar 2 spoons", "sugar 500 grams")
# and negated forms never fire. Escalation only, no diagnosis.
_BLOOD_SUGAR_NUMERIC = _re.compile(
    r"\b(?:blood\s+sugar|sugar|glucose)\b[^,;.!?]{0,20}?"
    r"\b(\d{1,3}(?:\.\d)?)\b"
    r"|\b(\d{1,3}(?:\.\d)?)\s*(?:mg/dl|mmol(?:/l)?)?\s*"
    r"(?:blood\s+sugar|sugar|glucose)\b"
    r"|شوگر[^,;.!?،۔؟]{0,20}?(\d{1,3}(?:\.\d)?)")


def _numeric_blood_sugar(t):
    hits = []
    for match in _BLOOD_SUGAR_NUMERIC.finditer(t):
        value = float(next(g for g in match.groups() if g is not None))
        after = t[match.end():match.end() + 20]
        if _re.match(r"\s*(?:spoons?|grams?|kg|cups?|rupees?|"
                     r"chammach|packets?)\b", after):
            continue  # table sugar / price, not a blood reading
        if _re.search(r"\b(?:not|nahi|nahin)\b", match.group(0)):
            continue  # "sugar is not 40, it is 120"
        if _re.search(r"\bnahi\b", after[:12]):
            continue  # "sugar 40 nahi hai, 120 hai"
        # A decimal value ("sugar 2.5", "sugar 28.5") is an mmol/L
        # reading even when the unit is unstated: mg/dL readings are
        # whole numbers, and 28.5 must not read as a low mg/dL value.
        mmol = ("mmol" in match.group(0) or "mmol" in after
                or "." in next(g for g in match.groups()
                               if g is not None))
        if mmol:
            flag = ("low_blood_sugar" if 1 <= value < 3.9 else
                    "very_high_blood_sugar" if value >= 22.2 else None)
        else:
            flag = ("low_blood_sugar" if 10 <= value < 70 else
                    "very_high_blood_sugar" if 400 <= value <= 900
                    else None)
        if flag and flag not in hits and not _is_negated(
                t, match.start(), match.group(0)):
            hits.append(flag)
    return hits


# A numeric extreme pulse stated in the symptom text filed ROUTINE:
# "pulse 180", "heart rate is 35", "nabz 160 hai" (only racing /
# irregular wording was covered, and the extracted-pulse review rule
# never sees a value mentioned only as a symptom). The pulse / heart
# rate / nabz label must be stated next to the number. Only extremes
# escalate URGENT (>=150 or <=40); a raised 120-149 or low 41-49
# stays with the extracted-pulse clinician-review rule, and a normal
# reading never fires. Escalation only, no diagnosis.
_EXTREME_PULSE_NUMERIC = _re.compile(
    r"\b(?:heart\s+rate|heartbeat|heart\s+beat|pulse|nabz|"
    r"dhadkan|dharkan)\b[^,;.!?]{0,20}?\b(\d{2,3})\b"
    r"|\b(\d{2,3})\s*(?:bpm\s*)?(?:pulse|nabz|dhadkan|dharkan)\b"
    r"|(?:نبض|دھڑکن)[^,;.!?،۔؟]{0,20}?(\d{2,3})")


def _numeric_extreme_pulse(t):
    hits = []
    for match in _EXTREME_PULSE_NUMERIC.finditer(t):
        value = int(next(g for g in match.groups() if g is not None))
        after = t[match.end():match.end() + 20]
        if _re.search(r"\b(?:not|nahi|nahin)\b", match.group(0)):
            continue  # "pulse is not 180, it is 72"
        if _re.search(r"\bnahi\b", after[:12]):
            continue  # "pulse 180 nahi hai, 72 hai"
        before = _CLAUSE_BREAKS.split(t[:match.start()])[-1]
        if _re.search(r"\b(?:target|maximum|max)\b",
                      " ".join(_re.findall(r"[a-z']+", before)[-3:])):
            continue  # an exercise target, not the caller's reading
        flag = ("extreme_fast_pulse" if 150 <= value <= 220 else
                "extreme_slow_pulse" if 20 <= value <= 40 else None)
        if flag and flag not in hits and not _is_negated(
                t, match.start(), match.group(0)):
            hits.append(flag)
    return hits


# A numeric extreme respiratory rate stated in the symptom text filed
# ROUTINE: "respiratory rate 35", "breathing 35 times a minute",
# "saans 8 per minute" (only difficulty-breathing wording was
# covered). An explicit rate label, or a breaths-per-minute unit,
# must be stated next to the number, so a bare number never fires.
# Only extremes escalate URGENT (>=30 or <=8 breaths/min for an
# adult caller); a normal 12-20 or raised 21-29 reading never
# fires. Escalation only, no diagnosis.
_EXTREME_RESPIRATORY_RATE_NUMERIC = _re.compile(
    r"\b(?:respiratory\s+rate|breathing\s+rate|breath\s+rate|"
    r"respiration\s+rate|breaths\s+per\s+minute|"
    r"saans\s+ki\s+(?:raftaar|raftar|speed))\b[^,;.!?]{0,20}?"
    r"\b(\d{1,2})\b"
    r"|\b(\d{1,2})\s*breaths?\s+(?:per|a|/)\s*(?:minute|min)\b"
    r"|\bbreathing\b[^,;.!?]{0,15}?\b(\d{1,2})\s+times\s+"
    r"(?:a|per)\s+minute\b"
    r"|\bsaans\b[^,;.!?]{0,15}?\b(\d{1,2})\s*"
    r"(?:per\s+minute|minute\s+mein|/\s*min)\b"
    r"|\b(\d{1,2})\s+saans\s+(?:per\s+minute|minute\s+mein)\b"
    r"|سانس\s+کی\s+رفتار[^,;.!?،۔؟]{0,20}?(\d{1,2})")


def _numeric_extreme_respiratory_rate(t):
    hits = []
    for match in _EXTREME_RESPIRATORY_RATE_NUMERIC.finditer(t):
        value = int(next(g for g in match.groups() if g is not None))
        after = t[match.end():match.end() + 20]
        if _re.search(r"\b(?:not|nahi|nahin)\b", match.group(0)):
            continue  # "respiratory rate is not 35, it is 16"
        if _re.search(r"\bnahi\b", after[:12]):
            continue  # "saans 35 per minute nahi hai, 16 hai"
        before = _CLAUSE_BREAKS.split(t[:match.start()])[-1]
        if _re.search(r"\b(?:target|maximum|max)\b",
                      " ".join(_re.findall(r"[a-z']+", before)[-3:])):
            continue  # an exercise target, not the caller's reading
        flag = ("extreme_fast_breathing_rate" if 30 <= value <= 60 else
                "extreme_slow_breathing_rate" if value <= 8 else None)
        if flag and flag not in hits and not _is_negated(
                t, match.start(), match.group(0)):
            hits.append(flag)
    return hits


# A numeric low body temperature filed ROUTINE: "body temperature
# 34.5", "temperature 93 degrees", "darja hararat 34 hai" (only the
# numeric high-fever rule existed). The temperature / darja hararat
# label must be stated next to the number, and the value must read
# below 35 C / 95 F, so a normal reading (36.5 / 98.6), a room or
# weather temperature and negated forms never fire. Escalation only,
# no diagnosis.
_LOW_BODY_TEMPERATURE_NUMERIC = _re.compile(
    r"\b(?:body\s+temperature|temperature|temp|"
    r"(?:jism\s+ka\s+)?darja\s+hararat)\b[^,;.!?]{0,20}?"
    r"\b(\d{2,3}(?:\.\d)?)\b"
    r"|\b(\d{2,3}(?:\.\d)?)\s*(?:degrees?|°)\s*"
    r"(?:temperature|darja\s+hararat)\b"
    r"|درجہ حرارت[^,;.!?،۔؟]{0,20}?(\d{2,3}(?:\.\d)?)")


def _numeric_low_body_temperature(t):
    for match in _LOW_BODY_TEMPERATURE_NUMERIC.finditer(t):
        value = float(next(g for g in match.groups() if g is not None))
        # 25-34.9 reads as Celsius, 77-94.9 as Fahrenheit; anything
        # else next to the label is not a low body temperature.
        if not ((25 <= value < 35) or (77 <= value < 95)):
            continue
        if _re.search(r"\b(?:not|nahi|nahin|room|weather|outside|"
                      r"ambient)\b", match.group(0)):
            continue  # negated, or not the caller's temperature
        after = t[match.end():match.end() + 20]
        if _re.search(r"\bnahi\b", after[:12]):
            continue  # "temperature 34 nahi hai, 37 hai"
        before = _CLAUSE_BREAKS.split(t[:match.start()])[-1]
        if _re.search(r"\b(?:room|weather|outside|ambient)\b",
                      " ".join(_re.findall(r"[a-z']+", before)[-3:])):
            continue  # room temperature, not the caller's
        if not _is_negated(t, match.start(), match.group(0)):
            return True
    return False


# A numeric extreme BP stated in the symptom text filed ROUTINE when
# the confirmed reading was normal: "bp 220/130 hai", "blood pressure
# is 190 over 110", "bp 75/45" (the extracted-reading rules never see
# a second reading mentioned only as a symptom). The bp / blood
# pressure label must be stated next to the numbers, so a bare
# fraction or date never fires. Very high uses the same thresholds
# as evaluate() (>=180 systolic or >=120 diastolic); very low is the
# extreme end of its low-reading review range (<=80 / <=50). A
# normal or merely raised reading, a stated target and negated
# forms never fire. Escalation only, no diagnosis.
_EXTREME_BP_NUMERIC = _re.compile(
    r"\b(?:blood\s+pressure|bp)\b[^,;.!?]{0,20}?"
    r"\b(\d{2,3})\s*(?:/|over|by)\s*(\d{2,3})\b"
    r"|\b(\d{2,3})\s*(?:/|over)\s*(\d{2,3})\s*"
    r"(?:blood\s+pressure|bp)\b"
    r"|\b(?:blood\s+pressure|bp|systolic)\b[^,;.!?]{0,20}?"
    r"\b(\d{2,3})\b(?!\s*(?:/|over|by)\s*\d)"
    r"|\bdiastolic\b[^,;.!?]{0,20}?\b(\d{2,3})\b"
    r"|بلڈ\s*پریشر[^,;.!?،۔؟]{0,20}?(\d{2,3})\s*/\s*(\d{2,3})")


def _numeric_extreme_bp(t):
    hits = []
    for match in _EXTREME_BP_NUMERIC.finditer(t):
        groups = match.groups()
        if groups[0] is not None:
            systolic, diastolic = int(groups[0]), int(groups[1])
        elif groups[2] is not None:
            systolic, diastolic = int(groups[2]), int(groups[3])
        elif groups[6] is not None:
            systolic, diastolic = int(groups[6]), int(groups[7])
        elif groups[4] is not None:
            systolic, diastolic = int(groups[4]), None
        else:
            systolic, diastolic = None, int(groups[5])
        if systolic is not None and not (50 <= systolic <= 260):
            continue
        if diastolic is not None and not (30 <= diastolic <= 160):
            continue
        if (systolic is not None and diastolic is not None
                and diastolic >= systolic):
            continue  # not a plausible reading (date, ratio, ...)
        if _re.search(r"\b(?:not|nahi|nahin)\b", match.group(0)):
            continue  # "bp is not 220/130, it is 128/84"
        after = t[match.end():match.end() + 20]
        if _re.search(r"\bnahi\b", after[:12]):
            continue  # "bp 220/130 nahi hai, 128/84 hai"
        before = _CLAUSE_BREAKS.split(t[:match.start()])[-1]
        if _re.search(r"\b(?:target|maximum|max|below|under|less)\b",
                      " ".join(_re.findall(r"[a-z']+", before)[-3:])):
            continue  # a stated target, not the caller's reading
        if ((systolic is not None and systolic >= 180)
                or (diastolic is not None and diastolic >= 120)):
            flag = "very_high_bp_reading"
        elif ((systolic is not None and systolic <= 80)
                or (diastolic is not None and diastolic <= 50)):
            flag = "very_low_bp_reading"
        else:
            flag = None
        if flag and flag not in hits and not _is_negated(
                t, match.start(), match.group(0)):
            hits.append(flag)
    return hits


def _normalize_symptom_text(text):
    # Typed / transcribed punctuation variants filed ROUTINE: double
    # spaces, tabs, newlines and non-breaking spaces inside a phrase
    # ("chest  pain", "seene mein dard" with NBSPs), hyphen-joined
    # compounds ("chest-pain", "shortness-of-breath", "saans-nahi")
    # and curly/backtick apostrophes ("can’t breathe") all missed,
    # while "I don’t have chest pain" falsely escalated because the
    # curly "n’t" negation was not recognised. Normalise those forms
    # before matching; a spaced em/en dash is a clause break, so
    # "no sleep — chest pain" still flags. Phrases are normalised
    # the same way, so hyphenated phrases ("one-sided weakness",
    # "coffee-ground vomit") still match.
    # Roman Urdu "me" is the same word as "mein" (in): "khansi me
    # khoon", "peshab me khoon" and "ulti me khoon" filed ROUTINE
    # because only the mein/main spellings were listed, although
    # "seene me dard" had been patched phrase by phrase. Normalise
    # the standalone word on both sides instead, so every mein
    # phrase gains its me spelling; phrases containing English
    # "me" ("lightning hit me") normalise the same way and still
    # match, and a bare English "tell me" creates no phrase.
    t = str(text or "").lower()
    t = _re.sub(r"[’‘`´′]", "'", t)
    t = _re.sub(r"\s+", " ", t)
    t = _re.sub(r"\s[–—―]\s", ", ", t)
    t = _re.sub(r"(?<=[^\W_])[-‐-―](?=[^\W_])", " ", t)
    t = _re.sub(r"\bme\b", "mein", t)
    return t


def detect_red_flags(text):
    """Detect red-flag phrases, ignoring explicitly negated mentions
    (e.g. "no chest pain" must not trigger urgent escalation, and a
    negator in another clause must not hide a real symptom)."""
    t = _normalize_symptom_text(text)
    hits = []
    for name, phrases in RED_FLAGS.items():
        for phrase in phrases:
            phrase = _normalize_symptom_text(phrase)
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
    if "severe_burn" not in hits:
        for pattern in _SEVERE_BURN_PATTERNS:
            match = pattern.search(t)
            if match and not _is_negated(t, match.start(), match.group(0)):
                hits.append("severe_burn")
                break
    if "severe_or_unbearable_pain" not in hits:
        for pattern in _SEVERE_PAIN_PATTERNS:
            for match in pattern.finditer(t):
                if not _is_negated(t, match.start(), match.group(0)):
                    hits.append("severe_or_unbearable_pain")
                    break
            if "severe_or_unbearable_pain" in hits:
                break
    if "high_fever" not in hits and _numeric_high_fever(t):
        hits.append("high_fever")
    if "low_body_temperature" not in hits and \
            _numeric_low_body_temperature(t):
        hits.append("low_body_temperature")
    if "low_oxygen_saturation" not in hits and _numeric_low_oxygen(t):
        hits.append("low_oxygen_saturation")
    for flag in _numeric_blood_sugar(t):
        if flag not in hits:
            hits.append(flag)
    for flag in _numeric_extreme_pulse(t):
        if flag not in hits:
            hits.append(flag)
    for flag in _numeric_extreme_respiratory_rate(t):
        if flag not in hits:
            hits.append(flag)
    for flag in _numeric_extreme_bp(t):
        if flag not in hits:
            hits.append(flag)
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
