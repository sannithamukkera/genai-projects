# RAG From Scratch

Chunking, embeddings, FAISS, retrieval, and a grounded answer — every stage visible, no LangChain.

**8 of 10** — part of a GenAI project series. FastAPI backend, vanilla JS frontend.

## What it demonstrates

- The full retrieval pipeline built by hand, so you can explain every stage in an interview
- Sentence-window chunking with overlap, and why fixed-size splitting loses meaning
- Cosine similarity over normalised vectors in FAISS
- Grounded generation: the model answers from retrieved chunks or says it cannot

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

Embeddings run locally with `sentence-transformers` (free, no key). Only the final answer step calls an API.

## Stack

FastAPI · sentence-transformers · FAISS · google-genai · pypdf

## How it works

Five stages, each one its own function in `main.py`:

1. **Load** — PDF or text in, plain text out.
2. **Chunk** — split on paragraph boundaries into ~900-char windows with 150 chars of overlap. Overlap matters: a fact that straddles a boundary is lost without it.
3. **Embed** — `all-MiniLM-L6-v2` turns each chunk into a 384-dim vector, locally.
4. **Index** — vectors are L2-normalised and stored in a FAISS inner-product index, which makes inner product equal cosine similarity.
5. **Retrieve + generate** — the question is embedded the same way, the top-k chunks come back with scores, and only those chunks go in the prompt.

The UI shows you the retrieved chunks and their scores next to the answer. When RAG gives a bad answer it is almost always stage 2 or 4 that failed, not the model — being able to see the retrieval is the whole point.

---
MIT
