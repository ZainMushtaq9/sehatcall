"""Urdu/English BP extraction. Deterministic, no LLM needed for MVP."""
import re

URDU_DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹", "0123456789")
# Roman Urdu / Urdu number words (common spoken forms)
WORDS = {
    "zero":0,"one":1,"two":2,"three":3,"four":4,"five":5,"six":6,"seven":7,"eight":8,"nine":9,"ten":10,
    "eleven":11,"twelve":12,"thirteen":13,"fourteen":14,"fifteen":15,"sixteen":16,"seventeen":17,"eighteen":18,"nineteen":19,
    "twenty":20,"thirty":30,"forty":40,"fifty":50,"sixty":60,"seventy":70,"eighty":80,"ninety":90,
    "hundred":100,"so":100,"sau":100,
    "aik":1,"ek":1,"do":2,"teen":3,"char":4,"chaar":4,"paanch":5,"panch":5,"chhe":6,"chay":6,"saat":7,"aath":8,"nau":9,"das":10,
    "gyarah":11,"barah":12,"terah":13,"chaudah":14,"pandrah":15,"solah":16,"satrah":17,"atharah":18,"unnees":19,"bees":20,
    "ikkis":21,"baees":22,"teis":23,"chaubees":24,"pachees":25,"chhabbees":26,"sattais":27,"atthais":28,"untees":29,
    "iktees":31,"battees":32,"taintees":33,"chauntees":34,"paintees":35,"chhattees":36,"saintees":37,"artees":38,"untalis":39,
    "iktalis":41,"bayalis":42,"taintalis":43,"chavalis":44,"paintalis":45,"chhiyalis":46,"saintalis":47,"artalis":48,"unchaas":49,
    "ikavan":51,"bavan":52,"tirpan":53,"chauvan":54,"pachpan":55,"chhappan":56,"sattavan":57,"athavan":58,"unsath":59,
    "iksath":61,"basath":62,"tresath":63,"chaunsath":64,"painsath":65,"chhiyasath":66,"sarsath":67,"arsath":68,"unhattar":69,
    "ikhattar":71,"bahattar":72,"tihattar":73,"chauhattar":74,"pachhattar":75,"chhihattar":76,"sathattar":77,"athhattar":78,"unasi":79,
    "ikassi":81,"bayasi":82,"tirasi":83,"chaurasi":84,"pachasi":85,"chhiyasi":86,"satasi":87,"athasi":88,"navasi":89,
    "ikannabe":91,"banabe":92,"tiranabe":93,"chauranabe":94,"pachanabe":95,"chhiyanabe":96,"satanabe":97,"athanabe":98,"ninnabe":99,
    "tees":30,"chalees":40,"chalis":40,"chaalis":40,"pachaas":50,"saath":60,"sattar":70,"assi":80,"nabbe":90,"nabbay":90,
}

def _numbers(text):
    t = text.lower().translate(URDU_DIGITS)
    found = []
    # Digit and word forms are merged in spoken order: a mixed answer
    # ("128 over eighty four") must keep both numbers, so digits never
    # short-circuit word parsing.
    # Whole numbers only: "1280" must not truncate to a plausible 128,
    # and a decimal ("128.5") is re-asked, never silently rounded.
    for m in re.finditer(r"(?<![\d.])(\d{2,3})(?!\d)(?!\.\d)", t):
        found.append((m.start(), int(m.group(1))))
    # No fixed phrase table: composition below covers "aik so bees" /
    # "one hundred twenty", and a phrase match stole the round ten
    # from "one hundred twenty eight", leaving "eight eighty four"
    # to read as diastolic 884.
    # simple word composition: hundred + tens + ones, or tens+ones
    token_matches = list(re.finditer(r"[a-z]+", t))
    tokens = [m.group() for m in token_matches]
    i = 0
    while i < len(tokens):
        tok = tokens[i]
        if tok == "so":
            # Bare "so" is the English conjunction ("so my BP is
            # 128..."); Urdu hundred needs its multiplier ("aik so"),
            # which the previous token's composition already consumed.
            i += 1
            continue
        if tok in WORDS:
            val = WORDS[tok]; j = i + 1
            if (val < 10 and j < len(tokens)
                    and WORDS.get(tokens[j]) == 100) \
                    or tok in ("hundred", "sau"):
                # "one hundred and twenty eight" / bare "hundred and
                # twenty eight" / "sau atthais": without the optional
                # connector and bare-hundred forms, 180/110 read as
                # 100/80. A connector is skipped only before a
                # tens/ones tail, so "one hundred and over eighty"
                # style pairs keep 100 as the systolic.
                if val < 10:
                    val *= 100; j += 1
                if j + 1 < len(tokens) and tokens[j] in ("and", "aur") \
                        and tokens[j + 1] in WORDS \
                        and WORDS[tokens[j + 1]] < 100:
                    j += 1
                if j < len(tokens) and tokens[j] in WORDS and 10 <= WORDS[tokens[j]] < 100:
                    tens = WORDS[tokens[j]]
                    val += tens; j += 1
                    # Ones only after a round ten ("one hundred twenty
                    # eight", "aik so bees aath"): after das/atthais the
                    # next ones word starts the next number ("do so das
                    # aik so das" is 210/110, never 211/100).
                    if (tens >= 20 and tens % 10 == 0 and j < len(tokens)
                            and tokens[j] in WORDS and WORDS[tokens[j]] < 10):
                        val += WORDS[tokens[j]]; j += 1
                elif j < len(tokens) and tokens[j] in WORDS and WORDS[tokens[j]] < 10:
                    # "aik so aath" / "one hundred five" = 108/105; without
                    # this the ones word merged with the diastolic as
                    # shorthand ("aath nabbe" read diastolic 890).
                    val += WORDS[tokens[j]]; j += 1
            elif (val < 10 and j < len(tokens) and tokens[j] in WORDS
                  and 10 <= WORDS[tokens[j]] < 100
                  and (WORDS[tokens[j]] < 20 or WORDS[tokens[j]] % 10 == 0)):
                # Spoken shorthand: "one twenty eight" = 128, "one
                # eighty" = 180, and the teen tail "one ten" = 110 /
                # "one fifteen" = 115 (previously dropped, so 115/75
                # read as a lone 75 and 180/110 lost its diastolic).
                # A clock/duration form never composes and is consumed
                # whole (else its round ten leaks as a lone 20): "at
                # one fifteen, BP 128 over 84", "one twenty baje ..."
                # and "one fifteen minutes ago ..." keep their real
                # BP, while "BP is at one twenty eight over eighty
                # four" still reads 128/84. Ones follow a round ten.
                tail = WORDS[tokens[j]]
                end = j + 1
                if (tail >= 20 and end < len(tokens)
                        and tokens[end] in WORDS
                        and WORDS[tokens[end]] < 10):
                    end += 1
                following = tokens[end] if end < len(tokens) else None
                if following in _TIME_UNITS | {"baje", "am", "pm"} or (
                        i > 0 and tokens[i - 1] == "at"
                        and following not in ("over", "by")):
                    val = 0
                else:
                    val = val * 100 + tail
                    if end > j + 1:
                        val += WORDS[tokens[j + 1]]
                j = end
            elif (val >= 20 and val % 10 == 0 and j < len(tokens)
                  and tokens[j] in WORDS and WORDS[tokens[j]] < 10):
                # Round ten + ones only ("eighty four"); a compound
                # Urdu tens word (chaurasi) never takes a ones word.
                val += WORDS[tokens[j]]; j += 1
            if val >= 20:
                found.append((token_matches[i].start(), val))
            i = j
        else:
            i += 1
    return [v for _, v in sorted(found)]

# A label only owns the number right after it, with nothing but filler
# ("is", "hai", "level", ":", "=") in between. "sugar high, 128 over 84"
# states no sugar value, so 128 is the systolic -- a loose [^\d]{0,12}
# gap used to steal it (and "pulse is fast, 128..." recorded pulse 128).
_LABEL_GAP = r"(?:\s*(?:[:=/-]|\b(?:is|was|hai|level|reading|rate|wala|wali)\b)\s*){0,3}\s*"
_NUM = r"(?<![\d.])(\d{2,3})(?!\d)(?!\.\d)"


def _labelled_word_value(low, label_pattern):
    """(value, start, end) for a label owning a word-form number, else None.

    Digit labels were stripped, word labels were not: "sugar one eighty,
    BP 128 over 84" read 180 as systolic (false urgent) and "pulse
    seventy two, BP 128 over 84" read 72/128. Only the number right
    after the label is consumed (space/hyphen separated, a comma stops
    it), so "pulse fast, BP aik so atthais chaurasi" keeps its BP.
    """
    m = re.search(label_pattern + _LABEL_GAP, low)
    if not m:
        return None
    tokens = []  # (value, end) per number word, in spoken order
    pos = m.end()
    while True:
        tm = re.match(r"([a-z]+)(?![a-z])", low[pos:])
        if not tm:
            break
        if tm.group(1) in ("and", "aur") and tokens \
                and tokens[-1][0] == 100:
            # Connector inside "one hundred and twenty eight": kept
            # as a None marker so composition can skip it and the
            # stripped span still covers the whole value.
            tokens.append((None, pos + tm.end()))
        elif tm.group(1) in WORDS:
            tokens.append((WORDS[tm.group(1)], pos + tm.end()))
        else:
            break
        pos += tm.end()
        sep = re.match(r"[ -]+", low[pos:])
        if not sep:
            break
        pos += sep.end()
    if not tokens:
        return None
    vals = [v for v, _ in tokens]
    val, used = vals[0], 1
    if (val < 10 and len(vals) > 1 and vals[1] == 100) or val == 100:
        # Bare hundred too ("sugar sau assi" / "pulse hundred and
        # twenty"): previously only the hundred was stripped and
        # its tail leaked in as the systolic.
        if val < 10:
            val, used = val * 100, 2
        if used + 1 < len(vals) and vals[used] is None \
                and vals[used + 1] is not None and vals[used + 1] < 100:
            used += 1  # skip the "and"/"aur" connector
        if used < len(vals) and vals[used] is not None \
                and 10 <= vals[used] < 100:
            tens = vals[used]
            val, used = val + tens, used + 1
            if (tens >= 20 and tens % 10 == 0 and used < len(vals)
                    and vals[used] is not None and vals[used] < 10):
                val, used = val + vals[used], used + 1
        elif used < len(vals) and vals[used] is not None \
                and vals[used] < 10:
            val, used = val + vals[used], used + 1
    elif val < 10 and len(vals) > 1 and 10 <= vals[1] < 100 \
            and (vals[1] < 20 or vals[1] % 10 == 0):
        # Spoken shorthand: "one eighty" = 180, "one twenty eight"
        # = 128, teen tail "one ten" = 110 / "one fifteen" = 115
        # ("upper one fifteen", "pulse one ten" previously recorded
        # nothing). Ones follow a round ten only.
        tail = vals[1]
        val, used = val * 100 + tail, 2
        if tail >= 20 and len(vals) > 2 and vals[2] is not None \
                and vals[2] < 10:
            val, used = val + vals[2], 3
    elif val >= 20 and val % 10 == 0 and len(vals) > 1 and vals[1] < 10:
        val, used = val + vals[1], 2
    if val < 20:
        return None  # dropped by number parsing anyway; never strip
    return val, m.start(), tokens[used - 1][1]


def _strip_word_unit_amounts(low):
    """Remove word-form dose/age amounts: "five hundred mg" read as
    systolic 500 and "sixty five years old" as systolic 65. Only number
    words directly before the unit (space/hyphen gaps) are removed, so
    a word BP before a comma ("...chaurasi, goli li hai") survives."""
    unit = re.compile(r"\b(?:mg|mcg|ml|iu|units?|tablets?|pills?|"
                      r"capsules?|goli|goliyan|years?\s+old|saal)\b")
    pos = 0
    while True:
        m = unit.search(low, pos)
        if not m:
            return low
        tokens = [(t.group(), t.start(), t.end())
                  for t in re.finditer(r"[a-z]+", low[:m.start()])]
        start = None
        end = m.start()
        for word, t_start, t_end in reversed(tokens):
            # "one hundred and twenty five mg": the connector is part
            # of the dose only once number words to its right are
            # already collected, so "...chaurasi and goli" (no dose
            # number) never strips the diastolic.
            if word in ("and", "aur") and start is None:
                break
            if word not in WORDS and word not in ("and", "aur"):
                break
            if not re.fullmatch(r"[ -]*", low[t_end:end]):
                break
            start, end = t_start, t_start
        if start is None:
            pos = m.end()
            continue
        low = low[:start] + " " + low[m.end():]
        pos = start


# Single-digit words for digit-by-digit readings. "sifar" (zero) is
# only needed here ("aath sifar" = 80), so it stays out of WORDS.
_DIGIT_WORDS = {w: v for w, v in WORDS.items() if v < 10}
_DIGIT_WORDS["sifar"] = 0
# A digit run right before a time unit is a duration, not a reading:
# "do teen din se bukhar hai" (fever for 2-3 days) must not read 23.
_TIME_UNITS = {"day", "days", "din", "week", "weeks", "hafta", "hafte",
               "month", "months", "mahina", "mahine", "year", "years",
               "saal", "hour", "hours", "ghanta", "ghante", "minute",
               "minutes", "minat", "second", "seconds"}


def _normalize_digit_by_digit(low):
    """Join digit-by-digit readings into plain numerals.

    "one two eight over eight four", "aik do aath, aath char" and
    "1 2 8 over 8 4" previously extracted as nothing, so the call
    re-asked and could end incomplete. Only a run of 2-3 single
    digits (space/hyphen separated, never a leading zero) is joined,
    so a phone number or counting ("one two three four") is left
    alone, and a run before a time unit stays a duration. Joining
    happens before label stripping, so "pulse seven two" and
    "sugar one eight zero" are handled by the existing label rules
    and never read as the systolic.
    """
    # Digit characters: "1 2 8", "8-4". The lookarounds keep a longer
    # spaced run (a phone number) and grouped numerals untouched.
    def _join_digits(m):
        if m.group(5) in _TIME_UNITS:
            return m.group(0)
        return "".join(g for g in m.groups()[:3] if g) + (m.group(4) or "")

    low = re.sub(r"(?<![\d.])(?<!\d[ -])([1-9])[ -]([0-9])"
                 r"(?:[ -]([0-9]))?(?![\d])(?![ -]\d)"
                 r"(\s+([a-z]+))?", _join_digits, low)
    # Digit words: "one two eight", "aath char".
    tokens = [(t.group(), t.start(), t.end())
              for t in re.finditer(r"[a-z]+", low)]
    out, pos, i = [], 0, 0
    while i < len(tokens):
        word, start, end = tokens[i]
        if word not in _DIGIT_WORDS:
            i += 1
            continue
        j = i
        while (j + 1 < len(tokens)
               and tokens[j + 1][0] in _DIGIT_WORDS
               and re.fullmatch(r"[ -]+", low[tokens[j][2]:tokens[j + 1][1]])):
            j += 1
        run = tokens[i:j + 1]
        following = tokens[j + 1][0] if j + 1 < len(tokens) else None
        if (2 <= len(run) <= 3 and _DIGIT_WORDS[word] != 0
                and following not in _TIME_UNITS):
            out.append(low[pos:start])
            out.append("".join(str(_DIGIT_WORDS[w]) for w, _, _ in run))
            pos = run[-1][2]
        i = j + 1
    out.append(low[pos:])
    return "".join(out)


def extract_bp(text):
    """Return dict systolic/diastolic/pulse or None values. Never guesses."""
    if not text:
        return {"systolic": None, "diastolic": None, "pulse": None, "confidence": 0.0}
    # A labelled pulse is removed before BP parsing, wherever it is
    # spoken: "pulse 72, BP 128 over 84" must not read 72 as systolic,
    # and a digit pulse must not hide a word-form BP ("aik so atthais
    # chaurasi, pulse 72").
    low = _normalize_digit_by_digit(str(text).lower().translate(URDU_DIGITS))
    pulse = None
    m = re.search(r"(?:pulse|heart\s?rate|heart\s?beat|nabz|دھڑکن)" + _LABEL_GAP + _NUM, low)
    if m:
        pulse = int(m.group(1))
        low = low[:m.start()] + " " + low[m.end():]
    if pulse is None:
        hit = _labelled_word_value(low, r"\b(?:pulse|heart\s?rate|heart\s?beat|nabz)\b")
        if hit:
            pulse, start, end = hit
            low = low[:start] + " " + low[end:]
    # Word-form labelled values are stripped the same way ("sugar one
    # eighty", "age sixty five", "nabz bahattar" above); no value is
    # recorded from them. Per label, so a valueless "sugar high" does
    # not hide a later "age sixty five".
    for label in ("age", "umar", "weight", "wazan", "sugar", "glucose",
                  "cholesterol", "temperature", "temp", "height",
                  "oxygen", "spo2", "dose"):
        while True:
            hit = _labelled_word_value(low, r"\b" + label + r"\b")
            if not hit:
                break
            _val, start, end = hit
            low = low[:start] + " " + low[end:]
    # Other labelled numbers are not BP: "sugar 180, BP 128 over 84" must
    # never read 180 as systolic (false urgent), nor age/weight as a
    # reading. Remove each labelled value before parsing; no value is
    # recorded from them.
    low = re.sub(r"\b(?:age|umar|weight|wazan|sugar|glucose|cholesterol|"
                 r"temperature|temp|height|oxygen|spo2)\b" + _LABEL_GAP
                 + _NUM, " ", low)
    low = re.sub(r"(?<![\d.])\d{2,3}(?!\d)\s*(?:years?\s+old|saal)\b",
                 " ", low)
    low = _strip_word_unit_amounts(low)
    # Time, date and dose numbers spoken around the reading are not BP
    # either: "at 12:30, BP 128 over 84" read 12/30, "25 December"
    # read 25 as systolic, a "500 mg" tablet read as systolic 500, and
    # a trailing "at 12:30" recorded pulse 12 (false implausible-pulse
    # review). Strip only unambiguous forms -- a slash date is never
    # stripped, because "98/64" is a real reading.
    low = re.sub(r"(?<![\d.])\d{1,2}:\d{2}(?::\d{2})?\s*(?:am|pm)?\b",
                 " ", low)
    # "at 12 pm" only: a bare "at 128" is the systolic ("BP is at 128
    # over 84") and must never be stripped.
    low = re.sub(r"\b(?:at|time is)\s+\d{1,2}(?::\d{2})?\s*(?:am|pm)\b",
                 " ", low)
    low = re.sub(r"(?<![\d.])\d{1,2}\s*baje\b", " ", low)
    _months = (r"(?:january|february|march|april|may|june|july|august|"
               r"september|october|november|december|jan|feb|mar|apr|jun|"
               r"jul|aug|sep|sept|oct|nov|dec)")
    low = re.sub(r"\b\d{1,2}(?:st|nd|rd|th)?\s+" + _months + r"\b", " ", low)
    low = re.sub(r"\b" + _months + r"\s+\d{1,2}(?:st|nd|rd|th)?\b", " ", low)
    low = re.sub(r"(?<![\d.])\d+(?:\.\d+)?\s*(?:mg|mcg|ml|iu|units?|"
                 r"tablets?|pills?|capsules?|goli|goliyan)\b", " ", low)
    low = re.sub(r"\bdose\b" + _LABEL_GAP + _NUM, " ", low)
    # A stale, another person's, or target pair spoken before the
    # caller's own current pair is not the reading: "my wife is
    # 128/84, mine is 190/120", "yesterday 128/84, today 190/120"
    # and "target 120/80, mine is 190/120" previously recorded the
    # first pair with pulse 190, filing a crisis reading as routine.
    # Clause by clause: a pair clause marked stale/other/target is
    # dropped when a current or unmarked pair clause remains (either
    # order, so a trailing stale pair cannot leak in as pulse), and
    # a lone stale/other/target pair records nothing, so the call
    # re-asks for today's own reading instead of filing it as such.
    # "since yesterday my BP is ..." is a current reading, and a
    # relative who reports the caller's own pair ("my wife told me
    # my BP is ...") keeps it: an own/current marker in the same
    # clause wins over the other-person marker, while an explicit
    # stale-time or target marker wins over a bare own marker
    # ("mera kal ka BP ...").
    _stale_time = re.compile(
        r"\b(?:yesterday|last\s+(?:night|week|month)|pichl[ei]|"
        r"kal\s+(?:ka|ki|tha|thi|subah|shaam)|"
        r"kal\b[^,;.]*\b(?:tha|thi)|gu?zishta)\b|کل\s+کا")
    _target = re.compile(
        r"\b(?:target|goal|keep\s+(?:it\s+)?below|se\s+kam\s+rakh\w*|"
        r"hona\s+chahiye)\b")
    _other_person = re.compile(
        r"\b(?:wife|husband|biwi|shohar|mother|father|amma|abba|"
        r"beta|beti|son|daughter|bhai|behen|sister|brother)\b|بیوی|شوہر")
    _current = re.compile(
        r"\b(?:today|aaj|now|abhi|current|just\s+checked|"
        r"iss?\s+waqt)\b|آج")
    _own = re.compile(
        r"\b(?:mine|my\s+bp|mera\s+bp|meri\s+(?:reading|bp))\b|میرا")
    clauses = re.split(
        r"[,;.]|\b(?:but|lekin|magar)\b|"
        r"(?<=\d)\s+(?=(?:today|aaj|mine|mera|meri|now|abhi)\b)", low)
    pair_clauses = []
    for clause in clauses:
        if len(_numbers(clause)) < 2:
            continue
        stale = bool(_stale_time.search(clause)
                     or _target.search(clause)) \
            and not _current.search(clause) \
            and "since yesterday" not in clause \
            and "kal se" not in clause
        if not stale and _other_person.search(clause) \
                and not (_current.search(clause)
                         or _own.search(clause)):
            stale = True
        pair_clauses.append((clause, stale))
    if pair_clauses and any(stale for _c, stale in pair_clauses):
        kept = [c for c, stale in pair_clauses if not stale]
        low = ", ".join(kept)
    # A self-correction replaces the first pair, never records it:
    # "not 128/84, it is 190/120", "128/84 nahi, 190/120 hai" and
    # "128/84 ghalat hai, 190/120" previously recorded 128/84 with
    # pulse 190, filing a corrected crisis reading as routine. Only
    # a correction cue with a full pair on both sides counts, so
    # "128/84, no chest pain" and "no, BP is 128/84" are untouched;
    # the kept pair is still read back for confirmation. A labelled
    # pulse was already extracted above and survives the correction.
    for _ in range(3):  # repeated corrections keep only the last pair
        m = re.match(r"\s*(?:my\s+|the\s+)?(?:bp\s+)?(?:is\s+)?"
                     r"(?:not|no)\b[^,;]*[,;]\s*(.+)$", low, re.S)
        if m and len(_numbers(low)) >= 4 \
                and len(_numbers(m.group(1))) >= 2:
            low = m.group(1)
            continue
        for cue in re.finditer(
                r"\b(nahi|ghalat|galat|wrong|actually|sorry|instead|"
                r"matlab|no|not)\b", low):
            right = low[cue.end():]
            # English "128/84, not 130/85" negates the pair after
            # "not", so that cue keeps the left pair; Urdu "nahi"
            # is postposed and negates the pair before it.
            if cue.group(1) in ("no", "not") and re.match(
                    r"\s+(?:\d{2,3}\b|"
                    + "|".join(sorted(WORDS)) + r"\b)", right):
                # Drop the negated pair too, else its systolic leaks
                # in as pulse ("128/84, not 130/85" read pulse 130).
                segment, sep, tail = right.partition(",")
                if len(_numbers(low[:cue.start()])) >= 2 \
                        and len(_numbers(segment)) >= 2:
                    low = low[:cue.start()] + (sep + tail if sep else "")
                    break
                continue
            if len(_numbers(low[:cue.start()])) >= 2 \
                    and len(_numbers(right)) >= 2:
                low = right
                break
        else:
            break
    # Explicitly labelled systolic/diastolic win over spoken order:
    # "diastolic 84, systolic 128" is 128/84, never 84/128.
    # "Upper/lower" and Roman Urdu "upar wala / neeche wala" are how
    # the pair is commonly stated; spoken lower-first previously
    # swapped the reading (84/128). A label still owns only the
    # number right after it, so "upper arm pain, 128 over 84" and
    # "lower back pain" never capture the systolic.
    _bp_labels = (("systolic", r"\b(?:systolic|sys|upper|upar|oopar)\b"),
                  ("diastolic",
                   r"\b(?:diastolic|dia|lower|neeche|neechay|nichay)\b"))
    labelled = {}
    for name, label in _bp_labels:
        hit = _labelled_word_value(low, label)
        if hit:
            labelled[name], start, end = hit
            low = low[:start] + " " + low[end:]
    for name, label in _bp_labels:
        pattern = label + _LABEL_GAP + _NUM
        if name in labelled:
            continue
        m = re.search(pattern, low)
        if m:
            labelled[name] = int(m.group(1))
            low = low[:m.start()] + " " + low[m.end():]
    nums = _numbers(low)
    sys_v = labelled.get("systolic")
    dia_v = labelled.get("diastolic")
    rest = [n for n in nums]
    if sys_v is None and rest:
        sys_v = rest.pop(0)
    if dia_v is None and rest:
        dia_v = rest.pop(0)
    nums = rest
    if pulse is None and nums:
        pulse = nums[0]
    conf = 0.95 if (sys_v and dia_v) else (0.5 if sys_v else 0.0)
    return {"systolic": sys_v, "diastolic": dia_v, "pulse": pulse, "confidence": conf}

def extract_medicine_taken(text):
    """True/False only on a clear answer; None (re-ask) when unclear.

    Uncertainty ("maybe I took it", "shayad li hai") and contradictions
    ("no, I took it", "yes, I missed it") are never recorded either way.
    Negated forms ("haven't taken", "never took", "li nahi hai") are
    checked before the positive words they contain, and yes/no match
    whole words only, so "yesterday" is not a yes.
    """
    t = str(text or "").lower().replace("’", "'")
    uncertain = ["maybe", "not sure", "unsure", "don't know", "dont know",
                 "do not know", "don't remember", "can't remember",
                 "cannot remember", "whether", "probably", "i think",
                 "shayad", "pata nahi", "yaad nahi", "lagta hai"]
    if any(p in t for p in uncertain):
        return None
    negative_phrases = ["not taken", "did not take", "didn't take",
                        "haven't taken", "have not taken", "hasn't taken",
                        "never took", "never taken", "not yet", "not today",
                        "forgot", "bhool", "missed", "nahi li", "nahin li",
                        "li nahi", "abhi nahi", "nahi khayi", "khayi nahi",
                        "نہیں لی", "بھول"]
    negative = False
    rest = t
    for p in negative_phrases:
        if p in rest:
            negative = True
            rest = rest.replace(p, " ")
    positive = any(p in rest for p in ["taken", "took", "li hai", "le li",
                                       "kha li", "li thi", "لی ہے"])
    words = set(re.findall(r"[a-z']+", rest))
    yes = bool(words & {"yes", "yeah", "yep", "haan", "han", "ji"}) or "جی" in rest
    no = bool(words & {"no", "nahi", "nahin"})
    if (positive or yes) and (negative or no) and not (negative and no and not positive and not yes):
        return None  # contradictory: re-ask rather than guess
    if negative or no:
        return False
    if positive or yes:
        return True
    return None
