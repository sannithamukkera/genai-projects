import os, uuid, pathlib
from contextlib import asynccontextmanager
import numpy as np
import faiss
from sentence_transformers import SentenceTransformer
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()

DOMAIN = os.getenv("DOMAIN", "Nimbus Cloud Storage customer support")
SCORE_FLOOR = float(os.getenv("SCORE_FLOOR", "0.25"))
KB_DIR = pathlib.Path("knowledge")

embedder = SentenceTransformer("all-MiniLM-L6-v2")
client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
MODEL = "gemini-2.5-flash"

CHUNKS: list[dict] = []
INDEX = None
SESSIONS: dict[str, list[dict]] = {}


def chunk(text: str, size: int = 700, overlap: int = 100) -> list[str]:
    paras = [p.strip() for p in text.split("\n\n") if p.strip()]
    out, cur = [], ""
    for p in paras:
        if len(cur) + len(p) < size:
            cur += ("\n\n" if cur else "") + p
        else:
            if cur:
                out.append(cur)
            cur = (cur[-overlap:] + "\n\n" + p) if cur else p
    if cur:
        out.append(cur)
    return out


def build_kb():
    """Index everything in knowledge/ at boot."""
    global INDEX, CHUNKS
    CHUNKS = []
    for path in sorted(KB_DIR.glob("*")):
        if path.suffix.lower() not in {".md", ".txt"}:
            continue
        for c in chunk(path.read_text(encoding="utf-8")):
            CHUNKS.append({"text": c, "source": path.name})

    if not CHUNKS:
        print(f"[warn] no .md/.txt files in {KB_DIR}/ — the bot will decline everything")
        return

    vecs = embedder.encode([c["text"] for c in CHUNKS], normalize_embeddings=True).astype("float32")
    INDEX = faiss.IndexFlatIP(384)
    INDEX.add(vecs)
    print(f"[kb] indexed {len(CHUNKS)} chunks from {len(set(c['source'] for c in CHUNKS))} files")


@asynccontextmanager
async def lifespan(app: FastAPI):
    build_kb()
    yield


app = FastAPI(title="Domain Chatbot", lifespan=lifespan)


def rewrite(history: list[dict], question: str) -> str:
    """'And the refund one?' -> 'What is the refund policy for annual plans?'

    Without this step, follow-up questions retrieve nothing, because a
    pronoun has no meaning to an embedding model.
    """
    if not history:
        return question

    convo = "\n".join(f"{m['role']}: {m['text']}" for m in history[-6:])
    resp = client.models.generate_content(
        model=MODEL,
        contents=f"""Conversation so far:
{convo}

Follow-up question: {question}

Rewrite the follow-up as a standalone search query that makes sense with no
conversation history. Resolve every pronoun and reference. If it is already
standalone, return it unchanged. Return ONLY the query, nothing else.""",
        config=types.GenerateContentConfig(temperature=0),
    )
    return (resp.text or question).strip()


def search(query: str, k: int = 4):
    if INDEX is None:
        return []
    qv = embedder.encode([query], normalize_embeddings=True).astype("float32")
    scores, ids = INDEX.search(qv, min(k, len(CHUNKS)))
    return [
        {**CHUNKS[i], "score": round(float(s), 3)}
        for s, i in zip(scores[0], ids[0])
        if i != -1
    ]


class Msg(BaseModel):
    message: str
    session: str = ""


@app.post("/api/chat")
def chat(body: Msg):
    sid = body.session or str(uuid.uuid4())
    history = SESSIONS.setdefault(sid, [])

    query = rewrite(history, body.message)
    hits = search(query)
    top = hits[0]["score"] if hits else 0.0

    # The guard rail: nothing relevant found -> decline, do not improvise.
    if top < SCORE_FLOOR:
        answer = (
            f"I only handle {DOMAIN}, and I could not find anything about that "
            "in my knowledge base. Try rephrasing, or ask about something else."
        )
        history += [{"role": "user", "text": body.message}, {"role": "bot", "text": answer}]
        SESSIONS[sid] = history[-12:]
        return {"session": sid, "answer": answer, "rewritten": query,
                "retrieved": hits, "in_scope": False, "top_score": top}

    context = "\n\n---\n\n".join(f"[{h['source']}]\n{h['text']}" for h in hits)
    convo = "\n".join(f"{m['role']}: {m['text']}" for m in history[-6:])

    prompt = f"""You are a support agent for {DOMAIN}.

Knowledge base extracts:
{context}

Conversation so far:
{convo}

Customer: {body.message}

Rules:
- Answer only from the extracts above. Never invent policy, prices, or steps.
- If the extracts do not cover it, say so and offer to escalate to a human.
- Cite the source file in square brackets, like [billing.md].
- Be brief and warm. No bullet lists unless you are giving numbered steps."""

    resp = client.models.generate_content(
        model=MODEL,
        contents=prompt,
        config=types.GenerateContentConfig(temperature=0.3),
    )
    answer = (resp.text or "").strip()

    history += [{"role": "user", "text": body.message}, {"role": "bot", "text": answer}]
    SESSIONS[sid] = history[-12:]

    return {"session": sid, "answer": answer, "rewritten": query,
            "retrieved": hits, "in_scope": True, "top_score": top}


@app.get("/api/info")
def info():
    return {"domain": DOMAIN, "chunks": len(CHUNKS),
            "sources": sorted(set(c["source"] for c in CHUNKS)), "floor": SCORE_FLOOR}


app.mount("/", StaticFiles(directory="static", html=True), name="static")
