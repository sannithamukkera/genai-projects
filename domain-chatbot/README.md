# Domain-Specific Chatbot

A support bot that only answers from its knowledge base, remembers the conversation, and refuses questions outside its domain.

**9 of 10** — part of a GenAI project series. FastAPI backend, vanilla JS frontend.

## What it demonstrates

- Retrieval plus multi-turn memory — and why the two fight each other
- Query rewriting: turning 'what about the second one?' into a standalone search query
- Scope guarding: a bot that says 'not my domain' instead of hallucinating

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

Drop `.md` or `.txt` files into `knowledge/` — they get indexed at startup. Two samples are included.

## Stack

FastAPI · sentence-transformers · FAISS · google-genai

## How it works

Project 08 with two things bolted on that turn a demo into a product:

**Query rewriting.** In a real chat people say "and the refund one?" — embedding that retrieves nothing useful. Before retrieval, the model rewrites the follow-up into a standalone question using the conversation history. This one step is the difference between a RAG demo and a RAG chatbot.

**Scope guarding.** The system prompt names the domain and the retrieval scores are checked against a floor. If the best chunk scores below the threshold, the bot declines instead of improvising. A support bot that confidently invents a refund policy is worse than no bot.

---
MIT
