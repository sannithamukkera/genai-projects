# Speech to Text

Record in the browser or upload a file, transcribe locally with Whisper. No API key, no data leaves the machine.

**4 of 10** — part of a GenAI project series. FastAPI backend, vanilla JS frontend.

## What it demonstrates

- Running an ML model locally instead of calling a hosted API
- MediaRecorder browser audio capture
- Word-level timestamps and segment output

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

**None.** This project runs entirely offline.

The first run downloads the Whisper model (~75 MB for `base`) into a local cache. After that it works with no internet.

## Stack

FastAPI · faster-whisper · MediaRecorder API

## How it works

`faster-whisper` is a CTranslate2 reimplementation of OpenAI's Whisper — same weights, roughly 4x faster on CPU. The model is loaded once at startup and reused. Audio arrives as a webm blob from the browser or an uploaded file, gets written to a temp path, and comes back as timestamped segments.

---
MIT
