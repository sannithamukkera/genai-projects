# 10 GenAI projects — start here

Ten standalone FastAPI projects. Each folder is its own repo. Each one runs on
its own. Build order is deliberate — 06 reuses 04 and 05, 09 reuses 08, 10 reuses 09.

| # | Project | What it is | Key |
|---|---|---|---|
| 01 | [`weather-agent`](./weather-agent) | An LLM that decides *when* to call tools and *which* ones — the agent loop written by hand, not hidden behind a framework. | `GEMINI_API_KEY` |
| 02 | [`ai-blog-writer`](./ai-blog-writer) | Outline first, then draft — with the response streaming token by token over Server-Sent Events. | `GEMINI_API_KEY` |
| 03 | [`ai-code-reviewer`](./ai-code-reviewer) | Structured code review with real line numbers, severity levels, and a schema the model has to obey. | `GEMINI_API_KEY` |
| 04 | [`speech-to-text`](./speech-to-text) | Record in the browser or upload a file, transcribe locally with Whisper. | — |
| 05 | [`text-to-speech`](./text-to-speech) | Natural neural voices in 40+ languages, streamed straight to an audio element. | — |
| 06 | [`ai-voice-assistant`](./ai-voice-assistant) | Speak, get spoken answers. | `GEMINI_API_KEY` |
| 07 | [`gemini-doc-analyser`](./gemini-doc-analyser) | Send the whole PDF to a multimodal model — pages, tables, charts and all. | `GEMINI_API_KEY` |
| 08 | [`rag-from-scratch`](./rag-from-scratch) | Chunking, embeddings, FAISS, retrieval, and a grounded answer — every stage visible, no LangChain. | `GEMINI_API_KEY` |
| 09 | [`domain-chatbot`](./domain-chatbot) | A support bot that only answers from its knowledge base, remembers the conversation, and refuses questions outside its domain. | `GEMINI_API_KEY` |
| 10 | [`genai-tutor`](./genai-tutor) | A tutor that tracks what you actually know, refuses to hand you the answer, and adapts the next question to your gaps. | `GEMINI_API_KEY` |

## One key covers eight of them

Get a free Gemini key at **https://aistudio.google.com/apikey** — no card, no billing setup.

Projects 04 (speech-to-text) and 05 (text-to-speech) need **no key at all**. Start
with those two if you want a win before you touch an API dashboard.

The key goes in a `.env` file in each project folder:

```
GEMINI_API_KEY=AIza...your_actual_key
```

Every project ships a `.env.example`. Copy it to `.env` and fill it in. `.env` is
already in `.gitignore` — **do not commit your key.** If you ever push one by
accident, revoke it in AI Studio immediately. Rotating is free; a leaked key
getting scraped and billed is not.

## Running any project

```bash
cd weather-agent                  # or any other folder
python -m venv .venv
source .venv/bin/activate         # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env              # Windows: copy .env.example .env
# open .env and paste your key
uvicorn main:app --reload
```

Then open **http://127.0.0.1:8000**

In VS Code: open the project folder (not the parent), `Ctrl+Shift+P` →
*Python: Select Interpreter* → pick the `.venv` one. Then the integrated
terminal picks up the venv automatically.

## First-run downloads

- **04, 06** download Whisper weights (~75 MB) on first run
- **08, 09** download the MiniLM embedding model (~80 MB) on first run

They cache after that and work offline. Do not panic when the first request
takes 30 seconds.

## Deploying to GitHub

See `DEPLOY.md`.
