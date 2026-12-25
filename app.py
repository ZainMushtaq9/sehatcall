"""SehatCall MVP — Twilio Voice AI Hackathon Track 1.

Rules decide, extraction is deterministic. No diagnosis, no dose advice.
Synthetic data only.
"""
import os
import re
import time
import uuid
from xml.sax.saxutils import escape

from flask import Flask, Response, jsonify, render_template, request
from werkzeug.exceptions import HTTPException

from sehatcall.dialogue import CallSession
from sehatcall.extraction import extract_bp
from sehatcall.safety import evaluate
from sehatcall.store import add_call, load

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 64 * 1024

# One Gunicorn worker is used in production because call sessions are kept
# in memory. Sessions expire so a public demo cannot grow without limit.
SESSIONS = {}
SESSION_TTL_SECONDS = 30 * 60
MAX_SESSIONS = 500
_PATIENT_CODE = re.compile(r"^[A-Za-z0-9_-]{1,32}$")


def _prune_sessions(now=None):
    now = time.time() if now is None else now
    expired = [sid for sid, item in SESSIONS.items()
               if now - item[1] > SESSION_TTL_SECONDS]
    for sid in expired:
        SESSIONS.pop(sid, None)
    while len(SESSIONS) >= MAX_SESSIONS:
        oldest = min(SESSIONS, key=lambda sid: SESSIONS[sid][1])
        SESSIONS.pop(oldest, None)


def _put_session(sid, session):
    _prune_sessions()
    SESSIONS[sid] = (session, time.time())
    return session


def _get_session(sid):
    _prune_sessions()
    item = SESSIONS.get(sid)
    if item is None:
        return None
    session, _created = item
    SESSIONS[sid] = (session, time.time())
    return session


def _json_body():
    body = request.get_json(silent=True)
    return body if isinstance(body, dict) else {}


def _clean_text(value, limit=2000):
    if value is None:
        return ""
    return str(value)[:limit]


@app.after_request
def add_security_headers(response):
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "no-referrer")
    response.headers.setdefault(
        "Content-Security-Policy",
        "default-src 'self'; script-src 'self' 'unsafe-inline'; "
        "style-src 'self' 'unsafe-inline'; img-src 'self' data:; "
        "connect-src 'self'; base-uri 'self'; frame-ancestors 'none'",
    )
    if request.path == "/" or request.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
    return response


@app.errorhandler(HTTPException)
def handle_http_error(error):
    if request.path.startswith("/api/") or request.path == "/health":
        return jsonify({"error": error.name.lower(), "status": error.code}), error.code
    return Response(
        f"<!doctype html><title>{error.code}</title><h1>{error.code} {escape(error.name)}</h1>"
        "<p>SehatCall synthetic demo. <a href=\"/\">Return to dashboard</a>.</p>",
        status=error.code,
        mimetype="text/html",
    )


@app.errorhandler(Exception)
def handle_unexpected_error(error):
    app.logger.exception("Unhandled SehatCall error")
    if request.path.startswith("/api/") or request.path == "/health":
        return jsonify({"error": "internal server error", "status": 500}), 500
    return Response(
        "<!doctype html><title>500</title><h1>500 Internal Server Error</h1>"
        "<p>The synthetic demo hit a server error. <a href=\"/\">Return to dashboard</a>.</p>",
        status=500,
        mimetype="text/html",
    )


def twiml(say, gather=True):
    safe_say = escape(str(say))
    if gather:
        body = (
            '<Response><Gather input="speech dtmf" action="/twilio/voice/step" '
            'method="POST" timeout="8" speechTimeout="auto" '
            'language="en-US" hints="blood pressure, systolic, diastolic, '
            'medicine, chest pain, breathlessness, none, yes, no" '
            'actionOnEmptyResult="true">'
            f'<Say>{safe_say}</Say></Gather>'
            '<Say>I did not hear you. Please call again.</Say></Response>'
        )
    else:
        body = f'<Response><Say>{safe_say}</Say><Hangup/></Response>'
    return Response(body, mimetype="text/xml")


@app.get("/")
def dashboard():
    data = load()
    calls = list(reversed(data.get("calls", [])))[:20]
    urgent = [c for c in calls if c.get("level") == "URGENT"]
    return render_template(
        "dashboard.html",
        patients=data.get("patients", []),
        calls=calls,
        urgent=urgent,
    )


@app.get("/health")
def health():
    return jsonify({"status": "ok", "service": "sehatcall", "synthetic_only": True})


@app.post("/api/extract")
def api_extract():
    text = _clean_text(_json_body().get("text", ""))
    bp = extract_bp(text)
    return jsonify({
        **bp,
        "safety": evaluate(bp["systolic"], bp["diastolic"], bp["pulse"], text),
    })


@app.post("/api/call/start")
def api_start():
    body = _json_body()
    patient_code = _clean_text(body.get("patient_code", "DEMO1"), 32).strip() or "DEMO1"
    if not _PATIENT_CODE.fullmatch(patient_code):
        return jsonify({"error": "invalid patient_code"}), 400
    sid = str(uuid.uuid4())
    session = _put_session(sid, CallSession(patient_code=patient_code))
    return jsonify({"session_id": sid, "agent": session.start(), "state": session.state})


@app.post("/api/call/step")
def api_step():
    body = _json_body()
    session = _get_session(_clean_text(body.get("session_id", ""), 128))
    if session is None:
        return jsonify({"error": "unknown session"}), 404
    reply = session.handle(_clean_text(body.get("text", "")))
    done = session.state in ("done", "urgent", "incomplete")
    summary = session.summary() if done else None
    if done:
        add_call(summary)
    return jsonify({
        "agent": reply,
        "state": session.state,
        "done": done,
        "summary": summary,
    })


# Twilio voice webhook. Gather works on the trial account; Conversation
# Relay is enabled only after the hackathon promo/upgrade path is verified.
@app.post("/twilio/voice")
def twilio_voice():
    sid = _clean_text(request.form.get("CallSid") or str(uuid.uuid4()), 128)
    session = _put_session(sid, CallSession(patient_code="DEMO1"))
    return twiml(session.start())


@app.post("/twilio/voice/step")
def twilio_step():
    sid = _clean_text(request.form.get("CallSid", ""), 128)
    session = _get_session(sid) if sid else None
    if session is None:
        session = _put_session(sid or str(uuid.uuid4()), CallSession())
        return twiml(session.start())
    text = _clean_text(
        request.form.get("SpeechResult") or request.form.get("Digits") or ""
    )
    reply = session.handle(text)
    if session.state in ("done", "urgent", "incomplete"):
        add_call(session.summary())
        return twiml(reply, gather=False)
    return twiml(reply)


@app.get("/twilio/conversation-relay/config")
def relay_config():
    """Conversation Relay configuration stub for the post-promo transport."""
    return jsonify({
        "mode": "stub",
        "websocket_url": os.environ.get("RELAY_WS_URL", "wss://YOUR-HOST/relay"),
        "welcome_greeting": "Assalamualaikum, this is SehatCall.",
        "language": "en-US",
        "fallback_webhook": "/twilio/voice",
        "note": (
            "Conversation Relay is not available on trial accounts; request "
            "the hackathon $25 promo code by 22 Jan 2027 Pacific."
        ),
    })


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
