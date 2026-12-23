# Devpost submission draft: Voice AI Assistant on Twilio

## Project title
Voice AI Assistant

## Tagline
A phone line that answers callers with AI and hands off to a human when needed.

## Inspiration
Many small businesses miss calls after hours or during busy periods. A phone assistant can answer common questions immediately, and still connect the caller to a person when it matters.

## What it does
- Answers incoming calls on a Twilio phone number with a spoken greeting.
- Listens to the caller with Twilio speech recognition.
- Replies with Claude, or with a built-in FAQ when no API key is set.
- Keeps the conversation going until the caller is done.
- Transfers the call to a human team member when the caller asks for one.

## How we built it
- **Twilio Programmable Voice**: incoming calls, `<Gather input="speech">` for transcription, `<Say>` for replies, `<Dial>` for transfers.
- **Python and Flask**: two webhook routes, `/voice` and `/respond`, that return TwiML.
- **Anthropic Claude API**: generates short, spoken-style replies using a system prompt for the business.
- **ngrok**: exposes the local server to Twilio during development.

## Challenges we ran into
Phone replies must be short and clear when spoken, so the system prompt asks for one or two sentences. Calls also need a fallback when the caller is silent or the AI request fails, so the app keeps the call alive with a prompt and a graceful message.

## Accomplishments
- A working call flow from speech in to speech out, using only webhooks and TwiML.
- A fallback mode that works without any AI key, so the demo never fails on stage.

## What we learned
Voice AI is mostly about conversation design: short answers, clear handoffs, and graceful recovery from silence or errors.

## What's next
- Connect to a business knowledge base or CRM for real answers.
- Add call summaries and transcripts sent to the team after each call.
- Support more languages through Twilio speech settings.

## Built with
Twilio Programmable Voice, Python, Flask, Anthropic Claude API, ngrok

## Try it out
Call the Twilio number and ask about opening hours, prices, or location, or say "I want a human" to be transferred.

## Demo video script (about 2 minutes)
1. **0:00–0:15** Problem: a business misses calls after hours. Show a phone ringing with no answer.
2. **0:15–0:30** Introduce the solution: an AI assistant on a Twilio number.
3. **0:30–1:15** Live call: ask for opening hours, then ask a follow-up question. Show the spoken replies.
4. **1:15–1:35** Say "I want a human." Show the transfer.
5. **1:35–1:50** Show the code: `app.py` with the `/voice` and `/respond` routes, and the Claude call.
6. **1:50–2:00** Close: what's next and where to find the repo.

## Before you submit (checklist)
- [ ] Run the app and make at least one real test call. Update the demo and any claims to match what you actually see.
- [ ] Record the demo video yourself. Devpost requires a video link.
- [ ] Put the code in a public GitHub repo and add the link.
- [ ] Check the Official Rules for the required fields and any Twilio-specific requirements.
- [ ] Review everything above, then submit on Devpost yourself.
