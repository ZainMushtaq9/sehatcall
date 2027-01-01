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


def test_blue_lips_or_fingertips_escalates():
    # Blue lips/fingertips filed ROUTINE with a normal reading.
    # Escalate URGENT, never diagnose; negated forms and blue
    # lipstick/clothing must not fire.
    for text in ("my lips are turning blue",
                 "blue lips since morning",
                 "fingertips turning blue",
                 "hont neele ho gaye hain",
                 "ungliyan neeli ho gayi hain",
                 "ہونٹ نیلے ہو گئے ہیں"):
        assert "blue_lips_or_fingertips" in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    for text in ("no blue lips",
                 "lips are not blue",
                 "hont neele nahi hain",
                 "ہونٹ نیلے نہیں ہیں",
                 "wearing blue lipstick",
                 "blue shirt today"):
        assert detect_red_flags(text) == [], text
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes taken")
    s.handle("my lips are turning blue")
    assert s.state == "urgent" and s.summary()["level"] == "URGENT", s.summary()


def test_bloody_diarrhoea_escalates():
    # Bloody diarrhoea filed ROUTINE with a normal reading.
    # Escalate URGENT, never diagnose; negated forms and mild
    # diarrhoea must not fire.
    for text in ("I have bloody diarrhoea",
                 "blood in my diarrhea since morning",
                 "khooni dast ho rahe hain",
                 "dast mein khoon aa raha hai",
                 "خونی دست ہو رہے ہیں"):
        assert "bloody_diarrhoea" in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    for text in ("no bloody diarrhoea",
                 "khooni dast nahi hain",
                 "خونی دست نہیں ہیں",
                 "mild diarrhoea only",
                 "dast ho rahe hain"):
        assert detect_red_flags(text) == [], text
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes taken")
    s.handle("I have bloody diarrhoea")
    assert s.state == "urgent" and s.summary()["level"] == "URGENT", s.summary()


def test_severe_eye_pain_or_chemical_in_eye_escalates():
    # Severe eye pain / chemical in the eye filed ROUTINE with a
    # normal reading. Escalate URGENT, never diagnose; negated forms
    # and mild eye irritation must not fire.
    for text in ("severe eye pain since morning",
                 "chemical splashed in my eye",
                 "acid in my eye",
                 "aankh mein tezab gir gaya hai",
                 "آنکھ میں تیزاب گر گیا ہے"):
        assert "severe_eye_pain_or_chemical_in_eye" in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    for text in ("no severe eye pain",
                 "aankh mein tezab nahi gira",
                 "آنکھ میں تیزاب نہیں گرا",
                 "mild eye irritation only",
                 "eyes are a little dry"):
        assert detect_red_flags(text) == [], text
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes taken")
    s.handle("chemical splashed in my eye")
    assert s.state == "urgent" and s.summary()["level"] == "URGENT", s.summary()


def test_loss_of_bladder_or_bowel_control_escalates():
    # Sudden loss of bladder/bowel control filed ROUTINE with a
    # normal reading. Escalate URGENT, never diagnose; negated
    # forms and mild leakage must not fire.
    for text in ("I have suddenly lost control of my bladder",
                 "I cannot control my urine",
                 "I lost control of my bowels",
                 "peshab par control nahi raha",
                 "pakhanay par control nahi hai",
                 "پیشاب پر کنٹرول نہیں رہا"):
        assert "loss_of_bladder_or_bowel_control" in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    for text in ("no loss of bladder control",
                 "I have not lost control of my bladder",
                 "I can control my urine normally",
                 "peshab par control hai",
                 "پیشاب پر کنٹرول ہے",
                 "mild leakage when I cough"):
        assert detect_red_flags(text) == [], text
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes taken")
    s.handle("I cannot control my urine")
    assert s.state == "urgent" and s.summary()["level"] == "URGENT", s.summary()


def test_sudden_testicular_pain_or_swelling_escalates():
    # Sudden testicular pain/swelling filed ROUTINE with a normal
    # reading. Escalate URGENT, never diagnose; negated forms and a
    # mild ache must not fire.
    for text in ("sudden testicular pain since morning",
                 "sudden pain in my testicle",
                 "my testicle suddenly swollen",
                 "khusiye mein achanak dard hai",
                 "khusiya achanak sooj gaya hai",
                 "خصیے میں اچانک درد ہے"):
        assert "sudden_testicular_pain_or_swelling" in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    for text in ("no sudden testicular pain",
                 "khusiye mein achanak dard nahi hai",
                 "خصیے میں اچانک درد نہیں ہے",
                 "mild testicle ache only",
                 "khusiye mein halka dard hai"):
        assert detect_red_flags(text) == [], text
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes taken")
    s.handle("sudden testicular pain since morning")
    assert s.state == "urgent" and s.summary()["level"] == "URGENT", s.summary()

def test_asthma_attack_escalates():
    # An asthma attack filed ROUTINE with a normal reading.
    # Escalate URGENT, never diagnose; negated forms and
    # controlled/mild asthma must not fire.
    for text in ("I am having an asthma attack",
                 "severe asthma attack since morning",
                 "damay ka dora par gaya hai",
                 "shadeed dama hai",
                 "دمے کا دورہ ہوا ہے"):
        assert "asthma_attack" in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    for text in ("no asthma attack",
                 "damay ka dora nahi para",
                 "دمے کا دورہ نہیں ہوا",
                 "mild asthma, inhaler used, breathing fine",
                 "my asthma is controlled"):
        assert detect_red_flags(text) == [], text
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes taken")
    s.handle("I am having an asthma attack")
    assert s.state == "urgent" and s.summary()["level"] == "URGENT", s.summary()

def test_severe_dehydration_or_cannot_keep_fluids_down_escalates():
    # Severe dehydration / cannot keep fluids down filed ROUTINE
    # with a normal reading. Escalate URGENT, never diagnose;
    # negated forms and mild dehydration must not fire.
    for text in ("severe dehydration since yesterday",
                 "I cannot keep fluids down",
                 "nothing stays down, not even water",
                 "shadeed paani ki kami hai",
                 "paani bhi nahi ruk raha",
                 "شدید پانی کی کمی ہے",
                 "پانی بھی نہیں رک رہا"):
        assert "severe_dehydration_or_cannot_keep_fluids_down" in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    for text in ("no severe dehydration",
                 "I can keep fluids down now",
                 "shadeed paani ki kami nahi hai",
                 "شدید پانی کی کمی نہیں ہے",
                 "mild dehydration, drinking water fine"):
        assert detect_red_flags(text) == [], text
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes taken")
    s.handle("I cannot keep fluids down")
    assert s.state == "urgent" and s.summary()["level"] == "URGENT", s.summary()

def test_about_to_faint_escalates():
    # About-to-faint / feeling faint filed ROUTINE with a normal
    # reading (only a completed faint was covered). Escalate URGENT,
    # never diagnose; negated forms and mild light-headedness must
    # not fire.
    for text in ("I feel like I am about to faint",
                 "I am about to pass out",
                 "feeling faint since morning",
                 "I almost fainted just now",
                 "behosh hone wala hoon",
                 "chakkar aa raha hai, girne wala hoon",
                 "بے ہوش ہونے والا ہوں"):
        assert "fainting" in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    for text in ("I am not feeling faint",
                 "not about to faint, just tired",
                 "behosh hone wala nahi hoon",
                 "بے ہوش ہونے والا نہیں ہوں",
                 "a little lightheaded after standing, fine now",
                 "halka sa chakkar tha, ab theek hoon"):
        assert detect_red_flags(text) == [], text
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes taken")
    s.handle("I am about to faint")
    assert s.state == "urgent" and s.summary()["level"] == "URGENT", s.summary()

def test_sudden_confusion_variants_escalate():
    # Confusion word-order/severity variants and not-recognising
    # people filed ROUTINE with a normal reading. Escalate URGENT,
    # never diagnose; negated forms and medicine-timing confusion
    # must not fire.
    for text in ("I am very confused suddenly",
                 "severe confusion since morning",
                 "he doesn't know where he is",
                 "achanak uljhan ho gayi hai",
                 "woh kisi ko pehchan nahi raha",
                 "اچانک الجھن ہو گئی ہے",
                 "وہ پہچان نہیں رہا"):
        assert "weakness_speech" in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    for text in ("no severe confusion",
                 "not confused suddenly, just tired",
                 "achanak uljhan nahi hai",
                 "اچانک الجھن نہیں ہے",
                 "a little confused about the medicine timing",
                 "confused about which tablet to take"):
        assert detect_red_flags(text) == [], text
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes taken")
    s.handle("I am very confused suddenly")
    assert s.state == "urgent" and s.summary()["level"] == "URGENT", s.summary()

def test_not_breathing_or_no_pulse_escalates():
    # Not breathing / no pulse / cardiac arrest filed ROUTINE with a
    # normal reading. Escalate URGENT, never diagnose; negated forms
    # and breathing normally must not fire.
    for text in ("he has stopped breathing",
                 "she is not breathing",
                 "there is no pulse",
                 "his heart stopped",
                 "cardiac arrest, please help",
                 "saans band ho gaya hai",
                 "nabz nahi chal rahi",
                 "سانس بند ہو گیا ہے",
                 "نبض نہیں چل رہی"):
        assert "not_breathing_or_no_pulse" in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    for text in ("he has not stopped breathing",
                 "no cardiac arrest, breathing normally",
                 "saans band nahi hai",
                 "سانس بند نہیں ہے",
                 "breathing normally, pulse is fine"):
        assert detect_red_flags(text) == [], text
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes taken")
    s.handle("he has stopped breathing")
    assert s.state == "urgent" and s.summary()["level"] == "URGENT", s.summary()

def test_unconscious_or_cannot_be_woken_escalates():
    # Unconscious / cannot-be-woken reports filed ROUTINE with a
    # normal reading (only unresponsive / not responding were
    # covered). Escalate URGENT, never diagnose; negated forms,
    # ordinary sleep and "unconscious bias" must not fire.
    for text in ("he is unconscious",
                 "found her unconscious on the floor",
                 "she is not waking up",
                 "he won't wake up",
                 "I cannot wake him up",
                 "she hasn't woken up since morning",
                 "usko hosh nahi aa raha",
                 "اسے ہوش نہیں آ رہا"):
        assert "altered_consciousness" in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    for text in ("he is not unconscious, just sleeping",
                 "no longer unconscious, he is awake now",
                 "he is waking up now",
                 "hosh aa gaya hai, ab theek hai",
                 "ہوش آ گیا ہے",
                 "sleeping deeply but wakes when called",
                 "unconscious bias training at work"):
        assert detect_red_flags(text) == [], text
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes taken")
    s.handle("he is unconscious")
    assert s.state == "urgent" and s.summary()["level"] == "URGENT", s.summary()

def test_sudden_limb_weakness_or_numbness_variants_escalate():
    # Sudden limb-weakness / numbness wordings filed ROUTINE with a
    # normal reading (only "weakness", "arm weak" and "is numb" were
    # covered). Escalate URGENT, never diagnose; negated forms and
    # ordinary tiredness must not fire.
    for text in ("my arm is suddenly weak",
                 "my leg suddenly became weak",
                 "one side is weak since morning",
                 "my face feels numb",
                 "my lips are numb",
                 "I cannot feel my arm",
                 "no feeling in my left hand",
                 "mera haath achanak kamzor ho gaya hai",
                 "chehra sunn ho gaya hai",
                 "میرا بازو اچانک کمزور ہو گیا ہے",
                 "چہرہ سن ہو گیا ہے"):
        assert "weakness_speech" in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    for text in ("my arm is not weak",
                 "not suddenly weak, just tired",
                 "my face does not feel numb",
                 "lips are not numb",
                 "I can feel my arm fine",
                 "haath achanak kamzor nahi hai",
                 "اچانک کمزور نہیں ہے",
                 "feeling weak and tired today",
                 "arms feel fine after rest"):
        assert detect_red_flags(text) == [], text
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes taken")
    s.handle("my arm is suddenly weak")
    assert s.state == "urgent" and s.summary()["level"] == "URGENT", s.summary()

def test_sudden_vision_loss_variants_escalate():
    # Sudden vision-loss wordings filed ROUTINE with a normal reading
    # (only "vision loss" / "cannot see" were covered). Escalate
    # URGENT, never diagnose; negated forms, mild blurriness and
    # long-standing blindness must not fire.
    for text in ("I suddenly lost vision in one eye",
                 "I went blind in one eye this morning",
                 "I can't see from my left eye",
                 "my vision went black for a minute",
                 "sudden blindness in the right eye",
                 "aankh se achanak dikhai band ho gaya hai",
                 "اچانک نظر بند ہو گئی ہے",
                 "دکھائی بند ہو گئی ہے"):
        assert "vision_loss" in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    for text in ("no sudden vision loss",
                 "I have not lost my vision",
                 "vision is not gone, just a little blurry",
                 "dikhai band nahi hua, nazar theek hai",
                 "اچانک نظر بند نہیں ہوئی",
                 "vision is a little blurry today",
                 "blind in one eye since childhood, no change",
                 "I can see fine with my glasses"):
        assert detect_red_flags(text) == [], text
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes taken")
    s.handle("I suddenly lost vision in one eye")
    assert s.state == "urgent" and s.summary()["level"] == "URGENT", s.summary()

def test_convulsion_wordings_escalate():
    # Convulsion wordings filed ROUTINE with a normal reading (only
    # "seizure" / "had a fit" / "dora para" were covered). Escalate
    # URGENT, never diagnose; negated forms, epilepsy-medicine history
    # and mild shivering/trembling must not fire.
    for text in ("he is convulsing",
                 "she had convulsions this morning",
                 "body is shaking uncontrollably",
                 "usko mirgi ka dora hai",
                 "usko jhatke aa rahe hain",
                 "مرگی کا دورہ پڑا ہے",
                 "جھٹکے آ رہے ہیں"):
        assert "seizure" in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    for text in ("no convulsions today",
                 "he is not convulsing",
                 "not shaking uncontrollably, just cold",
                 "mirgi ka dora nahi para",
                 "مرگی کا دورہ نہیں پڑا",
                 "mirgi ki dawai leta hoon, aaj theek hoon",
                 "mild shivering in the cold",
                 "haath kaanp raha hai thand se"):
        assert detect_red_flags(text) == [], text
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes taken")
    s.handle("he is convulsing")
    assert s.state == "urgent" and s.summary()["level"] == "URGENT", s.summary()

def test_blood_in_vomit_wordings_escalate():
    # "blood in my vomit" / coffee-ground vomit filed ROUTINE with a
    # normal reading (only "vomiting blood" was covered). Escalate
    # URGENT, never diagnose; negated forms and mild nausea / drinking
    # coffee must not fire.
    for text in ("there is blood in my vomit",
                 "bloody vomit this morning",
                 "I threw up blood",
                 "vomit looks like coffee grounds",
                 "coffee ground vomit",
                 "ulti mein khoon aa raha hai",
                 "الٹی میں خون آ رہا ہے"):
        assert "vomiting_blood" in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    for text in ("no blood in my vomit",
                 "no bloody vomit today",
                 "no coffee ground vomit",
                 "ulti mein khoon nahi hai",
                 "الٹی میں خون نہیں ہے",
                 "mild nausea, no vomiting",
                 "I drank coffee and feel fine"):
        assert detect_red_flags(text) == [], text
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes taken")
    s.handle("there is blood in my vomit")
    assert s.state == "urgent" and s.summary()["level"] == "URGENT", s.summary()

def test_cannot_walk_or_dislocated_joint_escalates():
    # Sudden inability to walk / bear weight and dislocated-joint
    # reports filed ROUTINE with a normal reading. Escalate URGENT,
    # never diagnose; negated forms and mild difficulty walking
    # must not fire.
    for text in ("I suddenly cannot walk",
                 "sudden inability to walk since morning",
                 "I cannot walk at all",
                 "I cannot bear weight on my leg",
                 "I can't put weight on my foot",
                 "my shoulder is dislocated",
                 "dislocated knee",
                 "main chal nahi sakta bilkul",
                 "kandha utar gaya hai",
                 "چل نہیں سکتا بالکل",
                 "کندھا اتر گیا ہے"):
        assert "cannot_walk_or_dislocated_joint" in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    for text in ("no dislocated shoulder",
                 "not unable to walk, just slow",
                 "I cannot walk fast today",
                 "mild difficulty walking after lunch",
                 "I can walk fine",
                 "kandha utar nahi gaya, dard hai",
                 "کندھا اتر نہیں گیا"):
        assert detect_red_flags(text) == [], text
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes taken")
    s.handle("I suddenly cannot walk")
    assert s.state == "urgent" and s.summary()["level"] == "URGENT", s.summary()

def test_locked_jaw_or_cannot_open_mouth_escalates():
    # Locked jaw / inability to open the mouth filed ROUTINE with a
    # normal reading. Escalate URGENT, never diagnose; negated forms
    # and a mild jaw ache / clicking jaw must not fire.
    for text in ("my jaw is locked",
                 "I have lockjaw since morning",
                 "I cannot open my mouth at all",
                 "unable to open my mouth",
                 "my mouth will not open",
                 "munh khul nahi raha hai",
                 "jabda band ho gaya hai",
                 "منہ کھل نہیں رہا ہے",
                 "جبڑا بند ہو گیا ہے"):
        assert "locked_jaw_or_cannot_open_mouth" in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    for text in ("no locked jaw, mouth opens fine",
                 "my jaw is not locked",
                 "not unable to open my mouth, just sore",
                 "mild jaw ache when chewing",
                 "jaw clicks sometimes but opens fine",
                 "jabda band nahi hua, munh khul raha hai",
                 "جبڑا بند نہیں ہوا"):
        assert detect_red_flags(text) == [], text
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes taken")
    s.handle("I cannot open my mouth at all")
    assert s.state == "urgent" and s.summary()["level"] == "URGENT", s.summary()

def test_painful_stuck_hernia_bulge_escalates():
    # A painful hernia bulge that cannot be pushed back filed ROUTINE
    # with a normal reading. Escalate URGENT, never diagnose; negated
    # forms and a painless bulge that goes back in must not fire.
    for text in ("my hernia bulge is painful and cannot be pushed back",
                 "painful hernia bulge since morning",
                 "I cannot push the hernia back in",
                 "the hernia will not go back in",
                 "hernia ka ubhar wapas nahi ja raha hai",
                 "hernia phans gaya hai",
                 "ہرنیا کا ابھار واپس نہیں جا رہا ہے",
                 "ہرنیا پھنس گیا ہے"):
        assert "painful_stuck_hernia_bulge" in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    for text in ("no painful hernia bulge, it goes back in",
                 "hernia bulge is not painful and goes back in",
                 "not a strangulated hernia, just checked",
                 "small painless hernia, doctor aware",
                 "hernia phans nahi gaya, wapas chala gaya",
                 "ہرنیا پھنس نہیں گیا"):
        assert detect_red_flags(text) == [], text
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes taken")
    s.handle("I cannot push the hernia back in")
    assert s.state == "urgent" and s.summary()["level"] == "URGENT", s.summary()


def test_prolonged_painful_erection_escalates():
    # A prolonged painful erection filed ROUTINE with a normal
    # reading. Escalate URGENT, never diagnose; negated forms and a
    # mild/occasional erection problem must not fire.
    for text in ("painful erection for five hours",
                 "my erection will not go down",
                 "prolonged erection since morning",
                 "I have priapism",
                 "dard wala erection hai",
                 "erection khatam nahi ho raha hai",
                 "دردناک سختی ہے",
                 "سختی ختم نہیں ہو رہی ہے"):
        assert "prolonged_painful_erection" in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    for text in ("no painful erection",
                 "erection is not painful",
                 "not a prolonged erection, doctor checked",
                 "mild erection problem sometimes",
                 "dard wala erection nahi hai",
                 "دردناک سختی نہیں ہے"):
        assert detect_red_flags(text) == [], text
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes taken")
    s.handle("painful erection for five hours")
    assert s.state == "urgent" and s.summary()["level"] == "URGENT", s.summary()


def test_swallowed_battery_magnet_or_sharp_object_escalates():
    # A swallowed button battery, magnet or sharp object filed
    # ROUTINE with a normal reading. Escalate URGENT, never
    # diagnose; negated forms and a missing-but-not-swallowed
    # battery must not fire.
    for text in ("my child swallowed a button battery",
                 "he swallowed a magnet",
                 "she swallowed a sharp object",
                 "bachay ne battery nigal li hai",
                 "bachay ne magnet nigal liya hai",
                 "بچے نے بیٹری نگل لی ہے",
                 "بچے نے مقناطیس نگل لیا ہے"):
        assert "swallowed_battery_magnet_or_sharp_object" in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    for text in ("he did not swallow a button battery",
                 "no button battery swallowed, we found it",
                 "the battery is missing but not swallowed",
                 "bachay ne battery nahi nigali",
                 "بچے نے بیٹری نہیں نگلی"):
        assert detect_red_flags(text) == [], text
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes taken")
    s.handle("my child swallowed a button battery")
    assert s.state == "urgent" and s.summary()["level"] == "URGENT", s.summary()


def test_amputated_or_crushed_limb_escalates():
    # An amputated/severed finger or limb, or a crush injury, filed
    # ROUTINE with a normal reading. Escalate URGENT, never
    # diagnose; negated forms and a small cut must not fire.
    for text in ("my finger was cut off",
                 "his thumb is amputated",
                 "severed finger",
                 "crush injury to my leg",
                 "my hand was crushed",
                 "ungli kat gayi hai",
                 "haath kuchla gaya hai",
                 "انگلی کٹ گئی ہے"):
        assert "amputated_or_crushed_limb" in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    for text in ("no severed finger",
                 "finger was not cut off",
                 "small cut on my finger",
                 "ungli kat nahi gayi",
                 "انگلی کٹ نہیں گئی"):
        assert detect_red_flags(text) == [], text
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes taken")
    s.handle("my finger was cut off")
    assert s.state == "urgent" and s.summary()["level"] == "URGENT", s.summary()


def test_rectal_bleeding_escalates():
    # Rectal bleeding filed ROUTINE with a normal reading (blood in
    # stool was covered, bleeding from the rectum/back passage was
    # not). Escalate URGENT, never diagnose; negated forms and sore
    # piles with no bleeding stated must not fire.
    for text in ("rectal bleeding since morning",
                 "bleeding from my rectum",
                 "bleeding from my back passage",
                 "pakhane ke raste khoon aa raha hai",
                 "bawaseer se khoon aa raha hai",
                 "مقعد سے خون آ رہا ہے",
                 "بواسیر سے خون آ رہا ہے"):
        assert "rectal_bleeding" in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    for text in ("no rectal bleeding",
                 "rectal bleeding nahi hai",
                 "bawaseer se khoon nahi aa raha",
                 "piles are a little sore, no bleeding",
                 "مقعد سے خون نہیں آ رہا"):
        assert detect_red_flags(text) == [], text
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes taken")
    s.handle("rectal bleeding since morning")
    assert s.state == "urgent" and s.summary()["level"] == "URGENT", s.summary()


def test_bone_through_skin_escalates():
    # Bone poking/protruding through the skin (open-fracture wording
    # without "fracture"/"sticking out") filed ROUTINE with a normal
    # reading. Escalate URGENT, never diagnose; negated forms and a
    # small scratch must not fire.
    for text in ("my bone is poking through the skin",
                 "bone protruding from my leg",
                 "bone through my skin",
                 "haddi bahir nikal aayi hai",
                 "haddi bahar aa gayi hai",
                 "ہڈی باہر نکل آئی ہے"):
        assert "suspected_fracture" in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    for text in ("no bone poking through the skin",
                 "haddi bahir nahi nikli",
                 "small scratch on my leg",
                 "ہڈی باہر نہیں نکلی ہے"):
        assert detect_red_flags(text) == [], text
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes taken")
    s.handle("my bone is poking through the skin")
    assert s.state == "urgent" and s.summary()["level"] == "URGENT", s.summary()


def test_bleeding_or_fluid_from_ear_escalates():
    # Bleeding or clear fluid from the ear filed ROUTINE with a
    # normal reading. Escalate URGENT, never diagnose; negated
    # forms and mild ear pain / wax must not fire.
    for text in ("blood is coming from my ear",
                 "bleeding from my ear",
                 "my ear is bleeding",
                 "clear fluid leaking from my ear",
                 "kaan se khoon aa raha hai",
                 "کان سے خون آ رہا ہے"):
        assert "bleeding_or_fluid_from_ear" in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    for text in ("no blood from my ear",
                 "my ear is not bleeding",
                 "mild ear pain and wax",
                 "kaan se khoon nahi aa raha",
                 "کان سے خون نہیں آ رہا"):
        assert detect_red_flags(text) == [], text
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes taken")
    s.handle("blood is coming from my ear")
    assert s.state == "urgent" and s.summary()["level"] == "URGENT", s.summary()


def test_purple_or_non_blanching_rash_escalates():
    # A purple / non-blanching rash filed ROUTINE with a normal
    # reading. Escalate URGENT, never diagnose; negated forms and
    # a mild or fading rash must not fire.
    for text in ("I have a purple rash",
                 "non-blanching rash on my legs",
                 "a rash that does not fade when pressed",
                 "petechial rash",
                 "jild par jamni daanay hain",
                 "جامنی دانے نکل آئے ہیں"):
        assert "purple_or_non_blanching_rash" in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    for text in ("no purple rash",
                 "mild rash on my arm",
                 "the rash fades when pressed",
                 "jamni daanay nahi hain",
                 "جامنی دانے نہیں ہیں"):
        assert detect_red_flags(text) == [], text
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes taken")
    s.handle("I have a purple rash")
    assert s.state == "urgent" and s.summary()["level"] == "URGENT", s.summary()


def test_severe_or_sudden_pelvic_pain_escalates():
    # Severe/sudden pelvic pain filed ROUTINE with a normal reading.
    # Escalate URGENT, never diagnose; negated forms and a mild
    # pelvic ache must not fire.
    for text in ("severe pelvic pain",
                 "sudden pelvic pain since morning",
                 "severe pain in my pelvis",
                 "zair-e-naaf mein shadeed dard hai",
                 "naaf ke neeche shadeed dard hai",
                 "زیر ناف شدید درد ہے"):
        assert "severe_or_sudden_pelvic_pain" in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    for text in ("no severe pelvic pain",
                 "mild pelvic ache",
                 "zair-e-naaf mein shadeed dard nahi hai",
                 "زیر ناف شدید درد نہیں ہے"):
        assert detect_red_flags(text) == [], text
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes taken")
    s.handle("severe pelvic pain")
    assert s.state == "urgent" and s.summary()["level"] == "URGENT", s.summary()


def test_heavy_vaginal_bleeding_escalates():
    # Heavy vaginal / period bleeding filed ROUTINE with a normal
    # reading. Escalate URGENT, never diagnose; negated forms and
    # light period bleeding must not fire.
    for text in ("heavy vaginal bleeding",
                 "severe vaginal bleeding since morning",
                 "heavy period bleeding",
                 "soaking a pad every hour",
                 "mahwari mein shadeed khoon aa raha hai",
                 "شدید ماہواری کا خون آ رہا ہے"):
        assert "heavy_vaginal_bleeding" in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    for text in ("no heavy vaginal bleeding",
                 "light period bleeding",
                 "mahwari mein shadeed khoon nahi aa raha",
                 "شدید ماہواری کا خون نہیں آ رہا"):
        assert detect_red_flags(text) == [], text
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes taken")
    s.handle("heavy vaginal bleeding")
    assert s.state == "urgent" and s.summary()["level"] == "URGENT", s.summary()


def test_gas_leak_or_carbon_monoxide_escalates():
    # A household gas leak / carbon-monoxide exposure filed ROUTINE
    # with a normal reading. Escalate URGENT, never diagnose;
    # negated forms and stomach gas must not fire.
    for text in ("I think there is a gas leak in the house",
                 "there is a strong gas smell in the kitchen",
                 "carbon monoxide poisoning",
                 "geyser se gas leak ho rahi hai",
                 "gas ki boo aa rahi hai",
                 "گیس لیک ہو رہی ہے"):
        assert "gas_leak_or_carbon_monoxide" in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    for text in ("no gas leak",
                 "mild gas in stomach",
                 "gas leak nahi hai",
                 "گیس لیک نہیں ہے"):
        assert detect_red_flags(text) == [], text
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes taken")
    s.handle("there is a gas leak in the house")
    assert s.state == "urgent" and s.summary()["level"] == "URGENT", s.summary()

def test_chemical_or_acid_burn_escalates():
    # A chemical/acid burn on the skin filed ROUTINE with a normal
    # reading. Escalate URGENT, never diagnose; negated forms and a
    # mild splash with no burn must not fire.
    for text in ("I have a chemical burn on my hand",
                 "acid fell on my skin",
                 "burned by acid on my arm",
                 "mere haath par tezab gir gaya hai",
                 "tezab se jal gaya hai",
                 "تیزاب گر گیا ہے"):
        assert "chemical_or_acid_burn" in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    for text in ("no chemical burn",
                 "mild chemical splash, no burn",
                 "tezab nahi gira",
                 "تیزاب نہیں گرا"):
        assert detect_red_flags(text) == [], text
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes taken")
    s.handle("I have a chemical burn on my hand")
    assert s.state == "urgent" and s.summary()["level"] == "URGENT", s.summary()


def test_lightning_strike_escalates():
    # A lightning strike filed ROUTINE with a normal reading.
    # Escalate URGENT, never diagnose; negated forms and weather
    # with no strike must not fire.
    for text in ("I was struck by lightning",
                 "lightning struck me in the field",
                 "mujh par bijli giri hai",
                 "aasmaani bijli giri hai",
                 "مجھ پر آسمانی بجلی گری ہے"):
        assert "lightning_strike" in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    for text in ("no lightning strike",
                 "thunder and lightning outside",
                 "bijli nahi giri",
                 "آسمانی بجلی نہیں گری"):
        assert detect_red_flags(text) == [], text
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes taken")
    s.handle("I was struck by lightning")
    assert s.state == "urgent" and s.summary()["level"] == "URGENT", s.summary()


def test_trapped_under_rubble_escalates():
    # A person trapped under rubble filed ROUTINE with a normal
    # reading. Escalate URGENT, never diagnose; negated forms and
    # feeling stuck in traffic must not fire.
    for text in ("I am trapped under rubble",
                 "he is pinned under the collapsed wall",
                 "the roof collapsed on him",
                 "malbe ke neeche phans gaya hoon",
                 "ملبے کے نیچے پھنس گیا ہوں"):
        assert "trapped_under_rubble_or_structure" in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    for text in ("I am not trapped under rubble",
                 "stuck in traffic, feeling trapped",
                 "malbe ke neeche phans nahi gaya",
                 "ملبے کے نیچے نہیں پھنسا"):
        assert detect_red_flags(text) == [], text
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes taken")
    s.handle("I am trapped under rubble")
    assert s.state == "urgent" and s.summary()["level"] == "URGENT", s.summary()


def test_severe_burn_separated_severity_escalates():
    # Severity separated from the verb filed ROUTINE: "burned my hand
    # badly" / "jal gaya hai shadeed" (contiguous forms already fired).
    # Escalate URGENT, never diagnose; negated and mild forms must not.
    for text in ("I burned my hand badly",
                 "he burnt his arm badly",
                 "I burned myself badly on the stove",
                 "the burn is severe",
                 "haath jal gaya hai shadeed"):
        assert "severe_burn" in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    for text in ("I have not burned my hand badly",
                 "burned my hand a little",
                 "mild burn from hot tea",
                 "haath halka sa jala hai"):
        assert detect_red_flags(text) == [], text
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes taken")
    s.handle("I burned my hand badly")
    assert s.state == "urgent" and s.summary()["level"] == "URGENT", s.summary()


def test_hypothermia_or_frostbite_escalates():
    # Hypothermia / frostbite filed ROUTINE with a normal reading.
    # Escalate URGENT, never diagnose; negated forms and merely
    # feeling cold must not fire.
    for text in ("I have hypothermia",
                 "frostbite on my fingers",
                 "my toes are frostbitten",
                 "shadeed thand se jism jam gaya hai",
                 "sardi se haath jam gaye hain",
                 "شدید سردی سے جسم جم گیا ہے"):
        assert "hypothermia_or_frostbite" in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    for text in ("no hypothermia",
                 "feeling cold today",
                 "thand lag rahi hai",
                 "jism jam nahi gaya",
                 "سردی سے نہیں جما"):
        assert detect_red_flags(text) == [], text
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes taken")
    s.handle("I have hypothermia")
    assert s.state == "urgent" and s.summary()["level"] == "URGENT", s.summary()


def test_severe_or_unstoppable_nosebleed_escalates():
    # A severe / unstoppable nosebleed filed ROUTINE with a normal
    # reading. Escalate URGENT, never diagnose; negated forms and a
    # small stopped nosebleed must not fire.
    for text in ("severe nosebleed that will not stop",
                 "my nosebleed won't stop",
                 "bleeding from my nose is not stopping",
                 "nosebleed for thirty minutes",
                 "naak se khoon band nahi ho raha",
                 "ناک سے خون بند نہیں ہو رہا"):
        assert "severe_or_unstoppable_nosebleed" in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    for text in ("no severe nosebleed",
                 "small nosebleed stopped quickly",
                 "mild nosebleed earlier",
                 "naak se khoon band ho gaya hai",
                 "ناک سے خون بند ہو گیا ہے"):
        assert detect_red_flags(text) == [], text
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes taken")
    s.handle("my nosebleed won't stop")
    assert s.state == "urgent" and s.summary()["level"] == "URGENT", s.summary()


def test_pale_blue_or_cold_limb_escalates():
    # A suddenly pale/blue/cold limb filed ROUTINE with a normal
    # reading. Escalate URGENT, never diagnose; negated forms and
    # merely cold hands/feet must not fire.
    for text in ("my foot turned blue",
                 "my leg turned pale and cold",
                 "my hand is pale and cold",
                 "paon neela ho gaya hai",
                 "haath safed aur thanda ho gaya hai",
                 "پاؤں نیلا ہو گیا ہے"):
        assert "pale_blue_or_cold_limb" in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    for text in ("my foot is not blue",
                 "cold feet in winter",
                 "my hands are cold",
                 "paon neela nahi hai",
                 "ہاتھ نیلا نہیں ہوا"):
        assert detect_red_flags(text) == [], text
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes taken")
    s.handle("my foot turned blue")
    assert s.state == "urgent" and s.summary()["level"] == "URGENT", s.summary()


def test_sudden_staggering_or_loss_of_coordination_escalates():
    # Sudden staggering / loss of coordination filed ROUTINE with a
    # normal reading. Escalate URGENT, never diagnose; negated forms
    # and a plain trip/stumble must not fire.
    for text in ("I am suddenly staggering and veering to one side",
                 "I cannot walk straight since this morning",
                 "sudden loss of coordination",
                 "achanak ladkhada raha hoon",
                 "seedha chal nahi sakta",
                 "اچانک لڑکھڑا رہا ہوں"):
        assert "sudden_staggering_or_loss_of_coordination" in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    for text in ("I am not suddenly staggering",
                 "no loss of coordination",
                 "I tripped on the step earlier",
                 "ladkhada nahi raha hoon",
                 "لڑکھڑا نہیں رہا ہوں"):
        assert detect_red_flags(text) == [], text
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes taken")
    s.handle("I am suddenly staggering")
    assert s.state == "urgent" and s.summary()["level"] == "URGENT", s.summary()


def test_sudden_double_vision_escalates():
    # Sudden double vision filed ROUTINE with a normal reading
    # unless exact "sudden double vision" wording was used.
    # Escalate URGENT, never diagnose; negated forms and merely
    # blurry glasses must not fire.
    for text in ("I suddenly see double",
                 "I am suddenly seeing double since morning",
                 "I started seeing double today",
                 "achanak do nazar aa raha hai",
                 "har cheez do nazar aa rahi hai",
                 "اچانک دو نظر آ رہا ہے"):
        assert "sudden_double_vision" in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    for text in ("I am not suddenly seeing double",
                 "no sudden double vision",
                 "my glasses are blurry today",
                 "do nazar nahi aa raha hai",
                 "دو نظر نہیں آ رہا ہے"):
        assert detect_red_flags(text) == [], text
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes taken")
    s.handle("I suddenly see double")
    assert s.state == "urgent" and s.summary()["level"] == "URGENT", s.summary()


def test_sudden_drooping_eyelid_or_cannot_close_eye_escalates():
    # A suddenly drooping eyelid / inability to close one eye filed
    # ROUTINE with a normal reading. Escalate URGENT, never diagnose;
    # negated forms and sleepy/long-standing droopy eyelids must not fire.
    for text in ("I suddenly have a drooping eyelid",
                 "my eyelid suddenly drooped this morning",
                 "I cannot close my eye properly",
                 "achanak meri palak gir gayi hai",
                 "meri aankh band nahi ho rahi hai",
                 "اچانک میری پلک گر گئی ہے"):
        assert "sudden_drooping_eyelid_or_cannot_close_eye" in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    for text in ("no drooping eyelid",
                 "my eyelids feel heavy and sleepy",
                 "droopy eyelids since childhood",
                 "palak giri nahi hai",
                 "پلک نہیں گری ہے"):
        assert detect_red_flags(text) == [], text
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes taken")
    s.handle("I suddenly have a drooping eyelid")
    assert s.state == "urgent" and s.summary()["level"] == "URGENT", s.summary()


def test_sudden_limb_cannot_lift_or_stopped_moving_escalates():
    # Sudden inability to lift a limb / a limb that stopped moving
    # filed ROUTINE with a normal reading. Escalate URGENT, never
    # diagnose; negated forms and not lifting heavy weights must
    # not fire.
    for text in ("I suddenly cannot lift my arm",
                 "my arm suddenly stopped moving",
                 "my hand suddenly stopped working",
                 "baazu utha nahi sakta hoon",
                 "mera baazu hilna band ho gaya hai",
                 "بازو اٹھا نہیں سکتا ہوں"):
        assert "sudden_limb_cannot_lift_or_stopped_moving" in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    for text in ("I am not suddenly unable to lift my arm",
                 "I cannot lift heavy weights",
                 "my arm has not stopped moving",
                 "baazu uthana mushkil nahi hai",
                 "بازو اٹھا سکتا ہوں"):
        assert detect_red_flags(text) == [], text
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes taken")
    s.handle("I suddenly cannot lift my arm")
    assert s.state == "urgent" and s.summary()["level"] == "URGENT", s.summary()


def test_sudden_cannot_smile_or_face_hangs_one_side_escalates():
    # Sudden inability to smile / face hanging on one side filed
    # ROUTINE with a normal reading. Escalate URGENT, never diagnose;
    # being able to smile normally must not fire.
    for text in ("I suddenly cannot smile",
                 "I cannot smile on one side",
                 "my smile is uneven since this morning",
                 "my mouth hangs on one side",
                 "achanak muskura nahi sakta hoon",
                 "mera munh aik taraf latak gaya hai",
                 "اچانک مسکرا نہیں سکتا ہوں"):
        assert "sudden_cannot_smile_or_face_hangs_one_side" in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    for text in ("I am not suddenly unable to smile",
                 "I can smile normally",
                 "muskura sakta hoon",
                 "مسکرا سکتا ہوں"):
        assert detect_red_flags(text) == [], text
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes taken")
    s.handle("I suddenly cannot smile")
    assert s.state == "urgent" and s.summary()["level"] == "URGENT", s.summary()


def test_sudden_cannot_grip_or_dropping_from_hand_escalates():
    # Sudden inability to grip / things dropping from one hand
    # filed ROUTINE with a normal reading. Escalate URGENT, never
    # diagnose; being able to grip normally must not fire.
    for text in ("I suddenly cannot grip anything with my right hand",
                 "things keep dropping from my hand since morning",
                 "I lost my grip suddenly",
                 "meri pakad achanak khatam ho gayi hai",
                 "mere haath se cheezein gir rahi hain",
                 "اچانک ہاتھ سے چیزیں گر رہی ہیں"):
        assert "sudden_cannot_grip_or_dropping_from_hand" in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    for text in ("I am not suddenly unable to grip",
                 "I can grip normally",
                 "meri pakad theek hai",
                 "ہاتھ سے چیزیں نہیں گر رہیں"):
        assert detect_red_flags(text) == [], text
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes taken")
    s.handle("I suddenly cannot grip anything")
    assert s.state == "urgent" and s.summary()["level"] == "URGENT", s.summary()


def test_sudden_leg_dragging_or_foot_drop_escalates():
    # Sudden leg/foot dragging or foot drop filed ROUTINE with a
    # normal reading. Escalate URGENT, never diagnose; negated
    # forms, shoes dragging, and long-standing foot drop must
    # not fire.
    for text in ("my leg is dragging since this morning",
                 "my foot is dragging when I walk",
                 "I am dragging my leg suddenly",
                 "I suddenly have a sudden foot drop",
                 "mera paon ghaseet raha hai chalte hue",
                 "tang ghaseet kar chal raha hoon achanak",
                 "اچانک میرا پاؤں گھسیٹ رہا ہے"):
        assert "sudden_leg_dragging_or_foot_drop" in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    for text in ("my leg is not dragging",
                 "I am not dragging my leg",
                 "my shoes drag on the floor",
                 "foot drop since childhood",
                 "paon ghaseet nahi raha hai",
                 "پاؤں نہیں گھسیٹ رہا ہے"):
        assert detect_red_flags(text) == [], text
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes taken")
    s.handle("my leg is dragging since this morning")
    assert s.state == "urgent" and s.summary()["level"] == "URGENT", s.summary()


def test_sudden_cannot_understand_speech_escalates():
    # Sudden difficulty understanding speech / words making no
    # sense filed ROUTINE with a normal reading. Escalate URGENT,
    # never diagnose; understanding normally and not understanding
    # a foreign language must not fire.
    for text in ("I suddenly cannot understand speech",
                 "I cannot understand what people are saying",
                 "my words make no sense suddenly",
                 "I am speaking gibberish since this morning",
                 "achanak baat samajh nahi aa rahi hai",
                 "logon ki baat samajh nahi aa rahi hai",
                 "اچانک بات سمجھ نہیں آ رہی ہے"):
        assert "sudden_cannot_understand_speech_or_words_no_sense" in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    for text in ("I can understand speech normally",
                 "I cannot understand English",
                 "baat samajh aa rahi hai",
                 "بات سمجھ آ رہی ہے"):
        assert detect_red_flags(text) == [], text
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes taken")
    s.handle("I suddenly cannot understand speech")
    assert s.state == "urgent" and s.summary()["level"] == "URGENT", s.summary()


def test_unequal_pupils_escalates():
    # Unequal pupils filed ROUTINE with a normal reading. Escalate
    # URGENT, never diagnose; equal pupils and negated forms must
    # not fire.
    for text in ("one pupil is bigger than the other",
                 "my pupils are unequal since this morning",
                 "pupils are different sizes suddenly",
                 "aik aankh ki putli bari hai doosri se",
                 "putliyan barabar nahi hain",
                 "ایک آنکھ کی پتلی بڑی ہے"):
        assert "unequal_pupils" in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    for text in ("pupils are equal",
                 "no unequal pupils",
                 "putliyan barabar hain",
                 "پتلیاں برابر ہیں"):
        assert detect_red_flags(text) == [], text
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes taken")
    s.handle("one pupil is bigger than the other")
    assert s.state == "urgent" and s.summary()["level"] == "URGENT", s.summary()


def test_curtain_or_shadow_over_vision_escalates():
    # Curtain/shadow over vision, sudden shower of floaters or
    # flashes of light in an eye filed ROUTINE with a normal
    # reading. Escalate URGENT, never diagnose; negated forms,
    # room curtains and long-standing mild floaters must not fire.
    for text in ("a curtain is coming down over my vision",
                 "there is a shadow over my vision in one eye",
                 "sudden shower of floaters in my right eye",
                 "sudden flashes of light in my left eye",
                 "aankh ke samne parda aa gaya hai",
                 "آنکھ کے سامنے پردہ آ گیا ہے"):
        assert "curtain_or_shadow_over_vision_or_sudden_floaters_flashes" in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    for text in ("no curtain over my vision",
                 "the curtains in my room are closed",
                 "mild floaters for years",
                 "aankh ke samne parda nahi hai",
                 "آنکھ کے سامنے پردہ نہیں ہے"):
        assert detect_red_flags(text) == [], text
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes taken")
    s.handle("a curtain is coming down over my vision")
    assert s.state == "urgent" and s.summary()["level"] == "URGENT", s.summary()


def test_deep_cut_or_wound_escalates():
    # A deep/gaping cut or wound filed ROUTINE with a normal
    # reading. Escalate URGENT, never diagnose; negated forms, a
    # small cut, and a price "deep cut" must not fire.
    for text in ("I have a deep cut on my hand",
                 "there is a deep wound on my leg",
                 "the cut is deep and gaping wound on my arm",
                 "gehra zakham lag gaya hai haath par",
                 "گہرا زخم لگ گیا ہے"):
        assert "deep_cut_or_wound" in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    for text in ("no deep cut",
                 "a small cut on my finger",
                 "a deep cut in medicine prices",
                 "gehra zakham nahi hai",
                 "گہرا زخم نہیں ہے"):
        assert detect_red_flags(text) == [], text
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes taken")
    s.handle("I have a deep cut on my hand")
    assert s.state == "urgent" and s.summary()["level"] == "URGENT", s.summary()


def test_fall_from_height_escalates():
    # A fall from a height filed ROUTINE with a normal reading.
    # Escalate URGENT, never diagnose; negated forms, a recovered
    # fall, and a near-fall must not fire.
    for text in ("I fell from the roof this morning",
                 "he fell off a ladder at work",
                 "she has fallen from a height",
                 "chat se gir gaya hoon aaj",
                 "oonchai se gir gayi hai woh",
                 "چھت سے گر گیا ہے"):
        assert "fall_from_height" in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    for text in ("I have not fallen from a height",
                 "I fell on the floor but got up fine",
                 "chat se gir nahi gaya, bach gaya",
                 "chat se girne wala tha lekin bach gaya",
                 "چھت سے گر نہیں گیا"):
        assert detect_red_flags(text) == [], text
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes taken")
    s.handle("I fell from the roof this morning")
    assert s.state == "urgent" and s.summary()["level"] == "URGENT", s.summary()


def test_swollen_face_lips_tongue_throat_escalates():
    # Swollen adjective forms filed ROUTINE with a normal reading
    # while the swelling verb forms escalated. Escalate URGENT,
    # never diagnose; negated forms and a mild rash must not fire.
    for text in ("my face is swollen since morning",
                 "my lips are swollen",
                 "my tongue is swollen",
                 "my throat is swollen",
                 "I have a swollen face",
                 "swollen lips and itching"):
        assert "severe_allergic_reaction" in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    for text in ("my face is not swollen",
                 "no swollen lips",
                 "my tongue is not swollen",
                 "a mild rash on my arm"):
        assert detect_red_flags(text) == [], text
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes taken")
    s.handle("my face is swollen since morning")
    assert s.state == "urgent" and s.summary()["level"] == "URGENT", s.summary()


def test_named_poison_or_pill_type_escalates():
    # Named substances / pill types filed ROUTINE with a normal
    # reading because the modifier broke the contiguous phrases
    # ("ate rat poison", "too many sleeping pills"). Escalate
    # URGENT, never give treatment advice; negated forms, a
    # prescribed sleeping pill, and cleaning with bleach must
    # not fire.
    for text in ("my child ate rat poison",
                 "he swallowed bleach",
                 "she drank kerosene",
                 "my child swallowed detergent",
                 "I took too many sleeping pills",
                 "she took too many painkillers",
                 "bachay ne bleach pi liya hai",
                 "us ne choohay maar dawa kha li hai",
                 "بچے نے بلیچ پی لیا ہے"):
        assert "poisoning_or_overdose" in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    for text in ("my child did not swallow bleach",
                 "I did not take too many sleeping pills",
                 "I have not taken rat poison",
                 "I took my sleeping pill as prescribed",
                 "I am cleaning the floor with bleach",
                 "rat poison is in the cupboard",
                 "bachay ne bleach nahi piya",
                 "food poisoning hai"):
        assert detect_red_flags(text) == [], text
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes taken")
    s.handle("my child ate rat poison")
    assert s.state == "urgent" and s.summary()["level"] == "URGENT", s.summary()


def test_no_urine_output_escalates():
    # No-urine-output forms filed ROUTINE with a normal reading
    # while "cannot pass urine" escalated. Escalate URGENT, never
    # diagnose; passing urine normally must not fire.
    for text in ("I have not passed urine since yesterday",
                 "she hasn't passed urine all day",
                 "no urine since yesterday",
                 "no urine for two days",
                 "I have stopped passing urine",
                 "my urine has stopped",
                 "I have not urinated since morning",
                 "peshab band ho gaya hai",
                 "kal se peshab nahi kiya",
                 "پیشاب بند ہو گیا ہے"):
        assert "cannot_urinate" in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    for text in ("I passed urine normally this morning",
                 "no problem passing urine",
                 "urine is normal",
                 "peshab band nahi hua, theek aa raha hai"):
        assert detect_red_flags(text) == [], text
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes taken")
    s.handle("I have not passed urine since yesterday")
    assert s.state == "urgent" and s.summary()["level"] == "URGENT", s.summary()


def test_bowel_obstruction_signs_escalate():
    # Bowel-obstruction signs filed ROUTINE with a normal reading.
    # Escalate URGENT, never diagnose; mild constipation, passing
    # stool normally and mild stomach gas must not fire.
    for text in ("I cannot pass stool since yesterday",
                 "he has not passed stool for three days",
                 "she is vomiting faeces",
                 "my abdomen is rigid",
                 "my stomach is swollen and hard",
                 "pakhana band ho gaya hai",
                 "pait phool gaya aur pakhana nahi ho raha",
                 "پاخانہ بند ہو گیا ہے"):
        assert "bowel_obstruction_signs" in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    for text in ("mild constipation today",
                 "I passed stool normally this morning",
                 "no difficulty passing stool",
                 "mild gas in stomach",
                 "pakhana band nahi hua, theek ho raha hai",
                 "my abdomen is not rigid"):
        assert detect_red_flags(text) == [], text
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes taken")
    s.handle("I cannot pass stool since yesterday")
    assert s.state == "urgent" and s.summary()["level"] == "URGENT", s.summary()


def test_black_tarry_stool_and_cola_urine_escalate():
    # Word-order, tarry-stool and cola/dark-brown urine forms filed
    # ROUTINE with a normal reading while "black stool" escalated;
    # coffee-ground vomit material forms likewise. Escalation only,
    # no diagnosis; normal brown stool / light-yellow urine and
    # negated forms must not fire.
    for text in ("my stool is black and tarry",
                 "I passed a tarry stool",
                 "black tarry stools since yesterday",
                 "my stool turned black",
                 "my urine is cola coloured",
                 "dark brown urine since morning",
                 "pakhana kala ho gaya hai",
                 "peshab ka rang gehra bhura ho gaya hai",
                 "پاخانہ کالا ہو گیا ہے"):
        assert "blood_in_urine_or_stool" in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    for text in ("I vomited coffee ground material",
                 "ulti mein coffee jaisa kala material aaya hai"):
        assert "vomiting_blood" in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    for text in ("stool is normal brown",
                 "my stool is dark brown",
                 "urine is light yellow",
                 "peshab halka peela hai",
                 "no tarry stool",
                 "my stool is not black",
                 "pakhana kala nahi hai",
                 "peshab gehra bhura nahi hai",
                 "I drank coffee this morning"):
        assert detect_red_flags(text) == [], text
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes taken")
    s.handle("my stool is black and tarry")
    assert s.state == "urgent" and s.summary()["level"] == "URGENT", s.summary()


def test_fruity_breath_or_deep_rapid_breathing_escalates():
    # Fruity/acetone breath or deep rapid breathing filed ROUTINE
    # with a normal reading. Escalate URGENT, never diagnose;
    # negated forms, eating fruit, a deep-breathing exercise and
    # breathing fast after a walk must not fire.
    for text in ("my breath smells fruity",
                 "fruity smelling breath since morning",
                 "acetone breath",
                 "breath smells like nail polish remover",
                 "deep rapid breathing",
                 "breathing deep and fast",
                 "saans gehra aur tez chal raha hai",
                 "munh se meethi boo aa rahi hai",
                 "سانس گہرا اور تیز چل رہا ہے"):
        assert "fruity_breath_or_deep_rapid_breathing" in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    for text in ("no fruity breath",
                 "my breath does not smell fruity",
                 "I ate fruit this morning",
                 "deep breathing exercise for relaxation",
                 "breathing fast after walking",
                 "saans gehra aur tez nahi hai",
                 "munh se meethi boo nahi aa rahi"):
        assert detect_red_flags(text) == [], text
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes taken")
    s.handle("my breath smells fruity")
    assert s.state == "urgent" and s.summary()["level"] == "URGENT", s.summary()


def test_throat_closing_or_cannot_swallow_saliva_escalates():
    # Throat-closing / cannot-swallow-saliva forms filed ROUTINE
    # with a normal reading. Escalate URGENT, never diagnose;
    # negated forms and mild/occasional difficulty must not fire.
    for text in ("severe difficulty swallowing since morning",
                 "sudden difficulty swallowing",
                 "difficulty swallowing saliva",
                 "my throat feels like it is closing",
                 "it feels like my throat is closing",
                 "drooling and unable to swallow",
                 "gala band ho gaya hai",
                 "laar nigal nahi pa raha hoon",
                 "thook nigal nahi pa rahi"):
        assert "throat_closing_or_cannot_swallow_saliva" in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    for text in ("no severe difficulty swallowing",
                 "mild difficulty swallowing tablets sometimes",
                 "my throat does not feel like it is closing",
                 "gala band nahi hua",
                 "laar nigal sakta hoon",
                 "mild sore throat"):
        assert detect_red_flags(text) == [], text
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes taken")
    s.handle("gala band ho gaya hai")
    assert s.state == "urgent" and s.summary()["level"] == "URGENT", s.summary()


def test_deformed_limb_escalates():
    # A deformed limb / limb bent at an odd angle filed ROUTINE
    # with a normal reading. Escalate URGENT, never diagnose;
    # negated forms and normal bending must not fire.
    for text in ("my arm is bent at an odd angle after the fall",
                 "her leg is bent at a strange angle",
                 "my wrist looks deformed",
                 "his ankle is deformed",
                 "my finger is bent the wrong way",
                 "haddi tedhi ho gayi hai",
                 "bazu tedha ho gaya hai",
                 "ٹانگ ٹیڑھی ہو گئی ہے"):
        assert "suspected_fracture" in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    for text in ("my arm is not deformed",
                 "no limb is deformed",
                 "haddi tedhi nahi hui",
                 "I bent my arm to lift the bag",
                 "my leg is straight and normal",
                 "mild finger stiffness, finger is straight"):
        assert detect_red_flags(text) == [], text
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes taken")
    s.handle("my arm is bent at an odd angle after the fall")
    assert s.state == "urgent" and s.summary()["level"] == "URGENT", s.summary()


def test_very_high_blood_sugar_escalates():
    # A very-high-blood-sugar report filed ROUTINE with a normal
    # reading. Escalate URGENT, never diagnose; negated forms and
    # a mildly raised sugar must not fire.
    for text in ("my blood sugar is very high",
                 "very high blood sugar since morning",
                 "blood sugar is dangerously high",
                 "sugar is very high today",
                 "sugar bohat zyada hai",
                 "hyperglycemia",
                 "شوگر بہت زیادہ ہے"):
        assert "very_high_blood_sugar" in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    for text in ("blood sugar is not very high",
                 "no very high blood sugar",
                 "sugar bohat zyada nahi hai",
                 "blood sugar is a bit high",
                 "sugar slightly high today",
                 "blood sugar is high but normal for me"):
        assert detect_red_flags(text) == [], text
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes taken")
    s.handle("sugar bohat zyada hai")
    assert s.state == "urgent" and s.summary()["level"] == "URGENT", s.summary()


def test_eye_swollen_shut_escalates():
    # Eye swollen shut / severe eye swelling filed ROUTINE with a
    # normal reading. Escalate URGENT, never diagnose; negated
    # forms and mild puffiness must not fire.
    for text in ("my eye is swollen shut since morning",
                 "both eyes are swollen shut",
                 "my eyelid is swollen shut",
                 "severe eye swelling",
                 "severe swelling around my eye",
                 "aankh sooj kar band ho gayi hai",
                 "آنکھ سوج کر بند ہو گئی ہے"):
        assert "severe_eye_pain_or_chemical_in_eye" in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    for text in ("my eye is not swollen shut",
                 "no severe eye swelling",
                 "aankh sooj kar band nahi hui",
                 "slight eye swelling after crying",
                 "mild puffy eyelid in the morning",
                 "aankh halki sooji hui hai"):
        assert detect_red_flags(text) == [], text
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes taken")
    s.handle("my eye is swollen shut since morning")
    assert s.state == "urgent" and s.summary()["level"] == "URGENT", s.summary()


def test_wrong_medicine_or_accidental_double_dose_escalates():
    # Wrong-medicine / accidental double-dose forms filed ROUTINE
    # with a normal reading. Escalate URGENT, never advise on dose;
    # negated forms and two tablets as prescribed must not fire.
    for text in ("I took the wrong medicine this morning",
                 "I accidentally took two tablets",
                 "took two pills by mistake",
                 "ghalat dawa le li hai",
                 "maine dawa double le li hai",
                 "ghalti se do goliyan le li hain",
                 "غلط دوائی لے لی ہے"):
        assert "poisoning_or_overdose" in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    for text in ("I did not take the wrong medicine",
                 "ghalat dawa nahi li",
                 "dawa double nahi li",
                 "I took two tablets as prescribed",
                 "doctor ne do goliyan di hain",
                 "I took my medicine on time"):
        assert detect_red_flags(text) == [], text
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes taken")
    s.handle("ghalat dawa le li hai")
    assert s.state == "urgent" and s.summary()["level"] == "URGENT", s.summary()


def test_swallowed_coin_escalates():
    # A swallowed coin filed ROUTINE with a normal reading.
    # Escalate URGENT, never diagnose; negated forms and a
    # missing-but-not-swallowed coin must not fire.
    for text in ("my child swallowed a coin",
                 "he swallowed coin at school",
                 "a coin swallowed by my daughter",
                 "bachay ne sikka nigal liya hai",
                 "بچے نے سکہ نگل لیا ہے"):
        assert "swallowed_battery_magnet_or_sharp_object" in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    for text in ("my child did not swallow a coin",
                 "no coin swallowed, we found it on the floor",
                 "the coin is missing but not swallowed",
                 "bachay ne sikka nahi nigala",
                 "my child is playing with coins"):
        assert detect_red_flags(text) == [], text
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes taken")
    s.handle("bachay ne sikka nigal liya hai")
    assert s.state == "urgent" and s.summary()["level"] == "URGENT", s.summary()


def test_sudden_memory_loss_escalates():
    # Sudden memory loss filed ROUTINE with a normal reading.
    # Escalate URGENT, never diagnose; negated forms and ordinary
    # forgetfulness must not fire.
    for text in ("sudden memory loss since this morning",
                 "I suddenly cannot remember anything",
                 "he suddenly lost his memory",
                 "she suddenly doesn't remember anything",
                 "achanak kuch yaad nahi aa raha",
                 "achanak sab bhool gaya hai",
                 "اچانک کچھ یاد نہیں آ رہا"):
        assert "sudden_memory_loss" in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    for text in ("no sudden memory loss",
                 "mild forgetfulness sometimes",
                 "I forgot my medicine yesterday",
                 "I sometimes forget names",
                 "yaad nahi aa raha dawa li thi ya nahi"):
        assert detect_red_flags(text) == [], text
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes taken")
    s.handle("achanak kuch yaad nahi aa raha")
    assert s.state == "urgent" and s.summary()["level"] == "URGENT", s.summary()


def test_infant_not_feeding_escalates():
    # A newborn/infant not feeding or lethargic filed ROUTINE with a
    # normal reading. Escalate URGENT, never diagnose; a baby feeding
    # well and negated forms must not fire.
    for text in ("my newborn baby is not feeding at all",
                 "the baby has stopped feeding since morning",
                 "infant is lethargic and not feeding",
                 "bacha doodh nahi pee raha aur sust hai",
                 "بچہ دودھ نہیں پی رہا"):
        assert "infant_not_feeding_or_lethargic" in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    for text in ("baby fed well and is sleeping normally",
                 "no problem feeding the baby",
                 "baby is not refusing to feed",
                 "baby is feeding well today"):
        assert detect_red_flags(text) == [], text
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes taken")
    s.handle("bacha doodh nahi pee raha hai")
    assert s.state == "urgent" and s.summary()["level"] == "URGENT", s.summary()


def test_uncontrolled_shaking_escalates():
    # Uncontrolled / whole-body shaking filed ROUTINE with a normal
    # reading. Escalate URGENT, never diagnose; slight tremor,
    # shivering from cold and negated forms must not fire.
    for text in ("uncontrolled shaking since an hour",
                 "I cannot stop shaking",
                 "my whole body is shaking",
                 "he is trembling uncontrollably",
                 "shadeed kapkapi ho rahi hai",
                 "kaanpna ruk nahi raha",
                 "جسم کانپ رہا ہے رک نہیں رہا"):
        assert "uncontrolled_shaking" in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    for text in ("no uncontrolled shaking",
                 "slight shaking in my hands sometimes",
                 "shivering a little from the cold",
                 "my hands shake when I am nervous",
                 "kapkapi nahi hai, bas thand lag rahi hai"):
        assert detect_red_flags(text) == [], text
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes taken")
    s.handle("kaanpna ruk nahi raha")
    assert s.state == "urgent" and s.summary()["level"] == "URGENT", s.summary()


def test_eye_foreign_body_or_struck_eye_escalates():
    # A stuck eye foreign body / eye struck by an object filed ROUTINE
    # with a normal reading. Escalate URGENT, never diagnose; ordinary
    # dust that clears and negated forms must not fire.
    for text in ("something is stuck in my eye and I cannot remove it",
                 "there is a foreign body in my eye",
                 "metal in my eye since the grinding work",
                 "my eye was hit by a metal object",
                 "something hit my eye hard",
                 "aankh mein kuch phans gaya hai",
                 "آنکھ میں کچھ پھنس گیا ہے"):
        assert "severe_eye_pain_or_chemical_in_eye" in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    for text in ("a little dust in my eye, it cleared after blinking",
                 "nothing is stuck in my eye now",
                 "my eye is a bit dry today",
                 "aankh mein kuch nahi phansa, bas khushki hai"):
        assert detect_red_flags(text) == [], text
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes taken")
    s.handle("aankh mein kuch phans gaya hai")
    assert s.state == "urgent" and s.summary()["level"] == "URGENT", s.summary()


def test_crush_injury_escalates():
    # A crush injury to a hand/foot/limb filed ROUTINE with a normal
    # reading. Escalate URGENT, never diagnose; negated forms,
    # feeling emotionally crushed and crushed ice must not fire.
    for text in ("my hand is crushed in the machine",
                 "he crushed his foot under the wheel",
                 "crush injury to the leg",
                 "haath kuchla gaya hai machine mein",
                 "tang kuchli gayi hai",
                 "ہاتھ کچلا گیا ہے"):
        assert "crush_injury" in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    for text in ("no crush injury, just a small bruise",
                 "my hand is not crushed, only sore",
                 "I feel crushed by the bad news",
                 "crushed ice in my drink",
                 "haath kuchla nahi gaya, bas chot lagi hai"):
        assert detect_red_flags(text) == [], text
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes taken")
    s.handle("haath kuchla gaya hai")
    assert s.state == "urgent" and s.summary()["level"] == "URGENT", s.summary()


def test_limb_trapped_in_machine_escalates():
    # A limb trapped/caught in a machine filed ROUTINE with a normal
    # reading. Escalate URGENT, never diagnose; feeling trapped,
    # trapped in traffic and negated forms must not fire.
    for text in ("my arm is trapped in the machine",
                 "his hand caught in the machine at work",
                 "I cannot free my hand from the machine",
                 "her finger trapped in the machine",
                 "haath machine mein phans gaya hai",
                 "ungli machine mein phans gayi hai",
                 "ہاتھ مشین میں پھنس گیا ہے"):
        assert "limb_trapped_in_machine" in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    for text in ("I feel trapped in this job",
                 "we were trapped in traffic for an hour",
                 "my hand is not trapped in the machine, it is free now",
                 "haath machine mein nahi phansa, bas chot lagi hai"):
        assert detect_red_flags(text) == [], text
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes taken")
    s.handle("haath machine mein phans gaya hai")
    assert s.state == "urgent" and s.summary()["level"] == "URGENT", s.summary()


def test_knocked_out_tooth_escalates():
    # A tooth knocked out by trauma filed ROUTINE with a normal
    # reading. Escalate URGENT, never diagnose; mild toothache, a
    # child's loose tooth, a lost filling and negated forms must
    # not fire.
    for text in ("my tooth was knocked out in the fall",
                 "he knocked his tooth out playing cricket",
                 "two teeth knocked out in the accident",
                 "girne se daant nikal gaya hai",
                 "chot se daant nikal gaya hai",
                 "چوٹ سے دانت نکل گیا ہے"):
        assert "knocked_out_tooth" in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    for text in ("mild toothache since yesterday",
                 "my child's loose tooth is wobbly",
                 "a filling came out of my tooth",
                 "my tooth was not knocked out, just sore",
                 "daant nahi nikla, bas dard hai"):
        assert detect_red_flags(text) == [], text
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes taken")
    s.handle("girne se daant nikal gaya hai")
    assert s.state == "urgent" and s.summary()["level"] == "URGENT", s.summary()


def test_suspected_spinal_injury_escalates():
    # A suspected spinal injury filed ROUTINE with a normal reading.
    # Escalate URGENT, never diagnose; a sore back, mild neck pain
    # and negated forms must not fire.
    for text in ("my neck is broken after the fall",
                 "he has a spinal injury from the accident",
                 "she cannot feel her legs after falling",
                 "gardan toot gayi hai girne se",
                 "reedh ki haddi toot gayi hai",
                 "گردن ٹوٹ گئی ہے"):
        assert "suspected_spinal_injury" in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    for text in ("my back is sore from work",
                 "mild neck pain since yesterday",
                 "no broken neck, just a bruise",
                 "gardan tooti nahi hai, bas dard hai"):
        assert detect_red_flags(text) == [], text
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes taken")
    s.handle("gardan toot gayi hai girne se")
    assert s.state == "urgent" and s.summary()["level"] == "URGENT", s.summary()


def test_smoke_inhalation_or_trapped_in_fire_escalates():
    # Smoke inhalation / trapped in a fire filed ROUTINE with a
    # normal reading. Escalate URGENT, never diagnose; cooking
    # smoke, a smoke smell and negated forms must not fire.
    for text in ("he is trapped in a burning house",
                 "I inhaled a lot of smoke from the fire",
                 "she breathed in smoke in the house fire",
                 "dhuwan saans mein chala gaya hai aag se",
                 "ghar mein aag lag gayi hai",
                 "دھواں سانس میں چلا گیا ہے"):
        assert "smoke_inhalation_or_trapped_in_fire" in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    for text in ("I smell smoke from cooking",
                 "a little smoke from the stove",
                 "no smoke inhalation, just cooking",
                 "I did not inhale smoke",
                 "dhuwan saans mein nahi gaya"):
        assert detect_red_flags(text) == [], text
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes taken")
    s.handle("dhuwan saans mein chala gaya hai aag se")
    assert s.state == "urgent" and s.summary()["level"] == "URGENT", s.summary()


def test_trapped_or_swept_away_by_flood_escalates():
    # Trapped in / swept away by flood water filed ROUTINE with a
    # normal reading. Escalate URGENT, never diagnose; flood water
    # in the street and negated forms must not fire.
    for text in ("she is trapped in flood water",
                 "he was swept away by flood water",
                 "we are trapped in rising water",
                 "selaab mein phans gaya hai",
                 "selaab ke paani mein phans gaye hain",
                 "سیلاب میں پھنس گیا ہے"):
        assert "trapped_or_swept_away_by_flood" in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    for text in ("flood water is standing in the street",
                 "paani gali mein khara hai",
                 "he is not trapped in flood water",
                 "selaab mein nahi phansa, ghar par hai"):
        assert detect_red_flags(text) == [], text
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes taken")
    s.handle("selaab mein phans gaya hai")
    assert s.state == "urgent" and s.summary()["level"] == "URGENT", s.summary()


def test_buried_under_rubble_or_trapped_in_burning_building_escalates():
    # "Buried under rubble" / "trapped in burning building" (no
    # article) filed ROUTINE with a normal reading, although
    # "trapped under" and "trapped in a burning" were covered.
    # Escalate URGENT, never diagnose; negated forms and escaping
    # safely must not fire.
    for text, flag in (
            ("he is buried under rubble", "trapped_under_rubble_or_structure"),
            ("she is trapped in a collapsed building",
             "trapped_under_rubble_or_structure"),
            ("malbay talay phans gaya hai",
             "trapped_under_rubble_or_structure"),
            ("ملبے تلے پھنس گیا ہے", "trapped_under_rubble_or_structure"),
            ("trapped in burning building",
             "smoke_inhalation_or_trapped_in_fire"),
            ("he is stuck in fire", "smoke_inhalation_or_trapped_in_fire")):
        assert flag in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    for text in ("he is not buried under rubble",
                 "no one is trapped in fire",
                 "he escaped the burning house safely",
                 "malbe ke neeche nahi phansa, bahar hai"):
        assert detect_red_flags(text) == [], text
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes taken")
    s.handle("he is buried under rubble")
    assert s.state == "urgent" and s.summary()["level"] == "URGENT", s.summary()


def test_hit_or_run_over_by_vehicle_escalates():
    # Hit / run over / crushed by a vehicle filed ROUTINE with a
    # normal reading. Escalate URGENT, never diagnose; a dented
    # car, a minor parking bump and negated forms must not fire.
    for text in ("he was run over by a car",
                 "she was hit by a motorcycle",
                 "he is crushed under a tractor",
                 "gaari ne takkar maar di hai",
                 "gaari ke neeche aa gaya hai",
                 "گاڑی نے ٹکر مار دی ہے"):
        assert "hit_or_run_over_by_vehicle" in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    for text in ("my car got dented in the parking lot",
                 "a minor parking bump, no one was hurt",
                 "he was not hit by a car",
                 "gaari ne takkar nahi mari, woh theek hai"):
        assert detect_red_flags(text) == [], text
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes taken")
    s.handle("he was run over by a car")
    assert s.state == "urgent" and s.summary()["level"] == "URGENT", s.summary()


def test_crushing_or_heavy_chest_phrasing_escalates():
    # Crushing / heavy-weight chest phrasings filed ROUTINE with a
    # normal reading, although "chest pressure/heaviness" was covered.
    # Escalate URGENT, never diagnose; negated forms and lifting a
    # weight at the gym must not fire.
    for text in ("my chest feels crushed",
                 "it feels like an elephant sitting on my chest",
                 "there is a heavy weight on my chest",
                 "my chest feels heavy",
                 "seene par bojh hai",
                 "سینے پر بوجھ ہے"):
        assert "chest_pain" in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    for text in ("no weight on my chest",
                 "seene par bojh nahi hai",
                 "I lifted a heavy weight at the gym"):
        assert detect_red_flags(text) == [], text
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes taken")
    s.handle("my chest feels crushed")
    assert s.state == "urgent" and s.summary()["level"] == "URGENT", s.summary()


def test_spurting_or_spraying_bleeding_escalates():
    # Spurting/spraying/gushing bleeding filed ROUTINE with a normal
    # reading, although heavy/not-stopping bleeding was covered.
    # Escalate URGENT, never diagnose; spraying water and negated
    # forms must not fire.
    for text in ("my wound is spurting blood",
                 "blood is spraying from the cut",
                 "arterial bleeding from his leg",
                 "blood is gushing out of the wound",
                 "khoon phawware ki tarah nikal raha hai",
                 "خون فوارے کی طرح نکل رہا ہے"):
        assert "severe_bleeding" in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    for text in ("water is spraying from the pipe",
                 "no spurting blood, just a small cut",
                 "khoon phawware ki tarah nahi nikal raha"):
        assert detect_red_flags(text) == [], text
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes taken")
    s.handle("blood is spraying from the cut")
    assert s.state == "urgent" and s.summary()["level"] == "URGENT", s.summary()


def test_severed_limb_and_impaled_object_escalate():
    # Reversed severed limb ("her hand was severed") and an impaled /
    # stuck object filed ROUTINE with a normal reading, although
    # "severed hand" and stab/gunshot wounds were covered.
    # Escalate URGENT, never diagnose; a nail in a tyre, a splinter
    # or thorn, and negated forms must not fire.
    for text, flag in (("her hand was severed",
                        "amputated_or_crushed_limb"),
                       ("his leg was severed in the machine",
                        "amputated_or_crushed_limb"),
                       ("a metal rod is impaled in his leg",
                        "penetrating_wound"),
                       ("a knife is stuck in his chest",
                        "penetrating_wound"),
                       ("glass is stuck in my foot",
                        "penetrating_wound"),
                       ("sariya ghus gaya hai tang mein",
                        "penetrating_wound"),
                       ("چاقو گھس گیا ہے", "penetrating_wound")):
        assert flag in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    for text in ("his hand was not severed, just a small cut",
                 "a nail is stuck in the tyre",
                 "a splinter is stuck in my finger",
                 "a thorn is stuck in my foot",
                 "no knife stuck in his leg",
                 "sariya nahi ghusa, sirf kharash hai"):
        assert detect_red_flags(text) == [], text
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes taken")
    s.handle("a knife is stuck in his chest")
    assert s.state == "urgent" and s.summary()["level"] == "URGENT", s.summary()


def test_zeher_daura_transliteration_variants_escalate():
    # Common Roman Urdu transliterations filed ROUTINE with a normal
    # reading: "zeher" (poison, only "zehar" was covered) and "daura"
    # (seizure fit, only "dora" was covered). Escalation only, no
    # diagnosis; negated forms and bare/metaphorical uses must not fire.
    for text, flag in (("zeher kha liya hai", "poisoning_or_overdose"),
                       ("us ne zeher khaya hai", "poisoning_or_overdose"),
                       ("zeher pi liya hai", "poisoning_or_overdose"),
                       ("mirgi ka daura para hai", "seizure"),
                       ("daura para hai", "seizure"),
                       ("mirgi ka daura aa gaya", "seizure")):
        assert flag in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    for text in ("zeher nahi khaya, theek hai",
                 "ye khana zeher lag raha hai",
                 "mirgi ka daura nahi para",
                 "daura nahi para, sirf kamzori hai"):
        assert detect_red_flags(text) == [], text
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes taken")
    s.handle("zeher kha liya hai")
    assert s.state == "urgent" and s.summary()["level"] == "URGENT", s.summary()


def test_roman_urdu_emergency_variants_escalate():
    # Common Roman Urdu emergency wordings filed ROUTINE with a normal
    # reading: lakwa (paralysis), khudkashi / apni jaan lena (self-harm),
    # gala/dam ghut raha (suffocating), nabz nahi mil rahi / dharkan ruk
    # gayi (no pulse), achanak andha (sudden blindness), and clothes/body
    # on fire. Escalation only, no diagnosis; negated forms, burnt food
    # and blindness since childhood must not fire.
    for text, flag in (("lakwa mar gaya hai", "stroke_or_paralysis"),
                       ("khudkashi karna chahta hai", "self_harm_risk"),
                       ("apni jaan lena chahta hoon", "self_harm_risk"),
                       ("gala ghut raha hai", "choking"),
                       ("dam ghut raha hai", "choking"),
                       ("nabz nahi mil rahi", "not_breathing_or_no_pulse"),
                       ("dil ki dharkan ruk gayi hai",
                        "not_breathing_or_no_pulse"),
                       ("achanak andha ho gaya hai", "vision_loss"),
                       ("jism par aag lag gayi hai", "severe_burn"),
                       ("kapron mein aag lag gayi hai", "severe_burn"),
                       ("اچانک اندھا ہو گیا ہے", "vision_loss"),
                       ("گلا گھٹ رہا ہے", "choking")):
        assert flag in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    for text in ("lakwa nahi hua, theek hai",
                 "apni jaan nahi lena chahta",
                 "khudkashi nahi karna chahta",
                 "gala ghut nahi raha",
                 "nabz mil rahi hai",
                 "dharkan nahi ruki, chal rahi hai",
                 "achanak andha nahi hua",
                 "jism par aag nahi lagi",
                 "khana jal gaya hai",
                 "bachpan se andha hai"):
        assert detect_red_flags(text) == [], text
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes taken")
    s.handle("gala ghut raha hai")
    assert s.state == "urgent" and s.summary()["level"] == "URGENT", s.summary()


def test_numeric_high_fever_escalates():
    # A numeric high temperature filed ROUTINE with a normal reading
    # (only "high fever" / "tez bukhar" words were covered).
    # Escalation only, no diagnosis; a mild fever, a room temperature
    # and negated forms must not fire.
    for text in ("fever 105 degrees", "temperature 104",
                 "bukhar 104 hai", "fever is 103.5",
                 "temperature 39.5 celsius", "39.5 degree bukhar hai",
                 "104 degree fever hai", "بخار 104 ہے"):
        assert "high_fever" in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    for text in ("fever 100", "temperature 98.6", "fever 102 hai",
                 "temperature 38 celsius", "room temperature is 104",
                 "fever is not 104, it is 100",
                 "bukhar 104 nahi hai, 100 hai",
                 "no fever, temperature 98"):
        assert detect_red_flags(text) == [], text
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes taken")
    s.handle("temperature 104 hai")
    assert s.state == "urgent" and s.summary()["level"] == "URGENT", s.summary()


def test_numeric_low_oxygen_escalates():
    # A numeric low oxygen saturation filed ROUTINE with a normal
    # reading (no oxygen wording was covered). Escalation only, no
    # diagnosis; a normal saturation, an oxygen flow rate and negated
    # forms must not fire.
    for text in ("oxygen 88", "oxygen level is 85 percent",
                 "SpO2 89", "spo2 is 82%", "saturation 88 hai",
                 "oxygen saturation 87 hai",
                 "آکسیجن 88 ہے"):
        assert "low_oxygen_saturation" in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    for text in ("oxygen 98", "SpO2 95 percent", "saturation 92 hai",
                 "oxygen 2 litres per minute",
                 "oxygen is not 88, it is 98",
                 "oxygen 88 nahi hai, 98 hai",
                 "no oxygen problem, saturation 97"):
        assert detect_red_flags(text) == [], text
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes taken")
    s.handle("oxygen 88 hai")
    assert s.state == "urgent" and s.summary()["level"] == "URGENT", s.summary()


def test_numeric_extreme_blood_sugar_escalates():
    # A numeric extreme blood sugar filed ROUTINE with a normal
    # reading (only low/very-high wording was covered). Escalation
    # only, no diagnosis; a normal/raised reading, table sugar and
    # negated forms must not fire.
    for text, flag in (("sugar 40", "low_blood_sugar"),
                       ("glucose is 45 mg/dl", "low_blood_sugar"),
                       ("blood sugar 65 hai", "low_blood_sugar"),
                       ("40 sugar hai", "low_blood_sugar"),
                       ("glucose 3.5 mmol/l", "low_blood_sugar"),
                       ("شوگر 40 ہے", "low_blood_sugar"),
                       ("sugar 450 hai", "very_high_blood_sugar"),
                       ("blood sugar 500", "very_high_blood_sugar"),
                       ("glucose 25 mmol/l", "very_high_blood_sugar")):
        assert flag in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    for text in ("sugar 120", "sugar 180 hai", "blood sugar 250",
                 "glucose 5.5 mmol/l", "sugar 2 spoons in tea",
                 "sugar 500 grams", "sugar is not 40, it is 120",
                 "sugar 40 nahi hai, 120 hai",
                 "no sugar problem, sugar 110"):
        assert detect_red_flags(text) == [], text
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes taken")
    s.handle("sugar 40 hai")
    assert s.state == "urgent" and s.summary()["level"] == "URGENT", s.summary()


def test_numeric_extreme_pulse_escalates():
    # A numeric extreme pulse stated as a symptom filed ROUTINE with
    # a normal reading (only racing/irregular wording was covered).
    # Escalation only, no diagnosis; a normal/raised reading, an
    # exercise target and negated forms must not fire.
    for text, flag in (("pulse 180", "extreme_fast_pulse"),
                       ("heart rate is 170", "extreme_fast_pulse"),
                       ("nabz 160 hai", "extreme_fast_pulse"),
                       ("180 pulse hai", "extreme_fast_pulse"),
                       ("نبض 165 ہے", "extreme_fast_pulse"),
                       ("heart rate 35", "extreme_slow_pulse"),
                       ("pulse is 38 bpm", "extreme_slow_pulse"),
                       ("nabz 40 hai", "extreme_slow_pulse")):
        assert flag in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    for text in ("pulse 72", "heart rate 80", "pulse 130",
                 "heart rate 45", "target heart rate 160",
                 "pulse is not 180, it is 72",
                 "pulse 180 nahi hai, 72 hai",
                 "pulse normal hai, pulse 76"):
        assert detect_red_flags(text) == [], text
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes taken")
    s.handle("nabz 160 hai")
    assert s.state == "urgent" and s.summary()["level"] == "URGENT", s.summary()


def test_numeric_extreme_respiratory_rate_escalates():
    # A numeric extreme respiratory rate stated as a symptom filed
    # ROUTINE with a normal reading (only difficulty-breathing
    # wording was covered). Escalation only, no diagnosis; a
    # normal/raised reading, an exercise target and negated forms
    # must not fire.
    for text, flag in (("respiratory rate 35", "extreme_fast_breathing_rate"),
                       ("breathing rate is 32", "extreme_fast_breathing_rate"),
                       ("35 breaths per minute", "extreme_fast_breathing_rate"),
                       ("breathing 34 times a minute", "extreme_fast_breathing_rate"),
                       ("saans 36 per minute hai", "extreme_fast_breathing_rate"),
                       ("سانس کی رفتار 35 ہے", "extreme_fast_breathing_rate"),
                       ("respiratory rate 8", "extreme_slow_breathing_rate"),
                       ("breathing rate is 6", "extreme_slow_breathing_rate"),
                       ("saans 7 per minute hai", "extreme_slow_breathing_rate")):
        assert flag in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    for text in ("respiratory rate 16", "breathing rate 24",
                 "20 breaths per minute", "saans 16 per minute hai",
                 "target respiratory rate 35",
                 "respiratory rate is not 35, it is 16",
                 "respiratory rate 35 nahi hai, 16 hai",
                 "breathing normal hai, respiratory rate 15"):
        assert detect_red_flags(text) == [], text
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes taken")
    s.handle("saans 36 per minute hai")
    assert s.state == "urgent" and s.summary()["level"] == "URGENT", s.summary()


def test_numeric_low_body_temperature_escalates():
    # A numeric low body temperature filed ROUTINE with a normal
    # reading (only the numeric high-fever rule existed). Escalation
    # only, no diagnosis; a normal reading, a room/weather
    # temperature and negated forms must not fire.
    for text in ("body temperature is 34.5", "temperature 93 degrees",
                 "my temperature is 94.5", "darja hararat 34 hai",
                 "jism ka temperature 33.8 hai",
                 "34 degree temperature hai",
                 "درجہ حرارت 34 ہے"):
        assert "low_body_temperature" in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    for text in ("body temperature 36.5", "temperature 98.6",
                 "temperature 35.5 hai", "room temperature is 34",
                 "weather temperature 93 degrees",
                 "temperature is not 34, it is 37",
                 "temperature 34 nahi hai, 37 hai",
                 "no temperature problem, temperature 37"):
        assert detect_red_flags(text) == [], text
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes taken")
    s.handle("body temperature 34.5 hai")
    assert s.state == "urgent" and s.summary()["level"] == "URGENT", s.summary()


def test_numeric_extreme_bp_in_symptoms_escalates():
    # A numeric extreme BP stated as a symptom filed ROUTINE with a
    # normal confirmed reading (the extracted-reading rules never
    # see a second reading mentioned only as a symptom).
    # Escalation only, no diagnosis; a normal/raised reading, a
    # stated target and negated forms must not fire.
    for text, flag in (("bp 220/130 hai", "very_high_bp_reading"),
                       ("blood pressure is 190 over 110",
                        "very_high_bp_reading"),
                       ("my bp was 185/95", "very_high_bp_reading"),
                       ("170/125 bp hai", "very_high_bp_reading"),
                       ("bp 195 hai", "very_high_bp_reading"),
                       ("diastolic 125 hai", "very_high_bp_reading"),
                       ("بلڈ پریشر 200/110 ہے", "very_high_bp_reading"),
                       ("bp 75/45 hai", "very_low_bp_reading"),
                       ("blood pressure is 80 over 55",
                        "very_low_bp_reading"),
                       ("bp 78 hai", "very_low_bp_reading")):
        assert flag in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    for text in ("bp 128/84 hai", "blood pressure 150/95",
                 "bp 165/100 hai", "bp 90/60 hai", "bp 120 hai",
                 "target bp 180/120 se kam rakhen",
                 "bp is not 220/130, it is 128/84",
                 "bp 220/130 nahi hai, 128/84 hai",
                 "no bp problem, bp 128/84",
                 "score 220/130 tha"):
        assert detect_red_flags(text) == [], text
    # In flow, a stated pair is re-confirmed first (existing late-
    # correction design), then the confirmed value escalates; a
    # single extreme value escalates at once.
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes taken")
    s.handle("bp 220/130 hai")
    assert s.state == "confirm_bp"
    s.handle("yes")
    assert s.state == "urgent" and s.summary()["level"] == "URGENT", s.summary()
    s = CallSession(); s.start()
    s.handle("128 over 84"); s.handle("yes"); s.handle("yes taken")
    s.handle("bp 195 hai")
    assert s.state == "urgent" and s.summary()["level"] == "URGENT", s.summary()


def test_roman_urdu_spelling_variants_and_decimal_sugar_escalate():
    # Common Roman Urdu spelling / word-order variants of existing red
    # flags filed ROUTINE ("taang"/"pasina" spellings, adjective-first
    # "neelay hont", "nazar chali gayi", "urine nahi ho raha"), and a
    # decimal blood sugar ("sugar 2.5") read as no flag while "sugar
    # 28.5" misread as a low mg/dL value. Escalation only, no
    # diagnosis; negated and normal forms must not fire.
    for text, flag in (("nazar chali gayi hai", "vision_loss"),
                       ("nazar khatam ho gayi", "vision_loss"),
                       ("urine nahi ho raha", "cannot_urinate"),
                       ("urine ruk gaya hai", "cannot_urinate"),
                       ("aik taang sooj gayi hai",
                        "severe_leg_pain_or_swelling"),
                       ("taang mein shadeed dard hai",
                        "severe_leg_pain_or_swelling"),
                       ("thanda pasina aa raha hai",
                        "cold_sweat_or_clammy_skin"),
                       ("neelay hont ho gaye hain",
                        "blue_lips_or_fingertips"),
                       ("blood sugar 2.5 hai", "low_blood_sugar"),
                       ("sugar 28.5 hai", "very_high_blood_sugar")):
        assert flag in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    for text in ("nazar theek hai", "urine normal ho raha hai",
                 "taang mein halka dard hai",
                 "pasina garmi se aa raha hai", "hont gulabi hain",
                 "sugar 5.5 hai", "sugar 120 hai",
                 "sugar 2.5 spoons li",
                 "thanda pasina nahi aa raha",
                 "neelay hont nahi hain"):
        assert detect_red_flags(text) == [], text


def test_thunderclap_or_bursting_headache_escalates():
    # Thunderclap / bursting-head wordings filed ROUTINE with a normal
    # reading (only "severe/worst headache" and shadeed sar dard were
    # covered). Escalation only, no diagnosis; negated forms and a
    # mild headache must not fire.
    for text in ("thunderclap headache hai",
                 "headache like a thunderclap came on",
                 "sudden explosive headache",
                 "my head feels like it is bursting",
                 "sar phat raha hai",
                 "sar phatne wala hai",
                 "سر پھٹ رہا ہے"):
        assert "severe_headache" in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    for text in ("mild headache hai", "sar mein halka dard hai",
                 "no thunderclap headache", "sar phat nahi raha",
                 "headache theek ho gaya hai", "no headache"):
        assert detect_red_flags(text) == [], text


def test_stroke_sign_spelling_variants_escalate():
    # Spelling / word-order variants of existing stroke signs filed
    # ROUTINE with a normal reading: single-n "sun" numbness ("haath
    # sun ho gaya"; only "sunn" was covered), "terha" twisted face
    # (only "tedha"), adjective-first "drooping face", slurred speech
    # as "zuban larkhara rahi hai" / "bolna mushkil ho raha hai", and
    # one-eye blurred vision. Escalation only, no diagnosis; negated
    # forms, mild both-eye blurriness and ordinary tiredness must not
    # fire.
    for text, flag in (("haath sun ho gaya hai", "weakness_speech"),
                       ("pair sun ho gaya hai", "weakness_speech"),
                       ("munh terha ho gaya hai", "weakness_speech"),
                       ("chehra terha ho gaya", "weakness_speech"),
                       ("drooping face", "weakness_speech"),
                       ("zuban larkhara rahi hai", "weakness_speech"),
                       ("bolna mushkil ho raha hai", "weakness_speech"),
                       ("منہ ٹیڑھا ہو گیا ہے", "weakness_speech"),
                       ("one eye vision blurry", "vision_loss"),
                       ("vision is blurry in one eye", "vision_loss"),
                       ("aik aankh se nazar dhundli hai", "vision_loss"),
                       ("aik aankh se dhundla dikh raha hai",
                        "vision_loss")):
        assert flag in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    for text in ("haath sun nahi hai", "munh terha nahi hua",
                 "no drooping face", "zuban larkhara nahi rahi",
                 "bolna mushkil nahi hai",
                 "aik aankh se dhundla nahi dikh raha",
                 "vision slightly blurry in both eyes",
                 "feeling weak today", "mild headache hai"):
        assert detect_red_flags(text) == [], text


def test_roman_urdu_word_order_variants_escalate():
    # Roman Urdu word-order / intensified variants of existing red
    # flags filed ROUTINE with a normal reading: blood-first
    # "khoon peshab mein aa raha hai" (only peshab-first covered),
    # "dil zor zor se dhadak raha hai" (only "dil zor se dhadak"),
    # and dizzy-and-falling "chakkar aa raha hai gir raha hoon"
    # (only shadeed chakkar / baar baar gir). Escalation only, no
    # diagnosis; negated forms, mild dizziness and a normally
    # beating heart must not fire.
    for text, flag in (("khoon peshab mein aa raha hai",
                        "blood_in_urine_or_stool"),
                       ("khoon pakhanay mein aa raha hai",
                        "blood_in_urine_or_stool"),
                       ("خون پیشاب میں آ رہا ہے",
                        "blood_in_urine_or_stool"),
                       ("dil zor zor se dhadak raha hai",
                        "palpitations_or_racing_heartbeat"),
                       ("dil bohat tez dhadak raha hai",
                        "palpitations_or_racing_heartbeat"),
                       ("دل زور زور سے دھڑک رہا ہے",
                        "palpitations_or_racing_heartbeat"),
                       ("chakkar aa raha hai gir raha hoon",
                        "severe_dizziness_or_cannot_stand"),
                       ("chakkar aa rahe hain gir rahi hoon",
                        "severe_dizziness_or_cannot_stand"),
                       ("چکر آ رہا ہے گر رہا ہوں",
                        "severe_dizziness_or_cannot_stand")):
        assert flag in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == "URGENT", text
    for text in ("khoon peshab mein nahi aa raha",
                 "peshab saaf hai khoon nahi hai",
                 "dil zor zor se dhadak nahi raha",
                 "dil aaram se dhadak raha hai",
                 "halka chakkar hai",
                 "chakkar aa raha hai gir nahi raha",
                 "shadeed chakkar nahi hai"):
        assert detect_red_flags(text) == [], text


def test_limb_not_moving_variants_escalate():
    # Present-tense limb-not-moving wordings filed ROUTINE with a
    # normal reading: "left arm is not moving", "my arm won't move"
    # and Roman Urdu "haath/baazu hil nahi raha" (only cannot-lift /
    # stopped-moving were covered). Escalation only, no diagnosis;
    # a limb moving normally must not fire.
    for text in ("left arm is not moving", "my arm won't move",
                 "leg is not moving", "hand will not move",
                 "haath hil nahi raha", "baazu hil nahi raha hai",
                 "tang hil nahi rahi", "pair hil nahi raha",
                 "ہاتھ ہل نہیں رہا", "ٹانگ ہل نہیں رہی"):
        assert "sudden_limb_cannot_lift_or_stopped_moving" in \
            detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == \
            "URGENT", text
    for text in ("arm is moving normally", "haath hil raha hai",
                 "tang theek hil rahi hai", "no weakness in my arm",
                 "mild headache hai"):
        assert detect_red_flags(text) == [], text


def test_gasping_and_blue_face_variants_escalate():
    # Gasping / cannot-catch-breath / severe-wheezing / suffocating
    # breath and blue-face Roman Urdu filed ROUTINE with a normal
    # reading (only cannot-breathe / blue lips were covered).
    # Escalation only, no diagnosis; negated forms and mild
    # wheezing must not fire.
    for text, flag in (("gasping for air", "severe_breathlessness"),
                       ("gasping for breath", "severe_breathlessness"),
                       ("cannot catch my breath",
                        "severe_breathlessness"),
                       ("can't catch my breath",
                        "severe_breathlessness"),
                       ("severe wheezing", "severe_breathlessness"),
                       ("wheezing badly", "severe_breathlessness"),
                       ("saans ghut raha hai",
                        "severe_breathlessness"),
                       ("سانس گھٹ رہا ہے", "severe_breathlessness"),
                       ("chehra neela ho gaya hai",
                        "blue_lips_or_fingertips"),
                       ("چہرہ نیلا ہو گیا ہے",
                        "blue_lips_or_fingertips")):
        assert flag in detect_red_flags(text), text
        assert evaluate(128, 84, symptoms_text=text)["level"] == \
            "URGENT", text
    for text in ("not gasping for air", "no severe wheezing",
                 "saans ghut nahi raha", "chehra neela nahi hai",
                 "mild wheezing hai", "breathing normally",
                 "saans theek aa raha hai"):
        assert detect_red_flags(text) == [], text


def test_digit_by_digit_bp_extraction():
    # Digit-by-digit readings extracted as nothing, so the call
    # re-asked and could end incomplete: "one two eight over eight
    # four", Roman Urdu "aik do aath, aath char", spaced digits
    # "1 2 8 over 8 4". Labelled digit-by-digit pulse/sugar/age must
    # still be stripped by the label rules, never read as systolic;
    # a phone number, counting, a leading-zero run and a duration
    # ("do teen din") must not become a reading.
    for text, expected in (
            ("BP one two eight over eight four", (128, 84, None)),
            ("one-two-eight over eight-four", (128, 84, None)),
            ("nine eight over six four", (98, 64, None)),
            ("aik do aath, aath char", (128, 84, None)),
            ("aik do aath, aath sifar", (128, 80, None)),
            ("one three zero over nine zero", (130, 90, None)),
            ("128 over eight four", (128, 84, None)),
            ("one two eight over 84", (128, 84, None)),
            ("pulse seven two, BP one two eight over eight four",
             (128, 84, 72)),
            ("sugar one eight zero, BP 128 over 84", (128, 84, None)),
            ("age six five, BP 128 over 84", (128, 84, None)),
            ("1 2 8 over 8 4", (128, 84, None)),
            ("pulse 7 2, BP 1 2 8 over 8 4", (128, 84, 72)),
            ("sugar 1 8 0, BP 128 over 84", (128, 84, None)),
            ("do teen din se bukhar hai, BP 128 over 84",
             (128, 84, None)),
            ("fever for 2 3 days, BP 128 over 84", (128, 84, None)),
            ("one two tablets li hain, BP 128 over 84",
             (128, 84, None)),
            ("5 0 0 mg tablet, BP 128 over 84", (128, 84, None))):
        r = extract_bp(text)
        assert (r["systolic"], r["diastolic"], r["pulse"]) == \
            expected, text
    for text in ("one two three four", "0 3 0 6 9 7 5 0 9 3 6"):
        r = extract_bp(text)
        assert r["systolic"] is None and r["diastolic"] is None, text
    # Leading zero is never joined into a guessed pair.
    r = extract_bp("zero nine eight over six four")
    assert (r["systolic"], r["diastolic"]) != (98, 64)
    assert r["diastolic"] is None
    s = CallSession(); s.start()
    out = s.handle("one two eight over eight four")
    assert s.state == "confirm_bp" and "128 over 84" in out


def test_upper_lower_and_heartbeat_labels():
    # "Upper/lower" and Roman Urdu "upar wala / neeche wala" stated
    # lower-first swapped the reading (84/128), and a labelled
    # "heartbeat 72" read as systolic. Labels own only the number
    # right after them, so upper-arm / lower-back pain never
    # captures the systolic.
    for text, expected in (
            ("lower 84 upper 128", (128, 84, None)),
            ("upper 128 lower 84", (128, 84, None)),
            ("neeche wala 84 upar wala 128", (128, 84, None)),
            ("upar wala aik so atthais, neeche wala chaurasi",
             (128, 84, None)),
            ("lower eighty four upper one twenty eight",
             (128, 84, None)),
            ("dia 84 sys 128", (128, 84, None)),
            ("heartbeat 72, BP 128 over 84", (128, 84, 72)),
            ("heart beat seventy two, BP 128 over 84", (128, 84, 72)),
            ("upper arm pain hai, BP 128 over 84", (128, 84, None)),
            ("lower back pain, BP 128 over 84", (128, 84, None))):
        r = extract_bp(text)
        assert (r["systolic"], r["diastolic"], r["pulse"]) == \
            expected, text
    s = CallSession(); s.start()
    out = s.handle("neeche wala 84 upar wala 128")
    assert s.state == "confirm_bp" and "128 over 84" in out


def test_word_order_red_flag_variants_escalate_earlier_set():
    # Roman Urdu / English word-order variants filed ROUTINE with a
    # normal reading: severe dizziness, repeated vomiting, limb
    # weakness ("baazu mein kamzori"), bare "tongue numb", chest
    # tightness (jakdan), sudden confusion, sudden blurred vision
    # and vision lost in one eye. Escalation only, no diagnosis.
    for text, flag in (
            ("chakkar aa raha hai shadeed",
             "severe_dizziness_or_cannot_stand"),
            ("ulti aa rahi hai bar bar",
             "severe_or_persistent_vomiting"),
            ("baazu mein kamzori hai", "weakness_speech"),
            ("tongue numb", "weakness_speech"),
            ("confused ho gaya achanak", "weakness_speech"),
            ("seene mein jakdan hai", "chest_pain"),
            ("vision blurred suddenly", "vision_loss"),
            ("one eye vision lost", "vision_loss")):
        r = evaluate(128, 84, symptoms_text=text)
        assert r["level"] == "URGENT" and flag in r["red_flags"], text
    # Negated and mild forms must not fire.
    for text in ("chakkar aa raha hai shadeed nahi hai",
                 "halka chakkar aa raha hai",
                 "ulti sirf aik baar hui hai",
                 "baazu mein kamzori nahi hai",
                 "tongue numb nahi hai",
                 "seene mein jakdan nahi hai",
                 "confused hoon dawaai ke baare mein",
                 "vision gradually blurred in both eyes"):
        r = evaluate(128, 84, symptoms_text=text)
        assert r["level"] == "ROUTINE", (text, r)


def test_hundred_and_composition_and_bare_so():
    # "One hundred and ..." is the standard spoken form, but "and"
    # broke composition: 180/110 read as 100/80 (a crisis reading
    # filed routine) and 128/84 as 100/28 with pulse 84. Bare
    # "hundred"/"sau" likewise split, labelled sugar/pulse values
    # with "and" leaked their tail as systolic, and bare English
    # "so" (Urdu hundred only after aik/do) read as systolic 100.
    for text, expected in (
            ("one hundred and twenty eight over eighty four",
             (128, 84, None)),
            ("one hundred and eighty over one hundred and ten",
             (180, 110, None)),
            ("one hundred and five over seventy", (105, 70, None)),
            ("two hundred and ten over one hundred and twenty",
             (210, 120, None)),
            ("hundred and twenty eight over eighty four",
             (128, 84, None)),
            ("sau atthais chaurasi", (128, 84, None)),
            ("aik so aur atthais chaurasi", (128, 84, None)),
            ("sugar one hundred and eighty, BP 128 over 84",
             (128, 84, None)),
            ("pulse one hundred and twenty, BP 128 over 84",
             (128, 84, 120)),
            ("systolic one hundred and twenty eight diastolic "
             "eighty four", (128, 84, None)),
            ("one hundred and twenty five mg tablet, BP 128 over 84",
             (128, 84, None)),
            ("so my BP is 128 over 84", (128, 84, None)),
            ("BP is so high, 128 over 84", (128, 84, None)),
            ("one hundred over eighty", (100, 80, None))):
        r = extract_bp(text)
        assert (r["systolic"], r["diastolic"], r["pulse"]) == \
            expected, text
    s = CallSession(); s.start()
    out = s.handle("one hundred and twenty eight over eighty four")
    assert s.state == "confirm_bp" and "128 over 84" in out


def test_teen_tail_shorthand_and_word_clock_guard():
    # Spoken shorthand with a teen tail ("one ten" = 110, "one
    # fifteen" = 115) was dropped: 115/75 read as a lone 75 and the
    # crisis pair 180/110 lost its diastolic. Labelled forms
    # ("upper one fifteen", "pulse one ten") recorded nothing.
    # Clock/duration word forms must never compose instead: "at one
    # twenty, BP 128 over 84" read 120/128 with pulse 84.
    for text, expected in (
            ("one eighty over one ten", (180, 110, None)),
            ("one fifteen over seventy five", (115, 75, None)),
            ("one ten over seventy", (110, 70, None)),
            ("one nineteen over eighty", (119, 80, None)),
            ("aik das over sattar", (110, 70, None)),
            ("upper one fifteen lower seventy five", (115, 75, None)),
            ("lower one ten upper one eighty", (180, 110, None)),
            ("pulse one ten, BP 128 over 84", (128, 84, 110)),
            ("sugar one fifteen, BP 128 over 84", (128, 84, None)),
            ("at one fifteen, BP 128 over 84", (128, 84, None)),
            ("at one twenty, BP 128 over 84", (128, 84, None)),
            ("at one twenty eight, BP 140 over 90", (140, 90, None)),
            ("one twenty baje BP 128 over 84", (128, 84, None)),
            ("one twenty eight baje BP 128 over 84", (128, 84, None)),
            ("one fifteen minutes ago BP 128 over 84", (128, 84, None)),
            ("one twenty minutes ago BP 128 over 84", (128, 84, None)),
            ("BP is at one fifteen over seventy five", (115, 75, None)),
            ("BP is at one twenty eight over eighty four",
             (128, 84, None))):
        r = extract_bp(text)
        assert (r["systolic"], r["diastolic"], r["pulse"]) == \
            expected, text
    s = CallSession(); s.start()
    out = s.handle("one eighty over one ten")
    assert s.state == "confirm_bp" and "180 over 110" in out


def test_cannot_breathe_spellings_and_breath_stopping():
    # "cant breathe" (no apostrophe), "can not / couldn't / unable /
    # not able / struggling to breathe" and present-tense breath
    # stopping ("saans band ho raha hai") filed ROUTINE with a normal
    # reading; only "can't/cannot breathe" and past-tense
    # "saans band ho gaya" escalated.
    for text in ("cant breathe", "can not breathe",
                 "couldn't breathe", "couldnt breathe",
                 "unable to breathe", "not able to breathe",
                 "struggling to breathe",
                 "saans band ho raha hai", "saans band ho rahi hai",
                 "sans band ho raha", "saans rukne laga hai",
                 "dam band ho raha hai", "سانس بند ہو رہا ہے"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "URGENT", text
        assert "severe_breathlessness" in r["red_flags"], text
    for text in ("no, I can breathe fine",
                 "I am not struggling to breathe",
                 "saans band nahi ho raha",
                 "breathing normally", "saans theek aa raha hai",
                 "mild breathlessness after stairs"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "ROUTINE", text


def test_bp_self_correction_replaces_first_pair():
    # A self-correction recorded the first, wrong pair and read the
    # corrected systolic as pulse: "not 128/84, it is 190/120" filed
    # 128/84 pulse 190, so a corrected crisis reading read routine.
    for text, expected in (
            ("not 128/84, it is 190/120", (190, 120, None)),
            ("128/84 nahi, 190/120 hai", (190, 120, None)),
            ("128/84? no, 190/120", (190, 120, None)),
            ("128/84 ghalat hai, 190/120 hai", (190, 120, None)),
            ("sorry 128/84, actually 190/120", (190, 120, None)),
            ("one twenty eight over eighty four nahi, "
             "one ninety over one twenty", (190, 120, None)),
            ("not one twenty eight over eighty four, "
             "one ninety over one twenty", (190, 120, None)),
            ("128/84 nahi 130/85 nahi 140/90 hai", (140, 90, None)),
            ("pulse 72, 128/84 nahi 130/85 hai", (130, 85, 72)),
            # No correction: a lone pair and its context are untouched,
            # and English "not <pair>" negates that pair, not the first.
            ("128/84, no chest pain", (128, 84, None)),
            ("no, BP is 128/84", (128, 84, None)),
            ("not sure, BP 128/84", (128, 84, None)),
            ("128/84, medicine not taken", (128, 84, None)),
            ("128/84, not 130/85", (128, 84, None))):
        r = extract_bp(text)
        assert (r["systolic"], r["diastolic"], r["pulse"]) == \
            expected, text
    s = CallSession(); s.start()
    out = s.handle("128/84 nahi, 190/120 hai")
    assert s.state == "confirm_bp" and "190 over 120" in out


def test_seizure_completed_episode_forms():
    # Completed-episode wordings filed ROUTINE with a normal reading:
    # "dora par gaya hai" / "jhatke aa gaye" (only "dora para/pada"
    # and present-tense "jhatke aa rahe" escalated).
    for text in ("dora par gaya hai", "dora pad gaya",
                 "daura par gaya", "daura pad gaya hai",
                 "jhatke aa gaye", "jhatke lag gaye hain",
                 "دورہ پڑ گیا", "جھٹکے آ گئے"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "URGENT", text
        assert "seizure" in r["red_flags"], text
    for text in ("dora nahi para", "mirgi ka dora nahi para",
                 "jhatke nahi aaye", "no seizure today",
                 "halki kaanp hai", "mild shivering"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "ROUTINE", text


def test_self_harm_thinking_forms_escalate():
    # Thinking-of / wanting-to forms and the English loanword in
    # Roman Urdu filed ROUTINE: only "khudkushi karna / ka khayal"
    # escalated. Escalation only, no counselling or diagnosis.
    for text in ("khudkushi ka soch raha hoon",
                 "khudkushi karne ka dil kar raha hai",
                 "suicide karna chahta hoon",
                 "suicide ka khayal aa raha hai",
                 "khud ko khatam karna chahta hoon",
                 "zindagi khatam karna chahta hoon",
                 "khud ko maar dalna chahta hoon",
                 "jeene ka dil nahi karta",
                 "zinda nahi rehna chahta",
                 "خودکشی کا سوچ رہا ہوں",
                 "خود کو ختم کرنا چاہتا ہوں"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "URGENT", text
        assert "self_harm_risk" in r["red_flags"], text
    for text in ("khudkushi nahi karna",
                 "suicide ka khayal nahi hai",
                 "khud ko khatam nahi karna",
                 "khudkushi karne ka dil nahi hai",
                 "zindagi khatam nahi karna",
                 "jeene ka dil karta hai"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "ROUTINE", text


def test_stale_other_or_target_pair_never_replaces_current_own():
    # A stale, another person's, or target pair spoken before the
    # caller's own current pair recorded the first pair with the
    # crisis systolic as pulse: "my wife is 128/84, mine is 190/120"
    # filed 128/84, so a crisis reading read routine.
    for text, expected in (
            ("my wife is 128 over 84, mine is 190 over 120",
             (190, 120, None)),
            ("yesterday 128 over 84, today 190 over 120",
             (190, 120, None)),
            ("doctor said target 120 over 80, mine is 190 over 120",
             (190, 120, None)),
            ("doctor said keep below 130 over 80, mine is 190 over 120",
             (190, 120, None)),
            ("kal 128 over 84 tha, aaj 190 over 120 hai",
             (190, 120, None)),
            ("mera kal ka BP 128 over 84 tha, aaj 190 over 120 hai",
             (190, 120, None)),
            ("biwi ka 128 over 84 hai, mera 190 over 120 hai",
             (190, 120, None)),
            # Either order: a trailing stale/other pair must not
            # leak in as pulse either.
            ("today 190 over 120, yesterday 128 over 84",
             (190, 120, None)),
            ("aaj 190 over 120 hai, kal 128 over 84 tha",
             (190, 120, None)),
            ("mine is 190 over 120, my wife is 128 over 84",
             (190, 120, None)),
            ("yesterday upper 128 lower 84, "
             "today upper 190 lower 120", (190, 120, None)),
            # A lone stale/other/target pair records nothing, so
            # the call re-asks for today's own reading.
            ("yesterday 128 over 84", (None, None, None)),
            ("my wife is 128 over 84", (None, None, None)),
            ("target 120 over 80", (None, None, None)),
            # Current readings mentioning yesterday/a relative
            # are untouched.
            ("since yesterday my BP is 190 over 120",
             (190, 120, None)),
            ("kal se BP 190 over 120 hai", (190, 120, None)),
            ("my wife told me my BP is 190 over 120",
             (190, 120, None)),
            ("128 over 84, pulse 72", (128, 84, 72))):
        r = extract_bp(text)
        assert (r["systolic"], r["diastolic"], r["pulse"]) == \
            expected, text
    s = CallSession(); s.start()
    out = s.handle("my wife is 128 over 84, mine is 190 over 120")
    assert s.state == "confirm_bp" and "190 over 120" in out
    s = CallSession(); s.start()
    s.handle("yesterday 128 over 84")
    assert s.state == "bp"  # re-asked, never filed as today's


def test_pregnancy_first_person_roman_urdu_forms_escalate():
    # "haamla hoon aur khoon aa raha hai" / "bacha harkat nahi kar
    # raha" filed ROUTINE with a normal reading; only "hamal mein
    # khoon" and "bachay ki harkat nahi" were covered.
    for text in ("haamla hoon aur khoon aa raha hai",
                 "hamla hoon aur khoon aa raha hai",
                 "haamla hoon, khoon aa raha hai",
                 "pregnant hoon aur bleeding ho rahi hai",
                 "bacha harkat nahi kar raha",
                 "pet mein bacha harkat nahi kar raha",
                 "baby ki movement nahi ho rahi",
                 "حاملہ ہوں اور خون آ رہا ہے",
                 "بچہ حرکت نہیں کر رہا"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "URGENT", text
        assert "pregnancy_emergency" in r["red_flags"], text
    for text in ("haamla hoon aur khoon nahi aa raha",
                 "haamla hoon, khoon nahi aa raha",
                 "bacha harkat kar raha hai",
                 "baby ki movement ho rahi hai",
                 "haamla nahi hoon"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "ROUTINE", text


def test_roman_urdu_bleeding_limb_abdominal_variants_escalate():
    # "khoon band nahi ho raha", "haath nahi hil raha" and
    # "pet mein tez dard" filed ROUTINE with a normal reading.
    cases = (("khoon band nahi ho raha", "severe_bleeding"),
             ("khoon nahi ruk raha", "severe_bleeding"),
             ("khoon nahi band ho raha", "severe_bleeding"),
             ("haath nahi hil raha", None),
             ("bazu nahi hil raha", None),
             ("tang nahi hil rahi", None),
             ("pet mein tez dard hai", "severe_abdominal_pain"),
             ("pait mein tez dard", "severe_abdominal_pain"),
             ("tez pet dard hai", "severe_abdominal_pain"))
    for text, flag in cases:
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "URGENT", text
        if flag:
            assert flag in r["red_flags"], text
    for text in ("khoon band ho gaya hai", "khoon ruk gaya hai",
                 "haath hil raha hai theek", "tang hil rahi hai",
                 "pet mein halka dard hai",
                 "pet mein tez dard nahi hai"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "ROUTINE", text


def test_radiating_pain_travelling_wordings_escalate():
    # "pain going to my left arm", "dard baazu tak ja raha hai" and
    # jaw pain with sweating filed ROUTINE with a normal reading;
    # only "radiating/spreading" wordings were covered.
    for text in ("pain going to my left arm",
                 "pain travelling to my jaw",
                 "pain shooting to my arm",
                 "jaw pain and sweating",
                 "dard baazu tak ja raha hai",
                 "seene ka dard jabde tak ja raha hai",
                 "درد بازو تک جا رہا ہے"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "URGENT", text
        assert "radiating_arm_or_jaw_pain" in r["red_flags"], text
    for text in ("pain is not going to my left arm",
                 "no pain going to my arm",
                 "dard baazu tak nahi ja raha",
                 "mild jaw ache", "toothache near my jaw",
                 "halka baazu dard hai"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "ROUTINE", text


def test_typed_punctuation_variants_of_red_flags_escalate():
    # Double spaces, tabs, non-breaking spaces, hyphen-joined
    # compounds and curly apostrophes filed ROUTINE with a normal
    # reading, while a curly-apostrophe negation falsely escalated.
    for text in ("chest  pain", "chest\tpain", "chest\npain",
                 "chest\u00a0pain", "seene\u00a0mein\u00a0dard hai",
                 "chest-pain hai", "shortness-of-breath",
                 "saans-nahi aa raha hai", "vomiting—blood",
                 "I can’t breathe", "can`t breathe",
                 "no sleep — chest pain",
                 # Hyphenated phrases still match after normalisation.
                 "one-sided weakness", "coffee-ground vomit"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "URGENT", text
    for text in ("I don’t have chest pain", "no chest-pain",
                 "chest pain — no", "no shortness-of-breath",
                 "mild headache"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "ROUTINE", text


def test_chest_and_breathing_synonym_wordings_escalate():
    # "seene me dard" (me, not mein), "chest hurts" and
    # "breathing difficulty" filed ROUTINE with a
    # normal reading, although their synonyms escalated.
    cases = (("seene me dard hai", "chest_pain"),
             ("seenay me dard", "chest_pain"),
             ("my chest hurts", "chest_pain"),
             ("chest is hurting", "chest_pain"),
             ("seena dukh raha hai", "chest_pain"),
             ("breathing difficulty", "severe_breathlessness"),
             ("breathing difficulty hai", "severe_breathlessness"))
    for text, flag in cases:
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "URGENT", text
        assert flag in r["red_flags"], text
    for text in ("seene me dard nahi hai", "no chest hurting",
                 "chest is not hurting", "no breathing difficulty",
                 "mild breathlessness after stairs",
                 "mild headache"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "ROUTINE", text


def test_roman_urdu_me_spelling_of_mein_phrases_escalates():
    # Roman Urdu "me" (= mein, in) filed ROUTINE: only the
    # mein/main spellings were listed, so blood in cough, urine,
    # vomit, stool and pregnancy bleeding all missed, although
    # "seene me dard" had been patched phrase by phrase.
    cases = (("khansi me khoon aa raha hai", "coughing_blood"),
             ("peshab me khoon aa raha hai",
              "blood_in_urine_or_stool"),
             ("ulti me khoon hai", "vomiting_blood"),
             ("dast me khoon hai", "bloody_diarrhoea"),
             ("hamal me khoon aa raha hai", "pregnancy_emergency"),
             ("seene me dard hai", "chest_pain"),
             # English "me" phrases still match after normalisation.
             ("lightning hit me", "lightning_strike"))
    for text, flag in cases:
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "URGENT", text
        assert flag in r["red_flags"], (text, r["red_flags"])
    for text in ("khansi me khoon nahi hai",
                 "peshab me khoon nahi hai",
                 "ulti me khoon nahi hai",
                 "seene me dard nahi hai",
                 "tell me about chest exercises",
                 "give me water", "mild headache"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "ROUTINE", text


def test_word_order_red_flag_variants_escalate():
    # Reversed/third-person wordings of existing red flags filed
    # ROUTINE with a normal reading: "speech slurred", "fits par
    # rahe hain", "pregnant bleeding".
    cases = (("speech slurred", "weakness_speech"),
             ("slurring speech", "weakness_speech"),
             ("words are slurred", "weakness_speech"),
             ("fits par rahe hain", "seizure"),
             ("fits par gaye", "seizure"),
             ("fit par raha hai", "seizure"),
             ("having fits", "seizure"),
             ("having a fit", "seizure"),
             ("pregnant bleeding", "pregnancy_emergency"),
             ("bleeding while pregnant", "pregnancy_emergency"),
             ("pregnant hoon bleeding ho rahi hai",
              "pregnancy_emergency"),
             ("woh hamla hai aur khoon aa raha hai",
              "pregnancy_emergency"))
    for text, flag in cases:
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "URGENT", text
        assert flag in r["red_flags"], (text, r["red_flags"])
    for text in ("speech is not slurred", "no slurred speech",
                 "fits nahi par rahe", "no fits",
                 "shirt fits well", "pregnant, no bleeding",
                 "hamla hai aur khoon nahi aa raha",
                 "mild headache"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "ROUTINE", text


def test_chest_tightness_word_order_variants_escalate():
    # Chest-tightness word-order variants filed ROUTINE with a
    # normal reading, although "chest tightness" escalated.
    cases = ("tight chest", "tightness in chest",
             "tightness in my chest", "my chest feels tight",
             "chest is tight", "chest feeling tight",
             "seena jakra hua hai", "seena jakda hua hai",
             "seene mein jakrahat hai", "seenay me jakrahat")
    for text in cases:
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "URGENT", text
        assert "chest_pain" in r["red_flags"], (text, r["red_flags"])
    for text in ("no tightness in chest", "chest is not tight",
                 "not a tight chest", "seena jakra hua nahi hai",
                 "seene mein jakrahat nahi hai", "mild headache",
                 "tight shoes", "tight shirt"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "ROUTINE", text


def test_site_specific_severe_pain_escalates():
    # Site-specific severe pain filed ROUTINE with a normal reading,
    # although generic "severe pain" / "pain is severe" escalated:
    # a body site between the severity word and "pain" broke the
    # contiguous phrases, and only a few sites had their own entries.
    cases = ("severe shoulder pain", "severe neck pain",
             "unbearable knee pain", "excruciating hip pain",
             "worst arm pain", "severe lower left leg pain",
             "pain in my shoulder is severe",
             "shoulder pain is severe",
             "pain in my left shoulder feels unbearable",
             "no severe shoulder pain but severe knee pain")
    for text in cases:
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "URGENT", text
        assert "severe_or_unbearable_pain" in r["red_flags"], (
            text, r["red_flags"])
    for text in ("mild shoulder pain", "no severe shoulder pain",
                 "not severe shoulder pain",
                 "shoulder pain is not severe",
                 "severe shoulder pain nahi hai",
                 "shoulder pain is mild", "a little neck pain",
                 "severe painkiller shortage"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "ROUTINE", text


def test_not_breathing_bare_and_third_person_forms_escalate():
    # Bare / third-person not-breathing forms filed ROUTINE with a
    # normal reading, although "is not breathing" escalated: a
    # relative reporting "patient not breathing" or "she's not
    # breathing" was missed, as was "breathing has stopped" and
    # present-state Roman Urdu "saans band hai".
    cases = ("not breathing", "patient not breathing",
             "baby not breathing", "she's not breathing",
             "they are not breathing", "aren't breathing",
             "arent breathing", "isnt breathing",
             "was not breathing", "no breathing",
             "breathing has stopped", "saans band hai",
             "sans band hai", "سانس بند ہے")
    for text in cases:
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "URGENT", text
        assert "not_breathing_or_no_pulse" in r["red_flags"], (
            text, r["red_flags"])
    for text in ("no breathing difficulty", "no breathing problems",
                 "not breathing difficulty", "no difficulty breathing",
                 "breathing normally", "breathing is normal",
                 "he is breathing normally", "has not stopped breathing",
                 "saans band nahi hai", "saans theek aa raha hai",
                 "mild headache"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "ROUTINE", text


def test_bloody_stool_and_urine_adjective_forms_escalate():
    # Adjective forms filed ROUTINE with a normal reading, although
    # "blood in stool/urine" escalated.
    cases = ("bloody stool", "bloody stools", "bloody urine",
             "blood-stained stool", "blood stained urine",
             "stool is bloody", "urine is bloody",
             "khoon wala pakhana", "khoon wala peshab",
             "pakhana khoon wala", "peshab khoon wala",
             "خون والا پاخانہ", "خون والا پیشاب")
    for text in cases:
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "URGENT", text
        assert "blood_in_urine_or_stool" in r["red_flags"], (
            text, r["red_flags"])
    for text in ("no bloody stool", "not bloody urine",
                 "bloody stool nahi hai",
                 "khoon wala pakhana nahi hai",
                 "khoon wala peshab nahi hai",
                 "stool is not bloody", "urine is not bloody",
                 "normal stool", "clear urine", "mild headache"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "ROUTINE", text


def test_blood_stained_vomit_and_bloody_sputum_escalate():
    # Adjective/sputum forms filed ROUTINE with a normal reading,
    # although "bloody vomit" and "coughing blood" escalated.
    cases = (("blood-stained vomit", "vomiting_blood"),
             ("blood stained vomit", "vomiting_blood"),
             ("vomit is bloody", "vomiting_blood"),
             ("khoon wali ulti", "vomiting_blood"),
             ("ulti khoon wali", "vomiting_blood"),
             ("خون والی الٹی", "vomiting_blood"),
             ("bloody sputum", "coughing_blood"),
             ("blood in sputum", "coughing_blood"),
             ("blood in my sputum", "coughing_blood"),
             ("blood-stained sputum", "coughing_blood"),
             ("sputum is bloody", "coughing_blood"),
             ("haemoptysis", "coughing_blood"),
             ("hemoptysis", "coughing_blood"),
             ("khoon wala balgham", "coughing_blood"),
             ("balgham mein khoon", "coughing_blood"),
             ("بلغم میں خون", "coughing_blood"),
             ("خون والا بلغم", "coughing_blood"))
    for text, flag in cases:
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "URGENT", text
        assert flag in r["red_flags"], (text, r["red_flags"])
    for text in ("no blood-stained vomit", "vomit is not bloody",
                 "khoon wali ulti nahi hui", "no bloody sputum",
                 "sputum is not bloody",
                 "balgham mein khoon nahi hai",
                 "khoon wala balgham nahi hai",
                 "vomited once", "clear sputum", "mild cough",
                 "mild headache"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "ROUTINE", text


def test_blood_clots_in_urine_stool_vomit_sputum_escalate():
    # Clot forms filed ROUTINE with a normal reading, although
    # "blood in urine" and "vomiting blood clots" escalated.
    cases = (("blood clots in urine", "blood_in_urine_or_stool"),
             ("blood clots in my urine", "blood_in_urine_or_stool"),
             ("blood clots in stool", "blood_in_urine_or_stool"),
             ("blood clots in my stool", "blood_in_urine_or_stool"),
             ("khoon ke lothre peshab mein",
              "blood_in_urine_or_stool"),
             ("khoon ke lothre pakhanay mein",
              "blood_in_urine_or_stool"),
             ("pakhana mein khoon ke lothre",
              "blood_in_urine_or_stool"),
             ("پیشاب میں خون کے لوتھڑے", "blood_in_urine_or_stool"),
             ("پاخانے میں خون کے لوتھڑے", "blood_in_urine_or_stool"),
             ("blood clots in vomit", "vomiting_blood"),
             ("blood clots in my vomit", "vomiting_blood"),
             ("khoon ke lothre ulti mein", "vomiting_blood"),
             ("الٹی میں خون کے لوتھڑے", "vomiting_blood"),
             ("blood clots in sputum", "coughing_blood"),
             ("khoon ke lothre balgham mein", "coughing_blood"),
             ("بلغم میں خون کے لوتھڑے", "coughing_blood"))
    for text, flag in cases:
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "URGENT", text
        assert flag in r["red_flags"], (text, r["red_flags"])
    for text in ("no blood clots in urine",
                 "blood clots in urine nahi hain",
                 "no blood clots in vomit",
                 "blood clots in sputum nahi hain",
                 "khoon ke lothre peshab mein nahi hain",
                 "clear urine", "normal stool", "clear sputum",
                 "vomited once", "mild headache"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "ROUTINE", text


def test_passing_blood_forms_escalate():
    # Passing/with forms filed ROUTINE with a normal reading,
    # although "blood in urine/stool" escalated.
    for text in ("passing blood", "blood when I pass urine",
                 "blood when passing urine",
                 "blood when I pass stool",
                 "blood when passing stool", "blood in my pee",
                 "blood in poop", "blood in the toilet",
                 "blood on toilet paper",
                 "blood from back passage",
                 "peshab ke saath khoon aa raha hai",
                 "pakhanay ke saath khoon",
                 "khoon aa raha hai peshab mein",
                 "pee mein khoon", "پیشاب کے ساتھ خون",
                 "پاخانے کے ساتھ خون"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "URGENT", text
        assert "blood_in_urine_or_stool" in r["red_flags"], text
    for text in ("no blood when I pass urine",
                 "peshab ke saath khoon nahi hai",
                 "no blood in my pee",
                 "khoon aa raha hai peshab mein nahi",
                 "normal urine", "clear stool", "mild headache"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "ROUTINE", text


def test_unstoppable_nosebleed_word_orders_escalate():
    # "that" / two-word / blood-from-nose orders filed ROUTINE,
    # although "nosebleed will not stop" escalated.
    for text in ("nosebleed that will not stop",
                 "nosebleed that won't stop",
                 "nosebleed that is not stopping",
                 "heavy nose bleed", "nose bleed won't stop",
                 "nose bleed for an hour",
                 "bleeding from nose will not stop",
                 "bleeding from nose for an hour",
                 "bleeding from my nose for an hour",
                 "blood from nose not stopping",
                 "blood from my nose is not stopping",
                 "blood from the nose won't stop",
                 "naak se bohat khoon aa raha hai",
                 "naak se zyada khoon aa raha hai",
                 "ناک سے بہت خون آ رہا ہے"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "URGENT", text
        assert "severe_or_unstoppable_nosebleed" in r["red_flags"], text
    for text in ("nosebleed", "nose bleed", "bleeding from nose",
                 "blood from nose", "naak se khoon",
                 "no heavy nose bleed",
                 "nosebleed that stopped",
                 "small nosebleed stopped quickly",
                 "naak se khoon band ho gaya",
                 "mild headache"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "ROUTINE", text


def test_unstoppable_gum_bleeding_escalates():
    # Gum word orders filed ROUTINE, although "bleeding heavily"
    # and unstoppable nosebleed escalated.
    for text in ("bleeding from my gums will not stop",
                 "bleeding from my gums won't stop",
                 "bleeding from gums is not stopping",
                 "blood from my gums is not stopping",
                 "my gums are bleeding a lot",
                 "gums bleeding a lot",
                 "masoodon se khoon ruk nahi raha hai",
                 "masoodon se bohat khoon aa raha hai",
                 "khoon masoodon se aa raha hai aur ruk nahi raha",
                 "مسوڑوں سے خون رک نہیں رہا",
                 "مسوڑوں سے بہت خون آ رہا ہے",
                 "مسوڑوں سے خون آ رہا ہے اور رک نہیں رہا"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "URGENT", text
        assert "severe_bleeding" in r["red_flags"], text
    for text in ("gums bleeding a little", "bleeding from my gums",
                 "bleeding from my gums stopped",
                 "no bleeding from my gums",
                 "masoodon se khoon band ho gaya",
                 "مسوڑوں سے خون بند ہو گیا", "mild headache"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "ROUTINE", text


def test_nose_is_bleeding_word_orders_escalate():
    # "nose is bleeding and ..." / "won't stop bleeding" /
    # prolonged and khoon-before-bohat orders filed ROUTINE,
    # although "nose bleeding won't stop" escalated.
    for text in ("my nose is bleeding and won't stop",
                 "my nose is bleeding and will not stop",
                 "my nose is bleeding and is not stopping",
                 "my nose is bleeding a lot",
                 "my nose won't stop bleeding",
                 "my nose will not stop bleeding",
                 "nose has been bleeding for half an hour",
                 "my nose has been bleeding for 30 minutes",
                 "nose has been bleeding for twenty minutes",
                 "naak se khoon bohat aa raha hai",
                 "naak se khoon zyada aa raha hai",
                 "ناک سے خون بہت آ رہا ہے"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "URGENT", text
        assert "severe_or_unstoppable_nosebleed" in r["red_flags"], text
    for text in ("my nose is bleeding a little",
                 "my nose stopped bleeding",
                 "my nose is not bleeding a lot",
                 "my nose is not bleeding",
                 "naak se khoon band ho gaya",
                 "mild headache"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "ROUTINE", text


def test_gums_are_bleeding_word_orders_escalate():
    # "gums are bleeding and ..." / "won't stop bleeding" /
    # prolonged and khoon-before-bohat orders filed ROUTINE,
    # although "bleeding from my gums will not stop" escalated.
    for text in ("my gums are bleeding and won't stop",
                 "my gums are bleeding and will not stop",
                 "my gums are bleeding and is not stopping",
                 "gums won't stop bleeding",
                 "my gums will not stop bleeding",
                 "gums have been bleeding for half an hour",
                 "my gums have been bleeding for 30 minutes",
                 "gums have been bleeding for twenty minutes",
                 "gums have been bleeding for an hour",
                 "masoodon se khoon bohat aa raha hai",
                 "masoodon se khoon zyada aa raha hai",
                 "مسوڑوں سے خون بہت آ رہا ہے",
                 "مسوڑوں سے خون زیادہ آ رہا ہے"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "URGENT", text
        assert "severe_bleeding" in r["red_flags"], text
    for text in ("my gums are bleeding a little",
                 "gums bled but stopped",
                 "gums stopped bleeding",
                 "no gum bleeding",
                 "my gums are not bleeding a lot",
                 "masoodon se khoon nahi aa raha",
                 "mild headache"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "ROUTINE", text


def test_chest_discomfort_and_ghutan_escalate():
    # Chest-discomfort / heavy-or-tight-feeling and ghutan wordings
    # filed ROUTINE, although chest pain/pressure/tightness escalated.
    for text in ("chest discomfort",
                 "discomfort in my chest",
                 "I am sweating and feel sick with chest discomfort",
                 "heavy feeling in my chest",
                 "tight feeling in my chest",
                 "seene mein ghutan hai",
                 "seenay me ghutan hai",
                 "seena ghut raha hai",
                 "سینے میں گھٹن ہے"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "URGENT", text
        assert "chest_pain" in r["red_flags"], text
    for text in ("no chest discomfort",
                 "no discomfort in my chest",
                 "seene mein ghutan nahi hai",
                 "سینے میں گھٹن نہیں ہے",
                 "mild headache"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "ROUTINE", text


def test_limb_lift_side_raise_and_wont_lift_wordings_escalate():
    # Side-qualified, "raise" and won't-lift wordings filed ROUTINE,
    # although the unqualified "cannot lift my arm" escalated.
    for text in ("I cannot lift my right arm",
                 "can't lift my left leg",
                 "unable to lift my right hand",
                 "cannot raise my left arm",
                 "I can't raise my arm",
                 "unable to raise my right leg",
                 "my arm won't lift",
                 "my right leg will not lift",
                 "hand won't lift"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "URGENT", text
        assert "sudden_limb_cannot_lift_or_stopped_moving" in \
            r["red_flags"], text
    for text in ("I can lift my arm fine",
                 "no trouble lifting my arm",
                 "I cannot lift heavy weights",
                 "cannot lift this box",
                 "not unable to lift my right arm",
                 "I am not unable to raise my arm",
                 "mild headache"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "ROUTINE", text


def test_garbled_speech_doura_and_blurry_vision_escalate():
    # Garbled/wrong-words speech, the "doura" seizure spelling and
    # "blurry" (not "blurred") sudden-vision forms filed ROUTINE,
    # although slurred speech, "dora par gaya" and sudden blurred
    # vision escalated.
    for text, flag in (("my speech is garbled", "weakness_speech"),
                       ("garbled speech", "weakness_speech"),
                       ("words are coming out wrong", "weakness_speech"),
                       ("my words coming out mixed up", "weakness_speech"),
                       ("doura par gaya tha", "seizure"),
                       ("mirgi ka doura para hai", "seizure"),
                       ("vision went blurry suddenly", "vision_loss"),
                       ("sudden blurry vision", "vision_loss"),
                       ("my vision suddenly blurry", "vision_loss")):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "URGENT", text
        assert flag in r["red_flags"], text
    for text in ("my speech is not garbled",
                 "words are coming out fine",
                 "doura nahi para",
                 "mirgi ka doura nahi para",
                 "vision is a little blurry since yesterday",
                 "mild headache"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "ROUTINE", text


def test_swelling_of_lost_consciousness_and_dharak_spelling_escalate():
    # "Swelling of lips/tongue" noun forms, lost/not-conscious and
    # bare "hosh nahi hai", and the "dharak/dharkan" transliteration
    # filed ROUTINE, although the verb forms, "unconscious" /
    # "hosh mein nahi" and the "dhadak/dhadkan" spelling escalated.
    for text, flag in (("swelling of lips and tongue",
                        "severe_allergic_reaction"),
                       ("swelling of the tongue",
                        "severe_allergic_reaction"),
                       ("swelling of my face",
                        "severe_allergic_reaction"),
                       ("swelling of the throat",
                        "severe_allergic_reaction"),
                       ("he lost consciousness", "altered_consciousness"),
                       ("she is not conscious", "altered_consciousness"),
                       ("hosh nahi hai", "altered_consciousness"),
                       ("dil tez dharak raha hai",
                        "palpitations_or_racing_heartbeat"),
                       ("dil ki dharkan tez hai",
                        "palpitations_or_racing_heartbeat"),
                       ("dharkan bohat tez hai",
                        "palpitations_or_racing_heartbeat"),
                       ("dil zor zor se dharak raha hai",
                        "palpitations_or_racing_heartbeat")):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "URGENT", text
        assert flag in r["red_flags"], text
    for text in ("no swelling of lips",
                 "lips are not swollen",
                 "did not lose consciousness",
                 "fully conscious",
                 "hosh mein hai",
                 "dil tez dharak nahi raha",
                 "dharkan tez nahi hai",
                 "mild headache"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "ROUTINE", text


def test_cat_monkey_animal_and_kuttay_bite_wordings_escalate():
    # Cat/monkey/generic animal bites, the "kuttay" spelling and
    # the "ne kata" past form filed ROUTINE, although dog/snake
    # bites and "kutte ne kaat" escalated.
    for text in ("cat bite", "bitten by a cat", "monkey bite",
                 "bitten by a monkey", "animal bite",
                 "bitten by an animal", "kuttay ne kaat liya",
                 "kutte ne kata hai", "saanp ne kata",
                 "billi ne kaat liya", "bandar ne kata",
                 "janwar ne kaat liya", "bichoo ne kaat liya",
                 "بلی نے کاٹا", "کتے نے کاٹ لیا"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "URGENT", text
        assert "animal_bite_or_sting" in r["red_flags"], text
    for text in ("no cat bite", "billi ne nahi kata",
                 "kuttay ne kaat nahi liya", "mosquito bite",
                 "ant bite", "kutta bhonk raha hai",
                 "cat scratch", "mild headache"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "ROUTINE", text


def test_future_faint_and_bohat_chakkar_escalate():
    # Future/modal faint and "bohat chakkar" filed ROUTINE, although
    # about-to-faint and shadeed chakkar escalated.
    for text, flag in (("I feel like I will faint", "fainting"),
                       ("I think I will faint", "fainting"),
                       ("I might faint", "fainting"),
                       ("feeling like I will pass out", "fainting"),
                       ("I will collapse", "fainting"),
                       ("chakkar aa raha hai gir jaunga", "fainting"),
                       ("gir jaungi", "fainting"),
                       ("چکر آ رہا ہے گر جاؤں گا", "fainting"),
                       ("bohat chakkar aa raha hai",
                        "severe_dizziness_or_cannot_stand"),
                       ("bahut chakkar aa raha hai",
                        "severe_dizziness_or_cannot_stand"),
                       ("chakkar bohat aa raha hai",
                        "severe_dizziness_or_cannot_stand"),
                       ("بہت چکر آ رہا ہے",
                        "severe_dizziness_or_cannot_stand")):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "URGENT", text
        assert flag in r["red_flags"], text
    for text in ("I will not faint", "gir nahi jaunga",
                 "bohat chakkar nahi hai",
                 "halka chakkar aa raha hai", "thoda chakkar",
                 "mild dizziness", "a little dizzy", "mild headache"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "ROUTINE", text


def test_dohri_nazar_and_sudden_darkening_escalate():
    # Roman Urdu double vision, sudden-darkening and reversed
    # sudden-blur wordings filed ROUTINE, although English "double
    # vision" / "vision went black" escalated. The negated forms
    # contain the "nazar nahi" cannot-see phrase and must not fire.
    for text in ("dohri nazar aa rahi hai", "dohari nazar hai",
                 "دوہری نظر آ رہی ہے",
                 "aankhon ke aage andhera aa gaya",
                 "آنکھوں کے آگے اندھیرا آ گیا",
                 "sab kala nazar aa raha hai",
                 "everything went dark suddenly",
                 "my vision blacked out",
                 "nazar dhundli ho gayi achanak",
                 "suddenly everything looks blurry",
                 "dohri nazar nahi, kuch nazar nahi aa raha"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "URGENT", text
        assert "vision_loss" in r["red_flags"], text
    for text in ("dohri nazar nahi hai", "دوہری نظر نہیں ہے",
                 "aankhon ke aage andhera nahi hai",
                 "sab kala nazar nahi aa raha",
                 "everything did not go dark",
                 "vision is a little blurry today", "mild headache"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "ROUTINE", text


def test_chest_pressure_word_order_and_dabao_escalate():
    # "pressure on my chest" / "seene par dabao" filed ROUTINE,
    # although "chest pressure" escalated; left-arm travelling pain
    # with the side stated likewise.
    for text, flag in (("I feel pressure on my chest", "chest_pain"),
                       ("pressure in my chest", "chest_pain"),
                       ("pressure in the chest", "chest_pain"),
                       ("seene par dabao hai", "chest_pain"),
                       ("seene mein dabao hai", "chest_pain"),
                       ("seenay par dabao mehsoos ho raha hai",
                        "chest_pain"),
                       ("سینے پر دباؤ ہے", "chest_pain"),
                       ("dard baayein baazu tak ja raha hai",
                        "radiating_arm_or_jaw_pain"),
                       ("dard bayein bazu tak ja raha hai",
                        "radiating_arm_or_jaw_pain"),
                       ("dard jabre tak ja raha hai",
                        "radiating_arm_or_jaw_pain"),
                       ("pain going down my left arm",
                        "radiating_arm_or_jaw_pain")):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "URGENT", text
        assert flag in r["red_flags"], text
    for text in ("no pressure on my chest",
                 "seene par dabao nahi hai",
                 "my blood pressure is 120 over 80",
                 "peer pressure at work",
                 "dard baayein baazu tak nahi ja raha",
                 "baazu mein halka dard hai", "mild headache"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "ROUTINE", text


def test_chest_uneasiness_bechaini_escalates():
    # "seene mein bechaini" / "chest uneasiness" filed ROUTINE,
    # although "chest discomfort" escalated.
    for text in ("seene mein bechaini hai", "seenay mein bechaini hai",
                 "seene me bechaini hai", "seena bechain hai",
                 "سینے میں بے چینی ہے", "chest uneasiness",
                 "uneasiness in my chest",
                 "uneasy feeling in my chest"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "URGENT", text
        assert "chest_pain" in r["red_flags"], text
    for text in ("seene mein bechaini nahi hai",
                 "سینے میں بے چینی نہیں ہے",
                 "no chest uneasiness", "bechaini hai",
                 "general uneasiness", "mild headache"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "ROUTINE", text


def test_heart_dil_pain_escalates():
    # "heart pain" / "dil mein dard" / "seene mein tez dard" filed
    # ROUTINE, although "chest pain" escalated.
    for text in ("dil mein dard hai", "dil me dard hai",
                 "dil dard kar raha hai", "dil dukh raha hai",
                 "heart pain", "pain in my heart",
                 "pain in the heart", "heart hurts",
                 "seene mein tez dard hai",
                 "seenay mein shadeed dard hai",
                 "دل میں درد ہے", "سینے میں تیز درد ہے"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "URGENT", text
        assert "chest_pain" in r["red_flags"], text
    for text in ("no heart pain", "dil mein dard nahi hai",
                 "seene mein tez dard nahi hai",
                 "دل میں درد نہیں ہے", "heartburn hai",
                 "acidity hai", "mild headache"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "ROUTINE", text


def test_short_of_breath_and_saans_takleef_escalate():
    # "short of breath" / "breathing is difficult" / "saans lene mein
    # takleef" filed ROUTINE, although "shortness of breath" and
    # "difficulty breathing" escalated.
    for text in ("I am short of breath", "feeling short of breath",
                 "very short of breath", "breathing is difficult",
                 "difficult to breathe", "very breathless",
                 "laboured breathing",
                 "saans lene mein takleef hai",
                 "saans lene mein dushwari hai",
                 "saans mein takleef hai",
                 "سانس لینے میں تکلیف ہے"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "URGENT", text
        assert "severe_breathlessness" in r["red_flags"], text
    for text in ("not short of breath", "no shortness of breath",
                 "breathing is not difficult",
                 "saans lene mein takleef nahi hai",
                 "سانس لینے میں تکلیف نہیں ہے",
                 "mild breathlessness after stairs",
                 "breathing normally", "mild headache"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "ROUTINE", text


def test_lip_swelling_swelled_up_and_honth_escalate():
    # Singular "lip swelling", past-tense "swelled up" and the
    # "honth" spelling filed ROUTINE, although "lips swelling"
    # and "hont sooj" escalated.
    for text in ("lip swelling", "my lip is swelling",
                 "allergic reaction swelling lips",
                 "my face swelled up", "lips swelled up",
                 "tongue swelled up", "throat swelled up",
                 "honth sooj gaye hain",
                 "allergy se honth sooj gaye"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "URGENT", text
        assert "severe_allergic_reaction" in r["red_flags"], text
    for text in ("no lip swelling", "honth nahi sooje",
                 "mild rash", "khujli ho rahi hai",
                 "swollen ankle", "paon sooj gaya hai",
                 "mild headache"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "ROUTINE", text


def test_limb_weak_word_order_and_taang_kamzor_escalate():
    # "arm is weak" / "weak leg" / "taang kamzor" / Urdu-script limb
    # + kamzor filed ROUTINE, although "arm weak", "arm feels weak"
    # and "tang kamzor" escalated.
    for text in ("my arm is weak", "left leg is weak",
                 "my hand is weak", "weak arm", "weak leg",
                 "both legs are weak", "arms weak",
                 "taang kamzor hai", "pair kamzor ho gaya",
                 "بازو کمزور ہے", "ٹانگ کمزور ہے"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "URGENT", text
        assert "weakness_speech" in r["red_flags"], text
    for text in ("arm is not weak", "no weak arm",
                 "taang kamzor nahi hai", "بازو کمزور نہیں ہے",
                 "I feel weak today", "feeling weak all over",
                 "mild headache"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "ROUTINE", text


def test_numb_limb_side_weak_and_uneven_face_escalate():
    # Adjective-first "numb arm", copula "right side is weak" and
    # "face has drooped" / "face looks uneven" filed ROUTINE, although
    # "arm numb", "right side weak", "face drooping" and "uneven
    # smile" escalated.
    for text in ("numb arm", "my numb leg", "numb hand", "numb face",
                 "right side is weak", "left side is weak",
                 "weak right side", "weak left side",
                 "face has drooped", "mouth has drooped",
                 "face looks uneven", "uneven face"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "URGENT", text
        assert "weakness_speech" in r["red_flags"], text
    for text in ("no numb arm", "numb arm? no",
                 "right side is not weak", "face is not uneven",
                 "numb with cold", "I feel weak today",
                 "mild headache"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "ROUTINE", text


def test_one_sided_face_numbness_roman_urdu_escalates():
    # "chehre ka aik hissa sunn hai" / Urdu-script equivalent filed
    # ROUTINE, although "face numb on one side" and "chehra sunn"
    # escalated.
    for text in ("chehre ka aik hissa sunn hai",
                 "chehre ka ek hissa sunn hai",
                 "chehre ki aik taraf sunn hai",
                 "chehre ki ek taraf sunn hai",
                 "چہرے کا ایک حصہ سن ہے",
                 "چہرے کی ایک طرف سن ہے"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "URGENT", text
        assert "weakness_speech" in r["red_flags"], text
    for text in ("chehre ka aik hissa sunn nahi hai",
                 "چہرے کا ایک حصہ سن نہیں ہے",
                 "no numb face", "mild headache"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "ROUTINE", text


def test_half_face_and_one_side_face_weak_escalate():
    # Half-face / munh numbness and one-sided face weakness filed
    # ROUTINE, although "chehre ka aik hissa sunn" and "right side
    # is weak" escalated.
    for text in ("chehre ka aadha hissa sunn hai",
                 "chehra aadha sunn hai",
                 "munh ka aik hissa sunn hai",
                 "munh ki aik taraf sunn hai",
                 "munh ka aadha hissa sunn hai",
                 "chehre ki dahini taraf sunn hai",
                 "چہرے کا آدھا حصہ سن ہے",
                 "منہ کا ایک حصہ سن ہے",
                 "one side of face weak",
                 "one side of my face is weak",
                 "half face weak",
                 "half of my face is weak",
                 "face weak on one side",
                 "chehre ka aik hissa kamzor hai",
                 "chehre ka aadha hissa kamzor hai",
                 "چہرے کا ایک حصہ کمزور ہے"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "URGENT", text
        assert "weakness_speech" in r["red_flags"], text
    for text in ("chehre ka aadha hissa sunn nahi hai",
                 "munh ka aik hissa sunn nahi hai",
                 "چہرے کا آدھا حصہ سن نہیں ہے",
                 "one side of my face is not weak",
                 "no half face weak",
                 "chehre ka aik hissa kamzor nahi hai",
                 "mild headache"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "ROUTINE", text


def test_face_weak_copula_and_crooked_smile_escalate():
    # Copula/feels face-weakness and crooked-smile wordings filed
    # ROUTINE, although "one side of my face is weak" and "uneven
    # smile" escalated.
    for text in ("one side of face is weak",
                 "face is weak on one side",
                 "my face feels weak", "my face is weak",
                 "chehra kamzor hai", "munh kamzor hai",
                 "چہرہ کمزور ہے",
                 "smile is crooked", "my smile looks crooked",
                 "crooked smile", "muskarahat tedhi hai"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "URGENT", text
        assert "weakness_speech" in r["red_flags"], text
    for text in ("face is not weak", "my face does not feel weak",
                 "chehra kamzor nahi hai", "چہرہ کمزور نہیں ہے",
                 "no crooked smile", "my smile is not crooked",
                 "mild headache"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "ROUTINE", text


def test_mouth_droops_and_face_tilted_one_side_escalate():
    # Mouth/smile droops and Roman Urdu / Urdu-script face-or-mouth
    # tilted to one side filed ROUTINE, although "face droops"
    # escalated.
    for text in ("mouth droops on one side", "mouth droops",
                 "smile droops on one side",
                 "chehra aik taraf jhuk gaya hai",
                 "chehra ek taraf jhuk gaya hai",
                 "munh aik taraf jhuk gaya hai",
                 "munh ek taraf jhuk gaya hai",
                 "چہرہ ایک طرف جھک گیا ہے",
                 "منہ ایک طرف جھک گیا ہے"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "URGENT", text
        assert "weakness_speech" in r["red_flags"], text
    for text in ("mouth does not droop", "no mouth droops",
                 "chehra aik taraf jhuk nahi gaya",
                 "چہرہ ایک طرف نہیں جھکا",
                 "mild headache"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "ROUTINE", text


def test_sagging_lopsided_face_escalates():
    # Sagging / lopsided face wordings and Roman Urdu / Urdu-script
    # latak (hanging) without "aik taraf" filed ROUTINE, although
    # "face droops" and "chehra aik taraf latak gaya" escalated.
    for text in ("face sagging on one side", "my face sagged",
                 "cheek sagging", "mouth sagging on one side",
                 "smile only on one side",
                 "one cheek is drooping", "cheek droops",
                 "lips drooping on one side", "lip droops",
                 "face looks lopsided", "lopsided smile",
                 "lopsided face", "muskarahat aik taraf hai",
                 "chehra latak gaya hai", "munh latak gaya hai",
                 "chehre ka aik hissa latak gaya hai",
                 "چہرہ لٹک گیا ہے"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "URGENT", text
        assert "weakness_speech" in r["red_flags"], text
    for text in ("face is not sagging", "no lopsided smile",
                 "chehra latak nahi gaya",
                 "muskarahat aik taraf nahi hai",
                 "smile is not only on one side",
                 "my face looks tired", "mild headache"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "ROUTINE", text


def test_urdu_script_limb_not_moving_escalates():
    # Urdu-script limb-not-moving and pair/paon Roman Urdu filed
    # ROUTINE, although "bazu nahi hil raha" escalated.
    for text in ("بازو نہیں ہل رہا ہے", "ٹانگ نہیں ہل رہی ہے",
                 "ہاتھ نہیں ہل رہا ہے", "پاؤں نہیں ہل رہا ہے",
                 "بازو ہلا نہیں سکتی", "ٹانگ ہلا نہیں سکتا",
                 "ٹانگ ہلا نہیں سکتی", "ہاتھ ہلا نہیں سکتا",
                 "pair nahi hil raha hai", "paon nahi hil raha hai"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "URGENT", text
        assert "weakness_speech" in r["red_flags"], text
    for text in ("بازو ہل رہا ہے", "ہاتھ ہل رہا ہے",
                 "pair hil raha hai", "mild headache"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "ROUTINE", text


def test_arm_drift_eyelid_droops_weak_grip_escalates():
    # Arm drift/falling, "one eyelid droops", weak grip in one hand
    # and Urdu-script feminine cannot-lift filed ROUTINE, although
    # cannot-lift / drooping eyelid / cannot-grip escalated.
    for text in ("my arm drifts down", "left arm keeps falling down",
                 "my arm keeps dropping down", "one eyelid droops",
                 "my eyelid droops", "grip is weak in one hand",
                 "weak grip in one hand", "ٹانگ اٹھا نہیں سکتی",
                 "ہاتھ اٹھا نہیں سکتی"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "URGENT", text
    for text in ("arm is not drifting down", "eyelid does not droop",
                 "grip is not weak in one hand",
                 "ٹانگ اٹھا سکتی ہے", "mild headache"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "ROUTINE", text


def test_tongue_one_side_mouth_leaking_cannot_close_eye_escalates():
    # Tongue drooping to one side, mouth leaking from one side and
    # English cannot-close-one-eye filed ROUTINE, although face
    # drooping and Roman Urdu aankh band nahi escalated.
    for text in ("my tongue is drooping to one side",
                 "tongue deviates to one side",
                 "my tongue hangs to one side",
                 "my mouth is leaking from one side",
                 "water leaks from one side of my mouth",
                 "I cannot close my left eye",
                 "one eye will not close",
                 "zuban aik taraf latak gayi hai",
                 "munh se pani aik taraf se gir raha hai",
                 "زبان ایک طرف لٹک گئی ہے"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "URGENT", text
    for text in ("tongue is not drooping to one side",
                 "mouth is not leaking from one side",
                 "I can close my left eye",
                 "zuban aik taraf latak nahi gayi",
                 "mild headache"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "ROUTINE", text


def test_hand_function_loss_escalates():
    # Fingers not moving, dropping things from a named hand, clumsy
    # hand and cannot button/hold/open/make-a-fist filed ROUTINE,
    # although cannot-grip and dropping-from-my-hand escalated.
    for text in ("my fingers are not moving",
                 "one hand keeps dropping things",
                 "dropping things from my left hand",
                 "dropping things from my right hand",
                 "my left hand is clumsy",
                 "I cannot button my shirt",
                 "I cannot hold a cup in my right hand",
                 "grip is gone in one hand",
                 "my hand will not open",
                 "I cannot open my left hand",
                 "I cannot make a fist with my right hand",
                 "ungliyan nahi hil rahi hain",
                 "انگلیاں نہیں ہل رہیں"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "URGENT", text
    for text in ("my fingers are moving normally",
                 "not dropping things from my left hand",
                 "my left hand is not clumsy",
                 "I can button my shirt",
                 "I can hold a cup in my right hand",
                 "my hand will open",
                 "I can make a fist with my right hand",
                 "ungliyan hil rahi hain",
                 "انگلیاں ہل رہی ہیں", "mild headache"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "ROUTINE", text


def test_leg_function_loss_escalates():
    # Named-side dragging, knee buckling, leg giving way, stumbling
    # to one side, cannot lift a named foot, leg will not bear
    # weight, tripping over a foot and foot slapping the ground
    # filed ROUTINE, although leg-is-dragging / cannot-lift-my-leg
    # escalated. Bare "cannot walk" stays excluded by design
    # (cannot walk fast/far).
    for text in ("dragging my left leg", "dragging my right foot",
                 "my knee keeps buckling", "my left leg gives way",
                 "I keep stumbling to one side",
                 "I cannot lift my left foot",
                 "I cannot lift my right foot",
                 "my leg will not bear weight",
                 "I keep tripping over my right foot",
                 "my right foot slaps the ground",
                 "ٹانگ گھسیٹ کر چل رہا ہوں"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "URGENT", text
    for text in ("my leg is not dragging",
                 "my knee is not buckling",
                 "my leg does not give way",
                 "not stumbling to one side",
                 "I can lift my left foot",
                 "my leg will bear weight",
                 "not tripping over my right foot",
                 "my foot does not slap the ground",
                 "I can walk normally", "mild headache"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "ROUTINE", text


def test_jumbled_mixed_cannot_find_words_escalates():
    # Jumbled/mixed-up words, cannot find words, words will not come
    # out and talking nonsense filed ROUTINE, although garbled speech
    # and words coming out mixed up escalated.
    for text in ("words are coming out jumbled",
                 "my words are jumbled", "jumbled words",
                 "speech is jumbled", "my words are mixed up",
                 "words are mixed up",
                 "I keep mixing up my words", "mixing up words",
                 "I cannot find my words", "can't find the words",
                 "I cannot find the right words",
                 "struggling to find words",
                 "words will not come out", "words won't come out",
                 "talking nonsense suddenly",
                 "alfaz ulat pulat ho rahe hain",
                 "lafz nahi mil rahe", "alfaz nahi mil rahe",
                 "الفاظ الٹ پلٹ ہو رہے ہیں", "لفظ نہیں مل رہے"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "URGENT", text
    for text in ("words are not jumbled", "no jumbled words",
                 "my words are not mixed up",
                 "I am not mixing up my words",
                 "I can find my words fine", "words come out fine",
                 "not talking nonsense",
                 "alfaz ulat pulat nahi ho rahe",
                 "lafz mil rahe hain",
                 "الفاظ الٹ پلٹ نہیں ہو رہے", "mild headache"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "ROUTINE", text


def test_sudden_drooling_cannot_control_saliva_escalates():
    # Sudden/uncontrolled drooling filed ROUTINE, although mouth
    # leaking from one side escalated. Baby drooling normally and
    # negated forms must not fire.
    for text in ("suddenly drooling", "suddenly started drooling",
                 "I keep drooling", "drooling from one side of my mouth",
                 "drooling from my mouth", "saliva is drooling from my mouth",
                 "saliva leaking from my mouth",
                 "I cannot control my saliva",
                 "drool coming out of my mouth",
                 "munh se raal gir rahi hai", "munh se laar gir rahi hai",
                 "raal tapak rahi hai",
                 "منہ سے رال گر رہی ہے", "منہ سے لعاب گر رہا ہے"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "URGENT", text
    for text in ("not suddenly drooling", "no saliva drooling",
                 "I can control my saliva", "baby is drooling normally",
                 "munh se raal nahi gir rahi",
                 "منہ سے رال نہیں گر رہی", "mild headache"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "ROUTINE", text


def test_sudden_altered_mental_state_escalates():
    # Sudden altered mental state in plain English filed ROUTINE,
    # although sudden confusion and Roman Urdu not-recognising
    # escalated. Bare medicine confusion and negated forms must
    # not fire.
    for text in ("I suddenly feel confused",
                 "I feel confused suddenly",
                 "suddenly feeling confused since morning",
                 "I cannot recognize my family",
                 "can't recognise anyone",
                 "does not recognize anyone suddenly",
                 "she doesn't recognise me",
                 "not recognizing anyone",
                 "does not know who I am",
                 "sudden personality change",
                 "sudden behaviour change",
                 "acting strange suddenly",
                 "suddenly acting strange",
                 "suddenly not himself",
                 "achanak ajeeb bartao kar raha hai",
                 "اچانک عجیب برتاؤ کر رہا ہے"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "URGENT", text
    for text in ("not suddenly feel confused",
                 "I can recognize my family",
                 "he recognizes everyone fine",
                 "no sudden personality change",
                 "not acting strange suddenly",
                 "confused about the medicine timing",
                 "mild headache"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "ROUTINE", text


def test_stiff_neck_became_stiff_cannot_turn_escalates():
    # Became-stiff / cannot-turn neck and Roman Urdu akarr /
    # hil nahi rahi filed ROUTINE, although stiff neck and
    # cannot-bend/move escalated. Negated, can-turn and mild
    # neck ache must not fire.
    for text in ("my neck suddenly became stiff",
                 "my neck became stiff this morning",
                 "neck has become stiff", "my neck went stiff",
                 "I cannot turn my neck", "can't turn my neck",
                 "unable to turn my neck", "unable to move my neck",
                 "unable to bend my neck",
                 "gardan achanak akarr gayi hai",
                 "gardan achanak akad gayi hai",
                 "gardan hil nahi rahi hai",
                 "gardan ghuma nahi sakta",
                 "گردن اچانک اکڑ گئی ہے", "گردن ہل نہیں رہی",
                 "گردن گھما نہیں سکتا"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "URGENT", text
    for text in ("my neck is not stiff", "no stiff neck",
                 "neck did not become stiff",
                 "I can turn my neck fine",
                 "gardan akad nahi gayi", "gardan hil rahi hai",
                 "گردن اکڑ نہیں گئی", "mild neck ache",
                 "mild headache"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "ROUTINE", text


def test_roman_urdu_achanak_inserted_limb_forms_escalate():
    # Achanak inserted between limb and symptom, and taang/taangein
    # spellings, filed ROUTINE although the plain forms escalated.
    # Negated and moving-normally forms must not fire.
    for text in ("mera haath achanak sun ho gaya",
                 "baazu achanak sun ho gaya hai",
                 "taang achanak sun ho gayi",
                 "haath mein achanak sunpan aa gaya hai",
                 "ہاتھ اچانک سن ہو گیا",
                 "ٹانگ اچانک سن ہو گئی",
                 "taang hil nahi rahi hai",
                 "taangein hil nahi rahi hain",
                 "ٹانگیں ہل نہیں رہی",
                 "taang achanak sooj gayi hai",
                 "taang mein achanak soojan aa gayi hai",
                 "ٹانگ اچانک سوج گئی ہے"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "URGENT", text
    for text in ("haath achanak sun nahi hua",
                 "taang achanak sooj nahi gayi",
                 "taangein hil rahi hain",
                 "taang sooji hui nahi hai",
                 "haath thoda sun hai kal se",
                 "mild headache"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "ROUTINE", text


def test_very_low_and_glucose_sugar_forms_escalate():
    # Severity-inserted ("blood sugar is very low"), glucose-synonym
    # ("glucose is low" / "glucose is very high") and Roman Urdu /
    # Urdu-script "sugar bohat kam" forms filed ROUTINE, although
    # "sugar is low" and "sugar is very high" escalated. Negated and
    # slightly/a-bit forms must not fire.
    for text in ("blood sugar is very low", "sugar is very low",
                 "blood sugar is extremely low",
                 "blood sugar is dangerously low",
                 "glucose is low", "glucose low", "low glucose",
                 "blood glucose is low", "glucose is very low",
                 "glucose is very high",
                 "blood glucose is very high", "very high glucose",
                 "glucose is extremely high",
                 "sugar bohat kam ho gayi hai", "sugar bahut kam hai",
                 "sugar bohat low hai",
                 "شوگر بہت کم ہو گئی ہے", "شوگر بہت لو ہے"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "URGENT", text
    for text in ("blood sugar is not very low", "sugar is not low",
                 "glucose is not low", "blood sugar is a bit low",
                 "sugar slightly low", "glucose is normal",
                 "sugar bohat kam nahi hai", "شوگر بہت کم نہیں ہے",
                 "blood sugar is a bit high",
                 "glucose is slightly high",
                 "glucose is not very high", "glucose is a bit high",
                 "sugar bohat low nahi hai", "mild headache"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "ROUTINE", text


def test_present_tense_vision_seizure_spreading_pain_escalate():
    # Present-tense / inserted-word forms filed ROUTINE with a normal
    # reading: "vision went dark", "everything went black", singular
    # "aankh ke saamne andhera", Urdu-script andhera, "daura par raha
    # hai" (seizure happening now) and spreading pain "dard baazu tak
    # phail raha hai" / "pain is spreading to my jaw", although the
    # completed/plain forms escalated. Negated forms, a room going
    # dark and bare "dard phail raha hai" (no destination) must not fire.
    for text in ("my vision went dark suddenly", "vision went dark",
                 "everything went black suddenly",
                 "aankh ke saamne andhera aa gaya",
                 "aankh ke samne andhera aa gaya hai",
                 "آنکھوں کے سامنے اندھیرا آ گیا",
                 "آنکھ کے سامنے اندھیرا آ گیا",
                 "daura par raha hai", "us ko daura par raha hai",
                 "dora par raha hai", "doura par raha hai",
                 "دورہ پڑ رہا ہے",
                 "dard baazu tak phail raha hai",
                 "dard kandhay tak phail raha hai",
                 "dard jabray tak phail raha hai",
                 "درد بازو تک پھیل رہا ہے",
                 "pain is spreading to my jaw",
                 "pain is spreading to my left arm"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "URGENT", text
    for text in ("vision did not go dark",
                 "everything did not go black",
                 "aankh ke saamne andhera nahi aaya",
                 "آنکھوں کے سامنے اندھیرا نہیں آیا",
                 "daura nahi par raha", "دورہ نہیں پڑ رہا",
                 "dard baazu tak nahi phail raha",
                 "pain is not spreading to my jaw",
                 "room went dark when light went out",
                 "dard phail raha hai", "mild headache"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "ROUTINE", text


def test_not_passing_urine_and_bilkul_forms_escalate():
    # Present-tense / output / bilkul-inserted inability-to-urinate
    # forms filed ROUTINE with a normal reading, although "cannot
    # pass urine" and "peshab nahi aa raha" escalated. Passing urine
    # normally must not fire.
    for text in ("not passing urine", "I am not passing urine",
                 "he is not passing any urine",
                 "not passing any urine since morning",
                 "did not pass urine", "didn't pass urine",
                 "no urine output", "urine output has stopped",
                 "not producing urine", "no urine coming out",
                 "urine is not coming", "urine not coming out",
                 "cannot pass any urine", "can't pass any urine",
                 "peshab bilkul nahi aa raha hai",
                 "peshab bilkul nahi ho raha",
                 "peshab bilkul band hai",
                 "peshab bilkul ruk gaya hai",
                 "peshab aa hi nahi raha hai",
                 "peshab ho hi nahi raha",
                 "urine bilkul nahi aa raha",
                 "پیشاب بالکل نہیں آ رہا", "پیشاب بالکل بند ہے",
                 "پیشاب آ ہی نہیں رہا"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "URGENT", text
    for text in ("passing urine normally",
                 "no problem passing urine",
                 "no difficulty passing urine",
                 "I passed urine normally",
                 "urine is coming normally",
                 "peshab aa raha hai",
                 "peshab bilkul theek aa raha hai",
                 "پیشاب آ رہا ہے", "mild headache"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "ROUTINE", text


def test_pregnancy_mixed_language_and_movement_stopped_escalate():
    # Mixed-language / movement-stopped forms filed ROUTINE with a
    # normal reading, although "hamal mein khoon", "pregnant hoon
    # bleeding" and "bachay ki harkat nahi" escalated. Negated and
    # normal-movement forms must not fire.
    for text in ("pregnancy mein khoon aa raha hai",
                 "pregnancy me khoon aa raha hai",
                 "pregnancy mein bleeding ho rahi hai",
                 "hamla hoon bleeding ho rahi hai",
                 "haamla hoon bleeding",
                 "woh hamla hai bleeding ho rahi hai",
                 "hamla aurat ko khoon aa raha hai",
                 "bacha hil nahi raha",
                 "pait mein bacha hil nahi raha hai",
                 "bachay ki harkat band ho gayi hai",
                 "bachay ki harkat ruk gayi hai",
                 "بچہ ہل نہیں رہا", "بچے کی حرکت بند ہو گئی",
                 "بچے کی حرکت رک گئی ہے"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "URGENT", text
    for text in ("pregnancy mein khoon nahi hai",
                 "pregnancy mein bleeding nahi hai",
                 "hamla hoon bleeding nahi ho rahi",
                 "hamla aurat ko khoon nahi aa raha",
                 "bacha hil raha hai",
                 "bachay ki harkat band nahi hui",
                 "bachay ki harkat theek hai",
                 "بچہ ہل رہا ہے", "بچے کی حرکت بند نہیں ہوئی",
                 "pregnant, routine checkup", "mild headache"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "ROUTINE", text


def test_limb_nahi_pa_raha_forms_escalate():
    # "nahi pa raha/rahi" (not able to) limb forms filed ROUTINE with
    # a normal reading, although "utha nahi sakta" and "hil nahi raha"
    # escalated. Able forms and not lifting a weight must not fire.
    for text in ("haath utha nahi pa raha hai",
                 "haath utha nahi pa rahi",
                 "baazu utha nahi pa raha hoon",
                 "bazu hila nahi pa raha",
                 "tang utha nahi pa rahi",
                 "taang hil nahi pa rahi hai",
                 "taangein utha nahi pa raheen",
                 "pair hila nahi pa raha",
                 "haath hil nahi pa raha",
                 "baazu hil nahi pa rahi",
                 "ہاتھ اٹھا نہیں پا رہا",
                 "بازو اٹھا نہیں پا رہی",
                 "ٹانگ ہل نہیں پا رہی",
                 "ٹانگیں اٹھا نہیں پا رہیں",
                 "ہاتھ ہلا نہیں پا رہا"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "URGENT", text
    for text in ("haath utha pa raha hoon",
                 "baazu theek utha raha hoon",
                 "taang hil rahi hai",
                 "haath hila pa raha hoon",
                 "wazan utha nahi pa raha",
                 "box utha nahi pa raha",
                 "ہاتھ اٹھا پا رہا ہوں",
                 "mild headache"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "ROUTINE", text


def test_infant_not_feeding_pi_and_has_not_fed_forms_escalate():
    # "pi" spelling, stopped/refusing and has-not-fed forms filed
    # ROUTINE with a normal reading, although the "pee" spelling and
    # "baby is not feeding" escalated. Feeding normally must not fire.
    for text in ("bacha doodh nahi pi raha hai",
                 "bachi doodh nahi pi rahi",
                 "nawzaida bacha doodh nahi pi raha",
                 "nawzaida bachi doodh nahi pi rahi hai",
                 "bachay ne doodh peena band kar diya hai",
                 "bachi ne doodh peena band kar diya",
                 "bacha doodh peene se inkaar kar raha hai",
                 "bachi doodh peene se inkaar kar rahi hai",
                 "baby has not fed since morning",
                 "newborn has not fed all day",
                 "infant has not fed since last night",
                 "baby has not been feeding today",
                 "baby is too sleepy to feed",
                 "newborn is too sleepy to feed",
                 "بچی دودھ نہیں پی رہی",
                 "نوزائیدہ بچی دودھ نہیں پی رہی ہے"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "URGENT", text
    for text in ("bacha doodh pi raha hai",
                 "bachi doodh pee rahi hai",
                 "baby fed well this morning",
                 "newborn is feeding normally",
                 "baby is awake and feeding",
                 "بچہ دودھ پی رہا ہے",
                 "mild headache"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "ROUTINE", text


def test_tongue_swelling_zabaan_jeebh_forms_escalate():
    # "zabaan/zaban" spellings and the "jeebh" synonym for tongue
    # filed ROUTINE with a normal reading, although "zuban sooj"
    # escalated. Negated forms must not fire.
    for text in ("zabaan sooj gayi hai",
                 "zabaan sooji hui hai",
                 "zaban sooj gayi",
                 "jeebh sooj gayi hai",
                 "jeebh sooji hui hai",
                 "جیبھ سوج گئی ہے"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "URGENT", text
    for text in ("zabaan sooji nahi hai",
                 "jeebh sooji nahi hai",
                 "zabaan theek hai",
                 "mild rash",
                 "mild headache"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "ROUTINE", text


def test_mouth_cheek_swelling_forms_escalate():
    # Mouth/cheek swelling filed ROUTINE with a normal reading,
    # although lip/tongue/face swelling escalated. Negated forms
    # and a mild rash must not fire.
    for text in ("mouth swelling",
                 "mouth is swelling",
                 "mouth is swollen",
                 "swollen mouth",
                 "swelling of the mouth",
                 "cheeks swelling",
                 "cheeks are swollen",
                 "swollen cheeks",
                 "munh sooj gaya hai",
                 "munh sooja hua hai",
                 "mooh sooj gaya",
                 "gaal sooj gaya hai",
                 "gaal sooje hue hain",
                 "منہ سوج گیا ہے",
                 "گال سوج گیا ہے"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "URGENT", text
    for text in ("mouth is not swollen",
                 "no mouth swelling",
                 "munh sooja nahi hai",
                 "gaal sooje nahi hain",
                 "mild rash",
                 "mild headache"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "ROUTINE", text


def test_neck_jaw_and_has_swollen_forms_escalate():
    # Neck/jaw swelling and "has/have swollen" forms filed ROUTINE
    # with a normal reading, although face/mouth swelling escalated.
    # Negated forms and a mild rash must not fire.
    for text in ("neck swelling",
                 "neck is swollen",
                 "swollen neck",
                 "neck has swollen",
                 "swelling in my neck",
                 "jaw swelling",
                 "jaw is swollen",
                 "swollen jaw",
                 "jaw has swollen",
                 "lips have swollen",
                 "tongue has swollen",
                 "face has swollen",
                 "mouth has swollen",
                 "cheeks have swollen",
                 "throat has swollen",
                 "gardan sooj gayi hai",
                 "gardan sooji hui hai",
                 "jabda sooj gaya hai",
                 "گردن سوج گئی ہے",
                 "جبڑا سوج گیا ہے"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "URGENT", text
    for text in ("neck is not swollen",
                 "no neck swelling",
                 "jaw is not swollen",
                 "gardan sooji nahi hai",
                 "jabda sooja nahi hai",
                 "mild rash",
                 "mild headache"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "ROUTINE", text


def test_swelling_in_around_and_mein_soojan_forms_escalate():
    # "Swelling in/around my ..." and Roman Urdu "X mein soojan"
    # filed ROUTINE with a normal reading, although "swelling of
    # my ..." escalated. Negated forms and a mild rash must not fire.
    for text in ("swelling in my lips",
                 "swelling in my tongue",
                 "swelling in my face",
                 "swelling in my throat",
                 "swelling in my mouth",
                 "swelling in my cheeks",
                 "swelling in my jaw",
                 "swelling around my lips",
                 "swelling around my mouth",
                 "swelling around my face",
                 "swelling around my throat",
                 "munh mein soojan hai",
                 "gaal mein soojan hai",
                 "hont mein soojan hai",
                 "gardan mein soojan hai",
                 "zuban mein soojan hai",
                 "منہ میں سوجن ہے",
                 "گردن میں سوجن ہے"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "URGENT", text
    for text in ("no swelling in my lips",
                 "no swelling around my mouth",
                 "munh mein soojan nahi hai",
                 "gardan mein soojan nahi hai",
                 "mild rash",
                 "mild headache"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "ROUTINE", text


def test_swelling_started_getting_worse_forms_escalate():
    # Swelling that has started / is getting worse and Roman Urdu
    # "X par soojan aa gayi" / "soojan badh rahi" filed ROUTINE with
    # a normal reading, although the present-tense forms escalated.
    # Negated forms and a mild rash must not fire.
    for text in ("my lips have started swelling",
                 "my tongue has started swelling",
                 "my face has started swelling",
                 "my throat has started swelling",
                 "swelling has started in my lips",
                 "swelling has started in my throat",
                 "swelling is getting worse in my lips",
                 "swelling is increasing in my throat",
                 "honton par soojan aa gayi hai",
                 "chehre par soojan aa gayi hai",
                 "munh par soojan aa gayi hai",
                 "gale mein soojan badh rahi hai",
                 "ہونٹوں پر سوجن آ گئی ہے",
                 "چہرے پر سوجن آ گئی ہے"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "URGENT", text
    for text in ("my lips have not started swelling",
                 "no swelling has started in my lips",
                 "honton par soojan nahi aayi",
                 "gale mein soojan nahi badh rahi",
                 "mild rash",
                 "mild headache"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "ROUTINE", text


def test_feels_swollen_and_throat_tightness_forms_escalate():
    # "X feels swollen" and throat-tightness forms filed ROUTINE with
    # a normal reading, although "X is swollen" escalated. Negated
    # forms, a mild rash, and a non-airway site must not fire.
    for text in ("my tongue feels swollen",
                 "my lips feel swollen",
                 "my face feels swollen",
                 "my throat feels swollen",
                 "my mouth feels swollen",
                 "my cheeks feel swollen",
                 "my neck feels swollen",
                 "my jaw feels swollen",
                 "my throat feels tight",
                 "throat tightness",
                 "gala tang ho raha hai",
                 "gale mein tangi hai",
                 "گلہ تنگ ہو رہا ہے"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "URGENT", text
    for text in ("my tongue does not feel swollen",
                 "my lips do not feel swollen",
                 "no throat tightness",
                 "my ankle feels swollen",
                 "mild rash",
                 "mild headache"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "ROUTINE", text


def test_puffy_and_phool_swelling_forms_escalate():
    # "Puffy / puffing up" and Roman Urdu "X phool gaya" filed
    # ROUTINE with a normal reading, although "X is swollen"
    # escalated. Negated forms, a mild rash, and a non-airway
    # site must not fire.
    for text in ("my lips are puffy",
                 "my face is puffy",
                 "puffy lips",
                 "puffy face",
                 "my tongue is puffy",
                 "my cheeks are puffy",
                 "my face is puffing up",
                 "lips puffed up",
                 "face puffed up",
                 "chehra phool gaya hai",
                 "hont phool gaye hain",
                 "munh phool gaya hai",
                 "gaal phool gaye hain",
                 "چہرہ پھول گیا ہے",
                 "ہونٹ پھول گئے ہیں"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "URGENT", text
    for text in ("my lips are not puffy",
                 "no puffy lips",
                 "chehra phool nahi gaya",
                 "hont phool nahi gaye",
                 "my ankle is puffy",
                 "mild rash",
                 "mild headache"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "ROUTINE", text


def test_enlarged_and_airway_narrowing_forms_escalate():
    # "Enlarged / getting bigger" for an airway site and
    # throat/airway narrowing filed ROUTINE with a normal
    # reading, although "X is swollen" escalated. Negated
    # forms, a mild rash, and a non-airway site must not fire.
    for text in ("my tongue is enlarged",
                 "enlarged tongue",
                 "my lips are enlarged",
                 "my face is enlarged",
                 "my tongue is getting bigger",
                 "my lips are getting bigger",
                 "my face is getting bigger",
                 "my tongue is too big for my mouth",
                 "my throat is narrowing",
                 "throat narrowing",
                 "my airway is narrowing",
                 "airway is closing",
                 "zuban badi ho gayi hai",
                 "hont bare ho gaye hain",
                 "chehra bada ho gaya hai",
                 "زبان بڑی ہو گئی ہے",
                 "ہونٹ بڑے ہو گئے ہیں"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "URGENT", text
    for text in ("my tongue is not enlarged",
                 "no enlarged tongue",
                 "my lips are not getting bigger",
                 "my throat is not narrowing",
                 "no airway narrowing",
                 "zuban badi nahi hui",
                 "hont bare nahi hue",
                 "my ankle is enlarged",
                 "mild rash",
                 "mild headache"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "ROUTINE", text


def test_blocked_airway_and_saliva_forms_escalate():
    # Blocked-airway / cannot-swallow-saliva wordings filed ROUTINE
    # with a normal reading, although "airway is closing" and
    # "cannot swallow my saliva" escalated. Negated forms and a
    # mild rash must not fire.
    for text in ("my airway is blocked",
                 "airway blockage",
                 "my throat is blocked",
                 "throat blockage",
                 "saliva is dripping from my mouth",
                 "drool is dripping from my mouth",
                 "thook nigla nahi ja raha hai",
                 "thook bahar gir raha hai",
                 "saans ki naali band lag rahi hai",
                 "gala band lag raha hai",
                 "سانس کی نالی بند لگ رہی ہے",
                 "تھوک نگلا نہیں جا رہا"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "URGENT", text
    for text in ("no airway blockage",
                 "my airway is not blocked",
                 "my throat is not blocked",
                 "saliva is not dripping",
                 "thook nigla ja raha hai",
                 "mild rash",
                 "mild headache"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "ROUTINE", text


def test_oral_tingling_itching_and_noisy_breathing_escalate():
    # Oral tingling/itching, stridor/noisy breathing and sudden
    # hoarse/muffled voice filed ROUTINE with a normal reading,
    # although lip/tongue swelling escalated. Negated forms, a
    # non-airway site and a mild rash must not fire.
    for text in ("my lips are tingling",
                 "tingling in my lips",
                 "my tongue is tingling",
                 "tingling in my tongue",
                 "my mouth is tingling",
                 "my throat is itching",
                 "itching in my throat",
                 "my mouth is itching",
                 "my lips are itching",
                 "honton mein jhanjhanahat hai",
                 "zuban mein jhanjhanahat hai",
                 "munh mein khujli ho rahi hai",
                 "gale mein khujli ho rahi hai",
                 "ہونٹوں میں جھنجھناہٹ ہے",
                 "منہ میں کھجلی ہو رہی ہے",
                 "stridor",
                 "noisy breathing",
                 "my breathing is noisy",
                 "whistling sound when breathing",
                 "suddenly hoarse",
                 "my voice suddenly became hoarse",
                 "sudden hoarseness",
                 "my voice is suddenly muffled"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "URGENT", text
    for text in ("my lips are not tingling",
                 "no tingling in my lips",
                 "my tongue is not tingling",
                 "no itching in my throat",
                 "my mouth is not itching",
                 "honton mein jhanjhanahat nahi hai",
                 "munh mein khujli nahi ho rahi",
                 "no noisy breathing",
                 "my breathing is not noisy",
                 "my voice is not suddenly muffled",
                 "my ankle is tingling",
                 "itchy arm",
                 "mild rash",
                 "mild headache"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "ROUTINE", text


def test_oral_numbness_sunn_pan_forms_escalate():
    # Oral numbness in Roman Urdu / Urdu script (sunn pan, plural
    # "hont sunn ho gaye") filed ROUTINE with a normal reading,
    # although English lip/tongue numbness escalated. Negated
    # forms, a non-airway site and a mild rash must not fire.
    for text in ("honton mein sunn pan hai",
                 "honton par sunn pan hai",
                 "hont sunn ho gaye hain",
                 "munh mein sunn pan hai",
                 "zuban mein sunn pan hai",
                 "gale mein sunn pan hai",
                 "chehre par sunn pan hai",
                 "ہونٹ سن ہو گئے ہیں",
                 "زبان سن ہو گئی ہے",
                 "منہ سن ہو گیا ہے",
                 "ہونٹوں میں سن پن ہے",
                 "منہ میں سن پن ہے",
                 "گلہ سن ہو گیا ہے"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "URGENT", text
    for text in ("honton mein sunn pan nahi hai",
                 "munh sunn nahi hua",
                 "ہونٹ سن نہیں ہوئے",
                 "ہونٹوں میں سن پن نہیں ہے",
                 "pair mein sunn pan hai",
                 "my lips are not numb",
                 "no numbness in my lips",
                 "mild rash",
                 "mild headache"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "ROUTINE", text


def test_blue_grey_skin_nails_forms_escalate():
    # Adjective-first blue nails/fingertips and blue/grey skin, lips
    # or face filed ROUTINE with a normal reading, although
    # "fingernails are blue" escalated. Negated forms, blue
    # lipstick/clothing, a blue bruise and a mild rash must not fire.
    for text in ("blue fingernails",
                 "blue fingertips",
                 "blue nails",
                 "my skin looks blue",
                 "skin turning blue",
                 "my skin is turning grey",
                 "skin turned grey",
                 "my lips are grey",
                 "lips turning grey",
                 "grey lips",
                 "my face looks grey",
                 "face turning gray",
                 "naakhun neelay ho gaye hain",
                 "jild neeli ho gayi hai",
                 "hont surmai ho gaye hain",
                 "ناخن نیلے ہو گئے ہیں",
                 "جلد نیلی ہو گئی ہے",
                 "ہونٹ سرمئی ہو گئے ہیں"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "URGENT", text
    for text in ("no blue fingernails",
                 "fingernails are not blue",
                 "my skin is not turning grey",
                 "lips are not grey",
                 "no grey lips",
                 "naakhun neelay nahi hue",
                 "ناخن نیلے نہیں ہوئے",
                 "blue lipstick",
                 "wearing a blue shirt",
                 "blue bruise on my arm",
                 "mild rash",
                 "mild headache"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "ROUTINE", text


def test_suddenly_pale_mottled_skin_forms_escalate():
    # Suddenly pale / pale-and-clammy / mottled skin, face or lips
    # gone white, and Roman Urdu / Urdu-script pale forms filed
    # ROUTINE with a normal reading, although "clammy skin"
    # escalated. Negated forms, a bit pale, ordinary sweating in
    # heat and a mild rash must not fire.
    for text in ("my skin is pale and clammy",
                 "suddenly pale",
                 "I have suddenly gone pale",
                 "my face went white",
                 "face has gone white",
                 "my lips have gone white",
                 "mottled skin",
                 "my skin is mottled",
                 "skin looks mottled",
                 "chehra peela par gaya hai",
                 "rang peela par gaya hai",
                 "hont safed par gaye hain",
                 "jild thandi aur chipchipi hai",
                 "چہرہ پیلا پڑ گیا ہے",
                 "ہونٹ سفید پڑ گئے ہیں",
                 "جلد ٹھنڈی اور چپچپی ہے"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "URGENT", text
    for text in ("my skin is not pale and clammy",
                 "I am not suddenly pale",
                 "my face has not gone white",
                 "no mottled skin",
                 "chehra peela nahi para",
                 "چہرہ پیلا نہیں پڑا",
                 "my skin is a bit pale",
                 "sweating in the heat",
                 "mild rash",
                 "mild headache"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "ROUTINE", text


def test_ashen_cold_damp_skin_forms_escalate():
    # Ashen face / cold-damp or grey-and-clammy skin filed ROUTINE
    # with a normal reading, although "clammy skin" escalated.
    # Negated forms and a mild rash must not fire.
    for text in ("ashen face",
                 "my face looks ashen",
                 "my face is ashen",
                 "skin feels cold and damp",
                 "cold damp skin",
                 "my skin is cold and sweaty",
                 "skin is grey and clammy",
                 "face has turned grey",
                 "jild thandi aur paseenay wali hai",
                 "thandi chipchipi jild hai",
                 "جلد ٹھنڈی اور پسینے والی ہے",
                 "ٹھنڈی چپچپی جلد ہے"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "URGENT", text
    for text in ("no ashen face",
                 "my face is not ashen",
                 "skin is not cold and damp",
                 "no cold damp skin",
                 "skin is not grey and clammy",
                 "jild thandi aur paseenay wali nahi hai",
                 "جلد ٹھنڈی اور پسینے والی نہیں ہے",
                 "mild rash",
                 "mild headache"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "ROUTINE", text


def test_waxy_bloodless_colour_drained_forms_escalate():
    # Waxy / bloodless skin or face and colour-drained forms filed
    # ROUTINE with a normal reading, although "clammy skin" and
    # suddenly-pale forms escalated. Negated forms, a waxing
    # appointment and a mild rash must not fire.
    for text in ("waxy skin",
                 "my skin looks waxy",
                 "my face looks waxy",
                 "bloodless face",
                 "my face is bloodless",
                 "my lips are bloodless",
                 "face drained of colour",
                 "face drained of color",
                 "my colour has drained",
                 "chehre ka rang ur gaya hai",
                 "rang bilkul ur gaya hai",
                 "jild mom jaisi lag rahi hai",
                 "چہرے کا رنگ اڑ گیا ہے",
                 "جلد موم جیسی لگ رہی ہے"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "URGENT", text
    for text in ("my skin is not waxy",
                 "no waxy skin",
                 "no bloodless face",
                 "my face is not bloodless",
                 "face is not drained of colour",
                 "chehre ka rang nahi ura",
                 "چہرے کا رنگ نہیں اڑا",
                 "waxing appointment for my skin",
                 "mild rash",
                 "mild headache"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "ROUTINE", text


def test_suddenly_swollen_airway_and_unable_to_swallow_escalate():
    # Adverb/whole-site swelling and unable-to-swallow forms filed
    # ROUTINE with a normal reading, although "tongue is swollen"
    # and "cannot swallow" escalated. Negated forms, a suddenly
    # swollen ankle (non-airway site) and a mild rash must not fire.
    for text in ("my tongue is suddenly swollen",
                 "my lips are suddenly swollen",
                 "my face is suddenly swollen",
                 "my throat is suddenly swollen",
                 "swelling of my whole face",
                 "my whole face has swollen",
                 "I am suddenly unable to swallow water",
                 "not able to swallow saliva",
                 "zuban achanak sooj gayi hai",
                 "chehra achanak sooj gaya hai",
                 "hont achanak sooj gaye hain",
                 "paani nahi nigal sakta",
                 "زبان اچانک سوج گئی ہے",
                 "چہرہ اچانک سوج گیا ہے",
                 "پانی نگل نہیں سکتا"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "URGENT", text
    for text in ("my tongue is not suddenly swollen",
                 "no swelling of my whole face",
                 "I am not unable to swallow water",
                 "zuban achanak sooj nahi gayi",
                 "زبان اچانک سوج نہیں گئی",
                 "my ankle is suddenly swollen",
                 "able to swallow water",
                 "mild rash",
                 "mild headache"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "ROUTINE", text


def test_uncontrolled_drooling_saliva_flowing_forms_escalate():
    # Uncontrolled / cannot-stop drooling and saliva-flowing
    # (raal beh rahi) forms filed ROUTINE with a normal reading,
    # although sudden drooling and cannot-control-saliva escalated.
    # Negated forms, a baby drooling normally and a mild rash must
    # not fire.
    for text in ("I am drooling uncontrollably",
                 "uncontrolled drooling",
                 "I cannot stop drooling",
                 "can't stop drooling",
                 "saliva is flowing from my mouth",
                 "saliva flowing out of my mouth",
                 "drool is flowing from my mouth",
                 "I am drooling and cannot close my mouth",
                 "munh se raal beh rahi hai",
                 "munh se laar beh rahi hai",
                 "منہ سے رال بہہ رہی ہے",
                 "رال بہہ رہی ہے"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "URGENT", text
    for text in ("I am not drooling uncontrollably",
                 "no uncontrolled drooling",
                 "I can stop drooling",
                 "saliva is not flowing from my mouth",
                 "munh se raal nahi beh rahi",
                 "منہ سے رال نہیں بہہ رہی",
                 "baby is drooling normally",
                 "mild rash",
                 "mild headache"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "ROUTINE", text


def test_sudden_voice_loss_throat_closed_forms_escalate():
    # Sudden voice-loss and throat-closed forms filed ROUTINE with
    # a normal reading, although sudden hoarseness and throat
    # closing escalated. Negated forms, a mild sore throat and a
    # voice a bit hoarse since yesterday must not fire.
    for text in ("my voice has suddenly gone",
                 "voice suddenly gone",
                 "I suddenly lost my voice",
                 "my voice suddenly disappeared",
                 "my throat feels closed",
                 "my throat is closed up",
                 "awaz achanak band ho gayi hai",
                 "awaz achanak chali gayi hai",
                 "gala band mehsoos ho raha hai",
                 "اچانک آواز بند ہو گئی ہے",
                 "آواز اچانک چلی گئی ہے"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "URGENT", text
    for text in ("my voice has not suddenly gone",
                 "I have not suddenly lost my voice",
                 "my throat does not feel closed",
                 "awaz achanak band nahi hui",
                 "آواز اچانک بند نہیں ہوئی",
                 "mild sore throat",
                 "voice is a bit hoarse since yesterday",
                 "mild rash",
                 "mild headache"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "ROUTINE", text


def test_sudden_limb_not_moving_achanak_and_suddenly_numb_escalate():
    # "achanak" between limb and "hil nahi raha/rahi", and English
    # limb-"suddenly numb", filed ROUTINE with a normal reading,
    # although the forms without "achanak" and "went numb" escalated.
    # A limb moving again, negated numbness and mild tingling must
    # not fire.
    for text in ("taang achanak hil nahi rahi hai",
                 "haath achanak hil nahi raha",
                 "baazu achanak hil nahi raha",
                 "pair achanak hil nahi raha",
                 "my arm suddenly numb",
                 "leg suddenly numb",
                 "ٹانگ اچانک ہل نہیں رہی",
                 "ہاتھ اچانک ہل نہیں رہا"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "URGENT", text
    for text in ("taang achanak hil rahi hai",
                 "arm is not suddenly numb",
                 "haath achanak sunn nahi hua",
                 "mild tingling in foot since yesterday",
                 "mild rash",
                 "mild headache"):
        r = evaluate(128, 84, pulse=72, symptoms_text=text,
                     medicine_taken=True)
        assert r["level"] == "ROUTINE", text
