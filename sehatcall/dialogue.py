"""Deterministic dialogue state machine for text mode and voice webhooks."""
import re, uuid

from .extraction import extract_bp, extract_medicine_taken
from .safety import evaluate, detect_red_flags, plausible_bp

STATES = ["greet","bp","confirm_bp","medicine","symptoms","done","urgent",
          "incomplete"]

# Unclear answers are re-asked, but never forever: after this many failed
# attempts in one state the call ends as incomplete and is marked for
# human review instead of looping or recording a guess.
MAX_ATTEMPTS_PER_STATE = 3
INCOMPLETE_SCRIPT = ("I could not record a complete follow-up on this call, "
                     "so I am marking it for your clinician to review and "
                     "follow up with you. If you feel unwell, or have chest "
                     "pain, severe breathlessness, weakness, speech change, "
                     "vision loss or severe headache, please seek urgent "
                     "medical care now. Allah Hafiz.")

_YES_WORDS = {"yes", "yeah", "yep", "correct", "right", "haan", "han", "ji", "theek", "sahi"}
_NO_WORDS = {"no", "nahi", "nahin", "wrong", "ghalat", "incorrect"}


_PRE_NEGATORS = {"not", "never"}
_FILLER = {"really", "at", "all", "quite", "very"}


def _negated(words, i):
    """True when the word at i is negated: English pre-negation
    ("not correct", "isn't right", "not at all correct") or Urdu
    postposed negation ("sahi nahi", "theek nahi", "ji nahi")."""
    if i + 1 < len(words) and words[i + 1] in ("nahi", "nahin"):
        return True
    for j in (i - 1, i - 2, i - 3):
        if j < 0:
            break
        w = words[j]
        if w in _PRE_NEGATORS or w.endswith("n't"):
            return True
        if w not in _FILLER:
            break
    return False


def parse_confirmation(text):
    """Return True/False for a clear yes/no, else None (re-ask).

    Whole-word matching only: "not sure" and "don't know" are unclear,
    never a no; "maybe" is never a yes. A negated yes ("not correct",
    "that's not right", "sahi nahi") is a clear no, never a yes; a
    negated no ("not wrong") is unclear and re-asked. An answer with
    both an unnegated yes and a no is ambiguous and returns None.
    """
    words = re.findall(r"[a-z']+", str(text or "").lower())
    yes = [i for i, w in enumerate(words) if w in _YES_WORDS]
    # A "nahi" right after a yes/no word is that word's negator
    # ("sahi nahi", "ghalat nahi"), not a separate plain no.
    no = [i for i, w in enumerate(words) if w in _NO_WORDS and not (
        w in ("nahi", "nahin") and i > 0
        and words[i - 1] in _YES_WORDS | _NO_WORDS)]
    negated_yes = any(_negated(words, i) for i in yes)
    plain_yes = any(not _negated(words, i) for i in yes)
    negated_no = any(_negated(words, i) for i in no)
    plain_no = any(not _negated(words, i) for i in no)
    if negated_yes:
        # "yes, that's not correct" contradicts itself: re-ask.
        return None if plain_yes else False
    if plain_yes == plain_no:  # both present, or neither: unclear
        return None
    if negated_no and not plain_yes:
        return None  # "not wrong" alone: double negation, re-ask
    return plain_yes

# A symptom answer that is empty, uncertain, or a bare "yes" to a list of
# symptoms must never be recorded as "no symptoms": re-ask instead.
_UNCERTAIN_PHRASES = ("don't know", "dont know", "do not know", "not sure",
                      "pata nahi", "pata nahin", "پتہ نہیں", "معلوم نہیں")
_UNCERTAIN_WORDS = {"maybe", "perhaps", "shayad", "unsure", "uncertain", "شاید"}
_FILLER_WORDS = _YES_WORDS | _UNCERTAIN_WORDS | {
    "hmm", "uh", "um", "er", "i", "dont", "don't", "know", "not", "sure",
    "pata", "nahi", "nahin", "جی", "ہاں", "پتہ", "نہیں"}


def is_unclear_symptom_answer(text):
    """True when the symptom answer cannot safely be recorded as-is."""
    t = str(text or "").strip().lower()
    # Unicode words: an Urdu-script answer ("سینے میں درد نہیں ہے")
    # has no Latin words and must not read as empty/unclear.
    words = re.findall(r"[a-z']+|[^\W\d_]+", t)
    if not words:
        return True
    if any(p in t for p in _UNCERTAIN_PHRASES):
        return True
    if set(words) & _UNCERTAIN_WORDS:
        return True
    # Bare yes/filler only ("yes", "haan", "hmm"): yes to which symptom?
    # A bare "no"/"nahi"/"none" is a clear answer and completes.
    return all(w in _FILLER_WORDS for w in words) and not (
        set(words) & {"no", "none", "nahi", "nahin", "نہیں"})

class CallSession:
    def __init__(self, patient_code="DEMO1", language="en"):
        self.patient_code = patient_code
        self.language = language
        # Stable per-call id: a retried API/Twilio completion webhook
        # re-summarises the same call, and the store dedupes on this id
        # instead of recording the call (and any URGENT flag) twice.
        self.call_id = str(uuid.uuid4())
        self.state = "greet"
        self.data = {"systolic":None,"diastolic":None,"pulse":None,"medicine_taken":None,"symptoms":""}
        self.transcript = []
        self.result = None
        self._attempts = 0
        # Where to resume after re-confirming a BP correction stated
        # late (medicine/symptoms answer): "medicine", "symptoms",
        # "finish" (symptoms already recorded), or None (first pass).
        self._resume_after_confirm = None

    def _say(self, text):
        self.transcript.append({"speaker":"agent","text":text})
        return text

    def _advance(self, state):
        self.state = state
        self._attempts = 0

    def _reask(self, message):
        """Re-ask, or end incomplete (human review) after the retry cap."""
        self._attempts += 1
        if self._attempts < MAX_ATTEMPTS_PER_STATE:
            return self._say(message)
        self.result = evaluate(self.data["systolic"], self.data["diastolic"],
                               self.data["pulse"], self.data["symptoms"],
                               self.data["medicine_taken"])
        if "INCOMPLETE_CALL_HUMAN_REVIEW" not in self.result["rules_fired"]:
            self.result["rules_fired"].append("INCOMPLETE_CALL_HUMAN_REVIEW")
        if self.result["level"] == "ROUTINE":
            self.result["level"] = "REVIEW"
        self.result["needs_human_review"] = True
        self.state = "incomplete"
        return self._say(INCOMPLETE_SCRIPT)

    def _ask_medicine(self):
        self._advance("medicine")
        return self._say("Thank you. Did you take your blood pressure medicine today? Please say yes or no.")

    def _ask_symptoms(self):
        self._advance("symptoms")
        return self._say("Do you have chest pain, severe breathlessness, weakness, speech change, "
                         "vision loss, or severe headache? Please describe any symptoms, or say none.")

    def _finish(self):
        self.result = evaluate(self.data["systolic"], self.data["diastolic"], self.data["pulse"],
                               self.data["symptoms"], self.data["medicine_taken"])
        if self.result["level"] == "URGENT":
            self.state = "urgent"
            return self._say(self.result["urgent_script_en"])
        self.state = "done"
        note = " I have noted the missed medicine for your clinician. Please follow your clinician's own instructions." if self.data["medicine_taken"] is False else ""
        return self._say(f"Thank you. I recorded {self.data['systolic']} over {self.data['diastolic']} "
                         f"for your clinician to review.{note} Your next follow-up call is in 7 days. Allah Hafiz.")

    def _late_bp_correction(self, text, resume):
        """Re-confirm a plausible differing BP stated in a later answer.

        "yes, actually my BP now is 185 over 110" in the medicine or
        symptoms answer previously left the confirmed 128/84 in place
        and filed ROUTINE. Returns the confirmation prompt, or None
        when there is no plausible differing pair (an implausible pair
        never replaces the confirmed reading, as on the red-flag path).
        """
        bp = extract_bp(text)
        if not (bp["systolic"] and bp["diastolic"]):
            return None
        if (bp["systolic"], bp["diastolic"]) == (
                self.data["systolic"], self.data["diastolic"]):
            if bp["pulse"] is not None:
                self.data["pulse"] = bp["pulse"]
            return None
        if not plausible_bp(bp["systolic"], bp["diastolic"])[0]:
            return None
        self.data["systolic"] = bp["systolic"]
        self.data["diastolic"] = bp["diastolic"]
        if bp["pulse"] is not None:
            self.data["pulse"] = bp["pulse"]
        if resume == "finish":
            # The pair now lives in the reading being re-confirmed;
            # leaving it in the recorded symptoms would re-fire the
            # numeric-BP red flag at finish even if the caller
            # rejects the correction and restates a normal reading.
            # The transcript keeps the caller's exact words.
            self.data["symptoms"] = re.sub(
                r"[,;]?\s*(?:blood\s+pressure|bp)\b[^,;.!?]{0,20}?"
                r"\d{2,3}\s*(?:/|over|by)\s*\d{2,3}",
                "", self.data["symptoms"], flags=re.I).strip(" ,;")
        self._resume_after_confirm = resume
        self._advance("confirm_bp")
        return self._say(f"I heard {bp['systolic']} over {bp['diastolic']}. "
                         "Is that correct? Please say yes or no.")

    def start(self):
        self.state = "bp"
        return self._say("Assalamualaikum, this is SehatCall, a follow-up call. "
                         "I will record your blood pressure reading for your clinician. "
                         "I cannot diagnose or change medicine. Please tell me today's BP, for example 128 over 84.")

    def handle(self, user_text):
        text = str(user_text or "").strip()
        self.transcript.append({"speaker":"patient","text":text})
        # Red flag at any point stops routine flow immediately --
        # except a lone numeric extreme BP pair stated while the
        # call is still in flow: that is a (possibly corrected)
        # reading, so the normal flow re-confirms it first and
        # finish/evaluate escalates on the confirmed value. A
        # single extreme value, any other red flag, or a pair
        # reported after completion escalates at once.
        flags = detect_red_flags(text)
        if flags and set(flags) <= {"very_high_bp_reading",
                                     "very_low_bp_reading"} \
                and self.state in ("bp", "confirm_bp", "medicine",
                                   "symptoms"):
            bp = extract_bp(text)
            if bp["systolic"] and bp["diastolic"] and plausible_bp(
                    bp["systolic"], bp["diastolic"])[0]:
                flags = []
        if flags:
            # Join as a new sentence: an earlier "none" must not negate a
            # red flag reported after a routine completion ("none now I
            # have chest pain" evaluated ROUTINE with no urgent script).
            prior = self.data["symptoms"].strip()
            self.data["symptoms"] = f"{prior}. {text}" if prior else text
            bp = extract_bp(text)
            # Only a plausible reading in the red-flag message replaces
            # an earlier confirmed one: a misheard "400 over 84" beside
            # "chest pain" previously overwrote 128/84 in the urgent
            # summary, and a reading with no pulse wiped a recorded
            # pulse. A stated pulse is still kept on its own.
            if bp["systolic"] and bp["diastolic"] and plausible_bp(
                    bp["systolic"], bp["diastolic"])[0]:
                self.data["systolic"] = bp["systolic"]
                self.data["diastolic"] = bp["diastolic"]
            if bp["pulse"] is not None:
                self.data["pulse"] = bp["pulse"]
            self.result = evaluate(self.data["systolic"], self.data["diastolic"], self.data["pulse"],
                                   self.data["symptoms"], self.data["medicine_taken"])
            self.state = "urgent"
            return self._say(self.result["urgent_script_en"])
        if self.state == "bp":
            bp = extract_bp(text)
            if not bp["systolic"] or not bp["diastolic"]:
                return self._reask("I could not hear both numbers. Please say systolic then diastolic, for example 128 over 84. "
                                 "Urdu mein bhi keh sakte hain, jaisay aik so atthais, chaurasi.")
            ok, _reason = plausible_bp(bp["systolic"], bp["diastolic"])
            if not ok:
                return self._reask("That reading does not sound possible. Please check the machine "
                                 "and tell me the BP again, systolic then diastolic, for example 128 over 84.")
            self.data.update({k: bp[k] for k in ("systolic","diastolic","pulse")})
            self._advance("confirm_bp")
            return self._say(f"I heard {bp['systolic']} over {bp['diastolic']}. Is that correct? Please say yes or no.")
        if self.state == "confirm_bp":
            # A correction stated at confirmation replaces the heard
            # reading and is re-confirmed: "yes, actually 185 over 110"
            # previously confirmed the earlier 128/84, losing a very
            # high reading, and "no, 130 over 85" discarded the
            # correction. An implausible correction, or a single
            # differing number, re-asks instead of confirming either.
            bp = extract_bp(text)
            heard = (self.data["systolic"], self.data["diastolic"])
            if bp["systolic"] and bp["diastolic"]:
                if (bp["systolic"], bp["diastolic"]) != heard:
                    if not plausible_bp(bp["systolic"], bp["diastolic"])[0]:
                        return self._reask(
                            "That reading does not sound possible. I heard "
                            f"{heard[0]} over {heard[1]}. Is that correct? "
                            "Please say yes or no, or tell me the BP again.")
                    self.data["systolic"] = bp["systolic"]
                    self.data["diastolic"] = bp["diastolic"]
                    if bp["pulse"] is not None:
                        self.data["pulse"] = bp["pulse"]
                    self._advance("confirm_bp")
                    return self._say(
                        f"I heard {bp['systolic']} over {bp['diastolic']}. "
                        "Is that correct? Please say yes or no.")
                if bp["pulse"] is not None:
                    self.data["pulse"] = bp["pulse"]
            elif bp["systolic"] and bp["systolic"] not in heard:
                return self._reask(
                    "Sorry, I need both numbers or a clear yes or no. "
                    f"I heard {heard[0]} over {heard[1]}. Is that correct? "
                    "Please say yes or no, or tell me the BP again.")
            elif bp["pulse"] is not None:
                self.data["pulse"] = bp["pulse"]
            confirmed = parse_confirmation(text)
            if confirmed is None:
                return self._reask(f"Sorry, I need a clear yes or no. I heard "
                                 f"{self.data['systolic']} over {self.data['diastolic']}. "
                                 "Is that correct? Please say yes or no.")
            if confirmed is False:
                self._advance("bp")
                return self._say("No problem. Please tell me the BP again, systolic then diastolic.")
            resume, self._resume_after_confirm = self._resume_after_confirm, None
            if resume == "finish":
                return self._finish()
            if resume == "symptoms":
                return self._ask_symptoms()
            return self._ask_medicine()
        if self.state == "medicine":
            taken = extract_medicine_taken(text)
            if taken is not None:
                self.data["medicine_taken"] = taken
            correction = self._late_bp_correction(
                text, "symptoms" if taken is not None else "medicine")
            if correction is not None:
                return correction
            if taken is None:
                return self._reask("Please say yes if you took your medicine today, or no if you did not.")
            return self._ask_symptoms()
        if self.state == "symptoms":
            unclear = is_unclear_symptom_answer(text)
            if not unclear:
                self.data["symptoms"] = text
            correction = self._late_bp_correction(
                text, "symptoms" if unclear else "finish")
            if correction is not None:
                return correction
            if unclear:
                return self._reask("Sorry, I need to be sure. Do you have chest pain, severe "
                                 "breathlessness, weakness, speech change, vision loss, or "
                                 "severe headache? Please describe any symptoms, or say none "
                                 "if you have no symptoms.")
            return self._finish()
        return self._say("This call is complete. Thank you.")

    def summary(self):
        if self.result is None:
            self.result = evaluate(self.data["systolic"], self.data["diastolic"], self.data["pulse"],
                                   self.data["symptoms"], self.data["medicine_taken"])
        if self.state not in ("done", "urgent", "incomplete"):
            # An unfinished (e.g. dropped) call must never summarise as
            # ROUTINE with no review just because the BP heard so far
            # looks normal: medicine/symptoms were never asked. Every
            # terminal path recomputes the result, so a call that goes
            # on to complete normally is not stuck at REVIEW.
            if "INCOMPLETE_CALL_HUMAN_REVIEW" not in self.result["rules_fired"]:
                self.result["rules_fired"].append("INCOMPLETE_CALL_HUMAN_REVIEW")
            if self.result["level"] == "ROUTINE":
                self.result["level"] = "REVIEW"
            self.result["needs_human_review"] = True
        return {"call_id": self.call_id, "patient_code": self.patient_code,
                "state": self.state, **self.data,
                "level": self.result["level"], "red_flags": self.result["red_flags"],
                "rules_fired": self.result["rules_fired"],
                "needs_human_review": self.result["needs_human_review"],
                "transcript": self.transcript, "synthetic": True}
