import os, tempfile
from fastapi import FastAPI, UploadFile, File
from fastapi.staticfiles import StaticFiles
from faster_whisper import WhisperModel

app = FastAPI(title="Speech to Text")

# Loaded once at startup. First run downloads weights (~75 MB for "base").
MODEL_SIZE = os.getenv("WHISPER_MODEL", "base")
model = WhisperModel(MODEL_SIZE, device="cpu", compute_type="int8")


@app.post("/api/transcribe")
async def transcribe(file: UploadFile = File(...)):
    suffix = os.path.splitext(file.filename or "audio.webm")[1] or ".webm"
    with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
        tmp.write(await file.read())
        path = tmp.name

    try:
        segments, info = model.transcribe(path, beam_size=5, vad_filter=True)
        segs = [
            {"start": round(s.start, 2), "end": round(s.end, 2), "text": s.text.strip()}
            for s in segments
        ]
        return {
            "text": " ".join(s["text"] for s in segs),
            "segments": segs,
            "language": info.language,
            "confidence": round(info.language_probability, 3),
            "duration": round(info.duration, 2),
            "model": MODEL_SIZE,
        }
    finally:
        os.unlink(path)


app.mount("/", StaticFiles(directory="static", html=True), name="static")
