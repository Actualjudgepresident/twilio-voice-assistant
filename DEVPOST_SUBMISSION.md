# Devpost submission: Voice AI Assistant on Twilio

## Project title
Voice AI Assistant

## Tagline
A phone assistant that answers callers with AI, speaks English or Swahili, and hands off to a human when needed.

## Status
Working prototype. The call logic is tested with simulated Twilio requests. It has not yet been run on a live Twilio phone number.

## Inspiration
Many small businesses miss calls after hours or during busy periods. A phone assistant can answer common questions immediately, and still connect the caller to a person when it matters.

## What it does
- Answers incoming calls on a Twilio phone number with a spoken greeting for Slender Touch Ventures Ltd.
- Listens to the caller with Twilio speech recognition.
- Replies with Claude, or with a built-in FAQ when no API key is set.
- Supports English and Swahili: greetings, FAQ answers, and transfer keywords work in both languages, and replies follow the caller's language.
- Transfers the call to a human team member when the caller asks for one, if a transfer number is set.

## How we built it
- **Twilio Programmable Voice**: incoming calls, `<Gather input="speech">` for transcription, `<Say>` for replies, `<Dial>` for transfers.
- **Python and Flask**: two webhook routes, `/voice` and `/respond`, that return TwiML.
- **Anthropic Claude API**: generates short, spoken-style replies with a system prompt for the business.
- **ngrok**: exposes the local server to Twilio during development.

## How we tested it
- Automated checks of both webhook routes in English and Swahili, including silence, FAQ questions, and transfer requests.
- A simulation script (`simulate_calls.py`) that sends the same requests Twilio would send and saves a transcript (`SIMULATED_CALLS.md`, `SIMULATED_CALLS_sw.md`).

## Challenges we ran into
Phone replies must be short and clear when spoken, so the system prompt asks for one or two sentences. Calls also need a fallback when the caller is silent or the AI request fails, so the app keeps the call alive with a prompt and a graceful message. Twilio's speech recognition listens for one language per turn, so the app's listening language is set in configuration, not detected per caller.

## Accomplishments
- A complete call flow from speech in to speech out, using only webhooks and TwiML.
- English and Swahili support in one codebase.
- A fallback mode that works without any AI key.

## What we learned
Voice AI is mostly conversation design: short answers, clear handoffs, and graceful recovery from silence or errors.

## What's next
- Run on a live Twilio number and test real calls.
- Connect to a business knowledge base or CRM for real answers.
- Add call summaries and transcripts sent to the team after each call.
- Check Swahili recognition and translations with native speakers.

## Built with
Twilio Programmable Voice, Python, Flask, Anthropic Claude API, ngrok

## Demo
- Video (simulated calls and code walkthrough): [ADD VIDEO LINK HERE]
- Code: https://github.com/Actualjudgepresident/twilio-voice-assistant

## Before you submit (checklist)
- [ ] Add the video link above.
- [ ] Check the Official Rules for required fields and any Twilio-specific requirements.
- [ ] Review everything above, then submit on Devpost yourself.
