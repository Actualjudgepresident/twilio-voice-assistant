# Voice AI Assistant on Twilio

A phone assistant that answers calls, listens to the caller with Twilio speech recognition, replies with Claude (or a built-in FAQ when no API key is set), and transfers to a human on request.

## Setup

```powershell
cd C:\Users\Administrator\twilio-voice-assistant
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
```

Edit `.env` with your values.

## Run locally

```powershell
python app.py
```

Expose port 5000 to Twilio with ngrok:

```powershell
ngrok http 5000
```

In the Twilio Console, open your phone number, and under **Voice Configuration → A call comes in**, choose **Webhook**, set the URL to `https://<your-ngrok-id>.ngrok-free.app/voice`, and method **HTTP POST**.

Call the number and speak.

## How it works

| Route | Purpose |
|---|---|
| `POST /voice` | Greets the caller and starts speech capture (`<Gather input="speech">`). |
| `POST /respond` | Receives the transcript, asks Claude for a reply, speaks it, and listens again. |

Transfer keywords (`human`, `agent`, `person`, `transfer`) dial `HUMAN_NUMBER` when set.

## Outbound calls

`POST /call?token=...&to=+E164number` makes the app call a phone number, which then talks to the assistant. Set `TWILIO_ACCOUNT_SID`, `TWILIO_AUTH_TOKEN`, `TWILIO_FROM_NUMBER`, and a long random `CALL_TOKEN` in `.env`. It needs a Twilio number to call from, and the server must be reachable (ngrok). Keep `CALL_TOKEN` secret, since anyone with it can place calls.

## Swahili

Set `SPEECH_LANGUAGE=sw-KE` in `.env` to run calls in Swahili. The greeting, FAQ, transfer keywords, and Claude's replies switch to Swahili. Twilio's support for `sw-KE` depends on the speech provider and model you use, so test it with a real call before relying on it.

## Notes

- Conversation history is kept in memory per call, so it resets when the server restarts.
- Use a Twilio trial account only with verified numbers.
