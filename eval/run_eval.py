"""Synthetic evaluation harness. No real patient data, no network, no cost.

Run: python3 eval/run_eval.py
Reports extraction accuracy, red-flag recall, false-urgent rate on negated
symptoms, and dialogue completion across scripted synthetic scenarios.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from sehatcall.dialogue import CallSession
from sehatcall.extraction import extract_bp
from sehatcall.safety import detect_red_flags, evaluate

# (spoken text, expected systolic, expected diastolic)
EXTRACTION_CASES = [
    ("128 over 84", 128, 84), ("168 over 102", 168, 102),
    ("My BP is 145 over 92", 145, 92), ("120/80", 120, 80),
    ("میرا بی پی ۱۲۸ اور ۸۴ ہے", 128, 84),
    ("one hundred twenty over eighty", 120, 80),
    ("aik so atthais chaurasi", 128, 84),
    ("aik so chalees nabbe", 140, 90),
    ("one hundred fifty over ninety five", 150, 95),
    ("135 over 85 pulse 72", 135, 85),
    ("BP 160 100", 160, 100), ("110 over 70", 110, 70),
]

RED_FLAG_CASES = [
    "I have chest pain", "seene mein dard hai", "cannot breathe",
    "saans nahi aa raha", "weakness in arm", "bol nahi pa raha",
    "vision loss", "severe headache", "shadeed sir dard", "behosh ho gaya",
]
NEGATED_CASES = [
    "no chest pain", "not breathless, no chest pain", "nahi, seene mein dard nahi",
    "I feel fine", "none", "no symptoms",
]

# (answers list, expected final state, expected level)
DIALOGUE_CASES = [
    (["128 over 84", "yes", "yes taken", "none"], "done", "ROUTINE"),
    (["168 over 102 and I have chest pain"], "urgent", "URGENT"),
    (["185 over 110", "yes", "yes", "none"], "urgent", "URGENT"),
    (["165 over 100", "yes", "no", "none"], "done", "REVIEW"),
    (["400 over 84", "128 over 84", "yes", "yes", "none"], "done", "ROUTINE"),
    (["128 over 84", "no ghalat", "130 over 85", "yes", "yes", "none"], "done", "ROUTINE"),
    (["140 over 90", "yes", "nahi li", "no chest pain"], "done", "ROUTINE"),
    (["aik so atthais chaurasi", "yes", "yes", "none"], "done", "ROUTINE"),
]


def main():
    ok = sum(1 for text, s, d in EXTRACTION_CASES
             if (extract_bp(text)["systolic"], extract_bp(text)["diastolic"]) == (s, d))
    recall = sum(1 for t in RED_FLAG_CASES if detect_red_flags(t))
    false_urgent = sum(1 for t in NEGATED_CASES if detect_red_flags(t))
    dlg_ok = 0
    for answers, want_state, want_level in DIALOGUE_CASES:
        s = CallSession()
        s.start()
        for a in answers:
            s.handle(a)
        if s.state == want_state and s.summary()["level"] == want_level:
            dlg_ok += 1
        else:
            print(f"  dialogue miss: {answers} -> {s.state}/{s.summary()['level']}")
    print(f"extraction accuracy : {ok}/{len(EXTRACTION_CASES)}")
    print(f"red-flag recall     : {recall}/{len(RED_FLAG_CASES)}")
    print(f"false urgent (neg.) : {false_urgent}/{len(NEGATED_CASES)}")
    print(f"dialogue completion : {dlg_ok}/{len(DIALOGUE_CASES)}")
    passed = (ok == len(EXTRACTION_CASES) and recall == len(RED_FLAG_CASES)
              and false_urgent == 0 and dlg_ok == len(DIALOGUE_CASES))
    print("EVAL", "PASS" if passed else "FAIL")
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
