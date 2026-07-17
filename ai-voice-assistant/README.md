# AI Voice Assistant

Speak, get spoken answers. Whisper → Gemini → Edge TTS, chained in one round trip with conversation memory.

**6 of 10** — part of a GenAI project series. FastAPI backend, vanilla JS frontend.

## What it demonstrates

- Composing three models into one pipeline (ASR → LLM → TTS)
- Multi-turn memory kept server-side per session
- Returning audio and text together as base64 in one response

## Run it

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env             # Windows: copy .env.example .env
# add your key to .env  (skip if this project needs no key)
uvicorn main:app --reload
```

Open http://127.0.0.1:8000

## Keys

| Key | Where to get it | Where it goes |
|---|---|---|
| `GEMINI_API_KEY` | https://aistudio.google.com/apikey (free) | `.env` |

Whisper (speech in) and Edge TTS (speech out) need no keys — only the reasoning step costs anything.

## Stack

FastAPI · faster-whisper · google-genai · edge-tts

## How it works

This is projects 04 and 05 with a brain in between. `/api/talk` takes an audio blob, transcribes it locally, appends it to that session's history, sends the history to Gemini, then speaks the reply back. History lives in a dict keyed by session id — fine for a demo, swap it for Redis if you ever deploy it for real.

---
MIT
