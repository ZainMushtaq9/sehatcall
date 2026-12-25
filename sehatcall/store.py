"""Synthetic data store. No real patient data.

The hosted demo uses an ephemeral JSON file. Writes are atomic so the
dashboard cannot read a half-written file during a concurrent call.
"""
import json
import os
import tempfile
import threading
from datetime import date, timedelta

_LOCK = threading.RLock()
_DEFAULT_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "synthetic.json")
_PATH = os.environ.get("SEHATCALL_DATA_PATH", _DEFAULT_PATH)
_MAX_CALLS = 200


def seed():
    patients = []
    base = [(128, 84), (132, 86), (145, 92), (168, 102), (122, 80)]
    for i in range(5):
        readings = []
        for d in range(6):
            systolic, diastolic = base[i]
            readings.append({
                "date": str(date.today() - timedelta(days=(5 - d) * 7)),
                "systolic": systolic + (d % 3) - 1,
                "diastolic": diastolic + (d % 2),
            })
        patients.append({
            "code": f"DEMO{i + 1}",
            "label": f"Synthetic Patient {i + 1}",
            "language": "Urdu/English",
            "readings": readings,
        })
    return {"patients": patients, "calls": []}


def _normalise(data):
    if not isinstance(data, dict):
        return seed()
    patients = data.get("patients")
    calls = data.get("calls")
    if not isinstance(patients, list) or not isinstance(calls, list):
        return seed()
    return {"patients": patients, "calls": calls[-_MAX_CALLS:]}


def load():
    with _LOCK:
        if os.path.exists(_PATH):
            try:
                with open(_PATH, encoding="utf-8") as handle:
                    return _normalise(json.load(handle))
            except (OSError, ValueError):
                # A corrupt ephemeral demo file must not take the whole
                # dashboard/webhook down. Reseed synthetic data only.
                data = seed()
                save(data)
                return data
        data = seed()
        save(data)
        return data


def save(data):
    data = _normalise(data)
    directory = os.path.dirname(os.path.abspath(_PATH))
    os.makedirs(directory, exist_ok=True)
    fd, temp_path = tempfile.mkstemp(prefix=".synthetic-", suffix=".tmp", dir=directory)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(data, handle, indent=2)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp_path, _PATH)
    finally:
        if os.path.exists(temp_path):
            os.unlink(temp_path)


_LEVEL_RANK = {"ROUTINE": 0, "REVIEW": 1, "URGENT": 2}


def add_call(summary):
    """Append a completed call once, idempotently by call_id.

    A later summary for the same call_id may only raise severity; a stale
    retry can never downgrade an URGENT record back to ROUTINE.
    """
    with _LOCK:
        data = load()
        call_id = summary.get("call_id")
        if call_id:
            for i, existing in enumerate(data["calls"]):
                if existing.get("call_id") == call_id:
                    if (_LEVEL_RANK.get(summary.get("level"), -1)
                            > _LEVEL_RANK.get(existing.get("level"), -1)):
                        data["calls"][i] = summary
                        save(data)
                        return summary
                    return existing
        data["calls"].append(summary)
        data["calls"] = data["calls"][-_MAX_CALLS:]
        save(data)
    return summary
