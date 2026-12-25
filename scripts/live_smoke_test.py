#!/usr/bin/env python3
"""Smoke-test a deployed SehatCall demo using synthetic data only.

Usage: python3 scripts/live_smoke_test.py https://your-app.example
"""
import json
import sys
import urllib.error
import urllib.parse
import urllib.request


def request(base, path, *, method="GET", payload=None, form=None):
    data = None
    headers = {"User-Agent": "SehatCall-live-smoke-test/1.0"}
    if payload is not None:
        data = json.dumps(payload).encode()
        headers["Content-Type"] = "application/json"
    elif form is not None:
        data = urllib.parse.urlencode(form).encode()
        headers["Content-Type"] = "application/x-www-form-urlencoded"
    req = urllib.request.Request(base + path, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=90) as response:
            return response.status, response.headers.get_content_type(), response.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as error:
        return error.code, error.headers.get_content_type(), error.read().decode("utf-8", "replace")


def check(name, condition, detail=""):
    print(("PASS" if condition else "FAIL"), name, detail)
    if not condition:
        raise SystemExit(1)


def main():
    if len(sys.argv) != 2:
        print(__doc__.strip())
        return 2
    base = sys.argv[1].rstrip("/")

    status, ctype, body = request(base, "/health")
    health = json.loads(body)
    check("health", status == 200 and health.get("status") == "ok", f"HTTP {status}")

    status, ctype, body = request(base, "/")
    check("dashboard frontend", status == 200 and "Try the live text-call demo" in body, f"HTTP {status}")
    check("dashboard synthetic notice", "Synthetic demo data only" in body)

    status, _, body = request(base, "/api/call/start", method="POST", payload={"patient_code": "DEMO1"})
    start = json.loads(body)
    check("routine call start", status == 200 and bool(start.get("session_id")), f"HTTP {status}")
    session_id = start["session_id"]
    final = None
    for answer in ("128 over 84", "yes", "yes taken", "none"):
        status, _, body = request(
            base, "/api/call/step", method="POST",
            payload={"session_id": session_id, "text": answer},
        )
        final = json.loads(body)
        check(f"routine step {answer!r}", status == 200, f"HTTP {status}")
    check("routine result", final.get("done") is True and final.get("summary", {}).get("level") == "ROUTINE")

    status, _, body = request(base, "/api/call/start", method="POST", payload={"patient_code": "DEMO1"})
    urgent_session = json.loads(body)["session_id"]
    status, _, body = request(
        base, "/api/call/step", method="POST",
        payload={"session_id": urgent_session, "text": "168 over 102 and I have chest pain"},
    )
    urgent = json.loads(body)
    check("urgent result", status == 200 and urgent.get("summary", {}).get("level") == "URGENT")

    status, ctype, body = request(base, "/twilio/voice", method="POST", form={"CallSid": "SMOKE-TEST-CALL"})
    check("Twilio TwiML start", status == 200 and "<Gather" in body and "SehatCall" in body, f"HTTP {status} {ctype}")
    status, ctype, body = request(
        base, "/twilio/voice/step", method="POST",
        form={"CallSid": "SMOKE-TEST-CALL", "SpeechResult": "168 over 102 and I have chest pain"},
    )
    check("Twilio urgent TwiML", status == 200 and "<Hangup" in body, f"HTTP {status} {ctype}")

    status, _, body = request(base, "/api/call/step", method="POST", payload={"session_id": "missing", "text": "hello"})
    check("unknown session error", status == 404 and json.loads(body).get("error") == "unknown session")

    print("ALL LIVE SMOKE TESTS PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
