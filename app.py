"""Twilio Voice AI assistant.

Call flow:
  1. Twilio hits POST /voice when a call comes in. We greet the caller and
     start listening for speech.
  2. Twilio transcribes the speech and hits POST /respond with SpeechResult.
  3. We answer (Claude if ANTHROPIC_API_KEY is set, otherwise a local FAQ
     fallback), speak the reply, and listen again.
"""
import os

from flask import Flask, request, Response
from twilio.twiml.voice_response import VoiceResponse, Gather

app = Flask(__name__)

BUSINESS_NAME = os.environ.get("BUSINESS_NAME", "our company")
HUMAN_NUMBER = os.environ.get("HUMAN_NUMBER", "")  # E.164, e.g. +254700000000
SYSTEM_PROMPT = (
    f"You are a friendly phone assistant for {BUSINESS_NAME}. "
    "Answer in one or two short sentences, since the reply is spoken aloud. "
    "If you cannot help, offer to transfer the caller to a human."
)

FAQ = {
    "hours": "We are open Monday to Friday, eight in the morning to six in the evening.",
    "price": "Our basic plan starts at fifty dollars a month. Would you like more detail?",
    "location": "We are based in Nairobi, with online support available everywhere.",
}

_sessions = {}  # CallSid -> list of {"role", "content"} turns


def ask_llm(call_sid, user_text):
    """Return a reply using Claude when configured, otherwise the FAQ fallback."""
    history = _sessions.setdefault(call_sid, [])
    history.append({"role": "user", "content": user_text})

    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if api_key:
        try:
            import anthropic

            client = anthropic.Anthropic(api_key=api_key)
            msg = client.messages.create(
                model=os.environ.get("CLAUDE_MODEL", "claude-haiku-5-5"),
                max_tokens=150,
                system=SYSTEM_PROMPT,
                messages=history[-10:],
            )
            reply = msg.content[0].text.strip()
        except Exception as exc:  # keep the call alive if the API fails
            app.logger.error("LLM error: %s", exc)
            reply = "Sorry, I had trouble with that. Could you say it again?"
    else:
        lowered = user_text.lower()
        reply = None
        for keyword, answer in FAQ.items():
            if keyword in lowered:
                reply = answer
                break
        if reply is None:
            reply = "I'm not sure about that. I can share our hours, prices, or location."

    history.append({"role": "assistant", "content": reply})
    return reply


def listen(response):
    gather = Gather(
        input="speech",
        action="/respond",
        method="POST",
        speech_timeout="auto",
        language="en-US",
    )
    response.append(gather)
    # Runs if the caller says nothing.
    response.say("Are you still there? Goodbye for now.")
    return response


def twiml(response):
    return Response(str(response), mimetype="text/xml")


@app.route("/voice", methods=["POST"])
def voice():
    resp = VoiceResponse()
    resp.say(f"Hello, thanks for calling {BUSINESS_NAME}. How can I help you today?")
    return twiml(listen(resp))


@app.route("/respond", methods=["POST"])
def respond():
    call_sid = request.values.get("CallSid", "unknown")
    speech = (request.values.get("SpeechResult") or "").strip()
    resp = VoiceResponse()

    if not speech:
        return twiml(listen(resp))

    if any(word in speech.lower() for word in ("human", "agent", "person", "transfer")):
        if HUMAN_NUMBER:
            resp.say("Connecting you to a team member now.")
            resp.dial(HUMAN_NUMBER)
        else:
            resp.say("I can't transfer you right now. Please call back during business hours.")
            resp.hangup()
        return twiml(resp)

    reply = ask_llm(call_sid, speech)
    resp.say(reply)
    return twiml(listen(resp))


@app.route("/", methods=["GET"])
def health():
    return "Voice assistant is running."


if __name__ == "__main__":
    app.run(port=int(os.environ.get("PORT", 5000)), debug=False)
