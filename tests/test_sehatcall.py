import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from sehatcall.extraction import extract_bp, extract_medicine_taken
from sehatcall.safety import evaluate, detect_red_flags, plausible_bp
from sehatcall.dialogue import CallSession

def test_extract_digits():
    r = extract_bp("My BP is 168 over 102")
    assert (r["systolic"], r["diastolic"]) == (168, 102)

def test_extract_urdu_digits():
    r = extract_bp("میرا بی پی ۱۲۸ اور ۸۴ ہے")
    assert (r["systolic"], r["diastolic"]) == (128, 84)

def test_extract_english_words():
    r = extract_bp("one hundred twenty over eighty")
    assert r["systolic"] == 120 and r["diastolic"] == 80

def test_extract_roman_urdu_phrase():
    r = extract_bp("aik so bees")
    assert r["systolic"] == 120

def test_extract_pulse():
    r = extract_bp("128 over 84, pulse 72")
    assert r["pulse"] == 72

def test_pulse_labelled_first_not_read_as_systolic():
    r = extract_bp("pulse 72, BP 128 over 84")
    assert (r["systolic"], r["diastolic"], r["pulse"]) == (128, 84, 72)
    # digit pulse must not hide a word-form BP
    r = extract_bp("aik so atthais chaurasi, pulse 72")
    assert (r["systolic"], r["diastolic"], r["pulse"]) == (128, 84, 72)
    # pulse equal to diastolic: only the labelled occurrence is removed
    r = extract_bp("nabz 84, BP 128 over 84")
    assert (r["systolic"], r["diastolic"], r["pulse"]) == (128, 84, 84)
    # unlabelled third number still reads as pulse
    r = extract_bp("128 over 84, 72")
    assert (r["systolic"], r["diastolic"], r["pulse"]) == (128, 84, 72)
    s = CallSession(); s.start()
    out = s.handle("pulse 72, BP 128 over 84")
    assert s.state == "confirm_bp" and "128 over 84" in out

def test_medicine():
    assert extract_medicine_taken("yes, taken") is True
    assert extract_medicine_taken("nahi li, bhool gaya") is False
    assert extract_medicine_taken("maybe") is None

def test_red_flags_english_and_urdu():
    assert "chest_pain" in detect_red_flags("I have chest pain")
    assert "chest_pain" in detect_red_flags("seene mein dard hai")
    assert detect_red_flags("I feel fine") == []

def test_plausible():
    assert plausible_bp(128, 84)[0]
    assert not plausible_bp(400, 84)[0]
    assert not plausible_bp(84, 128)[0]

def test_urgent_red_flag():
    r = evaluate(168, 102, symptoms_text="chest pain")
    assert r["level"] == "URGENT" and r["needs_human_review"]

def test_very_high_reading_urgent_review_no_diagnosis():
    r = evaluate(185, 110, symptoms_text="none")
    assert r["level"] == "URGENT"
    assert "diagnos" in r["urgent_script_en"].lower()  # script refuses diagnosis

def test_routine():
    assert evaluate(128, 84, symptoms_text="none", medicine_taken=True)["level"] == "ROUTINE"

def test_missed_medicine_note_only():
    r = evaluate(128, 84, symptoms_text="none", medicine_taken=False)
    assert r["level"] == "ROUTINE" and "MEDICINE_MISSED_NOTE" in r["rules_fired"]

def test_dialogue_normal_call():
    s = CallSession(); s.start()
    assert "128 over 84" in s.handle("128 over 84")
    s.handle("yes"); s.handle("yes taken")
    out = s.handle("none")
    assert s.state == "done" and s.summary()["level"] == "ROUTINE"

def test_dialogue_red_flag_stops_flow():
    s = CallSession(); s.start()
    out = s.handle("168 over 102 and I have chest pain")
    assert s.state == "urgent" and "urgent" in out.lower()
    assert s.summary()["level"] == "URGENT"

def test_dialogue_reask_implausible_confirm_no():
    s = CallSession(); s.start(); s.handle("128 over 84")
    s.handle("no, ghalat")
    assert s.state == "bp"

def test_no_dose_advice_anywhere():
    s = CallSession(); s.start(); s.handle("150 over 95"); s.handle("yes")
    out = s.handle("no, missed")
    out += s.handle("none")
    for banned in ["double dose", "increase your dose", "take extra", "mg"]:
        assert banned not in out.lower()

def test_flask_endpoints():
    from app import app
    c = app.test_client()
    assert c.get("/health").get_json()["status"] == "ok"
    assert c.get("/").status_code == 200
    r = c.post("/api/call/start", json={"patient_code": "DEMO1"}).get_json()
    sid = r["session_id"]
    c.post("/api/call/step", json={"session_id": sid, "text": "128 over 84"})
    c.post("/api/call/step", json={"session_id": sid, "text": "yes"})
    c.post("/api/call/step", json={"session_id": sid, "text": "yes taken"})
    r = c.post("/api/call/step", json={"session_id": sid, "text": "none"}).get_json()
    assert r["done"] and r["summary"]["level"] == "ROUTINE"
    # Twilio webhook returns TwiML
    r = c.post("/twilio/voice", data={"CallSid": "TEST1"})
    assert r.status_code == 200 and b"<Gather" in r.data
    r = c.post("/twilio/voice/step", data={"CallSid": "TEST1", "SpeechResult": "168 over 102 chest pain"})
    assert b"urgent" in r.data.lower()
    assert c.get("/twilio/conversation-relay/config").get_json()["mode"] == "stub"

def test_negated_red_flag_not_urgent():
    assert detect_red_flags("no chest pain") == []
    assert detect_red_flags("nahi, seene mein dard nahi") == []
    assert "chest_pain" in detect_red_flags("chest pain since morning")

def test_medicine_plain_no():
    assert extract_medicine_taken("no") is False
    assert extract_medicine_taken("nahi") is False

def test_urdu_compound_numbers():
    r = extract_bp("aik so atthais chaurasi")
    assert (r["systolic"], r["diastolic"]) == (128, 84)
    r = extract_bp("aik so chalees nabbe")
    assert (r["systolic"], r["diastolic"]) == (140, 90)

def test_dialogue_implausible_bp_reasked():
    s = CallSession(); s.start()
    out = s.handle("400 over 84")
    assert s.state == "bp" and "not sound possible" in out
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes"); s.handle("none")
    assert s.state == "done" and s.summary()["level"] == "ROUTINE"

def test_confirm_bp_unclear_answer_reasked_not_assumed():
    from sehatcall.dialogue import parse_confirmation
    assert parse_confirmation("yes") is True
    assert parse_confirmation("haan, sahi hai") is True
    assert parse_confirmation("no, ghalat") is False
    assert parse_confirmation("nahi") is False
    for unclear in ["maybe", "not sure", "I don't know", "yes no", ""]:
        assert parse_confirmation(unclear) is None, unclear
    s = CallSession(); s.start(); s.handle("128 over 84")
    out = s.handle("maybe")
    assert s.state == "confirm_bp" and "clear yes or no" in out
    out = s.handle("not sure")
    assert s.state == "confirm_bp"  # never silently treated as no either
    s.handle("haan")
    assert s.state == "medicine"
    s.handle("yes taken"); s.handle("none")
    assert s.state == "done" and s.summary()["level"] == "ROUTINE"

def test_medicine_ambiguous_or_negated_not_recorded_as_taken():
    for neg in ["I haven't taken it", "never took it today", "li nahi hai",
                "forgot to take it", "abhi nahi li", "not yet"]:
        assert extract_medicine_taken(neg) is False, neg
    for unclear in ["maybe I took it", "not sure if I took it",
                    "shayad li hai", "pata nahi", "yesterday",
                    "no, I took it", "yes, I missed it",
                    "I will take it later"]:
        assert extract_medicine_taken(unclear) is None, unclear
    assert extract_medicine_taken("haan li hai") is True
    assert extract_medicine_taken("subah li thi") is True
    # Dialogue re-asks instead of recording an unclear answer.
    s = CallSession(); s.start(); s.handle("128 over 84"); s.handle("yes")
    out = s.handle("maybe I took it")
    assert s.state == "medicine" and s.data["medicine_taken"] is None
    s.handle("no"); s.handle("none")
    assert s.state == "done" and s.data["medicine_taken"] is False

def test_red_flag_negation_clause_scoped():
    # Contractions and bare trailing "no" negate (no false urgent).
    for neg in ["I don't have chest pain", "I haven't fainted",
                "chest pain? no", "I do not have any chest pain",
                "no weakness or speech problem",
                "seene mein dard bilkul nahi hai"]:
        assert detect_red_flags(neg) == [], neg
    # A negator in another clause must not hide a real symptom.
    for pos, flag in [("no sleep, chest pain", "chest_pain"),
                      ("not weak, but chest pain", "chest_pain"),
                      ("no medicine and chest pain since morning", "chest_pain"),
                      ("chest pain not going away", "chest_pain"),
                      ("I have chest pain, no doubt", "chest_pain"),
                      ("no chest pain but severe headache", "severe_headache")]:
        assert flag in detect_red_flags(pos), pos

def test_unclear_symptom_answer_reasks_not_routine():
    # Empty/uncertain/bare-yes must not be recorded as "no symptoms".
    for unclear in ["", "maybe", "I don't know", "not sure", "yes",
                    "haan", "hmm", "shayad", "pata nahi",
                    "maybe mild headache"]:
        s = CallSession(); s.start()
        s.handle("128 over 84"); s.handle("yes"); s.handle("yes")
        s.handle(unclear)
        assert s.state == "symptoms" and s.data["symptoms"] == "", unclear
        s.handle("none")
        assert s.state == "done" and s.result["level"] == "ROUTINE", unclear
    # Clear answers still complete: none/no/nahi and described symptoms.
    for clear in ["none", "no", "nahi", "koi nahi", "no symptoms",
                  "mild headache", "I feel fine", "yes mild headache"]:
        s = CallSession(); s.start()
        s.handle("128 over 84"); s.handle("yes"); s.handle("yes")
        s.handle(clear)
        assert s.state == "done" and s.result["level"] == "ROUTINE", clear

    # Uncertainty about a named red flag escalates, never routine.
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes")
    s.handle("not sure if I have chest pain")
    assert s.state == "urgent" and s.result["level"] == "URGENT"

def test_bp_labelled_non_bp_numbers_and_mixed_forms():
    # Labelled sugar/age/weight must never be read as the BP reading:
    # "sugar 180" as systolic would falsely escalate URGENT.
    for text in ["sugar 180, BP 128 over 84", "my age 65, BP 128 over 84",
                 "weight 85, BP 128 over 84", "65 years old, BP 128 over 84",
                 "BP 128 over 84, sugar 180"]:
        bp = extract_bp(text)
        assert (bp["systolic"], bp["diastolic"]) == (128, 84), text
    # Mixed digit/word and spoken shorthand keep both numbers.
    for text in ["128 over eighty four", "one twenty eight over eighty four",
                 "one twenty eight over 84"]:
        bp = extract_bp(text)
        assert (bp["systolic"], bp["diastolic"]) == (128, 84), text
    # Explicit labels win over spoken order.
    bp = extract_bp("diastolic 84, systolic 128")
    assert (bp["systolic"], bp["diastolic"]) == (128, 84)
    # End to end: sugar number does not escalate a routine reading.
    s = CallSession(); s.start()
    s.handle("sugar 180, BP 128 over 84"); s.handle("yes")
    s.handle("yes"); s.handle("none")
    assert s.state == "done" and s.result["level"] == "ROUTINE"

def test_incomplete_call_never_routine_and_reask_is_bounded():
    # No usable reading recorded must never summarise as ROUTINE.
    r = evaluate(None, None, symptoms_text="", medicine_taken=None)
    assert r["level"] == "REVIEW" and r["needs_human_review"]
    assert "BP_MISSING_OR_IMPLAUSIBLE_HUMAN_REVIEW" in r["rules_fired"]
    r = evaluate(400, 84, symptoms_text="none", medicine_taken=True)
    assert r["level"] == "REVIEW" and r["needs_human_review"]
    # Red flag with no BP still escalates URGENT, not REVIEW.
    assert evaluate(None, None, symptoms_text="chest pain")["level"] == "URGENT"
    # Unclear answers re-ask twice, then end incomplete for human review
    # instead of looping forever or recording a guess.
    s = CallSession(); s.start()
    s.handle("I do not have a machine")
    assert s.state == "bp"
    s.handle("pata nahi")
    assert s.state == "bp"
    out = s.handle("")
    assert s.state == "incomplete" and "clinician to review" in out
    summ = s.summary()
    assert summ["level"] == "REVIEW" and summ["needs_human_review"]
    assert "INCOMPLETE_CALL_HUMAN_REVIEW" in summ["rules_fired"]
    assert summ["systolic"] is None
    # The cap applies in later states too, and a clear answer before the
    # cap still completes normally (attempts reset on each advance).
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("maybe"); s.handle("not sure")
    assert s.state == "confirm_bp"
    s.handle("yes"); s.handle("maybe"); s.handle("shayad")
    assert s.state == "medicine"
    s.handle("yes"); s.handle("maybe"); s.handle("hmm")
    assert s.state == "symptoms"
    s.handle("none")
    assert s.state == "done" and s.summary()["level"] == "ROUTINE"
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes")
    s.handle("maybe"); s.handle("hmm"); s.handle("shayad")
    assert s.state == "incomplete" and s.summary()["level"] == "REVIEW"

def test_completed_call_stored_once_on_retry():
    # A retried completion (API/Twilio webhook) must not duplicate the
    # stored call; a genuinely new call with identical data still records.
    import tempfile
    from sehatcall import store
    old_path = store._PATH
    store._PATH = os.path.join(tempfile.mkdtemp(), "synthetic.json")
    try:
        def completed():
            s = CallSession(); s.start()
            for t in ("128 over 84", "yes", "yes", "none"):
                s.handle(t)
            assert s.state == "done"
            return s
        s = completed()
        first = store.add_call(s.summary())
        again = store.add_call(s.summary())
        assert again is first or again["call_id"] == first["call_id"]
        assert len(store.load()["calls"]) == 1
        assert s.summary()["call_id"] == first["call_id"]  # stable per call
        store.add_call(completed().summary())
        assert len(store.load()["calls"]) == 2
        store.add_call({"patient_code": "DEMO1", "level": "ROUTINE"})
        store.add_call({"patient_code": "DEMO1", "level": "ROUTINE"})
        assert len(store.load()["calls"]) == 4  # legacy, no call_id
    finally:
        store._PATH = old_path

def test_late_red_flag_after_completion_upgrades_stored_call():
    # A red flag reported after a routine completion must escalate and
    # upgrade the one stored record: the earlier "none" must not negate
    # it, and idempotent storage must not keep the stale ROUTINE record.
    # A stale routine retry afterwards must never downgrade it.
    import tempfile
    from sehatcall import store
    old_path = store._PATH
    store._PATH = os.path.join(tempfile.mkdtemp(), "synthetic.json")
    try:
        s = CallSession(); s.start()
        for t in ("128 over 84", "yes", "yes", "none"):
            s.handle(t)
        assert s.state == "done" and s.summary()["level"] == "ROUTINE"
        routine_summary = s.summary()
        store.add_call(routine_summary)
        out = s.handle("now I have chest pain")
        assert s.state == "urgent" and out and "urgent" in out.lower()
        assert s.summary()["level"] == "URGENT"
        assert "chest_pain" in s.summary()["red_flags"]
        stored = store.add_call(s.summary())
        assert stored["level"] == "URGENT"
        calls = store.load()["calls"]
        assert len(calls) == 1 and calls[0]["level"] == "URGENT"
        # Stale retry of the routine completion cannot downgrade it.
        assert store.add_call(routine_summary)["level"] == "URGENT"
        assert store.load()["calls"][0]["level"] == "URGENT"
        # Same upgrade path from an incomplete (REVIEW) call.
        s = CallSession(); s.start()
        for t in ("", "", ""):
            s.handle(t)
        assert s.state == "incomplete" and s.summary()["level"] == "REVIEW"
        store.add_call(s.summary())
        s.handle("seene mein dard hai")
        assert s.summary()["level"] == "URGENT"
        store.add_call(s.summary())
        calls = store.load()["calls"]
        assert len(calls) == 2 and calls[1]["level"] == "URGENT"
    finally:
        store._PATH = old_path

def test_low_reading_and_extreme_pulse_need_review():
    # Very low BP and extreme/implausible pulse must not file ROUTINE.
    r = evaluate(82, 54, symptoms_text="none", medicine_taken=True)
    assert r["level"] == "REVIEW" and r["needs_human_review"]
    assert "LOW_READING_CLINICIAN_REVIEW" in r["rules_fired"]
    for pulse, rule in ((42, "PULSE_OUT_OF_RANGE_CLINICIAN_REVIEW"),
                        (145, "PULSE_OUT_OF_RANGE_CLINICIAN_REVIEW"),
                        (999, "PULSE_IMPLAUSIBLE_HUMAN_REVIEW"),
                        (12, "PULSE_IMPLAUSIBLE_HUMAN_REVIEW")):
        r = evaluate(128, 84, pulse=pulse, symptoms_text="none",
                     medicine_taken=True)
        assert r["level"] == "REVIEW" and rule in r["rules_fired"], pulse
    # Normal reading + normal/absent pulse stays routine; red flag with
    # a low reading still escalates urgent, never merely review.
    assert evaluate(128, 84, pulse=72, symptoms_text="none",
                    medicine_taken=True)["level"] == "ROUTINE"
    assert evaluate(128, 84, symptoms_text="none",
                    medicine_taken=True)["level"] == "ROUTINE"
    assert evaluate(82, 54, symptoms_text="chest pain")["level"] == "URGENT"
    # End to end: low reading completes the call but summarises REVIEW.
    s = CallSession(); s.start()
    for t in ("85 over 55", "yes", "yes", "none"):
        s.handle(t)
    assert s.state == "done" and s.summary()["level"] == "REVIEW"

def test_red_flag_common_phrasing_variants():
    # Common English / Roman Urdu phrasings of the same red flags must
    # escalate; previously these filed ROUTINE.
    from sehatcall.safety import detect_red_flags
    for text, flag in (
            ("I have difficulty breathing", "severe_breathlessness"),
            ("trouble breathing since morning", "severe_breathlessness"),
            ("saans phool raha hai", "severe_breathlessness"),
            ("saans lene mein mushkil hai", "severe_breathlessness"),
            ("my speech is slurred", "weakness_speech"),
            ("one side weak hai", "weakness_speech"),
            ("aik taraf kamzori hai", "weakness_speech"),
            ("shadeed sar dard hai", "severe_headache"),
            ("sar mein shadeed dard hai", "severe_headache"),
            ("chest pressure hai", "chest_pain"),
            ("seene mein bojh mehsoos ho raha hai", "chest_pain")):
        assert flag in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    # Negated variants still do not escalate.
    for text in ("no difficulty breathing", "saans nahi phool raha",
                 "no chest pressure", "shadeed sar dard nahi hai",
                 "breathing is fine", "mild headache"):
        assert detect_red_flags(text) == [], text

def test_label_without_value_does_not_steal_bp_number():
    # A label with no stated value ("sugar high, ...") must not swallow
    # the systolic that follows it; previously only 84 remained and the
    # call re-asked (or recorded pulse 128). Stated values still parse.
    for text in ("sugar high, 128 over 84", "pulse is fast, 128 over 84",
                 "my age is old, 128 over 84",
                 "weight zyada hai, 128 over 84",
                 "temperature high, 128 over 84"):
        bp = extract_bp(text)
        assert (bp["systolic"], bp["diastolic"], bp["pulse"]) == (128, 84, None), text
    for text, pulse in (("sugar level is 180, BP 128 over 84", None),
                        ("pulse rate is 72, BP 128 over 84", 72),
                        ("age: 65, BP 128 over 84", None),
                        ("systolic is 128, diastolic is 84", None)):
        bp = extract_bp(text)
        assert (bp["systolic"], bp["diastolic"], bp["pulse"]) == (128, 84, pulse), text
    # Over-long / decimal numbers are never truncated to a plausible BP.
    assert extract_bp("1280 over 840")["diastolic"] is None
    assert extract_bp("BP 128.5 over 84")["diastolic"] is None
    # End to end: the reading is heard first time, no re-ask loop.
    s = CallSession(); s.start()
    out = s.handle("sugar high hai, 128 over 84")
    assert s.state == "confirm_bp" and "128 over 84" in out

def test_confirm_bp_negated_yes_is_no_not_yes():
    from sehatcall.dialogue import parse_confirmation
    # A negated yes must never confirm a misheard reading.
    for no in ["not correct", "that's not right", "isn't correct",
               "not at all correct", "sahi nahi hai", "theek nahi",
               "ji nahi", "no, not correct"]:
        assert parse_confirmation(no) is False, no
    assert parse_confirmation("yes, that's not correct") is None
    assert parse_confirmation("not wrong") is None
    assert parse_confirmation("ghalat nahi, sahi hai") is True
    # End to end: "not correct" sends the caller back to re-state BP,
    # and the corrected reading is the one recorded.
    s = CallSession(); s.start(); s.handle("128 over 84")
    out = s.handle("not correct")
    assert s.state == "bp" and "again" in out
    s.handle("130 over 90"); s.handle("sahi hai")
    assert s.state == "medicine" and s.data["systolic"] == 130
    s.handle("yes taken"); s.handle("none")
    assert s.state == "done" and s.summary()["systolic"] == 130

def test_red_flag_message_does_not_corrupt_confirmed_bp():
    # A misheard/implausible BP beside a red flag must not overwrite the
    # confirmed reading in the urgent summary; escalation still happens.
    s = CallSession(); s.start()
    s.handle("128 over 84, pulse 72"); s.handle("yes")
    out = s.handle("chest pain, BP 400 over 84")
    assert s.state == "urgent" and "urgent" in out.lower()
    summ = s.summary()
    assert (summ["systolic"], summ["diastolic"], summ["pulse"]) == (128, 84, 72)
    assert summ["level"] == "URGENT" and "chest_pain" in summ["red_flags"]
    assert "BP_MISSING_OR_IMPLAUSIBLE_HUMAN_REVIEW" not in summ["rules_fired"]
    # A plausible current reading with the red flag is recorded, and a
    # stated pulse alone is kept without inventing a BP.
    s = CallSession(); s.start(); s.handle("128 over 84"); s.handle("yes")
    s.handle("chest pain, BP 150 over 95")
    assert (s.data["systolic"], s.data["diastolic"]) == (150, 95)
    s = CallSession(); s.start()
    s.handle("chest pain, pulse 72")
    assert s.state == "urgent" and s.data["pulse"] == 72
    assert s.data["systolic"] is None and s.summary()["level"] == "URGENT"
    # Implausible-only reading is not recorded as the patient's BP.
    s = CallSession(); s.start()
    s.handle("chest pain, BP 400 over 84")
    assert s.data["systolic"] is None and s.summary()["level"] == "URGENT"

def test_unfinished_call_summary_needs_review_not_routine():
    # A dropped/unfinished call must never summarise ROUTINE with no
    # review just because the BP heard so far looks normal: medicine
    # and symptoms were never asked.
    for steps in ([], ["128 over 84"], ["128 over 84", "yes"],
                  ["128 over 84", "yes", "yes taken"]):
        s = CallSession(); s.start()
        for step in steps:
            s.handle(step)
        summ = s.summary()
        assert summ["level"] == "REVIEW", (steps, summ)
        assert summ["needs_human_review"] is True
        assert "INCOMPLETE_CALL_HUMAN_REVIEW" in summ["rules_fired"]
        # Repeated summary does not duplicate the rule.
        assert s.summary()["rules_fired"].count(
            "INCOMPLETE_CALL_HUMAN_REVIEW") == 1
    # A mid-call summary does not stick: completing normally afterwards
    # still files ROUTINE, and a very high reading stays URGENT.
    s = CallSession(); s.start(); s.handle("128 over 84"); s.handle("yes")
    assert s.summary()["level"] == "REVIEW"
    s.handle("yes taken"); s.handle("none")
    assert s.state == "done" and s.summary()["level"] == "ROUTINE"
    assert s.summary()["needs_human_review"] is False
    s = CallSession(); s.start(); s.handle("190 over 110")
    assert s.summary()["level"] == "URGENT"

def test_confirm_bp_correction_replaces_heard_reading():
    # A correction stated at confirmation must never confirm the old
    # reading: "yes, actually 185 over 110" previously recorded 128/84.
    for correction in ["yes, actually 185 over 110", "185 over 110",
                       "no, 185 over 110"]:
        s = CallSession(); s.start(); s.handle("128 over 84")
        out = s.handle(correction)
        assert s.state == "confirm_bp" and "185 over 110" in out, correction
        assert (s.data["systolic"], s.data["diastolic"]) == (185, 110)
        s.handle("yes"); s.handle("yes taken"); s.handle("none")
        summ = s.summary()
        assert summ["systolic"] == 185 and summ["level"] == "URGENT", summ
    # An implausible correction or a single differing number re-asks
    # and confirms neither reading; a clear yes still confirms 128/84.
    for bad in ["yes 400 over 84", "yes, 185"]:
        s = CallSession(); s.start(); s.handle("128 over 84")
        s.handle(bad)
        assert s.state == "confirm_bp", bad
        assert (s.data["systolic"], s.data["diastolic"]) == (128, 84)
        s.handle("yes")
        assert s.state == "medicine"
    # Echoing the heard reading, with a pulse, still confirms it.
    s = CallSession(); s.start(); s.handle("128 over 84")
    s.handle("yes, 128 over 84, pulse 72")
    assert s.state == "medicine" and s.data["pulse"] == 72

def test_late_bp_correction_reconfirmed_not_ignored():
    # A plausible differing BP first stated in the medicine or symptoms
    # answer must be re-confirmed, never silently dropped: previously
    # "yes, actually 185 over 110" there filed ROUTINE at 128/84.
    s = CallSession(); s.start(); s.handle("128 over 84"); s.handle("yes")
    out = s.handle("yes, actually my BP now is 185 over 110")
    assert s.state == "confirm_bp" and "185 over 110" in out
    assert s.data["medicine_taken"] is True  # clear answer kept
    s.handle("yes")
    assert s.state == "symptoms"  # resumes, medicine not re-asked
    out = s.handle("none")
    summ = s.summary()
    assert s.state == "urgent" and summ["systolic"] == 185
    assert summ["level"] == "URGENT"
    assert "VERY_HIGH_READING_HUMAN_REVIEW" in summ["rules_fired"]
    # Same in the symptoms answer: recorded symptoms survive, then finish.
    s = CallSession(); s.start(); s.handle("128 over 84"); s.handle("yes")
    s.handle("no")
    out = s.handle("mild headache, BP is 150 over 95")
    assert s.state == "confirm_bp" and "150 over 95" in out
    s.handle("yes")
    summ = s.summary()
    assert s.state == "done" and summ["systolic"] == 150
    assert summ["symptoms"].startswith("mild headache")
    assert summ["medicine_taken"] is False
    # Rejecting the late correction re-states BP and still finishes with
    # the already-recorded symptoms.
    s = CallSession(); s.start(); s.handle("128 over 84"); s.handle("yes")
    s.handle("yes taken"); s.handle("none, but BP is 185 over 110")
    assert s.state == "confirm_bp"
    s.handle("no"); s.handle("130 over 85"); s.handle("yes")
    summ = s.summary()
    assert s.state == "done" and summ["systolic"] == 130
    assert summ["level"] == "ROUTINE"
    # Echoing the confirmed reading, or an implausible pair, does not
    # interrupt the flow or replace the confirmed reading.
    s = CallSession(); s.start(); s.handle("128 over 84"); s.handle("yes")
    s.handle("yes, it was 128 over 84")
    assert s.state == "symptoms"
    s.handle("none, machine said 400 over 84 earlier")
    summ = s.summary()
    assert s.state == "done" and summ["systolic"] == 128
    assert summ["level"] == "ROUTINE"

def test_time_date_dose_numbers_do_not_corrupt_bp():
    # Numbers spoken around the reading are not BP: previously
    # "at 12:30, BP 128 over 84" read 12/30, "25 December" read 25 as
    # systolic, a 500 mg tablet read as systolic 500, and a trailing
    # time recorded pulse 12 (false implausible-pulse review).
    for text in ["at 12:30 my BP is 128 over 84",
                 "today is 25 December, BP 128 over 84",
                 "December 25, BP 128 over 84",
                 "I took my 500 mg tablet, BP 128 over 84",
                 "dose 50, BP 128 over 84",
                 "at 12 pm, BP 128 over 84",
                 "12 baje BP 128 over 84"]:
        bp = extract_bp(text)
        assert (bp["systolic"], bp["diastolic"], bp["pulse"]) == (128, 84, None), (text, bp)
    bp = extract_bp("BP 128 over 84 at 12:30")
    assert (bp["systolic"], bp["diastolic"], bp["pulse"]) == (128, 84, None), bp
    # Real readings are never stripped: slash form, "at" systolic,
    # and a stated pulse beside a time all survive.
    assert extract_bp("98/64")["systolic"] == 98
    bp = extract_bp("my BP is at 128 over 84")
    assert (bp["systolic"], bp["diastolic"]) == (128, 84), bp
    bp = extract_bp("at 12:30, BP 128 over 84, pulse 72")
    assert (bp["systolic"], bp["diastolic"], bp["pulse"]) == (128, 84, 72), bp
    # End to end: the call completes ROUTINE, no false pulse review.
    s = CallSession(); s.start()
    s.handle("at 12:30, BP 128 over 84"); s.handle("yes")
    s.handle("yes taken"); s.handle("none")
    summ = s.summary()
    assert s.state == "done" and summ["level"] == "ROUTINE", summ
    assert summ["pulse"] is None, summ

def test_word_form_labelled_numbers_do_not_corrupt_bp():
    # Digit labels were stripped, word labels were not: "sugar one
    # eighty, BP 128 over 84" read 180 as systolic (false urgent),
    # "pulse seventy two" read 72/128, "five hundred mg" read systolic
    # 500 and "sixty five years old" systolic 65.
    for text, expected in [
            ("pulse seventy two, BP 128 over 84", (128, 84, 72)),
            ("nabz bahattar, BP 128 over 84", (128, 84, 72)),
            ("heart rate seventy-two, BP 128 over 84", (128, 84, 72)),
            ("aik so atthais chaurasi, pulse bahattar", (128, 84, 72)),
            ("sugar one eighty, BP 128 over 84", (128, 84, None)),
            ("sugar hai aik so assi, BP 128 over 84", (128, 84, None)),
            ("age sixty five, BP 128 over 84", (128, 84, None)),
            ("sugar high, age sixty five, BP 128 over 84", (128, 84, None)),
            ("I took five hundred mg tablet, BP 128 over 84", (128, 84, None)),
            ("sixty five years old, BP 128 over 84", (128, 84, None)),
            ("painsath saal, BP 128 over 84", (128, 84, None)),
            ("diastolic eighty four, systolic one twenty eight",
             (128, 84, None)),
            ("systolic 128, diastolic eighty four", (128, 84, None))]:
        bp = extract_bp(text)
        assert (bp["systolic"], bp["diastolic"], bp["pulse"]) == expected, \
            (text, bp)
    # A label with no value, and a word BP before a comma, keep the BP.
    bp = extract_bp("pulse fast, BP aik so atthais chaurasi")
    assert (bp["systolic"], bp["diastolic"], bp["pulse"]) == (128, 84, None), bp
    bp = extract_bp("aik so atthais chaurasi, goli li hai")
    assert (bp["systolic"], bp["diastolic"]) == (128, 84), bp
    # End to end: no false urgent from a word-form sugar value.
    s = CallSession(); s.start()
    s.handle("sugar one eighty, BP 128 over 84"); s.handle("yes")
    s.handle("yes taken"); s.handle("none")
    summ = s.summary()
    assert s.state == "done" and summ["level"] == "ROUTINE", summ
    assert summ["systolic"] == 128, summ

def test_urdu_script_negation_and_vision_phrases():
    # Urdu-script negated symptoms escalated URGENT ("سینے میں درد نہیں
    # ہے" = no chest pain), real Urdu vision loss ("نظر نہیں آ رہا")
    # was missed, and the bare word آنکھ (eye) fired vision_loss on
    # "آنکھ میں خارش ہے" (itchy eye).
    for text in ["سینے میں درد نہیں ہے", "شدید سر درد نہیں ہے",
                 "بے ہوش نہیں ہوا", "کمزوری نہیں ہے",
                 "سینے میں درد بالکل نہیں ہے",
                 "آنکھ میں خارش ہے", "میری آنکھ ٹھیک ہے"]:
        assert detect_red_flags(text) == [], text
    for text, flag in [("سینے میں درد ہے", "chest_pain"),
                       # Pain that will not stop still flags.
                       ("سینے میں درد نہیں رک رہا", "chest_pain"),
                       ("سینے میں درد ہے، نہیں رک رہا", "chest_pain"),
                       ("سانس نہیں آ رہا", "severe_breathlessness"),
                       ("نظر نہیں آ رہا", "vision_loss"),
                       ("دکھائی نہیں دے رہا", "vision_loss")]:
        assert flag in detect_red_flags(text), text
    # End to end: negated Urdu symptoms complete ROUTINE, real ones
    # escalate URGENT.
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes taken")
    s.handle("سینے میں درد نہیں ہے")
    assert s.state == "done" and s.summary()["level"] == "ROUTINE", s.summary()
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes taken")
    s.handle("نظر نہیں آ رہا")
    assert s.summary()["level"] == "URGENT", s.summary()

def test_red_flag_phrasing_variants_chest_speech_vision():
    # Further common phrasings of the existing red flags filed ROUTINE:
    # "pain in my chest" (word order), "dil ka dora" (heart attack),
    # "bolne mein mushkil" (speech difficulty), "haath kamzor" (arm
    # weak), "dhundla dikhai" (blurred vision), "saans ruk gaya"
    # (breath stopped). Negated forms must still not escalate.
    for text, flag in (
            ("pain in my chest since morning", "chest_pain"),
            ("pain in the chest", "chest_pain"),
            ("dil ka dora par gaya hai", "chest_pain"),
            ("seene mein jalan hai", "chest_pain"),
            ("saans ruk gaya hai", "severe_breathlessness"),
            ("bolne mein mushkil hai", "weakness_speech"),
            ("haath kamzor ho gaya hai", "weakness_speech"),
            ("dhundla dikhai de raha hai", "vision_loss")):
        assert flag in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    for text in ("no pain in my chest", "dil ka dora nahi para",
                 "seene mein jalan nahi hai", "bolne mein mushkil nahi hai",
                 "haath kamzor nahi hai", "saans ruk nahi raha",
                 "mild acidity", "haath mein halka dard hai"):
        assert detect_red_flags(text) == [], text
    # End to end: the chest phrasing escalates mid-call, not ROUTINE.
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes taken")
    s.handle("pain in my chest")
    assert s.state == "urgent" and s.summary()["level"] == "URGENT", s.summary()

def test_emergency_help_request_escalates_immediately():
    # An explicit request for emergency help got a BP re-ask (then
    # incomplete/REVIEW), never the urgent script: "call an ambulance"
    # at the BP question must escalate URGENT at once, in English,
    # Roman Urdu and Urdu script. Negated forms must not fire.
    for text in ("call an ambulance", "please call an ambulance now",
                 "send an ambulance", "I need an ambulance",
                 "ambulance bulao", "ambulance chahiye",
                 "this is an emergency", "emergency hai, madad karein",
                 "fori madad chahiye", "ایمبولینس بلاؤ"):
        assert "emergency_help_requested" in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    for text in ("don't call an ambulance, I am fine",
                 "no need to call an ambulance",
                 "I don't need an ambulance", "ambulance nahi chahiye",
                 "ambulance chahiye nahi", "this is not an emergency",
                 "emergency nahi hai", "ایمبولینس نہیں چاہیے"):
        assert detect_red_flags(text) == [], text
    # End to end: at the BP question, and after a routine completion.
    s = CallSession(); s.start()
    reply = s.handle("call an ambulance")
    assert s.state == "urgent" and s.summary()["level"] == "URGENT", s.summary()
    assert "urgent medical care" in reply, reply
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes taken")
    s.handle("none")
    assert s.state == "done" and s.summary()["level"] == "ROUTINE", s.summary()
    s.handle("ambulance bulao")
    assert s.state == "urgent" and s.summary()["level"] == "URGENT", s.summary()


def test_fainting_variants_vomiting_blood_seizure_escalate():
    # "passed out" / "blacked out" / "faint ho gaya", vomiting blood
    # and a seizure/fit filed ROUTINE with a normal reading. All are
    # plainly-emergency reports: escalate URGENT, never diagnose.
    # Negated forms must still not fire.
    for text, flag in (
            ("I passed out this morning", "fainting"),
            ("I blacked out for a minute", "fainting"),
            ("faint ho gaya tha", "fainting"),
            ("vomiting blood since morning", "vomiting_blood"),
            ("khoon ki ulti hui hai", "vomiting_blood"),
            ("خون کی الٹی ہوئی ہے", "vomiting_blood"),
            ("I had a seizure", "seizure"),
            ("mujhe dora para tha", "seizure"),
            ("double vision hai", "vision_loss"),
            ("aankhon ke samne andhera chha gaya", "vision_loss")):
        assert flag in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    for text in ("I did not pass out", "passed out nahi hua",
                 "no vomiting blood", "khoon ki ulti nahi hui",
                 "seizure nahi hua", "dora nahi para",
                 "halki ulti hui hai", "mild dizziness"):
        assert detect_red_flags(text) == [], text
    # End to end: reported at the symptoms question, not ROUTINE.
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes taken")
    s.handle("I passed out this morning")
    assert s.state == "urgent" and s.summary()["level"] == "URGENT", s.summary()


def test_stroke_sign_variants_escalate():
    # Face drooping, cannot move a limb, numbness and sudden confusion
    # filed ROUTINE with a normal reading. Escalate URGENT, never
    # diagnose; negated forms and medicine confusion must not fire.
    for text in ("my face is drooping", "facial droop hai",
                 "mouth is drooping", "I cannot move my left arm",
                 "baazu hila nahi sakta", "left arm is numb",
                 "one side numbness", "baazu sunn ho gaya hai",
                 "sudden confusion since morning", "suddenly confused"):
        assert "weakness_speech" in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    for text in ("no face drooping", "face is not drooping",
                 "arm is not numb", "no numbness",
                 "baazu sunn nahi hai", "not suddenly confused",
                 "I am confused about the medicine timing",
                 "mild hand pain"):
        assert detect_red_flags(text) == [], text
    # End to end: reported at the symptoms question, not ROUTINE.
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes taken")
    s.handle("my left arm is numb")
    assert s.state == "urgent" and s.summary()["level"] == "URGENT", s.summary()


def test_severe_bleeding_escalates():
    # Heavy or unstoppable bleeding filed ROUTINE with a normal
    # reading. Escalate URGENT, never diagnose; a mild nosebleed
    # that stopped and negated forms must not fire.
    for text in ("I am bleeding heavily", "heavy bleeding hai",
                 "severe bleeding since morning",
                 "the bleeding won't stop",
                 "nosebleed won't stop",
                 "khoon beh raha hai", "khoon ruk nahi raha",
                 "خون بہہ رہا ہے"):
        assert "severe_bleeding" in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    for text in ("no heavy bleeding", "bleeding is not heavy",
                 "khoon beh nahi raha", "mild nosebleed, it stopped",
                 "small cut, bleeding stopped"):
        assert detect_red_flags(text) == [], text
    # End to end: reported at the symptoms question, not ROUTINE.
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes taken")
    s.handle("the bleeding won't stop")
    assert s.state == "urgent" and s.summary()["level"] == "URGENT", s.summary()


def test_self_harm_statements_escalate():
    # A statement of intent to harm oneself filed ROUTINE with a
    # normal reading. Escalate URGENT for human help, never counsel
    # or diagnose; negated forms must not fire.
    for text in ("I want to kill myself", "I want to die",
                 "I feel I have no reason to live",
                 "I am feeling suicidal",
                 "khudkushi karna chahta hoon",
                 "khudkushi ka khayal aa raha hai",
                 "marna chahta hoon", "jeena nahi chahta",
                 "خودکشی کرنا چاہتا ہوں", "خودکشی کا خیال آ رہا ہے"):
        assert "self_harm_risk" in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    for text in ("I don't want to die", "I do not want to kill myself",
                 "I am not suicidal", "no thoughts of suicide",
                 "khudkushi ka khayal nahi hai", "marna nahi chahta",
                 "خودکشی کا خیال نہیں ہے", "I feel sad and tired today"):
        assert detect_red_flags(text) == [], text
    # End to end: reported at the symptoms question, not ROUTINE.
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes taken")
    s.handle("I want to die")
    assert s.state == "urgent" and s.summary()["level"] == "URGENT", s.summary()


def test_severe_allergic_reaction_escalates():
    # Airway/lip/tongue swelling and cannot-swallow filed ROUTINE
    # with a normal reading. Escalate URGENT, never diagnose; a mild
    # rash and negated forms must not fire.
    for text in ("my throat is swelling", "lips are swelling",
                 "tongue swelling hai", "I cannot swallow",
                 "severe allergic reaction",
                 "gala sooj gaya hai", "hont sooj gaye hain",
                 "zuban sooj gayi hai", "گلہ سوج گیا ہے"):
        assert "severe_allergic_reaction" in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    for text in ("no throat swelling", "lips are not swelling",
                 "gala sooja nahi hai", "گلہ سوجا نہیں ہے",
                 "mild allergy rash", "halki kharish hai"):
        assert detect_red_flags(text) == [], text
    # End to end: reported at the symptoms question, not ROUTINE.
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes taken")
    s.handle("my throat is swelling")
    assert s.state == "urgent" and s.summary()["level"] == "URGENT", s.summary()


def test_poisoning_or_overdose_escalates():
    # Poisoning / too many tablets filed ROUTINE with a normal
    # reading. Escalate URGENT, never give treatment advice; negated
    # forms and food poisoning must not fire.
    for text in ("I took too many tablets", "I took an overdose",
                 "took an extra dose by mistake", "double dose le liya",
                 "I swallowed poison", "zehar kha liya hai",
                 "goli zyada kha li hain", "dawai zyada le li hai",
                 "زہر کھا لیا ہے"):
        assert "poisoning_or_overdose" in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    for text in ("I did not take too many tablets", "no overdose",
                 "I did not take an extra dose", "zehar nahi khaya",
                 "goli zyada nahi khai", "food poisoning hai",
                 "mild stomach ache"):
        assert detect_red_flags(text) == [], text
    # End to end: reported at the symptoms question, not ROUTINE.
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes taken")
    s.handle("I took too many tablets")
    assert s.state == "urgent" and s.summary()["level"] == "URGENT", s.summary()


def test_coughing_blood_escalates():
    # Coughing up blood filed ROUTINE with a normal reading (only
    # vomiting blood was covered). Escalate URGENT, never diagnose;
    # negated forms and a plain mild cough must not fire.
    for text in ("coughing up blood", "I coughed blood this morning",
                 "blood when i cough", "khoon ki khansi aa rahi hai",
                 "khansi mein khoon aa raha hai",
                 "کھانسی میں خون آ رہا ہے"):
        assert "coughing_blood" in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    for text in ("no coughing blood", "I have not coughed blood",
                 "khansi mein khoon nahi aa raha",
                 "کھانسی میں خون نہیں آ رہا ہے",
                 "mild cough", "halki khansi hai"):
        assert detect_red_flags(text) == [], text
    # End to end: reported at the symptoms question, not ROUTINE.
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes taken")
    s.handle("coughing up blood")
    assert s.state == "urgent" and s.summary()["level"] == "URGENT", s.summary()


def test_blood_in_urine_or_stool_escalates():
    # Blood in urine/stool and black stools filed ROUTINE with a
    # normal reading. Escalate URGENT, never diagnose; negated forms
    # and a mild stomach ache must not fire.
    for text in ("blood in my urine", "blood in stool",
                 "black stools since yesterday",
                 "peshab mein khoon aa raha hai",
                 "pakhanay mein khoon hai", "kala pakhana aa raha hai",
                 "پیشاب میں خون آ رہا ہے"):
        assert "blood_in_urine_or_stool" in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    for text in ("no blood in urine", "no blood in my stool",
                 "peshab mein khoon nahi hai",
                 "پیشاب میں خون نہیں ہے",
                 "mild stomach ache", "halka pait dard hai"):
        assert detect_red_flags(text) == [], text
    # End to end: reported at the symptoms question, not ROUTINE.
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes taken")
    s.handle("blood in my urine")
    assert s.state == "urgent" and s.summary()["level"] == "URGENT", s.summary()


def test_severe_abdominal_pain_escalates():
    # Severe abdominal pain filed ROUTINE with a normal reading.
    # Escalate URGENT, never diagnose; negated forms and a mild
    # stomach ache must not fire.
    for text in ("severe stomach pain", "severe abdominal pain",
                 "worst stomach pain I have had",
                 "pait mein shadeed dard hai", "shadeed pait dard hai",
                 "پیٹ میں شدید درد ہے"):
        assert "severe_abdominal_pain" in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    for text in ("no severe stomach pain", "no severe abdominal pain",
                 "pait mein shadeed dard nahi hai",
                 "پیٹ میں شدید درد نہیں ہے",
                 "mild stomach ache", "halka pait dard hai"):
        assert detect_red_flags(text) == [], text
    # End to end: reported at the symptoms question, not ROUTINE.
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes taken")
    s.handle("severe stomach pain")
    assert s.state == "urgent" and s.summary()["level"] == "URGENT", s.summary()


def test_severe_dizziness_or_cannot_stand_escalates():
    # Severe/sudden dizziness or inability to stand filed ROUTINE
    # with a normal reading. Escalate URGENT, never diagnose;
    # negated forms and mild dizziness must not fire.
    for text in ("severe dizziness", "sudden dizziness since morning",
                 "I cannot stand up", "I keep falling",
                 "shadeed chakkar aa raha hai",
                 "khara nahi ho sakta",
                 "شدید چکر آ رہا ہے"):
        assert "severe_dizziness_or_cannot_stand" in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    for text in ("no severe dizziness", "no sudden dizziness",
                 "shadeed chakkar nahi hai",
                 "شدید چکر نہیں ہے",
                 "mild dizziness", "halka chakkar hai",
                 "I cannot stand the taste of this medicine"):
        assert detect_red_flags(text) == [], text
    # End to end: reported at the symptoms question, not ROUTINE.
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes taken")
    s.handle("severe dizziness, I cannot stand up")
    assert s.state == "urgent" and s.summary()["level"] == "URGENT", s.summary()


def test_severe_or_persistent_vomiting_escalates():
    # Severe/persistent vomiting filed ROUTINE with a normal reading.
    # Escalate URGENT, never diagnose; negated forms, vomiting once
    # and mild nausea must not fire.
    for text in ("severe vomiting since morning",
                 "I cannot stop vomiting",
                 "vomiting repeatedly today",
                 "baar baar ulti ho rahi hai",
                 "ulti ruk nahi rahi hai",
                 "بار بار الٹی ہو رہی ہے"):
        assert "severe_or_persistent_vomiting" in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    for text in ("no severe vomiting", "not vomiting repeatedly",
                 "baar baar ulti nahi ho rahi",
                 "شدید الٹی نہیں ہے",
                 "vomited once this morning", "aik baar ulti hui",
                 "mild nausea", "halki matli hai"):
        assert detect_red_flags(text) == [], text
    # End to end: reported at the symptoms question, not ROUTINE.
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes taken")
    s.handle("I cannot stop vomiting")
    assert s.state == "urgent" and s.summary()["level"] == "URGENT", s.summary()


def test_cannot_urinate_escalates():
    # Inability to pass urine filed ROUTINE with a normal reading.
    # Escalate URGENT, never diagnose; normal urination and negated
    # forms must not fire.
    for text in ("I cannot urinate since morning",
                 "unable to pass urine",
                 "peshab nahi aa raha hai",
                 "peshab ruk gaya hai",
                 "پیشاب نہیں آ رہا"):
        assert "cannot_urinate" in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    for text in ("no trouble urinating", "I can urinate normally",
                 "peshab aa raha hai theek", "mild burning when urinating"):
        assert detect_red_flags(text) == [], text
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes taken")
    s.handle("I cannot urinate since morning")
    assert s.state == "urgent" and s.summary()["level"] == "URGENT", s.summary()


def test_severe_back_pain_escalates():
    # Sudden/severe back pain filed ROUTINE with a normal reading.
    # Escalate URGENT, never diagnose; negated forms and a mild back
    # ache must not fire.
    for text in ("sudden severe back pain since morning",
                 "tearing pain in my back",
                 "unbearable back pain",
                 "kamar mein shadeed dard hai",
                 "کمر میں شدید درد ہے"):
        assert "severe_back_pain" in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    for text in ("no severe back pain", "not sudden back pain",
                 "kamar mein shadeed dard nahi hai",
                 "کمر میں شدید درد نہیں ہے",
                 "mild back ache", "halka kamar dard hai"):
        assert detect_red_flags(text) == [], text
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes taken")
    s.handle("sudden severe back pain")
    assert s.state == "urgent" and s.summary()["level"] == "URGENT", s.summary()


def test_severe_leg_pain_or_swelling_escalates():
    # Sudden one-leg swelling / severe leg pain filed ROUTINE with a
    # normal reading. Escalate URGENT, never diagnose; negated forms
    # and a mild leg ache must not fire.
    for text in ("one leg is swollen since morning",
                 "sudden leg swelling",
                 "severe leg pain",
                 "aik tang sooj gayi hai",
                 "tang mein shadeed dard hai",
                 "ایک ٹانگ سوج گئی ہے"):
        assert "severe_leg_pain_or_swelling" in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    for text in ("no severe leg pain", "one leg is not swollen",
                 "tang mein shadeed dard nahi hai",
                 "ٹانگ میں شدید درد نہیں ہے",
                 "mild leg ache", "both feet slightly swollen after travel"):
        assert detect_red_flags(text) == [], text
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes taken")
    s.handle("one leg is swollen since morning")
    assert s.state == "urgent" and s.summary()["level"] == "URGENT", s.summary()


def test_radiating_arm_or_jaw_pain_escalates():
    # Pain radiating to the arm/jaw, left-arm pain, or severe jaw pain
    # filed ROUTINE with a normal reading. Escalate URGENT, never
    # diagnose; negated forms and a mild arm ache / toothache must
    # not fire.
    for text in ("pain radiating to my left arm",
                 "pain in my left arm since morning",
                 "pain spreading to my jaw",
                 "severe jaw pain",
                 "baayein baazu mein dard hai",
                 "بائیں بازو میں درد ہے"):
        assert "radiating_arm_or_jaw_pain" in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    for text in ("no pain radiating to my arm",
                 "not left arm pain",
                 "baayein baazu mein dard nahi hai",
                 "بائیں بازو میں درد نہیں ہے",
                 "mild arm ache", "halka baazu dard hai",
                 "toothache near my jaw"):
        assert detect_red_flags(text) == [], text
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes taken")
    s.handle("pain radiating to my left arm")
    assert s.state == "urgent" and s.summary()["level"] == "URGENT", s.summary()


def test_cannot_speak_escalates():
    # Inability to speak in English filed ROUTINE with a normal
    # reading (only Roman Urdu "bol nahi" was covered). Escalate
    # URGENT, never diagnose; negated forms and normal speech
    # must not fire.
    for text in ("I cannot speak properly since morning",
                 "I can't speak",
                 "unable to speak clearly",
                 "my words are not coming out",
                 "mujh se bola nahi ja raha",
                 "بول نہیں سکتا"):
        assert "weakness_speech" in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    for text in ("no trouble speaking", "not unable to speak",
                 "I can speak fine", "bol sakta hoon theek",
                 "mild sore throat"):
        assert detect_red_flags(text) == [], text
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes taken")
    s.handle("I cannot speak properly")
    assert s.state == "urgent" and s.summary()["level"] == "URGENT", s.summary()


def test_altered_consciousness_escalates():
    # Cannot stay awake / unresponsive / not waking filed ROUTINE
    # with a normal reading. Escalate URGENT, never diagnose;
    # negated forms and mild sleepiness must not fire.
    for text in ("I cannot stay awake since morning",
                 "unable to stay awake",
                 "very drowsy and confused",
                 "he is unresponsive",
                 "not responding to voice",
                 "neend se jag nahi raha",
                 "hosh mein nahi aa raha",
                 "جاگ نہیں رہا"):
        assert "altered_consciousness" in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    for text in ("no trouble staying awake", "I am not unresponsive",
                 "not very drowsy", "a little sleepy after lunch",
                 "halki neend aa rahi hai"):
        assert detect_red_flags(text) == [], text
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes taken")
    s.handle("I cannot stay awake")
    assert s.state == "urgent" and s.summary()["level"] == "URGENT", s.summary()


def test_sudden_hearing_loss_escalates():
    # Sudden hearing loss filed ROUTINE with a normal reading.
    # Escalate URGENT, never diagnose; negated forms, a bad phone
    # line, and mild dull hearing must not fire.
    for text in ("sudden hearing loss since morning",
                 "I cannot hear from my left ear",
                 "lost hearing in one ear",
                 "achanak sunai nahi de raha",
                 "اچانک سنائی نہیں دے رہا"):
        assert "sudden_hearing_loss" in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    for text in ("no sudden hearing loss", "not sudden hearing loss",
                 "I cannot hear you, the line is bad",
                 "sunai theek de raha hai",
                 "mild ear wax, hearing a bit dull"):
        assert detect_red_flags(text) == [], text
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes taken")
    s.handle("sudden hearing loss since morning")
    assert s.state == "urgent" and s.summary()["level"] == "URGENT", s.summary()


def test_cold_sweat_or_clammy_skin_escalates():
    # Cold sweat / clammy skin filed ROUTINE with a normal reading.
    # Escalate URGENT, never diagnose; negated forms and ordinary
    # sweating in heat or after a walk must not fire.
    for text in ("I have a cold sweat since morning",
                 "breaking out in cold sweats",
                 "my skin is clammy",
                 "thanda paseena aa raha hai",
                 "ٹھنڈا پسینہ آ رہا ہے"):
        assert "cold_sweat_or_clammy_skin" in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    for text in ("no cold sweat", "not clammy skin",
                 "thanda paseena nahi aa raha",
                 "ٹھنڈا پسینہ نہیں آ رہا",
                 "sweating after a walk",
                 "garmi mein paseena aa raha hai"):
        assert detect_red_flags(text) == [], text
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes taken")
    s.handle("I have a cold sweat")
    assert s.state == "urgent" and s.summary()["level"] == "URGENT", s.summary()


def test_palpitations_or_racing_heartbeat_escalates():
    # Palpitations / racing heartbeat filed ROUTINE with a normal
    # reading. Escalate URGENT, never diagnose; negated forms and a
    # heart beating a little fast after a walk must not fire.
    for text in ("I have palpitations since morning",
                 "my heart is racing",
                 "my heart is pounding",
                 "dil tez dhadak raha hai",
                 "دل تیز دھڑک رہا ہے"):
        assert "palpitations_or_racing_heartbeat" in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    for text in ("no palpitations", "my heart is not racing",
                 "dil ki dhadkan tez nahi hai",
                 "دھڑکن تیز نہیں ہے",
                 "heart beating a little fast after my walk",
                 "dil ki dhadkan theek hai"):
        assert detect_red_flags(text) == [], text
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes taken")
    s.handle("I have palpitations")
    assert s.state == "urgent" and s.summary()["level"] == "URGENT", s.summary()


def test_head_injury_escalates():
    # A head injury / hitting the head in a fall filed ROUTINE with a
    # normal reading. Escalate URGENT, never diagnose; negated forms
    # and a light bump with no injury stated must not fire.
    for text in ("I fell and hit my head this morning",
                 "head injury after a fall",
                 "sar par chot lagi hai",
                 "سر پر چوٹ لگی ہے"):
        assert "head_injury" in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    for text in ("no head injury", "I fell but did not hit my head",
                 "sar par chot nahi lagi",
                 "سر پر چوٹ نہیں لگی",
                 "bumped my head lightly on the door, feel fine",
                 "mild headache after reading"):
        assert detect_red_flags(text) == [], text
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes taken")
    s.handle("I fell and hit my head")
    assert s.state == "urgent" and s.summary()["level"] == "URGENT", s.summary()


def test_irregular_heartbeat_escalates():
    # An irregular / skipping heartbeat filed ROUTINE with a normal
    # reading. Escalate URGENT, never diagnose; negated forms and a
    # normally beating heart must not fire.
    for text in ("irregular heartbeat since morning",
                 "my heartbeat is irregular",
                 "my heart is skipping beats",
                 "dil ki dhadkan be-tarteeb hai",
                 "دل کی دھڑکن بے ترتیب ہے"):
        assert "irregular_heartbeat" in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    for text in ("no irregular heartbeat",
                 "my heart is not skipping beats",
                 "dil ki dhadkan be-tarteeb nahi hai",
                 "دل کی دھڑکن بے ترتیب نہیں ہے",
                 "heart beating normally",
                 "dil ki dhadkan theek hai"):
        assert detect_red_flags(text) == [], text
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes taken")
    s.handle("my heart is skipping beats")
    assert s.state == "urgent" and s.summary()["level"] == "URGENT", s.summary()


def test_stiff_neck_escalates():
    # A stiff neck filed ROUTINE with a normal reading.
    # Escalate URGENT, never diagnose; negated forms and a mild
    # neck ache must not fire.
    for text in ("stiff neck since morning",
                 "my neck is stiff",
                 "I cannot bend my neck",
                 "gardan akad gayi hai",
                 "گردن اکڑ گئی ہے"):
        assert "stiff_neck" in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    for text in ("no stiff neck",
                 "my neck is not stiff",
                 "gardan akad nahi gayi",
                 "گردن اکڑ نہیں گئی",
                 "mild neck ache after sleeping",
                 "gardan mein halka dard hai"):
        assert detect_red_flags(text) == [], text
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes taken")
    s.handle("stiff neck since morning")
    assert s.state == "urgent" and s.summary()["level"] == "URGENT", s.summary()


def test_high_fever_escalates():
    # A high/severe fever filed ROUTINE with a normal reading.
    # Escalate URGENT, never diagnose; negated forms and a mild
    # fever must not fire.
    for text in ("high fever since yesterday",
                 "severe fever",
                 "my fever is very high",
                 "tez bukhar hai",
                 "تیز بخار ہے"):
        assert "high_fever" in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    for text in ("no high fever",
                 "my fever is not very high",
                 "tez bukhar nahi hai",
                 "تیز بخار نہیں ہے",
                 "mild fever since yesterday",
                 "halka bukhar hai"):
        assert detect_red_flags(text) == [], text
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes taken")
    s.handle("high fever since yesterday")
    assert s.state == "urgent" and s.summary()["level"] == "URGENT", s.summary()


def test_severe_burn_escalates():
    # A severe burn filed ROUTINE with a normal reading.
    # Escalate URGENT, never diagnose; negated forms and a mild
    # burn must not fire.
    for text in ("I have a severe burn on my hand",
                 "my hand is badly burnt",
                 "haath shadeed jal gaya hai",
                 "ہاتھ شدید جل گیا ہے"):
        assert "severe_burn" in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    for text in ("no severe burn",
                 "my hand is not badly burnt",
                 "shadeed jal nahi gaya",
                 "شدید جل نہیں گیا",
                 "mild burn from hot tea",
                 "haath halka sa jala hai"):
        assert detect_red_flags(text) == [], text
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes taken")
    s.handle("I have a severe burn on my hand")
    assert s.state == "urgent" and s.summary()["level"] == "URGENT", s.summary()


def test_animal_bite_or_sting_escalates():
    # A snake/dog bite or scorpion sting filed ROUTINE with a normal
    # reading. Escalate URGENT, never diagnose; negated forms and a
    # mosquito bite must not fire.
    for text in ("a snake bit me on the foot",
                 "I have a dog bite on my leg",
                 "stung by a scorpion",
                 "saanp ne kaat liya hai",
                 "سانپ نے کاٹا ہے"):
        assert "animal_bite_or_sting" in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    for text in ("no snake bite",
                 "I was not bitten by a snake",
                 "saanp ne nahi kaata",
                 "سانپ نے کاٹا نہیں ہے",
                 "a mosquito bit me",
                 "machhar ne kaata hai"):
        assert detect_red_flags(text) == [], text
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes taken")
    s.handle("a snake bit me on the foot")
    assert s.state == "urgent" and s.summary()["level"] == "URGENT", s.summary()


def test_choking_escalates():
    # Choking / food stuck in the throat filed ROUTINE with a normal
    # reading. Escalate URGENT, never diagnose; negated forms and
    # food that went down fine must not fire.
    for text in ("I am choking",
                 "I choked on a piece of bread",
                 "food is stuck in my throat",
                 "gale mein khana phans gaya hai",
                 "گلہ میں کھانا پھنس گیا ہے"):
        assert "choking" in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    for text in ("I am not choking",
                 "no choking",
                 "gale mein khana phans nahi gaya",
                 "گلہ میں کھانا پھنس نہیں گیا",
                 "mild cough, food went down fine",
                 "khana theek se utar gaya hai"):
        assert detect_red_flags(text) == [], text
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes taken")
    s.handle("I am choking")
    assert s.state == "urgent" and s.summary()["level"] == "URGENT", s.summary()


def test_electric_shock_escalates():
    # An electric shock filed ROUTINE with a normal reading.
    # Escalate URGENT, never diagnose; negated forms and a static
    # shock must not fire.
    for text in ("I got an electric shock from the wire",
                 "he was electrocuted",
                 "bijli ka jhatka laga hai",
                 "mujhe current laga hai",
                 "بجلی کا جھٹکا لگا ہے"):
        assert "electric_shock" in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    for text in ("no electric shock",
                 "I did not get an electric shock",
                 "bijli ka jhatka nahi laga",
                 "بجلی کا جھٹکا نہیں لگا",
                 "a static shock from the door handle",
                 "I was shocked by the news"):
        assert detect_red_flags(text) == [], text
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes taken")
    s.handle("I got an electric shock from the wire")
    assert s.state == "urgent" and s.summary()["level"] == "URGENT", s.summary()


def test_near_drowning_escalates():
    # A near-drowning filed ROUTINE with a normal reading.
    # Escalate URGENT, never diagnose; negated forms and ordinary
    # swimming must not fire.
    for text in ("I almost drowned in the canal",
                 "near drowning this morning",
                 "he was drowning in the river",
                 "pani mein doob gaya tha",
                 "پانی میں ڈوب گیا تھا"):
        assert "near_drowning" in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    for text in ("I did not almost drown",
                 "no near drowning",
                 "pani mein doob nahi gaya",
                 "پانی میں ڈوب نہیں گیا",
                 "swam in the canal, all fine",
                 "nahar mein tair kar aaya hoon, theek hoon"):
        assert detect_red_flags(text) == [], text
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes taken")
    s.handle("I almost drowned in the canal")
    assert s.state == "urgent" and s.summary()["level"] == "URGENT", s.summary()


def test_heatstroke_escalates():
    # Heatstroke / severe heat illness ("loo") filed ROUTINE with a
    # normal reading. Escalate URGENT, never diagnose; negated forms
    # and merely feeling hot must not fire.
    for text in ("I think I have heat stroke",
                 "heat exhaustion, body is very hot and not sweating",
                 "loo lag gayi hai",
                 "لو لگ گئی ہے"):
        assert "heatstroke_or_severe_heat_illness" in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    for text in ("no heat stroke",
                 "loo nahi lagi",
                 "لو نہیں لگی",
                 "feeling hot today",
                 "garmi zyada hai, theek hoon"):
        assert detect_red_flags(text) == [], text
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes taken")
    s.handle("loo lag gayi hai")
    assert s.state == "urgent" and s.summary()["level"] == "URGENT", s.summary()


def test_non_numeric_readings_review_not_crash():
    # A string/bool/NaN/infinite reading from structured extraction
    # or a webhook payload raised TypeError in evaluate(), losing
    # the call summary. It must file REVIEW for a human instead,
    # never crash and never read ROUTINE.
    import math
    for systolic, diastolic in (("128", 84), (128, "84"), (True, 84),
                                (128, False), (math.nan, 84),
                                (128, math.inf), ([128], 84)):
        ok, reason = plausible_bp(systolic, diastolic)
        assert not ok and reason == "non_numeric_or_non_finite", (
            systolic, diastolic, reason)
        result = evaluate(systolic, diastolic)
        assert result["level"] == "REVIEW", result
        assert "BP_MISSING_OR_IMPLAUSIBLE_HUMAN_REVIEW" in (
            result["rules_fired"]), result
    for pulse in ("72", True, math.nan, math.inf, [72]):
        result = evaluate(128, 84, pulse=pulse)
        assert result["level"] == "REVIEW", result
        assert "PULSE_IMPLAUSIBLE_HUMAN_REVIEW" in (
            result["rules_fired"]), result
    # Ordinary numeric readings are unchanged.
    assert evaluate(128, 84, pulse=72)["level"] == "ROUTINE"
    assert plausible_bp(128, 84) == (True, "ok")
    # A red flag still escalates even with an unusable reading.
    assert evaluate("128", 84,
                    symptoms_text="chest pain")["level"] == "URGENT"


def test_urdu_word_bp_variants_and_hundred_ones():
    # "chalis/chaalis" spellings of 40 were missing, so "aik so chalis
    # nabbe" read 100/90 instead of 140/90. A ones word after hundred
    # ("aik so aath" = 108) merged with the diastolic as shorthand and
    # read diastolic 890, and a ones word after das was added into the
    # systolic ("do so das aik so das" read 211/100, not 210/110).
    for text, expected in (
            ("aik so chalis nabbe", (140, 90)),
            ("aik so chaalis nabbe", (140, 90)),
            ("aik so chalees nabbe", (140, 90)),
            ("aik so aath nabbe", (108, 90)),
            ("one hundred five ninety", (105, 90)),
            ("do so das aik so das", (210, 110)),
            ("aik so atthais chaurasi", (128, 84)),
            ("one hundred twenty eight eighty four", (128, 84)),
            ("pulse aik so aath, BP 128 over 84", (128, 84))):
        r = extract_bp(text)
        assert (r["systolic"], r["diastolic"]) == expected, (text, r)
    assert extract_bp("pulse aik so aath, BP 128 over 84")["pulse"] == 108


def test_pregnancy_emergency_escalates():
    # Bleeding in pregnancy / reduced baby movement filed ROUTINE
    # with a normal reading. Escalate URGENT, never diagnose; a
    # pregnant caller with no bleeding and normal baby movement
    # must not fire.
    for text in ("I am pregnant and bleeding",
                 "bleeding during pregnancy since morning",
                 "hamal mein khoon aa raha hai",
                 "baby is not moving since morning",
                 "baby has not moved all day",
                 "bachay ki harkat mehsoos nahi ho rahi",
                 "حمل میں خون آ رہا ہے"):
        assert "pregnancy_emergency" in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    for text in ("I am pregnant, no bleeding",
                 "hamal mein khoon nahi hai",
                 "baby is moving normally",
                 "bachay ki harkat theek hai",
                 "not pregnant, feeling fine"):
        assert detect_red_flags(text) == [], text
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes taken")
    s.handle("baby is not moving since morning")
    assert s.state == "urgent" and s.summary()["level"] == "URGENT", s.summary()


def test_stroke_or_paralysis_escalates():
    # An explicit stroke / paralysis report filed ROUTINE with a
    # normal reading. Escalate URGENT, never diagnose; negated
    # forms, a family-history mention and heat stroke (its own
    # category) must not fire this flag.
    for text in ("I think I am having a stroke",
                 "signs of a stroke since morning",
                 "I had a mini stroke today",
                 "my right side is paralyzed",
                 "mujhe falij ho gaya hai",
                 "مجھے فالج ہو گیا ہے"):
        assert "stroke_or_paralysis" in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    for text in ("no signs of a stroke",
                 "I did not have a stroke",
                 "not paralysed, just tired",
                 "falij nahi hua, sirf thakan hai",
                 "فالج نہیں ہوا",
                 "family history of stroke, feeling fine",
                 "mild headache only"):
        assert detect_red_flags(text) == [], text
    assert detect_red_flags("I think I have heat stroke") == [
        "heatstroke_or_severe_heat_illness"]
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes taken")
    s.handle("I think I am having a stroke")
    assert s.state == "urgent" and s.summary()["level"] == "URGENT", s.summary()


def test_labour_or_waters_broken_escalates():
    # Labour / waters broken filed ROUTINE with a normal reading.
    # Escalate URGENT, never diagnose; negated forms and a routine
    # pregnancy check-up must not fire.
    for text in ("my water broke an hour ago",
                 "I am in labour",
                 "labour pains have started",
                 "contractions every five minutes",
                 "dard-e-zeh shuru ho gaya hai",
                 "pani ki thaili phat gayi hai",
                 "پانی کی تھیلی پھٹ گئی ہے"):
        assert "labour_or_waters_broken" in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    for text in ("not in labour, just a check-up",
                 "no labour pains today",
                 "labour pains nahi hain",
                 "my water did not break",
                 "pregnant, mild back ache only"):
        assert detect_red_flags(text) == [], text
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes taken")
    s.handle("my water broke an hour ago")
    assert s.state == "urgent" and s.summary()["level"] == "URGENT", s.summary()


def test_severe_or_unbearable_pain_escalates():
    # Severe/unbearable pain with no site stated filed ROUTINE with
    # a normal reading. Escalate URGENT, never diagnose; negated
    # forms and a mild pain must not fire.
    for text in ("I am in severe pain",
                 "unbearable pain since morning",
                 "the pain is excruciating",
                 "shadeed dard ho raha hai",
                 "dard bardasht nahi ho raha",
                 "شدید درد ہو رہا ہے"):
        assert "severe_or_unbearable_pain" in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    for text in ("no severe pain today",
                 "shadeed dard nahi hai",
                 "شدید درد نہیں ہے",
                 "mild pain only",
                 "halka dard hai"):
        assert detect_red_flags(text) == [], text
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes taken")
    s.handle("I am in severe pain")
    assert s.state == "urgent" and s.summary()["level"] == "URGENT", s.summary()


def test_suspected_fracture_escalates():
    # A suspected fracture filed ROUTINE with a normal reading.
    # Escalate URGENT, never diagnose; negated forms and a mild
    # ache / "broken sleep" must not fire.
    for text in ("I think I broke my arm",
                 "my leg is broken",
                 "I have a fractured wrist",
                 "haddi toot gayi hai",
                 "baazu toot gaya hai",
                 "ہڈی ٹوٹ گئی ہے"):
        assert "suspected_fracture" in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    for text in ("no broken bone",
                 "I did not break my arm",
                 "not fractured, just bruised",
                 "haddi nahi tooti",
                 "ہڈی نہیں ٹوٹی",
                 "mild arm ache only",
                 "broken sleep last night"):
        assert detect_red_flags(text) == [], text
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes taken")
    s.handle("I think I broke my arm")
    assert s.state == "urgent" and s.summary()["level"] == "URGENT", s.summary()


def test_penetrating_wound_escalates():
    # A stab / gunshot wound filed ROUTINE with a normal reading.
    # Escalate URGENT, never diagnose; negated forms and a small
    # cut / flu shot must not fire.
    for text in ("I have been stabbed in the arm",
                 "I was shot in the leg",
                 "knife wound on my arm",
                 "gunshot wound",
                 "chaku lag gaya hai",
                 "goli lag gayi hai",
                 "چاقو لگ گیا ہے"):
        assert "penetrating_wound" in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    for text in ("no stab wound",
                 "I was not stabbed",
                 "chaku nahi laga",
                 "goli nahi lagi",
                 "small cut on my finger",
                 "flu shot yesterday"):
        assert detect_red_flags(text) == [], text
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes taken")
    s.handle("I have been stabbed in the arm")
    assert s.state == "urgent" and s.summary()["level"] == "URGENT", s.summary()


def test_fallen_cannot_get_up_escalates():
    # A fall with inability to get up filed ROUTINE with a normal
    # reading. Escalate URGENT, never diagnose; a fall the caller
    # recovered from and difficulty rising early must not fire.
    for text in ("I fell and cannot get up",
                 "I have fallen and can't get up",
                 "I am on the floor and cannot get up",
                 "gir gaya hoon uth nahi sakta",
                 "gir gayi hoon uth nahi sakti",
                 "گر گیا ہوں اٹھ نہیں سکتا"):
        assert "fallen_cannot_get_up" in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    for text in ("I fell but got up fine",
                 "I have not fallen and cannot get up early",
                 "gir gaya tha lekin uth gaya hoon",
                 "subah jaldi uth nahi sakta",
                 "mild leg ache only"):
        assert detect_red_flags(text) == [], text
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes taken")
    s.handle("I fell and cannot get up")
    assert s.state == "urgent" and s.summary()["level"] == "URGENT", s.summary()


def test_low_blood_sugar_escalates():
    # A low-blood-sugar report filed ROUTINE with a normal reading.
    # Escalate URGENT, never diagnose; negated forms and a normal
    # sugar mention must not fire.
    for text in ("my blood sugar is low",
                 "low blood sugar since morning",
                 "sugar low ho gayi hai",
                 "sugar kam ho gayi hai",
                 "hypoglycaemia",
                 "شوگر کم ہو گئی ہے"):
        assert "low_blood_sugar" in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    for text in ("no low blood sugar",
                 "blood sugar is not low",
                 "sugar low nahi hai",
                 "شوگر کم نہیں ہے",
                 "blood sugar is normal",
                 "sugar is a little high"):
        assert detect_red_flags(text) == [], text
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes taken")
    s.handle("my blood sugar is low")
    assert s.state == "urgent" and s.summary()["level"] == "URGENT", s.summary()
