# SehatCall — voice-first hypertension follow-up

Twilio Voice AI Hackathon, **Track 1: The Voice AI Agent**.
Builder: Muhammad Zain Mushtaq, Multan, Pakistan. Solo build.

> The follow-up call that never forgets a reading.

A patient with a basic phone calls SehatCall, speaks today's blood pressure
in Urdu or English, confirms the numbers, answers medicine and symptom
questions, and a clean summary appears on the clinician dashboard.
**Deterministic safety rules decide escalation. Extraction only records what
the patient said. The agent never diagnoses and never gives medicine dose
advice. Synthetic data only.**

## Why voice
Hypertension follow-up fails when patients cannot use apps, cannot read
forms, or forget readings. A normal phone call in Urdu/English reaches them.

## Safety design (the innovation)
- Red-flag screen every call: chest pain, severe breathlessness,
  weakness/speech change, vision loss, severe headache, fainting.
  Any red flag stops the routine flow and gives an urgent-care script.
- Very high readings (>=180 systolic or >=120 diastolic) go to urgent
  human review. High readings (>=160), very low readings (<90 systolic
  or <60 diastolic), and extreme or implausible pulse values go to
  clinician/human review — never filed as routine.
- Implausible values are re-asked. Numbers are repeated back for confirmation.
- Missed medicine is noted for the clinician only. No dose advice, ever.
- Every rule fired is written to the call summary audit trail.

## Run locally (under 10 minutes)
```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python app.py            # http://localhost:5000  clinician dashboard
python -m pytest tests/ -q   # or: python3 run_tests.py (stdlib, no install)
python3 eval/run_eval.py      # synthetic evaluation harness
```
Text-mode demo call:
```bash
curl -X POST localhost:5000/api/call/start -H 'Content-Type: application/json' -d '{"patient_code":"DEMO1"}'
# then POST /api/call/step with session_id and text: "128 over 84", "yes", "yes taken", "none"
# red-flag demo: first answer "168 over 102 and I have chest pain"
```

## Twilio integration
- `POST /twilio/voice` — TwiML Gather speech webhook. Works on a free
  trial account today. Point your Twilio number's voice webhook here.
- `POST /twilio/voice/step` — dialogue step webhook.
- `GET /twilio/conversation-relay/config` — Conversation Relay stub.
  Conversation Relay is not available on trial accounts; the hackathon
  $25 promo code (request by 22 Jan 2027, 12:00 PM Pacific) unlocks it.
  The same dialogue/safety core sits behind both transports.

## Architecture
```
Patient phone -> Twilio number -> Gather webhook / Conversation Relay
  -> Flask app -> dialogue state machine -> extraction (Urdu/English)
  -> deterministic safety rules -> clinician dashboard + audit summary
```

## Evaluation (synthetic, refreshed 27 Dec 2026)
`python3 eval/run_eval.py`: extraction 12/12, red-flag recall 10/10,
false urgent on negated symptoms 0/6, dialogue completion 8/8.
`python3 run_tests.py`: 194 passed, 0 failed, 1 skipped in an environment
without Flask on 27 Dec 2026; the suite contains 195 tests including the
Flask endpoint test. Negated symptoms ("no chest pain") do not escalate;
implausible readings are re-asked; Urdu compound numbers supported.

## Deploy the synthetic demo
The included `render.yaml` defines a free Render web service:
- Build: `pip install -r requirements.txt`
- Start: `gunicorn app:app --bind 0.0.0.0:$PORT --workers 1 --threads 8 --timeout 120`
- Health check: `/health`
- Twilio voice webhook: `POST /twilio/voice`

After deployment, test the public frontend, backend API and Twilio TwiML
routes with synthetic data only:

```bash
python3 scripts/live_smoke_test.py https://YOUR-DEPLOYED-APP.example
```

The free hosted demo may sleep when idle and its synthetic JSON data is
ephemeral. It must not be used with real patient data.

## Status
MVP: extraction, safety engine, dialogue, interactive browser demo,
clinician dashboard, Twilio Gather webhook, tests and evaluation harness.
The synthetic demo is live at https://zainmushtaq5439.pythonanywhere.com/
and the existing Twilio trial number's voice webhook is connected to it.
The project was submitted early to Devpost on 26 Dec 2026:
https://devpost.com/software/sehatcall. The selected 2-minute-9-second
synthetic demo screen recording is public at https://youtu.be/ngzqQ47_Xfk
on Zyn Malik @ZynMalikDev; it is not a live Twilio call recording.
Remaining before the 25 Jan 2027, 5 PM Pacific deadline: push/redeploy the
latest local safety changes, enable an eligible Twilio transport
(Conversation Relay, Agent Connect, Media Streams or Elastic SIP
Trunking), verify one carefully limited synthetic live call, update the
demo/submission with live-call proof, and keep the project available
through judging. Synthetic data only; no clinical validation claimed.

## Licence
MIT. See LICENSE.
