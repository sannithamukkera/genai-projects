import os, io, uuid
import numpy as np
import faiss
from pypdf import PdfReader
from sentence_transformers import SentenceTransformer
from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.staticfiles import StaticFiles
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()
app = FastAPI(title="RAG From Scratch")

# Local embeddings: 384 dims, ~80 MB, downloads on first run.
embedder = SentenceTransformer("all-MiniLM-L6-v2")
DIM = 384

client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
MODEL = "gemini-2.5-flash"

STORE: dict[str, dict] = {}   # doc_id -> {"index": faiss index, "chunks": [...]}


# ------------------------------------------------------------ 1. load
def load_text(name: str, data: bytes) -> str:
    if name.lower().endswith(".pdf"):
        reader = PdfReader(io.BytesIO(data))
        return "\n\n".join(p.extract_text() or "" for p in reader.pages)
    return data.decode("utf-8", errors="replace")


# ------------------------------------------------------------ 2. chunk
def chunk(text: str, size: int = 900, overlap: int = 150) -> list[str]:
    """Split on paragraph boundaries, not blindly every N characters.

    Overlap exists so a fact sitting across a boundary survives in one
    chunk intact. Without it, retrieval silently loses information.
    """
    paras = [p.strip() for p in text.split("\n\n") if p.strip()]
    chunks, cur = [], ""

    for p in paras:
        if len(cur) + len(p) < size:
            cur += ("\n\n" if cur else "") + p
        else:
            if cur:
                chunks.append(cur)
            cur = (cur[-overlap:] + "\n\n" + p) if cur else p
            # A single paragraph longer than `size` gets hard-split.
            while len(cur) > size * 2:
                chunks.append(cur[:size])
                cur = cur[size - overlap:]
    if cur:
        chunks.append(cur)
    return chunks


# ------------------------------------------------------------ 3 + 4. embed & index
def build_index(chunks: list[str]):
    vecs = embedder.encode(chunks, normalize_embeddings=True).astype("float32")
    index = faiss.IndexFlatIP(DIM)   # normalised + inner product == cosine similarity
    index.add(vecs)
    return index


# ------------------------------------------------------------ 5. retrieve
def retrieve(doc_id: str, question: str, k: int = 4):
    entry = STORE[doc_id]
    qv = embedder.encode([question], normalize_embeddings=True).astype("float32")
    scores, ids = entry["index"].search(qv, min(k, len(entry["chunks"])))
    return [
        {"text": entry["chunks"][i], "score": round(float(s), 3), "chunk": int(i)}
        for s, i in zip(scores[0], ids[0])
        if i != -1
    ]


@app.post("/api/ingest")
async def ingest(file: UploadFile = File(...)):
    text = load_text(file.filename or "doc.txt", await file.read())
    if len(text.strip()) < 50:
        raise HTTPException(400, "No readable text found. Scanned PDF? Try project 07 instead.")

    chunks = chunk(text)
    doc_id = str(uuid.uuid4())
    STORE[doc_id] = {"index": build_index(chunks), "chunks": chunks}

    return {
        "doc_id": doc_id,
        "chunks": len(chunks),
        "chars": len(text),
        "avg_chunk": round(sum(len(c) for c in chunks) / len(chunks)),
        "preview": chunks[0][:220],
    }


@app.post("/api/ask")
def ask(doc_id: str = Form(...), question: str = Form(...), k: int = Form(default=4)):
    if doc_id not in STORE:
        raise HTTPException(404, "Ingest a document first.")

    hits = retrieve(doc_id, question, k)
    context = "\n\n---\n\n".join(f"[chunk {h['chunk']}]\n{h['text']}" for h in hits)

    prompt = f"""Answer the question using ONLY the context below.
Cite the chunk numbers you used, like [chunk 3].
If the context does not contain the answer, say exactly:
"The document does not cover this." Do not use outside knowledge.

Context:
{context}

Question: {question}"""

    resp = client.models.generate_content(
        model=MODEL,
        contents=prompt,
        config=types.GenerateContentConfig(temperature=0.1),
    )
    return {"answer": resp.text, "retrieved": hits}


app.mount("/", StaticFiles(directory="static", html=True), name="static")
