import os, json
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()
client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
MODEL = "gemini-2.5-flash"

app = FastAPI(title="AI Blog Writer")


class Brief(BaseModel):
    topic: str
    tone: str = "clear and practical"
    audience: str = "general readers"
    words: int = 700
    outline: str | None = None


@app.post("/api/outline")
def outline(b: Brief):
    """Stage one: plan before writing. Returns JSON only."""
    prompt = f"""Plan a blog post.

Topic: {b.topic}
Audience: {b.audience}
Tone: {b.tone}
Target length: {b.words} words

Return ONLY a JSON object, no markdown fences, no preamble:
{{"title": "...", "hook": "one sentence that opens the post",
  "sections": [{{"heading": "...", "covers": "what this section argues"}}],
  "takeaway": "the one thing a reader should remember"}}"""

    resp = client.models.generate_content(
        model=MODEL,
        contents=prompt,
        config=types.GenerateContentConfig(
            temperature=0.8, response_mime_type="application/json"
        ),
    )
    return json.loads(resp.text)


@app.post("/api/draft")
def draft(b: Brief):
    """Stage two: write against the approved outline, streamed."""
    prompt = f"""Write the blog post below as Markdown.

Outline (follow it, do not invent new sections):
{b.outline}

Tone: {b.tone}. Audience: {b.audience}. Around {b.words} words.
Rules: no filler intro like "In today's world". Short paragraphs.
Concrete examples over abstractions. Do not pad to hit the word count."""

    def stream():
        try:
            for chunk in client.models.generate_content_stream(
                model=MODEL,
                contents=prompt,
                config=types.GenerateContentConfig(temperature=0.7),
            ):
                if chunk.text:
                    yield f"data: {json.dumps({'t': chunk.text})}\n\n"
        except Exception as e:
            yield f"data: {json.dumps({'error': str(e)})}\n\n"
        yield "data: [DONE]\n\n"

    return StreamingResponse(
        stream(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


app.mount("/", StaticFiles(directory="static", html=True), name="static")
