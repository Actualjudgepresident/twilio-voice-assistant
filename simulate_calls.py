"""Simulate phone calls against the app without a Twilio number.

Sends the same webhook requests Twilio would send, prints what the caller
hears, and writes a transcript to SIMULATED_CALLS.md.

Usage:
    python simulate_calls.py            # English
    SPEECH_LANGUAGE=sw-KE python simulate_calls.py
"""
import os
import re
import xml.etree.ElementTree as ET

from app import app, LANG

client = app.test_client()
lines = [f"# Simulated call transcript (language: {LANG})", ""]


def spoken(xml_text, silent=False):
    """Return what the caller hears, from the TwiML <Say> elements."""
    root = ET.fromstring(xml_text)
    out = []
    for el in root:
        if el.tag == "Gather" and not silent:
            break  # anything after Gather only plays if the caller stays silent
        if el.tag == "Say":
            out.append(el.text or "")
        elif el.tag == "Dial":
            out.append("[transfer to human]")
        elif el.tag == "Hangup":
            out.append("[call ends]")
    return out


def run_call(title, turns):
    """turns: list of caller speech strings; '' simulates silence."""
    sid = "SIM" + re.sub(r"\W", "", title)[:20]
    lines.append(f"## {title}")
    lines.append("")
    r = client.post("/voice", data={"CallSid": sid})
    for line in spoken(r.data.decode()):
        lines.append(f"- **Assistant:** {line}")
    for speech in turns:
        shown = speech if speech else "(silence)"
        lines.append(f"- **Caller:** {shown}")
        r = client.post("/respond", data={"CallSid": sid, "SpeechResult": speech})
        for line in spoken(r.data.decode(), silent=(speech == "")):
            lines.append(f"- **Assistant:** {line}")
        if "[call ends]" in r.data.decode() or "[transfer" in r.data.decode():
            break
    lines.append("")


if LANG == "sw-KE":
    run_call("Maswali ya saa na bei", ["saa zenu ni zipi", "bei ni ngapi"])
    run_call("Kuzungumza na binadamu", ["nataka binadamu"])
    run_call("Kimya", [""])
else:
    run_call("Hours and price", ["what are your hours", "how much is it"])
    run_call("Asking for a human", ["I want to talk to a human"])
    run_call("Silence", [""])

out_path = "SIMULATED_CALLS.md" if LANG == "en-US" else "SIMULATED_CALLS_sw.md"
with open(out_path, "w", encoding="utf-8") as f:
    f.write("\n".join(lines) + "\n")

print("\n".join(lines))
print(f"\nSaved transcript to {out_path}")
