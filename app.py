"""Twilio Voice AI assistant (English or Swahili).

Call flow:
  1. Twilio hits POST /voice when a call comes in. We greet the caller and
     start listening for speech.
  2. Twilio transcribes the speech and hits POST /respond with SpeechResult.
  3. We answer (Claude if ANTHROPIC_API_KEY is set, otherwise a local FAQ),
     speak the reply, and listen again.

Set SPEECH_LANGUAGE=sw-KE in .env to run the call in Swahili.
"""
import hmac
import os
import re

from dotenv import load_dotenv
from flask import Flask, request, Response
from twilio.twiml.voice_response import VoiceResponse, Gather

load_dotenv()  # read settings from .env, if present

app = Flask(__name__)

BUSINESS_NAME = os.environ.get("BUSINESS_NAME", "our company")
HUMAN_NUMBER = os.environ.get("HUMAN_NUMBER", "")  # E.164, e.g. +254700000000
LANG = os.environ.get("SPEECH_LANGUAGE", "en-US")  # "en-US" or "sw-KE"

STRINGS = {
    "en-US": {
        "greeting": "Hello, thanks for calling {name}. How can I help you today?",
        "still_there": "Are you still there? Goodbye for now.",
        "connecting": "Connecting you to a team member now.",
        "no_transfer": "I can't transfer you right now. Please call back during business hours.",
        "llm_error": "Sorry, I had trouble with that. Could you say it again?",
        "fallback": "I'm not sure about that. I can share our hours, prices, or location.",
        "system": (
            "You are a friendly phone assistant for {name}. "
            "Answer in one or two short sentences, since the reply is spoken aloud. "
            "If you cannot help, offer to transfer the caller to a human."
        ),
        "faq": {
            "hours": "We are open Monday to Friday, eight in the morning to six in the evening.",
            "price": "Our basic plan starts at fifty dollars a month. Would you like more detail?",
            "how much": "Our basic plan starts at fifty dollars a month. Would you like more detail?",
            "location": "We are based in Nairobi, with online support available everywhere.",
        },
        "transfer_words": ("human", "agent", "person", "transfer"),
    },
    "sw-KE": {
        "greeting": "Habari, asante kwa kupiga simu {name}. Naweza kukusaidia vipi leo?",
        "still_there": "Bado uko hapo? Kwaheri kwa sasa.",
        "connecting": "Ninakuunganisha na mwanatimu sasa hivi.",
        "no_transfer": "Siwezi kukuunganisha sasa hivi. Tafadhali piga tena wakati wa saa za kazi.",
        "llm_error": "Samahani, nimepata tatizo. Tafadhali rudia.",
        "fallback": "Sina uhakika kuhusu hilo. Naweza kukueleza saa za kazi, bei, au mahali tulipo.",
        "system": (
            "Wewe ni msaidizi wa simu mwenye urafiki wa {name}. "
            "Jibu kwa Kiswahili kwa sentensi moja au mbili fupi, kwa sababu jibu litasomwa kwa sauti. "
            "Ikiwa huwezi kusaidia, mpe mpigaji simu chaguo la kuzungumza na binadamu."
        ),
        "faq": {
            "saa": "Tuko wazi Jumatatu hadi Ijumaa, saa mbili asubuhi hadi saa kumi na mbili jioni.",
            "bei": "Mpango wetu wa msingi unaanza shilingi elfu sita kwa mwezi. Ungependa maelezo zaidi?",
            "mahali": "Tuko Nairobi, na msaada wa mtandaoni unapatikana kila mahali.",
        },
        "transfer_words": ("binadamu", "mtu", "mwanatimu", "unganisha"),
    },
}

if LANG not in STRINGS:
    raise ValueError(f"SPEECH_LANGUAGE must be one of {list(STRINGS)}, got {LANG!r}")
S = STRINGS[LANG]
_sessions = {}  # CallSid -> list of {"role", "content"} turns

# Words that mark a caller's speech as Swahili. Anything else is treated as English.
SW_MARKERS = {"habari", "jambo", "hujambo", "mambo", "asante", "nataka", "ngapi",
              "tafadhali", "sijui", "karibu", "bei", "saa", "mahali", "binadamu",
              "ndiyo", "hapana"}
GREETINGS = {
    "sw-KE": ({"habari", "jambo", "hujambo", "mambo", "hamjambo"},
              "Habari! Karibu. Naweza kukusaidia vipi leo?"),
    "en-US": ({"hello", "hi", "hey"}, "Hello! How can I help you today?"),
}


def detect_lang(text):
    words = set(text.lower().replace("?", " ").replace(",", " ").split())
    return "sw-KE" if words & SW_MARKERS else "en-US"


def ask_llm(call_sid, user_text, reply_lang):
    """Return (reply, language). Uses Claude when configured, otherwise the FAQ."""
    R = STRINGS[reply_lang]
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
                system=R["system"].format(name=BUSINESS_NAME),
                messages=history[-10:],
            )
            reply = msg.content[0].text.strip()
        except Exception as exc:  # keep the call alive if the API fails
            app.logger.error("LLM error: %s", exc)
            reply = R["llm_error"]
    else:
        lowered = user_text.lower()
        reply = None
        # Match FAQ keywords in both languages, so either can trigger an answer.
        for lang_strings in STRINGS.values():
            for keyword, answer in lang_strings["faq"].items():
                if keyword in lowered:
                    reply = answer
                    break
            if reply:
                break
        if reply is None:
            tokens = set(re.findall(r"[a-z]+", lowered))
            for words, answer in GREETINGS.values():
                if tokens & words:
                    reply = answer
                    break
        if reply is None:
            reply = R["fallback"]

    history.append({"role": "assistant", "content": reply})
    return reply


def listen(response):
    gather = Gather(
        input="speech",
        action="/respond",
        method="POST",
        speech_timeout="auto",
        language=LANG,
    )
    response.append(gather)
    # Runs if the caller says nothing.
    response.say(S["still_there"], language=LANG)
    return response


def twiml(response):
    return Response(str(response), mimetype="text/xml")


@app.route("/voice", methods=["POST"])
def voice():
    resp = VoiceResponse()
    resp.say(S["greeting"].format(name=BUSINESS_NAME), language=LANG)
    return twiml(listen(resp))


@app.route("/respond", methods=["POST"])
def respond():
    call_sid = request.values.get("CallSid", "unknown")
    speech = (request.values.get("SpeechResult") or "").strip()
    resp = VoiceResponse()

    if not speech:
        return twiml(listen(resp))

    transfer_words = sum((v["transfer_words"] for v in STRINGS.values()), ())
    if any(word in speech.lower() for word in transfer_words):
        if HUMAN_NUMBER:
            resp.say(S["connecting"], language=LANG)
            resp.dial(HUMAN_NUMBER)
        else:
            resp.say(S["no_transfer"], language=LANG)
            resp.hangup()
        return twiml(resp)

    reply_lang = detect_lang(speech)
    reply = ask_llm(call_sid, speech, reply_lang)
    resp.say(reply, language=reply_lang)
    return twiml(listen(resp))


@app.route("/", methods=["GET"])
def health():
    return "Voice assistant is running."


@app.route("/call", methods=["POST", "GET"])
def outbound_call():
    """Place an outbound call to a number, which then talks to the assistant.

    Protected by CALL_TOKEN: pass ?token=... and ?to=+E.164number.
    """
    expected = os.environ.get("CALL_TOKEN", "")
    token = request.values.get("token", "")
    if not expected or not hmac.compare_digest(token, expected):
        return Response("Forbidden", status=403)

    to = request.values.get("to", "").strip()
    if not re.fullmatch(r"\+[1-9]\d{6,14}", to):
        return Response("Invalid 'to' number. Use E.164 format, e.g. +254700000000.", status=400)

    sid = os.environ.get("TWILIO_ACCOUNT_SID", "")
    auth = os.environ.get("TWILIO_AUTH_TOKEN", "")
    from_number = os.environ.get("TWILIO_FROM_NUMBER", "")
    base = os.environ.get("PUBLIC_BASE_URL", request.host_url.rstrip("/"))
    if not (sid and auth and from_number):
        return Response("Outbound calling is not configured.", status=500)

    from twilio.rest import Client

    client = Client(sid, auth)
    call = client.calls.create(to=to, from_=from_number, url=f"{base}/voice", method="POST")
    return {"status": "calling", "to": to, "call_sid": call.sid}


if __name__ == "__main__":
    app.run(port=int(os.environ.get("PORT", 5000)), debug=False)
