import os, io, base64, tempfile, uuid
import edge_tts
from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.staticfiles import StaticFiles
from dotenv import load_dotenv
from faster_whisper import WhisperModel
from google import genai
from google.genai import types

load_dotenv()
app = FastAPI(title="AI Voice Assistant")

whisper = WhisperModel(os.getenv("WHISPER_MODEL", "base"), device="cpu", compute_type="int8")
client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
MODEL = "gemini-2.5-flash"
VOICE = os.getenv("VOICE", "en-US-AriaNeural")

SYSTEM = (
    "You are a voice assistant. Your replies are read aloud, so: keep them under "
    "60 words, use plain spoken sentences, never use bullet points, markdown, or "
    "emoji, and spell out numbers the way a person would say them."
)

# Demo-grade memory. Swap for Redis before this sees real traffic.
SESSIONS: dict[str, list] = {}


async def speak(text: str) -> bytes:
    comm = edge_tts.Communicate(text, VOICE)
    buf = io.BytesIO()
    async for chunk in comm.stream():
        if chunk["type"] == "audio":
            buf.write(chunk["data"])
    return buf.getvalue()


def listen(data: bytes, suffix: str = ".webm") -> str:
    with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
        tmp.write(data)
        path = tmp.name
    try:
        segments, _ = whisper.transcribe(path, beam_size=5, vad_filter=True)
        return " ".join(s.text.strip() for s in segments).strip()
    finally:
        os.unlink(path)


@app.post("/api/talk")
async def talk(file: UploadFile = File(...), session: str = Form(default="")):
    sid = session or str(uuid.uuid4())
    history = SESSIONS.setdefault(sid, [])

    # 1. speech -> text (local, offline)
    heard = listen(await file.read())
    if not heard:
        raise HTTPException(400, "I did not catch any speech in that recording.")

    # 2. text -> reasoning (with memory)
    history.append(types.Content(role="user", parts=[types.Part(text=heard)]))
    resp = client.models.generate_content(
        model=MODEL,
        contents=history,
        config=types.GenerateContentConfig(system_instruction=SYSTEM, temperature=0.7),
    )
    reply = (resp.text or "Sorry, I have no answer for that.").strip()
    history.append(types.Content(role="model", parts=[types.Part(text=reply)]))

    # Keep the last 10 turns so the context does not grow forever.
    SESSIONS[sid] = history[-20:]

    # 3. text -> speech
    audio = await speak(reply)

    return {
        "session": sid,
        "heard": heard,
        "reply": reply,
        "audio": base64.b64encode(audio).decode(),
        "turns": len(SESSIONS[sid]) // 2,
    }


@app.post("/api/reset")
def reset(session: str = Form(...)):
    SESSIONS.pop(session, None)
    return {"ok": True}


app.mount("/", StaticFiles(directory="static", html=True), name="static")
